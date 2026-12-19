"""SET OF 2 v3: BOLUNMUS ECLIPS (KARARLAR_20261218_67; kalinlik KARARLAR_20261218_68 KALIN = carpan 2,0 = cap x %0,67).
Tek eclips iki baskinin ortasindan bolunur: halka merkezi ek yerinde (sol panelin sag kenari = sag panelin sol kenari), iki yari ek yerinde
ayni kalinlik ve egriyle bulusur. Halka acikligi (ozgun eclips uclari, alt +-44 derece) ek yerinin altinda.
Yerlesim (en kolay duzeltme): buyuk burc isareti ve ozgun cift sembolu (imza) DIKEY yerlerini korur (isaret y 4304, imza y 7300 poster px),
yalniz yatayda ek yerine dogru kayar (halkanin icinde kalsin diye); sag panel sol panelin aynasi. Ornekte isim yok (v2 gibi).
Altin yol: ay_takvim altin_ogeler (renk_uyum) + boya; sonra main doku_esle ile ozgun sembol dokusu; j kapisi (main siparis_kapi :286-307)
her panelde oge basina SON JPEG'den. Eclips ve isaretler tek cift tuvalde (2W x H) boyanir: ek yerinde golge / doku kesintisi yok.
Yildizlar: zeminin altin tonlu kucuk yildizlari olculemez boyutta (main cekirdegi yok) -> Merkez 18 Ara kurali: altin degil KREM.
Isaret kaynagi: --isaret-dizin <BURC>.png (S4 duzeltilmis dosyalari; Merkez klasoru bildirince). --isaret-motor yalniz kuru deneme.
Kullanim: python set2_v3_bolunmus.py --isaret-dizin DIR [--cikti DIR]   |   python set2_v3_bolunmus.py --isaret-motor --cikti DIR
"""
import argparse, json, math, os, sys, time
import numpy as np
import cv2
from PIL import Image

KOD = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, KOD)
import ortak  # noqa: E402
import uret_baski as UB  # noqa: E402
import yol  # noqa: E402
REPO = yol.REPO_SCRIPTS
sys.path.insert(0, REPO + '/yildiz')
sys.path.insert(0, REPO + '/ay_takvim')
import ay_takvim_ornek as AT  # noqa: E402
import eclips as EC  # noqa: E402
sys.path.insert(0, KOD)                      # doku_kapi + doku_esle: uclu_set kopyasi (yerel Y7 kosusunun surumu)
import doku_kapi as DK  # noqa: E402
DE = DK.DE

Image.MAX_IMAGE_PIXELS = None
MD = yol.MD
ONB = yol.ONB
ZEMIN_YAYSIZ = os.path.join(ortak.KOK, 'deneme18', 'ara', 'zemin_yaysiz.png')   # tum altin ogeler silinmis poster zemini (set3_deneme)
CIFT = yol.cift()
BURC = (yol.B1, yol.B2)                 # sol, sag (cift adindaki sira = posterde sol / sag)
CARPAN = 2.0                                 # KALIN
W, H = UB.POSTER_TG['11x14']                 # 3318 x 4218
S = W / 7200.0                               # poster px -> panel px (uret_baski.panel ile ayni)
RH = 7200.0 * H / W
YA = int(round(4800 - RH / 2))               # panel ust kenari (poster y); uret_baski.panel: PANEL_KIRP (300, 9300) ortasi 4800
YB = int(round(4800 + RH / 2))
RC = 4100.0                                  # halka merkez cizgisi yaricapi (poster px): ust kenar ~ (4800 - 4128) = 672 -> panel ustunden ~0,69 in
CY = 4800.0                                  # halka merkezi (poster y) = panel ortasi
ISARET = (5550.0, float(UB.MERKEZ[1]))       # sol panel isaret merkezi (poster px): y korunur, x ek yerine dogru
IMZA = (5550.0, 7300.0)                      # sol panel imza merkezi: y = set2_v2 IMZA_Y2
SIGN_H = UB.SIGN_H                           # 2070 poster px (v2 ile ayni)
IMZA_H = int(round(1.8 * UB.IMZA_H))         # 1530 poster px (v2 IMZA_H2)
KREM = (236, 228, 210)
EK_B = 48                                   # ek yeri yumusak gecis yari genisligi (px)
INCE = {'eclips'}                            # main: cember ince_orani esigi 4,5
K_POSTER = int(math.ceil(1.0 / S - 1e-9))    # isaret k: poster olcegine yakin cizim (3)


