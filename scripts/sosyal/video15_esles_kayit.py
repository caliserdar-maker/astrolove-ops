"""Ozgun sembol kaydi (ECC): sablon karedeki sembol koordinatlarini hedef kareye esleyen afin (2x3).
x_hedef = A @ x_sablon + b. Altin vurgulu kanal (R-B), sembol cevresi kirpik."""
import cv2, numpy as np
KIRP = (520, 1000, 260, 830)  # y0, y1, x0, x1 (sembol 204'te ~ (542,751), 351x314)
def kanal(fr):
    f = fr.astype(np.float32)
    g = np.clip(f[..., 2] - f[..., 0], 0, 255)
    return cv2.GaussianBlur(g, (0, 0), 1.5) / 255.0
def kayit(sablon, hedef, ilk=None, motion=cv2.MOTION_AFFINE, iter_=400, hmaske=None):
    y0, y1, x0, x1 = KIRP; o = np.array([x0, y0], np.float64)
    t = kanal(sablon)[y0:y1, x0:x1]
    h = kanal(hedef)
    if hmaske is not None:  # hedefte yalniz sembol bolgesi (kartin yan isaret/yazilari olcumu kaydirmasin; 12 Ara)
        h = h * hmaske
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


# --- 12 Ara (Merkez KARARLAR 65): kapi olcumu hedefte yalniz sembol bolgesinde ---
GENISLET = 41                      # sembol maskesi genisletme (px, elips); sabit, testte denetlenir
C204 = (542.5, 751.0)              # kaynak 204 sembol merkezi (olcum referansi)
ESIK_PX, ESIK_YUZDE = 2.0, 1.0     # kapi esikleri (degismedi)


def hmaske_yap(s204):
    """Kaynak 204 altin sembolu (KIRP kutusu icinde, R-B > 40), GENISLET px elipsle genisletilmis float maske."""
    f = s204.astype(np.float32); g = ((f[..., 2] - f[..., 0]) > 40).astype(np.uint8)
    m = np.zeros_like(g); y0, y1, x0, x1 = 520, 1000, 250, 830; m[y0:y1, x0:x1] = g[y0:y1, x0:x1]
    return cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (GENISLET, GENISLET))).astype(np.float32)


def sembol_olc(s204, fr, hmaske=None, ilk=None):
    """s204 sembolunu fr'de bulur: dict(cx, cy, olcek, aci, cc) ya da yakinsamazsa None."""
    u8 = lambda x: np.clip(np.asarray(x, np.float32) + 0.5, 0, 255).astype(np.uint8)
    try:
        W, cc = kayit(u8(s204), u8(fr), ilk, hmaske=hmaske)
    except cv2.error:
        return None
    sc, rot, _ = benzerlik(W); c = nokta(W, C204)
    return dict(cx=round(float(c[0]), 2), cy=round(float(c[1]), 2), olcek=round(sc, 4), aci=round(rot, 3), cc=round(float(cc), 4), W=W)


def fark(a, b):
    """(merkez farki px, olcek farki yuzde)"""
    return float(np.hypot(a['cx'] - b['cx'], a['cy'] - b['cy'])), 100 * abs(a['olcek'] / b['olcek'] - 1)


def kapi_gecer(merkez_px, olcek_yuzde):
    return merkez_px <= ESIK_PX and olcek_yuzde <= ESIK_YUZDE
