# -*- coding: utf-8 -*-
"""v6 ortak sayfa ogeleri: burc isareti (lacivert vektor), bagli isim alanlari, baslik, cerceveli kart izgarasi,
kitapcik (Our Zodiac Story, G1 ve G2 ortak), kutu / zarf / cuzdan sablonlari, takip cizelgesi.
Altin kurali (K9): yeni sayfa tiplerinde altin yalniz 10 pt ve ustu baslikta (Z.altin_yazi) ve 0.5 pt ve ustu cercevede /
cizgide; notlar, kartlar ve kucuk isaretler lacivert. Tum yazi kutulari sigdir() ile olculur: sigmazsa en az 10 pt'ye
(lacivert govde yazisinda 9 pt) kadar kuculur, daha da sigmazsa HATA (K4)."""
import json
import math
import os

from reportlab.lib.colors import HexColor
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics

import g1g2_ortak as O
import zengin_ortak as Z

KOK = os.path.dirname(os.path.abspath(__file__))
LAC = O.LACIVERT
MUR = O.MUREKKEP
GRI = Z.YAZI_GRI
SATIR = Z.SATIR_CIZGI
KREM = O.KREM
_GLIF = json.load(open(os.path.join(KOK, "burc_isaret.json"), encoding="utf-8"))

ALAN_AD = {"to": "to_name", "from": "from_name"}
ALAN_IPUCU = {"to": "Type the name of the person receiving this gift. It fills in everywhere.",
              "from": "Type your name. It fills in everywhere."}
ALAN_KAYIT = []          # (sayfa, ad, x, y, w, h, boy): K7 testi icin


# ---------------------------------------------------------------- burc isareti
def isaret_ciz(c, burc, cx, cy, boy, renk=None):
    """Burc isaretini (DejaVu Sans glif konturu, vektor; font gomulmez) en buyuk boyutu boy pt olacak sekilde, (cx, cy)
    merkezli, lacivert cizer. TrueType qCurveTo ikinci derece egrileri kubik egriye cevrilir (zimni orta noktalarla)."""
    g = _GLIF["glif"][burc]
    x0, y0, x1, y1 = g["bbox"]
    s = boy / max(x1 - x0, y1 - y0)
    gw, gh = (x1 - x0) * s, (y1 - y0) * s
    ox, oy = cx - gw / 2 - x0 * s, cy - gh / 2 - y0 * s
    p = c.beginPath()
    cur = bas = (0.0, 0.0)
    for op, pts in g["yol"]:
        P = [(ox + x * s, oy + y * s) for x, y in pts]
        if op == "moveTo":
            p.moveTo(*P[0])
            cur = bas = P[0]
        elif op == "lineTo":
            p.lineTo(*P[0])
            cur = P[0]
        elif op == "qCurveTo":
            ctrl, hedef = P[:-1], P[-1]
            for i, q in enumerate(ctrl):
                nxt = ((q[0] + ctrl[i + 1][0]) / 2, (q[1] + ctrl[i + 1][1]) / 2) if i < len(ctrl) - 1 else hedef
                c1 = (cur[0] + 2 / 3 * (q[0] - cur[0]), cur[1] + 2 / 3 * (q[1] - cur[1]))
                c2 = (nxt[0] + 2 / 3 * (q[0] - nxt[0]), nxt[1] + 2 / 3 * (q[1] - nxt[1]))
                p.curveTo(c1[0], c1[1], c2[0], c2[1], nxt[0], nxt[1])
                cur = nxt
        elif op == "curveTo":
            p.curveTo(*P[0], *P[1], *P[2])
            cur = P[2]
        elif op == "closePath":
            p.close()
            cur = bas
    c.saveState()
    c.setFillColor(renk or LAC)
    c.drawPath(p, stroke=0, fill=1, fillMode=0)
    c.restoreState()


def isaret_cifti(c, a, b, cx, cy, boy, ara, renk=None):
    """Iki isaret yan yana (merkezler arasi ara)."""
    isaret_ciz(c, a, cx - ara / 2, cy, boy, renk)
    isaret_ciz(c, b, cx + ara / 2, cy, boy, renk)


