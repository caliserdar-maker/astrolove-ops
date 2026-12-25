#!/usr/bin/env python3
"""Dort YENI POSTER TASLAGININ (ikili set, uclu set, kedi, kopek) hazirlik suresini 5-10 is gunu yapar (Serdar 24 Ara 2026 11:05 "Evet").
YALNIZ bu dort ilan, YALNIZ taslakken. Yayindaki ilanlar ve onlarin kullandigi 4-7 tanimi DEGISMEZ: magazaya ayri bir 5-10 tanimi eklenir,
taslagin secenek kaydi (envanter) ona baglanir. updateListing kullanilmaz (taslagi yayina alirdi). Fiyat, boy, renk, adet, kargo, metin ayni kalir.

  --mod kuru : SALT OKUMA. Tanimlari ve taslaklari okur, ne degisecegini PLAN.json'a yazar; beklenen disi hal FAIL.
  --mod yaz  : --confirm HAZIRLIK_TASLAK_YAZ (is akisinda serdar-yayin onayi). Once BUTUN taslaklar denetlenir, sonra tanim (yoksa) acilir, taslaklar
               sirayla yazilir ve geri okunur. Ilk sorunda durur; yeniden kosulursa 5-10 olmus TASLAGI atlar.
               Dordunden biri yayina alindiysa 'hepsi' durur: kalanlar --urun ile tek tek yazilir.
Sure plandan gelir: set_<urun>.json "hazirlik_gun". Ortam: ETSY_API_KEY, ETSY_SHARED_SECRET, ETSY_SHOP_ID, TOKEN_FILE."""
import argparse
import json
import os
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ana_ilan_ac as A  # noqa: E402

E = A.E
CONFIRM = "HAZIRLIK_TASLAK_YAZ"
ILAN = {"ikili": "4647261837", "uclu": "4647162792", "kedi": "4647289776", "kopek": "4647293482"}
GUN, ESKI_GUN = (5, 10), (4, 7)
ARA_GUN = (6, 10)                        # hazirlik_yayin.py degis sonrasi kedi / kopek taslaginin bagli kaldigi sure; yaz onlari 5-10'a baglar
POSTER_TANIM = 1517641240112             # yayindaki 91 posterin ortak tanimi; hazirlik_yayin.py degis sonrasi 5-10, setler de onu kullanir
PLAN_KOK = Path(__file__).resolve().parent
ISTEK_SABIT, ISTEK_ILAN = 12, 16         # olculen: tanim okuma / acma + ilan basina 2 + 9 istek; kalani geri okuma tekrari
DEGISMEZ = ("state", "title", "description", "tags", "materials", "shipping_profile_id", "return_policy_id", "shop_section_id", "taxonomy_id", "quantity", "price")
TUR = 6


def tanim_govde(gun):
    return dict(readiness_state="made_to_order", min_processing_time=gun[0], max_processing_time=gun[1], processing_time_unit="days")


def tanimlar(api, shop):
    """Magazanin hazirlik tanimlari {no: (tur, en az, en cok)}; kesik ya da okunamayan cevapta DUR."""
    j = api.get(f"/shops/{shop}/readiness-state-definitions", params={"limit": 100, "offset": 0}) or {}
    r = j.get("results")
    if not isinstance(r, list) or not r or j.get("count", len(r)) != len(r):
        A.dur(f"hazirlik tanimlari okunamadi ya da kesik: {len(r or [])} / {j.get('count')}")
    out = {int(x["readiness_state_id"]): (x.get("readiness_state"), x.get("min_processing_days"), x.get("max_processing_days")) for x in r}
    if any(None in v for v in out.values()):
        A.dur(f"hazirlik tanimi beklenen bicimde degil: {out}")
    return out


def tanim_bul(T, gun):
    """'gun' surelik siparis uzerine uretim taniminin no'su; yoksa None. Birden cok varsa en eskisi (her kosu ayni tanimi secer)."""
    return min((n for n, v in T.items() if v == ("made_to_order", *gun)), default=None)


