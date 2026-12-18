# -*- coding: utf-8 -*-
"""G1 Open When ZENGIN surum (Z1 ornegi, 18 Ara 2026; KARARLAR_20261218_50). Onayli uret_g1.py DEGISMEZ.

Kullanim (once onbellek: python sembol_onbellek.py; ANY_SIGN_SEMBOL_ONBELLEK ya da --onbellek):
  python zengin_g1.py PISCES_SCORPIO --cikti DIZIN      # 2 PDF (US Letter + A4) + onizleme JPG
Tasarim nihai degil (KARARLAR_20261218_49): --hepsi YOK, yalniz tek cift ornegi.
"""
import argparse
import io
import os
import sys

from reportlab.lib.colors import HexColor
from reportlab.lib.units import inch
from reportlab.pdfgen import canvas

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import g1g2_ortak as O  # noqa: E402
import zengin_ortak as Z  # noqa: E402
import zengin_mektup as M  # noqa: E402

# Klasik "open when" anlari: onayli 12 + 12 yeni (rakip setlerde yaygin; RAKIP_ICERIK_20261218.md)
KLASIK = [
    "you miss me", "you can't sleep", "it's our anniversary", "you need a laugh",
    "you're feeling sad", "you're stressed", "you need a hug", "it's your birthday",
    "we just had a fight", "you feel lonely", "you need motivation", "you want to know how much I love you",
    "you had a bad day", "you're sick", "it's a rainy day", "you're happy",
    "you're nervous", "you can't stop thinking about me", "it's Valentine's Day", "it's the holidays",
    "you want to remember our first date", "you're proud of yourself", "you feel like giving up", "you need a smile",
]
BOS_SAYFA = 3            # 3 x 12 = 36 bos etiket; dolu 36 (24 klasik + 12 cifte ozel): yarisi bos kurali

ET_W, ET_H = 3.5 * inch, 1.5 * inch
SUTUN, SATIR = 2, 6

# Yazma ipuclari: klasik anlar icin cumle baslangiclari (kalip ifade; alici kendi mektubunu yazar)
IPUCU = [
    ("you miss me", "The thing I miss most when we're apart is ..."),
    ("you can't sleep", "Close your eyes and picture our favorite place: ..."),
    ("it's our anniversary", "On the day we met, I never thought ..."),
    ("you need a laugh", "Remember the time we laughed so hard that ..."),
    ("you're feeling sad", "It's okay to feel this way. Here is what I want you to know: ..."),
    ("you're stressed", "Take a deep breath. Here are three things you're great at: ..."),
    ("you need a hug", "Imagine this letter is a hug from me, because ..."),
    ("it's your birthday", "My wish for you this year is ..."),
    ("we just had a fight", "Even when we disagree, I never stop ..."),
    ("you feel lonely", "Wherever you are, I'm thinking of you because ..."),
    ("you need motivation", "I believe in you because ..."),
    ("you want to know how much I love you", "I love you more than ..."),
]

NASIL = [
    "Print the pages you need at 100% (\"Actual size\"). Use the file that matches your paper: US Letter or A4.",
    "Cut out the labels and the envelopes on the dashed lines. Fold each envelope on the dotted lines, glue the side flaps.",
    "Write your own letter for each moment, or use the 36 ready letters: cut, sign and add a line of your own if you like. The letter pages and the writing ideas page help you start.",
    "Fold each letter in four (half-page notes in half), put it in an envelope and add its label, or write the moment on the envelope front.",
    "Tick off each letter on the tracker, tie the envelopes with a ribbon or put them in a box, and add the gift tag.",
]
NOTLAR = [
    "Card stock (about 65 to 110 lb, 176 to 300 gsm) works best for labels and envelopes. Letters print well on normal paper.",
    "You can also print the label pages on full-sheet sticker paper and peel them off.",
    "The blank labels can be filled in on screen before printing, in a PDF app that supports form fields. You can also write by hand.",
    "Print only the pages you need, as many times as you like. You do not need to print the cover.",
    "Colors can look a little different on screen and on paper. For personal use only. This is a printable digital file; nothing will be shipped.",
]


