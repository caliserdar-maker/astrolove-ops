#!/usr/bin/env python3
"""girdi.py testi (ag yok, tasarim gerekmez): 156 ilan, 84 renk x boy, klasik surum, hatali siparisler. Cikis 0 = PASS."""
import copy
import sys
import json
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import csv  # noqa: E402

import girdi as G  # noqa: E402
import sahte_siparis as S  # noqa: E402

hata = []


def bekle(ad, k, neden=None, **alan):
    try:
        i = G.oku(k)
        sonuc = None
    except G.Dur as e:
        i, sonuc = None, str(e)
    if sonuc != neden or (i and any(i[a] != d for a, d in alan.items())):
        hata.append(f"{ad}: beklenen {neden or alan}, cikan {sonuc or i}")


CIFT = [r["cift"] for r in csv.DictReader(open(G.POSTER_ILAN, encoding="utf-8"))]
assert len(CIFT) == 78
for c in CIFT:
    for t in ("baski", "dijital"):
        bekle(f"ilan {c} {t}", S.kur(c, teslim=t), cift=c, teslim=t, isim1="OLIVIA", isim2="LIAM", klasik=False)
for r, (kod, _) in G.RENK.items():
    for o in G.OLCU:
        for t in ("baski", "dijital"):
            bekle(f"{r} {o} {t}", S.kur("ARIES_LEO", r.title(), o, t), renk=kod, olcu=o)


def degis(f, **kw):
    k = copy.deepcopy(S.kur("PISCES_SCORPIO", **kw))
    f(k["kalemler"][0], k)
    return k


def deger(ad, d):
    def f(x, k):
        [v for v in x["varyasyon"] if v["ad"] == ad][0]["deger"] = d
    return f


# dogru ama alisilmadik
bekle("html kesme", S.kur("ARIES_LEO", isim1="O&#39;Brien"), isim1="O'BRIEN")
bekle("sira ters gelse de isim burcuna gider", degis(lambda x, k: x["varyasyon"].reverse()), isim1="OLIVIA", isim2="LIAM")
bekle("klasik", S.kur("ARIES_LEO", isim1="", isim2="", mesaj=""), isim1="ARIES", isim2="LEO", mesaj=G.KLASIK_MESAJ, klasik=True)
bekle("klasik, Etsy metni", S.kur("ARIES_LEO", isim1="Not requested on this item.", isim2="", mesaj=""), klasik=True)
bekle("klasik ayni burc 11 harf", S.kur("SAGITTARIUS_SAGITTARIUS", isim1="", isim2="", mesaj=""), isim1="SAGITTARIUS", isim2="SAGITTARIUS")
bekle("klasik, tek kutu bicimi", degis(lambda x, k: x.update(varyasyon=x["varyasyon"][:2] + [{"ad": "Personalization", "deger": "Not requested on this item."}])), klasik=True, isim1="PISCES")
bekle("noktali virgulsuz & aynen kalir", S.kur("ARIES_LEO", mesaj="me&not you &copy us"), mesaj="me&not you &copy us")
bekle("isimde cift bosluk", S.kur("ARIES_LEO", isim1="Mary  Ann"), isim1="MARY ANN")
bekle("11 harf", S.kur("ARIES_LEO", isim1="Christopher"), isim1="CHRISTOPHER")
bekle("35 karakter", S.kur("ARIES_LEO", mesaj="a" * 35), mesaj="a" * 35)
bekle("mesajda 5'li inc isareti", S.kur("ARIES_LEO", mesaj="in love in 2024"), mesaj="in love in 2024")
# hatali: DUR
bekle("kutular hic gelmedi", degis(lambda x, k: x.update(varyasyon=x["varyasyon"][:2])), "MESAJ_ALANI_YOK")
bekle("isim kutulari hic gelmedi", degis(lambda x, k: (x["varyasyon"].pop(2), x["varyasyon"].pop(2), x["varyasyon"][2].update(deger=""))), "ISIM_ALANI_YA_DA_BILINMEYEN_ALAN")
bekle("kutu degeri None", degis(lambda x, k: [v.update(deger=None) for v in x["varyasyon"][2:]]), "ALAN_DEGERI_YOK")
bekle("tek kutu dolu", degis(lambda x, k: x.update(varyasyon=x["varyasyon"][:2] + [{"ad": "Personalization", "deger": "Olivia & Liam"}])), "MESAJ_ALANI_YOK")
for t in ("N/A", "none", "-", ".", "123", "Your name", "not sure", "TBA"):
    bekle(f"yer tutucu {t}", S.kur("ARIES_LEO", isim1=t), "YER_TUTUCU_CEVAP")
for t in ("n/a", "—", "?", "N / A", "(none)", "no thanks", "see note", "_"):
    bekle(f"yer tutucu mesaj {t}", S.kur("ARIES_LEO", mesaj=t), "YER_TUTUCU_CEVAP")
bekle("metin olmayan deger", degis(lambda x, k: x["varyasyon"][2].update(deger=False)), "ALAN_DEGERI_YOK")
bekle("bolunmez bosluk", S.kur("ARIES_LEO", isim1="Mary\u00a0Ann"), isim1="MARY ANN")
bekle("12 harf", S.kur("ARIES_LEO", isim1="Christophers"), "ISIM1_UZUN")
bekle("buyuyunce uzayan", S.kur("ARIES_LEO", isim2="Straßenßßßß"), "ISIM2_UZUN")
bekle("36 karakter", S.kur("ARIES_LEO", mesaj="a" * 36), "MESAJ_UZUN")
bekle("iki satir", S.kur("ARIES_LEO", mesaj="a\nb"), "MESAJ_SATIR_YA_DA_GORUNMEZ_KARAKTER")
bekle("gorunmez", S.kur("ARIES_LEO", isim1="An\u200bna"), "ISIM1_SATIR_YA_DA_GORUNMEZ_KARAKTER")
bekle("tek isim bos", S.kur("ARIES_LEO", isim2=" "), "KISISELLESTIRME_EKSIK")
bekle("mesaj bos", S.kur("ARIES_LEO", mesaj=""), "KISISELLESTIRME_EKSIK")
bekle("adet 2", degis(lambda x, k: x.update(adet=2)), "ADET")
bekle("adet yok", degis(lambda x, k: x.pop("adet")), "ADET")
bekle("iki kalem", degis(lambda x, k: k["kalemler"].append(copy.deepcopy(x))), "KALEM_SAYISI")
bekle("bos siparis", {"kalemler": []}, "KALEM_SAYISI")
bekle("baska ilan", degis(lambda x, k: x.update(listing_id=1)), "ILAN_BILINMIYOR")
bekle("ilan yok", degis(lambda x, k: x.pop("listing_id")), "ILAN_BILINMIYOR")
bekle("eski renk", S.kur("ARIES_LEO", "Champagne Ivory"), "RENK")
bekle("iki renk alani", degis(lambda x, k: x["varyasyon"].append({"ad": "Color", "deger": "Pure White"})), "RENK")
bekle("renk yok", degis(lambda x, k: x["varyasyon"].pop(0)), "RENK")
CANLI = ("5×7″ (13×18cm)", "8×10″ (20×25cm)", "11×14″ (28×36cm)", "12×16″ (30×41cm)", "12×18″ (30×46cm)", "16×20″ (41×51cm)", "16×24″ (41×61cm)", "18×24″ (46×61cm)", "20×30″ (51×76cm)",
         "24×30″ (61×76cm)", "24×36″ (61×91cm)", "A4 (21×29.7cm)", "A3 (29.7×42cm)", "A2 (42×59.4cm)")                    # 23 Ara canli okuma: yenilenmemis 17 poster ilani
