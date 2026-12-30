#!/usr/bin/env python3
"""IKI ILAN: yayindaki Akrep tek burc posteri (4644917222) ve dijitali (4644713098). Serdar 24 Ara 2026 "Evet": yeni 14 gorsel, yeni aciklama, kutu yonergesi ve
siniri, malzeme satiri; posterde 24x30 kalkar; eski film kalkar. Baska ilana yazma yolu yoktur; yayin / taslak / fiyat / baslik / etiket yazma yolu yoktur.
Icerik tek_burc_ilan.json'dadir. --ilan ikisi: once poster, PASS ise dijital.

  --mod yedek   : SALT OKUMA. Ilanin tamami + gorsel ve film DOSYALARI.
  --mod kuru    : SALT OKUMA. Yazimdan onceki butun kapilar + yazilacaklarin listesi.
  --mod yaz     : --confirm AKREP_CANLI (is akisinda serdar-yayin onayi). Canli hal planda sabitlenen yedekle ayni degilse hicbir sey yazilmaz. Yarida kalirsa
                  yeniden kosulur: biten adim yeniden yazilmaz. Film EN SON silinir.
  --mod geri    : --confirm AKREP_GERI (serdar-yayin onayi). Yedekteki hal ayni adimlarla geri konur.
  --mod kontrol : SALT OKUMA. Canli hal hedefle karsilastirilir (--hedef yeni | eski).
Satilan adet (stok) fark sayilmaz: yazimda canlidaki adet korunur.
Ortam: ETSY_API_KEY, ETSY_SHARED_SECRET, ETSY_SHOP_ID, TOKEN_FILE."""
import argparse
import csv
import html
import json
import os
import re
import sys
import time
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import etsy_common as E  # noqa: E402
from boga_basak_ilan import CDN, dur, duz, fiyat, kaydet, oku_json, sha, sirali  # noqa: E402  (yan etkisiz yardimcilar)
from dijital_cift_ilan import durum_kaydet  # noqa: E402  (DURUM her adimda Drive'a da: makine ortada olurse sonraki kosu yuklenen gorseli tanir)
from kutu_etiket_yaz import ayni as soru_ayni, temiz as soru_temiz  # noqa: E402

PLAN = json.loads(Path(__file__).with_name("tek_burc_ilan.json").read_text(encoding="utf-8"))
ILANLAR = {"poster": "4644917222", "dijital": "4644713098"}      # tek yazilabilir iki ilan
TUR = {"poster": "physical", "dijital": "download"}
ONAY = {"yaz": "AKREP_CANLI", "geri": "AKREP_GERI"}
P_BOY, P_RENK = 513, 200
DILLER = ("de", "fr", "es", "it", "nl", "sv", "pl", "ja", "ru")
ALAN = ("state", "title", "description", "tags", "materials", "shop_section_id", "taxonomy_id", "shipping_profile_id", "return_policy_id", "who_made", "when_made",
        "is_supply", "should_auto_renew", "is_customizable", "is_personalizable", "listing_type", "processing_min", "processing_max", "language", "price",
        "production_partners")
ENV_ALAN = ("price_on_property", "quantity_on_property", "sku_on_property", "readiness_state_on_property")
ISTEK = 230          # ilan basina en kotu durum: 14 gorsel x (yazim + en cok 7 okuma) + silme / secenek / metin / kutu / film yazimi ve okumalari + tam okumalar
BEKLE_SN = 5


class Istemci(E.Etsy):
    """Yazma izin listesi: YALNIZ o an islenen ilan; envanter, metin, kutu ve silme yalniz onceden verilen icerik / numara ile."""
    lid = None                # islenen ilan (ILANLAR'dan)
    yaz_izni = False
    izinli_govde = None       # (yontem, yol, govde): tek kullanimlik
    silinebilir = None        # yol
    film_izni = False

    def _izin(self, yontem, yol, veri=None):
        m = str(yontem).upper()
        if m == "GET":
            return
        k = rf"/shops/\d+/listings/{self.lid}"
        ok = self.yaz_izni and self.lid in ILANLAR.values() and (
            (m == "POST" and re.fullmatch(k + r"/images", yol))
            or (m == "POST" and self.film_izni and re.fullmatch(k + r"/videos", yol))
            or (m == "DELETE" and self.silinebilir is not None and yol == self.silinebilir and re.fullmatch(k + r"/(images|videos)/\d+", yol))
            or (self.izinli_govde is not None and (m, yol, veri) == self.izinli_govde
                and (re.fullmatch(k + r"(/variation-images|/personalization\?supports_multiple_personalization_questions=true)?", yol) or yol == f"/listings/{self.lid}/inventory")))
        if not ok:
            raise SystemExit(f"YASAK yazma: {m} {yol}")

    def _call(self, method, path, params=None, data=None, ok404=False, json_body=None, tek=False):
        self._izin(method, path, data if data is not None else json_body)
        return super()._call(method, path, params=params, data=data, ok404=ok404, json_body=json_body, tek=tek)

    def post_file(self, path, files, data=None, tekrar=3):
        self._izin("POST", path)
        return super().post_file(path, files, data=data, tekrar=tekrar)

    def govdeyle(self, yontem, yol, veri, form=False):
        """Tek bir yazim: izin yalniz bu yontem + yol + govde icin, yalniz bu istekte."""
        self.izinli_govde = (yontem, yol, veri)
        try:
            return self._call(yontem, yol, **{"data" if form else "json_body": veri})
        finally:
            self.izinli_govde = None

    def sil(self, yol):
        self.silinebilir = yol
        try:
            return self._call("DELETE", yol, ok404=True)
        finally:
            self.silinebilir = None


