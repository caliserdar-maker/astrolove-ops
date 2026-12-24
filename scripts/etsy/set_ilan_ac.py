#!/usr/bin/env python3
"""Poster SETI ve kedi / kopek posteri ilani (Serdar 23 Ara 2026: 17:02 "ok" uclu set, 19:10 "1 ve 2'yi yap, sonra taslak" ikili set, 19:54 "ok" kedi ve kopek: TASLAK;
YAYIN her ilan icin ayrica sorulur).
ana_ilan_ac.py'nin denenmis adimlarini kullanir; icerik set_<urun>.json'dadir. updateListing yalniz --mod yayin'da, tek istek (taslaga her guncelleme yayina alir).

  --mod oku     : SALT OKUMA. Referans posterin ayarlari ve fiyatlari, aciklamadaki magaza linkleri, ayni baslikli ilan; kategorinin ozellikleri KATEGORI.json'a.
  --mod taslak  : --confirm SET_ILAN_TASLAK. Taslagi acar ya da yarim taslagi tamamlar; en son filmi yukler, her alani geri okur.
  --mod yenile  : --confirm SET_ILAN_YENILE (is akisinda serdar-yayin onayi). Yalniz TASLAKTA: plandaki ozeti ya da alt metni degisen gorseller ayni sirada degistirilir; plandaki "film_eski" ise
                  silinip yeni film yuklenir ("film": null ise yalniz silinir). Sorularin yalniz yardim yazisi (instructions) plandan farkliysa o da yazilir; baska metin degismez. Yarida kalirsa yeniden kosulur.
  --mod yayin   : --confirm SET_ILAN_YAYIN (is akisinda serdar-yayin onayi). Taslaktaki gorsel ve film plandakiler + siparis sistemi urunu taniyor ve aciksa
                  state=active + yeni aciklama ("aciklama_yayin") tek istekte; sonra canli geri okunur. Planda hala eski film varsa DUR.
  --mod yenile_yayin : --confirm SET_ILAN_YENILE_YAYIN (tek serdar-yayin onayi). Once yayinin on kosullari (siparis, metin, kota), sonra yenile; geri okuma temizse yayin. Temiz degilse ilan taslak kalir.
  --mod kontrol : SALT OKUMA. Taslagin her alani beklenenle karsilastirilir; Etsy'deki gorsel ve film adresleri KONTROL.json'a yazilir.
Ana ilandan farklari: fiyat plandan gelir (referanstan degil), renk-gorsel bagi yoktur, film vardir.
Seceneksiz urun ("tek": true, basili takvim, Serdar 24 Ara 13:24 "Evet"): tek fiyat, boy / renk secenegi yok (renk soruda). Kargo profili ve uretim ortagi referanstan degil plandan gelir
("kargo": no, ad, ulkeler; "ortak": no'lar) ve canlida denetlenir. oku bu urunde profilleri ve ortaklari MAGAZA.json'a yazar. "gecici": true iken yalniz oku kosar.
Filmsiz set: planda "film": null yazilidir; film yuklenmez, ilanda film varsa DUR / FAIL. Film sonradan plana yazilirsa ayni kosu ekler."""
import argparse
import hashlib
import importlib.util
import json
import os
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ana_ilan_ac as A  # noqa: E402
import hazirlik_taslak as H  # noqa: E402

E = A.E
CONFIRM = "SET_ILAN_TASLAK"
ONAY = {"taslak": CONFIRM, "yenile": "SET_ILAN_YENILE", "yayin": "SET_ILAN_YAYIN", "yenile_yayin": "SET_ILAN_YENILE_YAYIN"}
YAYIN_ISTEK = 60      # yayin: PATCH + sonrasindaki en cok 6 kontrol turu
URUNLER = ("uclu", "ikili", "kedi", "kopek", "takvim")
PLAN_KOK = Path(__file__).resolve().parent
FILM_TUR, FILM_SN = 12, 10
_referans, _kontrol, _dosyalar, _secenekler, _envanter = A.referans, A.kontrol, A.gorsel_dosyalari, A.secenekler, A.envanter


class Istemci(A.Istemci):
    """Ana ilan izin listesi + film yukleme + (yalniz yenile) TEK numarali filmi silme. Yayin izni yalniz --mod yayin'da acilabilir."""
    yayin_modu = False
    sil_film = None          # silinebilecek tek film no
    _yayin = False

    @property
    def yayin_izni(self):
        return self._yayin

    @yayin_izni.setter
    def yayin_izni(self, v):
        if v and not self.yayin_modu:
            A.dur("yayin izni yalniz --mod yayin'da acilir")
        self._yayin = bool(v)

    def _izin(self, yontem, yol, veri=None):
        m, l = str(yontem).upper(), str(self.lid or "")
        if l and l != A.PLAN["referans"]:
            if m == "POST" and re.fullmatch(rf"/shops/\d+/listings/{l}/videos", yol):
                return
            if m == "DELETE" and self.sil_film is not None and re.fullmatch(rf"/shops/\d+/listings/{l}/videos/{int(self.sil_film)}", yol):
                return
        super()._izin(yontem, yol, veri)


