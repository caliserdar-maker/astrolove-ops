#!/usr/bin/env python3
"""YAYINDAKI cift ilanlarinin aciklamasi, posterde kutu yonergeleri, 21 posterde baslik + etiket; baska alan YOK. 9 ceviri: dil duzeltmeleri + Ingilizce metindeki "MORE FOR" linkleri (78 cift posteri + yayindaki 36 cift dijital). INGILIZCE DAHIL 10 dilde musteri okumasi duzeltmeleri (20-24, 26, 27; ayrintisi docs/CEVIRI_GUNCELLE.md). 78 posterde ayrica siparis kutularinin YONERGESI (kutu adi, siniri, sirasi degismez: siparis sistemi ada bakar).
30 GUNLUK PLAN (Serdar 30 Ara 21:45 "Tamam hazirsa kabul", 31 Ara 00:46 "Evet, 7 aramayla yaz"): yalniz ceviri_guncelle_ust.json'daki 21 posterde BASLIK, 13 ETIKET ve ilk paragraf da 10 dilde yenilenir; geri modu ucunu de eski haline dondurur. Oteki ilanlarda baslik ve etiket degismez.
Gorsel, film, fiyat, durum yazma yolu YOKTUR (istemcinin izin listesi: /translations/<dil> PUT, yalniz description ya da title + description + tags tasiyan ilan PATCH'i, /personalization POST). updateListing taslagi yayina alir: PATCH'ten hemen once durum yeniden okunur, yalniz yayindaki ilana yazilir. Duzeltmeler ve metin ozetleri ceviri_guncelle.json'dadir.
Serdar 30 Ara 2026: ceviri kontrolu 18:39 "Evet"; hazir isin depoya kaydi 17:46 "Evet". Linkler: proje talimati bolum 8.
20-24, 26, 27, Ingilizce metin ve kutular: 30 Ara, Merkez istedi (musteri okumasi raporu). Bunlar icin Serdar karari YOK; yazim onayinda ayrica soylenir. 25 (posterin ilk cumlesi): kabul edilen planin 8. bolumu.
Dijital gruplar KAPALI (plandaki "bekle"): 3 Subat 2027 kararina kadar 30 gunluk kiyasin parcasi; sonra da ilk cumle planin 8. bolumune gore yeniden kurulup incelenmeden acilmaz.
CANLIYA YAZMAK AYRI SERDAR ONAYI ister; onay metninde ilan sayisi, 21 ilanda baslik + etiket, INGILIZCE metnin de degistigi, posterde kutu yonergeleri, uc kutu cumlesi (26), takvim linkinde PDF (27) ve 9 dilde link bolumu acikca yazilir.

  --mod prova   : SALT OKUMA. Grup okunur, kaydi _out/ONCE'ye yazilir, yeni metin kurulur, kapilar kosar.
  --mod yaz     : --confirm CEVIRI_CANLI (serdar-yayin onayi). Once BUTUN grup prova edilir: bir ilan tutmazsa hicbirine yazilmaz. Sonra ilan ilan: butun diller KENDI ucundan okunur, hepsi tutarsa eski hal
                  Drive'a yedeklenir, degisen diller yazilir, ilan geri okunur ve son hali _out/SONRA'ya (yeni yedek) yazilir. Yarida kalirsa yeniden kosulur: biten dil atlanir.
  --mod geri    : --confirm CEVIRI_GERI (serdar-yayin onayi). Aciklamalar yedekteki eski metne doner; sorunlu ilan atlanip raporlanir (cikis 1). --ilan ile tek ilan.
  --mod kontrol : SALT OKUMA. Canli metin hedefle karsilastirilir (--hedef yeni | eski), son hal _out/SONRA'ya yazilir.
SIRA: cift_poster_toplu / dijital_cift_toplu / tek ilan araclarinin "geri" modu, ceviriler bu aracla degistikten sonra farki gorup HIC YAZMADAN durur. O ilanlarda geri donus: once bu aracin geri'si, sonra otekininki; canli kontrol da bu aracin kontrol modudur (otekilerin kontrol'u aciklama / aciklama_<dil> farki verir).
Kosul: canli metin planda sabitlenen eski metin (ya da yazilmis yeni metin) degilse DUR. Ortam: ETSY_API_KEY, ETSY_SHARED_SECRET, ETSY_SHOP_ID, TOKEN_FILE."""
import argparse
import csv
import html
import json
import os
import re
import subprocess
import sys
import time
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import etsy_common as E  # noqa: E402
import ilan_kapisi as K  # noqa: E402
import toplu_okuma as TO  # noqa: E402
from dijital_cift_ilan import SORU_EK, soru_govde  # noqa: E402
from boga_basak_ilan import ALAN, DILLER, dur, duz, fiyat, kaydet, oku_json, secenekler, sha  # noqa: E402