def etiket_ciz(c, x, y, sym, oran, metin=None, w=ET_W, h=ET_H, alan_adi=None, bas="OPEN WHEN"):
    """Onayli etiket bicimi; altin ogeler sembol dokusunda. metin None: bos (yazilabilir) etiket."""
    ic = 0.09 * inch
    c.saveState()
    Z.altin_cerceve(c, sym, x + ic, y + ic, w - 2 * ic, h - 2 * ic, 6, 0.9, dolgu=O.KREM)
    Z.altin_cerceve(c, sym, x + ic + 3, y + ic + 3, w - 2 * ic - 6, h - 2 * ic - 6, 4, 0.35)
    sh = 0.92 * inch
    sw = min(sh * oran, (1.0 if oran <= 1.2 else 1.3) * inch)
    sh = sw / oran
    sx = x + ic + 0.13 * inch
    O.sembol_ciz(c, sym, oran, sx + sw / 2, y + h / 2, yukseklik=sh, genislik=sw)
    ax = sx + sw + 0.12 * inch
    c.setStrokeColor(O.CIZGI)
    c.setLineWidth(0.5)
    c.line(ax, y + h * 0.24, ax, y + h * 0.76)
    tx0 = ax + 0.12 * inch
    tx1 = x + w - ic - 0.14 * inch
    tw = tx1 - tx0
    cx = (tx0 + tx1) / 2
    bas_boy = 7.6
    if metin is not None:
        boy, satirlar = O.sigdir(metin, "Corm-SBI", tw, 0.78 * inch, bas=18, min_boy=11, max_satir=3, etiket="Z1 etiket")
        blok = bas_boy + 6 + len(satirlar) * boy * 1.12 - boy * 0.25
        ust = y + h / 2 + blok / 2
        Z.altin_yazi(c, sym, bas, "Mont-SB", bas_boy, cx, ust - bas_boy * 0.8, aralik=1.9)
        O.satirlari_ciz(c, satirlar, "Corm-SBI", boy, cx, ust - bas_boy - 6, renk=O.MUREKKEP)
    else:
        ust = y + h / 2 + 0.36 * inch
        Z.altin_yazi(c, sym, bas, "Mont-SB", bas_boy, cx, ust - bas_boy * 0.8, aralik=1.9)
        c.setStrokeColor(O.CIZGI)
        c.setLineWidth(0.6)
        for k in range(2):
            ly = ust - 0.34 * inch - k * 0.3 * inch
            c.line(tx0 + 2, ly, tx1 - 2, ly)
        if alan_adi:            # her cizgiye kendi tek satirlik alani: yazi cizginin ustune oturur, basliga binmez
            for k, ek in enumerate("ab"):
                ly = ust - 0.34 * inch - k * 0.3 * inch
                Z.yazilabilir_alan(c, f"{alan_adi}_{ek}", tx0, ly + 1, tw, 0.22 * inch, boy=13)
    c.restoreState()


def etiket_sayfasi(c, W, H, sym, oran, metinler, ust_yazi, alan_on=None, bas="OPEN WHEN"):
    O.sayfa_zemin(c, W, H, Z.BEYAZ)
    gw, gh = SUTUN * ET_W, SATIR * ET_H
    x0 = (W - gw) / 2
    y0 = (H - gh) / 2 - 0.12 * inch
    for i, m in enumerate(metinler):
        r, k = divmod(i, SUTUN)
        ad = f"{alan_on}_{i + 1}" if (alan_on and m is None) else None
        etiket_ciz(c, x0 + k * ET_W, y0 + gh - (r + 1) * ET_H, sym, oran, m, alan_adi=ad, bas=bas)
    O.kesim_izgarasi(c, x0, y0, SUTUN, SATIR, ET_W, ET_H)
    ust = y0 + gh + 0.3 * inch
    O.makas(c, x0, ust - 1)
    c.setFillColor(HexColor("#7A7A7A"))
    c.setFont("Mont-R", 8)
    c.drawString(x0 + 14, ust, "Cut along the dashed lines")
    Z.altin_yazi(c, sym, ust_yazi.upper(), "Mont-SB", 7.6, x0 + gw, ust, hiza="sag", aralik=1.8)


