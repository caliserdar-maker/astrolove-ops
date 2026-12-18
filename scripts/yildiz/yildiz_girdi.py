#!/usr/bin/env python3
"""Yildiz haritasi siparis GIRDI KAPISI (U2, 18 Ara 2026; RAPOR_YILDIZ 8. bolum madde 2). Fail-closed: tek alan bile supheliyse
URETILMEZ; durum BELIRSIZ (insan karari gerekir: Merkez cifti / tarihi / sehri belirler) ya da HATA (gecersiz deger).
Ag cagrisi YOK (GeoNames yerel, data/yildiz). Siparise baglama (tara.py / yol_sec) bu modulde YOK.

Alanlar (ilan kisisellestirme kutusu: 1 isimler, 2 tarih, 3 saat (istege bagli), 4 sehir, 5 iki burc):
  isimler : iki isim ("Emma & Liam"; ayrac & + / and ve). Basilan satir "<ISIM1> & <ISIM2>" en cok 24 karakter; harf, bosluk,
            kesme, tire, nokta disi karakter HATA; Cinzel.ttf cmap'inde yazildigi VE BUYUK harf bicimi (posterde .upper()) olmali
            (depo glif kapisi glif_kapi.eksik_glifler). Tek isim / ikiden fazla isim BELIRSIZ.
  tarih   : 1900-01-01 .. 2050-12-31 (de421 kapsami). YYYY-MM-DD, MM/DD/YYYY, DD/MM/YYYY (yalniz gun > 12 ise), "February 14, 2024",
            "14 February 2024", Turkce ay adlari. Iki sayi da <= 12 ve farkliysa (03/04/2024) gun-ay BELIRSIZ; iki haneli yil BELIRSIZ.
  saat    : bos / "unknown" -> saat yok (gokyuzu 21:00, posterde saat yazmaz). "9:00 PM", "9pm", "21:00", "21.30", noon.
            "midnight" BELIRSIZ (hangi gecenin yarisi; #194 inceleme k3).
            AM/PM'siz 1-12 saat ("9:00") BELIRSIZ (sabah mi aksam mi). Yaz saati gecisinde olmayan / iki kez yasanan yerel saat BELIRSIZ.
  sehir   : GeoNames cities15000; once gercek ad, yoksa alternatif ad (yer.bul). Bulunamazsa BELIRSIZ; GeoNames kimligiyle birden cok
            aday (ayni saat dilimi + <= 30 km tek sayilir; yer.bul aday_sayisi) BELIRSIZ ("Paris", "Perth", "Naples"). Alternatif adla
            eslesmede alanlara yer_not ("NYC" -> New York City). Turkce buyuk harf: isim parcasinda ı İ ş Ş ğ Ğ varsa ve TR sehirde. Basilan metin en cok 40 karakter ve Cinzel glif kapisi.
  burclar : tam iki burc (Ingilizce ya da Turkce ad, buyuk-kucuk harf ve aksan duyarsiz) -> alfabetik cift anahtari (PISCES_SCORPIO;
            depo CLAUDE.md CIFT ANAHTARI ALFABETIK). Taninmayan sozcuk / tek burc / ikiden fazla burc BELIRSIZ. sembol_dizini verilirse
            <CIFT>_ana.png yoksa HATA.
Kullanim (modul): kontrol(isimler, tarih, saat, yer, burclar) / kutu_kontrol(metin) -> dict(durum, nedenler, alanlar)
CLI: yildiz_girdi.py --kutu DOSYA | --isimler .. --tarih .. [--saat ..] --yer .. --burclar ..   (cikis 0 TAMAM, 1 BELIRSIZ / HATA)
"""
import argparse
import json
import os
import re
import sys
import unicodedata
from datetime import date, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

BURADA = Path(__file__).resolve().parent
KOK = BURADA.parents[1]
sys.path.insert(0, str(BURADA))
sys.path.insert(0, str(KOK / "scripts" / "siparis_otomatik"))
import yer  # noqa: E402
from glif_kapi import eksik_glifler  # noqa: E402

