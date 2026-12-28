#!/usr/bin/env python3
"""Kopya koruma: onayli 78 sembolu (piksel ozeti listeyle ayni olmali) leke silinmis, kirpilmis ve yarim boyda, kayipsiz paketler. Salt okuma; Etsy yok.
Kullanim: kopya_sembol_paket.py SEMBOL78 DUZELTME SHA.json CIKTI"""
import hashlib, json, sys, zipfile
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import cv2
import numpy as np
from PIL import Image

Image.MAX_IMAGE_PIXELS = None
S, D, L, O = Path(sys.argv[1]), Path(sys.argv[2]), json.loads(Path(sys.argv[3]).read_text()), Path(sys.argv[4])


def kut(a, e):
    y, x = np.nonzero(a.max(1) > e)[0], np.nonzero(a.max(0) > e)[0]
    return x[0], y[0], x[-1] + 1, y[-1] + 1


def yap(ad):
    c = ad[:-8]
    f = D / f"{c}_ana.webp"
    im = np.asarray(Image.open(f if f.exists() else S / ad))
    if hashlib.sha256(repr(im.shape).encode() + im.tobytes()).hexdigest() != L[ad]:
        return c, 0
    al = im[..., 3].copy()
    _, l, st, _ = cv2.connectedComponentsWithStats((al > 8).astype(np.uint8), connectivity=4)
    k = st[:, cv2.CC_STAT_AREA] < 100
    k[0] = False
    al[k[l]] = 0
    x0, y0, x1, y1 = kut(al, 20)
    b = np.dstack([im[..., :3], al])[y0:y1, x0:x1].astype(np.float32)
    A = b[..., 3:] / 255
    n = (round(b.shape[1] / 2), round(b.shape[0] / 2))
    z = cv2.resize(np.dstack([b[..., :3] * A, A]), n, interpolation=cv2.INTER_AREA)
    q = z[..., 3:]
    o = np.clip(np.dstack([np.where(q > 1e-4, z[..., :3] / np.maximum(q, 1e-4), 0), q * 255]) + .5, 0, 255).astype(np.uint8)
    Image.fromarray(o, "RGBA").save(O / f"{c}.webp", lossless=True, quality=60, method=4)
    return c, 1


if __name__ == "__main__":
    O.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(4) as ex:
        r = dict(ex.map(yap, sorted(a for a in L if a.endswith("_ana.png") and "ARIES" not in a[:-8].split("_"))))
    kotu = [c for c, v in r.items() if not v]
    print(len(r), "sembol; ozeti tutmayan:", kotu)
    if kotu:
        raise SystemExit(1)
    n, top, z = 0, 9e9, None
    for f in sorted(O.glob("*.webp")):
        if top + f.stat().st_size > 9_000_000:
            z, n, top = zipfile.ZipFile(O / f"paket_{n:02d}.zip", "w"), n + 1, 0
        z.write(f, f.name)
        top += f.stat().st_size
        z.fp.flush()
        f.unlink()
    z.close()
    print(n, "paket")
