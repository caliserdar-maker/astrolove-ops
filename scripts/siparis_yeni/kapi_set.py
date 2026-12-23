#!/usr/bin/env python3
"""Poster seti (3'lu ve 2'li) cikti kapisi (23 Ara 2026). kapi.denetle cagirir; uretim kodu CAGRILMAZ, yerlesim sayilari burada yeniden yazilidir.

Dosyalar: 3'lude <ad>_1_Left.png, _2_Center.png, _3_Right.png; 2'lide _1_Left.png, _2_Right.png; + tek onizleme. Her panoda: tur, piksel, 300 dpi, 16 parilti, hilal ya da cember, burc ya da cift sembolu,
isim ya da mesaj (dogru kisi dogru tarafta), yer ve buyukluk, yeni altin (altin_boya), aciklanamayan murekkep, kenar payi, zemin. Onizleme uc panonun kendisi mi.
Biri bile tutmazsa FAIL. Ortak olcum araclari ve esikler kapi.py / kapi_tek.py'den."""
import json

import cv2
import numpy as np
from PIL import Image

import kapi as K
from girdi import SET_DUVAR, SET_ONIZLEME, SET_PANO, dosya_adi
from kapi import OW
from kapi_tek import E_PARCA, E_TON, E_TON_SACILIM, PAY, murekkep, olcekle, ozgun, parca, ton_olc

U = 1600.0
CIN, COI = ("Cinzel-VF.ttf", .10, False), ("Corm-Italic-VF.ttf", 1.6 / 72, True)
# poster eni cinsinden onayli yan pano yerlesimi: sol pano; sag pano ayna. 3: Y7 v4; 2: ikili KESIN (Serdar 23 Ara 14:30), altta kucuk eclips icinde cift sembolu
YAN = {3: dict(yay=(.623, .5635, .503), burc=(.5625, .346, .284), isim=1.083, orta=.6315), 2: dict(yay=(.623, .490, .480), burc=(.490, .330, .272), isim=1.140, orta=.625)}
AC = 54.5
ISIM_F, ISIM_EN = .0545, .62
ORTA_Y, ORTA_R, SEMBOL_R, MESAJ_Y = .568, .371, .237, 1.083
KUCUK_Y, KUCUK_R, KUCUK_KAT = .990, .075, 1.7              # 2'li: kucuk eclips; cizgisi resmi eclipsin 1,7 kati, icindeki sembol 3'lunun orta panosundaki oranda
K7 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
E_ONIZLEME = 4.0
E_ONIZLEME_BLOK = 10.0                                    # panodaki en farkli 20 px blok: dogru 7 sette en cok 1.9, ters sira en az 91, silinmis isim en az 87 (23 Ara; ortalama tek basina krem sette ters sirayi kaciriyordu)


def dikey(H, orta):
    return lambda v: H / 2 + (v - orta) * U * (1 + .55 * (H / 2000 - 1))


