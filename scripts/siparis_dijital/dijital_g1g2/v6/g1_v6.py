# -*- coding: utf-8 -*-
"""G1 Open When Letters v6 (ONERI_G1G2_ICERIK_20261218_v6; KARARLAR_20261218_81 pilot: yalniz PISCES_SCORPIO).
Iki dosya x iki boy: ANA (once basilir) ve BONUS. Sayilar icerik.py'den (K2), sayfa numaralari kurulumdan.
Kullanim: python g1_v6.py PISCES_SCORPIO --cikti DIZIN [--maske]"""
import argparse
import io
import os
import sys

from reportlab.lib.colors import HexColor
from reportlab.lib.units import inch
from reportlab.pdfgen import canvas

KOK = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, KOK)
sys.path.insert(0, os.path.dirname(KOK))
import g1g2_ortak as O          # noqa: E402
import zengin_ortak as Z        # noqa: E402
import altin_kayit as AK        # noqa: E402
AK.bagla()
import zengin_g1 as ZG1         # noqa: E402
import icerik as I              # noqa: E402
import metin_g1 as T1           # noqa: E402
import metin_burc as TB         # noqa: E402
import sayfa_ortak as S         # noqa: E402
import kitapcik as K            # noqa: E402

MUR, GRI = O.MUREKKEP, Z.YAZI_GRI
ZARF_A4_W, ZARF_A4_H = 6.3, 4.6    # DI-13 / Merkez karari 4: A4 buyuk zarf onu (in); olcum: kos_v6 ZARF kapisi (tek yan >= 5 mm)
ZARF_A4_KUCUK = (4.6, 3.35)         # A4 kucuk zarf onu (yarim A4 dorde katli: 105 x 74.25 mm)
RENK_NOTU = "Colors are only a suggestion: print in full color, in black and white or on colored paper, whatever you like."
ALAN_NOTU = ("Type your names once and they fill in across the whole file in most PDF readers on a computer. Fillable fields may not work on phones, tablets or in Safari; you can always write by hand.")


# ---------------------------------------------------------------- mektup sayfalari
def _ust(c, W, ust, sym, oran, a, b, m, yarim):
    """Mektup ustu: kucuk sembol, iki lacivert isaret + 'OPEN WHEN' (lacivert, 10 pt alti), an basligi, altin cizgi."""
    sh = 0.42 * inch if yarim else 0.62 * inch
    O.sembol_ciz(c, sym, oran, W / 2, ust - 0.14 * inch - sh / 2, yukseklik=sh)
    hy = ust - 0.14 * inch - sh - 0.24 * inch
    S.bolum_yazi(c, sym, m.bas, "Mont-SB", 8.5, W / 2, hy, aralik=2)
    tw = O.pdfmetrics.stringWidth(m.bas, "Mont-SB", 8.5) + 2 * (len(m.bas) - 1)
    for k, sx in ((a, W / 2 - tw / 2 - 0.3 * inch), (b, W / 2 + tw / 2 + 0.3 * inch)):
        S.isaret_ciz(c, k, sx, hy + 3, 11.3)                    # ~4 mm
    baslik = m.etiket[0].upper() + m.etiket[1:] if m.bas == "OPEN IN" else m.etiket
    boy, sat = S.sigdir(baslik, "Corm-SBI", W - 2.4 * inch, 0.62 * inch, 20 if yarim else 24, 13, satir_k=1.1,
                        max_satir=2, hiza="orta", etiket="mektup basligi")
    y = S.ciz_satirlar(c, sat, "Corm-SBI", boy, W / 2, hy - 0.12 * inch - boy * 0.8, satir_k=1.1, hiza="orta")
    hat = y + boy * 1.1 - boy * 0.9 - 0.16 * inch
    Z.altin_hat(c, sym, W / 2 - 0.45 * inch, hat, W / 2 + 0.45 * inch, 0.6)
    return hat - 0.3 * inch


def _alt(c, W, yb, m, toplam, kx, ps=True, ps_y=None):
    S.etiketli_alan(c, "With love,", "from", W / 2 + 0.2 * inch, yb + 0.5 * inch, W / 2 - 0.2 * inch - kx, boy=13)
    S.kucuk(c, f"No. {m.no} of {toplam}  ·  {m.bolum}", kx, yb + 0.2 * inch, 8)


PS_SAYAC = []      # yarim sayfa mektup basina cizilen P.S. satiri (rapor: DI-48 olcumu)


