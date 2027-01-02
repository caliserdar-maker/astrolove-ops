#!/usr/bin/env python3
"""YAYINDAKI dijital urunlerde alan duzeltmesi, ilan basina TEK yazim. Plan: kategori_yaz.json. ETSY'YE YAZAR: yalniz plandaki ilanlar ve yalniz uc alan:
  taxonomy_id (10 urun, Digital Prints'ten kendi rafina), when_made (48 urun: Etsy'de yilbasinda 2008_2009 gorunmeye basladi -> 2020_2027), description (3 urun: bilinen satirin altina tek cumle).
Kategori degisince Etsy'nin sildigi, yeni kategoride de gecerli ozellikler (renk, Occasion ...) eski degeriyle geri konur; baska ozellik eklenmez. Baslik, etiket, fiyat, gorsel, dosya yazma yolu YOKTUR.

  --grup ilk   : kategorisi degisen 10 (kategori + yapim yili birlikte) + cumle eklenen 3.   --grup kalan: yalniz yapim yili degisen 38; ilk gruptaki 10 ilanin hepsi canlida yeni yili gostermiyorsa ya da yazimin ustunden 12 saat gecmediyse DUR (ertesi gun kosulur).
  --mod oku  : SALT OKUMA. Kategori agaci (ad = plandaki ad degilse DUR; Books ve Weddings dallari AGAC.json'a), raflarin ozellikleri (OZELLIK.json), ilan basina yedek (YEDEK.json) ve
               PLAN.json: degisecek alanlar, kalacak ve silinecek ozellikler. (kalan grubunda agac ve raf okunmaz.)
  --mod yaz  : --confirm KATEGORI_YAZ ve ayni kosuda alinmis yedek. Ilan ilan: okuma yedekle ayni ve ilan yayinda ise tek PATCH, sonra geri okuma. Ilk ilan temiz degilse
               (90 sn sonraki ikinci bakis dahil) oburlerine gecilmez; her ilanda ilk farkta durulur.
  --mod geri : --confirm KATEGORI_GERI, yalniz ilk grup, --eski-yedek (yazan kosunun YEDEK.json'u). Eski kategori + yedekteki butun ozellikler, cumlesiz eski aciklama. Yapim yili geri alinmaz (eski deger hataydi).
Yarida kalan kosu yeniden baslatilirsa biten ilan yazilmaz; eksik ozelligi eski yedekten geri koymak icin ILK yazan kosunun yedegi --eski-yedek ile verilir.
Ilk deneme ayri kosu olarak (tek urun) yapilmaz: grup kosusu zaten once 1 ilan yazar; ayri yapilirsa geri alma urun urun gerekir.
Yedek her ilanda tam okumadir (7 istek). Yazim sirasinda kalan grubunun ilk ilani disinda hafif okuma (2 istek: ilan + dosyalar), sonda her ilanin ozellikleri yedekle karsilastirilir. Ortam: ETSY_API_KEY, ETSY_SHARED_SECRET, ETSY_SHOP_ID, TOKEN_FILE."""
import argparse
import contextlib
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
ILAN_ISTEK, HAFIF_ISTEK, SORUN_PAYI = 30, 7, 50                       # bir ilanda olagan en cok 7 + 2 + 7 + 6 + 7 + 1 (etsy_common her yazimdan once durumu bir kez okur); hafif 2 + 2 + 2 + 1; pay: yazimi oturmayan tek ilan (orada zaten durulur)
ARA_SAAT, ARA_EN_AZ = 12, 5                                            # kalan grubu: yeni yil, ilk 10 ilanin en az 5'inde 12 saattir hic dokunulmadan duruyor olmali (Etsy sonradan geri cevirirse gorulsun)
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


HAFIF = ("ilan", "dosya")


