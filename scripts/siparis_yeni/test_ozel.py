#!/usr/bin/env python3
"""ozel.py testi (24 Ara 2026; ag yok, tasarim gerekmez): kisiye ozel dijital urunlerin okunmasi. Her kural bilinen dogru + bilinen yanlis ornekle. Cikis 0 = PASS."""
import copy
import io
import itertools
import json
import sys
import tarfile
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import girdi as G  # noqa: E402
import ozel as O  # noqa: E402
import ozel_uret as U  # noqa: E402

hata, GORULEN = [], set()
KOK = Path(__file__).resolve().parents[2]
ACILAN = {"onikiev"}                                       # Serdar'in ayri onayiyla acilan urunler (onay sozu config "not"unda): acilista bu satir da degisir
PLAN = {"ikitelefon": "ikitelefon", "bulusma": "bulusma", "onikiev": "onikiev", "gelinoyun": "gelinoyun"}                        # urun -> scripts/etsy/dijital_<plan>.json (ilandaki sorular)
IYI = {"ikitelefon": ["Virgo", "Liam", "Taurus", "Olivia", "Midnight Blue"],
       "bulusma": ["Midnight Blue", "Liam, March 8", "Olivia, October 28", "Liam Pisces, Olivia Scorpio", "June 14 / the café on Main Street / a song title"],
       "onikiev": ["Scorpio", "Olivia", "Pisces", "Liam", "Midnight Blue"],
       "gelinoyun": ["Olivia, October 28", "Liam, March 8", "Bridal Shower", "Scorpio and Pisces", "1. At a friend's rooftop party 2. Liam 4. 4.5 years Tie-breaker: June 14, 2022"]}


def oku(u, c, kaynak="sahte", f=None):
    k = {"receipt_id": 1, "kaynak": kaynak, "kalemler": [O.kalem(u, c)]}
    if f:
        k = copy.deepcopy(k)
        f(k["kalemler"][0]["varyasyon"], k["kalemler"][0])
    try:
        return G.oku(k)
    except G.Dur as e:
        return str(e)


def bekle(ad, i, neden=None, **alan):
    GORULEN.add(neden)
    if neden and i != neden or not neden and (isinstance(i, str) or any(i[a] != d for a, d in alan.items())):
        hata.append(f"{ad}: beklenen {neden or alan}, cikan {i}")
    if neden and (len(G.yapilacak(neden)) > 380 or G.yapilacak(neden) == G.yapilacak("BOYLE_BIR_NEDEN_YOK")) and neden not in ("ALAN_DEGERI_YOK", "ALAN_TEKRARLI", "BILINMEYEN_ALAN", "ADET"):
        hata.append(f"{ad}: ne yapilacagi yazmiyor")


def yerine(u, n, d):
    c = list(IYI[u])
    c[n] = d
    return c


