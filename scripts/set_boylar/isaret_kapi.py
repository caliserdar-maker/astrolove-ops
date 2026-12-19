"""Buyuk isaret kapisinin ikinci kismi: kenar halkasi, hale ve govde lekesi (ciktidaki PNG'lerden olculur).

Kullanim: python isaret_kapi.py ISARET_DIR [--burc AD,AD] [--yaz]
  --yaz: sonuclari ISARET_DIR/OLCUM_ISARET_HR.json icine ekler ve 'kapi'yi gunceller. Raporda kaydi ya da
         kapi_ayrinti'si olmayan burc varsa hicbir sey yazilmaz, hata verilir (cikis 2).

Kapi kapali-basarisiz (fail-closed): olculemeyen deger (kontur yok, govde maskesi bos, NaN) GECMEZ.
Esikler sabittir; ortam degiskeniyle degistirilemez.

Olcumler (zemin: set panelinin lacivert zemini, RGB 2,14,57):
- halka_oran: isaretin 0,5 alfa konturunun 1,5-4 px disindaki halkada, zemine gore dE00 > 3 olan piksel orani. Esik <= 0,05.
- hale_alfa: 8-40 px disindaki bolgenin ortalama alfasi. Esik <= 0,01.
- kenar_puruz: alt piksel 0,5 alfa konturunun kendi Savitzky-Golay egrisinden normal sapmasinin 99. yuzdeligi (px),
  gercek koseler haric. Esik <= 0,25 px. Tam piksele oturan kenar yumusatmasinin basamaklari ve eski kenar dalgasi
  bunu buyutur. Bilinen FAIL: OpenCV LINE_AA ile cizilmis surum 12/12 >= 0,35; ince izgara kaplamasi ~0,16.
- leke_binde: govde icinde (kenardan 15 px iceri, orta eksen haric) yarim cozunurlukte, akis cizgisi boyunca 30 px
  Gauss ortalamasindan sapmasi (L*, gren silinmis) 0,5'i asan piksellerin bindesi. Esik <= 40.
  Tasarim geregi gecisler olcum disi: akis yonunde egimi 0,15 L*/px ustu (yuz gecisi) ya da genel egimi 0,6 ustu
  (pah kirisimi) olan yerlerin 6 px cevresi. Pah yuzleri kontura paralel oldugu icin akis boyunca duzgun;
  yuvarlak leke dizisi ve basamak izi sapma uretir. Bilinen FAIL: duzeltme oncesi Akrep binde 74, sonrasi 20.
"""
import argparse, json, os, sys
import numpy as np
import cv2
from PIL import Image
from skimage import color
from skimage.measure import find_contours
from scipy.signal import savgol_filter

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from akis import geo_teget, akis_ortala

ZEMIN = np.array([2, 14, 57], np.float32)
HALKA_ESIK = 0.05
HALE_ESIK = 0.01
PURUZ_ESIK = 0.25  # px
LEKE_ESIK = 40.0  # binde
LEKE_SAPMA = 0.5  # L*
KESKIN_T = 0.15  # L*/px, akis yonunde
KESKIN = 0.6  # L*/px (yarim cozunurluk)


def _gecer(x, esik):
    """Kapali-basarisiz esik karsilastirmasi: None / NaN / sonsuz GECMEZ."""
    return x is not None and bool(np.isfinite(x)) and x <= esik


def kapi2_ayrinti(halka_oran, hale_alfa, leke, pz):
    return dict(halka=_gecer(halka_oran, HALKA_ESIK), hale=_gecer(hale_alfa, HALE_ESIK),
                leke=_gecer(leke, LEKE_ESIK), puruz=_gecer(pz, PURUZ_ESIK))