class Istemci(A.Istemci):
    """Izinli yazimlar: 5-10 tanimini acmak (yalniz izin aniyken) ve 'lid' taslaginin envanteri (yalniz hazirlanan govde). Baska her yazim YASAK."""
    tanim_izni = False
    env_izni = None          # gonderilebilecek tek envanter govdesi

    def _izin(self, yontem, yol, veri=None):
        m = str(yontem).upper()
        if m == "GET" or self.kapat_izni(m, yol, veri):
            return
        if self.tanim_izni and m == "POST" and re.fullmatch(r"/shops/\d+/readiness-state-definitions", yol) and veri == tanim_govde(GUN):
            return
        if self.env_izni is not None and self.lid in ILAN.values() and m == "PUT" and yol == f"/listings/{self.lid}/inventory" and veri == self.env_izni:
            return
        raise SystemExit(f"YASAK yazma: {m} {yol}")


def plan(urun):
    P = json.loads(Path(PLAN_KOK, f"set_{urun}.json").read_text(encoding="utf-8"))
    if tuple(P.get("hazirlik_gun") or ()) != GUN:
        A.dur(f"set_{urun}.json hazirlik_gun {P.get('hazirlik_gun')}, onaylanan {list(GUN)} degil")
    return P


def oku(api, urun, T):
    """Taslagin canli hali: beklenen disi her sey DUR -> (ilan, envanter, secenekler, simdiki tanim no)."""
    P, lid = A.PLAN, ILAN[urun]
    inv = api.get(f"/listings/{lid}/inventory")
    L = api.get(f"/listings/{lid}")                    # durum EN SON okunur: yazimdan hemen onceki okuma budur
    if str(L.get("listing_id")) != lid or L.get("state") != "draft" or A.duz(L.get("title")) != P["baslik"]:
        A.dur(f"{urun} {lid}: taslak degil ya da baslik plandaki degil ({L.get('state')}); hicbir sey yazilmaz")
    s = A.secenekler(inv)
    hz = {x[5] for x in s}
    if len(hz) != 1 or None in hz:
        A.dur(f"{urun}: hazirlik tanimi tek degil: {hz}")
    simdi = int(hz.pop())
    if T.get(simdi) not in (("made_to_order", *ESKI_GUN), ("made_to_order", *ARA_GUN), ("made_to_order", *GUN)):
        A.dur(f"{urun}: bagli hazirlik tanimi beklenen degil: {T.get(simdi)}")
    if s != A.beklenen_secenek(dict(hazirlik=simdi)):
        A.dur(f"{urun}: boy / renk / fiyat / adet plandakiyle ayni degil; envanter yazilmaz")
    if any(p.get("sku") for p in inv["products"]) or list(inv.get("price_on_property") or []) != [A.P_BOY] or any(inv.get(k) for k in ("quantity_on_property", "sku_on_property", "readiness_state_on_property")):
        A.dur(f"{urun}: envanterde beklenmeyen SKU ya da ozellik bagi var; yazilirsa kaybolur")
    return L, inv, s, simdi


def tanim_ac(api, shop, T):
    """5-10 tanimi yoksa acar -> (no, tanimlar). Tek gonderim: cevap gelmezse DUR; sonraki kosu listede gorur, ikincisini acmaz."""
    no = tanim_bul(T, GUN)
    if no:
        return no, T
    api.tanim_izni = True
    try:
        r = api._call("POST", f"/shops/{shop}/readiness-state-definitions", data=tanim_govde(GUN), tek=True)
    finally:
        api.tanim_izni = False
    for i in range(TUR):
        T2 = tanimlar(api, shop)
        no = tanim_bul(T2, GUN)
        if no:
            break
        time.sleep(A.BEKLE_SN)
    if not no or str((r or {}).get("readiness_state_id")) != str(no) or {k: v for k, v in T2.items() if k != no} != T:
        A.dur(f"yeni tanim beklenen gibi geri okunmadi; HEMEN YENIDEN KOSMA, once --mod kuru ile listeye bak (ikinci tanim acilmasin): cevap {(r or {}).get('readiness_state_id')}, once {T}, sonra {T2}")
    E.log(f"TANIM ACILDI: {no} {T2[no]}; oteki {len(T)} tanim ayni")
    return no, T2


def ozet(L):
    return {k: L.get(k) for k in DEGISMEZ}