for b, o in zip(CANLI, G.OLCU):
    bekle(f"boy {b}", degis(deger("Size", b)), olcu=o)
for b in ("16×20″ (41×51in)", "16×20″ (41cm)", "(41×51cm)", "16×20″ (41×51cm) framed", "16×20″ (41×51cm) (41×51cm)"):
    bekle(f"boy {b}", degis(deger("Size", b)), "OLCU")
for b in ("16×21\"", "16×20×2\"", "116×20\"", "", "A1", "16x20 framed"):
    bekle(f"boy {b}", degis(deger("Size", b)), "OLCU")
bekle("ayni alan iki kez", degis(lambda x, k: x["varyasyon"].append({"ad": "Name Under Pisces", "deger": "Eve"})), "ALAN_TEKRARLI")
bekle("baska burcun kutusu", degis(lambda x, k: x["varyasyon"][2].update(ad="Name Under Leo")), "ISIM_ALANI_YA_DA_BILINMEYEN_ALAN")
bekle("bilinmeyen alan", degis(lambda x, k: x["varyasyon"].append({"ad": "Frame", "deger": "Oak"})), "ISIM_ALANI_YA_DA_BILINMEYEN_ALAN")
bekle("eski Format alani", degis(lambda x, k: x["varyasyon"].append({"ad": "Format", "deger": "Print"})), "ISIM_ALANI_YA_DA_BILINMEYEN_ALAN")
bekle("ayni burc, sol sag yok", degis(lambda x, k: (x.update(listing_id=S.ilan_no("LEO_LEO", "baski")), [v.update(ad="Name Under Leo") for v in x["varyasyon"][2:4]])), "ALAN_TEKRARLI")

# --- tek burc posteri
TEK = list(csv.DictReader(open(G.TEK_ILAN, encoding="utf-8")))
AKREP_P, AKREP_D = (next(r["listing_id"] for r in TEK if (r["burc"], r["teslim"]) == ("SCORPIO", t)) for t in ("baski", "dijital"))
BURC = sorted({b for c in CIFT for b in c.split("_")})
if sorted((r["burc"], r["teslim"]) for r in TEK) != sorted((b, t) for b in BURC for t in ("baski", "dijital")) or len({r["listing_id"] for r in TEK} | {r["listing_id"] for f in (G.POSTER_ILAN, G.DIJITAL_ILAN) for r in csv.DictReader(open(f, encoding="utf-8"))}) != 24 + 156:
    hata.append("tek burc tablosu: 12 burc x 2, numaralar tekil ve cift ilanlarindan ayri olmali")


def tek(f=lambda x, k: None, **kw):
    k = S.kur("SCORPIO", **{"isim1": "Olivia", "isim2": "", "mesaj": "October 28", **kw})
    f(k["kalemler"][0], k)
    return k


for b in BURC:
    bekle(f"tek {b}", S.kur(b, isim1="Mia", isim2="", mesaj=""), cift=b, teslim="baski", isim1="MIA", mesaj="", klasik=False)
    bekle(f"tek dijital {b}", S.kur(b, isim1="Mia", mesaj="", teslim="dijital"), cift=b, teslim="dijital", isim1="MIA", mesaj="", olcu="5_Oran", altin=2, klasik=False)
for r, (kod, _) in G.RENK.items():
    for o in G.OLCU:
        bekle(f"tek {r} {o}", tek(renk=r.title(), olcu=o), *(["OLCU"] if o == "24x30" else []), **({} if o == "24x30" else dict(renk=kod, olcu=o)))
yer = lambda n, v: lambda x, k: x["varyasyon"][n].update(deger=v)


def dij(f=lambda x, k: None, **kw):
    k = S.kur("SCORPIO", teslim="dijital", **{"isim1": "Olivia", "mesaj": "Oct 28", **kw})
    f(k["kalemler"][0], k)
    return k


for r, (kod, _) in G.RENK.items():
    bekle(f"dijital {r}", dij(renk=r.title()), renk=kod, isim1="OLIVIA", mesaj="Oct 28")
bekle("dijital eski renk", dij(renk="Champagne Ivory"), "RENK")
bekle("dijital renk yok", dij(lambda x, k: x["varyasyon"].pop(0)), "RENK")
bekle("dijital isim kutusu okunmadi", dij(lambda x, k: x["varyasyon"].pop(1)), "ISIM_YA_DA_NOT_ALANI_YOK")
bekle("dijital not kutusu okunmadi", dij(lambda x, k: x["varyasyon"].pop(2)), "ISIM_YA_DA_NOT_ALANI_YOK")
for a in ("Size", "Primary color", "Format"):
    bekle(f"dijital beklenmeyen alan {a}", dij(lambda x, k: x["varyasyon"].append({"ad": a, "deger": "16x20"})), "BILINMEYEN_ALAN")
bekle("dijital alan iki kez", dij(lambda x, k: x["varyasyon"].append(dict(x["varyasyon"][1]))), "ALAN_TEKRARLI")
bekle("dijital adet 2", dij(lambda x, k: x.update(adet=2)), "ADET")
bekle("dijital isim 12", dij(isim1="MAXIMILIANOS"), "ISIM1_UZUN")
bekle("dijital not 36", dij(mesaj="x" * 36), "NOT_UZUN")
bekle("dijital yer tutucu", dij(mesaj="N/A"), "YER_TUTUCU_CEVAP")
bekle("dijital isim ve not ayni burc adi", dij(isim1="Scorpio", mesaj="scorpio"), "ISIM_VE_NOT_AYNI_BURC_ADI")
_ayar = G.AYAR
for ayar, isim, kaynak, neden in (({"acik": True, "tek_burc_acik": True}, "Mia", "etsy", "TEK_BURC_DIJITAL_KAPALI"), ({"tek_burc_dijital_acik": "true"}, "Mia", None, "TEK_BURC_DIJITAL_KAPALI"), ({"tek_burc_dijital_acik": True}, "Mia", None, None),
                                  ({"tek_burc_dijital_acik": True}, "", None, None), ({"tek_burc_dijital_acik": True}, "", "etsy", None), ({"tek_burc_dijital_acik": True}, "", "degisken", None),
                                  ({"tek_burc_dijital_acik": True, "tek_burc_bos_yazisiz": True}, "", None, None), ({"tek_burc_dijital_acik": True, "tek_burc_bos_yazisiz": [AKREP_D]}, "", "etsy", None),
                                  ({"tek_burc_dijital_acik": True, "tek_burc_bos_yazisiz": ["1"]}, "", "etsy", None), ({"tek_burc_dijital_acik": [AKREP_D]}, "Mia", "etsy", None)):
    G.AYAR = Path(tempfile.mkdtemp()) / "a.json"
    G.AYAR.write_text(json.dumps(ayar))
    bekle(f"dijital gercek siparis {ayar} isim={isim!r} kaynak={kaynak}", dij(lambda x, k: k.update(kaynak=kaynak), isim1=isim), neden, **({} if neden else {"isim1": isim.upper() or ("" if ayar.get("tek_burc_bos_yazisiz") in (True, [AKREP_D]) else "SCORPIO")}))