def plan_kur(urun):
    P = json.loads(Path(PLAN_KOK, f"set_{urun}.json").read_text(encoding="utf-8"))
    if "film" not in P:                             # filmsizlik unutma degil, acik secim olmali
        A.dur(f"set_{urun}.json: film alani yok (filmsiz set icin null yazilir)")
    P.setdefault("aciklama_yayin", P["aciklama"])   # farkliysa yeni metin yayin istegiyle gider
    A.PLAN, A.ISTEK = P, 200 + E.KAPAT_ISTEK
    tek = bool(P.get("tek"))
    if tek:
        P["urun"] = urun
    if tek and (len(P["boylar"]) != 1 or P["boylar"][0][0] or P["renkler"] != [""]):
        A.dur(f"set_{urun}.json: seceneksiz urunde boylar [[\"\", fiyat]] ve renkler [\"\"] olmali")
    if tek and not P.get("gecici") and not (P.get("kargo") and P.get("ortak") and P.get("ozellik_yeni")):
        A.dur(f"set_{urun}.json: kesin planda kargo, ortak ve ozellik_yeni dolu olmali")
    A.referans, A.kontrol, A.gorsel_dosyalari, A.renk_bagla = referans_tek if tek else referans, kontrol, dosyalar, film_yukle
    A.secenekler, A.envanter = (secenek_tek, envanter_tek) if tek else (_secenekler, _envanter)
    return P


def secenek_tek(inv):
    """Seceneksiz ilanin envanteri -> [("", "", fiyat, adet, acik, hazirlik)]. Secenek ya da birden cok urun / teklif varsa DUR."""
    U = [p for p in inv.get("products") or [] if not p.get("is_deleted")]
    O = [o for p in U for o in p.get("offerings") or [] if not o.get("is_deleted")]
    if len(U) != 1 or len(O) != 1 or U[0].get("property_values"):
        A.dur(f"envanter bicimi beklenen degil (seceneksiz tek urun): {len(U)} urun, {len(O)} teklif")
    o = O[0]
    return [("", "", A.fiyat(o["price"]), o.get("quantity"), bool(o.get("is_enabled")), o.get("readiness_state_id"))]


def envanter_tek(ref):
    _, _, f, n, a, h = A.beklenen_secenek(ref)[0]
    return dict(products=[dict(sku="", property_values=[], offerings=[dict(price=f, quantity=n, is_enabled=a, readiness_state_id=h)])], price_on_property=[], quantity_on_property=[], sku_on_property=[])


def hedef_ulkeler(p):
    """kargo profili -> [(ulke ya da bolge, ilk ucret, ek ucret)]"""
    f = lambda c: A.fiyat(c) if c else -1.0     # noqa: E731  ucret bos: hicbir plan degerine esit olmaz
    return sorted((str(x.get("destination_country_iso") or x.get("destination_region")), f(x.get("primary_cost")), f(x.get("secondary_cost"))) for x in p.get("shipping_profile_destinations") or [])


def magaza(api, shop):
    """Olcum (salt okuma): kargo profilleri, uretim ortaklari, hazirlik tanimlari. Kesik liste DUR."""
    def tam(uc):
        j = api.get(f"/shops/{shop}/{uc}") or {}
        r = j.get("results") or []
        return r if j.get("count", len(r)) == len(r) else A.dur(f"{uc} listesi kesik: {len(r)} / {j.get('count')}")
    prof, ort = tam("shipping-profiles"), tam("production-partners")
    return dict(profiller=[dict(no=p.get("shipping_profile_id"), ad=A.duz(p.get("title")), cikis=p.get("origin_country_iso"), posta=p.get("origin_postal_code"), hedef=len(p.get("shipping_profile_destinations") or []),
                                ilk=(p.get("shipping_profile_destinations") or [])[:8]) for p in prof],
                ortaklar=[dict(no=o.get("production_partner_id"), ad=A.duz(o.get("partner_name")), yer=A.duz(o.get("location"))) for o in ort], hazirlik=H.tanimlar(api, shop))


