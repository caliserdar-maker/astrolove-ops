#!/usr/bin/env python3
"""Kisiye ozel DIJITAL urunlerin siparis girdisi (24 Ara 2026; Serdar 24 Ara 10:23 ve 10:28 "Evet"; hepsi KAPALI). girdi.oku buraya yonlendirir.

- Urun YALNIZ ilan numarasindan taninir: data/pod/ozel_dijital_ids.csv. Ilani henuz acilmamis urunun numarasi yerinde "YOK-<urun>" yazar (yalniz sahte siparis).
- Sorular asagida (SORU) ilandakiyle birebir yazilidir; yayin adimi (dijital_ilan_ac.siparis_hazir) canli planla karsilastirir. Eksik, fazla, tekrarli soru: DUR.
- Gercek siparis yalniz config/siparis_yeni.json "<urun>_acik": true iken uretilir. Belirsiz her cevapta DUR; tahmin yok. Ekrana isim, tarih, cevap yazilmaz.
Bu dosya girdi.py'yi yuklemez (girdi bunu yukler): ortak islevler G ile gelir."""
import csv
import re
import unicodedata
from pathlib import Path

import dogum

ILAN = Path(__file__).resolve().parents[2] / "data" / "pod" / "ozel_dijital_ids.csv"
BURC = "Aries Taurus Gemini Cancer Leo Virgo Libra Scorpio Sagittarius Capricorn Aquarius Pisces".split()
RENK = ["Midnight Blue", "Burgundy Night", "Emerald Night", "Deep Black", "Light Cream", "Pure White"]


def _liste(ad, secenek):
    return {"question_type": "dropdown", "question_text": ad, "required": True, "options": [{"label": s} for s in secenek]}


def _yazi(ad, azami, aciklama):
    return {"question_type": "text_input", "question_text": ad, "required": True, "max_allowed_characters": azami, "instructions": aciklama}


ISIM12 = "Up to 12 characters, spaces included. Latin letters; accents like é, ñ, ü are fine. No numbers or emoji."
SORU = {
    "ikitelefon": [_liste("1st person: zodiac sign", BURC), _yazi("1st person: first name", 12, ISIM12), _liste("2nd person: zodiac sign", BURC),
                   _yazi("2nd person: first name", 12, ISIM12), _liste("Background color", RENK)],
    "bulusma": [_liste("Your color", RENK),
                _yazi("1st person: first name and birthday", 40, "First name (max 14 letters; same names? use a nickname), then month and day. Example: Liam, March 8"),
                _yazi("2nd person: first name and birthday", 40, "First name (max 14 letters; same names? use a nickname), then month and day. Example: Olivia, October 28"),
                _yazi("Both zodiac signs", 200, "Example: Liam Pisces, Olivia Scorpio. Not sure, or born on the 18th to 24th? Add birth year, time and city."),
                _yazi("Special date, place and song", 160, "Up to 40 characters each; write \"none\" for any you skip. Example: June 14 / the café on Main Street / a song title")],
    "onikiev": [_liste("1st person: zodiac sign", BURC),
                _yazi("1st person: first name", 12, "Up to 12 characters, spaces included. Latin letters, accents, hyphens and apostrophes are fine. No numbers or emoji."),
                _liste("2nd person: zodiac sign", BURC),
                _yazi("2nd person: first name", 12, "Up to 12 characters. Must differ from the 1st name. Names appear in the alphabetical order of your signs."),
                _liste("Color", RENK)],
    "gelinoyun": [_yazi("1st person: first name and birthday", 60, "First name, then month and day. Example: Olivia, October 28. Name up to 20 characters."),
                  _yazi("2nd person: first name and birthday", 60, "First name, then month and day. Example: Liam, March 8. Name up to 20 characters."),
                  _liste("Event", ["Bridal Shower", "Wedding Shower", "Couples Shower"]),
                  _yazi("Both zodiac signs", 200, "Example: Scorpio and Pisces. Not sure, or born on the 18th to 24th? Add the birth year, time and city."),
                  _yazi("Answers for game 7", 1024, "Number them 1 to 8 as in the description, then the tie-breaker. Skip any you like, or write: none")],
}
AD = {"ikitelefon": "Two_Phones", "bulusma": "78_Dates", "onikiev": "Twelve_Houses", "gelinoyun": "Shower_Games"}                          # teslim klasorundeki kucuk kontrol goruntusunun adi
PDF = {"bulusma", "onikiev", "gelinoyun"}                                         # PDF basan urunler: 12 burc simgesinin hepsi + tarayici (pdf_ortam.sh) gerekir
KONTROL = "bu urunun gercek siparisle ilk denemeleri: dosyadaki isim, burc ve rengi Etsy'deki cevaplarla karsilastir"


