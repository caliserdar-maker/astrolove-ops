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
import giris  # noqa: E402
import ozel as O  # noqa: E402
import ozel_uret as U  # noqa: E402

hata, GORULEN = [], set()
KOK = Path(__file__).resolve().parents[2]
ACILAN = {"gelinoyun", "ikitelefon", "onikiev", "takvim_basili", "takvim", "bulusma"}                                       # Serdar'in ayri onayiyla acilan urunler (onay sozu config "not"unda): acilista bu satir da degisir
PLAN = {"ikitelefon": "ikitelefon", "bulusma": "bulusma", "onikiev": "onikiev", "gelinoyun": "gelinoyun", "dogumraporu": "dogumraporu", "takvim": "takvim", "takvim_basili": "../etsy/set_takvim"}      # urun -> scripts/etsy/dijital_<plan>.json (ilandaki sorular)
IYI = {"ikitelefon": ["Virgo", "Liam", "Taurus", "Olivia", "Midnight Blue"],
       "bulusma": ["Midnight Blue", "Liam, March 8", "Olivia, October 28", "Liam Pisces, Olivia Scorpio", "June 14 / the café on Main Street / a song title"],
       "onikiev": ["Scorpio", "Olivia", "Pisces", "Liam", "Midnight Blue"],
       "gelinoyun": ["Olivia, October 28", "Liam, March 8", "Bridal Shower", "Scorpio and Pisces", "1. At a friend's rooftop party\n2. Liam\n4. 4.5 years\nTie-breaker: June 14, 2022"],
       "dogumraporu": ["Olivia", "October 28, 1996, 7:42 PM", "Chicago, Illinois, USA", "Midnight Blue", "For Olivia,\nso you can see what I have always seen in you.\nWith love, Mom"],
       "takvim": ["Olivia, February 27", "Liam, November 8", "Pisces, Scorpio", "Midnight Blue", "1) June 14, 2022 2) May 3, First kiss 3) To many more Tuesdays 4) Our Third Year"]}
IYI["takvim_basili"] = IYI["takvim"]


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
    p = json.loads((KOK / f"scripts/etsy/{PLAN[u] if '/' in PLAN[u] else 'dijital_' + PLAN[u]}.json").read_text(encoding="utf-8"))
    if soz(p["sorular"]) != soz(O.SORU[u]):
        hata.append(f"{u}: sorular ilandakiyle ayni degil")
    if [f(lid) for f in (G.ozel_dijital, G.ozel_baski)] != [{"urun": u, "sorular": O.SORU[u]}, None][::-1 if u in O.BASILI else 1] or G.ozel_dijital("1") is not None or G.ozel_baski("1") is not None:
        hata.append(f"{u}: ozel_dijital")
    x_ = O.kalem(u, IYI[u])
    if giris.ozel_urun(x_) != u or sorted(giris.yazili(x_)) != sorted(z for q, c in zip(O.SORU[u], IYI[u]) if q["question_type"] != "dropdown" for z in c.splitlines()):
        hata.append(f"{u}: siparis girisi (giris.py) urunu tanimiyor ya da yazilanlari maskelemiyor")
    i = oku(u, IYI[u])
    if not isinstance(i, dict):
        raise SystemExit(f"FAIL {u}: ornek siparis okunmadi: {i}")
    bekle(f"{u}: dogru siparis", i, urun=u, teslim="baski" if u == "takvim_basili" else "dijital", altin=2)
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
for d in ("June 14 / place: Rome / none", "June 14 / Rome / Song: Perfect", "June 14 / Rome / Perfect (song)", "1. June 14 / 2. Rome / 3. Perfect", "June 14 / Ro\nme / Perfect"):
    if (c_ := bk(o=d)) not in ("YER_TUTUCU_CEVAP", "OZEL_GUN_YER_SARKI"):
        hata.append(f"ozel kutu durmaliydi: {d}: {c_}")
