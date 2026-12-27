#!/usr/bin/env python3
"""SALT OKUMA olcumu: /listings/batch ve /listings/batch/inventory yaniti tekil okumalarla ayni mi? (yalniz GET; en fazla ISTEK istek)
Log acik: yalniz sayi ve alan adi yazilir. Ham yanitlar --out altina (Drive) gider."""
import csv
import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from boga_basak_ilan import ALAN  # noqa: E402
from etsy_common import Etsy, TokenStore, mask  # noqa: E402

DILLER = ("de", "es", "fr", "it", "ja", "nl", "pl", "ru", "sv")
ISTEK, BASLANGIC = 40, 150          # bu olcumun kendi siniri; kota tabani (10) etsy_common'da aynen durur
INC = "Images,Videos,Translations,Personalization"


class Okur:
    """Yalniz GET; istek sayaci."""
    def __init__(self, api):
        self.api, self.n = api, 0

    def get(self, yol, params=None, ok404=False):
        if self.n >= ISTEK:
            raise SystemExit(f"DUR: olcum siniri {ISTEK} istek")
        self.n += 1
        return self.api.get(yol, params=params, ok404=ok404)


def ceviriler(x):
    t = x.get("translations")
    L = [dict(v, language=v.get("language") or k) for k, v in t.items() if isinstance(v, dict)] if isinstance(t, dict) else [v for v in t or [] if isinstance(v, dict)]
    return {str(v.get("language")).lower()[:2]: v for v in L}


def sorular(x):
    p = x.get("personalization")
    q = x.get("personalization_questions")
    return q if isinstance(q, list) else (p.get("personalization_questions") if isinstance(p, dict) else p) or []


def ozet(ids, B):
    """-> her alanin kac ilanda dolu / tam geldigi"""
    tam = [i for i in ids if i in B and all(ceviriler(B[i]).get(d, {}).get("title") and ceviriler(B[i])[d].get("description") for d in DILLER)]
    return dict(istenen=len(ids), gelen=sum(i in B for i in ids), dokuz_dil_tam=len(tam), etiketli_dil=sum(all(ceviriler(B[i])[d].get("tags") for d in DILLER) for i in tam),
                gorsel=sum(bool(B[i].get("images")) for i in ids if i in B), film=sum(bool(B[i].get("videos")) for i in ids if i in B),
                kutu=sum(bool(sorular(B[i])) for i in ids if i in B), ceviri_bicim=sorted({type(B[i].get("translations")).__name__ for i in ids if i in B}))


def fark(toplu, env, tek):
    """Toplu kayit ile tekil okumalarin farkli alanlari ([] = ayni)."""
    F, L = [], tek["ilan"]
    F += [f"alan:{a}" for a in ALAN if toplu.get(a) != L.get(a)]
    im = lambda R: sorted([x.get("rank"), x.get("listing_image_id"), x.get("alt_text"), x.get("url_fullxfull"), x.get("full_width"), x.get("full_height")] for x in R or [])  # noqa: E731
    vi = lambda R: sorted([x.get("video_id"), x.get("video_url"), x.get("video_state")] for x in R or [])  # noqa: E731
    F += ["gorsel"] * (im(toplu.get("images")) != im(tek["gorsel"])) + ["film"] * (vi(toplu.get("videos")) != vi(tek["film"]))
    T = ceviriler(toplu)
    F += [f"ceviri:{d}:{a}" for d in DILLER for a in ("title", "description", "tags") if (T.get(d) or {}).get(a) != (tek["ceviri"][d] or {}).get(a)]
    F += ["kutu"] * (sorular(toplu) != tek["kutu"])
    e = (env or {}).get("inventory") or env or {}
    F += [f"envanter:{a}" for a in ("products", "price_on_property", "quantity_on_property", "sku_on_property") if e.get(a) != tek["envanter"].get(a)]
    return F


def tekil(api, shop, i):
    return dict(ilan=api.get(f"/listings/{i}", params={"includes": "images"}), envanter=api.get(f"/listings/{i}/inventory"),
                gorsel=(api.get(f"/listings/{i}/images") or {}).get("results"), film=(api.get(f"/listings/{i}/videos", ok404=True) or {}).get("results"),
                kutu=(api.get(f"/listings/{i}/personalization", ok404=True) or {}).get("personalization_questions") or [],
                ceviri={d: api.get(f"/shops/{shop}/listings/{i}/translations/{d}", ok404=True) for d in DILLER})


