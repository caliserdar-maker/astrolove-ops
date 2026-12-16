#!/usr/bin/env python3
"""FIYAT ARASTIRMASI (Serdar 16 Ara 2026, Merkez gorevi). SALT OKUMA: yalniz GET (SaltOkur: GET disi her istek SystemExit).
Etsy'ye yazma YOK. Cikti yalniz --out klasoru (is akisi Drive'a koyar; depo herkese acik, loga ilan tablosu yazilmaz).

faz=biz : kendi aktif ilanlarimiz (fiyat, varyasyon min/max, ABD kargo) + son 120 gun siparis tutarlari (yalniz tutar, alici yok).
faz=rakip: --ifadeler JSON {grup: [arama ifadesi, ...]} ile findAllListingsActive; ilan + magaza + ABD kargo + varyasyon fiyati.
Etsy ilan basina satis vermez; magaza toplam satis (transaction_sold_count) ve yorum sayisi raporlanir.
Etsy API indirimli (sale) fiyat vermez: indirim ayrica ekrandan okunur."""
import argparse
import csv
import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import etsy_common as E  # noqa: E402


class SaltOkur(E.Etsy):
    def _call(self, method, path, **kw):
        if str(method).upper() != "GET":
            raise SystemExit(f"YASAK (salt okuma): {method} {path}")
        return super()._call(method, path, **kw)

    def post_file(self, path, *a, **k):
        raise SystemExit("YASAK (salt okuma): POST(file)")


def para(p):
    if not p:
        return None
    return round(p.get("amount", 0) / (p.get("divisor") or 1), 2)


def abd_kargo(L):
    """-> (ilk_adet_ucret, ek_adet_ucret, kaynak) ABD icin; profil yoksa (None, None, 'yok')."""
    sp = L.get("shipping_profile") or {}
    d = sp.get("shipping_profile_destinations") or []
    if not d:
        return None, None, "profil yok" if L.get("listing_type") != "download" and not L.get("is_digital") else "dijital"
    us = [x for x in d if (x.get("destination_country_iso") or "") == "US"]
    if not us:
        us = [x for x in d if not x.get("destination_country_iso") and (x.get("destination_region") or "none") == "none"]
        kay = "everywhere"
    else:
        kay = "US"
    if not us:
        return None, None, "ABD yok"
    x = min(us, key=lambda y: para(y.get("primary_cost")) or 0)
    return para(x.get("primary_cost")), para(x.get("secondary_cost")), kay


def var_fiyat(L):
    inv = L.get("inventory") or {}
    fy = []
    for pr in inv.get("products") or []:
        if pr.get("is_deleted"):
            continue
        for o in pr.get("offerings") or []:
            if o.get("is_enabled", True) and not o.get("is_deleted"):
                v = para(o.get("price"))
                if v is not None:
                    fy.append(v)
    return (min(fy), max(fy)) if fy else (None, None)


def detay(api, L, ham, shop=None):
    """Envanter: GET /listings/{id}/inventory. Kargo: yalniz kendi magazamiz (GET /shops/{shop}/shipping-profiles/{pid}); getListing /
    batch 'Shipping' include'unu kabul etmiyor (16 Ara olcumu 400); rakip kargo profili API'de okunamaz."""
    prof = {}
    for x in L:
        x["inventory"] = api.get(f"/listings/{x['listing_id']}/inventory", ok404=True) or {}
        pid = x.get("shipping_profile_id")
        if shop and pid and str(x.get("shop_id")) == str(shop):
            if pid not in prof:
                prof[pid] = api.get(f"/shops/{shop}/shipping-profiles/{pid}", ok404=True) or {}
                if len(ham) < 4:
                    ham.append(prof[pid])
            x["shipping_profile"] = prof[pid]
        if len(ham) < 2:
            ham.append(x["inventory"])


def bp(L):
    b = L.get("buyer_price") or L.get("buyerprice") or L.get("buyer_prices")
    if isinstance(b, dict) and "amount" in b:
        return para(b)
    return json.dumps(b)[:200] if b else None


def batch(api, ids, includes):
    out = []
    for i in range(0, len(ids), 100):
        parca = ids[i:i + 100]
        r = api.get("/listings/batch", params={"listing_ids": ",".join(map(str, parca)), "includes": includes, "buyer_country": "US"}) or {}
        out.extend(r.get("results") or [])
    return out


def satir(L, shop=None):
    k1, k2, kk = abd_kargo(L)
    vmin, vmax = var_fiyat(L)
    s = shop or L.get("shop") or {}
    return {
        "listing_id": L.get("listing_id"), "baslik": (L.get("title") or "").replace("\n", " ")[:160],
        "url": f"https://www.etsy.com/listing/{L.get('listing_id')}",
        "tip": L.get("listing_type"), "is_digital": L.get("is_digital"),
        "fiyat": para(L.get("price")), "para": (L.get("price") or {}).get("currency_code"),
        "var_min": vmin, "var_max": vmax, "has_var": L.get("has_variations"),
        "kisisel": L.get("is_personalizable"), "abd_kargo": k1, "abd_kargo_ek": k2, "kargo_kaynak": kk,
        "buyer_price": bp(L),
        "favori": L.get("num_favorers"), "views": L.get("views"), "taxonomy_id": L.get("taxonomy_id"),
        "shop_id": L.get("shop_id"), "shop_ad": s.get("shop_name"), "shop_satis": s.get("transaction_sold_count"),
        "shop_yorum": s.get("review_count"), "shop_puan": s.get("review_average"),
        "olusturma": L.get("original_creation_timestamp"), "tags": "|".join(L.get("tags") or []),
    }


