#!/usr/bin/env python3
"""YAYINDAKI 91 POSTERIN hazirlik suresi 4-7 yerine 5-10 is gunu (Serdar 24 Ara 2026 15:39 karti: "Yazilar + sure 5-10 is gunu"; yol: Merkez 24 Ara 15:43).
91 = 78 cift poster (data/pod/pod78_ids.csv) + 12 tek burc + 4647046047 (istedigin iki burc). Iki adim, ikisi de ayri Serdar onayi:

  --mod kuru       : SALT OKUMA. Tanimlar, magazanin her durumundaki ilanlar, deneme ilaninin tam hali. Beklenmeyen bir ilan 4-7 kullaniyorsa DUR.
  --mod dene       : --confirm HAZIRLIK_DENE. YALNIZ deneme ilani (DENEME): envanteri oldugu gibi, yalniz hazirlik tanimi 5-10 olarak yazilir.
  --mod tanim      : --confirm HAZIRLIK_TANIM. Posterlerin ortak 4-7 tanimi (POSTER_TANIM) TEK istekle 5-10 olur; hicbir ilana dokunulmaz.
                     --yedek (denemeden onceki ONCE_DENEME.json) gerekir: deneme ilani 5-10 degilse ya da yedege gore bozulmussa calismaz. Etsy reddederse hicbir sey degismez.
GERI DONUS: --mod tanim-geri (--confirm HAZIRLIK_TANIM_GERI): ayni tanim yeniden 4-7. --mod dene-geri (--confirm HAZIRLIK_DENE_GERI,
--yedek ONCE_DENEME.json): deneme ilaninin envanteri yedekteki haline doner. Geri kipleri magaza dagilimi beklenmedik olsa da calisir (yalniz uyarir).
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
CONFIRM = {"dene": "HAZIRLIK_DENE", "dene-geri": "HAZIRLIK_DENE_GERI", "tanim": "HAZIRLIK_TANIM", "tanim-geri": "HAZIRLIK_TANIM_GERI"}
ALAN = ("state", "title", "description", "tags", "materials", "price", "shipping_profile_id", "return_policy_id", "shop_section_id", "listing_type", "taxonomy_id", "has_variations")
TUR, BEKLE_SN = 6, 15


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
    """Tek izinli PUT -> (hata yazisi ya da "", kesin ret mi). Cevap kaybolmus olabilir: sonucu geri okuma soyler."""
    api.izin = ("PUT", yol, data, json_body)
    try:
        api._call("PUT", yol, data=data, json_body=json_body)
        return "", False
    except (SystemExit, Exception) as e:  # noqa: BLE001
        E.log(f"::warning::yazim cevabi: {type(e).__name__}: {str(e)[:300]}")
        return str(e)[:300] or type(e).__name__, isinstance(e, SystemExit) and (E.istek_islenmedi(e) or " -> 409:" in str(e))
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


def dagilim_denetle(M, hedef, yazilmamis, yazilmis=frozenset()):
    """yazilmamis: bu ilanlar hala 4-7 olmali; baska HICBIR ilan (hangi durumda olursa olsun) 4-7 olmamali. -> hata listesi"""
    d47 = {k for k, v in M.items() if v["sure"] == list(ESKI_GUN)}
    h = [f"{k}: yayinda degil ({(M.get(k) or {}).get('state')})" for k in sorted(hedef) if (M.get(k) or {}).get("state") != "active" or M[k]["listing_type"] != "physical"]
    h += [f"{k}: hedefte ama 4-7 degil {M[k]['sure']}" for k in sorted(yazilmamis - d47) if k in M]
    h += [f"{k}: 5-10 olmaliydi {M[k]['sure']}" for k in sorted(yazilmis) if k in M and M[k]["sure"] != list(GUN)]
    return h + [f"{k}: hedefte degil ama 4-7 kullaniyor ({M[k]['state']}, {str(M[k]['title'])[:40]})" for k in sorted(d47 - yazilmamis)]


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
    """dene kosusunun ONCE_DENEME.json'i: bu ilan ve hala POSTER_TANIM'a bagli hali olmali."""
    if not yol or not Path(yol).is_file():
        dur("--yedek (denemeden onceki ONCE_DENEME.json) gerekir")
    X = json.loads(Path(yol).read_text(encoding="utf-8"))
    if str(X["ilan"].get("listing_id")) != DENEME or {p["hz"] for p in imza(X["envanter"])["urun"]} != {POSTER_TANIM}:
        dur("yedek deneme ilaninin yazimdan onceki hali degil")
    return X


SABIT_ALAN = ("title", "tags", "materials", "shipping_profile_id", "return_policy_id", "shop_section_id")          # yedekle karsilastirilan ilan alanlari


def yedek_farki(Y, Y0, no, sure):
    """Deneme ilani (Y) yedekteki (Y0) gibi mi, yalniz 'no' tanimina bagli ve suresi 'sure' mi -> fark listesi. Stok haric: arada satis olabilir."""
    stoksuz = lambda I: dict(I, urun=[{k: v for k, v in p.items() if k != "adet"} for p in I["urun"]])     # noqa: E731
    a, b = sabit(Y0), sabit(Y)
    f = [] if Y["ilan"].get("state") == "active" else [f"durum {Y['ilan'].get('state')}"]
    f += [] if stoksuz(imza(Y["envanter"])) == stoksuz(bagli(imza(Y0["envanter"]), no)) else ["envanter"]
    f += [k for k in a if k != "ilan" and a[k] != b[k]] + [f"ilan.{k}" for k in SABIT_ALAN if a["ilan"].get(k) != b["ilan"].get(k)]
    return f + ([] if ilan_suresi(Y) == list(sure) else [f"ilan suresi {ilan_suresi(Y)}"])


def dene(api, shop, no, out, Y0=None):
    """Deneme ilanini 5-10 tanimina ('no') baglar; Y0 (yedek) verilirse envanteri yedekteki haline getirir."""
    X = L_.oku(api, shop, DENEME)
    if Y0 is None:
        L_.ilan_denetle(X["ilan"], DENEME, shop, "deneme ilani")
    elif str(X["ilan"].get("shop_id")) != str(shop) or X["ilan"].get("state") == "draft":
        dur("deneme ilani bu magazanin degil ya da taslak")
    kaydet(out, "ONCE_DENEME.json" if Y0 is None else "GERI_ONCESI_DENEME.json", X)
    if Y0 is None:
        I = imza(X["envanter"])
        if {p["hz"] for p in I["urun"]} != {POSTER_TANIM}:
            dur(f"deneme ilaninin hazirlik tanimi beklenen degil: {sorted({p['hz'] for p in I['urun']})}")
        hedef, sure, temel = bagli(I, no), list(GUN), X
    else:                                              # canli hal bozuk bicimde olsa da yedek yazilir
        hedef, sure, temel = imza(Y0["envanter"]), list(ESKI_GUN), Y0
    (hata, _), sorun = gonder(api, f"/listings/{DENEME}/inventory", json_body=govde(hedef)), ["okunamadi"]
    for i in range(TUR):
        i and time.sleep(BEKLE_SN)
        try:
            Y = L_.oku(api, shop, DENEME)
            a, b = sabit(X), sabit(Y)
            t = sabit(temel)
            a.update({k: v for k, v in t.items() if k != "ilan"})          # geri donuste olcu yedek: metin, kutu, ozellik, renk-gorsel bagi
            a["ilan"].update({k: t["ilan"].get(k) for k in (*SABIT_ALAN, "price", "quantity", "skus", "has_variations") if k in a["ilan"]})      # fiyat, adet, sku envanterden turer
            sorun = [k for k in a if k != "ilan" and a[k] != b[k]] + [f"ilan.{k}" for k in sorted({*a["ilan"], *b["ilan"]}) if a["ilan"].get(k) != b["ilan"].get(k)]
            sorun += [] if imza(Y["envanter"]) == hedef else ["envanter"]
            sorun += [] if ilan_suresi(Y) == sure else [f"ilan suresi {ilan_suresi(Y)}"]
            kaydet(out, "SONRA_DENEME.json", Y)
        except (SystemExit, Exception) as e:  # noqa: BLE001  tek kopuk okuma sonucu gizlemesin
            sorun = [f"geri okuma: {str(e)[:200]}"]
        if not sorun:
            if hata and ilan_suresi(X) == sure:        # okuma yazimdan once de boyleydi: bayat olabilir, yazildigi kanitlanmadi
                dur(f"BELIRSIZ: yazim istegi hata verdi ({hata}); ilan zaten {sure} okunuyordu, yeniden kosun")
            return "YAZILDI"
    dur(f"deneme ilani geri okuma FAIL: {sorun}; yazim cevabi {hata or 'sorunsuz'}. Geri donus: --mod dene-geri --yedek <dene kosusunun ONCE_DENEME.json'i>")


def tanim_farki(T2, M2, T, M, gun, geri):
    """Tanim yazimindan sonraki farklar. Geri donuste yalniz bizim tanim ve yayindaki posterlerin suresi aranir; ileride ek olarak baska hicbir tanim ve ilan degismemis olmali."""
    posterler = hedefler() - {DENEME}
    E.log(f"  geri okuma: {sum((M2.get(k) or {}).get('sure') == list(gun) for k in posterler)} / {len(posterler)} poster {gun[0]}-{gun[1]}")
    f = [] if T2.get(POSTER_TANIM) == ("made_to_order", *gun) else [f"poster tanimi {T2.get(POSTER_TANIM)}"]
    f += [f"{k}: sure {M2[k]['sure']}" for k in sorted(posterler) if (M2.get(k) or {}).get("state") == "active" and M2[k]["sure"] != list(gun)]
    if geri:
        return f or ([] if any((M2.get(k) or {}).get("state") == "active" for k in posterler) else ["yayinda hic poster okunmadi"])
    f += [] if {k: v for k, v in T2.items() if k != POSTER_TANIM} == {k: v for k, v in T.items() if k != POSTER_TANIM} else [f"oteki tanimlar {T2}"]
    for k in sorted({*M, *M2}):
        a, b = (dict(x.get(k) or {}) for x in (M, M2))
        if k in posterler:
            a.pop("sure", None), b.pop("sure", None)
        f += [f"{k}: {sorted(x for x in {*a, *b} if a.get(x) != b.get(x))}"] if a != b else []
    return f


def tanim_yaz(api, shop, T, M, gun, out, geri):
    """POSTER_TANIM'in suresini 'gun' yapar; ilanlara yazmaz."""
    T2, sorun = None, ["okunamadi"]
    hata, ret = gonder(api, f"/shops/{shop}/readiness-state-definitions/{POSTER_TANIM}", data=H.tanim_govde(gun))
    for i in range(TUR):
        i and time.sleep(BEKLE_SN)
        try:
            T2 = H.tanimlar(api, shop)
            if T2 == T and ret:
                break
            M2 = tara(api, shop)
            kaydet(out, "SONRA_MAGAZA.json", dict(tanimlar=T2, ilanlar=M2))
            sorun = tanim_farki(T2, M2, T, M, gun, geri)
        except (SystemExit, Exception) as e:  # noqa: BLE001
            sorun = [f"geri okuma: {str(e)[:200]}"]
        if not sorun:
            if hata and T[POSTER_TANIM][1:] == gun:
                dur(f"BELIRSIZ: yazim istegi hata verdi ({hata}); tanim zaten {gun} okunuyordu, yeniden kosun")
            return "YAZILDI"
    if ret and T2 == T:
        dur(f"Etsy tanim degisikligini reddetti, hicbir sey degismedi: {hata}")
    dur(f"geri okuma FAIL ({len(sorun)}): {sorun[:8]}; yazim cevabi {hata or 'sorunsuz'}. Geri donus: --mod tanim-geri; yedek ONCE_MAGAZA.json")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mod", required=True, choices=["kuru", *CONFIRM])
    ap.add_argument("--confirm", default="")
    ap.add_argument("--yedek", default="", help="dene, tanim, dene-geri (kuru: istege bagli): denemeden onceki ONCE_DENEME.json")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    if a.mod != "kuru" and a.confirm != CONFIRM[a.mod]:
        dur(f"--mod {a.mod} icin --confirm {CONFIRM[a.mod]}")
    hedef, geri = hedefler(), a.mod.endswith("-geri")
    Y0 = yedek_oku(a.yedek) if a.mod in ("dene", "dene-geri", "tanim") or (a.mod == "kuru" and a.yedek) else None
    key, sec, shop = (os.environ[k] for k in ("ETSY_API_KEY", "ETSY_SHARED_SECRET", "ETSY_SHOP_ID"))
    E.mask(key)
    E.mask(sec)
    store = E.TokenStore(os.environ["TOKEN_FILE"], key, sec)
    if store.needs_refresh():
        store.refresh()
    api = Istemci(store)
    T = H.tanimlar(api, shop)
    no, poster = H.tanim_bul(T, GUN), T.get(POSTER_TANIM)
    if not poster or poster[0] != "made_to_order" or (not geri and poster[1:] not in (ESKI_GUN, GUN)):
        dur(f"posterlerin ortak tanimi {POSTER_TANIM} beklenen gibi degil: {T}")
    if not geri and (not no or [k for k, v in T.items() if v[1:] == ESKI_GUN and k != POSTER_TANIM]):
        dur(f"hazirlik tanimlari beklenen gibi degil: {T}")
    try:
        M = tara(api, shop)
    except (SystemExit, Exception) as e:  # noqa: BLE001
        if not geri:
            raise
        E.log(f"::warning::magaza taranamadi, geri donus yine de surer: {str(e)[:200]}")
        M = {}
    kaydet(a.out, "ONCE_MAGAZA.json", dict(tanimlar=T, ilanlar=M))
    denendi = (M.get(DENEME) or {}).get("sure") == list(GUN)
    bitti = poster[1:] == GUN
    yazilmamis = set() if bitti else hedef - {DENEME} if denendi else hedef
    sorun = dagilim_denetle(M, hedef, yazilmamis, hedef - yazilmamis)
    E.log(f"poster tanimi {poster[1]}-{poster[2]} | 5-10 tanimi {no} | deneme ilani {(M.get(DENEME) or {}).get('sure')} | {len(M)} ilan okundu | kota {api.remaining}")
    if sorun and geri:
        E.log(f"::warning::geri donus: dagilim beklenen degil, yine de surer ({len(sorun)}): {sorun[:12]}")
    elif sorun:
        dur(f"dagilim beklenen degil ({len(sorun)}); hicbir sey yazilmadi: {sorun[:12]}")
    if a.mod == "tanim" and not denendi:
        dur("deneme ilani henuz 5-10 degil; once --mod dene ve canli sayfaya bakis")
    if Y0 and not geri:                                # bozuk biten bir deneme sonraki kosularda "zaten" ya da yeni yedek diye gecmesin
        fark = yedek_farki(L_.oku(api, shop, DENEME), Y0, *((no, GUN) if denendi else (POSTER_TANIM, ESKI_GUN)))
        if fark:
            dur(f"deneme ilani yedege gore farkli: {fark}; hicbir sey yazilmadi. Once farkin nedeni bulunur (elle degisiklik ise dene-geri yapilmaz, fiyati eskiye dondurur)")
        E.log("deneme ilani yedekle ayni")
    if a.mod == "kuru":
        X = L_.oku(api, shop, DENEME)
        I = imza(X["envanter"])
        kaydet(a.out, "ONCE_DENEME.json", X)
        kaydet(a.out, "PLAN.json", dict(deneme=DENEME, govde=govde(bagli(I, no)), simdi=sorted({p["hz"] for p in I["urun"]}), tanim=H.tanim_govde(GUN), kalan_kota=api.remaining))
        E.log(f"KURU PASS: 91 poster dogru | deneme ilaninda {len(I['urun'])} secenek, tanim {sorted({p['hz'] for p in I['urun']})} | kota {api.remaining}")
        return 0
    gerek = (TUR + 1) * max(api.calls, 8) + 10 + E.KOTA_SINIRI          # yedek okuma + yazim denemeleri + TUR kez geri okuma (tarama kac istekse o kadar)
    if api.remaining is None or int(api.remaining) < gerek:
        dur(f"kalan kota {api.remaining} < {gerek}; hicbir sey yazilmadi")
    if a.mod == "dene":
        sonuc = "ZATEN" if denendi else dene(api, shop, no, a.out)
    elif a.mod == "dene-geri":
        if bitti:
            dur("ortak tanim 5-10; once tanim-geri")
        sonuc = dene(api, shop, no, a.out, Y0)
    else:                                              # geri donus her zaman yazar: bayat okuma "zaten" dedirtmesin
        sonuc = "ZATEN" if a.mod == "tanim" and bitti else tanim_yaz(api, shop, T, M, ESKI_GUN if geri else GUN, a.out, geri)
    kaydet(a.out, "SONUC.json", dict(mod=a.mod, sonuc=sonuc, kalan_kota=api.remaining))
    E.log(f"SONUC PASS: {a.mod} {sonuc} | kota {api.remaining}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
