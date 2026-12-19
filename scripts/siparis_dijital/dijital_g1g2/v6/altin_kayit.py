# -*- coding: utf-8 -*-
"""Altin oge kaydi + maske modu (altin kapisi j, oge basina; RAPOR_G1G2_ZENGIN v3 bolum 3 yontemi).
Uretimde zengin_ortak'in altin cizim fonksiyonlari AYNEN calisir (altin motoru degismez); bu modul yalniz:
  - KAYIT: her altin oge (sayfa, tur, PDF kutusu) listeye yazilir (kapi bunu olcer; olculemeyen oge FAIL).
  - MASKE modu (yalniz kapi icin ayri PDF): ayni yerlesim, altin gecis yerine oge basina benzersiz duz renk; sembol
    resmi yerine ayni alfa ile duz SEMBOL_RENK. Boylece 600 dpi render'da her ogenin cekirdegi ayri bulunur.
10 pt alti altin_yazi zaten lacivert duz yazidir (zengin_ortak.KUCUK_YAZI_PT): kayda girmez."""
import os

from PIL import Image
from reportlab.lib.colors import Color
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfgen.canvas import FILL_EVEN_ODD

import g1g2_ortak as O
import zengin_ortak as Z

KAYIT = []          # dict(sayfa, tur, kutu=(x0, y0, x1, y1) PDF pt, id)
MASKE = False
SEMBOL_RENK = (0, 255, 0)
_SAYAC = {}
_ASIL = dict(yazi=Z.altin_yazi, cerceve=Z.altin_cerceve, hat=Z.altin_hat, sembol=O.sembol_ciz)


