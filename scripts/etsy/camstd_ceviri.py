#!/usr/bin/env python3
"""CAM + AKRILIK 156 TASLAK ILAN CEVIRILERI (Merkez 12 Ara: 10 dil, EN + 9 ceviri; PR #151 inceleme madde C).
Kaynak: CAM_SEO.csv / AKR_SEO.csv (<dil>_baslik, <dil>_etiketler, <dil>_aciklama); AKR- SKU -> STD-. RU: baslik + aciklama yazilir,
RU ETIKET YAZILMAZ (Lena onayi bekler: ru_etiket_LENA_ONAY_BEKLER kolonu hic okunmaz; PUT govdesinde 'tags' yok).
Modlar:
  --kuru           AG YOK. 156 x 9 yuku kurar, kapilardan gecirir, OZET yazar.
  --yaz pilot|hepsi  ETSY'YE YAZAR (yalniz PUT /shops/{shop}/listings/{id}/translations/<9 dil>; ilan_ceviri.kilitli_istemci). Ortam
                   CAMSTD_CEVIRI_ONAY=<mod>. Ilan listing_id'leri --durum (camstd_taslak DURUM.json: ilanlar{sku:{listing_id}}).
                   Her ilan: state DRAFT olmali (active -> DUR, yazilmaz); dil basina yedek GET + PUT + geri okuma; sonda state draft.
                   Pilot = CAM-CANCER_LIBRA + STD-CANCER_LIBRA; hepsi yalniz pilot durumda 'tamam' ise. Ilk FAIL'de DUR.
Kota: kalan < KOTA_TABAN (10) ya da tahmini istek + 10'dan azsa DUR. Ortam: ETSY_API_KEY, ETSY_SHARED_SECRET, ETSY_SHOP_ID, TOKEN_FILE.
Kullanim: camstd_ceviri.py --seo DIR --kuru --out OUT | --yaz pilot|hepsi --seo DIR --durum DURUM.json --out OUT [--en-fazla N]"""
import argparse
import csv
import json
import os
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import ilan_ceviri as IC  # noqa: E402
import etsy_common as E  # noqa: E402

csv.field_size_limit(10 ** 9)
DILLER = ["de", "fr", "es", "it", "nl", "sv", "pl", "ja", "ru"]
KAYNAK = (("CAM_SEO.csv", "CAM-", "CAM-", "cam"), ("AKR_SEO.csv", "AKR-", "STD-", "standee"))
PILOT = ["CAM-CANCER_LIBRA", "STD-CANCER_LIBRA"]
BASLIK_MAX, ETIKET_SAY, ETIKET_MAX = 140, 13, 20
TIRE = re.compile("[‒–—―−]")
# Eski urun adlari 10 dilde YASAK (camstd_taslak.ORTAK_YASAK ile ayni desen; G5 taramasi)
YASAK = re.compile(r"\bawards?\b|\bstandees?\b|\btrophy\b|\btrophies\b|\btroph[ée]e?s?\b|\btrof[ée]us?\b|\btrofe[oi]s?\b|\btrofeum\b|\btrofee[ns]?\b|"
                   r"\bAufsteller\w*|\bAuszeichnung\w*|\butm[äa]rkelse\w*|\bnagrod\w*|наград|アワード", re.I)   # camstd_taslak.ORTAK_YASAK ile ayni (12 Ara)
# CAM (gravur) ceviri metninde baski sozcukleri (9 dil + EN) YASAK; akrilikte gravur sozcukleri YASAK (Merkez 12 Ara; 156 veride 0 eslesme olculdu)
BASKI = re.compile(r"\bprint\w*|\bgedruckt\w*|\bdruck\w*|\bimprim\w*|\bimpres\w*|\bstamp\w*|\bbedrukt\w*|\bdruk\w*|\btryck\w*|印刷|プリント|печат|напечат", re.I)
GRAVUR = re.compile(r"\bengrav\w*|\bgravier\w*|\bgrav[ée]\w*|\bgrabad\w*|\bincis\w*|\bgravur\w*|\bgravyr\w*|\bgraweren\w*|\bgravow\w*|\bgrawer\w*|彫刻|гравир", re.I)
ESKI_AI = re.compile(r"\bAI\b|artificial\s+intelligence|\bposter\b", re.I)


def yukle(seo):
    """-> {sku: {urun, cift, EN: dict, dil: dict(title, description, tags | None)}}; RU etiketi yok (tags None)."""
    V = {}
    for ad, eski, yeni, urun in KAYNAK:
        for r in csv.DictReader(open(pathlib.Path(seo) / ad, encoding="utf-8-sig", newline="")):
            sku = r["sku"].strip()
            if not sku.startswith(eski):
                raise SystemExit(f"{ad}: beklenmeyen SKU {sku}")
            sku = yeni + sku[len(eski):]
            d = {}
            for dil in DILLER:
                tg = [t.strip() for t in (r.get(f"{dil}_etiketler") or "").split(";") if t.strip()] if dil != "ru" else None
                d[dil] = dict(title=r[f"{dil}_baslik"].strip(), description=r[f"{dil}_aciklama"].strip(), tags=tg)
            V[sku] = dict(urun=urun, cift=r["cift"].strip(), ceviri=d)
    return V


