# DOKU ESLEME (19 Ara 2026; KARARLAR_20261218_32 / _35: "tum ogelerin renkleri ve dokulari ozgun sembolun rengi ve dokusu ile birebir aynI").
# renk_uyum.py ortanca Lab kaydirmasindan SONRA (yalniz DOKU_ESLE=1): her ogenin cekirdek L* dagilimi o ciftin ana sembolunun cekirdek
# L* dagilimina yuzdelik eslemesiyle getirilir (golge / parlama YERI korunur, ARALIGI sembolunki olur); ayni pikselin a*b*'si sembolde ayni
# L*'deki ortanca a*b*'ye cekilir (parlama / golge TONU sembolunki olur). Kenar pikseli alfa kadar (renk_uyum ile ayni yumusak gecis).
# Cekirdek = alfa > 0.95, 5x5 asindirma (renk_uyum / siparis_kapi ortanca maskesiyle AYNI; kenar karisimi olcuye girmez).
# Dersler: deneme 1 (piksel piksel yuzdelik) motorun ince grenini BUYUTTU (kumlanma); deneme 2 (Gauss taban) 10-20 px lekeleri buyuttu;
# deneme 3 (bilateral taban, uzay 8 px) kumlanmayi giderdi ama tabanda kalan 8-40 px lekeler germeyle buyudu (PR #196 inceleme madde 5:
# Akrep govdesi, E harfi, EMILY / JAMES'te cizgi boyunca lekeli seritler).
# 18 Ara (B1) yontemi: L* = taban + R (cizgi boyu kisa olcekli degisim) + orta bant (8-24 px) + ince ayrinti (gren). Yuzdelik eslemesi YALNIZ
# tabana (kalin ogelerde cizgi boyunca yumusatilmis; bizotaj kenari korunur) uygulanir; R kazanc 1 ile eklenir (ama tabanda kalan keskin gecisler
# germeyle buyuyebilir: asagida 18 Ara inceleme duzeltmesi), orta bant ve ince
# ayrinti sembolun duzeyine KISILIR (hic buyutulmez). a*b* tablodan esli TABAN L*'ye gore okunur (renk tanesi olusmaz).
# 18 Ara (PR #200 inceleme 1-3 + kalibrasyon kosusu 50325875109): yuzdelik germesi kaynaktaki yansima gecislerini keskin banda / tek lekeye
# ceviriyordu (cizgi boyu yerel enerji orani son / once 4.8-9.5; main yontemi 6.3-9.2; eslemesiz 1.06-1.86). yerel_sinirla(): esleme sonrasi
# cizgi boyu yerel artik (L* agirliksiz) enerjisi esleme oncesinin en cok YEREL_SINIR katina kisilir (2 tur); taban tonu ve ana eslemesi degismez.
# Son adim: oge ortanca Lab = ana (sabit kaydirma; buyuklugu rap kaydirma_dE00, kapi j UYARI).
# olc(): kapi j (siparis_kapi.py) ve doku_olcum.json icin oge basina doku olcusu; leke(): cizgi boyu leke duzeyi (kapi j leke orani:
# son / once, once = renk_uyum'un okudugu kaynak sayfa); leke_yerel(): yerel leke (kapi j ENGEL). Esikler siparis_kapi.py'de, gerekce orada.
import numpy as np, cv2

