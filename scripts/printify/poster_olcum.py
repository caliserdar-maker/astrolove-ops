#!/usr/bin/env python3
"""Printify POSTER 16x24 SALT OKUMA OLCUMU (Serdar 4 Ara 2026 "basla", Merkez onerisi A; KARARLAR_20261204_160: Almanya, Personalized
Print, Pure White, 16x24 in siparisinin tedarikcisi Printify). Yalniz standart kutuphane; istek altyapisi kolye_katalog.py'den (YALNIZ GET,
YALNIZ PY_IZIN /catalog uclari, tam eslesme, 30x takip yok, 401/403 DUR, 429 en cok 4 deneme). Urun, taslak, siparis, yukleme, mockup YOK.
Etsy'ye dokunmaz. Siparis verisi / musteri verisi YOK.

Kullanim:
  poster_olcum.py oku <ham>      env PRINTIFY_API_KEY (zorunlu; yok / bos / icte bosluk -> DUR). Ham yanitlar (anahtar maskeli).
  poster_olcum.py rapor <cikti>  AG YOK; <cikti>/ham'dan POSTER_OLCUM.csv, POSTER_YOK.csv, POSTER_OLCUM.md + log ozeti.
                                 Cikis: 0 tam; 3 API hatasi / yarim okuma var (tablo yine yazilir, MD'de sayisi); 1 satir yok.
Aday: blueprint BASLIGINDA poster / art print / giclee / fine art / paper print / matte print / photo print / art paper; cerceve, tuval, aski,
miknatis vb. (kelime sinirli) DISLA. ZORUNLU 282 (Matte Vertical Posters; Merkez EK BILGI 4 Ara: Serdar editor ekrani 282 / 99, 4800x7200,
16" x 24"): katalogda yoksa DUR. Basliginda "print" olup aday olmayanlar ham/_adaylar.json'da 'print_disi' (gorunurluk; istek yok).
Aday > AZAMI_ADAY ya da istek tahmini > AZAMI_TAHMIN ise aga devam etmeden DUR.
Hedef boy 16x24 in: kisa kenar 16 +- 0,25 ve uzun kenar 24 +- 0,25 inc (cm / mm / ft / inc birimi her iki sayidan sonra da okunur;
birimsiz sayi inc sayilir, 'birim' sutununda 'yok' yazar). Yoksa ayni cift icin 2:3 (+- %2) ve alani 384 inc2'ye en yakin boy ("en yakin 2:3").
Placeholder px API'den (onceki gercek yanit: Drive KOLYE_42645966373_printify bp_778_pp_99_variants.json: placeholders[]{position,
decoration_method, width, height}). dpi ve tasma API'de YOK -> px / inc ve px - 300 x inc ("hesap").
DE kargo: v1 shipping profillerinden (variant_ids hedef varyanti VE countries DE; yoksa REST_OF_THE_WORLD, not). Kargo suresi: v2
shipping/{yontem}.json attributes.handlingTime from-to (API adi; gun) DE + variantId; v2 yalniz 282 ciftleri ve AB'de konumlu saglayicilar
icin okunur (butce kalirsa)."""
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
V2_BASI = 7                 # v2 shipping listesi + en cok 6 yontem detayi (ust sinir)
ZORUNLU = {282: "Matte Vertical Posters"}
HEDEF_IN = (16.0, 24.0)
TOL_IN = 0.25
REF_PX = (4800, 7200)       # mevcut hat baski dosyasi: scripts/siparis_onizle/halka_yama/olcu.py:18 ('16x24': (4800, 7200))
ULKE = "DE"
AB = set("AT BE BG HR CY CZ DK EE FI FR DE GR HU IE IT LV LT LU MT NL PL PT RO SK SI ES SE".split())
YOK = "API vermedi"
ADAY_RX = re.compile(r"\bposters?\b|\bart\s+prints?\b|\bgicl[eé]e\b|\bfine\s+art\s+(?:prints?|paper|posters?)\b|\bpaper\s+prints?\b|"
                     r"\bmatte?\s+(?:\w+\s+)?prints?\b|\bphoto\s+prints?\b|\bart\s+paper\b", re.I)
