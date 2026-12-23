#!/usr/bin/env python3
"""Yeni tasarim cikti kapisi (23 Ara 2026; ayri kopya). Uretim kodunun ara sonucuna BAKMAZ: siparisi KISISEL.json'dan yeniden okur, bitmis dosyayi olcer.

Dosya adi, tur, piksel (kesit_olcum.PX: bagimsiz tablo), 300 dpi, boyut siniri; zemin (tasarim olcusunden bagimsiz dusuk olcekli ayni zemin);
iki isim ve mesaj harf harf (duz yazi tipiyle yeniden cizilip karsilastirilir); cift sembolu ve iki burc simgesi ozgun cizimle; cember, sonsuzluk,
16 parilti; her ogenin yeri, buyuklugu ve altin rengi; aciklanamayan murekkep; kenar payi; onizleme. Biri bile tutmazsa FAIL ve dosya teslim edilmez.
Esikler 23 Ara olcumunden (test_kapi.py: bilinen dogru + bilinen yanlis ornekler). Ekrana isim / mesaj YAZILMAZ.
Kullanim: kapi.py KISISEL.json CIKTI_KLASORU TASARIM [RAPOR.json]"""
import functools
import json
import sys
from pathlib import Path

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
from girdi import KOK, Dur, dosya_adi, oku  # noqa: E402
import puruzsuz as DOKU  # noqa: E402
from zemin_kontrol import kontrol as zemin_kapisi  # noqa: E402

sys.path.insert(0, str(KOK / "scripts" / "siparis_onizle"))
from kesit_olcum import PX, onizleme_denetle  # noqa: E402

Image.MAX_IMAGE_PIXELS = None
SINIR = {"baski": 100_000_000, "dijital": 20_000_000}
DUZ = {"DB": (0, 0, 0), "LC": (251, 246, 234), "PW": (255, 255, 255)}
OW = 1600                                                  # olcum genisligi (5x7 dosyasi 1500: buyutulur)
E_YAZI, E_SEMBOL, E_SIMGE = 0.006, 0.0005, 0.004            # en buyuk uyusmayan leke / kutu yuksekligi^2
E_ONIZLEME_BLOK = 10.0                                    # onizlemede en farkli 20 px blok: dogru 40 onizlemede en cok 2.3; ters, ayna ya da silinmis isim en az 70 (23 Ara)
E_ZEMIN = {"baski": 1.0, "dijital": 1.0}                   # zemin 16 px blok ortalamasi farki (0-255); dijitalde onayli doku beklenene katilir (23 Ara: 1.6 idi; 123 dosyada olculen en cok .71)
E_ZEMIN_JPG_DUZ = 1.6                                      # dijital siyah, krem, beyaz: JPG kremi 1 basamak kaydirir (251 -> 250, her dosyada 1.0); 23 Ara oncesinin siniri aynen
E_YER, E_YER_YAZI = 3.0, 6.0                               # oge kutusunun kenari, 1600 birimlik ende; yazida ince tirnak uclari kucuk boyda silinir (olculen en cok 1.7 ve 4.3)
E_CEMBER = 12                                              # cemberde en buyuk eksik / fazla parca (piksel, 1600 ende)
E_ALTIN = 0.93
# oge ortalama altin rengi (R, G, B) ve R sacilimi: 23 Ara, 36 sahte siparis olcumu +- 6 basamak
ALTIN_ORT = ((194, 230), (138, 183), (40, 76))
ALTIN_SACILIM = 8                                          # olculen en az 12.8; tek duz renk 0
PARILTI_ALAN, PARILTI_ALTIN = (.35, 1.45), .5              # murekkep alani / R^2 (olculen .44-1.10), altin payi (olculen en az .65)
# yeni altin (altin2): her oge, ayni seklin bu ciftin tablosuyla boyanmis haliyle piksel piksel karsilastirilir (altin_boya)
# (ortanca dE, eski altinla boyanmis hale uzakliga orani, ortalama R G B farki, rengi E_BOYA_UZAK'tan uzak ic piksel payi)
E_BOYA, E_BOYA_UZAK = (1.5, .6, 4, .03), 15   # olculen en cok: ortanca .33, oran .2, fark .4, uzak pay 0
KENAR = 0.075                                              # yildiz disi murekkebin kenara en az uzakligi / en


def kutu(m):
    y, x = np.nonzero(m.any(1))[0], np.nonzero(m.any(0))[0]
    return (x[0], y[0], x[-1] + 1, y[-1] + 1) if len(y) else None


def kirp(m):
    k = kutu(m > .5)
    return m[k[1]:k[3], k[0]:k[2]] if k else None


