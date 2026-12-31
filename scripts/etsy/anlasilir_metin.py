#!/usr/bin/env python3
"""YAYINDAKI anlik urunlerde ANLASILIRLIK duzeltmesi (Serdar 31 Ara 2026 23:03 TR "ok", Baris Anlasmasi 23:19 "Evet"): 22 ilanda aciklamanin belirli cumleleri + iki ilanda (Venus-Mars, Yukselen) indirme dosyalari.
Fiyat, baslik, etiket, kapak, gorsel, film, secenek, durum yazma yolu YOKTUR. Plan: anlasilir_metin.json.

  --mod kuru : SALT OKUMA. Butun ilanlar TEK toplu istekle (aciklama, durum, ceviri) + dosyali ilanlar tam okunur; degisecekler PLAN.json. Yazimdan sonra "kalan is" bos cikar.
  --mod yaz  : --confirm ANLASILIR_METIN_YAZ (is akisinda serdar-yayin onayi). Grubun BUTUN ilanlari ilk yazimdan once kapilardan gecer. Sonra ilan ilan: yedek, aciklama, dosyalar;
               her adim geri okunur, ilk hatada durur. Once yalniz saturndefteri yazilir: onun canli metni yeni degilse baska ilana yazilmaz. Yarida kalirsa ayni komut kaldigi yerden surer (biten ilan canli metninden anlasilir).
  --mod geri : --confirm ANLASILIR_METIN_GERI (serdar-yayin onayi). Ayni yol, eski metin ve eski dosyalar.
Canli metin plandaki "eski" (ya da "yeni") metnin ozetiyle birebir ayni degilse, metni degisecek ilanda ceviri varsa ya da ilan yayinda degilse HICBIR SEY yazilmaz. Parcalar denenmis araclardan:
ilan_metin_toplu (toplu okuma), musteri_duzelt (hedef metin), ilan_link_ekle (yedek, aciklama, geri okuma), galeri_yaz (indirme dosyalari; 30 Ara'da Venus-Mars'ta calisti).
Ortam: ETSY_API_KEY, ETSY_SHARED_SECRET, ETSY_SHOP_ID, TOKEN_FILE."""
import argparse
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import musteri_duzelt as MD  # noqa: E402

G, K, F, E, M, dur, kaydet = MD.G, MD.K, MD.F, MD.E, MD.M, MD.dur, MD.kaydet
PLAN = json.loads(Path(__file__).with_name("anlasilir_metin.json").read_text(encoding="utf-8"))
ILK = "saturndefteri"                                                # once tek ilan, canli sayfaya bakilir
GRUP = {"hepsi": sorted(PLAN, key=lambda u: "dosya" in PLAN[u])}      # dosyali ilanlar sonda
GRUP["kalan"] = [u for u in GRUP["hepsi"] if u != ILK]
CONFIRM = {"yaz": "ANLASILIR_METIN_YAZ", "geri": "ANLASILIR_METIN_GERI"}
OLAGAN = dict(metin=18, dosya=60)                                    # bir ilanda olagan istek; gercek olcum 30 Ara: metin 16 (kosu 52804362264), dosya 33 (kosu 52807014366) + pay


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
        if not self.dosya_ilan or not re.fullmatch(rf"/shops/\d+/listings/{self.dosya_ilan}/files(/\d+)?", yol):
            raise SystemExit(f"YASAK yazma: {m} {yol}")
        super()._izin(m, yol, veri, params)


def gp(P, H):
    """galeri_yaz'in bekledigi plan: gorsel degismez; bugunku gorseller oldugu gibi kabul edilir (kapaklar baska iste degisebilir)."""
    return dict(ilan=P["ilan"], gorsel={}, renk_bagi=0, kimlik=G.nolar(H), dosya=P["dosya"])


def metin_isi(P, canli, hedef):
    return MD.metin_hedefi(P, canli, hedef) if P["metin"] else None


def dosya_isi(P, H, k, hedef, shop):
    """-> indirme dosyalarinda yapilacak is var mi. Tutmuyorsa DUR."""
    if "dosya" not in P:
        return False
    if "taban" not in k.d:
        k.d.pop("kimlik", None)                          # biten isin gorsel numaralari eskir; yalniz yarim iste gecerlidir
    Q = gp(P, H)
    G.denetle(H, Q, k, hedef, shop)
    return G.dosya_denetle(H, Q, k, hedef) or "taban" in k.d


def istek(P, r):
    """Bir ilanda en kotu istek (5xx okuma tekrarlari haric): ilk okuma + aciklama (1 + PATCH 3 deneme + 7 x TUR) + dosya oncesi yeniden okuma + galeri_yaz'in hesabi."""
    return 7 + (4 + 7 * K.TUR if r["metin"] else 0) + (7 + G.istek(dict(gorsel={}, dosya=P["dosya"])) if r["dosya"] else 0)


def olagan(r):
    return sum(OLAGAN[a] for a in r if r[a])


