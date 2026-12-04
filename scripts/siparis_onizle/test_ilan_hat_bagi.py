#!/usr/bin/env python3
"""Ilan-hat bagi testi (4 Ara 2026, Siparis-Hatti-Tamamlama E; KARARLAR_20261204_171). AG YOK (socket kapali; dosya okuma).
Kaynak: data/pod/etsy_varyasyon_adlari.json (envanter-oku mod=hat salt okuma kosusu 47238527815; varyasyon_adlari_kur.py) + kart metni
(scripts/kart_standart/kartlar.py C1_SATIR). Musteri verisi yok.
YONTEM (inceleme E YUKSEK 1-2 sonrasi, ISLEVSEL): Etsy'deki her (Format, Color, Size) uclusu ve her ciftin alan adlari icin sahte siparis
okumasi (KISISEL.json bicimi) kurulur ve GERCEK hat kodundan gecirilir:
  siparis_v2 (KARAR, Serdar 4 Ara Secenek A: MIDNIGHT_BLUE her format, PURE_WHITE yalniz baski): siparis-yardimci.yml `case "$FMT"` ve
  `case "${RK:-}"` satirlari (kod metninden ayristirilir) + siparis_v2_girdi.main (gercek fonksiyon) -> cikis 0 olmali; olcu kesit_olcum.PX'te.
  Eski yol (diger renkler ve PW dijital): siparis-giris.yml renk ve olcu secenekleri (yalniz secenek denetimi; eski yolun kapi seti farkli).
Siparis okumasindaki ozellik adlari: envanter "Primary color" -> siparis "Color" (VARSAYIM, SIPARIS_AD; kanit: siparis_v2 renk kapisi "Color"
okur ve gercek siparisler bu kapidan geciyor; okuma kodu scripts/etsy/siparis_kisisel.py formatted_name'i aynen yazar).
Kart (C1_SATIR) format basliklari Etsy formatlariyla iki yonlu ayni olmali. kupa / yd: veride aile yoksa BILGI satiri basilir (denetlenmedi).
SINIR: Etsy panelinden SONRADAN yapilan degisikligi YAKALAMAZ (veri kosu aninin fotografidir; yeni envanter kosusu + yeni veri gerekir)."""
import ast
import contextlib
import copy
import csv
import io
import json
import re
import socket
import sys
import tempfile
from pathlib import Path


def _ag_yok(*a, **k):
    raise AssertionError("gercek ag acilmaya calisildi")


socket.socket.connect = _ag_yok
socket.create_connection = _ag_yok
KOK = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(KOK / "scripts" / "siparis_onizle"))
import kesit_olcum as KO  # noqa: E402
import siparis_v2_girdi as G  # noqa: E402

VERI = KOK / "data" / "pod" / "etsy_varyasyon_adlari.json"
BURCLAR = {"ARIES", "TAURUS", "GEMINI", "CANCER", "LEO", "VIRGO", "LIBRA", "SCORPIO", "SAGITTARIUS", "CAPRICORN", "AQUARIUS", "PISCES"}


def sabitler(yol, *adlar):
    """Modulu calistirmadan (AST) basit sabitleri okur: ad = "x" | ad1, ad2 = "x", "y" | ad = re.compile(r"...", ...)."""
    d = {}
    for n in ast.parse(Path(yol).read_text(encoding="utf-8")).body:
        if not isinstance(n, ast.Assign):
            continue
        for h in n.targets:
            if isinstance(h, ast.Name) and h.id in adlar:
                v = n.value
                if isinstance(v, ast.Call) and getattr(v.func, "attr", "") == "compile":
                    v = v.args[0]
                d[h.id] = ast.literal_eval(v)
            elif isinstance(h, ast.Tuple) and isinstance(n.value, ast.Tuple):
                for e, v in zip(h.elts, n.value.elts):
                    if isinstance(e, ast.Name) and e.id in adlar:
                        d[e.id] = ast.literal_eval(v)
    eksik = set(adlar) - set(d)
    assert not eksik, f"{yol}: sabit okunamadi {eksik}"
    return d