def kapi(dil, h, urun="cam"):
    """Tek ceviri -> hata listesi (bos = PASS)."""
    e = []
    t, d, tg = h["title"], h["description"], h["tags"]
    if not t or not d:
        e.append("baslik/aciklama bos")
    if len(t) > BASLIK_MAX:
        e.append(f"baslik {len(t)} > {BASLIK_MAX}")
    for ad, m in (("baslik", t), ("aciklama", d), ("etiket", " | ".join(tg or []))):
        if TIRE.search(m) and dil != "ja":
            e.append(f"{ad}: uzun/orta tire")
        if YASAK.search(m):
            e.append(f"{ad}: eski urun adi (award/standee/ceviri)")
        if "{" in m or "}" in m:
            e.append(f"{ad}: yer tutucu")
    if ESKI_AI.search(t + " " + d):
        e.append("AI / poster ifadesi")
    if dil == "ru":
        if tg is not None:
            e.append("RU etiket yazilamaz (Lena onayi bekler)")
    else:
        if not tg or len(tg) != ETIKET_SAY or len(set(x.lower() for x in tg)) != len(tg):
            e.append(f"etiket sayisi {len(tg or [])} (13 tekil olmali)")
        if any(len(x) > ETIKET_MAX for x in (tg or [])):
            e.append("20 karakteri asan etiket")
    uy = BASKI if urun == "cam" else GRAVUR
    for ad, m in (("baslik", t), ("aciklama", d), ("etiket", " | ".join(tg or []))):
        if uy.search(m):
            e.append(f"{ad}: {'baski' if urun == 'cam' else 'gravur'} sozcugu ({urun}); eslesme {uy.search(m).group(0)!r}")
    nota = E.ARTWORK_NOTE_CAM.get(dil)
    if not nota or E._beyan_norm(nota) not in E._beyan_norm(d):
        e.append("aciklamada ARTWORK_NOTE_CAM cumlesi (o dilde) birebir yok")
    return e