def _kalinlik(T):
    e = K.oge_alfa(T, "ecl")
    return float((e[:, e.shape[1] // 2] > 128).sum())


def _yay(k, r, y, x, yon, ac):
    """yaricap r, en kalin yeri k piksel, uclari sivri yay; yon: ortasinin acisi (derece)"""
    f = np.abs((np.degrees(np.arctan2(y, x)) - yon + 180) % 360 - 180)
    kal = k * np.clip(1 - (f / ac) ** 3.2, 0, 1)
    return np.round(np.clip(kal / 2 - np.abs(np.hypot(x, y) - r) + .5, 0, 1) * np.clip(kal / 2, 0, 1) * 255) / 255


def hilal(T, sag, n):
    """(alfa, 1600 birimde olcek, tuvalin sol ustunun hilal merkezine gore yeri); tuval uretimdekiyle ayni boyda ki altinin ince dokusu da ayni olsun"""
    k, r, q = _kalinlik(T), YAN[n]["yay"][2] * 2800 / ORTA_R, U * ORTA_R / 2800
    if n == 3:
        ac = np.radians(AC)
        h, w = int(2 * r * np.sin(ac) + 4 * k), int(r * (1 - np.cos(ac)) + 4 * k)
        a = _yay(k, r, (np.arange(h) - h / 2 + .5).astype(np.float32)[:, None], (np.arange(w) - r - 2 * k + .5).astype(np.float32)[None], 180, AC)
        x0 = -(r + 2 * k) * q
        if sag:
            a, x0 = a[:, ::-1], -x0 - w * q
        return a.astype(np.float32), q, x0, -h * q / 2
    yon = 0 if sag else 180
    t = np.radians(np.linspace(yon - AC, yon + AC, 400))
    xs, ys = r * np.cos(t), r * np.sin(t)
    x0, y0 = xs.min() - 2 * k, ys.min() - 2 * k
    w, h = int(xs.max() + 2 * k - x0) + 1, int(ys.max() + 2 * k - y0) + 1
    a = _yay(k, r, (np.arange(h) + y0 + .5).astype(np.float32)[:, None], (np.arange(w) + x0 + .5).astype(np.float32)[None], yon, AC)
    return a.astype(np.float32), q, x0 * q, y0 * q


def kucuk_eclips(T):
    """resmi eclipsin aci aci olculen kalinligi x 1,7; (alfa, tuval merkezi, yaricap), tuval yaricapi 1000 piksel"""
    s = 1000 / 2800
    a = cv2.resize(K.oge_alfa(T, "ecl").astype(np.float32) / 255, None, fx=s, fy=s, interpolation=cv2.INTER_AREA)
    m = np.nonzero(K.oge_alfa(T, "ecl")[:, K.oge_alfa(T, "ecl").shape[1] // 2] > 20)[0]
    cx, cy = a.shape[1] / 2, ((m[0] + m[-1]) / 2 + 2800) * s
    y, x = np.mgrid[:a.shape[0], :a.shape[1]].astype(np.float32) + .5
    d, N = np.hypot(x - cx, y - cy), 1440
    A = np.bincount((((np.arctan2(y - cy, x - cx) + np.pi) / (2 * np.pi) * N).astype(int) % N).ravel(), a.ravel(), N)
    r0 = float((a * d).sum() / a.sum())
    t = A / (r0 * 2 * np.pi / N)
    t = np.convolve(np.r_[t[-8:], t, t[:8]], np.ones(9) / 9, "same")[8:-8] * (A > 0)
    n = int(2 * (r0 + KUCUK_KAT * t.max()) + 128)
    y, x = np.mgrid[:n, :n].astype(np.float32) + .5 - n / 2
    k = np.interp((np.arctan2(y, x) + np.pi) / (2 * np.pi) * N - .5, np.arange(N), t, period=N).astype(np.float32) * KUCUK_KAT
    al = np.clip(k / 2 - np.abs(np.hypot(x, y) - r0) + .5, 0, 1) * np.clip(k / 2, 0, 1)
    return (np.round(al * 255) / 255).astype(np.float32), n


def serp(C, al, q, x, y):
    """al (q kati kucuk) 1600 enlik C'ye, sol ustu (x, y)"""
    d = cv2.resize(al, None, fx=q, fy=q, interpolation=cv2.INTER_AREA)
    y, x = round(y), round(x)
    C[y:y + d.shape[0], x:x + d.shape[1]] = np.maximum(C[y:y + d.shape[0], x:x + d.shape[1]], d)


def yazi_kutu(T, t, font, y, f):
    im = K.yazi_maske(t, T / "standart/SON/kod/run" / font[0], 700, font[1], font[2], 480, 5)
    k = K.kutu(im)
    en = (k[2] - k[0]) / 480 * f
    return 800 - en / 2, y - (960 - k[1]) / 480 * f, 800 + en / 2, y + (k[3] - 960) / 480 * f


def yazi_eni(T, t, font):
    k = K.kutu(K.yazi_maske(t, T / "standart/SON/kod/run" / font[0], 700, font[1], font[2], 480, 5))
    return (k[2] - k[0]) / 480


def olc(a, i, T, n):
    """n: 0 sol, 1 orta (yalniz 3'lu), 2 sag"""
    H0, W0 = a.shape[:2]
    H, g, o = round(H0 * OW / W0), W0 / OW, {}
    yan = YAN[i["set"]]
    Y = dikey(H, yan["orta"])
    kucuk = cv2.resize(a, (OW, H), interpolation=cv2.INTER_AREA if W0 > OW else cv2.INTER_LINEAR)
    M = murekkep(kucuk, i["renk"])
    yil = json.loads((T / "uretici" / ("yildiz_set.json" if i["set"] == 3 else "yildiz_ikili4.json")).read_text())[f"UC{n}" if i["set"] == 3 else f"5-{n}"]
    say, par = 0, []
    for x, y, R in yil:
        X, Yy, r = x, y * H / 2000, max(3, round(R * 1.35))
        d = np.s_[max(0, round(Yy) - r):round(Yy) + r + 1, max(0, round(X) - r):round(X) + r + 1]
        say += bool(M[round(Yy) - 1:round(Yy) + 2, round(X) - 1:round(X) + 2].any())
        m = M[d].copy()
        par.append((round(float(m.sum() / R ** 2), 2), K.altin_orani(kucuk[d][m].astype(np.float32))))
        M[d] = False
    o["parilti_bicim"] = (all(K.PARILTI_ALAN[0] <= p <= K.PARILTI_ALAN[1] and q >= K.PARILTI_ALTIN for p, q in par), (min(p for p, _ in par), max(p for p, _ in par), min(q for _, q in par)))
    o["parilti_16"] = (say == 16 and len(yil) == 16, say)
    kalan, kb = M.copy(), K.kutu(M)
    pay = None if kb is None else round(min(kb[0], kb[1], OW - kb[2], H - kb[3]) / OW, 3)
    o["kenar_payi"] = (pay is not None and pay >= K.KENAR, pay)

    # cizgi: ortada resmi eclips, yanlarda hilal; tam yerinde, ayni kalinlikta
    S, bek, ref = {}, {}, {}
    if n == 1:
        cy, C = Y(ORTA_Y), K.cember_maske(T, H, Y(ORTA_Y), ORTA_R * U)
        S["cember"] = K.cember_sekli(T)
    else:
        C = np.zeros((H, OW), np.float32)
        al, q, dx, dy = hilal(T, n == 2, i["set"])
        cx, cy = (yan["yay"][0] if n == 0 else 1 - yan["yay"][0]) * U, Y(yan["yay"][1])
        serp(C, al, q, cx + dx, cy + dy)
        S["hilal"] = (al, 0, (0, 0, al.shape[1], al.shape[0]))
        bek["hilal"] = (cx + dx, cy + dy, cx + dx + al.shape[1] * q, cy + dy + al.shape[0] * q)
        if i["set"] == 2:
            al, en = kucuk_eclips(T)
            q = KUCUK_R * U / 1000
            serp(C, al, q, 800 - en * q / 2, Y(KUCUK_Y) - en * q / 2)
            S["eclips"] = (al, 0, (0, 0, en, en))
            bek["eclips"] = (800 - en * q / 2, Y(KUCUK_Y) - en * q / 2, 800 + en * q / 2, Y(KUCUK_Y) + en * q / 2)
    genis = cv2.dilate((C > .05).astype(np.uint8), K7) > 0
    p = [((C > .75) & ~(cv2.dilate(M.astype(np.uint8), K7) > 0)), (cv2.erode((C > .5).astype(np.uint8), K7) > 0) & ~M]
    p = tuple(K._en_buyuk(x.astype(np.uint8)) for x in p)
    o["cizgi"] = (max(p) <= K.E_CEMBER and bool((C > .75).any()), p)
    kalan[genis] = False

    # oge kutulari
    if n == 1 or i["set"] == 2:
        yol = T / f"semboller78/{i['cift']}_ana.png"
        s = K._alfa20(yol)
        k = K.kutu(s)
        ys, xs = np.nonzero(s[k[1]:k[3], k[0]:k[2]])
        w, h = k[2] - k[0], k[3] - k[1]
        q = SEMBOL_R * (1 if n == 1 else KUCUK_R / ORTA_R) * U / np.hypot(xs - w / 2, ys - h / 2).max()
        cy = Y(ORTA_Y if n == 1 else KUCUK_Y)
        bek["sembol"], ref["sembol"] = (800 - w * q / 2, cy - h * q / 2, 800 + w * q / 2, cy + h * q / 2), K.alfa_maske(yol)
    if n == 1:
        f, en = ((.058, .76) if i["renk"] in ("PW", "LC") else (.0475, .72))
        t, font, ad = i["mesaj"], COI, "mesaj"
        f = min(f * U, en * U / yazi_eni(T, t, font))
    else:
        burc = i["burc1"] if n == 0 else i["burc2"]
        S["burc"] = K.simge_sekli(T, burc, 3000)
        h, w = S["burc"][0].shape
        q, cy = min(yan["burc"][1] * U / w, yan["burc"][2] * U / h), Y(yan["burc"][0])
        bek["burc"], ref["burc"] = (800 - w * q / 2, cy - h * q / 2, 800 + w * q / 2, cy + h * q / 2), S["burc"][0] > .5
        t, font, ad = i["isim1"] if n == 0 else i["isim2"], CIN, "isim"
        f = min(ISIM_F * U, *(ISIM_EN * U / yazi_eni(T, z, font) for z in (i["isim1"], i["isim2"])))   # iki isim ayni harf boyunda
    bek[ad], ref[ad], S[ad] = yazi_kutu(T, t, font, Y(MESAJ_Y if n == 1 else yan["isim"]), f), K.yazi_maske(t, T / "standart/SON/kod/run" / font[0], 700, *font[1:]), K.yazi_sekli(T, t, *font)

    yer, prc = {}, {}
    for ad_, r in ref.items():
        e = bek[ad_]
        x0, y0, x1, y1 = round(e[0] - 14), round(e[1] - 14), round(e[2] + 14), round(e[3] + 14)
        tam = K._tam_boy(a, i, x0, x1, y0, y1, g)
        halka = ad_ == "sembol" and n != 1                # kucuk eclips sembolun kutusuna girebilir: kendi cizgisi (yalniz o bant) burada olculmez, cizgi ve altin_boya'da olculur
        if halka:
            tam = np.where(cv2.resize(genis[y0:y1, x0:x1].astype(np.uint8), tam.shape[::-1], interpolation=cv2.INTER_NEAREST) > 0, 0, tam)
        k = K.kutu(tam > .5)
        r, e = olcekle(r, e, g)
        yer[ad_] = 999 if k is None else round(max(abs(float(u) - v) for u, v in zip((k[0] / g + x0, k[1] / g + y0, k[2] / g + x0, k[3] / g + y0), e)), 1)
        yazi = ad_ in ("isim", "mesaj")
        l, orn = K.leke(tam, r, *((200 if ad_ == "isim" else 260, 4) if yazi else (900, 9)))
        o[ad_] = (l <= (K.E_YAZI if yazi else K.E_SEMBOL) and orn <= 1, (round(l, 5), round(orn, 4)))
        if not yazi:                                       # kucuk delik ya da leke: ozgun cizimin ayni boydaki murekkebiyle
            d, c = np.s_[max(0, y0):y1, max(0, x0):x1], bek[ad_]
            bos = cv2.dilate(M[d].astype(np.uint8), np.ones((25, 25), np.uint8)) == 0
            tn, mb = ozgun(T / (f"semboller12/{burc}.png" if ad_ == "burc" else f"semboller78/{i['cift']}_ana.png"), c[2] - c[0], c[3] - c[1], g, i["renk"], np.median(kucuk[d][bos], axis=0) if bos.any() else (0, 0, 0))
            q = 1 / min(g, 1)
            if ad_ == "sembol" and n != 1:                 # kucuk sembol: ozgun cizimin ayni boydaki tonuyla (tek burc halkasindaki kural)
                r = ton_olc(kucuk[d], M[d] & ~genis[d])
                v = [round(float(p_ / max(q_, 1e-3)), 3) for p_, q_ in zip((*r.mean(0), r[:, 0].std()), tn)]
                o["sembol_tonu"] = (all(abs(z - 1) <= E_TON for z in v[:2]) and abs(v[2] - 1) <= 2 * E_TON and v[3] >= E_TON_SACILIM, v)
            prc[ad_] = parca(M[d] & ~genis[d] if halka else M[d], mb, round(c[0] - PAY * q) - max(0, x0), round(c[1] - PAY * q) - max(0, y0))
        kalan[y0:y1, x0:x1] = False
    o["aciklanamayan_murekkep"] = (int(kalan.sum()) == 0, int(kalan.sum()))
    o["sembol_parcasi"] = (all(max(p) <= E_PARCA for p in prc.values()), prc)
    o["yer_ve_buyukluk"] = (all(v <= (K.E_YER_YAZI if u in ("isim", "mesaj") else K.E_YER) for u, v in yer.items()), yer)
    if n == 1:                                             # ozgun cift sembolu boyanmaz: rengi kendi cizimiyle ayni kalir
        e = bek["sembol"]
        d = np.s_[int(e[1]):int(e[3]) + 1, int(e[0]):int(e[2]) + 1]
        r = kucuk[d][cv2.erode(M[d].astype(np.uint8), np.ones((3, 3), np.uint8)) > 0].astype(np.float32)
        oz = np.asarray(Image.open(yol))
        oz = oz[oz[..., 3] > 250][:, :3].astype(np.float32)
        v = [round(float(p_ / q_), 3) for p_, q_ in zip((*r.mean(0), r[:, 0].std()), (*oz.mean(0), oz[:, 0].std()))] if len(r) else [0] * 4
        o["sembol_tonu"] = (all(abs(z - 1) <= .05 for z in v[:3]) and v[3] >= .85, v)
    o["altin_boya"] = K.altin_boya(a, i, T, bek, None, H, S, (ORTA_R * U, Y(ORTA_Y)))

    # zemin: murekkep cevresi disi, 16 px blok ortalamasi
    dis = cv2.dilate((murekkep(kucuk, i["renk"]) | K._yildiz_maske(yil, H)).astype(np.uint8), np.ones((25, 25), np.uint8)) == 0
    z = K.beklenen_zemin(i["renk"], OW // 4, H // 4, T)
    h, w = H // 16, OW // 16
    blok = lambda x: x[:h * 16, :w * 16].reshape(h, 16, w, 16, -1)
    dis = blok(dis).all((1, 3))[..., 0]
    A = blok(kucuk.astype(np.float32)).mean((1, 3))
    B = blok(cv2.resize(cv2.GaussianBlur(z, (0, 0), 1.5) if i["renk"] not in K.DUZ else z, (OW, H), interpolation=cv2.INTER_LINEAR)).mean((1, 3))
    fark = np.abs(A - B).max(2)[dis]
    o["zemin"] = (fark.size > .3 * h * w and float(fark.max()) <= K.E_ZEMIN["baski"], (round(float(fark.max()), 2), round(fark.size / (h * w), 2)))
    return o


def onizleme(yollar, mo):
    """onizlemedeki yerler, sirasiyla bu dosyalarin kucuk hali mi; aralarda duvar rengi mi"""
    en, ara = SET_ONIZLEME
    im = np.asarray(Image.open(mo).convert("RGB"), np.float32)
    P = [Image.open(y).convert("RGB") for y in yollar]
    boy = round(en * P[0].height / P[0].width)
    if im.shape != (boy + 2 * ara, len(P) * (en + ara) + ara, 3):
        return False, list(im.shape)
    duvar, f, g = np.ones(im.shape[:2], bool), [], []
    blok = lambda x: x[:boy // 20 * 20, :en // 20 * 20].reshape(boy // 20, 20, en // 20, 20, 3).mean((1, 3))
    for n, p in enumerate(P):
        d = np.s_[ara:ara + boy, ara + n * (en + ara):ara + n * (en + ara) + en]
        kucuk = np.asarray(p.resize((en, boy), Image.BOX), np.float32)
        f.append(round(float(np.abs(kucuk - im[d]).mean()), 2))
        g.append(round(float(np.abs(blok(kucuk) - blok(im[d])).max()), 1))
        duvar[d] = False
    f.append(round(float(np.abs(im[duvar] - np.float32(SET_DUVAR)).mean()), 2))
    return max(f) < E_ONIZLEME and max(g) < E_ONIZLEME_BLOK, [f, g]


def denetle(i, klasor, T):
    ad, pano = dosya_adi(i), SET_PANO[i["set"]]
    yollar = [klasor / f"{ad}_{n}_{p}.png" for n, p in enumerate(pano, 1)]
    mo = klasor / f"{ad}_Preview.jpg"
    o = {"dosya_adlari": ({p.name for p in klasor.iterdir()} == {p.name for p in (*yollar, mo)}, None)}
    if not o["dosya_adlari"][0]:
        return o
    for n, yol in enumerate(yollar):
        im, on = Image.open(yol), f"{n + 1}_{pano[n]}."
        dpi = im.info.get("dpi") or (0, 0)
        tek = dict(tur=(im.format == "PNG" and im.mode == "RGB", im.format), piksel=(im.size == K.PX[i["olcu"]], im.size), dpi_300=(all(abs(d - 300) < .1 for d in dpi), None),
                   boyut=(yol.stat().st_size < K.SINIR["baski"], round(yol.stat().st_size / 1e6, 1)), renk_profili=(bool(im.info.get("icc_profile")), None))
        if tek["piksel"][0]:
            tek.update(olc(np.asarray(im), i, T, n if i["set"] == 3 else 2 * n))
        o.update({on + k: v for k, v in tek.items()})
    if all(v[0] for k, v in o.items() if k.endswith("piksel")):
        o["onizleme"] = onizleme(yollar, mo)
        with Image.open(mo) as g:                           # ekranda gorulen dosya: zemin halkasiz, lekesiz ve ortak aractan (Serdar 23 Ara)
            z = K.zemin_kapisi(g)
        o["halkasiz_onizleme"] = (z["gecti"], [z[x] for x in ("neden", "halka", "leke", "kum")])
    return o