# --- her urunde ortak
AYAR, KAPALI = G.AYAR, Path(tempfile.mkdtemp()) / "kapali.json"
KAPALI.write_text(json.dumps({"acik": True, **{f"{u}_acik": False for u in O.SORU}}))
T = O._tablo()
assert set(T.values()) == set(O.SORU) == set(O.AD) == set(O.OKU) == set(U.URET) == set(IYI) == set(PLAN), "urun listeleri ayni degil"
soz = lambda s: [{a: q.get(a) for a in ("question_type", "question_text", "required", "max_allowed_characters", "instructions", "options") if q.get(a) is not None} for q in s]
for lid, u in T.items():
    p = json.loads((KOK / f"scripts/etsy/dijital_{PLAN[u]}.json").read_text(encoding="utf-8"))
    if soz(p["sorular"]) != soz(O.SORU[u]):
        hata.append(f"{u}: sorular ilandakiyle ayni degil")
    if G.ozel_dijital(lid) != {"urun": u, "sorular": O.SORU[u]} or G.ozel_dijital("1") is not None:
        hata.append(f"{u}: ozel_dijital")
    i = oku(u, IYI[u])
    bekle(f"{u}: dogru siparis", i, urun=u, teslim="dijital", altin=2)
    if json.loads(AYAR.read_text(encoding="utf-8")).get(f"{u}_acik") is not (u in ACILAN):
        hata.append(f"{u}: depodaki anahtar ACILAN ile ayni olmali")
    if u in ACILAN:
        bekle(f"{u}: gercek siparis, anahtar acik", oku(u, IYI[u], "etsy"), **i)
    G.AYAR = KAPALI
    bekle(f"{u}: gercek siparis, anahtar kapali", oku(u, IYI[u], "etsy"), "OZEL_URUN_KAPALI")
    G.AYAR = AYAR
    bekle(f"{u}: soru sirasi onemsiz", oku(u, IYI[u], f=lambda v, x: v.reverse()), **i)
    bekle(f"{u}: adet 2", oku(u, IYI[u], f=lambda v, x: x.update(adet=2)), "ADET")
    bekle(f"{u}: fazladan kutu", oku(u, IYI[u], f=lambda v, x: v.append({"ad": "Note", "deger": "x"})), "BILINMEYEN_ALAN")
    bekle(f"{u}: ayni kutu iki kez", oku(u, IYI[u], f=lambda v, x: v.append(dict(v[0]))), "ALAN_TEKRARLI")
    bekle(f"{u}: deger yok", oku(u, IYI[u], f=lambda v, x: v[0].update(deger=None)), "ALAN_DEGERI_YOK")
    for n, q in enumerate(O.SORU[u]):
        bekle(f"{u}: {n + 1}. cevap bos", oku(u, yerine(u, n, "  ")), "OZEL_CEVAP_EKSIK")
        bekle(f"{u}: {n + 1}. cevap gelmemis", oku(u, IYI[u], f=lambda v, x: v.pop(n)), "OZEL_CEVAP_EKSIK")
        if q["question_type"] == "dropdown":
            bekle(f"{u}: {n + 1}. listede olmayan secim", oku(u, yerine(u, n, "Ophiuchus")), "OZEL_SECIM_TANINMADI")
    for r in U.json.loads(U.PAKET.read_text(encoding="utf-8"))[u]:
        if not (r["uzak"].startswith("gdrive:ASTROLOVE/SIPARIS_YENI/ozel_") and len(r["sha"]) == 64 and r["sha"][:8] in r["uzak"]):
            hata.append(f"{u}: paket satiri")
for kotu in ([], IYI["ikitelefon"][:-1], [*IYI["ikitelefon"][:-1], 5], "x", {"a": 1}):
    try:
        O.kalem("ikitelefon", kotu)
        hata.append(f"kalem {kotu!r} kabul edildi")
    except ValueError:
        pass

# --- iki telefon
it = lambda **k: oku("ikitelefon", [k.get("b1", "Virgo"), k.get("i1", "Liam"), k.get("b2", "Taurus"), k.get("i2", "Olivia"), k.get("renk", "Pure White")])
bekle("iki telefon: isim burcuyla tasinir", it(), cift="TAURUS_VIRGO", isim1="OLIVIA", isim2="LIAM", renk="PW", dosya_sayisi=4)
bekle("iki telefon: ayni burcta 1. kisi solda", it(b2="Virgo"), cift="VIRGO_VIRGO", isim1="LIAM", isim2="OLIVIA")
for a, b in itertools.combinations_with_replacement(O.BURC, 2):
    bekle(f"iki telefon {a} {b}", it(b1=b, b2=a), cift="_".join(sorted((a.upper(), b.upper()))))
for r in O.RENK:
    bekle(f"iki telefon {r}", it(renk=r), renk=G.RENK[r.casefold()][0])
