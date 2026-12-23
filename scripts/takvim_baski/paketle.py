#!/usr/bin/env python3
"""BASILI TAKVIM BASKI PAKETI (Serdar 23 Ara 2026: "2027 dijital ve fiziksel satacagiz"). AG YOK: hicbir sey yuklenmez / siparis edilmez.
Printify 1368 "Wall Calendars (Blank)", 14 x 11.5 inc mat (Serdar 23 Ara, kart): 26 yuz, her yuz 4275 x 3525 px (300 dpi, 0,125 inc tasma payi dahil; katalog
okumasi 23 Ara, kosu 51311183302). Bitmis 26 sayfayi denetler, Printify'a gidecek istek PLANINI (gonderilmeden) yazar.

  paketle.py kontrol <klasor> <ilk_ay YYYY-AA>                         26 dosya: ad, olcu, renk, bos / ikiz sayfa, tel / kenar / delik payi
  paketle.py plan <klasor> <ilk_ay> <siparis_kodu> <cikti.json>        kontrol PASS ise istek plani; adres ve musteri adi plana YAZILMAZ
  paketle.py adlar <ilk_ay>                                            beklenen dosya adlari (yuva + gercek ay)
Yuva adi ile gercek ay ayri olabilir (ilk_ay 2027-02 ise january yuvasi Subat'i tasir). Yuvalar ADLA eslenir, katalog sirasiyla degil.
Sayfanin ICINDE dogru ay ve cift yazdigini bu program OKUMAZ: onu sayfa ureticisinin kapisi ve goz kontrolu dogrular.

Paylar (inc; kesilmis sayfadan): tel kenari 0,625 ve diger kenarlar 0,25: genel tel cilt kurali, Printify bu urun icin deger yayinlamiyor.
Asma deligi: tel karsisindaki kenarin ortasinda 0,6 x 0,6 (VARSAYIM; basili ornekte olculecek)."""
import hashlib
import json
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

DPI, EN, BOY, TASMA = 300, 4275, 3525, 38
TEL, KENAR, DELIK = round(.625 * DPI), round(.25 * DPI), round(.6 * DPI)
AYLAR = "january february march april may june july august september october november december".split()
YUZLER = ["front_cover"] + [y for a in AYLAR for y in (a, f"{a}_grid")] + ["back_cover"]
URUN = {"blueprint_id": 1368, "print_provider_id": 28, "variant_id": 109703, "boy": '14" x 11.5"', "kagit": "Matte"}   # 28 District Photo (ABD); basici degisirse yeni ornek
EN_AZ_ICERIK = 2000   # guvenli alanda bundan az icerik pikseli = bos sayfa
ICERIK_ESIK = 14      # komsulugundan bu kadar ayrisan piksel = yazi / cizgi (0-255)


def ad(i, ilk_ay):
    y = YUZLER[i]
    if y.endswith("cover"):
        return f"{i + 1:02d}_{y}.png"
    if not re.fullmatch(r"20\d\d-(0[1-9]|1[0-2])", ilk_ay):
        raise SystemExit("DUR: ilk ay YYYY-AA olmali")
    n = int(ilk_ay[:4]) * 12 + int(ilk_ay[5:]) - 1 + AYLAR.index(y.split("_")[0])
    return f"{i + 1:02d}_{y}__{n // 12}-{n % 12 + 1:02d}.png"


def yasak_maske(yuz):
    """True = icerik konamaz. Ust sayfada (ay gorseli) tel ALT kenarda; tarih sayfasinda tel UST kenarda.
    Kapaklarin yonu bilinmiyor: iki kenar da tel sayilir."""
    m = np.ones((BOY, EN), bool)
    kapak = yuz.endswith("cover")
    ust = TEL if yuz not in AYLAR else KENAR
    alt = TEL if yuz in AYLAR or kapak else KENAR
    m[TASMA + ust:BOY - TASMA - alt, TASMA + KENAR:EN - TASMA - KENAR] = False
    x0 = EN // 2 - DELIK // 2
    if yuz in AYLAR or kapak:
        m[:TASMA + DELIK, x0:x0 + DELIK] = True
    if yuz not in AYLAR:
        m[BOY - TASMA - DELIK:, x0:x0 + DELIK] = True
    return m


