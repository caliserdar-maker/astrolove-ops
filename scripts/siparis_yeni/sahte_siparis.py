#!/usr/bin/env python3
"""SAHTE siparis (Etsy okunmaz, gercek veri yok): siparis_kisisel.py semasinda KISISEL.json. Etiketler 21 Ara ilan secenekleriyle ayni.
Kullanim: sahte_siparis.py CIFT RENK_ADI OLCU baski|dijital ISIM1 ISIM2 MESAJ CIKTI.json"""
import csv
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from girdi import ANA_KISI, DIJITAL_ILAN, HAYVAN, HAYVAN_ILAN, POSTER_ILAN, SET_ILAN, SET_MESAJ, TEK_ILAN, TEK_ISIM, TEK_NOT, TEK_RENK, hayvan_soru  # noqa: E402

SAHTE_NO = 9000000001


def ilan_no(cift, teslim):
    if "_" not in cift:
        return next(int(r["listing_id"]) for r in csv.DictReader(open(TEK_ILAN, encoding="utf-8")) if (r["burc"], r["teslim"]) == (cift, teslim))
    return next(int(r["listing_id"]) for r in csv.DictReader(open(POSTER_ILAN if teslim == "baski" else DIJITAL_ILAN, encoding="utf-8"))
                if r["cift"].strip().upper() == cift)


def kur_set(burc1, burc2, renk="Midnight Blue", olcu="16x20", isim1="Olivia", isim2="Liam", mesaj="Two Signs, One Bond", n=3):
    """poster seti: 1. kisi solda, 2. kisi sagda; 3'lu (23 Ara taslaginin 5 sorusu) ya da 2'li (mesaj sorusu yok)"""
    lid = next(r["listing_id"] for r in csv.DictReader(open(SET_ILAN, encoding="utf-8")) if r["set"] == str(n))
    v = [("Size", olcu.replace("x", "×") + "&quot;"), ("Primary color", renk), *((a, d) for (ab, ai), b, i in zip(ANA_KISI, (burc1, burc2), (isim1, isim2)) for a, d in ((ab, b.capitalize()), (ai, i))), *([(SET_MESAJ, mesaj)] if n == 3 else [])]
    return {"receipt_id": SAHTE_NO, "kaynak": "sahte", "kalemler": [{"listing_id": int(lid) if lid.isdigit() else lid, "sku": None, "adet": 1, "varyasyon": [{"ad": x, "deger": y} for x, y in v]}]}


def kur_hayvan(h, burc1, burc2="", renk="Midnight Blue", olcu="16x20", isim1="Luna", isim2="", mesaj="Best friends since 2021"):
    """kedi / kopek posteri (5 soru): burc1 / isim1 hayvanin, burc2 / isim2 sahibinin (bos: yalniz hayvan)"""
    lid = next(r["listing_id"] for r in csv.DictReader(open(HAYVAN_ILAN, encoding="utf-8")) if r["hayvan"] == h)
    s = hayvan_soru(h)
    v = [("Size", olcu if olcu[0] == "A" else olcu.replace("x", "×") + "&quot;"), ("Primary color", renk), (s[0], burc1.capitalize()), (s[1], isim1),
         (s[2], burc2.capitalize() or f"No, just my {HAYVAN[h]}"), (s[3], isim2), ("Your message", mesaj)]
    return {"receipt_id": SAHTE_NO, "kaynak": "sahte", "kalemler": [{"listing_id": int(lid) if lid.isdigit() else lid, "sku": None, "adet": 1, "varyasyon": [{"ad": x, "deger": y} for x, y in v]}]}


def kur(cift, renk="Midnight Blue", olcu="16x20", teslim="baski", isim1="Olivia", isim2="Liam", mesaj="Forever Ours · June 14, 2024"):
    if "_" not in cift:                                                  # tek burc: isim1 = isim, mesaj = not (canli ilan alanlari 23 Ara)
        if teslim == "dijital":                                          # dijital ilanda boy yok, renk tek yerde
            v = [(TEK_RENK, renk), (TEK_ISIM, isim1), (TEK_NOT, mesaj)]
        else:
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
    c, r, o, t, i1, i2, m, yol = sys.argv[1:]              # t = set3 | set2: CIFT "SOL_SAG" (alfabetik olmasi gerekmez); t = kedi | kopek: CIFT "HAYVAN" ya da "HAYVAN_SAHIP"
    if t in ("set3", "set2"):
        k = kur_set(*c.split("_"), r, o, i1, i2, m, int(t[3]))
    elif t in ("kedi", "kopek"):
        k = kur_hayvan(t.upper(), *(c + "_").split("_")[:2], r, o, i1, i2, m)
    else:
        k = kur(c, r, o, t, i1, i2, m)
    Path(yol).write_text(json.dumps(k, ensure_ascii=False, indent=1), encoding="utf-8")
