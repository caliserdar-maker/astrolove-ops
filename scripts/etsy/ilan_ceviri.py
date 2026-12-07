#!/usr/bin/env python3
"""ILAN CEVIRILERI (Serdar 7 Ara 2026, KARARLAR_20261206_137: "magazadaki tum ilanlarin farkli dillerde cevirileri de olacak").

Modlar:
  --denetim   SALT OKUMA (Etsy'ye yazim YOK). Tum aktif ilanlar (GET /shops/{shop}/listings?state=active, 100'luk sayfa) + her ilan
              x 9 dil GET /shops/{shop}/listings/{id}/translations/{dil} (404 = ceviri yok). Cikti: <out>/DENETIM.json (EN + ceviri
              metinleri; yalniz herkese acik ilan meta verisi), <out>/DENETIM.csv (ilan x dil bulgulari), <out>/OZET.json.
Yazim modu bu surumde YOK (taslak + bagimsiz inceleme + Serdar onayi sonrasi ayri PR).
Kota: kalan < KOTA_TABAN (10) ya da tahmini kalan istek + 10'dan azsa DUR. Ortam: ETSY_API_KEY, ETSY_SHARED_SECRET, ETSY_SHOP_ID, TOKEN_FILE.
Kullanim: ilan_ceviri.py --denetim --out OUT [--en-fazla N]"""
import argparse
import csv
import html
import json
import os
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

DILLER = ["de", "fr", "es", "it", "nl", "sv", "pl", "ja", "ru"]
KOTA_TABAN = 10

# Fiziksel ilan cevirisinde kaldirilmis dijital / Format seceneginden soz eden ifadeler (KARARLAR_20261206_104)
DIJITAL_IZ = {
    "de": [r"digital", r"download", r"\bformat\b"], "fr": [r"num[ée]rique", r"t[ée]l[ée]charg", r"\bformat\b"],
    "es": [r"digital", r"descarg", r"\bformato\b"], "it": [r"digital", r"scaric", r"\bformato\b"],
    "nl": [r"digita", r"download", r"\bformaat\b"], "sv": [r"digital", r"nedladd", r"ladda ner", r"\bformat\b"],
    "pl": [r"cyfrow", r"pobra", r"pobier", r"\bformat\b"], "ja": [r"デジタル", r"ダウンロード", r"形式"],
    "ru": [r"цифров", r"скача", r"загруз", r"\bформат\b"],
}
# Dijital ilan cevirisinde fiziksel urunden (poster, kargo, kagit) soz eden ifadeler (KARARLAR_20261206_118)
FIZIKSEL_IZ = {
    "de": [r"poster", r"versand", r"verschick", r"papier"], "fr": [r"affiche", r"poster", r"exp[ée]di", r"livr", r"papier"],
    "es": [r"p[óo]ster", r"env[íi]o", r"enviamos el p", r"papel"], "it": [r"poster", r"spedi", r"carta"],
    "nl": [r"poster", r"verzend", r"verzonden", r"papier"], "sv": [r"poster", r"affisch", r"frakt", r"skickas", r"papper"],
    "pl": [r"plakat", r"wysy[łl]k", r"papier"], "ja": [r"ポスター", r"発送", r"配送", r"用紙"],
    "ru": [r"постер", r"плакат", r"доставк", r"отправ", r"бумаг"],
}
SAYI = re.compile(r"(?<![\d.,])\d{1,3}(?![\d])")


def norm(t):
    return html.unescape(t or "").replace("\r\n", "\n")


def ilan_turu(x):
    t = (x.get("listing_type") or "").lower()
    if t in ("download", "digital"):
        return "dijital"
    if t == "physical":
        return "fiziksel"
    return "dijital" if x.get("type") == "download" else "fiziksel"


def sayilar(t):
    return sorted(set(SAYI.findall(t or "")), key=int)


def bul(desenler, metin):
    m = []
    for d in desenler:
        for g in re.finditer(d, metin or "", re.I):
            s = max(0, g.start() - 30)
            m.append((metin[s:g.end() + 30]).replace("\n", " "))
            break
    return m


def degerlendir(ilan, dil, tr):
    """-> dict bulgu (ceviri yoksa durum=YOK). Saf fonksiyon (ag yok)."""
    if not tr:
        return {"durum": "YOK", "bulgu": "ceviri yok"}
    b = []
    t_desc, t_title, t_tags = norm(tr.get("description")), norm(tr.get("title")), tr.get("tags") or []
    if not t_title.strip():
        b.append("baslik bos")
    if not t_desc.strip():
        b.append("aciklama bos")
    if not t_tags:
        b.append("etiket yok")
    if len(t_tags) > 13 or any(len(x) > 20 for x in t_tags):
        b.append("etiket sinir disi")
    if ilan["tur"] == "fiziksel":
        iz = bul(DIJITAL_IZ.get(dil, []), t_desc + "\n" + t_title)
        if iz:
            b.append("fizikselde dijital/format izi: " + " | ".join(iz))
    else:
        iz = bul(FIZIKSEL_IZ.get(dil, []), t_desc + "\n" + t_title)
        if iz:
            b.append("dijitalde poster/kargo izi: " + " | ".join(iz))
    en_s, tr_s = sayilar(ilan["description"]), sayilar(t_desc)
    eksik, fazla = [s for s in en_s if s not in tr_s], [s for s in tr_s if s not in en_s]
    if eksik or fazla:
        b.append(f"sayi farki EN-de-yok:{','.join(eksik)} ceviride-fazla:{','.join(fazla)}")
    en_p = len([p for p in ilan["description"].split("\n\n") if p.strip()])
    tr_p = len([p for p in t_desc.split("\n\n") if p.strip()])
    if abs(en_p - tr_p) > 1:
        b.append(f"paragraf sayisi EN {en_p} / ceviri {tr_p}")
    if t_desc.strip() == ilan["description"].strip():
        b.append("aciklama EN ile ayni (cevrilmemis)")
    return {"durum": "UYUMSUZ" if b else "UYUMLU_GORUNUYOR", "bulgu": " ; ".join(b)}


