#!/usr/bin/env python3
"""Musterinin yazdigi dogum saati ve dogum yerinin okunmasi (24 Ara 2026; ozel.py kullanir). Tahmin YOK: eksik ya da birden fazla yere uyan her cevap Belirsiz ile durur.

- Saat: "7:42 PM", "7 pm", "19:42", "noon", "unknown". Ogleden once mi sonra mi belli olmayan "7:42" ve hangi gunun gecesi oldugu belli olmayan "midnight" durur.
- Yer: "sehir, [eyalet / bolge,] ulke". Sehir tablosu GeoNames (geonamescache paketi, nufusu 500 ve ustu yerler; enlem, boylam ve saat dilimi oradan). Ulke ya da ABD eyaleti yazilmamissa durur;
  ayni ulkede / eyalette ayni adli iki yer varsa durur (nufusa bakip buyugu secilmez)."""
import functools
import math
import re
import unicodedata
from datetime import date, datetime, timezone
from zoneinfo import ZoneInfo

from dogum import Belirsiz, tarihler

BIRLESIK = 25                                              # km: bundan yakin ayni adli iki kayit ayni sehrin kayitlaridir (belediye / merkez)
YAN_AD = .02                                               # asil adi baska olan yer, adi birebir tutan sehrin yuzde 2'sinden kucukse sayilmaz (GeoNames'in eski ve yabanci yazimlari)
ULKE_EK = {"usa": "US", "us": "US", "united states": "US", "united states of america": "US", "america": "US", "uk": "GB", "united kingdom": "GB", "great britain": "GB", "britain": "GB", "holland": "NL", "netherlands": "NL", "turkey": "TR", "turkiye": "TR",
           "czech republic": "CZ", "uae": "AE", "united arab emirates": "AE", "ivory coast": "CI", "south korea": "KR", "korea": "KR", "russia": "RU", "burma": "MM", "swaziland": "SZ", "macedonia": "MK", "the netherlands": "NL", "the philippines": "PH", "brasil": "BR",
           "espana": "ES", "deutschland": "DE", "italia": "IT", "republic of ireland": "IE", "vatican": "VA", "bosnia": "BA", "trinidad": "TT", "the bahamas": "BS", "hong kong": "HK", "macau": "MO", "puerto rico": "PR"}
GB = {"england": "ENG", "scotland": "SCT", "wales": "WLS", "northern ireland": "NIR"}
CA = {"alberta": "01", "ab": "01", "british columbia": "02", "bc": "02", "manitoba": "03", "mb": "03", "new brunswick": "04", "nb": "04", "newfoundland and labrador": "05", "newfoundland": "05", "nl": "05", "nova scotia": "07", "ns": "07", "ontario": "08", "on": "08",
      "prince edward island": "09", "pei": "09", "quebec": "10", "qc": "10", "saskatchewan": "11", "sk": "11", "yukon": "12", "yt": "12", "northwest territories": "13", "nt": "13", "nunavut": "14", "nu": "14"}
AU = {"australian capital territory": "01", "act": "01", "new south wales": "02", "nsw": "02", "northern territory": "03", "queensland": "04", "qld": "04", "south australia": "05", "tasmania": "06", "tas": "06", "victoria": "07", "vic": "07", "western australia": "08"}
AD = {"GB": {"ENG": "England", "SCT": "Scotland", "WLS": "Wales", "NIR": "Northern Ireland"}, "CA": {"01": "Alberta", "02": "British Columbia", "03": "Manitoba", "04": "New Brunswick", "05": "Newfoundland", "07": "Nova Scotia", "08": "Ontario", "09": "Prince Edward Island",
      "10": "Quebec", "11": "Saskatchewan", "12": "Yukon", "13": "Northwest Territories", "14": "Nunavut"}, "US": {}, "AU": {"01": "Australian Capital Territory", "02": "New South Wales", "03": "Northern Territory", "04": "Queensland", "05": "South Australia", "06": "Tasmania", "07": "Victoria", "08": "Western Australia"}}


def sade(t):
    """São Paulo = sao paulo, St. Louis = saint louis"""
    t = "".join(c for c in unicodedata.normalize("NFKD", t.translate(str.maketrans({"ø": "o", "Ø": "O", "đ": "d", "ł": "l", "Ł": "L", "ı": "i", "İ": "I", "ß": "ss", "æ": "ae", "\u2019": "'"}))) if not unicodedata.combining(c)).casefold()
    t = " ".join(re.sub(r"[^\w']+", " ", t).replace("'", "").split())
    return re.sub(r"^ft\b", "fort", re.sub(r"^st\b", "saint", re.sub(r"^mt\b", "mount", t)))