def mektup_sayfasi(c, W, H, sym, oran, tasarim, gorunen=None):
    """A: cizgili. B: 'Open when' basligi + imza. C: iki yarim sayfa kisa not (kesilir)."""
    O.sayfa_zemin(c, W, H, Z.BEYAZ)
    kx = 0.95 * inch
    aralik = 0.36 * inch
    if tasarim == "C":
        yh = (H - 0.9 * inch) / 2
        for i in range(2):
            yb = 0.45 * inch + (1 - i) * yh
            O.sembol_ciz(c, sym, oran, W / 2, yb + yh - 0.62 * inch, yukseklik=0.62 * inch)
            Z.altin_yazi(c, sym, "OPEN WHEN", "Mont-SB", 8.5, kx, yb + yh - 1.3 * inch, hiza="sol", aralik=2)
            tw = O.pdfmetrics.stringWidth("OPEN WHEN", "Mont-SB", 8.5) + 2 * 8
            c.setStrokeColor(O.CIZGI)
            c.setLineWidth(0.5)
            yy = yb + yh - 1.3 * inch - 2
            c.line(kx + tw + 8, yy, W - kx, yy)
            yy -= aralik * 1.3
            while yy > yb + 0.95 * inch:
                c.line(kx, yy, W - kx, yy)
                yy -= aralik
            c.setFillColor(O.MUREKKEP)
            c.setFont("Corm-SBI", 14)
            lw = O.pdfmetrics.stringWidth("With love,", "Corm-SBI", 14)
            c.drawString(W / 2 + 0.3 * inch, yb + 0.55 * inch, "With love,")
            c.line(W / 2 + 0.3 * inch + lw + 6, yb + 0.54 * inch, W - kx, yb + 0.54 * inch)
        c.saveState()
        c.setStrokeColor(O.GRI_KESIM)
        c.setDash(3, 3)
        c.setLineWidth(0.5)
        c.line(0.3 * inch, H / 2, W - 0.3 * inch, H / 2)
        c.restoreState()
        O.makas(c, 0.32 * inch, H / 2 + 3)
        return
    ust = H - 0.75 * inch
    O.sembol_ciz(c, sym, oran, W / 2, ust - 0.42 * inch, yukseklik=0.84 * inch)
    y = ust - 1.12 * inch
    Z.altin_hat(c, sym, W / 2 - 0.55 * inch, y, W / 2 + 0.55 * inch, 0.7)
    alt = 0.95 * inch
    c.setStrokeColor(O.CIZGI)
    c.setLineWidth(0.5)
    y -= 0.62 * inch
    if tasarim == "A":
        while y >= alt:
            c.line(kx, y, W - kx, y)
            y -= aralik
        return
    tw = Z.altin_yazi(c, sym, "OPEN WHEN", "Mont-SB", 9, kx, y + 3, hiza="sol", aralik=1.9)
    c.setStrokeColor(O.CIZGI)
    c.line(kx + tw + 8, y, W - kx, y)
    y -= aralik * 1.5
    son = alt + aralik * 1.0
    while y >= son:
        c.line(kx, y, W - kx, y)
        y -= aralik
    c.setFillColor(O.MUREKKEP)
    c.setFont("Corm-SBI", 15)
    iy = alt + 0.05 * inch
    c.drawString(W / 2 + 0.2 * inch, iy, "With love,")
    lw = O.pdfmetrics.stringWidth("With love,", "Corm-SBI", 15)
    c.line(W / 2 + 0.2 * inch + lw + 6, iy - 1, W - kx, iy - 1)


