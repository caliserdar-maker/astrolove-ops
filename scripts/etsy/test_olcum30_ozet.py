#!/usr/bin/env python3
"""olcum30_ozet testleri: gecici klasorde elle kurulmus iki olcum; ag yok."""
import csv
import json
import tempfile
import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
import olcum30_ozet as O  # noqa: E402

GR = {"grup": {"1": "poster_buyuk_yazili", "2": "poster_buyuk_yazisiz", "3": "tek_burc_poster", "33": "tek_burc_poster", "4": "takvim_eski"},
      "hedef": {"1": "newlywed gift", "2": "gift for boyfriend"}, "burc": {"3": "aries", "33": "leo"}, "yayin": {}}


def ham(gun, views, sira=(), durum="bitti", saat="09:00:00", supheli=(), tur="magaza"):
    d = Path(tempfile.mkdtemp())
    t = f"{gun}T{saat}+00:00"

    def yaz(ad, alan, rows):
        with open(d / ad, "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=alan); w.writeheader(); w.writerows(rows)
    yaz("ILAN.csv", ["olcum_utc", "listing_id", "baslik", "views", "num_favorers", "state"],
        [dict(olcum_utc=t, listing_id=i, baslik=f"Ilan {i}", views=v, num_favorers=0, state="active") for i, v in views.items()])
    yaz("SORGU.csv", ["olcum_utc", "sorgu", "kume", "toplam_sonuc", "okunan_sayfa", "okunan_sonuc", "bizden_bulunan"],
        [dict(olcum_utc=t, sorgu=q, kume=k, toplam_sonuc=900, okunan_sayfa=5, okunan_sonuc=500) for q, k in
         (("newlywed gift", "buyuk"), ("gift for boyfriend", "buyuk"), ("aries gift", "burc"))])
    yaz("SIRA.csv", ["olcum_utc", "sorgu", "kume", "listing_id", "sira"], [dict(olcum_utc=t, sorgu=q, listing_id=i, sira=n) for q, i, n in sira])
    (d / "OZET.json").write_text(json.dumps({"baslangic_utc": t, "durum": durum, "istek": 123, "kalan_kota": 4000, "supheli_sorgu": list(supheli), "sorgu_istenen": 3, "tur": tur}), encoding="utf-8")
    return d


class Test(unittest.TestCase):
    def setUp(self):
        self.k = Path(tempfile.mkdtemp())
        self.g = self.k / "g.json"
        self.yaz(GR)

    def yaz(self, g):
        self.g.write_text(json.dumps(g), encoding="utf-8")

    def kos(self, h, onceki=None):
        O.main(["--ham", str(h), "--gruplar", str(self.g), "--cikti", str(self.k)] + (["--onceki", str(self.k / onceki)] if onceki else []))

    def oku(self, ad):
        return {r.get("listing_id") or r["sorgu"]: r for r in O.oku(self.k / ad)}

    def md(self, t):
        return (self.k / f"OZET_{t}.md").read_text(encoding="utf-8")

    def test_baslangic(self):
        self.kos(ham("2026-12-31", {"1": 10, "2": 5, "3": 7, "33": 1, "4": 100}))
        r = self.oku("OLCUM_2026-12-31_ilan.csv")
        self.assertEqual((r["1"]["goruntulenme_toplam"], r["1"]["donem_goruntulenme"], r["1"]["hedef_arama"]), ("10", "", "newlywed gift"))
        md = self.md("2026-12-31")
        self.assertIn("| **Hepsi** | 5 | 123 | |", md)
        for x in ("Plan sorularının", "EKSİK", "UYARI", "Yeni ürünler, yayından"):
            self.assertNotIn(x, md)

    def test_fark_ve_yeni_ilan(self):
        self.yaz({**GR, "grup": {**GR["grup"], "5": "yeni_dar"}, "yayin": {"5": "2027-01-04T12:00:00+03:00"}})
        self.kos(ham("2026-12-31", {"1": 10, "2": 5, "3": 7, "4": 9}))
        # 5: kayitli yeni urun; 6: onceki olcumde olmayan eski ilan (yeniden acilmis, 410 omur boyu) -> fark ALINMAZ
        self.kos(ham("2027-01-14", {"1": 38, "2": 19, "3": 6, "5": 20, "6": 410}), "OLCUM_2026-12-31_ilan.csv")
        r = self.oku("OLCUM_2027-01-14_ilan.csv")
        self.assertEqual((r["1"]["donem_goruntulenme"], r["1"]["donem_gun"], r["1"]["gunluk_ortalama"]), ("28", "14.0", "2.0"))
        self.assertEqual((r["3"]["donem_goruntulenme"], r["6"]["donem_goruntulenme"]), ("", ""))
        self.assertEqual((r["5"]["donem_goruntulenme"], r["5"]["donem_gun"], r["5"]["yayindan_gunluk"]), ("20", "10.0", "2.0"))
        md = self.md("2027-01-14")
        for u in ("3: toplam azaldı (7 -> 6)", "4: önceki ölçümde vardı", "6: önceki ölçümde yoktu ve yayın kaydı yok",
                  "6: grup listesinde yok", "Yeni ürün, dar arama: 2.00 (1 ilandan 1'i)", "| **Hepsi** | 5 | 493 | 62 |"):
            self.assertIn(u, md)

    def test_plan_sayilari(self):
        g = {"a1": "poster_buyuk_yazili", "a2": "poster_buyuk_yazili", "a3": "poster_buyuk_yazili", "b1": "poster_buyuk_yazisiz",
             "b2": "poster_buyuk_yazisiz", "b3": "poster_buyuk_yazisiz", "c1": "dijital_yenilenen", "c2": "dijital_yenilenen", "e1": "dijital_eski"}
        self.yaz({"grup": g, "hedef": {}, "burc": {}, "yayin": {}})
        self.kos(ham("2026-12-31", {k: 100 for k in g}))
        d = dict(a1=8, a2=4, a3=24, b1=2, b2=4, b3=12, c1=10, c2=20, e1=10)   # 36/18 = 2.00; ortanca 4'un ustu: 8 ve 24; 15/10 = 1.50
        self.kos(ham("2027-01-14", {k: 100 + v for k, v in d.items()}), "OLCUM_2026-12-31_ilan.csv")
        md = self.md("2027-01-14")
        self.assertIn("yazılı / yazısız, toplamda 2.00 kat, ilan başına 2.00 kat (ilan sayısı 3 ve 3; planın eşiği toplamda 1,6 devam, 1,2 altı bırak); yazılılardan 2 ilan", md)
        self.assertIn("yenilenen / eski, ilan başına 1.50 kat", md)
        self.assertIn("| Poster, büyük arama, kapak yazılı | 3 | 336 | 36 | 8 | 0.571 |", md)
        self.kos(ham("2027-02-03", {k: 100 + v for k, v in d.items()}))
        self.assertIn("| Poster, büyük arama, kapak yazısız | 3 | 318 | 104 |", self.md("2027-02-03"))

    def test_kapak_orani_esit_olmayan_grup(self):
        g = {"a1": "poster_buyuk_yazili", "a2": "poster_buyuk_yazili", "b1": "poster_buyuk_yazisiz", "b2": "poster_buyuk_yazisiz", "b3": "poster_buyuk_yazisiz"}
        self.yaz({"grup": g, "hedef": {}, "burc": {}, "yayin": {}})
        self.kos(ham("2026-12-31", {k: 0 for k in g}))
        self.kos(ham("2027-01-14", dict(a1=15, a2=15, b1=8, b2=8, b3=8)), "OLCUM_2026-12-31_ilan.csv")
        self.assertIn("toplamda 1.25 kat, ilan başına 1.88 kat (ilan sayısı 2 ve 3;", self.md("2027-01-14"))

    def test_hedefi_olmayan_arama(self):
        # grup listesi ile arama listesi uyusmuyor: "yok" denmez, paydaya girmez, uyari yazilir
        self.yaz({**GR, "hedef": {"1": "newlywed gift", "2": "anniversary print"}})
        self.kos(ham("2026-12-31", {"1": 1, "2": 1, "3": 1}, [("newlywed gift", "1", 5), ("gift for boyfriend", "2", 7)]))
        md = self.md("2026-12-31")
        self.assertIn("| gift for boyfriend | 900 | 7 | hedef yok |", md)
        self.assertIn("ilk 48'de olduğu arama: **1** / 1 tam okunan (herhangi bir ilanımız: 1)", md)
        self.assertIn("sayıma girmedi): gift for boyfriend", md)
        self.assertIn("okunmayan arama: anniversary print", md)

    def test_sira_hedef(self):
        # newlywed: baska posterimiz 12'de, hedef poster 50'de; aries: takvim 30, ASLAN ilani 40, KOC ilani 100
        self.kos(ham("2026-12-31", {"1": 1, "2": 1, "3": 1, "33": 1, "4": 1},
                     [("newlywed gift", "2", 12), ("newlywed gift", "1", 50), ("aries gift", "4", 30), ("aries gift", "33", 40), ("aries gift", "3", 100), ("newlywed gift", "33", 101)]))
        r = self.oku("OLCUM_2026-12-31_sira.csv")
        self.assertEqual([r["newlywed gift"][k] for k in ("en_iyi_sira", "hedef_en_iyi_sira", "ilk48_ilan", "ilk100_ilan")], ["12", "50", "1", "2"])
        self.assertEqual([r["aries gift"][k] for k in ("en_iyi_grup", "hedef_en_iyi_sira", "ilk100_ilan")], ["takvim_eski", "100", "3"])
        self.assertEqual((r["newlywed gift"]["en_iyi_ilan"], r["newlywed gift"]["ilk100_liste"], r["gift for boyfriend"]["ilk100_liste"]),
                         ("2", "12: 2 (poster_buyuk_yazisiz); 50: 1 (poster_buyuk_yazili)", ""))
        md = self.md("2026-12-31")
        self.assertIn("| gift for boyfriend | 900 | ilk 500 sonuçta yok | ilk 500 sonuçta yok |", md)
        self.assertIn("ilk 48'de olduğu arama: **0** / 2 tam okunan (herhangi bir ilanımız: 1)", md)
        self.assertIn("ilk 100'de olduğu arama: **1** / 1 tam okunan", md)
        self.assertIn("## 2 poster araması", md)      # sayi okunan listeden gelir (31 Aralik 24, sonraki olcumler 19 arama)
        self.assertIn("## 1 burç hediyesi araması", md)

    def test_eksik_olcum(self):
        h = ham("2026-12-31", {"1": 1}, durum="hata: 1 aramada sonuc eksik", supheli=["gift for boyfriend"])
        self.kos(h)
        md = self.md("2026-12-31_EKSIK")
        self.assertIn("EKSİK ÖLÇÜM", md)
        self.assertIn("| gift for boyfriend | 900 | OKUNAMADI | OKUNAMADI |", md)
        self.assertIn("**0** / 1 tam okunan", md)
        self.assertEqual(self.oku("OLCUM_2026-12-31_EKSIK_sira.csv")["gift for boyfriend"]["durum"], "EKSIK")
        self.kos(ham("2026-12-31", {"1": 1}))   # ayni gun temiz kosu yazilabilir
        with self.assertRaises(SystemExit):
            self.kos(ham("2027-01-14", {"1": 1}), "OLCUM_2026-12-31_EKSIK_ilan.csv")

    def test_okunmayan_arama_uyarisi(self):
        h = ham("2026-12-31", {"1": 1}, durum="kota: kalan 9")
        o = json.loads((h / "OZET.json").read_text()); o["sorgu_istenen"] = 24
        (h / "OZET.json").write_text(json.dumps(o))
        self.kos(h)
        self.assertIn("21 arama hiç okunmadı", self.md("2026-12-31_EKSIK"))

    def test_yayin_kaydi(self):
        g = {"grup": {"5": "yeni_dar", "6": "yeni_dar"}, "hedef": {}, "burc": {}}
        self.yaz({**g, "yayin": {"5": "2026-12-29T12:00:00+03:00"}})
        self.kos(ham("2026-12-31", {"5": 10, "6": 500}))
        md = self.md("2026-12-31")
        self.assertIn("dar arama: 5.00 (2 ilandan 1'i)", md)
        self.assertIn("6: yeni ürün ama yayın kaydı yok", md)
        self.assertNotIn("UYARI 5", md)
        self.yaz({**g, "yayin": {"5": "2026-12-29T12:00:00+03:00", "6": "2027-02-06T12:00:00+03:00"}})   # gelecekteki tarih
        self.kos(ham("2027-01-02", {"5": 12, "6": 500}))
        self.assertIn("6: yayın kaydı ölçümden sonra", self.md("2027-01-02"))
        self.yaz({**g, "grup": {**g["grup"], "7": "yeni_dar"}, "yayin": {"5": "2026-12-29T12:00:00+03:00", "7": "2027-02-06T12:00:00+03:00"}})
        self.kos(ham("2027-01-18", {"5": 12, "7": 50}), "OLCUM_2026-12-31_ilan.csv")
        self.assertEqual(self.oku("OLCUM_2027-01-18_ilan.csv")["7"]["donem_goruntulenme"], "")
        for bozuk in ("2026-12-29", "2026-12-29T12:00:00", "dun"):
            self.yaz({**g, "yayin": {"5": bozuk}})
            with self.assertRaisesRegex(SystemExit, "saat dilimiyle"):
                self.kos(ham("2027-01-19", {"5": 1}))

    def test_ayni_gun_yalniz_ilan(self):
        self.kos(ham("2026-12-31", {"1": 1}))
        self.kos(ham("2026-12-31", {"1": 1}, saat="10:00:00", tur="magaza_ilan"))
        self.assertTrue((self.k / "OLCUM_2026-12-31_yalniz_ilan_ilan.csv").exists())

    def test_istanbul_gunu(self):
        self.kos(ham("2026-12-31", {"1": 1}, saat="22:30:00"))
        self.assertTrue((self.k / "OZET_2027-01-01.md").exists())

    def test_reddedilenler(self):
        h = ham("2026-12-31", {"1": 1})
        self.kos(h)
        with self.assertRaises(SystemExit):   # ustune yazmaz
            self.kos(h)
        with self.assertRaises(SystemExit):   # onceki daha yeni
            self.kos(ham("2026-12-30", {"1": 1}), "OLCUM_2026-12-31_ilan.csv")
        with self.assertRaises(SystemExit):   # bos ilan
            self.kos(ham("2027-01-14", {}))
        self.yaz({**GR, "grup": {"1": "yeni_grup_x"}})
        with self.assertRaises(SystemExit):   # tanimsiz grup adi
            self.kos(ham("2027-01-15", {"1": 1}))


if __name__ == "__main__":
    unittest.main()
