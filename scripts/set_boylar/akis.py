"""Akis cizgisi (streamline) boyunca ortalama: isaret_hr ve isaret_kapi ortak kodu.

Yon, isaretin biciminden gelir (kenara uzaklik alaninin es-cizgileri, yani kontura paralel). Eski goruntudeki
basamak izleri yonu saptiramaz. Akis cizgisi egriyi izler (duz cizgi orneklemesi degil). Istege bagli renk
agirligi (L farki) pah kirisimlarini (iki yuzun birlestigi keskin cizgi) korur.
"""
import numpy as np
import cv2


def geo_teget(core, sigma):
    """Cekirdek maskesinden kontura paralel birim teget alani ve egim buyuklugu (0..1)."""
    d = cv2.distanceTransform(core.astype(np.uint8), cv2.DIST_L2, 5)
    d = cv2.GaussianBlur(d, (0, 0), sigma)
    gx = cv2.Sobel(d, cv2.CV_32F, 1, 0, ksize=3) / 8.0
    gy = cv2.Sobel(d, cv2.CV_32F, 0, 1, ksize=3) / 8.0
    n = np.sqrt(gx * gx + gy * gy)
    tx = (-gy / (n + 1e-6)).astype(np.float32)
    ty = (gx / (n + 1e-6)).astype(np.float32)
    return tx, ty, np.clip(n, 0, 1).astype(np.float32)


def akis_ortala(L, maske, tx, ty, ell, adim=2.0, renk=0.0, parca=768):
    """L'yi her pikselde akis cizgisi boyunca +-ell px (Gauss, sigma ell/2) ortalar.

    maske disina cikan akis o yonde durur. renk > 0 ise ornek agirligi exp(-0.5 ((L_s - L_0)/renk)^2).
    Bellek icin hedef satirlar parca parca islenir (kaynak haritalar tam goruntu).
    """
    H, W = L.shape
    wm = maske.astype(np.float32)
    Lw = (L * wm).astype(np.float32)
    out = L.copy().astype(np.float32)
    N = max(1, int(round(ell / adim)))
    sig = ell / 2.0
    for y0 in range(0, H, parca):
        y1 = min(H, y0 + parca)
        yy, xx = np.mgrid[y0:y1, 0:W].astype(np.float32)
        L0 = L[y0:y1]
        m0 = wm[y0:y1] > 0
        top = L0 * m0
        agr = m0.astype(np.float32).copy()
        for yon in (1.0, -1.0):
            px = xx.copy(); py = yy.copy()
            dx = yon * tx[y0:y1].copy(); dy = yon * ty[y0:y1].copy()
            canli = m0.copy()
            for k in range(1, N + 1):
                px += adim * dx; py += adim * dy
                ntx = cv2.remap(tx, px, py, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
                nty = cv2.remap(ty, px, py, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
                isr = np.where(ntx * dx + nty * dy < 0, -1.0, 1.0).astype(np.float32)
                ntx *= isr; nty *= isr
                nn = np.sqrt(ntx * ntx + nty * nty) + 1e-6
                dx = np.where(nn > 0.5, ntx / nn, dx).astype(np.float32)
                dy = np.where(nn > 0.5, nty / nn, dy).astype(np.float32)
                ws = cv2.remap(wm, px, py, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
                canli &= ws > 0.5
                if not canli.any():
                    break
                ls = cv2.remap(Lw, px, py, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT) / np.maximum(ws, 1e-3)
                g = np.float32(np.exp(-0.5 * (k * adim / sig) ** 2))
                w = g * canli
                if renk > 0:
                    w = w * np.exp(-0.5 * ((ls - L0) / renk) ** 2)
                top += w * ls
                agr += w
        out[y0:y1] = np.where(m0, top / np.maximum(agr, 1e-6), L0)
    return out