bekle("ozel kutu: yer ve sarki yok", bk(o="June 14 / no place / no song"), gun="June 14", yer="", sarki="")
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
for d, o, kn in (("1. A park 2. b 3. c 4. d 5. e 6. f 7. g 8. h Tie-breaker: June 14", ["A park", *"bcdefgh", "June 14"], TAM), ("1) Party (2019)\n2) Liam", ["Party (2019)", "Liam", *BOS[2:]], ATLA), ("Q1. Party Q2. 4.5 years", ["Party", "4.5 years", *BOS[2:]], ATLA),
                 ("2. Liam\n4) 2-3 years\n8. none\nTie breaker - 6/14/2022", ["", "Liam", "", "2-3 years", "", "", "", "", "6/14/2022"], ATLA), ("1. none 2. none", BOS, ""), ("Question 1: a\nAnswer 2: the last question\n3. c", ["a", "the last question", "c", *BOS[3:]], ATLA), ("tie-breaker: June 14, 2022", [*BOS[:8], "June 14, 2022"], ATLA), 
                 ("Answers: (1) Hinge (2) Liam", ["Hinge", "Liam", *BOS[2:]], ATLA), ("1 At a party\n2 Liam", ["At a party", "Liam", *BOS[2:]], ATLA), ("#1 Hinge #2 Liam", ["Hinge", "Liam", *BOS[2:]], ATLA), ("4. 4.5 years\n5. At 6:30 pm", [*BOS[:3], "4.5 years", "At 6:30 pm", *BOS[5:]], ATLA),
                 ("2. He said \"I love you\" first\n3. Olive Garden \u2014 downtown\n4) 3 - 4 years\nTie-breaker: On June 14, 2022.", ["", "He said \u201cI love you\u201d first", "Olive Garden, downtown", "3 to 4 years", "", "", "", "", "June 14, 2022"], ATLA)):
    bekle(f"cevaplar: {d}", gl(c=d), cevap=o, kontrol=kn)
for d, n in (("At a party, Liam, taco", "OZEL_CEVAP7"), ("1.Party 2.Liam 3.Rome 4.2 years", "OZEL_CEVAP7"), ("7. Pizza 8.2 weeks in Bali", "OZEL_CEVAP7"), ("8. Hawaii\nJune 14, 2022", "OZEL_CEVAP7"), ("1. a 2 - b", "OZEL_CEVAP7"), ("1. a 3. b 2. c", "OZEL_CEVAP7"), ("1. a 1. b", "OZEL_CEVAP7"), ("1. " + "x" * 61, "OZEL_SOZ_UZUN"), ("1. party ❤", "OZEL_SOZ_HARF")):
    bekle(f"cevaplar durur: {d}", gl(c=d), n)
for d in ("1. We met in 5. Avenue", "1. Coffee shop, 2 Liam", "1. Coffee shop.2. Liam", "1. A table for 2. It was fun", "3. Our family of 4. Us", "1) Party (table 2) by the bar", "1. Party\n2. Liam 3. Rome", "1) Party 2. Liam", "1. Where did we meet? Party",
          "3) May 4) 2 years", "1. Party #2 Liam"):
    bekle(f"cevaplar belirsiz, durur: {d}", gl(c=d), "OZEL_CEVAP7")
for d in ("1. Song: Perfect", "1. you choose"):
    bekle(f"cevaplar: basilacak soz degil: {d}", gl(c=d), "YER_TUTUCU_CEVAP")

# --- Gunes'in burcu: bilinen gecis anlari (2000 ve 2020 ekinoks / gundonumu, UTC, yayinlanmis degerler) ve sinir gunleri
import datetime  # noqa: E402
import dogum  # noqa: E402
import dogum_yeri  # noqa: E402
for z, x in (((2000, 3, 20, 7, 35), 0), ((2000, 6, 21, 1, 48), 90), ((2000, 9, 22, 17, 28), 180), ((2000, 12, 21, 13, 37), 270), ((2020, 3, 20, 3, 50), 0), ((2020, 9, 22, 13, 31), 180)):
    if abs((dogum.gunes(datetime.datetime(*z)) - x + 180) % 360 - 180) > .02:
        hata.append(f"Gunes boylami {z}")
for g, b in (((3, 20), {"Pisces", "Aries"}), ((3, 15), {"Pisces"}), ((2, 29), {"Pisces"}), ((1, 1), {"Capricorn"}), ((7, 23), {"Cancer", "Leo"})):
    if dogum.olasi(*g) != b:
        hata.append(f"olasi burclar {g}")

