#!/usr/bin/env python3
"""sira_okuma testleri. Ag kapali (socket taklit); Etsy istemcisi sahte."""
import csv
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import types
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
sys.modules.setdefault("requests", types.SimpleNamespace())


def _ag_yok(*a, **k):
    raise RuntimeError("TEST AGI: dis ag kapali")


socket.socket = _ag_yok  # noqa: E305
socket.create_connection = _ag_yok

import sira_okuma as S  # noqa: E402

BIZ = "39729443"


def ilanlar():
    return [
        {"listing_id": "11", "cift": "ARIES_LEO", "urun": "poster", "a": "aries", "b": "leo"},
        {"listing_id": "21", "cift": "ARIES_LEO", "urun": "dijital", "a": "aries", "b": "leo"},
        {"listing_id": "12", "cift": "LEO_VIRGO", "urun": "poster", "a": "leo", "b": "virgo"},
        {"listing_id": "22", "cift": "LEO_VIRGO", "urun": "dijital", "a": "leo", "b": "virgo"},
    ]


class SahteApi:
    """sonuclar: sorgu -> tam listing_id listesi (siralı). remaining her istekte 1 azalir."""

    def __init__(self, sonuclar, remaining=5000, hata_sorgu=None):
        self.sonuclar = sonuclar
        self.remaining = remaining   # None = ilk yanittan once (gercek istemci gibi bilinmez)
        self.hata_sorgu = hata_sorgu
        self.cagri = []
        self._sonraki = remaining if remaining is not None else 5000

    def get(self, path, params=None, ok404=False):
        self.cagri.append((path, dict(params or {})))
        if self.hata_sorgu and (params or {}).get("keywords") == self.hata_sorgu:
            # etsy_common._call: 3. kez 5xx / uzun 429 / 400 -> SystemExit
            raise SystemExit("Etsy GET /listings/active 503 (3. deneme)")
        self._sonraki -= 1
        self.remaining = self._sonraki
        if path == "/listings/active":
            assert params["sort_on"] == "score" and params["limit"] == 100
            tum = self.sonuclar.get(params["keywords"], [])
            o = params["offset"]
            return {"count": len(tum), "results": [{"listing_id": int(x), "shop_id": BIZ} for x in tum[o:o + 100]]}
        if path == "/listings/batch":
            ids = params["listing_ids"].split(",")
            return {"results": [{"listing_id": int(i), "views": 7, "num_favorers": 1, "state": "active"} for i in ids]}
        raise AssertionError(path)


def dolgu(n, bas=900000):
    return [str(bas + i) for i in range(n)]


