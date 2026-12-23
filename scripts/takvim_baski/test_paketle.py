#!/usr/bin/env python3
"""paketle testi: ag kapali; bilinen dogru paket + bilinen yanlislar."""
import json
import os
import shutil
import socket
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent))
import paketle as P  # noqa: E402


def _yok(*a, **k):
    raise AssertionError("TEST: ag cagrisi")


socket.socket.connect = socket.create_connection = _yok
assert (P.EN, P.BOY, P.TASMA, P.TEL, P.KENAR, P.DELIK) == (4275, 3525, 38, 188, 75, 180)
P.EN, P.BOY, P.TASMA, P.TEL, P.KENAR, P.DELIK = 1425, 1175, 13, 63, 25, 60      # test 1/3 olcekte (hiz); gercek degerler ustte sabit
P.EN_AZ_ICERIK = 200
AY = "2027-02"
assert P.ad(1, AY) == "02_january__2027-02.png" and P.ad(24, AY) == "25_december_grid__2028-01.png"
yy, xx = np.mgrid[0:P.BOY, 0:P.EN]
r = np.hypot((xx - P.EN / 2) / P.EN, (yy - P.BOY / 2) / P.BOY)[..., None]
ZEMIN = np.clip(np.array([0, 28, 90]) * (1 - 1.1 * r) + np.random.default_rng(1).normal(0, 1, (P.BOY, P.EN, 3)), 0, 255).astype(np.uint8)


def sayfa(i, x=300, y=400, boy=30):
    """Her zaman gecerli orta yazi; x / y / boy verilirse ek (hatali yerdeki) yazi."""
    im = Image.fromarray(ZEMIN)
    c = ImageDraw.Draw(im)
    c.text((300, 400), f"SAYFA {i}", fill=(214, 159, 56), font_size=30)
    if (x, y, boy) != (300, 400, 30):
        c.text((x, y), f"SAYFA {i}", fill=(214, 159, 56), font_size=boy)
    return im


def kaydet(d, i, im):
    im.save(Path(d) / P.ad(i, AY), compress_level=1)


def bekle(d, parca):
    h = P.kontrol(d, AY)
    assert len(h) == 1 and parca in h[0], (parca, h)


assert len(P.YUZLER) == 26 and len(set(P.YUZLER)) == 26
with tempfile.TemporaryDirectory() as d:
    for i in range(26):
        kaydet(d, i, sayfa(i))
    assert P.kontrol(d, AY) == [], P.kontrol(d, AY)
    p = P.plan(d, AY, "9000000001")
    assert p["gonderildi"] is False and len(p["adimlar"][1]["dosyalar"]) == 26 and p["adimlar"][3]["govde"]["send_shipping_notification"] is False
    yer = p["adimlar"][2]["govde"]["print_areas"][0]["placeholders"]
    assert [x["position"] for x in yer] == P.YUZLER and "SERDAR ONAYI" in p["adimlar"][5]["kapi"]
    json.dumps(p)
    assert p["adimlar"][2]["govde"]["print_provider_id"] == 28 and p["adimlar"][3]["govde"]["line_items"][0]["variant_id"] == 109703
    for bozuk, parca in ((sayfa(3, y=1100), "tel"), (sayfa(3, x=16), "tel"), (sayfa(3, x=680, y=42, boy=26), "tel"),
                         (sayfa(1), "ayni sayfa"), (sayfa(3).resize((1400, 1150)), "beklenen"), (sayfa(3).convert("RGBA"), "beklenen")):
        kaydet(d, 3, bozuk); bekle(d, parca)
    kaydet(d, 3, sayfa(3))
    kaydet(d, 2, sayfa(2, y=34)); bekle(d, "tel")          # tarih sayfasinda tel ustte
    kaydet(d, 2, sayfa(2))
    for i, y in ((0, 34), (0, 1100), (25, 34), (25, 1100)):            # kapaklarda iki kenar da korunur
        kaydet(d, i, sayfa(i, y=y)); bekle(d, "tel"); kaydet(d, i, sayfa(i))
    kaydet(d, 7, Image.fromarray(ZEMIN)); bekle(d, "bos sayfa"); kaydet(d, 7, sayfa(7))
    os.remove(Path(d) / P.ad(5, AY)); bekle(d, "eksik")
    try:
        P.plan(d, AY, "9000000001")
    except SystemExit:
        pass
    else:
        raise AssertionError("eksik pakette plan durmadi")
    kaydet(d, 5, sayfa(5)); (Path(d) / "27_x.png").write_bytes(b"x"); bekle(d, "fazla")
print("PASS")
