#!/usr/bin/env python3
"""
DIJITAL ILANLAR: "Materials = Paper" kategori niteligini kaldirma (Serdar onayi 7 Ara 2026; Merkez KARARLAR_20261206_174).

Arka plan: 77 dijital ilanin 77'sinde kategori niteligi Materials = "Paper" seciliydi (ilan duzenleyici, 7 Ara salt okuma).
Bu, API'deki `materials` metin alani DEGIL; taxonomy property (getListingProperties). 55 ilan 7 Ara'da duzenleyicide
temizlendi; Etsy erisimi kisitlayinca DURULDU. Kalan 22 ilan bu betikle, deleteListingProperty ile temizlenir.

Modlar:
  --oku          SALT OKUMA: 22 ilanin properties + ilan alanlari (yazim yok).
  --yaz          Her ilan: GET ilan + GET properties -> Materials niteligi TAM OLARAK ["Paper"] ise DELETE property ->
                 geri okuma (properties + ilan) -> once/sonra karsilastirma. Ilk FARK / HATA'da DUR.
  --en-fazla N   yalniz ilk N ilan (pilot icin 1).

Kilitler (test_dijital_materials.py):
  - Yazma izin listesi: yalniz DELETE /shops/<shop>/listings/<lid>/properties/<pid>; lid HEDEF_22 icinde ve pid bu kosuda
    o ilanda Materials=["Paper"] olarak okunan property_id. Baska her yazma YASAK (SystemExit).
  - Materials degerleri ["Paper"] disinda bir sey ise (ek malzeme, bos) yazim yok, satir ATLA.
  - Kota: ilan basina kalan >= tahmin (5) + 10; etsy_common sert taban 10.
Cikti yalniz ilan meta verisi (musteri verisi yok).
"""
import argparse
import csv
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from etsy_common import Etsy, TokenStore, mask, log, KOTA_SINIRI  # noqa: E402

HEDEF_22 = (
    "4633970241", "4633970477", "4633975880", "4633976090", "4633976310", "4633971443", "4633971657", "4633971887",
    "4633972215", "4633972427", "4633977846", "4633972925", "4633978400", "4633973501", "4633979060", "4633979368",
    "4633974531", "4633980028", "4633980396", "4633980742", "4633975933", "4633976209",
)
MATERIAL_ADLARI = {"materials", "material", "primary material"}
ISTEK_TAHMINI = 5          # GET ilan + GET properties + DELETE + GET properties + GET ilan
# Once/sonra ayni kalmasi gereken ilan alanlari (deger varsa karsilastirilir)
DUR_DURUMLARI = ("FARK", "BEKLENMEYEN_TEMIZ", "ATLA_BEKLENMEYEN_DEGER")
KARSILASTIR = ("title", "description", "tags", "price", "quantity", "state", "when_made", "who_made", "is_supply",
               "listing_type", "type", "taxonomy_id", "shop_section_id", "materials", "is_personalizable",
               "personalization_is_required", "should_auto_renew", "is_digital", "shipping_profile_id", "return_policy_id",
               "production_partners", "style", "item_weight", "item_length")


class Kilitli(Etsy):
    """Yalniz izinli (lid, pid) icin DELETE properties; diger her yazma YASAK."""
    izinli = frozenset()       # {(lid, pid)}; her ilan icin okumadan sonra tek tek eklenir

    def _call(self, method, path, params=None, data=None, ok404=False, json_body=None, tek=False):
        m = str(method).upper()
        if m not in ("GET", "HEAD", "OPTIONS"):
            mm = re.fullmatch(r"/shops/\d+/listings/(\d+)/properties/(\d+)", str(path))
            if not (m == "DELETE" and mm and mm.group(1) in HEDEF_22 and (mm.group(1), mm.group(2)) in self.izinli):
                raise SystemExit(f"YASAK yazma: {m} {path}")
        return super()._call(method, path, params=params, data=data, ok404=ok404, json_body=json_body, tek=tek)

    def post_file(self, path, *a, **kw):
        raise SystemExit(f"YASAK yazma: post_file {path}")