def kapi_karar(kayit, r):
    """Birinci kapi (kayit['kapi_ayrinti']) ve ikinci kapi (r['kapi2_ayrinti']) birlikte; bos ayrinti GECMEZ."""
    k1 = kayit.get('kapi_ayrinti') or {}
    k2 = r.get('kapi2_ayrinti') or {}
    return bool(k1) and bool(k2) and all(v is True for v in k1.values()) and all(v is True for v in k2.values())


def _yuvarla(x, n):
    return None if x is None or not np.isfinite(x) else round(float(x), n)


def puruz(A):
    """Kenar puruzu (px): 0,5 alfa konturu alt piksel (kenar yumusatmasi dahil, marching squares) izlenir;
    kendi Savitzky-Golay egrisinden (31 nokta, 3. derece; gercek egriyi izler) NORMAL yondeki sapmanin
    99. yuzdeligi. Gercek koseler (15 nokta araliginda donus > 60 derece) ve cevresi haric.
    Kenari tam piksele oturan yumusatmanin basamaklari ve eski kenar dalgasi bunu buyutur."""
    sap = []
    for c in find_contours(A, 0.5):
        if len(c) < 200 or np.linalg.norm(c[0] - c[-1]) > 2:
            continue
        p = c[:-1]
        k = 15
        v1 = p - np.roll(p, k, 0); v2 = np.roll(p, -k, 0) - p
        cosa = (v1 * v2).sum(1) / (np.linalg.norm(v1, axis=1) * np.linalg.norm(v2, axis=1) + 1e-9)
        kose = cosa < np.cos(np.radians(60))
        if kose.any():
            kose = np.convolve(np.concatenate([kose[-40:], kose, kose[:40]]).astype(float), np.ones(81), 'valid') > 0
        q = np.stack([savgol_filter(p[:, 0], 31, 3, mode='wrap'), savgol_filter(p[:, 1], 31, 3, mode='wrap')], 1)
        tq = np.gradient(q, axis=0); tq /= np.linalg.norm(tq, axis=1, keepdims=True) + 1e-9
        nq = np.stack([-tq[:, 1], tq[:, 0]], 1)
        sap.append(np.abs(((p - q) * nq).sum(1))[~kose])
    if not sap:
        return None  # olculemedi: kapi gecmez
    return float(np.percentile(np.concatenate(sap), 99))