def yarim_mektup_sayfasi(c, W, H, sym, oran, a, b, mektuplar, toplam):
    S.beyaz(c, W, H)
    kx = 1.05 * inch
    yh = (H - 0.9 * inch) / 2
    for i, m in enumerate(mektuplar):
        yb = 0.45 * inch + (1 - i) * yh
        govde_ust = _ust(c, W, yb + yh, sym, oran, a, b, m, True)
        S.etiketli_alan(c, "Dear", "to", kx, govde_ust + 0.02 * inch, 2.6 * inch, boy=12, eboy=14)   # DI-48
        govde_ust -= 0.3 * inch
        alt_sinir = yb + 0.78 * inch
        boy, sat = S.sigdir(m.govde, "Corm-SB", W - 2 * kx, govde_ust - alt_sinir - 0.33 * inch, 14.5, 11.5, satir_k=1.36,
                            etiket=f"yarim mektup {m.no}")       # en az 1 P.S. satiri payi (Dear eklenince 7 mektupta kayboldu)
        son = S.ciz_satirlar(c, sat, "Corm-SB", boy, kx, govde_ust - boy * 0.2, satir_k=1.36)
        py, n_ps = son - 0.02 * inch, 0                          # yer kaldiysa en cok 2 P.S. satiri (DI-48)
        while n_ps < 2 and py - 0.28 * inch * n_ps > alt_sinir + 0.05 * inch:
            yy = py - 0.28 * inch * n_ps
            c.setStrokeColor(S.SATIR)
            c.setLineWidth(0.5)
            if n_ps == 0:
                c.setFillColor(MUR)
                c.setFont("Corm-SBI", 13)
                c.drawString(kx, yy, "P.S.")
                c.line(kx + 26, yy - 1, W - kx, yy - 1)
            else:
                c.line(kx, yy - 1, W - kx, yy - 1)
            n_ps += 1
        PS_SAYAC.append(n_ps)
        _alt(c, W, yb, m, toplam, kx)
    c.saveState()
    c.setStrokeColor(O.GRI_KESIM)
    c.setDash(3, 3)
    c.setLineWidth(0.5)
    c.line(0.3 * inch, H / 2, W - 0.3 * inch, H / 2)
    c.restoreState()
    O.makas(c, 0.32 * inch, H / 2 + 3)


def tam_mektup_sayfasi(c, W, H, sym, oran, a, b, m, toplam):
    S.beyaz(c, W, H)
    kx = 1.1 * inch
    ust = _ust(c, W, H - 0.45 * inch, sym, oran, a, b, m, False)
    S.etiketli_alan(c, "Dear", "to", kx, ust - 0.1 * inch, 3.0 * inch, boy=13, eboy=16)
    govde_ust = ust - 0.5 * inch
    alt_sinir = 1.55 * inch
    boy, sat = S.sigdir(m.govde, "Corm-SB", W - 2 * kx, govde_ust - alt_sinir, 17, 12, satir_k=1.42,
                        etiket=f"tam mektup {m.no}")
    son = S.ciz_satirlar(c, sat, "Corm-SB", boy, kx, govde_ust - boy * 0.2, satir_k=1.42)
    py = son - 0.1 * inch
    c.setStrokeColor(S.SATIR)
    c.setLineWidth(0.5)
    n = 0
    while py - 0.36 * inch * n > alt_sinir + 0.05 * inch and n < 4:
        yy = py - 0.36 * inch * n
        if n == 0:
            c.setFillColor(MUR)
            c.setFont("Corm-SBI", 14)
            c.drawString(kx, yy, "P.S.")
            c.line(kx + 28, yy - 1, W - kx, yy - 1)
        else:
            c.line(kx, yy - 1, W - kx, yy - 1)
        n += 1
    _alt(c, W, 0.45 * inch + 0.25 * inch, m, toplam, kx)


# ---------------------------------------------------------------- etiketler
def etiket_ciz(c, x, y, sym, oran, metin=None, w=ZG1.ET_W, h=ZG1.ET_H, alan_adi=None, bas="OPEN WHEN"):
    """zengin_g1.etiket_ciz kopyasi (onayli modul degismez); tek fark baslik 8 pt. Onayli etiket bicimi; altin ogeler sembol dokusunda. metin None: bos (yazilabilir) etiket."""
    ic = 0.09 * inch
    c.saveState()
    Z.altin_cerceve(c, sym, x + ic, y + ic, w - 2 * ic, h - 2 * ic, 6, 0.9, dolgu=O.KREM)
    sh = 0.92 * inch
    sw = min(sh * oran, (1.0 if oran <= 1.2 else 1.3) * inch)
    sh = sw / oran
    sx = x + ic + 0.13 * inch
    O.sembol_ciz(c, sym, oran, sx + sw / 2, y + h / 2, yukseklik=sh, genislik=sw)
    ax = sx + sw + 0.12 * inch
    c.setStrokeColor(Z.SATIR_CIZGI)
    c.setLineWidth(0.5)
    c.line(ax, y + h * 0.24, ax, y + h * 0.76)
    tx0 = ax + 0.12 * inch
    tx1 = x + w - ic - 0.14 * inch
    tw = tx1 - tx0
    cx = (tx0 + tx1) / 2
    bas_boy = S.KUCUK_MIN                     # 7.6 -> 8 pt (DI-49, Merkez karari 3)
    if metin is not None:
        boy, satirlar = O.sigdir(metin, "Corm-SBI", tw, 0.78 * inch, bas=18, min_boy=11, max_satir=3, etiket="Z1 etiket")
        blok = bas_boy + 6 + len(satirlar) * boy * 1.12 - boy * 0.25
        ust = y + h / 2 + blok / 2
        Z.altin_yazi(c, sym, bas, "Mont-SB", bas_boy, cx, ust - bas_boy * 0.8, aralik=1.9)
        O.satirlari_ciz(c, satirlar, "Corm-SBI", boy, cx, ust - bas_boy - 6, renk=O.MUREKKEP)
    else:
        ust = y + h / 2 + 0.36 * inch
        Z.altin_yazi(c, sym, bas, "Mont-SB", bas_boy, cx, ust - bas_boy * 0.8, aralik=1.9)
        c.setStrokeColor(Z.SATIR_CIZGI)
        c.setLineWidth(0.6)
        for k in range(2):
            ly = ust - 0.34 * inch - k * 0.3 * inch
            c.line(tx0 + 2, ly, tx1 - 2, ly)
        if alan_adi:            # her cizgiye kendi tek satirlik alani: yazi cizginin ustune oturur, basliga binmez
            for k, ek in enumerate("ab"):
                ly = ust - 0.34 * inch - k * 0.3 * inch
                Z.yazilabilir_alan(c, f"{alan_adi}_{ek}", tx0, ly + 1, tw, 0.22 * inch, boy=13)
    c.restoreState()