def yaz(api, urun, T, no, out):
    lid = ILAN[urun]
    L, inv, s, simdi = oku(api, urun, T)
    if simdi == no:
        return dict(sonuc="ZATEN")
    A.kaydet(out, f"ONCE_{urun}.json", dict(ilan=L, envanter=inv))
    hedef = A.beklenen_secenek(dict(hazirlik=no))
    api.lid, api.env_izni = lid, A.envanter(dict(hazirlik=no))
    try:
        api.put_json(f"/listings/{lid}/inventory", api.env_izni)
    finally:
        api.lid = api.env_izni = None
    for i in range(TUR):
        i and time.sleep(A.BEKLE_SN)
        inv2, L2 = api.get(f"/listings/{lid}/inventory"), api.get(f"/listings/{lid}")
        fark = [k for k in DEGISMEZ if L2.get(k) != L.get(k)]
        ayni = A.secenekler(inv2) == hedef
        if ayni and not fark:
            break
    A.kaydet(out, f"SONRA_{urun}.json", dict(ilan=L2, envanter=inv2))
    if not ayni or fark:
        A.dur(f"{urun} geri okuma FAIL: secenekler {'dogru' if ayni else 'YANLIS'}, degisen alanlar {fark}")
    islem = [[x.get("processing_min"), x.get("processing_max")] for x in (L, L2)]
    if islem[1] != list(GUN):                          # Etsy bu ilan alanini taslakta guncelliyor mu olculmedi: FAIL degil, uyari
        E.log(f"::warning::{urun}: ilan duzeyindeki islem suresi {islem[1]} okunuyor (secenekler 5-10); yayindan sonra canli sayfada bakilmali")
    return dict(sonuc="YAZILDI", ilan_islem=islem)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--urun", required=True, choices=["hepsi", *ILAN])
    ap.add_argument("--mod", required=True, choices=["kuru", "yaz"])
    ap.add_argument("--confirm", default="")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    if a.mod == "yaz" and a.confirm != CONFIRM:
        A.dur(f"--mod yaz icin --confirm {CONFIRM}")
    urunler = list(ILAN) if a.urun == "hepsi" else [a.urun]
    planlar = {u: plan(u) for u in urunler}
    key, sec, shop = (os.environ[k] for k in ("ETSY_API_KEY", "ETSY_SHARED_SECRET", "ETSY_SHOP_ID"))
    E.mask(key)
    E.mask(sec)
    store = E.TokenStore(os.environ["TOKEN_FILE"], key, sec)
    if store.needs_refresh():
        store.refresh()
    api = Istemci(store)
    T = tanimlar(api, shop)
    no, R = tanim_bul(T, GUN), {}
    for u in urunler:                                  # yazimdan ONCE hepsi
        A.PLAN = planlar[u]
        L, _, s, simdi = oku(api, u, T)
        R[u] = dict(ilan=ILAN[u], secenek=len(s), simdi=[simdi, *T[simdi]], ilan_islem=[L.get("processing_min"), L.get("processing_max")], sonuc="ZATEN" if simdi == no else "YAZILACAK")
        E.log(f"  {u} {ILAN[u]}: {len(s)} secenek, simdi {T[simdi][1]}-{T[simdi][2]} is gunu -> {R[u]['sonuc']}")
    A.kaydet(a.out, "PLAN.json", dict(tanimlar=T, yeni_tanim=no, ilanlar=R, kalan_kota=api.remaining))
    E.log(f"ON KONTROL PASS: {len(urunler)} taslak | 5-10 tanimi {'var: ' + str(no) if no else 'yok, acilacak'} | kota {api.remaining}")
    if a.mod == "kuru":
        return 0
    is_ = [u for u in urunler if R[u]["sonuc"] != "ZATEN"]
    gerek = ISTEK_SABIT + ISTEK_ILAN * len(is_) + E.KAPAT_ISTEK + E.KOTA_SINIRI
    if is_ and (api.remaining is None or int(api.remaining) < gerek):
        A.dur(f"kalan kota {api.remaining} < {gerek}; hicbir sey yazilmadi")
    try:
        if is_:
            no, T = tanim_ac(api, shop, T)
        for u in is_:
            A.PLAN = planlar[u]
            R[u]["sonuc"] = "YARIM"
            with E.taslak_bekcisi(api, shop, ILAN[u]):
                R[u].update(yaz(api, u, T, no, a.out))
            E.log(f"  {u} {ILAN[u]}: {R[u]['sonuc']}, hala taslak | kota {api.remaining}")
    finally:
        A.kaydet(a.out, "SONUC.json", dict(yeni_tanim=no, ilanlar=R, kalan_kota=api.remaining))
    E.log(f"SONUC PASS: {({u: R[u]['sonuc'] for u in urunler})} | tanim {no} | kota {api.remaining}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
