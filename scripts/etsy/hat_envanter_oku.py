#!/usr/bin/env python3
"""SALT OKUMA (Etsy'ye yazma YOK, receipt OKUNMAZ): tum AKTIF ilanlarin secenek envanteri + kisisellestirme alan adlari (4 Ara 2026,
Siparis-Hatti-Tamamlama B; Serdar onayi KARARLAR_20261204_171). Amac: siparis hattinin Etsy'deki canli Format / Color / Size ve
kisisellestirme alan adlarini AYNEN (harf, bosluk, buyuk/kucuk) karsilayip karsilamadigini olcmek.
Istekler: GET /shops/{shop}/listings?state=active (100'luk sayfa); ilan basina GET /listings/{id}/inventory + GET /listings/{id}/personalization.
Kota: ilan basina api.kota_kapisi (Etsy._call sert tabani her istekten once, KOTA_SINIRI 10). En cok PARTI (50) ilanlik partiler; her parti
sonunda CSV yeniden yazilir (yarim kalan kosuda bitmis partiler Drive'a gider). Log'a TABLO BASILMAZ: yalniz parti satiri + sayilar.
Cikti: <out>/ENVANTER.csv (satir = urun / SKU), <out>/ENVANTER_OZET.json (aile sayilari, ozellik ve alan adi kumeleri).
Musteri verisi yok (ilan verisi). Aile: data/pod/pod78_ids.csv -> poster, yd78_ids.csv -> yd, SKU oneki, son care baslik anahtar kelimesi.
Kullanim: hat_envanter_oku.py --out OUT [--parti 50]"""
import argparse
import csv
import json
import os
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from etsy_common import Etsy, TokenStore, mask  # noqa: E402

KOK = pathlib.Path(__file__).resolve().parents[2]
PARTI = 50
SUTUN = ["aile", "aile_kaynak", "listing_id", "sku", "Format", "Color", "Size", "ozellik_ham", "diger_ozellikler", "kisisel_alanlar",
         "kisisel_ayrinti", "kisisel_uyari", "is_personalizable", "personalization_is_required", "urun_acik"]
# Inceleme 4 Ara YUKSEK 1.1: renk ozelligi Etsy'de property 200 "Primary color" (fiyat_sku_denetim.py:65) ya da ozel "Color" olabilir; hangisi
# oldugu OLCULMEDI. Sutun eslemesi ad VE property_id ile; ham ad + id her satirda ozellik_ham'da AYNEN (receipt'teki formatted_name ile
# iliskisi bu olcumun disinda: varsayim raporda).
ESLE = dict(Format=dict(ad={"Format"}, pid=set()), Color=dict(ad={"Color", "Primary color"}, pid={200}), Size=dict(ad={"Size"}, pid=set()))
SKU_ONEK = (("KUPA", "kupa"), ("BY-", "by"), ("BY_", "by"), ("ORN", "ornament"), ("YD", "yd"), ("POD", "poster"))
BASLIK = (("ornament", "ornament"), ("mug", "kupa"), ("1st anniversary", "yd"), ("first anniversary", "yd"), ("paper anniversary", "by"),
          ("our first year", "by"), ("poster", "poster"), ("print", "poster"))


def ids_oku(ad):
    p = KOK / "data" / "pod" / ad
    return {r["listing_id"].strip() for r in csv.DictReader(open(p, encoding="utf-8"))} if p.exists() else set()


def aile_bul(lid, skular, baslik, poster, yd):
    if str(lid) in poster:
        return "poster", "pod78_ids.csv"
    if str(lid) in yd:
        return "yd", "yd78_ids.csv"
    for s in skular:
        for on, a in SKU_ONEK:
            if str(s or "").upper().startswith(on):
                return a, f"sku:{on}"
    b = str(baslik or "").lower()
    for k, a in BASLIK:
        if k in b:
            return a, f"baslik:{k}"
    return "diger", "bilinmiyor"


def soru_ozet(q):
    """Kisisellestirme sorusu -> (alan adi AYNEN, ayrinti). Musteri verisi degil (ilan ayari)."""
    ad = q.get("question_text")
    ayr = dict(tip=q.get("question_type"), zorunlu=bool(q.get("required")), azami=q.get("max_allowed_characters"),
               secenek=[o.get("label") for o in (q.get("options") or [])])
    return ad, ayr


def urun_satirlari(lid, aile, kaynak, ilan, inv, sorular):
    alanlar = [soru_ozet(q) for q in sorular]
    uyari = "kisisellestirme acik, soru listesi bos" if ilan.get("is_personalizable") and not alanlar else ""   # inceleme 1.5
    ad_s = " | ".join(str(a) for a, _ in alanlar)
    ayr_s = json.dumps([dict(ad=a, **y) for a, y in alanlar], ensure_ascii=False)
    satir = []
    for p in inv.get("products") or []:
        oz, ham, sut = {}, [], {k: "" for k in ESLE}
        for v in p.get("property_values") or []:
            ad, pid, deg = str(v.get("property_name")), v.get("property_id"), "/".join(str(x) for x in (v.get("values") or []))
            ham.append(f"{ad}[{pid}]={deg}")
            hedef = next((k for k, e in ESLE.items() if ad in e["ad"] or pid in e["pid"]), None)
            if hedef and not sut[hedef]:
                sut[hedef] = deg
            else:
                oz[ad] = deg
        acik = any(o.get("is_enabled") for o in (p.get("offerings") or []))
        satir.append(dict(aile=aile, aile_kaynak=kaynak, listing_id=lid, sku=p.get("sku") or "", **sut, ozellik_ham=" ; ".join(ham),
                          diger_ozellikler=" ; ".join(f"{k}={v}" for k, v in sorted(oz.items())), kisisel_alanlar=ad_s, kisisel_ayrinti=ayr_s,
                          kisisel_uyari=uyari,
                          is_personalizable=ilan.get("is_personalizable"), personalization_is_required=ilan.get("personalization_is_required"),
                          urun_acik=acik))
    if not satir:                                                   # varyasyonsuz ilan: tek satir
        satir.append(dict(aile=aile, aile_kaynak=kaynak, listing_id=lid, sku="", Format="", Color="", Size="", ozellik_ham="", diger_ozellikler="",
                          kisisel_alanlar=ad_s, kisisel_ayrinti=ayr_s, kisisel_uyari=uyari, is_personalizable=ilan.get("is_personalizable"),
                          personalization_is_required=ilan.get("personalization_is_required"), urun_acik=""))
    return satir


