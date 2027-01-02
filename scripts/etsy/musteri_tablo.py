#!/usr/bin/env python3
"""musteri_duzelt kuru kosusundan sonra goz kontrolu: degisecek her gorsel icin soldan saga Etsy'deki bugunku, bizdeki eski dosya (geri donuste yuklenecek olan) ve yeni gorsel. Etsy istegi yok;
bugunku gorseller ILK.json'daki resim adresinden iner. Sol iki resmin farki (ortalama piksel farki, 0-255) altina yazilir; iki resim ayni sayilmaz, goz karar verir.
Kullanim: musteri_tablo.py --medya _medya --out _out      (_out/<urun>/ILK.json -> _out/TABLO_<urun>.jpg + TABLO.json)"""
import argparse
import io
import json
import sys
from pathlib import Path

import requests
from PIL import Image, ImageChops, ImageDraw, ImageStat

sys.path.insert(0, str(Path(__file__).resolve().parent))
import musteri_duzelt as D  # noqa: E402
from magaza_kapak import CDN  # noqa: E402

KUTU, SUTUN = 420, 2                    # bir gorsel: 3 x 420 px; satirda 2 gorsel


def indir(u):
    if not CDN.fullmatch(u):
        raise SystemExit(f"DUR: resim adresi beklenen bicimde degil: {u[:80]}")
    for i in range(3):
        try:
            r = requests.get(u, timeout=60)
            if r.status_code == 200:
                return Image.open(io.BytesIO(r.content)).convert("RGB")
        except (requests.exceptions.RequestException, OSError):
            pass
    raise SystemExit(f"DUR: bugunku gorsel indirilemedi: {u[:80]}")


def fark(a, b):
    a, b = (x.convert("RGB").resize((200, 200)) for x in (a, b))
    return round(sum(ImageStat.Stat(ImageChops.difference(a, b)).mean) / 3, 1)


def tablo(u, ilk, medya, out):
    """-> {sira: fark}"""
    P, R, sonuc = D.PLAN[u], D.F.gorseller(ilk), {}
    Gd = D.G.dosyalar(medya, P["galeri"])
    S = sorted(P["galeri"]["gorsel"], key=int)
    im = Image.new("RGB", (SUTUN * (3 * KUTU + 30), -(-len(S) // SUTUN) * (KUTU + 50)), "white")
    c = ImageDraw.Draw(im)
    for n, s in enumerate(S):
        sol, ust = n % SUTUN * (3 * KUTU + 30), n // SUTUN * (KUTU + 50)
        x = R[int(s) - 1]
        L = [indir(str(x.get("url_fullxfull") or "")), *(Image.open(Gd[s][t]).convert("RGB") for t in ("eski", "yeni"))]
        sonuc[s] = fark(L[0], L[1])
        for k, g in enumerate(L):
            g.thumbnail((KUTU - 6, KUTU - 6))
            im.paste(g, (sol + k * KUTU, ust))
        c.text((sol + 4, ust + KUTU), f"{u} {s}. gorsel  no {x['listing_image_id']}   |  Etsy'de bugun  |  bizdeki eski (fark {sonuc[s]})  |  YENI", fill="black")
        c.text((sol + 4, ust + KUTU + 16), "yeni alt: " + P["galeri"]["gorsel"][s]["yeni"]["alt"][:190], fill="black")
    im.save(Path(out, f"TABLO_{u}.jpg"), quality=85)
    return sonuc


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    for a in ("medya", "out"):
        ap.add_argument("--" + a, required=True)
    a = ap.parse_args()
    T = {y.parent.name: tablo(y.parent.name, json.loads(y.read_text(encoding="utf-8")), a.medya, a.out) for y in sorted(Path(a.out).glob("isimli_*/ILK.json"))}
    if not T:
        raise SystemExit("DUR: ILK.json yok")
    D.kaydet(a.out, "TABLO.json", T)
    print("tablo:", json.dumps(T))