def referans_tek(api, shop):
    """Seceneksiz urun: uretim / iade / yenileme ayarlari referans posterden; kargo profili, ortak, hazirlik tanimi ve ozellikler plandan, hepsi canlida denetlenir."""
    P = A.PLAN
    L = api.get(f"/listings/{P['referans']}")
    if L.get("state") != "active" or [k for k in A.ZORUNLU if L.get(k) in (None, "")]:
        A.dur(f"referans {P['referans']}: yayinda degil ya da zorunlu ayar bos")
    kargo = api.get(f"/shops/{shop}/shipping-profiles/{P['kargo']['no']}") or {}
    if (kargo.get("shipping_profile_id"), A.duz(kargo.get("title")), hedef_ulkeler(kargo)) != (P["kargo"]["no"], P["kargo"]["ad"], sorted(map(tuple, P["kargo"]["ulkeler"]))):
        A.dur(f"kargo profili plandaki gibi degil: {kargo.get('title')!r} {hedef_ulkeler(kargo)[:5]}")
    ort = {o.get("production_partner_id") for o in (api.get(f"/shops/{shop}/production-partners") or {}).get("results") or []}
    if not P["ortak"] or not set(P["ortak"]) <= ort:
        A.dur(f"uretim ortagi magazada yok: {P['ortak']}")
    kat = {A.duz(p.get("name")): p for p in (api.get(f"/seller-taxonomy/nodes/{P['kategori']}/properties") or {}).get("results") or []}
    hedef = {}
    for a, deger in P["ozellik_yeni"].items():
        v = {A.duz(x["name"]): int(x["value_id"]) for x in (kat.get(a) or {}).get("possible_values") or []}
        if [d for d in deger if d not in v or "," in d]:
            A.dur(f"kategori ozelligi {a} / {deger} yok; canli {sorted(v)[:30]}")
        hedef[a] = dict(property_id=int(kat[a]["property_id"]), value_ids=[v[d] for d in deger], values=list(deger))
    gun = tuple(P["hazirlik_gun"])
    hz = H.tanim_bul(H.tanimlar(api, shop), gun) or A.dur(f"magazada {gun[0]}-{gun[1]} is gunluk hazirlik tanimi yok")
    return dict(ayar=dict({k: L[k] for k in A.KOPYA if L.get(k) is not None}, shipping_profile_id=P["kargo"]["no"]), ortaklar=sorted(P["ortak"]), hazirlik=hz, ozellik=hedef, sira=[("", "")])


def referans(api, shop):
    """Referans posterin fiyati KENDI beklenen fiyatiyla denetlenir (canli ayar degismis mi); setin fiyati ve hazirlik suresi ("hazirlik_gun", Serdar 24 Ara 11:05) plandadir."""
    P = A.PLAN
    A.PLAN = dict(P, boylar=P["referans_boylar"])
    try:
        ref = _referans(api, shop)
    finally:
        A.PLAN = P
    if P.get("hazirlik_gun"):                       # referansin 4-7 tanimi degil: taslak kipi onu geri yazmasin, kontrol / yayin eski sureyi FAIL saysin
        gun = tuple(P["hazirlik_gun"])
        ref["hazirlik"] = H.tanim_bul(H.tanimlar(api, shop), gun) or A.dur(f"magazada {gun[0]}-{gun[1]} is gunluk hazirlik tanimi yok; once hazirlik-taslak is akisi (--mod yaz)")
    return ref


def filmler(api, lid):
    r = (api.get(f"/listings/{lid}/videos", ok404=True) or {}).get("results") or []
    V = [v for v in r if v.get("video_state") != "deleted"]
    if len(V) != len(r):
        E.log(f"  silinmis film kaydi sayilmadi: {[v.get('video_id') for v in r if v not in V]}")
    return V


def film_no():
    """KENDI yukledigimiz filmin Etsy numarasi: yalniz yukleme cevabindan (DURUM film_no) ya da insan teyidiyle plandan ("film" icinde "video_id"). Listede gorulen film sahiplenilmez."""
    d = A.durum_oku(film_yukle.durum)
    n = (A.PLAN.get("film") or {}).get("video_id") or (d.get("film_no") if d.get("film_deneme") == film_ozeti("film") else None)
    return None if n is None or str(n) == str((A.PLAN.get("film_eski") or {}).get("video_id")) else str(n)


def film_tamam(V):
    """ilandaki filmler tam beklenen gibi mi: tek film, bizim numaramiz, Etsy'de hazir (filmsiz planda hic film yok)"""
    if not A.PLAN["film"]:
        return not V
    return film_no() is not None and [(str(v.get("video_id")), v.get("video_state"), bool(v.get("video_url"))) for v in V] == [(film_no(), "active", True)]


def film_ozeti(ad):
    """plandaki "film" / "film_eski" ozeti; yoksa None"""
    return (A.PLAN.get(ad) or {}).get("sha256")