@functools.lru_cache(1)
def _tablo():
    """-> (ad -> [kayit], ulke adi -> kod, eyalet adi -> kod, ulke kodu -> ad). Yalniz dogum yeri soran urunun siparisinde yuklenir."""
    import geonamescache
    g = geonamescache.GeonamesCache(min_city_population=500)
    yer = {}
    for v in g.get_cities().values():
        for a in {sade(v["name"]), *(sade(x) for x in v["alternatenames"])} - {""}:
            yer.setdefault(a, []).append(v)
    ad = {k: v["name"] for k, v in g.get_countries().items()}
    ulke = {sade(v): k for k, v in ad.items()} | ULKE_EK
    es = g.get_us_states()
    AD["US"].update({k: v["name"] for k, v in es.items()})
    eyalet = {sade(v["name"]): k for k, v in es.items()} | {k.casefold(): k for k in es} | {"washington dc": "DC", "d c": "DC", "dc": "DC", "district of columbia": "DC"}
    return yer, ulke, eyalet, ad


def _km(a, b):
    x = math.radians(b["longitude"] - a["longitude"]) * math.cos(math.radians((a["latitude"] + b["latitude"]) / 2))
    return 6371 * math.hypot(x, math.radians(b["latitude"] - a["latitude"]))


def _bolge(son, onceki):
    """son soz(ler) -> {(ulke kodu, eyalet kodu ya da None)}: hem ulke hem eyalet okunabilen "Georgia", "CA" iki yoruma da bakilir"""
    _, ulke, eyalet, _ = _tablo()
    o = set()
    if son in GB:
        o.add(("GB", GB[son]))
    if son in ulke:
        if ulke[son] == "US" and ulke.get(onceki) == "PR":     # "San Juan, Puerto Rico, USA"
            return {("PR", None)}
        u, alt = ulke[son], {"US": eyalet, "GB": GB, "CA": CA, "AU": AU}.get(ulke[son], {})
        o.add((u, alt.get(onceki) if onceki else None))
    elif len(son) == 2 and son.upper() in _tablo()[3]:     # "DE", "FR": iki harfli ulke kodu
        o.add((son.upper(), None))
    for T, u in ((eyalet, "US"), (CA, "CA"), (AU, "AU")):
        if son in T:
            o.add((u, T[son]))
    return o


def yer(t):
    """"Chicago, Illinois, USA" -> dict(yer="Chicago, Illinois", enlem, boylam, tz)"""
    t = re.sub(r"^\s*(?:i was\s+|was\s+)?(?:born\s+)?(?:in|at)\s+", "", " ".join(t.split()), flags=re.I).strip(" .;,")
    p = [x for x in (x.strip(" .") for x in re.split(r"\s*[,;/|]\s*|\s+-\s+|\s*[()]\s*", t)) if x]
    ds = [sade(x) for x in p]
    yerler, *_ = _tablo()
    if len(p) == 1:                                        # virgulsuz: "Chicago IL USA", "Paris France"
        w = p[0].split()
        for k in range(len(w) - 1, 0, -1):
            a, b = sade(" ".join(w[:k])), [sade(x) for x in w[k:]]
            if a in yerler and any(_bolge(" ".join(b[m:]), " ".join(b[:m])) for m in range(len(b))):
                m = next(m for m in range(len(b)) if _bolge(" ".join(b[m:]), " ".join(b[:m])))
                p, ds = [" ".join(w[:k]), *([" ".join(w[k:k + m])] if m else []), " ".join(w[k + m:])], [a, *([" ".join(b[:m])] if m else []), " ".join(b[m:])]
                break
    if len(p) < 2 or len(p) > 5:
        raise Belirsiz("OZEL_YER_ULKE_YOK")
    B = _bolge(ds[-1], ds[-2] if len(ds) > 2 else "")
    if not B:
        raise Belirsiz("OZEL_YER_ULKE_YOK")
    aday = {}
    for u, e in B:
        for v in yerler.get(ds[0], []):
            if v["countrycode"] == u and (e is None or v["admin1code"] == e):
                aday[v["geonameid"]] = v
    aday = list(aday.values())
    asil = [v for v in aday if sade(v["name"]) in (ds[0], ds[0] + " city")]
    if asil:
        b = max(v["population"] for v in asil)
        aday = [v for v in aday if v in asil or v["population"] >= YAN_AD * b]
    if aday and not asil:                                  # yalniz yan adi tutuyor: ayni sozle baslayan baska yer varsa (Newcastle upon Tyne / under Lyme) hangisi oldugu belli degil
        aday += [v for a, L in yerler.items() if a.startswith(ds[0] + " ") for v in L if sade(v["name"]) == a and any(v["countrycode"] == u and e in (None, v["admin1code"]) for u, e in B)]
    if not aday:
        raise Belirsiz("OZEL_YER_BULUNMADI")
    s = max(aday, key=lambda v: (v in asil, v["population"]))
    if any(_km(s, v) > BIRLESIK or (v["timezone"], v["countrycode"]) != (s["timezone"], s["countrycode"]) or (v["admin1code"] != s["admin1code"] and s["countrycode"] in AD) for v in aday):
        raise Belirsiz("OZEL_YER_IKI_TURLU")
    sehir = s["name"] if sade(s["name"]) == ds[0] else p[0]
    if sehir == sehir.upper() and len(sehir) <= 4 or sehir.casefold() in ("philly", "vegas", "nola"):      # "NYC, NY": kisaltma basilmaz, tablodaki ad
        sehir = s["name"]
    elif sehir == sehir.lower() or sehir == sehir.upper():
        sehir = sehir.title()
    ust = AD.get(s["countrycode"], {}).get(s["admin1code"]) or {"United Kingdom": "UK"}.get(_tablo()[3][s["countrycode"]], _tablo()[3][s["countrycode"]])
    ad = "Washington, D.C." if (s["countrycode"], s["admin1code"]) == ("US", "DC") else f"{sehir}, {ust}"
    return dict(yer=ad, enlem=round(s["latitude"], 4), boylam=round(s["longitude"], 4), tz=s["timezone"])


