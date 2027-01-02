#!/usr/bin/env python3
"""YAYINDAKI hazir dijital urunlerin Etsy KATEGORISI (taxonomy_id). Plan: kategori_yaz.json (Serdar 2 Oca 2027 18:16 TR "duzelt"). ETSY'YE YAZAR: yalniz plandaki ilanlar, yalniz kategori.
Kategori degisince Etsy'nin sildigi, yeni kategoride de gecerli ozellikler (renk, Occasion ...) eski degeriyle geri konur; baska ozellik eklenmez. Baslik, metin, etiket, fiyat, gorsel, dosya yazma yolu YOKTUR.

  --mod oku  : SALT OKUMA. Kategori agaci (ad = plandaki ad degilse DUR; Books ve Weddings dallari AGAC.json'a), raflarin ozellikleri (OZELLIK.json), ilan basina tam yedek (YEDEK.json) ve
               PLAN.json: kalacak ve silinecek ozellikler.
  --mod yaz  : --confirm KATEGORI_YAZ ve ayni kosuda alinmis YEDEK.json + OZELLIK.json. Ilan ilan: tam okuma yedekle ayni ve ilan yayinda ise tek PATCH, sonra tam geri okuma. Ilk ilan temiz degilse
               (90 sn sonraki ikinci bakis dahil) oburlerine gecilmez; her ilanda ilk farkta durulur.
  --mod geri : --confirm KATEGORI_GERI ve --eski-yedek (yazan kosunun YEDEK.json'u). Ayni yol, eski kategori ve yedekteki butun ozellikler.
Yarida kalan kosu yeniden baslatilirsa yeni kategorideki ilan yazilmaz; eksik ozelligi eski yedekten geri koymak icin ILK yazan kosunun yedegi --eski-yedek ile verilir.
Ilk deneme ayri kosu olarak (tek urun) yapilmaz: hepsi kosusu zaten once 1 ilan yazar; ayri yapilirsa geri alma urun urun gerekir.
Istek (N ilan): oku 1 + raf + 7N; yaz ilan basina 7 + 1 + 7, ozellik geri konursa en cok +3 + 7, sonda + 2. Ortam: ETSY_API_KEY, ETSY_SHARED_SECRET, ETSY_SHOP_ID, TOKEN_FILE."""
import argparse
import html
import json
import os
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import requests  # noqa: E402

import ilan_link_ekle as K  # noqa: E402  tam okuma (7 GET) ve karsilastirma; canlida denenmis

E, dur, kaydet = K.E, K.dur, K.kaydet
PLAN = json.loads(Path(__file__).with_name("kategori_yaz.json").read_text(encoding="utf-8"))
CONFIRM = {"yaz": "KATEGORI_YAZ", "geri": "KATEGORI_GERI"}
TUR, BEKLE_SN = 4, 5
DAL = ("Books", "Weddings")
ILAN_ISTEK, SORUN_PAYI = 27, 50                                       # bir ilanda olagan en cok 7 + 1 + 7 + 3 + 7 + 2; pay: yazimi oturmayan tek ilan (orada zaten durulur)
OTURMA_SN = dict(ilk=90, son=45)                                      # Etsy ozelligi gecikmeli silerse: ilk ilandan sonra ve kosu sonunda beklenip yeniden okunur


class Istemci(E.Etsy):
    """Izinli yazim: o an hazirlanan tek istek. Baska her yazim YASAK."""
    izin = None                                                      # (yontem, yol, govde)

    def _call(self, method, path, params=None, data=None, ok404=False, json_body=None, tek=False):
        if str(method).upper() != "GET" and (self.izin is None or (str(method).upper(), path, data) != self.izin or params or json_body is not None):
            raise SystemExit(f"YASAK yazma: {method} {path}")
        return super()._call(method, path, params=params, data=data, ok404=ok404, json_body=json_body, tek=tek)

    def post_file(self, path, files, data=None, tekrar=3):
        raise SystemExit(f"YASAK yazma: POST {path}")

    def yaz_tek(self, yontem, yol, veri):
        """-> hata metni ya da None; istek islenmis olabilir, sonucu geri okuma soyler."""
        self.izin = (yontem, yol, veri)
        try:
            (self.patch if yontem == "PATCH" else self.put)(yol, veri)
        except (SystemExit, requests.RequestException, ValueError) as e:
            return f"{type(e).__name__}: {str(e)[:250]}"
        finally:
            self.izin = None
        return None


