#!/usr/bin/env python3
"""Etsy kilidi DISINDA (dal surumu): AKTIF.json gorselleri + filmleri indirir, yazilari okur (OCR), kucuk zip parcalari cikarir."""
import concurrent.futures as cf
import io
import json
import re
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

import requests
from PIL import Image

IZIN = ("https://i.etsystatic.com/", "https://v.etsystatic.com/")


def al(u):
    if not str(u).startswith(IZIN):
        raise ValueError(f"beklenmeyen adres {u}")
    for _ in range(3):
        try:
            r = requests.get(u, timeout=90)
            if r.status_code == 200:
                return r.content
        except requests.RequestException:
            pass
    raise ValueError(f"inmedi {u}")


def gorsel(lid, im, K):
    i = Image.open(io.BytesIO(al(im["url_fullxfull"]))).convert("RGB")
    ad = f"{lid}_{im['rank']:02d}"
    boy = i.size
    g = i.convert("L")
    if max(g.size) > 1600:
        g.thumbnail((1600, 1600))
    p = K / f"{ad}.png"
    g.save(p)
    t = subprocess.run(["tesseract", str(p), "-", "--psm", "11", "-l", "eng"], capture_output=True, text=True, env={"OMP_THREAD_LIMIT": "1", "PATH": "/usr/bin:/bin"}).stdout
    p.unlink()
    i.thumbnail((1000, 1000), Image.LANCZOS)
    i.save(K / f"{ad}.jpg", quality=80)
    return ad, dict(boy=boy, yazi=re.sub(r"\s*\n\s*", " | ", t.strip()))


def film(lid, v, K):
    with tempfile.TemporaryDirectory() as t:
        p = Path(t, "a.mp4")
        p.write_bytes(al(v["video_url"]))
        s = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)], capture_output=True, text=True, check=True).stdout)
        kare = []
        for n, o in enumerate((0, .2, .45, .7, .97)):
            k = Path(t, f"{n}.png")
            subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{s * o:.2f}", "-i", str(p), "-frames:v", "1", "-vf", "scale=400:-2", str(k)], check=True)
            kare.append(Image.open(k).convert("RGB"))
        W = Image.new("RGB", (2000, kare[0].height))
        for n, k in enumerate(kare):
            W.paste(k, (400 * n, 0))
        W.save(K / f"{lid}_film.jpg", quality=72)
    return f"{lid}_film", dict(sure=s)


def main():
    P = int(sys.argv[2])                                                  # parca 0..7
    L = [x for n, x in enumerate(y for a in sys.argv[3:] for y in json.loads(Path(a).read_text(encoding="utf-8")) if y.get("_degisti") or y.get("state") == "draft") if n % 8 == P]
    K, O = Path("_k"), Path("_o")
    K.mkdir(exist_ok=True)
    O.mkdir(exist_ok=True)
    olcu, hata = {}, []
    with cf.ThreadPoolExecutor(5) as h:
        isler = [h.submit(gorsel, x["listing_id"], i, K) for x in L for i in x.get("images") or []]
        isler += [h.submit(film, x["listing_id"], v, K) for x in L for v in x.get("videos") or [] if v.get("video_url")]
        for n, f in enumerate(cf.as_completed(isler), 1):
            try:
                k, b = f.result()
                olcu[k] = b
            except Exception as e:  # noqa: BLE001
                hata.append(str(e)[:200])
            if n % 400 == 0:
                print(f"{n}/{len(isler)} | hata {len(hata)}", flush=True)
    with zipfile.ZipFile(O / f"OCR_{P}.zip", "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(f"OCR_{P}.json", json.dumps(dict(olcu=olcu, hata=hata), ensure_ascii=False))
        if P == 0:
            for a in sys.argv[3:]:
                z.write(a, Path(a).name)
    n, boy, z = 0, 9e9, None
    for p in sorted(p for p in K.glob("*.jpg")):
        if boy > 8.5e6:
            if z:
                z.close()
            n, boy = n + 1, 0
            z = zipfile.ZipFile(O / f"GORSEL_{P}_{n}.zip", "w", zipfile.ZIP_STORED)
        z.write(p, p.name)
        boy += p.stat().st_size
    if z:
        z.close()
    print("hata", len(hata), hata[:5], [(p.name, p.stat().st_size) for p in O.iterdir()])


if __name__ == "__main__":
    main()
