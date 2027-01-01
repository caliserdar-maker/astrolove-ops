#!/usr/bin/env python3
"""YAYINDAKI ilanda GALERI gorsellerini (2. ve sonrasi; yalniz Our Chord'da kapak da) sirasi ve alt metniyle degistirir: Ay Posteri, Merkur, Akrep dijital + poster (Serdar 24 Ara 2026 18:32 "Evet",
Soru 233); Venus-Mars, Kapi Askilari, Takimyildiz (30 Ara, yazimi ayri onay bekler); Boga-Basak takvimi (31 Ara: yalniz 13. gorsel, 1500 px); Our Chord (31 Ara: KAPAK dahil 7 gorsel ve indirme dosyalari, yazimi ayri onay bekler). Baska ilanda kapak ve yazi, hepsinde film, fiyat ve planda olmayan gorseller okunur ama yazilmaz; baska alana yazma
yolu yoktur. Plan: galeri.json. Planda "dosya" varsa (Venus-Mars, Our Chord) INDIRME DOSYALARI da degisir: dijital_ilan_ac.dosya_degistir ile, gercek Etsy'de denenmis yoldan (bu ilanin
taslaginda 28 Ara'da 5 dosya, temiz). En ondeki eski dosya silinir, yenisi sona eklenir; liste hicbir an n - 1 dosyanin altina inmez.
Planda "metin" varsa (yalniz Our Chord) BASLIK + ACIKLAMA da tek istekte degisir, gorsellerden ONCE: canlidaki ikisi plandaki bir tarafla birebir ayni ve ilan cevirisiz degilse hicbir sey yazilmaz (geri dahil: metin panelden elle degismisse gorsel ve dosyalar da durur, bilerek).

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
import re
import shutil
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import dijital_ilan_ac as D  # noqa: E402  (denenmis dosya degisimi)
import kapak_film_yaz as F  # noqa: E402  (denenmis parcalar: tek yazimlik istemci, kayit, okuma)

K, E, dur, kaydet = F.K, F.E, F.dur, F.kaydet
PLAN = json.loads(Path(__file__).with_name("galeri.json").read_text(encoding="utf-8"))
GRUP = {"akrep": ["akrep_dijital", "akrep_poster"], "kalan": ["merkur", "akrep_dijital", "akrep_poster"], "ucilan": ["venusmars", "kapiaskisi", "takimyildiz"]}
CONFIRM = {"yaz": "GALERI_YAZ", "geri": "GALERI_GERI"}
DOSYA_DENEME, DOSYA_SN = 3, 10


class Istemci(F.Istemci):
    """Dosya degisimi surerken (dosya_ilan) ayrica yalniz o ilana dosya ekleme ve yalniz sil_izni'ndeki tek dosyayi silme."""
    dosya_ilan = sil_izni = None

    def _izin(self, m, yol, veri, params=None):
        kok = rf"/shops/\d+/listings/{self.dosya_ilan}/files"
        if self.dosya_ilan and not params and (
                str(m).upper() == "POST" and re.fullmatch(kok, yol) and set(veri or {}) == {"name", "rank"}
                or str(m).upper() == "DELETE" and type(self.sil_izni) is int and re.fullmatch(rf"{kok}/{self.sil_izni}", yol)):
            return
        super()._izin(m, yol, veri, params)


def metin_denetle(H, P, api, hedef):
    """Canlidaki baslik + aciklama plandaki bir tarafla birebir ayni mi -> degisecek mi. Tutmuyorsa ya da ilanda ceviri varsa DUR (yeni metinle celisirdi)."""
    if not P.get("metin"):
        return False
    t = metin_tarafi(H["ilan"], P)
    if not t:
        dur("canlidaki baslik ya da aciklama plandakilerden biri degil (elle degismis olabilir); elle bakilmali")
    if t == hedef:
        return False
    x = next((x for x in (api.get("/listings/batch", params={"listing_ids": P["ilan"], "includes": "translations"}) or {}).get("results") or [] if str(x.get("listing_id")) == P["ilan"]), {})
    dil = x.get("language")                              # ilanin kendi dili de kayitta durur ("en-US"); o ceviri sayilmaz
    if not dil or not isinstance(x.get("translations"), (dict, list)) or x["translations"] and isinstance(x["translations"], list):      # eksik alan "ceviri yok" sanilmasin (bos liste = yok)
        dur(f"ilanin ceviri kaydi okunamadi: dil {dil}, {str(x.get('translations'))[:100]}")
    ceviri = sorted(d for d, v in dict(x["translations"]).items() if d != dil and isinstance(v, dict) and any(v.get(a) for a in ("title", "description")))
    if ceviri:
        dur(f"ilanda ceviri var ({ceviri}); yeni metinle celisirdi")
    metin_yasak(P, hedef)                                # kuru kosu da gorsun
    return True