def agac(j, yol=()):
    for n in j or []:
        y = (*yol, html.unescape(n.get("name") or ""))
        yield int(n["id"]), " > ".join(y)
        yield from agac(n.get("children"), y)


def ozellik(H):
    """Tam okumadan -> {ozellik no: dict(ad, no (sirali degerler), deger, olcek)}; bos kayit sayilmaz. Deger numarasi olmayan ozellik geri konamaz: DUR."""
    r = (H.get("ozellik") or {}).get("results")
    if not isinstance(r, list):
        dur("ozellik yaniti beklenen bicimde degil")
    out = {}
    for p in r:
        if not p.get("value_ids") and not p.get("values"):
            continue
        ids, ad = [int(v) for v in p.get("value_ids") or []], [html.unescape(str(v)) for v in p.get("values") or []]
        if not ids or len(ids) != len(ad):
            dur(f"ozellik {p.get('property_name')}: deger numarasi ve adi eslesmiyor")
        cift = sorted(zip(ids, ad))
        out[str(p["property_id"])] = dict(ad=html.unescape(p.get("property_name") or ""), no=[a for a, _ in cift], deger=[b for _, b in cift], olcek=p.get("scale_id"))
    return out


def imza(o):
    return {k: (v["no"], v["olcek"]) for k, v in o.items()}


def ayir(o, raf):
    """Yedekteki ozellikler -> (yeni rafta da gecerli olanlar, olmayanlar). raf: {ozellik no: dict(degerler=[...])}"""
    kal = {k: v for k, v in o.items() if k in raf and (not raf[k]["degerler"] or set(v["no"]) <= set(raf[k]["degerler"])) and (raf[k]["coklu"] or len(v["no"]) == 1)}
    return kal, {k: v for k, v in o.items() if k not in kal}


def raf_oku(api, no):
    r = (api.get(f"/seller-taxonomy/nodes/{no}/properties") or {}).get("results")
    if not isinstance(r, list):
        dur(f"raf {no}: ozellik listesi beklenen bicimde degil")
    return {str(p["property_id"]): dict(ad=html.unescape(p.get("name") or ""), zorunlu=bool(p.get("is_required")), coklu=bool(p.get("is_multivalued")), degerler=[int(v["value_id"]) for v in p.get("possible_values") or []],
                                        adlar=[html.unescape(v.get("name") or "") for v in p.get("possible_values") or []]) for p in r}


def urun_denetle(u, H):
    """Numara dogru urunun mu, hazir dijital mi, yayinda mi."""
    P, L = PLAN["ilanlar"][u], H["ilan"] or {}
    if str(L.get("listing_id")) != P["ilan"] or P["soz"] not in html.unescape(L.get("title") or "").lower():
        dur(f"{u} {P['ilan']}: numara ya da baslik beklenen urun degil")
    if L.get("state") != "active":
        dur(f"{u}: ilan yayinda degil ({L.get('state')}); yazilmaz, cunku guncelleme taslagi yayina alir")
    if (L.get("listing_type") or L.get("type")) != "download" or L.get("when_made") == "made_to_order" or not (H.get("dosya") or {}).get("results"):
        dur(f"{u}: dosyali hazir dijital ilan degil")
    if L.get("taxonomy_id") not in (PLAN["eski"], P["yeni"]):
        dur(f"{u}: kategori {L.get('taxonomy_id')} ne eski ne yeni")
    return L


