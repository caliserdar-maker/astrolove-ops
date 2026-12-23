#!/usr/bin/env python3
"""SALT OKUMA: ilan filmlerinin Etsy'deki olculeri (kare film kabul ediliyor mu; Serdar 23 Ara 2026 karti). 258 yayindaki filmin hepsi kare okundu,
bu yuzden taslaga deneme yuklemesine gerek kalmadi. --indir: virgullu ilan no; o ilanlarin Etsy'de isledigi film cikti klasorune iner (olcu dosyadan dogrulanir).
Ortam: ETSY_API_KEY, ETSY_SHARED_SECRET, ETSY_SHOP_ID, TOKEN_FILE."""
import argparse
import html
import json
import os
import re
import sys
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import etsy_common as E  # noqa: E402

CDN = "https://v.etsystatic.com/"
ALAN = ("video_id", "video_state", "width", "height", "video_url", "thumbnail_url")


def dur(m):
    raise SystemExit("DUR: " + m)


def kaydet(out, ad, veri):
    Path(out).mkdir(parents=True, exist_ok=True)
    Path(out, ad).write_text(json.dumps(veri, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


class Istemci(E.Etsy):
    """Yalniz GET."""
    def _call(self, method, path, params=None, data=None, ok404=False, json_body=None, tek=False):
        if str(method).upper() != "GET":
            raise SystemExit(f"YASAK yazma: {method} {path}")
        return super()._call(method, path, params=params, data=data, ok404=ok404, json_body=json_body, tek=tek)

    def post_file(self, path, files, data=None, tekrar=3):
        raise SystemExit(f"YASAK yazma: POST {path}")


def video_ozet(v):
    return {a: v.get(a) for a in ALAN}


def ilanlar(api, shop, durum):
    out, off, toplam = [], 0, None
    while True:
        j = api.get(f"/shops/{shop}/listings", params={"state": durum, "limit": 100, "offset": off, "includes": "Videos,Images"}) or {}
        r = j.get("results") or []
        toplam = j.get("count") if toplam is None else toplam
        out += r
        off += len(r)
        if len(r) < 100:
            break
    if not isinstance(toplam, int) or len(out) != toplam:
        dur(f"{durum} listesi kesik okundu: {len(out)} / {toplam}")
    return out


def oku(api, shop, out, inecek=()):
    taslak = [dict(listing_id=x["listing_id"], baslik=html.unescape(str(x.get("title"))), tur=x.get("listing_type"), gorsel=len(x.get("images") or []),
                   video=[video_ozet(v) for v in x.get("videos") or []], olusma=x.get("original_creation_timestamp"), degisme=x.get("last_modified_timestamp"))
              for x in ilanlar(api, shop, "draft")]
    olcu, kare, n = {}, [], 0
    for x in ilanlar(api, shop, "active"):
        if not isinstance(x.get("videos"), list):
            dur(f"{x.get('listing_id')} videolari listede gelmedi")
        for v in x.get("videos") or []:
            n += 1
            if str(x["listing_id"]) in inecek:
                indir(v.get("video_url"), Path(out, f"{x['listing_id']}_{v['video_id']}.mp4"))
            a = f"{v.get('width')}x{v.get('height')}"
            olcu[a] = olcu.get(a, 0) + 1
            if v.get("width") and v.get("width") == v.get("height"):
                kare.append(dict(listing_id=x["listing_id"], **video_ozet(v)))
    kaydet(out, "OKU.json", dict(taslaklar=taslak, yayindaki_video=n, video_olculeri=olcu, kare_videolar=kare, kalan_kota=api.remaining))
    E.log(f"OKU: taslak {len(taslak)} | yayindaki video {n} | olculer {olcu} | kare {len(kare)} | kota {api.remaining}")


def indir(url, yol):
    if not str(url or "").startswith(CDN):
        dur(f"beklenmeyen film adresi: {url}")
    r = requests.get(url, timeout=120)
    if r.status_code != 200:
        dur(f"film inmedi: {r.status_code}")
    Path(yol).write_bytes(r.content)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--indir", default="")
    ap.add_argument("--out", default="_out")
    a = ap.parse_args(argv)
    if not re.fullmatch(r"(\d{9,11}(,\d{9,11})*)?", a.indir):
        dur("--indir virgullu ilan no olmali")
    key, shared, shop = (os.environ.get(k, "") for k in ("ETSY_API_KEY", "ETSY_SHARED_SECRET", "ETSY_SHOP_ID"))
    if not (key and shared and shop.isdigit()):
        dur("ortam eksik")
    E.mask(key)
    E.mask(shared)
    store = E.TokenStore(os.environ["TOKEN_FILE"], key, shared)
    if store.needs_refresh():
        store.refresh()
    api = Istemci(store)
    Path(a.out).mkdir(parents=True, exist_ok=True)
    oku(api, shop, a.out, set(a.indir.split(",")) - {""})
    return 0


if __name__ == "__main__":
    sys.exit(main())