def etiket_sayfasi(c, W, H, sym, oran, ogeler, ust_yazi, alan_on=None):
    """ogeler: Mektup listesi ya da None (bos). Onayli etiket bicimi + alt satirda no ve bolum (lacivert, kucuk)."""
    S.beyaz(c, W, H)
    x0, y0, gw, gh, yer = S.izgara(c, W, H, ZG1.SUTUN, ZG1.SATIR, ZG1.ET_W, ZG1.ET_H)
    for i, (m, (x, y)) in enumerate(zip(ogeler, yer)):
        if m is None:
            etiket_ciz(c, x, y, sym, oran, None, alan_adi=f"{alan_on}_{i + 1}")
            continue
        metin = m.etiket[0].upper() + m.etiket[1:] if m.bas == "OPEN IN" else m.etiket
        etiket_ciz(c, x, y + 0.05 * inch, sym, oran, metin, h=ZG1.ET_H - 0.05 * inch, bas=m.bas)
        S.kucuk(c, f"No. {m.no}  ·  {m.bolum}", x + ZG1.ET_W - 0.24 * inch, y + 0.165 * inch, 8, hiza="sag", renk=MUR)
    O.kesim_izgarasi(c, x0, y0, ZG1.SUTUN, ZG1.SATIR, ZG1.ET_W, ZG1.ET_H)
    S.kesim_notu(c, sym, x0, y0, gw, gh, ust_yazi)


# ---------------------------------------------------------------- on sayfalar
def kapak(c, W, H, sym_b, sym_k, oran, gorunen, baslik, alt):
    """Onayli kapak duzeni (zengin_g1.kapak_sayfasi) ile ayni; alt yazi 10.5 pt altin j kapisinda FAIL verdi (golge dE00
    3.34; 18 Ara pilot) -> krem (Merkez karari 18 Ara B-3: kapi gevsetilmez)."""
    O.sayfa_zemin(c, W, H, O.LACIVERT)
    m = 0.45 * inch
    Z.altin_cerceve(c, sym_k, m, m, W - 2 * m, H - 2 * m, 0, 0.8)
    O.sembol_ciz(c, sym_b, oran, W / 2, H * 0.58, yukseklik=H * 0.42, genislik=W * 0.62)
    c.setFillColor(HexColor("#F3E7C8"))
    c.setFont("Corm-SB", 40)
    c.drawCentredString(W / 2, H * 0.245, baslik)
    S.bolum_yazi(c, sym_k, alt, "Mont-SB", 10.5, W / 2, H * 0.205, aralik=2.4, koyu_zemin=True)
    S.bolum_yazi(c, sym_k, gorunen.upper(), "Mont-SB", 9, W / 2, H * 0.135, aralik=2.6, koyu_zemin=True)
    pw, ph = 4.6 * inch, 0.62 * inch
    px, py = (W - pw) / 2, 0.6 * inch
    Z.altin_cerceve(c, sym_k, px, py, pw, ph, 6, 0.8, dolgu=O.KREM)
    for tur, et, x in (("to", "To", px + 0.2 * inch), ("from", "From", px + pw / 2 + 0.1 * inch)):
        S.etiketli_alan(c, et, tur, x, py + 0.22 * inch, pw / 2 - 0.3 * inch, boy=12, eboy=13)


def icindekiler(c, W, H, sym, oran, satirlar, hizli, dosya_adi):
    S.beyaz(c, W, H)
    O.sembol_ciz(c, sym, oran, W / 2, H - 0.85 * inch, yukseklik=0.6 * inch)
    Z.baslik(c, W, H - 1.65 * inch, sym, "What's inside", ust_yazi=dosya_adi, boy=26)
    x, y = 0.95 * inch, H - 2.25 * inch
    for sol, sag in satirlar:
        c.setFillColor(MUR)
        c.setFont("Mont-SB", 10.5)
        c.drawString(x, y, sol)
        b, sat = S.sigdir(sag, "Mont-R", W - 2 * x - 1.05 * inch, 44, 10.5, 8, satir_k=1.32, etiket="icindekiler")
        y = S.ciz_satirlar(c, sat, "Mont-R", b, x + 1.05 * inch, y, satir_k=1.32) - 5
    if hizli:
        y -= 0.08 * inch
        S.bolum_yazi(c, sym, "PRINT ONLY WHAT YOU NEED", "Mont-SB", 10, x, y, hiza="sol", aralik=1.6)
        y -= 0.24 * inch
        for h in hizli:
            Z.madde_imi(c, x + 3, y + 3, 1.4)
            b, sat = S.sigdir(h, "Mont-R", W - 2 * x - 0.2 * inch, 44, 10.2, 8, satir_k=1.32, etiket="hizli basim")
            y = S.ciz_satirlar(c, sat, "Mont-R", b, x + 0.16 * inch, y, satir_k=1.3) - 3
    if y < 0.55 * inch:
        raise ValueError(f"icindekiler tasti (y={y:.0f})")