def _tablo():
    s = [(r["listing_id"].strip(), r["urun"].strip()) for r in csv.DictReader(open(ILAN, encoding="utf-8"))]
    if len({n for n, _ in s}) != len(s) or len({u for _, u in s}) != len(s) or any(u not in SORU or not (n.isdigit() or n == f"YOK-{u}") for n, u in s):
        raise ValueError("OZEL_ILAN_TABLOSU")
    return dict(s)


def urun(G, lid):
    """ilan no -> urun anahtari; bu tabloda yoksa "". Tablo bozuksa ya da ilan baska tabloda da varsa DUR."""
    lid = str(lid if lid is not None else "").strip()
    if not any(r["listing_id"].strip() == lid for r in csv.DictReader(open(ILAN, encoding="utf-8"))):
        return ""                                          # baska urunun siparisi bu tablonun hatasindan etkilenmez
    try:
        u = _tablo()[lid]
    except ValueError as e:
        raise G.Dur(str(e)) from None
    if u and any(r["listing_id"].strip() == lid for f in (G.POSTER_ILAN, G.DIJITAL_ILAN, G.TEK_ILAN, G.ANA_ILAN, G.SET_ILAN, G.HAYVAN_ILAN) for r in csv.DictReader(open(f, encoding="utf-8"))):
        raise G.Dur("OZEL_ILAN_TABLOSU")
    return u


def ilan_no(u):
    return next(n for n, x in _tablo().items() if x == u)


def duz(t):
    return " ".join(str(t).replace("\u2019", "'").split()).casefold()


def cevaplar(G, x, u):
    """kalem -> cevap listesi (SORU sirasinda, HTML kodlari cozulmus). Hepsi zorunlu: gelmeyen ya da bos kutu DUR."""
    v = {}
    for a in x.get("varyasyon") or []:
        if not isinstance(a.get("ad"), str) or not isinstance(a.get("deger"), str):
            raise G.Dur("ALAN_DEGERI_YOK")
        ad = duz(G.temiz(a["ad"]))
        if ad in v:
            raise G.Dur("ALAN_TEKRARLI")
        v[ad] = G.temiz(a["deger"])
    soru = [duz(s["question_text"]) for s in SORU[u]]
    if set(v) - set(soru):
        raise G.Dur("BILINMEYEN_ALAN")
    if any(not v.get(s) for s in soru):
        raise G.Dur("OZEL_CEVAP_EKSIK")
    o = []
    for s, q in zip(soru, SORU[u]):
        c = v[s]
        if q["question_type"] == "dropdown":
            es = [y["label"] for y in q["options"] if y["label"].casefold() == duz(c)]
            if len(es) != 1:
                raise G.Dur("OZEL_SECIM_TANINMADI")
            c = es[0]
        o.append(c)
    return o


def latin_harf(t):
    """dosya adi icin: aksanla ayrilmayan harflerin duz karsiligi (Ø, Đ, Ł, ı, ß ...)"""
    return t.translate(str.maketrans({"ø": "o", "Ø": "O", "đ": "d", "Đ": "D", "ł": "l", "Ł": "L", "ı": "i", "ß": "ss", "ẞ": "SS", "æ": "ae", "Æ": "AE", "œ": "oe", "Œ": "OE", "ð": "d", "Ð": "D", "þ": "th", "Þ": "Th", "ŋ": "n", "Ŋ": "N", "ħ": "h", "Ħ": "H"}))


ISIM_DEGIL = set("optional aslisted firstname name yourname myname hisname hername myhusband mywife myboyfriend mygirlfriend mypartner husband wife boyfriend girlfriend partner him her me test".split())


