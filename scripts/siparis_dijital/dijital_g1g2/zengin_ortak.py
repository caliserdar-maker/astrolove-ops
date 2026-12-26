# -*- coding: utf-8 -*-
"""G1/G2 ZENGIN surum ortak yardimcilari (Z1 ornegi, 18 Ara 2026; KARARLAR_20261218_50).

Onayli G1/G2 (uret_g1.py / uret_g2.py) DEGISMEZ; zengin surum ayri modul. Tasarim nihai degil (KARARLAR_20261218_49):
yalniz ornek cift uretilir, 78 toplu uretim yok.

Altin kurali (KARARLAR_20261218_32): her altin oge ozgun sembolle ayni renk ve doku.
  - Her altin oge (10 pt ve ustu yazi, cerceve, cizgi) kirpma yolu + gecisle dolu; gecis duraklari ciftin KENDI sembol
    PNG'sinin parlaklik yuzdeliklerinden olculur (sabit hex yok) ve ogenin kendi dagiliminin (yazida murekkebin gecis
    ekseni boyunca profili, cercevede cevre) yuzdeliklerine yerlestirilir: ogenin L* dagilimi ve tonu sembolunkine gelir
    (doku_esle.py ilkesi). Olcu: j kapisi (siparis_kapi.py esikleri), oge basina; ayri olcum betigi.
  - 10 pt alti yazi ve madde imleri altin degil lacivert; 0.5 pt altindaki ince halka yok (Merkez karari 18 Ara).
"""
import math
import functools
import os

import numpy as np
from PIL import Image
from reportlab.lib.colors import Color, HexColor
from reportlab.lib.units import inch
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfgen.canvas import FILL_EVEN_ODD

import g1g2_ortak as O

BEYAZ = HexColor("#FFFFFF")
YAZI_GRI = HexColor("#4A5470")
ACIK_CIZGI = HexColor("#D9CDB4")   # yazi satiri (altin degil, notr acik cizgi)
SATIR_CIZGI = HexColor("#C9C0B2")  # yazi satiri / ayirici / kutucuk: notr bej. Onayli O.CIZGI (#C8B48A) altin maskesine
                                    # girer (r - b > 60) ve olculemez ince duz altin olurdu (Merkez karari 18 Ara)
# Merkez karari 18 Ara (B): KUCUK_YAZI_PT altindaki yazi ve madde imleri altin degil lacivert (koyu zeminde KOYU_ZEMIN_YAZI);
# INCE_HALKA_MIN altindaki altin halka yok (j kapisi olcemez). Kalan her altin oge j kapisindan tek tek gecer.
KUCUK_YAZI_PT = 10.0
INCE_HALKA_MIN = 0.5
KOYU_ZEMIN_YAZI = HexColor("#F3E7C8")   # koyu zemindeki baslik rengi
RAKAM_ACI, RAKAM_PT = 120, 12.0      # tek rakam: capraz gecis (sol-ust parlak); 10.5 pt dikey gecis j FAIL (18 Ara deneme)

