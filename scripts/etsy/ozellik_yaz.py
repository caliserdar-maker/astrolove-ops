#!/usr/bin/env python3
"""Tek ilanin BOS ozelliklerini (listing properties) doldurur. ETSY'YE YAZAR: yalniz ozellik_liste.json'daki ilan ve ozellikler.
Serdar onayi 23 Ara 2026 (kart): once Oglak dijital 4644914976 (deneme), ardindan kalan 11 tek burc dijital. Baska ilan ayri onay ister.
Cok degerli alan virgullu tek metin gider: form verisinde liste gonderilirse Etsy yalniz son degeri tutar (etiket13_yaz.py dersi).

  --mod oku : SALT OKUMA. Ilan + ozellikler okunur, OUT/YEDEK.json ve OUT/PLAN.json yazilir.
  --mod yaz : --confirm OZELLIK ve ayni kosuda alinmis OUT/YEDEK.json zorunlu. Yazmadan once taze okuma: state active, bolum, kategori ve
              baslik beklenen; dolu ozellikler yalniz beklenen "dolu" + zaten yazilmis yeni degerler; ilan ve ozellikler yedekle ayni;
              degilse DUR (istek yok). Yalniz eksik ozellikler PUT edilir; ilk hatada kalanlar gonderilmez. Sonra geri okuma: ozellikler
              tam olarak dolu + yeni ve ilanin diger her alani (GECICI haric) ayni; aksi FAIL (cikis 1).
Ortam: ETSY_API_KEY, ETSY_SHARED_SECRET, ETSY_SHOP_ID, TOKEN_FILE."""
import argparse
import html
import json
import os
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import requests  # noqa: E402

import etsy_common as E  # noqa: E402

ONAY = "OZELLIK"
BEKLE_SN = 5
# Yazimdan bagimsiz degisen alanlar (sayac / zaman damgasi)
GECICI = {"views", "num_favorers", "updated_timestamp", "last_modified_timestamp"}
ILANLAR = json.loads(Path(__file__).with_name("ozellik_liste.json").read_text(encoding="utf-8"))   # yalniz onayli ilanlar


def kota_istek(h):
    """En kotu durum: her PUT 3 gonderim, geri okuma 3 tur x 2 uc x 3 gonderim, + pay."""
    return 3 * len(h["yeni"]) + 18 + 8


def plan_kapisi(h):
    if not h["yeni"] or set(h["yeni"]) & set(h["dolu"]):
        raise SystemExit("DUR: yeni ozellik listesi bos ya da dolu bir ozelligi degistiriyor")
    for pid, y in h["yeni"].items():
        v, n = y["value_ids"], y["values"]
        if not pid.isdigit() or not v or len(v) != len(n) or len(set(v)) != len(v) or any("," in x or not x.strip() for x in n):
            raise SystemExit(f"DUR: ozellik {pid} degerleri gecersiz")


def gonderi(y):
    """PUT govdesi. Etsy `values` icinde ( ) muhtemelen kabul etmez (canli 400 "Array input ... is malformed", kosu 51341120256): sondaki parantezli
    ek metinden dusurulur, kimlik (value_ids) aynen gider; geri okumada kimlik ve Etsy'nin tam adi beklenir."""
    return {"value_ids": ",".join(str(v) for v in y["value_ids"]), "values": ",".join(re.sub(r" \([^()]*\)$", "", v) for v in y["values"])}


def canli_ozellik(P):
    """-> {pid: sirali value_ids}; degeri olmayan kayit bos sayilir. Kimliksiz ama metni olan kayit -> [] (beklenmeyen, durum DUR)."""
    return {str(p["property_id"]): sorted(int(v) for v in p.get("value_ids") or []) for p in P if p.get("value_ids") or p.get("values")}


def beklenen(h):
    b = {pid: sorted(v) for pid, v in h["dolu"].items()}
    b.update({pid: sorted(y["value_ids"]) for pid, y in h["yeni"].items()})
    return b


def cek(api, shop, lid):
    L = api.get(f"/listings/{lid}") or {}
    r = api.get(f"/shops/{shop}/listings/{lid}/properties")
    if not isinstance(r, dict) or not isinstance(r.get("results"), list):
        raise SystemExit(f"DUR: {lid} ozellik yaniti beklenen bicimde degil")
    return L, r["results"]


def eksik(L, P, lid, h):
    """-> yazilacak pid listesi; beklenmeyen ilan ya da ozellikte DUR."""
    if str(L.get("listing_id")) != lid:
        raise SystemExit(f"DUR: okunan ilan {L.get('listing_id')} != {lid}")
    if (L.get("shop_section_id"), L.get("taxonomy_id")) != (h["bolum"], h["kategori"]) or not html.unescape(L.get("title") or "").startswith(h["baslik"]):
        raise SystemExit(f"DUR: {lid} bolum / kategori / baslik beklenen degil")
    c, b = canli_ozellik(P), beklenen(h)
    ters = {k: v for k, v in c.items() if b.get(k) != v}
    yok = [k for k in h["dolu"] if k not in c]
    if ters or yok:
        raise SystemExit(f"DUR: {lid} canli ozellikler beklenen degil: fazla/farkli {ters}, eksik {yok}")
    return [k for k in h["yeni"] if k not in c]


def metin_farki(P, h):
    """Yeni ozelliklerde kimlik dogru ama ad ya da olcek beklenen degilse -> {pid: canli}."""
    c = {str(p["property_id"]): p for p in P}
    return {k: dict(values=c[k].get("values"), scale_id=c[k].get("scale_id")) for k, y in h["yeni"].items() if k in c and (
        c[k].get("scale_id") or sorted(html.unescape(str(v)) for v in c[k].get("values") or []) != sorted(y["values"]))}


