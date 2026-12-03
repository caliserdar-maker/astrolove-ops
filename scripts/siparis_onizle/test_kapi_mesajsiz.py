#!/usr/bin/env python3
"""siparis_kapi (halka_yama) ISIM_DUZEN B mesajsiz kollari testi (3 Ara 2026, inceleme ORTA 2). Ag kapali. GERCEK kod: kapi b ve d'nin
HALKA_DUZELT bloklari dosyadan ayiklanip sentetik P (goruntu), z / K (oge alfalari / konumlari), s (siparis.json) ile calistirilir.
Bilinen PASS: mesajsiz, isim ve mesaj kutularinda altin yok; mesajli, tagline IoU 0.99. Bilinen FAIL: mesajsiz ama mesaj kutusunda altin
(basili mesaj), isim kutusunda altin, mesajli ama tagline IoU 0.9; b: mesajli iken tagline dE 5 FAIL, mesajsizda tagline dE disi.
Kullanim: python test_kapi_mesajsiz.py"""
import os, socket, sys
from pathlib import Path
import numpy as np, cv2


def _ag_yok(*a, **k):
    raise AssertionError("gercek ag acilmaya calisildi")


socket.socket.connect = _ag_yok
socket.create_connection = _ag_yok
KAPI = Path(__file__).resolve().parent / "halka_yama" / "siparis_kapi.py"
HATA = []


def kontrol(ad, kosul, ek=""):
    print(("PASS " if kosul else "FAIL ") + ad + (f" [{ek}]" if ek and not kosul else ""))
    if not kosul:
        HATA.append(ad)


src = KAPI.read_text()
B_BLOK = src[src.index("if os.environ.get('HALKA_DUZELT') == '1':                              # 2 Ara ISIM_DUZEN: isim yerinde altin yok"):src.index("# c)")]
D_BLOK = src[src.index("if os.environ.get('HALKA_DUZELT') == '1':                              # 2 Ara ISIM_DUZEN: isim1 / isim2 IoU"):src.index("# f) & kapisi")]
UST = src[src.index("if os.environ.get('HALKA_DUZELT') == '1':                              # 2 Ara 2026 ISIM_DUZEN (siparis_uret)"):src.index("if os.environ.get('HALKA_DUZELT') == '1':                              # 3 Ara: mesajsiz B'de uretim")]
ESIK = [l for l in UST.splitlines() if "ISIM_YOK_PAY =" in l or "ISIM_YOK_ORAN =" in l]
os.environ["HALKA_DUZELT"] = "1"


def ortam(altin_isim=False, altin_mesaj=False, mesaj="yok", tag_iou=1.0):
    P = np.zeros((2000, 3000, 3), np.int16); P[..., 2] = 60                       # lacivert zemin (R - B < 0)
    al = lambda h, w: np.full((h, w), 255, np.uint8)
    z = {"isim1": al(100, 400), "isim2": al(100, 300), "tagline": al(80, 900), "kucuk1": al(150, 150), "kucuk2": al(150, 150), "sonsuz": al(80, 200)}
    K = {"isim1": (300, 1200), "isim2": (2200, 1200), "tagline": (1000, 1600), "kucuk1": (1100, 900), "kucuk2": (1750, 900), "sonsuz": (1400, 935)}
    for ad in ("kucuk1", "kucuk2", "sonsuz"):                                     # cizilen ogeler altin
        x, y = K[ad]; h, w = z[ad].shape; P[y:y + h, x:x + w] = (212, 175, 55)
    if altin_isim:
        x, y = K["isim1"]; P[y + 20:y + 80, x + 20:x + 380] = (212, 175, 55)
    if altin_mesaj:
        x, y = K["tagline"]; P[y + 10:y + 70, x + 50:x + 850] = (212, 175, 55)
    s = {"isim_duzen": "B", **({"mesaj_satiri": mesaj} if mesaj else {})}
    d = {"isim1": dict(iou=1.0, punto=405), "isim2": dict(iou=1.0, punto=405), "tagline": dict(iou=tag_iou, punto=372)}
    g = dict(np=np, cv2=cv2, os=os, P=P, z=z, K=K, s=s, d=d, DUZEN_="B", sonuc={})
    exec("\n".join(l.strip() for l in ESIK), g)
    return g


def kapi_d(**kw):
    g = ortam(**kw); exec(D_BLOK, g); return g["sonuc"]["d"]


def kapi_b(mesaj, tag_dE):
    g = ortam(mesaj=mesaj); g["dE"] = {"kucuk1": 0.3, "kucuk2": 0.4, "sonsuz": 0.2, "isim1": 30.0, "isim2": 30.0, "tagline": tag_dE, "cember": 0.5}
    exec(B_BLOK, g); return g["sonuc"]["b"]


kontrol("esik satirlari bulundu (ISIM_YOK_PAY, ISIM_YOK_ORAN)", len(ESIK) == 2, str(ESIK))
r = kapi_d()
kontrol("d bilinen PASS: mesajsiz, isim ve mesaj kutusunda altin yok", r["PASS"] is True and r["tagline"]["oran"] == 0.0 and r["mesaj_satiri"] == "yok", str(r))
r = kapi_d(altin_mesaj=True)
kontrol("d bilinen FAIL: mesajsiz ama mesaj kutusunda altin (basili mesaj)", r["PASS"] is False and r["tagline"]["oran"] > 0.5, str(r["tagline"]))
r = kapi_d(altin_isim=True)
kontrol("d bilinen FAIL: isim kutusunda altin", r["PASS"] is False and r["isim1"]["oran"] > 0.01, str(r["isim1"]))
r = kapi_d(mesaj="", tag_iou=0.99)
kontrol("d bilinen PASS: mesajli B, tagline IoU 0.99 (mesaj kutusu olculmez)", r["PASS"] is True and r["tagline"].get("oran") is None, str(r))
r = kapi_d(mesaj="", tag_iou=0.9)
kontrol("d bilinen FAIL: mesajli B, tagline IoU 0.9", r["PASS"] is False, str(r))
r = kapi_b("yok", 5.0)
kontrol("b bilinen PASS: mesajsiz, tagline dE disi (cizilmedi)", r["PASS"] is True and "tagline" not in r["dE00"] and "isim1" not in r["dE00"], str(r))
r = kapi_b("", 5.0)
kontrol("b bilinen FAIL: mesajli, tagline dE 5 > 1", r["PASS"] is False and "tagline" in r["dE00"], str(r))
r = kapi_b("", 0.5)
kontrol("b bilinen PASS: mesajli, tagline dE 0.5", r["PASS"] is True, str(r))
print("kapi_mesajsiz testi: %d FAIL" % len(HATA))
sys.exit(1 if HATA else 0)