# ---------------------------------------------------------------- burc verisi
# Yaygin, herkesce bilinen ozellikler; sade Ingilizce. Tarihler yaygin aralik (yila gore 1 gun kayabilir).
BURC = {
    "ARIES": dict(ad="Aries", hayvan="the Ram", oge="Fire", tarih="Mar 21 - Apr 19",
                  ozellik="brave, honest and full of energy",
                  sever=["a little adventure", "surprises", "friendly competition"],
                  etiket=["you need a little courage", "you want an adventure", "you need a push to start"],
                  kupon=["Good for one spontaneous day trip", "Good for one game night, winner picks dinner",
                         "Good for one race, loser makes breakfast"],
                  ipucu="Tell them about a time they were brave."),
    "TAURUS": dict(ad="Taurus", hayvan="the Bull", oge="Earth", tarih="Apr 20 - May 20",
                   ozellik="calm, loyal and fond of comfort",
                   sever=["good food", "slow mornings", "cozy nights in"],
                   etiket=["you need a cozy night in", "you want something sweet", "you need to slow down"],
                   kupon=["Good for one fancy dinner at home", "Good for one lazy Sunday together",
                          "Good for one foot rub, no time limit"],
                   ipucu="Write about a cozy moment you want to repeat."),
    "GEMINI": dict(ad="Gemini", hayvan="the Twins", oge="Air", tarih="May 21 - Jun 20",
                   ozellik="curious, funny and a great talker",
                   sever=["long talks", "new places", "games and puzzles"],
                   etiket=["you are bored", "you want to talk all night", "you need a funny story"],
                   kupon=["Good for one late night talk, any topic", "Good for one trip to a place we've never been",
                          "Good for one board game night"],
                   ipucu="Share a funny story only the two of you know."),
    "CANCER": dict(ad="Cancer", hayvan="the Crab", oge="Water", tarih="Jun 21 - Jul 22",
                   ozellik="caring, gentle and home-loving",
                   sever=["home cooking", "family time", "old photos"],
                   etiket=["you feel homesick", "you want to look at old photos", "you need to be looked after"],
                   kupon=["Good for one home-cooked comfort meal", "Good for one evening of old photos and stories",
                          "Good for one day of being looked after"],
                   ipucu="Write about the moment you felt at home with them."),
    "LEO": dict(ad="Leo", hayvan="the Lion", oge="Fire", tarih="Jul 23 - Aug 22",
                ozellik="warm, generous and born to shine",
                sever=["kind words", "celebrations", "feeling special"],
                etiket=["you need to hear how amazing you are", "you did something great", "you want to feel special"],
                kupon=["Good for one day as the star of the show", "Good for one party for two",
                       "Good for ten honest compliments"],
                ipucu="List the things that make them shine."),
    "VIRGO": dict(ad="Virgo", hayvan="the Wheat Sheaf", oge="Earth", tarih="Aug 23 - Sep 22",
                  ozellik="kind, thoughtful and good with details",
                  sever=["helpful gestures", "a good plan", "quiet walks"],
                  etiket=["you are overthinking", "you need a break from your to-do list", "you want a quiet walk"],
                  kupon=["Good for one chore of your choice, done by me", "Good for one planned day out, every detail ready",
                         "Good for one evening of tea and quiet"],
                  ipucu="Thank them for a small thing they always do."),
    "LIBRA": dict(ad="Libra", hayvan="the Scales", oge="Air", tarih="Sep 23 - Oct 22",
                  ozellik="charming, fair and fond of beautiful things",
                  sever=["dates out", "music and art", "pretty things"],
                  etiket=["you need some balance", "you want a date night", "you want to hear a love song"],
                  kupon=["Good for one dressed-up date night", "Good for one art gallery date",
                         "Good for one slow dance in the kitchen"],
                  ipucu="Describe your favorite date with them."),
    "SCORPIO": dict(ad="Scorpio", hayvan="the Scorpion", oge="Water", tarih="Oct 23 - Nov 21",
                    ozellik="deep, loyal and passionate",
                    sever=["honest talks", "time alone together", "a little mystery"],
                    etiket=["you need an honest talk", "you want to know a secret", "you need to feel close to me"],
                    kupon=["Good for one deep talk, phones off", "Good for one mystery date, I plan everything",
                           "Good for one night in, just us two"],
                    ipucu="Tell them something you have never said out loud."),
    "SAGITTARIUS": dict(ad="Sagittarius", hayvan="the Archer", oge="Fire", tarih="Nov 22 - Dec 21",
                        ozellik="free, cheerful and adventurous",
                        sever=["travel", "laughter", "trying new things"],
                        etiket=["you want to travel", "you need a change of scene", "you want to try something new"],
                        kupon=["Good for one road trip, you pick the music", "Good for one new thing to try together",
                               "Good for one night of planning our next trip"],
                        ipucu="Write about a place you want to see together."),
    "CAPRICORN": dict(ad="Capricorn", hayvan="the Goat", oge="Earth", tarih="Dec 22 - Jan 19",
                      ozellik="hardworking, steady and quietly funny",
                      sever=["plans that work", "quality time", "small luxuries"],
                      etiket=["you work too hard", "you reach a goal", "you need a day off"],
                      kupon=["Good for one day off, I handle everything", "Good for one small luxury of your choice",
                             "Good for one celebration of your latest win"],
                      ipucu="Tell them how proud you are of their hard work."),
    "AQUARIUS": dict(ad="Aquarius", hayvan="the Water Bearer", oge="Air", tarih="Jan 20 - Feb 18",
                     ozellik="original, independent and open-minded",
                     sever=["new ideas", "freedom", "unusual adventures"],
                     etiket=["you have a wild idea", "you need some space", "you want to do something different"],
                     kupon=["Good for one unusual date of your choice", "Good for one afternoon all to yourself",
                            "Good for one yes to your wildest idea"],
                     ipucu="Write about what makes them one of a kind."),
    "PISCES": dict(ad="Pisces", hayvan="the Fish", oge="Water", tarih="Feb 19 - Mar 20",
                   ozellik="dreamy, kind and creative",
                   sever=["music and art", "romantic gestures", "quiet time to dream"],
                   etiket=["you need to dream a little", "you want a love song", "you need some quiet time"],
                   kupon=["Good for one playlist made just for you", "Good for one candlelit bath",
                          "Good for one evening by the water"],
                   ipucu="Describe a dream you have for the two of you."),
}

OGE_CIFT = {
    ("Water", "Water"): "Two water signs: you feel things deeply and understand each other without many words.",
    ("Fire", "Fire"): "Two fire signs: lots of energy, big laughs and bold plans.",
    ("Earth", "Earth"): "Two earth signs: steady, loyal and building something real together.",
    ("Air", "Air"): "Two air signs: endless talks, new ideas and a friendship at the heart of it all.",
    ("Air", "Fire"): "Fire and air: air feeds the fire, so you lift each other up.",
    ("Earth", "Water"): "Earth and water: one gives a safe home, the other brings it to life.",
    ("Earth", "Fire"): "Fire and earth: one brings the spark, the other makes the plans real.",
    ("Fire", "Water"): "Fire and water: passion meets feeling, and you grow from your differences.",
    ("Air", "Earth"): "Air and earth: big ideas meet a steady hand.",
    ("Air", "Water"): "Air and water: the head meets the heart.",
}

ASTRO_ETIKET = ["there's a full moon", "Mercury is in retrograde", "you look up at the stars",
                "you see a shooting star", "there's a new moon", "you want to make a wish",
                "the night sky is clear", "you need a little cosmic luck"]


def oge_cumle(a, b):
    k = tuple(sorted([BURC[a]["oge"], BURC[b]["oge"]]))
    return OGE_CIFT[k]


def cift_etiketleri(a, b, n=12):
    """Cifte ozel 'open when' etiketleri: iki burcun mevsimi + iki burcun ozellik etiketleri + astro. Tekrar yok."""
    out = [f"it's {BURC[a]['ad']} season"]
    if b != a:
        out.append(f"it's {BURC[b]['ad']} season")
    out += BURC[a]["etiket"]
    if b != a:
        out += BURC[b]["etiket"]
    for x in ASTRO_ETIKET:
        if len(out) >= n:
            break
        out.append(x)
    return out[:n]


def cift_kuponlari(a, b, n=6):
    out = list(BURC[a]["kupon"])
    if b != a:
        out += BURC[b]["kupon"]
    ek = ["Good for one night of stargazing", "Good for one sunrise or sunset together",
          "Good for one wish, granted by me"]
    for x in ek:
        if len(out) >= n:
            break
        out.append(x)
    return out[:n]


