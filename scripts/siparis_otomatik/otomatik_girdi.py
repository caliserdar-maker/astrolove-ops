#!/usr/bin/env python3
"""Siparis otomasyonu GIRDI + YONLENDIRME (5 Ara 2026; KARARLAR_20261205_51/52/69/71). DEGER BASMAZ: once ::add-mask::, sonra yalniz
True/False, alan adi ve sebep.

Iki kaynak TEK hatta birlesir (KARARLAR_52: test ve gercek siparis tek hat):
  degisken  DEGISKEN_JSON RECEIPT KISISEL_OUT
      Serdar'in form degiskenleri (burc1, isim1, burc2, isim2, mesaj duz metin, renk, olcu, teslim) -> Etsy okumasiyla AYNI bicimde KISISEL.json
      (siparis_kisisel.py ozet() semasi: receipt_id, kalemler[listing_id, sku, adet, varyasyon[ad, deger]], + kaynak="degisken").
      Ilan no data/pod/pod78_ids.csv'den (cift). Format: teslim baski -> "Printed, Your Names", dijital -> "Digital, Your Names"
      (KARARLAR_71: format sorulmaz, varsayilan baski).
  karar     KISISEL_JSON RECEIPT KARAR_OUT ISTEK_OUT
      KISISEL.json (Etsy ya da degisken) -> cift (ilan no'dan), renk (Color), olcu (Size), Format, teslim; yol_sec ile uretim yolu;
      sonra GERCEK Etsy girdi kapisi siparis_v2_girdi.main (tum kurallari: kalem 1, adet 1, isim alanlari ciftin burclari, isimler
      dolu, mesaj dolu / <= 35 / tek satir, renk / olcu / format ayni, bilinmeyen alan yok, ilan cifti, No Names kurallari) --adet-zorunlu
      ile kosar. Tek fark: siparis_v2_girdi'nin renk listesi (MB, PW) ve PW-yalniz-baski kurali bu cagrida 5 renge acilir, cunku renk
      + teslim -> yol karari ortak.yol_sec'te (siparis-giris yolunun onayli renkleri) verilir; siparis_v2 yolundaki kosu ayni kapiyi
      KENDI kisitli listesiyle bir kez daha kosar (savunma derinligi). Kapi esikleri DEGISMEZ.
      Belirsiz / eksik / kural disi -> cikis 2, KARAR_OUT {"belirsiz": true, "sebep": [...]} (deger yok): URETILMEZ, "Serdar degisken
      yazsin" kaydi is akisinda yazilir. Cikis 0 = KARAR_OUT {yol, cift, renk, olcu, fmt, teslim, no_names} + ISTEK_OUT (kisisel; yalniz
      runner'da, umask 077).
"""
import json
import os
import re
import sys
from pathlib import Path

KOK = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(KOK / "scripts" / "siparis_onizle"))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import siparis_v2_girdi as G  # noqa: E402   (gercek kapi; tek kaynak)
from kesit_olcum import isim_alanlari, kanonik_varyasyon, olcu_oku  # noqa: E402
from siparis_v2_on_denetim import BASKI, DIJITAL, FORMATLAR, NONAME_FMT  # noqa: E402
from ortak import OLCULER, RENKLER, YOL_GIRIS, maske, yol_sec  # noqa: E402

BURCLAR = ("ARIES", "TAURUS", "GEMINI", "CANCER", "LEO", "VIRGO", "LIBRA", "SCORPIO", "SAGITTARIUS", "CAPRICORN", "AQUARIUS", "PISCES")
FMT_TESLIM = {"baski": "Printed, Your Names", "dijital": "Digital, Your Names"}   # 5 Ara canli Etsy adlari (KARARLAR_68)
STANDART = ("Format", "Color", "Primary color", "Size")


def renk_etsy(renk):
    return renk.replace("_", " ").title()                      # MIDNIGHT_BLUE -> Midnight Blue (renk_ayni: upper + '_' ile geri doner)


def olcu_etsy(olcu):
    return olcu if olcu.startswith("A") else f"{olcu} in"


def ilan_bul(cift):
    import csv
    for r in csv.DictReader(open(G.ILANLAR, encoding="utf-8")):
        if r["cift"].strip().upper() == cift:
            return str(r["listing_id"]).strip()
    return ""


