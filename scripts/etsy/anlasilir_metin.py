#!/usr/bin/env python3
"""YAYINDAKI anlik urunlerde ANLASILIRLIK duzeltmesi (Serdar 31 Ara 2026 23:03 TR "ok", Baris Anlasmasi 23:19 "Evet"): 22 ilanda aciklamanin belirli cumleleri + iki ilanda (Venus-Mars, Yukselen) indirme dosyalari.
Fiyat, baslik, etiket, film, secenek, durum yazma yolu YOKTUR. Plan: anlasilir_metin.json.
EK paketler (anlasilir_metin_ek.json; Serdar 1 Oca 2027 00:08 TR "Evet") adi "acik" listesindeyse ayni ilanin yazimina katilir: dosya_kapak (Saturn, Eklips Kasasi yeni dosyalar;
Saturn, Gok Metro, Merkur yeni kapak = yalniz 1. gorsel), ingilizce (12 ilana "Written in English." satiri). Kapali paketin ilanina, kapagina ve dosyasina dokunulmaz, medyasi da istenmez.

BURC grubu (anlasilir_metin_burc.json; Serdar 1 Oca 2027 08:21 TR "Evet", tek GitHub onayi): burc tarihi cumlesi (Kutlama, Kedi, Kopek, Kaset) + Kaset'in 5 dosyasi + Geri Sayim'in 1. dosyasi.
AYRI plandir, otekilerle birlesmez: yalniz --urun burc. Kaset'in "eski" metni, yukaridaki is bittikten SONRAKI canli metindir; o is bitmeden burc hicbir sey yazmaz. Sonrasinda yukaridaki isi geri almadan once burc geri alinir.

  --mod kuru : SALT OKUMA. Butun ilanlar TEK toplu istekle (aciklama, durum, ceviri) + dosyali ilanlar tam okunur; degisecekler PLAN.json. Yazimdan sonra "kalan is" bos cikar.
  --mod kuru_ek : SALT OKUMA. Kapali paketleri de okur (ikisi de acikken kuru ile ayni).
  --mod yaz  : --confirm ANLASILIR_METIN_YAZ (is akisinda serdar-yayin onayi). Grubun BUTUN ilanlari ilk yazimdan once kapilardan gecer. Sonra ilan ilan: yedek, aciklama, dosyalar;
               kapak; her adim geri okunur, ilk hatada durur. Once yalniz saturndefteri yazilir: onun isi canlida bitmemisse baska ilana yazilmaz. Yarida kalirsa ayni komut kaldigi yerden surer (biten ilan canli metninden anlasilir).
  --mod geri : --confirm ANLASILIR_METIN_GERI (serdar-yayin onayi). Ayni yol, eski metin ve eski dosyalar.
Canli metin plandaki "eski" (ya da "yeni") metnin ozetiyle birebir ayni degilse, metni degisecek ilanda ceviri varsa ya da ilan yayinda degilse HICBIR SEY yazilmaz. Parcalar denenmis araclardan:
ilan_metin_toplu (toplu okuma), musteri_duzelt (hedef metin), ilan_link_ekle (yedek, aciklama, geri okuma), galeri_yaz (indirme dosyalari; 30 Ara'da Venus-Mars'ta calisti; gorsel ustune yazma).
Ortam: ETSY_API_KEY, ETSY_SHARED_SECRET, ETSY_SHOP_ID, TOKEN_FILE."""
import argparse
import copy
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import musteri_duzelt as MD  # noqa: E402

G, K, F, E, M, dur, kaydet = MD.G, MD.K, MD.F, MD.E, MD.M, MD.dur, MD.kaydet
TEMEL, EK, BURC = (json.loads(Path(__file__).with_name(ad).read_text(encoding="utf-8")) for ad in ("anlasilir_metin.json", "anlasilir_metin_ek.json", "anlasilir_metin_burc.json"))
ILK = "saturndefteri"                                                # once tek ilan, canli sayfaya bakilir
PLAN, GRUP = {}, {"burc": sorted(BURC, key=lambda u: "dosya" in BURC[u])}      # dosyali ilanlar sonda


def kur(acik):
    """PLAN ve GRUP = temel plan + adi verilen ek paketler. Bir ilanin metnini, dosyasini ya da kapagini iki yer birden degistiremez."""
    P = copy.deepcopy(TEMEL)
    for ad in acik:
        for u, x in copy.deepcopy(EK["paket"][ad]).items():
            p = P.setdefault(u, dict(ilan=x["ilan"], kaynak=x.get("kaynak", []), metin=[]))
            if p["ilan"] != x["ilan"] or [a for a in ("metin", "dosya", "gorsel") if p.get(a) and x.get(a)]:
                dur(f"ek paket {ad}/{u} temel planla cakisiyor")
            p.update(x)
    PLAN.clear()
    PLAN.update(P)
    GRUP["hepsi"] = sorted(P, key=lambda u: ("dosya" in P[u], "gorsel" in P[u]))      # kapakli, sonra dosyali ilanlar sonda
    GRUP["kalan"] = [u for u in GRUP["hepsi"] if u != ILK]


