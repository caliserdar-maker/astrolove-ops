# Siparis posteri kapilari (8 Eki 2026). PASS/FAIL, olculebilir esik.
# Kullanim: python siparis_kapi.py IS_KLASORU REFERANS_POSTER(standart, ayni cift; yoksa '-') [--json CIKTI]
#  a) ANA bolgesi referansla ayni: ana kutusunda |fark| ortalama <= 0.5 (9 Eki: sigma 2 bulanik fark) ve %99.9 <= 10 (ham piksel);
#     YEREL: fark > 10 bagli kume alani <= 0.5 * kalinlik^2 (ders 139 olcusu);
#     ayrica degisebilir bant (isim satiri, kucuk semboller, sonsuz, tagline + 200 px parlama payi) DISINDA ayni.
#  b) ogeler arasi dE00 (ana ile) <= 1 (renk_olcum.json)
#  c) isim-burc: isim1 solda (x isim1 < x isim2), kucuk1 = ilk burcun sembolu (12 sembolle korelasyon en yuksek), kucuk1 isim1 uzerinde
#  d) yazim: isim1, isim2, tagline alfalari girdiden bagimsiz cizimle ayni (IoU >= 0.985)
#  e) dikis yok: ana kutusu kenarlarinda (zemin pikselleri) kenar adimi <= komsu adim * 1.5 + 0.6
#  g) Etsy teslim dosyasi: < 20 MB, secilen olcunun tam pikseli, 4:4:4, 300 dpi (ana kopya da), halka (sigma 8) <= 0.10 HER OLCUDE
#  h) olcu cercevesi (ogeler icinde, >= 300 px bosluk)  i) yontem B dikisi
import sys, os, json, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
Image.MAX_IMAGE_PIXELS = None
B = os.environ.get('MOTOR_KOK', '/home/claude/blender') + '/'; G = B + 'girdi/'; FONT = os.environ.get('FONT_KOK', '/home/claude/motor_klon/motor/font/')
IS, REF = sys.argv[1], sys.argv[2]
JS = sys.argv[sys.argv.index('--json') + 1] if '--json' in sys.argv else None
s = json.load(open(f'{IS}/siparis.json')); c = s['cift']; b1, b2 = c.split('_')
son = f"{IS}/AstroLoveArt_{b1.capitalize()}_{b2.capitalize()}.jpg"
z = np.load(f'{IS}/{c}_alfa.npz'); K = {str(a): (int(x), int(y)) for (x, y), a in zip(z['_konum'], z['_ad'])}
P = np.asarray(Image.open(son).convert('RGB')).astype(np.int16)
sonuc = {}
if os.environ.get('HALKA_DUZELT') == '1':                              # 2 Ara 2026 ISIM_DUZEN (siparis_uret): isimler cizilmedi; kapilar isim YERINI
    DUZEN_ = s.get('isim_duzen', '')                                   # tam (isimli) sablondan okur. a: serbest bolge ayni; b: isimler dE disi;
    if DUZEN_:                                                         # c: isim yeri sablondan; d: isim kutusunda ALTIN YOK (goruntuden, asagida)
        zt_ = np.load(f'{IS}/{c}_alfa_tam.npz'); Kt_ = {str(a): (int(x), int(y)) for (x, y), a in zip(zt_['_konum'], zt_['_ad'])}
        z = dict(z); z['isim1'], z['isim2'] = zt_['isim1'], zt_['isim2']; K['isim1'], K['isim2'] = Kt_['isim1'], Kt_['isim2']
    else:
        zt_ = None
    ISIM_YOK_PAY = 20                                                  # px (2:3 ana kopya), sablon isim kutusu cevresi
    ISIM_YOK_ORAN = 0.01                                               # olcum 2 Ara kosu 46967592861 AQUARIUS_PISCES: B isimsiz 0.0 / 0.0, isimli 1.045 / 1.050
def kutu(ad, pay=0):
    x, y = K[ad]; h, w = z[ad].shape; return max(0, y - pay), min(10800, y + h + pay), max(0, x - pay), min(7200, x + w + pay)
# a)
if os.environ.get('HALKA_DUZELT') == '1':                              # 4 Ara 2026 Kapi-A-3A (Serdar "Evet", KARARLAR_20261204_186 / _187): kapi a
    if REF != '-':                                                     # titresim + YCbCr kodlamasi ONCESI goruntude (renk_uyum _REF.png); formul /
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import kapi_a as _ka   # esikler AYNI; + kodlayici kontrolu (JPEG - PNG)
        R = np.asarray(Image.open(REF).convert('RGB')).astype(np.int16)  # b, d, e, f, g, h, i ana kopya JPEG'i (P) okumaya devam eder
        sonuc['a'] = _ka.kapi(P, _ka.png_yolu(IS, c), R, z, kutu, os.environ.get('REF_ALFA'))
        del R
