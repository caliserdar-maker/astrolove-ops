#!/usr/bin/env python3
"""ECLIPS'LI YILDIZ HARITASI (Serdar 18 Ara 2026: "daire sekli yerine bizim yeni altin doku tasarimimiz eclips; 3 farkli kalinlik";
"tablodaki tum ogelerin renkleri ve dokulari ozgun sembolun rengi ve dokusu ile birebir ayni olmali").

poster.py'nin ONAYLI yerlesimi AYNEN (ayni olculer, ayni yazi tipleri, ayni zemin, ayni sembol); degisen yalniz:
  1) haritanin ince altin halkalari (ufuk cizgisi + dis kadranli halka) KALDIRILDI; yerine posterdeki ozgun ECLIPS (altta acik, uclara incelen yay):
     motor siparis-gpt 6da763a alfa_ogeler.npz 'cember' + cember.json (78 posterdeki halka; yeniden cizim / AI yok). Yayin IC kenari haritanin
     ufuk cemberine oturur (harita halkanin icini doldurur). Kalinlik: halka_kalinlastir (ay_takvim; Serdar 11 Kas "orantili kalinlastirma").
  2) her altin oge (eclips, isimler, tarih / saat, yer, koordinat, ayrac, takimyildiz cizgileri) ay takvimiyle AYNI altin yolundan gecer:
     Motor.oge_katman (ChatGPT altin paleti renk haritasi, ciftin poster ana alfasindan) -> renk_uyum (hedef: OZGUN SEMBOL katmaninin Lab ortancasi)
     -> boya (notr dis golge + ic golge). Sembolun kendisi degismez (referans). Yildiz / gezegen noktalari beyaz kalir.
Kullanim: eclips.py --isimler "Emma & Liam" --tarih 2024-02-14 --saat 21:00 --yer "New York, NY, USA" --cift PISCES_SCORPIO
          --motor MOTOR_GPT_DIR --carpanlar 0.6,1.0,2.0 --boy 16x20|kare --cikti OUT_{c}.jpg     (ortam: poster.py ile ayni)
Cikis: OUT.jpg + OUT.json (oge olcumu: sembole gore CIEDE2000, L* yayilimi). Ucretli arac / AI / ag YOK.
"""
import argparse
import hashlib
import json
import math
import os
import sys
import time
from pathlib import Path

import cv2
import numpy as np
from PIL import Image

KOK = Path(__file__).resolve().parent
sys.path.insert(0, str(KOK))
sys.path.insert(0, str(KOK.parent / "ay_takvim"))
import gokyuzu  # noqa: E402
import poster as PS  # noqa: E402
import yer  # noqa: E402
import yildiz_girdi  # noqa: E402
import ay_takvim_ornek as AT  # noqa: E402

Image.MAX_IMAGE_PIXELS = None
_CIZGI_BELLEK = {}
CIZGI_ALFA = 0.55                     # poster.py takimyildiz cizgisi opakligi (aynen)
ECLIPS_KAL_ORAN = None                # cember.json kalinlik / (2 R): calisma aninda motordan okunur


# ---------------------------------------------------------------- harita katmanlari (poster.harita'nin halkasiz, cizgisiz kopyasi)
def _fig(D, dis_oran):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    S = int(round(D * dis_oran))
    fig = plt.figure(figsize=(S / PS.DPI, S / PS.DPI), dpi=PS.DPI)
    fig.patch.set_alpha(0)
    ax = fig.add_axes([0, 0, 1, 1])
    L = dis_oran
    ax.set_xlim(-L, L); ax.set_ylim(-L, L); ax.set_aspect("equal"); ax.axis("off")
    return plt, fig, ax


def _bitir(plt, fig):
    fig.canvas.draw()
    buf = np.asarray(fig.canvas.buffer_rgba()).copy()
    plt.close(fig)
    return buf


