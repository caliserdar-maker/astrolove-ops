#!/usr/bin/env python3
"""2027 cift takviminin son kontrolu (24 Ara 2026; ozel_kapi.py cagirir). Uretim kodu cagrilmaz: bitmis sayfalarin goruntusunden olculur.
Kapak (halka, cift sembolu, iki burc, iki isim, kapak satiri, zemin), her sayfanin basligindaki cift, 12 ayin gun izgarasi ve kisisel tarihlerin kalp isaretleri siparisle karsilastirilir."""
import ast
import calendar
import datetime
import itertools

import cv2
import numpy as np


def cizgiler(a, eksen, pay=5, esik=4.):
    """boydan boya giden ince cizgilerin yerleri. eksen 0: yatay cizgilerin y'si, 1: dikey cizgilerin x'i. Cizgi iki yanindaki zeminden (koyu ya da acik) belirgin ayrilir."""
    g = a.astype(np.float32).mean(2)
    g = g if eksen == 0 else g.T
    p = np.zeros(g.shape[0])
    p[pay:-pay] = np.median(g[pay:-pay] - (g[:-2 * pay] + g[2 * pay:]) / 2, 1) * (1 if np.median(g) < 128 else -1)
    o, n = [], pay
    while n < len(p) - pay:
        if p[n] > esik:
            s = n
            while n < len(p) and p[n] > esik:
                n += 1
            o.append((s + n - 1) / 2)
        n += 1
    return [x for k, x in enumerate(o) if k == 0 or x - o[k - 1] > 3 * pay]


def kalp_mi(m):
    """parca kalp cizgisi mi: ustte iki tepe ve arada cukur, altta ortada tek uc, icinde bosluk, saga sola simetrik"""
    h, w = m.shape
    if not .75 <= w / h <= 1.35:
        return False
    ust = np.where(m.any(0), m.argmax(0), h) / h
    alt = np.where(m.any(0), h - 1 - m[::-1].argmax(0), 0) / h
    c = lambda v, a, b: v[round(w * a):max(round(w * a) + 1, round(w * b))]
    cukur = np.median(c(ust, .46, .54)) - max(c(ust, .15, .35).min(), c(ust, .65, .85).min())
    d = cv2.floodFill(np.pad(m.astype(np.uint8), 1), None, (0, 0), 2)[1]
    ic = (d[1:-1, 1:-1] == 0).mean()
    return bool(cukur > .08 and np.median(c(alt, .47, .53)) > .85 and max(c(alt, .0, .12).max(), c(alt, .88, 1).max()) < .75 and ic > .25)


def ay_gunleri(ay):
    """{gun: (satir, sutun)}: 2027, hafta Pazar baslar"""
    bas = (calendar.weekday(2027, ay, 1) + 1) % 7
    n = calendar.monthrange(2027, ay)[1]
    return {g: divmod(bas + g - 1, 7) for g in range(1, n + 1)}, -(-(bas + n) // 7)


def izgara(a, ay, bolge):
    """ay sayfasindaki 7 sutunluk izgara -> (kutu(gun) -> dilim, satir sayisi dogru mu). bolge: (y0, y1, x0, x1) icinde aranir"""
    y0, y1, x0, x1 = bolge
    G, satir = ay_gunleri(ay)
    b = a[y0:y1, x0:x1]
    Y = cizgiler(b[:, round((x1 - x0) * .1):round((x1 - x0) * .9)], 0)
    e = [(u, v) for k, u in enumerate(Y) for v in Y[k + satir:k + satir + 1] if max(np.abs(np.diff(Y[k:k + satir + 1]) - (v - u) / satir)) <= 8]      # esit aralikli satir + 1 cizgi
    if len(e) != 1:
        return None, (len(Y), satir)
    u, v = e[0]
    X = cizgiler(b[round(u) + 8:round(v) - 8], 1)
    if len(X) != 6 or max(np.abs(np.diff(X) - (X[-1] - X[0]) / 5)) > 4:
        return None, (len(X), "sutun")
    s, h = (X[-1] - X[0]) / 5, (v - u) / satir
    def kutu(g):
        r, c = G[g]
        return slice(round(y0 + u + r * h + 5), round(y0 + u + (r + 1) * h - 5)), slice(max(0, round(x0 + X[0] + (c - 1) * s + 5)), round(x0 + X[0] + c * s - 5))
    return kutu, (satir, round(h), round(s))


def kalpli_gunler(J, kutu, ay):
    """izgarada kalp isareti olan gunler. J: yazi / cizim maskesi"""
    o = set()
    for g in ay_gunleri(ay)[0]:
        m = J[kutu(g)]
        n, e, st, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8), connectivity=8)
        for k in range(1, n):
            x, y, w, h, _ = st[k]
            if min(w, h) >= m.shape[1] * .1 and y > m.shape[0] * .25 and kalp_mi(e[y:y + h, x:x + w] == k):
                o.add(g)
    return o


