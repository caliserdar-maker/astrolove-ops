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
import importlib  # noqa: E402
import os  # noqa: E402

C = importlib.import_module(os.environ.get("CAMSTD_MODUL", "camstd_galeri"))   # mutasyon denemesi: ayni klasordeki bozuk kopya

SONUC = []


def kontrol(ad, fn, dur_bekle):
    try:
        fn(); ok = not dur_bekle; neden = "DUR yok"
    except SystemExit as e:
        ok = dur_bekle and str(e).startswith("DUR"); neden = str(e)[:90]
    except Exception as e:                                     # beklenmeyen hata (dosya yok vb.) her zaman FAIL
        ok = False; neden = f"HATA {type(e).__name__}: {str(e)[:80]}"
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
    t = tmp / "tasarim.png"; Image.new("RGBA", (1200, 1800), (200, 30, 30, 255)).save(t)       # opak kirmizi tasarim
    hal = tmp / "halka.png"; h = Image.new("RGBA", (1200, 1800), (10, 20, 90, 255))
    h.paste((0, 0, 0, 0), (20, 20, 1180, 1780)); h.save(hal)                                    # 20 px lacivert halka, ici saydam

    def orta(im, q):
        a = np.asarray(im).astype(int); return a[int(np.mean([p[1] for p in q])), int(np.mean([p[0] for p in q]))]

    def iyi():
        im, q = C.std_tasarimli(t)
        if len(q) != 4 or np.abs(orta(im, q) - (200, 30, 30)).max() > 3:
            raise SystemExit(f"DUR(test): tasarim panele yerlesmedi {orta(im, q)}")
    kontrol("standee panel tasarim", iyi, False)

    def dolgu():                                                       # saydam ic: panel tasarim kenarindaki lacivertle dolu olmali
        im, q = C.std_tasarimli(hal)
        if np.abs(orta(im, q) - (10, 20, 90)).max() > 3:
            raise SystemExit(f"DUR(test): panel lacivert dolgu yok {orta(im, q)}")
    kontrol("standee lacivert dolgu", dolgu, False)
    beyaz = tmp / "beyaz.png"; Image.new("RGB", (2048, 2048), "white").save(beyaz)
    eski = C.PRINTIFY["std"]; C.PRINTIFY["std"] = (beyaz, C.sha(beyaz))
    try:
        kontrol("standee panel yok", lambda: C.std_tasarimli(t), True)
    finally:
        C.PRINTIFY["std"] = eski
    sayd = tmp / "saydam.png"; Image.new("RGBA", (1200, 1800), (0, 0, 0, 0)).save(sayd)
    kontrol("standee kenar saydam", lambda: C.std_tasarimli(sayd), True)