def harita_yildiz(gok, D, dis_oran=1.075):
    """yildiz + gezegen (poster.harita ile ayni cizim; halka ve takimyildiz cizgisi YOK)."""
    plt, fig, ax = _fig(D, dis_oran)
    R = D / 2.0
    pt = 72.0 / PS.DPI
    renk = lambda c, a=1.0: (c[0] / 255, c[1] / 255, c[2] / 255, a)  # noqa: E731
    y = gok["yildiz"]

    def yaricap(m):
        f = np.clip((6.0 - np.asarray(m)) / 7.5, 0, 1) ** 1.8
        return R * (0.0017 + 0.0095 * f)

    r = yaricap(y["mag"])
    alan = lambda rr: (2 * rr * pt) ** 2  # noqa: E731
    parlak = y["mag"] < 2.5
    if parlak.any():
        for k in range(8, 0, -1):
            ax.scatter(y["x"][parlak], y["y"][parlak], s=alan(r[parlak] * (1 + 0.32 * k)), c=[renk(PS.YILDIZ, 0.035)], linewidths=0, zorder=3)
    ax.scatter(y["x"], y["y"], s=alan(r), c=[renk(PS.YILDIZ)], linewidths=0, zorder=4)
    for g in gok["gezegen"]:
        rg = float(yaricap(min(g["mag"], 6.0)))
        for k in range(8, 0, -1):
            ax.scatter([g["x"]], [g["y"]], s=alan(rg * (1 + 0.32 * k)), c=[renk(PS.GEZEGEN, 0.035)], linewidths=0, zorder=3)
        ax.scatter([g["x"]], [g["y"]], s=alan(rg), c=[renk(PS.GEZEGEN)], linewidths=0, zorder=4)
    return Image.fromarray(_bitir(plt, fig), "RGBA")


def cizgi_kalinlik(D):
    return max(1.0, 0.0014 * D / 2.0)                                          # poster.harita cizgi kalinligi (px)