# ---------------------------------------------------------------- okuma
def secenekler(inv):
    """envanter -> [dict(oz=[[no, ad, olcek, deger]], sku, fiyat, adet, acik, hazirlik)]; beklenmeyen bicimde DUR."""
    out = []
    for p in inv.get("products") or []:
        if p.get("is_deleted"):
            continue
        o = [x for x in p.get("offerings") or [] if not x.get("is_deleted")]
        v = p.get("property_values") or []
        if len(o) != 1 or any(len(x.get("values") or []) != 1 for x in v):
            dur("envanter bicimi beklenen degil (secenek basina tek teklif, tek deger)")
        out.append(dict(oz=[[int(x["property_id"]), duz(x.get("property_name")), x.get("scale_id"), duz(x["values"][0])] for x in v], sku=str(p.get("sku") or ""),
                        fiyat=fiyat(o[0]["price"]), adet=o[0].get("quantity"), acik=bool(o[0].get("is_enabled")), hazirlik=o[0].get("readiness_state_id")))
    if not out or len({anahtar(x) for x in out}) != len(out):
        dur("envanter bos ya da ayni secenek iki kez")
    return out


def anahtar(s):
    return tuple(x[3] for x in s["oz"])


def boy(s):
    return next((x[3] for x in s["oz"] if x[0] == P_BOY), None)


def adetsiz(S):
    return [{k: v for k, v in s.items() if k != "adet"} for s in S]


def film_oku(api):
    return [dict(id=int(v.get("video_id") or 0), adres=v.get("video_url"), durum=v.get("video_state")) for v in
            (api.get(f"/listings/{api.lid}/videos", ok404=True) or {}).get("results") or []]


def galeri_oku(api):
    return sirali(api.get(f"/listings/{api.lid}", params={"includes": "images"}).get("images"))


def soru_oku(api):
    return (api.get(f"/listings/{api.lid}/personalization", ok404=True) or {}).get("personalization_questions") or []


def renk_kimlik(inv):
    return {duz(x["values"][0]): int(x["value_ids"][0]) for p in inv.get("products") or [] for x in p.get("property_values") or [] if int(x["property_id"]) == P_RENK}


def canli_oku(api, shop):
    """Ilanin tum hali (yalniz GET)."""
    lid = api.lid
    L = api.get(f"/listings/{lid}", params={"includes": "images"})
    inv = api.get(f"/listings/{lid}/inventory")
    R, G = sirali(L.get("images")), sirali((api.get(f"/listings/{lid}/images") or {}).get("results"))
    if [x.get("listing_image_id") for x in R] != [x.get("listing_image_id") for x in G]:
        dur("gorsel listesi iki okumada farkli; biraz sonra yeniden kosulmali")
    renk = {v: k for k, v in renk_kimlik(inv).items()}
    bag = {renk.get(int(x["value_id"]), str(x["value_id"])): int(x["image_id"]) for x in
           (api.get(f"/shops/{shop}/listings/{lid}/variation-images", ok404=True) or {}).get("results") or []}
    ceviri = []
    for d in DILLER:
        t = api.get(f"/shops/{shop}/listings/{lid}/translations/{d}", ok404=True)
        if t and (t.get("title") or t.get("description")):
            ceviri.append(d)
    oz = (api.get(f"/shops/{shop}/listings/{lid}/properties") or {}).get("results") or []
    alan = {a: L.get(a) for a in ALAN}
    alan.update(title=duz(L.get("title")), description=duz(L.get("description")), tags=[duz(x) for x in L.get("tags") or []], materials=[duz(x) for x in L.get("materials") or []],
                price=fiyat(L["price"]), production_partners=sorted(int(p["production_partner_id"]) for p in L.get("production_partners") or []))
    return json.loads(json.dumps(dict(
        listing_id=str(L.get("listing_id")), alan=alan, ceviri=ceviri, soru=soru_oku(api), secenek=secenekler(inv), envanter_alan={a: sorted(inv.get(a) or []) for a in ENV_ALAN}, bag=bag,
        ozellik=sorted([int(p["property_id"]), sorted(map(int, p.get("value_ids") or [])), sorted(duz(x) for x in p.get("values") or [])] for p in oz if int(p["property_id"]) not in (P_BOY, P_RENK)),
        gorsel=[dict(sira=int(x["rank"]), id=int(x["listing_image_id"]), alt=duz(x.get("alt_text")), adres=x.get("url_fullxfull"), en=x.get("full_width"), boy=x.get("full_height")) for x in R],
        film=film_oku(api), satis=(api.get(f"/shops/{shop}/listings/{lid}/transactions", params={"limit": 1}) or {}).get("count"),
        ham=dict(ilan={k: v for k, v in L.items() if k != "user"}, envanter=inv, ozellik=oz))))


