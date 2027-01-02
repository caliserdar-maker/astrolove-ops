#!/usr/bin/env python3
"""TEK GitHub onayiyla en cok 4 dijital urunu SIRAYLA yayinlar (Serdar 31 Ara 2026 16:33 "evet": once 1 urun + canli sayfa, sonra kalanlar). Is akisi: dijital-ilan-sirali.yml.
Etsy'ye kendisi hicbir sey yazmaz: her urun icin dijital_ilan_ac.main(--mod yayin) aynen kosar; butun kapilar, hak kontrolu ve geri okuma oradadir.
Baslamadan (hicbir sey yazilmadan) hepsi birden:
  - 2-4 farkli urun, hepsi dijital_urunler.json'da; her birinde Serdar'in kayitli yayin sozu, bos eksik listesi, acilmis taslak, onayli dosyalar, hazir siparis yolu
  - gunun ilk urunu (--ilk) dijital-ilan ile AYRI onayla yayinlanmis: son 12 saatte, bu arac degil; ilani simdi yayinda ve her alani planla ayni
  - kalan hak, butun urunlerin en cok harcayabilecegi + aradaki beklemeler + 10
Sonra sirayla: yayin -> DURUM.json ve anahtar Drive'a -> YAYIN.json PASS mi -> Etsy'nin ilan sayaci oturana kadar sinirli bekleme (yalniz okuma). Ilk farkta, hatada, hak bitince ya da sure dolunca KALANLAR BASLAMAZ; otomatik tekrar yok.
Ortam: dijital_ilan_ac ile ayni + HEDEF_KOK (gdrive:ASTROLOVE/TEMP/DIJITAL_ILAN_)."""
import argparse
import json
import os
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dijital_ilan_ac  # noqa: E402  (tek() takma adsiz cagirir: yayin kilidi tarayicisi bu betigi "yayina alir" diye siniflar)
from dijital_urunler import plan_hazir, secim  # noqa: E402

D = dijital_ilan_ac
A, E = D.A, D.E
CONFIRM = "DIJITAL_ILAN_SIRALI_YAYIN"
ILK_SAAT = 12                                          # ilk urunun yayin istegi en cok bu kadar once (DURUM.json yayin_saat); boylece dunku urun bugunun ilki sayilmaz
IS_DK = 240                                            # is akisinin timeout-minutes degeri: sirali isaretinden sonraki bu sure icindeki yayin bu araca aittir
LISTE_TUR, LISTE_ARA = 10, 45                          # yayindan sonra Etsy'nin ilan sayaci listeden geri kalabilir (31 Ara 2026: 285 ilan / sayac 284, 8 sn sonra): en cok bu kadar tur, bu kadar sn arayla beklenir
LISTE_ISTEK = 12 * LISTE_TUR                           # bir beklemenin en cok harcayacagi istek (tur basina 7-8 sayfa: hesap) + pay
AZAMI_DK = 60                                          # bundan sonra yeni urun BASLAMAZ (baslayan urun yarida kesilmez)
YAYINDA, FARK, BELKI, YAZILMADI, BASLAMADI = "YAYINDA", "YAYINDA AMA FARK VAR", "YAYINDA OLABILIR, ELLE BAK", "YAYIN ISTEGI GONDERILMEDI", "BASLAMADI"
saat = saat_bekle = time.monotonic


