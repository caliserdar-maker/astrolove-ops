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
import types
import unicodedata
from pathlib import Path

KOK = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(KOK / "scripts" / "siparis_onizle"))
from kesit_olcum import alan_tekrarli, isim_degerleri, isim_etiketi_kanonik  # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parent))
import ozel  # noqa: E402  (kisiye ozel dijital urunler)

POSTER_ILAN = KOK / "data" / "pod" / "pod78_ids.csv"
DIJITAL_ILAN = KOK / "data" / "pod" / "dijital78_ids.csv"
TEK_ILAN = KOK / "data" / "pod" / "tek_burc12_ids.csv"       # burc: ilanlari acan kosularin kayitlari (20 Ara; Koc ve Boga poster: canli ilan metni + baglandigi dijital ilan)
ANA_ILAN = KOK / "data" / "pod" / "ana_ilan_ids.csv"          # "istedigin iki burc" ilanlari (cift ilanin degil, alicinin secimi); ilan acilana kadar BOS
SET_ILAN = KOK / "data" / "pod" / "set_ilan_ids.csv"          # poster setleri (1 siparis = 3 baski dosyasi)
HAYVAN_ILAN = KOK / "data" / "pod" / "hayvan_ilan_ids.csv"    # kedi ve kopek posterleri (hayvan, istenirse sahibiyle)
AYAR = KOK / "config" / "siparis_yeni.json"
RENK = {"midnight blue": ("MB", "Midnight_Blue"), "burgundy night": ("BN", "Burgundy_Night"), "emerald night": ("EN", "Emerald_Night"),
        "deep black": ("DB", "Deep_Black"), "light cream": ("LC", "Light_Cream"), "pure white": ("PW", "Pure_White")}
OLCU = ("5x7", "8x10", "11x14", "12x16", "12x18", "16x20", "16x24", "18x24", "20x30", "24x30", "24x36", "A4", "A3", "A2")
ISIM_AZAMI, MESAJ_AZAMI = 11, 35
KLASIK_MESAJ = "Two Signs, One Bond"
ISTENMEDI = "not requested on this item."      # Etsy'nin bos birakilan kisisellestirme icin yazdigi metin
YER_TUTUCU = set("""na nana none no null nil tbd tba test same name noname nonames yourname names notsure blank leaveblank leaveitblank leaveempty empty nothing notext
    nothanks nothankyou message nomessage yourmessage nomessageplease noneplease seenote seenotes seemessage seeabove asabove seebelow notneeded notapplicable""".split())
# tek burc kutulari, cift posterde mesaj ve birden cok kelimeli isim ("Skip" gercek bir addir): "please" / "just" / "thanks" atilip bakilir; basilmaz, insana sorulur
TALIMAT = YER_TUTUCU | set("""optional nodate nobirthday nobirthdate nobirthdayplease nonote nonotes nowords nowriting nolettering noline notitle noinitials sign signonly thesign thesignonly onlythesign onlysign
    symbolonly thesymbol onlythesymbol posteronly theposter onlyposter print printonly theprint withoutname withouttext withoutnote withoutnames nothingelse leaveoff leaveout omit skip skipthis keepblank keepempty
    keepitblank blankspace emptyspace birthdate birthday date note shortnote yournote yourbirthdate donotinclude dontinclude dontadd nothinghere
    sameasphoto sameaspicture sameaslisting sameasshown asshown asinphoto asinthephoto swapnames swapthenames switchnames switchthenames
    sameasthephoto sameasthepicture sameasinphoto sameasinpicture sameasinthephoto sameasinthepicture sameasthelisting aspictured asinpicture asinthepicture sameaspictured
    noquote notextplease withoutmessage withoutquote donotaddtext dontaddtext idontwantmessage iwouldlikenomessage seemymessage default surpriseme yourchoice""".split())
RENK_ALAN, OLCU_ALAN, MESAJ_ALAN = ("Primary color", "Color"), "Size", "Your message"
# tek burc poster ilani (canli okuma 23 Ara): renk IKI yerde sorulur; isim ve not istege bagli
BURCLAR = "ARIES TAURUS GEMINI CANCER LEO VIRGO LIBRA SCORPIO SAGITTARIUS CAPRICORN AQUARIUS PISCES".split()
# ana ilan sorulari (23 Ara plani; ilan henuz yok, gercek sipariste gelen yazim OLCULMEDI): (burc, isim) x 2, kucuk harf
ANA_KISI = (("1st person: zodiac sign", "1st person: name"), ("2nd person: zodiac sign", "2nd person: name"))
SET_MESAJ, SET_OLCU = "Center message", ("8x10", "11x14", "12x16", "12x18", "16x20", "16x24", "18x24")   # yalniz 3'lu sette mesaj var; boylar iki sette ayni (3'lu 4647162792, 23 Ara; 2'li 4647261837: taslagin canli okumasi 23 Ara)
SET_PANO = {3: ("Left", "Center", "Right"), 2: ("Left", "Right")}
SET_ONIZLEME, SET_DUVAR = (1000, 80), (205, 203, 200)      # onizleme: pano eni, ara; duvar rengi
SAHIP_YOK = {f"{a}{b}" for a in ("just", "justmy", "only", "onlymy", "nojustmy", "my", "the", "") for b in ("cat", "dog", "pet")} | {"noowner", "notadded", "owner", "myself", "me"}
HAYVAN = {"KEDI": "cat", "KOPEK": "dog"}                    # siparis formu 23 Ara; gercek sipariste gelen yazim OLCULMEDI
TEK_RENK, TEK_ISIM, TEK_NOT = "Background Color", "Name (Optional)", "Optional Birth Date or Short Note"
TEK_DIJITAL_OLCU = "5_Oran"                                  # tek burc dijital: boy sorulmaz, 5 oran birlikte