G.AYAR = _ayar
bekle("tek yazisiz", tek(isim1="", mesaj=""), isim1="", mesaj="", klasik=True)
bekle("tek 'Not requested'", tek(lambda x, k: [x["varyasyon"][n].update(deger="Not requested on this item.") for n in (3, 4)]), isim1="", mesaj="", klasik=True)
bekle("tek yalniz not", tek(isim1="", mesaj=" Born  to shine "), isim1="", mesaj="Born to shine", klasik=False)
bekle("tek isim = burc adi", tek(isim1="Scorpio", mesaj=""), isim1="SCORPIO", mesaj="")
bekle("tek isim 11", tek(isim1="MAXIMILIANO"), isim1="MAXIMILIANO")
bekle("tek isim 12", tek(isim1="MAXIMILIANOS"), "ISIM1_UZUN")
bekle("tek not 35", tek(mesaj="x" * 35), mesaj="x" * 35)
bekle("tek not 36", tek(mesaj="x" * 36), "NOT_UZUN")
bekle("tek cok satirli not", tek(mesaj="a\u0007b"), "NOT_SATIR_YA_DA_GORUNMEZ_KARAKTER")
bekle("tek isim none", tek(isim1="none"), "YER_TUTUCU_CEVAP")
bekle("tek not N/A", tek(mesaj="N/A"), "YER_TUTUCU_CEVAP")
for t in ("please leave blank", "No name please", "No text please", "blank please", "just the poster", "No note", "no birthday", "Optional", "No date, thanks", "Leave it blank please"):
    bekle(f"tek nota yazilan talimat '{t}'", tek(mesaj=t), "YER_TUTUCU_CEVAP")
for t in ("No note", "Optional", "none please"):
    bekle(f"tek isme yazilan talimat '{t}'", tek(isim1=t), "YER_TUTUCU_CEVAP")
for t in ("Thank you", "Born to shine", "No regrets", "Please stay", "The best sign", "Note to self", "Just you", "12.05.1990"):
    bekle(f"tek gercek not '{t}'", tek(mesaj=t), mesaj=t)
bekle("tek isim ve not ayni burc adi", tek(isim1="Scorpio", mesaj="scorpio"), "ISIM_VE_NOT_AYNI_BURC_ADI")
bekle("tek yalniz not = burc adi", tek(isim1="", mesaj="Scorpio"), mesaj="Scorpio")
bekle("tek varyasyon yok", tek(lambda x, k: x.pop("varyasyon")), "ISIM_YA_DA_NOT_ALANI_YOK")
bekle("tek isim yalniz rakam", tek(isim1="1990"), "YER_TUTUCU_CEVAP")
bekle("tek iki renk farkli", tek(yer(2, "Deep Black")), "RENK_IKI_YERDE_FARKLI")
bekle("tek eski renk", tek(renk="Champagne Ivory"), "RENK")
for n, ad, neden in ((0, "boy", "OLCU"), (1, "renk", "RENK"), (2, "ikinci renk", "RENK"), (3, "isim kutusu", "ISIM_YA_DA_NOT_ALANI_YOK"), (4, "not kutusu", "ISIM_YA_DA_NOT_ALANI_YOK")):
    bekle(f"tek {ad} okunmadi", tek(lambda x, k: x["varyasyon"].pop(n)), neden)
bekle("tek fazladan alan", tek(lambda x, k: x["varyasyon"].append({"ad": "Frame", "deger": "Oak"})), "BILINMEYEN_ALAN")
bekle("tek ayni alan iki kez", tek(lambda x, k: x["varyasyon"].append(dict(x["varyasyon"][3]))), "ALAN_TEKRARLI")
bekle("tek adet 2", tek(lambda x, k: x.update(adet=2)), "ADET")
eski = G.AYAR
G.AYAR = Path(tempfile.mkdtemp()) / "a.json"
for ayar, neden in (({"acik": True}, "TEK_BURC_KAPALI"), ({"acik": True, "tek_burc_acik": False}, "TEK_BURC_KAPALI"), ({"tek_burc_acik": "evet"}, "TEK_BURC_KAPALI"), ({"tek_burc_acik": True}, None),
                    ({"tek_burc_acik": [AKREP_P]}, None), ({"tek_burc_acik": ["1"]}, "TEK_BURC_KAPALI"), ({"tek_burc_acik": []}, "TEK_BURC_KAPALI"), ({"tek_burc_acik": AKREP_P}, "TEK_BURC_KAPALI")):
    G.AYAR.write_text(json.dumps(ayar))
    bekle(f"tek gercek siparis, anahtar {ayar}", tek(lambda x, k: k.update(kaynak="etsy")), neden, **({} if neden else {"isim1": "OLIVIA"}))
for ayar, isim in ((False, "SCORPIO"), (["1"], "SCORPIO"), ([AKREP_P], "")):      # poster, isim bos: ilanin sozu burc adi, listedeki ilanda yazisiz
    G.AYAR.write_text(json.dumps({"tek_burc_acik": True, "tek_burc_bos_yazisiz": ayar}))
    bekle(f"tek poster isimsiz, bos_yazisiz {ayar}", tek(lambda x, k: (k.update(kaynak="etsy"), x["varyasyon"][3].update(deger=""))), isim1=isim, mesaj="October 28", klasik=False)
KOVA = {t: str(S.ilan_no("AQUARIUS", t)) for t in ("baski", "dijital")}      # buyuk Kova-Kova sembolu (kova_sembol.py): yalniz listedeki Kova ilaninda; oburlerinde istek degismez
for ayar in ([], False, list(KOVA.values()), [KOVA["baski"]], [KOVA["dijital"]]):
    G.AYAR.write_text(json.dumps({"tek_burc_kova_buyuk": ayar}))
    for b in BURC:
        for t in KOVA:
            i, bekl = G.oku(S.kur(b, teslim=t)), b == "AQUARIUS" and isinstance(ayar, list) and KOVA[t] in ayar
            if i.get("kova") != (1 if bekl else None) or ("kova" in i) != bekl:
                hata.append(f"kova anahtari {ayar} {b} {t}: {i.get('kova')}")
if "kova" in G.oku(S.kur("AQUARIUS_AQUARIUS")):
    hata.append("kova: cift posterine girmez")
import kova_sembol as KS  # noqa: E402
from types import SimpleNamespace as _N  # noqa: E402
_oge, _koy = (lambda b: []), (lambda *a: None)
_u = _N(halka_ogeleri=_oge, YR=_N(koy=_koy))
KS.geri_al(_u)
KS.uygula(_u)
_acik = _u.halka_ogeleri is not _oge and _u.YR.koy is not _koy
KS.geri_al(_u)
if not _acik or _u.halka_ogeleri is not _oge or _u.YR.koy is not _koy:
    hata.append("kova_sembol: geri_al asil hale dondurmuyor (buyuk sembol sonraki siparise tasar)")