def oku(api, shop, sec, out):
    """SALT OKUMA."""
    j = (api.get("/seller-taxonomy/nodes") or {}).get("results")
    tum = list(agac(j))
    ad = dict(tum)
    yanlis = {n: ad.get(int(n)) for n, y in PLAN["raflar"].items() if ad.get(int(n)) != y}
    kaydet(out, "AGAC.json", [x for x in tum if x[1].split(" > ")[0] in DAL and "Bearer" not in x[1]])       # "Ring Bearer" sir taramasina takilir
    if yanlis:
        dur(f"kategori adi plandaki degil: {yanlis}")
    raflar = {str(n): raf_oku(api, n) for n in [PLAN["eski"], *map(int, PLAN["raflar"])]}
    kaydet(out, "OZELLIK.json", raflar)
    Y, plan = {}, {}
    for u in sec:
        P = PLAN["ilanlar"][u]
        Y[u] = K.oku(api, shop, P["ilan"])
        kaydet(out, "YEDEK.json", Y)
        L, o = urun_denetle(u, Y[u]), ozellik(Y[u])
        kal, sil = ayir(o, raflar[str(P["yeni"])])
        eksik = [v["ad"] for k, v in raflar[str(P["yeni"])].items() if v["zorunlu"] and k not in kal]
        goster = lambda d: {v["ad"]: v["deger"] for v in d.values()}                     # noqa: E731
        plan[u] = dict(ilan=P["ilan"], baslik=html.unescape(L["title"]), bugun=ad.get(L["taxonomy_id"]), yeni=ad[P["yeni"]], kalacak=goster(kal), silinecek=goster(sil), yeni_raf_ozellikleri=[v["ad"] for v in raflar[str(P["yeni"])].values()],
                       durum="tamam" if L["taxonomy_id"] == P["yeni"] else "yazilacak", zorunlu_eksik=eksik)
        kaydet(out, "PLAN.json", plan)
        E.log(f"  {u} {P['ilan']}: {plan[u]['durum']} | {plan[u]['bugun']} -> {plan[u]['yeni']} | kalacak {plan[u]['kalacak']} | silinecek {plan[u]['silinecek']}{' | ZORUNLU EKSIK ' + str(eksik) if eksik else ''}")
    E.log(f"OKU {len(sec)} ilan | yazilacak {sum(p['durum'] == 'yazilacak' for p in plan.values())} | istek {api.calls} | kota {api.remaining}")
    if any(p["zorunlu_eksik"] for p in plan.values()):
        dur("yeni rafta zorunlu olup ilanda bulunmayan ozellik var: once Serdar'a")


def hepsi_fark(a, b):
    """K.farklar aciklamaya bakmaz; burada o da korunur."""
    return K.farklar(a, b) + (["ilan.description"] if a["ilan"].get("description") != b["ilan"].get("description") else [])


def baska_fark(a, b):
    """Kategori ve ozellikler disinda degisen her sey."""
    return [x for x in hepsi_fark(a, b) if x not in ("ilan.taxonomy_id", "ozellik")]


def geri_oku(api, shop, lid, H, hedef, kal, o, tam):
    """Hedef kategori + kalacak ozellikler gelene kadar en cok TUR okuma. -> (son okuma ya da None, sorunlar). tam=False: eksik ozellik sorun sayilmaz, 'eksik' olarak doner."""
    S, sorun = None, ["geri okunamadi"]
    for i in range(TUR):
        if i:
            time.sleep(BEKLE_SN)
        try:
            S = K.oku(api, shop, lid)
            c = ozellik(S)
        except (SystemExit, requests.RequestException, ValueError) as e:
            S, sorun = None, [f"geri okunamadi: {str(e)[:200]}"]
            continue
        sorun = [f"baska alan degisti: {x}" for x in baska_fark(H, S)]
        if S["ilan"].get("taxonomy_id") != hedef:
            sorun.append(f"kategori {S['ilan'].get('taxonomy_id')}")
        sorun += [f"beklenmeyen ozellik {v['ad']} {v['deger']}" for k, v in c.items() if k not in o or (k not in kal and imza({k: v}) != imza({k: o[k]}))]
        if tam:
            sorun += [f"ozellik eksik ya da farkli: {v['ad']}" for k, v in kal.items() if k not in c or imza({k: c[k]}) != imza({k: v})]
        if not sorun:
            break
    return S, sorun


