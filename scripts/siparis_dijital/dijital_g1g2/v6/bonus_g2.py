# -*- coding: utf-8 -*-
"""G2 BONUS (49 sayfa): Love Styles 80 kupon (14) + stil testi (2); 52 date night (9) + planlayici (2) + kavanoz etiketi (1);
48 soru karti (4); 4 oyun (4); Our Zodiac Story (8); kupon kutusu (2); rehber (3)."""
import io
import math

from reportlab.lib.colors import HexColor
from reportlab.lib.units import inch
from reportlab.pdfgen import canvas

import g1g2_ortak as O
import zengin_ortak as Z
import zengin_g2 as ZG2
import icerik as I
import metin_g2 as T2
import metin_burc as TB
import sayfa_ortak as S
import kitapcik as K
import bonus_g1 as B1
import g2_v6 as G2

MUR, GRI = O.MUREKKEP, Z.YAZI_GRI
KW, KH = ZG2.KP_W, ZG2.KP_H


def stil_testi(c, W, H, sym, oran, sorular, bas_no, son, a_, b_):
    S.beyaz(c, W, H)
    Z.baslik(c, W, H - 0.95 * inch, sym, "Which style speaks to you?", ust_yazi="The Love Styles quiz", boy=24)
    x = 0.8 * inch
    y = H - 1.5 * inch
    if bas_no == 1:
        m = ("Each of you answers for yourself: circle one letter per question in your own column. The letter you circle "
             "most often is your main Love Style; if two letters tie, you have two. Then swap: choose coupons from the "
             "OTHER person's style, the way they like to be loved. A playful quiz for two, not a scientific test.")
        bb, ss = S.sigdir(m, "Mont-R", W - 2 * x, 0.6 * inch, 9.6, 8, satir_k=1.3, etiket="stil giris")
        y = S.ciz_satirlar(c, ss, "Mont-R", bb, x, y, satir_k=1.3) - 0.12 * inch
    harf = "ABCDE"
    for i, (q, sec) in enumerate(sorular):
        no = bas_no + i
        c.setFillColor(MUR)
        c.setFont("Corm-SB", 14)
        c.drawString(x, y, f"{no}. {q}")
        S.kucuk(c, I.AD[a_].upper(), W - x - 0.95 * inch, y, 7.5, hiza="orta", renk=MUR, font="Mont-SB")
        S.kucuk(c, I.AD[b_].upper(), W - x - 0.3 * inch, y, 7.5, hiza="orta", renk=MUR, font="Mont-SB")
        y -= 0.24 * inch
        for j, s_ in enumerate(sec):
            S.kucuk(c, f"{harf[j]}   {s_}", x + 0.25 * inch, y, 9.4, renk=MUR)
            for xx in (W - x - 0.95 * inch, W - x - 0.3 * inch):
                c.setStrokeColor(S.SATIR)
                c.circle(xx, y + 3, 5.5, stroke=1, fill=0)
                S.kucuk(c, harf[j], xx, y + 0.4, 7.5, hiza="orta", renk=GRI)
            y -= 0.19 * inch
        y -= 0.12 * inch
    if son:
        S.bolum_yazi(c, sym, "YOUR RESULT", "Mont-SB", 10, x, y, hiza="sol", aralik=1.6)
        y -= 0.24 * inch
        for j, st in enumerate(T2.STIL):
            S.kucuk(c, f"Mostly {harf[j]}: {st}. {T2.STIL_ACIKLAMA[st]}", x, y, 9, renk=MUR)
            y -= 0.18 * inch
    if y < 0.5 * inch:
        raise ValueError(f"stil testi tasti (y={y:.0f})")