class Dur(Exception):
    pass


FORMLA = "dogrusunu siparis-yeni formuna (kaynak: degisken, ayni siparis no) yaz"
SOR = "musteriye sor (mesaji Serdar gonderir), cevabi siparis-yeni formuna (kaynak: degisken, ayni siparis no) yaz"
YAPILACAK = {      # duran siparis icin tek cumle: ne yapilacak. Deger (isim, mesaj) yazilmaz
    "KALEM_SAYISI": "sipariste birden cok urun var (ya da urun okunamadi): Etsy'de siparise bak, her urunu ayri formla uret (kaynak: degisken, ayni siparis no); onceki kosu bitince "
                    "sonrakini baslat, 2. urunden itibaren yeniden_uret isaretli",
    "ADET": "ayni posterden 1'den fazla istenmis ya da adet okunamadi: Etsy'de siparise bak, " + FORMLA + "; dosya hepsi icin bir kez uretilir, kac tane basilacagi basicida girilir",
    "SAHIP_SECILDI_AMA_ADI_YOK": "musteri sahip burcunu secmis ama adini yazmamis: adi " + SOR,
    "SAHIP_ISTENMEDI_AMA_ADI_YAZILMIS": "musteri sahip istemedigini secmis ama ad yazmis: hangisini istedigini " + SOR,
    "ISIM_YA_DA_NOT_ALANI_YOK": "Etsy isim ya da not kutusunu gondermedi (musteri bos birakinca boyle olur): Etsy'de siparise bak, " + FORMLA + " (2. burc \"-\"); not bossa bos birak, "
                                "dijital ilanda boyu \"-\" birak; isim bossa ilan aciklamasina bak: \"leave both boxes empty\" yaziyorsa isim kutusunu da bos birak, yazmiyorsa burc adini yaz",
    "TEK_BURC_ISIM_BOS": "musteri isim yazmamis: siparis-yeni formunu doldur (kaynak: degisken, ayni siparis no, 2. burc \"-\"); ilan aciklamasinda \"leave both boxes empty\" yaziyorsa isim kutusunu bos birak, yazmiyorsa burc adini yaz",
    "ISIM_VE_NOT_AYNI_BURC_ADI": "isim ve not ayni burc adi: hangisinin yazilacagini " + SOR,
    "RENK_IKI_YERDE_FARKLI": "musteri iki yerde farkli renk secmis: hangisini istedigini " + SOR,
    "KISISELLESTIRME_EKSIK": "bir isim ya da mesaj eksik: Etsy'de siparise bak, eksik olani " + SOR,
    "YER_TUTUCU_CEVAP": "isim ya da mesaj yerine \"none\", \"blank\" gibi bir cevap yazilmis: Etsy'de siparise bak, ne istendigini " + SOR,
    "MESAJ_ALANI_YOK": "Etsy mesaj kutusunu gondermedi (musteri bos birakinca boyle olur): Etsy'de siparise bak, " + FORMLA + "; musteri hicbir sey yazmadiysa iki isim ve mesaj kutusunu bos birak",
    "BURC_SECIMI_YOK_YA_DA_TANINMADI": "burc secimi okunamadi: Etsy'de siparise bak, " + FORMLA,
    "RENK": "renk okunamadi ya da secilen eski renk yeni tasarimda yok: Etsy'de siparise bak, renk formda varsa " + FORMLA + "; yoksa 6 renkten hangisini istedigini musteriye sor (mesaji Serdar gonderir)",
    "OLCU": "boy okunamadi ya da bu tasarimda yok: Etsy'de siparise bak, boy bu urunde satiliyorsa " + FORMLA + " (24x30 yalniz cift posterinde, sette 7 boy var); satilmiyorsa hangi boyu istedigini musteriye sor (mesaji Serdar gonderir)",
    "OZEL_CEVAP_EKSIK": "sorulardan birinin cevabi gelmemis ya da bos: Etsy'de siparise bak, eksik cevabi " + SOR,
    "OZEL_SECIM_TANINMADI": "listeden secilen burc ya da renk okunamadi: Etsy'de siparise bak, " + FORMLA,
    "OZEL_ISIM_HARF": "isimde bu tasarimda yazilamayan harf, rakam ya da isaret var: isim nasil yazilsin, " + SOR,
    "OZEL_ISIM_AYNI": "iki kisinin adi ayni: birine hangi kisa ad yazilsin, " + SOR,
    "OZEL_TARIH_IKI_TURLU": "tarih iki turlu okunuyor (or. 3/8: 8 Mart mi, 3 Agustos mu): ayi yaziyla " + SOR,
    "OZEL_TARIH_YOK": "takvimde olmayan bir gun yazilmis: dogru tarihi " + SOR,
    "OZEL_TARIH_OKUNMADI": "kutuda bir isim ve bir tarih okunamadi: Etsy'de siparise bak; acikca anlasiliyorsa isim ve tarihi (Olivia, October 28) " + FORMLA + "; degilse " + SOR,
    "OZEL_BURC_YAZISI": "iki burc cevabi kesin okunamadi: Etsy'de siparise bak; acikca anlasiliyorsa (Olivia Scorpio, Liam Pisces) " + FORMLA + "; degilse " + SOR,
    "OZEL_BURC_TARIH_UYMUYOR": "yazilan burc o dogum gununde olamaz: dogum gunu mu burc mu yanlis, " + SOR,
    "OZEL_BURC_HESAP": "dogum gunu iki burcun sinirinda ve musteri burcunu yazmamis: dogum yili, saati ve yerini " + SOR,
    "OZEL_GUN_YER_SARKI": "ozel gun, yer ve sarki kutusu uc parcaya ayrilamadi: Etsy'de siparise bak; acikca anlasiliyorsa (June 14 / Chicago / none) " + FORMLA + "; degilse " + SOR,
    "OZEL_CEVAP7": "7. oyunun cevaplari numarali okunamadi: Etsy'de siparise bak; acikca anlasiliyorsa (1. At a party 2. Liam ... Tie-breaker: June 14, 2022) " + FORMLA + "; degilse " + SOR,
    "OZEL_SOZ_HARF": "yazilan cevaplardan birinde bu tasarimda yazilamayan harf ya da isaret var: nasil yazilsin, " + SOR,
    "OZEL_SOZ_UZUN": "yazilan cevaplardan biri fazla uzun (sinir ilandaki soruda yazar): kisa hali nasil yazilsin, " + SOR,
    "OZEL_YER_ULKE_YOK": "dogum yerinde ulke (ABD'de eyalet) yazmiyor ya da okunamadi: sehir, eyalet ve ulkeyi " + SOR,
    "OZEL_YER_BULUNMADI": "yazilan dogum yeri sehir listesinde bulunamadi: en yakin sehri (eyalet ve ulkesiyle) " + SOR,
    "OZEL_YER_IKI_TURLU": "o ulkede ya da eyalette ayni adli birden fazla yer var: hangisi oldugunu (ilce, bolge ya da en yakin buyuk sehir) " + SOR,
    "OZEL_YER_KUTUP": "dogum yeri kutup dairesinde: ev hesabi bu enlemde yapilmaz; siparis konusuna yaz",
    "OZEL_SAAT_YOK": "dogum saati yazilmamis: saati (AM / PM ile) ya da bilinmiyorsa unknown yazmasini " + SOR,
    "OZEL_SAAT_OKUNMADI": "dogum saati okunamadi: saati AM / PM ile " + SOR,
    "OZEL_SAAT_IKI_TURLU": "dogum saatinin ogleden once mi sonra mi oldugu belli degil ya da musteri emin degil: saati AM / PM ile (bilinmiyorsa unknown) " + SOR,
    "OZEL_SAAT_YAZ_SAATI": "o gece o yerde saatler degisti, yazilan saat yok ya da iki kez yasandi: dogum belgesindeki saati " + SOR,
    "OZEL_SAAT_1967": "1967 oncesi ABD dogumu: yaz saati sehirden sehre degisiyordu, elle bakilmali; siparis konusuna yaz",
    "OZEL_SAAT_GEREK": "saat bilinmiyor ama o gun Gunes ya da bir gezegen burc degistiriyor: yaklasik saati (sabah, ogleden sonra) " + SOR,
    "OZEL_TARIH_YIL_YOK": "dogum yili yazilmamis: tam tarihi " + SOR,
    "OZEL_TARIH_ESKI": "1920 oncesi dogum: bu rapor o yillari hesaplamaz; siparis konusuna yaz",
    "OZEL_YAS": "yazilan dogum tarihine gore kisi 18 yasindan kucuk (ilanda 18 yas siniri var) ya da yil yanlis: dogum yilini " + SOR,
    "OZEL_ITHAF": "ithaf uc satira (ilk satir / mesaj / son satir) ayrilamadi: Etsy'de siparise bak; acikca anlasiliyorsa (For Olivia, / mesaj / With love, Mom) " + FORMLA + "; degilse " + SOR,
    "OZEL_29_SUBAT": "tarihlerden biri 29 Subat, 2027'de bu gun yok: takvimde 28 Subat'a mi 1 Mart'a mi yazilsin, " + SOR,
    "OZEL_ISIM_EK": "isim kutusunda isimden baska soz ya da nokta var: Etsy'de siparise bak; ismi " + FORMLA + "; degilse " + SOR,
    "OZEL_TAKVIM_ISIM": "isim kutusunun sonunda skip / none / unknown yaziyor, isme karisabilir: Etsy'de siparise bak; ismi " + FORMLA + "; degilse " + SOR,
    "OZEL_TAKVIM_SATIR": "tarih ve mesaj satirlari numarali okunamadi: Etsy'de siparise bak; acikca anlasiliyorsa (1) June 14, 2022 2) May 3, First kiss 3) mesaj 4) kapak satiri) " + FORMLA + "; degilse " + SOR,
    "OZEL_TAKVIM_YIL": "tanisma ya da evlilik yili 1950 ile 2027 arasinda degil: dogru yili " + SOR,
    "OZEL_TAKVIM_COK_TARIH": "dorttan cok ozel tarih yazilmis (takvime en cok 4 sigar): hangileri kalsin, " + SOR,
    "OZEL_IKI_ISIM": "tek isim kutusunda iki isim yazilmis gibi: hangi ismin basilacagini " + SOR,
    "ILAN_BILINMIYOR": "bu ilan yeni siparis sisteminde yok: siparis konusuna ilan adini yaz",
}