def baslangic(c, W, H, sym, oran, satirlar, neden, notlar, dosya_adi="Bonus file"):
    """Bonus dosyanin ilk sayfasi: icindekiler + 'neden / ihtiyac / eksik' (alici sorulari _57/_58) + notlar."""
    S.beyaz(c, W, H)
    O.sembol_ciz(c, sym, oran, W / 2, H - 0.8 * inch, yukseklik=0.55 * inch)
    Z.baslik(c, W, H - 1.55 * inch, sym, "Start here", ust_yazi=dosya_adi, boy=26)
    x, y = 0.95 * inch, H - 2.1 * inch
    for sol, sag in satirlar:
        c.setFillColor(MUR)
        c.setFont("Mont-SB", 9.8)
        c.drawString(x, y, sol)
        b, sat = S.sigdir(sag, "Mont-R", W - 2 * x - 0.95 * inch, 40, 9.8, 8, satir_k=1.3, etiket="bonus icindekiler")
        y = S.ciz_satirlar(c, sat, "Mont-R", b, x + 0.95 * inch, y, satir_k=1.3) - 3.5
    y -= 0.1 * inch
    S.bolum_yazi(c, sym, "WHY YOU'LL LOVE IT", "Mont-SB", 10, x, y, hiza="sol", aralik=1.6)
    y -= 0.25 * inch
    for n in neden:
        Z.madde_imi(c, x + 3, y + 3, 1.4)
        b, sat = S.sigdir(n, "Corm-SBI", W - 2 * x - 0.2 * inch, 40, 13, 10.5, satir_k=1.25, etiket="neden")
        y = S.ciz_satirlar(c, sat, "Corm-SBI", b, x + 0.16 * inch, y, satir_k=1.25) - 3
    y -= 0.1 * inch
    S.bolum_yazi(c, sym, "GOOD TO KNOW", "Mont-SB", 10, x, y, hiza="sol", aralik=1.6)
    y -= 0.24 * inch
    for n in notlar:
        Z.madde_imi(c, x + 3, y + 3, 1.4)
        b, sat = S.sigdir(n, "Mont-R", W - 2 * x - 0.2 * inch, 60, 9.4, 8, satir_k=1.33, etiket="bonus not")
        y = S.ciz_satirlar(c, sat, "Mont-R", b, x + 0.16 * inch, y, satir_k=1.33, renk=GRI) - 3
    if y < 0.55 * inch:
        raise ValueError(f"start here sayfasi tasti (y={y:.0f})")


def nasil(c, W, H, sym, oran, adimlar, notlar):
    S.beyaz(c, W, H)
    O.sembol_ciz(c, sym, oran, W / 2, H - 0.85 * inch, yukseklik=0.6 * inch)
    Z.baslik(c, W, H - 1.65 * inch, sym, "How to use", ust_yazi="Start here", boy=26)
    x, y = 1.0 * inch, H - 2.3 * inch
    for i, m in enumerate(adimlar, 1):
        Z.altin_yazi(c, sym, str(i), "Mont-SB", Z.RAKAM_PT, x, y, hiza="sol", aci=Z.RAKAM_ACI)
        b, sat = S.sigdir(m, "Mont-R", W - 2 * x - 0.3 * inch, 60, 11, 8.5, satir_k=1.38, etiket="nasil")
        y = S.ciz_satirlar(c, sat, "Mont-R", b, x + 0.3 * inch, y, satir_k=1.35) - 5
    y -= 0.1 * inch
    S.bolum_yazi(c, sym, "GOOD TO KNOW", "Mont-SB", 10, x, y, hiza="sol", aralik=1.6)
    y -= 0.24 * inch
    for n in notlar:
        Z.madde_imi(c, x + 3, y + 3, 1.4)
        b, sat = S.sigdir(n, "Mont-R", W - 2 * x - 0.2 * inch, 60, 10, 8, satir_k=1.36, etiket="not")
        y = S.ciz_satirlar(c, sat, "Mont-R", b, x + 0.16 * inch, y, satir_k=1.33, renk=GRI) - 3
    if y < 0.55 * inch:
        raise ValueError(f"nasil sayfasi tasti (y={y:.0f})")


KURAL_MEKTUP = ("This set holds letters for every kind of moment: the happy ones, the hard ones and the ordinary "
                "Tuesdays in between. Some were written around your two signs. Each envelope has a label. Read the label, "
                "and open a letter only when the moment fits. There is no rush. Some letters may wait a whole year, and "
                "that is part of the fun.")
KURALLAR = ["Open only one letter at a time, when the moment really fits.", "No peeking at the others. Honestly.",
            "Keep the letters you love. Read them again whenever you need to.",
            "Tick each letter off on the tracker after you open it.",
            "If a letter asks you to do something, try it. Then tell me how it went."]


