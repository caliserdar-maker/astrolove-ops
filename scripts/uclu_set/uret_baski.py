"""Baski dosyalari (300 dpi): kanvas (Roma Imaging bp937 yer tutucu boylari) + Set of 2 / Set of 3 panelleri
(Today's Graphics bp282 yer tutucu boylari). Kullanim: python uret_baski.py [kanvas|set|hepsi]"""
import json, os, sys, time
import numpy as np
import cv2
from PIL import Image
import ortak

Image.MAX_IMAGE_PIXELS = None
CIK = os.path.join(ortak.KOK, 'cikti', 'baski')
os.makedirs(CIK, exist_ok=True)
ZEMIN = os.path.join(ortak.KOK, 'ara', 'zemin_yayli.png')
KAYIT = {}

# Printify katalog yer tutuculari (veri/printify/*_variants.json, 18 Ara okumasi)
KANVAS = {'12x16': (3600, 4800), '16x20': (4800, 6000), '18x24': (5400, 7200), '24x36': (7200, 10800)}
POSTER_TG = {'8x10': (2418, 3018), '11x14': (3318, 4218), '16x20': (4818, 6018)}
PAY_IN = 1.5            # kanvas: yuz kenarindan icerige en az 1,5 in (0,75 in derinlik + 0,75 in guvenli)
ICERIK = (703, 1488, 6500, 9420)   # posterde altin icerik kutusu (yay ust .. slogan alti), olculdu
SIGN_H = 2070           # set paneli: buyuk burc isareti alfa yuksekligi (poster koordinati) = 4:5 panelin ~%23'u
IMZA_H = 850           # set of 2: alttaki kucuk cift sembolu (imza), posterdeki kucuk isaretlerden biraz buyuk
MERKEZ = (3602, 4304)   # cift sembolunun merkezi (ana.png.json)
IMZA_Y = 7075           # posterdeki kucuk isaretlerin dikey merkezi
PANEL_KIRP = (300, 9300)  # set panelleri: poster y araligi (4:5 = 7200x9000), icerik 1488..8110 ortali


def yansit_genislet(im, sol, ust, sag, alt):
    return cv2.copyMakeBorder(im, ust, alt, sol, sag, cv2.BORDER_REFLECT_101)


def kanvas_dosyasi(poster, ad, W, H):
    M = PAY_IN * 300
    cw, ch = ICERIK[2] - ICERIK[0], ICERIK[3] - ICERIK[1]
    s = min((H - 2 * M) / ch, (W - 2 * M) / cw, 1.0)
    if s >= W / 7200 and H / s <= 10800:   # pay zaten saglaniyor: poster genisligi kadar kirp
        s = W / 7200
    cx, cy = (ICERIK[0] + ICERIK[2]) / 2, (ICERIK[1] + ICERIK[3]) / 2
    rw, rh = W / s, H / s
    x0, y0 = cx - rw / 2, cy - rh / 2
    x0i, y0i = int(np.floor(x0)), int(np.floor(y0))
    x1i, y1i = int(np.ceil(x0 + rw)), int(np.ceil(y0 + rh))
    sol, ust = max(0, -x0i), max(0, -y0i)
    sag, alt = max(0, x1i - 7200), max(0, y1i - 10800)
    src = poster
    if sol or ust or sag or alt:
        src = yansit_genislet(poster, sol, ust, sag, alt)
    bol = src[y0i + ust:y1i + ust, x0i + sol:x1i + sol]
    out = cv2.resize(bol, (W, H), interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_LANCZOS4)
    yol = os.path.join(CIK, f'KANVAS_PISCES_SCORPIO_{ad}_{W}x{H}.jpg')
    ortak.kaydet_jpg(out, yol)
    pay = {'ust': round(((ICERIK[1] - y0) * s) / 300, 2), 'alt': round(((y0 + rh - ICERIK[3]) * s) / 300, 2),
           'sol': round(((ICERIK[0] - x0) * s) / 300, 2), 'sag': round(((x0 + rw - ICERIK[2]) * s) / 300, 2)}
    KAYIT[os.path.basename(yol)] = {'olcek': round(s, 4), 'yansitma_px': [sol, ust, sag, alt], 'icerik_payi_in': pay}
    print(ad, W, H, 's', round(s, 4), 'yansitma', (sol, ust, sag, alt), 'pay', pay)
    return out


