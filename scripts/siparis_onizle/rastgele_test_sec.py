#!/usr/bin/env python3
"""Siparis hatti RASTGELE TEST secici (5 Ara 2026, Siparis-Test-Kosusu D). SAHTE girdi; Etsy / Drive / ag YOK (yalniz depo dosyalari okunur).
Secim Etsy'de satilan TUM kombinasyonlardan, esit olasilikla (Python secrets): 78 cift (data/pod/pod78_ids.csv) x 210 uclu
(Format x Color x Size; data/pod/etsy_varyasyon_adlari.json, envanter-oku 47238527815) = 16380. Desteklenmeyen kombinasyon ELENMEZ.
Isimler: 1-11 Ingilizce harf (rastgele buyuk / kucuk; hat buyuk harf basar). Mesaj: 1-35 karakter, kelime bicimi (harf / rakam kelimeleri,
tek bosluk, ASCII noktalama), emoji yok, basta / sonda bosluk yok. Aksan / Kiril KAPSAM DISI (gorev metni "Ingilizce"; karar acik).
Test receipt: varsayilan 9000000021 (900000000N 1-9 Drive'da kullanilmis, 5 Ara arama; ayni klasore karismasin). "Digital, No Names": isim / mesaj BOS.
Yol (kod gercegi, siparis-giris.yml Karar adimi + siparis-yardimci.yml siparis_v2 renk case'i):
  Y1 siparis-yardimci mod=sahte_ornek : MIDNIGHT_BLUE (3 format), PURE_WHITE yalniz baski (Personalized Print)
  Y2 siparis-giris yeni yol           : DEEP_BLACK (3 format), PURE_WHITE dijital  (sahte_ornek bunlari REDDEDER: renk / renk_format_izinli)
  Y3 siparis-giris eski yol           : CHAMPAGNE_IVORY, WARM_PARCHMENT (siparis-dijital tetiklenir)
Cikti: secim JSON (stdout + --cikti dosyasi) ve iki dispatch komutu:
  (a) "sahte_ornek" komutu HER secimde (Y2 / Y3'te on denetim / girdi reddi BEKLENIR: bulgu),
  (b) Y2 / Y3 secimde gercek siparisin gidecegi yol icin siparis-giris komutu (test receipt 900000000N; CLAUDE.md test kurali). Kosulup
      kosulmayacagi Merkez karari.
Kullanim: python3 rastgele_test_sec.py [--kok DEPO] [--cikti secim.json] [--receipt-n N]"""
import argparse
import base64
import csv
import json
import secrets
import string
import sys
from datetime import datetime, timezone
from pathlib import Path

HARF = string.ascii_letters
NONAME = "Digital, No Names"
BASKI = ("Print", "Personalized Print", "Printed, Your Names")
NONAME_MESAJ = "Two Signs, One Story"          # scripts/siparis_onizle/siparis_v2_girdi.py NONAME_MESAJ (Y1 No Names uretim mesaji)
REPO = "caliserdar-maker/astrolove-ops"


def olcu_oku(s):
    """'11×14″ (28×36cm)' -> '11x14', 'A4 (21×29.7cm)' -> 'A4' (kesit_olcum.olcu_oku ile ayni sonuc; testte karsilastirilir)."""
    b = s.split(" (")[0].replace("″", "").replace("×", "x").strip()
    return b


def isim():
    n = secrets.randbelow(11) + 1
    return "".join(secrets.choice(HARF) for _ in range(n))


def mesaj():
    """Kelime biciminde (inceleme ORTA 2: esit olasilikli karakter dizisi gercek mesaji temsil etmiyordu): 1-8 harfli kelimeler, %10 rakam
    kelimesi, %25 kelime sonu ASCII noktalama, tek bosluk; hedef uzunluk 1-35 (esit), kesilip uclar kirpilir."""
    hedef = secrets.randbelow(35) + 1
    parca = []
    while len(" ".join(parca)) < hedef:
        if secrets.randbelow(10) == 0:
            w = "".join(secrets.choice(string.digits) for _ in range(secrets.randbelow(4) + 1))
        else:
            w = "".join(secrets.choice(HARF) for _ in range(secrets.randbelow(8) + 1))
        if secrets.randbelow(4) == 0:
            w += secrets.choice(string.punctuation)
        parca.append(w)
    m = " ".join(parca)[:hedef].strip()
    return m or secrets.choice(HARF)


