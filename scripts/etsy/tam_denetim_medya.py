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
from PIL import Image, ImageDraw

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
    i.save(K / f"{ad}.jpg", quality=82)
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


def kucuk(x, i):
    g = Image.open(io.BytesIO(al(i["url_570xN"]))).convert("RGB")
    g.thumbnail((284, 400), Image.LANCZOS)
    return i["rank"], g


def filmkare(v):
    with tempfile.TemporaryDirectory() as t:
        p = Path(t, "a.mp4")
        p.write_bytes(al(v["video_url"]))
        s = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(p)], capture_output=True, text=True, check=True).stdout)
        out = []
        for n, o in enumerate((0, .5, .97)):
            k = Path(t, f"{n}.png")
            subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{s * o:.2f}", "-i", str(p), "-frames:v", "1", "-vf", "scale=284:-2", str(k)], check=True)
            out.append((90 + n, Image.open(k).convert("RGB")))
        return out


def serit(x, h, hata):
    """Bir ilanin butun gorselleri + filmden 3 kare, sira numarali, 7 sutun."""
    R = []
    for f in [h.submit(kucuk, x, i) for i in x.get("images") or []]:
        try:
            R.append(f.result())
        except Exception as e:  # noqa: BLE001
            hata.append(f"{x['listing_id']} {e}"[:200])
    for v in x.get("videos") or []:
        try:
            R += filmkare(v)
        except Exception as e:  # noqa: BLE001
            hata.append(f"{x['listing_id']} film {e}"[:200])
    R.sort(key=lambda r: r[0])
    yuk = max(g.height for _, g in R) + 4
    W = Image.new("RGB", (2010, 26 + yuk * -(-len(R) // 7)), "white")
    d = ImageDraw.Draw(W)
    d.text((4, 4), f"{x['listing_id']}  {x['title'][:120]}", fill="black", font_size=18)
    for n, (r, g) in enumerate(R):
        X, Y = n % 7 * 287, 26 + n // 7 * yuk
        W.paste(g, (X, Y))
        d.rectangle((X, Y, X + 26, Y + 18), fill="white")
        d.text((X + 3, Y + 1), "F" if r >= 90 else str(r), fill="red", font_size=15)
    return W


def main():
    P = int(sys.argv[1])                                                  # parca 0..7
    A = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8"))
    A.sort(key=lambda x: (x.get("shop_section_id") or 0, x["title"]))
    L = [x for n, x in enumerate(y for y in A if y.get("_degisti")) if n % 8 == P]
    K, O = Path("_k"), Path("_o")
    K.mkdir(exist_ok=True)
    O.mkdir(exist_ok=True)
    olcu, hata = {}, []
    with cf.ThreadPoolExecutor(5) as h:
        isler = [h.submit(gorsel, x["listing_id"], i, K) for x in L for i in x.get("images") or []]
        isler += [h.submit(film, x["listing_id"], v, K) for x in L for v in x.get("videos") or [] if v.get("video_url")]
        for f in cf.as_completed(isler):
            try:
                k, b = f.result()
                olcu[k] = b
            except Exception as e:  # noqa: BLE001
                hata.append(str(e)[:200])
        dizi = [y for y in A if not y.get("_degisti")]
        for n in range(0, len(dizi), 4):                                  # 4 ilan = 1 temas tablosu
            if n // 4 % 8 != P:
                continue
            S = [serit(x, h, hata) for x in dizi[n:n + 4]]
            W = Image.new("RGB", (2010, sum(s.height for s in S)), "white")
            y = 0
            for s in S:
                W.paste(s, (0, y))
                y += s.height
            W.save(K / f"tablo_{n // 4:03d}.jpg", quality=80)
    with zipfile.ZipFile(O / f"OCR_{P}.zip", "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(f"OCR_{P}.json", json.dumps(dict(olcu=olcu, hata=hata), ensure_ascii=False))
    n, boy, z = 0, 9e9, None
    for p in sorted(K.glob("*.jpg")):
        if boy + p.stat().st_size > 8.5e6:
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