def yeni_film_kapisi():
    if film_ozeti("film") and film_ozeti("film") == film_ozeti("film_eski"):
        A.dur("planda hala ESKI film yazili; yeni film (ya da filmsiz icin null) girilmeden yenileme ve yayin yok")


def kontrol(api, shop, lid, ref, durum):
    k, canli = _kontrol(api, shop, lid, ref, durum)
    V = filmler(api, lid)
    R = A.gorseller(api.get(f"/listings/{lid}", params={"includes": "images"}))
    k["renk_gorsel"] = A.renk_bagi(api, shop, lid) == {}
    k["film"] = film_tamam(V)
    canli["film"] = [{a: v.get(a) for a in ("video_id", "height", "width", "video_state", "video_url")} for v in V]
    canli["resimler"] = [dict(sira=x.get("rank"), adres=x.get("url_fullxfull"), alt=A.duz(x.get("alt_text"))) for x in R]
    return k, canli


def dosyalar(klasor):
    """Gorseller + film, hepsi ilk yazimdan ONCE ozetle dogrulanir."""
    f = A.PLAN["film"]
    if not f:
        return _dosyalar(klasor)
    p = Path(klasor, f["dosya"])
    if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest() != f["sha256"]:
        A.dur(f"film yok ya da onaylanandan farkli: {f['dosya']}")
    film_yukle.yol = p
    return _dosyalar(klasor)


def film_yukle(api, shop, lid, inv):
    """taslak()'in son yazim adimi. Galeri tam ve sirali degilse, ilan taslak degilse ya da film varsa yukleme yok."""
    L = api.get(f"/listings/{lid}", params={"includes": "images"})
    R = A.gorseller(L)
    if [A.duz(x.get("alt_text")) for x in R] != [g["alt"] for g in A.PLAN["gorseller"]]:
        A.dur(f"{lid} gorselleri beklenen sirada degil ({len(R)})")
    if L.get("state") != "draft":
        A.dur(f"{lid} taslak degil: {L.get('state')}")
    V = eski_film_sil(api, shop, lid) if film_yukle.yenile else filmler(api, lid)
    if V and A.PLAN["film"] and A.durum_oku(film_yukle.durum).get("film_deneme") not in (None, film_ozeti("film")):
        A.dur(f"{lid} uzerindeki film plandaki degil; elle bakilmali (sette eski film --mod yenile ile degisir)")
    if not A.PLAN["film"]:
        if V:
            A.dur(f"{lid} uzerinde film var, planda yok; elle bakilmali")
        return
    if V:
        if [str(v.get("video_id")) for v in V] != [film_no()]:
            A.dur(f"{lid} uzerindeki film {[v.get('video_id') for v in V]} bizim yukledigimiz ({film_no()}) degil ya da yukleme cevabi alinamamis; sahiplenilmez, elle bakilmali "
                  "(film gozle teyit edilirse numarasi plandaki \"film\" icine \"video_id\" olarak yazilir)")
        return
    d = A.durum_oku(film_yukle.durum)
    if film_yukle.yenile and api.get(f"/listings/{lid}").get("state") != "draft":      # onayli kosuda kilit durum okumaz: silme ilani yayina cikarmis olabilir
        A.dur(f"{lid} taslak degil: film yuklenmedi")
    if not d.get("film_deneme"):                    # deneme yuklemeden ONCE yazilir: cevap gelmese ya da film gec gorunse bile ikinci kez yuklenmez
        A.durum_yaz(film_yukle.durum, dict(d, film_deneme=A.PLAN["film"]["sha256"]))
        with film_yukle.yol.open("rb") as f:
            try:
                r = api.post_file(f"/shops/{shop}/listings/{lid}/videos", files={"video": (film_yukle.yol.name, f, "video/mp4")}, data={"name": film_yukle.yol.name}, tekrar=1)
            except SystemExit as e:
                if re.search(r"/videos -> (400|401|403|404|413|422|429):", str(e.code)) or str(e.code).startswith(("DUR: kota", "HATA: token")):       # kesin ret ya da istek islenmedi (kota tabani, token yenilenemedi): film yok (408 / 409 / 5xx belirsiz, kilitli kalir)
                    A.durum_yaz(film_yukle.durum, d)
                raise
        no = (r or {}).get("video_id")
        if not no or str(no) == str((A.PLAN.get("film_eski") or {}).get("video_id")):
            A.dur(f"{lid} film yukleme cevabindaki numara gecersiz ({no}); elle bakilmali")
        A.durum_yaz(film_yukle.durum, dict(A.durum_oku(film_yukle.durum), film_no=str(no)))
    if film_no() is None:
        A.dur(f"{lid} icin film gonderilmis ama cevabi alinamamis, ilanda film gorunmuyor; yeniden yuklenmez, elle bakilmali")
    for _ in range(FILM_TUR):                       # film islenirken liste bos (ya da silinen filmle bayat) gelebilir
        if film_no() in [str(v.get("video_id")) for v in filmler(api, lid)]:
            E.log("  film yuklendi")
            return
        time.sleep(FILM_SN)
    A.dur(f"{lid} film gonderildi ama gorunmuyor; yeniden yuklenmez, elle bakilmali")


