#!/usr/bin/env python3
"""SALT OKUMA (Etsy'ye yazma YOK, receipt OKUNMAZ): poster ve dijital poster ilanlarinin kisisellestirme kutulari icin tam yedek + kuru kosu
(10 Ara 2026, KARARLAR_20261210 madde 43: isim kutusu etiketi galeri kart 03 ile ayni "Name Under <Burc>", uc kutu required=true).
Istekler (hepsi GET): /shops/{shop} (dil listesi), ilan basina /listings/{id}, /listings/{id}/personalization, /listings/{id}/images,
dil basina /shops/{shop}/listings/{id}/translations/{dil} (ok404); ilk poster ilaninda dil basina /listings/{id}/personalization?language=<dil>
(ceviri dilinde kutu etiketi tutuluyor mu yoklamasi). Kota: ilan basina api.kota_kapisi (sert taban KOTA_SINIRI 10).
Cikti: <out>/YEDEK/<listing_id>.json (ham: ilan, kisisellestirme, gorsel listesi, ceviriler), <out>/KURU_POSTER.csv (78 satir: eski -> yeni),
<out>/DIJITAL.csv (78 satir: etiket, required), <out>/CEVIRI.json, <out>/OZET.json. Log'a yalniz sayi.
Hedef etiket kaynagi: pod_listing_create.personalization_questions (sol = alfabetik ilk burc; ayni burcta "(Left)" / "(Right)"). Talimat
(instructions) ve max_allowed_characters canli degerden aynen alinir (yalniz etiket ve required degisir).
Kullanim: kutu_etiket_oku.py --out OUT"""
import argparse
import csv
import json
import os
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from etsy_common import Etsy, TokenStore, mask  # noqa: E402
from pod_listing_create import personalization_questions  # noqa: E402

KOK = pathlib.Path(__file__).resolve().parents[2]
POSTER = KOK / "data" / "pod" / "pod78_ids.csv"
DIJITAL = KOK / "data" / "pod" / "dijital78_ids.csv"
SUTUN = ["listing_id", "cift", "state", "soru_sayisi", "eski_1", "eski_2", "eski_3", "eski_required", "yeni_1", "yeni_2", "yeni_3", "yeni_required",
         "max", "talimat_ayni_kalir", "kart03_image_id", "degisim", "not"]


def hedef_etiketler(cift):
    """Yeni etiketler: TEK KAYNAK pod_listing_create.personalization_questions (sol = alfabetik ilk burc; ayni burcta (Left) / (Right))."""
    return tuple(q["question_text"] for q in personalization_questions(cift))


def ciftler(yol):
    return [(r["listing_id"].strip(), r["cift"].strip().upper()) for r in csv.DictReader(open(yol, encoding="utf-8"))]


def sorular(k):
    return (k or {}).get("personalization_questions") or []


def satir(lid, cift, ilan, k, gorseller):
    """Yalniz metin kutulari (dropdown disi; dijital ilanda Color / Size dropdown'lari da vardir: dijital77.kisisel_sorular)."""
    tum = sorular(k)
    q = [x for x in tum if x.get("question_type") != "dropdown"]
    yeni = hedef_etiketler(cift)
    kart = next((g.get("listing_image_id") for g in gorseller if g.get("rank") == 3), "")
    n = [x.get("question_text") for x in q]
    notlar = []
    if len(q) != 3:
        notlar.append(f"metin kutusu sayisi {len(q)} (3 degil): DUR")
    if [x.get("question_type") for x in q] and len({x.get("question_type") for x in q}) != 1:
        notlar.append("soru tipi farkli")
    return dict(listing_id=lid, cift=cift, state=ilan.get("state"), soru_sayisi=f"{len(q)}/{len(tum)}",
                eski_1=n[0] if len(n) > 0 else "", eski_2=n[1] if len(n) > 1 else "", eski_3=n[2] if len(n) > 2 else "",
                eski_required="|".join(str(x.get("required")) for x in q), yeni_1=yeni[0], yeni_2=yeni[1], yeni_3=yeni[2],
                yeni_required="True|True|True", max="|".join(str(x.get("max_allowed_characters")) for x in q), talimat_ayni_kalir="True",
                kart03_image_id=kart, degisim=str(n[:3] != list(yeni) or any(x.get("required") is not True for x in q)), **{"not": "; ".join(notlar)})


