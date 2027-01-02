#!/usr/bin/env python3
"""YAYINDAKI 18 dijital ilana Sevgililer / Galentine's sozleri: aciklamaya BIR cumle + (14 ilanda) 1-3 etiket (Serdar 2 Oca 2027 18:07 TR "Evet, eklensin"). Plan: sevgililer_soz.json.
Ilan basina TEK istek: {"description"} ya da {"description", "tags"}. Baslik, Holiday alani, fiyat, gorsel, film, dosya, durum yazma yolu YOKTUR.

  --mod kuru : SALT OKUMA. Ilanlar tek toplu istekle okunur; degisecekler PLAN.json. Yazimdan sonra "kalan is" bos cikar.
  --mod yaz  : --confirm SEVGILILER_SOZ_YAZ (is akisinda serdar-yayin onayi). Butun ilanlar ilk yazimdan ONCE kapilardan gecer. Sonra ilan ilan: yedek, yazim, geri okuma; ilk fark ya da hatada
               durur, sonraki ilana gecmez. Ilk ilan (dolunay) geri okunmadan oteki 17'ye yazilmaz; tek GitHub onayi yeter (Serdar 1 Oca 2027 22:25 TR "Evet"). Yarida kalirsa ayni komut surer.
  --mod geri : --confirm SEVGILILER_SOZ_GERI (serdar-yayin onayi). Ayni yol, eski aciklama ve eski etiketler (14 Subat'tan sonra). 'hepsi'nde arada degismis ilan atlanir, otekiler doner, kosu sonda FAIL ile o ilani yazar.
yaz modunda HICBIR SEY yazilmaz: canli aciklama + etiketler BIRLIKTE plandaki eski (ya da yeni) hal degilse, baslik beklenen degilse, ilanda ceviri varsa ya da ilan yayinda degilse.
Parcalar denenmis araclardan: ilan_metin_toplu (toplu okuma), ilan_link_ekle (tam okuma, karsilastirma, tek PATCH izni).
Ortam: ETSY_API_KEY, ETSY_SHARED_SECRET, ETSY_SHOP_ID, TOKEN_FILE."""
import argparse
import html
import json
import os
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import musteri_duzelt as MD  # noqa: E402

K, E, M, dur, kaydet = MD.K, MD.E, MD.M, MD.dur, MD.kaydet
PLAN = json.loads(Path(__file__).with_name("sevgililer_soz.json").read_text(encoding="utf-8"))
ILK = next(iter(PLAN))                          # dolunay: ilk yazilan ilan
CONFIRM = {"yaz": "SEVGILILER_SOZ_YAZ", "geri": "SEVGILILER_SOZ_GERI"}
OLAGAN = 18                                     # bir ilanda olagan istek (sahte magazada 16: 7 yedek + 1 durum + 1 yazim + 7 geri okuma)
EN_COK = 7 + 1 + 3 + 7 * K.TUR                  # en kotu: yedek + durum + PATCH 3 deneme + geri okumalar


class Istemci(K.Istemci):
    """Izinli tek yazim: plandaki ilanin plandaki eski ya da yeni hali. Baska her yazim YASAK."""

    def _call(self, method, path, params=None, data=None, ok404=False, json_body=None, tek=False):
        if str(method).upper() != "GET":
            n = re.fullmatch(r"/shops/\d+/listings/(\d+)", path)
            P = next((P for P in PLAN.values() if n and P["ilan"] == n[1]), None)
            if not P or not isinstance(data, dict) or data not in [govde(P, t) for t in ("eski", "yeni")]:
                raise SystemExit(f"YASAK yazma: {method} {path}")
        return super()._call(method, path, params=params, data=data, ok404=ok404, json_body=json_body, tek=tek)


def govde(P, t):
    """Gonderilen tek istek. Etiketi degismeyen ilanda etiket hic gonderilmez; liste virgullu TEK metindir (tekrar eden form alaninin yalniz sonuncusunu tutuyor)."""
    return {"description": P[t]["aciklama"], **({"tags": ",".join(P[t]["etiket"])} if P["eski"]["etiket"] != P["yeni"]["etiket"] else {})}


def metin_kapisi(P, t):
    """Yazilacak halin kendisi (Etsy okunmadan)."""
    a, e = P[t]["aciklama"], P[t]["etiket"]
    if not a or html.unescape(a) != a or K.duz(a) != a or P["eski"]["aciklama"] == P["yeni"]["aciklama"]:
        dur("aciklama bos, cift kodlanmis, bas / son bosluklu ya da eski ile yeni ayni")
    if len(e) != 13 or len(set(e)) != 13 or any(not re.fullmatch(r"[a-z0-9][a-z0-9 ]{0,19}", x) or "  " in x or x != x.strip() for x in e):
        dur("etiketler 13 benzersiz, en cok 20 harf kuralina uymuyor")
    if re.search("[–—]", a) or E.metin_yasak_kapisi("PATCH", f"/shops/1/listings/{P['ilan']}", data=govde(P, t), mod="ENGEL"):
        dur("metinde uzun tire ya da yasak ifade")
    K.beyan(a)