# ---------------------------------------------------------------- alanlar
def isim_alani(c, tur, x, y, w, h=None, boy=12):
    """Bagli isim alani (to / from): ayni ad tum dosyada tek alana baglanir (uretim sonrasi bagla()).
    Lacivert serif (Times-Italic), en az 10 pt; altinda elle yazma cizgisi."""
    if boy < 10:
        raise ValueError("isim alani 10 pt altinda olamaz")
    h = h or boy * 1.55
    c.saveState()
    c.setStrokeColor(SATIR)
    c.setLineWidth(0.6)
    c.line(x, y, x + w, y)
    c.restoreState()
    c.acroForm.textfield(name=ALAN_AD[tur], x=x, y=y + 1, width=w, height=h, borderWidth=0, borderStyle="solid",
                         fillColor=None, borderColor=None, textColor=MUR, forceBorder=False, fontName="Times-Italic",
                         fontSize=boy, tooltip=ALAN_IPUCU[tur])
    ALAN_KAYIT.append((c.getPageNumber(), ALAN_AD[tur], x, y + 1, w, h, boy))


def etiketli_alan(c, etiket, tur, x, y, w, boy=12, font="Corm-SBI", eboy=14):
    """'With love,' + alan: etiket metni sonra alan cizgisi."""
    c.setFillColor(MUR)
    c.setFont(font, eboy)
    c.drawString(x, y, etiket)
    ew = pdfmetrics.stringWidth(etiket, font, eboy) + 6
    isim_alani(c, tur, x + ew, y - 1, w - ew, boy=boy)


def bos_alan(c, ad, x, y, w, h, boy=12, cok_satir=False):
    """Benzersiz (bagli olmayan) yazilabilir alan."""
    c.acroForm.textfield(name=ad, x=x, y=y, width=w, height=h, borderWidth=0, borderStyle="solid", fillColor=None,
                         borderColor=None, textColor=MUR, forceBorder=False, fontName="Times-Italic", fontSize=boy,
                         fieldFlags="multiline" if cok_satir else "", tooltip="Type here")


# ---------------------------------------------------------------- yazi
def sigdir(metin, font, maxw, maxh, bas, min_boy, satir_k=1.3, max_satir=99, hiza="sol", etiket=""):
    """En buyuk boy; sigmazsa ValueError (K4). En kucuk boy KUCUK_MIN (8 pt, DI-49)."""
    min_boy = max(min_boy, KUCUK_MIN)
    boy = bas
    while boy >= min_boy - 1e-6:
        s = Z.satirla(metin, font, boy, maxw, hiza, yetim_yok=(hiza != "orta"))
        if len(s) <= max_satir and len(s) * boy * satir_k <= maxh and all(
                pdfmetrics.stringWidth(x, font, boy) <= maxw + 0.01 for x in s):
            O.OLCUM.append((etiket, metin[:40], round(boy, 2), len(s)))
            return boy, s
        boy -= 0.25
    raise ValueError(f"metin sigmadi ({etiket}): {metin[:60]!r}")


def ciz_satirlar(c, satirlar, font, boy, x, y, satir_k=1.3, hiza="sol", renk=None):
    c.setFillColor(renk or MUR)
    c.setFont(font, boy)
    for s in satirlar:
        if hiza == "orta":
            c.drawCentredString(x, y, s)
        elif hiza == "sag":
            c.drawRightString(x, y, s)
        else:
            c.drawString(x, y, s)
        y -= boy * satir_k
    return y


KUCUK_MIN = 8.0     # Merkez karari 19 Ara (KARARLAR_20261219_22 madde 3): en kucuk yazi 8 pt; tasarsa metin kisalir


SIGMAYAN = []       # SIG_TOPLA=1 iken sigmayan metinler toplanir (teshis); normalde ValueError