MM = 300 / 25.4
# kapak olculeri (mm): halka yaricapi ve merkezi, sembol, burc satiri (orta y, iki yana uzaklik, yari kutu), isim tabani, kapak satiri tabani, buyuk harf boylari
KAPAK = {"dijital": dict(R=53.75, cy=112.65, by=186.6, dx=32.7, bk=10.5, isim=213.4, ih=4.55, alt=236.0, ah=4.7, ist=(670, .114)),
         "basili": dict(R=80.0, cy=125.5, by=217.5, dx=62.0, bk=17.0, isim=250.8, ih=7.8, alt=272.3, ah=7.8, ist=(670, .12))}


def kes(J, x0, y0, x1, y1):
    """mm kutusu -> maske"""
    return J[max(0, round(y0 * MM)):round(y1 * MM), max(0, round(x0 * MM)):round(x1 * MM)]


def soz_var(m, soz, font, agirlik, boylar):
    """maskede bu soz (tek kelime) bu yazi tipiyle yazili mi: en iyi ortusme, 0-1. Kelimenin orada oldugunu olcer; tek harf farkini ayirmaz (onu siparisin yeniden okunmasi yakalar)"""
    from PIL import Image, ImageDraw, ImageFont
    m = cv2.GaussianBlur(np.pad(m.astype(np.float32), 4) * 255, (0, 0), .8)
    en = 0.
    for px in boylar:
        f = ImageFont.truetype(str(font), 4 * px)
        f.set_variation_by_axes([agirlik])
        im = Image.new("L", (round(f.getlength(soz, features=["lnum"]) * 1.1) + 40, 8 * px))
        ImageDraw.Draw(im).text((20, 5 * px), soz, font=f, fill=255, anchor="ls", features=["lnum"])      # takvimin rakamlari es boylu
        e = kirp(np.asarray(im) > 128)
        e = np.pad(cv2.resize(e.astype(np.float32) * 255, (round(e.shape[1] / 4), round(e.shape[0] / 4)), interpolation=cv2.INTER_AREA), 2)
        e = cv2.GaussianBlur(e, (0, 0), .8)
        if e.shape[0] > m.shape[0] or e.shape[1] > m.shape[1]:
            continue
        r = cv2.matchTemplate(m, e, cv2.TM_CCOEFF_NORMED)
        k = lambda x: cv2.boxFilter(x, -1, e.shape[::-1], anchor=(0, 0), borderType=cv2.BORDER_ISOLATED)[:r.shape[0], :r.shape[1]]
        en = max(en, float(np.where(np.sqrt(np.maximum(0, k(m * m) - k(m) ** 2)) > .3 * e.std(), r, 0).max()))       # bos yerde oran anlamsiz
    return en


def kirp(m):
    v, u = np.flatnonzero(m.any(1)), np.flatnonzero(m.any(0))
    return m[v[0]:v[-1] + 1, u[0]:u[-1] + 1]


