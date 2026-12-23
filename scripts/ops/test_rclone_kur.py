#!/usr/bin/env python3
"""O3 G testi (4 Ara 2026, KARARLAR_20261204_215, plan K13): scripts/rclone_kur.sh ve siparis is akislarinin rclone kurulum noktalari.
Ag KAPALI: curl / sudo / pip / python sahte (PATH), gercek indirme YOK (gercek indirme yalniz CI'da hat-o3-test.yml ayri adiminda).
  a) kabuk testi: sahte curl sahte zip verir. Gercek betik (sabit SHA) -> SHA uyusmaz -> cikis 1, kurulum YOK (bilinen FAIL); betigin
     yalniz SHA sabiti sahte zip'in SHA'si yapilmis kopyasi -> kurulum + surum v1.76.0 (bilinen PASS); curl hatasi -> cikis != 0;
     surum v1.75 ikilisi (SHA tutsa da) -> cikis 1. Betik sabitleri: v1.76.0, linux-amd64.zip URL, Merkez SHA256.
  b) is akislari: adinda 'siparis' gecen tum is akislarinda rclone-current / install.sh YOK; her kurulum adimi betigi cagirir ve betik
     o iste daha ONCE checkout edilmis yoldadir (kok checkout ref'siz; ops/ sparse scripts/siparis_onizle; _rck sparse betik).
  c) her kurulum adiminin GERCEK metni (yaml) is akisinin kabuguyla, sahte araclarla kosar: SHA tutan kopya -> cikis 0 + rclone kurulu;
     gercek betik (SHA tutmaz) -> adim cikisi != 0 (hata yutulmaz)."""
import hashlib
import io
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

import yaml


def _ag_yok(*a, **k):
    raise AssertionError("gercek ag acilmaya calisildi")


socket.socket.connect = _ag_yok
socket.create_connection = _ag_yok
KOK = Path(__file__).resolve().parents[2]
BETIK = KOK / "scripts" / "rclone_kur.sh"
SHA = "b00f00b3266c3764413afe599d3ec316f6f43b3e0ea8a0bc1d186d2133e46df7"
URL = "https://downloads.rclone.org/v1.76.0/rclone-v1.76.0-linux-amd64.zip"
HATA = []


def kontrol(ad, kosul, ek=""):
    print(("PASS " if kosul else "FAIL ") + ad + (f" [{ek}]" if ek and not kosul else ""))
    if not kosul:
        HATA.append(ad)


def sahte_zip(surum="v1.76.0"):
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        zi = zipfile.ZipInfo("rclone-v1.76.0-linux-amd64/rclone"); zi.external_attr = 0o755 << 16
        z.writestr(zi, f"#!/bin/sh\necho 'rclone {surum}'\necho '- os/version: sahte'\n")
        z.writestr("rclone-v1.76.0-linux-amd64/README.txt", "x")
    return b.getvalue()


SAHTE_CURL = r'''#!/bin/bash
o=""; u=""; while [ $# -gt 0 ]; do case "$1" in -o) o="$2"; shift 2;; -*) shift;; *) u="$1"; shift;; esac; done
echo "CURL $u" >> "$SAHTE_LOG"
[ "${SAHTE_CURL_HATA:-0}" = "1" ] && exit 22
[ "$u" = "$SAHTE_URL" ] || { echo "sahte curl: beklenmeyen URL $u" >&2; exit 22; }
cp "$SAHTE_ZIP" "$o"
'''
SAHTE_SUDO = '#!/bin/bash\necho "SUDO $*" >> "$SAHTE_LOG"\n[ "$1" = "apt-get" ] && exit 0\nexec "$@"\n'
SAHTE_NOOP = '#!/bin/bash\necho "NOOP $(basename "$0") $*" >> "$SAHTE_LOG"\nexit 0\n'


def ortam(d, zip_bayt):
    (d / "bin").mkdir(exist_ok=True); (d / "hedef").mkdir(exist_ok=True); (d / "home").mkdir(exist_ok=True)
    (d / "z.zip").write_bytes(zip_bayt)
    for ad, ic in (("curl", SAHTE_CURL), ("sudo", SAHTE_SUDO), ("pip", SAHTE_NOOP), ("pip3", SAHTE_NOOP), ("python", SAHTE_NOOP),
                   ("python3", SAHTE_NOOP), ("apt-get", SAHTE_NOOP)):
        (d / "bin" / ad).write_text(ic); (d / "bin" / ad).chmod(0o755)
    (d / "log").write_text(""); (d / "env").write_text("")
    return dict(PATH=f"{d / 'bin'}:{d / 'hedef'}:/usr/bin:/bin", HOME=str(d / "home"), SAHTE_LOG=str(d / "log"), SAHTE_ZIP=str(d / "z.zip"),
                SAHTE_URL=URL, RCLONE_KUR_HEDEF=str(d / "hedef"), GITHUB_ENV=str(d / "env"), GITHUB_OUTPUT=str(d / "out"),
                GITHUB_STEP_SUMMARY=str(d / "ozet"), GITHUB_WORKSPACE=str(d))