def uygula(api, shop, ad, P, k, hedef, I, out):
    """Aciklama, sonra dosyalar. Yarim kalmis dosya isi varsa (kayitta taban) once o biter: onun karsilastirmasi yarim kalan kosunun metniyle."""
    H = K.oku(api, shop, P["ilan"])
    kaydet(out, "ONCE.json", H)
    K.ilan_denetle(H["ilan"], P["ilan"], shop, "ilan")
    yeni = metin_isi(P, H["ilan"].get("description"), hedef)
    r = dict(metin=bool(yeni), dosya=dosya_isi(P, H, k, hedef, shop))
    gerek = istek(P, r) - 7 + E.KOTA_SINIRI              # ilk okuma yapildi
    if any(r.values()) and (api.remaining is None or int(api.remaining) < gerek):
        dur(f"{ad}: kalan kota {api.remaining} < {gerek}; bu ilana hicbir sey yazilmadi, ayni komut sonra kaldigi yerden surer")
    yarim = bool(k and "taban" in k.d)
    if yarim:
        G.uygula(api, shop, gp(P, H), k, hedef, {}, I, Path(out, "dosya"))
        H = K.oku(api, shop, P["ilan"])
    if yeni:
        K.yaz(api, shop, P["ilan"], H, yeni, out)
        E.log(f"  {P['ilan']} aciklama yazildi, geri okundu")
    if r["dosya"] and not yarim:
        G.uygula(api, shop, gp(P, H), k, hedef, {}, I, Path(out, "dosya"))
    E.log(f"{ad} {P['ilan']} PASS ({hedef}): {[a for a in r if r[a]] or 'zaten bu halde'} | kota {api.remaining}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mod", required=True, choices=["kuru", "yaz", "geri"])
    ap.add_argument("--urun", required=True, choices=[*PLAN, *GRUP])
    ap.add_argument("--confirm", default="")
    ap.add_argument("--medya", required=True, help="eski ve yeni indirme dosyalari: <medya>/<urun>/...")
    ap.add_argument("--durum", required=True, help="<durum>/<urun>/DURUM.json (yoksa bos baslar)")
    ap.add_argument("--uzak", default="", help="kayitlarin Drive klasoru")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    if a.mod != "kuru" and a.confirm != CONFIRM[a.mod]:
        dur(f"--mod {a.mod} icin --confirm {CONFIRM[a.mod]}")
    urunler, hedef = GRUP.get(a.urun, [a.urun]), "eski" if a.mod == "geri" else "yeni"
    if a.mod == "yaz" and a.urun == "hepsi":
        dur(f"once yalniz {ILK} yazilir ve canli sayfaya bakilir, sonra 'kalan'")
    I, kayit = {}, {}
    for u in urunler:
        if "dosya" in PLAN[u]:
            I[u] = G.indirilecekler(Path(a.medya, u), PLAN[u])
            y = Path(a.durum, u, "DURUM.json")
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
    C = M.oku(api, sorted({PLAN[u]["ilan"] for u in [*urunler, ILK]}))      # tek istek (25 ilana kadar); bulunamayan ilan DUR
    kaydet(a.out, "TOPLU.json", C)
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
            r = dict(metin=bool(metin_isi(P, c["aciklama"], hedef)), dosya=False)
            if "dosya" in P:
                H = K.oku(api, shop, P["ilan"])
                kaydet(Path(a.out, u), "ILK.json", H)
                r["dosya"] = dosya_isi(P, H, kayit[u], hedef, shop)
            T[u].update(kalan_is=[x for x in r if r[x]], olagan_istek=olagan(r), en_cok_istek=istek(P, r) if any(r.values()) else 7)
        except SystemExit as e:
            T[u].update(sorun=str(e.code), canli_aciklama=c["aciklama"])
    kaydet(a.out, "PLAN.json", dict(T, mod=a.mod, kalan_kota=api.remaining))
    if [u for u in T if "sorun" in T[u]]:
        dur(f"on kontrol FAIL, hicbir sey yazilmadi: { {u: x['sorun'] for u, x in T.items() if 'sorun' in x} }")
    is_ = [u for u in urunler if T[u]["kalan_is"]]
    if a.mod == "yaz" and [u for u in is_ if u != ILK] and MD.ozet(C[PLAN[ILK]["ilan"]]["aciklama"]) != PLAN[ILK]["ozet"]["yeni"]:
        dur(f"once yalniz {ILK} yazilir ve canli sayfasina bakilir; onun canli metni henuz yeni degil. Hicbir sey yazilmadi")
    # olagan harcama + en pahali ilanin en kotu hali: kota ortada bitip is ikinci onaya kalmasin. Her ilandan once o ilanin en kotu hali ayrica aranir (uygula)
    gerek = sum(T[u]["olagan_istek"] for u in is_) + max([T[u]["en_cok_istek"] - T[u]["olagan_istek"] for u in is_] or [0]) + E.KOTA_SINIRI
    E.log(f"ON KONTROL PASS: {len(urunler)} ilan yayinda, ceviri yok, metin plandaki halde | yapilacak {len(is_)} ilan: { {u: T[u]['kalan_is'] for u in is_} } | yazim icin en az {gerek if is_ else 0} istek | kota {api.remaining}")
    if a.mod == "kuru":
        return 0
    if is_ and (api.remaining is None or int(api.remaining) < gerek):
        dur(f"kalan kota {api.remaining} < {gerek}; hicbir sey yazilmadi")
    for n, u in enumerate(is_, 1):
        uygula(api, shop, u, PLAN[u], kayit.get(u), hedef, I.get(u), Path(a.out, u))
        E.log(f"ILERLEME {n}/{len(is_)}")
    E.log(f"SONUC PASS: {len(is_)} ilan {hedef} halde ({len(urunler) - len(is_)} ilan zaten bu haldeydi) | kota {api.remaining}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