# ---------------------------------------------------------------- sembol altini
def _rgb_lab(rgb):
    """sRGB (0-255, Nx3) -> CIELAB (D65)."""
    c = np.asarray(rgb, float) / 255.0
    c = np.where(c > 0.04045, ((c + 0.055) / 1.055) ** 2.4, c / 12.92)
    M = np.array([[0.4124, 0.3576, 0.1805], [0.2126, 0.7152, 0.0722], [0.0193, 0.1192, 0.9505]])
    xyz = c @ M.T / np.array([0.95047, 1.0, 1.08883])
    f = np.where(xyz > 0.008856, np.cbrt(xyz), 7.787 * xyz + 16 / 116)
    return np.stack([116 * f[:, 1] - 16, 500 * (f[:, 0] - f[:, 1]), 200 * (f[:, 1] - f[:, 2])], 1)


def doku_olc(rgb):
    """Altin piksel kumesinin olcusu: ortanca Lab, renk yonu (derece), parlaklik yayilimi (L* P90-P10)."""
    lab = _rgb_lab(rgb)
    med = np.median(lab, 0)
    return {"L": float(med[0]), "a": float(med[1]), "b": float(med[2]),
            "yon": float(math.degrees(math.atan2(med[2], med[1]))),
            "yayilim": float(np.percentile(lab[:, 0], 90) - np.percentile(lab[:, 0], 10))}


def sembol_pikselleri(sym_yol, alfa_min=250):
    im = np.asarray(Image.open(sym_yol).convert("RGBA"))
    return im[im[..., 3] >= alfa_min][:, :3].astype(float)


_ALTIN = {}
_ALTIN_FAZ = {}
_ALTIN_TEK = {}
DURAK, T_TEPE = 41, 0.42          # 41 durak: koyu / parlak kuyruk sembol yuzdeliklerini izler (15 durakta oge golge tonu ~4 L acik kaldi)


def sembol_altini(sym_yol):
    """Ciftin sembolunden altin: (ortanca Color, gecis duraklari [(konum, Color)], olcu).
    Duraklar sembol parlaklik bantlarindan (P8..P97) alinir; sirasi sembol borusunun kesitine benzer:
    kenar koyu -> orta -> parlak serit -> orta -> kenar koyu."""
    if sym_yol in _ALTIN:
        return _ALTIN[sym_yol]
    px = sembol_pikselleri(sym_yol)
    L = px @ np.array([0.2126, 0.7152, 0.0722])

    def bant(p):
        t = np.percentile(L, p)
        sec = px[np.abs(L - t) <= 3]
        if len(sec) < 20:
            sec = px[np.argsort(np.abs(L - t))[:200]]
        r, g, b = (sec.mean(0) / 255.0).tolist()
        return Color(r, g, b)

    med = bant(50)
    # Gecis boyunca her yuzdelik dilim esit pay alir (ust kenar koyu -> T_TEPE'de en parlak -> alt kenar koyu):
    # duz yazida piksel dagilimi sembolun parlaklik dagilimina yaklasir (doku orani kapisi bunu olcer).
    duraklar = []
    for i in range(DURAK):
        t = i / (DURAK - 1)
        p = 1 + 98 * (t / T_TEPE if t <= T_TEPE else (1 - t) / (1 - T_TEPE))
        duraklar.append((round(t, 4), bant(p)))
    # Cerceve icin ayni yuzdelikler, faz kaydirilmis: parlak -> koyu -> parlak (koseye en parlak, koyu kenar ortasina duser)
    faz = []
    for i in range(DURAK):
        u = i / (DURAK - 1)
        t = (u + T_TEPE) % 1.0 if i < DURAK - 1 else T_TEPE
        p = 1 + 98 * (t / T_TEPE if t <= T_TEPE else (1 - t) / (1 - T_TEPE))
        faz.append((round(u, 4), bant(p)))
    _ALTIN_FAZ[sym_yol] = faz
    # Yazi ve madde imi icin tek yon (ust parlak -> alt koyu), ayni yuzdelikler: kucuk ogede koyu -> parlak -> koyu gecis
    # sembolun tum araligini birkac pt'ye iki kez sikistirir, ince doku orani buyur (7.6 pt yazi 4.41 -> tek yon 2.28;
    # 19 Ara olcum, ince_tani.py). Renk dagilimi degismez (duraklar ogenin ic govde yuzdeliklerine yerlesir).
    _ALTIN_TEK[sym_yol] = [(round(i / (DURAK - 1), 4), bant(99 - 98 * i / (DURAK - 1))) for i in range(DURAK)]
    _ALTIN[sym_yol] = (med, duraklar, doku_olc(px))
    return _ALTIN[sym_yol]


def altin_cizgi(c, sym_yol):
    c.setStrokeColor(sembol_altini(sym_yol)[0])


def altin_dolgu(c, sym_yol):
    c.setFillColor(sembol_altini(sym_yol)[0])


def _gecis(c, sym_yol, x0, y0, x1, y1, konum=None, tekrar=1, faz=False, tek=False):
    """Acik kirpma yolunun icine sembol altini gecisi (duraklar sembolun parlaklik yuzdeliklerinden).
    faz: True ise cerceve dizisi (parlak -> koyu -> parlak; _ALTIN_FAZ). tek: True ise tek yon (parlak -> koyu; _ALTIN_TEK).
    tekrar: durak dizisi eksen boyunca bu kadar kez arka arkaya (her tekrar tum yuzdelikleri esit payla tasir).
    konum: verilirse durak konumlarini bu fonksiyon yeniden yerlestirir (cerceve halkasinin kendi dagilimi)."""
    _, duraklar, _ = sembol_altini(sym_yol)
    if faz:
        duraklar = _ALTIN_FAZ[sym_yol]
    if tek:
        duraklar = _ALTIN_TEK[sym_yol]
    renk, yer = [], []
    for j in range(tekrar):
        for i, (t, r) in enumerate(duraklar):
            if j and i == 0:
                continue                                  # ard arda iki tekrar ayni durakta birlesir
            renk.append(r)
            yer.append((j + t) / tekrar)
    if konum is not None:
        yer = konum(yer)
    c.linearGradient(x0, y0, x1, y1, renk, yer, extend=True)


