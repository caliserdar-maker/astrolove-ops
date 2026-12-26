#!/usr/bin/env python3
"""PM ek tarama (Merkez 19 Ara, PM Asama 1 c maddesi): poster ilanlarindaki 14 boyun Printify agindaki karsiliklari. YALNIZ GET.
Urun / taslak / siparis / yukleme / publish YOK. Istek altyapisi kolye_katalog.py (YALNIZ GET, tam eslesme izin listesi, 401/403 DUR).

Ne yapar:
  1) /v1/catalog/blueprints.json -> kagit poster/baski benzeri blueprint'ler (cerceve, kanvas, kart vb. haric; 282 ve 1033 zorunlu).
  2) 413 ve 226 numarali basicilar: /v1/catalog/print_providers/<id>.json (ad, konum, blueprint listesi); poster benzeri olanlar adaya eklenir.
  3) Her aday blueprint: basicilar + varyantlar; varyant basligindan boy cikarilir (inc ya da cm; A4/A3/A2).
  4) 5x7 ve 24x30 eslesen (blueprint, basici) icin /v1 shipping.json: ulke listesi ve ilk urun kargo ucreti; basici konumu.
Maliyet (urun fiyati) katalog API'sinde YOK; yalniz taslak urunle okunabilir (bu betik yapmaz).

Kullanim: pm_boy_tara.py <cikti>   env PRINTIFY_API_KEY. Cikti: BOY_TARAMA.csv, HEDEF_5x7_24x30.csv, BASICI_413_226.json, RAPOR.md, _istekler.json"""
import csv
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kolye_katalog as K  # noqa: E402

K.UA = "AstroLoveArt-boy-tarama"
K.PY_IZIN = [
    r"/v1/catalog/blueprints\.json",
    r"/v1/catalog/blueprints/\d+/print_providers\.json",
    r"/v1/catalog/blueprints/\d+/print_providers/\d+/(variants|shipping)\.json",
    r"/v1/catalog/print_providers/\d+\.json",
]
K.AZAMI_TAHMIN = 450
ADAY_RX = re.compile(r"poster|fine art|art print|giclee|giclée|photo ?paper|photopaper|paper print|matte print|glossy print|archival", re.I)
HARIC_RX = re.compile(r"frame|canvas|sticker|wrapping|postcard|greeting|card|calendar|puzzle|notebook|journal|mug|shirt|tee|hoodie|"
                      r"pillow|blanket|towel|bag|case|magnet|acrylic|metal|wood|tapestry|banner|flag|mat\b|mouse|coaster|ornament|"
                      r"tile|clock|book|planner|label|tattoo|decal|window|wallpaper|backdrop", re.I)
ZORUNLU = [282, 1033]
BASICI = [413, 226]
HEDEF = {"5x7": (5.0, 7.0), "24x30": (24.0, 30.0)}
ILAN_BOY = {"5x7": (5, 7), "8x10": (8, 10), "11x14": (11, 14), "12x16": (12, 16), "12x18": (12, 18), "16x20": (16, 20),
            "16x24": (16, 24), "18x24": (18, 24), "20x30": (20, 30), "24x30": (24, 30), "24x36": (24, 36),
            "A4": (8.27, 11.69), "A3": (11.69, 16.54), "A2": (16.54, 23.39)}
AZAMI_ADAY = 45
INC = re.compile(r'(\d+(?:\.\d+)?)\s*(?:″|"|”|in\b|inch(?:es)?)?\s*[x×X]\s*(\d+(?:\.\d+)?)\s*(″|"|”|in\b|inch(?:es)?|cm\b)?', re.I)
A_RX = re.compile(r"\bA([2-4])\b")


def L(x):
    return K.liste(x)


def D(x):
    return K.sozluk(x)


def boy(baslik):
    """Varyant basligi -> ilandaki boy kodu (yon fark etmez) ya da ''. cm ise inc'e cevrilir; A boylari adla ya da olcuyle."""
    t = str(baslik or "")
    m = A_RX.search(t)
    if m:
        return f"A{m.group(1)}"
    m = INC.search(t)
    if not m:
        return ""
    a, b = float(m.group(1)), float(m.group(2))
    if (m.group(3) or "").lower().startswith("cm"):
        a, b = a / 2.54, b / 2.54
    a, b = sorted((a, b))
    for kod, (x, y) in ILAN_BOY.items():
        if abs(a - x) <= 0.15 and abs(b - y) <= 0.15:
            return kod
    return f"diger {a:g}x{b:g}"


