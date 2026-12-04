#!/usr/bin/env python3
"""Ilan-hat bagi verisi (4 Ara 2026, Siparis-Hatti-Tamamlama E; KARARLAR_20261204_171): envanter-oku mod=hat ciktisi ENVANTER.csv
(salt okuma, musteri verisi YOK: ilan secenekleri ve kisisellestirme alan adlari) -> data/pod/etsy_varyasyon_adlari.json.
Aile basina AYNEN (harf, bosluk, buyuk/kucuk) Format / Color / Size degerleri, ham ozellik adlari, kisisellestirme alan adlari,
(Format, Color, Size) uclusu; poster icin cift basina alan adlari (pod78_ids.csv: listing_id -> cift). Ilan no ve SKU yazilmaz.
Kapilar (cikis 1, dosya yazilmaz): girdi adi ENVANTER.csv degil (yarim kosu ENVANTER_YARIM.csv yazar), ayni kosunun ENVANTER_OZET.json'u
tam=true degil ya da satir / ilan sayisi CSV ile tutmuyor (inceleme E ORTA 5: kesik dosya), satir yok, sutun eksik,
poster ilan sayisi pod78_ids.csv'den farkli, poster ilani pod78_ids.csv'de yok, poster Format / Color / Size / alan / uclu bos.
Kullanim: varyasyon_adlari_kur.py ENVANTER.csv ENVANTER_OZET.json KAYNAK_NOTU [CIKTI_JSON]"""
import csv
import json
import re
import sys
from pathlib import Path

KOK = Path(__file__).resolve().parents[2]
CIKTI = KOK / "data" / "pod" / "etsy_varyasyon_adlari.json"
ILANLAR = KOK / "data" / "pod" / "pod78_ids.csv"
OZELLIK = ("Format", "Color", "Size")
SUTUN = ("aile", "listing_id", "Format", "Color", "Size", "ozellik_ham", "kisisel_alanlar", "urun_acik")
HAM_AD = re.compile(r"(?:^| ; )([^;\[]+)\[\d+\]=")


class Hata(Exception):
    pass


def ilan_ciftleri():
    return {r["listing_id"].strip(): r["cift"].strip().upper() for r in csv.DictReader(open(ILANLAR, encoding="utf-8"))}


def kur(satirlar, kaynak, ilanlar):
    if not satirlar:
        raise Hata("ENVANTER bos")
    eksik = [s for s in SUTUN if s not in satirlar[0]]
    if eksik:
        raise Hata(f"sutun eksik {eksik}")
    v = dict(kaynak=kaynak, aileler={})
    cift_alan = {}
    for r in satirlar:
        if str(r.get("urun_acik")) == "False":                  # kapali urun (alicinin secemedigi) hatta gelmez
            continue
        a = v["aileler"].setdefault(r["aile"], {**{o: set() for o in OZELLIK}, "ozellik_adlari": set(), "kisisel_alanlar": set(),
                                                 "uclu": set(), "ilan": set()})
        for o in OZELLIK:
            if r.get(o):
                a[o].add(r[o])
        a["ozellik_adlari"] |= set(HAM_AD.findall(r.get("ozellik_ham") or ""))
        alanlar = {x.strip() for x in (r.get("kisisel_alanlar") or "").split(" | ") if x.strip()}
        a["kisisel_alanlar"] |= alanlar
        a["uclu"].add((r.get("Format", ""), r.get("Color", ""), r.get("Size", "")))
        a["ilan"].add(r["listing_id"])
        if r["aile"] == "poster":
            c = ilanlar.get(r["listing_id"].strip())
            if c is None:
                raise Hata("poster ilani pod78_ids.csv'de yok")
            cift_alan.setdefault(c, set()).update(alanlar)
    p = v["aileler"].get("poster")
    if not p:
        raise Hata("poster ailesi yok")
    if len(p["ilan"]) != len(ilanlar) or len(cift_alan) != len(set(ilanlar.values())):
        raise Hata(f"poster ilan sayisi {len(p['ilan'])} / cift {len(cift_alan)}; pod78_ids.csv {len(ilanlar)}")
    for ad, a in v["aileler"].items():
        a["ilan_sayisi"] = len(a.pop("ilan"))
        for k in (*OZELLIK, "ozellik_adlari", "kisisel_alanlar"):
            a[k] = sorted(a[k])
        a["uclu"] = sorted(list(x) for x in a["uclu"])
    p["cift_alanlar"] = {c: sorted(x) for c, x in sorted(cift_alan.items())}
    bos = [k for k in (*OZELLIK, "ozellik_adlari", "kisisel_alanlar", "uclu") if not p[k]]
    if bos:
        raise Hata(f"poster bos liste {bos}")
    return v


def ozet_kapisi(oz, satirlar):
    if oz.get("tam") is not True:
        raise Hata("ENVANTER_OZET tam degil")
    ilan = len({r.get("listing_id") for r in satirlar})
    if oz.get("satir") != len(satirlar) or oz.get("ilan") != ilan:
        raise Hata(f"ENVANTER_OZET satir / ilan {oz.get('satir')} / {oz.get('ilan')}, CSV {len(satirlar)} / {ilan}")


def main(a):
    yol, ozet, kaynak = Path(a[0]), Path(a[1]), a[2]
    cikti = Path(a[3]) if len(a) > 3 else CIKTI
    try:
        if yol.name != "ENVANTER.csv":
            raise Hata(f"girdi adi {yol.name} (tam kosu ENVANTER.csv yazar; yarim kosu ENVANTER_YARIM.csv)")
        satirlar = list(csv.DictReader(open(yol, encoding="utf-8")))
        ozet_kapisi(json.loads(ozet.read_text(encoding="utf-8")), satirlar)
        v = kur(satirlar, kaynak, ilan_ciftleri())
    except Hata as e:
        print(f"varyasyon_adlari_kur: DUR {e}", file=sys.stderr)
        return 1
    cikti.write_text(json.dumps(v, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print("aileler: " + ", ".join(f"{k}={x['ilan_sayisi']}" for k, x in sorted(v["aileler"].items())))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