FONT = Path(os.environ.get("YILDIZ_FONT") or (KOK / "assets" / "fonts"))
ISIM_FONT = "Cinzel.ttf"
ISIM_MAKS = 24
YER_MAKS = 40
TARIH_MIN, TARIH_MAKS = date(1900, 1, 1), date(2050, 12, 31)
TAMAM, BELIRSIZ, HATA = "TAMAM", "BELIRSIZ", "HATA"

BURCLAR = {
    "ARIES": ["aries", "koc"], "TAURUS": ["taurus", "boga"], "GEMINI": ["gemini", "ikizler"], "CANCER": ["cancer", "yengec"],
    "LEO": ["leo", "aslan"], "VIRGO": ["virgo", "basak"], "LIBRA": ["libra", "terazi"], "SCORPIO": ["scorpio", "akrep"],
    "SAGITTARIUS": ["sagittarius", "yay"], "CAPRICORN": ["capricorn", "oglak"], "AQUARIUS": ["aquarius", "kova"],
    "PISCES": ["pisces", "balik", "baliklar"],
}
BURC_AD = {ad: k for k, adlar in BURCLAR.items() for ad in adlar}
AYLAR = {}
for i, adlar in enumerate([("january", "jan", "ocak"), ("february", "feb", "subat"), ("march", "mar", "mart"),
                           ("april", "apr", "nisan"), ("may", "mayis"), ("june", "jun", "haziran"), ("july", "jul", "temmuz"),
                           ("august", "aug", "agustos"), ("september", "sep", "sept", "eylul"), ("october", "oct", "ekim"),
                           ("november", "nov", "kasim"), ("december", "dec", "aralik")], 1):
    for a in adlar:
        AYLAR[a] = i
BOS_SAAT = {"", "-", "n/a", "na", "none", "unknown", "not sure", "dont know", "don't know", "no time", "bilmiyorum", "yok"}


TR_HARF = set("ıİşŞğĞ")


def buyuk_tr(metin):
    """Turkce buyuk harf: i -> İ, ı -> I, sonra str.upper()."""
    return str(metin).replace("i", "İ").replace("ı", "I").upper()


def buyuk_isimler(satir):
    """posterdeki isim satiri: "A & B" parcalari ayri buyutulur; parcada ı İ ş Ş ğ Ğ varsa Turkce kural, yoksa varsayilan
    ("Gizem & Liam" -> "GIZEM & LIAM"; "Gökşin & Liam" -> "GÖKŞİN & LIAM"). Glif kapisi ve KONTROL JSON ayni islevi kullanir."""
    return " & ".join(buyuk_tr(p) if TR_HARF & set(p) else p.upper() for p in str(satir).split(" & "))


def buyuk_yer(metin, ulke=None):
    """posterdeki yer metni: sehir TR'ye eslestiyse Turkce kural ("Diyarbakır" -> "DİYARBAKIR"), yoksa varsayilan."""
    return buyuk_tr(metin) if ulke == "TR" else str(metin).upper()


class GirdiSorunu(Exception):
    def __init__(self, durum, neden):
        super().__init__(neden)
        self.durum, self.neden = durum, neden


def sade(s):
    """kucuk harf + Turkce / aksanli harf ASCII (karsilastirma icin; basilan metin degismez)."""
    s = str(s).replace("İ", "i").replace("ı", "i")
    s = unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode().lower()
    return " ".join(s.split())


# ---------------------------------------------------------------- alanlar
def isim_kontrol(metin):
    t = " ".join(str(metin or "").split())
    if not t:
        raise GirdiSorunu(BELIRSIZ, "isim yok")
    if not all(unicodedata.category(c).startswith("L") or c in " '’-.&+/" for c in t):
        raise GirdiSorunu(HATA, "isimde harf disi karakter")
    parca = [p.strip() for p in re.split(r"\s*(?:&|\+|/|\band\b|\bve\b)\s*", t, flags=re.I)]
    parca = [p for p in parca if p]
    if len(parca) != 2:
        raise GirdiSorunu(BELIRSIZ, f"iki isim bekleniyor, {len(parca)} bulundu")
    for p in parca:
        if not all(unicodedata.category(c).startswith("L") or c in " '’-." for c in p):
            raise GirdiSorunu(HATA, "isimde harf disi karakter")
        if not any(unicodedata.category(c).startswith("L") for c in p):
            raise GirdiSorunu(HATA, "isimde harf yok")
    satir = f"{parca[0]} & {parca[1]}"
    if len(satir) > ISIM_MAKS:
        raise GirdiSorunu(HATA, f"isim satiri {len(satir)} karakter > {ISIM_MAKS}")
    if eksik_glifler(satir + buyuk_isimler(satir), FONT / ISIM_FONT):
        raise GirdiSorunu(HATA, "isimde yazi tipinde olmayan karakter (glif kapisi)")
    return satir