def leke(m, r, yuk, tol):
    """m: olculen maske, r: beklenen maske; ikisi de kendi kutusuna kirpilir, ayni boya getirilir (yukseklik yuk). Donus: en buyuk uyusmayan parca / yuk^2, en-boy farki (izinli paya bolunmus; <= 1)."""
    m, r = kirp(m), kirp(r)
    if m is None or r is None:
        return 9.0, 9.0
    pay = .01 + 2.5 / min(m.shape)                             # kucuk boyda bir iki piksellik yuvarlama
    oran = abs((m.shape[1] / m.shape[0]) / (r.shape[1] / r.shape[0]) - 1) / pay
    en = max(8, round(yuk * r.shape[1] / r.shape[0]))
    a, b = (cv2.resize(x.astype(np.float32), (en, yuk), interpolation=cv2.INTER_AREA if x.shape[0] > yuk else cv2.INTER_CUBIC) > .5 for x in (m, r))
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * tol + 1, 2 * tol + 1))
    g = lambda x: cv2.dilate(np.pad(x, tol).astype(np.uint8), k)[tol:-tol, tol:-tol] > 0
    f = ((a & ~g(b)) | (b & ~g(a))).astype(np.uint8)
    n, _, st, _ = cv2.connectedComponentsWithStats(f, connectivity=8)
    return float(st[1:, 4].max() / yuk ** 2) if n > 1 else 0.0, float(oran)


def yazi_maske(t, font, agirlik, aralik, lnum=False, px=300, esik=128):
    f = ImageFont.truetype(str(font), px)
    f.set_variation_by_axes([agirlik])
    oz = ["lnum"] if lnum else None
    im = Image.new("L", (int(sum(f.getlength(c, features=oz) for c in t) + aralik * px * len(t)) + 2 * px, 3 * px))
    d, x = ImageDraw.Draw(im), px
    for c in t:
        d.text((x, 2 * px), c, font=f, fill=255, anchor="ls", features=oz)
        x += f.getlength(c, features=oz) + aralik * px
    return np.asarray(im) if esik is None else np.asarray(im) > esik


def _alfa20(yol):
    return alfa_maske(yol, 20)


@functools.lru_cache(None)
def alfa_maske(yol, esik=128):
    a = (np.asarray(Image.open(yol))[..., 3] > esik).astype(np.uint8)
    n, l, st, _ = cv2.connectedComponentsWithStats(a, connectivity=4)
    s = st[:, 4] >= 100
    s[0] = False
    return s[l]


@functools.lru_cache(None)
def beklenen_zemin(k, W, H, T):
    """dusuk olcekte zemin: duz renkler buradaki sabit; gecisliler standart formulun ayri (kucuk) hesabi"""
    if k in DUZ:
        return np.zeros((H, W, 3), np.float32) + np.array(DUZ[k], np.float32)
    kod = ("import sys,numpy as np;sys.path.insert(0,sys.argv[1]);import standart_son as S;"
           "np.save(sys.argv[5],S.zemin(sys.argv[2],int(sys.argv[3]),int(sys.argv[4])).astype(np.float32))")
    import subprocess
    import tempfile
    with tempfile.TemporaryDirectory() as g:
        subprocess.run(["bash", str(T / "standart/SON/kod/kur.sh"), g], check=True, stdout=subprocess.DEVNULL)
        subprocess.run([sys.executable, "-c", kod, f"{g}/w/p2", k, str(W), str(H), f"{g}/z.npy"], check=True, stdout=subprocess.DEVNULL)
        return np.load(f"{g}/z.npy")


def zemin_siniri(i):
    return E_ZEMIN_JPG_DUZ if i["teslim"] == "dijital" and i["renk"] in DUZ else E_ZEMIN[i["teslim"]]