PLAN = json.loads(Path(__file__).with_name("ceviri_guncelle.json").read_text(encoding="utf-8"))
for _i, _u in json.loads(Path(__file__).with_name("ceviri_guncelle_ust.json").read_text(encoding="utf-8")).items():
    PLAN["ilanlar"][_i]["ust"] = _u                        # {dil: title, tags, paragraf}: baslik ve etiketi de degisen 21 poster
POD = Path(__file__).resolve().parents[2] / "data" / "pod"
TABLO = {"poster": "pod78_ids.csv", "dijital": "dijital78_ids.csv"}
ONAY = {"yaz": "CEVIRI_CANLI", "geri": "CEVIRI_GERI"}
LINK = re.compile(r"https://www\.etsy\.com/listing/\d{10}(/[a-z0-9-]+)?")
UC = {"title", "description", "tags"}
ISTEK = 70          # bir ilan en kotu: on okuma 1 + 9 okuma + kutu 1 + durum 1 + 11 yazim + geri okuma 5 + son tekil okuma 11 + 11 yazimin 2'ser yeniden denemesi 22 = 61
BEKLE_SN = 5
UST_GRUP = ("poster_deneme", "poster_yeni")            # baslik + etiketi de degisen 21 poster
KORUNAN = {"PISCES_SCORPIO", "AQUARIUS_PISCES", "ARIES_PISCES"}      # bunlarda ve ayni burclu ciftlerde baslik + etiket DEGISMEZ (30 gunluk plan)


# ---------------------------------------------------------------- metin (Etsy'siz)
def burclar(cift):
    return tuple(x.capitalize() for x in cift.split("_"))


def link_blogu(dil, en, a, b, pdf=False):
    """Ingilizce metnin sonundaki MORE FOR blogu -> ayni adreslerle ceviri blogu. Adres uretilmez; beklenmeyen satirda DUR. pdf (poster): takvim etiketinde PDF oldugu yazar; Ingilizcesi yazimdan once PDF'siz, sonra PDF'li olabilir."""
    p = re.split(r"\nMORE FOR ([A-Z]+) & ([A-Z]+)\n", en)
    if len(p) != 4 or (p[1], p[2]) != (a.upper(), b.upper()):
        dur(f"Ingilizce metinde {a} & {b} link bolumu bir kez yok")
    s, ad = [x.strip() for x in p[3].strip().split("\n")], PLAN["burc"][dil]
    if len(s) != (8 if a == b else 12) or not all(LINK.fullmatch(u) for u in s[1::2]):
        dur("Ingilizce link bolumu beklenen bicimde degil")
    e, out = PLAN["etiket"][dil], []
    for k, u in zip(s[::2], s[1::2]):
        m = re.fullmatch(r"✦ (?:(" + "|".join(sorted({a, b})) + r") (Wall Poster|Printable)|(Printable Version|Wall Poster Version|2027 Couple Calendar)" + r"(?:(?<=Calendar) \(printable PDF\))?" * pdf + "):", k)
        if not m:
            dur(f"Ingilizce link satiri taninmadi: {k!r}")
        out += ["✦ " + (e[m[3] + " (printable PDF)" * (pdf and m[3] == "2027 Couple Calendar")] if m[3] else e[m[2]].format(X=ad[m[1]])), u]
    return "\n".join([e["baslik"].format(A=ad[a].upper(), B=ad[b].upper()), *out])


def diller(P):
    """Bu ilanda yazilan diller; "en" (ilanin kendi metni) yalniz plan satirinda varsa ve ilk sirada."""
    return ("en",) * ("en" in P["eski"]) + tuple(DILLER)


def kutular(P, soru):
    """Siparis kutulari (Etsy yaniti) -> {"eski" | "yeni": gonderilecek bicim}. Yalniz yonerge degisir; beklenmeyen ad, tur, sinir ya da yonergede DUR. Dijitalde None (kutulari guncel)."""
    if P["aile"] != "poster":
        return None
    q, (a, b), k = soru_govde((soru or {}).get("personalization_questions") or []), burclar(P["cift"]), PLAN["kutu"]
    ad = [f"Name Under {a} (Left)", f"Name Under {a} (Right)"] if a == b else [f"Name Under {a}", f"Name Under {b}"]
    if [(x["question_text"], x["question_type"], x["required"], x.get("max_allowed_characters")) for x in q] != [(x, "text_input", True, 11) for x in ad] + [("Your message", "text_input", True, 35)]:
        dur("siparis kutulari beklenen ad ve sinirlarda degil")
    hal_ = {h: [dict(x, instructions=k[n][h].format(X=c)) for x, n, c in zip(q, ("isim", "isim", "mesaj"), (a, b, ""))] for h in ("eski", "yeni")}
    if q not in hal_.values():
        dur("siparis kutusunun yonergesi elle degismis")
    return dict(hal_, simdi=q)


