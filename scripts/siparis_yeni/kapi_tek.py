#!/usr/bin/env python3
"""Tek burc posteri cikti kapisi (23 Ara 2026). kapi.denetle cagirir; uretim kodu CAGRILMAZ, yerlesim sayilari burada yeniden yazilidir.

Olculen: 16 parilti (yer, bicim, altin), eclips cizgisi, ortadaki burc, 12 cift sembolu (dogru cift dogru sirada), isim, not; her ogenin yeri, buyuklugu, altin rengi;
aciklanamayan murekkep; kenar payi; zemin. Isim / not istenmediyse o alanda murekkep OLMAMALI. Biri bile tutmazsa FAIL.
Ortak olcum araclari ve esikler kapi.py'den."""
import functools
import json
import sys

import cv2
import numpy as np
from PIL import Image
from scipy.ndimage import distance_transform_edt

import kapi as K
from kapi import OW

SIRA = "ARIES TAURUS GEMINI CANCER LEO VIRGO LIBRA SCORPIO SAGITTARIUS CAPRICORN AQUARIUS PISCES".split()      # ustten saat yonunde
R_ECL, R_HALKA = 408, 588
CIN, COI = ("Cinzel-VF.ttf", .10, False), ("Corm-Italic-VF.ttf", 1.6 / 72, True)
KAPLAMA = .27                                              # olcum esigine denk gelen altin kaplama orani (6 zeminde .22-.30): ince cizgi kucuk boyda ayni esikle karsilastirilir
PAY, K7 = 6, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
KENAR = .07                                                # onayli yerlesimde halka kenara cift posterdekinden yakin (12 burc x 13 boy hesabi: en az .074)
E_TON, E_TON_SACILIM = .04, .70                            # halka sembolu rengi, ayni boyda ayni zemine konmus kendi ozgun cizimine oran (olculen, 80 poster: R, G en cok +-.02; B .05; sacilim en az .80; tek duz renk 0)
E_PARCA = 12                                               # sembolde eksik / fazla en buyuk parca (piksel, 1600 ende), ozgun cizimin ayni boydaki murekkebine gore
E_YER_HALKA = 4.0                                          # ince uclar en kucuk boyda silinir (olculen en cok 3.5: Akrep-Akrep, zumrut 5x7); 5 birim kayma FAIL olmali


def olcekle(ref, k, g):
    """beklenen maske, dosyanin gercek cozunurlugunde: (maske, kutu 1600 birimde)"""
    r = K.kirp(ref.astype(np.uint8))
    m = cv2.resize(r.astype(np.float32), (max(2, round((k[2] - k[0]) * g)), max(2, round((k[3] - k[1]) * g))), interpolation=cv2.INTER_AREA) > KAPLAMA
    b = K.kutu(m)
    return m, (k[0] + b[0] / g, k[1] + b[1] / g, k[0] + b[2] / g, k[1] + b[3] / g)


def murekkep(a, renk):
    return (a[..., 2].astype(int) < K.DUZ[renk][2] - 45) if renk in ("LC", "PW") else (a[..., 1] > {"MB": 62, "BN": 45, "EN": 85, "DB": 45}[renk])


