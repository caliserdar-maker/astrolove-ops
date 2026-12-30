#!/usr/bin/env python3
"""Kedi / kopek posteri cikti kapisi (23 Ara 2026). kapi.denetle cagirir; uretim kodu CAGRILMAZ, yerlesim sayilari burada yeniden yazilidir.

Olculen: eclips cizgisi; icindeki sembol (yalniz hayvan: inceltilmis burc; sahibiyle: ozgun cift sembolu); hayvan cizimi; isim ya da iki isim + sonsuzluk (dogru sirada);
mesaj; her ogenin yeri, buyuklugu, altini; 16 parilti; aciklanamayan murekkep; kenar payi; zemin. Biri bile tutmazsa FAIL.
Hayvan ve inceltilmis burc sekilleri: pakette uretici/hayvan/ref (kesin tasarimdan bir kez cikarilmis alfa; sablon degisirse paketle birlikte yenilenir)."""
import json

import cv2
import numpy as np
from PIL import Image

import kapi as K
from kapi import OW
from kapi_tek import CIN, COI, E_PARCA, E_TON, E_TON_SACILIM, K7, PAY, ayni_boy, murekkep, olcekle, ozgun, parca, ton_olc, yazi_kutu

EC_Y, EC_R = 714.4, 470                                    # eclips merkezi ve yaricapi, 1600 x 2000 birim
TUVAL = {"KEDI": (630.4, 1047.9, 339.2), "KOPEK": (629.9, 1048.9, 340.3)}    # hayvan tuvalinin (sol, ust, en) yeri
SIRALI = (1557.6, 1675.6), (1561.6, 1677.6)                # (isim, mesaj) taban cizgisi: iki isimli, tek isimli
KAYMA = dict(ec=.86, hayvan=1, isim=1.06, mesaj=1.10)      # 4:5 disinda fazla yuksekligin yarisi bu katsayiyla kayar
YILDIZ_YER = 50, 70, 160, 55, 0                            # parilti: ogelere, kenara, komsusuna, eclips cemberinin disina en az uzaklik (birim); yazinin cevresinde olmama
ALTIN = np.uint8([205, 150, 60])


def ref_alfa(T, ad):
    return np.asarray(Image.open(T / f"uretici/hayvan/ref/{ad}.png"))


def hayvan_sekli(al, g):
    """hayvanin altin_boya sekli. Uretim, dosya eni 3200 pikselden baslayarak hayvani 2 kat cozunurlukte boyayip kucultur (ince cizgide ton biraz degisir);
    beklenen de ayni bicimde hazirlanir: sekil 2 kat buyutulup boyanir, kucultmeyi altin_boya yapar. Sinirlar ayni."""
    kat = 2 if g >= 2 else 1
    al = al.astype(np.float32) / 255
    if kat > 1:
        h, w = al.shape                                    # tuval eni / boyu = birim sayisi + 1: 2 katin tuvali 2n - 1. Altinin ince dokusu tuval boyuna bagli, 1 piksel fark baska doku verir
        al = cv2.resize(al, (kat * (w - 1) + 1, kat * (h - 1) + 1), interpolation=cv2.INTER_CUBIC).clip(0, 1)
    return al, 8 * kat, (0, 0, al.shape[1], al.shape[0])


