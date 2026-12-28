#!/usr/bin/env python3
"""Magaza bolumleri (Serdar 28 Ara 2026 13:53, 20 ad; onceki 24 Ara, 15 ad). Liste: magaza_bolumleri.json, sirasi magazadaki siradir ("eski": ayni numaranin onceki adlari; "bosken": ilk ad degisikliginde yayinda ilani olmamali;
"bosalan": ilanlari tasinan, bos kalinca musteriye gorunmeyen, silinmeyen bolum; "yersiz": 20 bolumde yeri olmayan, henuz yayinda olmayan urun planlari). Geri alma: magaza_bolumleri_geri_20261228.json.

  --mod kuru : SALT OKUMA. Canli bolumler, yapilacak ad degisikligi / yeni bolum / ilan tasima: PLAN.json.
  --mod yaz  : --confirm MAGAZA_BOLUM_YAZ (is akisinda serdar-yayin onayi) + --ilan <no> (pilot) | hepsi. Sira: eksik bolum acilir (en uzun ad once: Etsy kabul etmezse
               baska hicbir sey degismemis olur), eski bolumun adi degisir (iki noktali ad once, ayni nedenle; bolum SILINMEZ, numarasi ayni kalir), YALNIZ YAYINDAKI ilanin YALNIZ bolumu degisir. Her adim geri okunur; ilanin baska alani degisirse DUR. Yeniden kosulabilir: yapilmis adim atlanir.
Basili ilan (ilan_plani) ancak yeni bolum numarasi kendi planinda "bolum_yeni" olarak yaziliysa tasinir; yoksa ilanin kendi araci onu taniyamaz.
Taslaga ASLA yazilmaz: updateListing taslagi yayina alir (CLAUDE.md). Bolum sirasi (rank) API'den yazilamaz, Etsy sayfasindan ayarlanir.
Ortam: ETSY_API_KEY, ETSY_SHARED_SECRET, ETSY_SHOP_ID, TOKEN_FILE."""
import argparse
import csv
import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ana_ilan_ac as A  # noqa: E402

E = A.E
CONFIRM = "MAGAZA_BOLUM_YAZ"
LISTE = Path(__file__).with_name("magaza_bolumleri.json")
IDLER = {59765723: ("dijital78_ids.csv",), 60204164: ("pod78_ids.csv",), 62121264: ("tek_burc12_ids.csv",)}          # bolum no (ad degisir, numara degismez) -> icinde olmasi beklenen ilan numaralari; bosalan bolumde yalniz listedeki ilanlar beklenir
AZAMI_BOLUM, AZAMI_AD, TUR = 20, 24, 5
# goruntulenme, begeni ve zaman damgalari kendiliginden degisir; bunlarin disinda kalan her alan ayni kalmali
DEGISKEN = {"shop_section_id", "views", "num_favorers", "last_modified_timestamp", "updated_timestamp", "last_modified_tsz", "ending_timestamp", "state_timestamp"}


def adlar(b):
    """Bolumun bugunku ve onceki adlari (numara ayni)."""
    return [b["ad"], *b.get("eski", [])]


def bosalan():
    return json.loads(LISTE.read_text(encoding="utf-8")).get("bosalan", [])


def liste():
    B = json.loads(LISTE.read_text(encoding="utf-8"))["bolumler"]
    ad = [b["ad"] for b in B]
    tum = [i for b in B for i in b.get("ilanlar", [])]
    if len(set(ad)) != len(ad) or len(ad) > AZAMI_BOLUM or any(not 0 < len(a) <= AZAMI_AD for a in ad) or len(set(tum)) != len(tum) or not all(i.isdigit() for i in tum) \
            or len({a for b in [*B, *bosalan()] for a in adlar(b)}) != sum(len(adlar(b)) for b in [*B, *bosalan()]) or dokunulmaz() & {a for b in [*B, *bosalan()] for a in adlar(b)}:
        A.dur("magaza_bolumleri.json hatali (ad uzunlugu / tekrar / ilan no)")
    return B


def dokunulmaz():
    """Yalniz eski taslaklari tutan, musteriye gorunmeyen bolumler (24 Ara canli okuma): adi degismez, silinmez; yayinda ilani varsa DUR."""
    return set(json.loads(LISTE.read_text(encoding="utf-8")).get("dokunulmaz", []))


