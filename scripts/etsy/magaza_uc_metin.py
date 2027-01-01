#!/usr/bin/env python3
"""Magaza basligi (title) ve siparis sonrasi mesaj (sale_message). ETSY'YE YAZAR (yaz / geri): updateShop, yalniz ALAN'daki iki metin.
Istek: Serdar 1 Oca 2027 "Bunu sen yap" (proje hafizasi: magaza-metinleri). Bu soz kosu onayi DEGILDIR: onay isteginde iki metnin tamami ve 48 saat cumlesi
Serdar'a gosterilir, kosu GitHub onayi ister. Once `kontrol` kosulur; onay yalniz "yaz kosulabilir: evet" cikinca istenir. Duyuruyu (announcement) Serdar panelden yazar: bu arac onu
GONDERMEZ, yazimdan sonra oncekiyle ayni kaldigini denetler. Ilk kez duyuru gonderilmeden yazilir; duyuru yine de degisirse FAIL + _out/ELLE_GERI_announcement.txt.
Yeni metinler docs/magaza/IKI_METIN_20270101/<alan>.txt (sha256 sabit).
Onceki is (24 Ara 2026, Soru 209: duyuru + iki mesaj) bitti: kosu 51624752736; metinleri docs/magaza/UC_METIN_20261224, araci git gecmisinde.

--mod kontrol : SALT OKUMA. Canli iki metin ESKI mi, YENI mi, BASKA mi yazar (1 istek).
--mod yaz     : confirm MAGAZA_UC_METIN_YAZ. Canli ikisi de ESKI olmali (baslik ve mesaj: 24 Ara 16:31 UTC geri okumasi); biri baskaysa DUR, yazim yok.
--mod geri    : confirm MAGAZA_UC_METIN_GERI. --yedek dosyasindaki ESKI metinleri geri yazar. Yarim ya da bozuk yazimdan sonra da calisir:
                her alan ESKI, YENI ya da bizim yazimimizdan sonra okunan metin (--sonra) olmali; baskasinin degistirdigi metin ezilmez.
Sira: oku, yedekle (yerel + --uzak; uzak yedek yazilamazsa yazim yok), yasak ifade kapisi (ENGEL), PUT, geri oku.
Geri okuma: iki alan beklenen metin (HTML varligi ve \\r\\n farki haric birebir) ve obur butun metin / ayar alanlari oncekiyle ayni -> PASS (0).
Yedek magaza cevabinin TAMAMIDIR. Adres (url) ve sayi alanlari (sayac, zaman) karsilastirilmaz, yalniz yedekte durur.
Tutmazsa FAIL (2). PUT sonucu bilinmiyorsa HATA (1): ikinci yazim yok, once `kontrol`. On kosul tutmazsa DUR (3)."""
import argparse
import hashlib
import html
import json
import os
import pathlib
import re
import subprocess
import sys

BURA = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(BURA))
from etsy_common import KOTA_SINIRI, Etsy, TokenStore, log, mask, metin_yasak_kapisi  # noqa: E402

KLASOR = BURA.parents[1] / "docs" / "magaza" / "IKI_METIN_20270101"
KOTA_ON_KOSUL = KOTA_SINIRI + 2      # PUT + GET + sert taban
# alan -> (eski metnin sha256'si, yeni metnin sha256'si); ikisi de norm() edilmis metinden
ALAN = {"title": ("6183680e919c0e1db0872bc8fcb24bb53897f06e0f1fa2574f00ffd263cad07b", "a91b7ae635b71d966bcf5b3b50e12927e44b698c73cd6e76ab83787256009041"),
        "sale_message": ("210ec9228d4ea84ae4a30417435a6883ceac39ba764b2a2ce58f8f31b14b6852", "5b329befd6391b3a220bfb704bff764655fa6eb72014f063638462bc6148744a")}
BASLIK_SINIR = 55                    # Etsy yardim 360000343708: "Shop titles can be up to 55 characters long"
# Bugun canlida olan ve Serdar'in onayladigi metinlerde duran imza satirlari. Ortak listede "kisi adi" yasak; tam bu satirlar haric
# metnin tamami ENGEL modunda taranir (ortak kapi degismedi, Etsy._call imzayi yine uyari olarak yazar).
IMZA = ("Lena & Serdar", "Lena & Serdar / AstroLoveArt")
ONAY = {"kontrol": "", "yaz": "MAGAZA_UC_METIN_YAZ", "geri": "MAGAZA_UC_METIN_GERI"}
TIRE = re.compile("[—–]")
MARKA_EKSIK = re.compile(r"AstroLove(?!Art)")


