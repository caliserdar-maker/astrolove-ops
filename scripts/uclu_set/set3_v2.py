"""SET OF 3 v2 (KARARLAR_20261218_68): set3_deneme Y1..Y7 yerlesimleri AYNEN, ogeler yeniden:
 - Her yay / eclips / halka star map KALIN oraninda: kalinlik = cap x KAL_ORAN (motor cember.json kalinlik x 2,0 / (2 R) = %0,67);
   buyuk yay (Y2) oran kendi capina. Y1 / Y3 / Y6 / Y5 yayi = ozgun eclips (motor 'cember' alfasi, uclari ozgun), KALIN, olcekli.
   Y2 buyuk yay, Y4 / Y7 tam halka, Y7 yan yaylar: analitik daire bandi (uclar kalinlik sivrilmesiyle), ayni oran.
 - Altin yol: ay_takvim altin_ogeler (Motor.oge_katman + renk_uyum) + boya; sonra main doku_esle (ozgun sembol L* dagilimi + ton);
   j kapisi (main siparis_kapi :286-307) her panelde oge basina SON JPEG'den. Bilinen FAIL: ayni panelin doku eslemesiz hali.
   Yan panelde (sembol yok) olcu ana seridiyle (doku_kapi.kapi_j_serit; sembol panel olceginde, poster boyu ANA_H).
 - Burc isaretleri: --isaret-dizin <BURC>.png (S4 duzeltilmis dosyalari). Sonsuz: motor logo (ay_takvim logo_kaynak). Yazi: Cinzel 500
   punto 405 x s, motor 'yazi' yolu. Yildizlar: olculemez boyut -> KREM (Merkez 18 Ara; set2_v3 ile ayni).
Cikti: <cikti>/panel/<Y>_<bos|yazili>_<sol|orta|sag>.jpg + OLCUM_SET3_V2.json; pano: set3_v2.py --pano (duvar kare + KARSILASTIRMA).
Kullanim: python set3_v2.py --isaret-dizin DIR [--yerlesim Y1,Y2] [--yazi bos,yazili] | --isaret-motor (kuru) | --pano"""
import argparse, json, math, os, sys, time
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont

KOD = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, KOD)
import ortak  # noqa: E402
import yol  # noqa: E402
import set3_deneme as S3  # noqa: E402
import set2_v3_bolunmus as B2  # noqa: E402  (alfa_oge, isaret_alfa, a8, MD, KREM; ust duzey hafif)
AT, EC, DK, DE = B2.AT, B2.EC, B2.DK, B2.DE

Image.MAX_IMAGE_PIXELS = None
MD, ONB = B2.MD, B2.ONB
CARPAN = 2.0
_C = json.loads(open(os.path.join(MD, 'cember.json')).read())['cember']
KAL_ORAN = _C['kalinlik'] * CARPAN / (2.0 * _C['R'])        # ~0,006725 (yildiz_v3 KALIN ile ayni)
PADC = 24                                                     # boya tuvali payi (kesik kenarda ic golge izi tuval disinda kalir)
K_TAVAN = 45e6                                                # k kat cizim piksel tavani (bellek); asilirsa k dusurulur, rapora yazilir
INCE = {'yay'}                                                # main: cember -> ince_orani 4,5
CIK0 = os.path.join(ortak.KOK, 'deneme18_v2')


# ---------------------------------------------------------------- zemin
def zemin_krem():
    """set3_deneme zemin_yaysiz (altin tonlu yildizlar) -> yildizlar KREM (set2_v3.zemin_panel ile ayni donusum), serit serit."""
    Z = np.array(Image.open(S3.ZEMIN_YAYSIZ).convert('RGB'))
    kre = cv2.cvtColor(np.float32([[B2.KREM]]) / 255.0, cv2.COLOR_RGB2Lab)[0, 0]
    for y0 in range(0, Z.shape[0], 512):
        z = Z[y0:y0 + 512].astype(np.float32)
        w = np.clip((z[..., 0] - z[..., 2] - 10) / 60, 0, 1)
        if not (w > 0).any():
            continue
        L = cv2.cvtColor(z / 255.0, cv2.COLOR_RGB2Lab)
        L[..., 1] += (kre[1] - L[..., 1]) * w
        L[..., 2] += (kre[2] - L[..., 2]) * w
        r = cv2.cvtColor(L, cv2.COLOR_Lab2RGB) * 255.0
        Z[y0:y0 + 512] = np.clip(np.rint(np.where(w[..., None] > 0, r, z)), 0, 255).astype(np.uint8)
    return Z


