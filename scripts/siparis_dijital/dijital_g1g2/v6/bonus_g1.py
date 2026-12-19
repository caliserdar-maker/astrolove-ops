# -*- coding: utf-8 -*-
"""G1 BONUS dosyasi (ONERI v6 G1-5..G1-16). Plan 76 sayfa; G1-15 takimyildiz kartlari CIKARILDI (yildiz konumu icin
lisansi dogrulanmis kaynak bu oturumda yok; plan 'dogrulanamazsa cikarilir' diyor) -> 75 sayfa."""
import io
import math

from reportlab.lib.colors import HexColor
from reportlab.lib.units import inch
from reportlab.pdfgen import canvas

import g1g2_ortak as O
import zengin_ortak as Z
import zengin_g1 as ZG1
import icerik as I
import metin_g1 as T1
import metin_burc as TB
import sayfa_ortak as S
import kitapcik as K

MUR, GRI = O.MUREKKEP, Z.YAZI_GRI


# ---------------------------------------------------------------- 52 hafta
def hafta_sayfasi(c, W, H, sym, oran, notlar, bas_no, a, b, burc_notlari):
    S.beyaz(c, W, H)
    kw, kh = (W - 0.9 * inch) / 2, (H - 1.4 * inch) / 2
    x0, y0, gw, gh, yer = S.izgara(c, W, H, 2, 2, kw, kh)
    for i, (n, (x, y)) in enumerate(zip(notlar, yer)):
        no = bas_no + i
        S.kart_cerceve(c, sym, x, y, kw, kh, ic=0.12 * inch)
        O.sembol_ciz(c, sym, oran, x + kw / 2, y + kh - 0.62 * inch, yukseklik=0.55 * inch)
        S.bolum_yazi(c, sym, f"WEEK {no}", "Mont-SB", 12, x + kw / 2, y + kh - 1.22 * inch, aralik=2.2)
        isaretli = n in burc_notlari
        if isaretli:
            k = burc_notlari[n]
            S.isaret_ciz(c, k, x + kw / 2, y + kh - 1.55 * inch, 14)
        bb, ss = S.sigdir(n, "Corm-SB", kw - 0.75 * inch, kh - 2.4 * inch, 17, 12, satir_k=1.32, hiza="orta",
                          etiket=f"hafta {no}")
        blok = len(ss) * bb * 1.32
        orta = y + (kh - 1.75 * inch) / 2 + 0.35 * inch
        S.ciz_satirlar(c, ss, "Corm-SB", bb, x + kw / 2, orta + blok / 2 - bb * 0.8, satir_k=1.32, hiza="orta")
        S.kucuk(c, "52 Weeks of Us", x + kw / 2, y + 0.3 * inch, 7.5, hiza="orta")
    O.kesim_izgarasi(c, x0, y0, 2, 2, kw, kh)
    S.kesim_notu(c, sym, x0, y0, gw, gh, "52 Weeks of Us")


def yil_gorunumu(c, W, H, sym, oran):
    S.beyaz(c, W, H)
    O.sembol_ciz(c, sym, oran, W / 2, H - 0.95 * inch, yukseklik=0.75 * inch)
    Z.baslik(c, W, H - 1.95 * inch, sym, "52 Weeks of Us", ust_yazi="Your year at a glance", boy=30)
    metin = ("One note for every week of the year, starting the week you give this gift. Open one each week, do the "
             "little thing it asks, then color in its circle here.")
    bb, ss = S.sigdir(metin, "Corm-SBI", W - 2.2 * inch, 0.9 * inch, 15, 11, satir_k=1.3, hiza="orta", etiket="yil")
    y = S.ciz_satirlar(c, ss, "Corm-SBI", bb, W / 2, H - 2.6 * inch, satir_k=1.3, hiza="orta") - 0.3 * inch
    sut, sat = 7, 8
    r = 0.3 * inch
    aw = (W - 2 * inch) / sut
    for i in range(52):
        k, s_ = i % sut, i // sut
        cx, cy = inch + aw * k + aw / 2, y - s_ * 0.86 * inch - r
        c.setStrokeColor(O.LACIVERT)
        c.setLineWidth(0.8)
        c.circle(cx, cy, r, stroke=1, fill=0)
        S.kucuk(c, str(i + 1), cx, cy - 3, 9, hiza="orta", renk=MUR, font="Mont-SB")


