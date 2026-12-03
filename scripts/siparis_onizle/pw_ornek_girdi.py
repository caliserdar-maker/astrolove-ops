#!/usr/bin/env python3
"""SAHTE siparis girdisi (4 Ara 2026, siparis-yardimci mod=pw_ornek; Secenek A sinamasi). Etsy OKUNMAZ, gercek siparis verisi YOK.
KISISEL.json bicimi siparis_kisisel.ozet ile ayni: receipt_id YOK (null), tek kalem, adet 1, listing_id = data/pod/pod78_ids.csv'de
ciftin ilani (ilan dogrulamasi gercek yolla ayni kosar), isimler TESTA / TESTB, mesaj "Test message one" (Merkez gorevi; sahte).
Kullanim: pw_ornek_girdi.py CIFT OLCU RENK FORMAT CIKTI_JSON"""
import csv
import json
import sys
from pathlib import Path

ILANLAR = Path(__file__).resolve().parents[2] / "data" / "pod" / "pod78_ids.csv"
SAHTE = ("TESTA", "TESTB", "Test message one")


def main(a):
    cift, olcu, renk, fmt, cikti = a
    b1, b2 = sorted(cift.upper().split("_"))
    lid = next((r["listing_id"] for r in csv.DictReader(open(ILANLAR, encoding="utf-8")) if r["cift"].strip().upper() == f"{b1}_{b2}"), None)
    if lid is None:
        print(f"pw_ornek_girdi: {b1}_{b2} ilani yok", file=sys.stderr)
        return 1
    var = [dict(ad=f"Name under {b1.capitalize()}", deger=SAHTE[0]), dict(ad=f"Name under {b2.capitalize()}", deger=SAHTE[1]),
           dict(ad="Your message", deger=SAHTE[2]), dict(ad="Color", deger=" ".join(w.capitalize() for w in renk.split("_"))),
           dict(ad="Size", deger=f"{olcu} in"), dict(ad="Format", deger=fmt)]
    Path(cikti).write_text(json.dumps({"receipt_id": None, "kalemler": [{"listing_id": int(lid), "sku": "SAHTE-PW-ORNEK", "adet": 1,
                                                                          "varyasyon": var}]}, ensure_ascii=False), encoding="utf-8")
    print("pw_ornek_girdi: sahte KISISEL.json yazildi (TESTA / TESTB)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
