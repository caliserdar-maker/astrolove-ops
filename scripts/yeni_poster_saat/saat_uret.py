#!/usr/bin/env python3
"""Yeni poster "burc saati" TASARIM DENEMESI (Serdar 29 Kas 2026; Merkez KARARLAR_20261129_128 madde 1). ETSY YOK, toplu uretim YOK.

Tarif (Serdar, birebir): ortada tek burc sembolu, yeni altin dokusu; cevresinde 12 ilgili birlesik sembol, saat gibi;
kisisellestirmede yeni altin dokulu zarif bir yelkovan istenen sembolu gosterir; arka plan mevcut kapak gorsellerindeki zemin.

Kaynaklar (yalniz kesme + olcek, yeniden cizim yok; ANA_1 2.1):
  - 12 birlesik sembol ve tek burc glifi: Drive TEMP/PIN_V6_20261012/_POSTER2000/<CIFT>.jpg (yeni altin katmanlarin kaynagi,
    scripts/galeri_yeni_altin/katman.py ile ayni cagri: PosterR(poster).layer(parca, pad=10, only_label=False)).
    Orta glif = CANCER_CANCER posterinin sol kucuk burc glifi.
  - Zemin: sosyal/ig_v6/ig_uret.py navy_glow (TikTok/video kapagi kapak_v1 ile ayni; gain 0.70, sigma 0.42), profil
    CANCER_CANCER posterinin bg_profile'i; parlama merkezi tuval ortasi (cy 0.5).
  - Yelkovan (yeni oge): sosyal/pin_v6/lib.py metal_from_mask + posterin kendi altin rampasi (PosterR._gold_ramp);
    ayni yontem logo / Etsy header yeni altin isinde kullanildi (dal claude/logo-header-yeni-altin 5b82f03f).
Varsayimlar (Serdar'a sorulacak): cevre sirasi burc takvimi (Aries en ustte, saat yonu); 12 sembol tek ortak olcek
(posterdeki birbirine gore boylari korunur); semboller dik (dondurulmez); yelkovan orta glifin ALTINDA (glif ustte kalir).
Metin / yazi YOK.

Kullanim: saat_uret.py --posterler DIR (POSTER_<CIFT>.jpg) --cikti DIR [--en 3000 --boy 3000]
"""
import argparse, json, math, os, sys, time
import numpy as np
from PIL import Image, ImageDraw

KOK = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(KOK, 'sosyal', 'ig_v6'))
import ig_uret as IGU  # noqa: E402  (navy_glow; pin_v6 PosterR, lib)
PU, lib = IGU.PU, IGU.lib

MERKEZ = 'CANCER'
SIRA = ['ARIES', 'TAURUS', 'GEMINI', 'CANCER', 'LEO', 'VIRGO', 'LIBRA', 'SCORPIO', 'SAGITTARIUS', 'CAPRICORN', 'AQUARIUS', 'PISCES']
HEDEF = 'LIBRA'                 # kisisellestirilmis ornekte yelkovanin gosterdigi cift (CANCER_LIBRA)
K_SEMBOL = 0.40                 # 12 birlesik sembolun ortak olcegi (2000x3000 poster -> 3000 tuval)
R_KARE = 1050                   # sembol merkezlerinin halka yaricapi (3000 genislikte)
GLIF_EN = 560                   # orta glifin altin eni (px)
UC_PAY = 60                     # yelkovan ucu ile hedef sembol arasi bosluk


def cift(a, b):
    return '_'.join(sorted([a, b]))


def katman(P, parca, k):
    L = P.layer(parca, pad=10, only_label=False)
    return L.resize((max(1, round(L.size[0] * k)), max(1, round(L.size[1] * k))), Image.LANCZOS)


def kutu(alpha, esik=128):
    ys, xs = np.nonzero(np.asarray(alpha) >= esik)
    return int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1


# ------------------------------------------------------------------ yelkovan bicimleri (yerel eksen: merkez 0, uc +r)
# 2. deneme (29 Kas): 1. denemede yelkovan merkezden basliyordu; orta glif acik cizgi oldugu icin gobek ve sap glifin
# icinde gorundu (glif bozuluyor). Yelkovan artik orta glifin altin kenarindan GLIF_PAY sonra baslar, gobek yok.
GLIF_PAY = 40


