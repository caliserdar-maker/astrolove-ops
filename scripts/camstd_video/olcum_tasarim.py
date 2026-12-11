#!/usr/bin/env python3
"""Yerel olcum (CI'da kosmaz): galeri78 tasarimlarinda sembol kutusu ve alttaki kucuk isaretlerin ust siniri.
Kullanim: olcum_tasarim.py <galeri78_kok>  -> her urun icin sembol alti / kucuk isaret ustu (oran) min-max, merkez x sapmasi."""
import sys
from pathlib import Path
import cv2, numpy as np
sys.path.insert(0, str(Path(__file__).parent))
import kod_video as K

kok = Path(sys.argv[1])
for urun, ad in (("cam", "tasarim_cam_1425x2250.png"), ("standee", "tasarim_standee_1200x1800.png")):
    alt, ust, sx, n = [], [], [], 0
    for d in sorted(p for p in kok.iterdir() if p.is_dir()):
        g = K.tasarim_oku(d / ad, urun); h, w = g.shape
        (mx, my), (x0, y0, x1, y1) = K.sembol_kutu(g)
        m = (np.abs(g - np.median(g)) > 64).astype(np.uint8)
        k = max(3, int(round(w * K.ACMA_ORAN)) | 1)
        m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((k, k), np.uint8))
        r = np.nonzero(m[int(h * K.ALT_SINIR):].any(1))[0]   # sinir altindaki ilk acilmis murekkep satiri (kucuk isaretler)
        alt.append(y1 / h); ust.append((r[0] + int(h * K.ALT_SINIR)) / h if len(r) else 1); sx.append(abs(mx - w / 2) / w); n += 1
    print(urun, n, f"sembol alti {min(alt):.3f}-{max(alt):.3f}", f"kucuk isaret ustu {min(ust):.3f}-{max(ust):.3f}",
          f"merkez x sapma max {max(sx):.3f}")