DISLA_RX = re.compile(r"\bframed?\b|\bframes\b|\bcanvas\b|\bhangers?\b|\bmagnet|\bstickers?\b|\bwood(?:en)?\b|\bmetal\b|\bacrylic\b|"
                      r"\balumin(?:um|ium)\b|\btapestr|\bflags?\b|\bbanners?\b|\bcalendars?\b|\bpost\s*cards?\b|\bgreeting\s+cards?\b|"
                      r"\bpuzzles?\b|\bnotebooks?\b|\bjournals?\b|\bmugs?\b|\bshirts?\b|\bbags?\b|\bphone\s+cases?\b|\bornaments?\b|"
                      r"\btiles?\b|\bglass\b|\bslate\b|\bplaques?\b|\bpanels?\b|\bblankets?\b|\bpillows?\b|\btowels?\b", re.I)
SAYI = r"(\d+(?:[.,]\d+)?)"
BIRIM = r"(cm|mm|ft\b|feet\b|in\.|in\b|-?inch(?:es)?\b|''|’’|‘‘|[\"″”]|'|’)?"
BOY_RX = re.compile(SAYI + r"\s*" + BIRIM + r"\s*[x×X]\s*" + SAYI + r"\s*" + BIRIM)
KAGIT_RX = re.compile(r"matte?|glossy|gloss|satin|semi[- ]?gloss|lustre|luster|silk|fine art|archival|museum|cotton|acid[- ]free|"
                      r"\b\d{2,3}\s*(?:gsm|g/m2|g/m²|g)\b|\b\d{2,3}\s*lb\b|\bwhite\b|bright|natural|cream|enhanced|premium|giclee|giclée|"
                      r"pigment|hahn|canson|epson|photo rag|baryta", re.I)


def adaylar(bps):
    a, d, pdisi = {}, {}, {}
    for b in K.liste(bps):
        t = str(b.get("title") or "")
        if not isinstance(b.get("id"), int):
            continue
        if ADAY_RX.search(t):
            (d if DISLA_RX.search(t) else a)[b["id"]] = {"baslik": t}
        elif re.search(r"\bprints?\b|\bposters?\b", t, re.I):
            pdisi[b["id"]] = {"baslik": t}
    return a, d, pdisi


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


def _v2_yontemler(s2):
    out = []
    for d in K.liste(K.sozluk(s2).get("data")):
        yk = re.sub(r"[^a-z_]", "", str(K.sozluk(d.get("attributes")).get("name") or "").lower())
        if yk and yk not in out:
            out.append(yk)
    return out