def degisken(dj, receipt, cikti):
    """Form degiskenleri (burc1, isim1, burc2, isim2, mesaj duz metin, renk, olcu, teslim) -> KISISEL.json (Etsy semasi).
    isim1 = 1. burcun ismi: cift alfabetik siralanir (CANCER_LEO), isimler burcuyla birlikte yer degistirir (alfabetik ilk burc solda)."""
    d = json.loads(Path(dj).read_text(encoding="utf-8"))
    ham = {k: str(d.get(k) or "") for k in ("burc1", "burc2", "isim1", "isim2", "mesaj", "renk", "olcu", "teslim")}
    for t in G.maskeler([ham["isim1"], ham["isim2"], ham["mesaj"]]):   # ONCE maske
        print(maske(t))
    sebep = []
    b1, b2 = ham["burc1"].upper(), ham["burc2"].upper()
    if b1 not in BURCLAR or b2 not in BURCLAR:
        sebep.append("burc1 / burc2 12 burctan biri olmali")
    i1, i2 = ham["isim1"], ham["isim2"]
    if b1 > b2:                                               # alfabetik: isim burcuyla birlikte yer degistirir
        b1, b2, i1, i2 = b2, b1, i2, i1
    cift = f"{b1}_{b2}"
    for ad, v in (("isim1", i1), ("isim2", i2), ("mesaj", ham["mesaj"])):
        if re.search("[\r\n\x0b\x0c\x85\u2028\u2029]", v):
            sebep.append(f"{ad} tek satir olmali")
    teslim = ham["teslim"] or "baski"                          # KARARLAR_71: varsayilan baski kalitesi
    if teslim not in FMT_TESLIM:
        sebep.append("teslim baski | dijital")
    if ham["renk"] not in RENKLER:
        sebep.append("renk " + " | ".join(RENKLER))
    if ham["olcu"] not in OLCULER:
        sebep.append("olcu " + " | ".join(OLCULER))
    lid = ilan_bul(cift) if not sebep else ""
    if not sebep and not lid:
        sebep.append("cift pod78_ids.csv'de yok")
    if sebep:
        print("DEGISKEN", json.dumps({"PASS": False, "sebep": sebep}, ensure_ascii=False))
        return 2
    a1, a2 = isim_alanlari(b1, b2)
    var = [{"ad": "Format", "deger": FMT_TESLIM[teslim]}, {"ad": "Color", "deger": renk_etsy(ham["renk"])},
           {"ad": "Size", "deger": olcu_etsy(ham["olcu"])}, {"ad": a1, "deger": i1}, {"ad": a2, "deger": i2},
           {"ad": "Your message", "deger": ham["mesaj"]}]
    o = {"receipt_id": int(receipt), "kaynak": "degisken", "kalemler": [{"listing_id": int(lid), "sku": None, "adet": 1, "varyasyon": var}]}
    old = os.umask(0o077)
    try:
        Path(cikti).write_text(json.dumps(o, ensure_ascii=False, indent=1), encoding="utf-8")
    finally:
        os.umask(old)
    print("DEGISKEN", json.dumps({"PASS": True, "cift": cift, "teslim": teslim, "format": FMT_TESLIM[teslim]}))
    return 0


def _belirsiz(cikti, sebep):
    Path(cikti).write_text(json.dumps({"belirsiz": True, "sebep": sebep}, ensure_ascii=False), encoding="utf-8")
    print("KARAR", json.dumps({"belirsiz": True, "sebep": sebep}, ensure_ascii=False))
    return 2


ESKI_ISIM = re.compile(r"[A-Za-z][A-Za-z -]{0,19}")   # siparis-dijital.yml Girdi denetimi (CI / WP eski yol) ile AYNI kural, uretimden ONCE


