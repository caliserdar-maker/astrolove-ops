#!/usr/bin/env python3
"""Printify POSTER 16x24 SALT OKUMA OLCUMU (Serdar 4 Ara 2026 "basla", Merkez onerisi A; KARARLAR_20261204_160: Almanya, Personalized
Print, Pure White, 16x24 in siparisinin tedarikcisi Printify). Yalniz standart kutuphane; istek altyapisi kolye_katalog.py'den (YALNIZ GET,
YALNIZ PY_IZIN /catalog uclari, tam eslesme, 30x takip yok, 401/403 DUR, 429 en cok 4 deneme). Urun, taslak, siparis, yukleme, mockup YOK.
Etsy'ye dokunmaz. Siparis verisi / musteri verisi YOK.

Kullanim:
  poster_olcum.py oku <ham>      env PRINTIFY_API_KEY (zorunlu; yok / bos / icte bosluk -> DUR). Ham yanitlar (anahtar maskeli).
  poster_olcum.py rapor <cikti>  AG YOK; <cikti>/ham'dan POSTER_OLCUM.csv, POSTER_KARGO_DE.csv, POSTER_OLCUM.md + log ozeti.
Aday: blueprint BASLIGINDA poster / art print / giclee / fine art / paper print; cerceve, tuval, aski, miknatis vb. DISLA (cerceveli urun
bu siparisin konusu degil). Aday > AZAMI_ADAY ya da istek tahmini > AZAMI_TAHMIN ise aga devam etmeden DUR.
Hedef boy 16x24 in (dikey ya da yatay); yoksa ayni blueprint + saglayicida 2:3 oranli, alani 16x24'e en yakin boy ("en yakin 2:3").
Placeholder px API'den; dpi ve tasma API'de YOK -> px / inc ile hesaplanir ("hesap"); kaynak sutununda yazilir.
DE kargo: v1 shipping profillerinden, profilin variant_ids listesinde hedef varyant VE countries'de DE olan; yoksa REST_OF_THE_WORLD (not)."""
import csv
import html
import json
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kolye_katalog as K  # noqa: E402  (istek / maskeleme / yaz / log ortak; izin listesi orada kilitli)

AZAMI_ADAY = 60
AZAMI_TAHMIN = 600
SAGLAYICI_BASI = 3          # variants + shipping v1 + print_providers/{id} (tekil)
HEDEF_IN = (16.0, 24.0)
REF_PX = (4800, 7200)       # mevcut hat baski dosyasi: scripts/siparis_onizle/halka_yama/olcu.py:18 ('16x24': (4800, 7200))
ULKE = "DE"
YOK = "API vermedi"
ADAY_RX = re.compile(r"\bposters?\b|\bart\s+prints?\b|\bgicl[eé]e\b|\bfine\s+art\b|\bpaper\s+prints?\b", re.I)
DISLA_RX = re.compile(r"fram|canvas|hanger|magnet|sticker|wood|metal|acrylic|alumin|tapestr|flag|banner|calendar|card|puzzle|"
                      r"blanket|pillow|towel|mug|shirt|bag|case|ornament|tile|glass|slate|plaque|panel", re.I)
BOY_RX = re.compile(r"(\d+(?:[.,]\d+)?)\s*(?:[\"″”']|''|in(?:ch(?:es)?)?\b)?\s*[x×X]\s*(\d+(?:[.,]\d+)?)\s*(cm|mm|[\"″”']|''|in(?:ch(?:es)?)?\b)?")
KAGIT_RX = re.compile(r"matte?|glossy|gloss|satin|semi[- ]?gloss|lustre|luster|silk|fine art|archival|museum|cotton|acid[- ]free|"
                      r"\b\d{2,3}\s*(?:gsm|g/m2|g/m²|g)\b|\b\d{2,3}\s*lb\b|\bwhite\b|bright|natural|cream|enhanced|premium|giclee|giclée|"
                      r"pigment|hahn|canson|epson|photo rag|baryta", re.I)