def _oku(ham, anahtar, t0):  # noqa: C901
    k, bps = K.get("/v1/catalog/blueprints.json", anahtar)
    K.yaz(ham / "blueprints.json", bps)
    if k != 200 or not isinstance(bps, list):
        raise SystemExit(f"DUR: blueprint listesi okunamadi (HTTP {k})")
    a, d, pdisi = adaylar(bps)
    var = {b.get("id"): b.get("title") for b in K.liste(bps)}
    eksik = [f"{z} ({ad})" for z, ad in ZORUNLU.items() if z not in var]
    kayit = {"aday": {str(i): v for i, v in sorted(a.items())}, "dislanan": {str(i): v for i, v in sorted(d.items())},
             "print_disi": {str(i): v for i, v in sorted(pdisi.items())}}
    if eksik:
        K.yaz(ham / "_adaylar.json", kayit)
        raise SystemExit(f"DUR: zorunlu blueprint katalogda yok: {', '.join(eksik)}")
    for z, ad in ZORUNLU.items():
        if str(var[z] or "").strip().casefold() != ad.casefold():
            K.log(f"UYARI: zorunlu blueprint {z} katalog adi {str(var[z])[:80]!r}, beklenen {ad!r} (DUR degil)")
        a.setdefault(z, {"baslik": var[z]})
        a[z]["zorunlu"] = True
        d.pop(z, None)
    kayit["aday"] = {str(i): v for i, v in sorted(a.items())}
    kayit["dislanan"] = {str(i): v for i, v in sorted(d.items())}
    K.yaz(ham / "_adaylar.json", kayit)
    K.log(f"ADAY {len(a)} | DISLANAN {len(d)} | print_disi {len(pdisi)} | katalog {len(K.liste(bps))} blueprint")
    K.log("ADAY " + json.dumps({str(i): v["baslik"] for i, v in sorted(a.items())}, ensure_ascii=False))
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
    z_cift = sum(1 for b, _ in ciftler if b in ZORUNLU)
    tahmin = K.GONDERIM[0] + SAGLAYICI_BASI * len(ciftler) + V2_BASI * z_cift
    K.log(f"TAHMIN istek: {K.GONDERIM[0]} gonderildi + {SAGLAYICI_BASI} x {len(ciftler)} cift + {V2_BASI} x {z_cift} (282 v2) = {tahmin} "
          f"(sinir {AZAMI_TAHMIN}; AB saglayici v2 butce kalirsa)")
    K.yaz(ham / "_tahmin.json", {"yapilan": K.GONDERIM[0], "cift": len(ciftler), "cift_282": z_cift, "tahmin": tahmin})
    if tahmin > AZAMI_TAHMIN:
        raise SystemExit(f"DUR: istek tahmini {tahmin} > {AZAMI_TAHMIN}; aga devam edilmedi")
    # Once zorunlu (282) ciftleri: istek siniri yarida keserse oncelikli veri elde olsun
    ciftler.sort(key=lambda c: (c[0] not in ZORUNLU, c))
    pp_ulke, v2_atlanan = {}, []
    for n, (bid, pid) in enumerate(ciftler, 1):
        if pid not in pp_ulke:
            _, info = K.get(f"/v1/catalog/print_providers/{pid}.json", anahtar)
            K.yaz(ham / f"pp_{pid}.json", info)
            pp_ulke[pid] = str(K.sozluk(K.sozluk(info).get("location")).get("country") or "")
        _, v = K.get(f"/v1/catalog/blueprints/{bid}/print_providers/{pid}/variants.json", anahtar, {"show-out-of-stock": 1})
        K.yaz(ham / f"bp_{bid}_pp_{pid}_variants.json", v)
        _, s1 = K.get(f"/v1/catalog/blueprints/{bid}/print_providers/{pid}/shipping.json", anahtar)
        K.yaz(ham / f"bp_{bid}_pp_{pid}_shipping_v1.json", s1)
        if bid in ZORUNLU or pp_ulke[pid] in AB:
            kalan_cift = len(ciftler) - n
            butce = AZAMI_TAHMIN - K.GONDERIM[0] - SAGLAYICI_BASI * kalan_cift - 10
            if bid in ZORUNLU or butce >= V2_BASI + 2:
                _, s2 = K.get(f"/v2/catalog/blueprints/{bid}/print_providers/{pid}/shipping.json", anahtar)
                K.yaz(ham / f"bp_{bid}_pp_{pid}_shipping_v2.json", s2)
                for yk in _v2_yontemler(s2)[:6]:
                    _, m = K.get(f"/v2/catalog/blueprints/{bid}/print_providers/{pid}/shipping/{yk}.json", anahtar)
                    K.yaz(ham / f"bp_{bid}_pp_{pid}_shipping_v2_{yk}.json", m)
            else:
                v2_atlanan.append([bid, pid])
        if n % 5 == 0 or n == len(ciftler):
            g = time.time() - t0
            K.log(f"[cift {n}/{len(ciftler)} %{100 * n // len(ciftler)}] istek {len(K.ISTEKLER)} | gecen {int(g)}s | "
                  f"kalan ~{int(g / n * (len(ciftler) - n))}s")
    K.yaz(ham / "_v2_atlanan.json", v2_atlanan)
    return 0


# -------------------------------------------------------------------------------------------------------------- rapor
def duz(h):
    t = re.sub(r"<br\s*/?>|</p>|</li>", "\n", str(h or ""), flags=re.I)
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", t))).strip()


def _carpan(b):
    b = (b or "").lower()
    if b == "cm":
        return 1 / 2.54
    if b == "mm":
        return 1 / 25.4
    if b in ("ft", "feet", "'", "’"):
        return 12.0
    return 1.0


def boy_in(metin):
    """Varyant boy metninden ((en, boy) inc, birim) ; birim her iki sayidan sonra okunur. Bulunamazsa (None, None)."""
    m = BOY_RX.search(str(metin or ""))
    if not m:
        return None, None
    a, b = float(m.group(1).replace(",", ".")), float(m.group(3).replace(",", "."))
    birim = (m.group(4) or m.group(2) or "").lower()
    c = _carpan(birim)
    a, b = a * c, b * c
    ad = {"cm": "cm", "mm": "mm", "ft": "ft", "feet": "ft", "'": "ft", "’": "ft"}.get(birim, "in" if birim else "yok")
    return ((a, b), ad) if a > 0 and b > 0 else (None, None)