def ilan_mi(C, ad):
    """Bu gercekten o ilan mi: numara + burc tablosu + tur + kutu adlari (basliktan burc tahmin edilmez)."""
    tablo = {r["listing_id"]: (r["burc"], r["teslim"]) for r in csv.DictReader(Path(__file__).resolve().parents[2].joinpath("data/pod/tek_burc12_ids.csv").open(encoding="utf-8"))}
    kutu = [duz(q.get("question_text")) for q in C["soru"]]
    if (C["listing_id"] != ILANLAR[ad] or tablo.get(ILANLAR[ad]) != ("SCORPIO", {"poster": "baski", "dijital": "dijital"}[ad]) or C["alan"]["listing_type"] != TUR[ad]
            or sorted(kutu) != sorted(PLAN["ilanlar"][ad]["kutular"])):
        dur(f"{ad} ilani beklenen degil: {C['listing_id']} {tablo.get(C['listing_id'])} {kutu} {C['alan']['listing_type']}")


def sabit(C):
    """Bu isin degistirmedigi her sey."""
    return dict(alan={k: v for k, v in C["alan"].items() if k not in ("description", "materials")}, ceviri=C["ceviri"], ozellik=C["ozellik"], envanter_alan=C["envanter_alan"])


# ---------------------------------------------------------------- hedef
def dosyalar(liste, klasor, ne):
    out = []
    for g in liste:
        p = Path(klasor, g["dosya"])
        if not p.is_file() or sha(p.read_bytes()) != g["sha256"]:
            dur(f"{ne} yok ya da farkli: {g['dosya']}")
        out.append(dict(yol=p, sha=g["sha256"], alt=g.get("alt")))
    return out


def yeni_sorular(P, Y):
    out = []
    for q in Y["soru"]:
        q = soru_temiz({**q, "question_text": duz(q.get("question_text"))})
        k = P["kutular"][q["question_text"]]
        if k:
            q.update(instructions=k["yonerge"], max_allowed_characters=k["sinir"])
            if q.get("required") or len(k["yonerge"]) > 120:       # Etsy siniri 120 karakter
                dur("istege bagli kutu zorunlu gorunuyor ya da yonerge 120 karakteri asiyor")
        out.append(q)
    return out


def ham_aciklama(Y):
    return html.unescape(Y["ham"]["ilan"]["description"])


def hedef_kur(P, Y, eski, medya, yedek_kl):
    """Yazilacak hal. Geri donus dosyalari eksikse ya da bozuksa yeni hedef de kurulmaz."""
    sira = {g["id"]: i for i, g in enumerate(Y["gorsel"])}
    H = dict(ad="eski", secenek=Y["secenek"], galeri=dosyalar(Y["gorsel"], yedek_kl, "yedek gorseli"), renk={r: sira[i] for r, i in Y["bag"].items()}, metin=ham_aciklama(Y),
             malzeme=Y["alan"]["materials"], soru=[soru_temiz(q) for q in Y["soru"]], film=dosyalar(Y["film"], yedek_kl, "yedek filmi"))
    if len(H["film"]) > 1:
        dur("yedekte birden cok film var")
    if eski:
        return H
    s = [x for x in Y["secenek"] if boy(x) != P["kaldir_boy"]] if P["kaldir_boy"] else Y["secenek"]
    if P["kaldir_boy"]:
        boylar, renkler = list(dict.fromkeys(boy(x) for x in s)), {next(z[3] for z in x["oz"] if z[0] == P_RENK) for x in s}
        if boylar != P["boylar"] or len(s) != len(boylar) * 6 or len(Y["secenek"]) - len(s) != 6 or renkler != {g["renk"] for g in P["gorseller"] if g.get("renk")}:
            dur(f"yedekteki secenekler beklenen degil: {boylar} x {sorted(renkler)}")
    renk = {g["renk"]: i for i, g in enumerate(P["gorseller"]) if g.get("renk")} if Y["bag"] else {}
    if Y["bag"] and set(renk) != set(Y["bag"]):
        dur(f"yedekteki renk baglari beklenen degil: {sorted(Y['bag'])}")
    return dict(ad="yeni", secenek=s, galeri=dosyalar(P["gorseller"], medya, "gorsel"), renk=renk, metin=P["aciklama"], malzeme=P["malzeme"], soru=yeni_sorular(P, Y), film=[])


