#!/usr/bin/env python3
"""HALKASIZ ZEMIN, surum 4 (Serdar onayi 23 Ara 2026 16:14: "Nihayet arka plan gradient problemi cozuldu").
Ekranda gorulecek HER dosyanin SON adimi: guclu isikli yakut / zumrut / safir zemine, resmin eniyle orantili ince film dokusu ekler.
Isik ve ortalama renk ayni kalir. Altin, yazi, yildiz, duvar, kagit, krem, beyaz ve siyah degismez.

Komut:  python3 puruzsuz.py GIRDI.png CIKTI.(jpg|png) [EN]          hazirlar, yazar ve KAPIDAN gecirir (gecmezse dosya yazilmaz, DUR)
Koddan: from puruzsuz import hazirla, kaydet      kaydet(hazirla(im, en), "x.jpg")
Kontrol: python3 zemin_kontrol.py DOSYA...

Kurallar: girdi titresimli asil PNG (JPG kabul edilmez); kucultme burada yapilir, hazirla'dan SONRA kucultme, kirpma-buyutme, baska aracla JPG kaydi YOK.
Ayni dosyaya iki kez uygulanmaz (isaretlidir, DUR verir). PDF'e konacak sayfa: kaydet'in yazdigi dosya oldugu gibi gomulur (PIL'in PDF kaydi yeniden sikistirir, kullanilmaz)."""
import io, os, shutil, sys, tempfile
from math import erf, exp, pi, sqrt
import numpy as np, cv2
from PIL import Image, ImageCms
Image.MAX_IMAGE_PIXELS = None
ISIK, RENK = 2.5, .8                 # doku gucu (renk basamagi): isik tanesi 1,1-3,5 px, yalniz-renk oynamasi 4-12 px; ikisi de 1600 px ende
KUCUK = .6                           # kucuk posterde (resmin %12'sinden dar) doku bu oranda ince ve zayif; %40'tan genis posterde tam
SURER = 2.5                          # dikdortgen pencere: cevre isiginin devami sayilacak en buyuk sapma (basamak)
KOYU = 110                           # bundan parlak zemin doku almaz
ISARET = "AstroLoveArt zemin surum 4"
ICC = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes()
Y = np.array([.299, .587, .114], np.float32)


def dur(m):
    raise SystemExit("DUR: " + m)


def olcek(en):
    """1600'de 1; galeri 2000'de 1,25; 2400-4800'de 1,5 (yakindan ince kalsin); 24x36'da (7200) 2,25 (20 MB sinirinda silinmesin)"""
    return float(np.clip(max(min(en / 1600, 1.5), en / 3200), .8, 3))


def _bant(r, h, w, a, b, kanal):
    n = r.standard_normal((h, w, kanal), dtype=np.float32); n = cv2.GaussianBlur(n, (0, 0), a).reshape(h, w, kanal) - cv2.GaussianBlur(n, (0, 0), b).reshape(h, w, kanal)
    return n / n.std()