def oran23(wh):
    return abs(max(wh) / min(wh) - 1.5) <= 0.02


def hedef16x24(wh):
    if wh is None:
        return False
    k, u = sorted(wh)
    return abs(k - HEDEF_IN[0]) <= TOL_IN and abs(u - HEDEF_IN[1]) <= TOL_IN


def hata_mi(j):
    return isinstance(j, dict) and "_hata" in j


def de_kargo(s1, vid):
    if s1 is None:
        return {"de_ilk": YOK, "de_ek": YOK, "de_para": YOK, "hazirlik": YOK, "de_not": "shipping v1 okunmadi"}
    if hata_mi(s1):
        return {"de_ilk": YOK, "de_ek": YOK, "de_para": YOK, "hazirlik": YOK, "de_not": f"API hata {s1.get('_hata')}"}
    if not isinstance(s1, dict) or "profiles" not in s1:
        return {"de_ilk": YOK, "de_ek": YOK, "de_para": YOK, "hazirlik": YOK, "de_not": "bicim farkli (profiles yok)"}
    prof = K.liste(s1.get("profiles"))
    vprof = [p for p in prof if vid in (p.get("variant_ids") or [])]
    notlar = []
    if prof and not vprof:
        notlar.append("varyant profilde yok (tum profiller)")
        vprof = prof
    pr = [p for p in vprof if ULKE in (p.get("countries") or [])]
    if not pr:
        pr = [p for p in vprof if "REST_OF_THE_WORLD" in (p.get("countries") or [])]
        notlar.append("REST_OF_THE_WORLD" if pr else ("profil yok" if not prof else "DE profilde yok"))

    def c(k):
        degerler = {K.sozluk(p.get(k)).get("cost") for p in pr}
        return "-".join(f"{x / 100:g}" for x in sorted(x for x in degerler if isinstance(x, int))) or YOK
    para = ",".join(sorted({str(K.sozluk(p.get("first_item")).get("currency")) for p in pr if K.sozluk(p.get("first_item")).get("currency")}))
    ht = K.sozluk(s1.get("handling_time"))
    return {"de_ilk": c("first_item"), "de_ek": c("additional_items"), "de_para": para or YOK,
            "hazirlik": f"{ht.get('value')} {ht.get('unit')}" if ht else YOK, "de_not": "; ".join(notlar)}


def de_v2(ham, bid, pid, vid):
    """v2 yontem dosyalarindan DE (yoksa REST_OF_THE_WORLD) + variantId -> (metin, hata_var). Gercek kayit (9 Kas, bp_778_pp_48 standard):
    ust anahtar yalniz 'data', variantId int, ulke kodlari arasinda REST_OF_THE_WORLD. links / meta (sayfalama) gorulurse 'sayfali' + hata."""
    if not (ham / f"bp_{bid}_pp_{pid}_shipping_v2.json").exists():
        return "v2 okunmadi", False
    s2 = K.jy(ham, f"bp_{bid}_pp_{pid}_shipping_v2.json")
    if hata_mi(s2):
        return f"v2 API hata {s2.get('_hata')}", True
    if not isinstance(s2, dict) or not isinstance(s2.get("data"), list):
        return "v2 bicim farkli (data yok)", True
    out, hata = [], False
    for f in sorted(ham.glob(f"bp_{bid}_pp_{pid}_shipping_v2_*.json")):
        yk = f.stem.split("shipping_v2_", 1)[1]
        j = K.jy(ham, f.name)
        if hata_mi(j) or not isinstance(K.sozluk(j).get("data"), list):
            out.append(f"{yk}: " + (f"API hata {j.get('_hata')}" if hata_mi(j) else "bicim farkli (data yok)"))
            hata = True
            continue
        sayfa = K.sozluk(j.get("links")).get("next") or K.sozluk(j.get("meta")).get("next") or K.sozluk(j.get("meta")).get("last_page") not in (None, 1)
        bul = {"DE": set(), "REST_OF_THE_WORLD": set()}
        for dd in K.liste(j.get("data")):
            at = K.sozluk(dd.get("attributes"))
            cc = at.get("country")
            cc = K.sozluk(cc).get("code") if isinstance(cc, dict) else cc
            if cc not in bul or (at.get("variantId") is not None and str(at.get("variantId")) != str(vid)):
                continue
            sc = K.sozluk(at.get("shippingCost"))
            fi, ai, ht = K.sozluk(sc.get("firstItem")), K.sozluk(sc.get("additionalItems")), K.sozluk(at.get("handlingTime"))
            yuz = lambda x: f"{x / 100:g}" if isinstance(x, (int, float)) else YOK
            bul[cc].add(f"{yuz(fi.get('amount'))}/{yuz(ai.get('amount'))} {fi.get('currency') or ''} handlingTime {ht.get('from')}-{ht.get('to')} gun")
        if bul["DE"]:
            m = " / ".join(sorted(bul["DE"]))
        elif bul["REST_OF_THE_WORLD"]:
            m = "REST_OF_THE_WORLD " + " / ".join(sorted(bul["REST_OF_THE_WORLD"]))
        else:
            m = "DE yok"
        if sayfa:
            m += " (SAYFALI: yalniz ilk sayfa okundu)"
            hata = True
        out.append(f"{yk}: {m}")
    return ("; ".join(out) or "v2 yontem yok"), hata


