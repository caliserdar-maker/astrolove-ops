#!/usr/bin/env python3
"""kapi_tek.py testi: gercek uretilmis tek burc posteri PASS; bozulan her sey beklenen kapida FAIL. Tasarim gerekir (depoda yok): TASARIM (paket + semboller78 + semboller12); yoksa cikis 3 (ATLANDI)."""
import copy
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

B = Path(__file__).resolve().parent
sys.path.insert(0, str(B))
import girdi as G  # noqa: E402
import kapi_tek as KT  # noqa: E402
import sahte_siparis as S  # noqa: E402
import uret as U  # noqa: E402

T = Path(os.environ.get("TASARIM", "/yok")).resolve()
if not (T / "uretici/tek_uret.py").is_file():
    print("test_kapi_tek ATLANDI: TASARIM paketi yok")
    sys.exit(3)
HATA = []
U.altin_ac(T / "standart/ALTIN2", "VIRGO_VIRGO")          # "baska burc" ornekleri kapida Basak tablosunu arar


def uret(burc, renk, boy, isim, nt, kova=False, kat=1):
    g = Path(tempfile.mkdtemp())
    i = G.oku(S.kur(burc, renk, boy, "baski", isim, "", nt))
    if kova:                                              # girdi.py'nin tek_burc_kova_buyuk anahtariyla ekledigi alan (test_girdi)
        i["kova"] = 1
    (g / "i.json").write_text(json.dumps(i))
    kod = [str(B / "uret.py")] if kat == 1 else ["-c", f"import runpy, sys; sys.argv.pop(0); sys.path.insert(0, {str(B)!r}); import kova_sembol as K; K.KALIN *= {kat}; runpy.run_path(sys.argv[0], run_name='__main__')", str(B / "uret.py")]
    subprocess.run([sys.executable, *kod, str(g / "i.json"), str(T), str(g / "c")], check=True, stdout=subprocess.DEVNULL)
    return i, np.asarray(Image.open(next((g / "c").glob("*.png")))).copy()


def bak(ad, a, i, kalan=None):
    olc = KT.olc_yeni if kalan in (None, "altin_boya") else KT.olc      # olc_yeni ayni olcumler + boya karsilastirmasi (yavas): yalniz gereken ornekte
    f = [k for k, v in olc(a, i, T).items() if not v[0]]
    ok = not f if kalan is None else kalan in f
    if not ok:
        HATA.append(ad)
    print("ok  " if ok else "HATA", ad, f, flush=True)


