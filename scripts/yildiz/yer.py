#!/usr/bin/env python3
"""Yildiz haritasi: yer adi -> koordinat + saat dilimi (OFFLINE), yerel saat -> UTC (18 Ara 2026, U2 pilot).

Kaynak: GeoNames cities15000.zip + admin1CodesASCII.txt + countryInfo.txt (CC BY 4.0, ticari kullanim serbest,
atif: "GeoNames, geonames.org"). Ag cagrisi YOK. Saat dilimi GeoNames satirinin timezone sutunundan
(ayri tz-sinir verisi gerekmez). Yerel saat -> UTC: zoneinfo (Windows'ta tzdata paketi).

Eslesme kurali (fail-closed):
  "Sehir[, Eyalet/Bolge][, Ulke]" -> ad/asciiname/alternatenames esit (buyuk-kucuk harf ve aksan duyarsiz).
  Eyalet (admin1 kodu ya da adi) ve ulke (ISO2, ISO3 ya da ad) verilirse suzer.
  Birden cok aday kalirsa en kalabalik secilir; ikinci aday nufusun %10'undan buyukse ve farkli
  ulke/eyaletteyse BELIRSIZ=True doner (siparis akisinda Merkez onizlemede dogrular).
  farkli_yer = adaylarin farkli (ulke, eyalet) sayisi; siparis girdi kapisi (yildiz_girdi.py) bunu SIKI kullanir: > 1 ise BELIRSIZ.
  Iki parcali "Sehir, XX"te XX hem ulke hem eyalet kodu olabilir ("Los Angeles, CA"): iki okumanin adaylari birlikte tutulur.
Kullanim (modul): bul("New York, NY, USA") -> dict(lat, lon, tz, ad, ulke, admin1, nufus, belirsiz, farkli_yer, adaylar)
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
    """norm(ad) -> [satir,...]"""
    idx = {}
    with zipfile.ZipFile(VERI / "cities15000.zip") as z:
        ham = z.read("cities15000.txt").decode("utf-8")
    for f in csv.reader(io.StringIO(ham), delimiter="\t", quoting=csv.QUOTE_NONE):
        kayit = dict(id=f[0], ad=f[1], lat=float(f[4]), lon=float(f[5]), ulke=f[8], admin1=f[10],
                     nufus=int(f[14] or 0), tz=f[17])
        adlar = {norm(f[1]), norm(f[2])} | {norm(a) for a in f[3].split(",") if a}
        for a in adlar:
            if a:
                idx.setdefault(a, []).append(kayit)
    return idx


def bul(metin):
    parca = [p.strip() for p in metin.split(",") if p.strip()]
    if not parca:
        raise ValueError("yer bos")
    sehir, ulke, eyalet = norm(parca[0]), None, None
    kalan = parca[1:]
    if kalan and norm(kalan[-1]) in ulkeler():
        ulke = ulkeler()[norm(kalan[-1])]
        kalan = kalan[:-1]
    if kalan:
        eyalet = norm(kalan[0])
    tum = list(sehirler().get(sehir, []))
    aday = list(tum)
    if ulke:
        aday = [a for a in aday if a["ulke"] == ulke]
    if eyalet:
        e = [a for a in aday if admin1().get((a["ulke"], eyalet)) == a["admin1"]]
        if e:
            aday = e
        elif not ulke and eyalet in ulkeler():          # "Paris, France" gibi iki parca
            aday = [a for a in tum if a["ulke"] == ulkeler()[eyalet]]
    if len(parca) == 2 and ulke:
        # "Los Angeles, CA" / "Springfield, IL": son parca hem ulke kodu (CA Kanada, IL Israil) hem eyalet kodu olabilir.
        # Iki okuma da aday verirse ikisi birlikte tutulur (yildiz_girdi farkli yer -> BELIRSIZ).
        son = norm(parca[1])
        ek = [a for a in tum if admin1().get((a["ulke"], son)) == a["admin1"]]
        gorulen = {a["id"] for a in aday}
        aday += [a for a in ek if a["id"] not in gorulen]
    if not aday:
        raise LookupError(f"yer bulunamadi: {metin!r}")
    aday.sort(key=lambda a: -a["nufus"])
    sec = aday[0]
    belirsiz = any(a["nufus"] > 0.1 * max(sec["nufus"], 1) and (a["ulke"], a["admin1"]) != (sec["ulke"], sec["admin1"])
                   for a in aday[1:])
    farkli = len({(a["ulke"], a["admin1"]) for a in aday})
    return dict(sec, belirsiz=belirsiz, farkli_yer=farkli,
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