# --- dogum haritasi raporu (bugun sabit: yas siniri takvimle degismesin)
O.bugun = lambda: datetime.date(2026, 12, 24)
dr = lambda **k: oku("dogumraporu", [k.get("i", "Olivia"), k.get("z", "October 28, 1996, 7:42 PM"), k.get("y", "Chicago, Illinois, USA"), "Pure White", k.get("it", "none")])
bekle("rapor: dogru", dr(), isim1="Olivia", tarih="1996-10-28", saat="19:42", yer="Chicago, Illinois", ithaf=[], dosya_sayisi=2, renk="PW")
for d, t, sa in (("October 28, 1996, unknown", "1996-10-28", None), ("10/28/1996 19:42", "1996-10-28", "19:42"), ("Feb 29, 1996, 6:10 AM", "1996-02-29", "06:10"), ("October 28, 1996, noon", "1996-10-28", "12:00")):
    bekle(f"rapor zamani: {d}", dr(z=d), tarih=t, saat=sa)
for d, n in (("October 28, 1996", "OZEL_SAAT_YOK"), ("October 28, 1996 7:42", "OZEL_SAAT_IKI_TURLU"), ("October 28 7:42 PM", "OZEL_TARIH_YIL_YOK"), ("Feb 29, 1997, 6:10 AM", "OZEL_TARIH_YOK"), ("5/6/1990 7:42 PM", "OZEL_TARIH_IKI_TURLU"),
             ("October 27, 1996, 1:30 AM", "OZEL_SAAT_YAZ_SAATI"), ("April 7, 1996, 2:30 AM", "OZEL_SAAT_YAZ_SAATI"), ("June 1, 1910, 5:00 AM", "OZEL_TARIH_ESKI"), ("June 1, 2015, 5:00 AM", "OZEL_YAS"), ("October 28, 1996, around noon", "OZEL_SAAT_OKUNMADI")):
    bekle(f"rapor zamani durur: {d}", dr(z=d), n)
for d, y in (("Paris, France", "Paris, France"), ("Springfield, Illinois", "Springfield, Illinois"), ("İstanbul, Türkiye", "Istanbul, Turkey"), ("London, UK", "London, England")):
    bekle(f"rapor yeri: {d}", dr(y=d), yer=y)
for d, n in (("Springfield, USA", "OZEL_YER_IKI_TURLU"), ("Portland, USA", "OZEL_YER_IKI_TURLU"), ("Paris", "OZEL_YER_ULKE_YOK"), ("Atlantis, Greece", "OZEL_YER_BULUNMADI"), ("Tromso, Norway", "OZEL_YER_KUTUP")):
    bekle(f"rapor yeri durur: {d}", dr(y=d), n)
for y in ("Springfield, Illinois", "Calgary, Alberta, Canada", "Saskatoon, Saskatchewan, Canada", "Montreal, Quebec, Canada"):
    bekle(f"rapor: 1967 oncesi ABD / Kanada, saat dilimi sehri degil: {y}", dr(z="May 2, 1958, 7:00 PM", y=y), "OZEL_SAAT_1967")
bekle("rapor: 1967 oncesi, saat dilimi sehri", dr(z="May 2, 1958, 7:00 PM", y="New York, NY"), saat="19:00", yer="New York, New York")
if [datetime.datetime(*t, tzinfo=dogum_yeri.ZoneInfo(z)).utcoffset().total_seconds() for z, t in (("Europe/Oslo", (1962, 7, 1)), ("Europe/London", (1944, 7, 1)), ("America/New_York", (1948, 8, 1)))] != [7200, 7200, -14400]:
    hata.append("saat dilimi verisi 1970 oncesi yerel saatleri tutmuyor")
bekle("rapor: ithaf uc satir", dr(it="For Olivia,\nlove you.\nMom"), ithaf=["For Olivia,", "love you.", "Mom"])
bekle("rapor: ithaf tek satir", dr(it="Love you. Mom"), ithaf=["", "Love you. Mom", ""])
for d in ("For Olivia, love you always, Mom", "Dear Olivia, you are my moon. With love, Mom"):
    bekle(f"rapor: tek satirda hitap ve kapanis: {d}", dr(it=d), "OZEL_ITHAF")
for d, v in (("NYC, NY", "New York City, New York"), ("Philly, PA", "Philadelphia, Pennsylvania"), ("CHICAGO, IL", "Chicago, Illinois")):
    bekle(f"rapor yeri kisaltma: {d}", dr(y=d), yer=v)
