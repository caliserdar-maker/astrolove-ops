#!/usr/bin/env python3
"""kapi_set.py testi: gercek uretilmis 3'lu ve 2'li set PASS; bozulan her sey beklenen kapida FAIL. Tasarim gerekir (depoda yok): TASARIM (paket + yeni altin + semboller78 + semboller12); yoksa cikis 3 (ATLANDI)."""
import json
import os
import shutil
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
import kapi_set as KS  # noqa: E402
import sahte_siparis as S  # noqa: E402
import uret as U  # noqa: E402

T = Path(os.environ.get("TASARIM", "/yok")).resolve()
if not (T / "uretici/set_uret.py").is_file():
    print("test_kapi_set ATLANDI: TASARIM paketi yok")
    sys.exit(3)
HATA = []
U.altin_ac(T / "standart/ALTIN2", "ARIES_LEO")               # "baska cift" denemesinin tablosu


def uret(*a, **kw):
    g = Path(tempfile.mkdtemp())
    i = G.oku(S.kur_set(*a, olcu="8x10", **kw))
    (g / "i.json").write_text(json.dumps(i))
    subprocess.run([sys.executable, str(B / "uret.py"), str(g / "i.json"), str(T), str(g / "c")], check=True, stdout=subprocess.DEVNULL)
    return i, g / "c", [np.asarray(Image.open(g / "c" / f"{G.dosya_adi(i)}_{n}_{p}.png")).copy() for n, p in enumerate(G.SET_PANO[i["set"]], 1)]


def sonuc(ad, o, kalan):
    f = [k for k, v in o.items() if not v[0]]
    ok = not f if kalan is None else kalan in f
    if not ok:
        HATA.append(ad)
    print("ok  " if ok else "HATA", ad, f, "" if ok else {k: o[k] for k in f}, flush=True)


def bak(ad, a, i, n, kalan=None):
    sonuc(ad, KS.olc(a, i, T, n), kalan)


def degis(a, y0, y1, x0, x1, fn):
    """poster eni cinsinden kutu (y: dikey birim 0-1.25)"""
    W = a.shape[1]
    b, d = a.copy(), np.s_[round(y0 * W):round(y1 * W), round(x0 * W):round(x1 * W)]
    b[d] = fn(b[d])
    return b


