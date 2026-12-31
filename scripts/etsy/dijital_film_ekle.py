#!/usr/bin/env python3
"""YAYINDAKI ve FILMSIZ dijital ilana TEK FILM ekler: Ayni Ay, Dolunay Mektuplari, Gok Metro, Ikimizin Akoru (Serdar 31 Ara 2026 11:42 TR "evet": 4 film, once tek ilan).
Baska hicbir alana yazma yolu yoktur. Plan: dijital_film.json (ilan, kapagin Etsy numarasi, filmin sha256'si).

  --mod kuru : SALT OKUMA. Yedek (ILK.json) + film dosyasi, kayit ve canli karsilastirmasi (PLAN.json). Kapak adresi loga yazilir: filmin ilk karesiyle gozle karsilastirilir.
  --mod yaz  : --confirm DIJITAL_FILM_YAZ (is akisinda serdar-yayin onayi). Film yuklenir, yayinda gorunmesi beklenir, ilan geri okunur: filmden baska HICBIR sey degismemis.
               Ilanda bizim olmayan bir film varsa DUR; hicbir film silinmez. Cevabi gelmeyen
               yukleme ayni kosuda TEKRARLANMAZ; sonraki kosu once bekler, film hala yoksa yukler (arada sayfaya gozle bakilir).
  --mod geri : --confirm DIJITAL_FILM_GERI (serdar-yayin onayi). Yalniz bu aracin yukledigi (numarasi kayitta olan) filmi siler; ilan eskisi gibi filmsiz kalir.
Film yalniz NUMARAYLA taninir (DURUM.json, Drive TEMP/DIJITAL_FILM/<urun>). Numarasi ogrenilemeyen film sahiplenilmez: sayfada gozle teyit edilirse numarasi planda
"video_id" olarak yazilir ve yeniden kosulur (kayit kaybolursa da ayni yol). PASS'tan sonra dijital_<urun>.json'a "film" eklenmelidir, yoksa dijital-ilan 'kontrol' film sayisinda FAIL verir.
Ortam: ETSY_API_KEY, ETSY_SHARED_SECRET, ETSY_SHOP_ID, TOKEN_FILE."""
import argparse
import hashlib
import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kapak_film_yaz as F  # noqa: E402  (gercek Etsy'de denenmis parcalar: tek yazimlik istemci, kayit, film yukleme ve bekleme)

K, E, dur, kaydet = F.K, F.E, F.dur, F.kaydet
PLAN = json.loads(Path(__file__).with_name("dijital_film.json").read_text(encoding="utf-8"))
ILK_ILAN = "ayniay"                                     # once tek ilan (--urun ayniay), canli sayfasina gozle bakilir, sonra "kalan" (ayri onay). O zamana kadar oteki ucunun plandaki kapak_no'su null kalir: yazim DUR verir
GRUP = {"kalan": [u for u in PLAN if u != ILK_ILAN]}
CONFIRM = {"yaz": "DIJITAL_FILM_YAZ", "geri": "DIJITAL_FILM_GERI"}
ISTEK = 110                                             # ilan basina en kotu: 7 on okuma + 7 + film (18 bekleme + 1 + 2 yukleme + 18) + son okuma 6 x 7 = 95
EN_BUYUK = 100_000_000                                  # Etsy film siniri 100 MB (docs/U2_ILAN_YAZICI.md)
YOK = "yok"                                             # "onceki film": ilan filmsizdi


def dosya(klasor, P):
    y = Path(klasor)
    if not y.is_file() or hashlib.sha256(y.read_bytes()).hexdigest() != P["film"]["sha256"]:
        dur(f"{P['ilan']}: film dosyasi yok ya da onaylanandan farkli")
    if y.stat().st_size > EN_BUYUK:
        dur(f"{P['ilan']}: film dosyasi 100 MB'tan buyuk")
    return y


def no_bul(k, P, V):
    """Bizim filmin numarasi: kayittan; kayitta yoksa plandaki gozle teyit edilmis numara, o da yalniz canlida (V) gorunuyorsa."""
    n = P["film"].get("video_id")
    return str(k.d["film_no"]) if k.d.get("film_no") else str(n) if n and str(n) in V else None


