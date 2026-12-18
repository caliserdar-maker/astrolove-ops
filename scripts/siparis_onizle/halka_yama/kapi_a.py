"""Kapi a, HALKA_DUZELT=1 yolu (4 Ara 2026, Kapi-A-3A; Serdar "Evet", KARARLAR_20261204_186 / _187). Yalniz siparis_kapi.py'nin
HALKA_DUZELT=1 blogundan ve olcum betiginden (galeri_yeni_altin/kapi_a_kusur.py) cagrilir; bayrak kapaliyken hic yuklenmez.
Neden: kapi a 9 Eki'de titresimsiz kayitla kalibre edildi; 19 Kas'tan beri HALKA_DUZELT=1 ana kopyaya YCbCr TPDF + kroma Gauss (sigma 1.0)
ekliyor ve bu gurultu zeminde ana_ort'u ~0.31 sisiriyor (RAPOR_KAPI_A_OLCUM_20261204, kosu 47300951662). Bu yolda kapi a, kodlama ONCESI
goruntude (renk_uyum: halka_kodla.kaynak_yaz -> {c}_7200x10800_REF.png) olculur. Formul ve esikler DEGISMEZ (olc = siparis_kapi.py kapi a
ile ayni: 0.5 / 10 / 0.5 / 10 / kume). Kodlamanin bir kusur saklamamasi icin AYRI kodlayici kontrolu (ana kopya JPEG - PNG):
  (karo) 32x32 karo, kanal basina ISARETLI fark ortalamasinin mutlak en buyugu kod_karo_max <= 1.0 (tum goruntu);
  (ana) ana kutusunda ham fark (piksel basina kanallarin en buyugu) %99.9 kod_ana_p999 <= 10;
  (ii) tum goruntu ham fark %99.9 kod_p999 <= 10; (iii) ham fark > 10 piksellerinin en buyuk bagli kumesi (8 komsu) <= kume_esik.
4 Ara v2 (KARARLAR_20261204_216, Serdar "Ok"): eski (i) tum goruntu isaretli kanal ortalamasi <= 0.25 KALKTI (kosu 47332414657: temiz 78/78
R +0.33..+0.34, kodlayicinin 0'da tek yonlu kirpma sapmasi, gorulmez); degeri bilgi_kod_ort_R/G/B olarak yazilir, PASS'e GIRMEZ.
PNG yoksa ya da 7200x10800 degilse kapi a FAIL (sebep alaniyla); JPEG'e geri donus YOK. jpeg_a: JPEG uzerinden bugunku kapi a (bilgi)."""
import os
import time

import cv2
import numpy as np
from PIL import Image

Image.MAX_IMAGE_PIXELS = None
H, W = 10800, 7200
KOD_KARO = 1.0          # 32x32 karo isaretli ortalamanin mutlak en buyugu (kosu 47332414657: temiz en cok 0.764; kanal +1 1.40)
KOD_ANA_P999 = 10       # ana kutusu ham fark %99.9 (temiz 7; ana %0.4 +-30 -> 32)
KOD_P999 = 10           # tum goruntu ham fark %99.9
SERIT = 1184            # kodlayici farki seritler halinde (bellek); 32'nin kati (karo)
KARO = 32               # karo kenari (bagimsiz inceleme 4 Ara YUKSEK 1: tum goruntu ortalamasi yalniz JPEG'deki < 10 yerel kaymayi gormez)
OGELER = ('isim1', 'isim2', 'sonsuz', 'kucuk1', 'kucuk2', 'tagline')


def png_yolu(is_dir, c):
    return f'{is_dir}/son/{c}/{c}_7200x10800_REF.png'