bekle("aksan, kesme, 12 harf", it(i1="Zo&eacute;-Ann O&#39;L", i2="Maximilianaa"), isim1="MAXIMILIANAA", isim2="ZOÉ-ANN O'L")
for ad, d, n in (("13 harf", "Maximilianaaa", "OZEL_ISIM1_UZUN"), ("buyuyunce 13", "Maximilianaß", "OZEL_ISIM1_UZUN"), ("rakam", "Liam2", "OZEL_ISIM_HARF"), ("Kiril", "Лиам", "OZEL_ISIM_HARF"), ("emoji", "Liam❤", "OZEL_ISIM_HARF"),
                 ("bos demek", "none", "YER_TUTUCU_CEVAP"), ("iki satir", "Liam\nMia", "ISIM1_SATIR_YA_DA_GORUNMEZ_KARAKTER"), ("gorunmez", "Li\u200bam", "ISIM1_SATIR_YA_DA_GORUNMEZ_KARAKTER"), ("isaretle baslar", "-Liam", "OZEL_ISIM_HARF")):
    bekle(f"isim {ad}", it(i1=d), n)
bekle("kutunun sonundaki satir sonu onemsiz", it(i1=" Liam\n"), isim2="LIAM", kontrol="")
bekle("2. isim uzun", it(i2="Maximilianaaa"), "OZEL_ISIM2_UZUN")
bekle("isim baska burcun adi: uretilir, insan bakar", it(i1="Taurus"), isim2="TAURUS", kontrol=O.burc_adi_notu(("VIRGO", "TAURUS")))
bekle("isim kendi burcunun adi", it(i1="Virgo"), kontrol="")
assert O.burc_adi_notu(("VIRGO", "TAURUS")) and not O.burc_adi_notu(("LEO", "LEO"), ("LEO", "ANN"))
for d in ("no name", "Optional", "As listed", "My husband", "first name"):
    bekle(f"isim degil: {d}", it(i2=d), "YER_TUTUCU_CEVAP")
for d in ("Liam and Mia", "Liam & Mia", "Liam, Mia"):
    bekle(f"tek kutuda iki isim: {d}", it(i2=d[:12]), "OZEL_IKI_ISIM" if "and" in d else "OZEL_ISIM_HARF")

# --- 78 bulusma karti: serbest yazilan isim + dogum gunu + burc + ozel gun
bk = lambda **k: oku("bulusma", [k.get("renk", "Deep Black"), k.get("k1", "Liam, March 8"), k.get("k2", "Olivia, October 28"), k.get("b", "Liam Pisces, Olivia Scorpio"), k.get("o", "none")])
bekle("bulusma: 1. kisi yazilan ilk kisi", bk(), cift="PISCES_SCORPIO", isim1="Liam", burc1="Pisces", dogum1="March 8", isim2="Olivia", burc2="Scorpio", dogum2="October 28", gun="", yer="", sarki="", dosya_sayisi=5, kontrol="")
bekle("bulusma: Pure White 4 dosya", bk(renk="Pure White"), dosya_sayisi=4)
bekle("bulusma: BUYUK / kucuk yazilan isim", bk(k1="liam, March 8", k2="OLIVIA, October 28"), isim1="Liam", isim2="Olivia", kontrol=O.BUYUDU)
bekle("bulusma: uzun tire", bk(o="June 14 / the bar \u2014 downtown / none"), yer="the bar - downtown")
bekle("bulusma: ayni burc", bk(k2="Olivia, March 1", b="both Pisces"), cift="PISCES_PISCES", burc1="Pisces", burc2="Pisces")
for d, ay in (("Liam - 8 March 1990", "March 8"), ("Liam born on Mar. 8th", "March 8"), ("March 8 Liam", "March 8"), ("Liam (3/18)", "March 18"), ("Liam, 1990-03-08", "March 8"), ("Liam, Feb 29", "February 29"), ("Liam: 8th of March", "March 8")):
    bekle(f"dogum gunu: {d}", bk(k1=d), isim1="Liam", dogum1=ay)
