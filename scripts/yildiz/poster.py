#!/usr/bin/env python3
"""Yildiz haritali cift posteri (18 Ara 2026, U2 pilot; Serdar onayi "yildiz haritali cift posteri, ilk").

Bir tarih-saat-yerdeki gercek gokyuzu (zenit merkezli stereografik, ufuk cemberi) + ciftin OZGUN BIRLESIK SEMBOLU +
isimler, tarih, yer, koordinat. Magaza stili: Midnight Blue radyal zemin (78 poster MB edisyonundan olculdu:
merkez ~(0,12,47), kenar ~(2,3,15)) + altin. Yazi tipleri siparis motoruyla AYNI dosyalar: isim Cinzel.ttf
(sha256 f4d83d34...), tarih EBGaramond-Italic.ttf (bba2c449...); yer Cinzel, koordinat Montserrat (depo assets/fonts).
Ucretli arac / AI gorsel YOK. Etsy'ye / Printify'a yazma YOK. Ag cagrisi YOK (veri yerel).

Yerlesim:
  alt     : harita ustte, sembol haritanin altinda "imza", sonra yazilar (VARSAYILAN; rapor gerekcesi)
  merkez  : sembol haritanin ortasinda, arkasinda koyu hale; yazilar altta
Boy: YALNIZ Today's Graphics boylari (BOYLAR: 8x10, 11x14, 12x18, 16x20, 18x24, 20x30, 24x36; 12x16 TG'de yok, kaldirildi)
     + kare (kapak; --kare-px). 300 dpi, sRGB JPEG q95.
Ortam (sabit yerel yol yok): YILDIZ_SEMBOL (zorunlu: <CIFT>_ana.png klasoru, ornek Drive ASTROLOVE/ANA_SEMBOL78_KATMAN_20261008
     esitlemesi), YILDIZ_FONT (varsayilan depo assets/fonts), YILDIZ_VERI (varsayilan data/yildiz), YILDIZ_EFEMERIS (de421.bsp).
Surum kapisi: kurulu Pillow / numpy / matplotlib / skyfield / jplephem / fonttools scripts/yildiz/requirements.txt pinleriyle
     birebir ayni olmali (onayli pilot bu surumlerle uretildi; depo kok pillow==11.0.0 galeri/kart icindir, bu hat AYRI venv).
Tasarim birimi u = min(W, 0.75 H): 3:4 boylarda u = W; 4:5'te harita kuculur, yazilar ayni oranda kalir.

Kullanim:
  poster.py --isimler "Emma & Liam" --tarih 2024-02-14 [--saat 21:00] --yer "New York, NY, USA" --cift PISCES_SCORPIO
            [--lat 40.7128 --lon -74.0060 --tz America/New_York] [--boy 18x24] [--yerlesim alt] [--onizleme] --cikti OUT.jpg
Cikis: OUT.jpg + OUT.json (KONTROL: girdiler, UTC, koordinat, yildiz sayisi, sha256, glif kontrolu). Son satir PASS|FAIL.
"""
import argparse
import hashlib
import json
import os
import sys
import time
from datetime import datetime
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

KOK = Path(__file__).resolve().parent
sys.path.insert(0, str(KOK))
import gokyuzu  # noqa: E402
import yer  # noqa: E402
import yildiz_girdi  # noqa: E402

Image.MAX_IMAGE_PIXELS = None
FONT = Path(os.environ.get("YILDIZ_FONT") or (KOK.parents[1] / "assets" / "fonts"))
REPO = KOK.parents[1]
DPI = 300
BOYLAR = {"8x10": (8, 10), "11x14": (11, 14), "12x18": (12, 18), "16x20": (16, 20), "18x24": (18, 24),
          "20x30": (20, 30), "24x36": (24, 36)}          # yalniz Today's Graphics boylari (RAPOR_YILDIZ 7 / 10.5)
SURUM_PAKET = ("pillow", "numpy", "matplotlib", "skyfield", "jplephem", "fonttools")


class SurumHatasi(RuntimeError):
    pass


def pinler(yol=KOK / "requirements.txt"):
    out = {}
    for satir in Path(yol).read_text(encoding="utf-8").splitlines():
        satir = satir.split("#")[0].strip()
        if "==" in satir:
            a, v = satir.split("==", 1)
            out[a.strip().lower()] = v.strip()
    return out


def kurulu_surumler():
    from importlib.metadata import PackageNotFoundError, version
    out = {}
    for a in SURUM_PAKET:
        try:
            out[a] = version(a)
        except PackageNotFoundError:
            out[a] = None
    return out