# ---------------------------------------------------------------- oge kurucular (tuval px; tuval = panel + PADC pay)
def k_sec(s, alan):
    k = max(1, int(math.ceil(1.0 / s - 1e-9)))
    while k > 1 and alan * k * k > K_TAVAN:
        k -= 1
    return k


def kirp(o, Wc, Hc):
    """ogeyi payli tuvalin [-PADC, W+PADC) araligina kirp (A ve k kat kaynak birlikte). Bos kalirsa None."""
    A, k = o['A'], o['k']
    x0, y0 = max(o['x'], -PADC), max(o['y'], -PADC)
    x1, y1 = min(o['x'] + A.shape[1], Wc + PADC), min(o['y'] + A.shape[0], Hc + PADC)
    if x1 <= x0 or y1 <= y0:
        return None
    cx0, cy0 = x0 - o['x'], y0 - o['y']
    o = dict(o)
    o['A'] = np.ascontiguousarray(A[cy0:cy0 + (y1 - y0), cx0:cx0 + (x1 - x0)])
    o['kaynak'] = np.ascontiguousarray(o['kaynak'][cy0 * k:(cy0 + y1 - y0) * k, cx0 * k:(cx0 + x1 - x0) * k])
    o['x'], o['y'] = x0, y0
    return o


def eclips_yay(ad, cx_u, cy_u, R_u, s):
    """ozgun eclips (motor 'cember', uclar ozgun) KALIN; merkez cizgisi yaricapi R_u (u)."""
    R_ufuk = (_C['R'] - _C['kalinlik'] * CARPAN / 2.0) * (R_u * s / _C['R'])
    o, b = EC.eclips_oge(MD, CARPAN, cx_u * s, cy_u * s, R_ufuk)
    o['ad'] = ad
    return o, dict(tur='ozgun eclips', **b)


YAY_IZ_DUZELT = False                                         # True: acik yayin sivri ucundan sonra cember boyunca kalan kil iz cizilmez