def yelkovan_cokgen(bicim, r0, L):
    """yerel koordinatta (u = yanal, r = merkezden uca) cokgenler ve daireler; olculer px (3000 tuval).
    r0 = yelkovanin basladigi yaricap (yuvarlak kok), L = uc yaricapi."""
    P, D = [], []   # P: [(u, r), ...] dolu cokgen; D: (r_merkez, dis_yaricap, ic_yaricap) halka/disk
    if bicim == 'igne':
        # incelen tek parca igne: kokte 26 px, ucta 4 px; yuvarlak kok
        P.append([(-13, r0), (13, r0), (2, L), (-2, L)])
        D.append((r0, 13, 0))
    elif bicim == 'yaprak':
        # ince sap (12 px) + sivri yaprak (en genis 64 px), yaprak boyun son %55'i
        ry = r0 + 0.45 * (L - r0)
        P.append([(-6, r0), (6, r0), (6, ry + 10), (-6, ry + 10)])
        sag = [(32 * math.sin(math.pi * t) ** 0.9, ry + (L - ry) * t) for t in np.linspace(0, 1, 48)]
        P.append(sag + [(-u, r) for u, r in reversed(sag)])
        D.append((r0, 6, 0))
    elif bicim == 'halka':
        # ince sap (14 px) + acik halka (dis cap 92, cizgi 12) + kisa sivri uc (18 px -> 3 px)
        rc = L - 184
        P.append([(-7, r0), (7, r0), (7, rc - 40), (-7, rc - 40)])
        D.append((rc, 46, 34))
        P.append([(-9, rc + 40), (9, rc + 40), (1.5, L), (-1.5, L)])
        D.append((r0, 7, 0))
    else:
        raise ValueError(bicim)
    return P, D


def yelkovan_katman(bicim, cx, cy, aci, r0, L, W, H, ramp, ss=4):
    """aci: derece, 0 = yukari, saat yonu. Cikti: kirpilmis RGBA, ofset, olculer."""
    P, D = yelkovan_cokgen(bicim, r0, L)
    s, c = math.sin(math.radians(aci)), math.cos(math.radians(aci))
    # yerel (u, r) -> tuval: r yonu (s, -c), u yonu (c, s)
    to = lambda u, r: ((cx + r * s + u * c) * ss, (cy - r * c + u * s) * ss)
    m = Image.new('L', (W * ss, H * ss), 0)
    d = ImageDraw.Draw(m)
    for poly in P:
        d.polygon([to(u, r) for u, r in poly], fill=255)
    for rc, ro, ri in D:
        x, y = to(0, rc)
        d.ellipse([x - ro * ss, y - ro * ss, x + ro * ss, y + ro * ss], fill=255)
        if ri > 0:
            d.ellipse([x - ri * ss, y - ri * ss, x + ri * ss, y + ri * ss], fill=0)
    m = m.resize((W, H), Image.LANCZOS)
    a = np.asarray(m).astype(np.float32) / 255
    x0, y0, x1, y1 = kutu(m, 1)
    x0, y0, x1, y1 = max(0, x0 - 20), max(0, y0 - 20), min(W, x1 + 20), min(H, y1 + 20)
    met = lib.metal_from_mask(a[y0:y1, x0:x1], ramp)
    en = max(max(abs(u) for u, _ in poly) * 2 for poly in P)
    en = max([en] + [ro * 2 for rc, ro, ri in D])
    return met, (x0, y0), dict(bicim=bicim, boy_px=round(L - r0 + D[-1][1]), baslangic_yaricap_px=round(r0),
                               uc_yaricap_px=round(L), en_genis_px=round(en))


# ------------------------------------------------------------------ uretim
def _yerlestir(top, a, r):
    """a (uint8 alfa) katmanini tuval boyunda bool maskeye (>=128) yazar; maske dondurur."""
    m = np.zeros(top.shape, bool)
    h, w = a.shape
    x, y = r[0], r[1]
    X0, Y0 = max(0, x), max(0, y)
    X1, Y1 = min(top.shape[1], x + w), min(top.shape[0], y + h)
    m[Y0:Y1, X0:X1] = a[Y0 - y:Y1 - y, X0 - x:X1 - x] >= 128
    np.maximum(top[Y0:Y1, X0:X1], a[Y0 - y:Y1 - y, X0 - x:X1 - x], out=top[Y0:Y1, X0:X1])
    return m


