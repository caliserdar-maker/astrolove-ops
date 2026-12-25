#!/usr/bin/env python3
"""YAYINDAKI 91 POSTERIN hazirlik suresi 4-7 yerine 5-10 is gunu (Serdar 24 Ara 2026 15:39 karti: "Yazilar + sure 5-10 is gunu"; yol: Merkez 24 Ara 15:43).
91 = 78 cift poster (data/pod/pod78_ids.csv) + 12 tek burc + 4647046047 (istedigin iki burc). Deneme ilani (DENEME) 24 Ara'da ayri yazildi; 90 poster kaldi.
Etsy ayni sureden ikinci tanima izin vermiyor (409, kosu 51659722276). Gun degeri en cok 10 olabilir (400, kosu 51758818869): ara deger 6-10. Bu yuzden iki tanim yer degistirir (Merkez 24 Ara 20:21):

  --mod kuru       : SALT OKUMA. Tanimlar, magazanin her durumundaki ilanlar, dort canli ilanin tam hali. Beklenmeyen bir ilan bu iki tanimi kullaniyorsa DUR.
  --mod degis      : --confirm HAZIRLIK_DEGIS.
       1. SET_TANIM (5-10; yalniz CANLI ve TASLAK ilanlari kullanir) gecici olarak 6-10 olur.
       2. POSTER_TANIM (4-7; 90 poster) 5-10 olur. Etsy reddederse 1. adim geri alinir.
       3. CANLI ilanlar (ikili, uclu, basili takvim, Taurus) tek tek POSTER_TANIM'a baglanir: envanter oldugu gibi, yalniz hazirlik tanimi degisir.
       TASLAK ilanlara (kedi, kopek) DOKUNULMAZ: 6-10'de kalir, yayindan once hazirlik-taslak (yaz) onlari 5-10'a baglar.
     Yarim kalirsa yeniden kosulur, kaldigi yerden surer.
GERI DONUS: --mod degis-geri (--confirm HAZIRLIK_DEGIS_GERI): ayni adimlar tersine (posterler 4-7, setler kendi 5-10 taniminda). --mod dene-geri (--confirm HAZIRLIK_DENE_GERI,
--yedek ONCE_DENEME.json; degis-geri'den sonra): Taurus ilaninin envanteri denemeden onceki haline doner. Geri kipleri magaza dagilimi beklenmedik olsa da calisir (yalniz uyarir).
Her yazimdan once yedek (ONCE_*.json), sonra geri okuma: beklenen disinda hicbir alan degismemis. updateListing (metin, durum) hic kullanilmaz.
Ortam: ETSY_API_KEY, ETSY_SHARED_SECRET, ETSY_SHOP_ID, TOKEN_FILE."""
import argparse
import csv
import html
import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import hazirlik_taslak as H  # noqa: E402
import ilan_link_ekle as L_  # noqa: E402

A, E = H.A, H.E
dur, kaydet = A.dur, A.kaydet
POSTER_TANIM, GUN, ESKI_GUN = H.POSTER_TANIM, H.GUN, H.ESKI_GUN
DENEME = "4645349750"                                  # Taurus tek burc posteri
TEK = {"4645349750", "4645346526", "4644888251", "4644916468", "4644916944", "4644925989", "4644926433", "4644916250", "4644916692", "4644917222", "4644917676", "4644926621", "4647046047"}
CANLI = {"4647261837": "ikili set", "4647162792": "uclu set", "4647802592": "basili takvim", DENEME: "Taurus posteri"}
TASLAK = {"4647289776": "kedi", "4647293482": "kopek"}
SET_TANIM, ARA_GUN = 1546514302363, H.ARA_GUN
CONFIRM = {"degis": "HAZIRLIK_DEGIS", "degis-geri": "HAZIRLIK_DEGIS_GERI", "dene-geri": "HAZIRLIK_DENE_GERI"}
ALAN = ("state", "title", "description", "tags", "materials", "price", "shipping_profile_id", "return_policy_id", "shop_section_id", "listing_type", "taxonomy_id", "has_variations")
TUR, BEKLE_SN = 6, 15
GEREK, GEREK_DEVAM = 240, 120                           # tam degis ~80 istek (sahte magazada sayildi). Ilk yazimda arkadan geri donuse de hak kalsin; yarim is ve geri donus icin tahmin + taban