def daire_yay(ad, cx_u, cy_u, R_u, a0, a1, uc, s, Wc, Hc, kal_R=None):
    """analitik daire bandi: kalinlik KAL_ORAN x 2R; acik yayda uclarda 'uc' derece boyunca kalinlik sivrilir. k kat alfa serit serit (uint8)."""
    kal = KAL_ORAN * 2.0 * (kal_R or R_u) * s                 # kal_R: kalinlik baska yayla esit (Y7 v3: ortadaki eclips)
    cx, cy, R = cx_u * s, cy_u * s, R_u * s
    ro = R + kal / 2 + 2
    x0, x1 = max(-PADC, int(math.floor(cx - ro))), min(Wc + PADC, int(math.ceil(cx + ro)))
    y0, y1 = max(-PADC, int(math.floor(cy - ro))), min(Hc + PADC, int(math.ceil(cy + ro)))
    if x1 <= x0 or y1 <= y0:
        return None, None
    w1, h1 = x1 - x0, y1 - y0
    k = k_sec(s, w1 * h1)
    tam = (a0 == 0 and a1 == 360)
    span = (a1 - a0) % 360 or 360
    a_k = np.zeros((h1 * k, w1 * k), np.uint8)
    xs = (np.arange(w1 * k, dtype=np.float32) + 0.5) / k + x0 - cx
    for r0 in range(0, h1 * k, 256):
        ys = (np.arange(r0, min(h1 * k, r0 + 256), dtype=np.float32) + 0.5) / k + y0 - cy
        if (np.abs(ys).min() > ro):
            continue
        r = np.hypot(xs[None, :], ys[:, None])
        yar = np.full_like(r, kal / 2)
        if not tam:
            ang = (np.degrees(np.arctan2(ys[:, None], xs[None, :])) - a0) % 360
            f = np.clip(np.minimum(ang, span - ang) / uc, 0, 1) * (ang <= span)
            yar = yar * f
        if YAY_IZ_DUZELT and not tam:                       # U2b 19 Ara: yar=0 olan yerde de 0,5 alfa kalan kil cizgi izi kaldirilir
            a = np.clip(np.minimum((yar - np.abs(r - R)) * k + 0.5, 2.0 * yar * k), 0, 1)
        else:
            a = np.clip((yar - np.abs(r - R)) * k + 0.5, 0, 1)
        a_k[r0:r0 + a.shape[0]] = np.clip(np.rint(a * 255), 0, 255).astype(np.uint8)
    A = cv2.resize(a_k, (w1, h1), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0
    o = dict(ad=ad, motor_ad='cember', kaynak=a_k, k=k, A=A, x=x0, y=y0)
    return o, dict(tur='analitik daire', R_u=R_u, kalinlik_px=round(kal, 2), kalinlik_cap_orani=round(KAL_ORAN, 6), k=k,
                   aci=[a0, a1] if not tam else 'tam')


def yazi_oge(ad, metin, cx_u, cy_u, s, kat=1.0):
    k = max(1, int(math.ceil(1.0 / s - 1e-9)))
    F = ImageFont.truetype(S3.FONT, max(8, int(round(S3.PUNTO * kat * s * k))))
    F.set_variation_by_axes([S3.WGHT])
    bb = F.getbbox(metin)
    pad = 6 * k
    im = Image.new('L', (bb[2] - bb[0] + 2 * pad, bb[3] - bb[1] + 2 * pad), 0)
    ImageDraw.Draw(im).text((pad - bb[0], pad - bb[1]), metin, font=F, fill=255)
    a = np.asarray(im).astype(np.float32) / 255.0
    ys, _ = np.nonzero(a > 0.5)
    o = B2.alfa_oge(ad, 'yazi', a, (ys.max() + 1 - ys.min()) / k, cx_u * s, cy_u * s, k)     # olcek 1/k: yeniden ornekleme yok
    return o


SONSUZ_GEN_U = 631.0                                          # posterdeki magaza sonsuzu cekirdek genisligi (set3_deneme SONSUZ_KUTU notu)


SONSUZ_KAL = 0.0                                              # kalinlastirma (Merkez 18 Ara): cizgi yari kalinliginin bu orani kadar genisletme


def sonsuz_kalinlastir(a01, oran):
    """Ince oge kurali: kapi gevsetilmez, oge kalinlastirilir. Gri tonlu genisletme (kenar yumusakligi korunur);
    yaricap = oran x cizgi yari kalinligi (alfa > 0,5 uzaklik donusumu en buyugu)."""
    if oran <= 0:
        return a01
    d = cv2.distanceTransform((a01 > 0.5).astype(np.uint8), cv2.DIST_L2, 5)
    r = max(1, int(round(oran * float(d.max()))))
    ker = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))
    pad = r + 2
    a = np.pad(a01, pad)
    return cv2.dilate(a, ker)


def sonsuz_oge(ad, a01, cx_u, cy_u, s):
    ys, xs = np.nonzero(a01 > 0.5)
    h_u = SONSUZ_GEN_U * (ys.max() + 1 - ys.min()) / float(xs.max() + 1 - xs.min())
    return B2.alfa_oge(ad, 'sonsuz', a01, h_u * s, cx_u * s, cy_u * s, max(1, int(math.ceil(1.0 / s - 1e-9))))