@functools.lru_cache(maxsize=64)
def _halka_t(w, h, r, n=6000):
    """Halka orta cizgisi (w x h, kose yaricapi r; sol-ust koseden) boyunca esit yay araliginda noktalarin capraz gecis
    eksenine izdusumu t (0..1), sirali. Gecis vektoru (w, h) (x saga, y asagi)."""
    r = min(max(r, 0.0), w / 2, h / 2)
    a = np.linspace(0, np.pi / 2, 64)
    yay = lambda cx, cy, a0: np.stack([cx + r * np.cos(a0 + a), cy + r * np.sin(a0 + a)], 1)
    parca = [np.array([[r, 0.0], [w - r, 0.0]]), yay(w - r, r, -np.pi / 2), np.array([[w, r], [w, h - r]]),
             yay(w - r, h - r, 0.0), np.array([[w - r, h], [r, h]]), yay(r, h - r, np.pi / 2),
             np.array([[0.0, h - r], [0.0, r]]), yay(r, r, np.pi)]
    P = np.concatenate(parca)
    seg = np.hypot(*np.diff(P, axis=0).T)
    s = np.concatenate([[0], np.cumsum(seg)])
    u = (np.arange(n) + 0.5) / n * s[-1]
    x, y = np.interp(u, s, P[:, 0]), np.interp(u, s, P[:, 1])
    return np.sort((x * w + y * h) / (w * w + h * h))


# Cerceve gecisi 3 kez tekrarlanir: tek geciste en koyu duraklar yalniz iki koseye duser; 0,8 pt halkada olcu cekirdegi
# kosede piksel alti konuma gore kaybolur (G2 zarf s15: 0,04 pt kayma dP10'u 2,87 -> 3,85 oynatti, golge dE00 3,07 FAIL).
# Tekrar + faz kaydirma (parlak -> koyu -> parlak): koyu duraklar yalniz duz kenarlarda, koseye en parlak duser;
# yuzdelik paylari degismez.
CERCEVE_TEKRAR = 3


def _halka_konum(w, h, r):
    """Capraz gecisin halka uzerindeki dagilimi duzgun degil: en koyu duraklar (t = 0 ve 1) tam koseye duser, kose
    yuvarlamasi onlari keser; yalniz cerceveli sayfa sembolden parlak kalir (G2 zarf s15: dP10 +3.85, golge dE00 3.07).
    Duraklar halka uzerindeki t'nin yuzdeliklerine tasinir: her durak dilimi cevrenin ayni payini alir
    (doku_esle.py yuzdelik esleme ilkesi)."""
    t = _halka_t(round(w, 2), round(h, 2), round(r, 2))

    def konum(yer):
        k = [float(np.quantile(t, q)) for q in yer]
        k[0], k[-1] = 0.0, 1.0
        return [round(v, 5) for v in k]
    return konum


def altin_cerceve(c, sym_yol, x, y, w, h, r, lw, dolgu=None):
    """Altin cerceve: duz renkli cizgi yerine lw kalinliginda halka, ici sembol altini gecisiyle dolu.
    Gecis capraz ve CERCEVE_TEKRAR kez tekrarli: dort kenar gecisin farkli bolumlerini alir. dolgu: verilirse once ic zemin boyanir.
    lw < INCE_HALKA_MIN yasak: j kapisi olcemez (cekirdek bos), olculemeyen altin oge kalmaz (Merkez karari 18 Ara)."""
    if lw < INCE_HALKA_MIN:
        raise ValueError(f"altin cerceve cok ince ({lw} pt < {INCE_HALKA_MIN}): j kapisi olcemez")
    if dolgu is not None:
        c.saveState()
        c.setFillColor(dolgu)
        if r > 0:
            c.roundRect(x, y, w, h, r, stroke=0, fill=1)
        else:
            c.rect(x, y, w, h, stroke=0, fill=1)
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
    c.clipPath(p, stroke=0, fill=0, fillMode=FILL_EVEN_ODD)
    # gecis sol-ust (x-d, y+h+d) -> sag-alt (x+w+d, y-d); halka orta cizgisi w x h, kose yaricapi r
    _gecis(c, sym_yol, x - d, y + h + d, x + w + d, y - d, konum=_halka_konum(w, h, r), tekrar=CERCEVE_TEKRAR,
           faz=True)
    c.restoreState()


def altin_hat(c, sym_yol, x0, y, x1, lw):
    """Yatay altin cizgi: lw kalinliginda serit, gecis cizgi boyunca."""
    p = c.beginPath()
    p.rect(x0, y - lw / 2, x1 - x0, lw)
    c.saveState()
    c.clipPath(p, stroke=0, fill=0)
    _gecis(c, sym_yol, x0, y, x1, y)
    c.restoreState()


def madde_imi(c, x, y, r, renk=None):
    """Madde imi: duz lacivert daire. Altin madde imi (1.8 pt) j kapisini gecemedi; Merkez karari 18 Ara: lacivert."""
    c.saveState()
    c.setFillColor(renk or O.LACIVERT)
    c.circle(x, y, r, stroke=0, fill=1)
    c.restoreState()


def _agirlikli_konum(t, w=None):
    """t (0..1, gecis ekseni) degerlerinin (w agirlikli) yuzdeliklerine durak yerlestirici: her durak dilimi ogenin
    ayni payini alir (doku_esle.py yuzdelik esleme ilkesi; ogenin L* dagilimi sembolunkine gelir)."""
    t = np.asarray(t, float)
    w = np.ones_like(t) if w is None else np.asarray(w, float)
    o = np.argsort(t)
    t, cw = t[o], np.cumsum(w[o])
    cw = (cw - 0.5 * w[o]) / cw[-1]

    def konum(yer):
        k = [float(np.interp(q, cw, t)) for q in yer]
        k[0], k[-1] = min(k[0], 0.0), max(k[-1], 1.0)
        for i in range(1, len(k)):
            k[i] = max(k[i], k[i - 1])
        return [round(v, 5) for v in k]
    return konum