G.AYAR = eski
_a, _p = json.loads(eski.read_text(encoding="utf-8"))["tek_burc_kova_buyuk"], json.loads((Path(__file__).resolve().parents[1] / "etsy/tek_burc_toplu.json").read_text(encoding="utf-8"))
if _p["yazim_asamasi"] not in ("yok", "pilot", "kalan"):                          # bilinmeyen ad (or. "bitti") anahtarlari yanlis yone cevirmesin: yazim bitince de "kalan" kalir
    hata.append(f"yazim_asamasi taninmiyor: {_p['yazim_asamasi']!r}")
if not isinstance(_a, list) or len(set(_a)) != len(_a) or set(_a) != (set(KOVA.values()) - set(_p["geri_alinan"]) if _p["yazim_asamasi"] == "kalan" else set()):
    hata.append(f"tek_burc_kova_buyuk yazim asamasiyla ({_p['yazim_asamasi']}) ayni degil: {_a}")
for b in BURC:                                                                    # gercek ayarla 24 ilan: bos isim kutusu = burc adi, Akrep'in iki ilaninda yazisiz; gelmeyen kutu yine DURUR
    for t in ("baski", "dijital"):
        ad = "" if b == "SCORPIO" else b
        for nt in ("", "Oct 28"):
            for kaynak in ("etsy", "degisken"):
                k = S.kur(b, isim1="", mesaj=nt, teslim=t)
                k["kaynak"] = kaynak
                bekle(f"bos isim {b} {t} not={nt!r} {kaynak}", k, isim1=ad, mesaj=nt, klasik=not ad and not nt)
        k = S.kur(b, isim1="", mesaj="", teslim=t)
        k["kaynak"] = "etsy"
        k["kalemler"][0]["varyasyon"] = [v for v in k["kalemler"][0]["varyasyon"] if v["deger"]]
        bekle(f"bos kutular gelmedi {b} {t}", k, "ISIM_YA_DA_NOT_ALANI_YOK")
        if ad:
            bekle(f"bos isim, not burc adi {b} {t}", S.kur(b, isim1="", mesaj=b.title(), teslim=t), "ISIM_VE_NOT_AYNI_BURC_ADI")

# --- ana ilan: iki burcu alici listeden secer (gercek ilan yok: tablo burada gecici)
ana_satir = list(csv.DictReader(open(G.ANA_ILAN, encoding="utf-8")))
oteki = {r["listing_id"].strip() for f in (G.POSTER_ILAN, G.DIJITAL_ILAN, G.TEK_ILAN) for r in csv.DictReader(open(f, encoding="utf-8"))}
if any(not r["listing_id"].isdigit() or r["listing_id"] in oteki or r["teslim"] != "baski" for r in ana_satir) or len({r["listing_id"] for r in ana_satir}) != len(ana_satir):
    hata.append("ana ilan tablosu: numara baska tabloda da var, iki kez yazilmis ya da baski disi tur")
eski_ana = G.ANA_ILAN
G.ANA_ILAN = Path(tempfile.mkdtemp()) / "ana.csv"
G.ANA_ILAN.write_text("listing_id,teslim\n111,baski\n222,dijital\n333,baski\n333,baski\n444,poster\n")


def ana(b1, i1, b2, i2, f=lambda x, k: None, mesaj="Two hearts", renk="Emerald Night", olcu="16×20&quot;", lid=111):
    v = [("Color", renk), ("Size", olcu), ("1st person: zodiac sign", b1), ("1st person: name", i1), ("2nd person: zodiac sign", b2), ("2nd person: name", i2), ("Your message", mesaj)]
    k = {"kaynak": "sahte", "kalemler": [{"listing_id": lid, "adet": 1, "varyasyon": [{"ad": x, "deger": y} for x, y in v]}]}
    f(k["kalemler"][0], k)
    return k


for c in CIFT:
    a, b = c.split("_")
    for t, lid in (("baski", 111), ("dijital", 222)):
        bekle(f"ana {c} {t}", ana(a.title(), "Olivia", b.title(), "Liam", lid=lid), cift=c, teslim=t, isim1="OLIVIA", isim2="LIAM", mesaj="Two hearts", renk="EN", olcu="16x20", klasik=False, altin=2)
        if a != b:
            bekle(f"ana {c} {t} ters sira", ana(b.title(), "Liam", a.title(), "Olivia", lid=lid), cift=c, teslim=t, isim1="OLIVIA", isim2="LIAM")
bekle("ana ayni burc: 1. kisi solda", ana("Leo", "Zoe", "Leo", "Adam"), cift="LEO_LEO", isim1="ZOE", isim2="ADAM")
bekle("ana cift ilaniyla ayni istek", ana("Pisces", "O&#39;Brien", "Scorpio", "Mia", mesaj="me &amp; you"), **{**G.oku(S.kur("PISCES_SCORPIO", "Emerald Night", isim1="O&#39;Brien", isim2="Mia", mesaj="me &amp; you")), "altin": 2})
bekle("ana soru sirasi farkli", ana("Pisces", "Mia", "Leo", "Adam", lambda x, k: x["varyasyon"].reverse()), cift="LEO_PISCES", isim1="ADAM", isim2="MIA")
bekle("ana etiket harf / bosluk", ana("Pisces", "Mia", "Leo", "Adam", lambda x, k: x["varyasyon"][2].update(ad="1st Person:  Zodiac Sign ")), cift="LEO_PISCES")
for t in ("", "Not requested on this item.", "Select an option", "Leo / Virgo", "Scorpion", "Akrep", "Leo ♌", "1"):
    bekle(f"ana burc '{t}'", ana(t, "Mia", "Leo", "Adam"), "BURC_SECIMI_YOK_YA_DA_TANINMADI")
    bekle(f"ana 2. burc '{t}'", ana("Leo", "Mia", t, "Adam"), "BURC_SECIMI_YOK_YA_DA_TANINMADI")
for n, neden in ((0, "RENK"), (1, "OLCU"), (2, "BURC_SECIMI_YOK_YA_DA_TANINMADI"), (3, "KISISELLESTIRME_EKSIK"), (4, "BURC_SECIMI_YOK_YA_DA_TANINMADI"), (5, "KISISELLESTIRME_EKSIK"), (6, "KISISELLESTIRME_EKSIK")):
    bekle(f"ana {n}. alan okunmadi", ana("Leo", "Mia", "Pisces", "Adam", lambda x, k: x["varyasyon"].pop(n)), neden)
    bekle(f"ana {n}. alan iki kez", ana("Leo", "Mia", "Pisces", "Adam", lambda x, k: x["varyasyon"].append(dict(x["varyasyon"][n]))), "ALAN_TEKRARLI")
