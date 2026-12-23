#!/usr/bin/env python3
"""kesit_olcum.py testi (18 Kas, siparis baski yardimcisi). Ag kapali (CLAUDE.md TEST AGI); musteri verisi yok, sahte isimler.
Sentetik MB 11x14 teslim dosyasi (3300x4200, 300 dpi, 4:4:4): lacivert zemin + 4 altin bant (ana, kucuk semboller, isim satiri, mesaj).
Bilinen PASS: Format Print ve Digital File. Bilinen FAIL: bilinmeyen Format, sag kenarda kirmizi 3x2 nokta, yanlis olcu, isim farki,
uretim kapisi FAIL. 21 Kas: tum goruntu ton karari (ic kirmizi nokta FAIL), gercek MB altini PASS."""
import json
import os
import socket
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kesit_olcum import boyut_siniri as KO_SINIR  # noqa: E402
import kesit_olcum as K  # noqa: E402


def _ag_yok(*a, **k):
    raise AssertionError("gercek ag acilmaya calisildi")


socket.socket.connect = _ag_yok
socket.create_connection = _ag_yok

KOK = Path(__file__).resolve().parents[2]
BETIK = KOK / "scripts/siparis_onizle/kesit_olcum.py"
HATA = []
KOK_AD = "AstroLoveArt_Cancer_Leo_Midnight_Blue"
GOLD, ZEMIN, KIRMIZI = (212, 175, 55), (20, 30, 70), (230, 20, 20)


def kontrol(ad, kosul, ek=""):
    print(("PASS " if kosul else "FAIL ") + ad + (f" [{ek}]" if ek and not kosul else ""))
    if not kosul:
        HATA.append(ad)


def poster(W=3300, H=4200, nokta=None):
    a = np.zeros((H, W, 3), np.uint8); a[:] = ZEMIN
    s = W / 3300
    def kut(x0, y0, x1, y1):
        a[int(y0 * H / 4200):int(y1 * H / 4200), int(x0 * s):int(x1 * s)] = GOLD
    kut(1000, 600, 2300, 2000)                                   # ana sembol
    kut(300, 2750, 500, 2900); kut(2800, 2750, 3000, 2900)       # kucuk semboller (iki yanda)
    kut(500, 3100, 1200, 3220); kut(1500, 3100, 1800, 3220); kut(2100, 3100, 2800, 3220)   # isim1, sonsuz, isim2
    kut(900, 3550, 2400, 3650)                                   # mesaj
    if nokta:
        x, y = nokta
        a[y:y + 2, x:x + 3] = KIRMIZI                            # 3x2 px
    return Image.fromarray(a)


def kur(d, fmt="Print", W=3300, H=4200, nokta=None, isim1_etsy="Milo", kapi=True, isim2_etsy="Harper", mesaj_etsy="Always-and-Forever Yours",
        boy_etsy="11x14 in", renk_etsy="Midnight Blue", dpi=300, ornek=0, eksik=(), kapi_eski=False, kosu="777", u_isim=("Milo", "Harper"),
        u_tag="Always-and-Forever Yours", alanlar=None, lid=4570143387, cift="CANCER_LEO"):          # pod78_ids.csv: CANCER_LEO
    ur = d / "ur"; ur.mkdir(parents=True)
    ka = "AstroLoveArt_" + "_".join(x.capitalize() for x in cift.split("_")) + "_Midnight_Blue"   # 4 Ara D2: ayni burclu cift (LEO_LEO)
    json.dump(dict(cift=cift, isim1=u_isim[0], isim2=u_isim[1], tagline=u_tag, olcu="11x14",
                   renk_secim="MIDNIGHT_BLUE"), open(ur / "siparis.json", "w"))
    teslim = ur / f"{ka}_11x14.jpg"
    poster(W, H, nokta).save(teslim, quality=95, subsampling=ornek, dpi=(dpi, dpi))
    bayt = teslim.stat().st_size + (1 if kapi_eski else 0)          # eski kosunun KAPI.json'u: bayt tutmaz
    json.dump({"a": {"PASS": kapi}, "g": {"PASS": True, "dosya": "AstroLoveArt_Cancer_Leo_11x14.jpg", "olcu": "11x14", "bayt": bayt},
               "PASS": kapi}, open(ur / "KAPI.json", "w"))
    json.dump({"kosu": kosu}, open(ur / "SURE.json", "w"))
    poster(800, 1200).save(ur / f"{ka}_2000.jpg", quality=90)
    for e in eksik:
        (ur / e).unlink()
    var = [dict(ad="Name under Cancer", deger=isim1_etsy), dict(ad="Name under Leo", deger=isim2_etsy),
           dict(ad="Your message", deger=mesaj_etsy), dict(ad="Color", deger=renk_etsy),
           dict(ad="Size", deger=boy_etsy), dict(ad="Format", deger=fmt)]
    if alanlar is not None:                                          # 2 Ara No Names: Etsy alanlari dogrudan verilir
        var = alanlar + [dict(ad="Color", deger=renk_etsy), dict(ad="Size", deger=boy_etsy), dict(ad="Format", deger=fmt)]
    json.dump({"kalemler": [{"varyasyon": var, **({"listing_id": lid} if lid is not None else {})}]}, open(d / "KISISEL.json", "w"))
    return ur


AGSIZ = ("import socket, sys, runpy\ndef _y(*a, **k): raise AssertionError('ag')\n"
         "socket.socket.connect = _y; socket.create_connection = _y\nsys.argv = sys.argv[1:]\nrunpy.run_path(sys.argv[0], run_name='__main__')\n")


def kos(bek="Print", uretim_kosu="", **kw):
    with tempfile.TemporaryDirectory() as t:
        d = Path(t); ur = kur(d, **kw)
        r = subprocess.run([sys.executable, "-I", "-c", AGSIZ, str(BETIK), str(ur), str(d / "KISISEL.json"), str(d / "out")], capture_output=True,
                           text=True, timeout=300, env={"PATH": os.environ.get("PATH", ""), "BEKLENEN_FORMAT": bek, "URETIM_KOSU": uretim_kosu})
        oz = json.load(open(d / "out/KESIT_OZET.json")) if (d / "out/KESIT_OZET.json").exists() else {}
        kesit = sorted(p.name for p in (d / "out").glob("KESIT_1x1_*.jpg")) if (d / "out").exists() else []
        return r.returncode, oz, kesit, r.stderr[-400:]


rc, oz, kes, err = kos()
kontrol("bilinen PASS: Format Print, temiz kenar -> cikis 0, tum kapilar PASS", rc == 0 and oz.get("PASS") is True, f"rc={rc} {err}")
kontrol("format alani 'baski', kirmizi nokta 0, kesit dosyasi yazildi",
        oz.get("girdi", {}).get("format") == "baski" and oz.get("kirmizi_nokta", {}).get("PASS") is True
        and kes == [f"KESIT_1x1_{KOK_AD}_11x14.jpg"], str(oz.get("kirmizi_nokta")))