# ---------------------------------------------------------------- takvim ve zaman cizelgesi
def burc_yili(c, W, H, sym, oran, aylar, a, b, ay_no_mektup):
    S.beyaz(c, W, H)
    Z.baslik(c, W, H - 0.95 * inch, sym, "Our Zodiac Year", ust_yazi="A forever calendar", boy=26)
    x, y = 0.8 * inch, H - 1.45 * inch
    kw, kh = (W - 2 * x - 0.25 * inch) / 2, (y - 0.75 * inch) / 3 - 0.12 * inch
    for i, ay in enumerate(aylar):
        r, k = divmod(i, 2)
        kx, ky = x + k * (kw + 0.25 * inch), y - (r + 1) * (kh + 0.12 * inch)
        ay_no = T1.AYLAR.index(ay) + 1
        cumle, (p, s_) = I.sezon_cumle(ay_no)
        bizim = [z for z in (a, b) if ay_no in (TB.SEZON_BAS[z][0], TB.SEZON_BAS[TB.SIRA[(TB.SIRA.index(z) + 1) % 12]][0])]
        if bizim:
            Z.altin_cerceve(c, sym, kx, ky, kw, kh, 8, 0.9, dolgu=O.KREM)
        else:
            c.setStrokeColor(S.SATIR)
            c.setLineWidth(0.6)
            c.roundRect(kx, ky, kw, kh, 8, stroke=1, fill=0)
        c.setFillColor(MUR)
        c.setFont("Corm-SB", 22)
        c.drawString(kx + 0.2 * inch, ky + kh - 0.42 * inch, ay)
        bb, ss = S.sigdir(cumle, "Mont-R", kw - 0.4 * inch, 0.4 * inch, 8.8, 8, satir_k=1.3, etiket="ay sezon")
        yy = S.ciz_satirlar(c, ss, "Mont-R", bb, kx + 0.2 * inch, ky + kh - 0.66 * inch, satir_k=1.3, renk=GRI)
        S.kucuk(c, f"Open in {ay}: letter No. {ay_no_mektup[ay]}", kx + 0.2 * inch, yy, 8.5, renk=MUR)
        yy -= 0.22 * inch
        for z in bizim:
            S.isaret_ciz(c, z, kx + 0.3 * inch, yy + 0.04 * inch, 11)
            S.kucuk(c, f"{I.AD[z]} season, one of your two signs", kx + 0.48 * inch, yy, 8.5, renk=MUR, font="Mont-SB")
            yy -= 0.22 * inch
        if yy < ky + 0.72 * inch:
            raise ValueError(f"takvim kutusu tasti: {ay}")
        for j, et in enumerate(("Birthdays", "Our dates")):
            ly = ky + 0.62 * inch - j * 0.34 * inch
            S.kucuk(c, et, kx + 0.2 * inch, ly + 2, 7.5)
            c.setStrokeColor(S.SATIR)
            c.setLineWidth(0.5)
            c.line(kx + 0.85 * inch, ly, kx + kw - 0.2 * inch, ly)
    S.kucuk(c, "Season dates can shift by a day from year to year.", W / 2, 0.5 * inch, 7.5, hiza="orta")


def zaman_cizelgesi(c, W, H, sym, oran, duraklar, bas):
    S.beyaz(c, W, H)
    Z.baslik(c, W, H - 0.95 * inch, sym, "Our Timeline", ust_yazi="The story so far", boy=28)
    x = 1.35 * inch
    y0, y1 = H - 1.6 * inch, 0.8 * inch
    c.setStrokeColor(O.LACIVERT)
    c.setLineWidth(1.0)
    c.line(x, y0, x, y1)
    ara = (y0 - y1) / len(duraklar)
    for i, d in enumerate(duraklar):
        y = y0 - i * ara - 0.2 * inch
        c.setFillColor(O.LACIVERT)
        c.circle(x, y, 8, stroke=0, fill=1)
        S.kucuk(c, str(bas + i), x, y - 2.9, 8.5, hiza="orta", renk=Z.KOYU_ZEMIN_YAZI, font="Mont-SB")
        c.setFillColor(MUR)
        c.setFont("Corm-SB", 19)
        c.drawString(x + 0.35 * inch, y - 6, d)
        c.setStrokeColor(S.SATIR)
        c.setLineWidth(0.5)
        S.kucuk(c, "Date", x + 0.35 * inch, y - 0.38 * inch, 8)
        c.line(x + 0.75 * inch, y - 0.4 * inch, x + 2.6 * inch, y - 0.4 * inch)
        S.kucuk(c, "Where we are now" if d == "Today" else "What we remember", x + 2.8 * inch, y - 0.38 * inch, 8)
        c.line(x + 4.0 * inch, y - 0.4 * inch, W - 0.9 * inch, y - 0.4 * inch)
        c.line(x + 0.35 * inch, y - 0.76 * inch, W - 0.9 * inch, y - 0.76 * inch)


# ---------------------------------------------------------------- yazma destegi
def soru_sayfasi(c, W, H, sym, oran, mektuplar, ilk):
    S.beyaz(c, W, H)
    Z.baslik(c, W, H - 0.85 * inch, sym, "Writing prompts", ust_yazi="Three starter questions for every letter", boy=24)
    x0 = 0.65 * inch
    col = (W - 2 * x0 - 0.3 * inch) / 2
    ust = H - 1.35 * inch
    alt = 0.6 * inch
    yuk = (ust - alt) / 12
    for i, m in enumerate(mektuplar):
        k, r = divmod(i, 12)
        x = x0 + k * (col + 0.3 * inch)
        y = ust - r * yuk
        bas = f"No. {m.no} · " + ("in " + m.etiket if m.bas == "OPEN IN" else m.etiket)   # 8 pt tabani: 'Open when' oneki
        #                                                     kisaltildi (Merkez karari 3: sigmazsa metin kisalir)
        b_ = S.sigan_boy(bas, "Mont-SB", 8.2, col, "soru basligi")        # 8 pt tabani (DI-49): sigmazsa metin kisalir
        S.kucuk(c, bas, x, y - 8, b_, renk=MUR, font="Mont-SB")
        yy = y - 8 - 10.5
        for q in m.soru:
            bb = S.sigan_boy(q, "Mont-R", 8.6, col - 10, "soru")
            Z.madde_imi(c, x + 2.5, yy + 2.6, 1.1)
            S.kucuk(c, q, x + 9, yy, bb, renk=MUR)
            yy -= 10.4
        if yy < y - yuk + 1:
            raise ValueError("soru blogu tasti")