def kural_mektubu(c, W, H, sym, oran, a, b, n):
    S.beyaz(c, W, H)
    O.sembol_ciz(c, sym, oran, W / 2, H - 1.0 * inch, yukseklik=0.9 * inch)
    S.isaret_ciz(c, a, W / 2 - 1.0 * inch, H - 1.0 * inch, 16)
    S.isaret_ciz(c, b, W / 2 + 1.0 * inch, H - 1.0 * inch, 16)
    Z.baslik(c, W, H - 2.0 * inch, sym, "Open me first", ust_yazi="Read this before anything else", boy=30)
    kx = 1.15 * inch
    y = H - 2.75 * inch
    S.etiketli_alan(c, "Dear", "to", kx, y, 3.2 * inch, boy=13, eboy=17)
    y -= 0.45 * inch
    boy, sat = S.sigdir(KURAL_MEKTUP.format(n=n), "Corm-SB", W - 2 * kx, 2.2 * inch, 16, 12, satir_k=1.4, etiket="kural")
    y = S.ciz_satirlar(c, sat, "Corm-SB", boy, kx, y, satir_k=1.4) - 0.2 * inch
    S.bolum_yazi(c, sym, "THE RULES", "Mont-SB", 10, W / 2, y, aralik=2)
    y -= 0.3 * inch
    for i, k in enumerate(KURALLAR, 1):
        Z.altin_yazi(c, sym, str(i), "Mont-SB", Z.RAKAM_PT, kx, y, hiza="sol", aci=Z.RAKAM_ACI)
        b_, s_ = S.sigdir(k, "Corm-SBI", W - 2 * kx - 0.35 * inch, 40, 15, 11, satir_k=1.25, etiket="kural madde")
        y = S.ciz_satirlar(c, s_, "Corm-SBI", b_, kx + 0.35 * inch, y, satir_k=1.25) - 6
    S.etiketli_alan(c, "With love,", "from", W / 2, max(y - 0.4 * inch, 0.9 * inch), W / 2 - kx, boy=13, eboy=16)
    if y < 1.3 * inch:
        raise ValueError("kural mektubu tasti")


def burclar(c, W, H, sym_b, oran, a, b, gorunen, pr):
    """'Your signs': buyuk sembol, cift girisi, iki burcun kisa tanimi."""
    S.beyaz(c, W, H)
    O.sembol_ciz(c, sym_b, oran, W / 2, H - 1.85 * inch, yukseklik=2.2 * inch, genislik=W * 0.42)
    S.bolum_yazi(c, sym_b, "YOUR SIGNS", "Mont-SB", 10, W / 2, H - 3.3 * inch, aralik=2.6)
    c.setFillColor(MUR)
    c.setFont("Corm-SB", 32)
    c.drawCentredString(W / 2, H - 3.8 * inch, gorunen)
    boy, sat = S.sigdir(pr["giris"], "Corm-SBI", W - 2.0 * inch, 1.6 * inch, 15.5, 11, satir_k=1.3, hiza="orta",
                        etiket="cift girisi")
    y = S.ciz_satirlar(c, sat, "Corm-SBI", boy, W / 2, H - 4.25 * inch, satir_k=1.3, hiza="orta") - 0.2 * inch
    col = (W - 1.8 * inch) / 2
    en_alt = y
    for i, k in enumerate((a, b)):
        cx = 0.9 * inch + col / 2 + i * col
        t, s_ = TB.TEMEL[k], TB.burc(k)
        S.isaret_ciz(c, k, cx, y - 0.05 * inch, 18)
        S.bolum_yazi(c, sym_b, I.AD[k].upper(), "Mont-SB", 12, cx, y - 0.42 * inch, aralik=2.6)
        S.kucuk(c, f"{t[0]} sign  ·  {t[1]}  ·  {Z.BURC[k]['tarih']}", cx, y - 0.62 * inch, 8.6, hiza="orta")
        bb, ss = S.sigdir(", ".join(s_["ozellik"][:-1]).capitalize() + " and " + s_["ozellik"][-1] + ".", "Corm-SBI",
                          col - 0.3 * inch, 0.5 * inch, 16, 12, hiza="orta", etiket="ozellik")
        yy = S.ciz_satirlar(c, ss, "Corm-SBI", bb, cx, y - 0.92 * inch, hiza="orta")
        bb, ss = S.sigdir(s_["tarz"], "Mont-R", col - 0.35 * inch, 1.3 * inch, 9.4, 8, hiza="orta", etiket="tarz")
        yy = S.ciz_satirlar(c, ss, "Mont-R", bb, cx, yy - 2, satir_k=1.35, hiza="orta", renk=GRI)
        en_alt = min(en_alt, yy)
    S.kucuk(c, "Born on the first or last day of a sign? Sign dates can shift by a day from year to year.", W / 2,
            en_alt - 0.22 * inch, 8.6, hiza="orta")                                       # DI-61
    if en_alt - 0.22 * inch < 0.5 * inch:
        raise ValueError("burc sayfasi tasti")


