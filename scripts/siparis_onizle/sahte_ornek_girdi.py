#!/usr/bin/env python3
"""SAHTE siparis girdisi, GERCEK Etsy adlariyla (4 Ara 2026, Siparis-Hatti-Tamamlama F; siparis-yardimci mod=sahte_ornek). Etsy OKUNMAZ,
receipt YOK, gercek siparis verisi YOK. pw_ornek_girdi.py tabani; fark: Format / Color / Size degerleri ve ciftin kisisellestirme alan adlari
uydurma degil, data/pod/etsy_varyasyon_adlari.json'dan (envanter-oku mod=hat salt okuma ciktisi) AYNEN alinir. Istenen (Format, renk, olcu)
Etsy'de yoksa, ciftin alan adlari veride yoksa ya da hattin okudugu adlarla (kesit_olcum.isim_alanlari + "Your message") ayni degilse
cikis 1 (uydurma adla kosu yapilmaz). Ayni burclu ciftte alanlar "Left name" / "Right name" (D2).
Renk (5 Ara 2026, R-79-1): siparis_v2_girdi.renk_format_izinli (PURE_WHITE yalniz baski) bu betikte de, Etsy verisinden ONCE; tutmazsa cikis 1.
Yeni format adlari (5 Ara 2026, KARARLAR_20261205_21): "Digital, Your Names" / "Printed, Your Names" Etsy verisinde (envanter fotografi)
yoksa cikis 1 (uydurma ad yok; bagimsiz inceleme YUKSEK 1). Etsy'de ad degisince yeni envanter kosusu + veri gerekir.
Isimler TESTA / TESTB, mesaj "Test message one"; "Digital, No Names"de isim / mesaj alanlari BOS (gercek No Names ilaninda oldugu gibi).
SENARYO (4 Ara 2026, O2; plan 2.9, K1 Matris C, K2): ortam degiskeni SENARYO verilirse (siparis-yardimci yalniz mod=sahte_ornek'te koyar)
data/pod/sahte_senaryo.json'daki o kimligin isim / mesaj / kalem / adet degerleri ve alan bozulmasi, YUKARIDAKI gecerli girdi kurulduktan SONRA
uygulanir (gecerli Etsy adi denetimi bozulmadan once aynen calisir). Bilinmeyen kimlik ya da senaryo kosulu (cift sirasi, ayni burc, format,
renk) tutmazsa cikis 1. SENARYO yoksa / bossa bugunku TESTA / TESTB girdisi (geriye uyumlu). Senaryo isim ve mesajlari uydurmadir.
SAHTE_KISISEL (5 Ara 2026, Siparis-Test-Kosusu C): ortam degiskeni SAHTE_KISISEL = base64(JSON {isim1, isim2, mesaj}) verilirse (siparis-yardimci
yalniz mod=sahte_ornek, receipt / senaryo / kusur bos ve No Names degilken koyar) isim / mesaj bu degerler olur (rastgele test secicisi).
Bicim kurali (Etsy alan kurali, Merkez gorev metni): isim 1-11 Ingilizce harf; mesaj 1-35 karakter, yazdirilabilir ASCII (0x20-0x7E, emoji /
satir sonu yok), basta / sonda bosluk yok; anahtarlar tam bu uc. Uymazsa, senaryo ile birlikte ya da No Names'te verilirse cikis 1.
VARSAYIM: siparis okumasindaki ozellik adlari "Color" / "Size" / "Format" (siparis-kisisel-oku formatted_name; envanterde renk ozelliginin
adi "Primary color"). Bu dosya siparis okumasinin adlarini taklit eder; envanter adini degil.
Kullanim: [SENARYO=<kimlik> | SAHTE_KISISEL=<b64>] sahte_ornek_girdi.py CIFT OLCU RENK FORMAT CIKTI_JSON"""
import base64
import binascii
import csv
import json
import os
import re
import sys
from pathlib import Path

KOK = Path(__file__).resolve().parents[2]
ILANLAR = KOK / "data" / "pod" / "pod78_ids.csv"
VERI = KOK / "data" / "pod" / "etsy_varyasyon_adlari.json"
SENARYOLAR = KOK / "data" / "pod" / "sahte_senaryo.json"
SAHTE = ("TESTA", "TESTB", "Test message one")
NONAME_FMT = "Digital, No Names"
BURCLAR = ("AQUARIUS", "ARIES", "CANCER", "CAPRICORN", "GEMINI", "LEO", "LIBRA", "PISCES", "SAGITTARIUS", "SCORPIO", "TAURUS", "VIRGO")
KIMLIK = re.compile(r"^[A-Z][A-Z0-9]{1,5}[a-z]?$")
ISIM_RE = re.compile(r"[A-Za-z]{1,11}")                                 # SAHTE_KISISEL isim: 1-11 Ingilizce harf
MESAJ_RE = re.compile(r"[\x20-\x7e]{1,35}")                            # SAHTE_KISISEL mesaj: 1-35 yazdirilabilir ASCII
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kesit_olcum import isim_alanlari, olcu_oku  # noqa: E402
from siparis_v2_girdi import renk_format_izinli  # noqa: E402   (5 Ara R-79-1: gercek girdi yoluyla AYNI renk / format kurali)