def yeni_metin(aile, dil, metin, en, cift):
    """aile: plandaki duzeltme listesi (poster | poster_ust | dijital). Eski metin -> yeni: plandaki her cumle tam 1 kez bulunur ve degisir, ceviride sona link blogu gelir. Metnin gerisi harfi harfine ayni."""
    a, b = burclar(cift)
    ad = {a: a, b: b} if dil == "en" else PLAN["burc"][dil]
    if dil != "en" and "http" in metin:
        dur(f"{dil} cevirisinde zaten link var")
    for x in PLAN["duzeltme"][aile].get(dil, []):
        if cift in x.get("cift", {}):                      # metni otekilerden farkli olan tek cift
            x = x["cift"][cift]
        e, y = (x[k + ("_ayni" if a == b and k + "_ayni" in x else "")].format(A=ad[a], B=ad[b], a=a, b=b) for k in ("eski", "yeni"))      # {a} {b}: kutuya yazilacak Ingilizce burc adi
        if metin.count(e) != 1:
            dur(f"{dil} cevirisinde {x['no']}. duzeltmenin cumlesi {metin.count(e)} kez geciyor (1 olmali)")
        metin = metin.replace(e, y)
    return metin if dil == "en" else metin.rstrip() + "\n\n" + link_blogu(dil, duz(en), a, b, aile.startswith("poster"))


def yeni_hal(P, dil, t, en):
    """{title, description, tags} -> yazilacak hali. 21 posterde (P["ust"]) baslik, etiketler ve ilk paragraf plandan gelir; otekilerde baslik ve etiketler aynen kalir."""
    u, m = P.get("ust", {}).get(dil), t["description"]
    if not u:
        return dict(t, description=yeni_metin(P["aile"], dil, m, en, P["cift"]))
    if "\n" not in m:
        dur(f"{dil} metninin ilk paragrafi ayrilamadi")
    return dict(title=u["title"], tags=list(u["tags"]), description=yeni_metin(P["aile"] + "_ust", dil, u["paragraf"] + m[m.index("\n"):], en, P["cift"]))


def ozet(t):
    return sha(duz(t).encode())


def imza(P, t):
    """Plandaki "eski" / "yeni" ozeti: 21 posterde baslik + etiketler + aciklama birlikte, otekilerde yalniz aciklama."""
    if "ust" not in P:
        return ozet(t["description"])
    return sha(json.dumps([duz(t["title"]), [duz(x) for x in t["tags"]], duz(t["description"])], ensure_ascii=False).encode())


def beyan(aile):
    return E.artwork_kabul_cercevesiz() if aile == "poster" else E.artwork_kabul()


def grup(ad, ilan=""):
    """[(ilan no, plan satiri)]; numara depodaki ilan tablosunda ayni ciftin olmali."""
    t = {a: {r["listing_id"]: r["cift"] for r in csv.DictReader((POD / d).open(encoding="utf-8"))} for a, d in TABLO.items()}
    idler = PLAN["gruplar"].get(ad) or dur(f"planda {ad!r} grubu yok")
    out = [(i, PLAN["ilanlar"][i]) for i in idler if ilan in ("", i)]
    if len(set(idler)) != len(idler):
        dur("grupta ayni ilan iki kez")
    for i, p in out:
        if t[p["aile"]].get(i) != p["cift"] or any(set(p[k]) != {"en", *DILLER} for k in ("eski", "yeni", *(("ust",) if "ust" in p else ()))):
            dur(f"plan satiri bozuk: {i}")
        if ("ust" in p) != any(i in PLAN["gruplar"][g] for g in UST_GRUP) or "ust" in p and (p["aile"] != "poster" or p["cift"] in KORUNAN or len(set(burclar(p["cift"]))) == 1):
            dur(f"{i}: baslik ve etiketi degisecek ilanlar listesi grupla tutmuyor")
    return out or dur(f"{ilan} bu grupta degil")