# ---------------------------------------------------------------- zemin (onbellek; agir adim, tek sefer)
def zemin_panel(cik):
    yol = os.path.join(cik, '_zemin_11x14_yildiz_krem.png')
    if os.path.exists(yol):
        return np.asarray(Image.open(yol).convert('RGB')), json.load(open(yol + '.json'))
    Z = np.asarray(Image.open(ZEMIN_YAYSIZ).convert('RGB'))[YA:YB]
    out = np.empty_like(Z)
    kre = cv2.cvtColor(np.float32([[KREM]]) / 255.0, cv2.COLOR_RGB2Lab)[0, 0]
    n_y = 0
    for y0 in range(0, Z.shape[0], 512):                                     # serit serit: bellek dusuk
        z = Z[y0:y0 + 512].astype(np.float32)
        w = np.clip((z[..., 0] - z[..., 2] - 10) / 60, 0, 1)                 # set3_deneme yildiz secimi (sari fazlasi)
        L = cv2.cvtColor(z / 255.0, cv2.COLOR_RGB2Lab)
        L[..., 1] += (kre[1] - L[..., 1]) * w
        L[..., 2] += (kre[2] - L[..., 2]) * w
        r = cv2.cvtColor(L, cv2.COLOR_Lab2RGB) * 255.0
        out[y0:y0 + 512] = np.clip(np.rint(np.where(w[..., None] > 0, r, z)), 0, 255).astype(np.uint8)
        n_y += int((w > 0).sum())
    del Z
    P = cv2.resize(out, (W, H), interpolation=cv2.INTER_AREA)
    del out
    bilgi = dict(kaynak=os.path.basename(ZEMIN_YAYSIZ), satir=[YA, YB], yildiz_piksel_poster=n_y, renk='KREM', krem=KREM,
                 neden='yildizlar olculemez boyutta (main cekirdegi < 50 px): altin degil krem (Merkez 18 Ara)')
    Image.fromarray(P).save(yol)
    json.dump(bilgi, open(yol + '.json', 'w'))
    return P, bilgi


# ---------------------------------------------------------------- ogeler
def isaret_alfa(dizin, mt, burc):
    """0-1 alfa. S4 dosyasi: RGBA ise alfa, degilse parlaklik (KUCUK gibi > 8). motor: ay_takvim KUCUK kesimi."""
    if dizin is None:
        sayfa, kk = AT.KUCUK[burc]
        k_ = np.asarray(Image.open(os.path.join(MD, 'girdi', f'{sayfa}.png')).convert('L')).astype(np.float32)[kk[1]:kk[3], kk[0]:kk[2]]
        ys, xs = np.nonzero(k_ > 8)
        k8, _ = mt.temizle(np.pad(np.clip(k_[ys.min():ys.max() + 1, xs.min():xs.max() + 1], 0, 255).astype(np.uint8), 40))
        return k8.astype(np.float32) / 255.0, f'motor KUCUK {sayfa}'
    yol = os.path.join(dizin, f'{burc}.png')
    im = Image.open(yol)
    if im.mode in ('RGBA', 'LA') and np.asarray(im.getchannel('A')).min() < 250:
        a = np.asarray(im.getchannel('A')).astype(np.float32) / 255.0
    else:
        a = np.asarray(im.convert('L')).astype(np.float32) / 255.0
        a[a < 8 / 255.0] = 0
    ys, xs = np.nonzero(a > 0.03)
    a = np.pad(a[ys.min():ys.max() + 1, xs.min():xs.max() + 1], 40)
    return a, os.path.basename(yol)