def beklenen(i, T, H, g):
    """(oge -> kutu, oge -> karsilastirma maskesi, oge -> altin_boya sekli, oge -> altin_boya kutusu, eclips merkezi)
    Hayvan ve inceltilmis burcta altin_boya butun tuvali alir: uretim de tuvali kucultur, ince cizgide yuvarlama ayni olsun."""
    ek = (H - 2000) / 2
    y = lambda v, ad: v + KAYMA[ad] * ek
    bek, ref, tuval, S, cy = {}, {}, {}, {"cember": K.cember_sekli(T)}, y(EC_Y, "ec")
    orta = lambda cx, cy_, w, h: (cx - w / 2, cy_ - h / 2, cx + w / 2, cy_ + h / 2)
    if i["burc2"]:
        yol = T / f"semboller78/{i['cift']}_ana.png"
        a, r = K._alfa20(yol), .62 * EC_R
        ref["sembol"], dy = K.alfa_maske(yol), 40 * EC_R / 526
    else:
        al = ref_alfa(T, "ince_" + i["burc1"])
        a, r = al > 20, .655 * EC_R
        ref["sembol"], dy = al > 128, 14 * EC_R / 408
        S["sembol"] = al.astype(np.float32) / 255, 8, (0, 0, al.shape[1], al.shape[0])
    k = K.kutu(a)
    ys, xs = np.nonzero(a[k[1]:k[3], k[0]:k[2]])
    w, h = k[2] - k[0], k[3] - k[1]
    q = r / np.hypot(xs - w / 2, ys - h / 2).max()
    bek["sembol"] = orta(800, cy - dy, w * q, h * q)
    if "sembol" in S:
        x0, y0 = bek["sembol"][0] - k[0] * q, bek["sembol"][1] - k[1] * q
        tuval["sembol"] = x0, y0, x0 + al.shape[1] * q, y0 + al.shape[0] * q
    al, (x0, y0, en) = ref_alfa(T, i["hayvan"]), TUVAL[i["hayvan"]]
    k, q = K.kutu(al > 20), en / al.shape[1]
    bek["hayvan"] = tuple(v * q + (x0, y(y0, "hayvan"))[n % 2] for n, v in enumerate(k))
    ref["hayvan"], S["hayvan"] = al > 128, hayvan_sekli(al, g)
    tuval["hayvan"] = x0, y(y0, "hayvan"), x0 + en, y(y0, "hayvan") + al.shape[0] * q
    y1, y2 = SIRALI[not i["burc2"]]
    y1, y2 = y(y1, "isim"), y(y2, "mesaj")
    if i["burc2"]:                                         # burcu alfabede once gelen solda; ayni burcta sahip solda
        n1, n2 = (i["isim1"], i["isim2"]) if i["burc1"] < i["burc2"] else (i["isim2"], i["isim1"])
        en1 = lambda t, f: (lambda b: b[2] - b[0])(yazi_kutu(T, t, CIN, 0, 0, f, 1e9))
        a1, a2 = en1(n1, 1), en1(n2, 1)
        f = min(74, 74 * 1300 / ((a1 + a2 + 2.3) * 74 + 120))
        x = 800 - ((a1 + a2 + 2.3) * f + 120) / 2
        bek["isim_sol"], bek["isim_sag"] = yazi_kutu(T, n1, CIN, x + a1 * f / 2, y1, f, 1e9), yazi_kutu(T, n2, CIN, x + (a1 + 2.3) * f + 120 + a2 * f / 2, y1, f, 1e9)
        al = K.oge_alfa(T, "inf")
        k = K.kutu(al > 20)
        al = al[k[1]:k[3], k[0]:k[2]]
        bek["sonsuzluk"] = orta(x + (a1 + 1.15) * f + 60, y1 - .35 * f, 120, 120 * al.shape[0] / al.shape[1])
        ref["sonsuzluk"], S["sonsuzluk"] = al > 128, (al.astype(np.float32) / 255, 0, (0, 0, al.shape[1], al.shape[0]))
        yazi = ("isim_sol", n1, CIN), ("isim_sag", n2, CIN), ("mesaj", i["mesaj"], COI)
        bek["mesaj"] = yazi_kutu(T, i["mesaj"], COI, 800, y2, 78, 1300)
    else:
        yazi = ("isim", i["isim1"], CIN), ("mesaj", i["mesaj"], COI)
        bek["isim"], bek["mesaj"] = yazi_kutu(T, i["isim1"], CIN, 800, y1, 104, 1240), yazi_kutu(T, i["mesaj"], COI, 800, y2, 74, 1240)
    for ad, t, font in yazi:
        ref[ad], S[ad] = K.yazi_maske(t, T / "standart/SON/kod/run" / font[0], 700, *font[1:]), K.yazi_sekli(T, t, *font)
    return bek, ref, S, {**bek, **tuval}, cy


def tam_boy(a, i, x0, x1, y0, y1, g):
    """K._tam_boy; Emerald Night'ta esik posterin GERCEK zemininden (yesil kanal 19; K'deki 48 duz renk kodudur, posterde yoktur) siyah ve bordodaki ayni 45 basamak ustte.
    Eski esik (80) 5x7'de sonsuzlugun ince kuyrugunu gormuyordu: iki isimli her Emerald 5x7 yanlis alarmla duruyordu (28 Ara, 40 / 40 yer). Leke sinirlari ayni."""
    if i["renk"] != "EN":
        return K._tam_boy(a, i, x0, x1, y0, y1, g)
    d = a[max(0, round(y0 * g)):round(y1 * g), max(0, round(x0 * g)):round(x1 * g), 1]
    return np.clip((d.astype(np.float32) - 19) / 90, 0, 1)


def yildiz_bul(M, ortu):
    """ogelerin disinda kalan murekkep parcalari: (x, y, en buyuk yari boy, murekkep alani)"""
    d = (M & ~ortu).astype(np.uint8)
    n, l, st, _ = cv2.connectedComponentsWithStats(cv2.dilate(d, K7), connectivity=8)
    y = []
    for x0, y0, w, h, _ in st[1:]:
        p = np.nonzero(d[y0:y0 + h, x0:x0 + w])
        y.append((x0 + (p[1].min() + p[1].max()) / 2, y0 + (p[0].min() + p[0].max()) / 2, max(np.ptp(p[0]), np.ptp(p[1])) / 2 + .5, len(p[0])))
    return y


