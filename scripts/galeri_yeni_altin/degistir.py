"""CL galerisinde eski altin ogeleri, 25 Kas "altin" pininin kaynagi olan yeni altin katmanlarla DEGISTIRIR (Merkez 28 Kas, 2. gorev).
ETSY YOK. Girdi: eski/rNN_<id>.jpg (canli CDN kopyasi), pin_kaynak/KATMAN_*.png (pin_katman.py, PosterR.layer).
Poster kutusu icinde, oge oge:
  1. eski altin maskesi (altin_pilot.py ile ayni tohum + parlak tepe; ince halka bandi ve yildizlar haric),
     ogeler: birlesik sembol (alan >= en buyugun %30'u), sembolun altindaki satirlar: 1. satir sol / sag kucuk burc,
     2. satir isimler + sonsuz, kalan satirlar mesaj;
  2. olcek: birlesik sembolun eski / yeni kutu oraninin ortalamasi; kucuk ogeler AYNI olcekle (yeni poster oranlari korunur).
     Konum: eski cekirdek kutusu merkezi + (+-6 px) IoU en yuksek kaydirma; IoU (yeni alfa > 0.5 ile eski cekirdek) yazilir.
     Silme maskesi ayrica oge kutusu icinde zeminden ayrilan her pikseli (fz > 12; soluk / gumus parlak tepeler) kapsar;
  3. eski altin (2 px genisletilmis) poster zemininden silinir: cv2.inpaint TELEA + zeminin olculen ince gurultusu;
  4. yeni katman premultiplied LANCZOS ile kucultulup alfa ile bindirilir. Alfa temizligi: a' = (a - e) / (1 - e), e koyu 0.12 / acik 0.35
     (lib.Poster alfasindaki gurultu ve posterin sicak koyu parlama halesi beyaz zemine tasinmaz). ACIK zeminde (PW) kenar rengi cekirdekten (a > 0.85) yayilir: lacivert / koyu hale ve koyu
     kontur beyaz zemine tasinmaz.
Kutu disi piksel piksel aynidir (assert). Halka (ince daire) degistirilmez (1. pilotla ayni karar; Serdar'a soruldu).
"""
import os, sys, json
import numpy as np, cv2
from PIL import Image

# DEPO UYARLAMASI (Denetim-Standart, 28 Kas 2026, Merkez ek gorev D / KARARLAR_20261128_97): Merkez'in CL pilot betigi
# scripts/altin_pilot/pin_degistir.py (dal altin-pilot-kaynak c964f94a). Islem fonksiyonlari (eski_maske, ogeler, kutu, kucult,
# hazirla, buyut, isle, isim_degrade, baslik_isle, halka_daire) DEGISTIRILMEDI. Degisen yalniz: laptop yollari yerine arguman
# (--katman, --girdi, --cikti, --is), altin_pilot.halka_bul ayni govdeyle bu dosyaya kopyalandi, main'e cikti / girdi kapilari.
import argparse  # noqa: E402

A = argparse.ArgumentParser()
A.add_argument('--katman', required=True, help='katman.py ciktisi: KATMAN_<ad>.png')
A.add_argument('--girdi', required=True, help='eski galeri gorselleri klasoru')
A.add_argument('--cikti', required=True)
A.add_argument('--is', dest='is_json', required=True, help='{"dosya.jpg": [[[x0,y0,x1,y1], "koyu|acik"], ...], ...}')
A.add_argument('--mod', default='tum', choices=('tum', 'pin'))
A.add_argument('--baslik', default='var', choices=('var', 'yok'), help='tum modunda Canva hardal basligi (BASLIK_BOLGE) boyansin mi')
ARG = A.parse_args()
KATMAN = {ad: Image.open(os.path.join(ARG.katman, f'KATMAN_{ad}.png')).convert('RGBA')
          for ad in ('sembol', 'burc_a', 'burc_b', 'isimler', 'mesaj', 'halka')}
TUM = ARG.mod == 'tum'
# KAYNAK SATIR SIRASI (Merkez 29 Kas EK GOREV (2)): katman.py KATMAN_BILGI.json kaynak posterdeki oge kutulari (x, y, w, h). ogeler()
# sembol altinda 3'ten fazla satir bulursa satirlari bu kutulardan tahmin edilen yerlere atar (ARIES_LIBRA / LIBRA_TAURUS: Terazi'nin
# kopuk alt cizgisi 1. satir sayiliyordu, burc isaretleri isim oldu). 3 satirda eski kural aynen (cikti degismez).
_BP = os.path.join(ARG.katman, 'KATMAN_BILGI.json')
BILGI = json.load(open(_BP)) if os.path.isfile(_BP) else None
SATIR_LOG = []


def halka_bul(m, W, H):
    """ince altin halka (daire): merkez (0.47-0.53 W, 0.36-0.44 H) ve yaricap (0.30-0.48 W) taramasi; m maskesindeki piksellerin
    merkeze uzaklik histogrami en yuksek tepe (Hough PW'de yanlis yaricap verdi, 28 Kas olcumu)."""
    ys, xs = np.nonzero(m[::2, ::2]); ys = ys * 2.0; xs = xs * 2.0
    best = (0, None)
    lo, hi = int(0.3 * W), int(0.48 * W)
    for cy in np.arange(0.36 * H, 0.44 * H, 2):
        for cx in np.arange(0.47 * W, 0.53 * W, 2):
            d = np.hypot(xs - cx, ys - cy)
            hst = np.bincount(np.clip(d, 0, 10000).astype(int), minlength=hi + 3)
            s = hst[lo:hi] + hst[lo + 1:hi + 1] + hst[lo - 1:hi - 1]
            k = int(np.argmax(s))
            if s[k] > best[0]:
                best = (s[k], (cx, cy, lo + k))
    return best[1]