def burc_adi_notu(*kisi):
    """isim kutusuna BASKA bir burcun adi yazilmissa kutular karismis olabilir: dosya uretilir, insan bakar. kisi: (burc, isim)"""
    b = {x.upper() for x in BURC}
    return "isim kutusunda kisinin kendi burcundan baska bir burc adi yaziyor: kutular karismis olabilir, Etsy'den bak" if any(i.upper() in b and i.upper() != k.upper() for k, i in kisi) else ""


def latin_isim(G, t, no, azami, izinli=" -'."):
    """isim: yalniz Latin harfi + izinli isaretler, harfle baslar; yer tutucu ("none", "same") basilmaz. Uzunluk basilacak (buyuk harf) bicimde de aranir."""
    t = unicodedata.normalize("NFC", t.replace("\u2019", "'")).strip()
    if any(unicodedata.category(c)[0] in "CM" or c in "\u2028\u2029" for c in t):      # iki satir = iki isim olabilir
        raise G.Dur(f"ISIM{no}_SATIR_YA_DA_GORUNMEZ_KARAKTER")
    t = " ".join(t.split())
    if not t or G.yer_tutucu(t) or (" " in t and G.talimat(t)) or "".join(c for c in t.casefold() if c.isalnum()) in ISIM_DEGIL:
        raise G.Dur("YER_TUTUCU_CEVAP")
    if re.search(r"\b(and|und|et|y|ve)\b", t.casefold()):                               # tek kutuda iki isim
        raise G.Dur("OZEL_IKI_ISIM")
    if not t[0].isalpha() or any(not (c in izinli or (c.isalpha() and unicodedata.name(c, "").startswith("LATIN"))) for c in t):
        raise G.Dur("OZEL_ISIM_HARF")
    if max(len(t), len(unicodedata.normalize("NFC", t.upper()))) > azami:
        raise G.Dur(f"OZEL_ISIM{no}_UZUN")
    return t


def oku_ikitelefon(G, c):
    """Iki Telefon Tek Sembol: soldaki telefon alfabetik ilk burc; ayni burcta 1. kisi solda. Isimler BUYUK harf basilir."""
    b1, i1, b2, i2, renk = c
    kisi = sorted([(b1.upper(), latin_isim(G, i1, 1, 12).upper()), (b2.upper(), latin_isim(G, i2, 2, 12).upper())], key=lambda k: k[0])
    return dict(cift=f"{kisi[0][0]}_{kisi[1][0]}", isim1=unicodedata.normalize("NFC", kisi[0][1]), isim2=unicodedata.normalize("NFC", kisi[1][1]), mesaj="", dosya_sayisi=4, kontrol=burc_adi_notu(*kisi)), renk


def sade(t):
    """iki isim ayni mi karsilastirmasi: José = JOSE"""
    return "".join(c for c in unicodedata.normalize("NFKD", latin_harf(t)).casefold() if not unicodedata.combining(c))


def kisi_iki(G, c1, c2, burc, azami):
    """iki "isim, dogum gunu" kutusu + "iki burc" kutusu -> [dict(isim, burc, ay, gun, yil)] musteri sirasiyla, kontrol notlari"""
    try:
        k = [dogum.isim_tarih(c) for c in (c1, c2)]
        isim = [latin_isim(G, x[0], n, azami) for n, x in enumerate(k, 1)]
        if sade(isim[0]) == sade(isim[1]):
            raise G.Dur("OZEL_ISIM_AYNI")
        b = dogum.burclar(burc, [(i, *x[1:]) for i, x in zip(isim, k)])
    except dogum.Belirsiz as e:
        raise G.Dur(str(e)) from None
    buyuk = [isim_buyuk(i) for i in isim]
    return [dict(isim=i, burc=x[0], ay=y[1], gun=y[2], yil=y[3]) for i, x, y in zip(buyuk, b, k)], [x[1] for x in b if x[1]] + ([BUYUDU] if buyuk != isim else [])


HAYIR = {"", "none", "no", "na", "skip", "nothing", "nope", "noneplease", "nothanks", "noneneeded", "nonethanks", "noneofthese", "skipthis", "skipplease"}


