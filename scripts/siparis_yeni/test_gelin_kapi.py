"""Gelin partisi kapisinin parcalari, sahte cizimle: Yengecli ciftin hikaye karti (30 Ara); sembol satirini bulma (28 Ara: iki uzun isim) ve kesilen onceden dolu cevap (28 Ara: 58 buyuk harf)"""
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


for y0 in (596, 620, 645, 672):
    s = OK.sembol_seridi(kart(y0))
    bekle(f"sembol satiri {y0}: tam bulunur, yazi ve cizgi disarida", s.shape[0] == 148 + 8 and s[:, 180:188].sum(0).min() == 148 and not s[0].any())
for y0 in (560, 580, 685, 700):
    bekle(f"sembol satiri {y0}: yeri yanlis, kabul edilmez", OK.sembol_seridi(kart(y0)).shape[0] == 1)
bekle("fazla buyuk sembol satiri kabul edilmez", OK.sembol_seridi(kart(620, h=170)).shape[0] == 1)
bekle("sembol yoksa bulunmaz", OK.sembol_seridi(kart(620, iki=False)).shape[0] == 1)
bekle("yarisi silinmis sembol satiri bulunmaz", OK.sembol_seridi(kart(620, h=60)).shape[0] == 1)


H = "One evening, {}, the most {} in town, walked into . There stood {}, a true {} with eyes, holding ."
for sa, x, sb, y, bek in (("Leo", "Leo", "Pisces", "Pisces", True), ("Cancer", "crab", "Leo", "Leo", True), ("Leo", "Leo", "Cancer", "crab at heart", True), ("Cancer", "crab", "Cancer", "crab at heart", True),
                          ("Cancer", "Cancer", "Leo", "Leo", False), ("Leo", "Leo", "Cancer", "Cancer", False), ("Leo", "crab", "Pisces", "Pisces", False), ("Leo", "Leo", "Pisces", "crab at heart", False),
                          ("Leo", "Pisces", "Pisces", "Leo", False), ("Cancer", "crab at heart", "Leo", "Leo", False)):
    bekle(f"hikaye karti {sa} + {sb}, yazan {x} + {y}: {'gecer' if bek else 'kalir'}", OK.hikaye_burcu(H.format("Mia", x, "Jack", y), "Mia", sa, "Jack", sb) == bek)
bekle("hikaye karti: isimler yer degismis, kalir", not OK.hikaye_burcu(H.format("Jack", "crab", "Mia", "Leo"), "Mia", "Cancer", "Jack", "Leo"))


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


def iki_satir(yol, dy, metin="M" * 4, taban=(13, 3)):
    """iki satirli cevap; dy: yukari kayma (pt)"""
    sayfa(yol, 8)
    with pikepdf.open(yol, allow_overwriting_input=True) as k:
        ap = k.pages[0].Annots[0].AP.N
        t = " ".join(f"BT /F 10 Tf 2 {y + dy} Td ({metin}) Tj ET" for y in taban)
        ap.write(f"q 0 0 200 24 re W n 0 0 0 rg {t} Q".encode())
        k.save(yol)


with tempfile.TemporaryDirectory() as g:
    for n, bek in ((5, []), (11, []), (12, ["answer_1"]), (20, ["answer_1"])):
        sayfa(Path(g) / f"{n}.pdf", n)
        r = OK.kutu_tasan(Path(g) / f"{n}.pdf")
        bekle(f"{n} harf: {'kesik yakalanir' if bek else 'gecer'}", r == bek)
    for dy, bek in ((0, []), (5, ["answer_1"]), (-5, ["answer_1"])):
        iki_satir(Path(g) / "2.pdf", dy)
        r = OK.kutu_tasan(Path(g) / "2.pdf")
        bekle(f"iki satir, {dy} pt kaymis: {'kesik yakalanir' if bek else 'gecer'}", r == bek)
    for taban, ad in (((13, -30), "ikinci"), ((60, 3), "birinci")):
        iki_satir(Path(g) / "2.pdf", 0, taban=taban)
        bekle(f"iki satir, {ad} satir kutunun disinda: yakalanir", OK.kutu_tasan(Path(g) / "2.pdf") == ["answer_1"])
    iki_satir(Path(g) / "2.pdf", 0, "")
    bekle("cevap yazilmis ama sayfada gorunmuyor: yakalanir", OK.kutu_tasan(Path(g) / "2.pdf") == ["answer_1"])
raise SystemExit(1 if HATA else 0)
