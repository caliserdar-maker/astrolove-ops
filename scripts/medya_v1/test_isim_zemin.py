#!/usr/bin/env python3
"""isim_kalinti yerel zemin + harf yakini soluk esigi testi (10 Ara 2026, Karar 2; Merkez karari (b)). Ag YOK.

GERCEK veri: testdata_zemin/CI_11x14_uzun_isim_bant.npz = 9 Ara saglik testi TANI 2 kosusunun (48401141448)
kapiya giren isim bandi (B), HAM koruma maskesi (Yt) ve render bolgesi (alan); CHAMPAGNE_IVORY 11x14, sahte
isimler MAXIMILIAN / CAGLAYANGUL, olcekli (2400 x k) yerlesim. Kapi esikleri ayni kosunun raporundan.

A  bilinen PASS: yeni kod bu temiz bantta 0 kalinti verir.
B  referans: eski yontem (b8c8c4b kodunun birebir kopyasi) ayni bantta 4 kalinti verir (yanlis FAIL yeniden uretilir).
C  gevseme yok: sentetik soluk altin iz (60 nokta x guc 6/7/8/9 x bolge dar harf ici / harf yakini / acik zemin)
   her hucrede yeni >= eski yakalama.
D  bilinen FAIL: bandin kendi harf seklinden eski isim ucu hayaleti (yarim saydam harf rengi) yeni kodda FAIL.
E  mutasyon: (1) eski zemin dolgusu, (2) harf yakini esigi 14, (3) soluk L esigi bozuk -> ilgili kontrol FAIL verir.
"""
import sys
from pathlib import Path

import numpy as np
import cv2

sys.path.insert(0, str(Path(__file__).resolve().parent))
import siparis_dosyasi as sd                                     # noqa: E402

VERI = Path(__file__).resolve().parent / "testdata_zemin" / "CI_11x14_uzun_isim_bant.npz"
K = 3300 / 2400.0                                                # 11x14 baski genisligi 3300 px
ES = {"altin_L": 24.0, "soluk_L": 5.0, "soluk_rb": 14.0, "soluk_rb_harf": 10.0}   # kosu raporu: serit p99.99 [4.0, 8.0]
GUCLER = (6, 7, 8, 9)
SONUC = []


def kontrol(ad, ok, ayrinti=""):
    SONUC.append(bool(ok))
    print(("PASS " if ok else "FAIL ") + ad + ("" if ok else f"  ({ayrinti})"), flush=True)


z = np.load(VERI)
B0 = z["B"].astype(np.float32); YT = z["Yt"].astype(bool); ALAN = z["alan"].astype(bool)
EN_AZ = max(int(round(sd.ISIM_KALINTI_ALAN * K * K)), 2)