def yml_format_kabul(yol):
    """siparis-yardimci.yml `case "$FMT" in A|"B") ...;; ... *) ...` -> {A, B, ...} (yildiz haric)."""
    s = [x for x in Path(yol).read_text(encoding="utf-8").splitlines() if 'case "$FMT" in' in x]
    assert len(s) == 1, f"case \"$FMT\" satiri {len(s)} (tam 1 olmali)"
    govde = s[0].split('case "$FMT" in', 1)[1].split("esac", 1)[0]
    kabul = set()
    for parca in govde.split(";;"):
        if ")" not in parca:
            continue
        for d in parca.split(")", 1)[0].split("|"):
            d = d.strip().strip('"')
            if d and d != "*":
                kabul.add(d)
    assert kabul, "format kabul listesi bos"
    return kabul


def yml_renk_secenek(yol, girdi="renk"):
    m = re.search(girdi + r":\s*\n(?:\s+\w+:.*\n)*?\s+options:\s*\[([^\]]+)\]", Path(yol).read_text(encoding="utf-8"))
    assert m, f"siparis-giris {girdi} secenekleri okunamadi"
    return {x.strip().strip('"') for x in m.group(1).split(",")}


def yml_renk_kurali(yol):
    """siparis-yardimci.yml `case "${RK:-}" in` blogu -> {renk: 'baski' | 'hepsi'} (yildiz haric)."""
    s = Path(yol).read_text(encoding="utf-8").splitlines()
    i = [n for n, x in enumerate(s) if 'case "${RK:-}" in' in x]
    assert len(i) == 1, f'case "${{RK:-}}" satiri {len(i)}'
    d = {}
    for x in s[i[0] + 1:]:
        x = x.strip()
        if x.startswith("esac"):
            break
        m = re.match(r"([A-Z_]+)\)", x)
        if m:
            d[m.group(1)] = "baski" if '[ "$TT" = "baski" ]' in x else "hepsi"
    assert d, "renk kurali bos"
    return d


def kart_formatlari():
    """C1_SATIR'in format basliklari ("14 Sizes" haric; satir WA.BOYLAR icerdigi icin literal_eval degil, yalniz ilk ogeler)."""
    for n in ast.parse((KOK / "scripts" / "kart_standart" / "kartlar.py").read_text(encoding="utf-8")).body:
        if isinstance(n, ast.Assign) and any(isinstance(h, ast.Name) and h.id == "C1_SATIR" for h in n.targets):
            return [e.elts[0].value for e in n.value.elts if isinstance(e.elts[0], ast.Constant) and "Sizes" not in e.elts[0].value]
    raise AssertionError("kartlar.C1_SATIR yok")


def kabul_listeleri():
    yd = sabitler(KOK / "scripts" / "etsy" / "yd_yapi_kuru.py", "DIJITAL", "BASKI")
    yml = KOK / ".github" / "workflows" / "siparis-yardimci.yml"
    giris = KOK / ".github" / "workflows" / "siparis-giris.yml"
    return dict(
        format=yml_format_kabul(yml) & set(KO.FORMATLAR),
        renk_kurali=yml_renk_kurali(yml),
        renk=set(G.RENKLER) | yml_renk_secenek(giris),                 # matris.py uyumu
        renk_eski=yml_renk_secenek(giris), olcu_eski=yml_renk_secenek(giris, "olcu"),
        ciftler={r["cift"].strip().upper(): r["listing_id"].strip() for r in csv.DictReader(open(KOK / "data" / "pod" / "pod78_ids.csv", encoding="utf-8"))},
        olcu=set(KO.PX),
        kupa_soru=re.compile(sabitler(KOK / "scripts" / "prodigi" / "kisisel_siparis.py", "SORU_RE")["SORU_RE"], re.I),
        yd_format={yd["DIJITAL"], yd["BASKI"]},
        kart=kart_formatlari())


V2_KARAR = {"MIDNIGHT_BLUE": "hepsi", "PURE_WHITE": "baski"}         # Serdar 4 Ara Secenek A (SIPARIS_DERSLER test kapisi "Yol ve renk")
SIPARIS_AD = {"Format": "Format", "Primary color": "Color", "Color": "Color", "Size": "Size"}   # envanter adi -> siparis okumasi adi (VARSAYIM)
BASKI = {"Print", "Personalized Print"}
NONAME = "Digital, No Names"