def hedefler():
    with open(Path(__file__).resolve().parents[2] / "data/pod/pod78_ids.csv", encoding="utf-8") as f:
        c = {r["listing_id"] for r in csv.DictReader(f)}
    if len(c) != 78 or c & TEK or len(TEK) != 13 or DENEME not in TEK:
        dur(f"hedef listesi 78 + 13 degil: {len(c)} + {len(TEK)}")
    return c | TEK


class Istemci(E.Etsy):
    """Izinli tek yazim: o an hazirlanan (yontem, yol, govde). Baska her yazim YASAK."""
    izin = None

    def _call(self, method, path, params=None, data=None, ok404=False, json_body=None, tek=False):
        m = str(method).upper()
        if m != "GET" and (params or self.izin is None or (m, path, data, json_body) != self.izin):
            raise SystemExit(f"YASAK yazma: {method} {path}")
        return super()._call(method, path, params=params, data=data, ok404=ok404, json_body=json_body, tek=tek)

    def post_file(self, path, files, data=None, tekrar=3):
        raise SystemExit(f"YASAK yazma: POST {path}")


def gonder(api, yol, data=None, json_body=None):
    """Tek izinli PUT -> hata yazisi ya da "". Cevap kaybolmus olabilir: sonucu geri okuma soyler."""
    api.izin = ("PUT", yol, data, json_body)
    try:
        api._call("PUT", yol, data=data, json_body=json_body)
        return ""
    except (SystemExit, Exception) as e:  # noqa: BLE001
        E.log(f"::warning::yazim cevabi: {type(e).__name__}: {str(e)[:300]}")
        return str(e)[:300] or type(e).__name__
    finally:
        api.izin = None


# ---------------------------------------------------------------- okuma
def tara(api, shop):
    """Magazanin her durumundaki ilanlar {no: ALAN + sure}; kesik ya da okunamayan listede DUR."""
    out = {}
    for st in A.DURUMLAR:
        n = 0
        while True:
            j = api.get(f"/shops/{shop}/listings", params={"state": st, "limit": 100, "offset": n}) or {}
            r, toplam = j.get("results"), j.get("count")
            if not isinstance(r, list) or not isinstance(toplam, int):
                dur(f"{st} listesi okunamadi")
            for x in r:
                out[str(x["listing_id"])] = dict({k: x.get(k) for k in ALAN}, state=st, sure=[x.get("processing_min"), x.get("processing_max")])
            n += len(r)
            if len(r) < 100:
                break
        if n != toplam:
            dur(f"{st} listesi kesik okundu: {n} / {toplam}")
    return out


def beklenen_sure(T, bagli_no=None):
    """{ilan no: kabul edilen sureler}. bagli_no verilirse CANLI ilanlar o tanimda olmali, verilmezse iki tanimdan birinde."""
    p, y = list(T[POSTER_TANIM][1:]), list(T[SET_TANIM][1:])
    return {**{k: [p] for k in hedefler() - {DENEME}}, **{k: [p, y] if bagli_no is None else [list(T[bagli_no][1:])] for k in CANLI}, **{k: [p, y] for k in TASLAK}}


def dagilim_denetle(M, T):
    """Iki tanimi YALNIZ bilinen ilanlar kullanmali; posterler ve CANLI yayinda, TASLAK (kedi, kopek) posterler yazilana kadar taslak olmali. -> hata listesi"""
    B, h = beklenen_sure(T), []
    for k in sorted(B):
        v = M.get(k) or {}
        durum = ("active",) if k not in TASLAK else ("draft", "active") if T[POSTER_TANIM][1:] == GUN else ("draft",)      # yayindaki kedi 6-10'de kalirdi: ona gore plan yok
        if v.get("state") not in durum or v.get("listing_type") != "physical" or v.get("sure") not in B[k]:
            h.append(f"{k}: {durum}, sure {B[k]} beklenir; okunan {v.get('state')} {v.get('listing_type')} {v.get('sure')}")
    iki = [list(T[n][1:]) for n in (POSTER_TANIM, SET_TANIM)]
    return h + [f"{k}: listede yok ama sure {v['sure']} ({v['state']}, {str(v['title'])[:40]})" for k, v in sorted(M.items()) if k not in B and v["sure"] in iki]


