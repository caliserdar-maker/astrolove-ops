#!/usr/bin/env python3
"""YAYINDAKI butun ilanlarin KAPAGINI (1. gorsel) ve onun alt metnini degistirir; ilan basina 3 istek (renk-gorsel bagi olanda 5, bag kapaga bagliysa ya da duserse 7). Baska HICBIR alana yazma yolu yoktur.
Serdar 1 Oca 2027 11:03 TR: "317 ilanin tamami ve bundan sonraki tum yeni urunler icin bu kural gecerli olacak". HANGI kapagin yazilacagi koda degil onaylanan listeye baglidir:
Drive MAGAZA_KAPAK/<grup>/LISTE.json [{ilan, ad, alt, sha256}] + <ilan>.jpg; yazan kosu listenin sha256'sini ister (--liste-sha), gorulenden baska liste yazilamaz. Ayrinti: docs/MAGAZA_KAPAK.md

  --mod kuru    : SALT OKUMA. Listedeki (--liste yoksa yayindaki butun) ilanlarin bugunku kapagi, renk bagi ve ozetleri KAYIT.json'a; eski kapaklar Etsy'nin resim adresinden (hak harcamaz) --eski klasorune. PLAN.json.
  --mod deneme  : --confirm KAPAK_YAZ (serdar-yayin onayi). Listeden 1 renk bagli + 1 indirilebilir ilan, ONCE ve SONRA butun uclar tam okunur. Sonra canli sayfaya bakilir.
  --mod kalan   : --confirm KAPAK_YAZ (serdar-yayin onayi). Gerisi. Denemeler tamam degilse baslamaz. Ilk sorunda durur; yeniden kosulunca kaldigi yerden surer.
  --mod geri    : --confirm KAPAK_GERI (serdar-yayin onayi). --ilan no,no | hepsi: yalniz bu aracin yazdigi kapaklar eski resme doner.
  --mod kontrol : SALT OKUMA. Yazilan kapaklar yerinde mi, oteki gorseller, film, kutular ve fiyatlar kuru kosudaki gibi mi; ornek ilanlarda ozellikler, indirme dosyalari ve renk bagi da.
Panelden elle degismis kapaga DOKUNULMAZ: numarasi kayittaki degilse ya da alt metni zaten listedekiyse atlanir, raporda yazar. Tek istisna: listede "ustune" ile o gorsel numarasi yazan ilan.
Yazma karari yalniz ilanin KENDI ucundan, yazimdan hemen once verilir; toplu okuma yedek, eleme ve son kontrol icindir (/etsy-istek-azaltma kurali).
Ortam: ETSY_API_KEY, ETSY_SHARED_SECRET, ETSY_SHOP_ID, TOKEN_FILE."""
import argparse
import hashlib
import json
import os
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kapak_film_yaz as F  # noqa: E402  (denenmis parcalar: tek yazimlik istemci, kayit, bag)
import toplu_okuma as TO  # noqa: E402

K, E, dur, kaydet = F.K, F.E, F.dur, F.kaydet
CONFIRM = {"deneme": "KAPAK_YAZ", "kalan": "KAPAK_YAZ", "geri": "KAPAK_GERI"}
PX, AZAMI_BAYT = 2000, 10 * 1000 * 1000
CDN = re.compile(r"https://i\.etsystatic\.com/[\w./-]+")
ISTEK = 42                       # ilan basina en kotu (5xx okuma tekrarlari haric): 1 + bag 1 + 3 yukleme + 6 geri okuma + bag 1 + 1 + 6 + deneme ilaninda tam okuma 2 x 7 + karar tazeleme 1 = 34
ELLE_SINIR = 1798790400         # 1 Oca 2027 11:00 TR: Serdar kapaklari panelden elle degistirmeye 11:31'de basladi; bundan sonra yuklenmis ve bizim olmayan kapak elle eklenmis sayilir
ORNEK = 15                       # sonda ozellik + dosya + bag okunan ilan (Merkez 1 Oca 11:06: 10-15)
YARIM = {"suren", "taban", "degisim", "kf_taban", "kapak_suren", "film_suren", "film_sil"}      # oteki araclarin yarim is isaretleri


# ---------------------------------------------------------------- liste
def jpeg_boyu(b, kanal=(3,)):
    """JPEG basligindan (en, boy); okunamazsa ya da renk kanali sayisi kanal'da yoksa None (1 gri, 3 renkli, 4 CMYK)."""
    i = 2
    while b[:2] == b"\xff\xd8" and i + 9 <= len(b) and b[i] == 0xFF:
        m = b[i + 1]
        if 0xC0 <= m <= 0xCF and m not in (0xC4, 0xC8, 0xCC):
            return (int.from_bytes(b[i + 7:i + 9], "big"), int.from_bytes(b[i + 5:i + 7], "big")) if b[i + 9:i + 10] and b[i + 9] in kanal else None
        i += 1 if m == 0xFF else 2 + int.from_bytes(b[i + 2:i + 4], "big")
    return None


