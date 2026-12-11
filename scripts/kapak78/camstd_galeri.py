#!/usr/bin/env python3
"""Cam odul + akrilik standee GALERI kartlari ve videosu (Merkez 11 Ara; pilot CANCER_LIBRA yerelde, bagimsiz goz kontrolu).
Stil ve yerlesim kapilari kart_sablon.py (poster / kupa / YD ile ayni kart turu, ayni fonksiyon). raqm ZORUNLU (kart_sablon DUR verir).
ETSY YOK, PRINTIFY YOK, ucretli uretim YOK.

Galeri sirasi (Merkez 11 Ara; Printify bos urun karti cikarildi):
  1 kapak (ucretli sahne + katman; bu betik URETMEZ, yer tutucu)  2 sembol karti (canli poster P02 aynen)
  3 KISISEL (bu betik)  4 g3  5 g5  6 OLCU (bu betik)  7 g8 (cam kutu; standee ayak sahnesi ucretli, yer tutucu)  8 g4  9 g9
Kartlar:
  <URUN>_<CIFT>_03_KISISEL.jpg : yan_kart; gorsel = cam: Printify cam fotografi + buzlu beyaz kazima (tasarim_cam_1425x2250.png, koyu = kazima),
                                 standee: duz tasarim (tasarim_standee_1200x1800.png); KARAR 43/44 kutu talimatiyla ayni metin; mesaj zorunlu
  <URUN>_<CIFT>_06_OLCU.jpg    : yan_kart; cam: kisisel ile ayni kazimali cam; standee: Printify fotografi + ciftin tasarimi panel
                                 dortgenine perspektifle; Size / Material / What You Get (onayli aciklama v4)
Video <URUN>_<CIFT>_VIDEO.mp4  : canli poster videosu (parcacik animasyonu) AYNEN + son GECIS sn poster zemin rengi uzerinden urun sahnesine
                                 gecis (cift goruntu yok), burc adi yazisi kaldirilir, yavas yakinlasma 1.00 -> 1.03; ses izi yok; H.264
                                 yuv420p. Urun -> sahne ve ton VIDEO_URUN'da: cam g5_yakin + buzlu (altin parcaciklar notr buzlu beyaza,
                                 gumus gorunumlu; camda altin yok), standee g4_hediye + altin (poster tonu aynen, islem yok).
STD_<CIFT>_05_YAKIN.jpg        : galeri78 std_g5_yakin.jpg + iki birlestirme izi rotusu (g5_rotus; bos sahne sha kilitli).
Kapilar (biri tutmazsa dosya yazilmaz, SystemExit "DUR: ..."): kart_sablon yerlesim (ortalama <= 2 px, bloklar >= 40 px), metin (yasak
karakter: ondalik disi nokta, +, =, uzun / orta tire; baslik / etiket Title Case), Printify kaynak sha256, video (boyut = poster videosu,
ses izi yok, ilk iki kare farkli, sure).
Kullanim:
  camstd_galeri.py kart  --cift C --a A --b B --tasarim <dir: tasarim_cam_1425x2250.png, tasarim_standee_1200x1800.png> --out DIR
  camstd_galeri.py video --cift C --poster video.mp4 --tasarim <dir: cam_g5_yakin.jpg, std_g4_hediye.jpg> --out DIR
  camstd_galeri.py g5    --cift C --tasarim <dir: std_g5_yakin.jpg> --bos std_g5_yakin_bos.png --out DIR"""
import argparse
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))

KOK = Path(__file__).resolve().parents[2]
VERI = KOK / "data" / "camstd_galeri"
PRINTIFY = dict(cam=(VERI / "cam_printify_front1.png", "cc07aa4a4ab918982f2e4e7c51727fdd4c8b65192a4349537d61d6eec05590da"),
                std=(VERI / "std_printify_front_bos.png", "b19dc700d22ec4c9070d3ab81cb365e980a5853c620bdb97b2162bf4790dafe4"))
YASAK = re.compile(r"(?<!\d)\.|\.(?!\d)|[+=‐-―−]")
OLCU = dict(
    cam=[(None, ["Size"], "8.5 x 6.25 x 1.75 in\n21.6 x 15.9 x 4.5 cm\nHeight x width x depth"),
         (None, ["Material"], "Clear glass with beveled front edges, frosted white laser engraving in one tone"),
         (None, ["What You Get"], "Glass award, separate clear glass base and a lined presentation box")],
    std=[(None, ["Size"], "4 x 6 in\n10.2 x 15.2 cm\nPortrait"),
         (None, ["Material"], "100% cast acrylic with UV printing on a deep navy background"),
         (None, ["What You Get"], "Printed acrylic standee and a clear acrylic stand")])
