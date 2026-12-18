# -*- coding: utf-8 -*-
"""G2 Ask kuponu kitapcigi (U2 pilot 18 Ara 2026; PDF icerigi Serdar goz kontrolunden gecti, DEGISTIRILMEZ).

Kullanim (once onbellek: python sembol_onbellek.py):
  python uret_g2.py PISCES_SCORPIO --cikti DIZIN              # tek cift: 2 PDF + ilan gorselleri (pypdfium2 gerekir)
  python uret_g2.py --hepsi --sadece-pdf --cikti DIZIN        # 78 cift, yalniz PDF
  python uret_g2.py --coklu-kapak --cikti DIZIN               # Any Sign Pair kapagi
Ice aktarma: uret(cift, cikti_dir) (any_sign_uretim adaptoru) ya da uret_teslim("Scorpio", "Pisces", klasor=...) -> [US Letter, A4].
"""
import os
import sys
import argparse
import io
import shutil
import tempfile

from reportlab.pdfgen import canvas
from reportlab.lib.units import inch
from reportlab.lib.colors import HexColor
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import g1g2_ortak as O  # noqa: E402

# Yaygin kalip ifadeler (rakip ilanlarda ortak, kisa)
KALIPLAR = [
    "Good for one breakfast in bed",
    "Good for one movie night, you pick the movie",
    "Good for one back massage",
    "Good for one home-cooked dinner",
    "Good for one date night",
    "Good for one hug, anytime",
    "Good for one day off from chores",
    "Good for winning one argument",
    "Good for one sleep-in morning",
    "Good for one long walk together",
    "Good for one dessert of your choice",
    "Good for one yes day",
]
BOS_SAYISI = 12

KP_W, KP_H = 3.6 * inch, 3.1 * inch
SUTUN, SATIR = 2, 3


def _cerceve(c, x, y, w, h, dolgu=O.KREM, cizgi=O.ALTIN):
    ic = 0.1 * inch
    c.setFillColor(dolgu)
    c.setStrokeColor(cizgi)
    c.setLineWidth(0.9)
    c.roundRect(x + ic, y + ic, w - 2 * ic, h - 2 * ic, 7, stroke=1, fill=1)
    c.setLineWidth(0.35)
    c.roundRect(x + ic + 3.5, y + ic + 3.5, w - 2 * ic - 7, h - 2 * ic - 7, 5, stroke=1, fill=0)


def kupon_ciz(c, x, y, sym, oran, metin=None, w=KP_W, h=KP_H):
    c.saveState()
    _cerceve(c, x, y, w, h)
    cx = x + w / 2
    ust = y + h - 0.1 * inch
    sh = 0.82 * inch
    O.sembol_ciz(c, sym, oran, cx, ust - 0.16 * inch - sh / 2, yukseklik=sh, genislik=1.8 * inch)
    by = ust - 0.16 * inch - sh - 0.2 * inch
    O.aralikli(c, "LOVE COUPON", "Mont-SB", 7.6, cx, by, aralik=2.0, renk=O.ALTIN)
    # alt satir: To / From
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
    # metin alani
    ty_ust = by - 0.14 * inch
    ty_alt = alt_y + 0.2 * inch
    tw = w - 2 * 0.1 * inch - 0.62 * inch
    if metin is not None:
        boy, satirlar = O.sigdir(metin, "Corm-SB", tw, ty_ust - ty_alt, bas=18, min_boy=12,
                                 max_satir=3, satir_k=1.1, etiket="G2 kupon")
        blok = len(satirlar) * boy * 1.1
        orta = (ty_ust + ty_alt) / 2
        O.satirlari_ciz(c, satirlar, "Corm-SB", boy, cx, orta + blok / 2, satir_k=1.1, renk=O.MUREKKEP)
    else:
        c.setFillColor(O.MUREKKEP)
        c.setFont("Corm-SBI", 15)
        c.drawCentredString(cx, ty_ust - 15, "This coupon is good for:")
        c.setStrokeColor(O.CIZGI)
        c.setLineWidth(0.6)
        for k in range(2):
            ly = ty_ust - 15 - 0.36 * inch - k * 0.3 * inch
            c.line(sol + 4, ly, sag - 4, ly)
    c.restoreState()


