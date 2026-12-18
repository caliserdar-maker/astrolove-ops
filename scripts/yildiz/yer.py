#!/usr/bin/env python3
"""Yildiz haritasi: yer adi -> koordinat + saat dilimi (OFFLINE), yerel saat -> UTC (18 Ara 2026, U2 pilot).

Kaynak: GeoNames cities15000.zip + admin1CodesASCII.txt + countryInfo.txt (CC BY 4.0, ticari kullanim serbest,
atif: "GeoNames, geonames.org"). Ag cagrisi YOK. Saat dilimi GeoNames satirinin timezone sutunundan
(ayri tz-sinir verisi gerekmez). Yerel saat -> UTC: zoneinfo (Windows'ta tzdata paketi).

Eslesme kurali (fail-closed):
  "Sehir[, Eyalet/Bolge][, Ulke]" -> ONCE name/asciiname esit; hic yoksa alternatenames (buyuk-kucuk harf ve aksan duyarsiz).
  (#194 inceleme K1: alternatif adla daha kalabalik sehir seciliyordu: "Elizabethtown, KY" -> Hopkinsville.)
  Eyalet (admin1 kodu ya da adi) ve ulke (ISO2, ISO3 ya da ad) verilirse SIKI suzer (eslesmeyen eyalet = aday yok).
  Birden cok aday kalirsa en kalabalik secilir; ikinci aday nufusun %10'undan buyukse ve farkli
  ulke/eyaletteyse BELIRSIZ=True doner (siparis akisinda Merkez onizlemede dogrular).
  aday_sayisi = GeoNames kimligiyle aday sayisi (ayni saat dilimi + <= 30 km tek sayilir); siparis girdi kapisi > 1 ise BELIRSIZ.
  Iki parcali "Sehir, XX"te XX hem ulke hem eyalet kodu olabilir ("Los Angeles, CA"): iki okumanin adaylari birlikte tutulur.
Kullanim (modul): bul("New York, NY, USA") -> dict(lat, lon, tz, ad, ulke, admin1, nufus, belirsiz, eslesme, aday_sayisi, adaylar)
             utc_saat("2024-02-14", "21:00", "America/New_York") -> datetime (UTC)
CLI: yer.py "New York, NY, USA" [--tarih 2024-02-14 --saat 21:00]
"""
import argparse
import csv
import io
import json
import os
import sys
import unicodedata
import zipfile
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path
from zoneinfo import ZoneInfo

VERI = Path(os.environ.get("YILDIZ_VERI") or (Path(__file__).resolve().parents[2] / "data" / "yildiz"))

# Sik yazilan ulke adlari (countryInfo'da olmayan takma adlar)
ULKE_TAKMA = {"USA": "US", "U.S.A.": "US", "U.S.": "US", "UNITED STATES OF AMERICA": "US", "AMERICA": "US",
              "UK": "GB", "U.K.": "GB", "ENGLAND": "GB", "SCOTLAND": "GB", "WALES": "GB", "GREAT BRITAIN": "GB",
              "NORTHERN IRELAND": "GB", "TURKIYE": "TR", "HOLLAND": "NL", "SOUTH KOREA": "KR", "KOREA": "KR",
              "RUSSIA": "RU", "UAE": "AE"}


def norm(s):
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode()
    return " ".join(s.upper().replace(".", "").replace("-", " ").split())


@lru_cache(maxsize=1)
def ulkeler():
    m = {}
    for line in (VERI / "countryInfo.txt").read_text(encoding="utf-8").splitlines():
        if not line or line.startswith("#"):
            continue
        f = line.split("\t")
        iso2, iso3, ad = f[0], f[1], f[4]
        for k in (iso2, iso3, ad):
            m[norm(k)] = iso2
    for k, v in ULKE_TAKMA.items():
        m[norm(k)] = v
    return m


@lru_cache(maxsize=1)
def admin1():
    """(ulke, norm(ad ya da kod)) -> admin1 kodu"""
    m = {}
    for line in (VERI / "admin1CodesASCII.txt").read_text(encoding="utf-8").splitlines():
        f = line.split("\t")
        if len(f) < 3:
            continue
        ulke, kod = f[0].split(".", 1)
        for k in (kod, f[1], f[2]):
            m[(ulke, norm(k))] = kod
    return m


@lru_cache(maxsize=1)
def sehirler():
    """-> (gercek, alternatif): norm(ad) -> [satir,...]. gercek = name / asciiname; alternatif = yalniz alternatenames (gercek adla
    ayni olanlar haric)."""
    gercek, alt = {}, {}
    with zipfile.ZipFile(VERI / "cities15000.zip") as z:
        ham = z.read("cities15000.txt").decode("utf-8")
    for f in csv.reader(io.StringIO(ham), delimiter="	", quoting=csv.QUOTE_NONE):
        kayit = dict(id=f[0], ad=f[1], lat=float(f[4]), lon=float(f[5]), ulke=f[8], admin1=f[10],
                     nufus=int(f[14] or 0), tz=f[17])
        ger = {norm(f[1]), norm(f[2])} - {""}
        for a in ger:
            gercek.setdefault(a, []).append(kayit)
        for a in {norm(a) for a in f[3].split(",") if a} - ger - {""}:
            alt.setdefault(a, []).append(kayit)
    return gercek, alt