for d, isim in (("May, March 3", "May"), ("Mary Ann, March 3", "Mary Ann"), ("Maximilianaaaa, March 3", "Maximilianaaaa"), ("Zo&eacute;-Ann, March 3", "Zoé-Ann")):
    bekle(f"isim: {d}", bk(k1=d, b="Pisces, Scorpio"), isim1=isim, dogum1="March 3")
for d, n in (("Liam 3/8", "OZEL_TARIH_IKI_TURLU"), ("April 3 May", "OZEL_TARIH_IKI_TURLU"), ("Liam, March 32", "OZEL_TARIH_YOK"), ("Liam, Feb 29, 1991", "OZEL_TARIH_YOK"), ("Liam", "OZEL_TARIH_OKUNMADI"), ("March 8", "OZEL_TARIH_OKUNMADI"), ("Liam March 8 Pisces", "OZEL_TARIH_OKUNMADI"),
             ("Liam March 8, Mia May 3", "OZEL_TARIH_OKUNMADI"), ("Liam and Mia, March 8", "OZEL_IKI_ISIM"), ("Maximilianaaaaa, March 8", "OZEL_ISIM1_UZUN"), ("olivia, March 8", "OZEL_ISIM_AYNI"), ("Лиам, March 8", "OZEL_ISIM_HARF")):
    bekle(f"kisi durur: {d}", bk(k1=d), n)
BULUNDU, SINIR_NOT = "burcu musteri yazmadi, dogum gununden bulundu", "burc sinirindaki gunde musterinin yazdigi burc kullanildi"
for d, kn in (("Liam: Pisces / Olivia: Scorpio", ""), ("Pisces & Scorpio", ""), ("Scorpio and Pisces", ""), ("Olivia is a Scorpio and Liam is a Pisces", ""), ("Pisces (Liam), Scorpio (Olivia)", ""), ("Liam and Olivia: Pisces and Scorpio", ""),
              ("not sure", BULUNDU), ("Liam not sure, Olivia Scorpio", BULUNDU), ("Liam Pisces, Olivia don't know, born 1992, 7:30 pm, Chicago", BULUNDU)):
    bekle(f"burclar: {d}", bk(b=d), burc1="Pisces", burc2="Scorpio", kontrol=kn)
for d, n in (("Pisces", "OZEL_BURC_TARIH_UYMUYOR"), ("Liam Scorpio, Olivia Pisces", "OZEL_BURC_TARIH_UYMUYOR"), ("Liam Pisces moon Leo, Olivia Scorpio", "OZEL_BURC_YAZISI"), ("Me Pisces, him Scorpio", "OZEL_BURC_YAZISI"), ("Liam Pisces", "OZEL_BURC_YAZISI"),
             ("Liam March 9 Pisces, Olivia Scorpio", "OZEL_BURC_YAZISI"), ("Pisces Scorpio 1990", "OZEL_BURC_YAZISI")):
    bekle(f"burclar durur: {d}", bk(b=d), n)
bekle("sinir gunu, burc yazilmis", bk(k2="Olivia, October 23"), burc2="Scorpio", kontrol=SINIR_NOT)
bekle("sinir gunu, obur burc", bk(k2="Olivia, October 23", b="Liam Pisces, Olivia Libra"), burc2="Libra", kontrol=SINIR_NOT)
bekle("sinir gunu, burc yazilmamis", bk(k2="Olivia, October 23", b="not sure"), "OZEL_BURC_HESAP")
bekle("ozel kutu: ucu", bk(o="June 14, 2019 / the Caf&eacute; / Don’t Stop"), gun="June 14", yer="the Café", sarki="Don't Stop")
bekle("ozel kutu: satir satir", bk(o="6/14\nRome\nnone"), gun="June 14", yer="Rome", sarki="")
for d in ("none", "N/A", "none / none / none", "-", "No thanks"):
    bekle(f"ozel kutu bos: {d}", bk(o=d), gun="", yer="", sarki="")