def uret(posterler, W, H, bicim=None):
    t0 = time.time()
    cx, cy = W / 2, H / 2
    R = R_KARE * W / 3000.0
    P = {b: PU.PosterR(os.path.join(posterler, f'POSTER_{cift(MERKEZ, b)}.jpg')) for b in SIRA}
    Pc = P['CANCER']                                   # CANCER_CANCER: zemin profili, orta glif, altin rampasi
    IGU.W, IGU.H = W, H                                # navy_glow modulun tuval boyunu okur (kapak_v1 ile ayni)
    cv = IGU.navy_glow(Pc.bg_profile(), 0.5)
    zemin = np.asarray(cv).copy()
    olc = dict(tuval=[W, H], semboller={}, yelkovan=None)
    top = np.zeros((H, W), np.uint8)
    maske = {}
    for i, b in enumerate(SIRA):
        L = katman(P[b], P[b].merged, K_SEMBOL * W / 3000.0)
        aci = i * 30.0
        x = cx + R * math.sin(math.radians(aci)); y = cy - R * math.cos(math.radians(aci))
        r = lib.paste(cv, L, x, y, shadow=True)
        a = np.asarray(L)[..., 3]
        maske[b] = _yerlestir(top, a, r)
        bx0, by0, bx1, by1 = kutu(a)
        olc['semboller'][cift(MERKEZ, b)] = dict(sira=i + 1, aci=aci, merkez=[round(x), round(y)], altin_wh=[bx1 - bx0, by1 - by0],
                                                 kaynak_wh=[int(P[b].merged[3]), int(P[b].merged[4])])
    G = katman(Pc, Pc.sign_a, GLIF_EN / float(Pc.sign_a[3]) * W / 3000.0)
    ga = np.asarray(G)[..., 3]
    gx = round(cx - G.size[0] / 2); gy = round(cy - G.size[1] / 2)
    mg = _yerlestir(np.zeros((H, W), np.uint8), ga, (gx, gy))
    if bicim:
        ah = SIRA.index(HEDEF) * 30.0
        s, c = math.sin(math.radians(ah)), math.cos(math.radians(ah))
        # yon boyunca orta glifin en uzak altin pikseli ve hedef sembolun en yakin altin pikseli (ince serit icinde)
        def yon_r(m):
            ys, xs = np.nonzero(m)
            r_ = (xs - cx) * s - (ys - cy) * c
            u_ = (xs - cx) * c + (ys - cy) * s
            return r_[np.abs(u_) <= 40]
        r0 = float(yon_r(mg).max()) + GLIF_PAY
        Lh = float(yon_r(maske[HEDEF]).min()) - UC_PAY
        met, (ox, oy), yk = yelkovan_katman(bicim, cx, cy, ah, r0, Lh, W, H, Pc.ramp)
        sh, pad = lib.soft_shadow(met)
        cv.paste(sh, (ox - pad, oy - pad + 3), sh)
        cv.paste(met, (ox, oy), met)
        maske['YELKOVAN'] = _yerlestir(top, np.asarray(met)[..., 3], (ox, oy))
        yk['hedef'] = cift(MERKEZ, HEDEF); yk['aci'] = ah
        olc['yelkovan'] = yk
    lib.paste(cv, G, cx, cy, shadow=True)
    maske['ORTA'] = _yerlestir(top, ga, (gx, gy))
    gx0, gy0, gx1, gy1 = kutu(ga)
    olc['orta_glif'] = dict(kaynak='CANCER_CANCER sign_a', kaynak_wh=[int(Pc.sign_a[3]), int(Pc.sign_a[4])],
                            altin_wh=[gx1 - gx0, gy1 - gy0], buyutme=round(GLIF_EN / float(Pc.sign_a[3]), 3))
    olc['uretim_s'] = round(time.time() - t0, 1)
    return cv, zemin, top, maske, olc


