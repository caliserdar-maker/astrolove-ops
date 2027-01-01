#!/usr/bin/env python3
"""kapi.py testi: gercek uretilmis 5x7 dosya PASS; bozulan her sey FAIL. Tasarim paketi gerekir (depoda yok): TASARIM ortam degiskeni; yoksa cikis 3 (ATLANDI, PASS degil)."""
import copy
import itertools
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
import kapi as K  # noqa: E402
import sahte_siparis as S  # noqa: E402
import uret as U  # noqa: E402

T = Path(os.environ.get("TASARIM", "/yok")).resolve()
if not (T / "sembol_piksel_sha.json").is_file():
    print("test_kapi ATLANDI: TASARIM paketi yok")
    sys.exit(3)
hata = []


def kontrol(ad, o, kalan=None):
    """kalan None: PASS beklenir; degilse o kapinin FAIL vermesi beklenir"""
    f = [k for k, v in o.items() if not v[0]]
    if (kalan is None and f) or (kalan is not None and kalan not in f):
        hata.append(f"{ad}: beklenen {kalan or 'PASS'}, kalan {f}")
    print(f"{'ok ' if not hata or not hata[-1].startswith(ad + ':') else 'HATA'} {ad}: {f}", flush=True)


# 1) harf ayirma: tek harfi farkli isim / mesaj esigin ustunde kalmali
run = T / "standart/SON/kod/run"
en_az = {}
for ad, font, w, ar, ln, px, ciftler in (
        ("isim", run / "Cinzel-VF.ttf", 700, .10, False, 200, [("ANNA", "ANNÁ"), ("LIAM", "LİAM"), ("OLIVIA", "OLIVLA"), ("MIA", "MÍA"), ("QUINN", "OUINN"), ("JOSE", "JOSÉ"), ("EMMA", "FMMA"), ("CHRISTOPHER", "CHRISTOPHEB"),
          ("O'BRIEN", "OBRIEN"), ("ANNE-MARIE", "ANNE MARIE"), ("CEM", "ÇEM"), ("ASA", "ÅSA"), ("ZOE", "ZOË"), ("GINA", "CINA"), ("MAXIMILIAN", "MAXIMILLAN"), ("LARS", "LAPS"), ("ALEXANDRIAA", "ALEXANDRLAA")]),
        ("mesaj", run / "Corm-Italic-VF.ttf", 700, 1.6 / 72, True, 260, [("Forever Ours · June 14, 2024", x) for x in ("Forever Ours · June 14, 2025", "Forever Ours . June 14, 2024", "Forever Ours · June 14. 2024", "Forever 0urs · June 14, 2024",
          "forever Ours · June 14, 2024", "Forever Ours · June 11, 2024", "Forever Ours · Jane 14, 2024", "Forever Ours - June 14, 2024")])):
    for x, y in ciftler:
        l, o = K.leke(K.yazi_maske(x, font, w, ar, ln), K.yazi_maske(y, font, w, ar, ln), px, 4)
        en_az[ad] = min(en_az.get(ad, 9), l)
        if l <= K.E_YAZI and o <= 1:
            hata.append(f"harf ayrilmadi {x} / {y}: {l:.4f} {o:.2f}")
# 2) 78 sembol ve 12 simge birbirinden ayrilmali
def kucult(yol):
    m = K.kirp(K.alfa_maske(yol)); q = 300 / m.shape[0]
    return cv2.resize(m.astype(np.uint8), (max(8, round(m.shape[1] * q)), 300), interpolation=cv2.INTER_AREA) > 0
for klasor, esik, n in (("semboller78", K.E_SEMBOL, 78), ("semboller12", K.E_SIMGE, 12)):
    L = {p.name: kucult(p) for p in sorted((T / klasor).glob("*.png"))}
    if len(L) == n:
        for (x, a), (y, b) in itertools.combinations(L.items(), 2):
            l, o = K.leke(a, b, 300, 3)
            en_az[klasor] = min(en_az.get(klasor, 9), l)
            if l <= esik:
                hata.append(f"cizim ayrilmadi {x} / {y}: {l:.4f}")
    else:
        print(f"not: {klasor} {len(L)} dosya, ayirma denenmedi")
