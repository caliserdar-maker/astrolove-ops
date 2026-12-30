#!/usr/bin/env python3
"""kapi_hayvan.py testi: gercek uretilmis kedi / kopek posteri PASS; bozulan her sey beklenen kapida FAIL. Tasarim gerekir (depoda yok): TASARIM (paket + yeni altin + semboller78 + semboller12); yoksa cikis 3 (ATLANDI)."""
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
import kapi_hayvan as KH  # noqa: E402
import sahte_siparis as S  # noqa: E402
import uret as U  # noqa: E402

T = Path(os.environ.get("TASARIM", "/yok")).resolve()
if not (T / "uretici/hayvan/ornek.py").is_file():
    print("test_kapi_hayvan ATLANDI: TASARIM paketi yok")
    sys.exit(3)
HATA = []


def uret(*a, olcu="8x10", **kw):
    global SON
    g = Path(tempfile.mkdtemp())
    k = S.kur_hayvan(*a, olcu=olcu, **kw)
    i, SON = G.oku(k), (k, g / "c")
    (g / "i.json").write_text(json.dumps(i))
    subprocess.run([sys.executable, str(B / "uret.py"), str(g / "i.json"), str(T), str(g / "c")], check=True, stdout=subprocess.DEVNULL)
    return i, np.asarray(Image.open(g / "c" / f"{G.dosya_adi(i)}.png")).copy()


def bak(ad, a, i, kalan=None):
    o = KH.olc(a, i, T)
    f = [k for k, v in o.items() if not v[0]]
    ok = not f if kalan is None else kalan in f
    if not ok:
        HATA.append(ad)
    print("ok  " if ok else "HATA", ad, f, "" if ok else {k: o[k] for k in {*f, kalan} if k}, flush=True)


def degis(a, y0, y1, x0, x1, fn):
    """1600 birimde kutu"""
    q = a.shape[1] / 1600
    b, d = a.copy(), np.s_[round(y0 * q):round(y1 * q), round(x0 * q):round(x1 * q)]
    b[d] = fn(b[d])
    return b


bos = lambda p: np.broadcast_to(np.median(p.reshape(-1, 3), 0).astype(np.uint8), p.shape)
oge = lambda p: (np.abs(p.astype(int) - np.median(p.reshape(-1, 3), 0)).max(2) > 60)[..., None]
for x in ("ARIES_LEO", "LEO_LEO", "VIRGO_VIRGO"):
    U.altin_ac(T / "standart/ALTIN2", x)                    # baska cift / baska burc denemelerinin tablosu


def emerald():
    """Emerald Night 5x7, iki isim: 28 Ara'da ince sonsuzluk isareti yanlis alarm veriyordu (kapi_hayvan.tam_boy). Dogru dosya gecer; solmus, koyulmus ya da silinmis oge kalir"""
    i, a = uret("KOPEK", "VIRGO", "VIRGO", renk="Emerald Night", isim1="Lili", isim2="Mia", olcu="5x7")
    bak("emerald 5x7 iki isim dogru", a, i)
    H, g = round(a.shape[0] * 1600 / a.shape[1]), a.shape[1] / 1600
    bek = KH.beklenen(i, T, H, g)[0]
    yesil = np.median(a[:20, :20].reshape(-1, 3), 0)
    for ad, kalan in (("sonsuzluk", "sonsuzluk"), ("isim_sol", "isim_sol"), ("isim_sag", "isim_sag"), ("mesaj", "mesaj")):
        x0, y0, x1, y1 = bek[ad]
        k = (y0 - 10, y1 + 10, x0 - 10, x1 + 10)
        bak(f"emerald 5x7 {ad} silinmis", degis(a, *k, bos), i, kalan)
        bak(f"emerald 5x7 {ad} yuzde 15 koyu", degis(a, *k, lambda p: np.where(oge(p), (p * .85).astype(np.uint8), p)), i, "altin_boya")
        bak(f"emerald 5x7 {ad} yari solmus", degis(a, *k, lambda p: (yesil + (p - yesil) * .5).round().astype(np.uint8)), i, "altin_boya")