bekle("rapor: ithaf dort satir", dr(it="a\nb\nc\nd"), "OZEL_ITHAF")
for d in ("For Olivia,/You are my star/With love, Mom", "1. For Olivia\n2. You are my star\n3. With love, Mom", "Message: You are my star", "With love, Mom\nYou are my star\nFor Olivia,", "To the moon\nand back"):
    if (c_ := dr(it=d)) not in ("OZEL_ITHAF", "YER_TUTUCU_CEVAP"):
        hata.append(f"rapor: ithaf durmaliydi: {d}: {c_}")
bekle("rapor: ithaf yok", dr(it="No dedication"), ithaf=[])
bekle("rapor: ithaf iki satir", dr(it="For Olivia\nYou are my star"), ithaf=["For Olivia", "You are my star", ""])
for d in ("Olivia aka Liv", "Just Olivia", "Olivia."):
    bekle(f"isimde baska soz: {d}", dr(i=d), "OZEL_ISIM_EK")
bekle("rapor: Jr.", dr(i="John Jr."), isim1="John Jr.")
bekle("rapor: iki isim", dr(i="Olivia and Liam"), "OZEL_IKI_ISIM")
GORULEN.add("OZEL_SAAT_GEREK")                             # uretimde verilir (Ay ve gezegenler orada hesaplanir): ozel_uret.dogumraporu

# --- 2027 takvimi
tk = lambda t="none", k1="Olivia, February 27", k2="Liam, November 8", b="Pisces, Scorpio", renk="Midnight Blue", u="takvim": oku(u, [k1, k2, b, renk, t])
bekle("takvim: isim burcuyla tasinir", tk(k1="Liam, November 8", k2="Olivia, February 27", b="Scorpio, Pisces"), cift="PISCES_SCORPIO", isim1="Olivia", dogum1="02-27", isim2="Liam", dogum2="11-08", takvim={}, dosya_sayisi=4)
bekle("takvim: acik zemin 2 dosya", tk(renk="Light Cream"), dosya_sayisi=2)
bekle("takvim: basili 26 sayfa", tk(u="takvim_basili"), teslim="baski", dosya_sayisi=26)
bekle("takvim: dogum gunsuz, ayni burc", tk(k1="Emma, no birthday", k2="Noah", b="both Gemini"), cift="GEMINI_GEMINI", isim1="Emma", dogum1="", dogum2="")
TAM_T = {"tarih": "2022-06-14", "ozel": [{"gun": "05-03", "ad": "First kiss"}], "mesaj": "To many more", "kapak": "Our Year"}
for d, v in (("1) June 14, 2022\n2) May 3 - First kiss\n3) To many more\n4) Our Year", TAM_T), ("1. June 14, 2022\n2. May 3: First kiss\n3. To many more\n4. Our Year", TAM_T), ("1) None 2) none 3) Happy anniversary, my love! 4) none", {"mesaj": "Happy anniversary, my love!"}),
             ("3) 10 years, 2 dogs, 1 home", {"mesaj": "10 years, 2 dogs, 1 home"}), ("1. May 3. 2. June 4: Kiss", {"yildonumu": "05-03", "ozel": [{"gun": "06-04", "ad": "Kiss"}]}), ("1) 14.06.2022", {"tarih": "2022-06-14"})):
    bekle(f"takvim satirlari: {d}", tk(d), takvim=v)
for d, n in (("June 14 2022, hello", "OZEL_TAKVIM_SATIR"), ("1) Met June 14, 2022; married May 5, 2023", "OZEL_TAKVIM_SATIR"), ("1) June 14\n2 May 3 kiss\n3) Hi", "OZEL_TAKVIM_SATIR"), ("1) June 14, 2022\n3) Line one\nline two", "OZEL_TAKVIM_SATIR"),
             ("1) We got married on June 14 2) Dog's birthday, March 3; July 9 Moving day", "OZEL_TAKVIM_COK_TARIH"), ("1) 2/29/2020", "OZEL_29_SUBAT"), ("1) June 14, 1948", "OZEL_TAKVIM_YIL"), ("1) 6/7/2022", "OZEL_TARIH_IKI_TURLU"),
             ("2) May 3 our very first real date", "OZEL_SOZ_UZUN"), ("3) " + "x" * 121, "OZEL_SOZ_UZUN")):
    bekle(f"takvim durur: {d[:50]}", tk(d), n)
