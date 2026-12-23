#!/usr/bin/env python3
"""Tek ilanin EN etiketlerini 13'e tamamlar. ETSY'YE YAZAR: yalniz ILANLAR'daki ilan, yalniz `tags` alani, tek updateListing.
Serdar onayi 23 Ara 2026: 4644917222 (Scorpio) ve 4644917676 (Capricorn, deneme) tek burc poster; canlida 1 etiket. Yeni ilan eklemek ayri Serdar onayi ister.
Neden 1 etiket: taslak betigi etiketi liste gonderiyordu; form verisinde Etsy tekrar eden alanin yalniz sonuncusunu tutar. Bu yuzden
etiketler virgullu tek metin gider.

  --mod oku : SALT OKUMA. Ilan okunur, OUT/YEDEK.json (tam ilan) ve plan yazilir.
  --mod yaz : --confirm ETIKET13 ve ayni kosuda alinmis OUT/YEDEK.json zorunlu. Yazmadan once taze okuma: state active, bolum ve baslik
              beklenen, etiketler ESKI ya da YENI, ilan yedekle ayni; degilse DUR (istek yok). Sonra geri okuma: 13 etiket birebir ve
              etiket disi her alan (GECICI haric) yazmadan onceki ile ayni; aksi FAIL (cikis 1).
Ortam: ETSY_API_KEY, ETSY_SHARED_SECRET, ETSY_SHOP_ID, TOKEN_FILE."""
import argparse
import html
import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import requests  # noqa: E402

import etsy_common as E  # noqa: E402

ONAY = "ETIKET13"
KOTA_ISTEK = 16          # en kotu: 1 beyan okumasi (3 deneme) + 3 gonderim + 3 geri okuma (3'er deneme) = 15 + pay
BEKLE_SN = 5
# Yazimdan bagimsiz degisen alanlar (sayac / zaman damgasi)
GECICI = {"tags", "views", "num_favorers", "updated_timestamp", "last_modified_timestamp"}
ILANLAR = {
    "4644917222": {
        "bolum": 62121264,
        "baslik": "Scorpio Zodiac Poster",
        "eski": ["zodiac birthday gift"],
        "yeni": ["scorpio gift", "scorpio wall art", "scorpio poster", "zodiac gift", "astrology gift", "astrology wall art",
                 "zodiac wall art", "zodiac birthday gift", "zodiac sign gift", "zodiac print", "zodiac poster", "astrology print",
                 "personalized zodiac"],
    },
    "4644917676": {
        "bolum": 62121264,
        "baslik": "Capricorn Zodiac Poster",
        "eski": ["zodiac birthday gift"],
        "yeni": ["capricorn gift", "capricorn wall art", "capricorn poster", "capricorn zodiac", "capricorn art print", "zodiac gift",
                 "astrology gifts", "celestial wall art", "astrology wall art", "zodiac sign gifts", "zodiac wall art",
                 "horoscope gifts", "astrology lover gift"],
    },
}


def etiketler(L):
    return [html.unescape(str(t)) for t in (L.get("tags") or [])]


def plan_kapisi(h):
    y = h["yeni"]
    if len(y) != 13 or len(set(y)) != 13 or any(not t or len(t) > 20 or "," in t or t != t.strip().lower() for t in y):
        raise SystemExit("DUR: yeni etiket listesi 13 benzersiz, en cok 20 karakter kuralina uymuyor")


def durum(L, lid, h):
    """-> 'ESKI' | 'YENI'; beklenmeyen ilan ya da etikette DUR."""
    if str(L.get("listing_id")) != lid:
        raise SystemExit(f"DUR: okunan ilan {L.get('listing_id')} != {lid}")
    if L.get("shop_section_id") != h["bolum"] or not html.unescape(L.get("title") or "").startswith(h["baslik"]):
        raise SystemExit(f"DUR: {lid} bolum / baslik beklenen degil")
    c = sorted(etiketler(L))
    if c == sorted(h["yeni"]):
        return "YENI"
    if c == sorted(h["eski"]):
        return "ESKI"
    raise SystemExit(f"DUR: {lid} canli etiketler ne eski ne yeni: {etiketler(L)}")


