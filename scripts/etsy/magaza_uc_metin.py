#!/usr/bin/env python3
"""Magaza duyurusu ve iki siparis sonrasi mesaj. ETSY'YE YAZAR (yaz / geri): tek updateShop, yalniz ALAN'daki uc metin.
Karar: Serdar 24 Ara 2026 15:31 "evet" (Soru 209). Yeni metinler docs/magaza/UC_METIN_20261224/<alan>.txt (sha256 sabit).

--mod kontrol : SALT OKUMA. Canli uc metin ESKI mi, YENI mi, BASKA mi yazar (1 istek).
--mod yaz     : confirm MAGAZA_UC_METIN_YAZ. Canli ucu de ESKI olmali (24 Ara 15:20 UTC okumasi); biri baskaysa DUR, yazim yok.
--mod geri    : confirm MAGAZA_UC_METIN_GERI. Canli ucu de YENI olmali; --yedek dosyasindaki ESKI metinleri geri yazar.
Sira: oku, yedekle (yerel + --uzak; uzak yedek yazilamazsa yazim yok), yasak ifade kapisi (ENGEL), PUT, geri oku.
Geri okuma: uc alan beklenen metin (HTML varligi ve \\r\\n farki haric birebir) ve obur butun metin alanlari oncekiyle ayni -> PASS (0).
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

KLASOR = BURA.parents[1] / "docs" / "magaza" / "UC_METIN_20261224"
KOTA_ON_KOSUL = KOTA_SINIRI + 2      # PUT + GET + sert taban
# alan -> (eski metnin sha256'si, yeni metnin sha256'si); ikisi de norm() edilmis metinden
ALAN = {"announcement": ("8ac6c29e9e3126f7b03058706714e2dd9d4e20f1986469d435d581fb34335bd5", "1a1e60418af574e44aaa1bf9766f327bff53a59b710bb270f3548d303688a537"),
        "sale_message": ("f818d8e7064073eb4007156803527354d0468b13a2b267a8cde4226bc40d786a", "0ce147a106340a4d705a09de876d3db14e8cbd7a43c190a2ced8b278e75a2dd6"),
        "digital_sale_message": ("560b5d1674b173d57ac76fd8b1c17312b90bfe9ffb7ee88c19547747fa7fbd9f", "de1a18108c0f18dfe7793a87b52018b1418e6bc0428db19885e1819d951f9197")}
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


def dur(neden):
    log(f"SONUC: DUR, yazma yapilmadi: {neden}")
    sys.exit(3)


def hedef_metin(mod, yedek):
    """Yazilacak uc metin; sha256 sabitleriyle dogrulanir (yaz: depo dosyalari, geri: yedek)."""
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
    ap.add_argument("--uzak", default="", help="yaz: yedegin Drive yolu (PUT'tan once yuklenir)")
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
        return {x: v for x, v in api.get(f"/shops/{shop_id}").items() if isinstance(v, str)}

    once = oku()
    d = durum(once)
    log(f"Canli durum: {d} | kalan Etsy hakki {api.remaining}")
    (out / "DURUM.json").write_text(json.dumps(d, indent=1), encoding="utf-8")
    if a.mod == "kontrol":
        log("SONUC: PASS (salt okuma)")
        return
    beklenen, hedef = ("ESKI", "YENI") if a.mod == "yaz" else ("YENI", "ESKI")
    if set(d.values()) != {beklenen}:
        dur(f"canli metinlerin ucu de {beklenen} olmali")
    if api.remaining is None or int(api.remaining) < KOTA_ON_KOSUL:
        dur(f"Etsy hakki {api.remaining}, en az {KOTA_ON_KOSUL} olmali")
    yedek = out / "ONCE.json"
    yedek.write_text(json.dumps({x: once[x] for x in ALAN}, ensure_ascii=False, indent=1), encoding="utf-8")
    if a.mod == "yaz":
        if not a.uzak:
            dur("yedegin Drive yolu (--uzak) yok")
        try:
            yukle(yedek, a.uzak)
        except (OSError, subprocess.SubprocessError) as e:
            dur(f"yedek Drive'a yazilamadi ({type(e).__name__})")
    try:
        yaz(api, shop_id, metin)
        sonra = oku()
    except (Exception, SystemExit) as e:
        log(f"SONUC: HATA ({type(e).__name__}: {e}). Yazim gitmis olabilir: ikinci yazim yok, once --mod kontrol.")
        sys.exit(1)
    (out / "SONRA.json").write_text(json.dumps({x: sonra.get(x) for x in ALAN}, ensure_ascii=False, indent=1), encoding="utf-8")
    d2 = durum(sonra)
    baska = sorted(x for x in set(once) | set(sonra) if x not in ALAN and once.get(x) != sonra.get(x))
    tamam = set(d2.values()) == {hedef} and not baska
    log(f"Geri okuma: {d2} | degisen baska metin alani: {baska or 'yok'} | kalan Etsy hakki {api.remaining}")
    log(f"SONUC: {'PASS' if tamam else 'FAIL'}")
    sys.exit(0 if tamam else 2)


if __name__ == "__main__":
    main()
