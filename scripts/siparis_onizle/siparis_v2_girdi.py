#!/usr/bin/env python3
"""Siparis V2 girdisi (18-19 Kas, REAL GO V2): Etsy okumasi KISISEL.json -> uretim istegi istek.json (cift, isim1, isim2, mesaj_b64, renk,
olcu). Isim ve mesaj dispatch girdisine GIRMEZ; bu betik once ::add-mask:: satirlarini basar (satir, kelime >= 3, buyuk/kucuk bicimler),
sonra yalniz True/False basar. DEGER BASMAZ. Beklenen cift / olcu / renk / Format (dispatch girdisi, musteri verisi degil) Etsy
okumasiyla tutmazsa cikis 1, istek yazilmaz.
"Digital, No Names" (2 Ara 2026, Merkez / Serdar "basla"; KARARLAR_20261128_84/_94/_98, ornek KARARLAR_116 e): isim alanlari yok ya da BOS,
mesaj BOS olmali; uretim isimleri = cift burc adlari (isim1 = alfabetik ilk burc, solda; BUYUK harf),
mesaj = NONAME_MESAJ. Etsy'de dolu kisisellestirme ya da bilinmeyen alan varsa cikis 1 (No Names degil: DUR, karar Serdar'in).
Isim alani olmadigi icin cift Etsy ilanindan dogrulanir: kalemin listing_id'si data/pod/pod78_ids.csv'de dispatch'teki cifte esit olmali
(inceleme 2 Ara YUKSEK 1). Buyuk harf: motor isim kapisi buyuk harf cizer (halka_yama/siparis_kapi.py:112 isim.upper(), Cinzel).
Ayni burclu cift (4 Ara 2026 gece, Siparis-Hatti-Tamamlama D2; envanter: 12 ilan): Etsy isim alanlari "Left name" (isim1, solda) /
"Right name" (isim2, sagda); "Name under" yok. Alanlar burc tasimadigi icin cift ilan no'dan (pod78_ids.csv) dogrulanir (ilan_cift).
Farkli burclu ciftte Left / Right alani varsa cikis 1. Maske iki bicimi de kapsar.
Renk (4 Ara 2026, Secenek A): RENKLER (MIDNIGHT_BLUE, PURE_WHITE); baska renk cikis 1. 5 Ara (R-79-1): renk_format_izinli (PURE_WHITE yalniz
baski; siparis-yardimci.yml renk case'i ile ayni kural; tanim siparis_v2_on_denetim.py) bu betikte de uygulanir; sahte_ornek_girdi.py
ayni fonksiyonu cagirir.
Ilan (5 Ara 2026, R-O4-1): kalemin listing_id'si pod78_ids.csv'de dispatch'teki cifte esit olmali, TUM ciftlerde (once yalniz ayni burclu
ciftte ve No Names'te denetleniyordu).
Mesaj (5 Ara 2026, R-78-3): MESAJ_AZAMI = 35 = depodaki PLAN (scripts/pod/metin_78.py kisisel_alanlar "Your message": "max": 35, "zorunlu": True;
musteri metni metin_78.py "Message: up to 35 characters"). Canli ilanin max_allowed_characters degeri bu isde OLCULMEDI (Drive envanter_47238527815
ENVANTER.csv kisisel_ayrinti.azami okunmadi; acik madde). Bos ya da > 35 mesaj cikis 1 (fail-closed: kesilmez, sessizce gecmez).
Adet (4 Ara 2026, O3 C; KARARLAR_163, S16): her kalemde adet (siparis_kisisel transaction quantity) 1 olmali ve kalem 1 olmali; degilse
adet_1 / kalem_1 false, '::error title=ADET::' (sayi yazilmaz), cikis 1. --adet-zorunlu (yalniz siparis-yardimci MOD=siparis_v2): adet alani
yoksa FAIL (O3 oncesi okunmus KISISEL.json adet tasimaz: yeniden okuma gerekir). Bayraksiz (pw_ornek / sahte): adet yoksa 1 sayilir.
Personalized (4 Ara 2026, O3 D; plan K12): No Names'teki bilinmeyen alan kurali Personalized dalinda da: izinli adlar Format, Color /
Primary color, Size, isim alanlari (isim_alani_mi), "Your message"; baskasi bilinmeyen_alan_yok=false, cikis 1.
Format adlari (5 Ara 2026, KARARLAR_20261205_21): "Digital, Your Names" ve "Printed, Your Names" Personalized dalindan gecer (NONAME_FMT
disindaki her format); eski adlar ayni. Dispatch Format ile Etsy Format AYNEN esit olmali (esdeger ad kabul edilmez: fail-closed).
9 Ara 2026 (saglik testi; Merkez A1 / A2 / A4): Format kanonik ad (kesit_olcum.kanonik_varyasyon: dijital ilanda Format yoksa "Digital, Your Names",
"Printed" -> "Printed, Your Names"); ilan cifti dijital78_ids.csv'yi de okur; farkli burclu ciftte Left name / Right name (isim1 / isim2) kabul,
Name under ile karisik ya da tek alan FAIL (kesit_olcum.isim_degerleri); No Names dali DEGISMEDI. Dispatch Format kanonik adla verilir.
10 Ara 2026 (KARARLAR_20261210 madde 43, kutu etiketi): canli isim kutulari galeri kart 03 ile ayni "Name Under <Burc>" olacak (ayni burclu
ciftte "Name Under <Burc> (Left)" / "(Right)"); kesit_olcum.kanonik_varyasyon bunlari ic ada indirir (eski "Left name" / "Right name" /
"Name under <Burc>" siparisleri aynen okunur). Ayni alan adi kalemde iki kez gelirse alan_tekrar_yok false, cikis 1 (iki dalda da).
Kullanim: siparis_v2_girdi.py KISISEL.json CIFT OLCU RENK FORMAT ISTEK_JSON [--adet-zorunlu]"""
import base64
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from kesit_olcum import LR_ALANLAR, alan_tekrarli, ilan_cifti as _ilan_cifti, isim_alani_mi, isim_degerleri, kanonik_varyasyon, olcu_oku  # noqa: E402
from siparis_v2_on_denetim import FORMATLAR, renk_format_izinli  # noqa: E402   (5 Ara R-79-1: tek kaynak; on denetim ve sahte_ornek_girdi ayni fonksiyon)