# ---------------------------------------------------------------- istemci, okuma
class Istemci(E.Etsy):
    """Yazma izin listesi: yalniz onceden verilen (yol, govde) ile tek ceviri PUT'u, ilanin description (21 posterde title + description + tags) PATCH'i ya da siparis kutulari POST'u."""
    beklenen = None

    def _izin(self, yontem, yol, veri=None):
        y = str(yontem).upper()
        uc = {"PUT": (r"/shops/\d+/listings/\d+/translations/[a-z]{2}", [UC]), "PATCH": (r"/shops/\d+/listings/\d+", [{"description"}, UC]),
              "POST": (r"/shops/\d+/listings/\d+/personalization" + re.escape(SORU_EK), [{"personalization_questions"}])}.get(y)
        if y != "GET" and not (uc and re.fullmatch(uc[0], yol) and self.beklenen == (yol, veri) and set(veri) in uc[1] and (y != "PATCH" or (set(veri) == UC) == ("ust" in PLAN["ilanlar"].get(yol.rsplit("/", 1)[1], {})))):
            raise SystemExit(f"YASAK yazma: {yontem} {yol}")

    def _call(self, method, path, params=None, data=None, ok404=False, json_body=None, tek=False):
        self._izin(method, path, data if data is not None else json_body)
        return super()._call(method, path, params=params, data=data, ok404=ok404, json_body=json_body, tek=tek)

    def post_file(self, path, files, data=None, tekrar=3):
        raise SystemExit(f"YASAK yazma: POST {path}")


def ceviri_al(j):
    return {k: html.unescape(str((j or {}).get(k) or "")) for k in ("title", "description")} | {"tags": [html.unescape(x) for x in (j or {}).get("tags") or []]}


def oku(api, shop, lid, envanter=True):
    """Ilanin Etsy bicimindeki kaydi (yalniz GET; api: Hazir). ceviri: yazilacak alanlar, kod cozulmus. envanter=False: yazimdan sonra (bu arac envantere yazmaz; 1 istek az)."""
    L = api.get(f"/listings/{lid}", params={"includes": "images"})
    if str(L.get("listing_id")) != lid:
        dur(f"{lid} okunamadi")
    t = {d: api.get(f"/shops/{shop}/listings/{lid}/translations/{d}", ok404=True) for d in DILLER}
    return dict(ilan={k: v for k, v in L.items() if k != "user"}, envanter=api.get(f"/listings/{lid}/inventory") if envanter else None, soru=api.get(f"/listings/{lid}/personalization", ok404=True) or {},
                ceviri={d: ceviri_al(j) for d, j in t.items()})


def metni(C, d):
    """Ilanin d dilindeki baslik + aciklama + etiketleri; "en" = ilanin kendisi."""
    return ceviri_al(C["ilan"]) if d == "en" else C["ceviri"][d]


def hal(C, durum, yazi, metin):
    """Ilan kapisinin bekledigi bicim. Gorselin yazisi, gorseli yukleyen aracin durum kaydindaki dosya ozetinden bulunur (kayit yoksa kapi DUR verir)."""
    L, bizim = C["ilan"], durum.get("bizim") or {}
    s = secenekler(C["envanter"]) if L.get("listing_type") == "physical" else [(None, None, "", fiyat(L["price"]))]
    y = {i: yazi[o] for i, o in bizim.items() if o in yazi}
    L = dict(L, **metin["en"]) if "en" in metin else L
    return K.hal(dict(L, personalization=C["soru"], translations={d: metin[d] for d in DILLER}, _secenek=s), y)


def incele(lid, P, C, durum, yazi):
    """-> (kotu, {dil: yeni baslik + aciklama + etiketler}, {dil: "eski" | "yeni"}). Yeni metin CANLI eski metinden kurulur; ozeti incelenen metnin ozeti degilse kotu."""
    kotu, yeni, hangi, Q = [], {}, {}, None
    if C["ilan"].get("state") != "active":
        return [f"ilan yayinda degil: {C['ilan'].get('state')}"], yeni, hangi
    try:
        Q = kutular(P, C["soru"])
        hangi["kutu"] = "yeni" if not Q or Q["simdi"] == Q["yeni"] else "eski"
    except SystemExit as e:
        kotu.append(str(e))
    for d in diller(P):
        t = metni(C, d)
        o = imza(P, t)
        hangi[d] = "yeni" if o == P["yeni"][d] else "eski" if o == P["eski"][d] else None
        if not hangi[d] or not t["title"] or not t["tags"]:
            kotu.append(f"{d}: canli metin planin yazildigi metin degil" if not hangi[d] else f"{d}: baslik ya da etiket bos")
            continue
        try:
            yeni[d] = t if hangi[d] == "yeni" else yeni_hal(P, d, t, html.unescape(C["ilan"]["description"]))
        except SystemExit as e:
            kotu.append(str(e))
            continue
        if imza(P, yeni[d]) != P["yeni"][d]:
            kotu.append(f"{d}: kurulan metin incelenen metin degil")
    if kotu:
        return kotu, yeni, hangi
    try:
        metin_kapisi(lid, P, yeni)
        simdi = {d: metni(C, d) for d in diller(P)}
        yeni_c = dict(C, soru={"personalization_questions": Q["yeni"]}) if Q else C
        K.kapi(hal(yeni_c, durum, yazi, yeni), hal(C, durum, yazi, simdi))      # ilanda zaten olan baska hata raporlanir, bu yazimi durdurmaz
    except SystemExit as e:
        kotu.append(str(e))
    return kotu, yeni, hangi