bekle("ana uc kutu bos (klasik sayilmaz)", ana("Leo", "", "Pisces", "", mesaj=""), "KISISELLESTIRME_EKSIK")
bekle("ana bilinmeyen alan", ana("Leo", "Mia", "Pisces", "Adam", lambda x, k: x["varyasyon"].append({"ad": "Name Under Leo", "deger": "Eve"})), "BILINMEYEN_ALAN")
bekle("ana iki renk alani", ana("Leo", "Mia", "Pisces", "Adam", lambda x, k: x["varyasyon"].append({"ad": "Primary color", "deger": "Pure White"})), "RENK")
bekle("ana deger None", ana("Leo", "Mia", "Pisces", "Adam", lambda x, k: x["varyasyon"][2].update(deger=None)), "ALAN_DEGERI_YOK")
bekle("ana yer tutucu isim", ana("Leo", "none", "Pisces", "Adam"), "YER_TUTUCU_CEVAP")
bekle("ana 12 harf", ana("Leo", "Mia", "Pisces", "Christophers"), "ISIM2_UZUN")
bekle("ana 24x30", ana("Leo", "Mia", "Pisces", "Adam", olcu="24×30&quot;"), "OLCU")
bekle("ana eski renk", ana("Leo", "Mia", "Pisces", "Adam", renk="Champagne Ivory"), "RENK")
bekle("ana adet 2", ana("Leo", "Mia", "Pisces", "Adam", lambda x, k: x.update(adet=2)), "ADET")
bekle("ana tabloda iki kez", ana("Leo", "Mia", "Pisces", "Adam", lid=333), "ANA_ILAN_TABLOSU")
bekle("ana tabloda bilinmeyen tur", ana("Leo", "Mia", "Pisces", "Adam", lid=444), "ANA_ILAN_TABLOSU")
bekle("ana mesajda html", ana("Leo", "Mia", "Pisces", "Adam", mesaj="a &amp;lt; b"), mesaj="a &lt; b")
bekle("ana tabloda olmayan ilan", ana("Leo", "Mia", "Pisces", "Adam", lid=555), "ILAN_BILINMIYOR")
bekle("cift ilaninda ana sorulari", ana("Leo", "Mia", "Pisces", "Adam", lid=S.ilan_no("LEO_PISCES", "baski")), "ISIM_ALANI_YA_DA_BILINMEYEN_ALAN")
for ayar, neden in (({"acik": True, "tek_burc_acik": True}, "ANA_ILAN_KAPALI"), ({"ana_ilan_acik": "true"}, "ANA_ILAN_KAPALI"), ({"ana_ilan_acik": True}, None)):
    G.AYAR = G.ANA_ILAN.parent / "a.json"
    G.AYAR.write_text(json.dumps(ayar))
    bekle(f"ana gercek siparis, anahtar {ayar}", ana("Leo", "Mia", "Pisces", "Adam", lambda x, k: k.update(kaynak="etsy")), neden, **({} if neden else {"cift": "LEO_PISCES"}))
for m in ("Leave blank please", "please skip", "no date", "Same as photo", "swap the names", "None please", "Same as the photo", "Same as in the picture", "As pictured", "No quote please", "Without message", "do not add text", "I don't want a message", "N/A thanks", "see my message", "surprise me"):
    bekle(f"mesajda talimat '{m}'", S.kur("ARIES_LEO", mesaj=m), "YER_TUTUCU_CEVAP")
    bekle(f"ana mesajda talimat '{m}'", ana("Leo", "Mia", "Pisces", "Adam", mesaj=m), "YER_TUTUCU_CEVAP")
bekle("isimde talimat", S.kur("ARIES_LEO", isim1="leave blank"), "YER_TUTUCU_CEVAP")
for ad in ("Skip", "Joy", "Will", "Mark", "Art"):
    bekle(f"gercek ad {ad}", S.kur("ARIES_LEO", isim1=ad), isim1=ad.upper())
for m in ("Just You & Me", "It was always you", "Our First Date", "Please Marry Me", "Signed in the stars", "Always", "You"):
    bekle(f"gercek mesaj {m}", S.kur("ARIES_LEO", mesaj=m), mesaj=m)
# altin: 78 cift ilani eski altin; anahtar yalniz true iken baski posterlerini yeni altina gecirir, dijital degismez; tek burc posteri anahtara bakmaz, hep yeni altin
for ayar, bek in ((False, 1), (True, 2), ([], 1), (["TAURUS_VIRGO"], 1), (["TAURUS_VIRGO", "ARIES_LEO"], 2)):
    G.AYAR.write_text(json.dumps({"cift_yeni_altin": ayar}))
    bekle(f"cift poster altini, anahtar {ayar!r}", S.kur("ARIES_LEO"), altin=bek)
    bekle(f"cift dijital altini, anahtar {ayar!r}", S.kur("ARIES_LEO", teslim="dijital"), altin=1)
    bekle(f"tek burc altini, anahtar {ayar!r}", tek(), altin=2)
    bekle(f"listedeki cift, anahtar {ayar!r}", S.kur("TAURUS_VIRGO"), altin=2 if ayar is True or ayar and "TAURUS_VIRGO" in ayar else 1)
for ayar in ("true", "TAURUS_VIRGO", 1, None, {"TAURUS_VIRGO": True}, ["VIRGO_TAURUS"], ["taurus_virgo"], ["TAURUS_VIRGO", "TAURUS_VIRGO"], ["TAURUS"], [1], [["TAURUS_VIRGO"]]):
    G.AYAR.write_text(json.dumps({"cift_yeni_altin": ayar}))
    bekle(f"bozuk altin ayari {ayar!r}", S.kur("TAURUS_VIRGO"), "AYAR_CIFT_YENI_ALTIN")
    bekle(f"bozuk altin ayari {ayar!r}, dijital etkilenmez", S.kur("TAURUS_VIRGO", teslim="dijital"), altin=1)
# dijital ilanin AYRI anahtari: posteri etkilemez, poster anahtari da onu etkilemez
for ayar, bek in ((False, 1), (True, 2), ([], 1), (["TAURUS_VIRGO"], 2), (["ARIES_LEO"], 1)):
    G.AYAR.write_text(json.dumps({"cift_dijital_yeni_altin": ayar}))
    bekle(f"dijital altin anahtari {ayar!r}", S.kur("TAURUS_VIRGO", teslim="dijital"), altin=bek, teslim="dijital")
    bekle(f"dijital altin anahtari {ayar!r}, poster degismez", S.kur("TAURUS_VIRGO"), altin=1)
for ayar in ("true", 1, None, ["VIRGO_TAURUS"], ["TAURUS_VIRGO", "TAURUS_VIRGO"]):
    G.AYAR.write_text(json.dumps({"cift_dijital_yeni_altin": ayar}))
    bekle(f"bozuk dijital altin ayari {ayar!r}", S.kur("TAURUS_VIRGO", teslim="dijital"), "AYAR_CIFT_DIJITAL_YENI_ALTIN")
    bekle(f"bozuk dijital altin ayari {ayar!r}, poster etkilenmez", S.kur("TAURUS_VIRGO"), altin=1)
G.AYAR.write_text("{}")
bekle("altin ayari yok: eski altin", S.kur("TAURUS_VIRGO"), altin=1)
bekle("dijital altin ayari yok: eski altin", S.kur("TAURUS_VIRGO", teslim="dijital"), altin=1)
# 24 Ara plani, dijital ilanin yeni formu (Boga-Basak): "Name Under ..." kutulari, 6 renk x 13 boy
for r_ in ("Midnight Blue", "Deep Black", "Pure White", "Burgundy Night", "Emerald Night", "Light Cream"):
    for b_ in ("5x7 in", "8x10 in", "11x14 in", "12x16 in", "12x18 in", "16x20 in", "16x24 in", "18x24 in", "20x30 in", "24x36 in", "A4", "A3", "A2"):
        k_ = S.kur("TAURUS_VIRGO", teslim="dijital")
        k_["kalemler"][0]["varyasyon"] = [{"ad": a, "deger": d} for a, d in (("Color", r_), ("Size", b_), ("Name Under Taurus", "Mia"), ("Name Under Virgo", "Noah"), ("Your message", "Forever Ours"))]
        bekle(f"dijital yeni form {r_} {b_}", k_, teslim="dijital", isim1="MIA", isim2="NOAH", renk_ad=r_.replace(" ", "_"), olcu=b_.split()[0])