def govde(Y, C, secenek):
    """Adet: canlidaki; canlida olmayan secenekte yedekteki."""
    adet = {anahtar(s): s["adet"] for s in C["secenek"]}
    a = {k: v for k, v in Y["envanter_alan"].items() if v or k != "readiness_state_on_property"}
    return dict(products=[dict(sku=s["sku"], property_values=[dict(property_id=n, property_name=ad, values=[d], **({"scale_id": o} if o else {})) for n, ad, o, d in s["oz"]],
                               offerings=[dict(price=s["fiyat"], quantity=adet.get(anahtar(s), s["adet"]), is_enabled=s["acik"], readiness_state_id=s["hazirlik"])]) for s in secenek], **a)


def film_tanidik(V, Y, d):
    """Ilandaki filmler yedekteki film ya da bu aracin geri yukledigi film mi."""
    bilinen = {v["id"] for v in Y["film"]} | set(d.get("film") or [])
    yabanci = [v["id"] for v in V if v["id"] not in bilinen]
    return not yabanci or (len(yabanci) == 1 and bool(d.get("film_suren")))


def farklar(C, Y, H, d):
    """Canli hal ile hedef arasindaki farklar ([] = tamam). Gorsel kimligi DURUM kaydiyla dogrulanir."""
    k, a, b = [], sabit(C), sabit(Y)
    k += [f"alan.{x}" for x in a["alan"] if a["alan"][x] != b["alan"].get(x)] + [x for x in ("ceviri", "ozellik", "envanter_alan") if a[x] != b[x]]
    k += ["aciklama"] * (C["alan"]["description"] != duz(H["metin"])) + ["malzeme"] * (C["alan"]["materials"] != H["malzeme"]) + ["kutu"] * (not soru_esit(C["soru"], H["soru"]))
    k += ["secenek"] * (adetsiz(C["secenek"]) != adetsiz(H["secenek"]))
    if [(g["sira"], g["alt"]) for g in C["gorsel"]] != [(i + 1, g["alt"]) for i, g in enumerate(H["galeri"])]:
        k.append("gorsel")
    asil = {g["id"]: g["sha256"] for g in Y["gorsel"]}
    if [(d.get("bizim") or {}).get(str(g["id"]), asil.get(g["id"])) for g in C["gorsel"]] != [g["sha"] for g in H["galeri"]]:
        k.append("gorsel_kimlik")
    if H["ad"] == "yeni" and any((g["en"], g["boy"]) != (2000, 2000) for g in C["gorsel"]):
        k.append("gorsel_boy")
    if len(C["gorsel"]) != len(H["galeri"]) or C["bag"] != {r: C["gorsel"][i]["id"] for r, i in H["renk"].items()}:
        k.append("renk_bagi")
    if len(C["film"]) != len(H["film"]) or any(v["durum"] != "active" for v in C["film"]) or not film_tanidik(C["film"], Y, d):
        k.append("film")
    return k


def soru_esit(canli, hedef):
    return soru_ayni([{**q, "question_text": duz(q.get("question_text")), "instructions": duz(q.get("instructions"))} for q in canli],
                     [{**q, "question_text": duz(q.get("question_text")), "instructions": duz(q.get("instructions"))} for q in hedef])


# ---------------------------------------------------------------- yazim
def tekrar_oku(oku, tamam, ne):
    for _ in range(6):                                   # Etsy okumasi yazimdan sonra kisa sure bayat gelebilir
        x = oku()
        if tamam(x):
            return x
        time.sleep(BEKLE_SN)
    dur(f"{ne} beklendigi gibi degismedi")


def galeri_denetle(R, Y, d):
    """Galeride yalniz yedekteki ya da bu aracin yukledigi gorsel var mi; degilse DUR."""
    eski, bizim, suren = {g["id"] for g in Y["gorsel"]}, d.get("bizim") or {}, d.get("suren")
    yabanci = [x["rank"] for x in R if int(x["listing_image_id"]) not in eski and str(x["listing_image_id"]) not in bizim]
    if yabanci and not (suren and yabanci == [suren["sira"]] and duz(R[suren["sira"] - 1].get("alt_text")) == suren["alt"]):
        dur(f"{yabanci}. siradaki gorsel yedekte yok, bu arac da yuklemedi; elle bakilmali")
    if [x.get("rank") for x in R] != list(range(1, len(R) + 1)):
        dur("gorsel sira numaralari ardisik degil")