def kur_burc():
    """PLAN = yalniz burc plani: istemci bu kosuda baska ilana yazamaz."""
    PLAN.clear()
    PLAN.update(copy.deepcopy(BURC))


kur(EK["acik"])
CONFIRM = {"yaz": "ANLASILIR_METIN_YAZ", "geri": "ANLASILIR_METIN_GERI"}
OLAGAN = dict(metin=18, dosya=60, kapak=30)                          # bir ilanda olagan istek; gercek olcum 30 Ara: metin 16 (kosu 52804362264), dosya 33 (kosu 52807014366) + pay; kapak: sahte magazada metin + kapak 41, gercekte olculmedi


class Istemci(G.Istemci):
    """Yalniz plandaki ilanlar; aciklama (K.yaz'in izni) ya da dosya adimindaki tek istek. Baska her yazim YASAK."""

    def _izin(self, m, yol, veri, params=None):
        if str(m).upper() == "GET":
            return
        n = re.match(r"/shops/\d+/listings/(\d+)(?=/|$)", yol)
        if not n or n[1] not in {P["ilan"] for P in PLAN.values()}:
            raise SystemExit(f"YASAK yazma: {m} {yol}")
        if str(m).upper() == "PATCH":
            if self.izin != (yol, veri) or params or set(veri) != {"description"}:
                raise SystemExit(f"YASAK yazma: {m} {yol}")
            return
        P = next(P for P in PLAN.values() if P["ilan"] == n[1])
        if P.get("gorsel") and yol.endswith(f"/listings/{n[1]}/images") and set(veri or {}) == {"rank", "overwrite", "alt_text"} and veri["rank"] in P["gorsel"]:
            G.F.Istemci._izin(self, m, yol, veri, params)    # yalniz galeri_yaz'in o an hazirladigi tek istek
            return
        if not self.dosya_ilan or not re.fullmatch(rf"/shops/\d+/listings/{self.dosya_ilan}/files(/\d+)?", yol):
            raise SystemExit(f"YASAK yazma: {m} {yol}")
        super()._izin(m, yol, veri, params)


def tam(P):
    """Dosyasi ya da kapagi degisen ilan: tam okunur, kaydi (DURUM.json) vardir."""
    return bool(P.get("dosya") or P.get("gorsel"))


def gp(P, H):
    """galeri_yaz'in bekledigi plan. Planda olmayan gorseller bugunku haliyle kabul edilir (baska iste degisebilirler)."""
    return dict(ilan=P["ilan"], gorsel=P.get("gorsel", {}), renk_bagi=0, kimlik=G.nolar(H), dosya=P.get("dosya"))


def metin_isi(P, canli, hedef):
    return MD.metin_hedefi(P, canli, hedef) if P["metin"] else None


def dosya_isi(P, H, k, hedef, shop):
    """-> dict(dosya, kapak): yapilacak is var mi. Tutmuyorsa DUR."""
    if not tam(P):
        return dict(dosya=False, kapak=False)
    if "taban" not in k.d:
        kim = k.d.pop("kimlik", None)                    # biten isin gorsel numaralari eskir; yalniz yarim iste gecerlidir
        if P.get("gorsel"):                              # degisecek kapak ise yalniz numarasiyla taninir: planda bugunku, bizim yazimimizdan sonra kayitta
            if kim:
                k.d["kapak_no"] = kim[0]
            bilinen, canli = k.d.get("kapak_no") or P["kapak_no"], (G.nolar(H) or [None])[0]
            if canli != bilinen:
                dur(f"canlidaki kapak ({canli}) bilinen kapak ({bilinen}) degil; elle ya da baska iste degismis, dokunulmaz")
    Q, yarim = gp(P, H), "taban" in k.d
    kapak = bool(G.denetle(H, Q, k, hedef, shop))
    dosya = G.dosya_denetle(H, Q, k, hedef)
    return dict(dosya=bool(P.get("dosya")) and (dosya or yarim), kapak=kapak or yarim and not P.get("dosya"))


def istek(P, r):
    """Bir ilanda en kotu istek (5xx okuma tekrarlari haric): ilk okuma + aciklama (1 + PATCH 3 deneme + 7 x TUR) + dosya ve kapak oncesi yeniden okuma + galeri_yaz'in hesabi."""
    return 7 + (4 + 7 * K.TUR if r["metin"] else 0) + (7 + G.istek(dict(gorsel=P["gorsel"] if r["kapak"] else {}, dosya=P["dosya"] if r["dosya"] else None)) if r["dosya"] or r["kapak"] else 0)