G.AYAR, G.ANA_ILAN = eski, eski_ana

# --- 3'lu poster seti: 1. kisi SOLDA, 2. kisi SAGDA (alfabetik degil), mesaj ortada
if [tuple(r.values()) for r in csv.DictReader(open(G.SET_ILAN, encoding="utf-8"))] != [("4647162792", "3", "baski"), ("4647261837", "2", "baski")] or {"4647162792", "4647261837"} & (oteki | {r["listing_id"] for r in ana_satir}):
    hata.append("set ilani tablosu")


def set3(*a, f=lambda x, k: None, **kw):
    k = S.kur_set(*a, **kw)
    f(k["kalemler"][0], k)
    return k


for b1 in G.BURCLAR:
    for b2 in G.BURCLAR:
        bekle(f"set {b1} {b2}", set3(b1, b2), set=3, burc1=b1, burc2=b2, cift="_".join(sorted((b1, b2))), isim1="OLIVIA", isim2="LIAM", mesaj="Two Signs, One Bond", renk="MB", olcu="16x20", teslim="baski", altin=2, klasik=False)
for o in G.OLCU:
    bekle(f"set boy {o}", set3("LEO", "ARIES", olcu=o), None if o in ("8x10", "11x14", "12x16", "12x18", "16x20", "16x24", "18x24") else "OLCU", **({"olcu": o} if o in G.SET_OLCU else {}))
bekle("set soru sirasi farkli", set3("LEO", "ARIES", f=lambda x, k: x["varyasyon"].reverse()), burc1="LEO", burc2="ARIES", isim1="OLIVIA", isim2="LIAM")
bekle("set etiket harf / bosluk", set3("LEO", "ARIES", f=lambda x, k: x["varyasyon"][2].update(ad="1st Person:  Zodiac Sign ")), burc1="LEO", isim1="OLIVIA")
bekle("set html", set3("LEO", "ARIES", isim1="O&#39;Brien", mesaj="me &amp; you"), isim1="O'BRIEN", mesaj="me & you")
for n, neden in ((0, "OLCU"), (1, "RENK"), (2, "BURC_SECIMI_YOK_YA_DA_TANINMADI"), (3, "KISISELLESTIRME_EKSIK"), (4, "BURC_SECIMI_YOK_YA_DA_TANINMADI"), (5, "KISISELLESTIRME_EKSIK"), (6, "KISISELLESTIRME_EKSIK")):
    bekle(f"set {n}. alan okunmadi", set3("LEO", "ARIES", f=lambda x, k: x["varyasyon"].pop(n)), neden)
    bekle(f"set {n}. alan iki kez", set3("LEO", "ARIES", f=lambda x, k: x["varyasyon"].append(dict(x["varyasyon"][n]))), "ALAN_TEKRARLI")
bekle("sette mesaj kutusunun adi baska", set3("LEO", "ARIES", f=lambda x, k: x["varyasyon"][6].update(ad="Your message")), "BILINMEYEN_ALAN")
bekle("set 12 harf", set3("LEO", "ARIES", isim2="Christophers"), "ISIM2_UZUN")
bekle("set 12 harf, 1. kisi", set3("LEO", "ARIES", isim1="Christophers"), "ISIM1_UZUN")
bekle("set 12 harf, alfabetik sira", set3("ARIES", "LEO", isim2="Christophers"), "ISIM2_UZUN")
bekle("set mesajda cift bosluk", set3("LEO", "ARIES", mesaj="Forever.  Always"), mesaj="Forever. Always")
bekle("set uzun mesaj", set3("LEO", "ARIES", mesaj="x" * 36), "MESAJ_UZUN")
bekle("set talimat", set3("LEO", "ARIES", mesaj="Leave blank please"), "YER_TUTUCU_CEVAP")
bekle("set adet 2", set3("LEO", "ARIES", f=lambda x, k: x.update(adet=2)), "ADET")
for ayar, neden in (({"acik": True, "ana_ilan_acik": True, "tek_burc_acik": True}, "SET_KAPALI"), ({"set3_acik": "true"}, "SET_KAPALI"), ({"set3_acik": True}, None)):
    G.AYAR = Path(tempfile.mkdtemp()) / "a.json"
    G.AYAR.write_text(json.dumps(ayar))
    bekle(f"set gercek siparis, anahtar {ayar}", set3("LEO", "ARIES", f=lambda x, k: k.update(kaynak="etsy")), neden, **({} if neden else {"set": 3}))
G.AYAR = eski
bekle("depodaki ayar: 3'lu set ACIK (Serdar 24 Ara, Soru 71)", set3("LEO", "ARIES", f=lambda x, k: k.update(kaynak="etsy")), set=3)
eski_set, G.SET_ILAN = G.SET_ILAN, Path(tempfile.mkdtemp()) / "s.csv"
SETX = set3("LEO", "ARIES")
for ad, satir in (("iki kez", "4647162792,3,baski\n4647162792,3,baski"), ("4'lu", "4647162792,4,baski"), ("dijital", "4647162792,3,dijital")):
    G.SET_ILAN.write_text("listing_id,set,teslim\n" + satir + "\n")
    x = json.loads(json.dumps(SETX))
    bekle(f"set tablosu {ad}", x, "SET_ILAN_TABLOSU")
poster = S.ilan_no("ARIES_LEO", "baski")
G.SET_ILAN.write_text(f"listing_id,set,teslim\n{poster},3,baski\n")
bekle("set tablosunda cift posterin ilani", S.kur("ARIES_LEO"), "SET_ILAN_TABLOSU")
G.SET_ILAN.write_text("listing_id,set,teslim\n4647289776,3,baski\n")
bekle("ayni ilan hem set hem hayvan tablosunda", S.kur_hayvan("KEDI", "LEO"), "SET_ILAN_TABLOSU")
G.SET_ILAN = eski_set
if G.dosya_adi(G.oku(set3("LEO", "ARIES"))) != "AstroLoveArt_Leo_Aries_Set_of_3_Midnight_Blue_16x20":
    hata.append("set dosya adi")
# --- 2'li set: 3'lunun aynisi, mesaj sorusu yok, 2 dosya
set2 = lambda *a, f=lambda x, k: None, **kw: set3(*a, f=f, n=2, **kw)
bekle("2'li set", set2("LEO", "ARIES"), set=2, burc1="LEO", burc2="ARIES", cift="ARIES_LEO", isim1="OLIVIA", isim2="LIAM", mesaj="", renk="MB", olcu="16x20", teslim="baski", altin=2, klasik=False)
for o in G.OLCU:
    bekle(f"2'li set boy {o}", set2("LEO", "ARIES", olcu=o), None if o in G.SET_OLCU else "OLCU", **({"olcu": o} if o in G.SET_OLCU else {}))