NONAME_FMT = "Digital, No Names"
NONAME_MESAJ = "Two Signs, One Story"
ILANLAR = Path(__file__).resolve().parents[2] / "data" / "pod" / "pod78_ids.csv"   # 78 poster ilani: listing_id -> cift
NONAME_ALANLAR = ("Color", "Size", "Format")                          # No Names'te izinli dolu alanlar; isim / mesaj alani varsa bos olmali
PERS_ALANLAR = ("Format", "Color", "Primary color", "Size")           # O3 D: Personalized'da izinli ozellik adlari (+ isim alanlari, Your message)
RENKLER = ("MIDNIGHT_BLUE", "PURE_WHITE")                             # 4 Ara: siparis_v2 uretim yolu olan renkler
MESAJ_AZAMI = 35                                                      # 5 Ara R-78-3: "Your message" sinir PLANI (metin_78.py kisisel_alanlar; canli olculmedi)
AYIRICI = r"[\r\n\x0b\x0c\x85  ]+"


def maskeler(degerler):
    m = set()
    for t0 in degerler:
        for t in [t0] + re.split(AYIRICI, t0):
            t = t.strip()
            if not t or re.search(AYIRICI, t):
                continue
            m |= {t, t.upper(), t.lower(), t.title(), t.capitalize()}
            for w in t.split() + re.split(r"[^\w]+", t):            # bosluk ve noktalama / tire parcalari (Always-and-Forever -> Forever)
                w = w.strip(".,!?;:\"'()")
                if len(w) >= 3:
                    m |= {w, w.upper(), w.lower(), w.capitalize()}
    return sorted(x for x in m if x)


def ilan_cifti(lid):
    """listing_id -> cift (pod78_ids.csv, sonra 9 Ara A1 dijital78_ids.csv); yoksa ''. Tek kaynak kesit_olcum.ilan_cifti."""
    return _ilan_cifti(lid)


def adet_bir(kalemler, zorunlu):
    """Her kalemin adedi tam sayi 1 mi (bool / metin / None FAIL). Bayraksiz cagrida adet alani yoksa 1 sayilir."""
    return all(type(x.get("adet", None if zorunlu else 1)) is int and x.get("adet", None if zorunlu else 1) == 1 for x in kalemler)


def adet_hata(d):
    if not (d.get("adet_1", True) and d.get("kalem_1", True)):              # sayi yazilmaz (deger loga girmez)
        print("::error title=ADET::adet ya da kalem > 1: Merkez'e tek satir")