for d, n in (("June 14", "OZEL_GUN_YER_SARKI"), ("our song / Rome / Perfect", "OZEL_GUN_YER_SARKI"), ("June 14 / a / b / c", "OZEL_GUN_YER_SARKI"), ("4/5 / Rome / none", "OZEL_TARIH_IKI_TURLU"), ("June 14 / " + "x" * 41 + " / none", "OZEL_SOZ_UZUN"), ("June 14 / Rome ❤ / none", "OZEL_SOZ_HARF"), ("June 14 / <b> / none", "OZEL_SOZ_HARF"),
             ("June 14 / optional / none", "YER_TUTUCU_CEVAP")):
    bekle(f"ozel kutu durur: {d}", bk(o=d), n)
g_ = O.gizli(bk(k1="Zoé O'Brien, March 8", b="Pisces, Scorpio", o="June 14 / Rome / none"))
if not {"Zoé O'Brien", "ZoeOBrien", "Olivia", "OLIVIA", "Rome", "June 14", "March 8"} <= set(g_) or {"Pisces", "Deep_Black", "PISCES_SCORPIO"} & set(g_):
    hata.append(f"maske listesi {g_}")

# --- cift oyunu
oe = lambda **k: oku("onikiev", [k.get("b1", "Scorpio"), k.get("i1", "Olivia"), k.get("b2", "Pisces"), k.get("i2", "Liam"), k.get("renk", "Pure White")])
bekle("cift oyunu: isim burcuyla tasinir", oe(), cift="PISCES_SCORPIO", burc1="Pisces", isim1="Liam", burc2="Scorpio", isim2="Olivia", renk="PW", dosya_sayisi=5, kontrol="")
bekle("cift oyunu: ayni burcta 1. kisi solda", oe(b2="Scorpio"), cift="SCORPIO_SCORPIO", isim1="Olivia", isim2="Liam")
bekle("cift oyunu: BUYUK ya da kucuk yazilan isim", oe(i1="CHRISTOPHER", i2="mary-ann"), isim2="Christopher", isim1="Mary-Ann", kontrol=O.BUYUDU)
for d, n in ((dict(i2="olivia"), "OZEL_ISIM_AYNI"), (dict(i1="Maximilianaaa"), "OZEL_ISIM1_UZUN"), (dict(i2="Maximilianaaa"), "OZEL_ISIM2_UZUN"), (dict(i2="Лиам"), "OZEL_ISIM_HARF"), (dict(i2="none"), "YER_TUTUCU_CEVAP")):
    bekle(f"cift oyunu durur: {d}", oe(**d), n)

