#!/usr/bin/env python3
"""O3 C testi (4 Ara 2026; KARARLAR_163, S16): adet ve kalem kapisi. Ag KAPALI (socket + alt surec), sahte veri (TESTA / TESTB, sahte
receipt 900000001), Etsy YOK (siparis_kisisel.Etsy / TokenStore taklit).
  1) siparis_kisisel.ozet: kalem basina 'adet' = transaction quantity yalniz tam sayi (metin / bool / None / yok -> None); main() loga adet
     yazmaz (KALEM satiri yalniz listing_id, sku, alan adlari).
  2) siparis_v2_girdi.py --adet-zorunlu: adet 1 PASS (Personalized + No Names); adet yok / 2 / '1' / True / None / 0 FAIL; iki kalem FAIL;
     FAIL'de GIRDI adet_1=false + '::error title=ADET::' (sayi yok). Bayraksiz: adet yoksa 1 sayilir (PASS), adet 2 yine FAIL.
  3) siparis-yardimci.yml Girdi adimi: bayrak YALNIZ MOD=siparis_v2 (gercek satirlar bash -e ile, sahte python)."""
import contextlib
import io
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
B = Path(__file__).resolve().parent
KOK = B.parents[1]
BETIK = B / "siparis_v2_girdi.py"
HATA = []
AGSIZ = ("import socket, runpy, sys\ndef _ag(*a, **k):\n    raise AssertionError('gercek ag acilmaya calisildi')\n"
         "socket.socket.connect = _ag; socket.create_connection = _ag\n")


def kontrol(ad, kosul, ek=""):
    print(("PASS " if kosul else "FAIL ") + ad + (f" [{ek}]" if ek and not kosul else ""))
    if not kosul:
        HATA.append(ad)


# ---------- 1) siparis_kisisel.ozet + main (Etsy taklit) ----------
sys.path.insert(0, str(KOK / "scripts" / "etsy"))
import siparis_kisisel as SK  # noqa: E402

RC = {"receipt_id": 900000001, "name": "GIZLI ALICI", "transactions": [
    {"listing_id": 4570140539, "sku": "S1", "quantity": 1, "variations": [{"formatted_name": "Color", "formatted_value": "Pure White"}]},
    {"listing_id": 4570140539, "sku": "S2", "quantity": 8, "variations": []},
    {"listing_id": 4570140539, "sku": "S3", "quantity": "1", "variations": []},
    {"listing_id": 4570140539, "sku": "S4", "quantity": True, "variations": []},
    {"listing_id": 4570140539, "sku": "S5", "quantity": None, "variations": []},
    {"listing_id": 4570140539, "sku": "S6", "variations": []}]}
o = SK.ozet(RC)
kontrol("ozet: adet = quantity yalniz tam sayi (1, 8); metin / bool / None / yok -> None",
        [k["adet"] for k in o["kalemler"]] == [1, 8, None, None, None, None], [k.get("adet") for k in o["kalemler"]])
kontrol("ozet: musteri alani yazilmaz (name yok), anahtarlar listing_id / sku / adet / varyasyon",
        "GIZLI" not in json.dumps(o) and all(set(k) == {"listing_id", "sku", "adet", "varyasyon"} for k in o["kalemler"]))


class _Store:
    def __init__(self, *a):
        pass

    def needs_refresh(self):
        return False

    def write(self):
        pass


class _Etsy:
    calls, remaining = 1, 100

    def __init__(self, store):
        pass

    def get(self, yol):
        return {"receipt_id": 900000001, "transactions": [{"listing_id": 4570140539, "sku": "S1", "quantity": 8,
                                                            "variations": [{"formatted_name": "Name under Aries", "formatted_value": "TESTA"}]}]}


with tempfile.TemporaryDirectory() as t:
    SK.Etsy, SK.TokenStore = _Etsy, _Store
    os.environ.update(TOKEN_FILE="x", ETSY_API_KEY="x", ETSY_SHARED_SECRET="x", ETSY_SHOP_ID="1")
    sys.argv = ["siparis_kisisel.py", "--receipt", "900000001", "--out", t]
    f = io.StringIO()
    with contextlib.redirect_stdout(f):
        SK.main()
    out = f.getvalue(); kj = json.loads((Path(t) / "KISISEL.json").read_text())
    kontrol("main: KISISEL.json adet 8 yazar; log adet / quantity / deger basmaz (KALEM + PASS satirlari, '8' yok)",
            kj["kalemler"][0]["adet"] == 8 and "adet" not in out and "quantity" not in out and "8" not in out and "TESTA" not in out
            and out.startswith("KALEM ") and "PASS | kalem 1" in out, out)


# ---------- 2) siparis_v2_girdi ----------
def kos(td, adetler=(1,), bayrak=True, fmt="Personalized Print", nonames=False):
    if nonames:
        var = [dict(ad="Color", deger="Midnight Blue"), dict(ad="Size", deger="8×10″ (20×25cm)"), dict(ad="Format", deger="Digital, No Names")]
        arg = ["AQUARIUS_PISCES", "8x10", "MIDNIGHT_BLUE", "Digital, No Names"]; lid = 4570113675
    else:
        var = [dict(ad="Name under Cancer", deger="TESTA"), dict(ad="Name under Leo", deger="TESTB"), dict(ad="Your message", deger="Test message one"),
               dict(ad="Color", deger="Midnight Blue"), dict(ad="Size", deger="11×14″ (28×36cm)"), dict(ad="Format", deger=fmt)]
        arg = ["CANCER_LEO", "11x14", "MIDNIGHT_BLUE", fmt]; lid = 4570143387
    kal = [{"listing_id": lid, "varyasyon": var, **({} if a == "YOK" else {"adet": a})} for a in adetler]
    (td / "K.json").write_text(json.dumps({"receipt_id": 900000001, "kalemler": kal}), encoding="utf-8"); ist = td / "istek.json"
    if ist.exists():
        ist.unlink()
    argv = [str(BETIK), str(td / "K.json")] + arg + [str(ist)] + (["--adet-zorunlu"] if bayrak else [])
    kod = AGSIZ + f"sys.argv = {argv!r}; sys.path.insert(0, {str(B)!r})\nrunpy.run_path({str(BETIK)!r}, run_name='__main__')\n"
    r = subprocess.run([sys.executable, "-I", "-c", kod], capture_output=True, text=True, timeout=60)
    girdi = next((json.loads(s[6:]) for s in r.stdout.splitlines() if s.startswith("GIRDI ")), {})
    return r.returncode, r.stdout + r.stderr, girdi, ist.exists()