TO = {"tarih": "2022-06-14"}
for d, v in (("1. June 14, 2022 3. We met in December. 4. Year Six", {**TO, "mesaj": "We met in December.", "kapak": "Year Six"}), ("1) June 14, 2022 2) June 5 trip in May 4) Year Six", {**TO, "ozel": [{"gun": "06-05", "ad": "trip in May"}], "kapak": "Year Six"}), ("2) May 3: First kiss", {"ozel": [{"gun": "05-03", "ad": "First kiss"}]}),
             ("2) May 3, First kiss; June 4 Moving day", {"ozel": [{"gun": "05-03", "ad": "First kiss"}, {"gun": "06-04", "ad": "Moving day"}]}), ("1. We married on May 3. 2. June 4: Kiss", {"yildonumu": "05-03", "ozel": [{"gun": "06-04", "ad": "Kiss"}]}),
             ("3) June 2022 was our start 4) June 14, 2022", {"mesaj": "June 2022 was our start", "kapak": "June 14, 2022"}), ("3. May you always laugh", {"mesaj": "May you always laugh"}), ("1) May 3, 2020 3) Hi", {"tarih": "2020-05-03", "mesaj": "Hi"})):
    bekle(f"takvim ay + rakam: {d}", tk(d), takvim=v)
for d in ("3) Married in May 4) Year Six 1) x", "1) Married in May 4) Year Six", "1) June 14, 2022 2) Kiss May 3) Hello", "1) June 14, 2022 2) Kiss May 3. Hello", "1) June 14, 2022 2) June 1 trip, May 3: kiss", "3) See you on May 4. Love", "3) We met May 1. Love",
          "1) Married in May 4. Our day", "1) Married in May. 4. Our day", "1) 3. June 2022", "2) 3. May First kiss", "3. June 2022", "4. March First kiss", "2) May 3 trip) home", "2) Kiss in May. 3. Hello", "2) Kiss Dec. 3. Hello"):
    bekle(f"takvim ay + rakam durur: {d}", tk(d), "OZEL_TAKVIM_SATIR")
for d, v in (("1) 5 June 2022", {"tarih": "2022-06-05"}), ("2) 3 May First kiss", {"ozel": [{"gun": "05-03", "ad": "First kiss"}]}), ("3) 5 years down, forever to go 4) 5 Years of Us", {"mesaj": "5 years down, forever to go", "kapak": "5 Years of Us"}), ("3) 2 hearts, 1 love", {"mesaj": "2 hearts, 1 love"}),
             ("3) Message: I love you 4) Cover line: Our Year", {"mesaj": "I love you", "kapak": "Our Year"}), ("1) Day we met or married: June 14, 2022", TO), ("1) Tuesday, June 14, 2022", TO), ("2) First kiss (May 3)", {"ozel": [{"gun": "05-03", "ad": "First kiss"}]}),
             ("2) May 3 First kiss!", {"ozel": [{"gun": "05-03", "ad": "First kiss"}]}), ("1) Wedding day June 14, 2027", {"tarih": "2027-06-14"}), ("1) June 14, 2022 2) 3) I love you 4) Our Year", {**TO, "mesaj": "I love you", "kapak": "Our Year"}),
             ("1. June 14, 2022\n3. To my love\n4. Our Year", {**TO, "mesaj": "To my love", "kapak": "Our Year"}), ("3) To my family of four, I love you", {"mesaj": "To my family of four, I love you"})):
    bekle(f"takvim bicimi: {d}", tk(d), takvim=v)
for d in ("1) June 14, 2022 3) To my family of 4. I love you all", "3) Happy anniversary number 4. I love you", "3) Our little family of 4: us, Max and Bella", "3) Meet me at 4: always", "3) Our 4. year together", "2) June 5 Baby 3. Our joy", "3. Our family of 4. Forever",
          "1. June 14, 2022 2. none 3. To my family of 4. I love you", "3) A table (for 4) us", "3. We are 4. Always", "3) Message - I love you", "4) Our Year (default)", "3) Please write I love you", "2) May 3 kiss\n3 Hello you"):
    bekle(f"takvim bicimi durur: {d}", tk(d), "OZEL_TAKVIM_SATIR")
for d in ("3. Baby makes 4. Love you all", "1. June 14, 2022 2. none 3. I love you 4. Our Year", "3) I love you 4 - Our Year", "3) I love you #4 Our Year", "3) Dear Olivia: 1 year, 2 cats, 3 cities, 4 jobs", "1) June 14, 2022\n2) May 3 kiss 3) Hi\n4) Our Year",
          "2) May 3-10 trip", "2) May 3 to 10 trip", "2) May 3 & 10 trips", "2) May 3 '23 trip", "2) May 3 is our dog day", "2) Extra: May 3 kiss", "2) May 3 kiss on"):
    bekle(f"takvim belirsiz, durur: {d}", tk(d), "OZEL_TAKVIM_SATIR")