def oku(yol):
    try:
        return json.loads(Path(yol).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def yerler(kok, urun):
    k = Path(kok, urun)
    return dict(medya=str(k / "_medya"), eski=str(k / "_eski"), durum=str(k / "DURUM.json"))


def on_kontrol(urunler, kok):
    """Depo + indirilmis dosyalar, Etsy'siz: biri bile hazir degilse hicbiri baslamaz -> butun urunlerin en cok harcayacagi istek"""
    toplam, ilanlar = 0, {}
    for u in urunler:
        y, yer = D.yeni_liste(u), yerler(kok, u)
        son = plan_hazir(u)
        ara, eski, d = D.plan_kur(u, D.ayikla(y, D.MEDYA)), D.plan_kur(u), A.durum_oku(yer["durum"])
        lid = str(d.get("listing_id") or A.dur(f"{u}: durum dosyasi yok, taslak acilmamis"))
        if lid in ilanlar:
            A.dur(f"{u} ve {ilanlar[lid]} ayni ilani gosteriyor")
        ilanlar[lid] = u
        A.PLAN = son
        kotu = D.siparis_hazir(lid)
        if kotu:
            A.dur(f"{u}: siparis sistemi hazir degil: {kotu}")
        A.PLAN = ara
        A.gorsel_dosyalari(yer["medya"])
        D.dosyalar(yer["medya"])
        if not d.get("degisim") and D.taslak_ozeti(d) != D.plan_ozeti(ara):          # gorsel / dosya degisecek: taslaktaki hallerin yedegi elde mi
            A.PLAN = eski
            A.gorsel_dosyalari(yer["eski"])
            D.dosyalar(yer["eski"])
        toplam += D.yayin_istek(d, eski, ara, son)
        E.log(f"  {u}: plan, soz, dosyalar hazir | ilan {lid}")
    return toplam


def ilk_yayinda(ilk, kok, out):
    """Gunun ilk urunu dijital-ilan ile (tek basina), yakinda yayinlandi ve simdi yayinda, plandaki gibi mi (yalniz okuma) -> kalan hak"""
    yer, cikti = yerler(kok, ilk), str(Path(out, "ilk_" + ilk))
    d = A.durum_oku(yer["durum"])
    t = d.get("yayin_saat")                                # Etsy'nin state_timestamp'i satista da degisir, kullanilmaz
    s = d.get("sirali")                                    # bu aracin o urune basladigi an; kesilen kosudan kalan eski isaret sonraki tek basina yayini engellemez
    if not d.get("yayin_deneme") or (s is not None and type(t) is int and s <= t <= s + IS_DK * 60) or type(t) is not int or not -300 <= time.time() - t <= ILK_SAAT * 3600:
        A.dur(f"ilk urun ({ilk}) son {ILK_SAAT} saatte dijital-ilan ile tek basina yayinlanmamis (yayin_saat {t}, sirali {s}); hicbir sey yazilmadi")
    rc = D.main(["--urun", ilk, "--mod", "kontrol", "--medya", yer["medya"], "--eski", yer["eski"], "--durum", yer["durum"], "--out", cikti])
    k = oku(Path(cikti, "KONTROL.json"))
    lid = str(d.get("listing_id"))
    if rc != 0 or k.get("sonuc") != "PASS" or k["canli"]["state"] != "active" or k["canli"]["listing_id"] != lid:
        A.dur(f"ilk urun ({ilk}) yayinda ve plandaki gibi degil: once o dijital-ilan ile yayinlanir ve canli sayfasina bakilir; hicbir sey yazilmadi")
    return k.get("kalan_kota")


def canli_hal(lid):
    """Sorundan sonra ilanin gercek hali (yalniz okuma; Etsy yazimdan sonra bir sure eski hali gosterebilir: arayla iki kez); okunamazsa None."""
    try:
        api = D.Istemci(E.TokenStore(os.environ["TOKEN_FILE"], os.environ["ETSY_API_KEY"], os.environ["ETSY_SHARED_SECRET"]))          # ilan no'su ve izni yok: yazamaz
        for i in range(2):
            i and time.sleep(5)
            hal = (api.get(f"/listings/{lid}") or {}).get("state")
            if hal != "draft":
                break
        return hal
    except BaseException as e:  # noqa: BLE001
        E.log(f"{lid} hali okunamadi: {type(e).__name__}")
        return None


def liste_oturdu():
    """Iki urun arasinda (yalniz okuma): magazanin ilan listeleri Etsy'nin sayaciyla ust uste iki turda ayni mi -> neden ('' = oturdu).
    Kapi (A.ayni_baslik) aynen durur, sonraki urun onu yine kendisi gecer; burada yalniz sayacin yetismesi sinirli sure beklenir. Oturmazsa ya da baska bir sorunda kalanlar baslamaz."""
    temiz, neden, t0 = 0, "", saat_bekle()
    try:
        api = D.Istemci(E.TokenStore(os.environ["TOKEN_FILE"], os.environ["ETSY_API_KEY"], os.environ["ETSY_SHARED_SECRET"]))          # ilan no'su ve izni yok: yazamaz
        for i in range(LISTE_TUR):
            i and time.sleep(LISTE_ARA)
            try:
                A.ayni_baslik(api, os.environ["ETSY_SHOP_ID"], A.PLAN["baslik"])
                temiz += 1
                E.log(f"  ilan listesi {i + 1}/{LISTE_TUR}: temiz, beklemenin {saat_bekle() - t0:.0f}. saniyesi")          # gecikme gercek kosuda boyle olculur
                if temiz == 2:
                    return ""
            except SystemExit as e:
                if "listesi kesik okundu" not in str(e):
                    raise
                temiz, neden = 0, str(e)
                E.log(f"  bekleniyor {i + 1}/{LISTE_TUR}, {saat_bekle() - t0:.0f}. saniye: {neden}")
        return f"Etsy'nin ilan sayaci {LISTE_TUR} turda oturmadi: {neden}"
    except BaseException as e:  # noqa: BLE001   hak bitti, ag koptu, iptal: kalanlar baslamaz
        return f"{type(e).__name__}: {e}"[:400]
    finally:
        anahtar_yaz()                                      # beklerken yenilenen anahtar hemen Drive'a; yazilamazsa sonraki urunun ya da is akisinin son adimi yeniden dener


def anahtar_yaz():
    try:
        return subprocess.run(["bash", str(Path(__file__).with_name("token_geri_yaz.sh")), os.environ["TOKEN_FILE"]]).returncode == 0
    except (OSError, KeyError) as e:                       # rapor yine yazilsin
        E.log(f"anahtar geri yazimi baslatilamadi: {type(e).__name__}")
        return False


def drive_yaz(urun, durum):
    """DURUM.json ve yenilenen anahtar her urunden sonra hemen Drive'a: is kesilse de sonraki kosu kaldigi yeri bilir -> tamam mi"""
    ok = False
    for i in range(3):
        i and time.sleep(5 * i)
        if subprocess.run(["rclone", "copyto", durum, f"{os.environ['HEDEF_KOK']}{urun}/DURUM.json"]).returncode == 0:
            ok = True
            break
    if not ok:
        E.log(f"::error::{urun}: durum Drive'a yazilamadi: {Path(durum).read_text(encoding='utf-8')}")
    return anahtar_yaz() and ok


def tek(urun, kok, out):
    """Bir urunun yayini -> (hal, neden). neden bos degilse kalanlar baslamaz."""
    yer, cikti = yerler(kok, urun), Path(out, urun)
    if cikti.exists():
        return YAZILMADI, f"{cikti} zaten var: eski sonuc yenisiyle karisabilir"
    neden, once = "", A.durum_oku(yer["durum"])
    A.durum_yaz(yer["durum"], dict(once, sirali=int(time.time())))          # bu aracla yayinlanan urun sonraki partinin "ilk urunu" olamaz (ilk_yayinda); istekten ONCE yazilir
    try:
        rc = dijital_ilan_ac.main(["--urun", urun, "--mod", "yayin", "--confirm", D.CONFIRM_YAYIN, "--medya", yer["medya"], "--eski", yer["eski"], "--durum", yer["durum"], "--out", str(cikti)])
        if rc != 0:
            neden = f"yayin sonrasi geri okuma temiz degil (cikis {rc})"
    except BaseException as e:  # noqa: BLE001   DUR (SystemExit), ag kopmasi, iptal: hepsinde kalanlar baslamaz
        neden = f"{type(e).__name__}: {e}"[:400]
    d, y = A.durum_oku(yer["durum"]), oku(cikti / "YAYIN.json")
    if d.get("yayin_saat") == once.get("yayin_saat"):      # bu kosuda yayin istegi gitmedi: isaret eski haline doner
        d.pop("sirali", None)
        A.durum_yaz(yer["durum"], dict(d, **({"sirali": once["sirali"]} if "sirali" in once else {})))
    canli = y.get("canli") or {}
    if not neden and (y.get("sonuc") != "PASS" or canli.get("state") != "active" or canli.get("listing_id") != str(d.get("listing_id"))):
        neden = "YAYIN.json temiz bir yayini gostermiyor"
    yazildi = drive_yaz(urun, yer["durum"])                # is iptal edilirse once durum kurtulsun
    if not neden:
        hal = YAYINDA
        neden = "" if yazildi else "yayin temiz ama durum ya da anahtar Drive'a yazilamadi"
    elif canli.get("state") == "active":
        hal = FARK
    else:                                                  # istek gitmemis olsa da ilan kendiliginden yayina cikmis olabilir: gercek hali okunur
        hal = YAZILMADI if not d.get("yayin_deneme") and canli_hal(d.get("listing_id")) == "draft" else BELKI
    return hal, neden


def rapor(out, satirlar, neden):
    A.kaydet(out, "RAPOR.json", dict(sonuc="DURDU" if neden else "PASS", neden=neden, urunler=satirlar))
    m = ["## Sıralı yayın: " + (f"DURDU, {neden}" if neden else "hepsi yayında, geri okuma temiz"), "", "| Sıra | Ürün | Sonuç | İlan |", "|---|---|---|---|"]
    m += [f"| {i} | {s['urun']} | {s['hal']} | {'https://www.etsy.com/listing/' + s['ilan'] if s['ilan'] else '-'} |" for i, s in enumerate(satirlar, 1)]
    for x in m:
        E.log(x)
    if neden:
        E.log(f"::error title=SIRALI YAYIN DURDU::{neden}; kalan urunler baslamadi, otomatik tekrar yok".replace("\n", " "))
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write("\n".join(m) + "\n")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--urunler", required=True, help="a,b,c,d (2-4 urun, yayin sirasi)")
    ap.add_argument("--ilk", required=True, help="bugun ayri onayla yayinlanan ilk urun")
    ap.add_argument("--confirm", default="")
    ap.add_argument("--kok", default="_is", help="<kok>/<urun>/{_medya,_eski,DURUM.json}")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    t0 = saat()
    if a.confirm != CONFIRM:
        A.dur(f"--confirm {CONFIRM}")
    urunler = secim(a.urunler, a.ilk)
    gerek = on_kontrol(urunler, a.kok) + LISTE_ISTEK * (len(urunler) - 1) + E.KOTA_SINIRI
    kalan = ilk_yayinda(a.ilk, a.kok, a.out)
    if kalan is None or int(kalan) < gerek:
        A.dur(f"kalan kota {kalan} < {gerek} ({len(urunler)} urun); hicbir sey yazilmadi")
    hal, neden = dict.fromkeys(urunler, BASLAMADI), ""
    for i, u in enumerate(urunler, 1):
        if i > 1:
            neden = liste_oturdu()
            if neden:
                neden = f"{u} baslatilmadi: {neden}"
                break
        if saat() - t0 > AZAMI_DK * 60:
            neden = f"{AZAMI_DK} dakika doldu, {u} baslatilmadi"
            break
        E.log(f"===== {i}/{len(urunler)} {u} =====")
        hal[u], neden = tek(u, a.kok, a.out)
        if neden:
            neden = f"{u}: {neden}"
            break
    rapor(a.out, [dict(urun=u, hal=hal[u], ilan=str(A.durum_oku(yerler(a.kok, u)["durum"]).get("listing_id") or "")) for u in urunler], neden)
    return 1 if neden else 0


if __name__ == "__main__":
    sys.exit(main())