Q = np.linspace(0, 100, 101)
NB = 24                                                     # ana L* yuzdelik kutulari (ton tablosu)
SIG_OLC = 1.0                                               # ince doku olcusu: cekirdekte ortanca |L* - Gauss_1px(L*)|
KALIN = ('kucuk1', 'kucuk2', 'sonsuz', 'isim1', 'isim2', 'cember')   # cizgi boyu yumusatma (tagline haric: kucuk harfte ton 3.17'ye cikti)
PAR = dict(sr=8.0, s_kucuk=8.0, s_buyuk_yarim=12.0, d_buyuk_yarim=25, akis_N=8, akis_adim=3.0, akis_sr=8.0)
LEKE = dict(N=8, adim=3.0, sr=8.0, s0=2.0)                  # leke olcusu (kapi j): Gauss 2 px (gren disarida), cizgi boyu +-24 px
YEREL_SINIR, YEREL_SINIR_TUR = 1.2, 4                       # esle: cizgi boyu yerel artik enerjisi esleme oncesinin en cok 1,2 kati (4 tur oran adimi; Merkez 18 Ara, esik 3,0 sabit)
# 18 Ara (Merkez (B)): mutlak tavan X. KURAL (kosudan ONCE yazildi, sonuca gore degismez): X = sentetik duz zeminde 8 L* sigma 4 tek lekenin
# mutlak fark olcusu (farkd6 = en buyuk E(D_son - D_once), ~1,8 L*) yarisindan kucuk yuvarlak deger = 0,8 L*. Oran olcusu bizotaj birlesim
# noktasinda (E_once buyuk) 8 L* lekeyi gormuyor; mutlak fark yerden bagimsiz gorur ama temiz eslemenin degisimi de ona girer: X onu sinirlar.
# 18 Ara (Merkez C3): 0,8 L* ile temiz en kotu farkd6 2,79 >= 8 L* en dusuk 1,13 (aralik yok). Merkez karari X = 0,6 L*, yeniden olcum;
# Y kurali (siparis_kapi) aynen: Y = (temiz en kotu + 8 L* en dusuk) / 2, aralik yoksa Y konmaz.
YEREL_MUTLAK = 0.6
# 18 Ara (Merkez F2, teshis 50368003371 / 50370372422): 4 turda X'e inmiyordu (AQ MB cember esleme ici 1,77; D(dz) != dz zayiflatmasi + oran adimiyla
# cekisme). Yeni sira: oran adimi YEREL_SINIR_TUR tur, sonra YALNIZ X adimi, en buyuk E(D_son - D_once) <= YEREL_MUTLAK_PAY * X olana ya da
# YEREL_MUTLAK_TUR tura kadar (X adimi D_once'a yaklastirir: oran siniri bozulmaz).
YEREL_MUTLAK_TUR, YEREL_MUTLAK_PAY = 24, 1.05
YEREL = dict(N=8, adim=3.0, s0=2.0, se=(6.0,), taban=0.5)   # yerel leke (kapi j, PR #200 inceleme 1-3): L* agirliksiz cizgi boyu artik, yerel enerji sigma 6 px
UC = dict(dt=5.0, se=3.0)   # 18 Ara (Merkez (a)): uc / kenar bandi mutlak artik degisimi uc3 (L*, sigma 3); cekirdek (5x5 asinmis) ince uca lekenin cogunu almiyor


def lab(x):
    return cv2.cvtColor((np.asarray(x, np.float32).reshape(-1, 1, 3) / 255), cv2.COLOR_RGB2Lab).reshape(-1, 3)


def rgb(L):
    return np.clip(cv2.cvtColor(np.asarray(L, np.float32).reshape(-1, 1, 3), cv2.COLOR_Lab2RGB).reshape(-1, 3) * 255, 0, 255)