def yaz_csv(yol, satirlar):
    if not satirlar:
        Path(yol).write_text("", encoding="utf-8")
        return
    alan = list(satirlar[0].keys())
    with open(yol, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=alan, extrasaction="ignore")
        w.writeheader()
        w.writerows(satirlar)


def faz_biz(api, shop, out):
    ids, off = [], 0
    while True:
        r = api.get(f"/shops/{shop}/listings/active", params={"limit": 100, "offset": off}) or {}
        res = r.get("results") or []
        ids += [x["listing_id"] for x in res]
        off += 100
        if not res or off >= (r.get("count") or 0):
            break
    L = batch(api, ids, "buyerprice")
    ham = [L[0]] if L else []
    detay(api, L, ham, shop)
    (out / "HAM_BIZ.json").write_text(json.dumps(ham, indent=1)[:200000], encoding="utf-8")
    rows = []
    for x in L:
        d = satir(x)
        d["grup_dosya"] = E.ilan_grubu(x.get("listing_id"))
        d["sku"] = "|".join(sorted({s for s in (x.get("skus") or []) if s}))[:120]
        rows.append(d)
    yaz_csv(out / "BIZ_ILANLAR.csv", rows)
    E.log(f"biz: {len(rows)} aktif ilan")
    # Siparis tutarlari (son 120 gun): yalniz tutar; alici bilgisi yazilmaz.
    min_c = int(time.time()) - 120 * 86400
    tr, off = [], 0
    while True:
        r = api.get(f"/shops/{shop}/receipts", params={"min_created": min_c, "limit": 100, "offset": off}) or {}
        res = r.get("results") or []
        for rc in res:
            for t in rc.get("transactions") or []:
                tr.append({"tarih": time.strftime("%Y-%m-%d", time.gmtime(t.get("created_timestamp") or 0)),
                           "listing_id": t.get("listing_id"), "adet": t.get("quantity"), "birim": para(t.get("price")),
                           "kargo": para(t.get("shipping_cost")), "is_digital": t.get("is_digital"),
                           "fis_indirim": para(rc.get("discount_amt")), "fis_toplam": para(rc.get("grandtotal")),
                           "baslik": (t.get("title") or "")[:100]})
        off += 100
        if not res or off >= (r.get("count") or 0):
            break
    yaz_csv(out / "BIZ_SIPARIS_TUTAR.csv", tr)
    E.log(f"biz: {len(tr)} islem (120 gun)")


def faz_rakip(api, ifadeler, out, sayfa):
    tum = {}
    for grup, liste in ifadeler.items():
        for ifade in liste:
            for p in range(sayfa):
                r = api.get("/listings/active", params={"keywords": ifade, "limit": 100, "offset": p * 100,
                                                         "sort_on": "score"}) or {}
                for x in r.get("results") or []:
                    tum.setdefault(x["listing_id"], {"gruplar": set(), "ifadeler": set(), "sira": 10 ** 6})
                    tum[x["listing_id"]]["gruplar"].add(grup)
                    tum[x["listing_id"]]["ifadeler"].add(ifade)
                    tum[x["listing_id"]]["sira"] = min(tum[x["listing_id"]]["sira"], p * 100 + (r["results"].index(x)))
    ids = list(tum)
    E.log(f"rakip: {len(ids)} tekil ilan")
    L = batch(api, ids, "Shop,buyerprice")
    if os.environ.get("RAKIP_DETAY", "1") == "1":
        ham = [L[0]] if L else []
        detay(api, L, ham)
        (out / "HAM_RAKIP.json").write_text(json.dumps(ham, indent=1)[:200000], encoding="utf-8")
    rows = []
    for x in L:
        d = satir(x)
        m = tum.get(x["listing_id"]) or {}
        d["gruplar"] = "|".join(sorted(m.get("gruplar", [])))
        d["ifadeler"] = "|".join(sorted(m.get("ifadeler", [])))
        d["arama_sira"] = m.get("sira")
        rows.append(d)
    yaz_csv(out / "RAKIP_ILANLAR.csv", rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--faz", choices=["biz", "rakip", "ikisi"], default="ikisi")
    ap.add_argument("--ifadeler", default="config/fiyat_ifadeler_20261216.json")
    ap.add_argument("--sayfa", type=int, default=1)
    a = ap.parse_args()
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    k, s = os.environ.get("ETSY_API_KEY", ""), os.environ.get("ETSY_SHARED_SECRET", "")
    E.mask(k); E.mask(s)
    store = E.TokenStore(os.environ["TOKEN_FILE"], k, s)
    if store.needs_refresh():
        store.refresh()
    api = SaltOkur(store)
    if a.faz in ("biz", "ikisi"):
        faz_biz(api, os.environ["ETSY_SHOP_ID"], out)
    if a.faz in ("rakip", "ikisi") and Path(a.ifadeler).exists():
        faz_rakip(api, json.loads(Path(a.ifadeler).read_text(encoding="utf-8")), out, a.sayfa)
    E.log(f"istek {api.calls}, kalan {api.remaining}")


if __name__ == "__main__":
    main()