def uclu_bul(veri, fmt, renk, olcu):
    for f, c, s in veri["aileler"]["poster"]["uclu"]:
        if f == fmt and c.strip().upper().replace(" ", "_") == renk and olcu_oku(s) == olcu:
            return f, c, s
    return None


def senaryo_oku(kimlik, yol=SENARYOLAR):
    """kimlik -> senaryo sozlugu (C13 gibi 'ayni' isaretli kimlik hedefine cozulur); yoksa None."""
    if not KIMLIK.match(kimlik or ""):
        return None
    s = json.loads(Path(yol).read_text(encoding="utf-8"))["senaryolar"].get(kimlik)
    if s and s.get("ayni"):
        s = {**json.loads(Path(yol).read_text(encoding="utf-8"))["senaryolar"][s["ayni"]], "ayni": s["ayni"]}
    return s


def sahte_kisisel_oku(b64):
    """base64(JSON {isim1, isim2, mesaj}) -> ((isim1, isim2, mesaj), '') ya da (None, hata). Deger hata metnine GIRMEZ."""
    try:
        d = json.loads(base64.b64decode(b64, validate=True).decode("utf-8"))
    except (binascii.Error, ValueError, UnicodeDecodeError):
        return None, "base64 / JSON okunamadi"
    if not isinstance(d, dict) or set(d) != {"isim1", "isim2", "mesaj"} or not all(isinstance(v, str) for v in d.values()):
        return None, "anahtarlar tam isim1 / isim2 / mesaj (metin) olmali"
    if not (ISIM_RE.fullmatch(d["isim1"]) and ISIM_RE.fullmatch(d["isim2"])):
        return None, "isim 1-11 Ingilizce harf olmali"
    if not MESAJ_RE.fullmatch(d["mesaj"]) or d["mesaj"] != d["mesaj"].strip():
        return None, "mesaj 1-35 yazdirilabilir ASCII, basta / sonda bosluk yok"
    return (d["isim1"], d["isim2"], d["mesaj"]), ""


def kosul_denetle(kimlik, s, cift_arg, b1, b2, renk, fmt):
    """Senaryonun kosulu dispatch girdisiyle tutuyor mu; tutmuyorsa hata metni, tutuyorsa ''."""
    k = s.get("kosul") or {}
    sira = "alfabetik" if cift_arg.upper() == f"{b1}_{b2}" else "ters"
    if sira != k.get("cift_sirasi", "alfabetik"):
        return f"cift sirasi {sira}, senaryo {k.get('cift_sirasi', 'alfabetik')} ister"
    if "ayni_burc" in k and (b1 == b2) != k["ayni_burc"]:
        return f"senaryo {'ayni' if k['ayni_burc'] else 'farkli'} burclu cift ister"
    if "renk" in k and renk != k["renk"]:
        return f"senaryo renk {k['renk']} ister"
    if "format" in k and fmt != k["format"]:
        return f"senaryo format {k['format']!r} ister"
    if "format" not in k and kimlik not in ("S00", "C13") and fmt == NONAME_FMT:
        return "senaryo No Names ilaninda kosulmaz (kosulunda format yok)"
    return ""


def yer_tut(ad, b1, b2):
    diger = next(b for b in BURCLAR if b not in (b1, b2))
    return ad.replace("{B1c}", b1.capitalize()).replace("{B2c}", b2.capitalize()).replace("{DIGERc}", diger.capitalize())


def bozulma_uygula(var, s, b1, b2):
    """Senaryo alan bozulmasi (sira: ad_degistir, sil, ayarla). Var olmayan alana ad_degistir / sil -> hata (sessiz no-op yok)."""
    for eski, yeni in (s.get("ad_degistir") or {}).items():
        eski, yeni = yer_tut(eski, b1, b2), yer_tut(yeni, b1, b2)
        hit = [x for x in var if x["ad"] == eski]
        if not hit:
            raise ValueError(f"ad_degistir: {eski!r} alani yok")
        for x in hit:
            x["ad"] = yeni
    for ad in s.get("sil") or []:
        ad = yer_tut(ad, b1, b2)
        if not any(x["ad"] == ad for x in var):
            raise ValueError(f"sil: {ad!r} alani yok")
        var[:] = [x for x in var if x["ad"] != ad]
    for ad, deger in (s.get("ayarla") or {}).items():
        ad = yer_tut(ad, b1, b2)
        hit = [x for x in var if x["ad"] == ad]
        if not hit:
            raise ValueError(f"ayarla: {ad!r} alani yok")
        for x in hit:
            x["deger"] = deger
    return var