def bos_mektup_sayfasi(c, W, H, sym, oran, a, b, nolar):
    S.beyaz(c, W, H)
    kx = 1.0 * inch
    yh = (H - 0.9 * inch) / 2
    for i, no in enumerate(nolar):
        yb = 0.45 * inch + (1 - i) * yh
        ust = yb + yh
        O.sembol_ciz(c, sym, oran, W / 2, ust - 0.42 * inch, yukseklik=0.45 * inch)
        S.bolum_yazi(c, sym, "OPEN WHEN", "Mont-SB", 8.5, kx, ust - 1.0 * inch, hiza="sol", aralik=2)
        tw = O.pdfmetrics.stringWidth("OPEN WHEN", "Mont-SB", 8.5) + 2 * 8 + 8
        c.setStrokeColor(S.SATIR)
        c.setLineWidth(0.5)
        c.line(kx + tw, ust - 1.02 * inch, W - kx, ust - 1.02 * inch)
        S.bos_alan(c, f"blank_letter_{no}_moment", kx + tw, ust - 1.0 * inch, W - 2 * kx - tw, 0.24 * inch, boy=12)
        S.kucuk(c, "Pick a prompt from the writing prompts pages, or start with: I wanted you to have this because ...",
                kx, ust - 1.28 * inch, 7.6)
        yy = ust - 1.62 * inch
        while yy > yb + 0.85 * inch:
            c.line(kx, yy, W - kx, yy)
            yy -= 0.33 * inch
        S.etiketli_alan(c, "With love,", "from", W / 2 + 0.2 * inch, yb + 0.48 * inch, W / 2 - 0.2 * inch - kx, boy=13)
        S.kucuk(c, f"Your own letter {no} of 24", kx, yb + 0.2 * inch, 7)
    c.saveState()
    c.setStrokeColor(O.GRI_KESIM)
    c.setDash(3, 3)
    c.setLineWidth(0.5)
    c.line(0.3 * inch, H / 2, W - 0.3 * inch, H / 2)
    c.restoreState()
    O.makas(c, 0.32 * inch, H / 2 + 3)


KAGITLAR = ["{A} paper", "{B} paper", "Our symbol", "Our two signs", "Our wheel", "Night letter", "{EL}", "Lined",
            "Plain", "{A} season", "{B} season", "Starry frame"]      # DI-60: element kagidi ciftin elementi(leri)
GECE_ZEMIN = HexColor("#EEF1F8")


def _motif(c, tur, cx, cy, s):
    """Element motifleri (lacivert, basit vektor)."""
    c.saveState()
    c.setStrokeColor(O.LACIVERT)
    c.setFillColor(O.LACIVERT)
    c.setLineWidth(1.0)
    if tur == "Fire":
        # alev: genis taban, dalgali iki yan, sivri tepe + ic kucuk alev
        for k_, sc in ((0, 1.0), (1, 0.5)):
            p = c.beginPath()
            yb = cy - s * 0.8
            p.moveTo(cx, yb)
            p.curveTo(cx + s * 0.75 * sc, yb, cx + s * 0.8 * sc, yb + s * 0.8 * sc, cx + s * 0.3 * sc, yb + s * 1.2 * sc)
            p.curveTo(cx + s * 0.35 * sc, yb + s * 1.55 * sc, cx + s * 0.1 * sc, yb + s * 1.7 * sc, cx, yb + s * 1.85 * sc)
            p.curveTo(cx - s * 0.05 * sc, yb + s * 1.5 * sc, cx - s * 0.5 * sc, yb + s * 1.3 * sc, cx - s * 0.6 * sc, yb + s * 0.7 * sc)
            p.curveTo(cx - s * 0.7 * sc, yb + s * 0.2 * sc, cx - s * 0.4 * sc, yb, cx, yb)
            c.drawPath(p, stroke=1, fill=0)
    elif tur == "Earth":
        p = c.beginPath()
        p.moveTo(cx - s, cy - s * 0.6)
        p.lineTo(cx - s * 0.2, cy + s * 0.7)
        p.lineTo(cx + s * 0.25, cy)
        p.lineTo(cx + s * 0.5, cy + s * 0.35)
        p.lineTo(cx + s, cy - s * 0.6)
        p.close()
        c.drawPath(p, stroke=1, fill=0)
    elif tur == "Air":
        for j in range(3):
            yy = cy + s * 0.5 - j * s * 0.5
            p = c.beginPath()
            p.moveTo(cx - s, yy)
            p.curveTo(cx - s * 0.3, yy + s * 0.25, cx + s * 0.3, yy - s * 0.25, cx + s * 0.8, yy)
            c.drawPath(p, stroke=1, fill=0)
    elif tur == "Water":
        for j in range(3):
            yy = cy + s * 0.5 - j * s * 0.5
            p = c.beginPath()
            p.moveTo(cx - s, yy)
            for q in range(4):
                xa = cx - s + q * s * 0.5
                p.curveTo(xa + s * 0.12, yy + s * 0.2, xa + s * 0.38, yy + s * 0.2, xa + s * 0.5, yy)
            c.drawPath(p, stroke=1, fill=0)
    c.restoreState()


