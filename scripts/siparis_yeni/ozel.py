#!/usr/bin/env python3
"""Kisiye ozel DIJITAL urunlerin siparis girdisi (24 Ara 2026; Serdar 24 Ara 10:23 ve 10:28 "Evet"; hepsi KAPALI). girdi.oku buraya yonlendirir.

- Urun YALNIZ ilan numarasindan taninir: data/pod/ozel_dijital_ids.csv. Ilani henuz acilmamis urunun numarasi yerinde "YOK-<urun>" yazar (yalniz sahte siparis).
- Sorular asagida (SORU) ilandakiyle birebir yazilidir; yayin adimi (dijital_ilan_ac.siparis_hazir) canli planla karsilastirir. Eksik, fazla, tekrarli soru: DUR.
- Gercek siparis yalniz config/siparis_yeni.json "<urun>_acik": true iken uretilir. Belirsiz her cevapta DUR; tahmin yok. Ekrana isim, tarih, cevap yazilmaz.
Bu dosya girdi.py'yi yuklemez (girdi bunu yukler): ortak islevler G ile gelir."""
import csv
import os
import re
import unicodedata
from datetime import date, datetime, timezone
from pathlib import Path

import dogum
import dogum_yeri

ILAN = Path(__file__).resolve().parents[2] / "data" / "pod" / "ozel_dijital_ids.csv"
BURC = "Aries Taurus Gemini Cancer Leo Virgo Libra Scorpio Sagittarius Capricorn Aquarius Pisces".split()
RENK = ["Midnight Blue", "Burgundy Night", "Emerald Night", "Deep Black", "Light Cream", "Pure White"]


def _liste(ad, secenek):
    return {"question_type": "dropdown", "question_text": ad, "required": True, "options": [{"label": s} for s in secenek]}


def _yazi(ad, azami, aciklama):
    return {"question_type": "text_input", "question_text": ad, "required": True, "max_allowed_characters": azami, "instructions": aciklama}


ISIM12 = "Up to 12 characters, spaces included. Latin letters; accents like é, ñ, ü are fine. No numbers or emoji."
TAKVIM_SORU = [_yazi("1st person: name and birthday", 60, "Name up to 12 characters, then the birthday. Example: Olivia, February 27. No birthday? Type only the name."),
               _yazi("2nd person: name and birthday", 60, "Name up to 12 characters, then the birthday. Example: Liam, November 8. No birthday? Type only the name."),
               _yazi("Both zodiac signs", 200, "In the same order as the names. Example: Pisces, Scorpio"),
               _liste("Color", RENK),
               _yazi("Dates and message, or none", 1024, "Number your lines: 1) Day you met or married + year 2) Date + label (14 max) 3) Message (120 max) 4) Cover line (25 max)")]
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
    "dogumraporu": [_yazi("First name for the report", 24, "Exactly as it should appear, up to 24 letters. Example: Olivia"),
                    _yazi("Birth date and time", 60, "Month in words, AM or PM. No time? Write unknown. Example: October 28, 1996, 7:42 PM"),
                    _yazi("City and country of birth", 100, "Add the state for US cities. Example: Chicago, Illinois, USA"),
                    _liste("Color", RENK),
                    _yazi("Gift dedication, or none", 300, "Three short lines: For Olivia, / your message (up to 160 letters) / With love, Mom. No dedication? Write none.")],
    "takvim": TAKVIM_SORU, "takvim_basili": TAKVIM_SORU,
}
BASILI = {"takvim_basili"}                                 # dijital degil: basili teslim edilen kisiye ozel urun
AD = {"ikitelefon": "Two_Phones", "bulusma": "78_Dates", "onikiev": "Twelve_Houses", "gelinoyun": "Shower_Games", "dogumraporu": "Birth_Report", "takvim": "Calendar_2027", "takvim_basili": "Calendar_2027_Print"}                          # teslim klasorundeki kucuk kontrol goruntusunun adi
PDF = {"bulusma", "onikiev", "gelinoyun", "dogumraporu"}                                         # PDF basan urunler: 12 burc simgesinin hepsi + tarayici (pdf_ortam.sh) gerekir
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
    if " " in t and re.search(r"(?i)\b(?:only|just|wife|husband|bday|birthday|nil|aka|n)\b", t) or re.search(r"[^\W\d_]{3,}\.$", t):      # "Just Olivia", "Olivia aka Liv", "Olivia."
        raise G.Dur("OZEL_ISIM_EK")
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