OLCU_NOT = dict(cam="The box is made to fit the award", std="Colors on screen can look a little different from the printed piece")
KISISEL_NOT = "Both names and the message are required, please check your spelling"
GECIS, URUN_SN, ZOOM = 0.8, 3.0, 0.03
# Poster videosunda burc adlari yazisi: yeri posterden postere degisir (CANCER_LIBRA y 818-864, CANCER_CANCER 724-775, AQUARIUS_AQUARIUS
# 640-701 / 960). Yazi son karede bulunur: y >= 0,55 h'deki parlak (R ya da G > 80) satir kumelerinin (arasi <= 8 satir) EN ALTTAKI. 78 poster
# olculdu (11 Ara): ust 0,667-0,853 h, yukseklik 0,034-0,065 h, ustteki kumeyle bosluk >= 0,043 h (41 satir; pay 8 satir).
# Kapilar: kume ust siniri >= YAZI_UST_MIN h, yukseklik YAZI_H araliginda. camstd videosunda yazi yok.
YAZI_UST_MIN = 0.65
YAZI_H = (0.03, 0.08)
YAZI_PAY = 8              # bant = kume +- 8 satir
# Kor bant kapilari (Merkez delta incelemesi ORTA-A, 11 Ara). 78 poster olculdu (camstd_galeri_20261211/kabuk_test/olc3.json):
#  - iki satir: yazi bandinin hemen ustundeki kume yazi satiri gibiyse (0,55 h aramasinin basina degmeyen tam kume, yukseklik YAZI_H
#    icinde VE >= YAZI_SATIR_BILESEN harf bileseni) DUR. Olcum: yazi satiri 6 (LEO_LEO) - 22 bilesen; ustteki kume yalniz
#    AQUARIUS_AQUARIUS'ta yazi yuksekliginde (0,054 h, 8 bilesen) ama aramanin basina degiyor (sembolun kesik alt kismi); oteki 77'de
#    yukseklik YAZI_H disinda.
#  - kayan / baska yerde kalan yazi: son karedeki yazinin sablonu her temizlenmis karede (0,3 h .. h, 1/4 olcek) aranir; NCC > YAZI_NCC_MAX
#    ise DUR. Olcum: temiz karelerde en cok 0,345; yazili ham karede en az 0,896.
#  KAPSAM (Merkez delta incelemesi DUSUK-2): iki satir kapisi yalniz son karede bandin hemen ustundeki kumeye (k[-2]) bakar; tam, yazi
#    yuksekliginde ve >= 6 bilesenli ikinci satiri yakalar. 6 bilesenden kisa ikinci satir, aramanin basina degen kume ve daha
#    yukaridaki kumeler kapsam disidir. NCC kapisi yalniz son karedeki yaziyla ayni olcekte ve 0,3 h altinda kalan yaziyi yakalar;
#    olcegi degisen ya da 0,3 h ustune cikan yazi kapsam disidir (o bolge R/G kapisiyla da korunmaz: R/G kapisi y0..h araligindadir).
#  (Kare kare "0,55 h .. y0 parlak kumeleri son kareyle ayni" kurali olculdu, uygulanamaz: 78 posterin 77'sinde parcacik animasyonu sembol
#   satirinin disinda 65-105 parlak satir uretir.)
YAZI_SATIR_BILESEN = 6
YAZI_NCC_MAX = 0.6
CAM_PLAKA = [[565, 315], [1465, 322], [1452, 1510], [588, 1620]]   # cam_printify_front1.png plaka dis koseleri TL,TR,BR,BL (izgaradan)
# CAM KOYU ZEMIN (Serdar 11 Ara: "Cam galerisi acik renk arka plan ile anlasilmiyor"): cam urun gorseli krem yerine Midnight Blue poster
# zemininde (radyal gradyan; poster galerisi P03 lacivert paneli olculdu: merkez (1,9,45)-(1,14,59), kenar (1,3,16)). Kart tuvali, baslik ve
# yazilar krem kalir (P03 ile ayni duzen: krem kart + lacivert urun paneli). STD degismez.
CAM_ZEMIN_IC, CAM_ZEMIN_DIS = (2, 14, 60), (1, 4, 18)
CAM_PANEL_PAY = 0.08          # lacivert panelin cam kutusundan payi (panel kisa kenarina gore, her yon)
# Kontrast kapisi (WCAG goreli parlaklik orani, cam_kontrast): kazima / arkasindaki cam ve cam kenari / zemin. Esikler WCAG 2.1 alt
# sinirlari (metin 4,5; grafik nesne 3,0). CANCER_LIBRA olcumu (11 Ara, yerel): krem eski kazima 1,26, kenar 2,15 (kapida DUR);
# lacivert yeni kazima 10,03, kenar 7,97. Altinda DUR.
KONTRAST_MIN = dict(kazima=4.5, kenar=3.0)
# Printify editor: plaka dis x380-672, y90-482; baski alani x414-637, y119-470 (galeri78 yerlestir.py ile ayni)
U0, U1, V0, V1 = (414 - 380) / 292, (637 - 380) / 292, (119 - 90) / 392, (470 - 90) / 392


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def _K():
    import yd_kart_ornek as K
    return K


def metin_kapisi(ad, satirlar):
    K = _K(); hata = []
    for tur, s in satirlar:
        if YASAK.search(s):
            hata.append(f"yasak karakter: {s}")
        if tur in ("baslik", "etiket") and not K.title_case(s.replace("(Left)", "Left").replace("(Right)", "Right")):
            hata.append(f"Title Case: {s}")
    if hata:
        raise SystemExit(f"DUR: {ad} metin kapisi: {hata}")


def zemine(p):
    K = _K()
    if p.mode == "RGBA":
        bg = Image.new("RGB", p.size, K.ZEMIN); bg.paste(p, (0, 0), p); return bg
    a = np.asarray(p.convert("RGB")).astype(np.float32)
    return Image.fromarray(np.clip(a * np.float32(K.rgb(K.ZEMIN)) / 255 + 0.5, 0, 255).astype(np.uint8))


