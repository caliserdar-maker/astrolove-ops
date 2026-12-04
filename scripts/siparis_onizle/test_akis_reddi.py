#!/usr/bin/env python3
"""O3 B testi (4 Ara 2026, plan bolum 0 tek akis; KARARLAR_20261204_213/214): siparis-giris.yml 'Karar' adiminin GERCEK metni (yaml'dan)
bash -e ile sahte olay dosyasiyla kosar. Ag KAPALI (socket); alt surec yalniz bash + jq + base64. Sahte receipt 900000001, sahte isimler.
Bilinen PASS: DB baski, DB dijital, PW dijital, CI, WP, yeni_yol=ac + CI -> eski yol (ret degil), anahtar 0 + CI / WP -> eski.
Bilinen FAIL: MB her teslim (kuru dahil, yeni_yol=ac dahil), PW baski, PW teslimsiz, DB / PW eski yol (SIPARIS_GPT_ACIK=0).
Ret: cikis != 0, '::error title=YANLIS AKIS::', GITHUB_OUTPUT bos, maske satiri YOK (receipt / isim islenmeden), receipt hicbir yerde yok.
Yapi: eski / yeni / yol_kapisi isleri yonlendir'e bagli (ret -> uretim ve Drive isleri kosmaz)."""
import json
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
WF = yaml.safe_load((KOK / ".github/workflows/siparis-giris.yml").read_text(encoding="utf-8"))
ADIM = next(s for s in WF["jobs"]["yonlendir"]["steps"] if s.get("name") == "Karar")
HATA = []
RECEIPT = "900000001"


def kontrol(ad, kosul, ek=""):
    print(("PASS " if kosul else "FAIL ") + ad + (f" [{ek}]" if ek and not kosul else ""))
    if not kosul:
        HATA.append(ad)


def kos(renk, teslim, acik="1", yeni_yol="anahtar", kuru=False):
    with tempfile.TemporaryDirectory() as t:
        d = Path(t)
        ins = dict(receipt=RECEIPT, cift="CANCER_LEO", isim1="Testa", isim2="Testb", mesaj_b64="VGVzdCBtZXNzYWdlIG9uZQ==", renk=renk, olcu="11x14",
                   yeni_yol=yeni_yol, tagline_kerning="kapali", kuru="true" if kuru else "false")
        if teslim is not None:
            ins["teslim"] = teslim
        (d / "olay.json").write_text(json.dumps({"inputs": ins}))
        (d / "out").write_text(""); (d / "sum").write_text("")
        env = dict(PATH=os.environ["PATH"], GITHUB_EVENT_PATH=str(d / "olay.json"), GITHUB_OUTPUT=str(d / "out"), GITHUB_STEP_SUMMARY=str(d / "sum"),
                   ACIK=acik, GPT_REF="d2b414ee", ESKI_RENK_REF="b8c8c4b", WP_REF="360cbef", HOME=str(d))
        r = subprocess.run(["bash", "-e", "-c", ADIM["run"]], env=env, capture_output=True, text=True, timeout=60)
        return r.returncode, r.stdout + r.stderr, (d / "out").read_text()


PASS_ORNEK = (("DB baski", "DEEP_BLACK", "baski", "1", "anahtar", "yeni"), ("DB dijital", "DEEP_BLACK", "dijital", "1", "anahtar", "yeni"),
              ("PW dijital", "PURE_WHITE", "dijital", "1", "anahtar", "yeni"), ("CI dijital", "CHAMPAGNE_IVORY", "dijital", "1", "anahtar", "eski"),
              ("CI baski", "CHAMPAGNE_IVORY", "baski", "1", "anahtar", "eski"), ("WP dijital", "WARM_PARCHMENT", "dijital", "1", "anahtar", "eski"),
              ("WP baski", "WARM_PARCHMENT", "baski", "1", "anahtar", "eski"), ("yeni_yol=ac + CI -> eski yol", "CHAMPAGNE_IVORY", "dijital", "1", "ac", "eski"),
              ("yeni_yol=ac + WP -> eski yol", "WARM_PARCHMENT", "baski", "0", "ac", "eski"), ("anahtar 0 + CI -> eski", "CHAMPAGNE_IVORY", "baski", "0", "anahtar", "eski"),
              ("anahtar 0 + DB yeni_yol=ac -> yeni", "DEEP_BLACK", "baski", "0", "ac", "yeni"), ("anahtar 0 + PW dijital yeni_yol=ac -> yeni", "PURE_WHITE", "dijital", "0", "ac", "yeni"))
