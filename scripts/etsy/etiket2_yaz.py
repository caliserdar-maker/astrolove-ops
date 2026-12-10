#!/usr/bin/env python3
"""ETIKET2 + BASLIK + ILK PARAGRAF yazicisi, 156 ilan (78 poster + 78 dijital), EN + 9 dil.
Kaynak: KARARLAR_20261210 madde 45 (etiket 2, S-1 / S-B / S-2), 46-48 (baslik), 49 (aciklama ilk paragrafi), 50 (tum diller,
etiket cevirisi dahil; "etiket cevirisi yazilmaz" ve "RU etiket yazilmaz" kurallarinin yerine). Plan: kuru kosu PLAN_TAM.json
(ilan basina en + 9 dil icin eski ve yeni title / description / tags); dosya Drive'dan gelir, sha256 is akisi girdisiyle birebir.

Modlar:
  --oku            SALT OKUMA. Magaza dilleri (GET /shops/{shop}) + ilan basina GET ilan + 9 ceviri GET; canli her alan plana gore
                   ESKI / YENI / FARK. Cikti: DURUM.csv, OKUMA.json (tam yedek), OZET.json. Yazim yok.
  --yaz --alan etiket   yalniz EN etiket (PATCH tags). Baslik / aciklama eski ya da yeni olabilir (dokunulmaz).
  --yaz --alan tam      EN baslik + aciklama + etiket (tek PATCH) + her dil icin PUT ceviri (title + description + tags).
                        RU yalniz ETIKET2_RU_ONAY = plan RU bolumunun kanonik sha256'si ise (Serdar + Lena onayi).
  Hedef: --ids (pilot, virgullu) ya da --parti K (plan sirasinda pilot disi ilanlar 10'arli; K 1'den).
Kapilar (ilk FAIL'de DUR, sonraki ilan yazilmaz):
  - yazma izin listesi: yalniz PATCH /shops/<s>/listings/<lid> (alan anahtarlari: etiket -> {tags}; tam -> {title, description,
    tags}) ve PUT /shops/<s>/listings/<lid>/translations/<dil>; lid plan icinde. Ortak istemci (etsy_common) kapilari aynen.
  - ilan basina: state active; canli her alan plandaki ESKI ya da YENI; degilse FARK -> DUR (yazim yok). Hepsi YENI -> ZATEN_YENI.
  - yazim ONCESI yedek (YEDEK.json, her yazimdan once diske); yazim sonrasi 3 denemeli birebir geri okuma; EN'de yazilmayan
    alanlar (fiyat, adet, kategori, nitelik disi alanlar, state ...) once / sonra ayni; sonda state active.
  - kota: ilan baslamadan kalan >= max(KOTA_DUR, en kotu istek + KOTA_SINIRI); etsy_common sert taban 10.
Ortam: ETSY_API_KEY, ETSY_SHARED_SECRET, ETSY_SHOP_ID, TOKEN_FILE; yazimda ETIKET2_ONAY=ETIKET2_YAZ.
Kullanim: etiket2_yaz.py --plan PLAN_TAM.json --plan-sha <sha> --out OUT (--oku [--ids ..|--parti K] |
          --yaz --alan etiket|tam (--ids ..|--parti K) [--diller de,fr,..])"""
import argparse
import csv
import hashlib
import html
import json
import os
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import etsy_common as E  # noqa: E402

DILLER = ["de", "fr", "es", "it", "nl", "sv", "pl", "ja", "ru"]
PARTI_BOYU = 10
KOTA_DUR = 50                      # Merkez gorevi 10 Ara: kota < 50 -> DUR
BEKLE_SN = 5
ONAY = "ETIKET2_YAZ"
# EN'de yazilmayan ve once / sonra ayni kalmasi gereken ilan alanlari
SABIT = ("state", "price", "quantity", "taxonomy_id", "shop_section_id", "materials", "who_made", "when_made", "is_supply",
         "listing_type", "is_personalizable", "personalization_is_required", "personalization_char_count_max",
         "personalization_instructions", "shipping_profile_id", "return_policy_id", "processing_min", "processing_max",
         "should_auto_renew", "has_variations", "language", "style", "item_weight", "item_length", "item_width", "item_height",
         "production_partners")
ALANLAR = {"etiket": ("tags",), "tam": ("title", "description", "tags")}