def tarih_kontrol(metin):
    t = sade(metin).replace(",", " ")
    t = re.sub(r"(\d)(st|nd|rd|th)\b", r"\1", t)
    t = " ".join(t.split())
    if not t:
        raise GirdiSorunu(BELIRSIZ, "tarih yok")
    y = m = d = None
    if re.fullmatch(r"\d{4}[-/.]\d{1,2}[-/.]\d{1,2}", t):
        y, m, d = map(int, re.split(r"[-/.]", t))
    elif re.fullmatch(r"\d{1,2}[-/.]\d{1,2}[-/.]\d{2,4}", t):
        a, b, yil = re.split(r"[-/.]", t)
        a, b = int(a), int(b)
        if len(yil) != 4:
            raise GirdiSorunu(BELIRSIZ, "iki haneli yil (yuzyil belirsiz)")
        y = int(yil)
        if a > 12 and b <= 12:
            d, m = a, b
        elif b > 12 and a <= 12:
            m, d = a, b
        elif a == b:
            m = d = a
        elif a <= 12 and b <= 12:
            raise GirdiSorunu(BELIRSIZ, "gun / ay sirasi belirsiz (iki sayi da 12 ya da alti)")
        else:
            raise GirdiSorunu(HATA, "gecersiz tarih")
    else:
        k = t.split()
        if len(k) == 3 and k[0] in AYLAR and k[1].isdigit() and re.fullmatch(r"\d{4}", k[2]):
            m, d, y = AYLAR[k[0]], int(k[1]), int(k[2])
        elif len(k) == 3 and k[1] in AYLAR and k[0].isdigit() and re.fullmatch(r"\d{4}", k[2]):
            d, m, y = int(k[0]), AYLAR[k[1]], int(k[2])
        elif len(k) == 3 and k[0] in AYLAR and k[1].isdigit() and re.fullmatch(r"\d{2}", k[2]):
            raise GirdiSorunu(BELIRSIZ, "iki haneli yil (yuzyil belirsiz)")
        else:
            raise GirdiSorunu(BELIRSIZ, "tarih bicimi taninmadi")
    try:
        g = date(y, m, d)
    except ValueError:
        raise GirdiSorunu(HATA, "gecersiz tarih")
    if not TARIH_MIN <= g <= TARIH_MAKS:
        raise GirdiSorunu(HATA, "tarih 1900-2050 disinda")
    return g.isoformat()


def saat_kontrol(metin, bicim="serbest"):
    """-> 'HH:MM' ya da '' (saat yok). bicim='24': yalniz bos ya da tam 'HH:MM' 24 saat (poster.py CLI; AM/PM sorusu yok)."""
    if bicim == "24":
        t = str(metin or "").strip()
        if not t:
            return ""
        if not re.fullmatch(r"([01][0-9]|2[0-3]):[0-5][0-9]", t):
            raise GirdiSorunu(HATA, "saat HH:MM (24 saat) olmali")
        return t
    t = sade(metin).replace(" ", "")
    if sade(metin) in BOS_SAAT or t in BOS_SAAT:
        return ""
    if t in ("noon", "12noon", "ogle", "oglen"):
        return "12:00"
    if t in ("midnight", "12midnight", "geceyarisi"):
        raise GirdiSorunu(BELIRSIZ, "midnight: hangi gunun gece yarisi belirsiz (onceki gece mi, sonraki mi)")
    r = re.fullmatch(r"(\d{1,2})(?:[:.h](\d{2}))?(am|pm|a\.m\.|p\.m\.)?", t)
    if not r:
        raise GirdiSorunu(BELIRSIZ, "saat bicimi taninmadi")
    hh, mm, ap = int(r.group(1)), int(r.group(2) or 0), (r.group(3) or "").replace(".", "")
    if mm > 59:
        raise GirdiSorunu(HATA, "gecersiz dakika")
    if ap:
        if not 1 <= hh <= 12:
            raise GirdiSorunu(HATA, "AM/PM ile gecersiz saat")
        hh = (hh % 12) + (12 if ap == "pm" else 0)
    else:
        if r.group(2) is None:
            raise GirdiSorunu(BELIRSIZ, "saat yalniz sayi (AM/PM ya da dakika yok)")
        if hh > 23:
            raise GirdiSorunu(HATA, "gecersiz saat")
        if 1 <= hh <= 12:
            raise GirdiSorunu(BELIRSIZ, "AM/PM yok: sabah mi aksam mi belirsiz")
    return f"{hh:02d}:{mm:02d}"