def olc(P, R, z, kutu, ref_alfa=None):
    """siparis_kapi.py kapi a (bayrak kapali yol, 9 Eki kalibrasyonu) ile AYNI hesap; P, R int16 HxWx3. Doner kapi a dict (PASS dahil)."""
    y0, y1, x0, x1 = kutu('ana'); d = np.abs(P[y0:y1, x0:x1] - R[y0:y1, x0:x1]).max(2)
    serbest = np.zeros(P.shape[:2], bool)            # siparis_kapi: (10800, 7200) sabit; ana kopya her zaman o boyut
    for ad in OGELER:
        a, b_, c_, d_ = kutu(ad, 200); serbest[a:b_, c_:d_] = True
    if ref_alfa:
        zr = np.load(ref_alfa); Kr = {str(a): (int(x), int(y)) for (x, y), a in zip(zr['_konum'], zr['_ad'])}
        for ad in OGELER:
            x, y = Kr[ad]; h, w = zr[ad].shape; serbest[max(0, y - 200):y + h + 200, max(0, x - 200):x + w + 200] = True
    if os.environ.get('DOKU_ESLE') == '1' and 'cember' in z:          # 19 Ara: doku esleme cemberi (halka) onayli postere gore BILEREK degistirir;
        y0c, y1c, x0c, x1c = kutu('cember')                             # yalniz cember alfasi (+4 px) dis olcuden cikar; cemberin dokusu kapi j'de
        serbest[y0c:y1c, x0c:x1c] |= cv2.dilate((np.asarray(z['cember'])[:y1c - y0c, :x1c - x0c] > 3).astype(np.uint8), np.ones((9, 9), np.uint8)) > 0
    am = z['ana'] > 127
    kal = float(np.median(cv2.distanceTransform(am.astype(np.uint8), cv2.DIST_L2, 5)[am])) * 2
    n_, _, st_, _ = cv2.connectedComponentsWithStats((d > 10).astype(np.uint8), 8)
    en_buyuk_kume = int(st_[1:, cv2.CC_STAT_AREA].max()) if n_ > 1 else 0
    dd = np.abs(P - R).max(2)
    dis = dd[~serbest]
    db = np.zeros(P.shape[:2], np.float32)
    for ch in range(3):
        db = np.maximum(db, np.abs(cv2.GaussianBlur((P[..., ch] - R[..., ch]).astype(np.float32), (0, 0), 2)))
    a = dict(ana_ort=round(float(db[y0:y1, x0:x1].mean()), 3), ana_p999=int(np.percentile(d, 99.9)), dis_ort=round(float(db[~serbest].mean()), 3),
             dis_p999=int(np.percentile(dis, 99.9)), kume_px=en_buyuk_kume, kume_esik=int(0.5 * kal * kal), kalinlik=round(kal, 1),
             ham_ana_ort=round(float(d.mean()), 3), ham_dis_ort=round(float(dis.mean()), 3), ortalama='sigma 2 bulanik fark')
    del db, dd, dis
    a['PASS'] = bool(a['ana_ort'] <= 0.5 and a['ana_p999'] <= 10 and a['dis_ort'] <= 0.5 and a['dis_p999'] <= 10 and en_buyuk_kume <= a['kume_esik'])
    return a


def yuzdelik(hist, q):
    """np.percentile (varsayilan dogrusal) ile ayni deger, tamsayi histogramindan (0..255)."""
    n = int(hist.sum()); c = np.cumsum(hist); pos = q / 100 * (n - 1); lo = int(np.floor(pos)); hi = int(np.ceil(pos))
    v = lambda i: int(np.searchsorted(c, i, side='right'))
    return v(lo) + (pos - lo) * (v(hi) - v(lo))


