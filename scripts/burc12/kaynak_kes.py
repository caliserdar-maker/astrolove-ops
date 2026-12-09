"""burc12 kaynak (Merkez 7 Ara, KARARLAR_20261206_248 ve _249): yuksek cozunurluklu YENI ALTIN kaynaklar, yalniz runner'da.

1) TEK BURC ISARETI: onayli tam posterlerden (Drive ASTROLOVE/POSTER78_CHATGPT_7200x10800_20261008/<CIFT>_7200x10800.jpg)
   12 kucuk burc isareti kodla kesilir. Konum SABIT VARSAYILMAZ, her posterde olculur:
     a) poster 2000x3000'e kucultulur (INTER_AREA), sosyal/pin_v6/pin_uret.py PosterR ile isaret kutusu bulunur (sign_a / sign_b,
        katman.py ve galeri_yeni_altin ile ayni ayristirma);
     b) kutu tam cozunurluge olceklenir, %25 pay ile genisletilir; tam cozunurlukte altin cekirdek (R - B > 40) bilesenlerinin
        birlesik kutusu = isaret kutusu (pay 36 px = 2000 olcekteki 10 px);
     c) RGBA katman lib.Poster.layer ile ayni formul: zemin = altin genisletilip inpaint (kucuk olcekte), alfa = clip((R - zeminR - 4) / 40),
        renk = (goruntu - (1 - a) * zemin) / a. Yalniz genisletme cekirdegi olcege gore (9 px -> 31 px).
   Dogrulama (ayni ciftin POSTER2000 posterine karsi): KAPI IoU = 7200 poster BOX ile 2000'e kucultulur, isaret kutusu (+10 px) ham
   pikselleri ile POSTER2000 isaret kutusu ham pikselleri ayni maskeyle (R - B > 40), kutu merkezi hizali +-3 px aramada; dE2000 = tam
   katmanin kucultulmus hali ile POSTER2000 PosterR.layer isaretinin altin cekirdek medyan Lab farki.
   CIKTI KATMANI kapilari (PR #104 inceleme, 7 Ara): katman IoU = cikti katmani 2000'e kucultulur (premultiplied), altin maskesi
   (alfa > 127 ve R - B > 40) POSTER2000 PosterR.layer maskesiyle (hizali +-3 px); kutu = cikti boyutu x S ile POSTER2000 PosterR
   isaret kutusu (+2 x 10 px pay; ref_isaret'ten, 7200'un kucultulmusunden DEGIL) arasindaki goreli fark; kenar = cikti katmaninin
   dis 10 px seridinde alfa ortalamasi (zemin saydam olmali); altin payi = alfa > 127 kutusunun cikti kenarina en kucuk uzakligi
   (isaret kesilmis mi); fazla leke = bolgesel karsilastirma: cikti alfasi POSTER2000 katman alfasini asan en buyuk bilesen
   (ic zemin, leke, fazla parca); renk orani = ayni hizalamada ortak opak altin cekirdekte piksel dE2000 > RENK_DE orani (isaretin
   bir bolumundeki renk hatasi; dE2000 kapisi medyan oldugu icin bunu gormez).
   Esik gerekceleri ESIK_* satirlarinda. Kapilarin hepsi GECTI degilse isaret tek_isaret_DUR/ altina yazilir (tek_isaret/ yalniz GECTI).
2) CANCER_LIBRA_ana.png (Drive ASTROLOVE/ANA_SEMBOL78_KATMAN_20261008): kayipsiz yeniden kodlama, 10 MB alti (Drive baglayicisi siniri).
   Kaynak sha256 --manifest_sha ile AYNI olmali (bos sha = DUR); kaynak kipi RGBA degilse DUR (8 bit RGBA'ya indirgeme esit sayilmaz).
   Adaylar: lossless WebP (exact) ve optimize PNG; cozulup kaynakla piksel piksel (RGBA) esitlik dogrulanir; esit olmayan ya da
   10 MB ustu aday yazilmaz.
Cikti (--cikti): tek_isaret/<BURC>.png (yalniz GECTI; DUR olan tek_isaret_DUR/<BURC>.png), ana/CANCER_LIBRA_ana.<webp|png>, OLCUM.json, OLCUM.md. Gorsel/icerik log'a basilmaz;
log'a yalniz sayi ve durum.
Kullanim: python kaynak_kes.py --p7200 DIR --p2000 DIR --ana CANCER_LIBRA_ana.png --manifest_sha SHA --cikti DIR
Cikis kodu: 0 = tum kapilar gecti; 3 = en az bir kapi DUR (cikti yine yazilir, OLCUM.md'de DUR satiri).
"""
import argparse, hashlib, io, json, os, sys, tempfile
import numpy as np, cv2
from PIL import Image

Image.MAX_IMAGE_PIXELS = None
KOK = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(KOK, 'sosyal', 'pin_v6'))

