# -*- coding: utf-8 -*-
"""G2 Love Coupons v6 (ONERI v6 bolum 4; KARARLAR_20261218_81 pilot). ANA 39 + BONUS 49 sayfa, US Letter + A4.
Kupon numaralari 1-170 hazir, 171-206 bos, 207-215 ozel kart (takip cizelgesi ayni numaralar; K3)."""
import argparse
import io
import math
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
import zengin_g2 as ZG2         # noqa: E402
import icerik as I              # noqa: E402
import metin_g2 as T2           # noqa: E402
import metin_burc as TB         # noqa: E402
import sayfa_ortak as S         # noqa: E402
import kitapcik as K            # noqa: E402
import g1_v6 as G1              # noqa: E402

MUR, GRI = O.MUREKKEP, Z.YAZI_GRI
KW, KH = ZG2.KP_W, ZG2.KP_H


def _kisa(m):
    k = m.replace("Good for ", "", 1)
    return k[0].upper() + k[1:]


# ---------------------------------------------------------------- kupon
def kupon(c, x, y, sym, oran, a, b, ust, metin=None, no=None, isaret=(), bos=None, alan_on=None, alt_isim=True,
          dolgu=O.KREM):
    """Onayli kupon duzeni (zengin_g2.kupon_ciz) + iki kucuk lacivert isaret + no + bagli To / From alanlari.
    bos: None (hazir), 'A' ('This coupon is good for'), 'B' ('I promise you'), 'C' (burc tasarimli bos)."""
    w, h = KW, KH
    c.saveState()
    S.kart_cerceve(c, sym, x, y, w, h, dolgu=dolgu)
    cx = x + w / 2
    ust_y = y + h - 0.1 * inch
    sh = 0.72 * inch
    O.sembol_ciz(c, sym, oran, cx, ust_y - 0.14 * inch - sh / 2, yukseklik=sh, genislik=1.6 * inch)
    by = ust_y - 0.14 * inch - sh - 0.2 * inch
    S.bolum_yazi(c, sym, ust, "Mont-SB", 8, cx, by, aralik=2.0)
    tw = O.pdfmetrics.stringWidth(ust, "Mont-SB", 8) + 2 * (len(ust) - 1)
    isr = isaret if len(isaret) == 2 else (isaret[0], isaret[0]) if isaret else (a, b)
    S.isaret_ciz(c, isr[0], cx - tw / 2 - 0.2 * inch, by + 2.6, 9)
    S.isaret_ciz(c, isr[1], cx + tw / 2 + 0.2 * inch, by + 2.6, 9)
    if no is not None:
        S.kucuk(c, f"No. {no}", x + w - 0.24 * inch, y + h - 0.31 * inch, 8, hiza="sag", renk=MUR)
    alt_y = y + 0.1 * inch + 0.25 * inch
    sol, sag = x + 0.35 * inch, x + w - 0.35 * inch
    yar = (sag - sol) / 2
    if alt_isim:
        for i, (et, tur) in enumerate((("TO", "to"), ("FROM", "from"))):
            x0 = sol + i * (yar + 6)
            S.kucuk(c, et, x0, alt_y, 8, renk=HexColor("#5A6380"), font="Mont-M")
            ew = O.pdfmetrics.stringWidth(et, "Mont-M", 8) + 4
            S.isim_alani(c, tur, x0 + ew, alt_y - 1, yar - 6 - ew, boy=10.5)
    ty_ust, ty_alt = by - 0.14 * inch, alt_y + 0.22 * inch
    tw_ = w - 0.82 * inch
    if metin is not None:
        boy, sat = O.sigdir(metin, "Corm-SB", tw_, ty_ust - ty_alt, bas=17, min_boy=11, max_satir=3, satir_k=1.1,
                            etiket="v6 kupon")
        blok = len(sat) * boy * 1.1
        O.satirlari_ciz(c, sat, "Corm-SB", boy, cx, (ty_ust + ty_alt) / 2 + blok / 2, satir_k=1.1, renk=MUR)
    else:
        bas = {"A": "This coupon is good for:", "B": "I promise you:", "C": "Good for:"}[bos]
        c.setFillColor(MUR)
        c.setFont("Corm-SBI", 15)
        c.drawCentredString(cx, ty_ust - 15, bas)
        c.setStrokeColor(S.SATIR)
        c.setLineWidth(0.6)
        y1 = ty_ust - 15 - 0.34 * inch
        for j in range(2):
            c.line(sol + 4, y1 - j * 0.28 * inch, sag - 4, y1 - j * 0.28 * inch)
        S.bos_alan(c, f"{alan_on}", sol + 4, y1 - 0.28 * inch + 1, sag - sol - 8, 0.56 * inch, boy=12, cok_satir=True)
    c.restoreState()