def ek_kapilar(ist, yol, renk):
    """(1) Glif kapisi (KARARLAR_77 madde 3, sikilastirma): isim (BUYUK bicim dahil) Cinzel, mesaj EBGaramond-Italic cmap'inde olmali.
    Yazi tipleri FONT_KOK'tan (d2b414ee motor_gpt/font); yoksa SystemExit (fail-closed, uretim yok). (2) CI / WP eski yol isim kurali.
    Doner sebep listesi (deger yok)."""
    import base64
    from glif_kapi import eksik_glifler
    fk = os.environ.get("FONT_KOK", "")
    isim_f, tag_f = Path(fk) / "Cinzel.ttf", Path(fk) / "EBGaramond-Italic.ttf"
    if not (fk and isim_f.is_file() and tag_f.is_file()):
        raise SystemExit("::error::FONT_KOK yazi tipleri yok: glif kapisi kosamaz, URETIM YOK")
    mesaj = base64.b64decode(ist.get("mesaj_b64") or "").decode("utf-8")
    sebep = []
    for ad in ("isim1", "isim2"):
        n = eksik_glifler(ist.get(ad, ""), isim_f, buyuk=True)
        if n:
            sebep.append(f"{ad}: glif yok ({n} karakter yazi tipinde yok)")
    n = eksik_glifler(mesaj, tag_f)
    if n:
        sebep.append(f"mesaj: glif yok ({n} karakter yazi tipinde yok)")
    if yol == YOL_GIRIS and renk in ("CHAMPAGNE_IVORY", "WARM_PARCHMENT"):
        for ad in ("isim1", "isim2"):
            if not ESKI_ISIM.fullmatch(ist.get(ad, "")):
                sebep.append(f"{ad}: eski yol (CI / WP) kurali yalniz A-Z harf, bosluk, tire, en fazla 20")
    return sebep


def karar(kj, receipt, cikti, istek):
    k = json.loads(Path(kj).read_text(encoding="utf-8"))
    kal = k.get("kalemler") or []
    for x in kal:                                              # ONCE maske: standart disi her varyasyon degeri (isim, mesaj, bilinmeyen)
        for v in x.get("varyasyon") or []:
            if v.get("ad") not in STANDART and v.get("deger"):
                for t in G.maskeler([str(v["deger"])]):
                    print(maske(t))
    if str(receipt) and str(k.get("receipt_id")) != str(receipt):
        return _belirsiz(cikti, ["KISISEL receipt_id girdiyle ayni degil"])
    if len(kal) != 1:
        return _belirsiz(cikti, ["kalem sayisi 1 degil (cok kalemli siparis: Serdar degisken yazsin)"])
    v = kanonik_varyasyon(kal[0])                               # 9 Ara A1 / A2: Format kanonik ad (dijital ilan, "Printed"); girdi kapisi ayni fonksiyon
    sebep = []
    cift = G.ilan_cifti(kal[0].get("listing_id"))
    if not cift:
        sebep.append("ilan poster78 / dijital78 ilani degil (pod78_ids.csv, dijital78_ids.csv)")
    renk = v.get("Color", "").strip().upper().replace(" ", "_")
    if renk not in RENKLER:
        sebep.append("Color okunamadi / bilinmeyen renk")
    olcu = olcu_oku(v.get("Size", ""))
    if olcu not in OLCULER:
        sebep.append("Size okunamadi / desteklenmeyen olcu")
    fmt = v.get("Format", "")
    if fmt not in FORMATLAR:
        sebep.append("Format bilinmiyor")
    teslim = "baski" if fmt in BASKI else ("dijital" if fmt in DIJITAL else "")
    if sebep:
        return _belirsiz(cikti, sebep)
    yol, ys = yol_sec(renk, teslim, no_names=fmt == NONAME_FMT)
    if ys:
        return _belirsiz(cikti, [ys])
    G.RENKLER = RENKLER                                         # yol karari yol_sec'te (bkz. ust aciklama); diger tum kurallar aynen
    G.renk_format_izinli = lambda r, f: r in RENKLER
    rc = G.main([kj, cift, olcu, renk, fmt, istek, "--adet-zorunlu"])
    if rc != 0 or not Path(istek).is_file():
        return _belirsiz(cikti, ["Etsy girdi kapisi FAIL (siparis_v2_girdi; GIRDI satirindaki false alanlar)"])
    ek = ek_kapilar(json.loads(Path(istek).read_text(encoding="utf-8")), yol, renk)
    if ek:
        Path(istek).unlink()
        return _belirsiz(cikti, ek)
    d = dict(yol=yol, cift=cift, renk=renk, olcu=olcu, fmt=fmt, teslim=teslim, no_names=fmt == NONAME_FMT, kaynak=k.get("kaynak", "etsy"))
    Path(cikti).write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    print("KARAR", json.dumps(d, ensure_ascii=False))
    return 0


def main(a):
    os.umask(0o077)
    if a[:1] == ["degisken"] and len(a) == 4:
        return degisken(*a[1:])
    if a[:1] == ["karar"] and len(a) == 5:
        return karar(*a[1:])
    print("kullanim: otomatik_girdi.py degisken DEGISKEN_JSON RECEIPT KISISEL_OUT | karar KISISEL_JSON RECEIPT KARAR_OUT ISTEK_OUT")
    return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
