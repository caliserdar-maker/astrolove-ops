#!/usr/bin/env python3
"""Etsy'nin verdigi gorsel ve film kopyasinda koyu zemin olcumu (salt okuma). Kullanim: set_ilan_olc.py KONTROL.json CIKTI_KLASORU
Her gorsel uc boyda: tam (2000), 1140 ve 570. Film: 8 kare. Cikti: OLCUM.json, indirilen kopyalar. Olcum gecmese de cikis 0: karar okuyanindir; indirilemeyen dosya cikis 1."""
import io
import json
import re
import subprocess
import sys
from pathlib import Path

import requests
from PIL import Image

import zemin_kontrol as Z

CDN = re.compile(r"https://[a-z0-9.-]+\.etsystatic\.com/")
BOYLAR = ("fullxfull", "1140xN", "570xN")


def indir(u):
    if not CDN.match(u or ""):
        raise SystemExit(f"DUR: beklenmeyen adres {str(u)[:60]}")
    r = requests.get(u, timeout=120, headers={"Accept": "image/jpeg,*/*"})
    r.raise_for_status()
    return r.content


def main(kontrol, cikti):
    canli, o, hata = json.loads(Path(kontrol).read_text(encoding="utf-8"))["canli"], Path(cikti), 0
    o.mkdir(parents=True, exist_ok=True)
    sonuc = []
    for g in canli["resimler"]:
        for b in BOYLAR:
            ad = f"{int(g['sira']):02d}_{b}"
            try:
                h = indir(g["adres"].replace("il_fullxfull", f"il_{b}"))
                im = Image.open(io.BytesIO(h))
                (o / f"{ad}.{im.format.lower()}").write_bytes(h)
                k = dict(Z.kontrol(im, False), boy=im.size, bicim=im.format, bayt=len(h))
            except (requests.RequestException, OSError) as e:
                k, hata = dict(hata=str(e)[:120]), 1
            sonuc.append(dict(ad=ad, **k))
            print(ad, k, flush=True)
    filmler = canli["film"]
    if not isinstance(filmler, list):                         # dijital_ilan_ac.py yalniz film sayisini yazar
        print(f"film adresi kayitta yok, film olculmedi (sayi {filmler})", flush=True)
        filmler = []
    for v in filmler:
        (o / "film.mp4").write_bytes(indir(v["video_url"]))
        for i in range(8):
            p = o / f"film_{i}.png"
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(i * .95 + .1), "-i", str(o / "film.mp4"), "-frames:v", "1", str(p)], check=True)
            im = Image.open(p)
            sonuc.append(dict(ad=p.stem, boy=im.size, **Z.kontrol(im, False)))
            print(sonuc[-1], flush=True)
    (o / "OLCUM.json").write_text(json.dumps(sonuc, ensure_ascii=False, indent=1), encoding="utf-8")
    return hata


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:3]))