# ------------------------------------------------------------------ kontrol (olculur, PASS/FAIL)
ESIK = dict(bosluk_px=24, kenar_px=30,          # kapak_v1 QC esikleri (sosyal/kapak_v1/README.md: 30 px pay, >= 24 px bosluk)
            zemin_adim=0.61, titresim_std=0.40,  # bantlanma: onayli kapaktan OLCULDU (sosyal/kapak_v1/onayli/kapak_gemini_leo.jpg,
            halka_say=1000)                      # ayni olcum: en buyuk radyal adim 0.551 -> esik +%10 = 0.61; titresim std 0.444 -> -%10 = 0.40).
                                                 # Radyal profil 4 px halkalar, yalniz >= 1000 zemin pikselli halkalar (29 Kas: 250 pikselli
                                                 # halkada ortalama guvenilmez, 3000 tuvalde tek aykiri 2.6).


def zemin_olc(lum, altin, W, H, cyf):
    """altin (bool/uint8 maske) ve golgesinden 40 px uzak zemin: radyal ortalama profil adimi + titresim std (8 bit seviye)."""
    import cv2
    uzak = cv2.dilate((altin > 0).astype(np.uint8), np.ones((81, 81), np.uint8)) == 0
    yy, xx = np.mgrid[0:H, 0:W]
    rr = np.hypot((xx - W / 2) / (W / 2), (yy - H * cyf) / (H / 2))   # navy_glow ile ayni normalize yaricap
    kb = (rr / (4.0 / (W / 2))).astype(int)
    sel = uzak & (kb < kb.max())
    say = np.bincount(kb[sel], minlength=kb.max() + 1)
    top_l = np.bincount(kb[sel], weights=lum[sel], minlength=kb.max() + 1)
    ix = np.nonzero(say >= ESIK['halka_say'])[0]
    prof = top_l[ix] / say[ix]
    adim = np.abs(np.diff(prof))[np.diff(ix) == 1]        # yalniz ARDISIK iki halka (29 Kas duzeltmesi: araliksiz kiyas)
    art = (lum - cv2.blur(lum, (15, 15)))[sel]
    return float(adim.max()), float(np.percentile(adim, 99)), float(np.std(art))


def en_kisa(ma, mb):
    """iki bool maske arasi en kisa piksel uzakligi (cakisma = 0)."""
    if (ma & mb).any():
        return 0.0
    import cv2
    ys, xs = np.nonzero(ma | mb)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    dt = cv2.distanceTransform((~ma[y0:y1, x0:x1]).astype(np.uint8), cv2.DIST_L2, 5)
    return float(dt[mb[y0:y1, x0:x1]].min())