def main(api=None, shop=None, argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    out = pathlib.Path(a.out); (out / "YEDEK").mkdir(parents=True, exist_ok=True)
    if api is None:                                                       # testte sahte istemci verilir (ag yok)
        k_, s_ = os.environ.get("ETSY_API_KEY", ""), os.environ.get("ETSY_SHARED_SECRET", "")
        mask(k_); mask(s_)
        store = TokenStore(os.environ["TOKEN_FILE"], k_, s_)
        if store.needs_refresh():
            store.refresh()
        api, shop = Etsy(store), os.environ["ETSY_SHOP_ID"]
    dukkan = api.get(f"/shops/{shop}") or {}
    diller = sorted({d for d in (dukkan.get("languages") or []) if d and not str(d).lower().startswith("en")})
    ceviri = {"diller": diller, "yoklama": {}, "ceviri_anahtarlari": {}, "etiket_ceviride": []}
    P, D = ciftler(POSTER), ciftler(DIJITAL)
    tum = [("poster", l, c) for l, c in P] + [("dijital", l, c) for l, c in D]
    rows = {"poster": [], "dijital": []}
    for i, (aile, lid, cift) in enumerate(tum, 1):
        api.kota_kapisi(f"{aile} {lid}")
        ilan = api.get(f"/listings/{lid}") or {}
        k = api.get(f"/listings/{lid}/personalization", ok404=True)
        g = (api.get(f"/listings/{lid}/images", ok404=True) or {}).get("results") or []
        tr = {}
        for d in diller:
            tr[d] = api.get(f"/shops/{shop}/listings/{lid}/translations/{d}", ok404=True)
            if tr[d]:
                ceviri["ceviri_anahtarlari"].setdefault(d, sorted(tr[d].keys()))
                metin = json.dumps(tr[d], ensure_ascii=False)
                for x in sorular(k):
                    if x.get("question_text") and x["question_text"] in metin:
                        ceviri["etiket_ceviride"].append(dict(listing_id=lid, dil=d, etiket=x["question_text"]))
        if aile == "poster" and not ceviri["yoklama"]:
            for d in diller:
                y = api.get(f"/listings/{lid}/personalization", params={"language": d}, ok404=True)
                ceviri["yoklama"][d] = dict(ham=y, ingilizce_ile_ayni=(y == k))
        (out / "YEDEK" / f"{lid}.json").write_text(json.dumps(dict(aile=aile, listing_id=lid, cift=cift, ilan=ilan, kisisellestirme=k,
                                                                    gorseller=g, ceviriler=tr), ensure_ascii=False, indent=1), encoding="utf-8")
        r = satir(lid, cift, ilan, k, g)
        rows[aile].append(r)
        if i % 20 == 0 or i == len(tum):
            print(f"ilerleme {i}/{len(tum)} kalan_kota {api.remaining}")
    for aile, ad in (("poster", "KURU_POSTER.csv"), ("dijital", "DIJITAL.csv")):
        with open(out / ad, "w", encoding="utf-8", newline="") as f:
            w = csv.DictWriter(f, fieldnames=SUTUN); w.writeheader(); w.writerows(rows[aile])
    (out / "CEVIRI.json").write_text(json.dumps(ceviri, ensure_ascii=False, indent=1), encoding="utf-8")
    oz = {aile: dict(ilan=len(r), degisecek=sum(x["degisim"] == "True" for x in r), soru_3_degil=sum(not str(x["soru_sayisi"]).startswith("3/") for x in r), soru_kumesi=sorted({x["soru_sayisi"] for x in r}),
                     etiket_kumesi=sorted({f'{x["eski_1"]} / {x["eski_2"]} / {x["eski_3"]}' for x in r})[:5],
                     required_kumesi=sorted({x["eski_required"] for x in r}), max_kumesi=sorted({x["max"] for x in r}),
                     state_kumesi=sorted({str(x["state"]) for x in r})) for aile, r in rows.items()}
    oz["diller"] = diller
    oz["etiket_ceviride"] = len(ceviri["etiket_ceviride"])
    oz["kalan_kota"] = api.remaining
    (out / "OZET.json").write_text(json.dumps(oz, ensure_ascii=False, indent=1), encoding="utf-8")
    print("OZET", json.dumps({a_: {k2: v for k2, v in o.items() if k2 in ("ilan", "degisecek", "soru_3_degil")} for a_, o in oz.items() if isinstance(o, dict)}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