def bir_bakista(c, W, H, sym, oran, a, b, bolumler, sayilar_):
    """'You two at a glance': element / nitelik / mesafe + guclu yanlar + nazik not + 12 bolum listesi."""
    S.beyaz(c, W, H)
    Z.baslik(c, W, H - 1.0 * inch, sym, "You two at a glance", ust_yazi="How your signs meet", boy=26)
    x, y = 1.0 * inch, H - 1.6 * inch
    el, ni, (d, me), pr = TB.element(a, b), TB.nitelik(a, b), TB.mesafe(a, b), TB.cift(f"{a}_{b}" if a < b else f"{b}_{a}")
    satir = [("ELEMENTS", el["paragraf"]), ("QUALITIES", I.doldur(ni["paragraf"], a, b)),
             ("ON THE WHEEL", I.sayim(a, b)[0] + " That angle is " + TB.ACI_AD[d] + ".")]
    for bas, m in satir:
        S.bolum_yazi(c, sym, bas, "Mont-SB", 10, x, y, hiza="sol", aralik=1.8)
        bb, ss = S.sigdir(m, "Corm-SB", W - 2 * x, 1.0 * inch, 14, 11, satir_k=1.3, etiket="bakista")
        y = S.ciz_satirlar(c, ss, "Corm-SB", bb, x, y - 0.28 * inch, satir_k=1.3) - 0.12 * inch
    S.bolum_yazi(c, sym, "YOUR STRENGTHS", "Mont-SB", 10, x, y, hiza="sol", aralik=1.8)
    y -= 0.26 * inch
    for g in pr["guclu"] + el["guclu"]:
        Z.madde_imi(c, x + 3, y + 3.5, 1.6)
        bb, ss = S.sigdir(g, "Corm-SBI", W - 2 * x - 0.2 * inch, 0.6 * inch, 13.5, 11, satir_k=1.2, etiket="guclu")
        y = S.ciz_satirlar(c, ss, "Corm-SBI", bb, x + 0.18 * inch, y, satir_k=1.2) - 3
    y -= 0.08 * inch
    S.bolum_yazi(c, sym, "A GENTLE NOTE", "Mont-SB", 10, x, y, hiza="sol", aralik=1.8)
    bb, ss = S.sigdir(pr["nazik"], "Corm-SBI", W - 2 * x, 0.7 * inch, 13.5, 11, satir_k=1.25, etiket="nazik")
    y = S.ciz_satirlar(c, ss, "Corm-SBI", bb, x, y - 0.26 * inch, satir_k=1.25) - 0.16 * inch
    S.bolum_yazi(c, sym, f"YOUR {sayilar_['g1_bolum']} CHAPTERS", "Mont-SB", 10, x, y, hiza="sol", aralik=1.8)
    y -= 0.24 * inch
    n = len(bolumler) // 2
    for i, bl in enumerate(bolumler):
        kx = x + (0 if i < n else (W - 2 * x) / 2)
        ky = y - (i % n) * 15
        S.kucuk(c, f"{i + 1}.  {bl}  ·  12 letters", kx, ky, 9, renk=MUR)
    y -= n * 15
    if y < 0.5 * inch:
        raise ValueError(f"bir bakista tasti (y={y:.0f})")


def tesekkur(c, W, H, sym_k, oran, gorunen, diger):
    """Onayli tesekkur sayfasi + esles urun notu (DI-64, Merkez karari: tum bulgular uygulanir)."""
    ZG1.tesekkur(c, W, H, sym_k, oran)
    S.kucuk(c, f"Also made for {gorunen}: {diger}. Both include the same Our Zodiac Story booklet.", W / 2, H * 0.3,
            9.5, hiza="orta", renk=MUR)