else:
    if REF != '-':
        R = np.asarray(Image.open(REF).convert('RGB')).astype(np.int16)
        y0, y1, x0, x1 = kutu('ana'); d = np.abs(P[y0:y1, x0:x1] - R[y0:y1, x0:x1]).max(2)
        serbest = np.zeros((10800, 7200), bool)
        for ad in ('isim1', 'isim2', 'sonsuz', 'kucuk1', 'kucuk2', 'tagline'):
            a, b_, c_, d_ = kutu(ad, 200); serbest[a:b_, c_:d_] = True
        if os.environ.get('REF_ALFA'):                                   # referansin oge yerleri (isim boyu degisince kayar)
            zr = np.load(os.environ['REF_ALFA']); Kr = {str(a): (int(x), int(y)) for (x, y), a in zip(zr['_konum'], zr['_ad'])}
            for ad in ('isim1', 'isim2', 'sonsuz', 'kucuk1', 'kucuk2', 'tagline'):
                x, y = Kr[ad]; h, w = zr[ad].shape; serbest[max(0, y - 200):y + h + 200, max(0, x - 200):x + w + 200] = True
        # yerel kontrol (ders 139): genel ortalama %0.1'den kucuk yerel kusuru kacirir. Fark > 10 piksellerinden bagli kumeler;
        # en buyuk kume alani 0.5 * kalinlik^2'yi asarsa FAIL (kalinlik: ana alfasi mesafe donusumu ortancasi x 2).
        am = z['ana'] > 127
        kal = float(np.median(cv2.distanceTransform(am.astype(np.uint8), cv2.DIST_L2, 5)[am])) * 2
        n_, _, st_, _ = cv2.connectedComponentsWithStats((d > 10).astype(np.uint8), 8)
        en_buyuk_kume = int(st_[1:, cv2.CC_STAT_AREA].max()) if n_ > 1 else 0
        dd = np.abs(P - R).max(2)
        dis = dd[~serbest]
        # 9 Eki 2026 (Serdar onayli kalibrasyon, ders 250-251): iki ORTALAMA sigma 2 bulanik fark uzerinden (piksel gurultusu / titresim /
        # JPEG yeniden kodlamasi ayiklanir; renk kaymasi ve sekil farki kalir). Esik 0.5 AYNI. %99.9 ve yerel kume HAM piksel uzerinde, degismez.
        db = np.zeros((10800, 7200), np.float32)
        for ch in range(3):
            db = np.maximum(db, np.abs(cv2.GaussianBlur((P[..., ch] - R[..., ch]).astype(np.float32), (0, 0), 2)))
        sonuc['a'] = dict(ana_ort=round(float(db[y0:y1, x0:x1].mean()), 3), ana_p999=int(np.percentile(d, 99.9)), dis_ort=round(float(db[~serbest].mean()), 3),
                          dis_p999=int(np.percentile(dis, 99.9)), kume_px=en_buyuk_kume, kume_esik=int(0.5 * kal * kal), kalinlik=round(kal, 1),
                          ham_ana_ort=round(float(d.mean()), 3), ham_dis_ort=round(float(dis.mean()), 3), ortalama='sigma 2 bulanik fark')
        del db
        sonuc['a']['PASS'] = bool(sonuc['a']['ana_ort'] <= 0.5 and sonuc['a']['ana_p999'] <= 10 and sonuc['a']['dis_ort'] <= 0.5 and sonuc['a']['dis_p999'] <= 10
                                   and en_buyuk_kume <= sonuc['a']['kume_esik'])