def urun_kirp(im, esik=3, pay=40):
    K = _K(); a = np.asarray(im).astype(np.int16)
    ys, xs = np.nonzero(np.abs(a - np.int16(K.rgb(K.ZEMIN))).max(axis=2) > esik)
    k = [max(0, xs.min() - pay), max(0, ys.min() - pay), min(im.width, xs.max() + pay + 1), min(im.height, ys.max() + pay + 1)]
    return im.crop(k), [int(v) for v in k]


def printify(urun):
    yol, bek = PRINTIFY[urun]
    if sha(yol) != bek:
        raise SystemExit(f"DUR: Printify kaynak sha farkli {yol}")
    return Image.open(yol)


def _parlaklik(a):
    """WCAG goreli parlaklik (sRGB 0-255 -> 0-1)"""
    c = np.asarray(a, np.float64) / 255
    c = np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)
    return c[..., 0] * 0.2126 + c[..., 1] * 0.7152 + c[..., 2] * 0.0722


def _oran(l1, l2):
    a, b = max(l1, l2), min(l1, l2)
    return (a + 0.05) / (b + 0.05)


def lacivert_zemin(w, h, merkez):
    """Midnight Blue radyal gradyan (merkez -> kose), 8 bit bantlasmaya karsi sabit tohumlu titresim"""
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    r = np.hypot(xx - merkez[0], yy - merkez[1]); r = r / r.max()
    t = (r * r * (3 - 2 * r))[..., None]
    a = np.float32(CAM_ZEMIN_IC) * (1 - t) + np.float32(CAM_ZEMIN_DIS) * t
    return a + np.random.default_rng(11).uniform(-0.5, 0.5, a.shape).astype(np.float32)


def cam_kontrast(out, m, al):
    """out: kazimali cam (float HxWx3), m: kazima maskesi, al: Printify alfa (0-1). Iki oran:
    kazima = kazima cekirdegi (m > 0,8) / kazimanin 6-20 px cevresindeki cam (m < 0,02, alfa > 0,2);
    kenar = cam kenari (alfa >= 0,95, kazimasiz) / camin 10-40 px disindaki zemin (alfa == 0). Medyan parlaklik."""
    import cv2
    L = _parlaklik(np.clip(out, 0, 255)); k = (m > 0.8).astype(np.uint8)
    if k.sum() < 500:
        raise SystemExit("DUR: kontrast: kazima cekirdegi bulunamadi")
    hal = (cv2.dilate(k, np.ones((41, 41), np.uint8)) > 0) & ~(cv2.dilate(k, np.ones((13, 13), np.uint8)) > 0) & (m < 0.02) & (al > 0.2)
    cam = (al > 0).astype(np.uint8)
    dis = (cv2.dilate(cam, np.ones((81, 81), np.uint8)) > 0) & ~(cv2.dilate(cam, np.ones((21, 21), np.uint8)) > 0)
    kn = (al >= 0.95) & (m < 0.02)
    if hal.sum() < 500 or dis.sum() < 500 or kn.sum() < 500:
        raise SystemExit(f"DUR: kontrast: olcum bolgesi kucuk (hal {hal.sum()}, dis {dis.sum()}, kenar {kn.sum()})")
    md = lambda b: float(np.median(L[b]))
    return dict(kazima=round(_oran(md(m > 0.8), md(hal)), 2), kenar=round(_oran(md(kn), md(dis)), 2),
                L=dict(kazima=round(md(m > 0.8), 4), cam=round(md(hal), 4), kenar=round(md(kn), 4), zemin=round(md(dis), 4)))


def cam_kazimali(tasarim, zemin="lacivert", olc=True):
    """Printify cam (lacivert gradyan zeminde; zemin="krem" eski krem) + buzlu kazima; galeri78 yerlestir.cam ile ayni isleme (golge,
    cevre, beyaz mat gren). Doner: gorsel, kazima dortgeni, panel kutusu (alfa kutusu + CAM_PANEL_PAY), kontrast olcumu."""
    import cv2
    pr = printify("cam"); h, w = pr.height, pr.width; P = np.float32(CAM_PLAKA)
    if zemin == "krem":
        s = np.asarray(zemine(pr)).astype(np.float32)
    else:
        ra = np.asarray(pr.convert("RGBA")).astype(np.float32); a_ = ra[..., 3:] / 255
        s = ra[..., :3] * a_ + lacivert_zemin(w, h, P.mean(axis=0)) * (1 - a_)
    al = np.asarray(pr.convert("RGBA"))[..., 3].astype(np.float32) / 255
    M = cv2.getPerspectiveTransform(np.float32([[0, 0], [1, 0], [1, 1], [0, 1]]), P)
    kn = lambda a, b: float(np.hypot(*(a - b)))
    PW, PH = (kn(P[0], P[1]) + kn(P[3], P[2])) / 2, (kn(P[0], P[3]) + kn(P[1], P[2])) / 2
    du = U1 - U0; dv = du * PW / PH * 2250 / 1425
    if dv > V1 - V0:
        dv = V1 - V0; du = dv * PH / PW * 1425 / 2250
    uc, vc = (U0 + U1) / 2, (V0 + V1) / 2
    q = cv2.perspectiveTransform(np.float32([[[uc - du / 2, vc - dv / 2], [uc + du / 2, vc - dv / 2], [uc + du / 2, vc + dv / 2],
                                              [uc - du / 2, vc + dv / 2]]]), M)[0]
    al_t = 1 - np.asarray(Image.open(tasarim).convert("L")).astype(np.float32) / 255
    if al_t.shape != (2250, 1425):
        raise SystemExit(f"DUR: cam tasarim boyutu {al_t.shape[::-1]} != 1425x2250")
    a8 = cv2.copyMakeBorder(al_t, 8, 8, 8, 8, cv2.BORDER_CONSTANT, value=0)
    Mt = cv2.getPerspectiveTransform(np.float32([[8, 8], [1433, 8], [1433, 2258], [8, 2258]]), q * 2)
    m = cv2.resize(cv2.warpPerspective(a8, Mt, (w * 2, h * 2), flags=cv2.INTER_LINEAR), (w, h), interpolation=cv2.INTER_AREA)
    pm = np.zeros((h, w), np.uint8); cv2.fillPoly(pm, [np.int32(np.round(P))], 1)
    if int(((m > 0.05) & (pm == 0)).sum()):
        raise SystemExit("DUR: kazima plaka disina tasti")
    golge = cv2.GaussianBlur(cv2.warpAffine(m, np.float32([[1, 0, 3], [0, 1, 3]]), (w, h)), (0, 0), 2.0) * (1 - m) * pm
    cevre = cv2.GaussianBlur(m, (0, 0), 7) * (1 - m) * pm
    out = s * (1 - (0.30 * golge + 0.10 * cevre))[..., None]
    gren = cv2.GaussianBlur(np.random.default_rng(7).normal(0, 9, (h, w)).astype(np.float32), (0, 0), 0.7)
    k = (m * 0.93)[..., None]
    out = out * (1 - k) + np.dstack([249 + gren, 251 + gren, 249 + gren]) * k
    ys, xs = np.nonzero(al > 0)
    pay = round(CAM_PANEL_PAY * min(xs.max() - xs.min(), ys.max() - ys.min()))
    kutu = [max(0, int(xs.min()) - pay), max(0, int(ys.min()) - pay), min(w, int(xs.max()) + pay + 1), min(h, int(ys.max()) + pay + 1)]
    kon = cam_kontrast(out, m, al) if olc else None
    return Image.fromarray(np.clip(out + 0.5, 0, 255).astype(np.uint8)), np.round(q).astype(int).tolist(), kutu, kon