def zemin_bloklari(a, i, T, H, b=16):
    """(dosya, beklenen) 16 px blok ortalamalari, 1600 birimlik ende. Dijital dosyada beklenen = standart zemin + onayli film dokusunun kendisi
    (puruzsuz.py; doku sabit tohumlu, dosyadan bagimsiz hesaplanir): blokta dokuyla aciklanamayan fark kalir, sinir ayni"""
    W0, H0 = a.shape[1], a.shape[0]
    h, w = H // b, OW // b
    blok = lambda x: x.astype(np.float32)[:h * b, :w * b].reshape(h, b, w, b, 3).mean((1, 3))
    z = beklenen_zemin(i["renk"], OW // 4, H // 4, T)
    if i["renk"] not in DUZ:
        z = cv2.GaussianBlur(z, (0, 0), 1.5)
    if i["renk"] in DUZ or i["teslim"] != "dijital":
        B = cv2.resize(z, (OW, H), interpolation=cv2.INTER_LINEAR)
    else:
        f, e = DOKU.olcek(W0), np.empty((H0, W0, 3), np.uint8)
        x = (np.arange(W0, dtype=np.float32) + .5) * z.shape[1] / W0 - .5
        for u in range(0, H0, 1000):                       # serit serit: 24x36'da bellek sismesin
            v = min(H0, u + 1000)
            y = (np.arange(u, v, dtype=np.float32) + .5) * z.shape[0] / H0 - .5
            m = cv2.remap(z, np.tile(x, (v - u, 1)), np.tile(y[:, None], (1, W0)), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
            e[u:v] = np.clip(np.round(np.maximum(DOKU.telafi(m, DOKU.GUC) + DOKU._dilim(H0, W0, f, 11, u, v), 0)), 0, 255)
        DOKU._SON.clear()
        B = cv2.resize(e, (OW, H), interpolation=cv2.INTER_AREA)
    return blok(cv2.resize(a, (OW, H), interpolation=cv2.INTER_AREA)), blok(B)


def olc(a, i, T):
    """a: bitmis dosya (HxWx3 uint8). Donus: {kapi: (gecti, olcum)}"""
    H0, W0 = a.shape[:2]
    H = round(H0 * OW / W0)
    dikey = 1 + .55 * (H / (1.25 * OW) - 1)
    Y = lambda y: H / 2 + (y - 1000) * dikey                    # standart yerlesim: dikey bosluk dagilimi
    o = {}
    kucuk = cv2.resize(a, (OW, H), interpolation=cv2.INTER_AREA if W0 > OW else cv2.INTER_LINEAR)
    acik = i["renk"] in ("LC", "PW")
    # ince cizgi kucultmede erimesin diye esik zemine yakin tutulur; zemin en cok 73, altin en az ~100
    M = (kucuk[..., 2].astype(int) < DUZ[i["renk"]][2] - 45) if acik else (kucuk[..., 1] > {"MB": 62, "BN": 45, "EN": 85, "DB": 45}[i["renk"]])
    kalan = M.copy()
    # 16 parilti: bilinen yerlerde murekkep var; sonra olcumden cikarilir
    yil = json.loads((T / "standart/SON/kod/p2/parilti8.json").read_text())
    n, par = 0, []
    for x, y, R in yil:
        X, Yy, r = x, y * H / 2000, max(3, round(R * 1.35))
        d = np.s_[max(0, round(Yy) - r):round(Yy) + r + 1, max(0, round(X) - r):round(X) + r + 1]
        n += bool(M[round(Yy) - 1:round(Yy) + 2, round(X) - 1:round(X) + 2].any())
        m = M[d]
        par.append((round(float(m.sum() / R ** 2), 2), altin_orani(kucuk[d][m].astype(np.float32))))
        kalan[d] = False
    o["parilti_bicim"] = (all(PARILTI_ALAN[0] <= p <= PARILTI_ALAN[1] and q >= PARILTI_ALTIN for p, q in par), (min(p for p, _ in par), max(p for p, _ in par), min(q for _, q in par)))
    o["parilti_16"] = (n == 16 and len(yil) == 16, n)
    M = kalan.copy()
    kb = kutu(M)
    o["kenar_payi"] = (kb is not None and min(kb[0], kb[1], OW - kb[2], H - kb[3]) >= KENAR * OW,
                       None if kb is None else round(min(kb[0], kb[1], OW - kb[2], H - kb[3]) / OW, 3))
    kucuk_alt = {}                                         # oge -> kucuk olcekte kutu (altin rengi olcumu)
    yer = {}                                               # oge -> beklenen kutudan en buyuk kenar farki (1600 birimde)
    beklenen = beklenen_yer(i, T, Y)

    def yerle(ad, k):
        yer[ad] = 999 if k is None else round(max(abs(float(p) - q) for p, q in zip(k, beklenen[ad])), 1)
        kucuk_alt[ad] = k

    # cember: resmi cizimin yerinde, ayni kalinlikta; alttaki aciklik cember sayilmaz (kisa isimde burc simgeleri oraya girer)
    yy, xx = np.mgrid[0:H, 0:OW]
    rr = np.hypot(xx - 800, yy - Y(813))
    C = cember_maske(T, H, Y(813))
    k3 = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
    genis = cv2.dilate((C > .05).astype(np.uint8), k3) > 0
    bant = (np.abs(rr - 526) < 60) & (yy < Y(813) + 526 * np.sin(np.radians(41)))
    eksik = ((C > .75) & ~(cv2.dilate(M.astype(np.uint8), k3) > 0)).astype(np.uint8)
    fazla = (bant & M & ~genis).astype(np.uint8)
    ince = cv2.erode((C > .5).astype(np.uint8), k3) > 0       # kalin yerlerde ic: tam dolu olmali
    e_, f_, b_ = _en_buyuk(eksik), _en_buyuk(fazla), _en_buyuk((ince & ~M).astype(np.uint8))
    o["cember"] = (max(e_, f_, b_) <= E_CEMBER, (e_, f_, b_))
    cember_M = M & genis
    kalan[genis] = False
    # cift sembolu
    ic = np.hypot(xx - 800, yy - (Y(813) - 40)) < 326 + 12      # standart: en uzak noktasi .62 x 526, merkezi 40 yukarida
    kalan[ic] = False
    ic &= M
    yerle("sembol", kutu(ic))
    ref = alfa_maske(T / f"semboller78/{i['cift']}_ana.png")
    l, orn = leke(ic, ref, 900, 5)
    o["cift_sembolu"] = (l <= E_SEMBOL and orn <= 1, (round(l, 5), round(orn, 4)))
    # isim satiri: taban cizgisi 1492; aksan / kuyruk payi
    yb = Y(1492)
    s0, s1 = round(yb - 74 * 1.02), round(yb + 74 * .36)
    sat = M[s0:s1] & ~genis[s0:s1]
    dz = np.nonzero(sat.any(0))[0]
    f = 74.0
    p = np.split(dz, np.nonzero(np.diff(dz) > 0.62 * f * _f_orani(i, T))[0] + 1) if len(dz) else []
    CIN, COI = T / "standart/SON/kod/run/Cinzel-VF.ttf", T / "standart/SON/kod/run/Corm-Italic-VF.ttf"
    o["isim_satiri_3_parca"] = (len(p) == 3, len(p))
    kalan[s0:s1] = False
    if len(p) == 3:
        tam = lambda x0, x1, y0, y1: _tam_boy(a, i, x0, x1, y0, y1, W0 / OW)
        for ad, q, t in (("isim1", p[0], i["isim1"]), ("isim2", p[2], i["isim2"])):
            l, orn = leke(tam(q[0] - 3, q[-1] + 4, s0, s1), yazi_maske(t, CIN, 700, .10), 200, 4)
            o[ad] = (l <= E_YAZI and orn <= 1, (round(l, 5), round(orn, 4)))
            k = kutu(sat[:, q[0]:q[-1] + 1])
            yerle(ad, (k[0] + q[0], k[1] + s0, k[2] + q[0], k[3] + s0))
        q = p[1]
        k = kutu(sat[:, q[0]:q[-1] + 1])
        yerle("sonsuzluk", (k[0] + q[0], k[1] + s0, k[2] + q[0], k[3] + s0))
        l, orn = leke(tam(q[0] - 3, q[-1] + 4, s0, s1), oge_alfa(T, "inf") > 128, 200, 5)
        o["sonsuzluk"] = (l <= E_SIMGE and orn <= 1.5, (round(l, 5), round(orn, 4)))
        for ad, q, b in (("simge1", p[0], i["cift"].split("_")[0]), ("simge2", p[2], i["cift"].split("_")[1])):
            e = beklenen[ad]
            d = (round(e[0] - 14), round(e[2] + 14), round(e[1] - 14), round(e[3] + 14))
            g = W0 / OW                                    # ince uclar kucultmede silinir: kutu tam cozunurlukten
            k = kutu(tam(*d) > .5)
            yerle(ad, None if k is None else (k[0] / g + d[0], k[1] / g + d[2], k[2] / g + d[0], k[3] / g + d[2]))
            l, orn = leke(tam(*d), alfa_maske(T / f"semboller12/{b}.png"), 300, 6)
            o[ad] = (l <= E_SIMGE and orn <= 1, (round(l, 5), round(orn, 4)))
            kalan[d[2]:d[3], d[0]:d[1]] = False
    # mesaj: taban cizgisi 1712
    m0, m1 = round(Y(1712) - 82), round(Y(1712) + 34)
    q = np.nonzero(M[m0:m1].any(0))[0]
    kalan[m0:m1] = False
    if len(q):
        l, orn = leke(_tam_boy(a, i, q[0] - 3, q[-1] + 4, m0, m1, W0 / OW), yazi_maske(i["mesaj"], COI, 700, 1.6 / 72, True), 260, 4)
        o["mesaj"] = (l <= E_YAZI and orn <= 1, (round(l, 5), round(orn, 4)))
        k = kutu(M[m0:m1])
        yerle("mesaj", (k[0], k[1] + m0, k[2], k[3] + m0))
    else:
        o["mesaj"] = (False, None)
    o["aciklanamayan_murekkep"] = (int(kalan.sum()) == 0, int(kalan.sum()))
    # yer ve buyukluk: her oge standart yerlesimin soyledigi kutuda mi
    o["yer_ve_buyukluk"] = (set(yer) == set(beklenen) and all(f <= (E_YER_YAZI if ad in ("isim1", "isim2", "mesaj") else E_YER) for ad, f in yer.items()), yer)
    # altin rengi: ogelerin ic pikselleri
    altin, ton = {}, {}
    for ad, k in [("cember", None), *kucuk_alt.items()]:
        if ad != "cember" and k is None:
            altin[ad] = 0
            continue
        d = np.s_[:, :] if ad == "cember" else np.s_[int(k[1]):int(k[3]) + 1, int(k[0]):int(k[2]) + 1]
        m = (cember_M if ad == "cember" else M)[d]
        r = kucuk[d][cv2.erode(m.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0].astype(np.float32)
        r = r if len(r) > 30 else kucuk[d][m].astype(np.float32)
        altin[ad] = altin_orani(r)
        ton[ad] = [round(float(v), 1) for v in (*r.mean(0), r[:, 0].std())] if len(r) else [0] * 4
    # cift sembolunun koyu golgeleri cizimden cizime degisir: olcu kendi ozgun cizimidir
    ozgun = np.asarray(Image.open(T / f"semboller78/{i['cift']}_ana.png"))
    altin["ozgun_sembol"] = altin_orani(ozgun[ozgun[..., 3] > 250][::7, :3].astype(np.float32))
    yeni = i["altin"] == 2                                  # yeni altinda ogelerin rengi altin_boya ile olculur; buradaki sabit araliklar eski altinin
    o["altin_rengi"] = ((yeni or all(v >= E_ALTIN for ad, v in altin.items() if "sembol" not in ad)) and abs(altin["sembol"] - altin["ozgun_sembol"]) <= .06, altin)
    r = ozgun[ozgun[..., 3] > 250][:, :3].astype(np.float32)
    ton["ozgun_sembol"] = [round(float(v), 1) for v in (*r.mean(0), r[:, 0].std())]
    sr = [a_ / b_ for a_, b_ in zip(ton["sembol"], ton["ozgun_sembol"])]
    o["altin_tonu"] = ((yeni or all(alt <= v <= ust for ad, t in ton.items() if "sembol" not in ad for v, (alt, ust) in zip(t, ALTIN_ORT)))
                       and all(t[3] >= ALTIN_SACILIM for ad, t in ton.items() if "sembol" not in ad)
                       and all(abs(v - 1) <= .05 for v in sr[:3]) and sr[3] >= .85, ton)
    if yeni:
        o["altin_boya"] = altin_boya(a, i, T, beklenen, Y, H)
    # zemin: murekkep cevresi disi, 16 px blok ortalamasi
    dis = cv2.dilate((M | _yildiz_maske(yil, H)).astype(np.uint8), np.ones((25, 25), np.uint8)) == 0
    h, w = H // 16, OW // 16
    dis = dis[:h * 16, :w * 16].reshape(h, 16, w, 16).all((1, 3))
    A, B = zemin_bloklari(a, i, T, H)
    fark = np.abs(A - B).max(2)[dis]
    o["zemin"] = (fark.size > .3 * h * w and float(fark.max()) <= zemin_siniri(i), (round(float(fark.max()), 2), round(fark.size / (h * w), 2)))
    return o


def yazi_sekli(T, t, font, aralik, lnum):
    f = ImageFont.truetype(str(T / "standart/SON/kod/run" / font), 480)
    f.set_variation_by_axes([700])
    oz = ["lnum"] if lnum else None
    en = [f.getlength(c, features=oz) for c in t]
    im = Image.new("L", (int(sum(en) + aralik * 480 * len(t) + 480 * 1.4), int(480 * 1.95)))
    d, x = ImageDraw.Draw(im), 480 * .6
    for c, e in zip(t, en):
        d.text((x, int(480 * 1.35)), c, font=f, fill=255, anchor="ls", features=oz)
        x += e + aralik * 480
    al = np.asarray(im)
    return al.astype(np.float32) / 255, 0, kutu(al > 5)


def simge_sekli(T, burc, boy=2000):
    """uretim cizimi `boy` piksele getirip boyar"""
    al = np.asarray(Image.open(T / f"semboller12/{burc}.png"))[..., 3].astype(np.float32) / 255
    q = boy / max(al.shape)
    al = cv2.resize(al, None, fx=q, fy=q, interpolation=cv2.INTER_AREA if q < 1 else cv2.INTER_CUBIC)
    if q > 1:
        al = (cv2.GaussianBlur(al, (0, 0), 1.3 * q) - .5) * 2.2 * q + .5
    al = (al.clip(0, 1) * 255 + .5).astype(np.uint8)
    k = kutu(al > 20)
    al = al[k[1]:k[3], k[0]:k[2]]
    return al.astype(np.float32) / 255, 8, (0, 0, al.shape[1], al.shape[0])


def cember_sekli(T):
    al = oge_alfa(T, "ecl").astype(np.float32) / 255
    return al, 0, (0, 0, al.shape[1], al.shape[0])


def altin_sekilleri(i, T):
    """oge -> (alfa 0-1, isik yumusatma, kirpma kutusu). Sekiller burada yeniden cizilir; tuval olcusu uretimdekiyle ayni tutulur ki altinin ince dokusu
    (tuval olcusune bagli sabit gurultu) da ayni olsun ve karsilastirma yalniz gercek farki olcsun."""
    b, o = i["cift"].split("_"), {}
    for ad, t, *font in (("isim1", i["isim1"], "Cinzel-VF.ttf", .10, False), ("isim2", i["isim2"], "Cinzel-VF.ttf", .10, False), ("mesaj", i["mesaj"], "Corm-Italic-VF.ttf", 1.6 / 72, True)):
        o[ad] = yazi_sekli(T, t, *font)
    al = oge_alfa(T, "inf")
    k = kutu(al > 20)
    al = al[k[1]:k[3], k[0]:k[2]]
    o["sonsuzluk"] = (al.astype(np.float32) / 255, 0, (0, 0, al.shape[1], al.shape[0]))
    o["simge1"], o["simge2"] = simge_sekli(T, b[0]), simge_sekli(T, b[1])
    o["cember"] = cember_sekli(T)
    return o


def altin_boya(a, i, T, beklenen, Y, H, S=None, cember=None):
    """S: olculecek sekiller (yoksa cift posterinin), cember: (yaricap, merkez y). yeni altin: her ogenin ic pikselleri, ayni seklin bu ciftin tablosuyla boyanmis halinde mi. Eski altin, baska ciftin tablosu, koyulasma, duz renk ogede yakalanir."""
    import subprocess
    import tempfile
    S, (cR, cy) = S or altin_sekilleri(i, T), cember or (526, Y(813))
    with tempfile.TemporaryDirectory() as g:
        np.savez(f"{g}/a.npz", **{ad: al for ad, (al, _, _) in S.items()}, **{ad + "_genis": v for ad, (_, v, _) in S.items()})
        subprocess.run([sys.executable, str(Path(__file__).with_name("altin_beklenen.py")), str(T), i["cift"], f"{g}/a.npz", f"{g}/b.npz"], check=True, stdout=subprocess.DEVNULL)
        B = dict(np.load(f"{g}/b.npz"))
    lab = lambda x: cv2.cvtColor(np.asarray(x, np.float32) / 255, cv2.COLOR_RGB2LAB)
    o, gecti = {}, True
    for ad, (al, _, kes) in S.items():
        kes = np.s_[kes[1]:kes[3], kes[0]:kes[2]]
        al, R = al[kes], {n: B[f"{ad}_{n}"][kes].astype(np.float32) for n in ("yeni", "eski")}
        r, s = a, a.shape[1] / OW                           # dosyanin kendi cozunurlugunde
        if ad == "cember":                                  # yer: cember_maske ile ayni hesap; yalniz ust yay
            q = cR / 2800
            n = np.nonzero(al[:, al.shape[1] // 2] > 20 / 255)[0]
            x0, y0 = 800 - al.shape[1] * q / 2, cy - ((n[0] + n[-1]) / 2 + 2800) * q
            x1, y1 = x0 + al.shape[1] * q, y0 + al.shape[0] * q
        else:
            x0, y0, x1, y1 = beklenen[ad]
            if "simge" in ad:                               # olcum kutusu cizimin dolu kismi; uretim soluk kenari da sayar
                q = min(150 / al.shape[1], 105 / al.shape[0]) / 2
                x0, y0, x1, y1 = (x0 + x1) / 2 - q * al.shape[1], (y0 + y1) / 2 - q * al.shape[0], (x0 + x1) / 2 + q * al.shape[1], (y0 + y1) / 2 + q * al.shape[0]
        en_iyi, k = {}, max(2, int(np.ceil(1.5 * s)))
        for en in {max(8, round((x1 - x0) * s) + d) for d in (-1, 0, 1)}:   # uretim eni kendi yuvarlar; buyukluk ve yer yer_ve_buyukluk ile olculur, burada en iyi oturan aranir
            boy = max(8, round(en * al.shape[0] / al.shape[1]))
            A = cv2.resize(al, (en, boy), interpolation=cv2.INTER_AREA)[..., None]
            P = {n: cv2.resize(R[n] * al[..., None], (en, boy), interpolation=cv2.INTER_AREA) / np.maximum(A, 1e-6) for n in R}
            m = A[..., 0] > .97
            if ad == "cember" and not cember:               # sette cemberin tamami olculur
                m[round((cy - 250 * cR / 526 - y0) * s):] = False
            ic = cv2.erode(m.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
            m = np.nonzero(ic if ic.sum() >= 150 else m)
            sec = np.arange(0, len(m[0]), max(1, len(m[0]) // 20000))   # buyuk boyda esit aralikli ornek yeter
            if len(sec) < 60:
                continue
            m = m[0][sec], m[1][sec]
            Lp = {n: lab(p[m][None])[0] for n, p in P.items()}
            for dy in range(-k, k + 1):
                for dx in range(-k, k + 1):
                    X, Z = round(x0 * s) + dx, round(y0 * s) + dy
                    if X < 0 or Z < 0 or Z + boy > r.shape[0] or X + en > r.shape[1]:
                        continue
                    g_ = r[m[0] + Z, m[1] + X].astype(np.float32)
                    L = lab(g_[None])[0]
                    for n in P:
                        f = np.linalg.norm(L - Lp[n], axis=1)
                        e = float(np.median(f))
                        if e < en_iyi.get(n, (99,))[0]:
                            en_iyi[n] = (e, float(np.abs(g_.mean(0) - P[n][m].mean(0)).max()), float((f > E_BOYA_UZAK).mean()), len(f))
        if "yeni" not in en_iyi or "eski" not in en_iyi:    # olculecek ic piksel yok
            o[ad], gecti = None, False
            continue
        (e, ton, pay, n), z = en_iyi["yeni"], en_iyi["eski"][0]
        o[ad] = (round(e, 2), round(z, 2), round(ton, 1), round(pay, 3), n)
        gecti = gecti and e <= E_BOYA[0] and e <= E_BOYA[1] * z and ton <= E_BOYA[2] and pay <= E_BOYA[3]
    return gecti, o


def _en_buyuk(m):
    n, _, st, _ = cv2.connectedComponentsWithStats(m, connectivity=8)
    return int(st[1:, 4].max()) if n > 1 else 0


def altin_orani(r):
    """piksellerin kacinin rengi altin: R > G > B, ton 25-52 derece, doygun"""
    if not len(r):
        return 0.0
    R, G, B = r.T
    ton = 60 * (G - B) / np.maximum(R - B, 1)
    return round(float(((R > G) & (G > B) & (ton > 25) & (ton < 52) & (R - B > 45)).mean()), 3)


@functools.lru_cache(None)
def oge_alfa(T, ad):
    import pickle
    return pickle.loads((T / "standart/kaynak2/ogeler.pkl").read_bytes())[ad][..., 3]


@functools.lru_cache(None)
def cember_maske(T, H, cy, R=526):
    e = oge_alfa(T, "ecl")
    q = R / 2800
    n = np.nonzero(e[:, e.shape[1] // 2] > 20)[0]
    d = cv2.resize(e.astype(np.float32) / 255, None, fx=q, fy=q, interpolation=cv2.INTER_AREA)
    y, x = round(cy - ((n[0] + n[-1]) / 2 + 2800) * q), round(800 - d.shape[1] / 2)
    m = np.zeros((H, OW), np.float32)
    m[y:y + d.shape[0], x:x + d.shape[1]] = d[:H - y]
    return m


def beklenen_yer(i, T, Y):
    """standart yerlesim (duzen.eski, sabit=False) kurallarindan ogelerin kutulari; uretim kodu CAGRILMAZ, sayilar burada yeniden yazilidir"""
    run = T / "standart/SON/kod/run"

    def yazi(t, font, aralik, lnum=False):                    # 1 birim yazi boyunda: en, taban ustu, taban alti
        im = yazi_maske(t, run / font, 700, aralik, lnum, 480, 5)
        k = kutu(im)
        return (k[2] - k[0]) / 480, (960 - k[1]) / 480, (k[3] - 960) / 480

    def orta(cx, cy, w, h):
        return cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2

    k = kutu(_alfa20(T / f"semboller78/{i['cift']}_ana.png"))
    ys, xs = np.nonzero(_alfa20(T / f"semboller78/{i['cift']}_ana.png")[k[1]:k[3], k[0]:k[2]])
    en, boy = k[2] - k[0], k[3] - k[1]
    q = 326.12 / np.hypot(xs - en / 2, ys - boy / 2).max()
    o = {"sembol": orta(800, Y(813) - 40, en * q, boy * q)}
    n1, n2 = yazi(i["isim1"], "Cinzel-VF.ttf", .10), yazi(i["isim2"], "Cinzel-VF.ttf", .10)
    en = lambda f: (n1[0] + n2[0] + 2.3) * f + 120
    f = min(74.0, 74 * 1300 / en(74))
    x, yb = 800 - en(f) / 2, Y(1492)
    x2 = x + (n1[0] + 2.3) * f + 120
    for ad, n, x_, b in (("1", n1, x, i["cift"].split("_")[0]), ("2", n2, x2, i["cift"].split("_")[1])):
        o["isim" + ad] = (x_, yb - n[1] * f, x_ + n[0] * f, yb + n[2] * f)
        k = kutu(alfa_maske(T / f"semboller12/{b}.png"))
        q = min(150 / (k[2] - k[0]), 105 / (k[3] - k[1]))
        o["simge" + ad] = orta(x_ + n[0] * f / 2, yb - 182, (k[2] - k[0]) * q, (k[3] - k[1]) * q)
    s = oge_alfa(T, "inf")
    k = kutu(s > 20)
    o["sonsuzluk"] = orta(x + (n1[0] + 1.15) * f + 60, yb - f * .35, 120, 120 * (k[3] - k[1]) / (k[2] - k[0]))
    m = yazi(i["mesaj"], "Corm-Italic-VF.ttf", 1.6 / 72, True)
    f = min(78.0, 1300 / m[0])
    o["mesaj"] = (800 - m[0] * f / 2, Y(1712) - m[1] * f, 800 + m[0] * f / 2, Y(1712) + m[2] * f)
    return o


def _yildiz_maske(yil, H):
    m = np.zeros((H, OW), bool)
    for x, y, R in yil:
        r = round(R * 1.5)
        m[max(0, round(y * H / 2000) - r):round(y * H / 2000) + r + 1, max(0, round(x) - r):round(x) + r + 1] = True
    return m


def _tam_boy(a, i, x0, x1, y0, y1, s):
    """olcum kutusunun tam cozunurluklu murekkep orani (0-1; .5 = esik). Ikili maske degil: kucuk boyda ince harf cizgileri buyutulurken kopmasin"""
    d = a[max(0, round(y0 * s)):round(y1 * s), max(0, round(x0 * s)):round(x1 * s)]
    if i["renk"] in ("LC", "PW"):
        return np.clip((DUZ[i["renk"]][2] - d[..., 2].astype(np.float32)) / 90, 0, 1)
    taban, esik = {"MB": (27, 62), "BN": (3, 48), "EN": (48, 80), "DB": (0, 45)}[i["renk"]]
    return np.clip((d[..., 1].astype(np.float32) - taban) / (2 * (esik - taban)), 0, 1)


def _f_orani(i, T):
    """uzun isim satiri 1300 birime sigdirilir: harf boyu orani (parca ayirma esigi icin)"""
    f = ImageFont.truetype(str(T / "standart/SON/kod/run/Cinzel-VF.ttf"), 100)
    f.set_variation_by_axes([700])
    g = sum(f.getlength(c) / 100 + .10 for n in (i["isim1"], i["isim2"]) for c in n) * 74 + 120 + 2.3 * 74
    return min(1.0, 1300 / g)


def blok_farki(a, b):
    """iki ayni boy resmin en farkli 20 px blogu: ortalama farkin gormedigi yer degismis, ters ya da silinmis oge burada cikar"""
    h, w = a.shape[0] // 20, a.shape[1] // 20
    blok = lambda x: x[:h * 20, :w * 20].reshape(h, 20, w, 20, 3).mean((1, 3))
    return round(float(np.abs(blok(a) - blok(b)).max()), 1)


def onizleme_blok(yol, mo):
    """tek poster onizlemesi teslim dosyasinin kucuk hali mi"""
    with Image.open(yol) as p, Image.open(mo) as m:
        return blok_farki(*(np.asarray(x.convert("RGB"), np.float32) for x in (p.convert("RGB").resize(m.size, Image.BILINEAR), m)))


def denetle(kisisel, klasor, T):
    i = oku(kisisel)
    if i.get("set"):
        import kapi_set
        return kapi_set.denetle(i, klasor, T)
    ad = dosya_adi(i)
    uz, tur = ("png", "PNG") if i["teslim"] == "baski" else ("jpg", "JPEG")
    beklenen = {f"{ad}.{uz}", f"{ad}_Preview.jpg"}
    o = {"dosya_adlari": ({p.name for p in klasor.iterdir()} == beklenen, None)}
    if not o["dosya_adlari"][0]:
        return o
    yol = klasor / f"{ad}.{uz}"
    im = Image.open(yol)
    dpi = im.info.get("dpi") or (0, 0)
    o.update(tur=(im.format == tur and im.mode == "RGB", im.format), piksel=(im.size == PX[i["olcu"]], im.size),
             dpi_300=(all(abs(d - 300) < .1 for d in dpi), None), boyut=(yol.stat().st_size < SINIR[i["teslim"]], round(yol.stat().st_size / 1e6, 1)),
             renk_profili=(bool(im.info.get("icc_profile")), None))
    if o["piksel"][0]:
        if i.get("hayvan"):
            import kapi_hayvan
            o.update(kapi_hayvan.olc(np.asarray(im), i, T))
        elif "_" in i["cift"]:
            o.update(olc(np.asarray(im), i, T))
        else:                                              # tek burc posteri
            import kapi_tek
            o.update(kapi_tek.olc_yeni(np.asarray(im), i, T))
        d = onizleme_denetle(yol, klasor / f"{ad}_Preview.jpg")
        f = onizleme_blok(yol, klasor / f"{ad}_Preview.jpg")
        o["onizleme"] = (d["musteri_PASS"] and f < E_ONIZLEME_BLOK, (d["musteri_icerik_fark"], f))
        # ekranda gorulen dosyada zemin halkasiz, lekesiz ve ortak aractan cikmis (Serdar 23 Ara); baski PNG'si bu kapiya girmez
        for ad2, y in (("halkasiz_onizleme", klasor / f"{ad}_Preview.jpg"), *((("halkasiz_dosya", yol),) if i["teslim"] == "dijital" else ())):
            with Image.open(y) as g:
                z = zemin_kapisi(g)
            o[ad2] = (z["gecti"], [z[x] for x in ("neden", "halka", "leke", "kum")])
    return o


def main(a):
    try:
        o = denetle(json.loads(Path(a[0]).read_text(encoding="utf-8")), Path(a[1]), Path(a[2]).resolve())
    except Dur as e:
        o = {"girdi": (False, str(e))}
    r = dict(PASS=all(v[0] for v in o.values()), kapilar={k: dict(gecti=bool(v[0]), olcum=v[1]) for k, v in o.items()})
    if len(a) > 3:
        Path(a[3]).write_text(json.dumps(r, indent=1, default=float), encoding="utf-8")
    print("KAPI", "PASS" if r["PASS"] else "FAIL", json.dumps({k: v[1] for k, v in o.items()}, default=float), "kalan:", [k for k, v in o.items() if not v[0]])
    return 0 if r["PASS"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