def taraf(aciklama, etiket, P):
    """Canli aciklama ile etiketler BIRLIKTE plandaki hangi hal; ikisi de degilse None."""
    return next((t for t in ("eski", "yeni") if K.duz(aciklama) == P[t]["aciklama"] and sorted(K.duz(x).lower() for x in etiket or []) == sorted(P[t]["etiket"])), None)


def farklar(a, b):
    """Aciklama ve etiket disinda degisen her sey."""
    return [x for x in K.farklar(a, b) if x != "ilan.tags"]


def uygula(api, shop, u, hedef, out):
    P = PLAN[u]
    lid = P["ilan"]
    H = K.oku(api, shop, lid)
    kaydet(out, "ONCE.json", H)
    K.ilan_denetle(H["ilan"], lid, shop, "ilan")
    t = taraf(H["ilan"].get("description"), H["ilan"].get("tags"), P)
    if not t or K.duz(H["ilan"].get("title")) != P["baslik"]:
        dur(f"{u}: canli aciklama, etiket ya da baslik on kontrolden sonra degismis; yazilmadi")
    if t == hedef:
        E.log(f"{u} {lid} zaten {hedef} halde")
        return
    if api.remaining is None or int(api.remaining) < EN_COK - 7 + E.KOTA_SINIRI:
        dur(f"{u}: kalan kota {api.remaining} < {EN_COK - 7 + E.KOTA_SINIRI}; bu ilana hicbir sey yazilmadi, ayni komut sonra kaldigi yerden surer")
    farklar(H, H)                                      # karsilastirma bu yanitlarla calisiyor mu: yazimdan ONCE belli olsun
    L = api.get(f"/listings/{lid}")                    # yazimdan HEMEN once: taslaga gonderilen guncelleme onu yayina alirdi
    if L.get("state") != "active":
        dur(f"{u}: ilan yayinda degil; yazilmadi")
    if any(L.get(x) != H["ilan"].get(x) for x in ("title", "description", "tags")):
        dur(f"{u}: baslik, aciklama ya da etiket yedekten sonra degisti; yazilmadi")
    yol, veri, hata, S = f"/shops/{shop}/listings/{lid}", govde(P, hedef), None, None
    api.izin = (yol, veri)
    try:
        with K.beyan(veri["description"]):
            api.patch(yol, veri)
    except (SystemExit, Exception) as e:  # noqa: BLE001  cevap kaybolmus olabilir: sonucu geri okuma soyler
        hata = f"{type(e).__name__}: {str(e)[:200]}"
        E.log(f"::warning::yazim cevabi: {hata}")
    finally:
        api.izin = None
    for i in range(K.TUR):
        i and time.sleep(K.BEKLE_SN)
        son_ok = False
        try:
            S = K.oku(api, shop, lid)
        except (SystemExit, Exception) as e:  # noqa: BLE001  tek kopuk okuma sonucu gizlemesin
            E.log(f"::warning::geri okuma {i + 1}/{K.TUR}: {type(e).__name__}: {str(e)[:200]}")
            continue
        son_ok = True
        t, fark = taraf(S["ilan"].get("description"), S["ilan"].get("tags"), P), farklar(H, S)
        if t == hedef and not fark:
            break
    if S is None or not son_ok:                        # elde kalan okuma varsa da kopmadan onceki, bayat olabilir
        dur(f"{u}: BELIRSIZ: yazilmis OLABILIR, geri okuma tamamlanamadi; canli ilan bu kosunun ONCE.json'i ile karsilastirilmali (yazim cevabi {hata or 'sorunsuz'})")
    kaydet(out, "SONRA.json", S)
    if t != hedef or fark:
        dur(f"{u}: geri okuma FAIL: {'metin ve etiket dogru' if t == hedef else 'YAZILMADI' if t else 'IKI HALDEN DE FARKLI'}, degisen baska alan {fark}"
            f"{' (quantity / envanter: arada satis olmus olabilir)' if {'ilan.quantity', 'envanter'} & set(fark) else ''}, yazim cevabi {hata or 'sorunsuz'}")
    E.log(f"{u} {lid} PASS ({hedef}): {' + '.join(veri)} yazildi, geri okundu, baska alan degismedi | kota {api.remaining}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mod", required=True, choices=["kuru", "yaz", "geri"])
    ap.add_argument("--urun", required=True, help="hepsi | plandaki tek urun")
    ap.add_argument("--confirm", default="")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    if a.urun != "hepsi" and a.urun not in PLAN:
        dur(f"{a.urun} planda yok")
    if a.mod in CONFIRM and a.confirm != CONFIRM[a.mod]:
        dur(f"--mod {a.mod} icin --confirm {CONFIRM[a.mod]}")
    urunler, hedef = list(PLAN) if a.urun == "hepsi" else [a.urun], "eski" if a.mod == "geri" else "yeni"
    for u in urunler:
        try:
            metin_kapisi(PLAN[u], hedef)
        except SystemExit as e:
            dur(f"{u}: {e.code}")
    key, sec, shop = (os.environ[k] for k in ("ETSY_API_KEY", "ETSY_SHARED_SECRET", "ETSY_SHOP_ID"))
    E.mask(key)
    E.mask(sec)
    store = E.TokenStore(os.environ["TOKEN_FILE"], key, sec)
    if store.needs_refresh():
        store.refresh()
    api, T = Istemci(store), {}
    C = M.oku(api, sorted({PLAN[u]["ilan"] for u in [*urunler, ILK]}))      # 25 ilanda bir istek; bulunamayan ilan DUR
    kaydet(a.out, "TOPLU.json", C)
    for u in urunler:                                  # ilk yazimdan ONCE hepsi
        P = PLAN[u]
        c = C[P["ilan"]]
        t = taraf(c["aciklama"], c["alan"]["tags"], P)
        sorun = (f"ilan yayinda degil: {c['alan']['state']}" if c["alan"]["state"] != "active" else f"ilanda ceviri var ({c['ceviri']}); yeni metinle celisirdi" if c["ceviri"]
                 else f"baslik beklenen degil: {c['alan']['title']!r}" if c["alan"]["title"] != P["baslik"] else "canli aciklama ve etiketler plandaki eski ya da yeni hal degil (elle ya da baska aracla degismis)" if not t else None)
        T[u] = dict(ilan=P["ilan"], canli=t, yazilacak=not sorun and t != hedef, **(dict(sorun=sorun, canli_etiket=c["alan"]["tags"], canli_aciklama=c["aciklama"]) if sorun else {}))
    kaydet(a.out, "PLAN.json", dict(T, mod=a.mod, kalan_kota=api.remaining))
    sorunlu = {u: x["sorun"] for u, x in T.items() if "sorun" in x}
    if sorunlu and not (a.mod == "geri" and a.urun == "hepsi" and len(sorunlu) < len(urunler)):
        dur(f"on kontrol FAIL, hicbir sey yazilmadi: {sorunlu}")
    for u, x in sorunlu.items():                       # geri hepsi: ilanlar birbirinden bagimsiz; degismis ilan atlanir, kosu sonda FAIL verir
        E.log(f"::warning::{u} geri ALINMAYACAK: {x}")
    is_ = [u for u in urunler if T[u]["yazilacak"]]
    gerek = len(is_) * OLAGAN + EN_COK - OLAGAN + E.KOTA_SINIRI if is_ else 0      # olagan harcama + bir ilanin en kotu hali: kota ortada bitip is ikinci onaya kalmasin
    E.log(f"ON KONTROL PASS: {len(urunler)} ilan yayinda, beklenen halde | yazilacak {len(is_)}: {is_} | yazim icin en az {gerek} istek | kota {api.remaining}")
    if a.mod not in CONFIRM:
        return 0
    c = C[PLAN[ILK]["ilan"]]
    if a.mod == "yaz" and is_ and is_[0] != ILK and taraf(c["aciklama"], c["alan"]["tags"], PLAN[ILK]) != "yeni":
        dur(f"once {ILK} yazilir; hicbir sey yazilmadi")
    if is_ and (api.remaining is None or int(api.remaining) < gerek):
        dur(f"kalan kota {api.remaining} < {gerek}; hicbir sey yazilmadi")
    for n, u in enumerate(is_, 1):
        uygula(api, shop, u, hedef, Path(a.out, u))
        E.log(f"ILERLEME {n}/{len(is_)}")
    if sorunlu:
        dur(f"SONUC EKSIK: {len(is_)} ilan eski halde, {len(sorunlu)} ilan atlandi, panelden elle bakilmali: {sorunlu}")
    E.log(f"SONUC PASS: {len(is_)} ilan {hedef} halde ({len(urunler) - len(is_)} ilan zaten bu haldeydi) | kota {api.remaining}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