def tam_mi(u):
    """Kategori ya da aciklama yazimi, bir de yalniz yapim yili yazilan grubun ILK ilani: once/sonra 7 isteklik tam okuma."""
    P = PLAN["ilanlar"][u]
    return "yeni" in P or "cumle" in P or u == next(k for k, p in PLAN["ilanlar"].items() if p["grup"] == P["grup"])


def ilan_oku(api, shop, u, tam=None):
    """Tam okuma; kalan grubunun oburlerinde ilan (gorseller, fiyat, metin, etiket dahil) + dosyalar. Yedek (oku) her ilanda tamdir; ozellikler son_bakis'ta her ilanda yedekle karsilastirilir."""
    lid = PLAN["ilanlar"][u]["ilan"]
    if tam or tam_mi(u):
        return K.oku(api, shop, lid)
    return dict(dict.fromkeys(("envanter", "kutu", "ozellik", "film", "renk_gorsel")), ilan=api.get(f"/listings/{lid}", params={"includes": "images"}), dosya=api.get(f"/shops/{shop}/listings/{lid}/files", ok404=True))


def hedef_alan(u, L, geri):
    """-> ilanin bu kosudan sonra tasimasi gereken {alan: deger} (zaten oyleyse de)."""
    P, h = PLAN["ilanlar"][u], {}
    if "yeni" in P:
        h["taxonomy_id"] = PLAN["eski"] if geri else P["yeni"]
    if P.get("yapim") and not geri:
        h["when_made"] = PLAN["yapim"]["yeni"]
    if "cumle" in P:
        ust, ek = P["cumle"]
        t, cift = K.duz(L.get("description")), f"{ust}\n{ek}"
        if html.unescape(t) != t:                                    # duz yazilmis "&lt;" gibi: gonderimde bozulurdu
            dur(f"{u}: aciklamada cift kodlanmis isaret var; yazilmaz")
        if t.split("\n").count(ust) != 1 or t.split("\n").count(ek) != t.count(ek) or t.count(ust) != 1 or t.count(ek) != t.count(cift) or t.count(ek) > 1:
            dur(f"{u}: aciklamada aranan satir bir kez gecmiyor ya da cumle baska yerde; yazilmaz")
        h["description"] = t.replace(cift, ust) if geri else t if ek in t else t.replace(ust, cift)
    return h


def deger(L, alan):
    return K.duz(L.get(alan)) if alan == "description" else L.get(alan)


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
    """Numara dogru urunun mu, dijital mi, yayinda mi, duzeltilecek alan beklenen degerlerden birinde mi."""
    P, L = PLAN["ilanlar"][u], H["ilan"] or {}
    if str(L.get("listing_id")) != P["ilan"] or P["soz"] not in html.unescape(L.get("title") or "").lower():
        dur(f"{u} {P['ilan']}: numara ya da baslik beklenen urun degil")
    if L.get("state") != "active":
        dur(f"{u}: ilan yayinda degil ({L.get('state')}); yazilmaz, cunku guncelleme taslagi yayina alir")
    if (L.get("listing_type") or L.get("type")) != "download":
        dur(f"{u}: dijital ilan degil")
    if P.get("yapim") and (L.get("when_made") not in (*PLAN["yapim"]["eski"], PLAN["yapim"]["yeni"]) or not (H.get("dosya") or {}).get("results")):
        dur(f"{u}: dosyali hazir dijital ilan degil ya da yapim yili beklenmeyen: {L.get('when_made')}")
    if not P.get("yapim") and L.get("when_made") != "made_to_order":
        dur(f"{u}: siparise ozel ilan degil ({L.get('when_made')})")
    if "yeni" in P and L.get("taxonomy_id") not in (PLAN["eski"], P["yeni"]):
        dur(f"{u}: kategori {L.get('taxonomy_id')} ne eski ne yeni")
    return L


