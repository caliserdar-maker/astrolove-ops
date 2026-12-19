"""KOPYA (tek burc posteri, 19 Ara 2026): kaynak laptop yerel dosyasi C:/Users/Serdar/astrolove-deneme/u2/kart/altin_ortak.py
(main'de yok). Degisen yalniz: (1) sabit Windows yollari kaldirildi; MD / ONB calisma aninda ayarla() ile verilir, ay_takvim_ornek
main scripts/ay_takvim/ altindan alinir; (2) font() layout_engine=BASIC (yerel tb2 ortaminda raqm KAPALI idi: PIL features.check('raqm')
False; CI'da raqm acik olsa da glif yerlesimi yerel ile ayni kalsin). Algoritma, esik ve sira AYNEN.
--- ozgun docstring ---
Panolar / kart icin ortak YENI ALTIN yolu (KARARLAR_20261218_32): duz renk yazi / cizgi / isaret yerine
astrolove-ops main scripts/ay_takvim/ay_takvim_ornek.py altin yolu (motor siparis-gpt 6da763a: Motor.oge_katman, ChatGPT altin paleti
renk haritasi, renk_uyum hedef = sayfadaki ozgun sembollerin cekirdek Lab ortancasi, boya dis / ic golge).
Ogeler PIL koordinatiyla verilir (d.text origin gibi); k kat cizilir (ornament kurali: buyuk harf x k ~ 298 px; cizgi kalinligi x k ~ 19 px)."""
import math
import sys

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / 'ay_takvim'))
import ay_takvim_ornek as AT  # noqa: E402

MD = None                                                                  # motor_gpt klasoru (ayarla)
ONB = None                                                                 # harita onbellegi (ayarla)
_MT = {}
IC_GOLGE_MIN_YK = 1.5


def ayarla(md, onb):
    global MD, ONB
    MD, ONB = str(md), str(onb)
    _MT.clear()


def motor(cift='PISCES_SCORPIO'):
    if cift not in _MT:
        mt = AT.Motor(MD)
        hr = mt.harita_kur(cift, ONB)
        _MT[cift] = (mt, hr['har'], hr['qa_goz'])
    return _MT[cift]


def lab(rgb):
    return AT.labf(np.asarray(rgb, np.float32).reshape(-1, 3))


def font(yol, px, var=None):
    f = ImageFont.truetype(yol, max(1, int(round(px))), layout_engine=ImageFont.Layout.BASIC)
    if var:
        f.set_variation_by_name(var)
    return f


def _oge(ad, a_k, k, x0, y0, motor_ad='yazi'):
    """a_k: k kat alfa (0-1); (x0, y0): 1x sol ust. a_k boyu k'nin katina pad'lenir."""
    h, w = a_k.shape
    H1, W1 = int(math.ceil(h / k)) + 2, int(math.ceil(w / k)) + 2
    b = np.zeros((H1 * k, W1 * k), np.float32)
    b[k:k + h, k:k + w] = a_k
    A = cv2.resize(b, (W1, H1), interpolation=cv2.INTER_AREA)
    return dict(ad=ad, motor_ad=motor_ad, kaynak=np.clip(np.round(b * 255), 0, 255).astype(np.uint8), k=k, A=A,
                x=int(round(x0)) - 1, y=int(round(y0)) - 1)


