#!/usr/bin/env python3
"""cam_std_etsy_oku.py testleri: sahte Etsy, ag YOK. Bilinen PASS + bilinen FAIL. Calistir: python3 scripts/etsy/test_cam_std_etsy_oku.py"""
import re
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import cam_std_etsy_oku as M  # noqa: E402

sonuc = []


def k(ad, kosul, d=""):
    sonuc.append(bool(kosul)); print(("PASS " if kosul else "FAIL ") + ad + (f" | {d}" if d else ""))


class Sahte:
    def __init__(self, tablo, kalan=4000, kesik=False):
        self.t, self.remaining, self.calls, self.kesik, self.yollar = tablo, kalan, 0, kesik, []

    def get(self, yol, params=None, ok404=False):
        self.calls += 1; self.yollar.append(yol)
        r = self.t[yol.split("/shops/1/")[1]]
        if params and "offset" in params:
            ofs, lim = params["offset"], params["limit"]
            if self.kesik: return {"count": len(r), "results": r[:1] if ofs == 0 else []}
            return {"count": len(r), "results": r[ofs:ofs + lim]}
        return {"count": len(r), "results": r}


TABLO = {"shipping-profiles": [{"shipping_profile_id": i, "title": f"P{i}"} for i in range(125)],
         "sections": [{"shop_section_id": 1, "title": "Zodiac Couple Posters (78)", "active_listing_count": 78}],
         "production-partners": [{"production_partner_id": 5817638, "partner_name": "Printify", "location": "Monroe, USA"},
                                 {"production_partner_id": 2, "partner_name": "Printful", "location": "Latvia"}],
         "readiness-state-definitions": [{"readiness_state_id": 9, "readiness_state": "made_to_order", "min_processing_days": 4, "max_processing_days": 6, "processing_time_unit": "business_days"}],
         "policies/return": [{"return_policy_id": 3, "accepts_returns": False}]}
with tempfile.TemporaryDirectory() as d:
    api = Sahte(TABLO)
    s = M.calis(api, "1", d)
    k("A1 125 profil sayfalanarak tam okunur", len(s["profiller"]) == 125 and s["sayilar"]["profil"] == 125)
    k("A2 yalniz GET (sahte get cagrilari; yazma yok)", all(y.startswith("/shops/1/") for y in api.yollar) and api.calls == 6, str(api.calls))
    k("A3 ortak adayi Printify bulunur, Printful degil", [o["partner_name"] for o in s["cakisma"]["ortak_adaylari"]] == ["Printify"])
    k("A4 cakisma yok (bolum/profil)", s["cakisma"]["bolum"] == [] and s["cakisma"]["profil"] == [])
    k("A5 ozet dosyalari yazildi", (Path(d) / "CAM_STD_ETSY_AYAR.json").exists() and (Path(d) / "OZET.md").exists())
with tempfile.TemporaryDirectory() as d:
    T2 = dict(TABLO, sections=[{"shop_section_id": 5, "title": "Zodiac Glass Awards (12)"}], **{"shipping-profiles": [{"shipping_profile_id": 1, "title": "Cam odul US"}]})
    s = M.calis(Sahte(T2), "1", d)
    k("B1 mevcut bolum adi (buyuk/kucuk harf farkli) cakisma olarak bildirilir", s["cakisma"]["bolum"] == ["Zodiac Glass Awards (12)"])
    k("B3 hazirlik id ve min/max okunur (gercek anahtarlar)", s["hazirlik_tanimlari"][0]["readiness_state_id"] == 9 and s["hazirlik_tanimlari"][0]["min_processing_time"] == 4)
    k("B2 mevcut profil adi cakisma olarak bildirilir", s["cakisma"]["profil"] == ["Cam odul US"])
with tempfile.TemporaryDirectory() as d:
    try:
        M.calis(Sahte(TABLO, kesik=True), "1", d); k("F1 kesik okuma DUR verir (bilinen FAIL)", False)
    except SystemExit as e:
        k("F1 kesik okuma DUR verir (bilinen FAIL)", "kesik okuma" in str(e), str(e)[:80])
with tempfile.TemporaryDirectory() as d:
    try:
        M.calis(Sahte(TABLO, kalan=5), "1", d); k("F2 kota < 10 DUR verir (bilinen FAIL)", False)
    except SystemExit as e:
        k("F2 kota < 10 DUR verir (bilinen FAIL)", "kota" in str(e), str(e)[:60])
class SahteKesikOrtak(Sahte):
    def get(self, yol, params=None, ok404=False):
        if yol.endswith("production-partners"): self.calls += 1; return {"count": 30, "results": [{"production_partner_id": 1}] * 25}
        return super().get(yol, params, ok404)
with tempfile.TemporaryDirectory() as d:
    try:
        M.calis(SahteKesikOrtak(TABLO), "1", d); k("F4 sayfalamasiz uc count != sonuc DUR verir (bilinen FAIL)", False)
    except SystemExit as e:
        k("F4 sayfalamasiz uc count != sonuc DUR verir (bilinen FAIL)", "kesik okuma" in str(e), str(e)[:70])
# F3 statik: betikte yazma metodu / OAuth yok (is akisindaki guvenlik testi ile ayni desen)
kod = (HERE / "cam_std_etsy_oku.py").read_text(encoding="utf-8")
yazma = re.findall(r"\.(patch|put|post|delete|post_json|put_json|post_file|_call)\(|requests\.|import requests", kod)
k("S1 betikte yazma metodu yok", not yazma, str(yazma))
k("S2 bilinen FAIL: yazma iceren sahte kod yakalanir", bool(re.findall(r"\.(patch|put|post|delete|post_json|put_json|post_file)\(", "api.post_json('/x', {})")))
print(f"\n{sum(sonuc)}/{len(sonuc)} PASS"); sys.exit(0 if all(sonuc) else 1)