def liste_oku(klasor, sha=""):
    """LISTE.json + <ilan>.jpg -> ({ilan: satir}, listenin sha256'si). Tek satir bile tutmazsa DUR."""
    y = Path(klasor, "LISTE.json")
    if not y.is_file():
        dur("LISTE.json yok")
    ozet_, L, kotu = hashlib.sha256(y.read_bytes()).hexdigest(), json.loads(y.read_text(encoding="utf-8")), []
    if sha and sha != ozet_:
        dur(f"liste onaylanan liste degil: {ozet_}")
    for x in L:
        lid, alt = str(x.get("ilan")), x.get("alt") or ""
        g = Path(klasor, lid + ".jpg")
        b = g.read_bytes() if re.fullmatch(K.NO, lid) and g.is_file() else b""
        if not b or hashlib.sha256(b).hexdigest() != x.get("sha256"):
            kotu.append(f"{lid}: dosya yok ya da ozeti baska")
        elif jpeg_boyu(b) != (PX, PX) or len(b) > AZAMI_BAYT:
            kotu.append(f"{lid}: {PX} x {PX} JPG degil ya da 10 MB'tan buyuk ({jpeg_boyu(b)}, {len(b)})")
        if not 1 <= len(alt) <= 250 or K.duz(alt) != alt or re.search(r"\s{2,}|[^\S ]|[–—]|AstroLove(?!Art)", alt) or E.metin_yasak_kapisi("POST", "/shops/1/listings/1/images", data={"alt_text": alt}):
            kotu.append(f"{lid}: alt metin bos, 250 harften uzun, cift bosluklu ya da yasak ifadeli")
        if "ustune" in x and (type(x["ustune"]) is not int or x["ustune"] < 1):
            kotu.append(f"{lid}: ustune bir gorsel numarasi degil")
    for a in ("ilan", "sha256"):
        v = [str(x.get(a)) for x in L]
        kotu += [f"{a} iki kez: {s}" for s in sorted({s for s in v if v.count(s) > 1})]
    if kotu or not L:
        dur(f"liste bozuk: {kotu[:20] or 'bos'}")
    return {str(x["ilan"]): x for x in L}, ozet_


def yasakli(alt):
    return any(x[0] == "KESIN" for x in E.metin_yasak_kapisi("POST", "/shops/1/listings/1/images", data={"alt_text": alt}, mod="UYARI"))


# ---------------------------------------------------------------- okuma
def gorseller(L):
    return F.gorseller(dict(ilan=L))


