#!/usr/bin/env python3
"""YAYINDAKI ilanda GALERI gorsellerini (2. ve sonrasi) sirasi ve alt metniyle degistirir: Ay Posteri, Merkur, Akrep dijital + poster (Serdar 24 Ara 2026 18:32 "Evet",
Soru 233). Kapak, film, yazi, fiyat ve planda olmayan gorseller okunur ama yazilmaz; baska alana yazma yolu yoktur. Plan: galeri.json.

  --mod kuru : SALT OKUMA. Yedek (ILK.json) + dosya, kayit ve canli karsilastirmasi (PLAN.json).
  --mod yaz  : --confirm GALERI_YAZ (is akisinda serdar-yayin onayi). Her gorsel kendi sirasinin USTUNE yazilir (overwrite; ayni iki Akrep ilaninda 24 Ara'da calisti):
               ilan hicbir an eksik gorselle kalmaz, ayri silme istegi yoktur. Renge bagli gorsel degisince bag yeni gorsele tasinir. Ilk sorunda durur, kaldigi yerden surer.
  --mod geri : --confirm GALERI_GERI (serdar-yayin onayi). Ayni yol, "eski" gorsellere doner.
Eski ve yeni dosyalarin HEPSI ilk yazimdan once sha256 ile bulunur (ada bakilmaz). Canlidaki her gorsel yalniz NUMARAYLA taninir: planda "kimlik" (ilk kuru kosudan),
yazimdan sonra bu aracin DURUM.json kaydi. Taninmayan bir gorsel varsa DUR.
Ortam: ETSY_API_KEY, ETSY_SHARED_SECRET, ETSY_SHOP_ID, TOKEN_FILE."""
import argparse
import hashlib
import json
import os
import shutil
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kapak_film_yaz as F  # noqa: E402  (denenmis parcalar: tek yazimlik istemci, kayit, okuma)

K, E, dur, kaydet = F.K, F.E, F.dur, F.kaydet
PLAN = json.loads(Path(__file__).with_name("galeri.json").read_text(encoding="utf-8"))
GRUP = {"akrep": ["akrep_dijital", "akrep_poster"], "kalan": ["merkur", "akrep_dijital", "akrep_poster"]}
CONFIRM = {"yaz": "GALERI_YAZ", "geri": "GALERI_GERI"}


def istek(P):
    """Bir ilan icin en kotu istek (5xx okuma tekrarlari haric): on okuma + gorsel basina 1 okuma + 3 deneme + geri okumalar + renk bagi 3 + son okumalar."""
    return 7 + len(P["gorsel"]) * (4 + K.TUR) + 3 + 7 * K.TUR


def dosyalar(klasor, P):
    """-> {sira: {taraf: yol}}; dosya ozetiyle bulunur, biri eksikse DUR."""
    var = {hashlib.sha256(y.read_bytes()).hexdigest(): y for y in sorted(Path(klasor).rglob("*.jpg"))}
    yok = [f"{s}/{t}" for s, g in P["gorsel"].items() for t in ("eski", "yeni") if g[t]["sha256"] not in var]
    if yok:
        dur(f"gorsel dosyasi yok ya da onaylanandan farkli: {yok}")
    return {s: {t: var[g[t]["sha256"]] for t in ("eski", "yeni")} for s, g in P["gorsel"].items()}


def nolar(H):
    return [x["listing_image_id"] for x in F.gorseller(H)]


def kayitli(P, k):
    """Bilinen gorsel numaralari, sirayla."""
    return list(k.d.get("kimlik") or P["kimlik"] or [])


