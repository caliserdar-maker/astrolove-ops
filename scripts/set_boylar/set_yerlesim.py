"""Set of 2 / Set of 3 panelleri yeni oranlarda (4:5, 3:4, 2:3, A) — PISCES_SCORPIO ornek.
Yerlesim kurali Set of 2 V2 (u2/fiziksel/kod/set2_v2.py; isaret uret_baski SIGN_H/MERKEZ, imza IMZA_H2 1530 / y 7300):
 - Set of 2 paneli: buyuk burc isareti (alfa yuksekligi 2070, merkez 3602,4304) + alttaki kucuk ozgun cift sembolu
   (imza, yukseklik 1530, merkez 3600,7300; set2_v2 degerleri).
 - Set of 3: sol burc, orta ozgun cift sembolu (kendi boyu, merkez 3602,4304), sag burc.
 - Dikey kirpim: icerik merkezi y=4800; panel posterden tasarsa kirpim poster icine kaydirilir.
Isaretler: yeni yuksek cozunurluklu isaretler (kod/isaret_hr.py). Bellek: yalniz oge bolgesi RGBA'ya cevrilir.
Kullanim: python set_yerlesim.py ZEMIN.png ISARET_DIR ANA.png CIKTI_DIR
"""
import json, os, sys
import numpy as np
import cv2
from PIL import Image

Image.MAX_IMAGE_PIXELS = None
ZEMIN, ISD, ANA, CIK = sys.argv[1:5]
os.makedirs(CIK, exist_ok=True)
MERKEZ = (3602, 4304)
SIGN_H = 2070
IMZA = (3600, 7300, 1530)
YC = 4800
# oran -> (temsilci boy, W, H, saglayici yer tutucu px)
ORANLAR = {
    '4x5': ('16x20', 4818, 6018),
    '3x4': ('18x24', 5418, 7218),
    '2x3': ('16x24', 4818, 7218),
    'A': ('A2', 4950, 7020),
}


def bbox_kirp(rgba, pad=8):
    a = np.asarray(rgba)[..., 3]
    ys, xs = np.nonzero(a > 127)
    x0, y0, x1, y1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
    return rgba.crop((max(0, x0 - pad), max(0, y0 - pad), min(rgba.size[0], x1 + pad), min(rgba.size[1], y1 + pad))), (y1 - y0)


def yapistir(out, rgba, cx, cy, olcek):
    w, h = rgba.size
    r = rgba.resize((max(1, round(w * olcek)), max(1, round(h * olcek))), Image.LANCZOS)
    x, y = round(cx - r.size[0] / 2), round(cy - r.size[1] / 2)
    H, W = out.shape[:2]
    xa, ya, xb, yb = max(0, x), max(0, y), min(W, x + r.size[0]), min(H, y + r.size[1])
    bol = Image.fromarray(out[ya:yb, xa:xb]).convert('RGBA')
    bol.alpha_composite(r.crop((xa - x, ya - y, xb - x, yb - y)))
    out[ya:yb, xa:xb] = np.asarray(bol.convert('RGB'))
    return out


def panel(zemin, ogeler, W, H):
    rh = 7200 * H / W
    ya = int(round(min(max(YC - rh / 2, 0), 10800 - rh)))
    yb = int(round(ya + rh))
    s = W / 7200
    out = cv2.resize(zemin[ya:yb], (W, H), interpolation=cv2.INTER_AREA)
    bilgi = []
    for ad, rgba, cx, cy, hp in ogeler:
        k, bh = bbox_kirp(rgba)
        olc = hp * s / bh
        out = yapistir(out, k, cx * s, (cy - ya) * s, olc)
        bilgi.append(dict(oge=ad, alfa_h_px=round(hp * s), olcek=round(olc, 3),
                          etkin_dpi=round(300 / olc) if olc > 1 else 300, kaynak_dpi_esdeger=round(300 / olc)))
    return out, bilgi, (ya, yb)


def kaydet(out, yol):
    Image.fromarray(out).save(yol, quality=93, dpi=(300, 300), subsampling=0)


if __name__ == '__main__':
    z = np.asarray(Image.open(ZEMIN).convert('RGB'))
    sign = {b: Image.open(os.path.join(ISD, f'{b}.png')).convert('RGBA') for b in ('PISCES', 'SCORPIO')}
    ana = Image.open(ANA).convert('RGBA')
    _, ah = bbox_kirp(ana)
    kayit = {}
    for oran, (boy, W, H) in ORANLAR.items():
        for b in ('PISCES', 'SCORPIO'):
            out, bilgi, yy = panel(z, [('isaret', sign[b], MERKEZ[0], MERKEZ[1], SIGN_H), ('imza', ana, IMZA[0], IMZA[1], IMZA[2])], W, H)
            ad = f'SET2_{b}_{oran}_{boy}_{W}x{H}.jpg'
            kaydet(out, os.path.join(CIK, ad)); kayit[ad] = dict(bilgi=bilgi, poster_y=yy); print(ad, bilgi, flush=True)
            del out
        for b, og in (('PISCES', [('isaret', sign['PISCES'], MERKEZ[0], MERKEZ[1], SIGN_H)]),
                      ('CIFT', [('cift_sembol', ana, MERKEZ[0], MERKEZ[1], ah)]),
                      ('SCORPIO', [('isaret', sign['SCORPIO'], MERKEZ[0], MERKEZ[1], SIGN_H)])):
            out, bilgi, yy = panel(z, og, W, H)
            ad = f'SET3_{b}_{oran}_{boy}_{W}x{H}.jpg'
            kaydet(out, os.path.join(CIK, ad)); kayit[ad] = dict(bilgi=bilgi, poster_y=yy); print(ad, bilgi, flush=True)
            del out
    # 24x36 (en buyuk boy): yalniz isaret bolgesi 300 dpi tam boy kirpim (bellek), Today's Graphics 7218x10818
    W, H = 7218, 10818
    s = W / 7200
    rh = 7200 * H / W
    ya = int(round(min(max(YC - rh / 2, 0), 10800 - rh)))
    for b in ('PISCES', 'SCORPIO'):
        k, bh = bbox_kirp(sign[b])
        olc = SIGN_H * s / bh
        r = k.resize((round(k.size[0] * olc), round(k.size[1] * olc)), Image.LANCZOS)
        cx, cy = MERKEZ[0] * s, (MERKEZ[1] - ya) * s
        x0, y0 = int(cx - r.size[0] / 2) - 60, int(cy - r.size[1] / 2) - 60
        x1, y1 = x0 + r.size[0] + 120, y0 + r.size[1] + 120
        zb = cv2.resize(z[int(ya + y0 / s):int(ya + y1 / s), int(x0 / s):int(x1 / s)], (x1 - x0, y1 - y0), interpolation=cv2.INTER_CUBIC)
        bol = Image.fromarray(zb).convert('RGBA')
        bol.alpha_composite(r, (int(cx - r.size[0] / 2) - x0, int(cy - r.size[1] / 2) - y0))
        ad = f'KIRP_24x36_{b}_isaret_300dpi.jpg'
        bol.convert('RGB').save(os.path.join(CIK, ad), quality=95, dpi=(300, 300), subsampling=0)
        kayit[ad] = dict(olcek=round(olc, 3), etkin_dpi=round(300 / olc), isaret_h_px=round(SIGN_H * s))
        print(ad, kayit[ad], flush=True)
    json.dump(kayit, open(os.path.join(CIK, 'YERLESIM_KAYIT.json'), 'w'), indent=1)