def kitap_kapak_ciz(c, x, y, sym, oran, gorunen, w=KP_W, h=KP_H):
    """Kitapcik on kapagi (lacivert) - kuponlarla ayni boy."""
    c.saveState()
    _cerceve(c, x, y, w, h, dolgu=O.LACIVERT, cizgi=O.ALTIN_ACIK)
    cx = x + w / 2
    O.sembol_ciz(c, sym, oran, cx, y + h * 0.62, yukseklik=1.35 * inch, genislik=1.6 * inch)
    c.setFillColor(HexColor("#F3E7C8"))
    c.setFont("Corm-SB", 24)
    c.drawCentredString(cx, y + h * 0.25, "Love Coupons")
    O.aralikli(c, gorunen.upper(), "Mont-M", 6.8, cx, y + h * 0.16, aralik=1.8, renk=O.ALTIN_ACIK)
    c.restoreState()


def kitap_arka_ciz(c, x, y, sym, oran, w=KP_W, h=KP_H):
    c.saveState()
    _cerceve(c, x, y, w, h)
    cx = x + w / 2
    O.sembol_ciz(c, sym, oran, cx, y + h * 0.56, yukseklik=1.0 * inch, genislik=1.2 * inch)
    c.setFillColor(O.MUREKKEP)
    c.setFont("Corm-SBI", 14)
    c.drawCentredString(cx, y + h * 0.27, "Made with love")
    c.restoreState()


def izgara_konum(W, H):
    gw, gh = SUTUN * KP_W, SATIR * KP_H
    x0 = (W - gw) / 2
    y0 = (H - gh) / 2 - 0.1 * inch
    return x0, y0, gw, gh


def ust_not(c, x0, y0, gh, metin="Cut along the dashed lines"):
    ust = y0 + gh + 0.3 * inch
    O.makas(c, x0, ust - 1)
    c.setFillColor(HexColor("#7A7A7A"))
    c.setFont("Mont-R", 8)
    c.drawString(x0 + 14, ust, metin)


def kupon_sayfasi(c, W, H, sym, oran, metinler):
    O.sayfa_zemin(c, W, H, HexColor("#FFFFFF"))
    x0, y0, gw, gh = izgara_konum(W, H)
    for i, m in enumerate(metinler):
        r, k = divmod(i, SUTUN)
        kupon_ciz(c, x0 + k * KP_W, y0 + gh - (r + 1) * KP_H, sym, oran, m)
    O.kesim_izgarasi(c, x0, y0, SUTUN, SATIR, KP_W, KP_H)
    ust_not(c, x0, y0, gh)


def kitap_sayfasi(c, W, H, sym, oran, gorunen):
    O.sayfa_zemin(c, W, H, HexColor("#FFFFFF"))
    x0, y0, gw, gh = izgara_konum(W, H)
    yy = y0 + gh - KP_H
    kitap_kapak_ciz(c, x0, yy, sym, oran, gorunen)
    kitap_arka_ciz(c, x0 + KP_W, yy, sym, oran)
    O.kesim_izgarasi(c, x0, yy, 2, 1, KP_W, KP_H)
    ust_not(c, x0, y0, gh, "Booklet front and back cover. Cut along the dashed lines")


NASIL = [
    "Print the file at 100% (\"Actual size\") on US Letter or A4 paper. Use the file that matches your paper.",
    "Cut out the coupons and the booklet covers along the dashed lines.",
    "Write your own ideas on the blank coupons, and add names on the To and From lines.",
    "Stack the coupons between the front and back covers.",
    "Staple the stack on the left side, or punch a hole in the corner and tie it with a ribbon.",
    "Give the booklet to your love. They can use one coupon at a time.",
]
NOTLAR = [
    "Tip: thick paper or card stock works best for the coupons.",
    "You do not need to print the cover page. Colors can look a little different on screen and on paper.",
    "For personal use only. This is a printable digital file; nothing will be shipped.",
]