def hazir_mektup_sayfasi(c, W, H, sym, oran, ciftler):
    """Iki yarim sayfa hazir mektup (kesilir, ortadan katlanir). ciftler: [(etiket, govde), ...] en cok 2."""
    O.sayfa_zemin(c, W, H, Z.BEYAZ)
    kx = 1.15 * inch
    yh = (H - 0.9 * inch) / 2
    for i, (et, govde) in enumerate(ciftler):
        yb = 0.45 * inch + (1 - i) * yh
        ust = yb + yh
        O.sembol_ciz(c, sym, oran, W / 2, ust - 0.5 * inch, yukseklik=0.5 * inch)
        Z.altin_yazi(c, sym, "OPEN WHEN", "Mont-SB", 8.5, W / 2, ust - 1.02 * inch, aralik=2)
        boy, satirlar = O.sigdir(et, "Corm-SBI", W - 2 * kx, 0.3 * inch, bas=19, min_boy=15, max_satir=1, etiket="mektup basligi")
        O.satirlari_ciz(c, satirlar, "Corm-SBI", boy, W / 2, ust - 1.13 * inch, renk=O.MUREKKEP)
        Z.altin_hat(c, sym, W / 2 - 0.45 * inch, ust - 1.58 * inch, W / 2 + 0.45 * inch, 0.6)
        son = Z.paragraf(c, govde, "Corm-SB", 14.5, kx, ust - 1.95 * inch, W - 2 * kx, satir=1.45, yetim_yok=True)
        # kisisel not: P.S. + en az 1, en cok 2 yazi cizgisi (imzanin ustunde)
        ps_y = son - 0.12 * inch
        if ps_y - 0.34 * inch < yb + 0.85 * inch:
            raise ValueError(f"hazir mektup yarim sayfaya sigmiyor: {et} (y={son:.1f})")
        c.setFillColor(O.MUREKKEP)
        c.setFont("Corm-SBI", 14)
        c.drawString(kx, ps_y, "P.S.")
        c.setStrokeColor(O.CIZGI)
        c.setLineWidth(0.5)
        pw = O.pdfmetrics.stringWidth("P.S.", "Corm-SBI", 14) + 6
        c.line(kx + pw, ps_y - 1, W - kx, ps_y - 1)
        yy = ps_y - 0.34 * inch
        if yy > yb + 0.85 * inch:
            c.line(kx, yy, W - kx, yy)
        c.setFillColor(O.MUREKKEP)
        c.setFont("Corm-SBI", 14)
        lw = O.pdfmetrics.stringWidth("With love,", "Corm-SBI", 14)
        c.drawString(W / 2 + 0.3 * inch, yb + 0.5 * inch, "With love,")
        c.setStrokeColor(O.CIZGI)
        c.setLineWidth(0.5)
        c.line(W / 2 + 0.3 * inch + lw + 6, yb + 0.49 * inch, W - kx, yb + 0.49 * inch)
    c.saveState()
    c.setStrokeColor(O.GRI_KESIM)
    c.setDash(3, 3)
    c.setLineWidth(0.5)
    c.line(0.3 * inch, H / 2, W - 0.3 * inch, H / 2)
    c.restoreState()
    O.makas(c, 0.32 * inch, H / 2 + 3)


def ipucu_sayfasi(c, W, H, sym, oran, a, b):
    O.sayfa_zemin(c, W, H, Z.BEYAZ)
    Z.baslik(c, W, H - 1.15 * inch, sym, "Not sure what to write?", ust_yazi="Writing ideas", boy=26)
    x = 0.95 * inch
    maxw = W - 2 * x
    y = H - 1.85 * inch
    for an, bas in IPUCU:
        Z.altin_yazi(c, sym, ("OPEN WHEN " + an).upper(), "Mont-SB", 7.4, x, y, hiza="sol", aralik=1.3)
        y = Z.paragraf(c, bas, "Corm-SBI", 13, x, y - 14, maxw, satir=1.15) - 7
    y -= 0.08 * inch
    Z.altin_hat(c, sym, W / 2 - 0.6 * inch, y + 6, W / 2 + 0.6 * inch, 0.6)
    y -= 0.18 * inch
    Z.altin_yazi(c, sym, "JUST FOR THE TWO OF YOU", "Mont-SB", 7.6, W / 2, y, aralik=2)
    y -= 16
    sira = [a, b] if a != b else [a]
    for k in sira:
        d = Z.BURC[k]
        y = Z.paragraf(c, f"For your {d['ad']}: {d['ipucu']}", "Mont-R", 9.6, W / 2, y, maxw, hiza="orta",
                       satir=1.3) - 3
    if y < 0.5 * inch:
        raise ValueError(f"ipucu sayfasi tasti (y={y:.1f})")


