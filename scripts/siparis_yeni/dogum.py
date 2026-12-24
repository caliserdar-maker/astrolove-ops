#!/usr/bin/env python3
"""Serbest yazilmis dogum gunu ve burc cevaplarinin okunmasi (24 Ara 2026; ozel.py kullanir). Tahmin YOK: iki turlu okunabilen her cevap Belirsiz ile durur.

- Tarih: ayi yaziyla ("March 8", "8th of March", "Mar 8, 1990"), yyyy-aa-gg ya da bir parcasi 12'den buyuk rakamli tarih ("10/28"). "3/8" iki turlu okunur: durur.
- Burc: musterinin yazdigi burc dogum gunuyle celisirse durur. "Emin degilim" diyende burc yalniz gun ve yil tek burc veriyorsa (dunyanin her yerinde, gunun her saatinde) hesaplanir."""
import calendar
import math
import re
from datetime import datetime, timedelta

BURC = "Aries Taurus Gemini Cancer Leo Virgo Libra Scorpio Sagittarius Capricorn Aquarius Pisces".split()
AY = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
_AY = "(?P<ay>" + "|".join(f"{a}|{a[:3]}\\\\.?" if a != "May" else a for a in AY).replace("\\\\", "\\") + r"|Sept\.?)"
_GUN, _YIL = r"(?P<gun>\d{1,2})(?:\s?(?:st|nd|rd|th))?", r"(?:,?\s+|,\s*)(?P<yil>(?:19|20)\d\d)"
TARIH = [re.compile(p, re.I) for p in (rf"(?<!\w){_AY}\s*{_GUN}(?!\w)(?:{_YIL}(?!\w))?", rf"(?<![\w/.-]){_GUN}\s*(?:of\s+)?{_AY}(?!\w)(?:{_YIL}(?!\w))?",
                                       r"(?<!\d)(?P<yil>(?:19|20)\d\d)-(?P<ay>\d{1,2})-(?P<gun>\d{1,2})(?!\d)", r"(?<![\d/.-])(?P<a>\d{1,2})[/.-](?P<b>\d{1,2})(?:[/.-](?P<yil>(?:19|20)\d\d))?(?![\d/.-]*\d)")]
YILLAR = range(1930, 2011)                                 # yil yazilmamissa: yetiskin musterinin dogum yillari


class Belirsiz(Exception):
    pass


def tarihler(t):
    """metindeki tarihler -> [(ay, gun, yil ya da None, bas, son)]; okunamayan ya da olmayan gun Belirsiz"""
    o, dolu = [], []
    for n, p in enumerate(TARIH):
        for m in p.finditer(t):
            if any(m.start() < s and b < m.end() for b, s in dolu):
                if n == 1:                                 # "April 3 May": 3 Nisan mi 3 Mayis mi
                    raise Belirsiz("OZEL_TARIH_IKI_TURLU")
                continue
            dolu.append(m.span())
            y = int(m["yil"]) if m["yil"] else None
            if n == 3:
                a, b = int(m["a"]), int(m["b"])
                if (a > 12) == (b > 12) and a != b:        # 3/8: 8 Mart mi 3 Agustos mu
                    raise Belirsiz("OZEL_TARIH_IKI_TURLU")
                ay, gun = (b, a) if a > 12 else (a, b)
            else:
                ay = int(m["ay"]) if m["ay"].isdigit() else next(k for k, a in enumerate(AY, 1) if a[:3].casefold() == m["ay"][:3].casefold())
                gun = int(m["gun"])
            if not 1 <= ay <= 12 or not 1 <= gun <= calendar.monthrange(y or 2024, ay)[1]:
                raise Belirsiz("OZEL_TARIH_YOK")
            o.append((ay, gun, y, *m.span()))
    return sorted(o, key=lambda x: x[3])


