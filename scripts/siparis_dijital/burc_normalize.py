#!/usr/bin/env python3
"""Any Sign Pair (made-to-order dijital, U2 18 Ara 2026): kisisellestirme metninden burc cifti. Yalniz standart kutuphane.

Girdi: Etsy kisisellestirme degerleri (iki alan: "Your sign: Scorpio" / "Partner's sign: Pisces"; ya da tek alan "Scorpio & Pisces").
Tanir: 12 burcun Ingilizce / Turkce (+ Ispanyolca, Fransizca, Almanca) adlari, buyuk / kucuk harf, aksan ve Turkce karakter (i/ı, s/ş ...),
yaygin yazim hatalari (sozluk + difflib bulanik esleme), burc sembolleri (♈..♓), dogum tarihi (MM/DD, YYYY-MM-DD, "Nov 5", "5 Kasim").
FAIL-CLOSED: tek anlamli sonuc yoksa (belirsiz bulanik esleme, cusp tarihi, MM/DD - DD/MM cakismasi, eksik / fazla burc) cift None ve
uyarilar dolu; cagiran URETMEZ, Serdar'a UYARI yazar. Cift anahtari depodaki 78 cift adlandirmasi (data/pod/pod78_ids.csv `cift`) sirasidir;
iki sira da ayni urune gider.
Kullanim (elle deneme): burc_normalize.py "Scorpio" "Pisces"   |   burc_normalize.py "Akrep & Balik"
"""
import csv
import difflib
import re
import sys
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path

KOK = Path(__file__).resolve().parents[2]
CIFT_CSV = KOK / "data" / "pod" / "pod78_ids.csv"

BURCLAR = ("ARIES", "TAURUS", "GEMINI", "CANCER", "LEO", "VIRGO", "LIBRA", "SCORPIO", "SAGITTARIUS", "CAPRICORN", "AQUARIUS", "PISCES")
GORUNEN = {b: b.capitalize() for b in BURCLAR}

# Ad sozlugu (normalize edilmis bicim: kucuk harf, aksansiz, Turkce harfler ASCII). Her burc: EN, TR, ES, FR, DE + yaygin yazim hatalari.
_ADLAR = {
    "ARIES": "aries koc ram aryes aires arias ares aeries aries's belier widder koç".split(),
    "TAURUS": "taurus boga bull tauro taureau stier toros taurous tarus taurius tauros".split(),
    "GEMINI": "gemini ikizler ikizlar twins geminis gemeaux zwillinge gemeni gemmini gemany gemenie geminie gemini's jemini".split(),
    "CANCER": "cancer yengec crab cancer's krebs canser cancor cancere kanser".split(),
    "LEO": "leo aslan lion leon lowe loewe leo's".split(),
    "VIRGO": "virgo basak virgio vergo virgos virgoe vierge jungfrau virgo's virgeo".split(),
    "LIBRA": "libra terazi libras balance waage lybra librah libre libra's".split(),
    "SCORPIO": ("scorpio akrep scorpion scorpius escorpio skorpion skorpio scorpios scorpioe scorpia scorpi0 scorpeo scorpo"
                " skorpiyon scorpio's").split(),
    "SAGITTARIUS": ("sagittarius yay archer sagitario sagittaire schutze schuetze saggitarius sagitarius sagittarious saggitarious"
                    " sagitarious sagittaruis sagittarus  sagittarius's sagg").split(),
    "CAPRICORN": ("capricorn oglak goat capricornio capricorne steinbock capricorne capricon capricorm capicorn capracorn"
                  " capricornus capricorns capricorn's").split(),
    "AQUARIUS": "aquarius kova acuario verseau wassermann aquarious aquaris aquarus acquarius aqaurius aquarius's".split(),
    "PISCES": "pisces balik baliklar fish piscis poissons fische pices pisses pisce piscies pisceses pises pisces's".split(),
}

SEMBOL = {chr(0x2648 + i): b for i, b in enumerate(BURCLAR)}       # ♈ U+2648 .. ♓ U+2653

# Bulanik eslemede sozluge girmeyecek, burc adina benzeyen yaygin sozcukler (yanlis pozitif kalkani).
DURAK = {"liberal", "library", "cancel", "canceled", "cancelled", "series", "areas", "arias", "leon", "virgin", "pieces", "piece",
         "scorpions", "arise", "taurine", "gemma", "sagging", "lions", "libre", "leone", "carries", "caprice"}