def denetle(H, P, k, hedef, shop):
    """Canli ilan, plan ve kayit birbirini tutuyor mu -> degisecek siralar. Tutmuyorsa DUR."""
    K.ilan_denetle(H["ilan"], P["ilan"], shop, "ilan")
    R, kim, suren, is_ = F.gorseller(H), kayitli(P, k), k.d.get("suren"), []
    if k.d and str(k.d.get("listing_id")) != P["ilan"]:
        dur("kayit baska ilanin")
    if not kim:
        dur("canlidaki gorsel numaralari planda yok (kimlik); once kuru kosudan yazilir")
    if [x.get("rank") for x in R] != list(range(1, len(R) + 1)) or len(R) != len(kim):
        dur(f"canlida {len(R)} gorsel var, bilinen {len(kim)}; elle bakilmali")
    yabanci = [i for i, (x, no) in enumerate(zip(R, kim), 1) if x["listing_image_id"] != no and str(i) != suren]
    if yabanci:
        dur(f"{yabanci}. siradaki gorsel bilinen degil (elle degismis olabilir); elle bakilmali")
    for s, g in P["gorsel"].items():
        alt, sha = K.duz(R[int(s) - 1].get("alt_text")), (k.d.get("sha") or {}).get(s, g["eski"]["sha256"])
        taraf = next((t for t in ("eski", "yeni") if g[t]["sha256"] == sha), None)
        if not taraf or alt not in ([g["eski"]["alt"], g["yeni"]["alt"]] if s == suren else [g[taraf]["alt"]]):
            dur(f"{s}. gorsel ya da alt metni beklenen degil: {alt!r}; elle bakilmali")
        if s != suren and R[int(s) - 1].get("full_width") != 2000:
            dur(f"{s}. gorsel 2000 px degil; geri donus dogrulanamazdi")
        if s == suren or taraf != hedef:
            is_.append(s)
    if suren and suren not in P["gorsel"]:
        dur("yarim kalan gorsel planda yok")
    if "taban" not in k.d and len(F.bag(H["renk_gorsel"])) != P["renk_bagi"]:      # bos gelen okuma taban sanilmasin: baglar sessizce kaybolurdu
        dur(f"canlida {len(F.bag(H['renk_gorsel']))} renk-gorsel bagi okundu, beklenen {P['renk_bagi']}; biraz sonra yeniden kosulur")
    return sorted(is_, key=lambda s: s != suren)         # sonucu bilinmeyen sira ILK: oteki siralar ancak o bilinince karsilastirilabilir


