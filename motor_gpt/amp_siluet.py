"""& kapisi (f) altin siluet olcumu (9 Ara 2026, saglik testi; Serdar onayi Merkez araciligiyla: "beyaz zeminde siluet zemin rengine
uzakliktan olculur, esik 0.90 AYNEN").
Eski formul (8 Eki): parlaklik V > 0.30-0.50 rampasi x sarilik (R - B) rampasi > 0.5. Koyu zeminde (MB, DB) altin-zemin kenar karisimi
ancak altin payi ~%50'yi gecince siluet sayilir; acik zeminde (PURE_WHITE) karisimin V'si hep yuksek ve sarilik rampasi %4 altinda
doyar: kenar pikselleri siluete girer, ince & (uzun mesajda kucuk punto) IoU 0.89 cikar (9 Ara kosu 48351660053, 48354292952).
Yeni: zemin rengi (beklenen & maskesinin 7 px disi, ortanca) acik ise (en parlak kanal >= ACIK_ZEMIN) her pikselin altin payi
a = (P - zemin) . (altin - zemin) / |altin - zemin|^2 ile olculur (altin = maskenin 2 px ici ortanca), siluet a > 0.5 (koyu zemindeki
etkin %50 payi ile ayni). Koyu zeminde ESKI formul AYNEN (sonuc bayt bayt ayni). Olculemeyen durum (zemin ya da ic pikseli yok,
altin zeminden ayrilmiyor) bos siluet doner: IoU 0, FAIL (fail-closed)."""
import numpy as np
import cv2

ACIK_ZEMIN = 0.5          # zemin ortancasinin en parlak kanali (0-1); MB / DB < 0.1, PURE_WHITE ~1.0
PAY = 0.5                 # altin payi esigi (koyu zemindeki etkin esikle ayni)


def eski_siluet(fv):
    V = fv.max(2); sari = fv[..., 0] - fv[..., 2]
    return (np.clip((V - 0.30) / 0.20, 0, 1) * np.clip((sari + 0.05) / 0.15, 0, 1)) > 0.5


def siluet(fv, m):
    """fv: & kutusu (h, w, 3) float 0-1 RGB; m: beklenen & maskesi (bool). Doner (siluet bool, yol: 'eski' | 'acik' | 'olculemedi')."""
    dis = cv2.dilate(m.astype(np.uint8), np.ones((15, 15), np.uint8)) == 0
    if dis.sum() < 50:
        return eski_siluet(fv), "eski"                              # zemin pikseli yok: eski davranis (kutu & ile dolu)
    zemin = np.median(fv[dis], 0)
    if float(zemin.max()) < ACIK_ZEMIN:
        return eski_siluet(fv), "eski"
    ic = cv2.erode(m.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
    if ic.sum() < 10:
        return np.zeros(m.shape, bool), "olculemedi"
    d = np.median(fv[ic], 0) - zemin; n2 = float(d @ d)
    if n2 < 0.02:                                                   # altin zeminden ayrilmiyor (& yok / silik): fail-closed
        return np.zeros(m.shape, bool), "olculemedi"
    return ((fv - zemin) @ d) / n2 > PAY, "acik"