def norm(t):
    """API bicimi -> gorunur metin: HTML varligi cozulur, \\r\\n -> \\n, bas ve sondaki bosluk atilir."""
    return html.unescape(t or "").replace("\r\n", "\n").strip()


def sha(t):
    return hashlib.sha256(norm(t).encode("utf-8")).hexdigest()


def durum(shop):
    return {a: {e: "ESKI", y: "YENI"}.get(sha(shop.get(a)), "BASKA") for a, (e, y) in ALAN.items()}


def sabit(shop):
    """Yazimda degismemesi gereken alanlar: metin, evet/hayir ve liste; adres ve sayilar haric."""
    return {x: v for x, v in shop.items() if x not in ALAN and "url" not in x and v != "" and isinstance(v, (str, bool, list))}


def dur(neden):
    log(f"SONUC: DUR, yazma yapilmadi: {neden}")
    sys.exit(3)


def hedef_metin(mod, yedek):
    """Yazilacak iki metin; sha256 sabitleriyle dogrulanir (yaz: depo dosyalari, geri: yedek)."""
    if mod == "yaz":
        m = {a: norm((KLASOR / f"{a}.txt").read_text(encoding="utf-8")) for a in ALAN}
    else:
        if not yedek or not pathlib.Path(yedek).is_file():
            dur("yedek dosyasi yok")
        d = json.loads(pathlib.Path(yedek).read_text(encoding="utf-8"))
        m = {a: norm(d.get(a)) for a in ALAN}
    for a, t in m.items():
        if sha(t) != ALAN[a][1 if mod == "yaz" else 0]:
            dur(f"{a}: metin onayli metinden farkli (sha256)")
        if mod == "yaz" and (TIRE.search(t) or MARKA_EKSIK.search(t)):
            dur(f"{a}: uzun/orta tire ya da Art'siz AstroLove")
        if a == "title" and (len(t) > BASLIK_SINIR or "\n" in t):
            dur(f"title: {len(t)} karakter; en cok {BASLIK_SINIR}, tek satir")
    return m


def yukle(yerel, uzak):
    subprocess.run(["rclone", "copyto", str(yerel), uzak], check=True, timeout=120)


def yasak_kapisi(metin):
    taranan = {a: "\n".join(x for x in t.split("\n") if x not in IMZA) for a, t in metin.items()}
    metin_yasak_kapisi("PUT", "/shops/0", taranan, mod="ENGEL")


