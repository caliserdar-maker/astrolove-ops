#!/usr/bin/env python3
"""YAYINDAKI 22 tek burc ilani (Akrep haric 11 burc; basili + dijital): 14 yeni gorsel + gizli aciklama, yeni aciklama, kutu yonergesi, malzeme; posterde 24x30 varsa kalkar.
Serdar 28 Ara 2026 13:40 "Evet, hazırla" yalniz HAZIRLIGA; CANLIYA YAZMAK AYRI ONAY ister. Yazan kod tek_burc_ilan.py'dedir (Akrep'te 24 Ara denendi, ayni kapilar); bu betik
ilan basina plani kurar. Fiyat, baslik, etiket, stok, bolum, yayin durumu yazma yolu yoktur. Icerik tek_burc_toplu.json'dadir.

  --mod yedek   : SALT OKUMA. Her ilanin tamami + gorsel ve film dosyalari.
  --mod kuru    : SALT OKUMA. Yazimdan onceki butun kapilar, ilan ilan.
  --mod yaz     : --confirm TEK_BURC_CANLI (serdar-yayin onayi). Once butun dosyalar, hedefler, ilan kapisi ve siparis anahtari dogrulanir; sonra ilanlar SIRAYLA yazilir ve geri
                  okunur, ilk hatada durur. Yarida kalirsa yeniden kosulur: biten ilan atlanir. Kota yetmezse sonraki ilana baslanmaz.
  --mod geri    : --confirm TEK_BURC_GERI (serdar-yayin onayi). Yazilmis (ya da yarim) ilanlar yedege doner; --ilan ile tek ilan.
  --mod kontrol : SALT OKUMA. Canli hal hedefle karsilastirilir (--hedef yeni | eski).
Ortam: ETSY_API_KEY, ETSY_SHARED_SECRET, ETSY_SHOP_ID, TOKEN_FILE."""
import argparse
import csv
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import tek_burc_ilan as M  # noqa: E402
import toplu_okuma as TO  # noqa: E402

E, dur, kaydet, oku_json = M.E, M.dur, M.kaydet, M.oku_json
KOK = Path(__file__).resolve().parents[2]
TOPLU = json.loads(Path(__file__).with_name("tek_burc_toplu.json").read_text(encoding="utf-8"))
AYAR = KOK / "config/siparis_yeni.json"
ONAY = {"yaz": "TEK_BURC_CANLI", "geri": "TEK_BURC_GERI"}
TESLIM = {"baski": "poster", "dijital": "dijital"}
TABLO = {r["listing_id"]: (r["burc"], TESLIM[r["teslim"]]) for r in csv.DictReader((KOK / "data/pod/tek_burc12_ids.csv").open(encoding="utf-8"))}
ILAN_ISTEK = 95                   # bir ilanin olagan yazimi (sahte magazada, film silme dahil: poster 92, dijital 86; tavan)
YASAK_BURC = "SCORPIO"            # iki Akrep ilani kendi araciyla yazildi


def ilan_mi(C, tur):
    """Bu gercekten o ilan mi: numara + burc tablosu + tur + kutu adlari (basliktan burc tahmin edilmez)."""
    P, kutu = M.PLAN["ilanlar"][tur], sorted(M.duz(q.get("question_text")) for q in C["soru"])
    if C["listing_id"] != P["ilan"] or TABLO.get(P["ilan"]) != (P["burc"], tur) or C["alan"]["listing_type"] != M.TUR[tur] or kutu != sorted(P["kutular"]):
        dur(f"{P['ilan']} beklenen ilan degil: {C['listing_id']} {TABLO.get(C['listing_id'])} {kutu} {C['alan']['listing_type']}")


M.ilan_mi = ilan_mi


def plan_kur(lid):
    burc, tur = TABLO.get(lid) or (None, None)
    if not burc or burc == YASAK_BURC or lid not in TOPLU["ilanlar"]:
        dur(f"taninmayan ilan {lid!r}")
    y = TOPLU["yedek"].get(lid) or {}
    return dict(TOPLU["ilanlar"][lid], ilan=lid, burc=burc, tur=tur, kutular={**TOPLU["kutular"][burc], "Background Color": None}, malzeme=TOPLU["malzeme"][tur],
                kaldir_boy=TOPLU["kaldir_boy"] if tur == "poster" else None, boylar=TOPLU["boylar"] if tur == "poster" else None, yedek_kosu=y.get("kosu", ""), yedek_sha256=y.get("sha256", ""),
                film_sil=TOPLU["film_sil"])          # imzaya girer: film karari yazimdan sonra degisirse "ZATEN TAMAM" denmez, film adimi kosar