emerald()
if "emerald" in sys.argv:                                 # yalniz bu bolum (hizli)
    print("\n".join(HATA) or "test_kapi_hayvan emerald PASS")
    sys.exit(bool(HATA))
for renk in ("Midnight Blue", "Light Cream"):
    i, a = uret("KEDI", "SCORPIO", renk=renk, isim1="Zo\u00e9")
    bak(f"{renk} yalniz kedi dogru", a, i)
    bak("kopek istenmis", a, {**i, "hayvan": "KOPEK"}, "hayvan")
    bak("baska burc", a, {**i, "burc1": "LEO", "cift": "LEO"}, "sembol")
    bak("isimde aksan yok", a, {**i, "isim1": "ZOE"}, "isim")
    bak("mesaj tek harf farkli", a, {**i, "mesaj": "Best friends since 2027"}, "mesaj")
    bak("kedi silinmis", degis(a, 1080, 1420, 650, 960, bos), i, "hayvan")
    bak("kedi aynali", degis(a, 1080, 1420, 660, 940, lambda p: p[:, ::-1]), i, "hayvan")
    bak("kedi 12 birim kaymis", degis(a, 1080, 1420, 640, 1000, lambda p: np.roll(p, 18, 1)), i, "yer_ve_buyukluk")
    bak("kedi mavi", degis(a, 1080, 1420, 640, 960, lambda p: np.where(oge(p), p[..., ::-1], p)), i, "altin_boya")
    bak("kedide kopuk cizgi", degis(a, 1230, 1250, 700, 800, bos), i, "cizim_parcasi")
    bak("burc kalin", degis(a, 440, 960, 500, 1100, lambda p: (cv2.dilate if renk[0] == "M" else cv2.erode)(p, np.ones((25, 25), np.uint8))), i, "sembol")
    bak("burc koyu", degis(a, 440, 960, 500, 1100, lambda p: np.where(oge(p), (p * .8).astype(np.uint8), p)), i, "altin_boya")
    bak("eclips kopuk", degis(a, 220, 270, 770, 830, bos), i, "eclips")
    bak("isim ve mesaj silinmis", degis(a, 1450, 1720, 300, 1300, bos), i, "isim")
    y = KH.yildiz_bul(KH.murekkep(cv2.resize(a, (1600, 2000), interpolation=cv2.INTER_AREA), i["renk"]), np.zeros((2000, 1600), bool))
    x_, y_ = next((v[0], v[1]) for v in y if v[2] < 16)
    bak("parilti eksik", degis(a, y_ - 18, y_ + 18, x_ - 18, x_ + 18, bos), i, "parilti_16")
    bak("fazla leke", degis(a, 1850, 1866, 800, 816, lambda p: np.full_like(p, 128)), i, "parilti_16")
    bak("parilti yerine kare leke", degis(degis(a, y_ - 18, y_ + 18, x_ - 18, x_ + 18, bos), 1850, 1880, 800, 830, lambda p: np.full_like(p, 128)), i, "parilti_bicim")
    bak("parilti hayvanin dibinde", degis(degis(a, y_ - 18, y_ + 18, x_ - 18, x_ + 18, bos), 1250, 1286, 912, 948, lambda p: a[round((y_ - 18) * 1.5):, round((x_ - 18) * 1.5):][:p.shape[0], :p.shape[1]]), i, "parilti_yeri")
    for ad_, tx, ty in (("eclipsin icinde", 800, 330), ("mesajin altinda", 800, 1850)):
        bak("parilti " + ad_, degis(degis(a, y_ - 18, y_ + 18, x_ - 18, x_ + 18, bos), ty, ty + 36, tx, tx + 36, lambda p: a[round((y_ - 18) * 1.5):, round((x_ - 18) * 1.5):][:p.shape[0], :p.shape[1]]), i, "parilti_yeri")
    bak("zeminde halka", degis(a, 700, 1000, 60, 260, lambda p: np.clip(p.astype(int) + (-5 if renk[0] == "L" else 5), 0, 255).astype(np.uint8)), i, "zemin")

    k, c = SON                                             # butun kapi (kapi.denetle): onizleme dogru, halkasiz; baska icerikli onizleme kalir
    o = KH.K.denetle(k, c, T)
    for ad_, ok in (("butun kapi gecti", all(v[0] for v in o.values()) and "halkasiz_onizleme" in o), ("aynali onizleme kalir", None)):
        if ok is None:
            U.onizleme(Image.fromarray(a[:, ::-1]), next(c.glob("*_Preview.jpg")), renk[0] == "M")
            o = KH.K.denetle(k, c, T)
            ok = not o["onizleme"][0] and o["halkasiz_onizleme"][0]
        if not ok:
            HATA.append(ad_)
        print("ok  " if ok else "HATA", ad_, o["onizleme"], flush=True)

    i, a = uret("KOPEK", "VIRGO", "TAURUS", renk=renk, isim1="Milo", isim2="Bego\u00f1a")
    bak(f"{renk} kopek ve sahibi dogru", a, i)
    bak("isimler ters (hayvan ve sahip burclari yer degismis)", a, {**i, "burc1": "TAURUS", "burc2": "VIRGO"}, "isim_sol")
    bak("sag isim farkli", a, {**i, "isim1": "MILA"}, "isim_sag")
    bak("baska cift", a, {**i, "cift": "ARIES_LEO"}, "sembol")
    bak("kedi istenmis", a, {**i, "hayvan": "KEDI"}, "hayvan")
    bak("sonsuzluk silinmis", degis(a, 1495, 1570, 640, 960, lambda p: np.where(True, bos(p), p)), i, "sonsuzluk")
    bak("cift sembolu boyanmis", degis(a, 420, 940, 500, 1100, lambda p: np.where(oge(p), (p * .85).astype(np.uint8), p)), i, "sembol_tonu")
    bak("yalniz hayvan istenmis", a, {**i, "burc2": "", "isim2": "", "cift": "VIRGO"}, "sembol")
