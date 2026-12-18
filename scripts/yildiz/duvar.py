#!/usr/bin/env python3
"""Yildiz haritasi posteri duvar onizlemesi (18 Ara 2026, U2 pilot). Etsy'ye/Drive'a yazmaz; yalniz yerel dosya.
Sahne: depodaki onayli kapak sahnesi data/pod/kapak_sahne_v9.png (mevcut 78 kapakla AYNI isleme: 1213x910 -> 3000x2250
LANCZOS); poster cercevesiz, duvara dogrudan asili baski (cercevesiz_kapak_ornek.py ile ayni golge + sahne_isik).
Poster yuksekligi eski cerceve dis yuksekligi (TABAN - BY0); oran posterin kendi orani (3:4 / 4:5). AI YOK, insan YOK.
Cikti: DUVAR 3000x2250 (4:3) + DUVAR_KARE 2250x2250 (ortadan kare kirpim). QC: poster NCC >= 0.99.
Kullanim: duvar.py POSTER.jpg CIKIS_ONEK   (-> CIKIS_ONEK.jpg, CIKIS_ONEK_KARE.jpg)
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

Image.MAX_IMAGE_PIXELS = None
REPO = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(REPO / "scripts" / "pod"))
from cerceve_master import sahne_isik  # noqa: E402

BY0, TABAN, CX = 30, 880, (295 + 919) // 2      # kapak_v9_toplu / cercevesiz_kapak_ornek ile ayni (1213x910 sahnede)


def main(poster_yol, onek):
    P = Image.open(poster_yol).convert("RGB")
    G = Image.open(REPO / "data/pod/kapak_sahne_v9.png").convert("RGB").resize((1213, 910), Image.LANCZOS)
    G = G.resize((3000, 2250), Image.LANCZOS)
    S = 3000 / 1213
    PH = round((TABAN - BY0) * S)
    PW = round(PH * P.size[0] / P.size[1])
    FX, FY = round(CX * S) - PW // 2, round(TABAN * S) - PH
    poster = P.resize((PW, PH), Image.LANCZOS)
    a = np.asarray(G).astype(np.float32)
    for dx, dy, sg, guc in [(18, 26, 40, 0.12), (5, 8, 8, 0.22)]:
        sil = Image.new("L", G.size, 0)
        sil.paste(255, (FX + dx, FY + dy, FX + dx + PW, FY + dy + PH))
        m = np.asarray(sil.filter(ImageFilter.GaussianBlur(sg))).astype(np.float32) / 255
        a = a * (1 - guc * m)[..., None]
    G = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    p2 = sahne_isik(poster, G, (FX, FY, FX + PW, FY + PH), guc=0.10)
    G.paste(p2, (FX, FY))
    G.save(f"{onek}.jpg", quality=95, subsampling=0)
    k0 = (3000 - 2250) // 2
    G.crop((k0, 0, k0 + 2250, 2250)).save(f"{onek}_KARE.jpg", quality=95, subsampling=0)
    R = np.asarray(Image.open(f"{onek}.jpg").convert("RGB")).astype(np.float32)
    p = R[FY + 40:FY + PH - 40, FX + 40:FX + PW - 40].mean(2)
    q = np.asarray(poster).astype(np.float32)[40:-40, 40:-40].mean(2)
    p, q = p - p.mean(), q - q.mean()
    ncc = float((p * q).sum() / np.sqrt((p * p).sum() * (q * q).sum()))
    print(f"poster {PW}x{PH} @ ({FX},{FY}) NCC {ncc:.4f}")
    print("PASS" if ncc >= 0.99 else "FAIL")
    return 0 if ncc >= 0.99 else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1], sys.argv[2]))