def planlar():
    """Depodaki ilan planlari (dijital_x -> x, set_x, ana_ilan)."""
    k = LISTE.parent
    return {p.stem.replace("dijital_", "", 1) for d in ("dijital_*.json", "set_*.json") for p in k.glob(d) if not p.stem.endswith("_yeni") and "bolum" in json.loads(p.read_text(encoding="utf-8"))} | {"ana_ilan"}


def plansiz():
    """Bolumu secilmemis urun planlari."""
    return sorted(planlar() - {u for b in liste() for u in b.get("planlar", [])})


class Istemci(A.Istemci):
    """Izinli tek yazim: o an hazirlanan (yontem, yol, govde)."""
    izin = None

    def _izin(self, yontem, yol, veri=None):
        m = str(yontem).upper()
        if m == "GET" or (self.izin is not None and (m, yol, veri) == self.izin):
            return
        raise SystemExit(f"YASAK yazma: {m} {yol}")

    def yaz(self, m, yol, veri):
        self.izin = (m, yol, veri)
        try:
            return self._call(m, yol, data=veri, tek=True)
        finally:
            self.izin = None


def canli_bolumler(api, shop):
    j = api.get(f"/shops/{shop}/sections") or {}
    r = j.get("results")
    if not isinstance(r, list) or not r or j.get("count", len(r)) != len(r):
        A.dur(f"bolumler okunamadi ya da kesik: {len(r or [])} / {j.get('count')}")
    ad = [A.duz(x["title"]) for x in r]
    if len(set(ad)) != len(ad):
        A.dur(f"ayni adli iki bolum: {sorted(ad)}")
    return {a: x for a, x in zip(ad, r)}


def plan_kur(B, canli):
    """-> (ad degisecekler [(no, eski, yeni)], acilacaklar [ad]). Beklenmeyen durum DUR."""
    degis, ac = [], []
    for b in B:
        var = [a for a in adlar(b) if a in canli]
        if len(var) > 1:
            A.dur(f"hem eski hem yeni ad var: {var}; elle bakilmali")
        if (b.get("eski") or b.get("no")) and not var:
            A.dur(f"bolum bulunamadi: {adlar(b)}")
        if b.get("no") and int(canli[var[0]]["shop_section_id"]) != b["no"]:
            A.dur(f"{b['ad']}: bolum no {canli[var[0]]['shop_section_id']}, beklenen {b['no']}")
        if not var:
            ac.append(b["ad"])
        elif var[0] != b["ad"]:
            if b.get("bosken") and canli[var[0]].get("active_listing_count") != 0:
                A.dur(f"{var[0]}: yayinda {canli[var[0]].get('active_listing_count')} ilan var, bos olmaliydi; adi degistirilmez")
            degis.append((int(canli[var[0]]["shop_section_id"]), var[0], b["ad"]))
    for b in bosalan():
        if b["ad"] in canli and int(canli[b["ad"]]["shop_section_id"]) != b["no"]:
            A.dur(f"{b['ad']}: bolum no {canli[b['ad']]['shop_section_id']}, beklenen {b['no']}")
    bos = {a for a in dokunulmaz() & set(canli) if canli[a].get("active_listing_count") == 0}
    yabanci = set(canli) - {a for b in B for a in adlar(b)} - {b["ad"] for b in bosalan()} - bos
    if yabanci or len(canli) + len(ac) > AZAMI_BOLUM:
        A.dur(f"listede olmayan bolum {sorted(yabanci)} ya da sinir asilir ({len(canli)} + {len(ac)})")
    return degis, ac


def geri_oku(api, shop, ok):
    for i in range(TUR):
        i and time.sleep(A.BEKLE_SN)
        c = canli_bolumler(api, shop)
        if ok(c):
            return c
    A.dur(f"bolum beklenen gibi geri okunmadi; canli {sorted(c)}")


def alanlar(L):
    return {a: v for a, v in L.items() if a not in DEGISKEN}


