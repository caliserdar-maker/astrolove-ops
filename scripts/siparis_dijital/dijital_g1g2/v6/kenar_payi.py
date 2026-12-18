# -*- coding: utf-8 -*-
"""Baski kenar payi olcumu: her sayfada beyaz olmayan icerigin kagit kenarina en yakin mesafesi (inch, 100 dpi render).
Tam zeminli (lacivert kapak gibi) sayfalar ayri sayilir: zemin kenara kadar gider, icerik (cerceve) payi olculur.
Esik: 0.25 in (yaygin ev yazicisi basilamayan kenar ~0.13-0.25 in; kaynak: yaygin yazici ozelligi, tahmin [T]).
Kullanim: python kenar_payi.py PDF [PDF ...] -> JSON"""
import json
import sys

import numpy as np
import pypdfium2 as pdfium

ESIK = 0.25


def olc(yol, dpi=100):
    d = pdfium.PdfDocument(yol)
    out = []
    for i in range(len(d)):
        a = np.asarray(d[i].render(scale=dpi / 72).to_pil().convert("RGB")).astype(int)
        h, w = a.shape[:2]
        kose = a[2, 2]
        tam = bool(np.abs(kose - 255).sum() > 30)
        zemin = kose if tam else np.array([255, 255, 255])
        m = np.abs(a - zemin).sum(2) > 40
        ys, xs = np.nonzero(m)
        if len(xs) == 0:
            out.append(dict(sayfa=i + 1, bos=True))
            continue
        pay = min(xs.min(), ys.min(), w - 1 - xs.max(), h - 1 - ys.max()) / dpi
        out.append(dict(sayfa=i + 1, pay_in=round(float(pay), 3), tam_zemin=tam))
    d.close()
    kotu = [x for x in out if not x.get("bos") and x["pay_in"] < ESIK]
    return dict(PASS=not kotu, en_az=min(x["pay_in"] for x in out if not x.get("bos")), kotu=kotu, sayfa=len(out),
                tam_zemin=[x["sayfa"] for x in out if x.get("tam_zemin")])


if __name__ == "__main__":
    print(json.dumps({p.split("/")[-1]: olc(p) for p in sys.argv[1:]}, indent=1))
