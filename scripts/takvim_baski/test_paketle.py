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
assert (P.EN, P.BOY, P.TASMA, P.TEL, P.KENAR, P.DELIK) == (3375, 2625, 38, 188, 75, 180)
P.EN, P.BOY, P.TASMA, P.TEL, P.KENAR, P.DELIK = 1125, 875, 13, 63, 25, 60      # test 1/3 olcekte (hiz); gercek degerler ustte sabit
yy, xx = np.mgrid[0:P.BOY, 0:P.EN]
r = np.hypot((xx - P.EN / 2) / P.EN, (yy - P.BOY / 2) / P.BOY)[..., None]
ZEMIN = np.clip(np.array([0, 28, 90]) * (1 - 1.1 * r) + np.random.default_rng(1).normal(0, 1, (P.BOY, P.EN, 3)), 0, 255).astype(np.uint8)


def sayfa(i, x=300, y=400, boy=30):
    im = Image.fromarray(ZEMIN)
    ImageDraw.Draw(im).text((x, y), f"SAYFA {i}", fill=(214, 159, 56), font_size=boy)
    return im


def kaydet(d, i, im):
    im.save(Path(d) / P.ad(i), compress_level=1)


def bekle(d, parca):
    h = P.kontrol(d)
    assert len(h) == 1 and parca in h[0], (parca, h)


assert len(P.YUZLER) == 26 and len(set(P.YUZLER)) == 26
with tempfile.TemporaryDirectory() as d:
    for i in range(26):
        kaydet(d, i, sayfa(i))
    assert P.kontrol(d) == [], P.kontrol(d)
    p = P.plan(d, "9000000001")
    assert p["gonderildi"] is False and len(p["adimlar"][0]["dosyalar"]) == 26 and p["adimlar"][3]["istek"] == "SERDAR ONAYI"
    json.dumps(p)
    for bozuk, parca in ((sayfa(3, y=800), "tel"), (sayfa(3, x=16), "tel"), (sayfa(3, x=530, y=42, boy=26), "tel"),
                         (sayfa(1), "ayni sayfa"), (sayfa(3).resize((1100, 850)), "beklenen"), (sayfa(3).convert("RGBA"), "beklenen")):
        kaydet(d, 3, bozuk); bekle(d, parca)
    kaydet(d, 3, sayfa(3))
    kaydet(d, 2, sayfa(2, y=34)); bekle(d, "tel")          # tarih sayfasinda tel ustte
    kaydet(d, 2, sayfa(2))
    os.remove(Path(d) / P.ad(5)); bekle(d, "eksik")
    try:
        P.plan(d, "9000000001")
    except SystemExit:
        pass
    else:
        raise AssertionError("eksik pakette plan durmadi")
    kaydet(d, 5, sayfa(5)); (Path(d) / "27_x.png").write_bytes(b"x"); bekle(d, "fazla")
print("PASS")