def date_karti(c, x, y, sym, oran, a, b, metin, no, toplam, tur):
    w, h = KW, KH
    S.kart_cerceve(c, sym, x, y, w, h)
    cx = x + w / 2
    sw, _ = O.sembol_ciz(c, sym, oran, cx, y + h - 0.55 * inch, yukseklik=0.6 * inch, genislik=1.3 * inch)
    S.bolum_yazi(c, sym, "DATE NIGHT", "Mont-SB", 10, cx, y + h - 1.12 * inch, aralik=2.2)
    if tur in (a, b):
        S.isaret_ciz(c, tur, cx, y + h - 1.36 * inch, 10)
    S.kucuk(c, f"Idea {no} of {toplam}", x + w - 0.24 * inch, y + h - 0.3 * inch, 8, hiza="sag")
    e1, e2 = TB.TEMEL[a][0].lower(), TB.TEMEL[b][0].lower()                                     # DI-62
    # sembolun sol kenarina en az 0.12 in kalmali (inceleme 1. tur: karisik element metni bindi); sigmazsa kisa metne duser
    # (inceleme 2. tur: genis sembollu ciftte uretim durmasin); hicbiri sigmazsa HATA
    adaylar = ([f"A {I.AD[tur]} pick", f"{I.AD[tur]} pick", I.AD[tur]] if tur in (a, b) else
               ([f"Two {e1} signs", f"{e1.title()} + {e1.title()}", e1.title()] if e1 == e2 else
                [f"{e1.title()} + {e2.title()}", f"{e1.title()}/{e2.title()}"]) if tur == "element" else [])
    yer = (cx - sw / 2 - 0.12 * inch) - (x + 0.24 * inch)
    if adaylar:
        sec = next((t for t in adaylar if O.pdfmetrics.stringWidth(t, "Mont-R", 8) <= yer), None)
        if sec is None:
            raise ValueError(f"date karti ust satiri sigmadi: {adaylar}")
        S.kucuk(c, sec, x + 0.24 * inch, y + h - 0.3 * inch, 8, renk=MUR)
    bb, sat = O.sigdir(metin, "Corm-SB", w - 0.8 * inch, 1.0 * inch, bas=16, min_boy=11, max_satir=4, satir_k=1.12,
                       etiket="date night")
    blok = len(sat) * bb * 1.12
    orta = y + 0.55 * inch + (h - 1.55 * inch - 0.55 * inch) / 2
    O.satirlari_ciz(c, sat, "Corm-SB", bb, cx, orta + blok / 2, satir_k=1.12, renk=MUR)
    S.kucuk(c, "WHEN", x + 0.35 * inch, y + 0.36 * inch, 7, renk=HexColor("#5A6380"), font="Mont-M")
    c.setStrokeColor(S.SATIR)
    c.setLineWidth(0.5)
    c.line(x + 0.35 * inch + 26, y + 0.35 * inch, x + w - 0.35 * inch, y + 0.35 * inch)


def date_sayfasi(c, W, H, sym, oran, a, b, ogeler, bas_no, toplam):
    S.beyaz(c, W, H)
    x0, y0, gw, gh, yer = S.izgara(c, W, H, ZG2.SUTUN, ZG2.SATIR, KW, KH)
    for i, ((m, tur), (x, y)) in enumerate(zip(ogeler, yer)):
        date_karti(c, x, y, sym, oran, a, b, m, bas_no + i, toplam, tur)
    O.kesim_izgarasi(c, x0, y0, ZG2.SUTUN, ZG2.SATIR, KW, KH)
    S.kesim_notu(c, sym, x0, y0, gw, gh, "Date night ideas")


def planlayici(c, W, H, sym, oran, sayfa):
    S.beyaz(c, W, H)
    Z.baslik(c, W, H - 0.95 * inch, sym, "Date night planner", ust_yazi=f"Page {sayfa} of 2", boy=26)
    x0, x1 = 0.6 * inch, W - 0.6 * inch
    y = H - 1.6 * inch
    oran_ = [2.9, 1.1, 1.1, 1.5, 2.9, 1.1]
    xs = [x0]
    for o_ in oran_:
        xs.append(xs[-1] + (x1 - x0) * o_ / sum(oran_))
    for i, (ad, xa) in enumerate(zip(T2.PLANLAYICI, xs)):
        gen = O.pdfmetrics.stringWidth(ad.upper(), "Mont-SB", 8) + 1.2 * (len(ad) - 1)
        if gen > xs[i + 1] - xa - 8:                       # baslik kolona sigmali (inceleme 2. tur O-4)
            raise ValueError(f"planlayici basligi kolona sigmiyor: {ad}")
        S.bolum_yazi(c, sym, ad.upper(), "Mont-SB", 8, xa + 3, y, hiza="sol", aralik=1.2)   # 8 pt (DI-49)
    y -= 0.12 * inch
    sh = (y - 0.8 * inch) / 13
    c.setLineWidth(0.5)
    for i in range(13):
        yy = y - (i + 1) * sh
        c.setStrokeColor(Z.ACIK_CIZGI)
        c.line(x0, yy, x1, yy)
        c.setStrokeColor(S.SATIR)
        for xa in xs[1:-1]:
            c.line(xa, yy, xa, yy + sh)
        for q in range(5):
            c.circle(xs[5] + 9 + q * 9, yy + sh * 0.45, 3, stroke=1, fill=0)
    S.kucuk(c, "Rating: fill in the circles. Best moment: one line to remember it by.", W / 2, 0.55 * inch, 7.5, hiza="orta")


