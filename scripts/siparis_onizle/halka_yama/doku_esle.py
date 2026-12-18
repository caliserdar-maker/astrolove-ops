# DOKU ESLEME (19 Ara 2026; KARARLAR_20261218_32 / _35: "tum ogelerin renkleri ve dokulari ozgun sembolun rengi ve dokusu ile birebir aynI").
# renk_uyum.py ortanca Lab kaydirmasindan SONRA (yalniz DOKU_ESLE=1): her ogenin cekirdek L* dagilimi o ciftin ana sembolunun cekirdek
# L* dagilimina yuzdelik eslemesiyle getirilir (golge / parlama YERI korunur, ARALIGI sembolunki olur); ayni pikselin a*b*'si sembolde ayni
# L*'deki ortanca a*b*'ye cekilir (parlama / golge TONU sembolunki olur). Kenar pikseli alfa kadar (renk_uyum ile ayni yumusak gecis).
# Cekirdek = alfa > 0.95, 5x5 asindirma (renk_uyum / siparis_kapi ortanca maskesiyle AYNI; kenar karisimi olcuye girmez).
# 19 Ara deneme 1 dersi: piksel piksel yuzdelik eslemesi motorun ince grenini BUYUTTU (sembol puruzsuz saten; ince doku orani 2-3x -> 4-8x).
# Bu yuzden L* = taban (kenar koruyan bilateral; deneme 2'de Gauss taban lekelenmeyi buyuttu) + ince ayrinti: yuzdelik eslemesi TABANA uygulanir, ince ayrinti sembolun ince doku
# duzeyine KISILIR (hic buyutulmez); a*b* tablodan TABAN L*'ye gore okunur (renk tanesi olusmaz).
# olc(): kapi j (siparis_kapi.py) ve renk_olcum.json icin oge basina doku olcusu (esikler siparis_kapi.py'de, gerekce orada).
import numpy as np, cv2

Q = np.linspace(0, 100, 101)
NB = 24                                                     # ana L* yuzdelik kutulari (ton tablosu)
SIG_OLC = 1.0                                               # ince doku olcusu: cekirdekte ortanca |L* - Gauss_1px(L*)|


def lab(x):
    return cv2.cvtColor((np.asarray(x, np.float32).reshape(-1, 1, 3) / 255), cv2.COLOR_RGB2Lab).reshape(-1, 3)


def rgb(L):
    return np.clip(cv2.cvtColor(np.asarray(L, np.float32).reshape(-1, 1, 3), cv2.COLOR_Lab2RGB).reshape(-1, 3) * 255, 0, 255)


