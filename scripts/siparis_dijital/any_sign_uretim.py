#!/usr/bin/env python3
"""Any Sign Pair uretim ADAPTORU (U2, 18 Ara 2026). G1 (Open When mektup seti) / G2 (ask kuponu) PDF uretim kodu bu depoda HENUZ YOK
(U2 pilot calismasi: uret_g1.py, uret_g2.py, ortak.py; ayri commit'le eklenecek). Bu modul arayuzu soyutlar:

    uret(urun, cift, cikti_dir) -> [Path, ...]       urun: "G1" | "G2"; cift: 78 adlandirmasi (ornek "PISCES_SCORPIO")

Uretim modulu dizini: ANY_SIGN_URETIM_DIR ortam degiskeni (yoksa <depo>/scripts/dijital_g1g2). Modul ayri ALT SURECTE yuklenir
(uretim kodunun kendi `ortak` modulu siparis_otomatik/ortak.py ile ad cakismasi olmasin). Modulde sirasiyla:
  1) uret(cift, cikti_dir) -> list[path]   (varsayilan arayuz)
  2) calistir(cift, sadece_pdf=True) -> (pdf, ...)   (U2 pilot kodu; PDF'ler cikti_dir'e kopyalanir)
Donen her dosya var, bos degil, .pdf olmali; yoksa UretimHatasi (cagiran URETMEZ, Serdar'a UYARI yazar).
"""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

KOK = Path(__file__).resolve().parents[2]
MODUL = {"G1": "uret_g1", "G2": "uret_g2"}
URUN_AD = {"G1": "Open When mektup seti", "G2": "Ask kuponu kitapcigi"}
SURE_SN = 900

_ALT = r"""
import json, os, shutil, sys
d, mod, cift, out = sys.argv[1:5]
sys.path.insert(0, d)
os.chdir(d)
m = __import__(mod)
if hasattr(m, "uret"):
    r = [str(p) for p in m.uret(cift, out)]
elif hasattr(m, "calistir"):
    r = []
    for p in m.calistir(cift, sadece_pdf=True):
        h = os.path.join(out, os.path.basename(p))
        shutil.copy2(p, h)
        r.append(h)
else:
    raise SystemExit("uretim modulunde uret / calistir yok")
print("SONUC_JSON " + json.dumps(r))
"""


class UretimHatasi(RuntimeError):
    pass


def uretim_dizini():
    return Path(os.environ.get("ANY_SIGN_URETIM_DIR") or (KOK / "scripts" / "dijital_g1g2"))


def uret(urun, cift, cikti_dir, dizin=None, python=None):
    if urun not in MODUL:
        raise UretimHatasi(f"bilinmeyen urun: {urun}")
    d = Path(dizin) if dizin else uretim_dizini()
    if not (d / f"{MODUL[urun]}.py").is_file():
        raise UretimHatasi(f"uretim kodu yok: {MODUL[urun]}.py (ANY_SIGN_URETIM_DIR)")
    out = Path(cikti_dir)
    out.mkdir(parents=True, exist_ok=True)
    try:
        r = subprocess.run([python or sys.executable, "-c", _ALT, str(d), MODUL[urun], cift, str(out.resolve())],
                           capture_output=True, text=True, timeout=SURE_SN, env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    except subprocess.TimeoutExpired:
        raise UretimHatasi(f"uretim {SURE_SN} sn'de bitmedi")
    if r.returncode != 0:
        son = (r.stderr or r.stdout or "").strip().splitlines()[-1:] or ["?"]
        raise UretimHatasi(f"uretim FAIL (cikis {r.returncode}): {son[0][:200]}")
    satir = [s for s in r.stdout.splitlines() if s.startswith("SONUC_JSON ")]
    if not satir:
        raise UretimHatasi("uretim sonucu okunamadi")
    yollar = [Path(p) for p in json.loads(satir[-1][len("SONUC_JSON "):])]
    if not yollar:
        raise UretimHatasi("uretim dosya vermedi")
    for p in yollar:
        if not p.is_file() or p.stat().st_size == 0 or p.suffix.lower() != ".pdf":
            raise UretimHatasi(f"gecersiz cikti: {p.name}")
        if p.parent.resolve() != out.resolve():
            h = out / p.name
            shutil.copy2(p, h)
    return [out / p.name for p in yollar]