def yol(renk, fmt):
    if renk == "MIDNIGHT_BLUE" or (renk == "PURE_WHITE" and fmt in BASKI):
        return "Y1"
    if renk in ("DEEP_BLACK", "PURE_WHITE"):
        return "Y2"
    return "Y3"


def sec(kok):
    ciftler = [r["cift"].strip().upper() for r in csv.DictReader(open(kok / "data/pod/pod78_ids.csv", encoding="utf-8"))]
    uclu = json.loads((kok / "data/pod/etsy_varyasyon_adlari.json").read_text(encoding="utf-8"))["aileler"]["poster"]["uclu"]
    assert len(ciftler) == 78 and len(uclu) == 210, (len(ciftler), len(uclu))
    cift = secrets.choice(ciftler)
    fmt, color, size = secrets.choice(uclu)
    renk = color.strip().upper().replace(" ", "_")
    s = dict(utc=datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), cift=cift, format=fmt, color=color, size=size, renk=renk,
             olcu=olcu_oku(size), uzay=len(ciftler) * len(uclu))
    if fmt == NONAME:
        s.update(isim1="", isim2="", mesaj="")
    else:
        s.update(isim1=isim(), isim2=isim(), mesaj=mesaj())
    s["yol"] = yol(renk, fmt)
    return s


def komutlar(s, receipt_n):
    sk = base64.b64encode(json.dumps(dict(isim1=s["isim1"], isim2=s["isim2"], mesaj=s["mesaj"]), ensure_ascii=False).encode()).decode()
    k = [f"gh api -X POST repos/{REPO}/actions/workflows/siparis-yardimci.yml/dispatches -f ref=main "
         f"-f 'inputs[mod]=sahte_ornek' -f 'inputs[tani]={s['cift']}:{s['olcu']}' -f 'inputs[renk]={s['renk']}' "
         f"-f 'inputs[format]={s['format']}'" + ("" if s["format"] == NONAME else f" -f 'inputs[sahte_kisisel]={sk}'")]
    if s["yol"] != "Y1":
        b1, b2 = s["cift"].split("_")
        i1, i2, m = (b1, b2, NONAME_MESAJ) if s["format"] == NONAME else (s["isim1"], s["isim2"], s["mesaj"])
        mb = base64.b64encode(m.encode("utf-8")).decode()
        teslim = "baski" if s["format"] in BASKI else "dijital"
        k.append(f"gh api -X POST repos/{REPO}/actions/workflows/siparis-giris.yml/dispatches -f ref=main "
                 f"-f 'inputs[receipt]=90000000{receipt_n}' -f 'inputs[cift]={s['cift']}' -f 'inputs[isim1]={i1}' -f 'inputs[isim2]={i2}' "
                 f"-f 'inputs[mesaj_b64]={mb}' -f 'inputs[renk]={s['renk']}' -f 'inputs[olcu]={s['olcu']}' -f 'inputs[yeni_yol]=anahtar' "
                 f"-f 'inputs[teslim]={teslim}' -f 'inputs[kuru]=false'")
    return k


def main():
    a = argparse.ArgumentParser()
    a.add_argument("--kok", default=str(Path(__file__).resolve().parents[2]))
    a.add_argument("--cikti", default="")
    a.add_argument("--receipt-n", type=int, default=21)   # 9000000001-09 Drive test klasorlerinde kullanilmis (5 Ara Drive aramasi)
    o = a.parse_args()
    if not 1 <= o.receipt_n <= 99:
        print("receipt-n 1..99", file=sys.stderr)
        return 1
    s = sec(Path(o.kok))
    s["komutlar"] = komutlar(s, f"{o.receipt_n:02d}")
    print(json.dumps(s, ensure_ascii=False, indent=1))
    if o.cikti:
        Path(o.cikti).write_text(json.dumps(s, ensure_ascii=False, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