HAYIR = {"", "none", "no", "na", "skip", "nothing", "nope", "noneplease", "nothanks", "noneneeded", "nonethanks", "nonethankyou", "notneeded", "noextradate", "noextradates", "noplace", "nosong", "nodedication", "nomessage", "noneofthese", "skipthis", "skipplease"}


def yok_mu(t):
    return "".join(c for c in t.casefold() if c.isalnum()) in HAYIR


# basilacak soz degil, bize yazilan not: "you pick", "same as above", "none needed", "please write ..."
TALIMAT_SOZ = re.compile(r"^(?:you|u)\s+(?:choose|pick|decide)\b|\bidk\b|^(?:i\s+)?(?:don'?t\s+know|not\s+sure)[.!]*$|\bsame\s+as\b|\bcan\s+it\s+say\b|\b(?:please|pls)\s+(?:write|make|put|print|add|use|keep|don'?t)\b|^(?:please|pls)\b"
                         r"|^(?:write|print|put|say)\s*[:\"]|\bdefault\b|\bwhatever\s+you\s+(?:like|want|think)\b|^(?:no|none|not)\b.{0,14}\b(?:song|place|message|dedication|cover|line|dates?|needed|yet)\b|\bdon'?t\s+(?:have|need|want)\s+(?:one|any|it)\b", re.I)
# cevabin basinda soru basligi ya da numara kalmis: "Song: ...", "(message) ...", "2) ..."
ETIKET = re.compile(r"^[^:=]{0,25}\b(?:message|msg|text|note|quote|cover|title|line|place|song|location|greeting|closing|dedication|answer)\b[^:=]{0,15}[:=]|\((?:message|song|place|location|cover|title)\)|\bcover(?:\s+\w+)?\s*:|^cover\s+line\b|^\(?#?[1-9][.)]\s", re.I)


def serbest(G, t, azami, ek=""):
    """basilacak kisa serbest soz (yer, sarki): yalniz Latin harf, rakam ve siradan noktalama; talimat gibi duran soz basilmaz"""
    t = " ".join(unicodedata.normalize("NFC", t.replace("\u2019", "'").replace("\u2018", "'").replace("\u201c", '"').replace("\u201d", '"').replace("\u2014", " - ").replace("\u2013", "-").replace("\u2026", "...")).split())      # telefonlar uzun tireyi ve uc noktayi kendisi koyar
    if G.talimat(t) or TALIMAT_SOZ.search(t) or ETIKET.search(t):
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
        if not p or any("\n" in x for x in p):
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
    if re.search(r"[^\W\d_][.,;][1-9][.)]", t):            # "Coffee shop.2. Liam": bitisik numara okunmaz
        raise G.Dur("OZEL_CEVAP7")
    m, son = [], 0
    for x in NO.finditer(t):
        n = 9 if x[4] else int(x[1] or x[2] or x[3])
        if n <= son:                                       # sira bozuk ya da ayni numara iki kez
            raise G.Dur("OZEL_CEVAP7")
        m.append((n, x))
        son = n
    if not m or t[:m[0][1].start()].strip():
        raise G.Dur("OZEL_CEVAP7")
    N_ = [(n, x) for n, x in m if n < 9]                   # cumle icindeki sayi ("a table for 2. It was fun") numara sayilmasin; tek satirda noktali numara yalniz sekizi de varsa kesin
    satirda = [not t[:x.start()].strip() or t[len(t[:x.start()].rstrip()):x.start()].count("\n") > 0 for _, x in N_]
    im = {re.sub(r"[\s(\d]", "", x[0]).casefold() for _, x in N_}      # numaranin bicimi: ".", ")", "#", "q."
    acik = len(im) == 1 and min(im)[:1] in ("#", "q")      # "#1 ... #2 ...", "Q1. ... Q2. ...": cumle icindeki sayiyla karismaz
    if len(im) > 1 and not all(satirda) or any(satirda[1:]) and not all(satirda):
        raise G.Dur("OZEL_CEVAP7")
    for (_, a), (n, x), s_ in zip(N_, N_[1:], satirda[1:]):
        once = t[a.end():x.start()]
        z = re.search(r"([^\W\d_]+)\s*$", once)
        if once.count("(") > once.count(")") or not s_ and not acik and z and not yok_mu(once.strip()) and (z[1].casefold() in ARA_SOZ or AY_SONU.search(once) or ")" not in x[0] and [k for k, _ in N_] != list(range(1, 9))):
            raise G.Dur("OZEL_CEVAP7")
    o, var = [""] * 9, {n for n, _ in m}
    for k, ((n, x), y) in enumerate(zip(m, [*(b.start() for _, b in m[1:]), len(t)]), 1):
        c = t[x.end():y].strip(" \t\r\n,;/|")
        c = re.sub(r"^(?:is|was)\s+", "", c, flags=re.I) if n == 9 else c
        if n < 9 and (n + 1 not in var and n < 8 and re.search(rf"(?<![\w.,:'])[#q]?{n + 1}(?![\w:%]|[.,]\d)", c, re.I) or re.search(r"(?i)^(?:where|who|what|how|when)\b.*[?:]|\bfor(?: the)?$", c)):      # "Coffee shop, 2 Liam"; sorunun kendisi
            raise G.Dur("OZEL_CEVAP7")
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