def kuru(seo, out):
    V = yukle(seo)
    hata, say = [], 0
    if len(V) != 156:
        hata.append(f"ilan sayisi {len(V)} (156 olmali)")
    for sku, x in sorted(V.items()):
        for dil in DILLER:
            say += 1
            for e in kapi(dil, x["ceviri"][dil], x["urun"]):
                hata.append(f"{sku} {dil}: {e}")
    o = pathlib.Path(out)
    o.mkdir(parents=True, exist_ok=True)
    (o / "KURU_OZET.json").write_text(json.dumps(dict(ilan=len(V), ceviri=say, fail=len(hata), ilk=hata[:20]), ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"ilan {len(V)} ceviri {say} FAIL {len(hata)}")
    for h in hata[:10]:
        print(" ", h)
    return hata


def hedef_govde(h):
    g = {"title": h["title"], "description": h["description"]}
    if h["tags"]:
        g["tags"] = ",".join(h["tags"])
    return g


def ayni(tr, h):
    ok = isinstance(tr, dict) and IC.norm(tr.get("title")) == h["title"] and IC.norm(tr.get("description")) == h["description"]
    return ok and (h["tags"] is None or sorted(tr.get("tags") or []) == sorted(h["tags"]))   # RU: etiket karsilastirilmaz


def ilan_yaz(api, shop, sku, lid, x, bekle=10, yedekler=None, satirlar=None, yedek_yol=None):
    api.kota_kapisi(f"ilan {sku}")
    L = api.get(f"/listings/{lid}") or {}
    IC.kota(api, IC.ilan_istek(len(DILLER)))
    if L.get("state") != "draft":
        raise SystemExit(f"DUR: {sku} ({lid}) state {L.get('state')} (yalniz draft yazilir)")
    satir, yedekler = (satirlar if satirlar is not None else []), (yedekler if yedekler is not None else {})
    yedek = yedekler.setdefault(sku, {})
    for dil in DILLER:
        h = x["ceviri"][dil]
        yol = f"/shops/{shop}/listings/{lid}/translations/{dil}"
        once = api.get(yol, ok404=True) or {}
        yedek[dil] = {"title": once.get("title"), "description": once.get("description"), "tags": once.get("tags")}
        if yedek_yol:
            pathlib.Path(yedek_yol).write_text(json.dumps(yedekler, ensure_ascii=False, indent=1), encoding="utf-8")
        if ayni(once, h):
            satir.append({"sku": sku, "listing_id": lid, "dil": dil, "durum": "ATLA (zaten ayni)"})
            continue
        with E.artwork_kabul_cam():
            api.put(yol, hedef_govde(h))
        ok, son = False, None
        for d in range(3):
            if d:
                __import__("time").sleep(bekle)
            son = api.get(yol, ok404=True)
            if ayni(son, h):
                ok = True
                break
        satir.append({"sku": sku, "listing_id": lid, "dil": dil, "durum": "PASS" if ok else "FAIL"})
        if not ok:
            raise SystemExit(f"DUR: {sku} {dil} geri okuma birebir degil")
    st = (api.get(f"/listings/{lid}") or {}).get("state")
    if st != "draft":
        satir.append({"sku": sku, "listing_id": lid, "dil": "-", "durum": f"FAIL state {st}"})
        raise SystemExit(f"DUR: {sku} yazim sonrasi state {st} (draft olmali)")
    return satir, yedek


def yaz(api, shop, out, V, durum_ilan, mod, durum_yol=None, bekle=10, en_fazla=None):
    for p in PILOT:
        if p not in V or p not in durum_ilan:
            raise SystemExit(f"DUR: pilot {p} SEO ya da DURUM'da yok")
    durum = json.loads(pathlib.Path(durum_yol).read_text(encoding="utf-8")) if durum_yol and pathlib.Path(durum_yol).exists() else {"tamam": []}
    ids = list(PILOT) if mod == "pilot" else list(PILOT) + [s for s in sorted(V) if s not in PILOT]
    if mod == "hepsi" and not all(p in durum["tamam"] for p in PILOT):
        raise SystemExit("DUR: hepsi icin once pilot (iki ilan) PASS olmali (--durum)")
    hedef = [s for s in ids if s not in durum["tamam"] and s in durum_ilan]
    hedef = hedef[:en_fazla] if en_fazla else hedef
    o = pathlib.Path(out)
    o.mkdir(parents=True, exist_ok=True)
    sonuc, yedekler = [], {}
    try:
        for n, sku in enumerate(hedef, 1):
            ilan_yaz(api, shop, sku, str(durum_ilan[sku]), V[sku], bekle, yedekler, sonuc, o / "YEDEK.json")
            durum["tamam"].append(sku)
            print(f"ilan {n}/{len(hedef)} {sku} PASS | kota {api.remaining}", flush=True)
    finally:
        (o / "YEDEK.json").write_text(json.dumps(yedekler, ensure_ascii=False, indent=1), encoding="utf-8")
        (o / "durum.json").write_text(json.dumps(durum, ensure_ascii=False, indent=1), encoding="utf-8")
        with open(o / "SONUC.csv", "w", encoding="utf-8-sig", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=["sku", "listing_id", "dil", "durum"])
            w.writeheader()
            w.writerows(sonuc)
    return sonuc


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--kuru", action="store_true")
    ap.add_argument("--yaz", choices=["pilot", "hepsi"])
    ap.add_argument("--seo", required=True)
    ap.add_argument("--durum-ilan", default=None, help="camstd_taslak DURUM.json (ilanlar{sku:{listing_id}})")
    ap.add_argument("--durum", default=None, help="onceki ceviri kosusunun durum.json'u")
    ap.add_argument("--out", default="_out")
    ap.add_argument("--en-fazla", type=int, default=None)
    a = ap.parse_args(argv)
    if bool(a.kuru) == bool(a.yaz):
        raise SystemExit("tam olarak biri: --kuru | --yaz pilot|hepsi")
    if a.kuru:
        return 1 if kuru(a.seo, a.out) else 0
    if os.environ.get("CAMSTD_CEVIRI_ONAY") != a.yaz:
        raise SystemExit("DUR: yazim onayi yok (CAMSTD_CEVIRI_ONAY)")
    V = yukle(a.seo)
    bad = [f"{s} {d}: {e}" for s, x in V.items() for d in DILLER for e in kapi(d, x["ceviri"][d], x["urun"])]
    if bad:
        raise SystemExit(f"DUR-ON: metin kapisi FAIL {len(bad)} ilk: {bad[:3]}")
    if not a.durum_ilan:
        raise SystemExit("DUR: --durum-ilan gerekli")
    D = json.loads(pathlib.Path(a.durum_ilan).read_text(encoding="utf-8"))
    durum_ilan = {s: v["listing_id"] for s, v in (D.get("ilanlar") or {}).items() if v.get("asama") == "tamam" and v.get("listing_id")}
    from etsy_common import TokenStore, mask
    k, s = os.environ.get("ETSY_API_KEY", ""), os.environ.get("ETSY_SHARED_SECRET", "")
    mask(k)
    mask(s)
    store = TokenStore(os.environ["TOKEN_FILE"], k, s)
    if store.needs_refresh():
        store.refresh()
    api = IC.kilitli_istemci(store, True)
    yaz(api, os.environ["ETSY_SHOP_ID"], a.out, V, durum_ilan, a.yaz, a.durum, en_fazla=a.en_fazla)
    return 0


if __name__ == "__main__":
    sys.exit(main())
