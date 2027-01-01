#!/usr/bin/env python3
"""Magaza bolumleri (Serdar 1 Oca 2027 00:09, 20 bolumun 7 adi yenilendi; onceki 28 Ara 20 ad, 24 Ara 15 ad). Liste: magaza_bolumleri.json, sirasi magazadaki siradir ("eski": ayni numaranin onceki adlari; "varsa": yalniz canlida varsa beklenir, acilmaz;
"bosalan": ilanlari tasinan, bos kalinca musteriye gorunmeyen, silinmeyen bolum; "yersiz": 20 bolumde yeri olmayan, henuz yayinda olmayan urun planlari). 
Geri alma: --liste geri (magaza_bolumleri_geri_20261231.json: 30 Ara 2026 adlari); canli liste dosyasi degismez.
Her kosuda: ana bolumler ve takvim disindaki bolumlerde yayindaki ilan sayisi, listemizden orada olmasi beklenenle ayni olmali; degilse yaz modu ilk yazimdan once DURUR.

  --mod kuru : SALT OKUMA. Canli bolumler, yapilacak ad degisikligi / yeni bolum / ilan tasima: PLAN.json.
  --mod yaz  : --confirm MAGAZA_BOLUM_YAZ (is akisinda serdar-yayin onayi) + --ilan <no> (pilot) | hepsi. Sira: once musteriye gorunmeyen iki noktali bir ad denenir (ad, numara ve sira geri okunur; Etsy
               kabul etmezse baska hicbir sey degismemis olur), eksik bolum acilir (en uzun ad once), bos bolumlerin, en son da gorunen bolumlerin adi degisir (bolum SILINMEZ, numarasi ayni kalir), YALNIZ YAYINDAKI ilanin YALNIZ bolumu degisir. Her adim geri okunur; ilanin baska alani degisirse DUR. Yeniden kosulabilir: yapilmis adim atlanir.
"tasima_onay" (listede varsa): Serdar'in onayladigi tasimalar, {ilan: bugunku bolum no}. Tasinacak ilan bu listede yoksa ya da baska bolumdeyse yaz modu ilk yazimdan once DURUR; ad degisecekken ya da onayli ilanlardan hicbiri tasinmamisken ilan=hepsi de DURUR (once pilot).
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
LISTELER = {"guncel": "magaza_bolumleri.json", "geri": "magaza_bolumleri_geri_20261231.json"}
LISTE = Path(__file__).with_name(LISTELER["guncel"])
IDLER = {59765723: ("dijital78_ids.csv",), 60204164: ("pod78_ids.csv",), 62121264: ("tek_burc12_ids.csv",)}          # bolum no (ad degisir, numara degismez) -> icinde olmasi beklenen ilan numaralari; bosalan bolumde yalniz listedeki ilanlar beklenir
SAYIMSIZ = {*IDLER, 62117850}          # cok ilanli bolumler (takvim: 78 cift takvimi listede yok); digerlerinde canli sayi listeyle birebir ayni olmali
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


def onay_farki(tasinacak, ilan):
    """Onayli tasima listesine uymayan ilanlar: {ilan: (canli bolum, onaylanan bolum | None)}. Listede "tasima_onay" yoksa (geri alma) bos."""
    onay = json.loads(LISTE.read_text(encoding="utf-8")).get("tasima_onay")
    return {} if onay is None else {i: (ilan[i].get("shop_section_id"), onay.get(i)) for i in tasinacak if onay.get(i) is None or ilan[i].get("shop_section_id") != onay[i]}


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
        if b.get("varsa") and not var:
            continue
        if (b.get("eski") or b.get("no")) and not var:
            A.dur(f"bolum bulunamadi: {adlar(b)}")
        if b.get("no") and int(canli[var[0]]["shop_section_id"]) != b["no"]:
            A.dur(f"{b['ad']}: bolum no {canli[var[0]]['shop_section_id']}, beklenen {b['no']}")
        if not var:
            ac.append(b["ad"])
        elif var[0] != b["ad"]:
            degis.append((int(canli[var[0]]["shop_section_id"]), var[0], b["ad"]))
    for b in bosalan():
        if b["ad"] in canli and int(canli[b["ad"]]["shop_section_id"]) != b["no"]:
            A.dur(f"{b['ad']}: bolum no {canli[b['ad']]['shop_section_id']}, beklenen {b['no']}")
    bos = {a for a in dokunulmaz() & set(canli) if canli[a].get("active_listing_count") == 0}
    yabanci = set(canli) - {a for b in B for a in adlar(b)} - {b["ad"] for b in bosalan()} - bos
    if yabanci or len(canli) + len(ac) > AZAMI_BOLUM:
        A.dur(f"listede olmayan bolum {sorted(yabanci)} ya da sinir asilir ({len(canli)} + {len(ac)})")
    return degis, ac


def sayim_farki(B, canli, ilan):
    """Listemizde olmayan yayindaki ilan tasiyan bolumler: {canli ad: (canli sayi, beklenen)}. Beklenen: numarasi o bolum olan, listedeki yayindaki ilanlar (yanlis bolumde acilmis urun de sayilir)."""
    fark = {}
    for b in B:
        a = next((a for a in adlar(b) if a in canli), None)
        if a is None or b.get("no") in SAYIMSIZ:
            continue
        n = int(canli[a]["shop_section_id"])
        bek = sum(L["state"] == "active" and L.get("shop_section_id") == n for L in ilan.values())
        if canli[a].get("active_listing_count") != bek:
            fark[a] = (canli[a].get("active_listing_count"), bek)
    return fark


def dizi(c, nolar):
    """Bolumlerin magazadaki sirasi (yalniz verilen numaralar)."""
    return [int(x["shop_section_id"]) for x in sorted(c.values(), key=lambda x: x.get("rank") or 0) if int(x["shop_section_id"]) in nolar]


def geri_oku(api, shop, ok, once):
    """once: ilk yazimdan onceki bolumler. Hicbir yazim onlarin sirasini degistirmemeli."""
    nolar = {int(x["shop_section_id"]) for x in once.values()}
    for i in range(TUR):
        i and time.sleep(A.BEKLE_SN)
        c = canli_bolumler(api, shop)
        if ok(c) and dizi(c, nolar) == dizi(once, nolar):
            return c
    A.dur(f"bolum beklenen gibi geri okunmadi (ad, numara ya da sira); canli {sorted(c)} | sira {'ayni' if dizi(c, nolar) == dizi(once, nolar) else 'DEGISTI'}")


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
    global LISTE
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mod", required=True, choices=["kuru", "yaz"])
    ap.add_argument("--confirm", default="")
    ap.add_argument("--ilan", default="")
    ap.add_argument("--liste", choices=list(LISTELER), default="guncel")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    LISTE = LISTE.with_name(LISTELER[a.liste]) if a.liste != "guncel" else LISTE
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
    onaysiz = onay_farki(tasinacak, ilan)
    unut, fark = unutulan(api, shop, B, canli), sayim_farki(B, canli, ilan)
    A.kaydet(a.out, "PLAN.json", dict(canli={k: dict(no=v["shop_section_id"], sira=v.get("rank"), ilan=v.get("active_listing_count")) for k, v in canli.items()}, ad_degisecek=degis, acilacak=ac,
                                      tasinacak={i: hedef_ad[i] for i in tasinacak}, yayinda_degil=bekleyen, listede_olmayan=unut, sayim_farki=fark, onaysiz_tasima=onaysiz, bolumsuz_plan=plansiz()))
    E.log(f"PLAN ({a.liste}): ad {degis} | yeni {ac} | tasinacak {tasinacak} | yayinda degil (dokunulmaz) {len(bekleyen)} | kota {api.remaining}")
    for x in unut:
        E.log(f"::warning::listede olmayan yayindaki ilan: {x}")
    yok = [i for i, d in bekleyen.items() if d == "yok"]
    if yok:
        E.log(f"::warning::Etsy'de bulunamayan ilan (404): {yok}")
    if plansiz():
        E.log(f"::warning::bolumu secilmemis urun plani: {plansiz()}")
    if fark:
        E.log(f"::warning::bolumde listemizde olmayan yayindaki ilan var (canli sayi, beklenen): {fark}")
    if onaysiz:
        E.log(f"::warning::onayli tasima listesine uymayan ilan (canli bolum, onaylanan): {onaysiz}")
    if a.mod == "kuru":
        return 0
    if onaysiz:
        A.dur(f"onayli tasima listesine uymayan ilan (canli bolum, onaylanan): {onaysiz}; hicbir sey yazilmadi")
    onay = json.loads(LISTE.read_text(encoding="utf-8")).get("tasima_onay") or {}
    if onay and a.ilan == "hepsi" and (degis or set(onay) <= set(tasinacak)):          # pilotun adlari yazilip ilani tasinmadan kesilirse de once pilot
        A.dur("ad degisecek ya da onayli ilanlarin hicbiri tasinmamis: once tek ilanla (pilot) kosulur, hepsi degil; hicbir sey yazilmadi")
    if fark:
        A.dur(f"bolumde beklenmeyen yayindaki ilan sayisi (canli, beklenen): {fark}; hicbir sey yazilmadi")
    sec_ = tasinacak if a.ilan == "hepsi" else [i for i in tasinacak if i == a.ilan]
    if a.ilan != "hepsi" and not sec_:
        A.dur(f"{a.ilan} tasinacaklar arasinda degil ({ilan[a.ilan]['state']}); hicbir sey yazilmadi")
    for i in sec_:                                            # ilk yazimdan ONCE
        p, y = plan_bolumu(B, i), (simdi[hedef_ad[i]] or {}).get("shop_section_id")          # adi bu kosuda degisecek bolumun numarasi da belli
        if p and (y is None or p[1] != y):
            A.dur(f"{i}: {p[0]}.json'da bolum_yeni {p[1]}, bolum {y}; once bolum acilir ve numarasi plana yazilir, hicbir sey yazilmadi")
    ihtiyac = (len(degis) + len(ac)) * (1 + TUR) + len(sec_) * (3 + TUR) + 5
    if api.remaining is None or int(api.remaining) < ihtiyac + E.KOTA_SINIRI:
        A.dur(f"kalan kota {api.remaining} < {ihtiyac + E.KOTA_SINIRI}; hicbir sey yazilmadi")
    once, uz = canli, lambda x: -len(x.replace("&", "&amp;"))     # noqa: E731
    gorunur = {x[0]: bool(canli[x[1]].get("active_listing_count")) for x in degis}
    degis = sorted(degis, key=lambda x: (gorunur[x[0]], ":" not in x[2], uz(x[2])))
    deneme = [x for x in degis[:1] if ":" in x[2] and not gorunur[x[0]]]          # ilk yazim: musteriye gorunmeyen bolumde en riskli ad
    for m, x in [*(("PUT", x) for x in deneme), *(("POST", x) for x in sorted(ac, key=uz)), *(("PUT", x) for x in degis if x not in deneme)]:
        if m == "POST":
            api.yaz("POST", f"/shops/{shop}/sections", {"title": x})          # cevap gelmezse DUR; sonraki kosu listede bulur
            canli = geri_oku(api, shop, lambda c: x in c, once)
            E.log(f"ACILDI {x} ({canli[x]['shop_section_id']})")
        else:
            n, eski, yeni = x
            api.yaz("PUT", f"/shops/{shop}/sections/{n}", {"title": yeni})
            canli = geri_oku(api, shop, lambda c: yeni in c and int(c[yeni]["shop_section_id"]) == n and eski not in c, once)
            E.log(f"AD {eski} -> {yeni} ({n}) | sira ayni")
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