def kavanoz(c, W, H, sym_b, sym, oran, gorunen):
    S.beyaz(c, W, H)
    for j, (bas, alt) in enumerate((("Date Night Jar", "PULL ONE OUT, MAKE A PLAN"), ("Love Coupons", "KEEP THEM SAFE IN HERE"))):
        bw, bh = 5.6 * inch, 3.6 * inch
        bx, by = (W - bw) / 2, H - 0.8 * inch - (j + 1) * bh - j * 0.5 * inch
        Z.altin_cerceve(c, sym, bx + 0.12 * inch, by + 0.12 * inch, bw - 0.24 * inch, bh - 0.24 * inch, 10, 0.9,
                        dolgu=O.LACIVERT if j == 0 else O.KREM)
        O.sembol_ciz(c, sym_b, oran, W / 2, by + bh * 0.62, yukseklik=1.3 * inch, genislik=1.9 * inch)
        c.setFillColor(Z.KOYU_ZEMIN_YAZI if j == 0 else MUR)
        c.setFont("Corm-SB", 30)
        c.drawCentredString(W / 2, by + bh * 0.26, bas)
        S.bolum_yazi(c, sym, alt, "Mont-SB", 10, W / 2, by + bh * 0.14, aralik=2.0, koyu_zemin=(j == 0))
        O.kesim_izgarasi(c, bx, by, 1, 1, bw, bh)
    S.kucuk(c, "Jar label and box label. Cut along the dashed lines.", W / 2, 0.45 * inch, 8, hiza="orta")


def soru_sayfasi(c, W, H, sym, oran, a, b, deste, sorular):
    S.beyaz(c, W, H)
    kw, kh = min(2.5 * inch, (W - 1.4 * inch) / 3), 2.3 * inch
    x0, y0, gw, gh, yer = S.izgara(c, W, H, 3, 4, kw, kh)
    for i, (q, (x, y)) in enumerate(zip(sorular, yer)):
        S.kart_cerceve(c, sym, x, y, kw, kh, ic=0.09 * inch)
        S.isaret_cifti(c, a, b, x + kw / 2, y + kh - 0.38 * inch, 10, 0.4 * inch)
        S.kucuk(c, deste.upper(), x + kw / 2, y + kh - 0.66 * inch, 7, hiza="orta", renk=MUR, font="Mont-SB")
        bb, ss = S.sigdir(q, "Corm-SB", kw - 0.45 * inch, kh - 1.1 * inch, 15, 10.5, satir_k=1.15, hiza="orta",
                          etiket="soru karti")
        blok = len(ss) * bb * 1.15
        S.ciz_satirlar(c, ss, "Corm-SB", bb, x + kw / 2, y + (kh - 0.75 * inch) / 2 + blok / 2 + 2, satir_k=1.15, hiza="orta")
        S.kucuk(c, f"{i + 1} / 12", x + kw / 2, y + 0.22 * inch, 8, hiza="orta")
    O.kesim_izgarasi(c, x0, y0, 3, 4, kw, kh)
    S.kesim_notu(c, sym, x0, y0, gw, gh, f"{deste} deck")


def burc_test_sayfasi(c, W, H, sym, oran, k, diger):
    S.beyaz(c, W, H)
    S.isaret_ciz(c, k, W / 2, H - 0.95 * inch, 34)
    Z.baslik(c, W, H - 1.85 * inch, sym, f"How well do you know your {I.AD[k]}?", ust_yazi=f"For your {I.AD[diger]} to fill in", boy=24)
    x, y = 0.95 * inch, H - 2.45 * inch
    S.kucuk(c, f"Answer the questions about your {I.AD[k]}, then hand the page over for checking. One point per right answer.",
            W / 2, y, 8.8, hiza="orta", renk=MUR)
    y -= 0.4 * inch
    sorular = I.burc_testi(k)
    ara = (y - 1.25 * inch) / len(sorular)
    for i, q in enumerate(sorular, 1):
        c.setFillColor(MUR)
        c.setFont("Corm-SB", 14)
        c.drawString(x, y, f"{i}. {q}")
        c.setStrokeColor(S.SATIR)
        c.setLineWidth(0.5)
        c.line(x + 0.25 * inch, y - 0.3 * inch, W - x - 0.5 * inch, y - 0.3 * inch)
        c.circle(W - x - 0.2 * inch, y - 0.26 * inch, 6, stroke=1, fill=0)
        y -= ara
    S.bolum_yazi(c, sym, f"SCORE           / {len(sorular)}", "Mont-SB", 12, W / 2, 0.85 * inch, aralik=1.6)