def kelimeler(t, en=4):
    """olculebilecek uzunlukta sozler (noktalama bitisik kalir); hepsi kisaysa satirin tamami tek parca olculur"""
    t = t.replace("'", "\u2019")
    return [x for x in t.split() if len(x) >= en] or [" ".join(t.split())]


def isim_leke(m, r, kapi):
    """kapi.leke; harfin 1 piksellik ince cizgisi maskede kaybolunca butun isim kayiyordu ("LIAM"): kutunun her kenari -1 / 0 / +1 piksel denenir, en iyi oturan sayilir"""
    if not m.any():
        return 9.0, 9.0
    m = kirp(m)
    en = kapi.leke(m, r, 120, 3)
    for sol, sag, ust, alt in itertools.product((-1, 0, 1), repeat=4):
        if en[0] < .0005:
            break
        z = np.pad(m, ((max(ust, 0), max(alt, 0)), (max(sol, 0), max(sag, 0)))).astype(np.uint8)
        z = z[max(-ust, 0):z.shape[0] - max(-alt, 0), max(-sol, 0):z.shape[1] - max(-sag, 0)].copy()
        z[0, 0] = z[-1, -1] = 1                            # leke kutuyu yeniden kirpmasin
        en = min(en, kapi.leke(z, r, 120, 3))
    return en


def kapak(ad, im, i, T, tur, kapi):
    """on kapak: halka, cift sembolu, iki burc, iki isim, kapak satiri, zemin; bunlardan ve "2027" ile sonsuz isaretinden baska buyuk iz yok"""
    o, renk, a = {}, i["renk"], np.asarray(im)
    acik, q, F = renk in ("LC", "PW"), KAPAK[tur], T / "standart/SON/kod/run"
    J = a.min(2) < 140 if acik else a.max(2) > 90
    H, W = (v / MM for v in J.shape)
    cx, dy = W / 2, (H - 279.4) / 2 if tur == "dijital" else 0
    if tur == "dijital":                                   # film taneli zemin yalniz ekran dosyasinda; baski dosyasi, posterlerdeki gibi duz gecisli
        z = kapi.zemin_kontrol(im, isaret=False)
        o[f"{ad}: zemin halkasiz"] = (z["gecti"] or (acik and z["neden"].startswith("olculemedi")), {k: z[k] for k in ("halka", "leke", "kum")})
    h, w = J.shape[0] // 8, J.shape[1] // 8
    k = cv2.resize(a, (w, h), interpolation=cv2.INTER_AREA).astype(np.float32)
    bos = cv2.erode((cv2.dilate(J.astype(np.uint8), np.ones((33, 33), np.uint8))[4::8, 4::8][:h, :w] == 0).astype(np.uint8), np.ones((9, 9), np.uint8)) > 0
    f = np.abs(cv2.blur(k, (9, 9)) - cv2.blur(kapi.beklenen_zemin(renk, w, h, T), (9, 9))).max(2)[bos]
    o[f"{ad}: zemin secilen renk"] = (f.size > 30_000 and float(np.percentile(f, 99.5)) <= 3, (f.size, round(float(np.percentile(f, 99.5)), 2) if f.size else None))
    y, x = np.ogrid[:J.shape[0], :J.shape[1]]
    d = np.hypot(x - cx * MM, y - (q["cy"] + dy) * MM)
    o[f"{ad}: halka"] = kapi.yay(J, cx * MM, (q["cy"] + dy) * MM, q["R"] * MM, 1.2 * MM, 131.5)[:2]
    p, oran = kapi.leke(J & (d < q["R"] * .86 * MM), kapi.alfa_maske(str(T / f"semboller78/{i['cift']}_ana.png")), 200, 3)
    o[f"{ad}: cift sembolu"] = (p <= .003 and oran <= 1.6, (round(p, 5), round(oran, 2)))      # olculen: dogru sembol 0 / en cok 1.21; baska cift en az .033 / 5
    o[f"{ad}: sembol rengi"] = kapi.renk_ayni(a, J & (d < q["R"] * .86 * MM), kapi.ALTIN_RENK[acik], 60)
    for n, s in ((1, -1), (2, 1)):
        m = kes(J, cx + s * q["dx"] - q["bk"] * 1.2, q["by"] + dy - q["bk"], cx + s * q["dx"] + q["bk"] * 1.2, q["by"] + dy + q["bk"])
        o[f"{ad}: burc{n}"] = kapi.ayni(m, kapi.alfa_maske(str(T / f"semboller12/{i[f'burc{n}'].upper()}.png")), 120, 3)
        m = kes(J, cx + min(0, s) * 2 * q["dx"], q["isim"] + dy - q["ih"] * 1.45 - 1, cx + max(0, s) * 2 * q["dx"], q["isim"] + dy + q["ih"] * .4)
        p, oran = isim_leke(m, kapi.yazi_maske(i[f"isim{n}"].upper().replace("'", "\u2019"), F / "Cinzel-VF.ttf", *q["ist"]), kapi)
        o[f"{ad}: isim{n}"] = (p <= (.005 if acik else .003) and oran <= 1, (round(p, 5), round(oran, 2)))      # ±1 piksel pay: Serdar 24 Ara 16:41 "Evet", Soru 221. Olculen (gercek kapaklar): dogru isim en cok .0004 koyu / .0024 acik; 1.416 benzer yanlis isimden yalniz I yerine 1 gecer (bu yazi tipinde ayni gorunur, siparis okuma rakamli ismi zaten durdurur)
    satir = (i["takvim"].get("kapak") or "Our Year").replace("'", "\u2019")
    m = kes(J, cx - 90, q["alt"] + dy - q["ah"] - 3, cx + 90, q["alt"] + dy + 3.5)
    p, oran = kapi.leke(m, kapi.yazi_maske(satir, *((kapi.EBG, 400, .03) if tur == "dijital" else (F / "Corm-Italic-VF.ttf", 600, .02))), 120, 3)
    o[f"{ad}: kapak satiri"] = (p <= .006 and oran <= 1.5, (round(p, 5), round(oran, 2)))
    return o