def imza(inv):
    """Envanterin tamami, urun / teklif numaralari haric: sirasi, ozellik ve deger numaralari, SKU, fiyat, adet, acik, hazirlik.
    Etsy degerleri HTML kodlu verir (8×10&quot;): cozulur, yoksa geri yazarken iki kez kodlanir."""
    P = []
    for p in inv.get("products") or []:
        o = p.get("offerings") or []
        if p.get("is_deleted") or len(o) != 1 or o[0].get("is_deleted") or not o[0].get("readiness_state_id"):
            dur("envanter bicimi beklenen degil (tek teklif, hazirlik tanimli)")
        P.append(dict(oz=[[v["property_id"], v.get("property_name"), v.get("scale_id"), v.get("value_ids"), [html.unescape(x) for x in v.get("values") or []]] for v in p.get("property_values") or []], sku=p.get("sku") or "",
                      fiyat=A.fiyat(o[0]["price"]), adet=o[0]["quantity"], acik=o[0]["is_enabled"], hz=int(o[0]["readiness_state_id"])))
    if not P or inv.get("readiness_state_on_property"):
        dur("envanter bos ya da hazirlik bir secenege bagli")
    return dict(urun=P, **{k: sorted(inv.get(k) or []) for k in ("price_on_property", "quantity_on_property", "sku_on_property")})


def govde(I):
    """Imzadaki envanterin yazim govdesi. Deger numaralari korunur (renk-gorsel bagi onlara bagli; kalip: by78_kargo_sku_aciklama)."""
    return dict(products=[dict(sku=p["sku"], property_values=[{k: v for k, v in zip(("property_id", "property_name", "scale_id", "value_ids", "values"), o, strict=True) if v is not None} for o in p["oz"]],
                               offerings=[dict(price=p["fiyat"], quantity=p["adet"], is_enabled=p["acik"], readiness_state_id=p["hz"])]) for p in I["urun"]],
                **{k: I[k] for k in ("price_on_property", "quantity_on_property", "sku_on_property")})


def bagli(I, no):
    return dict(I, urun=[dict(p, hz=no) for p in I["urun"]])


def sabit(X):
    """Ilanin hazirlik suresi ve envanter numaralari disindaki her seyi (envanter ayrica imza ile karsilastirilir)."""
    s = L_.sabit(X)
    s.pop("envanter")
    s["aciklama"] = X["ilan"].get("description")
    for k in ("processing_min", "processing_max", "readiness_state_id"):
        s["ilan"].pop(k, None)
    return s


# ---------------------------------------------------------------- yazim
def ilan_suresi(X):
    return [X["ilan"].get("processing_min"), X["ilan"].get("processing_max")]


def yedek_oku(yol):
    """Denemeden onceki ONCE_DENEME.json: bu ilan ve hala POSTER_TANIM'a bagli hali olmali."""
    if not yol or not Path(yol).is_file():
        dur("--yedek (denemeden onceki ONCE_DENEME.json) gerekir")
    X = json.loads(Path(yol).read_text(encoding="utf-8"))
    if str(X["ilan"].get("listing_id")) != DENEME or {p["hz"] for p in imza(X["envanter"])["urun"]} != {POSTER_TANIM}:
        dur("yedek deneme ilaninin yazimdan onceki hali degil")
    return X


SABIT_ALAN = ("title", "tags", "materials", "shipping_profile_id", "return_policy_id", "shop_section_id")          # geri donuste olcu yedek


def envanter_yaz(api, shop, lid, X, hedef, sure, temel, out):
    """Ilanin envanterini 'hedef' yapar, sonra butun ilani geri okur. X: yazimdan onceki hal; temel: envanter disi olcu (ileri yazimda X, geri donuste yedek)."""
    hata, sorun = gonder(api, f"/listings/{lid}/inventory", json_body=govde(hedef)), ["okunamadi"]
    for i in range(TUR):
        i and time.sleep(BEKLE_SN)
        try:
            Y = L_.oku(api, shop, lid)
            a, b, t = sabit(X), sabit(Y), sabit(temel)
            a.update({k: v for k, v in t.items() if k != "ilan"})
            a["ilan"].update({k: t["ilan"].get(k) for k in (*SABIT_ALAN, "price", "quantity", "skus", "has_variations") if k in a["ilan"]})      # fiyat, adet, sku envanterden turer
            sorun = [k for k in a if k != "ilan" and a[k] != b[k]] + [f"ilan.{k}" for k in sorted({*a["ilan"], *b["ilan"]}) if a["ilan"].get(k) != b["ilan"].get(k)]
            sorun += [] if imza(Y["envanter"]) == hedef else ["envanter"]
            sorun += [] if ilan_suresi(Y) == list(sure) else [f"ilan suresi {ilan_suresi(Y)}"]
            kaydet(out, f"SONRA_{lid}.json", Y)
        except (SystemExit, Exception) as e:  # noqa: BLE001  tek kopuk okuma sonucu gizlemesin
            sorun = [f"geri okuma: {str(e)[:200]}"]
        if not sorun:
            return hata
    dur(f"{lid} geri okuma FAIL: {sorun}; yazim cevabi {hata or 'sorunsuz'}; yedek ONCE_{lid}.json")