def kontrol(jpg, zemin, top, maske, olc):
    W, H = olc['tuval']
    sonuc = []
    ad = lambda b: cift(MERKEZ, b)
    # 1) 12 sembol boyut tutarliligi (bilgi; tek ortak olcek)
    en = {b: olc['semboller'][ad(b)]['altin_wh'][0] for b in SIRA}
    boy = {b: olc['semboller'][ad(b)]['altin_wh'][1] for b in SIRA}
    alan = {b: (en[b] * boy[b]) ** 0.5 for b in SIRA}
    bt = dict(en_genis=[ad(max(en, key=en.get)), en[max(en, key=en.get)]], en_dar=[ad(min(en, key=en.get)), en[min(en, key=en.get)]],
              en_oran=round(max(en.values()) / min(en.values()), 3), boy_oran=round(max(boy.values()) / min(boy.values()), 3),
              kok_alan_oran=round(max(alan.values()) / min(alan.values()), 3))
    # 2) bosluklar: komsu semboller, orta glif - semboller, yelkovan - orta glif / hedef / diger semboller
    kom = {f'{ad(SIRA[i])}~{ad(SIRA[(i + 1) % 12])}': round(en_kisa(maske[SIRA[i]], maske[SIRA[(i + 1) % 12]]), 1) for i in range(12)}
    orta = min(en_kisa(maske['ORTA'], maske[b]) for b in SIRA)
    sonuc.append(('komsu sembol bosluk >= 24 px', min(kom.values()) >= ESIK['bosluk_px'], f'en kisa {min(kom.values())} px'))
    sonuc.append(('orta glif - semboller >= 24 px', orta >= ESIK['bosluk_px'], f'{round(orta, 1)} px'))
    yb = None
    if 'YELKOVAN' in maske:
        y = maske['YELKOVAN']
        yb = dict(orta_glif=round(en_kisa(y, maske['ORTA']), 1), hedef=round(en_kisa(y, maske[HEDEF]), 1),
                  diger_en_kisa=round(min(en_kisa(y, maske[b]) for b in SIRA if b != HEDEF), 1))
        sonuc.append(('yelkovan - orta glif >= 24 px', yb['orta_glif'] >= ESIK['bosluk_px'], f"{yb['orta_glif']} px"))
        sonuc.append(('yelkovan - hedef sembol >= 24 px', yb['hedef'] >= ESIK['bosluk_px'], f"{yb['hedef']} px"))
        sonuc.append(('yelkovan - diger semboller >= 24 px', yb['diger_en_kisa'] >= ESIK['bosluk_px'], f"{yb['diger_en_kisa']} px"))
    # 3) kenar bosluklari (tum altin, alfa >= 128)
    ys, xs = np.nonzero(top >= 128)
    kn = dict(sol=int(xs.min()), ust=int(ys.min()), sag=int(W - 1 - xs.max()), alt=int(H - 1 - ys.max()))
    sonuc.append(('kenar payi >= 30 px', min(kn.values()) >= ESIK['kenar_px'], json.dumps(kn)))
    # 4) bantlanma: kaydedilen JPEG, altin ve golgeden 40 px uzak zemin
    im = np.asarray(Image.open(jpg).convert('RGB')).astype(np.float32)
    lum = im @ np.array([0.299, 0.587, 0.114], np.float32)
    amax, a99, std = zemin_olc(lum, top, W, H, 0.5)
    sonuc.append(('zemin radyal adim <= 0.61 seviye', amax <= ESIK['zemin_adim'], f'en buyuk {amax:.3f}, p99 {a99:.3f}'))
    sonuc.append(('zemin titresim std >= 0.40 seviye', std >= ESIK['titresim_std'], f'std {std:.3f}'))
    olc.update(boyut_tutarlilik=bt, komsu_bosluk=kom, orta_glif_bosluk=round(orta, 1), yelkovan_bosluk=yb, kenar=kn,
               bantlanma=dict(adim_max=round(amax, 3), adim_p99=round(a99, 3), titresim_std=round(std, 3)),
               kapilar=[dict(kapi=k, sonuc='PASS' if p else 'FAIL', deger=v) for k, p, v in sonuc])
    return all(p for _, p, _ in sonuc)