def surum_kontrol(kurulu=None, pin=None):
    """kurulu surumler requirements.txt pinleriyle birebir ayni degilse SurumHatasi (uretim yok)."""
    kurulu = kurulu_surumler() if kurulu is None else kurulu
    pin = pinler() if pin is None else pin
    fark = [f"{a} {kurulu.get(a)} != {pin.get(a)}" for a in SURUM_PAKET if kurulu.get(a) != pin.get(a)]
    if fark:
        raise SurumHatasi("kutuphane surumu pinle uyusmuyor (scripts/yildiz/requirements.txt venv'i): " + "; ".join(fark))


def sembol_dizini():
    d = os.environ.get("YILDIZ_SEMBOL")
    if not d:
        raise FileNotFoundError("YILDIZ_SEMBOL tanimli degil (<CIFT>_ana.png klasoru)")
    return Path(d)

# Renkler (sRGB)
ZEMIN_MERKEZ = np.array([1.0, 13.0, 50.0])
ZEMIN_KENAR = np.array([2.0, 3.0, 14.0])
ALTIN_UST = np.array([252, 226, 150])
ALTIN_ALT = np.array([206, 146, 52])
YILDIZ = (255, 246, 228)
GEZEGEN = (255, 234, 196)
CIZGI = (226, 182, 98)
HALKA = (224, 174, 82)

AYLAR = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October",
         "November", "December"]


def font(ad, px, agirlik=None):
    f = ImageFont.truetype(str(FONT / ad), int(round(px)))
    if agirlik is not None:
        f.set_variation_by_axes([agirlik])
    return f


