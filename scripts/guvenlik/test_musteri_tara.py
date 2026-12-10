#!/usr/bin/env python3
"""musteri_tara.tara() kisisellestirme kalibi testi (10 Ara 2026, #126 inceleme madde 6). Ag YOK (socket kapali), Etsy / GitHub YOK.
Bilinen PASS (yakalanmali): yeni ayni burc etiketi "Name Under <Burc> (Left)/(Right)" ve eski etiketler; formatted_name/value, question_text/answer,
(soru, cevap) demeti ve "Etiket: deger" satiri bicimleri. Bilinen FAIL (sayilmamali): maskeli deger, bos deger, kod satiri, soru olmayan etiket.
Degerler uydurma isimdir (musteri verisi yok). Calistir: python3 scripts/guvenlik/test_musteri_tara.py"""
import pathlib
import socket
import sys
import urllib.request

def _ag_yok(*a, **k):
    raise RuntimeError("TEST AGI KAPALI")

socket.socket = _ag_yok
socket.create_connection = _ag_yok
urllib.request.urlopen = _ag_yok
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import musteri_tara as M  # noqa: E402

HATA = []


def kontrol(ad, kosul, d=""):
    print(("PASS " if kosul else "FAIL ") + ad + (f" | {d}" if d else ""))
    if not kosul:
        HATA.append(ad)


def say(metin):
    return M.tara(metin).get("kisisellestirme", 0)


ETIKETLER = ("Name Under Leo (Left)", "Name Under Leo (Right)", "Name under Leo (left)", "Name Under Leo(Right)", "Name Under Gemini",
             "Name under Virgo", "Left name", "Right name", "Your message", "Personalization")
for e in ETIKETLER:
    kontrol(f"formatted_name/value: {e}", say('{"formatted_name": "%s", "formatted_value": "Mia"}' % e) == 1)
    kontrol(f"formatted_value/name (ters): {e}", say('{"formatted_value": "Mia", "formatted_name": "%s"}' % e) == 1)
    kontrol(f"question_text/answer: {e}", say('{"question_text": "%s", "answer": "Mia"}' % e) == 1)
    kontrol(f"question/value: {e}", say('{"question": "%s", "value": "Mia"}' % e) == 1)
    kontrol(f"(soru, cevap) demeti: {e}", say('("%s", "Mia")' % e) == 1)
    kontrol(f"'Etiket: deger' satiri: {e}", say("baslik\n%s: Mia\nson" % e) == 1)
    kontrol(f"'Etiket:deger' satiri, girintili: {e}", say("  %s:Mia Noah\n" % e) == 1)
kontrol("cok satirli: iki etiket satiri iki sayilir", say("Name Under Leo (Left): Mia\nName Under Leo (Right): Noah\n") == 2)
kontrol("personalization alani", say('{"personalization": "Mia and Noah"}') == 1)
# Bilinen FAIL (sayilmamali)
for ad, metin in (
        ("maskeli deger", '{"question_text": "Name Under Leo (Left)", "answer": "M***"}'),
        ("bos deger satiri", "Name Under Leo (Left):\n"),
        ("kod satiri (get)", 'Name Under Leo (Left): x.get("deger")\n'),
        ("kod satiri (parantez)", "Name Under Leo (Right): isim_etiketi_kanonik(ad, cift)\n"),
        ("soru olmayan etiket", '{"question_text": "Gift wrap", "answer": "Yes"}'),
        ("soru olmayan etiket satiri", "Primary color: Midnight Blue\n"),
        ("baska burc kelimesi (Name over)", '{"question_text": "Name over Leo (Left)", "answer": "Mia"}'),
        ("yan eki gecersiz (Middle)", '{"question_text": "Name Under Leo (Middle)", "answer": "Mia"}')):
    kontrol(f"bilinen FAIL sayilmaz: {ad}", say(metin) == 0, M.tara(metin))
kontrol("deger yazilmaz (tara yalniz sayi doner)", all(isinstance(v, int) for v in M.tara('("Name Under Leo (Left)", "Mia")').values()))
print(f"test_musteri_tara: {len(HATA)} FAIL")
sys.exit(1 if HATA else 0)