def betik_kopya(hedef, sha):
    t = BETIK.read_text()
    assert t.count(f"SHA={SHA}\n") == 1
    hedef.parent.mkdir(parents=True, exist_ok=True); hedef.write_text(t.replace(f"SHA={SHA}\n", f"SHA={sha}\n"))


# ---------- a) kabuk testi ----------
t = BETIK.read_text()
kontrol("betik sabitleri: SURUM=v1.76.0, SHA Merkez degeri, URL v1.76.0 linux-amd64.zip, sha256sum -c, set -euo pipefail",
        "SURUM=v1.76.0\n" in t and f"SHA={SHA}\n" in t and 'URL="https://downloads.rclone.org/${SURUM}/rclone-${SURUM}-linux-amd64.zip"' in t
        and "sha256sum -c" in t and "set -euo pipefail" in t
        and not any(x in s for s in t.splitlines() if not s.lstrip().startswith("#") for x in ("rclone-current", "install.sh")))
Z = sahte_zip(); ZSHA = hashlib.sha256(Z).hexdigest()
with tempfile.TemporaryDirectory() as td:
    d = Path(td); env = ortam(d, Z)
    r = subprocess.run(["bash", str(BETIK)], env=env, capture_output=True, text=True, timeout=60)
    kontrol("bilinen FAIL: gercek betik + sahte zip (SHA tutmaz) -> cikis 1, ::error RCLONE SHA256, rclone KURULMADI",
            r.returncode == 1 and "::error title=RCLONE SHA256::" in r.stdout and not (d / "hedef" / "rclone").exists(), r.stdout + r.stderr)
    kontrol("curl dogru URL ile cagrildi (v1.76.0)", f"CURL {URL}" in (d / "log").read_text(), (d / "log").read_text())
    betik_kopya(d / "k" / "rclone_kur.sh", ZSHA)
    r = subprocess.run(["bash", str(d / "k" / "rclone_kur.sh")], env=env, capture_output=True, text=True, timeout=60)
    kontrol("bilinen PASS: SHA tutan kopya -> cikis 0, rclone hedefte, surum satiri 'rclone v1.76.0'",
            r.returncode == 0 and (d / "hedef" / "rclone").exists() and r.stdout.strip() == "rclone v1.76.0", r.stdout + r.stderr)
    (d / "hedef" / "rclone").unlink()
    r = subprocess.run(["bash", str(d / "k" / "rclone_kur.sh")], env={**env, "SAHTE_CURL_HATA": "1"}, capture_output=True, text=True, timeout=60)
    kontrol("bilinen FAIL: curl hatasi -> cikis != 0, kurulum yok", r.returncode != 0 and not (d / "hedef" / "rclone").exists(), r.stdout + r.stderr)
    Z2 = sahte_zip("v1.75.0"); (d / "z.zip").write_bytes(Z2); betik_kopya(d / "k2" / "rclone_kur.sh", hashlib.sha256(Z2).hexdigest())
    r = subprocess.run(["bash", str(d / "k2" / "rclone_kur.sh")], env=env, capture_output=True, text=True, timeout=60)
    kontrol("bilinen FAIL: SHA tutar ama ikili v1.75.0 -> cikis 1, ::error RCLONE SURUM", r.returncode == 1 and "RCLONE SURUM" in r.stdout, r.stdout + r.stderr)