class Altin:
    def __init__(self):
        self.ogeler = []

    def yazi(self, ad, metin, yol, px, x, y, var=None):
        """PIL d.text((x, y), metin, font) ile ayni yer; k kat cizim."""
        f1 = font(yol, px, var)
        bb = f1.getbbox('H')
        k = AT.cizim_katsayisi(max(4.0, bb[3] - bb[1]))
        fk = font(yol, px * k, var)
        bk = fk.getbbox(metin)
        m = Image.new('L', (bk[2] - bk[0] + 4 * k, bk[3] - bk[1] + 4 * k), 0)
        ImageDraw.Draw(m).text((2 * k - bk[0], 2 * k - bk[1]), metin, font=fk, fill=255)
        a_k = np.asarray(m, np.float32) / 255.0
        self.ogeler.append(_oge(ad, a_k, k, x + bk[0] / k - 2, y + bk[1] / k - 2))
        return f1

    def ctext(self, ad, cx, y, metin, yol, px, var=None, maxw=None):
        """katalog.ctext / nasil_secilir.c ile ayni: genislik sigmazsa punto 1 azalir; x = cx - textlength / 2."""
        d = ImageDraw.Draw(Image.new('L', (8, 8)))
        f = font(yol, px, var)
        while maxw and d.textlength(metin, font=f) > maxw and px > 10:
            px -= 1
            f = font(yol, px, var)
        w = d.textlength(metin, font=f)
        self.yazi(ad, metin, yol, px, cx - w / 2, y, var)

    def sekil(self, ad, ciz, kutu, kal):
        """ciz(draw, k, ox, oy): k kat cizim fonksiyonu; kutu = 1x (x0, y0, x1, y1); kal = 1x cizgi kalinligi."""
        k = max(1, int(round(19.0 / max(kal, 0.5))))
        x0, y0, x1, y1 = kutu
        W, H = int(math.ceil((x1 - x0) * k)) + 4 * k, int(math.ceil((y1 - y0) * k)) + 4 * k
        m = Image.new('L', (W, H), 0)
        ciz(ImageDraw.Draw(m), k, x0 - 2, y0 - 2)
        self.ogeler.append(_oge(ad, np.asarray(m, np.float32) / 255.0, k, x0 - 2, y0 - 2))

    def isaret(self, ad, burc, kutu_px, cx, cy):
        """tek burc isareti: motor girdi/KUCUK alfasi (posterdeki kucuk burc), 'kucuk1' (VEKTOR) yolu; uzun kenar = kutu_px; merkez (cx, cy)."""
        mt, _, _ = motor()
        sayfa, kk = AT.KUCUK[burc]
        k_ = np.asarray(Image.open(f'{MD}/girdi/{sayfa}.png').convert('L')).astype(np.float32)[kk[1]:kk[3], kk[0]:kk[2]]
        ys, xs = np.nonzero(k_ > 8)
        k_ = k_[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        k8, _ = mt.temizle(np.pad(np.clip(k_, 0, 255).astype(np.uint8), 40))
        a = k8.astype(np.float32) / 255.0
        ys, xs = np.nonzero(a > 0.02)
        a = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        s1 = kutu_px / max(a.shape)
        k = max(1, int(math.ceil(1.0 / s1)))                                  # en az poster olceginde golgele
        sk = s1 * k
        a_k = cv2.resize(a, (max(1, round(a.shape[1] * sk)), max(1, round(a.shape[0] * sk))),
                         interpolation=cv2.INTER_CUBIC if sk > 1 else cv2.INTER_AREA)
        self.ogeler.append(_oge(ad, np.clip(a_k, 0, 1), k, cx - a.shape[1] * s1 / 2, cy - a.shape[0] * s1 / 2, 'kucuk1'))

    def boya_liste(self, Lana, D_ana):
        mt, har, qa_goz = motor()
        b = AT.altin_ogeler(mt, self.ogeler, har, qa_goz, Lana, D_ana)
        for o, bb in zip(self.ogeler, b):                                     # cok ince yazi (1x yari kalinlik < 1,5 px): ic golge cizginin
            if o.get('yari_kal', 9) < IC_GOLGE_MIN_YK:                         # tamamini koyulastiriyor (78 panosu olcumu dE00 2-3,8); ic golge yok
                bb['ic'] = None
                o['ic_golge'] = 'yok (ince)'
        return b

    def boya(self, taban_rgb, Lana, D_ana):
        return AT.boya(np.asarray(taban_rgb), self.boya_liste(Lana, D_ana))

    def zK(self):
        """doku_kapi icin z (alfa uint8) ve K (sol ust)."""
        return ({o['ad']: np.clip(np.round(o['A'] * 255), 0, 255).astype(np.uint8) for o in self.ogeler},
                {o['ad']: (o['x'], o['y']) for o in self.ogeler})


def sembol_ref(paste_list):
    """[(rgba Image, x, y)] -> (Lana, D_ana, cekirdek pikseller): sayfadaki ozgun sembollerin cekirdegi (alfa >= 0,9)."""
    P, D = [], []
    for im, _, _ in paste_list:
        a = np.asarray(im).astype(np.float32)
        P.append(a[..., :3][a[..., 3] >= 229.5])
        D.append(AT.yari_kal(a[..., 3] / 255.0))
    allp = np.concatenate(P)
    return np.median(lab(allp), 0), float(np.median(D))


def olc(img, o, ref_lab, esik=0.9):
    a = np.asarray(img)[o['y']:o['y'] + o['A'].shape[0], o['x']:o['x'] + o['A'].shape[1]].astype(np.float32)
    m = o['A'] >= esik
    if m.sum() < 20:
        return None
    L = lab(a[m])
    med = np.median(L, 0)
    return dict(piksel=int(m.sum()), Lab=[round(float(v), 2) for v in med], L_std=round(float(L[:, 0].std()), 2),
                dE00=round(AT.de00(ref_lab, med), 3))
