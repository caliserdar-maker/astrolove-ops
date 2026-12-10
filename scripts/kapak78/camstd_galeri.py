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
Video <URUN>_<CIFT>_VIDEO.mp4  : canli poster videosu (parcacik animasyonu) AYNEN + son GECIS sn poster zemin rengi uzerinden urun sahnesine gecis (cift goruntu yok), burc adi yazisi kaldirilir + yavas
                                 yakinlasma 1.00 -> 1.03; ses izi yok; H.264 yuv420p. Cam: --ton buzlu (parcaciklarin altin
                                 tonu buzlu beyaza; camda altin yok). Sahne: cam g5_yakin, standee g4_hediye.
Kapilar (biri tutmazsa dosya yazilmaz, SystemExit "DUR: ..."): kart_sablon yerlesim (ortalama <= 2 px, bloklar >= 40 px), metin (yasak
karakter: ondalik disi nokta, +, =, uzun / orta tire; baslik / etiket Title Case), Printify kaynak sha256, video (boyut = poster videosu,
ses izi yok, ilk iki kare farkli, sure).
Kullanim:
  camstd_galeri.py kart  --cift C --a A --b B --tasarim <dir: tasarim_cam_1425x2250.png, tasarim_standee_1200x1800.png> --out DIR
  camstd_galeri.py video --poster video.mp4 --sahne g5_yakin.jpg|g4_hediye.jpg --out X.mp4 [--ton buzlu]"""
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
YAZI_BANT = (0.835, 0.915)    # poster videosunda burc adlari bandi (1280x960'da y 806-874, olculdu); camstd videosunda yazi yok
CAM_PLAKA = [[565, 315], [1465, 322], [1452, 1510], [588, 1620]]   # cam_printify_front1.png plaka dis koseleri TL,TR,BR,BL (izgaradan)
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


def cam_kazimali(tasarim):
    """Printify cam (zeminde) + buzlu kazima; galeri78 yerlestir.cam ile ayni isleme (golge, cevre, beyaz mat gren)"""
    import cv2
    s = np.asarray(zemine(printify("cam"))).astype(np.float32); h, w = s.shape[:2]; P = np.float32(CAM_PLAKA)
    M = cv2.getPerspectiveTransform(np.float32([[0, 0], [1, 0], [1, 1], [0, 1]]), P)
    kn = lambda a, b: float(np.hypot(*(a - b)))
    PW, PH = (kn(P[0], P[1]) + kn(P[3], P[2])) / 2, (kn(P[0], P[3]) + kn(P[1], P[2])) / 2
    du = U1 - U0; dv = du * PW / PH * 2250 / 1425
    if dv > V1 - V0:
        dv = V1 - V0; du = dv * PH / PW * 1425 / 2250
    uc, vc = (U0 + U1) / 2, (V0 + V1) / 2
    q = cv2.perspectiveTransform(np.float32([[[uc - du / 2, vc - dv / 2], [uc + du / 2, vc - dv / 2], [uc + du / 2, vc + dv / 2],
                                              [uc - du / 2, vc + dv / 2]]]), M)[0]
    al = 1 - np.asarray(Image.open(tasarim).convert("L")).astype(np.float32) / 255
    if al.shape != (2250, 1425):
        raise SystemExit(f"DUR: cam tasarim boyutu {al.shape[::-1]} != 1425x2250")
    a8 = cv2.copyMakeBorder(al, 8, 8, 8, 8, cv2.BORDER_CONSTANT, value=0)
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
    return Image.fromarray(np.clip(out + 0.5, 0, 255).astype(np.uint8)), np.round(q).astype(int).tolist()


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
            camg, camq = cam_kazimali(td / "tasarim_cam_1425x2250.png"); g = urun_kirp(camg)[0]
        else:
            g = zemine(Image.open(td / "tasarim_standee_1200x1800.png").convert("RGBA"))
        n0 = len(K.SATIRLAR)
        im, o, _ = S.yan_kart("Your Names, Your Message", [g], bl, KISISEL_NOT)
        metin_kapisi(f"{urun} kisisel", K.SATIRLAR[n0:]); o["satirlar"] = [s for _, s in K.SATIRLAR[n0:]]
        d = f"{urun.upper()}_{cift}_03_KISISEL.jpg"; im.save(out / d, quality=92); rap[d] = o
        # 06 olcu
        if urun == "cam":
            g, k = urun_kirp(camg); q = camq                                    # zaten zeminde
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
    """cam videosu: poster parcaciklarinin altin tonu -> buzlu beyaz (lacivert zemin korunur)"""
    f = f.astype(np.float32); s = np.clip((f[..., 0] - f[..., 2]) / 255 * 4, 0, 1)[..., None]
    g = np.clip((0.3 * f[..., 0] + 0.59 * f[..., 1] + 0.11 * f[..., 2]) * 1.15, 0, 255)[..., None]
    return np.clip(f * (1 - s) + g * s + 0.5, 0, 255).astype(np.uint8)


def yazisiz(f):
    """poster karesinden alttaki burc adi yazisini kaldirir (bant icinde parlak piksel -> cevreden doldurma)"""
    import cv2
    h = f.shape[0]; y0, y1 = int(h * YAZI_BANT[0]), int(h * YAZI_BANT[1])
    b = f[y0 - 10:y1 + 10].copy()
    m = (b.max(axis=2) > 14).astype(np.uint8); m[:10] = 0; m[-10:] = 0
    m = cv2.dilate(m, np.ones((13, 13), np.uint8))
    f = f.copy(); f[y0 - 10:y1 + 10] = cv2.inpaint(np.ascontiguousarray(b), m, 15, cv2.INPAINT_TELEA)
    if f[y0:y1].max() > 60:
        raise SystemExit(f"DUR: yazi bandi temizlenemedi (max {int(f[y0:y1].max())})")
    return f


def video(poster, sahne, out, ton="altin"):
    import cv2
    v = cv2.VideoCapture(str(poster)); fps = v.get(cv2.CAP_PROP_FPS); P = []
    while True:
        ok, f = v.read()
        if not ok:
            break
        P.append(cv2.cvtColor(f, cv2.COLOR_BGR2RGB))
    if not P or not fps:
        raise SystemExit(f"DUR: poster videosu okunamadi {poster}")
    P = [yazisiz(f) for f in P]
    if ton == "buzlu":
        P = [buzlu(f) for f in P]
    kose = np.concatenate([P[-1][:20, :20].reshape(-1, 3), P[-1][:20, -20:].reshape(-1, 3)])
    lac = np.median(kose, axis=0).astype(np.float32)               # gecis rengi: poster zemini (cift goruntu yok)
    h, w = P[0].shape[:2]; sc = Image.open(sahne).convert("RGB"); W, H = sc.size
    ng, nu = round(GECIS * fps), round(URUN_SN * fps); i0 = len(P) - ng
    cmd = [_ffmpeg(), "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{w}x{h}", "-r", str(fps), "-i", "-",
           "-an", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-preset", "medium", "-movflags", "+faststart", str(out)]
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(len(P) + nu - ng):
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
    c = cv2.VideoCapture(str(out)); n = int(c.get(cv2.CAP_PROP_FRAME_COUNT)); _, f0 = c.read(); _, f1 = c.read()
    cw_, ch_ = int(c.get(3)), int(c.get(4)); c.release()
    probe = subprocess.run([_ffmpeg(), "-i", str(out)], capture_output=True, text=True).stderr
    q = dict(boyut=[cw_, ch_], fps=fps, kare=n, sure_sn=round(n / fps, 2), ses_izi="Audio:" in probe,
             ilk_iki_kare_fark=round(float(np.abs(f0.astype(np.int16) - f1.astype(np.int16)).mean()), 3), poster_kare=len(P))
    hata = [k for k, ok in (("boyut", q["boyut"] == [w, h]), ("ses", not q["ses_izi"]), ("hareket", q["ilk_iki_kare_fark"] > 0),
                            ("sure", abs(n - (len(P) + nu - ng)) <= 1)) if not ok]
    if hata:
        Path(out).unlink(missing_ok=True)
        raise SystemExit(f"DUR: video kapisi {hata} {q}")
    Path(out).with_suffix(".json").write_text(json.dumps(q, indent=1), encoding="utf-8")
    print(Path(out).name, json.dumps(q))


def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument("is_", choices=("kart", "video"))
    for x in ("--cift", "--a", "--b", "--tasarim", "--out", "--poster", "--sahne"):
        ap.add_argument(x)
    ap.add_argument("--ton", choices=("altin", "buzlu"), default="altin")
    r = ap.parse_args(argv)
    if r.is_ == "kart":
        kartlar(r.cift, r.a, r.b, r.tasarim, r.out)
    else:
        video(r.poster, r.sahne, r.out, r.ton)


if __name__ == "__main__":
    main()