def main():
    cikti = Path(sys.argv[1])
    cikti.mkdir(parents=True, exist_ok=True)
    anahtar = K.anahtar_al()
    k, bps = K.get("/v1/catalog/blueprints.json", anahtar)
    if k != 200 or not isinstance(bps, list):
        raise SystemExit(f"DUR: blueprint listesi HTTP {k}")
    ad = {int(b["id"]): str(b.get("title", "")) for b in L(bps) if isinstance(b.get("id"), int)}
    aday = [i for i, t in ad.items() if ADAY_RX.search(t) and not HARIC_RX.search(t)]
    basici_bilgi = {}
    for pid in BASICI:
        k, p = K.get(f"/v1/catalog/print_providers/{pid}.json", anahtar)
        p = D(p)
        bl = [int(b["id"]) for b in L(p.get("blueprints")) if isinstance(b.get("id"), int)]
        basici_bilgi[pid] = {"http": k, "ad": p.get("title"), "konum": D(p.get("location")).get("country"),
                             "sehir": D(p.get("location")).get("city"), "blueprint_sayisi": len(bl),
                             "poster_benzeri": [(i, ad.get(i, "")) for i in bl if ADAY_RX.search(ad.get(i, "")) and not HARIC_RX.search(ad.get(i, ""))]}
        aday += [i for i, _ in basici_bilgi[pid]["poster_benzeri"]]
    aday = ZORUNLU + sorted(set(aday) - set(ZORUNLU))
    if len(aday) > AZAMI_ADAY:
        K.log(f"UYARI aday {len(aday)} > {AZAMI_ADAY}; ilk {AZAMI_ADAY} taranir")
        aday = aday[:AZAMI_ADAY]
    satir, hedef, konum = [], [], {}
    for bid in aday:
        k, pps = K.get(f"/v1/catalog/blueprints/{bid}/print_providers.json", anahtar)
        for pp in L(pps):
            pid = pp.get("id")
            if not isinstance(pid, int):
                continue
            k, v = K.get(f"/v1/catalog/blueprints/{bid}/print_providers/{pid}/variants.json", anahtar)
            vs = L(D(v).get("variants"))
            eslesen = {}
            for x in vs:
                b = boy(x.get("title"))
                satir.append([bid, ad.get(bid, ""), pid, pp.get("title", ""), x.get("id"), x.get("title", ""), b])
                if b in HEDEF:
                    eslesen.setdefault(b, []).append(x)
            if not eslesen:
                continue
            if pid not in konum:
                _, pi = K.get(f"/v1/catalog/print_providers/{pid}.json", anahtar)
                konum[pid] = D(D(pi).get("location")).get("country") or ""
            k, s = K.get(f"/v1/catalog/blueprints/{bid}/print_providers/{pid}/shipping.json", anahtar)
            prof = L(D(s).get("profiles"))
            for b, xs in eslesen.items():
                for x in xs:
                    pr = [p_ for p_ in prof if x.get("id") in (p_.get("variant_ids") or [])]
                    ulke = sorted({c for p_ in pr for c in (p_.get("countries") or [])})
                    ucret = sorted({(D(p_.get("first_item")).get("cost"), D(p_.get("first_item")).get("currency"),
                                     ",".join((p_.get("countries") or [])[:6])) for p_ in pr}, key=str)
                    hedef.append([b, bid, ad.get(bid, ""), pid, pp.get("title", ""), konum[pid], x.get("id"), x.get("title", ""),
                                  len(ulke), "US" in ulke, "TR" in ulke or "REST_OF_THE_WORLD" in ulke, " | ".join(ulke[:40]),
                                  " ; ".join(f"{c}/100 {cur} [{u}]" for c, cur, u in ucret)])
    with open(cikti / "BOY_TARAMA.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["blueprint", "bp_baslik", "basici_id", "basici", "varyant_id", "varyant", "ilan_boyu"])
        w.writerows(satir)
    with open(cikti / "HEDEF_5x7_24x30.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["boy", "blueprint", "bp_baslik", "basici_id", "basici", "basici_ulke", "varyant_id", "varyant", "ulke_sayisi",
                    "US", "TR_ya_da_dunya", "ulkeler(ilk40)", "ilk_urun_kargo"])
        w.writerows(hedef)
    (cikti / "BASICI_413_226.json").write_text(json.dumps(basici_bilgi, indent=1, ensure_ascii=False), encoding="utf-8")
    # ilan boylari x (blueprint, basici) ozeti
    ozet = {}
    for bid, bt, pid, pt, _, _, b in satir:
        if b in ILAN_BOY:
            ozet.setdefault(b, set()).add(f"{bid} {bt} / {pid} {pt}")
    md = ["# PM boy taramasi (yalniz GET)", "", f"- Taranan aday blueprint: {len(aday)}: " + ", ".join(f"{i} {ad.get(i, '')}" for i in aday),
          f"- Varyant satiri: {len(satir)}; HTTP gonderimi {K.GONDERIM[0]}", "", "## Basici 413 ve 226"]
    for pid, b in basici_bilgi.items():
        md.append(f"- {pid}: {b['ad']} ({b['sehir']}, {b['konum']}), blueprint {b['blueprint_sayisi']}, poster benzeri: {b['poster_benzeri']}")
    md += ["", "## Ilan boyu -> Printify'da (blueprint / basici)"]
    for b in ILAN_BOY:
        yer = sorted(ozet.get(b, set()))
        md.append(f"- **{b}**: {len(yer)} -> " + ("; ".join(yer) if yer else "YOK"))
    md += ["", "## 5x7 ve 24x30 eslesmeleri (kargo)"] + [f"- {h[0]} | bp {h[1]} {h[2]} | {h[3]} {h[4]} ({h[5]}) | varyant {h[6]} {h[7]} | "
                                                       f"ulke {h[8]} US={h[9]} dunya/TR={h[10]} | {h[12]}" for h in hedef]
    md.append("\nMaliyet: katalog API'si urun fiyatini vermez (yalniz taslak urunle okunur).")
    (cikti / "RAPOR.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    (cikti / "_istekler.json").write_text(json.dumps(K.ISTEKLER, indent=1), encoding="utf-8")
    K.log("\n".join(md))


if __name__ == "__main__":
    main()