def doku(h, w, f, tohum):
    """h x w x 3, ortalamasi 0. Dogrudan f olceginde uretilir"""
    r = np.random.default_rng(tohum)
    n = (_bant(r, h, w, 1.1 * f, 3.5 * f, 3) * .3 ** .5 + _bant(r, h, w, 1.1 * f, 3.5 * f, 1) * .7 ** .5) * ISIK
    k = max(1, int(3 * f)); c = _bant(r, h // k + 2, w // k + 2, 4 * f / k, 12 * f / k, 3); c -= (c @ Y)[..., None]
    return n + RENK * cv2.resize(c, (w, h), interpolation=cv2.INTER_CUBIC)


_G = np.linspace(-6, 6, 4801); _M = np.array([g * .5 * (1 + erf(g / sqrt(2))) + exp(-g * g / 2) / sqrt(2 * pi) for g in _G]); GUC = sqrt(ISIK ** 2 + RENK ** 2 * .6)


def telafi(z, s):
    """0'a yakin kanalda doku kirpilinca ortalama kaymasin: istenen ortalama z, doku gucu s -> verilecek deger"""
    x = z / s; return np.where(x < 5, np.interp(x.ravel(), _M, _G).reshape(x.shape), x).astype(np.float32) * s


def gecis_pikseli(a):
    """(maske, yumusak renk): koyu, cok doygun, duzgun gecis pikselleri; oge, yazi, duvar, golge, tek renk 0"""
    def aralik(k):
        c = np.ones((k, k), np.uint8); return cv2.subtract(cv2.dilate(a, c), cv2.erode(a, c)).max(2)
    m = ((aralik(7) <= 6) & (cv2.blur(a, (7, 7)).max(2) < KOYU)).astype(np.uint8)
    tek = cv2.dilate((aralik(25) == 0).astype(np.uint8), np.ones((25, 25), np.uint8)); m &= 1 - tek
    z = yumusak(a, m, 2.5); m &= doygun(z)                               # golge, yastik, duvar, mobilya elenir: magaza zeminleri cok doygun
    _, e, st, _ = cv2.connectedComponentsWithStats(m, connectivity=4); return np.where(st[:, cv2.CC_STAT_AREA] >= 600, 1, 0).astype(np.uint8)[e] * m, z      # kirintilar


def _surer(z, ic, dis):
    """cevredeki isik iceride de suruyor mu: dis'e uydurulan 2. derece yuzeyin ic'teki en buyuk sapmasi (renk basamagi, 5 x 5 bolme ortalamasi)"""
    def b(m):
        y, x = np.nonzero(m); a = max(1, len(y) // 20000); y, x = y[::a], x[::a]; u, v = x / m.shape[1] - .5, y / m.shape[0] - .5
        return y, x, np.stack([np.ones(len(y)), u, v, u * u, u * v, v * v], 1)
    y, x, A = b(dis); k = np.linalg.lstsq(A, z[y, x], rcond=None)[0]; y, x, A = b(ic); f = z[y, x] - A @ k
    h = (y - y.min()) * 5 // (np.ptp(y) + 1) * 5 + (x - x.min()) * 5 // (np.ptp(x) + 1); n = np.bincount(h, minlength=25)
    return max(float(np.abs(np.bincount(h, f[:, c], 25)[n > 20] / n[n > 20]).max(initial=0)) for c in range(3))


def _obek(m, z):
    """altin cizgiyle bolunen poster zeminini tek obek yapar. Sembolun ya da harfin ICINDE kalan zemin (Boga halkasi, Terazi, O) cizgi kalinsa ayri kalir:
    cevresindeki ayni renkli obege katilir, yoksa dokusuz disk gibi gorunur. Dort kosesi dolu obek (poster, kutu) kendi isigini tasir, katilmaz; Ikizler'in penceresi gibi cevresindeki
    isigin AYNEN surdugu dikdortgen katilir (_surer)"""
    h, w = m.shape; k = max(3, round(w * .008)) | 1; g = cv2.morphologyEx(cv2.copyMakeBorder(m, k, k, k, k, cv2.BORDER_CONSTANT), cv2.MORPH_CLOSE, np.ones((k, k), np.uint8))[k:-k, k:-k]
    n, e, st, _ = cv2.connectedComponentsWithStats(g.copy()); hed = np.arange(n); p = max(6, round(w * .03)); c = np.ones((2 * p + 1, 2 * p + 1), np.uint8)
    for i in np.argsort(st[1:, 4]) + 1:
        x, y, a, b = st[i, :4]; r = max(1, min(a, b) // 25)
        kose = all(e[v, u] == i for v in (y + r, y + b - 1 - r) for u in (x + r, x + a - 1 - r))
        s = np.s_[max(0, y - p):y + b + p, max(0, x - p):x + a + p]; q = e[s] == i; cev = (cv2.dilate(q.astype(np.uint8), c) > 0) & ~q; v = m[s] > 0
        say = np.bincount(e[s][cev & v], minlength=n); say[0] = 0; j = int(say.argmax())
        if say[j] and (st[j, :2] < (x, y)).all() and (st[j, :2] + st[j, 2:4] > (x + a, y + b)).all() and (q & v).any() and np.abs(z[s][q & v].mean(0) - z[s][cev & v & (e[s] == j)].mean(0)).max() <= 12 and (not kose or _surer(z[s], q & v, cev & v & (e[s] == j)) <= SURER):
            hed[i] = j
    for i in range(1, n):
        while hed[hed[i]] != hed[i]:
            hed[i] = hed[hed[i]]
    return hed[e], st


def karar(m, z):
    """her piksel icin (en yakin obegin): doku eklensin mi (0/1), poster payi 0 (kucuk poster) .. 1 (resmin %40'indan genis ya da tam sayfa)"""
    e, st = _obek(m, z); tut = np.zeros(len(st), np.uint8)
    for i in np.unique(e[m > 0]):                                     # tek renk obek (buyuk koyu yazi, duz serit) gecis degildir
        x, y, w, h = st[i, :4]; b = (e[y:y + h, x:x + w] == i) & (m[y:y + h, x:x + w] > 0)
        v = z[y:y + h, x:x + w][b][::max(1, int(b.sum()) // 20000)]; tut[i] = np.ptp(np.percentile(v, (3, 97), axis=0), axis=0).max() >= 2.5
    t = np.clip((st[:, cv2.CC_STAT_WIDTH] / m.shape[1] - .12) / (.40 - .12), 0, 1).astype(np.float32)
    if not m.any():
        return np.zeros_like(m), np.ones(m.shape, np.float32)
    dolu = np.where(m > 0, e, 0); _, l = cv2.distanceTransformWithLabels((dolu == 0).astype(np.uint8), cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
    ad = np.zeros(l.max() + 1, np.int32); ad[l[dolu > 0]] = dolu[dolu > 0]; e = ad[l]; return tut[e], t[e]


def gecis_alani(a):
    """1: koyu, duzgun gecis (doku eklenir); 0: oge, yazi, duvar ya da tek renk"""
    m, z = gecis_pikseli(a); return m * karar(m, z)[0]


def doygun(z):
    b = z.max(2); return ((b - z.min(2) >= .6 * b) & (b >= 1.5)).astype(np.uint8)


def yumusak(a, m, s):
    """yalniz m icindeki piksellerden agirlikli ortalama (oge rengi zemine bulasmaz)"""
    m = m.astype(np.float32); g = cv2.GaussianBlur(m, (0, 0), s) + 1e-4
    return cv2.GaussianBlur(a.astype(np.float32) * m[..., None], (0, 0), s) / g[..., None]


def iz(im):
    """kaba goruntu izi (24 x 24 ortalama) + boy: isaret yalniz bu goruntu icin gecerli"""
    b = np.asarray(im.convert("RGB")); return f"{im.width}x{im.height}:" + cv2.resize(b, (24, 24), interpolation=cv2.INTER_AREA).tobytes().hex()


def isaret_oku(im):
    c = im.info.get("comment", b""); c = c.decode("latin1") if isinstance(c, bytes) else str(c); c += str(im.info.get("Zemin", "")); return c.split(ISARET + " ")[1].split()[0] if ISARET + " " in c else None


def isaretli(im):
    """True: isaret var ve goruntu ayni; False: isaret yok; "bozuk": hazirlandiktan sonra kucultulmus ya da ustune bir sey konmus"""
    s = isaret_oku(im)
    if s is None:
        return False
    n = iz(im); fark = lambda a, b: np.abs(np.frombuffer(bytes.fromhex(a), np.uint8).astype(int) - np.frombuffer(bytes.fromhex(b), np.uint8)).max()
    return True if s.split(":")[0] == n.split(":")[0] and fark(s.split(":")[1], n.split(":")[1]) <= 2 else "bozuk"


def hazirla(im, en=None, ayar=None, tohum=11, tam_sayfa=False):
    """tam_sayfa: dosyanin tamami tek poster (siparis dosyasi; yalniz yakut, zumrut, safir): obek karari aranmaz, doku butun zemine ayni gucte girer. Koyu yazili sayfada KULLANILMAZ.
    ayar: eski cagrilar icin durur, etkisizdir. PIL resmi -> (istenirse kucultulmus) dokulu PIL resmi. Buyutmez."""
    if isaretli(im):
        dur("bu dosya zaten hazirlanmis; asil PNG'den baslanmali")
    if im.format == "JPEG":
        dur("JPG'de gecis zaten bozulmus; asil PNG gerekli")
    if im.mode not in ("RGB", "RGBA", "P", "L"):
        dur(f"8 bit renkli resim olmali, gelen {im.mode}")
    if im.mode in ("RGBA", "P") and im.convert("RGBA").getextrema()[3][0] < 255:
        dur("saydam alan var; once zemine yerlestirilmeli")
    im = im.convert("RGB"); W, H = im.size
    if en is not None and not 0 < en <= W:
        dur(f"en {en} gecersiz (1..{W}); buyutme yapilmaz")
    if en is not None and en < W:
        h = round(H * en / W); x = np.stack([np.asarray(k.convert("F").resize((en, h), Image.LANCZOS)) for k in im.split()], -1); a = np.clip(np.round(x), 0, 255).astype(np.uint8)
    else:
        a = np.asarray(im); x = a
    h, w = a.shape[:2]; o = a.copy(); B = 2000; f = olcek(w); P = 64            # 2000 satirlik dilimler: buyuk dosyada bellek sismesin
    r = np.random.default_rng(tohum); pay = None
    if h <= 2400:
        tam, z = gecis_pikseli(a); izin, pay = karar(tam, z)
    else:                                                         # buyuk dosya: maske tam boyda dilim dilim; obek karari maskenin b x b'lik ozetinden (kucuk kopyada yeniden olculmez: titresim silinir, ince yazi kaybolur)
        b = -(-h // 2000); tam = np.empty((h, w), np.uint8); H2, W2 = -(-h // b), -(-w // b); mk = np.zeros((H2, W2), np.uint8); zk = np.zeros((H2, W2, 3), np.float32); D = 1000 * b
        for y0 in range(0, h, D):
            u, v, son = max(0, y0 - P), min(h, y0 + D + P), min(h, y0 + D); m, z = gecis_pikseli(a[u:v]); m, z = m[y0 - u:son - u], z[y0 - u:son - u]; tam[y0:son] = m
            dy, dx = -m.shape[0] % b, -w % b; t = np.pad(m, ((0, dy), (0, dx))).reshape(-1, b, W2, b).sum((1, 3), dtype=np.float32)
            t3 = np.stack([np.pad(z[..., c] * m, ((0, dy), (0, dx))).reshape(-1, b, W2, b).sum((1, 3)) for c in range(3)], -1); i = y0 // b; mk[i:i + len(t)] = t > 0; zk[i:i + len(t)] = t3 / np.maximum(t, 1)[..., None]
        izin, pay = (np.ones_like(mk), np.ones(mk.shape, np.float32)) if tam_sayfa else karar(mk, zk); izin, pay = (np.repeat(np.repeat(q, b, 0), b, 1)[:h, :w] for q in (izin, pay))
    if tam_sayfa:
        izin, pay = np.ones_like(tam), np.ones(tam.shape, np.float32)
    tam *= izin
    if pay.min() >= 1:
        pay = None
    for y0 in range(0, h, B):
        u, v = max(0, y0 - P), min(h, y0 + B + P); d = a[u:v]; m = tam[u:v]
        if not m.any():
            continue
        z = yumusak(x[u:v], m, 2.5); s = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 1.)[..., None] * m[..., None]
        n = _dilim(h, w, f, tohum, u, v); g = GUC
        if pay is not None:
            p = pay[u:v, :, None]; n = n * p + _dilim(h, w, max(.7, min(f, 1.25) * KUCUK), tohum + 1, u, v) * KUCUK * (1 - p); g = GUC * np.sqrt(p ** 2 + (KUCUK * (1 - p)) ** 2)
        q = np.maximum(telafi(z, g) + n, 0) + r.random(z.shape, dtype=np.float32) - .5
        t = np.clip(np.round(d * (1 - s) + q * s), 0, 255).astype(np.uint8); o[y0:min(h, y0 + B)] = t[y0 - u:min(h, y0 + B) - u]
    p = Image.fromarray(o); p.info["Zemin"] = ISARET + " " + iz(p); return p


_SON = {}


def _dilim(h, w, f, tohum, u, v):
    """buyuk boyda doku 2048 satirlik sarmalli karodan okunur (dikis yok)"""
    if h <= 2400:
        return doku(h, w, f, tohum)[u:v]
    k = (w, f, tohum)
    if k not in _SON:
        if len(_SON) > 1:
            _SON.clear()
        e = int(12 * f * 4); n = doku(2048 + e, w, f, tohum); g = np.linspace(0, 1, e, dtype=np.float32)[:, None, None]
        n[:e] = n[:e] * np.sqrt(g) + n[2048:] * np.sqrt(1 - g); _SON[k] = n[:2048]
    return _SON[k][np.arange(u, v) % 2048]


def tablo(ince):
    return [1 if i // 8 + i % 8 < 4 else ince for i in range(64)]


def jpg_yaz(im, yol, sinir=19_500_000, dpi=300, ince=(1, 2, 3, 4, 6)):
    """4:4:4, kendi hassas tablomuz; sinirin altina sigan en ince ayrinti. Donus: ince ayrintinin adimi. Kapidan GECIRMEZ (kaydet gecirir)."""
    for q in ince:
        b = io.BytesIO(); im.convert("RGB").save(b, "JPEG", qtables=[tablo(q)] * 2, subsampling=0, optimize=True, dpi=(dpi, dpi), icc_profile=ICC, comment=im.info.get("Zemin", "").encode())
        if b.tell() < sinir:
            with open(yol, "wb") as f:
                f.write(b.getvalue())
            return q
    dur("JPG en dusuk ayarda bile sinira sigmiyor")


def kaydet(im, yol, **k):
    """yazar, dosyayi geri okur, kapidan gecirir. Gecmezse dosya birakilmaz, DUR."""
    from zemin_kontrol import kontrol
    if isaretli(im) is not True:
        dur("once hazirla; hazirla'dan sonra goruntu degistirilmez (kucultme, kirpma, ustune yapistirma)")
    uz = os.path.splitext(yol)[1].lower()
    if uz not in (".png", ".jpg", ".jpeg"):
        dur("cikti .png ya da .jpg olmali")
    with tempfile.TemporaryDirectory() as g:
        gec = os.path.join(g, "x" + uz)
        if uz == ".png":
            from PIL.PngImagePlugin import PngInfo
            i = PngInfo(); i.add_text("Zemin", im.info["Zemin"]); im.save(gec, "PNG", dpi=(300, 300), icc_profile=ICC, pnginfo=i); q = "PNG"
        else:
            q = jpg_yaz(im, gec, **k)
        with Image.open(gec) as d:
            s = kontrol(d)
        if not s["gecti"]:
            dur(f"kapi: {os.path.basename(yol)} {s}")
        shutil.copyfile(gec, yol)
    return q, s


def main(a):
    if "--ayar" in a:                                             # eski komutlar icin; etkisiz
        i = a.index("--ayar"); a = a[:i] + a[i + 2:]
    if len(a) not in (2, 3) or (len(a) == 3 and not a[2].isdigit()):
        dur("kullanim: puruzsuz.py GIRDI.png CIKTI.(jpg|png) [EN]")
    im = Image.open(a[0])
    if im.format != "PNG":
        dur("girdi PNG olmali (JPG'de gecis zaten bozulmus)")
    with open(a[0], "rb") as f:
        if f.read(25)[24] > 8:
            dur("16 bit PNG desteklenmiyor")
    o = hazirla(im, int(a[2]) if len(a) == 3 else None); q, s = kaydet(o, a[1]); print("PASS", a[1], o.size, "ayrinti", q, f"{os.path.getsize(a[1]) / 1e6:.1f} MB", s)


if __name__ == "__main__":
    main(sys.argv[1:])