def galeri_yaz(api, shop, H, Y, d, kayit):
    """Gorselleri hedef sirayla koyar: var olan siranin ustune, eksik sirayi sona, fazlayi siler. Ilan hicbir an gorselsiz kalmaz."""
    lid, bizim, asil = api.lid, d.setdefault("bizim", {}), {str(g["id"]): g["sha256"] for g in Y["gorsel"]}
    R = galeri_oku(api)
    galeri_denetle(R, Y, d)
    if d.get("suren"):                                    # denetimden gecti: cevabi gelmeyen yukleme bizim, icerigi kesin degil; ustune yeniden yazilir
        bizim.update({x: "belirsiz" for x in (str(g["listing_image_id"]) for g in R) if x not in {**asil, **bizim}})
        d.pop("suren")
        kayit(True)
    kimlik = lambda: [int(x["listing_image_id"]) for x in galeri_oku(api)]      # noqa: E731
    for i, g in enumerate(H["galeri"]):
        R = galeri_oku(api)
        A = [int(x["listing_image_id"]) for x in R]
        if i < len(A) and bizim.get(str(A[i]), asil.get(str(A[i]))) == g["sha"] and duz(R[i].get("alt_text")) == g["alt"]:
            continue
        if i > len(A):
            dur(f"{i + 1}. sira icin onceki gorsel eksik")
        d["suren"] = dict(sira=i + 1, alt=g["alt"])       # cevap gelmezse sonraki kosu bu siradaki gorseli kendi yarim isi sayar
        kayit(True)
        veri = {"rank": str(i + 1), "alt_text": g["alt"], **({"overwrite": "true"} if i < len(A) else {})}
        with g["yol"].open("rb") as f:
            y = int(api.post_file(f"/shops/{shop}/listings/{lid}/images", files={"image": (g["yol"].name, f, "image/jpeg")}, data=veri, tekrar=1)["listing_image_id"])
        bizim[str(y)] = g["sha"]
        d.pop("suren")
        kayit()
        bek = [*A[:i], y, *A[i + 1:]]
        tekrar_oku(kimlik, lambda x: x == bek, f"{i + 1}. gorsel")
        E.log(f"  gorsel {i + 1}/{len(H['galeri'])} {g['yol'].name}")
    A = kimlik()
    for iid in reversed(A[len(H["galeri"]):]):
        api.sil(f"/shops/{shop}/listings/{lid}/images/{iid}")
        E.log(f"  fazla gorsel silindi: {iid}")
    if len(A) > len(H["galeri"]):
        tekrar_oku(kimlik, lambda x: x == A[:len(H["galeri"])], "fazla gorsel silme")


def renk_bagla(api, shop, H):
    if not H["renk"]:
        return
    R, kim = galeri_oku(api), renk_kimlik(api.get(f"/listings/{api.lid}/inventory"))
    if [duz(x.get("alt_text")) for x in R] != [g["alt"] for g in H["galeri"]] or not set(H["renk"]) <= set(kim):
        dur(f"renk bagi: gorseller hedef sirada degil ya da renk kimligi okunamadi: {sorted(kim)}")
    api.govdeyle("POST", f"/shops/{shop}/listings/{api.lid}/variation-images",
                 {"variation_images": [dict(property_id=P_RENK, value_id=kim[r], image_id=int(R[i]["listing_image_id"])) for r, i in H["renk"].items()]})


def metin_yaz(api, shop, Y, H):
    """Aciklama + malzeme. updateListing taslagi yayina alir: state yazimdan hemen once okunur, yalniz yayindaki ilana yazilir."""
    L = api.get(f"/listings/{api.lid}")
    if L.get("state") != "active":
        raise SystemExit("DUR: ilan yayinda degil; metin yazilmaz")
    v = {}
    if duz(L.get("description")) != duz(H["metin"]):
        v["description"] = H["metin"]
    if [duz(x) for x in L.get("materials") or []] != H["malzeme"]:
        v["materials"] = ",".join(H["malzeme"])
    if not v:
        return
    if H["ad"] == "eski" and "description" in v:
        E.geri_alma_izni(api.lid, H["metin"], E.ozet(ham_aciklama(Y)))
    with E.artwork_kabul_tek_burc():
        api.govdeyle("PATCH", f"/shops/{shop}/listings/{api.lid}", v, form=True)
    E.log(f"  metin yazildi: {sorted(v)}")