print("en yakin yanlis:", {k: round(v, 4) for k, v in en_az.items()})
# 3) uctan uca 5x7
with tempfile.TemporaryDirectory() as g:
    g = Path(g)
    k = S.kur("PISCES_SCORPIO", olcu="5x7")
    (g / "k.json").write_text(json.dumps(k))
    for a in ([B / "girdi.py", g / "k.json", g / "i.json"], [B / "uret.py", g / "i.json", T, g / "c"]):
        subprocess.run([sys.executable, *map(str, a)], check=True, stdout=subprocess.DEVNULL)
    ad = "AstroLoveArt_Pisces_Scorpio_Midnight_Blue_5x7"
    kontrol("dogru dosya", K.denetle(k, g / "c", T))

    def siparis(**kw):
        return S.kur(**{**dict(cift="PISCES_SCORPIO", olcu="5x7"), **kw})

    def uret_altin(klasor, altin):
        """altin burada zorlanir: 30 Ara'dan beri config butun poster ciftlerini (ve dijitalin cogunu) yeni altina cevirir; eski altinli BOZUK dosya baska turlu uretilemez"""
        subprocess.run([sys.executable, str(B / "girdi.py"), str(g / "k.json"), str(g / "i.json")], check=True, stdout=subprocess.DEVNULL)
        (g / "i.json").write_text(json.dumps({**json.loads((g / "i.json").read_text()), "altin": altin}))
        subprocess.run([sys.executable, str(B / "uret.py"), str(g / "i.json"), str(T), str(klasor)], check=True, stdout=subprocess.DEVNULL)

    kontrol("isim1 tek harf", K.denetle(siparis(isim1="Olivla"), g / "c", T), "isim1")
    kontrol("isim2 aksan", K.denetle(siparis(isim2="Líam"), g / "c", T), "isim2")
    kontrol("isimler yer degismis", K.denetle(siparis(isim1="Liam", isim2="Olivia"), g / "c", T), "isim1")
    kontrol("mesaj yili", K.denetle(siparis(mesaj="Forever Ours · June 14, 2025"), g / "c", T), "mesaj")
    kontrol("siparis baska boy", K.denetle(siparis(olcu="8x10"), g / "c", T), "dosya_adlari")

    def yeniden(ad2, k2, kalan, boz=None, dpi=300, onizle=True, fazla=False):
        """dosyayi (gerekirse bozup) k2 siparisinin adiyla yazar"""
        d = g / "d"
        shutil.rmtree(d, ignore_errors=True); d.mkdir()
        y = G.dosya_adi(G.oku(k2)); a = np.asarray(Image.open(g / "c" / f"{ad}.png")).copy()
        if boz:
            a = boz(a)
        im = Image.open(g / "c" / f"{ad}.png")
        Image.fromarray(a).save(d / f"{y}.png", dpi=(dpi, dpi), icc_profile=im.info["icc_profile"], compress_level=1)
        if onizle:
            U.onizleme(Image.open(g / "c" / f"{ad}.png" if onizle == "asil" else d / f"{y}.png"), d / f"{y}_Preview.jpg", G.oku(k2)["renk"] in ("MB", "BN", "EN"))
        else:
            Image.new("RGB", (1429, 2000), (5, 20, 50)).save(d / f"{y}_Preview.jpg")
        if fazla:
            (d / "x.txt").write_text("x")
        kontrol(ad2, K.denetle(k2, d, T), kalan)

    import uret as U
    yeniden("yeniden yazilan ayni dosya", k, None)
    yeniden("baska cift adiyla", siparis(cift="LEO_SCORPIO"), "cift_sembolu")
    yeniden("baska cift adiyla: simge", siparis(cift="LEO_SCORPIO"), "simge1")
    yeniden("baska renk adiyla", siparis(renk="Emerald Night"), "zemin")
    yeniden("dpi 72", k, "dpi_300", dpi=72)
    yeniden("onizleme baska", k, "onizleme", onizle=False)
    yeniden("fazla dosya", k, "dosya_adlari", fazla=True)

    def kare(y, x, h, w, renk):
        def f(a):
            a[y:y + h, x:x + w] = renk
            return a
        return f

    def aynala(a):
        a[400:1200, 300:1200] = a[400:1200, 300:1200][:, ::-1].copy()
        return a

    def halka(a):
        yy, xx = np.mgrid[0:a.shape[0], 0:a.shape[1]]
        m = np.abs(np.hypot(xx - 750, yy - 900) - 640) < 40
        a[m] = np.clip(a[m].astype(int) + 3, 0, 255)
        return a

    yeniden("altin leke 6 px", k, "aciklanamayan_murekkep", kare(1250, 200, 6, 6, (220, 180, 90)))
    yeniden("kenarda leke", k, "kenar_payi", kare(1000, 0, 8, 4, (220, 180, 90)))
    yeniden("parilti silinmis", k, "parilti_16", kare(230, 70, 50, 50, (0, 5, 15)))
    yeniden("mesaj harfi silinmis", k, "mesaj", kare(1700, 430, 130, 34, (0, 10, 30)))
    yeniden("sembol aynali", k, "cift_sembolu", aynala)
    yeniden("zeminde hafif halka (3 basamak)", k, "zemin", halka, onizle="asil")
    try:                                                   # ayni halka onizlemede: uretim dosyayi yazmadan durur
        U.onizleme(Image.fromarray(halka(np.asarray(Image.open(g / "c" / f"{ad}.png")).copy())), g / "halka.jpg", True)
        raise AssertionError("halkali onizleme yazildi")
    except SystemExit as e:
        assert "kapi" in str(e) and not (g / "halka.jpg").exists(), e
        print("ok  halkali onizleme yazilmiyor")
    yeniden("cember yarim", k, "cember", kare(380, 100, 500, 330, (0, 20, 55)))
    yeniden("yanlis piksel", k, "piksel", lambda a: a[:-1])

    # dijital dosya (halkasiz zemin, 23 Ara): kapali halkali cift; zemin olcusu dokuyu taniyor, dokuyla aciklanamayan fark kalir
    k = siparis(cift="LIBRA_TAURUS", renk="Burgundy Night", teslim="dijital")
    (g / "k.json").write_text(json.dumps(k)); shutil.rmtree(g / "c")
    for a in ([B / "girdi.py", g / "k.json", g / "i.json"], [B / "uret.py", g / "i.json", T, g / "c"]):
        subprocess.run([sys.executable, *map(str, a)], check=True, stdout=subprocess.DEVNULL)
    kontrol("dijital, dogru dosya", K.denetle(k, g / "c", T))
    yol = next(p for p in (g / "c").iterdir() if "Preview" not in p.name)
    asil = Image.open(yol)
    bilgi, asil = dict(dpi=(300, 300), icc_profile=asil.info["icc_profile"], comment=asil.info["comment"], quality=100, subsampling=0), np.asarray(asil).copy()

    def dijital(ad2, kalan, boz):
        Image.fromarray(np.clip(np.round(boz(asil.astype(np.float32))), 0, 255).astype(np.uint8)).save(yol, **bilgi)
        kontrol(ad2, K.denetle(k, g / "c", T), kalan)

    def ton(y, x, h, w, d):
        def f(a):
            a[y:y + h, x:x + w] += d
            return a
        return f

    dijital("dijital yeniden yazilan", None, lambda a: a)
    dijital("dijital: 60 px kare +3", "zemin", ton(1500, 200, 60, 60, 3))
    dijital("dijital: butun dosya 1 basamak koyu", "zemin", lambda a: a - 1)
    dijital("dijital: baska renk zemini", "zemin", lambda a: a[..., ::-1])
    dijital("dijital: dokusu silinmis", "halkasiz_dosya", lambda a: cv2.GaussianBlur(a, (0, 0), 6))
    # dijital dosyada yeni altin (JPG): dogru dosya gecer, eski altinla uretilen dosya yalniz altin_boya'dan kalir
    for renk in ("Burgundy Night", "Light Cream"):
        k = siparis(cift="TAURUS_VIRGO", renk=renk, teslim="dijital")
        for altin in (2, 1):
            k["kalemler"][0]["altin"] = altin
            (g / "k.json").write_text(json.dumps(k)); shutil.rmtree(g / "c")
            uret_altin(g / "c", altin)
            k["kalemler"][0]["altin"] = 2
            kontrol(f"dijital yeni altin {renk}: {'dogru dosya' if altin == 2 else 'eski altinla uretilmis'}", K.denetle(k, g / "c", T), None if altin == 2 else "altin_boya")

    # duz siyah zemin + en kisa isimler (burc simgeleri cemberin acikligina girer); yer, boy, renk ve bicim bozmalari
    # ESKI altin yolu (dijitalde yeni altina gecmemis ciftler hala bununla uretilir): altin_rengi ve altin_tonu sabit araliklari yalniz burada denenir; yeni altin asagida
    cift_altin, G.cift_altin = G.cift_altin, lambda *_: 1
    k = siparis(cift="SCORPIO_TAURUS", renk="Deep Black", isim1="Bo", isim2="Al", mesaj="Always")
    (g / "k.json").write_text(json.dumps(k)); shutil.rmtree(g / "c")
    uret_altin(g / "c", 1)
    assert G.oku(k)["altin"] == 1
    ad = "AstroLoveArt_Scorpio_Taurus_Deep_Black_5x7"
    kontrol("kisa isim, dogru dosya", K.denetle(k, g / "c", T))
    i = G.oku(k)
    yer = K.beklenen_yer(i, T, lambda y, d=1 + .55 * (2240 / 2000 - 1): 1120 + (y - 1000) * d)
    kt = lambda ad, p=8: tuple(round(v * 1500 / 1600) + d for v, d in zip(yer[ad], (-p, -p, p, p)))      # 5x7 pikselinde kutu

    def tasi(adlar, olcek=1.0, dx=0, dy=0):
        def f(a):
            for x0, y0, x1, y1 in map(kt, adlar):
                p = a[y0:y1, x0:x1].copy()
                a[y0:y1, x0:x1] = 0
                p = cv2.resize(p, None, fx=olcek, fy=olcek, interpolation=cv2.INTER_AREA)
                y, x = (y0 + y1 - p.shape[0]) // 2 + dy, (x0 + x1 - p.shape[1]) // 2 + dx
                a[y:y + p.shape[0], x:x + p.shape[1]] = p
            return a
        return f

    def boya(ad2, sira):
        def f(a):
            x0, y0, x1, y1 = kt(ad2)
            a[y0:y1, x0:x1] = a[y0:y1, x0:x1][..., sira]
            return a
        return f

    def kalin_cember(a):
        x0, y0, x1, y1 = kt("sembol", 0)
        s = a[y0:y1, x0:x1].copy()
        a[250:1290] = cv2.dilate(a[250:1290], np.ones((13, 13), np.uint8))
        a[y0 - 12:y1 + 12, x0 - 12:x1 + 12] = 0
        a[y0:y1, x0:x1] = s
        return a

    satir = ["isim1", "isim2", "sonsuzluk", "simge1", "simge2"]
    yeniden("yeniden yazilan kisa isim", k, None)
    yeniden("sembol yari boy", k, "yer_ve_buyukluk", tasi(["sembol"], .5))
    yeniden("sembol 12 piksel kaymis", k, "yer_ve_buyukluk", tasi(["sembol"], 1, 12, 0))
    yeniden("isim satiri 8 piksel solda", k, "yer_ve_buyukluk", tasi(satir, 1, -8, 0))
    yeniden("mesaj kucuk", k, "yer_ve_buyukluk", tasi(["mesaj"], .8))
    yeniden("burc simgesi kucuk", k, "yer_ve_buyukluk", tasi(["simge2"], .8))
    yeniden("mavi isim", k, "altin_rengi", boya("isim1", [2, 1, 0]))
    yeniden("yesil mesaj", k, "altin_rengi", boya("mesaj", [2, 0, 1]))
    def koyu(ad2, q):
        def f(a):
            x0, y0, x1, y1 = kt(ad2)
            a[y0:y1, x0:x1] = (a[y0:y1, x0:x1] * q).astype(np.uint8)
            return a
        return f

    def duz_altin(a):
        x0, y0, x1, y1 = kt("isim2")
        q = a[y0:y1, x0:x1, 1:2] > 70
        a[y0:y1, x0:x1] = q * np.array((212, 160, 55), np.uint8)
        return a

    def yesil_nokta(a):
        for x, y, R in json.loads((T / "standart/SON/kod/p2/parilti8.json").read_text()):
            X, Yy = round(x * 1500 / 1600), round(y * 2100 / 2000)
            a[Yy - 10:Yy + 11, X - 10:X + 11] = 0
            cv2.circle(a, (X, Yy), 4, (0, 200, 0), -1)
        return a

    yeniden("sembol yuzde 25 koyu", k, "altin_tonu", koyu("sembol", .75))
    yeniden("isim yuzde 25 koyu", k, "altin_tonu", koyu("isim1", .75))
    yeniden("golgesiz duz altin isim", k, "altin_tonu", duz_altin)
    yeniden("parilti yerine yesil nokta", k, "parilti_bicim", yesil_nokta)
    yeniden("sonsuzluk yerine cubuk", k, "sonsuzluk", lambda a: kare(*(lambda q: (q[1], q[0], q[3] - q[1], q[2] - q[0]))(kt("sonsuzluk", 0)), (212, 165, 60))(a))
    yeniden("cember kalin", k, "cember", kalin_cember)
    yeniden("cemberde 25 piksel kopukluk", k, "cember", lambda a: kare(340, 740, 60, 25, (0, 0, 0))(a))
    G.cift_altin = cift_altin
    # yeni altin (istek "altin": 2): her oge ayri ayri bu ciftin yeni altiniyla mi. ARIES_SAGITTARIUS + dar isimler: en zor durum (23 Ara incelemesi)
    for renk, isim, cift in (("Midnight Blue", ("Lily", "Will"), "ARIES_SAGITTARIUS"), ("Light Cream", ("Olivia", "Liam"), "PISCES_SCORPIO")):   # eski altina en yakin cift
        def uret(altin, klasor):
            y = siparis(cift=cift, renk=renk, isim1=isim[0], isim2=isim[1])
            y["kalemler"][0]["altin"] = altin
            (g / "k.json").write_text(json.dumps(y)); shutil.rmtree(g / klasor, ignore_errors=True)
            uret_altin(g / klasor, altin)
            return y
        uret(1, "eski")
        k = uret(2, "c")
        ad, yer = G.dosya_adi(G.oku(k)), K.beklenen_yer(G.oku(k), T, lambda y, d=1 + .55 * (2240 / 2000 - 1): 1120 + (y - 1000) * d)
        kontrol(f"yeni altin {renk}", K.denetle(k, g / "c", T))
        eski, yeni = (np.asarray(Image.open(g / d / f"{ad}.png")) for d in ("eski", "c"))
        x0, y0, x1, y1 = kt("sembol", 0)
        dis = np.abs(eski.astype(int) - yeni).max(2) > 0       # degisen piksel yalniz boyanan ogelerde: sembol ve zemin ayni
        if dis[y0:y1, x0:x1].any() or not dis.any():
            hata.append(f"yeni altin {renk}: sembol pikselleri degismis ya da hicbir oge degismemis")
        print(f"not: yeni altin {renk}: degisen piksel {int(dis.sum())}, sembolde {int(dis[y0:y1, x0:x1].sum())}")
        for oge in ("isim1", "isim2", "mesaj", "sonsuzluk", "simge1", "simge2", "cember"):
            def f(a, oge=oge):
                q = np.s_[250:1290, 60:1440] if oge == "cember" else (lambda q: np.s_[q[1]:q[3], q[0]:q[2]])(kt(oge))
                a[q] = eski[q]
                return a
            yeniden(f"yeni altin {renk}: yalniz {oge} eski altin", k, "altin_boya", f)
        yeniden(f"yeni altin {renk}: mavi isim", k, "altin_boya", boya("isim1", [2, 1, 0]))
        yeniden(f"yeni altin {renk}: duz altin isim", k, "altin_boya", lambda a: np.where((np.abs(a.astype(int) - eski[1000, 5]).max(2) > 60)[..., None] & (np.indices(a.shape[:2])[0] > kt("isim2")[1])[..., None] & (np.indices(a.shape[:2])[0] < kt("isim2")[3])[..., None], np.uint8([212, 160, 55]), a))
        def parca(a):                                       # simgenin sol beste biri mavi: ortanca gormez, uzak piksel payi gorur
            q = kt("simge1")
            a[q[1]:q[3], q[0]:q[0] + (q[2] - q[0]) // 5] = a[q[1]:q[3], q[0]:q[0] + (q[2] - q[0]) // 5][..., [2, 1, 0]]
            return a
        yeniden(f"yeni altin {renk}: simgenin bir parcasi mavi", k, "altin_boya" if renk == "Midnight Blue" else "simge1", parca)   # krem zeminde mavi parca sekilden de duser
        if renk == "Midnight Blue":
            yeniden(f"yeni altin {renk}: mesaj yuzde 15 koyu", k, "altin_boya", koyu("mesaj", .85))
    # paketteki tablo bozuk ya da baska ciftinse altin2 durur (LISTE.json ozeti)
    A = g / "A"
    shutil.copytree(T / "standart/ALTIN2", A)
    U.altin_ac(A, "ARIES_LEO"), shutil.copy(A / "tablo/ARIES_LEO.npz", A / "tablo/TAURUS_VIRGO.npz")
    (A / "tablo/LEO_LEO.npz").unlink(missing_ok=True)      # tablosu olmayan cift (pakette artik 78 ciftin hepsi var)
    subprocess.run(["bash", str(T / "standart/SON/kod/kur.sh"), str(g / "kur")], check=True, stdout=subprocess.DEVNULL)
    for c, bek in (("ARIES_LEO", 0), ("TAURUS_VIRGO", 1), ("LEO_LEO", 1)):
        x = subprocess.run([sys.executable, "-c", f"import sys;sys.path.insert(0,{str(A)!r});import altin2;altin2.tablo({c!r})"], env=dict(os.environ, KUR=str(g / "kur/w")), capture_output=True, text=True)
        if (x.returncode != 0) != bool(bek) or (bek and "DUR" not in x.stderr):
            hata.append(f"altin tablosu {c}: cikis {x.returncode} {x.stderr[-200:]}")
print("\n".join(hata) or "test_kapi PASS")
sys.exit(bool(hata))
