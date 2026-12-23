#!/usr/bin/env python3
"""Yeni tasarim siparis girisi (23 Ara 2026; ayri kopya, canli hatta BAGLI DEGIL). KISISEL.json (scripts/etsy/siparis_kisisel.py semasi) -> istek.json.

21 Ara 2026 ilan secenekleri (scripts/etsy/magaza_standart_guncelle_258.py): Size 14 deger, Primary color 6 deger, Format YOK.
- Teslim turu ilandan: data/pod/pod78_ids.csv = baski, dijital78_ids.csv = dijital. Cift yalniz ilan numarasindan (basliktan tahmin yok).
- Isim kutulari kesit_olcum.isim_etiketi_kanonik / isim_degerleri ile okunur (isim1 = alfabetik ilk burc, solda).
- Etsy degerleri HTML kodlu gelebilir (&quot; &#39;): bir kez cozulur (ayni is: siparis_dijital/any_sign_pair.py).
- Klasik surum (KARARLAR_20261220_155, 21 Ara madde 1): iki isim ve mesaj kutusu OKUNMUS ve UCU DE bos ise isimler = burc adlari, mesaj = KLASIK_MESAJ. Biri dolu biri bossa DUR.
- Belirsiz / eksik / fazla her sey DUR: istek yazilmaz, cikis 2. Ekrana isim, mesaj ya da siparis no YAZILMAZ (yalniz neden kodu).
Kullanim: girdi.py KISISEL.json ISTEK.json"""
import csv
import html
import json
import os
import re
import sys
import unicodedata
from pathlib import Path

KOK = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(KOK / "scripts" / "siparis_onizle"))
from kesit_olcum import alan_tekrarli, isim_degerleri, isim_etiketi_kanonik  # noqa: E402

POSTER_ILAN = KOK / "data" / "pod" / "pod78_ids.csv"
DIJITAL_ILAN = KOK / "data" / "pod" / "dijital78_ids.csv"
RENK = {"midnight blue": ("MB", "Midnight_Blue"), "burgundy night": ("BN", "Burgundy_Night"), "emerald night": ("EN", "Emerald_Night"),
        "deep black": ("DB", "Deep_Black"), "light cream": ("LC", "Light_Cream"), "pure white": ("PW", "Pure_White")}
OLCU = ("5x7", "8x10", "11x14", "12x16", "12x18", "16x20", "16x24", "18x24", "20x30", "24x30", "24x36", "A4", "A3", "A2")
ISIM_AZAMI, MESAJ_AZAMI = 11, 35
KLASIK_MESAJ = "Two Signs, One Bond"
ISTENMEDI = "not requested on this item."      # Etsy'nin bos birakilan kisisellestirme icin yazdigi metin
YER_TUTUCU = set("""na nana none no null nil tbd tba test same name noname nonames yourname names notsure blank leaveblank leaveitblank leaveempty empty nothing notext
    nothanks nothankyou message nomessage yourmessage nomessageplease noneplease seenote seenotes seemessage seeabove asabove seebelow notneeded notapplicable""".split())
RENK_ALAN, OLCU_ALAN, MESAJ_ALAN = ("Primary color", "Color"), "Size", "Your message"


class Dur(Exception):
    pass


def temiz(t):
    """HTML kodlari yalniz ';' ile bitiyorsa cozulur ('me&not you' aynen kalir)"""
    t = re.sub(r"&(?:#\d+|#[xX][0-9a-fA-F]+|[A-Za-z][A-Za-z0-9]*);", lambda m: html.unescape(m[0]), str(t if t is not None else ""))
    t = unicodedata.normalize("NFC", t).strip()
    return "" if t.casefold() == ISTENMEDI else t


def olcu_coz(t):
    """'16×20"', '16x20 in', '16×20″ (41×51cm)', 'A3', 'A3 (29.7×42cm)' -> '16x20' / 'A3'. Bastan sona eslesmeli; listede yoksa ''."""
    t = re.sub(r"[\s\"″”“']|in(?:ch(?:es)?)?\b\.?", "", t.casefold().replace("×", "x"))
    t = re.sub(r"\((\d+(?:\.\d+)?)x(\d+(?:\.\d+)?)cm\)$", "", t)                    # 23 Ara canli okuma: henuz yenilenmemis 17 poster ilaninin yazimi
    return {o.casefold(): o for o in OLCU}.get(t, "")


def yer_tutucu(t):
    """N/A, none, '-', 'see note' gibi cevaplar basilmaz: insan bakar"""
    oz = "".join(c for c in t.casefold() if c.isalnum())
    return not oz or oz in YER_TUTUCU


def ilan(lid):
    """ilan no -> (cift, teslim). Iki tabloda birden ya da hicbirinde ise DUR."""
    s = [(r["cift"].strip().upper(), tur) for yol, tur in ((POSTER_ILAN, "baski"), (DIJITAL_ILAN, "dijital"))
         for r in csv.DictReader(open(yol, encoding="utf-8")) if r["listing_id"].strip() == str(lid if lid is not None else "").strip()]
    if len(s) != 1:
        raise Dur("ILAN_BILINMIYOR")
    return s[0]