def metin_yasak(P, hedef):
    m = P["metin"][hedef]
    with K.beyan(m["aciklama"]):
        if E.metin_yasak_kapisi("PATCH", f"/listings/{P['ilan']}", data={"title": m["baslik"], "description": m["aciklama"]}, mod="ENGEL"):
            dur("yeni metinde yasak ifade var")


def metin_tarafi(L, P):
    """Baslik ile aciklama BIRLIKTE hangi taraf; degilse None."""
    return next((t for t in ("eski", "yeni") if K.duz(L.get("title")) == P["metin"][t]["baslik"] and K.duz(L.get("description")) == P["metin"][t]["aciklama"]), None)


def metin_yaz(api, shop, P, hedef):
    """Baslik + aciklama tek PATCH. Hemen once durum yeniden okunur (taslaga giden guncelleme onu yayina alirdi). Sonucu geri okuma soyler; tutmazsa DUR, gorsel ve dosyaya gecilmez."""
    lid, m, hata = P["ilan"], P["metin"][hedef], None
    yol, veri = f"/shops/{shop}/listings/{lid}", {"title": m["baslik"], "description": m["aciklama"]}
    L = api.get(f"/listings/{lid}")
    if L.get("state") != "active":
        dur(f"{lid} yayinda degil: {L.get('state')}; metin yazilmadi")
    if metin_tarafi(L, P) in (None, hedef):
        dur("baslik ya da aciklama on kontrolden sonra degisti; yazilmadi")
    metin_yasak(P, hedef)
    with K.beyan(m["aciklama"]):
        try:
            api.bir("PATCH", yol, veri, lambda: api.patch(yol, veri))
        except (SystemExit, Exception) as e:  # noqa: BLE001  cevap kaybolmus olabilir
            hata = f"{type(e).__name__}: {str(e)[:200]}"
            E.log(f"::warning::metin yazimi cevabi: {hata}")
    for i in range(K.TUR):
        i and time.sleep(K.BEKLE_SN)
        try:
            if metin_tarafi(api.get(f"/listings/{lid}"), P) == hedef:
                E.log(f"  baslik + aciklama degisti ({hedef})")
                return
        except (SystemExit, Exception) as e:  # noqa: BLE001
            E.log(f"::warning::metin geri okuma: {str(e)[:200]}")
    dur(f"baslik + aciklama beklendigi gibi degismedi (yazim cevabi {hata or 'sorunsuz'}); gorsel ve dosyalara gecilmedi. Canli ilana bakilmali, sonra yeniden kosulur")


def istek(P):
    """Bir ilan icin en kotu istek (5xx okuma tekrarlari haric): on okuma + gorsel basina 1 okuma + 3 deneme + geri okumalar + renk bagi 3 + son okumalar;
    indirme dosyasi varsa: ilk okumalar + dosya basina 2 durum okumasi + silme (3 deneme) + yukleme + iki kez geri okuma; kesin rette tekrar denemeler; metin varsa: ceviri + durum okumasi, 3 deneme, geri okumalar."""
    return 7 + len(P["gorsel"]) * (4 + K.TUR) + 3 + 7 * K.TUR + (1 + DOSYA_DENEME * (D.OKU_TUR + 5) + len(P["dosya"]["yeni"]) * (6 + 2 * D.OKU_TUR) if P.get("dosya") else 0) + (2 + 3 + K.TUR if P.get("metin") else 0)


def dosyalar(klasor, P):
    """-> {sira: {taraf: yol}}; dosya ozetiyle bulunur, biri eksikse DUR."""
    var = {hashlib.sha256(y.read_bytes()).hexdigest(): y for y in sorted(Path(klasor).rglob("*.jpg"))}
    yok = [f"{s}/{t}" for s, g in P["gorsel"].items() for t in ("eski", "yeni") if g[t]["sha256"] not in var]
    if yok:
        dur(f"gorsel dosyasi yok ya da onaylanandan farkli: {yok}")
    return {s: {t: var[g[t]["sha256"]] for t in ("eski", "yeni")} for s, g in P["gorsel"].items()}