ITHAF_BAS, ITHAF_SON = re.compile(r"(for|to|dear|dearest|my dear(est)?)\b.*", re.I), re.compile(r"(with (all )?(my |our )?love|(all )?(my |our )love|love|lots of love|from|yours|xoxo|xo|always|forever)\b.*", re.I)


def hitap_mi(t):
    """"For Olivia,", "To my dear sister," ya da "For Olivia" (yalniz isim); "To the moon" degil"""
    x = ITHAF_BAS.fullmatch(t)
    return bool(x and len(t) <= 40 and (t[-1] in ",:" or re.fullmatch(r"(?i:for|to|dear|dearest)(?:\s+(?i:my|our|dear|and|&)|\s+[^\W\d_][\w'.-]*){1,4}", t) and t.split()[-1][0].isupper() and not re.search(r"(?i)\b(?:the|a|always|ever|be)\b", t)))


def ithaf(G, t):
    """"For Olivia, / mesaj / With love, Mom" -> [bas, mesaj, son] ya da []. Uc parca yazildigi sirada; tek parca = mesaj; iki parcada hangisinin eksik oldugu acik degilse DUR."""
    if yok_mu(t):
        return []
    p = [x for x in (x.strip() for x in t.splitlines()) if x and x != "/"]
    if len(p) == 1:
        p = [x.strip() for x in re.split(r"\s/\s|/(?=\s)|(?<=\s)/|(?<=,)/", p[0]) if x.strip()]
        if len(p) > 1 and any("/" in x for x in p):        # "For Olivia,/You are my star/With love, Mom"
            raise G.Dur("OZEL_ITHAF")
    p = [re.sub(r"^/\s*|\s*/$", "", x) for x in p]         # satir sonuna konmus ayirac
    if len(p) == 2:
        bas, son = hitap_mi(p[0]), bool(ITHAF_SON.fullmatch(p[1]) and len(p[1]) <= 40)
        if bas == son:
            raise G.Dur("OZEL_ITHAF")
        p = [*p, ""] if bas else ["", *p]
    elif len(p) == 1:
        if re.match(r"(for|to|dear|dearest)\b[^,:]{1,30}[,:]", p[0], re.I) and re.search(r"[,.!?]\s*(with (all )?(my |our )?love|(all )?(my |our )love|love|lots of love|from|yours|hugs|kisses|xoxo|xo|always|forever)\b[^.!?]{0,30}[.!]?$", p[0], re.I) or re.search(r"(?:^|\s)[1-3][).]\s", p[0]):
            raise G.Dur("OZEL_ITHAF")                      # tek satirda hitap + kapanis: satirlarin nerede ayrildigi belli degil
        p = ["", p[0], ""]
    if len(p) != 3 or p[0] and p[2] and (not hitap_mi(p[0]) and not re.fullmatch(r"[^\W\d_][\w'. -]{0,30},", p[0]) or hitap_mi(p[1]) or not ITHAF_SON.fullmatch(p[2]) and len(p[2].split()) > 3):       # uc satir hitap / mesaj / kapanis sirasinda degil
        raise G.Dur("OZEL_ITHAF")
    p = [serbest(G, x, n, "/") if x else "" for x, n in zip(p, (40, 160, 40))]
    if any(yok_mu(x) for x in p if x):
        raise G.Dur("OZEL_ITHAF")
    return p