def icerik(im):
    g = im.convert("L")
    return np.abs(np.asarray(g, np.int16) - np.asarray(g.filter(ImageFilter.BoxBlur(12)), np.int16)) > ICERIK_ESIK


def kontrol(klasor, ilk_ay):
    k, hata, gorulen = Path(klasor), [], {}
    bekle = {ad(i, ilk_ay) for i in range(len(YUZLER))}
    var = {p.name for p in k.iterdir()} if k.is_dir() else set()
    hata += [f"eksik {a}" for a in sorted(bekle - var)] + [f"fazla {a}" for a in sorted(var - bekle)]
    for i, yuz in enumerate(YUZLER):
        p = k / ad(i, ilk_ay)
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
            ic, ys = icerik(im), yasak_maske(yuz)
            if int((ic & ~ys).sum()) < EN_AZ_ICERIK:
                hata.append(f"{p.name}: bos sayfa")
            n = int((ic & ys).sum())
            if n:
                hata.append(f"{p.name}: tel / kenar / delik payinda icerik ({n} piksel)")
    return hata


def plan(klasor, ilk_ay, kod):
    """Gonderilmeyen istek plani. <...> alanlari gonderim aninda doldurulur; biri bossa gonderim DURMALI."""
    if not re.fullmatch(r"\d{6,12}", kod):
        raise SystemExit("DUR: siparis kodu yalniz rakam (6-12)")
    h = kontrol(klasor, ilk_ay)
    if h:
        raise SystemExit("DUR: paket gecmedi\n" + "\n".join(h))
    d = [Path(klasor) / ad(i, ilk_ay) for i in range(len(YUZLER))]
    var, bas = URUN["variant_id"], URUN["print_provider_id"]
    return {"gonderildi": False, "ilk_ay": ilk_ay, "urun": URUN, "adimlar": [
        {"no": 0, "kapi": "Printify magazasinda siparis onayi VE kisisellestirilmis siparis gonderimi 'Manual'; dogrulanmadan 3. adim yok"},
        {"no": 1, "istek": "POST /v1/uploads/images.json", "dosyalar": [
            {"yuz": y, "dosya": p.name, "bayt": p.stat().st_size, "sha256": hashlib.sha256(p.read_bytes()).hexdigest()} for y, p in zip(YUZLER, d)]},
        {"no": 2, "istek": "POST /v1/shops/{magaza}/products.json", "yayin": False, "govde": {
            "title": f"SIPARIS {kod}", "description": "Siparise ozel takvim", "blueprint_id": URUN["blueprint_id"], "print_provider_id": bas,
            "variants": [{"id": var, "price": "<satis fiyati, sent>", "is_enabled": True}],
            "print_areas": [{"variant_ids": [var], "placeholders": [
                {"position": y, "images": [{"id": f"<{p.name} yukleme no>", "x": .5, "y": .5, "scale": 1, "angle": 0}]} for y, p in zip(YUZLER, d)]}]}},
        {"no": 3, "istek": "POST /v1/shops/{magaza}/orders.json", "govde": {
            "external_id": kod, "line_items": [{"product_id": "<2. adimdan>", "variant_id": var, "quantity": 1}],
            "shipping_method": 1, "send_shipping_notification": False,
            "address_to": "<siparisten; ad, adres, ulke US, e-posta zorunlu; plana yazilmaz>"}},
        {"no": 4, "kapi": "Siparis okunur: durum on-hold degilse iptal + DUR"},
        {"no": 5, "kapi": "SERDAR ONAYI: bastirma ve odeme"},
        {"no": 6, "istek": "POST /v1/shops/{magaza}/orders/{siparis}/send_to_production.json"}]}


if __name__ == "__main__":
    a = sys.argv[1:]
    if len(a) == 2 and a[0] == "adlar":
        print("\n".join(ad(i, a[1]) for i in range(len(YUZLER))))
    elif len(a) == 3 and a[0] == "kontrol":
        h = kontrol(a[1], a[2])
        print("\n".join(h) or "PASS 26/26")
        sys.exit(1 if h else 0)
    elif len(a) == 5 and a[0] == "plan":
        p = plan(a[1], a[2], a[3])
        Path(a[4]).write_text(json.dumps(p, indent=1, ensure_ascii=False), encoding="utf-8")
        print("plan yazildi (gonderilmedi)")
    else:
        sys.exit(__doc__)