def film_yaz(api, shop, H, Y, d, kayit):
    """yeni: filmler silinir (EN SON adim); hedefte film varsa dokunulmaz. eski: ilanda hic film yoksa yedekteki film bir kez yuklenir."""
    yol, V = f"/shops/{shop}/listings/{api.lid}/videos", film_oku(api)
    if not film_tanidik(V, Y, d):
        dur("ilanda taninmayan film var; filme dokunulmadi")
    if not H["film"]:
        for v in V:
            api.sil(f"{yol}/{v['id']}")
            E.log(f"  film silindi: {v['id']}")
        if V:
            tekrar_oku(lambda: film_oku(api), lambda x: not x, "film silme")
        return
    if V or H["ad"] == "yeni":                            # film ilanda kalacaksa yeni hedefte hic film yazilmaz; eksikse kontrol FAIL verir
        return
    if d.get("film_suren"):
        dur("onceki kosuda film yuklemesinin cevabi gelmedi ve ilanda film gorunmuyor; elle bakilmali (DURUM.json film_suren)")
    d["film_suren"] = True
    try:
        kayit(True)
    except SystemExit:                                    # istek hic gitmedi: isaret kalirsa sonraki geri donus kilitlenir
        d.pop("film_suren")
        kayit()
        raise
    g, api.film_izni = H["film"][0], True
    try:
        with g["yol"].open("rb") as f:
            y = api.post_file(yol, files={"video": (g["yol"].name, f, "video/mp4")}, data={"name": g["yol"].name}, tekrar=1)
    except SystemExit as e:
        if str(e.code).startswith("DUR: kota") or re.search(r"/videos -> (400|401|403|404|413|422|429):", str(e.code)):      # kesin ret: film yok
            d.pop("film_suren")
            kayit()
        raise
    finally:
        api.film_izni = False
    if y.get("video_id"):
        d.setdefault("film", []).append(int(y["video_id"]))
        d.pop("film_suren")
        kayit()
    tekrar_oku(lambda: film_oku(api), lambda x: len(x) == 1 and x[0]["durum"] == "active", "film")


def kapilar(api, shop, ad, P, Y, H, C, d):
    """Ilk yazimdan onceki butun kontroller; biri tutmazsa hicbir sey yazilmaz."""
    ilan_mi(C, ad)
    if C["alan"]["state"] != "active":
        dur(f"ilan yayinda degil: {C['alan']['state']}")
    a, b = sabit(C), sabit(Y)
    if a != b:
        dur(f"canli ilan yedekten farkli: {[x for x in a if a[x] != b[x]]}; once yeni yedek alinmali, hicbir sey yazilmadi")
    if C["alan"]["description"] not in (duz(ham_aciklama(Y)), duz(P["aciklama"])) or C["alan"]["materials"] not in (Y["alan"]["materials"], P["malzeme"]):
        dur("canli aciklama ya da malzeme yedekten farkli; hicbir sey yazilmadi")
    if not any(soru_esit(C["soru"], s) for s in (Y["soru"], yeni_sorular(P, Y))):
        dur("canli kutular yedekten farkli; hicbir sey yazilmadi")
    if adetsiz(C["secenek"]) not in (adetsiz(Y["secenek"]), adetsiz([s for s in Y["secenek"] if not P["kaldir_boy"] or boy(s) != P["kaldir_boy"]])):
        dur("canli secenek ya da fiyat yedekten farkli; once yeni yedek alinmali, hicbir sey yazilmadi")
    if C["ceviri"]:
        dur(f"ilanda ceviri var ({C['ceviri']}); yeni metinle celisir")
    if H["ad"] == "yeni" and C["satis"] != Y["satis"]:
        dur(f"yedekten sonra satis var ({Y['satis']} -> {C['satis']}); once o siparis eski kuralla bitirilmeli")
    if H["ad"] == "yeni":
        yasak = E.metin_yasak_kapisi("PATCH", f"/shops/{shop}/listings/{api.lid}", mod="ENGEL", data={
            "description": H["metin"], "materials": H["malzeme"], "alt_text": " ".join(g["alt"] for g in H["galeri"]), "instructions": " ".join(q.get("instructions") or "" for q in H["soru"])})
        if yasak or re.search("[–—]", H["metin"] + json.dumps(H["soru"], ensure_ascii=False)):
            dur(f"yeni metinde yasak ifade ya da uzun tire var: {yasak}")
        with E.artwork_kabul_tek_burc():
            if not E.beyan_var(H["metin"], "en"):
                dur("yeni aciklamada ozgun cizim notu yok")
    galeri_denetle([dict(rank=g["sira"], listing_image_id=g["id"], alt_text=g["alt"]) for g in C["gorsel"]], Y, d)
    if H["ad"] == "yeni" and not film_tanidik(C["film"], Y, d):      # geri donuste film sorunu gorsel, secenek ve metnin geri konmasini engellemez
        dur("ilandaki film taninmiyor; hicbir sey yazilmadi")
    if H["ad"] == "yeni" and H["film"] and len(C["film"]) != len(H["film"]):
        dur("film ilanda kalacakti ama ilanda yok; hicbir sey yazilmadi, once film karari yenilenmeli")
    if api.remaining is None or int(api.remaining) < ISTEK + E.KOTA_SINIRI:
        dur(f"kalan kota {api.remaining} < {ISTEK + E.KOTA_SINIRI}")