def halka_daire():
    """KATMAN_halka daire uydurmasi (cebirsel en kucuk kareler): merkez + yaricap, katman koordinatinda"""
    a = np.asarray(KATMAN['halka'])[..., 3] > 127
    yy, xx = np.nonzero(a)
    c = np.linalg.lstsq(np.c_[xx, yy, np.ones_like(xx)], (xx ** 2 + yy ** 2).astype(np.float64), rcond=None)[0]
    cx, cy = c[0] / 2, c[1] / 2
    return cx, cy, float(np.sqrt(c[2] + cx ** 2 + cy ** 2))


HALKA_YENI = halka_daire()


def katman_kutu(L):
    a = np.asarray(L)[..., 3] > 127
    ys, xs = np.where(a)
    return xs.min(), ys.min(), xs.max() + 1, ys.max() + 1


def eski_maske(P, zemin):
    R, B = P[..., 0], P[..., 2]
    tohum = (((R - B) > 40) & (R > 70)) if zemin == 'koyu' else (((R - B) > 30) & (B < 235))
    h, w = tohum.shape
    KEN = 10
    ic = np.zeros((h, w), bool); ic[KEN:h - KEN, KEN:w - KEN] = True
    tohum &= ic
    s = 0.5 if max(h, w) > 800 else 1.0
    sm = cv2.resize(P, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
    mm = cv2.resize(cv2.dilate(tohum.astype(np.uint8), np.ones((9, 9), np.uint8)), (sm.shape[1], sm.shape[0]), interpolation=cv2.INTER_NEAREST)
    bg = cv2.resize(cv2.inpaint(np.clip(sm, 0, 255).astype(np.uint8), cv2.dilate(mm, np.ones((3, 3), np.uint8)), 6, cv2.INPAINT_TELEA).astype(np.float32),
                    (w, h), interpolation=cv2.INTER_CUBIC)
    fz = (R - bg[..., 0]) if zemin == 'koyu' else (bg[..., 2] - B)
    E = ((fz > 30) & ic).astype(np.uint8)
    n, lab, _, _ = cv2.connectedComponentsWithStats(E, 8)
    tut = np.zeros(n, bool); tut[np.unique(lab[tohum & (E > 0)])] = True; tut[0] = False
    core = tut[lab] | tohum
    hm = (R > 60) if zemin == 'koyu' else (B < 225)
    cx, cy, rr = halka_bul(hm & ic, w, h)
    yy, xx = np.mgrid[0:h, 0:w]
    bant = np.abs(np.hypot(xx - cx, yy - cy) - rr) <= max(4.0, 0.016 * rr)
    core &= ~bant
    return core, bant, (cx, cy, rr), fz


def ogeler(core, h, w, halka=None):
    n, lab, st, cen = cv2.connectedComponentsWithStats(core.astype(np.uint8), 8)
    buyuk = st[1:, 4].max()
    A = [i for i in range(1, n) if st[i, 4] >= 0.3 * buyuk]
    sy1 = max(st[i, 1] + st[i, 3] for i in A)
    sx0 = min(st[i, 0] for i in A); sx1 = max(st[i, 0] + st[i, 2] for i in A)
    alt = [i for i in range(1, n) if i not in A and st[i, 1] > sy1 and st[i, 4] >= 3
           and sx0 - 0.05 * w < cen[i, 0] < sx1 + 0.05 * w]
    alt.sort(key=lambda i: st[i, 1])
    satir = []
    for i in alt:
        if satir and st[i, 1] <= satir[-1]['y1'] + 0.012 * h:
            satir[-1]['i'].append(i); satir[-1]['y1'] = max(satir[-1]['y1'], st[i, 1] + st[i, 3])
        else:
            satir.append({'i': [i], 'y1': st[i, 1] + st[i, 3]})
    alan = lambda s_: sum(st[i, 4] for i in s_['i'])
    satir = [s_ for s_ in satir if alan(s_) >= 0.004 * sum(st[i, 4] for i in A)]   # yildiz satirlari elenir
    if len(satir) < 3:
        raise SystemExit(f'DUR: sembol altinda 3 satir yok ({len(satir)})')
    if len(satir) > 3:
        A, satir = kaynak_satir(A, satir, st, h, halka)
    mx = (sx0 + sx1) / 2
    O = {'sembol': A,
         'burc_a': [i for i in satir[0]['i'] if cen[i, 0] < mx], 'burc_b': [i for i in satir[0]['i'] if cen[i, 0] >= mx],
         'isimler': satir[1]['i'], 'mesaj': [i for s_ in satir[2:] for i in s_['i']]}
    return O, lab, st


def kaynak_satir(A, satir, st, h, halka):
    """Kaynak posterin satir sirasi (KATMAN_BILGI): olcek = galeri halka capi (eski_maske halka_bul) / kaynak halka eni, sifir = galeri
    sembol ustu. Sembol eni olcek olamaz: kopuk alt cizgi sembolun en genis parcasi olabiliyor (LIBRA_TAURUS W09 PW: 484 / 505 px, 2. deneme).
    Tahmini sembol altina (+ 0.02 h) kadar biten satirlar sembole eklenir; digerleri en yakin tahmini merkeze (burc / isimler / mesaj)
    atanir. Tahminden 0.04 h'den uzak satir, bos oge ya da BILGI yoksa DUR (sessiz yanlis atama yok)."""
    if not BILGI:
        raise SystemExit(f'DUR: sembol altinda {len(satir)} satir ve KATMAN_BILGI yok (kaynak satir sirasi kurulamaz)')
    kb = BILGI['sembol']['kutu_poster']
    if not halka or not BILGI.get('halka'):
        raise SystemExit('DUR: kaynak satir sirasi icin halka olcusu yok')
    s = 2 * halka[2] / BILGI['halka']['kutu_poster'][2]
    sy0 = min(st[i, 1] for i in A)
    yt = lambda ad: sy0 + (BILGI[ad]['kutu_poster'][1] + BILGI[ad]['kutu_poster'][3] / 2 - kb[1]) * s
    tah = {'burc': (yt('burc_a') + yt('burc_b')) / 2, 'isimler': yt('isimler'), 'mesaj': yt('mesaj')}
    alt_s = sy0 + kb[3] * s
    sem, grup, iz = [], {'burc': [], 'isimler': [], 'mesaj': []}, []
    for r_ in satir:
        ry0, ry1 = min(st[i, 1] for i in r_['i']), r_['y1']
        if ry1 <= alt_s + 0.02 * h:
            sem.append(r_); iz.append(('sembol', int(ry0), int(ry1))); continue
        d = {k: abs((ry0 + ry1) / 2 - v) for k, v in tah.items()}
        k = min(d, key=d.get)
        if d[k] > 0.04 * h:
            raise SystemExit(f'DUR: satir {ry0}-{ry1} kaynak tahminine uzak ({k} {tah[k]:.0f}, {d[k]:.0f} px > {0.04 * h:.0f})')
        grup[k].append(r_); iz.append((k, int(ry0), int(ry1)))
    if any(not v for v in grup.values()):
        raise SystemExit(f'DUR: kaynak satir sirasinda bos oge {iz}')
    birles = lambda rs: {'i': [i for r_ in rs for i in r_['i']], 'y1': max(r_['y1'] for r_ in rs)}
    SATIR_LOG.append(dict(kural='kaynak', olcek=round(s, 4), tahmin={k: round(v, 1) for k, v in tah.items()}, sembol_alt=round(alt_s, 1), satirlar=iz))
    return A + [i for r_ in sem for i in r_['i']], [birles(grup['burc']), birles(grup['isimler'])] + grup['mesaj']


def kutu(st, ids):
    return (min(st[i, 0] for i in ids), min(st[i, 1] for i in ids),
            max(st[i, 0] + st[i, 2] for i in ids), max(st[i, 1] + st[i, 3] for i in ids))


def kucult(L, sx, sy):
    """premultiplied LANCZOS (saydam piksellerin gurultulu rengi kenara karismaz)"""
    nw, nh = max(1, round(L.width * sx)), max(1, round(L.height * sy))
    return L.convert('RGBa').resize((nw, nh), Image.LANCZOS).convert('RGBA')


def hazirla(L, zemin, ince=False):
    """katmani KAYNAK cozunurlukte temizler (kucultmeden once):
    alfa a' = (a - e) / (1 - e), e koyu 0.12 / acik 0.35 (lib.Poster alfa gurultusu; acikta posterin sicak koyu parlama halesi);
    ACIK zeminde ayrica kenar halkasi (a > 0.9 bolgesinin 2 px asindirilmis icinin disi) icten yayilan renkle boyanir: posterin
    lacivert zemine gore koyu kenar konturu beyaz zeminde koyu nokta dizisi veriyordu (28 Kas 5x kontrol)."""
    A = np.asarray(L).astype(np.float32)
    a = A[..., 3] / 255
    e = 0.12 if zemin == 'koyu' else 0.35
    a2 = np.clip((a - e) / (1 - e), 0, 1)
    rgb = A[..., :3]
    if zemin == 'acik':
        # ince halka (kaynakta 4-5 px): asindirma tum ici siler, solan kuyruk koyu kalir (PW'de koyu cizik, 28 Kas 5x kontrol)
        if ince:
            # halkanin solan kuyrugu kaynakta alfa ile degil KARARARAK lacivertte kayboluyor; beyazda koyu cizik olmasin diye
            # kararma alfaya cevrilir (a *= L / 0.8 Lref) ve renk parlak halka pikselinden yayilir
            Lh = rgb @ np.array([0.299, 0.587, 0.114], np.float32)
            Lref = float(np.percentile(Lh[a > 0.9], 70))
            a2 = a2 * np.clip(Lh / (0.8 * Lref), 0, 1)
            ic = ((a > 0.9) & (Lh > 0.6 * Lref)).astype(np.float32)
        else:
            ic = cv2.erode((a > 0.9).astype(np.uint8), np.ones((5, 5), np.uint8)).astype(np.float32)
        sg = 6.0 if ince else 2.0
        nrm = cv2.GaussianBlur(ic, (0, 0), sg)
        yay = np.stack([cv2.GaussianBlur(rgb[..., c] * ic, (0, 0), sg) / np.maximum(nrm, 1e-4) for c in range(3)], -1)
        if ince:                                         # yayilimin ulasmadigi kuyruk: halkanin medyan rengi
            yay = np.where((nrm > 1e-3)[..., None], yay, np.median(rgb[ic > 0], 0))
            nrm = np.maximum(nrm, 1.0)
        rgb = np.where((ic > 0)[..., None], rgb, np.where((nrm > 1e-3)[..., None], yay, rgb))
    return Image.fromarray(np.dstack([np.clip(rgb, 0, 255), a2 * 255]).astype(np.uint8), 'RGBA')


def buyut(ids, lab, st, fz, bant, h, w, pay, ad):
    """oge maskesi: cekirdek bilesenleri + ayni satir bandinda zeminden ayrilan (fz > 12) ve ogeye zincirle yakin (yatay <= 0.04 w)
    bilesenler. Soluk / kucuk harfler ("It Began" gibi) cekirdege girmiyordu; kutu eksik kaldi, eski yazi silinmedi ve yeni yazi
    kaydi (r06 ve r03, 28 Kas kontrol). Uzak yildizlar zincire girmez."""
    x0, y0, x1, y1 = kutu(st, ids)
    yb0, yb1 = max(0, y0 - pay), min(h, y1 + pay)
    if ad == 'sembol':
        xb0, xb1 = max(0, x0 - pay), min(w, x1 + pay)
    else:
        xb0, xb1 = int(0.06 * w), int(0.94 * w)
    bant_m = np.zeros((h, w), bool); bant_m[yb0:yb1, xb0:xb1] = True
    F = ((fz > 12) & bant_m & ~bant).astype(np.uint8)
    n, lb, s2, _ = cv2.connectedComponentsWithStats(F, 8)
    cek = np.isin(lab, ids)
    secili = set(np.unique(lb[cek & (F > 0)])) - {0}
    g = 0.04 * w
    degisti = True
    while degisti:
        degisti = False
        if not secili:
            break
        sx0 = min(s2[i, 0] for i in secili); sx1 = max(s2[i, 0] + s2[i, 2] for i in secili)
        for i in range(1, n):
            if i in secili or s2[i, 4] < 2:
                continue
            if ad in ('burc_a', 'burc_b') and not (sx0 - g <= s2[i, 0] + s2[i, 2] / 2 <= sx1 + g):
                continue
            if s2[i, 0] <= sx1 + g and s2[i, 0] + s2[i, 2] >= sx0 - g:
                secili.add(i); degisti = True
    return (np.isin(lb, list(secili)) | cek) & ~bant


# YAZI EKSENI (Merkez 29 Kas: W03 mesaj kaymasi hata; mesaj onayli CL W03 kuralindaki merkez cizgisinde). Yazi ogelerinde eski kutu M[ad]
# maskesinden alinir; mesaj satirindaki yildizlar zincirle maskeye girince kutu saga uzuyordu (AQUARIUS_AQUARIUS W03 merkez 634.5,
# SAGITTARIUS_SAGITTARIUS 652; poster ekseni 570; kosu 46240358693). Kutu merkezi eksenden EKSEN_PAY'dan fazla saparsa
# merkez eksene alinir. EKSEN_PAY olcumu (ayni kosu, W03): dogru ciftlerde sapma <= 4.5 px (CL 4.5, digerleri <= 0.5), hatali 64 / 81.
# Eksen = eski halka merkezi (29 Kas 2. duzeltme: sembol merkezi asimetrik sembolde yanlis eksen verdi).
YAZI = ('isimler', 'mesaj')
EKSEN_PAY = 8


def isle(P, zemin):
    h, w = P.shape[:2]
    core, bant, halka, fz = eski_maske(P, zemin)
    O, lab, st = ogeler(core, h, w, halka)
    # oge maskesi: cekirdek bilesenleri + oge kutusu (6 px pay) icinde zeminden ayrilan HER piksel (fz > 12). Soluk / gumus
    # parlak tepeler (sonsuz, S harfi ustu) cekirdege girmiyordu ve ilk denemede eski parca olarak kaldi (28 Kas gozle kontrol).
    pay = max(3, int(0.006 * w))
    # oge maskesi icin zemin: morfolojik acma (koyu) / kapama (acik), cekirdek 0.03 w > en kalin cizgi. eski_maske zemini yalniz
    # altin tohumunun cevresini inpaint ediyordu; tohuma girmeyen soluk harfler zeminde kaliyor, fz ~ 0 cikiyordu (r06 hata ayiklama).
    k = int(0.03 * w) | 1
    ker = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))
    bgm = cv2.morphologyEx(P, cv2.MORPH_OPEN if zemin == 'koyu' else cv2.MORPH_CLOSE, ker)
    bgm = cv2.GaussianBlur(bgm, (0, 0), k / 3)
    fz = (P[..., 0] - bgm[..., 0]) if zemin == 'koyu' else (bgm[..., 2] - P[..., 2])
    M = {}
    for ad, ids in O.items():
        if not ids:
            continue
        M[ad] = buyut(ids, lab, st, fz, bant, h, w, pay, ad)
    # 3. eski altini sil
    sil = np.zeros((h, w), bool)
    for m in M.values():
        sil |= m
    # silme: maske 2 px genisletilir; delik, deligin 9 px DISINDAN (eski altinin koyu kenari / parlamasi karismasin) yarim olcekte
    # inpaint edilen yumusak zeminle doldurulur (ilk denemede TELEA delik kenarindan kahverengi leke tasidi, 28 Kas 8x kontrol).
    sil = cv2.dilate(sil.astype(np.uint8), np.ones((5, 5), np.uint8))
    sil[bant] = 0
    if TUM:
        halka_eski = bant & (fz > 8)                                # eski halka: bant icinde zeminden ayrilan pikseller
        sil |= (cv2.dilate(halka_eski.astype(np.uint8), np.ones((5, 5), np.uint8))
                & cv2.dilate(bant.astype(np.uint8), np.ones((5, 5), np.uint8)))
    gen = cv2.dilate(sil, np.ones((9, 9), np.uint8))
    sc = 0.5 if max(h, w) > 800 else 1.0
    smP = cv2.resize(P, None, fx=sc, fy=sc, interpolation=cv2.INTER_AREA)
    smM = cv2.dilate(cv2.resize(gen, (smP.shape[1], smP.shape[0]), interpolation=cv2.INTER_NEAREST), np.ones((3, 3), np.uint8))
    bg2 = cv2.resize(cv2.inpaint(np.clip(smP, 0, 255).astype(np.uint8), smM, 8, cv2.INPAINT_TELEA).astype(np.float32), (w, h),
                     interpolation=cv2.INTER_CUBIC)
    temiz = P.copy()
    yum = cv2.GaussianBlur(sil.astype(np.float32), (0, 0), 1.0)[..., None]       # delik kenari yumusak gecis
    yum = np.maximum(yum, (sil > 0)[..., None].astype(np.float32))
    temiz = temiz * (1 - yum) + bg2 * yum
    zem = ~cv2.dilate(core.astype(np.uint8), np.ones((15, 15), np.uint8)).astype(bool)
    gur = float(np.std((P - cv2.GaussianBlur(P, (0, 0), 1.5))[zem]))
    rng = np.random.default_rng(7)
    temiz[sil > 0] += rng.normal(0, gur, (int((sil > 0).sum()), 3))
    out = temiz
    rap = {'halka': [round(halka[0]), round(halka[1]), int(halka[2])], 'zemin_gurultu_std': round(gur, 2), 'silinen_px': int((sil > 0).sum()), 'ogeler': {}}
    # eksen = eski halka merkezi (poster ekseni). Sembol cekirdek merkezi DEGIL: birlesik sembol asimetrik ciftlerde 549.5-558 (78 olcumu,
    # kosu 46242262860: AQUARIUS_VIRGO, GEMINI_VIRGO, ARIES_SAGITTARIUS, AQUARIUS_SAGITTARIUS, ARIES_LEO; AQUARIUS_TAURUS 577.5), halka cx 78/78 570.
    eksen = float(halka[0]) if halka is not None else None
    rap['eksen_x'] = eksen
    if O.get('sembol'):
        _sx0, _sy0, _sx1, _sy1 = kutu(st, O['sembol']); rap['sembol_merkez_x'] = (_sx0 + _sx1) / 2
    for ad, ids in O.items():
        if not ids:
            rap['ogeler'][ad] = 'YOK'; continue
        L = KATMAN[ad]
        kx0, ky0, kx1, ky1 = katman_kutu(L)
        # olcek: birlesik sembolde eski / yeni kutu (genislik ve yukseklik oraninin ortalamasi); kucuk ogelerde AYNI sembol olcegi
        # (yeni posterin oge oranlari korunur; ince yazida kutu orani hale / gurultuyle +-%10 oynuyor, 28 Kas olcumu).
        # konum: cekirdek kutusu merkezi, sonra +-6 px IoU (yeni alfa > 0.5 ile eski cekirdek) en yuksek kaydirma.
        eski = np.isin(lab, ids)                                   # IoU: eski CEKIRDEK (soluk kenar / hale haric)
        if ad == 'sembol':
            ex0, ey0, ex1, ey1 = kutu(st, ids)                      # olcek + merkez: cekirdek kutusu
        else:
            ys_, xs_ = np.where(M[ad])                              # yazi / kucuk isaret: soluk harfler dahil kutu
            ex0, ey0, ex1, ey1 = xs_.min(), ys_.min(), xs_.max() + 1, ys_.max() + 1
        duz = 0.0
        if ad in YAZI and eksen is not None and abs((ex0 + ex1) / 2 - eksen) > EKSEN_PAY:
            duz = eksen - (ex0 + ex1) / 2                          # yildiz / parilti kutuyu kaydirmis: merkez eksene
        oran = ((ex1 - ex0) / (kx1 - kx0), (ey1 - ey0) / (ky1 - ky0))
        if ad == 'sembol':
            s0 = float(np.mean(oran))
        s = s0
        Ls = kucult(hazirla(L, zemin), s, s)
        La = np.asarray(Ls).astype(np.float32)
        bx = (ex0 + ex1) / 2 + duz - (kx0 + kx1) / 2 * s
        by = (ey0 + ey1) / 2 - (ky0 + ky1) / 2 * s
        best = (-1, 0, 0)
        for dy in range(-6, 7):
            for dx in range(-6, 7):
                x0, y0 = int(round(bx)) + dx, int(round(by)) + dy
                m = np.zeros((h, w), bool)
                ya, xa = max(0, y0), max(0, x0); yb, xb = min(h, y0 + Ls.height), min(w, x0 + Ls.width)
                m[ya:yb, xa:xb] = La[ya - y0:yb - y0, xa - x0:xb - x0, 3] > 127
                iou = (m & eski).sum() / max(1, (m | eski).sum())
                if iou > best[0]:
                    best = (iou, x0, y0)
        iou, x0, y0 = best
        a = La[..., 3] / 255
        rgb = La[..., :3]
        ya, xa = max(0, y0), max(0, x0); yb, xb = min(h, y0 + Ls.height), min(w, x0 + Ls.width)
        aa = a[ya - y0:yb - y0, xa - x0:xb - x0, None]
        out[ya:yb, xa:xb] = out[ya:yb, xa:xb] * (1 - aa) + rgb[ya - y0:yb - y0, xa - x0:xb - x0] * aa
        ac = np.where((La[..., 3] > 127).any(0))[0]
        mx_ = x0 + (ac.min() + ac.max() + 1) / 2 if len(ac) else None     # yerlestirilen yeni ogenin yatay merkezi (alfa > 127)
        rap['ogeler'][ad] = dict(eski_kutu=[int(ex0), int(ey0), int(ex1), int(ey1)], olcek=round(s, 4), eksen_duzeltme=round(duz, 1),
                                 merkez_x=None if mx_ is None else round(float(mx_), 1),
                                 merkez_sapma=None if (mx_ is None or eksen is None) else round(float(mx_ - eksen), 1),
                                 en_boy_orani=[round(oran[0], 4), round(oran[1], 4)], konum=[x0, y0], IoU=round(float(iou), 3),
                                 kaynak_px=[int(kx1 - kx0), int(ky1 - ky0)], cikti_px=[int(ex1 - ex0), int(ey1 - ey0)])
    if TUM:
        # HALKA: olcek = eski halka yaricapi (halka_bul) / yeni katman daire yaricapi; merkez hizasi; +-3 px IoU (eski halka maskesi)
        hcx, hcy, hr = HALKA_YENI
        sh = halka[2] / hr
        Ls = kucult(hazirla(KATMAN['halka'], zemin, ince=True), sh, sh)
        La = np.asarray(Ls).astype(np.float32)
        bx, by = halka[0] - hcx * sh, halka[1] - hcy * sh
        best = (-1, 0, 0)
        for dy in range(-3, 4):
            for dx in range(-3, 4):
                x0, y0 = int(round(bx)) + dx, int(round(by)) + dy
                m = np.zeros((h, w), bool)
                ya, xa = max(0, y0), max(0, x0); yb, xb = min(h, y0 + Ls.height), min(w, x0 + Ls.width)
                m[ya:yb, xa:xb] = La[ya - y0:yb - y0, xa - x0:xb - x0, 3] > 127
                iou = (m & halka_eski).sum() / max(1, (m | halka_eski).sum())
                if iou > best[0]:
                    best = (iou, x0, y0)
        iou, x0, y0 = best
        a = La[..., 3] / 255; rgb = La[..., :3]
        ya, xa = max(0, y0), max(0, x0); yb, xb = min(h, y0 + Ls.height), min(w, x0 + Ls.width)
        aa = a[ya - y0:yb - y0, xa - x0:xb - x0, None]
        out[ya:yb, xa:xb] = out[ya:yb, xa:xb] * (1 - aa) + rgb[ya - y0:yb - y0, xa - x0:xb - x0] * aa
        # IoU ince cizgide 1 px kaymaya cok duyarli; yeni halkanin 3 px genisletilmis eski halkaya dusen orani da yazilir
        m = np.zeros((h, w), bool)
        m[ya:yb, xa:xb] = La[ya - y0:yb - y0, xa - x0:xb - x0, 3] > 127
        kap = (m & cv2.dilate(halka_eski.astype(np.uint8), np.ones((7, 7), np.uint8)).astype(bool)).sum() / max(1, m.sum())
        rap['ogeler']['halka'] = dict(eski_r=int(halka[2]), yeni_r_kaynak=round(hr, 1), olcek=round(sh, 4), konum=[x0, y0],
                                      IoU=round(float(iou), 3), eski_banda_dusen_oran=round(float(kap), 3))
    return np.clip(out, 0, 255), rap