S = 2000 / 7200
SINIR = 10 * 1000 * 1000          # Drive baglayicisi "10 MB" (ondalik, guvenli taraf)
ESIK_IOU, ESIK_DE = 0.90, 2.0
# ESIK DAYANAGI (PR #104 kapi duzeltmesi, 9 Ara olcumu; betik inc_tmp/pr104_duzelt/olc2.py + varyant.py, log olc2_gercek.log,
# olc2_sahte.log, varyant.log). Veri: 12 burc (gercek POSTER2000, 7200 yerine 3,6x LANCZOS buyutmesi = "sahte") + GERCEK 7200
# CANCER_LIBRA (Drive, sha256 ead52a56...; CANCER ve LIBRA). Kusurlar inceleme v2 ORTA-1: ic %50 zemin, ortaya 80 px leke,
# soldan %8 kirpik, 3 px asinma / kalinlasma. Her kapi: bilinen PASS (14 temiz cikti) ve bilinen FAIL (kusurlu cikti).
# katman IoU: temiz 0,9065 (GEMINI sahte) - 0,9514 (sahte), gercek 0,9543 / 0,9586. Kusur: asinma <= 0,8614, kalinlasma <= 0,8334,
#   sentetik bagimsiz cizim 0,878. 0,89 tum temizlerin altinda (en dar pay GEMINI sahte 0,0165; gercek 7200'de pay 0,064).
#   Eski 0,85 asinmayi (LIBRA 0,860, SCORPIO 0,861) geciriyordu.
ESIK_IOU_K = 0.89
# kutu: cikti px x S ile POSTER2000 PosterR kutusu (+20) farki; temiz 0,0004-0,0071 (en cok GEMINI, POSTER2000 kutusu 7200'un
#   kucultmesinden 2 px genis), gercek 0,0015 / 0,0043. Kirpik %8: 0,0746-0,0854. 0,02 = en kotu temizin ~2,8 kati, 2000 olcekte
#   ~4 px; kirpigin dortte biri. (Eski 0,10 kirpigi geciriyordu.)
ESIK_KUTU = 0.02
# kenar: dis 10 px seritte alfa ortalamasi (0-255); temiz sahte 0,00, gercek 7200 0,11 / 0,13 (JPEG gurultusu). Kirpik 0,97-17,3;
#   opak zemin 255. 1,0 = gercek temizin ~8 kati. Kirpigin bir kismi 1,0 altinda kalir (PISCES 0,97): onu altin payi keser.
KENAR, ESIK_KENAR = 10, 1.0
# altin payi: alfa > 127 kutusu ile cikti kenari arasindaki en kucuk px (tam olcek; tasarim PAD = 36). Temiz 30 (PISCES) - 35,
#   gercek 35 / 35; kalinlasma 3 px 27-32; kirpik %8: 14/14 isarette 0. 24 = en kotu temizden 6 px asagi, kirpigi keser.
ESIK_PAY = 24
# fazla alfa lekesi: (cikti alfa - POSTER2000 katman alfa) > 32, 2x2 acma, en buyuk bilesen (2000 olcek px). Temiz: 14/14 cikti 0.
#   Ic %50 zemin 17866-31740; 80 px leke 14 (ARIES: leke cogunlukla zaten altin olan govdenin ustune duser, yalniz 1-3 px yarigi
#   doldurur) - 531. 8 px ~ 7200'de 10x10 px. 64 esik / 3x3 acma (ilk deneme) ARIES lekesini 0 olcuyordu; 32/2x2 temizde yine 0.
#   Eksik yon olculmez (fark_leke docstring'i).
FARK_ALFA, ACMA, ESIK_LEKE = 32, 2, 8
# renk orani (inceleme v3 ORTA-1: dE2000 medyani isaretin yarisindan azindaki renk hatasini gormez): ortak opak altin cekirdekte
#   (1 px asindirilmis) piksel dE2000 > 15 olan piksel orani. Olcum Actions 48407434856 ve 48409708913 (olcum/olc_gercek.py, 12 burc
#   GERCEK 7200; tablolar olcum/olc_gercek_*.md): temiz dE>15 orani 0,0000-0,0023 (en cok SCORPIO; p99 4,3-11,0; dE>10 en cok 0,0139).
#   Kusur, isaret ALANININ %10 / %25 / %40'i renk: yesil (150,200,40) 0,0558-0,1146 / 0,2026-0,2934 / 0,3797-0,4601; koyu kahve
#   (110,70,20) 0,0322-0,1131 / 0,1052-0,2833 / 0,2601-0,4485 -> 72/72 DUR. 0,02 = en kotu temizin ~9 kati, en zayif kusurun
#   (kahve %10, 0,0322) 1,6'da biri; ilk deneme 0,03 kahve %10'da 0,0022 pay birakiyordu (sikilastirma). Bilinen acik: icte alfa 30
#   sis 12/12 GECER (inceleme v3 DUSUK-3; olc_gercek sis_alfa30).
RENK_DE, ESIK_RENK = 15.0, 0.02
PAD = 36                           # kesit payi (2000 olcekte 10 px = 36 px)
KAYMA = 3
# burc -> (cift, taraf): Cancer'in 12 ciftinden; sol isaret = cift adindaki ilk burc (siparis_uret.py:4)
ISARET = {'ARIES': ('ARIES_CANCER', 'a'), 'TAURUS': ('CANCER_TAURUS', 'b'), 'GEMINI': ('CANCER_GEMINI', 'b'),
          'CANCER': ('CANCER_LIBRA', 'a'), 'LEO': ('CANCER_LEO', 'b'), 'VIRGO': ('CANCER_VIRGO', 'b'),
          'LIBRA': ('CANCER_LIBRA', 'b'), 'SCORPIO': ('CANCER_SCORPIO', 'b'), 'SAGITTARIUS': ('CANCER_SAGITTARIUS', 'b'),
          'CAPRICORN': ('CANCER_CAPRICORN', 'b'), 'AQUARIUS': ('AQUARIUS_CANCER', 'a'), 'PISCES': ('CANCER_PISCES', 'b')}


