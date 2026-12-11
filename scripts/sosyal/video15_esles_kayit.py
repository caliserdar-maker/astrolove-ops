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
G204_KUTU = (520, 1000, 250, 830)  # video15_e3.G204_KUTU ile ayni (testte denetlenir)
C204 = (542.5, 751.0)              # kaynak 204 sembol merkezi (olcum referansi)
ESIK_PX, ESIK_YUZDE = 2.0, 1.0     # kapi esikleri (degismedi)


def hmaske_yap(s204):
    """Kaynak 204 altin sembolu (R-B > 40; kutu y 520-1000, x 250-830: kart maskesiyle (video15_e3.sembol_katmanlari g204) ayni kutu,
    KIRP'tan solda 10 px genis), GENISLET px elipsle genisletilmis float maske."""
    f = s204.astype(np.float32); g = ((f[..., 2] - f[..., 0]) > 40).astype(np.uint8)
    m = np.zeros_like(g); y0, y1, x0, x1 = G204_KUTU; m[y0:y1, x0:x1] = g[y0:y1, x0:x1]
    return cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (GENISLET, GENISLET))).astype(np.float32)


def sembol_olc(s204, fr, hmaske=None, ilk=None):
    """s204 sembolunu fr'de bulur: dict(cx, cy, olcek, aci, cc) ya da yakinsamazsa None."""
    u8 = lambda x: np.clip(np.asarray(x, np.float32) + 0.5, 0, 255).astype(np.uint8)
    try:
        W, cc = kayit(u8(s204), u8(fr), ilk, hmaske=hmaske)
    except cv2.error:
        return None
    sc, rot, _ = benzerlik(W); c = nokta(W, C204)
    return dict(cx=round(float(c[0]), 2), cy=round(float(c[1]), 2), olcek=round(sc, 4), aci=round(rot, 3), cc=round(float(cc), 4), W=W,
                maskeli=hmaske is not None)


def fark(a, b):
    """(merkez farki px, olcek farki yuzde)"""
    return float(np.hypot(a['cx'] - b['cx'], a['cy'] - b['cy'])), 100 * abs(a['olcek'] / b['olcek'] - 1)


def kapi_gecer(merkez_px, olcek_yuzde):
    return merkez_px <= ESIK_PX and olcek_yuzde <= ESIK_YUZDE


# --- 12 Ara (#137 inceleme YUKSEK): kapi karari ve yeniden denemeli olcum burada; test_video15_e3.py K-testleri dogrudan calistirir ---
CC_TABAN = 0.90   # pencerede ekran cc bunun altindaysa kare 'guvenilmez' diye isaretlenir (bilgi; kapi degil)


def olcer(s204, hmaske):
    """Yeniden denemeli olcum: ECC yakinsamazsa ayni anahtarin onceki sonucu (W) ile bir kez daha dener; yine olmazsa None.
    olc(fr, anahtar, maskeli=True) -> dict ya da None."""
    onceki = {}

    def olc(fr, anahtar='x', maskeli=True):
        k = anahtar + ('m' if maskeli else '')
        hm = hmaske if maskeli else None
        r = sembol_olc(s204, fr, hm)
        if r is None and k in onceki:
            r = sembol_olc(s204, fr, hm, ilk=onceki[k])
        if r is None:
            return None
        onceki[k] = r.pop('W')
        return r
    return olc


def kapi_karar(sat, p0, p1):
    """Eslesen gecis kapisi karari. sat: kare satirlari (cikti_kare, ekran, ekran_maskesiz, [kart, tablo, katman_*]).
    Pencere p0 <= cikti_kare < p1. FAIL: pencerede olculemeyen kare, kapiya giren olcumde maskesiz olcum, gecis karesi yok,
    esik asimi (ek.kapi_gecer). Karar YALNIZ maskeli 'ekran' ile; 'ekran_maskesiz' bilgi."""
    pencere = [r for r in sat if p0 <= r['cikti_kare'] < p1]
    gec = [r for r in sat if 'katman_merkez_fark_px' in r]
    disi = {a: [r['cikti_kare'] for r in sat if not p0 <= r['cikti_kare'] < p1 and a in r and r[a] is None] for a in ('ekran', 'kart', 'tablo')}
    oz = {'pencere': [p0, p1], 'pencere_kare': len(pencere), 'gecis_kare': len(gec), 'olculemeyen_kare_pencere_disi': disi}
    eksik = [r['cikti_kare'] for r in pencere if r.get('ekran') is None or ('kart' in r and r['kart'] is None) or ('tablo' in r and r['tablo'] is None)]
    kullan = [r['ekran'] for r in pencere if r.get('ekran')] + [r[a] for r in gec for a in ('kart', 'tablo') if r.get(a)]
    maskesiz = sum(1 for x in kullan if x.get('maskeli') is not True)
    neden = []
    if not pencere:
        neden.append('pencere bos')
    if eksik:
        neden.append('pencerede olculemeyen kare'); oz['olculemeyen_kare'] = eksik
    if maskesiz:
        neden.append(f'kapiya maskesiz olcum girdi ({maskesiz})')
    if not gec:
        neden.append('gecis karesi yok')
    if neden:
        oz.update(kapi='FAIL', neden=neden)
        return oz
    ek_ = [r['ekran'] for r in pencere]; ref = ek_[0]
    ard = [(a['ekran'], b['ekran']) for a, b in zip(sat, sat[1:]) if a.get('ekran') and b.get('ekran')]
    oz.update({'katman_merkez_fark_max_px': max(r['katman_merkez_fark_px'] for r in gec),
               'katman_olcek_fark_max_yuzde': max(r['katman_olcek_fark_yuzde'] for r in gec),
               'ekran_merkez_kayma_max_px': round(max(float(np.hypot(x['cx'] - ref['cx'], x['cy'] - ref['cy'])) for x in ek_), 2),
               'ekran_olcek_fark_max_yuzde': round(max(100 * abs(x['olcek'] / ref['olcek'] - 1) for x in ek_), 3),
               'ekran_ardisik_kayma_max_px': round(max(float(np.hypot(b['cx'] - a['cx'], b['cy'] - a['cy'])) for a, b in ard), 2) if ard else None,
               'olcum': 'hedefte sembol bolgesi maskeli (12 Ara); maskesiz deger satirlarda ekran_maskesiz',
               'ekran_cc_min_gecis': min(x['cc'] for x in ek_), 'cc_taban': CC_TABAN,
               'ekran_cc_guvenilmez_kare': [r['cikti_kare'] for r in pencere if r['ekran']['cc'] < CC_TABAN]})
    ok = kapi_gecer(oz['katman_merkez_fark_max_px'], oz['katman_olcek_fark_max_yuzde']) and kapi_gecer(oz['ekran_merkez_kayma_max_px'], oz['ekran_olcek_fark_max_yuzde'])
    oz['kapi'] = 'PASS' if ok else 'FAIL'
    if not ok:
        oz['neden'] = ['esik asimi']
    return oz