kontrol("musteri onizlemesi 11x14 teslimden: 1571x2000, oran ayni, ad _11x14_Preview",
        oz.get("onizleme", {}).get("musteri_boyut") == [1571, 2000] and oz["onizleme"].get("musteri_oran_ayni") is True
        and oz["onizleme"].get("musteri") == f"{KOK_AD}_11x14_Preview.jpg", str(oz.get("onizleme")))
kontrol("kesit isim ve mesaji kapsiyor, teslim 3300x4200 / 300 dpi / 4:4:4, sha256 degismedi",
        oz.get("kesit", {}).get("kesit_isim_ve_mesaji_kapsiyor") is True and oz.get("teslim", {}).get("boyut") == [3300, 4200]
        and oz.get("teslim", {}).get("dpi") == [300, 300] and oz.get("teslim", {}).get("sha256_degismedi") is True)
rc, oz, kes, err = kos(fmt="Digital File", bek="Digital File")
kontrol("bilinen PASS: Format Digital File (dijital siparis beklentisiyle)", rc == 0 and oz.get("girdi", {}).get("format") == "dijital", f"rc={rc}")
rc, oz, kes, err = kos(fmt="Digital File")
kontrol("bilinen FAIL: baski siparisinde Format Digital File", rc == 1 and oz["girdi"].get("format_gecerli") is False)
# 4 Ara (Serdar): Etsy Format "Personalized Print" = baski (100 MB, kirmizi nokta baski kurali); Print aynen
rc, oz, kes, err = kos(fmt="Personalized Print", bek="Personalized Print")
kontrol("bilinen PASS: Format Personalized Print -> baski, sinir 100 MB, kirmizi baski kurali (tum goruntu karar vermez)", rc == 0 and oz.get("PASS") is True
        and oz["girdi"].get("format") == "baski" and oz.get("teslim", {}).get("sinir_bayt") == 100_000_000
        and oz.get("kirmizi_nokta", {}).get("tum_goruntu_karar") is False, f"rc={rc} {oz.get('girdi')} {err}")
rc, oz, kes, err = kos(fmt="Personalized Print", bek="Print")
kontrol("bilinen FAIL: Etsy Personalized Print, dispatch Print (format_gecerli false)", rc == 1 and oz["girdi"].get("format_gecerli") is False)
rc, oz, kes, err = kos(nokta=(3300 - 6, 2000), fmt="Personalized Print", bek="Personalized Print")
kontrol("bilinen FAIL: Personalized Print, sag kenar seridinde kirmizi nokta -> FAIL (baski kurali)", rc == 1 and oz.get("kirmizi_nokta", {}).get("PASS") is False,
        str(oz.get("kirmizi_nokta", {}).get("sag")))
# 4 Ara gece (D1): Etsy Format "Personalized Digital" = dijital (20 MB, kirmizi nokta dijital kurali: tum goruntu karar verir)
rc, oz, kes, err = kos(fmt="Personalized Digital", bek="Personalized Digital")
kontrol("bilinen PASS: Format Personalized Digital -> dijital, sinir 20 MB, kirmizi dijital kurali", rc == 0 and oz.get("PASS") is True
        and oz["girdi"].get("format") == "dijital" and oz.get("teslim", {}).get("sinir_bayt") == 20_000_000
        and oz.get("kirmizi_nokta", {}).get("tum_goruntu_karar") is True, f"rc={rc} {oz.get('girdi')} {oz.get('kirmizi_nokta')} {err}")
rc, oz, kes, err = kos(fmt="Personalized Digital", bek="Personalized Print")
kontrol("bilinen FAIL: Etsy Personalized Digital, dispatch Personalized Print (format_gecerli false)", rc == 1 and oz["girdi"].get("format_gecerli") is False)
rc, oz, kes, err = kos(nokta=(1600, 2300), fmt="Personalized Digital", bek="Personalized Digital")   # inceleme D1 DUSUK 1
kontrol("bilinen FAIL: Personalized Digital DIJITAL kirmizi nokta karari (ic nokta FAIL; baskida karar vermezdi)", rc == 1
        and oz.get("kirmizi_nokta", {}).get("PASS") is False and oz["kirmizi_nokta"].get("tum_goruntu_karar") is True, str(oz.get("kirmizi_nokta")))
# 5 Ara (KARARLAR_20261205_21; Merkez dogrulamasi PR #88 DUSUK 2): yeni adlar teslim dosyasiyla, kirmizi nokta kurali esdeger eski adla ayni
rc, oz, kes, err = kos(nokta=(1600, 2300), fmt="Digital, Your Names", bek="Digital, Your Names")
kn = oz.get("kirmizi_nokta", {})
kontrol("5 Ara bilinen FAIL: Digital, Your Names ic kirmizi nokta -> DIJITAL kurali (tum goruntu karar), FAIL, sinir 20 MB", rc == 1 and kn.get("PASS") is False
        and kn.get("tum_goruntu_karar") is True and oz.get("teslim", {}).get("sinir_bayt") == 20_000_000 and oz["girdi"].get("format") == "dijital", str(kn))
rc, oz, kes, err = kos(nokta=(1600, 2300), fmt="Printed, Your Names", bek="Printed, Your Names")
kn = oz.get("kirmizi_nokta", {})
kontrol("5 Ara bilinen PASS: Printed, Your Names ic kirmizi nokta -> BASKI kurali (yalniz bilgi), PASS, sinir 100 MB", rc == 0 and kn.get("PASS") is True
        and kn.get("tum_goruntu_karar") is False and kn.get("ton_kume_bilgi", 0) >= 1 and oz.get("teslim", {}).get("sinir_bayt") == 100_000_000
        and oz["girdi"].get("format") == "baski", str(kn))
rc, oz, kes, err = kos(nokta=(3300 - 6, 2000), fmt="Printed, Your Names", bek="Printed, Your Names")
kontrol("5 Ara bilinen FAIL: Printed, Your Names sag kenar seridinde kirmizi nokta -> FAIL (baski kurali)", rc == 1
        and oz.get("kirmizi_nokta", {}).get("PASS") is False, str(oz.get("kirmizi_nokta", {}).get("sag")))
# 2 Ara: "Digital, No Names" (Etsy isim / mesaj alanlari yok ya da bos; uretim = burc adlari + standart mesaj; dijital kirmizi nokta karari)
NN = dict(fmt="Digital, No Names", bek="Digital, No Names", u_isim=("CANCER", "LEO"), u_tag="Two Signs, One Story")
for ad, al in (("alan yok", []), ("alanlar bos", [dict(ad="Name under Cancer", deger=""), dict(ad="Name under Leo", deger=" "), dict(ad="Your message", deger="")])):
    rc, oz, kes, err = kos(alanlar=al, **NN)
    kontrol(f"bilinen PASS: No Names ({ad}) -> dijital, girdi PASS, tum kapilar PASS", rc == 0 and oz.get("girdi", {}).get("format") == "dijital"
            and oz["girdi"].get("PASS") is True and oz.get("PASS") is True and oz.get("teslim", {}).get("sinir_bayt") == 20_000_000, f"rc={rc} {oz.get('girdi')} {err}")