def yapilacak(neden):
    """DUR nedeni -> insanin yapacagi tek is (tek cumle)"""
    if neden in YAPILACAK:
        return YAPILACAK[neden]
    if neden.endswith("_KAPALI"):
        return "bu urunun siparis yolu kapali: acilmasi Serdar'in onayini ister, siparis konusuna yaz"
    if neden.startswith("OZEL_ISIM") and neden.endswith("_UZUN"):
        return "isim bu urun icin fazla uzun (sinir ilandaki soruda yazar): kisa halini ya da takma adi " + SOR
    if neden.endswith("_UZUN"):
        return "isim ya da mesaj sigmayacak kadar uzun (isim 11, mesaj 35 karakter): kisa halini " + SOR
    if neden.endswith("GORUNMEZ_KARAKTER"):
        return "yazida satir sonu ya da gorunmez karakter var: Etsy'de siparise bak, " + FORMLA
    return "siparis beklenmeyen bicimde geldi: dosya uretilmedi, siparis konusuna bu hata adini yaz"


def hayvan_soru(h):
    """kedi / kopek ilaninin sorulari: (hayvanin burcu, hayvanin adi, sahip secimi, sahip adi)"""
    return f"Your {HAYVAN[h]}'s zodiac sign", f"Your {HAYVAN[h]}'s name", "Add the owner? Choose their sign", "Owner's name (only if you add the owner)"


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