# buyuk boy (eni 3200 pikselden baslayarak uretim hayvani 2 kat boyar). PISCES_SCORPIO'nun yeni altini eski altina en yakin olan (24 Ara: 1 kat boyanan beklenen yanlis alarm veriyordu)
i, a = uret("KEDI", "PISCES", "SCORPIO", renk="Light Cream", isim1="Milo", isim2="Anna", olcu="11x14")
bak("buyuk boy, altini eskiye en yakin cift dogru", a, i)
H = round(a.shape[0] * 1600 / a.shape[1])
g = a.shape[1] / 1600
_, _, SK, tv, _ = KH.beklenen(i, T, H, g)
al, (x0, y0, x1, y1) = SK["hayvan"][0], (round(v * g) for v in tv["hayvan"])
with tempfile.TemporaryDirectory() as d_:
    np.savez(f"{d_}/a.npz", hayvan=al, hayvan_genis=SK["hayvan"][1])
    subprocess.run([sys.executable, str(B / "altin_beklenen.py"), str(T), i["cift"], f"{d_}/a.npz", f"{d_}/b.npz"], check=True, stdout=subprocess.DEVNULL)
    boya = dict(np.load(f"{d_}/b.npz"))
kucult = lambda x: cv2.resize(x, (x1 - x0, y1 - y0), interpolation=cv2.INTER_AREA)
A = kucult(al)[..., None]
for ad_, kalan in (("yeni", None), ("eski", "altin_boya")):     # ayni yolla konan yeni altin gecer, eski altin kalir
    c, r = a.copy(), kucult(boya["hayvan_" + ad_].astype(np.float32) * al[..., None]) / np.maximum(A, 1e-3)
    c[y0:y1, x0:x1] = np.where(A > .9, r, c[y0:y1, x0:x1]).clip(0, 255).round().astype(np.uint8)
    bak(f"buyuk boy, hayvan {ad_} altinla", c, i, kalan)
bak("buyuk boy, hayvan koyu", degis(a, 1080 + (H - 2000) // 2, 1420 + (H - 2000) // 2, 640, 960, lambda p: np.where(oge(p), (p * .85).astype(np.uint8), p)), i, "altin_boya")
print("\n".join(HATA) or "test_kapi_hayvan PASS")
sys.exit(bool(HATA))