def sabit(L):
    return {k: v for k, v in L.items() if k not in GECICI}


def fark(a, b):
    a, b = sabit(a), sabit(b)
    return sorted(k for k in set(a) | set(b) if a.get(k) != b.get(k))


def kaydet(out, ad, veri):
    Path(out).mkdir(parents=True, exist_ok=True)
    Path(out, ad).write_text(json.dumps(veri, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def oku(api, lid, h, out):
    L = api.get(f"/listings/{lid}") or {}
    kaydet(out, "YEDEK.json", L)
    d = durum(L, lid, h)
    E.log(f"OKU {lid}: state {L.get('state')} | etiket {len(etiketler(L))} | {d} | kalan kota {api.remaining}")
    E.log(f"  canli : {', '.join(etiketler(L))}")
    E.log(f"  yeni  : {', '.join(h['yeni'])}")
    kaydet(out, "PLAN.json", dict(listing_id=lid, state=L.get("state"), durum=d, canli=etiketler(L), yeni=h["yeni"]))
    return d


def yaz(api, shop, lid, h, out):
    yedek = json.loads(Path(out, "YEDEK.json").read_text(encoding="utf-8"))
    L = api.get(f"/listings/{lid}") or {}
    d = durum(L, lid, h)
    if L.get("state") != "active":       # updateListing taslagi yayina alir (CLAUDE.md 7 Eyl)
        raise SystemExit(f"DUR: {lid} state {L.get('state')}; yalniz active ilana yazilir")
    f = fark(yedek, L)
    if f or sorted(etiketler(yedek)) != sorted(etiketler(L)):
        raise SystemExit(f"DUR: {lid} yedekten sonra degismis: {f}")
    if d == "YENI":
        kaydet(out, "SONUC.json", dict(listing_id=lid, sonuc="ZATEN_YENI", etiket=etiketler(L)))
        E.log(f"{lid}: ZATEN_YENI, yazim yok")
        return 0
    if api.remaining is None or int(api.remaining) < KOTA_ISTEK + E.KOTA_SINIRI:
        raise SystemExit(f"DUR: kalan kota {api.remaining} < {KOTA_ISTEK + E.KOTA_SINIRI}")
    hata = None
    try:
        api.patch(f"/shops/{shop}/listings/{lid}", {"tags": ",".join(h["yeni"])})
    except (SystemExit, requests.RequestException) as e:     # istek islenmis olabilir: yine geri okunur, sonuc canlidan cikar
        hata = str(e)[:200]
        E.log(f"{lid}: PATCH hatasi: {hata}")
    S = None
    for i in range(3):
        try:
            S = api.get(f"/listings/{lid}") or {}
        except (SystemExit, requests.RequestException) as e:
            hata = str(e)[:200]
            E.log(f"{lid}: geri okuma hatasi: {hata}")
        if S and sorted(etiketler(S)) == sorted(h["yeni"]):
            break
        if i < 2:
            time.sleep(BEKLE_SN)
    if not S:
        kaydet(out, "SONUC.json", dict(listing_id=lid, sonuc="BELIRSIZ", hata=hata))
        E.log(f"{lid}: BELIRSIZ, geri okunamadi; yeniden yazma, once canli ilani oku")
        return 1
    f = fark(L, S)
    tamam = sorted(etiketler(S)) == sorted(h["yeni"])
    sonuc = "PASS" if tamam and not f else "FAIL"
    kaydet(out, "SONRA.json", S)
    kaydet(out, "SONUC.json", dict(listing_id=lid, sonuc=sonuc, state=S.get("state"), etiket=etiketler(S), diger_alan_farki=f, hata=hata,
                                   kalan_kota=api.remaining))
    E.log(f"{lid}: {sonuc} | etiket {len(etiketler(S))} | state {S.get('state')} | diger alan farki {f or 'yok'} | kota {api.remaining}")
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
        oku(api, a.ilan, h, a.out)
        return 0
    return yaz(api, shop, a.ilan, h, a.out)


if __name__ == "__main__":
    sys.exit(main())
