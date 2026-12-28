#!/usr/bin/env python3
"""Sahte siparislerle toplu deneme (28 Ara 2026; dort-taslak-deneme.yml). Isimler uydurma; Drive'a, Etsy'ye, basiciya yazmaz.
deneme78.py tel|hayvan DILIM DILIM_SAYISI TASARIM : her sahte siparis gercek uretim + gercek kapi; dogru dosya gecmeli, bozulmus dosya kalmali. Cikis 1: beklenmeyen sonuc."""
import itertools
import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

S = Path(__file__).resolve().parent
sys.path.insert(0, str(S))
import girdi as G  # noqa: E402
import kapi as K  # noqa: E402
import ozel as O  # noqa: E402
import ozel_kapi as OK  # noqa: E402
import sahte_siparis as SS  # noqa: E402

BURC = "ARIES TAURUS GEMINI CANCER LEO VIRGO LIBRA SCORPIO SAGITTARIUS CAPRICORN AQUARIUS PISCES".split()
CIFT = sorted("_".join(sorted(c)) for c in itertools.combinations_with_replacement(BURC, 2))
RENK = ("Midnight Blue", "Burgundy Night", "Emerald Night", "Deep Black", "Light Cream", "Pure White")
AD = [("Olivia", "Liam"), ("Al", "Bo"), ("Zoë", "José"), ("Christopher", "Anna-Maria"), ("Jacqueline", "Max")]
MESAJ = ("Best friends since 2021", "Forever Ours", "You are my sunshine, all day long", "Home is where Luna is")
KUCUK, BUYUK = ("5x7", "8x10", "A4"), ("11x14", "12x16", "12x18", "16x20", "A3", "16x24", "18x24", "A2")


def isler(tur):
    if tur == "tel":
        return [(c, r, AD[(n + m) % 5]) for n, c in enumerate(CIFT) for m, r in enumerate(RENK)]
    L = [(("KEDI", "KOPEK")[(n + m) % 2], c, RENK[(n + 3 * m) % 6], o, AD[(n + m) % 5], MESAJ[n % 4])
         for n, c in enumerate(CIFT) for m, o in enumerate((KUCUK[n % 3], BUYUK[n % 8]))]
    return L + [(h, b, RENK[(n + m) % 6], (KUCUK[n % 3], BUYUK[n % 8])[m], AD[n % 5], MESAJ[n % 4]) for n, b in enumerate(BURC) for m, h in enumerate(("KEDI", "KOPEK"))]


def uret(betik, k, T, g):
    i = G.oku(k)
    (g / "i.json").write_text(json.dumps(i))
    r = subprocess.run([sys.executable, str(S / betik), str(g / "i.json"), str(T), str(g / "o")], capture_output=True, text=True)
    return i, None if r.returncode == 0 else (r.stdout + r.stderr)[-200:]


def bozuk_sembol(i, T, K_, g):
    """kucuk sembolun rengi bozulur: koyu, gumus, yesilimsi. Donus: yakalanmayanlar"""
    p = next(K_.glob("*Lock_Screen_Left.jpg"))
    im = Image.open(p)
    a0, ham = np.asarray(im.convert("RGB")), p.read_bytes()
    y, x = np.ogrid[:a0.shape[0], :a0.shape[1]]
    m = (np.hypot(x - 720, y - 2354.6) <= 146) & OK.altin(a0, i["renk"])
    kacan = []
    for ad, f in (("koyu", lambda q: q * .8), ("gumus", lambda q: np.repeat(q.mean(1, keepdims=True), 3, 1)), ("yesil", lambda q: q * (.75, 1.1, 1.))):
        a = a0.astype(np.float32).copy()
        a[m] = f(a[m])
        Image.fromarray(a.clip(0, 255).astype(np.uint8)).save(p, "JPEG", quality=95, subsampling=0, icc_profile=im.info.get("icc_profile"), dpi=(300, 300))
        if OK.ikitelefon(i, T, K_)["sol: kucuk sembol rengi"][0]:
            kacan.append(ad)
    p.write_bytes(ham)
    return kacan