class Test(unittest.TestCase):
    def kos(self, api, genel=("couple wall art",), kota_alt=10):
        d = tempfile.mkdtemp()
        kod = S.calis(d, api, "hepsi", list(genel), kota_alt, ilanlar=ilanlar())
        with open(Path(d) / "SIRA.csv", encoding="utf-8") as f:
            rows = list(csv.DictReader(f))
        ozet = json.loads((Path(d) / "OZET.json").read_text(encoding="utf-8"))
        return kod, rows, ozet

    def sira(self, rows, sorgu, lid):
        return [int(r["sira"]) for r in rows if r["sorgu"] == sorgu and r["listing_id"] == lid]

    def test_cift_sirasi_ve_erken_bitis(self):
        api = SahteApi({"aries and leo": dolgu(4) + ["11"] + dolgu(130, 800000) + ["21"] + dolgu(400, 700000),
                        "leo and virgo": dolgu(50) + ["22"] + dolgu(30, 800000) + ["12"]})
        kod, rows, oz = self.kos(api)
        self.assertEqual(kod, 0)
        self.assertEqual(self.sira(rows, "aries and leo", "11"), [5])
        self.assertEqual(self.sira(rows, "aries and leo", "21"), [136])
        self.assertEqual(self.sira(rows, "leo and virgo", "12"), [82])
        # aries and leo: iki ilan 2. sayfada bulundu -> 3. sayfa okunmaz
        n = sum(1 for p, q in api.cagri if p == "/listings/active" and q["keywords"] == "aries and leo")
        self.assertEqual(n, 2)

    def test_bulunamayan_501_ve_500_siniri(self):
        api = SahteApi({"aries and leo": dolgu(600) + ["11", "21"], "leo and virgo": []})
        kod, rows, _ = self.kos(api)
        self.assertEqual(self.sira(rows, "aries and leo", "11"), [501])
        self.assertEqual(self.sira(rows, "leo and virgo", "22"), [501])
        n = sum(1 for p, q in api.cagri if p == "/listings/active" and q["keywords"] == "aries and leo")
        self.assertEqual(n, 5)  # ilk 500'den fazla okunmaz

    def test_genel_sorgu_tum_ilanlar(self):
        api = SahteApi({"couple wall art": dolgu(9) + ["22", "11"]})
        kod, rows, _ = self.kos(api)
        self.assertEqual(self.sira(rows, "couple wall art", "22"), [10])
        self.assertEqual(self.sira(rows, "couple wall art", "11"), [11])
        self.assertEqual(self.sira(rows, "couple wall art", "12"), [501])

    def test_kota_dur(self):
        api = SahteApi({"aries and leo": dolgu(1000)}, remaining=2003)
        kod, rows, oz = self.kos(api, kota_alt=2000)
        self.assertEqual(kod, 3)
        self.assertTrue(oz["durum"].startswith("kota"))
        self.assertGreaterEqual(api.remaining, 2000)
        self.assertLessEqual(len(api.cagri), 4)

    def test_ilk_sira_korunur(self):
        # ayni ilan sayfalar arasinda iki kez donerse (sira kaymasi) ilk sira yazilir
        api = SahteApi({"aries and leo": dolgu(2) + ["11"] + dolgu(97) + ["11"] + dolgu(10, 800000) + ["21"]})
        kod, rows, _ = self.kos(api)
        self.assertEqual(self.sira(rows, "aries and leo", "11"), [3])
        self.assertEqual(self.sira(rows, "aries and leo", "21"), [112])

    def test_ilan_istat(self):
        api = SahteApi({})
        d = tempfile.mkdtemp()
        self.assertEqual(S.calis(d, api, "hepsi", [], 10, ilanlar=ilanlar()), 0)
        with open(Path(d) / "ILAN_ISTAT.csv", encoding="utf-8") as f:
            ist = list(csv.DictReader(f))
        self.assertEqual(sorted(r["listing_id"] for r in ist), ["11", "12", "21", "22"])
        self.assertTrue(all(r["views"] == "7" and r["num_favorers"] == "1" for r in ist))
        self.assertEqual({r["urun"] for r in ist}, {"poster", "dijital"})

    def test_remaining_none_baslangic(self):
        # kalan ilk yanittan once bilinmez: ilk istek gider, sonra kapi devreye girer
        api = SahteApi({"aries and leo": dolgu(1000)}, remaining=None)
        api._sonraki = 2002
        kod, rows, oz = self.kos(api, kota_alt=2000)
        self.assertEqual(kod, 3)
        self.assertGreaterEqual(api.remaining, 2000)
        self.assertEqual(len(api.cagri), 2)

    def test_etsy_hatasi_kismi_cikti(self):
        api = SahteApi({"aries and leo": dolgu(3) + ["11", "21"]}, hata_sorgu="leo and virgo")
        kod, rows, oz = self.kos(api)
        self.assertEqual(kod, 1)
        self.assertTrue(oz["durum"].startswith("hata"))
        self.assertEqual(self.sira(rows, "aries and leo", "11"), [4])
        self.assertEqual(self.sira(rows, "leo and virgo", "12"), [])
        self.assertEqual(oz["istat_satiri"], 0)

    def test_sir_taramasi_yayindan_once(self):
        # PR #190 Z2: sir taramasi id'li ayri adim; Drive ve artifact yalniz tarama basariliysa calisir
        yml = (Path(S.__file__).resolve().parents[2] / ".github/workflows/sira-okuma.yml").read_text(encoding="utf-8")
        adim = {}
        for blok in yml.split("\n      - ")[1:]:
            ad = blok.split("\n")[0].replace("name:", "").strip()
            adim[ad] = blok
        sira = list(adim)
        self.assertIn("id: sir", adim["Sir taramasi"])
        for ad in ("Cikti Drive'a", "Cikti yedegi (artifact)"):
            self.assertIn("if: ${{ always() && steps.sir.outcome == 'success' }}", adim[ad])
            self.assertLess(sira.index("Sir taramasi"), sira.index(ad))
        self.assertNotIn("rclone copy", adim["Sir taramasi"])
        # taramanin kabugu: temiz -> 0, sir kalibi -> 1, sir degeri -> 1, _out yok -> 1
        govde = adim["Sir taramasi"].split("run: |\n", 1)[1]
        betik = "\n".join(x[10:] for x in govde.split("\n"))
        bash = shutil.which("bash")
        self.assertIsNotNone(bash)

        def kos(icerik, anahtar="GERCEKANAHTAR123", olustur=True):
            d = Path(tempfile.mkdtemp())
            if olustur:
                (d / "_out").mkdir()
                (d / "_out" / "OZET.json").write_text(icerik, encoding="utf-8")
            env = dict(os.environ, ETSY_API_KEY=anahtar, ETSY_SHARED_SECRET="")
            return subprocess.run([bash, "-c", betik], cwd=d, env=env, capture_output=True).returncode

        self.assertEqual(kos('{"durum": "bitti"}'), 0)
        self.assertEqual(kos('{"durum": "hata: 403 x-api-key gecersiz"}'), 1)
        self.assertEqual(kos('{"durum": "hata: GERCEKANAHTAR123"}'), 1)
        self.assertEqual(kos("", olustur=False), 1)

    def test_yalniz_get(self):
        src = Path(S.__file__).read_text(encoding="utf-8")
        for yasak in ("api.patch", "api.put", "api.post", "api.delete", ".post_json", ".put_json", ".post_file"):
            self.assertNotIn(yasak, src)

    def test_ilan_listesi_78(self):
        L = S.ilanlar_oku()
        self.assertEqual(len(L), 156)
        self.assertEqual(len({x["listing_id"] for x in L}), 156)
        self.assertEqual(S.cift_sorgusu({"a": "cancer", "b": "scorpio"}), "cancer and scorpio")

    def test_ilan_listesi_uyusmazlik_fail(self):
        d = Path(tempfile.mkdtemp())
        (d / "poster78.csv").write_text("listing_id,cift\n1,ARIES_LEO\n", encoding="utf-8")
        (d / "dijital78.csv").write_text("listing_id,cift\n2,LEO_VIRGO\n", encoding="utf-8")
        with self.assertRaises(SystemExit):
            S.ilanlar_oku(d)


if __name__ == "__main__":
    unittest.main()