def talimat(t):
    t = re.sub(r"\bn\s*/\s*a\b", "na", t.casefold())
    s = re.sub(r"[^a-z0-9 ]", "", re.sub(r"[/\-–—]", " ", t)).split()
    return yer_tutucu(t) or "".join(k for k in s if k not in ("please", "pls", "just", "thanks", "thank", "you", "a", "an", "it", "this", "any")) in TALIMAT


def ilan(lid):
    """ilan no -> (cift, teslim); tek burc ilaninda (burc, teslim): adinda "_" yok. Birden cok tabloda ya da hicbirinde ise DUR."""
    s = [(r["burc"].strip().upper(), r["teslim"].strip()) for r in csv.DictReader(open(TEK_ILAN, encoding="utf-8")) if r["listing_id"].strip() == str(lid if lid is not None else "").strip()]
    s += [(r["cift"].strip().upper(), tur) for yol, tur in ((POSTER_ILAN, "baski"), (DIJITAL_ILAN, "dijital"))
         for r in csv.DictReader(open(yol, encoding="utf-8")) if r["listing_id"].strip() == str(lid if lid is not None else "").strip()]
    if len(s) != 1:
        raise Dur("ILAN_BILINMIYOR")
    return s[0]


def ana_teslim(lid):
    """ana ilan ise teslim turu, degilse None. Tabloda iki kez ya da bilinmeyen turle varsa DUR."""
    s = [r["teslim"].strip() for r in csv.DictReader(open(ANA_ILAN, encoding="utf-8")) if r["listing_id"].strip() == str(lid if lid is not None else "").strip()]
    if len(s) > 1 or (s and s[0] not in ("baski", "dijital")):
        raise Dur("ANA_ILAN_TABLOSU")
    return s[0] if s else None


def set_ilani(lid):
    """poster setindeki pano sayisi (3 ya da 2); set degilse 0. Tabloda iki kez, taninmayan tur ya da baska tabloda da varsa DUR."""
    lid = str(lid if lid is not None else "").strip()
    s = [(r["set"].strip(), r["teslim"].strip()) for r in csv.DictReader(open(SET_ILAN, encoding="utf-8")) if r["listing_id"].strip() == lid]
    baska = [r for f in (POSTER_ILAN, DIJITAL_ILAN, TEK_ILAN, ANA_ILAN, HAYVAN_ILAN) for r in csv.DictReader(open(f, encoding="utf-8")) if s and r["listing_id"].strip() == lid]
    if s and (len(s) != 1 or s[0] not in (("3", "baski"), ("2", "baski")) or baska):
        raise Dur("SET_ILAN_TABLOSU")
    return int(s[0][0]) if s else 0


def hayvan_ilani(lid):
    """"KEDI" / "KOPEK"; degilse "". Tablo kurallari set_ilani ile ayni."""
    lid = str(lid if lid is not None else "").strip()
    s = [(r["hayvan"].strip(), r["teslim"].strip()) for r in csv.DictReader(open(HAYVAN_ILAN, encoding="utf-8")) if r["listing_id"].strip() == lid]
    baska = [r for f in (POSTER_ILAN, DIJITAL_ILAN, TEK_ILAN, ANA_ILAN, SET_ILAN) for r in csv.DictReader(open(f, encoding="utf-8")) if s and r["listing_id"].strip() == lid]
    if s and (len(s) != 1 or s[0] not in (("KEDI", "baski"), ("KOPEK", "baski")) or baska):
        raise Dur("HAYVAN_ILAN_TABLOSU")
    return s[0][0] if s else ""