def uygula(api, shop, ad, P, Y, H, durum, kayit, out, kuru=False):
    C, d = canli_oku(api, shop), durum.setdefault(ad, {})
    kaydet(Path(out, f"ONCE_{ad}.json"), C)
    kapilar(api, shop, ad, P, Y, H, C, d)
    if kuru:
        kaydet(Path(out, f"KURU_{ad}.json"), dict(sonuc="PASS", degisecek=farklar(C, Y, H, d), secenek=[len(C["secenek"]), len(H["secenek"])], envanter=govde(Y, C, H["secenek"]),
                                                  aciklama=H["metin"], malzeme=[C["alan"]["materials"], H["malzeme"]], soru=H["soru"], gorsel=[[g["yol"].name, g["alt"]] for g in H["galeri"]],
                                                  renk={r: H["galeri"][i]["yol"].name for r, i in H["renk"].items()}, silinecek_film=[] if H["film"] else [v["id"] for v in C["film"]], satis=C["satis"], kota=api.remaining))
        E.log(f"KURU {ad} PASS: degisecek {farklar(C, Y, H, d)} | gorsel {len(C['gorsel'])} -> {len(H['galeri'])} | secenek {len(C['secenek'])} -> {len(H['secenek'])} | kota {api.remaining}")
        return 0
    api.yaz_izni = True
    try:
        # kutular ilk: Etsy yonergeyi ya da siniri reddederse ilanin gerisi hic degismemis olur
        if not soru_esit(soru_oku(api), H["soru"]):
            api.govdeyle("POST", f"/shops/{shop}/listings/{api.lid}/personalization?supports_multiple_personalization_questions=true", {"personalization_questions": H["soru"]})
            tekrar_oku(lambda: soru_oku(api), lambda s: soru_esit(s, H["soru"]), "kutular")
            E.log("  kutular yazildi")
        if adetsiz(C["secenek"]) != adetsiz(H["secenek"]):
            api.govdeyle("PUT", f"/listings/{api.lid}/inventory", govde(Y, C, H["secenek"]))
            tekrar_oku(lambda: secenekler(api.get(f"/listings/{api.lid}/inventory")), lambda s: adetsiz(s) == adetsiz(H["secenek"]), "secenekler")
            E.log(f"  secenek: {len(C['secenek'])} -> {len(H['secenek'])}")
        metin_yaz(api, shop, Y, H)
        d["metin_saat"] = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())      # bu saatten sonraki siparis yeni kurala tabidir
        kayit()
        galeri_yaz(api, shop, H, Y, d, kayit)
        renk_bagla(api, shop, H)
        film_yaz(api, shop, H, Y, d, kayit)
    except (SystemExit, Exception):
        try:
            kaydet(Path(out, f"YARIM_{ad}.json"), canli_oku(api, shop))
        except (SystemExit, Exception) as e:
            E.log(f"::warning::yarim hal okunamadi: {e}")
        raise
    finally:
        api.yaz_izni = False
    return kontrol(api, shop, ad, Y, H, d, out, tur=6)


def kontrol(api, shop, ad, Y, H, d, out, tur=1):
    for i in range(tur):
        C = canli_oku(api, shop)
        k = farklar(C, Y, H, d)
        if not k or i == tur - 1:
            break
        time.sleep(BEKLE_SN)
    if C["satis"] != Y["satis"]:
        E.log(f"::warning::{ad}: yedekten sonra satis var ({Y['satis']} -> {C['satis']})")
    kaydet(Path(out, f"KONTROL_{ad}.json"), dict(sonuc="FAIL" if k else "PASS", hedef=H["ad"], kotu=k, satis=[Y["satis"], C["satis"]], metin_saat=d.get("metin_saat"), canli=C, kalan_kota=api.remaining))
    E.log(f"KONTROL {ad} ({H['ad']}): {'FAIL ' + str(k) if k else 'PASS'} | gorsel {len(C['gorsel'])} | secenek {len(C['secenek'])} | film {len(C['film'])} | kota {api.remaining}")
    return 1 if k else 0