def kontrast_kapisi(kon):
    dus = {k: kon.get(k) for k, v in KONTRAST_MIN.items() if not (isinstance(kon.get(k), (int, float)) and np.isfinite(kon[k]) and kon[k] >= v)}
    if dus:
        raise SystemExit(f"DUR: cam kontrast kapisi {dus} < {KONTRAST_MIN}")


def std_tasarimli(tasarim):
    """Printify standee fotografi + tasarim panel dortgenine perspektifle (bos koyu panel aciklamadaki 'deep navy' ile celisir)"""
    import cv2
    p = printify("std").convert("RGB"); a = np.asarray(p).copy()
    m = (a.max(axis=2) < 110).astype(np.uint8)
    n, l, st, _ = cv2.connectedComponentsWithStats(m)
    if n < 2 or st[1:, 4].max() < 0.05 * m.size:
        raise SystemExit("DUR: standee koyu panel bulunamadi")
    i = 1 + int(np.argmax(st[1:, 4]))
    pm = (l == i).astype(np.uint8)
    c, _ = cv2.findContours(pm, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    h = cv2.convexHull(c[0]); q = cv2.approxPolyDP(h, 0.02 * cv2.arcLength(h, True), True).reshape(-1, 2)
    if len(q) != 4:
        raise SystemExit(f"DUR: standee panel dortgeni bulunamadi ({len(q)} kose)")
    q = q[np.argsort(np.arctan2(q[:, 1] - q[:, 1].mean(), q[:, 0] - q[:, 0].mean()))]
    q = np.roll(q, -int(np.argmin(q.sum(axis=1))), axis=0).astype(np.float32)        # sol ust, sag ust, sag alt, sol alt
    t = np.asarray(Image.open(tasarim).convert("RGBA")).astype(np.float32)
    src = np.float32([[0, 0], [t.shape[1] - 1, 0], [t.shape[1] - 1, t.shape[0] - 1], [0, t.shape[0] - 1]])
    qg = (q - q.mean(axis=0)) * 1.012 + q.mean(axis=0)                # dortgen hafif disa: koyu panel kenari kalmasin
    w = cv2.warpPerspective(t, cv2.getPerspectiveTransform(src, qg.astype(np.float32)), p.size, flags=cv2.INTER_LANCZOS4)
    pm2 = cv2.GaussianBlur(cv2.dilate(pm, np.ones((9, 9), np.uint8)).astype(np.float32), (0, 0), 2.0)[..., None]
    hal = np.ones(t.shape[:2], bool); hal[20:-20, 20:-20] = False                 # tasarimin 20 px dis halkasi = lacivert zemin
    kenar = t[..., :3][hal & (t[..., 3] > 250)]
    if not len(kenar):
        raise SystemExit("DUR: standee tasarim kenari saydam, lacivert okunamadi")
    lac = np.median(kenar, axis=0)
    o = a.astype(np.float32) * (1 - pm2) + lac * pm2                   # once tum koyu panel (kenar dahil) lacivert: hale yok
    al = (w[..., 3:] / 255) * pm2
    o = o * (1 - al) + w[..., :3] * al
    return Image.fromarray(np.clip(o + 0.5, 0, 255).astype(np.uint8)), [[round(float(x), 1) for x in v] for v in q]


def kartlar(cift, a, b, td, out):
    import kart_sablon as S
    K = _K(); td, out = Path(td), Path(out); out.mkdir(parents=True, exist_ok=True); rap = {}
    sol, sag = (f"Name Under {a}", f"Name Under {b}") if a != b else (f"Name Under {a} (Left)", f"Name Under {b} (Right)")
    bl = [(None, [sol, sag], "Up to 11 letters each, printed in capitals"),
          (None, ["Your Message"], "Up to 35 characters, including spaces, printed as you type it, no emoji"),
          (None, ["Your Preview"], "We send your design via Etsy Messages within 12 hours, production starts after you approve")]
    for urun in ("cam", "std"):
        # 03 kisisel
        if urun == "cam":
            camg, camq, camk, kon = cam_kazimali(td / "tasarim_cam_1425x2250.png"); kontrast_kapisi(kon); g = camg.crop(camk)
        else:
            g = zemine(Image.open(td / "tasarim_standee_1200x1800.png").convert("RGBA"))
        n0 = len(K.SATIRLAR)
        im, o, _ = S.yan_kart("Your Names, Your Message", [g], bl, KISISEL_NOT)
        metin_kapisi(f"{urun} kisisel", K.SATIRLAR[n0:]); o["satirlar"] = [s for _, s in K.SATIRLAR[n0:]]
        if urun == "cam":
            o["kontrast"] = kon
        d = f"{urun.upper()}_{cift}_03_KISISEL.jpg"; im.save(out / d, quality=92); rap[d] = o
        # 06 olcu
        if urun == "cam":
            g, k, q = camg.crop(camk), camk, camq                              # lacivert panel (03 ile ayni)
        else:
            u, q = std_tasarimli(td / "tasarim_standee_1200x1800.png"); g, k = urun_kirp(zemine(u))
        n0 = len(K.SATIRLAR)
        im, o, _ = S.yan_kart("Size and Details", [g], OLCU[urun], OLCU_NOT[urun])
        metin_kapisi(f"{urun} olcu", K.SATIRLAR[n0:]); o.update(satirlar=[s for _, s in K.SATIRLAR[n0:]], urun_kirpim=k, panel_dortgeni=q)
        d = f"{urun.upper()}_{cift}_06_OLCU.jpg"; im.save(out / d, quality=92); rap[d] = o
        print(cift, urun, "03 06 OK")
    (out / f"KART_OZET_CAMSTD_{cift}.json").write_text(json.dumps(rap, indent=1, ensure_ascii=False, default=str), encoding="utf-8")


def _ffmpeg():
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except ImportError:
        return "ffmpeg"


def buzlu(f):
    """cam videosu: poster parcaciklarinin altin tonu -> buzlu beyaz (notr, gumus gorunumlu; lacivert zemin korunur)"""
    f = f.astype(np.float32); s = np.clip((f[..., 0] - f[..., 2]) / 255 * 4, 0, 1)[..., None]
    g = np.clip((0.3 * f[..., 0] + 0.59 * f[..., 1] + 0.11 * f[..., 2]) * 1.15, 0, 255)[..., None]
    return np.clip(f * (1 - s) + g * s + 0.5, 0, 255).astype(np.uint8)


def yazi_bandi(f):
    """son poster karesinden burc adi yazisinin satir araligi (y0, y1), piksel"""
    h = f.shape[0]; prof = f[..., :2].max(axis=(1, 2)) > 80; k = []    # R, G: altin yazi; lacivert zemin isiltisi (B) sayilmaz
    for y in range(int(h * 0.55), h):
        if prof[y]:
            if k and y - k[-1][1] <= 8:
                k[-1][1] = y
            else:
                k.append([y, y])
    if not k:
        raise SystemExit("DUR: poster videosunda yazi bulunamadi (alt yarida parlak satir yok)")
    y0, y1 = k[-1]; yuk = (y1 - y0 + 1) / h
    if y0 < YAZI_UST_MIN * h or not YAZI_H[0] <= yuk <= YAZI_H[1]:
        raise SystemExit(f"DUR: poster yazi bandi beklenen bicimde degil (ust {y0 / h:.3f} h, yukseklik {yuk:.3f} h; kumeler {k})")
    if len(k) > 1 and k[-2][0] > int(h * 0.55):                  # aramanin basina degen kume kesiktir (sembolun alt kismi)
        u0, u1 = k[-2]
        if YAZI_H[0] <= (u1 - u0 + 1) / h <= YAZI_H[1] and harf_bileseni(f, u0, u1 + 1) >= YAZI_SATIR_BILESEN:
            raise SystemExit(f"DUR: poster yazisi iki satir gibi (ustteki kume y {u0}-{u1}, {harf_bileseni(f, u0, u1 + 1)} bilesen)")
    return max(0, y0 - YAZI_PAY), min(h - 10, y1 + 1 + YAZI_PAY)


def harf_bileseni(f, a, b):
    """a..b satirlarinda harf boyutunda parlak (R/G > 80) bilesen sayisi (alan >= 30 px, yukseklik >= 0,015 h)"""
    import cv2
    m = cv2.dilate((f[a:b, :, :2].max(axis=2) > 80).astype(np.uint8), np.ones((3, 3), np.uint8))
    st = cv2.connectedComponentsWithStats(m)[2][1:]
    return int(((st[:, 4] >= 30) & (st[:, 3] >= 0.015 * f.shape[0])).sum())


def _kucuk(f):
    import cv2
    return cv2.resize(f[..., :2].max(axis=2), None, fx=0.25, fy=0.25, interpolation=cv2.INTER_AREA).astype(np.float32)


def yazi_sablonu(f, bant):
    """son karedeki yazinin 1/4 olcekli R/G sablonu (yazinin yatay sinirlarina kirpilir)"""
    s = _kucuk(f[bant[0]:bant[1]]); xs = np.nonzero(s.max(axis=0) > 40)[0]
    if not len(xs) or s.std() < 5:
        raise SystemExit("DUR: yazi sablonu cikarilamadi")
    return s[:, xs.min():xs.max() + 1]


def yazi_kalinti_ncc(f, sablon):
    import cv2
    g = _kucuk(f[int(f.shape[0] * 0.3):])
    if g.shape[0] < sablon.shape[0] or g.shape[1] < sablon.shape[1]:
        return 0.0
    r = cv2.matchTemplate(g, sablon, cv2.TM_CCOEFF_NORMED)
    return float(np.nan_to_num(r, nan=0.0, posinf=0.0, neginf=0.0).max())


def yazi_dolgusu(f, bant):
    """bandi dolduracak zemin: sutun basina bandin ustundeki ve altindaki 8 satirin ortalamasi arasinda dikey dogrusal gecis, yatay
    hafif yumusatma. Son (duragan) kareden bir kez hesaplanir; poster zemini kareler arasi sabit (78 posterde ust bant farki medyan 0)."""
    import cv2
    y0, y1 = bant; f = f.astype(np.float32)
    ust, alt = f[y0 - 8:y0].mean(axis=0), f[y1:y1 + 8].mean(axis=0)
    t = ((np.arange(y1 - y0) + 0.5) / (y1 - y0))[:, None, None]
    return np.clip(cv2.GaussianBlur(ust * (1 - t) + alt * t, (0, 0), sigmaX=6, sigmaY=0.1) + 0.5, 0, 255).astype(np.uint8)


YAZI_B_PAY = 30           # kare - temiz son kare, B kanali, y0..h: 78 posterde en cok 13 olculdu (lacivert zemin B 68'e kadar)


def yazisiz(f, bant, dolgu=None, ref=None):
    """poster karesinden burc adi yazisini kaldirir: bant satirlari zemin dolgusuyla degisir (inpaint lacivert isiltide iz birakiyordu,
    AQUARIUS_AQUARIUS). Kapilar (y0..h): R ve G max <= 60 (altin yazi kalintisi yok); ref (temiz son kare) verilirse B kanali
    ref'i en cok YAZI_B_PAY asar (lacivert zeminin kendi B degeri gorelidir, mavi/gumus kalinti da yakalanir)."""
    y0, y1 = bant
    f = f.copy(); f[y0:y1] = yazi_dolgusu(f, bant) if dolgu is None else dolgu
    if f[y0:, :, :2].max() > 60:
        raise SystemExit(f"DUR: yazi bandi temizlenemedi (bant ve alti R/G max {int(f[y0:, :, :2].max())})")
    if ref is not None:
        bf = int((f[y0:, :, 2].astype(np.int16) - ref[y0:, :, 2].astype(np.int16)).max())
        if bf > YAZI_B_PAY:
            raise SystemExit(f"DUR: yazi bandi temizlenemedi (bant ve alti B, temiz son kareden {bf} fazla > {YAZI_B_PAY})")
    return f


# urun -> (sahne dosyasi tasarim_kok/<CIFT>/ icinde, ton). altin: poster tonu AYNEN (poster zaten altin; islem yok).
VIDEO_URUN = dict(cam=("cam_g5_yakin.jpg", "buzlu"), std=("std_g4_hediye.jpg", "altin"))
HAREKET_ESIK = 0.05      # ilk iki kare ortalama mutlak farki (canli posterlerde 0,28 olculdu; duragan ~0)
# cam videosu buzlu ton kapisi: poster kareleri (gecisten once, her 3. kare), max kanal > 60 olan pikseller (soluk + kenar dahil), R-B
# yuzdelik 99,9. Olcum (11 Ara, CI cam videolari): CANCER_LIBRA 19-20, CANCER_CANCER 19-20 (p99 16-17, max 36); std (altin) p99,9 177-187;
# buzlu katsayisi 4 -> 2,5 / 1,6 / 1,0 iken ham karede 26 / 40 / 64. Esik Merkez kararina sunuldu.
CAM_RB_P999 = 24


def poster_oku(poster):
    """poster videosu -> yazisiz kareler (bir kez; cam ve std ayni kareleri kullanir), fps"""
    import cv2
    v = cv2.VideoCapture(str(poster)); fps = v.get(cv2.CAP_PROP_FPS); P = []
    while True:
        ok, f = v.read()
        if not ok:
            break
        P.append(cv2.cvtColor(f, cv2.COLOR_BGR2RGB))
    v.release()
    if not P or not fps:
        raise SystemExit(f"DUR: poster videosu okunamadi {poster}")
    return yazilari_sil(P), fps


def yazilari_sil(P):
    """tum karelerden burc adi yazisini siler; kapilar: yazisiz (R/G, B) + her karede yazi sablonu kalintisi (NCC)"""
    bant = yazi_bandi(P[-1]); dolgu = yazi_dolgusu(P[-1], bant); ref = yazisiz(P[-1], bant, dolgu); sab = yazi_sablonu(P[-1], bant)
    Q = []
    for i, f in enumerate(P):
        o = yazisiz(f, bant, dolgu, ref); n = yazi_kalinti_ncc(o, sab)
        if n > YAZI_NCC_MAX:
            raise SystemExit(f"DUR: kare {i}: yazi bant disinda kaldi (sablon NCC {n:.2f} > {YAZI_NCC_MAX})")
        Q.append(o)
    return Q


def gecis_rengi(f):
    kose = np.concatenate([f[:20, :20].reshape(-1, 3), f[:20, -20:].reshape(-1, 3)])
    return np.median(kose, axis=0).astype(np.float32)               # poster zemini (cift goruntu yok)


def video_kapisi(out, w, h, n_bek, fps, n_poster=None):
    import cv2
    c = cv2.VideoCapture(str(out)); n = int(c.get(cv2.CAP_PROP_FRAME_COUNT)); ok0, f0 = c.read(); ok1, f1 = c.read()
    cw_, ch_ = int(c.get(3)), int(c.get(4)); c.release()
    if not (ok0 and ok1):
        Path(out).unlink(missing_ok=True); raise SystemExit(f"DUR: video kapisi okunamadi {out}")
    probe = subprocess.run([_ffmpeg(), "-hide_banner", "-i", str(out)], capture_output=True, text=True).stderr
    q = dict(boyut=[cw_, ch_], fps=fps, kare=n, sure_sn=round(n / fps, 2), ses_izi="Audio:" in probe,
             ilk_iki_kare_fark=round(float(np.abs(f0.astype(np.int16) - f1.astype(np.int16)).mean()), 3))
    hata = [k for k, ok in (("boyut", q["boyut"] == [w, h]), ("ses", not q["ses_izi"]), ("hareket", q["ilk_iki_kare_fark"] >= HAREKET_ESIK),
                            ("sure", abs(n - n_bek) <= 1)) if not ok]
    if n_poster:                                                    # cam: buzlu ton kapisi (bkz. CAM_RB_P999)
        c = cv2.VideoCapture(str(out)); rb = []
        for i in range(n_poster):
            ok, fr = c.read()
            if not ok:
                break
            if i % 3 == 0:
                a = fr.reshape(-1, 3).astype(np.int16); a = a[a.max(axis=1) > 60]   # BGR
                rb.append(a[:, 2] - a[:, 0])
        c.release()
        q["cam_rb_p999"] = round(float(np.percentile(np.concatenate(rb), 99.9)), 1) if rb and sum(map(len, rb)) else None
        if q["cam_rb_p999"] is None or q["cam_rb_p999"] > CAM_RB_P999:
            hata.append("cam_ton")
    if hata:
        Path(out).unlink(missing_ok=True)
        raise SystemExit(f"DUR: video kapisi {hata} {q}")
    return q


def video_yaz(P, fps, sahne, out, ton="altin"):
    if ton not in ("altin", "buzlu"):
        raise SystemExit(f"DUR: ton {ton}")
    if ton == "buzlu":
        P = [buzlu(f) for f in P]
    lac = gecis_rengi(P[-1])
    h, w = P[0].shape[:2]; sc = Image.open(sahne).convert("RGB"); W, H = sc.size
    ng, nu = round(GECIS * fps), round(URUN_SN * fps); i0 = len(P) - ng; n_bek = len(P) + nu - ng
    cmd = [_ffmpeg(), "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(fps), "-i", "-",
           "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-preset", "medium", "-movflags", "+faststart", str(out)]
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(n_bek):
        if i < i0:
            f = P[i]
        else:
            j = i - i0; z = 1 + ZOOM * j / max(1, nu - 1); cw, ch = W / z, H / z
            u = np.asarray(sc.resize((w, h), Image.LANCZOS, box=((W - cw) / 2, (H - ch) / 2, (W + cw) / 2, (H + ch) / 2))).astype(np.float32)
            if i < len(P):
                a = (j + 1) / (ng + 1)                                   # once poster zemine, sonra zeminden urune
                if a < 0.5:
                    b = 2 * a; b = b * b * (3 - 2 * b); f = (P[i].astype(np.float32) * (1 - b) + lac * b + 0.5).astype(np.uint8)
                else:
                    b = 2 * a - 1; b = b * b * (3 - 2 * b); f = (lac * (1 - b) + u * b + 0.5).astype(np.uint8)
            else:
                f = (u + 0.5).astype(np.uint8)
        pr.stdin.write(np.ascontiguousarray(f).tobytes())
    pr.stdin.close()
    if pr.wait():
        raise SystemExit("DUR: ffmpeg hata")
    q = video_kapisi(out, w, h, n_bek, fps, n_poster=i0 if ton == "buzlu" else None)
    q.update(poster_kare=len(P), ton=ton, sahne=Path(sahne).name, gecis_rengi=[round(float(x), 1) for x in lac])
    Path(out).with_suffix(".json").write_text(json.dumps(q, indent=1), encoding="utf-8")
    print(Path(out).name, json.dumps(q))
    return q


def videolar(poster, cift, td, out):
    """bir cift icin CAM ve STD videosu; poster kareleri bir kez okunur ve yazisi bir kez silinir"""
    P, fps = poster_oku(poster); td, out = Path(td), Path(out); out.mkdir(parents=True, exist_ok=True)
    for urun, (sahne, ton) in VIDEO_URUN.items():
        video_yaz(P, fps, td / sahne, out / f"{urun.upper()}_{cift}_VIDEO.mp4", ton)


G5_BOYUT = (3000, 2250)
G5_BOS_SHA = "00e6b86baac01825eea65d84f02b07e33da008d5f8f77881bcd62ebf974f77b5"   # bos sahne buyutme/sahne_3000/std_g5_yakin.png
G5_UST = (1580, 2160, 90, 150)          # x0, x1, y0, y1: akrilik ust kenarindaki koyu noktali cizgi
G5_SAG = (2150, 2320, 1200, 1760)       # x0, x1, y0, y1: panel sag kenari basamagi
G5_KENAR = (-0.0626, 2325.7545)         # sag kenar dogrusu x = a*y + b (CANCER_LIBRA'da olculdu; 78 cift ayni sahne geometrisi)


def g5_rotus(a, bos):
    """std_g5_yakin iki birlestirme izi rotusu (2. bagimsiz goz kontrolu, 11 Ara): a) ust kenar koyu noktali cizgi -> soluk
    kenar; b) panel sag kenari basamagi -> kenar ust/alt satirlardan dogru, ic lacivert, dis bos sahne. a, bos: float32 HxWx3.
    Kapilar: boyut, sag kenar dogru artigi <= 2 px, degisiklik yalniz iki dikdortgende."""
    if a.shape[:2] != G5_BOYUT[::-1] or bos.shape != a.shape:
        raise SystemExit(f"DUR: g5 boyut {a.shape} / bos {bos.shape} != {G5_BOYUT}")
    a0 = a.copy(); a = a.copy(); g = a.mean(axis=2)
    x0, x1, y0, y1 = G5_UST
    for x in range(x0, x1):
        col = g[y0:y1, x]
        pt = next((i for i, v in enumerate(col) if v < 100), len(col))          # panel ust kenari
        duvar = np.median(a[60:85, x], axis=0)
        for i in range(0, max(0, pt - 3)):
            if 110 < col[i] < 205:
                a[y0 + i, x] = duvar - (duvar - a[y0 + i, x]) * 0.25          # koyulugun %25'i kalir (soldaki soluk kenar)
    X0, X1, Y0, Y1 = G5_SAG
    ref = []
    for y in list(range(Y0 - 50, Y0, 5)) + list(range(Y1, Y1 + 50, 5)):
        r = g[y, X0:X1] > 100
        if not r.any():
            raise SystemExit(f"DUR: g5 sag kenar bulunamadi (satir {y})")
        ref.append((y, X0 + int(np.argmax(r))))
    ys, xs = np.array(ref).T; p = np.polyfit(ys, xs, 1)
    art = float(np.abs(np.polyval(p, ys) - xs).max())
    if art > 2:
        raise SystemExit(f"DUR: g5 sag kenar dogru degil (artik {art:.1f} px)")
    sap = float(np.abs(np.polyval(p, [Y0, Y1]) - np.polyval(G5_KENAR, [Y0, Y1])).max())
    if sap > 3:
        raise SystemExit(f"DUR: g5 sag kenar beklenen yerde degil (sapma {sap:.1f} px)")
    orj = a[Y0:Y1, X0:X1].copy()
    for y in range(Y0, Y1):
        xe = np.polyval(p, y); ic = a[y, int(xe) - 25].copy()
        for x in range(X0, X1):
            if x < xe - 0.5:
                a[y, x] = ic                                                      # ic: ayni satirin lacivert payi
            elif x > xe + 0.5:
                a[y, x] = bos[y, x]                                               # dis: bos sahne (akrilik kenar + duvar)
            else:
                f = xe + 0.5 - x; a[y, x] = ic * f + bos[y, x] * (1 - f)
    wt = np.clip(np.minimum(np.arange(Y1 - Y0), np.arange(Y1 - Y0)[::-1]) / 40.0, 0, 1)[:, None, None]   # uclarda 40 satir yumusak gecis
    a[Y0:Y1, X0:X1] = orj * (1 - wt) + a[Y0:Y1, X0:X1] * wt
    dis = np.ones(a.shape[:2], bool); dis[y0:y1, x0:x1] = False; dis[Y0:Y1, X0:X1] = False
    if np.abs(a - a0)[dis].max() > 0:
        raise SystemExit("DUR: g5 rotus dikdortgen disini degistirdi")
    return a, [round(float(v), 4) for v in p]


def g5_dosya(gir, bos_yol, cikti):
    if sha(bos_yol) != G5_BOS_SHA:
        raise SystemExit(f"DUR: g5 bos sahne sha farkli {bos_yol}")
    a = np.asarray(Image.open(gir).convert("RGB")).astype(np.float32)
    bos = np.asarray(Image.open(bos_yol).convert("RGB")).astype(np.float32)
    a, p = g5_rotus(a, bos)
    Image.fromarray(np.clip(a + 0.5, 0, 255).astype(np.uint8)).save(cikti, quality=95, subsampling=0)
    print(Path(cikti).name, "sag kenar dogrusu", p)


def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument("is_", choices=("kart", "video", "g5"))
    for x in ("--cift", "--a", "--b", "--tasarim", "--out", "--poster", "--bos"):
        ap.add_argument(x)
    r = ap.parse_args(argv)
    if r.is_ == "kart":
        kartlar(r.cift, r.a, r.b, r.tasarim, r.out)
    elif r.is_ == "video":
        videolar(r.poster, r.cift, r.tasarim, r.out)
    else:
        Path(r.out).mkdir(parents=True, exist_ok=True)
        g5_dosya(Path(r.tasarim) / "std_g5_yakin.jpg", r.bos, Path(r.out) / f"STD_{r.cift}_05_YAKIN.jpg")


if __name__ == "__main__":
    main()
