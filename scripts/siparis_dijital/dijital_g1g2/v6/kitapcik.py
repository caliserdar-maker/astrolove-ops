# -*- coding: utf-8 -*-
"""Our Zodiac Story kitapcigi (G1-5 = G2-15), 8 sayfa: kapak; A profili; B profili; How you fit; guclu yanlar + nazik not;
How to love; ortak takvim; Our story. K8: bu sayfalarda yalniz ciftin iki burcunun ADI gecer (cark cizimi yalniz isaret)."""
import math

from reportlab.lib.colors import HexColor
from reportlab.lib.units import inch

import g1g2_ortak as O
import zengin_ortak as Z
import icerik as I
import metin_burc as TB
import sayfa_ortak as S

MUR, GRI = O.MUREKKEP, Z.YAZI_GRI
HIKAYE = ["Where we met", "My first impression of you", "Our song", "Our place", "Our inside joke",
          "What we love doing together", "Our next adventure"]


def _kapak(c, W, H, sym_b, sym_k, oran, gorunen):
    O.sayfa_zemin(c, W, H, O.LACIVERT)
    m = 0.45 * inch
    Z.altin_cerceve(c, sym_k, m, m, W - 2 * m, H - 2 * m, 0, 0.8)
    O.sembol_ciz(c, sym_b, oran, W / 2, H * 0.6, yukseklik=H * 0.36, genislik=W * 0.55)
    c.setFillColor(Z.KOYU_ZEMIN_YAZI)
    c.setFont("Corm-SB", 40)
    c.drawCentredString(W / 2, H * 0.29, "Our Zodiac Story")
    S.bolum_yazi(c, sym_k, gorunen.upper(), "Mont-SB", 10.5, W / 2, H * 0.245, aralik=2.4, koyu_zemin=True)
    S.kucuk(c, "A little booklet written for your two signs", W / 2, H * 0.205, 9.5, hiza="orta",
            renk=Z.KOYU_ZEMIN_YAZI)