_DURAK_KESIN = {"pieces", "piece", "virgin", "series", "liberal", "library", "cancel"}   # tam eslemede bile burc sayilmaz

BULANIK_ESIK = 0.82        # difflib ratio alt siniri (yalniz >= 5 harfli sozcukler)
BULANIK_FARK = 0.05        # en iyi iki farkli burc skoru bu kadar yakinsa belirsiz

AYLAR = {
    "jan": 1, "january": 1, "feb": 2, "february": 2, "mar": 3, "march": 3, "apr": 4, "april": 4, "may": 5, "jun": 6, "june": 6,
    "jul": 7, "july": 7, "aug": 8, "august": 8, "sep": 9, "sept": 9, "september": 9, "oct": 10, "october": 10, "nov": 11,
    "november": 11, "dec": 12, "december": 12,
    "ocak": 1, "subat": 2, "mart": 3, "nisan": 4, "mayis": 5, "haziran": 6, "temmuz": 7, "agustos": 8, "eylul": 9, "ekim": 10,
    "kasim": 11, "aralik": 12,
}
AY_GUN = {1: 31, 2: 29, 3: 31, 4: 30, 5: 31, 6: 30, 7: 31, 8: 31, 9: 30, 10: 31, 11: 30, 12: 31}

# (ay, gun) baslangiclari (tropikal, yaygin tablo). Cusp: baslangicin 1 gun oncesi .. 1 gun sonrasi (kaynaklar arasi 1 gun kayma).
BASLANGIC = [((3, 21), "ARIES"), ((4, 20), "TAURUS"), ((5, 21), "GEMINI"), ((6, 21), "CANCER"), ((7, 23), "LEO"), ((8, 23), "VIRGO"),
             ((9, 23), "LIBRA"), ((10, 23), "SCORPIO"), ((11, 22), "SAGITTARIUS"), ((12, 22), "CAPRICORN"), ((1, 20), "AQUARIUS"),
             ((2, 19), "PISCES")]

AYIRICI = set("&/,+|;\n")
AYIRICI_SOZ = {"and", "ve", "x", "with", "ile", "et", "und", "y"}


def sade(s):
    """kucuk harf, Turkce harfler ASCII, aksanlar atilir (sembol karakterleri korunur)."""
    s = str(s or "")
    s = s.replace("İ", "i").replace("ı", "i")
    s = s.casefold()
    s = s.replace("ß", "ss")
    out = []
    for ch in unicodedata.normalize("NFKD", s):
        if unicodedata.combining(ch):
            continue
        out.append(ch)
    s = "".join(out)
    return s.replace("’", "'").replace("️", "")


SOZLUK = {}
for _b, _l in _ADLAR.items():
    for _a in _l:
        _a = sade(_a).replace("'s", "").replace("'", "")
        if _a in SOZLUK and SOZLUK[_a] != _b:
            raise RuntimeError(f"sozluk cakismasi: {_a}")
        SOZLUK[_a] = _b
_BULANIK_HAVUZ = [a for a in SOZLUK if len(a) >= 5]


def _gun_no(ay, gun):
    return sum(AY_GUN[m] for m in range(1, ay)) + gun


def tarihten_burc(ay, gun):
    """-> (burc, cusp_mi). Gecersiz tarih ValueError."""
    if not (1 <= ay <= 12) or not (1 <= gun <= AY_GUN[ay]):
        raise ValueError("gecersiz tarih")
    n = _gun_no(ay, gun)
    sirali = sorted(BASLANGIC, key=lambda x: _gun_no(*x[0]))
    burc = sirali[-1][1]                                  # yil basi: Capricorn (12/22'den devam)
    for (a, g), b in sirali:
        if n >= _gun_no(a, g):
            burc = b
    cusp = False
    for (a, g), _ in sirali:
        fark = abs(n - _gun_no(a, g))
        fark = min(fark, 366 - fark)
        if fark <= 1:
            cusp = True
    return burc, cusp


@dataclass
class Bulgu:
    burc: str
    bas: int
    son: int
    tur: str                 # ad | bulanik | sembol | tarih
    kaynak: str = ""


@dataclass
class Sonuc:
    cift: str = None                         # 78 adlandirmasi (ornek PISCES_SCORPIO) ya da None
    burclar: tuple = ()                      # alicinin yazdigi sira (sol / sag onemsiz)
    uyarilar: list = field(default_factory=list)
    notlar: list = field(default_factory=list)

    @property
    def ok(self):
        return bool(self.cift) and not self.uyarilar