for renk, b1, b2 in (("Midnight Blue", "VIRGO", "TAURUS"), ("Light Cream", "SCORPIO", "PISCES")):
    i, c, P = uret(b1, b2, renk)
    sol, orta, sag = P
    for n in range(3):
        bak(f"{renk} dogru pano {n + 1}", P[n], i, n)
    zemin = lambda p: np.broadcast_to(np.median(p.reshape(-1, 3), 0).astype(np.uint8), p.shape)
    bak("sol ve sag yer degismis", sag, i, 0, "burc")
    bak("isimler ters", sol, {**i, "isim1": i["isim2"], "isim2": i["isim1"]}, 0, "isim")
    bak("burclar ters", sol, {**i, "burc1": b2, "burc2": b1}, 0, "burc")
    bak("isim tek harf farkli", sol, {**i, "isim1": "OLIVLA"}, 0, "isim")
    bak("mesaj tek harf farkli", orta, {**i, "mesaj": "Two Signs, One Bend"}, 1, "mesaj")
    bak("baska cift sembolu", orta, {**i, "cift": "ARIES_LEO"}, 1, "sembol")
    bak("hilal ters tarafta", sol, i, 2, "cizgi")
    bak("hilal silinmis", degis(sol, .15, .95, .1, .16, zemin), i, 0, "cizgi")
    bak("cember kopuk", degis(orta, .15, .22, .48, .52, zemin), i, 1, "cizgi")
    bak("hilal kalin", degis(sol, .3, .85, .1, .2, lambda p: (cv2.dilate if renk[0] == "M" else cv2.erode)(p, np.ones((13, 13), np.uint8))), i, 0, "aciklanamayan_murekkep")
    bak("burc aynali", degis(sol, .38, .74, .3, .7, lambda p: p[:, ::-1]), i, 0, "burc")
    bak("burc 15 px kaymis", degis(sol, .38, .74, .3, .7, lambda p: np.roll(p, 15, 1)), i, 0, "yer_ve_buyukluk")
    bak("cift sembolu boyanmis", degis(orta, .33, .8, .3, .7, lambda p: np.where((np.abs(p.astype(int) - np.median(p.reshape(-1, 3), 0)).max(2) > 60)[..., None], (p * .8).astype(np.uint8), p)), i, 1, "sembol_tonu")
    koyu = lambda p: (np.abs(p.astype(int) - np.median(p.reshape(-1, 3), 0)).max(2) > 60)[..., None]
    bak("cemberin alt yarisi mavi", np.where(koyu(orta) & ((np.arange(orta.shape[0]) > .6 * orta.shape[1])[:, None, None]) & ((np.abs(np.arange(orta.shape[1]) / orta.shape[1] - .5) > .25)[None, :, None]) & ((np.arange(orta.shape[0]) < orta.shape[1])[:, None, None]), np.uint8([120, 120, 220]), orta), i, 1, "altin_boya")
    for ad_, p, n in (("burc", sol, 0), ("cift sembolu", orta, 1)):
        W = p.shape[1]
        ys, xs = np.nonzero(cv2.erode(koyu(p)[..., 0].astype(np.uint8), np.ones((9, 9), np.uint8))[round(.4 * W):round(.75 * W), round(.33 * W):round(.67 * W)])
        yy, xx = np.ogrid[:p.shape[0], :W]
        m = np.hypot(yy - ys[len(ys) // 2] - round(.4 * W), xx - xs[len(xs) // 2] - round(.33 * W)) < 10 / 1600 * W
        bak(f"{ad_}: cizgide 10 birim delik", np.where(m[..., None], np.median(p[round(.8 * W):round(.9 * W), round(.4 * W):round(.6 * W)].reshape(-1, 3), 0).astype(np.uint8), p), i, n, "sembol_parcasi")
    bak("isim mavi", degis(sol, 1.02, 1.1, .3, .7, lambda p: p[..., ::-1]), i, 0, "altin_boya")
    bak("mesaj koyu", degis(orta, 1.02, 1.12, .2, .8, lambda p: (p * .8).astype(np.uint8)), i, 1, "altin_boya")
    bak("hilal duz altin", np.where((np.abs(sol.astype(int) - np.median(sol[:40].reshape(-1, 3), 0)).max(2) > 70)[..., None] & (np.arange(sol.shape[1]) < .33 * sol.shape[1])[None, :, None], np.uint8([212, 160, 55]), sol), i, 0, "altin_boya")
    bak("fazla leke", degis(sol, .2, .21, .5, .51, lambda p: np.full_like(p, 128)), i, 0, "aciklanamayan_murekkep")
    bak("zeminde halka", degis(sag, .3, .6, .05, .25, lambda p: np.clip(p.astype(int) - 5 if renk[0] == "L" else p.astype(int) + 5, 0, 255).astype(np.uint8)), i, 2, "zemin")
    y = json.loads((T / "uretici/yildiz_set.json").read_text())["UC2"][0]
    bak("parilti eksik", degis(sag, y[1] / 1600 - .012, y[1] / 1600 + .012, y[0] / 1600 - .012, y[0] / 1600 + .012, zemin), i, 2, "parilti_16")
    if renk == "Midnight Blue":                             # koyu sette onizleme halkasiz zeminle; ortak aractan gecmeyen kalir (Serdar 23 Ara)
        mo = c / f"{G.dosya_adi(i)}_Preview.jpg"
        sonuc("koyu set, klasor dogru", KS.denetle(i, c, T), None)
        with Image.open(mo) as x:
            x.convert("RGB").copy().save(mo, "JPEG", quality=98, subsampling=0, comment=b"")
        sonuc("onizleme ortak aractan gecmemis", KS.denetle(i, c, T), "halkasiz_onizleme")

# dosya duzeyi (krem set)
k, ad = S.kur_set(b1, b2, renk, olcu="8x10"), G.dosya_adi(i)
kapi = lambda: KS.denetle(G.oku(k), c, T)
sonuc("klasor dogru", kapi(), None)
yol = [c / f"{ad}_{n}_{p}.png" for n, p in enumerate(G.SET_PANO[3], 1)]
yedek = c.parent / "y"
for ad_, boz, bek in (("onizlemede panolar yer degismis", lambda: __import__("uret").set_onizleme([yol[2], yol[1], yol[0]], c / f"{ad}_Preview.jpg"), "onizleme"),
                      ("sol ve sag dosya yer degismis", lambda: (yol[0].rename(c / "x"), yol[2].rename(yol[0]), (c / "x").rename(yol[2])), "1_Left.burc"),
                      ("eksik pano", yol[1].unlink, "dosya_adlari"), ("fazla dosya", lambda: (c / "x.png").write_text("x"), "dosya_adlari"),
                      ("72 dpi", lambda: Image.open(yol[0]).save(yol[0], dpi=(72, 72)), "1_Left.dpi_300"), ("baska boy", lambda: Image.open(yol[2]).resize((2000, 2500)).save(yol[2], dpi=(300, 300)), "3_Right.piksel")):
    shutil.rmtree(yedek, ignore_errors=True), shutil.copytree(c, yedek)
    boz()
    sonuc(ad_, kapi(), bek)
    shutil.rmtree(c), shutil.copytree(yedek, c)
# onizleme: panolari birbirine en cok benzeyen setler (krem Ikizler + Oglak, ayni burc) ve silinmis isim
for b1, b2 in (("GEMINI", "CAPRICORN"), ("LEO", "LEO")):
    i, c, P = uret(b1, b2, "Light Cream")
    yol, x = [c / f"{G.dosya_adi(i)}_{n}_{p}.png" for n, p in enumerate(G.SET_PANO[3], 1)], c.parent / "x.jpg"
    U.set_onizleme(yol[::-1], x)
    sonuc(f"{b1} {b2} krem: onizleme dogru", {"onizleme": KS.onizleme(yol, c / f"{G.dosya_adi(i)}_Preview.jpg")}, None)
    sonuc(f"{b1} {b2} krem: sol ve sag ters", {"onizleme": KS.onizleme(yol, x)}, "onizleme")
    Image.fromarray(degis(P[0], 1.0, 1.13, .2, .8, lambda p: np.full_like(p, (251, 246, 234)))).save(c.parent / "e.png", compress_level=1)
    U.set_onizleme([c.parent / "e.png", *yol[1:]], x)
    sonuc(f"{b1} {b2} krem: isim silinmis", {"onizleme": KS.onizleme(yol, x)}, "onizleme")

# --- 2'li set: hilal, burc, isim, altta kucuk eclips icinde cift sembolu
for renk, b1, b2 in (("Emerald Night", "SCORPIO", "PISCES"), ("Pure White", "TAURUS", "VIRGO")):
    i, c, (sol, sag) = uret(b1, b2, renk, isim1="Zo\u00e9", isim2="Bego\u00f1a", n=2)
    W = sol.shape[1]
    zemin = lambda p: np.broadcast_to(np.median(p.reshape(-1, 3), 0).astype(np.uint8), p.shape)
    oge = lambda p: (np.abs(p.astype(int) - np.median(p.reshape(-1, 3), 0)).max(2) > 60)[..., None]
    bak(f"2'li {renk} dogru sol", sol, i, 0), bak(f"2'li {renk} dogru sag", sag, i, 2)
    bak("2'li yer degismis", sag, i, 0, "burc")
    bak("2'li isimler ters", sol, {**i, "isim1": i["isim2"], "isim2": i["isim1"]}, 0, "isim")
    bak("2'li aksan yok", sol, {**i, "isim1": "ZOE"}, 0, "isim")
    bak("2'li aksan silinmis", degis(sag, 1.085, 1.115, .3, .7, zemin), i, 2, "isim")
    bak("2'li baska cift sembolu", sol, {**i, "cift": "ARIES_LEO"}, 0, "sembol")
    bak("2'li hilal silinmis", degis(sag, .3, .7, .82, .92, zemin), i, 2, "cizgi")
    bak("2'li kucuk eclips kopuk", degis(sol, .905, .925, .47, .53, zemin), i, 0, "cizgi")
    e = np.s_[round(.88 * W):round(1.07 * W), round(.4 * W):round(.6 * W)]
    bak("2'li kucuk eclips ve sembol yok", degis(sol, .88, 1.07, .4, .6, zemin), i, 0, "cizgi")
    ic = np.hypot(*(np.mgrid[:sol.shape[0], :W] - np.array([.99 * W, .5 * W])[:, None, None]))[..., None] / W
    bak("2'li kucuk sembol yok", np.where(ic < .06, np.median(sol[e].reshape(-1, 3), 0).astype(np.uint8), sol), i, 0, "sembol")
    bak("2'li kucuk eclipste mavi altin", np.where(oge(sol) & (ic > .06) & (ic < .09), sol[..., ::-1], sol), i, 0, "altin_boya")
    bak("2'li kucuk sembol boyanmis", np.where(oge(sol) & (ic < .06), (sol * .75).astype(np.uint8), sol), i, 0, "sembol_tonu")
    bak("2'li kucuk sembol ve eclips 5 px kaymis", degis(sag, .88, 1.07, .38, .62, lambda p: np.roll(p, 8, 1)), i, 2, "yer_ve_buyukluk")
    bak("2'li fazla leke", degis(sol, .2, .21, .5, .51, lambda p: np.full_like(p, 128)), i, 0, "aciklanamayan_murekkep")
    k, ad = S.kur_set(b1, b2, renk, "8x10", "Zo\u00e9", "Bego\u00f1a", n=2), G.dosya_adi(i)
    sonuc("2'li klasor dogru", KS.denetle(G.oku(k), c, T), None)
    a, b = (c / f"{ad}_{x}.png" for x in ("1_Left", "2_Right"))
    U.set_onizleme([b, a], c / f"{ad}_Preview.jpg"), sonuc("2'li onizlemede yer degismis", KS.denetle(G.oku(k), c, T), "onizleme")
    a.rename(c / "x"), b.rename(a), (c / "x").rename(b), sonuc("2'li dosyalar yer degismis", KS.denetle(G.oku(k), c, T), "1_Left.burc")
    b.unlink(), sonuc("2'li eksik pano", KS.denetle(G.oku(k), c, T), "dosya_adlari")
# sembolun kutusu kucuk eclipse degen ciftler
for b1, b2, renk in (("LEO", "CANCER", "Midnight Blue"), ("LEO", "SAGITTARIUS", "Emerald Night"), ("CANCER", "ARIES", "Deep Black"), ("CAPRICORN", "CANCER", "Pure White")):
    i, c, (sol, sag) = uret(b1, b2, renk, isim1="Al", isim2="Bo", n=2)
    bak(f"2'li {b1} {b2} dogru sol", sol, i, 0), bak(f"2'li {b1} {b2} dogru sag", sag, i, 2)
    W = sol.shape[1]
    y, x = np.ogrid[:sol.shape[0], :W]
    p = np.where((np.hypot(y - .99 * W, x - .5 * W) < .02 * W)[..., None], np.uint8([200, 150, 60]), sol)
    bak(f"2'li {b1} {b2} kucuk sembolde fazla parca", p, i, 0, "sembol_parcasi")
print("\n".join(HATA) or "test_kapi_set PASS")
sys.exit(bool(HATA))
