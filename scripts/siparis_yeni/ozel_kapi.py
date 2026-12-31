#!/usr/bin/env python3
"""Kisiye ozel DIJITAL urunlerin son kontrolu (24 Ara 2026): yalniz musteriye gidecek dosyalari acar, uretim kodunu cagirmaz. Siparis burada YENIDEN okunur.
Kullanim: ozel_kapi.py ISTEK.json TASARIM CIKTI_KLASORU KAPI.json KISISEL.json      cikis 0 = PASS. Ekrana isim, tarih, cevap yazilmaz."""
import datetime
import functools
import hashlib
import io
import json
import re
import subprocess
import sys
import tempfile
import unicodedata
import zipfile
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ozel  # noqa: E402
import pdf_kapi  # noqa: E402
import takvim_kapi  # noqa: E402
from kapi import alfa_maske, beklenen_zemin, leke, yazi_maske  # noqa: E402
from zemin_kontrol import kontrol as zemin_kontrol  # noqa: E402

EBG = Path(__file__).resolve().parents[2] / "assets/fonts/EBGaramond-Italic.ttf"      # dijital takvim kapaginin alt satiri
SINIR = 20_000_000                                         # Etsy: dosya basina 20 MB, en cok 5 dosya, ad en cok 70 harf


def altin(a, renk):
    """altin (ve acik zeminde koyu yazi) maskesi"""
    return a.min(2) < 200 if renk in ("LC", "PW") else a.max(2) > 90


def ayni(m, r, yuk=200, tol=3):
    """(gecti, olcu): sekil beklenenle ayni mi. Olcum: ozel_kapi testi"""
    parca, oran = leke(m, r, yuk, tol)
    return parca <= .003 and oran <= 1, (round(parca, 5), round(oran, 2))


def uzaklik(sekil, cx, cy):
    """her pikselin (cx, cy) merkezine uzakligi ve tepeden acisi (0-180 derece)"""
    y, x = np.ogrid[:sekil[0], :sekil[1]]
    return np.hypot(x - cx, y - cy), np.degrees(np.abs(np.arctan2(x - cx, cy - y)))


def yay(m, cx, cy, R, pay, uc):
    """(gecti, olcu, yayin kapladigi alan): incelerek biten altin yay tepeden iki yana kesintisiz gider ve uc derecede biter (1,5 derece pay)"""
    d, t = uzaklik(m.shape, cx, cy)
    h = np.abs(d - R) <= pay
    y, x = np.nonzero(m & h)
    son = []
    for yan in (x < cx, x >= cx):
        v = np.histogram(t[y, x][yan], bins=np.arange(0, 180.5, .5))[0] > 0
        son.append(float(np.argmin(v)) / 2 if not v.all() else 180.)
    return max(abs(u - uc) for u in son) <= 1.5, son, h & (t <= uc + 2)


def renk_ayni(a, m, bek, pay=30, ic=5):
    """maskenin ic pikselleri (kenar yumusamasi haric) beklenen renkte mi"""
    k = cv2.erode(m.astype(np.uint8), np.ones((ic, ic), np.uint8)) > 0
    r = np.median(a[k], 0) if k.sum() > 50 else np.array([999] * 3)
    return bool(np.abs(r - np.array(bek)).max() <= pay), [round(float(v)) for v in r]


def cizim_rengi(a, m, q, renk, T, pay=30, ic=5):
    """maskenin ic pikselleri, ayni cizimin (q: renk x saydamlik + saydamlik) AYNI boya kucultulmus halinin renginde mi. Sabit hedef yaniltiyordu: altin sirtta parlak, kenarda koyudur;
    ince cizgi (kucuk Ikizler + Basak sembolu, kisa isim) yalniz parlak sirtiyla olculur, dogru dosya 41'e kadar fark verirdi (28 Ara, 78 cift)"""
    y, x = np.nonzero(m)
    if x.size < 50:
        return False, None
    kutu = (slice(y.min(), y.max() + 1), slice(x.min(), x.max() + 1))
    m = m[kutu]
    q = cv2.resize(q, m.shape[::-1], interpolation=cv2.INTER_AREA)
    k = cv2.erode(cv2.copyMakeBorder(m.astype(np.uint8), 5, 5, 5, 5, cv2.BORDER_CONSTANT), np.ones((ic, ic), np.uint8))[5:-5, 5:-5] > 0
    if k.sum() <= 50:
        return False, None
    c = beklenen_zemin(renk, 9, 9, T)[4, 4]
    r, b = np.median(a[kutu][k], 0), np.median((q[..., :3] + (1 - q[..., 3:]) * c)[k], 0)
    return bool(np.abs(r - b).max() <= pay), ([round(float(v)) for v in r], [round(float(v)) for v in b])


def sembol_rengi(a, m, T, cift, renk, pay=30):
    return cizim_rengi(a, m, sembol_cizimi(str(T / f"semboller78/{cift}_ana.png")), renk, T, pay)


@functools.lru_cache(None)
def isim_cizimi(T, cift, isim):
    """isim, bu ciftin altiniyla (kapinin kendi cizimi; altin_beklenen.py)"""
    al = yazi_maske(isim, T / "standart/SON/kod/run/Cinzel-VF.ttf", 700, .10, esik=None)
    y, x = np.nonzero(al > 128)
    al = al[y.min() - 9:y.max() + 10, x.min() - 9:x.max() + 10].astype(np.float32) / 255
    with tempfile.TemporaryDirectory() as g:
        np.savez(f"{g}/a.npz", isim=al, isim_genis=0)
        subprocess.run([sys.executable, str(Path(__file__).with_name("altin_beklenen.py")), str(T), cift, f"{g}/a.npz", f"{g}/b.npz"], check=True, stdout=subprocess.DEVNULL)
        r = np.load(f"{g}/b.npz")["isim_yeni"].astype(np.float32)
    return np.dstack([r * al[..., None], al])[9:-9, 9:-9]


@functools.lru_cache(4)
def sembol_cizimi(yol):
    """onayli cizim, cevresindeki bosluk atilmis: renk x saydamlik + saydamlik"""
    q = np.asarray(Image.open(yol).convert("RGBA")).astype(np.float32)
    y, x = np.nonzero(q[..., 3] > 128)
    q = q[y.min():y.max() + 1, x.min():x.max() + 1]
    q[..., 3] /= 255
    q[..., :3] *= q[..., 3:]
    return q


ALTIN_RENK, ISIM_KOYU = {True: (210, 148, 38), False: (210, 148, 38)}, (1, 27, 73)      # siparis altininin ortanca rengi (acik / koyu zemin); acik zeminde isim koyu lacivert

KOYU = {"LC": (1, 27, 73), "PW": (1, 27, 73)}
YAZI_RENK = {"MB": (1, 27, 73), "BN": (54, 3, 11), "EN": (1, 48, 36), "DB": (0, 0, 0), **KOYU}                    # PDF urunlerinde siparis renginin koyu yazisi


TEL_PAY = 20           # Iki Telefon'da altinin renk payi. 30'du: bir ciftte beste bir koyulmus sembol geciyordu (28 Ara). Dogru dosyada en cok 16 fark (468 deneme: 78 cift x 6 renk, kosu 52276637744)