def govde(P, t):
    """Ingilizce PATCH govdesi: 21 posterde baslik + aciklama + etiketler, otekilerde yalniz aciklama."""
    return {"title": t["title"], "description": t["description"], "tags": ",".join(t["tags"])} if "ust" in P else {"description": t["description"]}


def metin_kapisi(lid, P, metin):
    """Yasak soz, uzun tire, cizim beyani, 21 posterde Etsy'nin baslik ve etiket sinirlari: ILK yazimdan once hepsi denenir."""
    for d, x in metin.items():
        t = x["description"]
        yontem, yol, veri = "PATCH" if d == "en" else "PUT", f"/shops/1/listings/{lid}" + ("" if d == "en" else f"/translations/{d}"), govde(P, x)
        if E.metin_yasak_kapisi(yontem, yol, data=veri, mod="ENGEL") or re.search("[\u2013\u2014\u2015]", " ".join(veri.values())):
            dur(f"{d} metninde yasak ifade ya da uzun tire")
        if "ust" in P and (not 0 < len(x["title"]) <= 140 or len({g.lower() for g in x["tags"]}) != 13 or len(x["tags"]) != 13 or any(not 0 < len(g) <= 20 or re.search(r"[^\w \-']", g) for g in x["tags"])):
            dur(f"{d}: baslik 140 karakteri asiyor ya da etiketler 13 adet, tekrarsiz, 20 karakter sinirinda degil")
        with beyan(P["aile"]):
            E.ai_beyan_kapisi(yontem, yol, veri)


def grup_oku(api, shop, G):
    """Grup toplu okunur (100 ilana 2 istek)."""
    hz = TO.toplu(api, [i for i, _ in G])
    return {i: oku(hz[i], shop, i) for i, _ in G}


def prova(api, shop, G, a, yazi):
    """Butun grubu inceler; toplu okumada tutmayan ilan kendi uclarindan bir kez daha okunur, son soz onun. -> (kotu ilanlar, butun parcalari zaten yeni, oteki alanlari da yedekteki gibi olan ilanlar)"""
    K_, kotu, ozet_ = grup_oku(api, shop, G), {}, {}
    for i, P in G:
        d = oku_json(Path(a.durum, P["aile"], i + ".json"))
        k, _, h = incele(i, P, K_[i], d, yazi)
        if k:
            K_[i] = oku(TO.tekil(api), shop, i)
            k, _, h = incele(i, P, K_[i], d, yazi)
        kaydet(Path(a.out, "ONCE", i + ".json"), K_[i])
        ozet_[i] = dict(cift=P["cift"], aile=P["aile"], sonuc="FAIL" if k else "PASS", kotu=k, yazilacak=[x for x in (*diller(P), "kutu") if h.get(x) == "eski"])
        if k:
            kotu[i] = k
            E.log(f"::error::{P['cift']} {i}: {' | '.join(k)[:600]}")
    n = sum(len(x["yazilacak"]) for x in ozet_.values())
    kaydet(Path(a.out, "PROVA.json"), dict(ilanlar=ozet_, yazilacak_ceviri=n, kota=api.remaining))
    E.log(f"PROVA: {len(G) - len(kotu)}/{len(G)} ilan PASS | yazilacak metin {n} | kota {api.remaining}")
    bitti = set()
    for i, P in G:                                         # kontrol modunun olcusu; yedegi eksik ya da farki olan ilan yaz'da bastan okunur ve durdurur
        y = oku_json(Path(a.yedek, i + ".json"))
        if ozet_[i]["sonuc"] == "PASS" and not ozet_[i]["yazilacak"] and y.get("_alan") and all(y.get(d) and imza(P, y[d]) == P["eski"][d] for d in diller(P)) and not farklar(K_[i], P, "yeni", y) + alan_farki(K_[i]["ilan"], y["_alan"]):
            bitti.add(i)
    return kotu, bitti


