#!/usr/bin/env python3
"""SALT OKUMA (Etsy'ye yazma YOK): magaza menusu ve one cikanlar (Serdar 28 Ara 2026, 20 bolum + Featured items). Bolumler, one cikan ilanlar, butun ilanlarin (yayinda, taslak,
pasif, biten) bolumu / goruntulenme / begeni / kapak adresi, son satis satirlarinin yalniz ilan no'su ve ayi (alici bilgisi YOK). Kapaklar Etsy'nin gorsel sunucusundan (kota harcamaz).
Cikti <out>/MENU.json + <out>/KAPAK.zip. Log'a yalniz sayilar."""
import argparse
import json
import os
import pathlib
import sys
import time
import zipfile

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import requests  # noqa: E402
from etsy_common import KOTA_SINIRI, Etsy, TokenStore, mask  # noqa: E402

KAPAK_KATEGORI = 6          # bolum basina en cok goruntulenen kac yayindaki ilanin kapagi


class Okur(Etsy):
    def _call(self, method, path, **kw):
        if str(method).upper() != "GET":
            raise SystemExit("DUR: salt okuma")
        return super()._call(method, path, **kw)

    def post_file(self, *a, **k):
        raise SystemExit("DUR: salt okuma")


def sayfala(api, yol, azami=6, **p):
    son, off, top = [], 0, None
    while off < azami * 100:
        b = api.get(yol, params={**p, "limit": 100, "offset": off}) or {}
        r, top = b.get("results") or [], b.get("count")
        son += r
        off += 100
        if len(r) < 100:
            break
    return son, top


def satir(x):
    g = sorted(x.get("images") or [], key=lambda i: i.get("rank") or 99)
    return dict(id=x["listing_id"], durum=x.get("state"), bolum=x.get("shop_section_id"), baslik=x.get("title"), tip=x.get("listing_type"), views=x.get("views"), begeni=x.get("num_favorers"),
                one_cikan=x.get("featured_rank"), acilis=x.get("original_creation_timestamp"), fiyat=(x.get("price") or {}).get("amount"), kapak=(g[0].get("url_fullxfull") if g else None))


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
    api = Okur(store)
    bol = (api.get(f"/shops/{shop}/sections") or {}).get("results") or []
    if api.remaining is None or int(api.remaining) < 40 + KOTA_SINIRI:
        raise SystemExit(f"DUR: kota {api.remaining}")
    one = api.get(f"/shops/{shop}/listings/featured", params={"limit": 100}) or {}
    ilan, adet = [], {}
    for st in ("active", "draft", "inactive", "expired", "sold_out"):
        r, n = sayfala(api, f"/shops/{shop}/listings", state=st, includes="Images")
        ilan += [satir(x) for x in r]
        adet[st] = [len(r), n]
    try:
        t, n = sayfala(api, f"/shops/{shop}/transactions", azami=3)
        satis = dict(toplam=n, satir=[dict(ilan=x.get("listing_id"), adet=x.get("quantity"), ay=time.strftime("%Y-%m", time.gmtime(x.get("created_timestamp") or x.get("create_timestamp") or 0)), baslik=x.get("title")) for x in t])
    except (Exception, SystemExit) as e:          # noqa: BLE001  satis okunamazsa menu okumasi yine gecerli
        satis = dict(hata=type(e).__name__)
    son = dict(okuma=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), bolumler=[{a_: b.get(a_) for a_ in ("shop_section_id", "title", "rank", "active_listing_count")} for b in bol],
               one_cikan=dict(sayi=one.get("count"), ilanlar=[satir(x) for x in one.get("results") or []]), adet=adet, ilanlar=ilan, satis=satis)
    (out / "MENU.json").write_text(json.dumps(son, ensure_ascii=False, indent=0), encoding="utf-8")
    sec = {str(x["id"]) for x in son["one_cikan"]["ilanlar"]}
    for b in bol:
        y = sorted((x for x in ilan if x["bolum"] == b["shop_section_id"] and x["durum"] == "active"), key=lambda x: -(x["views"] or 0))
        sec |= {str(x["id"]) for x in y[:KAPAK_KATEGORI]}
    sec |= {str(x["id"]) for x in ilan if str(x["id"]).startswith("4647")}          # yeni urunler: taslak da olsa kapagi gorsele girer
    indi, z = 0, zipfile.ZipFile(out / "KAPAK.zip", "w")
    for x in ilan:
        if str(x["id"]) in sec and x["kapak"]:
            try:
                r = requests.get(x["kapak"].replace("il_fullxfull", "il_794xN"), timeout=30)
                if r.status_code == 200:
                    z.writestr(f"{x['id']}.jpg", r.content)
                    indi += 1
            except requests.RequestException:
                pass
    z.close()
    print(f"bolum {len(bol)} | one cikan ilan {one.get('count')} | ilan {adet} | satis {satis.get('toplam', satis)} | kapak {indi}/{len(sec)} | istek {api.calls} | kota {api.remaining}")


if __name__ == "__main__":
    main()
