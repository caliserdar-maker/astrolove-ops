#!/usr/bin/env python3
"""78 cift posterin "Holiday" (ozel gun) alani: Christmas -> Valentine's Day. ETSY'YE YAZAR: yalniz data/pod/pod78_ids.csv ilanlari ve yalniz bu alan.
Hazirlik onayi Serdar 24 Ara 2026 (Soru 72 "Evet"); her canli yazim serdar-yayin onayi ister. Baslik, etiket, metin, gorsel, fiyat gonderilmez.

  --mod oku  : SALT OKUMA. Butun ilanlar tek istekle + ilan basina ozellikler; OUT/YEDEK.json ve OUT/PLAN.json.
  --mod yaz  : --confirm OZEL_GUN_CANLI ve ayni kosuda alinmis OUT/YEDEK.json zorunlu. Butun ilanlar yedekle ayni degilse DUR (istek yok). Sonra
               ilan ilan: taze ozellik okumasi yedekle ayniysa yazilir; ozellikler VE ilanin diger her alani geri okunur; ilk farkta kalanlar gonderilmez.
  --mod geri : --confirm OZEL_GUN_GERI. Yalniz Holiday alanini Christmas'a dondurur (yedegin tamamini geri koyan bir yol DEGILDIR); Holiday'i
               Valentine's Day olmayan ilan atlanir ve raporda yazar. haric listesine bakmaz.
  --kapsam   : deneme = ozel_gun_78.json'daki tek ilan; kalan = haric disindaki butun ilanlar (deneme disinda yaz icin --deneme-rapor: denemenin PASS raporu);
               tek = --ilan ile verilen ilan (haric listesindeki ilan yazilmaz).
Gorsel araci (cift_poster_toplu / boga_basak_ilan) ozellikleri yedekle kiyaslar: yedegi alinmis ilan Holiday degisince ne yazilir ne geri alinir. Bu yuzden
o ilanlar gorsel yazimi bitene kadar haric listesinde kalir (kapsam() denetler); gorseli geri almak gerekirse ONCE bu arac geri + tek, sonra gorsel geri.
deneme_kosu olarak EN SON denemenin kosusu verilir. Deneme yazilip raporu PASS olmadiysa: geri (deneme) + yeniden deneme. FAIL veren ilan yeniden kosuda "tamam" sayilabilir: once elle bakilir. Silinen
ya da basligi / kategorisi degisen ilan geri + kalan kosusunu durdurur; o zaman geri + tek.
Istek: oku 2 + N, yaz 1 + 4N, deneme disinda + 1 (N = yazilacak ilan). Ortam: ETSY_API_KEY, ETSY_SHARED_SECRET, ETSY_SHOP_ID, TOKEN_FILE."""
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
NOEL, SEVGILILER = (35, "Christmas"), (48, "Valentine's Day")          # canli taksonomi okumasi, kosu 51569163164
BEKLE_SN = 5
GECICI = {"views", "num_favorers", "updated_timestamp", "last_modified_timestamp"}   # yazimdan bagimsiz degisen alanlar
PLAN = json.loads(Path(__file__).with_name("ozel_gun_78.json").read_text(encoding="utf-8"))
SATIS = {"quantity", "state_timestamp", "ending_timestamp", "creation_timestamp", "created_timestamp"}   # adet en cok SATIS_ADET azaldiysa satistir: farktan sayilmaz, loga yazilir
SATIS_ADET = 5
TOPLU_YEDEK = set(json.loads(Path(__file__).with_name("cift_poster_toplu.json").read_text(encoding="utf-8"))["yedek"])
ILANLAR = {r["listing_id"]: r for r in csv.DictReader(open(Path(__file__).resolve().parents[2] / "data/pod/pod78_ids.csv", encoding="utf-8"))}


def dur(m):
    raise SystemExit(f"DUR: {m}")


def bugun():
    return dt.datetime.now(dt.timezone.utc).date().isoformat()


