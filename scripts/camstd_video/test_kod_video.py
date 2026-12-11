#!/usr/bin/env python3
"""kod_video.py testleri: bilinen PASS + bilinen FAIL. Ag kapali (dis cagri yok). Girdiler sentetik (depoya gorsel girmez).
KOD_VIDEO_MODUL verilirse o dosya yuklenir (mutasyon_kod_video.py). Cikis 1 = en az bir FAIL."""
import importlib.util
import json
import os
import socket
import sys
import tempfile
from pathlib import Path

import cv2
import numpy as np


def _ag_yok(*a, **k):
    raise RuntimeError("TEST AGI KAPALI")


socket.socket = _ag_yok
socket.create_connection = _ag_yok

D = Path(__file__).resolve().parent
_yol = Path(os.environ.get("KOD_VIDEO_MODUL") or D / "kod_video.py")
_sp = importlib.util.spec_from_file_location("kod_video", _yol)
K = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(K)

SONUC = []


def k(ad, kosul, ayr=""):
    SONUC.append(bool(kosul))
    print(("PASS " if kosul else "FAIL ") + ad + ("" if kosul else f" | {str(ayr)[:300]}"))


def dur(f):
    try:
        f()
    except SystemExit as e:
        return str(e)
    return None


QUAD = [[1042, 291], [1956, 286], [1946, 1659], [1062, 1766]]      # studyo sahnesi olcumu (11 Ara), sahne 3000x2250