SAYI = "One Two Three Four Five Six Seven Eight Nine Ten Eleven Twelve".split()
IKINCI = ("Valentine\u2019s", "Moon", "Venus", "Our", "Day")                # takvimin ayni kutuya yazabilecegi kendi sozleri


def tarihler(i):
    """{ay: {gun: [aranan]}}: siparisteki kisisel tarihler. aranan: (sozler, kisa): sozlerin hepsi hucrede olmali; kisa varsa, kutuda ikinci yazi da varken o kisa ad yeter ("Olivia's birthday" -> "Birthday")"""
    o, s = {}, i["takvim"]
    def ekle(t, *a):
        o.setdefault(int(t[-5:-3]), {}).setdefault(int(t[-2:]), []).append(a)
    d = [(i[f"dogum{n}"], i[f"isim{n}"]) for n in (1, 2) if i[f"dogum{n}"]]
    if len(d) == 2 and d[0][0] == d[1][0]:
        ekle(d[0][0], ["birthdays"], "Birthdays")
    else:
        for t, ad in d:
            ekle(t, [f"{ad}\u2019s", "birthday"], "Birthday")
    if s.get("tarih"):
        n = 2027 - int(s["tarih"][:4])
        ekle(s["tarih"], ["begin"] if n == 0 else ["One year"] if n == 1 else [f"{SAYI[n - 1]} years"] if n <= 12 else [f"{n} years", str(n)], None)
    elif s.get("yildonumu"):
        ekle(s["yildonumu"], ["anniversary"], "Anniversary")
    for x in s.get("ozel", []):
        ekle(x["gun"], kelimeler(x["ad"], 3), None)
    return o


CEMBER = [(m, g) for m, n in enumerate((31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31), 1) for g in range(1, n + 1)]