# ------------------------------------------------------------------ poster disi: Canva hardal basligi
BASLIK_BOLGE = (900, 300, 2100, 470)          # x0, y0, x1, y1 (r01, r07-r11 olculdu: yazi 1091-1910 x 352-421)


def isim_degrade():
    """KATMAN_isimler (yeni poster isim satiri) harflerinin satir ortalama rengi, ustten alta (sonsuz icin orta %30 atilir;
    harf pikseli en cok satirin %40'indan az olan kenar satirlari atilir). Yeni posterdeki isimlerle ayni yonlu isik."""
    A = np.asarray(KATMAN['isimler']).astype(np.float32)
    a = A[..., 3] / 255; w_ = A.shape[1]
    m = a > 0.9; m[:, int(0.35 * w_):int(0.65 * w_)] = False
    say = m.sum(1)
    ys = [y for y in range(A.shape[0]) if say[y] >= 0.4 * say.max()]
    d = np.array([A[y][m[y]][:, :3].mean(0) for y in ys])
    # satir ortalamasi harf dokusundan oturu satirdan satira oynuyor; 1. denemede baslikta yatay serit verdi (28 Kas 4x kontrol)
    from scipy.ndimage import gaussian_filter1d
    return np.stack([gaussian_filter1d(d[:, c], max(1.0, len(d) / 15), mode='nearest') for c in range(3)], -1)