def t_cam(tmp):
    t = tmp / "cam.png"; m = Image.new("L", (1425, 2250), 255); m.paste(0, (300, 300, 1100, 1100)); m.save(t)

    bos = tmp / "cam_bos.png"; Image.new("L", (1425, 2250), 255).save(bos)                  # kazimasiz: ayni zemin, ayni cam

    def iyi():
        im, q, _, _ = C.cam_kazimali(t)
        a = np.asarray(im).astype(int); b = np.asarray(C.cam_kazimali(bos, olc=False)[0]).astype(int)
        qx, qy = np.mean([p[0] for p in q]), np.mean([p[1] for p in q])
        x0 = int(q[0][0] + (q[1][0] - q[0][0]) * 700 / 1425); y0 = int(q[0][1] + (q[3][1] - q[0][1]) * 700 / 2250)
        if not a[y0, x0].mean() > b[y0, x0].mean() + 10:
            raise SystemExit(f"DUR(test): kazima beyazlamadi {a[y0, x0]} {b[y0, x0]}")
        if np.abs(a[50:150, 50:150] - b[50:150, 50:150]).max() > 0:
            raise SystemExit("DUR(test): plaka disi degisti")
    kontrol("cam kazima iyi", iyi, False)

    def lacivert():                                                    # Serdar 11 Ara: cam koyu zeminde; plaka disi Midnight Blue
        im, q, kutu, kon = C.cam_kazimali(t)
        a = np.asarray(im.crop(kutu)).astype(int)
        for y, x in ((5, 5), (5, -5), (-5, 5), (-5, -5)):
            r, g, b = a[y, x]
            if not (b <= 70 and b >= r + 10 and b >= g + 10):
                raise SystemExit(f"DUR(test): panel kosesi lacivert degil {a[y, x]}")
        if not (kon["kazima"] >= C.KONTRAST_MIN["kazima"] and kon["kenar"] >= C.KONTRAST_MIN["kenar"]):
            raise SystemExit(f"DUR(test): lacivert kontrast dusuk {kon}")
        C.kontrast_kapisi(kon)
    kontrol("cam lacivert zemin + kontrast", lacivert, False)

    def krem_dus():                                                    # bilinen FAIL: eski krem zemin kontrast kapisinda DUR vermeli
        C.kontrast_kapisi(C.cam_kazimali(t, zemin="krem")[3])
    kontrol("cam krem zemin kontrast DUR", krem_dus, True)
    def kazimasiz():                                                   # olcum bolgesi bos: DUR mesaji olcumden gelmeli (nan gecmez)
        try:
            C.cam_kazimali(bos)
        except SystemExit as e:
            if "kazima cekirdegi" in str(e):
                raise
            print("  yanlis DUR nedeni:", str(e)[:80])              # DUR yok sayilir -> kontrol FAIL (HATA degil: mutasyon sayar)
    kontrol("cam kazimasiz kontrast DUR", kazimasiz, True)
    kontrol("kontrast kapisi nan DUR", lambda: C.kontrast_kapisi(dict(kazima=float("nan"), kenar=float("nan"))), True)
    kontrol("kontrast kapisi eksik alan DUR", lambda: C.kontrast_kapisi(dict(kazima=9.0)), True)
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


def _harfler(f, y0, y1, x0, n=12, renk=(210, 170, 70)):
    """harf benzeri ayri bloklar (degisken yukseklik ve genislik): sablon eslesmesi ve bilesen sayimi icin"""
    r = np.random.default_rng(x0)                                                 # ayni metin: konumdan bagimsiz
    x = x0
    for _ in range(n):
        w = int(r.integers(18, 34)); hh = int(r.integers(int((y1 - y0) * 0.7), y1 - y0 + 1))
        f[y1 - hh:y1, x:x + w] = renk; f[y1 - hh + 4:y1 - 4, x + 5:x + w - 5] = (2, 6, 30)   # ici bos harf
        x += w + 14
    return f


def t_yazi_kor_bant():
    def kare(dy=0):
        f = np.full((960, 1280, 3), (2, 6, 30), np.uint8)
        for x0 in (380, 600, 790):
            f[600:700, x0:x0 + 110] = (200, 160, 60)                              # 3 kucuk sembol
        return _harfler(f, 790 + dy, 840 + dy, 300)
    son = kare()

    def iyi():
        Q = C.yazilari_sil([kare()] * 4)
        if max(float(q[760:, :, :2].max()) for q in Q) > 60:
            raise SystemExit("DUR(test): yazi kaldi")
    kontrol("kor bant: tek satir yazi silinir", iyi, False)
    kontrol("kor bant: onceki karede yazi yukarida", lambda: C.yazilari_sil([kare(-70)] * 3 + [son] * 3), True)
    iki = np.full((960, 1280, 3), (2, 6, 30), np.uint8)
    for x0 in (380, 600, 790):
        iki[560:640, x0:x0 + 110] = (200, 160, 60)
    _harfler(iki, 700, 745, 300); _harfler(iki, 790, 840, 300)
    kontrol("kor bant: iki satir yazi", lambda: C.yazi_bandi(iki), True)
    aa = np.full((960, 1280, 3), (2, 6, 30), np.uint8)
    _harfler(aa, 524, 580, 320, n=10, renk=(200, 160, 60))             # sembolun kesik alt kismi (AQUARIUS): 0,55 h aramasinin basina degiyor
    _harfler(aa, 640, 700, 300)
    kontrol("kor bant: aramanin basina degen kume iki satir sayilmaz", lambda: C.yazi_bandi(aa), False)
    kontrol("kor bant: harf bileseni sayimi", lambda: (_ for _ in ()).throw(SystemExit("DUR(test): bilesen")) if C.harf_bileseni(son, 790, 841) < 10 or C.harf_bileseni(son, 600, 701) != 3 else None, False)