def alfa_oge(ad, motor_ad, a01, hedef_h, cx, cy, k):
    """alfa > 0,5 kutusu yuksekligi = hedef_h (tuval px), kutu merkezi (cx, cy). k kat cizim (poster olcegine yakin); buyuk kaynak once
    INTER_AREA ile k olcegine kucultulur, sonra alt piksel kaydirma. 1x = INTER_AREA."""
    ys, xs = np.nonzero(a01 > 0.5)
    s = hedef_h / float(ys.max() + 1 - ys.min())
    bx, by = (xs.min() + xs.max() + 1) / 2.0, (ys.min() + ys.max() + 1) / 2.0
    h, w = a01.shape
    W1, H1 = int(math.ceil(w * s)) + 4, int(math.ceil(h * s)) + 4
    x0, y0 = int(round(cx - bx * s)) - 2, int(round(cy - by * s)) - 2
    sk = s * k
    if sk < 1.0:
        src = cv2.resize(a01.astype(np.float32), (max(1, int(round(w * sk))), max(1, int(round(h * sk)))), interpolation=cv2.INTER_AREA)
        fx, fy = src.shape[1] / float(w), src.shape[0] / float(h)
    else:
        src, fx, fy = a01.astype(np.float32), 1.0, 1.0
    gx, gy = sk / fx, sk / fy                                                 # src pikseli -> k tuval pikseli
    M = np.float32([[gx, 0, (cx - bx * s - x0) * k + 0.5 * gx - 0.5], [0, gy, (cy - by * s - y0) * k + 0.5 * gy - 0.5]])
    a_k = np.clip(cv2.warpAffine(src, M, (W1 * k, H1 * k), flags=cv2.INTER_LINEAR, borderValue=0), 0, 1)
    A = cv2.resize(a_k, (W1, H1), interpolation=cv2.INTER_AREA)
    return dict(ad=ad, motor_ad=motor_ad, kaynak=np.clip(np.round(a_k * 255), 0, 255).astype(np.uint8), k=k, A=A, x=x0, y=y0)


def isaret_rgba(dizin, burc, hedef_h, cx, cy, ad):
    """S4 duzeltilmis isaret (RGBA, altin + doku S4 kapisindan gecmis): oldugu gibi yapistirilir (cift sembolu gibi), LANCZOS.
    alfa > 0,5 kutusu yuksekligi = hedef_h, kutu merkezi (cx, cy). Sonra doku_esle + j kapisi (oge olarak)."""
    im = Image.open(os.path.join(dizin, f'{burc}.png')).convert('RGBA')
    a = np.asarray(im.getchannel('A'))
    ys, xs = np.nonzero(a > 127)
    bx0, by0, bx1, by1 = xs.min(), ys.min(), xs.max() + 1, ys.max() + 1
    pad = 24
    im = im.crop((max(0, bx0 - pad), max(0, by0 - pad), min(im.size[0], bx1 + pad), min(im.size[1], by1 + pad)))
    ox, oy = max(0, bx0 - pad), max(0, by0 - pad)
    s = hedef_h / float(by1 - by0)
    r = im.resize((max(1, round(im.size[0] * s)), max(1, round(im.size[1] * s))), Image.LANCZOS)
    mx, my = ((bx0 + bx1) / 2.0 - ox) * s, ((by0 + by1) / 2.0 - oy) * s
    x, y = int(round(cx - mx)), int(round(cy - my))
    return dict(ad=ad, img=r, A=np.asarray(r.getchannel('A')).astype(np.float32) / 255.0, x=x, y=y, olcek=round(s, 4),
                kaynak=os.path.basename(os.path.join(dizin, f'{burc}.png')))


def p2c(x, y, sag=False):
    """sol panel poster koordinati -> cift tuval pikseli (sag panel: ayna)."""
    return ((7200.0 - x) * S + W, (y - YA) * S) if sag else (x * S, (y - YA) * S)


