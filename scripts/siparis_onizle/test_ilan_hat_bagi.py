#!/usr/bin/env python3
"""Ilan-hat bagi testi (4 Ara 2026, Siparis-Hatti-Tamamlama E; KARARLAR_20261204_171). AG YOK (socket kapali; dosya okuma).
Kaynak: data/pod/etsy_varyasyon_adlari.json (envanter-oku mod=hat salt okuma ciktisindan, varyasyon_adlari_kur.py) + kart metni
(scripts/kart_standart/kartlar.py C1_SATIR, AST ile okunur). Hattin kabul listeleri KODDAN okunur:
  poster: siparis-yardimci.yml `case "$FMT"` satiri + kesit_olcum.FORMATLAR (Format), siparis_v2_girdi.RENKLER + siparis-giris.yml renk secenekleri
          (Color; siparis_v2 disi renk eski yol), kesit_olcum.olcu_oku + PX (Size), "Name under <Burc>" / "Left name" / "Right name" / "Your message" (siparis_v2_girdi alan okuma; cift basina
          kesit_olcum.isim_alanlari ile birebir), ham ozellik adlari (envanter-oku ESLE: Format, Color | Primary color, Size).
  kupa: scripts/prodigi/kisisel_siparis.py SORU_RE (kisisellestirme alan adi).
  yd: scripts/etsy/yd_yapi_kuru.py DIJITAL / BASKI (Format).
Etsy'deki deger hattin kabul etmedigi bir degerse FAIL (fark listesi); veride bos liste ya da eksik cift FAIL. Renk: siparis_v2
(MIDNIGHT_BLUE, PURE_WHITE yalniz baski) ya da siparis-giris eski yol renkleri kabul; eski yola dusen uclu sayisi BILGI olarak basilir. SINIR: Etsy panelinden SONRADAN yapilan degisikligi YAKALAMAZ (veri dosyasi
envanter-oku kosusu aninin fotografidir; yeni kosu + yeni veri gerekir). Bilinen FAIL: veri kopyasina eklenen bilinmeyen deger her kontrolde fark verir."""
import ast
import copy
import csv
import json
import re
import socket
import sys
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


def yml_renk_secenek(yol):
    m = re.search(r"renk:\s*\n(?:\s+\w+:.*\n)*?\s+options:\s*\[([^\]]+)\]", Path(yol).read_text(encoding="utf-8"))
    assert m, "siparis-giris renk secenekleri okunamadi"
    return {x.strip() for x in m.group(1).split(",")}


def kart_formatlari():
    """C1_SATIR'in format basliklari ("14 Sizes" haric; satir WA.BOYLAR icerdigi icin literal_eval degil, yalniz ilk ogeler)."""
    for n in ast.parse((KOK / "scripts" / "kart_standart" / "kartlar.py").read_text(encoding="utf-8")).body:
        if isinstance(n, ast.Assign) and any(isinstance(h, ast.Name) and h.id == "C1_SATIR" for h in n.targets):
            return [e.elts[0].value for e in n.value.elts if isinstance(e.elts[0], ast.Constant) and "Sizes" not in e.elts[0].value]
    raise AssertionError("kartlar.C1_SATIR yok")


def kabul_listeleri():
    yd = sabitler(KOK / "scripts" / "etsy" / "yd_yapi_kuru.py", "DIJITAL", "BASKI")
    return dict(
        format=yml_format_kabul(KOK / ".github" / "workflows" / "siparis-yardimci.yml") & set(KO.FORMATLAR),
        renk=set(G.RENKLER) | yml_renk_secenek(KOK / ".github" / "workflows" / "siparis-giris.yml"),
        renk_eski=yml_renk_secenek(KOK / ".github" / "workflows" / "siparis-giris.yml"),
        ciftler={r["cift"].strip().upper() for r in csv.DictReader(open(KOK / "data" / "pod" / "pod78_ids.csv", encoding="utf-8"))},
        olcu=set(KO.PX),
        kupa_soru=re.compile(sabitler(KOK / "scripts" / "prodigi" / "kisisel_siparis.py", "SORU_RE")["SORU_RE"], re.I),
        yd_format={yd["DIJITAL"], yd["BASKI"]},
        kart=kart_formatlari())


