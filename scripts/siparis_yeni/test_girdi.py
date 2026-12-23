#!/usr/bin/env python3
"""girdi.py testi (ag yok, tasarim gerekmez): 156 ilan, 84 renk x boy, klasik surum, hatali siparisler. Cikis 0 = PASS."""
import copy
import sys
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
print("\n".join(hata) or "test_girdi PASS")
sys.exit(bool(hata))