def bagla(api, shop, lid, no, sure, out, geri=False):
    """Ilani 'no' tanimina baglar; zaten bagliysa yazmaz. Taslaga hic yazilmaz; geri donuste kapanmis ilan da baglanir."""
    X = L_.oku(api, shop, lid)
    if not geri:
        L_.ilan_denetle(X["ilan"], lid, shop, CANLI[lid])
    elif str(X["ilan"].get("listing_id")) != lid or str(X["ilan"].get("shop_id")) != str(shop) or X["ilan"].get("state") == "draft":
        dur(f"{lid}: bu magazanin degil ya da taslak")
    kaydet(out, f"ONCE_{lid}.json", X)
    I = imza(X["envanter"])
    hz = {p["hz"] for p in I["urun"]}
    if hz == {no} and ilan_suresi(X) == list(sure):
        return "ZATEN"
    if len(hz) != 1 or not hz <= {POSTER_TANIM, SET_TANIM}:
        dur(f"{lid}: hazirlik tanimi beklenen degil: {sorted(hz)}")
    envanter_yaz(api, shop, lid, X, bagli(I, no), sure, X, out)
    return "YAZILDI"


def dene_geri(api, shop, out, Y0):
    """Deneme ilaninin envanteri yedekteki haline doner; canli hal bozuk bicimde olsa da yazilir."""
    X = L_.oku(api, shop, DENEME)
    if str(X["ilan"].get("shop_id")) != str(shop) or X["ilan"].get("state") == "draft":
        dur("deneme ilani bu magazanin degil ya da taslak")
    kaydet(out, f"ONCE_{DENEME}.json", X)
    hata = envanter_yaz(api, shop, DENEME, X, imza(Y0["envanter"]), ESKI_GUN, Y0, out)
    if hata and ilan_suresi(X) == list(ESKI_GUN):      # okuma yazimdan once de boyleydi: bayat olabilir, yazildigi kanitlanmadi
        dur(f"BELIRSIZ: yazim istegi hata verdi ({hata}); ilan zaten 4-7 okunuyordu, yeniden kosun")
    return "YAZILDI"


def tanim_degis(api, shop, T, no, gun):
    """Bir tanimin suresini degistirir -> yeni tanimlar. Yalniz o tanim degismis olmali. Olmadiysa SystemExit."""
    B = {**T, no: ("made_to_order", *gun)}
    hata = gonder(api, f"/shops/{shop}/readiness-state-definitions/{no}", data=H.tanim_govde(gun))
    T2 = None
    for i in range(TUR):
        i and time.sleep(BEKLE_SN)
        try:
            T2 = H.tanimlar(api, shop)
        except (SystemExit, Exception) as e:  # noqa: BLE001
            hata = f"{hata} | geri okuma: {str(e)[:200]}"
        if T2 == B:
            E.log(f"TANIM {no}: {gun[0]}-{gun[1]} | kota {api.remaining}")
            return T2
    raise SystemExit(f"tanim {no} {gun[0]}-{gun[1]} olmadi: {hata or 'cevap sorunsuz'}; okunan {T2}")