DEG = isim_degrade()


BASLIK_PAY_D = 10                              # cikti_kapi BASLIK_PAY ile ayni: bu payin altinda yazi bolgeyi asiyor demektir
BASLIK_GENIS = (300, 300, 2700, 470)          # sigdirma: eski yazinin TAMAMI bu bantta aranir (uzun cift adi 893-2108, SAGITTARIUS_SCORPIO W07)
BASLIK_SIGDIR_PAY = 40                        # sigdirilan yazinin BASLIK_BOLGE kenarlarina hedef payi (kapi payi 10 + 30)


def baslik_isle(im):
    """Varsayilan: BASLIK_BOLGE icinde renk degisimi (_baslik_bolge, onayli yol, aynen). Yazi bolge kenarina BASLIK_PAY_D'den yakinsa
    (uzun cift adi bolgeyi asiyor; Merkez 29 Kas EK GOREV (1)) baslik_sigdir: ayni yazi pikselleri orantili kucultulur."""
    out, rap = _baslik_bolge(im)
    if rap is None:
        return out, rap
    x0, _, x1, _ = BASLIK_BOLGE
    tx0, _, tx1, _ = rap['yazi_kutu']
    if tx0 - x0 >= BASLIK_PAY_D and x1 - tx1 >= BASLIK_PAY_D:
        return out, rap
    return baslik_sigdir(im)