def orta_gunler(*dogum):
    """iki dogum gununun ("[YYYY-]AA-GG") iki ortasi: once ilk gunden ikinciye, sonra yilin obur yani. 365 gunluk elle sayilan cember, tarih kitapligi yok. Donus: [(uzunluk, (ay, gun))]"""
    b = [(m, 28 if (m, g) == (2, 29) else g) for m, g in ([int(v) for v in t.split("-")[-2:]] for t in dogum)]
    x, y = sorted(CEMBER.index(v) for v in b)
    def orta(bas, n):                                      # iki uca uzakligi en esit gun; esitse ilki
        return n, CEMBER[(bas + min(range(n + 1), key=lambda k: (abs(2 * k - n), k))) % 365]
    return b, [orta(x, y - x), orta(y, 365 - y + x)]


def ortak_gun(i, T):
    """Our Day: uretenin hesabi (run18.our_days) burada ayri sayilanla ayni olmali (24 Ara 2026: eski hesap ciftlerin yaklasik % 22'sinde ikinci gunu bir gun erken veriyordu)"""
    if not (i["dogum1"] and i["dogum2"]):
        return True, None
    b, L = orta_gunler(i["dogum1"], i["dogum2"])
    bek = [] if L[0][0] in (0, 1, 364) else [g for _, g in L]
    f = next(n for n in ast.parse((T / "takvim/astro/run18.py").read_text(encoding="utf-8")).body if isinstance(n, ast.FunctionDef) and n.name == "our_days")
    D = {"date": datetime.date, "timedelta": datetime.timedelta}
    exec(compile(ast.Module([f], []), "run18", "exec"), D)      # yalniz bu islev: dosyanin kalani gokyuzu dosyasi ister
    v = [(d.month, d.day) for d in D["our_days"](*(datetime.date(2027, *t) for t in b))]
    return v == bek, (v, bek)


def rakam_yakin(S, v, olc):
    """hucrede "<N> years" bekleniyor (S = [yazi, N]): yakin bir sayi N kadar uyuyorsa True (yanlis sayi basilmis olabilir)"""
    if len(S) != 2 or not S[1].isdigit() or S[1][0] == "0":
        return False
    return v[1] <= max(olc(str(int(S[1]) + u)) for u in (-10, -5, -3, -2, -1, 1, 2, 3, 5, 10) if len(str(int(S[1]) + u)) == len(S[1]))


def ay_adi(J, no, bolge, T, kapi):
    """sayfanin buyuk basligi bu ayin adi mi. Olculen (24 Ara, 48 sayfa): dogru ay en cok .006, baska ay en az .087"""
    h, w = J.shape
    b = J[round(h * bolge[0]):round(h * bolge[1]), round(w * bolge[2]):round(w * bolge[3])]
    r = np.flatnonzero(b.sum(1) > 3)
    if not r.size:
        return False, None
    k = max(np.split(r, np.flatnonzero(np.diff(r) > 3) + 1), key=len)
    p = kapi.leke(b[k[0]:k[-1] + 1], kapi.yazi_maske(calendar.month_name[no].upper(), T / "standart/SON/kod/run/Cinzel-VF.ttf", 670, .06), 120, 3)[0]
    return p <= .03, round(p, 4)