def yer_kontrol(metin):
    t = " ".join(str(metin or "").split())
    if not t:
        raise GirdiSorunu(BELIRSIZ, "sehir yok")
    if len(t) > YER_MAKS:
        raise GirdiSorunu(HATA, f"sehir metni {len(t)} karakter > {YER_MAKS}")
    try:
        g = yer.bul(t)
    except (LookupError, ValueError):
        raise GirdiSorunu(BELIRSIZ, "sehir GeoNames'te bulunamadi")
    if g["aday_sayisi"] > 1:
        raise GirdiSorunu(BELIRSIZ, "sehir tek degil: " + "; ".join(f"{a[0]} {a[1]}-{a[2]}" for a in g["adaylar"][:4]))
    if eksik_glifler(t + buyuk_yer(t, g["ulke"]), FONT / ISIM_FONT):
        raise GirdiSorunu(HATA, "sehir metninde yazi tipinde olmayan karakter (glif kapisi)")
    return t, g


def burc_kontrol(metin, sembol_dizini=None):
    if isinstance(metin, (list, tuple)):
        metin = " & ".join(str(m) for m in metin)
    k = [w for w in re.split(r"[^a-z]+", sade(metin)) if w]
    k = [w for w in k if w not in ("and", "ve", "sign", "signs", "burc", "burcu", "zodiac", "my", "his", "her", "partner", "s")]
    if not k:
        raise GirdiSorunu(BELIRSIZ, "burc yok")
    bilinmeyen = [w for w in k if w not in BURC_AD]
    if bilinmeyen:
        raise GirdiSorunu(BELIRSIZ, f"taninmayan burc sozcugu ({len(bilinmeyen)})")
    b = [BURC_AD[w] for w in k]
    if len(b) != 2:
        raise GirdiSorunu(BELIRSIZ, f"iki burc bekleniyor, {len(b)} bulundu")
    cift = "_".join(sorted(b))
    if sembol_dizini is not None and not (Path(sembol_dizini) / f"{cift}_ana.png").is_file():
        raise GirdiSorunu(HATA, f"sembol dosyasi yok: {cift}_ana.png")
    return cift


def yerel_saat_kontrol(tarih, saat, tz):
    """yaz saati gecisi: olmayan (ileri alma) ya da iki kez yasanan (geri alma) yerel saat BELIRSIZ."""
    d = datetime.strptime(f"{tarih} {saat}", "%Y-%m-%d %H:%M")
    z = ZoneInfo(tz)
    a, b = d.replace(tzinfo=z, fold=0), d.replace(tzinfo=z, fold=1)
    if a.utcoffset() != b.utcoffset():
        raise GirdiSorunu(BELIRSIZ, "yerel saat yaz saati gecisinde (olmayan ya da iki kez yasanan saat)")