def kupon_sayfasi(c, W, H, sym, oran, a, b, ogeler, sag_yazi):
    """ogeler: [(ust, metin, no, isaret, bos, alan)]"""
    S.beyaz(c, W, H)
    x0, y0, gw, gh, yer = S.izgara(c, W, H, ZG2.SUTUN, ZG2.SATIR, KW, KH)
    for (ust, metin, no, isr, bos, alan), (x, y) in zip(ogeler, yer):
        kupon(c, x, y, sym, oran, a, b, ust, metin, no, isr, bos, alan)
    O.kesim_izgarasi(c, x0, y0, ZG2.SUTUN, ZG2.SATIR, KW, KH)
    S.kesim_notu(c, sym, x0, y0, gw, gh, sag_yazi)


def ozel_kart(c, x, y, sym, oran, a, b, tur, metin, no, gorunen):
    w, h = KW, KH
    cx = x + w / 2
    if tur == "kapak":
        S.kart_cerceve(c, sym, x, y, w, h, dolgu=O.LACIVERT)
        O.sembol_ciz(c, sym, oran, cx, y + h * 0.62, yukseklik=1.3 * inch, genislik=1.6 * inch)
        bb, sat = O.sigdir(metin, "Corm-SB", w - 0.7 * inch, 0.62 * inch, bas=24, min_boy=16, max_satir=2, etiket="v6 kapak")
        O.satirlari_ciz(c, sat, "Corm-SB", bb, cx, y + h * 0.25 + bb * 0.82 + (len(sat) - 1) * bb * 1.12,
                        renk=Z.KOYU_ZEMIN_YAZI)
        alt = gorunen.upper() if metin == "Love Coupons" else "LOVE COUPONS  ·  " + gorunen.upper()
        ar = 1.1                                   # 8 pt (DI-49); sigmazsa harf araligi daralir, yazi kuculmez
        while O.pdfmetrics.stringWidth(alt, "Mont-SB", 8) + ar * (len(alt) - 1) > w - 0.5 * inch and ar > 0.2:
            ar -= 0.1
        if O.pdfmetrics.stringWidth(alt, "Mont-SB", 8) + ar * (len(alt) - 1) > w - 0.5 * inch:
            raise ValueError(f"kapak alt yazi sigmadi: {alt}")
        S.bolum_yazi(c, sym, alt, "Mont-SB", 8, cx, y + h * 0.13, aralik=ar, koyu_zemin=True)
        return
    if tur == "sahip":
        S.kart_cerceve(c, sym, x, y, w, h)
        O.sembol_ciz(c, sym, oran, cx, y + h - 0.6 * inch, yukseklik=0.55 * inch, genislik=1.2 * inch)
        c.setFillColor(MUR)
        c.setFont("Corm-SBI", 15)
        c.drawCentredString(cx, y + h - 1.2 * inch, "This coupon book belongs to")
        S.isim_alani(c, "to", x + 0.4 * inch, y + h - 1.62 * inch, w - 0.8 * inch, boy=13)
        S.kucuk(c, "WITH LOVE FROM", x + 0.4 * inch, y + 0.9 * inch, 7, renk=HexColor("#5A6380"), font="Mont-M")
        S.isim_alani(c, "from", x + 1.35 * inch, y + 0.88 * inch, w - 1.75 * inch, boy=11)
        return
    if tur == "arka":
        S.kart_cerceve(c, sym, x, y, w, h)
        O.sembol_ciz(c, sym, oran, cx, y + h * 0.58, yukseklik=1.0 * inch, genislik=1.2 * inch)
        S.isaret_cifti(c, a, b, cx, y + h * 0.33, 12, 0.6 * inch)
        c.setFillColor(MUR)
        c.setFont("Corm-SBI", 14)
        c.drawCentredString(cx, y + h * 0.18, "Made with love")
        return
    if tur == "kural":
        S.kart_cerceve(c, sym, x, y, w, h)
        S.bolum_yazi(c, sym, "COUPON RULES", "Mont-SB", 10, cx, y + h - 0.45 * inch, aralik=2.0)
        yy = y + h - 0.75 * inch
        for i, k in enumerate(T2.KURALLAR[:5], 1):
            bb, ss = S.sigdir(k, "Corm-SBI", w - 0.75 * inch, 0.4 * inch, 11.5, 9.5, max_satir=2, satir_k=1.1, etiket="kural kart")
            S.kucuk(c, str(i), x + 0.3 * inch, yy, 8, renk=MUR, font="Mont-SB")
            yy = S.ciz_satirlar(c, ss, "Corm-SBI", bb, x + 0.48 * inch, yy, satir_k=1.1) - 3
        return
    # 9 ozel kart: baslik + metin
    kupon(c, x, y, sym, oran, a, b, tur, metin, no, (a, b))