def pdf_uret(cift, boyut_ad, yol, sira=None):
    W, H = O.SAYFALAR[boyut_ad]
    sym_b, sym_k, oran, _ = O.sembol_varliklari(cift)
    gorunen, _ = O.cift_ad(cift, sira)
    # invariant=1: sabit tarih/kimlik -> ayni girdi ayni bayt (deterministik)
    tampon = io.BytesIO()               # once bellege, sonra atomik yazim (yarim PDF dosyasi kalmaz)
    c = canvas.Canvas(tampon, pagesize=(W, H), invariant=1)
    c.setTitle(f"Love Coupon Book - {gorunen}")
    c.setAuthor("AstroLoveArt")
    c.setSubject("Printable love coupons")
    O.kapak_sayfasi(c, W, H, sym_b, oran, "Love Coupons", "Printable coupon book", gorunen)
    c.showPage()
    O.nasil_sayfasi(c, W, H, sym_k, oran, "How to use", NASIL, NOTLAR)
    c.showPage()
    kupon_sayfasi(c, W, H, sym_k, oran, KALIPLAR[:6])
    c.showPage()
    kupon_sayfasi(c, W, H, sym_k, oran, KALIPLAR[6:])
    c.showPage()
    kupon_sayfasi(c, W, H, sym_k, oran, [None] * 6)
    c.showPage()
    kupon_sayfasi(c, W, H, sym_k, oran, [None] * (BOS_SAYISI - 6))
    c.showPage()
    kitap_sayfasi(c, W, H, sym_k, oran, gorunen)
    c.showPage()
    O.tesekkur_sayfasi(c, W, H, sym_k, oran)
    c.showPage()
    c.save()
    veri = tampon.getvalue()
    return O.bayt_yaz(yol, veri)


def dosya_kok(cift, sira=None):
    _, ve = O.cift_ad(cift, sira)
    return "Love_Coupons_" + ve.replace(" and ", "_")


KAPAK_SECIM = [KALIPLAR[0], KALIPLAR[1], KALIPLAR[4], None, KALIPLAR[2], KALIPLAR[11]]
COKLU_CIFT = ["PISCES_SCORPIO", "ARIES_LEO", "TAURUS_VIRGO", "GEMINI_LIBRA", "CANCER_CAPRICORN", "AQUARIUS_SAGITTARIUS"]


def kapak_gorseli(ciftler, yol):
    """KAPAK: lacivert masa, kesilmis 6 kupon (yazisiz, cercevesiz). ciftler: 6 cift anahtari."""
    on = tempfile.mkdtemp(prefix="G2_kapak_")  # tek parca ara PDF'leri (ilan gorseli icin)
    kup = []
    for i, (cf, m) in enumerate(zip(ciftler, KAPAK_SECIM)):
        _, sym_k, oran, _ = O.sembol_varliklari(cf)
        p = O.tek_parca_pdf(os.path.join(on, f"kp_{cf}_{i}.pdf"), KP_W, KP_H,
                            lambda c, x, y, m=m, sym_k=sym_k, oran=oran: kupon_ciz(c, x, y, sym_k, oran, m))
        im = O.pdf_sayfa_render(p, dpi=400)[0]
        kp = int(0.07 * 400)
        im = im.crop((kp, kp, im.width - kp, im.height - kp))
        kup.append(O.yuvarlak_maske(im, 12))
    shutil.rmtree(on, ignore_errors=True)
    S = 3000
    Z = O.doku_zemin((S, S), O.LACIVERT_PIL, genlik=4)
    kw = 1160
    yer = [(170, 45, -2.2), (1660, 85, 1.8), (205, 1010, 1.4), (1625, 1035, -1.6), (150, 1975, -1.2), (1670, 1960, 2.0)]
    for (x, y, a), k in zip(yer, kup):
        e = k.resize((kw, int(kw * k.height / k.width)), Image.LANCZOS)
        O.golge_yapistir(Z, e, x, y, aci=a, golge=26, ofset=(16, 26), opak=160)
    return O.jpeg_kaydet(Z, yol)


