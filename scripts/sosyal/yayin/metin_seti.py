#!/usr/bin/env python3
"""Onayli sosyal metin seti (Merkez 16 Ara 2026): Drive OFIS/SOSYAL_YAYIN_20261216/SOSYAL_METIN_SETI_78_20261216.csv
(sha256 265d34522479b52d6d88e298418793c87b39cd13dd8ba457f42d023e9fb41c9c, muzik_atif=hepsi ile uretilmis hali).
Depodaki kaynak: data/sosyal/metin/SOSYAL_METIN_78.csv. Metinler MUZIK SATIRI OLMADAN saklanir; muzik atfi tek ayarla eklenir:
config/sosyal_icerik.json "muzik_atif": "hepsi" (her VIDEO metni) | "youtube" (yalniz YouTube aciklamasi) | "yok".
Gorsel / karusel / pin metinlerine muzik satiri hicbir ayarda eklenmez. Threads metni linksiz saklanir, link poster78 ilanindan.
Ekleme bicimi (Drive setiyle bayt bayt ayni):
  instagram_reel, facebook_reel : metin + "\\n\\n" + MUZIK
  youtube_aciklama              : metin + "\\n" + MUZIK
  threads_video                 : metin + " " + MUZIK + ". " + link   (karusel: metin + " " + link)
  tiktok_video                  : metin + " " + MUZIK
  pinterest_video_aciklama      : metin + " " + MUZIK + "."
Muzik kaynagi: ElevenLabs Music v2.5 (fal.ai fal-ai/elevenlabs/music, istek 01a2609c-bdcb-7e63-a1af-032b8087cd1e).
Kullanim: metin_seti.py --cikti SET.csv [--muzik hepsi|youtube|yok]  -> Drive setiyle ayni bicimde tam set (karsilastirma)."""
import argparse
import csv
import io
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import icerik  # noqa: E402

KOK = os.path.dirname(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
DOSYA = os.path.join(KOK, "data/sosyal/metin/SOSYAL_METIN_78.csv")
MUZIK = "Music: ElevenLabs (Eleven Music)"
MODLAR = ("hepsi", "youtube", "yok")
DRIVE_SHA256 = "265d34522479b52d6d88e298418793c87b39cd13dd8ba457f42d023e9fb41c9c"   # muzik_atif=hepsi
KOLONLAR = ["cift_anahtari", "instagram_karusel", "instagram_reel", "facebook_foto", "facebook_reel", "threads_metin",
            "threads_konu", "tiktok_video", "tiktok_foto", "youtube_baslik", "youtube_aciklama", "youtube_etiket",
            "pinterest_baslik", "pinterest_aciklama", "pinterest_video_aciklama", "pinterest_pano"]
DRIVE_KOLON = ["cift", "etsy_link", "instagram_karusel", "instagram_reel", "facebook_foto", "facebook_reel", "threads_karusel",
               "threads_video", "threads_konu", "tiktok_video", "tiktok_foto", "youtube_baslik", "youtube_aciklama",
               "youtube_etiket", "pinterest_baslik", "pinterest_aciklama", "pinterest_video_aciklama", "pinterest_pano"]
VIDEO_KOLON = {"instagram_reel", "facebook_reel", "threads_video", "tiktok_video", "youtube_aciklama", "pinterest_video_aciklama"}


def mod(d=None):
    """Ayar okunamiyor ya da deger gecersizse DUR (ValueError): sessiz varsayilan yok."""
    d = icerik.ayar() if d is None else d
    m = d.get("muzik_atif")
    if m not in MODLAR:
        raise ValueError(f"config/sosyal_icerik.json muzik_atif {m!r} gecersiz {MODLAR}")
    return m


def muzik_var(kolon, m):
    return kolon in VIDEO_KOLON and (m == "hepsi" or (m == "youtube" and kolon == "youtube_aciklama"))


def oku(yol=DOSYA):
    with open(yol, encoding="utf-8", newline="") as f:
        r = csv.DictReader(f)
        if r.fieldnames != KOLONLAR:
            raise ValueError(f"{yol}: sutunlar {r.fieldnames} != {KOLONLAR}")
        out = {}
        for s in r:
            c = s["cift_anahtari"]
            if c in out:
                raise ValueError(f"{yol}: tekrar {c}")
            if any(MUZIK in v for v in s.values()):
                raise ValueError(f"{yol}: {c} metninde muzik satiri saklanmis (ayarla eklenir)")
            out[c] = s
    return out


def metin(s, kolon, m, link=""):
    """Tek metin; kolon DRIVE_KOLON adlarindan (threads_karusel/threads_video link ister)."""
    ek = muzik_var(kolon, m)
    if kolon in ("threads_karusel", "threads_video"):
        if not link:
            raise ValueError("threads metni link ister")
        return s["threads_metin"] + (f" {MUZIK}." if ek else "") + " " + link
    t = s[kolon]
    if not ek:
        return t
    return t + {"instagram_reel": "\n\n", "facebook_reel": "\n\n", "youtube_aciklama": "\n"}.get(kolon, " ") + MUZIK + \
        ("." if kolon == "pinterest_video_aciklama" else "")


def tam_set(m, yol=DOSYA):
    """Drive SOSYAL_METIN_SETI_78 bicimi (satir sirasi dosya sirasi); bayt dizisi."""
    ids = {c: lid for lid, c in icerik.poster78().items()}
    buf = io.StringIO(newline="")
    w = csv.DictWriter(buf, fieldnames=DRIVE_KOLON)
    w.writeheader()
    for c, s in oku(yol).items():
        link = f"https://astroloveart.etsy.com/listing/{ids[c]}"
        d = {"cift": c, "etsy_link": link}
        for k in DRIVE_KOLON[2:]:
            d[k] = metin(s, k, m, link) if k not in ("threads_konu", "youtube_etiket", "youtube_baslik") else s[k]
        w.writerow(d)
    return buf.getvalue().encode("utf-8")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--cikti", required=True)
    ap.add_argument("--muzik", choices=MODLAR, default=None, help="varsayilan: config muzik_atif")
    x = ap.parse_args(argv)
    b = tam_set(x.muzik or mod())
    with open(x.cikti, "wb") as f:
        f.write(b)
    import hashlib
    h = hashlib.sha256(b).hexdigest()
    print(f"SET {x.cikti} sha256 {h} {'= Drive onayli set' if h == DRIVE_SHA256 else '!= Drive onayli set (muzik_atif hepsi degilse beklenen)'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
