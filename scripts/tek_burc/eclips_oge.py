"""KOPYA (tek burc posteri, 19 Ara 2026): kaynak U2 yerel, izlenmeyen dosya C:/Users/Serdar/astrolove-deneme/u2/repo/scripts/yildiz/eclips.py
(main'de yok). Yalniz eclips_kaynak() ve eclips_oge() AYNEN alindi (posterdeki ozgun eclips: motor siparis-gpt 6da763a alfa_ogeler.npz
'cember' + cember.json, AT.halka_kalinlastir ile orantili kalinlik). eclips.py'nin geri kalani (yildiz haritasi; gokyuzu / poster / yer
importlari) bu iste kullanilmaz."""
import json
import math
import sys
from pathlib import Path

import cv2
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "ay_takvim"))
import ay_takvim_ornek as AT  # noqa: E402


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
