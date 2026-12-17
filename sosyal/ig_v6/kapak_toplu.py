"""Batch run of kapak_uret.build (navy video cover) for many pairs + PASS/FAIL QC + contact sheet.

Usage:
  python3 kapak_toplu.py --posters <dir with PAIR.jpg 2000x3000> --out <dir> [--pairs SCORPIO_TAURUS,...] [--boy 916,23,169]
Pair key is alphabetic (first sign = --a, left). Output: <out>/<boy>/<a>-and-<b>-astroloveart-kapak-<boy>.jpg
QC per file (all must hold):
  q_olcu    : exact size of the size key (916 1080x1920, 23 1000x1500, 169 1280x720)
  q_guvenli : every gold pixel (R > 110 and R - B > 50; the navy ground is blue-dominant) lies inside the central square
              (side = short edge) with a margin of >= 3 % of that side, so a square / 4:5 / 3:4 centre crop keeps the title,
              both signs, their labels and the question mark; and no gold pixel within 30 px of any frame edge
  q_icerik  : the gold area is not empty and spans >= 70 % of the square width (title + orbit present)
  q_boyut   : file <= 2 MB (YouTube thumbnails.set limit 2 MB; FB /thumbnails well under its limit)
Poster gate: every source poster must be exactly 2000x3000, else that pair FAILs (no cover).
Writes QC.json (QC + sha256 per file), MANIFEST_<boy>.json ({file name: sha256}, only when all PASS), FAIL.txt and
KONTAK_<boy>.jpg (all pairs of that size, small).
"""
import argparse, hashlib, json, os, sys, traceback
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import kapak_uret as KU

BURCLAR = ["aquarius", "aries", "cancer", "capricorn", "gemini", "leo", "libra", "pisces", "sagittarius", "scorpio",
           "taurus", "virgo"]


def tum_ciftler():
    return [f"{a.upper()}_{b.upper()}" for i, a in enumerate(BURCLAR) for b in BURCLAR[i:]]


def altin_bbox(im):
    a = np.asarray(im.convert('RGB')).astype(np.int16)
    m = (a[..., 0] > 110) & (a[..., 0] - a[..., 2] > 50)
    ys, xs = np.nonzero(m)
    if not len(xs):
        return None
    return int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1


def qc(path, boy):
    im = Image.open(path)
    W, H = KU.BOYLAR[boy]
    r = {'q_olcu': im.size == (W, H), 'q_boyut': os.path.getsize(path) <= 2 * 1024 * 1024,
         'sha256': hashlib.sha256(open(path, 'rb').read()).hexdigest()}
    bb = altin_bbox(im)
    S = min(W, H)
    x0, y0 = (W - S) / 2, (H - S) / 2
    pay = 0.03 * S
    if bb is None:
        r.update(q_guvenli=False, q_icerik=False, bbox=None)
        return r
    r['bbox'] = bb
    r['q_guvenli'] = (bb[0] >= x0 + pay and bb[1] >= y0 + pay and bb[2] <= x0 + S - pay and bb[3] <= y0 + S - pay
                      and bb[0] >= 30 and bb[1] >= 30 and bb[2] <= W - 30 and bb[3] <= H - 30)
    r['q_icerik'] = (bb[2] - bb[0]) >= 0.70 * S
    return r


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--posters', required=True)
    ap.add_argument('--out', required=True)
    ap.add_argument('--pairs', default='')
    ap.add_argument('--boy', default='916,23,169')
    g = ap.parse_args()
    boylar = [x for x in g.boy.split(',') if x]
    for b in boylar:
        if b not in KU.BOYLAR:
            sys.exit(f'bilinmeyen boy {b}')
    ciftler = [x.strip().upper() for x in g.pairs.split(',') if x.strip()] or tum_ciftler()
    sonuc, fail = {}, []
    tmp = os.path.join(g.out, '_tmp')
    for i, c in enumerate(ciftler, 1):
        a, b = c.split('_')
        A, B = a.capitalize(), b.capitalize()
        try:
            pp = os.path.join(g.posters, f'{c}.jpg')
            with Image.open(pp) as pim:
                if pim.size != (2000, 3000):
                    raise ValueError(f'poster 2000x3000 degil: {pim.size}')
            out = KU.build(os.path.join(g.posters, f'{c}.jpg'), A, B, tmp, boylar)
            for k, p in out.items():
                hedef_dir = os.path.join(g.out, k)
                os.makedirs(hedef_dir, exist_ok=True)
                hedef = os.path.join(hedef_dir, os.path.basename(p))
                os.replace(p, hedef)
                q = qc(hedef, k)
                sonuc[f'{c}/{k}'] = q
                if not all(v for kk, v in q.items() if kk.startswith('q_')):
                    fail.append(f'{c}/{k} {q}')
        except Exception:
            fail.append(f'{c} HATA {traceback.format_exc(limit=3)}')
        print(f'{i}/{len(ciftler)} {c}', flush=True)
    os.makedirs(g.out, exist_ok=True)
    json.dump(sonuc, open(os.path.join(g.out, 'QC.json'), 'w'), indent=1)
    open(os.path.join(g.out, 'FAIL.txt'), 'w').write('\n'.join(fail) + ('\n' if fail else ''))
    for k in boylar:
        d = os.path.join(g.out, k)
        fs = sorted(f for f in os.listdir(d) if f.endswith('.jpg')) if os.path.isdir(d) else []
        if not fs:
            continue
        W, H = KU.BOYLAR[k]
        tw = 180; th = round(tw * H / W); n = 13
        kon = Image.new('RGB', (tw * n, th * ((len(fs) + n - 1) // n)))
        for j, f in enumerate(fs):
            kon.paste(Image.open(os.path.join(d, f)).convert('RGB').resize((tw, th)), ((j % n) * tw, (j // n) * th))
        kon.save(os.path.join(g.out, f'KONTAK_{k}.jpg'), quality=85)
    dosya = sum(1 for k in sonuc)
    if not fail and dosya == len(ciftler) * len(boylar):
        for k in boylar:
            m = {os.path.basename(f): sonuc[f'{c}/{k}']['sha256'] for c in ciftler
                 for f in [f'{c.split("_")[0].lower()}-and-{c.split("_")[1].lower()}-astroloveart-kapak-{k}.jpg']}
            json.dump(m, open(os.path.join(g.out, f'MANIFEST_{k}.json'), 'w'), indent=1, sort_keys=True)
    print(f'OZET cift={len(ciftler)} dosya={dosya} FAIL={len(fail)}')
    sys.exit(1 if fail or dosya != len(ciftler) * len(boylar) else 0)


if __name__ == '__main__':
    main()