def takip_sayfasi(c, W, H, sym, oran):
    xs, y, sh = Z.takip_sayfasi(c, W, H, sym, "Letter tracker", "Keep track",
                                [("Open when ...", 6.0), ("Written", 1.3), ("Opened on", 2.2)], 24)
    for i in range(24):
        yy = y - (i + 1) * sh
        c.setFillColor(HexColor("#9AA0B5"))
        c.setFont("Mont-R", 7.5)
        c.drawRightString(xs[0] - 4, yy + sh * 0.32, str(i + 1))


ILK_ZARF = ["Each envelope is for a different moment.", "Open only the one that fits today.",
            "Keep the rest for later."]


def hediye_sayfasi(c, W, H, sym, oran, gorunen):
    """Kutu/deste etiketi (buyuk) + 4 hediye karti."""
    O.sayfa_zemin(c, W, H, Z.BEYAZ)
    bw, bh = 6.0 * inch, 4.0 * inch
    bx, by = (W - bw) / 2, H - 0.85 * inch - bh
    c.setFillColor(O.LACIVERT)
    c.roundRect(bx + 0.08 * inch, by + 0.08 * inch, bw - 0.16 * inch, bh - 0.16 * inch, 10, stroke=0, fill=1)
    Z.altin_cerceve(c, sym, bx + 0.2 * inch, by + 0.2 * inch, bw - 0.4 * inch, bh - 0.4 * inch, 7, 0.8)
    O.sembol_ciz(c, sym, oran, W / 2, by + bh * 0.63, yukseklik=1.6 * inch, genislik=2.2 * inch)
    c.setFillColor(HexColor("#F3E7C8"))
    c.setFont("Corm-SB", 30)
    c.drawCentredString(W / 2, by + bh * 0.27, "Open When Letters")
    Z.altin_yazi(c, sym, gorunen.upper(), "Mont-SB", 8.5, W / 2, by + bh * 0.17, aralik=2.4)
    O.kesim_izgarasi(c, bx, by, 1, 1, bw, bh)
    # 2 hediye karti + 2 "open me first" karti
    kw, kh = 3.0 * inch, 2.0 * inch
    gx = (W - 2 * kw) / 2
    gy = by - 0.45 * inch - 2 * kh
    for r in range(2):
        for k in range(2):
            x, y = gx + k * kw, gy + (1 - r) * kh
            Z.altin_cerceve(c, sym, x + 0.08 * inch, y + 0.08 * inch, kw - 0.16 * inch, kh - 0.16 * inch, 6, 0.8,
                            dolgu=O.KREM)
            if r == 0:
                O.sembol_ciz(c, sym, oran, x + kw / 2, y + kh * 0.7, yukseklik=0.62 * inch, genislik=1.0 * inch)
                c.setFillColor(O.MUREKKEP)
                c.setFont("Mont-M", 8)
                c.setStrokeColor(O.CIZGI)
                c.setLineWidth(0.5)
                for j, et in enumerate(["TO", "FROM"]):
                    yy = y + kh * 0.36 - j * 0.28 * inch
                    c.drawString(x + 0.3 * inch, yy, et)
                    c.line(x + 0.3 * inch + 34, yy - 1, x + kw - 0.3 * inch, yy - 1)
            else:
                Z.altin_yazi(c, sym, "OPEN ME FIRST", "Mont-SB", 8.5, x + kw / 2, y + kh - 0.42 * inch, aralik=2.2)
                yy = y + kh - 0.72 * inch
                for satir in ILK_ZARF:
                    yy = Z.paragraf(c, satir, "Corm-SBI", 12, x + kw / 2, yy, kw - 0.5 * inch, hiza="orta", satir=1.1)
    O.kesim_izgarasi(c, gx, gy, 2, 2, kw, kh)
    c.setFillColor(HexColor("#7A7A7A"))
    c.setFont("Mont-R", 8)
    O.makas(c, bx, by + bh + 0.22 * inch)
    c.drawString(bx + 14, by + bh + 0.23 * inch, "Box label, gift tags and open me first cards. Cut along the dashed lines")