def saat_denetle(tarih, saat, y):
    """o yerde o gun o saat var mi, tek mi (yaz saati gecisi), saat dilimi kaydi guvenilir mi. tarih: date; saat: "19:42" ya da None; y: yer() sonucu"""
    if tarih.year < 1920:
        raise Belirsiz("OZEL_TARIH_ESKI")
    if not saat:
        return
    if datetime(1962, 7, 1, tzinfo=ZoneInfo("Europe/Oslo")).utcoffset().total_seconds() != 7200:
        raise RuntimeError("saat dilimi verisi eksik: 1970 oncesi yerel saatler birlestirilmis (Oslo 1962)")      # kimi makinede Oslo Berlin'e baglidir: yukselen burc sessizce kayardi
    d = datetime.fromisoformat(f"{tarih}T{saat}").replace(tzinfo=ZoneInfo(y["tz"]))
    if d.astimezone(timezone.utc).astimezone(d.tzinfo).replace(tzinfo=None) != d.replace(tzinfo=None) or d.utcoffset() != d.replace(fold=1).utcoffset():
        raise Belirsiz("OZEL_SAAT_YAZ_SAATI")
    if tarih.year < 1967 and y["tz"].startswith("America/") and 24 < y["enlem"] < 66 and y["yer"].split(",")[0].replace(" ", "_") != y["tz"].split("/")[-1]:
        raise Belirsiz("OZEL_SAAT_1967")                   # ABD ve Kanada'da 1967 oncesi yaz saati sehirden sehre degisiyordu
    if abs(y["enlem"]) >= 66:
        raise Belirsiz("OZEL_YER_KUTUP")


def zaman(t):
    """"October 28, 1996, 7:42 PM" -> (date, "19:42" ya da None). Yil zorunlu; saat yazilmamis ve "unknown" denmemisse durur"""
    T = tarihler(t)
    if len(T) != 1 or not T[0][2]:
        raise Belirsiz("OZEL_TARIH_YIL_YOK" if len(T) == 1 else "OZEL_TARIH_OKUNMADI")
    ay, gun, yil, b, s = T[0]
    kalan = re.sub(r"^(?:\W|\b(?:born|on|date|of|birth|dob|birthday)\b)+", "", t[:b], flags=re.I) + " " + t[s:].strip(" ,;/-")
    if not kalan.strip():
        raise Belirsiz("OZEL_SAAT_YOK")
    return date(yil, ay, gun), saat(kalan)


YOK_SAAT = re.compile(r"\b(?:unknown|un-?known time|not known|no time|no birth ?time|don'?t know|do not know|dont know|not sure|unsure|no idea|n/?a|none)\b", re.I)
SAAT = re.compile(r"(?<![\d:.])(\d{1,2})(?:\s*[:.h]\s*(\d{2}))?(?::\d{2})?\s*(a\.?\s?m\.?|p\.?\s?m\.?)?(?![\w:])", re.I)


def saat(t):
    """-> "19:42" ya da None (bilinmiyor). Bos, iki saat, AM/PM belirsiz: durur"""
    t = " ".join(t.replace("\u2019", "'").split())
    yok = YOK_SAAT.search(t)
    if yok:
        if re.search(r"\d", t):                            # "not sure, maybe 7 PM"
            raise Belirsiz("OZEL_SAAT_IKI_TURLU")
        return None
    if re.fullmatch(r"\W*(?:at\s+)?(?:12\s*(?::00)?\s*)?noon\W*", t, re.I):
        return "12:00"
    m = list(SAAT.finditer(t))
    if len(m) != 1 or re.sub(r"\b(?:at|time|born|birth|a|the)\b|\W", "", t[:m[0].start()] + t[m[0].end():], flags=re.I):
        raise Belirsiz("OZEL_SAAT_OKUNMADI")
    s, d, ap = int(m[0][1]), int(m[0][2] or 0), (m[0][3] or "")[:1].lower()
    if d > 59 or s > 23 or (ap and not (1 <= s <= 12 or (s > 12 and ap == "p"))) or (not ap and m[0][2] is None):
        raise Belirsiz("OZEL_SAAT_OKUNMADI")
    if not ap and 1 <= s <= 12:
        raise Belirsiz("OZEL_SAAT_IKI_TURLU")
    if ap and s <= 12:
        s = s % 12 + (12 if ap == "p" else 0)
    return f"{s:02d}:{d:02d}"