def kagit(c, W, H, sym, oran, a, b, tur):
    S.beyaz(c, W, H)
    kx = 0.95 * inch
    ust = H - 0.75 * inch
    if tur == "Starry frame":
        # kenar bandinda duzenli yildiz cercevesi (gercek takimyildiz degil): esit aralikli, uc boy sirayla
        m = 0.5 * inch
        adim = 0.28 * inch
        nokta = []
        x = m
        while x <= W - m + 1:
            nokta += [(x, m), (x, H - m)]
            x += adim
        y = m + adim
        while y < H - m - 1:
            nokta += [(m, y), (W - m, y)]
            y += adim
        c.setFillColor(O.LACIVERT)
        for i, (px, py) in enumerate(nokta):
            r_ = (1.4, 2.4, 3.6)[i % 3]                     # dort koseli yildiz
            p = c.beginPath()
            p.moveTo(px, py + r_)
            for ax, ay in ((0.28, 0.28), (1, 0), (0.28, -0.28), (0, -1), (-0.28, -0.28), (-1, 0), (-0.28, 0.28), (0, 1)):
                p.lineTo(px + ax * r_, py + ay * r_)
            p.close()
            c.drawPath(p, stroke=0, fill=1)
    if tur in ("{A} paper", "{B} paper", "{A} season", "{B} season"):
        k = a if "{A}" in tur else b
        S.isaret_ciz(c, k, W / 2, ust - 0.35 * inch, 30)
        if "season" in tur:
            S.kucuk(c, f"{I.AD[k].upper()} SEASON  ·  {Z.BURC[k]['tarih'].upper()}", W / 2, ust - 0.85 * inch, 8.5,
                    hiza="orta", renk=MUR, font="Mont-SB")
    elif tur == "Our symbol":
        O.sembol_ciz(c, sym, oran, W / 2, ust - 0.4 * inch, yukseklik=0.8 * inch)
    elif tur == "{EL}":
        e1, e2 = TB.TEMEL[a][0], TB.TEMEL[b][0]
        for i, e in enumerate((e1, e2, e1) if e1 != e2 else (e1,) * 3):
            _motif(c, e, W / 2 + (i - 1) * 0.55 * inch, ust - 0.35 * inch, 0.16 * inch)
    elif tur == "Our two signs":
        S.isaret_cifti(c, a, b, W / 2, ust - 0.35 * inch, 26, 0.7 * inch)
    elif tur == "Our wheel":
        K.carki_ciz(c, W / 2, ust - 0.42 * inch, 0.4 * inch, a, b, sym)
    elif tur == "Night letter":
        c.setFillColor(GECE_ZEMIN)
        c.roundRect(0.6 * inch, 0.75 * inch, W - 1.2 * inch, H - 1.25 * inch, 10, stroke=0, fill=1)
        for i, (dx, r_) in enumerate(((-0.5, 4.0), (0.0, 6.0), (0.5, 4.0))):
            px, py = W / 2 + dx * inch, ust - 0.35 * inch + (0.06 * inch if i == 1 else 0)
            p = c.beginPath()
            p.moveTo(px, py + r_)
            for ax, ay in ((0.28, 0.28), (1, 0), (0.28, -0.28), (0, -1), (-0.28, -0.28), (-1, 0), (-0.28, 0.28), (0, 1)):
                p.lineTo(px + ax * r_, py + ay * r_)
            p.close()
            c.setFillColor(O.LACIVERT)
            c.drawPath(p, stroke=0, fill=1)
    y = ust - 1.15 * inch
    if tur != "Plain":
        c.setStrokeColor(O.LACIVERT if tur == "Night letter" else S.SATIR)
        c.setLineWidth(0.5)
        while y >= 1.05 * inch:
            c.line(kx, y, W - kx, y)
            y -= 0.36 * inch
    e1, e2 = TB.TEMEL[a][0], TB.TEMEL[b][0]
    ad = tur.replace("{A}", I.AD[a]).replace("{B}", I.AD[b]).replace("{EL}", e1 if e1 == e2 else f"{e1} and {e2}")
    S.kucuk(c, f"Letter paper: {ad}", W / 2, 0.5 * inch, 8, hiza="orta")


# ---------------------------------------------------------------- ic fikirleri, ozel gun, hazine
def icine_sayfasi(c, W, H, sym, oran, mektuplar, ek=None):
    S.beyaz(c, W, H)
    Z.baslik(c, W, H - 0.85 * inch, sym, "What to put inside", ust_yazi="One small idea for every envelope", boy=24)
    x0 = 0.7 * inch
    col = (W - 2 * x0 - 0.3 * inch) / 2
    ust = H - 1.4 * inch
    satir = 13.2
    for i, m in enumerate(mektuplar):
        k, r = divmod(i, 18)
        x, y = x0 + k * (col + 0.3 * inch), ust - r * satir * 2.15
        S.kucuk(c, f"No. {m.no}  {m.etiket if m.bas == 'OPEN WHEN' else 'Open in ' + m.etiket}", x, y, 7.6, renk=GRI)
        t = m.icine[0].upper() + m.icine[1:]
        b_ = 10.5
        while O.pdfmetrics.stringWidth(t, "Corm-SBI", b_) > col and b_ > 9:
            b_ -= 0.1
        if O.pdfmetrics.stringWidth(t, "Corm-SBI", b_) > col:
            raise ValueError(f"ic fikri sigmadi: {t}")
        c.setFillColor(MUR)
        c.setFont("Corm-SBI", b_)
        c.drawString(x, y - 12, t)
    S.kucuk(c, "Flat ideas fit in the envelope. Bigger ones can sit next to it or go in the gift box.", W / 2,
            0.42 * inch, 8.5, hiza="orta", renk=MUR)                                     # DI-10
    if ek:
        y = ust - 18 * satir * 2.15 - 0.1 * inch
        for bas, liste in ek:
            S.bolum_yazi(c, sym, bas.upper(), "Mont-SB", 10, x0, y, hiza="sol", aralik=1.6)
            bb, ss = S.sigdir("  ·  ".join(liste), "Mont-R", W - 2 * x0, 0.5 * inch, 9, 8, satir_k=1.3, etiket="hediye fikri")
            y = S.ciz_satirlar(c, ss, "Mont-R", bb, x0, y - 0.22 * inch, satir_k=1.3, renk=MUR) - 0.12 * inch
        if y < 0.62 * inch:                                  # alt not (0.42 in) ile cakismasin
            raise ValueError("ic fikri sayfasi tasti")