def kategori(api):
    """Kategorinin ozellik adlari -> degerleri (salt okuma)."""
    r = (api.get(f"/seller-taxonomy/nodes/{A.PLAN['kategori']}/properties") or {}).get("results") or []
    return {A.duz(p.get("name")): dict(coklu=p.get("is_multivalued"), azami=p.get("max_values_allowed"), degerler=[A.duz(v.get("name")) for v in p.get("possible_values") or []]) for p in r}


film_yukle.yenile = False


def eski_film_sil(api, shop, lid):
    """yenile: taslaktaki tek film, kaydimiza gore plandaki "film_eski" ise silinir -> kalan filmler. Bizim yuklemedigimiz filme dokunulmaz."""
    d, V, yeni, eski = A.durum_oku(film_yukle.durum), filmler(api, lid), film_ozeti("film"), film_ozeti("film_eski")
    den = d.get("film_deneme")
    if (den and den == yeni and len(V) < 2) or not (den or V):
        return V                                    # yeni film zaten yuklu / yolda, ya da ilan ve kayit filmsiz (kesin ret sonrasi yeniden yukleme)
    if not den or den != eski or len(V) > 1:
        A.dur(f"{lid} uzerindeki film kayittaki eski film degil ({len(V)} film); elle bakilmali")
    if V:
        no = int(V[0]["video_id"])
        if no != A.PLAN["film_eski"].get("video_id"):
            A.dur(f"{lid} uzerindeki film ({no}) plandaki eski film degil; silinmez, elle bakilmali")
        A.durum_yaz(film_yukle.durum, dict(d, film_sil=no))         # silmeden ONCE: cevap gelmezse sonraki kosu listede yokken silindigini bilir
        api.sil_film = no
        try:
            api.delete(f"/shops/{shop}/listings/{lid}/videos/{no}", ok404=True)
        finally:
            api.sil_film = None
        for _ in range(FILM_TUR):
            if not filmler(api, lid):
                break
            time.sleep(FILM_SN)
        else:
            A.dur(f"{lid} eski film silindi ama hala gorunuyor; yeniden kosulur")
    elif not d.get("film_sil"):
        A.dur(f"{lid} eski film kayitta var, ilanda yok; elle bakilmali")
    A.durum_yaz(film_yukle.durum, {k: v for k, v in d.items() if k not in ("film_deneme", "film_sil", "film_no")})
    E.log("  eski film silindi")
    return []


def soru_yardimi(api, shop, lid):
    """Taslaktaki sorular plandakinden YALNIZ yardim yazisinda ayriliyorsa -> plani yazan islev; ayni ise None; baska fark: DUR."""
    canli, hedef = A.soru_ozeti(A.sorular(api, lid)), A.soru_ozeti(A.PLAN["sorular"])
    if canli == hedef:
        return None
    if [(*q[:4], q[5]) for q in canli] != [(*q[:4], q[5]) for q in hedef]:
        A.dur(f"{lid} sorulari plandakinden farkli (yalniz yardim yazisi degil); hicbir sey yazilmadi")
    if E.metin_yasak_kapisi("POST", f"/shops/{shop}/listings/{lid}/personalization", data={"question_text": json.dumps(A.PLAN["sorular"], ensure_ascii=False)}, mod="ENGEL"):
        A.dur("soru metninde yasak ifade var")

    def yaz():
        if api.get(f"/listings/{lid}").get("state") != "draft":
            A.dur(f"{lid} taslak degil; sorular yazilmadi")
        api.lid = str(lid)
        api.post_json(f"/shops/{shop}/listings/{lid}/personalization?supports_multiple_personalization_questions=true", {"personalization_questions": A.PLAN["sorular"]})
        E.log("  soru yardim yazilari yenilendi")
    return yaz


