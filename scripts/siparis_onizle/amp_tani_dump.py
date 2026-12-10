"""TANI (10 Ara 2026, #108 yeniden tasarim; yalniz tani dali, main'e girmez). Uretim is klasorunden (siparis_uret / db_pw_uret ciktisi)
her & icin: bindirme ONCESI sayfa kesiti (<c>_GPT_7200x10800), SON sayfa kesiti (son/<c>/<c>_7200x10800.jpg), uretim alfasi ve yuzeyi
(amp.json'daki npy), renk_uyum Lab kaydirmasi (renk_olcum.json kaydirma.amp<i>), konum. Kesitler & kutusu + 40 px cevre. Sahte isimler.
Kullanim: amp_tani_dump.py IS_KLASORU CIKTI_DIR ETIKET"""
import glob
import json
import os
import sys

import numpy as np
from PIL import Image

Image.MAX_IMAGE_PIXELS = None
PAD = 40


def kes(yol, x, y, h, w):
    P = np.asarray(Image.open(yol).convert("RGB"))
    return P[max(y - PAD, 0):y + h + PAD, max(x - PAD, 0):x + w + PAD].copy(), [max(y - PAD, 0), max(x - PAD, 0)]


def main(IS, OUT, etiket):
    os.makedirs(OUT, exist_ok=True)
    aj = os.path.join(IS, "amp.json")
    if not os.path.exists(aj):
        print("amp.json yok"); return 1
    Q = json.load(open(aj)); n = 0
    for son in sorted(glob.glob(os.path.join(IS, "**", "son", "*", "*_7200x10800.jpg"), recursive=True)):
        c = os.path.basename(os.path.dirname(son)); TB = os.path.dirname(os.path.dirname(os.path.dirname(son)))
        on = [p for p in (os.path.join(TB, c, f"{c}_GPT_7200x10800.png"), os.path.join(TB, c, f"{c}_GPT_7200x10800.jpg")) if os.path.exists(p)]
        ro = os.path.join(os.path.dirname(son), "renk_olcum.json")
        if not on or not os.path.exists(ro):
            print("eksik", son, on, os.path.exists(ro)); continue
        R = json.load(open(ro)); renk = os.path.basename(TB) if os.path.basename(TB) != os.path.basename(IS) else "MIDNIGHT_BLUE"
        for i, q in enumerate(Q, 1):
            A8 = np.load(q["alfa"]); G8 = np.load(q["yuzey"]); x, y = int(q["x"]), int(q["y"]); h, w = A8.shape
            Ps, k0 = kes(son, x, y, h, w); Po, k1 = kes(on[0], x, y, h, w)
            np.savez_compressed(os.path.join(OUT, f"AMP_{etiket}_{renk}_{i}.npz"), son=Ps, once=Po, kose=np.array(k0), A8=A8, G8=G8,
                                xy=np.array([x, y]), dk=np.array(R["kaydirma"].get(f"amp{i}", [np.nan] * 3), np.float32),
                                once_dosya=os.path.basename(on[0]), renk_olcum=json.dumps(R))
            n += 1; print("yazildi", etiket, renk, i, A8.shape, "once", os.path.basename(on[0]))
    return 0 if n else 1


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:4]))