def aktif_ilanlar(api, shop):
    ilanlar, ofs = [], 0
    while True:
        d = api.get(f"/shops/{shop}/listings", params={"state": "active", "limit": 100, "offset": ofs}) or {}
        if not isinstance(d.get("count"), int):                        # inceleme 1.2: count yoksa kapi acik kalmasin
            raise SystemExit("DUR: aktif ilan yanitinda count yok")
        r = d.get("results") or []
        ilanlar += r
        ofs += len(r)
        if not r or ofs >= d["count"]:
            break
    tekil = {str(x.get("listing_id")) for x in ilanlar}
    if len(ilanlar) != d["count"] or len(tekil) != d["count"]:
        raise SystemExit(f"DUR: aktif ilan sayisi tutmuyor ({len(ilanlar)} / tekil {len(tekil)} != {d['count']})")
    if any(str(x.get("state")) != "active" for x in ilanlar):
        raise SystemExit("DUR: aktif disi ilan dondu")
    return ilanlar


def yaz(out, satirlar, ad="ENVANTER_YARIM.csv"):
    """Inceleme 1.3: parti sonunda YARIM ad; yalniz tum partiler bitince ENVANTER.csv (yarim kosu tam veriyi ezmez)."""
    with open(out / ad, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=SUTUN)
        w.writeheader()
        w.writerows(satirlar)


def oku(api, shop, out, parti=PARTI):
    out = pathlib.Path(out); out.mkdir(parents=True, exist_ok=True)
    poster, yd = ids_oku("pod78_ids.csv"), ids_oku("yd78_ids.csv")
    ilanlar = aktif_ilanlar(api, shop)
    satirlar, bitti = [], 0
    partiler = [ilanlar[i:i + parti] for i in range(0, len(ilanlar), parti)]
    for pi, P in enumerate(partiler, 1):
        for x in P:
            lid = x.get("listing_id")
            api.kota_kapisi(f"ilan {lid}")
            inv = api.get(f"/listings/{lid}/inventory") or {}
            sorular = (api.get(f"/listings/{lid}/personalization", ok404=True) or {}).get("personalization_questions") or []
            skular = [p.get("sku") for p in inv.get("products") or []] + list(x.get("skus") or [])
            aile, kaynak = aile_bul(lid, skular, x.get("title"), poster, yd)
            satirlar += urun_satirlari(lid, aile, kaynak, x, inv, sorular)
            bitti += 1
        yaz(out, satirlar)
        print(f"parti {pi}/{len(partiler)}: ilan {bitti}/{len(ilanlar)} | satir {len(satirlar)} | istek {api.calls} | kota {api.remaining}",
              flush=True)
    yaz(out, satirlar, "ENVANTER.csv")
    (out / "ENVANTER_YARIM.csv").unlink(missing_ok=True)
    oz = dict(tam=True, ilan=len(ilanlar), satir=len(satirlar), aile={},
              ham_ozellik_adlari=sorted({p.split("=", 1)[0] for s in satirlar for p in s["ozellik_ham"].split(" ; ") if p}),
              diger_ozellik_adlari=sorted({p.split("=", 1)[0] for s in satirlar for p in s["diger_ozellikler"].split(" ; ") if p}),
              kisisel_uyari=sum(1 for s in satirlar if s["kisisel_uyari"]),
              poster_eksik_sutun=sum(1 for s in satirlar if s["aile"] == "poster" and not (s["Format"] and s["Color"] and s["Size"])),
              istek=api.calls, kota=api.remaining)
    for s in satirlar:
        a = oz["aile"].setdefault(s["aile"], dict(ilan=set(), satir=0))
        a["ilan"].add(s["listing_id"]); a["satir"] += 1
    oz["aile"] = {k: dict(ilan=len(v["ilan"]), satir=v["satir"]) for k, v in oz["aile"].items()}
    (out / "ENVANTER_OZET.json").write_text(json.dumps(oz, ensure_ascii=False, indent=1), encoding="utf-8")
    print("OZET aile " + ", ".join(f"{k}={v['ilan']} ilan/{v['satir']} satir" for k, v in sorted(oz["aile"].items())), flush=True)
    return oz


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    ap.add_argument("--parti", type=int, default=PARTI)
    a = ap.parse_args()
    if not 1 <= a.parti <= PARTI:
        raise SystemExit(f"DUR: parti 1..{PARTI}")
    k, s = os.environ.get("ETSY_API_KEY", ""), os.environ.get("ETSY_SHARED_SECRET", "")
    mask(k); mask(s)
    store = TokenStore(os.environ["TOKEN_FILE"], k, s)
    if store.needs_refresh():
        store.refresh()
    oku(Etsy(store), os.environ["ETSY_SHOP_ID"], a.out, a.parti)


if __name__ == "__main__":
    main()