def cekirdek(a8):
    a = np.asarray(a8)
    esik = 242 if a.dtype == np.uint8 else 0.95 * (255 if a.max() > 1.5 else 1)
    return cv2.erode((a > esik).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0


def _bolge(P, z, K, ad):
    x, y = K[ad]; a = np.asarray(z[ad]); h, w = a.shape
    return P[y:y + h, x:x + w], a


def _Lharita(reg):
    return cv2.cvtColor(np.asarray(reg, np.float32) / 255, cv2.COLOR_RGB2Lab)


def _taban(L, w=None):
    """Kenar koruyan taban (bilateral, renk 8 L*, uzay 8 px, cap 17): bizotaj / kabarti kenarlari korunur, motorun lekelenmesi (deneme 2:
    Gauss tabanla esleme 10-20 px lekeleri buyuttu) tabana girmez. Zemin (koyu / acik) L* farki > 8 oldugundan tabana karismaz."""
    return cv2.bilateralFilter(np.ascontiguousarray(L, np.float32), 17, 8.0, 8.0)


def ince(Lr, m):
    """Ince doku: cekirdekte ortanca |L* - Gauss_SIG_OLC(L*)| (alfa ile agirlikli degil; cekirdek zaten ic)."""
    return float(np.median(np.abs(Lr[..., 0] - cv2.GaussianBlur(Lr[..., 0], (0, 0), SIG_OLC))[m]))


def ana_tablo(P, z, K):
    """Ana sembol cekirdeginden: TABAN L* yuzdelikleri (101) + taban L*'ye gore ortanca a*, b* (NB kutu) + ince doku duzeyi."""
    reg, a8 = _bolge(P, z, K, 'ana'); m = cekirdek(a8); Lr = _Lharita(reg)
    a = np.asarray(a8, np.float32); a = a / 255 if a.max() > 1.5 else a
    Lb = _taban(Lr[..., 0], a); L = np.stack([Lb[m], Lr[..., 1][m], Lr[..., 2][m]], 1); hf = ince(Lr, m)
    kenar = np.percentile(L[:, 0], np.linspace(0, 100, NB + 1))
    idx = np.clip(np.searchsorted(kenar, L[:, 0], side='right') - 1, 0, NB - 1)
    mL, ma, mb = [], [], []
    for k in range(NB):
        s = idx == k
        if s.sum() < 20: continue
        mL.append(np.median(L[s, 0])); ma.append(np.median(L[s, 1])); mb.append(np.median(L[s, 2]))
    o = np.argsort(mL)
    return dict(LQ=np.percentile(L[:, 0], Q), tL=np.array(mL)[o], ta=np.array(ma)[o], tb=np.array(mb)[o], hf=hf)


def _artan(v):
    v = np.maximum.accumulate(np.asarray(v, np.float64))
    return v + np.arange(len(v)) * 1e-6                     # interp icin kesin artan


def esle(P, z, K, ogeler, T=None):
    """P (H, W, 3) float32 RGB 0-255 yerinde degisir. Donus: oge basina {L_once: [P10, P50, P90], L_sonra: [...]}."""
    T = T or ana_tablo(P, z, K); rap = {}
    for ad in ogeler:
        if ad not in K: continue
        reg, a8 = _bolge(P, z, K, ad); a = np.asarray(a8, np.float32); a = a / 255 if a.max() > 1.5 else a
        m = cekirdek(a8); sec = a > 0.003
        if m.sum() < 50: rap[ad] = dict(atlandi='cekirdek < 50 piksel'); continue
        Lr = _Lharita(reg); Lc = Lr[..., 0][m]; Lb = _taban(Lr[..., 0], a)
        hf0 = ince(Lr, m); k = float(np.clip(T['hf'] / max(hf0, 1e-6), 0.0, 1.0))      # ince ayrinti yalniz kisilir
        Le = _artan(np.percentile(Lb[m], Q))
        Bn = np.interp(Lb[sec], Le, T['LQ']); Ln = Bn + k * (Lr[..., 0][sec] - Lb[sec])
        an = np.interp(Bn, T['tL'], T['ta']); bn = np.interp(Bn, T['tL'], T['tb'])
        X = Lr[sec].copy(); al = a[sec]
        X[:, 0] += al * (Ln - X[:, 0]); X[:, 1] += al * (an - X[:, 1]); X[:, 2] += al * (bn - X[:, 2])
        reg[sec] = rgb(X)
        rap[ad] = dict(L_once=np.round(np.percentile(Lc, [10, 50, 90]), 2).tolist(),
                       L_sonra=np.round(np.percentile(lab(reg[m])[:, 0], [10, 50, 90]), 2).tolist(),
                       ince_once=round(hf0, 3), ince_ana=round(T['hf'], 3), ayrinti_carpani=round(k, 3))
    return rap


def _de00(x, y):
    from skimage.color import deltaE_ciede2000
    return float(deltaE_ciede2000(np.asarray(x, np.float64)[None], np.asarray(y, np.float64)[None])[0])


def _ozellik(reg, a8):
    m = cekirdek(a8)
    if m.sum() < 50: return None
    Lr = _Lharita(reg)
    X = Lr[m]; L = X[:, 0]; p10, p50, p90 = np.percentile(L, [10, 50, 90])
    gx = cv2.Sobel(Lr[..., 0], cv2.CV_32F, 1, 0, ksize=3); gy = cv2.Sobel(Lr[..., 0], cv2.CV_32F, 0, 1, ksize=3)
    return dict(n=int(m.sum()), P10=round(float(p10), 2), P50=round(float(p50), 2), P90=round(float(p90), 2),
                parlama=np.median(X[L >= p90], 0), golge=np.median(X[L <= p10], 0), egim=round(float(np.median(np.hypot(gx, gy)[m])), 3), ince=ince(Lr, m))


def olc(P, z, K, ogeler):
    """Oge basina: dP10 / dP50 / dP90 (L*, oge - ana), parlama ve golge tonu dE00 (ust / alt %10 L* pikselleri ortancasi, ana ile),
    ince doku orani (cekirdek ortanca |L* - Gauss_1px| oge / ana; gren / kumlanma; KAPIYA girer),
    egim orani (cekirdek ortanca |grad L*| oge / ana; BILGI: sekil ve kalinliga bagli, kapiya girmez)."""
    ra, aa = _bolge(P, z, K, 'ana'); A = _ozellik(ra, aa); R = {}
    for ad in ogeler:
        if ad not in K: continue
        reg, a8 = _bolge(P, z, K, ad); o = _ozellik(reg, a8)
        if o is None: R[ad] = dict(olculemedi=True); continue
        R[ad] = dict(n=o['n'], L=[o['P10'], o['P50'], o['P90']], dP10=round(o['P10'] - A['P10'], 2), dP50=round(o['P50'] - A['P50'], 2),
                     dP90=round(o['P90'] - A['P90'], 2), parlama_dE00=round(_de00(o['parlama'], A['parlama']), 2),
                     golge_dE00=round(_de00(o['golge'], A['golge']), 2), ince_orani=round(o['ince'] / max(A['ince'], 1e-6), 3), egim_orani=round(o['egim'] / max(A['egim'], 1e-6), 3))
    return dict(ana=dict(L=[A['P10'], A['P50'], A['P90']], egim=A['egim'], ince=round(A['ince'], 3)), ogeler=R)
