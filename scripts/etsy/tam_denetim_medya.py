#!/usr/bin/env python3
"""Etsy kilidi DISINDA (dal surumu): AKTIF.json gorselleri + filmleri indirir, yazilari okur (OCR), pano yapar, <=6 MB zip parcalari cikarir."""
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
from PIL import Image, ImageDraw

IZIN = ("https://i.etsystatic.com/", "https://v.etsystatic.com/")
AILE = {"59765723": "cift_dijital", "62117850": "takvim", "60204164": "cift_poster", "62121262": "tek_dijital", "62121264": "tek_poster"}
S = "Aries Taurus Gemini Cancer Leo Virgo Libra Scorpio Sagittarius Capricorn Aquarius Pisces".split()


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
    if max(g.size) > 2000:
        g.thumbnail((2000, 2000))
    p = K / f"{ad}.png"
    g.save(p)
    t = subprocess.run(["tesseract", str(p), "-", "--psm", "11", "-l", "eng"], capture_output=True, text=True, env={"OMP_THREAD_LIMIT": "1", "PATH": "/usr/bin:/bin"}).stdout
    p.unlink()
    i.thumbnail((640, 640), Image.LANCZOS)
    i.save(K / f"{ad}.jpg", quality=72)
    return ad, dict(boy=boy, yazi=re.sub(r"\s*\n\s*", " | ", t.strip()))


def film(lid, v, K):
    with tempfile.TemporaryDirectory() as t:
        p = Path(t, "a.mp4")
        p.write_bytes(al(v["video_url"]))
        s = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)], capture_output=True, text=True, check=True).stdout)
        kare = []
        for n, o in enumerate((0, .2, .45, .7, .985)):
            k = Path(t, f"{n}.png")
            subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{s * o:.2f}", "-i", str(p), "-frames:v", "1", "-vf", "scale=400:-2", str(k)], check=True)
            kare.append(Image.open(k).convert("RGB"))
        W = Image.new("RGB", (2000, kare[0].height))
        for n, k in enumerate(kare):
            W.paste(k, (400 * n, 0))
        W.save(K / f"{lid}_film.jpg", quality=72)
    return f"{lid}_film", dict(sure=s)


def pano(adlar, K, yol, sut, px):
    sat = -(-len(adlar) // sut)
    W = Image.new("RGB", (sut * px, sat * (px + 16)), "white")
    d = ImageDraw.Draw(W)
    for n, (ad, et) in enumerate(adlar):
        x, y = n % sut * px, n // sut * (px + 16)
        i = Image.open(K / f"{ad}.jpg")
        i.thumbnail((px - 4, px - 4))
        W.paste(i, (x, y + 14))
        d.text((x + 2, y + 1), et, fill="black")
    W.save(yol, quality=82)


def main():
    L = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    K, O = Path("_k"), Path("_o")
    K.mkdir(exist_ok=True)
    O.mkdir(exist_ok=True)
    olcu, hata = {}, []
    with cf.ThreadPoolExecutor(6) as h:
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
    with zipfile.ZipFile(O / "VERI.zip", "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("OCR.json", json.dumps(dict(olcu=olcu, hata=hata), ensure_ascii=False))
        z.write(sys.argv[1], "AKTIF.json")
    grup = {}
    for x in L:
        sg = re.findall("|".join(S), x["title"])
        a = sg[0]
        b = next((s for s in sg if s != a), a)
        for i in x.get("images") or []:
            grup.setdefault((AILE.get(str(x["shop_section_id"]), "diger"), i["rank"]), []).append((f"{a[:4]}-{b[:4]} {str(x['listing_id'])[-5:]}", f"{x['listing_id']}_{i['rank']:02d}"))
    with zipfile.ZipFile(O / "PANO.zip", "w", zipfile.ZIP_STORED) as z:
        for (a, r), v in sorted(grup.items()):
            v = [(ad, et) for et, ad in sorted(v) if (K / f"{ad}.jpg").exists()]
            y = K / f"PANO_{a}_{r:02d}.jpg"
            pano(v, K, y, 10 if len(v) > 12 else 4, 200 if len(v) > 12 else 480)
            z.write(y, y.name)
    n, boy, z = 0, 9e9, None
    for p in sorted(p for p in K.glob("*.jpg") if not p.name.startswith("PANO")):
        if boy > 6e6:
            if z:
                z.close()
            n, boy = n + 1, 0
            z = zipfile.ZipFile(O / f"GORSEL_{n:02d}.zip", "w", zipfile.ZIP_STORED)
        z.write(p, p.name)
        boy += p.stat().st_size
    z.close()
    print("hata", len(hata), hata[:5], [(p.name, p.stat().st_size) for p in O.iterdir()])


if __name__ == "__main__":
    main()