def kapsam(ad, ilan="", mod="yaz"):
    """-> ilan listesi. haric / gorseli_biten listesi ve gorsel aracinin yedekleri burada denetlenir."""
    kotu = sorted({PLAN["deneme"], *PLAN["haric"], *PLAN["gorseli_biten"]} - set(ILANLAR))
    if len(ILANLAR) != 78 or kotu or PLAN["deneme"] in PLAN["haric"]:
        dur(f"plan gecersiz: {len(ILANLAR)} ilan, taninmayan {kotu}")
    if (ad == "tek") != bool(ilan) or (ilan and ilan not in ILANLAR):
        dur(f"kapsam {ad} ile ilan {ilan!r} uyusmuyor")
    if mod != "geri":
        acik = sorted(TOPLU_YEDEK - set(PLAN["haric"]) - set(PLAN["gorseli_biten"]))
        if acik:
            dur(f"gorsel aracinin yedegi alinmis ama ne haric ne gorseli_biten listesinde: {acik}")
        if ilan in PLAN["haric"]:
            dur(f"{ilan} haric listesinde: {PLAN['haric'][ilan]}")
    if ad == "kalan":
        return [i for i in ILANLAR if mod == "geri" or i not in PLAN["haric"]]
    return [ilan or PLAN["deneme"]]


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
    f = {k for k in set(a) | set(b) if k not in GECICI and a.get(k) != b.get(k)}
    if "quantity" in f and isinstance(a.get("quantity"), int) and isinstance(b.get("quantity"), int) and 0 < a["quantity"] - b["quantity"] <= SATIS_ADET:
        E.log(f"  {b.get('listing_id')}: adet {a['quantity']} -> {b['quantity']} (satis); fark sayilmadi")
        f -= SATIS
    return sorted(f)


def durum(L, P, eski, yeni):
    """-> yaz | tamam | atla (yayinda degil). Holiday iki degerden biri degilse: yaz yonunde DUR, geri yonunde o ilan atlanir."""
    if L.get("state") != "active":
        return "atla"
    h = sade(P).get(OZELLIK)
    if h == deger(yeni):
        return "tamam"
    if h != deger(eski):
        if eski == SEVGILILER:
            return "yabanci"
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
    S = ilanlar_oku(api, idler)                                  # yaz bu kiyasla baslar: kendiliginden oynayan alan varsa Serdar onayindan once gorulur
    f = {i: x for i in idler if (x := fark(L[i], S[i]))}
    if f:
        dur(f"yazim olmadan iki okuma arasinda degisen alan: {f}")
    E.log(f"OKU {len(idler)} ilan | {eski[1]} -> {yeni[1]}: yazilacak {d.count('yaz')}, zaten {d.count('tamam')}, yayinda degil {d.count('atla')}, Holiday baska {d.count('yabanci')} | istek {api.calls} | kota {api.remaining}")


def tek_yaz(api, shop, lid, L, P, yeni):
    """Bir ilan: taze okuma yedekle ayniysa yazar; ozellikleri ve ilanin diger alanlarini geri okur. -> (sonuc, ayrinti)"""
    if sade(ozellik_oku(api, shop, lid)) != sade(P):
        return "DURDU", "ozellikler yedekten sonra degismis; yazilmadi"
    hata, c, f = None, None, None
    try:
        api.put(f"/shops/{shop}/listings/{lid}/properties/{OZELLIK}", {"value_ids": str(yeni[0]), "values": yeni[1]})
    except (SystemExit, requests.RequestException, ValueError) as x:      # istek islenmis olabilir: sonuc canlidan okunur
        hata = str(x)[:300]
    for i in range(3):
        try:
            c, f = sade(ozellik_oku(api, shop, lid)), fark(L, ilanlar_oku(api, [lid])[lid])
        except (SystemExit, requests.RequestException, ValueError) as x:
            c, f, hata = None, None, hata or str(x)[:300]
        if c == hedef(P, yeni) and f == []:
            return "PASS", hata
        if i < 2:
            time.sleep(BEKLE_SN)
    if c is None:
        return "BELIRSIZ", f"geri okunamadi, yeniden yazmadan once canli ilana bak: {hata}"
    return "FAIL", f"{hata or ''} ozellik {'tamam' if c == hedef(P, yeni) else c} | diger alan farki {f or 'yok'}".strip()