def isim_rengi(a, m, T, cift, isim, renk):
    """koyu zeminde isim: kendi ciziminden en cok TEL_PAY uzak VE onaylanan altina genis sinirla (50; dogru dosyada en cok 37, kosu 52276637744) yakin. Ikincisi uretimin boya tablosundan bagimsizdir: tablo bozulursa cizim de onunla kayar"""
    o, r = cizim_rengi(a, m, isim_cizimi(T, cift, isim), renk, T, TEL_PAY)
    g, h = renk_ayni(a, m, ALTIN_RENK[False], 50)
    return o and g, (r, h)


def ikitelefon(i, T, K):
    """Iki kilit ekrani + ana ekran. Yerler onayli tasarimin olculeri (genis yay, 23 Ara 17:30): buyuk yay, kucuk yay + sembol, isim, iki ekranda birlesen buyuk sembol; bunlarin disinda yildizdan buyuk iz kalmaz"""
    B = "_".join(b.capitalize() for b in i["cift"].split("_"))
    ad = {s: f"AstroLoveArt_{B}_{n}.jpg" for s, n in (("sol", "Lock_Screen_Left"), ("sag", "Lock_Screen_Right"), ("ana", "Home_Screen"))}
    rm = "AstroLoveArt_Lock_Screens_Read_Me.pdf"
    o = {"dosyalar": ({p.name for p in K.iterdir()} == {*ad.values(), rm}, sorted(p.name for p in K.iterdir()))}
    if not o["dosyalar"][0]:
        return o
    o["kilavuz"] = ((K / rm).read_bytes() == (T / "dijital-50-fikir/ornekler/iki-telefon-tek-sembol/SON" / rm).read_bytes(), None)
    A, renk, S = {}, i["renk"], alfa_maske(str(T / f"semboller78/{i['cift']}_ana.png"))
    acik = renk in ("LC", "PW")
    for s, n in ad.items():
        im = Image.open(K / n)
        o[f"{s}: 1440 x 3700 JPG, renk profili, ic not yok"] = (im.format == "JPEG" and im.size == (1440, 3700) and im.mode == "RGB" and bool(im.info.get("icc_profile")) and "comment" not in im.info, im.size)
        z = zemin_kontrol(im, isaret=False)
        o[f"{s}: zemin halkasiz"] = (z["gecti"] or (acik and z["neden"].startswith("olculemedi")), {k: z[k] for k in ("halka", "leke", "kum")})   # acik zemin tek renk
        A[s] = np.asarray(im.convert("RGB"))
    if any(a.shape != (3700, 1440, 3) for a in A.values()):
        return o
    Z = beklenen_zemin(renk, 360, 925, T)                  # ana ekranin zemini; kilit ekranlari 2880 x 3700 tek zeminin iki yarisi
    Z2 = beklenen_zemin(renk, 720, 925, T)
    for s, z in (("sol", Z2[:, :360]), ("sag", Z2[:, 360:]), ("ana", Z)):
        k = cv2.resize(A[s], (360, 925), interpolation=cv2.INTER_AREA).astype(np.float32)
        bos = cv2.dilate(altin(A[s], renk).astype(np.uint8), np.ones((25, 25), np.uint8))[2::4, 2::4] == 0
        f = np.abs(cv2.blur(k, (9, 9)) - cv2.blur(z, (9, 9))).max(2)[cv2.erode(bos.astype(np.uint8), np.ones((9, 9), np.uint8)) > 0]
        o[f"{s}: zemin secilen renk"] = (f.size > 100_000 and float(np.percentile(f, 99.5)) <= 1, (f.size, round(float(np.percentile(f, 99.5)), 2) if f.size else None))
    M = {s: altin(a, renk) for s, a in A.items()}
    J, JA = np.concatenate([M["sol"], M["sag"]], 1), np.concatenate([A["sol"], A["sag"]], 1)
    E = [yazi_maske(i[k], T / "standart/SON/kod/run/Cinzel-VF.ttf", 700, .10) for k in ("isim1", "isim2")]
    E = [e[:, np.flatnonzero(e.any(0))[0]:np.flatnonzero(e.any(0))[-1] + 1] for e in E]
    olcek = min(140 / 300, *(1080 / e.shape[1] for e in E))                     # iki isim ayni boyda: en cok 140, uzun isim 1080 pikselde kuculur
    bos = J.copy()                                                              # bilinen ogeler silindikce geriye buyuk sembol kalir
    for n, (s, e) in enumerate(zip(("sol", "sag"), E)):
        sat, cx = np.flatnonzero(e.any(1)), 720 + 1440 * n
        w, y0, y1 = e.shape[1] * olcek, 2655 + (sat[0] - 600) * olcek, 2655 + (sat[-1] + 1 - 600) * olcek
        kutu = (slice(round(y0 - 14), round(y1 + 14)), slice(round(cx - w / 2 - 14), round(cx + w / 2 + 14)))
        m = J[kutu]
        o[f"{s}: isim"] = ayni(m, e, 120, 3)
        y, x = np.nonzero(m)
        yer = [round(float(v)) for v in (x.min() - 14, x.max() + 15 - m.shape[1], y.min() - 14, y.max() + 15 - m.shape[0])] if x.size else [99] * 4
        o[f"{s}: isim yeri ve boyu"] = (max(map(abs, yer)) <= 6, yer)
        o[f"{s}: isim rengi"] = renk_ayni(JA[kutu], m, ISIM_KOYU) if acik else isim_rengi(JA[kutu], m, T, i["cift"], i[f"isim{n + 1}"], renk)
        bos[kutu] = False
        g, olcu, alan = yay(J, cx, 2354.6, 165.2, 7, 130)
        o[f"{s}: kucuk yay"] = (g, olcu)
        bos[alan] = False
        d = uzaklik(J.shape, cx, 2354.6)[0] <= 146
        o[f"{s}: kucuk sembol"] = ayni(J & d, S)
        o[f"{s}: kucuk sembol rengi"] = sembol_rengi(JA, J & d, T, i["cift"], renk, TEL_PAY)
        bos[d] = False
    g, olcu, alan = yay(J, 1440, 2697, 1470, 14, 66.3)
    o["buyuk yay"] = (g, olcu)
    bos[alan] = False
    B_ = buyuk(bos)
    o["buyuk sembol iki ekranda birlesir, baska iz yok"] = ayni(B_, S, 400, 4)
    o["buyuk sembol rengi"] = sembol_rengi(JA, B_, T, i["cift"], renk, TEL_PAY)
    a, b = M["sol"][1180:2510, -4:], M["sag"][1180:2510, :4]     # birlesme: kenardaki altin, obur ekranin ilk 4 sutununda ayni satirda (3 px pay)
    g = lambda x: np.convolve(x.any(1), np.ones(7), "same") > 0
    f = int((a[:, -1] & ~g(b)).sum() + (b[:, 0] & ~g(a)).sum())
    o["dikis"] = (f <= 3 and bool(a[:80, -1].any()) and bool(a[80:, -1].any() or b[80:, 0].any()), (f, int(a[:, -1].sum()), int(b[:, 0].sum())))
    g, olcu, alan = yay(M["ana"], 720, 2300, 300, 9, 131.5)
    o["ana: yay"] = (g, olcu)
    d = uzaklik(M["ana"].shape, 720, 2300)[0] <= 262
    o["ana: sembol"] = ayni(M["ana"] & d, S)
    o["ana: sembol rengi"] = sembol_rengi(A["ana"], M["ana"] & d, T, i["cift"], renk, TEL_PAY)
    o["ana: isim yok, baska iz yok"] = (not buyuk(M["ana"] & ~d & ~alan).any(), None)
    return o


