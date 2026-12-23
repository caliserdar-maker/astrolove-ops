#!/usr/bin/env python3
"""Etsy kilidi DISINDA: AKTIF.json'daki gorselleri (1000 px) ve filmlerden 5 kareyi indirir. Yalniz etsystatic adresleri. Kullanim: --json J --out O"""
import argparse
import concurrent.futures as cf
import io
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import requests
from PIL import Image

IZIN = ("https://i.etsystatic.com/", "https://v.etsystatic.com/")


def al(u):
    if not str(u).startswith(IZIN):
        raise ValueError(f"beklenmeyen adres {u}")
    for d in range(3):
        try:
            r = requests.get(u, timeout=90)
            if r.status_code == 200:
                return r.content
        except requests.RequestException:
            pass
    raise ValueError(f"inmedi {u}")


def gorsel(g):
    lid, im, out = g
    i = Image.open(io.BytesIO(al(im["url_fullxfull"]))).convert("RGB")
    boy = i.size
    i.thumbnail((1000, 1000), Image.LANCZOS)
    i.save(out / f"{lid}_{im['rank']:02d}.jpg", quality=82)
    return f"{lid}_{im['rank']:02d}", list(boy)


def film(g):
    lid, v, out = g
    with tempfile.TemporaryDirectory() as t:
        p = Path(t, "a.mp4")
        p.write_bytes(al(v["video_url"]))
        s = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)], capture_output=True, text=True, check=True).stdout)
        kare = []
        for n, o in enumerate((0, .25, .5, .75, .985)):
            k = Path(t, f"{n}.png")
            subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{s * o:.2f}", "-i", str(p), "-frames:v", "1", "-vf", "scale=540:-2", str(k)], check=True)
            kare.append(Image.open(k).convert("RGB"))
        W = Image.new("RGB", (540 * 5, kare[0].height))
        for n, k in enumerate(kare):
            W.paste(k, (540 * n, 0))
        W.save(out / f"{lid}_film.jpg", quality=80)
    return f"{lid}_film", s


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    L = json.loads(Path(a.json).read_text(encoding="utf-8"))
    G = [(x["listing_id"], i, out) for x in L for i in x.get("images") or []]
    V = [(x["listing_id"], v, out) for x in L for v in x.get("videos") or [] if v.get("video_url")]
    olcu, hata = {}, []
    with cf.ThreadPoolExecutor(8) as h:
        isler = {h.submit(gorsel, g): g for g in G}
        isler.update({h.submit(film, v): v for v in V})
        for n, f in enumerate(cf.as_completed(isler), 1):
            try:
                k, b = f.result()
                olcu[k] = b
            except Exception as e:  # noqa: BLE001
                hata.append(f"{isler[f][0]}: {e}")
            if n % 300 == 0:
                print(f"{n}/{len(isler)} | hata {len(hata)}", flush=True)
    (out / "OLCU.json").write_text(json.dumps(dict(olcu=olcu, hata=hata), indent=0), encoding="utf-8")
    print(f"gorsel {len(G)} film {len(V)} hata {len(hata)}", hata[:5])
    return 1 if len(hata) > len(isler) * .02 else 0


if __name__ == "__main__":
    sys.exit(main())