def oku(api, shop, sec, geri, out):
    """SALT OKUMA."""
    ad, raflar = {}, {}
    if any("yeni" in PLAN["ilanlar"][u] for u in sec):
        tum = list(agac((api.get("/seller-taxonomy/nodes") or {}).get("results")))
        ad = dict(tum)
        yanlis = {n: ad.get(int(n)) for n, y in PLAN["raflar"].items() if ad.get(int(n)) != y}
        kaydet(out, "AGAC.json", [x for x in tum if x[1].split(" > ")[0] in DAL and "Bearer" not in x[1]])       # "Ring Bearer" sir taramasina takilir
        if yanlis:
            dur(f"kategori adi plandaki degil: {yanlis}")
        raflar = {str(n): raf_oku(api, n) for n in [PLAN["eski"], *map(int, PLAN["raflar"])]}
    kaydet(out, "OZELLIK.json", raflar)
    Y, plan = {}, {}
    goster = lambda d: {v["ad"]: v["deger"] for v in d.values()}                         # noqa: E731
    for u in sec:
        P = PLAN["ilanlar"][u]
        Y[u] = ilan_oku(api, shop, u, tam=True)
        kaydet(out, "YEDEK.json", Y)
        L = urun_denetle(u, Y[u])
        h = hedef_alan(u, L, geri)
        plan[u] = dict(ilan=P["ilan"], baslik=html.unescape(L["title"]), alanlar={a: [deger(L, a), v] if a != "description" else "tek cumle" for a, v in h.items() if deger(L, a) != v})
        if "yeni" in P:
            raf = raflar[str(h["taxonomy_id"])]
            kal, sil = ayir(ozellik(Y[u]), raf)
            plan[u].update(bugun=ad.get(L["taxonomy_id"]), yeni=ad.get(h["taxonomy_id"]), kalacak=goster(kal), silinecek=goster(sil), yeni_raf_ozellikleri=[v["ad"] for v in raf.values()],
                           zorunlu_eksik=[v["ad"] for k, v in raf.items() if v["zorunlu"] and k not in kal])
        kaydet(out, "PLAN.json", plan)
        E.log(f"  {u} {P['ilan']}: {plan[u]['alanlar'] or 'tamam'}" + (f" | {plan[u]['yeni']} | kalacak {plan[u]['kalacak']} | silinecek {plan[u]['silinecek']}{' | ZORUNLU EKSIK ' + str(plan[u]['zorunlu_eksik']) if plan[u]['zorunlu_eksik'] else ''}" if "yeni" in P else ""))
    E.log(f"OKU {len(sec)} ilan | yazilacak {sum(bool(p['alanlar']) for p in plan.values())} | istek {api.calls} | kota {api.remaining}")
    if any(p.get("zorunlu_eksik") for p in plan.values()):
        dur("yeni rafta zorunlu olup ilanda bulunmayan ozellik var: once Serdar'a")


def hepsi_fark(a, b):
    """K.farklar aciklamaya bakmaz; burada o da korunur."""
    return K.farklar(a, b) + (["ilan.description"] if a["ilan"].get("description") != b["ilan"].get("description") else [])


def baska_fark(a, b, alanlar):
    """Yazilan alanlar disinda degisen her sey; ozellikler yalniz kategori degisirken ayrica denetlenir."""
    return [x for x in hepsi_fark(a, b) if x not in {f"ilan.{y}" for y in alanlar} | ({"ozellik"} if "taxonomy_id" in alanlar else set())]