for ad, kw, alan in (("uretim isim Milo (burc adi degil)", dict(u_isim=("Milo", "LEO")), "isim1_ayni"),
                     ("uretim mesaji farkli", dict(u_tag="Always Yours"), "mesaj_ayni"),
                     ("Etsy isim dolu", dict(alanlar=[dict(ad="Name under Leo", deger="Harper")]), "isim2_ayni"),
                     ("Etsy mesaj dolu", dict(alanlar=[dict(ad="Your message", deger="Forever")]), "mesaj_ayni"),
                     ("bilinmeyen alan", dict(alanlar=[dict(ad="Personalization", deger="x")]), "bilinmeyen_alan_yok"),
                     ("baska burc isim alani dolu", dict(alanlar=[dict(ad="Name under Virgo", deger="Milo")]), "dolu_isim_alani_yok"),
                     ("ilan baska cift (AQUARIUS_PISCES ilani)", dict(lid=4570113675), "ilan_cift"), ("ilan no yok", dict(lid=None), "ilan_cift")):
    rc, oz, kes, err = kos(**dict(dict(NN, alanlar=[]), **kw))
    kontrol(f"bilinen FAIL: No Names {ad}", rc == 1 and oz.get("girdi", {}).get(alan) is False, str(oz.get("girdi")))
rc, oz, kes, err = kos(alanlar=[], **dict(NN, bek="Digital File"))
kontrol("bilinen FAIL: Etsy No Names, dispatch Digital File", rc == 1 and oz["girdi"].get("format_gecerli") is False)
rc, oz, kes, err = kos(nokta=(1600, 2300), alanlar=[], **NN)
kontrol("bilinen FAIL: No Names DIJITAL kirmizi nokta karari (ic nokta FAIL)", rc == 1 and oz.get("kirmizi_nokta", {}).get("PASS") is False
        and oz["kirmizi_nokta"].get("tum_goruntu_karar") is True, str(oz.get("kirmizi_nokta")))
# 2 Ara ISIM_DUZEN A (isim yazisi yok): isim satirinda yalniz sonsuz (ortada). Gercek olc() fonksiyonu, sentetik poster.
# 4 Ara gece (D2): ayni burclu cift; Etsy isim alanlari "Left name" (isim1, sol) / "Right name" (isim2, sag); envanter: 12 ilan
LR = [dict(ad="Left name", deger="Milo"), dict(ad="Right name", deger="Harper"), dict(ad="Your message", deger="Always-and-Forever Yours")]
AYNI = dict(cift="LEO_LEO", lid=4570155945)                          # pod78_ids.csv: LEO_LEO
rc, oz, kes, err = kos(alanlar=LR, fmt="Personalized Print", bek="Personalized Print", **AYNI)
kontrol("bilinen PASS (D2): LEO_LEO Left / Right name -> girdi PASS, tum kapilar PASS", rc == 0 and oz.get("PASS") is True
        and oz["girdi"].get("isim1_ayni") is True and oz["girdi"].get("isim2_ayni") is True, f"rc={rc} {oz.get('girdi')} {err}")
for ad, kw, alan in (("LEO_LEO isimler ters (sol Harper)", dict(u_isim=("Harper", "Milo")), "isim1_ayni"),
                     ("LEO_LEO Name under Leo alanlari (Left / Right yok)", dict(alanlar=[dict(ad="Name under Leo", deger="Milo"), dict(ad="Name under Leo", deger="Harper"),
                                                                                        dict(ad="Your message", deger="Always-and-Forever Yours")]), "isim1_ayni"),
                     ("LEO_LEO Right name bos", dict(alanlar=LR[:1] + [dict(ad="Right name", deger=" ")] + LR[2:]), "isim2_ayni")):
    rc, oz, kes, err = kos(**dict(dict(alanlar=LR, fmt="Personalized Print", bek="Personalized Print", **AYNI), **kw))
    kontrol(f"bilinen FAIL (D2): {ad}", rc == 1 and oz.get("girdi", {}).get(alan) is False, str(oz.get("girdi")))
rc, oz, kes, err = kos(alanlar=LR, fmt="Personalized Print", bek="Personalized Print", cift="ARIES_ARIES", lid=4570155945)
kontrol("bilinen FAIL (D2, inceleme YUKSEK 1): LEO_LEO ilani, uretim ARIES_ARIES -> ilan_cift false", rc == 1 and oz.get("girdi", {}).get("ilan_cift") is False,
        str(oz.get("girdi")))
for ad, lid_ in (("AQUARIUS_PISCES ilani", 4570113675), ("LEO_LEO ilani", 4570155945), ("ilan no yok", None)):   # 5 Ara R-O4-1: farkli burclu ciftte de
    rc, oz, kes, err = kos(fmt="Personalized Print", bek="Personalized Print", lid=lid_)
    g_ = oz.get("girdi", {})
    kontrol(f"R-O4-1 bilinen FAIL: CANCER_LEO Personalized Print, {ad} -> ilan_cift false (yalniz o)", rc == 1 and g_.get("ilan_cift") is False
            and [k for k, v in g_.items() if v is False] == ["ilan_cift", "PASS"], str(g_))
rc, oz, kes, err = kos(fmt="Personalized Print", bek="Personalized Print")
kontrol("R-O4-1 bilinen PASS: CANCER_LEO Personalized Print kendi ilani -> ilan_cift true, girdi PASS", rc == 0 and oz.get("girdi", {}).get("ilan_cift") is True,
        str(oz.get("girdi")))
rc, oz, kes, err = kos(alanlar=LR, fmt="Personalized Print", bek="Personalized Print")
kontrol("A4 bilinen PASS (9 Ara, eski D2 FAIL): CANCER_LEO (farkli burc) Left / Right name -> isim1 = Left, girdi PASS", rc == 0
        and oz["girdi"].get("isim1_ayni") is True and oz["girdi"].get("PASS") is True, str(oz.get("girdi")))
for ad, al in (("Left / Right ters (Left Harper)", [dict(ad="Left name", deger="Harper"), dict(ad="Right name", deger="Milo"), LR[2]]),
               ("karisik (Left name + Name under Leo)", [dict(ad="Left name", deger="Milo"), dict(ad="Name under Leo", deger="Harper"), LR[2]]),
               ("tek alan (yalniz Left name)", [dict(ad="Left name", deger="Milo"), LR[2]])):
    rc, oz, kes, err = kos(alanlar=al, fmt="Personalized Print", bek="Personalized Print")
    kontrol(f"A4 bilinen FAIL (9 Ara): CANCER_LEO {ad} -> isim1_ayni false, girdi FAIL", rc == 1 and oz["girdi"].get("isim1_ayni") is False
            and oz["girdi"].get("PASS") is False, str(oz.get("girdi")))
NNA = dict(fmt="Digital, No Names", bek="Digital, No Names", u_isim=("LEO", "LEO"), u_tag="Two Signs, One Story", **AYNI)
rc, oz, kes, err = kos(alanlar=[dict(ad="Left name", deger=""), dict(ad="Right name", deger=" "), dict(ad="Your message", deger="")], **NNA)
kontrol("bilinen PASS (D2): LEO_LEO No Names, Left / Right bos -> girdi PASS", rc == 0 and oz.get("girdi", {}).get("PASS") is True
        and oz.get("PASS") is True, f"rc={rc} {oz.get('girdi')} {err}")