def bingo(c, W, H, sym, oran, a, b):
    S.beyaz(c, W, H)
    Z.baslik(c, W, H - 0.95 * inch, sym, "Coupon bingo", ust_yazi="Play as you go", boy=28)
    bb, ss = S.sigdir("Cross off a square each time it happens. Five in a row, across, down or corner to corner, wins one extra "
                      "coupon of the winner's choice, written on a blank coupon.", "Mont-R", W - 1.4 * inch, 0.32 * inch, 8.8, 8,
                      satir_k=1.25, hiza="orta", etiket="bingo")                                # DI-38 (KENAR: tek satir tasti)
    S.ciz_satirlar(c, ss, "Mont-R", bb, W / 2, H - 1.42 * inch, satir_k=1.25, hiza="orta", renk=MUR)
    n = 5
    kare = min((W - 1.4 * inch) / n, (H - 2.6 * inch) / n)
    x0 = (W - n * kare) / 2
    y0 = H - 1.85 * inch - n * kare
    metinler = list(T2.BINGO)
    j = 0
    for r in range(n):
        for k in range(n):
            x, y = x0 + k * kare, y0 + (n - 1 - r) * kare
            c.setStrokeColor(O.LACIVERT)
            c.setLineWidth(0.8)
            c.rect(x, y, kare, kare, stroke=1, fill=0)
            if r == 2 and k == 2:
                O.sembol_ciz(c, sym, oran, x + kare / 2, y + kare / 2 + 6, yukseklik=kare * 0.5, genislik=kare * 0.6)
                S.kucuk(c, "FREE", x + kare / 2, y + 0.14 * inch, 8, hiza="orta", renk=MUR, font="Mont-SB")
                continue
            bb, ss = S.sigdir(metinler[j], "Corm-SB", kare - 0.18 * inch, kare - 0.2 * inch, 13, 10, satir_k=1.12,
                              hiza="orta", etiket="bingo")
            blok = len(ss) * bb * 1.12
            S.ciz_satirlar(c, ss, "Corm-SB", bb, x + kare / 2, y + kare / 2 + blok / 2 - bb * 0.85, satir_k=1.12, hiza="orta")
            j += 1


