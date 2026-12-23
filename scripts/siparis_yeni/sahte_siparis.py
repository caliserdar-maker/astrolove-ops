#!/usr/bin/env python3
"""SAHTE siparis (Etsy okunmaz, gercek veri yok): siparis_kisisel.py semasinda KISISEL.json. Etiketler 21 Ara ilan secenekleriyle ayni.
Kullanim: sahte_siparis.py CIFT RENK_ADI OLCU baski|dijital ISIM1 ISIM2 MESAJ CIKTI.json"""
import csv
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from girdi import DIJITAL_ILAN, POSTER_ILAN, TEK_ILAN, TEK_ISIM, TEK_NOT, TEK_RENK  # noqa: E402

SAHTE_NO = 9000000001


def ilan_no(cift, teslim):
    if "_" not in cift:
        return next(int(r["listing_id"]) for r in csv.DictReader(open(TEK_ILAN, encoding="utf-8")) if (r["burc"], r["teslim"]) == (cift, teslim))
    return next(int(r["listing_id"]) for r in csv.DictReader(open(POSTER_ILAN if teslim == "baski" else DIJITAL_ILAN, encoding="utf-8"))
                if r["cift"].strip().upper() == cift)


def kur(cift, renk="Midnight Blue", olcu="16x20", teslim="baski", isim1="Olivia", isim2="Liam", mesaj="Forever Ours · June 14, 2024"):
    if "_" not in cift:                                                  # tek burc: isim1 = isim, mesaj = not (canli ilan alanlari 23 Ara)
        v = [("Size", olcu if olcu[0] == "A" else olcu.replace("x", "×") + "&quot;"), ("Primary color", renk), (TEK_RENK, renk), (TEK_ISIM, isim1), (TEK_NOT, mesaj)]
        return {"receipt_id": SAHTE_NO, "kaynak": "sahte", "kalemler": [{"listing_id": ilan_no(cift, teslim), "sku": None, "adet": 1, "varyasyon": [{"ad": x, "deger": y} for x, y in v]}]}
    a, b = (x.capitalize() for x in cift.split("_"))
    e = (f"Name Under {a} (Left)", f"Name Under {b} (Right)") if a == b else (f"Name Under {a}", f"Name Under {b}")
    if teslim == "dijital":                                              # scripts/etsy/dijital77.py kisisel_sorular
        e, alan, boy = ("Left name", "Right name"), "Color", olcu if olcu[0] == "A" else f"{olcu} in"
    else:                                                                # magaza_standart_guncelle_258.py; Etsy " isaretini &quot; dondurebilir
        alan, boy = "Primary color", olcu if olcu[0] == "A" else olcu.replace("x", "×") + "&quot;"
    v = [(alan, renk), ("Size", boy), (e[0], isim1), (e[1], isim2), ("Your message", mesaj)]
    return {"receipt_id": SAHTE_NO, "kaynak": "sahte", "kalemler": [{"listing_id": ilan_no(cift, teslim), "sku": None, "adet": 1,
                                                                     "varyasyon": [{"ad": x, "deger": y} for x, y in v]}]}


if __name__ == "__main__":
    c, r, o, t, i1, i2, m, yol = sys.argv[1:]
    Path(yol).write_text(json.dumps(kur(c, r, o, t, i1, i2, m), ensure_ascii=False, indent=1), encoding="utf-8")