def indirilecekler(klasor, P):
    """-> {taraf: [yol]} plandaki sirayla; ad, bayt ve ozet birebir, biri eksikse DUR."""
    if not P.get("dosya"):
        return {}
    var = {(y.name, hashlib.sha256(y.read_bytes()).hexdigest()): y for y in sorted(Path(klasor).rglob("*")) if y.is_file() and y.suffix in D.MIME}
    yok = [f"{t}/{f['dosya']}" for t in ("eski", "yeni") for f in P["dosya"][t] if (f["dosya"], f["sha256"]) not in var or var[f["dosya"], f["sha256"]].stat().st_size != f["bayt"]]
    if yok:
        dur(f"indirme dosyasi yok ya da onaylanandan farkli: {yok}")
    return {t: [var[f["dosya"], f["sha256"]] for f in P["dosya"][t]] for t in ("eski", "yeni")}


def dosya_ozeti(L):
    return sorted((f["dosya"], f["bayt"]) for f in L)


def dosya_denetle(H, P, k, hedef):
    """Canlidaki indirme dosyalari plan ve kayitla ayni mi -> degisecek mi. Tutmuyorsa DUR."""
    if not P.get("dosya"):
        return False
    j, n, g = H["dosya"] or {}, len(P["dosya"]["yeni"]), k.d.get("degisim")
    R = j.get("results")
    if not isinstance(R, list) or j.get("count") != len(R) or any(not x.get("filename") or type(x.get("size_bytes")) is not int or type(x.get("rank")) is not int or type(x.get("listing_file_id")) is not int for x in R):
        dur(f"indirme dosyasi listesi beklenen bicimde degil: {str(j)[:200]}")
    canli = [(x["filename"], x["size_bytes"]) for x in sorted(R, key=lambda x: x["rank"])]
    if g:                                                # yarim degisim: her dosya eski ya da yeni plandan, en cok biri eksik; ayrintiyi dosya_degistir denetler
        if set(canli) - {*dosya_ozeti(P["dosya"]["eski"]), *dosya_ozeti(P["dosya"]["yeni"])} or not n - 1 <= len(canli) <= n:
            dur(f"yarim kalan dosya degisiminden sonra beklenmeyen dosyalar: {canli}; elle bakilmali")
        # mod degisimi: Etsy ayni icerige ayni kimligi verir (30 Ara), ayni dosyanin iki kez durmasi olculmedi. i. adimda ilk i + 1 sira silinmis olur; sonra duranla ayni dosya yuklenmez
        if g["hedef"] != hedef and any(c == (f["dosya"], f["bayt"]) and p + n - len(canli) > i for i, f in enumerate(P["dosya"][hedef]) for p, c in enumerate(canli)):
            dur("ilanda duran bir dosyanin aynisi ikinci kez yuklenecekti; dokunulmadi. Once yarim kalan mod yeniden kosulup tamamlanir, sonra bu mod")
        return True
    taraf = k.d.get("dosya_taraf", "eski")
    if canli != [(f["dosya"], f["bayt"]) for f in P["dosya"][taraf]]:
        dur(f"canlidaki indirme dosyalari beklenen ({taraf}) degil: {canli}; elle bakilmali")
    return taraf != hedef


def yayinda_mi(api, lid):
    """dosya_degistir'in durum kapisi, YAYINDAKI ilan icin: ilan artik yayinda degilse hicbir dosyaya dokunulmaz."""
    L = api.get(f"/listings/{lid}", params={"includes": "images"}) or {}
    if L.get("state") != "active":
        dur(f"{lid} yayinda degil: {L.get('state')}; indirme dosyalarina dokunulmadi, elle bakilmali")
    return L