# ---------------------------------------------------------------- yazim
def yedek_kaydet(yol, uzak, veri):
    """Eski metin Drive'a yazilamazsa Etsy'ye yazilmaz."""
    kaydet(yol, veri)
    if uzak and not any(subprocess.run(["rclone", "copyto", str(yol), f"{uzak}/{Path(yol).name}"]).returncode == 0 for _ in range(3)):
        dur("eski metnin yedegi Drive'a kaydedilemedi; bu ilana yazilmadi")


def en_yaz(api, shop, lid, P, once, metin):
    """Ilanin Ingilizce metni. updateListing taslagi yayina alir: durum ve metin PATCH'ten hemen once yeniden okunur."""
    L = api.get(f"/listings/{lid}")
    if L.get("state") != "active":
        raise SystemExit("DUR: ilan yayinda degil; hicbir metin yazilmadi")
    if ceviri_al(L) != once:
        dur("Ingilizce metin az once degisti; bu ilana yazilmadi")
    yol = f"/shops/{shop}/listings/{lid}"                  # duz bicim: yayin kilidi tarayicisi (u2_env_koruma) bu yazimi gorur
    v = govde(P, metin)
    api.beklenen = (yol, v)
    try:
        with beyan(P["aile"]):
            api.patch(yol, v)
    finally:
        api.beklenen = None


def kutu_yaz(api, shop, lid, govde):
    """Kutularin yonergesi; adlar ve sinirlar kutular() icinde dogrulandi. updateListing degildir, durumu degistirmez."""
    yol, v = f"/shops/{shop}/listings/{lid}/personalization{SORU_EK}", {"personalization_questions": govde}
    api.beklenen = (yol, v)
    try:
        api.post_json(yol, v)
    finally:
        api.beklenen = None


def ilan_yaz(api, shop, lid, P, a, geri):
    """Tek ilan. Her dil kendi ucundan okunur; HEPSI tutmadan ve yedek kaydedilmeden hicbir dile yazilmaz. -> yazilan metin + kutu sayisi"""
    if (L := api.get(f"/listings/{lid}")).get("state") != "active":
        dur(f"ilan yayinda degil: {L.get('state')}")
    yol, y = Path(a.yedek, lid + ".json"), oku_json(Path(a.yedek, lid + ".json"))
    canli = {d: ceviri_al(L if d == "en" else api.get(f"/shops/{shop}/listings/{lid}/translations/{d}")) for d in diller(P)}
    try:
        Q = kutular(P, api.get(f"/listings/{lid}/personalization")) if P["aile"] == "poster" else None
    except SystemExit as e:
        if not geri or not str(e).startswith("DUR: siparis"):
            raise
        Q = None                                           # geri: taninmayan kutuya dokunulmaz ama metinler geri alinir; geri_oku "siparis_kutulari" farkiyla bildirir
    isler = {}
    for d, t in canli.items():
        o = imza(P, t)
        bizim = o == P["yeni"][d] or geri and o == (y.get("_canli") or {}).get(d)      # _canli: bizim yazdigimiz ama Etsy'nin degistirip gosterdigi metin (geri_oku kaydeder)
        if not (bizim or o == P["eski"][d]) or not t["title"] or not t["tags"]:
            dur(f"{d} metni elle degismis ya da eksik; bu ilana yazilmadi")
        if bizim and (not y.get(d) or imza(P, y[d]) != P["eski"][d]):      # yazilmis dilin eski metni kayitta yoksa: geri donus yok, eksik yedek de Drive'dakini ezerdi
            dur(f"{d} metninin yedegi yok ya da bozuk; bu ilana yazilmadi")
        if geri and bizim:
            isler[d] = y[d] if "ust" in P else dict(t, description=y[d]["description"])
        elif not geri and o == P["eski"][d]:
            isler[d] = yeni_hal(P, d, t, html.unescape(L["description"]))
            y[d] = t
        if d in isler and imza(P, isler[d]) != P["eski" if geri else "yeni"][d]:
            dur(f"{d}: yazilacak metin plandaki metin degil; bu ilana yazilmadi")
    metin_kapisi(lid, P, isler)
    kutu = 0
    if not geri and set(isler) == set(diller(P)):          # ilk yazim: oteki alanlarin yazimdan onceki hali; yeniden kosu ve kontrol de buna bakar
        y["_alan"] = alanlar(L)
    if not geri and isler:
        yedek_kaydet(yol, a.yedek_uzak, y)
    if "en" in isler:
        en_yaz(api, shop, lid, P, canli["en"], isler["en"])
    if Q and Q["simdi"] != Q["eski" if geri else "yeni"]:
        kutu_yaz(api, shop, lid, Q["eski" if geri else "yeni"])
        kutu = 1
    for d, metin in isler.items():
        if d == "en":
            continue
        u, v = f"/shops/{shop}/listings/{lid}/translations/{d}", {"title": metin["title"], "description": metin["description"], "tags": ",".join(metin["tags"])}
        if d == "ru" and P["aile"] == "poster":            # RU kapisi: metin plandaki (incelenen) metinle birebir, ustte dogrulandi
            E.RU_POSTER_IZIN[lid] = E.ozet(metin["description"])
        api.beklenen = (u, v)
        try:
            with beyan(P["aile"]):
                api.put(u, v)
        finally:
            api.beklenen = None
    geri_oku(api, shop, lid, P, a, {**canli, **isler}, alanlar(L) if geri else y.get("_alan") or alanlar(L), "eski" if geri else "yeni", {} if geri else dict(y=y, dil=list(isler)))
    return len(isler) + kutu