def olc(a, i, T):
    H0, W0 = a.shape[:2]
    H, g, o = round(H0 * OW / W0), W0 / OW, {}
    kucuk = cv2.resize(a, (OW, H), interpolation=cv2.INTER_AREA if W0 > OW else cv2.INTER_LINEAR)
    M = murekkep(kucuk, i["renk"])
    bek, ref, S, tuval, cy = beklenen(i, T, H, g)
    C = K.cember_maske(T, H, cy, EC_R)

    # pariltilar: ogelerin (beklenen sekillerinin) disinda kalan her murekkep parcasi; tam 16 tane, dogru bicimde, ogelerden ve kenardan uzak
    ortu = (C > .05).astype(np.uint8)
    for ad, r in ref.items():
        e, r = bek[ad], K.kirp(r.astype(np.uint8))
        x0, y0, w, h = round(e[0]), round(e[1]), round(e[2] - e[0]), round(e[3] - e[1])
        d = cv2.resize(r.astype(np.float32), (w, h), interpolation=cv2.INTER_AREA) > .05
        ortu[y0:y0 + h, x0:x0 + w] |= d[:H - y0, :OW - x0]
    uzak = cv2.distanceTransform(1 - ortu, cv2.DIST_L2, 5)
    yil = sorted(yildiz_bul(M, uzak < 20), key=lambda v: v[3])
    boylar = sorted(R for *_, R in json.loads((T / "standart/SON/kod/p2/parilti8.json").read_text()))      # yerleri yaziya gore degisir, 16 boy hep ayni
    bic, ara, T0 = [], [], 1650 + 22 - 112.4 + KAYMA["isim"] * (H - 2000) / 2      # T0: yazi alani
    for n, (x, y, r, alan) in enumerate(yil):
        d = np.s_[max(0, round(y - r) - 1):round(y + r) + 2, max(0, round(x - r) - 1):round(x + r) + 2]
        R = boylar[min(n, 15)]
        bic.append((round(r / R, 2), round(alan / R ** 2, 2), K.altin_orani(kucuk[d][M[d]].astype(np.float32))))
        yazi_yani = (T0 - 440 < y < T0 + 190 and abs(x - 800) < 600) or (y > T0 and abs(x - 800) < 330)      # ornek.yildiz kurali
        ara.append((round(float(uzak[round(y), round(x)] - r)), round(min(x, y, OW - x, H - y)), round(min((np.hypot(x - u, y - v) for u, v, *_ in yil[:n]), default=9e3)), round(np.hypot(x - 800, y - cy) - EC_R - r), -int(yazi_yani)))
    o["parilti_16"] = (len(yil) == 16, len(yil))
    o["parilti_bicim"] = (all(r <= 1.35 and K.PARILTI_ALAN[0] <= p <= K.PARILTI_ALAN[1] and q >= K.PARILTI_ALTIN for r, p, q in bic), [(min(v), max(v)) for v in zip(*bic)])
    en_az = [min(v) for v in zip(*ara)] or [0] * 5
    o["parilti_yeri"] = (all(v >= e for v, e in zip(en_az, YILDIZ_YER)), en_az)
    a = a.copy()                                           # ogelerin olcum kutusuna giren parilti silinir: yerine cevresinin rengi
    for x, y, r, _ in yil:
        d = lambda v: slice(max(0, round((v - min(r, 20) - 4) * g)), round((v + min(r, 20) + 4) * g) + 1)
        p = a[d(y), d(x)]
        kenar = np.concatenate([p[0], p[-1], p[:, 0], p[:, -1]])
        a[d(y), d(x)] = np.median(kenar, 0).astype(np.uint8)
        M[max(0, round(y - r) - 3):round(y + r) + 4, max(0, round(x - r) - 3):round(x + r) + 4] = False
    kalan, kb = M.copy(), K.kutu(M)
    pay = None if kb is None else round(min(kb[0], kb[1], OW - kb[2], H - kb[3]) / OW, 3)
    o["kenar_payi"] = (pay is not None and pay >= K.KENAR, pay)

    genis = cv2.dilate((C > .05).astype(np.uint8), K7) > 0
    p = [((C > .75) & ~(cv2.dilate(M.astype(np.uint8), K7) > 0)), (cv2.erode((C > .5).astype(np.uint8), K7) > 0) & ~M]
    p = tuple(K._en_buyuk(x.astype(np.uint8)) for x in p)
    o["eclips"] = (max(p) <= K.E_CEMBER, p)
    kalan[genis] = False

    yer, prc = {}, {}
    for ad, r in ref.items():
        c = bek[ad]
        x0, y0, x1, y1 = round(c[0] - 14), round(c[1] - 14), round(c[2] + 14), round(c[3] + 14)
        d, yazi = np.s_[y0:y1, x0:x1], ad.startswith("isim") or ad == "mesaj"
        tam = tam_boy(a, i, x0, x1, y0, y1, g)
        k = K.kutu(tam > .5)
        r, e = olcekle(r, c, g)
        yer[ad] = 999 if k is None else round(max(abs(float(u) - v) for u, v in zip((k[0] / g + x0, k[1] / g + y0, k[2] / g + x0, k[3] / g + y0), e)), 1)
        yuk, tol, esik = (260 if ad == "mesaj" else 200, 4, K.E_YAZI) if yazi else (200, 5, K.E_SIMGE) if ad == "sonsuzluk" else (900, 9, K.E_SEMBOL)
        l, orn = K.leke(tam, r, yuk, tol)
        o[ad] = (l <= esik and orn <= 1 + .5 * (ad == "sonsuzluk"), (round(l, 5), round(orn, 4)))
        if not yazi and ad != "sonsuzluk":                 # kucuk delik ya da leke: ayni cizimin ayni boydaki murekkebiyle
            bos = cv2.dilate(M[d].astype(np.uint8), np.ones((25, 25), np.uint8)) == 0
            zemin = np.median(kucuk[d][bos], axis=0) if bos.any() else (0, 0, 0)
            if ad in S:
                al = S[ad][0]
                k = K.kutu(al > 20 / 255)
                al = (al[k[1]:k[3], k[0]:k[2]] * 255).astype(np.uint8)
                _, mb = ayni_boy(np.dstack([np.broadcast_to(ALTIN, (*al.shape, 3)), al]), c[2] - c[0], c[3] - c[1], g, i["renk"], zemin)
            else:                                          # ozgun cift sembolu boyanmaz: tonu kendi cizimiyle ayni
                tn, mb = ozgun(T / f"semboller78/{i['cift']}_ana.png", c[2] - c[0], c[3] - c[1], g, i["renk"], zemin)
                t = ton_olc(kucuk[d], M[d])
                v = [round(float(p_ / max(q_, 1e-3)), 3) for p_, q_ in zip((*t.mean(0), t[:, 0].std()), tn)] if len(t) else [0] * 4
                o["sembol_tonu"] = (all(abs(z - 1) <= E_TON for z in v[:2]) and abs(v[2] - 1) <= 2 * E_TON and v[3] >= E_TON_SACILIM, v)
            q = 1 / min(g, 1)
            prc[ad] = parca(M[d], mb, round(c[0] - PAY * q) - x0, round(c[1] - PAY * q) - y0)
        kalan[d] = False
    o["aciklanamayan_murekkep"] = (int(kalan.sum()) == 0, int(kalan.sum()))
    o["cizim_parcasi"] = (all(max(p) <= E_PARCA for p in prc.values()), prc)
    o["yer_ve_buyukluk"] = (all(v <= (K.E_YER_YAZI if u.startswith("isim") or u == "mesaj" else K.E_YER) for u, v in yer.items()), yer)
    o["altin_boya"] = K.altin_boya(a, i if i["burc2"] else dict(i, cift=f"{i['burc1']}_{i['burc1']}"), T, tuval, None, H, S, (EC_R, cy))

    # zemin: murekkep cevresi disi, 16 px blok ortalamasi
    dis = cv2.dilate(murekkep(kucuk, i["renk"]).astype(np.uint8), np.ones((31, 31), np.uint8)) == 0
    z = K.beklenen_zemin(i["renk"], OW // 4, H // 4, T)
    h, w = H // 16, OW // 16
    blok = lambda x: x[:h * 16, :w * 16].reshape(h, 16, w, 16, -1)
    dis = blok(dis).all((1, 3))[..., 0]
    A = blok(kucuk.astype(np.float32)).mean((1, 3))
    B = blok(cv2.resize(cv2.GaussianBlur(z, (0, 0), 1.5) if i["renk"] not in K.DUZ else z, (OW, H), interpolation=cv2.INTER_LINEAR)).mean((1, 3))
    fark = np.abs(A - B).max(2)[dis]
    o["zemin"] = (fark.size > .3 * h * w and float(fark.max()) <= K.E_ZEMIN["baski"], (round(float(fark.max()), 2), round(fark.size / (h * w), 2)))
    return o
