#!/usr/bin/env python3
"""Tarama kota satiri (5 Ara 2026; KARARLAR_20261205_54 olcum): kosu basina Etsy istek sayisi + kalan kota -> gizli Drive
ASTROLOVE/SIPARIS/OTOMATIK_KOTA.csv; ayni UTC gunun toplam istegi loga yazilir. Yalniz sayilar (receipt / isim YOK).
Kullanim: kota_yaz.py OZET.json"""
import csv
import json
import os
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ortak import csv_satir_ekle, utc  # noqa: E402

UZAK = "gdrive:ASTROLOVE/SIPARIS/OTOMATIK_KOTA.csv"
BASLIK = ["tarih_utc", "kosu", "olay", "istek", "kota_kalan", "okunan", "poster_degil", "tetikle", "atla", "fail", "kuru"]


def main(p):
    o = json.loads(Path(p).read_text(encoding="utf-8"))
    tmp = Path(tempfile.mkdtemp())
    satir = dict(tarih_utc=utc(), kosu=os.environ.get("GITHUB_RUN_ID", ""), olay=os.environ.get("GITHUB_EVENT_NAME", ""),
                 **{k: o.get(k, "") for k in BASLIK[3:]})
    ok = csv_satir_ekle(UZAK, BASLIK, satir, tmp)
    gun = time.strftime("%Y-%m-%d", time.gmtime())
    yerel = tmp / "oku.csv"
    subprocess.run(["rclone", "copyto", UZAK, str(yerel)], capture_output=True)
    toplam = 0
    if yerel.exists():
        for r in csv.DictReader(open(yerel, encoding="utf-8")):
            if str(r.get("tarih_utc", "")).startswith(gun) and str(r.get("istek", "")).isdigit():
                toplam += int(r["istek"])
    print(f"KOTA kosu istek {o.get('istek')} | kalan {o.get('kota_kalan')} | bugun (UTC {gun}) toplam istek {toplam} | satir yazildi {ok}")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1]))