def farklar(C, P, hedef, once):
    """[] = tamam: durum, siparis kutulari, butun dillerde aciklama; baslik + etiketler 21 posterde hedefteki, otekilerde (biliniyorsa) onceki gibi."""
    k = [] if C["ilan"].get("state") == "active" else ["durum"]
    try:
        Q = kutular(P, C["soru"])
        k += ["siparis_kutulari"] if Q and Q["simdi"] != Q[hedef] else []
    except SystemExit:
        k += ["siparis_kutulari"]
    for d in diller(P):
        t, u = metni(C, d), P["ust"][d] if "ust" in P and hedef == "yeni" else once.get(d)
        f = [f"{x}_{d}" for x in ("title", "tags") if u and [duz(q) for q in ([t[x]] if x == "title" else t[x])] != [duz(q) for q in ([u[x]] if x == "title" else u[x])]]
        k += f + ([f"aciklama_{d}"] if imza(P, t) != P[hedef][d] and not ("ust" in P and f) else [])       # 21 posterde ozet uc alani birden tasir: fark baslik / etikette ise aciklama ayrica yazilmaz
    return k


def alanlar(L):
    """Bu aracin hic yazmadigi ilan alanlari (hazirlik suresi, kargo, fiyat, bolum...)."""
    return {x: L.get(x) for x in ALAN if x not in ("state", "description", "title", "tags")}


def alan_farki(L, once):
    return [f"alan_{x}" for x, v in alanlar(L).items() if x in once and once[x] != v]


def geri_oku(api, shop, lid, P, a, once, alan, hedef, yazilan, tur=6):
    """Canli hal hedefe gelene kadar okunur; son deneme her parcayi kendi ucundan okur. Son hal = yeni yedek."""
    for i in range(tur):
        C = oku(TO.tekil(api) if i == tur - 1 else TO.tek(api, lid), shop, lid, envanter=False)
        k = farklar(C, P, hedef, once) + alan_farki(C["ilan"], alan)
        if not k:
            break
        if i < tur - 1:
            time.sleep(BEKLE_SN)
    kaydet(Path(a.out, "SONRA", lid + ".json"), C)
    if k:
        if yazilan.get("dil") and C["ilan"].get("state") == "active":      # geri modu bu hali tanisin; kayit olmazsa da asil hata bildirilir
            yazilan["y"]["_canli"] = {**(yazilan["y"].get("_canli") or {}), **{d: imza(P, metni(C, d)) for d in yazilan["dil"]}}
            try:
                yedek_kaydet(Path(a.yedek, lid + ".json"), a.yedek_uzak, yazilan["y"])
            except SystemExit as e:
                E.log(f"::warning::{e}")
        dur(f"geri okuma tutmadi: {k}; metin geri moduyla eski haline doner" + ("; alan_ ile baslayan farki arac GERI ALMAZ: baska gruba gecilmez, Serdar'a yazilir" if any(x.startswith("alan_") for x in k) else ""))


