#!/usr/bin/env python3
"""PURUZSUZ KAYIT: ekranda gorulecek her dosyanin (dijital JPG, onizleme, ilan gorseli, PDF sayfasi, film karesi) SON adimi.
Neden: asil dosyadaki tek piksellik titresim halkayi onler, ama kucultme onu ortalayip siler, JPG de atar; gecis yeniden basamaklanir (halka).
Ne yapar: resmi ondalikli kucultur (alt basamaklar kaybolmaz); yalniz KOYU ve duzgun gecis alanina, zeminin KENDI RENGI yonunde (ton kaymaz, renkli benek olmaz)
2 pikselden en/150'ye kadar her olcekte cok hafif parlaklik dalgasi ekler, sonra yuvarlar. Altin, yazi, yildiz, duvar, kagit ve tek renk zeminler (siyah, krem, beyaz) dalga almaz
(siyahta ogelerin yumusak kenarinda birkac yuz piksel en cok 1 basamak oynar).
BASKI PNG'sine UYGULANMAZ: o zaten temiz ve onayli.
Kullanim:  python3 puruzsuz.py GIRDI.png CIKTI.(jpg|png) [EN] [--ayar dijital|gorsel]
  dijital: musteriye giden tam boy dosya.  gorsel: onizleme, ilan gorseli, PDF kapagi, film karesi (yeniden sikistirilacak).
Kod icinden: from puruzsuz import hazirla, jpg_yaz.  GIRDI kayipsiz 8 bit PNG olmali; JPG'ye cevrilmis dosya kurtarilmaz, DUR verir.
Bellek: 24x36 (7200x10800) yaklasik 5 GB, cizimle ayni surecte tepe 6,6 GB; bu boyda paralel kosma."""
import io, os, sys
import numpy as np, cv2
from PIL import Image, ImageCms
Image.MAX_IMAGE_PIXELS = None
AYAR = {"dijital": .15, "gorsel": .2}                            # her olcekte parlaklik dalgasi (basamak); uc renkte goze ayni gorunur
KOYU = 110                                                       # bundan parlak zemin (duvar, kagit, krem, beyaz) dalga almaz
ICC = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes()


def dur(m):
    raise SystemExit("DUR: " + m)


def olcekler(w):
    """2, 4, 8 ... en/150'ye en yakin: 1200 px ende 8, 2000'de 16, 4800'de 32"""
    return [2 ** i for i in range(1, max(1, round(float(np.log2(max(w, 1) / 150)))) + 1)]