def ozel_sayfa(c, W, H, sym, oran, a, b, kartlar, gorunen, sag):
    S.beyaz(c, W, H)
    x0, y0, gw, gh, yer = S.izgara(c, W, H, ZG2.SUTUN, ZG2.SATIR, KW, KH)
    for (tur, metin, no), (x, y) in zip(kartlar, yer):
        ozel_kart(c, x, y, sym, oran, a, b, tur, metin, no, gorunen)
    O.kesim_izgarasi(c, x0, y0, ZG2.SUTUN, ZG2.SATIR, KW, KH)
    S.kesim_notu(c, sym, x0, y0, gw, gh, sag)


def kurallar_sayfasi(c, W, H, sym, oran, a, b):
    S.beyaz(c, W, H)
    O.sembol_ciz(c, sym, oran, W / 2, H - 1.0 * inch, yukseklik=0.9 * inch)
    S.isaret_ciz(c, a, W / 2 - 1.0 * inch, H - 1.0 * inch, 16)
    S.isaret_ciz(c, b, W / 2 + 1.0 * inch, H - 1.0 * inch, 16)
    Z.baslik(c, W, H - 2.0 * inch, sym, "The official rules", ust_yazi="Signed by both of us", boy=30)
    kx, y = 1.2 * inch, H - 2.7 * inch
    for i, k in enumerate(T2.KURALLAR, 1):
        Z.altin_yazi(c, sym, str(i), "Mont-SB", Z.RAKAM_PT, kx, y, hiza="sol", aci=Z.RAKAM_ACI)
        bb, ss = S.sigdir(k, "Corm-SBI", W - 2 * kx - 0.35 * inch, 40, 16, 11, satir_k=1.25, etiket="kural sayfa")
        y = S.ciz_satirlar(c, ss, "Corm-SBI", bb, kx + 0.38 * inch, y, satir_k=1.25) - 9
    y -= 0.35 * inch
    S.bolum_yazi(c, sym, "SIGNED", "Mont-SB", 10, W / 2, y, aralik=2.2)
    y -= 0.55 * inch
    yar = (W - 2 * kx - 0.4 * inch) / 2
    for i, (et, tur) in enumerate((("The giver", "from"), ("The lucky one", "to"))):
        x = kx + i * (yar + 0.4 * inch)
        S.isim_alani(c, tur, x, y, yar, boy=14)
        S.kucuk(c, et, x, y - 0.2 * inch, 8)
        c.setStrokeColor(S.SATIR)
        c.line(x, y - 0.75 * inch, x + yar, y - 0.75 * inch)
        S.kucuk(c, "Signature", x, y - 0.95 * inch, 8)
    if y - 0.95 * inch < 0.6 * inch:
        raise ValueError("kurallar sayfasi tasti")


