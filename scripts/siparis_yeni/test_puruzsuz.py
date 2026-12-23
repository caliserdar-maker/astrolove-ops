#!/usr/bin/env python3
"""puruzsuz.py + uret.py dijital kaydi testi (tasarim paketi ve ag GEREKMEZ; zemin burada formulle kurulur, cizim taklit edilir).
Bilinen kotu: duzeltmesiz dijital JPG kucultulunce halkali. Bilinen iyi: uret.py'nin yazdigi dijital JPG halkasiz; baski PNG'si cizimle piksel piksel ayni."""
import json
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import puruzsuz as P  # noqa: E402
import uret as U  # noqa: E402

hata = []


def t(ad, ok, not_=""):
    print("ok  " if ok else "HATA", ad, not_, flush=True)
    if not ok:
        hata.append(ad)


def gecis(W, H):
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    return np.exp(-(((x / W - .5) ** 2 + ((y / H - .43) * H / W) ** 2) / .21))[..., None]


def zemin(W, H):
    """mavi zemin benzeri gecis + tek piksellik titresim (asil cizim gibi)"""
    r = np.random.default_rng(1)
    z = np.array([.7, 3.2, 8.], np.float32) + gecis(W, H) * np.array([.3, 23.8, 65.], np.float32)
    return np.clip(np.round(z + r.random(z.shape) - r.random(z.shape)), 0, 255).astype(np.uint8)


def halka(im, en=1200):
    """kucultulmus resimde, gecisin degerine gore ortalanmis sapmanin buyuklugu (basamak). Halka: esit deger cizgisi boyunca hep ayni yone sapma."""
    a = np.asarray(im.resize((en, round(im.height * en / im.width)), Image.LANCZOS)).astype(np.float32)[..., 2]
    g = gecis(en, a.shape[0])[..., 0]
    b = (g * 65 * 8).astype(int)                              # 1/8 basamaklik dilimler
    m = np.zeros(a.shape, bool)
    m[en // 10:-en // 10, en // 10:-en // 10] = True          # kenarlar disinda, yalniz bos zemin
    m[round(OGE[0] * en / W) - 8:round(OGE[1] * en / W) + 8] = False
    n = np.bincount(b[m], minlength=521)
    f = np.bincount(b[m], (a - g * 65 - 8)[m], minlength=521) / np.maximum(n, 1)
    f = f[n > 300]
    return float((f - np.convolve(np.pad(f, 8, "edge"), np.ones(17) / 17, "valid")).std())


W, H, OGE = 2400, 3000, (2300, 2420)
a = zemin(W, H)
a[OGE[0]:OGE[1], 600:1800] = (212, 150, 50)                   # altin serit
im = Image.fromarray(a)
siyah, krem = Image.new("RGB", (900, 1200)), Image.new("RGB", (900, 1200), (251, 246, 234))

o = np.asarray(P.hazirla(im, ayar="dijital"))
t("altin serit ayni", np.array_equal(o[OGE[0]:OGE[1], 600:1800], a[OGE[0]:OGE[1], 600:1800]))
t("siyah ve krem zemin ayni", all(np.array_equal(np.asarray(P.hazirla(x, ayar="dijital")), np.asarray(x)) for x in (siyah, krem)))
b = W // 100
blok = lambda x: x[:H // b * b, :W // b * b].astype(np.float32).reshape(H // b, b, W // b, b, 3).mean((1, 3))
t("en/100'luk blok ortalamasi (zemin rengi) en cok 0.6 basamak oynar", np.abs(blok(o) - blok(a)).max() <= .6, round(float(np.abs(blok(o) - blok(a)).max()), 2))
t("ayni girdi ayni cikti", np.array_equal(o, np.asarray(P.hazirla(im, ayar="dijital"))))
for ad, f in (("16 bit", lambda: P.hazirla(Image.new("I;16", (9, 9)))), ("bilinmeyen ayar", lambda: P.hazirla(im, ayar="x")), ("buyutme", lambda: P.hazirla(im, 9999))):
    try:
        f()
        t(f"DUR: {ad}", False)
    except SystemExit as e:
        t(f"DUR: {ad}", str(e).startswith("DUR"))

# uret.py uctan uca (cizim taklit)
U.sembol_denetle = U.harf_denetle = lambda *_: None
U.ciz = lambda *_: (im, lambda p, y: p.save(y, dpi=(300, 300), compress_level=1))
i = dict(cift="ARIES_LEO", olcu="8x10", renk="MB", renk_ad="Midnight_Blue", isim1="A", isim2="B", mesaj="C")
with tempfile.TemporaryDirectory() as g:
    g = Path(g)
    U.jpg_yaz(im, g / "eski.jpg")
    for tes in ("dijital", "baski"):
        (g / "i.json").write_text(json.dumps({**i, "teslim": tes}))
        U.main([g / "i.json", g, g / tes])
    dij = next(p for p in (g / "dijital").iterdir() if "Preview" not in p.name)
    bas = next(p for p in (g / "baski").iterdir() if "Preview" not in p.name)
    e, y = halka(Image.open(g / "eski.jpg")), halka(Image.open(dij))
    t("bilinen kotu: duzeltmesiz dijital JPG halkali", e > .08, round(e, 3))
    t("uret.py dijital JPG'si halkasiz", y < e * .6, round(y, 3))
    t("dijital: JPG, ayni piksel, 300 dpi, renk profili", (lambda j: j.format == "JPEG" and j.size == im.size and round(j.info["dpi"][0]) == 300 and bool(j.info.get("icc_profile")))(Image.open(dij)))
    t("baski PNG'si cizimle piksel piksel ayni", bas.suffix == ".png" and np.array_equal(np.asarray(Image.open(bas)), a))
print("test_puruzsuz", "FAIL" if hata else "PASS")
sys.exit(1 if hata else 0)