def _ben():
    """bu dosyanin islevleri, ozel.py icin (yayin adimi dosyayi sys.modules'a yazmadan yukler)"""
    return types.SimpleNamespace(**globals())


def ozel_dijital(lid):
    """Kisiye ozel dijital urun mu -> {"urun", "sorular"} ya da None. Yayin adimi (scripts/etsy/dijital_ilan_ac.py siparis_hazir) canli sorulari bununla karsilastirir."""
    u = ozel.urun(_ben(), lid)
    return {"urun": u, "sorular": ozel.SORU[u]} if u and u not in ozel.BASILI else None


def ozel_baski(lid):
    """Kisiye ozel BASILI urun mu (2027 basili takvim) -> {"urun", "sorular"} ya da None; basili ilanin yayin adimi icin"""
    u = ozel.urun(_ben(), lid)
    return {"urun": u, "sorular": ozel.SORU[u]} if u in ozel.BASILI else None


def ana_coz(x, teslim=None, mesaj_alan=MESAJ_ALAN):
    """Alicinin iki burcu listeden sectigi kalem -> ayni ciftin kendi ilanindaki kalem (sonraki tum kurallar aynen o yoldan gecer).
    Isim burcuyla birlikte tasinir: alfabetik ilk burc solda; ayni burcta 1. kisi solda. Burc yalniz 12 addan biriyse kabul edilir (tahmin yok)."""
    teslim, v = teslim or ana_teslim(x.get("listing_id")), {}
    for a in x.get("varyasyon") or []:
        if not isinstance(a.get("ad"), str) or not isinstance(a.get("deger"), str):
            raise Dur("ALAN_DEGERI_YOK")
        ad = " ".join(temiz(a["ad"]).split()).casefold()
        if ad in v:
            raise Dur("ALAN_TEKRARLI")
        v[ad] = temiz(a["deger"])
    renk = [a for a in RENK_ALAN if a.casefold() in v]
    if set(v) - {OLCU_ALAN.casefold(), (mesaj_alan or OLCU_ALAN).casefold(), *(a.casefold() for a in RENK_ALAN), *(s for k in ANA_KISI for s in k)}:
        raise Dur("BILINMEYEN_ALAN")
    kisi = []
    for burc, isim in ANA_KISI:
        if v.get(burc, "").upper() not in BURCLAR:
            raise Dur("BURC_SECIMI_YOK_YA_DA_TANINMADI")
        kisi.append((v[burc].upper(), v.get(isim, "")))
    mesaj = v.get(mesaj_alan.casefold(), "") if mesaj_alan else KLASIK_MESAJ      # 2'li sette mesaj sorusu yok: basilmaz
    if not (kisi[0][1] and kisi[1][1] and mesaj):          # bu ilanda uc kutu da zorunlu: bos = okunamamis, klasik surum sayilmaz
        raise Dur("KISISELLESTIRME_EKSIK")
    if olcu_coz(v.get(OLCU_ALAN.casefold(), "")) == "24x30":                      # bu ilanda satilmaz (13 boy)
        raise Dur("OLCU")
    (b1, i1), (b2, i2) = sorted(kisi, key=lambda k: k[0])                          # kararli siralama: ayni burcta form sirasi kalir
    lid = [r["listing_id"].strip() for r in csv.DictReader(open(POSTER_ILAN if teslim == "baski" else DIJITAL_ILAN, encoding="utf-8")) if r["cift"].strip().upper() == f"{b1}_{b2}"]
    if len(lid) != 1:
        raise Dur("CIFT_BULUNAMADI")
    alan = [(OLCU_ALAN, v.get(OLCU_ALAN.casefold(), "")), *((a, v[a.casefold()]) for a in renk), ("Left name", i1), ("Right name", i2), (MESAJ_ALAN, mesaj)]
    return dict(x, listing_id=int(lid[0]), altin=2, varyasyon=[{"ad": a, "deger": html.escape(d)} for a, d in alan])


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
    if ozel.urun(_ben(), x.get("listing_id")):
        return ozel.oku(_ben(), k, x, ozel.urun(_ben(), x.get("listing_id")))
    if set_ilani(x.get("listing_id")):
        return oku_set(k, x)
    if hayvan_ilani(x.get("listing_id")):
        return oku_hayvan(k, x)
    if ana_teslim(x.get("listing_id")):
        if k.get("kaynak") != "sahte" and not acik("ana_ilan_acik"):
            raise Dur("ANA_ILAN_KAPALI")
        x = ana_coz(x)
    cift, teslim = ilan(x.get("listing_id"))
    ham = x.get("varyasyon") or []
    if any(not isinstance(v.get(a), str) for v in ham for a in ("ad", "deger")):
        raise Dur("ALAN_DEGERI_YOK")
    var = [{"ad": temiz(v["ad"]), "deger": temiz(v["deger"])} for v in ham]
    # Etsy'nin tek kutulu bicimi: "Personalization" = "Not requested on this item." -> musteri acikca istememis
    istenmedi = [v for v in ham if temiz(v["ad"]).casefold() == "personalization"]
    if len(istenmedi) == 1 and str(istenmedi[0]["deger"]).strip().casefold() == ISTENMEDI and len(var) == 3:
        var = [v for v in var if v["ad"].casefold() != "personalization"] + [{"ad": a, "deger": ""} for a in ("Left name", "Right name", MESAJ_ALAN)]
    if "_" not in cift:
        return oku_tek(k, x, cift, teslim)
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
    elif talimat(mesaj) or any(yer_tutucu(t) or (" " in t and talimat(t)) for t in (i1, i2)) or not all(any(c.isalpha() for c in t) for t in (i1, i2)):
        raise Dur("YER_TUTUCU_CEVAP")
    # isimler buyuk harf basilir; sinir basilacak bicimde de aranir (or. 'ß' -> 'SS')
    i1, i2 = (unicodedata.normalize("NFC", i.upper()) for i in (i1, i2))
    metin_uygun(i1, "ISIM1", ISIM_AZAMI), metin_uygun(i2, "ISIM2", ISIM_AZAMI), metin_uygun(mesaj, "MESAJ", MESAJ_AZAMI)
    kod, ad = RENK[renk[0].casefold()]
    return dict(cift=cift, isim1=i1, isim2=i2, mesaj=mesaj, renk=kod, renk_ad=ad, olcu=olcu, teslim=teslim, klasik=klasik,
                altin=2 if x.get("altin") == 2 or cift_altin(cift, teslim) == 2 else 1)