def yok_mu(t):
    return "".join(c for c in t.casefold() if c.isalnum()) in HAYIR


def serbest(G, t, azami, ek=""):
    """basilacak kisa serbest soz (yer, sarki): yalniz Latin harf, rakam ve siradan noktalama; talimat gibi duran soz basilmaz"""
    t = " ".join(unicodedata.normalize("NFC", t.replace("\u2019", "'").replace("\u2018", "'").replace("\u201c", '"').replace("\u201d", '"').replace("\u2014", " - ").replace("\u2013", "-").replace("\u2026", "...")).split())      # telefonlar uzun tireyi ve uc noktayi kendisi koyar
    if G.talimat(t):
        raise G.Dur("YER_TUTUCU_CEVAP")
    if any(not (c in " -'.,!?&()\":+#;%$" + ek or c.isascii() and c.isdigit() or c.isalpha() and unicodedata.name(c, "").startswith("LATIN")) for c in t):
        raise G.Dur("OZEL_SOZ_HARF")
    if len(t) > azami:
        raise G.Dur("OZEL_SOZ_UZUN")
    return t


def oku_bulusma(G, c):
    """78 Bulusma Karti: 1. kisi musterinin yazdigi ilk kisidir (siralama yok). Son kutu: gun / yer / sarki; "none" = o oge konmaz."""
    renk, c1, c2, burc, ozel = c
    k, not_ = kisi_iki(G, c1, c2, burc, 14)
    gun = yer = sarki = ""
    if not yok_mu(ozel):
        p = next((x for x in (re.split(b, ozel.strip()) for b in (r"\s*\n\s*", r"\s+/\s+", r"\s*/\s*")) if len(x) == 3), None)
        if not p:
            raise G.Dur("OZEL_GUN_YER_SARKI")
        gun, yer, sarki = ("" if yok_mu(x) else x for x in p)
        if gun:
            try:
                T = dogum.tarihler(gun)
            except dogum.Belirsiz as e:
                raise G.Dur(str(e)) from None
            if len(T) != 1 or any(x.isalnum() for x in gun[:T[0][3]] + gun[T[0][4]:]):
                raise G.Dur("OZEL_GUN_YER_SARKI")
            gun = f"{dogum.AY[T[0][0] - 1]} {T[0][1]}"     # kartta yil yazilmaz (her yil ayni gun)
        yer, sarki = (serbest(G, x, 40) if x else "" for x in (yer, sarki))
    o = {f"{a}{n}": v for n, x in enumerate(k, 1) for a, v in (("isim", x["isim"]), ("burc", x["burc"]), ("dogum", f"{dogum.AY[x['ay'] - 1]} {x['gun']}"))}
    not_.append(burc_adi_notu(*((x["burc"], x["isim"]) for x in k)))
    return dict(cift="_".join(sorted(x["burc"].upper() for x in k)), **o, gun=gun, yer=yer, sarki=sarki, mesaj="", dosya_sayisi=4 if renk == "Pure White" else 5, kontrol="; ".join(dict.fromkeys(filter(None, not_)))), renk


def oku_onikiev(G, c):
    """Cift oyunu (Our Twelve Houses): burclar alfabetik, isim burcuyla tasinir; ayni burcta 1. kisi solda. Iki isim farkli olmali."""
    b1, i1, b2, i2, renk = c
    kisi = sorted([(b1, latin_isim(G, i1, 1, 12)), (b2, latin_isim(G, i2, 2, 12))], key=lambda k: k[0])
    if sade(kisi[0][1]) == sade(kisi[1][1]):
        raise G.Dur("OZEL_ISIM_AYNI")
    not_ = [BUYUDU if any(isim_buyuk(k[1]) != k[1] for k in kisi) else "", burc_adi_notu(*kisi)]
    kisi = [(b, isim_buyuk(i)) for b, i in kisi]
    o = {f"{a}{n}": v for n, k in enumerate(kisi, 1) for a, v in zip(("burc", "isim"), k)}
    return dict(cift="_".join(k[0].upper() for k in kisi), **o, mesaj="", dosya_sayisi=5, kontrol="; ".join(filter(None, not_))), renk