# ---------------------------------------------------------------- panel (set3_deneme.Panel arayuzu; ogeler toplanir, boyama bitir'de)
class Panel2:
    ZEMIN = None
    KAYNAK = {}
    MT = None
    HR = None

    def __init__(self, zemin, W, H, yc=4800):
        self.W, self.H, self.s = W, H, W / 7200
        rh = 7200 * H / W
        self.ya = int(round(yc - rh / 2))
        bol = Panel2.ZEMIN[self.ya:self.ya + int(round(rh))]
        self.img = cv2.resize(bol, (W, H), interpolation=cv2.INTER_AREA)
        self.is_ = []                                             # (tur, arguman)
        self.sem = None

    def rgba(self, rgba_img, cx, cy, h_u, ad):
        if ad == 'cift':
            k = rgba_img
            olc = h_u * self.s / k.size[1]
            r = k.resize((max(1, round(k.size[0] * olc)), max(1, round(k.size[1] * olc))), Image.LANCZOS)
            X, Y = cx * self.s, cy * self.s
            self.sem = (r, int(round(X - r.size[0] / 2)), int(round(Y - r.size[1] / 2)))
        else:
            self.is_.append(('isaret', (ad, cx, cy, h_u)))

    def yazi(self, metin, cx, cy, kat=1.0):
        self.is_.append(('yazi', (metin, cx, cy, kat)))
        return 0

    def sonsuz(self, cx, cy):
        self.is_.append(('sonsuz', (cx, cy)))

    def yay(self, cx, cy, R, a0=0, a1=360, uc=14, kal_R=None):
        self.is_.append(('yay', (cx, cy, R, a0, a1, uc, kal_R)))

    # ---- uretim
    def ogeler(self):
        s, ogs, bil = self.s, [], {}
        self.yap = []
        sayac = {}
        for tur, ar in self.is_:
            sayac[tur] = sayac.get(tur, 0) + 1
            ad = tur if sayac[tur] == 1 else f'{tur}{sayac[tur]}'
            if tur == 'yay':
                cx, cy, R, a0, a1, uc = ar[:6]
                kal_R = ar[6] if len(ar) > 6 else None
                if (a0, a1) in ((137.5, 402.5), (140, 400)):     # posterdeki eclips acikligi -> ozgun eclips alfasi
                    o, b = eclips_yay(ad, cx, cy, R, s)
                else:
                    o, b = daire_yay(ad, cx, cy, R, a0, a1, uc, s, self.W, self.H, kal_R)
            elif tur == 'isaret' and Panel2.KAYNAK.get('_dizin'):      # S4 RGBA: oldugu gibi yapistirilir (set2_v3 ile ayni)
                b_, cx, cy, h_u = ar
                o = B2.isaret_rgba(Panel2.KAYNAK['_dizin'], b_, h_u * s, cx * s, cy * s, ad)
                self.yap.append(o)
                bil[ad] = dict(burc=b_, h_u=h_u, kaynak='S4 ' + o['kaynak'] + ' (RGBA yapistirma)', olcek=o['olcek'])
                continue
            elif tur == 'isaret':
                b_, cx, cy, h_u = ar
                o = B2.alfa_oge(ad, 'kucuk1' if b_ == S3.B1 else 'kucuk2', Panel2.KAYNAK[b_], h_u * s, cx * s, cy * s,
                                max(1, int(math.ceil(1.0 / s - 1e-9))))
                b = dict(burc=b_, h_u=h_u, kaynak=Panel2.KAYNAK['_ad'][b_], k=o['k'])
            elif tur == 'yazi':
                kat = ar[3] if len(ar) > 3 else 1.0
                o = yazi_oge(ad, ar[0], ar[1], ar[2], s, kat)
                b = dict(metin=ar[0], punto_px=round(S3.PUNTO * kat * s, 1), k=o['k'])
            else:
                o = sonsuz_oge(ad, Panel2.KAYNAK['_sonsuz'], ar[0], ar[1], s)
                b = dict(gen_u=SONSUZ_GEN_U, k=o['k'])
            if o is None:
                continue
            o = kirp(o, self.W, self.H)
            if o is None:
                continue
            ogs.append(o)
            bil[ad] = b
        return ogs, bil

    def bitir(self):
        s = self.s
        mt, hr = Panel2.MT, Panel2.HR
        # referans sembol: bu paneldeki cift sembolu; yoksa poster boyu (ANA_H) panel olceginde (serit olcusu)
        if self.sem is not None:
            ref = self.sem[0]
        else:
            olc = S3.ANA_H * s / S3.ANA_K.size[1]
            ref = S3.ANA_K.resize((max(1, round(S3.ANA_K.size[0] * olc)), max(1, round(S3.ANA_K.size[1] * olc))), Image.LANCZOS)
        r_np = np.asarray(ref).astype(np.float32)
        r_rgb, r_a = r_np[..., :3], r_np[..., 3] / 255.0
        Lana = np.median(EC.lab(r_rgb[r_a >= 0.9]), 0)
        D_ana = AT.yari_kal(r_a)
        T = DE.ana_tablo(r_rgb.copy(), {'ana': B2.a8(r_a)}, {'ana': (0, 0)})
        ogs, bil = self.ogeler()
        boya_l = AT.altin_ogeler(mt, ogs, hr['har'], hr['qa_goz'], Lana, D_ana)
        for o in ogs:
            o.pop('kaynak', None)
        for b_ in boya_l:                                       # payli tuval koordinati
            b_['x'] += PADC; b_['y'] += PADC
        taban = cv2.copyMakeBorder(self.img, PADC, PADC, PADC, PADC, cv2.BORDER_REFLECT_101)
        z, K = {}, {}
        for o in ogs + self.yap:                                # olcu maskesi: yalniz panel ici (pay bolgesi baskiya girmez)
            A_, x_, y_ = o['A'], o['x'], o['y']
            c0, r0 = max(0, -x_), max(0, -y_)
            c1, r1 = min(A_.shape[1], self.W - x_), min(A_.shape[0], self.H - y_)
            if c1 <= c0 or r1 <= r0:
                continue
            z[o['ad']] = B2.a8(A_[r0:r1, c0:c1]); K[o['ad']] = (x_ + c0, y_ + r0)
        adlar = [o['ad'] for o in ogs + self.yap if o['ad'] in z]
        ince = {a for a in adlar if a.startswith('yay')}

        def bindir(esle):
            tv = AT.boya(taban, boya_l)[PADC:PADC + self.H, PADC:PADC + self.W]
            ti = Image.fromarray(np.ascontiguousarray(tv))
            zz, KK = dict(z), dict(K)
            if self.sem is not None:
                r, sx, sy = self.sem
                ti.paste(r, (sx, sy), r)
            for o in self.yap:
                ti.paste(o['img'], (o['x'], o['y']), o['img'])
            if self.sem is not None:
                zz['ana'] = B2.a8(np.asarray(r)[..., 3] / 255.0); KK['ana'] = (sx, sy)
            P = np.asarray(ti.convert('RGB')).astype(np.float32)
            rap = DK.doku_esle(P, z, K, adlar, T) if esle else {}
            return np.clip(np.rint(P), 0, 255).astype(np.uint8), rap, zz, KK

        def kapi(U, zz, KK):
            Q = DK.jpeg_geri(U)
            if 'ana' in zz:
                return DK.kapi_j(Q, zz, KK, adlar, ince)
            return DK.kapi_j_serit(Q, zz, KK, adlar, r_rgb, B2.a8(r_a), ince)

        U0, _, zz, KK = bindir(False)
        j0 = kapi(U0, zz, KK)
        del U0
        U, rap, zz, KK = bindir(True)
        j = kapi(U, zz, KK)
        return U, dict(ogeler=bil, doku_esleme=rap, j=j, j_doku_eslemesiz_bilinen_fail=j0,
                       ref_sembol='panel' if self.sem is not None else 'serit ANA_H')


