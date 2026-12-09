#!/usr/bin/env python3
"""Standee (O1_v18) cift katmanlari: poster 2000x3000 -> KATMAN_<ad>.png (altin, golgesiz) + KATMAN_BILGI.json.
Yontem = altin_pilot_20261128/pin_katman.py (PosterR.layer, degistirilmeden) + standee/golgesiz.py (alfa *= clip((L-60)/40, 0, 1)).
Yalniz cifte ozgu 4 katman uretilir: sembol, halka, burc_a, burc_b (isimler/mesaj siparis aninda motorla uretilir).
Kullanim: standee_katman.py --poster P.jpg --cift CANCER_LIBRA --out DIR"""
import argparse, json, os, sys
import numpy as np
from PIL import Image

KOK = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
PARCALAR = ('sembol', 'burc_a', 'burc_b', 'halka')


def yukle(kok=KOK):
    sys.path.insert(0, os.path.join(kok, 'sosyal', 'pin_v6'))
    import pin_uret as PU
    return PU


def golgesiz(im):
    a = np.array(im.convert('RGBA')).astype(np.float32)
    L = 0.299 * a[..., 0] + 0.587 * a[..., 1] + 0.114 * a[..., 2]
    a[..., 3] = a[..., 3] * np.clip((L - 60) / 40, 0, 1)
    return Image.fromarray(a.astype(np.uint8), 'RGBA')


def uret(poster, PU=None):
    PU = PU or yukle()
    P = PU.PosterR(poster)
    parca = {'sembol': (P.merged, False), 'burc_a': (P.sign_a, False), 'burc_b': (P.sign_b, False), 'halka': (P.ring, True)}
    katman, bilgi = {}, {}
    for ad, (c, ol) in parca.items():
        L = P.layer(c, pad=10, only_label=ol)
        _, x, y, w, h, _ = c
        katman[ad] = golgesiz(L)
        bilgi[ad] = dict(kutu_poster=[int(x), int(y), int(w), int(h)], boyut=list(L.size), ofset=[int(max(0, x - 10)), int(max(0, y - 10))])
    return katman, bilgi


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--poster', required=True); ap.add_argument('--cift', required=True); ap.add_argument('--out', required=True)
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    katman, bilgi = uret(a.poster)
    for ad, im in katman.items():
        im.save(os.path.join(a.out, f'KATMAN_{ad}.png'))
    json.dump(bilgi, open(os.path.join(a.out, 'KATMAN_BILGI.json'), 'w'), indent=1)
    print('PASS', a.cift, {k: v['boyut'] for k, v in bilgi.items()})


if __name__ == '__main__':
    main()