# ---------------------------------------------------------------- kapi
def kontrol(isimler, tarih, saat, yer_metni, burclar, sembol_dizini=None, saat_bicimi="serbest"):
    """-> dict(durum TAMAM | BELIRSIZ | HATA, nedenler [..], alanlar {..}). Tum alanlar denetlenir, ilk sorunda durulmaz."""
    alanlar, nedenler, durumlar = {}, [], []
    g = None
    for ad, f in (("isimler", lambda: isim_kontrol(isimler)), ("tarih", lambda: tarih_kontrol(tarih)),
                  ("saat", lambda: saat_kontrol(saat, saat_bicimi)), ("yer", lambda: yer_kontrol(yer_metni)),
                  ("cift", lambda: burc_kontrol(burclar, sembol_dizini))):
        try:
            v = f()
            if ad == "yer":
                v, g = v
            alanlar[ad] = v
        except GirdiSorunu as e:
            nedenler.append(f"{ad}: {e.neden}")
            durumlar.append(e.durum)
    if g is not None:
        alanlar.update(lat=g["lat"], lon=g["lon"], tz=g["tz"], ulke=g["ulke"], geonames=f"{g['ad']} {g['ulke']}-{g['admin1']}",
                       geonames_id=g["id"], eslesme=g["eslesme"], yer_basilan=buyuk_yer(alanlar["yer"], g["ulke"]))
        if g["eslesme"] == "alternatif":
            alanlar["yer_not"] = f"alternatif adla eslesti: eslesen ad '{g['ad']}' != yazilan ad '{alanlar['yer'].split(',')[0].strip()}'"
        if "tarih" in alanlar and "saat" in alanlar:
            hesap = alanlar["saat"] or "21:00"
            try:
                yerel_saat_kontrol(alanlar["tarih"], hesap, g["tz"])
                alanlar["saat_hesap"] = hesap
                alanlar["utc"] = yer.utc_saat(alanlar["tarih"], hesap, g["tz"]).isoformat()
            except GirdiSorunu as e:
                nedenler.append(f"saat: {e.neden}")
                durumlar.append(e.durum)
    if "isimler" in alanlar:
        alanlar["isim_basilan"] = buyuk_isimler(alanlar["isimler"])
    durum = HATA if HATA in durumlar else (BELIRSIZ if durumlar else TAMAM)
    if durum == TAMAM and alanlar.get("saat") == "":
        alanlar["not"] = "saat yok: gokyuzu 21:00, posterde saat yazmaz"
    return dict(durum=durum, nedenler=nedenler, alanlar=alanlar)


def kutu_ayristir(metin):
    """ilan kisisellestirme kutusu -> 5 alan. Satir basi numara ("1.", "2)", "3 -") ya da etiket ("Date:") atilir.
    5 dolu satir yoksa ve numarali 4 satir (saat bos) degilse GirdiSorunu(BELIRSIZ)."""
    satir = [s.strip() for s in str(metin or "").replace("\r", "").split("\n") if s.strip()]
    no, duz = {}, []
    for s in satir:
        r = re.match(r"^([1-5])\s*[.)\-:]\s*(.*)$", s)
        deger = r.group(2) if r else s
        deger = re.sub(r"^(names?|date|time|city|place|location|zodiac signs?|signs?)\s*:\s*", "", deger, flags=re.I).strip()
        if r:
            no[int(r.group(1))] = deger
        duz.append(deger)
    if no and set(no) <= {1, 2, 3, 4, 5} and {1, 2, 4, 5} <= set(no) and len(no) == len(satir):
        return [no.get(i, "") for i in range(1, 6)]
    if not no and len(duz) == 5:
        return duz
    raise GirdiSorunu(BELIRSIZ, "kisisellestirme kutusu 5 alana ayrilamadi")


def kutu_kontrol(metin, sembol_dizini=None):
    try:
        isim, tarih, saat, ym, burc = kutu_ayristir(metin)
    except GirdiSorunu as e:
        return dict(durum=e.durum, nedenler=[f"kutu: {e.neden}"], alanlar={})
    return kontrol(isim, tarih, saat, ym, burc, sembol_dizini)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--kutu", help="kisisellestirme metni dosyasi (UTF-8)")
    ap.add_argument("--isimler")
    ap.add_argument("--tarih")
    ap.add_argument("--saat", default="")
    ap.add_argument("--yer")
    ap.add_argument("--burclar")
    ap.add_argument("--sembol-dizini", default=os.environ.get("YILDIZ_SEMBOL") or None)
    a = ap.parse_args(argv)
    if a.kutu:
        r = kutu_kontrol(Path(a.kutu).read_text(encoding="utf-8"), a.sembol_dizini)
    else:
        r = kontrol(a.isimler, a.tarih, a.saat, a.yer, a.burclar, a.sembol_dizini)
    print(json.dumps(r, ensure_ascii=False, indent=1))
    return 0 if r["durum"] == TAMAM else 1


if __name__ == "__main__":
    sys.exit(main())
