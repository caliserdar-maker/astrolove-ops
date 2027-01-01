#!/usr/bin/env python3
"""YAYINDAKI ilanlarda MUSTERI OKUMASI duzeltmeleri (30 Ara 2026, 10 ilan yabanci musteri gozuyle okundu): aciklamadaki belirli cumleler, kutu yonergesi ve (iki ilanda) tek galeri
gorseli. Fiyat, baslik, etiket, kapak, film, secenek, durum yazma yolu YOKTUR. Plan: musteri_duzelt.json. "kapali" ilanlar hazirdir ama YAZILMAZ (Serdar'in ayri "evet"iyle acilir).

  --mod kuru : SALT OKUMA. Yedek (ONCE.json) + butun kapilar + degisecekler (PLAN.json). Yazimdan sonra yeniden kosulunca "kalan is" bos cikar (son kontrol).
  --mod yaz  : --confirm MUSTERI_DUZELT_YAZ (is akisinda serdar-yayin onayi). Kapilarin HEPSI, grubun butun ilanlarinda ilk yazimdan once. Sonra ilan ilan: aciklama, gorsel, kutu;
               her adim geri okunur, ilk hatada durur. Yarida kalirsa ayni komut kaldigi yerden surer (biten adim canli halinden anlasilir).
  --mod geri : --confirm MUSTERI_DUZELT_GERI (serdar-yayin onayi). Ayni yol, eski metin ve eski gorsel.
isimli_takvim (1 Oca 2027): kisiye ozel iki takvimin 20 ic gorseli ve kutu ornekleri; metin degismez. Kapak numarasi plana yazilmaz, magaza-kapak aracinin KAYIT.json'undan gelir (--kapak-kayit);
yeni kapak yazilmadan "yaz" calismaz. Bugunku ve yeni gorseller yan yana: musteri_tablo.py.
Canli metin plandaki "eski" (ya da "yeni") metnin ozetiyle birebir ayni degilse o ilana HICBIR SEY yazilmaz. Parcalar denenmis araclardan: ilan_link_ekle (yedek, aciklama, geri okuma),
kutu_etiket_yaz (kutu), galeri_yaz (gorsel; kayit ayni yerde: GALERI/DURUM/<urun>), ilan_metin_toplu (toplu okuma: ceviri var mi).
Ortam: ETSY_API_KEY, ETSY_SHARED_SECRET, ETSY_SHOP_ID, TOKEN_FILE."""
import argparse
import hashlib
import html
import json
import os
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import galeri_yaz as G  # noqa: E402
import ilan_metin_toplu as M  # noqa: E402  (yalniz toplu okuma)
from kutu_etiket_yaz import ayni as soru_ayni  # noqa: E402

K, F, E, dur, kaydet = G.K, G.F, G.E, G.dur, G.kaydet
PLAN = json.loads(Path(__file__).with_name("musteri_duzelt.json").read_text(encoding="utf-8"))
GRUP = {"set_ve_dijital": ["ikiliset", "ucluset", "dijitaltakvim"], "istege_bagli": ["ayposteri", "tutulma"], "isimli_takvim": ["isimli_basili", "isimli_dijital"]}
CONFIRM = {"yaz": "MUSTERI_DUZELT_YAZ", "geri": "MUSTERI_DUZELT_GERI"}
OTEKI = {"yeni": "eski", "eski": "yeni"}
KUTU_TUR = 3                                                         # kutu yazimindan sonra tam okuma denemesi
KUTU_UC = "/personalization?supports_multiple_personalization_questions=true"


class Istemci(G.Istemci):
    """Yalniz plandaki ilanlar; aciklama (K.yaz'in izni) ya da o an hazirlanan tek istek (kutu, gorsel). Baska her yazim YASAK."""

    def _izin(self, m, yol, veri, params=None):
        if str(m).upper() == "GET":
            return
        n = re.match(r"/shops/\d+/listings/(\d+)", yol)
        if not n or n[1] not in {P["ilan"] for P in PLAN.values()}:
            raise SystemExit(f"YASAK yazma: {m} {yol}")
        if str(m).upper() == "PATCH":
            if self.izin != (yol, veri) or params or set(veri) != {"description"}:
                raise SystemExit(f"YASAK yazma: {m} {yol}")
            return
        super()._izin(m, yol, veri, params)


def ozet(t):
    return hashlib.sha256(K.duz(t).encode()).hexdigest()


