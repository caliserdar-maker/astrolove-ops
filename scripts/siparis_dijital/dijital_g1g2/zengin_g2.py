# -*- coding: utf-8 -*-
"""G2 Ask kuponu ZENGIN surum (Z1 ornegi, 18 Ara 2026; KARARLAR_20261218_50). Onayli uret_g2.py DEGISMEZ.

Kullanim (once onbellek: python sembol_onbellek.py; ANY_SIGN_SEMBOL_ONBELLEK ya da --onbellek):
  python zengin_g2.py PISCES_SCORPIO --cikti DIZIN      # 2 PDF (US Letter + A4)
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
import zengin_g1 as G1  # noqa: E402  (kapak, tesekkur)

# Klasik kuponlar: onayli 12 + 6 yeni (rakip setlerde yaygin; RAKIP_ICERIK_20261218.md)
KLASIK = [
    "Good for one breakfast in bed", "Good for one movie night, you pick the movie", "Good for one back massage",
    "Good for one home-cooked dinner", "Good for one date night", "Good for one hug, anytime",
    "Good for one day off from chores", "Good for winning one argument", "Good for one sleep-in morning",
    "Good for one long walk together", "Good for one dessert of your choice", "Good for one yes day",
    "Good for one picnic for two", "Good for one cuddle on the couch", "Good for one surprise gift",
    "Good for one dance, anywhere", "Good for one takeout night, you choose", "Good for one coffee date",
]
# Date night eki (Merkez karari, rapor bolum 6): 12 fikir karti, tek sayfa; G1 etiket bicimi, baslik DATE NIGHT
DATE_NIGHT = [
    "Cook a dish from a place you both want to visit", "Build a blanket fort and watch an old favorite movie",
    "Find your two constellations in the night sky", "Have a picnic on the living room floor",
    "Play a board game, loser makes dessert", "Take a walk and snap one photo every ten minutes",
    "Make a playlist of songs from the year you met", "Try a coffee place neither of you has been to",
    "Have breakfast for dinner", "Plan your dream trip on paper, every detail",
    "Write each other a short note, then read them aloud", "Watch the sunset with your phones put away",
]
BOS_SAYFA = 4            # 4 x 6 = 24 bos kupon; dolu 24 (18 klasik + 6 cifte ozel): yarisi bos kurali

KP_W, KP_H = 3.6 * inch, 3.1 * inch
SUTUN, SATIR = 2, 3

KURALLAR = ["Never expires, unless it is dated.", "Show the coupon to use it.", "One coupon at a time.",
            "No coupon can be refused.", "Use with a smile."]

NASIL = [
    "Print the pages you need at 100% (\"Actual size\"). Use the file that matches your paper: US Letter or A4.",
    "Cut out the coupons, the booklet covers and the extra cards on the dashed lines.",
    "Write your own ideas on the blank coupons and add names on the To and From lines.",
    "Pick a cover for the occasion. Stack the cover, the \"belongs to\" card, the rules card and the coupons. Staple on the left side or punch a hole and tie a ribbon.",
    "Or keep the coupons loose in the fold-up envelope. Use the tracker to note which coupons were used.",
    "Out of ideas? Cut out the 12 date night cards, put them in a jar or the envelope and pick one together.",
]
NOTLAR = [
    "Card stock (about 65 to 110 lb, 176 to 300 gsm) works best for coupons, covers and the envelope.",
    "The blank coupons can be filled in on screen before printing, in a PDF app that supports form fields. You can also write by hand.",
    "Print only the pages you need, as many times as you like. You do not need to print the cover.",
    "Colors can look a little different on screen and on paper. For personal use only. This is a printable digital file; nothing will be shipped.",
]

SAYFA_ADLARI = [
    ("1", "Cover"), ("2", "What's inside and how to use"), ("3", "Your signs"),
    ("4-6", "18 classic love coupons"), ("7", "6 coupons just for your signs"), ("8-11", "24 blank coupons"),
    ("12", "6 cover choices for any occasion"), ("13", "Back cover, rules and wild cards"),
    ("14", "12 date night idea cards"), ("15", "Fold-up envelope (4 x 3.4 in)"), ("16", "Coupon tracker"),
    ("17", "Thank you"),
]


def _kisa(m):
    """'Good for one X' -> 'One X'; 'Good for ten X' -> 'Ten X' (liste icin, buyuk harfle baslar)."""
    k = m.replace("Good for ", "", 1)
    return k[0].upper() + k[1:]


def _cerceve(c, x, y, w, h, sym, dolgu=O.KREM):
    ic = 0.1 * inch
    Z.altin_cerceve(c, sym, x + ic, y + ic, w - 2 * ic, h - 2 * ic, 7, 0.9, dolgu=dolgu)
    Z.altin_cerceve(c, sym, x + ic + 3.5, y + ic + 3.5, w - 2 * ic - 7, h - 2 * ic - 7, 5, 0.35)


def kupon_ciz(c, x, y, sym, oran, metin=None, w=KP_W, h=KP_H, varyant="A", alan_adi=None, ust_yazi="LOVE COUPON"):
    """Onayli kupon bicimi; altin ogeler sembol dokusunda. metin None: bos kupon (A: 'good for', B: 'redeem by')."""
    c.saveState()
    _cerceve(c, x, y, w, h, sym)
    cx = x + w / 2
    ust = y + h - 0.1 * inch
    sh = 0.82 * inch
    O.sembol_ciz(c, sym, oran, cx, ust - 0.16 * inch - sh / 2, yukseklik=sh, genislik=1.8 * inch)
    by = ust - 0.16 * inch - sh - 0.2 * inch
    Z.altin_yazi(c, sym, ust_yazi, "Mont-SB", 7.6, cx, by, aralik=2.0)
    alt_y = y + 0.1 * inch + 0.24 * inch
    c.setFillColor(HexColor("#5A6380"))
    c.setFont("Mont-M", 7)
    c.setStrokeColor(O.CIZGI)
    c.setLineWidth(0.5)
    sol = x + 0.1 * inch + 0.25 * inch
    sag = x + w - 0.1 * inch - 0.25 * inch
    yar = (sag - sol) / 2
    for i, et in enumerate(["TO", "FROM"]):
        x0 = sol + i * (yar + 6)
        c.drawString(x0, alt_y, et)
        ew = O.pdfmetrics.stringWidth(et, "Mont-M", 7)
        c.line(x0 + ew + 4, alt_y - 1, x0 + yar - 6, alt_y - 1)
    ty_ust = by - 0.14 * inch
    ty_alt = alt_y + 0.2 * inch
    tw = w - 2 * 0.1 * inch - 0.62 * inch
    if metin is not None:
        boy, satirlar = O.sigdir(metin, "Corm-SB", tw, ty_ust - ty_alt, bas=18, min_boy=12, max_satir=3, satir_k=1.1,
                                 etiket="Z1 kupon")
        blok = len(satirlar) * boy * 1.1
        orta = (ty_ust + ty_alt) / 2
        O.satirlari_ciz(c, satirlar, "Corm-SB", boy, cx, orta + blok / 2, satir_k=1.1, renk=O.MUREKKEP)
    else:
        c.setFillColor(O.MUREKKEP)
        c.setFont("Corm-SBI", 15)
        c.drawCentredString(cx, ty_ust - 15, "This coupon is good for:" if varyant == "A" else "I promise you:")
        c.setStrokeColor(O.CIZGI)
        c.setLineWidth(0.6)
        y1 = ty_ust - 15 - 0.36 * inch
        y2 = y1 - 0.3 * inch
        c.line(sol + 4, y1, sag - 4, y1)
        if varyant == "A":
            c.line(sol + 4, y2, sag - 4, y2)
        else:
            c.setFillColor(HexColor("#5A6380"))
            c.setFont("Mont-M", 7)
            c.drawString(sol + 4, y2 + 1, "REDEEM BY")
            ew = O.pdfmetrics.stringWidth("REDEEM BY", "Mont-M", 7)
            c.line(sol + 4 + ew + 4, y2, sag - 4, y2)
        if alan_adi:
            Z.yazilabilir_alan(c, alan_adi, sol + 4, y1 + 1, sag - sol - 8, 0.3 * inch, boy=13)
    c.restoreState()


def ozel_kart(c, x, y, sym, oran, tur, gorunen, w=KP_W, h=KP_H):
    """Kitapcik kartlari: on kapak, arka kapak, 'belongs to', kurallar, joker kupon."""
    cx = x + w / 2
    c.saveState()
    if tur.startswith("on"):
        baslik = tur[3:] or "Love Coupons"
        _cerceve(c, x, y, w, h, sym, dolgu=O.LACIVERT)
        O.sembol_ciz(c, sym, oran, cx, y + h * 0.62, yukseklik=1.35 * inch, genislik=1.6 * inch)
        c.setFillColor(HexColor("#F3E7C8"))
        bb, satir = O.sigdir(baslik, "Corm-SB", w - 0.7 * inch, 0.62 * inch, bas=24, min_boy=17, max_satir=2,
                             etiket="Z1 kapak")
        O.satirlari_ciz(c, satir, "Corm-SB", bb, cx, y + h * 0.25 + bb * 0.82 + (len(satir) - 1) * bb * 1.12,
                        renk=HexColor("#F3E7C8"))
        alt = "LOVE COUPONS  ·  " + gorunen.upper() if tur != "on" else gorunen.upper()
        Z.altin_yazi(c, sym, alt, "Mont-SB", 6.4, cx, y + h * 0.13, aralik=1.5)
    elif tur == "arka":
        _cerceve(c, x, y, w, h, sym)
        O.sembol_ciz(c, sym, oran, cx, y + h * 0.56, yukseklik=1.0 * inch, genislik=1.2 * inch)
        c.setFillColor(O.MUREKKEP)
        c.setFont("Corm-SBI", 14)
        c.drawCentredString(cx, y + h * 0.27, "Made with love")
    elif tur == "sahip":
        _cerceve(c, x, y, w, h, sym)
        O.sembol_ciz(c, sym, oran, cx, y + h - 0.62 * inch, yukseklik=0.6 * inch, genislik=1.2 * inch)
        c.setFillColor(O.MUREKKEP)
        c.setFont("Corm-SBI", 15)
        c.drawCentredString(cx, y + h - 1.22 * inch, "This coupon book belongs to")
        c.setStrokeColor(O.CIZGI)
        c.setLineWidth(0.6)
        sol, sag = x + 0.4 * inch, x + w - 0.4 * inch
        c.line(sol, y + h - 1.6 * inch, sag, y + h - 1.6 * inch)
        c.setFillColor(HexColor("#5A6380"))
        c.setFont("Mont-M", 7)
        for i, et in enumerate(["WITH LOVE FROM", "DATE"]):
            yy = y + 0.85 * inch - i * 0.32 * inch
            c.drawString(sol, yy, et)
            ew = O.pdfmetrics.stringWidth(et, "Mont-M", 7)
            c.line(sol + ew + 5, yy - 1, sag, yy - 1)
    elif tur == "kural":
        _cerceve(c, x, y, w, h, sym)
        Z.altin_yazi(c, sym, "COUPON RULES", "Mont-SB", 8.5, cx, y + h - 0.5 * inch, aralik=2.2)
        yy = y + h - 0.85 * inch
        for i, k in enumerate(KURALLAR, 1):
            Z.altin_yazi(c, sym, str(i), "Mont-SB", 9, x + 0.55 * inch, yy, hiza="sol")
            c.setFillColor(O.MUREKKEP)
            c.setFont("Corm-SBI", 14)
            if O.pdfmetrics.stringWidth(k, "Corm-SBI", 14) > w - 0.8 * inch - 0.25 * inch:
                raise ValueError(f"kural karta sigmiyor: {k}")
            c.drawString(x + 0.8 * inch, yy, k)
            yy -= 0.37 * inch
    elif tur == "joker":
        kupon_ciz(c, x, y, sym, oran, "Good for anything you want", w, h, ust_yazi="WILD CARD")
    c.restoreState()


def izgara_konum(W, H):
    gw, gh = SUTUN * KP_W, SATIR * KP_H
    return (W - gw) / 2, (H - gh) / 2 - 0.12 * inch, gw, gh


def ust_not(c, sym, x0, y0, gw, gh, sag_yazi, metin="Cut along the dashed lines"):
    ust = y0 + gh + 0.3 * inch
    O.makas(c, x0, ust - 1)
    c.setFillColor(HexColor("#7A7A7A"))
    c.setFont("Mont-R", 8)
    c.drawString(x0 + 14, ust, metin)
    Z.altin_yazi(c, sym, sag_yazi.upper(), "Mont-SB", 7.6, x0 + gw, ust, hiza="sag", aralik=1.8)


def kupon_sayfasi(c, W, H, sym, oran, metinler, sag_yazi, varyant="A", alan_on=None):
    O.sayfa_zemin(c, W, H, Z.BEYAZ)
    x0, y0, gw, gh = izgara_konum(W, H)
    for i, m in enumerate(metinler):
        r, k = divmod(i, SUTUN)
        ad = f"{alan_on}_{i + 1}" if (alan_on and m is None) else None
        kupon_ciz(c, x0 + k * KP_W, y0 + gh - (r + 1) * KP_H, sym, oran, m, varyant=varyant, alan_adi=ad)
    O.kesim_izgarasi(c, x0, y0, SUTUN, SATIR, KP_W, KP_H)
    ust_not(c, sym, x0, y0, gw, gh, sag_yazi)


KAPAKLAR = ["on", "on:Happy Valentine's Day", "on:Happy Anniversary", "on:Happy Birthday", "on:Merry Christmas",
            "on:For the One I Love"]
EKSTRA = ["arka", "sahip", "kural", "joker", "joker", "joker"]


def kitap_sayfasi(c, W, H, sym, oran, gorunen, turler=EKSTRA, sag_yazi="Booklet extras"):
    O.sayfa_zemin(c, W, H, Z.BEYAZ)
    x0, y0, gw, gh = izgara_konum(W, H)
    for i, tur in enumerate(turler):
        r, k = divmod(i, SUTUN)
        ozel_kart(c, x0 + k * KP_W, y0 + gh - (r + 1) * KP_H, sym, oran, tur, gorunen)
    O.kesim_izgarasi(c, x0, y0, SUTUN, SATIR, KP_W, KP_H)
    ust_not(c, sym, x0, y0, gw, gh, sag_yazi)


def takip_sayfasi(c, W, H, sym, oran):
    xs, y, sh = Z.takip_sayfasi(c, W, H, sym, "Coupon tracker", "Keep track",
                                [("Coupon", 6.0), ("Used", 1.3), ("Date", 2.2)], 24)


def pdf_uret(cift, boyut_ad, yol, sira=None):
    W, H = O.SAYFALAR[boyut_ad]
    sym_b, sym_k, oran, _ = O.sembol_varliklari(cift)
    gorunen, ve = O.cift_ad(cift, sira)
    a, b = sira if sira else cift.split("_")
    oz = Z.cift_kuponlari(a, b, 6)
    tampon = io.BytesIO()
    c = canvas.Canvas(tampon, pagesize=(W, H), invariant=1)
    c.setTitle(f"Love Coupon Book - {gorunen}")
    c.setAuthor("AstroLoveArt")
    c.setSubject("Printable love coupon book")
    G1.kapak_sayfasi(c, W, H, sym_b, sym_k, oran, gorunen, "Love Coupons", "PRINTABLE COUPON BOOK")
    c.showPage()
    Z.icerik_sayfasi(c, W, H, sym_k, oran, "Your love coupon book", SAYFA_ADLARI, NASIL, NOTLAR)
    c.showPage()
    Z.burc_sayfasi(c, W, H, sym_b, oran, a, b, gorunen, Z.oge_cumle(a, b), "Coupons just for you two",
                   [_kisa(m) for m in oz],
                   ["All 6 are ready to cut out on page 7."])
    c.showPage()
    for i in range(3):
        kupon_sayfasi(c, W, H, sym_k, oran, KLASIK[i * 6:(i + 1) * 6], f"Classic coupons {i + 1}")
        c.showPage()
    kupon_sayfasi(c, W, H, sym_k, oran, oz, f"Just for {ve}")
    c.showPage()
    for i in range(BOS_SAYFA):
        kupon_sayfasi(c, W, H, sym_k, oran, [None] * 6, "Write your own", varyant="A" if i < 2 else "B",
                      alan_on=f"coupon{i + 1}")
        c.showPage()
    kitap_sayfasi(c, W, H, sym_k, oran, gorunen, KAPAKLAR, "Choose your cover")
    c.showPage()
    kitap_sayfasi(c, W, H, sym_k, oran, gorunen)
    c.showPage()
    G1.etiket_sayfasi(c, W, H, sym_k, oran, DATE_NIGHT, "Date night ideas", bas="DATE NIGHT")
    c.showPage()
    O.sayfa_zemin(c, W, H, Z.BEYAZ)
    Z.zarf_sablonu(c, W, H, sym_k, oran, 4.0 * inch, 3.4 * inch, yan=0.75 * inch, on_yazi=False,
                   ust=2.0 * inch, alt=2.3 * inch)
    c.showPage()
    takip_sayfasi(c, W, H, sym_k, oran)
    c.showPage()
    G1.tesekkur(c, W, H, sym_k, oran)
    c.showPage()
    c.save()
    return O.bayt_yaz(yol, tampon.getvalue())


def dosya_kok(cift, sira=None):
    _, ve = O.cift_ad(cift, sira)
    return "Love_Coupons_" + ve.replace(" and ", "_")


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