def yaz(api, shop_id, metin):
    yasak_kapisi(metin)
    api.put(f"/shops/{shop_id}", metin)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--mod", required=True, choices=sorted(ONAY))
    ap.add_argument("--confirm", default="")
    ap.add_argument("--out", required=True)
    ap.add_argument("--yedek", default="", help="geri: eski metinlerin yedegi")
    ap.add_argument("--sonra", default="", help="geri: yaz kosusunun geri okudugu metinler (varsa)")
    ap.add_argument("--uzak", default="", help="yaz: Drive klasoru (YEDEK_ESKI.json PUT'tan once, SONRA.json sonra yuklenir)")
    a = ap.parse_args()
    if a.mod != "kontrol" and a.confirm != ONAY[a.mod]:
        dur(f"confirm {ONAY[a.mod]} olmali")
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    metin = hedef_metin(a.mod, a.yedek) if a.mod != "kontrol" else None
    if metin:
        try:
            yasak_kapisi(metin)
        except SystemExit as e:
            dur(str(e))
    k, s = os.environ.get("ETSY_API_KEY", ""), os.environ.get("ETSY_SHARED_SECRET", "")
    mask(k)
    mask(s)
    shop_id = os.environ["ETSY_SHOP_ID"]
    store = TokenStore(os.environ["TOKEN_FILE"], k, s)
    if store.needs_refresh():
        store.refresh()
    api = Etsy(store)

    def oku():
        return dict(api.get(f"/shops/{shop_id}"))

    once = oku()
    d = durum(once)
    log(f"Canli durum: {d} | kalan Etsy hakki {api.remaining}")
    (out / "DURUM.json").write_text(json.dumps(d, indent=1), encoding="utf-8")
    if a.mod == "kontrol":
        log(f"SONUC: OKUNDU (salt okuma) | yaz kosulabilir: {'evet' if set(d.values()) == {'ESKI'} else 'hayir'}")
        return
    hedef = "YENI" if a.mod == "yaz" else "ESKI"
    if a.mod == "yaz" and set(d.values()) != {"ESKI"}:
        dur("canli metinlerin ikisi de ESKI olmali")
    if a.mod == "geri":
        bizim = json.loads(pathlib.Path(a.sonra).read_text(encoding="utf-8")) if a.sonra and pathlib.Path(a.sonra).is_file() else {}
        yabanci = [x for x, v in d.items() if v == "BASKA" and (x not in bizim or sha(bizim[x]) != sha(once.get(x)))]
        if yabanci:
            dur(f"{yabanci} taninmayan bir metin tasiyor (baskasi degistirdi ya da SONRA.json yok ve kendi yazimimiz kesik); eski metinler yedekte, elle bakilir")
        if set(d.values()) == {"ESKI"}:
            dur("canli metinler zaten ESKI")
    if api.remaining is None or int(api.remaining) < KOTA_ON_KOSUL:
        dur(f"Etsy hakki {api.remaining}, en az {KOTA_ON_KOSUL} olmali")
    yedek = out / "ONCE.json"
    yedek.write_text(json.dumps(once, ensure_ascii=False, indent=1), encoding="utf-8")
    if a.mod == "yaz":
        if not a.uzak:
            dur("Drive klasoru (--uzak) yok")
        try:
            yukle(yedek, f"{a.uzak}/YEDEK_ESKI.json")
        except (OSError, subprocess.SubprocessError) as e:
            dur(f"yedek Drive'a yazilamadi ({type(e).__name__})")
    try:
        yaz(api, shop_id, metin)
    except SystemExit as e:
        if str(e.code).startswith(("DUR: YAZIM KILIDI", "DUR: metin yasak kapisi")):   # istek hic cikmadi; ag hatalari belirsiz sayilir
            dur(str(e.code))
        log(f"SONUC: HATA ({e}). Yazim gitmis olabilir: ikinci yazim yok, once --mod kontrol.")
        sys.exit(1)
    except Exception as e:
        log(f"SONUC: HATA ({type(e).__name__}: {e}). Yazim gitmis olabilir: ikinci yazim yok, once --mod kontrol.")
        sys.exit(1)
    try:
        sonra = oku()
    except (Exception, SystemExit) as e:
        log(f"SONUC: HATA ({type(e).__name__}: {e}). Yazim gitti, geri okunamadi: ikinci yazim yok, once --mod kontrol.")
        sys.exit(1)
    dosya = out / "SONRA.json"
    dosya.write_text(json.dumps(sonra, ensure_ascii=False, indent=1), encoding="utf-8")
    if a.uzak:
        try:
            yukle(dosya, f"{a.uzak}/SONRA.json")
        except (OSError, subprocess.SubprocessError) as e:
            log(f"::warning::SONRA.json Drive'a yazilamadi ({type(e).__name__}); kosu ciktisinda duruyor")
    d2 = durum(sonra)
    # geri: obur alanlar yaz kosusundan onceki tam yedekle karsilastirilir (arada duyuru elle degistiyse FAIL verir, degisen alani yazar)
    o, s2 = sabit(once if a.mod == "yaz" else json.loads(pathlib.Path(a.yedek).read_text(encoding="utf-8"))), sabit(sonra)
    baska = sorted(x for x in set(o) | set(s2) if o.get(x) != s2.get(x))
    tamam = set(d2.values()) == {hedef} and not baska
    log(f"Geri okuma: {d2} | degisen baska alan: {baska or 'yok'} | kalan Etsy hakki {api.remaining}")
    log(f"SONUC: {'PASS' if tamam else 'FAIL'}")
    for x in baska if a.mod == "yaz" else []:   # arac ALAN disini yazmaz: degisen metin elle geri konabilsin; geri'de aradaki elle degisiklik korunur
        if isinstance(o.get(x), str):
            try:
                (out / f"ELLE_GERI_{x}.txt").write_bytes(norm(o[x]).encode("utf-8"))
                log(f"::error::{x} degisti; onceki metin ELLE_GERI_{x}.txt dosyasinda, panelden elle geri konur")
            except OSError as e:
                log(f"::error::{x} degisti; ELLE_GERI yazilamadi ({type(e).__name__}), onceki metin YEDEK_ESKI.json'da")
    sys.exit(0 if tamam else 2)


if __name__ == "__main__":
    main()
