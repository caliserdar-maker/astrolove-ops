#!/usr/bin/env python3
"""Ilan gorsellerinin USTUNDEKI YAZIYI bir kez okur (tesseract, iki okuma birlikte) ve ilan_kapisi.py icin kaydeder: dosya ozeti -> yazi. Gorsel saklanmaz. Etsy istegi yok.
Kullanim: gorsel_yazi_oku.py GORSEL_ya_da_KLASOR ...      (kayitta olan dosya yeniden okunmaz; Etsy kilidi altinda kosulmaz)
         --koyu : lacivert / bordo / yesil zeminde altin yazi. Olagan okuma bunu goremez; alt yarinin altini ayrilip okunur ve olagan okumaya eklenir (kayitta olsa da yeniden okunur)."""
import hashlib
import io
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

KAYIT = Path(__file__).resolve().parents[2] / "data/ilan_kapisi/gorsel_yazi.json"


def oku(veri):
    y = []
    for psm in ("3", "11"):
        r = subprocess.run(["tesseract", "stdin", "-", "--psm", psm, "-l", "eng"], input=veri, capture_output=True, env={**os.environ, "OMP_THREAD_LIMIT": "1"})
        if r.returncode:
            raise SystemExit(f"DUR: gorsel okunamadi: {r.stderr.decode(errors='replace')[-200:]}")
        y.append(" | ".join(" ".join(s.split()) for s in r.stdout.decode().splitlines() if s.strip()))
    return " || ".join(y)


def koyu_oku(veri):
    """Koyu zeminde altin: kirmizi kanalda zemin siyah, altin parlaktir; ters cevrilip siyah beyaza indirilir. Yalniz alt %45 (adlar orada; ustteki cizim harf sanilmasin)."""
    from PIL import Image
    im = Image.open(io.BytesIO(veri)).convert("RGB").split()[0]
    im = im.crop((0, int(im.height * .55), im.width, im.height)).point(lambda v: 0 if v > 105 else 255)
    b = io.BytesIO()
    im.save(b, "PNG")
    return oku(b.getvalue())


def kaydet(yeni, yol=KAYIT):
    """yeni: {ozet: yazi}. Ayni yazi bir kez saklanir."""
    d = json.loads(yol.read_text(encoding="utf-8")) if yol.is_file() else {"yazi": [], "gorsel": {}}
    hepsi = {**{k: d["yazi"][i] for k, i in d["gorsel"].items()}, **yeni}
    yazi = sorted(set(hepsi.values()))
    sira = {y: i for i, y in enumerate(yazi)}
    yol.write_text(json.dumps({"yazi": yazi, "gorsel": {k: sira[hepsi[k]] for k in sorted(hepsi)}}, ensure_ascii=False, indent=0) + "\n", encoding="utf-8")
    return len(hepsi)


def main(yollar):
    koyu, yollar = "--koyu" in yollar, [y for y in yollar if y != "--koyu"]
    dosya = [g for y in map(Path, yollar) for g in (sorted(y.rglob("*")) if y.is_dir() else [y]) if g.suffix.lower() in (".jpg", ".jpeg", ".png")]
    if not dosya:
        raise SystemExit("DUR: gorsel bulunamadi")
    var = json.loads(KAYIT.read_text(encoding="utf-8"))["gorsel"] if KAYIT.is_file() else {}

    def isle(g):
        b = g.read_bytes()
        o = hashlib.sha256(b).hexdigest()
        return (o, oku(b) + " || " + koyu_oku(b) if koyu else None if o in var else oku(b))
    with ThreadPoolExecutor(os.cpu_count() or 2) as ex:
        yeni = {o: y for o, y in ex.map(isle, dosya) if y is not None}
    print(f"{len(dosya)} gorsel, {len(yeni)} yeni okundu, kayitta {kaydet(yeni)}")


if __name__ == "__main__":
    main(sys.argv[1:])