def olagan(r):
    return sum(OLAGAN[a] for a in r if r[a])


def uygula(api, shop, ad, P, k, hedef, R, I, out):
    """Aciklama, sonra kapak ve dosyalar. Yarim kalmis kapak ya da dosya isi varsa (kayitta taban) once o biter: onun karsilastirmasi yarim kalan kosunun metniyle."""
    H = K.oku(api, shop, P["ilan"])
    kaydet(out, "ONCE.json", H)
    K.ilan_denetle(H["ilan"], P["ilan"], shop, "ilan")
    yeni = metin_isi(P, H["ilan"].get("description"), hedef)
    r = dict(metin=bool(yeni), **dosya_isi(P, H, k, hedef, shop))
    gerek = istek(P, r) - 7 + E.KOTA_SINIRI              # ilk okuma yapildi
    if any(r.values()) and (api.remaining is None or int(api.remaining) < gerek):
        dur(f"{ad}: kalan kota {api.remaining} < {gerek}; bu ilana hicbir sey yazilmadi, ayni komut sonra kaldigi yerden surer")
    yarim = bool(k and "taban" in k.d)
    if yarim:
        G.uygula(api, shop, gp(P, H), k, hedef, R, I, Path(out, "dosya"))
        H = K.oku(api, shop, P["ilan"])
    if yeni:
        K.yaz(api, shop, P["ilan"], H, yeni, out)
        E.log(f"  {P['ilan']} aciklama yazildi, geri okundu")
    if (r["dosya"] or r["kapak"]) and not yarim:
        G.uygula(api, shop, gp(P, H), k, hedef, R, I, Path(out, "dosya"))
    E.log(f"{ad} {P['ilan']} PASS ({hedef}): {[a for a in r if r[a]] or 'zaten bu halde'} | kota {api.remaining}")