def cuzdan_sayfasi(c, W, H, sym, oran):
    """6 kuponluk katlanir cep: arka panel + on panel (alttan katlanir) + kapak (ustten) + yan yapistirma kulaklari."""
    S.beyaz(c, W, H)
    pw, ph, kp = 3.85 * inch, 3.35 * inch, 1.3 * inch
    x0 = (W - pw) / 2
    y_on = (H - (2 * ph + kp)) / 2 - 0.1 * inch
    y_arka = y_on + ph
    c.saveState()
    c.setFillColor(HexColor("#FCF9F2"))
    c.setStrokeColor(O.GRI_KESIM)
    c.setDash(4, 3)
    c.setLineWidth(0.6)
    kul = 0.45 * inch
    p = c.beginPath()
    p.moveTo(x0, y_on)
    p.lineTo(x0 + pw, y_on)
    p.lineTo(x0 + pw + kul, y_on + 0.12 * inch)
    p.lineTo(x0 + pw + kul, y_on + ph - 0.12 * inch)
    p.lineTo(x0 + pw, y_on + ph)
    p.lineTo(x0 + pw, y_arka + ph)
    p.curveTo(x0 + pw, y_arka + ph + kp * 0.7, x0 + pw * 0.62, y_arka + ph + kp, x0 + pw / 2, y_arka + ph + kp)
    p.curveTo(x0 + pw * 0.38, y_arka + ph + kp, x0, y_arka + ph + kp * 0.7, x0, y_arka + ph)
    p.lineTo(x0, y_on + ph)
    p.lineTo(x0 - kul, y_on + ph - 0.12 * inch)
    p.lineTo(x0 - kul, y_on + 0.12 * inch)
    p.close()
    c.drawPath(p, stroke=1, fill=1)
    c.restoreState()
    c.saveState()
    c.setStrokeColor(HexColor("#B9B9B9"))
    c.setDash(1, 2.5)
    c.setLineWidth(0.5)
    for yy in (y_on + ph, y_arka + ph):
        c.line(x0, yy, x0 + pw, yy)
    c.line(x0, y_on, x0, y_on + ph)
    c.line(x0 + pw, y_on, x0 + pw, y_on + ph)
    c.restoreState()
    Z.altin_cerceve(c, sym, x0 + 0.2 * inch, y_on + 0.2 * inch, pw - 0.4 * inch, ph - 0.4 * inch, 6, 0.8)
    O.sembol_ciz(c, sym, oran, x0 + pw / 2, y_on + ph * 0.58, yukseklik=1.2 * inch, genislik=1.6 * inch)
    S.bolum_yazi(c, sym, "LOVE COUPONS", "Mont-SB", 10, x0 + pw / 2, y_on + ph * 0.24, aralik=2.2)
    S.kucuk(c, "back of the wallet: coupons go here", x0 + pw / 2, y_arka + ph / 2, 7.5, hiza="orta")
    S.kucuk(c, "flap", x0 + pw / 2, y_arka + ph + kp / 2, 7.5, hiza="orta")
    O.makas(c, 0.75 * inch, H - 0.62 * inch)
    S.kucuk(c, "Coupon wallet for 6 coupons. Cut on the dashed line, fold the front panel up, glue the side flaps behind it, "
               "fold the flap down.", 0.75 * inch + 14, H - 0.6 * inch, 7.6, renk=HexColor("#7A7A7A"))


