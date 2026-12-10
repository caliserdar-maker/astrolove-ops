#!/usr/bin/env python3
"""ETIKET2 + BASLIK + ILK PARAGRAF yazicisi, 156 ilan (78 poster + 78 dijital), EN + 9 dil.
Kaynak: KARARLAR_20261210 madde 45 (etiket 2, S-1 / S-B / S-2), 46-48 (baslik), 49 (aciklama ilk paragrafi), 50 (tum diller,
etiket cevirisi dahil; "etiket cevirisi yazilmaz" ve "RU etiket yazilmaz" kurallarinin yerine). Plan: kuru kosu PLAN_TAM.json
(ilan basina en + 9 dil icin eski ve yeni title / description / tags); dosya Drive'dan gelir, sha256 is akisi girdisiyle birebir.

Modlar:
  --oku            SALT OKUMA. Magaza dilleri (GET /shops/{shop}) + ilan basina GET ilan + 9 ceviri GET; canli her alan plana gore
                   ESKI / YENI / FARK. Cikti: DURUM.csv, OKUMA.json (tam yedek), OZET.json. Yazim yok. Hedef: --ids ya da tum plan.
  --yaz --alan etiket   yalniz EN etiket (PATCH tags). Baslik / aciklama eski ya da yeni olabilir (dokunulmaz). RU onayi gerekmez
                        (Merkez 11 Ara, PR127 ORTA-2: RU onayindan once yalniz EN etiket yazilabilir).
  --yaz --alan tam      EN baslik + aciklama + etiket (tek PATCH) + 9 dilin HEPSI (RU dahil) PUT ceviri, tek geciste. Yalniz plan RU
                        bolumunun sha'si = RU_ONAY_SABIT (Serdar + Lena onayi, kodda sabit) ve ETIKET2_RU_ONAY = RU_ONAY_SABIT ise.
  Hedef (yaz): --pilot-yaz (plan["pilot"]: tam 1 poster + 1 dijital; kayit PILOT_KAYIT.json) ya da --parti K (plan sirasinda
  pilot disi ilanlar 10'arli; K 1'den; ayni alanin basarili pilot kaydi --pilot-kayit ile zorunlu ve pilot ilanlar canlida YENI).
Kapilar (ilk FAIL'de DUR, sonraki ilan yazilmaz):
  - yazma izin listesi: yalniz PATCH /shops/<s>/listings/<lid> (alan anahtarlari: etiket -> {tags}; tam -> {title, description,
    tags}) ve PUT /shops/<s>/listings/<lid>/translations/<dil>; lid plan icinde. Ortak istemci (etsy_common) kapilari aynen.
  - plan: yalniz ilk paragraf (P1) degisir; aciklama govdesi ve cevirilerde P1 blogunun 2. satiri birebir (tek istisna NOKTA_ISTISNA).
  - ilan basina: state active; canli her alan (EN + yazilacak her dil) plandaki ESKI ya da YENI; degilse FARK -> DUR. FARK, AI beyan ve
    RU kapilari ilk yazimdan ONCE tum diller icin denetlenir (kismi yazim yok). Hepsi YENI -> ZATEN_YENI.
  - yazim ONCESI yedek (YEDEK.json, her yazimdan once diske); yazim sonrasi 3 denemeli birebir geri okuma; EN'de yazilmayan
    alanlar (fiyat, adet, kategori, nitelik disi alanlar, state ...) once / sonra ayni; sonda state active.
  - kota: ilan baslamadan kalan >= max(KOTA_DUR, en kotu istek + KOTA_SINIRI); etsy_common sert taban 10.
Ortam: ETSY_API_KEY, ETSY_SHARED_SECRET, ETSY_SHOP_ID, TOKEN_FILE; pilot yaziminda ETIKET2_ONAY=ETIKET2_YAZ, partide ETIKET2_ONAY=ETIKET2_PARTI.
Kullanim: etiket2_yaz.py --plan PLAN_TAM.json --plan-sha <sha> --out OUT (--oku [--ids ..] |
          --yaz --alan etiket|tam (--pilot-yaz | --parti K --pilot-kayit PILOT_KAYIT.json))"""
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
ONAY = "ETIKET2_YAZ"                # pilot
ONAY_PARTI = "ETIKET2_PARTI"        # parti (PR127 2. tur DUSUK: pilot onayi partiyi acmaz)
# EN'de yazilmayan ve once / sonra ayni kalmasi gereken ilan alanlari
SABIT = ("state", "price", "quantity", "taxonomy_id", "shop_section_id", "materials", "who_made", "when_made", "is_supply",
         "listing_type", "is_personalizable", "personalization_is_required", "personalization_char_count_max",
         "personalization_instructions", "shipping_profile_id", "return_policy_id", "processing_min", "processing_max",
         "should_auto_renew", "has_variations", "language", "style", "item_weight", "item_length", "item_width", "item_height",
         "production_partners")