def fark(a, b):
    return sorted(k for k in set(a) | set(b) if k not in GECICI and a.get(k) != b.get(k))


def kaydet(out, ad, veri):
    Path(out).mkdir(parents=True, exist_ok=True)
    Path(out, ad).write_text(json.dumps(veri, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def oku(api, shop, lid, h, out):
    L, P = cek(api, shop, lid)
    kaydet(out, "YEDEK.json", dict(ilan=L, ozellikler=P))
    e = eksik(L, P, lid, h)
    kaydet(out, "PLAN.json", dict(listing_id=lid, state=L.get("state"), canli=canli_ozellik(P), yazilacak={k: h["yeni"][k] for k in e}))
    E.log(f"OKU {lid}: state {L.get('state')} | dolu {len(canli_ozellik(P))} | yazilacak {len(e)} | kalan kota {api.remaining}")
    for k in e:
        E.log(f"  {h['yeni'][k]['ad']}: {', '.join(h['yeni'][k]['values'])}")


def yaz(api, shop, lid, h, out):
    yedek = json.loads(Path(out, "YEDEK.json").read_text(encoding="utf-8"))
    L, P = cek(api, shop, lid)
    e = eksik(L, P, lid, h)
    if L.get("state") != "active":
        raise SystemExit(f"DUR: {lid} state {L.get('state')}; yalniz active ilana yazilir")
    f = fark(yedek["ilan"], L)
    if f or canli_ozellik(yedek["ozellikler"]) != canli_ozellik(P):
        raise SystemExit(f"DUR: {lid} yedekten sonra degismis: {f or 'ozellikler'}")
    mf = metin_farki(P, h)
    if mf:
        kaydet(out, "SONUC.json", dict(listing_id=lid, sonuc="FAIL", metin_farki=mf))
        E.log(f"{lid}: FAIL, canli ad / olcek beklenen degil, yazim yok: {mf}")
        return 1
    if not e:
        kaydet(out, "SONUC.json", dict(listing_id=lid, sonuc="ZATEN_YENI", ozellik=canli_ozellik(P)))
        E.log(f"{lid}: ZATEN_YENI, yazim yok")
        return 0
    if api.remaining is None or int(api.remaining) < kota_istek(h) + E.KOTA_SINIRI:
        raise SystemExit(f"DUR: kalan kota {api.remaining} < {kota_istek(h) + E.KOTA_SINIRI}")
    hata = None
    for pid in e:
        y = h["yeni"][pid]
        try:
            api.put(f"/shops/{shop}/listings/{lid}/properties/{pid}", gonderi(y))
        except (SystemExit, requests.RequestException, ValueError) as x:     # istek islenmis olabilir: geri okunur, sonuc canlidan cikar
            hata = f"{pid} {y['ad']}: {str(x)[:300]}"
            E.log(f"{lid}: PUT hatasi, kalanlar gonderilmedi: {hata}")
            break
    S = Q = None
    for i in range(3):
        try:
            S, Q = cek(api, shop, lid)
        except (SystemExit, requests.RequestException, ValueError) as x:
            S = Q = None
            hata = hata or str(x)[:300]
            E.log(f"{lid}: geri okuma hatasi: {str(x)[:300]}")
        if Q is not None and canli_ozellik(Q) == beklenen(h):
            break
        if i < 2:
            time.sleep(BEKLE_SN)
    if Q is None:
        kaydet(out, "SONUC.json", dict(listing_id=lid, sonuc="BELIRSIZ", hata=hata))
        E.log(f"{lid}: BELIRSIZ, geri okunamadi; yeniden yazma, once canli ilani oku")
        return 1
    c, b, f = canli_ozellik(Q), beklenen(h), fark(L, S)
    of = {k: dict(beklenen=b.get(k), canli=c.get(k)) for k in sorted(set(b) | set(c)) if b.get(k) != c.get(k)}
    mf = metin_farki(Q, h)
    sonuc = "PASS" if not of and not f and not mf else "FAIL"
    kaydet(out, "SONRA.json", dict(ilan=S, ozellikler=Q))
    kaydet(out, "SONUC.json", dict(listing_id=lid, sonuc=sonuc, state=S.get("state"), ozellik_farki=of, metin_farki=mf, diger_alan_farki=f, hata=hata,
                                   ozellikler={p.get("property_name"): p.get("values") for p in Q}, kalan_kota=api.remaining))
    E.log(f"{lid}: {sonuc} | ozellik {len(c)} | fark {of or mf or 'yok'} | state {S.get('state')} | diger alan farki {f or 'yok'} | kota {api.remaining}")
    return 0 if sonuc == "PASS" else 1


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mod", required=True, choices=["oku", "yaz"])
    ap.add_argument("--ilan", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--confirm", default="")
    a = ap.parse_args(argv)
    if a.ilan not in ILANLAR:
        raise SystemExit(f"DUR: {a.ilan} onayli ilan listesinde yok")
    if a.mod == "yaz" and a.confirm != ONAY:
        raise SystemExit(f"DUR: yazim icin --confirm {ONAY}")
    h = ILANLAR[a.ilan]
    plan_kapisi(h)
    key, sec, shop = (os.environ[k] for k in ("ETSY_API_KEY", "ETSY_SHARED_SECRET", "ETSY_SHOP_ID"))
    E.mask(key)
    E.mask(sec)
    store = E.TokenStore(os.environ["TOKEN_FILE"], key, sec)
    if store.needs_refresh():
        store.refresh()
    api = E.Etsy(store)
    if a.mod == "oku":
        oku(api, shop, a.ilan, h, a.out)
        return 0
    return yaz(api, shop, a.ilan, h, a.out)


if __name__ == "__main__":
    sys.exit(main())