def sigan_boy(metin, font, bas, maxw, etiket=""):
    """bas'tan KUCUK_MIN'e kadar 0.1 adimla kuculterek sigan boy; KUCUK_MIN'de de sigmazsa ValueError (metin kisalir)."""
    b = bas
    while pdfmetrics.stringWidth(metin, font, b) > maxw and b > KUCUK_MIN:
        b = max(KUCUK_MIN, round(b - 0.1, 2))
    if pdfmetrics.stringWidth(metin, font, b) > maxw:
        if os.environ.get("SIG_TOPLA"):
            SIGMAYAN.append((etiket, metin, round(pdfmetrics.stringWidth(metin, font, KUCUK_MIN) - maxw, 1)))
        else:
            raise ValueError(f"{etiket} sigmadi (8 pt): {metin}")
    return b


def kucuk(c, metin, x, y, boy=8.0, hiza="sol", renk=None, font="Mont-R"):
    boy = max(boy, KUCUK_MIN)
    c.setFillColor(renk or GRI)
    c.setFont(font, boy)
    (c.drawCentredString if hiza == "orta" else c.drawRightString if hiza == "sag" else c.drawString)(x, y, metin)


class _TabanKanvas:
    """Onayli sablon cizimlerinde (zengin_ortak) en kucuk yazi tabani: setFont boyu KUCUK_MIN altina inmez."""
    def __init__(self, c):
        self._c = c

    def __getattr__(self, ad):
        return getattr(self._c, ad)

    def setFont(self, ad, boy, leading=None):
        return self._c.setFont(ad, max(boy, KUCUK_MIN), leading)


ZARF_KAYIT = []      # (sayfa_w, sayfa_h, icerik_adi, icerik_w, icerik_h, zarf_ic_w, zarf_ic_h) pt; ZARF kapisi (DI-13)


def zarf_sablonu(c, *a, icerik=None, **k):
    """Z.zarf_sablonu, 'glue' notu 6.5 yerine 8 pt (DI-49; onayli modul degismez). icerik=(ad, w, h) pt: zarfa girecek
    katli kagit / kart; cizilen zarf onu olcusuyle ZARF_KAYIT'a yazilir (kapi: her yonde >= 5 mm bosluk)."""
    r = Z.zarf_sablonu(_TabanKanvas(c), *a, **k)
    if icerik:
        ZARF_KAYIT.append((round(c._pagesize[0], 2), round(c._pagesize[1], 2), icerik[0], icerik[1], icerik[2], r[2], r[3]))
    return r


def bolum_yazi(c, sym, metin, font, boy, x, y, hiza="orta", aralik=0.0, koyu_zemin=False, aci=90):
    """Bolum basligi / kucuk baslik: LACIVERT (koyu zeminde krem). Altin yazi j kapisinda 10-12 pt harf aralikli
    basliklarda golge tonu dE00 > 3 verdi (18 Ara pilot olcumu); Merkez karari 18 Ara B-3 geregi kapi gevsetilmez,
    oge lacivert olur. Altin yalniz cerceve, cizgi ve capraz gecisli rakamlarda (Z.RAKAM_PT) kalir."""
    return Z.duz_yazi(c, metin, font, boy, x, y, hiza, aralik, Z.KOYU_ZEMIN_YAZI if koyu_zemin else LAC)


def sayfa_basligi(c, W, H, sym, metin, ust=None, boy=26, y=None):
    """Altin ust yazi (10 pt alti: lacivert) + lacivert baslik + altin ince cizgi (0.7 pt)."""
    y = H - 1.05 * inch if y is None else y
    Z.baslik(c, W, y, sym, metin, ust_yazi=ust, boy=boy)
    return y - 0.45 * inch


def beyaz(c, W, H):
    O.sayfa_zemin(c, W, H, Z.BEYAZ)


def sayfa_no(c, W, metin):
    kucuk(c, metin, W / 2, 0.38 * inch, 7, hiza="orta")