def alanlar(L):
    """Ilan kaydi (1. gorsel haric) -> {grup: ozet}; ziyaretci sayaclari ve zaman damgalari haric."""
    x = {a: v for a, v in L.items() if a not in K.OYNAK and not a.endswith(("_timestamp", "_tsz"))}
    G = {"metin": [x.pop(a, None) for a in ("title", "description", "tags", "translations", "url")], "oteki gorseller": gorseller(L)[1:], "film": x.pop("videos", None), "kutular": x.pop("personalization", None),
         "adet": x.pop("quantity", None), **{f"ilan.{a}": v for a, v in x.items() if a != "images"}}
    return {a: hashlib.sha256(json.dumps(v, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:16] for a, v in G.items()}


def farklar(a, b):
    return sorted(k for k in {*a, *b} if a.get(k) != b.get(k))


def fiyat_ozeti(V):
    """Secenekler + fiyatlar; adet haric (satisla degisir)."""
    def sade(v):
        return {k: sade(w) for k, w in v.items() if k != "quantity"} if isinstance(v, dict) else [sade(w) for w in v] if isinstance(v, list) else v
    return hashlib.sha256(json.dumps(sade(V), sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:16]


def yayindakiler(api, shop):
    no, toplam = [], None
    while toplam is None or len(no) < toplam:
        j = api.get(f"/shops/{shop}/listings", params={"state": "active", "limit": 100, "offset": len(no)}) or {}
        r, toplam = [str(x["listing_id"]) for x in j.get("results") or []], j.get("count")
        if not r or type(toplam) is not int:
            break
        no += r
    if not no or len(set(no)) != len(no) or len(no) != toplam:
        dur(f"yayindaki ilan listesi eksik okundu: {len(set(no))} / {toplam}")
    return no


def toplu(api, idler, envanter):
    """-> ({ilan: kayit}, {ilan: fiyat ozeti}); 100 ilan basina 1 (envanterle 2) istek. Yalniz yedek, eleme ve kontrol icin."""
    R, V = {}, {}
    for i in range(0, len(idler), TO.AZAMI):
        p = {"listing_ids": ",".join(idler[i:i + TO.AZAMI])}
        R.update({str(x.get("listing_id")): x for x in (api.get("/listings/batch", params={**p, "includes": TO.EK}) or {}).get("results") or []})
        if envanter:
            V.update({str(x.get("listing_id")): x.get("inventory") for x in (api.get("/listings/batch/inventory", params=p) or {}).get("results") or []})
    eksik = [i for i in idler if not isinstance((R.get(i) or {}).get("images"), list) or not R[i]["images"] or envanter and not (V.get(i) or {}).get("products")]
    if eksik:
        dur(f"toplu okumada eksik ilan: {eksik[:20]}")
    return {i: R[i] for i in idler}, {i: fiyat_ozeti(V[i]) for i in idler if envanter}


def bag_oku(api, shop, lid):
    return [list(x) for x in F.bag(api.get(f"/shops/{shop}/listings/{lid}/variation-images", ok404=True))]


def ek_ozet(api, shop, lid):
    """Toplu ucu olmayan iki parca (2 istek)."""
    s = f"/shops/{shop}/listings/{lid}"
    return {a: hashlib.sha256(json.dumps(v, sort_keys=True).encode()).hexdigest()[:16] for a, v in (("ozellik", api.get(s + "/properties")), ("dosya", api.get(s + "/files", ok404=True)))}


# ---------------------------------------------------------------- eleme
def sec(L, kay, hedef):
    """Canli kayit + bu aracin kaydi -> "yaz" | "tamam" | atlama nedeni. hedef: dict(sha256, alt, ustune) ya da geri icin None.
    ustune: listede yazan gorsel numarasi; Serdar'in elle yukledigi O kapagin ustune yazilabilir. Numara tutmazsa (kapak yine degisti) elle degisen kapak kurali aynen surer."""
    R = gorseller(L)
    if L.get("state") != "active":
        return f"yayinda degil ({L.get('state')})"
    if [x.get("rank") for x in R] != list(range(1, len(R) + 1)):
        return "gorsel sirasi bozuk okundu"
    no, alt, son, suren = R[0]["listing_image_id"], K.duz(R[0].get("alt_text")), kay.get("yeni"), kay.get("suren")
    if suren and no != suren["no"]:                      # cevabi gorulmeden kesilen yukleme: kapak degismis
        return "yaz" if alt == suren["alt"] else "yarim kalan yuklemeden sonra baska kapak var; elle bakilmali"
    if hedef is None:                                    # geri; yukleme hic islenmediyse duran eski kapaga dokunulmaz
        return "yaz" if son and no == son["no"] else "tamam" if no == kay["eski"]["no"] else "kapak elle degismis"
    if son and no == son["no"]:
        return "tamam" if (son["sha256"], son["alt"]) == (hedef["sha256"], hedef["alt"]) and not suren else "yaz"
    if no != kay["eski"]["no"]:
        return "kapak elle degismis"
    izin = suren or hedef.get("ustune") == no
    if kay["eski"].get("elle") and not izin:
        return "kapak elle yenilenmis (1 Oca 11:00'den sonra yuklenmis)"
    return "alt metin zaten listedeki: kapak elle eklenmis sayildi" if alt == hedef["alt"] and not izin else "yaz"


def yarim_isler(klasor):
    """Oteki araclarin kayitlarinda yarim isi olan ilanlar: onlara dokunulmaz (o isin karsilastirma tabani bozulurdu)."""
    out = {}
    for y in Path(klasor).rglob("*.json") if klasor else ():
        d = json.loads(y.read_text(encoding="utf-8"))
        if isinstance(d, dict) and YARIM & set(d):
            no = str(d.get("listing_id") or y.stem)
            if not re.fullmatch(K.NO, no):
                dur(f"yarim kalmis bir isin ilani okunamadi: {y}")
            out[no] = str(y.relative_to(klasor))
    return out


# ---------------------------------------------------------------- yazim
def bagi_kur(api, shop, lid, hedef, out):
    """Renk-gorsel bagi hedefteki gibi mi; degilse bir kez yazilir ve geri okunur."""
    hedef = sorted(hedef)
    if bag_oku(api, shop, lid) == hedef:
        return
    yol, veri = f"/shops/{shop}/listings/{lid}/variation-images", {"variation_images": [dict(property_id=p, value_id=v, image_id=g) for p, v, g in hedef]}
    try:
        api.bir("POST", yol, veri, lambda: api.post_json(yol, veri))
    except (SystemExit, Exception) as e:  # noqa: BLE001  sonucu geri okuma soyler
        E.log(f"::warning::{lid} renk bagi cevabi: {type(e).__name__}: {str(e)[:200]}")
    for i in range(K.TUR):
        i and time.sleep(K.BEKLE_SN)
        b = bag_oku(api, shop, lid)
        if b == hedef:
            E.log(f"  {lid}: renk-gorsel bagi yeniden yazildi ({len(hedef)})")
            return
    kaydet(out, f"{lid}_BAG.json", dict(hedef=hedef, canli=b))
    dur(f"{lid}: renk-gorsel bagi geri kurulamadi; kosu ciktisindaki {lid}_BAG.json'dan elle bakilmali")


def yaz(api, shop, lid, k, hedef, dosya, tam, out):
    """Bir ilan: hemen once tekil okuma ve karar, 1. gorselin ustune yazma, tekil geri okuma. hedef: dict(sha256, alt, en, geri). -> "PASS" ya da atlama nedeni; sorun varsa DUR."""
    kay, yol, ek = k.d["ilan"][lid], f"/shops/{shop}/listings/{lid}/images", {"includes": TO.EK}
    A = api.get(f"/listings/{lid}", params=ek)
    if str(A.get("listing_id")) != lid or str(A.get("shop_id")) != str(shop):
        dur(f"{lid}: bu magazanin ilani degil")
    ne = sec(A, kay, None if hedef["geri"] else hedef)
    if ne != "yaz":
        return "ZATEN TAMAM" if ne == "tamam" else f"ATLANDI: {ne}"
    R, suren = gorseller(A), kay.get("suren")
    no0, yukle = R[0]["listing_image_id"], not (suren and R[0]["listing_image_id"] != suren["no"] and (suren["sha256"], suren["alt"]) == (hedef["sha256"], hedef["alt"]))
    bag0 = suren["bag"] if suren else bag_oku(api, shop, lid) if kay["bag"] else []
    if not suren and bag0 != kay["bag"]:
        return "ATLANDI: renk-gorsel bagi kuru kosudan beri degismis"
    if {g for _, _, g in bag0} - {x["listing_image_id"] for x in R} - {suren["no"] if suren else no0}:
        return "ATLANDI: renk-gorsel bagi canlida olmayan gorsele bagli"
    T = K.oku(api, shop, lid) if tam else None
    if T:
        kaydet(out, f"{lid}_ONCE.json", T)
    kaydet(out, f"{lid}.json", A)
    eski_no = suren["no"] if suren else no0
    if yukle:
        veri = {"rank": "1", "overwrite": "true", "alt_text": hedef["alt"]}
        if yasakli(hedef["alt"]):
            return "ATLANDI: alt metinde yasak ifade var"      # yeni alt metinler listede elenir; buraya yalniz geri alinan eski alt metin duser
        # yazimdan ONCE Drive'a: kosu kesilirse hangi yuklemenin yarida kaldigi ve bagin asli bilinir
        onceki, t = suren, time.monotonic()
        k.yaz(ilan={**k.d["ilan"], lid: {**kay, "suren": dict(no=no0, sha256=hedef["sha256"], alt=hedef["alt"], geri=hedef["geri"], bag=[[p, v, no0 if g == eski_no else g] for p, v, g in bag0])}})
        bag0, eski_no = k.d["ilan"][lid]["suren"]["bag"], no0
        if time.monotonic() - t > 15 and sec(api.get(f"/listings/{lid}", params=ek), kay, None if hedef["geri"] else hedef) != "yaz":      # Drive yavasladiysa karar tazelenir
            k.yaz(sart=False, ilan={**k.d["ilan"], lid: kay})
            return "ATLANDI: kapak son anda degisti"
        hata, no, kesin = None, None, True
        for deneme in range(3):
            deneme and time.sleep(2 * deneme)
            try:
                with dosya.open("rb") as f:
                    y = api.bir("POST", yol, veri, lambda: api.post_file(yol, files={"image": (f"{lid}_1.jpg", f, "image/jpeg")}, data=veri, tekrar=1))      # noqa: B023
                hata, no = None, (y or {}).get("listing_image_id")
                break
            except (SystemExit, Exception) as e:  # noqa: BLE001
                hata, kesin = f"{type(e).__name__}: {str(e)[:200]}", kesin and F.kesin(e)
                E.log(f"::warning::{lid} yukleme cevabi: {hata}")
                if " -> " not in str(e) or not isinstance(e, SystemExit):      # yalniz Etsy'nin hata cevabinda yeniden denenir (kopma, kilit, kota: hayir)
                    break
    else:
        hata, no, kesin, onceki = None, no0, False, suren
    for i in range(K.TUR):
        i and time.sleep(K.BEKLE_SN)
        try:
            B = A if not yukle else api.get(f"/listings/{lid}", params=ek)
            S = gorseller(B)
            fark = [x for x in farklar(alanlar(A), alanlar(B)) if x != "adet"]      # adet satisla degisir; gorsel yazimi ona dokunmaz
            kotu = [a for a, v in (("numara", S[0]["listing_image_id"] == no0 and yukle or no not in (None, S[0]["listing_image_id"])), ("alt metin", K.duz(S[0].get("alt_text")) != hedef["alt"]),
                                   ("en", not S[0].get("full_width") or hedef["en"] and S[0]["full_width"] != hedef["en"]), ("sira", [x.get("rank") for x in S] != list(range(1, len(R) + 1)))) if v] + fark
        except (SystemExit, Exception) as e:  # noqa: BLE001
            S, kotu = None, [f"okunamadi: {str(e)[:150]}"]
            continue
        if not kotu:
            break
        if not yukle:
            break
    if kotu:
        if S and hata and kesin and not onceki and S[0]["listing_image_id"] == no0 and not fark:      # kesin ret VE canli ayni: hicbir sey degismedi
            k.yaz(sart=False, ilan={**k.d["ilan"], lid: kay})
        kaydet(out, f"{lid}_SONRA.json", B if S else {})
        dur(f"{lid}: kapak beklendigi gibi degismedi: {kotu} (yukleme cevabi {hata or 'sorunsuz'}); canli ilana bakilmali, sonra yeniden kosulur")
    yeni_no = S[0]["listing_image_id"]
    if bag0:
        bagi_kur(api, shop, lid, [[p, v, yeni_no if g == eski_no else g] for p, v, g in bag0], out)
    if T:
        U = K.oku(api, shop, lid)
        kaydet(out, f"{lid}_SONRA.json", U)
        kotu = [a for a in K.farklar(T, U) if a not in ("ilan.images", "renk_gorsel")] + ["aciklama"] * (T["ilan"].get("description") != U["ilan"].get("description")) + ["oteki gorseller"] * (gorseller(T["ilan"])[1:] != gorseller(U["ilan"])[1:])
        if kotu:
            dur(f"{lid}: tam geri okumada baska alan degismis: {kotu} (envanter: arada satis olmus olabilir); {lid}_ONCE.json / {lid}_SONRA.json karsilastirilmali")
    son = dict(no=yeni_no, sha256=hedef["sha256"], alt=hedef["alt"])
    yeni = {**{a: v for a, v in kay.items() if a not in ("suren", "yeni")}, "bag": sorted([p, v, yeni_no if g == eski_no else g] for p, v, g in bag0)}
    yeni |= {"eski": {**kay["eski"], "no": yeni_no}} if hedef["geri"] else {"yeni": son}
    if T:
        yeni["tam"] = True
    k.d["ilan"][lid] = yeni                              # Drive'a sonraki ilanin on kaydiyla ya da kosu sonunda gider (ilan basina tek Drive yazimi)
    k._yerel()
    E.log(f"KAYIT {lid}: {json.dumps(dict(once=no0, sonra=yeni_no))}")      # kayit kaybolursa logdan kurulur
    return "PASS"


# ---------------------------------------------------------------- modlar
def eski_ad(L):
    return f"{L['listing_id']}_{gorseller(L)[0]['listing_image_id']}.jpg"      # numarali: sonradan degisen kapagin yedegi oncekinin ustune gelmez


def eski_indir(R, klasor):
    """Bugunku kapak dosyalari, Etsy'nin resim adresinden (API hakki harcamaz) -> {ilan: sha256}; inmeyen ilan eksik kalir ve ona yazilmaz."""
    def bir(i):
        u = str(gorseller(R[i])[0].get("url_fullxfull") or "")
        for _ in range(3):
            try:
                if not CDN.fullmatch(u):
                    return i, None
                r = requests.get(u, timeout=60)
                if r.status_code == 200 and jpeg_boyu(r.content, (1, 3, 4)):
                    Path(klasor, eski_ad(R[i])).write_bytes(r.content)
                    return i, hashlib.sha256(r.content).hexdigest()
            except requests.exceptions.RequestException:
                pass
        return i, None
    Path(klasor).mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(8) as h:
        return {i: s for i, s in h.map(bir, R) if s}


def kuru(api, shop, idler, L, k, a):
    yeni = [i for i in idler if i not in k.d["ilan"]]
    R, V = toplu(api, idler, True)
    kaydet(a.out, "ONCE.json", R)
    S = eski_indir({i: R[i] for i in yeni}, a.eski) if yeni else {}
    try:
        kayda_al(api, shop, yeni, R, V, S, k)
        for i in ornekler(k.d["ilan"], idler):
            if "ek" not in k.d["ilan"][i]:
                if R[i].get("has_variations") is False and bag_oku(api, shop, i):
                    dur(f"{i}: seceneksiz gorunen ilanda renk-gorsel bagi var; bag yalniz secenekli ilanlarda okunuyordu")
                k.d["ilan"][i]["ek"] = ek_ozet(api, shop, i)
    finally:                                             # hak biterse okunanlar kalir, sonraki kuru kosu gerisini okur
        k._yerel()
    hal = {i: sec(R[i], k.d["ilan"][i], L[i]) if L else "okundu" for i in idler if i in k.d["ilan"]}
    return R, hal


def yukleme_ani(i, g):
    """Kapagin Etsy'ye yuklendigi an; okunamazsa DUR (elle eklenen kapak eski sanilmasin)."""
    t = g.get("created_timestamp") or g.get("creation_tsz")
    if type(t) is not int or not t:
        dur(f"{i}: kapagin yukleme zamani okunamadi")
    return t


def kayda_al(api, shop, yeni, R, V, S, k):
    for n, i in enumerate(yeni, 1):
        g = gorseller(R[i])[0]
        if R[i].get("state") != "active" or i not in S:
            E.log(f"::warning::{i}: eski kapak inmedi ya da ilan yayinda degil; kayda girmedi, yazilmaz")
            continue
        if api.remaining is not None and int(api.remaining) < 5 + E.KOTA_SINIRI:
            dur(f"kota {api.remaining}: {n - 1}/{len(yeni)} ilan kaydedildi; hak dolunca yeniden kosulur, kaldigi yerden surer")
        bag = bag_oku(api, shop, i) if R[i].get("has_variations") is not False else []
        k.d["ilan"][i] = dict(eski=dict(no=g["listing_image_id"], alt=K.duz(g.get("alt_text")), en=g.get("full_width"), sha256=S[i], dosya=eski_ad(R[i]), elle=yukleme_ani(i, g) >= ELLE_SINIR), bag=bag, tur=R[i].get("listing_type"), bolum=R[i].get("shop_section_id"),
                              alan=alanlar(R[i]), fiyat=V[i])


def ornekler(ILAN, idler):
    """Farkli turlerden (bolum + tur + renk bagi) sirayla en cok ORNEK ilan."""
    grup, out = {}, []
    for i in idler:
        if i in ILAN:
            grup.setdefault((str(ILAN[i]["bolum"]), ILAN[i]["tur"], bool(ILAN[i]["bag"])), []).append(i)
    while grup and len(out) < ORNEK:
        for g in sorted(grup, key=str):
            if len(out) < ORNEK:
                out.append(grup[g].pop())
        grup = {g: v for g, v in grup.items() if v}
    return out


def denemeler(ILAN, idler, hal):
    """Iki tur: renk bagli ve indirilebilir -> {tur: ilan | True (yapilmis) | None (listede boyle ilan yok)}. Liste cok gorulenden aza: en SONDAKI secilir."""
    out = {}
    for ad, uyar in (("renk bagli", lambda x: bool(x["bag"])), ("indirilebilir", lambda x: x["tur"] == "download")):
        out[ad] = True if any(uyar(x) and x.get("tam") for x in ILAN.values()) else next((i for i in reversed(idler) if hal.get(i) == "yaz" and uyar(ILAN[i])), None)
    return out


def kontrol(api, shop, idler, L, k, a):
    """Kuru kosudaki hal ile simdiki hal. Yazilan kapak, oteki gorseller, film, kutular, fiyat: fark FAIL; metin ve adet farki yalniz uyari (sonraki is metni degistirir, satis adedi)."""
    R, V = toplu(api, idler, True)
    kaydet(a.out, "SIMDI.json", R)
    kotu, hal = {}, {}
    for i in idler:
        kay = k.d["ilan"][i]
        hal[i] = sec(R[i], kay, L[i]) if L else "tamam" if kay.get("yeni") and gorseller(R[i])[0]["listing_image_id"] == kay["yeni"]["no"] else "yazilmamis"
        f = farklar(kay["alan"], alanlar(R[i])) + ["fiyat / secenek"] * (V[i] != kay["fiyat"])
        g = gorseller(R[i])[0]
        if kay.get("yeni") and g["listing_image_id"] == kay["yeni"]["no"] and (K.duz(g.get("alt_text")) != kay["yeni"]["alt"] or g.get("full_width") != PX):
            f.append("kapagin alt metni ya da boyu")
        if kay.get("ek"):
            f += farklar(kay["ek"], ek_ozet(api, shop, i)) + ["renk bagi"] * (bool(kay["bag"]) and bag_oku(api, shop, i) != kay["bag"])
        sert = [x for x in f if x not in ("metin", "adet")]
        if set(f) - set(sert):
            E.log(f"::warning::{i}: kuru kosudan beri degisen {sorted(set(f) - set(sert))} (kapak isi bunlara yazmaz)")
        if sert:
            kotu[i] = sert
    return hal, kotu


def say(hal):
    s = {}
    for v in hal.values():
        s[v] = s.get(v, 0) + 1
    return s


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mod", required=True, choices=["kuru", "deneme", "kalan", "geri", "kontrol"])
    ap.add_argument("--liste", default="", help="LISTE.json + <ilan>.jpg klasoru (kuru ve kontrolde bos: yayindaki butun ilanlar / kayittaki butun ilanlar)")
    ap.add_argument("--liste-sha", default="", help="deneme ve kalan: onaylanan LISTE.json'un sha256'si")
    ap.add_argument("--ilan", default="", help="yalniz geri: no,no | hepsi")
    ap.add_argument("--confirm", default="")
    ap.add_argument("--kayit", required=True, help="KAYIT.json")
    ap.add_argument("--uzak", default="")
    ap.add_argument("--eski", default="_eski", help="eski kapaklar: <ilan>_<gorsel no>.jpg")
    ap.add_argument("--yarim", default="", help="oteki araclarin kayitlari (yarim is taramasi)")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    yazim = a.mod in CONFIRM
    if yazim and a.confirm != CONFIRM[a.mod]:
        dur(f"--mod {a.mod} icin --confirm {CONFIRM[a.mod]}")
    if a.mod in ("deneme", "kalan") and not (a.liste and re.fullmatch("[0-9a-f]{64}", a.liste_sha)):
        dur("yazim icin --liste ve --liste-sha zorunlu")
    L, sha = liste_oku(a.liste, a.liste_sha) if a.liste and a.mod != "geri" else ({}, "")
    if not Path(a.kayit).is_file():
        if a.mod != "kuru":
            dur("KAYIT.json yok; once kuru kosu")
        kaydet(Path(a.kayit).parent, Path(a.kayit).name, {})
    k = F.Kayit(a.kayit, a.uzak if yazim else "")
    k.d.setdefault("ilan", {})
    ILAN = k.d["ilan"]
    if a.mod == "geri":
        idler = [i for i, x in ILAN.items() if x.get("yeni") or x.get("suren")] if a.ilan == "hepsi" else a.ilan.split(",")
        kotu = [i for i in idler if i not in ILAN or not (ILAN[i].get("yeni") or ILAN[i].get("suren"))]
        if kotu or not idler or len(set(idler)) != len(idler):
            dur(f"geri alinacak ilan yok ya da bu arac yazmamis: {kotu}")
        kotu = [i for i in idler for y in [Path(a.eski, ILAN[i]["eski"]["dosya"])] if not y.is_file() or hashlib.sha256(y.read_bytes()).hexdigest() != ILAN[i]["eski"]["sha256"]]
        if kotu:
            dur(f"eski kapak dosyasi yok ya da baska: {kotu[:20]}")
    else:
        idler = list(L) or list(ILAN)
    key, sec_, shop = (os.environ[x] for x in ("ETSY_API_KEY", "ETSY_SHARED_SECRET", "ETSY_SHOP_ID"))
    E.mask(key)
    E.mask(sec_)
    store = E.TokenStore(os.environ["TOKEN_FILE"], key, sec_)
    if store.needs_refresh():
        store.refresh()
    api, rapor = F.Istemci(store), dict(mod=a.mod, liste_sha256=sha)
    acik = yayindakiler(api, shop)
    if a.mod == "kuru" and not L:
        idler = acik
    kapali = [i for i in idler if i not in acik]
    idler = [i for i in idler if i in acik]
    rapor["yayindaki"], rapor["yayinda_degil"] = len(acik), kapali
    if a.mod == "kuru":
        R, hal = kuru(api, shop, idler, L, k, a)
        rapor |= dict(kayitsiz=[i for i in idler if i not in ILAN], durum=say(hal), atlanan={i: h for i, h in hal.items() if h not in ("yaz", "tamam", "okundu")}, renk_bagli=sum(bool(ILAN[i]["bag"]) for i in hal),
                      kapagi_renge_bagli=[i for i in hal if ILAN[i]["eski"]["no"] in {g for _, _, g in ILAN[i]["bag"]}], deneme=denemeler(ILAN, idler, hal),
                      geri_alinamaz=[i for i in hal if yasakli(ILAN[i]["eski"]["alt"])], tahmini_istek=10 + sum((5 if ILAN[i]["bag"] else 3) for i, h in hal.items() if h == "yaz"), listede_olmayan=[i for i in acik if i not in L] if L else [], ornek=ornekler(ILAN, idler), kalan_kota=api.remaining)
        rapor["ilanlar"] = [dict(ilan=i, no=gorseller(R[i])[0]["listing_image_id"], elle=bool(i in ILAN and ILAN[i]["eski"]["elle"]), baslik=K.coz(R[i].get("title")), kapak=gorseller(R[i])[0].get("url_fullxfull"), alt=K.duz(gorseller(R[i])[0].get("alt_text"))) for i in idler]
        kaydet(a.out, "PLAN.json", rapor)
        E.log(f"KURU: {len(hal)}/{len(idler)} ilan kayitli, {json.dumps({x: rapor[x] for x in ('durum', 'renk_bagli', 'deneme', 'tahmini_istek', 'liste_sha256', 'kalan_kota')}, ensure_ascii=False)}")
        return 1 if rapor["kayitsiz"] else 0
    kayitsiz = [i for i in idler if i not in ILAN]
    if kayitsiz:
        dur(f"once kuru kosu: kaydi olmayan ilan var {kayitsiz[:20]}")
    if a.mod == "kontrol":
        hal, kotu = kontrol(api, shop, idler, L, k, a)
        rapor |= dict(durum=say(hal), atlanan={i: h for i, h in hal.items() if h != "tamam"}, kotu=kotu, kalan_kota=api.remaining)
        kaydet(a.out, "KONTROL.json", rapor)
        if kotu:
            dur(f"{len(kotu)} ilanda beklenmeyen fark: {json.dumps(kotu, ensure_ascii=False)[:1500]}")
        E.log(f"KONTROL PASS: {json.dumps(say(hal), ensure_ascii=False)} | kota {api.remaining}")
        return 0
    R, _ = toplu(api, idler, False)
    baska = yarim_isler(a.yarim)
    hal = {i: f"baska aracin yarim isi var ({baska[i]})" if i in baska else sec(R[i], ILAN[i], L.get(i)) for i in idler}
    is_ = [i for i in idler if hal[i] == "yaz"]
    if a.mod != "geri":
        D = denemeler(ILAN, idler, hal)
        if a.mod == "deneme":
            is_ = [i for i in dict.fromkeys((D["indirilebilir"], D["renk bagli"])) if isinstance(i, str)]
        elif any(isinstance(v, str) for v in D.values()):
            dur(f"once deneme: {D}")
    atlanan = {i: h for i, h in hal.items() if h not in ("yaz", "tamam")}
    rapor |= dict(yapilacak=len(is_), zaten=sum(h == "tamam" for h in hal.values()), atlanan=atlanan, sonuc={})
    E.log(f"ON KONTROL: {len(is_)} yazilacak, {rapor['zaten']} zaten tamam, {len(atlanan)} atlanan {json.dumps(atlanan, ensure_ascii=False)[:1500]} | kota {api.remaining}")
    rc, t0 = 0, time.monotonic()
    try:
        for n, i in enumerate(is_, 1):
            if api.remaining is None or int(api.remaining) < ISTEK + E.KOTA_SINIRI:
                rapor["sonuc"][i], rc = f"KOTA YETMEDI ({api.remaining}); yarim ilan yok, yeniden kosulunca buradan surer", 1
                break
            api.kota_kapisi(i)
            x = ILAN[i]["eski"] if a.mod == "geri" else L[i]
            hedef = dict(sha256=x["sha256"], alt=x["alt"], en=x["en"] if a.mod == "geri" else PX, geri=a.mod == "geri", ustune=x.get("ustune"))
            rapor["sonuc"][i] = "DURDU"
            rapor["sonuc"][i] = yaz(api, shop, i, k, hedef, Path(a.eski, x["dosya"]) if a.mod == "geri" else Path(a.liste, i + ".jpg"), a.mod == "deneme", a.out)
            ILAN, gecen = k.d["ilan"], time.monotonic() - t0
            E.log(f"  {n}/{len(is_)} (%{100 * n // len(is_)}) {i}: {rapor['sonuc'][i]} | gecen {gecen / 60:.0f} dk, kalan ~{gecen / n * (len(is_) - n) / 60:.0f} dk | kota {api.remaining}")
    finally:
        k.yaz(sart=False)
        kaydet(a.out, "RAPOR.json", dict(rapor, sonuc_sayisi=say(rapor["sonuc"]), kalan_kota=api.remaining))
    E.log(f"SONUC {a.mod}: {json.dumps(say(rapor['sonuc']), ensure_ascii=False)}, atlanan {len(atlanan)}, yayinda olmayan {len(kapali)} | kota {api.remaining}")
    return rc


if __name__ == "__main__":
    sys.exit(main())