def poster_alan_okunur(ad):
    """(matris.py uyumu) "Name under <Burc>", "Left name" / "Right name" ya da "Your message"."""
    if ad == "Your message" or ad in KO.LR_ALANLAR:
        return True
    return ad.startswith("Name under ") and ad[len("Name under "):].strip().upper() in BURCLAR


def renk_kodu(C):
    return C.strip().upper().replace(" ", "_")


def girdi_kos(td, cift, lid, alanlar, F, C, S, n=[0]):
    """Sahte siparis okumasi -> GERCEK siparis_v2_girdi.main; cikis kodu (ciktisi yutulur)."""
    n[0] += 1
    dolu = F != NONAME
    deg = {}
    for a in alanlar:
        deg[a] = ("Test message one" if a == "Your message" else ("TESTA" if a in (KO.isim_alanlari(*sorted(cift.split("_")))[0],) else "TESTB")) if dolu else ""
    var = [dict(ad=a, deger=d) for a, d in deg.items()] + [dict(ad="Color", deger=C), dict(ad="Size", deger=S), dict(ad="Format", deger=F)]
    k = td / f"K{n[0]}.json"
    k.write_text(json.dumps({"receipt_id": None, "kalemler": [{"listing_id": int(lid), "sku": "SAHTE", "varyasyon": var}]}), encoding="utf-8")
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        try:
            return G.main([str(k), cift, KO.olcu_oku(S), renk_kodu(C), F, str(td / "istek.json")])
        except Exception:                                              # cokme = FAIL
            return 99


def v2_olmali(F, C):
    r = V2_KARAR.get(renk_kodu(C))
    return r == "hepsi" or (r == "baski" and F in BASKI)


def v2_gecer(F, C, K):
    """yml kapilari (format case + renk case) siparis_v2'ye alir mi."""
    r = K["renk_kurali"].get(renk_kodu(C))
    return F in K["format"] and (r == "hepsi" or (r == "baski" and F in BASKI))


def farklar(veri, K, td=None):
    f = []
    A = veri["aileler"]
    p = A.get("poster")
    if not p:
        return ["poster ailesi veride yok"]
    for k in ("Format", "Color", "Size", "ozellik_adlari", "kisisel_alanlar", "uclu", "cift_alanlar"):
        if not p.get(k):
            f.append(f"poster {k} bos ya da yok")
    for x in p.get("ozellik_adlari") or []:
        if x not in SIPARIS_AD:
            f.append(f"poster ozellik adi hatta yok: {x!r}")
    kf = set(K["kart"]); ef = set(p.get("Format") or [])
    for x in sorted(kf - ef):
        f.append(f"kart Format Etsy'de yok: {x!r}")
    for x in sorted(ef - kf):
        f.append(f"Etsy Format kartta yok: {x!r}")
    for r, kural in V2_KARAR.items():
        if K["renk_kurali"].get(r) != kural:
            f.append(f"yml renk kurali {r}: {K['renk_kurali'].get(r)!r} != karar {kural!r}")
    td = td or Path(tempfile.mkdtemp())
    ca = p.get("cift_alanlar") or {}
    for c in sorted(set(K["ciftler"]) - set(ca)):
        f.append(f"cift veride yok: {c}")
    ref = "CANCER_LEO"
    for F, C, S in p.get("uclu") or []:
        if v2_olmali(F, C):
            if not v2_gecer(F, C, K):
                f.append(f"siparis_v2 yml kapisi reddeder: {(F, C, S)!r}")
            elif KO.olcu_oku(S) not in K["olcu"]:
                f.append(f"siparis_v2 olcu tablosunda yok: {(F, C, S)!r}")
            elif ref in ca and girdi_kos(td, ref, K["ciftler"][ref], ca[ref], F, C, S) != 0:
                f.append(f"siparis_v2_girdi reddeder: {(F, C, S)!r}")
        elif renk_kodu(C) not in K["renk_eski"] or KO.olcu_oku(S) not in K["olcu_eski"]:
            f.append(f"eski yol secenegi yok: {(F, C, S)!r}")
    ornek = {}
    for F, C, S in p.get("uclu") or []:
        if renk_kodu(C) == "MIDNIGHT_BLUE":
            ornek.setdefault(F, (F, C, S))
    for c, al in sorted(ca.items()):
        if c not in K["ciftler"]:
            f.append(f"cift ilan listesinde yok: {c}")
            continue
        for F, C, S in ornek.values():
            if girdi_kos(td, c, K["ciftler"][c], al, F, C, S) != 0:
                f.append(f"{c} {F}: siparis_v2_girdi alan adlarini reddeder {sorted(al)}")
    for x in (A.get("kupa") or {}).get("kisisel_alanlar") or []:
        if not K["kupa_soru"].match(x):
            f.append(f"kupa kisisellestirme alani okunmuyor: {x!r}")
    for x in (A.get("yd") or {}).get("Format") or []:
        if x not in K["yd_format"]:
            f.append(f"yd Format SKU cozucusunde yok: {x!r}")
    return f