def cark(c, W, H, sym, oran, a, b):
    """Burc carki: dilimlerde yalniz isaret (yazi cakismasi yok; inceleme bulgusu 1); etkinlikler carkin altinda,
    isaretiyle eslenmis iki sutunlu listede."""
    S.beyaz(c, W, H)
    Z.baslik(c, W, H - 0.95 * inch, sym, "The zodiac wheel", ust_yazi="Spin for a little challenge", boy=28)
    r = min(W, H) * 0.27
    cx, cy = W / 2, H - 1.7 * inch - r
    c.setStrokeColor(O.LACIVERT)
    c.setLineWidth(1.0)
    c.circle(cx, cy, r, stroke=1, fill=0)
    c.circle(cx, cy, r * 0.22, stroke=1, fill=0)
    for i in range(12):
        t = math.radians(90 - i * 30)
        c.line(cx + r * 0.22 * math.cos(t), cy + r * 0.22 * math.sin(t), cx + r * math.cos(t), cy + r * math.sin(t))
    for i, k in enumerate(TB.SIRA):
        t = math.radians(90 - i * 30 - 15)
        gx, gy = cx + r * 0.64 * math.cos(t), cy + r * 0.64 * math.sin(t)
        if k in (a, b):
            c.setFillColor(O.LACIVERT)
            c.circle(gx, gy, r * 0.13, stroke=0, fill=1)
            S.isaret_ciz(c, k, gx, gy, r * 0.14, renk=Z.KOYU_ZEMIN_YAZI)
        else:
            S.isaret_ciz(c, k, gx, gy, r * 0.13)
    O.sembol_ciz(c, sym, oran, cx, cy, yukseklik=r * 0.26, genislik=r * 0.3)
    y0 = cy - r - 0.45 * inch
    S.bolum_yazi(c, sym, "WHAT EACH SLICE MEANS", "Mont-SB", 10, W / 2, y0, aralik=1.8)
    col = (W - 2.0 * inch) / 2
    for i, k in enumerate(TB.SIRA):
        kx = 1.0 * inch + (i // 6) * col
        ky = y0 - 0.38 * inch - (i % 6) * 0.34 * inch
        if k in (a, b):
            c.setFillColor(O.LACIVERT)
            c.circle(kx + 7, ky + 4, 9, stroke=0, fill=1)
            S.isaret_ciz(c, k, kx + 7, ky + 4, 10, renk=Z.KOYU_ZEMIN_YAZI)
        else:
            S.isaret_ciz(c, k, kx + 7, ky + 4, 11)
        c.setFillColor(O.MUREKKEP)
        c.setFont("Corm-SB", 14)
        c.drawString(kx + 0.32 * inch, ky, T2.CARK[k])
    bb, ss = S.sigdir("Put a pencil tip through a paper clip at the center and flick the clip. Find the sign it stops on in "
                      "the list and do what it says. Your two signs are the dark circles.", "Mont-R", W - 2 * inch, 0.5 * inch,
                      9, 8, satir_k=1.3, hiza="orta", etiket="cark not")
    S.ciz_satirlar(c, ss, "Mont-R", bb, W / 2, ky - 0.45 * inch, satir_k=1.3, hiza="orta", renk=Z.YAZI_GRI)
    if ky - 0.45 * inch - len(ss) * bb * 1.3 < 0.5 * inch:
        raise ValueError("cark sayfasi tasti")


def bonus_pdf(cift, boyut, sira=None):
    W, H = O.SAYFALAR[boyut]
    sym_b, sym_k, oran, _ = O.sembol_varliklari(cift)
    gorunen, ve = O.cift_ad(cift, sira)
    a, b = sira if sira else cift.split("_")
    kup = [k for k in I.g2_kuponlar(cift) if k.dosya == "bonus"]
    tampon = io.BytesIO()
    c = canvas.Canvas(tampon, pagesize=(W, H), invariant=1)
    c.setTitle(f"Love Coupon Book Bonus - {gorunen}")
    c.setAuthor("AstroLoveArt")
    c.setSubject("Printable love coupon book, bonus file")
    import g1_v6 as G1
    say = I.sayilar(cift)
    p = [2]
    for n in (2, 14, 9, 2, 1, 4, 4, 8, 2, 3):
        p.append(p[-1] + n)
    r_ = lambda i: f"p. {p[i]}-{p[i + 1] - 1}" if p[i + 1] - 1 > p[i] else f"p. {p[i]}"
    G1.baslangic(c, W, H, sym_k, oran, [
        (r_(0), "Which style speaks to you? The Love Styles quiz, for both of you"),
        (r_(1), f"{say['g2_stil']} Love Styles coupons: Kind Words, Helping Hands, Little Gifts, Time Together, Close and Cozy"),
        (r_(2), f"{say['g2_date']} date night idea cards"), (r_(3), "Date night planner"), (r_(4), "Date night jar label and coupon box label"),
        (r_(5), f"{say['g2_soru_kart']} question cards in 4 decks"),
        (r_(6), "4 games: two sign quizzes, coupon bingo and the zodiac wheel"),
        (r_(7), "Our Zodiac Story: an 8-page booklet written for your two signs"), (r_(8), "Coupon box (base and lid)"),
        (r_(9), "Printing guide, booklet steps and quick print plan")],
        ["Not sure what they would love most? The quiz shows each person's Love Style, then you pick from those coupons.",
         "Run out of date ideas? There is one card for every week of the year.",
         "Turns the coupon book into a game night: question cards, quizzes, bingo and a wheel."],
        [G1.RENK_NOTU, G1.ALAN_NOTU, "Print only the pages you need. Card stock works best for coupons and cards."])
    c.showPage()
    stil_testi(c, W, H, sym_k, oran, T2.STIL_TEST[:6], 1, False, a, b)                           # 2
    c.showPage()
    stil_testi(c, W, H, sym_k, oran, T2.STIL_TEST[6:], 7, True, a, b)
    c.showPage()
    for i in range(0, len(kup), 6):                                                              # 14
        G2.kupon_sayfasi(c, W, H, sym_k, oran, a, b, [(k.ust, k.metin, k.no, k.isaret, None, None) for k in kup[i:i + 6]],
                         "Love Styles")
        c.showPage()
    dn = I.date_night(cift)
    for i in range(0, len(dn), 6):                                                               # 9
        date_sayfasi(c, W, H, sym_k, oran, a, b, dn[i:i + 6], i + 1, len(dn))
        c.showPage()
    for s_ in (1, 2):                                                                            # 2
        planlayici(c, W, H, sym_k, oran, s_)
        c.showPage()
    kavanoz(c, W, H, sym_b, sym_k, oran, gorunen)                                                # 1
    c.showPage()
    for deste, qs in I.soru_kartlari(cift).items():                                              # 4
        soru_sayfasi(c, W, H, sym_k, oran, a, b, deste, qs)
        c.showPage()
    burc_test_sayfasi(c, W, H, sym_k, oran, a, b)                                                # 4
    c.showPage()
    burc_test_sayfasi(c, W, H, sym_k, oran, b, a)
    c.showPage()
    bingo(c, W, H, sym_k, oran, a, b)
    c.showPage()
    cark(c, W, H, sym_k, oran, a, b)
    c.showPage()
    K.kitapcik(c, W, H, sym_b, sym_k, oran, cift, sira, gorunen)                                 # 8
    S.beyaz(c, W, H)                                                                             # 2
    S.kutu_sablonu(c, W, H, sym_k, oran, 3.8 * inch, 3.3 * inch, 1.25 * inch,
                   f"Coupon box base: inside {G1._olcu(3.8, 3.3, boyut == 'A4', 1.25)}. Holds a flat stack of about 100 coupons on card stock.")
    c.showPage()
    S.beyaz(c, W, H)
    S.kutu_sablonu(c, W, H, sym_k, oran, 3.95 * inch, 3.45 * inch, 0.6 * inch,
                   "Coupon box lid: slightly larger than the base so it slides on.", kapak=True)
    c.showPage()
    B1.rehber_sayfasi(c, W, H, sym_k, oran, B1.rehber_boy(REHBER[:2], boyut), "Printing guide", "Make it look its best")   # 3
    c.showPage()
    B1.rehber_sayfasi(c, W, H, sym_k, oran, REHBER[2:], "Making the booklet", "Step by step")
    c.showPage()
    pl = G2.sayfa_plani(cift)
    B1.hizli_plan(c, W, H, sym_k, oran, [
        ("The whole book", "Main file, all pages: every coupon, cover, card and the tracker."),
        ("A small booklet", f"Main file: a cover (pages {pl['p_kapak'][0]}-{pl['p_kapak'][1]}), the rules card (page "
                            f"{pl['p_ozel'][1]}) and the classic coupons (pages {pl['classic'][0]}-{pl['classic'][1]}). Add the "
                            "Love Styles coupons that match the quiz result from this file."),
        ("Signs first", f"Giving it to your {I.AD[a]}? Put the {I.AD[a]} coupons on top. Giving it to your {I.AD[b]}? "
                        f"Put the {I.AD[b]} coupons on top."),
        ("Date night jar", "This file: the date night cards and the jar label. Fold each card and drop it in a jar."),
        ("Game night", "This file: the question cards, the two sign quizzes, bingo and the zodiac wheel."),
        ("Save ink", "Skip the covers and the booklet cover. All other pages have a white or light background."),
    ])
    c.showPage()
    c.save()
    return tampon.getvalue()


REHBER = [
    ("Printing", [
        "Print at 100% (\"Actual size\"), not \"Fit to page\". Choose the file that matches your paper: US Letter or A4.",
        "{A4}",
        "Coupons, covers, cards and the box: card stock (about 65 to 110 lb, 176 to 300 gsm).",
        "Quizzes, planner and the rules page: normal paper is fine.",
        "Every page is made to be printed on one side. No printer? A copy shop can print the PDF for you.",
    ]),
    ("Cutting", [
        "Cut on the dashed lines. A paper trimmer gives the straightest edges; scissors work too.",
        "Round the corners with a corner punch if you have one. It makes the coupons feel finished.",
    ]),
    ("Making the booklet", [
        "Stack in this order: cover, belongs-to card, rules card, coupons, back cover.",
        "Line up the left edges and hold the stack with a binder clip.",
        "Staple twice on the left side, or punch two holes and tie a ribbon through them.",
        "Using a ring? Punch one hole in the top left corner of every card and add a book ring.",
        "Keep blank coupons and special cards at the back so they are easy to find.",
    ]),
    ("Giving it", [
        "Give the booklet as it is, tied with a ribbon. Keep up to 6 loose coupons in the wallet or the envelope, or lay the rest in the coupon box.",
        "Fold the date night cards and drop them in a jar with the jar label.",
        "Take the Love Styles quiz together first, then pick the coupons to give.",
    ]),
]
