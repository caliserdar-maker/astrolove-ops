"""Set of 3 denemesi gorselleri: kaydedilmis panellerden (deneme18/panel/*.png)
Y?_<bos|yazili>.jpg = tam kare duvar gorunumu (2400x2400, yazi bandi / cerceve yok),
Y?_<bos|yazili>_duz.jpg = duz uclu, KARSILASTIRMA.jpg = tum yerlesimler (sol bos, sag yazili; ust duvar, alt duz)."""
import os
import numpy as np
from PIL import Image, ImageDraw, ImageFont
import mockup

import yol  # noqa: E402
KOK = yol.KOK
OUT = os.path.join(KOK, 'deneme18')
P = os.path.join(OUT, 'panel')
BOY = {'Y1': [(11, 14)] * 3, 'Y2': [(11, 14)] * 3, 'Y3': [(8, 10), (11, 14), (8, 10)], 'Y4': [(11, 14)] * 3,
       'Y5': [(14, 11)] * 3, 'Y6': [(11, 14)] * 3, 'Y7': [(11, 14)] * 3}
ACIK = {'Y1': 'Mevcut yerlesim', 'Y2': 'Tek buyuk yay', 'Y3': 'Orta buyuk, yanlar kucuk', 'Y4': 'Madalyon (halka ustte, yazi altta)',
        'Y5': 'Dikey (3 yatay baski alt alta)', 'Y6': 'Yay yalniz ortada', 'Y7': 'Kucaklayan yaylar (oneri)'}


def duvar_kare(pin, dikey, S=2400):
    img = mockup.duvar(S, S)
    if dikey:
        px = S * 0.80 / (sum(p[2] for p in pin) + 2 * 1.5)
        g = 1.5 * px
        y = (S - (sum(p[2] for p in pin) * px + 2 * g)) / 2
        kut = []
        for im, gi, yi in pin:
            w, h = gi * px, yi * px
            kut.append((int(S / 2 - w / 2), int(y), int(S / 2 + w / 2), int(y + h))); y += h + g
    else:
        px = S * 0.86 / (sum(p[1] for p in pin) + 2 * 1.6)
        g = 1.6 * px
        x = (S - (sum(p[1] for p in pin) * px + 2 * g)) / 2
        kut = []
        for im, gi, yi in pin:
            w, h = gi * px, yi * px
            kut.append((int(x), int(S * 0.46 - h / 2), int(x + w), int(S * 0.46 + h / 2))); x += w + g
    img *= mockup.golge(S, S, kut, kayma=(8, 12), blur=14, guc=0.35)[..., None]
    for (x0, y0, x1, y1), (im, _, _) in zip(kut, pin):
        img[y0:y1, x0:x1] = np.asarray(Image.fromarray(im).resize((x1 - x0, y1 - y0), Image.LANCZOS)).astype(np.float32)
    return np.clip(np.rint(img), 0, 255).astype(np.uint8)


def duz(pin, dikey, yuk=1100):
    g = 30
    if dikey:
        px = yuk / 11
        ims = [np.asarray(Image.fromarray(im).resize((int(gi * px), int(yi * px)), Image.LANCZOS)) for im, gi, yi in pin]
        Wt = max(i.shape[1] for i in ims) + 2 * g; Ht = sum(i.shape[0] for i in ims) + 4 * g
        c = np.full((Ht, Wt, 3), 245, np.uint8); y = g
        for i in ims:
            x = (Wt - i.shape[1]) // 2; c[y:y + i.shape[0], x:x + i.shape[1]] = i; y += i.shape[0] + g
        return c
    px = yuk / 14
    ims = [np.asarray(Image.fromarray(im).resize((int(gi * px), int(yi * px)), Image.LANCZOS)) for im, gi, yi in pin]
    Ht = max(i.shape[0] for i in ims) + 2 * g; Wt = sum(i.shape[1] for i in ims) + 4 * g
    c = np.full((Ht, Wt, 3), 245, np.uint8); x = g
    for i in ims:
        y = (Ht - i.shape[0]) // 2; c[y:y + i.shape[0], x:x + i.shape[1]] = i; x += i.shape[1] + g
    return c


def sigdir(im, W, H):
    r = min(W / im.shape[1], H / im.shape[0])
    k = np.asarray(Image.fromarray(im).resize((int(im.shape[1] * r), int(im.shape[0] * r)), Image.LANCZOS))
    c = np.full((H, W, 3), 255, np.uint8)
    y, x = (H - k.shape[0]) // 2, (W - k.shape[1]) // 2
    c[y:y + k.shape[0], x:x + k.shape[1]] = k
    return c


if __name__ == '__main__':
    ft = ImageFont.truetype(yol.etiket_font(), 34)
    ft2 = ImageFont.truetype(yol.etiket_font(False), 26)
    T = 640
    satirlar = []
    for k, boy in BOY.items():
        dikey = k == 'Y5'
        hucre = []
        for ek in ('bos', 'yazili'):
            ims = [np.asarray(Image.open(os.path.join(P, f'{k}_{ek}_{r}.png')).convert('RGB')) for r in ('sol', 'orta', 'sag')]
            pin = [(im, b[0], b[1]) for im, b in zip(ims, boy)]
            dv = duvar_kare(pin, dikey)
            dz = duz(pin, dikey)
            Image.fromarray(dv).save(os.path.join(OUT, f'{k}_{ek}.jpg'), quality=90)
            Image.fromarray(dz).save(os.path.join(OUT, f'{k}_{ek}_duz.jpg'), quality=90)
            hucre += [sigdir(dv, T, T), sigdir(dz, T, T)]
            print(k, ek, flush=True)
        row = np.full((T + 60, 4 * T + 3 * 16, 3), 255, np.uint8)
        for i, h in enumerate(hucre):
            row[60:, i * (T + 16):i * (T + 16) + T] = h
        im = Image.fromarray(row); d = ImageDraw.Draw(im)
        d.text((8, 10), f'{k}  {ACIK[k]}', font=ft, fill=(20, 20, 20))
        d.text((2 * (T + 16) + 8, 16), 'sag yari: yazili', font=ft2, fill=(90, 90, 90))
        satirlar.append(np.asarray(im))
    pano = np.vstack([np.vstack([r, np.full((24, r.shape[1], 3), 255, np.uint8)]) for r in satirlar])
    Image.fromarray(pano).save(os.path.join(OUT, 'KARSILASTIRMA.jpg'), quality=88)
    print('pano', pano.shape)
