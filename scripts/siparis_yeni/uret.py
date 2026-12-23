#!/usr/bin/env python3
"""Yeni tasarim uretimi (23 Ara 2026; ayri kopya). istek.json + tasarim paketi -> teslim dosyasi + onizleme.

Tasarim kodu ve cizimler DEPODA DEGIL: Drive'daki tasarim paketi (TASARIM klasoru): standart/SON/kod (magaza standardi), standart/kaynak2,
uretici (boy_uret, cift_hazirla, cift_ciz), semboller12, semboller78/<CIFT>_ana.png, sembol_piksel_sha.json.
- Sembol ve iki burc simgesi onayli piksellerle ayni degilse DUR (dosya adi yetmez).
- Paketin ogeler dosyasinda cift sembolu yer tutucudur: cift secilmeden cizim baska ciftin sembolunu basamaz.
- Baski: PNG (kayipsiz). Dijital: puruzsuz.hazirla (gecis halkasi onlenir; altin, yazi, krem, beyaz degismez; siyahta oge kenarinda en cok 1 basamak), sonra JPG, 20 MB altina sigan en yuksek kalite (4:4:4).
Kullanim: uret.py ISTEK.json TASARIM CIKTI_KLASORU"""
import contextlib
import hashlib
import io
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent))
from girdi import KOK, dosya_adi  # noqa: E402
from puruzsuz import hazirla  # noqa: E402

sys.path.insert(0, str(KOK / "scripts" / "siparis_onizle"))
from kesit_olcum import onizleme_yap  # noqa: E402

Image.MAX_IMAGE_PIXELS = None
DIJITAL_HEDEF = 19_500_000                                 # Etsy siniri 20 MB (docs/OLCU_TABLOSU.md)
KALITE = (100, 99, 98, 97, 96, 95)                         # 95 alti kullanilmaz: DUR


def piksel_sha(yol):
    a = np.asarray(Image.open(yol))
    return hashlib.sha256(repr(a.shape).encode() + a.tobytes()).hexdigest()


def sembol_denetle(T, cift):
    liste = json.loads((T / "sembol_piksel_sha.json").read_text())
    for ad in {f"semboller78/{cift}_ana.png", *(f"semboller12/{b}.png" for b in cift.split("_"))}:
        if piksel_sha(T / ad) != liste[Path(ad).name]:
            raise SystemExit(f"DUR: {Path(ad).name} onayli cizimle ayni degil")


def harf_denetle(i, T):
    """isim Cinzel, mesaj Cormorant Italic yazi tipinde olmali; yoksa DUR (hangi harf oldugu yazilmaz)"""
    from fontTools.ttLib import TTFont
    for alan, f in (("isim1", "Cinzel-VF.ttf"), ("isim2", "Cinzel-VF.ttf"), ("mesaj", "Corm-Italic-VF.ttf")):
        if any(ord(c) not in TTFont(str(T / "standart/SON/kod/run" / f)).getBestCmap() for c in i[alan]):
            print(f"DUR: {alan} alaninda yazi tipinde olmayan harf ya da isaret var")
            raise SystemExit(2)                            # siparis bilgisi: insan bakar


def ciz(i, T, gecici):
    subprocess.run(["bash", str(T / "standart/SON/kod/kur.sh"), str(gecici)], check=True, stdout=subprocess.DEVNULL)
    os.environ.update(KUR=f"{gecici}/w", OGE=f"{gecici}/oge", PROJE=f"{T}/")
    sys.path.insert(0, str(T / "uretici"))
    import cift_hazirla as C
    C.cift(i["cift"])
    for b in set(i["cift"].split("_")):
        C.tek(b)
    import cift_ciz as Z
    Z.sec(i["cift"])
    return Z.poster(i["renk"], *Z.BOY[i["olcu"]], (i["isim1"], i["isim2"], i["mesaj"])), Z.kaydet


def jpg_yaz(im, yol):
    icc = __import__("PIL.ImageCms", fromlist=["x"])
    icc = icc.ImageCmsProfile(icc.createProfile("sRGB")).tobytes()
    for q in KALITE:
        b = io.BytesIO()
        im.save(b, "JPEG", quality=q, subsampling=0, dpi=(300, 300), icc_profile=icc)
        if b.tell() < DIJITAL_HEDEF:
            yol.write_bytes(b.getvalue())
            return q
    raise SystemExit("DUR: JPG kalite 95'te bile 20 MB altina sigmiyor")


def main(a):
    i, T, K = json.loads(Path(a[0]).read_text(encoding="utf-8")), Path(a[1]).resolve(), Path(a[2]).resolve()
    os.umask(0o077)
    K.mkdir(parents=True, exist_ok=True)
    if any(K.iterdir()):
        raise SystemExit("DUR: cikti klasoru bos degil (eski siparis dosyasi karisabilir)")
    sembol_denetle(T, i["cift"])
    harf_denetle(i, T)
    with tempfile.TemporaryDirectory(prefix="yeni_") as g:
        try:                                               # tasarim kodunun ekrana yazdigi (isim gecebilir) gosterilmez
            with contextlib.redirect_stdout(io.StringIO()):
                im, kaydet = ciz(i, T, Path(g))
        except (Exception, SystemExit) as e:
            raise SystemExit(f"DUR: cizim durdu ({type(e).__name__})") from None
    ad, q = dosya_adi(i), None
    if i["teslim"] == "baski":
        yol = K / f"{ad}.png"
        kaydet(im, str(yol))
    else:
        yol = K / f"{ad}.jpg"
        q = jpg_yaz(hazirla(im, ayar="dijital"), yol)
    onizleme_yap(yol, K / f"{ad}_Preview.jpg")
    print("URETIM", json.dumps(dict(dosya=yol.name, MB=round(yol.stat().st_size / 1e6, 1), jpg_kalite=q)))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