def ozet(H):
    """Film disindaki her alanin ozeti (aciklama, kapak ve gorseller dahil; ziyaretci sayaclari haric)."""
    x = K.sabit(H)
    alan = {f"ilan.{a}": v for a, v in x["ilan"].items()} | {a: v for a, v in x.items() if a not in ("ilan", "film")} | {"aciklama": K.duz(H["ilan"].get("description"))}
    return {a: hashlib.sha256(json.dumps(v, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:16] for a, v in alan.items()}


def denetle(H, P, k, shop, mod):
    """Canli ilan, kayit ve plan birbirini tutuyor mu -> yazilacak is var mi. Tutmuyorsa DUR."""
    lid, R, V, d = P["ilan"], F.gorseller(H), F.nolar(F.filmler(H["film"])), k.d
    K.ilan_denetle(H["ilan"], lid, shop, "ilan")
    if d.get("listing_id") not in (None, lid):
        dur("kayit baska ilanin")
    if mod != "geri" and P["kapak_no"] and (not R or R[0]["listing_image_id"] != P["kapak_no"]):
        dur(f"{lid}: canlidaki kapak plandaki degil; filmin ilk ve son karesi kapakla ayni olmali, gozle bakilir")
    if mod != "geri" and (d.get("film_no") or d.get("film_suren")) and d.get("film_deneme") != P["film"]["sha256"]:
        dur(f"{lid}: kayittaki film ya da yarim kalan yukleme plandaki film degil; once geri")
    no = no_bul(k, P, V)
    if [x for x in V if x != no]:
        dur(f"{lid}: ilanda taninmayan film var ({V}, kayittaki {no}); hicbir sey yazilmaz. Dogru filmse numarasi dijital_film.json'a video_id olarak yazilir")
    if mod == "geri":
        return bool(no or d.get("film_suren"))
    if d.get("film_sil"):
        dur(f"{lid}: yarim kalan geri var; once geri tamamlanir")
    if no and not V and not d.get("film_suren"):
        dur(f"{lid}: kayittaki film {no} canlida yok (elle silinmis olabilir); once geri kosulur, sonra yaz")
    return not (d.get("film_no") and not d.get("film_suren") and yayinda(H["film"], no))


def yayinda(j, no):
    V = F.filmler(j)
    return F.nolar(V) == [no] and V[0].get("video_state") == "active"


def ekle(api, shop, P, k, yol, H):
    lid, sha = P["ilan"], P["film"]["sha256"]
    if k.d.get("film_suren") and not no_bul(k, P, F.nolar(F.filmler(H["film"]))):      # onceki kosunun cevapsiz yuklemesi gec ortaya cikabilir
        if F.film_bekle(api, lid, bool):
            dur(f"{lid}: onceki yuklemenin filmi ortaya cikti ama numarasi kayitta yok; sayfada gozle bakilir, dogru filmse numarasi dijital_film.json'a video_id olarak yazilir")
    V = F.nolar(F.filmler(api.get(f"/listings/{lid}/videos", ok404=True)))              # yuklemeden HEMEN once
    no = no_bul(k, P, V)
    if [x for x in V if x != no]:
        dur(f"{lid}: film listesi yuklemeden once degisti ({V}); yazilmadi")
    k.yaz(listing_id=lid, film_suren=YOK, film_deneme=sha, taban=k.d.get("taban") or ozet(H))       # Drive'a yazilamazsa DUR: yarida kalan yukleme bilinmeden kalmasin
    if not no:                                           # numara varsa yuklenmis demektir: ikinci kez YUKLENMEZ, yalniz yayina cikmasi beklenir
        no = yukle(api, shop, P, k, yol)
    V = F.film_bekle(api, lid, lambda V: len(V) == 1 and V[0].get("video_state") == "active" and (no is None or F.nolar(V) == [no]))
    if V is None:
        dur(f"{lid}: film gonderildi ({no or 'cevap yok'}) ama yayinda gorunmuyor; yeniden yuklenmedi. Sayfaya bakilir, sonra yeniden kosulur (numarasi bilinen film sayfada da yoksa once geri, sonra yaz)")
    k.yaz(sart=False, sil=("film_suren",), film_no=F.nolar(V)[0])


def yukle(api, shop, P, k, yol):
    """Tek yukleme -> film numarasi (cevap gelmediyse None). Yalniz KESIN 400 bir kez daha denenir (ilk 400 gecici olabilir, B37)."""
    yer, veri = f"/shops/{shop}/listings/{P['ilan']}/videos", {"name": P["film"]["ad"]}
    for deneme in (1, 2):
        try:
            with yol.open("rb") as f:
                y = api.bir("POST", yer, veri, lambda: api.post_file(yer, files={"video": (veri["name"], f, "video/mp4")}, data=veri, tekrar=1))
        except (SystemExit, Exception) as e:  # noqa: BLE001
            E.log(f"::warning::film yukleme cevabi ({deneme}): {type(e).__name__}: {str(e)[:200]}")
            if not F.kesin(e):
                return None                              # belirsiz: film olusmus olabilir
            if deneme == 1 and " -> 400:" in str(e.code):
                time.sleep(F.FILM_SN)
                continue
            k.yaz(sart=False, sil=("film_suren", "film_deneme", "taban"))              # Etsy islemedi: film yok
            raise
        no = str((y or {}).get("video_id") or "") or None
        if no:
            k.yaz(sart=False, film_no=no)                # cevap gelir gelmez: sonraki kosu ikinci kez yuklemesin
        return no


def cikar(api, shop, P, k, H):
    lid, V = P["ilan"], F.nolar(F.filmler(H["film"]))
    no = no_bul(k, P, V)
    if not no and F.film_bekle(api, lid, bool):          # cevapsiz yuklemeden vazgecme: film gec ortaya cikmadiysa yalniz kayit temizlenir
        dur(f"{lid}: onceki yuklemenin filmi ortaya cikti ama numarasi kayitta yok; hicbir sey silinmedi. Sayfada gozle bakilir, dogru filmse numarasi dijital_film.json'a video_id olarak yazilir")
    if V:
        k.yaz(listing_id=lid, film_no=no, film_sil=no, taban=k.d.get("taban") or ozet(H))
        yol = f"/shops/{shop}/listings/{lid}/videos/{no}"
        try:
            api.bir("DELETE", yol, None, lambda: api.delete(yol, ok404=True))
        except (SystemExit, Exception) as e:  # noqa: BLE001
            if F.kesin(e):
                k.yaz(sart=False, sil=("film_sil", "taban"))
                raise
            E.log(f"::warning::film silme cevabi: {str(e)[:200]}")
    if F.film_bekle(api, lid, lambda V: not V) is None:
        dur(f"{lid}: silme istegi gitti ama film {no} hala listede; yeniden kosulur")
    k.yaz(sart=False, sil=("film_no", "film_sil", "film_suren", "film_deneme"))
    E.log(f"  film kaldirildi: {no}")


def son_hal(api, shop, P, k, H, mod, out):
    """Tam geri okuma: film hedefte, baska HICBIR alan (yarim kalan ilk kosudan beri) degismemis."""
    S, kotu, T = None, ["okunamadi"], k.d.get("taban") or ozet(H)
    for i in range(K.TUR):
        i and time.sleep(K.BEKLE_SN)
        try:
            S = K.oku(api, shop, P["ilan"])
        except (SystemExit, Exception) as e:  # noqa: BLE001
            E.log(f"::warning::son okuma: {str(e)[:200]}")
            kotu = ["okunamadi"]
            continue
        tamam = yayinda(S["film"], str(k.d.get("film_no"))) if mod == "yaz" else not F.filmler(S["film"])
        o = ozet(S)
        kotu = ["film"] * (not tamam) + sorted(a for a in {*T, *o} if T.get(a) != o.get(a))
        if not kotu:
            break
    if S:
        kaydet(out, "SONRA.json", S)
    if kotu[:1] not in (["okunamadi"], ["film"]):        # film tamam; baska alan degistiyse bir kez FAIL ile bildirilir, kalici kilit olmaz
        k.yaz(sart=False, sil=("taban",))
    if kotu:
        dur(f"{P['ilan']} geri okuma FAIL: {kotu} (envanter / quantity: arada satis olmus olabilir); ILK.json / SONRA.json karsilastirilmali")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mod", required=True, choices=["kuru", "yaz", "geri"])
    ap.add_argument("--urun", required=True, choices=[*PLAN, *GRUP])
    ap.add_argument("--confirm", default="")
    ap.add_argument("--medya", required=True, help="<medya>/<urun>/film.mp4")
    ap.add_argument("--durum", required=True, help="<durum>/<urun>/DURUM.json")
    ap.add_argument("--uzak", default="", help="kayitlarin Drive koku: <uzak>/<urun>/DURUM.json")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    if a.mod != "kuru" and a.confirm != CONFIRM[a.mod]:
        dur(f"--mod {a.mod} icin --confirm {CONFIRM[a.mod]}")
    urunler = GRUP.get(a.urun, [a.urun])
    if a.mod == "yaz":
        if [u for u in urunler if not PLAN[u]["kapak_no"]]:
            dur("planda kapak numarasi yok; once kuru kosu (kapak gozle filmin ilk karesiyle karsilastirilir). Hicbir sey yazilmadi")
    D = {u: dosya(Path(a.medya, u, "film.mp4"), PLAN[u]) for u in urunler} if a.mod != "geri" else {}
    kayit = {}
    for u in urunler:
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
    api, T, sorun = F.Istemci(store), {}, False
    for u in urunler:                                    # ilk yazimdan ONCE hepsi
        P = PLAN[u]
        H = K.oku(api, shop, P["ilan"])
        kaydet(Path(a.out, u), "ILK.json", H)
        R = F.gorseller(H)
        T[u] = dict(ilan=P["ilan"], durum=H["ilan"].get("state"), film=F.nolar(F.filmler(H["film"])), kapak_no=R[0]["listing_image_id"] if R else None, kapak=R[0].get("url_fullxfull") if R else None)
        try:
            T[u]["is"] = "YAZILACAK" if denetle(H, P, kayit[u], shop, a.mod) else "ZATEN"
        except SystemExit as e:
            T[u]["sorun"], sorun = str(e.code), True
        E.log(f"  {u} {json.dumps(T[u], ensure_ascii=False)}")
    kaydet(a.out, "PLAN.json", dict(T, mod=a.mod, kalan_kota=api.remaining))
    if sorun:
        dur("on kontrol FAIL; hicbir sey yazilmadi")
    E.log(f"ON KONTROL PASS | kota {api.remaining}")
    if a.mod == "kuru":
        return 0
    urunler = [u for u in urunler if T[u]["is"] == "YAZILACAK" or kayit[u].d.get("taban")]      # taban: onceki kosunun son okumasi bitmemis
    if urunler and (api.remaining is None or int(api.remaining) < ISTEK * len(urunler) + E.KOTA_SINIRI):
        dur(f"kalan kota {api.remaining} < {ISTEK * len(urunler) + E.KOTA_SINIRI}; hicbir sey yazilmadi")
    for u in urunler:
        P, k = PLAN[u], kayit[u]
        H = K.oku(api, shop, P["ilan"])                  # oteki ilanlar yazilirken degismis olabilir
        kaydet(Path(a.out, u), "ONCE.json", H)
        if denetle(H, P, k, shop, a.mod):
            ekle(api, shop, P, k, D[u], H) if a.mod == "yaz" else cikar(api, shop, P, k, H)
        son_hal(api, shop, P, k, H, a.mod, Path(a.out, u))
        E.log(f"  {P['ilan']} PASS: film {'eklendi ' + str(k.d.get('film_no')) if a.mod == 'yaz' else 'kaldirildi'}; baska alan degismedi | kota {api.remaining}")
    E.log(f"SONUC PASS: {a.mod} {urunler or 'yazilacak bir sey yoktu'} | kota {api.remaining}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