def adaylar(bps):
    a, d = {}, {}
    for b in K.liste(bps):
        t = str(b.get("title") or "")
        if isinstance(b.get("id"), int) and ADAY_RX.search(t):
            (d if DISLA_RX.search(t) else a)[b["id"]] = {"baslik": t}
    return a, d


def oku(ham):
    anahtar = K.anahtar_al()
    ham.mkdir(parents=True, exist_ok=True)
    K.AZAMI_TAHMIN = AZAMI_TAHMIN          # kolye_katalog.istek sert ust siniri (tekrarlar dahil)
    t0 = time.time()
    try:
        return _oku(ham, anahtar, t0)
    finally:
        K.yaz(ham / "_istekler.json", {"istekler": K.ISTEKLER, "http_gonderim": K.GONDERIM[0]})
        K.log(f"ISTEK toplam {len(K.ISTEKLER)} (yalniz GET) | HTTP gonderim {K.GONDERIM[0]} (tekrarlar dahil) | sure {int(time.time() - t0)}s")


def _oku(ham, anahtar, t0):
    k, bps = K.get("/v1/catalog/blueprints.json", anahtar)
    K.yaz(ham / "blueprints.json", bps)
    if k != 200 or not isinstance(bps, list):
        raise SystemExit(f"DUR: blueprint listesi okunamadi (HTTP {k})")
    a, d = adaylar(bps)
    K.yaz(ham / "_adaylar.json", {"aday": {str(i): v for i, v in sorted(a.items())}, "dislanan": {str(i): v for i, v in sorted(d.items())}})
    K.log(f"ADAY {len(a)} | DISLANAN {len(d)} | katalog {len(K.liste(bps))} blueprint")
    K.log("ADAY " + json.dumps({str(i): v["baslik"] for i, v in sorted(a.items())}, ensure_ascii=False))
    if not a:
        raise SystemExit("DUR: poster adayi yok")
    if len(a) > AZAMI_ADAY:
        raise SystemExit(f"DUR: aday {len(a)} > {AZAMI_ADAY}; aga devam edilmedi, liste ham/_adaylar.json")
    ciftler = []
    for i, bid in enumerate(sorted(a), 1):
        _, bp = K.get(f"/v1/catalog/blueprints/{bid}.json", anahtar)
        K.yaz(ham / f"bp_{bid}.json", bp)
        _, pps = K.get(f"/v1/catalog/blueprints/{bid}/print_providers.json", anahtar)
        K.yaz(ham / f"bp_{bid}_print_providers.json", pps)
        ciftler += [(bid, p["id"]) for p in K.liste(pps) if isinstance(p.get("id"), int)]
        K.log(f"[aday {i}/{len(a)} %{100 * i // len(a)}] {bid} | saglayici {len(K.liste(pps))} | gecen {int(time.time() - t0)}s")
    tahmin = K.GONDERIM[0] + SAGLAYICI_BASI * len(ciftler)
    K.log(f"TAHMIN istek: {K.GONDERIM[0]} gonderildi + {SAGLAYICI_BASI} x {len(ciftler)} (aday x saglayici) = {tahmin} (sinir {AZAMI_TAHMIN})")
    K.yaz(ham / "_tahmin.json", {"yapilan": K.GONDERIM[0], "cift": len(ciftler), "tahmin": tahmin})
    if tahmin > AZAMI_TAHMIN:
        raise SystemExit(f"DUR: istek tahmini {tahmin} > {AZAMI_TAHMIN}; aga devam edilmedi")
    pp_okundu = set()
    for n, (bid, pid) in enumerate(ciftler, 1):
        _, v = K.get(f"/v1/catalog/blueprints/{bid}/print_providers/{pid}/variants.json", anahtar, {"show-out-of-stock": 1})
        K.yaz(ham / f"bp_{bid}_pp_{pid}_variants.json", v)
        _, s1 = K.get(f"/v1/catalog/blueprints/{bid}/print_providers/{pid}/shipping.json", anahtar)
        K.yaz(ham / f"bp_{bid}_pp_{pid}_shipping_v1.json", s1)
        if pid not in pp_okundu:
            pp_okundu.add(pid)
            _, info = K.get(f"/v1/catalog/print_providers/{pid}.json", anahtar)
            K.yaz(ham / f"pp_{pid}.json", info)
        if n % 5 == 0 or n == len(ciftler):
            g = time.time() - t0
            kalan = g / n * (len(ciftler) - n)
            K.log(f"[cift {n}/{len(ciftler)} %{100 * n // len(ciftler)}] istek {len(K.ISTEKLER)} | gecen {int(g)}s | kalan ~{int(kalan)}s")
    return 0