def kagit_ipucu(bp):
    t = " ".join([str(bp.get("title") or ""), duz(bp.get("description"))])
    return ", ".join(sorted({m.group(0).lower() for m in KAGIT_RX.finditer(t)})) or "yok"


def satir_kur(ham, bid, bp, pid, ptitle, yer, v, wh, birim, sec, s1):
    o = K.sozluk(v.get("options"))
    ph = K.liste(v.get("placeholders"))
    on = next((p for p in ph if str(p.get("position")) == "front"), None)
    konum_ph = "front" if on else (f"front yok, ilk: {ph[0].get('position')}" if ph else YOK)
    on = on or (ph[0] if ph else {})
    w, h = on.get("width"), on.get("height")
    yon = "dikey" if wh and wh[0] <= wh[1] else "yatay"
    r = {"blueprint_id": bid, "blueprint": bp.get("title") or YOK, "marka": bp.get("brand") or YOK, "model": bp.get("model") or YOK,
         "kagit_ipucu": kagit_ipucu(bp), "saglayici_id": pid, "saglayici": ptitle or YOK, "konum": yer, "secim": sec,
         "varyant_id": v.get("id"), "varyant": v.get("title") or YOK, "secenekler": json.dumps(o, ensure_ascii=False),
         "boy_in": f"{wh[0]:.2f}x{wh[1]:.2f}", "birim": birim, "yon": yon,
         "stok": v.get("is_available") if v.get("is_available") is not None else YOK,
         "placeholder_tum": "; ".join(f"{p.get('position')}={p.get('width')}x{p.get('height')}" for p in ph) or YOK,
         "konum_ph": konum_ph, "ph_w": w if isinstance(w, int) else YOK, "ph_h": h if isinstance(h, int) else YOK,
         "baski_yontemi": on.get("decoration_method") or ",".join(map(str, v.get("decoration_methods") or [])) or YOK,
         "ph_ek_alan": ",".join(sorted(k for k in on if k not in ("position", "width", "height"))) or "yok",
         "varyant_ek_alan": ",".join(sorted(k for k in v if k not in ("id", "title", "options", "placeholders", "is_available"))) or "yok"}
    if isinstance(w, int) and isinstance(h, int) and w > 0 and h > 0:
        kisa_in, uzun_in = sorted(wh)
        kisa_px, uzun_px = sorted((w, h))
        r.update({"ph_oran": f"{w / h:.4f}", "ref_oran": f"{REF_PX[0] / REF_PX[1]:.4f}",
                  "oran_fark_yuzde": f"{100 * ((kisa_px / uzun_px) / (REF_PX[0] / REF_PX[1]) - 1):+.2f}",
                  "olcek_kisa": f"{kisa_px / REF_PX[0]:.4f}", "olcek_uzun": f"{uzun_px / REF_PX[1]:.4f}",
                  "dpi_hesap": f"{kisa_px / kisa_in:.1f}x{uzun_px / uzun_in:.1f}",
                  "tasma_px_300_hesap": f"{kisa_px - round(300 * kisa_in)}x{uzun_px - round(300 * uzun_in)}",
                  "ph_dikey_ref_ile": "evet" if w <= h else "hayir (yatay ph; ref dikey 4800x7200)"})
    else:
        r.update({"ph_oran": YOK, "ref_oran": f"{REF_PX[0] / REF_PX[1]:.4f}", "oran_fark_yuzde": YOK, "olcek_kisa": YOK, "olcek_uzun": YOK,
                  "dpi_hesap": YOK, "tasma_px_300_hesap": YOK, "ph_dikey_ref_ile": YOK})
    r.update(de_kargo(s1, v.get("id")))
    r["de_v2"], r["_v2_hata"] = de_v2(ham, bid, pid, v.get("id"))
    return r