def plan_bolumu(B, lid):
    """-> (plan adi, plandaki bolum_yeni); basili ilan degilse None."""
    ad = next((b["ilan_plani"][lid] for b in B if lid in b.get("ilan_plani", {})), None)
    return ad and (ad, json.loads(LISTE.with_name(f"{ad}.json").read_text(encoding="utf-8")).get("bolum_yeni"))


def ilan_oku(api, lid, yoksa=False):
    L = api.get(f"/listings/{lid}", ok404=yoksa) or {}
    if yoksa and not L:
        return dict(state="yok")
    if str(L.get("listing_id")) != str(lid) or not L.get("state"):
        A.dur(f"ilan {lid} okunamadi")
    return L


def tasi(api, shop, lid, hedef):
    L = ilan_oku(api, lid)                                    # yazimdan hemen once yeniden okunur
    if L["state"] != "active":
        A.dur(f"{lid} yayinda degil ({L['state']}); yazilmadi")
    api.yaz("PATCH", f"/shops/{shop}/listings/{lid}", {"shop_section_id": hedef})
    for i in range(TUR):
        i and time.sleep(A.BEKLE_SN)
        S = ilan_oku(api, lid)
        if S.get("shop_section_id") == hedef:
            break
    fark = sorted(a for a in set(alanlar(L)) | set(alanlar(S)) if alanlar(L).get(a) != alanlar(S).get(a))
    if S.get("shop_section_id") != hedef or fark:
        A.dur(f"{lid}: bolum {S.get('shop_section_id')} (beklenen {hedef}), degisen baska alan {fark}. YENIDEN KOSMA (ilan yeni bolumde oldugu icin PASS verir): once bu kosunun YEDEK.json'u ile elle karsilastir")
    E.log(f"TASINDI {lid} -> {hedef} | {len(alanlar(S))} alan ayni | kota {api.remaining}")


def unutulan(api, shop, B, canli):
    """78 cift, 12 tek burc ve listedekiler disinda YAYINDA ilan (uyari): ana bolumlerde ve bosalan bolumlerde."""
    return [x for b in [*B, *bosalan()] if b.get("no") in IDLER or b in bosalan() for x in _unutulan(api, shop, B, canli, b)]