class Panel2Yatay(Panel2):
    def __init__(self, zemin, W, H):
        super().__init__(zemin, W, H, yc=4400)


# ---------------------------------------------------------------- calistir
def kur(isaret_dizin):
    t = time.time()
    Panel2.ZEMIN = zemin_krem()
    Panel2.MT = AT.Motor(MD)
    Panel2.HR = Panel2.MT.harita_kur(yol.cift(), ONB)
    Panel2.KAYNAK = {'_ad': {}, '_dizin': isaret_dizin}
    if not isaret_dizin:
        for b in (S3.B1, S3.B2):
            Panel2.KAYNAK[b], Panel2.KAYNAK['_ad'][b] = B2.isaret_alfa(None, Panel2.MT, b)
    lg = AT.logo_kaynak(Panel2.MT, _C, _C['cy'])
    Panel2.KAYNAK['_sonsuz'] = sonsuz_kalinlastir(lg['alfa'].astype(np.float32) / 255.0, SONSUZ_KAL)
    S3.Panel, S3.PanelYatay = Panel2, Panel2Yatay                # set3_deneme yerlesim fonksiyonlari bu siniflari kurar
    S3.ISARET = {b: (b, None) for b in (S3.B1, S3.B2)}           # rgba(ISARET[b][0], ...) -> burc adi
    print('kurulum', round(time.time() - t), 'sn', flush=True)


