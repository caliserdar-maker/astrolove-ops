#!/usr/bin/env python3
"""78 cift posterin "Holiday" (ozel gun) alani: Christmas -> Valentine's Day. ETSY'YE YAZAR: yalniz data/pod/pod78_ids.csv ilanlari ve yalniz bu alan.
Hazirlik onayi Serdar 24 Ara 2026 (Soru 72 "Evet"); her canli yazim serdar-yayin onayi ister. Baslik, etiket, metin, gorsel, fiyat gonderilmez.

  --mod oku  : SALT OKUMA. Tek istekle butun ilanlar + ilan basina ozellikler; OUT/YEDEK.json ve OUT/PLAN.json.
  --mod yaz  : --confirm OZEL_GUN_CANLI ve ayni kosuda alinmis OUT/YEDEK.json zorunlu. Butun ilanlar yedekle ayni degilse DUR (istek yok). Sonra
               ilan ilan: taze ozellik okumasi yedekle ayniysa yazilir, geri okunur; ilk hatada kalanlar gonderilmez. Sonunda butun ilanlar yeniden
               okunur: diger her alan (GECICI haric) ayni olmali, aksi FAIL.
  --mod geri : --confirm OZEL_GUN_GERI. Ayni yol, ters yon (Valentine's Day -> Christmas).
  --kapsam   : deneme = ozel_gun_78.json'daki tek ilan; kalan = haric listesi disindaki butun ilanlar (deneme ilani canlida yeni degilse yaz DUR).
Istek: oku 1 + N, yaz 3N + 2 (N = yazilacak ilan). Ortam: ETSY_API_KEY, ETSY_SHARED_SECRET, ETSY_SHOP_ID, TOKEN_FILE."""
import argparse
import csv
import datetime as dt
import html
import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import requests  # noqa: E402

import etsy_common as E  # noqa: E402

ONAY = {"yaz": "OZEL_GUN_CANLI", "geri": "OZEL_GUN_GERI"}
OZELLIK, KATEGORI = 46803063659, 1027                        # Holiday; Wall Decor
NOEL, SEVGILILER = (35, "Christmas"), (44, "Valentine's Day")
BEKLE_SN = 5
GECICI = {"views", "num_favorers", "updated_timestamp", "last_modified_timestamp"}   # yazimdan bagimsiz degisen alanlar
PLAN = json.loads(Path(__file__).with_name("ozel_gun_78.json").read_text(encoding="utf-8"))
ILANLAR = {r["listing_id"]: r for r in csv.DictReader(open(Path(__file__).resolve().parents[2] / "data/pod/pod78_ids.csv", encoding="utf-8"))}


def dur(m):
    raise SystemExit(f"DUR: {m}")


def bugun():
    return dt.datetime.now(dt.timezone.utc).date().isoformat()


def kapsam(ad):
    kotu = sorted({PLAN["deneme"], *PLAN["haric"]} - set(ILANLAR))
    if len(ILANLAR) != 78 or kotu or PLAN["deneme"] in PLAN["haric"]:
        dur(f"plan gecersiz: {len(ILANLAR)} ilan, taninmayan {kotu}")
    return [PLAN["deneme"]] if ad == "deneme" else [i for i in ILANLAR if i not in PLAN["haric"]]