def bugun():
    """raporun hazirlandigi gun ("sonraki on iki ay" bundan sayilir). Son kontrol siparisi yeniden okurken uretimin gununu verir."""
    return date.fromisoformat(os.environ.get("OZEL_BUGUN") or datetime.now(timezone.utc).date().isoformat())


def dogan(G, tarih, saat, y):
    """yetiskin mi, saat o gun o yerde var mi"""
    b = bugun()
    if b.year - tarih.year - ((b.month, b.day) < (tarih.month, tarih.day)) < 18:
        raise G.Dur("OZEL_YAS")
    dogum_yeri.saat_denetle(tarih, saat, y)


def oku_dogumraporu(G, c):
    """Dogum haritasi raporu: tek kisi. Saat "unknown" ise saatsiz rapor. Yer, sehir tablosunda TEK yere uymali."""
    isim, zaman, yer, renk, it = c
    ad = latin_isim(G, isim, 1, 24)
    try:
        tarih, saat = dogum_yeri.zaman(zaman)
        y = dogum_yeri.yer(yer)
        dogan(G, tarih, saat, y)
    except dogum.Belirsiz as e:
        raise G.Dur(str(e)) from None
    isim = isim_buyuk(ad)
    return dict(cift="", isim1=isim, tarih=tarih.isoformat(), saat=saat, **y, ithaf=ithaf(G, it), bugun=bugun().isoformat(), mesaj="", dosya_sayisi=2,
                kontrol="; ".join(filter(None, [DOGUM_YERI, BUYUDU if isim != ad else ""]))), renk


TAKVIM = "takvimdeki isim, burc, tarih ve mesaji Etsy'deki cevapla karsilastir"
TNO = re.compile(r"(?:(?<=^)|(?<=[\s,;/|]))\(?([1-4])\s*(?:\)|[.:](?!\d))\s*")
TSUPHE = re.compile(r"(?m)(?:^|(?<=[\s,;/|]))#?[1-9]\s*(?:[).]|:(?!\d\d))(?!\d)|^\s*[1-9]\s*(?:-+\s|\s(?=[^\W\d]))")
AY_SONU = re.compile(r"\b(?:" + "|".join(f"{a}|{a[:3]}|{a[:4]}" for a in dogum.AY) + r")\.?\s*$", re.I)      # "May 3: First kiss": 3 satir numarasi degil, ayin gunu
TARIH_BASI = re.compile(r"(?:" + "|".join(f"{a}|{a[:3]}" for a in dogum.AY if a != "May") + r"|May(?=\.?\s*(?:\d|$)))\b\.?\s*(?!\d{1,2}\b)", re.I)      # "3. June 2022", "4. March First kiss": satir numarasi degil, gun olabilir
AY_BASI = re.compile(r"(?:" + "|".join(f"{a}|{a[:3]}|{a[:4]}" for a in dogum.AY) + r")\b", re.I)
AY_AD = "|".join(f"{a}|{a[:4]}|{a[:3]}" for a in dogum.AY)
ARA_SOZ = set("a an the of or and at in on by to for from with than then all us we our my your his her their number no nr year day date since until till only just about around every these those last next top both are is was were be been age aged turned turning turns".split())      # ardindan gelen rakam satir numarasi olmayabilir: "family of 4."
TARIH_SOZ = re.compile(r"\b(?:we|the|day|date|our|on|of|in|met|first|got|married|wedding|marriage|anniversary|engaged|engagement|since|together|started|dating|is|was|and|or|you|year|became|official|proposal|proposed|marry|relationship|began|(?:mon|tues|wednes|thurs|fri|satur|sun)day)\b", re.I)


