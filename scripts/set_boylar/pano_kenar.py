"""1:1 kenar ve govde kontrol panosu: her isaret set zemininde (lacivert 2,14,57), olceksiz 500x500 iki kirpim.

Kirpim 1: kenar uzunlugu en fazla olan pencere (kenar halkasi, hale, uc ve kose). Kirpim 2: govde alani en fazla
olan pencere (leke dizisi, bant, kumlanma). 4 isaret bir panoda: PANO_KENAR_1-3.jpg.
Kullanim: python pano_kenar.py ISARET_DIR CIKTI_DIR
"""
import os, sys
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont

ZEMIN = (2, 14, 57, 255)
K = 500


def pencere(skor, k=K):
    ii = cv2.integral(skor.astype(np.float64))
    H, W = skor.shape
    t = ii[k:, k:] - ii[:-k, k:] - ii[k:, :-k] + ii[:-k, :-k]
    y, x = np.unravel_index(np.argmax(t[:H - k + 1, :W - k + 1]), t[:H - k + 1, :W - k + 1].shape)
    return int(x), int(y)


src, out = sys.argv[1], sys.argv[2]
os.makedirs(out, exist_ok=True)
adlar = sorted(f[:-4] for f in os.listdir(src) if f.endswith('.png'))
try:
    font = ImageFont.truetype('arial.ttf', 24)
except Exception:
    font = ImageFont.load_default()
satirlar = []
for ad in adlar:
    im = Image.open(os.path.join(src, ad + '.png')).convert('RGBA')
    a = np.array(im)[..., 3] >= 128
    kenar = cv2.morphologyEx(a.astype(np.uint8), cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8)) > 0
    ic = cv2.erode(a.astype(np.uint8), np.ones((31, 31), np.uint8)) > 0
    bg = Image.new('RGBA', im.size, ZEMIN)
    bg.alpha_composite(im)
    bg = bg.convert('RGB')
    x1, y1 = pencere(kenar)
    x2, y2 = pencere(ic)
    r = Image.new('RGB', (2 * K + 30, K + 40), 'white')
    d = ImageDraw.Draw(r)
    d.text((5, 6), f'{ad}  1:1  kenar ({x1},{y1})  |  govde ({x2},{y2})', fill='black', font=font)
    r.paste(bg.crop((x1, y1, x1 + K, y1 + K)), (0, 40))
    r.paste(bg.crop((x2, y2, x2 + K, y2 + K)), (K + 30, 40))
    satirlar.append(r)
    print(ad, (x1, y1), (x2, y2), flush=True)
for i in range(0, len(satirlar), 4):
    grup = satirlar[i:i + 4]
    P = Image.new('RGB', (grup[0].width, sum(g.height + 10 for g in grup)), 'white')
    y = 0
    for g in grup:
        P.paste(g, (0, y))
        y += g.height + 10
    P.save(os.path.join(out, f'PANO_KENAR_{i // 4 + 1}.jpg'), quality=92)