def olc(api, ham, shop, poster, dijital, out, yaz=print):
    ids = (poster + dijital)[:100]
    kota = lambda: int(ham.remaining)  # noqa: E731
    api.get(f"/shops/{shop}")
    ilk = kota()
    yaz(f"baslangic hakki {ilk}")
    if ilk < BASLANGIC:
        raise SystemExit(f"DUR: hak {ilk} < {BASLANGIC}")
    ham_kayit, sonuc = {}, {}
    for ad, yol, p in (("ilan", "/listings/batch", {"includes": INC}), ("envanter", "/listings/batch/inventory", {})):
        t, k = time.time(), kota()
        try:
            j = api.get(yol, params=dict(p, listing_ids=",".join(ids))) or {}
        except SystemExit as e:
            yaz(f"{ad}: OLMADI {str(e)[:200]}")
            j = {}
        ham_kayit[ad] = j
        sonuc[ad] = {str(x.get("listing_id")): x for x in j.get("results") or []}
        yaz(f"{ad}: {len(sonuc[ad])}/{len(ids)} ilan | {time.time() - t:.1f} sn | {len(json.dumps(j)) // 1024} KB | hak farki {k - kota()}")
    yaz(f"poster: {ozet([i for i in ids if i in poster], sonuc['ilan'])}")
    yaz(f"dijital: {ozet([i for i in ids if i in dijital], sonuc['ilan'])}")
    yaz("envanterde urunlu ilan: %d" % sum(bool(((x.get("inventory") or x) or {}).get("products")) for x in sonuc["envanter"].values()))
    if os.environ.get("TEK"):          # getListing ayni ekleri 9 dille tam getiriyor mu; toplu kayitla ayni mi (2 istek)
        for ad, i in (("poster", poster[0]), ("dijital", dijital[0])):
            L, T = api.get(f"/listings/{i}", params={"includes": INC}), sonuc["ilan"][i]
            yaz(f"{ad} getListing: {ozet([i], {i: L})} | toplu kayittan farkli alan: {sorted(k for k in {*L, *T} if L.get(k) != T.get(k)) or 'YOK'}")
        D = api.get(f"/listings/{poster[0]}", params={"includes": "images"})
        yaz(f"yalniz images istenince bos gelen: {sorted(k for k in L if k not in D or (D[k] is None and L[k] is not None))} | anahtar farki {sorted({*L} ^ {*D})}")
        ham_kayit["tek_images"] = D
        Path(out).mkdir(exist_ok=True)
        Path(out, "TOPLU_OKUMA_TEK.json").write_text(json.dumps({**ham_kayit, "ilan": 0, "envanter": 0, "toplu_poster": sonuc["ilan"][poster[0]], "env_poster": sonuc["envanter"][poster[0]]}, ensure_ascii=False), encoding="utf-8")
        yaz(f"istek {api.n} | kalan hak {kota()}")
        return {}
    farklar = {}
    for ad, i in (("poster", poster[0]), ("dijital", dijital[0])):
        tek = tekil(api, shop, i)
        ham_kayit[f"tekil_{ad}"] = tek
        farklar[ad] = fark(sonuc["ilan"].get(i) or {}, sonuc["envanter"].get(i), tek)
        yaz(f"{ad} tekil okumayla fark: {farklar[ad] or 'YOK'}")
    yaz(f"istek {api.n} | kalan hak {kota()}")
    Path(out).mkdir(exist_ok=True)
    Path(out, "TOPLU_OKUMA.json").write_text(json.dumps(ham_kayit, ensure_ascii=False), encoding="utf-8")
    return farklar


def idler(ad):
    with open(Path(__file__).resolve().parents[2] / "data" / "pod" / ad, encoding="utf-8") as f:
        return [r["listing_id"] for r in csv.DictReader(f)]


def bayat_mi(api, ham, shop, ids, tekler, yaz=print):
    """Yazim kosusundan hemen sonra: toplu kayit ve getListing (ekli), tekil uclarla ayni mi? 2 + ilan basina 15 istek."""
    api.get(f"/shops/{shop}")
    if int(ham.remaining) < BASLANGIC:
        raise SystemExit(f"DUR: hak {ham.remaining} < {BASLANGIC}")
    p = {"listing_ids": ",".join(ids)}
    B = {str(x["listing_id"]): x for x in api.get("/listings/batch", params={**p, "includes": INC})["results"]}
    V = {str(x["listing_id"]): x for x in api.get("/listings/batch/inventory", params=p)["results"]}
    toplam = []
    for i in tekler:
        G = api.get(f"/listings/{i}", params={"includes": INC})
        t = tekil(api, shop, i)
        f1, f2 = fark(B[i], V[i], t), [x for x in fark(G, None, t) if not x.startswith("envanter")]
        toplam += f1 + f2
        yaz(f"{ids.index(i) + 1}. ilan: guncelleme {t['ilan'].get('updated_timestamp')} (toplu {B[i].get('updated_timestamp')}), simdi {int(time.time())} | toplu fark {f1 or 'YOK'} | getListing fark {f2 or 'YOK'}")
    yaz(f"istek {api.n} | kalan hak {ham.remaining}")
    return toplam


if __name__ == "__main__":
    k, s = os.environ["ETSY_API_KEY"], os.environ["ETSY_SHARED_SECRET"]
    mask(k), mask(s)
    st = TokenStore(os.environ["TOKEN_FILE"], k, s)
    if st.needs_refresh():
        st.refresh()
    E = Etsy(st)
    if os.environ.get("ILANLAR"):
        I = os.environ["ILANLAR"].split(",")
        ISTEK = 60
        bayat_mi(Okur(E), E, os.environ["ETSY_SHOP_ID"], I, [I[-1], I[-2], I[0]])
        sys.exit(0)
    olc(Okur(E), E, os.environ["ETSY_SHOP_ID"], idler("pod78_ids.csv"), idler("dijital78_ids.csv"), "_out")
