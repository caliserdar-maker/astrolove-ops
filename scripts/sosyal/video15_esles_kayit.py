"""Ozgun sembol kaydi (ECC): sablon karedeki sembol koordinatlarini hedef kareye esleyen afin (2x3).
x_hedef = A @ x_sablon + b. Altin vurgulu kanal (R-B), sembol cevresi kirpik."""
import cv2, numpy as np
KIRP = (520, 1000, 260, 830)  # y0, y1, x0, x1 (sembol 204'te ~ (542,751), 351x314)
def kanal(fr):
    f = fr.astype(np.float32)
    g = np.clip(f[..., 2] - f[..., 0], 0, 255)
    return cv2.GaussianBlur(g, (0, 0), 1.5) / 255.0
def kayit(sablon, hedef, ilk=None, motion=cv2.MOTION_AFFINE, iter_=400):
    y0, y1, x0, x1 = KIRP; o = np.array([x0, y0], np.float64)
    t = kanal(sablon)[y0:y1, x0:x1]
    h = kanal(hedef)
    W = np.eye(2, 3, dtype=np.float32) if ilk is None else ilk.astype(np.float32)
    # kirpik koordinatina cevir: x_h = A x_t + b (tam) -> kirpik sablon: x_t = xc + o
    Wc = W.copy(); Wc[:, 2] = (W[:, :2] @ o + W[:, 2])  # hedef tam koordinat, sablon kirpik
    crit = (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, iter_, 1e-7)
    cc, Wc = cv2.findTransformECC(t, h.astype(np.float32), Wc, motion, crit, None, 5)
    W = Wc.astype(np.float64).copy(); W[:, 2] = Wc[:, 2] - Wc[:, :2] @ o
    return W, cc
def benzerlik(W):
    A = W[:, :2]; s = float(np.sqrt(abs(np.linalg.det(A)))); rot = float(np.degrees(np.arctan2(A[1, 0], A[0, 0])))
    return s, rot, W[:, 2]
def nokta(W, p):
    return W[:, :2] @ np.asarray(p, np.float64) + W[:, 2]
