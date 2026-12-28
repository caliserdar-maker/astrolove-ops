#!/usr/bin/env python3
"""SALT OKUMA (Etsy'ye yazma YOK): yayindaki tum ilanlarin gorsel listesi (sira, adres, boy, alt metin) + film. Serdar 28 Ara 2026 "mevcut ilanlar da dahil"
(gorsel koruma kurali, standart/KAPAK_DERSLERI.md madde 8). 100'luk sayfa: ilan sayisi/100 istek. Cikti <out>/YAYINDA.json. Log'a yalniz sayilar."""
import argparse
import json
import os
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from etsy_common import KOTA_SINIRI, Etsy, TokenStore, mask  # noqa: E402


class Okur(Etsy):
    def _call(self, method, path, **kw):
        if str(method).upper() != "GET":
            raise SystemExit("DUR: salt okuma")
        return super()._call(method, path, **kw)

    def post_file(self, *a, **k):
        raise SystemExit("DUR: salt okuma")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    k, s, shop = (os.environ[x] for x in ("ETSY_API_KEY", "ETSY_SHARED_SECRET", "ETSY_SHOP_ID"))
    mask(k), mask(s)
    store = TokenStore(os.environ["TOKEN_FILE"], k, s)
    if store.needs_refresh():
        store.refresh()
    api, son, off = Okur(store), [], 0
    bol = {x["shop_section_id"]: x["title"] for x in (api.get(f"/shops/{shop}/sections") or {}).get("results") or []}
    if api.remaining is None or int(api.remaining) < 25 + KOTA_SINIRI:
        raise SystemExit(f"DUR: kota {api.remaining}")
    while True:
        b = api.get(f"/shops/{shop}/listings", params={"state": "active", "limit": 100, "offset": off, "includes": "Images,Videos"}) or {}
        r = b.get("results") or []
        for x in r:
            son.append(dict(id=x["listing_id"], baslik=x.get("title"), tip=x.get("listing_type"), bolum=bol.get(x.get("shop_section_id")),
                            gorsel=[dict(sira=g.get("rank"), id=g.get("listing_image_id"), url=g.get("url_fullxfull"), g=g.get("full_width"), y=g.get("full_height"), alt=g.get("alt_text"))
                                    for g in sorted(x.get("images") or [], key=lambda g: g.get("rank") or 0)],
                            film=[dict(url=v.get("video_url"), kapak=v.get("thumbnail_url"), g=v.get("width"), y=v.get("height")) for v in x.get("videos") or []]))
        off += 100
        if len(r) < 100 or off > 3000:
            break
    (out / "YAYINDA.json").write_text(json.dumps(dict(toplam=b.get("count"), ilanlar=son), ensure_ascii=False, indent=0), encoding="utf-8")
    print(f"ilan {len(son)} / {b.get('count')} | gorsel {sum(len(x['gorsel']) for x in son)} | istek {api.calls} | kota {api.remaining}")


if __name__ == "__main__":
    main()