CEVAP7 = "7. oyunun cevaplarini (cevap anahtari sayfasi) Etsy'deki cevapla karsilastir"
BUYUDU = "isim tamami kucuk ya da buyuk harfle yazilmisti, bas harfi buyutuldu"


def isim_buyuk(t):
    """tamami kucuk ya da tamami BUYUK yazilmis isim -> bas harfleri buyuk (mary-jane, OLIVIA); karisik yazilan ve 1-2 harfli isim oldugu gibi"""
    h = [c for c in t if c.isalpha()]
    return t if "." in t or not (t == t.lower() or (len(h) > 2 and t == t.upper())) else re.sub(r"[^\W\d_]+", lambda m: m[0][:1].upper() + m[0][1:].lower(), re.sub(r"(?<=\w)'(?=\w)", "'", t))


BAS = r"(?:(?<=^)|(?<=[\s,;/|]))"                           # numara bir sozun icinde degil, basinda
SATIR = r"(?:(?<=^)|(?<=[\n,;/|]))"
NO = re.compile(rf"{BAS}(?:{SATIR}\s*(?:question|answer|no\.?)\s*|[qa#](?=\d))?\(?([1-9])\s*(?:\)|[.:]+(?!\d))|{BAS}#([1-9])(?=\s)|{SATIR}\s*([1-9])\s*-+(?=\s)"
                rf"|{BAS}((?:and\s+)?(?:the\s+)?tie[\s-]*breaker)\s*(?:question|answer)?\s*[:.)\-=]*", re.I)
SUPHE = re.compile(rf"{BAS}\(?([1-9])\s*(?:[.)]|:(?!\d\d)|-+(?=\s))")       # cevabin icinde kalmis, numara olabilecek soz ("Rome 4.2 years", "a 2 - b")


def cevap7(G, t):
    """"1. ... 2. ... Tie-breaker: ..." -> 9 cevap (yazilmayan ""). Numarasiz, sirasi bozuk, numaradan once soz ya da bir cevabin icinde kullanilmamis sonraki numara varsa DUR: hangi cevabin hangi soruya ait oldugu tahmin edilmez."""
    if yok_mu(t):
        return [""] * 9
    t = re.sub(r"^\s*(?:my |our |the )?answers?(?: for game 7)?\s*:?\s*(?=[(#qa]?1)", "", t.strip(), flags=re.I)
    if not re.search(r"(?m)^\s*[1-9]\s*[.:)\-]", t):       # "1 At a party" satirlari: numaralar 1'den birer artiyorsa noktali sayilir
        L = [x for x in t.splitlines() if x.strip()]
        n = [re.match(r"\s*([1-8])\s+(?=[^\W\d])", x) for x in L]
        m = sum(map(bool, n))
        if m > 1 and [int(x[1]) for x in n[:m] if x] == list(range(1, m + 1)) and all(re.match(r"\s*(?:the\s+)?tie", x, re.I) for x in L[m:]):
            t = "\n".join(re.sub(r"^\s*([1-8])\s", r"\1. ", x) if y else x for x, y in zip(L, n))
    m, son = [], 0
    for x in NO.finditer(t):
        n = 9 if x[4] else int(x[1] or x[2] or x[3])
        if n <= son:                                       # sira bozuk ya da ayni numara iki kez
            raise G.Dur("OZEL_CEVAP7")
        m.append((n, x))
        son = n
    if not m or t[:m[0][1].start()].strip():
        raise G.Dur("OZEL_CEVAP7")
    o, var = [""] * 9, {n for n, _ in m}
    for k, ((n, x), y) in enumerate(zip(m, [*(b.start() for _, b in m[1:]), len(t)]), 1):
        c = t[x.end():y].strip(" \t\r\n,;/|")
        if any(int(s[1]) > n and int(s[1]) not in var for s in SUPHE.finditer(c) if s.start()) or (k == len(m) and n < 9 and "\n" in c):      # son cevaba eklenmis numarasiz satir: tarih olabilir
            raise G.Dur("OZEL_CEVAP7")
        o[n - 1] = "" if yok_mu(c) else dizgi(serbest(G, c, 60, "/\n"))
    o[8] = re.sub(r"^on\s+", "", o[8], flags=re.I).rstrip(".").strip()
    return o


