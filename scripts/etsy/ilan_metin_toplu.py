#!/usr/bin/env python3
"""TOPLU METIN + KUTU duzeltmesi, YAYINDAKI 102 ilan: 24 tek burc (12 poster + 12 dijital) ve 78 eski 2027 takvimi. Yeni aciklama, kutu siniri / yonergesi; 11 tek burc
posterinde malzeme satiri ve 24x30 boyunun kalkmasi. Gorsel, film, baslik, etiket, fiyat, durum yazma yolu YOKTUR. Icerik ilan_metin_toplu.json'dadir.
HAZIRLIK: Serdar 25 Ara 2026 "Evet, işleri başlat" yalniz araci hazirlamaya; CANLIYA YAZMAK AYRI ONAY ister.

TAKVIM IKINCI YAZIM (Serdar 1 Oca 2027 22:05 TR "Ok": 2 Ocak'ta yazilir, kapaklardan sonra): 78 takvimde kisa aciklama, sonda tek satir yapay zeka beyani, son kutunun adi ve yonergesi; 25 Ara'da yazilan metin artik "eski"dir.
Bu yuzden takvim yedegi bos: once yeni yedek kosusu, ozeti plana. Deneme ilani Boga-Basak 4644718607. Takvimlerde kayitli ceviri yoktur; ilanda ceviri gorulurse yazim durur.

  --mod yedek   : SALT OKUMA. Ailenin butun ilanlari tek dosyaya (YEDEK_<aile>.json); ozeti plana elle sabitlenir.
  --mod prova   : SALT OKUMA. Yazimdan onceki butun kapilar + ilan ilan degisecekler + tahmini istek.
  --mod yaz     : --confirm METIN_CANLI (serdar-yayin onayi). Ilanlar SIRAYLA yazilir, her biri geri okunur; ilk hatada durur. Kota yetmezse sonraki ilana baslanmaz.
                  Yarida kalirsa ayni komut yeniden kosulur: ayri durum dosyasi yok, biten ilan canli halinden anlasilir ve atlanir.
  --mod geri    : --confirm METIN_GERI (serdar-yayin onayi). Yedekten farkli olan ilanlar yedekteki hale doner; --ilan ile tek ilan.
  --mod kontrol : SALT OKUMA. Canli hal hedefle karsilastirilir (--hedef yeni | eski).
  --aile tekburc | takvim | hepsi,  --parti deneme (aile basina 1 ilan) | kalan | hepsi
geri: yalniz bu aracin yazdigi parcalar doner; yedekten sonra yapilan baska degisiklik (gorsel, baslik, fiyat) kalir. yedek ile yaz ayni gun olmali: yazilmamis ilanda
arada baska degisiklik olursa yaz durur; hic ilan yazilmadiysa yeni yedek alinir, yazildiysa o ilan --ilan disinda birakilip elle bakilir.
ELLE: yazimdan once bekleyen siparis olmamali (bekleyen siparis eski metne gore verilmistir).
Yazim sirasi: kutu, (poster) secenek + renk baglari, EN SON aciklama. Satilan adet fark sayilmaz.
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

sys.path.insert(0, str(Path(__file__).resolve().parent))
import etsy_common as E  # noqa: E402
import tek_burc_ilan as T  # noqa: E402  (yalniz yan etkisiz yardimcilar: secenek okuma / kurma)
from boga_basak_ilan import dur, duz, fiyat, kaydet, sha, sirali  # noqa: E402
from kutu_etiket_yaz import ayni as soru_ayni, temiz as soru_temiz  # noqa: E402

KOK = Path(__file__).resolve().parents[2]
PLAN = json.loads(Path(__file__).with_name("ilan_metin_toplu.json").read_text(encoding="utf-8"))
AILE = ("tekburc", "takvim")
ONAY = {"yaz": "METIN_CANLI", "geri": "METIN_GERI"}
DAHIL = "images,videos,translations,personalization"      # /listings/batch ile olculdu (24 Ara 2026, 267 ilan); 25 ilan = 1 istek
ALAN = ("state", "title", "tags", "shop_section_id", "taxonomy_id", "shipping_profile_id", "return_policy_id", "who_made", "when_made", "is_supply", "should_auto_renew",
        "is_customizable", "is_personalizable", "listing_type", "processing_min", "processing_max", "language", "production_partners")
ISTEK = {False: 14, True: 30}      # ilan basina baslama payi (poster mi): olagan 4 / 14 istek, kalani yeniden okuma payi
TAZE_SN = 20
BEKLE_SN = 5


class Istemci(E.Etsy):
    """Yazma izin listesi: yalniz o an islenen PLAN ilani, yalniz onceden verilen govde, yalniz su uclar (kutu, envanter, renk bagi, aciklama + malzeme)."""
    lid = None
    izinli = None             # (yontem, yol, govde): tek kullanimlik

    def _izin(self, yontem, yol, veri=None):
        m, s = str(yontem).upper(), rf"/shops/\d+/listings/{self.lid}"
        if m == "GET":
            return
        uc = ((m == "POST" and re.fullmatch(s + r"/personalization\?supports_multiple_personalization_questions=true", yol)) or (m == "PUT" and yol == f"/listings/{self.lid}/inventory")
              or (m == "POST" and re.fullmatch(s + "/variation-images", yol)) or (m == "PATCH" and re.fullmatch(s, yol) and veri and set(veri) <= {"description", "materials"}))
        if self.lid not in PLAN["ilanlar"] or self.izinli is None or (m, yol, veri) != self.izinli or not uc:
            raise SystemExit(f"YASAK yazma: {m} {yol}")

    def _call(self, method, path, params=None, data=None, ok404=False, json_body=None, tek=False):
        self._izin(method, path, data if data is not None else json_body)
        return super()._call(method, path, params=params, data=data, ok404=ok404, json_body=json_body, tek=tek)

    def post_file(self, path, *a, **k):
        raise SystemExit(f"YASAK yazma: dosya {path}")

    def govdeyle(self, yontem, yol, veri, form=False):
        self.izinli = (yontem, yol, veri)
        try:
            return self._call(yontem, yol, **{"data" if form else "json_body": veri})
        finally:
            self.izinli = None


# ---------------------------------------------------------------- okuma
def soru_duz(S):
    return [{**soru_temiz(q), "question_text": duz(q.get("question_text")), **({"instructions": duz(q["instructions"])} if q.get("instructions") else {})} for q in S or []]


def coz(x):
    """Toplu okumadaki bir ilan -> karsilastirilan hal."""
    a = {k: x.get(k) for k in ALAN}
    a.update(title=duz(x.get("title")), tags=[duz(t) for t in x.get("tags") or []], price=fiyat(x["price"]), production_partners=sorted(int(p["production_partner_id"]) for p in x.get("production_partners") or []))
    dil, C = x.get("language"), x.get("translations") or {}
    return json.loads(json.dumps(dict(
        listing_id=str(x["listing_id"]), alan=a, aciklama=html.unescape(x.get("description") or ""), malzeme=[duz(m) for m in x.get("materials") or []],
        soru=soru_duz((x.get("personalization") or {}).get("personalization_questions")), ceviri=sorted(d for d, t in C.items() if t and d != dil and (t.get("title") or t.get("description"))),
        ayna=duz((C.get(dil) or {}).get("description")) or None, gorsel=[[int(g["rank"]), int(g["listing_image_id"]), duz(g.get("alt_text"))] for g in sirali(x.get("images"))],
        film=[[int(v["video_id"]), v.get("video_state")] for v in x.get("videos") or []])))


def oku(api, idler):
    out = {}
    for i in range(0, len(idler), 25):
        for x in (api.get("/listings/batch", params={"listing_ids": ",".join(idler[i:i + 25]), "includes": DAHIL}) or {}).get("results") or []:
            if any(k not in x for k in ("translations", "personalization", "images", "videos")):
                dur(f"toplu okuma eksik alan verdi: {x.get('listing_id')}")
            out[str(x["listing_id"])] = coz(x)
    if set(out) != set(idler):
        dur(f"toplu okuma beklenen ilanlari vermedi: {sorted(set(idler) ^ set(out))[:5]}")
    return out


def ek_oku(api, shop):
    """Yalniz poster: boy / renk secenekleri ve renk -> gorsel baglari."""
    inv = api.get(f"/listings/{api.lid}/inventory")
    kim = T.renk_kimlik(inv)
    ad = {v: k for k, v in kim.items()}
    bag = {ad.get(int(x["value_id"]), str(x["value_id"])): int(x["image_id"]) for x in (api.get(f"/shops/{shop}/listings/{api.lid}/variation-images", ok404=True) or {}).get("results") or []}
    return json.loads(json.dumps(dict(secenek=T.secenekler(inv), envanter_alan={a: sorted(inv.get(a) or []) for a in T.ENV_ALAN}, bag=bag, renk=kim)))


def kutu_oku(api):
    return soru_duz((api.get(f"/listings/{api.lid}/personalization", ok404=True) or {}).get("personalization_questions"))


def poster_mu(P):
    return P["aile"] == "tekburc" and P["tur"] == "poster"


def tek_oku(api, C):
    """Toplu okumadaki hal + ilanin KENDI ucundan taze durum, metin, malzeme, baslik, gorsel (1 istek). Kutu, ceviri ve film toplu okumadan kalir."""
    L = api.get(f"/listings/{api.lid}", params={"includes": "images"})
    return {**C, **{k: v for k, v in coz(L).items() if k in ("listing_id", "alan", "aciklama", "malzeme", "gorsel")}, "saat": time.time()}


# ---------------------------------------------------------------- hedef ve karsilastirma
def tek_burc_tablo():
    return {r["listing_id"]: (r["burc"], {"baski": "poster"}.get(r["teslim"], r["teslim"])) for r in csv.DictReader((KOK / "data/pod/tek_burc12_ids.csv").open(encoding="utf-8"))}


def ilan_mi(P, C):
    """Bu gercekten o ilan mi: tek burcta burc tablosu, takvimde isim kutularindaki burclar + tur (basliktan burc tahmin edilmez)."""
    lid, kutu = C["listing_id"], [q["question_text"] for q in C["soru"]]
    if P["aile"] == "tekburc":
        ok = tek_burc_tablo().get(lid) == (P["kod"], P["tur"]) and kutu == ["Background Color", "Name (Optional)", "Optional Birth Date or Short Note"]
    else:
        a, b = (x.capitalize() for x in P["kod"].split("_"))
        son = "Optional: City, Special Dates & Note"      # plan bu kutunun adini degistiriyorsa yeni adi da ayni ilandir
        ok = (kutu[:-1] == ["Background Color", *([f"Name under {a} (Left)", f"Name under {a} (Right)"] if a == b else [f"Name under {a}", f"Name under {b}"])]
              and kutu[-1] in (son, P["kutular"].get(son, {}).get("yeni_ad") or son))
    if not ok or C["alan"]["listing_type"] != ("physical" if poster_mu(P) else "download"):
        dur(f"{lid} beklenen {P['aile']} {P['kod']} ilani degil: {kutu} {C['alan']['listing_type']}")


def yeni_soru(P, S):
    out = [dict(q) for q in S]
    if not set(P["kutular"]) <= {q["question_text"] for q in out}:
        dur(f"planlanan kutu ilanda yok: {sorted(P['kutular'])}")
    for q in out:
        k = P["kutular"].get(q["question_text"])
        if k:
            if q["question_type"] != "text_input" or len(k["yonerge"]) > 120:      # Etsy siniri 120 karakter
                dur(f"kutu yazi kutusu degil ya da yonerge uzun: {q['question_text']}")
            if len(k.get("yeni_ad") or "") > 45:                                    # Etsy siniri 45 karakter
                dur(f"yeni kutu adi uzun: {k['yeni_ad']}")
            q.update(instructions=k["yonerge"], **({"max_allowed_characters": k["sinir"]} if k["sinir"] else {}), **({"question_text": k["yeni_ad"]} if k.get("yeni_ad") else {}))
    return out


def sirasiz(S):
    """Secenekler, satilan adet ve sira haric."""
    return sorted(T.adetsiz(S), key=T.anahtar)


def yeni_secenek(P, Y):
    s = Y.get("secenek")
    if not P["kaldir_boy"] or s is None:
        return s
    n, boylar = [x for x in s if T.boy(x) != P["kaldir_boy"]], list(dict.fromkeys(T.boy(x) for x in s))
    if len(boylar) != 14 or len(s) != 84 or len(n) != 78 or not all(x["acik"] for x in s):
        dur(f"yedekteki secenekler 14 boy x 6 renk degil: {boylar} ({len(s)})")
    return n


def eski_secenek(Y, C):
    """Geri donus: canlidaki secenekler oldugu gibi (fiyat, hazirlik, adet bu arada degismis olabilir); yalniz eksik boy yedekten eklenir. Etsy karisik adedi
    reddeder (scripts/pod/yayilim_78.py, 25 Eyl): eklenen secenek canlidaki adedi ve hazirlik tanimini alir."""
    if "secenek" not in C or "secenek" not in Y:
        return Y.get("secenek")
    v = {T.anahtar(x): x for x in C["secenek"]}
    if not set(v) <= {T.anahtar(x) for x in Y["secenek"]}:
        dur("canlida yedekte olmayan secenek var; geri donus elle bakilmali")
    adet, haz = min(x["adet"] for x in C["secenek"]), {x["hazirlik"] for x in C["secenek"]}
    return [v.get(T.anahtar(x)) or {**x, "adet": adet, "hazirlik": haz.copy().pop() if len(haz) == 1 else x["hazirlik"]} for x in Y["secenek"]]


def hedef(P, Y, eski, C=None):
    """Yazilacak hal. bag: yedekteki renk baglari; geri donuste gorseller bu arada degistiyse canlidaki baglar korunur."""
    if eski:
        bag = Y.get("bag")
        if C and "bag" in C:
            var = {g[1] for g in C["gorsel"]}
            bag = {**{r: g for r, g in Y["bag"].items() if g in var}, **C["bag"]}
        # malzemesi bos olan ilan (2 poster): bos liste yazmanin Etsy'deki sonucu olculmedi; geri donuste "matte art paper" kalir (dogru bilgi)
        return dict(ad="eski", metin=Y["aciklama"], malzeme=Y["malzeme"] or None, soru=Y["soru"], secenek=eski_secenek(Y, C or {}), bag=bag)
    return dict(ad="yeni", metin=P["aciklama"], malzeme=P["malzeme"] or Y["malzeme"] or None, soru=yeni_soru(P, Y["soru"]), secenek=yeni_secenek(P, Y), bag=Y.get("bag"))


def sabit(C):
    """Bu aracin hic yazmadigi her sey."""
    return {k: C.get(k) for k in ("alan", "ceviri", "gorsel", "film", "envanter_alan")}


def sabit_fark(C, B):
    a, b = sabit(C), sabit(B)
    return [f"alan.{x}" for x in a["alan"] if a["alan"][x] != b["alan"].get(x)] + [x for x in a if x != "alan" and x in C and x in B and a[x] != b[x]]


def metin_fark(C, H):
    """Aciklama, malzeme, kutu: hedeften farkli olanlar."""
    return (["aciklama"] * (duz(C["aciklama"]) != duz(H["metin"])) + ["malzeme"] * (H["malzeme"] is not None and C["malzeme"] != H["malzeme"])
            + ["kutu"] * (not soru_ayni(C["soru"], H["soru"])))


def bitti(C, H):
    """Bu aracin isi bu ilanda bitmis mi: metin, kutu, boy listesi ve her rengin bagi yerinde. Fiyat, hazirlik ya da bagli gorsel baska isle degistiyse yine bitmistir."""
    return not metin_fark(C, H) and (H["secenek"] is None or ({T.anahtar(x) for x in C["secenek"]} == {T.anahtar(x) for x in H["secenek"]} and set(C["bag"]) == set(H["bag"])))


def farklar(C, B, H):
    """Canli hal ile hedef arasindaki farklar; B: degismemesi gerekenlerin dayanagi (yazimda: yazimdan hemen onceki hal, kontrolde: yedek)."""
    k = sabit_fark(C, B) + metin_fark(C, H)
    if H["secenek"] is not None:
        k += ["secenek"] * (sirasiz(C["secenek"]) != sirasiz(H["secenek"])) + ["renk_bagi"] * (C["bag"] != H["bag"])
    return k


def metin_kapisi(P, shop, lid, H):
    """Yeni metnin kendisi: yasak ifade, uzun tire, ozgun cizim notu."""
    yasak = E.metin_yasak_kapisi("PATCH", f"/shops/{shop}/listings/{lid}", mod="ENGEL", data={"description": H["metin"], "materials": H["malzeme"], "instructions": " ".join(q.get("instructions") or "" for q in H["soru"])})
    with kabul(P):
        beyan = E.beyan_var(H["metin"], "en")
    if yasak or not beyan or re.search("[–—]", H["metin"] + json.dumps(H["soru"], ensure_ascii=False)):
        dur(f"{lid}: yeni metinde yasak ifade, uzun tire ya da eksik cizim notu: {yasak} beyan={beyan}")


def kabul(P):
    return E.artwork_kabul_tek_burc() if P["aile"] == "tekburc" else E.artwork_kabul()


def siparis_kapisi(P, lid):
    """Yeni metin siparis sistemiyle ayni seyi soylemeli: poster yolu acik, bos kutu 'yazisiz' sayilmiyor (Akrep'in iki ilaninda yazisiz)."""
    if P["aile"] != "tekburc":
        return
    c = json.loads((KOK / "config/siparis_yeni.json").read_text(encoding="utf-8"))
    acik, bos = c.get("tek_burc_acik"), c.get("tek_burc_bos_yazisiz")
    if poster_mu(P) and acik is not True and lid not in (acik or []):
        dur(f"{lid} {P['kod']}: posterin siparis yolu kapali (config/siparis_yeni.json tek_burc_acik)")
    if P["kod"] != "SCORPIO" and (bos is True or lid in (bos or [])):
        dur(f"{lid} {P['kod']}: siparis sistemi bos kutuyu yazisiz sayiyor, metin burc adi diyor")


def kapilar(P, Y, C, H):
    """Ilandaki ilk yazimdan once; biri tutmazsa o ilana hicbir sey yazilmaz. Her parca ya yedekteki ya yeni halinde olmali."""
    lid = C["listing_id"]
    ilan_mi(P, C)
    if C["alan"]["state"] != "active":
        dur(f"{lid} yayinda degil: {C['alan']['state']}")
    eski = H["ad"] == "eski"
    if C["ceviri"] and not eski:
        dur(f"{lid} ilanda ceviri var ({C['ceviri']}); yeni metinle celisir")
    s = sabit_fark(C, Y)
    if eski and "envanter_alan" in s:
        dur(f"{lid}: fiyat / adet / hazirlik ayari yedekten sonra boya gore degismis; geri donus onu ezerdi, elle bakilmali")
    if s and eski:                                       # geri donus yalniz bu aracin yazdigi parcalari degistirir; baska degisiklik onu engellemez
        E.log(f"::warning::{lid}: yedekten sonra baska degisiklik olmus ({s}); onlara dokunulmaz")
        s = []
    iki = [hedef(P, Y, x) for x in (True, False)]
    k = s + ["aciklama"] * (duz(C["aciklama"]) not in [duz(h["metin"]) for h in iki]) + ["malzeme"] * (C["malzeme"] not in (Y["malzeme"], iki[1]["malzeme"] or [])) + ["kutu"] * (not any(soru_ayni(C["soru"], h["soru"]) for h in iki))
    if "secenek" in C:
        ozu = (lambda S: sorted(T.anahtar(x) for x in S)) if eski else sirasiz
        k += ["secenek"] * (ozu(C["secenek"]) not in [ozu(h["secenek"]) for h in iki]) + ["renk_bagi"] * (not eski and not C["bag"].items() <= Y["bag"].items())
    if k:
        dur(f"{lid} canli ilan yedekten farkli: {k}; bu ilana bir sey yazilmadi")
    if not eski:
        siparis_kapisi(P, lid)


# ---------------------------------------------------------------- yazim
def tekrar(okuyucu, tamam, ne):
    for i in range(6):                                   # Etsy okumasi yazimdan sonra kisa sure bayat gelebilir
        x = okuyucu(i)
        if tamam(x):
            return x
        time.sleep(BEKLE_SN)
    dur(f"{ne} beklendigi gibi degismedi")


def ilan_yaz(api, shop, P, Y, C, H):
    """Bir ilan: farkli olan parcalar yazilir, sonra tamami geri okunur. Doner: (kalan farklar, dil kaydi henuz eski mi)."""
    lid, yol = api.lid, f"/shops/{shop}/listings/{api.lid}"
    if not soru_ayni(C["soru"], H["soru"]):              # kutular ilk: Etsy reddederse ilanin gerisi hic degismemis olur
        api.govdeyle("POST", yol + "/personalization?supports_multiple_personalization_questions=true", {"personalization_questions": H["soru"]})
    ek, env = {k: C[k] for k in ("secenek", "envanter_alan", "bag", "renk") if k in C}, False
    if ek and sirasiz(ek["secenek"]) != sirasiz(H["secenek"]):
        env = True
        api.govdeyle("PUT", f"/listings/{lid}/inventory", T.govde(Y, C, H["secenek"]))
        ek = tekrar(lambda i: ek_oku(api, shop), lambda x: sirasiz(x["secenek"]) == sirasiz(H["secenek"]), "secenekler")
        if T.adetsiz(ek["secenek"]) != T.adetsiz(H["secenek"]):
            E.log(f"::warning::{lid}: seceneklerin sirasi degisti; canli sayfada bakilmali")
    if ek and ek["bag"] != H["bag"]:                     # envanter yazimi renk baglarini dusurebilir
        if not set(H["bag"]) <= set(ek["renk"]):
            dur(f"renk kimligi okunamadi: {sorted(ek['renk'])}")
        api.govdeyle("POST", yol + "/variation-images", {"variation_images": [dict(property_id=T.P_RENK, value_id=ek["renk"][r], image_id=g) for r, g in H["bag"].items()]})
        ek = tekrar(lambda i: ek_oku(api, shop), lambda x: x["bag"] == H["bag"], "renk baglari")
    v = {**({"description": H["metin"]} if duz(C["aciklama"]) != duz(H["metin"]) else {}), **({"materials": ",".join(H["malzeme"])} if H["malzeme"] and C["malzeme"] != H["malzeme"] else {})}
    if v:
        # updateListing taslagi yayina alir: durum yazimdan hemen once okunmus olmali
        if time.time() - C["saat"] > TAZE_SN and (api.get(f"/listings/{lid}") or {}).get("state") != "active":
            dur("ilan artik yayinda degil; aciklama yazilmadi")
        if H["ad"] == "eski" and "description" in v:
            E.geri_alma_izni(lid, H["metin"], E.ozet(Y["aciklama"]))
        with kabul(P):
            api.govdeyle("PATCH", yol, v, form=True)

    def son(i):
        x = {**oku(api, [lid])[lid], **(ek_oku(api, shop) if env else ek)}      # renk baglari ilk okumada bayat gelmis olabilir
        if i >= 2:                                       # toplu okuma bayat kalirsa ayni iki parca tek ilan uclarindan okunur
            x = {**tek_oku(api, x), "soru": kutu_oku(api)}
        return x
    kalan, ayna = [None], [False]

    def tamam(x):
        kalan[0], ayna[0] = farklar(x, C, H), x["ayna"] not in (None, duz(H["metin"]))
        return not kalan[0]
    try:
        tekrar(son, tamam, "ilan")
    except SystemExit as e:
        if not str(e.code).startswith("DUR: ilan beklendigi"):
            raise
    if ayna[0]:
        E.log(f"::warning::{lid}: ilanin kendi dil kaydi (translations) henuz eski metni gosteriyor; kontrol kosusunda bakilmali")
    return kalan[0], ayna[0]


def deneme_kapisi(P, lid, C, Y):
    """kalan: ailenin deneme ilani canlida yeni halinde olmali."""
    k = metin_fark(C, hedef(P, Y, False)) + ["dil_kaydi"] * (C["ayna"] not in (None, duz(P["aciklama"])))
    if k:
        dur(f"once deneme: {P['aile']} deneme ilani {lid} canlida yeni halinde degil: {k}")


def is_yaz(api, shop, isler, Y, a, eski):
    """Once butun ilanlar toplu okunur, bitmemis olanlar kapilardan gecer; sonra yalniz onlar sirayla yazilir. Bitmis ilandaki baska degisiklik kalanlari durdurmaz."""
    rapor, R = [], Path(a.out, "RAPOR.json")
    den = [] if eski or a.parti == "deneme" else [x for v in PLAN["parti"].values() for x in v["deneme"] if PLAN["ilanlar"][x]["aile"] in {P["aile"] for _, P in isler}]
    ilk = oku(api, [lid for lid, _ in isler] + den)
    for x in den:
        deneme_kapisi(PLAN["ilanlar"][x], x, ilk[x], Y[x])
    for lid, P in isler:
        H = hedef(P, Y[lid], eski)
        if not eski:
            metin_kapisi(P, shop, lid, H)
        if metin_fark(ilk[lid], H):
            kapilar(P, Y[lid], ilk[lid], H)
    for lid, P in isler:
        ad = f"{P['aile']} {P['kod']} {P['tur']} {lid}"
        api.lid, n0 = lid, api.calls
        try:
            gerek = ISTEK[poster_mu(P)] + E.KOTA_SINIRI
            if api.remaining is None or int(api.remaining) < gerek:
                rapor.append([ad, f"KOTA YETMEDI ({api.remaining} < {gerek})"])
                break
            C = tek_oku(api, ilk[lid])                    # toplu okuma bayat olabilir: "tamam" karari da yazim da bu taze okumaya dayanir
            if poster_mu(P):
                C.update(ek_oku(api, shop))
            H = hedef(P, Y[lid], eski, C)
            eksik = sorted(set(Y[lid].get("bag") or {}) - set(H["bag"] or {}))
            if eksik:                                     # yalniz geri donuste olabilir: yedekteki gorsel artik yok, canlida da bag yok
                E.log(f"::error::{ad}: su renklerin gorsel bagi yok, yedekteki gorselleri de silinmis: {eksik}; Etsy'de elle baglanmali")
            if bitti(C, H):
                C["soru"] = kutu_oku(api)                 # kutu toplu okumadan gelmisti: "tamam" demeden taze okunur
            if bitti(C, H):
                rapor.append([ad, "ZATEN TAMAM", *[f"RENK BAGI EKSIK {eksik}"] * bool(eksik)])
                continue
            kapilar(P, Y[lid], C, H)
            kaydet(Path(a.out, "ONCE", f"{lid}.json"), C)      # yazimdan hemen onceki hal (renk baglari dahil)
            k, ayna = ilan_yaz(api, shop, P, Y[lid], C, H)
            rapor.append([ad, f"FAIL {k}" if k else "PASS", api.calls - n0, *["dil kaydi henuz eski"] * ayna, *[f"RENK BAGI EKSIK {eksik}"] * bool(eksik)])
            E.log(f"{ad}: {rapor[-1][1]} | istek {api.calls - n0} | kota {api.remaining}")
            if k:
                break
        except BaseException as e:
            rapor.append([ad, f"DURDU: {str(e)[:300]}"])
            raise
        finally:
            kaydet(R, rapor)
    tamam = [x for x in rapor if x[1] in ("PASS", "ZATEN TAMAM")]
    E.log(f"TOPLU {'geri' if eski else 'yaz'}: {len(tamam)}/{len(isler)} tamam, {len(isler) - len(tamam)} kaldi | istek {api.calls} | kota {api.remaining}")
    return 0 if len(tamam) == len(isler) and "RENK BAGI EKSIK" not in str(rapor) else 1


# ---------------------------------------------------------------- salt okuma modlari
def is_oku(api, shop, isler, Y, a):
    C, rapor, rc = oku(api, [lid for lid, _ in isler]), {}, 0
    for lid, P in isler:
        api.lid = lid
        if a.mod == "kontrol" or lid in PLAN["parti"][P["aile"]]["deneme"]:      # yazimda kullanilan tek ilan okumasi yedek ve provada da birer kez denenir
            C[lid] = tek_oku(api, C[lid])
        if a.mod == "kontrol" and a.hedef == "eski":
            C[lid]["soru"] = kutu_oku(api)
        if poster_mu(P):
            C[lid].update(ek_oku(api, shop))
        ilan_mi(P, C[lid])
        if a.mod == "yedek":
            if E.ozet(duz(C[lid]["aciklama"])) != P["eski_sha256"]:
                E.log(f"::error::{lid} {P['kod']}: canli aciklama planin dayandigi metin degil")
                rapor[lid], rc = "PLAN ESKI", 1
            hedef(P, C[lid], False)                      # beklenmeyen boy listesi ya da kutu yedekte gorulsun
            continue
        H = hedef(P, Y[lid], a.mod == "kontrol" and a.hedef == "eski")
        k = farklar(C[lid], Y[lid], H)
        if a.mod == "prova":
            try:
                metin_kapisi(P, shop, lid, H)
                kapilar(P, Y[lid], C[lid], H)
                rapor[lid] = dict(kod=P["kod"], sonuc="PASS", degisecek=k, tahmini_istek=1 + 2 * poster_mu(P) + ((k != ["aciklama"]) + 2 + 9 * ("secenek" in k) if k else 0))
            except SystemExit as e:
                rapor[lid], rc = dict(kod=P["kod"], sonuc=str(e.code), degisecek=k), 1
                E.log(f"::error::{e.code}")
        else:
            ayna = C[lid]["ayna"] not in (None, duz(H["metin"]))
            rapor[lid], rc = dict(kod=P["kod"], sonuc="FAIL" if k or ayna else "PASS", fark=k + ["dil_kaydi"] * ayna), rc | bool(k or ayna)
    if a.mod == "yedek":
        for ad in AILE:
            v = {lid: C[lid] for lid, P in isler if P["aile"] == ad}
            if v:
                p = Path(a.out, f"YEDEK_{ad}.json")
                kaydet(p, v)
                E.log(f"YEDEK {ad}: {len(v)} ilan | sha256 {sha(p.read_bytes())}")
    kaydet(Path(a.out, "RAPOR.json"), rapor)
    bozuk = [x for x in rapor.values() if x == "PLAN ESKI" or isinstance(x, dict) and x["sonuc"] != "PASS"]
    if a.mod == "prova":
        E.log(f"TAHMINI YAZIM: {sum(x.get('tahmini_istek', 0) for x in rapor.values()) + 6} istek (yeniden okuma payi haric)")
    E.log(f"TOPLU {a.mod}: {len(isler)} ilan, {f'FAIL {len(bozuk)}' if rc else 'PASS'} | istek {api.calls} | kota {api.remaining}")
    return int(rc)


def sec(a):
    ad = AILE if a.aile == "hepsi" else (a.aile,)
    L = [lid for k in ad for p in (("deneme", "kalan") if a.parti == "hepsi" else (a.parti,)) for lid in PLAN["parti"][k][p]]
    L = [x for x in L if a.ilan in ("", x)] or dur(f"{a.ilan} bu partide degil")
    if a.mod == "yedek" and (a.ilan or a.parti != "hepsi"):
        dur("yedek yalniz ailenin tamami icin alinir")
    return [(lid, PLAN["ilanlar"][lid]) for lid in L]


def yedek_oku(isler, klasor):
    """Plana sabitlenen yedek; dosya yoksa, ozeti ya da metni tutmuyorsa DUR."""
    out = {}
    for ad in {P["aile"] for _, P in isler}:
        p, y = Path(klasor, f"YEDEK_{ad}.json"), PLAN["yedek"][ad]
        if not y["sha256"] or not p.is_file() or sha(p.read_bytes()) != y["sha256"]:
            dur(f"{ad}: yedek yok ya da planda sabitlenen yedek degil")
        out.update(json.loads(p.read_text(encoding="utf-8")))
    for lid, P in isler:
        if lid not in out or out[lid]["listing_id"] != lid or E.ozet(duz(out[lid]["aciklama"])) != P["eski_sha256"]:
            dur(f"{lid}: yedekte yok ya da yedekteki metin planin dayandigi metin degil")
        ilan_mi(P, out[lid])
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--mod", required=True, choices=("yedek", "prova", "kontrol", "yaz", "geri"))
    ap.add_argument("--aile", required=True, choices=(*AILE, "hepsi"))
    ap.add_argument("--parti", required=True, choices=("deneme", "kalan", "hepsi"))
    ap.add_argument("--ilan", default="")
    ap.add_argument("--hedef", choices=("yeni", "eski"), default="yeni")
    ap.add_argument("--confirm", default="")
    ap.add_argument("--yedek", default="_yedek")
    ap.add_argument("--out", default="_out")
    a = ap.parse_args(argv)
    if a.mod in ONAY and a.confirm != ONAY[a.mod]:
        dur(f"--confirm {ONAY[a.mod]} gerekli")
    if a.mod == "yaz" and a.parti == "hepsi":
        dur("once deneme, Serdar bakinca kalan; ikisi tek kosuda yazilmaz")
    isler = sec(a)
    Y = {} if a.mod == "yedek" else yedek_oku(isler + [(x, PLAN["ilanlar"][x]) for f in {P["aile"] for _, P in isler} for x in PLAN["parti"][f]["deneme"]], a.yedek)      # butun dosyalar ILK istekten once
    shop = os.environ["ETSY_SHOP_ID"]
    store = E.TokenStore(os.environ["TOKEN_FILE"], os.environ.get("ETSY_API_KEY", ""), os.environ.get("ETSY_SHARED_SECRET", ""))
    if store.needs_refresh():
        store.refresh()
    api = Istemci(store)
    return is_yaz(api, shop, isler, Y, a, a.mod == "geri") if a.mod in ONAY else is_oku(api, shop, isler, Y, a)


if __name__ == "__main__":
    sys.exit(main())