# ---------------------------------------------------------------- yedek
def indir(u):
    if not CDN.match(u or ""):
        dur(f"beklenmeyen adres {str(u)[:60]}")
    r = requests.get(u, timeout=120)
    r.raise_for_status()
    return r.content


def yedek(api, shop, ad, out):
    C = canli_oku(api, shop)
    k = Path(out, "YEDEK", ad)
    k.mkdir(parents=True, exist_ok=True)
    for x, ek in [(g, "jpg") for g in C["gorsel"]] + [(v, "mp4") for v in C["film"]]:
        b = indir(x["adres"])
        x["dosya"], x["sha256"] = (f"{x['sira']:02d}_{x['id']}.jpg" if ek == "jpg" else f"film_{x['id']}.mp4"), sha(b)
        (k / x["dosya"]).write_bytes(b)
    kaydet(k / "ILAN.json", C)
    kaydet(Path(out, f"OZET_{ad}.json"), dict(ilan_sha256=sha((k / "ILAN.json").read_bytes()), kutular=[[q.get("question_text"), q.get("question_type"), q.get("required"), q.get("max_allowed_characters"),
                                                                                                    q.get("instructions")] for q in C["soru"]], malzeme=C["alan"]["materials"], ceviri=C["ceviri"], satis=C["satis"], kota=api.remaining))
    E.log(f"YEDEK {ad}: {C['alan']['state']} {C['alan']['listing_type']} | gorsel {len(C['gorsel'])} | film {len(C['film'])} | secenek {len(C['secenek'])} | satis {C['satis']} | ceviri {C['ceviri']} | kota {api.remaining}")
    ilan_mi(C, ad)
    return 0


def yedek_oku(P, klasor, ad):
    p = Path(klasor, "ILAN.json")
    if not P.get("yedek_sha256") or not p.is_file() or sha(p.read_bytes()) != P["yedek_sha256"]:
        dur(f"{ad}: yedek yok ya da planda sabitlenen yedek degil")
    Y = json.loads(p.read_text(encoding="utf-8"))
    ilan_mi(Y, ad)
    return Y


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--mod", required=True, choices=("yedek", "kuru", "yaz", "geri", "kontrol"))
    ap.add_argument("--ilan", required=True, choices=("ikisi", *ILANLAR))
    ap.add_argument("--hedef", choices=("yeni", "eski"), default="yeni")
    ap.add_argument("--confirm", default="")
    ap.add_argument("--medya", default="_medya")
    ap.add_argument("--yedek", default="_yedek")
    ap.add_argument("--durum", default="_work/DURUM.json")
    ap.add_argument("--durum-uzak", default="")
    ap.add_argument("--out", default="_out")
    a = ap.parse_args(argv)
    adlar = list(ILANLAR) if a.ilan == "ikisi" else [a.ilan]
    if {k: v["ilan"] for k, v in PLAN["ilanlar"].items()} != ILANLAR:
        dur("plandaki ilan numaralari bu aracin ilanlari degil")
    if a.mod in ONAY and a.confirm != ONAY[a.mod]:
        dur(f"--confirm {ONAY[a.mod]} gerekli")
    shop, eski, is_ = os.environ["ETSY_SHOP_ID"], a.mod == "geri" or (a.mod == "kontrol" and a.hedef == "eski"), {}
    if a.mod != "yedek":                                  # butun dosyalar ve hedefler ilk istekten ONCE hazir
        for ad in adlar:
            P = PLAN["ilanlar"][ad]
            Y = yedek_oku(P, Path(a.yedek, ad), ad)
            is_[ad] = P, Y, hedef_kur(P, Y, eski, Path(a.medya, ad), Path(a.yedek, ad))
    store = E.TokenStore(os.environ["TOKEN_FILE"], os.environ.get("ETSY_API_KEY", ""), os.environ.get("ETSY_SHARED_SECRET", ""))
    if store.needs_refresh():
        store.refresh()
    api, durum, rc = Istemci(store), oku_json(a.durum), 0
    for ad in adlar:                                      # sira: poster, sonra dijital
        api.lid = ILANLAR[ad]
        if a.mod == "yedek":
            yedek(api, shop, ad, a.out)
            continue
        P, Y, H = is_[ad]
        if a.mod == "kontrol":
            rc |= kontrol(api, shop, ad, Y, H, durum.get(ad) or {}, a.out)
        elif uygula(api, shop, ad, P, Y, H, durum, lambda sart=False: durum_kaydet(durum, a.durum, a.durum_uzak, sart), a.out, kuru=a.mod == "kuru"):
            return 1                                      # poster PASS olmadan dijitale gecilmez
    return rc


if __name__ == "__main__":
    sys.exit(main())