def yenile(api, shop, ref, medya, durum_yol, out):
    """Yalniz taslakta gorsel + film + soru yardim yazisi degisimi. Baska metin / ayar farki ilk yazimdan ONCE DUR verir."""
    yeni_film_kapisi()
    A.gorsel_dosyalari(medya)
    lid = A.durum_oku(durum_yol).get("listing_id") or A.dur("durum dosyasi yok: taslak acilmamis")
    k, eski = kontrol(api, shop, lid, ref, "draft")
    kotu = sorted({a for a, v in k.items() if not v} - {"gorsel_sayi_alt", "gorsel_boy", "film"})
    A.kaydet(out, "ONCE.json", dict(kotu=[a for a, v in k.items() if not v], canli=eski))
    d, no = A.durum_oku(durum_yol), [str(v.get("video_id")) for v in eski["film"]]
    if no and d.get("film_deneme") == film_ozeti("film_eski") and film_ozeti("film_eski") and no != [str(A.PLAN["film_eski"].get("video_id"))]:
        A.dur(f"{lid} uzerindeki film {no} plandaki eski film degil; hicbir sey yazilmadi, elle bakilmali")
    soru = None
    if kotu == ["soru"]:
        soru, kotu = soru_yardimi(api, shop, lid), []
    if kotu:
        A.dur(f"{lid} taslagi beklenen degil: {kotu}; hicbir sey yazilmadi")
    film_yukle.yenile = True
    try:
        if soru:
            soru()
        A.gorsel_yaz(api, shop, medya, durum_yol, "draft")          # son adimi film_yukle
    finally:
        film_yukle.yenile = False
    for _ in range(FILM_TUR):                       # film Etsy'de islenirken hazir gorunmez; asil karar asagidaki geri okumada
        if film_tamam(filmler(api, lid)):
            break
        time.sleep(FILM_SN)
    return A.kontrol_yaz(api, shop, lid, ref, "draft", out)


def siparis_tek(G, lid):
    """Seceneksiz baskili urun (basili takvim) -> eksikler. Sozlesme: girdi.ozel_baski(ilan no) -> {"urun": "takvim_basili", "sorular": plandaki bicimde soru listesi} ya da None;
    config/siparis_yeni.json'da "acik" ve "takvim_basili_acik": true. Dijital takvimin anahtarindan ayri."""
    P, x = A.PLAN, G.ozel_baski(lid) if hasattr(G, "ozel_baski") else None
    if not x or x.get("urun") != f"{P['urun']}_basili":
        return ["siparis sistemi bu urunu tanimiyor"]
    kotu = [f"siparis anahtari ({a}) kapali" for a in ("acik", f"{x['urun']}_acik") if G.acik(a) is not True]
    if not P["sorular"] or A.soru_ozeti(x.get("sorular") or []) != A.soru_ozeti(P["sorular"]):
        kotu.append("sorular siparis sistemindekiyle ayni degil")
    return kotu


def siparis_hazir(lid, kok=A.KOK):
    """Siparis sistemi bu urunu (set, kedi / kopek) taniyor, anahtari acik; soru, secenek, boy ve renk adlari ayni mi -> eksikler"""
    yol = Path(kok, "scripts", "siparis_yeni", "girdi.py")
    if not yol.is_file():
        return ["siparis girdisi yok"]
    spec = importlib.util.spec_from_file_location("siparis_girdi", yol)
    G = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(yol.parent))
    try:
        spec.loader.exec_module(G)
    finally:
        sys.path.remove(str(yol.parent))
    if A.PLAN.get("tek"):
        return siparis_tek(G, lid)
    n, h = G.set_ilani(lid), G.hayvan_ilani(lid)     # n: 3 ya da 2 pano; h: KEDI / KOPEK
    if not n and not h:
        return ["siparis sistemi bu urunu tanimiyor"]
    P, kotu, burc = A.PLAN, [], {b.casefold() for b in G.BURCLAR}
    kotu += [f"siparis anahtari ({a}) kapali" for a in ("acik", f"set{n}_acik" if n else "hayvan_acik") if not G.acik(a)]          # ilan no VERILMEZ: siparis okuyan kod (girdi.oku_set / oku_hayvan, giris.py) da vermiyor, liste degeri orada KAPALI
    if h:
        soru, olcu = [a.casefold() for a in G.hayvan_soru(h)] + [G.MESAJ_ALAN.casefold()], [o for o in G.OLCU if o != "24x30"]
        secim = {soru[0]: burc, soru[2]: burc | {f"no, just my {G.HAYVAN[h]}"}}
    else:
        soru, olcu = [a for k in G.ANA_KISI for a in k] + [G.SET_MESAJ.casefold()] * (n == 3), list(G.SET_OLCU)
        secim = {k[0]: burc for k in G.ANA_KISI}
    if soru != [q["question_text"].casefold() for q in P["sorular"]]:
        kotu.append("soru adlari siparis sistemindekiyle ayni degil")
    if {q["question_text"].casefold(): {o["label"].casefold() for o in q["options"]} for q in P["sorular"] if q.get("options")} != secim:
        kotu.append("liste secenekleri siparis sistemindekiyle ayni degil")
    if [G.olcu_coz(b) for b, _ in P["boylar"]] != olcu or {r.casefold() for r in P["renkler"]} != set(G.RENK):
        kotu.append("boy ya da renk adlari siparis sistemindekiyle ayni degil")
    return kotu