def takvim_gun(G, t):
    """metindeki TEK tarih -> (ay, gun, yil ya da None, tarihin disindaki soz). 29 Subat 2027'de yok: musteriye sorulur"""
    try:
        T = dogum.tarihler(t)
    except dogum.Belirsiz as e:
        raise G.Dur(str(e)) from None
    if len(T) != 1:
        raise G.Dur("OZEL_TAKVIM_SATIR")
    ay, gun, yil, b, s = T[0]
    if (ay, gun) == (2, 29):
        raise G.Dur("OZEL_29_SUBAT")
    if re.match(r"\s*(?:(?:-|\u2013|\u2014|to|till|until|&|and|\+|/)\s*\d|['\u2019]\d\d)", t[s:], re.I):       # "May 3-10", "May 3 & 10", "May 3 '23"
        raise G.Dur("OZEL_TAKVIM_SATIR")
    on, ard = re.sub(r"(?i)\s+(?:on|is)\s*:?\s*$", " ", t[:b]), re.sub(r"^\s*[+:=]\s*", " ", t[s:])      # "First kiss on May 3", "May 3 + First kiss"
    return ay, gun, yil, re.sub(r"\s+", " ", on + " " + ard).strip(" ,;:/()-\u2013\u2014.")


def satir_no_mu(G, t, x, son, bas):
    """ay adindan hemen sonra gelen rakam satir numarasi mi (True), ayin gunu mu (False: "2) May 3: First kiss")? Ikisi de olabilirse DUR. son: onceki satirin numarasi, bas: icerigi nerede baslar"""
    a = AY_SONU.search(t[:x.start()])
    if not a:
        return True
    if x[0].strip().endswith(")") and t[bas:a.start()].count("(") > t[bas:a.start()].count(")"):       # "First kiss (May 3)"
        return False
    no, once = int(x[1]), re.split(r"[;\n]", t[bas:a.start()])[-1]
    tarihli, ay = bool(re.search(r"\d", once)), a[0].strip()
    if x[0].strip().endswith(")") or ay.endswith(".") and len(ay) > 5 and (son > 2 or tarihli):      # "in May 4) Year Six"; "We met in December. 4. Year Six"
        return True
    if son in (1, 2) and not tarihli and not re.search(r"\w", once):                               # satir ay adiyla basliyor
        return False
    kalan = re.split(r"[;\n]", t[x.end():])[0]
    if son == 1 and re.match(r"\s*(?:$|\(?2\s*[).:]|,?\s*\d{4}\b)", kalan) or son == 2 and not tarihli and no <= son:      # "1) Married on May 3. 2) ..."
        return False
    raise G.Dur("OZEL_TAKVIM_SATIR")