def mesafe_km(a, b):
    import math
    p1, p2 = math.radians(a["lat"]), math.radians(b["lat"])
    dl = math.radians(b["lon"] - a["lon"])
    c = math.sin(p1) * math.sin(p2) + math.cos(p1) * math.cos(p2) * math.cos(dl)
    return 6371.0 * math.acos(max(-1.0, min(1.0, c)))


KUME_KM = 30.0       # ayni saat diliminde ve secilenden <= 30 km uzaktaki aday ayni yer sayilir (NYC: New York City + Manhattan 7 km);
                     # gokyuzu farki ~0,3 derece alti. Uzak / baska saat dilimindeki her aday ayri yer.


def okumalar(parca):
    """virgulle ayrilmis parcalar -> [(ulke ISO2 | None, norm eyalet | None), ...] (birden cok okuma olabilir)."""
    kalan = parca[1:]
    if not kalan:
        return [(None, None)]
    if len(kalan) == 1:
        x = norm(kalan[0])
        o = [(None, x)]                                   # "Los Angeles, CA": eyalet okumasi
        if x in ulkeler():
            o.insert(0, (ulkeler()[x], None))             # "Paris, France" / "Toronto, CA": ulke okumasi
        return o
    son = norm(kalan[-1])
    if son not in ulkeler():
        return []                                         # 3+ parcada son parca ulke olmali; degilse bulunamadi (tahmin yok)
    return [(ulkeler()[son], norm(kalan[0]))]


def _suz(kayitlar, ulke, eyalet):
    return [a for a in kayitlar if (ulke is None or a["ulke"] == ulke)
            and (eyalet is None or admin1().get((a["ulke"], eyalet)) == a["admin1"])]


def bul(metin):
    """Once GERCEK ad (name / asciiname) eslesmesi; yalniz hic gercek ad adayi yoksa alternatif ada duser ("NYC").
    -> dict(secilen kayit, eslesme 'ad' | 'alternatif', aday_sayisi (GeoNames kimligiyle; ayni saat dilimi + <= KUME_KM tek sayilir),
    belirsiz (eski %10 kurali), adaylar)."""
    parca = [p.strip() for p in metin.split(",") if p.strip()]
    if not parca:
        raise ValueError("yer bos")
    sehir = norm(parca[0])
    gercek, alt = sehirler()
    aday, eslesme = [], None
    for ad_tur, idx in (("ad", gercek), ("alternatif", alt)):
        gorulen = set()
        for ulke, eyalet in okumalar(parca):
            for a in _suz(idx.get(sehir, []), ulke, eyalet):
                if a["id"] not in gorulen:
                    gorulen.add(a["id"])
                    aday.append(a)
        if aday:
            eslesme = ad_tur
            break
    if not aday:
        raise LookupError(f"yer bulunamadi: {metin!r}")
    aday.sort(key=lambda a: -a["nufus"])
    sec = aday[0]
    belirsiz = any(a["nufus"] > 0.1 * max(sec["nufus"], 1) and (a["ulke"], a["admin1"]) != (sec["ulke"], sec["admin1"])
                   for a in aday[1:])
    ayri = [a for a in aday[1:] if not (a["tz"] == sec["tz"] and mesafe_km(a, sec) <= KUME_KM)]
    n = 1 + len(ayri)
    return dict(sec, eslesme=eslesme, aday_sayisi=n, belirsiz=belirsiz,
                adaylar=[(a["ad"], a["ulke"], a["admin1"], a["nufus"]) for a in aday[:5]])


def utc_saat(tarih, saat, tz):
    yerel = datetime.strptime(f"{tarih} {saat}", "%Y-%m-%d %H:%M").replace(tzinfo=ZoneInfo(tz))
    return yerel.astimezone(timezone.utc)


def koordinat_metni(lat, lon, hane=4):
    return f"{abs(lat):.{hane}f}° {'N' if lat >= 0 else 'S'}  ·  {abs(lon):.{hane}f}° {'E' if lon >= 0 else 'W'}"


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("yer")
    ap.add_argument("--tarih")
    ap.add_argument("--saat", default="21:00")
    a = ap.parse_args()
    r = bul(a.yer)
    if a.tarih:
        r["utc"] = utc_saat(a.tarih, a.saat, r["tz"]).isoformat()
    r["koordinat"] = koordinat_metni(r["lat"], r["lon"])
    print(json.dumps(r, ensure_ascii=False, indent=1))