def sik(t):
    """karsilastirma icin: aralikli dizilmis buyuk harfli satir PDF'ten "CHRI STOPHER" gibi bosluklu okunabilir"""
    return re.sub(r"\s+", "", t).casefold()


def buyuk(m):
    """yildizdan (en cok 75 piksel) buyuk parcalar"""
    n, e, st, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8))
    return np.isin(e, np.flatnonzero(np.r_[False, st[1:, 4] > 110]))


def dosya_ad(t):
    """isim -> dosya adindaki hali (aksansiz; paket.py ile ayni sonuc)"""
    return re.sub(r"[^A-Za-z0-9]+", "", unicodedata.normalize("NFKD", ozel.latin_harf(t)))


def isim_olc(a, e, sol, taban, px, renk, koyu=None, yazi=None):
    """resimde beklenen yerdeki isim: (sekil ve yer dogru mu, renk dogru mu, kapladigi kutu). e: yazi_maske (300 px, taban satiri 600)"""
    acik, k = renk in ("LC", "PW") if koyu is None else koyu, px / 300
    y, x = np.nonzero(e)
    e = e[:, x.min():x.max() + 1]
    kutu = (slice(round(taban + (y.min() - 600) * k - 12), round(taban + (y.max() + 1 - 600) * k + 12)), slice(round(sol - 12), round(sol + e.shape[1] * k + 12)))
    m = altin(a[kutu], renk)
    v, u = np.nonzero(m)
    yer = [int(q) for q in (u.min() - 12, u.max() + 13 - m.shape[1], v.min() - 12, v.max() + 13 - m.shape[0])] if u.size else [99] * 4
    g, olcu = ayni(m, e, 120, 3)
    return (g and max(map(abs, yer)) <= 5, (olcu, yer)), renk_ayni(a[kutu], m, (yazi or KOYU[renk]) if acik else ALTIN_RENK[renk in KOYU], 30, 3), kutu