for renk, k in (("Midnight Blue", "MB"), ("Pure White", "PW")):
    i, a = uret("SCORPIO", renk, "8x10", "Olivia", "October 28")
    g = a.shape[1] / 1600
    H = round(a.shape[0] / g)
    bek, cy = KT.beklenen(i, T, H)
    kut = {ad: [round(v * g) for v in (e[0] - 9, e[1] - 9, e[2] + 9, e[3] + 9)] for ad, (e, _) in bek.items()}
    zem = lambda d: np.median(a[d].reshape(-1, 3), axis=0).astype(np.uint8)

    def parca(ad):
        x0, y0, x1, y1 = kut[ad]
        return np.s_[y0:y1, x0:x1]

    def degis(fn):
        b = a.copy()
        fn(b)
        return b

    def sil(ad):
        def f(b):
            b[parca(ad)] = zem(parca(ad))
        return f

    def takas(b):                                          # iki cift sembolu yer degistirir (yanlis sira)
        x, y = parca("halka_ARIES"), parca("halka_LEO")
        cx, cy_ = [((kut[n][0] + kut[n][2]) // 2, (kut[n][1] + kut[n][3]) // 2) for n in ("halka_ARIES", "halka_LEO")]
        px, py = a[x].copy(), a[y].copy()
        sil("halka_ARIES")(b), sil("halka_LEO")(b)
        for p, c in ((px, cy_), (py, cx)):
            y0, x0 = c[1] - p.shape[0] // 2, c[0] - p.shape[1] // 2
            b[y0:y0 + p.shape[0], x0:x0 + p.shape[1]] = p

    def kaydir(ad, dx, dy):
        def f(b):
            x0, y0, x1, y1 = kut[ad]
            p = a[y0:y1, x0:x1].copy()
            sil(ad)(b)
            b[y0 + dy:y1 + dy, x0 + dx:x1 + dx] = p
        return f

    def buyut(ad, q):
        def f(b):
            x0, y0, x1, y1 = kut[ad]
            p = cv2.resize(a[y0:y1, x0:x1], None, fx=q, fy=q, interpolation=cv2.INTER_AREA)
            sil(ad)(b)
            y, x = (y0 + y1 - p.shape[0]) // 2, (x0 + x1 - p.shape[1]) // 2
            b[y:y + p.shape[0], x:x + p.shape[1]] = p
        return f

    def boya(ad, rgb):
        def f(b):
            d = parca(ad)
            m = np.abs(a[d].astype(int) - zem(d)).max(2) > 60
            b[d][m] = rgb
        return f

    bak(f"{k} dogru dosya", a, i)
    for ad, deg in (("baska isim", {"isim1": "OLIVLA"}), ("isim farkli harf", {"isim1": "OLÍVIA"})):
        bak(f"{k} {ad}", a, {**i, **deg}, "isim")
    bak(f"{k} baska not", a, {**i, "mesaj": "October 29"}, "not")
    bak(f"{k} baska burc", a, {**i, "cift": "VIRGO"}, "orta")
    bak(f"{k} baska burcun halkasi", a, {**i, "cift": "VIRGO"}, "halka_LEO")
    bak(f"{k} istenmeyen not", a, {**i, "mesaj": ""}, "aciklanamayan_murekkep")
    bak(f"{k} istenmeyen isim", a, {**i, "isim1": ""}, "aciklanamayan_murekkep")
    bak(f"{k} yazisiz istendi, yazili basildi", a, {**i, "isim1": "", "mesaj": ""}, "aciklanamayan_murekkep")
    bak(f"{k} not eksik", degis(sil("not")), i, "not")
    bak(f"{k} halka sembolu eksik", degis(sil("halka_PISCES")), i, "halka_PISCES")
    bak(f"{k} iki halka sembolu yer degistirmis", degis(takas), i, "halka_ARIES")
    bak(f"{k} isim 8 birim kaymis", degis(kaydir("isim", round(8 * g), 0)), i, "yer_ve_buyukluk")
    bak(f"{k} halka sembolu 5 birim kaymis", degis(kaydir("halka_LEO", 0, round(5 * g))), i, "yer_ve_buyukluk")
    bak(f"{k} orta burc %5 kucuk", degis(buyut("orta", .95)), i, "yer_ve_buyukluk")
    bak(f"{k} halka sembolu duz renk", degis(boya("halka_LEO", (212, 160, 56))), i, "halka_tonu")
    bak(f"{k} halka sembolu gumus", degis(boya("halka_LEO", (150, 150, 150))), i, "halka_tonu")
    bak(f"{k} isim gumus", degis(boya("isim", (150, 150, 150))), i, "altin_boya")
    bak(f"{k} isim duz altin", degis(boya("isim", (212, 160, 56))), i, "altin_boya")
    bak(f"{k} orta burc duz altin", degis(boya("orta", (212, 160, 56))), i, "altin_boya")

    def daire(b):                                          # 3'lu setin dairesi tek satilan posterde OLMAMALI
        x0, y0, x1, y1 = kut["halka_LEO"]
        cv2.circle(b, ((x0 + x1) // 2, (y0 + y1) // 2), round(103 * g), (212, 160, 56), round(5 * g), cv2.LINE_AA)
    bak(f"{k} set dairesi", degis(daire), i, "aciklanamayan_murekkep")

    def leke(b):
        b[round(300 * g):round(304 * g), round(300 * g):round(304 * g)] = (212, 160, 56)
    bak(f"{k} 4 birimlik yabanci leke", degis(leke), i, "aciklanamayan_murekkep")
    def kare(ad, n, ek=False):
        """sembolun cizgisinde n birimlik silik (ek=False) ya da kutusunun bos kosesinde n birimlik yabanci altin"""
        def f(b):
            x0, y0, x1, y1 = kut[ad]
            m = np.abs(a[y0:y1, x0:x1].astype(int) - zem(np.s_[y0:y1, x0:x1])).max(2) > 60
            r = round(n * g)
            u = cv2.distanceTransform((~m).astype(np.uint8) if ek else m.astype(np.uint8), cv2.DIST_L2, 5)
            y, x = np.unravel_index(u.argmax(), u.shape)
            s = np.s_[max(0, y0 + y - r // 2):y0 + y - r // 2 + r, max(0, x0 + x - r // 2):x0 + x - r // 2 + r]
            b[s] = (212, 160, 56) if ek else np.median(a[y0:y1, x0:x1][~m], axis=0)
        return f
    for ad, n in (("orta", 14), ("halka_LEO", 12)):
        bak(f"{k} {ad}: cizgide {n} birimlik silik", degis(kare(ad, n)), i, "sembol_parcasi")
    for ad, n in (("orta", 6), ("halka_LEO", 6)):
        bak(f"{k} {ad}: yaninda {n} birimlik yabanci altin", degis(kare(ad, n, True)), i, "sembol_parcasi")
    x, y, R = json.loads((T / "uretici/parilti_tek.json").read_text())[3]
    d = np.s_[round((y * H / 2000 - 2 * R) * g):round((y * H / 2000 + 2 * R) * g), round((x - 2 * R) * g):round((x + 2 * R) * g)]
    bak(f"{k} yildiz eksik", degis(lambda b: b.__setitem__(d, zem(d))), i, "parilti_16")
    bak(f"{k} eclips kopuk", degis(lambda b: b.__setitem__(np.s_[round((cy - 420) * g):round((cy - 396) * g), round(790 * g):round(810 * g)], zem(np.s_[round((cy - 460) * g):round((cy - 430) * g), round(790 * g):round(810 * g)]))), i, "eclips")
    bak(f"{k} zemin 4 basamak farkli", np.clip(a.astype(int) + (-4 if k == "PW" else 4), 0, 255).astype(np.uint8), i, "zemin")
for b, r, o, n, m in (("AQUARIUS", "Emerald Night", "5x7", "", ""), ("SAGITTARIUS", "Light Cream", "5x7", "Çağla", ""), ("GEMINI", "Burgundy Night", "5x7", "", "Born to shine")):
    bak(f"dogru dosya {b} {r} {o}", *reversed(uret(b, r, o, n, m)))
for kova in (False, True):                                # buyuk Kova-Kova sembolu (30 Ara 2026): kapi istenen boyu arar, oburunu gecirmez
    i, a = uret("AQUARIUS", "Pure White", "8x10", "Olivia", "February 6", kova)
    bak(f"Kova sembolu {'buyuk' if kova else 'eski'} dogru dosya", a, i)
    ters = {k: v for k, v in i.items() if k != "kova"} if kova else {**i, "kova": 1}
    bak(f"Kova sembolu {'eski' if kova else 'buyuk'} istendi, oburu basildi", a, ters, "yer_ve_buyukluk")
for kat, neden in ((1, None), (0, "kova_kalinlik"), (2, "kova_kalinlik")):       # boy ayni, cizgi hic kalin degil / iki kat kalin
    i, a = uret("AQUARIUS", "Pure White", "8x10", "Olivia", "February 6", True, kat)
    bak(f"Kova sembolu cizgi payi {kat} kat", a, i, neden)
print("test_kapi_tek", "FAIL" if HATA else "PASS")
sys.exit(1 if HATA else 0)