ALANLAR = {"etiket": ("tags",), "tam": ("title", "description", "tags")}
# Merkez 11 Ara (PR127 ORTA-3): Serdar + Lena RU onay tablosunun karsiligi; plan RU bolumu bu sha'dan farkliysa RU (tam) yazilmaz.
RU_ONAY_SABIT = "53bc8572cd0d259c8279c90cb460b911b6542143bf998163f01db77931041896"
# Merkez 10 Ara (acik konu 1) + PR127 ORTA-6: P1 disinda tek izinli fark: bu ilanin EN aciklama sonuna "." (ARTWORK NOTE)
NOKTA_ISTISNA = {("4570110641", "en"): "."}


def norm(t):
    """Canli GET metni HTML varlikli gelebilir (etsy_common B6); karsilastirma cozulmus ve LF satir sonlu metinle."""
    return html.unescape(t or "").replace("\r\n", "\n")


def kanonik_sha(obj):
    return hashlib.sha256(json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")).hexdigest()


def ru_onay_sha(plan):
    """RU bolumu: [(listing_id, yeni RU title/description/tags)] -> kanonik sha (Serdar + Lena onay tablosunun karsiligi)."""
    return kanonik_sha(sorted([il["listing_id"], il["ceviri"]["ru"]["yeni"]] for il in plan["ilanlar"]))


def ilk_par(desc):
    """Aciklama -> (ilk paragraf, geri kalan '\n\n...' dahil). Kuru kosuyla ayni tanim."""
    p1, sep, kalan = norm(desc).partition("\n\n")
    return p1, (sep + kalan) if sep else ""


def yalniz_p1_kapisi(lid, dil, eski, yeni):
    """PR127 ORTA-6: description'da yalniz P1'in 1. satiri degisir; P1'in sonraki satirlari (cevirilerde burc notu) ve govde birebir.
    Tek istisna NOKTA_ISTISNA (acik liste). Ihlalde DUR."""
    p1e, ke = ilk_par(eski)
    p1y, ky = ilk_par(yeni)
    ek = NOKTA_ISTISNA.get((lid, dil), "")
    if ky != ke + ek:
        raise SystemExit(f"DUR: plan {lid} {dil} aciklama govdesi P1 disinda degisiyor")
    if p1e.partition("\n")[1:] != p1y.partition("\n")[1:]:
        raise SystemExit(f"DUR: plan {lid} {dil} P1 blogunun 2. satiri degisiyor")
    if p1e == p1y and not ek:
        raise SystemExit(f"DUR: plan {lid} {dil} P1 degismiyor")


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
        for dil, blok in [("en", il["en"])] + list(il["ceviri"].items()):
            yalniz_p1_kapisi(il["listing_id"], dil, blok["eski"]["description"], blok["yeni"]["description"])
    grup = {il["listing_id"]: il.get("grup") for il in plan["ilanlar"]}
    pilot = plan.get("pilot") or []
    if len(pilot) != 2 or sorted(grup.get(x) or "" for x in pilot) != ["dijital", "poster"] or \
            any(E.ilan_grubu(x) != {"poster": "poster78", "dijital": "dijital78"}.get(grup.get(x)) for x in pilot):
        raise SystemExit(f"DUR: plan pilot listesi tam 1 poster (poster78) + 1 dijital (dijital78) degil: {pilot}")
    return plan


def hedef_ids(plan, ids=None, parti=None):
    """oku: ids ya da tum plan; yaz: parti K (plan sirasinda, plan["pilot"] disi 10'arli). Pilot hedefi yalniz plan["pilot"]."""
    tum = [il["listing_id"] for il in plan["ilanlar"]]
    if ids:
        bilinmeyen = [x for x in ids if x not in tum]
        if bilinmeyen:
            raise SystemExit(f"DUR: plan disi ilan {bilinmeyen}")
        return list(ids)
    if parti:
        kalan = [x for x in tum if x not in set(plan["pilot"])]
        p = kalan[(parti - 1) * PARTI_BOYU: parti * PARTI_BOYU]
        if not p:
            raise SystemExit(f"DUR: parti {parti} bos")
        return p
    raise SystemExit("DUR: --ids ya da --parti gerekli")


def pilot_kaydi_dogrula(yol, plan, plan_sha, alan, diller):
    """PR127 ORTA-4: parti ancak ayni plan + ayni alan icin basarili pilot geri okuma kaydi varsa baslar."""
    try:
        k = json.loads(Path(yol).read_text(encoding="utf-8"))
    except (OSError, ValueError, TypeError) as e:
        raise SystemExit(f"DUR: pilot kaydi okunamadi ({e}); parti baslamaz")
    if k.get("plan_sha") != plan_sha or k.get("alan") != alan or k.get("ilanlar") != plan["pilot"]:
        raise SystemExit("DUR: pilot kaydi bu plan / alan / pilot listesi icin degil; parti baslamaz")
    gerek = {(lid, d) for lid in plan["pilot"] for d in ["en"] + list(diller)}
    tamam = {(r.get("listing_id"), r.get("dil")) for r in k.get("satir") or [] if r.get("durum") in ("PASS", "ZATEN_YENI")}
    if k.get("fail") or gerek - tamam:
        raise SystemExit(f"DUR: pilot kaydinda basarili geri okuma eksik {sorted(gerek - tamam)[:4]}; parti baslamaz")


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
    # PR127 ORTA-5: once tum dillerin canli durumu (FARK) ve yazim kapilari; hicbiri gecmezse ilana hic yazilmaz
    anahtar = ALANLAR[alan]
    hedef_en = il["en"]["yeni"]
    en_govde = {k: (",".join(hedef_en["tags"]) if k == "tags" else hedef_en[k]) for k in anahtar}
    once, durum = {}, {}
    for dil in diller:
        yol = f"/shops/{shop}/listings/{lid}/translations/{dil}"
        once[dil] = api.get(yol, ok404=True) or {}
        durum[dil] = tr_durum(once[dil], il["ceviri"][dil])
        if "FARK" in durum[dil].values():
            raise SystemExit(f"DUR: ilan {lid} {dil} canli ceviri plandaki eski / yeni ile ayni degil: {durum[dil]}; ilana yazim yok")
    with E.artwork_kabul():
        E.ai_beyan_kapisi("PATCH", f"/shops/{shop}/listings/{lid}", data=en_govde)
        for dil in diller:
            h = il["ceviri"][dil]["yeni"]
            g = {"title": h["title"], "description": h["description"], "tags": ",".join(h["tags"])}
            E.ai_beyan_kapisi("PUT", f"/shops/{shop}/listings/{lid}/translations/{dil}", data=g)
            if dil == "ru":
                if lid in {str(int(x)) for x in E.poster_idler()}:
                    E.RU_POSTER_IZIN[lid] = E.ozet(h["description"])   # onayli RU (RU_ONAY_SABIT kapisi) -> RU poster kapisi izni
                E.ru_yazim_kapisi("PUT", f"/shops/{shop}/listings/{lid}/translations/ru", data=g)
    yedek = yedekler.setdefault(lid, {})
    yedek["en"] = {k: L0.get(k) for k in ("title", "description", "tags") + SABIT if k in L0}
    for dil in diller:
        yedek[dil] = {k: once[dil].get(k) for k in ("title", "description", "tags")}
    Path(out, "YEDEK.json").write_text(json.dumps(yedekler, ensure_ascii=False, indent=1), encoding="utf-8")
    if all(d0[k] == "yeni" for k in anahtar):
        satir.append(dict(listing_id=lid, dil="en", durum="ZATEN_YENI", alanlar=",".join(anahtar)))
    else:
        api.izin = (lid, anahtar, ())
        try:
            with E.artwork_kabul():
                api.patch(f"/shops/{shop}/listings/{lid}", en_govde)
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
    for dil in diller:
        blok = il["ceviri"][dil]
        yol = f"/shops/{shop}/listings/{lid}/translations/{dil}"
        if set(durum[dil].values()) == {"yeni"}:
            satir.append(dict(listing_id=lid, dil=dil, durum="ZATEN_YENI", alanlar="title,description,tags"))
            continue
        h = blok["yeni"]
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


def pilot_canli_yeni(api, shop, plan, alan, diller):
    """PR127 ORTA-4: parti oncesi pilot ilanlar canlida (EN alanlari + yazilacak diller) YENI olmali; degilse parti baslamaz."""
    p = {il["listing_id"]: il for il in plan["ilanlar"]}
    for lid in plan["pilot"]:
        kota(api, 1 + len(diller))
        L = api.get(f"/listings/{lid}") or {}
        d = en_durum(L, p[lid]["en"], alan)
        if any(d[k] != "yeni" for k in ALANLAR[alan]):
            raise SystemExit(f"DUR: pilot {lid} canli EN yeni degil {d}; parti baslamaz")
        for dil in diller:
            if set(tr_durum(api.get(f"/shops/{shop}/listings/{lid}/translations/{dil}", ok404=True), p[lid]["ceviri"][dil]).values()) != {"yeni"}:
                raise SystemExit(f"DUR: pilot {lid} {dil} canli yeni degil; parti baslamaz")


def yaz(api, shop, plan, ids, alan, diller, out, parti=False):
    magaza = api.get(f"/shops/{shop}") or {}
    md = [str(x).split("-")[0].lower() for x in (magaza.get("languages") or [])]
    if alan == "tam" and (not md or set(md) - {"en"} - set(DILLER)):
        raise SystemExit(f"DUR: magaza dilleri {magaza.get('languages')} plan dilleri (en + {DILLER}) disinda dil iceriyor")
    if parti:
        pilot_canli_yeni(api, shop, plan, alan, diller)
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
    ap.add_argument("--ids", default="", help="yalniz --oku")
    ap.add_argument("--pilot-yaz", action="store_true", help="plan['pilot'] (1 poster + 1 dijital) yazilir")
    ap.add_argument("--parti", type=int)
    ap.add_argument("--pilot-kayit", default="", help="parti icin ayni plan + alanin basarili PILOT_KAYIT.json'u")
    a = ap.parse_args(argv)
    plan = plan_yukle(a.plan, a.plan_sha)
    ids = [x.strip() for x in a.ids.split(",") if x.strip()]
    Path(a.out).mkdir(parents=True, exist_ok=True)
    if a.oku:
        if a.pilot_yaz or a.parti:
            raise SystemExit("DUR: --oku ile --pilot-yaz / --parti verilmez")
        hedef = hedef_ids(plan, ids) if ids else [il["listing_id"] for il in plan["ilanlar"]]
        diller = []
    else:
        beklenen = ONAY_PARTI if a.parti else ONAY
        if os.environ.get("ETIKET2_ONAY") != beklenen:
            raise SystemExit(f"DUR: yazim onayi yok (ETIKET2_ONAY={beklenen} gerekli)")
        if not a.alan:
            raise SystemExit("DUR: --alan gerekli")
        if ids or bool(a.pilot_yaz) == bool(a.parti):
            raise SystemExit("DUR: yazimda hedef yalniz --pilot-yaz ya da --parti K (--ids yalniz --oku)")
        # Merkez 11 Ara ORTA-2: RU onayindan once yalniz EN etiket; tam = EN + 9 dilin hepsi tek geciste, RU onayi sabitle
        diller = list(DILLER) if a.alan == "tam" else []
        if a.alan == "tam" and (ru_onay_sha(plan) != RU_ONAY_SABIT or os.environ.get("ETIKET2_RU_ONAY") != RU_ONAY_SABIT):
            raise SystemExit("DUR: tam yazim icin plan RU bolumu ve ETIKET2_RU_ONAY onayli RU_ONAY_SABIT ile ayni degil (Serdar + Lena onayi)")
        if a.pilot_yaz:
            hedef = list(plan["pilot"])
        else:
            pilot_kaydi_dogrula(a.pilot_kayit, plan, a.plan_sha, a.alan, diller)
            hedef = hedef_ids(plan, parti=a.parti)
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
    satir = yaz(api, shop, plan, hedef, a.alan, diller, a.out, parti=bool(a.parti))
    hata = any(s["durum"].startswith("FAIL") for s in satir)
    if a.pilot_yaz and not hata:
        Path(a.out, "PILOT_KAYIT.json").write_text(json.dumps(dict(plan_sha=a.plan_sha, alan=a.alan, ilanlar=hedef, fail=0, satir=satir),
                                                              ensure_ascii=False, indent=1), encoding="utf-8")
    if hata:
        sys.exit(1)


if __name__ == "__main__":
    main()