for ad, al, alan in (("LEO_LEO No Names Left name dolu", [dict(ad="Left name", deger="Milo")], "isim1_ayni"),
                     ("LEO_LEO No Names Right name dolu", [dict(ad="Right name", deger="Harper")], "isim2_ayni")):
    rc, oz, kes, err = kos(alanlar=al, **NNA)
    kontrol(f"bilinen FAIL (D2): {ad}", rc == 1 and oz.get("girdi", {}).get(alan) is False and oz["girdi"].get("dolu_isim_alani_yok") is False, str(oz.get("girdi")))
rc, oz, kes, err = kos(alanlar=[dict(ad="Name under Leo", deger="")], **NNA)
kontrol("bilinen FAIL (D2, inceleme DUSUK 2): LEO_LEO No Names'te bos Name under Leo -> bilinmeyen_alan_yok false",
        rc == 1 and oz.get("girdi", {}).get("bilinmeyen_alan_yok") is False, str(oz.get("girdi")))
rc, oz, kes, err = kos(**dict(NN, alanlar=[dict(ad="Left name", deger="")]))
kontrol("bilinen FAIL (D2): CANCER_LEO No Names'te Left name alani -> bilinmeyen_alan_yok false", rc == 1 and oz.get("girdi", {}).get("bilinmeyen_alan_yok") is False,
        str(oz.get("girdi")))


def poster_isimsiz(sonsuz_x=1500, isimli=False):
    a = np.asarray(poster()).copy(); a[3100:3220, 500:1200] = ZEMIN; a[3100:3220, 2100:2800] = ZEMIN; a[3100:3220, 1500:1800] = ZEMIN
    a[3100:3220, sonsuz_x:sonsuz_x + 300] = GOLD
    if isimli:
        a[3100:3220, 500:1200] = GOLD; a[3100:3220, 2100:2800] = GOLD
    return Image.fromarray(a)
_, o = K.olc(poster_isimsiz(), "A")
kontrol("bilinen PASS: isim_duzen A, isim satirinda tek sonsuz ortada", o.get("PASS") is True and o.get("isim_kume") == 1 and o.get("isim_tek_sonsuz_ortada") is True, str(o))
_, o = K.olc(poster_isimsiz(isimli=True), "A")
kontrol("bilinen FAIL: isim_duzen A ama isimler basili (3 kume)", o.get("PASS") is False and o.get("isim_kume") == 3, str(o))
_, o = K.olc(poster_isimsiz(sonsuz_x=2300), "A")
kontrol("bilinen FAIL: isim_duzen A, sonsuz ortadan kaymis", o.get("PASS") is False and o.get("isim_tek_sonsuz_ortada") is False, str(o))
_, o = K.olc(poster_isimsiz(), "")
kontrol("bilinen FAIL: isimsiz poster, isim_duzen bos (bugunku kural: isim iki yanda)", o.get("PASS") is False, str(o))
_, o = K.olc(poster_isimsiz(), "B")
kontrol("bilinen FAIL: isim_duzen B ama kucuk sembol bandi duruyor (4 bant)", o.get("PASS") is False, str(o))
def poster_b(sonsuz_x=1500, sol=900, sag=2100):
    a = np.asarray(poster()).copy(); a[2750:2900] = ZEMIN; a[3100:3220] = ZEMIN
    a[3100:3220, sol:sol + 300] = GOLD; a[3100:3220, sonsuz_x:sonsuz_x + 300] = GOLD; a[3100:3220, sag:sag + 300] = GOLD
    return Image.fromarray(a)
_, o = K.olc(poster_b(), "B")
kontrol("bilinen PASS: isim_duzen B, tek satir sembol sonsuz sembol, sonsuz ortada", o.get("PASS") is True and o.get("satir_kume") == 3, str(o))
_, o = K.olc(poster_b(sonsuz_x=1800, sag=2500), "B")
kontrol("bilinen FAIL: isim_duzen B, sonsuz ortadan kaymis", o.get("PASS") is False and o.get("sonsuz_ortada") is False, str(o))
_, o = K.olc(poster_isimsiz(), "")
_, o2 = K.olc(poster_b(), "")
kontrol("bilinen FAIL: B posteri, isim_duzen bos (4 bant yok)", o2.get("PASS") is not True and "hata" in o2, str(o2))
_, o = K.olc(poster(), "")
kontrol("bilinen PASS: isimli poster, isim_duzen bos (degismedi)", o.get("PASS") is True, str(o))
rc, oz, kes, err = kos(boy_etsy="11\u2033 \u00d7 14\u2033")
kontrol("bilinen PASS: Etsy Size 11\u2033 \u00d7 14\u2033 bicimi", rc == 0 and oz["girdi"].get("olcu_ayni") is True, f"rc={rc}")
for ad, kw, alan in (("isim2 farki", dict(isim2_etsy="Harpe"), "isim2_ayni"), ("mesaj farki (tek tire)", dict(mesaj_etsy="Always-and Forever Yours"), "mesaj_ayni"),
                     ("renk farki", dict(renk_etsy="Deep Black"), "renk_ayni"), ("olcu farki", dict(boy_etsy="16x20 in"), "olcu_ayni"),
                     ("bos isim", dict(isim1_etsy=""), "isim1_ayni")):
    rc, oz, kes, err = kos(**kw)
    kontrol(f"bilinen FAIL: {ad}", rc == 1 and oz.get("girdi", {}).get(alan) is False, str(oz.get("girdi")))
for ad, kw, bolum in (("yanlis dpi (72)", dict(dpi=72), "teslim"), ("4:2:0 ornekleme", dict(ornek=2), "teslim"),
                      ("onizleme yok", dict(eksik=(f"{KOK_AD}_2000.jpg",)), "onizleme"), ("KAPI.json yok", dict(eksik=("KAPI.json",)), "uretim_kapilari"),
                      ("eski kosunun KAPI.json'u (bayt tutmaz)", dict(kapi_eski=True), "uretim_kapilari")):
    rc, oz, kes, err = kos(**kw)
    kontrol(f"bilinen FAIL: {ad}", rc == 1 and oz.get(bolum, {}).get("PASS") is False, f"rc={rc} {oz.get(bolum)} {err}")