def yenile_yayin(api, shop, ref, medya, durum_yol, out):
    """Tek onayla once yenile, sonra yayin. Yayinin on kosullari ilk yazimdan ONCE bakilir (yari yolda durup ikinci onay istememek icin); yayin() hepsine yeniden bakar."""
    d = A.durum_oku(durum_yol)
    lid = str(d.get("listing_id") or A.dur("durum dosyasi yok: taslak acilmamis"))
    if d.get("yayin_deneme"):
        A.dur(f"{lid} icin yayin istegi daha once gonderilmis; once --mod kontrol, ilan hala taslaksa --mod yayin")
    kotu = siparis_hazir(lid)
    if kotu:
        A.dur(f"siparis sistemi hazir degil: {kotu}; hicbir sey yazilmadi")
    if E.metin_yasak_kapisi("PATCH", f"/shops/{shop}/listings/{lid}", data=A.yayin_govde(), mod="ENGEL"):
        A.dur("yayin metninde yasak ya da baglamli ifade var; hicbir sey yazilmadi")
    if A.ayni_baslik(api, shop, A.PLAN["baslik"]) != [(lid, "draft")]:
        A.dur("bu baslikta tek taslak yok; hicbir sey yazilmadi")
    if api.remaining is None or int(api.remaining) < A.ISTEK + YAYIN_ISTEK + E.KOTA_SINIRI:
        A.dur(f"kalan kota {api.remaining} < {A.ISTEK + YAYIN_ISTEK + E.KOTA_SINIRI}; hicbir sey yazilmadi")
    with E.taslak_bekcisi(api, shop, lid):
        if not yenile(api, shop, ref, medya, durum_yol, out):
            E.log("::error::yenileme sonrasi taslak temiz degil; YAYINLANMADI")
            return False
    api.yayin_modu = True
    try:
        return yayin(api, shop, ref, durum_yol, out)
    except BaseException:
        if not A.durum_oku(durum_yol).get("yayin_deneme"):       # yayin istegi gitmedi: ilan bu arada kendiliginden yayina ciktiysa kapatilir (bekci bitti)
            api.yayin_modu = api.yayin_izni = False
            E.taslak_kapat(api, shop, lid)
        raise
    finally:
        api.yayin_modu = False


def yayin(api, shop, ref, durum_yol, out):
    """Taslagi yayina alir. Her kapi PATCH'ten ONCE; tek PATCH cagrisi (5xx'te ortak istemci ayni govdeyi tekrar gonderir), yalniz A.yayin_govde() ile (izin listesi)."""
    yeni_film_kapisi()
    d = A.durum_oku(durum_yol)
    lid = str(d.get("listing_id") or A.dur("durum dosyasi yok: taslak acilmamis"))
    canli = {str(x.get("rank")): x.get("listing_image_id") for x in A.gorseller(api.get(f"/listings/{lid}", params={"includes": "images"}))}
    if d.get("gorsel") != A.ozetler() or d.get("kimlik") != canli or set(A.ozetler().values()) & set(A.PLAN["kullanilmaz"]) or d.get("film_deneme") != film_ozeti("film"):
        A.dur("taslaktaki gorsel ya da film plandaki (son onayli) degil; once --mod yenile")
    V = filmler(api, lid)
    if not film_tamam(V):
        A.dur(f"taslaktaki film bizim yukledigimiz hazir film degil: {[(v.get('video_id'), v.get('video_state')) for v in V]}")
    if E.metin_yasak_kapisi("PATCH", f"/shops/{shop}/listings/{lid}", data=A.yayin_govde(), mod="ENGEL"):
        A.dur("yayin metninde yasak ya da baglamli ifade var")
    kotu = siparis_hazir(lid)
    if kotu:
        A.dur(f"siparis sistemi hazir degil: {kotu}; yayin yok")
    if A.ayni_baslik(api, shop, A.PLAN["baslik"]) != [(lid, "draft")]:
        A.dur("bu baslikta tek taslak yok; yayin yok")
    if not A.kontrol_yaz(api, shop, lid, ref, "draft", out):
        A.dur("taslak kontrolu temiz degil; yayin yok")
    if api.remaining is None or int(api.remaining) < YAYIN_ISTEK + E.KOTA_SINIRI:
        A.dur(f"kalan kota {api.remaining}")
    A.durum_yaz(durum_yol, dict(d, yayin_deneme=True))              # PATCH'ten ONCE: sonraki --mod kontrol yayindaki hali bununla beklenen sayar
    api.lid, api.yayin_izni = lid, True
    try:
        with E.artwork_kabul():
            api.patch(f"/shops/{shop}/listings/{lid}", {"state": "active", "description": A.PLAN["aciklama_yayin"]})
    except SystemExit as e:
        if E.istek_islenmedi(e):      # kesin ret ya da istek hic cikmadi: ilan taslak kaldi (5xx / kopma belirsiz, kayit durur)
            A.durum_yaz(durum_yol, d)
        raise
    finally:
        api.yayin_izni = False
    return A.kontrol_yaz(api, shop, lid, ref, "active", out, ad="YAYIN.json")