def tek_yaz(api, shop, u, H, raf, hedef, eski_o=None):
    """-> dict(sonuc, ...). eski_o: eksik ozelligin alinacagi eski yedek (geri ya da yarim kalan yazim)."""
    lid = PLAN["ilanlar"][u]["ilan"]
    s = f"/shops/{shop}/listings/{lid}"
    S = K.oku(api, shop, lid)                                       # yazimdan hemen once: yayinda mi, yedekle ayni mi
    urun_denetle(u, S)
    if (f := hepsi_fark(H, S)):
        return dict(sonuc="DURDU", ayrinti=f"yedekten sonra degismis, yazilmadi: {f}")
    simdi = ozellik(S)
    o = {**(eski_o or {}), **simdi}
    kal, sil = ayir(o, raf)
    r = dict(eski=S["ilan"]["taxonomy_id"], yeni=hedef, silinen={}, geri_konan=[])
    if hedef == PLAN["eski"] and sil:
        return dict(r, sonuc="DURDU", ayrinti=f"eski rafta artik gecerli olmayan ozellik var, tam geri donulemez: {[v['ad'] for v in sil.values()]}; yazilmadi")
    if any("," in d for v in kal.values() for d in v["deger"]):
        return dict(r, sonuc="DURDU", ayrinti="adinda virgul olan ozellik degeri geri konamaz; yazilmadi")
    eksik = {k: v for k, v in kal.items() if imza({k: v}) != imza({k: simdi[k]} if k in simdi else {})}
    if S["ilan"]["taxonomy_id"] == hedef and not eksik:
        return dict(r, sonuc="ZATEN_TAMAM")
    hata = []
    if S["ilan"]["taxonomy_id"] != hedef:
        hata.append(api.yaz_tek("PATCH", s, {"taxonomy_id": hedef}))
        S, sorun = geri_oku(api, shop, lid, H, hedef, kal, o, tam=False)
        if S is None:
            return dict(r, sonuc="BELIRSIZ", ayrinti=f"kategori yazilmis OLABILIR; canli ilan yedekle karsilastirilmali. {sorun} {hata}")
        if S["ilan"].get("taxonomy_id") != hedef or S["ilan"].get("state") != "active":
            return dict(r, sonuc="FAIL", ayrinti=f"{sorun} {hata}")          # baska sorunda da once ozellikler geri konur: ilan yarim kalmasin; sorun asagida yine FAIL verir
    c = ozellik(S)
    for k, v in kal.items():
        if k not in c or imza({k: c[k]}) != imza({k: v}):
            veri = {"value_ids": ",".join(map(str, v["no"])), "values": ",".join(re.sub(r" \([^()]*\)$", "", d) for d in v["deger"])}          # parantezli ek gitmez (ozellik_yaz.gonderi, canli olcum)
            if v["olcek"] is not None:
                veri["scale_id"] = str(v["olcek"])
            hata.append(api.yaz_tek("PUT", f"{s}/properties/{k}", veri))
            r["geri_konan"].append(v["ad"])
    if r["geri_konan"] or (r["eski"] != hedef and sorun):
        S, sorun = geri_oku(api, shop, lid, H, hedef, kal, o, tam=True)
        if S is None or sorun:
            return dict(r, sonuc="FAIL" if S else "BELIRSIZ", ayrinti=f"kategori yazildi, geri okuma temiz degil: {sorun} {hata}")
        c = ozellik(S)
    r["silinen"] = {v["ad"]: v["deger"] for k, v in o.items() if k not in c}
    return dict(r, sonuc="PASS", ayrinti=[x for x in hata if x] or None, beklenen={k: v["no"] for k, v in c.items()})


def son_bakis(api, shop, rapor, sn):
    """Etsy ozellikleri gecikmeli silerse: yazilan ilanlarin kategorisi ve ozellikleri sn saniye sonra bir kez daha okunur. -> sorunlu urunler"""
    kotu = []
    isler = {u: r for u, r in rapor.items() if r["sonuc"] == "PASS"}
    if isler:
        time.sleep(sn)
    for u, r in isler.items():
        try:
            o = ozellik(dict(ozellik=api.get(f"/shops/{shop}/listings/{r['ilan']}/properties")))
            L = api.get(f"/listings/{r['ilan']}")
            ok = {k: v["no"] for k, v in o.items()} == r["beklenen"] and (L.get("taxonomy_id"), L.get("state")) == (r["yeni"], "active")
        except (SystemExit, requests.RequestException, ValueError) as e:
            ok = False
            E.log(f"::warning::{u} son bakis okunamadi: {str(e)[:200]}")
        r["son_bakis"] = "ayni" if ok else "FARKLI"
        if not ok:
            kotu.append(u)
    return kotu