# ---------------------------------------------------------------- ana dosya
def sayfa_plani(cift):
    """Ana dosya sayfa plani (icindekiler ve bonus hizli plan ayni kaynaktan; DI-54)."""
    kup = I.g2_kuponlar(cift)
    say = I.sayilar(cift)
    ana = [k for k in kup if k.dosya == "ana"]
    p, plan = 5, {}
    for g in ("classic", "sign", "you two", "occasion"):
        n = sum(1 for k in ana if k.grup == g)
        plan[g] = (p, p + (n + 5) // 6 - 1, n)
        p = plan[g][1] + 1
    plan["p_bos"] = (p, p + 5)
    plan["p_ozel"] = (p + 6, p + 7)
    plan["p_kural"] = p + 8
    plan["p_kapak"] = (p + 9, p + 10)
    plan["p_zarf"] = (p + 11, p + 12)
    return plan


def ana_pdf(cift, boyut, sira=None):
    W, H = O.SAYFALAR[boyut]
    sym_b, sym_k, oran, _ = O.sembol_varliklari(cift)
    gorunen, ve = O.cift_ad(cift, sira)
    a, b = sira if sira else cift.split("_")
    kup = I.g2_kuponlar(cift)
    say = I.sayilar(cift)
    ana = [k for k in kup if k.dosya == "ana"]
    n_hazir = len(kup)
    bos_no0 = n_hazir + 1
    oz_no0 = n_hazir + say["g2_bos"] + 1
    tampon = io.BytesIO()
    c = canvas.Canvas(tampon, pagesize=(W, H), invariant=1)
    c.setTitle(f"Love Coupon Book - {gorunen}")
    c.setAuthor("AstroLoveArt")
    c.setSubject("Printable love coupon book, main file")
    # sayfa plani
    gruplar = [("classic", "Classic coupons"), ("sign", "Coupons for your signs"), ("you two", "You two"),
               ("occasion", "Special days")]
    p = 5
    plan = {}
    for g, ad in gruplar:
        n = sum(1 for k in ana if k.grup == g)
        plan[g] = (p, p + (n + 5) // 6 - 1, n)
        p = plan[g][1] + 1
    p_bos = (p, p + 5)
    p_ozel = (p_bos[1] + 1, p_bos[1] + 2)
    p_kural = p_ozel[1] + 1
    p_kapak = (p_kural + 1, p_kural + 2)
    p_zarf = (p_kapak[1] + 1, p_kapak[1] + 2)
    p_tak = (p_zarf[1] + 1, p_zarf[1] + (say["g2_takip"] + 35) // 36)
    p_son = p_tak[1] + 1
    sp = sayfa_plani(cift)                           # tek kaynak denetimi (bonus hizli plan bunu kullanir)
    if any(sp[k] != v for k, v in (("p_bos", p_bos), ("p_ozel", p_ozel), ("p_kural", p_kural), ("p_kapak", p_kapak),
                                      ("p_zarf", p_zarf), ("classic", plan["classic"]))):
        raise AssertionError("sayfa_plani != ana_pdf plani")
    stil_no = [k.no for k in kup if k.grup == "style"]
    stil_ilk, stil_son = min(stil_no), max(stil_no)
    satir = [("p. 1-4", "Cover, this page, how to use and your signs"),
             (f"p. {plan['classic'][0]}-{plan['classic'][1]}", f"{say['g2_klasik']} classic coupons"),
             (f"p. {plan['sign'][0]}-{plan['sign'][1]}", f"{say['g2_burc']} coupons for your two signs, {say['g2_burc'] // 2} each"),
             (f"p. {plan['you two'][0]}-{plan['you two'][1]}", f"{say['g2_ikiniz']} You two coupons for your sign match"),
             (f"p. {plan['occasion'][0]}-{plan['occasion'][1]}", f"{say['g2_ozel_gun']} coupons for birthdays, anniversaries, Valentine's Day and long distance"),
             (f"p. {p_bos[0]}-{p_bos[1]}", f"{say['g2_bos']} blank coupons in 3 designs"),
             (f"p. {p_ozel[0]}-{p_ozel[1]}", f"{say['g2_ozel_kart']} special cards (wild cards, rain check and more), belongs-to card, back cover, rules card"),
             (f"p. {p_kural}", "The official rules, to sign together"),
             (f"p. {p_kapak[0]}-{p_kapak[1]}", f"{say['g2_kapak']} booklet covers"),
             (f"p. {p_zarf[0]}-{p_zarf[1]}", "Coupon wallet and envelope"),
             (f"p. {p_tak[0]}-{p_tak[1]}", f"Coupon tracker, {say['g2_takip']} rows"), (f"p. {p_son}", "Thank you"),
             ("Bonus file", f"{say['g2_stil']} Love Styles coupons and quiz, {say['g2_date']} date night cards and planner, "
                            f"{say['g2_soru_kart']} question cards, {say['g2_oyun']} games, Our Zodiac Story booklet, coupon box, guide. "
                            f"Coupons {stil_ilk}-{stil_son} are in the bonus file.")]
    hizli = [f"Quick booklet: a cover (pages {p_kapak[0]}-{p_kapak[1]}), the rules card (page {p_ozel[1]}) and the "
             f"{say['g2_klasik']} classic coupons (pages {plan['classic'][0]}-{plan['classic'][1]}).",
             f"Giving it to your {I.AD[b]}? Start with the {I.AD[b]} coupons; to your {I.AD[a]}, start with the {I.AD[a]} coupons.",
             "Print coupons and covers on card stock; print the tracker and the rules on normal paper."]
    G1.kapak(c, W, H, sym_b, sym_k, oran, gorunen, "Love Coupons", "PRINTABLE COUPON BOOK")
    c.showPage()
    G1.icindekiler(c, W, H, sym_k, oran, satir, hizli, "Main file")
    c.showPage()
    G1.nasil(c, W, H, sym_k, oran, NASIL, [G1.ALAN_NOTU, G1.RENK_NOTU] + NOTLAR)
    c.showPage()
    G1.burclar(c, W, H, sym_b, oran, a, b, gorunen, TB.cift(cift))
    c.showPage()
    for g, ad in gruplar:
        ks = [k for k in ana if k.grup == g]
        for i in range(0, len(ks), 6):
            kupon_sayfasi(c, W, H, sym_k, oran, a, b, [(k.ust, k.metin, k.no, k.isaret, None, None) for k in ks[i:i + 6]], ad)
            c.showPage()
    bos = []
    for i in range(say["g2_bos"]):
        tur = "A" if i < 12 else ("B" if i < 24 else "C")
        ust = {"A": "LOVE COUPON", "B": "A PROMISE", "C": "MADE FOR US"}[tur]
        bos.append((ust, None, bos_no0 + i, (a, b), tur, f"blank_coupon_{i + 1}"))
    for i in range(0, len(bos), 6):
        kupon_sayfasi(c, W, H, sym_k, oran, a, b, bos[i:i + 6], "Write your own")
        c.showPage()
    oz = [(t, m, oz_no0 + i) for i, (t, m) in enumerate(T2.OZEL_KART)]
    kartlar = oz[:6]
    ozel_sayfa(c, W, H, sym_k, oran, a, b, kartlar, gorunen, "Special cards")
    c.showPage()
    ozel_sayfa(c, W, H, sym_k, oran, a, b, oz[6:] + [("sahip", None, None), ("arka", None, None), ("kural", None, None)],
               gorunen, "Special cards and booklet extras")
    c.showPage()
    kurallar_sayfasi(c, W, H, sym_k, oran, a, b)
    c.showPage()
    kap = I.kapaklar(cift)
    for i in range(0, len(kap), 6):
        ozel_sayfa(c, W, H, sym_k, oran, a, b, [("kapak", m, None) for m in kap[i:i + 6]], gorunen, "Choose your cover")
        c.showPage()
    cuzdan_sayfasi(c, W, H, sym_k, oran)
    c.showPage()
    S.beyaz(c, W, H)
    zh = 3.5 if boyut == "A4" else 3.4               # A4: kupon ile zarf onu arasi tek yanda >= 5 mm (Merkez karari 4; inceleme 2. tur)
    S.zarf_sablonu(c, W, H, sym_k, oran, 4.0 * inch, zh * inch, yan=0.75 * inch, on_yazi=False, ust=2.0 * inch,
                   icerik=("kupon", KW, KH),
                   alt=2.3 * inch,
                   baslik_metin=f"Coupon envelope, {G1._olcu(4, zh, boyut == 'A4')}. Cut on the dashed line, fold on the dotted lines.")
    c.showPage()
    tur_ad = {"classic": "Classic", "you two": "You two"}
    tak = [(k.no, _kisa(k.metin), tur_ad.get(k.grup) or (I.AD[k.isaret[0]] if k.grup == "sign" else
                                                          next(x for x in list(T2.OZEL_GUN) + T2.STIL if x.upper() == k.ust))) for k in kup]
    bos_ad = {"LOVE COUPON": "Blank: This coupon is good for", "A PROMISE": "Blank: I promise you", "MADE FOR US": "Blank: Good for"}
    tak += [(n, bos_ad[ust], "Write your own") for (ust, _, n, _, _, _) in bos]
    tak += [(n, {"DO-OVER": "Do-Over"}.get(t, t.title()), "Special card") for (t, m, n) in oz]
    if len(tak) != say["g2_takip"]:
        raise AssertionError("takip satiri != oge sayisi")
    for i in range(0, len(tak), 36):
        S.takip(c, W, H, sym_k, "Coupon tracker", "Keep track", tak[i:i + 36], ["No.", "Coupon", "Type", "Used on", ""],
                f"Coupons {tak[i][0]} to {tak[min(i + 35, len(tak) - 1)][0]}"
                + (f"  ·  Coupons {stil_ilk} to {stil_son} are the Love Styles coupons in the bonus file"
                   if any(stil_ilk <= r[0] <= stil_son for r in tak[i:i + 36]) else ""))
        c.showPage()
    G1.tesekkur(c, W, H, sym_k, oran, gorunen, "Open When Letters")
    c.showPage()
    c.save()
    return tampon.getvalue(), dict(plan=plan, tak=len(tak))


NASIL = [
    "Print the pages you need at 100% (\"Actual size\"). Use the file that matches your paper: US Letter or A4.",
    "Cut out the coupons, covers and cards on the dashed lines. Every coupon has a number; the tracker lists them all.",
    "Add names on the To and From lines: type them once (see below) or write them by hand.",
    "Pick a cover for the occasion. Stack the cover, the belongs-to card, the rules card, the coupons and the back cover. Staple on the left or punch a hole and tie a ribbon.",
    "Or keep the coupons loose in the wallet, the envelope or the coupon box from the bonus file.",
]
NOTLAR = [
    "Card stock (about 65 to 110 lb, 176 to 300 gsm) works best for coupons, covers and the wallet.",
    "The blank coupons can be typed in before printing in a PDF app that supports form fields, or filled in by hand.",
    "No printer? A copy shop can print the PDF from a USB stick or an email.",
    "For personal use only. This is a printable digital file; nothing will be shipped. Colors can look a little different on screen and on paper.",
]


def uret(cift, klasor, sira=None, maske=False, boylar=("Letter", "A4")):
    import bonus_g2
    import alan_bagla
    O.surum_kontrol()
    cift, sira = O.cift_coz(*(cift if isinstance(cift, tuple) else (cift,)))
    O.sembol_varliklari(cift)
    O.fontlari_hazirla()
    os.makedirs(klasor, exist_ok=True)
    _, ve = O.cift_ad(cift, sira)
    kok = "Love_Coupons_" + ve.replace(" and ", "_")
    on = "MASKE_" if maske else ""
    out = {}
    for boyut, ek in [x for x in (("Letter", "US_Letter"), ("A4", "A4")) if x[0] in boylar]:
        AK.sifirla(maske)
        S.ALAN_KAYIT.clear()
        veri, bilgi = ana_pdf(cift, boyut, sira)
        veri = alan_bagla.bagla(veri)
        y = O.bayt_yaz(os.path.join(klasor, f"{on}{kok}_MAIN_{ek}.pdf"), veri)
        out[("ana", boyut)] = dict(yol=y, kayit=list(AK.KAYIT), alan=list(S.ALAN_KAYIT), bilgi=bilgi)
        AK.sifirla(maske)
        S.ALAN_KAYIT.clear()
        veri = alan_bagla.bagla(bonus_g2.bonus_pdf(cift, boyut, sira))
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