def linkler(api):
    """Aciklamadaki magaza linkleri yayinda mi -> [(ilan, durum, baslik)]; yayinda olmayan varsa DUR."""
    out = []
    for l in dict.fromkeys(re.findall(r"https://www\.etsy\.com/listing/(\d+)", A.PLAN["aciklama_yayin"] + "\n" + A.PLAN["aciklama"])):
        x = api.get(f"/listings/{l}", ok404=True) or {}
        out.append((l, x.get("state"), A.duz(x.get("title"))))
        E.log(f"  link {out[-1]}")
    if not out or any(s != "active" for _, s, _ in out):
        A.dur(f"aciklamadaki link yayinda degil: {out}")
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--urun", required=True, choices=URUNLER)
    ap.add_argument("--mod", required=True, choices=["oku", "taslak", "yenile", "yayin", "yenile_yayin", "kontrol"])
    ap.add_argument("--confirm", default="")
    ap.add_argument("--medya", default="_medya")
    ap.add_argument("--durum", default="_work/DURUM.json")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    if a.confirm != ONAY.get(a.mod, a.confirm):
        A.dur(f"--mod {a.mod} icin --confirm {ONAY[a.mod]}")
    P = plan_kur(a.urun)
    film_yukle.durum = a.durum
    key, sec, shop = (os.environ[k] for k in ("ETSY_API_KEY", "ETSY_SHARED_SECRET", "ETSY_SHOP_ID"))
    E.mask(key)
    E.mask(sec)
    store = E.TokenStore(os.environ["TOKEN_FILE"], key, sec)
    if store.needs_refresh():
        store.refresh()
    api = Istemci(store)
    api.yayin_modu = a.mod == "yayin"
    if P.get("gecici") and a.mod != "oku":
        A.dur("plan gecici: once oku ciktisindan kargo profili, ortak ve ozellikler secilir")
    if a.mod == "oku" and P.get("tek"):
        A.kaydet(a.out, "MAGAZA.json", magaza(api, shop))
    if a.mod == "oku":                              # referanstan ONCE: ozellik adi yanlissa asagidaki DUR'dan once liste elde kalsin
        A.kaydet(a.out, "KATEGORI.json", kategori(api))
    if P.get("gecici"):
        E.log(f"PLAN GECICI: yalniz olcum yapildi (KATEGORI.json{', MAGAZA.json' if P.get('tek') else ''}) | kota {api.remaining}")
        return 0
    ref = A.referans(api, shop)
    A.kaydet(a.out, "REFERANS.json", dict(ref, linkler=linkler(api) if a.mod != "kontrol" else None))
    E.log(f"REFERANS {P['referans']} PASS | set {len(P['boylar'])} boy x {len(P['renkler'])} renk | ozellik {({k: v['values'] for k, v in ref['ozellik'].items()})} | kota {api.remaining}")
    if a.mod in ("taslak", "yenile"):
        d = A.durum_oku(a.durum)
        with E.taslak_bekcisi(api, shop, d.get("listing_id"), kapat=not d.get("yayin_deneme")):
            return 0 if dict(taslak=A.taslak, yenile=yenile)[a.mod](api, shop, ref, a.medya, a.durum, a.out) else 1
    if a.mod == "yenile_yayin":
        return 0 if yenile_yayin(api, shop, ref, a.medya, a.durum, a.out) else 1
    if a.mod == "yayin":
        return 0 if yayin(api, shop, ref, a.durum, a.out) else 1
    if a.mod == "oku":
        E.log(f"ayni baslikli ilan: {A.ayni_baslik(api, shop, P['baslik']) or 'yok'}")
        return 0
    d = A.durum_oku(a.durum)
    lid = d.get("listing_id") or A.dur("durum dosyasi yok: taslak acilmamis")
    yayinda = d.get("yayin_deneme") and api.get(f"/listings/{lid}").get("state") == "active"        # yayin istegi hic gonderilmemis taslak "active" ise FAIL
    return 0 if A.kontrol_yaz(api, shop, lid, ref, "active" if yayinda else "draft", a.out) else 1


if __name__ == "__main__":
    sys.exit(main())
