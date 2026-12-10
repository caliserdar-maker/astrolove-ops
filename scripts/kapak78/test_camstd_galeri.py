#!/usr/bin/env python3
"""camstd_galeri.py testleri (ag KAPALI). Her kapi bilinen PASS + bilinen FAIL ile.
Kart cizimi (kart_sablon) raqm ister: raqm yoksa o test ATLANIR (yerel laptop; zayif kalir), CI'da raqm'li Pillow ile kosar."""
import shutil
import socket
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, features


def _ag_kapali(*a, **k):
    raise RuntimeError("TEST AGI KAPALI")


socket.socket.connect = _ag_kapali
socket.create_connection = _ag_kapali
sys.path.insert(0, str(Path(__file__).resolve().parent))
import camstd_galeri as C  # noqa: E402

SONUC = []


def kontrol(ad, fn, dur_bekle):
    try:
        fn(); ok = not dur_bekle; neden = "DUR yok"
    except SystemExit as e:
        ok = dur_bekle and str(e).startswith("DUR"); neden = str(e)[:90]
    SONUC.append(ok); print(("PASS" if ok else "FAIL"), ad, "|", neden)


def t_metin():
    iyi = [("baslik", "Size and Details"), ("etiket", "Name Under Cancer (Left)"), ("metin", "8.5 x 6.25 x 1.75 in")]
    kontrol("metin iyi", lambda: C.metin_kapisi("t", iyi), False)
    kontrol("metin nokta", lambda: C.metin_kapisi("t", [("metin", "Printed in capitals.")]), True)
    kontrol("metin tire", lambda: C.metin_kapisi("t", [("metin", "2 – 7 days")]), True)
    kontrol("metin Title Case", lambda: C.metin_kapisi("t", [("etiket", "your message")]), True)


def t_printify(tmp):
    kontrol("printify sha iyi", lambda: C.printify("cam"), False)
    bozuk = tmp / "bozuk.png"; im = Image.open(C.PRINTIFY["std"][0]).convert("RGB"); im.putpixel((5, 5), (0, 0, 0)); im.save(bozuk)
    eski = C.PRINTIFY["std"]; C.PRINTIFY["std"] = (bozuk, eski[1])
    try:
        kontrol("printify sha bozuk", lambda: C.printify("std"), True)
    finally:
        C.PRINTIFY["std"] = eski


def t_panel(tmp):
    t = tmp / "tasarim.png"; Image.new("RGBA", (1200, 1800), (10, 20, 90, 255)).save(t)

    def iyi():
        im, q = C.std_tasarimli(t)
        a = np.asarray(im).astype(int); cx, cy = int(np.mean([p[0] for p in q])), int(np.mean([p[1] for p in q]))
        if not (a[cy, cx, 2] > 70 and a[cy, cx, 0] < 40):
            raise SystemExit(f"DUR(test): panel ortasi lacivert degil {a[cy, cx]}")
        if any(isinstance(x, str) for x in q):
            raise SystemExit("DUR(test)")
    kontrol("standee panel iyi", iyi, False)
    beyaz = tmp / "beyaz.png"; Image.new("RGB", (2048, 2048), "white").save(beyaz)
    eski = C.PRINTIFY["std"]; C.PRINTIFY["std"] = (beyaz, C.sha(beyaz))
    try:
        kontrol("standee panel yok", lambda: C.std_tasarimli(t), True)
    finally:
        C.PRINTIFY["std"] = eski


def t_cam(tmp):
    t = tmp / "cam.png"; m = Image.new("L", (1425, 2250), 255); m.paste(0, (300, 300, 1100, 1100)); m.save(t)

    def iyi():
        im, q = C.cam_kazimali(t)
        a = np.asarray(im).astype(int); b = np.asarray(C.zemine(C.printify("cam"))).astype(int)
        qx, qy = np.mean([p[0] for p in q]), np.mean([p[1] for p in q])
        x0 = int(q[0][0] + (q[1][0] - q[0][0]) * 700 / 1425); y0 = int(q[0][1] + (q[3][1] - q[0][1]) * 700 / 2250)
        if not a[y0, x0].mean() > b[y0, x0].mean() + 10:
            raise SystemExit(f"DUR(test): kazima beyazlamadi {a[y0, x0]} {b[y0, x0]}")
        if np.abs(a[50:150, 50:150] - b[50:150, 50:150]).max() > 0:
            raise SystemExit("DUR(test): plaka disi degisti")
    kontrol("cam kazima iyi", iyi, False)
    yanlis = tmp / "yanlis.png"; Image.new("L", (1200, 1800), 0).save(yanlis)
    kontrol("cam tasarim boyutu yanlis", lambda: C.cam_kazimali(yanlis), True)
    eski = C.CAM_PLAKA; C.CAM_PLAKA = [[565, 315], [700, 322], [690, 600], [588, 620]]   # kucuk plaka: tam alan kazima tasar
    t2 = tmp / "dolu.png"; Image.new("L", (1425, 2250), 0).save(t2)
    try:
        def tas():
            C.U0, C.U1, C.V0, C.V1, e = -0.2, 1.2, -0.2, 1.2, (C.U0, C.U1, C.V0, C.V1)
            try:
                C.cam_kazimali(t2)
            finally:
                C.U0, C.U1, C.V0, C.V1 = e
        kontrol("cam kazima plaka disina", tas, True)
    finally:
        C.CAM_PLAKA = eski