def ilan_gorselleri(cift, klasor, pdf_letter):
    yol = [kapak_gorseli([cift] * 6, os.path.join(klasor, "01_kapak.jpg"))]
    s = O.pdf_sayfa_render(pdf_letter, dpi=200)
    yol.append(O.jpeg_kaydet(O.sayfa_onizleme([s[2]]), os.path.join(klasor, "02_kuponlar_1.jpg")))
    yol.append(O.jpeg_kaydet(O.sayfa_onizleme([s[3]]), os.path.join(klasor, "03_kuponlar_2.jpg")))
    yol.append(O.jpeg_kaydet(O.sayfa_onizleme([s[4], s[6]]), os.path.join(klasor, "04_bos_kupon_kitapcik.jpg")))
    yol.append(O.jpeg_kaydet(O.izgara_onizleme(s, 4, zemin=(233, 228, 218)), os.path.join(klasor, "05_tum_sayfalar.jpg")))
    return yol


def uret(cift, cikti_dir):
    """any_sign_uretim adaptor arayuzu: cift (ornek 'PISCES_SCORPIO') -> [US Letter PDF, A4 PDF] cikti_dir icinde."""
    return uret_teslim(cift, klasor=cikti_dir)


def uret_teslim(burc1, burc2=None, klasor=None):
    """Ice aktarilabilir uretim fonksiyonu: bir ciftin teslim dosyalarini (US Letter + A4 PDF) uretir.
    burc1/burc2: 'PISCES_SCORPIO' ya da ('Scorpio', 'Pisces'); gorunen sira alicinin yazdigi siradir.
    Donus: [letter_pdf_yolu, a4_pdf_yolu]. Ayni girdi her seferinde ayni dosyayi verir."""
    O.surum_kontrol()
    cift, sira = O.cift_coz(burc1, burc2)
    if klasor is None:
        raise ValueError("klasor (cikti dizini) verilmeli")
    O.sembol_varliklari(cift)          # onbellek / cift / sha once: eksikse font uretimine (ilk sefer ~80 sn) girmeden hata
    O.fontlari_hazirla()
    os.makedirs(klasor, exist_ok=True)
    kok = dosya_kok(cift, sira)
    pl = pdf_uret(cift, "Letter", os.path.join(klasor, kok + "_US_Letter.pdf"), sira)
    pa = pdf_uret(cift, "A4", os.path.join(klasor, kok + "_A4.pdf"), sira)
    return [pl, pa]


def calistir(cift, cikti, sadece_pdf=False):
    cift, _ = O.cift_coz(cift)
    klasor = os.path.join(cikti, f"G2_{cift}")
    pl, pa = uret_teslim(cift, klasor=klasor)
    print(f"{cift}: {os.path.basename(pl)} {O.mb(pl):.2f} MB | {os.path.basename(pa)} {O.mb(pa):.2f} MB")
    if not sadece_pdf:
        for g in ilan_gorselleri(cift, klasor, pl):
            im = Image.open(g)
            print(f"  {os.path.basename(g)} {im.size} {O.mb(g):.2f} MB")
    return pl, pa


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("cift", nargs="?", default="PISCES_SCORPIO")
    ap.add_argument("--cikti", required=True, help="cikti kok dizini (<cikti>/G2_<CIFT>/)")
    ap.add_argument("--hepsi", action="store_true", help="78 cift (onbellekte olmayan cift hata verir)")
    ap.add_argument("--sadece-pdf", action="store_true")
    ap.add_argument("--coklu-kapak", action="store_true", help="Any Sign Pair ilani icin 6 farkli ciftli kapak")
    a = ap.parse_args()
    if a.coklu_kapak:
        O.fontlari_hazirla()
        k = os.path.join(a.cikti, "G2_ANY_PAIR")
        os.makedirs(k, exist_ok=True)
        print(kapak_gorseli(COKLU_CIFT, os.path.join(k, "01_kapak_any_pair.jpg")))
        sys.exit(0)
    hata = 0
    for cf in (O.cift_listesi() if a.hepsi else [a.cift]):
        try:
            calistir(cf, a.cikti, a.sadece_pdf)
        except (ValueError, O.OnbellekHatasi) as e:
            hata += 1
            print(f"HATA {cf}: {e}")
    sys.exit(1 if hata else 0)
