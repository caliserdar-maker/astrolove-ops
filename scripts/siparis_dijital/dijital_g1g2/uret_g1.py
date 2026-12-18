# -*- coding: utf-8 -*-
"""G1 Open When mektup seti (U2 pilot 18 Ara 2026; PDF icerigi Serdar goz kontrolunden gecti, DEGISTIRILMEZ).

Kullanim (once onbellek: python sembol_onbellek.py):
  python uret_g1.py PISCES_SCORPIO --cikti DIZIN              # tek cift: 2 PDF + ilan gorselleri (pypdfium2 gerekir)
  python uret_g1.py --hepsi --sadece-pdf --cikti DIZIN        # 78 cift, yalniz PDF
  python uret_g1.py --coklu-kapak --cikti DIZIN               # Any Sign Pair kapagi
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

# Yaygin kalip ifadeler (rakip ilanlarda ortak, kisa). "Open when" basligi ayri yazilir.
KALIPLAR = [
    "you miss me",
    "you can't sleep",
    "it's our anniversary",
    "you need a laugh",
    "you're feeling sad",
    "you're stressed",
    "you need a hug",
    "it's your birthday",
    "we just had a fight",
    "you feel lonely",
    "you need motivation",
    "you want to know how much I love you",
]
BOS_SAYISI = 12

ET_W, ET_H = 3.5 * inch, 1.5 * inch
SUTUN, SATIR = 2, 6


def etiket_ciz(c, x, y, sym, oran, metin=None, w=ET_W, h=ET_H):
    ic = 0.09 * inch
    c.saveState()
    c.setFillColor(O.KREM)
    c.setStrokeColor(O.ALTIN)
    c.setLineWidth(0.9)
    c.roundRect(x + ic, y + ic, w - 2 * ic, h - 2 * ic, 6, stroke=1, fill=1)
    c.setLineWidth(0.35)
    c.roundRect(x + ic + 3, y + ic + 3, w - 2 * ic - 6, h - 2 * ic - 6, 4, stroke=1, fill=0)
    # sembol (sol)
    sh = 0.92 * inch
    # genis/yassi semboller (ornek Aquarius+Aquarius) icin daha genis sembol alani
    sw = min(sh * oran, (1.0 if oran <= 1.2 else 1.3) * inch)
    sh = sw / oran
    sx = x + ic + 0.13 * inch
    O.sembol_ciz(c, sym, oran, sx + sw / 2, y + h / 2, yukseklik=sh, genislik=sw)
    # ayirici ince cizgi
    ax = sx + sw + 0.12 * inch
    c.setStrokeColor(O.CIZGI)
    c.setLineWidth(0.5)
    c.line(ax, y + h * 0.24, ax, y + h * 0.76)
    # metin alani
    tx0 = ax + 0.12 * inch
    tx1 = x + w - ic - 0.14 * inch
    tw = tx1 - tx0
    cx = (tx0 + tx1) / 2
    bas_boy = 7.6
    if metin is not None:
        boy, satirlar = O.sigdir(metin, "Corm-SBI", tw, 0.78 * inch, bas=18, min_boy=11,
                                 max_satir=3, etiket="G1 etiket")
        blok = bas_boy + 6 + len(satirlar) * boy * 1.12 - boy * 0.25
        ust = y + h / 2 + blok / 2
        O.aralikli(c, "OPEN WHEN", "Mont-SB", bas_boy, cx, ust - bas_boy * 0.8, aralik=1.9, renk=O.ALTIN)
        O.satirlari_ciz(c, satirlar, "Corm-SBI", boy, cx, ust - bas_boy - 6, renk=O.MUREKKEP)
    else:
        ust = y + h / 2 + 0.36 * inch
        O.aralikli(c, "OPEN WHEN", "Mont-SB", bas_boy, cx, ust - bas_boy * 0.8, aralik=1.9, renk=O.ALTIN)
        c.setStrokeColor(O.CIZGI)
        c.setLineWidth(0.6)
        for k in range(2):
            ly = ust - 0.34 * inch - k * 0.3 * inch
            c.line(tx0 + 2, ly, tx1 - 2, ly)
    c.restoreState()


def etiket_sayfasi(c, W, H, sym, oran, metinler):
    O.sayfa_zemin(c, W, H, HexColor("#FFFFFF"))
    gw, gh = SUTUN * ET_W, SATIR * ET_H
    x0 = (W - gw) / 2
    y0 = (H - gh) / 2 - 0.1 * inch
    for i, m in enumerate(metinler):
        r, k = divmod(i, SUTUN)
        etiket_ciz(c, x0 + k * ET_W, y0 + gh - (r + 1) * ET_H, sym, oran, m)
    O.kesim_izgarasi(c, x0, y0, SUTUN, SATIR, ET_W, ET_H)
    ust = y0 + gh + 0.3 * inch
    O.makas(c, x0, ust - 1)
    c.setFillColor(HexColor("#7A7A7A"))
    c.setFont("Mont-R", 8)
    c.drawString(x0 + 14, ust, "Cut along the dashed lines")


def mektup_sayfasi(c, W, H, sym, oran, tasarim):
    O.sayfa_zemin(c, W, H, HexColor("#FFFFFF"))
    kx = 0.95 * inch
    ust = H - 0.75 * inch
    O.sembol_ciz(c, sym, oran, W / 2, ust - 0.42 * inch, yukseklik=0.84 * inch)
    y = ust - 1.12 * inch
    c.setStrokeColor(O.ALTIN)
    c.setLineWidth(0.7)
    c.line(W / 2 - 0.55 * inch, y, W / 2 + 0.55 * inch, y)
    aralik = 0.36 * inch
    alt = 0.95 * inch
    c.setStrokeColor(O.CIZGI)
    c.setLineWidth(0.5)
    if tasarim == "A":
        y -= 0.62 * inch
        while y >= alt:
            c.line(kx, y, W - kx, y)
            y -= aralik
    else:
        y -= 0.62 * inch
        c.setFillColor(O.ALTIN)
        tw = O.pdfmetrics.stringWidth("OPEN WHEN", "Mont-SB", 9) + 1.9 * 8
        t = c.beginText()
        t.setTextOrigin(kx, y + 3)
        t.setFont("Mont-SB", 9)
        t.setCharSpace(1.9)
        t.textOut("OPEN WHEN")
        t.setCharSpace(0)
        c.drawText(t)
        c.setStrokeColor(O.CIZGI)
        c.line(kx + tw + 8, y, W - kx, y)
        y -= aralik * 1.5
        son = alt + aralik * 1.0
        while y >= son:
            c.line(kx, y, W - kx, y)
            y -= aralik
        # imza satiri
        c.setFillColor(O.MUREKKEP)
        c.setFont("Corm-SBI", 15)
        iy = alt + 0.05 * inch
        c.drawString(W / 2 + 0.2 * inch, iy, "With love,")
        lw = O.pdfmetrics.stringWidth("With love,", "Corm-SBI", 15)
        c.line(W / 2 + 0.2 * inch + lw + 6, iy - 1, W - kx, iy - 1)


NASIL = [
    "Print the file at 100% (\"Actual size\") on US Letter or A4 paper. Use the file that matches your paper.",
    "Cut out the envelope labels along the dashed lines.",
    "Write your own \"open when\" moments on the blank labels.",
    "Print as many letter pages as you need and write one letter for each label.",
    "Fold each letter, put it in an envelope and glue or tape the matching label on the front.",
    "Tie the envelopes with a ribbon or put them in a box, and give the set to your love.",
]
NOTLAR = [
    "Tip: thick paper or card stock works best for the labels. You can also print the labels on full-sheet sticker paper.",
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
    c.setTitle(f"Open When Letters - {gorunen}")
    c.setAuthor("AstroLoveArt")
    c.setSubject("Printable Open When envelope labels and letter pages")
    O.kapak_sayfasi(c, W, H, sym_b, oran, "Open When Letters", "Printable envelope labels", gorunen)
    c.showPage()
    O.nasil_sayfasi(c, W, H, sym_k, oran, "How to use", NASIL, NOTLAR)
    c.showPage()
    etiket_sayfasi(c, W, H, sym_k, oran, KALIPLAR)
    c.showPage()
    etiket_sayfasi(c, W, H, sym_k, oran, [None] * BOS_SAYISI)
    c.showPage()
    mektup_sayfasi(c, W, H, sym_k, oran, "A")
    c.showPage()
    mektup_sayfasi(c, W, H, sym_k, oran, "B")
    c.showPage()
    O.tesekkur_sayfasi(c, W, H, sym_k, oran)
    c.showPage()
    c.save()
    veri = tampon.getvalue()
    return O.bayt_yaz(yol, veri)


def dosya_kok(cift, sira=None):
    _, ve = O.cift_ad(cift, sira)
    return "OpenWhen_Letters_" + ve.replace(" and ", "_")


KAPAK_SECIM = ["you miss me", "you can't sleep", "it's our anniversary", None, "you need a hug", "you need a laugh"]
# "Any Sign Pair" ilani icin onerilen notr kapak: 6 farkli cift (her zarfta baska sembol)
COKLU_CIFT = ["PISCES_SCORPIO", "ARIES_LEO", "TAURUS_VIRGO", "GEMINI_LIBRA", "CANCER_CAPRICORN", "AQUARIUS_SAGITTARIUS"]


def kapak_gorseli(ciftler, yol):
    """KAPAK: lacivert masa, 6 kraft zarf, uzerlerinde basili etiketler (yazisiz, cercevesiz).
    ciftler: 6 cift anahtari (tek cift ilani icin ayni cift 6 kez)."""
    on = tempfile.mkdtemp(prefix="G1_kapak_")  # tek parca ara PDF'leri (ilan gorseli icin)
    etiket_im = []
    for i, (cf, m) in enumerate(zip(ciftler, KAPAK_SECIM)):
        _, sym_k, oran, _ = O.sembol_varliklari(cf)
        p = O.tek_parca_pdf(os.path.join(on, f"et_{cf}_{i}.pdf"), ET_W, ET_H,
                            lambda c, x, y, m=m, sym_k=sym_k, oran=oran: etiket_ciz(c, x, y, sym_k, oran, m))
        im = O.pdf_sayfa_render(p, dpi=420)[0]
        kp = int(0.06 * 420)  # kesim payi: etiket kesilmis gibi
        im = im.crop((kp, kp, im.width - kp, im.height - kp))
        etiket_im.append(O.yuvarlak_maske(im, 10))
    shutil.rmtree(on, ignore_errors=True)
    S = 3000
    Z = O.doku_zemin((S, S), O.LACIVERT_PIL, genlik=4)
    zw, zh = 1430, 990
    yer = [(40, 45, -2.0), (1520, 95, 1.6), (85, 1010, 1.2), (1500, 1040, -1.4), (35, 1975, -1.0), (1535, 1990, 2.0)]
    for (x, y, a), et in zip(yer, etiket_im):
        zf = O.zarf(zw, zh)
        ew = int(zw * 0.78)
        e = et.resize((ew, int(ew * et.height / et.width)), Image.LANCZOS)
        zf.alpha_composite(e, ((zw - e.width) // 2, int(zh * 0.60 - e.height / 2)))
        O.golge_yapistir(Z, zf, x, y, aci=a, golge=26, ofset=(16, 26), opak=150)
    return O.jpeg_kaydet(Z, yol)


def ilan_gorselleri(cift, klasor, pdf_letter):
    yol = [kapak_gorseli([cift] * 6, os.path.join(klasor, "01_kapak.jpg"))]
    # 2-5 sayfa onizlemeleri (Letter render)
    s = O.pdf_sayfa_render(pdf_letter, dpi=200)
    yol.append(O.jpeg_kaydet(O.sayfa_onizleme([s[2]]), os.path.join(klasor, "02_etiketler.jpg")))
    yol.append(O.jpeg_kaydet(O.sayfa_onizleme([s[3], s[4]]), os.path.join(klasor, "03_bos_etiket_mektup.jpg")))
    yol.append(O.jpeg_kaydet(O.sayfa_onizleme([s[4], s[5]]), os.path.join(klasor, "04_mektup_sayfalari.jpg")))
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
    klasor = os.path.join(cikti, f"G1_{cift}")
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
    ap.add_argument("--cikti", required=True, help="cikti kok dizini (<cikti>/G1_<CIFT>/)")
    ap.add_argument("--hepsi", action="store_true", help="78 cift (onbellekte olmayan cift hata verir)")
    ap.add_argument("--sadece-pdf", action="store_true")
    ap.add_argument("--coklu-kapak", action="store_true", help="Any Sign Pair ilani icin 6 farkli ciftli kapak")
    a = ap.parse_args()
    if a.coklu_kapak:
        O.fontlari_hazirla()
        k = os.path.join(a.cikti, "G1_ANY_PAIR")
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
