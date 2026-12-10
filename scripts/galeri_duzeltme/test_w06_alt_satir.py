"""w06_alt_satir.py testleri (ag yok; sentetik kart). Bilinen PASS + bilinen FAIL (k1, k2 komsu, k2 eski satir yok, k3).
Kosu: python scripts/galeri_duzeltme/test_w06_alt_satir.py  (Pillow 11.0.0 + numpy 2.1.3)"""
import socket, sys, tempfile
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

socket.socket = None  # ag kapali
sys.path.insert(0, str(Path(__file__).resolve().parent))
import w06_alt_satir as M  # noqa: E402

ZEMIN = (0xF5, 0xF0, 0xE7)


def kart(eski=True, komsu=False, boyut=(3000, 2250)):
    im = Image.new("RGB", boyut, ZEMIN); d = ImageDraw.Draw(im)
    d.rectangle([600, 400, 2400, 1800], fill=(20, 20, 60))           # ust icerik
    if eski:
        f = ImageFont.truetype(str(M.FONT), 58); f.set_variation_by_axes([400])
        t = "Every color as a print or a digital file"; w = f.getlength(t)
        ink = f.getbbox("Hg"); yy = M.NOT_Y + (58 - (ink[3] - ink[1])) / 2 - ink[1]
        d.text((1500 - w / 2, yy), t, font=f, fill=M.MUREKKEP)
    if komsu:
        d.rectangle([1400, 1950, 1600, 1990], fill=(0, 0, 0))
    return im


def kos(im, metin=M.VARSAYILAN):
    with tempfile.TemporaryDirectory() as td:
        p = Path(td) / "X.jpg"; im.save(p, quality=95)
        try:
            b, r = M.isle(p, metin)
            return "PASS", r
        except SystemExit as e:
            return str(e), None


def main():
    sonuc = []
    s, r = kos(kart()); sonuc.append(("bilinen PASS", s == "PASS" and abs(r["merkez"] - 1500) <= 3))
    s, _ = kos(kart(boyut=(2000, 1500))); sonuc.append(("k1 boyut FAIL", s.startswith("DUR k1")))
    s, _ = kos(kart(komsu=True)); sonuc.append(("k2 komsu FAIL", s.startswith("DUR k2")))
    s, _ = kos(kart(eski=False)); sonuc.append(("k2 eski satir yok FAIL", s.startswith("DUR k2")))
    s, _ = kos(kart(), "Every color as a digital file"); sonuc.append(("k3 yasak FAIL", s.startswith("DUR k3")))
    s, _ = kos(kart(), "Every color printable"); sonuc.append(("k3 printable FAIL", s.startswith("DUR k3")))
    for ad, ok in sonuc:
        print(("PASS " if ok else "FAIL ") + ad)
    return 0 if all(ok for _, ok in sonuc) else 1


if __name__ == "__main__":
    sys.exit(main())
