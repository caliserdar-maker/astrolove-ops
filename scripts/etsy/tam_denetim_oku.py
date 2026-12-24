#!/usr/bin/env python3
"""SALT OKUMA (yalniz GET): tum ilanlarin baslik, aciklama, etiket, gorsel/alt metin, film, ceviri, kisisellestirme kutusu, secenek, fiyat ve
ozellikleri + magaza bilgileri (bolum, iade, hazirlik suresi, kargo, uretim ortagi). Serdar 23 Ara 2026 "butun ilanlar tek tek arastirilacak".
Cikti: <out>/acik/ACTIF.json (yayindaki ilanlar, herkesin gordugu bilgiler) ve <out>/gizli/{TASLAK,MAGAZA}.json (yalniz Drive).
Ortam: ETSY_API_KEY, ETSY_SHARED_SECRET, ETSY_SHOP_ID, TOKEN_FILE."""
import argparse
import html
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import etsy_common as E  # noqa: E402

DAHIL = "images,videos,translations,personalization"  # olculdu 24 Ara: toplu okumada inventory/shipping yok (400)
ESKI = 1798125180                                  # 24 Ara 15:13 UTC: onceki tam okuma (51612330912); ondan beri degismeyenin envanteri yeniden okunmaz
TAM = set("4647046047 4647261837 4647162792 4647765248 4647639934 4647291324 4647779164 4647802592 4647667842 4570226386 4633975933 4644917222 4644713098".split())  # her zaman tam okunur
ATLA = {"user_id", "shop_id"}
MAGAZA = {"sections": "sections", "iade": "policies/return", "hazirlik": "readiness-state-definitions", "ortak": "production-partners",
          "kargo": "shipping-profiles"}
MAGAZA_ALAN = ("shop_name", "title", "announcement", "sale_message", "digital_sale_message", "policy_welcome", "policy_payment", "policy_shipping",
               "policy_refunds", "policy_additional", "policy_seller_info", "policy_privacy", "vacation_message", "listing_active_count",
               "digital_listing_count", "languages", "currency_code", "is_using_structured_policies", "review_average", "review_count")


def dur(m):
    raise SystemExit("DUR: " + m)


class Istemci(E.Etsy):
    """Yalniz GET."""
    def _call(self, method, path, params=None, data=None, ok404=False, json_body=None, tek=False):
        if str(method).upper() != "GET":
            raise SystemExit(f"YASAK yazma: {method} {path}")
        return super()._call(method, path, params=params, data=data, ok404=ok404, json_body=json_body, tek=tek)

    def post_file(self, path, files, data=None, tekrar=3):
        raise SystemExit(f"YASAK yazma: POST {path}")


def coz(x):
    if isinstance(x, str):
        return html.unescape(x)
    if isinstance(x, list):
        return [coz(i) for i in x]
    if isinstance(x, dict):
        return {k: coz(v) for k, v in x.items()}
    return x


def liste(api, shop, durum):
    out, top = [], None
    while True:
        j = api.get(f"/shops/{shop}/listings", params={"state": durum, "limit": 100, "offset": len(out)}) or {}
        r = j.get("results") or []
        top = j.get("count") if top is None else top
        out += [str(x["listing_id"]) for x in r]
        if not r or len(r) < 100:
            break
    if not isinstance(top, int) or len(set(out)) != top:
        dur(f"{durum} listesi kesik: {len(set(out))} / {top}")
    return out


def ayrinti(api, idler):
    """25'lik parca (ceviriler buyuk)."""
    out = {}
    for i in range(0, len(idler), 25):
        api.kota_kapisi("parca")
        j = api.get("/listings/batch", params={"listing_ids": ",".join(idler[i:i + 25]), "includes": DAHIL}) or {}
        for x in j.get("results") or []:
            out[str(x["listing_id"])] = {k: v for k, v in coz(x).items() if k not in ATLA}
    eksik = [i for i in idler if i not in out]
    if eksik:
        dur(f"ayrinti gelmedi: {eksik[:5]} ({len(eksik)})")
    return out


def secenek(inv):
    s = []
    for p in (inv or {}).get("products") or []:
        d = {v.get("property_name"): "/".join(map(str, v.get("values") or [])) for v in p.get("property_values") or []}
        for o in p.get("offerings") or []:
            f = o.get("price") or {}
            s.append(dict(sec=coz(d), sku=p.get("sku"), fiyat=(f.get("amount") or 0) / (f.get("divisor") or 1), adet=o.get("quantity"), acik=o.get("is_enabled"),
                          hazirlik=o.get("readiness_state_id")))
    return s


def oku(api, shop, out, ilan_basina=True):
    out = Path(out)
    api.kota_kapisi("basla")
    (out / "acik").mkdir(parents=True, exist_ok=True)
    (out / "gizli").mkdir(parents=True, exist_ok=True)
    say = {}
    for durum, yol in (("active", out / "acik" / "AKTIF.json"),):   # taslaklar bu turda okunmaz
        L = ayrinti(api, liste(api, shop, durum))
        for n, (lid, x) in enumerate(L.items(), 1):
            inv = x.pop("inventory", None)
            x["_secenek"] = secenek(inv) if (inv or {}).get("products") else None
            degisti = max(x.get(k) or 0 for k in ("updated_timestamp", "last_modified_timestamp", "state_timestamp")) >= ESKI or lid in TAM
            x["_degisti"] = degisti
            if ilan_basina and (degisti or durum == "draft"):
                api.kota_kapisi(f"ilan {lid}")
                if x["_secenek"] is None:
                    x["_secenek"] = secenek(api.get(f"/listings/{lid}/inventory", ok404=True))
                if x.get("listing_type") != "physical":
                    x["_dosya"] = (api.get(f"/shops/{shop}/listings/{lid}/files", ok404=True) or {}).get("results")
                pr = (api.get(f"/shops/{shop}/listings/{lid}/properties", ok404=True) or {}).get("results") or []
                x["_ozellik"] = coz({p.get("property_name"): p.get("values") for p in pr})
                if n % 50 == 0:
                    E.log(f"{n}/{len(L)} | kota {api.remaining}")
        yol.write_text(json.dumps(list(L.values()), ensure_ascii=False, indent=1), encoding="utf-8")
        say[durum] = len(L)
    m = api.get(f"/shops/{shop}") or {}
    M = {"magaza": coz({k: m.get(k) for k in MAGAZA_ALAN})}
    for ad, u in MAGAZA.items():
        M[ad] = coz(api.get(f"/shops/{shop}/{u}", ok404=True) or {}).get("results")
    M["sayilar"] = say
    (out / "gizli" / "MAGAZA.json").write_text(json.dumps(M, ensure_ascii=False, indent=1), encoding="utf-8")
    E.log(f"SONUC {say} | istek {api.calls} | kota {api.remaining}")
    return say


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="_out")
    a = ap.parse_args(argv)
    key, shared, shop = (os.environ.get(k, "") for k in ("ETSY_API_KEY", "ETSY_SHARED_SECRET", "ETSY_SHOP_ID"))
    if not (key and shared and shop.isdigit()):
        dur("ortam eksik")
    E.mask(key)
    E.mask(shared)
    store = E.TokenStore(os.environ["TOKEN_FILE"], key, shared)
    if store.needs_refresh():
        store.refresh()
    oku(Istemci(store), shop, a.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
