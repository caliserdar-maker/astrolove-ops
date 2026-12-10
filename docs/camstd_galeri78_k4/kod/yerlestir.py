"""Tasarimi bos sahneye KODLA yerlestirir (AI tasarim cizmez). Pilot: CANCER_LIBRA, EMILY/JAMES.
Kullanim: python -I yerlestir.py   (girdi buyutme/sahne_3000/, cikti pilot/, olcum pilot/dortgenler.json)
Cam: kose.json'daki plaka dis koseleri (TL,TR,BR,BL) -> Printify baski alani, en-boy korunur.
Standee: koyu panel maskesi sahneden olculur -> O1_v18 panele perspektifle, panel tamamen kapali (gerekirse
tasarimin lacivert kenar payi kirpilir, esnetme yok).
"""
import json, os
import cv2
import numpy as np
from PIL import Image

KOK = '<KOK>/'
D = KOK + 'yeni_urun_plan/galeri_cam_std/'
D1 = KOK + 'cam_odul/onizleme/D1_kazima_SB_1425x2250.png'
O1 = KOK + 'standee/onizleme/O1_v18_poster.png'
CAM = ['cam_g3_raf', 'cam_g4_hediye', 'cam_g5_yakin', 'cam_g8_kutu', 'cam_g9_komodin']
STD = ['std_g3_masa', 'std_g4_hediye', 'std_g5_yakin', 'std_g9_raf']  # std_g8 cikarildi (Merkez 9 Ara: koyu panel kenari)
# Printify editor: plaka dis x380-672,y90-482; baski alani x414-637,y119-470 (_olcum/girdi_uret.py)
U0, U1, V0, V1 = (414 - 380) / 292, (637 - 380) / 292, (119 - 90) / 392, (470 - 90) / 392
SS = 2  # ust ornekleme
# (bas, son, kalinlik) 3000x2250 sahne pikseli
SERIT = {'std_g5_yakin': [((1010, 1884), (2215, 2038), 46)]}


def kenar(a, b):
    return float(np.hypot(a[0] - b[0], a[1] - b[1]))


def donustur(M, pts):
    return cv2.perspectiveTransform(np.float32([pts]), M)[0]


