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


class MagazaApi:
    """Magaza ilan listesi + arama. ariza: ilan listesindeki bozukluk; kirp: arama sayfasinda en cok bu kadar sonuc."""

    def __init__(self, bizim, sonuclar, remaining=5000, ariza=None, kirp=100, hata=None, kisa_sayfa=None):
        self.kisa_sayfa = kisa_sayfa
        self.bizim, self.sonuclar, self.ariza, self.kirp, self.hata = bizim, sonuclar, ariza, kirp, hata
        self.remaining, self._r, self.cagri, self.metot = None, remaining, [], []

    def get(self, path, params=None, ok404=False):
        self.cagri.append((path, dict(params)))
        self.metot.append("GET")
        if self.hata and params.get("keywords") == self.hata[0]:
            raise self.hata[1]
        self._r -= 1
        self.remaining = self._r
        o = params["offset"]
        if path == "/shops/39729443/listings/active":
            res = [{"listing_id": int(x), "title": "T", "views": 7, "num_favorers": 0, "state": "active"} for x in self.bizim[o:o + 100]]
            c = len(self.bizim)
            if self.ariza == "views_yok" and o == 200:
                res[0].pop("views")
            if self.ariza == "count_yok":
                c = None
            if self.ariza == "count_degisir" and o:
                c += 1
            if self.ariza == "tekrar" and o:
                res[0] = {**res[0], "listing_id": int(self.bizim[0])}
            if self.ariza == "eksik" and o == 200:
                res = []
            return {"count": c, "results": res}
        assert path == "/listings/active" and params["sort_on"] == "score", path
        tum = self.sonuclar.get(params["keywords"], [])
        if self.kisa_sayfa is not None and o == 100 * self.kisa_sayfa:
            tum = tum[:o + 50]
            return {"count": 9999, "results": [{"listing_id": int(x)} for x in tum[o:]]}
        return {"count": len(tum), "results": [{"listing_id": int(x)} for x in tum[o:o + 100][:self.kirp]]}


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

    # ---- magaza modu (30 Ara 2026)
    def magaza(self, api, sorgular=(("gift for boyfriend", "buyuk"), ("aries gift", "burc")), kota_alt=10):
        d = Path(tempfile.mkdtemp())
        kod = S.calis_magaza(d, api, kota_alt, list(sorgular))
        oku = lambda ad: list(csv.DictReader((d / ad).read_text(encoding="utf-8").splitlines()))  # noqa: E731
        return kod, oku("ILAN.csv"), oku("SORGU.csv"), oku("SIRA.csv"), json.loads((d / "OZET.json").read_text(encoding="utf-8"))

    def test_magaza_temiz(self):
        api = MagazaApi(dolgu(274, 100), {"gift for boyfriend": dolgu(37) + ["150"] + dolgu(700, 800000),
                                         "aries gift": dolgu(600)})
        kod, ilan, sorgu, sira, oz = self.magaza(api)
        self.assertEqual((kod, len(ilan), oz["istek"], oz["durum"]), (0, 274, 3 + 10, "bitti"))
        self.assertEqual([(r["listing_id"], r["sira"]) for r in sira], [("150", "38")])
        self.assertEqual([(r["sorgu"], r["okunan_sonuc"], r["bizden_bulunan"]) for r in sorgu],
                         [("gift for boyfriend", "500", "1"), ("aries gift", "500", "0")])
        self.assertEqual((ilan[0]["views"], oz["views_toplam"]), ("7", 274 * 7))
        self.assertTrue(all(m == "GET" for m in api.metot))

    def test_magaza_ilan_yalniz_ilan(self):
        api = MagazaApi(dolgu(300, 100), {})
        kod, ilan, sorgu, sira, oz = self.magaza(api, sorgular=())
        self.assertEqual((kod, len(ilan), len(sorgu), oz["istek"], oz["tur"]), (0, 300, 0, 3, "magaza_ilan"))

    def test_magaza_ilan_okumasi_bozuksa_arama_yok(self):
        for ariza in ("views_yok", "count_yok", "count_degisir", "tekrar", "eksik"):
            api = MagazaApi(dolgu(274, 100), {}, ariza=ariza)
            kod, ilan, sorgu, sira, oz = self.magaza(api)
            self.assertEqual((ariza, kod, len(ilan), len(sorgu)), (ariza, 1, 0, 0))
            self.assertFalse(any(p == "/listings/active" for p, _ in api.cagri), ariza)

    def test_magaza_kota_on_kapisi(self):
        # 2 arama = 10 istek; ilan okumasindan sonra kalan 19 -> 19 - 10 < 10: hic arama yapilmaz, ilanlar yazilir
        for basta, beklenen in ((22, 3), (23, 0)):
            api = MagazaApi(dolgu(274, 100), {"gift for boyfriend": dolgu(600), "aries gift": dolgu(600)}, remaining=basta)
            kod, ilan, sorgu, sira, oz = self.magaza(api)
            self.assertEqual((kod, len(ilan)), (beklenen, 274))
            self.assertEqual(len(sorgu), 0 if beklenen else 2)
            self.assertGreaterEqual(api.remaining, 10)

    def test_magaza_kesik_sayfa(self):
        # 98 sonucluk sayfa aramayi bitirmez, sira sayfa yerine gore yazilir
        api = MagazaApi(["150"], {"gift for boyfriend": dolgu(210) + ["150"] + dolgu(500, 800000), "aries gift": dolgu(40)}, kirp=98)
        kod, _, sorgu, sira, _ = self.magaza(api)
        self.assertEqual((kod, sira[0]["sira"], sorgu[0]["okunan_sayfa"]), (0, "211", "5"))
        # yari sayfa donerse sonuc guvenilmez: hata
        api = MagazaApi(["150"], {"gift for boyfriend": dolgu(700), "aries gift": dolgu(40)}, kirp=50)
        kod, _, sorgu, _, oz = self.magaza(api)
        self.assertEqual((kod, oz["supheli_sorgu"]), (1, ["gift for boyfriend"]))
        # tek kisa sayfa bile yeter: 450 / 500 okundu, 251. siradaki ilan kacabilir
        api = MagazaApi(["150"], {"gift for boyfriend": dolgu(250) + ["150"] + dolgu(500, 800000), "aries gift": dolgu(40)}, kisa_sayfa=2)
        self.assertEqual(self.magaza(api)[4]["supheli_sorgu"], ["gift for boyfriend"])
        # 101-499 sonuclu arama sonuna kadar okunur, sonra durur
        api = MagazaApi(["150"], {"gift for boyfriend": dolgu(230) + ["150"], "aries gift": dolgu(40)})
        kod, _, sorgu, sira, _ = self.magaza(api)
        self.assertEqual((kod, sira[0]["sira"], sorgu[0]["okunan_sayfa"], sorgu[0]["okunan_sonuc"]), (0, "231", "3", "231"))
        # sifir sonuc da guvenilmez
        api = MagazaApi(["150"], {"gift for boyfriend": dolgu(700)})
        self.assertEqual(self.magaza(api)[4]["supheli_sorgu"], ["aries gift"])

    def test_magaza_hata_kismi_cikti(self):
        for h in (SystemExit("503"), ConnectionError("koptu")):
            api = MagazaApi(["150"], {"gift for boyfriend": ["150"]}, hata=("aries gift", h))
            kod, ilan, sorgu, sira, oz = self.magaza(api)
            self.assertEqual((kod, len(ilan), len(sorgu), sira[0]["sira"]), (1, 1, 1, "1"))
            self.assertTrue(oz["durum"].startswith("hata"))

    def test_magaza_main(self):
        # main yolu: salt okur istemci, sabit sorgu listesi; --genel / --cift reddedilir
        gor = {}

        def sahte(out, api, kota_alt, sorgular):
            gor.update(api=api, kota=kota_alt, n=len(sorgular))
            return 0
        eski, S.calis_magaza, arg, akis = S.calis_magaza, sahte, sys.argv, (sys.stdout, sys.stderr)
        os.environ.update(ETSY_API_KEY="k", ETSY_SHARED_SECRET="s")
        try:
            for tur, n in (("magaza", 24), ("magaza_ilan", 0)):
                sys.argv = ["x", "--out", "/yok", "--tur", tur]
                self.assertEqual(S.main(), 0)
                self.assertEqual((type(gor["api"]), gor["kota"], gor["n"]), (S.D.SaltOkur, 10, n))
            for ek in (["--genel", "a"], ["--cift", "ARIES_LEO"]):
                sys.argv = ["x", "--out", "/yok", "--tur", "magaza"] + ek
                self.assertRaises(SystemExit, S.main)
        finally:
            S.calis_magaza, sys.argv, (sys.stdout, sys.stderr) = eski, arg, akis
            os.environ.pop("ETSY_API_KEY"), os.environ.pop("ETSY_SHARED_SECRET")
        self.assertRaises(SystemExit, gor["api"]._call, "PATCH", "/listings/1")

    def test_magaza_sorgu_listesi(self):
        d = Path(tempfile.mkdtemp()) / "s.csv"
        for bozuk in ("sorgu,kume\n", "sorgu,kume\na gift,burc\nA  gift,burc\n", "sorgu,kume\na gift,\n"):
            d.write_text(bozuk, encoding="utf-8")
            self.assertRaises(SystemExit, S.sorgular_oku, d)
        q = S.sorgular_oku()
        self.assertEqual([k for _, k in q].count("buyuk"), 12)
        self.assertEqual([s for s, k in q if k == "burc"], [f"{b} gift" for b in (
            "aries", "taurus", "gemini", "cancer", "leo", "virgo", "libra", "scorpio", "sagittarius", "capricorn",
            "aquarius", "pisces")])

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
