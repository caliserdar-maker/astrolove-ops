#!/usr/bin/env python3
"""K7 esik ve pay olcumu (Merkez 10 Ara: "esik 4 kodun kendi yontemiyle olculmemis; 78 gercek sette olc, tabloyu depoya ekle").
78 GERCEK video (15 sn set) + 78 cift kapagi yerel klasorlerde; dosya adlari config/sosyal_video_kaynak.json kaliplari
(ad_kalibi, kapak_kalibi). Yontem K7 ile AYNI: icerik._rgb (ffmpeg, 150x200 RGB), ortalama mutlak fark.
  kendi[c]  = video c ilk karesi - kapak c
  komsu[c]  = video c ilk karesi - en yakin BASKA kapak
  esik = max(kendi) + (min(komsu) - max(kendi)) / 2,  pay = (min(komsu) - max(kendi)) / 2
Kapi esigi min(esik, config kapak_kimlik_esik_ust = 4.0) (gevsetme yasagi: daha gevsek esik Serdar onayi ister).
Video sha256'lari da kaydedilir: video yeniden uretilirse K7 yeniden olcum ister.
Ayrilamiyorsa (min komsu <= max kendi) DUR: JSON yazilmaz (K7 kapali kalir), tablo yine yazilir.
Cikti: --json (data/sosyal/olcum/K7_OLCUM.json; kapak sha256'lari dahil) ve --tablo (CSV, cift basina satir).
Kullanim: k7_olc.py --kapak-dizin K --video-dizin V --json data/sosyal/olcum/K7_OLCUM.json --tablo data/sosyal/olcum/K7_OLCUM.csv
ffmpeg surumu kaydedilir; K7 yalniz ayni surumde gecer (olcut surume bagli: ayni vaka yerel 6.1.1'de 5.01, runner'da 3.17).
Surum kapisi: k7_olc.py --surum-kontrol (sosyal-yayin isleri; ffmpeg K7_OLCUM.json ile ayni degilse cikis 1).
Not: numpy gerekir (78 x 78 kiyas); sir yok, ag yok, yazim yalniz verilen dosyalara."""
import argparse
import csv
import hashlib
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import icerik  # noqa: E402
import video_kaynak  # noqa: E402


def _kalip_rx(kalip):
    return re.compile("^" + re.escape(kalip).replace(r"\{a\}", "(?P<a>[a-z]+)").replace(r"\{b\}", "(?P<b>[a-z]+)") + "$")


def topla(dizin, kalip):
    rx, out = _kalip_rx(kalip), {}
    for f in sorted(Path(dizin).iterdir()):
        m = rx.match(f.name)
        if m:
            try:
                a, b = video_kaynak._cift(m.group("a"), m.group("b"))
            except ValueError:
                continue
            out[f"{a}_{b}".upper()] = f
    return out


def olc(kapaklar, videolar):
    import numpy as np
    ciftler = sorted(kapaklar)
    K = np.stack([np.frombuffer(icerik._rgb(kapaklar[c]), dtype=np.uint8).astype(np.int16) for c in ciftler])
    V = np.stack([np.frombuffer(icerik._rgb(videolar[c]), dtype=np.uint8).astype(np.int16) for c in ciftler])
    M = np.stack([np.abs(K - V[i]).mean(axis=1) for i in range(len(ciftler))])    # M[v, k]; satir satir (bellek ~ 78 x 90000)
    KK = np.stack([np.abs(K - K[i]).mean(axis=1) for i in range(len(ciftler))])
    satir = []
    for i, c in enumerate(ciftler):
        diger = [(M[i, j], ciftler[j]) for j in range(len(ciftler)) if j != i]
        f, cc = min(diger)
        satir.append({"cift": c, "kendi": round(float(M[i, i]), 3), "en_yakin_baska": cc, "baska_fark": round(float(f), 3),
                      "ayrim": round(float(f - M[i, i]), 3)})
    np.fill_diagonal(KK, np.inf)
    return satir, float(KK.min())


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv == ["--surum-kontrol"]:   # sosyal-yayin: runner ffmpeg = K7_OLCUM.json ffmpeg (degilse cikis 1)
        h = [x for x in (icerik.ffmpeg_surum_kapisi(), icerik.ffmpeg_kurulum_kapisi(os.environ.get("FFMPEG_APT", ""))) if x]
        for x in h:
            print(f"::error::{x}")
        if not h:
            print(f"ffmpeg surumu K7 olcumuyle ayni: {icerik.ffmpeg_surum()}; {len(icerik.FFMPEG_PAKETLER)} paket "
                  f"{os.environ.get('FFMPEG_APT')}; lib satirlari derleme = calisma")
        return 1 if h else 0
    ap = argparse.ArgumentParser()
    ap.add_argument("--kapak-dizin", required=True)
    ap.add_argument("--video-dizin", required=True)
    ap.add_argument("--json", required=True)
    ap.add_argument("--tablo", required=True)
    ap.add_argument("--adet", type=int, default=None)
    x = ap.parse_args(argv)
    v = video_kaynak.ayar()
    adet = x.adet or int(icerik.ayar().get("kapak_kimlik_adet") or 0)
    kap = topla(x.kapak_dizin, v.get("kapak_kalibi") or "")
    vid = topla(x.video_dizin, v.get("ad_kalibi") or "")
    if len(kap) != adet or set(kap) != set(vid):
        print(f"DUR: kapak {len(kap)}, video {len(vid)}, beklenen {adet}; eksik: {sorted(set(kap) ^ set(vid))[:10]}")
        return 2
    satir, kk_min = olc(kap, vid)
    Path(x.tablo).parent.mkdir(parents=True, exist_ok=True)
    with open(x.tablo, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(satir[0]))
        w.writeheader()
        w.writerows(satir)
    max_kendi = max(s["kendi"] for s in satir)
    min_komsu = min(s["baska_fark"] for s in satir)
    yanlis = [s["cift"] for s in satir if s["ayrim"] <= 0]
    print(f"K7 OLCUM: {len(satir)} cift | en buyuk kendi {max_kendi} | en kucuk komsu {min_komsu} | kapak-kapak en kucuk {kk_min:.3f}")
    if yanlis or min_komsu <= max_kendi:
        print(f"DUR: set ayrilamiyor (kendinden yakin baska kapak: {yanlis[:10]}); JSON yazilmadi, K7 kapali kalir")
        return 1
    ara = (min_komsu - max_kendi) / 2
    j = {"olcum": datetime.now(timezone.utc).isoformat(timespec="seconds"), "adet": len(satir),
         "yontem": "icerik._rgb: ffmpeg 150x200 rgb24 ilk kare, ortalama mutlak fark", "ffmpeg": icerik.ffmpeg_surum(),
         "max_kendi": max_kendi, "min_komsu": min_komsu, "min_kapak_kapak": round(kk_min, 3),
         "esik": round(max_kendi + ara, 3), "pay": round(ara, 3),
         "kapak_sha256": {c: hashlib.sha256(Path(p).read_bytes()).hexdigest() for c, p in sorted(kap.items())},
         "video_sha256": {c: hashlib.sha256(Path(p).read_bytes()).hexdigest() for c, p in sorted(vid.items())},
         "tablo": os.path.basename(x.tablo)}
    Path(x.json).parent.mkdir(parents=True, exist_ok=True)
    Path(x.json).write_text(json.dumps(j, ensure_ascii=False, indent=1, sort_keys=True) + "\n")
    print(f"K7 esik {j['esik']} pay {j['pay']} -> {x.json}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