def kaydet(out, ad, veri):
    Path(out).mkdir(parents=True, exist_ok=True)
    Path(out, ad).write_text(json.dumps(veri, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def ilanlar_oku(api, idler):
    """Tek GET ile butun ilanlar -> {id: ilan}; eksik, yabanci ya da beklenmeyen ilanda DUR."""
    r = api.get("/listings/batch", params={"listing_ids": ",".join(idler)}) or {}
    L = {str(x.get("listing_id")): x for x in r.get("results") or []}
    if sorted(L) != sorted(idler):
        dur(f"istenen {len(idler)} ilan, gelen {len(L)}; eksik {sorted(set(idler) - set(L))}")
    for i, x in L.items():
        baslik = html.unescape(x.get("title") or "").lower()
        if x.get("taxonomy_id") != KATEGORI or any(ILANLAR[i][k].lower() not in baslik for k in "ab"):
            dur(f"{i} {ILANLAR[i]['cift']}: kategori ya da baslik beklenen degil")
    return L


def ozellik_oku(api, shop, lid):
    r = api.get(f"/shops/{shop}/listings/{lid}/properties")
    if not isinstance(r, dict) or not isinstance(r.get("results"), list):
        dur(f"{lid} ozellik yaniti beklenen bicimde degil")
    return r["results"]


def sade(P):
    """-> {ozellik no: (sirali deger nolari, sirali adlar, olcek)}; bos kayit sayilmaz."""
    return {int(p["property_id"]): (sorted(int(v) for v in p.get("value_ids") or []), sorted(html.unescape(str(v)) for v in p.get("values") or []), p.get("scale_id"))
            for p in P if p.get("value_ids") or p.get("values")}


def deger(d):
    return [d[0]], [d[1]], None


def hedef(P, yeni):
    """Yedekteki ozellikler, yalniz Holiday yeni degerde."""
    return sade(P) | {OZELLIK: deger(yeni)}


def fark(a, b):
    return sorted(k for k in set(a) | set(b) if k not in GECICI and a.get(k) != b.get(k))


def durum(L, P, eski, yeni):
    """-> yaz | tamam | atla (yayinda degil); Holiday iki degerden biri degilse DUR."""
    if L.get("state") != "active":
        return "atla"
    h = sade(P).get(OZELLIK)
    if h == deger(yeni):
        return "tamam"
    if h != deger(eski):
        dur(f"{L.get('listing_id')}: Holiday beklenen degil: {h}")
    return "yaz"


def yon(mod):
    return (SEVGILILER, NOEL) if mod == "geri" else (NOEL, SEVGILILER)


def oku(api, shop, idler, mod, out):
    """SALT OKUMA: yedek + plan."""
    eski, yeni = yon(mod)
    L = ilanlar_oku(api, idler)
    Y = {i: dict(ilan=L[i], ozellikler=ozellik_oku(api, shop, i)) for i in idler}
    kaydet(out, "YEDEK.json", Y)
    kaydet(out, "PLAN.json", {i: dict(cift=ILANLAR[i]["cift"], state=L[i].get("state"), holiday=sade(Y[i]["ozellikler"]).get(OZELLIK)) for i in idler})
    d = [durum(y["ilan"], y["ozellikler"], eski, yeni) for y in Y.values()]
    E.log(f"OKU {len(idler)} ilan | {eski[1]} -> {yeni[1]}: yazilacak {d.count('yaz')}, zaten {d.count('tamam')}, yayinda degil {d.count('atla')} | istek {api.calls} | kota {api.remaining}")


def tek_yaz(api, shop, lid, P, yeni):
    """Bir ilan: taze okuma yedekle ayniysa yazar, geri okur. -> (sonuc, ayrinti)"""
    if sade(ozellik_oku(api, shop, lid)) != sade(P):
        return "DURDU", "ozellikler yedekten sonra degismis; yazilmadi"
    hata, c = None, None
    try:
        api.put(f"/shops/{shop}/listings/{lid}/properties/{OZELLIK}", {"value_ids": str(yeni[0]), "values": yeni[1]})
    except (SystemExit, requests.RequestException, ValueError) as x:      # istek islenmis olabilir: sonuc canlidan okunur
        hata = str(x)[:300]
    for i in range(3):
        try:
            c = sade(ozellik_oku(api, shop, lid))
        except (SystemExit, requests.RequestException, ValueError) as x:
            c, hata = None, hata or str(x)[:300]
        if c == hedef(P, yeni):
            return "PASS", hata
        if i < 2:
            time.sleep(BEKLE_SN)
    return ("BELIRSIZ", hata) if c is None else ("FAIL", hata or f"canli {c}")


def yaz(api, shop, idler, mod, kap, out):
    eski, yeni = yon(mod)
    Y = json.loads(Path(out, "YEDEK.json").read_text(encoding="utf-8"))
    if list(Y) != idler:
        dur("yedek bu kapsamin yedegi degil")
    L = ilanlar_oku(api, idler)
    f = {i: x for i in idler if (x := fark(Y[i]["ilan"], L[i]))}
    if f:
        dur(f"yedekten sonra degisen ilan: {f}")
    d = {i: durum(L[i], Y[i]["ozellikler"], eski, yeni) for i in idler}
    if mod == "yaz" and kap == "kalan" and d.get(PLAN["deneme"]) != "tamam":
        dur("once deneme ilani yazilip bakilmali")
    isler = [i for i in idler if d[i] == "yaz"]
    gerek = 3 * len(isler) + 1 + 20 + E.KOTA_SINIRI               # 20: yeniden deneme payi
    if api.remaining is None or int(api.remaining) < gerek:
        dur(f"kalan kota {api.remaining} < {gerek}")
    rapor = {i: dict(cift=ILANLAR[i]["cift"], sonuc={"yaz": "YAZILMADI", "tamam": "ZATEN_TAMAM", "atla": "YAYINDA_DEGIL"}[d[i]]) for i in idler}
    kaydet(out, "RAPOR.json", rapor)
    kotu = 0
    for i in isler:
        try:
            s, a = tek_yaz(api, shop, i, Y[i]["ozellikler"], yeni)
        except (SystemExit, requests.RequestException, ValueError) as x:   # yazimdan onceki okuma hatasi
            s, a = "DURDU", str(x)[:300]
        rapor[i].update(sonuc=s, ayrinti=a)
        kaydet(out, "RAPOR.json", rapor)
        E.log(f"{i} {ILANLAR[i]['cift']}: {s}{' | ' + str(a) if a else ''}")
        if s != "PASS":
            kotu = 1
            break
    S = ilanlar_oku(api, idler)
    kaydet(out, "SONRA.json", S)
    f = {i: x for i in idler if (x := fark(L[i], S[i]))}
    for i, x in f.items():
        rapor[i]["diger_alan_farki"] = x
    kaydet(out, "RAPOR.json", rapor)
    n = [r["sonuc"] for r in rapor.values()]
    E.log(f"{mod.upper()} {'FAIL' if kotu or f else 'PASS'} | " + ", ".join(f"{k} {n.count(k)}" for k in sorted(set(n))) + f" | diger alan farki {f or 'yok'} | istek {api.calls} | kota {api.remaining}")
    return 1 if kotu or f else 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mod", required=True, choices=["oku", "yaz", "geri"])
    ap.add_argument("--kapsam", required=True, choices=["deneme", "kalan"])
    ap.add_argument("--yon", choices=["yaz", "geri"], default="yaz", help="oku icin: hangi yazimin yedegi")
    ap.add_argument("--out", required=True)
    ap.add_argument("--confirm", default="")
    a = ap.parse_args(argv)
    if a.mod in ONAY and a.confirm != ONAY[a.mod]:
        dur(f"yazim icin --confirm {ONAY[a.mod]}")
    if a.mod == "yaz" and bugun() < PLAN["ilk_gun"]:
        dur(f"yazim {PLAN['ilk_gun']} gununden once yok")
    idler = kapsam(a.kapsam)
    key, sec, shop = (os.environ[k] for k in ("ETSY_API_KEY", "ETSY_SHARED_SECRET", "ETSY_SHOP_ID"))
    E.mask(key)
    E.mask(sec)
    store = E.TokenStore(os.environ["TOKEN_FILE"], key, sec)
    if store.needs_refresh():
        store.refresh()
    api = E.Etsy(store)
    if a.mod == "oku":
        oku(api, shop, idler, a.yon, a.out)
        return 0
    return yaz(api, shop, idler, a.mod, a.kapsam, a.out)


if __name__ == "__main__":
    sys.exit(main())