def dizgi(t):
    """cevap urunun yazi kuralina gore: kivrik tirnak, sayi araligi "3 to 4", aradaki tire virgul (uretici de ayni duzeltmeyi yapar: istek = basilan metin)"""
    t = re.sub(r'(?<!\d)"([^"]+)"', "\u201c\\1\u201d", t)
    t = re.sub(r'(?<=\d") - (?=\d)', " to ", t)
    return re.sub(r"(?<=\d) - ", " to ", t).replace("\u201d - ", ",\u201d ").replace(" - ", ", ")


def oku_gelinoyun(G, c):
    """Gelin partisi oyunlari: 6 rengin hepsi teslim edilir, renk sorulmaz. 1. kisi yazilan ilk kisidir. Dogum gunleri burcu dogrular ve 7. oyunun iki dogum ayi cevabini doldurur."""
    c1, c2, etkinlik, burc, cevap = c
    k, not_ = kisi_iki(G, c1, c2, burc, 20)
    o = {}
    for n, x in enumerate(k, 1):
        o.update({f"isim{n}": x["isim"], f"burc{n}": x["burc"], f"dogum{n}": f"{dogum.AY[x['ay'] - 1]} {x['gun']}"})
    not_.append(burc_adi_notu(*((x["burc"], x["isim"]) for x in k)))
    q = cevap7(G, cevap)
    if any(q):                                             # hangi cevabin hangi soruya dustugunu insan da gorsun
        not_.append(CEVAP7 + (" (yazilmayan ya da atlanan numara var)" if not all(q[:8]) else ""))
    return dict(cift="_".join(sorted(x["burc"].upper() for x in k)), **o, etkinlik=etkinlik, cevap=q, mesaj="", dosya_sayisi=5, kontrol="; ".join(dict.fromkeys(filter(None, not_)))), None


OKU = {"ikitelefon": oku_ikitelefon, "bulusma": oku_bulusma, "onikiev": oku_onikiev, "gelinoyun": oku_gelinoyun}


def oku(G, k, x, u):
    """KISISEL kalemi -> istek (girdi.oku'nun dondurdugu ortak alanlar + urun, dosya_sayisi, kontrol)"""
    if k.get("kaynak") != "sahte" and not G.acik(f"{u}_acik"):
        raise G.Dur("OZEL_URUN_KAPALI")
    i, renk = OKU[u](G, cevaplar(G, x, u))
    kod, ad = G.RENK[renk.casefold()] if renk else ("", "All_Colors")      # renk sorulmayan urun: butun renkler teslim edilir
    return dict({"kontrol": ""}, **i, urun=u, renk=kod, renk_ad=ad, olcu="-", teslim="dijital", klasik=False, altin=2)


ACIK_ALAN = {"etkinlik", "urun", "renk", "renk_ad", "olcu", "teslim", "cift", "burc1", "burc2", "kontrol", "mesaj"}


def gizli(i):
    """istek -> ekranda maskelenecek sozler: isimler, tarihler, yer ... ve isimlerin dosya adindaki hali (dosya adi hata satirinda gorunebilir)"""
    o = {str(x) for a, v in i.items() if a not in ACIK_ALAN for x in (v if isinstance(v, list) else [v]) if isinstance(x, str) and x.strip()}
    return sorted(o | {x for v in o for x in (re.sub(r"[^A-Za-z0-9]+", "", unicodedata.normalize("NFKD", latin_harf(v))), v.upper()) if len(x) > 1}, key=len, reverse=True)


def kalem(u, cevap):
    """form / sahte siparis: cevaplar SORU sirasinda -> kalem"""
    if u not in SORU or not isinstance(cevap, list) or len(cevap) != len(SORU[u]) or not all(isinstance(c, str) for c in cevap):
        raise ValueError(f"cevaplar: {len(SORU.get(u, []))} metinlik liste olmali (soru sirasiyla)")
    lid = ilan_no(u)
    return {"listing_id": int(lid) if lid.isdigit() else lid, "sku": None, "adet": 1, "varyasyon": [{"ad": s["question_text"], "deger": c} for s, c in zip(SORU[u], cevap)]}
