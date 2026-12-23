#!/usr/bin/env python3
"""Kapi yardimcisi (kapi.py altin_boya): verilen sekiller (alfa) bu ciftin yeni altiniyla ve karsilastirma icin eski altinla boyanir.
Uretimin ara sonucuna bakmaz: sekilleri kapi kendisi cizer. Tablo eksik, bozuk ya da listedeki degilse altin2 durur.
Kullanim: altin_beklenen.py TASARIM CIFT GIRDI.npz CIKTI.npz   (girdi: <oge>, <oge>_genis; cikti: <oge>_yeni, <oge>_eski, uint8)"""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np


def main(T, cift, girdi, cikti):
    with tempfile.TemporaryDirectory() as g:
        subprocess.run(["bash", str(Path(T) / "standart/SON/kod/kur.sh"), g], check=True, stdout=subprocess.DEVNULL)
        os.environ["KUR"] = f"{g}/w"
        sys.path.insert(0, str(Path(T) / "standart/ALTIN2"))
        import altin2
        eski = altin2.G.boya
        d, o = np.load(girdi), {}
        for ad in d.files:
            if not ad.endswith("_genis"):
                o[ad + "_yeni"], o[ad + "_eski"] = altin2.boya(d[ad], cift, genis=float(d[ad + "_genis"])), eski(d[ad])
        np.savez(cikti, **{k: np.clip(v + .5, 0, 255).astype(np.uint8) for k, v in o.items()})


if __name__ == "__main__":
    main(*sys.argv[1:])