def aciklik(A_ring, A_diger, ox, oy, rx, ry):
    """iki alfa arasindaki en kisa mesafe (px, alfa > 0,05)."""
    h, w = A_ring.shape
    m = np.ones((h, w), np.uint8)
    m[A_ring > 0.05] = 0
    dt = cv2.distanceTransform(m, cv2.DIST_L2, 5)
    hh, ww = A_diger.shape
    x0, y0 = ox - rx, oy - ry
    ys, xs = np.nonzero(A_diger > 0.05)
    xs, ys = xs + x0, ys + y0
    ok = (xs >= 0) & (ys >= 0) & (xs < w) & (ys < h)
    return float(dt[ys[ok], xs[ok]].min()) if ok.any() else float('inf')


def a8(A):
    return np.clip(np.round(A * 255), 0, 255).astype(np.uint8)


# ---------------------------------------------------------------- uretim
def main():
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument('--isaret-dizin')
    g.add_argument('--isaret-motor', action='store_true', help='yalniz kuru deneme (S4 dosyalari gelmeden)')
    ap.add_argument('--cikti', default=os.path.join(ortak.KOK, 'cikti', 'v3_bolunmus'))
    a = ap.parse_args()
    t0 = time.time()
    cik = a.cikti
    os.makedirs(cik, exist_ok=True)
    Zp, z_bilgi = zemin_panel(cik)
    mt = AT.Motor(MD)
    hr = mt.harita_kur(CIFT, ONB)
    har, qa_goz = hr['har'], hr['qa_goz']

    # imza (ozgun cift sembolu): panel olcegi, LANCZOS (v2 ile ayni yol)
    ana_k, ah = UB.bbox_kirp(Image.open(ortak.ANA).convert('RGBA'))
    o_ = IMZA_H * S / ah
    ana_s = ana_k.resize((round(ana_k.size[0] * o_), round(ana_k.size[1] * o_)), Image.LANCZOS)
    s_np = np.asarray(ana_s).astype(np.float32)
    s_rgb, s_a = s_np[..., :3], s_np[..., 3] / 255.0
    Lana = np.median(EC.lab(s_rgb[s_a >= 0.9]), 0)
    D_ana = AT.yari_kal(s_a)
    T = DE.ana_tablo(s_rgb.copy(), {'ana': a8(s_a)}, {'ana': (0, 0)})

    # eclips: merkez ek yerinde (cift tuval x = W)
    C = json.loads(open(os.path.join(MD, 'cember.json')).read())['cember']
    f = RC * S / C['R']
    R_ufuk = (C['R'] - C['kalinlik'] * CARPAN / 2.0) * f
    ecx, ecy = p2c(7200.0, CY)
    e_oge, e_bilgi = EC.eclips_oge(MD, CARPAN, ecx, ecy, R_ufuk)

    ogeler = [e_oge]
    yap = []                                                                   # S4 isaretleri: yapistirilan RGBA ogeler
    kaynak_ad = {}
    for i, (b, sag) in enumerate(((BURC[0], False), (BURC[1], True))):
        cx, cy = p2c(*ISARET, sag=sag)
        ad = 'isaret_' + ('sag' if sag else 'sol')
        if a.isaret_dizin:
            o = isaret_rgba(a.isaret_dizin, b, SIGN_H * S, cx, cy, ad)
            yap.append(o)
            kaynak_ad[b] = 'S4 ' + o['kaynak'] + ' (RGBA yapistirma, olcek %s)' % o['olcek']
        else:
            al, kaynak_ad[b] = isaret_alfa(None, mt, b)
            ogeler.append(alfa_oge(ad, 'kucuk2' if sag else 'kucuk1', al, SIGN_H * S, cx, cy, K_POSTER))
            del al
    imza_xy = []
    for sag in (False, True):
        cx, cy = p2c(*IMZA, sag=sag)
        imza_xy.append((int(round(cx - ana_s.size[0] / 2)), int(round(cy - ana_s.size[1] / 2))))

    # yerlesim kontrolu: oge - halka en kisa mesafe (px); cakisma = DUR
    ac = {o['ad']: round(aciklik(e_oge['A'], o['A'], o['x'], o['y'], e_oge['x'], e_oge['y']), 1) for o in ogeler[1:] + yap}
    ac['imza_sol'] = round(aciklik(e_oge['A'], s_a, imza_xy[0][0], imza_xy[0][1], e_oge['x'], e_oge['y']), 1)
    ac['imza_sag'] = round(aciklik(e_oge['A'], s_a, imza_xy[1][0], imza_xy[1][1], e_oge['x'], e_oge['y']), 1)
    print('halka aciklik px', ac, flush=True)
    if min(ac.values()) < 0.04 * IMZA_H * S:
        raise SystemExit(f'DUR: oge halkaya cok yakin {ac}')

    boya_l = AT.altin_ogeler(mt, ogeler, har, qa_goz, Lana, D_ana)
    for o in ogeler:
        o.pop('kaynak', None)                                                  # k kat alfa artik gerekmez (bellek)
    z = {o['ad']: a8(o['A']) for o in ogeler + yap}
    K = {o['ad']: (o['x'], o['y']) for o in ogeler + yap}
    adlar = [o['ad'] for o in ogeler + yap]

    def bindir(esle):
        tv = AT.boya(np.hstack([Zp, Zp]), boya_l)
        ti = Image.fromarray(tv)
        del tv
        for (x_, y_) in imza_xy:
            ti.paste(ana_s, (x_, y_), ana_s)
        for o in yap:
            ti.paste(o['img'], (o['x'], o['y']), o['img'])
        P = np.asarray(ti.convert('RGB')).astype(np.float32)
        rap = {}
        if esle:
            rap = DK.doku_esle(P, z, K, [a_ for a_ in adlar if a_ != 'eclips'], T)
            rap.update(eclips_yari_esle(P))
        return np.clip(np.rint(P), 0, 255).astype(np.uint8), rap

    def eclips_yari_esle(P):
        """Halka isigi tek yonlu: sol yari acik, sag yari koyu (tam halka eslenince yarilar main kapisini gecmez).
        Her yari kendi baskisinda eslenir (kapi her panelde ayri olctugu icin); ek yerinde EK_B px yumusak gecis,
        seamde iki egri %50: ek yeri surekli. Kapi gevsetilmez."""
        A = e_oge['A']; ex, ey = e_oge['x'], e_oge['y']; h, w = A.shape
        xs = W - ex                                                            # seam sutunu (oge koordinati)
        B = EK_B
        bolge = P[ey:ey + h, ex:ex + w]
        sonuc, r_ = [], {}
        for ad, (c0, c1) in (('eclips_sol', (0, min(w, xs + B))), ('eclips_sag', (max(0, xs - B), w))):
            Ai = np.zeros_like(A); Ai[:, c0:c1] = A[:, c0:c1]
            Pi = bolge.copy()
            r_.update(DK.doku_esle(Pi, {ad: a8(Ai)}, {ad: (0, 0)}, [ad], T))
            sonuc.append(Pi)
        xx = np.arange(w, dtype=np.float32)
        wl = np.clip((xs + B - 0.5 - xx) / (2.0 * B), 0.0, 1.0)[None, :, None]  # sol egri agirligi: seamde 0,5
        bolge[...] = sonuc[0] * wl + sonuc[1] * (1.0 - wl)
        return r_

    def panel_kapi(Pc, i):
        """i = 0 sol, 1 sag. Panel kesiti + ogelerin o paneldeki parcasi; 'ana' = o paneldeki imza."""
        x0 = i * W
        Q = DK.jpeg_geri(np.ascontiguousarray(Pc[:, x0:x0 + W]))
        zz, KK, ad_ = {'ana': a8(s_a)}, {'ana': (imza_xy[i][0] - x0, imza_xy[i][1])}, []
        for o in ogeler + yap:
            if o['ad'].startswith('isaret') and o['ad'] != ('isaret_sag' if i else 'isaret_sol'):
                continue
            A = o['A']; ox = o['x'] - x0
            c0, c1 = max(0, -ox), min(A.shape[1], W - ox)
            if c1 <= c0:
                continue
            zz[o['ad']] = a8(A[:, c0:c1]); KK[o['ad']] = (ox + c0, o['y']); ad_.append(o['ad'])
        return DK.kapi_j(Q, zz, KK, ad_, INCE), Q

    P0, _ = bindir(False)                                                      # bilinen FAIL: doku eslemesiz (yalniz renk_uyum)
    j_once = [panel_kapi(P0, i)[0] for i in (0, 1)]
    del P0
    P, rap = bindir(True)
    KAYIT = dict(karar='KARARLAR_20261218_67 + _68 (KALIN)', boy='11x14', panel_px=[W, H], olcek=round(S, 4), satir=[YA, YB],
                 halka=dict(merkez_cizgi_R_poster=RC, merkez_y_poster=CY, ek_yeri='sol panel sag kenari', **e_bilgi),
                 isaret=dict(h_poster=SIGN_H, merkez_sol_poster=ISARET, kaynak=kaynak_ad, k=K_POSTER),
                 imza=dict(h_poster=IMZA_H, merkez_sol_poster=IMZA), halka_aciklik_px=ac, zemin=z_bilgi,
                 doku_esleme=rap, Lana=[round(float(v), 2) for v in Lana], D_ana=round(float(D_ana), 3), paneller={})
    PASS = True
    for i, b in enumerate(BURC):
        j, Q = panel_kapi(P, i)
        yol = os.path.join(cik, f'SET2_V3_{b}_11x14_{W}x{H}.jpg')
        ortak.kaydet_jpg(np.ascontiguousarray(P[:, i * W:(i + 1) * W]), yol)
        Qd = np.asarray(Image.open(yol).convert('RGB')).astype(np.float32)
        fark = float(np.abs(Qd - Q).max())                                     # kapi olcumu = kaydedilen dosya mi
        KAYIT['paneller'][b] = dict(dosya=os.path.basename(yol), j=j, j_doku_eslemesiz_bilinen_fail=j_once[i], kayit_fark_max=fark)
        PASS = PASS and bool(j['PASS']) and fark <= 0.5
        print(b, 'j PASS' if j['PASS'] else 'j FAIL', {k_: v.get('PASS') for k_, v in j['ogeler'].items()},
              '| eslemesiz:', 'PASS' if j_once[i]['PASS'] else 'FAIL', flush=True)
    # ek yeri surekliligi: iki panelin bitisik sutunlarinda halka alfasi ve rengi
    xs = int(W)
    Ae = np.zeros((P.shape[0], 2), np.float32)
    ey0, ex0 = e_oge['y'], e_oge['x']
    Ae[ey0:ey0 + e_oge['A'].shape[0], :] = e_oge['A'][:, xs - 1 - ex0:xs + 1 - ex0]
    m = (Ae > 0.9).all(1)
    KAYIT['ek_yeri'] = dict(halka_satir=int(m.sum()), renk_fark_ort=round(float(np.abs(P[m, xs - 1].astype(np.float32) - P[m, xs].astype(np.float32)).mean()), 2) if m.any() else None,
                           alfa_fark_max=round(float(np.abs(Ae[:, 0] - Ae[:, 1]).max()), 3))
    KAYIT['PASS'] = PASS
    KAYIT['sure_sn'] = round(time.time() - t0)
    json.dump(KAYIT, open(os.path.join(cik, 'OLCUM_SET2_V3.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False, default=float)
    print('ek yeri', KAYIT['ek_yeri'], 'sure', KAYIT['sure_sn'], 'PASS' if PASS else 'FAIL')
    return 0 if PASS else 1


if __name__ == '__main__':
    sys.exit(main())