# Gorunen renk, ogenin IC govdesinin rengidir: kenar pikselleri zeminle karisir. Sembolun rengi de ic govdeden olculur
# (doku_esle.cekirdek: alfa > 0.95 + 5x5 asindirma, 600 dpi). Duraklar bu yuzden ogenin ayni sekilde asindirilmis ic
# govdesinin dikey dagilimina yerlestirilir; ic govde cok kucukse murekkebin tamami kullanilir.
IC_DPI, IC_ASINDIR, IC_ORTU = 600, 5, 0.95


def _ic_profil(a, px_em):
    """a: 0..1 ortu goruntusu (satir 0 ust). Ic govde satir agirliklari; yetersizse tum murekkep."""
    import cv2
    m = cv2.erode((a > IC_ORTU).astype(np.uint8), np.ones((IC_ASINDIR, IC_ASINDIR), np.uint8))
    satir = m.sum(1).astype(float)
    return satir if satir.sum() >= 50 else a.sum(1)


@functools.lru_cache(maxsize=2048)
def _yazi_profil(font, metin, boy, aci=90):
    """Metnin gecis ekseni boyunca profili: (parlak_uc, koyu_uc, konum). Eksen aci derece yonunde (90: dikey, ust parlak;
    135: sol-ust parlak, sag-alt koyu). parlak_uc / koyu_uc: murekkebin eksen uzerindeki uc noktalari (yazi basina gore,
    em, (x, y)); konum: duraklari ic govdenin eksen boyunca dagiliminin yuzdeliklerine yerlestirir. Tek rakam, '...', kucuk
    yazi gibi ogelerde duz gecis ogenin rengini sembolden kaydirir (19 Ara bagimsiz inceleme, oge basina j: rakam dP50
    -11..-14, kucuk yazi golge dE00 5-8)."""
    from PIL import Image, ImageDraw, ImageFont
    yol = os.path.join(O.onbellek_dizini(None), "fonts", O.FONTLAR[font][1])
    k = 4                                                    # alt ornekleme
    px_em = boy * IC_DPI / 72.0
    f = ImageFont.truetype(yol, max(8, int(round(px_em * k))))
    l, t, r, b = f.getbbox(metin, anchor="ls")
    H = (b - t + 2 * k + k - 1) // k * k
    im = Image.new("L", (r - l + 2 * k, H), 0)
    ImageDraw.Draw(im).text((k - l, k - t), metin, font=f, fill=255, anchor="ls")
    a4 = np.asarray(im, float) / 255.0
    if a4.sum() <= 0:
        return None
    a = a4.reshape(H // k, k, -1).mean(1)
    a = a[:, : a.shape[1] // k * k].reshape(a.shape[0], -1, k).mean(2)        # IC_DPI olceginde ortu
    olc = f.size / k                                                          # px / em (gercek)
    y_em = -((np.arange(a.shape[0]) + 0.5) * k - (k - t)) / (olc * k)         # taban cizgisine gore, yukari pozitif
    if aci == 90:
        ink = np.nonzero(a.sum(1) > 0)[0]
        ust, alt = y_em[ink[0]] + 0.5 / olc, y_em[ink[-1]] - 0.5 / olc
        w = _ic_profil(a, olc)
        sec = np.nonzero(w > 0)[0]
        return (0.0, ust), (0.0, alt), _agirlikli_konum((ust - y_em[sec]) / (ust - alt), w[sec])
    import cv2
    x_em = ((np.arange(a.shape[1]) + 0.5) * k - (k - l)) / (olc * k)
    ux, uy = math.cos(math.radians(aci)), math.sin(math.radians(aci))          # parlak uca dogru birim vektor
    p = x_em[None, :] * ux + y_em[:, None] * uy
    ink = a > 0
    pmax, pmin = p[ink].max() + 0.71 / olc, p[ink].min() - 0.71 / olc
    m = cv2.erode((a > IC_ORTU).astype(np.uint8), np.ones((IC_ASINDIR, IC_ASINDIR), np.uint8)) > 0
    w = m.astype(float) if m.sum() >= 50 else a
    sec = w > 0
    return (ux * pmax, uy * pmax), (ux * pmin, uy * pmin), _agirlikli_konum((pmax - p[sec]) / (pmax - pmin), w[sec])


def buyuk_harf_boyu(font, boy):
    f = pdfmetrics.getFont(font).face
    cap = getattr(f, "capHeight", 0) or 700
    return cap / 1000.0 * boy


def duz_yazi(c, metin, font, boy, x, y, hiza="orta", aralik=0.0, renk=None):
    """Duz renkli yazi (altin_yazi ile ayni yerlesim). Donus: yazi genisligi."""
    w = pdfmetrics.stringWidth(metin, font, boy) + aralik * max(0, len(metin) - 1)
    x0 = x - w / 2 if hiza == "orta" else (x - w if hiza == "sag" else x)
    c.saveState()
    c.setFillColor(renk or O.LACIVERT)
    t = c.beginText()
    t.setTextOrigin(x0, y)
    t.setFont(font, boy)
    if aralik:
        t.setCharSpace(aralik)
    t.textOut(metin)
    c.drawText(t)
    c.restoreState()
    return w


def altin_yazi(c, sym_yol, metin, font, boy, x, y, hiza="orta", aralik=0.0, koyu_zemin=False, aci=90):
    """Metni sembol dokusunda altin yazar (kirpma yolu + tek yon gecis; aci 90: dikey, ust parlak). x hizaya gore;
    y taban cizgisi. KUCUK_YAZI_PT altindaki yazi altin YAZILMAZ: lacivert (koyu zeminde krem) duz yazi olur
    (Merkez karari 18 Ara: kucuk altin yazi j kapisini gecemiyor, kapi gevsetilmez). Donus: yazi genisligi."""
    if boy < KUCUK_YAZI_PT:
        return duz_yazi(c, metin, font, boy, x, y, hiza, aralik, KOYU_ZEMIN_YAZI if koyu_zemin else O.LACIVERT)
    w = pdfmetrics.stringWidth(metin, font, boy) + aralik * max(0, len(metin) - 1)
    x0 = x - w / 2 if hiza == "orta" else (x - w if hiza == "sag" else x)
    asc = pdfmetrics.getAscent(font, boy)
    desc = pdfmetrics.getDescent(font, boy)
    sembol_altini(sym_yol)
    duraklar = _ALTIN_TEK[sym_yol]
    c.saveState()
    t = c.beginText()
    t.setTextOrigin(x0, y)
    t.setFont(font, boy)
    if aralik:
        t.setCharSpace(aralik)
    t.setTextRenderMode(7)          # yalniz kirpma yolu
    t.textOut(metin)
    if aralik:
        t.setCharSpace(0)
    t.setTextRenderMode(0)
    c.drawText(t)
    # gecis metnin murekkep ust / alt sinirlari arasinda; duraklar murekkebin dikey dagiliminin yuzdeliklerinde
    if aci != 90 and aralik:
        raise ValueError("capraz gecis harf araligiyla kullanilmaz (profil araliksiz cizilir)")
    pr = _yazi_profil(font, metin, round(boy, 2), aci)
    if pr is None:
        c.restoreState()
        return w
    (px, py), (qx, qy), konum = pr
    yer = konum([d[0] for d in duraklar])
    c.linearGradient(x0 + px * boy, y + py * boy, x0 + qx * boy, y + qy * boy, [d[1] for d in duraklar], yer,
                     extend=True)
    c.restoreState()
    return w


# ---------------------------------------------------------------- altin kapisi
def altin_kapi(sym_yol, render_rgb, maske):
    """Basilmis altin ogenin sembole uygunlugu. render_rgb: HxWx3, maske: tam ortulu altin pikseller (bool).
    PASS: renk yonu farki <= 4 derece VE doku orani (yayilim/sembol yayilimi) 0.75..1.35.
    Esik dayanagi: 18 Ara altin doku denetimi (uretim ogeleri 1,7-2,4 derece; isimler 0,62 doku orani 'birebir degil')."""
    s = sembol_altini(sym_yol)[2]
    o = doku_olc(render_rgb[maske].reshape(-1, 3))
    yon = abs((o["yon"] - s["yon"] + 180) % 360 - 180)
    oran = o["yayilim"] / s["yayilim"] if s["yayilim"] else 0
    return {"PASS": bool(yon <= 4.0 and 0.75 <= oran <= 1.35), "yon_farki": round(yon, 2),
            "doku_orani": round(oran, 3), "oge": o, "sembol": s}


# ---------------------------------------------------------------- ortak bicim
def baslik(c, W, y, sym_k, metin, ust_yazi=None, boy=28):
    """Sayfa basligi: altin kucuk ust yazi + lacivert baslik + altin ince cizgi."""
    if ust_yazi:
        altin_yazi(c, sym_k, ust_yazi.upper(), "Mont-SB", 8.5, W / 2, y + boy * 0.95, aralik=2.4)
    c.setFillColor(O.MUREKKEP)
    c.setFont("Corm-SB", boy)
    c.drawCentredString(W / 2, y, metin)
    altin_hat(c, sym_k, W / 2 - 0.6 * inch, y - 0.2 * inch, W / 2 + 0.6 * inch, 0.7)


def satirla(metin, font, boy, maxw, hiza="sol", yetim_yok=False):
    satirlar = O.dengeli_sar(metin, font, boy, maxw) if hiza == "orta" else O.sar(metin, font, boy, maxw)
    if yetim_yok and hiza != "orta":            # son satirda tek kelime kalmasin: genislik %2 adimlarla daralir (en cok %20)
        w = maxw
        while len(satirlar) > 1 and len(satirlar[-1].split()) < 2 and w > maxw * 0.8:
            w -= maxw * 0.02
            satirlar = O.sar(metin, font, boy, w)
    return satirlar


def paragraf(c, metin, font, boy, x, y, maxw, renk=None, satir=1.38, hiza="sol", yetim_yok=False):
    satirlar = satirla(metin, font, boy, maxw, hiza, yetim_yok)
    c.setFillColor(renk or O.MUREKKEP)
    c.setFont(font, boy)
    for s in satirlar:
        if hiza == "orta":
            c.drawCentredString(x, y, s)
        else:
            c.drawString(x, y, s)
        y -= boy * satir
    return y


def kesik_kutu(c, x, y, w, h):
    c.saveState()
    c.setStrokeColor(O.GRI_KESIM)
    c.setLineWidth(0.5)
    c.setDash(3, 3)
    c.rect(x, y, w, h, stroke=1, fill=0)
    c.restoreState()


def yazilabilir_alan(c, ad, x, y, w, h, boy=12, cok_satir=False):
    """Bos alana yazilabilir PDF form alani (cerceve ve zemin yok; basilinca yalniz yazilan gorunur)."""
    c.acroForm.textfield(name=ad, x=x, y=y, width=w, height=h, borderWidth=0, borderStyle="solid",
                         fillColor=None, borderColor=None, textColor=O.MUREKKEP, forceBorder=False,
                         fontName="Times-Italic", fontSize=boy, fieldFlags="multiline" if cok_satir else "",
                         tooltip="Type here")


def zarf_sablonu(c, W, H, sym_k, oran, ic_w, ic_h, yan=0.95 * inch, ust=None, alt=None, baslik_metin=None,
                 on_yazi=True):
    """Katlanir zarf sablonu: orta dikdortgen = zarf onu (basili yuz disarida kalir).
    Kesik cizgi = kes, noktali cizgi = katla. Yan kanatlar yapistirma payli."""
    ust = ust if ust is not None else ic_h * 0.55
    alt = alt if alt is not None else ic_h * 0.62
    tw = ic_w + 2 * yan
    th = ic_h + ust + alt
    x0 = (W - tw) / 2
    y0 = (H - th) / 2 - 0.15 * inch
    cx0, cy0 = x0 + yan, y0 + alt          # orta dikdortgen sol-alt
    # dis hat (kesim): poligon
    p = c.beginPath()
    r = 0.18 * inch
    p.moveTo(cx0, cy0)
    p.lineTo(cx0 + ic_w * 0.18, y0 + r)                       # alt kanat
    p.curveTo(cx0 + ic_w * 0.3, y0, cx0 + ic_w * 0.7, y0, cx0 + ic_w * 0.82, y0 + r)
    p.lineTo(cx0 + ic_w, cy0)
    p.lineTo(x0 + tw - r * 0.6, cy0 + ic_h * 0.08)             # sag kanat
    p.lineTo(x0 + tw, cy0 + ic_h * 0.2)
    p.lineTo(x0 + tw, cy0 + ic_h * 0.8)
    p.lineTo(x0 + tw - r * 0.6, cy0 + ic_h * 0.92)
    p.lineTo(cx0 + ic_w, cy0 + ic_h)
    p.lineTo(cx0 + ic_w * 0.62, y0 + th - r * 0.2)             # ust kanat (sivri, yuvarlak uc)
    p.curveTo(cx0 + ic_w * 0.54, y0 + th + r * 0.05, cx0 + ic_w * 0.46, y0 + th + r * 0.05,
              cx0 + ic_w * 0.38, y0 + th - r * 0.2)
    p.lineTo(cx0, cy0 + ic_h)
    p.lineTo(x0 + r * 0.6, cy0 + ic_h * 0.92)                 # sol kanat
    p.lineTo(x0, cy0 + ic_h * 0.8)
    p.lineTo(x0, cy0 + ic_h * 0.2)
    p.lineTo(x0 + r * 0.6, cy0 + ic_h * 0.08)
    p.close()
    c.saveState()
    c.setFillColor(HexColor("#FCF9F2"))
    c.setStrokeColor(O.GRI_KESIM)
    c.setLineWidth(0.6)
    c.setDash(4, 3)
    c.drawPath(p, stroke=1, fill=1)
    c.restoreState()
    # katlama cizgileri (noktali)
    c.saveState()
    c.setStrokeColor(HexColor("#B9B9B9"))
    c.setLineWidth(0.5)
    c.setDash(1, 2.5)
    c.rect(cx0, cy0, ic_w, ic_h, stroke=1, fill=0)
    c.restoreState()
    # zarf onu (orta): ince altin cerceve + sembol + yazi
    c.saveState()
    m = 0.16 * inch
    altin_cerceve(c, sym_k, cx0 + m, cy0 + m, ic_w - 2 * m, ic_h - 2 * m, 6, 0.8)
    sh = ic_h * 0.36
    O.sembol_ciz(c, sym_k, oran, cx0 + ic_w / 2, cy0 + ic_h * 0.66, yukseklik=sh, genislik=ic_w * 0.4)
    if on_yazi:
        altin_yazi(c, sym_k, "OPEN WHEN", "Mont-SB", 9, cx0 + ic_w / 2, cy0 + ic_h * 0.36, aralik=2.2)
        c.setStrokeColor(ACIK_CIZGI)
        c.setLineWidth(0.6)
        c.line(cx0 + ic_w * 0.2, cy0 + ic_h * 0.22, cx0 + ic_w * 0.8, cy0 + ic_h * 0.22)
    c.restoreState()
    # ust kanatta kucuk sembol (muhur yeri)
    O.sembol_ciz(c, sym_k, oran, cx0 + ic_w / 2, cy0 + ic_h + ust * 0.42, yukseklik=ust * 0.34, genislik=ic_w * 0.2)
    # yapistirma notlari
    c.setFillColor(HexColor("#8A8A8A"))
    c.setFont("Mont-R", 6.5)
    for xx in (x0 + yan * 0.5, x0 + tw - yan * 0.5):
        c.saveState()
        c.translate(xx, cy0 + ic_h / 2)
        c.rotate(90)
        c.drawCentredString(0, -2, "glue")
        c.restoreState()
    # sayfa ustu not
    c.setFillColor(HexColor("#7A7A7A"))
    c.setFont("Mont-R", 8)
    O.makas(c, 0.75 * inch, H - 0.62 * inch)
    c.drawString(0.75 * inch + 14, H - 0.6 * inch,
                 baslik_metin or "Cut on the dashed line. Fold on the dotted lines with the printed side out.")
    return (cx0, cy0, ic_w, ic_h)


def icerik_sayfasi(c, W, H, sym_k, oran, baslik_metin, icerik, adimlar, notlar):
    """'What's inside' (sayfa listesi) + nasil kullanilir + yazdirma ipuclari tek sayfada."""
    O.sayfa_zemin(c, W, H, BEYAZ)
    O.sembol_ciz(c, sym_k, oran, W / 2, H - 1.0 * inch, yukseklik=0.75 * inch)
    baslik(c, W, H - 1.95 * inch, sym_k, baslik_metin, boy=26)
    x = 1.0 * inch
    maxw = W - 2 * x
    y = H - 2.6 * inch
    altin_yazi(c, sym_k, "WHAT'S INSIDE", "Mont-SB", 8.5, x, y, hiza="sol", aralik=2.2)
    y -= 0.25 * inch
    c.setFont("Mont-R", 9.6)
    yar = maxw / 2
    n = math.ceil(len(icerik) / 2)
    for i, (no, ad) in enumerate(icerik):
        kx = x + (0 if i < n else yar)
        ky = y - (i % n) * 13.5
        c.setFillColor(O.MUREKKEP)
        c.setFont("Mont-SB", 9.6)
        c.drawString(kx, ky, no)
        c.setFont("Mont-R", 9.6)
        c.drawString(kx + 0.42 * inch, ky, ad)
    y -= n * 13.5 + 0.2 * inch
    altin_yazi(c, sym_k, "HOW TO USE", "Mont-SB", 8.5, x, y, hiza="sol", aralik=2.2)
    y -= 0.24 * inch
    for i, m in enumerate(adimlar, 1):
        altin_yazi(c, sym_k, str(i), "Mont-SB", RAKAM_PT, x + 4, y, hiza="sol", aci=RAKAM_ACI)
        y = paragraf(c, m, "Mont-R", 9.8, x + 0.3 * inch, y, maxw - 0.3 * inch, satir=1.35) - 4
    y -= 0.12 * inch
    altin_yazi(c, sym_k, "PRINTING TIPS", "Mont-SB", 8.5, x, y, hiza="sol", aralik=2.2)
    y -= 0.22 * inch
    for nn in notlar:
        c.setFillColor(O.MUREKKEP)
        c.circle(x + 3, y + 3, 1.3, stroke=0, fill=1)
        y = paragraf(c, nn, "Mont-R", 9, x + 0.18 * inch, y, maxw - 0.18 * inch, renk=YAZI_GRI, satir=1.35) - 3
    if y < 0.55 * inch:
        raise ValueError(f"icerik sayfasi tasti (y={y:.1f})")


def burc_sayfasi(c, W, H, sym_b, oran, a, b, gorunen, alt_baslik, liste_baslik, liste, notlar):
    """Ciftin sayfasi: buyuk sembol, iki burcun kisa tanimi, oge cumlesi, cifte ozel liste (2 sutun) + notlar."""
    O.sayfa_zemin(c, W, H, BEYAZ)
    O.sembol_ciz(c, sym_b, oran, W / 2, H - 1.95 * inch, yukseklik=2.4 * inch, genislik=W * 0.44)
    altin_yazi(c, sym_b, "YOUR SIGNS", "Mont-SB", 9, W / 2, H - 3.55 * inch, aralik=2.6)
    c.setFillColor(O.MUREKKEP)
    c.setFont("Corm-SB", 34)
    c.drawCentredString(W / 2, H - 4.05 * inch, gorunen)
    y = paragraf(c, alt_baslik, "Corm-SBI", 16, W / 2, H - 4.5 * inch, W - 2.2 * inch, hiza="orta", satir=1.22)
    col_w = (W - 1.8 * inch) / 2
    ust = y - 0.32 * inch
    sira = [a, b] if a != b else [a]
    en_alt = ust
    for i, k in enumerate(sira):
        d = BURC[k]
        cx = W / 2 if len(sira) == 1 else (0.9 * inch + col_w / 2 + i * col_w)
        yy = ust
        altin_yazi(c, sym_b, d["ad"].upper(), "Mont-SB", 12, cx, yy, aralik=2.8)
        yy -= 18
        c.setFillColor(YAZI_GRI)
        c.setFont("Mont-R", 9)
        hayvan = "The " + d["hayvan"].split(" ", 1)[1].title()
        c.drawCentredString(cx, yy, f"{hayvan}  ·  {d['oge']} sign  ·  {d['tarih']}")
        yy -= 22
        yy = paragraf(c, f"{d['ozellik'][0].upper()}{d['ozellik'][1:]}.", "Corm-SBI", 15.5, cx, yy, col_w - 0.3 * inch,
                      hiza="orta", satir=1.2)
        yy = paragraf(c, "Loves " + ", ".join(d["sever"][:-1]) + " and " + d["sever"][-1] + ".", "Mont-R", 9.6, cx,
                      yy - 2, col_w - 0.3 * inch, renk=YAZI_GRI, hiza="orta", satir=1.4)
        en_alt = min(en_alt, yy)
    y = en_alt - 0.12 * inch
    altin_hat(c, sym_b, W / 2 - 0.6 * inch, y, W / 2 + 0.6 * inch, 0.6)
    y -= 0.34 * inch
    altin_yazi(c, sym_b, liste_baslik.upper(), "Mont-SB", 9, W / 2, y, aralik=2.4)
    y -= 0.32 * inch
    n = (len(liste) + 1) // 2
    lx = [1.15 * inch, W / 2 + 0.15 * inch]
    for i, m in enumerate(liste):
        kx, ky = lx[i // n], y - (i % n) * 21
        madde_imi(c, kx, ky + 3.5, 1.8)
        c.setFillColor(O.MUREKKEP)
        c.setFont("Corm-SBI", 13.5)
        c.drawString(kx + 9, ky, m)
    y -= n * 21 + 0.12 * inch
    for s in notlar:
        y = paragraf(c, s, "Mont-R", 9.6, W / 2, y, W - 2.4 * inch, renk=YAZI_GRI, hiza="orta", satir=1.35) - 4
    if y < 0.55 * inch:
        raise ValueError(f"burc sayfasi tasti (y={y:.1f})")


def takip_sayfasi(c, W, H, sym_k, baslik_metin, ust_yazi, kolonlar, satir_sayisi, alan_on="t"):
    """Takip listesi: kolon basliklari + satirlar + kutucuk."""
    O.sayfa_zemin(c, W, H, BEYAZ)
    baslik(c, W, H - 1.15 * inch, sym_k, baslik_metin, ust_yazi=ust_yazi, boy=26)
    x0, x1 = 0.85 * inch, W - 0.85 * inch
    y = H - 1.85 * inch
    toplam = sum(k[1] for k in kolonlar)
    xs = [x0]
    for _, oran_k in kolonlar:
        xs.append(xs[-1] + (x1 - x0) * oran_k / toplam)
    for (ad, _), xa in zip(kolonlar, xs):
        altin_yazi(c, sym_k, ad.upper(), "Mont-SB", 7.6, xa + 4, y, hiza="sol", aralik=1.6)
    y -= 0.12 * inch
    sh = (y - 0.75 * inch) / satir_sayisi
    c.setLineWidth(0.5)
    for i in range(satir_sayisi):
        yy = y - (i + 1) * sh
        c.setStrokeColor(ACIK_CIZGI)
        c.line(x0, yy, x1, yy)
        c.setStrokeColor(SATIR_CIZGI)
        bx = (xs[1] + xs[2]) / 2 - sh * 0.25
        c.rect(bx, yy + sh * 0.25, sh * 0.5, sh * 0.5, stroke=1, fill=0)
    return xs, y, sh
