#!/usr/bin/env python3
"""Halkasiz zemin testi: puruzsuz.py + zemin_kontrol.py + uret.py kaydi + kapi.py (tasarim paketi ve ag GEREKMEZ; zemin formulle kurulur, cizim taklit edilir).
Bilinen kotu: islenmemis dijital JPG, sonradan kucultulmus ya da ustune islenmemis poster yapistirilmis dosya kapida kalir. Bilinen iyi: uret.py ciktisi gecer; baski PNG'si cizimle piksel piksel ayni."""
import json
import sys
import tempfile
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kapi as KP  # noqa: E402
import puruzsuz as P  # noqa: E402
import uret as U  # noqa: E402
import zemin_kontrol as Z  # noqa: E402

hata = []
ZEMIN = {"MB": ((1, 27, 73), (1, 3.18, 8.11)), "BN": ((54, 3, 11), (6, .7, 2)), "EN": ((1, 48, 36), (.7, 5.33, 4.24))}      # magaza standardi: merkez, kenar
W, H, SERIT, HALKA = 2400, 3000, np.s_[2300:2420, 600:1800], (1200, 2000)      # halka 2000 satirlik islem diliminin sinirinda


def t(ad, ok, not_=""):
    print("ok  " if ok else "HATA", ad, not_, flush=True)
    if not ok:
        hata.append(ad)


def duzgun(k, w, h, *_):
    """magaza zemini benzeri isikli gecis (ondalikli)"""
    y, x = np.mgrid[0:h, 0:w].astype(np.float32)
    g = np.exp(-((((x + .5) / w - .5) ** 2 + (((y + .5) / h - .43) * h / w) ** 2) / .21))[..., None]
    m, e = (np.array(v, np.float32) for v in ZEMIN[k])
    return e + g * (m - e)


def poster(k):
    """zemin + tek piksellik titresim + altin serit + kalin altin halka (ici de zemin: Boga, Terazi, O)"""
    r = np.random.default_rng(1)
    a = np.clip(np.round(duzgun(k, W, H) + r.random((H, W, 3), dtype=np.float32) - r.random((H, W, 3), dtype=np.float32)), 0, 255).astype(np.uint8)
    a[SERIT] = (212, 150, 50)
    cv2.circle(a, HALKA, 160, (212, 150, 50), 40)
    return a


def durur(ad, f):
    try:
        f()
        t(f"DUR: {ad}", False)
    except SystemExit as e:
        t(f"DUR: {ad}", str(e).startswith("DUR"), str(e)[:70])


U.sembol_denetle = U.harf_denetle = lambda *_: None
KP.beklenen_zemin = duzgun