def _unutulan(api, shop, B, canli, b):
    no = next((canli[a]["shop_section_id"] for a in adlar(b) if a in canli), None)
    if no is None:
        return []
    r, off = [], 0
    while True:
        j = api.get(f"/shops/{shop}/shop-sections/listings", params={"shop_section_ids": no, "limit": 100, "offset": off}) or {}
        s = j.get("results") or []
        r += s
        off += 100
        if len(s) < 100:
            break
    if j.get("count") != len(r):
        A.dur(f"{b['ad']} ilan listesi kesik: {len(r)} / {j.get('count')}")
    bilinen = {i for x in B for i in x.get("ilanlar", [])}
    for k in IDLER.get(b.get("no"), ()):
        with open(A.KOK / "data" / "pod" / k, encoding="utf-8") as f:
            bilinen |= {x["listing_id"] for x in csv.DictReader(f)}
    return [(str(x["listing_id"]), A.duz(x.get("title"))) for x in r if x.get("state") == "active" and str(x["listing_id"]) not in bilinen]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mod", required=True, choices=["kuru", "yaz"])
    ap.add_argument("--confirm", default="")
    ap.add_argument("--ilan", default="")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    B = liste()
    hedef_ad = {i: b["ad"] for b in B for i in b.get("ilanlar", [])}
    if a.mod == "yaz" and (a.confirm != CONFIRM or (a.ilan != "hepsi" and a.ilan not in hedef_ad)):
        A.dur(f"--mod yaz icin --confirm {CONFIRM} ve --ilan <listedeki no> | hepsi")
    key, sec, shop = (os.environ[k] for k in ("ETSY_API_KEY", "ETSY_SHARED_SECRET", "ETSY_SHOP_ID"))
    E.mask(key)
    E.mask(sec)
    store = E.TokenStore(os.environ["TOKEN_FILE"], key, sec)
    if store.needs_refresh():
        store.refresh()
    api = Istemci(store)
    canli = canli_bolumler(api, shop)
    degis, ac = plan_kur(B, canli)
    ilan = {i: ilan_oku(api, i, yoksa=True) for i in hedef_ad}
    no = lambda c, i: int(c[hedef_ad[i]]["shop_section_id"]) if hedef_ad[i] in c else None     # noqa: E731
    simdi = {b["ad"]: next((canli[a] for a in adlar(b) if a in canli), None) for b in B}
    tasinacak = [i for i, L in ilan.items() if L["state"] == "active" and L.get("shop_section_id") != (simdi[hedef_ad[i]] or {}).get("shop_section_id")]
    bekleyen = {i: L["state"] for i, L in ilan.items() if L["state"] != "active"}
    A.kaydet(a.out, "YEDEK.json", dict(bolumler=canli, ilanlar=ilan))
    unut = unutulan(api, shop, B, canli)
    A.kaydet(a.out, "PLAN.json", dict(canli={k: dict(no=v["shop_section_id"], sira=v.get("rank"), ilan=v.get("active_listing_count")) for k, v in canli.items()}, ad_degisecek=degis, acilacak=ac,
                                      tasinacak={i: hedef_ad[i] for i in tasinacak}, yayinda_degil=bekleyen, listede_olmayan=unut, bolumsuz_plan=plansiz()))
    E.log(f"PLAN: ad {degis} | yeni {ac} | tasinacak {tasinacak} | yayinda degil (dokunulmaz) {len(bekleyen)} | kota {api.remaining}")
    for x in unut:
        E.log(f"::warning::listede olmayan yayindaki ilan: {x}")
    yok = [i for i, d in bekleyen.items() if d == "yok"]
    if yok:
        E.log(f"::warning::Etsy'de bulunamayan ilan (404): {yok}")
    if plansiz():
        E.log(f"::warning::bolumu secilmemis urun plani: {plansiz()}")
    if a.mod == "kuru":
        return 0
    sec_ = tasinacak if a.ilan == "hepsi" else [i for i in tasinacak if i == a.ilan]
    if a.ilan != "hepsi" and not sec_:
        A.dur(f"{a.ilan} tasinacaklar arasinda degil ({ilan[a.ilan]['state']}); hicbir sey yazilmadi")
    for i in sec_:                                            # ilk yazimdan ONCE
        p, y = plan_bolumu(B, i), no(canli, i)
        if p and (y is None or p[1] != y):
            A.dur(f"{i}: {p[0]}.json'da bolum_yeni {p[1]}, bolum {y}; once bolum acilir ve numarasi plana yazilir, hicbir sey yazilmadi")
    ihtiyac = (len(degis) + len(ac)) * (1 + TUR) + len(sec_) * (3 + TUR) + 5
    if api.remaining is None or int(api.remaining) < ihtiyac + E.KOTA_SINIRI:
        A.dur(f"kalan kota {api.remaining} < {ihtiyac + E.KOTA_SINIRI}; hicbir sey yazilmadi")
    for ad in sorted(ac, key=lambda x: -len(x.replace('&', '&amp;'))):
        api.yaz("POST", f"/shops/{shop}/sections", {"title": ad})          # cevap gelmezse DUR; sonraki kosu listede bulur
        canli = geri_oku(api, shop, lambda c: ad in c)
        E.log(f"ACILDI {ad} ({canli[ad]['shop_section_id']})")
    for n, eski, yeni in sorted(degis, key=lambda x: (":" not in x[2], -len(x[2].replace("&", "&amp;")))):
        api.yaz("PUT", f"/shops/{shop}/sections/{n}", {"title": yeni})
        canli = geri_oku(api, shop, lambda c: yeni in c and int(c[yeni]["shop_section_id"]) == n and eski not in c)
        E.log(f"AD {eski} -> {yeni} ({n})")
    for i in sec_:
        tasi(api, shop, i, no(canli, i))
    canli = canli_bolumler(api, shop)
    if plan_kur(B, canli) != ([], []):
        A.dur("bolumler plandaki gibi degil")
    A.kaydet(a.out, "SONUC.json", dict(sonuc="PASS", bolumler={k: int(v["shop_section_id"]) for k, v in canli.items()}, tasinan=sec_, kalan=[i for i in tasinacak if i not in sec_], bulunamayan=yok))
    E.log(f"SONUC PASS: {len(canli)} bolum | tasinan {sec_} | kota {api.remaining}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