def main(a):
    a = list(a)
    zorunlu = "--adet-zorunlu" in a                                       # O3 C: yalniz siparis-yardimci MOD=siparis_v2
    kis, cift, olcu, renk, fmt, cikti = [x for x in a if x != "--adet-zorunlu"]
    k = json.load(open(kis, encoding="utf-8"))["kalemler"]
    v = kanonik_varyasyon(k[0]) if k else {}                              # null deger -> "" (maske cokmesin); 9 Ara A1 / A2 Format kanonik ad
    isimler = {ad[len("Name under "):].strip().upper(): d for ad, d in v.items() if ad.startswith("Name under ")}
    lr = {ad: d for ad, d in v.items() if ad in LR_ALANLAR}                 # ayni burclu cift: Left name / Right name
    mesaj = v.get("Your message", "")
    rid = str((json.load(open(kis, encoding="utf-8")) or {}).get("receipt_id") or "")
    for t in maskeler(list(isimler.values()) + list(lr.values()) + [mesaj]) + ([rid] if rid else []):   # ONCE maske, sonra her sey
        print("::add-mask::" + t.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A"))
    b1, b2 = sorted(cift.upper().split("_"))
    ayni = b1 == b2
    e1, e2, alan_ok, alan_say = isim_degerleri(v, b1, b2)             # isim1 = sol (Left name / Name under b1), isim2 = sag; 9 Ara A4
    isim_deg = [e1, e2]                                                # farkli burcta Left / Right kabul; karisik ya da eksik alan FAIL
    if renk not in RENKLER or not renk_format_izinli(renk, fmt):
        print("GIRDI", json.dumps(dict(renk_destekli=renk in RENKLER, renk_format_izinli=renk_format_izinli(renk, fmt), PASS=False)))
        return 1
    if fmt == NONAME_FMT:                                              # No Names: musteri verisi yok, isim = burc adi, standart mesaj
        d = dict(kalem_1=len(k) == 1, adet_1=adet_bir(k, zorunlu), cift_alfabetik=cift.upper() == f"{b1}_{b2}",
                 isim_alanlari_bos=all(not str(x or "").strip() for x in list(isimler.values()) + list(lr.values())), mesaj_bos=not str(mesaj or "").strip(),
                 bilinmeyen_alan_yok=all(ad in NONAME_ALANLAR or isim_alani_mi(ad, b1, b2) or ad == "Your message" for ad in v),
                 isim_alani_cift=(not isimler) if ayni else (set(isimler) <= {b1, b2} and not lr), ilan_cift=bool(k) and ilan_cifti(k[0].get("listing_id")) == f"{b1}_{b2}",
                 renk_ayni=v.get("Color", "").strip().upper().replace(" ", "_") == renk, olcu_ayni=olcu_oku(v.get("Size", "")) == olcu,
                 alan_tekrar_yok=bool(k) and not alan_tekrarli(k[0]),           # 10 Ara: ayni alan iki kez (sozlukte ezilmesin)
                 format_ayni=v.get("Format", "") == fmt)
        d["PASS"] = all(d.values())
        print("GIRDI", json.dumps(d))
        adet_hata(d)
        if not d["PASS"]:
            return 1
        ist = dict(cift=f"{b1}_{b2}", isim1=b1, isim2=b2, mesaj_b64=base64.b64encode(NONAME_MESAJ.encode("utf-8")).decode(), renk=renk, olcu=olcu,
                   no_names=True)
        Path(cikti).write_text(json.dumps(ist, ensure_ascii=False), encoding="utf-8")
        return 0
    d = dict(kalem_1=len(k) == 1, adet_1=adet_bir(k, zorunlu), cift_alfabetik=cift.upper() == f"{b1}_{b2}", isim_alan_2=alan_say == 2,
             isim_burclari_cift=alan_ok, isimler_dolu=all(str(x).strip() for x in isim_deg) and alan_say == 2,
             mesaj_dolu=bool(mesaj.strip()), mesaj_35=len(mesaj.strip()) <= MESAJ_AZAMI, mesaj_tek_satir=not re.search(AYIRICI, mesaj.strip()),
             renk_ayni=v.get("Color", "").strip().upper().replace(" ", "_") == renk, olcu_ayni=olcu_oku(v.get("Size", "")) == olcu,
             format_ayni=v.get("Format", "") == fmt, format_bilinen=fmt in FORMATLAR,   # 5 Ara: bilinmeyen format adi DUR (tek kaynak listesi)
             bilinmeyen_alan_yok=all(ad in PERS_ALANLAR or isim_alani_mi(ad, b1, b2) or ad in LR_ALANLAR or ad == "Your message" for ad in v),   # O3 D (plan K12); 9 Ara A4 Left / Right
             ilan_cift=bool(k) and ilan_cifti(k[0].get("listing_id")) == f"{b1}_{b2}",   # 5 Ara R-O4-1: TUM ciftlerde (D2 YUKSEK 1 yalniz ayni burc)
             alan_tekrar_yok=bool(k) and not alan_tekrarli(k[0]))                         # 10 Ara: ayni etiket iki kez (sozlukte ezilmesin)
    d["PASS"] = all(d.values())
    print("GIRDI", json.dumps(d))
    adet_hata(d)
    if not d["PASS"]:
        return 1
    ist = dict(cift=f"{b1}_{b2}", isim1=isim_deg[0].strip(), isim2=isim_deg[1].strip(),
               mesaj_b64=base64.b64encode(mesaj.strip().encode("utf-8")).decode(), renk=renk, olcu=olcu)
    Path(cikti).write_text(json.dumps(ist, ensure_ascii=False), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