# ---- eski yontem: b8c8c4b scripts/medya_v1/siparis_dosyasi.py _yerel_zemin + _iz_haritasi (birebir) ----
def eski_yerel_zemin(L, k, haric=None, kaydir=0.0):
    r = max(int(round(sd.ZEMIN_YARICAP * k)) | 1, 3)
    r = min(r, 255)

    def mb(x):
        return cv2.medianBlur(np.clip(x + kaydir, 0, 255).astype(np.uint8), r).astype(np.float32) - kaydir
    if haric is None or not haric.any() or haric.all():
        return mb(L)
    h = cv2.dilate(haric.astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
    if h.all():
        return mb(L)
    X = L.copy(); X[h] = float(np.median(L[~h]))
    Z = mb(X)
    X[h] = Z[h]
    return mb(X)


def eski_harita(Bb, k, haric, e, zemin=eski_yerel_zemin):
    L = Bb @ np.array([0.299, 0.587, 0.114], np.float32)
    dL = L - zemin(L, k, haric)
    rb = Bb[..., 0] - Bb[..., 2]
    ws = rb - zemin(rb, k, haric, kaydir=128.0)
    altin = (np.abs(dL) > e["altin_L"]) & (rb > 20)
    yon = 1.0 if float(np.median(L)) < 128.0 else -1.0
    soluk = (ws > e["soluk_rb"]) & (yon * dL > e["soluk_L"])
    return altin, soluk


def yeni_harita(Bb, k, haric, e):
    a, s, _dL, _ws = sd._iz_haritasi(Bb, k, haric, e)
    return a, s


def kalinti(harita, B, Y, A, e):
    a, s = harita(B, K, Y, e)
    kal = ((a | s) & ~Y & A).astype(np.uint8)
    n, _lab, st, _ = cv2.connectedComponentsWithStats(kal, 8)
    return sum(1 for i in range(1, n) if st[i][4] >= EN_AZ)


def iz_ekle(B, y, x, guc):
    """2400 uzayinda ~1.5 x 2 px soluk altin iz: L duser, R-B artar (eski isim ucu)."""
    B = B.copy()
    B[y - 1:y + 2, x - 1:x + 1, 0] -= guc * 0.4
    B[y - 1:y + 2, x - 1:x + 1, 1] -= guc
    B[y - 1:y + 2, x - 1:x + 1, 2] -= guc * 2.2
    return B


R_ = max(int(round(sd.ZEMIN_YARICAP * K)) | 1, 3)


def yakalandi(harita, B, y, x, e):
    x0 = max(x - 3 * R_, 0); x1 = min(x + 3 * R_, B.shape[1])
    a, s = harita(B[:, x0:x1], K, YT[:, x0:x1], e)
    kal = (a | s) & ~YT[:, x0:x1]
    return int(kal[y - 2:y + 3, x - x0 - 2:x - x0 + 2].sum()) >= 2


def noktalar():
    d = cv2.distanceTransform((~YT).astype(np.uint8), cv2.DIST_L2, 5)
    oran = cv2.blur(YT.astype(np.float32), (21, 21))
    yp = eski_harita(B0, K, YT, ES)
    yp = cv2.dilate(((yp[0] | yp[1]) & ~YT).astype(np.uint8), np.ones((9, 9), np.uint8)) > 0   # eskinin yanlis FAIL yeri disi
    rng = np.random.default_rng(1); out = {}
    for ad, sec in (("dar harf ici", (d > 2) & (d < 8) & (oran > 0.45)), ("harf yakini", (d > 3) & (d < 15)),
                    ("acik zemin", d > 40)):
        sec = sec & ~yp & ALAN; sec[:3] = sec[-3:] = False; sec[:, :3] = sec[:, -3:] = False
        ys, xs = np.nonzero(sec)
        idx = rng.choice(len(ys), 60, replace=False)
        out[ad] = [(int(ys[i]), int(xs[i])) for i in idx]
    return out


NOKTA = noktalar()


def tablo(harita, e):
    return {(ad, g): sum(yakalandi(harita, iz_ekle(B0, y, x, g), y, x, e) for (y, x) in pts)
            for ad, pts in NOKTA.items() for g in GUCLER}


def hayalet(B):
    """Eski isim ucu (29 Eyl GIFT_9518 bulgusu: plate'te eski yazi uclari): bandin kendi harf maskesi 60 px saga
    kaydirilir, yalniz harflerin UST 6 satiri (uc / serif) yarim saydam harf rengiyle (alfa 0.2) basilir.
    Olcum (10 Ara): alfa 0.1-0.15 iki yontemde de esik altinda (dL ~ -14, R-B kaymasi < 10, kapi tanimi);
    alfa 0.2: eski 29 (4'u yanlis FAIL) / yeni 25 kalinti."""
    ys = np.nonzero(YT.any(1))[0]
    Y = np.zeros_like(YT); Y[:, 60:] = YT[:, :-60]
    s = np.zeros_like(Y); s[ys.min():ys.min() + 6] = True; Y &= s
    Y &= ~cv2.dilate(YT.astype(np.uint8), np.ones((7, 7), np.uint8)).astype(bool)   # yeni harfin uzerine basma
    renk = np.median(B0[YT], axis=0)
    C = B.copy(); C[Y] = 0.8 * C[Y] + 0.2 * renk
    return C, Y


def main():
    # A + B
    nA = kalinti(yeni_harita, B0, YT, ALAN, ES)
    kontrol("A bilinen PASS: gercek temiz bant (MAXIMILIAN 11x14 olcekli) yeni kodda 0 kalinti", nA == 0, f"{nA} kalinti")
    nB = kalinti(eski_harita, B0, YT, ALAN, ES)
    kontrol("B referans: eski yontem ayni bantta 4 kalinti (Karar 2 yanlis FAIL yeniden uretildi)", nB == 4, f"{nB}")
    # C
    te = tablo(eski_harita, ES); ty = tablo(yeni_harita, ES)
    for kk in sorted(te):
        print(f"   {kk[0]:13s} guc {kk[1]}: eski {te[kk]:2d} / yeni {ty[kk]:2d} (60)")
    eksik = {kk: (te[kk], ty[kk]) for kk in te if ty[kk] < te[kk]}
    kontrol("C gevseme yok: her bolge ve gucte yeni >= eski", not eksik, eksik)
    kontrol("C eski yontem guc 9 acik zeminde calisiyor (olcum gecerli)", te[("acik zemin", 9)] >= 55, te[("acik zemin", 9)])
    # D
    H, Y = hayalet(B0)
    nD = kalinti(yeni_harita, H, YT, ALAN, ES)
    kontrol("D bilinen FAIL: eski isim ucu hayaleti (alfa 0.2) yeni kodda FAIL (>= 10 kalinti)", nD >= 10 and Y.sum() > 500, f"{nD} kalinti, hayalet {int(Y.sum())} px")
    # E mutasyonlar
    asil = sd._yerel_zemin
    try:
        sd._yerel_zemin = eski_yerel_zemin
        m1 = kalinti(yeni_harita, B0, YT, ALAN, ES)
    finally:
        sd._yerel_zemin = asil
    kontrol("E1 mutasyon: eski zemin dolgusu -> A kontrolu FAIL verir", m1 != 0, m1)
    es14 = dict(ES, soluk_rb_harf=14.0); asil_h = sd.ISIM_IZ_RB_HARF
    try:
        sd.ISIM_IZ_RB_HARF = 14.0
        tm = {kk: sum(yakalandi(yeni_harita, iz_ekle(B0, y, x, kk[1]), y, x, es14) for (y, x) in NOKTA[kk[0]])
              for kk in (("dar harf ici", 6), ("dar harf ici", 7))}
    finally:
        sd.ISIM_IZ_RB_HARF = asil_h
    kontrol("E2 mutasyon: harf yakini esigi 14 -> C kontrolu FAIL verir", any(tm[kk] < te[kk] for kk in tm), {kk: (te[kk], tm[kk]) for kk in tm})
    m3 = kalinti(yeni_harita, H, YT, ALAN, dict(ES, soluk_L=50.0, altin_L=200.0))
    kontrol("E3 mutasyon: soluk / altin L esigi bozuk -> D kontrolu FAIL verir", m3 == 0, m3)
    n_f = SONUC.count(False)
    print(f"\n{len(SONUC) - n_f} PASS / {n_f} FAIL")
    return 1 if n_f else 0


if __name__ == "__main__":
    sys.exit(main())