def ozet(H, P):
    """Degisecek gorseller ve renk bagi disindaki HER alanin ozeti (aciklama, film, fiyat, kapak ve oteki gorseller dahil)."""
    x = K.sabit(H)
    alan = {f"ilan.{a}": v for a, v in x["ilan"].items() if a != "images"} | {a: v for a, v in x.items() if a not in ("ilan", "renk_gorsel")}
    alan |= {"aciklama": H["ilan"].get("description"), "oteki gorseller": [g for i, g in enumerate(F.gorseller(H), 1) if str(i) not in P["gorsel"]]}
    return {a: hashlib.sha256(json.dumps(v, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:16] for a, v in alan.items()}


def gorsel_yaz(api, shop, P, k, s, hedef, yol_):
    lid, g, i = P["ilan"], P["gorsel"][s][hedef], int(s) - 1
    yol, veri = f"/shops/{shop}/listings/{lid}/images", {"rank": s, "overwrite": "true", "alt_text": g["alt"]}
    if E.metin_yasak_kapisi("POST", yol, data=veri, mod="ENGEL"):
        dur(f"{s}. gorselin alt metninde yasak ifade var")
    A = nolar(dict(ilan=api.get(f"/listings/{lid}", params={"includes": "images"})))
    if [a for j, a in enumerate(A) if j != i] != [a for j, a in enumerate(kayitli(P, k)) if j != i]:
        dur("galeri yazim sirasinda degisti; yazilmadi")
    yarim = k.d.get("suren") == s
    k.yaz(suren=s)                                       # ustune yazma tekrarlanabilir: yarim kalirsa sonraki kosu yeniden yukler
    hata = ret = no = n = None
    try:
        with yol_.open("rb") as f:
            y = api.bir("POST", yol, veri, lambda: api.post_file(yol, files={"image": (f"{lid}_{s}.jpg", f, "image/jpeg")}, data=veri, tekrar=3))
        no = (y or {}).get("listing_image_id")
    except (SystemExit, Exception) as e:  # noqa: BLE001
        hata, ret = f"{type(e).__name__}: {str(e)[:200]}", F.kesin(e)
        E.log(f"::warning::{s}. gorsel yukleme cevabi: {hata}")
    for tur in range(K.TUR):
        tur and time.sleep(K.BEKLE_SN)
        try:
            B = F.gorseller(dict(ilan=api.get(f"/listings/{lid}", params={"includes": "images"})))
        except (SystemExit, Exception) as e:  # noqa: BLE001
            E.log(f"::warning::{s}. gorsel geri okuma: {str(e)[:200]}")
            n = None
            continue
        n = [x["listing_image_id"] for x in B]
        if (len(n) == len(A) and n[:i] + n[i + 1:] == A[:i] + A[i + 1:] and n[i] != A[i] and no in (None, n[i])
                and K.duz(B[i].get("alt_text")) == g["alt"] and B[i].get("full_width") == 2000):
            k.yaz(sart=False, sil=("suren",), kimlik=n, sha={**(k.d.get("sha") or {}), s: g["sha256"]})
            E.log(f"  {s}. gorsel degisti: {A[i]} -> {n[i]}")
            return
    if ret and n == A and not yarim:                     # kesin ret VE canli ayni: hicbir sey degismedi
        k.yaz(sart=False, sil=("suren",))
    dur(f"{s}. gorsel beklendigi gibi degismedi (yukleme cevabi {hata or 'sorunsuz'}); canli galeriye bakilmali, sonra yeniden kosulur")


def hedef_bag(T, P, k):
    """Bastaki renk bagi, degisen gorsellerin yeni numaralariyla."""
    yeni = dict(zip(T["kimlik"], kayitli(P, k)))
    return sorted((p, v, yeni.get(g, g)) for p, v, g in T["bag"])


def renk_bagla(api, shop, P, k, T):
    """Renge bagli gorsel degistiyse bag yeni gorsele tasinir. Yalniz canlida duran gorseller baglanir (yarim kosuda eksik kalan bagi sonraki kosu tamamlar)."""
    yol, B = f"/shops/{shop}/listings/{P['ilan']}/variation-images", hedef_bag(T, P, k)
    if not B or F.bag(api.get(yol, ok404=True)) == B:
        return
    var = set(nolar(dict(ilan=api.get(f"/listings/{P['ilan']}", params={"includes": "images"}))))
    veri = {"variation_images": [dict(property_id=p, value_id=v, image_id=g) for p, v, g in B if g in var]}
    if veri["variation_images"]:
        api.bir("POST", yol, veri, lambda: api.post_json(yol, veri))
        E.log(f"  renk-gorsel bagi yazildi: {len(veri['variation_images'])}/{len(B)}")


def son_hal(api, shop, P, k, hedef, T, out):
    """Tam geri okuma: planlanan gorseller hedefte, renk bagi dogru, baska HICBIR alan (yarim kalan ilk kosudan beri) degismemis."""
    S, kotu, asil = None, ["okunamadi"], []
    for i in range(K.TUR):
        i and time.sleep(K.BEKLE_SN)
        try:
            S = K.oku(api, shop, P["ilan"])
        except (SystemExit, Exception) as e:  # noqa: BLE001
            E.log(f"::warning::son okuma: {str(e)[:200]}")
            kotu = ["okunamadi"]
            continue
        R, o = F.gorseller(S), ozet(S, P)
        asil = ["gorsel sirasi"] * (nolar(S) != kayitli(P, k) or [x.get("rank") for x in R] != list(range(1, len(R) + 1)))
        asil += [f"{s}. gorsel" for s, g in P["gorsel"].items() if len(R) < int(s) or K.duz(R[int(s) - 1].get("alt_text")) != g[hedef]["alt"] or (k.d.get("sha") or {}).get(s, g["eski"]["sha256"]) != g[hedef]["sha256"]]
        asil += ["renk bagi"] * (F.bag(S["renk_gorsel"]) != hedef_bag(T, P, k))
        kotu = asil + sorted(a for a in {*T["ozet"], *o} if T["ozet"].get(a) != o.get(a))
        if not kotu:
            break
    if S:
        kaydet(out, "SONRA.json", S)
    if kotu != ["okunamadi"] and not asil:               # is bitti; baska alan degistiyse bir kez FAIL ile bildirilir (satis kalici kilit olmasin)
        k.yaz(sart=False, sil=("taban",))
    if kotu:
        dur(f"{P['ilan']} geri okuma FAIL: {kotu} (envanter: arada satis olmus olabilir); ONCE.json / SONRA.json karsilastirilmali")


def uygula(api, shop, P, k, hedef, D, out):
    H = K.oku(api, shop, P["ilan"])
    kaydet(out, "ONCE.json", H)
    is_ = denetle(H, P, k, hedef, shop)
    T = k.d.get("taban") or dict(kimlik=kayitli(P, k), bag=[list(x) for x in F.bag(H["renk_gorsel"])], ozet=ozet(H, P))
    if is_ and "taban" not in k.d:
        k.yaz(listing_id=P["ilan"], kimlik=kayitli(P, k), taban=T)
    for s in is_:                                        # yedek: degisecek gorsellerin asillari kosu klasorune
        Path(out, "eski").mkdir(parents=True, exist_ok=True)
        shutil.copyfile(D[s]["eski"], Path(out, "eski", f"{s}.jpg"))
    try:
        for s in is_:
            gorsel_yaz(api, shop, P, k, s, hedef, D[s][hedef])
    finally:                                             # yarim kalsa da renk secince dogru gorsel gorunsun; hata asil hatayi ortmesin, eksigi son_hal bildirir
        try:
            renk_bagla(api, shop, P, k, T)
        except (SystemExit, Exception) as e:  # noqa: BLE001
            E.log(f"::warning::renk-gorsel bagi yazilamadi: {str(e)[:200]}")
    son_hal(api, shop, P, k, hedef, T, out)
    E.log(f"  {P['ilan']} PASS: degisen gorseller {is_ or 'yok (zaten)'}; baska alan degismedi | kota {api.remaining}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mod", required=True, choices=["kuru", "yaz", "geri"])
    ap.add_argument("--urun", required=True, choices=[*PLAN, *GRUP])
    ap.add_argument("--confirm", default="")
    ap.add_argument("--medya", required=True, help="eski ve yeni gorsellerin klasoru")
    ap.add_argument("--durum", required=True, help="<durum>/<urun>/DURUM.json (yoksa bos baslar)")
    ap.add_argument("--uzak", default="", help="kayitlarin Drive klasoru: <uzak>/<urun>/DURUM.json")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    if a.mod != "kuru" and a.confirm != CONFIRM[a.mod]:
        dur(f"--mod {a.mod} icin --confirm {CONFIRM[a.mod]}")
    urunler, hedef = GRUP.get(a.urun, [a.urun]), "eski" if a.mod == "geri" else "yeni"
    D, kayit = {u: dosyalar(a.medya, PLAN[u]) for u in urunler}, {}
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
    api, T = F.Istemci(store), {}
    for u in urunler:                                    # ilk yazimdan ONCE hepsi
        P = PLAN[u]
        H = K.oku(api, shop, P["ilan"])
        kaydet(Path(a.out, u), "ILK.json", H)
        T[u] = dict(ilan=P["ilan"], kimlik=nolar(H), renk_bagi=len(F.bag(H["renk_gorsel"])))
        try:
            T[u]["yazilacak"] = denetle(H, P, kayit[u], hedef, shop)
        except SystemExit as e:
            if a.mod != "kuru":
                raise
            T[u]["sorun"] = str(e.code)
            T[u]["alt"] = [K.duz(x.get("alt_text")) for x in F.gorseller(H)]
    kaydet(a.out, "PLAN.json", dict(T, mod=a.mod, kalan_kota=api.remaining))
    if [u for u in T if "sorun" in T[u]]:
        dur(f"on kontrol FAIL {json.dumps(T, ensure_ascii=False)}")
    E.log(f"ON KONTROL PASS {json.dumps(T, ensure_ascii=False)} | kota {api.remaining}")
    if a.mod == "kuru":
        return 0
    gerek = sum(istek(PLAN[u]) for u in urunler) + E.KOTA_SINIRI
    if api.remaining is None or int(api.remaining) < gerek:
        dur(f"kalan kota {api.remaining} < {gerek}; hicbir sey yazilmadi")
    for u in urunler:
        uygula(api, shop, PLAN[u], kayit[u], hedef, D[u], Path(a.out, u))
    E.log(f"SONUC PASS: {urunler} {hedef} gorseller | kota {api.remaining}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
