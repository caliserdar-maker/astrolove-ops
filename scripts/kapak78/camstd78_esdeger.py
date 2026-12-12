#!/usr/bin/env python3
"""Pilot esdegerlik: laptop referans mp4 (+qc.txt) ile Actions mp4 (+qc.txt) karsilastirilir.
Kapi degerleri: her kapinin sayisal alanlarinda en buyuk mutlak fark. Kare PSNR: her 10. kare, esik >= 40 dB (en kotu kare).
Kullanim: camstd78_esdeger.py <laptop.mp4> <laptop_qc.txt> <actions.mp4> <actions_qc.txt>  -> stdout tablo; cikis 0 = esdeger, 1 = degil."""
import json, math, re, sys
import cv2
import numpy as np

PSNR_ESIK = 40.0


def kapilar(yol):
    d = {}
    for ln in open(yol, encoding='utf-8', errors='replace'):
        m = re.match(r'(PASS|FAIL) (\w+) (\{.*)', ln)
        if m:
            try:
                d[m.group(2)] = (m.group(1), json.loads(m.group(3)))
            except Exception:
                d[m.group(2)] = (m.group(1), {})
    return d


def sayilar(j):
    return {k: float(v) for k, v in j.items() if isinstance(v, (int, float)) and not isinstance(v, bool)}


def psnr_listesi(a, b, adim=10):
    ca, cb = cv2.VideoCapture(a), cv2.VideoCapture(b)
    na, nb = int(ca.get(cv2.CAP_PROP_FRAME_COUNT)), int(cb.get(cv2.CAP_PROP_FRAME_COUNT))
    out, i = [], 0
    while True:
        ra, fa = ca.read(); rb, fb = cb.read()
        if not (ra and rb):
            break
        if i % adim == 0:
            mse = float(np.mean((fa.astype(np.float32) - fb.astype(np.float32)) ** 2))
            out.append(99.0 if mse == 0 else 10 * math.log10(255 * 255 / mse))
        i += 1
    return na, nb, out


def main(argv):
    lm, lq, am, aq = argv[1:5]
    ok = True
    ka, kb = kapilar(lq), kapilar(aq)
    print('| kapi | laptop | actions | en buyuk sayisal fark |\n|---|---|---|---|')
    for ad in sorted(set(ka) | set(kb)):
        if ad not in ka or ad not in kb:
            print('| %s | %s | %s | EKSIK |' % (ad, ka.get(ad, ('-',))[0], kb.get(ad, ('-',))[0])); ok = False; continue
        sa, sb = sayilar(ka[ad][1]), sayilar(kb[ad][1])
        fark = max([abs(sa[k] - sb[k]) for k in sa if k in sb] or [0.0])
        print('| %s | %s | %s | %.4g |' % (ad, ka[ad][0], kb[ad][0], fark))
        if ka[ad][0] != kb[ad][0]:
            ok = False
    na, nb, ps = psnr_listesi(lm, am)
    en_kotu = min(ps) if ps else 0.0
    print('\nkare sayisi laptop %d, actions %d; PSNR (her 10. kare, %d ornek): en kotu %.2f dB, ortalama %.2f dB (esik >= %.0f)'
          % (na, nb, len(ps), en_kotu, float(np.mean(ps)) if ps else 0.0, PSNR_ESIK))
    if na != nb or not ps or en_kotu < PSNR_ESIK:
        ok = False
    print('ESDEGER:', 'EVET' if ok else 'HAYIR')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv))