def bbox_kirp(rgba, pad=8):
    x0, y0, x1, y1 = ortak.alfa_bbox(rgba)
    return rgba.crop((max(0, x0 - pad), max(0, y0 - pad), min(rgba.size[0], x1 + pad), min(rgba.size[1], y1 + pad))), (y1 - y0)


def panel(zemin, ogeler, W, H, ad):
    """zemin: poster koordinatinda; ogeler: [(rgba, cx, cy, alfa_yukseklik_poster)]. Kirp PANEL_KIRP, oran W/H."""
    y0p, y1p = PANEL_KIRP
    rh = 7200 * H / W
    yc = (y0p + y1p) / 2
    ya = int(round(yc - rh / 2))
    yb = int(round(yc + rh / 2))
    bol = zemin[ya:yb]
    s = W / 7200
    out = cv2.resize(bol, (W, H), interpolation=cv2.INTER_AREA)
    bilgi = []
    for rgba, cx, cy, hp in ogeler:
        k, bh = bbox_kirp(rgba)
        hedef = hp * s
        out, olc = ortak.yapistir(out, k, cx * s, (cy - ya) * s, olcek=hedef / bh)
        bilgi.append({'alfa_h_px': round(hedef), 'buyutme': round(olc, 3), 'etkin_dpi': round(300 / olc) if olc > 1 else 300})
    return out, bilgi


def setler(zemin):
    sign = {b: Image.open(os.path.join(ortak.KAYNAK, f'{b}.png')).convert('RGBA') for b in ('PISCES', 'SCORPIO')}
    ana = Image.open(ortak.ANA).convert('RGBA')
    for boy, (W, H) in POSTER_TG.items():
        for b in ('PISCES', 'SCORPIO'):
            out, bilgi = panel(zemin, [(sign[b], MERKEZ[0], MERKEZ[1], SIGN_H), (ana, 3600, IMZA_Y, IMZA_H)], W, H, b)
            yol = os.path.join(CIK, f'SET2_{b}_imzali_{boy}_{W}x{H}.jpg')
            ortak.kaydet_jpg(out, yol)
            KAYIT[os.path.basename(yol)] = bilgi
            print(os.path.basename(yol), bilgi)
    # Set of 3 (fizibilite): yalniz 11x14; yanlarda imzasiz buyuk isaret, ortada cift sembolu (poster boyunda)
    W, H = POSTER_TG['11x14']
    _, ah = bbox_kirp(ana)
    for b, og in (('PISCES', [(sign['PISCES'], MERKEZ[0], MERKEZ[1], SIGN_H)]),
                  ('CIFT', [(ana, MERKEZ[0], MERKEZ[1], ah)]),
                  ('SCORPIO', [(sign['SCORPIO'], MERKEZ[0], MERKEZ[1], SIGN_H)])):
        out, bilgi = panel(zemin, og, W, H, b)
        yol = os.path.join(CIK, f'SET3_{b}_11x14_{W}x{H}.jpg')
        ortak.kaydet_jpg(out, yol)
        KAYIT[os.path.basename(yol)] = bilgi
        print(os.path.basename(yol), bilgi)


if __name__ == '__main__':
    t = time.time()
    is_ = sys.argv[1] if len(sys.argv) > 1 else 'hepsi'
    if is_ in ('kanvas', 'hepsi'):
        p = ortak.poster()
        for ad, (W, H) in KANVAS.items():
            kanvas_dosyasi(p, ad, W, H)
        del p
    if is_ in ('set', 'hepsi'):
        z = np.asarray(Image.open(ZEMIN).convert('RGB'))
        setler(z)
    kp = os.path.join(CIK, f'BASKI_KAYIT_{is_}.json')
    json.dump(KAYIT, open(kp, 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    print('sure', round(time.time() - t))