def olc(yol):
    im = np.array(Image.open(yol).convert('RGBA'))
    A = im[..., 3].astype(np.float32) / 255
    core = A >= 0.5
    dout = cv2.distanceTransform((~core).astype(np.uint8), cv2.DIST_L2, 5)
    zlab = color.rgb2lab(ZEMIN[None, None] / 255)[0, 0]
    halka = (dout > 1.5) & (dout <= 4)
    rgb = im[..., :3][halka].astype(np.float32)
    a = A[halka][:, None]
    comp = rgb * a + ZEMIN * (1 - a)
    de = color.deltaE_ciede2000(color.rgb2lab(comp[None] / 255)[0], zlab[None])
    halka_oran = float((de > 3).mean()) if de.size else None
    hale = (dout > 8) & (dout <= 40)
    hale_alfa = float(A[hale].mean()) if hale.any() else None
    # leke: yarim cozunurluk
    h2, w2 = core.shape[0] // 2, core.shape[1] // 2
    rgb2 = cv2.resize(im[..., :3], (w2, h2), interpolation=cv2.INTER_AREA)
    c2 = cv2.resize(core.astype(np.uint8), (w2, h2), interpolation=cv2.INTER_NEAREST) > 0
    L = np.zeros((h2, w2), np.float32)
    for y in range(0, h2, 512):
        L[y:y + 512] = color.rgb2lab(rgb2[y:y + 512].astype(np.float32) / 255)[..., 0]
    L = np.where(c2, L, 0).astype(np.float32)
    w = c2.astype(np.float32)
    Ls = cv2.GaussianBlur(L, (0, 0), 1.25) / np.maximum(cv2.GaussianBlur(w, (0, 0), 1.25), 1e-3)
    Ls = np.where(c2, Ls, 0).astype(np.float32)
    tx, ty, n = geo_teget(c2, 2.5)
    Lt = akis_ortala(Ls, c2, tx, ty, 30.0, adim=1.5)
    D = np.abs(Ls - Lt)
    ic = cv2.erode(c2.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (15, 15))) > 0
    # tasarim geregi keskin gecisler (pah kirisimi, birlesim yuzleri) olcum disi: egimi yuksek yerlerin cevresi
    Lg = cv2.GaussianBlur(Ls, (0, 0), 1.5)
    gx = cv2.Sobel(Lg, cv2.CV_32F, 1, 0, ksize=3) / 8.0; gy = cv2.Sobel(Lg, cv2.CV_32F, 0, 1, ksize=3) / 8.0
    # akis yonunde dik egim (yuz gecisi) ya da genel dik egim (pah kirisimi) olan yerlerin cevresi
    gt = np.abs(gx * tx + gy * ty)
    keskin = cv2.dilate(((gt > KESKIN_T) | (np.sqrt(gx * gx + gy * gy) > KESKIN)).astype(np.uint8),
                        cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (13, 13))) > 0
    m = ic & (n > 0.6) & ~keskin
    pz = puruz(A)
    leke_p995 = float(np.percentile(D[m], 99.5)) if m.any() else None
    # leke alani: sapmasi LEKE_SAPMA L* ustu olan govde payi (binde). Tasarim geregi tek tuk yuz gecisleri kucuk pay
    # tutar; leke dizisi ve basamak izi govdeye yayilir.
    # olculemeyen govde (bos maske) None: kapi gecmez
    leke = float((D[m] > LEKE_SAPMA).mean() * 1000) if m.any() else None
    return dict(halka_oran=_yuvarla(halka_oran, 4), hale_alfa=_yuvarla(hale_alfa, 4), leke_binde=_yuvarla(leke, 2),
                leke_p995=_yuvarla(leke_p995, 2), kenar_puruz=_yuvarla(pz, 2),
                kapi2_ayrinti=kapi2_ayrinti(halka_oran, hale_alfa, leke, pz)), D, m


def yaz_kontrol(rapor, adlar):
    """--yaz icin eksik kayit listesi: raporda olmayan ya da kapi_ayrinti'si bos burclar."""
    return [ad for ad in adlar if ad not in rapor or not rapor[ad].get('kapi_ayrinti')]


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('dir')
    ap.add_argument('--burc', default='')
    ap.add_argument('--yaz', action='store_true')
    ap.add_argument('--harita', default='')  # leke haritasi (gorsel) klasoru
    a = ap.parse_args()
    adlar = [b.strip().upper() for b in a.burc.split(',') if b.strip()] or \
        sorted(f[:-4] for f in os.listdir(a.dir) if f.endswith('.png'))
    oj = os.path.join(a.dir, 'OLCUM_ISARET_HR.json')
    rapor = json.load(open(oj)) if os.path.exists(oj) else {}
    if a.yaz:
        eksik = yaz_kontrol(rapor, adlar)
        if eksik:
            print(f'HATA --yaz: {oj} icinde kaydi ya da kapi_ayrinti si olmayan burc: {", ".join(eksik)}; hicbir sey yazilmadi',
                  file=sys.stderr)
            sys.exit(2)
    for ad in adlar:
        r, D, m = olc(os.path.join(a.dir, ad + '.png'))
        print(ad, r, flush=True)
        if a.harita:
            os.makedirs(a.harita, exist_ok=True)
            v = np.clip(D * m / 4.0 * 255, 0, 255).astype(np.uint8)
            Image.fromarray(v).save(os.path.join(a.harita, ad + '_leke.png'))
        if a.yaz:
            rapor[ad].update(r)
            rapor[ad]['kapi'] = kapi_karar(rapor[ad], r)
    if a.yaz:
        json.dump(rapor, open(oj, 'w'), indent=1)
