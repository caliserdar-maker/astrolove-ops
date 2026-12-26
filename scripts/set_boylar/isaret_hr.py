"""12 tek burc isaretini yuksek cozunurluge tasir (bicim korunur, altin doku ozgun sembolle eslenir).

Yontem (AI yok, kodla):
 1. Bicim: hale payi cikarilmis alt piksel kaplama -> bikubik buyutme -> kontur izi -> yay boyunca Gauss
    yumusatma -> kenar yumusatmali (AA) yeniden doldurma (vektor benzeri, basamak yok); dis hale bikubik buyutulur.
 2. Golgelendirme (varsayilan GOLGE=eski): eski isaretin guvenilir ic pikselleri (kenardan >=2,5 px) doldurulup
    bikubik buyutulur; eski pah yuzleri temiz oldugu icin bant olusmaz. (GOLGE=model: pah yonu + kenar
    uzakligi en kucuk kareler modeli; kenar basamaklarina duyarli, bant yapti, yalniz karsilastirma icin.)
 3. Doku ve renk: L* dagilimi ozgun cift sembolunun cekirdek dagilimina egimi sinirli 3 dugumlu esleme ile; a*b* sembolde
    ayni L*'deki ortanca tondan alinir (renk_uyum / DOKU_ESLE mantigi); ince gren sembolun kendi
    guc spektrumundan sentezlenir, sembolun ince doku duzeyine olceklenir.
Kullanim: python isaret_hr.py --kaynak DIR --sembol ANA.png --cikti DIR [--olcek 5]
"""
import argparse, glob, json, os
import numpy as np
import cv2
from PIL import Image
from skimage import color
import sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from akis import geo_teget, akis_ortala

ap = argparse.ArgumentParser()
ap.add_argument('--kaynak', required=True)
ap.add_argument('--sembol', required=True)
ap.add_argument('--cikti', required=True)
ap.add_argument('--olcek', type=float, default=5.0)
ap.add_argument('--burc', default='')  # virgulle liste
ap.add_argument('--hedef_h', type=float, default=0)  # cekirdek yuksekligi en az bu kadar px olsun (olcek gerekirse buyur)
a = ap.parse_args()
os.makedirs(a.cikti, exist_ok=True)
S = a.olcek
KONTUR_SIGMA = float(os.environ.get('KONTUR_SIGMA', 2.0))  # eski px, yay boyunca
KONTUR_SIGMA2 = float(os.environ.get('KONTUR_SIGMA2', 6.0))  # eski px; duz/yumusak kenarda ikinci (genis) yumusatma, 0 = kapali
KAPLAMA_SS = int(os.environ.get('KAPLAMA_SS', 4))  # kenar kaplamasi icin ince izgara kati; 1 = eski LINE_AA
KONTUR_SAPMA = float(os.environ.get('KONTUR_SAPMA', 0.6))  # eski px; genis yumusatma bu kadardan az sapiyorsa kenar duz sayilir
KALAN_SIGMA = float(os.environ.get('KALAN_SIGMA', 25.0))  # eski px
YON_SIGMA = float(os.environ.get('YON_SIGMA', 0.8))  # eski px
GRAD_SIGMA = float(os.environ.get('GRAD_SIGMA', 1.2))  # eski px
KOSE_ACI = float(os.environ.get('KOSE_ACI', 45.0))  # derece; bu donusten keskin yer kose sayilir
KOSE_ARALIK = float(os.environ.get('KOSE_ARALIK', 1.5))  # eski px
KOSE_GENIS = float(os.environ.get('KOSE_GENIS', 1.5))  # eski px; kose cevresinde ham kontur agirligi
BILATERAL_RENK = float(os.environ.get('BILATERAL_RENK', 3.0))  # L* birimi
BILATERAL_TUR = int(os.environ.get('BILATERAL_TUR', 2))
KENAR_UZUNLUK = float(os.environ.get('KENAR_UZUNLUK', 3.0))  # eski px; kenar seridinde kontur boyunca yari uzunluk
HALE_BANT = float(os.environ.get('HALE_BANT', 2.0))  # eski px
KOSE_SONDUR = float(os.environ.get('KOSE_SONDUR', 0.2))  # ic kose tepesinde izdusum sondurme esigi (arka plan orani); 0 = kapali
KENAR_DERIN = float(os.environ.get('KENAR_DERIN', 3.5))  # eski px
TEGET_UZUNLUK = float(os.environ.get('TEGET_UZUNLUK', 4.0))  # eski px; sirt boyunca yari uzunluk
HALE = os.environ.get('HALE', 'yok')  # yok: eski isaretin parlama halesi alinmaz (ozgun sembolde hale yok); eski: eski hale korunur
AKIS_UZUNLUK = float(os.environ.get('AKIS_UZUNLUK', 12.0))  # eski px; kontura paralel akis boyunca yari uzunluk (0 = kapali)
AKIS_RENK = float(os.environ.get('AKIS_RENK', 6.0))  # L*; akis ortalamasinda pah kirisimini koruyan renk agirligi
VEKTOR_SIGMA = float(os.environ.get('VEKTOR_SIGMA', 0.0))  # eski px; >0 ise yon vektoru cekirdek icinde yumusatilir


