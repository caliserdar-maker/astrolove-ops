"""& kapisi (f) altin siluet olcumu: beklenen altin DOKUSUNA gore (9 Ara 2026 saglik testi; Merkez karari, esik 0.90 AYNEN,
olcum bolgesi AYNEN, tum zeminler).
Eski formul (8 Eki): parlaklik V > 0.30-0.50 rampasi x sarilik (R - B) rampasi > 0.5. Beyaz zeminde & yuzeyinin parlak yansimalari
(beyaza yakin altin) zemin, & golgesi (gri) altin sayiliyordu: gercek ve kusursuz &'da IoU 0.893 (PW uzun mesaj, kosu 48381256983),
kisa mesajda 0.910 (48381277300). Karar 1a "zemin rengine uzaklik" (tek ortanca altin) ayni nedenle daha kotu cikti (0.886 / 0.840).
Yeni: her pikselin beklenen altin rengi, & yuzey dokusunun (AMP_YUZEY, f kapisinin leke olcumunun kullandigi Gs) o pikseldeki
degeridir; & maskesi disindaki piksele en yakin maske ici pikselin doku rengi verilir. Altin payi
a = (P - zemin) . (G - zemin) / |G - zemin|^2, siluet a > 0.5. Dokunun zeminden ayrilmadigi piksel (|G - zemin|^2 < AYRIM)
olculemez ve siluete GIRMEZ (fail-closed: maske icindeyse IoU'yu dusurur). Zemin pikseli yok, maske ici yok ya da maske icinin
yarisindan fazlasi olculemiyorsa bos siluet: IoU 0, FAIL (fail-closed).
10 Ara 2026 (#108 bagimsiz inceleme bulgu 1, Merkez karari): yalniz a izdusumu renk sapmasini gormuyordu (beyaz zeminde gri / siyah /
doymasiz, koyu zeminde gri / beyaz / gumus kenar altin sayiliyordu; kenar 2 px gri PW uzun 0.928 PASS). Ek kosul: pikselin zemin -> G
dogru PARCASINA dik uzakligi < DIK. DIK gercek 3 kesitte olculdu (saglik_20261209/amp2/dik_olc.py): 0.22 temiz en kucuk IoU'yu en
buyuk tutar (PW uzun 0.955, PW kisa 0.963, DB 0.956; 0.18'de PW uzun 0.888'e coker) ve kenar 2 / 3 px gri, siyah, beyaz, gumus,
koyu gri, doymasiz halkalarin hepsi FAIL (en yuksek 0.816)."""
import numpy as np
import cv2

PAY = 0.5                 # altin payi esigi (eski formuldeki etkin %50 ile ayni)
AYRIM = 0.02              # |G - zemin|^2 alt siniri (0-1 RGB); 880bec9a'daki "altin zeminden ayrilmiyor" siniri ile ayni
DIK = 0.22               # zemin -> G dogru parcasina dik uzaklik ust siniri (0-1 RGB; 10 Ara olcumu, yukarida)


def eski_siluet(fv):
    V = fv.max(2); sari = fv[..., 0] - fv[..., 2]
    return (np.clip((V - 0.30) / 0.20, 0, 1) * np.clip((sari + 0.05) / 0.15, 0, 1)) > 0.5


def beklenen_doku(Gs, As):
    """Gs: & kutusuna olceklenmis yuzey dokusu (h, w, 3), As: olceklenmis alfa. Maske disi piksellere en yakin ic pikselin dokusu."""
    ic = (As >= 0.5).astype(np.uint8)
    if ic.sum() == 0:
        return None
    _, lab = cv2.distanceTransformWithLabels(1 - ic, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    zy, zx = np.nonzero(ic); py = np.zeros(lab.max() + 1, np.int64); px = np.zeros(lab.max() + 1, np.int64)
    py[lab[zy, zx]] = zy; px[lab[zy, zx]] = zx
    return np.where(ic[..., None] == 1, Gs, Gs[py[lab], px[lab]])


def siluet(fv, m, Gs, As):
    """fv: & kutusu (h, w, 3) float 0-1 RGB; m: beklenen & maskesi (bool); Gs, As: kutuya olceklenmis AMP_YUZEY dokusu ve alfa.
    Doner (siluet bool, yol: 'doku' | 'olculemedi')."""
    bos = np.zeros(m.shape, bool)
    dis = cv2.dilate(m.astype(np.uint8), np.ones((15, 15), np.uint8)) == 0
    if dis.sum() < 50 or m.sum() < 10:
        return bos, "olculemedi"
    zemin = np.median(fv[dis], 0)
    G = beklenen_doku(np.clip(Gs, 0, 1), As)
    if G is None:
        return bos, "olculemedi"
    d = G - zemin; n2 = (d * d).sum(2); ok = n2 >= AYRIM
    if ok[m].mean() < 0.5:                                          # altin zeminden ayrilmiyor (& yok / silik / zemin & rengi): fail-closed
        return bos, "olculemedi"
    a = ((fv - zemin) * d).sum(2) / np.maximum(n2, AYRIM)
    r = (fv - zemin) - np.clip(a, 0, 1)[..., None] * d                # dogru parcasina dik bilesen (renk sapmasi)
    return ok & (a > PAY) & (np.sqrt((r * r).sum(2)) < DIK), "doku"
