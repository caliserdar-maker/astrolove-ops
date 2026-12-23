#!/usr/bin/env python3
"""Musteri onizlemesi testi (23 Ara 2026): egik altin kenar kucultmede duz kalir, renk ve boy korunur, set onizlemesi kapisi. Tasarim paketi ISTEMEZ, ag YOK."""
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kapi_set as KS  # noqa: E402
import uret as U  # noqa: E402
from kesit_olcum import onizleme_denetle, onizleme_yap as eski_yap  # noqa: E402

HATA = []


def t(ad, ok, ek=""):
    print("ok  " if ok else "FAIL", ad, "" if ok else ek)
    ok or HATA.append(ad)


def egik(en, boy, yol, egim=.3):
    X, Y = np.meshgrid(np.arange(en, dtype=np.float32), np.arange(boy, dtype=np.float32))
    a = np.clip(en * .25 + Y * egim - X, 0, 1)[..., None]
    Image.fromarray(np.uint8(np.round((1 - a) * (250, 245, 232) + a * (200, 140, 35)))).save(yol)


def dalga(yol, boy):
    """egik kenarin satir satir yeri; dogrudan en cok sapma (px). Yalniz kenarin +-8 px'i okunur: zemindeki titresim toplama girmez."""
    g = (232 - np.asarray(Image.open(yol).convert("RGB"), np.float32)[..., 2]) / (232 - 35)
    if g.shape != (boy[1], boy[0]):
        return 99.0
    y = np.arange(200, 1800); m = (boy[0] * .25 + y * .3).astype(int)
    x = np.array([a - 8 + g[b, a - 8:a + 8].sum() for a, b in zip(m, y)])
    return float(np.abs(x - np.polyval(np.polyfit(y, x, 1), y)).max())


with tempfile.TemporaryDirectory() as td:
    td = Path(td)
    for en, boy in ((1500, 2100), (3300, 4200)):                                          # 5x7, 11x14: kucultme tam kat degil
        egik(en, boy, td / "p.png"); h = (round(en * 2000 / boy), 2000)
        U.onizleme_yap(td / "p.png", td / "yeni.jpg"); eski_yap(td / "p.png", td / "eski.jpg")
        d1, d2 = dalga(td / "yeni.jpg", h), dalga(td / "eski.jpg", h)
        t(f"kenar duz ({en}x{boy}): sapma < 0.2 px; bilinen FAIL eski suzgec (BOX)", d1 < .2 <= d2, f"{d1:.3f} {d2:.3f}")
        print(f"     olcum: yeni {d1:.3f}, eski {d2:.3f} px")
        t(f"onizleme denetimden gecer ({en}x{boy})", onizleme_denetle(td / "p.png", td / "yeni.jpg")["musteri_PASS"] is True)
    egik(3300, 4200, td / "q.png", -.1)
    with Image.open(td / "yeni.jpg") as q:
        t("300 dpi, 4:4:4, kroma tablosu tum 1", tuple(round(v) for v in q.info["dpi"]) == (300, 300) and q.layer[1][1:3] == (1, 1) and set(q.quantization[1]) == {1})
    t("bilinen FAIL: baska dosyanin onizlemesi denetimden gecmez", onizleme_denetle(td / "q.png", td / "yeni.jpg")["musteri_PASS"] is False)
    U.set_onizleme([td / "p.png", td / "q.png"], td / "set.jpg")
    t("set onizlemesi kapidan gecer", KS.onizleme([td / "p.png", td / "q.png"], td / "set.jpg")[0] is True, KS.onizleme([td / "p.png", td / "q.png"], td / "set.jpg"))
    t("bilinen FAIL: set onizlemesinde sira ters", KS.onizleme([td / "q.png", td / "p.png"], td / "set.jpg")[0] is False)
print("test_onizleme", "FAIL" if HATA else "PASS")
sys.exit(1 if HATA else 0)