def rapor(cikti):  # noqa: C901
    ham = cikti / "ham"
    a = K.sozluk(K.jy(ham, "_adaylar.json")).get("aday") or {}
    ist_j = K.sozluk(K.jy(ham, "_istekler.json"))
    satir, yok_satir, hata = [], [], 0
    for bid in sorted(a, key=int):
        bp = K.jy(ham, f"bp_{bid}.json")
        if bp is None or hata_mi(bp):
            hata += 1
            yok_satir.append({"blueprint_id": bid, "blueprint": a[bid].get("baslik"), "saglayici_id": "-", "saglayici": "-", "konum": "-",
                              "varyant_sayisi": "-", "neden": "blueprint okunmadi" if bp is None else f"blueprint API hata {bp.get('_hata')}"})
        bp = K.sozluk(bp)
        if not bp.get("title") or hata_mi(bp):
            bp = {"title": a[bid].get("baslik")}
        pps = K.jy(ham, f"bp_{bid}_print_providers.json")
        if pps is None or hata_mi(pps) or not isinstance(pps, list):
            hata += 1
            yok_satir.append({"blueprint_id": bid, "blueprint": bp.get("title"), "saglayici_id": "-", "saglayici": "-", "konum": "-",
                              "varyant_sayisi": "-", "neden": "print_providers okunmadi" if pps is None else
                              (f"print_providers API hata {pps.get('_hata')}" if hata_mi(pps) else "print_providers bicim farkli")})
            continue
        for p in K.liste(pps):
            pid = p.get("id")
            info = K.jy(ham, f"pp_{pid}.json")
            konum = K.sozluk(K.sozluk(info).get("location"))
            yer = ", ".join(str(konum.get(k)) for k in ("country", "region", "city") if konum.get(k)) or \
                (f"API hata {info.get('_hata')}" if hata_mi(info) else YOK)
            vj = K.jy(ham, f"bp_{bid}_pp_{pid}_variants.json")
            s1 = K.jy(ham, f"bp_{bid}_pp_{pid}_shipping_v1.json")
            taban = {"blueprint_id": bid, "blueprint": bp.get("title"), "saglayici_id": pid, "saglayici": p.get("title"), "konum": yer}
            if vj is None or hata_mi(vj) or not isinstance(K.sozluk(vj).get("variants"), list):
                hata += 1
                yok_satir.append({**taban, "varyant_sayisi": "-", "neden": "variants okunmadi (kosu yarida)" if vj is None else
                                  (f"variants API hata {vj.get('_hata')}" if hata_mi(vj) else "variants bicim farkli (variants listesi yok)")})
                continue
            if s1 is None or hata_mi(s1) or not isinstance(s1, dict) or "profiles" not in s1:
                hata += 1
            vs = K.liste(vj.get("variants"))
            bv = []
            for v in vs:
                wh, birim = boy_in(K.sozluk(v.get("options")).get("size"))
                if wh is None:
                    wh, birim = boy_in(v.get("title"))
                bv.append((v, wh, birim))
            hedef = [(v, wh, b) for v, wh, b in bv if hedef16x24(wh)]
            sec = "16x24"
            if not hedef:
                iki3 = [(v, wh, b) for v, wh, b in bv if wh and oran23(wh)]
                if iki3:
                    enyakin = min(abs(wh[0] * wh[1] - 384) for _, wh, _ in iki3)
                    hedef = [(v, wh, b) for v, wh, b in iki3 if abs(wh[0] * wh[1] - 384) == enyakin]
                    sec = "en yakin 2:3"
            if not hedef:
                yok_satir.append({**taban, "varyant_sayisi": len(vs), "neden": "16x24 ve 2:3 boy yok" if vs else "varyant yok (bos liste)"})
                continue
            if info is None or hata_mi(info):
                hata += 1
            for v, wh, b in sorted(hedef, key=lambda x: (x[1][0] > x[1][1], x[0].get("id") or 0)):
                r = satir_kur(ham, bid, bp, pid, p.get("title"), yer, v, wh, b, sec, s1)
                hata += r.pop("_v2_hata")
                satir.append(r)
    SA = ["blueprint_id", "blueprint", "marka", "model", "kagit_ipucu", "saglayici_id", "saglayici", "konum", "secim", "varyant_id", "varyant",
          "secenekler", "boy_in", "birim", "yon", "stok", "konum_ph", "ph_w", "ph_h", "placeholder_tum", "baski_yontemi", "ph_ek_alan",
          "varyant_ek_alan", "ph_oran", "ref_oran", "oran_fark_yuzde", "olcek_kisa", "olcek_uzun", "dpi_hesap", "tasma_px_300_hesap",
          "ph_dikey_ref_ile", "de_ilk", "de_ek", "de_para", "hazirlik", "de_not", "de_v2"]
    YA = ["blueprint_id", "blueprint", "saglayici_id", "saglayici", "konum", "varyant_sayisi", "neden"]
    for ad, al, v in (("POSTER_OLCUM.csv", SA, satir), ("POSTER_YOK.csv", YA, yok_satir)):
        with open(cikti / ad, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=al)
            w.writeheader()
            w.writerows(v)
    v2_atl = K.jy(ham, "_v2_atlanan.json")
    L = ["# Printify poster 16x24 olcumu (salt okuma)", "",
         f"Kaynak: Printify katalog API (yalniz GET). Istek {len(ist_j.get('istekler') or [])} (HTTP gonderim {ist_j.get('http_gonderim', YOK)}). "
         f"Aday blueprint {len(a)}. Referans dosya {REF_PX[0]}x{REF_PX[1]} px (olcu.py:18).",
         f"API HATASI / YARIM OKUMA: {hata} (0 degilse tablo eksik; POSTER_YOK.csv neden sutunu). v2 butce yuzunden atlanan cift: "
         f"{len(v2_atl) if isinstance(v2_atl, list) else 'okunmadi'}.",
         "konum = saglayicinin API location adresi (ulke, bolge, sehir); uretim ulkesi API'de ayri alan olarak YOK. "
         "ph = placeholder (API). dpi_hesap / tasma_px_300_hesap API alani DEGIL (px / inc; px - 300 x inc). DE kargo v1 profil (sent/100). "
         "de_v2: v2 yontem dosyasi DE + variantId, handlingTime API adi (gun).",
         "", "| bp | blueprint | pp | saglayici | konum | secim | varyant | boy (in) | yon | ph px | oran fark % | olcek k/u | dpi (hesap) | "
         "DE v1 ilk/ek | DE v2 | not |", "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for r in satir:
        L.append(f"| {r['blueprint_id']} | {r['blueprint']} | {r['saglayici_id']} | {r['saglayici']} | {r['konum']} | {r['secim']} | "
                 f"{r['varyant_id']} | {r['boy_in']} {r['birim']} | {r['yon']} | {r['ph_w']}x{r['ph_h']} | {r['oran_fark_yuzde']} | "
                 f"{r['olcek_kisa']}/{r['olcek_uzun']} | {r['dpi_hesap']} | {r['de_ilk']}/{r['de_ek']} {r['de_para']} | {r['de_v2']} | "
                 f"{r['de_not']} |")
    L += ["", f"Boy bulunamayan / okunamayan: {len(yok_satir)} (POSTER_YOK.csv)."]
    (cikti / "POSTER_OLCUM.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    K.log(f"OZET poster | istek {len(ist_j.get('istekler') or [])} | aday {len(a)} | satir {len(satir)} | yok {len(yok_satir)} | API hata {hata}")
    for r in satir:
        K.log(f"OZET poster | {r['blueprint_id']} | {r['saglayici_id']} {r['saglayici']} ({r['konum']}) | {r['secim']} {r['boy_in']} {r['yon']} | "
              f"ph {r['ph_w']}x{r['ph_h']} | DE v1 {r['de_ilk']}/{r['de_ek']} {r['de_para']} {r['de_not']} | v2 {r['de_v2']}")
    if not satir:
        return 1
    return 3 if hata else 0


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] not in ("oku", "rapor"):
        sys.exit(__doc__)
    sys.exit(oku(Path(sys.argv[2])) if sys.argv[1] == "oku" else rapor(Path(sys.argv[2])))