def takvim_satir(G, t):
    """"1) June 14, 2022 2) May 3 First kiss 3) mesaj 4) kapak satiri" -> {tarih | yildonumu, ozel, mesaj, kapak}. Numarasiz, sirasi bozuk ya da anlasilmayan satirda DUR."""
    if yok_mu(t):
        return {}
    if not any(not AY_SONU.search(t[:x.start()]) for x in TNO.finditer(t)):       # "1 - June 14, 2022" ya da "#1 June 14, 2022" satirlari
        t = re.sub(r"(?m)^\s*(?:#(?=[1-4][\s-])([1-4])[\s-]+|([1-4])\s*-+\s+)", lambda x: f"{x[1] or x[2]}) ", t)
    ayrac, sira = {x[0].strip()[-1] for x in TNO.finditer(t) if not AY_SONU.search(t[:x.start()])}, [int(x[1]) for x in TNO.finditer(t) if not AY_SONU.search(t[:x.start()])]
    m, gun = [], set()                                     # gun: satir numarasi olmayan, ayin gunu olan rakamlarin yeri
    for x in TNO.finditer(t):
        if satir_no_mu(G, t, x, int(m[-1][1]) if m else 0, m[-1].end() if m else 0):
            once = t[m[-1].end() if m else 0:x.start()]
            if len(ayrac) > 1 or once.count("(") > once.count(")"):          # "3) ... family of 4. I love you", "(for 4)": numara gibi duran soz
                raise G.Dur("OZEL_TAKVIM_SATIR")
            if m and x[0].strip()[-1] != ")" and "\n" not in t[len(t[:x.start()].rstrip()):x.start()] and (re.search(r"[^\W\d_]\s*$", once) or int(m[-1][1]) > 2 and re.search(r"\d\s*$", once)):       # tek satirda "3. Baby makes 4. Love you all": numara mi, cumlenin sayisi mi belli degil
                raise G.Dur("OZEL_TAKVIM_SATIR")
            m.append(x)
        else:
            gun.add(x.start(1))
    no = [int(x[1]) for x in m]
    if not m or t[:m[0].start()].strip() or no != sorted(set(no)):
        raise G.Dur("OZEL_TAKVIM_SATIR")
    satirda = ["\n" in t[len(t[:x.start()].rstrip()):x.start()] for x in m[1:]]
    if any(satirda) and not all(satirda):                  # oburleri satir basinda, bu ortada: cumlenin sayisi
        raise G.Dur("OZEL_TAKVIM_SATIR")
    v = {}
    for x, y in zip(m, [*(b.start() for b in m[1:]), len(t)]):
        c = t[x.end():y].strip(" \t\r\n,;/|")
        for k in set(range(int(x[1]) + 1, 5)) - set(no):  # yazilmamis bir satirin numarasi tek basina duruyor: "I love you 4 - Our Year"
            if re.search(rf"(?<![\w.,:'])#?{k}(?![\w:%]|[.,]\d)", re.sub(rf"(?i)\b(?:{AY_AD})\.?\s+\d+(?:st|nd|rd|th)?\b|\b\d+(?:st|nd|rd|th)?\s+(?:of\s+)?(?:{AY_AD})\b|\d+[/.-]\d+(?:[/.-]\d+)?", "", c) if int(x[1]) < 3 else c):
                raise G.Dur("OZEL_TAKVIM_SATIR")
        n, b = int(x[1]), t.index(c, x.end())
        S_ = [z for z in TSUPHE.finditer(c) if z.start() or not re.match(r"[1-9]\s+(?=[^\W\d])", c) or n < 3 and not AY_BASI.match(c[1:].lstrip())]      # "1) 5 June 2022", "3) 5 years down": satirin numarasi zaten okundu
        if any(b + z.start() + re.search(r"\d", z[0]).start() not in gun and not (re.search(r"[5-9]", z[0]) and AY_SONU.search(c[:z.start()])) for z in S_) or ("\n" in c and n != 2) \
                or n > 2 and (re.search(r"(?<!\d)[1-4][).](?!\d)", c) or not x[0].strip().endswith(")") and TARIH_BASI.match(c)):
            raise G.Dur("OZEL_TAKVIM_SATIR")
        v[int(x[1])] = "" if yok_mu(c) else c
    for n, k in ((3, r"(?:gift\s+)?message"), (4, r"(?:cover(?:\s+(?:line|text|note))?|line)")):       # "3) Message: I love you": sorunun kendi basligi
        if v.get(n):
            v[n] = re.sub(rf"^{k}\s*:\s*", "", v[n], flags=re.I)
            if not v[n] or n == 4 and re.search(r"(?i)\b(?:cover|pick|choose|whatever)\b", v[n]) or re.match(rf"(?:{k}\s*[-\u2013\u2014=]|please\b|(?:write|print|put)\b)", v[n], re.I) or re.search(r"\(default\)", v[n], re.I):
                raise G.Dur("OZEL_TAKVIM_SATIR")
            v[n] = "" if yok_mu(v[n]) else v[n]
    o = {}
    if v.get(1):
        ay, gun, yil, kalan = takvim_gun(G, v[1])
        if re.search(r"\w", TARIH_SOZ.sub("", kalan)):
            raise G.Dur("OZEL_TAKVIM_SATIR")
        if yil and re.search(r"(?i)\b(?:first|1st)\s+(?:wedding\s+)?anniversary\b", v[1]) or yil == 2027 and not re.search(r"(?i)\b(?:wedding|marry|married|marriage)\b", kalan):
            raise G.Dur("OZEL_TAKVIM_YIL")                 # yil, ilk gunun mu yoksa o yildonumunun mu belli degil
        if yil and not date(1950, 1, 1) <= date(yil, ay, gun) <= date(2027, 12, 31):
            raise G.Dur("OZEL_TAKVIM_YIL")
        o["tarih" if yil else "yildonumu"] = f"{yil}-{ay:02d}-{gun:02d}" if yil else f"{ay:02d}-{gun:02d}"
    if v.get(2):
        o["ozel"] = []
        for p in filter(None, (p.strip() for p in re.split(r"[;\n]", v[2]))):
            ay, gun, _, ad = takvim_gun(G, p)
            ad = serbest(G, re.sub(r"\(\s*\)", "", ad), 200).rstrip(".!,; ")      # takvim programi da ayni noktalamayi basmaz
            if ":" in ad or re.search(r"(?i)^(?:is|was|to|and|or|on|at|in|for|[&+=\d'-])\b|^[&+='-]|\b(?:on|is|in|at|to|and|of|the|was|or)$|[&+=-]$", ad):       # tarihin yanindan kalmis baglac: "is our dog day"
                raise G.Dur("OZEL_TAKVIM_SATIR")
            if not ad or ")" in ad:                        # ayirt edilemeyen satir numarasi
                raise G.Dur("OZEL_TAKVIM_SATIR")
            if len(ad) > 14:
                raise G.Dur("OZEL_SOZ_UZUN")
            o["ozel"].append({"gun": f"{ay:02d}-{gun:02d}", "ad": ad})
    for n, a, k in ((3, "mesaj", 120), (4, "kapak", 25)):
        if v.get(n):
            o[a] = serbest(G, v[n], k, "/")
    return o