def kota_kapisi(api, tahmin=ISTEK_TAHMINI):
    if api.remaining is None:
        raise SystemExit("DUR: kota kapisi: kalan kota bilinmiyor; ilan baslamadi")
    if int(api.remaining) < int(tahmin) + KOTA_SINIRI:
        raise SystemExit(f"DUR: kota kapisi: kalan {api.remaining} < {tahmin} + {KOTA_SINIRI}; ilan baslamadi")


def materials_bul(props):
    """-> (property_id, degerler) ya da (None, None).
    Nitelik adi olculmedi (ETSY OKUMA YOLU OLCUMU: once --oku kosusu): ad MATERIAL_ADLARI disinda olup degerlerinde "Paper"
    gecen bir nitelik varsa ya da birden fazla Materials niteligi varsa DUR (belirsiz; 'zaten temiz' denmez)."""
    bul = [p for p in props if str(p.get("property_name") or "").strip().lower() in MATERIAL_ADLARI]
    if len(bul) > 1:
        raise SystemExit(f"DUR: birden fazla Materials niteligi: {[p.get('property_id') for p in bul]}")
    baska_paper = [p for p in props if p not in bul and any(str(v).strip().lower() == "paper" for v in (p.get("values") or []))]
    if baska_paper:
        raise SystemExit(f"DUR: 'Paper' degeri Materials disi adli nitelikte: "
                         f"{[(p.get('property_id'), p.get('property_name')) for p in baska_paper]}")
    if not bul:
        return None, None
    p = bul[0]
    return str(p.get("property_id")), [str(v) for v in (p.get("values") or [])]


def ozet_ilan(L):
    return {k: L.get(k) for k in KARSILASTIR if k in L}


def ozet_props(props):
    return sorted((str(p.get("property_id")), str(p.get("scale_id")), tuple(str(v) for v in (p.get("value_ids") or [])),
                   tuple(str(v) for v in (p.get("values") or []))) for p in props)


def ilan_oku(api, shop, lid):
    L = api.get(f"/listings/{lid}") or {}
    props = (api.get(f"/shops/{shop}/listings/{lid}/properties") or {}).get("results") or []
    return L, props


def yedek_yaz(out, lid, L, props):
    """Yazimdan ONCE ham ilan + properties (value_ids, scale_id dahil) yedegi (CLAUDE.md ETSY TOPLU YAZIM 1). Yazilamazsa DUR."""
    if not out:
        raise SystemExit("DUR: yedek klasoru yok")
    d = Path(out) / "yedek"
    d.mkdir(parents=True, exist_ok=True)
    (d / f"{lid}.json").write_text(json.dumps(dict(listing=L, properties=props), ensure_ascii=False, indent=1), encoding="utf-8")


def isle(api, shop, lid, yaz, out=None):
    satir = dict(listing_id=lid, once_materials="", sonra_materials="", diger_alanlar="", durum="")
    kota_kapisi(api)
    L, props = ilan_oku(api, shop, lid)
    yedek_yaz(out, lid, L, props)
    pid, deger = materials_bul(props)
    satir["once_materials"] = "|".join(deger or []) or "(yok)"
    if pid is None:
        # 22 ilanin hepsinde Paper vardi (7 Ara olcumu): ZATEN_TEMIZ yalniz pilot ilaninda (onceki pilot kosusu) beklenir
        satir.update(sonra_materials="(yok)", diger_alanlar="dokunulmadi",
                     durum="ZATEN_TEMIZ" if (yaz and lid == HEDEF_22[0]) else "BEKLENMEYEN_TEMIZ")
        return satir
    if deger != ["Paper"]:
        satir.update(sonra_materials=satir["once_materials"], diger_alanlar="dokunulmadi", durum="ATLA_BEKLENMEYEN_DEGER")
        return satir
    if not yaz:
        satir.update(sonra_materials="Paper", diger_alanlar="dokunulmadi", durum="OKUNDU_YAZILACAK")
        return satir
    api.izinli = frozenset(set(api.izinli) | {(lid, pid)})
    try:
        api.delete(f"/shops/{shop}/listings/{lid}/properties/{pid}", ok404=True)
    finally:
        api.izinli = frozenset(set(api.izinli) - {(lid, pid)})
    try:
        L2, props2 = ilan_oku(api, shop, lid)
    except SystemExit as e:
        satir.update(sonra_materials="?", diger_alanlar=f"geri okuma hatasi: {str(e)[:150]}", durum="FARK")
        return satir
    pid2, deger2 = materials_bul(props2)
    beklenen = [x for x in ozet_props(props) if x[0] != pid]
    fark_ilan = {k: (ozet_ilan(L).get(k), ozet_ilan(L2).get(k)) for k in set(ozet_ilan(L)) | set(ozet_ilan(L2))
                 if ozet_ilan(L).get(k) != ozet_ilan(L2).get(k)}
    ok = pid2 is None and ozet_props(props2) == beklenen and not fark_ilan
    satir.update(sonra_materials="|".join(deger2 or []) or "(bos)",
                 diger_alanlar="ayni" if (ozet_props(props2) == beklenen and not fark_ilan)
                 else json.dumps(dict(ilan=fark_ilan, props_sonra=ozet_props(props2), props_beklenen=beklenen), ensure_ascii=False),
                 durum="TAMAM" if ok else "FARK")
    return satir


