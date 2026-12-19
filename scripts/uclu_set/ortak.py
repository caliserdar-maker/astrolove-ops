"""Fiziksel pilot ortak: poster katmanlari, temiz zemin, yerlestirme. Ucretsiz, yalniz kod (AI yok).
Poster pikselleri degismez; yalniz kirpilir / olceklenir / yer degistirir. Zemin dolgusu yalniz altin ogelerin
altindaki lacivert alani (yumusak gradyan + olculen tane) yeniden kurar."""
import os
import numpy as np
import cv2
from PIL import Image

Image.MAX_IMAGE_PIXELS = None
import yol  # noqa: E402  (depo kopyasi: yollar ve cift yol.py'den; varsayilan laptop duzeni)
KOK = yol.KOK
KAYNAK = os.path.join(KOK, 'kaynak')
POSTER = os.path.join(KAYNAK, f'{yol.cift()}_7200x10800.jpg')
ANA = os.path.join(KAYNAK, f'{yol.cift()}_ana.png')
ANA_JSON = {"x": 1804, "y": 2609, "w": 3596, "h": 3390}   # PISCES_SCORPIO_ana.png.json (poster koordinati)
ESIK_R = 6
GENIS = 30
TANE_STD = np.array([1.37, 1.43, 2.20], np.float32)   # temiz zemin yuksek gecirgen std (olculdu, y 9500-10000)


def poster():
    return np.asarray(Image.open(POSTER).convert('RGB'))


def bilesenler(im):
    """R > ESIK_R baglantili bilesenler; buyuk olanlar (w veya h > 200) icerik. Ad: konuma gore."""
    m = (im[..., 0] > ESIK_R).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(m, 8)
    ad = {}
    for i in range(1, n):
        x, y, w, h, a = st[i]
        if max(w, h) <= 200:
            continue
        cx, cy = x + w / 2, y + h / 2
        if w > 5000:
            k = 'yay'
        elif 2600 < y < 3000 and w > 3000:
            k = 'cift'
        elif 6600 < y < 6900:
            k = 'isaret_sol' if cx < 3600 else 'isaret_sag'
        elif 7600 < y < 7900:
            k = 'isim_sol' if cx < 3000 else ('isim_sag' if cx > 4200 else 'sonsuz')
        elif 8900 < y < 9100:
            k = 'slogan'
        else:
            continue
        ad.setdefault(k, []).append(i)
    return lab, ad


def maske(lab, ad, adlar, genis=GENIS):
    ids = [i for k in adlar for i in ad.get(k, [])]
    m = np.isin(lab, ids).astype(np.uint8)
    if genis:
        m = cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * genis + 1, 2 * genis + 1)))
    return m


def _doldur(im, m, f=8):
    """Maskeli bolgeyi kucuk olcekte normalize konvolusyonla doldur, buyut."""
    H, W = m.shape
    w = 1.0 - m.astype(np.float32)
    x = im.astype(np.float32)
    ks = (W // f, H // f)
    xs = cv2.resize(x * w[..., None], ks, interpolation=cv2.INTER_AREA)
    ws = cv2.resize(w, ks, interpolation=cv2.INTER_AREA)
    sonuc = np.zeros_like(xs)
    kalan = ws < 0.999
    ort = xs / np.maximum(ws, 1e-6)[..., None]
    sonuc[~kalan] = ort[~kalan]
    for s in (4, 8, 16, 32, 64, 128):
        a = cv2.GaussianBlur(xs, (0, 0), s)
        b = cv2.GaussianBlur(ws, (0, 0), s)
        tahmin = a / np.maximum(b, 1e-6)[..., None]
        doldur = kalan & (b > 0.02)
        sonuc[doldur] = tahmin[doldur]
        kalan = kalan & ~doldur
        if not kalan.any():
            break
    sonuc = cv2.GaussianBlur(sonuc, (0, 0), 1.5)
    return cv2.resize(sonuc, (W, H), interpolation=cv2.INTER_CUBIC)


def tane(shape, tohum=7):
    r = np.random.default_rng(tohum)
    n = r.standard_normal(shape).astype(np.float32)
    n = cv2.GaussianBlur(n, (0, 0), 0.7)
    n /= n.reshape(-1, 3).std(0)
    return n * TANE_STD


def temiz_zemin(im, lab, ad, sil):
    """sil listesindeki ogeleri kaldir; yerine lacivert gradyan + tane."""
    m = maske(lab, ad, sil)
    dolgu = _doldur(im, m) + tane(im.shape)
    yumus = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 8)[..., None]
    yumus = np.clip(yumus * 1.6, 0, 1) * (cv2.dilate(m, np.ones((41, 41), np.uint8))[..., None] > 0)
    out = im.astype(np.float32) * (1 - yumus) + dolgu * yumus
    return np.clip(np.rint(out), 0, 255).astype(np.uint8)


def katman(rgba_yol):
    return Image.open(rgba_yol).convert('RGBA')


def yapistir(taban_np, rgba, cx, cy, yukseklik=None, olcek=None):
    """RGBA katmani (cx, cy) merkezine; yukseklik (px) ya da olcek ile LANCZOS. Alfa ile birlestirir."""
    t = Image.fromarray(taban_np).convert('RGBA')
    w, h = rgba.size
    if yukseklik is not None:
        olcek = yukseklik / h
    if olcek and abs(olcek - 1) > 1e-6:
        rgba = rgba.resize((max(1, round(w * olcek)), max(1, round(h * olcek))), Image.LANCZOS)
    x, y = round(cx - rgba.size[0] / 2), round(cy - rgba.size[1] / 2)
    t.alpha_composite(rgba, (x, y))
    return np.asarray(t.convert('RGB')), olcek


def alfa_bbox(rgba):
    a = np.asarray(rgba)[..., 3]
    ys, xs = np.where(a > 127)
    return xs.min(), ys.min(), xs.max() + 1, ys.max() + 1


def kirp_oran(im, oran_wh, merkez_y):
    """Tam genislik, oran_wh = W/H; dikeyde merkez_y etrafinda kirp."""
    H, W = im.shape[:2]
    h = round(W / oran_wh)
    y0 = int(np.clip(round(merkez_y - h / 2), 0, H - h))
    return im[y0:y0 + h], y0


def kaydet_jpg(np_im, yol, dpi=300, q=95):
    Image.fromarray(np_im).save(yol, quality=q, dpi=(dpi, dpi), subsampling=0)
