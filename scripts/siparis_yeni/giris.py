#!/usr/bin/env python3
"""siparis-yeni.yml girisi: form / Etsy secimi, maske ve KISISEL.json (23 Ara 2026). Ekrana isim, mesaj, siparis no YAZILMAZ (yalniz ::add-mask:: ve neden).

- Siparis no bos: DENEME (sahte siparis, ayar kapaliyken de kosar; durum / link yazilmaz).
- Siparis no dolu: gercek siparis; yalniz config/siparis_yeni.json "acik": true iken. kaynak=etsy: forma isim, burc, renk yazilmaz (tek kaynak Etsy
  okumasi). kaynak=degisken: belirsiz kalan siparisi Serdar formla cozer (Etsy okumasi yine sart: cift ve
  baski / dijital o sipariste yoksa DURUR); isim burcuyla birlikte alfabetik siraya gecer.
- Isim ve mesajin ucu de bossa klasik surum (girdi.py); biri bossa girdi kapisi durur.
Kullanim: giris.py OLAY.json CIKTI_DIZINI  -> R, KAYNAK, YENIDEN, (degisken) KISISEL.json.   giris.py denetle OKUMA.json SIPARIS_NO [FORM_KISISEL.json] -> KONTROL"""
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from girdi import KOK, OLCU_ALAN, RENK, RENK_ALAN, ilan, olcu_coz, oku, temiz, yer_tutucu  # noqa: E402
from girdi import Dur as GirdiDur  # noqa: E402
from sahte_siparis import SAHTE_NO, kur  # noqa: E402

sys.path.insert(0, str(KOK / "scripts" / "siparis_otomatik"))
from ortak import maske, yeni_acik  # noqa: E402

FORM = ("burc1", "burc2", "isim1", "isim2", "mesaj", "renk", "olcu", "teslim")
SATIR = re.compile("[\r\n\x0b\x0c\x1c-\x1e\x85\u2028\u2029]")


class Dur(Exception):
    pass


def maskeler(d):
    """tam deger, BUYUK hali, 3+ harfli kelimeleri"""
    return sorted({y for v in d if v.strip() for x in [v, v.strip(), *(w for w in v.split() if len(w) >= 3)] for y in (x, x.upper())}, key=len, reverse=True)


def olay(yol, K):
    g = json.loads(Path(yol).read_text(encoding="utf-8")).get("inputs") or {}
    r, kaynak = str(g.get("receipt") or ""), g.get("kaynak")
    f = {k: "" if g.get(k) in (None, "-") else str(g[k]) for k in FORM}
    if any(SATIR.search(v) for v in (r, *f.values())):                      # maskeden ONCE: cok satirli degerin kalani ekrana dusebilir
        raise Dur("alanlar tek satir olmali")
    for m in maskeler([r, f["isim1"], f["isim2"], f["mesaj"]]):
        print(maske(m))
    if not re.fullmatch("[0-9]*", r):
        raise Dur("siparis no yalniz rakam")
    if kaynak not in ("etsy", "degisken"):
        raise Dur("kaynak etsy | degisken")
    if r and not yeni_acik():
        raise Dur("yeni akis canliya BAGLI DEGIL (config/siparis_yeni.json): gercek siparis uretilmez")
    if kaynak == "etsy":
        if not r:
            raise Dur("etsy: siparis no zorunlu")
        if any(f[k] for k in FORM if k != "teslim"):
            raise Dur("etsy: formda burc, isim, mesaj, renk, boy doldurulmaz (tek kaynak Etsy okumasi)")
    else:
        if not all(f[k] for k in ("burc1", "burc2", "renk", "olcu", "teslim")):
            raise Dur("burc, renk, boy ya da teslim secilmedi")
        (b1, i1), (b2, i2) = sorted([(f["burc1"], f["isim1"]), (f["burc2"], f["isim2"])], key=lambda x: x[0])   # ayni burcta form sirasi kalir
        k = kur(f"{b1}_{b2}", f["renk"], f["olcu"], f["teslim"], i1, i2, f["mesaj"])
        k.update(receipt_id=int(r or SAHTE_NO), kaynak="degisken" if r else "sahte")
        (K / "KISISEL.json").write_text(json.dumps(k, ensure_ascii=False), encoding="utf-8")
    (K / "R").write_text(r)
    (K / "KAYNAK").write_text(kaynak)
    (K / "YENIDEN").write_text("1" if str(g.get("yeniden_uret")).lower() == "true" else "0")


def ilan_ya_da_yok(lid):
    try:
        return ilan(lid)
    except GirdiDur:
        return None