def t_buzlu():
    f = np.zeros((4, 4, 3), np.uint8); f[0, 0] = (220, 170, 60); f[1, 1] = (5, 10, 60)
    o = C.buzlu(f)

    def iyi():
        r, g, b = (int(x) for x in o[0, 0])
        if max(r, g, b) - min(r, g, b) > 6:
            raise SystemExit(f"DUR(test): altin notr olmadi {o[0, 0]}")
        if not np.array_equal(o[1, 1], f[1, 1]):
            raise SystemExit(f"DUR(test): lacivert degisti {o[1, 1]}")
    kontrol("buzlu ton", iyi, False)


def t_yazi():
    f = np.full((960, 1280, 3), (2, 6, 30), np.uint8)
    f[700:770, 400:880] = (200, 160, 60)                     # sembol (bant disi, kalmali)
    f[820:860, 300:500] = (210, 170, 70); f[820:860, 700:950] = (210, 170, 70)   # burc adi yazisi

    def iyi():
        o = C.yazisiz(f)
        if o[805:880].max() > 40:
            raise SystemExit(f"DUR(test): yazi kaldi {o[805:880].max()}")
        if not np.array_equal(o[700:770, 400:880], f[700:770, 400:880]):
            raise SystemExit("DUR(test): sembol bozuldu")
    kontrol("yazi bandi temizlenir", iyi, False)
    g = f.copy(); g[790:900] = (230, 230, 230)                # tum bant parlak: temizlenemez
    kontrol("yazi bandi temizlenemez", lambda: C.yazisiz(g), True)


def _poster(yol, hareket):
    import cv2
    v = cv2.VideoWriter(str(yol), cv2.VideoWriter_fourcc(*"mp4v"), 30, (320, 240))
    for i in range(60):
        f = np.zeros((240, 320, 3), np.uint8); x = (i * 4) % 300 if hareket else 50
        f[100:140, x:x + 20] = 200; v.write(f)
    v.release()


def t_video(tmp):
    sahne = tmp / "sahne.jpg"; Image.fromarray(np.random.default_rng(1).integers(0, 255, (600, 800, 3), np.uint8)).save(sahne)
    p1, p2 = tmp / "p1.mp4", tmp / "p2.mp4"; _poster(p1, True); _poster(p2, False)
    kontrol("video iyi", lambda: C.video(p1, sahne, tmp / "o1.mp4"), False)
    kontrol("video duragan baslangic", lambda: C.video(p2, sahne, tmp / "o2.mp4"), True)
    def gecis():                                               # gecisin ortasi poster zemini: cift goruntu yok
        import cv2
        C.video(p1, sahne, tmp / "o5.mp4"); c = cv2.VideoCapture(str(tmp / "o5.mp4"))
        c.set(cv2.CAP_PROP_POS_FRAMES, 60 - round(C.GECIS * 30) // 2); ok, fr = c.read(); c.release()
        if not ok or fr.std() > 12:
            raise SystemExit(f"DUR(test): gecis ortasi duz zemin degil (std {fr.std() if ok else None})")
    kontrol("video gecis zemin", gecis, False)
    kontrol("video buzlu iyi", lambda: C.video(p1, sahne, tmp / "o4.mp4", "buzlu"), False)
    kontrol("video poster yok", lambda: C.video(tmp / "yok.mp4", sahne, tmp / "o3.mp4"), True)


def t_kart(tmp):
    if not features.check("raqm"):
        print("ATLANDI kart (raqm yok; CI'da kosar)"); return
    td = tmp / "td"; td.mkdir()
    m = Image.new("L", (1425, 2250), 255); m.paste(0, (300, 300, 1100, 1100)); m.save(td / "tasarim_cam_1425x2250.png")
    Image.new("RGBA", (1200, 1800), (10, 20, 90, 255)).save(td / "tasarim_standee_1200x1800.png")
    kontrol("kart iyi", lambda: C.kartlar("CANCER_LIBRA", "Cancer", "Libra", td, tmp / "k"), False)
    kontrol("kart ayni burc", lambda: C.kartlar("CANCER_CANCER", "Cancer", "Cancer", td, tmp / "k"), False)
    eski = C.KISISEL_NOT; C.KISISEL_NOT = "Both names are required."
    try:
        kontrol("kart yasak nokta", lambda: C.kartlar("CANCER_LIBRA", "Cancer", "Libra", td, tmp / "k2"), True)
    finally:
        C.KISISEL_NOT = eski


if __name__ == "__main__":
    tmp = Path(tempfile.mkdtemp())
    try:
        t_metin(); t_printify(tmp); t_panel(tmp); t_cam(tmp); t_buzlu(); t_yazi(); t_video(tmp); t_kart(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"{sum(SONUC)}/{len(SONUC)} PASS")
    sys.exit(0 if all(SONUC) else 1)