for d in ("3) I love you Cover line: Our Year", "3) you choose", "3) same as above", "3) idk", "4) no cover line needed", "3) please write I love you", "3) Can it say I love you", "3) (message) I love you", "3) whatever you like"):
    if (c_ := tk(d)) not in ("YER_TUTUCU_CEVAP", "OZEL_TAKVIM_SATIR"):
        hata.append(f"takvim: basilacak soz degil, durmaliydi: {d}: {c_}")
for d, v in (("1 - June 14, 2022\n2 - May 3 First kiss\n3 - To many more\n4 - Our Year", TAM_T), ("#1 June 14, 2022\n#3 Hi", {**TO, "mesaj": "Hi"}), ("2) First kiss on May 3", {"ozel": [{"gun": "05-03", "ad": "First kiss"}]}), ("2) May 3 + First kiss", {"ozel": [{"gun": "05-03", "ad": "First kiss"}]}),
             ("1) June 14, 2022\n2) May 3 First kiss\n3) \u201cTo the moon,\u201d you said: and back\n4) Our Year", {**TAM_T, "mesaj": '"To the moon," you said: and back'}), ("1) Our relationship began June 14, 2022", TO)):
    bekle(f"takvim okunur: {d}", tk(d), takvim=v)
bekle("takvim: emojili mesaj durur", tk("3) I love you \u2764\ufe0f\n4) Our Year"), "OZEL_SOZ_HARF")
for d in ("1) Our anniversary: June 14, 2027", "1) First anniversary: June 14, 2022", "1) June 14, 2027"):
    bekle(f"takvim yili durur: {d}", tk(d), "OZEL_TAKVIM_YIL")
for d, v in (("John Jr.", "John Jr"), ("AL", "Al"), ("DJ", "DJ"), ("J.R.", "J.R."), ("OLIVIA", "Olivia")):
    bekle(f"takvim isim: {d}", tk(k1=f"{d}, February 27"), isim1=v)
for d in ("Olivia blank", "Olivia TBD", "Olivia nope", "Olivia -", "Olivia Skip", "Olivia No", "Olivia none", "Olivia Unknown"):
    bekle(f"takvim isim durur: {d}", tk(k1=d), "OZEL_TAKVIM_ISIM")
bekle("takvim: No ile biten gercek isim", tk(k1="Eleno, February 27"), isim1="Eleno")
bekle("takvim: 29 Subat dogum gunu", tk(k1="Olivia, February 29"), "OZEL_29_SUBAT")
bekle("takvim: burclar ters sirada, dogum gunleri belirler", tk(b="Scorpio, Pisces"), isim1="Olivia", burc1="Pisces", isim2="Liam", burc2="Scorpio")
bekle("takvim: burc dogum gununu tutmuyor", tk(b="Leo, Scorpio"), "OZEL_BURC_TARIH_UYMUYOR")
bekle("takvim: ayni isim", tk(k2="olivia, November 8"), "OZEL_ISIM_AYNI")
g_ = O.gizli(tk("1) June 14, 2022 2) May 3 First kiss 3) To many more 4) Our Year"))
if not {"First kiss", "To many more", "Our Year"} <= set(g_):
    hata.append("takvim: maske listesi")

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
# --- takvim kapisi: "<N> years" okumasi; tek yazili gun ("Five years", ozel gunun adi) cokmez
import takvim_kapi  # noqa: E402
for S, v, benzer, bek_ in ((["Five years"], [.9], .95, False), (["Trip"], [.9], .95, False), (["Day", "05"], [.9, .9], .95, False), (["Paris", "trip"], [.9, .9], .95, False),
                           (["15 years", "15"], [.9, .9], .8, False), (["15 years", "15"], [.9, .9], .95, True)):
    if takvim_kapi.rakam_yakin(S, v, lambda x: benzer) is not bek_:
        hata.append(f"takvim kapisi yakin sayi {S} {benzer}")