def kodlayici(J, Q, kume_esik, serit=SERIT, ana=None):
    """J = ana kopya JPEG, Q = kodlama oncesi PNG (HxWx3, tamsayi). Tum goruntu, seritler halinde. ana = (y0, y1, x0, x1) ana kutusu (ZORUNLU:
    kod_ana_p999). PASS = kod_karo_max <= 1.0 ve kod_ana_p999 <= 10 ve kod_p999 <= 10 ve kod_kume_px <= kume_esik. bilgi_kod_ort_R/G/B (tum
    goruntu isaretli kanal ortalamasi) PASS'e GIRMEZ."""
    if J.shape != Q.shape:
        return dict(kod_PASS=False, kod_sebep=f'boyut farkli JPEG {list(J.shape)} PNG {list(Q.shape)}')
    if ana is None:
        return dict(kod_PASS=False, kod_sebep='ana kutusu verilmedi (kod_ana_p999 olculemez)')
    assert serit % KARO == 0, f'serit {serit} karo {KARO} kati degil (karo izgarasi kayar)'
    top = np.zeros(3, np.int64); hist = np.zeros(256, np.int64); m = np.zeros(J.shape[:2], np.uint8)
    hist_ana = np.zeros(256, np.int64); karo = 0.0
    for y0 in range(0, J.shape[0], serit):
        f = J[y0:y0 + serit].astype(np.int16) - Q[y0:y0 + serit].astype(np.int16)
        top += f.sum((0, 1), dtype=np.int64)
        h = np.abs(f).max(2)
        hist += np.bincount(h.ravel(), minlength=256)[:256]
        m[y0:y0 + serit] = h > 10
        a0, a1 = max(ana[0], y0) - y0, min(ana[1], y0 + f.shape[0]) - y0
        if a1 > a0:
            hist_ana += np.bincount(h[a0:a1, ana[2]:ana[3]].ravel(), minlength=256)[:256]
        for k0 in range(0, f.shape[0], KARO):                         # karo satiri (son satir kisa olabilir); sutun kalani ayri karo
            g = f[k0:k0 + KARO].astype(np.float32); wk = g.shape[1] // KARO * KARO
            if wk:
                karo = max(karo, float(np.abs(g[:, :wk].reshape(g.shape[0], -1, KARO, 3).mean((0, 2))).max()))
            if g.shape[1] > wk:
                karo = max(karo, float(np.abs(g[:, wk:].mean((0, 1))).max()))
        del f, h
    ort = top / float(J.shape[0] * J.shape[1])
    p999 = int(yuzdelik(hist, 99.9))
    n_, _, st_, _ = cv2.connectedComponentsWithStats(m, 8); del m
    kume = int(st_[1:, cv2.CC_STAT_AREA].max()) if n_ > 1 else 0
    ana_p999 = int(yuzdelik(hist_ana, 99.9)) if hist_ana.sum() else None
    karo = round(karo, 4)                                              # PASS ve KAPI.json ayni (yuvarlanmis) degerle
    r = dict(kod_karo_max=karo, kod_ana_p999=ana_p999, kod_p999=p999, kod_kume_px=kume,
             kod_karo_esik=KOD_KARO, kod_ana_p999_esik=KOD_ANA_P999, kod_p999_esik=KOD_P999, kod_kume_esik=int(kume_esik),
             bilgi_kod_ort_R=round(float(ort[0]), 4), bilgi_kod_ort_G=round(float(ort[1]), 4), bilgi_kod_ort_B=round(float(ort[2]), 4))
    r['kod_PASS'] = bool(karo <= KOD_KARO and ana_p999 is not None and ana_p999 <= KOD_ANA_P999 and p999 <= KOD_P999 and kume <= int(kume_esik))
    return r


def png_oku(yol):
    """Doner (dizi int16 ya da None, sebep ya da None)."""
    if not os.path.exists(yol):
        return None, f'kapi a kaynagi PNG yok: {os.path.basename(yol)}'
    with Image.open(yol) as im:
        if im.size != (W, H):                                          # H / W modul sabiti (testte kucuk goruntu icin degistirilir)
            return None, f'kapi a kaynagi PNG boyutu {im.size[0]}x{im.size[1]} (beklenen {W}x{H})'
        return np.asarray(im.convert('RGB')).astype(np.int16), None


def kapi(P, png, R, z, kutu, ref_alfa=None):
    """HALKA_DUZELT=1 kapi a: P = ana kopya JPEG (int16), png = REF.png yolu. PASS = kapi a (PNG) PASS ve kodlayici PASS."""
    t0 = time.time()
    jpeg_a = olc(P, R, z, kutu, ref_alfa); t1 = time.time()
    PA, sebep = png_oku(png)
    if sebep:
        return dict(PASS=False, sebep=sebep, kaynak='png', jpeg_a=jpeg_a)
    t2 = time.time()
    a = olc(PA, R, z, kutu, ref_alfa); t3 = time.time()
    a['a_png_PASS'] = a['PASS']
    a.update(kodlayici(P, PA, a['kume_esik'], ana=kutu('ana'))); t4 = time.time()
    del PA
    a['PASS'] = bool(a['a_png_PASS'] and a['kod_PASS'])
    a['kaynak'] = 'png'; a['kaynak_dosya'] = os.path.basename(png); a['jpeg_a'] = jpeg_a
    a['sure_sn'] = dict(jpeg_a=round(t1 - t0, 1), png_oku=round(t2 - t1, 1), png_a=round(t3 - t2, 1), kod=round(t4 - t3, 1), toplam=round(t4 - t0, 1))
    return a
