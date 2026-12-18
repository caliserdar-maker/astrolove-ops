# Once / sonra yan yana kirpimlar (tam boy piksel, 1:1): her oge ve ayni olcekte ana sembol parcasi. Konumlar uretim alfasindan (z, K).
# Kullanim: yanyana.py ONCE.jpg SONRA.jpg ALFA.npz CIKTI_KLASOR ETIKET [BASLIK]  (BASLIK verilmezse: once = bugunku uretim, sonra = doku esleme)
import sys, os, numpy as np
from PIL import Image, ImageDraw, ImageFont
Image.MAX_IMAGE_PIXELS = None
o_, s_, zp, od, et = sys.argv[1:6]; BAS = sys.argv[6] if len(sys.argv) > 6 else 'SOL: once (bugunku uretim)   SAG: sonra (doku esleme)'
O = Image.open(o_).convert('RGB'); S = Image.open(s_).convert('RGB')
z = np.load(zp); K = {str(a): (int(x), int(y)) for (x, y), a in zip(z['_konum'], z['_ad'])}
def kutu(ad, pay=40):
    x, y = K[ad]; h, w = z[ad].shape; ys, xs = np.where(z[ad] > 10)
    return (x + xs.min() - pay, y + ys.min() - pay, x + xs.max() + pay, y + ys.max() + pay)
xa, ya = K['ana']; ha, wa = z['ana'].shape
parca = {'sembol (ana, orta)': (xa + wa // 2 - 450, ya + ha // 2 - 450, xa + wa // 2 + 450, ya + ha // 2 + 450)}
for ad, et_ in (('kucuk1', 'burc 1'), ('kucuk2', 'burc 2'), ('isim1', 'isim 1'), ('sonsuz', 'sonsuz'), ('isim2', 'isim 2'), ('tagline', 'soz')):
    if ad in K: parca[et_] = kutu(ad)
if 'cember' in K:
    x, y = K['cember']; h, w = z['cember'].shape; parca['eclips yayi (ust)'] = (x + w // 2 - 900, y - 40, x + w // 2 + 900, y + 260)
os.makedirs(od, exist_ok=True)
try: F = ImageFont.truetype('DejaVuSans.ttf', 40)
except Exception: F = ImageFont.load_default()
satir = []
for et_, b in parca.items():
    a, c = O.crop(b), S.crop(b)
    t = Image.new('RGB', (a.width * 2 + 60, a.height + 70), 'white'); d = ImageDraw.Draw(t)
    d.text((10, 10), f'{et_}   {BAS}', fill='black', font=F)
    t.paste(a, (10, 60)); t.paste(c, (a.width + 50, 60)); satir.append(t)
    t.save(f'{od}/{et}_{et_.split()[0]}_{"_".join(et_.split()[1:]) or "x"}.jpg'.replace('(', '').replace(')', '').replace(',', ''), quality=95, subsampling=0)
W = max(t.width for t in satir); H = sum(t.height for t in satir)
G = Image.new('RGB', (W, H), 'white'); y = 0
for t in satir: G.paste(t, (0, y)); y += t.height
G.save(f'{od}/{et}_HEPSI_once_sonra.jpg', quality=93, subsampling=0)