def kapak_sayfasi(c, W, H, sym_b, sym_k, oran, gorunen, baslik="Open When Letters", alt="PRINTABLE LETTER SET"):
    """Onayli kapak duzeni; altin ogeler (cerceve, alt yazilar) sembol dokusunda."""
    O.sayfa_zemin(c, W, H, O.LACIVERT)
    m = 0.45 * inch
    Z.altin_cerceve(c, sym_k, m, m, W - 2 * m, H - 2 * m, 0, 0.8)
    Z.altin_cerceve(c, sym_k, m + 5, m + 5, W - 2 * m - 10, H - 2 * m - 10, 0, 0.4)
    O.sembol_ciz(c, sym_b, oran, W / 2, H * 0.58, yukseklik=H * 0.42, genislik=W * 0.62)
    c.setFillColor(HexColor("#F3E7C8"))
    c.setFont("Corm-SB", 40)
    c.drawCentredString(W / 2, H * 0.245, baslik)
    Z.altin_yazi(c, sym_k, alt, "Mont-SB", 10.5, W / 2, H * 0.205, aralik=2.4)
    Z.altin_yazi(c, sym_k, gorunen.upper(), "Mont-SB", 9, W / 2, H * 0.135, aralik=2.6)


def tesekkur(c, W, H, sym, oran):
    O.sayfa_zemin(c, W, H, Z.BEYAZ)
    O.sembol_ciz(c, sym, oran, W / 2, H * 0.64, yukseklik=1.5 * inch)
    c.setFillColor(O.MUREKKEP)
    c.setFont("Corm-SB", 30)
    c.drawCentredString(W / 2, H * 0.50, "Thank you for your order.")
    c.setFont("Mont-R", 11.5)
    c.setFillColor(HexColor("#3A4566"))
    c.drawCentredString(W / 2, H * 0.455, "You can leave a review from your Purchases page on Etsy.")
    Z.altin_hat(c, sym, W / 2 - 1.0 * inch, H * 0.42, W / 2 + 1.0 * inch, 0.6)
    Z.altin_yazi(c, sym, "ASTROLOVEART", "Mont-SB", 10, W / 2, H * 0.385, aralik=2.4)
    c.setFont("Mont-R", 10.5)
    c.setFillColor(O.MUREKKEP)
    c.drawCentredString(W / 2, H * 0.355, O.MAGAZA_METIN)
    tw = O.pdfmetrics.stringWidth(O.MAGAZA_METIN, "Mont-R", 10.5)
    c.linkURL(O.MAGAZA_URL, (W / 2 - tw / 2, H * 0.355 - 3, W / 2 + tw / 2, H * 0.355 + 11), relative=0)


SAYFA_ADLARI = [
    ("1", "Cover"), ("2", "What's inside and how to use"), ("3", "Your signs"),
    ("4-5", "24 labels: classic moments"), ("6", "12 labels just for your signs"), ("7-9", "36 blank labels"),
    ("10", "Fold-up envelope (6 x 4.5 in)"), ("11-13", "Letter pages (3 designs)"), ("14-31", "36 ready letters, one for each label"),
    ("32", "Writing ideas"), ("33", "Letter tracker"), ("34", "Box label, gift tags, open me first"), ("35", "Thank you"),
]