def yer_degistir(api, shop, T, geri):
    """Iki tanim ayni anda 5-10 olamaz: once 5-10 olan ayrilir, sonra oteki 5-10 olur. Ikincisi olmazsa birincisi 5-10'a doner
    (geri donuste yalniz birincisi bu kosuda degistiyse: posterler yanlis yone cevrilmesin)."""
    (ilk, ilk_gun), son = ((POSTER_TANIM, ESKI_GUN), SET_TANIM) if geri else ((SET_TANIM, ARA_GUN), POSTER_TANIM)
    if T[son][1:] == GUN:
        return T
    degisti = T[ilk][1:] != ilk_gun
    if degisti:
        T = tanim_degis(api, shop, T, ilk, ilk_gun)
    try:
        return tanim_degis(api, shop, T, son, GUN)
    except SystemExit as e:
        neden = str(e)
    if geri and not degisti:
        dur(f"set tanimi 5-10 olmadi; bu kosuda hicbir sey degismedi, yeniden kosun: {neden}")
    E.log(f"::warning::{neden}; ilk adim geri aliniyor")
    try:
        tanim_degis(api, shop, T, ilk, GUN)
    except SystemExit as e:
        dur(f"IKINCI ADIM OLMADI VE ILK ADIM GERI ALINAMADI: {neden} | {e}. Yeniden: ayni kip ya da oteki yon")
    dur(f"ikinci adim olmadi, ilk adim geri alindi; hicbir ilanin suresi degismedi: {neden}")


