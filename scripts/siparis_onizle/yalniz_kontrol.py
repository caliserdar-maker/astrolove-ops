#!/usr/bin/env python3
"""YALNIZ_KONTROL karari (2 Ara 2026, Merkez / Serdar "basla"; ilk "Digital, No Names" siparisi): siparis_v2'de TUM_RC != 0 iken dosyalar
gizli V2 klasorune YALNIZ_KONTROL_ onekiyle (musteri dosyasi DEGIL) konur mu? Evet yalniz su durumda: tek FAIL uretim kapisi a ve a'nin
icinde YALNIZ ana_ort > 0.5 (bilinen No Names riski, PLAN_NONAME_TANI.md: ornek 0.51); ana_p999 <= 10, dis_ort <= 0.5, dis_p999 <= 10 ve yerel
kume <= esik PASS olmali (inceleme 2 Ara YUKSEK 2: leke / yanlis katman bu yoldan gecmez). Geri kalan her kapi PASS. Kapi / esik DEGISMEZ:
kosu yine FAIL (cikis 1) biter, dosya musteri adiyla yazilmaz, karar Serdar'in.
Kosullar (hepsi): KAPI.json'da b c d e g h i kapilarinin HEPSI var ve PASS True (diger dict kapilar da PASS); KESIT_OZET girdi / teslim /
kesit / kirmizi_nokta / onizleme PASS, uretim_kapilari'nda 'a' ve 'PASS' disi her alan True (kosu_ayni None olamaz); HALKA_KAPI turleri tam
{baski, onizleme} ve hepsi PASS (HALKA_KAPI_ATLA ile gecilen FAIL burada gecmez).
4 Ara 2026 (Kapi-A-3A; v2 KARARLAR_20261204_216): kapi a HALKA_DUZELT=1 yolunda (kaynak png) kodlayici kontrolu (kod_karo_max <= 1.0,
kod_ana_p999 <= 10, kod_p999 <= 10, kod_kume_px <= kume_esik) de PASS olmali; biri FAIL, eksik ya da kapi a sebep alanli (PNG yok / boyut
yanlis) ise yazilmaz. bilgi_kod_ort_R/G/B karara GIRMEZ.
Kullanim: yalniz_kontrol.py KAPI.json KESIT_OZET.json HALKA_KAPI_1.json [...]   cikis 0 = YALNIZ_KONTROL yaz, 1 = yazma"""
import json
import sys

BEKLENEN_KAPILAR = ("b", "c", "d", "e", "g", "h", "i")                # siparis_kapi.py (halka_yama) a disindaki kapilar


def karar(kapi, kesit, halkalar):
    h = []
    a = kapi.get("a")
    if not (isinstance(a, dict) and a.get("PASS") is False):
        h.append("kapi a FAIL degil")
    else:                                                              # yalniz ana_ort asimi; a'nin diger olcutleri siparis_kapi esikleriyle PASS
        try:
            if not float(a["ana_ort"]) > 0.5:
                h.append("kapi a: ana_ort asimi yok (baska olcut FAIL)")
            if not (int(a["ana_p999"]) <= 10 and float(a["dis_ort"]) <= 0.5 and int(a["dis_p999"]) <= 10 and int(a["kume_px"]) <= int(a["kume_esik"])):
                h.append("kapi a: ana_ort disi olcut FAIL (ana_p999 / dis_ort / dis_p999 / kume)")
        except (KeyError, TypeError, ValueError):
            h.append("kapi a olculeri eksik")
        # 4 Ara Kapi-A-3A: HALKA_DUZELT=1 kapi a (kaynak png) kodlayici kontrolu tasir; biri FAIL / eksikse YALNIZ_KONTROL yazilmaz (esikler kapi_a.py)
        if a.get("kaynak") == "png" or a.get("sebep") is not None or any(str(k).startswith("kod_") for k in a):
            try:
                if a.get("sebep") is not None:
                    h.append(f"kapi a: {a['sebep']}")
                elif not (a["kod_PASS"] is True and float(a["kod_karo_max"]) <= 1.0 and int(a["kod_ana_p999"]) <= 10 and int(a["kod_p999"]) <= 10
                          and int(a["kod_kume_px"]) <= int(a["kume_esik"]) and a.get("a_png_PASS") is not None):
                    h.append("kapi a: kodlayici kontrolu FAIL (kod_karo / kod_ana_p999 / kod_p999 / kod_kume)")
            except (KeyError, TypeError, ValueError):
                h.append("kapi a kodlayici olculeri eksik")
    for ad in BEKLENEN_KAPILAR:
        if ad not in kapi:
            h.append(f"uretim kapisi {ad} yok")
    for ad, x in kapi.items():
        if ad != "a" and isinstance(x, dict) and x.get("PASS") is not True:
            h.append(f"uretim kapisi {ad} FAIL")
    for ad in ("girdi", "teslim", "kesit", "kirmizi_nokta", "onizleme"):
        if not (isinstance(kesit.get(ad), dict) and kesit[ad].get("PASS") is True):
            h.append(f"kesit {ad} FAIL")
    uk = kesit.get("uretim_kapilari")
    if not isinstance(uk, dict):
        h.append("kesit uretim_kapilari yok")
    else:
        for ad, x in uk.items():
            if ad not in ("a", "PASS") and x is not True:
                h.append(f"kesit uretim_kapilari {ad} {x}")
    if sorted(x.get("tur") for x in halkalar) != ["baski", "onizleme"]:
        h.append(f"halka kapisi turleri {sorted(str(x.get('tur')) for x in halkalar)} != [baski, onizleme]")
    for i, x in enumerate(halkalar):
        if x.get("PASS") is not True:
            h.append(f"halka kapisi {x.get('tur', i)} FAIL")
    return h


def main(a):
    if len(a) < 3:
        print("YALNIZ_KONTROL HAYIR ['girdi eksik']"); return 1
    try:
        kapi, kesit = json.load(open(a[0])), json.load(open(a[1]))
        halkalar = [json.load(open(p)) for p in a[2:]]
    except Exception as e:
        print("YALNIZ_KONTROL HAYIR", [f"okunamadi {type(e).__name__}"]); return 1
    h = karar(kapi, kesit, halkalar)
    print("YALNIZ_KONTROL", "EVET" if not h else "HAYIR", h, "kapi_a", json.dumps(kapi.get("a"), default=str)[:300])
    return 0 if not h else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