def lab_of(rgb_u8, parca=512):
    """rgb2lab satir parcalariyla (bellek: tam goruntu float64 kopyalari yok)."""
    out = np.empty(rgb_u8.shape, np.float32)
    for y in range(0, rgb_u8.shape[0], parca):
        out[y:y + parca] = color.rgb2lab(rgb_u8[y:y + parca].astype(np.float32) / 255.0)
    return out


def rgb_of(lab3, parca=512):
    out = np.empty(lab3.shape, np.float32)
    for y in range(0, lab3.shape[0], parca):
        out[y:y + parca] = color.lab2rgb(lab3[y:y + parca])
    return out


def sdf(alfa01):
    """Isaretli uzaklik (px): iceride +, disarda -; kenarda alfa ile alt piksel."""
    ic = (alfa01 >= 0.5).astype(np.uint8)
    d_in = cv2.distanceTransform(ic, cv2.DIST_L2, 5)
    d_out = cv2.distanceTransform(1 - ic, cv2.DIST_L2, 5)
    s = np.where(ic > 0, d_in - 0.5, -(d_out - 0.5)).astype(np.float32)
    kenar = np.abs(s) < 1.0
    s[kenar] = (alfa01[kenar] - 0.5)  # alt piksel kenar
    return s


# ---------- sembol: renk LUT, L* dagilimi, gren spektrumu ----------
sem = np.array(Image.open(a.sembol).convert('RGBA'))
sa = sem[..., 3].astype(np.float32) / 255
sc = cv2.erode((sa > 0.95).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
slab = lab_of(sem[..., :3])
sL = slab[..., 0][sc]
SEM_P = np.percentile(sL, np.arange(0, 100.5, 0.5))
bins = np.linspace(sL.min(), sL.max(), 41)
idx = np.clip(np.digitize(sL, bins) - 1, 0, 39)
lut_a = np.array([np.median(slab[..., 1][sc][idx == i]) if np.any(idx == i) else np.nan for i in range(40)])
lut_b = np.array([np.median(slab[..., 2][sc][idx == i]) if np.any(idx == i) else np.nan for i in range(40)])
ok = ~np.isnan(lut_a)
cent = (bins[:-1] + bins[1:]) / 2
lut_a = np.interp(cent, cent[ok], lut_a[ok]); lut_b = np.interp(cent, cent[ok], lut_b[ok])
# gren: sembol L* - Gauss(1.5) yuksek gecisi; 48x48 tam cekirdek yamalarindan ortalama guc spektrumu
LS = slab[..., 0]
hp = LS - cv2.GaussianBlur(LS, (0, 0), 1.5)
cc = cv2.erode(sc.astype(np.uint8), np.ones((48, 48), np.uint8))
ys, xs = np.nonzero(cc)
rng = np.random.default_rng(7)
sec = rng.choice(len(ys), size=min(400, len(ys)), replace=False)
P = 48
psd = np.zeros((P, P), np.float64)
for k in sec:
    y0, x0 = ys[k] - P // 2, xs[k] - P // 2
    patch = hp[y0:y0 + P, x0:x0 + P]
    if patch.shape != (P, P):
        continue
    psd += np.abs(np.fft.fft2(patch - patch.mean())) ** 2
cekirdek_k = np.real(np.fft.fftshift(np.fft.ifft2(np.sqrt(psd)))).astype(np.float32)
cekirdek_k /= np.sqrt((cekirdek_k ** 2).sum())
SEM_INCE = float(np.median(np.abs(LS - cv2.GaussianBlur(LS, (0, 0), 1.0))[sc]))
SEM_HP_STD = float(hp[sc].std())
sem_med = np.median(slab[sc], axis=0)


def ozellik(theta, dn, maske):
    """Pah yuzu (egim yonu, 4. derece Fourier) + kenar uzakligi profili (yerel px)."""
    th = theta[maske]; d = dn[maske]
    f = [np.ones_like(th)]
    for k in range(1, 3):
        f += [np.cos(k * th), np.sin(k * th)]
    for t in (1.5, 4.0):  # puruzsuz kenar profili (basamak yok)
        f.append(np.exp(-d / t).astype(np.float32))
    return np.stack(f, 1)


def teget_ortala(L, tx, ty, ell):
    """L'yi her pikselde (tx, ty) yonu boyunca +-ell px Gauss agirlikli ortalar (cekirdek disi agirliksiz)."""
    H, W = L.shape
    wm = (L > 0).astype(np.float32)
    Lw = L * wm
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    top = np.zeros_like(L); agr = np.zeros_like(L)
    for t in np.linspace(-ell, ell, 2 * int(ell // 2) + 1):
        g = float(np.exp(-0.5 * (t / (ell / 2)) ** 2))
        t = np.float32(t); mx = xx + t * tx; my = yy + t * ty
        top += g * cv2.remap(Lw, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
        agr += g * cv2.remap(wm, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT)
    return np.where((wm > 0) & (agr > 1e-3), top / np.maximum(agr, 1e-3), L).astype(np.float32)


def yon(dist, sigma):
    gx = cv2.Sobel(cv2.GaussianBlur(dist, (0, 0), sigma), cv2.CV_32F, 1, 0, ksize=3)
    gy = cv2.Sobel(cv2.GaussianBlur(dist, (0, 0), sigma), cv2.CV_32F, 0, 1, ksize=3)
    return np.arctan2(gy, gx)


_oj = os.path.join(a.cikti, 'OLCUM_ISARET_HR.json')
rapor = json.load(open(_oj)) if os.path.exists(_oj) else {}
burclar = a.burc.split(',') if a.burc else [os.path.splitext(os.path.basename(p))[0] for p in sorted(glob.glob(os.path.join(a.kaynak, '*.png')))]
for ad in burclar:
    im = np.array(Image.open(os.path.join(a.kaynak, ad + '.png')).convert('RGBA'))
    h, w = im.shape[:2]
    A = im[..., 3].astype(np.float32) / 255
    lab = lab_of(im[..., :3])
    L0 = lab[..., 0]
    core0 = A >= 0.5
    _yy = np.nonzero(core0.any(1))[0]
    S = max(a.olcek, a.hedef_h / (_yy[-1] - _yy[0] + 1)) if a.hedef_h else a.olcek
    # ---- 1. bicim: kontur izi + yay boyunca yumusatma (vektor benzeri) ----
    H, W = int(round(h * S)), int(round(w * S))
    # cekirdek kaplamasi: kenar alfasindan hale payi cikarilir (alt piksel kenar konumu korunur)
    d_dis = cv2.distanceTransform((~core0).astype(np.uint8), cv2.DIST_L2, 5)
    halka = ((d_dis >= 1.5) & (d_dis <= 4.5)).astype(np.float32)
    hmap = cv2.GaussianBlur(A * halka, (0, 0), 3) / (cv2.GaussianBlur(halka, (0, 0), 3) + 1e-6)
    hmap = np.clip(hmap, 0, 0.45)
    cek0 = np.clip((A - hmap) / (1 - hmap), 0, 1)
    cek0 = np.where(d_dis > 2.5, 0.0, cek0).astype(np.float32)
    up = cv2.resize(cek0, (W, H), interpolation=cv2.INTER_CUBIC)
    ikili = (up >= 0.5).astype(np.uint8)
    del up
    kont, hier = cv2.findContours(ikili, cv2.RETR_CCOMP, cv2.CHAIN_APPROX_NONE)
    del ikili
    SH = 4  # alt piksel kaydirma (1/16 px)
    cekirdek_u8 = np.zeros((H, W), np.uint8)
    sig_k = KONTUR_SIGMA * S
    def yumusat(c):
        p = c[:, 0, :].astype(np.float64)
        n = len(p)
        if n < 8:
            return np.round(p * (1 << SH)).astype(np.int32)[:, None, :]
        r = int(min(3 * sig_k, n // 2 - 1))
        t = np.arange(-r, r + 1); g = np.exp(-0.5 * (t / sig_k) ** 2); g /= g.sum()
        pp = np.concatenate([p[-r:], p, p[:r]])
        x = np.convolve(pp[:, 0], g, 'valid'); y = np.convolve(pp[:, 1], g, 'valid')
        q = np.stack([x, y], 1)
        # iki olcekli yumusatma: kaynak kenar basamaklari (uzun basamakli neredeyse duz kenar) genis
        # olcekte silinir; genis olcek gercek egriden ayriliyorsa (sapma buyuk) dar olcek kalir
        if KONTUR_SIGMA2 > 0:
            s2 = KONTUR_SIGMA2 * S
            r2 = int(min(3 * s2, n // 2 - 1))
            if r2 > r:
                t2 = np.arange(-r2, r2 + 1); g2 = np.exp(-0.5 * (t2 / s2) ** 2); g2 /= g2.sum()
                pp2 = np.concatenate([p[-r2:], p, p[:r2]])
                q2 = np.stack([np.convolve(pp2[:, 0], g2, 'valid'), np.convolve(pp2[:, 1], g2, 'valid')], 1)
                dv = np.linalg.norm(q2 - q, axis=1)
                # sapmayi yay boyunca genislet (egri ucunda gecis yumusak olsun)
                rr = int(min(2 * s2, n // 2 - 1))
                dvp = np.concatenate([dv[-rr:], dv, dv[:rr]])
                dmax = np.lib.stride_tricks.sliding_window_view(dvp, 2 * rr + 1).max(1)
                w2 = np.clip((KONTUR_SAPMA * S - dmax) / (0.5 * KONTUR_SAPMA * S), 0, 1)
                w2 = np.convolve(np.concatenate([w2[-r:], w2, w2[:r]]), g, 'valid')[:, None]
                q = w2 * q2 + (1 - w2) * q
        # kose koruma: sivri uc ve keskin donuslerde ham kontur kullanilir (yumusatma ucu yuvarlamasin)
        k = max(2, int(KOSE_ARALIK * S))
        if n > 4 * k:
            # donus dar olcekte yumusatilmis konturda olculur: eski kenarin tek piksellik basamaklari
            # (buyutmede 45 derece ustu donus gibi gorunur) kose sayilmaz; gercek sivri uc yine yakalanir
            qd = np.stack([x, y], 1)
            v1 = qd - np.roll(qd, k, 0); v2 = np.roll(qd, -k, 0) - qd
            cosa = (v1 * v2).sum(1) / (np.linalg.norm(v1, axis=1) * np.linalg.norm(v2, axis=1) + 1e-9)
            kose = cosa < np.cos(np.radians(KOSE_ACI))
            if kose.any():
                idx = np.nonzero(kose)[0]
                ii = np.arange(n)
                dmin = np.min(np.abs(ii[:, None] - idx[None, :]), axis=1) if len(idx) < 2000 else np.zeros(n)
                dmin = np.minimum(dmin, n - dmin)
                w = np.exp(-0.5 * (dmin / (KOSE_GENIS * S)) ** 2)[:, None]
                q = w * p + (1 - w) * q
        return np.round(q * (1 << SH)).astype(np.int32)[:, None, :]
    dis = [yumusat(c) for i, c in enumerate(kont) if hier[0][i][3] < 0]
    ic = [yumusat(c) for i, c in enumerate(kont) if hier[0][i][3] >= 0]
    # gercek kaplama kenar yumusatmasi: OpenCV LINE_AA kenari tam piksele oturtur (az egimli kenarda
    # basamak); bunun yerine KAPLAMA_SS kat ince izgarada keskin doldurulur, alan ortalamasiyla kucultulur
    SS = KAPLAMA_SS
    if SS > 1:
        cekirdek = np.zeros((H, W), np.float32)
        bant = max(64, int(2.0e8 // (W * SS * SS)))  # satir bandi (bellek)
        mrk = ((SS - 1) << SH) // 2  # kaba piksel merkezi ince izgarada SS*i + (SS-1)/2
        dis_s = [c * SS + mrk for c in dis]; ic_s = [c * SS + mrk for c in ic]
        for y0 in range(0, H, bant):
            y1 = min(H, y0 + bant)
            m = SS  # bant kenari payi (genisletme icin)
            tuval = np.zeros(((y1 - y0) * SS + 2 * m, W * SS), np.uint8)
            ofs = (0, (m - y0 * SS) * (1 << SH))  # offset kaydirilmis birimde
            cv2.fillPoly(tuval, dis_s, 255, lineType=cv2.LINE_8, shift=SH, offset=ofs)
            if ic_s:
                cv2.fillPoly(tuval, ic_s, 0, lineType=cv2.LINE_8, shift=SH, offset=ofs)
            # kontur noktalari sinir piksellerinin merkezinden gecer; gercek sinir 0,5 kaba px disarida
            tuval = cv2.dilate(tuval, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (SS + 1, SS + 1)))[m:-m]
            cekirdek[y0:y1] = cv2.resize(tuval, (W, y1 - y0), interpolation=cv2.INTER_AREA).astype(np.float32) / 255
            del tuval
        del cekirdek_u8
    else:
        cv2.fillPoly(cekirdek_u8, dis, 255, lineType=cv2.LINE_AA, shift=SH)
        if ic:
            cv2.fillPoly(cekirdek_u8, ic, 0, lineType=cv2.LINE_AA, shift=SH)
        cekirdek = cekirdek_u8.astype(np.float32) / 255
        del cekirdek_u8
    core1 = cekirdek >= 0.5
    hale = cv2.resize(np.where(core0, 0, A), (W, H), interpolation=cv2.INTER_CUBIC)
    hale = (np.clip(hale, 0, 1) * (cekirdek < 0.5) * (1 - cekirdek)).astype(np.float32)
    A1 = np.maximum(cekirdek, hale) if HALE == 'eski' else cekirdek.copy()
    del hale
    GOLGE = os.environ.get('GOLGE', 'eski')
    m1 = core1
    r2 = None
    if GOLGE == 'model':
        # ---- 2. golge modeli: en yakin kenar yonu (pah yuzu) + kenar uzakligi ----
        d1 = cv2.distanceTransform(core1.astype(np.uint8), cv2.DIST_L2, cv2.DIST_MASK_PRECISE)
        th1 = yon(-d1, GRAD_SIGMA * S)  # kenara dogru egim yonu (puruzsuz)
        if VEKTOR_SIGMA > 0:  # kenar basamaklarindan gelen kucuk yon sapmalarini sil
            wv = core1.astype(np.float32); sv = VEKTOR_SIGMA * S
            cs = cv2.GaussianBlur(np.cos(th1) * wv, (0, 0), sv); sn = cv2.GaussianBlur(np.sin(th1) * wv, (0, 0), sv)
            th1 = np.arctan2(sn, cs); del wv, cs, sn
        th1 = np.where(core1, th1, 0).astype(np.float32)
        # eski cozunurlukte uydurma: yeni alanlar eski piksel merkezlerinde orneklenir
        cy = np.clip((np.arange(h) * S + S / 2).astype(int), 0, H - 1); cx = np.clip((np.arange(w) * S + S / 2).astype(int), 0, W - 1)
        th0 = th1[np.ix_(cy, cx)]; d0 = d1[np.ix_(cy, cx)] / S; c0s = core1[np.ix_(cy, cx)]
        fit_m = core0 & c0s & (A > 0.98) & (d0 >= 1.5)
        X0 = ozellik(th0, d0, fit_m)
        coef, *_ = np.linalg.lstsq(X0, L0[fit_m], rcond=None)
        model0 = np.zeros_like(L0); model0[fit_m] = X0 @ coef
        kal = np.zeros_like(L0); kal[fit_m] = L0[fit_m] - model0[fit_m]
        sig = KALAN_SIGMA
        num = cv2.GaussianBlur(kal, (0, 0), sig); den = cv2.GaussianBlur(fit_m.astype(np.float32), (0, 0), sig)
        kal_lp = np.where(den > 1e-3, num / np.maximum(den, 1e-3), 0).astype(np.float32)
        m1 = core1
        X1 = ozellik(th1, d1 / S, m1)
        L1 = np.zeros((H, W), np.float32)
        L1[m1] = X1 @ coef
        del X1
        # yon nicemlemesi ve sirt: model cekirdek icinde agirlikli Gauss ile yumusatilir (sirt ~4 px yumusak, parlak cizgi yok)
        wm = core1.astype(np.float32); sg = YON_SIGMA * S
        L1 = cv2.GaussianBlur(L1 * wm, (0, 0), sg) / (cv2.GaussianBlur(wm, (0, 0), sg) + 1e-6)
        L1 = L1 + cv2.resize(kal_lp, (W, H), interpolation=cv2.INTER_CUBIC)
        L1 = np.where(core1, L1, 0).astype(np.float32)
        del wm
        r2 = 1 - np.var(L0[fit_m] - model0[fit_m] - kal_lp[fit_m]) / np.var(L0[fit_m])
    else:
        # eski isaretin kendi golgesi: guvenilir ic pikseller (kenar yumusatmasi disi) doldurulup bikubik buyutulur;
        # eski yuzeyler temiz oldugu icin bant olusmaz, sirt 5 px icinde kalir (baskida ~0,3 mm)
        guv = core0 & (A > 0.98) & (cv2.distanceTransform(core0.astype(np.uint8), cv2.DIST_L2, 5) >= 2.5)
        L0u = np.clip(L0 * 2.55, 0, 255).astype(np.uint8)
        L0f = cv2.inpaint(L0u, (~guv).astype(np.uint8), 4, cv2.INPAINT_TELEA).astype(np.float32) / 2.55
        # eski gorseldeki dusuk genlikli lekeler (sikistirma izi) esleme egimiyle buyumesin: kenar koruyan suzgec
        # (sirt ve pah gecisleri BILATERAL_RENK'ten buyuk oldugu icin korunur)
        for _ in range(BILATERAL_TUR):
            L0f = cv2.bilateralFilter(L0f, 7, BILATERAL_RENK, 3)
        L1 = np.where(core1, cv2.resize(L0f, (W, H), interpolation=cv2.INTER_CUBIC), 0).astype(np.float32)
    # ---- 2b. sirt boyunca yumusatma: eski piksel izgarasindan gelen sirt basamaklarini siler ----
    # yapi tensoru ile yerel sirt yonu bulunur, L* yalniz bu yon boyunca (cekirdek icinde agirlikli) ortalanir;
    # sirta dik yonde keskinlik korunur.
    if TEGET_UZUNLUK > 0:
        Lb = cv2.GaussianBlur(L1, (0, 0), 0.6 * S)
        gx = cv2.Sobel(Lb, cv2.CV_32F, 1, 0, ksize=3); gy = cv2.Sobel(Lb, cv2.CV_32F, 0, 1, ksize=3)
        del Lb
        rho = 2.0 * S
        jxx = cv2.GaussianBlur(gx * gx, (0, 0), rho); jxy = cv2.GaussianBlur(gx * gy, (0, 0), rho); jyy = cv2.GaussianBlur(gy * gy, (0, 0), rho)
        del gx, gy
        phi = 0.5 * np.arctan2(2 * jxy, jxx - jyy)  # egim yonu
        del jxx, jxy, jyy
        tx = (-np.sin(phi)).astype(np.float32); ty = np.cos(phi).astype(np.float32)  # teget
        del phi
        L1 = teget_ortala(L1, tx, ty, TEGET_UZUNLUK * S)
        del tx, ty
    # ---- 2b2. kontura paralel akis ortalamasi: eski kenar basamaklarindan yuzlere tasan yatay izler (yuvarlak leke
    # dizisi) silinir. Yon bicimden gelir (L'deki izler yonu saptiramaz); renk agirligi pah kirisimini korur.
    if AKIS_UZUNLUK > 0:
        gtx, gty, _ = geo_teget(core1, 1.0 * S)
        L1 = akis_ortala(L1, core1, gtx, gty, AKIS_UZUNLUK * S, adim=2.0, renk=AKIS_RENK)
        L1 = np.where(core1, L1, 0).astype(np.float32)
        del gtx, gty
    # ---- 2c. kenar seridi: eski kenarin basamakli koyu pikselleri (kesik iz) yerine ic yuzey kenara tasinir ----
    # kenardan KENAR_DERIN eski px icindeki her piksel, normal boyunca o derinlikteki (dar seritte yari genisligin
    # %60'i) L degerini alir; sonra kontur boyunca ortalanir.
    if KENAR_DERIN > 0:
        d1 = cv2.distanceTransform(core1.astype(np.uint8), cv2.DIST_L2, 5)
        db = cv2.GaussianBlur(d1, (0, 0), 1.0 * S)
        nx = cv2.Sobel(db, cv2.CV_32F, 1, 0, ksize=3); ny = cv2.Sobel(db, cv2.CV_32F, 0, 1, ksize=3)
        nn = np.sqrt(nx * nx + ny * ny) + 1e-6
        nx = (nx / nn).astype(np.float32); ny = (ny / nn).astype(np.float32)
        del db, nn
        D = KENAR_DERIN * S
        r = int(2 * D) | 1
        dmax = cv2.dilate(d1, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (r, r)))
        Deff = np.minimum(D, 0.6 * dmax)
        adim = np.clip(Deff - d1, 0, None).astype(np.float32)
        yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
        Lp = cv2.remap(L1, xx + adim * nx, yy + adim * ny, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        del yy, xx, adim, dmax
        Lp = np.where(core1 & (Lp > 0), Lp, L1).astype(np.float32)
        tx, ty = -ny, nx
        Lp = teget_ortala(np.where(core1, Lp, 0).astype(np.float32), tx, ty, KENAR_UZUNLUK * S)
        wb = np.clip((Deff - d1) / (0.5 * S), 0, 1).astype(np.float32)
        # ic kose tepesi: arka plan kamasinin ucunda normaller tek noktadan isinsal acilir ve izdusum diski tek
        # halkadan doldurup "boncuk" yapar. En yakin arka plan noktasinin cevresindeki arka plan orani dusukse
        # (duz kenarda ~0,5, dar kama ucunda ~0,1) izdusum sondurulur.
        if KOSE_SONDUR > 0:
            bg = (~core1).astype(np.float32)
            rr = int(D) | 1
            fb = cv2.blur(bg, (2 * rr + 1, 2 * rr + 1))
            del bg
            _, lbl = cv2.distanceTransformWithLabels(core1.astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
            by, bx = np.nonzero(~core1)
            fbz = np.concatenate([[0.5], fb[by, bx]]).astype(np.float32)
            del by, bx, fb
            fbn = fbz[lbl]
            del lbl, fbz
            ks = np.clip((fbn - KOSE_SONDUR) / 0.15, 0, 1).astype(np.float32)
            del fbn
            ks = cv2.GaussianBlur(ks, (0, 0), 0.5 * S)
            wb = wb * ks
            del ks
        L1 = np.where(core1, L1 * (1 - wb) + Lp * wb, 0).astype(np.float32)
        del tx, ty, nx, ny, Lp, wb, d1, Deff
    # ---- 3. doku: yuzdelik esleme + gren ----
    v = L1[m1]
    # olcum bolgesi (kenardan 3 eski px iceri): esleme ve kapi ayni bolgeden
    c1 = cv2.erode(core1.astype(np.uint8), np.ones((int(3 * S), int(3 * S)), np.uint8)) > 0
    # yumusak esleme: 2/10/25/50/75/90/98 yuzdelik dugumlu parcali dogru, her parcanin egimi genel egimin 1/5..5 kati
    # (siralama tabanli tam esleme dar parlaklik araligini gerip bant yapiyordu)
    PK = np.array([2, 10, 25, 50, 75, 90, 98])
    q = np.percentile(L1[c1], PK); t = np.interp(PK, np.arange(0, 100.5, 0.5), SEM_P)
    q = q + np.arange(len(q)) * 1e-4
    g = (t[-1] - t[0]) / max(q[-1] - q[0], 1e-6)
    egim = np.clip(np.diff(t) / np.diff(q), g / 5, 5 * g)
    c = int(np.nonzero(PK == 50)[0][0])
    o = np.empty_like(t); o[c] = t[c]
    for i in range(c + 1, len(PK)):
        o[i] = o[i - 1] + egim[i - 1] * (q[i] - q[i - 1])
    for i in range(c - 1, -1, -1):
        o[i] = o[i + 1] - egim[i] * (q[i + 1] - q[i])
    # egim siniri bir parcayi kirptiysa hata p10 ve p90 arasinda paylastirilir (sabit kaydirma; egimler degismez)
    i10, i90 = int(np.nonzero(PK == 10)[0][0]), int(np.nonzero(PK == 90)[0][0])
    o = o - 0.5 * ((o[i10] - t[i10]) + (o[i90] - t[i90]))
    print(ad, "esleme q", np.round(q, 1).tolist(), "t", np.round(t, 1).tolist(), "o", np.round(o, 1).tolist(), flush=True)
    Lm = np.interp(v, q, o)
    Lm = np.where(v < q[0], o[0] + (v - q[0]) * egim[0], Lm)
    Lm = np.where(v > q[-1], o[-1] + (v - q[-1]) * egim[-1], Lm)
    Lf = np.zeros_like(L1); Lf[m1] = Lm
    # kenar disina bir kac px uzat (yumusak kenar icin renk)
    dout = cv2.distanceTransform((~m1).astype(np.uint8), cv2.DIST_L2, 5)
    HB = HALE_BANT * S  # cekirdek disinda yeni altin rengin eski hale rengine gecis bandi (yeni px)
    dil = dout <= HB + 2
    inp = cv2.inpaint(np.clip(Lf * 2.55, 0, 255).astype(np.uint8), ((~m1) & dil).astype(np.uint8), 3, cv2.INPAINT_TELEA)
    Lf = np.where(m1, Lf, inp.astype(np.float32) / 2.55)
    beyaz = np.random.default_rng(abs(hash(ad)) % 2 ** 31).standard_normal((H, W)).astype(np.float32)
    gren = cv2.filter2D(beyaz, -1, cekirdek_k, borderType=cv2.BORDER_REFLECT)
    del beyaz
    def _ince(x, m=m1):
        return float(np.median(np.abs(x - cv2.GaussianBlur(x, (0, 0), 1.0))[m]))
    g1 = gren / (_ince(gren) + 1e-6)  # birim ince doku
    del gren
    hrgb = cv2.resize(im[..., :3], (W, H), interpolation=cv2.INTER_CUBIC).astype(np.float32) / 255
    # cekirdek + 1 px tam yeni renk, sonra HB boyunca eski hale rengine dogrusal gecis (eski kenarin basamakli koyu
    # pikselleri hale icinde kesik iz yapmasin)
    kar = np.clip(1 - (dout - 1) / HB, 0, 1)[..., None].astype(np.float32); del dout

    def ciz(k):
        Lg = np.clip(Lf + g1 * k, 0, 100)
        ai = np.interp(Lg, cent, lut_a).astype(np.float32); bi = np.interp(Lg, cent, lut_b).astype(np.float32)
        rgb = rgb_of(np.stack([Lg, ai, bi], -1).astype(np.float32)); del ai, bi, Lg
        if HALE == 'eski':
            rgb = rgb * kar + hrgb * (1 - kar)
        return np.dstack([np.clip(rgb * 255 + 0.5, 0, 255).astype(np.uint8), np.clip(A1 * 255 + 0.5, 0, 255).astype(np.uint8)])

    k = SEM_INCE
    for _ in range(3):
        k *= SEM_INCE / max(_ince(Lf + g1 * k), 1e-6)
    out = ciz(k)
    # 8 bit RGB nicemlemesi ince dokuyu artirir: son goruntuden olcup bir kez duzelt
    nlab = lab_of(out[..., :3])
    ince1 = _ince(nlab[..., 0], c1)
    if abs(ince1 / SEM_INCE - 1) > 0.02:
        k *= (SEM_INCE / ince1) ** 1.5
        out = ciz(k); nlab = lab_of(out[..., :3])
    del hrgb, kar, g1
    Image.fromarray(out, 'RGBA').save(os.path.join(a.cikti, ad + '.png'), optimize=False)
    # ---- olcum ----
    geri = cv2.resize(A1, (w, h), interpolation=cv2.INTER_AREA)
    iou = float(((geri >= 0.5) & core0).sum() / ((geri >= 0.5) | core0).sum())
    c0 = cv2.erode(core0.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
    m_old = np.median(lab[c0], 0); m_new = np.median(nlab[c1], 0)
    de_old = float(color.deltaE_ciede2000(m_old[None], m_new[None])[0])
    de_sem = float(color.deltaE_ciede2000(sem_med[None], m_new[None])[0])
    p_new = np.percentile(nlab[..., 0][c1], [10, 50, 90]).round(1).tolist()
    p_old = np.percentile(lab[..., 0][c0], [10, 50, 90]).round(1).tolist()
    p_sem = np.percentile(sL, [10, 50, 90]).round(1).tolist()
    # cekirdek yuksekligi (px)
    yy = np.nonzero(core1.any(1))[0]
    rapor[ad] = dict(eski_boyut=[w, h], yeni_boyut=[W, H], cekirdek_yukseklik_px=int(yy[-1] - yy[0] + 1),
                     iou=round(iou, 4), dE00_eski=round(de_old, 2), dE00_sembol=round(de_sem, 2),
                     L_p10_50_90_yeni=p_new, L_eski=p_old, L_sembol=p_sem,
                     ince_doku_yeni=round(float(np.median(np.abs(nlab[..., 0] - cv2.GaussianBlur(nlab[..., 0], (0, 0), 1.0))[c1])), 3),
                     ince_doku_sembol=round(SEM_INCE, 3), golge_modeli_r2=(round(float(r2), 3) if r2 is not None else None), golge=GOLGE,
                     kapi=False)
    r = rapor[ad]
    r['dL_p10'] = round(p_new[0] - p_sem[0], 2); r['dL_p90'] = round(p_new[2] - p_sem[2], 2)
    r['ince_orani'] = round(r['ince_doku_yeni'] / SEM_INCE, 3)
    # kapi: bicim (IoU), renk (sembolle ortanca dE00), parlaklik dagilimi (p10/p90 farki), ince doku orani (_32)
    r['kapi_ayrinti'] = dict(iou=iou >= 0.97, dE00_sembol=de_sem <= 2.0, dL_p10=abs(r['dL_p10']) <= 2.0,
                             dL_p90=abs(r['dL_p90']) <= 2.0, ince=abs(r['ince_orani'] - 1) <= 0.05)
    r['kapi'] = bool(all(r['kapi_ayrinti'].values()))
    rapor[ad]['olcek'] = round(S, 3)
    print(ad, rapor[ad], flush=True)
    json.dump(rapor, open(_oj, 'w'), indent=1)