def _tarih_bul(m, uyarilar, notlar):
    """metin m (sade) icindeki tarihler -> [Bulgu]; tarih metni bosluklarla maskelenmis m doner."""
    bulgular = []
    maske = list(m)

    def ekle(bas, son, ay, gun, kaynak, alternatif=None):
        try:
            b, cusp = tarihten_burc(ay, gun)
        except ValueError:
            uyarilar.append(f"gecersiz tarih: {kaynak}")
            return
        if alternatif:
            try:
                b2, cusp2 = tarihten_burc(*alternatif)
            except ValueError:
                b2, cusp2 = b, cusp
            if b2 != b or cusp2:
                uyarilar.append(f"tarih belirsiz (ay/gun mu gun/ay mi): {kaynak} -> {GORUNEN[b]} ya da {GORUNEN[b2]}")
                return
        if cusp:
            uyarilar.append(f"tarih burc sinirinda (cusp): {kaynak} -> {GORUNEN[b]}? komsu burc da olabilir")
            return
        notlar.append(f"tarih {kaynak} -> {GORUNEN[b]}")
        bulgular.append(Bulgu(b, bas, son, "tarih", kaynak))

    def kapat(bas, son):
        for i in range(bas, son):
            maske[i] = " "

    for x in re.finditer(r"(?<!\d)(\d{4})[/.\-](\d{1,2})[/.\-](\d{1,2})(?!\d)", m):          # ISO YYYY-MM-DD
        ekle(x.start(), x.end(), int(x.group(2)), int(x.group(3)), x.group(0))
        kapat(x.start(), x.end())
    m2 = "".join(maske)
    for x in re.finditer(r"(?<!\d)(\d{1,2})[/.\-](\d{1,2})(?:[/.\-](\d{2}|\d{4}))?(?!\d)", m2):
        a, g = int(x.group(1)), int(x.group(2))
        if a > 12 and g <= 12:
            ekle(x.start(), x.end(), g, a, x.group(0))                     # gun/ay acik
        elif g > 12 or a == g:
            ekle(x.start(), x.end(), a, g, x.group(0))                     # ay/gun acik
        else:
            ekle(x.start(), x.end(), a, g, x.group(0), alternatif=(g, a))  # MM/DD varsayilan; DD/MM baska burc verirse belirsiz
        kapat(x.start(), x.end())
    m3 = "".join(maske)
    ay_re = "|".join(sorted(AYLAR, key=len, reverse=True))
    for x in re.finditer(rf"\b({ay_re})\.?\s+(\d{{1,2}})(?:st|nd|rd|th)?\b|\b(\d{{1,2}})(?:st|nd|rd|th)?\.?\s+(?:of\s+)?({ay_re})\b", m3):
        if x.group(1):
            ay, gun = AYLAR[x.group(1)], int(x.group(2))
        else:
            ay, gun = AYLAR[x.group(4)], int(x.group(3))
        ekle(x.start(), x.end(), ay, gun, x.group(0))
        kapat(x.start(), x.end())
    return bulgular, "".join(maske)


def _soz_bul(m, uyarilar, notlar):
    bulgular = []
    for x in re.finditer(r"[a-z]+(?:'[a-z]+)?", m):
        ham = x.group(0)
        t = ham[:-2] if ham.endswith("'s") else ham.replace("'", "")
        if t in _DURAK_KESIN:
            continue
        if t in SOZLUK:
            bulgular.append(Bulgu(SOZLUK[t], x.start(), x.end(), "ad", ham))
            continue
        if len(t) < 5 or t in DURAK or t in AYLAR:
            continue
        skor = {}
        for aday in difflib.get_close_matches(t, _BULANIK_HAVUZ, n=8, cutoff=BULANIK_ESIK):
            r = difflib.SequenceMatcher(None, t, aday).ratio()
            b = SOZLUK[aday]
            skor[b] = max(skor.get(b, 0), r)
        if not skor:
            continue
        sira = sorted(skor.items(), key=lambda kv: -kv[1])
        if len(sira) > 1 and sira[0][1] - sira[1][1] < BULANIK_FARK:
            uyarilar.append(f"bulanik esleme belirsiz: '{ham}' -> {GORUNEN[sira[0][0]]} / {GORUNEN[sira[1][0]]}")
            continue
        notlar.append(f"yazim duzeltildi: '{ham}' -> {GORUNEN[sira[0][0]]} ({sira[0][1]:.2f})")
        bulgular.append(Bulgu(sira[0][0], x.start(), x.end(), "bulanik", ham))
    return bulgular