def kapak(ad, im, i, T, cx, cy, R, dar, tek, cift, kalan_kutu, isaret=None, kes=0, yazi=None):
    """koyu / acik kapak resmi: eklips halkasi, ciftin sembolu, iki isim, zemin; baska buyuk iz yok.
    dar: tek satira sigma siniri (px), tek: (azami px, ara, satir eni, taban), cift: (azami px, satir eni, taban1, taban2)
    isaret: (tabandan yukari: harf boyu payi, sabit pay, yari kutu, koyu isim siniri px): isimlerin ustundeki iki burc isareti
    kes: resim, bu kadar daha genis bir kapagin iki yani esit kesilmis hali (px). yazi: acik zeminde ismin rengi"""
    o, renk, a = {}, i["renk"], np.asarray(im.convert("RGB"))
    acik = renk in ("LC", "PW")
    H, W = a.shape[:2]
    z = zemin_kontrol(im, isaret=False)
    o[f"{ad}: zemin halkasiz"] = (z["gecti"] or (acik and z["neden"].startswith("olculemedi")), {k: z[k] for k in ("halka", "leke", "kum")})
    k = cv2.resize(a, (W // 4, H // 4), interpolation=cv2.INTER_AREA).astype(np.float32)
    J = altin(a, renk)
    bos = cv2.dilate(J.astype(np.uint8), np.ones((25, 25), np.uint8))[2::4, 2::4][:H // 4, :W // 4] == 0
    f = np.abs(cv2.blur(k, (9, 9)) - cv2.blur(beklenen_zemin(renk, (W + kes) // 4, H // 4, T)[:, round(kes / 8):][:, :W // 4], (9, 9))).max(2)[cv2.erode(bos.astype(np.uint8), np.ones((9, 9), np.uint8)) > 0]
    o[f"{ad}: zemin secilen renk"] = (f.size > 50_000 and float(np.percentile(f, 99.5)) <= 1.5, (f.size, round(float(np.percentile(f, 99.5)), 2) if f.size else None))
    g, olcu, alan = yay(J, cx, cy, R, max(9, R * .02), 131.5)
    o[f"{ad}: halka"], J = (g, olcu), J & ~alan
    d = uzaklik(J.shape, cx, cy)[0] <= R * .86
    o[f"{ad}: sembol"] = ayni(J & d, alfa_maske(str(T / f"semboller78/{i['cift']}_ana.png")))
    o[f"{ad}: sembol rengi"] = sembol_rengi(a, J & d, T, i["cift"], renk)
    J &= ~d
    E = [yazi_maske(i[n].upper(), T / "standart/SON/kod/run/Cinzel-VF.ttf", 700, .10) for n in ("isim1", "isim2")]
    en = [np.ptp(np.nonzero(e)[1]) + 1 for e in E]
    px = tek[0] * min(1, tek[2] / (sum(en) * tek[0] / 300 + tek[1]))      # yazi, ara dahil satir enine gore kuculur; ara sabit kalir
    if px >= dar:
        x0 = cx - (sum(en) * px / 300 + tek[1]) / 2
        L = [(E[0], x0, tek[3], px), (E[1], x0 + en[0] * px / 300 + tek[1], tek[3], px)]
    else:
        px = min(cift[0], 300 * cift[1] / max(en))
        L = [(e, cx - w * px / 600, t, px) for e, w, t in zip(E, en, cift[2:])]
    for n, x in enumerate(L, 1):
        o[f"{ad}: isim{n}"], o[f"{ad}: isim{n} rengi"], kutu = isim_olc(a, *x, renk, None if isaret is None else acik and px < isaret[3], yazi)
        J[kutu] = False
        if isaret:
            sx, sy, r = x[1] + en[n - 1] * px / 600, x[2] - isaret[0] * px - isaret[1], isaret[2]
            kutu = (slice(round(sy - r), round(sy + r)), slice(round(sx - r * 1.3), round(sx + r * 1.3)))
            o[f"{ad}: burc isareti{n}"] = ayni(J[kutu], alfa_maske(str(T / f"semboller12/{i[f'burc{n}'].upper()}.png")), 120, 3)
            J[kutu] = False
    for y0, y1 in kalan_kutu:                              # sonsuz isareti, "78 dates for two": siparise bagli olmayan ogeler
        J[y0:y1, round(W * .1):round(W * .9)] = False
    o[f"{ad}: baska iz yok"] = (not buyuk(J).any(), None)
    return o


def bulusma(i, T, K):
    """78 Bulusma Karti: desteler, baski yonergesi, telefon dosyasi. Yazilar PDF metninden, kart sirti ve telefon kapagi resimden olculur"""
    with tempfile.TemporaryDirectory() as g:
        return _bulusma(i, T, K, Path(g))


def _bulusma(i, T, K, g):
    A, B, bas = i["isim1"], i["isim2"], f"AstroLoveArt_78_Dates_{dosya_ad(i['isim1'])}_{dosya_ad(i['isim2'])}_"
    beyaz = i["renk"] != "PW"                              # Pure White: destenin kendisi beyaz, ayrica beyaz deste yok
    ad = {f"{bas}{x}" for x in ("Deck_Letter.pdf", "Deck_A4.pdf", "Phone.pdf", "Extras.zip", *(["White_Deck.zip"] if beyaz else []))}
    o = {"dosyalar": ({p.name for p in K.iterdir()} == ad, sorted(p.name for p in K.iterdir()))}
    if not o["dosyalar"][0]:
        return o
    for z in ("Extras", "White_Deck")[:1 + beyaz]:
        with zipfile.ZipFile(K / f"{bas}{z}.zip") as f:
            o[f"{z}.zip icerigi"] = (sorted(f.namelist()) == [f"{bas}{z}_A4.pdf", f"{bas}{z}_Letter.pdf"] and f.testzip() is None, sorted(f.namelist()))
            if not o[f"{z}.zip icerigi"][0]:
                return o
            f.extractall(g)
    baslik, muaf = f"{A} and {B}, 78 Date Ideas", [x for x in (i["yer"], i["sarki"], A, B) if x]
    LT, A4 = (792, 612), (841.9, 595.3)
    P = {}
    for x, yer, n, boy in (("Deck_Letter", K, 22, LT), ("Deck_A4", K, 22, A4), ("Phone", K, 106, (324, 576)), ("Extras_Letter", g, 5, LT[::-1]), ("Extras_A4", g, 5, A4[::-1]),
                           *((("White_Deck_Letter", g, 22, LT), ("White_Deck_A4", g, 22, A4)) if beyaz else ())):
        q, P[x] = pdf_kapi.ortak(x, yer / f"{bas}{x}.pdf", n, boy, baslik, muaf)
        o.update(q)
    if not all(v[0] for k, v in o.items() if "sayfa sayisi" in k):
        return o
    d = pdf_kapi.duz
    _, L = takvim_kapi.orta_gunler(*(datetime.datetime.strptime(i[k] + " 2024", "%B %d %Y").strftime("%m-%d") for k in ("dogum1", "dogum2")))
    fark, (om, og) = min(L)                                # kisa yol
    orta = f"{ozel.dogum.AY[om - 1]} {og}"
    # iki dogum gunu karti: yazi TAM gun farkina gore tek bicimdir (0 / 1 / 2-3 / 4 ve uzeri). Gun farki 366 gunluk yilda (29 Subat dahil) elle sayilir.
    sira = [sum((31, 29, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31)[:m - 1]) + g_ for m, g_ in ((ozel.dogum.AY.index(a) + 1, int(n)) for a, n in (i[k].split() for k in ("dogum1", "dogum2")))]
    gf = min(abs(sira[0] - sira[1]), 366 - abs(sira[0] - sira[1]))
    YAZI = {"ayni": "share a birthday. Save this card for your half birthday, about six months later.", "bir": "your birthdays are only a day apart. Save this card for your half birthdays, about six months later.",
            "yakin": "your birthdays are only days apart. Save this card for your half birthdays, about six months later.", "orta": f"{orta} is halfway between {d(A)}'s birthday and {d(B)}'s."}
    bekle = "ayni" if gf == 0 else "bir" if gf == 1 else "yakin" if gf <= 3 else "orta"
    for x, p in P.items():
        if x.startswith("Extras"):
            o[f"{x}: isimler"] = (sik(f"{d(A)}+{d(B)}") in sik(p.metin), None)
            continue
        t = p.metin
        say = {b: len(re.findall(rf"\b{b} (?:· )?{re.escape(d(n))}(?!\w| \+)", t)) for b, n in ([(i["burc1"], "Both of you")] if i["burc1"] == i["burc2"] else [(i["burc1"], A), (i["burc2"], B)])}
        o[f"{x}: her burcun 6 karti kendi kisisinin adiyla"] = (all(v == 6 for v in say.values()), list(say.values()))
        o[f"{x}: cift kartlari iki isimle"] = (len(re.findall(rf"{re.escape(d(A))} \+ {re.escape(d(B))}", t)) >= 8, len(re.findall(rf"{re.escape(d(A))} \+ {re.escape(d(B))}", t)))
        o[f"{x}: ozel gun"] = (f"Save this card for {i['gun'] or 'your anniversary'}." in t, None)
        o[f"{x}: yer"] = (f"arrive separately. Meeting place: {d(i['yer']).rstrip('. ') or 'somewhere you both like'}. Meet as if" in t, None)      # sondaki nokta iki kez yazilmaz
        o[f"{x}: sarki"] = ((f"Dance to “{d(i['sarki'])}” and" in t and "One slow song" not in t) if i["sarki"] else "One slow song" in t, None)
        o[f"{x}: iki dogum gunu"] = ([k_ for k_, y_ in YAZI.items() if y_ in t] == [bekle], bekle)
        if x == "Phone":
            continue
        s = [p.resim(n, 300).astype(int) for n in range(1, 22, 2)]
        o[f"{x}: butun sirtlar ayni"] = (all(np.abs(y - s[0]).max() <= 12 for y in s), max(int(np.abs(y - s[0]).max()) for y in s))
    im = pdf_kapi.buyuk_resim(K / f"{bas}Phone.pdf", 0)
    o["telefon kapagi boyu"] = (im.size == (1800, 3200), im.size)
    if o["telefon kapagi boyu"][0]:
        o.update(kapak("telefon kapagi", im, i, T, 900, 1130, 690, 112, (150, 330, 1560, 2210), (150, 1560, 2080, 2435), [(2050, 2960)]))
    for x in ("Deck_Letter", "Deck_A4", *(("White_Deck_Letter", "White_Deck_A4") if beyaz else ())):
        im = pdf_kapi.buyuk_resim((g if "White" in x else K) / f"{bas}{x}.pdf", 1)
        o[f"{x}: kart sirti boyu"] = (im.size == (1650, 2250), im.size)
        if im.size == (1650, 2250):
            o.update(kapak(f"{x} sirti", im, {**i, "renk": "PW"} if "White" in x else i, T, 825, 920, 560, 84, (112, 260, 1330, 1720), (100, 1330, 1610, 1880), [(1590, 2060)], yazi=YAZI_RENK[i["renk"]]))
    return o


def onikiev(i, T, K):
    """Cift oyunu (Our Twelve Houses): iki kagit boyunda renkli ve beyaz kopya, ayri By Moonlight sayfasi"""
    A, B, SA, SB, renk = i["isim1"], i["isim2"], i["burc1"], i["burc2"], i["renk"]
    bas, d = f"AstroLoveArt_Twelve_Houses_{SA}_{SB}_", pdf_kapi.duz
    LT, A4 = (612, 792), (595, 841.9)
    o = {"dosyalar": ({p.name for p in K.iterdir()} == {f"{bas}{x}.pdf" for x in ("Letter", "Letter_print", "A4", "A4_print", "By_Moonlight")}, sorted(p.name for p in K.iterdir()))}
    if not o["dosyalar"][0]:
        return o
    A, B = d(A), d(B)
    q, p = pdf_kapi.ortak("By_Moonlight", K / f"{bas}By_Moonlight.pdf", 2, None, f"Our Twelve Houses, By Moonlight, {A} and {B}, AstroLoveArt", (A, B))
    o.update(q)
    o["By_Moonlight: Letter ve A4"] = (len(p.boy) == 2 and all(max(abs(a - b) for a, b in zip(x, y)) <= 1.5 for x, y in zip(p.boy, (LT, A4))), p.boy)
    o["By_Moonlight: isimler"] = (all(sik(f"{A}&{B}") in sik(s) for s in p.sayfa), None)
    ev, metin = {b: n for n, b in enumerate(ozel.dogum.BURC, 1)}, {}
    for x, boy in (("Letter", LT), ("Letter_print", LT), ("A4", A4), ("A4_print", A4)):
        q, p = pdf_kapi.ortak(x, K / f"{bas}{x}.pdf", 21, boy, f"Our Twelve Houses, {A} and {B}, AstroLoveArt", (A, B))
        o.update(q)
        if len(p.sayfa) != 21:
            continue
        metin[x], t = p.sayfa[1:], p.sayfa[3]
        o[f"{x}: her isim kendi burcu ve kendi eviyle"] = (bool(re.search(rf"{re.escape(A)} {SA} · .{{0,60}}Home house: {ev[SA]}, .{{0,120}}?{re.escape(B)} {SB} · .{{0,60}}Home house: {ev[SB]}, ", t)), None)
        o[f"{x}: butun sayfalarda bu iki isim"] = (all(sik(f"{A}&{B}") in sik(s) for s in p.sayfa[4:]), [n for n, s in enumerate(p.sayfa[4:], 5) if sik(f"{A}&{B}") not in sik(s)])
        gecen = {b for b in ev if re.search(rf"\b(written for|made for the signs?|End every|marked).{{0,40}}\b{b}\b", p.sayfa[1] + " " + t)}
        o[f"{x}: yalniz bu iki burc anlatiliyor"] = (gecen == {SA, SB}, sorted(gecen))
        if x.endswith("_print"):                           # beyaz kopyanin kapagi: isimler metinden, sembol muhurden (sayfa genisligi 2125 olculur)
            o[f"{x}: kapaktaki isimler"] = (bool(re.match(rf"{re.escape(sik(A))}\W*{re.escape(sik(B))}", sik(p.sayfa[0]))), None)
            o[f"{x}: kapaktaki sembol"] = kapak_muhru(p, i, T)
            continue
        im = pdf_kapi.buyuk_resim(K / f"{bas}{x}.pdf", 0)
        k = im.height / 2750
        W = im.width / k / 2                                 # A4 kapak ayni resmin iki yani kesilmis hali
        o[f"{x}: kapak boyu"] = (im.height >= 2300 and abs(im.width / im.height - boy[0] / boy[1]) < .003, im.size)
        if o[f"{x}: kapak boyu"][0]:
            o.update(kapak(f"{x} kapagi", im, i, T, W * k, 930 * k, 640 * k, 0, (128 * k, 300 * k, 1500 * k, 1880 * k), None, [(round(1800 * k), round(2660 * k))], (.7, 140 * k, 90 * k, 84 * k), round(2125 * k) - im.width))
    o["renkli ve beyaz kopyanin yazilari ayni"] = (len(metin) == 4 and all(metin[a] == metin[f"{a}_print"] for a in ("Letter", "A4")), None)
    return o


def kapak_muhru(p, i, T):
    """beyaz kopyanin kapagindaki yuvarlak muhur: halkanin icindeki sembol"""
    cy, r = (376, 222) if p.boy[0][0] < 600 else (365, 217)            # sayfa genisligi 1000 olculunce muhrun orta yuksekligi ve yaricapi (A4, Letter)
    a = p.resim(0, 2000)[2 * (cy - r):2 * (cy + r), 1000 - 2 * r:1000 + 2 * r]
    return ayni(altin(a, i["renk"]) & (uzaklik(a.shape, 2 * r, 2 * r)[0] <= 1.55 * r), alfa_maske(str(T / f"semboller78/{i['cift']}_ana.png")), 200, 3)


GELIN_RENK = {"MB": "Midnight_Blue", "BN": "Burgundy_Night", "EN": "Emerald_Night", "DB": "Deep_Black", "LC": "Light_Cream", "PW": "Pure_White"}
KART = ("Name_That_Sign", "Zodiac_Trivia", "Who_Is_It", "Guess_My_Sign", "Find_the_Guest", "Whats_in_Your_Bag", "How_Well_Do_You_Know_Them", "Two_Signs_One_Symbol", "A_Love_Story_Part_1_Words",
        "A_Love_Story_Part_2_Story", "A_Wish_from_My_Sign", "Find_Your_Sign", "Cover_for_the_Wishes")
SORU7 = ("Where did they first meet?", "Who said \u201cI love you\u201d first?", "Where was their first date?", "How long have they been together?", "Where did the proposal happen?", "What do they disagree about most?",
         "What is their favorite meal to share?", "Where are they going on their honeymoon?")


def gelinoyun(i, T, K):
    """Gelin partisi oyunlari: 4 ZIP'te 6 renk (evde baski, baski dukkani, fotograf) ve cifte soru sayfasi"""
    with tempfile.TemporaryDirectory() as g:
        return _gelinoyun(i, T, K, Path(g))


def sembol_seridi(J):
    """8. karttaki "burc + burc = sembol" satiri (1200 en). Yeri isim uzunluguna gore kayar: sabit 600-800 seridi iki uzun isimde simgelerin altini kesip dogru dosyayi durduruyordu (28 Ara).
    Serit, soldaki iki burcun oldugu yerde yazi satirindan yuksek tek murekkep bandidir. Olcum 30 Ara, 5 cift, 6 renk, kisa ve en uzun isimler: ust kenar 602-637 (krem, beyaz), 632-665 (koyu renkler), boy 140-141; sinirlar bunun cevresi. Sekil sinirlari ayni."""
    s = J[500:960, 60:640]
    r = np.flatnonzero(s.any(1) & (s.mean(1) < .95))
    band = [b for b in np.split(r, np.flatnonzero(np.diff(r) > 3) + 1) if b.size and np.ptp(b) + 1 >= 90]
    if len(band) != 1 or not (590 <= 500 + band[0][0] <= 677 and 130 <= np.ptp(band[0]) + 1 <= 152):
        return J[:1]
    return J[500 + band[0][0] - 4:500 + band[0][-1] + 5]


def hikaye_burcu(sayfa, A, SA, B, SB):
    """10. karttaki hikaye her ismin yanina kendi burcunu yazar. Urun Yengec icin bilerek "crab" / "crab at heart" der ("Cancer" hastalik adidir; oyun3.py): 30 Ara'ya kadar kapi "Cancer" arayip Yengecli her siparisi durduruyordu"""
    return f"{A}, the most {'crab' if SA == 'Cancer' else SA} in town" in sayfa and f"{B}, a true {'crab at heart' if SB == 'Cancer' else SB} with" in sayfa


def _gelinoyun(i, T, K, g):
    d, E = pdf_kapi.duz, i["etkinlik"]
    A, B, SA, SB = d(i["isim1"]), d(i["isim2"]), i["burc1"], i["burc2"]
    bas = f"AstroLoveArt_{E.replace(' ', '_')}_Games_"
    Z = {"Midnight_Blue": ["MB"], "Burgundy_Night": ["BN"], "Emerald_Night": ["EN"], "Black_Cream_and_White": ["DB", "LC", "PW"]}
    o = {"dosyalar": ({p.name for p in K.iterdir()} == {f"{bas}{z}.zip" for z in Z} | {f"{bas}Questions_for_the_Couple.pdf"}, sorted(p.name for p in K.iterdir()))}
    if not o["dosyalar"][0]:
        return o
    muaf = [x for x in (*i["cevap"], A, B) if x]
    es = SA == SB
    cift, iki = sik(f"{A}&{B}"), f"symbol is {SA} drawn twice" if es else f"joined symbol is {' and '.join(sorted((SA, SB)))}"
    for z, L in Z.items():
        kok = g / z
        with zipfile.ZipFile(K / f"{bas}{z}.zip") as f:
            bek = {"Read_Me_First.txt", "AstroLoveArt_Questions_for_the_Couple_A4.pdf"}
            for r in L:
                n = GELIN_RENK[r]
                bek |= {f"{n}/Print_at_Home/AstroLoveArt_Games_{n}_{b}.pdf" for b in ("Letter", "A4")} | {f"{n}/Print_Shop/AstroLoveArt_Games_{n}_5x7_Cards{b}.pdf" for b in ("", "_with_Bleed")}
                bek |= {f"{n}/Photo_Lab/AstroLoveArt_Card_{s:02}_{a}.jpg" for s, a in enumerate(KART, 1)}
            o[f"{z}.zip icerigi"] = (sorted(f.namelist()) == sorted(bek) and f.testzip() is None, sorted(set(f.namelist()) ^ bek))
            if not o[f"{z}.zip icerigi"][0]:
                return o
            f.extractall(kok)
        t = d((kok / "Read_Me_First.txt").read_text(encoding="utf-8"))
        o[f"{z}: okuma notu"] = (t.startswith(f"AstroLoveArt {E} Games") and not any(y in t.casefold() for y in pdf_kapi.YASAK) and all(GELIN_RENK[r].replace("_", " ") in t for r in L), None)
        o.update(soru_sayfasi(f"{z} soru A4", kok / "AstroLoveArt_Questions_for_the_Couple_A4.pdf", (595, 841.9), i, A, B, muaf))
        for r in L:
            n, P = GELIN_RENK[r], {}
            for x, y, s, boy, u in (("ev Letter", f"Print_at_Home/AstroLoveArt_Games_{n}_Letter", 20, (792, 612), "Print at home"), ("ev A4", f"Print_at_Home/AstroLoveArt_Games_{n}_A4", 20, (841.9, 595), "Print at home"),
                                    ("kart", f"Print_Shop/AstroLoveArt_Games_{n}_5x7_Cards", 13, (360, 504), "5x7 cards"), ("kart payli", f"Print_Shop/AstroLoveArt_Games_{n}_5x7_Cards_with_Bleed", 13, (378, 522), "5x7 cards with bleed")):
                x = f"{r} {x}"
                q, p = pdf_kapi.ortak(x, kok / n / f"{y}.pdf", s, boy, f"AstroLoveArt {E} Games · {A} and {B} · {u} · {n.replace('_', ' ')}", muaf)
                o.update(q)
                if len(p.sayfa) != s:
                    return o
                P[x[3:]] = p
                yok = [m + 1 for m, c in enumerate(p.sayfa) if cift not in sik(c) or (sik(E) not in sik(c) and "Find Your Sign" not in c)]
                o[f"{x}: her sayfada iki isim ve etkinlik"] = (not yok, yok)
                k = p.sayfa[-13:]
                o[f"{x}: isim-burc cumleleri"] = (hikaye_burcu(k[9], A, SA, B, SB) and (f"shares {A}'s sign: {SA}" in k[4] or (es and SA in k[4])), None)
                o[f"{x}: hazirlik ve burc bilgisi sayfalari"] = (s == 13 or f"Bonus: the {iki}, the couple's own symbol." in p.sayfa[2], None)
                if s == 20:
                    satir = [*(f"{m} {q} {d(c)}" for m, (q, c) in enumerate(zip(SORU7, i["cevap"]), 1)), *(f"{m} {n_}'s birthday month? {i[f'dogum{m - 8}'].split()[0]}" for m, n_ in ((9, A), (10, B)))]
                    o[f"{x}: yedinci oyunun cevaplari"] = (sik("".join(satir)) in sik(p.sayfa[4]), None)      # bitisik: bos cevabin yerinde yazi da olamaz
                    o[f"{x}: tanisma tarihi"] = (sik(f"{A} and {B} first met: {d(i['cevap'][8])} 7 · How Well") in sik(p.sayfa[4]), None)
            a = P["kart"].resim(12, 1200)
            J = altin(a, r)
            o[f"{r}: kapak karti halkasi"], J = (lambda v: (v[0], v[1]))(yay(J, 600, 500, 402, 10, 131.5)), J
            o[f"{r}: kapak karti sembolu"] = ayni(J & (uzaklik(J.shape, 600, 500)[0] <= 300), alfa_maske(str(T / f"semboller78/{i['cift']}_ana.png")), 200, 3)
            k8 = sembol_seridi(altin(P["kart"].resim(7, 1200), "LC"))[:, 60:1140]      # soldan saga: 1. burc, arti, 2. burc, esittir, ciftin sembolu
            u = np.flatnonzero(k8.any(0))
            grup = np.split(u, np.flatnonzero(np.diff(u) > 12) + 1)
            for m, b in ((1, SA), (2, SB)):
                o[f"{r}: sembol karti burc{m}"] = ayni(k8[:, grup[2 * m - 2][0]:grup[2 * m - 2][-1] + 1], alfa_maske(str(T / f"semboller12/{b.upper()}.png")), 120, 3) if len(grup) >= 5 else (False, len(grup))
            z0 = beklenen_zemin(r, 131, 181, T)
            y = P["kart payli"].resim(12, 262)
            fark = np.abs(np.median(y[4:12, 4:-4].reshape(-1, 3), 0) - np.median(z0[2:6, 2:-2].reshape(-1, 3), 0)).max()
            o[f"{r}: kart zemini secilen renk"] = (fark <= 4, float(fark))
            fark = [foto(np.asarray(Image.open(kok / n / f"Photo_Lab/AstroLoveArt_Card_{m:02}_{c}.jpg").convert("RGB")), P["kart"], m - 1) for m, c in enumerate(KART, 1)]
            o[f"{r}: fotograflar kartlarla ayni (kart, isim satiri, renk farki)"] = (all(x >= .95 and y >= .93 and z <= 4 for x, y, z in fark), fark)
    o.update(soru_sayfasi("soru Letter", K / f"{bas}Questions_for_the_Couple.pdf", (612, 792), i, A, B, muaf))
    return o


def foto(j, p, n):
    """fotograf dosyasi baski dukkani kartinin aynisi mi (kenar payi genis: kart resmin .93'u): (butun kart, isimlerin satiri) benzerligi, 1 = ayni"""
    def ara(b, k, s):
        b, k = (cv2.GaussianBlur(x.astype(np.float32), (0, 0), s) for x in (b, k))
        return round(float(cv2.matchTemplate(b, k, cv2.TM_CCOEFF_NORMED).max()), 3)
    if j.shape != (1750, 1250, 3):
        return 0., 0., 255.
    q = p.resim(n, 1162)
    renk = max(float(np.abs(np.median(j[s].reshape(-1, 3).astype(int), 0) - np.median(q[u].reshape(-1, 3).astype(int), 0)).max()) for s, u in (((slice(44, 60), slice(500, 750)), (slice(0, 8), slice(456, 706))), ((slice(150, 200), slice(250, 450)), (slice(105, 155), slice(206, 406)))))
    isim = ara(j[230:360], q[232:276, 230:930], 1) if n < 12 else ara(j[840:1100], q[860:980, 200:960], 1)      # kapak kartinda isimler asagida
    # butun kart: yalniz yazi ve cizgi (genis bulanik hal cikarilir). Olcum 24 Ara, 6 renk x 13 kart, iki siparis: kendi karti en az .963, baska kart en cok .626
    gri = lambda x, b: (lambda g: cv2.GaussianBlur(g, (0, 0), 1) - cv2.GaussianBlur(g, (0, 0), 12))(cv2.cvtColor(cv2.resize(x, b, interpolation=cv2.INTER_AREA), cv2.COLOR_RGB2GRAY).astype(np.float32))
    return (round(float(cv2.matchTemplate(gri(j, (625, 875)), gri(q, (581, 814))[60:760, 40:540], cv2.TM_CCOEFF_NORMED).max()), 3), isim, renk)


def kutu_tasan(yol):
    """onceden dolu cevap, kutusunun kenarinda (sagda son 2 pt; solda, ustte ve altta son yarim pt) murekkep birakiyorsa kesilmis demektir (28 Ara: 58 buyuk harflik cevabin sonu gorunmuyordu; 30 Ara: iki satirli cevap).
    Yalniz cevabin murekkebi sayilir: sayfa bir kutular dolu, bir kutularsiz cizilir; sayfanin kendi cizgileri farktan duser."""
    import pikepdf, pypdfium2
    with pikepdf.open(yol) as k:
        alan = [a for a in k.Root.AcroForm.Fields if a.get("/FT") == "/Tx" and str(a.get("/V", ""))]
        K, yazi = {str(a.T): [float(x) for x in a.Kids[0].Rect] for a in alan}, {str(a.T): str(a.V) for a in alan}
    P = pypdfium2.PdfDocument(str(yol))
    P.init_forms()
    dolu, bos = (np.asarray(P[0].render(scale=4, may_draw_forms=f).to_pil().convert("L")).astype(int) for f in (True, False))
    m, H, kotu = bos - dolu > 60, P[0].get_height(), []
    P[0].flatten()                                         # cevaplar sayfa yazisi olur: kutunun icinde okunan yazi cevabin tamami mi (satiri disarida kalan cevap)
    b = io.BytesIO()
    P.save(b)
    duz = pypdfium2.PdfDocument(b.getvalue())
    P1 = duz[0].get_textpage()
    for t, (x0, y0, x1, y1) in K.items():
        q = m[round((H - y1) * 4):round((H - y0) * 4), round(x0 * 4):round(x1 * 4)]
        if sik(yazi[t]) != sik(P1.get_text_bounded(x0, y0, x1, y1)) or not q.any() or q[:, -8:].any() or q[:, :2].any() or q[:2].any() or q[-2:].any():
            kotu.append(t)
    return sorted(kotu)


def soru_sayfasi(ad, yol, boy, i, A, B, muaf):
    """cifte gonderilen doldurulabilir sayfa: isimler, bilinen cevaplar dogru kutuda, bos olanlar bos"""
    import pikepdf
    o, p = pdf_kapi.ortak(ad, yol, 1, boy, f"AstroLoveArt {i['etkinlik']} Games · Questions for {A} and {B}", muaf)
    with pikepdf.open(yol) as k:
        v = {str(a.T): pdf_kapi.duz(str(a.get("/V", ""))) for a in k.Root.AcroForm.Fields}
    bek = {**{f"answer_{n}": c for n, c in enumerate(i["cevap"][:8], 1)}, "first_met": i["cevap"][8], "send_back_by": "", **{f"line_{n}": "/Off" for n in range(1, 13)}}
    o[f"{ad}: cevaplar kutudan tasmiyor"] = (lambda x: (not x, x))(kutu_tasan(yol))
    o[f"{ad}: isimler"] = (sik(f"{A}&{B}") in sik(p.metin) and sik(i["etkinlik"]) in sik(p.metin), None)
    o[f"{ad}: cevap kutulari"] = (v == {a: pdf_kapi.duz(c) for a, c in bek.items()}, sorted(a for a in bek if v.get(a) != pdf_kapi.duz(bek[a])))
    return o


def saat12(s):
    h, d = int(s[:2]), s[3:5]
    return f"{h % 12 or 12}:{d} {'PM' if h >= 12 else 'AM'}"


# kapaktaki satirlarin yeri (sayfa yuksekliginin orani): isim, tarih, yer. Olcum: 24 Ara, 5 sahte siparis
RAPOR_KAPAK = {"1_Report_Tablet_or_Print": ((.675, .745), (.812, .8525), (.8555, .90)), "2_Report_for_Phone": ((.585, .662), (.7255, .769), (.769, .812))}


RAPOR_SAYFA = {"1_Report_Tablet_or_Print": {True: 28, False: 22}, "2_Report_for_Phone": {True: 30, False: 24}}      # ithafsiz sayfa sayisi: {saat var, yok}


def dogumraporu(i, T, K):
    """Dogum haritasi raporu: tablet / baski ve telefon PDF'i. Gezegen tablosu burada bagimsiz hesaplanir; kapaktaki isim, tarih, yer ve burc resimden olculur"""
    import gokyuzu
    isim, renk, saat, d = pdf_kapi.duz(i["isim1"]), i["renk"], i["saat"], pdf_kapi.duz
    T0 = datetime.date.fromisoformat(i["tarih"])
    tarih = f"{ozel.dogum.AY[T0.month - 1]} {T0.day}, {T0.year}"
    harf = dosya_ad(i["isim1"])
    ad = {x: f"AstroLoveArt_{x}_{harf}.pdf" for x in RAPOR_KAPAK}
    o = {"dosyalar": ({p.name for p in K.iterdir()} == set(ad.values()), sorted(p.name for p in K.iterdir()))}
    if not o["dosyalar"][0]:
        return o
    z = gokyuzu.an(i["tarih"], saat, i["tz"]) if saat else None
    if z:
        L = gokyuzu.boylam(z)
        L["Ascendant"], L["Midheaven"] = gokyuzu.koseler(z, i["enlem"], i["boylam"])
    else:
        L = gokyuzu.boylam(gokyuzu.gun(i["tarih"], i["tz"])[0])
    gunes, tablo = gokyuzu.burc(L["Sun"]), {}
    ithaf = [d(x) for x in i["ithaf"] if x]
    for x, boy in (("1_Report_Tablet_or_Print", (612, 792)), ("2_Report_for_Phone", (390, 692.8))):
        q, p = pdf_kapi.ortak(x, K / ad[x], RAPOR_SAYFA[x][bool(saat)] + bool(ithaf), boy if x[0] == "1" else None, f"{isim} Birth Chart Report", (isim, *ithaf))
        o.update(q)
        if x[0] == "2":                                    # telefon: sayfa eni ekran eni, boyu yaziya gore
            o[f"{x}: sayfa boyu"] = (all(abs(w - boy[0]) <= 1.5 and boy[1] - 1.5 <= h <= 2400 for w, h in p.boy) and abs(p.boy[0][1] - boy[1]) <= 1.5, sorted(set(p.boy))[-1])
        t = p.metin
        an_ = f"{isim}, this report is about one moment: {saat12(saat)} on {tarih}, in " if saat else tarih
        o[f"{x}: isim, dogum gunu ve saati"] = (an_ in t and (not saat or t.count(saat12(saat)) >= 1), None)
        o[f"{x}: ithaf"] = (not ithaf or all(sik(s) in sik(p.sayfa[1]) for s in ithaf), len(ithaf))
        # gezegen tablosu: "Sun Scorpio 5°55'" (saatsizde derece yazilmayabilir): burc her zaman, derece varsa 3 yay dakikasi
        s = next((s for s in p.sayfa[1:] if "Where everything was" in s and "Rhythms" in s), "")
        kotu = []
        for g, l in L.items():
            m = re.search(rf"\b{g} ({'|'.join(gokyuzu.BURC)})\b(?: (\d+)°(\d\d)[′'])?", s)
            if not m or m[1] != gokyuzu.burc(l) or saat and (m[2] is None or gokyuzu.fark(gokyuzu.BURC.index(m[1]) * 30 + int(m[2]) + int(m[3]) / 60, l) > .06):
                kotu.append(g)
        o[f"{x}: gezegen tablosu bagimsiz hesapla ayni"] = (bool(s) and not kotu, kotu)
        tablo[x] = s
        a = p.resim(0, 2000)
        m, H, acik = altin(a, renk), a.shape[0], renk in ("LC", "PW")
        F = T / "standart/SON/kod/run"
        for (u, al), n, soz, f in zip(RAPOR_KAPAK[x], ("isim", "tarih", "yer"), (isim.upper(), tarih + (f" · {saat12(saat)}" if saat else ""), d(i["yer"])),
                                      ((F / "Cinzel-VF.ttf", 700, .12), *[(F / "Corm-Italic-VF.ttf", 600, .02)] * 2)):
            b = m[int(u * H):int(al * H), 300:1700]
            if n == "isim" and m[int(u * H):int(al * H), 270:310].any():      # uzun isim bu kesite sigmaz, harfi de kucuk: iki kat cozunurlukte, genis kesit
                b = altin(p.resim(0, 4000), renk)[int(u * 2 * H):int(al * 2 * H), 300:3700]
            o[f"{x}: kapakta {n}"] = ayni(b, yazi_maske(soz, *f, lnum=n != "isim"), 120)
        k = m[int(.13 * H):int(.6 * H)]
        y, xx = np.ogrid[:k.shape[0], :k.shape[1]]
        n, e, st, _ = cv2.connectedComponentsWithStats(k.astype(np.uint8), connectivity=8)
        ic = [c for c in range(1, n) if st[c, 0] > 400 and st[c, 0] + st[c, 2] < 1600 and st[c, 4] > 3000]      # halka genis, yildiz kucuk
        o[f"{x}: kapakta Gunes burcu"] = ayni(np.isin(e, ic), alfa_maske(str(T / f"semboller12/{gunes.upper()}.png")), 150)
        w = beklenen_zemin(renk, 250, round(250 * H / 2000), T)
        fz = np.abs(cv2.resize(a, w.shape[1::-1], interpolation=cv2.INTER_AREA).astype(float) - w).max(2)
        o[f"{x}: kapak zemini secilen renk"] = (float(np.median(fz)) <= 8, round(float(np.median(fz)), 2))
    o["iki dosyada ayni tablo"] = (len({sik(re.split(r"(?<=Mutable) ?\d+", s.partition("Where everything was")[2])[0]) for s in tablo.values()}) == 1, None)
    return o


KAPI = {"dogumraporu": dogumraporu, "ikitelefon": ikitelefon, "bulusma": bulusma, "onikiev": onikiev, "gelinoyun": gelinoyun, "takvim": lambda i, T, K: takvim_kapi.dijital(i, T, K, sys.modules[__name__]), "takvim_basili": lambda i, T, K: takvim_kapi.basili(i, T, K, sys.modules[__name__])}


def main(a):
    import girdi
    i, T, K = json.loads(Path(a[0]).read_text(encoding="utf-8")), Path(a[1]).resolve(), Path(a[2])
    D = sorted(K.iterdir())
    o = {"istek siparisle ayni": (girdi.oku(json.loads(Path(a[4]).read_text(encoding="utf-8"))) == i, None),
         "dosya sayisi, boyu, adi": (len(D) == i["dosya_sayisi"] <= (5 if i["teslim"] == "dijital" else 26) and all(0 < p.stat().st_size < (SINIR if i["teslim"] == "dijital" else 50_000_000) and re.fullmatch(r"AstroLoveArt_[A-Za-z0-9._-]{1,57}" if i["teslim"] == "dijital" else r"AstroLoveArt_[A-Za-z0-9._-]{1,150}", p.name) for p in D), [(p.name, p.stat().st_size) for p in D])}
    if o["dosya sayisi, boyu, adi"][0]:
        o.update(KAPI[i["urun"]](i, T, K))
    kalan = [k for k, v in o.items() if not v[0]]
    Path(a[3]).write_text(json.dumps(dict(gecti=not kalan, hata=kalan, sha256={p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in D}, olcu={k: v[1] for k, v in o.items()}), ensure_ascii=False, indent=1, default=str), encoding="utf-8")
    print("OZEL KAPI", "FAIL" if kalan else "PASS", len(o), "kontrol", *kalan, sep="\n  " if kalan else " ")
    return 1 if kalan else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