def _baslik_alfa(P):
    """_baslik_bolge ile ayni hesap: duvar W, yazi rengi C, alfa a (bant P uzerinde)"""
    W = cv2.morphologyEx(P, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (31, 31)))
    W = cv2.GaussianBlur(W, (0, 0), 6)
    D = W - P
    n = np.linalg.norm(D, axis=2)
    hardal = (P[..., 0] - P[..., 2] > 60) & (n > 0.8 * np.percentile(n, 99.5))
    if hardal.sum() < 500:
        return None
    C = np.median(P[hardal], 0)
    v = W - C
    a = (D * v).sum(2) / np.maximum((v * v).sum(2), 1e-3)
    cos = (D * v).sum(2) / np.maximum(n * np.linalg.norm(v, axis=2), 1e-3)
    a = np.where((cos > 0.9) & (n > 4), np.clip(a, 0, 1), 0)
    return W, C, a


def baslik_sigdir(im):
    """Uzun cift adi: eski yazi BASLIK_GENIS bandinda bulunur, duvarla silinir (P + a (W - C) = W), AYNI yazi pikselleri (alfa) f oraninda
    orantili kucultulup ayni merkeze konur (yazi tipi / kalinlik / yer korunur; satir bolunmez) ve yeni altin degradeyle boyanir.
    f = (BASLIK_BOLGE eni - 2 BASLIK_SIGDIR_PAY) / eski yazi eni. Eski yazi bant kenarina 10 px'ten yakinsa DUR."""
    X0, Y0, X1, Y1 = BASLIK_GENIS
    P = im[Y0:Y1, X0:X1].astype(np.float32)
    r_ = _baslik_alfa(P)
    if r_ is None:
        raise SystemExit('DUR: baslik_sigdir: genis bantta baslik bulunamadi')
    W, C, a = r_
    ys, xs = np.where(a > 0.5)
    tx0, tx1, ty0, ty1 = xs.min(), xs.max(), ys.min(), ys.max()
    if tx0 < 10 or tx1 > (X1 - X0) - 10 or ty0 < 3 or ty1 > (Y1 - Y0) - 3:
        raise SystemExit(f'DUR: baslik_sigdir: eski yazi genis bant kenarinda {[tx0 + X0, ty0 + Y0, tx1 + X0, ty1 + Y0]}')
    # eski yazi silme: alfa > 0.02 maskesi 7 px genisletilir, duvar W ile doldurulur (yumusak kenar). Yalniz P + a (W - C) kenar yumusatma
    # piksellerinde (cos / n suzgecine girmeyen) eski harfin soluk izini birakiyordu (SAGITTARIUS_SCORPIO W07 yerel deneme 1).
    sm = cv2.dilate((a > 0.02).astype(np.uint8), np.ones((7, 7), np.uint8)).astype(np.float32)
    sm = np.maximum(cv2.GaussianBlur(sm, (0, 0), 1.5), sm)[..., None]
    temiz = P * (1 - sm) + W * sm
    bx0, bx1 = ty0, ty1                                       # yazinin dikey bandi (alfa kesimi)
    hedef = (BASLIK_BOLGE[2] - BASLIK_BOLGE[0]) - 2 * BASLIK_SIGDIR_PAY
    f = min(1.0, hedef / float(tx1 - tx0 + 1))
    ab = a[bx0:bx1 + 1, tx0:tx1 + 1]
    nw, nh = max(1, int(round(ab.shape[1] * f))), max(1, int(round(ab.shape[0] * f)))
    ak = cv2.resize(ab, (nw, nh), interpolation=cv2.INTER_AREA)
    cx, cy = (tx0 + tx1) / 2, (ty0 + ty1) / 2
    nx0, ny0 = int(round(cx - nw / 2)), int(round(cy - nh / 2))
    a2 = np.zeros_like(a); a2[ny0:ny0 + nh, nx0:nx0 + nw] = ak
    t = np.clip((np.arange(P.shape[0]) - ny0) / max(1, nh - 1), 0, 1)
    idx = np.linspace(0, 1, len(DEG))
    G = np.stack([np.interp(t, idx, DEG[:, c]) for c in range(3)], -1)[:, None, :]
    yeni = temiz * (1 - a2[..., None]) + G * a2[..., None]
    out = im.copy()
    out[Y0:Y1, X0:X1] = np.clip(yeni, 0, 255)
    ys2, xs2 = np.where(a2 > 0.5)
    LW = [0.299, 0.587, 0.114]
    rap = dict(bolge=[X0, Y0, X1, Y1], yazi_kutu=[int(xs2.min() + X0), int(ys2.min() + Y0), int(xs2.max() + X0), int(ys2.max() + Y0)],
               sigdir=dict(olcek=round(f, 4), eski_yazi_kutu=[int(tx0 + X0), int(ty0 + Y0), int(tx1 + X0), int(ty1 + Y0)],
                           eski_en=int(tx1 - tx0 + 1), yeni_en=int(xs2.max() - xs2.min() + 1), hedef_en=int(hedef)),
               eski_renk=C.round().tolist(),
               yeni_degrade_ust_orta_alt=[DEG[0].round().tolist(), DEG[len(DEG) // 2].round().tolist(), DEG[-1].round().tolist()],
               duvar_L=round(float(np.median(W[a > 0.5] @ LW)), 1), eski_L=round(float(C @ LW), 1),
               yeni_L_ort=round(float(DEG.mean(0) @ LW), 1), yazi_px=int((a2 > 0.5).sum()),
               olcu=baslik_olc(np.clip(yeni, 0, 255).round(), X0, Y0))
    return out, rap


def baslik_olc(B, X0, Y0):
    """CIKTI bandinin kendisinden olcu (sigdirma alfasi kullanilmaz): d = |duvar - B| (31 px kapama + 6 px bulaniklik).
    yazi_kutu = d > 40 piksellerinin kutusu; iz_p999 = yazinin 7 px cevresi DISINDA d'nin 99.9 yuzdeligi (eski harf izi).
    Yerel olcum (SAGITTARIUS_SCORPIO W07): iz birakan 1. deneme 26.5, duzeltilmis 12.4; normal yol ARIES_LIBRA 14.2; galeri asli 12.0-12.1."""
    Wb = cv2.GaussianBlur(cv2.morphologyEx(B.astype(np.float32), cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (31, 31))), (0, 0), 6)
    d = np.linalg.norm(Wb - B, axis=2)
    ys, xs = np.where(d > 40)
    yak = cv2.dilate((d > 40).astype(np.uint8), np.ones((15, 15), np.uint8)).astype(bool)
    return dict(yazi_kutu=[int(xs.min() + X0), int(ys.min() + Y0), int(xs.max() + X0), int(ys.max() + Y0)],
                iz_p999=round(float(np.percentile(d[~yak], 99.9)), 1))


def _baslik_bolge(im):
    """duz hardal Canva yazisi -> yeni altin. Duvar W = morfolojik kapama (koyu yazi silinir) + bulaniklik; yazi rengi C = en
    belirgin hardal piksellerin medyani; alfa a = (W - P).(W - C) / |W - C|^2 (yalniz hardal yonundeki pikseller, kosinus > 0.9).
    Yeni renk G(y) = isim degradesi yazinin kendi ust-alt kutusuna gerilir. Cikti = P + a * (G - C): kenar yumusatmasi ve
    kalinlik (a) aynen kalir, yalniz renk degisir."""
    x0, y0, x1, y1 = BASLIK_BOLGE
    P = im[y0:y1, x0:x1].astype(np.float32)
    W = cv2.morphologyEx(P, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (31, 31)))
    W = cv2.GaussianBlur(W, (0, 0), 6)
    D = W - P
    n = np.linalg.norm(D, axis=2)
    hardal = (P[..., 0] - P[..., 2] > 60) & (n > 0.8 * np.percentile(n, 99.5))
    if hardal.sum() < 500:
        return im, None
    C = np.median(P[hardal], 0)
    v = W - C
    a = (D * v).sum(2) / np.maximum((v * v).sum(2), 1e-3)
    cos = (D * v).sum(2) / np.maximum(n * np.linalg.norm(v, axis=2), 1e-3)
    a = np.where((cos > 0.9) & (n > 4), np.clip(a, 0, 1), 0)
    ys, xs = np.where(a > 0.5)
    ty0, ty1 = ys.min(), ys.max()
    t = np.clip((np.arange(P.shape[0]) - ty0) / max(1, ty1 - ty0), 0, 1)
    idx = np.linspace(0, 1, len(DEG))
    G = np.stack([np.interp(t, idx, DEG[:, c]) for c in range(3)], -1)[:, None, :]
    out = im.copy()
    out[y0:y1, x0:x1] = np.clip(P + a[..., None] * (G - C), 0, 255)
    LW = [0.299, 0.587, 0.114]
    rap = dict(bolge=[x0, y0, x1, y1], yazi_kutu=[int(xs.min() + x0), int(ty0 + y0), int(xs.max() + x0), int(ty1 + y0)],
               eski_renk=C.round().tolist(),
               yeni_degrade_ust_orta_alt=[DEG[0].round().tolist(), DEG[len(DEG) // 2].round().tolist(), DEG[-1].round().tolist()],
               duvar_L=round(float(np.median(W[a > 0.5] @ LW)), 1), eski_L=round(float(C @ LW), 1),
               yeni_L_ort=round(float(DEG.mean(0) @ LW), 1), yazi_px=int((a > 0.5).sum()))
    return out, rap


def main():
    cdir = ARG.cikti
    ek = '_YENI_TUM_ALTIN.jpg' if TUM else '_YENI_PIN_ALTIN.jpg'
    os.makedirs(cdir, exist_ok=True)
    isler = {f: [(tuple(k), z) for k, z in v] for f, v in json.load(open(ARG.is_json)).items()}
    R = {}
    for f, kutular in isler.items():
        im = np.asarray(Image.open(os.path.join(ARG.girdi, f)).convert('RGB')).astype(np.float32)
        out = im.copy(); r = []
        for (x0, y0, x1, y1), z in kutular:
            o, rp = isle(im[y0:y1, x0:x1], z)
            out[y0:y1, x0:x1] = o
            r.append(dict(kutu=[x0, y0, x1, y1], zemin=z, **rp))
            if SATIR_LOG:                                           # yalniz kaynak satir kurali kullanildiysa (3 satirda alan yok)
                r[-1]['satir_kurali'] = SATIR_LOG.pop()
        dis = np.ones(im.shape[:2], bool)
        for (x0, y0, x1, y1), _ in kutular:
            dis[y0:y1, x0:x1] = False
        bas = None
        if TUM and ARG.baslik == 'var':
            bx0, by0, bx1, by1 = BASLIK_BOLGE                      # kapi: baslik bolgesi poster kutusuyla kesisirse DUR
            for (x0, y0, x1, y1), _ in kutular:
                if bx0 < x1 and x0 < bx1 and by0 < y1 and y0 < by1:
                    raise SystemExit(f'DUR {f}: BASLIK_BOLGE {BASLIK_BOLGE} poster kutusu {(x0, y0, x1, y1)} ile kesisiyor')
            out, bas = baslik_isle(out)
            if bas:
                bx0, by0, bx1, by1 = bas['bolge']
                for (x0, y0, x1, y1), _ in kutular:                 # sigdirma genis bandi da poster kutusuna degmemeli
                    if bx0 < x1 and x0 < bx1 and by0 < y1 and y0 < by1:
                        raise SystemExit(f'DUR {f}: baslik bandi {bas["bolge"]} poster kutusu {(x0, y0, x1, y1)} ile kesisiyor')
                dis[by0:by1, bx0:bx1] = False
        assert np.array_equal(out[dis], im[dis])
        Image.fromarray(out.round().astype(np.uint8)).save(os.path.join(cdir, f.replace('.jpg', ek)), quality=95, subsampling=0)
        R[f] = {'posterler': r, 'baslik': bas}
        for k in r:
            print(f, k['zemin'], {a: (v['IoU'], v['olcek']) if isinstance(v, dict) else v for a, v in k['ogeler'].items()})
        if TUM:
            print(f, 'baslik', bas)
    json.dump(R, open(os.path.join(cdir, 'OLCUM_TUM.json' if TUM else 'OLCUM_PIN.json'), 'w'), indent=1, default=float)


if __name__ == '__main__':
    main()