# -------------------------------------------------------------------------------------------------------------- rapor
def duz(h):
    t = re.sub(r"<br\s*/?>|</p>|</li>", "\n", str(h or ""), flags=re.I)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", t))).strip()


def boy_in(metin):
    """Varyant baslik / size metninden (en, boy) inc; birim cm / mm ise cevrilir. Bulunamazsa None."""
    m = BOY_RX.search(str(metin or ""))
    if not m:
        return None
    a, b = float(m.group(1).replace(",", ".")), float(m.group(2).replace(",", "."))
    birim = (m.group(3) or "").lower()
    if birim == "cm":
        a, b = a / 2.54, b / 2.54
    elif birim == "mm":
        a, b = a / 25.4, b / 25.4
    return (a, b) if a > 0 and b > 0 else None


def oran23(wh):
    return abs(max(wh) / min(wh) - 1.5) <= 0.02


def hedef16x24(wh):
    return wh is not None and sorted(round(x, 1) for x in wh) == [16.0, 24.0]


def de_kargo(s1, vid):
    prof = K.liste(K.sozluk(s1).get("profiles"))
    vprof = [p for p in prof if vid in (p.get("variant_ids") or [])] or prof
    pr = [p for p in vprof if ULKE in (p.get("countries") or [])]
    notu = "" if pr else ("REST_OF_THE_WORLD" if any("REST_OF_THE_WORLD" in (p.get("countries") or []) for p in vprof) else "DE profilde yok")
    if not pr:
        pr = [p for p in vprof if "REST_OF_THE_WORLD" in (p.get("countries") or [])]
    if not prof:
        notu = "profil yok"
    if prof and not [p for p in prof if vid in (p.get("variant_ids") or [])]:
        notu = (notu + "; " if notu else "") + "varyant profilde yok (tum profiller)"
    def c(k):
        degerler = {K.sozluk(p.get(k)).get("cost") for p in pr}
        return "-".join(f"{x / 100:g}" for x in sorted(x for x in degerler if isinstance(x, int))) or YOK
    para = ",".join(sorted({str(K.sozluk(p.get("first_item")).get("currency")) for p in pr if K.sozluk(p.get("first_item")).get("currency")}))
    ht = K.sozluk(K.sozluk(s1).get("handling_time"))
    return {"de_ilk": c("first_item"), "de_ek": c("additional_items"), "de_para": para or YOK,
            "hazirlik": f"{ht.get('value')} {ht.get('unit')}" if ht else YOK, "de_not": notu}


def kagit_ipucu(bp):
    t = " ".join([str(bp.get("title") or ""), duz(bp.get("description"))])
    return ", ".join(sorted({m.group(0).lower() for m in KAGIT_RX.finditer(t)})) or "yok"