import kapi  # noqa: E402
import numpy as np  # noqa: E402
import cv2  # noqa: E402
yaz = lambda t: kapi.yazi_maske(t, G.KOK / "assets/fonts/EBGaramond-Italic.ttf", 400, .1)
def kucuk(t):                                              # 300 dpi kapaktaki boy; sag kenarda bir piksellik cizgi kayip
    k = kapi.kirp(yaz(t)).astype(np.float32)
    return cv2.resize(k, (round(56 * k.shape[1] / k.shape[0]), 56), interpolation=cv2.INTER_AREA)[:, :-1] > .5
for t in ("LIAM", "ZOÉ", "CHRISTOPHER"):
    p, oran = takvim_kapi.isim_leke(kucuk(t), yaz(t), kapi)
    p <= .003 and oran <= 1 or hata.append(f"takvim kapisi dogru isim {t}: {p:.4f} {oran:.2f}")
for t, y in (("LIAM", "LIAN"), ("ZOÉ", "ZOË"), ("CHRISTOPHER", "CHRISTOFER"), ("AL", "AI")):
    p, oran = takvim_kapi.isim_leke(kucuk(y), yaz(t), kapi)
    p > .005 or oran > 1 or hata.append(f"takvim kapisi yanlis isim gecti {t} / {y}: {p:.4f} {oran:.2f}")
# --- poppler.sh: pdftoppm yoksa kurar, varsa kurmaz, kurulamazsa durur; hat.sh takvimde cagirir
import shutil  # noqa: E402
import subprocess  # noqa: E402
with tempfile.TemporaryDirectory() as td:
    td = Path(td)
    for kurar, var, bek_ in ((True, False, (True, True)), (True, True, (False, True)), (False, False, (True, False))):
        [p.unlink() for p in td.iterdir()]
        (td / "sudo").write_text(f'#!{shutil.which("bash")}\necho "$*" >> "{td}/kayit"\n' + (f': > "{td}/pdftoppm"; {shutil.which("chmod")} 755 "{td}/pdftoppm"\n' if kurar else "")), (td / "sudo").chmod(0o755)
        if var:
            (td / "pdftoppm").write_text(""), (td / "pdftoppm").chmod(0o755)
        r = subprocess.run([shutil.which("bash"), str(Path(__file__).resolve().parent / "poppler.sh")], env={"PATH": str(td)}, capture_output=True, text=True)
        cagri = (td / "kayit").is_file() and "poppler-utils" in (td / "kayit").read_text()
        (cagri, r.returncode == 0) == bek_ or hata.append(f"poppler.sh {kurar} {var}: {cagri} {r.returncode} {r.stderr[:100]}")
'"$URUN" = takvim ]; then bash "$S/poppler.sh"' in (Path(__file__).resolve().parent / "hat.sh").read_text() or hata.append("hat.sh poppler.sh cagirmiyor")
# --- iki dogum gununun ortasi: artik yil gunu yutmaz; ureten eski hesapla gelirse kapi durdurur
for d1, d2, bek_ in (("04-30", "12-31", [(8, 30), (3, 1)]), ("07-16", "12-27", [(10, 6), (4, 6)]), ("02-27", "11-08", [(7, 4), (1, 2)]), ("02-29", "12-31", [(7, 31), (1, 29)])):
    v = [g for _, g in takvim_kapi.orta_gunler(d1, d2)[1]]
    v == bek_ or hata.append(f"orta gun {d1} {d2}: {v}")
OUR = """def our_days(b1, b2):
    d1, d2 = sorted((b1, b2)); L = (d2 - d1).days
    if L <= 1 or L >= 364: return []
    return [d1 + timedelta(days=L // 2), (date(%s, d2.month, d2.day) + timedelta(days=(365 - L) // 2)).replace(year=2027)]
"""
with tempfile.TemporaryDirectory() as td:
    (Path(td) / "takvim/astro").mkdir(parents=True)
    for yil, a, b, bek_ in ((2026, "07-16", "12-27", True), (2027, "07-16", "12-27", False), (2027, "02-27", "11-08", True), (2026, "05-05", "05-06", True), (2026, "05-05", "", True)):
        (Path(td) / "takvim/astro/run18.py").write_text(OUR % yil)
        takvim_kapi.ortak_gun({"dogum1": a, "dogum2": b}, Path(td))[0] is bek_ or hata.append(f"Our Day kapisi {yil} {a} {b}")
print("\n".join(hata) or "test_ozel PASS")
sys.exit(bool(hata))
