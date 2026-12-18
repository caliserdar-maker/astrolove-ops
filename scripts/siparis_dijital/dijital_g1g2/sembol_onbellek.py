#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""G1/G2 sembol onbellegini hazirlar (U2, 18 Ara 2026). Kaynak YALNIZ OKUNUR; yazim yalniz yerel onbellege.

Neden: Drive'dan cift basina sembol okumak 2-3 dk surebiliyor (RAPOR_G1G2 3. bolum). Uretim (uret_g1 / uret_g2) Drive'a
cikmaz; onbellekte cift yoksa OnbellekHatasi verir. Bu komut 78 ciftin kirpilmis 1500 / 480 px PNG'sini ve statik fontlari
bir kez hazirlar, sonra _ONBELLEK.json manifestini (dosya sha256'lari) EN SON yazar.

Kullanim:
  python sembol_onbellek.py [--kaynak KAYNAK] [--onbellek DIZIN] [--cift PISCES_SCORPIO ...]
  KAYNAK: yerel klasor (ornek Drive masaustu esitlemesi) ya da rclone uzagi (varsayilan gdrive:ASTROLOVE/ANA_SEMBOL78_KATMAN_20261008;
          ortam ANY_SIGN_SEMBOL_KAYNAK). rclone ile yalniz `rclone copy ... --include /<CIFT>_ana.png --max-depth 1` (okuma).
  DIZIN : ortam ANY_SIGN_SEMBOL_ONBELLEK, yoksa bu klasorde _onbellek/ (git'e girmez).
  --cift verilmezse 78 cift. Var olan manifest kayitlari korunur (ayni cift yeniden hazirlanir).
Cikis: 0 tamam, 1 eksik / bozuk kaynak (manifest eksik ciftleri ICERMEZ), 2 kullanim hatasi.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import g1g2_ortak as O  # noqa: E402

VARSAYILAN_KAYNAK = "gdrive:ASTROLOVE/ANA_SEMBOL78_KATMAN_20261008"
RCLONE = ["rclone"]          # testte sahte rclone ile degistirilir


def yerel_mi(k):
    return re.match(r"^[A-Za-z]:[\\/]", k) is not None or ":" not in k


def rclone_indir(kaynak, ciftler, hedef):
    """yalniz <CIFT>_ana.png dosyalarini indirir (salt okuma); 3 deneme, artan bekleme."""
    arg = RCLONE + ["copy", kaynak.rstrip("/"), hedef, "--max-depth", "1"]
    for c in ciftler:
        arg += ["--include", f"/{c}_ana.png"]
    for i in range(3):
        r = subprocess.run(arg, capture_output=True, text=True)
        if r.returncode == 0:
            return
        time.sleep(2 * (i + 1))
    raise RuntimeError(f"rclone copy FAIL (cikis {r.returncode})")


def hazirla(kaynak, onbellek, ciftler, log=print):
    onbellek = O.onbellek_dizini(onbellek)
    os.makedirs(onbellek, exist_ok=True)
    O.fontlari_hazirla(onbellek)
    try:
        eski = O.manifest_oku(onbellek)
    except O.OnbellekHatasi:
        eski = {}
    tmp = None
    if yerel_mi(kaynak):
        kd = kaynak
    else:
        tmp = tempfile.mkdtemp(prefix="sembol78_")
        kd = tmp
        rclone_indir(kaynak, ciftler, tmp)
    yeni, eksik = dict(eski), []
    t0 = time.time()
    try:
        for i, c in enumerate(ciftler, 1):
            src = os.path.join(kd, f"{c}_ana.png")
            if not os.path.isfile(src):
                eksik.append(c)
                yeni.pop(c, None)
                continue
            b, k = f"{c}_sym_{O.BUYUK_PX}.png", f"{c}_sym_{O.KUCUK_PX}.png"
            O.sembol_kirp(src, os.path.join(onbellek, b), os.path.join(onbellek, k))
            yeni[c] = {"kaynak_sha256": O.sha256(src), "buyuk": b, "kucuk": k,
                       "buyuk_sha256": O.sha256(os.path.join(onbellek, b)), "kucuk_sha256": O.sha256(os.path.join(onbellek, k))}
            gecen = time.time() - t0
            log(f"[{i}/{len(ciftler)} %{100 * i // len(ciftler)}] {c} gecen {gecen:.0f} sn kalan ~{gecen / i * (len(ciftler) - i):.0f} sn")
    finally:
        if tmp:
            shutil.rmtree(tmp, ignore_errors=True)
    m = {"surum": 1, "kaynak": kaynak if not yerel_mi(kaynak) else "(yerel)", "ciftler": dict(sorted(yeni.items()))}
    O.atomik_yaz(os.path.join(onbellek, O.MANIFEST),
                 lambda t: open(t, "w", encoding="utf-8", newline="\n").write(json.dumps(m, indent=1, ensure_ascii=False) + "\n"))
    return yeni, eksik


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--kaynak", default=os.environ.get("ANY_SIGN_SEMBOL_KAYNAK") or VARSAYILAN_KAYNAK)
    ap.add_argument("--onbellek", default=None)
    ap.add_argument("--cift", nargs="+")
    a = ap.parse_args(argv)
    tum = O.cift_listesi()
    ciftler = []
    for c in a.cift or tum:
        try:
            k, _ = O.cift_coz(c)
        except ValueError as e:
            print(f"DUR: {e}")
            return 2
        ciftler.append(k)
    yeni, eksik = hazirla(a.kaynak, a.onbellek, sorted(set(ciftler)))
    print(f"ONBELLEK {O.onbellek_dizini(a.onbellek)}: manifestte {len(yeni)} cift; bu kosu {len(ciftler) - len(eksik)}/{len(ciftler)}")
    if eksik:
        print("EKSIK KAYNAK: " + " ".join(eksik))
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