for isim, bek_ in (("Zo\u00e9", "ZO\u00c9"), ("Zoe\u0301", "ZO\u00c9"), ("Bego\u00f1a", "BEGO\u00d1A"), ("J\u00fcrgen", "J\u00dcRGEN")):
    bekle(f"2'li set aksanli isim {ascii(isim)}", set2("LEO", "ARIES", isim2=isim), isim2=bek_)
for n in range(6):
    try:
        G.oku(set2("LEO", "ARIES", f=lambda x, k: x["varyasyon"].pop(n)))
        hata.append(f"2'li set {n}. alan eksik: durmadi")
    except G.Dur:
        pass
bekle("2'li sette mesaj sorusu", set2("LEO", "ARIES", f=lambda x, k: x["varyasyon"].append({"ad": G.SET_MESAJ, "deger": "x"})), "BILINMEYEN_ALAN")
bekle("2'li set 12 harf, 1. kisi", set2("LEO", "ARIES", isim1="Christophers"), "ISIM1_UZUN")
G.AYAR = Path(tempfile.mkdtemp()) / "a.json"
for ayar, neden in (({"acik": True, "set3_acik": True}, "SET_KAPALI"), ({"set2_acik": True}, None)):
    G.AYAR.write_text(json.dumps(ayar))
    bekle(f"2'li set gercek siparis, anahtar {ayar}", set2("LEO", "ARIES", f=lambda x, k: k.update(kaynak="etsy")), neden, **({} if neden else {"set": 2}))
G.AYAR = eski
if G.dosya_adi(G.oku(set2("LEO", "ARIES"))) != "AstroLoveArt_Leo_Aries_Set_of_2_Midnight_Blue_16x20":
    hata.append("2'li set dosya adi")
# --- kedi / kopek posteri
if [tuple(r.values()) for r in csv.DictReader(open(G.HAYVAN_ILAN, encoding="utf-8"))] != [("4647289776", "KEDI", "baski"), ("4647293482", "KOPEK", "baski")]:
    hata.append("hayvan ilani tablosu")


def hayvan(h, *a, f=lambda v, x, k: None, **kw):
    k = S.kur_hayvan(h, *a, **kw)
    x = k["kalemler"][0]
    f(x["varyasyon"], x, k)
    return k


KD = ("KEDI", "SCORPIO", "LEO")
for h in G.HAYVAN:
    for b1 in G.BURCLAR:
        bekle(f"{h} {b1}", hayvan(h, b1), hayvan=h, burc1=b1, burc2="", cift=b1, isim1="LUNA", isim2="", mesaj="Best friends since 2021", renk="MB", olcu="16x20", teslim="baski", altin=2, klasik=False)
        for b2 in G.BURCLAR:
            bekle(f"{h} {b1} {b2}", hayvan(h, b1, b2, isim2="Zoe\u0301"), hayvan=h, burc1=b1, burc2=b2, cift="_".join(sorted((b1, b2))), isim1="LUNA", isim2="ZO\u00c9")
for o in G.OLCU:
    bekle(f"hayvan boy {o}", hayvan(*KD, isim2="Al", olcu=o), "OLCU" if o == "24x30" else None, **({} if o == "24x30" else {"olcu": o}))
bekle("sahip burcu var, adi bos", hayvan(*KD), "SAHIP_SECILDI_AMA_ADI_YOK")
bekle("sahip istenmedi, adi yazilmis", hayvan("KEDI", "LEO", isim2="Olivia"), "SAHIP_ISTENMEDI_AMA_ADI_YAZILMIS")
bekle("sahip adi: Etsy'nin bos yazisi", hayvan("KEDI", "LEO", isim2="Not requested on this item."), isim2="", burc2="")
# Etsy bos istege bagli kutuyu hic gondermez: yalniz sahip adi kutusu eksik olabilir, yalniz "No, just my ..." seciliyken
for h_, n_ in (("KEDI", "KOPEK"), ("KOPEK", "KEDI")):
    bekle(f"{h_} sahip adi kutusu gelmedi, sahip istenmedi", hayvan(h_, "LEO", f=lambda v, x, k: v.pop(5)), hayvan=h_, burc1="LEO", burc2="", cift="LEO", isim1="LUNA", isim2="", mesaj="Best friends since 2021")
    bekle(f"{h_} sahip adi kutusu gelmedi, sahip burcu SECILI", hayvan(h_, "LEO", "ARIES", f=lambda v, x, k: v.pop(5)), "SAHIP_SECILDI_AMA_ADI_YOK")
    bekle(f"{h_} sahip adi kutusu baska adla", hayvan(h_, "LEO", f=lambda v, x, k: v[5].update(ad="Owner name")), "BILINMEYEN_ALAN")
    bekle(f"{h_} sahip adi kutusu obur hayvanin 'No' secimiyle", hayvan(h_, "LEO", f=lambda v, x, k: (v.pop(5), v[4].update(deger=f"No, just my {G.HAYVAN[n_]}"))), "BURC_SECIMI_YOK_YA_DA_TANINMADI")
    for n, neden in ((0, "OLCU"), (1, "RENK"), (2, "BURC_SECIMI_YOK_YA_DA_TANINMADI"), (3, "KISISELLESTIRME_EKSIK"), (4, "BURC_SECIMI_YOK_YA_DA_TANINMADI"), (6, "KISISELLESTIRME_EKSIK")):
        bekle(f"{h_} zorunlu kutu {n} gelmedi", hayvan(h_, "LEO", f=lambda v, x, k: v.pop(n)), neden)
        bekle(f"{h_} zorunlu kutu {n} ve sahip adi gelmedi", hayvan(h_, "LEO", f=lambda v, x, k: [v.pop(m) for m in sorted((5, n), reverse=True)]), neden)
bekle("sahip secimi okunmadi", hayvan("KEDI", "LEO", f=lambda v, x, k: v.pop(4)), "BURC_SECIMI_YOK_YA_DA_TANINMADI")
bekle("kedi ilaninda 'No, just my dog'", hayvan("KEDI", "LEO", f=lambda v, x, k: v[4].update(deger="No, just my dog")), "BURC_SECIMI_YOK_YA_DA_TANINMADI")
bekle("kopek sorulariyla kedi ilani", hayvan("KEDI", "LEO", f=lambda v, x, k: v[3].update(ad="Your dog's name")), "BILINMEYEN_ALAN")
bekle("kesme isareti kodlu ve egik", hayvan("KEDI", "LEO", f=lambda v, x, k: (v[2].update(ad="Your cat&#39;s zodiac sign"), v[3].update(ad="Your cat\u2019s  name"))), isim1="LUNA", burc1="LEO")
bekle("hayvan adi yok", hayvan("KEDI", "LEO", isim1=""), "KISISELLESTIRME_EKSIK")
bekle("hayvan mesaj yok", hayvan("KEDI", "LEO", mesaj=""), "KISISELLESTIRME_EKSIK")
bekle("hayvan burcu bos", hayvan("KEDI", ""), "BURC_SECIMI_YOK_YA_DA_TANINMADI")
bekle("hayvan adi 12 harf", hayvan("KEDI", "LEO", isim1="Christophers"), "ISIM1_UZUN")
bekle("sahip adi 12 harf", hayvan(*KD, isim2="Christophers"), "ISIM2_UZUN")
bekle("hayvan mesaj 36", hayvan("KEDI", "LEO", mesaj="x" * 36), "MESAJ_UZUN")
bekle("hayvan talimat", hayvan("KEDI", "LEO", mesaj="No message please"), "YER_TUTUCU_CEVAP")
for ad in ("Skip", "Print"):
    bekle(f"hayvan adi {ad}", hayvan("KEDI", "LEO", isim1=ad), isim1=ad.upper())
