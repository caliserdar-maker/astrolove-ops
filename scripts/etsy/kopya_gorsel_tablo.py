#!/usr/bin/env python3
"""SALT OKUMA, Etsy API YOK (yalniz herkese acik gorsel adresleri): YAYINDA.json -> temsilci ilanlarin asil gorselleri + toplu tablolar,
ayni kaliptaki butun ilanlarin kucuk gorsellerinin temsilciyle yerlesim benzerligi (SAPMA.csv). Serdar 28 Ara 2026."""
import csv
import io
import json
import pathlib
import sys
import zipfile
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import requests
from PIL import Image, ImageDraw, ImageFont

D, OUT, IDS = json.load(open(sys.argv[1])), pathlib.Path(sys.argv[2]), [int(x) for x in sys.argv[3].split(",")]
KALIP = [int(x) for x in sys.argv[4].split(",")]
OUT.mkdir(parents=True, exist_ok=True)
IL = {x["id"]: x for x in D["ilanlar"]}


def al(u):
    for d in range(3):
        try:
            r = requests.get(u, timeout=40)
            r.raise_for_status()
            return r.content
        except Exception:
            if d == 2:
                return None


def imza(x):
    return (x["tip"], x["bolum"], tuple(g["g"] for g in x["gorsel"]))


F = ImageFont.load_default(36)
with ThreadPoolExecutor(12) as P:
    for i in IDS:
        G = IL[i]["gorsel"]
        b = list(P.map(lambda g: al(g["url"]), G))
        with zipfile.ZipFile(OUT / f"asil_{i}.zip", "w") as z:
            for g, v in zip(G, b):
                if v:
                    z.writestr(f"{i}_{g['sira']:02d}.{g['url'].rsplit('.', 1)[-1][:4]}", v)
        H, S = 500, 5
        T = Image.new("RGB", (S * H, -(-len(G) // S) * H), "gray")
        for n, (g, v) in enumerate(zip(G, b)):
            if v:
                im = Image.open(io.BytesIO(v)).convert("RGB")
                im.thumbnail((H - 6, H - 6))
                T.paste(im, (n % S * H, n // S * H))
            ImageDraw.Draw(T).text((n % S * H + 8, n // S * H + 4), str(g["sira"]), font=F, fill="red", stroke_width=3, stroke_fill="white")
        T.save(OUT / f"tablo_{i}.jpg", quality=85)
        print(i, len(G), sum(v is not None for v in b), flush=True)

    def kucuk(u):
        v = al(u.replace("il_fullxfull", "il_340x270"))
        return None if v is None else np.asarray(Image.open(io.BytesIO(v)).convert("L").resize((48, 48)), float)

    def ben(a, b):
        a, b = a - a.mean(), b - b.mean()
        return float((a * b).sum() / (np.sqrt((a * a).sum() * (b * b).sum()) + 1e-9))

    W = csv.writer(open(OUT / "SAPMA.csv", "w", newline=""))
    W.writerow(["temsilci", "ilan", "sira", "benzerlik"])
    for t in KALIP:
        K = [x for x in D["ilanlar"] if imza(x) == imza(IL[t]) and ("2027 Calendar, Pers" in x["baslik"]) == ("2027 Calendar, Pers" in IL[t]["baslik"])]
        is_ = [(x["id"], g["sira"], g["url"]) for x in K for g in x["gorsel"]]
        r = dict(zip([(a, b) for a, b, _ in is_], P.map(lambda q: kucuk(q[2]), is_)))
        dus = []
        for (i, s), v in r.items():
            z = r[(t, s)]
            k = ben(v, z) if v is not None and z is not None else -9
            W.writerow([t, i, s, f"{k:.3f}"])
            dus.append(k)
        print("kalip", t, "ilan", len(K), "gorsel", len(is_), "en dusuk", round(min(dus), 3), "eksik", sum(k == -9 for k in dus), flush=True)