def harita_cizgi_alfa(gok, D, dis_oran=1.075, k=1, kutu=None):
    """takimyildiz cizgileri: poster.harita ile ayni geometri / kalinlik, TAM opak alfa (0-1), k kat cozunurlukte.
    kutu = (x0, y0, w, h) harita cercevesinde (1x px): yalniz o parca cizilir (k kat). Opaklik (0,55) bindirmede uygulanir."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.collections import LineCollection
    S = int(round(D * dis_oran))
    x0, y0, w, h = kutu if kutu else (0, 0, S, S)
    L = dis_oran
    fig = plt.figure(figsize=(w * k / PS.DPI, h * k / PS.DPI), dpi=PS.DPI)
    fig.patch.set_alpha(0)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(-L + 2 * L * x0 / S, -L + 2 * L * (x0 + w) / S)
    ax.set_ylim(L - 2 * L * (y0 + h) / S, L - 2 * L * y0 / S)
    ax.axis("off")
    pt = 72.0 / PS.DPI
    seg = [p for _, p in gok["cizgi"]]
    ax.add_collection(LineCollection(seg, colors=[(1, 1, 1, 1)], linewidths=cizgi_kalinlik(D) * k * pt, capstyle="round", joinstyle="round"))
    a = _bitir(plt, fig)[..., 3].astype(np.float32) / 255.0
    return a[:h * k, :w * k] if a.shape[0] >= h * k and a.shape[1] >= w * k else np.pad(a, ((0, h * k - a.shape[0]), (0, w * k - a.shape[1])))


def cizgi_altin(gok, D, dis_oran, mt, har, qa_goz, Lana, hedef=10.0, kenar_k=3840, pay=12):
    """Takimyildiz cizgilerini ayni altin yolundan gecir: cizgi k katta (cizgi kalinligi x k ~ hedef px) parcalar halinde golgelenir
    (Motor.oge_katman; parca kenarinda pay px ortusme, yalniz ic kisim alinir), sonra TUM katman tek renk_uyum ile sembol ortancasina.
    Doner (rgb 1x, A 1x tam opak, bilgi)."""
    S = int(round(D * dis_oran))
    k = max(1, int(round(hedef / cizgi_kalinlik(D))))
    A = harita_cizgi_alfa(gok, D, dis_oran, 1)
    rgb = np.zeros((S, S, 3), np.float32)
    t = max(64, kenar_k // k - 2 * pay)
    rng = np.random.default_rng(13)
    n, bos = 0, 0
    for y0 in range(0, S, t):
        for x0 in range(0, S, t):
            w, h = min(t, S - x0), min(t, S - y0)
            if A[y0:y0 + h, x0:x0 + w].max() < 0.02:
                continue
            bx, by = x0 - pay, y0 - pay
            a_k = harita_cizgi_alfa(gok, D, dis_oran, k, (bx, by, w + 2 * pay, h + 2 * pay))
            try:
                kat_g, _, _ = mt.oge_katman(a_k, k, rng, har, qa_goz, "yazi")
            except (IndexError, ValueError):                                  # cok az cizgi pikseli: goz dagilimi olculemez
                kat_g = None
                bos += 1
            if kat_g is not None:
                rgb[y0:y0 + h, x0:x0 + w] = kat_g[pay:pay + h, pay:pay + w]
            n += 1
    yok = (rgb.sum(2) == 0) & (A > 0.002)
    uy_rgb, uy = AT.renk_uyum(rgb, np.where(yok, 0, A), Lana)
    if yok.any():                                                             # olculemeyen parca: sembol ortanca rengi (sayisi bilgide)
        lr = cv2.cvtColor(Lana.reshape(1, 1, 3).astype(np.float32), cv2.COLOR_Lab2RGB).reshape(3) * 255
        uy_rgb[yok] = lr
    return uy_rgb, A, dict(k=k, parca=n, olculemeyen_parca=bos, olculemeyen_piksel=int(yok.sum()), uyum=uy, kalinlik_px=round(cizgi_kalinlik(D), 3))


# ---------------------------------------------------------------- eclips kaynagi
def eclips_kaynak(md, carpan):
    """-> (alfa uint8 poster pikselinde, px, py, C). Ozgun yay (carpan 1) ya da halka_kalinlastir ile orantili kalinlik."""
    C = json.loads((Path(md) / "cember.json").read_text())["cember"]
    z = np.load(Path(md) / "alfa_ogeler.npz")
    adlar = [str(a_) for a_ in z["_ad"]]
    i = adlar.index("cember")
    alfa = np.ascontiguousarray(z["cember"])
    px, py = float(z["_konum"][i][0]), float(z["_konum"][i][1])
    P = 16                                                                    # incelmede negatif pay tuvali kesmesin
    alfa = np.pad(alfa, P)
    px, py = px - P, py - P
    if carpan != 1.0:
        alfa, px, py = AT.halka_kalinlastir(alfa, px, py, C, carpan)
    return alfa, px, py, C


def eclips_oge(md, carpan, cx, cy, R_ufuk):
    """Eclips ogesi (altin_ogeler 'kaynak' bicimi). Yayin IC kenari (merkez cizgisi - kalinlik/2) ufuk cemberine (R_ufuk) oturur.
    k = ceil(1 / olcek): golgeleme posterdeki kalinliga yakin olcekte (en az poster olcegi), sonra 1/k INTER_AREA."""
    alfa, px, py, C = eclips_kaynak(md, carpan)
    kal = C["kalinlik"] * carpan                                              # poster px
    s = R_ufuk / (C["R"] - kal / 2.0)                                         # poster px -> tuval px
    k = max(1, int(math.ceil(1.0 / s - 1e-9)))
    h, w = alfa.shape
    x0 = int(math.floor(cx + (px - C["cx"]) * s)) - 2
    y0 = int(math.floor(cy + (py - C["cy"]) * s)) - 2
    x1 = int(math.ceil(cx + (px + w - C["cx"]) * s)) + 2
    y1 = int(math.ceil(cy + (py + h - C["cy"]) * s)) + 2
    w1, h1 = x1 - x0, y1 - y0
    sk = s * k
    tx = ((px - C["cx"]) * s + cx - x0) * k + 0.5 * sk - 0.5                  # kaynak piksel merkezi -> k olcekli tuval piksel merkezi
    ty = ((py - C["cy"]) * s + cy - y0) * k + 0.5 * sk - 0.5
    M = np.float32([[sk, 0, tx], [0, sk, ty]])
    interp = cv2.INTER_LINEAR if sk >= 1.0 else cv2.INTER_AREA
    a_k = cv2.warpAffine(alfa.astype(np.float32) / 255.0, M, (w1 * k, h1 * k), flags=interp, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    a_k = np.clip(a_k, 0, 1)
    A = cv2.resize(a_k, (w1, h1), interpolation=cv2.INTER_AREA)
    bilgi = dict(carpan=carpan, olcek=round(s, 6), k=k, kalinlik_px=round(kal * s, 2), kalinlik_cap_orani=round(kal / (2 * C["R"]), 6),
                 ic_yaricap_px=round(R_ufuk, 2), merkez_yaricap_px=round(C["R"] * s, 2), dis_yaricap_px=round((C["R"] + kal / 2) * s, 2))
    return dict(ad="eclips", motor_ad="cember", kaynak=np.clip(np.round(a_k * 255), 0, 255).astype(np.uint8), k=k, A=A, x=x0, y=y0), bilgi


# ---------------------------------------------------------------- yazi ogeleri (poster.yazi_bas ile ayni metin / font / iz; k kat cizim)
def yazi_oge(ad, metin, font_ad, px, iz, k, cx, ust, agirlik=None):
    f = PS.font(font_ad, px * k, agirlik)
    m, _ = PS.yazi_maske(metin, f, iz * k)
    bb = m.getbbox()
    m = np.asarray(m.crop(bb), np.float32) / 255.0
    h, w = m.shape
    H1, W1 = int(math.ceil(h / k)) + 2, int(math.ceil(w / k)) + 2             # 1 px pay
    a_k = np.zeros((H1 * k, W1 * k), np.float32)
    oy, ox = (H1 * k - h) // 2, (W1 * k - w) // 2
    a_k[oy:oy + h, ox:ox + w] = m
    A = cv2.resize(a_k, (W1, H1), interpolation=cv2.INTER_AREA)
    x = int(round(cx - W1 / 2.0))
    y = int(round(ust - oy / k))                                              # gorunen ust kenar poster.py ile ayni satirda
    return dict(ad=ad, motor_ad="yazi", kaynak=np.clip(np.round(a_k * 255), 0, 255).astype(np.uint8), k=k, A=A, x=x, y=y)


def buyuk_harf(f):
    bb = f.getbbox("H")
    return float(bb[3] - bb[1])


def k_sec(kalin_px, hedef=19.0):
    """cizgi / harf govdesi k katta posterdeki eclips kalinligina (~19 px) yaklassin (ornament: buyuk harf x k ~ 298 px ile ayni fikir)."""
    return max(1, int(round(hedef / max(kalin_px, 1e-3))))


# ---------------------------------------------------------------- olcum
def lab(rgb):
    return AT.labf(np.asarray(rgb, np.float32).reshape(-1, 3))


def oge_olc(img, A, x, y, esik=0.9):
    a = np.asarray(img)[y:y + A.shape[0], x:x + A.shape[1]].astype(np.float32)
    m = A >= esik
    if m.sum() < 30:
        return None
    L = lab(a[m])
    hsv = cv2.cvtColor(a[m].reshape(-1, 1, 3).astype(np.uint8), cv2.COLOR_RGB2HSV).reshape(-1, 3).astype(np.float32)
    return dict(piksel=int(m.sum()), Lab_ortanca=[round(float(v), 2) for v in np.median(L, 0)],
                L_p10_p90=[round(float(np.percentile(L[:, 0], 10)), 2), round(float(np.percentile(L[:, 0], 90)), 2)],
                L_std=round(float(L[:, 0].std()), 2),
                hsv_ortanca=[round(float(np.median(hsv[:, 0])) * 2, 1), round(float(np.median(hsv[:, 1])) / 2.55, 1), round(float(np.median(hsv[:, 2])) / 2.55, 1)])


# ---------------------------------------------------------------- uretim
def uret(isimler, tarih, saat, yer_metni, cift, lat, lon, tz, W, H, md, carpan, u_oran=0.75, yer_ulke=None, mag_sinir=6.0, gezegen=True):
    t0 = time.time()
    saat_hesap = saat or "21:00"
    utc = yer.utc_saat(tarih, saat_hesap, tz)
    gok = gokyuzu.gokyuzu(utc, lat, lon, mag_sinir=mag_sinir, gezegen=gezegen)
    u = min(W, u_oran * H)
    cx = W / 2
    # ---- poster.uret ile AYNI yerlesim hesabi ('alt')
    p_isim, p_tarih, p_yer, p_koor = 0.062 * u, 0.040 * u, 0.025 * u, 0.0185 * u
    f_isim = PS.font("Cinzel.ttf", p_isim)
    f_tarih = PS.font("EBGaramond-Italic.ttf", p_tarih)
    f_yer = PS.font("Cinzel.ttf", p_yer)
    f_koor = PS.font("Montserrat[wght].ttf", p_koor, agirlik=400)
    t_isim = yildiz_girdi.buyuk_isimler(isimler)
    t_tarih = PS.tarih_metni(tarih, saat)
    t_yer = yildiz_girdi.buyuk_yer(yer_metni, yer_ulke)
    t_koor = yer.koordinat_metni(lat, lon)
    iz_isim, iz_yer, iz_koor = 0.06 * p_isim, 0.20 * p_yer, 0.22 * p_koor
    h_isim, _ = PS.yazi_yukseklik(t_isim, f_isim, iz_isim)
    h_tarih, _ = PS.yazi_yukseklik(t_tarih, f_tarih)
    h_yer, _ = PS.yazi_yukseklik(t_yer, f_yer, iz_yer)
    h_koor, _ = PS.yazi_yukseklik(t_koor, f_koor, iz_koor)
    g_isim_tarih, g_tarih_cizgi, g_cizgi_yer, g_yer_koor = 0.040 * u, 0.045 * u, 0.045 * u, 0.026 * u
    blok_yazi = h_isim + g_isim_tarih + h_tarih + g_tarih_cizgi + g_cizgi_yer + h_yer + g_yer_koor + h_koor
    dis_oran = 1.075
    D = 0.73 * u
    hs = 0.170 * u
    g1, g2 = 0.048 * u, 0.055 * u
    kenar_min = 0.070 * u
    toplam = lambda D: D * dis_oran + g1 + hs + g2 + blok_yazi  # noqa: E731
    while toplam(D) > H - 2 * kenar_min and D > 0.3 * u:
        D *= 0.98
    bos = H - toplam(D)
    ust = bos * 0.46
    S = D * dis_oran
    harita_cy = ust + S / 2
    R_ufuk = D / 2.0

    tuval = np.asarray(PS.zemin(W, H, harita_cy)).copy()
    # ---- sembol (degismez; referans renk)
    sem = PS.sembol(cift, hs)
    sx, sy = int(round(cx - sem.size[0] / 2)), int(round(ust + S + g1))
    s_np = np.asarray(sem).astype(np.float32)
    s_rgb, s_a = s_np[..., :3], s_np[..., 3] / 255.0
    Lana = np.median(lab(s_rgb[s_a >= 0.9]), 0)
    D_ana = AT.yari_kal(s_a)

    # ---- altin ogeler
    mt = AT.Motor(md)
    hr = mt.harita_kur(cift, os.environ.get("ECLIPS_ONBELLEK") or None)
    har, qa_goz = hr["har"], hr["qa_goz"]
    ogeler = []
    # takimyildiz cizgileri: harita katmaniyla ayni cerceve; ayni altin yolu, parcali k kat golgeleme (cizgi_altin)
    anahtar = (utc.isoformat(), round(lat, 6), round(lon, 6), round(D, 4), cift)
    if anahtar not in _CIZGI_BELLEK:                                          # cizgiler kalinliktan bagimsiz: ayni kosuda bir kez
        onb = os.environ.get("ECLIPS_ONBELLEK")
        dosya = None
        if onb:
            h_ = hashlib.sha256(json.dumps([list(anahtar), mt.sha, [round(float(v), 4) for v in Lana]]).encode()).hexdigest()[:20]
            dosya = Path(onb) / f"CIZGI_{h_}.npz"
        if dosya and dosya.is_file():
            z_ = np.load(dosya, allow_pickle=True)
            _CIZGI_BELLEK[anahtar] = (z_["rgb"], z_["A"], z_["bilgi"].item())
        else:
            _CIZGI_BELLEK[anahtar] = cizgi_altin(gok, D, dis_oran, mt, har, qa_goz, Lana)
            if dosya:
                dosya.parent.mkdir(parents=True, exist_ok=True)
                np.savez_compressed(dosya, rgb=_CIZGI_BELLEK[anahtar][0].astype(np.float32), A=_CIZGI_BELLEK[anahtar][1],
                                    bilgi=np.array(_CIZGI_BELLEK[anahtar][2], dtype=object))
    c_rgb, c_A, c_bilgi = _CIZGI_BELLEK[anahtar]
    S_ = c_A.shape[0]
    hx, hy = int(round(cx - S_ / 2)), int(round(harita_cy - S_ / 2))
    cizgi_b = [dict(ad="takimyildiz", x=hx, y=hy, rgb=c_rgb, m=c_A * CIZGI_ALFA, ic=None, carpan=1.0)]
    # eclips
    e_oge, e_bilgi = eclips_oge(md, carpan, cx, harita_cy, R_ufuk)
    ogeler.append(e_oge)
    # yazilar (ust kenarlar poster.py ile ayni zincir)
    y = ust + S + g1 + hs + g2
    kh = lambda f: AT.cizim_katsayisi(buyuk_harf(f))  # noqa: E731   ornament kurali: buyuk harf x k ~ 298 px
    o = yazi_oge("isimler", t_isim, "Cinzel.ttf", p_isim, iz_isim, kh(f_isim), cx, y); ogeler.append(o)
    y = y + h_isim + g_isim_tarih
    o = yazi_oge("tarih_saat", t_tarih, "EBGaramond-Italic.ttf", p_tarih, 0.0, kh(f_tarih), cx, y); ogeler.append(o)
    y = y + h_tarih + g_tarih_cizgi
    cz_w, cz_h = int(0.10 * u), max(2, int(0.0016 * u))
    k_cz = k_sec(cz_h)
    a_cz = np.zeros(((cz_h + 2) * k_cz, (cz_w + 2) * k_cz), np.float32)
    a_cz[k_cz:(cz_h + 1) * k_cz, k_cz:(cz_w + 1) * k_cz] = 1.0
    ogeler.append(dict(ad="ayrac", motor_ad="yazi", kaynak=(a_cz * 255).astype(np.uint8), k=k_cz,
                       A=cv2.resize(a_cz, (cz_w + 2, cz_h + 2), interpolation=cv2.INTER_AREA), x=int(cx - cz_w / 2) - 1, y=int(y) - 1))
    y = y + cz_h + g_cizgi_yer
    o = yazi_oge("yer", t_yer, "Cinzel.ttf", p_yer, iz_yer, kh(f_yer), cx, y); ogeler.append(o)
    y = y + h_yer + g_yer_koor
    o = yazi_oge("koordinat", t_koor, "Montserrat[wght].ttf", p_koor, iz_koor, kh(f_koor), cx, y, agirlik=400); ogeler.append(o)
    y_son = y + h_koor

    diger_b = AT.altin_ogeler(mt, ogeler, har, qa_goz, Lana, D_ana)
    tuval = AT.boya(tuval, cizgi_b)                                           # 1 cizgiler (yildizlarin altinda, poster.py zorder ile ayni)
    yl = harita_yildiz(gok, D, dis_oran)
    t_img = Image.fromarray(tuval)
    t_img.paste(yl, (hx, hy), yl)                                             # 2 yildiz / gezegen (beyaz)
    tuval = AT.boya(np.asarray(t_img).copy(), diger_b)                        # 3 eclips + yazilar
    t_img = Image.fromarray(tuval)
    t_img.paste(sem, (sx, sy), sem)                                           # 4 sembol (degismez)

    # ---- olcum: her oge (alfa >= 0,9 cekirdek) vs sembol cekirdegi
    ref = oge_olc(t_img, s_a, sx, sy)
    olcum = {"sembol": ref}
    for o in ogeler:
        m_ = oge_olc(t_img, o["A"], o["x"], o["y"]) if o["ad"] != "takimyildiz" else oge_olc(t_img, o["A"], o["x"], o["y"], esik=0.95)
        if m_:
            m_["dE00_sembol"] = round(AT.de00(ref["Lab_ortanca"], m_["Lab_ortanca"]), 3)
        olcum[o["ad"]] = m_
    cm = c_A >= 0.9                                                           # cizgi katmaninin KENDI rengi (bindirme oncesi; posterde %55 opak)
    if cm.sum() >= 30:
        Lc = lab(c_rgb[cm])
        olcum["takimyildiz_katman"] = dict(piksel=int(cm.sum()), Lab_ortanca=[round(float(v), 2) for v in np.median(Lc, 0)],
                                           L_std=round(float(Lc[:, 0].std()), 2),
                                           dE00_sembol=round(AT.de00(ref["Lab_ortanca"], np.median(Lc, 0)), 3), not_="bindirme oncesi katman; posterde %55 opak")
    bilgi = dict(cizgi=c_bilgi,isimler=isimler, tarih=tarih, saat=saat or "", yer=yer_metni, lat=lat, lon=lon, tz=tz, utc=utc.isoformat(), cift=cift,
                 boy_px=[W, H], harita_cap_px=round(D), eclips=e_bilgi, k={o["ad"]: o["k"] for o in ogeler},
                 uyum={o["ad"]: o.get("uyum") for o in ogeler}, Lana=[round(float(v), 2) for v in Lana], D_ana=round(D_ana, 3),
                 olcum=olcum, alt_bosluk_px=round(H - y_son), yildiz_sayisi=int(len(gok["yildiz"]["mag"])),
                 kutular={o["ad"]: [int(o["x"]), int(o["y"]), int(o["A"].shape[1]), int(o["A"].shape[0])] for o in ogeler} | {"sembol": [sx, sy, sem.size[0], sem.size[1]]},
                 motor_sha256=mt.sha, sure_sn=round(time.time() - t0, 1))
    return t_img, bilgi


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--isimler", required=True)
    ap.add_argument("--tarih", required=True)
    ap.add_argument("--saat", default="")
    ap.add_argument("--yer", required=True)
    ap.add_argument("--cift", required=True)
    ap.add_argument("--motor", required=True)
    ap.add_argument("--carpanlar", default="1.0", help="virgulle: 0.6,1.0,2.0 (ayni kosuda; cizgiler bir kez)")
    ap.add_argument("--lat", type=float)
    ap.add_argument("--lon", type=float)
    ap.add_argument("--tz")
    ap.add_argument("--boy", default="16x20", choices=list(PS.BOYLAR) + ["kare"])
    ap.add_argument("--kare-px", type=int, default=3000)
    ap.add_argument("--kare-u", type=float, default=0.80)
    ap.add_argument("--cikti", required=True, help="{c} yer tutucusu carpanla doldurulur")
    a = ap.parse_args()
    PS.surum_kontrol()
    sem_dir = os.environ.get("YILDIZ_SEMBOL") or None
    k = yildiz_girdi.kontrol(a.isimler, a.tarih, a.saat, a.yer, a.cift.replace("_", " "), sembol_dizini=sem_dir, saat_bicimi="24")
    if k["durum"] != yildiz_girdi.TAMAM:
        print(json.dumps(dict(durum=k["durum"], nedenler=k["nedenler"]), ensure_ascii=False)); print("FAIL")
        return 1
    g = k["alanlar"]
    if a.boy == "kare":
        W = H = a.kare_px
    else:
        w, h = PS.BOYLAR[a.boy]
        W, H = w * PS.DPI, h * PS.DPI
    lat, lon, tz = (a.lat, a.lon, a.tz) if (a.lat is not None and a.lon is not None and a.tz) else (g["lat"], g["lon"], g["tz"])
    rc = 0
    for c in [float(x) for x in a.carpanlar.split(",")]:
        img, bilgi = uret(g["isimler"], g["tarih"], g["saat"], g["yer"], a.cift, lat, lon, tz, W, H, a.motor, c,
                          u_oran=a.kare_u if a.boy == "kare" else 0.75, yer_ulke=g["ulke"])
        out = Path(a.cikti.replace("{c}", f"{c:.2f}"))
        out.parent.mkdir(parents=True, exist_ok=True)
        img.convert("RGB").save(out, format="JPEG", quality=95, subsampling=0, dpi=(PS.DPI, PS.DPI))
        bilgi["sha256"] = hashlib.sha256(out.read_bytes()).hexdigest()
        out.with_suffix(".json").write_text(json.dumps(bilgi, ensure_ascii=False, indent=1, default=float), encoding="utf-8")
        hatalar = [ad for ad, v in bilgi["olcum"].items() if v is None]
        print(json.dumps(dict(dosya=out.name, eclips=bilgi["eclips"], dE={k_: (v or {}).get("dE00_sembol") for k_, v in bilgi["olcum"].items()},
                              sure=bilgi["sure_sn"]), ensure_ascii=False), flush=True)
        print("PASS" if not hatalar else f"FAIL {hatalar}", flush=True)
        rc |= 1 if hatalar else 0
    return rc


if __name__ == "__main__":
    sys.exit(main())