def ay(ad, a, i, no, bolge, boylar, T, bek, baslik, kapi):
    """bir ay sayfasi: izgara 2027'nin o ayi, kalpler tam siparisteki gunlerde, hucrede o gunun sozu"""
    acik, (h, w) = i["renk"] in ("LC", "PW") if ad.count("Cream") == 0 else True, a.shape[:2]
    J = a.min(2) < 170 if acik else a.max(2) > 90
    adi = {f"{ad}: ayin adi": ay_adi(J, no, baslik, T, kapi)}
    z, olcu = izgara(a, no, tuple(round(v) for v in (h * bolge[0], h * bolge[1], w * bolge[2], w * bolge[3])))
    if z is None:
        return {**adi, f"{ad}: gun izgarasi": (False, olcu)}
    g = kalpli_gunler(J, z, no)
    o = {**adi, f"{ad}: ozel gunler": (g == set(bek), (sorted(g), sorted(bek)))}
    for k, n in enumerate(sorted(bek), 1):                 # adi ekrana yazilir: gun degil sira no
        olc = lambda x: round(soz_var(J[z(n)], x, T / "ilan-gorselleri/uretici/font/CormorantGaramond.ttf", 600, boylar), 2)
        p, tamam = [], True
        for S, kisa in bek[n]:
            v = [olc(x) for x in S]
            if rakam_yakin(S, v, olc):                     # "15 years": yakin sayilardan hangisi
                v[1] = 0
            if len(S) == 1 and S[0].endswith(" years") and S[0].split()[0] in SAYI and v[0] <= max(olc(S[0].replace(S[0].split()[0], w)) for w in SAYI[1:] if w != S[0].split()[0]):      # "Seven years" / "Eleven years"
                v[0] = 0
            if min(v) < .78 and kisa:                      # ikinci yazi: kutudaki oteki kisisel tarih ya da takvimin kendi sozu
                v = [olc(kisa), max(olc(x) for x in (*IKINCI, *(w for B in bek[n] if B[0] is not S for w in (*B[0], *([B[1]] if B[1] else [])))))]
            tamam &= min(v) >= .78
            p.append(v)
        o[f"{ad}: {k}. ozel gunun yazisi"] = (tamam, (n, p))
    return o


def dijital(i, T, K, kapi):
    import pdf_kapi
    from PIL import Image
    kod = {i["renk"]: i["renk_ad"], **({} if i["renk"] in ("LC", "PW") else {"LC": "Light_Cream"})}
    L = [p.name for p in K.iterdir()]
    o = {"dosyalar": (len(L) == 2 * len(kod) and all(sum(n.startswith("AstroLoveArt_Calendar_2027_") and n.endswith(f"_{r}_{b}.pdf") for n in L) == 1 for r in kod.values() for b in ("US_Letter", "A4")), sorted(L))}
    if not o["dosyalar"][0]:
        return o
    o["Our Day iki dogum gununun ortasi"] = ortak_gun(i, T)
    bek = tarihler(i)
    for k, r in kod.items():
        for b, boy in (("US_Letter", (612, 792)), ("A4", (595.2, 841.92))):
            ad, j = f"{r}_{b}", dict(i, renk=k)
            p = pdf_kapi.Pdf(next(K.glob(f"*_{r}_{b}.pdf")))
            o[f"{ad}: 20 sayfa, boyu"] = (len(p.boy) == 20 and all(max(abs(x - y) for x, y in zip(s, boy)) <= 1.5 for s in p.boy), (len(p.boy), sorted(set(p.boy))))
            if len(p.boy) != 20:
                continue
            en = round(boy[0] / 72 * 300)
            o.update(kapak(f"{ad} kapagi", Image.fromarray(p.resim(0, en)), j, T, "dijital", kapi))
            bas = None
            for n in range(1, 20):
                a = p.resim(n, en)
                if n != 18:                                # 19. sayfa her renkte krem kopyadir
                    s = a[round(100 / 3300 * a.shape[0]):round(.16 * a.shape[0]), round(.5 * en):round(.96 * en)].astype(int)      # sag ust: iki burc, sembol, iki isim
                    bas = s if bas is None else bas
                    if np.abs(s - bas).max(2).mean() > 3 or (np.abs(s - bas).max(2) > 60).mean() > .002:
                        o[f"{ad}: {n + 1}. sayfanin basligi"] = (False, None)
                if n == 1:
                    S = a[:, :, :].min(2) < 170 if k in ("LC", "PW") else a.max(2) > 90
                    m = kes(S, a.shape[1] / MM - 80, 8, a.shape[1] / MM - 5, 40)
                    o[f"{ad}: sayfa basligindaki sembol"] = baslik_sembol(m, i, T, kapi)
                    if i["mesaj"]:
                        v = [round(soz_var(S[:round(.15 * a.shape[0]), :round(.55 * en)], x, T / "standart/SON/kod/run/Corm-Italic-VF.ttf", 600, range(34, 66, 1)), 2) for x in kelimeler(i["mesaj"])]
                        o[f"{ad}: mesaj"] = (all(x >= .75 for x in v), v)
                if 4 <= n <= 15:
                    o.update(ay(f"{ad} {n - 3}. ay", a, j, n - 3, (.2, .78, .04, .96), range(40, 56), T, bek.get(n - 3, {}), (.155, .27, .03, .97), kapi))
    return o