def sec(P):
    """Yazan modulu bu ilana baglar: izin listesi yalniz bu numarayi yazar."""
    M.PLAN, M.ILANLAR = {"ilanlar": {P["tur"]: P}}, {P["tur"]: P["ilan"]}


def grup(ad, ilan=""):
    L = TOPLU["gruplar"].get(ad) or dur(f"planda {ad!r} grubu yok")
    if len(set(L)) != len(L):
        dur("grupta ayni ilan iki kez")
    P = [plan_kur(x) for x in L if ilan in ("", x)]
    return P or dur(f"{ilan} bu grupta degil")


def imza(P):
    return M.sha(json.dumps(P, ensure_ascii=False, sort_keys=True).encode())


def hazirla(P, a):
    """Yedek + iki hedef; eksik ya da bozuk dosyada DUR. Etsy'ye istek yok."""
    sec(P)
    y = Path(a.yedek, P["ilan"], P["tur"])
    Y = M.yedek_oku(P, y, P["tur"])
    boylar = list(dict.fromkeys(M.boy(x) for x in Y["secenek"]))
    if P["kaldir_boy"] and P["kaldir_boy"] not in boylar:                # 24x30 bu ilanda daha once kalkmis: secenek hic yazilmaz
        if boylar != P["boylar"] or len(Y["secenek"]) != len(boylar) * 6:
            dur(f"{P['ilan']}: yedekteki boylar beklenen degil: {boylar}")
        P["kaldir_boy"] = None
    yeni, eski = M.hedef_kur(P, Y, False, Path(a.medya, P["burc"], P["tur"]), y), M.hedef_kur(P, Y, True, a.medya, y)
    if not TOPLU["film_sil"]:                            # film karari Serdar'in: varsayilan, ilandaki film oldugu gibi kalir
        yeni["film"] = eski["film"]
    return Y, yeni, eski


def ilan_kapisi(isler):
    """Metin, gorsel yazisi, boy, renk ve siparis sistemi birbiriyle celisiyorsa hicbir ilana yazilmaz (Serdar 25 Ara 2026 "Evet, bağla")."""
    import ilan_kapisi as K
    K.toplu_kapi([(P, (dict(Y, ceviri={}, malzeme=P["malzeme"]), dict(H, ceviri={}, secenek=H["secenek"] if P["tur"] == "poster" else None), None)) for P, (Y, H, _) in _bicim(isler)])


def _bicim(isler):
    """ilan kapisi secenegi (boy, renk, sku, fiyat, acik, ..) sirasinda ister."""
    for P, (Y, H, e) in isler:
        s = [(M.boy(x), next((z[3] for z in x["oz"] if z[0] == M.P_RENK), None), x["sku"], x["fiyat"], x["acik"], True) for x in H["secenek"]]
        yield P, (dict(Y, secenek=None), dict(H, secenek=s), e)


def asama_kapisi(isler, durum):
    """Yazim yalniz plandaki asamada: 'pilot' yalniz pilotu, 'kalan' ancak pilot yazildiktan sonra. Geri alinan ilan listeden cikarilmadan yeniden yazilmaz."""
    asama, pilot, geri_alinan = TOPLU["yazim_asamasi"], TOPLU["gruplar"]["pilot"], TOPLU["geri_alinan"]
    bu = [P["ilan"] for P, _ in isler]
    if asama not in ("pilot", "kalan"):
        dur(f"yazim_asamasi {asama!r}: yazim acik degil; hicbir ilana yazilmadi")
    if asama == "pilot" and set(bu) - set(pilot):
        dur(f"yazim_asamasi pilot: yalniz pilot yazilir ({len(set(bu) - set(pilot))} baska ilan istendi); hicbir ilana yazilmadi")
    if set(bu) - set(pilot) and [x for x in pilot if x not in geri_alinan and oku_json(Path(durum, x + ".json")).get("bitti") != imza(plan_kur(x))]:      # pilotun kendisi 'kalan'da da (yeniden) yazilabilir
        dur("yazim_asamasi kalan ama pilot ilan bu planla bitmemis; hicbir ilana yazilmadi")
    if set(bu) & set(geri_alinan):
        dur(f"geri_alinan listesindeki ilan yazilamaz: {', '.join(sorted(set(bu) & set(geri_alinan)))}; hicbir ilana yazilmadi")


