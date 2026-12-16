#!/usr/bin/env python3
"""SALT OKUMA (Etsy'ye yazma YOK; yalniz GET): SEO takip 16 Ara 2026 (Merkez GOREV_20261216) ONCE kopyasi.
Tum aktif ilanlar: baslik, etiket, aciklama, fiyat (ilan + envanter min/max), last_modified, updated, state, views, favori, bolum.
GET /shops/{shop}/sections (1) + GET /shops/{shop}/listings?state=active&includes=Inventory (100'luk sayfa).
Cikti: <out>/ONCE_ILANLAR.json, <out>/ONCE_ILANLAR_20261216.csv, <out>/OZET.json. Sir yazilmaz.
Kullanim: seo_takip_oku.py --out OUT [--azami-istek 20]"""
import argparse
import csv
import html
import json
import os
import pathlib
import sys
from datetime import datetime, timezone

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import etsy_common as E  # noqa: E402

KOTA_TABAN = 10


class SaltOku(E.Etsy):
    def _call(self, method, path, **kw):
        if method != "GET":
            raise SystemExit(f"YASAK (salt okuma): {method} {path}")
        return super()._call(method, path, **kw)


def ts(x):
    return datetime.fromtimestamp(int(x), timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ") if x else ""


def para(p):
    if not p:
        return None
    return round(int(p.get("amount", 0)) / int(p.get("divisor", 1) or 1), 2)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="_out")
    ap.add_argument("--azami-istek", type=int, default=20)
    a = ap.parse_args()
    out = pathlib.Path(a.out); out.mkdir(parents=True, exist_ok=True)
    k, s = os.environ.get("ETSY_API_KEY", ""), os.environ.get("ETSY_SHARED_SECRET", "")
    E.mask(k); E.mask(s)
    store = E.TokenStore(os.environ["TOKEN_FILE"], k, s)
    if store.needs_refresh():
        store.refresh()
    api, shop = SaltOku(store), os.environ["ETSY_SHOP_ID"]

    def get(path, params=None):
        if api.calls >= a.azami_istek:
            raise SystemExit(f"DUR: azami istek {a.azami_istek}")
        d = api.get(path, params=params) or {}
        if api.remaining is not None and int(api.remaining) < KOTA_TABAN:
            raise SystemExit(f"DUR: kota {api.remaining} < {KOTA_TABAN}")
        return d

    kota_bas = None
    bolum = {x.get("shop_section_id"): x.get("title") for x in get(f"/shops/{shop}/sections").get("results") or []}
    kota_bas = api.remaining
    ham, ofs, toplam = [], 0, None
    while True:
        d = get(f"/shops/{shop}/listings", {"state": "active", "limit": 100, "offset": ofs, "includes": "Inventory"})
        toplam = d.get("count", toplam)
        r = d.get("results") or []
        ham.extend(r)
        ofs += len(r)
        if not r or ofs >= (toplam or 0):
            break
    satir = []
    for x in ham:
        fiyatlar = []
        for pr in ((x.get("inventory") or {}).get("products") or []):
            for o in pr.get("offerings") or []:
                if o.get("is_enabled", True) and not o.get("is_deleted"):
                    v = para(o.get("price"))
                    if v is not None:
                        fiyatlar.append(v)
        p = x.get("price") or {}
        satir.append({
            "listing_id": x.get("listing_id"),
            "bolum": bolum.get(x.get("shop_section_id"), ""),
            "title": html.unescape(x.get("title") or ""),
            "tags": "|".join(x.get("tags") or []),
            "tag_count": len(x.get("tags") or []),
            "description": html.unescape(x.get("description") or "").replace("\r\n", "\n"),
            "price": para(p), "currency": p.get("currency_code", ""),
            "inv_price_min": min(fiyatlar) if fiyatlar else "", "inv_price_max": max(fiyatlar) if fiyatlar else "",
            "inv_offering_count": len(fiyatlar),
            "last_modified_utc": ts(x.get("last_modified_timestamp")),
            "updated_utc": ts(x.get("updated_timestamp")),
            "state_utc": ts(x.get("state_timestamp")),
            "created_utc": ts(x.get("created_timestamp")),
            "views": x.get("views"), "num_favorers": x.get("num_favorers"),
            "taxonomy_id": x.get("taxonomy_id"), "listing_type": x.get("listing_type"),
            "is_personalizable": x.get("is_personalizable"),
            "url": (x.get("url") or "").split("?")[0],
        })
    alan = list(satir[0].keys()) if satir else ["listing_id"]
    with open(out / "ONCE_ILANLAR_20261216.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=alan); w.writeheader(); w.writerows(satir)
    (out / "ONCE_ILANLAR.json").write_text(json.dumps(satir, ensure_ascii=False, indent=1), encoding="utf-8")
    say = {}
    for x in satir:
        say[x["bolum"]] = say.get(x["bolum"], 0) + 1
    oz = {"okuma_utc": datetime.now(timezone.utc).isoformat(), "etsy_count": toplam, "okunan": len(satir),
          "tekil": len({x["listing_id"] for x in satir}), "bolum": say, "istek": api.calls,
          "kota_bas": kota_bas, "kota_kalan": api.remaining}
    (out / "OZET.json").write_text(json.dumps(oz, ensure_ascii=False, indent=1), encoding="utf-8")
    print("OZET", json.dumps(oz, ensure_ascii=False))
    if oz["okunan"] != toplam or oz["tekil"] != oz["okunan"]:
        raise SystemExit("DUR: okunan sayi Etsy count ile ayni degil ya da tekrar var")


if __name__ == "__main__":
    main()