# ---------------------------------------------------------------- kart izgarasi
def izgara(c, W, H, sutun, satir, kw, kh, ust_bosluk=0.12 * inch):
    gw, gh = sutun * kw, satir * kh
    x0, y0 = (W - gw) / 2, (H - gh) / 2 - ust_bosluk
    yerler = []
    for r in range(satir):
        for k in range(sutun):
            yerler.append((x0 + k * kw, y0 + gh - (r + 1) * kh))
    return x0, y0, gw, gh, yerler


def kesim_notu(c, sym, x0, y0, gw, gh, sag_yazi, metin="Cut along the dashed lines"):
    ust = y0 + gh + 0.3 * inch
    O.makas(c, x0, ust - 1)
    kucuk(c, metin, x0 + 14, ust, 8, renk=HexColor("#7A7A7A"))
    bolum_yazi(c, sym, sag_yazi.upper(), "Mont-SB", 8, x0 + gw, ust, hiza="sag", aralik=1.8)   # 8 pt (DI-49)


def kart_cerceve(c, sym, x, y, w, h, ic=0.1 * inch, dolgu=KREM, r=7, lw=0.9):
    Z.altin_cerceve(c, sym, x + ic, y + ic, w - 2 * ic, h - 2 * ic, r, lw, dolgu=dolgu)


# ---------------------------------------------------------------- takip
def takip(c, W, H, sym, baslik, ust, satirlar, kolon_adlari, sayfa_metin):
    """satirlar: [(no, metin, tur)]; 36 satir / sayfa. Satir sayisi = verilen oge sayisi (K3)."""
    beyaz(c, W, H)
    Z.baslik(c, W, H - 1.0 * inch, sym, baslik, ust_yazi=ust, boy=24)
    x0, x1 = 0.7 * inch, W - 0.7 * inch
    y = H - 1.62 * inch
    oran = [0.6, 4.6, 1.8, 1.5, 0.6]
    xs = [x0]
    for o_ in oran:
        xs.append(xs[-1] + (x1 - x0) * o_ / sum(oran))
    for i, (ad, xa) in enumerate(zip(kolon_adlari, xs)):
        gen = pdfmetrics.stringWidth(ad.upper(), "Mont-SB", 8) + 1.2 * max(0, len(ad) - 1)
        if gen > xs[i + 1] - xa - 6:                       # kolon basligi kolona sigmali (K4); 8 pt (DI-49)
            raise ValueError(f"takip kolon basligi sigmiyor: {ad}")
        bolum_yazi(c, sym, ad.upper(), "Mont-SB", 8, xa + 3, y, hiza="sol", aralik=1.2)
    y -= 0.1 * inch
    sh = (y - 0.7 * inch) / 36
    c.setLineWidth(0.5)
    for i, (no, metin, tur) in enumerate(satirlar):
        yy = y - (i + 1) * sh
        c.setStrokeColor(Z.ACIK_CIZGI)
        c.line(x0, yy, x1, yy)
        ty = yy + sh * 0.3
        kucuk(c, str(no), xs[0] + 3, ty, 8, renk=MUR, font="Mont-SB")
        bw = xs[2] - xs[1] - 6
        b = sigan_boy(metin, "Mont-R", 8.2, bw, "takip satiri")
        kucuk(c, metin, xs[1] + 3, ty, b, renk=MUR)
        tb = sigan_boy(tur, "Mont-R", 8, xs[3] - xs[2] - 6, "takip tur")
        kucuk(c, tur, xs[2] + 3, ty, tb)
        c.setStrokeColor(SATIR)
        c.line(xs[3] + 3, yy + sh * 0.25, xs[4] - 6, yy + sh * 0.25)
        k = sh * 0.48
        c.rect((xs[4] + xs[5]) / 2 - k / 2, yy + sh * 0.26, k, k, stroke=1, fill=0)
    sayfa_no(c, W, sayfa_metin)