def oku_set(k, x):
    """Poster seti: kurallar "istedigin iki burc" kalemininkiyle ayni; fark: 1. kisi SOLDA, 2. kisi SAGDA (alfabetik degil), 7 boy, hep yeni altin. 3'lude mesaj orta panoda, 2'lide mesaj yok."""
    n = set_ilani(x.get("listing_id"))
    if k.get("kaynak") != "sahte" and not acik(f"set{n}_acik"):
        raise Dur("SET_KAPALI")
    ana, sol = ana_coz(x, "baski", SET_MESAJ if n == 3 else None), next(temiz(a["deger"]).upper() for a in x["varyasyon"] if " ".join(temiz(a["ad"]).split()).casefold() == ANA_KISI[0][0])
    b = ilan(ana["listing_id"])[0].split("_")
    try:
        i = oku({"kaynak": "sahte", "kalemler": [ana]})
    except Dur as e:                                       # neden, alicinin kisi sirasiyla soylenir
        raise Dur(str(e) if sol == b[0] else str(e).translate(str.maketrans("12", "21"))) from None
    if i["olcu"] not in SET_OLCU:
        raise Dur("OLCU")
    if sol != b[0]:
        b, i["isim1"], i["isim2"] = b[::-1], i["isim2"], i["isim1"]
    return dict(i, set=n, burc1=b[0], burc2=b[1], mesaj=" ".join(i["mesaj"].split()) if n == 3 else "")   # cizim kodu da bosluklari teke indirir


def oku_hayvan(k, x):
    """Kedi / kopek posteri: hayvan tek basina (kendi burcu) ya da sahibiyle (ciftin sembolu, iki isim); mesaj zorunlu, hep yeni altin.
    Sahip secimi ile sahip adi celisirse (burc var ad yok, "No" var ad yazilmis) DUR: hangisi istendi, musteriye sorulur."""
    h = hayvan_ilani(x.get("listing_id"))
    if k.get("kaynak") != "sahte" and not acik("hayvan_acik"):
        raise Dur("HAYVAN_KAPALI")
    duz, v = lambda t: " ".join(temiz(t).replace("\u2019", "'").split()), {}
    for a in x.get("varyasyon") or []:
        if not isinstance(a.get("ad"), str) or not isinstance(a.get("deger"), str):
            raise Dur("ALAN_DEGERI_YOK")
        ad = duz(a["ad"]).casefold()
        if ad in v:
            raise Dur("ALAN_TEKRARLI")
        v[ad] = temiz(a["deger"])
    soru = [s.casefold() for s in hayvan_soru(h)]
    if set(v) - {OLCU_ALAN.casefold(), MESAJ_ALAN.casefold(), *(a.casefold() for a in RENK_ALAN), *soru}:
        raise Dur("BILINMEYEN_ALAN")
    renk = [v[a.casefold()].casefold() for a in RENK_ALAN if a.casefold() in v]
    if len(renk) != 1 or renk[0] not in RENK:
        raise Dur("RENK")
    olcu = olcu_coz(v.get(OLCU_ALAN.casefold(), ""))
    if not olcu or olcu == "24x30":                        # 13 boy
        raise Dur("OLCU")
    b1, sahip = v.get(soru[0], "").upper(), duz(v.get(soru[2], "")).casefold()
    yalniz = sahip == f"no, just my {HAYVAN[h]}"
    if b1 not in BURCLAR or not (yalniz or sahip.upper() in BURCLAR):
        raise Dur("BURC_SECIMI_YOK_YA_DA_TANINMADI")
    # Istege bagli TEK kutu (sahip adi): Etsy bos birakilan kutuyu hic gondermez (olcum TEK siparis, uc kutu da bos; docs "Bos kutu"); gelmezse bos sayilir. Zorunlu dort kutunun
    # biri gelmezse DUR; sahip burcu secilmisse adi yine sart.
    i1, i2, mesaj = (" ".join(v.get(a, "").split()) for a in (soru[1], soru[3], MESAJ_ALAN.casefold()))
    if yalniz and i2:
        raise Dur("SAHIP_ISTENMEDI_AMA_ADI_YAZILMIS")
    if not yalniz and not i2:
        raise Dur("SAHIP_SECILDI_AMA_ADI_YOK")
    if "".join(c for c in i2.casefold() if c.isalnum()) in SAHIP_YOK:
        raise Dur("SAHIP_SECILDI_AMA_ADI_YOK")
    if not i1 or not mesaj:
        raise Dur("KISISELLESTIRME_EKSIK")
    # isimde cift posterin kurali: tek kelimelik "Skip", "Print" gercek ad olabilir
    if talimat(mesaj) or any(t and (yer_tutucu(t) or (" " in t and talimat(t))) for t in (i1, i2)) or not all(any(c.isalpha() for c in t) for t in (i1, i2) if t):
        raise Dur("YER_TUTUCU_CEVAP")
    i1, i2 = (unicodedata.normalize("NFC", t.upper()) for t in (i1, i2))
    metin_uygun(i1, "ISIM1", ISIM_AZAMI), metin_uygun(i2, "ISIM2", ISIM_AZAMI), metin_uygun(mesaj, "MESAJ", MESAJ_AZAMI)
    b2, (kod, ad) = "" if yalniz else sahip.upper(), RENK[renk[0]]
    return dict(hayvan=h, burc1=b1, burc2=b2, cift="_".join(sorted((b1, b2))) if b2 else b1, isim1=i1, isim2=i2, mesaj=mesaj,
                renk=kod, renk_ad=ad, olcu=olcu, teslim="baski", klasik=False, altin=2)