def cekirdek(a8):
    a = np.asarray(a8)
    esik = 242 if a.dtype == np.uint8 else 0.95 * (255 if a.max() > 1.5 else 1)
    return cv2.erode((a > esik).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0


def _alfa01(a8):
    a = np.asarray(a8, np.float32)
    return a / 255 if a.max() > 1.5 else a


def _bolge(P, z, K, ad):
    x, y = K[ad]; a = np.asarray(z[ad]); h, w = a.shape
    return P[y:y + h, x:x + w], a


def _Lharita(reg):
    return cv2.cvtColor(np.asarray(reg, np.float32) / 255, cv2.COLOR_RGB2Lab)


def ayir(L, a):
    """L (H, W) float32, a alfa 0-1 -> (taban, orta, ince). B8 = bilateral (renk 8 L*, uzay 8 px): bizotaj kenari korunur, gren (ince) ayrilir.
    Orta bant (8-24 px leke) yarim cozunurlukte iki bilateral farki (B8 - B24; ikisi de kenar korur); yalniz altinin icinde (kenardan 2-6 px'te
    yumusak sifira iner: yarim cozunurlukte kenar karisimi orta banda girmez)."""
    L = np.ascontiguousarray(L, np.float32)
    B8 = cv2.bilateralFilter(L, 17, PAR['sr'], PAR['s_kucuk'])
    H, W = L.shape; h2, w2 = max(1, H // 2), max(1, W // 2)
    Lh = cv2.resize(L, (w2, h2), interpolation=cv2.INTER_AREA)
    B8h = cv2.bilateralFilter(Lh, 9, PAR['sr'], PAR['s_kucuk'] / 2)
    Bbh = cv2.bilateralFilter(Lh, PAR['d_buyuk_yarim'], PAR['sr'], PAR['s_buyuk_yarim'])
    orta = cv2.resize(B8h - Bbh, (W, H), interpolation=cv2.INTER_LINEAR)
    dt = cv2.distanceTransform((np.asarray(a) > 0.5).astype(np.uint8), cv2.DIST_L2, 5)
    orta = orta * np.clip((dt - 2.0) / 4.0, 0.0, 1.0)
    return B8 - orta, orta, L - B8


def akis_yumusat(B, a, N, adim, sr):
    """B'yi yalniz CIZGI BOYUNCA yumusatir: yon = alfa uzaklik donusumunun esyukselti tegeti (cizgi yonu; L*'den bagimsiz). Ornekler alfa
    icinde ve L* farki sr ile agirlikli (bizotaj kenari korunur), Gauss agirlik sigma N*adim/2. Doner: cizgi boyunca duz B."""
    ic = (np.asarray(a) > 0.5).astype(np.float32)
    dt = cv2.GaussianBlur(cv2.distanceTransform(ic.astype(np.uint8), cv2.DIST_L2, 5), (0, 0), 2.0)
    gx = cv2.Sobel(dt, cv2.CV_32F, 1, 0, ksize=3); gy = cv2.Sobel(dt, cv2.CV_32F, 0, 1, ksize=3)
    n = np.hypot(gx, gy); ok = n > 1e-3; n = np.maximum(n, 1e-3)
    tx = np.where(ok, -gy / n, 0).astype(np.float32); ty = np.where(ok, gx / n, 0).astype(np.float32); del gx, gy, n, ok, dt
    H, W = B.shape; xs, ys = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
    B = np.ascontiguousarray(B, np.float32); acc = B.copy(); ws = np.ones_like(B); s2 = (N * adim / 2) ** 2
    for k in [i for i in range(-N, N + 1) if i]:
        mx = xs + k * adim * tx; my = ys + k * adim * ty
        Bs = cv2.remap(B, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        w = cv2.remap(ic, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT) * np.exp(-((Bs - B) ** 2) / (2 * sr * sr)) * np.exp(-((k * adim) ** 2) / (2 * s2))
        acc += w * Bs; ws += w
    return acc / ws


def duzey(x, m):
    return float(np.median(np.abs(x[m])))


def ince(Lr, m):
    """Ince doku: cekirdekte ortanca |L* - Gauss_SIG_OLC(L*)| (alfa ile agirlikli degil; cekirdek zaten ic)."""
    return float(np.median(np.abs(Lr[..., 0] - cv2.GaussianBlur(Lr[..., 0], (0, 0), SIG_OLC))[m]))


def leke(reg, a8):
    """Cizgi boyu leke duzeyi: cekirdekte ortanca |G - S|; G = Gauss LEKE['s0'] (gren disarida), S = G'nin cizgi boyunca (alfa uzaklik tegeti,
    +-N*adim px, L* farki sr ile agirlikli) ortalamasi. Bizotaj golgesi capraz yonde degisir (olcuye girmez); leke cizgi boyunca degisir."""
    m = cekirdek(a8)
    if m.sum() < 50: return None
    G = cv2.GaussianBlur(_Lharita(reg)[..., 0], (0, 0), LEKE['s0'])
    return float(np.median(np.abs(G - akis_yumusat(G, _alfa01(a8), LEKE['N'], LEKE['adim'], LEKE['sr']))[m]))


def _yerel_DL(L, a8):
    """L* agirliksiz cizgi boyu artik: D = G - S, G = Gauss YEREL['s0'] (L*), S = G'nin cizgi boyunca (alfa uzaklik tegeti, +-N*adim px) DUZ
    (L* farkiyla agirliksiz) ortalamasi. leke()'den farki: guclu leke sr agirligiyla yumusatmadan kacip S'de kalmaz (inceleme 2-3)."""
    G = cv2.GaussianBlur(np.ascontiguousarray(L, np.float32), (0, 0), YEREL['s0'])
    return G - akis_yumusat(G, _alfa01(a8), YEREL['N'], YEREL['adim'], 1e6), G


def _yerel_D(reg, a8):
    return _yerel_DL(_Lharita(reg)[..., 0], a8)


def yerel_sinirla(Ls, L0, a8, c):
    """Esleme sonrasi L* (Ls) cizgi boyu yerel artigini, esleme oncesi (L0) yerel enerjinin en cok c katina indirir (tek leke / keskin bant
    olusmaz; PR #200 kalibrasyonu: yansima gecisleri germeyle bant oluyordu). Doner: Ls'den cikarilacak duzeltme (H, W)."""
    m = cekirdek(a8); mf = m.astype(np.float32)
    if m.sum() < 50: return np.zeros_like(Ls)
    D0, _ = _yerel_DL(L0, a8); se = YEREL['se'][0]; E0 = _enerji(D0, mf, se); t = YEREL['taban'] * float(np.median(E0[m]))
    hedef = c * np.maximum(E0, t); del E0; dz = np.zeros_like(Ls)
    ek = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * int(se) + 1, 2 * int(se) + 1))
    for _ in range(YEREL_SINIR_TUR):                        # her tur: artik yeniden olculur, asan yerde kisilir (tek tur yetmiyor: 4.84 -> 3.69)
        D1, _ = _yerel_DL(Ls - dz, a8); E1 = _enerji(D1, mf, se)
        f = np.clip(hedef / np.maximum(E1, 1e-6), 0.0, 1.0) ** 2       # karesi + komsuluk en kucugu: enerji penceresindeki tum katkilar kisilir
        dz += (1.0 - cv2.erode(f, ek)) * D1; del E1, f
    for _ in range(YEREL_MUTLAK_TUR if YEREL_MUTLAK else 0):   # 18 Ara (B, F2): mutlak tavan, artik DEGISIMI (D_son - D_once) yerel enerjisi en cok X L*
        D1, _ = _yerel_DL(Ls - dz, a8); Dd = D1 - D0; del D1; Ed = _enerji(Dd, mf, se)
        if float(Ed[m].max()) <= YEREL_MUTLAK_PAY * YEREL_MUTLAK: break
        g = np.clip(YEREL_MUTLAK / np.maximum(Ed, 1e-6), 0.0, 1.0) ** 2
        dz += (1.0 - cv2.erode(g, ek)) * Dd; del Dd, g, Ed
    return dz


def _enerji(D, mf, se):
    """Cekirdek icinde (normalize Gauss, sigma se) yerel RMS: E = sqrt(Gauss(D^2 m) / Gauss(m)); kenar disi piksel ortalamaya girmez."""
    return np.sqrt(cv2.GaussianBlur(D * D * mf, (0, 0), se) / np.maximum(cv2.GaussianBlur(mf, (0, 0), se), 1e-6))


def leke_yerel(reg, reg_once, a8, reg_girdi=None):
    """Yerel leke (kapi j, ENGEL): r = E_son / max(E_once, taban * ortanca E_once) cekirdekte (E = _enerji(_yerel_D), sigma se); doner en buyuk
    r (max6: kapi), P99.9 ve en buyuk mutlak artis E_son - E_once (L*; bilgi). Ortanca degil UST uc: tek yerel leke de gorunur (inceleme 1).
    Tona gore bolunmus oran (18 Ara kalibrasyon 2) eslemesiz sayfada 2.3-4.2 gurultu verdi: kullanilmaz.
    reg_girdi (18 Ara Merkez F1): farkd6 ve uc3 referansi = esleme girdisi beklenen (girdi_beklenen; renk_uyum oge kaydirmasi formulle);
    verilmezse reg_once. max6 / fark6 / E0 reg_once'a gore (degismez)."""
    m = cekirdek(a8)
    if m.sum() < 50: return None
    mf = m.astype(np.float32); D1, _ = _yerel_D(reg, a8); D0, _ = _yerel_D(reg_once, a8); se = YEREL['se'][0]
    E1 = _enerji(D1, mf, se)[m]; E0 = _enerji(D0, mf, se)[m]; k = str(int(se))
    r = E1 / np.maximum(E0, YEREL['taban'] * float(np.median(E0)))
    Dg = D0 if reg_girdi is None else _yerel_D(reg_girdi, a8)[0]             # 18 Ara (F1): mutlak olculer esleme girdisi beklenene gore
    Ed = _enerji(D1 - Dg, mf, se)[m]                                     # 18 Ara (B): mutlak artik degisimi (L*), yerden bagimsiz; kapi j esigi Y
    mi = _alfa01(a8) > 0.5; bu = mi & (cv2.distanceTransform(mi.astype(np.uint8), cv2.DIST_L2, 5) < UC['dt'])   # 18 Ara (Merkez (a)): ince uc / kenar
    uc = round(float(_enerji(D1 - Dg, bu.astype(np.float32), UC['se'])[bu].max()), 3) if bu.sum() >= 20 else None   #   bandi (asinmamis alfa > 0,5, dt < 5)
    return {'max' + k: round(float(r.max()), 3), 'p999_' + k: round(float(np.percentile(r, 99.9)), 3), 'fark' + k: round(float((E1 - E0).max()), 3),
            'E0_' + k: round(float(np.median(E0)), 3), 'farkd' + k: round(float(Ed.max()), 3), 'uc3': uc}


def ana_tablo(P, z, K):
    """Ana sembol cekirdeginden: TABAN L* yuzdelikleri (101) + taban L*'ye gore ortanca a*, b* (NB kutu) + ince doku ve orta bant duzeyi."""
    reg, a8 = _bolge(P, z, K, 'ana'); m = cekirdek(a8); Lr = _Lharita(reg)
    Tb, O, I = ayir(Lr[..., 0], _alfa01(a8))
    L = np.stack([Tb[m], Lr[..., 1][m], Lr[..., 2][m]], 1); hf = ince(Lr, m)
    kenar = np.percentile(L[:, 0], np.linspace(0, 100, NB + 1))
    idx = np.clip(np.searchsorted(kenar, L[:, 0], side='right') - 1, 0, NB - 1)
    mL, ma, mb = [], [], []
    for k in range(NB):
        s = idx == k
        if s.sum() < 20: continue
        mL.append(np.median(L[s, 0])); ma.append(np.median(L[s, 1])); mb.append(np.median(L[s, 2]))
    o = np.argsort(mL)
    return dict(LQ=np.percentile(L[:, 0], Q), tL=np.array(mL)[o], ta=np.array(ma)[o], tb=np.array(mb)[o], hf=hf, orta=duzey(O, m),
                med=np.median(Lr[m], 0))                    # ana cekirdek ortanca Lab (kapi b ile ayni olcu): esleme sonrasi oge ortancasi buna cekilir


def _artan(v):
    v = np.maximum.accumulate(np.asarray(v, np.float64))
    return v + np.arange(len(v)) * 1e-6                     # interp icin kesin artan


def esle(P, z, K, ogeler, T=None):
    """P (H, W, 3) float32 RGB 0-255 yerinde degisir. Donus: oge basina {L_once, L_sonra, carpanlar}."""
    T = T or ana_tablo(P, z, K); rap = {}
    for ad in ogeler:
        if ad not in K: continue
        reg, a8 = _bolge(P, z, K, ad); a = _alfa01(a8)
        m = cekirdek(a8); sec = a > 0.003
        if m.sum() < 50: rap[ad] = dict(atlandi='cekirdek < 50 piksel'); continue
        Lr = _Lharita(reg); Lc = Lr[..., 0][m]
        Tb, O, I = ayir(Lr[..., 0], a)
        R = np.zeros_like(Tb)
        if ad in KALIN:                                     # cizgi boyu kisa olcekli degisim (leke) eslemenin DISINDA, kazanc 1
            S = akis_yumusat(Tb, a, PAR['akis_N'], PAR['akis_adim'], PAR['akis_sr']); R = Tb - S; Tb = S
        hf0 = ince(Lr, m); k = float(np.clip(T['hf'] / max(hf0, 1e-6), 0.0, 1.0))      # ince ayrinti yalniz kisilir
        o0 = duzey(O, m); g = float(np.clip(T['orta'] / max(o0, 1e-6), 0.0, 1.0))      # orta bant yalniz kisilir
        Le = _artan(np.percentile(Tb[m], Q))
        Bn = np.interp(Tb[sec], Le, T['LQ']); Ln = Bn + R[sec] + g * O[sec] + k * I[sec]
        an = np.interp(Bn, T['tL'], T['ta']); bn = np.interp(Bn, T['tL'], T['tb'])
        X = Lr[sec].copy(); al = a[sec]
        X[:, 0] += al * (Ln - X[:, 0]); X[:, 1] += al * (an - X[:, 1]); X[:, 2] += al * (bn - X[:, 2])
        if YEREL_SINIR:                                     # yerel artik siniri (germe tek tek bant / leke yapmasin)
            Ls = Lr[..., 0].copy(); Ls[sec] = X[:, 0]; X[:, 0] -= yerel_sinirla(Ls, Lr[..., 0], a8, YEREL_SINIR)[sec]; del Ls
        kay = T['med'] - np.median(X[m[sec]], 0)            # sabit kaydirma: oge ortanca Lab = ana (doku / leke degismez; kapi b)
        X += al[:, None] * kay[None]
        reg[sec] = rgb(X)
        rap[ad] = dict(L_once=np.round(np.percentile(Lc, [10, 50, 90]), 2).tolist(),
                       L_sonra=np.round(np.percentile(lab(reg[m])[:, 0], [10, 50, 90]), 2).tolist(),
                       ince_once=round(hf0, 3), ince_ana=round(T['hf'], 3), ayrinti_carpani=round(k, 3),
                       orta_once=round(o0, 3), orta_ana=round(T['orta'], 3), orta_carpani=round(g, 3), cizgi_boyu=ad in KALIN,
                       kaydirma_Lab=np.round(kay, 3).tolist(), kaydirma_dE00=round(_de00(T['med'] - kay, T['med']), 3))   # kapi j (UYARI): kaydirma buyuklugu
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


OGELER_RU = ('kucuk1', 'kucuk2', 'sonsuz', 'isim1', 'isim2', 'tagline', 'cember')   # renk_uyum.py OGELER (ayni sira)


def _ru_ic(a8):
    a = np.asarray(a8).astype(np.float32) / 255
    return a, cv2.erode((a > 0.95).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0


def girdi_beklenen(R, z, K):
    """18 Ara (Merkez F1): esleme girdisi beklenen = kaynak sayfa R'ye renk_uyum.py oge kaydirmasi AYNI formulle (renk_uyum.py 56-64: Lana -
    ortanca(oge), cekirdek a > 0.95 + 5x5, alfa a > 0.003 agirlikli, sirayla, RGB kirpma). R degismez; doner (I float32 tam sayfa, d {oge: Lab})."""
    I = np.asarray(R, np.float32).copy(); d = {}
    def ort(ad):
        x, y = K[ad]; a, m = _ru_ic(z[ad]); return np.median(lab(I[y:y + a.shape[0], x:x + a.shape[1]][m]), 0)
    La = ort('ana')
    for ad in OGELER_RU:
        if ad not in K: continue
        x, y = K[ad]; a, m = _ru_ic(z[ad]); h, w = a.shape; d[ad] = La - ort(ad)
        reg = I[y:y + h, x:x + w]; sec = a > 0.003
        L = lab(reg[sec]) + d[ad][None, :] * a[sec][:, None]
        reg[sec] = rgb(L)
    return I, d


def kaydirma_kontrol(F, R, a8, d):
    """18 Ara (Merkez F1 sarti): son sayfadaki oge kaydirmasi formulle beklenen mi. cekirdek = |ortanca Lab(F - R) - d| (dE76, a > 0.95 + 5x5);
    kenar = |ortanca(L_F - L_R - a * d_L)| (L*, 0.5 <= a < 0.95 bandi; alfa agirligi). Esleme oge ortancasini ana'ya ceker (d ile ayni hedef)."""
    a, m = _ru_ic(a8); LF, LR = lab(np.asarray(F, np.float32).reshape(-1, 3)).reshape(F.shape), lab(np.asarray(R, np.float32).reshape(-1, 3)).reshape(R.shape)
    c = float(np.linalg.norm(np.median((LF - LR)[m], 0) - np.asarray(d))); b = (a >= 0.5) & (a < 0.95)
    k = float(abs(np.median((LF[..., 0] - LR[..., 0] - a * float(d[0]))[b]))) if b.sum() >= 20 else None
    return dict(cekirdek=round(c, 3), kenar=None if k is None else round(k, 3), d=np.round(np.asarray(d, float), 3).tolist())


def olc(P, z, K, ogeler, once=None, girdi=None):
    """Oge basina: dP10 / dP50 / dP90 (L*, oge - ana), parlama ve golge tonu dE00 (ust / alt %10 L* pikselleri ortancasi, ana ile),
    ince doku orani (cekirdek ortanca |L* - Gauss_1px| oge / ana; gren / kumlanma; KAPIYA girer),
    egim orani (cekirdek ortanca |grad L*| oge / ana; BILGI: sekil ve kalinliga bagli, kapiya girmez),
    once verilirse (esleme oncesi kaynak sayfa, ayni geometri) leke orani = leke(son) / leke(once) (KAPIYA girer; eslemenin cizgi boyu
    lekeyi buyutmedigi) ve leke_ana orani (leke(son) / leke(ana); BILGI)."""
    ra, aa = _bolge(P, z, K, 'ana'); A = _ozellik(ra, aa); R = {}
    la = leke(ra, aa) if once is not None else None
    for ad in ogeler:
        if ad not in K: continue
        reg, a8 = _bolge(P, z, K, ad); o = _ozellik(reg, a8)
        if o is None: R[ad] = dict(olculemedi=True); continue
        R[ad] = dict(n=o['n'], L=[o['P10'], o['P50'], o['P90']], dP10=round(o['P10'] - A['P10'], 2), dP50=round(o['P50'] - A['P50'], 2),
                     dP90=round(o['P90'] - A['P90'], 2), parlama_dE00=round(_de00(o['parlama'], A['parlama']), 2),
                     golge_dE00=round(_de00(o['golge'], A['golge']), 2), ince_orani=round(o['ince'] / max(A['ince'], 1e-6), 3), egim_orani=round(o['egim'] / max(A['egim'], 1e-6), 3))
        if once is not None:
            ls, lo = leke(reg, a8), leke(_bolge(once, z, K, ad)[0], a8)
            if ls is None or lo is None: R[ad] = dict(olculemedi=True); continue
            R[ad].update(leke=round(ls, 4), leke_once=round(lo, 4), leke_orani=round(ls / max(lo, 1e-6), 3), leke_ana=round(ls / max(la or 0, 1e-6), 3))
            yr = leke_yerel(reg, _bolge(once, z, K, ad)[0], a8, None if girdi is None else _bolge(girdi, z, K, ad)[0])
            if yr is None: R[ad] = dict(olculemedi=True); continue
            R[ad]['yerel'] = yr
    return dict(ana=dict(L=[A['P10'], A['P50'], A['P90']], egim=A['egim'], ince=round(A['ince'], 3), leke=None if la is None else round(la, 4)), ogeler=R)