def t_yazi():
    f = np.full((960, 1280, 3), (2, 6, 30), np.uint8)
    f[700:770, 400:880] = (200, 160, 60)                     # kucuk semboller (yazinin ustunde, kalmali)
    f[820:860, 300:500] = (210, 170, 70); f[820:860, 700:950] = (210, 170, 70)   # burc adi yazisi (CANCER_LIBRA yeri)
    f[816:820, 300:950] = (75, 62, 25); f[860:864, 300:950] = (75, 62, 25)          # yumusak kenar (60-80): bant payi icinde silinmeli

    def iyi():
        bt = C.yazi_bandi(f)
        if not (bt[0] <= 820 and bt[1] >= 860):
            raise SystemExit(f"DUR(test): bant yanlis {bt}")
        o = C.yazisiz(f, bt)
        if o[790:].max() > 40:                                  # yumusak kenar dahil
            raise SystemExit(f"DUR(test): yazi kaldi {o[790:].max()}")
        if not np.array_equal(o[700:770, 400:880], f[700:770, 400:880]):
            raise SystemExit("DUR(test): sembol bozuldu")
    kontrol("yazi bandi temizlenir", iyi, False)
    c = np.full((960, 1280, 3), (2, 6, 30), np.uint8)
    c[576:690, 380:900] = (200, 160, 60); c[724:776, 270:1010] = (210, 170, 70)  # CANCER_CANCER yeri (yazi daha yukarida)

    def yukari():
        o = C.yazisiz(c, C.yazi_bandi(c))
        if o[700:].max() > 40 or not np.array_equal(o[576:690], c[576:690]):
            raise SystemExit(f"DUR(test): yukaridaki yazi temizlenmedi ya da sembol bozuldu ({o[700:].max()})")
    kontrol("yazi bandi yeri posterden okunur", yukari, False)
    g = f.copy(); g[790:900] = (230, 230, 230)                # bant ve cevresi parlak: temizlenemez
    kontrol("yazi bandi temizlenemez", lambda: C.yazisiz(g, (812, 868)), True)
    bt = C.yazi_bandi(f); ref = C.yazisiz(f, bt)
    kontrol("yazi B kapisi iyi", lambda: C.yazisiz(f, bt, ref=ref), False)
    m = f.copy(); m[900:930, 400:700] = (20, 40, 200)                  # bandin altinda mavi/gumus kalinti (R, G <= 60)
    kontrol("yazi B kalintisi", lambda: C.yazisiz(m, bt, ref=ref), True)
    k = f.copy(); k[900:940, 300:500] = (210, 170, 70)       # verilen bandin altinda yazi
    kontrol("yazi bant disinda (alt)", lambda: C.yazisiz(k, (812, 868)), True)
    bos = np.full((960, 1280, 3), (2, 6, 30), np.uint8)
    kontrol("yazi yok", lambda: C.yazi_bandi(bos), True)
    u = bos.copy(); u[560:900, 300:900] = (200, 160, 60)
    kontrol("yazi bandi cok yuksek", lambda: C.yazi_bandi(u), True)
    y = bos.copy(); y[570:610, 300:900] = (200, 160, 60)
    kontrol("yazi bandi cok yukarida", lambda: C.yazi_bandi(y), True)


ZEMIN = (8, 14, 50)        # test posterinin lacivert zemini (siyah degil: gecis rengi hatasi ayirt edilir; yazi kapisi <= 60)
ALTIN = (220, 170, 60)
HALE = (100, 80, 45)       # soluk altin kenar: R-B 55, max 100 (> 60): kismi buzlulasma burada sicak kalir