def tanimlar():
    Z = Panel2.ZEMIN
    W, H = S3.POSTER_TG['11x14']
    W8, H8 = S3.POSTER_TG['8x10']
    return {
        'Y1': lambda y: S3.Y1(Z, W, H, y), 'Y2': lambda y: S3.Y2(Z, W, H, y),
        'Y3': lambda y: [S3.Y1(Z, W8, H8, y)[0], S3.Y1(Z, W, H, y)[1], S3.Y1(Z, W8, H8, y)[2]],
        'Y4': lambda y: S3.Y4(Z, W, H, y), 'Y5': lambda y: S3.Y5(Z, y), 'Y6': lambda y: S3.Y6(Z, W, H, y), 'Y7': lambda y: S3.Y7(Z, W, H, y)}


def main():
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument('--isaret-dizin')
    g.add_argument('--isaret-motor', action='store_true')
    g.add_argument('--pano', action='store_true')
    ap.add_argument('--yerlesim', default='Y1,Y2,Y3,Y4,Y5,Y6,Y7')
    ap.add_argument('--yazi', default='bos,yazili')
    ap.add_argument('--cikti', default=CIK0)
    ap.add_argument('--yazi-wght', type=int, default=None, help='Cinzel agirligi (kalinlastirma; varsayilan S3.WGHT 500)')
    ap.add_argument('--sonsuz-kal', type=float, default=0.0, help='sonsuz cizgi kalinlastirma orani (yari kalinlik x oran)')
    a = ap.parse_args()
    global SONSUZ_KAL
    SONSUZ_KAL = a.sonsuz_kal
    if a.yazi_wght:
        S3.WGHT = a.yazi_wght
    cik = a.cikti
    os.makedirs(os.path.join(cik, 'panel'), exist_ok=True)
    if a.pano:
        return pano(cik)
    t0 = time.time()
    kur(a.isaret_dizin)
    tn = tanimlar()
    jy = os.path.join(cik, 'OLCUM_SET3_V2.json')
    KAYIT = json.load(open(jy, encoding='utf-8')) if os.path.exists(jy) else {}
    KAYIT['_tanim'] = dict(karar='KARARLAR_20261218_68', KAL_ORAN=round(KAL_ORAN, 6), carpan=CARPAN, yildiz='KREM (olculemez boyut)',
                           yazi_wght=S3.WGHT, sonsuz_kal=SONSUZ_KAL)
    sec = a.yerlesim.split(',')
    vary = a.yazi.split(',')
    top, n = len(sec) * len(vary) * 3, 0
    PASS = True
    for k in sec:
        for ek in vary:
            ps = tn[k](ek == 'yazili')
            for rol, p in zip(('sol', 'orta', 'sag'), ps):
                U, bilgi = p.bitir()
                yol = os.path.join(cik, 'panel', f'{k}_{ek}_{rol}.jpg')
                ortak.kaydet_jpg(U, yol)
                bilgi['kayit_fark_max'] = float(np.abs(np.asarray(Image.open(yol).convert('RGB')).astype(np.float32) - DK.jpeg_geri(U)).max())
                bilgi['boyut'] = [p.W, p.H]
                KAYIT[f'{k}_{ek}_{rol}'] = bilgi
                ok = bool(bilgi['j']['PASS']) and bilgi['kayit_fark_max'] <= 0.5
                PASS = PASS and ok
                n += 1
                gec = time.time() - t0
                print(f"{k} {ek} {rol}: j {'PASS' if ok else 'FAIL'} "
                      f"{ {a_: v.get('PASS') for a_, v in bilgi['j']['ogeler'].items()} } eslemesiz {'PASS' if bilgi['j_doku_eslemesiz_bilinen_fail']['PASS'] else 'FAIL'}"
                      f" | {n}/{top} {gec:.0f} sn, kalan ~{gec / n * (top - n):.0f} sn", flush=True)
                del U
                json.dump(KAYIT, open(jy, 'w', encoding='utf-8'), indent=1, ensure_ascii=False, default=float)
            del ps
    print('SONUC', 'PASS' if PASS else 'FAIL', round(time.time() - t0), 'sn')
    return 0 if PASS else 1