def pdf_uret(cift, boyut_ad, yol, sira=None):
    W, H = O.SAYFALAR[boyut_ad]
    sym_b, sym_k, oran, _ = O.sembol_varliklari(cift)
    gorunen, ve = O.cift_ad(cift, sira)
    a, b = sira if sira else cift.split("_")
    tampon = io.BytesIO()
    c = canvas.Canvas(tampon, pagesize=(W, H), invariant=1)
    c.setTitle(f"Open When Letters - {gorunen}")
    c.setAuthor("AstroLoveArt")
    c.setSubject("Printable Open When letter set")
    kapak_sayfasi(c, W, H, sym_b, sym_k, oran, gorunen)
    c.showPage()
    Z.icerik_sayfasi(c, W, H, sym_k, oran, "Your Open When set", SAYFA_ADLARI, NASIL, NOTLAR)
    c.showPage()
    oz = Z.cift_etiketleri(a, b)
    Z.burc_sayfasi(c, W, H, sym_b, oran, a, b, gorunen, Z.oge_cumle(a, b), "Open when ... just for you two",
                   oz[:12], ["All 12 are ready to cut out on page 6."])
    c.showPage()
    etiket_sayfasi(c, W, H, sym_k, oran, KLASIK[:12], "Classic moments 1")
    c.showPage()
    etiket_sayfasi(c, W, H, sym_k, oran, KLASIK[12:24], "Classic moments 2")
    c.showPage()
    etiket_sayfasi(c, W, H, sym_k, oran, oz, f"Just for {ve}")
    c.showPage()
    for i in range(BOS_SAYFA):
        etiket_sayfasi(c, W, H, sym_k, oran, [None] * 12, "Write your own", alan_on=f"label{i + 1}")
        c.showPage()
    O.sayfa_zemin(c, W, H, Z.BEYAZ)
    Z.zarf_sablonu(c, W, H, sym_k, oran, 6.0 * inch, 4.5 * inch, yan=0.7 * inch)   # A4'te yan pay >= 0.4 in
    c.showPage()
    for t in ("A", "B", "C"):
        mektup_sayfasi(c, W, H, sym_k, oran, t)
        c.showPage()
    hazir = [(e, M.mektup(e, a, b)) for e in KLASIK + oz]          # 36 hazir mektup, 18 sayfa
    for i in range(0, len(hazir), 2):
        hazir_mektup_sayfasi(c, W, H, sym_k, oran, hazir[i:i + 2])
        c.showPage()
    ipucu_sayfasi(c, W, H, sym_k, oran, a, b)
    c.showPage()
    takip_sayfasi(c, W, H, sym_k, oran)
    c.showPage()
    hediye_sayfasi(c, W, H, sym_k, oran, gorunen)
    c.showPage()
    tesekkur(c, W, H, sym_k, oran)
    c.showPage()
    c.save()
    return O.bayt_yaz(yol, tampon.getvalue())


def dosya_kok(cift, sira=None):
    _, ve = O.cift_ad(cift, sira)
    return "OpenWhen_Letters_" + ve.replace(" and ", "_")


def uret_teslim(burc1, burc2=None, klasor=None):
    O.surum_kontrol()
    cift, sira = O.cift_coz(burc1, burc2)
    if klasor is None:
        raise ValueError("klasor (cikti dizini) verilmeli")
    O.sembol_varliklari(cift)
    O.fontlari_hazirla()
    os.makedirs(klasor, exist_ok=True)
    kok = "ZENGIN_" + dosya_kok(cift, sira)
    pl = pdf_uret(cift, "Letter", os.path.join(klasor, kok + "_US_Letter.pdf"), sira)
    pa = pdf_uret(cift, "A4", os.path.join(klasor, kok + "_A4.pdf"), sira)
    return [pl, pa]


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cift", nargs="?", default="PISCES_SCORPIO")
    ap.add_argument("--cikti", required=True)
    g = ap.parse_args()
    for p in uret_teslim(g.cift, klasor=g.cikti):
        print(f"{os.path.basename(p)} {O.mb(p):.2f} MB")