def norm(t):
    """Canli GET metni HTML varlikli gelebilir (etsy_common B6); karsilastirma cozulmus ve LF satir sonlu metinle."""
    return html.unescape(t or "").replace("\r\n", "\n")


def kanonik_sha(obj):
    return hashlib.sha256(json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()


def ru_onay_sha(plan):
    """RU bolumu: [(listing_id, yeni RU title/description/tags)] -> kanonik sha (Serdar + Lena onay tablosunun karsiligi)."""
    return kanonik_sha(sorted([il["listing_id"], il["ceviri"]["ru"]["yeni"]] for il in plan["ilanlar"]))


def plan_yukle(yol, beklenen_sha):
    b = Path(yol).read_bytes()
    s = hashlib.sha256(b).hexdigest()
    if not beklenen_sha or s != beklenen_sha:
        raise SystemExit(f"DUR: plan sha256 {s} beklenen {beklenen_sha!r} ile ayni degil")
    plan = json.loads(b.decode("utf-8"))
    ids = [il["listing_id"] for il in plan["ilanlar"]]
    if len(ids) != len(set(ids)) or not ids:
        raise SystemExit("DUR: plan ilan listesi bos ya da tekrarli")
    for il in plan["ilanlar"]:
        if set(il["ceviri"]) != set(DILLER):
            raise SystemExit(f"DUR: plan {il['listing_id']} dil kumesi {sorted(il['ceviri'])}")
        for blok in [il["en"]] + list(il["ceviri"].values()):
            for k in ("eski", "yeni"):
                if set(blok[k]) != {"title", "description", "tags"}:
                    raise SystemExit(f"DUR: plan {il['listing_id']} alan kumesi")
            t = blok["yeni"]["tags"]
            if not (1 <= len(t) <= 13) or len(set(t)) != len(t) or any(len(x) > 20 or "," in x for x in t):
                raise SystemExit(f"DUR: plan {il['listing_id']} yeni etiket kurali")
            if len(blok["yeni"]["title"]) > 140:
                raise SystemExit(f"DUR: plan {il['listing_id']} baslik > 140")
    return plan


def hedef_ids(plan, ids=None, parti=None, pilot=()):
    tum = [il["listing_id"] for il in plan["ilanlar"]]
    if ids:
        bilinmeyen = [x for x in ids if x not in tum]
        if bilinmeyen:
            raise SystemExit(f"DUR: plan disi ilan {bilinmeyen}")
        return list(ids)
    if parti:
        kalan = [x for x in tum if x not in set(pilot)]
        p = kalan[(parti - 1) * PARTI_BOYU: parti * PARTI_BOYU]
        if not p:
            raise SystemExit(f"DUR: parti {parti} bos")
        return p
    raise SystemExit("DUR: --ids ya da --parti gerekli")


class Kilitli(E.Etsy):
    """Yalniz izinli (yontem, yol, anahtarlar) yazilir; diger her yazma YASAK (istek gonderilmeden)."""
    izin = None              # (lid, alan_anahtarlari) ya da None

    def _call(self, method, path, params=None, data=None, ok404=False, json_body=None, tek=False):
        m = str(method).upper()
        if m not in ("GET", "HEAD", "OPTIONS"):
            ok = False
            if self.izin is not None and json_body is None and params is None and isinstance(data, dict):
                lid, anahtar, diller = self.izin
                if m == "PATCH" and re.fullmatch(r"/shops/\d+/listings/%s" % lid, str(path)):
                    ok = set(data) == set(anahtar)
                mm = re.fullmatch(r"/shops/\d+/listings/%s/translations/([a-z]{2})" % lid, str(path))
                if m == "PUT" and mm and mm.group(1) in diller:
                    ok = set(data) == {"title", "description", "tags"}
            if not ok:
                raise SystemExit(f"DUR: izin listesi disi yazma {m} {path} {sorted(data) if isinstance(data, dict) else type(data)}")
        return super()._call(method, path, params=params, data=data, ok404=ok404, json_body=json_body, tek=tek)

    def post_file(self, path, *a, **k):
        raise SystemExit(f"DUR: izin listesi disi yazma POST(file) {path}")


def kota(api, gerek):
    if api.remaining is None:
        raise SystemExit("DUR: kalan kota bilinmiyor")
    esik = max(KOTA_DUR, gerek + E.KOTA_SINIRI)
    if int(api.remaining) < esik:
        raise SystemExit(f"DUR: kota {api.remaining} < {esik}; ilan baslamadi")


def ilan_istek(alan, n_dil):
    """En kotu: GET ilan + yayin beyan GET (aciklamasiz PATCH'te etsy_common yayin_beyan_kontrol) + PATCH (3 gonderim) + 3 geri
    okuma + son GET = 9; tam: + dil basina (GET + RU beyan GET + PUT 3 gonderim + 3 geri okuma) = 8."""
    return 9 + (n_dil * 8 if alan == "tam" else 0)


def en_durum(L, blok, alan):
    """Her EN alani icin 'eski' / 'yeni' / 'FARK'."""
    out = {}
    for k in ALANLAR["tam"]:
        c = sorted(L.get("tags") or []) if k == "tags" else norm(L.get(k))
        e = sorted(blok["eski"]["tags"]) if k == "tags" else blok["eski"][k]
        y = sorted(blok["yeni"]["tags"]) if k == "tags" else blok["yeni"][k]
        out[k] = "yeni" if c == y else ("eski" if c == e else "FARK")
    return out


def tr_durum(tr, blok):
    out = {}
    for k in ("title", "description", "tags"):
        c = sorted((tr or {}).get("tags") or []) if k == "tags" else norm((tr or {}).get(k))
        e = sorted(blok["eski"]["tags"]) if k == "tags" else blok["eski"][k]
        y = sorted(blok["yeni"]["tags"]) if k == "tags" else blok["yeni"][k]
        out[k] = "yeni" if c == y else ("eski" if c == e else "FARK")
    return out


def sabit(L):
    return {k: L.get(k) for k in SABIT if k in L}


def tekrar_oku(fn, kosul, n=3):
    x = None
    for i in range(n):
        x = fn()
        if kosul(x):
            return x, True
        if i < n - 1:
            time.sleep(BEKLE_SN)
    return x, False


def oku(api, shop, plan, ids, out):
    magaza = api.get(f"/shops/{shop}") or {}
    diller = magaza.get("languages")
    satir, okuma = [], {}
    p = {il["listing_id"]: il for il in plan["ilanlar"]}
    for lid in ids:
        kota(api, 1 + len(DILLER))
        L = api.get(f"/listings/{lid}") or {}
        d = {"en": en_durum(L, p[lid]["en"], "tam")}
        okuma[lid] = {"en": {k: L.get(k) for k in ("title", "description", "tags", "state") + SABIT if k in L}}
        for dil in DILLER:
            tr = api.get(f"/shops/{shop}/listings/{lid}/translations/{dil}", ok404=True)
            okuma[lid][dil] = {k: (tr or {}).get(k) for k in ("title", "description", "tags")} if tr else None
            d[dil] = tr_durum(tr, p[lid]["ceviri"][dil])
        hepsi = [v for x in d.values() for v in x.values()]
        durum = "FARK" if "FARK" in hepsi else ("YENI" if set(hepsi) == {"yeni"} else ("ESKI" if set(hepsi) == {"eski"} else "KISMI"))
        satir.append(dict(listing_id=lid, state=L.get("state"), durum=durum,
                          ayrinti=json.dumps(d, ensure_ascii=False, sort_keys=True)))
    Path(out, "OKUMA.json").write_text(json.dumps(dict(magaza_dilleri=diller, ilanlar=okuma), ensure_ascii=False, indent=1),
                                       encoding="utf-8")
    yaz_csv(Path(out, "DURUM.csv"), satir)
    ozet = dict(mod="oku", magaza_dilleri=diller, ilan=len(satir),
                durum={k: sum(1 for s in satir if s["durum"] == k) for k in ("ESKI", "YENI", "KISMI", "FARK")},
                state_active=sum(1 for s in satir if s["state"] == "active"), kalan_kota=api.remaining)
    Path(out, "OZET.json").write_text(json.dumps(ozet, ensure_ascii=False, indent=1), encoding="utf-8")
    E.log(f"OZET {json.dumps(ozet, ensure_ascii=False)}")
    return ozet


def yaz_csv(yol, satir):
    with open(yol, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(satir[0]) if satir else ["listing_id"])
        w.writeheader(); w.writerows(satir)


def ilan_yaz(api, shop, il, alan, diller, out, yedekler, satir):
    lid = il["listing_id"]
    api.kota_kapisi(f"ilan {lid}")
    L0 = api.get(f"/listings/{lid}") or {}
    kota(api, ilan_istek(alan, len(diller)))
    if L0.get("state") != "active":
        raise SystemExit(f"DUR: ilan {lid} state {L0.get('state')} (yalniz active)")
    d0 = en_durum(L0, il["en"], alan)
    if "FARK" in d0.values():
        raise SystemExit(f"DUR: ilan {lid} canli EN plandaki eski / yeni ile ayni degil: {d0}")
    yedek = yedekler.setdefault(lid, {})
    yedek["en"] = {k: L0.get(k) for k in ("title", "description", "tags") + SABIT if k in L0}
    Path(out, "YEDEK.json").write_text(json.dumps(yedekler, ensure_ascii=False, indent=1), encoding="utf-8")
    anahtar = ALANLAR[alan]
    hedef_en = il["en"]["yeni"]
    if all(d0[k] == "yeni" for k in anahtar):
        satir.append(dict(listing_id=lid, dil="en", durum="ZATEN_YENI", alanlar=",".join(anahtar)))
    else:
        govde = {k: (",".join(hedef_en["tags"]) if k == "tags" else hedef_en[k]) for k in anahtar}
        api.izin = (lid, anahtar, ())
        try:
            with E.artwork_kabul():
                api.patch(f"/shops/{shop}/listings/{lid}", govde)
        finally:
            api.izin = None

        def kosul(L):
            d = en_durum(L or {}, il["en"], alan)
            return all(d[k] == "yeni" for k in anahtar) and sabit(L or {}) == sabit(L0) and all(
                d[k] == d0[k] for k in ALANLAR["tam"] if k not in anahtar)
        L1, ok = tekrar_oku(lambda: api.get(f"/listings/{lid}") or {}, kosul)
        satir.append(dict(listing_id=lid, dil="en", durum="PASS" if ok else "FAIL", alanlar=",".join(anahtar)))
        if not ok:
            fark = {k: (L0.get(k), L1.get(k)) for k in SABIT if L0.get(k) != L1.get(k)}
            E.log(f"geri okuma farki {lid} en: durum {en_durum(L1, il['en'], alan)} sabit fark {json.dumps(fark, ensure_ascii=False)[:400]}")
            raise SystemExit(f"DUR: ilan {lid} EN geri okuma birebir degil")
    if alan == "tam":
        for dil in diller:
            blok = il["ceviri"][dil]
            yol = f"/shops/{shop}/listings/{lid}/translations/{dil}"
            once = api.get(yol, ok404=True) or {}
            yedek[dil] = {k: once.get(k) for k in ("title", "description", "tags")}
            Path(out, "YEDEK.json").write_text(json.dumps(yedekler, ensure_ascii=False, indent=1), encoding="utf-8")
            d = tr_durum(once, blok)
            if "FARK" in d.values():
                raise SystemExit(f"DUR: ilan {lid} {dil} canli ceviri plandaki eski / yeni ile ayni degil: {d}")
            if set(d.values()) == {"yeni"}:
                satir.append(dict(listing_id=lid, dil=dil, durum="ZATEN_YENI", alanlar="title,description,tags"))
                continue
            h = blok["yeni"]
            if dil == "ru" and lid in {str(int(x)) for x in E.poster_idler()}:
                E.RU_POSTER_IZIN[lid] = E.ozet(h["description"])   # onayli RU (ETIKET2_RU_ONAY sha kapisi) -> RU kapisi izni
            api.izin = (lid, (), (dil,))
            try:
                with E.artwork_kabul():
                    api.put(yol, {"title": h["title"], "description": h["description"], "tags": ",".join(h["tags"])})
            finally:
                api.izin = None
            son, ok = tekrar_oku(lambda: api.get(yol, ok404=True), lambda x: set(tr_durum(x, blok).values()) == {"yeni"})
            satir.append(dict(listing_id=lid, dil=dil, durum="PASS" if ok else "FAIL", alanlar="title,description,tags"))
            if not ok:
                E.log(f"geri okuma farki {lid} {dil}: {tr_durum(son, blok)}")
                raise SystemExit(f"DUR: ilan {lid} {dil} geri okuma birebir degil")
    st = (api.get(f"/listings/{lid}") or {}).get("state")
    if st != "active":
        satir.append(dict(listing_id=lid, dil="-", durum=f"FAIL state {st}", alanlar=""))
        raise SystemExit(f"DUR: ilan {lid} yazim sonrasi state {st}")


def yaz(api, shop, plan, ids, alan, diller, out):
    magaza = api.get(f"/shops/{shop}") or {}
    md = [str(x).split("-")[0].lower() for x in (magaza.get("languages") or [])]
    if alan == "tam" and (not md or set(md) - {"en"} - set(DILLER)):
        raise SystemExit(f"DUR: magaza dilleri {magaza.get('languages')} plan dilleri (en + {DILLER}) disinda dil iceriyor")
    p = {il["listing_id"]: il for il in plan["ilanlar"]}
    yedekler, satir = {}, []
    try:
        for lid in ids:
            ilan_yaz(api, shop, p[lid], alan, diller, out, yedekler, satir)
            E.log(f"{lid} TAMAM | kota {api.remaining}")
    finally:
        yaz_csv(Path(out, "SONUC.csv"), satir)
        ozet = dict(mod="yaz", alan=alan, diller=diller, hedef=ids, satir=len(satir),
                    pass_=sum(1 for s in satir if s["durum"] == "PASS"), zaten=sum(1 for s in satir if s["durum"] == "ZATEN_YENI"),
                    fail=sum(1 for s in satir if s["durum"].startswith("FAIL")), istek=api.calls, kalan_kota=api.remaining)
        Path(out, "OZET.json").write_text(json.dumps(ozet, ensure_ascii=False, indent=1), encoding="utf-8")
        E.log(f"OZET {json.dumps(ozet, ensure_ascii=False)}")
    return satir


def main(argv=None):
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--oku", action="store_true"); g.add_argument("--yaz", action="store_true")
    ap.add_argument("--plan", required=True); ap.add_argument("--plan-sha", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--alan", choices=["etiket", "tam"])
    ap.add_argument("--ids", default=""); ap.add_argument("--parti", type=int)
    ap.add_argument("--pilot", default="", help="parti hesabinda disarida tutulan pilot ilanlar")
    ap.add_argument("--diller", default=",".join(d for d in DILLER if d != "ru"))
    a = ap.parse_args(argv)
    plan = plan_yukle(a.plan, a.plan_sha)
    ids = [x.strip() for x in a.ids.split(",") if x.strip()]
    pilot = [x.strip() for x in a.pilot.split(",") if x.strip()]
    Path(a.out).mkdir(parents=True, exist_ok=True)
    if a.oku:
        hedef = hedef_ids(plan, ids, a.parti, pilot) if (ids or a.parti) else [il["listing_id"] for il in plan["ilanlar"]]
    else:
        if os.environ.get("ETIKET2_ONAY") != ONAY:
            raise SystemExit(f"DUR: yazim onayi yok (ETIKET2_ONAY={ONAY} gerekli)")
        if not a.alan:
            raise SystemExit("DUR: --alan gerekli")
        hedef = hedef_ids(plan, ids, a.parti, pilot)
        if a.parti and not pilot:
            raise SystemExit("DUR: --parti icin --pilot gerekli (pilot ilanlar partilere girmez)")
    diller = [x.strip() for x in a.diller.split(",") if x.strip()] if a.alan == "tam" else []
    if set(diller) - set(DILLER) or len(set(diller)) != len(diller):
        raise SystemExit(f"DUR: dil listesi {diller}")
    if "ru" in diller and os.environ.get("ETIKET2_RU_ONAY") != ru_onay_sha(plan):
        raise SystemExit("DUR: RU yazimi icin ETIKET2_RU_ONAY plan RU bolumunun onayli sha'si degil (Serdar + Lena onayi)")
    k, s = os.environ.get("ETSY_API_KEY", ""), os.environ.get("ETSY_SHARED_SECRET", "")
    E.mask(k); E.mask(s)
    store = E.TokenStore(os.environ["TOKEN_FILE"], k, s)
    if store.needs_refresh():
        store.refresh()
    api = Kilitli(store)
    shop = os.environ["ETSY_SHOP_ID"]
    if a.oku:
        o = oku(api, shop, plan, hedef, a.out)
        if o["durum"]["FARK"] or o["state_active"] != o["ilan"]:
            sys.exit(1)
        return
    satir = yaz(api, shop, plan, hedef, a.alan, diller, a.out)
    if any(s["durum"].startswith("FAIL") for s in satir):
        sys.exit(1)


if __name__ == "__main__":
    main()