for ad, renk, tes, acik, yy, bek in PASS_ORNEK:
    rc, out, go = kos(renk, tes, acik, yy)
    kontrol(f"bilinen PASS {ad}: cikis 0, yol={bek}", rc == 0 and go.strip() == f"yol={bek}" and "YANLIS AKIS" not in out, f"{rc} {go!r} {out[-200:]}")
rc, out, go = kos("DEEP_BLACK", "dijital", kuru=True)
kontrol("bilinen PASS DB kuru: yol=kuru-yeni", rc == 0 and go.strip() == "yol=kuru-yeni", f"{rc} {go!r}")

FAIL_ORNEK = (("MB baski", "MIDNIGHT_BLUE", "baski", "1", "anahtar", False), ("MB dijital", "MIDNIGHT_BLUE", "dijital", "1", "anahtar", False),
              ("MB kuru", "MIDNIGHT_BLUE", "dijital", "1", "anahtar", True), ("MB yeni_yol=ac", "MIDNIGHT_BLUE", "baski", "1", "ac", False),
              ("MB anahtar 0 (eski yol)", "MIDNIGHT_BLUE", "dijital", "0", "anahtar", False),
              ("PW baski", "PURE_WHITE", "baski", "1", "anahtar", False), ("PW baski yeni_yol=ac", "PURE_WHITE", "baski", "1", "ac", False),
              ("PW teslim yok", "PURE_WHITE", None, "1", "anahtar", False),
              ("PW dijital eski yol (SIPARIS_GPT_ACIK=0)", "PURE_WHITE", "dijital", "0", "anahtar", False),
              ("DB baski eski yol (SIPARIS_GPT_ACIK=0)", "DEEP_BLACK", "baski", "0", "anahtar", False),
              ("DB dijital eski yol (SIPARIS_GPT_ACIK=0)", "DEEP_BLACK", "dijital", "0", "anahtar", False),
              ("DB eski yol kuru (SIPARIS_GPT_ACIK=0)", "DEEP_BLACK", "dijital", "0", "anahtar", True))
for ad, renk, tes, acik, yy, kuru in FAIL_ORNEK:
    rc, out, go = kos(renk, tes, acik, yy, kuru)
    kontrol(f"bilinen FAIL {ad}: cikis != 0, YANLIS AKIS, output bos, maske yok (receipt / isim islenmeden), receipt yok",
            rc != 0 and "::error title=YANLIS AKIS::" in out and go == "" and "::add-mask::" not in out and RECEIPT not in out and "Testa" not in out,
            f"{rc} {go!r} {out[-300:]}")
rc, out, go = kos("MIDNIGHT_BLUE", "baski")
kontrol("MB ret metni birebir: 'MB yalniz siparis-yardimci siparis_v2'", "::error title=YANLIS AKIS::MB yalniz siparis-yardimci siparis_v2" in out)

# ret siralamasi: adim metninde ret blogu receipt maskesinden ve isim maskesinden ONCE
m = ADIM["run"]
kontrol("Karar: ret blogu (case ... esac) receipt ve isim okumasindan ONCE", -1 < m.find("MIDNIGHT_BLUE) echo") < m.find(".inputs.receipt") < m.find("isim1 isim2"))
J = WF["jobs"]
kontrol("yapi: eski / yeni isleri yonlendir'e bagli ve yol output'una gore (ret -> uretim / Drive yok)",
        J["eski"]["needs"] == "yonlendir" and J["yeni"]["needs"] == "yonlendir" and "outputs.yol == 'eski'" in J["eski"]["if"]
        and "outputs.yol == 'yeni'" in J["yeni"]["if"] and "needs.yonlendir.result == 'success'" in J["yol_kapisi"]["if"])
kontrol("yonlendir isinde rclone / Drive yok", "rclone" not in json.dumps(J["yonlendir"]))
bas = (KOK / ".github/workflows/siparis-giris.yml").read_text(encoding="utf-8").split("\non:")[0]
kontrol("baslik yorumu: eski 'Geri donus: repo degiskeni SIPARIS_GPT_ACIK=0' yok, geri alma PR'i yazili",
        "Geri donus: repo degiskeni SIPARIS_GPT_ACIK=0" not in bas and "geri alma PR" in bas)
print("akis reddi testi: %d FAIL" % len(HATA))
sys.exit(1 if HATA else 0)