def kota(api, gerek=0):
    if api.remaining is not None and int(api.remaining) < max(KOTA_TABAN, gerek + 10):
        raise SystemExit(f"DUR: kota {api.remaining} < {max(KOTA_TABAN, gerek + 10)}")


def denetim(api, shop, out, en_fazla=None):
    ilanlar, ofs, toplam = [], 0, None
    while True:
        d = api.get(f"/shops/{shop}/listings", params={"state": "active", "limit": 100, "offset": ofs}) or {}
        kota(api)
        toplam = d.get("count", toplam)
        r = d.get("results") or []
        for x in r:
            ilanlar.append({"listing_id": str(x.get("listing_id")), "tur": ilan_turu(x), "listing_type": x.get("listing_type"),
                            "title": norm(x.get("title")), "tags": x.get("tags") or [], "description": norm(x.get("description")),
                            "language": x.get("language"), "shop_section_id": x.get("shop_section_id")})
        ofs += len(r)
        if not r or ofs >= (toplam or 0):
            break
    if len(ilanlar) != toplam or len({x["listing_id"] for x in ilanlar}) != len(ilanlar):
        raise SystemExit(f"DUR: okunan {len(ilanlar)} != Etsy count {toplam} ya da tekrar var")
    hedef = ilanlar[:en_fazla] if en_fazla else ilanlar
    kota(api, len(hedef) * len(DILLER))
    satirlar = []
    for i, il in enumerate(hedef, 1):
        il["ceviri"] = {}
        for dil in DILLER:
            tr = api.get(f"/shops/{shop}/listings/{il['listing_id']}/translations/{dil}", ok404=True)
            kota(api, (len(hedef) - i) * len(DILLER))
            tr = tr if isinstance(tr, dict) and (tr.get("title") or tr.get("description")) else None
            il["ceviri"][dil] = ({"title": norm(tr.get("title")), "description": norm(tr.get("description")), "tags": tr.get("tags") or []}
                                 if tr else None)
            dg = degerlendir(il, dil, il["ceviri"][dil])
            satirlar.append({"listing_id": il["listing_id"], "tur": il["tur"], "baslik_en": il["title"][:80], "dil": dil,
                             "durum": dg["durum"], "etiket_sayisi": len((tr or {}).get("tags") or []), "bulgu": dg["bulgu"]})
        if i % 20 == 0:
            print(f"ilerleme {i}/{len(hedef)} istek {api.calls} kalan {api.remaining}", flush=True)
    (out / "DENETIM.json").write_text(json.dumps(hedef, ensure_ascii=False, indent=1), encoding="utf-8")
    with open(out / "DENETIM.csv", "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=list(satirlar[0].keys()) if satirlar else ["listing_id"])
        w.writeheader()
        w.writerows(satirlar)
    say = {}
    for s in satirlar:
        k = f"{s['tur']}/{s['dil']}/{s['durum']}"
        say[k] = say.get(k, 0) + 1
    oz = {"etsy_count": toplam, "denetlenen": len(hedef),
          "tur": {t: sum(1 for x in hedef if x["tur"] == t) for t in ("fiziksel", "dijital")},
          "listing_type": sorted({str(x["listing_type"]) for x in hedef}), "sayim": dict(sorted(say.items())),
          "istek": api.calls, "kota_kalan": api.remaining}
    (out / "OZET.json").write_text(json.dumps(oz, ensure_ascii=False, indent=1), encoding="utf-8")
    print("OZET", json.dumps(oz, ensure_ascii=False))
    return oz


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--denetim", action="store_true")
    ap.add_argument("--out", default="_out")
    ap.add_argument("--en-fazla", type=int, default=None)
    a = ap.parse_args()
    if not a.denetim:
        raise SystemExit("yalniz --denetim (salt okuma) var")
    from etsy_common import Etsy, TokenStore, mask
    out = pathlib.Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    k, s = os.environ.get("ETSY_API_KEY", ""), os.environ.get("ETSY_SHARED_SECRET", "")
    mask(k)
    mask(s)
    store = TokenStore(os.environ["TOKEN_FILE"], k, s)
    if store.needs_refresh():
        store.refresh()
    denetim(Etsy(store), os.environ["ETSY_SHOP_ID"], out, a.en_fazla)


if __name__ == "__main__":
    main()