def metin_uygun(t, ad, azami):
    if len(t) > azami:
        raise Dur(f"{ad}_UZUN")
    if any(unicodedata.category(c)[0] in "CM" or unicodedata.category(c) in ("Zl", "Zp") for c in t):
        raise Dur(f"{ad}_SATIR_YA_DA_GORUNMEZ_KARAKTER")


def oku(k):
    """KISISEL sozlugu -> istek sozlugu ya da Dur(neden)."""
    kalem = k.get("kalemler") or []
    if len(kalem) != 1:
        raise Dur("KALEM_SAYISI")
    x = kalem[0]
    if type(x.get("adet")) is not int or x["adet"] != 1:
        raise Dur("ADET")
    cift, teslim = ilan(x.get("listing_id"))
    ham = x.get("varyasyon") or []
    if any(not isinstance(v.get(a), str) for v in ham for a in ("ad", "deger")):
        raise Dur("ALAN_DEGERI_YOK")
    var = [{"ad": temiz(v["ad"]), "deger": temiz(v["deger"])} for v in ham]
    # Etsy'nin tek kutulu bicimi: "Personalization" = "Not requested on this item." -> musteri acikca istememis
    istenmedi = [v for v in ham if temiz(v["ad"]).casefold() == "personalization"]
    if len(istenmedi) == 1 and str(istenmedi[0]["deger"]).strip().casefold() == ISTENMEDI and len(var) == 3:
        var = [v for v in var if v["ad"].casefold() != "personalization"] + [{"ad": a, "deger": ""} for a in ("Left name", "Right name", MESAJ_ALAN)]
    if alan_tekrarli({"listing_id": x.get("listing_id"), "varyasyon": var}):
        raise Dur("ALAN_TEKRARLI")
    v = {isim_etiketi_kanonik(y["ad"], cift): y["deger"] for y in var}
    renk = [v.pop(a) for a in RENK_ALAN if a in v]
    if len(renk) != 1 or renk[0].casefold() not in RENK:
        raise Dur("RENK")
    olcu = olcu_coz(v.pop(OLCU_ALAN, ""))
    if not olcu:
        raise Dur("OLCU")
    if MESAJ_ALAN not in v:                                # kutu hic okunmadiysa bos sayilmaz (eksik okuma klasik basilmasin)
        raise Dur("MESAJ_ALANI_YOK")
    mesaj = v.pop(MESAJ_ALAN)
    b1, b2 = cift.split("_")
    i1, i2, tamam, _ = isim_degerleri(v, b1, b2)
    if not tamam or any(a not in ("Left name", "Right name") and not a.startswith("Name under ") for a in v):
        raise Dur("ISIM_ALANI_YA_DA_BILINMEYEN_ALAN")
    i1, i2 = (re.sub(r"[ \u00a0]+", " ", t) for t in (i1, i2))
    dolu = [bool(i1), bool(i2), bool(mesaj)]
    klasik = not any(dolu)
    if klasik:
        i1, i2, mesaj = b1, b2, KLASIK_MESAJ
    elif not all(dolu):
        raise Dur("KISISELLESTIRME_EKSIK")
    elif any(map(yer_tutucu, (i1, i2, mesaj))) or not all(any(c.isalpha() for c in t) for t in (i1, i2)):
        raise Dur("YER_TUTUCU_CEVAP")
    # isimler buyuk harf basilir; sinir basilacak bicimde de aranir (or. 'ß' -> 'SS')
    i1, i2 = (unicodedata.normalize("NFC", i.upper()) for i in (i1, i2))
    metin_uygun(i1, "ISIM1", ISIM_AZAMI), metin_uygun(i2, "ISIM2", ISIM_AZAMI), metin_uygun(mesaj, "MESAJ", MESAJ_AZAMI)
    kod, ad = RENK[renk[0].casefold()]
    return dict(cift=cift, isim1=i1, isim2=i2, mesaj=mesaj, renk=kod, renk_ad=ad, olcu=olcu, teslim=teslim, klasik=klasik)


def dosya_adi(i):
    b1, b2 = i["cift"].split("_")
    return f"AstroLoveArt_{b1.capitalize()}_{b2.capitalize()}_{i['renk_ad']}_{i['olcu']}"


def main(a):
    try:
        i = oku(json.loads(Path(a[0]).read_text(encoding="utf-8")))
    except Dur as e:
        print(f"GIRDI DUR {e}")
        return 2
    os.umask(0o077)
    Path(a[1]).write_text(json.dumps(i, ensure_ascii=False), encoding="utf-8")
    print("GIRDI PASS", json.dumps({k: i[k] for k in ("cift", "renk_ad", "olcu", "teslim", "klasik")}))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