def _poster(yol, hareket, ses=True, n=60, parcacik=ALTIN, hale=HALE, yazi=ALTIN, kenar=(75, 62, 25)):
    """320x240 30 fps; lacivert zemin, hareketli altin parcacik, bantta altin burc yazisi, istenirse ses izi"""
    import subprocess
    cmd = [C._ffmpeg(), "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "320x240", "-r", "30", "-i", "-"]
    if ses:
        cmd += ["-f", "lavfi", "-i", "sine=frequency=440:duration=2", "-c:a", "aac", "-shortest"]
    cmd += ["-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "12", str(yol)]
    pr = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    for i in range(n):
        f = np.zeros((240, 320, 3), np.uint8); f[:] = ZEMIN
        x = 40 + (i * 4) % 200 if hareket else 50
        f[56:104, x - 4:x + 28] = hale; f[60:100, x:x + 24] = parcacik    # parcacik + soluk sicak hale (buzlu kapisi icin)
        f[180:196, 88:242] = kenar                                        # yazi yumusak kenari (60-80)
        f[182:194, 90:150] = yazi; f[182:194, 180:240] = yazi           # burc adi yazisi (0,76 h: sabit 0,835 bandinin ustunde)
        pr.stdin.write(f.tobytes())
    pr.stdin.close()
    if pr.wait():
        raise RuntimeError("test posteri yazilamadi")


def _sahne(yol, renk):
    y, x = np.mgrid[0:600, 0:800]; a = np.zeros((600, 800, 3), np.float32); a[:] = renk
    a *= (0.6 + 0.4 * x / 800)[..., None]; a[(x % 16 < 2) | (y % 16 < 2)] = 255      # izgara: yakinlasma olculur
    Image.fromarray(a.astype(np.uint8)).save(yol, quality=95)


def _kareler(yol):
    import cv2
    v = cv2.VideoCapture(str(yol)); fr = []
    while True:
        ok, f = v.read()
        if not ok:
            break
        fr.append(cv2.cvtColor(f, cv2.COLOR_BGR2RGB).astype(np.float32))
    v.release(); return fr


def _beklenen_urun(sahne, z):
    sc = Image.open(sahne).convert("RGB"); W, H = sc.size; cw, ch = W / z, H / z
    return np.asarray(sc.resize((320, 240), Image.LANCZOS, box=((W - cw) / 2, (H - ch) / 2, (W + cw) / 2, (H + ch) / 2))).astype(np.float32)


def _ses_var(yol):
    import subprocess
    return "Audio:" in subprocess.run([C._ffmpeg(), "-hide_banner", "-i", str(yol)], capture_output=True, text=True).stderr


def t_video(tmp):
    import json
    td = tmp / "vt"; td.mkdir()
    _sahne(td / "cam_g5_yakin.jpg", (200, 40, 40)); _sahne(td / "std_g4_hediye.jpg", (40, 200, 40))
    p1, p2 = tmp / "p1.mp4", tmp / "p2.mp4"; _poster(p1, True); _poster(p2, False)
    out = tmp / "vo"
    kontrol("video iyi (cam + std)", lambda: C.videolar(p1, "T_T", td, out), False)
    ng, nu = round(C.GECIS * 30), round(C.URUN_SN * 30); i0 = 60 - ng; n_bek = 60 + nu - ng
    V = {u: _kareler(out / f"{u}_T_T_VIDEO.mp4") for u in ("CAM", "STD")} if (out / "STD_T_T_VIDEO.mp4").exists() else {}

    def olc(ad, fn):
        def g():
            if not V:
                raise SystemExit("DUR(test): video yok")
            fn()
        kontrol(ad, g, False)

    def kare_sayisi():
        for u, fr in V.items():
            if len(fr) != n_bek:
                raise SystemExit(f"DUR(test): {u} kare {len(fr)} != {n_bek}")
            if _ses_var(out / f"{u}_T_T_VIDEO.mp4"):
                raise SystemExit(f"DUR(test): {u} ses izi var")
    olc("video kare sayisi ve sessiz", kare_sayisi)

    def yazi():
        for u, fr in V.items():
            m = max(float(f[170:].max()) for f in fr[:i0])
            if m > 70:
                raise SystemExit(f"DUR(test): {u} videoda yazi bandi temizlenmedi (max {m})")
    olc("video yazisiz", yazi)

    def ton():
        c = V["CAM"][10][62:98]; s = V["STD"][10][62:98]
        pc = c[c.max(axis=2) > 120]; ps = s[s.max(axis=2) > 120]
        if not len(pc) or not len(ps):
            raise SystemExit("DUR(test): parcacik bulunamadi")
        rb_c = float(np.median(pc[:, 0] - pc[:, 2])); rb_s = float(np.median(ps[:, 0] - ps[:, 2]))
        if rb_c > 15 or rb_s < 100:
            raise SystemExit(f"DUR(test): ton yanlis cam R-B {rb_c} (buzlu <= 15), std R-B {rb_s} (altin >= 100)")
        a = np.stack(V["CAM"][:i0]).reshape(-1, 3); a = a[a.max(axis=1) > 60]           # soluk ve kenar pikseller dahil
        p = float(np.percentile(a[:, 0] - a[:, 2], 99.9))
        if p > C.CAM_RB_P999:
            raise SystemExit(f"DUR(test): cam videosunda sicak (altin) kalinti R-B p99.9 {p:.1f} > {C.CAM_RB_P999}")
    olc("video ton cam buzlu, std altin", ton)

    def gecis():
        for u, fr in V.items():
            for j in range(ng // 2):                               # ilk yari: yalniz poster -> zemin (sahne gorunmez, cift goruntu yok)
                bos = fr[i0 + j][120:195, 10:310]                  # posterin bos zemin bolgesi (parcacik 60-100, yazi 200+)
                dj = float(np.abs(bos - ZEMIN).mean(axis=(0, 1)).max())
                if dj > 6:
                    raise SystemExit(f"DUR(test): {u} gecis ilk yarisinda sahne gorunuyor (kare {i0 + j}, fark {dj:.1f})")
            f = fr[i0 + ng // 2]; d = float(np.abs(f.reshape(-1, 3).mean(axis=0) - ZEMIN).max())
            if d > 4 or f.std(axis=(0, 1)).max() > 5:
                raise SystemExit(f"DUR(test): {u} gecis ortasi poster zemini degil (renk farki {d:.1f}, std {f.std(axis=(0, 1)).max():.1f})")
    olc("video gecis poster zemini", gecis)

    def sahne_zoom():
        for u, sh in (("CAM", "cam_g5_yakin.jpg"), ("STD", "std_g4_hediye.jpg")):
            fr = V[u]
            for k, z in ((60, 1 + C.ZOOM * ng / (nu - 1)), (n_bek - 1, 1 + C.ZOOM)):
                d = float(np.abs(fr[k] - _beklenen_urun(td / sh, z)).mean())
                d0 = float(np.abs(fr[k] - _beklenen_urun(td / sh, 1.0)).mean())      # izgara: eslesme ~12, 0,3 % kayma >= 20
                if d > 16 or d0 < d + 20:
                    raise SystemExit(f"DUR(test): {u} kare {k} sahne/yakinlasma farkli (fark {d:.1f}, zoomsuz {d0:.1f})")
    olc("video sahne ve yakinlasma", sahne_zoom)

    def jsn():
        for u, sh, tn in (("CAM", "cam_g5_yakin.jpg", "buzlu"), ("STD", "std_g4_hediye.jpg", "altin")):
            jy = out / f"{u}_T_T_VIDEO.json"
            if not jy.exists():
                raise SystemExit(f"DUR(test): {u} video json yazilmadi")
            j = json.loads(jy.read_text(encoding="utf-8"))
            bek = dict(boyut=[320, 240], kare=n_bek, ses_izi=False, poster_kare=60, ton=tn, sahne=sh)
            fark = {k: (j.get(k), v) for k, v in bek.items() if j.get(k) != v}
            if fark or np.abs(np.array(j.get("gecis_rengi", [0, 0, 0])) - ZEMIN).max() > 4:
                raise SystemExit(f"DUR(test): {u} json {fark} {j.get('gecis_rengi')}")
    olc("video json", jsn)
    kontrol("video duragan baslangic", lambda: C.videolar(p2, "T_D", td, tmp / "vd"), True)
    kontrol("video poster yok", lambda: C.videolar(tmp / "yok.mp4", "T_Y", td, tmp / "vy"), True)
    sessiz = tmp / "sessiz.mp4"; _poster(sessiz, True, ses=False)
    kontrol("video kapisi iyi", lambda: C.video_kapisi(sessiz, 320, 240, 60, 30.0), False)
    kontrol("video kapisi ses", lambda: C.video_kapisi(p1, 320, 240, 60, 30.0), True)
    sessiz2 = tmp / "sessiz2.mp4"; _poster(sessiz2, True, ses=False)
    kontrol("video kapisi sure", lambda: C.video_kapisi(sessiz2, 320, 240, 70, 30.0), True)
    sessiz3 = tmp / "sessiz3.mp4"; _poster(sessiz3, True, ses=False)
    kontrol("video kapisi boyut", lambda: C.video_kapisi(sessiz3, 640, 480, 60, 30.0), True)
    sessiz4 = tmp / "sessiz4.mp4"; _poster(sessiz4, False, ses=False)
    kontrol("video kapisi hareket", lambda: C.video_kapisi(sessiz4, 320, 240, 60, 30.0), True)
    notr = tmp / "notr.mp4"; _poster(notr, True, ses=False, parcacik=(200, 200, 200), hale=(90, 90, 90), yazi=(200, 200, 200), kenar=(70, 70, 70))
    kontrol("video kapisi cam ton notr", lambda: C.video_kapisi(notr, 320, 240, 60, 30.0, n_poster=60), False)
    sicak = tmp / "sicak.mp4"; _poster(sicak, True, ses=False)
    kontrol("video kapisi cam ton altin", lambda: C.video_kapisi(sicak, 320, 240, 60, 30.0, n_poster=60), True)
    soluk = tmp / "soluk.mp4"; _poster(soluk, True, ses=False, parcacik=(200, 200, 200), yazi=(200, 200, 200), kenar=(70, 70, 70))   # yalniz soluk hale sicak
    kontrol("video kapisi cam ton soluk kenar", lambda: C.video_kapisi(soluk, 320, 240, 60, 30.0, n_poster=60), True)
    kontrol("video ton bilinmeyen", lambda: C.video_yaz([np.zeros((240, 320, 3), np.uint8)] * 30, 30.0, td / "cam_g5_yakin.jpg",
                                                         tmp / "x.mp4", "gumus"), True)


def _g5_sentetik():
    """3000x2250: bos sahne (duvar 230, akrilik/duvar 180) + lacivert panel; sag kenar x = 2325.75 - 0.0626 y. Gurultulu: girdi ve bos
    sahne bagimsiz gurultu tasir (sigma 3), dikdortgen disina tasan yazim farkedilir."""
    r = np.random.default_rng(5)
    bos = np.full((2250, 3000, 3), 180, np.float32); bos[:88] = 230; bos += r.normal(0, 3, bos.shape).astype(np.float32)
    a = np.full((2250, 3000, 3), 180, np.float32); a[:88] = 230; a += r.normal(0, 3, a.shape).astype(np.float32)
    y = np.arange(2250)[:, None]; x = np.arange(3000)[None, :]
    e = 2325.75 - 0.0626 * y
    pan = (x >= 1500) & (x < e) & (y >= 120) & (y < 2100)
    a[pan] = np.float32((10, 20, 60)) + r.normal(0, 3, (int(pan.sum()), 3)).astype(np.float32)
    a[95:101, 1600:2140:3] = 150                                                  # ust kenar koyu noktali cizgi
    return a, bos, e[:, 0]


def t_g5(tmp):
    a, bos, e = _g5_sentetik()
    b = a.copy()
    for yy in range(1400, 1560):                                                  # sag kenar basamagi (+8 px)
        b[yy, int(e[yy]) + 1:int(e[yy]) + 9] = (10, 20, 60)

    def iyi():
        o, p = C.g5_rotus(b, bos)
        if abs(p[0] + 0.0626) > 0.002:
            raise SystemExit(f"DUR(test): kenar egimi {p}")
        for yy in (1450, 1500, 1550):
            xe = int(e[yy])
            if np.abs(o[yy, xe + 4] - bos[yy, xe + 4]).max() > 0.01 or np.abs(o[yy, xe - 4] - (10, 20, 60)).max() > 12:
                raise SystemExit(f"DUR(test): basamak kalkmadi y{yy} {o[yy, xe + 4]} {o[yy, xe - 4]}")
        duvar = np.median(b[60:85, 1600], axis=0)
        if np.abs(o[97, 1600] - (duvar - (duvar - b[97, 1600]) * 0.25)).max() > 0.5:
            raise SystemExit(f"DUR(test): ust cizgi soluklasmadi {o[97, 1600]}")
        dis = np.ones(b.shape[:2], bool); dis[90:150, 1580:2160] = False; dis[1200:1760, 2150:2320] = False
        if not np.array_equal(o[dis], b[dis]):
            raise SystemExit("DUR(test): rotus dikdortgen disini degistirdi")
    kontrol("g5 rotus iyi", iyi, False)
    kontrol("g5 boyut yanlis", lambda: C.g5_rotus(b[:2000], bos[:2000]), True)
    c = b.copy()
    for yy in range(1760, 1810):                                                  # alt referans kenar kayik: dogru degil
        c[yy, int(e[yy]) + 1:int(e[yy]) + 12] = (10, 20, 60)
    kontrol("g5 kenar beklenen yerde degil", lambda: C.g5_rotus(c, bos), True)
    d = b.copy()
    for yy in range(1150, 1200, 10):                                              # ust referans satirlarindan biri bozuk: dogru degil
        d[yy, int(e[yy]) + 1:int(e[yy]) + 12] = (10, 20, 60)
    kontrol("g5 kenar dogru degil", lambda: C.g5_rotus(d, bos), True)
    yb = tmp / "bos.png"; Image.fromarray(bos.astype(np.uint8)).save(yb)
    yg = tmp / "g5.jpg"; Image.fromarray(b.astype(np.uint8)).save(yg)
    kontrol("g5 bos sahne sha", lambda: C.g5_dosya(yg, yb, tmp / "g5o.jpg"), True)


def t_kart(tmp):
    import hashlib
    import json
    if not features.check("raqm"):
        print("ATLANDI kart (raqm yok; CI'da kosar)"); return
    td = tmp / "td"; td.mkdir()
    m = Image.new("L", (1425, 2250), 255); m.paste(0, (300, 300, 1100, 1100)); m.save(td / "tasarim_cam_1425x2250.png")
    Image.new("RGBA", (1200, 1800), (10, 20, 90, 255)).save(td / "tasarim_standee_1200x1800.png")

    def dogrula(cift, a, b, k):
        C.kartlar(cift, a, b, td, k)
        ad = [f"{u}_{cift}_{n}.jpg" for u in ("CAM", "STD") for n in ("03_KISISEL", "06_OLCU")]
        oz = json.loads((k / f"KART_OZET_CAMSTD_{cift}.json").read_text(encoding="utf-8"))
        if sorted(oz) != sorted(ad):
            raise SystemExit(f"DUR(test): OZET anahtarlari {sorted(oz)}")
        hs = {hashlib.sha256((k / d).read_bytes()).hexdigest() for d in ad}
        if len(hs) != 4:
            raise SystemExit("DUR(test): 4 kart birbirinden farkli degil")
        for d in ad:
            if not oz[d].get("satirlar"):
                raise SystemExit(f"DUR(test): {d} satirlar yok")
            if "06_OLCU" in d and len(oz[d].get("panel_dortgeni") or []) != 4:
                raise SystemExit(f"DUR(test): {d} panel dortgeni yok")
        for u in ("CAM", "STD"):
            sat = oz[f"{u}_{cift}_03_KISISEL.jpg"]["satirlar"]
            bek = [f"Name Under {a} (Left)", f"Name Under {b} (Right)"] if a == b else [f"Name Under {a}", f"Name Under {b}"]
            if not all(x in sat for x in bek) or (a != b and any("(Left)" in x or "(Right)" in x for x in sat)):
                raise SystemExit(f"DUR(test): {u} isim etiketleri {bek} yok: {sat}")
            im = np.asarray(Image.open(k / f"{u}_{cift}_06_OLCU.jpg").convert("RGB")).astype(int)
            lac = float((np.abs(im - (10, 20, 90)).max(axis=2) <= 14).mean())     # standee tasarimi lacivert; camda tasarim lacivert yok
            if (u == "STD" and lac < 0.03) or (u == "CAM" and lac > 0.005):
                raise SystemExit(f"DUR(test): {u} olcu karti urun gorseli yanlis (lacivert orani {lac:.4f})")
            if u == "CAM":                                                   # Serdar 11 Ara: cam 03 ve 06 urun paneli Midnight Blue
                for n in ("03_KISISEL", "06_OLCU"):
                    c = np.asarray(Image.open(k / f"CAM_{cift}_{n}.jpg").convert("RGB")).astype(int)
                    mb = float(((c[..., 2] <= 75) & (c[..., 2] >= c[..., 0] + 8) & (c[..., 2] >= c[..., 1] + 5)).mean())
                    if mb < 0.05:                                    # olcum (Actions 48738451613): lacivert 0,097; krem kartta 0
                        raise SystemExit(f"DUR(test): CAM {n} lacivert panel yok (oran {mb:.3f})")
                kon = oz[f"CAM_{cift}_03_KISISEL.jpg"].get("kontrast") or {}
                if not (kon.get("kazima", 0) >= C.KONTRAST_MIN["kazima"] and kon.get("kenar", 0) >= C.KONTRAST_MIN["kenar"]):
                    raise SystemExit(f"DUR(test): CAM kontrast ozette yok ya da dusuk {kon}")
            olcu = " ".join(" ".join(oz[f"{u}_{cift}_06_OLCU.jpg"]["satirlar"]).split())     # kart satirlari sarilabilir
            if ("frosted white laser engraving" if u == "CAM" else "cast acrylic with UV printing") not in olcu:
                raise SystemExit(f"DUR(test): {u} olcu karti malzeme satiri yok: {olcu[:120]}")
    kontrol("kart iyi", lambda: dogrula("CANCER_LIBRA", "Cancer", "Libra", tmp / "k"), False)
    kontrol("kart ayni burc", lambda: dogrula("CANCER_CANCER", "Cancer", "Cancer", tmp / "k"), False)
    eski = C.KISISEL_NOT; C.KISISEL_NOT = "Both names are required."
    try:
        kontrol("kart yasak nokta", lambda: C.kartlar("CANCER_LIBRA", "Cancer", "Libra", td, tmp / "k2"), True)
    finally:
        C.KISISEL_NOT = eski


if __name__ == "__main__":
    tmp = Path(tempfile.mkdtemp())
    try:
        t_metin(); t_printify(tmp); t_panel(tmp); t_cam(tmp); t_buzlu(); t_yazi(); t_yazi_kor_bant(); t_video(tmp); t_g5(tmp); t_kart(tmp)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    print(f"{sum(SONUC)}/{len(SONUC)} PASS")
    sys.exit(0 if all(SONUC) else 1)
