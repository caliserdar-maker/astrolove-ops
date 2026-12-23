#!/usr/bin/env python3
"""siparis-yeni.yml girisi: form / Etsy secimi, maske ve KISISEL.json (23 Ara 2026). Ekrana isim, mesaj, siparis no YAZILMAZ (yalniz ::add-mask:: ve neden).

- Siparis no bos: DENEME (sahte siparis, ayar kapaliyken de kosar; durum / link yazilmaz).
- Siparis no dolu: gercek siparis; yalniz config/siparis_yeni.json "acik": true iken. kaynak=etsy: forma isim, burc, renk yazilmaz (tek kaynak Etsy
  okumasi). kaynak=degisken: belirsiz kalan siparisi Serdar formla cozer (Etsy okumasi yine sart: cift ve
  baski / dijital o sipariste yoksa DURUR); isim burcuyla birlikte alfabetik siraya gecer.
- Isim ve mesajin ucu de bossa klasik surum (girdi.py); biri bossa girdi kapisi durur.
Kullanim: giris.py OLAY.json CIKTI_DIZINI  -> R, KAYNAK, YENIDEN, (degisken) KISISEL.json.   giris.py denetle OKUMA.json SIPARIS_NO [FORM_KISISEL.json] -> KALEM"""
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from girdi import KOK, ilan  # noqa: E402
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


def denetle(okuma, r, form=None):
    """Etsy okumasi istenen siparisin mi; form varsa ayni cift + ayni teslim bu sipariste var mi. Donus: siparisteki kalem sayisi (ekrana yazilmaz, dosyaya)."""
    k = json.loads(Path(okuma).read_text(encoding="utf-8"))
    print(*map(maske, maskeler([str(v.get("deger") or "") for x in k.get("kalemler") or [] for v in x.get("varyasyon") or []
                                if v.get("ad") not in ("Size", "Color", "Primary color", "Format")])), sep="\n")
    if str(k.get("receipt_id")) != r:
        raise Dur("okunan siparis no istenenle ayni degil")
    if form:
        f = json.loads(Path(form).read_text(encoding="utf-8"))
        if ilan(f["kalemler"][0]["listing_id"]) not in [ilan_ya_da_yok(x.get("listing_id")) for x in k.get("kalemler") or []]:
            raise Dur("formdaki cift ya da baski / dijital secimi bu Etsy siparisinde yok")
    Path(okuma).with_name("KALEM").write_text(str(len(k.get("kalemler") or [])))


if __name__ == "__main__":
    os.umask(0o077)
    try:
        denetle(*sys.argv[2:5]) if sys.argv[1] == "denetle" else olay(sys.argv[1], Path(sys.argv[2]))
    except Dur as e:
        print(f"::error title=GIRIS::{e}")
        sys.exit(1)