def alan_bulgulari(metin):
    """Tek alan -> (gruplar, uyarilar, notlar). Grup = ayni burcun bitisik ad + sembol / tarih yazimi (ornek 'Scorpio ♏ (11/05)').
    Iki ad yan yana ayni burcsa ('Leo Leo') birlesmez: ayni burc cifti olabilir."""
    uyarilar, notlar = [], []
    m = sade(metin)
    tarihler, m_maskeli = _tarih_bul(m, uyarilar, notlar)
    semboller = [Bulgu(SEMBOL[ch], i, i + 1, "sembol", ch) for i, ch in enumerate(m) if ch in SEMBOL]
    sozler = _soz_bul(m_maskeli, uyarilar, notlar)
    hepsi = sorted(tarihler + semboller + sozler, key=lambda b: b.bas)
    gruplar = []
    for b in hepsi:
        if gruplar:
            son = gruplar[-1][-1]
            ara = m[son.son:b.bas]
            ayrac = any(c in AYIRICI for c in ara) or any(w in AYIRICI_SOZ for w in re.findall(r"[a-z]+", ara))
            harf = re.search(r"[a-z0-9]", ara) is not None
            iki_ad = son.tur in ("ad", "bulanik") and b.tur in ("ad", "bulanik")
            if son.burc == b.burc and not ayrac and not harf and not iki_ad:
                gruplar[-1].append(b)
                continue
        gruplar.append([b])
    return gruplar, uyarilar, notlar


_CIFTLER = None


def ciftler():
    """78 cift adlandirmasi (data/pod/pod78_ids.csv `cift`). Dosya yoksa / 78 degilse DUR (fail-closed)."""
    global _CIFTLER
    if _CIFTLER is None:
        with open(CIFT_CSV, encoding="utf-8") as f:
            s = {r["cift"].strip() for r in csv.DictReader(f)}
        if len(s) != 78:
            raise RuntimeError(f"78 cift listesi bozuk: {len(s)}")
        _CIFTLER = s
    return _CIFTLER


def cift_anahtari(b1, b2):
    """iki burc -> 78 adlandirmasindaki anahtar (iki sira ayni anahtar). Bulunamazsa ValueError."""
    for k in (f"{b1}_{b2}", f"{b2}_{b1}"):
        if k in ciftler():
            return k
    raise ValueError(f"78 listesinde yok: {b1}_{b2}")


def normalize(alanlar):
    """alanlar: kisisellestirme degerleri (str ya da liste). -> Sonuc. Sonuc.ok degilse URETILMEZ."""
    if isinstance(alanlar, str):
        alanlar = [alanlar]
    alanlar = [str(a) for a in (alanlar or []) if a is not None and str(a).strip()]
    s = Sonuc()
    if not alanlar:
        s.uyarilar.append("kisisellestirme bos: burc yazilmamis")
        return s
    analiz = [alan_bulgulari(a) for a in alanlar]
    for _, u, n in analiz:
        s.uyarilar.extend(u)
        s.notlar.extend(n)
    burclar = None
    if len(alanlar) == 2 and all(len({b.burc for g in gr for b in g}) == 1 for gr, _, _ in analiz) \
            and all(len(gr) >= 1 for gr, _, _ in analiz):
        burclar = tuple(gr[0][0].burc for gr, _, _ in analiz)               # iki alan, her birinde tek burc
    else:
        gruplar = [g for gr, _, _ in analiz for g in gr]
        if len(gruplar) == 2:
            burclar = (gruplar[0][0].burc, gruplar[1][0].burc)
        elif not gruplar:
            s.uyarilar.append("burc bulunamadi")
        elif len(gruplar) == 1:
            s.uyarilar.append(f"yalniz tek burc bulundu ({GORUNEN[gruplar[0][0].burc]}); ikinci burc yok")
        else:
            s.uyarilar.append("ikiden fazla burc bulundu: " + ", ".join(GORUNEN[g[0].burc] for g in gruplar))
    if burclar:
        s.burclar = burclar
        try:
            s.cift = cift_anahtari(*burclar)
        except (ValueError, RuntimeError) as e:
            s.uyarilar.append(str(e))
    if s.uyarilar:
        s.cift = None
    return s


if __name__ == "__main__":
    r = normalize(sys.argv[1:])
    print("CIFT", r.cift, "| burclar", r.burclar, "| uyari", r.uyarilar, "| not", r.notlar)
    sys.exit(0 if r.ok else 1)