def tasarim_yaz(yol, urun="cam", sembol=(560, 520, 860, 1100), cember=True, isaret=True, bos=False):
    """Sentetik tasarim. sembol: (x0, y0, x1, y1) cam olceginde (1425x2250); standee icin orantilanir. Sembol = kalin dikdortgen
    cerceve + ortada kalin dikey cubuk (iki parca). Beklenen kutu = sembol (cizgi kalinligi dahil)."""
    w, h = K.TASARIM[urun]["boyut"]; f = w / 1425
    ink, zem = (0, 255) if urun == "cam" else (220, 10)
    g = np.full((h, w), zem, np.uint8)
    x0, y0, x1, y1 = (int(round(v * f)) for v in sembol); t = max(12, int(round(28 * f)))
    if not bos:
        cv2.rectangle(g, (x0 + t // 2, y0 + t // 2), (x1 - t // 2 - 1, y1 - t // 2 - 1), ink, t)
        cv2.rectangle(g, ((x0 + x1) // 2 - t // 2, y0 + 3 * t), ((x0 + x1) // 2 + t // 2, y1 - 3 * t), ink, -1)
    if cember:
        cv2.circle(g, (w // 2, int(h * 0.40)), int(w * 0.40), ink, max(2, int(3 * f)))
    if isaret:
        for cx in (int(w * 0.3), int(w * 0.7)):
            cv2.rectangle(g, (cx - int(40 * f), int(h * 0.64)), (cx + int(40 * f), int(h * 0.68)), ink, -1)
        cv2.rectangle(g, (int(w * 0.2), int(h * 0.72)), (int(w * 0.8), int(h * 0.74)), ink, -1)
    if urun == "standee":
        a = np.full((h, w), 255, np.uint8); a[:30] = 0                # seffaf kenar
        g[100:400, 100:400] = 255; a[100:400, 100:400] = 0             # seffaf alanin altinda parlak RGB: alfa ile yok sayilmali
        cv2.imwrite(str(yol), cv2.merge([g, g, g, a]))
    else:
        cv2.imwrite(str(yol), g)
    return (x0, y0, x1, y1)


def sahne_yaz(yol, w=3000, h=2250):
    y, x = np.mgrid[0:h, 0:w]
    im = np.stack([(x * 255 // w), (y * 255 // h), ((x + y) * 127 // (w + h)) + 60], -1).astype(np.uint8)
    for i in range(0, w, 97):
        cv2.line(im, (i, 0), (i, h), (255, 255, 255), 2)                # dokulu (hareket olculebilsin)
    cv2.imwrite(str(yol), im)


def geo_yaz(yol, q=QUAD, ic=True):
    d = {"tasarim_dortgeni_TL_TR_BR_BL": q}
    json.dump({"studyo": d} if ic else d, open(yol, "w"))


def homografi(src, dst):
    """Bagimsiz DLT (cv2 kullanmaz)."""
    A = []
    for (x, y), (u, v) in zip(src, dst):
        A += [[-x, -y, -1, 0, 0, 0, u * x, u * y, u], [0, 0, 0, -x, -y, -1, v * x, v * y, v]]
    return np.linalg.svd(np.array(A, float))[2][-1].reshape(3, 3)


def yavasla(w0, h0, hedef, bas, uz, taban, r=12):
    """Onayli egride kare bas'tan itibaren olcek adimi r karelik kosinus rampayla tabana (kare basi olcek artisi) iner, uz kare orada
    kalir, r karede eski hizina doner (ortada yavaslayip yeniden hizlanma). Diger adimlar toplam log olcek log(Z1) kalacak sekilde
    olceklenir (son kare ayni); merkez yolu kareler() gibi e = log z / log Z1 ile. Bagimsiz inceleme (11 Ara) bulgusu: 23-31 kare
    %0.046-0.05 adim eski kapilarin hepsinden geciyordu."""
    z = np.array([k_[0] for k_ in K.kareler(w0, h0, hedef)]); s = np.diff(np.log(z))
    rp = 0.5 - 0.5 * np.cos(np.pi * np.arange(1, r + 1) / (r + 1))
    ww = np.zeros(len(s)); ww[bas:bas + 2 * r + uz] = np.concatenate([rp, np.ones(uz), rp[::-1]]); L = np.log1p(taban)
    s2 = (np.log(K.Z1) - (ww * L).sum()) / (s * (1 - ww)).sum() * s * (1 - ww) + L * ww
    e = np.concatenate([[0], np.cumsum(s2)]) / np.log(K.Z1)
    return [(float(np.exp(np.log(K.Z1) * x)), w0 / 2 + (hedef[0] - w0 / 2) * x, h0 / 2 + (hedef[1] - h0 / 2) * x) for x in e]


def main():
    t = Path(tempfile.mkdtemp())
    sahne_yaz(t / "sahne.jpg"); geo_yaz(t / "geo.json")

    # --- A sembol bulma (bilinen PASS)
    bek = tasarim_yaz(t / "cam.png")
    (mx, my), b = K.sembol_kutu(K.tasarim_oku(t / "cam.png", "cam"))
    k("A1 cam: sembol kutusu cizilen kutu (+-1 px); ince cember ve alttaki isaretler disarida",
      all(abs(p - q) <= 1 for p, q in zip(b, bek)) and abs(mx - (bek[0] + bek[2]) / 2) <= 1, (b, bek))
    bek_s = tasarim_yaz(t / "std.png", "standee")
    (sx, sy), bs = K.sembol_kutu(K.tasarim_oku(t / "std.png", "standee"))
    k("A2 standee (RGBA, acik murekkep koyu zemin): sembol kutusu +-1 px", all(abs(p - q) <= 1 for p, q in zip(bs, bek_s)), (bs, bek_s))
    tasarim_yaz(t / "cam_yuksek.png", sembol=(560, 300, 860, 1260))    # alt 1260/2250 = 0.560 (olculen en kotu 0.564 alti)
    (_, _), b2 = K.sembol_kutu(K.tasarim_oku(t / "cam_yuksek.png", "cam"))
    k("A3 uzun sembol (alt 0.560) kesilmez", abs(b2[3] - 1260) <= 1, b2)

    # --- B bilinen FAIL: tasarim
    tasarim_yaz(t / "bos.png", bos=True)
    m = dur(lambda: K.sembol_kutu(K.tasarim_oku(t / "bos.png", "cam")))
    k("B1 FAIL sembolsuz tasarim -> DUR", m and "sembol bulunamadi" in m, m)
    tasarim_yaz(t / "sinir.png", sembol=(560, 500, 860, 1340))           # alt 0.596: sinir bandinda
    m = dur(lambda: K.sembol_kutu(K.tasarim_oku(t / "sinir.png", "cam")))
    k("B2 FAIL sembol sinir bandina iniyor -> DUR (kesik sembol yok)", m and "sinir bandinda" in m, m)
    m = dur(lambda: K.tasarim_oku(t / "std.png", "cam"))
    k("B3 FAIL yanlis urun boyutu (standee tasarimi cam diye) -> DUR", m and "tasarimi" in m, m)
    json.dump({"a": {}}, open(t / "geo_bos.json", "w"))
    m = dur(lambda: K.dortgen_oku(t / "geo_bos.json"))
    k("B4 FAIL geo.json'da dortgen yok -> DUR", m and "tasarim_dortgeni" in m, m)
    geo_yaz(t / "geo_ust.json", ic=False)
    k("B5 geo.json ust duzey ve alt sozluk ikisi de okunur", np.allclose(K.dortgen_oku(t / "geo_ust.json"), K.dortgen_oku(t / "geo.json")))
    TL, TR, BR, BL = QUAD
    for ad, qq, bek_m in [("B6 FAIL ters kose sirasi (BL-BR-TR-TL)", [BL, BR, TR, TL], "saat yonunde"),
                          ("B7 FAIL ayna sira (TL-BL-BR-TR, saat yonu tersi)", [TL, BL, BR, TR], "saat yonunde"),
                          ("B8 FAIL kaydirilmis sira (TR-BR-BL-TL, TL sol ustte degil)", [TR, BR, BL, TL], "TL sol ustte"),
                          ("B9 FAIL capraz (kelebek) dortgen TL-TR-BL-BR", [TL, TR, BL, BR], "disbukey"),
                          ("B10 FAIL ters sira (BR-BL-TL-TR, 180 derece)", [BR, BL, TL, TR], "TL sol ustte")]:
        geo_yaz(t / "geo_ters.json", qq)
        m = dur(lambda: K.dortgen_oku(t / "geo_ters.json"))
        k(ad + " -> DUR", m and bek_m in m, m)
    geo_yaz(t / "geo_ters.json", [BL, BR, TR, TL])
    m = dur(lambda: K.uret("cam", t / "sahne.jpg", t / "geo_ters.json", t / "cam.png", t / "out_ters", "TERS"))
    k("B11 FAIL ters kose uretimde DUR, mp4 yok", m and not (t / "out_ters" / "VIDEO_TERS.mp4").exists(), m)

    # --- C uretim (bilinen PASS) + bagimsiz hedef kontrolu
    o = t / "out"
    R = K.uret("cam", t / "sahne.jpg", t / "geo.json", t / "cam.png", o, "CAM_TEST")
    Hm = homografi([[0, 0], [1425, 0], [1425, 2250], [0, 2250]], QUAD)
    p = Hm @ [(bek[0] + bek[2]) / 2, (bek[1] + bek[3]) / 2, 1]; p = p[:2] / p[2]
    k("C1 PASS: kapi PASS, mp4 180 kare 960x720 (geri okuma)", R["kapi"] == "PASS" and R["mp4_kare"] == 180 and R["mp4_boyut"] == [960, 720]
      and (o / "VIDEO_CAM_TEST.mp4").exists(), R)
    k("C2 hedef = tasarim sembol merkezi, bagimsiz homografiyle (+-1.5 px)", np.hypot(*(np.array(R["hedef_sahne"]) - p)) <= 1.5,
      (R["hedef_sahne"], p))
    import imageio_ffmpeg
    r = imageio_ffmpeg.read_frames(str(o / "VIDEO_CAM_TEST.mp4")); meta = next(r)
    F = [np.frombuffer(x, np.uint8).reshape(720, 960, 3).astype(np.int16) for x in r]
    fark = [np.abs(F[i + 1] - F[i]).mean() for i in range(len(F) - 1)]
    k("C3 videoda 1. karede hareket, hicbir ardisik karede durma (ortalama piksel farki > 0.05)", fark[0] > 0.05 and min(fark) > 0.05,
      (fark[0], min(fark)))
    son = cv2.imread(str(o / "CAM_TEST_kare_179_son.png"))
    Ms, _ = K.matris(3000, *K.kareler(3000, 2250, R["hedef_sahne"])[-1])
    k("C4 son karede sembol merkezi kadraj merkezinde (+-2 px)", np.hypot(*(Ms @ [*R["hedef_sahne"], 1] - [480, 360])) <= 2 and son.shape == (720, 960, 3))
    js = json.load(open(o / "VIDEO_CAM_TEST.json"))
    k("C5 olcum json'u yazildi (kapi, hedef, pay)", js["kapi"] == "PASS" and "son_pay" in js and js["hata"] == [], js)
    Rs = K.uret("standee", t / "sahne.jpg", t / "geo.json", t / "std.png", o, "STD_TEST")
    k("C6 standee uretimi PASS", Rs["kapi"] == "PASS" and (o / "VIDEO_STD_TEST.mp4").exists(), Rs["hata"])
    k("C7 CLI PASS -> cikis 0", K.main(["--urun", "cam", "--sahne", str(t / "sahne.jpg"), "--geo", str(t / "geo.json"), "--tasarim",
                                        str(t / "cam.png"), "--cikti", str(o), "--ad", "CLI"]) == 0)

    # --- D bilinen FAIL: sahne / kapilar (mp4 yazilmaz)
    sahne_yaz(t / "s_genis.jpg", 3000, 2000)
    R = K.uret("cam", t / "s_genis.jpg", t / "geo.json", t / "cam.png", o, "GENIS")
    k("D1 FAIL sahne 4:3 degil -> FAIL, mp4 yok", R["kapi"] == "FAIL" and any("4:3" in x for x in R["hata"]) and not (o / "VIDEO_GENIS.mp4").exists(), R["hata"])
    sahne_yaz(t / "s_dar.jpg", 2000, 1500)
    R = K.uret("cam", t / "s_dar.jpg", t / "geo.json", t / "cam.png", o, "DAR")
    k("D2 FAIL sahne dar (son kirpim < 960, buyutme) -> FAIL", R["kapi"] == "FAIL" and any("buyutme" in x for x in R["hata"]), R["hata"])
    geo_yaz(t / "geo_dis.json", [[1042, 291], [3100, 286], [1946, 1659], [1062, 1766]])
    R = K.uret("cam", t / "sahne.jpg", t / "geo_dis.json", t / "cam.png", o, "DIS")
    k("D3 FAIL dortgen sahne disinda -> FAIL", R["kapi"] == "FAIL" and any("sahne disinda" in x for x in R["hata"]), R["hata"])
    geo_yaz(t / "geo_kenar.json", [[2400, 0], [3000, 0], [3000, 900], [2400, 900]])
    R = K.uret("cam", t / "sahne.jpg", t / "geo_kenar.json", t / "cam.png", o, "KENAR")
    k("D4 FAIL sembol sahne kosesinde -> kadraj sahne disina tasar -> FAIL", R["kapi"] == "FAIL" and any("tasiyor" in x for x in R["hata"]), R["hata"])
    geo_yaz(t / "geo_tam.json", [[0, 0], [3000, 0], [3000, 2250], [0, 2250]])
    R = K.uret("cam", t / "sahne.jpg", t / "geo_tam.json", t / "cam_yuksek.png", o, "BUYUK")
    k("D4b FAIL sembol son kareye sigmiyor (kenara pay < %4) -> FAIL", R["kapi"] == "FAIL" and any("kenara" in x for x in R["hata"]), R["hata"])
    kutu = [[1300, 600], [1700, 600], [1700, 1000], [1300, 1000]]; q = np.float32(QUAD)
    Kd = K.kareler(3000, 2250, (1500, 800)); Kd[100] = Kd[99]
    k("D5 FAIL kamera bir karede duruyor", any("duruyor" in x for x in K.kapilar(3000, 2250, Kd, kutu, q)[0]))
    Kd = K.kareler(3000, 2250, (1500, 800)); Kd[0] = Kd[1]
    k("D6 FAIL 1. karede hareket yok", any("1. karede" in x for x in K.kapilar(3000, 2250, Kd, kutu, q)[0]))
    t_ = np.linspace(0, 1, 180); Kd = [(float(np.exp(np.log(K.Z1) * e)), 1500 + 0 * e, 1125 - 325 * e) for e in t_ ** 2]
    k("D6b FAIL yavas baslangic (ease-in, ilk adim kucuk)", any("yavas baslangic" in x for x in K.kapilar(3000, 2250, Kd, kutu, q)[0]))
    Kd = [(z ** 2, cx, cy) for z, cx, cy in K.kareler(3000, 2250, (1500, 800))]
    k("D7 FAIL cok hizli yakinlasma", any("cok hizli" in x for x in K.kapilar(3000, 2250, Kd, kutu, q)[0]))
    k("D8 FAIL kare sayisi 179", any("kare 179" in x for x in K.kapilar(3000, 2250, K.kareler(3000, 2250, (1500, 800), n=179), kutu, q)[0]))
    k("D9 bilinen PASS ayni kapilarla bos hata", K.kapilar(3000, 2250, K.kareler(3000, 2250, (1500, 800)), kutu, q)[0] == [])
    # onayli egri, en kotu kabul edilebilir hedefler (son karede kadraj sahne kosesine degiyor) ve ORAN_PAY uclari: tum kapilar PASS
    gecen = []
    # 3000x2239 (oran -%0.49) burada yok: dikey kirpim cikti oranindan (2250/z) sahneden yuksek, 1. karede kenar tekrari -> D16b FAIL
    for w0, h0 in [(3000, 2250), (3000, 2261), (4000, 3000), (4000, 3015)]:
        ex, ey = w0 / 2 - w0 / (2 * K.Z1) + 0.4999, h0 / 2 - K.H * w0 / (K.W * K.Z1) / 2 + 0.4999   # tasma siniri 0.5 px (tam 0.5 float yuvarlamasiyla 0.5000001 olur)
        for sx in (-1, 1):
            for sy in (-1, 1):
                hd = (w0 / 2 + sx * ex, h0 / 2 + sy * ey)
                kb = [[hd[0] - 50, hd[1] - 50], [hd[0] + 50, hd[1] - 50], [hd[0] + 50, hd[1] + 50], [hd[0] - 50, hd[1] + 50]]
                qq = np.float32([[0, 0], [w0, 0], [w0, h0], [0, h0]])
                gecen.append((w0, h0, sx, sy, K.kapilar(w0, h0, K.kareler(w0, h0, hd), kb, qq)[0]))
    k("D12 onayli egri en kotu hedeflerde (4 kose x 4 sahne) tum kapilardan gecer", all(not x[-1] for x in gecen), [x for x in gecen if x[-1]])
    # olcek adimi artisi: onayli egride en buyuk ardisik adim farki olculen -2.8067e-05 (adim kesin azalan); 16 en kotu hedef + D9
    olc_ = [K.kapilar(w0, h0, K.kareler(w0, h0, hd), [[0, 0], [1, 0], [1, 1], [0, 1]], np.float32([[0, 0], [w0, 0], [w0, h0], [0, h0]]))[1]
            for w0, h0, hd in [(3000, 2250, (1500, 800)), (2526, 1904, (1263, 952)), (12000, 9000, (6000, 4500))]]
    olc_.append(K.kapilar(3000, 2250, K.kareler(3000, 2250, (1500, 800)), kutu, q)[1])
    k("D21 onayli egride olcek adimi her karede azalir (en buyuk fark <= -2.8e-05, olculen -2.8067e-05)",
      all(-2.81e-05 <= o_["max_olcek_adim_artisi"] <= -2.8e-05 for o_ in olc_), [o_["max_olcek_adim_artisi"] for o_ in olc_])
    for bas, uz, taban in [(60, 27, 4.7e-4), (70, 23, 4.6e-4), (60, 31, 5e-4)]:
        Kd = yavasla(3000, 2250, (1500, 800), bas, uz, taban)
        a_ = [Kd[i + 1][0] / Kd[i][0] - 1 for i in range(179)]
        hk = K.kapilar(3000, 2250, Kd, kutu, q)[0]
        k(f"D22 FAIL ortada yavaslayip yeniden hizlanma ({uz} kare %{taban * 100:.3f}, en az adim {min(a_):.2e} >= OLCEK_ADIM_MIN): yalniz"
          " adim artisi kapisi yakalar", min(a_) >= K.OLCEK_ADIM_MIN and sum(x <= taban * 1.0001 for x in a_) == uz and abs(Kd[-1][0] - K.Z1) < 1e-9
          and len(hk) == 1 and "yeniden hizlaniyor" in hk[0], (min(a_), hk))
    z_ = [K.kareler(3000, 2250, (1500, 800))[0][0]]; a_ = [K.kareler(3000, 2250, (1500, 800))[i + 1][0] / K.kareler(3000, 2250, (1500, 800))[i][0] - 1 for i in range(179)]
    a_[100] = a_[99] + 1e-9                                               # tek karede 1e-9 adim artisi (tolerans 1e-12'nin 1000 kati)
    for x in a_:
        z_.append(z_[-1] * (1 + x))
    Kd = [(z_[i], cx, cy) for i, (_, cx, cy) in enumerate(K.kareler(3000, 2250, (1500, 800)))]
    hk = K.kapilar(3000, 2250, Kd, kutu, q)[0]
    k("D23 FAIL tek karede +1e-9 olcek adimi artisi (tolerans siniri) -> yalniz adim artisi kapisi", len(hk) == 1 and "yeniden hizlaniyor" in hk[0], hk)
    Kd = K.kareler(3000, 2250, (1500, 800))
    for i in range(60, 90):
        Kd[i + 1] = (Kd[i][0] * 1.00002, Kd[i + 1][1], Kd[i + 1][2])   # 1 sn boyunca kare basi %0.002 yakinlasma
    for i in range(91, 180):
        Kd[i] = (Kd[i][0] * Kd[90][0] / K.kareler(3000, 2250, (1500, 800))[90][0], Kd[i][1], Kd[i][2])
    k("D13 FAIL neredeyse durma (1 sn, kare basi %0.002 olcek)", any("neredeyse" in x for x in K.kapilar(3000, 2250, Kd, kutu, q)[0]),
      K.kapilar(3000, 2250, Kd, kutu, q)[0])
    for ad, birim in [("cikti", 3000 / (960 * 1.0)), ("sahne", 1.0)]:
        Kd = K.kareler(3000, 2250, (1500, 1125))
        for j in range(50, 180):
            d = min(j - 49, 10) * 12 * birim * (K.kareler(3000, 2250, (1500, 1125))[50][0] if ad == "sahne" else 1) / (1 if ad == "sahne" else K.kareler(3000, 2250, (1500, 1125))[50][0])
            Kd[j] = (Kd[j][0], Kd[j][1] + d, Kd[j][2])
        hk = K.kapilar(3000, 2250, Kd, kutu, q)[0]
        k(f"D14 FAIL 10 karede 120 {ad} px (sahne: x z50) kaydirma sicramasi", any("kaydirma" in x for x in hk), hk)
    Kd = K.kareler(3000, 2250, (1500, 1125))
    for j in range(50, 180):
        Kd[j] = (Kd[j][0], Kd[j][1] + min(j - 49, 10) * 3 * 3000 / (960 * Kd[49][0]), Kd[j][2])
    hk = K.kapilar(3000, 2250, Kd, kutu, q)[0]
    k("D14b FAIL ani 3 cikti px/kare kaydirma (hiz sinirinin altinda, sicrama) -> kaydirma sicramasi",
      any("sicramasi" in x for x in hk) and not any("cok hizli kaydirma" in x for x in hk), hk)
    Kd = K.kareler(3000, 2250, (1500, 800))
    Kd = [(z, cx + 20 * np.sin(2 * np.pi * 3 * i / 179) * 3000 / (960 * z), cy) for i, (z, cx, cy) in enumerate(Kd)]
    hk = K.kapilar(3000, 2250, Kd, kutu, q)[0]
    k("D20 FAIL +-20 cikti px yana sallanma (3 salinim) -> yon donusu", any("yon donusu" in x for x in hk), hk)
    Kd = K.kareler(3000, 2250, (1500, 1125))
    Kd = [(z, cx + 4.5 * 3000 / (960 * z) * i, cy) for i, (z, cx, cy) in enumerate(Kd)]
    hk = K.kapilar(3000, 2250, Kd, kutu, q)[0]
    k("D15 FAIL surekli hizli kaydirma (+4.5 cikti px/kare eklenir; olculen 4.19-4.46, sicramasiz) -> cok hizli kaydirma", any("cok hizli kaydirma" in x for x in hk), hk)
    hy = 2239 / 2 - 2250 / (2 * K.Z1) + 1.7                              # eski h0/z formulunde icerde, cikti oranina gore 0.4 px+ disarida
    Kd = K.kareler(3000, 2239, (1500, 2239 - hy))
    hk = K.kapilar(3000, 2239, Kd, kutu, q)[0]
    k("D16 FAIL dikey kirpim cikti oranindan (3000x2239, alt kenara tasma)", any("tasiyor" in x for x in hk), hk)
    hk = K.kapilar(3000, 2239, K.kareler(3000, 2239, (1500, 1119.5)), kutu, q)[0]
    k("D16b FAIL sahne 3000x2239 (4:3'ten kisa): 1. karede kirpim 2250 px > 2239 -> tasma", any("tasiyor" in x for x in hk), hk)
    eski = K.mp4_oku; K.mp4_oku = lambda y: (179, (960, 720), 1, 0)
    try:
        R = K.uret("cam", t / "sahne.jpg", t / "geo.json", t / "cam.png", o, "GERI")
    finally:
        K.mp4_oku = eski
    k("D10 FAIL mp4 geri okuma 179 kare -> FAIL, mp4 silinir", R["kapi"] == "FAIL" and not (o / "VIDEO_GERI.mp4").exists(), R["hata"])
    K.mp4_oku = lambda y: (180, (960, 720), 1, 1)
    try:
        R = K.uret("cam", t / "sahne.jpg", t / "geo.json", t / "cam.png", o, "SESLI")
    finally:
        K.mp4_oku = eski
    k("D17 FAIL mp4'te ses akisi -> FAIL, mp4 silinir", R["kapi"] == "FAIL" and any("ses" in x for x in R["hata"])
      and not (o / "VIDEO_SESLI.mp4").exists(), R["hata"])
    def _okunamaz(y):
        raise SystemExit("DUR: test akis listesi okunamadi")
    K.mp4_oku = _okunamaz
    try:
        R = K.uret("cam", t / "sahne.jpg", t / "geo.json", t / "cam.png", o, "AKISSIZ")
    finally:
        K.mp4_oku = eski
    k("D17b FAIL akis listesi okunamaz -> FAIL, mp4 silinir, json yazilir", R["kapi"] == "FAIL" and any("okunamadi" in x for x in R["hata"])
      and not (o / "VIDEO_AKISSIZ.mp4").exists() and (o / "VIDEO_AKISSIZ.json").exists(), R["hata"])
    import imageio_ffmpeg
    import subprocess
    sesli = t / "sesli.mp4"
    subprocess.run([imageio_ffmpeg.get_ffmpeg_exe(), "-v", "error", "-y", "-f", "lavfi", "-i", "color=c=gray:s=320x240:d=1", "-f", "lavfi",
                    "-i", "anullsrc=r=44100:cl=mono", "-t", "1", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest",
                    str(sesli)], check=True)
    k("D18 FAIL gercek sesli mp4: geri okuma ses akisini gorur (1 video, 1 ses)", K.mp4_oku(sesli)[2:] == (1, 1), K.mp4_oku(sesli))
    k("D19 uretilen mp4: 1 video, 0 ses akisi (json)", js.get("mp4_video_akis") == 1 and js.get("mp4_ses_akis") == 0, js)
    k("D11 CLI FAIL -> cikis 1", K.main(["--urun", "cam", "--sahne", str(t / "s_genis.jpg"), "--geo", str(t / "geo.json"), "--tasarim",
                                         str(t / "cam.png"), "--cikti", str(o), "--ad", "CLI2"]) == 1)

    n, p_ = len(SONUC), sum(SONUC)
    print(f"{p_}/{n}")
    return 0 if p_ == n else 1


if __name__ == "__main__":
    try:
        rc = main()
    except BaseException as e:                          # beklenmeyen DUR / istisna: test cokmez, FAIL satiri verir
        k(f"beklenmeyen hata {type(e).__name__}: {e}", False)
        rc = 1
    sys.exit(rc)