def yaz(api, shop, sec, mod, out, eski_yedek):
    Y, raflar = (json.loads(Path(out, a).read_text(encoding="utf-8")) for a in ("YEDEK.json", "OZELLIK.json"))
    if list(Y) != sec:
        dur("yedek bu kapsamin yedegi degil")
    if mod == "geri" and not set(sec) <= set(eski_yedek):
        dur("geri icin yazan kosunun yedegi (--eski-yedek) gerekir")
    for u in sec:
        if u in eski_yedek and str(eski_yedek[u]["ilan"]["listing_id"]) != PLAN["ilanlar"][u]["ilan"]:
            dur(f"{u}: eski yedek baska ilanin")
        if u in eski_yedek and eski_yedek[u]["ilan"].get("taxonomy_id") != PLAN["eski"]:
            dur(f"{u}: eski yedek yazimdan ONCEKI hal degil (kategori {eski_yedek[u]['ilan'].get('taxonomy_id')}); ilk yazan kosunun yedegi verilmeli")
    hedefler = {u: PLAN["eski"] if mod == "geri" else PLAN["ilanlar"][u]["yeni"] for u in sec}
    gerek = ILAN_ISTEK * len(sec) + SORUN_PAYI + E.KOTA_SINIRI
    if api.remaining is None or int(api.remaining) < gerek:
        dur(f"kalan kota {api.remaining} < {gerek}")
    rapor = {u: dict(ilan=PLAN["ilanlar"][u]["ilan"], sonuc="YAZILMADI") for u in sec}
    kaydet(out, "RAPOR.json", rapor)
    kotu = bakildi = False
    for n, u in enumerate(sec, 1):
        try:
            x = tek_yaz(api, shop, u, Y[u], raflar[str(hedefler[u])], hedefler[u], ozellik(eski_yedek[u]) if u in eski_yedek else None)
        except (SystemExit, requests.RequestException, ValueError) as e:
            x = dict(sonuc="DURDU", ayrinti=str(e)[:400])
        except Exception as e:  # noqa: BLE001  beklenmeyen yanit: yazim islenmis olabilir
            x = dict(sonuc="BELIRSIZ", ayrinti=f"{type(e).__name__}: {str(e)[:300]}; canli ilan yedekle karsilastirilmali")
        rapor[u].update(x)
        kaydet(out, "RAPOR.json", rapor)
        E.log(f"{n}/{len(sec)} {u} {rapor[u]['ilan']}: {x['sonuc']} | silinen {x.get('silinen')} | geri konan {x.get('geri_konan')}{' | ' + str(x['ayrinti']) if x.get('ayrinti') else ''}")
        if x["sonuc"] not in ("PASS", "ZATEN_TAMAM"):
            kotu = True
            break
        if x["sonuc"] == "PASS" and x["eski"] != x["yeni"] and not bakildi:          # bu kosuda KATEGORISI yazilan ilk ilan (devamda yalniz ozelligi geri konan ilan sayilmaz)
            bakildi = True
            if son_bakis(api, shop, {u: rapor[u]}, OTURMA_SN["ilk"]):
                E.log(f"::error::{u}: ilk ilan sonradan degisti; oburlerine gecilmedi")
                kotu = True
                break
    if (f := son_bakis(api, shop, rapor, OTURMA_SN["son"])):
        kotu = True
        E.log(f"::error::son bakista farkli: {f}")
    kaydet(out, "RAPOR.json", rapor)
    s = [r["sonuc"] for r in rapor.values()]
    E.log(f"{mod.upper()} {'FAIL' if kotu else 'PASS'} | " + ", ".join(f"{k} {s.count(k)}" for k in sorted(set(s))) + f" | istek {api.calls} | kota {api.remaining}")
    return 1 if kotu else 0


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mod", required=True, choices=["oku", "yaz", "geri"])
    ap.add_argument("--urun", default="hepsi", help="hepsi ya da plandaki tek urun")
    ap.add_argument("--eski-yedek", default="")
    ap.add_argument("--out", required=True)
    ap.add_argument("--confirm", default="")
    a = ap.parse_args(argv)
    if a.mod in CONFIRM and a.confirm != CONFIRM[a.mod]:
        dur(f"yazim icin --confirm {CONFIRM[a.mod]}")
    if a.urun != "hepsi" and a.urun not in PLAN["ilanlar"]:
        dur(f"planda yok: {a.urun}")
    sec = list(PLAN["ilanlar"]) if a.urun == "hepsi" else [a.urun]
    eski = json.loads(Path(a.eski_yedek).read_text(encoding="utf-8")) if a.eski_yedek else {}
    key, sec_, shop = (os.environ[k] for k in ("ETSY_API_KEY", "ETSY_SHARED_SECRET", "ETSY_SHOP_ID"))
    E.mask(key)
    E.mask(sec_)
    store = E.TokenStore(os.environ["TOKEN_FILE"], key, sec_)
    if store.needs_refresh():
        store.refresh()
    api = Istemci(store)
    if a.mod == "oku":
        oku(api, shop, sec, a.out)
        return 0
    api.get("/listings/" + PLAN["ilanlar"][sec[0]]["ilan"])          # kalan hak bu yanitla belli olur
    return yaz(api, shop, sec, a.mod, a.out, eski)


if __name__ == "__main__":
    sys.exit(main())