# b)
_src = open(B + 'renk_uyum.py').read()
_ns = {}; exec('import numpy as np\n' + _src[_src.index('def de00'):_src.index('lab = lambda')], _ns)   # renk_uyum ile AYNI de00
de00 = _ns['de00']
lab = lambda x: cv2.cvtColor((x.reshape(-1, 1, 3) / 255).astype(np.float32), cv2.COLOR_RGB2Lab).reshape(-1, 3)
def ortanca(ad):
    x, y = K[ad]; a = z[ad]; m = cv2.erode((a > 242).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
    return np.median(lab(P[y:y + a.shape[0], x:x + a.shape[1]].astype(np.float32)[m]), 0)
La = ortanca('ana')
dE = {ad: round(de00(La, ortanca(ad)), 2) for ad in ('kucuk1', 'kucuk2', 'sonsuz', 'isim1', 'isim2', 'tagline', 'cember')}
sonuc['b'] = dict(dE00=dE, en_kotu=max(dE.values()), PASS=bool(max(dE.values()) <= 1.0))
if os.environ.get('HALKA_DUZELT') == '1':                              # 2 Ara ISIM_DUZEN: isim yerinde altin yok, dE yalniz cizilen ogeler
    if DUZEN_:
        dE = {k: v for k, v in dE.items() if k not in ('isim1', 'isim2')}
        sonuc['b'] = dict(dE00=dE, en_kotu=max(dE.values()), PASS=bool(max(dE.values()) <= 1.0), isim_duzen=DUZEN_)
# c)
KUCUK = {'AQUARIUS': ('KUCUK_1', [1095, 219, 2010, 600]), 'ARIES': ('KUCUK_1', [2257, 102, 2917, 717]),
         'CANCER': ('KUCUK_1', [175, 933, 859, 1527]), 'CAPRICORN': ('KUCUK_1', [1200, 880, 1905, 1580]),
         'GEMINI': ('KUCUK_1', [2285, 923, 2889, 1537]), 'LEO': ('KUCUK_1', [254, 1743, 781, 2357]),
         'LIBRA': ('KUCUK_2', [1001, 94, 1822, 709]), 'PISCES': ('KUCUK_2', [2023, 95, 2682, 708]),
         'SAGITTARIUS': ('KUCUK_2', [217, 875, 723, 1533]), 'SCORPIO': ('KUCUK_2', [1038, 897, 1784, 1512]),
         'TAURUS': ('KUCUK_2', [2045, 898, 2659, 1510]), 'VIRGO': ('KUCUK_2', [130, 1666, 811, 2349])}
def kirp(a):
    ys, xs = np.nonzero(a > 127); return a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
def benzer(a, b):
    h, w = max(a.shape[0], b.shape[0]) + 4, max(a.shape[1], b.shape[1]) + 4
    A_ = np.zeros((h, w), np.float32); B_ = np.zeros((h, w), np.float32)
    A_[:a.shape[0], :a.shape[1]] = a > 127; B_[:b.shape[0], :b.shape[1]] = b > 127
    return float((A_ * B_).sum() / max(np.sqrt((A_ ** 2).sum() * (B_ ** 2).sum()), 1))
kaynak = {}
for b, (sf, kk) in KUCUK.items():
    kaynak[b] = kirp(np.asarray(Image.open(G + sf + '.png').convert('L'))[kk[1]:kk[3], kk[0]:kk[2]])
def kim(ad):
    a = kirp(z[ad]); sk = {b: benzer(a, cv2.resize(k, (a.shape[1], a.shape[0]), interpolation=cv2.INTER_AREA)) for b, k in kaynak.items()}
    return max(sk, key=sk.get)
k1, k2 = kim('kucuk1'), kim('kucuk2')
x_i1 = K['isim1'][0] + z['isim1'].shape[1] / 2; x_i2 = K['isim2'][0] + z['isim2'].shape[1] / 2
x_k1 = K['kucuk1'][0] + z['kucuk1'].shape[1] / 2
sonuc['c'] = dict(kucuk1=k1, kucuk2=k2, beklenen=[b1, b2], isim1_solda=bool(x_i1 < x_i2), kucuk1_isim1_ustunde=bool(abs(x_k1 - x_i1) < 60))
sonuc['c']['PASS'] = bool(k1 == b1 and k2 == b2 and sonuc['c']['isim1_solda'] and sonuc['c']['kucuk1_isim1_ustunde'])
if os.environ.get('HALKA_DUZELT') == '1':                              # 2 Ara ISIM_DUZEN B (Serdar KARARLAR_20261202_137): tek satir kucuk1 sonsuz kucuk2
    if DUZEN_ == 'B':                                                  # c: semboller dogru burc, kucuk1 solda, sonsuz ortada (x 3600 +- 30), ayni satir
        def _mk(ad):
            x, y = K[ad]; ys, xs = np.nonzero(z[ad] > 127); return x + (xs.min() + xs.max() + 1) / 2, y + (ys.min() + ys.max() + 1) / 2
        (xk1, yk1), (xs_, ys_), (xk2, yk2) = _mk('kucuk1'), _mk('sonsuz'), _mk('kucuk2')
        sonuc['c'] = dict(kucuk1=k1, kucuk2=k2, beklenen=[b1, b2], isim_duzen='B', sira=bool(xk1 < xs_ < xk2), sonsuz_ortada=bool(abs(xs_ - 3600) <= 30),
                          ayni_satir=bool(max(abs(yk1 - ys_), abs(yk2 - ys_)) <= 30), PASS=False)
        sonuc['c']['PASS'] = bool(k1 == b1 and k2 == b2 and sonuc['c']['sira'] and sonuc['c']['sonsuz_ortada'] and sonuc['c']['ayni_satir'])
    elif DUZEN_ and DUZEN_ != 'A':
        sonuc['c']['PASS'] = False; sonuc['c']['hata'] = f'ISIM_DUZEN {DUZEN_} icin kapi yok'
# d)
def ciz(metin, font, wght, punto):
    F = ImageFont.truetype(FONT + font, punto); F.set_variation_by_axes([wght])
    bb = F.getbbox(metin, anchor='ls'); im = Image.new('L', (bb[2] - bb[0] + 40, bb[3] - bb[1] + 40), 0)
    ImageDraw.Draw(im).text((20 - bb[0], 20 - bb[1]), metin, font=F, fill=255, anchor='ls'); return kirp(np.asarray(im))
def iou(a, b):
    a, b = kirp(a), kirp(b)
    if abs(a.shape[0] - b.shape[0]) > 3 or abs(a.shape[1] - b.shape[1]) > 3: return 0.0
    h, w = min(a.shape[0], b.shape[0]), min(a.shape[1], b.shape[1]); A_, B_ = a[:h, :w] > 127, b[:h, :w] > 127
    return float((A_ & B_).sum() / max((A_ | B_).sum(), 1))
def en_iyi(ad, metin, font, wght, p0):
    # 9 Eki aksam (ders 275): punto 1'er adimla taranir. Sablon uzun isimde satiri kucultur (p = round(405 * olcek), orn. 324);
    # eski 4'lu adim (405, 401, ... 285) 405'e 4'un kati uzak olmayan puntoyu hic cizmiyordu -> boyut farki > 3 px -> IoU 0 (olcum hatasi).
    # Once boy (genislik, yukseklik) en yakin punto bulunur, IoU yalniz onun +-2 komsulugunda hesaplanir (hiz).
    a = kirp(z[ad]); best = None
    for p in range(max(60, p0 - 345), p0 + 1):
        b = ciz(metin, font, wght, p); f = abs(a.shape[0] - b.shape[0]) + abs(a.shape[1] - b.shape[1])
        if best is None or f < best[0]: best = (f, p)
    return max((iou(z[ad], ciz(metin, font, wght, p)), p) for p in range(best[1] - 2, min(p0, best[1] + 2) + 1))
d = {}
for ad, isim in (('isim1', s['isim1']), ('isim2', s['isim2'])):
    v, p = en_iyi(ad, isim.upper(), 'Cinzel.ttf', 500, 405); d[ad] = dict(iou=round(v, 4), punto=p)
if '&' not in s['tagline']:
    v, p = en_iyi('tagline', s['tagline'], 'EBGaramond-Italic.ttf', 400, 372); d['tagline'] = dict(iou=round(v, 4), punto=p)
else:
    # & iceren tagline (8 Eki 2026): tam satir bagimsiz cizilir; her & yerine AYNI ChatGPT & alfasi (amp/AMP_ALFA.png),
    # boy = ayni puntoda "A" buyuk harf yuksekligi, & ile komsu kelime arasi = tagline kelime bosluklari ortalamasi, taban ortak.
    AMP_A = np.asarray(Image.open(B + 'amp/AMP_ALFA.png')).astype(np.float32) / 65535
    def amp_satir(tag, tp):
        F = ImageFont.truetype(FONT + 'EBGaramond-Italic.ttf', tp); F.set_variation_by_axes([400])
        def yz(m):
            bb = F.getbbox(m, anchor='ls'); im = Image.new('L', (bb[2] - bb[0] + 40, bb[3] - bb[1] + 40), 0)
            ImageDraw.Draw(im).text((20 - bb[0], 20 - bb[1]), m, font=F, fill=255, anchor='ls'); a = np.asarray(im)
            yy, xx = np.nonzero(a > 127); return a, xx.min(), xx.max() + 1, 20 - bb[1], yy.min()
        def bosluk(a):
            k = ~(a > 127).any(0); yy, xx = np.nonzero(a > 127); out, i = [], xx.min()
            while i < xx.max():
                if k[i]:
                    j = i
                    while k[j]: j += 1
                    out.append(j - i); i = j
                else: i += 1
            return out
        A_ = yz('A'); cap = A_[3] - A_[4]
        pr = [q.strip() for q in tag.split('&')]
        gl = []                                                     # her & icin: "<onceki> and <sonraki>" murekkep bosluklari ortalamasi
        for i in range(len(pr) - 1):
            o_ = pr[i].split()[-1] if pr[i] else ''; s_ = pr[i + 1].split()[0] if pr[i + 1] else ''
            if not o_ and not s_: o_, s_ = 'Forever', 'Always'
            r = sorted(bosluk(yz(' '.join(x for x in (o_, 'and', s_) if x))[0]), reverse=True)[:int(bool(o_)) + int(bool(s_))]
            gl.append(int(round(float(np.mean(r)))))
        yy, xx = np.nonzero(AMP_A > 0.5); sc = cap / (yy.max() + 1 - yy.min())
        As = cv2.resize(AMP_A, (int(round(AMP_A.shape[1] * sc)), int(round(AMP_A.shape[0] * sc))), interpolation=cv2.INTER_AREA)
        A8 = np.round(As * 255).astype(np.uint8); yy, xx = np.nonzero(A8 > 127); ik = (xx.min(), xx.max() + 1, yy.max() + 1)
        par, ara = [], []
        for i, q in enumerate(pr):
            if q:
                if par: ara.append(gl[i - 1])                       # onceki eleman & (metinler & ile ayrilir)
                r = yz(q); par.append((r[0], r[1], r[2], r[3]))
            if i < len(pr) - 1:
                if par: ara.append(gl[i])
                par.append((A8, ik[0], ik[1], ik[2]))
        top = sum(q[2] - q[1] for q in par) + sum(ara)
        tv = np.zeros((max(q[0].shape[0] for q in par) + 400, top + 400), np.uint8); tb = tv.shape[0] - 150; xi = 0
        for j, (a, il, ir, bl) in enumerate(par):
            sl = tv[tb - bl:tb - bl + a.shape[0], xi - il + 200:xi - il + 200 + a.shape[1]]; np.maximum(sl, a, out=sl)
            xi += ir - il + (ara[j] if j < len(ara) else 0)
        return tv, top, A8
    tp = 372
    while True:
        tv, top, A8b = amp_satir(s['tagline'], tp)
        if top <= 7200 - 1400 or tp <= 200: break
        tp -= 4
    d['tagline'] = dict(iou=round(iou(z['tagline'], tv), 4), punto=tp, amp=True)
sonuc['d'] = dict(**d, PASS=bool(all(x['iou'] >= 0.985 for x in d.values())))
if os.environ.get('HALKA_DUZELT') == '1':                              # 2 Ara ISIM_DUZEN: isim1 / isim2 IoU'su sablona gore anlamsiz (cizilmedi);
    if DUZEN_:                                                         # yerine: tam sablon isim kutusu (+ ISIM_YOK_PAY) icinde altin piksel
        izin_ = np.zeros(P.shape[:2], np.uint8)                         # cizilen ogeler (B'de isim kutusuyla kesisebilir) + 40 px parilti payi sayilmaz
        for ad in ('kucuk1', 'kucuk2', 'sonsuz', 'tagline'):
            x, y = K[ad]; h, w = z[ad].shape; izin_[y:y + h, x:x + w] |= (z[ad] > 0).astype(np.uint8)
        izin_ = cv2.dilate(izin_, np.ones((81, 81), np.uint8)) > 0
        def _altin(ad):                                                # (R - B > 60, kesit_olcum ESIK_RB) <= ISIM_YOK_ORAN x sablon murekkebi
            x, y = K[ad]; h, w = z[ad].shape; q = ISIM_YOK_PAY; y0, x0 = max(0, y - q), max(0, x - q)
            r = P[y0:y + h + q, x0:x + w + q]; m_ = ((r[..., 0] - r[..., 2]) > 60) & ~izin_[y0:y0 + r.shape[0], x0:x0 + r.shape[1]]
            return int(m_.sum()), int((z[ad] > 127).sum())
        for ad in ('isim1', 'isim2'):
            n_, t_ = _altin(ad); d[ad] = dict(altin_px=n_, sablon_px=t_, oran=round(n_ / max(t_, 1), 5), iou=None)
        sonuc['d'] = dict(**d, isim_duzen=DUZEN_, PASS=bool(all(d[a]['oran'] <= ISIM_YOK_ORAN for a in ('isim1', 'isim2'))
                                                         and d['tagline']['iou'] >= 0.985))
# f) & kapisi (8 Eki 2026): her & icin son goruntudeki altin silueti / beklenen & alfasi IoU >= 0.90; leke (ChatGPT & yuzeyine gore,
#    ortalama kaydirma cikarildiktan sonra |L farki| > 6 kume <= 0.5*kalinlik^2); dE00 (ana ile) <= 1
if '&' in s['tagline']:
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import amp_siluet   # 9 Ara 2026 & siluet olcumu (beklenen altin dokusu)
    f = dict(beklenen=s['tagline'].count('&'), ampler=[])
    kon = (s.get('amp') or {}).get('konum') or []
    G_ = np.asarray(Image.open(B + 'amp/AMP_YUZEY.png').convert('RGB')).astype(np.float32) / 255
    AA = np.asarray(Image.open(B + 'amp/AMP_ALFA.png')).astype(np.float32) / 65535
    for (x, y, h, w) in kon:
        a8 = A8b if A8b.shape == (h, w) else cv2.resize(A8b, (w, h))
        Pc = P[y:y + h, x:x + w].astype(np.float32)
        fv = Pc / 255; m = a8 > 127
        As = cv2.resize(AA, (w, h), interpolation=cv2.INTER_AREA); Gs = cv2.resize(G_ * AA[..., None], (w, h), interpolation=cv2.INTER_AREA) / np.maximum(As, 1e-4)[..., None]
        sil, sil_yol = amp_siluet.siluet(fv, m, Gs, As)             # 9 Ara 2026: her piksel beklenen altin dokusuna gore (tum zeminler; esik 0.90 aynen)
        io = float((sil & m).sum() / max((sil | m).sum(), 1))
        Lk = cv2.cvtColor(np.clip(Gs, 0, 1).astype(np.float32), cv2.COLOR_RGB2Lab)[..., 0]; Lp = cv2.cvtColor(fv.astype(np.float32), cv2.COLOR_RGB2Lab)[..., 0]
        icm = cv2.distanceTransform(m.astype(np.uint8), cv2.DIST_L2, 5) > 3; r_ = Lp - Lk; r_ -= np.median(r_[icm])
        kal = float(np.median(cv2.distanceTransform(m.astype(np.uint8), cv2.DIST_L2, 5)[m])) * 2
        n_, _, st_, _ = cv2.connectedComponentsWithStats(((np.abs(r_) > 6) & icm).astype(np.uint8), 8); kume = int(st_[1:, cv2.CC_STAT_AREA].max()) if n_ > 1 else 0
        ic2 = cv2.erode((a8 > 242).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
        de = round(de00(La, np.median(cv2.cvtColor(fv.astype(np.float32), cv2.COLOR_RGB2Lab)[ic2], 0)), 2)
        f['ampler'].append(dict(konum=[x, y], iou=round(io, 3), leke_kume=kume, leke_esik=int(0.5 * kal * kal), dE00=de,
                                PASS=bool(io >= 0.90 and kume <= int(0.5 * kal * kal) and de <= 1.0)))
        f['ampler'][-1]['siluet'] = sil_yol                            # 'doku' | 'olculemedi' (olculemedi: bos siluet, IoU 0, FAIL)
    f['PASS'] = bool(len(f['ampler']) == f['beklenen'] and all(q['PASS'] for q in f['ampler']))
    # 10 Ara 2026 (#108, Merkez): ek kosul, uretimin BEKLENEN & goruntusu (bindirme oncesi sayfa + AMP_JSON + renk_olcum kaydirmasi,
    # renk_uyum ile ayni formul) ile son sayfa: dE76 > 8 kume (ic ve dis halka) <= 0.5*kal^2. Girdi okunamazsa FAIL (fail-closed).
    import amp_beklenen
    ak_ = s.get('amp_kapi') or {}
    kay_ = s.get('renk', {}).get('kaydirma', {}) if isinstance(s.get('renk'), dict) else {}
    # 10 Ara aksam (#108 4. tur): renk_uyum tagline ogesini (alfasi & glifini icerir) & bindirmesinden once kaydirir; beklenen ayni kaydirmayi alir
    tag_ = (z['tagline'], K['tagline'][0], K['tagline'][1]) if 'tagline' in K and 'tagline' in z else None   # 'in z': NpzFile ve isim_duzen'in dict'i (z = dict(z)) ikisinde de dogru (#108 5. tur; .files dict'te yok)
    f['beklenen_goruntu'] = amp_beklenen.kapi(P, ak_.get('once') or amp_beklenen.once_yolu(IS, c), ak_.get('amp_json') or f'{IS}/amp.json',
                                              kay_, kon, f['beklenen'], tagline=tag_)
    f['PASS'] = bool(f['PASS'] and f['beklenen_goruntu']['PASS'])
    sonuc['f'] = f
# e) dikis: ana kutusu kenarlarinda (yalniz sembolun OLMADIGI zemin pikselleri) kenar adimi komsu adimla ayni olmali
y0, y1, x0, x1 = kutu('ana'); Pf = P.astype(np.float32).mean(2); e = {}
ana_a = z['ana'] > 0
zem = cv2.dilate(ana_a.astype(np.uint8), np.ones((41, 41), np.uint8)) == 0            # sembol + parlama payi disi
for ad_, (ic, dis_, yon) in {'ust': (y0, y0 - 1, 1), 'alt': (y1 - 1, y1, -1), 'sol': (x0, x0 - 1, 1), 'sag': (x1 - 1, x1, -1)}.items():
    if ad_ in ('ust', 'alt'):
        m = zem[0 if ad_ == 'ust' else -1, :]
        adim = np.abs(Pf[ic, x0:x1] - Pf[dis_, x0:x1])[m].mean() if m.any() else 0.0
        ref = np.abs(Pf[ic + 5 * yon, x0:x1] - Pf[dis_ + 5 * yon, x0:x1])[m].mean() if m.any() else 0.0
    else:
        m = zem[:, 0 if ad_ == 'sol' else -1]
        adim = np.abs(Pf[y0:y1, ic] - Pf[y0:y1, dis_])[m].mean() if m.any() else 0.0
        ref = np.abs(Pf[y0:y1, ic + 5 * yon] - Pf[y0:y1, dis_ + 5 * yon])[m].mean() if m.any() else 0.0
    e[ad_] = dict(adim=round(float(adim), 3), komsu=round(float(ref), 3), n=int(m.sum()), PASS=bool(adim <= ref * 1.5 + 0.6))
sonuc['e'] = dict(**e, PASS=bool(all(v['PASS'] for v in e.values())))
# g) Etsy teslim dosyasi (8 Eki 2026, ders 199; 9 Eki: secilen olcu): < 20 MB, olcunun tam pikseli, 4:4:4, 300 dpi (ana kopya dahil);
#    halka (sigma 8, ayni olcunun yuzer kaynagina gore) <= olcu.ESIK_HALKA (0.10) HER OLCUDE (Serdar 9 Eki aksam, ders 263-266).
# h) olcu cercevesi: tum ogeler icinde, her yanda >= 300 px bosluk (7200 olceginde), piksel tam (olcu.py).
# i) B dikisi: eklenen yan serit ile poster birlesim cizgisi (olcu.kapi_dikis; 2:3'te uygulanmaz).
from PIL import JpegImagePlugin
sys.path.insert(0, B); import olcu as _olcu
OL = s.get('olcu', '24x36'); tes = son.replace('.jpg', f'_{OL}.jpg'); g = dict(dosya=os.path.basename(tes), olcu=OL)
ro_t = s.get('renk', {}).get('teslim') or {}
if os.path.exists(tes) and OL in _olcu.OLCU:
    hw_ = list(_olcu.OLCU[OL]); it, im0 = Image.open(tes), Image.open(son)
    g.update(bayt=os.path.getsize(tes), mb=round(os.path.getsize(tes) / 1e6, 2), boyut=list(it.size), hedef=hw_, ornekleme_444=JpegImagePlugin.get_sampling(it) == 0,
             dpi_teslim=[round(float(v)) for v in it.info.get('dpi', (0, 0))], dpi_ana=[round(float(v)) for v in im0.info.get('dpi', (0, 0))],
             halka=ro_t.get('halka'), halka_kutular=ro_t.get('halka_kutular'), halka_esik=_olcu.ESIK_HALKA, gren=ro_t.get('gren'))
    g['PASS'] = bool(g['bayt'] < 20_000_000 and g['boyut'] == hw_ and g['ornekleme_444'] and g['dpi_teslim'] == [300, 300]
                     and g['dpi_ana'] == [300, 300] and g['halka'] is not None and g['halka'] <= _olcu.ESIK_HALKA)
    if os.environ.get('HALKA_DUZELT') == '1':                          # 19 Kas Serdar karar 1: BASKI dosyasi en fazla 100 MB (Printful JPEG/PNG sinir),
        g['sinir_bayt'] = 100_000_000 if os.environ.get('TESLIM_TUR') == 'baski' else 20_000_000   # dijital teslim 20 MB (Etsy)
        g['PASS'] = bool(g['bayt'] < g['sinir_bayt'] and g['boyut'] == hw_ and g['ornekleme_444'] and g['dpi_teslim'] == [300, 300]
                         and g['dpi_ana'] == [300, 300] and g['halka'] is not None and g['halka'] <= _olcu.ESIK_HALKA)
else:
    g['PASS'] = False; g['hata'] = 'teslim dosyasi yok ya da olcu tanimsiz'
sonuc['g'] = g
sonuc['h'] = dict(**(ro_t.get('h') or {}), bosluk_7200=ro_t.get('bosluk_7200'), yontem=ro_t.get('yontem'))
sonuc['h']['PASS'] = bool((ro_t.get('h') or {}).get('PASS'))
sonuc['i'] = dict(ro_t.get('dikis') or {}); sonuc['i']['PASS'] = bool((ro_t.get('dikis') or {}).get('PASS'))
if os.environ.get('DOKU_ESLE') == '1':                                 # 19 Ara 2026 j) DOKU (KARARLAR_20261218_32 / _35; bayrak, varsayilan KAPALI)
    # Her altin oge (kucuk1/2, sonsuz, isim1/2, tagline, cember) cekirdeginde (alfa > 0.95, 5x5 asindirma; kenar karisimi yok) son JPEG'den:
    # |L* P10 / P50 / P90 - ana| <= DOKU_L, parlama / golge tonu (ust / alt %10 L* ortancasi) dE00 (ana ile) <= DOKU_TON ve ince doku
    # (gren / kumlanma: ortanca |L* - Gauss_1px|) orani oge / ana <= DOKU_INCE (kalin oge) / DOKU_INCE_INCE (tagline, cember). Egim orani BILGI.
    # Esikler (deneme 3, kosu 50271112074, 6 cift x MB / PW, SAHTE isimler): eslemeli en kotu |dL| 1.31, ton 1.03; eslemesiz en iyi |dL| 8.76,
    # ton 6.99 -> DOKU_L 4, DOKU_TON 3 (12 / 12 eslemesiz FAIL, 12 / 12 eslemeli PASS). Ince doku sembolle esit OLCULEMEZ (ince seritte bizotaj
    # yapisi da girer; once ve sonra kalin 1.06-2.20, ince 2.06-3.35): esik yalniz gren BUYUMESINI yakalar (deneme 1'deki kumlanma ~4x).
    # 18 Ara (PR #196 inceleme madde 5, B1): LEKE (cizgi boyu 8-40 px leke) orani = leke(son) / leke(once) <= DOKU_LEKE, HER oge. once = esleme
    # oncesi kaynak sayfa (renk_uyum'un okudugu ayni dosya: siparis.json amp_kapi.once, yoksa amp_beklenen.once_yolu ile ayni kural); ayni
    # geometri; yoksa / boyu farkliysa j olculemedi (ENGEL). Esik (altin-doku-b kosulari 50308689940 + 50312807617, 18 Ara; 10 is x 7 oge MB + PW,
    # isim 2-11 harf, 6 soz): eslemesiz 0.98-1.03; deneme 3 yontemi (main, lekeyi buyuten, bilinen FAIL) is basina en kotu oge 1.615-2.65
    # (10 / 10 is); 18 Ara yontemi is basina en kotu 1.16-1.51 (kisa isim JO 1.51; ton eslemesi kontrasti acar, artisin bu payi kacinilmaz:
    # egim sinirlaninca kapi L / ton bozuldu) -> DOKU_LEKE 1.55 (iki kumenin ortasi). Kusur denemesi: 6 px Gauss leke 2 L* -> 2.0-4.1 (FAIL).
    # 18 Ara (PR #200 inceleme 1-3; Merkez: yerel leke ENGEL): YEREL leke = cizgi boyu yerel artik (L* agirliksiz) enerjisinin son / once orani,
    # oge cekirdeginde EN BUYUK (doku_esle.leke_yerel max6). Ortanca leke orani tek yerel lekeyi gormuyordu (12 px 16 L* -> 1.01). Kalibrasyon
    # (altin-doku-b 50325875109, 12 is MB + PW): eslemesiz 1.06-1.86; yerel sinirsiz yontem 4.8-9.5 ve main yontemi 6.3-9.2 (bilinen FAIL:
    # yansima gecisi bant oldu); yerel sinirli (YEREL_SINIR 2) yontem ve kusur denemesi (12 px 8 / 16 / 32 L*) dogrulama kosusunda -> esik.
    # Asim kapi_sinif'ta ENGEL ('engel' alani). Esleme kaydirmasi (oge ortanca Lab -> ana; renk_uyum doku_olcum.json) b kapisinin olcusunu
    # sifirlar: buyuklugu b esigini (1.0 dE00) asarsa UYARI (b'nin gorecegi sapma); kalibrasyonda 84 ogede en cok 0.79.
    DOKU_L, DOKU_TON, DOKU_INCE, DOKU_INCE_INCE, DOKU_LEKE = 4.0, 3.0, 3.0, 4.5, 1.55
    # 18 Ara (Merkez (B)): ikinci yerel kol, mutlak artik degisimi farkd6 (L*; doku_esle.leke_yerel) > DOKU_YEREL_FARK (Y) -> ENGEL.
    # KURAL (kosudan ONCE yazildi, sonuca gore degistirilmez): Y = (temiz kosu en kotu farkd6 + 8 L* tek leke denemesi en dusuk farkd6) / 2;
    # temiz en kotu >= 8 L* en dusuk ise (aralik yok) Y konmaz, Merkez'e yazilir. max6 > 3,0 kolu aynen kalir.
    # 18 Ara (Merkez F1): farkd6 ve uc3 referansi = esleme girdisi beklenen (doku_esle.girdi_beklenen: kaynak sayfaya renk_uyum oge kaydirmasi
    # formulle); renk_uyum kaydirmasinin kenar / egri etkisi (AQ 0,86-0,99, CL 0,60-0,72) olcuden cikar. Sart (Merkez): ayri kaydirma kapisi
    # (doku_esle.kaydirma_kontrol): oge basina son sayfa kaydirmasi formulle beklenen mi. ESIK (kosudan ONCE yazildi, sonuca gore degismez):
    # cekirdek |ortanca Lab(F - R) - d| <= 0,5 dE76 ve kenar (0,5 <= a < 0,95) |ortanca(L_F - L_R - a * d_L)| <= 1,0 L*; asim ENGEL.
    # Gerekce: bilinen FAIL +-2 L* kaydirma bozulmasi cekirdekte 2,0 / kenarda ~1,5 L* sapma verir; esleme oge ortancasini ana'ya ceker (d ile ayni hedef).
    # 18 Ara (Merkez (a)): ince uc / kenar kolu uc3 (doku_esle.leke_yerel; asinmamis alfa > 0,5, dt < 5, sigma 3) > Y_uc -> ENGEL.
    # KURAL (kosudan ONCE yazildi, sonuca gore degistirilmez): Y_uc = (temiz kosu en kotu uc3 + 16 L* tek leke kucuk / orta x sirt / kenar en dusuk
    # uc3) / 2 (16 L* = en kucuk gorunur genlik: 18 Ara gorunurluk kirpimlari, beyaz zemin ince cizgi); aralik yoksa Y_uc konmaz, Merkez'e yazilir.
    YEREL_OLCU, DOKU_YEREL, DOKU_KAYDIRMA = 'max6', 3.0, 1.0
    DOKU_KAYF_C, DOKU_KAYF_K = 0.5, 1.0
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import doku_esle as _de
    _og = [a_ for a_ in ('kucuk1', 'kucuk2', 'sonsuz', 'isim1', 'isim2', 'tagline', 'cember') if a_ in K and not (s.get('isim_duzen') and a_ in ('isim1', 'isim2'))]
    # Olculemeyen j (oge yok, ana / oge cekirdegi < 50 piksel, kaynak sayfa yok / boyu farkli, olcu cokmesi) 'sebep' alani tasir: kapi_sinif bunu
    # ENGEL sayar (a gibi; inceleme D1).
    try:
        import amp_beklenen as _ab
        _oy = (s.get('amp_kapi') or {}).get('once') or _ab.once_yolu(IS, c)
        if not os.path.exists(_oy): raise FileNotFoundError('esleme oncesi kaynak sayfa yok: ' + os.path.basename(_oy))
        _O = np.asarray(Image.open(_oy).convert('RGB'))
        if _O.shape[:2] != P.shape[:2]: raise ValueError(f'kaynak sayfa boyu farkli {_O.shape[:2]} != {P.shape[:2]}')
        _Ig, _dg = _de.girdi_beklenen(_O, z, K)                       # 18 Ara (F1): esleme girdisi beklenen + formul kaydirmasi d
        _dk = _de.olc(P.astype(np.float32), z, K, _og, once=_O, girdi=_Ig); del _Ig
        for a_ in _og:                                                # 18 Ara (F1 sarti): kaydirma formul kapisi
            if a_ in _dk['ogeler'] and not _dk['ogeler'][a_].get('olculemedi') and a_ in _dg:
                x_, y_ = K[a_]; h_, w_ = np.asarray(z[a_]).shape
                _dk['ogeler'][a_]['kaydirma_formul'] = _de.kaydirma_kontrol(P[y_:y_ + h_, x_:x_ + w_], _O[y_:y_ + h_, x_:x_ + w_], z[a_], _dg[a_])
        del _O
    except Exception as _e:
        _dk = dict(ogeler={}, hata=f'{type(_e).__name__}: {_e}'[:200])
    _ky = {}                                                          # esleme kaydirmasi (renk_uyum doku_olcum.json, ayni is klasoru)
    try:
        # MB: renk_uyum OD = IS/son; DB / PW (kapi_db_pw): IS = <renk>/kapi_<olcu>, renk_uyum OD = <renk>/son (db_pw_uret)
        _dy = [p_ for p_ in (f'{IS}/son/{c}/doku_olcum.json', f'{os.path.dirname(os.path.abspath(IS))}/son/{c}/doku_olcum.json') if os.path.exists(p_)]
        if len(_dy) == 1: _ky = {a_: v_.get('kaydirma_dE00') for a_, v_ in json.load(open(_dy[0]))['esleme'].items() if isinstance(v_, dict)}
    except Exception:
        _ky = {}
    for a_, v_ in _dk['ogeler'].items():
        if not v_.get('olculemedi'): v_['kaydirma_dE00'] = _ky.get(a_)
    _yh = {a_: (v_.get('yerel') or {}).get(YEREL_OLCU) for a_, v_ in _dk['ogeler'].items() if not v_.get('olculemedi')}
    _ih = {a_: [k_ for k_ in ('dP10', 'dP50', 'dP90') if abs(v_[k_]) > DOKU_L] + [k_ for k_ in ('parlama_dE00', 'golge_dE00') if v_[k_] > DOKU_TON] + (['ince_orani'] if v_['ince_orani'] > (DOKU_INCE_INCE if a_ in ('tagline', 'cember') else DOKU_INCE) else [])
           + (['leke_orani'] if v_['leke_orani'] > DOKU_LEKE else []) + (['yerel_leke'] if (_yh.get(a_) is None or _yh[a_] > DOKU_YEREL) else [])
           + (['kaydirma'] if (v_.get('kaydirma_dE00') is None or v_['kaydirma_dE00'] > DOKU_KAYDIRMA) else [])
           + (['kaydirma_formul'] if (not v_.get('kaydirma_formul') or v_['kaydirma_formul']['cekirdek'] > DOKU_KAYF_C
                                      or (v_['kaydirma_formul']['kenar'] is not None and v_['kaydirma_formul']['kenar'] > DOKU_KAYF_K)) else [])
           for a_, v_ in _dk['ogeler'].items() if not v_.get('olculemedi')}
    _sb = ('olcu hatasi: ' + _dk['hata']) if _dk.get('hata') else ('olculecek oge yok' if not _og else (
        'olculemedi: ' + ','.join(sorted(a_ for a_, v_ in _dk['ogeler'].items() if v_.get('olculemedi')))
        if any(v_.get('olculemedi') for v_ in _dk['ogeler'].values()) else None))
    _en = sorted(a_ for a_, v_ in _ih.items() if 'yerel_leke' in v_)  # yerel leke asimi ENGEL (Merkez 18 Ara); diger asimlar UYARI
    _ef = sorted(a_ for a_, v_ in _ih.items() if 'kaydirma_formul' in v_)   # 18 Ara (F1 sarti): kaydirma formul asimi ENGEL
    sonuc['j'] = dict(**_dk, esik=dict(L=DOKU_L, ton=DOKU_TON, ince=DOKU_INCE, ince_ince=DOKU_INCE_INCE, leke=DOKU_LEKE, yerel=DOKU_YEREL,
                                       yerel_olcu=YEREL_OLCU, kaydirma=DOKU_KAYDIRMA, kaydirma_formul=[DOKU_KAYF_C, DOKU_KAYF_K]), asim={a_: v_ for a_, v_ in _ih.items() if v_},
                      **({'engel': (['yerel_leke: ' + ','.join(_en)] if _en else []) + (['kaydirma_formul: ' + ','.join(_ef)] if _ef else [])} if (_en or _ef) else {}),
                      **({'sebep': _sb} if _sb else {}), PASS=bool(_sb is None and not any(_ih.values())))
sonuc['PASS'] = bool(all(v['PASS'] for k, v in sonuc.items() if isinstance(v, dict)))
print(json.dumps(sonuc, ensure_ascii=False))
if JS: json.dump(sonuc, open(JS, 'w'), indent=1, ensure_ascii=False)
sys.exit(0 if sonuc['PASS'] else 1)