def acik(ad, lid=None):
    """urune ozel anahtar (config/siparis_yeni.json): "tek_burc_acik", "ana_ilan_acik", "set3_acik", "set2_acik", "hayvan_acik"; cift anahtarindan ayri, yalniz true acar.
    Deger ilan numarasi listesi de olabilir (or. ["4644917222"]): yalniz o ilanlar acilir (tek ilan denemesi); ilan sormayan yerde liste KAPALI sayilir."""
    d = json.loads(AYAR.read_text(encoding="utf-8")).get(ad)
    return d is True or (isinstance(d, list) and lid is not None and str(lid) in d)


def cift_altin(cift, teslim):
    """78 cift ilaninin altini: 1 eski, 2 yeni (altin2). Poster (baski) config "cift_yeni_altin", dijital "cift_dijital_yeni_altin" (ayri anahtar): false / yok = hepsi eski, true = hepsi yeni, ["TAURUS_VIRGO", ...] = yalniz
    listedekiler yeni. Etsy gorselleriyle ayni anda acilir. Baska deger, taninmayan ya da tekrarli cift: DUR (yanlis altinla basilmaz). Ana ilan hep yeni altin."""
    anahtar = {"baski": "cift_yeni_altin", "dijital": "cift_dijital_yeni_altin"}[teslim]
    a = json.loads(AYAR.read_text(encoding="utf-8")).get(anahtar, False)
    if isinstance(a, bool):
        return 2 if a else 1
    ciftler = {r["cift"].strip().upper() for r in csv.DictReader(open(POSTER_ILAN, encoding="utf-8"))}
    if not isinstance(a, list) or any(not isinstance(c, str) or c not in ciftler for c in a) or len(set(a)) != len(a):
        raise Dur("AYAR_CIFT_YENI_ALTIN" if teslim == "baski" else "AYAR_CIFT_DIJITAL_YENI_ALTIN")
    return 2 if cift in a else 1


def oku_tek_dijital(k, x, burc):
    """Tek burc DIJITAL ilani: 5 oran, JPG + PDF, beyaz kopya, kilavuz (tek_dijital_uret.py). Ilanda boy sorulmaz, renk TEK yerde sorulur (canli okuma 23 Ara)."""
    if k.get("kaynak") != "sahte" and not acik("tek_burc_dijital_acik", x.get("listing_id")):
        raise Dur("TEK_BURC_DIJITAL_KAPALI")
    ad = [temiz(v["ad"]) for v in x.get("varyasyon") or []]
    if len(set(ad)) != len(ad):
        raise Dur("ALAN_TEKRARLI")
    if set(ad) - {TEK_RENK, TEK_ISIM, TEK_NOT}:
        raise Dur("BILINMEYEN_ALAN")
    v = {a: temiz(y["deger"]) for a, y in zip(ad, x.get("varyasyon") or [])}
    r = v.get(TEK_RENK, "").casefold()
    if r not in RENK:
        raise Dur("RENK")
    isim, nt = tek_yazi(v, burc)
    if not isim and k.get("kaynak") not in ("sahte", "degisken") and not acik("tek_burc_bos_yazisiz", x.get("listing_id")):
        raise Dur("TEK_BURC_ISIM_BOS")                     # canli ilan metni "bos birakirsan burc adi yazilir" diyor, yeni kural yazisiz: metin degisene kadar insan bakar
    kod, renk_ad = RENK[r]
    return dict(cift=burc, isim1=isim, isim2="", mesaj=nt, renk=kod, renk_ad=renk_ad, olcu=TEK_DIJITAL_OLCU, teslim="dijital", klasik=not isim and not nt, altin=2)