def main(a, veri_yol=VERI, senaryo=None, senaryo_yol=SENARYOLAR, sahte_kisisel=None):
    cift, olcu, renk, fmt, cikti = a
    kimlik = os.environ.get("SENARYO", "") if senaryo is None else senaryo
    sk = os.environ.get("SAHTE_KISISEL", "") if sahte_kisisel is None else sahte_kisisel
    skd = None
    if sk:                                                             # 5 Ara (Siparis-Test-Kosusu C)
        if kimlik or fmt == NONAME_FMT:
            print("sahte_ornek_girdi: SAHTE_KISISEL senaryo ile ya da No Names'te verilmez", file=sys.stderr)
            return 1
        skd, h = sahte_kisisel_oku(sk)
        if skd is None:
            print(f"sahte_ornek_girdi: SAHTE_KISISEL gecersiz: {h}", file=sys.stderr)
            return 1
    b1, b2 = sorted(cift.upper().split("_"))
    lid = next((r["listing_id"] for r in csv.DictReader(open(ILANLAR, encoding="utf-8")) if r["cift"].strip().upper() == f"{b1}_{b2}"), None)
    if lid is None:
        print(f"sahte_ornek_girdi: {b1}_{b2} ilani yok", file=sys.stderr)
        return 1
    if not renk_format_izinli(renk, fmt):                              # 5 Ara R-79-1: PURE_WHITE yalniz baski (siparis_v2_girdi ile ayni fonksiyon)
        print(f"sahte_ornek_girdi: renk {renk} + {fmt!r} siparis_v2 kuralinda yok (renk_format_izinli)", file=sys.stderr)
        return 1
    veri = json.loads(Path(veri_yol).read_text(encoding="utf-8"))
    u = uclu_bul(veri, fmt, renk, olcu)
    if u is None:
        print(f"sahte_ornek_girdi: Etsy'de ({fmt!r}, {renk}, {olcu}) yok (etsy_varyasyon_adlari.json)", file=sys.stderr)
        return 1
    alanlar = set((veri["aileler"]["poster"].get("cift_alanlar") or {}).get(f"{b1}_{b2}") or [])
    adlar = (*isim_alanlari(b1, b2), "Your message")
    if alanlar != set(adlar):
        print(f"sahte_ornek_girdi: {b1}_{b2} alan adlari veride {sorted(alanlar)}, hat {sorted(adlar)}", file=sys.stderr)
        return 1
    s = None
    if kimlik:
        s = senaryo_oku(kimlik, senaryo_yol)
        if s is None:
            print(f"sahte_ornek_girdi: senaryo {kimlik!r} katalogda yok (data/pod/sahte_senaryo.json)", file=sys.stderr)
            return 1
        h = kosul_denetle(kimlik, s, cift, b1, b2, renk, fmt)
        if h:
            print(f"sahte_ornek_girdi: senaryo {kimlik} kosulu tutmadi: {h}", file=sys.stderr)
            return 1
    deg = ["", "", ""] if fmt == NONAME_FMT else list(skd or SAHTE)
    for i, alan in enumerate(("isim1", "isim2", "mesaj")):
        if s is not None and alan in s:
            deg[i] = s[alan]
    var = [dict(ad=adlar[0], deger=deg[0]), dict(ad=adlar[1], deger=deg[1]), dict(ad=adlar[2], deger=deg[2]),
           dict(ad="Color", deger=u[1]), dict(ad="Size", deger=u[2]), dict(ad="Format", deger=u[0])]
    lid_ = int(lid)
    if s is not None:
        try:
            bozulma_uygula(var, s, b1, b2)
        except ValueError as e:
            print(f"sahte_ornek_girdi: senaryo {kimlik}: {e}", file=sys.stderr)
            return 1
        if s.get("ilan_baska_cift"):
            lid_ = int(next(r["listing_id"] for r in csv.DictReader(open(ILANLAR, encoding="utf-8")) if r["cift"].strip().upper() != f"{b1}_{b2}"))
    kalem = {"listing_id": lid_, "sku": "SAHTE-HAT-ORNEK", "varyasyon": var}
    if s is not None and int(s.get("adet", 1)) != 1:
        kalem["adet"] = int(s["adet"])
    kalemler = [kalem]
    if s is not None and int(s.get("kalem", 1)) > 1:
        kalemler += [dict(kalem, sku=f"SAHTE-HAT-ORNEK-{n}", varyasyon=[dict(x) for x in var]) for n in range(2, int(s["kalem"]) + 1)]
    Path(cikti).write_text(json.dumps({"receipt_id": None, "kalemler": kalemler}, ensure_ascii=False), encoding="utf-8")
    ne = f"senaryo {kimlik}" if s is not None else "SAHTE_KISISEL (rastgele)" if skd else ("bos isim / mesaj" if fmt == NONAME_FMT else "TESTA / TESTB")
    print(f"sahte_ornek_girdi: sahte KISISEL.json yazildi (gercek Etsy adlari; {ne})")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