def warp(src, src_quad, dst_quad, boyut):
    w, h = boyut
    M = cv2.getPerspectiveTransform(np.float32(src_quad), np.float32(dst_quad) * SS)
    out = cv2.warpPerspective(src, M, (w * SS, h * SS), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    return cv2.resize(out, (w, h), interpolation=cv2.INTER_AREA)


def icerik_orani(maske):
    ys, xs = np.nonzero(maske > 0.5)
    return (xs.max() - xs.min()) / (ys.max() - ys.min())


def _kaydet(arr, ad, cikti):
    yol = cikti or D + 'pilot/' + ad + '.png'
    im = Image.fromarray(arr)
    im.save(yol, quality=95, subsampling=0) if yol.lower().endswith('.jpg') else im.save(yol)


def sahne(ad):
    if ad not in _SAHNE:
        _SAHNE[ad] = np.array(Image.open(D + 'buyutme/sahne_3000/' + ad + '.png').convert('RGB'))
    return _SAHNE[ad].astype(np.float32)


_SAHNE = {}
_GREN = {}
PAY = 96  # roi kenar payi (en buyuk bulanik yaricapi ~28 px + 13 px genisletme + 3 px kayma)


def _roi(maske_ya_da_P, h, w):
    if isinstance(maske_ya_da_P, np.ndarray) and maske_ya_da_P.ndim == 2 and maske_ya_da_P.shape == (h, w):
        ys, xs = np.nonzero(maske_ya_da_P)
    else:
        xs, ys = np.asarray(maske_ya_da_P)[:, 0], np.asarray(maske_ya_da_P)[:, 1]
    x0, y0 = max(0, int(np.floor(xs.min())) - PAY), max(0, int(np.floor(ys.min())) - PAY)
    x1, y1 = min(w, int(np.ceil(xs.max())) + PAY + 1), min(h, int(np.ceil(ys.max())) + PAY + 1)
    return x0, y0, x1, y1


def gren_tam(h, w):
    if (h, w) not in _GREN:
        _GREN[(h, w)] = cv2.GaussianBlur(np.random.default_rng(7).normal(0, 9, (h, w)).astype(np.float32), (0, 0), 0.7)
    return _GREN[(h, w)]


def cam(ad, plaka, d1=D1, cikti=None, roi=False):
    """d1: kazima dosyasi yolu (siyah = kazinir) ya da 1425x2250 bool/float dizi (1 = kazinir). cikti: dosya yolu (None = pilot/).
    roi=True: yalniz plaka cevresi (PAY) islenir, gerisi bos sahneyle ayni (hiz; sonuc pilotla karsilastirilir)."""
    s = sahne(ad)
    HT, WT = s.shape[:2]
    P = np.float32(plaka)
    x0r, y0r, x1r, y1r = _roi(P, HT, WT) if roi else (0, 0, WT, HT)
    s_tam = s
    s = s[y0r:y1r, x0r:x1r]
    P = P - np.float32([x0r, y0r])
    h, w = s.shape[:2]
    M = cv2.getPerspectiveTransform(np.float32([[0, 0], [1, 0], [1, 1], [0, 1]]), P)
    W = (kenar(P[0], P[1]) + kenar(P[3], P[2])) / 2
    H = (kenar(P[0], P[3]) + kenar(P[1], P[2])) / 2
    du = U1 - U0
    dv = du * W / H * 2250 / 1425
    if dv > V1 - V0:
        dv = V1 - V0
        du = dv * H / W * 1425 / 2250
    uc, vc = (U0 + U1) / 2, (V0 + V1) / 2
    q = donustur(M, [[uc - du / 2, vc - dv / 2], [uc + du / 2, vc - dv / 2], [uc + du / 2, vc + dv / 2], [uc - du / 2, vc + dv / 2]])
    alfa = (1 - np.array(Image.open(d1).convert('L')).astype(np.float32) / 255) if isinstance(d1, str) else np.asarray(d1, np.float32)
    sq = [[0, 0], [1425, 0], [1425, 2250], [0, 2250]]
    # kenar disi 0 olsun diye 8 px bos cerceve
    a8 = cv2.copyMakeBorder(alfa, 8, 8, 8, 8, cv2.BORDER_CONSTANT, value=0)
    m = warp(a8, [[x + 8, y + 8] for x, y in sq], q, (w, h))
    plaka_m = np.zeros((h, w), np.uint8)
    cv2.fillPoly(plaka_m, [np.int32(np.round(P))], 1)
    # buzlu kazima: yumusak golge (isik soldan: saga-asagi) + beyaz mat gren; kazinmayan cam aynen kalir
    kay = np.float32([[1, 0, 3], [0, 1, 3]])
    golge = cv2.GaussianBlur(cv2.warpAffine(m, kay, (w, h)), (0, 0), 2.0)
    golge = golge * (1 - m) * plaka_m
    cevre = cv2.GaussianBlur(m, (0, 0), 7) * (1 - m) * plaka_m
    out = s * (1 - (0.30 * golge + 0.10 * cevre))[..., None]
    gren = gren_tam(HT, WT)[y0r:y1r, x0r:x1r]
    renk = np.dstack([249 + gren, 251 + gren, 249 + gren])
    k = (m * 0.93)[..., None]
    out = out * (1 - k) + renk * k
    tam = s_tam.copy()
    tam[y0r:y1r, x0r:x1r] = out
    _kaydet(np.clip(tam, 0, 255).astype(np.uint8), ad, cikti)
    # olcumler
    disari = int(((m > 0.05) & (plaka_m == 0)).sum())
    ic = cv2.getPerspectiveTransform(np.float32(q), np.float32([[0, 0], [1425, 0], [1425, 2250], [0, 2250]]))
    duz = cv2.warpPerspective(m, ic, (1425, 2250))
    L = cv2.cvtColor(np.clip(out, 0, 255).astype(np.uint8), cv2.COLOR_RGB2GRAY).astype(np.float32)
    L0 = cv2.cvtColor(s.astype(np.uint8), cv2.COLOR_RGB2GRAY).astype(np.float32)
    ys, xs = np.nonzero(m > 0.5)
    off = np.float32([x0r, y0r])
    return {'urun': 'cam', 'plaka_dis_TL_TR_BR_BL': np.round(P + off).astype(int).tolist(),
            'tasarim_dortgeni_TL_TR_BR_BL': np.round(q + off).astype(int).tolist(),
            'plaka_yukseklik_en': round(H / W, 3),
            'tasarim_disari_px': disari,
            'icerik_en_boy': round(float(icerik_orani(m)), 4), 'kaynak_en_boy': round(float(icerik_orani(alfa)), 4),
            'en_boy_sapma_yuzde': round(float((icerik_orani(m) / icerik_orani(alfa) - 1) * 100), 2),
            'duzleme_geri_en_boy_sapma_yuzde': round(float((icerik_orani(duz) / icerik_orani(alfa) - 1) * 100), 2),
            'kazima_ortanca_gri': round(float(np.median(L[ys, xs])), 1), 'ayni_pikselde_bos_sahne_gri': round(float(np.median(L0[ys, xs])), 1)}


def dogru(t, v):
    """v = a*t + b, aykiri deger atarak."""
    t, v = np.float64(t), np.float64(v)
    sec = np.ones(len(t), bool)
    for _ in range(6):
        a, b = np.polyfit(t[sec], v[sec], 1)
        r = np.abs(a * t + b - v)
        sec = r <= max(1.5, np.percentile(r, 70))
    return a, b, float(np.median(r))


def panel_maskesi(g):
    h, w = g.shape
    koyu = (g < 112).astype(np.uint8)
    koyu = cv2.morphologyEx(koyu, cv2.MORPH_OPEN, np.ones((5, 5)))
    n, l, st, _ = cv2.connectedComponentsWithStats(koyu)
    orta = l[h // 6:5 * h // 6, w // 4:3 * w // 4]
    i = np.bincount(orta[orta > 0]).argmax()
    m = (l == i).astype(np.uint8)
    # paneli kesen ince parlak akrilik cizgileri: kapat ve ic bosluklari doldur
    m = cv2.copyMakeBorder(m, 30, 30, 30, 30, cv2.BORDER_REPLICATE)
    m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((21, 21)))[30:-30, 30:-30]
    c = max(cv2.findContours(m, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0], key=cv2.contourArea)
    out = np.zeros((h, w), np.uint8)
    cv2.drawContours(out, [c], -1, 1, -1)
    return out


def kose_bul(m):
    h, w = m.shape
    ys, xs = np.nonzero(m)
    x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
    ust_kesik = y0 <= 2
    sat = np.arange(int(y0 + 0.08 * (y1 - y0)), int(y1 - 0.12 * (y1 - y0)))
    sut = np.arange(int(x0 + 0.10 * (x1 - x0)), int(x1 - 0.10 * (x1 - x0)))
    sol = dogru(sat, [np.argmax(m[y]) for y in sat])
    sag = dogru(sat, [w - 1 - np.argmax(m[y][::-1]) for y in sat])
    alt = dogru(sut, [h - 1 - np.argmax(m[:, x][::-1]) for x in sut])
    ust = None if ust_kesik else dogru(sut, [np.argmax(m[:, x]) for x in sut])

    def kesis(yan, yatay):  # x = a*y+b ; y = c*x+d
        a, b, _ = yan
        c, d, _ = yatay
        y = (c * b + d) / (1 - c * a)
        return [a * y + b, y]
    BL, BR = kesis(sol, alt), kesis(sag, alt)
    if ust_kesik:
        en = kenar(BL, BR)

        def yukari(p, yan):
            a = yan[0]
            n = np.hypot(a, 1)
            return [p[0] - a / n * 1.5 * en, p[1] - 1 / n * 1.5 * en]
        TL, TR = yukari(BL, sol), yukari(BR, sag)
    else:
        TL, TR = kesis(sol, ust), kesis(sag, ust)
    artik = max(x[2] for x in (sol, sag, alt, ust) if x is not None)
    return np.float32([TL, TR, BR, BL]), ust_kesik, artik


_PANEL = {}


def panel(ad):
    if ad not in _PANEL:
        s = sahne(ad)
        g = cv2.cvtColor(s.astype(np.uint8), cv2.COLOR_RGB2GRAY)
        pm = panel_maskesi(g)
        _PANEL[ad] = (pm, kose_bul(pm))
    return _PANEL[ad]


def std(ad, o1=O1, cikti=None, roi=False):
    """o1: 1200x1800 standee tasarimi (yol ya da PIL RGBA). cikti: dosya yolu (None = pilot/).
    roi=True: yalniz panel cevresi (PAY) islenir; panel maskesi ve koseler tam sahneden (ayni)."""
    s_tam = sahne(ad)
    HT, WT = s_tam.shape[:2]
    pm_tam, (Q, kesik, artik) = panel(ad)
    x0r, y0r, x1r, y1r = _roi(pm_tam, HT, WT) if roi else (0, 0, WT, HT)
    s = s_tam[y0r:y1r, x0r:x1r]
    pm = pm_tam[y0r:y1r, x0r:x1r]
    Q = Q - np.float32([x0r, y0r])
    h, w = s.shape[:2]
    g = cv2.cvtColor(s.astype(np.uint8), cv2.COLOR_RGB2GRAY)
    W = (kenar(Q[0], Q[1]) + kenar(Q[3], Q[2])) / 2
    H = (kenar(Q[0], Q[3]) + kenar(Q[1], Q[2])) / 2
    r = H / W
    o = (Image.open(o1) if isinstance(o1, str) else o1).convert('RGBA')
    zemin = Image.new('RGBA', o.size, o.getpixel((40, 900)))
    zemin.alpha_composite(o)
    o = np.array(zemin.convert('RGB')).astype(np.float32)
    oh, ow = o.shape[:2]
    if r >= oh / ow:  # panel daha uzun: yan lacivert paydan kirp
        cw, ch = oh / r, float(oh)
    else:  # panel daha kisa: ust-alt paydan kirp
        cw, ch = float(ow), ow * r
    x0, y0 = (ow - cw) / 2, (oh - ch) / 2
    src = [[x0, y0], [x0 + cw, y0], [x0 + cw, y0 + ch], [x0, y0 + ch]]
    # dortgeni 4 px disa al: maske her yerde tasarimla dolsun
    Mu = cv2.getPerspectiveTransform(np.float32([[0, 0], [1, 0], [1, 1], [0, 1]]), Q)
    ex, ey = 4 / W, 4 / H
    Q2 = donustur(Mu, [[-ex, -ey], [1 + ex, -ey], [1 + ex, 1 + ey], [-ex, 1 + ey]])
    src2 = [[x0 - ex * cw, y0 - ey * ch], [x0 + cw * (1 + ex), y0 - ey * ch],
            [x0 + cw * (1 + ex), y0 + ch * (1 + ey)], [x0 - ex * cw, y0 + ch * (1 + ey)]]
    # buyuk kucultmede tirtik olmasin diye once hedef boya yaklastir
    olc = min(1.0, W * SS / cw)
    ok = cv2.resize(o, None, fx=olc, fy=olc, interpolation=cv2.INTER_AREA)
    t = warp(ok, [[x * olc, y * olc] for x, y in src2], Q2, (w, h))
    kapla = cv2.dilate(pm, np.ones((3, 3)))
    # maske kenarindaki basamaklari yumusat (kose yuvarlakligi korunur)
    alfa = np.clip((cv2.GaussianBlur(kapla.astype(np.float32), (0, 0), 2.0) - 0.5) * 2.5 + 0.5, 0, 1)
    alfa[cv2.erode(pm, np.ones((3, 3))) > 0] = 1
    # sahnenin isigi: panel ortanca rengine gore aydinlik farki (parlama, akrilik cizgisi) tasarima eklenir
    taban = np.median(s[pm > 0], axis=0)
    fark = np.clip(s - taban, -6, 45)
    icm = cv2.erode(pm, np.ones((9, 9))).astype(np.float32)
    fark = cv2.GaussianBlur(fark * icm[..., None], (0, 0), 1.0) / np.maximum(cv2.GaussianBlur(icm, (0, 0), 1.0), 1e-3)[..., None] * icm[..., None]
    # sahneden gelen istenmeyen cizgiler (panelin altindaki soluk serit): o bantta sahne isigi eklenmez
    for bant in SERIT.get(ad, []):
        sm = np.zeros((h, w), np.float32)
        cv2.line(sm, (bant[0][0] - x0r, bant[0][1] - y0r), (bant[1][0] - x0r, bant[1][1] - y0r), 1.0, bant[2])
        fark = fark * (1 - cv2.GaussianBlur(sm, (0, 0), 2.0))[..., None]
    out = s * (1 - alfa[..., None]) + np.clip(t + 0.8 * fark, 0, 255) * alfa[..., None]
    out = np.clip(out, 0, 255).astype(np.uint8)
    tam = s_tam.astype(np.uint8).copy()
    tam[y0r:y1r, x0r:x1r] = out
    _kaydet(tam, ad, cikti)
    degisen = np.abs(out.astype(np.float32) - s).max(axis=2) > 8
    sinir = cv2.dilate(pm, np.ones((9, 9)))
    halka = cv2.dilate(pm, np.ones((13, 13))) - kapla
    # olcek: tasarim birim x ve y ayni mi (kirpma ile)
    sx, sy = W / cw, H / ch
    return {'urun': 'standee', 'panel_dortgeni_TL_TR_BR_BL': np.round(Q + np.float32([x0r, y0r])).astype(int).tolist(),
            'ust_kare_disinda': bool(kesik), 'panel_yukseklik_en': round(float(r), 3) if not kesik else None,
            'tasarim_kirpma_px_1200x1800': [round(float(x0), 1), round(float(y0), 1), round(float(cw), 1), round(float(ch), 1)],
            'en_boy_sapma_yuzde': round(float((sx / sy - 1) * 100), 2),
            'kenar_dogrusu_artik_px': round(artik, 2),
            'tasarim_disari_px': int((degisen & (sinir == 0)).sum()),
            'kapanmayan_koyu_halka_px': int(((halka > 0) & (g < 80)).sum()),
            'panel_alani_px': int(pm.sum())}


if __name__ == '__main__':
    # pilot/ onayli kayittir: dogrudan calistirma oraya YAZMAZ (inceleme #113 2. tur). Cikti yalniz verilen ayri klasore; pilot/ altindaysa DUR.
    import sys
    if len(sys.argv) != 2:
        sys.exit('Kullanim: python -I yerlestir.py <cikti_klasoru>   (pilot/ disinda; onayli pilot/dortgenler.json degismez)')
    hedef, pk = (os.path.normcase(os.path.realpath(p)) for p in (sys.argv[1], D + 'pilot'))
    try:
        alt = os.path.commonpath([hedef, pk]) == pk
    except ValueError:  # farkli surucu
        alt = False
    if alt:
        sys.exit('DUR: cikti pilot/ altinda olamaz (onayli pilot kaydinin uzerine yazilmaz)')
    os.makedirs(hedef, exist_ok=True)
    kose = json.load(open(D + 'pilot/kose_cam.json'))
    sonuc = {ad: cam(ad, kose[ad]) for ad in CAM}
    sonuc.update({ad: std(ad) for ad in STD})
    json.dump(sonuc, open(os.path.join(hedef, 'dortgenler.json'), 'w'), indent=1)
    for k, v in sonuc.items():
        print(k, {a: b for a, b in v.items() if 'TL' not in a})