# ---------------------------------------------------------------- hedef
def metin_hedefi(P, canli, hedef):
    """-> yazilacak aciklama; zaten hedefteyse None. Canli metin plandaki iki halden biri degilse DUR."""
    t, kaynak = K.coz(canli), OTEKI[hedef]
    if html.unescape(t) != t:                            # duz yazilmis "&lt;" gibi: gonderimde bozulurdu
        dur("aciklamada cift kodlanmis isaret var; yazilmaz")
    if ozet(t) == P["ozet"][hedef]:
        return None
    if ozet(t) != P["ozet"][kaynak]:
        dur("canli aciklama plandaki eski ve yeni metinden farkli (elle ya da baska aracla degismis); yazilmaz")
    for c in P["metin"] if hedef == "yeni" else P["metin"][::-1]:
        if t.count(c[kaynak]) != 1:
            dur(f"degisecek cumle aciklamada tek degil: {c[kaynak][:60]!r}")
        t = t.replace(c[kaynak], c[hedef])
    if ozet(t) != P["ozet"][hedef]:
        dur("yeni aciklama plandaki ozetle ayni cikmadi")
    if re.search("[–—]", t) or E.metin_yasak_kapisi("PATCH", f"/shops/1/listings/{P['ilan']}", data={"description": t}, mod="ENGEL"):
        dur("yeni aciklamada uzun tire ya da yasak ifade")
    K.beyan(t)
    return t


def linkli(P, hedef):
    """Bu duzeltmenin ekledigi linklerin ilan numaralari; yazarken hepsi yayinda olmali."""
    return sorted({n for c in P["metin"] for n in set(re.findall(r"etsy\.com/listing/(\d+)", c["yeni"])) - set(re.findall(r"etsy\.com/listing/(\d+)", c["eski"]))}) if hedef == "yeni" else []


def kutu_hedefi(P, kutu, hedef):
    """-> yazilacak sorularin tamami; zaten hedefteyse None. Yalniz planlanan yonergeler degisir; soru adi, tur, sinir, zorunluluk, secenek ve sira canlidan aynen."""
    S = M.soru_duz((kutu or {}).get("personalization_questions"))
    if P["kutu"] and [q["question_text"] for q in S] != P["sorular"]:
        dur(f"kutu adlari ya da sirasi beklenen degil: {[q['question_text'] for q in S]}")
    is_ = False
    for k in P["kutu"]:
        q = next(q for q in S if q["question_text"] == k["soru"])
        if q["question_type"] != "text_input" or q.get("instructions") not in (k["eski"], k["yeni"]) or len(k[hedef]) > 120:      # Etsy siniri 120 karakter
            dur(f"kutu {k['soru']!r} beklenen halde degil: {q.get('instructions')!r}")
        is_ |= q["instructions"] != k[hedef]
        q["instructions"] = k[hedef]
    if is_ and E.metin_yasak_kapisi("POST", f"/shops/1/listings/{P['ilan']}/personalization", data={"instructions": " ".join(q.get("instructions") or "" for q in S)}, mod="ENGEL"):
        dur("kutu yonergesinde yasak ifade")
    return S if is_ else None


def isler(P, H, k, hedef, shop):
    """Bir ilanin butun on kapilari -> yapilacak isler. Tutmuyorsa DUR."""
    K.ilan_denetle(H["ilan"], P["ilan"], shop, "ilan")
    r = dict(kutu=kutu_hedefi(P, H["kutu"], hedef), metin=metin_hedefi(P, H["ilan"].get("description"), hedef), gorsel=[])
    if P.get("galeri"):
        r["gorsel"] = G.denetle(H, gp(P), k, hedef, shop) or (["geri okuma"] if "taban" in k.d else [])
    return r


def gp(P):
    return dict(ilan=P["ilan"], **P["galeri"])


def kapak_no(lid, sha, yol, hedef, kuru):
    """magaza-kapak aracinin kaydindan ilanin kapak numarasi. Yazimda plandaki (sha) yeni kapak yazilmis ve geri okunmus olmali; kuru kosuda ve geri donuste baska kapak da olur."""
    x = (json.loads(Path(yol).read_text(encoding="utf-8")).get("ilan") or {}).get(lid) if yol and Path(yol).is_file() else None
    if not x or x.get("suren") or not (kuru or hedef == "eski" or (x.get("yeni") or {}).get("sha256") == sha):
        dur(f"{lid}: kapak kaydi yok, yarim ya da plandaki yeni kapak henuz yazilmamis; once magaza-kapak")
    no = (x.get("yeni") or x["eski"])["no"]
    if type(no) is not int:
        dur(f"{lid}: kapak numarasi okunamadi")
    return no


def istek(P, r, yarim=False):
    """En kotu istek sayisi (5xx okuma tekrarlari haric): ilk okuma + (yarim gorsel isinden sonra) yeniden okuma + aciklama (K: 1 + PATCH 3 deneme + 7 x TUR) + gorsel (G) + kutu (POST 3 deneme)."""
    return 7 * any(r.values()) + 7 * yarim + (4 + 7 * K.TUR if r["metin"] else 0) + (G.istek(gp(P)) if r["gorsel"] else 0) + ((7 + 3 + K.TUR + 7 * KUTU_TUR) if r["kutu"] else 0)