def geri_oku(api, shop, u, H, hedef, kal, o, tam):
    """Hedef alanlar + kalacak ozellikler gelene kadar en cok TUR okuma. -> (son okuma ya da None, sorunlar). tam=False: eksik ozellik sorun sayilmaz, 'eksik' olarak doner."""
    S, sorun = None, ["geri okunamadi"]
    for i in range(TUR):
        if i:
            time.sleep(BEKLE_SN)
        try:
            S = ilan_oku(api, shop, u)
            c = ozellik(S) if "taxonomy_id" in hedef else {}
        except (SystemExit, requests.RequestException, ValueError) as e:
            S, sorun = None, [f"geri okunamadi: {str(e)[:200]}"]
            continue
        sorun = [f"baska alan degisti: {x}" for x in baska_fark(H, S, hedef)]
        sorun += [f"{a} yazilan degerde degil: {str(deger(S['ilan'], a))[:80]}" for a, v in hedef.items() if deger(S["ilan"], a) != v]
        sorun += [f"beklenmeyen ozellik {v['ad']} {v['deger']}" for k, v in c.items() if k not in o or (k not in kal and imza({k: v}) != imza({k: o[k]}))]
        if tam:
            sorun += [f"ozellik eksik ya da farkli: {v['ad']}" for k, v in kal.items() if k not in c or imza({k: c[k]}) != imza({k: v})]
        if not sorun:
            break
    return S, sorun


def tek_yaz(api, shop, u, H, raflar, geri, eski_o=None):
    """-> dict(sonuc, ...). eski_o: eksik ozelligin alinacagi eski yedek (geri ya da yarim kalan yazim)."""
    lid = PLAN["ilanlar"][u]["ilan"]
    s = f"/shops/{shop}/listings/{lid}"
    ham = H["ozellik"]
    if not tam_mi(u):
        H = {k: v if k in HAFIF else None for k, v in H.items()}
    S = ilan_oku(api, shop, u)                                      # yazimdan hemen once: yayinda mi, yedekle ayni mi
    L = urun_denetle(u, S)
    if (f := hepsi_fark(H, S)):
        return dict(sonuc="DURDU", ayrinti=f"yedekten sonra degismis, yazilmadi: {f}")
    hedef = hedef_alan(u, L, geri)
    veri = {a: v for a, v in hedef.items() if deger(L, a) != v}
    kat = "taxonomy_id" in hedef
    simdi = ozellik(S) if kat else {}                               # kategorisi degismeyen ilanin ozellikleri ham haliyle karsilastirilir (baska_fark)
    o = {**(eski_o or {}), **simdi} if kat else {}
    kal, sil = ayir(o, raflar[str(hedef["taxonomy_id"])]) if kat else (o, {})
    r = dict(yazilan=sorted(veri), silinen={}, geri_konan=[])
    if geri and sil:
        return dict(r, sonuc="DURDU", ayrinti=f"eski rafta artik gecerli olmayan ozellik var, tam geri donulemez: {[v['ad'] for v in sil.values()]}; yazilmadi")
    if kat and any("," in d for v in kal.values() for d in v["deger"]):
        return dict(r, sonuc="DURDU", ayrinti="adinda virgul olan ozellik degeri geri konamaz; yazilmadi")
    eksik = {k: v for k, v in kal.items() if imza({k: v}) != imza({k: simdi[k]} if k in simdi else {})}
    if not veri and not eksik:
        return dict(r, sonuc="ZATEN_TAMAM")
    hata, sorun = [], []
    if veri:
        if "description" in veri and (re.search("[–—]", PLAN["ilanlar"][u]["cumle"][1]) or E.metin_yasak_kapisi("PATCH", s, data=veri, mod="ENGEL")):
            return dict(r, sonuc="DURDU", ayrinti="aciklamada yasak ifade; yazilmadi")
        with K.beyan(veri["description"]) if "description" in veri else contextlib.nullcontext():
            hata.append(api.yaz_tek("PATCH", s, veri))
        S, sorun = geri_oku(api, shop, u, H, hedef, kal, o, tam=False)
        if S is None:
            return dict(r, sonuc="BELIRSIZ", ayrinti=f"yazilmis OLABILIR; canli ilan yedekle karsilastirilmali. {sorun} {hata}")
        if (kat and S["ilan"].get("taxonomy_id") != hedef["taxonomy_id"]) or S["ilan"].get("state") != "active":
            return dict(r, sonuc="FAIL", ayrinti=f"{sorun} {hata}")          # baska sorunda da once ozellikler geri konur: ilan yarim kalmasin; sorun asagida yine FAIL verir
    c = ozellik(S) if kat else {}
    for k, v in kal.items():
        if k not in c or imza({k: c[k]}) != imza({k: v}):
            veri = {"value_ids": ",".join(map(str, v["no"])), "values": ",".join(re.sub(r" \([^()]*\)$", "", d) for d in v["deger"])}          # parantezli ek gitmez (ozellik_yaz.gonderi, canli olcum)
            if v["olcek"] is not None:
                veri["scale_id"] = str(v["olcek"])
            hata.append(api.yaz_tek("PUT", f"{s}/properties/{k}", veri))
            r["geri_konan"].append(v["ad"])
    if r["geri_konan"] or sorun:
        S, sorun = geri_oku(api, shop, u, H, hedef, kal, o, tam=True)
        if S is None or sorun:
            return dict(r, sonuc="FAIL" if S else "BELIRSIZ", ayrinti=f"yazildi, geri okuma temiz degil: {sorun} {hata}")
        c = ozellik(S) if kat else {}
    r["silinen"] = {v["ad"]: v["deger"] for k, v in o.items() if k not in c}
    return dict(r, sonuc="PASS", ayrinti=[x for x in hata if x] or None, beklenen={k: v["no"] for k, v in c.items()} if kat else ham, hedef=hedef)