rc, oz, kes, err = kos(eksik=(f"{KOK_AD}_11x14.jpg",))
kontrol("bilinen FAIL: teslim dosyasi yok", rc == 1 and oz.get("teslim", {}).get("PASS") is False and oz.get("kirmizi_nokta", {}).get("PASS") is False)
rc, oz, kes, err = kos(uretim_kosu="888")
kontrol("bilinen FAIL: SURE.json kosu no farkli", rc == 1 and oz.get("uretim_kapilari", {}).get("kosu_ayni") is False)
rc, oz, kes, err = kos(uretim_kosu="777")
kontrol("bilinen PASS: SURE.json kosu no ayni", rc == 0 and oz.get("uretim_kapilari", {}).get("kosu_ayni") is True)
rc, oz, kes, err = kos(fmt="Something Else")
kontrol("bilinen FAIL: bilinmeyen Format", rc == 1 and oz.get("girdi", {}).get("PASS") is False and oz["girdi"].get("format_gecerli") is False)
rc, oz, kes, err = kos(nokta=(3300 - 3, 2000))
kn = oz.get("kirmizi_nokta", {})
kontrol("bilinen FAIL: sag kenarda sentetik kirmizi 3x2 nokta", rc == 1 and kn.get("PASS") is False and kn.get("sag", {}).get("piksel", 0) > 0
        and kn["sag"]["kutu"][0] >= 3300 - 10, str(kn))
rc, oz, kes, err = kos(nokta=(5, 1000))
kontrol("bilinen FAIL: sol kenarda kirmizi nokta", rc == 1 and oz.get("kirmizi_nokta", {}).get("sol", {}).get("piksel", 0) > 0)
# 22 Kas Serdar karari (KARARLAR_20261122_36, P1): BASKI karari main gibi yalniz kenar seridi; tum goruntu ton sayimi baskida BILGI. DIJITAL karar verir.
rc, oz, kes, err = kos(nokta=(3300 - 13, 2000))
kn = oz.get("kirmizi_nokta", {})
kontrol("22 Kas P1 bilinen PASS: BASKI, kenardan 13 px iceride nokta -> kenar 0, tum goruntu yalniz bilgi (ton_kume_bilgi >= 1), PASS",
        rc == 0 and kn.get("sag", {}).get("piksel", 1) == 0 and kn.get("tum_goruntu_ton_piksel", 0) > 0 and kn.get("ton_kume_bilgi", 0) >= 1
        and kn.get("tum_goruntu_karar") is False and kn.get("PASS") is True, str(kn))
rc, oz, kes, err = kos(nokta=(1600, 2300))
kn = oz.get("kirmizi_nokta", {})
kontrol("22 Kas P1 bilinen PASS: BASKI, ic kirmizi nokta -> yalniz bilgi, PASS (main davranisi)", rc == 0 and kn.get("PASS") is True
        and kn.get("ton_kume_bilgi", 0) >= 1 and kn.get("tum_goruntu_ton_kutu", [0])[0] >= 1590, str(kn))
rc, oz, kes, err = kos(nokta=(3300 - 13, 2000), fmt="Digital File", bek="Digital File")
kn = oz.get("kirmizi_nokta", {})
kontrol("bilinen FAIL: DIJITAL, kenardan 13 px iceride nokta -> tum goruntu ton karari FAIL",
        rc == 1 and kn.get("sag", {}).get("piksel", 1) == 0 and kn.get("tum_goruntu_karar") is True and kn.get("ton_kume_buyuk", 0) >= 1
        and kn.get("PASS") is False, str(kn))
rc, oz, kes, err = kos(nokta=(1600, 2300), fmt="Digital File", bek="Digital File")
kn = oz.get("kirmizi_nokta", {})
kontrol("bilinen FAIL: DIJITAL, kenar disi (ic) kirmizi nokta FAIL", rc == 1 and kn.get("PASS") is False
        and kn.get("tum_goruntu_ton_piksel", 0) > 0 and kn.get("tum_goruntu_ton_kutu", [0])[0] >= 1590, str(kn))
# 21 Kas (GOREV SIPARIS_HATTI_DIJITAL 2): GERCEK Midnight Blue altini (sahte isimli 20 Kas deneme onizlemesinden kesit, test_veri):
# eski olcut altinda yuzlerce piksel sayar (kor), ton olcutu 0 -> PASS; ayni goruntuye gomulu kirmizi noktalar FAIL.
import io  # noqa: E402
ALTIN = Path(__file__).resolve().parent / "test_veri" / "mb_altin_sahte_isim.jpg"
im0 = Image.open(ALTIN).convert("RGB")
kn = K.kirmizi_tara(im0)
kontrol("bilinen PASS: gercek MB altini (eski olcut ic sayaci > 0, ton olcutu 0)", kn["PASS"] is True and kn["tum_goruntu_piksel"] > 100
        and kn["tum_goruntu_ton_piksel"] == 0, str({k: kn[k] for k in ("tum_goruntu_piksel", "tum_goruntu_ton_piksel", "PASS")}))
a = np.asarray(im0).copy(); a[300, 400] = (220, 40, 40)
bb = io.BytesIO(); Image.fromarray(a).save(bb, "JPEG", quality=95, subsampling=0)
kn = K.kirmizi_tara(Image.open(bb), dijital=True)
kontrol("bilinen KOR ALAN (belgelenir): 1x1 tek kirmizi piksel (< 3 px kume) karar vermez, sayilir", kn["PASS"] is True and kn["tum_goruntu_ton_piksel"] > 0, str(kn.get("ton_kume_alanlari")))
a = np.asarray(im0).copy()
for i, (x, y) in enumerate(((50, 50), (700, 60), (60, 1000), (780, 1040), (420, 820))):
    a[y, x] = (220, 40, 40)                                           # tam cozunurlukte gorulen DAGINIK tek pikseller (21 Kas uctan uca)
bb = io.BytesIO(); Image.fromarray(a).save(bb, "JPEG", quality=95, subsampling=0)
kn = K.kirmizi_tara(Image.open(bb), dijital=True)
kontrol("bilinen PASS: 5 daginik tek piksel (yanlis FAIL veren durum) -> PASS", kn["PASS"] is True and kn["ton_kume_buyuk"] == 0, str(kn.get("ton_kume_alanlari")))
for ad, (x, y), (w, h), renk in (("2x2 ic", (400, 300), (2, 2), (220, 40, 40)), ("3x3 altina degen", (14, 690), (3, 3), (210, 35, 35)),
                                 ("koyu kirmizi 2x2", (700, 900), (2, 2), (140, 20, 25)), ("sag kenar 3x2", (817, 500), (3, 2), (200, 30, 30))):
    a = np.asarray(im0).copy(); a[y:y + h, x:x + w] = renk
    bb = io.BytesIO(); Image.fromarray(a).save(bb, "JPEG", quality=95, subsampling=0)
    kn = K.kirmizi_tara(Image.open(bb), dijital=True)
    kontrol(f"bilinen FAIL: gercek MB altini + kirmizi nokta ({ad}), dijital", kn["PASS"] is False and kn["ton_kume_buyuk"] > 0, str(kn.get("ton_kume_alanlari")))
    kb = K.kirmizi_tara(Image.open(bb))
    kenar_degdi = any(kb[s_]["piksel"] for s_ in ("sol", "sag", "ust", "alt"))
    kontrol(f"22 Kas P1: ayni nokta BASKI -> karar yalniz kenar seridi ({ad}: kenar {'var -> FAIL' if kenar_degdi else 'yok -> PASS, bilgi'})",
            kb["PASS"] is (not kenar_degdi) and kb["ton_kume_buyuk"] == 0 and kb.get("ton_kume_bilgi", 0) >= 1, str({k: kb.get(k) for k in ("ton_kume_bilgi", "sag", "PASS")}))