SONUC = []


def kur_kapilari(K):
    """varyasyon_adlari_kur.py kapilari (inceleme E ORTA 5): sahte 78 ilanlik ENVANTER (musteri verisi yok) ile bilinen PASS + FAIL."""
    import varyasyon_adlari_kur as VK
    td = Path(tempfile.mkdtemp())
    SUT = list(VK.SUTUN)
    def yaz(satir, ad="ENVANTER.csv", ozet=None):
        d = td / str(len(list(td.iterdir()))); d.mkdir()
        with open(d / ad, "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=SUT); w.writeheader(); w.writerows(satir)
        oz = ozet if ozet is not None else dict(tam=True, satir=len(satir), ilan=len({r["listing_id"] for r in satir}))
        (d / "OZET.json").write_text(json.dumps(oz), encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
            return VK.main([str(d / ad), str(d / "OZET.json"), "test", str(d / "v.json")]), d / "v.json"
    tam = []
    for c, lid in K["ciftler"].items():
        b1, b2 = sorted(c.split("_"))
        tam.append(dict(aile="poster", listing_id=lid, Format="Personalized Print", Color="Midnight Blue", Size="8×10″ (20×25cm)",
                        ozellik_ham="Format[514]=Personalized Print ; Primary color[200]=Midnight Blue ; Size[513]=8×10″ (20×25cm)",
                        kisisel_alanlar=" | ".join((*KO.isim_alanlari(b1, b2), "Your message")), urun_acik="True"))
    rc, v = yaz(tam)
    t("K kur bilinen PASS: 78 ilan, OZET tutarli -> veri yazilir", rc == 0 and v.exists())
    for ad, kw in (("yarim dosya adi", dict(ad="ENVANTER_YARIM.csv")), ("OZET tam degil", dict(ozet=dict(tam=False, satir=78, ilan=78))),
                   ("OZET satir CSV'den fazla (kesik dosya)", dict(ozet=dict(tam=True, satir=16380, ilan=78))), ("bos", dict())):
        rc, v = yaz([] if ad == "bos" else tam, **kw)
        t(f"K kur bilinen FAIL: {ad} -> cikis 1, veri yazilmaz", rc == 1 and not v.exists())
    rc, v = yaz(tam[1:])
    t("K kur bilinen FAIL: bir ilan eksik (77) -> cikis 1", rc == 1 and not v.exists())


def t(ad, kosul, ek=""):
    SONUC.append((ad, "PASS" if kosul else "FAIL", "" if kosul else ek))


def main():
    K = kabul_listeleri()
    veri = json.loads(VERI.read_text(encoding="utf-8"))
    f = farklar(veri, K)
    t("A gercek veri: Etsy'deki her secenek hattin gercek kodundan geciyor", not f, "; ".join(f)[:900])
    t("B kabul listeleri bos degil", all(K[k] for k in ("format", "renk_kurali", "renk_eski", "olcu_eski", "olcu", "yd_format", "kart", "ciftler")))
    p = veri["aileler"]["poster"]
    uc = p["uclu"]
    print("BILGI poster uclu: siparis_v2 %d, eski yol %d, toplam %d; cift %d" % (sum(v2_olmali(F, C) for F, C, _ in uc), sum(not v2_olmali(F, C) for F, C, _ in uc),
                                                                              len(uc), len(p["cift_alanlar"])))
    for a in ("kupa", "yd"):
        if a not in veri["aileler"]:
            print(f"BILGI {a}: veride aktif ilan yok, DENETLENMEDI")
    def bozuk(ad, fn, beklenen, Kfn=None):
        v = copy.deepcopy(veri); fn(v["aileler"]["poster"]); K2 = copy.deepcopy(K) if Kfn else K
        if Kfn:
            Kfn(K2)
        ff = farklar(v, K2)
        t(f"C bilinen FAIL: {ad}", len(ff) > len(f) and any(beklenen in x for x in ff), "; ".join(ff)[:300])
    hic = lambda p: None
    bozuk("uclu Personalized Gold MB", lambda p: p["uclu"].append(["Personalized Gold", "Midnight Blue", "8×10″ (20×25cm)"]), "yml kapisi reddeder")
    bozuk("uclu personalized digital (kucuk harf)", lambda p: p["uclu"].append(["personalized digital", "Midnight Blue", "8×10″ (20×25cm)"]), "yml kapisi")
    bozuk("uclu Neon Pink", lambda p: p["uclu"].append(["Personalized Print", "Neon Pink", "8×10″ (20×25cm)"]), "eski yol secenegi yok")
    bozuk("uclu MB 30x40", lambda p: p["uclu"].append(["Personalized Print", "Midnight Blue", "30×40″ (76×102cm)"]), "olcu tablosunda yok")
    bozuk("ozellik adi Material", lambda p: p["ozellik_adlari"].append("Material"), "ozellik adi")
    bozuk("bos Format listesi", lambda p: p.__setitem__("Format", []), "Format bos")
    bozuk("bos cift_alanlar", lambda p: p.__setitem__("cift_alanlar", {}), "cift veride yok")
    bozuk("LEO_LEO Name under Leo", lambda p: p["cift_alanlar"].__setitem__("LEO_LEO", ["Name under Leo", "Your message"]), "LEO_LEO")
    bozuk("CANCER_LEO Left / Right", lambda p: p["cift_alanlar"].__setitem__("CANCER_LEO", ["Left name", "Right name", "Your message"]), "CANCER_LEO")
    bozuk("ARIES_LEO Name on the left", lambda p: p["cift_alanlar"].__setitem__("ARIES_LEO", ["Name on the left", "Name under Leo", "Your message"]), "ARIES_LEO")
    bozuk("hat: yml renk case'te MIDNIGHT_BLUE yok", hic, "yml kapisi reddeder", lambda K2: K2["renk_kurali"].pop("MIDNIGHT_BLUE", None))
    bozuk("hat: yml PW kurali hepsi", hic, "renk kurali PURE_WHITE", lambda K2: K2["renk_kurali"].__setitem__("PURE_WHITE", "hepsi"))
    bozuk("hat: yml case'te Personalized Digital yok", hic, "yml kapisi reddeder", lambda K2: K2["format"].discard("Personalized Digital"))
    bozuk("hat: siparis-giris olcu 5x7 yok", hic, "eski yol secenegi yok", lambda K2: K2["olcu_eski"].discard("5x7"))
    bozuk("kart: Etsy formati kartta yok", hic, "kartta yok", lambda K2: K2.__setitem__("kart", K2["kart"][1:]))
    v = copy.deepcopy(veri); v["aileler"].setdefault("kupa", {}).setdefault("kisisel_alanlar", []).append("Gift note")
    t("D bilinen FAIL kupa alani", any("kupa" in x for x in farklar(v, K)))
    t("E yml renk kurali ayristirma = karar (MB hepsi, PW baski)", K["renk_kurali"] == V2_KARAR, str(K["renk_kurali"]))
    kur_kapilari(K)
    for ad, s, e in SONUC:
        print(s, ad, e)
    gec = sum(1 for _, s, _ in SONUC if s == "PASS")
    print(f"SONUC: {gec}/{len(SONUC)} PASS")
    return 0 if gec == len(SONUC) else 1


if __name__ == "__main__":
    sys.exit(main())