def id_renk(i):
    """1..4095 -> (r, g, b), her kanal 40 + 13 k (k 0..15): beyaz / krem / lacivert / sembol yesili ile cakismaz."""
    return (40 + 13 * (i % 16), 40 + 13 * ((i // 16) % 16), 40 + 13 * ((i // 256) % 16))


def sifirla(maske=False):
    global MASKE
    KAYIT.clear()
    _SAYAC.clear()
    MASKE = maske


def _donustur(c, x, y):
    a, b, cc, d, e, f = c._currentMatrix
    return a * x + cc * y + e, b * x + d * y + f


def _kutu(c, x0, y0, x1, y1):
    pts = [_donustur(c, x, y) for x, y in ((x0, y0), (x1, y0), (x0, y1), (x1, y1))]
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return (min(xs), min(ys), max(xs), max(ys))


def _yeni(c, tur, kutu, **olcu):
    """olcu: yazi icin boy (pt), cerceve/hat icin lw (pt); K9 kapisi bunlari esikle karsilastirir."""
    s = c.getPageNumber()
    _SAYAC[s] = _SAYAC.get(s, 0) + 1
    i = _SAYAC[s]
    KAYIT.append(dict(sayfa=s, tur=tur, kutu=tuple(round(v, 3) for v in kutu), id=i, **olcu))
    return i


def _renk(i):
    r, g, b = id_renk(i)
    return Color(r / 255, g / 255, b / 255)


def altin_yazi(c, sym_yol, metin, font, boy, x, y, hiza="orta", aralik=0.0, koyu_zemin=False, aci=90):
    if boy < Z.KUCUK_YAZI_PT:
        return _ASIL["yazi"](c, sym_yol, metin, font, boy, x, y, hiza, aralik, koyu_zemin, aci)
    w = pdfmetrics.stringWidth(metin, font, boy) + aralik * max(0, len(metin) - 1)
    x0 = x - w / 2 if hiza == "orta" else (x - w if hiza == "sag" else x)
    asc, desc = pdfmetrics.getAscent(font, boy), pdfmetrics.getDescent(font, boy)
    i = _yeni(c, "yazi", _kutu(c, x0 - 1, y + desc - 1, x0 + w + 1, y + asc + 1), boy=boy)
    if not MASKE:
        return _ASIL["yazi"](c, sym_yol, metin, font, boy, x, y, hiza, aralik, koyu_zemin, aci)
    c.saveState()
    c.setFillColor(_renk(i))
    t = c.beginText()
    t.setTextOrigin(x0, y)
    t.setFont(font, boy)
    if aralik:
        t.setCharSpace(aralik)
    t.textOut(metin)
    if aralik:
        t.setCharSpace(0)
    c.drawText(t)
    c.restoreState()
    return w


def altin_cerceve(c, sym_yol, x, y, w, h, r, lw, dolgu=None):
    if lw < Z.INCE_HALKA_MIN:
        raise ValueError(f"altin cerceve cok ince ({lw} pt < {Z.INCE_HALKA_MIN}): j kapisi olcemez")
    i = _yeni(c, "cerceve", _kutu(c, x - lw, y - lw, x + w + lw, y + h + lw), lw=lw)
    if not MASKE:
        return _ASIL["cerceve"](c, sym_yol, x, y, w, h, r, lw, dolgu)
    if dolgu is not None:
        c.saveState()
        c.setFillColor(dolgu)
        (c.roundRect(x, y, w, h, r, stroke=0, fill=1) if r > 0 else c.rect(x, y, w, h, stroke=0, fill=1))
        c.restoreState()
    d = lw / 2
    p = c.beginPath()
    if r > 0:
        p.roundRect(x - d, y - d, w + lw, h + lw, r + d)
        p.roundRect(x + d, y + d, w - lw, h - lw, max(r - d, 0.01))
    else:
        p.rect(x - d, y - d, w + lw, h + lw)
        p.rect(x + d, y + d, w - lw, h - lw)
    c.saveState()
    c.setFillColor(_renk(i))
    c.drawPath(p, stroke=0, fill=1, fillMode=FILL_EVEN_ODD)
    c.restoreState()


def altin_hat(c, sym_yol, x0, y, x1, lw):
    i = _yeni(c, "hat", _kutu(c, x0, y - lw / 2, x1, y + lw / 2), lw=lw)
    if not MASKE:
        return _ASIL["hat"](c, sym_yol, x0, y, x1, lw)
    c.saveState()
    c.setFillColor(_renk(i))
    c.rect(x0, y - lw / 2, x1 - x0, lw, stroke=0, fill=1)
    c.restoreState()


_SILUET = {}


def _siluet(yol):
    if yol not in _SILUET:
        im = Image.open(yol).convert("RGBA")
        s = Image.new("RGBA", im.size, SEMBOL_RENK + (255,))
        s.putalpha(im.getchannel("A"))
        import tempfile
        hedef = os.path.join(tempfile.gettempdir(), "v6_siluet_" + os.path.basename(yol))   # onbellege yazilmaz
        s.save(hedef)
        _SILUET[yol] = hedef
    return _SILUET[yol]


def sembol_ciz(c, yol, oran, cx, cy, yukseklik=None, genislik=None):
    if yukseklik is None:
        yukseklik = genislik / oran
    if genislik is None:
        genislik = yukseklik * oran
    gw, gh = (yukseklik * oran, yukseklik) if genislik / oran > yukseklik else (genislik, genislik / oran)
    KAYIT.append(dict(sayfa=c.getPageNumber(), tur="sembol", kutu=_kutu(c, cx - gw / 2, cy - gh / 2, cx + gw / 2, cy + gh / 2),
                      id=0, buyuk=os.path.basename(yol).endswith("_1500.png")))
    return _ASIL["sembol"](c, _siluet(yol) if MASKE else yol, oran, cx, cy, yukseklik, genislik)


def bagla():
    """zengin_ortak / g1g2_ortak fonksiyonlarini kayitli surumle degistirir (modul icinden yapilan cagrilar dahil)."""
    Z.altin_yazi, Z.altin_cerceve, Z.altin_hat = altin_yazi, altin_cerceve, altin_hat
    O.sembol_ciz = sembol_ciz