def pano(cik):
    """set3_pano ile ayni duzen: yerlesim basina tam kare duvar (Y?_<ek>.jpg) + KARSILASTIRMA.jpg (yedi yerlesim, sol bos / sag yazili)."""
    import set3_pano as PN
    from PIL import ImageDraw as D_, ImageFont as F_
    ft = F_.truetype(yol.etiket_font(), 34)
    ft2 = F_.truetype(yol.etiket_font(False), 26)
    Tt = 640
    satirlar = []
    for k, boy in PN.BOY.items():
        dikey = k == 'Y5'
        hucre = []
        for ek in ('bos', 'yazili'):
            yollar = [os.path.join(cik, 'panel', f'{k}_{ek}_{r}.jpg') for r in ('sol', 'orta', 'sag')]
            if not all(os.path.exists(y) for y in yollar):
                hucre += [np.full((Tt, Tt, 3), 255, np.uint8)] * 2
                continue
            ims = [np.asarray(Image.open(y).convert('RGB')) for y in yollar]
            pin = [(im, b[0], b[1]) for im, b in zip(ims, boy)]
            dv = PN.duvar_kare(pin, dikey)
            dz = PN.duz(pin, dikey)
            Image.fromarray(dv).save(os.path.join(cik, f'{k}_{ek}.jpg'), quality=92)
            Image.fromarray(dz).save(os.path.join(cik, f'{k}_{ek}_duz.jpg'), quality=92)
            hucre += [PN.sigdir(dv, Tt, Tt), PN.sigdir(dz, Tt, Tt)]
        row = np.full((Tt + 60, 4 * Tt + 3 * 16, 3), 255, np.uint8)
        for i, h in enumerate(hucre):
            row[60:, i * (Tt + 16):i * (Tt + 16) + Tt] = h
        im = Image.fromarray(row); d = D_.Draw(im)
        d.text((8, 10), f'{k}  {PN.ACIK[k].replace(" (oneri)", "")}', font=ft, fill=(20, 20, 20))   # oneri yok (Merkez kurali)
        d.text((2 * (Tt + 16) + 8, 16), 'sag yari: yazili', font=ft2, fill=(90, 90, 90))
        satirlar.append(np.asarray(im))
    pn = np.vstack([np.vstack([r, np.full((24, r.shape[1], 3), 255, np.uint8)]) for r in satirlar])
    Image.fromarray(pn).save(os.path.join(cik, 'KARSILASTIRMA.jpg'), quality=90)
    print('pano', pn.shape)
    return 0


if __name__ == '__main__':
    sys.exit(main())