def dosya_yaz(api, shop, P, k, hedef, yol):
    """Butun indirme dosyalari hedef listeyle degisir (sira korunur). Etsy bir istegi KESIN reddederse (gecici 400, B37) ayni kosuda DOSYA_DENEME kez kaldigi yerden surer; belirsiz
    hatada (kopma, 5xx) yeniden gonderilmez. Yarim kalirsa en cok bir dosya eksiktir: ayni mod kaldigi yerden surer, oteki mod o anki listeden geri doner (ayni dosya iki kez durmayacaksa)."""
    lid, yeni = P["ilan"], P["dosya"][hedef]
    if not k.d.get("degisim") or k.d["degisim"]["hedef"] != hedef:
        R = D.dosya_kayitlari(api, shop, lid, len(yeni), tekil=False)
        no = [D.kimlik(x, "listing_file_id") for x in R]
        eksik = len(yeni) - len(no)                      # yalniz yarim halden donuste 1: silinmis ama yerine yenisi gelmemis sira (0 = silinmis dosya)
        if eksik not in ((0, 1) if k.d.get("degisim") else (0,)):
            dur(f"indirme dosyasi sayisi {len(no)}, beklenen {len(yeni)}; dokunulmadi")
        taban = k.d.get("dosya_taban", min(x["rank"] for x in R))      # Etsy'nin ilk sira numarasi: ilk kosudan kalir
        k.yaz(dosya_taban=taban, degisim=dict(hedef=hedef, dosya=dict(eski=[0] * eksik + no, silinen=eksik, yuklenen=0, taban=taban)))
    d, asil = {"degisim": k.d["degisim"]}, (D.taslak_mi, D.degisim_yaz)

    def kayit(_, x):                                     # her adim yerele, Drive'a ve loga: silme ile yukleme arasinda durmak ilani eksik dosyayla birakirdi, bu yuzden Drive hatasi yalniz uyari
        k.yaz(sart=False, degisim=x["degisim"])
        E.log(f"DURUM.json (kayit kaybolursa logdaki son satir geri konur): {json.dumps(k.d)}")
    D.taslak_mi, D.degisim_yaz, api.dosya_ilan = yayinda_mi, kayit, lid
    try:
        for i in range(1, DOSYA_DENEME + 1):
            try:
                D.dosya_degistir(api, shop, lid, yol[hedef], yeni, d, None)
                break
            except SystemExit as e:
                if i == DOSYA_DENEME or not F.kesin(e) or str(e.code).startswith("DUR:"):
                    raise
                E.log(f"::warning::indirme dosyasi adimi ({i}/{DOSYA_DENEME}), kaldigi yerden yeniden: {str(e.code)[:200]}")
                time.sleep(DOSYA_SN)
    finally:
        D.taslak_mi, D.degisim_yaz = asil
        api.dosya_ilan = None
    k.yaz(sart=False, sil=("degisim",), dosya_taraf=hedef)
    E.log(f"  {len(yeni)} indirme dosyasi degisti ({hedef})")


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
        if s != suren and R[int(s) - 1].get("full_width") != P.get("en", 2000):
            dur(f"{s}. gorsel {P.get('en', 2000)} px degil; geri donus dogrulanamazdi")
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
    if P.get("dosya"):
        alan.pop("dosya")                                # planla karsilastirilir (son_hal)
    if P.get("metin"):
        alan.pop("ilan.title")
        alan.pop("aciklama")
        alan.pop("ilan.url", None)                       # adresin sonu basliktan turer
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
    hata = no = n = None
    ret = True                                           # BUTUN denemeler kesin ret mi: arada tek 5xx varsa Etsy islemis olabilir, is yarim sayilir
    for deneme in range(3):
        deneme and time.sleep(2 * deneme)
        try:
            with yol_.open("rb") as f:
                y = api.bir("POST", yol, veri, lambda: api.post_file(yol, files={"image": (f"{lid}_{s}.jpg", f, "image/jpeg")}, data=veri, tekrar=1))      # noqa: B023
            hata, no = None, (y or {}).get("listing_image_id")
            break
        except (SystemExit, Exception) as e:  # noqa: BLE001
            hata, ret = f"{type(e).__name__}: {str(e)[:200]}", ret and F.kesin(e)
            E.log(f"::warning::{s}. gorsel yukleme cevabi: {hata}")
            if " -> " not in str(e) or not isinstance(e, SystemExit):      # yalniz Etsy'nin hata cevabinda yeniden denenir (kopma, kilit, kota: hayir)
                break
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
                and K.duz(B[i].get("alt_text")) == g["alt"] and B[i].get("full_width") == P.get("en", 2000)):
            k.yaz(sart=False, sil=("suren",), kimlik=n, sha={**(k.d.get("sha") or {}), s: g["sha256"]})
            E.log(f"  {s}. gorsel degisti: {A[i]} -> {n[i]}")
            return
    if hata and ret and n == A and not yarim:                     # kesin ret VE canli ayni: hicbir sey degismedi
        k.yaz(sart=False, sil=("suren",))
    dur(f"{s}. gorsel beklendigi gibi degismedi (yukleme cevabi {hata or f'sorunsuz, numara {no}'}, canli {n[i] if n and len(n) > i else n}); canli galeriye bakilmali, sonra yeniden kosulur")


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
        if P.get("dosya"):
            asil += ["indirme dosyalari"] * ([(x.get("filename"), x.get("size_bytes")) for x in sorted((S["dosya"] or {}).get("results") or [], key=lambda x: x.get("rank") or 0)] != [(f["dosya"], f["bayt"]) for f in P["dosya"][hedef]])
        if P.get("metin"):
            asil += ["baslik / aciklama"] * (metin_tarafi(S["ilan"], P) != hedef)
        kotu = asil + sorted(a for a in {*T["ozet"], *o} if T["ozet"].get(a) != o.get(a))
        if not kotu:
            break
    if S:
        kaydet(out, "SONRA.json", S)
    if kotu != ["okunamadi"] and not asil:               # is bitti; baska alan degistiyse bir kez FAIL ile bildirilir (satis kalici kilit olmasin)
        k.yaz(sart=False, sil=("taban",))
    if kotu:
        dur(f"{P['ilan']} geri okuma FAIL: {kotu} (envanter: arada satis olmus olabilir); ONCE.json / SONRA.json karsilastirilmali")