def gunes(z):
    """Gunes'in boylami (derece), z: UTC zaman. Meeus, dusuk duyarlik: 0,01 derece = 15 dakika"""
    T = ((z - datetime(2000, 1, 1, 12)).total_seconds() / 86400) / 36525
    s = lambda x: math.sin(math.radians(x))
    M = 357.52911 + 35999.05029 * T
    return (280.46646 + 36000.76983 * T + .0003032 * T * T + (1.914602 - .004817 * T) * s(M) + (.019993 - .000101 * T) * s(2 * M) + .000289 * s(3 * M) - .00569 - .00478 * s(125.04 - 1934.136 * T)) % 360


def olasi(ay, gun, yil=None):
    """o gun (dunyanin her saat diliminde, gunun her saatinde; 1 saat pay) dogan birinin olabilecegi burclar"""
    if ay is None:                                         # dogum gunu yazilmamis (takvim): burc musterinin yazdigidir, denetlenemez
        return set(BURC)
    o = set()
    for y in [yil] if yil else YILLAR:
        if gun > calendar.monthrange(y, ay)[1]:
            continue
        g = datetime(y, ay, gun)
        for z in (g - timedelta(hours=15), g + timedelta(hours=37)):
            o.add(BURC[int(gunes(z) // 30)])
    return o


EMIN_DEGIL = re.compile(r"\bnot\s+(?:quite\s+|so\s+|really\s+|100%\s+)?(?:sure|certain)\b|\bunsure\b|\b(?:do\s?n[o']?t|don't|dont)\s+know\b|\bno\s+idea\b|\bunknown\b|\bmaybe\b|\bi\s+think\b|\bor\b|\bcusp\b|\?")
BAG = set("and is are a an the both we sign signs sun zodiac person first second st nd of for with born on birthday s".split())


def burclar(metin, kisi):
    """"Both zodiac signs" cevabi -> [(burc, not)] kisi sirasiyla. kisi: [(isim, ay, gun, yil ya da None)] * 2. not: insanin bakacagi neden (musteri bilgisi tasimaz) ya da ""."""
    t = " ".join(metin.replace("\u2019", "'").casefold().split())
    t = re.sub(r"(?:(?<=^)|(?<=[\s,;/]))(?:[12](?:st|nd)(?: person)?\s*[.:)\-]?|[12]\s*[.:)])(?=\s*[^\W\d])", " ", t)      # "1. Scorpio 2. Pisces", "1st: ... 2nd: ..."
    olay = []                                              # (yer, son, "K" kisi / "B" burc, no)
    def bul(s, tur, no, hepsi):
        for m in re.finditer(rf"(?<!\w){re.escape(s)}(?!\w)", t):
            if not any(m.start() < x[1] and x[0] < m.end() for x in olay):
                olay.append((*m.span(), tur, no))
                if not hepsi:
                    break
    for n in sorted((0, 1), key=lambda n: -len(kisi[n][0])):
        bul(kisi[n][0].casefold(), "K", n, False)
    for b in BURC:
        bul(b.casefold(), "B", b, True)
    olay.sort()
    dizi, K, B = "".join(x[2] for x in olay), [x for x in olay if x[2] == "K"], [x[3] for x in olay if x[2] == "B"]
    if len(K) == 1:
        raise Belirsiz("OZEL_BURC_YAZISI")
    for b, s, *_ in olay:                                  # okunan sozler silinir: geriye anlasilmayan soz kalirsa durulur
        t = t[:b] + " " * (s - b) + t[s:]
    bol = K and (K[1][0] if dizi[0] == "K" else K[0][1])
    parca = {K[0][3]: t[:bol], K[1][3]: t[bol:]} if K else {0: t, 1: t}
    emin = {n: not EMIN_DEGIL.search(p) for n, p in parca.items()}
    ortak = not K or dizi in ("KK", "KKBB") or (dizi == "KKB" and emin[K[0][3]])     # tarih, saat, sehir kisilere ayrilmamis
    yazan = {0: None, 1: None}
    if dizi in ("KBKB", "BKBK", "KKBB"):
        yazan = {K[0][3]: B[0], K[1][3]: B[1]}
    elif dizi == "BB":
        yazan = {0: B[0], 1: B[1]}
        ters = [olasi(*kisi[n][1:]) for n in (1, 0)]
        if all(k[1] for k in kisi) and not all(yazan[n] in olasi(*kisi[n][1:]) for n in (0, 1)) and all(yazan[n] in ters[n] for n in (0, 1)):
            yazan = {0: B[1], 1: B[0]}                     # isim yazilmadan ters sirada: dogum gunleri hangisinin kimin oldugunu kesin gosteriyor
    elif dizi == "B" or (dizi == "KKB" and ortak):
        if not all(k[1] for k in kisi) and not re.search(r"\bboth\b|\bsame\b", metin, re.I):      # dogum gunu yok, tek burc yazili: ikisi de mi, biri mi eksik, bilinmez
            raise Belirsiz("OZEL_BURC_YAZISI")
        yazan = {0: B[0], 1: B[0]}
    elif dizi in ("KBK", "KKB"):
        yazan[K[dizi == "KKB"][3]] = B[0]
    elif dizi not in ("KK", ""):
        raise Belirsiz("OZEL_BURC_YAZISI")
    if ortak and re.search(r"\d", t):
        raise Belirsiz("OZEL_BURC_YAZISI")
    o = []
    for n in (0, 1):
        p = parca[n]
        T = [] if ortak else tarihler(p)
        yil = {y for y in (kisi[n][3], *(x[2] for x in T)) if y} | {int(y) for y in re.findall(r"(?<!\d)(?:19|20)\d\d(?!\d)", p)}
        if len(yil) > 1 or any(x[:2] != tuple(kisi[n][1:3]) for x in T):
            raise Belirsiz("OZEL_BURC_YAZISI")
        yil = next(iter(yil), None)
        for *_, b, s in T:
            p = p[:b] + " " * (s - b) + p[s:]
        kalan = [w for w in re.findall(r"[^\W\d_]+(?:'[^\W\d_]+)?|\d+", p) if w not in BAG]
        if emin[n] and kalan and not yil:                  # yil yazan saat ve sehir de yazar; yil yoksa anlasilmayan soz
            raise Belirsiz("OZEL_BURC_YAZISI")
        D, b = olasi(*kisi[n][1:3], yil), yazan[n]
        if b and b not in D:
            raise Belirsiz("OZEL_BURC_TARIH_UYMUYOR")
        if (not b or not emin[n]) and len(D) != 1:
            raise Belirsiz("OZEL_BURC_HESAP")
        o.append((b or next(iter(D)), "burcu musteri yazmadi, dogum gununden bulundu" if not b else "" if len(D) == 1 else "burc sinirindaki gunde musterinin yazdigi burc kullanildi"))
    return o


BAS_SON = re.compile(r"^(?:[\s,;:()\-\u2013\u2014/]|(?:born|birthday|bday|dob|date of birth|on|is|name|first name)\b|'s\b)+|(?:[\s,;:()\-\u2013\u2014/]|\b(?:born|birthday|bday|dob|date of birth|on|is)\b|'s\b)+$", re.I)


def isim_tarih(t):
    """"Liam, March 8" -> (isim, ay, gun, yil ya da None): bir isim + bir tarih; ikisinin disinda soz varsa isim denetimi durdurur"""
    t = t.replace("\u2019", "'")
    T = tarihler(t)
    if len(T) != 1:
        raise Belirsiz("OZEL_TARIH_OKUNMADI")
    ay, gun, yil, b, s = T[0]
    p = [BAS_SON.sub("", x) for x in (t[:b], t[s:])]
    p = [x for x in p if x and any(c.isalnum() for c in x)]
    if len(p) != 1:
        raise Belirsiz("OZEL_TARIH_OKUNMADI")
    return p[0], ay, gun, yil
