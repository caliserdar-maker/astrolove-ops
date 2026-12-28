"""Gelin partisi kapisinin iki parcasi, sahte cizimle: sembol satirini bulma (28 Ara: iki uzun isim) ve kesilen onceden dolu cevap (28 Ara: 58 buyuk harf)"""
import tempfile
from pathlib import Path

import numpy as np
import pikepdf
from pikepdf import Array, Dictionary, Name

import ozel_kapi as OK

HATA = []


def bekle(ad, ok):
    print("ok  " if ok else "HATA", ad)
    HATA.extend([] if ok else [ad])


def kart(y0, h=148, iki=True):
    J = np.zeros((1680, 1200), bool)
    J[y0 - 60:y0 - 40, 100:1100:7] = True                 # ustteki yazi satiri
    for x in (180, 420) if iki else ():
        J[y0:y0 + h, x:x + 8] = True
        J[y0 + h // 2, x:x + 90] = True
    J[y0 + h + 60:y0 + h + 64, 60:1140] = True            # alttaki cizgi
    return J


for y0 in (620, 650, 700):
    s = OK.sembol_seridi(kart(y0))
    bekle(f"sembol satiri {y0}: tam bulunur, yazi ve cizgi disarida", s.shape[0] == 148 + 8 and s[:, 180:188].sum(0).min() == 148 and not s[0].any())
bekle("sembol yoksa bulunmaz", OK.sembol_seridi(kart(650, iki=False)).shape[0] == 1)
bekle("yarisi silinmis sembol satiri bulunmaz", OK.sembol_seridi(kart(650, h=60)).shape[0] == 1)


def sayfa(yol, metin_en, pt=20):
    k = pikepdf.new()
    k.add_blank_page(page_size=(400, 200))
    ap = k.make_stream(f"q BT 0 0 0 rg /F {pt} Tf 2 6 Td ({'M' * metin_en}) Tj ET Q".encode())
    ap.update(Dictionary(Type=Name.XObject, Subtype=Name.Form, BBox=Array([0, 0, 200, 24]), Resources=Dictionary(Font=Dictionary(F=Dictionary(Type=Name.Font, Subtype=Name.Type1, BaseFont=Name.Helvetica)))))
    alan = k.make_indirect(Dictionary(FT=Name.Tx, T=pikepdf.String("answer_1"), V=pikepdf.String("M" * metin_en), DA=pikepdf.String("0 g /F 20 Tf")))
    w = k.make_indirect(Dictionary(Type=Name.Annot, Subtype=Name.Widget, Parent=alan, Rect=Array([100, 80, 300, 104]), F=4, AP=Dictionary(N=k.make_indirect(ap))))
    alan.Kids = Array([w])
    k.pages[0].Annots = Array([w])
    k.Root.AcroForm = Dictionary(Fields=Array([alan]))
    k.save(yol)


with tempfile.TemporaryDirectory() as g:
    for n, bek in ((5, []), (11, []), (12, ["answer_1"]), (20, ["answer_1"])):
        sayfa(Path(g) / f"{n}.pdf", n)
        r = OK.kutu_tasan(Path(g) / f"{n}.pdf")
        bekle(f"{n} harf: {'kesik yakalanir' if bek else 'gecer'}", r == bek)
raise SystemExit(1 if HATA else 0)