OZELLIK_ADLARI = {"Format", "Color", "Primary color", "Size"}      # scripts/etsy/hat_envanter_oku.py ESLE (Color: ad Color | Primary color, pid 200)
BASKI = {"Print", "Personalized Print"}


def poster_alan_okunur(ad):
    """siparis_v2_girdi alan okuma: "Name under <Burc>" (12 burctan), "Left name" / "Right name" (ayni burclu cift) ya da "Your message"."""
    if ad == "Your message" or ad in KO.LR_ALANLAR:
        return True
    return ad.startswith("Name under ") and ad[len("Name under "):].strip().upper() in BURCLAR


def yol(F, C, K):
    """(Format, Color) -> 'v2' | 'eski' | None (hicbir yol)."""
    r = C.strip().upper().replace(" ", "_")
    if r in G.RENKLER and F in K["format"] and not (r == "PURE_WHITE" and F not in BASKI):
        return "v2"
    if r in K["renk_eski"]:
        return "eski"
    return None


def farklar(veri, K):
    f = []
    A = veri["aileler"]
    p = A.get("poster")
    if not p:
        return ["poster ailesi veride yok"]
    for k in ("Format", "Color", "Size", "ozellik_adlari", "kisisel_alanlar", "uclu", "cift_alanlar"):
        if not p.get(k):
            f.append(f"poster {k} bos ya da yok")
    for x in p.get("Format") or []:
        if x not in K["format"]:
            f.append(f"poster Format hatta yok: {x!r}")
    for x in K["kart"]:
        if x not in (p.get("Format") or []):
            f.append(f"kart Format Etsy'de yok: {x!r}")
    for x in p.get("Color") or []:
        if x.strip().upper().replace(" ", "_") not in K["renk"]:
            f.append(f"poster Color hatta yok: {x!r}")
    for x in p.get("Size") or []:
        if KO.olcu_oku(x) not in K["olcu"]:
            f.append(f"poster Size okunamiyor: {x!r}")
    for x in p.get("ozellik_adlari") or []:
        if x not in OZELLIK_ADLARI:
            f.append(f"poster ozellik adi hatta yok: {x!r}")
    for x in p.get("kisisel_alanlar") or []:
        if not poster_alan_okunur(x):
            f.append(f"poster kisisellestirme alani siparis_v2'de okunmuyor: {x!r}")
    for F, C, S in p.get("uclu") or []:
        if yol(F, C, K) is None:
            f.append(f"poster uclu hicbir yolda yok: {(F, C, S)!r}")
    ca = p.get("cift_alanlar") or {}
    for c in sorted(K["ciftler"] - set(ca)):
        f.append(f"cift veride yok: {c}")
    for c, al in sorted(ca.items()):
        b1, b2 = sorted(c.split("_"))
        bek = {*KO.isim_alanlari(b1, b2), "Your message"}
        if set(al) != bek:
            f.append(f"{c} alan adlari {sorted(al)} != hattin okudugu {sorted(bek)}")
    for x in (A.get("kupa") or {}).get("kisisel_alanlar") or []:
        if not K["kupa_soru"].match(x):
            f.append(f"kupa kisisellestirme alani okunmuyor: {x!r}")
    for x in (A.get("yd") or {}).get("Format") or []:
        if x not in K["yd_format"]:
            f.append(f"yd Format SKU cozucusunde yok: {x!r}")
    return f


SONUC = []


def t(ad, kosul, ek=""):
    SONUC.append((ad, "PASS" if kosul else "FAIL", "" if kosul else ek))