# ---------------------------------------------------------------- yazim
def kutu_yaz(api, shop, P, hedef, out):
    """Kutular tek istekle; sonra kutu ve ilanin geri kalani okunur."""
    lid = P["ilan"]
    H = K.oku(api, shop, lid)
    kaydet(out, "KUTU_ONCE.json", H)
    K.ilan_denetle(H["ilan"], lid, shop, "ilan")
    S = kutu_hedefi(P, H["kutu"], hedef)
    if S is None:
        return
    yol, veri, hata, son = f"/shops/{shop}/listings/{lid}{KUTU_UC}", {"personalization_questions": S}, None, None
    try:
        api.bir("POST", yol, veri, lambda: api.post_json(yol, veri))
    except (SystemExit, Exception) as e:  # noqa: BLE001  cevap kaybolmus olabilir: sonucu geri okuma soyler
        hata = f"{type(e).__name__}: {str(e)[:200]}"
        E.log(f"::warning::kutu yazim cevabi: {hata}")

    def tamam(kutu):
        return soru_ayni(M.soru_duz((kutu or {}).get("personalization_questions")), S)
    for i in range(K.TUR):
        i and time.sleep(K.BEKLE_SN)
        try:
            son = api.get(f"/listings/{lid}/personalization", ok404=True)
        except (SystemExit, Exception) as e:  # noqa: BLE001
            E.log(f"::warning::kutu geri okuma: {str(e)[:200]}")
            son = None
            continue
        if tamam(son):
            break
    else:
        dur(f"kutular beklendigi gibi degismedi (yazim cevabi {hata or 'sorunsuz'}); KUTU_ONCE.json ile karsilastirilmali: {json.dumps(son, ensure_ascii=False)[:600]}")
    kotu = ["okunamadi"]
    for i in range(KUTU_TUR):                            # tam okuma: kutu disinda hicbir sey degismemis (kutunun ilan kaydindaki eski ayna alanlari haric)
        i and time.sleep(K.BEKLE_SN)
        try:
            Y = K.oku(api, shop, lid)
        except (SystemExit, Exception) as e:  # noqa: BLE001
            E.log(f"::warning::son okuma: {str(e)[:200]}")
            continue
        kaydet(out, "KUTU_SONRA.json", Y)
        kotu = [f for f in K.farklar(H, Y) if f != "kutu" and not f.startswith("ilan.personalization")]
        kotu += ["kutu"] * (not tamam(Y["kutu"])) + ["aciklama"] * (ozet(Y["ilan"].get("description")) != P["ozet"][hedef])
        if not kotu:
            E.log(f"  {lid} kutu yonergesi yazildi, geri okundu")
            return
    dur(f"kutu yazildi ama son okuma FAIL: {kotu}; KUTU_ONCE.json / KUTU_SONRA.json karsilastirilmali")