# --- gelin partisi oyunlari
gl = lambda **k: oku("gelinoyun", [k.get("k1", "Olivia, October 28"), k.get("k2", "Liam, March 8"), k.get("e", "Couples Shower"), k.get("b", "Scorpio and Pisces"), k.get("c", "none")])
BOS = [""] * 9
bekle("gelin: 1. kisi yazilan ilk kisi, renk yok", gl(), cift="PISCES_SCORPIO", isim1="Olivia", burc1="Scorpio", dogum1="October 28", isim2="Liam", burc2="Pisces", etkinlik="Couples Shower", renk="", renk_ad="All_Colors", dosya_sayisi=5, cevap=BOS, kontrol="")
bekle("gelin: ayni burc", gl(k1="Maximiliana-Josephin, August 2", k2="Zoë, Aug 9", b="both Leo"), cift="LEO_LEO", isim1="Maximiliana-Josephin", isim2="Zoë")
bekle("gelin: 21 harf", gl(k1="Maximiliana-Josephine, August 2"), "OZEL_ISIM1_UZUN")
bekle("gelin: BUYUK yazilan isim", gl(k1="OLIVIA, October 28", k2="al, March 8"), isim1="Olivia", isim2="Al", kontrol=O.BUYUDU)
bekle("gelin: José ve Jose", gl(k1="José, October 28", k2="JOSE, March 8"), "OZEL_ISIM_AYNI")
bekle("gelin: burclar numarali", gl(b="1. Scorpio 2. Pisces"), burc1="Scorpio")
bekle("gelin: burclar 1st 2nd", gl(b="1st: Scorpio, 2nd person: Pisces"), burc1="Scorpio")
TAM, ATLA = O.CEVAP7, O.CEVAP7 + " (yazilmayan ya da atlanan numara var)"
for d, o, kn in (("1. a 2. b 3. c 4. d 5. e 6. f 7. g 8. h Tie-breaker: June 14", [*"abcdefgh", "June 14"], TAM), ("1) Party (2019)\n2) Liam", ["Party (2019)", "Liam", *BOS[2:]], ATLA), ("Q1. Party Q2. 4.5 years", ["Party", "4.5 years", *BOS[2:]], ATLA),
                 ("2. Liam\n4) 2-3 years\n8. none\nTie breaker - 6/14/2022", ["", "Liam", "", "2-3 years", "", "", "", "", "6/14/2022"], ATLA), ("1. none 2. none", BOS, ""), ("Question 1: a\nAnswer 2: the last question 3. c", ["a", "the last question", "c", *BOS[3:]], ATLA), ("tie-breaker: June 14, 2022", [*BOS[:8], "June 14, 2022"], ATLA), ("1. We met in 5. Avenue", ["We met in", "", "", "", "Avenue", *BOS[5:]], ATLA),
                 ("Answers: (1) Hinge (2) Liam", ["Hinge", "Liam", *BOS[2:]], ATLA), ("1 At a party\n2 Liam", ["At a party", "Liam", *BOS[2:]], ATLA), ("#1 Hinge #2 Liam", ["Hinge", "Liam", *BOS[2:]], ATLA), ("4. 4.5 years 5. At 6:30 pm", [*BOS[:3], "4.5 years", "At 6:30 pm", *BOS[5:]], ATLA),
                 ("2. He said \"I love you\" first 3. Olive Garden \u2014 downtown 4) 3 - 4 years Tie-breaker: On June 14, 2022.", ["", "He said \u201cI love you\u201d first", "Olive Garden, downtown", "3 to 4 years", "", "", "", "", "June 14, 2022"], ATLA)):
    bekle(f"cevaplar: {d}", gl(c=d), cevap=o, kontrol=kn)
for d, n in (("At a party, Liam, taco", "OZEL_CEVAP7"), ("1.Party 2.Liam 3.Rome 4.2 years", "OZEL_CEVAP7"), ("7. Pizza 8.2 weeks in Bali", "OZEL_CEVAP7"), ("8. Hawaii\nJune 14, 2022", "OZEL_CEVAP7"), ("1. a 2 - b", "OZEL_CEVAP7"), ("1. a 3. b 2. c", "OZEL_CEVAP7"), ("1. a 1. b", "OZEL_CEVAP7"), ("1. " + "x" * 61, "OZEL_SOZ_UZUN"), ("1. party ❤", "OZEL_SOZ_HARF")):
    bekle(f"cevaplar durur: {d}", gl(c=d), n)

# --- Gunes'in burcu: bilinen gecis anlari (2000 ve 2020 ekinoks / gundonumu, UTC, yayinlanmis degerler) ve sinir gunleri
import datetime  # noqa: E402
import dogum  # noqa: E402
for z, x in (((2000, 3, 20, 7, 35), 0), ((2000, 6, 21, 1, 48), 90), ((2000, 9, 22, 17, 28), 180), ((2000, 12, 21, 13, 37), 270), ((2020, 3, 20, 3, 50), 0), ((2020, 9, 22, 13, 31), 180)):
    if abs((dogum.gunes(datetime.datetime(*z)) - x + 180) % 360 - 180) > .02:
        hata.append(f"Gunes boylami {z}")