def boy_renk(x):
    """boy ve renk; alan yoksa, iki kez varsa ya da listede yoksa ''"""
    v = [(temiz(a.get("ad")), temiz(a.get("deger"))) for a in x.get("varyasyon") or []]
    b, r = [d for ad, d in v if ad == OLCU_ALAN], [d.casefold() for ad, d in v if ad in RENK_ALAN]
    return olcu_coz(b[0]) if len(b) == 1 else "", r[0] if len(r) == 1 and r[0] in RENK else ""


def yazi_kutulari(x):
    return [a for a in x.get("varyasyon") or [] if temiz(a.get("ad")) not in (OLCU_ALAN, *RENK_ALAN)]


def yazi(x):
    """basilacak (isim1, isim2, mesaj), siparis kapisinin kendi kurallariyla (girdi.oku); kutular o kapidan gecmiyorsa None"""
    try:
        i = oku({"kalemler": [dict(x, adet=1, varyasyon=[*yazi_kutulari(x), {"ad": "Size", "deger": "16x20"}, {"ad": "Color", "deger": "Midnight Blue"}])]})
    except GirdiDur:
        return None
    return i["isim1"], i["isim2"], i["mesaj"]


def farklar(etsy, form):
    """formdaki urun Etsy'dekinden nerede farkli (deger yazilmaz). Etsy'de okunamayan alan ve eski renk adi da farktir."""
    (b, r), (fb, fr) = boy_renk(etsy), boy_renk(form)
    return [ad for ad, fark in (("boy", not b or b != fb), ("renk (Etsy'de eski ya da bilinmeyen ad)", not r), ("renk", r and r != fr), ("isim ya da mesaj", yazi(etsy) != yazi(form))) if fark]


def musteri_yazmis(x):
    """isim ya da mesaj kutusunda yer tutucu olmayan bir cevap var mi"""
    return any(temiz(a.get("deger")) and not yer_tutucu(temiz(a.get("deger"))) for a in yazi_kutulari(x) if re.search("name|message|personalization", temiz(a.get("ad")).casefold()))


def denetle(okuma, r, form=None):
    """Etsy okumasi istenen siparisin mi; form varsa ayni cift + ayni teslim bu sipariste var mi. KONTROL dosyasi: uretilse de insanin bakacagi neden (bos = yok)."""
    k = json.loads(Path(okuma).read_text(encoding="utf-8"))
    kalemler, fark = k.get("kalemler") or [], ""
    print(*map(maske, maskeler([str(v.get("deger") or "") for x in k.get("kalemler") or [] for v in x.get("varyasyon") or []
                                if v.get("ad") not in ("Size", "Color", "Primary color", "Format")])), sep="\n")
    if str(k.get("receipt_id")) != r:
        raise Dur("okunan siparis no istenenle ayni degil")
    if form:
        f = json.loads(Path(form).read_text(encoding="utf-8"))
        ayni = [x for x in kalemler if ilan_ya_da_yok(x.get("listing_id")) == ilan(f["kalemler"][0]["listing_id"])]
        if not ayni:
            raise Dur("formdaki cift ya da baski / dijital secimi bu Etsy siparisinde yok")
        if not musteri_yazmis(f["kalemler"][0]) and all(map(musteri_yazmis, ayni)):
            raise Dur("formda isim ve mesaj bos ama musteri Etsy'de yazmis: isimleri ve mesaji forma da yaz (musteri isimsiz istiyorsa isim kutularina burc adlari, mesaja Two Signs, One Bond)")
        fark = ", ".join(min((farklar(x, f["kalemler"][0]) for x in ayni), key=len))
        if fark:
            fark = f"formdaki {fark} Etsy siparisinden farkli"
            print(f"::warning title=FORM FARKLI::{fark}: dosya uretilir, siparis kontrol_et kalir")
    adet = sum(x["adet"] if type(x.get("adet")) is int else 1 for x in kalemler)
    if adet > 1:
        fark = f"sipariste {adet} urun var, bu kosu 1 urun uretti. {fark}".strip()
    elif any(type(x.get("adet")) is not int or x["adet"] != 1 for x in kalemler):
        fark = f"siparisteki adet okunamadi ya da 1 degil. {fark}".strip()
    Path(okuma).with_name("KONTROL").write_text(fark)


if __name__ == "__main__":
    os.umask(0o077)
    try:
        denetle(*sys.argv[2:5]) if sys.argv[1] == "denetle" else olay(sys.argv[1], Path(sys.argv[2]))
    except Dur as e:
        print(f"::error title=GIRIS::{e}")
        sys.exit(1)