def tek_yazi(v, burc):
    """tek burc ilaninin iki istege bagli kutusu -> (isim, not)"""
    if TEK_ISIM not in v or TEK_NOT not in v:              # okunmamis kutu bos sayilmaz (yoksa isimli siparis yazisiz basilir)
        raise Dur("ISIM_YA_DA_NOT_ALANI_YOK")
    isim, nt = (" ".join(v[a].split()) for a in (TEK_ISIM, TEK_NOT))
    if any(t and talimat(t) for t in (isim, nt)) or (isim and not any(c.isalpha() for c in isim)):
        raise Dur("YER_TUTUCU_CEVAP")
    isim = unicodedata.normalize("NFC", isim.upper())
    metin_uygun(isim, "ISIM1", ISIM_AZAMI), metin_uygun(nt, "NOT", MESAJ_AZAMI)
    if isim == nt.upper() == burc:                         # uretici bu durumda notu atar: hangisi istendi, insana sorulur
        raise Dur("ISIM_VE_NOT_AYNI_BURC_ADI")
    return isim, nt


def oku_tek(k, x, burc, teslim):
    """Tek burc posteri. Yazi kurali (Serdar 23 Ara): isim ve not istege bagli; ikisi de bos = YAZISIZ poster; isim altina burc adi yazilmaz."""
    if teslim != "baski":
        return oku_tek_dijital(k, x, burc)
    if k.get("kaynak") != "sahte" and not acik("tek_burc_acik", x.get("listing_id")):
        raise Dur("TEK_BURC_KAPALI")
    ad = [temiz(v["ad"]) for v in x.get("varyasyon") or []]
    if len(set(ad)) != len(ad):
        raise Dur("ALAN_TEKRARLI")
    v = {a: temiz(y["deger"]) for a, y in zip(ad, x.get("varyasyon") or [])}
    if set(v) - {OLCU_ALAN, "Primary color", TEK_RENK, TEK_ISIM, TEK_NOT}:
        raise Dur("BILINMEYEN_ALAN")
    if TEK_ISIM not in v or TEK_NOT not in v:
        raise Dur("ISIM_YA_DA_NOT_ALANI_YOK")
    r1, r2 = (v.get(a, "").casefold() for a in ("Primary color", TEK_RENK))
    if r1 not in RENK or r2 not in RENK:
        raise Dur("RENK")
    if r1 != r2:
        raise Dur("RENK_IKI_YERDE_FARKLI")
    olcu = olcu_coz(v.get(OLCU_ALAN, ""))
    if not olcu or olcu == "24x30":                        # 24x30 tasarimda yok (Serdar 23 Ara: 13 boy)
        raise Dur("OLCU")
    isim, nt = tek_yazi(v, burc)
    if not isim and k.get("kaynak") not in ("sahte", "degisken") and not acik("tek_burc_bos_yazisiz", x.get("listing_id")):
        raise Dur("TEK_BURC_ISIM_BOS")                     # dijitaldeki kuralin aynisi: 11 ilanin metni "bos birakirsan burc adi yazilir" diyor
    kod, ad = RENK[r1]
    return dict(cift=burc, isim1=isim, isim2="", mesaj=nt, renk=kod, renk_ad=ad, olcu=olcu, teslim=teslim, klasik=not isim and not nt, altin=2)


def dosya_adi(i):
    if i.get("urun"):                                      # kisiye ozel dijital: dosya adlarini urunun kendi kodu koyar
        return f"AstroLoveArt_{ozel.AD[i['urun']]}_{i['renk_ad']}"
    if i.get("set"):                                       # sol burc, sag burc: musterinin sirasi
        return "_".join(["AstroLoveArt", i["burc1"].capitalize(), i["burc2"].capitalize(), f"Set_of_{i['set']}", i["renk_ad"], i["olcu"]])
    if i.get("hayvan"):                                    # hayvanin burcu, varsa sahibinin burcu
        return "_".join(["AstroLoveArt", HAYVAN[i["hayvan"]].capitalize(), i["burc1"].capitalize(), *(["with", i["burc2"].capitalize()] if i["burc2"] else []), i["renk_ad"], i["olcu"]])
    return "_".join(["AstroLoveArt", *(b.capitalize() for b in i["cift"].split("_")), i["renk_ad"], i["olcu"]])


ALTIN_ORNEK = "PISCES_SCORPIO"                              # standart/ALTIN2/yeni_altin.GENEL


def cizimler(cift):
    """uretimde gereken cizim dosyalari: (semboller78 adlari, semboller12 adlari). Tek burcta halkadaki 12 cift sembolu. Cift bos (tek kisilik dijital urun): altin dokusunun olculdugu ornek cift (basilmaz)."""
    cift = cift or ALTIN_ORNEK
    if "_" in cift:
        return [cift], sorted(set(cift.split("_")))
    B = sorted(r["burc"] for r in csv.DictReader(open(TEK_ILAN, encoding="utf-8")) if r["teslim"] == "baski")
    return ["_".join(sorted((cift, b))) for b in B], [cift]


def main(a):
    try:
        i = oku(json.loads(Path(a[0]).read_text(encoding="utf-8")))
    except Dur as e:
        print(f"GIRDI DUR {e}")
        print(f"YAPILACAK: {yapilacak(str(e))}")
        return 2
    os.umask(0o077)
    Path(a[1]).write_text(json.dumps(i, ensure_ascii=False), encoding="utf-8")
    print("GIRDI PASS", json.dumps({k: i[k] for k in ("cift", "renk_ad", "olcu", "teslim", "klasik")}))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