def son_okuma(api, shop, T, M, no, out, geri):
    """Butun magaza: bizim ilanlar beklenen surede; ileride ek olarak baska hicbir tanim, ilan ve alan degismemis."""
    B, sorun = beklenen_sure(T, no), ["okunamadi"]
    for i in range(TUR):
        i and time.sleep(BEKLE_SN)
        try:
            T2, M2 = H.tanimlar(api, shop), tara(api, shop)
            kaydet(out, "SONRA_MAGAZA.json", dict(tanimlar=T2, ilanlar=M2))
            sorun = [] if T2 == T else [f"tanimlar {T2}"]
            sorun += [f"{k}: sure {(M2.get(k) or {}).get('sure')}" for k in sorted(B) if (M2.get(k) or {}).get("sure") not in B[k] and not (geri and k not in M2)]
            sorun += [f"{TASLAK[k]} {k}: yayinda ama sure {M2[k]['sure']}" for k in TASLAK if (M2.get(k) or {}).get("state") == "active" and M2[k]["sure"] != list(GUN)]
            if geri:
                sorun += [] if any((M2.get(k) or {}).get("state") == "active" for k in B) else ["yayinda hic poster okunmadi"]
            else:
                for k in sorted({*M, *M2}):
                    a, b = (dict(x.get(k) or {}) for x in (M, M2))
                    if k in B:
                        a.pop("sure", None), b.pop("sure", None)
                    sorun += [f"{k}: {sorted(x for x in {*a, *b} if a.get(x) != b.get(x))}"] if a != b else []
        except (SystemExit, Exception) as e:  # noqa: BLE001
            sorun = [f"geri okuma: {str(e)[:200]}"]
        if not sorun:
            E.log(f"  geri okuma: {len(hedefler() - {DENEME})} poster {T[POSTER_TANIM][1:]}, {len(CANLI)} canli ilan {GUN}, {len(TASLAK)} taslak {T[SET_TANIM][1:]}, {len(M2)} ilan")
            return
    dur(f"geri okuma FAIL ({len(sorun)}): {sorun[:8]}. Yeniden kosun ya da --mod degis-geri; yedek ONCE_MAGAZA.json")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mod", required=True, choices=["kuru", *CONFIRM])
    ap.add_argument("--confirm", default="")
    ap.add_argument("--yedek", default="", help="dene-geri: denemeden onceki ONCE_DENEME.json")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    if a.mod != "kuru" and a.confirm != CONFIRM[a.mod]:
        dur(f"--mod {a.mod} icin --confirm {CONFIRM[a.mod]}")
    geri = a.mod.endswith("-geri")
    Y0 = yedek_oku(a.yedek) if a.mod == "dene-geri" else None
    key, sec, shop = (os.environ[k] for k in ("ETSY_API_KEY", "ETSY_SHARED_SECRET", "ETSY_SHOP_ID"))
    E.mask(key)
    E.mask(sec)
    store = E.TokenStore(os.environ["TOKEN_FILE"], key, sec)
    if store.needs_refresh():
        store.refresh()
    api = Istemci(store)
    T = H.tanimlar(api, shop)
    if any(T.get(n, ("",))[0] != "made_to_order" for n in (POSTER_TANIM, SET_TANIM)) or T[SET_TANIM][1:] not in (GUN, ARA_GUN) or T[POSTER_TANIM][1:] not in (ESKI_GUN, GUN):
        dur(f"iki hazirlik tanimi beklenen gibi degil: {T}")
    try:
        M = tara(api, shop)
    except (SystemExit, Exception) as e:  # noqa: BLE001
        if not geri:
            raise
        E.log(f"::warning::magaza taranamadi, geri donus yine de surer: {str(e)[:200]}")
        M = {}
    kaydet(a.out, "ONCE_MAGAZA.json", dict(tanimlar=T, ilanlar=M))
    sorun = dagilim_denetle(M, T)
    E.log(f"poster tanimi {T[POSTER_TANIM][1:]} | set tanimi {T[SET_TANIM][1:]} | {len(M)} ilan okundu | kota {api.remaining}")
    devam = geri or T[POSTER_TANIM][1:] == GUN          # posterler yazilmis: sapma kalan ilanlari 6-10'de bekletmesin
    if sorun and devam and a.mod != "kuru":
        E.log(f"::warning::dagilim beklenen degil, is yine de surer ({len(sorun)}): {sorun[:12]}")
    elif sorun:
        dur(f"dagilim beklenen degil ({len(sorun)}); hicbir sey yazilmadi: {sorun[:12]}")
    if a.mod == "kuru":
        for lid, ad in CANLI.items():
            X = L_.oku(api, shop, lid)
            L_.ilan_denetle(X["ilan"], lid, shop, ad)
            I = imza(X["envanter"])
            kaydet(a.out, f"ONCE_{lid}.json", X)
            kaydet(a.out, f"GOVDE_{lid}.json", govde(bagli(I, POSTER_TANIM)))
            E.log(f"  {lid} {ad}: {len(I['urun'])} secenek, tanim {sorted({p['hz'] for p in I['urun']})}, sure {ilan_suresi(X)}")
        E.log(f"KURU PASS: dagilim dogru | kota {api.remaining}")
        return 0
    gerek = GEREK_DEVAM if devam else GEREK
    if api.remaining is None or int(api.remaining) < gerek:
        dur(f"kalan kota {api.remaining} < {gerek}; hicbir sey yazilmadi")
    if a.mod == "dene-geri":
        if T[POSTER_TANIM][1:] != ESKI_GUN:
            dur("poster tanimi 4-7 degil; once degis-geri")
        sonuc = dene_geri(api, shop, a.out, Y0)
    else:
        no, sonuc = SET_TANIM if geri else POSTER_TANIM, {}
        if not geri:                                   # envanterlerden biri yazilamaz bicimdeyse tanimlara hic dokunulmasin
            for lid in CANLI:
                hz = {p["hz"] for p in imza(api.get(f"/listings/{lid}/inventory"))["urun"]}
                if len(hz) != 1 or not hz <= {POSTER_TANIM, SET_TANIM}:
                    dur(f"{lid}: hazirlik tanimi beklenen degil: {sorted(hz)}; hicbir sey yazilmadi")
        T = yer_degistir(api, shop, T, geri)
        ilanlar = dict(CANLI)
        for lid, ad in TASLAK.items() if geri else ():             # sonradan ortak tanima baglanmis kedi / kopek 4-7'de kalmasin (zaten bagliysa bagla yazmaz)
            v = M.get(lid) or api.get(f"/listings/{lid}")
            if v.get("state") != "draft":
                ilanlar[lid] = ad
            else:
                E.log(f"::warning::{ad} {lid} taslak, ona yazilmaz; ortak tanima baglandiysa simdi 4-7: hazirlik-taslak yaz --urun {ad}")
        hatalar = []
        for lid, ad in ilanlar.items():
            try:
                sonuc[lid] = bagla(api, shop, lid, no, GUN, a.out, geri)
            except (SystemExit, Exception) as e:  # noqa: BLE001
                if not geri:
                    raise
                hatalar.append(f"{ad} {lid}: {str(e)[:300]}")          # geri donus: bir ilan oburlerini 4-7'de birakmasin
                continue
            E.log(f"  {lid} {ad}: {sonuc[lid]} | kota {api.remaining}")
        if hatalar:
            dur(f"geri donus {len(hatalar)} ilanda olmadi, oburleri tamam: {hatalar}")
        son_okuma(api, shop, T, M, no, a.out, geri)
    kaydet(a.out, "SONUC.json", dict(mod=a.mod, sonuc=sonuc, kalan_kota=api.remaining))
    E.log(f"SONUC PASS: {a.mod} {sonuc} | kota {api.remaining}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