def calistir(api, shop, yaz, en_fazla=None, out=None):
    if en_fazla is not None and en_fazla < 1:
        raise SystemExit("DUR: en_fazla en az 1")
    hedef = list(HEDEF_22)[: en_fazla or None]
    api.get(f"/shops/{shop}")              # kalan kota ilk yanittan ogrenilir
    satirlar = []
    try:
        for lid in hedef:
            s = isle(api, shop, lid, yaz, out)
            satirlar.append(s)
            log(f"{lid} {s['durum']} once={s['once_materials']} sonra={s['sonra_materials']} diger={s['diger_alanlar'][:200]}")
            if s["durum"] in DUR_DURUMLARI:
                log(f"DUR: {s['durum']}")
                break
    finally:
        if out:
            Path(out).mkdir(parents=True, exist_ok=True)
            with open(Path(out) / "SONUC.csv", "w", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, fieldnames=list(satirlar[0].keys()) if satirlar else ["listing_id"])
                w.writeheader()
                w.writerows(satirlar)
            ozet = {}
            for s in satirlar:
                ozet[s["durum"]] = ozet.get(s["durum"], 0) + 1
            (Path(out) / "ozet.json").write_text(json.dumps(dict(mod="yaz" if yaz else "oku", hedef=len(hedef), ozet=ozet,
                                                                  kalan_kota=api.remaining), ensure_ascii=False, indent=1), encoding="utf-8")
            log(f"OZET {ozet} kalan_kota={api.remaining}")
    return satirlar


def basarili(satirlar, yaz, en_fazla=None):
    """oku: hedeflenen her ilan OKUNDU_YAZILACAK. yaz: hedeflenen her ilan TAMAM (pilot ilani ZATEN_TEMIZ olabilir)."""
    beklenen = len(HEDEF_22[: en_fazla or None])
    if len(satirlar) != beklenen:
        return False
    if not yaz:
        return all(s["durum"] == "OKUNDU_YAZILACAK" for s in satirlar)
    return all(s["durum"] in ("TAMAM", "ZATEN_TEMIZ") for s in satirlar)


def en_az_bir(x):
    v = int(x)
    if v < 1:
        raise argparse.ArgumentTypeError("en az 1")
    return v


def main():
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--oku", action="store_true")
    g.add_argument("--yaz", action="store_true")
    ap.add_argument("--en-fazla", type=en_az_bir)
    ap.add_argument("--out", default="_out")
    a = ap.parse_args()
    if a.yaz and os.environ.get("DIJITAL_MATERIALS_ONAY") != "DIJITAL_MATERIALS_YAZ":
        raise SystemExit("DUR: yazim onayi yok (DIJITAL_MATERIALS_ONAY)")
    k, s = os.environ.get("ETSY_API_KEY", ""), os.environ.get("ETSY_SHARED_SECRET", "")
    mask(k); mask(s)
    store = TokenStore(os.environ["TOKEN_FILE"], k, s)
    if store.needs_refresh():
        store.refresh()
    api = Kilitli(store)
    satirlar = calistir(api, os.environ["ETSY_SHOP_ID"], a.yaz, a.en_fazla, a.out)
    if not basarili(satirlar, a.yaz, a.en_fazla):
        sys.exit(1)


if __name__ == "__main__":
    main()
