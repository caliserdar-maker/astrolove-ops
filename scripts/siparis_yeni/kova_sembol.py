"""Kova tek burc posteri ve dijitali: halkadaki kucuk Kova-Kova sembolu 1,35 kat buyuk, cizgisi biraz kalin (Serdar 30 Ara 2026 17:48 "Evet").
Neden: iki dalgali sembol cok yassi oldugu icin en uzun kenar siniri (158) onu obur 11 sembolden cok daha ince birakiyordu.
Yalniz istekte "kova": 1 olan TEK posterde / dijital pakette kullanilir (girdi.py, config "tek_burc_kova_buyuk"). Uclu ve ikili set, cift posteri, hayvan posteri bu dosyayi cagirmaz:
uclu sette sembol altin daire icindedir (ic cap 202 birim), buyuk hali sigmaz.
kapi_tek.py olculeri burayi CAGIRMADAN yeniden hesaplar."""
CIFT = "AQUARIUS_AQUARIUS"
KAT = 1.35                                                 # boy
KALIN = 13 / 4603                                          # cizginin her yanina eklenen kalinlik, sembol enine oran


def kalin(a):
    """RGBA sembolun cizgisini her yandan kalinlastirir; eklenen piksel en yakin altin pikselinin rengini alir"""
    import cv2
    import numpy as np
    r = round(a.shape[1] * KALIN)
    n = r + 2
    p = cv2.copyMakeBorder(a, n, n, n, n, cv2.BORDER_CONSTANT, value=(0, 0, 0, 0))
    al = cv2.dilate(p[..., 3], cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1)))
    dolu = p[..., 3] >= 200
    _, e = cv2.distanceTransformWithLabels((~dolu).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    renk = np.zeros((int(e.max()) + 1, 3), np.uint8)
    renk[e[dolu]] = p[..., :3][dolu]
    return np.dstack([renk[e], al])


def uygula(U):
    """tek_uret modulunu (dosyasini degistirmeden) buyuk Kova sembolune gecirir. Ayni surecte bir kez; geri_al(U) asil hale dondurur."""
    if getattr(U, "_kova", False):
        return
    asil_oge, asil_koy, hazir = U.halka_ogeleri, U.YR.koy, {}

    def ogeler(b):
        r = asil_oge(b)
        if b != "AQUARIUS":
            return r
        if not hazir:
            a = dict(r)[CIFT]
            hazir.update(ham=a, yeni=kalin(a))
        return [(c, hazir["yeni"] if c == CIFT else a) for c, a in r]

    def koy(z, a, cx, cy, w):
        if hazir and a is hazir["yeni"]:                   # w: tum resmin en uzun kenar sinirina (158) gore eni; cizgi payi sinirin disinda tutulur
            w *= KAT * a.shape[1] / hazir["ham"].shape[1]
        return asil_koy(z, a, cx, cy, w)

    U.halka_ogeleri, U.YR.koy, U._kova = ogeler, koy, (asil_oge, asil_koy)


def geri_al(U):
    """ayni surecte sonraki siparis eski boyla cizilecekse: yama tasmasin"""
    if getattr(U, "_kova", False):
        U.halka_ogeleri, U.YR.koy = U._kova
        U._kova = False
