#!/usr/bin/env python3
"""kupa-orchard78.yml isim / mesaj gizliligi (5 Ara 2026, Merkez KARARLAR_20261205_77 madde 5). AG KAPALI (soket kapatilir; alt surec yalniz
bash + jq). Sahte degerler; gercek musteri verisi YOK.
  1) Statik: is akisinin HICBIR alaninda (env, run, with, if, name) ${{ inputs.isim1 | isim2 | mesaj }} / github.event.inputs.* yok.
  2) Gercek adim: 'Uret' adiminin maske blogu bash -e ile sahte olay dosyasiyla kosar: degerler yalniz ::add-mask:: satirinda; cok satirli
     deger maskeden ONCE reddedilir (ikinci satir loga dusmez); '*' glob genisletmez (set -f); degerler degiskenlere aynen gecer.
  3) Mutasyon: env'e ${{ inputs.isim1 }} eklenince statik tarama FAIL verir; tek satir kapisi kaldirilinca ikinci satir loga duser.
Kullanim: python3 scripts/guvenlik/test_kupa_orchard_maske.py   (cikis 0 = hepsi PASS)"""
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path


def _ag_yok(*a, **k):
    raise AssertionError("gercek ag acilmaya calisildi")


socket.socket.connect = _ag_yok
socket.create_connection = _ag_yok
socket.getaddrinfo = _ag_yok
urllib.request.urlopen = _ag_yok

import yaml  # noqa: E402

KOK = Path(__file__).resolve().parents[2]
WF = KOK / ".github" / "workflows" / "kupa-orchard78.yml"
TD = Path(tempfile.mkdtemp(prefix="kom_"))
SONUC = []
I1, I2, MSJ = "Zeynepnur", "Kristoffer", "Forever under one sky"
RX = re.compile(r"\$\{\{[^}]*\b(?:inputs|github\.event\.inputs)\.(isim1|isim2|mesaj)\b[^}]*\}\}")


def t(ad, ok, ek=""):
    SONUC.append((ad, bool(ok), ek))


def tara(metin):
    return [m.group(1) for m in RX.finditer(metin)] + (["toJSON(inputs)"] if re.search(r"toJSON\(\s*(github\.event\.)?inputs\s*\)", metin) else [])


def maske_blogu(run):
    s = run.splitlines()
    bas = next(i for i, x in enumerate(s) if x.strip().startswith("set -uo pipefail"))
    son = next(i for i, x in enumerate(s) if x.strip().startswith("MESAJ=") or "MESAJ=$(" in x)
    return "\n".join(s[bas:son + 1]) + '\necho "SONRA $ISIM1|$ISIM2|$MESAJ" > "$CIKTI"\necho BITTI\n'


def kos(betik, inputs):
    olay = TD / "olay.json"
    olay.write_text(json.dumps({"inputs": inputs}), encoding="utf-8")
    (TD / "glob_izi_dosyasi.txt").write_text("x")
    f = TD / "adim.sh"
    f.write_text(betik, encoding="utf-8")
    r = subprocess.run(["/bin/bash", "--noprofile", "--norc", "-e", str(f)], cwd=str(TD), capture_output=True, text=True, timeout=60,
                       env=dict(PATH="/usr/bin:/bin", GITHUB_EVENT_PATH=str(olay), CIKTI=str(TD / "cikti.txt")))
    return r.returncode, r.stdout + r.stderr


def main():
    metin = WF.read_text(encoding="utf-8")
    t("1 statik: isim1 / isim2 / mesaj ${{ }} ile hicbir alanda yok (env dahil)", not tara(metin), str(tara(metin)))
    t("1 mutasyon: env'e ${{ inputs.isim1 }} eklenince tarama yakalar", tara(metin + "\n          ISIM1: ${{ inputs.isim1 }}\n") == ["isim1"])
    y = yaml.safe_load(metin)
    adim = next(s for s in y["jobs"]["uret"]["steps"] if "Uret" in str(s.get("name", "")))
    t("1 adim env'inde ISIM1 / ISIM2 / MESAJ yok", not set(adim.get("env") or {}) & {"ISIM1", "ISIM2", "MESAJ"}, str(sorted(adim.get("env") or {})))
    b = maske_blogu(adim["run"])
    rc, o = kos(b, dict(isim1=I1, isim2=I2, mesaj=MSJ))
    acik = [x for x in o.splitlines() if not x.startswith("::add-mask::") and any(v in x for v in (I1, I2, MSJ))]
    t("2 bilinen PASS: degerler yalniz ::add-mask:: satirinda, adim devam eder, degiskenlere aynen gecer", rc == 0 and not acik and "BITTI" in o
      and f"::add-mask::{MSJ}" in o and f"::add-mask::{I1.upper()}" in o and (TD / "cikti.txt").read_text().strip() == f"SONRA {I1}|{I2}|{MSJ}", o[-300:])
    rc, o = kos(b, dict(isim1=I1 + "\nGizliIkinciSatir", isim2=I2, mesaj=MSJ))
    t("2 bilinen FAIL: cok satirli isim -> ret maskeden ONCE, ikinci satir loga dusmez", rc == 1 and "GizliIkinciSatir" not in o and "BITTI" not in o, o[-300:])
    rc, o = kos(b, dict(isim1="* q", isim2=I2, mesaj=MSJ))
    t("2 set -f: '*' isim dosya adina genislemez", rc == 0 and "glob_izi_dosyasi" not in o, o[-300:])
    rc, o = kos(b.replace("set -f", ":", 1), dict(isim1="* q", isim2=I2, mesaj=MSJ))
    t("3 mutasyon: set -f kaldirilinca dosya adi loga duser", "glob_izi_dosyasi" in o, o[-300:])
    m = b.replace("""case "$v" in *$'\\n'*|*$'\\r'*) echo "::error::$k tek satir olmali (deger basilmadi)"; exit 1;; esac; """, "", 1)
    rc, o = kos(m, dict(isim1=I1 + "\nGizliIkinciSatir", isim2=I2, mesaj=MSJ))
    t("3 mutasyon: tek satir kapisi kaldirilinca ikinci satir loga duser", m != b and "GizliIkinciSatir" in o, o[-300:])
    shutil.rmtree(TD, ignore_errors=True)
    for ad, ok, ek in SONUC:
        print(("PASS " if ok else "FAIL ") + ad + ("" if ok else f"  [{ek}]"))
    gec = sum(1 for _, ok, _ in SONUC if ok)
    print(f"SONUC: {gec}/{len(SONUC)} PASS")
    return 0 if gec == len(SONUC) else 1


if __name__ == "__main__":
    sys.exit(main())