def ton_olc(d, maske):
    """murekkebin ic pikselleri (cok inceyse hepsi)"""
    r = d[cv2.erode(maske.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0].astype(np.float32)
    return r if len(r) > 30 else d[maske].astype(np.float32)


def ozgun(yol, en, boy, g, renk, zemin):
    """ozgun cizim ayni boyda, ayni zeminde, ayni olcumle: (R, G, B, R sacilimi), murekkep maskesi (cevresinde PAY piksel bosluk). Ince cizgide zemin karismasi iki tarafta da ayni olur."""
    k = K.kutu(K._alfa20(yol))
    return ayni_boy(np.asarray(Image.open(yol))[k[1]:k[3], k[0]:k[2]], en, boy, g, renk, zemin)


def ayni_boy(im, en, boy, g, renk, zemin):
    im = im.astype(np.float32)
    al = im[..., 3:] / 255
    q = min(g, 1)                                          # dosya 1600'den kucukse once dosya boyunda, sonra 1600 birime buyutulur (olcum de oyle yapar)
    im = cv2.resize(np.dstack([im[..., :3] * al, al]), (round(en * q), round(boy * q)), interpolation=cv2.INTER_AREA)
    im = cv2.copyMakeBorder(im[..., :3] + (1 - im[..., 3:]) * np.float32(zemin), PAY, PAY, PAY, PAY, cv2.BORDER_CONSTANT, value=[float(z) for z in zemin])
    if q < 1:
        im = cv2.resize(im, None, fx=1 / q, fy=1 / q, interpolation=cv2.INTER_LINEAR)
    m = murekkep(im, renk)
    r = ton_olc(im, m)
    return [float(v) for v in (*r.mean(0), r[:, 0].std())], m


E_KOVA_KALIN = .08        # olculdu (30 Ara 2026): 7 dogru poster 0,978-1,020; cizgi payi 0 / yarim / 1,5 / 2 kat: 0,755 / 0,902 / 1,171 / 1,298


def kova_kalin(yol):
    """buyuk Kova-Kova sembolunun beklenen hali: ozgun cizim, cizgisi her yandan 13 / 4603 en kadar kalin (kova_sembol.py'den bagimsiz hesap; istek "kova": 1)"""
    k = K.kutu(K._alfa20(yol))
    a = np.asarray(Image.open(yol))[k[1]:k[3], k[0]:k[2]]
    r = round(a.shape[1] * 13 / 4603)
    p = np.pad(a, ((r, r), (r, r), (0, 0)))
    yy, xx = np.mgrid[-r:r + 1, -r:r + 1]
    al = cv2.dilate(p[..., 3], (xx ** 2 + yy ** 2 <= (r + .5) ** 2).astype(np.uint8))
    y, x = distance_transform_edt(p[..., 3] < 200, return_distances=False, return_indices=True)
    return np.dstack([p[y, x, :3], al]), a.shape[1]


def parca(m, b, x, y):
    """(eksik, fazla) en buyuk parca: m olculen, b beklenen murekkep; b'nin sol ustu m'de (x, y). 3 piksele kadar kenar farki sayilmaz."""
    B = np.zeros(m.shape, np.uint8)
    b = b[max(0, -y):m.shape[0] - y, max(0, -x):m.shape[1] - x]
    B[max(0, y):max(0, y) + b.shape[0], max(0, x):max(0, x) + b.shape[1]] = b
    m = m.astype(np.uint8)
    return K._en_buyuk((B > 0) & ~(cv2.dilate(m, K7) > 0)), K._en_buyuk((m > 0) & ~(cv2.dilate(B, K7) > 0))


def temel(i, H):
    """tasarim olculeri, 1600 ende: (grup merkezi y, isim taban y, not taban y, not boyu)"""
    ek = (H - 2000) / 2
    y1, y2 = 1652 + 1.06 * ek, 1768 + 1.10 * ek
    if not i["isim1"] and not i["mesaj"]:
        return 965 + ek, None, None, None
    cy = 770 + .86 * ek + (10 if i["cift"] == "CAPRICORN" and H < 2016 else 0)      # Oglak 4:5: uzun Koc-Oglak sembolunun kenar payi icin (tasarim: tek_uret.KAY)
    if not i["isim1"]:
        return cy, None, 1690 + 1.06 * ek, 84
    return cy, y1 if i["mesaj"] else y1 + 34, y2 if i["mesaj"] else None, 66


def yazi_kutu(T, t, font, cx, y, f, en_cok):
    ad, aralik, lnum = font
    im = K.yazi_maske(t, T / "standart/SON/kod/run" / ad, 700, aralik, lnum, 480, 5)
    k = K.kutu(im)
    w = (k[2] - k[0]) / 480
    f = min(f, en_cok / w)
    return cx - w * f / 2, y - (960 - k[1]) / 480 * f, cx + w * f / 2, y + (k[3] - 960) / 480 * f


def beklenen(i, T, H):
    """oge adi -> (kutu, karsilastirma maskesi)"""
    b, o = i["cift"], {}
    cy, y1, y2, f2 = temel(i, H)
    a = K._alfa20(T / f"semboller12/{b}.png")
    k = K.kutu(a)
    ys, xs = np.nonzero(a[k[1]:k[3], k[0]:k[2]])
    w, h = k[2] - k[0], k[3] - k[1]
    q = R_ECL * .655 / np.hypot(xs - w / 2, ys - h / 2).max()
    kut = lambda cx, cy_, w_, h_: (cx - w_ / 2, cy_ - h_ / 2, cx + w_ / 2, cy_ + h_ / 2)
    o["orta"] = kut(800, cy - 14, w * q, h * q), K.alfa_maske(T / f"semboller12/{b}.png")
    for n, s in enumerate(SIRA):
        yol = T / f"semboller78/{'_'.join(sorted((b, s)))}_ana.png"
        k = K.kutu(K._alfa20(yol))
        w, h = k[2] - k[0], k[3] - k[1]
        q, t = min(128 / (w * h) ** .5, 158 / max(w, h)), np.radians(30 * n)
        maske = K.alfa_maske(yol)
        if i.get("kova") and b == s == "AQUARIUS":         # Serdar 30 Ara 2026: 1,35 kat buyuk ve biraz kalin; obur 11 sembol ayni
            im, w0 = kova_kalin(yol)
            maske, (h, w), q = im[..., 3] > 127, im.shape[:2], 158 / w0 * 1.35
        o["halka_" + s] = kut(800 + R_HALKA * np.sin(t), cy - R_HALKA * np.cos(t), w * q, h * q), maske
    for ad, t, font, y, f, en in (("isim", i["isim1"], CIN, y1, 104, 1240), ("not", i["mesaj"], COI, y2, f2, 1200)):
        if t:
            o[ad] = yazi_kutu(T, t, font, 800, y, f, en), K.yazi_maske(t, T / "standart/SON/kod/run" / font[0], 700, *font[1:])
    return o, cy


def eclips(T, H, cy):
    e = K.oge_alfa(T, "ecl")
    q = R_ECL / 2800
    n = np.nonzero(e[:, e.shape[1] // 2] > 20)[0]
    d = cv2.resize(e.astype(np.float32) / 255, None, fx=q, fy=q, interpolation=cv2.INTER_AREA)
    y, x = round(cy - ((n[0] + n[-1]) / 2 + 2800) * q), round(800 - d.shape[1] / 2)
    m = np.zeros((H, OW), np.float32)
    m[y:y + d.shape[0], x:x + d.shape[1]] = d[:H - y]
    return m


def olc(a, i, T):
    H0, W0 = a.shape[:2]
    H = round(H0 * OW / W0)
    o, g = {}, W0 / OW
    kucuk = cv2.resize(a, (OW, H), interpolation=cv2.INTER_AREA if W0 > OW else cv2.INTER_LINEAR)
    M = murekkep(kucuk, i["renk"])
    kalan = M.copy()
    yil = json.loads((T / "uretici/parilti_tek.json").read_text())
    n, par = 0, []
    for x, y, R in yil:
        X, Yy, r = x, y * H / 2000, max(3, round(R * 1.35))
        d = np.s_[max(0, round(Yy) - r):round(Yy) + r + 1, max(0, round(X) - r):round(X) + r + 1]
        n += bool(M[round(Yy) - 1:round(Yy) + 2, round(X) - 1:round(X) + 2].any())
        m = M[d]
        par.append((round(float(m.sum() / R ** 2), 2), K.altin_orani(kucuk[d][m].astype(np.float32))))
        kalan[d] = False
    o["parilti_bicim"] = (all(K.PARILTI_ALAN[0] <= p <= K.PARILTI_ALAN[1] and q >= K.PARILTI_ALTIN for p, q in par), (min(p for p, _ in par), max(p for p, _ in par), min(q for _, q in par)))
    o["parilti_16"] = (n == 16 and len(yil) == 16, n)
    M = kalan.copy()
    kb = K.kutu(M)
    pay = None if kb is None else round(min(kb[0], kb[1], OW - kb[2], H - kb[3]) / OW, 3)
    o["kenar_payi"] = (pay is not None and pay >= KENAR, pay)
    bek, cy = beklenen(i, T, H)
    # eclips: resmi cizimin yerinde, ayni kalinlikta
    C = eclips(T, H, cy)
    k3 = K7
    genis = cv2.dilate((C > .05).astype(np.uint8), k3) > 0
    yy, xx = np.mgrid[0:H, 0:OW]
    bant = np.abs(np.hypot(xx - 800, yy - cy) - R_ECL) < 46
    p_ = [((C > .75) & ~(cv2.dilate(M.astype(np.uint8), k3) > 0)), bant & M & ~genis, (cv2.erode((C > .5).astype(np.uint8), k3) > 0) & ~M]
    p_ = tuple(K._en_buyuk(x.astype(np.uint8)) for x in p_)
    o["eclips"] = (max(p_) <= K.E_CEMBER, p_)
    kalan[genis] = False
    yer, altin, ton, oz, prc = {}, {}, {}, {}, {}

    def renk_olc(ad, maske, d):
        r = ton_olc(kucuk[d], maske)
        altin[ad] = K.altin_orani(r)
        ton[ad] = [round(float(v), 1) for v in (*r.mean(0), r[:, 0].std())] if len(r) else [0] * 4

    renk_olc("eclips", M & genis, np.s_[:, :])
    for ad, (e0, ref) in bek.items():
        e = e0
        x0, y0, x1, y1 = round(e[0] - 14), round(e[1] - 14), round(e[2] + 14), round(e[3] + 14)
        tam = K._tam_boy(a, i, x0, x1, y0, y1, g)
        k = K.kutu(tam > .5)
        ref, e = olcekle(ref, e, g)
        yer[ad] = 999 if k is None else round(max(abs(float(p) - q) for p, q in zip((k[0] / g + x0, k[1] / g + y0, k[2] / g + x0, k[3] / g + y0), e)), 1)
        yuk, tol, esik = {"orta": (900, 9, K.E_SEMBOL), "isim": (200, 4, K.E_YAZI), "not": (260, 4, K.E_YAZI)}.get(ad, (300, 6, K.E_SIMGE))
        l, orn = K.leke(tam, ref, yuk, tol)
        o[ad] = (l <= esik and orn <= 1, (round(l, 5), round(orn, 4)))
        d = np.s_[y0:y1, x0:x1]
        renk_olc(ad, M[d], d)
        if ad not in ("isim", "not"):
            bos = cv2.dilate(M[d].astype(np.uint8), np.ones((9, 9), np.uint8)) == 0
            yol = f"semboller12/{i['cift']}.png" if ad == "orta" else f"semboller78/{'_'.join(sorted((i['cift'], ad[6:])))}_ana.png"
            zem = np.median(kucuk[d][bos], axis=0) if bos.any() else (0, 0, 0)
            if i.get("kova") and ad == "halka_AQUARIUS" and i["cift"] == "AQUARIUS":
                tn, mb = ayni_boy(kova_kalin(T / yol)[0], e0[2] - e0[0], e0[3] - e0[1], g, i["renk"], zem)
            else:
                tn, mb = ozgun(T / yol, e0[2] - e0[0], e0[3] - e0[1], g, i["renk"], zem)
            q = 1 / min(g, 1)
            if i.get("kova") and ad == "halka_AQUARIUS" and i["cift"] == "AQUARIUS":      # boy tutsa da cizgi kalinligi ayri sinanir: murekkep alani / beklenen alan
                kk = float(M[d].sum() / mb.sum())
                o["kova_kalinlik"] = (abs(kk - 1) <= E_KOVA_KALIN, round(kk, 3))
            prc[ad] = parca(M[d], mb, round(e0[0] - PAY * q) - x0, round(e0[1] - PAY * q) - y0)
            if ad != "orta":                               # ortadaki burc ureticide altin tablosuyla boyanir: tonu ALTIN_ORT ile olculur
                oz[ad] = tn
        kalan[d] = False
    o["aciklanamayan_murekkep"] = (int(kalan.sum()) == 0, int(kalan.sum()))
    o["sembol_parcasi"] = (all(max(p) <= E_PARCA for p in prc.values()), prc)
    o["yer_ve_buyukluk"] = (all(f <= (K.E_YER_YAZI if ad in ("isim", "not") else E_YER_HALKA if "halka" in ad else K.E_YER) for ad, f in yer.items()), yer)
    o["altin_rengi"] = (all(v >= K.E_ALTIN for ad, v in altin.items() if "halka" not in ad) and all(v >= .7 for v in altin.values()), altin)
    # halka sembollerinin tonu cizimden cizime degisir: olcu kendi ozgun cizimidir
    sr = {ad: [round(x / max(y, 1e-3), 3) for x, y in zip(ton[ad], t)] for ad, t in oz.items()}
    o["altin_tonu"] = (all(alt <= v <= ust for ad, t in ton.items() if "halka" not in ad for v, (alt, ust) in zip(t, K.ALTIN_ORT))
                       and all(t[3] >= K.ALTIN_SACILIM for t in ton.values()), {k: v for k, v in ton.items() if "halka" not in k})
    o["halka_tonu"] = (all(abs(v - 1) <= E_TON for r in sr.values() for v in r[:2]) and all(abs(r[2] - 1) <= 2 * E_TON and r[3] >= E_TON_SACILIM for r in sr.values()), sr)
    # zemin: murekkep cevresi disi, 16 px blok ortalamasi
    dis = cv2.dilate((M | K._yildiz_maske(yil, H)).astype(np.uint8), np.ones((25, 25), np.uint8)) == 0
    h, w = H // 16, OW // 16
    blok = lambda x: x[:h * 16, :w * 16].reshape(h, 16, w, 16, -1)
    dis = blok(dis).all((1, 3))[..., 0]
    A, B = K.zemin_bloklari(a, i, T, H)
    fark = np.abs(A - B).max(2)[dis]
    o["zemin"] = (fark.size > .2 * h * w and float(fark.max()) <= K.zemin_siniri(i), (round(float(fark.max()), 2), round(fark.size / (h * w), 2)))
    return o


def olc_yeni(a, i, T):
    """yeni altinli poster: olc() ile ayni olcumler; eski altinin sabit ton araliklari yerine her oge bu burcun tablosuyla boyanmis haliyle karsilastirilir (dijital paketteki altin_boya, ayni 4 sinir)"""
    import tek_dijital_kapi as D
    o = olc(a, i, T)
    o.pop("altin_tonu")
    r = o.pop("altin_rengi")[1]
    o["sembol_altin"] = (all(v >= .7 for ad, v in r.items() if "halka" in ad), min(v for ad, v in r.items() if "halka" in ad))
    o["altin_boya"] = D.altin_boya(a, i, T, sys.modules[__name__])
    return o