def uygula(api, shop, ad, P, k, hedef, Gd, out):
    """Aciklama, gorsel, kutu sirasiyla. Kutu SONDA: ilan kaydindaki ayna alanlari gec degisirse oteki adimlarin karsilastirmasini bozmasin.
    Yarim kalmis gorsel isi varsa (kayitta taban) once o biter: onun karsilastirmasi yarim kalan kosunun metniyle."""
    H = K.oku(api, shop, P["ilan"])
    kaydet(out, "ONCE.json", H)
    r, yarim = isler(P, H, k, hedef, shop), bool(k and "taban" in k.d)
    gerek = istek(P, r, yarim) - 7 + E.KOTA_SINIRI              # ilk okuma yapildi
    if any(r.values()) and (api.remaining is None or int(api.remaining) < gerek):
        dur(f"{ad}: kalan kota {api.remaining} < {gerek}; bu ilana hicbir sey yazilmadi")

    def gorsel():
        if r["gorsel"]:
            G.uygula(api, shop, gp(P), k, hedef, Gd, {}, Path(out, "gorsel"))
    if yarim:
        gorsel()
        H = K.oku(api, shop, P["ilan"])
    if r["metin"]:
        K.yaz(api, shop, P["ilan"], H, r["metin"], out)
        E.log(f"  {P['ilan']} aciklama yazildi, geri okundu")
    if not yarim:
        gorsel()
    if r["kutu"]:
        kutu_yaz(api, shop, P, hedef, out)
    E.log(f"{ad} {P['ilan']} PASS ({hedef}): {[a for a in r if r[a]] or 'zaten bu halde'} | kota {api.remaining}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mod", required=True, choices=["kuru", "yaz", "geri"])
    ap.add_argument("--urun", required=True, choices=[*PLAN, *GRUP])
    ap.add_argument("--confirm", default="")
    ap.add_argument("--medya", required=True, help="eski ve yeni gorsellerin klasoru")
    ap.add_argument("--durum", required=True, help="<durum>/<urun>/DURUM.json (yoksa bos baslar)")
    ap.add_argument("--uzak", default="", help="kayitlarin Drive klasoru")
    ap.add_argument("--kapak-kayit", default="", help="magaza-kapak KAYIT.json (yalniz kapak_sha olan ilanlar)")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    if a.mod != "kuru" and a.confirm != CONFIRM[a.mod]:
        dur(f"--mod {a.mod} icin --confirm {CONFIRM[a.mod]}")
    urunler, hedef = GRUP.get(a.urun, [a.urun]), "eski" if a.mod == "geri" else "yeni"
    kapali = [u for u in urunler if PLAN[u].get("kapali")]
    if a.mod == "yaz" and kapali:
        dur(f"{kapali} plan dosyasinda kapali: Serdar'in ayri \"evet\"i gerekir")
    Gd, kayit = {}, {}
    for u in urunler:
        if PLAN[u].get("galeri"):
            Gd[u] = G.dosyalar(a.medya, PLAN[u]["galeri"])
            y = Path(a.durum, u, "DURUM.json")
            if not y.is_file():
                kaydet(y.parent, y.name, {})
            kayit[u] = F.Kayit(y, f"{a.uzak}/{u}/DURUM.json" if a.uzak else "")
            if PLAN[u]["galeri"].get("kapak_sha"):       # kapagi magaza-kapak yazar: numarasi her kosuda onun kaydindan, yalniz bellekte; bu aracin kaydindaki eski kapak numarasi kilit olmasin
                no = kapak_no(PLAN[u]["ilan"], PLAN[u]["galeri"]["kapak_sha"], a.kapak_kayit, hedef, a.mod == "kuru")
                for L in (PLAN[u]["galeri"]["kimlik"], kayit[u].d.get("kimlik")):
                    if L:
                        L[0] = no
    key, sec, shop = (os.environ[k] for k in ("ETSY_API_KEY", "ETSY_SHARED_SECRET", "ETSY_SHOP_ID"))
    E.mask(key)
    E.mask(sec)
    store = E.TokenStore(os.environ["TOKEN_FILE"], key, sec)
    if store.needs_refresh():
        store.refresh()
    api, T = Istemci(store), {}
    linkler = {u: linkli(PLAN[u], hedef) for u in urunler}
    ceviri = M.oku(api, sorted({PLAN[u]["ilan"] for u in urunler} | {n for L in linkler.values() for n in L}))      # tek istek; bulunamayan ilan DUR
    for u in urunler:                                    # ilk yazimdan ONCE hepsi
        P, T[u] = PLAN[u], dict(ilan=PLAN[u]["ilan"])
        H = K.oku(api, shop, P["ilan"])
        kaydet(Path(a.out, u), "ILK.json", H)
        try:
            if ceviri[P["ilan"]]["ceviri"]:
                dur(f"ilanda ceviri var ({ceviri[P['ilan']]['ceviri']}); yeni metinle celisirdi")
            if ceviri[P["ilan"]]["ayna"] not in (None, K.duz(H["ilan"].get("description"))):
                E.log(f"::warning::{u}: ilanin kendi dil kaydi (translations) aciklamadan farkli; canli sayfada bakilmali")
            r = isler(P, H, kayit.get(u), hedef, shop)
            if r["metin"] and [n for n in linkler[u] if ceviri[n]["alan"]["state"] != "active"]:
                dur(f"link verilecek ilan yayinda degil: {[n for n in linkler[u] if ceviri[n]['alan']['state'] != 'active']}")
            T[u].update(kalan_is=[x for x in r if r[x]], en_cok_istek=istek(P, r, bool(u in kayit and "taban" in kayit[u].d)))
        except SystemExit as e:
            T[u].update(sorun=str(e.code), canli_aciklama=K.coz(H["ilan"].get("description")))
    kaydet(a.out, "PLAN.json", dict(T, mod=a.mod, kalan_kota=api.remaining))
    if [u for u in T if "sorun" in T[u]]:
        dur(f"on kontrol FAIL, hicbir sey yazilmadi: { {u: x['sorun'] for u, x in T.items() if 'sorun' in x} }")
    E.log(f"ON KONTROL PASS {json.dumps(T, ensure_ascii=False)} | kota {api.remaining}")
    if a.mod == "kuru":
        return 0
    gerek = sum(x["en_cok_istek"] for x in T.values()) + E.KOTA_SINIRI
    if api.remaining is None or int(api.remaining) < gerek:
        dur(f"kalan kota {api.remaining} < {gerek}; hicbir sey yazilmadi")
    for u in urunler:
        uygula(api, shop, u, PLAN[u], kayit.get(u), hedef, Gd.get(u), Path(a.out, u))
    E.log(f"SONUC PASS: {urunler} {hedef} | kota {api.remaining}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
