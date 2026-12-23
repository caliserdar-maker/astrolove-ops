#!/usr/bin/env python3
"""Cam odul / standee ARTWORK NOTE kapisi (Merkez 9 Ara): artwork_kabul_cam. Ag YOK. Bilinen PASS + bilinen FAIL + poster akisi ayni.
Calistir: python3 scripts/etsy/test_artwork_cam.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import etsy_common as E  # noqa: E402

sonuc = []


def k(ad, kosul, d=""):
    sonuc.append(bool(kosul)); print(("PASS " if kosul else "FAIL ") + ad + (f" | {d}" if d else ""))


def gecer(method, path, **kw):
    try:
        E.ai_beyan_kapisi(method, path, **kw); return True
    except SystemExit:
        return False


CAM = E.ARTWORK_NOTE_CAM["en"]
POSTER = E.ARTWORK_NOTE["en"]
AI = E.AI_BEYAN["en"]
Y = "/shops/1/listings"
d = lambda t: {"description": "Text.\n\n" + t}

with E.artwork_kabul_cam():
    k("P1 cam baglami: yeni cumleli metin GECER (bilinen PASS)", gecer("POST", Y, data=d(CAM)))
    k("F1 cam baglami: cumlesiz metin FAIL (bilinen FAIL)", not gecer("POST", Y, data=d("Nothing here.")))
    k("F2 cam baglami: 'frame' iceren poster ARTWORK NOTE FAIL (bilinen FAIL)", not gecer("POST", Y, data=d(POSTER)) and "frame" in POSTER)
    k("F3 cam baglami: yarim cumle FAIL", not gecer("POST", Y, data=d(CAM.split(". ")[0] + ".")))
    k("F4 cam baglami: 'room and frame photos' degisikligi FAIL", not gecer("POST", Y, data=d(CAM.replace("scene", "frame"))))
    k("F5 cam baglami: tanimsiz dil (de) FAIL (ceviri henuz yok)", not gecer("PUT", Y + "/123/translations/de", data=d(CAM)))
    k("P2 cam baglami: eski AI cumlesi (en) hala GECER (kapi gevsemedi, daralmadi)", gecer("POST", Y, data=d(AI)))
k("F6 baglam DISINDA: cam cumlesi beyan sayilmaz", not gecer("POST", Y, data=d(CAM)))
with E.artwork_kabul():
    k("P3 poster baglami: poster ARTWORK NOTE GECER (poster akisi ayni)", gecer("POST", Y, data=d(POSTER)))
    k("F7 poster baglami: cam cumlesi beyan sayilmaz", not gecer("POST", Y, data=d(CAM)))
k("F8 baglam disi: poster ARTWORK NOTE sayilmaz (eski davranis)", not gecer("POST", Y, data=d(POSTER)))
with E.artwork_kabul(), E.artwork_kabul_cam():
    k("F9 iki baglam ic ice: poster notu sayilmaz, cam notu gecer", not gecer("POST", Y, data=d(POSTER)) and gecer("POST", Y, data=d(CAM)))
k("S1 sayaclar sifira doner", E._ARTWORK_CAM[0] == 0 and E._ARTWORK_KABUL[0] == 0)
try:
    with E.artwork_kabul_cam():
        raise KeyError("x")
except KeyError:
    pass
k("S2 istisnada sayac sifira doner", E._ARTWORK_CAM[0] == 0)
k("S3 poster ARTWORK_NOTE degismedi (9 dil)", set(E.ARTWORK_NOTE) == {"en", "de", "fr", "es", "it", "nl", "sv", "pl", "ja", "ru"} and "room and frame photos" in POSTER)
E.BEYAN_HATA.clear()   # beklenen FAIL kayitlari surec cikisinda ::error:: basilmasin (test_ai_beyan.py ile ayni)
print(f"\n{sum(sonuc)}/{len(sonuc)} PASS"); sys.exit(0 if all(sonuc) else 1)