def sha(b): return hashlib.sha256(b).hexdigest()


def sha_dosya(p):
    with open(p, 'rb') as f: return sha(f.read())


_PR = {}


def posterR(yol):
    """ayni poster (CANCER_LIBRA iki isaret) bir kez ayristirilir"""
    if yol not in _PR:
        import pin_uret as PU
        _PR[yol] = PU.PosterR(yol)
    return _PR[yol]




def katman_tam(img, gen=31):
    """lib.Poster.layer formulu, tek kesit uzerinde (img float32 RGB)."""
    R, B = img[..., 0], img[..., 2]
    core = ((R - B) > 40).astype(np.uint8)
    dil = cv2.dilate(core, np.ones((gen, gen), np.uint8))
    s = 0.25
    small = cv2.resize(img, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
    sm = cv2.resize(dil, (small.shape[1], small.shape[0]), interpolation=cv2.INTER_NEAREST)
    sm = cv2.dilate(sm, np.ones((3, 3), np.uint8))
    bgs = cv2.inpaint(np.clip(small, 0, 255).astype(np.uint8), sm, 6, cv2.INPAINT_TELEA)
    bg = cv2.resize(bgs.astype(np.float32), (img.shape[1], img.shape[0]), interpolation=cv2.INTER_CUBIC)
    a = np.clip((img[..., 0] - bg[..., 0] - 4.0) / 40.0, 0, 1)
    col = np.clip((img - (1 - a[..., None]) * bg) / np.maximum(a, 1e-3)[..., None], 0, 255)
    return np.dstack([col, a * 255]).astype(np.uint8)


def kucult_pm(rgba, s):
    a = rgba.astype(np.float32); al = a[..., 3:4] / 255
    pm = np.concatenate([a[..., :3] * al, a[..., 3:4]], -1)
    w, h = max(1, round(rgba.shape[1] * s)), max(1, round(rgba.shape[0] * s))
    r = cv2.resize(pm, (w, h), interpolation=cv2.INTER_AREA)
    al2 = np.clip(r[..., 3:4], 0, 255) / 255
    rgb = np.where(al2 > 1e-3, r[..., :3] / np.maximum(al2, 1e-3), 0)
    return np.clip(np.concatenate([rgb, r[..., 3:4]], -1), 0, 255).round().astype(np.uint8)


def lab(rgb):
    x = rgb.reshape(-1, 1, 3).astype(np.uint8)
    L = cv2.cvtColor(x, cv2.COLOR_RGB2Lab).reshape(-1, 3).astype(np.float64)
    return np.median(np.c_[L[:, 0] * 100 / 255, L[:, 1] - 128, L[:, 2] - 128], 0)


def de2000(l1, l2):
    L1, a1, b1 = l1; L2, a2, b2 = l2
    C1, C2 = np.hypot(a1, b1), np.hypot(a2, b2); Cm = (C1 + C2) / 2
    G = 0.5 * (1 - np.sqrt(Cm ** 7 / (Cm ** 7 + 25 ** 7)))
    a1p, a2p = (1 + G) * a1, (1 + G) * a2
    C1p, C2p = np.hypot(a1p, b1), np.hypot(a2p, b2)
    h1p, h2p = np.degrees(np.arctan2(b1, a1p)) % 360, np.degrees(np.arctan2(b2, a2p)) % 360
    dLp, dCp = L2 - L1, C2p - C1p
    dh = h2p - h1p
    if C1p * C2p == 0: dh = 0
    elif dh > 180: dh -= 360
    elif dh < -180: dh += 360
    dHp = 2 * np.sqrt(C1p * C2p) * np.sin(np.radians(dh / 2))
    Lm, Cmp = (L1 + L2) / 2, (C1p + C2p) / 2
    if C1p * C2p == 0: hm = h1p + h2p
    elif abs(h1p - h2p) <= 180: hm = (h1p + h2p) / 2
    else: hm = (h1p + h2p + 360) / 2 if h1p + h2p < 360 else (h1p + h2p - 360) / 2
    T = 1 - 0.17 * np.cos(np.radians(hm - 30)) + 0.24 * np.cos(np.radians(2 * hm)) + 0.32 * np.cos(np.radians(3 * hm + 6)) - 0.20 * np.cos(np.radians(4 * hm - 63))
    dth = 30 * np.exp(-((hm - 275) / 25) ** 2)
    RC = 2 * np.sqrt(Cmp ** 7 / (Cmp ** 7 + 25 ** 7))
    SL = 1 + 0.015 * (Lm - 50) ** 2 / np.sqrt(20 + (Lm - 50) ** 2); SC = 1 + 0.045 * Cmp; SH = 1 + 0.015 * Cmp * T
    RT = -np.sin(np.radians(2 * dth)) * RC
    return float(np.sqrt((dLp / SL) ** 2 + (dCp / SC) ** 2 + (dHp / SH) ** 2 + RT * (dCp / SC) * (dHp / SH)))


def altin(rgba):
    return (rgba[..., 3] > 127) & (rgba[..., 0].astype(int) - rgba[..., 2].astype(int) > 40)


def iou_hizali(m1, m2):
    """iki maske: kutu merkezleri hizalanir, sonra +-KAYMA px tam sayi kaydirmada en yuksek IoU (degistir.py +-6 px IoU arama emsali;
    kutu merkezleri 1 px yuvarlama farki ince cizgide IoU'yu belirgin dusurur)"""
    def kes(m):
        ys, xs = np.nonzero(m); return m[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    a, b = kes(m1), kes(m2)
    p = KAYMA + 2
    H, W = max(a.shape[0], b.shape[0]) + 2 * p, max(a.shape[1], b.shape[1]) + 2 * p
    def yer(m, dy=0, dx=0):
        t = np.zeros((H, W), bool); y0, x0 = (H - m.shape[0]) // 2 + dy, (W - m.shape[1]) // 2 + dx
        t[y0:y0 + m.shape[0], x0:x0 + m.shape[1]] = m; return t
    B = yer(b)
    en = 0.0
    for dy in range(-KAYMA, KAYMA + 1):
        for dx in range(-KAYMA, KAYMA + 1):
            A = yer(a, dy, dx)
            en = max(en, float((A & B).sum() / max(1, (A | B).sum())))
    return en


def isaret_kes(p7200, cift, taraf, tmp):
    im = Image.open(p7200).convert('RGB')
    W, H = im.size
    k = im.resize((round(W * S), round(H * S)), Image.BOX)
    kp = os.path.join(tmp, f'_k_{cift}.png'); k.save(kp)
    P = posterR(kp)
    c = P.sign_a if taraf == 'a' else P.sign_b
    _, x, y, w, h, _ = c
    f = W / k.size[0]
    px, py = 0.25 * w * f, 0.25 * h * f
    X0, Y0 = int(max(0, x * f - px)), int(max(0, y * f - py))
    X1, Y1 = int(min(W, (x + w) * f + px)), int(min(H, (y + h) * f + py))
    A = np.asarray(im, dtype=np.float32)
    bol = A[Y0:Y1, X0:X1]
    core = ((bol[..., 0] - bol[..., 2]) > 40).astype(np.uint8)
    n, lab_, st, _ = cv2.connectedComponentsWithStats(core, 8)
    buyuk = [i for i in range(1, n) if st[i, 4] > 50]
    if not buyuk:
        raise RuntimeError(f'{cift}: isaret bolgesinde altin yok')
    xs = [st[i, 0] for i in buyuk]; ys = [st[i, 1] for i in buyuk]
    xe = [st[i, 0] + st[i, 2] for i in buyuk]; ye = [st[i, 1] + st[i, 3] for i in buyuk]
    pad = PAD
    kx0, ky0 = max(0, X0 + min(xs) - pad), max(0, Y0 + min(ys) - pad)
    kx1, ky1 = min(W, X0 + max(xe) + pad), min(H, Y0 + max(ye) + pad)
    # inpaint icin cevre payi: kesitten genis bolgede zemin, sonra kesite kirp
    m = 120
    gx0, gy0, gx1, gy1 = max(0, kx0 - m), max(0, ky0 - m), min(W, kx1 + m), min(H, ky1 + m)
    L = katman_tam(A[gy0:gy1, gx0:gx1])[ky0 - gy0:ky1 - gy0, kx0 - gx0:kx1 - gx0]
    kutu2000 = [int(v) for v in (x, y, w, h)]
    k_rgb = np.asarray(k)[max(0, y - 10):y + h + 10, max(0, x - 10):x + w + 10]
    return L, k_rgb, dict(poster_px=[W, H], kutu_tam=[int(kx0), int(ky0), int(kx1 - kx0), int(ky1 - ky0)], kutu_2000=kutu2000,
                   k_kok=[int(max(0, x - 10)), int(max(0, y - 10))], olcek=k.size[0] / W,
                   merkez_tam=[round(float(kx0 + kx1) / 2, 1), round(float(ky0 + ky1) / 2, 1)])


def ref_isaret(p2000, taraf):
    """POSTER2000 isareti: (PosterR.layer RGBA, kutu + 10 px RGB kesiti, POSTER2000 isaret kutusu [x, y, w, h])"""
    P = posterR(p2000)
    c = P.sign_a if taraf == 'a' else P.sign_b
    _, x, y, w, h, _ = c
    rgb = P.img[max(0, y - 10):y + h + 10, max(0, x - 10):x + w + 10].astype(np.uint8)
    return np.asarray(P.layer(c, pad=10, only_label=False)), rgb, [int(x), int(y), int(w), int(h)]


def altin_rgb(rgb):
    """ham poster pikseli altin cekirdek (lib.Poster core ile ayni: R - B > 40)"""
    return (rgb[..., 0].astype(int) - rgb[..., 2].astype(int)) > 40


def _webp(kay):
    b = io.BytesIO(); Image.fromarray(kay, 'RGBA').save(b, 'WEBP', lossless=True, quality=100, method=6, exact=True); return b.getvalue()


def _png(kay):
    b = io.BytesIO(); Image.fromarray(kay, 'RGBA').save(b, 'PNG', optimize=True, compress_level=9); return b.getvalue()


KODLA = {'webp': _webp, 'png': _png}


def kapilar(o):
    """tek isaret kapilari (saf fonksiyon; sinir testi bunu dogrudan sinar).
    o: iou, iou_katman, dE2000, kutu_fark, kenar_alfa, altin_pay, fazla_leke, renk_oran (None = olculemedi -> DUR)"""
    d = o.get('dE2000')
    return dict(iou=o['iou'] >= ESIK_IOU, iou_katman=o['iou_katman'] >= ESIK_IOU_K, dE2000=d is not None and d <= ESIK_DE,
                kutu=o['kutu_fark'] <= ESIK_KUTU, kenar=o['kenar_alfa'] <= ESIK_KENAR, altin_pay=o['altin_pay'] >= ESIK_PAY,
                fazla_leke=o['fazla_leke'] <= ESIK_LEKE, renk=o.get('renk_oran') is not None and o['renk_oran'] <= ESIK_RENK)


def kutu_fark(L, ref_kutu):
    """cikti boyutu x S ile POSTER2000 PosterR isaret kutusu (+2 x 10 px) arasindaki goreli fark (referans 7200'un kendisi degil)"""
    _, _, w, h = ref_kutu
    return max(abs(L.shape[1] * S - (w + 20)) / (w + 20), abs(L.shape[0] * S - (h + 20)) / (h + 20))


def kenar_alfa(L):
    a = L[..., 3].astype(np.float64); n = KENAR
    return float(np.concatenate([a[:n].ravel(), a[-n:].ravel(), a[:, :n].ravel(), a[:, -n:].ravel()]).mean())


def altin_pay(L):
    """alfa > 127 piksellerinin kutusu ile cikti kenari arasindaki en kucuk uzaklik (tam olcek px; tasarimda ~PAD). Isaret
    kesilmisse 0'a iner (kenar alfa ortalamasi ince kirpikta kucuk kalir, bu dogrudan sinar)."""
    ys, xs = np.nonzero(L[..., 3] > 127)
    if not len(xs):
        return 0
    h, w = L.shape[:2]
    return int(min(xs.min(), ys.min(), w - 1 - xs.max(), h - 1 - ys.max()))


def _merkez(m, kok):
    ys, xs = np.nonzero(m)
    if not len(xs):
        return None
    return np.array([(xs.min() + xs.max()) / 2 + kok[0], (ys.min() + ys.max()) / 2 + kok[1]])


def fark_leke(k, k_yer, ref):
    """bolgesel karsilastirma: 2000 olcekli cikti katmani k, referans katmanin koordinatinda k_yer (x, y) konumuna yerlestirilir;
    +-KAYMA aramada altin IoU en yuksek kaydirmada (cikti alfa - referans alfa) > FARK_ALFA maskesi ACMA x ACMA acilir (kenar boyunca
    1 px seritler duser), en buyuk bilesenin alani (2000 olcek px) doner. Yalniz FAZLA alfa: ic zemin, leke, fazla parca burada
    buyuk bir bilesen olur (toplam IoU bunlari isaret alaninin icinde seyreltir). Eksik yon kullanilmaz: POSTER2000 katmaninda
    isaret cevresindeki parlama (glow) alfasi tam posterin zemininden cikarildigi icin ciktidan yuksek, gercek 7200 temiz
    ciktida 90+ px bilesen veriyor; eksik parca/kirpik katman IoU, altin payi, kutu ve kenar kapilarinda."""
    H = _hizala(k, k_yer, ref)
    m = ((H['ak'] - H['ar']) > FARK_ALFA).astype(np.uint8)
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((ACMA, ACMA), np.uint8))
    n, _, st, _ = cv2.connectedComponentsWithStats(m, 8)
    return int(st[1:, 4].max()) if n > 1 else 0


def _hizala(k, k_yer, ref):
    """k (2000 olcek cikti RGBA) referans katman koordinatinda k_yer'e konur; +-KAYMA aramada altin IoU en yuksek kaydirma.
    Ortak tuval uzerinde ak/ar (alfa), kr/rr (RGB) doner."""
    x0, y0 = int(round(k_yer[0])), int(round(k_yer[1]))
    p = KAYMA + 2
    ox, oy = min(0, x0) - p, min(0, y0) - p
    Wc = max(ref.shape[1], x0 + k.shape[1]) - ox + p; Hc = max(ref.shape[0], y0 + k.shape[0]) - oy + p
    def yer(a, x, y):
        t = np.zeros((Hc, Wc) + a.shape[2:], np.float32); t[y - oy:y - oy + a.shape[0], x - ox:x - ox + a.shape[1]] = a; return t
    mr = yer(altin(ref).astype(np.float32), 0, 0) > 0
    mk0 = altin(k).astype(np.float32)
    en = (-1.0, 0, 0)
    for dy in range(-KAYMA, KAYMA + 1):
        for dx in range(-KAYMA, KAYMA + 1):
            mk = yer(mk0, x0 + dx, y0 + dy) > 0
            v = float((mk & mr).sum() / max(1, (mk | mr).sum()))
            if v > en[0]: en = (v, dx, dy)
    x, y = x0 + en[1], y0 + en[2]
    return dict(ak=yer(k[..., 3].astype(np.float32), x, y), ar=yer(ref[..., 3].astype(np.float32), 0, 0),
                kr=yer(k[..., :3].astype(np.float32), x, y), rr=yer(ref[..., :3].astype(np.float32), 0, 0))


def lab_px(rgb):
    """piksel piksel CIELAB (L 0-100), lab() ile ayni donusum"""
    L = cv2.cvtColor(np.clip(rgb, 0, 255).astype(np.uint8).reshape(-1, 1, 3), cv2.COLOR_RGB2Lab).reshape(-1, 3).astype(np.float64)
    return np.c_[L[:, 0] * 100 / 255, L[:, 1] - 128, L[:, 2] - 128]


def de2000_v(l1, l2):
    """de2000() ile ayni formul, N x 3 dizilerde (vektor)"""
    L1, a1, b1 = l1.T; L2, a2, b2 = l2.T
    C1, C2 = np.hypot(a1, b1), np.hypot(a2, b2); Cm = (C1 + C2) / 2
    G = 0.5 * (1 - np.sqrt(Cm ** 7 / (Cm ** 7 + 25 ** 7)))
    a1p, a2p = (1 + G) * a1, (1 + G) * a2
    C1p, C2p = np.hypot(a1p, b1), np.hypot(a2p, b2)
    h1p, h2p = np.degrees(np.arctan2(b1, a1p)) % 360, np.degrees(np.arctan2(b2, a2p)) % 360
    dLp, dCp = L2 - L1, C2p - C1p
    sifir = C1p * C2p == 0
    dh = h2p - h1p
    dh = np.where(dh > 180, dh - 360, np.where(dh < -180, dh + 360, dh)); dh = np.where(sifir, 0, dh)
    dHp = 2 * np.sqrt(C1p * C2p) * np.sin(np.radians(dh / 2))
    Lm, Cmp = (L1 + L2) / 2, (C1p + C2p) / 2
    hs = h1p + h2p
    hm = np.where(np.abs(h1p - h2p) <= 180, hs / 2, np.where(hs < 360, (hs + 360) / 2, (hs - 360) / 2)); hm = np.where(sifir, hs, hm)
    T = 1 - 0.17 * np.cos(np.radians(hm - 30)) + 0.24 * np.cos(np.radians(2 * hm)) + 0.32 * np.cos(np.radians(3 * hm + 6)) - 0.20 * np.cos(np.radians(4 * hm - 63))
    dth = 30 * np.exp(-((hm - 275) / 25) ** 2)
    RC = 2 * np.sqrt(Cmp ** 7 / (Cmp ** 7 + 25 ** 7))
    SL = 1 + 0.015 * (Lm - 50) ** 2 / np.sqrt(20 + (Lm - 50) ** 2); SC = 1 + 0.045 * Cmp; SH = 1 + 0.015 * Cmp * T
    RT = -np.sin(np.radians(2 * dth)) * RC
    return np.sqrt((dLp / SL) ** 2 + (dCp / SC) ** 2 + (dHp / SH) ** 2 + RT * (dCp / SC) * (dHp / SH))


def renk_fark(k, k_yer, ref):
    """bolgesel renk: fark_leke ile ayni hizalamada, IKISINDE de opak altin cekirdek (alfa > 242, R - B > 40) olan ve 1 px
    asindirilmis (kenar karisimi ve +-0,5 px hizalama farki disarida) piksellerde piksel piksel dE2000. Dizi (ya da < 50 piksel
    varsa None). dE2000 kapisi medyan aldigi icin isaretin yarisindan azindaki renk hatasini gormez (inceleme v3 ORTA-1)."""
    H = _hizala(k, k_yer, ref)
    def ck(a, rgb): return (a > 242) & (rgb[..., 0] - rgb[..., 2] > 40)
    m = (ck(H['ak'], H['kr']) & ck(H['ar'], H['rr'])).astype(np.uint8)
    m = cv2.erode(m, np.ones((3, 3), np.uint8)) > 0
    if m.sum() < 50:
        return None
    return de2000_v(lab_px(H['kr'][m]), lab_px(H['rr'][m]))


def renk_oran(k, k_yer, ref):
    d = renk_fark(k, k_yer, ref)
    return None if d is None else float((d > RENK_DE).mean())


def cikti_yeri(bil, k_rgb, ref_rgb, ref_kutu):
    """cikti katmaninin sol ust kosesi, POSTER2000 referans katmani koordinatinda. Iki poster arasindaki kayit ham altin
    maskelerinin (R - B > 40) kutu merkezlerinden; ciktinin yeri kendi kutu_tam'indan (kesit hatasi yerinde kalir)."""
    rk = [max(0, ref_kutu[0] - 10), max(0, ref_kutu[1] - 10)]
    ck, cr = _merkez(altin_rgb(k_rgb), bil['k_kok']), _merkez(altin_rgb(ref_rgb), rk)
    T = (cr - ck) if ck is not None and cr is not None else np.zeros(2)
    f = bil['olcek']
    return (bil['kutu_tam'][0] * f + T[0] - rk[0], bil['kutu_tam'][1] * f + T[1] - rk[1])


def ana_kodla(yol, cikti, manifest_sha):
    ham = open(yol, 'rb').read()
    im = Image.open(io.BytesIO(ham)); kip = im.mode
    kay = np.asarray(im.convert('RGBA'))
    ms = (manifest_sha or '').strip().lower()
    r = dict(kaynak_sha256=sha(ham), kaynak_bayt=len(ham), kaynak_px=[kay.shape[1], kay.shape[0]], kaynak_kip=kip,
             manifest_ayni=(sha(ham) == ms) if ms else None, aday=[])
    secilen = None
    for tur in ('webp', 'png'):
        v = KODLA[tur](kay)
        geri = np.asarray(Image.open(io.BytesIO(v)).convert('RGBA'))
        esit = geri.shape == kay.shape and bool(np.array_equal(geri, kay))
        r['aday'].append(dict(tur=tur, bayt=len(v), sha256=sha(v), piksel_esit=esit, sinir_alti=len(v) < SINIR))
        if esit and len(v) < SINIR and (secilen is None or len(v) < secilen[1]):
            secilen = (tur, len(v), v)
    gec = bool(secilen) and r['manifest_ayni'] is True and kip == 'RGBA'
    if gec:
        os.makedirs(os.path.join(cikti, 'ana'), exist_ok=True)
        ad = f'CANCER_LIBRA_ana.{secilen[0]}'
        open(os.path.join(cikti, 'ana', ad), 'wb').write(secilen[2])
        r['yazilan'] = ad
    r['kapi'] = 'GECTI' if gec else 'DUR'
    return r


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--p7200', required=True); ap.add_argument('--p2000', required=True)
    ap.add_argument('--ana'); ap.add_argument('--manifest_sha', default='')
    ap.add_argument('--cikti', required=True)
    ap.add_argument('--burclar', default=','.join(ISARET))
    a = ap.parse_args(argv)
    os.makedirs(a.cikti, exist_ok=True)
    rap = {'tek_isaret': {}, 'esik': dict(iou=ESIK_IOU, iou_katman=ESIK_IOU_K, dE2000=ESIK_DE, kutu_fark=ESIK_KUTU, kenar_alfa=ESIK_KENAR,
                                          altin_pay=ESIK_PAY, fazla_leke=ESIK_LEKE, renk_oran=ESIK_RENK, renk_de=RENK_DE)}
    dur = False
    with tempfile.TemporaryDirectory() as tmp:
        for burc in a.burclar.split(','):
            cift, taraf = ISARET[burc]
            p7 = os.path.join(a.p7200, f'{cift}_7200x10800.jpg'); p2 = os.path.join(a.p2000, f'{cift}.jpg')
            try:
                L, k_rgb, bil = isaret_kes(p7, cift, taraf, tmp)
                ref, ref_rgb, rk = ref_isaret(p2, taraf)
                k = kucult_pm(L, S)
                # iou: iki posterin ham pikselleri, AYNI maske (R - B > 40), 2000 olcekte (kaynak ayni mi); iou_katman, kutu, kenar:
                # CIKTI katmani (kesit dogru mu)
                iou = iou_hizali(altin_rgb(k_rgb), altin_rgb(ref_rgb))
                iou_k = iou_hizali(altin(k), altin(ref))
                ck = altin(k) & (k[..., 3] > 242); cr = altin(ref) & (ref[..., 3] > 242)
                d = de2000(lab(k[..., :3][ck]), lab(ref[..., :3][cr])) if ck.sum() > 20 and cr.sum() > 20 else None
                # kutu: POSTER2000 PosterR kutusuna karsi (7200'un kendi kucultmesine degil); fazla_leke: bolgesel alfa karsilastirmasi
                yer = cikti_yeri(bil, k_rgb, ref_rgb, rk)
                o = dict(iou=iou, iou_katman=iou_k, dE2000=d, kutu_fark=kutu_fark(L, rk), kenar_alfa=kenar_alfa(L), altin_pay=altin_pay(L),
                         fazla_leke=fark_leke(k, yer, ref), renk_oran=renk_oran(k, yer, ref))
                kp = kapilar(o)
                kapi = 'GECTI' if all(kp.values()) else 'DUR'
                b = io.BytesIO(); Image.fromarray(L, 'RGBA').save(b, 'PNG', optimize=True); v = b.getvalue()
                klasor = os.path.join(a.cikti, 'tek_isaret' if kapi == 'GECTI' else 'tek_isaret_DUR')
                os.makedirs(klasor, exist_ok=True)
                open(os.path.join(klasor, f'{burc}.png'), 'wb').write(v)
                bil.update(kapilar=kp, kutu_fark=round(o['kutu_fark'], 4), kenar_alfa=round(o['kenar_alfa'], 3), ref_kutu_2000=rk,
                           altin_pay=o['altin_pay'], fazla_leke=o['fazla_leke'],
                           renk_oran=None if o['renk_oran'] is None else round(o['renk_oran'], 4),
                           yazilan=os.path.relpath(os.path.join(klasor, f'{burc}.png'), a.cikti).replace(os.sep, '/'), cift=cift, taraf=taraf, poster7200_sha256=sha_dosya(p7), poster2000_sha256=sha_dosya(p2),
                           px=[L.shape[1], L.shape[0]], ref2000_px=[ref.shape[1], ref.shape[0]], iou=round(iou, 4), iou_katman=round(iou_k, 4),
                           dE2000=None if d is None else round(d, 3), cikti_sha256=sha(v), cikti_bayt=len(v), kapi=kapi)
            except Exception as e:  # noqa: BLE001
                bil, kapi = dict(cift=cift, taraf=taraf, hata=str(e)[:200], kapi='DUR'), 'DUR'
            dur |= kapi != 'GECTI'
            rap['tek_isaret'][burc] = bil
            print(burc, kapi, bil.get('iou'), bil.get('iou_katman'), bil.get('dE2000'), bil.get('kutu_fark'), bil.get('kenar_alfa'),
                  bil.get('altin_pay'), bil.get('fazla_leke'), bil.get('renk_oran'), flush=True)
    ys = [v['merkez_tam'][1] for v in rap['tek_isaret'].values() if 'merkez_tam' in v]
    rap['konum_y'] = dict(en_az=min(ys), en_cok=max(ys)) if ys else None
    if a.ana:
        rap['ana'] = ana_kodla(a.ana, a.cikti, a.manifest_sha)
        dur |= rap['ana']['kapi'] != 'GECTI'
        print('ana', rap['ana']['kapi'], rap['ana'].get('yazilan'), flush=True)
    json.dump(rap, open(os.path.join(a.cikti, 'OLCUM.json'), 'w'), indent=1, ensure_ascii=False)
    md = ['# burc12 kaynak olcumu', '', f"Sonuc: {'DUR' if dur else 'GECTI'}. Esik (POSTER2000 isaretine karsi): poster IoU >= {ESIK_IOU}, "
          f"katman IoU >= {ESIK_IOU_K}, dE2000 <= {ESIK_DE}, kutu farki <= {ESIK_KUTU}, kenar alfa <= {ESIK_KENAR}, altin payi >= {ESIK_PAY} px, "
          f"fazla alfa lekesi <= {ESIK_LEKE} px, renk orani (piksel dE2000 > {RENK_DE}) <= {ESIK_RENK}. "
          "DUR olan isaret tek_isaret_DUR/ altinda (kullanilmaz).", '',
          '| Burc | Cift | Taraf | Kutu (tam) | px | IoU | katman IoU | dE2000 | kutu farki | kenar alfa | altin payi | fazla leke | renk orani | sha256 | Kapi | Yazilan |',
          '|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|']
    for b, v in rap['tek_isaret'].items():
        md.append(f"| {b} | {v['cift']} | {v['taraf']} | {v.get('kutu_tam', '')} | {v.get('px', '')} | {v.get('iou', '')} | {v.get('iou_katman', '')} | "
                  f"{v.get('dE2000', '')} | {v.get('kutu_fark', '')} | {v.get('kenar_alfa', '')} | {v.get('altin_pay', '')} | {v.get('fazla_leke', '')} | {v.get('renk_oran', '')} | {v.get('cikti_sha256', v.get('hata', ''))} | {v['kapi']} | {v.get('yazilan', '')} |")
    md += ['', f"Isaret merkez y (tam poster): {rap['konum_y']}", '']
    pi = [v for v in rap['tek_isaret'].values() if 'kapilar' in v]
    if len(pi) >= 3 and all(not v['kapilar']['iou'] for v in pi):
        md += ['NOT: tum isaretlerde poster IoU DUR. Bu kesim hatasi degil, KAYNAK FARKI olabilir (POSTER2000 7200 posterin '
               'kucultulmusu degil). Kesime bakmadan once kaynaklari karsilastirin.', '']
    if 'ana' in rap:
        r = rap['ana']
        md += ['## CANCER_LIBRA_ana', f"Kaynak sha256 {r['kaynak_sha256']} ({r['kaynak_bayt']} bayt, {r['kaynak_px']}, kip {r['kaynak_kip']}); manifest ile ayni: {r['manifest_ayni']}"]
        for c in r['aday']:
            md.append(f"- {c['tur']}: {c['bayt']} bayt, piksel esit {c['piksel_esit']}, 10 MB alti {c['sinir_alti']}, sha256 {c['sha256']}")
        md.append(f"Yazilan: {r.get('yazilan')}; kapi {r['kapi']}")
    open(os.path.join(a.cikti, 'OLCUM.md'), 'w', encoding='utf-8').write('\n'.join(md) + '\n')
    return 3 if dur else 0


if __name__ == '__main__':
    sys.exit(main())