# ---------------------------------------------------------------- sablonlar
def kutu_sablonu(c, W, H, sym, oran, ic_w, ic_d, duvar, baslik_metin, kapak=False):
    """Katlanir kutu: taban (ic_w x ic_d) + 4 duvar (duvar yuksekligi) + 4 yapistirma kulagi (ust / alt duvarin
    yanlarinda, kose karelerine katlanir). Kesik = kes, noktali = katla. Donus: taban kutusu."""
    tw, th = ic_w + 2 * duvar, ic_d + 2 * duvar
    x0, y0 = (W - tw) / 2, (H - th) / 2 - 0.15 * inch
    bx, by = x0 + duvar, y0 + duvar
    kul = min(0.45 * inch, duvar * 0.7)
    e = 0.1 * inch
    c.saveState()
    c.setFillColor(HexColor("#FCF9F2"))
    c.setStrokeColor(O.GRI_KESIM)
    c.setLineWidth(0.6)
    c.setDash(4, 3)
    p = c.beginPath()
    p.moveTo(bx, y0)                                   # alt duvar + kulaklari
    p.lineTo(bx + ic_w, y0)
    p.lineTo(bx + ic_w + kul, y0 + e)
    p.lineTo(bx + ic_w + kul, by - e)
    p.lineTo(bx + ic_w, by)
    p.lineTo(x0 + tw, by)                              # sag duvar
    p.lineTo(x0 + tw, by + ic_d)
    p.lineTo(bx + ic_w, by + ic_d)
    p.lineTo(bx + ic_w + kul, by + ic_d + e)           # ust duvar + kulaklari
    p.lineTo(bx + ic_w + kul, y0 + th - e)
    p.lineTo(bx + ic_w, y0 + th)
    p.lineTo(bx, y0 + th)
    p.lineTo(bx - kul, y0 + th - e)
    p.lineTo(bx - kul, by + ic_d + e)
    p.lineTo(bx, by + ic_d)
    p.lineTo(x0, by + ic_d)                            # sol duvar
    p.lineTo(x0, by)
    p.lineTo(bx, by)
    p.lineTo(bx - kul, by - e)
    p.lineTo(bx - kul, y0 + e)
    p.close()
    c.drawPath(p, stroke=1, fill=1)
    c.restoreState()
    c.saveState()
    c.setStrokeColor(HexColor("#B9B9B9"))
    c.setLineWidth(0.5)
    c.setDash(1, 2.5)
    c.rect(bx, by, ic_w, ic_d, stroke=1, fill=0)
    for xx in (bx, bx + ic_w):
        c.line(xx, y0, xx, by)
        c.line(xx, by + ic_d, xx, y0 + th)
    c.restoreState()
    if kapak:
        Z.altin_cerceve(c, sym, bx + 0.15 * inch, by + 0.15 * inch, ic_w - 0.3 * inch, ic_d - 0.3 * inch, 6, 0.8)
        O.sembol_ciz(c, sym, oran, bx + ic_w / 2, by + ic_d / 2, yukseklik=ic_d * 0.55, genislik=ic_w * 0.5)
    else:
        kucuk(c, "inside of the box", bx + ic_w / 2, by + ic_d / 2, 7.5, hiza="orta")
    for yy in (y0 + duvar / 2, y0 + th - duvar / 2):
        kucuk(c, "fold up", x0 + tw / 2, yy - 3, 7, hiza="orta")
    O.makas(c, 0.75 * inch, H - 0.62 * inch)
    kucuk(c, baslik_metin, 0.75 * inch + 14, H - 0.6 * inch, 8, renk=HexColor("#7A7A7A"))
    kucuk(c, "Cut on the dashed line, fold on the dotted lines, glue the small flaps inside the corners.",
          W / 2, 0.55 * inch, 7.5, hiza="orta")
    if min(x0, bx - kul) < 0.25 * inch or y0 < 0.6 * inch:
        raise ValueError(f"kutu sablonu sayfa kenarina tasti: {baslik_metin}")
    return (bx, by, ic_w, ic_d)


def bolum_basligi_kucuk(c, metin, x, y, boy=8):
    kucuk(c, metin.upper(), x, y, boy, renk=MUR, font="Mont-SB")