def siparis_kapisi(isler, geri, durum):
    """Yeni metin 'bos kutu = yazi yok' der, yeni Kova gorselleri buyuk Kova-Kova sembolunu gosterir: siparis sistemi ayni sozu tutmuyorsa yazilmaz. Geri donuste tersi aranir."""
    ayar = json.loads(AYAR.read_text(encoding="utf-8"))
    for ad, ilanlar in (("tek_burc_bos_yazisiz", set(TOPLU["ilanlar"])), ("tek_burc_kova_buyuk", {x for x in TOPLU["ilanlar"] if TABLO[x][0] == "AQUARIUS"})):
        acik = ayar.get(ad)
        acik = acik if isinstance(acik, list) else dur(f"siparis anahtari {ad} liste degil")
        if ad == "tek_burc_kova_buyuk" and not geri and set(acik) & ilanlar and ilanlar - set(acik) - set(TOPLU["geri_alinan"]):
            dur(f"siparis anahtari {ad}: Kova posteri ile dijitali birlikte acilir; hicbir ilana yazilmadi")
        bu = [P["ilan"] for P, _ in isler if P["ilan"] in ilanlar]
        kotu = [x for x in bu if (x in acik) == geri]
        if kotu:
            dur(f"siparis anahtari (config/siparis_yeni.json {ad}) bu ilanlarda {'hala acik' if geri else 'kapali'}: {', '.join(kotu)}; hicbir ilana yazilmadi")
        if not geri:                                     # anahtari acik ama yazilmamis ilan bu kosunun disinda kalirsa onun ilani eski, siparis kurali yeni olur
            acikta = [x for x in sorted(ilanlar) if x in acik and x not in bu and not oku_json(Path(durum, x + ".json")).get("bitti")]
            if acikta:
                dur(f"siparis anahtari {ad} bu kosuda yazilmayacak {len(acikta)} ilanda da acik: {', '.join(acikta[:3])}; grup --ilan olmadan yazilmali ya da anahtar geri alinmali; hicbir ilana yazilmadi")


def yaz(api, shop, isler, a, geri):
    rapor, rc = [], 0
    if not geri:                                         # siparis anahtari butun grup icin acik: grup yarida kalirsa yazilmamis ilanin metni ile siparis kurali ayri soz soyler
        n = sum(oku_json(Path(a.durum, P["ilan"] + ".json")).get("bitti") != imza(P) for P, _ in isler)
        if n and api.remaining is None:
            api.get(f"/listings/{isler[0][0]['ilan']}")
        gerek = (n - 1) * ILAN_ISTEK + M.ISTEK + E.KOTA_SINIRI
        if n and int(api.remaining or 0) < gerek:
            kaydet(Path(a.out, "RAPOR.json"), [["GRUP", "KOTA YETMEDI", n, int(api.remaining or 0), gerek]])
            dur(f"kota: kalan {n} ilanin tamamina yetmez ({api.remaining} < {gerek}); hicbir ilana baslanmadi")
    for P, (Y, yeni, eski) in isler:
        sec(P)
        api.lid, tur, ad = P["ilan"], P["tur"], f"{P['burc']} {P['tur']} {P['ilan']}"
        yol, out = Path(a.durum, P["ilan"] + ".json"), Path(a.out, P["ilan"])
        d = oku_json(yol)
        uzak = f"{a.durum_uzak}/{P['ilan']}.json" if a.durum_uzak else ""
        kayit = lambda sart=False, d=d, yol=yol, uzak=uzak: M.durum_kaydet(d, yol, uzak, sart)      # noqa: E731
        if geri and not d.get("basladi"):
            rapor.append([ad, "HIC YAZILMAMIS"])
            continue
        if not geri and d.get("bitti") == imza(P):
            rapor.append([ad, "ZATEN TAMAM"])
            continue
        if api.remaining is None:
            api.get(f"/listings/{P['ilan']}")             # kalan kota basligi
        if int(api.remaining or 0) < M.ISTEK + E.KOTA_SINIRI:
            rapor.append([ad, "KOTA YETMEDI"])
            rc = 1
            break
        d.pop("bitti", None)
        d["basladi"] = imza(P)
        kayit(True)
        once = int(api.remaining)
        try:
            rc = M.uygula(api, shop, tur, P, Y, eski if geri else yeni, d, kayit, out)
        except BaseException as e:
            rapor.append([ad, f"DURDU: {str(e)[:200]}"])
            kaydet(Path(a.out, "RAPOR.json"), rapor)
            raise
        if not rc:
            d.update({} if geri else {"bitti": imza(P)})
            if geri:
                d.pop("basladi", None)
        kayit()
        rapor.append([ad, "FAIL" if rc else "PASS", once - int(api.remaining)])
        kaydet(Path(a.out, "RAPOR.json"), rapor)
        if rc:
            break
    kaydet(Path(a.out, "RAPOR.json"), rapor)
    kalan = len(isler) - len([x for x in rapor if x[1] in ("PASS", "ZATEN TAMAM", "HIC YAZILMAMIS")])
    E.log(f"TOPLU {'geri' if geri else 'yaz'}: {len(isler) - kalan}/{len(isler)} tamam, {kalan} kaldi | kota {api.remaining}")
    return rc