def son_bakis(api, shop, rapor, sn):
    """Etsy ozellikleri gecikmeli silerse: yazilan ilanlarin kategorisi ve ozellikleri sn saniye sonra bir kez daha okunur. -> sorunlu urunler"""
    kotu = []
    isler = {u: r for u, r in rapor.items() if r["sonuc"] == "PASS"}
    if isler:
        time.sleep(sn)
        try:
            L = {str(x.get("listing_id")): x for x in (api.get("/listings/batch", params={"listing_ids": ",".join(r["ilan"] for r in isler.values())}) or {}).get("results") or []}
        except (SystemExit, requests.RequestException, ValueError) as e:
            L = {}
            E.log(f"::warning::son bakis okunamadi: {str(e)[:200]}")
    for u, r in isler.items():
        try:
            x = L.get(r["ilan"]) or {}
            ok = x.get("state") == "active" and all(deger(x, a) == v for a, v in r["hedef"].items())
            if ok:
                o = api.get(f"/shops/{shop}/listings/{r['ilan']}/properties") or {}
                ok = ({k: v["no"] for k, v in ozellik(dict(ozellik=o)).items()} if "taxonomy_id" in r["hedef"] else o) == r["beklenen"]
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
        if u in eski_yedek and "yeni" in PLAN["ilanlar"][u] and eski_yedek[u]["ilan"].get("taxonomy_id") != PLAN["eski"]:
            dur(f"{u}: eski yedek yazimdan ONCEKI hal degil (kategori {eski_yedek[u]['ilan'].get('taxonomy_id')}); ilk yazan kosunun yedegi verilmeli")
    gerek = sum(ILAN_ISTEK if tam_mi(u) else HAFIF_ISTEK for u in sec) + SORUN_PAYI + E.KOTA_SINIRI
    if api.remaining is None or int(api.remaining) < gerek:
        dur(f"kalan kota {api.remaining} < {gerek}")
    rapor = {u: dict(ilan=PLAN["ilanlar"][u]["ilan"], sonuc="YAZILMADI") for u in sec}
    kaydet(out, "RAPOR.json", rapor)
    kotu = bakildi = False
    for n, u in enumerate(sec, 1):
        try:
            x = tek_yaz(api, shop, u, Y[u], raflar, mod == "geri", ozellik(eski_yedek[u]) if u in eski_yedek and "yeni" in PLAN["ilanlar"][u] else None)
        except (SystemExit, requests.RequestException, ValueError) as e:
            x = dict(sonuc="DURDU", ayrinti=str(e)[:400])
        except Exception as e:  # noqa: BLE001  beklenmeyen yanit: yazim islenmis olabilir
            x = dict(sonuc="BELIRSIZ", ayrinti=f"{type(e).__name__}: {str(e)[:300]}; canli ilan yedekle karsilastirilmali")
        rapor[u].update(x)
        kaydet(out, "RAPOR.json", rapor)
        E.log(f"{n}/{len(sec)} {u} {rapor[u]['ilan']}: {x['sonuc']} | yazilan {x.get('yazilan')} | silinen {x.get('silinen')} | geri konan {x.get('geri_konan')}{' | ' + str(x['ayrinti']) if x.get('ayrinti') else ''}")
        if x["sonuc"] not in ("PASS", "ZATEN_TAMAM"):
            kotu = True
            break
        if x["sonuc"] == "PASS" and x["yazilan"] and not bakildi:          # bu kosuda ALANI yazilan ilk ilan (devamda yalniz ozelligi geri konan ilan sayilmaz)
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
    ap.add_argument("--grup", required=True, choices=["ilk", "kalan"])
    ap.add_argument("--urun", default="hepsi", help="hepsi ya da gruptaki tek urun")
    ap.add_argument("--yon", choices=["yaz", "geri"], default="yaz", help="oku icin: hangi yazimin yedegi ve plani")
    ap.add_argument("--eski-yedek", default="")
    ap.add_argument("--out", required=True)
    ap.add_argument("--confirm", default="")
    a = ap.parse_args(argv)
    if a.mod in CONFIRM and a.confirm != CONFIRM[a.mod]:
        dur(f"yazim icin --confirm {CONFIRM[a.mod]}")
    grup = [u for u, p in PLAN["ilanlar"].items() if p["grup"] == a.grup]
    if a.urun != "hepsi" and a.urun not in grup:
        dur(f"{a.grup} grubunda yok: {a.urun}")
    geri = a.mod == "geri" or a.yon == "geri"
    if geri and a.grup != "ilk":
        dur("geri yalniz ilk grupta: yapim yilinin eski degeri hataydi, geri alinmaz")
    sec = grup if a.urun == "hepsi" else [a.urun]
    eski = json.loads(Path(a.eski_yedek).read_text(encoding="utf-8")) if a.eski_yedek else {}
    key, sec_, shop = (os.environ[k] for k in ("ETSY_API_KEY", "ETSY_SHARED_SECRET", "ETSY_SHOP_ID"))
    E.mask(key)
    E.mask(sec_)
    store = E.TokenStore(os.environ["TOKEN_FILE"], key, sec_)
    if store.needs_refresh():
        store.refresh()
    api = Istemci(store)
    if a.mod == "oku":
        oku(api, shop, sec, geri, a.out)
        return 0
    ilk = [p["ilan"] for p in PLAN["ilanlar"].values() if p["grup"] == "ilk" and p.get("yapim")]
    L = (api.get("/listings/batch", params={"listing_ids": ",".join(ilk)}) or {}).get("results") or []          # kalan hak da bu yanitla belli olur
    if a.grup == "kalan" and (len(L) != len(ilk) or any(x.get("when_made") != PLAN["yapim"]["yeni"] for x in L)):
        dur(f"ilk gruptaki {len(ilk)} ilanin yapim yili canlida {PLAN['yapim']['yeni']} degil: {[(x.get('listing_id'), x.get('when_made')) for x in L]}; kalanlar yazilmaz")
    yas = [(time.time() - int(x.get("last_modified_timestamp") or x.get("updated_timestamp") or time.time())) / 3600 for x in L]
    if a.grup == "kalan" and sum(y >= ARA_SAAT for y in yas) < ARA_EN_AZ:
        dur(f"ilk grubun yazimindan sonra {ARA_SAAT} saat gecmedi (ilan yaslari, saat: {[round(y, 1) for y in yas]}); kalanlar yazilmaz")
    return yaz(api, shop, sec, a.mod, a.out, eski)


if __name__ == "__main__":
    sys.exit(main())