def oz_test(posterler, cikti):
    """bilinen PASS (gercek uretim) + bilinen FAIL'ler: (a) zemin bantlanmasi (16 seviyeye nicemleme, titresim yok),
    (b) yelkovan orta glife deger (GLIF_PAY = -200), (c) halka yaricapi kucuk -> komsular cakisir (R 600)."""
    global GLIF_PAY, R_KARE
    import tempfile
    t = tempfile.mkdtemp(dir=cikti)
    sonuc = []
    # bilinen PASS 1: onayli TikTok/video kapagi (ayni navy_glow, cy 0.44) zemin kapilarindan gecer
    ref = np.asarray(Image.open(os.path.join(KOK, 'sosyal/kapak_v1/onayli/kapak_gemini_leo.jpg')).convert('RGB')).astype(np.float32)
    rl = ref @ np.array([0.299, 0.587, 0.114], np.float32)
    amax, _, std = zemin_olc(rl, (ref[..., 0] - ref[..., 2]) > 10, ref.shape[1], ref.shape[0], 0.44)
    sonuc.append((f'bilinen PASS: onayli kapak zemini (adim {amax:.3f}, std {std:.3f})', amax <= ESIK['zemin_adim'] and std >= ESIK['titresim_std']))
    cv, zm, top, mk, olc = uret(posterler, 1500, 1500, 'igne')
    p = os.path.join(t, 'pass.jpg'); cv.save(p, quality=95, subsampling=0)
    sonuc.append(('bilinen PASS: uretim 1500 igne', kontrol(p, zm, top, mk, olc)))
    a = np.asarray(cv).astype(np.float32); z = np.asarray(zm).astype(np.float32)
    b = np.where((top >= 1)[..., None], a, np.round(z / 6) * 6).astype(np.uint8)
    p = os.path.join(t, 'bant.jpg'); Image.fromarray(b).save(p, quality=95, subsampling=0)
    o2 = json.loads(json.dumps(olc))
    sonuc.append(('FAIL: bantli zemin', not kontrol(p, zm, top, mk, o2) and any(k['sonuc'] == 'FAIL' and 'zemin' in k['kapi'] for k in o2['kapilar'])))
    g0 = GLIF_PAY; GLIF_PAY = -200
    try:
        cv, zm, top, mk, o3 = uret(posterler, 1500, 1500, 'igne')
    finally:
        GLIF_PAY = g0
    p = os.path.join(t, 'glif.jpg'); cv.save(p, quality=95, subsampling=0)
    sonuc.append(('FAIL: yelkovan glife deger', not kontrol(p, zm, top, mk, o3) and any(k['sonuc'] == 'FAIL' and 'orta glif' in k['kapi'] and 'yelkovan' in k['kapi'] for k in o3['kapilar'])))
    r0 = R_KARE; R_KARE = 600
    try:
        cv, zm, top, mk, o4 = uret(posterler, 1500, 1500, None)
    finally:
        R_KARE = r0
    p = os.path.join(t, 'cakisma.jpg'); cv.save(p, quality=95, subsampling=0)
    sonuc.append(('FAIL: komsu cakisma', not kontrol(p, zm, top, mk, o4) and any(k['sonuc'] == 'FAIL' and 'komsu' in k['kapi'] for k in o4['kapilar'])))
    for k, v in sonuc:
        print('OZ-TEST', k, 'OK' if v else 'BOZUK', flush=True)
    return all(v for _, v in sonuc)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--posterler', required=True)
    ap.add_argument('--cikti', required=True)
    ap.add_argument('--en', type=int, default=3000)
    ap.add_argument('--boy', type=int, default=3000)
    ap.add_argument('--bicimler', default='yok,igne,yaprak,halka')
    ap.add_argument('--oz-test', action='store_true')
    g = ap.parse_args()
    g.posterler, g.cikti = os.path.abspath(g.posterler), os.path.abspath(g.cikti)
    os.makedirs(g.cikti, exist_ok=True)
    if g.oz_test:
        sys.exit(0 if oz_test(g.posterler, g.cikti) else 1)
    tum, hepsi = {}, True
    bl = g.bicimler.split(',')
    t0 = time.time()
    for n, b in enumerate(bl, 1):
        cv, zm, top, mk, olc = uret(g.posterler, g.en, g.boy, None if b == 'yok' else b)
        ad = f'SAAT_CANCER_{g.en}x{g.boy}_' + ('YELKOVANSIZ' if b == 'yok' else f'YELKOVAN_{b.upper()}_CANCER_LIBRA')
        p = os.path.join(g.cikti, ad + '.jpg')
        cv.save(p, quality=95, subsampling=0)
        cv.resize((g.en // 2, g.boy // 2), Image.LANCZOS).save(os.path.join(g.cikti, ad + '_YARIM.jpg'), quality=90)
        ok = kontrol(p, zm, top, mk, olc)
        hepsi &= ok
        tum[ad] = olc
        gecen = time.time() - t0
        print(f'[{n}/{len(bl)}] {ad} {"PASS" if ok else "FAIL"} gecen {gecen:.0f} s kalan ~{gecen / n * (len(bl) - n):.0f} s', flush=True)
        for k in olc['kapilar']:
            print('   ', k['sonuc'], k['kapi'], k['deger'], flush=True)
    json.dump(tum, open(os.path.join(g.cikti, f'OLCUM_{g.en}x{g.boy}.json'), 'w'), indent=1, ensure_ascii=False)
    sys.exit(0 if hepsi else 1)


if __name__ == '__main__':
    main()