def takvim_isim(t):
    """takvim programinin isim kurali (isim_duzelt) ile ayni: sondaki nokta basilmaz ("John Jr."), "AL" -> "Al"; DJ, JP, AJ ve "J.R." oldugu gibi. Kontrol basilanla ayni sozu arar"""
    t = " ".join(t.split())
    if not re.fullmatch(r"(?:[^\W\d_]\.)+", t):
        t = t.rstrip(".")
    return t.capitalize() if re.fullmatch(r"[A-Z]{2}", t) and t[1] != "J" and set(t) & set("AEIOUY") else t


def oku_takvim(G, c):
    """2027 cift takvimi (dijital ve basili ayni 5 soru). Isim burcuyla tasinir: alfabetik ilk burc solda; ayni burcta 1. kisi solda. Dogum gunu istege baglidir."""
    k, buyudu = [], False
    for n, t in enumerate(c[:2], 1):
        try:
            tarihli = bool(dogum.tarihler(t))
            ad, ay, gun, yil = dogum.isim_tarih(t) if tarihli else (re.sub(r"[\s,;]*\b(?:no|unknown|none|skip)?\s*(?:birthday|birth ?date)?\s*$", "", t, flags=re.I) if re.search(r"(?i)[,;]\s*(?:no birthday|none|unknown|skip)\s*$", t) else t.strip(" ,;"), None, None, None)
        except dogum.Belirsiz as e:
            raise G.Dur(str(e)) from None
        if (ay, gun) == (2, 29):
            raise G.Dur("OZEL_29_SUBAT")
        ad = takvim_isim(ad)
        if re.search(r"(?i)(?:\s(?:skip|no|none|nope|unknown|n/?a|blank|empty|tb[ad]|idk|later|not sure)|[\s,]-)\.?$", ad):       # "Olivia Skip": dogum gunu yok demek istemis olabilir, isim degil
            raise G.Dur("OZEL_TAKVIM_ISIM")
        ad = latin_isim(G, ad, n, 12)
        buyudu |= isim_buyuk(ad) != ad
        k.append((isim_buyuk(ad), ay, gun, yil))
    if sade(k[0][0]) == sade(k[1][0]):
        raise G.Dur("OZEL_ISIM_AYNI")
    try:
        b = dogum.burclar(c[2], k)
    except dogum.Belirsiz as e:
        raise G.Dur(str(e)) from None
    s = takvim_satir(G, c[4])
    if sum(x[1] is not None for x in k) + len(s.get("ozel", [])) + ("tarih" in s or "yildonumu" in s) > 4:
        raise G.Dur("OZEL_TAKVIM_COK_TARIH")
    kisi = sorted(((x[0].upper(), y[0], f"{y[1]:02d}-{y[2]:02d}" if y[1] else "") for x, y in zip(b, k)), key=lambda x: x[0])
    o = {f"{a}{n}": v for n, x in enumerate(kisi, 1) for a, v in zip(("burc", "isim", "dogum"), (x[0].capitalize(), *x[1:]))}
    not_ = [TAKVIM, *(x[1] for x, y in zip(b, k) if y[1]), BUYUDU if buyudu else "", burc_adi_notu(*((x[0], x[1]) for x in kisi))]
    return dict(cift="_".join(x[0] for x in kisi), **o, takvim=s, mesaj=s.get("mesaj", ""), kontrol="; ".join(dict.fromkeys(filter(None, not_)))), c[3]


