#!/usr/bin/env python3
"""SALT OKUMA (Etsy'ye yazma YOK): ilk ilanin panelde gorunen butun alanlari + emsal ilanlarin ayni alanlari. Serdar 28 Ara 2026 11:57 "tum alanlar dogru dolduruldu mu".
--ids ILK,EMSAL,... ; cikti <out>/ALANLAR.json (Drive). Log'a yalniz istek sayisi ve kota."""
import argparse
import json
import os
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from etsy_common import KOTA_SINIRI, Etsy, TokenStore, mask  # noqa: E402

DILLER = "de fr es it nl sv pl ja ru".split()


class Okur(Etsy):
    def _call(self, method, path, **kw):
        if str(method).upper() != "GET":
            raise SystemExit("DUR: salt okuma")
        return super()._call(method, path, **kw)

    def post_file(self, *a, **k):
        raise SystemExit("DUR: salt okuma")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--ids", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    ids = [x for x in a.ids.split(",") if x]
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    k, s, shop = (os.environ[x] for x in ("ETSY_API_KEY", "ETSY_SHARED_SECRET", "ETSY_SHOP_ID"))
    mask(k), mask(s)
    store = TokenStore(os.environ["TOKEN_FILE"], k, s)
    if store.needs_refresh():
        store.refresh()
    api, son = Okur(store), {"ilanlar": {}}
    son["magaza"] = {x: v for x, v in (api.get(f"/shops/{shop}") or {}).items() if x in ("currency_code", "is_vacation", "digital_sale_message", "sale_message", "languages", "is_etsy_payments_onboarded", "is_calculated_eligible", "policy_refunds", "policy_additional", "policy_privacy", "has_unstructured_policies", "listing_active_count", "digital_listing_count")}
    if api.remaining is None or int(api.remaining) < 25 + 9 * len(ids) + KOTA_SINIRI:
        raise SystemExit(f"DUR: kota {api.remaining}")
    son["bolumler"] = [(x["shop_section_id"], x["title"], x.get("active_listing_count")) for x in (api.get(f"/shops/{shop}/sections") or {}).get("results") or []]
    son["iade"] = api.get(f"/shops/{shop}/policies/return", ok404=True)
    for i, l in enumerate(ids):
        d = son["ilanlar"][l] = {"ilan": api.get(f"/listings/{l}", params={"includes": "Images,Videos,Translations"}, ok404=True), "ozellik": api.get(f"/shops/{shop}/listings/{l}/properties", ok404=True), "envanter": api.get(f"/listings/{l}/inventory", ok404=True)}
        if i == 0:
            d["dosyalar"] = api.get(f"/shops/{shop}/listings/{l}/files", ok404=True)
            d["film"] = api.get(f"/listings/{l}/videos", ok404=True)
            d["soru"] = api.get(f"/listings/{l}/personalization", ok404=True)
            d["ceviri"] = {x: api.get(f"/shops/{shop}/listings/{l}/translations/{x}", ok404=True) for x in DILLER}
            son["kategori_ozellikleri"] = [dict(ad=p.get("name"), id=p.get("property_id"), zorunlu=p.get("is_required"), coklu=p.get("is_multivalued"), degerler=[v.get("name") for v in p.get("possible_values") or []]) for p in (api.get(f"/seller-taxonomy/nodes/{(d['ilan'] or {}).get('taxonomy_id')}/properties") or {}).get("results") or []]
        (out / "ALANLAR.json").write_text(json.dumps(son, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"istek {api.calls} | kota {api.remaining}")


if __name__ == "__main__":
    main()