def deneme_kapisi(api, shop, yol):
    """Deneme disindaki her yazim: denemenin PASS raporu (baska alani bozmamis) VE deneme ilani su an yeni degerde (geri alinmamis)."""
    p = Path(yol or "yok")
    r = json.loads(p.read_text(encoding="utf-8")) if p.is_file() else {}
    if set(r) != {PLAN["deneme"]} or r[PLAN["deneme"]].get("sonuc") != "PASS" or r[PLAN["deneme"]].get("yeni") != SEVGILILER[1]:
        dur("once deneme ilani yazilip bakilmali (denemenin PASS raporu yok)")
    if sade(ozellik_oku(api, shop, PLAN["deneme"])).get(OZELLIK) != deger(SEVGILILER):
        dur("deneme ilani su an Valentine's Day degil (geri alinmis olabilir); yazim yok")


def yaz(api, shop, idler, mod, out):
    eski, yeni = yon(mod)
    Y = json.loads(Path(out, "YEDEK.json").read_text(encoding="utf-8"))
    if list(Y) != idler:
        dur("yedek bu kapsamin yedegi degil")
    L = ilanlar_oku(api, idler)
    f = {i: x for i in idler if (x := fark(Y[i]["ilan"], L[i]))}
    if f:
        dur(f"yedekten sonra degisen ilan: {f}")
    d = {i: durum(L[i], Y[i]["ozellikler"], eski, yeni) for i in idler}
    isler = [i for i in idler if d[i] == "yaz"]
    gerek = 4 * len(isler) + 20 + E.KOTA_SINIRI                   # 20: yeniden deneme payi
    if api.remaining is None or int(api.remaining) < gerek:
        dur(f"kalan kota {api.remaining} < {gerek}")
    ad = {"yaz": "YAZILMADI", "tamam": "ZATEN_TAMAM", "atla": "YAYINDA_DEGIL", "yabanci": "HOLIDAY_BASKA"}
    rapor = {i: dict(cift=ILANLAR[i]["cift"], yeni=yeni[1], sonuc=ad[d[i]]) for i in idler}
    kaydet(out, "RAPOR.json", rapor)
    kotu = len(idler) == 1 and d[idler[0]] not in ("yaz", "tamam")          # tek ilan istendi ama yazilamiyor
    for i in isler:
        try:
            s, a = tek_yaz(api, shop, i, L[i], Y[i]["ozellikler"], yeni)
        except (SystemExit, requests.RequestException, ValueError) as x:   # yazimdan onceki okuma hatasi
            s, a = "DURDU", str(x)[:300]
        rapor[i].update(sonuc=s, ayrinti=a)
        kaydet(out, "RAPOR.json", rapor)
        E.log(f"{i} {ILANLAR[i]['cift']}: {s}{' | ' + str(a) if a else ''}")
        if s != "PASS":
            kotu = True
            break
    n = [r["sonuc"] for r in rapor.values()]
    E.log(f"{mod.upper()} {'FAIL' if kotu else 'PASS'} | " + ", ".join(f"{k} {n.count(k)}" for k in sorted(set(n))) + f" | istek {api.calls} | kota {api.remaining}")
    return 1 if kotu else 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mod", required=True, choices=["oku", "yaz", "geri"])
    ap.add_argument("--kapsam", required=True, choices=["deneme", "kalan", "tek"])
    ap.add_argument("--ilan", default="")
    ap.add_argument("--deneme-rapor", default="", help="yaz, kalan ve tek: denemenin RAPOR.json dosyasi")
    ap.add_argument("--yon", choices=["yaz", "geri"], default="yaz", help="oku icin: hangi yazimin yedegi")
    ap.add_argument("--out", required=True)
    ap.add_argument("--confirm", default="")
    a = ap.parse_args(argv)
    if a.mod in ONAY and a.confirm != ONAY[a.mod]:
        dur(f"yazim icin --confirm {ONAY[a.mod]}")
    if a.mod == "yaz" and bugun() < PLAN["ilk_gun"]:
        dur(f"yazim {PLAN['ilk_gun']} gununden once yok")
    idler = kapsam(a.kapsam, a.ilan, a.yon if a.mod == "oku" else a.mod)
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
    if a.mod == "yaz" and a.kapsam != "deneme":
        deneme_kapisi(api, shop, a.deneme_rapor)
    return yaz(api, shop, idler, a.mod, a.out)


if __name__ == "__main__":
    sys.exit(main())