def oku_takvim_d(G, c):
    i, renk = oku_takvim(G, c)
    return dict(i, dosya_sayisi=2 if renk in ("Light Cream", "Pure White") else 4), renk


def oku_takvim_b(G, c):
    i, renk = oku_takvim(G, c)
    return dict(i, dosya_sayisi=26, teslim="baski"), renk


DOGUM_YERI = "kapaktaki dogum yeri, tarih ve saati Etsy'deki cevapla karsilastir"


OKU = {"ikitelefon": oku_ikitelefon, "bulusma": oku_bulusma, "onikiev": oku_onikiev, "gelinoyun": oku_gelinoyun, "dogumraporu": oku_dogumraporu, "takvim": oku_takvim_d, "takvim_basili": oku_takvim_b}


def oku(G, k, x, u):
    """KISISEL kalemi -> istek (girdi.oku'nun dondurdugu ortak alanlar + urun, dosya_sayisi, kontrol)"""
    if k.get("kaynak") != "sahte" and not G.acik(f"{u}_acik"):
        raise G.Dur("OZEL_URUN_KAPALI")
    i, renk = OKU[u](G, cevaplar(G, x, u))
    kod, ad = G.RENK[renk.casefold()] if renk else ("", "All_Colors")      # renk sorulmayan urun: butun renkler teslim edilir
    return dict({"kontrol": "", "teslim": "dijital"} | i, urun=u, renk=kod, renk_ad=ad, olcu="-", klasik=False, altin=2)


ACIK_ALAN = {"etkinlik", "urun", "renk", "renk_ad", "olcu", "teslim", "cift", "burc1", "burc2", "kontrol", "mesaj", "bugun", "tz"}


def _duzle(v):
    return [y for x in (v.values() if isinstance(v, dict) else v) for y in _duzle(x)] if isinstance(v, (list, dict)) else [v]


def gizli(i):
    """istek -> ekranda maskelenecek sozler: isimler, tarihler, yer ... ve isimlerin dosya adindaki hali (dosya adi hata satirinda gorunebilir)"""
    o = {str(x) for a, v in i.items() if a not in ACIK_ALAN for x in _duzle(v) if isinstance(x, str) and x.strip()}
    return sorted(o | {x for v in o for x in (re.sub(r"[^A-Za-z0-9]+", "", unicodedata.normalize("NFKD", latin_harf(v))), v.upper()) if len(x) > 1}, key=len, reverse=True)


def kalem(u, cevap):
    """form / sahte siparis: cevaplar SORU sirasinda -> kalem"""
    if u not in SORU or not isinstance(cevap, list) or len(cevap) != len(SORU[u]) or not all(isinstance(c, str) for c in cevap):
        raise ValueError(f"cevaplar: {len(SORU.get(u, []))} metinlik liste olmali (soru sirasiyla)")
    lid = ilan_no(u)
    return {"listing_id": int(lid) if lid.isdigit() else lid, "sku": None, "adet": 1, "varyasyon": [{"ad": s["question_text"], "deger": c} for s, c in zip(SORU[u], cevap)]}