# ---------- b) is akislari: kurulum noktalari ----------
W = KOK / ".github" / "workflows"
SIP = sorted(p for p in W.glob("*.yml") if "siparis" in p.name)
kontrol(f"adinda 'siparis' gecen is akisi: {len(SIP)} (18 bekleniyor; 5 Ara +siparis-otomatik, +siparis-otomatik-tara; 10 Ara +camstd-siparis; 23 Ara +siparis-yeni)", len(SIP) == 18, [p.name for p in SIP])
kalan = [p.name for p in SIP if re.search(r"rclone-current|rclone\.org/install\.sh|apt-get install[^\n]*rclone", p.read_text(encoding="utf-8"))]
kontrol("siparis is akislarinda rclone-current / install.sh / apt rclone KALMADI", not kalan, kalan)
ADIMLAR = []
for p in SIP:
    y = yaml.safe_load(p.read_text(encoding="utf-8"))
    for jn, j in y["jobs"].items():
        ck = []
        for i, s in enumerate(j.get("steps") or []):
            if "checkout" in str(s.get("uses", "")):
                ck.append(s.get("with") or {})
            r = s.get("run") or ""
            for m in re.finditer(r"bash (\S*)scripts/rclone_kur\.sh", r):
                on = m.group(1)
                if on == "":
                    ok = any(not w.get("path") and not w.get("ref") and (not w.get("sparse-checkout") or (w.get("sparse-checkout-cone-mode", True)
                             and str(w["sparse-checkout"]).startswith("scripts/"))) for w in ck)
                elif on == "ops/":
                    ok = any(w.get("path") == "ops" and not w.get("ref") and str(w.get("sparse-checkout", "")).startswith("scripts/") for w in ck)
                elif on == "_rck/":
                    ok = any(w.get("path") == "_rck" and not w.get("ref") and w.get("sparse-checkout") == "scripts/rclone_kur.sh"
                             and w.get("sparse-checkout-cone-mode") is False for w in ck)
                else:
                    ok = False
                ADIMLAR.append((p.name, jn, s.get("name") or "-", on, ok, s, j, y))
kontrol(f"kurulum adimi sayisi 29 (siparis-*.yml 24 + by-siparis-ornek, etsy-siparis-ozet, kupa-siparis, olcek-tani-siparis; 5 Ara +2 otomatik, +1 siparis-giris eski istek modu; 10 Ara +1 camstd-siparis; 23 Ara +1 siparis-yeni)",
        len(ADIMLAR) == 29 and sum(a[0].startswith("siparis-") for a in ADIMLAR) == 24, [(a[0], a[1]) for a in ADIMLAR])
for a in ADIMLAR:
    kontrol(f"{a[0]} {a[1]} '{a[2]}': betik ({a[3] or 'kok'}scripts/rclone_kur.sh) daha once checkout edilen yolda", a[4])
for f, rx in (("siparis-giris.yml", r"rclone_kur"), ("siparis-dijital.yml", r"rclone_kur")):
    n = len(re.findall(rx, (W / f).read_text(encoding="utf-8")))
    kontrol(f"{f}: betik cagrisi var ({n})", n >= 1)

# ---------- c) gercek adim metinleri, sahte araclar ----------
for ad, jn, sn, on, ok, s, j, y in ADIMLAR:
    kabuk = s.get("shell") or (j.get("defaults") or {}).get("run", {}).get("shell") or (y.get("defaults") or {}).get("run", {}).get("shell")
    kom = ["bash", "--noprofile", "--norc", "-e", "-o", "pipefail"] if kabuk == "bash" else ["bash", "-e"]
    if kabuk not in (None, "bash"):
        kontrol(f"{ad} {jn}: beklenmeyen kabuk {kabuk}", False); continue
    for bilinen, sha in (("PASS", ZSHA), ("FAIL", None)):
        with tempfile.TemporaryDirectory() as td:
            d = Path(td); env = ortam(d, Z)
            yer = d / on / "scripts" / "rclone_kur.sh"
            if sha:
                betik_kopya(yer, sha)
            else:
                yer.parent.mkdir(parents=True, exist_ok=True); shutil.copy(BETIK, yer)
            (d / "adim.sh").write_text(s["run"])
            r = subprocess.run(kom + [str(d / "adim.sh")], cwd=d, env={**env, **{k: "" for k in (s.get("env") or {})}}, capture_output=True, text=True, timeout=60)
            if bilinen == "PASS":
                kontrol(f"adim PASS {ad} {jn} '{sn}': SHA tutan betik -> cikis 0, rclone kurulu", r.returncode == 0 and (d / "hedef" / "rclone").exists(),
                        (r.stdout + r.stderr)[-300:])
            else:
                kontrol(f"adim FAIL {ad} {jn} '{sn}': gercek betik (SHA tutmaz) -> adim cikisi != 0, rclone yok", r.returncode != 0
                        and not (d / "hedef" / "rclone").exists(), (r.stdout + r.stderr)[-300:])
print("rclone kurulum testi: %d FAIL" % len(HATA))
sys.exit(1 if HATA else 0)