def bitti(y, P):
    """Ilanin (acik eklerdeki) dosya ve kapak isi kayda gore bitti mi; metni ayrica canlidan bakilir."""
    d = json.loads(y.read_text(encoding="utf-8")) if y.is_file() else {}
    return "taban" not in d and (not P.get("dosya") or d.get("dosya_taraf") == "yeni") and all((d.get("sha") or {}).get(s) == g["yeni"]["sha256"] for s, g in P.get("gorsel", {}).items())


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mod", required=True, choices=["kuru", "kuru_ek", "yaz", "geri"])
    ap.add_argument("--urun", required=True, choices=sorted({*TEMEL, *GRUP, *(u for x in EK["paket"].values() for u in x)}))
    ap.add_argument("--confirm", default="")
    ap.add_argument("--medya", required=True, help="eski ve yeni indirme dosyalari ve kapaklar: <medya>/<urun>/...")
    ap.add_argument("--durum", required=True, help="<durum>/<urun>/DURUM.json (yoksa bos baslar)")
    ap.add_argument("--uzak", default="", help="kayitlarin Drive klasoru")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    burc = a.urun == "burc"
    if burc and a.mod == "kuru_ek":
        dur("burc ayri plandir; kuru kullanilir")
    kur(EK["paket"] if a.mod == "kuru_ek" else EK["acik"])
    ANA = dict(PLAN) if burc and a.mod != "geri" else {}
    if burc:
        kur_burc()
    if a.urun not in {*PLAN, *GRUP}:
        dur(f"{a.urun} yalniz kapali bir ek pakette; Serdar'in ayri onayi olmadan yazilmaz")
    if a.mod in CONFIRM and a.confirm != CONFIRM[a.mod]:
        dur(f"--mod {a.mod} icin --confirm {CONFIRM[a.mod]}")
    urunler, hedef = GRUP.get(a.urun, [a.urun]), "eski" if a.mod == "geri" else "yeni"
    if a.mod == "yaz" and a.urun == "hepsi":
        dur(f"once yalniz {ILK} yazilir ve canli sayfaya bakilir, sonra 'kalan'")
    R, I, kayit = {}, {}, {}
    for u in urunler:
        y = Path(a.durum, u, "DURUM.json")
        if not tam(PLAN[u]) and y.is_file() and "taban" in json.loads(y.read_text(encoding="utf-8")):
            dur(f"{u}: kapak ya da dosya isi yarim kalmis ama o ek paket kapatilmis; once ek acikken bitirilir")
        if tam(PLAN[u]):
            R[u] = G.dosyalar(Path(a.medya, u), dict(gorsel=PLAN[u].get("gorsel", {})))
            I[u] = G.indirilecekler(Path(a.medya, u), PLAN[u])
            if not y.is_file():
                kaydet(y.parent, y.name, {})
            kayit[u] = F.Kayit(y, f"{a.uzak}/{u}/DURUM.json" if a.uzak else "")
    key, sec, shop = (os.environ[k] for k in ("ETSY_API_KEY", "ETSY_SHARED_SECRET", "ETSY_SHOP_ID"))
    E.mask(key)
    E.mask(sec)
    store = E.TokenStore(os.environ["TOKEN_FILE"], key, sec)
    if store.needs_refresh():
        store.refresh()
    api, T = Istemci(store), {}
    C = M.oku(api, sorted({PLAN[u]["ilan"] for u in [*urunler, *([] if burc else [ILK])]} | {P["ilan"] for P in ANA.values()}))      # 25 ilanda bir istek; bulunamayan ilan DUR
    kaydet(a.out, "TOPLU.json", C)
    yarim = [u for u, P in ANA.items() if P["metin"] and MD.ozet(C[P["ilan"]]["aciklama"]) == P["ozet"]["eski"] or tam(P) and not bitti(Path(a.durum, u, "DURUM.json"), P)]
    if yarim:                                            # yoksa o is Kaset'te bilmedigi metni gorup yarida kilitlenirdi
        dur(f"once 34 ilanin isi biter, sonra burc; bitmeyen: {yarim}. Hicbir sey yazilmadi")
    for u in urunler:                                    # ilk yazimdan ONCE hepsi
        P = PLAN[u]
        c, T[u] = C[P["ilan"]], dict(ilan=P["ilan"], baslik=C[P["ilan"]]["alan"]["title"])
        try:
            if c["alan"]["state"] != "active":
                dur(f"ilan yayinda degil: {c['alan']['state']}")
            if P["metin"] and c["ceviri"]:
                dur(f"ilanda ceviri var ({c['ceviri']}); yeni metinle celisirdi")
            if c["ayna"] not in (None, K.duz(c["aciklama"])):
                E.log(f"::warning::{u}: ilanin kendi dil kaydi (translations) aciklamadan farkli; canli sayfada bakilmali")
            r = dict(metin=bool(metin_isi(P, c["aciklama"], hedef)), dosya=False, kapak=False)
            if tam(P):
                H = K.oku(api, shop, P["ilan"])
                kaydet(Path(a.out, u), "ILK.json", H)
                r.update(dosya_isi(P, H, kayit[u], hedef, shop))
            T[u].update(kalan_is=[x for x in r if r[x]], olagan_istek=olagan(r), en_cok_istek=istek(P, r) if any(r.values()) else 7)
        except SystemExit as e:
            T[u].update(sorun=str(e.code), canli_aciklama=c["aciklama"])
    kaydet(a.out, "PLAN.json", dict(T, mod=a.mod, kalan_kota=api.remaining))
    if [u for u in T if "sorun" in T[u]]:
        dur(f"on kontrol FAIL, hicbir sey yazilmadi: { {u: x['sorun'] for u, x in T.items() if 'sorun' in x} }")
    is_ = [u for u in urunler if T[u]["kalan_is"]]
    if a.mod == "yaz" and not burc and [u for u in is_ if u != ILK] and (MD.ozet(C[PLAN[ILK]["ilan"]]["aciklama"]) != PLAN[ILK]["ozet"]["yeni"] or not bitti(Path(a.durum, ILK, "DURUM.json"), PLAN[ILK])):
        dur(f"once yalniz {ILK} yazilir ve canli sayfasina bakilir; onun isi henuz bitmedi (canli metin ya da kapak ve dosya kaydi). Hicbir sey yazilmadi")
    # olagan harcama + en pahali ilanin en kotu hali: kota ortada bitip is ikinci onaya kalmasin. Her ilandan once o ilanin en kotu hali ayrica aranir (uygula)
    gerek = sum(T[u]["olagan_istek"] for u in is_) + max([T[u]["en_cok_istek"] - T[u]["olagan_istek"] for u in is_] or [0]) + E.KOTA_SINIRI
    E.log(f"ON KONTROL PASS: {len(urunler)} ilan yayinda, ceviri yok, metin plandaki halde | yapilacak {len(is_)} ilan: { {u: T[u]['kalan_is'] for u in is_} } | yazim icin en az {gerek if is_ else 0} istek | kota {api.remaining}")
    if a.mod not in CONFIRM:
        return 0
    if is_ and (api.remaining is None or int(api.remaining) < gerek):
        dur(f"kalan kota {api.remaining} < {gerek}; hicbir sey yazilmadi")
    for n, u in enumerate(is_, 1):
        uygula(api, shop, u, PLAN[u], kayit.get(u), hedef, R.get(u), I.get(u), Path(a.out, u))
        E.log(f"ILERLEME {n}/{len(is_)}")
    E.log(f"SONUC PASS: {len(is_)} ilan {hedef} halde ({len(urunler) - len(is_)} ilan zaten bu haldeydi) | kota {api.remaining}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