def uygula(api, shop, P, k, hedef, G, I, out):
    H = K.oku(api, shop, P["ilan"])
    kaydet(out, "ONCE.json", H)
    is_, dosya, metin = denetle(H, P, k, hedef, shop), dosya_denetle(H, P, k, hedef), metin_denetle(H, P, api, hedef)
    T = k.d.get("taban") or dict(kimlik=kayitli(P, k), bag=[list(x) for x in F.bag(H["renk_gorsel"])], ozet=ozet(H, P))
    if (is_ or dosya or metin) and "taban" not in k.d:
        k.yaz(listing_id=P["ilan"], kimlik=kayitli(P, k), taban=T)
    for s in is_:                                        # yedek: degisecek gorsellerin asillari kosu klasorune
        Path(out, "eski").mkdir(parents=True, exist_ok=True)
        shutil.copyfile(G[s]["eski"], Path(out, "eski", f"{s}.jpg"))
    if metin:
        metin_yaz(api, shop, P, hedef)
    try:
        for s in is_:
            gorsel_yaz(api, shop, P, k, s, hedef, G[s][hedef])
    finally:                                             # yarim kalsa da renk secince dogru gorsel gorunsun; hata asil hatayi ortmesin, eksigi son_hal bildirir
        try:
            renk_bagla(api, shop, P, k, T)
        except (SystemExit, Exception) as e:  # noqa: BLE001
            E.log(f"::warning::renk-gorsel bagi yazilamadi: {str(e)[:200]}")
    if dosya:
        dosya_yaz(api, shop, P, k, hedef, I)
    son_hal(api, shop, P, k, hedef, T, out)
    E.log(f"  {P['ilan']} PASS: degisen gorseller {is_ or 'yok (zaten)'}{', indirme dosyalari degisti' if dosya else ''}{', baslik + aciklama degisti' if metin else ''}; baska alan degismedi | kota {api.remaining}")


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
    G, I, kayit = {u: dosyalar(a.medya, PLAN[u]) for u in urunler}, {u: indirilecekler(a.medya, PLAN[u]) for u in urunler}, {}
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
    api, T = Istemci(store), {}
    for u in urunler:                                    # ilk yazimdan ONCE hepsi
        P = PLAN[u]
        H = K.oku(api, shop, P["ilan"])
        kaydet(Path(a.out, u), "ILK.json", H)
        T[u] = dict(ilan=P["ilan"], kimlik=nolar(H), renk_bagi=len(F.bag(H["renk_gorsel"])))
        try:
            T[u]["yazilacak"] = denetle(H, P, kayit[u], hedef, shop)
            if P.get("dosya"):
                T[u]["indirme"] = dosya_denetle(H, P, kayit[u], hedef)
            if P.get("metin"):
                T[u]["metin"] = metin_denetle(H, P, api, hedef)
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
        uygula(api, shop, PLAN[u], kayit[u], hedef, G[u], I[u], Path(a.out, u))
    E.log(f"SONUC PASS: {urunler} {hedef} gorseller | kota {api.remaining}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