for g, b in (((3, 20), {"Pisces", "Aries"}), ((3, 15), {"Pisces"}), ((2, 29), {"Pisces"}), ((1, 1), {"Capricorn"}), ((7, 23), {"Cancer", "Leo"})):
    if dogum.olasi(*g) != b:
        hata.append(f"olasi burclar {g}")

# --- paket acma
d = Path(tempfile.mkdtemp())


def tar(*u):
    with tarfile.open(d / "p.tar.xz", "w:xz") as t:
        for ad, b in u:
            x = tarfile.TarInfo(ad)
            x.size = len(b)
            t.addfile(x, io.BytesIO(b))
    return d / "p.tar.xz"


U.ac(tar(("a/b.py", b"P='/mnt/project-files/x'"), ("a/r.bin", b"/mnt/project-files/")), d / "T")
if (d / "T/a/b.py").read_text() != f"P='{(d / 'T').resolve()}/x'" or (d / "T/a/r.bin").read_bytes() != b"/mnt/project-files/":
    hata.append("paket: yol cevirme")
U.ac(tar(("a/r.bin", b"/mnt/project-files/")), d / "T")                          # ayni dosya ikinci pakette de olabilir
for ad, u in (("disari cikan yol", ("../k.py", b"x")), ("ayni adli farkli dosya", ("a/r.bin", b"baska"))):
    try:
        U.ac(tar(u), d / "T")
        hata.append(f"paket: {ad} kabul edildi")
    except SystemExit:
        pass
(d / "T/uretici").mkdir()
(d / "T/uretici/h.py").write_bytes(b"'/mnt/project-files/'")                      # tasarim paketi ham acar; ayni dosya urun paketinde de var
U.ac(tar(("uretici/h.py", b"'/mnt/project-files/'")), d / "T")
if (d / "T/uretici/h.py").read_text() != f"'{(d / 'T').resolve()}/'":
    hata.append("paket: ham acilmis ayni dosya")

# --- tablo: bozuk satir yalniz bu tablodaki ilani durdurur; ilan iki tabloda ise DUR
import sahte_siparis as S  # noqa: E402
asil, O.ILAN = O.ILAN, d / "t.csv"
lid = next(n for n, u in T.items() if u == "ikitelefon")
KAL = {"receipt_id": 1, "kaynak": "sahte", "kalemler": [{"listing_id": int(lid), "sku": None, "adet": 1, "varyasyon": []}]}
for ad, satir in (("sorusu olmayan urun", f"{lid},ikitelefon\n4999999999,yeniurun\n"), ("tekrarli ilan", f"{lid},ikitelefon\n{lid},ikitelefon\n"), ("numara yerine yazi", f"{lid},ikitelefon\nabc,ikitelefon\n")):
    O.ILAN.write_text("listing_id,urun\n" + satir)
    try:
        G.oku(KAL)
        hata.append(f"tablo ({ad}): ozel siparis durmadi")
    except G.Dur as e:
        str(e) == "OZEL_ILAN_TABLOSU" or hata.append(f"tablo ({ad}): {e}")
    bekle(f"tablo ({ad}): cift posteri etkilenmez", G.oku(S.kur("ARIES_LEO")), cift="ARIES_LEO")
poster = S.kur("ARIES_LEO")
O.ILAN.write_text(f"listing_id,urun\n{poster['kalemler'][0]['listing_id']},ikitelefon\n")
try:
    G.oku(poster)
    hata.append("tablo: ilan iki tabloda, durmadi")
except G.Dur as e:
    str(e) == "OZEL_ILAN_TABLOSU" or hata.append(f"tablo, iki tabloda: {e}")
O.ILAN = asil
soz_ = {k for k in G.YAPILACAK if k.startswith("OZEL_")}
if soz_ - GORULEN:
    hata.append(f"kullanilmayan cumle {soz_ - GORULEN}")
print("\n".join(hata) or "test_ozel PASS")
sys.exit(bool(hata))
