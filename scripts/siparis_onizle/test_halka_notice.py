#!/usr/bin/env python3
"""O3 F testi (4 Ara 2026, plan K10): HALKA_KAPI_ATLA notice satirlari. Ag KAPALI; GERCEK adim metinleri yaml'dan, bash -e (siparis-giris
'Repo degiskenleri') ve is akisinin kabuguyla, sahte ortam. Deger yalniz depo degiskeni (musteri verisi yok).
  1) siparis-giris yonlendir 'Repo degiskenleri': HALKA_KAPI_ATLA=${V_HALKA:-TANIMSIZ}; env V_HALKA = vars.HALKA_KAPI_ATLA.
  2) siparis-yardimci siparis_v2 'Kapilar': set -uo pipefail'den hemen sonraki satir tek notice (motor ref d2b414ee + HALKA_KAPI_ATLA);
     RENK bos FAIL'inde de basilir; env HALKA_KAPI_ATLA = vars.HALKA_KAPI_ATLA."""
import os
import socket
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml


def _ag_yok(*a, **k):
    raise AssertionError("gercek ag acilmaya calisildi")


socket.socket.connect = _ag_yok
socket.create_connection = _ag_yok
KOK = Path(__file__).resolve().parents[2]
HATA = []


def kontrol(ad, kosul, ek=""):
    print(("PASS " if kosul else "FAIL ") + ad + (f" [{ek}]" if ek and not kosul else ""))
    if not kosul:
        HATA.append(ad)


def adim(wf, is_, bas):
    y = yaml.safe_load((KOK / ".github/workflows" / wf).read_text(encoding="utf-8"))
    return next(s for s in y["jobs"][is_]["steps"] if str(s.get("name", "")).startswith(bas))


def kos(metin, env_ek, kabuk=("bash", "-e", "-c")):
    with tempfile.TemporaryDirectory() as t:
        env = dict(PATH=os.environ["PATH"], HOME=t, GITHUB_ENV=str(Path(t) / "env"), GITHUB_OUTPUT=str(Path(t) / "out"), **env_ek)
        r = subprocess.run(list(kabuk) + [metin], env=env, capture_output=True, text=True, timeout=30, cwd=t)
        return r.returncode, r.stdout + r.stderr


# 1) siparis-giris
A = adim("siparis-giris.yml", "yonlendir", "Repo degiskenleri")
kontrol("siparis-giris: env V_HALKA = vars.HALKA_KAPI_ATLA", A["env"].get("V_HALKA") == "${{ vars.HALKA_KAPI_ATLA }}", A.get("env"))
ENV = dict(GPT_REF="d2b414ee", ESKI_RENK_REF="b8c8c4b", WP_REF="360cbef")
for deger, bek in ((None, "TANIMSIZ"), ("", "TANIMSIZ"), ("1", "1"), ("0", "0")):
    rc, out = kos(A["run"], {**ENV, **({} if deger is None else {"V_HALKA": deger})})
    sat = [s for s in out.splitlines() if s.startswith("::notice title=REPO DEGISKENLERI::")]
    kontrol(f"siparis-giris notice: V_HALKA={deger!r} -> HALKA_KAPI_ATLA={bek} (tek notice satiri, cikis 0)",
            rc == 0 and len(sat) == 1 and f" HALKA_KAPI_ATLA={bek} " in sat[0] + " ", out[-300:])
# 2) siparis-yardimci siparis_v2 Kapilar
B = adim("siparis-yardimci.yml", "siparis_v2", "Kapilar")
sat = B["run"].splitlines()
kontrol("siparis-yardimci Kapilar: env HALKA_KAPI_ATLA = vars.HALKA_KAPI_ATLA", B["env"].get("HALKA_KAPI_ATLA") == "${{ vars.HALKA_KAPI_ATLA }}")
kontrol("siparis-yardimci Kapilar: 1. satir 'set -uo pipefail', 2. satir notice (motor ref d2b414ee, HALKA_KAPI_ATLA=${HALKA_KAPI_ATLA:-TANIMSIZ})",
        sat[0].strip() == "set -uo pipefail" and sat[1].strip().startswith('echo "::notice title=REPO DEGISKENLERI::motor ref d2b414ee HALKA_KAPI_ATLA=${HALKA_KAPI_ATLA:-TANIMSIZ}"'),
        sat[:2])
kontrol("siparis-yardimci Kapilar: notice tek (adimda bir kez)", sum("HALKA_KAPI_ATLA=${HALKA_KAPI_ATLA" in s for s in sat) == 1)
for deger, bek in ((None, "TANIMSIZ"), ("", "TANIMSIZ"), ("1", "1")):
    rc, out = kos(B["run"], {} if deger is None else {"HALKA_KAPI_ATLA": deger}, kabuk=("bash", "--noprofile", "--norc", "-e", "-o", "pipefail", "-c"))
    ns = [s for s in out.splitlines() if s.startswith("::notice title=REPO DEGISKENLERI::")]
    kontrol(f"siparis-yardimci notice: HALKA_KAPI_ATLA={deger!r} -> {bek}; RENK bos FAIL'inde de ilk satir notice (cikis != 0)",
            rc != 0 and len(ns) == 1 and ns[0].endswith(f"motor ref d2b414ee HALKA_KAPI_ATLA={bek}") and out.splitlines()[0] == ns[0]
            and "::error::RENK bos" in out, out[-300:])
print("halka notice testi: %d FAIL" % len(HATA))
sys.exit(1 if HATA else 0)
