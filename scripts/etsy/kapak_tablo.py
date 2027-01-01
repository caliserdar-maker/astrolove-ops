#!/usr/bin/env python3
"""Kuru kosudan sonra goz kontrolu icin: her ilanda solda Etsy'deki bugunku kapak, sagda listedeki yeni kapak. Elle yuklenmis kapagin altinda kirmizi ELLE yazar. Etsy istegi yok.
Kullanim: kapak_tablo.py --plan _out/PLAN.json --eski _work/eski --liste _liste --out _out      (bugunku kapagi klasorde olmayan ilanda sol yer bos kalir)"""
import argparse
import json
from pathlib import Path

from PIL import Image, ImageDraw

KUTU, SUTUN, SAYFA = 300, 4, 28       # bir ilan: 2 x 300 px; sayfada 28 ilan


def tablo(plan, eski, liste, out):
    """-> yazilan dosyalar"""
    L, yollar = [x for x in plan["ilanlar"] if Path(liste, f"{x['ilan']}.jpg").is_file()], []
    for s in range(0, len(L), SAYFA):
        P = L[s:s + SAYFA]
        im = Image.new("RGB", (SUTUN * (2 * KUTU + 20), -(-len(P) // SUTUN) * (KUTU + 44)), "white")
        c = ImageDraw.Draw(im)
        for n, x in enumerate(P):
            sol, ust = n % SUTUN * (2 * KUTU + 20), n // SUTUN * (KUTU + 44)
            for k, g in enumerate((Path(eski, f"{x['ilan']}_{x['no']}.jpg"), Path(liste, f"{x['ilan']}.jpg"))):
                if g.is_file():
                    with Image.open(g) as r:
                        r = r.convert("RGB")
                        r.thumbnail((KUTU - 6, KUTU - 6))
                        im.paste(r, (sol + k * KUTU, ust))
            c.text((sol + 4, ust + KUTU), f"{x['ilan']}  {x['no']}", fill="black")
            c.text((sol + 4, ust + KUTU + 16), ("ELLE  " if x["elle"] else "") + x["baslik"].encode("latin-1", "ignore").decode("latin-1")[:70], fill="red" if x["elle"] else "black")
        yollar.append(Path(out, f"TABLO_{s // SAYFA + 1}.jpg"))
        im.save(yollar[-1], quality=85)
    return yollar


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    for a in ("plan", "eski", "liste", "out"):
        ap.add_argument("--" + a, required=True)
    a = ap.parse_args()
    print("tablo:", [str(y) for y in tablo(json.loads(Path(a.plan).read_text(encoding="utf-8")), a.eski, a.liste, a.out)])