def _dalga(r, h, w, s):
    g = cv2.resize(r.standard_normal((h // s + 3, w // s + 3), dtype=np.float32), None, fx=s, fy=s, interpolation=cv2.INTER_CUBIC)[s:s + h, s:s + w]
    return g / g.std()


def gecis_alani(a):
    """1: koyu, duzgun gecis (dalga eklenir), 0: oge, yazi, duvar, doku ya da tek renk"""
    def aralik(k):
        c = np.ones((k, k), np.uint8)
        return cv2.subtract(cv2.dilate(a, c), cv2.erode(a, c)).max(2)
    m = ((aralik(9) <= 6) & (cv2.blur(a, (9, 9)).max(2) < KOYU)).astype(np.uint8)
    tek = cv2.dilate((aralik(25) == 0).astype(np.uint8), np.ones((25, 25), np.uint8))
    return cv2.GaussianBlur((m & (1 - tek)).astype(np.float32), (0, 0), 1.2)


def hazirla(im, en=None, ayar="gorsel", tohum=11):
    """PIL resmi -> kucultulmus (istenirse) ve halkasi onlenmis PIL resmi. Buyutmez."""
    if ayar not in AYAR:
        dur(f"ayar {ayar!r} yok: {', '.join(AYAR)}")
    if im.mode not in ("RGB", "RGBA", "P", "L"):
        dur(f"8 bit renkli resim olmali, gelen {im.mode}")
    if im.mode in ("RGBA", "P") and im.convert("RGBA").getextrema()[3][0] < 255:
        dur("saydam alan var; once zemine yerlestirilmeli")
    im = im.convert("RGB"); W, H = im.size
    if en is not None and not 0 < en <= W:
        dur(f"en {en} gecersiz (1..{W}); buyutme yapilmaz")
    kucuk = en is not None and en < W
    if kucuk:
        h = round(H * en / W); z = np.stack([np.asarray(k.convert("F").resize((en, h), Image.LANCZOS)) for k in im.split()], -1)
    else:
        z = np.asarray(im).astype(np.float32)
    h, w = z.shape[:2]; tam = np.clip(np.round(z), 0, 255).astype(np.uint8); m = gecis_alani(tam)
    if not m.any():
        return Image.fromarray(tam)
    r = np.random.default_rng(tohum); n = np.zeros((h, w), np.float32)
    for s in olcekler(w):
        n += _dalga(r, h, w, s)
    if ayar == "dijital":                                        # en/100'luk bloklarin ortalamasi degismesin: iri leke olmaz, zemin rengi olcusu (kapi.py) etkilenmez
        b = round(w / 100) | 1; n -= cv2.blur(n, (b, b))
    n *= AYAR[ayar] * m
    y = cv2.GaussianBlur(tam, (0, 0), 4).astype(np.float32); p = y.max(2); parlak = np.maximum(y @ np.array([.299, .587, .114], np.float32), .3)
    n *= np.clip(p / 2.5, 0, 1) / parlak                          # zeminin kendi rengi yonunde, parlakliga gore esit
    ince = np.minimum(m * 50, 1)                                 # ince titresim oge kenarina kadar surer
    o = np.empty_like(tam)
    for k in range(3):
        u = r.random((h, w), dtype=np.float32) - (r.random((h, w), dtype=np.float32) if kucuk else .5)   # tam boyda asil titresim zaten var
        o[..., k] = np.clip(np.round(z[..., k] + n * y[..., k] + u * ince), 0, 255)
    return Image.fromarray(o)


def jpg_yaz(im, yol, sinir=19_500_000, dpi=300, kalite=(100, 99, 98, 97, 96, 95)):
    """4:4:4, sinirin altina sigan en yuksek kalite; 95 altina inmez"""
    for q in kalite:
        b = io.BytesIO(); im.save(b, "JPEG", quality=q, subsampling=0, dpi=(dpi, dpi), icc_profile=ICC)
        if b.tell() < sinir:
            with open(yol, "wb") as f:
                f.write(b.getvalue())
            return q
    dur("JPG kalite 95'te bile sinira sigmiyor")


def main(a):
    ayar = "gorsel"
    if "--ayar" in a:
        i = a.index("--ayar"); ayar = "".join(a[i + 1:i + 2]); a = a[:i] + a[i + 2:]
    if len(a) not in (2, 3) or (len(a) == 3 and not a[2].isdigit()):
        dur("kullanim: puruzsuz.py GIRDI.png CIKTI.(jpg|png) [EN] [--ayar dijital|gorsel]")
    uz = os.path.splitext(a[1])[1].lower()
    if uz not in (".png", ".jpg", ".jpeg"):
        dur("cikti .png ya da .jpg olmali")
    im = Image.open(a[0])
    if im.format != "PNG":
        dur("girdi PNG olmali (JPG'de gecis zaten bozulmus)")
    with open(a[0], "rb") as f:
        if f.read(25)[24] > 8:
            dur("16 bit PNG desteklenmiyor")
    o = hazirla(im, int(a[2]) if len(a) == 3 else None, ayar)
    if uz == ".png":
        o.save(a[1], dpi=(300, 300), icc_profile=ICC); q = "PNG"
    else:
        q = jpg_yaz(o, a[1], kalite=(97, 96, 95) if ayar == "gorsel" else (100, 99, 98, 97, 96, 95))
    print(a[1], o.size, q)


if __name__ == "__main__":
    main(sys.argv[1:])