def _profil(c, W, H, sym, oran, k):
    S.beyaz(c, W, H)
    t, s = TB.TEMEL[k], TB.burc(k)
    S.isaret_ciz(c, k, W / 2, H - 1.25 * inch, 46)
    Z.baslik(c, W, H - 2.35 * inch, sym, I.AD[k], ust_yazi="Profile", boy=36)
    x, y = 1.0 * inch, H - 2.95 * inch
    gez = t[2] + (f", traditionally {t[3]}" if t[3] else "")
    bilgi = [("ELEMENT", t[0]), ("QUALITY", t[1]), ("RULED BY", gez), ("DATES", Z.BURC[k]["tarih"])]
    cw = (W - 2 * x) / 4
    for i, (bas, deg) in enumerate(bilgi):
        cx = x + cw * i + cw / 2
        S.kucuk(c, bas, cx, y, 7.6, hiza="orta", renk=MUR, font="Mont-SB")
        bb, ss = S.sigdir(deg, "Corm-SB", cw - 8, 0.45 * inch, 14, 10.5, max_satir=2, hiza="orta", etiket="profil bilgi")
        S.ciz_satirlar(c, ss, "Corm-SB", bb, cx, y - 0.24 * inch, satir_k=1.1, hiza="orta")
    y -= 0.9 * inch
    bb, ss = S.sigdir(s["profil"], "Corm-SB", W - 2 * x, 2.0 * inch, 15, 11, satir_k=1.38, etiket="profil")
    y = S.ciz_satirlar(c, ss, "Corm-SB", bb, x, y, satir_k=1.38) - 0.15 * inch
    S.bolum_yazi(c, sym, "IN THREE WORDS", "Mont-SB", 10, x, y, hiza="sol", aralik=1.8)
    S.ciz_satirlar(c, ["  ·  ".join(w.capitalize() for w in s["ozellik"])], "Corm-SBI", 17, x, y - 0.3 * inch)
    y -= 0.75 * inch
    S.bolum_yazi(c, sym, "LOVES", "Mont-SB", 10, x, y, hiza="sol", aralik=1.8)
    y -= 0.28 * inch
    n = 3
    for i, sv in enumerate(s["sever"]):
        kx, ky = x + (i // n) * (W - 2 * x) / 2, y - (i % n) * 20
        Z.madde_imi(c, kx + 3, ky + 3.5, 1.6)
        S.ciz_satirlar(c, [sv[0].upper() + sv[1:]], "Corm-SBI", 14, kx + 0.18 * inch, ky)
    y -= n * 20 + 0.12 * inch
    S.bolum_yazi(c, sym, "HOW THEY SHOW LOVE", "Mont-SB", 10, x, y, hiza="sol", aralik=1.8)
    bb, ss = S.sigdir(s["tarz"], "Corm-SBI", W - 2 * x, 1.0 * inch, 14.5, 11, satir_k=1.3, etiket="tarz")
    y = S.ciz_satirlar(c, ss, "Corm-SBI", bb, x, y - 0.3 * inch, satir_k=1.3)
    if y < 0.6 * inch:
        raise ValueError(f"profil tasti {k}")


def carki_ciz(c, cx, cy, r, a, b, sym):
    """12 dilimli zodyak carki: yalniz isaretler (ad yok); ciftin iki burcu dolu daire icinde, aralarinda cizgi."""
    c.saveState()
    c.setStrokeColor(S.SATIR)
    c.setLineWidth(0.7)
    c.circle(cx, cy, r, stroke=1, fill=0)
    c.circle(cx, cy, r * 0.62, stroke=1, fill=0)
    for i in range(12):
        t = math.radians(90 - i * 30)
        c.line(cx + r * 0.62 * math.cos(t), cy + r * 0.62 * math.sin(t), cx + r * math.cos(t), cy + r * math.sin(t))
    yer = {}
    for i, k in enumerate(TB.SIRA):
        t = math.radians(90 - i * 30 - 15)
        px, py = cx + r * 0.81 * math.cos(t), cy + r * 0.81 * math.sin(t)
        yer[k] = (px, py)
        if k in (a, b):
            c.setFillColor(O.LACIVERT)
            c.circle(px, py, r * 0.15, stroke=0, fill=1)
            S.isaret_ciz(c, k, px, py, r * 0.17, renk=Z.KOYU_ZEMIN_YAZI)
        else:
            S.isaret_ciz(c, k, px, py, r * 0.13, renk=HexColor("#7D869F"))
    c.setStrokeColor(O.LACIVERT)
    c.setLineWidth(1.0)
    (ax, ay), (bx, by) = yer[a], yer[b]
    c.line(ax, ay, bx, by)
    c.restoreState()


def _uyum(c, W, H, sym, oran, a, b, cift):
    S.beyaz(c, W, H)
    Z.baslik(c, W, H - 1.0 * inch, sym, "How you fit", ust_yazi="Your two signs together", boy=30)
    el, ni, (d, me), pr = TB.element(a, b), TB.nitelik(a, b), TB.mesafe(a, b), TB.cift(cift)
    x, y = 1.0 * inch, H - 1.7 * inch
    bb, ss = S.sigdir(pr["giris"], "Corm-SBI", W - 2 * x, 1.6 * inch, 15.5, 11, satir_k=1.33, etiket="uyum giris")
    y = S.ciz_satirlar(c, ss, "Corm-SBI", bb, x, y, satir_k=1.33) - 0.15 * inch
    carki_ciz(c, W / 2, y - 1.35 * inch, 1.25 * inch, a, b, sym)
    y -= 2.85 * inch
    for bas, m in (("ELEMENTS", el["paragraf"]), ("QUALITIES", I.doldur(ni["paragraf"], a, b)),
                   ("ON THE WHEEL", I.sayim(a, b)[0] + " " + me["paragraf"].split(". ", 1)[1])):
        S.bolum_yazi(c, sym, bas, "Mont-SB", 10, x, y, hiza="sol", aralik=1.8)
        bb, ss = S.sigdir(m, "Corm-SB", W - 2 * x, 1.0 * inch, 13.5, 10.5, satir_k=1.3, etiket="uyum")
        y = S.ciz_satirlar(c, ss, "Corm-SB", bb, x, y - 0.27 * inch, satir_k=1.3) - 0.1 * inch
    if y < 0.5 * inch:
        raise ValueError(f"uyum tasti (y={y:.0f})")


def _guclu(c, W, H, sym, oran, a, b, cift):
    S.beyaz(c, W, H)
    O.sembol_ciz(c, sym, oran, W / 2, H - 1.0 * inch, yukseklik=0.8 * inch)
    Z.baslik(c, W, H - 2.0 * inch, sym, "What makes you strong", ust_yazi="Your strengths", boy=28)
    el, ni, (d, me), pr = TB.element(a, b), TB.nitelik(a, b), TB.mesafe(a, b), TB.cift(cift)
    x, y = 1.1 * inch, H - 2.7 * inch
    for g in pr["guclu"] + el["guclu"] + ni["guclu"] + me["guclu"]:
        Z.madde_imi(c, x + 3, y + 4, 1.8)
        bb, ss = S.sigdir(g, "Corm-SB", W - 2 * x - 0.25 * inch, 0.8 * inch, 16, 12, satir_k=1.25, etiket="guclu")
        y = S.ciz_satirlar(c, ss, "Corm-SB", bb, x + 0.25 * inch, y, satir_k=1.25) - 0.16 * inch
    y -= 0.2 * inch
    kh = 1.55 * inch
    Z.altin_cerceve(c, sym, x, y - kh, W - 2 * x, kh, 8, 0.8, dolgu=O.KREM)
    S.bolum_yazi(c, sym, "A GENTLE NOTE", "Mont-SB", 10, W / 2, y - 0.38 * inch, aralik=2)
    bb, ss = S.sigdir(pr["nazik"], "Corm-SBI", W - 2 * x - 0.6 * inch, kh - 0.6 * inch, 16, 11, satir_k=1.3,
                      hiza="orta", etiket="nazik")
    S.ciz_satirlar(c, ss, "Corm-SBI", bb, W / 2, y - 0.72 * inch, satir_k=1.3, hiza="orta")
    if y - kh < 0.6 * inch:
        raise ValueError("guclu sayfasi tasti")


def _sevmek(c, W, H, sym, oran, a, b):
    S.beyaz(c, W, H)
    Z.baslik(c, W, H - 1.0 * inch, sym, "How to love each other", ust_yazi="Five small tips each", boy=28)
    col = (W - 1.8 * inch) / 2
    en_alt = H
    for i, k in enumerate((a, b)):
        x = 0.9 * inch + i * col + 0.1 * inch
        y = H - 1.75 * inch
        S.isaret_ciz(c, k, x + col / 2 - 0.1 * inch, y, 22)
        S.bolum_yazi(c, sym, f"HOW TO LOVE {I.edat(I.AD[k]).upper()}", "Mont-SB", 10, x + col / 2 - 0.1 * inch,
                     y - 0.42 * inch, aralik=1.4)
        y -= 0.8 * inch
        for j, ip in enumerate(TB.burc(k)["sevmek"], 1):
            Z.altin_yazi(c, sym, str(j), "Mont-SB", Z.RAKAM_PT, x, y, hiza="sol", aci=Z.RAKAM_ACI)
            bb, ss = S.sigdir(ip, "Corm-SB", col - 0.55 * inch, 1.2 * inch, 14.5, 11, satir_k=1.28, etiket="sevmek")
            y = S.ciz_satirlar(c, ss, "Corm-SB", bb, x + 0.3 * inch, y, satir_k=1.28) - 0.18 * inch
        en_alt = min(en_alt, y)
    if en_alt < 0.6 * inch:
        raise ValueError("sevmek sayfasi tasti")


def _takvim(c, W, H, sym, oran, a, b):
    S.beyaz(c, W, H)
    Z.baslik(c, W, H - 1.0 * inch, sym, "Our calendar", ust_yazi="Dates to remember", boy=28)
    x, y = 1.0 * inch, H - 1.8 * inch
    kw = (W - 2 * x - 0.3 * inch) / 2
    for i, k in enumerate((a, b)):
        kx = x + i * (kw + 0.3 * inch)
        kh = 2.1 * inch
        Z.altin_cerceve(c, sym, kx, y - kh, kw, kh, 8, 0.8, dolgu=O.KREM)
        S.isaret_ciz(c, k, kx + kw / 2, y - 0.4 * inch, 22)
        S.bolum_yazi(c, sym, f"{I.AD[k].upper()} SEASON", "Mont-SB", 10, kx + kw / 2, y - 0.85 * inch, aralik=1.8)
        c.setFillColor(MUR)
        c.setFont("Corm-SB", 18)
        c.drawCentredString(kx + kw / 2, y - 1.2 * inch, Z.BURC[k]["tarih"])
        S.kucuk(c, f"Birthday of our {I.AD[k]}", kx + 0.25 * inch, y - 1.62 * inch, 8.5, renk=MUR)
        c.setStrokeColor(S.SATIR)
        c.line(kx + 0.25 * inch, y - 1.88 * inch, kx + kw - 0.25 * inch, y - 1.88 * inch)
        S.bos_alan(c, f"birthday_{k.lower()}", kx + 0.25 * inch, y - 1.86 * inch, kw - 0.5 * inch, 0.22 * inch, boy=12)
    y -= 2.5 * inch
    S.kucuk(c, "Season dates can shift by a day from year to year.", W / 2, y, 8, hiza="orta")
    y -= 0.4 * inch
    for bas in ("Our anniversary", "The day we met", "Our first date", "Another date we never forget"):
        S.bolum_yazi(c, sym, bas.upper(), "Mont-SB", 10, x, y, hiza="sol", aralik=1.6)
        c.setStrokeColor(S.SATIR)
        c.line(x, y - 0.32 * inch, W - x, y - 0.32 * inch)
        S.bos_alan(c, "tarih_" + bas.split()[-1].lower() + str(len(bas)), x, y - 0.3 * inch, W - 2 * x, 0.24 * inch, boy=12)
        y -= 0.78 * inch
    if y < 0.5 * inch:
        raise ValueError("takvim tasti")


def _hikaye(c, W, H, sym, oran):
    S.beyaz(c, W, H)
    Z.baslik(c, W, H - 1.0 * inch, sym, "Our story", ust_yazi="Fill this in together", boy=28)
    x, y = 1.0 * inch, H - 1.75 * inch
    ara = (y - 0.7 * inch) / len(HIKAYE)
    for i, h in enumerate(HIKAYE):
        S.bolum_yazi(c, sym, h.upper(), "Mont-SB", 10, x, y, hiza="sol", aralik=1.6)
        c.setStrokeColor(S.SATIR)
        c.setLineWidth(0.5)
        for j in range(2):
            ly = y - 0.34 * inch - j * 0.32 * inch
            c.line(x, ly, W - x, ly)
        S.bos_alan(c, f"story_{i + 1}", x, y - 0.66 * inch, W - 2 * x, 0.62 * inch, boy=12, cok_satir=True)
        y -= ara


def kitapcik(c, W, H, sym_b, sym_k, oran, cift, sira, gorunen):
    a, b = sira if sira else cift.split("_")
    _kapak(c, W, H, sym_b, sym_k, oran, gorunen)
    c.showPage()
    for k in (a, b):
        _profil(c, W, H, sym_k, oran, k)
        c.showPage()
    _uyum(c, W, H, sym_k, oran, a, b, cift)
    c.showPage()
    _guclu(c, W, H, sym_k, oran, a, b, cift)
    c.showPage()
    _sevmek(c, W, H, sym_k, oran, a, b)
    c.showPage()
    _takvim(c, W, H, sym_k, oran, a, b)
    c.showPage()
    _hikaye(c, W, H, sym_k, oran)
    c.showPage()
    return 8