# ---------------------------------------------------------------- kurulum
def ana_pdf(cift, boyut, yol, sira=None, maske=False):
    W, H = O.SAYFALAR[boyut]
    sym_b, sym_k, oran, _ = O.sembol_varliklari(cift)
    gorunen, ve = O.cift_ad(cift, sira)
    a, b = sira if sira else cift.split("_")
    mek = I.g1_mektuplar(cift)
    say = I.sayilar(cift)
    bol = I.bolum_adlari(cift)
    n = len(mek)
    tampon = io.BytesIO()
    c = canvas.Canvas(tampon, pagesize=(W, H), invariant=1)
    c.setTitle(f"Open When Letters - {gorunen}")
    c.setAuthor("AstroLoveArt")
    c.setSubject("Printable Open When letter set, main file")
    # sayfa plani (numaralar icerik sayfasina yazilir)
    et_sayfa = 2 + 1 + 1 + 1 + 1 + 1     # kapak, icindekiler, nasil, kural, burclar, bakista -> etiketler 7'den
    et_n = (n + 11) // 12 + 4
    yarim = [m for m in mek if not m.tam]
    mek_sayfa = (len(yarim) + 1) // 2 + sum(m.tam for m in mek)
    p_et = (7, 6 + et_n)
    p_mek = (p_et[1] + 1, p_et[1] + mek_sayfa)
    p_zarf = (p_mek[1] + 1, p_mek[1] + 3)
    p_tak = (p_zarf[1] + 1, p_zarf[1] + (n + 35) // 36)
    p_son = p_tak[1] + 1
    # mektup -> sayfa eslemesi (hizli basim plani icin)
    sayfa_of, sira_ = {}, []
    s_ = p_mek[0]
    bek = []
    for m in mek:
        if m.tam:
            if bek:
                sira_.append(("yarim", bek))
                bek = []
            sira_.append(("tam", [m]))
        else:
            bek.append(m)
            if len(bek) == 2:
                sira_.append(("yarim", bek))
                bek = []
    if bek:
        sira_.append(("yarim", bek))
    for tur, ms in sira_:
        for m in ms:
            sayfa_of[m.no] = s_
        s_ += 1
    if s_ - 1 != p_mek[1]:
        raise AssertionError(f"mektup sayfa plani tutarsiz: {s_ - 1} != {p_mek[1]}")
    satirlar = [
        ("p. 1-3", "Cover, this page and how to use"), ("p. 4", "Open me first: the rules letter"),
        ("p. 5-6", f"Your signs and you two at a glance"),
        (f"p. {p_et[0]}-{p_et[1]}", f"{say['g1_etiket']} envelope labels: {n} matched to the letters, {say['g1_etiket_bos']} blank"),
        (f"p. {p_mek[0]}-{p_mek[1]}", f"{n} ready letters in {say['g1_bolum']} chapters"),
        (f"p. {p_zarf[0]}-{p_zarf[1]}", "Fold-up envelopes in 3 sizes"),
        (f"p. {p_tak[0]}-{p_tak[1]}", f"Letter tracker, {n} rows"), (f"p. {p_son}", "Thank you"),
        ("Bonus file", f"Our Zodiac Story booklet, {say['g1_hafta']} weekly notes, zodiac year, timeline, "
                       f"{say['g1_soru']} writing prompts, {say['g1_bos_mektup']} blank letters, {say['g1_kagit']} letter papers, "
                       f"a gift idea for every envelope, {say['g1_ozel_gun']} occasion sets, gift box, seals, box and jar labels, "
                       f"gift tags, confetti, mini cards and a {say['g1_hazine']}-clue treasure hunt"),
    ]
    oz = I.ozel_gun(cift, mek)
    yildonum = oz[0][1]
    s12 = sorted({4} | {sayfa_of[x] for x in yildonum})           # 4: Open me first (DI-07)
    et12 = sorted({p_et[0] + (x - 1) // 12 for x in yildonum})
    hizli = [f"Quick 12-letter anniversary set: print pages {_aralik(s12)} (page 4 is the Open me first letter; some pages "
             f"hold two letters), label pages {_ve(et12)}, and one envelope per letter (page {p_zarf[0]} for full-page "
             f"letters, page {p_zarf[0] + 1} for half-page letters; print it as many times as you need). All six occasion "
             "sets are in the bonus file.",
             f"The {I.AD[a]} chapter (letters {_no_aralik(mek, bol[2])}) and the {I.AD[b]} chapter (letters "
             f"{_no_aralik(mek, bol[3])}) are written in 'we' language, so they work whichever of you gives the gift.",
             "Print the label pages on card stock or sticker paper, and the letters on normal paper."]
    kapak(c, W, H, sym_b, sym_k, oran, gorunen, "Open When Letters", "PRINTABLE LETTER SET")
    c.showPage()
    icindekiler(c, W, H, sym_k, oran, satirlar, hizli, "Main file")
    c.showPage()
    nasil(c, W, H, sym_k, oran, NASIL, [ALAN_NOTU, RENK_NOTU] + NOTLAR)
    c.showPage()
    kural_mektubu(c, W, H, sym_k, oran, a, b, n)
    c.showPage()
    burclar(c, W, H, sym_b, oran, a, b, gorunen, TB.cift(cift))
    c.showPage()
    bir_bakista(c, W, H, sym_k, oran, a, b, bol, say)
    c.showPage()
    for i in range(0, n, 12):
        grup = mek[i:i + 12]
        etiket_sayfasi(c, W, H, sym_k, oran, grup, grup[0].bolum)
        c.showPage()
    for i in range(4):
        etiket_sayfasi(c, W, H, sym_k, oran, [None] * 12, "Write your own", alan_on=f"label{i + 1}")
        c.showPage()
    for tur, ms in sira_:
        if tur == "tam":
            tam_mektup_sayfasi(c, W, H, sym_k, oran, a, b, ms[0], n)
        else:
            yarim_mektup_sayfasi(c, W, H, sym_k, oran, a, b, ms, n)
        c.showPage()
    a4 = boyut == "A4"
    # DI-13 / Merkez karari 4: A4'te katli icerik ile zarf onu arasi TEK YANDA >= 5 mm (inceleme 1. tur: toplam degil tek yan)
    (bw, bh), (kw_, kh_) = ((ZARF_A4_W, ZARF_A4_H), ZARF_A4_KUCUK) if a4 else ((6.0, 4.5), (4.5, 3.25))
    for (ic_w, ic_h, yan, ad) in ((bw, bh, 0.7, f"Large envelope, {_olcu(bw, bh, a4)}: fits a{'n A4' if a4 else ''} page folded in four"),
                                  (kw_, kh_, 0.75, f"Small envelope, {_olcu(kw_, kh_, a4)}: fits a half-page letter folded in four"),
                                  (3.25, 2.25, 0.7, f"Mini envelope, {_olcu(3.25, 2.25, a4)}: for notes, mini cards and confetti")):
        S.beyaz(c, W, H)
        icr = {"Large": ("sayfa dorde katli", W / 2, H / 2), "Small": ("yarim sayfa dorde katli", W / 2, H / 4)}.get(ad.split()[0])
        cx0, cy0, w_, h_ = S.zarf_sablonu(c, W, H, sym_k, oran, ic_w * inch, ic_h * inch, yan=yan * inch, icerik=icr,
                                          baslik_metin=ad + ". Cut on the dashed line, fold on the dotted lines.",
                                          on_yazi=ic_w >= 4.5)
        if ic_w >= 4.5:
            S.etiketli_alan(c, "To", "to", cx0 + w_ * 0.2, cy0 + h_ * 0.22 + 2, w_ * 0.6, boy=11, eboy=11)
        c.showPage()
    tak = [(m.no, ("in " + m.etiket) if m.bas == "OPEN IN" else m.etiket, m.bolum) for m in mek]
    for i in range(0, n, 36):
        S.takip(c, W, H, sym_k, "Letter tracker", "Keep track", tak[i:i + 36],
                ["No.", "Open when ...", "Chapter", "Opened on", ""], f"Letters {tak[i][0]} to {tak[min(i + 35, n - 1)][0]}")
        c.showPage()
    tesekkur(c, W, H, sym_k, oran, gorunen, "Love Coupons")
    c.showPage()
    c.save()
    return tampon.getvalue(), dict(sayfa_of=sayfa_of, p_mek=p_mek, p_et=p_et, p_tak=p_tak, p_zarf=p_zarf, oz=oz)


def _aralik(s):
    out, bas, son = [], None, None
    for x in s:
        if bas is None:
            bas = son = x
        elif x == son + 1:
            son = x
        else:
            out.append(f"{bas}" if bas == son else f"{bas}-{son}")
            bas = son = x
    if bas is not None:
        out.append(f"{bas}" if bas == son else f"{bas}-{son}")
    return ", ".join(out)


def _ve(s):
    s = [str(x) for x in s]
    return s[0] if len(s) == 1 else ", ".join(s[:-1]) + " and " + s[-1]


def _olcu(w, h, a4, d=None):
    """DI-13: A4 dosyasinda cm (inc parantezde), Letter'da inc."""
    f = lambda v: ("%g" % v)
    cm = lambda v: ("%.1f" % (v * 2.54)).rstrip("0").rstrip(".")
    inc = " x ".join(f(v) for v in ((w, h) if d is None else (w, h, d))) + " in"
    if not a4:
        return inc
    return " x ".join(cm(v) for v in ((w, h) if d is None else (w, h, d))) + " cm"


def _no_aralik(mek, bolum):
    ns = [m.no for m in mek if m.bolum == bolum]
    return f"{min(ns)}-{max(ns)}"


NASIL = [
    "Print the pages you need at 100% (\"Actual size\"). Use the file that matches your paper: US Letter or A4.",
    "Cut out the labels. Each label has the same number as its letter, so matching them is easy.",
    "Cut and fold the envelopes, or use any envelope you like. Put each letter in its envelope and stick its label on the front.",
    "Sign each letter. Add a P.S. in your own words if you like. Blank labels and the letter papers in the bonus file are for your own letters.",
    "Start with the Open me first letter. Tie the envelopes with a ribbon, or keep them in a shoebox, a jar or any box you like.",
]
NOTLAR = [
    "Card stock (about 65 to 110 lb, 176 to 300 gsm) works best for labels and envelopes. Letters print well on normal paper.",
    "You can print the label pages on full-sheet sticker paper and peel them off.",
    "No printer? A copy shop can print the PDF from a USB stick or an email.",
    "For personal use only. This is a printable digital file; nothing will be shipped. Colors can look a little different on screen and on paper.",
]


def uret(cift, klasor, sira=None, maske=False, boylar=("Letter", "A4")):
    import bonus_g1
    O.surum_kontrol()
    cift, sira = O.cift_coz(*(cift if isinstance(cift, tuple) else (cift,)))
    O.sembol_varliklari(cift)
    O.fontlari_hazirla()
    os.makedirs(klasor, exist_ok=True)
    _, ve = O.cift_ad(cift, sira)
    kok = "OpenWhen_Letters_" + ve.replace(" and ", "_")
    on = "MASKE_" if maske else ""
    out = {}
    for boyut, ek in [x for x in (("Letter", "US_Letter"), ("A4", "A4")) if x[0] in boylar]:
        AK.sifirla(maske)
        S.ALAN_KAYIT.clear()
        veri, bilgi = ana_pdf(cift, boyut, None, sira, maske)
        import alan_bagla
        veri = alan_bagla.bagla(veri)
        y = O.bayt_yaz(os.path.join(klasor, f"{on}{kok}_MAIN_{ek}.pdf"), veri)
        out[("ana", boyut)] = dict(yol=y, kayit=list(AK.KAYIT), alan=list(S.ALAN_KAYIT), bilgi=bilgi)
        AK.sifirla(maske)
        S.ALAN_KAYIT.clear()
        veri = bonus_g1.bonus_pdf(cift, boyut, sira, bilgi)
        veri = alan_bagla.bagla(veri)
        y = O.bayt_yaz(os.path.join(klasor, f"{on}{kok}_BONUS_{ek}.pdf"), veri)
        out[("bonus", boyut)] = dict(yol=y, kayit=list(AK.KAYIT), alan=list(S.ALAN_KAYIT))
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cift", nargs="?", default="PISCES_SCORPIO")
    ap.add_argument("--cikti", required=True)
    ap.add_argument("--maske", action="store_true")
    g = ap.parse_args()
    for k, v in uret(g.cift, g.cikti, maske=g.maske).items():
        print(k, os.path.basename(v["yol"]), f"{O.mb(v['yol']):.2f} MB", len(v["kayit"]), "altin oge")