def zemin_farki(a, k, teslim="dijital"):
    """kapi.py zemin olcusu (gercek zemin_bloklari): altinsiz bloklarda en buyuk fark, ici ve disi"""
    h = round(H * KP.OW / W)
    A, B = KP.zemin_bloklari(a, {"renk": k, "teslim": teslim}, None, h)
    m = np.zeros((H, W), np.uint8)
    m[SERIT] = 1
    cv2.circle(m, HALKA, 160, 1, 40)
    m = cv2.dilate(cv2.resize(m, (KP.OW, h), interpolation=cv2.INTER_NEAREST), np.ones((25, 25), np.uint8))
    m = m[:h // 16 * 16].reshape(h // 16, 16, KP.OW // 16, 16).any((1, 3))
    return round(float(np.abs(A - B).max(2)[~m].max()), 2)


KP.olc = lambda *_: {}                                       # cizim taklit: oge olcumleri test_kapi.py'de
for k, ad in (("MB", "Midnight Blue"), ("BN", "Burgundy Night"), ("EN", "Emerald Night")):
    a = poster(k)
    im = Image.fromarray(a)
    U.ciz = lambda *_, im=im: (im, lambda p, y: p.save(y, dpi=(300, 300), icc_profile=P.ICC, compress_level=1))
    i = dict(cift="ARIES_LEO", olcu="8x10", renk=k, renk_ad=ad.replace(" ", "_"), isim1="A", isim2="B", mesaj="C", altin=1)
    KP.oku = lambda s: {**i, "teslim": s["teslim"]}
    with tempfile.TemporaryDirectory() as g:
        g = Path(g)
        for tes in ("dijital", "baski"):
            (g / "i.json").write_text(json.dumps({**i, "teslim": tes}))
            U.main([g / "i.json", g, g / tes])
            o = KP.denetle({"teslim": tes}, g / tes, g)
            t(f"{k} {tes}: kapi hepsi gecti", all(v[0] for v in o.values()) and ("halkasiz_dosya" in o) == (tes == "dijital") and "halkasiz_onizleme" in o, o.get("halkasiz_dosya", o["halkasiz_onizleme"])[1])
        n = f"AstroLoveArt_Aries_Leo_{i['renk_ad']}_8x10"
        dij, bas, on = g / "dijital" / f"{n}.jpg", g / "baski" / f"{n}.png", g / "baski" / f"{n}_Preview.jpg"
        d = np.asarray(Image.open(dij)).astype(np.float32)
        t(f"{k}: baski PNG'si cizimle piksel piksel ayni", np.array_equal(np.asarray(Image.open(bas)), a))
        t(f"{k}: isik ve renk ayni (100 px blok ortalamasi en cok .6 basamak)", (lambda b: np.abs(b(d) - b(a)).max() <= .6)(lambda x: x[:1800].astype(np.float32).reshape(18, 100, 24, 100, 3).mean((1, 3))))
        t(f"{k}: altin serit ayni (en cok 2 basamak JPG payi)", np.abs(d[SERIT][4:-4, 4:-4] - (212, 150, 50)).max() <= 2)
        t(f"{k}: onizleme 1600x2000", Image.open(on).size == (1600, 2000))
        S = KP.E_ZEMIN["dijital"]
        z = zemin_farki(d.astype(np.uint8), k)
        t(f"{k}: dijital zemin olcusu gecer (halkanin ici dahil)", z <= S * .75, (z, S))
        for bad, f in (("60 px kare +3", lambda x: np.concatenate([x[:900], np.concatenate([x[900:960, :500], x[900:960, 500:560] + 3, x[900:960, 560:]], 1), x[960:]])), ("butun dosya x .93", lambda x: x * .93),
                       ("baska renk", lambda x: x[..., ::-1]), ("dokusuz halka ici", lambda x: x + (lambda q: q * (a - x))(cv2.circle(np.zeros((H, W), np.float32), HALKA, 130, 1, -1)[..., None]))):
            b = zemin_farki(np.clip(np.round(f(d)), 0, 255).astype(np.uint8), k)
            t(f"{k}: {bad} zemin olcusunde kalir", b > S, b)
        t(f"{k}: baski zemin olcusu dokusuz beklenenle", zemin_farki(a, k, "baski") <= KP.E_ZEMIN["baski"] < zemin_farki(d.astype(np.uint8), k, "baski"))
        for bad, q in (("ters", a[::-1]), ("yazi seridi silinmis", np.where((np.arange(H) // 60 == 38)[:, None, None] | (np.arange(H) // 60 == 39)[:, None, None], a[:, :1], a))):      # tek poster onizlemesi baska icerikle
            y = on.read_bytes()
            U.onizleme(Image.fromarray(q.astype(np.uint8)), on, True)
            o = KP.denetle({"teslim": "baski"}, g / "baski", g)
            t(f"{k}: onizleme {bad} kapida kalir", not o["onizleme"][0] and o["halkasiz_onizleme"][0], o["onizleme"][1])
            on.write_bytes(y)
        # bilinen kotu
        im.save(dij, quality=95, subsampling=0, dpi=(300, 300), icc_profile=P.ICC)
        o = KP.denetle({"teslim": "dijital"}, g / "dijital", g)
        t(f"{k}: islenmemis dijital JPG kapida kalir (halka)", not o["halkasiz_dosya"][0] and "halka" in o["halkasiz_dosya"][1][0] and o["halkasiz_onizleme"][0], o["halkasiz_dosya"][1])
        with Image.open(on) as x:
            y = x.resize((1200, 1500), Image.LANCZOS)
            y.info["comment"] = x.info["comment"]
            t(f"{k}: sonradan kucultulen dosya kapida kalir", not Z.kontrol(y)["gecti"])
            y = x.convert("RGB")
            y.paste(im.resize((300, 375)), (100, 100))
            y.info["comment"] = x.info["comment"]
            t(f"{k}: ustune islenmemis poster yapistirilan dosya kapida kalir", not Z.kontrol(y)["gecti"])
        durur(f"{k} hazirlanmamis resim kaydedilmez", lambda: P.kaydet(im, str(g / "x.jpg")))
        durur(f"{k} ikinci kez uygulanmaz", lambda: P.hazirla(Image.open(on)))
for ad, renk in (("siyah", (0, 0, 0)), ("krem", (251, 246, 234)), ("beyaz", (255, 255, 255))):
    b = np.zeros((1500, 1200, 3), np.uint8) + np.array(renk, np.uint8)
    b[700:760, 300:900] = (212, 150, 50)
    o = P.hazirla(Image.fromarray(b))
    t(f"{ad} zemin degismez", np.array_equal(np.asarray(o), b))
# altin kenar onizlemede duz (BOX tam kat olmayan boyda dalgalandiriyordu)
def dalga(im):
    g = (np.asarray(im.convert("L"), np.float32) - 60) / 140
    y = np.arange(200, 1800)
    v = np.array([a - 8 + g[b, a - 8:a + 8].sum() for a, b in zip((im.width * .25 + y * .3).astype(int), y)])
    return round(float(np.abs(v - np.polyval(np.polyfit(y, v, 1), y)).max()), 2)


for w, h in ((1500, 2100), (3300, 4200)):
    X, Y = np.meshgrid(np.arange(w, dtype=np.float32), np.arange(h, dtype=np.float32))
    e = Image.fromarray((60 + 140 * np.clip(w * .25 + Y * .3 - X, 0, 1)).astype(np.uint8)).convert("RGB")
    boy = round(w * 2000 / h), 2000
    d = dalga(U.kucult(e, boy)), dalga(e.resize(boy, Image.BOX))
    t(f"kucultmede kenar duz ({w}x{h}): sapma < 0.2 px; bilinen kotu BOX", d[0] < .2 <= d[1], d)
x = Image.fromarray(poster("MB")[:1500, :1200])
t("ayni girdi ayni cikti", np.array_equal(np.asarray(P.hazirla(x)), np.asarray(P.hazirla(x))))
durur("16 bit", lambda: P.hazirla(Image.new("I;16", (9, 9))))
durur("buyutme", lambda: P.hazirla(x, 9999))
print("test_puruzsuz", "FAIL" if hata else "PASS")
sys.exit(1 if hata else 0)