def yaz(api, shop, G, a, geri, bitti=frozenset()):
    """bitti: bu kosunun provasinda bitmis ve farksiz okunan ilanlar; bir daha okunmaz (ilan basina 12 istek az)."""
    rapor, rc = {}, 0
    for i, P in G:
        ad = f"{P['cift']} {i}"
        if i in bitti:
            rapor[ad] = "ZATEN TAMAM"
            continue
        if api.remaining is None:
            api.get(f"/listings/{i}")                      # kalan kota basligi
        api.kota_kapisi(ad)
        if int(api.remaining or 0) < ISTEK + E.KOTA_SINIRI:
            rapor[ad], rc = f"KOTA YETMEDI ({api.remaining}); yarim ilan yok, yeniden kosulunca buradan surer", 1
            break
        try:
            n = ilan_yaz(api, shop, i, P, a, geri)
        except BaseException as e:
            rapor[ad] = f"DURDU: {str(e)[:300]}"
            kaydet(Path(a.out, "RAPOR.json"), rapor)
            if not (geri and isinstance(e, SystemExit) and str(e).startswith("DUR") and not re.search("kota|KILIDI", str(e))):
                raise
            rc = 1                                         # geri: tek ilanin sorunu otekilerin geri donusunu durdurmaz
            E.log(f"::error::{ad}: {rapor[ad]}")
            continue
        rapor[ad] = f"PASS ({n} metin)" if n else "ZATEN TAMAM"
        kaydet(Path(a.out, "RAPOR.json"), rapor)
        E.log(f"  {len(rapor)}/{len(G)} {ad}: {rapor[ad]} | kota {api.remaining}")
    kaydet(Path(a.out, "RAPOR.json"), rapor)
    E.log(f"{'GERI' if geri else 'YAZ'}: {sum(not x.startswith(('KOTA', 'DURDU')) for x in rapor.values())}/{len(G)} tamam | kota {api.remaining}")
    return rc


def kontrol(api, shop, G, a):
    K_, kotu = grup_oku(api, shop, G), {}
    for i, P in G:
        once = oku_json(Path(a.yedek, i + ".json"))
        k = farklar(K_[i], P, a.hedef, once) + alan_farki(K_[i]["ilan"], once.get("_alan") or {})
        if k:
            K_[i] = oku(TO.tekil(api), shop, i)
            k = farklar(K_[i], P, a.hedef, once) + alan_farki(K_[i]["ilan"], once.get("_alan") or {})
        kaydet(Path(a.out, "SONRA", i + ".json"), K_[i])
        if k:
            kotu[f"{P['cift']} {i}"] = k
    kaydet(Path(a.out, "KONTROL.json"), dict(hedef=a.hedef, ilan=len(G), kotu=kotu, kota=api.remaining))
    E.log(f"KONTROL ({a.hedef}): {len(G) - len(kotu)}/{len(G)} PASS {json.dumps(kotu, ensure_ascii=False)[:1500] if kotu else ''} | kota {api.remaining}")
    return 1 if kotu else 0


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--mod", required=True, choices=("prova", "yaz", "geri", "kontrol"))
    ap.add_argument("--grup", required=True)
    ap.add_argument("--ilan", default="")
    ap.add_argument("--hedef", choices=("yeni", "eski"), default="yeni")
    ap.add_argument("--confirm", default="")
    ap.add_argument("--yedek", default="_work/YEDEK")
    ap.add_argument("--yedek-uzak", default="")
    ap.add_argument("--durum", default="_work/DURUM", help="gorselleri yukleyen araclarin durum kayitlari: <aile>/<ilan>.json")
    ap.add_argument("--out", default="_out")
    a = ap.parse_args(argv)
    if a.mod in ONAY and a.confirm != ONAY[a.mod]:
        dur(f"--confirm {ONAY[a.mod]} gerekli")
    if a.mod == "yaz" and not a.yedek_uzak:
        dur("--yedek-uzak gerekli: eski metin Drive'a yedeklenmeden yazilmaz")
    if a.mod == "yaz" and date.today().isoformat() < PLAN["bekle"].get(a.grup, ""):
        dur(f"{a.grup} grubu kapali, once yazilmaz (plandaki bekle: {PLAN['bekle'][a.grup]}; 3 Subat 2027 karari, 30 gunluk plan)")
    G, shop = grup(a.grup, a.ilan), os.environ["ETSY_SHOP_ID"]
    store = E.TokenStore(os.environ["TOKEN_FILE"], os.environ.get("ETSY_API_KEY", ""), os.environ.get("ETSY_SHARED_SECRET", ""))
    if store.needs_refresh():
        store.refresh()
    api = Istemci(store)
    if a.mod == "kontrol":
        return kontrol(api, shop, G, a)
    bitti = frozenset()
    if a.mod != "geri":
        kotu, bitti = prova(api, shop, G, a, K.yazilar())
        if kotu:
            dur(f"{len(kotu)} ilan tutmadi; hicbir ilana yazilmadi")
        if a.mod == "prova":
            return 0
    return yaz(api, shop, G, a, a.mod == "geri", bitti)


if __name__ == "__main__":
    sys.exit(main())
