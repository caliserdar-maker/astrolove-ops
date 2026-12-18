#!/usr/bin/env python3
"""Any Sign Pair uretim ADAPTORU (U2, 18 Ara 2026). G1 (Open When mektup seti) / G2 (ask kuponu) PDF uretim kodu:
scripts/siparis_dijital/dijital_g1g2/ (uret_g1.py, uret_g2.py, g1g2_ortak.py; sembol onbellegi once sembol_onbellek.py ile hazirlanir,
dizini ANY_SIGN_SEMBOL_ONBELLEK; onbellek yoksa uretim UretimHatasi verir). Bu modul arayuzu soyutlar:

    uret(urun, cift, cikti_dir) -> [Path, ...]       urun: "G1" | "G2"; cift: 78 adlandirmasi (ornek "PISCES_SCORPIO")

Uretim modulu dizini: varsayilan <depo>/scripts/siparis_dijital/dijital_g1g2; ANY_SIGN_URETIM_DIR yalniz gecersiz kilma. Modul ayri ALT SURECTE yuklenir
(uretim kodunun kendi `ortak` modulu siparis_otomatik/ortak.py ile ad cakismasi olmasin). Modulde sirasiyla:
  1) uret(cift, cikti_dir) -> list[path]   (varsayilan arayuz)
  2) calistir(cift, sadece_pdf=True) -> (pdf, ...)   (U2 pilot kodu; PDF'ler cikti_dir'e kopyalanir)
Donen her dosya var, bos degil, .pdf olmali; yoksa UretimHatasi (cagiran URETMEZ, Serdar'a UYARI yazar).
Yorumlayici: ANY_SIGN_PYTHON (dijital_g1g2/requirements.txt pinli venv'in python'u; yoksa bu surecin python'u; surum tutmazsa uretim
SurumHatasi verir). Alt surece ortam SUZULUR (yalniz IZINLI_ORTAM + PYTHON* + ANY_SIGN_* + LC_*): TOKEN_FILE, ETSY_*, GH_TOKEN, RCLONE_* gibi sirler gecmez.
Donusten sonra cikti_dir'de yalniz donen PDF'ler kalir (uretim kodunun ara dosyalari silinir; yuklenen klasore karismaz).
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
# Alt surece gecen ortam degiskenleri (buyuk harfle karsilastirilir). Sir tasiyan hicbir ad burada yok.
IZINLI_ORTAM = {"PATH", "PATHEXT", "HOME", "USERPROFILE", "HOMEDRIVE", "HOMEPATH", "SYSTEMROOT", "SYSTEMDRIVE", "WINDIR", "COMSPEC",
                "TEMP", "TMP", "TMPDIR", "LANG", "LANGUAGE", "TZ", "APPDATA", "LOCALAPPDATA", "PROGRAMDATA", "PROGRAMFILES",
                "FONTCONFIG_PATH", "FONTCONFIG_FILE", "VIRTUAL_ENV", "LD_LIBRARY_PATH", "NUMBER_OF_PROCESSORS"}
IZINLI_ONEK = ("PYTHON", "ANY_SIGN_", "LC_")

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


def suzulmus_ortam(kaynak=None):
    kaynak = os.environ if kaynak is None else kaynak
    env = {k: v for k, v in kaynak.items() if k.upper() in IZINLI_ORTAM or k.upper().startswith(IZINLI_ONEK)}
    env["PYTHONIOENCODING"] = "utf-8"
    return env


def yalniz_bunlar(klasor, dosyalar):
    """klasor altinda dosyalar disindaki her dosya / bos kalan alt klasor silinir (uretim ara dosyalari yuklenmez)."""
    klasor = Path(klasor)
    tut = {Path(d).resolve() for d in dosyalar}
    for p in sorted(klasor.rglob("*"), key=lambda x: -len(x.parts)):
        if p.is_symlink() or p.is_file():
            if p.resolve() not in tut:
                p.unlink()
        elif p.is_dir() and not any(p.iterdir()):
            p.rmdir()


def uretim_dizini():
    return Path(os.environ.get("ANY_SIGN_URETIM_DIR") or (KOK / "scripts" / "siparis_dijital" / "dijital_g1g2"))


def python_yolu(python=None):
    """uretim yorumlayicisi: arguman > ANY_SIGN_PYTHON (dijital_g1g2/requirements.txt venv'i) > bu surec. Yoksa UretimHatasi.
    Surum uyusmazligini uretim kodu (g1g2_ortak.surum_kontrol) yakalar: SurumHatasi -> UretimHatasi -> akista UYARI."""
    py = python or os.environ.get("ANY_SIGN_PYTHON") or sys.executable
    if not Path(py).is_file():
        raise UretimHatasi("uretim python'u yok (ANY_SIGN_PYTHON)")
    return str(py)


def uret(urun, cift, cikti_dir, dizin=None, python=None):
    if urun not in MODUL:
        raise UretimHatasi(f"bilinmeyen urun: {urun}")
    d = Path(dizin) if dizin else uretim_dizini()
    if not (d / f"{MODUL[urun]}.py").is_file():
        raise UretimHatasi(f"uretim kodu yok: {MODUL[urun]}.py (ANY_SIGN_URETIM_DIR)")
    py = python_yolu(python)
    out = Path(cikti_dir)
    out.mkdir(parents=True, exist_ok=True)
    try:
        r = subprocess.run([py, "-c", _ALT, str(d), MODUL[urun], cift, str(out.resolve())],
                           capture_output=True, text=True, timeout=SURE_SN, env=suzulmus_ortam())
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
    sonuc = [out / p.name for p in yollar]
    if len({p.name for p in sonuc}) != len(sonuc):
        raise UretimHatasi("uretim ayni adli iki dosya verdi")
    yalniz_bunlar(out, sonuc)
    return sonuc