# ---------------------------------------------------------------- zemin
def zemin(W, H, cy):
    k = 8
    w, h = max(2, W // k), max(2, H // k)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    d = np.hypot((xx - w / 2) / (0.62 * max(w, h * 0.75)), (yy - cy / k) / (0.62 * max(w, h * 0.75)))
    t = np.clip(d, 0, 1.6) / 1.6
    t = t ** 1.15
    rgb = ZEMIN_MERKEZ[None, None] * (1 - t[..., None]) + ZEMIN_KENAR[None, None] * t[..., None]
    kucuk = Image.fromarray(np.clip(rgb * 4, 0, 255).astype(np.uint8))      # 4x olcek: yumusak buyutme hassasiyeti
    buyuk = np.asarray(kucuk.resize((W, H), Image.BICUBIC)).astype(np.float32) / 4.0
    rng = np.random.default_rng(7)
    buyuk += rng.uniform(-0.5, 0.5, size=(H, W, 1)).astype(np.float32)       # bantlasmaya karsi titreme
    return Image.fromarray(np.clip(np.rint(buyuk), 0, 255).astype(np.uint8))


# ---------------------------------------------------------------- harita (matplotlib Agg, kenar yumusatmali)
def harita(gok, D, dis_oran=1.075):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.collections import LineCollection
    from matplotlib.patches import Circle

    R = D / 2.0
    S = int(round(D * dis_oran))
    pt = 72.0 / DPI                                   # px -> pt
    fig = plt.figure(figsize=(S / DPI, S / DPI), dpi=DPI)
    fig.patch.set_alpha(0)
    ax = fig.add_axes([0, 0, 1, 1])
    L = dis_oran
    ax.set_xlim(-L, L); ax.set_ylim(-L, L); ax.set_aspect("equal"); ax.axis("off")
    renk = lambda c, a=1.0: (c[0] / 255, c[1] / 255, c[2] / 255, a)  # noqa: E731

    # takimyildiz cizgileri
    seg = [p for _, p in gok["cizgi"]]
    ax.add_collection(LineCollection(seg, colors=[renk(CIZGI, 0.55)], linewidths=max(1.0, 0.0014 * R) * pt,
                                     capstyle="round", joinstyle="round", zorder=2))

    # yildizlar
    y = gok["yildiz"]

    def yaricap(m):
        f = np.clip((6.0 - np.asarray(m)) / 7.5, 0, 1) ** 1.8
        return R * (0.0017 + 0.0095 * f)

    r = yaricap(y["mag"])
    alan = lambda rr: (2 * rr * pt) ** 2  # noqa: E731
    parlak = y["mag"] < 2.5
    if parlak.any():
        for k in range(8, 0, -1):                     # yumusak parilti: ust uste ince katmanlar (basamak gorunmez)
            ax.scatter(y["x"][parlak], y["y"][parlak], s=alan(r[parlak] * (1 + 0.32 * k)), c=[renk(YILDIZ, 0.035)],
                       linewidths=0, zorder=3)
    ax.scatter(y["x"], y["y"], s=alan(r), c=[renk(YILDIZ)], linewidths=0, zorder=4)
    for g in gok["gezegen"]:
        rg = float(yaricap(min(g["mag"], 6.0)))
        for k in range(8, 0, -1):
            ax.scatter([g["x"]], [g["y"]], s=alan(rg * (1 + 0.32 * k)), c=[renk(GEZEGEN, 0.035)], linewidths=0, zorder=3)
        ax.scatter([g["x"]], [g["y"]], s=alan(rg), c=[renk(GEZEGEN)], linewidths=0, zorder=4)

    # halkalar: ufuk (kalin) + dis ince halka + 5 derecelik olcek
    ax.add_patch(Circle((0, 0), 1.0, fill=False, ec=renk(HALKA), lw=0.0042 * R * pt, zorder=5))
    dis = 1.052
    ax.add_patch(Circle((0, 0), dis, fill=False, ec=renk(HALKA, 0.9), lw=0.0016 * R * pt, zorder=5))
    tik = []
    for a in range(0, 360, 5):
        t = np.radians(a)
        r1 = dis                                       # olcek dis halkaya bagli, ice dogru
        r0 = dis - (0.036 if a % 45 == 0 else (0.022 if a % 15 == 0 else 0.011))
        tik.append([(r0 * np.sin(t), r0 * np.cos(t)), (r1 * np.sin(t), r1 * np.cos(t))])
    ax.add_collection(LineCollection(tik, colors=[renk(HALKA, 0.85)], linewidths=0.0013 * R * pt, zorder=5))

    fig.canvas.draw()
    buf = np.asarray(fig.canvas.buffer_rgba()).copy()
    plt.close(fig)
    return Image.fromarray(buf, "RGBA")


# ---------------------------------------------------------------- yazi
def altin_doldur(maske):
    """L maskesinin dolu satirlarina dikey altin gecisi."""
    h, w = maske.size[1], maske.size[0]
    m = np.asarray(maske)
    satir = np.where(m.max(1) > 0)[0]
    y0, y1 = (satir.min(), satir.max()) if len(satir) else (0, h - 1)
    t = np.clip((np.arange(h) - y0) / max(1, y1 - y0), 0, 1)[:, None]
    g = ALTIN_UST[None] * (1 - t) + ALTIN_ALT[None] * t
    img = np.repeat(g[:, None, :], w, 1)
    return Image.fromarray(img.astype(np.uint8))


def yazi_maske(metin, f, iz=0.0):
    """-> (L maske, gercek genislik); iz = harf arasi (px). iz = 0 ise PIL'in kendi dizgisi."""
    asc, desc = f.getmetrics()
    if iz == 0:
        gen = int(np.ceil(f.getlength(metin)))
        m = Image.new("L", (gen + 4, asc + desc + 4), 0)
        ImageDraw.Draw(m).text((2, 2), metin, font=f, fill=255)
        return m, gen
    gen = sum(f.getlength(c) for c in metin) + iz * (len(metin) - 1)
    m = Image.new("L", (int(np.ceil(gen)) + 4, asc + desc + 4), 0)
    d = ImageDraw.Draw(m)
    x = 2.0
    for c in metin:
        d.text((x, 2), c, font=f, fill=255)
        x += f.getlength(c) + iz
    return m, gen


def yazi_bas(tuval, metin, f, cx, ust, iz=0.0):
    """Metni cx'e ortali, gorunen ust kenari `ust` olacak sekilde altin basar. -> gorunen alt kenar (px)."""
    m, _ = yazi_maske(metin, f, iz)
    bb = m.getbbox()
    if not bb:
        return ust
    m = m.crop(bb)
    x = int(round(cx - m.size[0] / 2))
    tuval.paste(altin_doldur(m), (x, int(round(ust))), m)
    return ust + m.size[1]


def yazi_yukseklik(metin, f, iz=0.0):
    m, _ = yazi_maske(metin, f, iz)
    bb = m.getbbox()
    return (bb[3] - bb[1]) if bb else 0, (bb[2] - bb[0]) if bb else 0


# ---------------------------------------------------------------- sembol
def sembol(cift, yukseklik):
    s = Image.open(sembol_dizini() / f"{cift}_ana.png").convert("RGBA")
    s = s.crop(s.getchannel("A").point(lambda v: 255 if v > 8 else 0).getbbox())
    oran = yukseklik / s.size[1]
    yeni = (max(1, round(s.size[0] * oran)), max(1, round(yukseklik)))
    return s.convert("RGBa").resize(yeni, Image.LANCZOS).convert("RGBA")


def hale(tuval, cx, cy, r, guc=0.88):
    """Sembol arkasinda zemin renginde yumusak disk (merkez yerlesimi): yildizlar sembolle karismasin."""
    a = np.asarray(tuval).astype(np.float32)
    x0, x1 = int(max(0, cx - r)), int(min(a.shape[1], cx + r))
    y0, y1 = int(max(0, cy - r)), int(min(a.shape[0], cy + r))
    yy, xx = np.mgrid[y0:y1, x0:x1].astype(np.float32)
    d = np.hypot(xx - cx, yy - cy) / r
    w = np.where(d < 0.72, guc, guc * np.clip((1 - d) / 0.28, 0, 1) ** 1.5)
    a[y0:y1, x0:x1] = a[y0:y1, x0:x1] * (1 - w[..., None]) + ZEMIN_MERKEZ[None, None] * w[..., None]
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


# ---------------------------------------------------------------- metinler
def tarih_metni(tarih, saat):
    d = datetime.strptime(tarih, "%Y-%m-%d")
    s = f"{AYLAR[d.month - 1]} {d.day}, {d.year}"
    if saat:
        hh, mm = map(int, saat.split(":"))
        s += f"  ·  {(hh % 12) or 12}:{mm:02d} {'AM' if hh < 12 else 'PM'}"
    return s


def glif_kontrol(alanlar):
    """Depodaki siparis glif kapisi (glif_kapi.eksik_glifler) ile: her karakter yazi tipinin cmap'inde olmali."""
    sys.path.insert(0, str(REPO / "scripts" / "siparis_otomatik"))
    from glif_kapi import eksik_glifler
    return {ad: int(eksik_glifler(metin, str(FONT / fnt))) for ad, (metin, fnt) in alanlar.items()}


# ---------------------------------------------------------------- poster
def uret(isimler, tarih, saat, yer_metni, cift, lat, lon, tz, W, H, yerlesim="alt", mag_sinir=6.0, gezegen=True, yer_ulke=None,
         u_oran=0.75):
    t0 = time.time()
    saat_hesap = saat or "21:00"
    utc = yer.utc_saat(tarih, saat_hesap, tz)
    gok = gokyuzu.gokyuzu(utc, lat, lon, mag_sinir=mag_sinir, gezegen=gezegen)

    u = min(W, u_oran * H)
    cx = W / 2
    # yazi tipleri ve metinler
    f_isim = font("Cinzel.ttf", 0.062 * u)
    f_tarih = font("EBGaramond-Italic.ttf", 0.040 * u)
    f_yer = font("Cinzel.ttf", 0.025 * u)
    f_koor = font("Montserrat[wght].ttf", 0.0185 * u, agirlik=400)
    t_isim = yildiz_girdi.buyuk_isimler(isimler)              # Turkce harfli isim parcasi Turkce kuralla (I / İ)
    t_tarih = tarih_metni(tarih, saat)
    t_yer = yildiz_girdi.buyuk_yer(yer_metni, yer_ulke)       # TR sehirde Turkce kural
    t_koor = yer.koordinat_metni(lat, lon)
    iz_isim, iz_yer, iz_koor = 0.06 * 0.062 * u, 0.20 * 0.025 * u, 0.22 * 0.0185 * u
    h_isim, _ = yazi_yukseklik(t_isim, f_isim, iz_isim)
    h_tarih, _ = yazi_yukseklik(t_tarih, f_tarih)
    h_yer, _ = yazi_yukseklik(t_yer, f_yer, iz_yer)
    h_koor, _ = yazi_yukseklik(t_koor, f_koor, iz_koor)
    g_isim_tarih, g_tarih_cizgi, g_cizgi_yer, g_yer_koor = 0.040 * u, 0.045 * u, 0.045 * u, 0.026 * u
    blok_yazi = h_isim + g_isim_tarih + h_tarih + g_tarih_cizgi + g_cizgi_yer + h_yer + g_yer_koor + h_koor

    dis_oran = 1.075
    if yerlesim == "alt":
        D = 0.73 * u
        hs = 0.170 * u
        g1, g2 = 0.048 * u, 0.055 * u
        kenar_min = 0.070 * u
        toplam = lambda D: D * dis_oran + g1 + hs + g2 + blok_yazi  # noqa: E731
    else:
        D = 0.80 * u
        hs = 0.0
        g1, g2 = 0.0, 0.075 * u
        kenar_min = 0.075 * u
        toplam = lambda D: D * dis_oran + g2 + blok_yazi  # noqa: E731
    while toplam(D) > H - 2 * kenar_min and D > 0.3 * u:
        D *= 0.98
    bos = H - toplam(D)
    ust = bos * 0.46                                        # ust bosluk alt bosluktan biraz az (optik denge)
    S = D * dis_oran
    harita_cy = ust + S / 2

    tuval = zemin(W, H, harita_cy)
    hr = harita(gok, D, dis_oran)
    hx, hy = int(round(cx - hr.size[0] / 2)), int(round(harita_cy - hr.size[1] / 2))
    tuval.paste(hr, (hx, hy), hr)
    y = ust + S
    sem = None
    if yerlesim == "alt":
        y += g1
        sem = sembol(cift, hs)
        tuval.paste(sem, (int(round(cx - sem.size[0] / 2)), int(round(y))), sem)
        y += hs + g2
    else:
        hs_m = 0.34 * D
        sem = sembol(cift, hs_m)
        tuval = hale(tuval, cx, harita_cy, 0.62 * max(sem.size))
        tuval.paste(sem, (int(round(cx - sem.size[0] / 2)), int(round(harita_cy - sem.size[1] / 2))), sem)
        y += g2
    y = yazi_bas(tuval, t_isim, f_isim, cx, y, iz_isim) + g_isim_tarih
    y = yazi_bas(tuval, t_tarih, f_tarih, cx, y) + g_tarih_cizgi
    # ince altin ayrac
    cz = Image.new("L", (int(0.10 * u), max(2, int(0.0016 * u))), 200)
    tuval.paste(altin_doldur(cz), (int(cx - cz.size[0] / 2), int(y)), cz)
    y += cz.size[1] + g_cizgi_yer
    y = yazi_bas(tuval, t_yer, f_yer, cx, y, iz_yer) + g_yer_koor
    y = yazi_bas(tuval, t_koor, f_koor, cx, y, iz_koor)

    bilgi = dict(isimler=isimler, tarih=tarih, saat=saat or "", saat_hesap=saat_hesap, yer=yer_metni, lat=lat, lon=lon,
                 tz=tz, utc=utc.isoformat(), cift=cift, boy_px=[W, H], yerlesim=yerlesim, harita_cap_px=round(D),
                 yildiz_sayisi=int(len(gok["yildiz"]["mag"])), gezegenler=[g["ad"] for g in gok["gezegen"]],
                 cizgi_parcasi=len(gok["cizgi"]), alt_bosluk_px=round(H - y), sure_sn=round(time.time() - t0, 1),
                 metinler=dict(isim=t_isim, tarih=t_tarih, yer=t_yer, koordinat=t_koor))
    bilgi["glif_eksik"] = glif_kontrol({"isim": (t_isim, "Cinzel.ttf"), "tarih": (t_tarih, "EBGaramond-Italic.ttf"),
                                         "yer": (t_yer, "Cinzel.ttf"), "koordinat": (t_koor, "Montserrat[wght].ttf")})
    return tuval, bilgi


def onizleme(img, uzun=1400):
    """Musteri/Serdar onizlemesi: kucuk boy + orta filigran (by_siparis ONIZLEME ile ayni fikir)."""
    o = uzun / max(img.size)
    k = img.resize((round(img.size[0] * o), round(img.size[1] * o)), Image.LANCZOS).convert("RGBA")
    f = font("Cinzel.ttf", k.size[0] * 0.07)
    kat = Image.new("RGBA", k.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(kat)
    d.text((k.size[0] / 2, k.size[1] * 0.5), "AstroLoveArt PREVIEW", font=f, fill=(255, 255, 255, 70), anchor="mm")
    return Image.alpha_composite(k, kat.rotate(30, resample=Image.BICUBIC)).convert("RGB")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--isimler", required=True)
    ap.add_argument("--tarih", required=True, help="YYYY-MM-DD")
    ap.add_argument("--saat", default="", help="HH:MM (bos: 21:00 gokyuzu, posterde saat yazmaz)")
    ap.add_argument("--yer", required=True)
    ap.add_argument("--cift", required=True)
    ap.add_argument("--lat", type=float)
    ap.add_argument("--lon", type=float)
    ap.add_argument("--tz")
    ap.add_argument("--boy", default="18x24", choices=list(BOYLAR) + ["kare"])
    ap.add_argument("--kare-px", type=int, default=3000)
    ap.add_argument("--kare-u", type=float, default=0.80, help="kare kapakta tasarim birimi / yukseklik")
    ap.add_argument("--yerlesim", default="alt", choices=["alt", "merkez"])
    ap.add_argument("--onizleme", action="store_true")
    ap.add_argument("--cikti", required=True)
    a = ap.parse_args()
    surum_kontrol()

    # GIRDI KAPISI (#194 inceleme O1): yildiz_girdi.kontrol TAMAM degilse URETIM YOK. Saat CLI'da 24 saat HH:MM.
    sem_dir = os.environ.get("YILDIZ_SEMBOL") or None
    k = yildiz_girdi.kontrol(a.isimler, a.tarih, a.saat, a.yer, a.cift.replace("_", " "), sembol_dizini=sem_dir, saat_bicimi="24")
    if k["durum"] != yildiz_girdi.TAMAM:
        print(json.dumps(dict(durum=k["durum"], nedenler=k["nedenler"]), ensure_ascii=False))
        print("FAIL")
        return 1
    g = k["alanlar"]
    if g["cift"] != a.cift:
        print(json.dumps(dict(durum="HATA", nedenler=[f"cift alfabetik olmali: {g['cift']}"]), ensure_ascii=False))
        print("FAIL")
        return 1
    kaynak = dict(kaynak="geonames", geonames=g["geonames"], geonames_id=g["geonames_id"], eslesme=g["eslesme"],
                  lat=g["lat"], lon=g["lon"], tz=g["tz"], **({"yer_not": g["yer_not"]} if "yer_not" in g else {}))
    if a.lat is None or a.lon is None or not a.tz:
        lat, lon, tz = g["lat"], g["lon"], g["tz"]
    else:
        lat, lon, tz = a.lat, a.lon, a.tz
        kaynak["kaynak"] = "elle (kapi GeoNames ile dogrulandi)"
    if a.boy == "kare":
        W = H = a.kare_px
    else:
        w, h = BOYLAR[a.boy]
        W, H = w * DPI, h * DPI
    img, bilgi = uret(g["isimler"], g["tarih"], g["saat"], g["yer"], a.cift, lat, lon, tz, W, H, a.yerlesim,
                      u_oran=a.kare_u if a.boy == "kare" else 0.75, yer_ulke=g["ulke"])
    bilgi["yer_kaynak"] = kaynak
    if a.onizleme:
        img = onizleme(img)
    out = Path(a.cikti)
    out.parent.mkdir(parents=True, exist_ok=True)
    gecici = out.with_name(f".{out.name}.yaziliyor")          # #194 inceleme O2: once gecici ad, yalniz PASS'te yerine
    try:
        img.save(gecici, format="JPEG", quality=95, subsampling=0, dpi=(DPI, DPI))
        bilgi["dosya"] = out.name
        bilgi["sha256"] = hashlib.sha256(gecici.read_bytes()).hexdigest()
        with Image.open(gecici) as geri:
            boyut = geri.size
        hatalar = []
        if not a.onizleme and boyut != (W, H):
            hatalar.append(f"boyut {boyut} != {(W, H)}")
        if any(bilgi["glif_eksik"].values()):
            hatalar.append(f"glif eksik {bilgi['glif_eksik']}")
        if bilgi["yildiz_sayisi"] < 300:
            hatalar.append("yildiz sayisi < 300")
        if bilgi["alt_bosluk_px"] < 0.04 * min(W, 0.75 * H):
            hatalar.append("alt bosluk dar")
        bilgi["hatalar"] = hatalar
        if hatalar:
            gecici.unlink()
            if out.exists():
                out.unlink()                                    # eski PASS dosyasi yeni FAIL'le karismasin
        else:
            os.replace(gecici, out)
    finally:
        if gecici.exists():
            gecici.unlink()
    out.with_suffix(".json").write_text(json.dumps(bilgi, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps({k: bilgi[k] for k in ("dosya", "boy_px", "utc", "yildiz_sayisi", "gezegenler", "glif_eksik",
                                             "alt_bosluk_px", "sure_sn", "hatalar")}, ensure_ascii=False))
    print("PASS" if not hatalar else "FAIL")
    return 0 if not hatalar else 1


if __name__ == "__main__":
    sys.exit(main())