# 22 Kas P1: BASKI karari main (eb6dcec2) kirmizi_tara ile AYNI olmali. Asagidaki main_kenar = eb6dcec2 kesit_olcum.kirmizi_tara karar satirlarinin kopyasi.
def main_kenar(im):
    a = np.asarray(im.convert("RGB")).astype(np.int16); H, W = a.shape[:2]; k = K.KENAR_PX
    m = ((a[..., 0] - a[..., 1]) > K.ESIK_KIRMIZI) & ((a[..., 0] - a[..., 2]) > K.ESIK_KIRMIZI)
    return int(sum(m[y0:y1, x0:x1].sum() for x0, y0, x1, y1 in ((0, 0, k, H), (W - k, 0, W, H), (0, 0, W, k), (0, H - k, W, H)))) == 0


esler = []
for ad, (x, y), (w, h), renk in (("temiz", (0, 0), (0, 0), (0, 0, 0)), ("ic 2x2", (400, 300), (2, 2), (220, 40, 40)), ("sol kenar 2x2", (3, 400), (2, 2), (220, 40, 40)),
                                 ("alt kenar 3x3", (300, im0.size[1] - 4), (3, 3), (210, 35, 35)), ("kenardan 11 px", (11, 600), (3, 3), (220, 40, 40))):
    a = np.asarray(im0).copy(); a[y:y + h, x:x + w] = renk
    bb = io.BytesIO(); Image.fromarray(a).save(bb, "JPEG", quality=95, subsampling=0)
    esler.append((ad, K.kirmizi_tara(Image.open(bb))["PASS"], main_kenar(Image.open(bb))))
kontrol("22 Kas P1: BASKI kirmizi nokta karari main (eb6dcec2) ile ayni (5 durum, en az 1 PASS ve 1 FAIL)", all(b == m for _, b, m in esler)
        and {m for _, _, m in esler} == {True, False}, str(esler))
# 21 Kas Serdar karari (KARARLAR_20261121_119, a): DIJITAL dosyada oge kenarina bitisik <= 5 px koyu kirmizi sacak bilgi; ic nokta ve > 5 px FAIL;
# BASKI degismez. Dosyalar uretimdeki dijital tablolarla (halka_kodla.tablolar, C3 / C4) kodlanir.
sys.path.insert(0, str(Path(__file__).resolve().parent / "halka_yama"))
import halka_kodla as KD  # noqa: E402
A0 = np.asarray(im0).copy()
og = K.oge_maskesi(A0.astype(np.int16))
ys_, xs_ = np.nonzero(og[600:760, 0:820]); ys_ = ys_ + 600                 # isim satiri: altin harf kenari (sag komsu koyu)
kenar = next((int(x), int(y)) for y, x in zip(ys_, xs_) if x + 4 < 820 and not og[y, x + 1:x + 4].any() and A0[y, x + 2:x + 4].max() < 60)


def kodla_tara(a, lq, cq, dijital):
    bb = io.BytesIO(); Image.fromarray(a).save(bb, "JPEG", qtables=KD.tablolar(lq, cq), subsampling=0); return K.kirmizi_tara(Image.open(bb), dijital=dijital)


for lq, cq in ((85, 3), (80, 4)):
    temiz = kodla_tara(A0.copy(), lq, cq, True)
    kontrol(f"bilinen PASS: L{lq}_C{cq} temiz gercek MB altini (dijital)", temiz["PASS"] is True, str(temiz.get("ton_kume_alanlari")))
    x0, y0 = kenar
    a = A0.copy(); a[y0:y0 + 2, x0 + 1:x0 + 3] = (95, 15, 15)                 # 2x2 = 4 px koyu kirmizi, altin kenarina bitisik
    kn = kodla_tara(a, lq, cq, True)
    kontrol(f"bilinen PASS (Serdar 21 Kas a): L{lq}_C{cq} altin kenarinda 4 px koyu kirmizi sacak, dijital -> bilgi", kn["PASS"] is True
            and kn.get("ton_sacak_bilgi", 0) >= 1, str({k: kn.get(k) for k in ("ton_kume_alanlari", "ton_sacak_bilgi", "ton_kume_buyuk")}))
    kb = kodla_tara(a, lq, cq, False)
    kontrol(f"22 Kas P1: ayni sacak BASKI yolunda -> tum goruntu yalniz bilgi (ton_kume_bilgi >= 1), PASS", kb["PASS"] is True
            and kb.get("ton_kume_bilgi", 0) >= 1 and kb.get("tum_goruntu_karar") is False, str(kb.get("ton_kume_alanlari")))
    a = A0.copy(); a[1020:1022, 650:653] = (85, 15, 15)                        # ic bolge, oge yok: 3x2 koyu kirmizi
    ki = kodla_tara(a, lq, cq, True)
    kontrol(f"bilinen FAIL: L{lq}_C{cq} ic bolgede 3x2 koyu kirmizi nokta, dijital", ki["PASS"] is False and ki.get("ton_kume_buyuk", 0) >= 1,
            str({k: ki.get(k) for k in ("ton_kume_alanlari", "ton_sacak_bilgi", "ton_kume_buyuk")}))
    a = A0.copy(); a[y0 - 1:y0 + 3, x0 + 1:x0 + 5] = (95, 15, 15)             # 4x4 = 16 px, kenarda ama > 5 px
    kg = kodla_tara(a, lq, cq, True)
    kontrol(f"bilinen FAIL: L{lq}_C{cq} altin kenarinda > 5 px kume, dijital", kg["PASS"] is False and kg.get("ton_kume_buyuk", 0) >= 1,
            str({k: kg.get(k) for k in ("ton_kume_alanlari", "ton_sacak_bilgi", "ton_kume_buyuk")}))