HATA_SATIR = "::error title=ADET::adet ya da kalem > 1: Merkez'e tek satir"
with tempfile.TemporaryDirectory() as t:
    td = Path(t)
    for ad, kw in (("Personalized Print adet 1", {}), ("Personalized Digital adet 1", dict(fmt="Personalized Digital")),
                   ("No Names adet 1", dict(nonames=True)), ("bayraksiz adet yok (pw_ornek / sahte)", dict(adetler=("YOK",), bayrak=False)),
                   ("bayraksiz No Names adet yok", dict(adetler=("YOK",), bayrak=False, nonames=True))):
        rc, out, g, ist = kos(td, **kw)
        kontrol(f"bilinen PASS: {ad} -> cikis 0, adet_1 true, ADET hatasi yok", rc == 0 and ist and g.get("adet_1") is True and "title=ADET" not in out,
                f"{rc} {out[-300:]}")
    for ad, kw, alan in (("adet alani yok (O3 oncesi KISISEL)", dict(adetler=("YOK",)), "adet_1"), ("adet 2", dict(adetler=(2,)), "adet_1"),
                         ("adet metin '1'", dict(adetler=("1",)), "adet_1"), ("adet True", dict(adetler=(True,)), "adet_1"),
                         ("adet None", dict(adetler=(None,)), "adet_1"), ("adet 0", dict(adetler=(0,)), "adet_1"), ("adet 1.0", dict(adetler=(1.0,)), "adet_1"),
                         ("iki kalem adet 1", dict(adetler=(1, 1)), "kalem_1"), ("No Names adet 2", dict(adetler=(2,), nonames=True), "adet_1"),
                         ("No Names adet yok", dict(adetler=("YOK",), nonames=True), "adet_1"),
                         ("bayraksiz adet 2", dict(adetler=(2,), bayrak=False), "adet_1"), ("bayraksiz iki kalem", dict(adetler=("YOK", "YOK"), bayrak=False), "kalem_1")):
        rc, out, g, ist = kos(td, **kw)
        kontrol(f"bilinen FAIL: {ad} -> cikis 1, istek yok, {alan} false, PASS false, '::error title=ADET::' (sayi yok)",
                rc == 1 and not ist and g.get(alan) is False and g.get("PASS") is False
                and [s for s in out.splitlines() if s.startswith("::error")] == [HATA_SATIR], f"{rc} {g} {out[-200:]}")
    rc, out, g, ist = kos(td, adetler=(2,))
    kontrol("FAIL ciktisinda isim / mesaj sizmaz (maske satirlari disinda)", not any(p in s for s in out.splitlines() if not s.startswith("::add-mask::")
                                                                                    for p in ("TESTA", "TESTB", "Test message")))

# ---------- 3) siparis-yardimci.yml: bayrak yalniz MOD=siparis_v2 ----------
WF = yaml.safe_load((KOK / ".github/workflows/siparis-yardimci.yml").read_text(encoding="utf-8"))
adim = next(s["run"] for s in WF["jobs"]["siparis_v2"]["steps"] if str(s.get("name", "")).startswith("Girdi (KISISEL.json)"))
sat = [s for s in adim.splitlines() if "AZ=(--adet-zorunlu)" in s or "siparis_v2_girdi.py" in s and "/tmp/vo/bin/python" in s]
kontrol("Girdi adimi: bayrak satiri + cagri satiri (2 satir, cagri \"${AZ[@]}\" ile)", len(sat) == 2 and '"${AZ[@]}"' in sat[1], sat)
with tempfile.TemporaryDirectory() as t:
    d = Path(t); (d / "py").write_text('#!/bin/bash\necho "ARGS $*"\n'); (d / "py").chmod(0o755)
    betik = "\n".join(sat).replace("/tmp/vo/bin/python", str(d / "py"))
    for mod, bek in (("siparis_v2", True), ("pw_ornek", False), ("sahte_kusur", False), ("sahte", False)):
        r = subprocess.run(["bash", "-e", "-u", "-o", "pipefail", "-c", betik], env=dict(PATH=os.environ["PATH"], MOD=mod, CO="ARIES_TAURUS:16x24", RK="PURE_WHITE",
                                                                                     FMT="Print"), capture_output=True, text=True, timeout=30)
        kontrol(f"Girdi adimi MOD={mod}: --adet-zorunlu {'VAR' if bek else 'YOK'} (set -u ile bos dizi cokmez)",
                r.returncode == 0 and ("--adet-zorunlu" in r.stdout) == bek and r.stdout.startswith("ARGS "), f"{r.returncode} {r.stdout} {r.stderr}")
print("adet kapisi testi: %d FAIL" % len(HATA))
sys.exit(1 if HATA else 0)