def ozel_gun_sayfasi(c, W, H, sym, oran, setler, sayfa_of, p_et0, p_zarf0):
    S.beyaz(c, W, H)
    Z.baslik(c, W, H - 0.85 * inch, sym, "Occasion sets", ust_yazi="Ready-made sets of 12 letters", boy=24)
    x, y = 0.9 * inch, H - 1.5 * inch
    ara = (y - 0.6 * inch) / len(setler)
    for ad, nolar, fikir in setler:
        S.bolum_yazi(c, sym, ad.upper(), "Mont-SB", 12, x, y, hiza="sol", aralik=1.8)
        bb, ss = S.sigdir("Letters No. " + ", ".join(map(str, nolar)), "Mont-R", W - 2 * x, 0.4 * inch, 9.5, 8,
                          satir_k=1.3, etiket="set")
        yy = S.ciz_satirlar(c, ss, "Mont-R", bb, x, y - 0.25 * inch, satir_k=1.3, renk=MUR)
        sayfalar = sorted({4} | {sayfa_of[n] for n in nolar})               # 4: Open me first (inceleme 1. tur, DI-07)
        from g1_v6 import _aralik
        etk = sorted({p_et0 + (n - 1) // 12 for n in nolar})
        from g1_v6 import _ve
        bb, ss = S.sigdir(f"Print main file pages {_aralik(sayfalar)}, label pages {_ve(etk)}, and one envelope per letter "
                          f"(page {p_zarf0} or {p_zarf0 + 1}, print as many as you need).", "Mont-R",
                          W - 2 * x, 0.4 * inch, 9, 8, satir_k=1.3, etiket="set sayfa")
        yy = S.ciz_satirlar(c, ss, "Mont-R", bb, x, yy - 1, satir_k=1.3, renk=GRI)
        bb, ss = S.sigdir("Tuck inside: " + ", ".join(fikir) + ".", "Corm-SBI", W - 2 * x, 0.5 * inch, 13, 10.5, satir_k=1.25,
                          etiket="set fikir")
        S.ciz_satirlar(c, ss, "Corm-SBI", bb, x, yy - 3, satir_k=1.25)
        y -= ara
    S.kucuk(c, "Half-page letters share a page with another letter. Cut on the dashed line and keep the other one for later.",
            W / 2, 0.5 * inch, 8, hiza="orta")


def hazine_sayfasi(c, W, H, sym, oran, kartlar, bas_no):
    S.beyaz(c, W, H)
    kw, kh = 3.6 * inch, 2.25 * inch
    x0, y0, gw, gh, yer = S.izgara(c, W, H, 2, 4, kw, kh)
    for i, (k, (x, y)) in enumerate(zip(kartlar, yer)):
        S.kart_cerceve(c, sym, x, y, kw, kh)
        tur, metin = k
        bas = "START HERE" if tur == "bas" else ("CLUE" if tur == "ipucu" else "YOUR OWN CLUE")
        S.bolum_yazi(c, sym, bas, "Mont-SB", 10, x + kw / 2, y + kh - 0.45 * inch, aralik=2)
        if tur == "ipucu":
            S.kucuk(c, f"No. {bas_no + i}", x + kw - 0.25 * inch, y + kh - 0.33 * inch, 7, hiza="sag", renk=MUR)
        if metin:
            bb, ss = S.sigdir(metin, "Corm-SB", kw - 0.55 * inch, kh - 1.15 * inch, 13.5, 10, satir_k=1.22, hiza="orta",
                              etiket="hazine")
            S.ciz_satirlar(c, ss, "Corm-SB", bb, x + kw / 2, y + kh - 0.75 * inch, satir_k=1.22, hiza="orta")
        if tur != "bas":
            c.setStrokeColor(S.SATIR)
            c.setLineWidth(0.5)
            c.line(x + 0.3 * inch, y + 0.38 * inch, x + kw - 0.3 * inch, y + 0.38 * inch)
    O.kesim_izgarasi(c, x0, y0, 2, 4, kw, kh)
    S.kesim_notu(c, sym, x0, y0, gw, gh, "Treasure hunt")


# ---------------------------------------------------------------- muhur, etiketler, konfeti
def muhur_sayfasi(c, W, H, sym, oran, a, b, tur):
    S.beyaz(c, W, H)
    d = 1.7 * inch
    x0, y0, gw, gh, yer = S.izgara(c, W, H, 4, 5, d + 0.15 * inch, d + 0.15 * inch)
    for i, (x, y) in enumerate(yer):
        cx, cy = x + (d + 0.15 * inch) / 2, y + (d + 0.15 * inch) / 2
        r = d / 2
        if tur == "sembol":
            Z.altin_cerceve(c, sym, cx - r + 3, cy - r + 3, d - 6, d - 6, r - 3, 0.9, dolgu=O.LACIVERT)
            O.sembol_ciz(c, sym, oran, cx, cy, yukseklik=d * 0.5, genislik=d * 0.55)
        else:
            Z.altin_cerceve(c, sym, cx - r + 3, cy - r + 3, d - 6, d - 6, r - 3, 0.9, dolgu=O.KREM)
            k = (a, b)[i % 2] if i % 4 < 2 else None
            if k:
                S.isaret_ciz(c, k, cx, cy + 0.12 * inch, 0.55 * inch)
                S.kucuk(c, I.AD[k].upper(), cx, cy - 0.42 * inch, 7.5, hiza="orta", renk=MUR, font="Mont-SB")
            else:
                S.isaret_cifti(c, a, b, cx, cy + 0.1 * inch, 0.32 * inch, 0.45 * inch)
                S.kucuk(c, "OPEN WHEN", cx, cy - 0.38 * inch, 7.5, hiza="orta", renk=MUR, font="Mont-SB")
    S.kesim_notu(c, sym, x0, y0, gw, gh, "Seals and stickers", "Print on sticker paper and cut around the circles")


def etiket_sayfasi_hediye(c, W, H, sym_b, sym, oran, gorunen, tur):
    S.beyaz(c, W, H)
    if tur == "kutu":
        bw, bh = 6.2 * inch, 3.6 * inch
        bx, by = (W - bw) / 2, H - 0.9 * inch - bh
        Z.altin_cerceve(c, sym, bx + 0.12 * inch, by + 0.12 * inch, bw - 0.24 * inch, bh - 0.24 * inch, 8, 0.9,
                        dolgu=O.LACIVERT)
        O.sembol_ciz(c, sym_b, oran, W / 2, by + bh * 0.62, yukseklik=1.4 * inch, genislik=2.0 * inch)
        c.setFillColor(Z.KOYU_ZEMIN_YAZI)
        c.setFont("Corm-SB", 30)
        c.drawCentredString(W / 2, by + bh * 0.24, "Open When Letters")
        S.bolum_yazi(c, sym, gorunen.upper(), "Mont-SB", 10, W / 2, by + bh * 0.13, aralik=2.4, koyu_zemin=True)
        O.kesim_izgarasi(c, bx, by, 1, 1, bw, bh)
        jw, jh = 3.0 * inch, 3.0 * inch
        jx, jy = (W - 2 * jw - 0.3 * inch) / 2, by - 0.5 * inch - jh
        for j in range(2):
            x = jx + j * (jw + 0.3 * inch)
            Z.altin_cerceve(c, sym, x + 0.1 * inch, jy + 0.1 * inch, jw - 0.2 * inch, jh - 0.2 * inch,
                            (jw - 0.2 * inch) / 2, 0.9, dolgu=O.KREM)
            O.sembol_ciz(c, sym, oran, x + jw / 2, jy + jh * 0.62, yukseklik=0.8 * inch, genislik=1.2 * inch)
            S.bolum_yazi(c, sym, "OPEN WHEN" if j == 0 else "52 WEEKS OF US", "Mont-SB", 10, x + jw / 2, jy + jh * 0.36,
                         aralik=1.8)
            S.kucuk(c, "jar or box label", x + jw / 2, jy + jh * 0.26, 7.5, hiza="orta")
        O.makas(c, bx, by + bh + 0.22 * inch)
        S.kucuk(c, "Box label and two round jar labels. Cut along the dashed lines and around the circles.",
                bx + 14, by + bh + 0.23 * inch, 8, renk=HexColor("#7A7A7A"))
    else:
        kw, kh = 3.6 * inch, 2.2 * inch
        x0, y0, gw, gh, yer = S.izgara(c, W, H, 2, 4, kw, kh)
        for i, (x, y) in enumerate(yer):
            S.kart_cerceve(c, sym, x, y, kw, kh)
            O.sembol_ciz(c, sym, oran, x + 0.75 * inch, y + kh / 2, yukseklik=0.8 * inch, genislik=0.9 * inch)
            for j, (tur_, et) in enumerate((("to", "To"), ("from", "From"))):
                S.etiketli_alan(c, et, tur_, x + 1.35 * inch, y + kh * 0.58 - j * 0.42 * inch, kw - 1.6 * inch, boy=11,
                                eboy=12)
        O.kesim_izgarasi(c, x0, y0, 2, 4, kw, kh)
        S.kesim_notu(c, sym, x0, y0, gw, gh, "Gift tags")


def konfeti_sayfasi(c, W, H, sym, oran, a, b, tur):
    S.beyaz(c, W, H)
    if tur == "konfeti":
        d = 0.8 * inch
        x0, y0, gw, gh, yer = S.izgara(c, W, H, 9, 12, d, d)
        for i, (x, y) in enumerate(yer):
            cx, cy = x + d / 2, y + d / 2
            c.setStrokeColor(O.GRI_KESIM)
            c.setDash(2, 2)
            c.setLineWidth(0.4)
            c.circle(cx, cy, d * 0.44, stroke=1, fill=0)
            c.setDash()
            k = (a, b)[i % 2]
            if i % 3 == 2:
                O.sembol_ciz(c, sym, oran, cx, cy, yukseklik=d * 0.5, genislik=d * 0.55)
            else:
                S.isaret_ciz(c, k, cx, cy, d * 0.42)
        S.kesim_notu(c, sym, x0, y0, gw, gh, "Zodiac confetti", "Cut out the circles or punch them with a hole punch")
    else:
        kw, kh = min(2.5 * inch, (W - 1.4 * inch) / 3), 1.75 * inch
        x0, y0, gw, gh, yer = S.izgara(c, W, H, 3, 4, kw, kh)
        for (m, (x, y)) in zip(T1.MINI_KART, yer):
            S.kart_cerceve(c, sym, x, y, kw, kh, ic=0.09 * inch)
            S.isaret_cifti(c, a, b, x + kw / 2, y + kh - 0.42 * inch, 12, 0.5 * inch)
            c.setFillColor(O.MUREKKEP)
            c.setFont("Corm-SBI", 17)
            c.drawCentredString(x + kw / 2, y + kh * 0.36, m)
        O.kesim_izgarasi(c, x0, y0, 3, 4, kw, kh)
        S.kesim_notu(c, sym, x0, y0, gw, gh, "Mini cards")


# ---------------------------------------------------------------- rehber
REHBER = [
    ("Printing", [
        "Print at 100% (\"Actual size\"), not \"Fit to page\". Choose the file that matches your paper: US Letter or A4.",
        "{A4}",
        "Labels, envelopes, seals and tags: card stock (about 65 to 110 lb, 176 to 300 gsm) or full-sheet sticker paper.",
        "Letters, notes and prompts: normal paper is fine. Thicker paper feels more special.",
        "Double-sided printing is not needed. Every page is made to be printed on one side.",
        "No printer? A copy shop or print shop can print the PDF from a USB stick or an email.",
    ]),
    ("Putting it together", [
        "Cut on the dashed lines. A paper trimmer gives the straightest edges; scissors work too.",
        "Fold on the dotted lines. A ruler and a dry ballpoint pen make crisp folds.",
        "Glue stick or double-sided tape works best for envelopes and the box.",
        "Match each letter to its label by number. The tracker in the main file lists them all.",
    ]),
    ("Presenting the gift", [
        "Stack the letter envelopes in a shoebox or a glass jar and add the box label. The fold-up box holds the small envelopes and notes.",
        "Tie bundles of 12 with a ribbon, one bundle per chapter.",
        "Treasure hunt, how to set it up: write a real spot on each card's line. Hide card No.2 where card No.1 points, "
        "No.3 where No.2 points, and so on. Put the prize where card No.12 points. Hand over the START HERE card together "
        "with card No.1. Works best in a home you share or on a visit.",
        "Sending it by mail? Put the letters in one large envelope with the Open me first letter on top.",
        "Long distance? Mail one chapter at a time, so a new bundle arrives every few weeks.",
    ]),
]


A4_SATIR = {"A4": "This file is made for A4, so nothing is cut off. If your printer adds its own margins, use \"Actual size\".",
            "Letter": "Printing on A4? Use the A4 file."}                                   # DI-55


def rehber_boy(bolumler, boyut):
    """'{A4}' yer tutucusunu dosya boyuna gore doldurur (DI-55)."""
    return [(b, [A4_SATIR[boyut] if m == "{A4}" else m for m in ms]) for b, ms in bolumler]


def rehber_sayfasi(c, W, H, sym, oran, bolumler, baslik, ust):
    S.beyaz(c, W, H)
    O.sembol_ciz(c, sym, oran, W / 2, H - 0.85 * inch, yukseklik=0.6 * inch)
    Z.baslik(c, W, H - 1.65 * inch, sym, baslik, ust_yazi=ust, boy=26)
    x, y = 1.0 * inch, H - 2.3 * inch
    for bas, maddeler in bolumler:
        S.bolum_yazi(c, sym, bas.upper(), "Mont-SB", 10, x, y, hiza="sol", aralik=1.6)
        y -= 0.26 * inch
        for m in maddeler:
            Z.madde_imi(c, x + 3, y + 3, 1.4)
            bb, ss = S.sigdir(m, "Mont-R", W - 2 * x - 0.2 * inch, 60, 10, 8.5, satir_k=1.35, etiket="rehber")
            y = S.ciz_satirlar(c, ss, "Mont-R", bb, x + 0.16 * inch, y, satir_k=1.35) - 4
        y -= 0.12 * inch
    if y < 0.5 * inch:
        raise ValueError("rehber tasti")


def hizli_plan(c, W, H, sym, oran, satirlar):
    S.beyaz(c, W, H)
    Z.baslik(c, W, H - 1.0 * inch, sym, "Quick print plan", ust_yazi="Print only what you need", boy=26)
    x, y = 0.9 * inch, H - 1.65 * inch
    for bas, aciklama in satirlar:
        S.bolum_yazi(c, sym, bas.upper(), "Mont-SB", 10, x, y, hiza="sol", aralik=1.4)
        bb, ss = S.sigdir(aciklama, "Mont-R", W - 2 * x, 1.0 * inch, 9.8, 8, satir_k=1.35, etiket="plan")
        y = S.ciz_satirlar(c, ss, "Mont-R", bb, x, y - 0.22 * inch, satir_k=1.35) - 0.16 * inch
    if y < 0.5 * inch:
        raise ValueError("hizli plan tasti")


# ---------------------------------------------------------------- kurulum
def bonus_pdf(cift, boyut, sira, bilgi):
    from g1_v6 import _aralik, _olcu as G1o
    W, H = O.SAYFALAR[boyut]
    sym_b, sym_k, oran, _ = O.sembol_varliklari(cift)
    gorunen, ve = O.cift_ad(cift, sira)
    a, b = sira if sira else cift.split("_")
    mek = I.g1_mektuplar(cift)
    say = I.sayilar(cift)
    tampon = io.BytesIO()
    c = canvas.Canvas(tampon, pagesize=(W, H), invariant=1)
    c.setTitle(f"Open When Letters Bonus - {gorunen}")
    c.setAuthor("AstroLoveArt")
    c.setSubject("Printable Open When letter set, bonus file")
    from g1_v6 import baslangic, RENK_NOTU, ALAN_NOTU
    p = [2]
    for n in (8, 14, 2, 2, 6, 12, 12, 4, 2, 2, 2, 2, 2, 2, 3):
        p.append(p[-1] + n)
    r_ = lambda i: f"p. {p[i]}-{p[i + 1] - 1}"
    baslangic(c, W, H, sym_k, oran, [
        (r_(0), "Our Zodiac Story: an 8-page booklet written for your two signs"),
        (r_(1), f"52 Weeks of Us: {say['g1_hafta']} weekly notes and a year view"), (r_(2), "Our Zodiac Year, a forever calendar"),
        (r_(3), "Our Timeline, 12 stops to fill in"), (r_(4), f"Writing prompts: 3 starter questions for each of the {say['g1_mektup']} letters"),
        (r_(5), f"{say['g1_bos_mektup']} blank letters"), (r_(6), f"{say['g1_kagit']} letter papers"),
        (r_(7), "What to put inside: one small idea for every envelope, plus gift ideas for your signs"),
        (r_(8), f"{say['g1_ozel_gun']} occasion sets of 12 letters"), (r_(9), "Gift box (base and lid)"),
        (r_(10), "Seals and stickers"), (r_(11), "Box and jar labels, gift tags"), (r_(12), "Zodiac confetti and mini cards"),
        (r_(13), f"Treasure hunt: start card, {say['g1_hazine']} clues and 3 blank clues"), (r_(14), "Printing guide, presenting ideas, quick print plan")],
        ["A gift that lasts a year: a small note for every week, not only for big days.",
         "Want to write in your own words? Every letter comes with three starter questions.",
         "Everything you need to present it: envelopes in the main file, a box, seals, labels and tags here."],
        [RENK_NOTU, ALAN_NOTU, "Print only the pages you need. Card stock works best for the box, seals, labels and cards."])
    c.showPage()
    K.kitapcik(c, W, H, sym_b, sym_k, oran, cift, sira, gorunen)                                # 8
    notlar = I.haftalik(cift)
    bn = {TB.burc(a)["hafta"][0]: a, TB.burc(b)["hafta"][0]: b, TB.burc(a)["hafta"][1]: a, TB.burc(b)["hafta"][1]: b}
    yil_gorunumu(c, W, H, sym_k, oran)
    c.showPage()
    for i in range(0, len(notlar), 4):                                                          # 13 + 1
        hafta_sayfasi(c, W, H, sym_k, oran, notlar[i:i + 4], i + 1, a, b, bn)
        c.showPage()
    ay_no = {m.etiket: m.no for m in mek if m.bas == "OPEN IN"}
    for i in range(2):                                                                          # 2
        burc_yili(c, W, H, sym_k, oran, T1.AYLAR[i * 6:(i + 1) * 6], a, b, ay_no)
        c.showPage()
    for i in range(2):                                                                          # 2
        zaman_cizelgesi(c, W, H, sym_k, oran, T1.ZAMAN_CIZELGESI[i * 6:(i + 1) * 6], i * 6 + 1)
        c.showPage()
    for i in range(0, len(mek), 24):                                                            # 6
        soru_sayfasi(c, W, H, sym_k, oran, mek[i:i + 24], i + 1)
        c.showPage()
    for i in range(0, 24, 2):                                                                   # 12
        bos_mektup_sayfasi(c, W, H, sym_k, oran, a, b, [i + 1, i + 2])
        c.showPage()
    for t in KAGITLAR:                                                                          # 12
        kagit(c, W, H, sym_k, oran, a, b, t)
        c.showPage()
    ek = [(f"Gift ideas for {I.edat(I.AD[k])}", TB.burc(k)["hediye"]) for k in (a, b)]
    for i in range(0, len(mek), 36):                                                            # 4
        icine_sayfasi(c, W, H, sym_k, oran, mek[i:i + 36], ek if i + 36 >= len(mek) else None)
        c.showPage()
    oz = bilgi["oz"]
    for i in range(0, len(oz), 3):                                                              # 2
        ozel_gun_sayfasi(c, W, H, sym_k, oran, oz[i:i + 3], bilgi["sayfa_of"], bilgi["p_et"][0], bilgi["p_zarf"][0])
        c.showPage()
    S.beyaz(c, W, H)                                                                            # 2: kutu
    S.kutu_sablonu(c, W, H, sym_k, oran, 4.75 * inch, 3.5 * inch, 1.4 * inch,
                   f"Gift box base: inside {G1o(4.75, 3.5, boyut == 'A4', 1.4)}. Holds the 52 weekly notes folded in half, or about 25 filled small envelopes.")
    c.showPage()
    S.beyaz(c, W, H)
    S.kutu_sablonu(c, W, H, sym_k, oran, 4.9 * inch, 3.65 * inch, 0.75 * inch,
                   "Gift box lid: slightly larger than the base so it slides on.", kapak=True)
    c.showPage()
    for t in ("sembol", "isaret"):                                                              # 2
        muhur_sayfasi(c, W, H, sym_k, oran, a, b, t)
        c.showPage()
    for t in ("kutu", "hediye"):                                                                # 2
        etiket_sayfasi_hediye(c, W, H, sym_b, sym_k, oran, gorunen, t)
        c.showPage()
    for t in ("konfeti", "mini"):                                                               # 2
        konfeti_sayfasi(c, W, H, sym_k, oran, a, b, t)
        c.showPage()
    bas_, ip = I.hazine(cift)
    kartlar = [("bas", bas_)] + [("ipucu", x) for x in ip] + [("bos", None)] * 3
    hazine_sayfasi(c, W, H, sym_k, oran, kartlar[:8], 0)                                       # 2
    c.showPage()
    hazine_sayfasi(c, W, H, sym_k, oran, kartlar[8:], 8)
    c.showPage()
    rehber_sayfasi(c, W, H, sym_k, oran, rehber_boy(REHBER[:2], boyut), "Printing guide", "Make it look its best")   # 3
    c.showPage()
    rehber_sayfasi(c, W, H, sym_k, oran, REHBER[2:], "Presenting the gift", "Ideas for giving it")
    c.showPage()
    pm = bilgi["p_mek"]
    hizli_plan(c, W, H, sym_k, oran, [
        ("The whole set", f"Main file, all pages. {say['g1_mektup']} letters, {say['g1_etiket']} labels, envelopes and the tracker."),
        ("A 12-letter set", "Pick one occasion set in this file. Each set lists the main file pages, the label pages and "
                            "the envelope pages to print."),
        ("One chapter", f"Each chapter is 12 letters. Letters are on main file pages {pm[0]}-{pm[1]}; the tracker shows "
                        "the chapter of every letter."),
        ("Your sign chapters", f"The {I.AD[a]} and {I.AD[b]} chapters are written in 'we' language, so they work "
                               f"whichever of you gives the gift."),
        ("A year of notes", f"Bonus file: the {say['g1_hafta']} weekly notes and the year view. Four notes per page."),
        ("Write your own", "Bonus file: writing prompts, 24 blank letters and 12 letter papers. Print as many as you like."),
        ("Save ink", "Skip the covers and the booklet cover. All other pages have a white or light background."),
    ])
    c.showPage()
    c.save()
    return tampon.getvalue()