class Okur:
    """toplu_okuma.Hazir'i canli_oku'nun bekledigi gibi gosterir; YALNIZ GET."""
    def __init__(self, hazir, lid):
        self._h, self.lid = hazir, lid

    @property
    def remaining(self):
        return self._h.remaining

    def get(self, path, params=None, ok404=False):
        return self._h.get(path, params=params, ok404=ok404)


def oku(api, shop, isler, a):
    """yedek / kuru / kontrol: yalniz GET. Grup toplu okunur; toplu okumayla FAIL ya da DUR olursa ilan bir kez de kendi uclarindan okunur, son soz onun."""
    ozet, rc = {}, 0
    hz = TO.toplu(api, [P["ilan"] for P, _ in isler], haric=("videos", "personalization") if a.mod == "yedek" else ())
    for P, h in isler:
        sec(P)
        tur, out, d = P["tur"], Path(a.out, P["ilan"]), oku_json(Path(a.durum, P["ilan"] + ".json"))

        def is_(okur):
            if a.mod == "yedek":
                return M.yedek(okur, shop, tur, out)
            Y, yeni, eski = h
            if a.mod == "kuru":
                return M.uygula(okur, shop, tur, P, Y, yeni, {tur: d.get(tur) or {}}, lambda sart=False: dur("kuru kosuda kayit yok"), out, kuru=True)
            return M.kontrol(okur, shop, tur, Y, eski if a.hedef == "eski" else yeni, d.get(tur) or {}, out)
        try:
            r = is_(Okur(hz[P["ilan"]], P["ilan"]))
        except SystemExit as e:
            E.log(f"  toplu okuma: {str(e.code)[:160]}; tekil okunuyor")
            r = 1
        if r:
            api.lid = P["ilan"]
            try:
                r = is_(Okur(TO.tekil(api), P["ilan"]))
            except SystemExit as e:
                E.log(f"::error::{P['burc']} {tur} {P['ilan']}: {str(e.code)[:400]}")
                ozet[P["ilan"]], rc = dict(burc=P["burc"], tur=tur, sonuc="DUR", neden=str(e.code)[:400]), 1
                continue
        ozet[P["ilan"]] = dict(burc=P["burc"], tur=tur, sonuc="FAIL" if r else "PASS", **(oku_json(out / f"OZET_{tur}.json") if a.mod == "yedek" else {}))
        rc |= r
    kaydet(Path(a.out, "TOPLU.json"), dict(mod=a.mod, ilanlar=ozet, kota=api.remaining))
    E.log(f"TOPLU {a.mod}: {len(ozet)} ilan, {'FAIL' if rc else 'PASS'} | kota {api.remaining}")
    return rc


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--mod", required=True, choices=("yedek", "kuru", "kontrol", "yaz", "geri"))
    ap.add_argument("--grup", required=True)
    ap.add_argument("--ilan", default="")
    ap.add_argument("--hedef", choices=("yeni", "eski"), default="yeni")
    ap.add_argument("--confirm", default="")
    ap.add_argument("--medya", default="_medya")
    ap.add_argument("--yedek", default="_yedek")
    ap.add_argument("--durum", default="_work/DURUM")
    ap.add_argument("--durum-uzak", default="")
    ap.add_argument("--out", default="_out")
    a = ap.parse_args(argv)
    if a.mod in ONAY and a.confirm != ONAY[a.mod]:
        dur(f"--confirm {ONAY[a.mod]} gerekli")
    P = grup(a.grup, a.ilan)
    isler = [(p, None if a.mod == "yedek" else hazirla(p, a)) for p in P]      # butun dosyalar ve hedefler ILK istekten once
    if a.mod in ("kuru", "yaz"):
        ilan_kapisi(isler)
    if a.mod == "yaz":
        asama_kapisi(isler, a.durum)
    if a.mod in ONAY:
        siparis_kapisi(isler, a.mod == "geri", a.durum)
    shop = os.environ["ETSY_SHOP_ID"]
    store = E.TokenStore(os.environ["TOKEN_FILE"], os.environ.get("ETSY_API_KEY", ""), os.environ.get("ETSY_SHARED_SECRET", ""))
    if store.needs_refresh():
        store.refresh()
    api = M.Istemci(store)
    return yaz(api, shop, isler, a, a.mod == "geri") if a.mod in ONAY else oku(api, shop, isler, a)


if __name__ == "__main__":
    sys.exit(main())