for ad in ("No owner", "Just my cat", "just cat", "Me"):
    bekle(f"sahip adi {ad}", hayvan(*KD, isim2=ad), "SAHIP_SECILDI_AMA_ADI_YOK")
bekle("sahip adi N/A", hayvan(*KD, isim2="N/A"), "YER_TUTUCU_CEVAP")
bekle("hayvan renk eski", hayvan("KEDI", "LEO", renk="Champagne Ivory"), "RENK")
bekle("hayvan adet 2", hayvan("KEDI", "LEO", f=lambda v, x, k: x.update(adet=2)), "ADET")
bekle("hayvan alan iki kez", hayvan("KEDI", "LEO", f=lambda v, x, k: v.append(dict(v[3]))), "ALAN_TEKRARLI")
G.AYAR = Path(tempfile.mkdtemp()) / "a.json"
for ayar, neden in (({"acik": True, "set2_acik": True, "set3_acik": True, "tek_burc_acik": True}, "HAYVAN_KAPALI"), ({"hayvan_acik": "true"}, "HAYVAN_KAPALI"), ({"hayvan_acik": True}, None)):
    G.AYAR.write_text(json.dumps(ayar))
    bekle(f"hayvan gercek siparis, anahtar {ayar}", hayvan("KOPEK", "LEO", f=lambda v, x, k: k.update(kaynak="etsy")), neden, **({} if neden else {"hayvan": "KOPEK"}))
G.AYAR = eski
bekle("depodaki ayar: kedi ve kopek ACIK (Serdar 24 Ara, Soru 70)", hayvan("KEDI", "LEO", f=lambda v, x, k: k.update(kaynak="etsy")), hayvan="KEDI")
HK = hayvan("KEDI", "LEO")
eski_h, G.HAYVAN_ILAN = G.HAYVAN_ILAN, Path(tempfile.mkdtemp()) / "h.csv"
for ad, satir in (("iki kez", "4647289776,KEDI,baski\n4647289776,KOPEK,baski"), ("dijital", "4647289776,KEDI,dijital"), ("bilinmeyen", "4647289776,KUS,baski")):
    G.HAYVAN_ILAN.write_text("listing_id,hayvan,teslim\n" + satir + "\n")
    bekle(f"hayvan tablosu {ad}", HK, "HAYVAN_ILAN_TABLOSU")
G.HAYVAN_ILAN.write_text(f"listing_id,hayvan,teslim\n{poster},KEDI,baski\n")
bekle("hayvan tablosunda cift posterin ilani", S.kur("ARIES_LEO"), "HAYVAN_ILAN_TABLOSU")
G.HAYVAN_ILAN = eski_h
for i_, ad in ((hayvan("KEDI", "SCORPIO"), "AstroLoveArt_Cat_Scorpio_Midnight_Blue_16x20"), (hayvan("KOPEK", "VIRGO", "LEO", isim2="Al"), "AstroLoveArt_Dog_Virgo_with_Leo_Midnight_Blue_16x20")):
    if G.dosya_adi(G.oku(i_)) != ad:
        hata.append(f"hayvan dosya adi {ad}")
bekle("depodaki ayar: cift posterler eski altin", S.kur("ARIES_LEO"), altin=1)
if G.dosya_adi(G.oku(tek())) != "AstroLoveArt_Scorpio_Midnight_Blue_16x20" or G.dosya_adi(G.oku(S.kur("ARIES_LEO"))) != "AstroLoveArt_Aries_Leo_Midnight_Blue_16x20":
    hata.append("dosya adi")
if len(G.cizimler("LEO")[0]) != 12 or any("LEO" not in c.split("_") or c not in CIFT for c in G.cizimler("LEO")[0]) or G.cizimler("LEO")[1] != ["LEO"] or G.cizimler("LEO_LEO") != (["LEO_LEO"], ["LEO"]):
    hata.append("cizimler")
# duran siparis: her neden icin tek cumle; genel cumleye yalniz bizim ic hatalarimiz duser (yeni bir neden cumlesiz eklenirse burada durur)
import ast, contextlib, io                      # noqa: E401,E402
kodlar = set()
for n in ast.walk(ast.parse(Path(G.__file__).read_text(encoding="utf-8"))):
    if isinstance(n, ast.Raise) and isinstance(n.exc, ast.Call) and getattr(n.exc.func, "id", "") == "Dur":
        a_ = n.exc.args[0]
        for a_ in ([a_.body, a_.orelse] if isinstance(a_, ast.IfExp) else [a_]):
            kodlar.add(a_.value if isinstance(a_, ast.Constant) else "ISIM" + a_.values[-1].value if isinstance(a_, ast.JoinedStr) else "")
kodlar -= {""}
GENEL = G.yapilacak("BOYLE_BIR_NEDEN_YOK")
genel = {k for k in kodlar if G.yapilacak(k) == GENEL}
IC = {"ANA_ILAN_TABLOSU", "SET_ILAN_TABLOSU", "HAYVAN_ILAN_TABLOSU", "AYAR_CIFT_YENI_ALTIN", "AYAR_CIFT_DIJITAL_YENI_ALTIN", "ALAN_DEGERI_YOK", "ALAN_TEKRARLI", "BILINMEYEN_ALAN", "ISIM_ALANI_YA_DA_BILINMEYEN_ALAN", "CIFT_BULUNAMADI"}
if len(kodlar) < 30 or genel != IC or {k for k in G.YAPILACAK if not k.startswith("OZEL_")} - kodlar - {"BURC_SECIMI_YOK_YA_DA_TANINMADI"}:
    hata.append(f"yapilacak: cumlesi olmayan neden {genel ^ IC}, kullanilmayan cumle {set(G.YAPILACAK) - kodlar}")   # OZEL_ cumleleri: test_ozel.py
hata += [f"yapilacak uzun ya da cok satirli: {k}" for k in kodlar if len(G.yapilacak(k)) > 380 or "\n" in G.yapilacak(k) or '"' in k]
kd = Path(tempfile.mkdtemp()) / "k.json"
kd.write_text(json.dumps(hayvan("KEDI", "LEO", f=lambda v, x, k: v.pop(6))))
with contextlib.redirect_stdout(io.StringIO()) as o_:
    rc_ = G.main([str(kd), str(kd) + ".cikti"])
if rc_ != 2 or o_.getvalue().splitlines() != ["GIRDI DUR KISISELLESTIRME_EKSIK", "YAPILACAK: " + G.YAPILACAK["KISISELLESTIRME_EKSIK"]]:
    hata.append(f"duran siparis ciktisi {rc_} {o_.getvalue()}")
print("\n".join(hata) or "test_girdi PASS")
sys.exit(bool(hata))
