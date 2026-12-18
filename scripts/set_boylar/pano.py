"""12 isaret once/sonra kirpim panosu (tam boy, kucultme yok).
Her satir: eski isaret (yeni boya Lanczos ile buyutulmus) | yeni isaret, ayni 640x640 bolge (kenarin en yogun oldugu yer).
Ayrica genel pano: 12 yeni isaret kucuk. Kullanim: python pano.py ESKI_DIR YENI_DIR CIKTI_DIR
"""
import glob, os, sys
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont

Image.MAX_IMAGE_PIXELS = None
ESKI, YENI, CIK = sys.argv[1:4]
ETIKET = sys.argv[4] if len(sys.argv) > 4 else 'eski (buyutulmus)'  # sol sutun etiketi
ONEK = sys.argv[5] if len(sys.argv) > 5 else 'PANO_ONCE_SONRA'
os.makedirs(CIK, exist_ok=True)
K = 640
BG = (17, 22, 48)
try:
    F = ImageFont.truetype('arial.ttf', 30)
except OSError:
    F = ImageFont.load_default()


def zemin(rgba):
    bg = Image.new('RGB', rgba.size, BG)
    bg.paste(rgba, mask=rgba.split()[3])
    return bg


adlar = [os.path.splitext(os.path.basename(p))[0] for p in sorted(glob.glob(os.path.join(YENI, '*.png')))]
satirlar = []
kucuk = []
for ad in adlar:
    yeni = Image.open(os.path.join(YENI, ad + '.png')).convert('RGBA')
    eski = Image.open(os.path.join(ESKI, ad + '.png')).convert('RGBA').resize(yeni.size, Image.LANCZOS)
    a = np.asarray(yeni)[..., 3]
    kenar = cv2.Canny((a > 127).astype(np.uint8) * 255, 50, 150).astype(np.float32)
    yog = cv2.boxFilter(kenar, -1, (K, K), normalize=False)
    h, w = a.shape
    yog[:K // 2] = 0; yog[h - K // 2:] = 0; yog[:, :K // 2] = 0; yog[:, w - K // 2:] = 0
    cy, cx = np.unravel_index(np.argmax(yog), yog.shape)
    kutu = (cx - K // 2, cy - K // 2, cx + K // 2, cy + K // 2)
    s = Image.new('RGB', (2 * K + 30, K + 50), (255, 255, 255))
    s.paste(zemin(eski.crop(kutu)), (0, 50)); s.paste(zemin(yeni.crop(kutu)), (K + 30, 50))
    d = ImageDraw.Draw(s)
    d.text((10, 8), f'{ad}  {ETIKET}', fill=(0, 0, 0), font=F)
    d.text((K + 40, 8), f'{ad}  yeni', fill=(0, 0, 0), font=F)
    satirlar.append(s)
    t = zemin(yeni); t.thumbnail((600, 600), Image.LANCZOS)
    kucuk.append((ad, t))
    print(ad, kutu, flush=True)
for i in range(0, len(satirlar), 4):
    grup = satirlar[i:i + 4]
    p = Image.new('RGB', (grup[0].size[0], sum(g.size[1] + 20 for g in grup)), (255, 255, 255))
    y = 0
    for g in grup:
        p.paste(g, (0, y)); y += g.size[1] + 20
    p.save(os.path.join(CIK, f'{ONEK}_{i // 4 + 1}.jpg'), quality=92, subsampling=0)
g = Image.new('RGB', (4 * 620, 3 * 660), (255, 255, 255))
d = ImageDraw.Draw(g)
for j, (ad, t) in enumerate(kucuk):
    x, y = (j % 4) * 620 + 10, (j // 4) * 660 + 50
    bg = Image.new('RGB', (600, 600), BG); bg.paste(t, ((600 - t.size[0]) // 2, (600 - t.size[1]) // 2))
    g.paste(bg, (x, y)); d.text((x, y - 40), ad, fill=(0, 0, 0), font=F)
g.save(os.path.join(CIK, 'PANO_12_ISARET_GENEL.jpg'), quality=90)
