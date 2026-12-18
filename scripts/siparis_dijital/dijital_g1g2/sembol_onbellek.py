#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""G1/G2 sembol onbellegini hazirlar (U2, 18 Ara 2026). Kaynak YALNIZ OKUNUR; yazim yalniz yerel onbellege.

Neden: Drive'dan cift basina sembol okumak 2-3 dk surebiliyor (RAPOR_G1G2 3. bolum). Uretim (uret_g1 / uret_g2) Drive'a
cikmaz; onbellekte cift yoksa OnbellekHatasi verir. Bu komut 78 ciftin kirpilmis 1500 / 480 px PNG'sini ve statik fontlari
bir kez hazirlar, sonra _ONBELLEK.json manifestini (dosya sha256'lari) EN SON yazar.

Kullanim:
  python sembol_onbellek.py [--kaynak KAYNAK] [--onbellek DIZIN] [--cift PISCES_SCORPIO ...] [--yeniden]
  KAYNAK: yerel klasor (ornek Drive masaustu esitlemesi) ya da rclone uzagi (varsayilan gdrive:ASTROLOVE/ANA_SEMBOL78_KATMAN_20261008;
          ortam ANY_SIGN_SEMBOL_KAYNAK). rclone ile yalniz `rclone copy ... --include /<CIFT>_ana.png --max-depth 1` (okuma; 3 deneme).
  DIZIN : ortam ANY_SIGN_SEMBOL_ONBELLEK, yoksa bu klasorde _onbellek/ (git'e girmez).
  --cift verilmezse 78 cift. Manifestteki diger ciftler korunur.
  KAYNAK DEGISTI KAPISI: manifestte olan ciftin kaynak sha256'si ayni ve dosyalari saglamsa cift ATLANIR (yeniden yazilmaz). Kaynak
  sha256'si DEGISMISSE onbellek DEGISTIRILMEZ, "KAYNAK DEGISTI" yazilir ve cikis 1 (onayli sembol sessizce degismesin);
  bilincli guncelleme icin --yeniden (verilen ciftleri kaynaktan bastan hazirlar).
Cikis: 0 tamam, 1 eksik kaynak / kaynak degisti / rclone hatasi (eski manifest korunur), 2 kullanim hatasi.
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
BEKLE = (2, 4, 8)            # rclone denemeleri arasi bekleme (sn); deneme sayisi = len(BEKLE)


class KaynakHatasi(RuntimeError):
    """kaynak okunamadi (rclone); onbellek ve manifest degismez."""


def yerel_mi(k):
    return re.match(r"^[A-Za-z]:[\\/]", k) is not None or ":" not in k


def rclone_indir(kaynak, ciftler, hedef):
    """yalniz <CIFT>_ana.png dosyalarini indirir (salt okuma); len(BEKLE) deneme, artan bekleme."""
    arg = RCLONE + ["copy", kaynak.rstrip("/"), hedef, "--max-depth", "1"]
    for c in ciftler:
        arg += ["--include", f"/{c}_ana.png"]
    rc = None
    for i, b in enumerate(BEKLE):
        r = subprocess.run(arg, capture_output=True, text=True)
        rc = r.returncode
        if rc == 0:
            return
        if i < len(BEKLE) - 1:
            time.sleep(b)
    raise KaynakHatasi(f"rclone copy FAIL ({len(BEKLE)} deneme, son cikis {rc})")


def _saglam(onbellek, c, k):
    try:
        O.sembol_varliklari(c, onbellek)
        return True
    except O.OnbellekHatasi:
        return False


def hazirla(kaynak, onbellek, ciftler, log=print, yeniden=False):
    """-> (manifest ciftleri, eksik kaynak listesi, kaynagi degismis cift listesi)."""
    onbellek = O.onbellek_dizini(onbellek)
    os.makedirs(onbellek, exist_ok=True)
    O.surum_kontrol()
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
    yeni, eksik, degisti = dict(eski), [], []
    t0 = time.time()
    try:
        if tmp:
            rclone_indir(kaynak, ciftler, tmp)          # hata: KaynakHatasi, manifest yazilmaz (eski korunur)
        for i, c in enumerate(ciftler, 1):
            src = os.path.join(kd, f"{c}_ana.png")
            if not os.path.isfile(src):
                eksik.append(c)
                continue                                 # manifestte varsa eski kayit korunur (kaynak okunamadi)
            ks = O.sha256(src)
            onceki = eski.get(c)
            if onceki and not yeniden:
                if onceki.get("kaynak_sha256") != ks:
                    degisti.append(c)
                    log(f"KAYNAK DEGISTI: {c} (onbellek degistirilmedi; guncellemek icin --yeniden)")
                    continue
                if _saglam(onbellek, c, onceki):
                    continue                             # ayni kaynak, saglam onbellek: atla
            b, k = f"{c}_sym_{O.BUYUK_PX}.png", f"{c}_sym_{O.KUCUK_PX}.png"
            O.sembol_kirp(src, os.path.join(onbellek, b), os.path.join(onbellek, k))
            yeni[c] = {"kaynak_sha256": ks, "buyuk": b, "kucuk": k,
                       "buyuk_sha256": O.sha256(os.path.join(onbellek, b)), "kucuk_sha256": O.sha256(os.path.join(onbellek, k))}
            gecen = time.time() - t0
            log(f"[{i}/{len(ciftler)} %{100 * i // len(ciftler)}] {c} gecen {gecen:.0f} sn kalan ~{gecen / i * (len(ciftler) - i):.0f} sn")
    finally:
        if tmp:
            shutil.rmtree(tmp, ignore_errors=True)
    m = {"surum": 1, "kaynak": kaynak if not yerel_mi(kaynak) else "(yerel)", "ciftler": dict(sorted(yeni.items()))}
    O.bayt_yaz(os.path.join(onbellek, O.MANIFEST), (json.dumps(m, indent=1, ensure_ascii=False) + "\n").encode("utf-8"))
    return yeni, eksik, degisti


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--kaynak", default=os.environ.get("ANY_SIGN_SEMBOL_KAYNAK") or VARSAYILAN_KAYNAK)
    ap.add_argument("--onbellek", default=None)
    ap.add_argument("--cift", nargs="+")
    ap.add_argument("--yeniden", action="store_true", help="kaynagi degismis olsa da verilen ciftleri bastan hazirla")
    a = ap.parse_args(argv)
    ciftler = []
    for c in a.cift or O.cift_listesi():
        try:
            k, _ = O.cift_coz(c)
        except ValueError as e:
            print(f"DUR: {e}")
            return 2
        ciftler.append(k)
    try:
        yeni, eksik, degisti = hazirla(a.kaynak, a.onbellek, sorted(set(ciftler)), yeniden=a.yeniden)
    except (KaynakHatasi, O.SurumHatasi, O.OnbellekHatasi) as e:
        print(f"DUR: {e} (onbellek manifesti degismedi)")
        return 1
    print(f"ONBELLEK {O.onbellek_dizini(a.onbellek)}: manifestte {len(yeni)} cift")
    if eksik:
        print("EKSIK KAYNAK: " + " ".join(eksik))
    if degisti:
        print("KAYNAK DEGISTI (--yeniden ile guncellenir): " + " ".join(degisti))
    return 1 if (eksik or degisti) else 0


if __name__ == "__main__":
    sys.exit(main())