def satir_kur(bid, bp, pid, ptitle, yer, v, wh, sec, s1):
    o = K.sozluk(v.get("options"))
    ph = K.liste(v.get("placeholders"))
    on = next((p for p in ph if str(p.get("position")) == "front"), ph[0] if ph else {})
    w, h = on.get("width"), on.get("height")
    r = {"blueprint_id": bid, "blueprint": bp.get("title") or YOK, "marka": bp.get("brand") or YOK, "model": bp.get("model") or YOK,
         "kagit_ipucu": kagit_ipucu(bp), "saglayici_id": pid, "saglayici": ptitle or YOK, "konum": yer, "secim": sec,
         "varyant_id": v.get("id"), "varyant": v.get("title") or YOK, "boy_metin": o.get("size") or YOK,
         "boy_in": f"{wh[0]:g}x{wh[1]:g}" if wh else YOK, "stok": v.get("is_available") if v.get("is_available") is not None else YOK,
         "placeholder_tum": "; ".join(f"{p.get('position')}={p.get('width')}x{p.get('height')}" for p in ph) or YOK,
         "konum_ph": on.get("position") or YOK, "ph_w": w if isinstance(w, int) else YOK, "ph_h": h if isinstance(h, int) else YOK,
         "ph_ek_alan": ",".join(sorted(k for k in on if k not in ("position", "width", "height"))) or "yok",
         "varyant_ek_alan": ",".join(sorted(k for k in v if k not in ("id", "title", "options", "placeholders", "is_available"))) or "yok"}
    if isinstance(w, int) and isinstance(h, int) and w > 0 and h > 0 and wh:
        dik = (w <= h) == (wh[0] <= wh[1])
        kisa_in, uzun_in = sorted(wh)
        kisa_px, uzun_px = sorted((w, h))
        r.update({"ph_oran": f"{w / h:.4f}", "ref_oran": f"{REF_PX[0] / REF_PX[1]:.4f}",
                  "oran_fark_yuzde": f"{100 * ((w / h) / (REF_PX[0] / REF_PX[1]) - 1):+.2f}" if w <= h else "yatay ph",
                  "olcek_w": f"{w / REF_PX[0]:.4f}" if w <= h else YOK, "olcek_h": f"{h / REF_PX[1]:.4f}" if w <= h else YOK,
                  "dpi_hesap": f"{kisa_px / kisa_in:.1f}x{uzun_px / uzun_in:.1f}",
                  "tasma_px_300_hesap": f"{kisa_px - round(300 * kisa_in)}x{uzun_px - round(300 * uzun_in)}",
                  "yon_uyumu": "evet" if dik else "hayir"})
    else:
        r.update({"ph_oran": YOK, "ref_oran": f"{REF_PX[0] / REF_PX[1]:.4f}", "oran_fark_yuzde": YOK, "olcek_w": YOK, "olcek_h": YOK,
                  "dpi_hesap": YOK, "tasma_px_300_hesap": YOK, "yon_uyumu": YOK})
    r.update(de_kargo(s1, v.get("id")))
    return r


