#!/usr/bin/env python3
"""BASILI TAKVIM BASKI PAKETI (Serdar 23 Ara 2026: "2027 dijital ve fiziksel satacagiz"). AG YOK: hicbir sey yuklenmez / siparis edilmez.
Printify 1368 "Wall Calendars (Blank)", 11 x 8.5 inc: 26 yuz, her yuz 3375 x 2625 px (300 dpi, 0,125 inc tasma payi dahil; katalog
okumasi 23 Ara, kosu 51311183302). Bitmis 26 sayfayi denetler, Printify'a gidecek istek PLANINI (gonderilmeden) yazar.

  paketle.py kontrol <klasor>                         26 dosya: ad, olcu, renk, ikiz sayfa, tel / kenar / delik payi
  paketle.py plan <klasor> <siparis_kodu> <cikti.json>  kontrol PASS ise istek plani; adres ve musteri adi plana YAZILMAZ
  paketle.py adlar                                    beklenen dosya adlari

Paylar (inc; kesilmis sayfadan): tel kenari 0,625 ve diger kenarlar 0,25: genel tel cilt kurali, Printify bu urun icin deger yayinlamiyor.
Asma deligi: tel karsisindaki kenarin ortasinda 0,6 x 0,6 (VARSAYIM; basili ornekte olculecek)."""
import hashlib
import json
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

DPI, EN, BOY, TASMA = 300, 3375, 2625, 38
TEL, KENAR, DELIK = round(.625 * DPI), round(.25 * DPI), round(.6 * DPI)
AYLAR = "january february march april may june july august september october november december".split()
YUZLER = ["front_cover"] + [y for a in AYLAR for y in (a, f"{a}_grid")] + ["back_cover"]
URUN = {"blueprint_id": 1368, "boy": '11" x 8.5"', "kagit": "Matte", "basici_sirasi": [440, 99, 28]}   # Fujifilm, Choice, District
ICERIK_ESIK = 14      # komsulugundan bu kadar ayrisan piksel = yazi / cizgi (0-255)


def ad(i):
    return f"{i + 1:02d}_{YUZLER[i]}.png"


def yasak_maske(yuz):
    """True = icerik konamaz. Ust sayfada (ay gorseli) tel ALT kenarda; kapak ve tarih sayfasinda tel UST kenarda.
    Arka kapagin yonu bilinmiyor: iki kenar da tel sayilir."""
    m = np.ones((BOY, EN), bool)
    ust = TEL if yuz not in AYLAR else KENAR
    alt = TEL if yuz in AYLAR or yuz == "back_cover" else KENAR
    m[TASMA + ust:BOY - TASMA - alt, TASMA + KENAR:EN - TASMA - KENAR] = False
    x0 = EN // 2 - DELIK // 2
    if yuz in AYLAR or yuz == "back_cover":
        m[:TASMA + DELIK, x0:x0 + DELIK] = True
    if yuz not in AYLAR:
        m[BOY - TASMA - DELIK:, x0:x0 + DELIK] = True
    return m


def icerik(im):
    g = im.convert("L")
    return np.abs(np.asarray(g, np.int16) - np.asarray(g.filter(ImageFilter.BoxBlur(12)), np.int16)) > ICERIK_ESIK


def kontrol(klasor):
    k, hata, gorulen = Path(klasor), [], {}
    bekle = {ad(i) for i in range(len(YUZLER))}
    var = {p.name for p in k.iterdir()} if k.is_dir() else set()
    hata += [f"eksik {a}" for a in sorted(bekle - var)] + [f"fazla {a}" for a in sorted(var - bekle)]
    for i, yuz in enumerate(YUZLER):
        p = k / ad(i)
        if p.name not in var:
            continue
        with Image.open(p) as im:
            if im.format != "PNG" or im.mode != "RGB" or im.size != (EN, BOY):
                hata.append(f"{p.name}: {im.format} {im.mode} {im.size}, beklenen PNG RGB {(EN, BOY)}")
                continue
            h = hashlib.sha256(im.tobytes()).hexdigest()
            if h in gorulen:
                hata.append(f"{p.name}: {gorulen[h]} ile ayni sayfa")
            gorulen.setdefault(h, p.name)
            n = int((icerik(im) & yasak_maske(yuz)).sum())
            if n:
                hata.append(f"{p.name}: tel / kenar / delik payinda icerik ({n} piksel)")
    return hata


def plan(klasor, kod):
    """Gonderilmeyen istek plani. Yol: 26 yukleme -> yayinlanmayan urun -> siparis (Printify onayi ELLE: beklemede kalir) -> Serdar onayi."""
    if not re.fullmatch(r"\d{6,12}", kod):
        raise SystemExit("DUR: siparis kodu yalniz rakam (6-12)")
    h = kontrol(klasor)
    if h:
        raise SystemExit("DUR: paket gecmedi\n" + "\n".join(h))
    yukle = [{"yuz": y, "dosya": ad(i), "sha256": hashlib.sha256((Path(klasor) / ad(i)).read_bytes()).hexdigest()} for i, y in enumerate(YUZLER)]
    return {"gonderildi": False, "urun": URUN, "adimlar": [
        {"no": 1, "istek": "POST /v1/uploads/images.json", "adet": 26, "dosyalar": yukle},
        {"no": 2, "istek": "POST /v1/shops/{magaza}/products.json", "yayin": False,
         "alanlar": [{"position": y, "images": [{"id": f"<{ad(i)} yukleme no>", "x": .5, "y": .5, "scale": 1, "angle": 0}]} for i, y in enumerate(YUZLER)]},
        {"no": 3, "istek": "POST /v1/shops/{magaza}/orders.json", "external_id": kod, "adet": 1, "adres": "<siparisten, plana yazilmaz>"},
        {"no": 4, "istek": "SERDAR ONAYI", "not": "Bastirma ve odeme yalniz bu onaydan sonra"},
        {"no": 5, "istek": "POST /v1/shops/{magaza}/orders/{siparis}/send_to_production.json"}]}


if __name__ == "__main__":
    a = sys.argv[1:]
    if a == ["adlar"]:
        print("\n".join(ad(i) for i in range(len(YUZLER))))
    elif len(a) == 2 and a[0] == "kontrol":
        h = kontrol(a[1])
        print("\n".join(h) or "PASS 26/26")
        sys.exit(1 if h else 0)
    elif len(a) == 4 and a[0] == "plan":
        p = plan(a[1], a[2])
        Path(a[3]).write_text(json.dumps(p, indent=1, ensure_ascii=False), encoding="utf-8")
        print("plan yazildi (gonderilmedi)")
    else:
        sys.exit(__doc__)