# beyaz yildiz kenari (uctan uca sacaklarin yeri) + parlak kirmizi + turuncu hale (inceleme 21 Kas)
for lq, cq in ((85, 3), (80, 4)):
    a = A0.copy(); a[1000:1002, 400:403] = (235, 235, 230); a[1002:1004, 401:403] = (95, 15, 15)        # 3x2 beyaz yildiz + alti 2x2 koyu kirmizi
    kn = kodla_tara(a, lq, cq, True)
    kontrol(f"bilinen PASS: L{lq}_C{cq} BEYAZ YILDIZ kenarinda 4 px koyu kirmizi sacak, dijital", kn["PASS"] is True and kn.get("ton_sacak_bilgi", 0) >= 1,
            str({k: kn.get(k) for k in ("ton_kume_alanlari", "ton_sacak_bilgi", "ton_kume_buyuk")}))
    a = A0.copy(); a[1000:1002, 400:403] = (235, 235, 230); a[1003:1005, 401:403] = (220, 40, 40)      # parlak kirmizi, yildizdan 1 px
    kn = kodla_tara(a, lq, cq, True)
    kontrol(f"bilinen FAIL: L{lq}_C{cq} yildiz yaninda PARLAK kirmizi 2x2, dijital", kn["PASS"] is False and kn.get("ton_kume_buyuk", 0) >= 1,
            str({k: kn.get(k) for k in ("ton_kume_alanlari", "ton_sacak_bilgi", "ton_kume_buyuk")}))
    a = A0.copy(); a[1018:1024, 648:654] = (235, 110, 40); a[1020:1022, 650:652] = (210, 30, 30)       # ic: turuncu halkali PARLAK kirmizi 2x2
    kn = kodla_tara(a, lq, cq, True)
    kontrol(f"bilinen FAIL: L{lq}_C{cq} turuncu halkali PARLAK kirmizi ic nokta (R > 130), dijital", kn["PASS"] is False,
            str({k: kn.get(k) for k in ("ton_kume_alanlari", "ton_sacak_bilgi", "ton_kume_buyuk")}))
    for halka, ad in (((235, 110, 40), "~21"), ((235, 145, 50), "~31")):      # B' (Serdar 22 Kas): koyu nokta kendi turuncu halkasinda = KOR ALAN
        a = A0.copy(); a[1018:1024, 648:654] = halka; a[1020:1022, 650:652] = (110, 20, 20)
        kn = kodla_tara(a, lq, cq, True)
        kontrol(f"bilinen KOR ALAN (belgelenir, Serdar 22 Kas B'): L{lq}_C{cq} ton {ad} turuncu halkali KOYU kirmizi ic nokta sacak sayilir", kn["PASS"] is True,
                str({k: kn.get(k) for k in ("ton_kume_alanlari", "ton_sacak_bilgi", "ton_kume_buyuk")}))
a = np.asarray(im0).copy(); a[300:303, 600:603] = (230, 90, 40)
bb = io.BytesIO(); Image.fromarray(a).save(bb, "JPEG", quality=95, subsampling=0)
kontrol("bilinen KOR ALAN (belgelenir): turuncu-kirmizi (ton ~16) ic noktayi ton olcutu yakalamaz", K.kirmizi_tara(Image.open(bb), dijital=True)["PASS"] is True)
rc, oz, kes, err = kos(W=2400, H=3000)
kontrol("bilinen FAIL: yanlis olcu (2400x3000)", rc == 1 and oz.get("teslim", {}).get("PASS") is False)
rc, oz, kes, err = kos(isim1_etsy="Mila")
kontrol("bilinen FAIL: isim1 Etsy okumasiyla harf harf ayni degil", rc == 1 and oz.get("girdi", {}).get("isim1_ayni") is False)
rc, oz, kes, err = kos(kapi=False)
kontrol("bilinen FAIL: uretim kapisi FAIL", rc == 1 and oz.get("uretim_kapilari", {}).get("PASS") is False)
kontrol("boyut siniri (Serdar karar 1): Print 100 MB, Digital File 20 MB, bilinmeyen 20 MB",
        KO_SINIR("Print") == 100_000_000 and KO_SINIR("Digital File") == 20_000_000 and KO_SINIR("") == 20_000_000)
# onizleme denetimi (V2B ORTA bulgu): gercek fonksiyon, bilinen PASS + bilinen FAIL (kendi urettigi dosyaya bagli degil)
sys.path.insert(0, str(BETIK.parent)); import kesit_olcum as KO  # noqa: E402
with tempfile.TemporaryDirectory() as td:
    td = Path(td); tes = td / "t.jpg"; poster().save(tes, quality=95, subsampling=0)
    with Image.open(tes) as a:
        a.resize((1571, 2000), Image.LANCZOS).save(td / "iyi.jpg", quality=92)
        a.resize((1257, 1600), Image.LANCZOS).save(td / "kucuk.jpg", quality=92)
    poster(800, 1200).resize((1333, 2000)).save(td / "ana23.jpg", quality=92)                        # 2:3 ana kopyadan (yanlis kaynak)
    p2 = poster(nokta=None); Image.fromarray(np.asarray(p2)[::-1].copy()).resize((1571, 2000)).save(td / "baska.jpg", quality=92)  # ayni oran, baska icerik
    Image.new("RGB", (1571, 2000), ZEMIN).save(td / "bos.jpg", quality=92)
    KO.onizleme_yap(tes, td / "yap.jpg")
    with Image.open(td / "yap.jpg") as q:
        kontrol("onizleme_yap: 1571x2000, 300 dpi, kroma tablosu tum 1, 4:4:4", q.size == (1571, 2000) and tuple(round(v) for v in q.info.get("dpi", (0, 0))) == (300, 300)
                and set(q.quantization[1]) == {1} and q.layer[0][1:3] == q.layer[1][1:3], str((q.size, q.info.get("dpi"))))
    # 23 Ara: egik altin kenar onizlemede duz kalir (BOX tam kat olmayan boyda dalgalandiriyordu; Milo + Noah 11x14 onizlemesi)
    def dalga(yol, boy):                                          # egik kenarin satir satir yeri, dogrudan en cok sapma (px)
        g = (np.asarray(Image.open(yol).convert("L"), np.float32) - 60) / 140; y_ = np.arange(200, 1800)
        m = (boy[0] * .25 + y_ * .3).astype(int)                  # yalniz kenarin +-8 px'i: zemindeki titresim toplama girmesin
        x_ = np.array([a - 8 + g[b, a - 8:a + 8].sum() for a, b in zip(m, y_)])
        return float(np.abs(x_ - np.polyval(np.polyfit(y_, x_, 1), y_)).max()) if g.shape == (boy[1], boy[0]) else 99.0
    for en_, boy_ in ((1500, 2100), (3300, 4200)):
        X_, Y_ = np.meshgrid(np.arange(en_, dtype=np.float32), np.arange(boy_, dtype=np.float32))
        Image.fromarray((60 + 140 * np.clip(en_ * .25 + Y_ * .3 - X_, 0, 1)).astype(np.uint8)).convert("RGB").save(td / "egik.png")
        hedef_ = (round(en_ * 2000 / boy_), 2000); KO.onizleme_yap(td / "egik.png", td / "egik.jpg")
        Image.open(td / "egik.png").resize(hedef_, Image.BOX).save(td / "egik_box.png")
        d1, d2 = dalga(td / "egik.jpg", hedef_), dalga(td / "egik_box.png", hedef_)
        kontrol(f"onizleme kenari duz ({en_}x{boy_}): sapma < 0.2 px; bilinen FAIL eski BOX", d1 < 0.2 <= d2, f"{d1:.2f} {d2:.2f}")
    kontrol("onizleme_yap ciktisi denetimden gecer", KO.onizleme_denetle(tes, td / "yap.jpg")["musteri_PASS"] is True)
    d = KO.onizleme_denetle(tes, td / "iyi.jpg")
    kontrol("onizleme denetimi bilinen PASS: teslimden 1571x2000", d["musteri_PASS"] is True and d["musteri_icerik_fark"] < 4, str(d))
    for ad, f in (("uzun kenar 1600", "kucuk.jpg"), ("2:3 ana kopyadan", "ana23.jpg"), ("ayni oran baska icerik (ters)", "baska.jpg"), ("duz zemin", "bos.jpg")):
        d = KO.onizleme_denetle(tes, td / f)
        kontrol(f"onizleme denetimi bilinen FAIL: {ad}", d["musteri_PASS"] is False, str(d))