def rapor(cikti):  # noqa: C901
    ham = cikti / "ham"
    a = K.sozluk(K.jy(ham, "_adaylar.json")).get("aday") or {}
    ist_j = K.sozluk(K.jy(ham, "_istekler.json"))
    satir, yok_satir = [], []
    for bid in sorted(a, key=int):
        bp = K.sozluk(K.jy(ham, f"bp_{bid}.json"))
        if not bp.get("title"):
            bp = dict(bp, title=a[bid].get("baslik"))
        for p in K.liste(K.jy(ham, f"bp_{bid}_print_providers.json")):
            pid = p.get("id")
            info = K.sozluk(K.jy(ham, f"pp_{pid}.json"))
            konum = K.sozluk(info.get("location"))
            yer = ", ".join(str(konum.get(k)) for k in ("country", "region", "city") if konum.get(k)) or YOK
            vs = K.liste(K.sozluk(K.jy(ham, f"bp_{bid}_pp_{pid}_variants.json")).get("variants"))
            s1 = K.jy(ham, f"bp_{bid}_pp_{pid}_shipping_v1.json")
            bv = [(v, boy_in(K.sozluk(v.get("options")).get("size")) or boy_in(v.get("title"))) for v in vs]
            hedef = [(v, wh) for v, wh in bv if hedef16x24(wh)]
            sec = "16x24"
            if not hedef:
                iki3 = [(v, wh) for v, wh in bv if wh and oran23(wh)]
                if iki3:
                    enyakin = min(abs(wh[0] * wh[1] - 384) for _, wh in iki3)
                    hedef = [(v, wh) for v, wh in iki3 if abs(wh[0] * wh[1] - 384) == enyakin]
                    sec = "en yakin 2:3"
            if not hedef:
                yok_satir.append({"blueprint_id": bid, "blueprint": bp.get("title"), "saglayici_id": pid, "saglayici": p.get("title"),
                                  "konum": yer, "varyant_sayisi": len(vs), "neden": "16x24 ve 2:3 boy yok" if vs else "varyant yok"})
                continue
            for v, wh in hedef:
                satir.append(satir_kur(bid, bp, pid, p.get("title"), yer, v, wh, sec, s1))
    SA = ["blueprint_id", "blueprint", "marka", "model", "kagit_ipucu", "saglayici_id", "saglayici", "konum", "secim", "varyant_id", "varyant",
          "boy_metin", "boy_in", "stok", "konum_ph", "ph_w", "ph_h", "placeholder_tum", "ph_ek_alan", "varyant_ek_alan", "ph_oran", "ref_oran",
          "oran_fark_yuzde", "olcek_w", "olcek_h", "dpi_hesap", "tasma_px_300_hesap", "yon_uyumu", "de_ilk", "de_ek", "de_para", "hazirlik", "de_not"]
    YA = ["blueprint_id", "blueprint", "saglayici_id", "saglayici", "konum", "varyant_sayisi", "neden"]
    for ad, al, v in (("POSTER_OLCUM.csv", SA, satir), ("POSTER_YOK.csv", YA, yok_satir)):
        with open(cikti / ad, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=al)
            w.writeheader()
            w.writerows(v)
    L = ["# Printify poster 16x24 olcumu (salt okuma)", "",
         f"Kaynak: Printify katalog API (yalniz GET). Istek {len(ist_j.get('istekler') or [])} (HTTP gonderim {ist_j.get('http_gonderim', YOK)}). "
         f"Aday blueprint {len(a)}. Referans dosya {REF_PX[0]}x{REF_PX[1]} px (olcu.py:18).",
         "ph = placeholder (API). dpi_hesap ve tasma_px_300_hesap API alani DEGIL: px / inc ve px - 300 x inc hesabi. DE kargo v1 profil (sent/100).",
         "", "| bp | blueprint | pp | saglayici | konum | secim | varyant | boy | ph px | oran fark % | olcek | dpi (hesap) | DE ilk/ek | not |",
         "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in satir:
        L.append(f"| {r['blueprint_id']} | {r['blueprint']} | {r['saglayici_id']} | {r['saglayici']} | {r['konum']} | {r['secim']} | "
                 f"{r['varyant_id']} | {r['boy_in']} | {r['ph_w']}x{r['ph_h']} | {r['oran_fark_yuzde']} | {r['olcek_w']}/{r['olcek_h']} | "
                 f"{r['dpi_hesap']} | {r['de_ilk']}/{r['de_ek']} {r['de_para']} | {r['de_not']} |")
    L += ["", f"Boy bulunamayan cift: {len(yok_satir)} (POSTER_YOK.csv)."]
    (cikti / "POSTER_OLCUM.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    K.log(f"OZET poster | istek {len(ist_j.get('istekler') or [])} | aday {len(a)} | satir {len(satir)} | boy yok {len(yok_satir)}")
    for r in satir:
        K.log(f"OZET poster | {r['blueprint_id']} | {r['saglayici_id']} {r['saglayici']} ({r['konum']}) | {r['secim']} {r['boy_in']} | "
              f"ph {r['ph_w']}x{r['ph_h']} | DE {r['de_ilk']}/{r['de_ek']} {r['de_para']} {r['de_not']}")
    return 0 if satir else 1


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] not in ("oku", "rapor"):
        sys.exit(__doc__)
    sys.exit(oku(Path(sys.argv[2])) if sys.argv[1] == "oku" else rapor(Path(sys.argv[2])))