def isim_olc(dilim, sayi, T):
    """isim altininin rengi ciftin sembolune gore ne kadar oynuyor: 78 cift, siyah zemin, en parlak ve en koyu olculen isimler. Yalniz sayi yazar"""
    T = Path(T).resolve()
    for c in CIFT[dilim::sayi]:
        for ad in (("Zizi", "Max"), ("Jacqueline", "Oscar")):
            with tempfile.TemporaryDirectory() as g_:
                g = Path(g_)
                b1, b2 = (b.capitalize() for b in c.split("_"))
                i, h = uret("ozel_uret.py", {"receipt_id": 1, "kaynak": "sahte", "kalemler": [O.kalem("ikitelefon", [b1, ad[0], b2, ad[1], "Deep Black"])]}, T, g)
                if h:
                    print("URETIM", c, h)
                    continue
                a = np.concatenate([np.asarray(Image.open(next((g / "o").glob(f"*_{y}.jpg"))).convert("RGB")) for y in ("Left", "Right")], 1)
                m = cv2.erode(OK.altin(a, "DB").astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
                q = []
                for bolge in ((slice(2540, 2700), slice(0, 1440)), (slice(2540, 2700), slice(1440, 2880)), (slice(1400, 2500), slice(1000, 1880))):
                    v = a[bolge][m[bolge]]
                    q += [np.median(v, 0).round().astype(int).tolist(), v.mean(0).round(1).tolist()]
                print("OLCU", c, *ad, json.dumps(q), flush=True)
    return 0


def main(tur, dilim, sayi, T):
    T, hata, fark = Path(T).resolve(), 0, []
    L = isler(tur)
    if tur == "tel":                                       # bir cift tek dilimde
        L = [x for x in L if CIFT.index(x[0]) % sayi == dilim]
    else:
        L = L[dilim::sayi]
    for x in L:
        t = time.time()
        with tempfile.TemporaryDirectory() as g_:
            g = Path(g_)
            if tur == "tel":
                c, r, ad = x
                b1, b2 = (b.capitalize() for b in c.split("_"))
                k = {"receipt_id": 1, "kaynak": "sahte", "kalemler": [O.kalem("ikitelefon", [b1, ad[0], b2, ad[1], r])]}
                i, h = uret("ozel_uret.py", k, T, g)
                o = OK.ikitelefon(i, T, g / "o") if h is None else {"uretim": (False, h)}
            else:
                h_, c, r, olcu, ad, mesaj = x
                b1, _, b2 = c.partition("_")
                k = SS.kur_hayvan(h_, b1, b2, renk=r, olcu=olcu, isim1=ad[0], isim2=ad[1] if b2 else "", mesaj=mesaj)
                i, h = uret("uret.py", k, T, g)
                o = K.denetle(k, g / "o", T) if h is None else {"uretim": (False, h)}
            f = {a: v[1] for a, v in o.items() if not v[0]}
            if tur == "tel" and not f:
                for a, v in o.items():
                    if a.endswith("sembol rengi"):
                        fark.append(max(abs(p - q) for p, q in zip(*v[1])))
                if r in ("Midnight Blue", "Light Cream"):
                    f = {f"YAKALANMADI {q}": None for q in bozuk_sembol(i, T, g / "o", g)}
        hata += bool(f)
        print("FAIL" if f else "ok  ", *x[:4], repr(f)[:500] if f else "", round(time.time() - t), flush=True)
    print(f"TOPLAM {len(L)} deneme, {hata} hata", f"; sembol rengi farki en cok {max(fark)} (sinir 30)" if fark else "")
    return hata > 0


if __name__ == "__main__":
    sys.exit(isim_olc(int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]) if sys.argv[1] == "isim" else main(sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]))