def baslik_sembol(m, i, T, kapi):
    """sayfa basligi: buyuk parcalar arasinda ciftin sembolu olmali"""
    n, e, st, _ = cv2.connectedComponentsWithStats(cv2.dilate(m.astype(np.uint8), np.ones((3, 3), np.uint8)))
    bek = kapi.alfa_maske(str(T / f"semboller78/{i['cift']}_ana.png"))
    en = (9., 9.)
    for k in np.argsort(-st[1:, 2])[:12] + 1:              # genisten dara: halka, sembol, burclar
        x, y, w, h, _ = st[k]
        if h < 40:
            continue
        kutu = (slice(y, y + h), slice(x, x + w))
        ic = m[kutu] & (e[kutu] != k) if w > 250 else m[kutu]          # halkanin ici
        if ic.any():
            en = min(en, kapi.leke(ic, bek, 200, 5))
    return en[0] <= .012 and en[1] <= 1.6, tuple(round(v, 4) for v in en)


def basili(i, T, K, kapi):
    from PIL import Image
    L = sorted(p.name for p in K.iterdir())
    AY = calendar.month_name
    son = ["00_Front_Cover", *(f"{n:02d}_{AY[n]}_{x}" for n in range(1, 13) for x in ("Bottom", "Top")), "25_Back_Cover"]
    o = {"dosyalar": (len(L) == 26 and all(n.startswith("AstroLoveArt_Calendar_2027_") and n.endswith(f"_{i['renk_ad']}_Print_{s}.png") for n, s in zip(L, son)), L[:3])}
    if not o["dosyalar"][0]:
        return o
    o["Our Day iki dogum gununun ortasi"] = ortak_gun(i, T)
    bek, bas = tarihler(i), None
    for n, s in zip(L, son):
        im = Image.open(K / n)
        o[f"{s}: 4275 x 3525, 300 dpi"] = (im.size == (4275, 3525) and im.mode == "RGB" and all(abs(v - 300) < .1 for v in im.info.get("dpi", (0, 0))), (im.size, im.mode))
        if im.size != (4275, 3525):
            continue
        im = im.convert("RGB")
        a = np.asarray(im)
        S = a.min(2) < 170 if i["renk"] in ("LC", "PW") else a.max(2) > 90
        if s == "00_Front_Cover":
            o.update(kapak(s, im, i, T, "basili", kapi))
        elif s == "25_Back_Cover":
            if i["mesaj"]:
                v = [round(soz_var(S[round(.4 * 3525):], x, T / "standart/SON/kod/run/Corm-Italic-VF.ttf", 600, range(118, 134, 2)), 2) for x in kelimeler(i["mesaj"])]
                o[f"{s}: mesaj"] = (all(x >= .75 for x in v), v)
        elif s.endswith("Bottom"):
            o.update(ay(s, a, i, int(s[:2]), (.12, .97, .02, .98), range(76, 104), T, bek.get(int(s[:2]), {}), (0, .15, .03, .6), kapi))
        else:                                              # ust sayfa: sol ustteki cift butun aylarda ayni
            b = a[round(.05 * 3525):round(.52 * 3525), round(.03 * 4275):round(.39 * 4275)].astype(int)
            if bas is None:
                bas = b
                o[f"{s}: ciftin sembolu"] = baslik_sembol(S[round(.05 * 3525):round(.36 * 3525), round(.05 * 4275):round(.38 * 4275)], i, T, kapi)
            o[f"{s}: cift ayni"] = ((np.abs(b - bas).max(2) > 60).mean() <= .002, None)
    return o
