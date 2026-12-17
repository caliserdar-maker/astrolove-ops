"""AstroLoveArt video cover (FB Reels, YouTube Shorts, TikTok, Pinterest video pin) for one zodiac pair.

Design = Instagram carousel slide 1 (approved 12 Oct 2026; Serdar 17 Dec 2026: the same navy cover on every video platform):
navy glow, gold title "{A} & {B}, as one?", orbit ring with the two gold signs + labels and the gold question mark,
"Zodiac art with your names & message". No "Swipe to reveal" (a video cover has no slides).
The layout is NOT a crop of the 1080x1350 card: every element is placed again for the target size, inside the central
square (side = the short edge), so a square or 4:5 grid/feed crop keeps the title, both signs and the question mark.
Reuses navy_glow from ig_uret.py (Instagram output unchanged) and lib / layouts / PosterR from ../pin_v6.

Usage:
  python3 kapak_uret.py --poster SCORPIO_TAURUS.jpg --a Scorpio --b Taurus --out cikti/ [--boy 916,23,169]
Writes {a}-and-{b}-astroloveart-kapak-916.jpg (1080x1920), -23.jpg (1000x1500), -169.jpg (1280x720).
"""
import argparse, os, sys
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import ig_uret as IG            # also puts ../pin_v6 on sys.path and sets the fonts
import pin_uret as PU
import lib
import layouts as L

BOYLAR = {'916': (1080, 1920), '23': (1000, 1500), '169': (1280, 720)}


def kapak(P, prof, BR, Q, A, B, W, H):
    u = min(W, H) / 1080.0          # every size and offset is in units of the central square
    cx, c = W / 2, H / 2
    IG.W, IG.H = W, H               # navy_glow reads the module size
    try:
        cv = IG.navy_glow(prof, 0.5)
    finally:
        IG.W, IG.H = 1080, 1350

    def text(t, frac, max_frac=0.88):
        return PU.fit(lambda s: lib.metal_text(t, s, BR), int(1080 * u * frac), 1080 * u * max_frac)

    # orbit (same construction as ig_uret slide 1, scaled by u)
    D, sign_h = 640 * u, 150 * u
    a, b, sw, r = PU.sign_pair(P, sign_h)
    center = PU.fit_center(PU.center_scaled(Q, 285 * Q.size[1] / 997 * u, a, b, sign_h, 'q'), D, a, b)
    lab_gap = 44 * u
    lab_size = int(1080 * u * L.TYPE['label']['size'])
    lab_h = lib.metal_text(A.upper(), lab_size, BR, tracking=L.TYPE['label']['tracking'], bevel=0.9).size[1]
    cy = c - 0.02 * 1080 * u
    rm = PU.ring_mask(D, max(1.6, sw * 0.30), -sign_h / 2 - 28 * u, sign_h / 2 + lab_gap + lab_h + 26 * u)
    lib.paste(cv, lib.metal_from_mask(rm, P.ramp, bevel=0.9), cx, cy, shadow=False)
    lib.paste(cv, a, cx - D / 2, cy); lib.paste(cv, b, cx + D / 2, cy)
    # PU.sign_labels centers on W / 2 of the canvas it is given
    PU.sign_labels(cv, W, D, cy + sign_h / 2 + lab_gap, center.size[0], A, B, BR, lab_size, L.TYPE['label']['tracking'])
    a_ = np.asarray(center)[..., 3].astype(np.float32)
    yy, xx = np.mgrid[0:a_.shape[0], 0:a_.shape[1]]
    gx = (xx * a_).sum() / a_.sum(); gy = (yy * a_).sum() / a_.sum()
    lib.paste(cv, center, cx + (center.size[0] / 2 - gx) * 0.8, cy + (center.size[1] / 2 - gy) * 0.5)

    lib.paste(cv, text(f'{A} & {B}, as one?', 0.084), cx, c - 0.385 * 1080 * u)
    lib.paste(cv, text('Zodiac art with your names & message', 0.056), cx, c + 0.385 * 1080 * u)
    return cv


def build(poster_path, A, B, out_dir, boylar=('916', '23', '169')):
    os.makedirs(out_dir, exist_ok=True)
    P = PU.PosterR(poster_path)
    prof = P.bg_profile()
    BR = L.bright_ramp(P)
    Q = Image.open(os.path.join(IG.AS, 'soru_isareti_v6.png')).convert('RGBA')
    slug = f'{A.lower()}-and-{B.lower()}'
    out = {}
    for k in boylar:
        W, H = BOYLAR[k]
        p = os.path.join(out_dir, f'{slug}-astroloveart-kapak-{k}.jpg')
        kapak(P, prof, BR, Q, A, B, W, H).save(p, quality=92, subsampling=0)
        out[k] = p
    return out


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--poster', required=True)
    ap.add_argument('--a', required=True)
    ap.add_argument('--b', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--boy', default='916,23,169')
    g = ap.parse_args()
    print(build(g.poster, g.a, g.b, g.out, [x for x in g.boy.split(',') if x]))