# 9 Ara 2026 (saglik testi): mesaj merkezi yildiz lekesini saymaz (kesit_olcum.mesaj_sapma). Gercek vaka 8 Ara AQUARIUS_PISCES MB 16x24:
# ortali mesaj + mesaj satirinda 381 px yildiz (esik W^2 * 3e-5 = 691 px, W 4800) -> eski olcum 0.159 > 0.15 (yanlis FAIL). Esik 0.15 AYNEN.
def poster_mesaj(mx0=1300, mx1=2000, ek=None):
    a = np.asarray(poster()).copy(); a[3550:3650] = ZEMIN; a[3550:3650, mx0:mx1] = GOLD
    if ek:                                                      # (x0, y0, w, h): yildiz ya da mesaj parcasi
        x0, y0, w, h = ek; a[y0:y0 + h, x0:x0 + w] = GOLD
    return Image.fromarray(a)
YILDIZ_ESIK = K.ESIK_MUREKKEP * 3300 * 3300 / 10                # 326.7 px (W 3300)
_, o = K.olc(poster_mesaj(ek=(3200, 3590, 14, 14)), "")         # 196 px yildiz, ortali mesaj (1300-2000, merkez 1650 = W/2)
kontrol("bilinen PASS (9 Ara): ortali mesaj + mesaj satirinda yildiz (196 px < esik) -> sapma 0, PASS",
        o.get("PASS") is True and o.get("mesaj_merkez_sapma_W") == 0.0 and o.get("mesaj_bant_x") == [1300, 3214], str(o))
bx = o.get("mesaj_bant_x") or [0, 0]                              # kodun olctugu bant araligi: eski olcum (bandin tamami) yanlis FAIL verirdi
kontrol("eski olcum bu vakada yanlis FAIL verirdi (kodun olctugu bant x araligi merkezi 0.184 W kaydirir)",
        round(abs((bx[0] + bx[1]) / 2 - 1650) / 3300, 3) > 0.15, str(bx))
# cok kumeli mesaj (inceleme 9 Ara 7b): 3 kelime blogu, aralarda W/50 (66 px) ustu bosluk + yildiz; uc kumeler min/max olmali
a = np.asarray(poster_mesaj(1100, 1400, ek=(3200, 3590, 14, 14))).copy(); a[3550:3650, 1500:1800] = GOLD; a[3550:3650, 1900:2200] = GOLD
_, o = K.olc(Image.fromarray(a), "")
kontrol("bilinen PASS (9 Ara): 3 kumeli ortali mesaj (1100-2200) + yildiz -> mesaj_x [1100, 2200], sapma 0",
        o.get("PASS") is True and o.get("mesaj_merkez_sapma_W") == 0.0 and o.get("mesaj_x") == [1100, 2200], str(o))
a = np.asarray(poster_mesaj(1900, 2200, ek=(200, 3590, 14, 14))).copy(); a[3550:3650, 2300:2600] = GOLD; a[3550:3650, 2700:3000] = GOLD
_, o = K.olc(Image.fromarray(a), "")
kontrol("bilinen FAIL (9 Ara): 3 kumeli kaymis mesaj (1900-3000) + karsi tarafta yildiz", o.get("PASS") is False
        and o.get("mesaj_x") == [1900, 3000] and o.get("mesaj_merkez_sapma_W") > 0.15, str(o))
# kume yoksa eski olcume dusme dali (inceleme 9 Ara 7c): bantta yalniz esik alti lekeler -> bandin tamami (x0, x1) kullanilir
mm = np.zeros((200, 3300), bool); mm[50:60, 1000:1010] = True; mm[50:60, 3000:3010] = True
oo = {}
sp = K.mesaj_sapma(mm, (40, 70, int(mm.sum()), 1000, 3010), 3300, oo)
kontrol("kume yoksa eski olcum: mesaj_x = bant [1000, 3010], sapma 0.108", oo.get("mesaj_x") == [1000, 3010] and sp == 0.108, str((sp, oo)))
_, o = K.olc(poster_mesaj(2300, 3000), "")
kontrol("bilinen FAIL (9 Ara): mesaj gercekten kaymis (merkez 2650), yildiz yok", o.get("PASS") is False and o.get("mesaj_merkez_sapma_W") > 0.15, str(o))
_, o = K.olc(poster_mesaj(2300, 3000, ek=(200, 3590, 14, 14)), "")
kontrol("bilinen FAIL (9 Ara): mesaj kaymis + karsi tarafta yildiz (yildiz kaymayi gizlemez)",
        o.get("PASS") is False and o.get("mesaj_merkez_sapma_W") > 0.15, str(o))
_, o = K.olc(poster_mesaj(ek=(3200, 3570, 40, 40)), "")         # 1600 px > esik: yildiz degil, mesaj parcasi sayilir
kontrol("bilinen FAIL (9 Ara, sinir): yildiz esigini asan parca (1600 px) ayni yerde -> mesajin parcasi, FAIL",
        o.get("PASS") is False and o.get("mesaj_merkez_sapma_W") > 0.15 and 1600 > YILDIZ_ESIK, str(o))
_, o = K.olc(poster_mesaj(ek=(3200, 3590, 18, 18)), "")         # 324 px: esigin hemen alti
_, o2 = K.olc(poster_mesaj(ek=(3200, 3590, 19, 18)), "")        # 342 px: esigin hemen ustu
kontrol("sinir (9 Ara): 324 px yildiz sayilmaz (PASS), 342 px parca sayilir (FAIL)", o.get("PASS") is True and o2.get("PASS") is False
        and 324 < YILDIZ_ESIK < 342, str((o.get("mesaj_merkez_sapma_W"), o2.get("mesaj_merkez_sapma_W"))))
def poster_b_mesaj(ek=None, mx0=1300, mx1=2000):
    a = np.asarray(poster_b()).copy(); a[3550:3650] = ZEMIN; a[3550:3650, mx0:mx1] = GOLD
    if ek:
        x0, y0, w, h = ek; a[y0:y0 + h, x0:x0 + w] = GOLD
    return Image.fromarray(a)
_, o = K.olc(poster_b_mesaj(ek=(3200, 3590, 14, 14)), "B")
kontrol("bilinen PASS (9 Ara): isim_duzen B, ortali mesaj + yildiz", o.get("PASS") is True and o.get("mesaj_merkez_sapma_W") == 0.0, str(o))
_, o = K.olc(poster_b_mesaj(ek=(3200, 3570, 40, 40)), "B")
kontrol("bilinen FAIL (9 Ara): isim_duzen B, esigi asan parca", o.get("PASS") is False and o.get("mesaj_merkez_sapma_W") > 0.15, str(o))

print("kesit_olcum testi: %d FAIL" % len(HATA))
sys.exit(1 if HATA else 0)