def main():
    K = kabul_listeleri()
    veri = json.loads(VERI.read_text(encoding="utf-8"))
    f = farklar(veri, K)
    t("A gercek veri: hattin kabul etmedigi Etsy degeri yok", not f, "; ".join(f)[:900])
    t("B kabul listeleri bos degil", all(K[k] for k in ("format", "renk", "olcu", "yd_format", "kart", "ciftler")),
      str({k: len(K[k]) for k in K if k != "kupa_soru"}))
    uc = veri["aileler"]["poster"]["uclu"]
    print("BILGI poster uclu: v2 %d, eski yol %d, toplam %d" % (sum(yol(F, C, K) == "v2" for F, C, _ in uc), sum(yol(F, C, K) == "eski" for F, C, _ in uc), len(uc)))
    def bozuk(ad, fn, beklenen):
        v = copy.deepcopy(veri); fn(v["aileler"]["poster"]); ff = farklar(v, K)
        t(f"C bilinen FAIL: {ad}", len(ff) > len(f) and any(beklenen in x for x in ff), "; ".join(ff)[:300])
    bozuk("Format Personalized Gold", lambda p: p["Format"].append("Personalized Gold"), "Format hatta yok")
    bozuk("Format kucuk harf", lambda p: p["Format"].append("personalized digital"), "Format hatta yok")
    bozuk("Color Neon Pink", lambda p: p["Color"].append("Neon Pink"), "Color hatta yok")
    bozuk("Size 30x40", lambda p: p["Size"].append("30×40″ (76×102cm)"), "Size okunamiyor")
    bozuk("alan Name on the left", lambda p: p["kisisel_alanlar"].append("Name on the left"), "okunmuyor")
    bozuk("ozellik adi Material", lambda p: p["ozellik_adlari"].append("Material"), "ozellik adi")
    bozuk("bos Format listesi", lambda p: p.__setitem__("Format", []), "Format bos")
    bozuk("bos cift_alanlar", lambda p: p.__setitem__("cift_alanlar", {}), "cift veride yok")
    bozuk("LEO_LEO Name under Leo", lambda p: p["cift_alanlar"].__setitem__("LEO_LEO", ["Name under Leo", "Your message"]), "LEO_LEO alan adlari")
    bozuk("CANCER_LEO Left / Right", lambda p: p["cift_alanlar"].__setitem__("CANCER_LEO", ["Left name", "Right name", "Your message"]), "CANCER_LEO alan adlari")
    bozuk("uclu Neon Pink", lambda p: p["uclu"].append(["Print", "Neon Pink", "8×10″ (20×25cm)"]), "hicbir yolda")
    v = copy.deepcopy(veri); v["aileler"]["poster"]["Format"] = [x for x in v["aileler"]["poster"]["Format"] if x != K["kart"][0]]
    t("D bilinen FAIL kart formati Etsy'de yok", any("kart Format" in x for x in farklar(v, K)))
    v = copy.deepcopy(veri); v["aileler"].setdefault("kupa", {}).setdefault("kisisel_alanlar", []).append("Gift note")
    t("E bilinen FAIL kupa alani", any("kupa" in x for x in farklar(v, K)))
    t("F yml case ayristirma", yml_format_kabul(KOK / ".github" / "workflows" / "siparis-yardimci.yml") >= {"Print", "Digital File"})
    t("G yol: PW dijital siparis_v2 degil, PW Print v2, MB Personalized Digital v2",
      yol("Personalized Digital", "Pure White", K) != "v2" and yol("Print", "Pure White", K) == "v2" and yol("Personalized Digital", "Midnight Blue", K) == "v2")
    for ad, s, e in SONUC:
        print(s, ad, e)
    gec = sum(1 for _, s, _ in SONUC if s == "PASS")
    print(f"SONUC: {gec}/{len(SONUC)} PASS")
    return 0 if gec == len(SONUC) else 1


if __name__ == "__main__":
    sys.exit(main())
