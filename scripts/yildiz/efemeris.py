#!/usr/bin/env python3
"""Yildiz haritasi: depo DISI buyuk veri dosyalari (18 Ara 2026, U2). de421.bsp (16,8 MB) ve ybsc5.gz depoya GIRMEZ.

Kullanimda indirilir ve sha256 ile dogrulanir; sha256 tutmayan dosya KULLANILMAZ (fail-closed). Degerler 18 Ara 2026 yerel
indirmesinden olculdu (data/yildiz/KAYNAKLAR.json ile ayni).
  de421.bsp  NASA JPL gezegen efemerisi (1900-2050 kapsar; ABD kamu kurumu verisi). Uretim (gokyuzu.py) bunu kullanir.
  ybsc5.gz   Yale BSC5; lisansi belirsiz, URUNDE KULLANILMAZ, yalniz test_dogruluk.py capraz kontrolu.
Yol: YILDIZ_EFEMERIS (de421.bsp tam yolu) / YILDIZ_BSC5; yoksa data/yildiz/<ad> (git'e girmez, data/yildiz/.gitignore).

Kullanim:
  efemeris.py [--bsc5] [--dizin D]   # yoksa indirir (3 deneme), sha256 dogrular; tutmazsa dosyayi siler, cikis 1
Modul: yol("de421") -> Path (dosya var ve sha256 dogru; degilse EfemerisHatasi). Indirme YALNIZ CLI / indir() ile; uretim indirmez.
"""
import argparse
import hashlib
import os
import sys
import time
import urllib.request
from pathlib import Path

KOK = Path(__file__).resolve().parents[2]
VERI = Path(os.environ.get("YILDIZ_VERI") or (KOK / "data" / "yildiz"))
DOSYALAR = {
    "de421": dict(ad="de421.bsp", ortam="YILDIZ_EFEMERIS", url="https://ssd.jpl.nasa.gov/ftp/eph/planets/bsp/de421.bsp",
                  bayt=16788480, sha256="a20a7139da04cbc462454634918e9a9ca69127044e2cc9d4f9c16e238d2deedc"),
    "bsc5": dict(ad="ybsc5.gz", ortam="YILDIZ_BSC5", url="http://tdc-www.harvard.edu/catalogs/ybsc5.gz",
                 bayt=573921, sha256="3dc44b1e90be8fbe5bcc7656032560f51275f985c7e3f783c9028e1838ec7bed"),
}
BEKLE = (5, 15, 45)
_DOGRU = {}


class EfemerisHatasi(RuntimeError):
    pass


def sha256(yol):
    h = hashlib.sha256()
    with open(yol, "rb") as f:
        for p in iter(lambda: f.read(1 << 20), b""):
            h.update(p)
    return h.hexdigest()


def hedef_yol(anahtar, dizin=None):
    d = DOSYALAR[anahtar]
    if dizin:
        return Path(dizin) / d["ad"]
    return Path(os.environ.get(d["ortam"]) or (VERI / d["ad"]))


def yol(anahtar, dizin=None):
    """dogrulanmis dosya yolu. Yok ya da sha256 farkli -> EfemerisHatasi (uretim / test durur)."""
    p = hedef_yol(anahtar, dizin)
    d = DOSYALAR[anahtar]
    if not p.is_file():
        raise EfemerisHatasi(f"{d['ad']} yok ({d['ortam']} ya da data/yildiz/); once: python3 scripts/yildiz/efemeris.py"
                             + (" --bsc5" if anahtar == "bsc5" else ""))
    k = (str(p.resolve()), p.stat().st_size, p.stat().st_mtime_ns)
    if _DOGRU.get(anahtar) != k:
        if p.stat().st_size != d["bayt"] or sha256(p) != d["sha256"]:
            raise EfemerisHatasi(f"{d['ad']} sha256 / boyut beklenenle ayni degil: kullanilmaz")
        _DOGRU[anahtar] = k
    return p


def indir(anahtar, dizin=None, acici=None):
    """yoksa ya da bozuksa indirir; gecici dosyaya yazar, sha256 dogruysa yerine tasir. Hata -> EfemerisHatasi."""
    acici = acici or urllib.request.urlopen
    p = hedef_yol(anahtar, dizin)
    d = DOSYALAR[anahtar]
    try:
        return yol(anahtar, dizin)
    except EfemerisHatasi:
        pass
    p.parent.mkdir(parents=True, exist_ok=True)
    gecici = p.with_name(p.name + ".indiriliyor")
    son = None
    for i, b in enumerate(BEKLE):
        try:
            with acici(d["url"], timeout=120) as r, open(gecici, "wb") as f:
                while True:
                    parca = r.read(1 << 20)
                    if not parca:
                        break
                    f.write(parca)
            if gecici.stat().st_size == d["bayt"] and sha256(gecici) == d["sha256"]:
                os.replace(gecici, p)
                return yol(anahtar, dizin)
            son = "sha256 / boyut tutmadi"
        except OSError as e:
            son = type(e).__name__
        if gecici.exists():
            gecici.unlink()
        if i < len(BEKLE) - 1:
            time.sleep(b)
    raise EfemerisHatasi(f"{d['ad']} indirilemedi ya da dogrulanamadi ({len(BEKLE)} deneme; son: {son})")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--bsc5", action="store_true", help="ybsc5.gz de (yalniz dogruluk testi)")
    ap.add_argument("--dizin")
    a = ap.parse_args(argv)
    try:
        for k in ["de421"] + (["bsc5"] if a.bsc5 else []):
            print(f"{k}: {indir(k, a.dizin)} sha256 OK")
    except EfemerisHatasi as e:
        print(f"DUR: {e}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
