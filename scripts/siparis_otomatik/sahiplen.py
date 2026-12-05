#!/usr/bin/env python3
"""Siparis sahiplenme (5 Ara 2026; bagimsiz inceleme ORTA 4 / YUKSEK 2): ayni siparisi (ayni opak iz) ayni anda iki uretim kosusu URETMEZ.
Gizli Drive ASTROLOVE/SIPARIS/OTOMATIK_DURUM/<iz>.json okunur (fail-closed: dosya varsa okunmasi zorunlu; klasor yoksa yalniz ust klasor
okunabildiyse "ilk kosu"), sonra:
  tamam + kaynak etsy          -> DUR (zaten uretildi; Serdar yeniden isterse kaynak=degisken ile)
  uretimde + baska kosu        -> o kosu GitHub'da hala aktifse ya da durumu okunamazsa DUR; bittiyse devralinir
  digerleri / yok              -> devralinir
Devralma: durum = uretimde, kosu = bu kosu, deneme = taramanin yazdigi deneme (tetiklendi / uretimde) ya da 1. Yazilamazsa DUR.
GITHUB_ENV'e DENEME yazilir. Deger basmaz (iz opak). Kullanim: sahiplen.py KAYNAK IZ   (cikis 0 devralindi, 1 DUR)"""
import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ortak import utc, uzak_var  # noqa: E402

DURUM = "gdrive:ASTROLOVE/SIPARIS/OTOMATIK_DURUM"
AKTIF = {"queued", "in_progress", "waiting", "requested", "pending"}


def kosu_durumu(kid):
    u = f"{os.environ.get('GITHUB_API_URL', 'https://api.github.com')}/repos/{os.environ['GITHUB_REPOSITORY']}/actions/runs/{kid}"
    q = urllib.request.Request(u, headers={"Authorization": f"Bearer {os.environ.get('GH_TOKEN', '')}", "Accept": "application/vnd.github+json"})
    try:
        with urllib.request.urlopen(q, timeout=30) as y:
            return json.loads(y.read().decode()).get("status")
    except Exception:   # noqa: BLE001
        return None


def durum_oku(iz):
    """-> (var_mi, icerik) ; okunamazsa SystemExit (DUR)."""
    u = f"{DURUM}/{iz}.json"
    var = uzak_var(u)
    if var is None:                                              # klasor yok mu, okunamadi mi: ust klasorden ayir
        r = subprocess.run(["rclone", "lsf", "gdrive:ASTROLOVE/SIPARIS", "--dirs-only"], capture_output=True, text=True)
        if r.returncode != 0 or "OTOMATIK_DURUM/" in r.stdout.splitlines():
            raise SystemExit("::error::durum okunamadi: DUR (cift uretim riski)")
        return False, None
    if not var:
        return False, None
    r = subprocess.run(["rclone", "cat", u], capture_output=True, text=True)
    try:
        d = json.loads(r.stdout) if r.returncode == 0 else None
    except ValueError:
        d = None
    if not isinstance(d, dict):
        raise SystemExit("::error::durum dosyasi okunamadi / bozuk: DUR (cift uretim riski)")
    return True, d


def main(kaynak, iz):
    kendi = str(os.environ["GITHUB_RUN_ID"])
    _, d = durum_oku(iz)
    d = d or {}
    du, kosu = d.get("durum"), str(d.get("kosu") or "")
    if du == "tamam" and kaynak == "etsy":
        print("::error title=ZATEN URETILDI::bu siparis otomatik hatta tamamlanmis (durum tamam): yeniden uretim YOK")
        return 1
    if du == "uretimde" and kosu and kosu != kendi:
        st = kosu_durumu(kosu)
        if st is None or st in AKTIF:
            print(f"::error title=BASKA KOSU::bu siparisi baska bir kosu uretiyor ya da durumu okunamadi ({st or 'okunamadi'}): DUR")
            return 1
    deneme = int(d.get("deneme") or 1) if du in ("tetiklendi", "uretimde") else 1
    f = Path(tempfile.mkdtemp()) / "d.json"
    f.write_text(json.dumps(dict(durum="uretimde", kosu=kendi, deneme=deneme, zaman=utc(), zaman_epoch=time.time(), kaynak=kaynak)), encoding="utf-8")
    if subprocess.run(["rclone", "copyto", str(f), f"{DURUM}/{iz}.json"], capture_output=True).returncode != 0:
        print("::error::durum (sahiplenme) yazilamadi: DUR")
        return 1
    g = os.environ.get("GITHUB_ENV")
    if g:
        with open(g, "a", encoding="utf-8") as h:
            h.write(f"DENEME={deneme}\n")
    print(f"SAHIPLENDI deneme {deneme} (onceki durum {du or 'yok'})")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1], sys.argv[2]))
    except SystemExit as e:
        if isinstance(e.code, str):
            print(e.code)
            sys.exit(1)
        raise
