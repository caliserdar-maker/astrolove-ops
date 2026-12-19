"""Kodla ciziilen urun gorselleri (AI yok, stok yok, insan yok): duz duvar + golge + perspektif.
Cikti: cikti/gorsel/*.jpg. Kullanim: python mockup.py"""
import os
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont

Image.MAX_IMAGE_PIXELS = None
import yol  # noqa: E402
KOK = yol.KOK
B = os.path.join(KOK, 'cikti', 'baski')
G = os.path.join(KOK, 'cikti', 'gorsel')
os.makedirs(G, exist_ok=True)
RNG = np.random.default_rng(3)


def duvar(W, H, renk=(222, 216, 206), isik=(0.3, 0.15), doku=1.6):
    """Acik notr duvar: yumusak isik dusmesi + ince alci dokusu."""
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.sqrt(((xx / W - isik[0]) * 1.0) ** 2 + ((yy / H - isik[1]) * 1.2) ** 2)
    k = 1.06 - 0.16 * np.clip(d, 0, 1.4)
    base = np.array(renk, np.float32)[None, None] * k[..., None]
    n = RNG.standard_normal((H // 2, W // 2)).astype(np.float32)
    n = cv2.resize(cv2.GaussianBlur(n, (0, 0), 1.2), (W, H))
    base += n[..., None] * doku
    return base


def zemin_konsol(img, y_ust, x0, x1, kalinlik=70, derin=120):
    """Basit ahsap konsol ust tablasi + on yuz (duz renk, golgeli)."""
    H, W = img.shape[:2]
    ust = np.array([150, 112, 78], np.float32)
    on = np.array([118, 86, 58], np.float32)
    img[y_ust:y_ust + derin // 3, x0:x1] = ust * 1.05
    img[y_ust + derin // 3:y_ust + derin // 3 + kalinlik, x0:x1] = ust
    img[y_ust + derin // 3 + kalinlik:H, x0:x1] = on * np.linspace(1.0, 0.7, H - (y_ust + derin // 3 + kalinlik))[:, None, None]
    # konsol golgesi duvara
    m = np.zeros((H, W), np.float32)
    m[y_ust - 10:y_ust + 30, x0 + 10:x1 - 10] = 1
    m = cv2.GaussianBlur(m, (0, 0), 25)
    img[:y_ust] *= (1 - 0.25 * m[:y_ust])[..., None]
    return img


def golge(W, H, kutular, kayma=(18, 28), blur=30, guc=0.38):
    m = np.zeros((H, W), np.float32)
    for x0, y0, x1, y1 in kutular:
        m[int(y0 + kayma[1]):int(y1 + kayma[1]), int(x0 + kayma[0]):int(x1 + kayma[0])] = 1
    m = cv2.GaussianBlur(m, (0, 0), blur)
    return 1 - guc * m


def yapistir_duz(img, foto, x0, y0, w, h):
    f = np.asarray(Image.open(foto).convert('RGB').resize((w, h), Image.LANCZOS)).astype(np.float32)
    img[y0:y0 + h, x0:x1(x0, w)] = f
    return img


def x1(x0, w):
    return x0 + w


def kaydet(img, ad, q=93):
    yol = os.path.join(G, ad)
    Image.fromarray(np.clip(np.rint(img), 0, 255).astype(np.uint8)).save(yol, quality=q, subsampling=0)
    return yol


def baskilar_duvarda(dosyalar, ad, W=3000, H=3000, oran=14 / 11, yuk=0.62, bosluk=0.045, konsol=False, renk=(222, 216, 206)):
    """Yan yana cercevesiz baskilar (11x14), ince golge; ust uste kontrol yok."""
    img = duvar(W, H, renk)
    n = len(dosyalar)
    h = int(H * yuk) if n <= 2 else int(H * yuk * 0.62)
    w = int(h / oran)
    g = int(W * bosluk)
    top_w = n * w + (n - 1) * g
    x = (W - top_w) // 2
    y = int(H * 0.47 - h / 2) if not konsol else int(H * 0.40 - h / 2)
    kutular = [(x + i * (w + g), y, x + i * (w + g) + w, y + h) for i in range(n)]
    if konsol:
        img = zemin_konsol(img, int(H * 0.80), int(W * 0.12), int(W * 0.88))
    img *= golge(W, H, kutular)[..., None]
    for (x0, y0, xx1, y1), f in zip(kutular, dosyalar):
        yapistir_duz(img, f, x0, y0, w, h)
    return kaydet(img, ad)


# ---------- kanvas perspektif ----------
def kanvas_3b(on_yol, ad, W=3000, H=3000, aci=24, derin_in=0.75, boy_in=(16, 20), dolgu=0.70):
    on = np.asarray(Image.open(on_yol).convert('RGB')).astype(np.float32)
    fh, fw = on.shape[:2]
    bw, bh = boy_in
    d = derin_in / bw * fw                      # derinlik (yuz pikseli cinsinden)
    seritw = max(8, int(round(d)))
    yan = on[:, -seritw:][:, ::-1]              # yansitma kenar (mirror wrap varsayimi)
    yan = (yan * 0.80)                         # yan yuz biraz golgede
    # 3B kutu: yuz z=0, x 0..fw, y 0..fh; yan yuz x=fw, z 0..d (duvara dogru)
    t = np.deg2rad(aci)
    f = fw * 2.6
    cx, cy, cz = fw / 2, fh / 2, -f * 1.15

    def P(X, Y, Z):
        xr = (X - cx) * np.cos(t) + Z * np.sin(t)
        zr = -(X - cx) * np.sin(t) + Z * np.cos(t)
        s = f / (zr - cz)
        return np.array([xr * s, (Y - cy) * s])

    on4 = np.array([P(0, 0, 0), P(fw, 0, 0), P(fw, fh, 0), P(0, fh, 0)])
    yan4 = np.array([P(fw, 0, 0), P(fw, 0, d), P(fw, fh, d), P(fw, fh, 0)])
    tum = np.vstack([on4, yan4])
    mn, mx = tum.min(0), tum.max(0)
    olc = (dolgu * H) / (mx[1] - mn[1])
    merk = np.array([W / 2, H / 2]) - (mn + mx) / 2 * olc
    on4 = on4 * olc + merk
    yan4 = yan4 * olc + merk
    img = duvar(W, H)
    # golge: kanvas duvardan d kadar onde; golge saga-asagi
    gm = np.zeros((H, W), np.float32)
    poly = np.vstack([on4[[0, 1]], yan4[[1, 2]], on4[[2, 3]]]).astype(np.int32)
    cv2.fillPoly(gm, [poly + np.array([int(W * 0.018), int(H * 0.022)])], 1)
    gm = cv2.GaussianBlur(gm, (0, 0), W * 0.012)
    img *= (1 - 0.42 * gm)[..., None]

    def bas(src, q):
        sh, sw = src.shape[:2]
        M = cv2.getPerspectiveTransform(np.float32([[0, 0], [sw, 0], [sw, sh], [0, sh]]), np.float32(q))
        wrp = cv2.warpPerspective(src, M, (W, H), flags=cv2.INTER_AREA if sw > W else cv2.INTER_LINEAR)
        m = cv2.warpPerspective(np.ones((sh, sw), np.float32), M, (W, H), flags=cv2.INTER_LINEAR)
        return wrp, m

    k = max(1, fw // 2400)
    src = cv2.resize(on, (fw // k, fh // k), interpolation=cv2.INTER_AREA) if k > 1 else on
    ys = cv2.resize(yan, (max(4, seritw // k), fh // k), interpolation=cv2.INTER_AREA) if k > 1 else yan
    for s_, q in ((ys, yan4), (src, on4)):
        wrp, m = bas(s_, q)
        img = img * (1 - m[..., None]) + wrp * m[..., None]
    # kanvas dokusu (cok hafif dokuma deseni, yalniz yuzeyde) + kenar isik cizgisi
    return kaydet(img, ad)


def kanvas_kenar_detay(on_yol, ad, W=3000, H=3000):
    """Kose yakin plan: ust-sag kose, yan yuz gorunur (aci buyuk)."""
    on = Image.open(on_yol).convert('RGB')
    fw, fh = on.size
    parca = on.crop((fw // 3, 0, fw, int(fh * 0.55)))
    tmp = os.path.join(KOK, 'ara', '_kenar_tmp.jpg')
    parca.save(tmp, quality=95)
    return kanvas_3b(tmp, ad, W, H, aci=38, boy_in=(16 * (2 / 3), 20 * 0.55), dolgu=0.80)


def karsilastirma(ad):
    K = os.path.join(KOK, 'kaynak')
    ims = [Image.open(os.path.join(K, f)).convert('RGBA') for f in ('PISCES.png', 'PISCES_SCORPIO_ana.png', 'SCORPIO.png')]
    navy = (3, 8, 40, 255)
    # 1) ayni olcek (poster koordinati, 1:1) 2) cizgi kalinligi eslenmis (isaret x3,37)
    W, H = 3600, 2400
    c = Image.new('RGBA', (W, H), navy)
    d = ImageDraw.Draw(c)
    try:
        ft = ImageFont.truetype(yol.etiket_font(False), 46)
    except Exception:
        ft = ImageFont.load_default()
    d.text((40, 30), 'UST: ayni olcek (poster 7200 px koordinati, 1:1).  ALT: isaretler x3,37 (cizgi kalinligi cift sembolune esit; set panelindeki oran)',
           font=ft, fill=(230, 230, 230, 255))
    sc = 0.33
    x = 150
    for im in ims:
        r = im.resize((int(im.size[0] * sc), int(im.size[1] * sc)), Image.LANCZOS)
        c.alpha_composite(r, (x, 160 + (int(3390 * sc) - r.size[1]) // 2))
        x += r.size[0] + 200
    x = 150
    for i, im in enumerate(ims):
        k = sc * (3.37 if i != 1 else 1.0)
        r = im.resize((int(im.size[0] * k), int(im.size[1] * k)), Image.LANCZOS)
        c.alpha_composite(r, (x, 1350 + (int(3390 * sc) - r.size[1]) // 2))
        x += r.size[0] + 150
    yol = os.path.join(G, ad)
    c.convert('RGB').save(yol, quality=92)
    return yol


if __name__ == '__main__':
    s2 = [os.path.join(B, f'SET2_{b}_imzali_11x14_3318x4218.jpg') for b in ('PISCES', 'SCORPIO')]
    s3 = [os.path.join(B, f'SET3_{b}_11x14_3318x4218.jpg') for b in ('PISCES', 'CIFT', 'SCORPIO')]
    print(baskilar_duvarda(s2, 'SET2_01_KAPAK_kare.jpg', yuk=0.54, bosluk=0.05))
    print(baskilar_duvarda(s2, 'SET2_02_duvar_konsol.jpg', yuk=0.44, bosluk=0.05, konsol=True))
    print(baskilar_duvarda(s3, 'SET3_01_duvar_onizleme.jpg', W=3600, H=2700, yuk=0.80, bosluk=0.035, konsol=True))
    kv = os.path.join(B, 'KANVAS_PISCES_SCORPIO_16x20_4800x6000.jpg')
    if os.path.exists(kv):
        print(kanvas_3b(kv, 'KANVAS_01_KAPAK_kare.jpg', dolgu=0.80))
        print(kanvas_3b(kv, 'KANVAS_02_on_duz.jpg', aci=0.01, dolgu=0.78))
    print(karsilastirma('SET3_00_cizgi_karsilastirma.jpg'))
