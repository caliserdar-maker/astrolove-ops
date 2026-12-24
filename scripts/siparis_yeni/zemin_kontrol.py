#!/usr/bin/env python3
"""ZEMIN KAPISI: halkali ya da lekeli gorsel gecmez.  python3 zemin_kontrol.py [--olcum] DOSYA...  (cikis 0: hepsi gecti)
Gorsel musterinin gorecegi gibi 1140 px'e kucultulur, zayif (6 bit) ekrana ve JPG 85 + ekrana dusurulur; koyu gecis alaninda, dokudan genis (5 px'lik ortalama) sapma olculur (Lab dE).
Halka genis bir basamaktir, kalir; ince doku ortalamada silinir. Leke: gorselin kendisinde orta boy parlaklik bulutu. Ekran benzetimi varsayimdir."""
import io, sys
import numpy as np, cv2
from PIL import Image
HALKA, LEKE = .65, .08               # olculen: begenilen .35-.60 / en cok .067; reddedilen uc deneme halkada .70 ve ustu (tam poster), leke .084-.118
KUM = 2.05                           # onaylanan en cok 1,84, aractan cikan 1,92; Merkez'in kumlu buldugu gorseller 2,09-2,26
EKRAN = 1140
_Y = np.array([.299, .587, .114], np.float32)


def _lab(a):
    return cv2.cvtColor(np.clip(a, 0, 255).astype(np.float32) / 255, cv2.COLOR_RGB2LAB)


def _ekran(a):
    return np.round(a.astype(np.float32) / 255 * 63) / 63 * 255


def _kucult(a):
    return a if a.shape[1] <= EKRAN else cv2.resize(a, (EKRAN, max(1, round(a.shape[0] * EKRAN / a.shape[1]))), interpolation=cv2.INTER_AREA if a.shape[1] > 2 * EKRAN else cv2.INTER_LINEAR)


def _alan(a):
    """koyu gecis: ogelerden uzak, tek renk degil. Dokulu zemin de girer"""
    b = cv2.GaussianBlur(a, (0, 0), 1.5); k = lambda n: np.ones((n, n), np.uint8)
    ar = lambda x, n: cv2.subtract(cv2.dilate(x, k(n)), cv2.erode(x, k(n))).max(2)
    m = ((ar(b, 9) <= 9) & (b.max(2) < 110)).astype(np.uint8); m = cv2.erode(m, k(7)); s = cv2.GaussianBlur(a, (0, 0), 6)
    return m & (ar(s, 61) >= 2).astype(np.uint8)


def halka(a):
    k = _kucult(a); m = _alan(k); n = int(m.sum())
    if n < 4000:
        return None, None, n
    f = m.astype(np.float32); g = cv2.GaussianBlur(f, (0, 0), 5) + 1e-4; ort = lambda x: cv2.GaussianBlur(x.astype(np.float32) * f[..., None], (0, 0), 5) / g[..., None]
    ref = _lab(ort(k)); b = io.BytesIO(); Image.fromarray(a).save(b, "JPEG", quality=85); j = _kucult(np.asarray(Image.open(b).convert("RGB"))); o = []
    for x in (_ekran(k), _ekran(j)):
        o.append(float(np.sqrt(((_lab(ort(x)) - ref) ** 2).sum(2)[m > 0].mean())))
    # leke: gorselin KENDISINDE 5-20 px'lik (1140 ende) parlaklik bulutu; doku ve genis isik gecisi disarida kalir
    u = lambda s: cv2.GaussianBlur((k.astype(np.float32) @ _Y) * f, (0, 0), s) / (cv2.GaussianBlur(f, (0, 0), s) + 1e-4)
    d = u(5) - u(14); d -= cv2.GaussianBlur(d * f, (0, 0), 9) / (cv2.GaussianBlur(f, (0, 0), 9) + 1e-4); ic = cv2.erode(m, np.ones((15, 15), np.uint8)); c, e, st, _ = cv2.connectedComponentsWithStats(ic); ic = np.isin(e, [i for i in range(1, c) if st[i, 4] >= 50000])      # kucuk posterde isigin kendi egimi leke sanilir: yalniz genis alan
    return max(o), float(d[ic].std()) if ic.sum() > 2000 else None, n


def kum(a):
    """ekranda gorunen doku gucu (basamak): 1140 ende, koyu gecis icinde 3 pikselden ince parlaklik oynamasi; en kumlu %10'luk bolge"""
    k = _kucult(a); m = _alan(k)
    if m.sum() < 4000:
        return None
    y = k.astype(np.float32) @ _Y; d = (y - cv2.GaussianBlur(y, (0, 0), 3)) ** 2; f = m.astype(np.float32); g = cv2.GaussianBlur(f, (0, 0), 12); v = np.sqrt(cv2.GaussianBlur(d * f, (0, 0), 12) / (g + 1e-4))
    return float(np.percentile(v[(m > 0) & (g > .5)], 90)) if ((m > 0) & (g > .5)).any() else None


def koyu_renkli(a):
    """magaza zemini gibi koyu ve cok doygun piksel sayisi (1140 ende): bu varsa isaret aranir"""
    from puruzsuz import doygun
    k = _kucult(a); b = cv2.GaussianBlur(k, (0, 0), 3).astype(np.float32); return int(((doygun(b) > 0) & (b.max(2) >= 6) & (b.max(2) < 110)).sum())


def kontrol(im, isaret=True):
    """isaret=True: koyu renkli zemin varsa dosya ortak aractan cikmis ve sonradan degismemis olmali.
    isaret=False (or. Etsy'den inen kopya): yalniz olcu; koyu alan kucukse 'olculemedi' ile KALIR"""
    from puruzsuz import isaretli
    a = np.asarray(im.convert("RGB")); h, l, n = halka(a); u = kum(a); r = koyu_renkli(a); i = isaretli(im); neden = []
    if h is not None and h >= HALKA: neden.append("halka")
    if l is not None and l >= LEKE: neden.append("leke")
    if u is not None and u >= KUM: neden.append("kumlu")
    if isaret and i == "bozuk": neden.append("hazirlandiktan sonra degismis")
    if isaret and r >= 1500 and i is False: neden.append("isaret yok")
    if not isaret and r >= 1500 and n < 100000: neden.append("olculemedi: koyu alan kucuk")
    y = lambda x: None if x is None else round(x, 3)
    return dict(gecti=not neden, neden=", ".join(neden), halka=y(h), leke=y(l), kum=y(u), isaret=i, alan=n, koyu=r)


if __name__ == "__main__":
    k = 0; yalniz = "--olcum" in sys.argv; A = [f for f in sys.argv[1:] if f != "--olcum"]      # --olcum: isaret aranmaz (or. Etsy'den inen kopya)
    for f in A:
        s = kontrol(Image.open(f), not yalniz); k |= not s["gecti"]; print("PASS" if s["gecti"] else "FAIL", f.split("/")[-1], s, flush=True)
    sys.exit(bool(k or not A))
