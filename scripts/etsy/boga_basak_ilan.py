#!/usr/bin/env python3
"""TEK ILAN: yayindaki Boga-Basak cift posteri (4570226386). Serdar 23 Ara 2026 20:08 "ok": yeni 14 gorsel YALNIZ bu ilana, 24x30 ayni anda kalkar.
Baska ilana yazma yolu yoktur; yayin / taslak / fiyat degistirme yolu yoktur. Icerik boga_basak_ilan.json'dadir.

  --mod yedek   : SALT OKUMA. Ilanin tamami: alanlar, secenek ve fiyatlar, kisisellestirme, ozellikler, ceviriler, renk bagi + gorsel ve film DOSYALARI.
  --mod yaz     : --confirm BOGA_BASAK_CANLI (is akisinda serdar-yayin onayi). Canli hal planda sabitlenen yedekle ayniysa: 24x30 kalkar, gorseller sirayla
                  degisir, fazlasi silinir, renk bagi kurulur; aciklamada yalniz plandaki cumle (Serdar 20:26 "ok"), 9 ceviride yalniz 14 -> 13 (20:30
                  "ok") degisir; sonra her alan geri okunur.
                  Yarida kalirsa yeniden kosulur: biten adim yeniden yazilmaz.
  --mod geri    : --confirm BOGA_BASAK_GERI (serdar-yayin onayi). Ayni adimlarla yedekteki secenek, gorsel, alt metin, renk bagi ve metin geri konur.
  Filme bu betik yazmaz: boga_basak_film.py (ayri kosu, ayri onay).
  --mod kontrol : SALT OKUMA. Canli hal hedefle karsilastirilir (--hedef yeni | eski).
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

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import etsy_common as E  # noqa: E402
import toplu_okuma as TO  # noqa: E402

PLANLAR = ("boga_basak_ilan.json", "boga_basak_ilan_2.json", "boga_basak_ilan_3.json")      # 1: 14 yeni gorsel + 13 boy (24 Ara 10:35 yazildi); 2: cerceve cumlesi, ceviri boy cumlesi, 2. gorsel (24 Ara 15:05 yazildi); 3: teslim + A4 notu, ornek isimli 10-14 (film degistikten sonra)
PLAN_AD = os.environ.get("BB_PLAN") or PLANLAR[0]
if PLAN_AD not in PLANLAR:
    raise SystemExit(f"DUR: bilinmeyen plan {PLAN_AD!r}")
PLAN = json.loads(Path(__file__).with_name(PLAN_AD).read_text(encoding="utf-8"))
LID = "4570226386"
ONAY = {"yaz": "BOGA_BASAK_CANLI", "geri": "BOGA_BASAK_GERI"}
P_BOY, P_RENK = 513, 200
DILLER = ("de", "fr", "es", "it", "nl", "sv", "pl", "ja", "ru")
ALAN = ("state", "title", "description", "tags", "materials", "shop_section_id", "taxonomy_id", "shipping_profile_id", "return_policy_id", "who_made", "when_made",
        "is_supply", "should_auto_renew", "is_customizable", "is_personalizable", "listing_type", "processing_min", "processing_max", "language", "price",
        "production_partners")
CDN = re.compile(r"https://[a-z0-9.-]+\.etsystatic\.com/")
CELISKI = re.compile(r"24\s*[x×х]\s*30|(?<![\d.,x×х])(?<![x×х] )14(?![\d.,]*\d)(?!\s*[x×х]\s*\d)", re.I)      # "24 x 30" ya da olcu olmayan "14" (14 sizes, 14 Größen)
ISTEK = 260          # en kotu durum: 14 gorsel x (yazim + en cok 7 okuma) + silme + 12 metin / secenek yazimi + okumalari + tam okumalar (16 istek)
BEKLE_SN = 5


def dur(m):
    raise SystemExit("DUR: " + m)


def duz(t):
    return re.sub(r"[ \t]+\n", "\n", html.unescape(str(t or "")).replace("\r\n", "\n")).strip()


def sha(b):
    return hashlib.sha256(b).hexdigest()


def kaydet(yol, veri):
    Path(yol).parent.mkdir(parents=True, exist_ok=True)
    Path(yol).write_text(json.dumps(veri, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


def oku_json(yol):
    return json.loads(Path(yol).read_text(encoding="utf-8")) if Path(yol).is_file() else {}


class Istemci(E.Etsy):
    """Yazma izin listesi: YALNIZ bu ilan; envanter, metin ve silme yalniz onceden verilen icerik / numara ile."""
    yaz_izni = False
    envanter_govde = None
    metin_govde = None
    ceviri_govde = None       # (yol, govde)
    silinebilir = frozenset()

    def _izin(self, yontem, yol, veri=None):
        m = str(yontem).upper()
        if m == "GET":
            return
        k = rf"/shops/\d+/listings/{LID}"
        s = re.fullmatch(k + r"/images/(\d+)", yol)
        ok = self.yaz_izni and (
            (m == "POST" and re.fullmatch(k + r"/(images|variation-images)", yol))
            or (m == "PUT" and yol == f"/listings/{LID}/inventory" and self.envanter_govde is not None and veri == self.envanter_govde)
            or (m == "DELETE" and s and int(s[1]) in self.silinebilir)
            or (m == "PATCH" and re.fullmatch(k, yol) and self.metin_govde is not None and veri == self.metin_govde)
            or (m == "PUT" and re.fullmatch(k + r"/translations/[a-z]{2}", yol) and self.ceviri_govde == (yol, veri)))
        if not ok:
            raise SystemExit(f"YASAK yazma: {m} {yol}")

    def _call(self, method, path, params=None, data=None, ok404=False, json_body=None, tek=False):
        self._izin(method, path, data if data is not None else json_body)
        return super()._call(method, path, params=params, data=data, ok404=ok404, json_body=json_body, tek=tek)

    def post_file(self, path, files, data=None, tekrar=3):
        self._izin("POST", path)
        return super().post_file(path, files, data=data, tekrar=tekrar)


# ---------------------------------------------------------------- okuma
def fiyat(p):
    return round(float(p["amount"]) / float(p["divisor"]), 2) if isinstance(p, dict) else round(float(p), 2)


def secenekler(inv):
    """envanter -> sirali [[boy, renk, sku, fiyat, adet, acik, hazirlik]]; beklenmeyen bicimde DUR."""
    out = []
    for p in inv.get("products") or []:
        if p.get("is_deleted"):
            continue
        v = {int(x["property_id"]): x for x in p.get("property_values") or []}
        o = [x for x in p.get("offerings") or [] if not x.get("is_deleted")]
        if set(v) != {P_BOY, P_RENK} or len(o) != 1 or any(len(x.get("values") or []) != 1 or x.get("scale_id") for x in v.values()):
            dur("envanter bicimi beklenen degil (Size + Primary color, tek teklif)")
        out.append([duz(v[P_BOY]["values"][0]), duz(v[P_RENK]["values"][0]), str(p.get("sku") or ""), fiyat(o[0]["price"]), o[0].get("quantity"),
                    bool(o[0].get("is_enabled")), o[0].get("readiness_state_id")])
    if not out or len({(x[0], x[1]) for x in out}) != len(out):
        dur("envanter bos ya da ayni secenek iki kez")
    return out


def ozellik_alanlari(inv):
    return {a: sorted(inv.get(a) or []) for a in ("price_on_property", "quantity_on_property", "sku_on_property", "readiness_state_on_property")}


def film_listesi(api):
    return [dict(id=int(v.get("video_id") or 0), adres=v.get("video_url"), en=v.get("width"), boy=v.get("height"), durum=v.get("video_state")) for v in
            (api.get(f"/listings/{LID}/videos", ok404=True) or {}).get("results") or []]


def sirali(R):
    return sorted(R or [], key=lambda x: int(x.get("rank") or 99))


def canli_oku(api, shop):
    """Ilanin tum hali (yalniz GET). api duz istemciyse ilan, film, kutular ve 9 ceviri tek istekte okunur (toplu_okuma.tek)."""
    api = api if isinstance(api, TO.Hazir) else TO.tek(api, LID)
    L = api.get(f"/listings/{LID}", params={"includes": "images"})
    inv = api.get(f"/listings/{LID}/inventory")
    R, G = sirali(L.get("images")), sirali((api.get(f"/listings/{LID}/images") or {}).get("results"))
    if [(x.get("listing_image_id"), duz(x.get("alt_text"))) for x in R] != [(x.get("listing_image_id"), duz(x.get("alt_text"))) for x in G]:
        dur("gorsel listesi iki okumada farkli; biraz sonra yeniden kosulmali")
    renk = {int(x["value_ids"][0]): duz(x["values"][0]) for p in inv.get("products") or [] for x in p.get("property_values") or [] if int(x["property_id"]) == P_RENK}
    bag = {renk.get(int(x["value_id"]), str(x["value_id"])): int(x["image_id"]) for x in
           (api.get(f"/shops/{shop}/listings/{LID}/variation-images", ok404=True) or {}).get("results") or []}
    ceviri = {}
    for d in DILLER:
        t = api.get(f"/shops/{shop}/listings/{LID}/translations/{d}", ok404=True)
        if t and (t.get("title") or t.get("description")):
            ceviri[d] = dict(title=duz(t.get("title")), description=duz(t.get("description")), tags=[duz(x) for x in t.get("tags") or []])
    oz = (api.get(f"/shops/{shop}/listings/{LID}/properties") or {}).get("results") or []
    alan = {a: L.get(a) for a in ALAN}
    alan.update(title=duz(L.get("title")), description=duz(L.get("description")), tags=[duz(x) for x in L.get("tags") or []], materials=[duz(x) for x in L.get("materials") or []],
                price=fiyat(L["price"]), production_partners=sorted(int(p["production_partner_id"]) for p in L.get("production_partners") or []))
    return dict(listing_id=str(L.get("listing_id")), alan=alan, ceviri=ceviri,
                soru=(api.get(f"/listings/{LID}/personalization", ok404=True) or {}).get("personalization_questions") or [],
                ozellik=sorted([int(p["property_id"]), sorted(map(int, p.get("value_ids") or []))] for p in oz if int(p["property_id"]) not in (P_BOY, P_RENK)),
                secenek=secenekler(inv), envanter_alan=ozellik_alanlari(inv), renk_kimlik={v: k for k, v in renk.items()}, bag=bag,
                gorsel=[dict(sira=int(x["rank"]), id=int(x["listing_image_id"]), alt=duz(x.get("alt_text")), adres=x.get("url_fullxfull"), en=x.get("full_width"),
                             boy=x.get("full_height")) for x in R],
                film=film_listesi(api),
                ham=dict(ilan={k: v for k, v in L.items() if k != "user"}, envanter=inv, ozellik=oz))


def ilan_mi(C):
    """Bu gercekten planin ilani mi: numara + iki isim kutusu (basliktan burc tahmin edilmez)."""
    kutu = [html.unescape(str(q.get("question_text"))) for q in C["soru"]]
    if C["listing_id"] != LID or kutu[:2] != PLAN.get("kutular", ["Name Under Taurus", "Name Under Virgo"]) or C["alan"]["listing_type"] != "physical":
        dur(f"ilan beklenen degil: {C['listing_id']} {kutu} {C['alan']['listing_type']}")


def sabit(C, metinsiz=False):
    """Bu isin degistirmedigi her sey; metinsiz=True: aciklama metinleri haric. Film ve gorsel ayri denetlenir (film_hali, galeri_denetle)."""
    s = dict(alan=dict(C["alan"]), ceviri={d: dict(t) for d, t in C["ceviri"].items()}, soru=C["soru"], ozellik=C["ozellik"], envanter_alan=C["envanter_alan"])
    if metinsiz:
        for x in (s["alan"], *s["ceviri"].values()):
            x.pop("description")
    return json.loads(json.dumps(s))


# ---------------------------------------------------------------- hedef
def celiskiler(aciklama, ceviri):
    m = {"en": aciklama, **{d: t["description"] for d, t in ceviri.items()}}
    return {d: sorted({x.group(0) for x in CELISKI.finditer(t)}) for d, t in m.items() if CELISKI.search(t)}


def ham_aciklama(Y):
    """Yedekteki aciklama harfi harfine (bosluk ve satir sonlari dahil)."""
    return html.unescape(Y["ham"]["ilan"]["description"])


def yeni_metin(Y):
    """Yedekteki aciklamada yalniz plandaki cumleyi degistirir; metnin gerisi harfi harfine ayni kalir."""
    return degistir(ham_aciklama(Y), PLAN["metin"], "en")


def ham_baslik(Y):
    return html.unescape(Y["ham"]["ilan"]["title"])


def basliklar(Y, yeni):
    """{"en": baslik, dil: baslik}: yedekteki basliklar; yeni=True: plandaki baslik degisikligiyle (12 Yengecli poster: fazla "Cancer"). Planda baslik yoksa yedekle ayni."""
    b, c = PLAN.get("baslik") or [], PLAN.get("baslik_ceviri") or {}
    if set(c) - set(PLAN.get("metin_ceviri") or {}):
        dur("planda aciklamasi olmayan dilde baslik degisikligi var")
    return {"en": degistir(ham_baslik(Y), b if yeni else [], "en", "basliginda"), **{x: degistir(t["title"], c.get(x, []) if yeni else [], x, "basliginda") for x, t in Y["ceviri"].items()}}


def degistir(t, ciftler, dil, nerede="aciklamasinda"):
    for eski, yeni in ciftler:
        if t.count(eski) != 1:
            dur(f"{dil} {nerede} {eski!r} {t.count(eski)} kez geciyor (1 olmali)")
        t = t.replace(eski, yeni)
    return t


def yeni_ceviri(Y):
    """dil -> yeni aciklama: yalniz plandaki sayi degisir (14 -> 13)."""
    c = PLAN.get("metin_ceviri") or {}
    if set(c) - set(Y["ceviri"]):
        dur(f"yedekte olmayan ceviri: {sorted(set(c) - set(Y['ceviri']))}")
    return {x: degistir(Y["ceviri"][x]["description"], v, x) for x, v in c.items()}


def dosya_dogrula(yol, ozet, ne):
    if not yol.is_file() or sha(yol.read_bytes()) != ozet:
        dur(f"{ne}: {yol.name}")
    return yol


def film_yedegi(Y, klasor):
    """Yedekteki tek film; numarasi planda sabitlenenden farkliysa ya da dosyasi bozuksa DUR (yedegi olmayan film silinmez)."""
    if [v["id"] for v in Y["film"]] != [PLAN["film"]["eski_id"]]:
        dur("yedekteki film plandaki film degil (film adimi, eski filmin yedegini tasiyan planla kosulur; eski_id yeni filme CEVRILMEZ, yoksa yeni film silinir)")
    v = Y["film"][0]
    return dict(yol=dosya_dogrula(Path(klasor, v["dosya"]), v["sha256"], "yedek filmi yok ya da bozuk"), sha=v["sha256"], id=v["id"])


def yeni_secenek(Y):
    """Yedekteki secenekler -> hedef: plandaki boy kalkar; plan "secenek_donusum" tasiyorsa (eski 5 renkli ilanlar) boy adlari ve renkler de cevrilir, fiyat ayni kalir."""
    s = [x for x in Y["secenek"] if x[0] != PLAN["kaldir_boy"]]
    d = PLAN.get("secenek_donusum")
    if not d:
        return s
    boy, renk = list(dict.fromkeys(x[0] for x in s)), sorted({x[1] for x in s})
    if set(boy) != set(d["boy"]) or renk != sorted(d["eski_renk"]) or len(s) != len(boy) * len(renk):
        dur(f"yedekteki eski secenekler beklenen degil: {boy} x {renk}")
    tek = {b: {json.dumps(x[2:]) for x in s if x[0] == b} for b in boy}
    if any(len(v) != 1 for v in tek.values()) or any(json.loads(v)[3] is not True for t in tek.values() for v in t):
        dur("bir boyun fiyati, adedi, sku ya da acikligi renkten renge degisiyor; elle bakilmali")
    ters = {yeni: eski for eski, yeni in d["boy"].items()}
    yeni = [[b, r, *json.loads(next(iter(tek[ters[b]])))] for b in PLAN["boylar"] for r in d["yeni_renk"]]
    return sorted(yeni, key=lambda x: d["yeni_renk"].index(x[1])) if renk_once(Y) else yeni


def hedef_yeni(Y, medya, klasor):
    hedef_eski(Y, klasor)                                # geri donus dosyalari eksikse ya da bozuksa hic yazilmaz
    yol = []
    for g in PLAN["gorseller"]:
        p = Path(medya, g["dosya"])
        if not p.is_file() or sha(p.read_bytes()) != g["sha256"]:
            dur(f"gorsel yok ya da onaylanandan farkli: {g['dosya']}")
        yol.append(dict(yol=p, sha=g["sha256"], alt=g["alt"]))
    s = yeni_secenek(Y)
    boy, renk = list(dict.fromkeys(x[0] for x in s)), list(dict.fromkeys(x[1] for x in s))
    eski_renk = len((PLAN.get("secenek_donusum") or {}).get("eski_renk") or renk)
    if len([x for x in Y["secenek"] if x[0] == PLAN["kaldir_boy"]]) != (eski_renk if PLAN["kaldir_boy"] else 0) or len(s) != 13 * 6 or boy != PLAN["boylar"] or sorted(renk) != sorted(g["renk"] for g in PLAN["gorseller"] if g.get("renk")):
        dur(f"yedekteki secenekler beklenen degil: {boy} x {renk}")
    return dict(ad="yeni", secenek=s, galeri=yol, renk={g["renk"]: i for i, g in enumerate(PLAN["gorseller"]) if g.get("renk")}, metin=yeni_metin(Y), ceviri=yeni_ceviri(Y), baslik=basliklar(Y, True))


def hedef_eski(Y, klasor):
    yol = []
    for g in Y["gorsel"]:
        p = Path(klasor, g["dosya"])
        if not p.is_file() or sha(p.read_bytes()) != g["sha256"]:
            dur(f"yedek gorseli yok ya da bozuk: {g['dosya']}")
        yol.append(dict(yol=p, sha=g["sha256"], alt=g["alt"]))
    sira = {g["id"]: i for i, g in enumerate(Y["gorsel"])}
    return dict(ad="eski", secenek=Y["secenek"], galeri=yol, renk={r: sira[i] for r, i in Y["bag"].items()},
                metin=ham_aciklama(Y), ceviri={x: Y["ceviri"][x]["description"] for x in PLAN.get("metin_ceviri") or {}}, baslik=basliklar(Y, False))


def renk_once(Y):
    """Yedekteki ilanda once renk, sonra boy mu soruluyor (17 eski renkli ilan). Yazarken ilanin kendi sirasi korunur: Etsy'nin sira degisikligine davranisi olculmedi."""
    s = {tuple(int(x["property_id"]) for x in p["property_values"]) for p in Y["ham"]["envanter"]["products"] if not p.get("is_deleted")}
    if s not in ({(P_BOY, P_RENK)}, {(P_RENK, P_BOY)}):
        dur(f"yedekte secenek sirasi karisik: {sorted(s)}")
    return s == {(P_RENK, P_BOY)}


def govde(Y, secenek):
    tersle = -1 if renk_once(Y) else 1
    a = {k: v for k, v in Y["envanter_alan"].items() if v or k != "readiness_state_on_property"}
    return dict(products=[dict(sku=k, property_values=[dict(property_id=P_BOY, property_name="Size", values=[b]), dict(property_id=P_RENK, property_name="Primary color", values=[r])][::tersle],
                               offerings=[dict(price=f, quantity=n, is_enabled=c, readiness_state_id=h)]) for b, r, k, f, n, c, h in secenek], **a)


def metinler(C):
    return {"en": C["alan"]["description"], **{d: t["description"] for d, t in C["ceviri"].items()}}


def film_hali(V, d):
    """Taninan ve yayindaki film(ler): 'eski' (plandaki numara), bu aracin kaydettigi filmin dosya ozeti ya da ikisi birlikteyken 'eski ve yeni' (film-ekle ile film-kaldir arasi); degilse None. Yalniz NUMARAYLA."""
    if not 1 <= len(V) <= 2 or any(v["durum"] != "active" for v in V):
        return None
    h = ["eski" if v["id"] == PLAN["film"]["eski_id"] else (d.get("bizim_film") or {}).get(str(v["id"])) for v in V]
    if len(V) == 1:
        return h[0]
    if not PLAN["film"].get("acik"):                      # iki film yalniz Serdar film adimini actiysa taninir (24 Ara); kapaliyken eski kapi aynen
        return None
    return "eski ve yeni" if sorted(x == "eski" for x in h) == [False, True] and PLAN["film"]["sha256"] in h else None


def baslik_koy(s, b):
    """sabit() sonucuna baslik yazar: karsilastirma hedefin basligiyla yapilir."""
    s["alan"]["title"] = duz(b["en"])
    for x, t in s["ceviri"].items():
        t["title"] = duz(b[x])
    return s


def farklar(C, Y, H, d):
    """Canli hal ile hedef arasindaki farklar ([] = tamam). Gorsel ve film kimligi DURUM kaydiyla dogrulanir."""
    k, m = [], {**metinler(Y), **H["ceviri"], "en": duz(H["metin"])}
    a, b = sabit(C, True), sabit(Y, True)
    b = baslik_koy(b, H["baslik"]) if H.get("baslik") else b
    k += [f"{x}.{y}" for x in ("alan", "ceviri") for y in sorted({*a[x], *b[x]}) if a[x].get(y) != b[x].get(y)] + [x for x in ("soru", "ozellik", "envanter_alan") if a[x] != b[x]]
    k += ["aciklama_" + d for d in sorted({*m, *metinler(C)}) if metinler(C).get(d) != m.get(d)]
    if C["secenek"] != H["secenek"]:
        k.append("secenek")
    if PLAN.get("secenek_donusum") and renk_once(C) != renk_once(Y):      # yalniz eski renkli ilanlar: musteriye sorulan sira (once renk) korunmus mu
        k.append("secenek_sirasi")
    if [(g["sira"], g["alt"]) for g in C["gorsel"]] != [(i + 1, g["alt"]) for i, g in enumerate(H["galeri"])]:
        k.append("gorsel")
    asil = {g["id"]: g["sha256"] for g in Y["gorsel"]}
    if len(C["gorsel"]) != len(H["galeri"]) or not all(ayni_gorsel(c["id"], g["sha"], asil, d) for c, g in zip(C["gorsel"], H["galeri"])):
        k.append("gorsel_kimlik")
    if H["ad"] == "yeni" and any((g["en"], g["boy"]) != (2000, 2000) for g in C["gorsel"]):
        k.append("gorsel_boy")
    if film_hali(C["film"], d) is None:
        k.append("film")
    if len(C["gorsel"]) != len(H["galeri"]) or C["bag"] != {r: C["gorsel"][i]["id"] for r, i in H["renk"].items()}:
        k.append("renk_bagi")
    return k


def ayni_gorsel(iid, ozet_, asil, d):
    """Canlidaki gorsel numarasi hedef dosya mi: bu aracin yukledigi dosya ya da yedekteki ayni numarali gorsel."""
    return ozet_ in ((d.get("bizim") or {}).get(str(iid)), asil.get(int(iid)))


def beyan(H):
    """Aciklamada kabul edilen ARTWORK NOTE: plan 2'nin yeni metninde ve plan 3'un iki halinde cercevesiz not, digerlerinde eski not."""
    return E.artwork_kabul_cercevesiz() if PLAN.get("not" if H["ad"] == "yeni" else "not_eski") == "cercevesiz" else E.artwork_kabul()


# ---------------------------------------------------------------- yazim
def tekrar_oku(oku, tamam, ne):
    for i in range(6):                                   # Etsy okumasi yazimdan sonra kisa sure bayat gelebilir
        x = oku()
        if tamam(x):
            return x
        time.sleep(BEKLE_SN)
    dur(f"{ne} beklendigi gibi degismedi")


def galeri_oku(api):
    return sirali(api.get(f"/listings/{LID}", params={"includes": "images"}).get("images"))


def galeri_denetle(R, Y, d):
    """Galeride yalniz yedekteki ya da bu aracin yukledigi gorsel var mi; degilse DUR (ilk yazimdan ONCE ve galeri adiminda)."""
    eski, bizim = {g["id"] for g in Y["gorsel"]}, d.get("bizim") or {}
    yabanci = [x["rank"] for x in R if int(x["listing_image_id"]) not in eski and str(x["listing_image_id"]) not in bizim]
    suren = d.get("suren")
    if yabanci and not (suren and yabanci == [suren["sira"]] and duz(R[suren["sira"] - 1].get("alt_text")) == suren["alt"]):
        dur(f"{yabanci}. siradaki gorsel yedekte yok, bu arac da yuklemedi; elle bakilmali")
    if [x.get("rank") for x in R] != list(range(1, len(R) + 1)):
        dur("gorsel sira numaralari ardisik degil")


def gorsel_siniri(C, Y, H, d):
    """Plan yalniz belli siralari degistiriyorsa (degisen_gorsel) baska sira yazilmaz: hedefle ayni olmayan oteki siralar DUR verir (ilk yazimdan ONCE)."""
    izin = PLAN.get("degisen_gorsel")
    if izin is None:
        return
    asil, G = {g["id"]: g["sha256"] for g in Y["gorsel"]}, C["gorsel"]
    fark = [i + 1 for i, g in enumerate(H["galeri"]) if i >= len(G) or G[i]["alt"] != g["alt"] or not ayni_gorsel(G[i]["id"], g["sha"], asil, d)]
    if len(G) != len(H["galeri"]) or not set(fark) <= set(izin):
        dur(f"plan yalniz {izin}. gorseli degistirir ama {fark}. gorseller hedeften farkli ({len(G)} gorsel); hicbir sey yazilmadi")
    if Y["bag"] != {x: Y["gorsel"][i]["id"] for x, i in H["renk"].items()}:
        dur("yedekteki renk bagi plandaki siralardan farkli; hicbir sey yazilmadi")


def durum_kaydet(yol, d):
    """Yukleme kaydi. Toplu arac bunu Drive'a da yazan surumle degistirir."""
    kaydet(yol, d)


def galeri_yaz(api, shop, H, Y, d, durum_yol):
    """Gorselleri hedef sirayla koyar: var olan siranin ustune, eksik sirayi sona, fazlayi siler. Yalniz yedekteki ya da bu aracin yukledigi gorsele dokunur."""
    bizim, asil = d.setdefault("bizim", {}), {g["id"]: g["sha256"] for g in Y["gorsel"]}      # gorsel no -> dosya ozeti
    R = galeri_oku(api)
    galeri_denetle(R, Y, d)
    n = 0
    for i, g in enumerate(H["galeri"]):                   # R her yuklemeden sonra yeniden okunur ve dogrulanir; sonraki gorsel o okumaya dayanir
        A = [int(x["listing_image_id"]) for x in R]
        if i < len(A) and ayni_gorsel(A[i], g["sha"], asil, d) and duz(R[i].get("alt_text")) == g["alt"]:
            continue
        if i > len(A):
            dur(f"{i + 1}. sira icin onceki gorsel eksik")
        d["suren"] = dict(sira=i + 1, alt=g["alt"])       # cevap gelmezse sonraki kosu bu siradaki gorseli kendi yarim isi sayar
        durum_kaydet(durum_yol, d)
        veri = {"rank": str(i + 1), "alt_text": g["alt"], **({"overwrite": "true"} if i < len(A) else {})}
        with g["yol"].open("rb") as f:
            y = int(api.post_file(f"/shops/{shop}/listings/{LID}/images", files={"image": (g["yol"].name, f, "image/jpeg")}, data=veri, tekrar=1)["listing_image_id"])
        bizim[str(y)] = g["sha"]
        d.pop("suren")
        durum_kaydet(durum_yol, d)
        bek = [*A[:i], y, *A[i + 1:]]
        R = tekrar_oku(lambda: galeri_oku(api), lambda R: [int(x["listing_image_id"]) for x in R] == bek, f"{i + 1}. gorsel")
        n += 1
        E.log(f"  gorsel {i + 1}/{len(H['galeri'])} {g['yol'].name}")
    A = [int(x["listing_image_id"]) for x in galeri_oku(api)]
    for iid in reversed(A[len(H["galeri"]):]):
        api.silinebilir = frozenset({iid})
        api.delete(f"/shops/{shop}/listings/{LID}/images/{iid}", ok404=True)
        api.silinebilir = frozenset()
        E.log(f"  fazla gorsel silindi: {iid}")
    if len(A) > len(H["galeri"]):
        tekrar_oku(lambda: [int(x["listing_image_id"]) for x in galeri_oku(api)], lambda x: x == A[:len(H["galeri"])], "fazla gorsel silme")
    E.log(f"GORSEL: {n} yuklendi, {max(0, len(A) - len(H['galeri']))} silindi")


def renk_bagla(api, shop, H):
    R = galeri_oku(api)
    if [duz(x.get("alt_text")) for x in R] != [g["alt"] for g in H["galeri"]]:
        dur("renk bagi: gorseller hedef sirada degil")
    inv = api.get(f"/listings/{LID}/inventory")
    kim = {duz(x["values"][0]): int(x["value_ids"][0]) for p in inv.get("products") or [] for x in p["property_values"] if int(x["property_id"]) == P_RENK}
    if not set(H["renk"]) <= set(kim):
        dur(f"renk kimligi okunamadi: {sorted(kim)}")
    api.post_json(f"/shops/{shop}/listings/{LID}/variation-images",
                  {"variation_images": [dict(property_id=P_RENK, value_id=kim[r], image_id=int(R[i]["listing_image_id"])) for r, i in H["renk"].items()]})


def metin_yaz(api, shop, Y, H):
    """Aciklama ve plan degistiriyorsa baslik (yalniz EN; tek istek). updateListing taslagi yayina alir: state yazimdan hemen once okunur, yalniz yayindaki ilana yazilir."""
    L = api.get(f"/listings/{LID}")
    if L.get("state") != "active":
        raise SystemExit("DUR: ilan yayinda degil; metin yazilmaz")
    v = {} if duz(L.get("description")) == duz(H["metin"]) else {"description": H["metin"]}
    if duz(L.get("title")) not in {duz(basliklar(Y, q)["en"]) for q in (False, True)}:      # kosu sirasinda elle degismis baslik ezilmez
        dur("ilanin basligi kosu sirasinda elle degismis; metin yazilmadi, ilan yarim: eski baslik elle geri konur, sonra ayni kip yeniden kosulur")
    if PLAN.get("baslik") and duz(L.get("title")) != duz(H["baslik"]["en"]):
        v["title"] = H["baslik"]["en"]
    if not v:
        return
    api.metin_govde = v
    with beyan(H):
        api.patch(f"/shops/{shop}/listings/{LID}", dict(v))
    api.metin_govde = None
    E.log(f"  yazildi: {', '.join(v)}")


def ceviri_yaz(api, shop, Y, H):
    """Cevirilerde aciklama ve (planda varsa) baslik degisir; etiketler canlidaki haliyle yeniden gonderilir. Canli metin harfi harfine korunur, yalniz plandaki soz degisir."""
    ters = H["ad"] == "eski"
    for x, hedef_ in H["ceviri"].items():
        yol = f"/shops/{shop}/listings/{LID}/translations/{x}"
        t = api.get(yol)                                  # her dil yazmadan hemen once KENDI ucundan: toplu okuma bayatsa elle degisen ceviri ezilirdi (inceleme 27 Ara)
        b, canli_b = H["baslik"][x] if H.get("baslik") else Y["ceviri"][x]["title"], duz(t.get("title"))
        if duz(t.get("description")) == hedef_ and canli_b == b:
            continue
        ayni = duz(t.get("description")) == hedef_
        yeni = html.unescape(t["description"]) if ayni else degistir(html.unescape(t["description"]), [(q, p) if ters else (p, q) for p, q in PLAN["metin_ceviri"][x]], x)
        if duz(yeni) != hedef_ or canli_b not in (Y["ceviri"][x]["title"], b, basliklar(Y, True)[x]) or [duz(g) for g in t.get("tags") or []] != Y["ceviri"][x]["tags"]:
            dur(f"{x} cevirisi yedekten farkli; yazilmadi")
        if x == "ru":                                     # RU kapisi: canlidaki onayli metin, yalniz plandaki sayi farkli (ustte dogrulandi)
            E.RU_POSTER_IZIN[LID] = E.ozet(yeni)
        v = {"title": html.unescape(t["title"]) if canli_b == b else b, "description": yeni, "tags": ",".join(html.unescape(g) for g in t.get("tags") or [])}
        api.ceviri_govde = (yol, v)
        with beyan(H):
            api.put(yol, v)
        api.ceviri_govde = None
        E.log(f"  ceviri yazildi: {x}")


def uygula(api, shop, Y, H, durum_yol, out):
    C, d = canli_oku(TO.tekil(api), shop), oku_json(durum_yol)      # yazma karari yalniz tekil okumayla: toplu okuma bayatsa elle degisiklik gorulmeden yazim baslardi (inceleme 27 Ara)
    kaydet(Path(out, "ONCE.json"), C)
    ilan_mi(C)
    if C["alan"]["state"] != "active":
        dur(f"ilan yayinda degil: {C['alan']['state']}")
    if H["ad"] == "yeni" and PLAN["film"]["eski_id"] is None:
        dur("planda film numarasi (film.eski_id) yok; hicbir sey yazilmadi")
    a, b = sabit(C, True), sabit(Y, True)
    eski_b, yeni_b = basliklar(Y, False), basliklar(Y, True)      # yarim kalmis yazimda baslik yeni olabilir; ucuncu bir baslik asagida DUR verir
    baslik_koy(a, {x: eski_b.get(x) if t == duz(yeni_b.get(x)) else t for x, t in {"en": a["alan"]["title"], **{x: t["title"] for x, t in a["ceviri"].items()}}.items()})
    if a != baslik_koy(b, eski_b):
        dur(f"canli ilan yedekten farkli: {[x for x in a if a[x] != b[x]]}; once yeni yedek alinmali, hicbir sey yazilmadi")
    if C["alan"]["description"] not in (duz(ham_aciklama(Y)), duz(yeni_metin(Y))) or any(
            t not in (metinler(Y).get(x), yeni_ceviri(Y).get(x)) for x, t in metinler(C).items() if x != "en"):
        dur("canli aciklama yedekten farkli; hicbir sey yazilmadi")
    if C["secenek"] not in (Y["secenek"], yeni_secenek(Y)):
        dur("canli secenek / fiyat / adet yedekten farkli; once yeni yedek alinmali, hicbir sey yazilmadi")
    if H["ad"] == "yeni" and (c := celiskiler(H["metin"], {x: dict(t, description=H["ceviri"].get(x, t["description"])) for x, t in Y["ceviri"].items()})):
        dur(f"aciklama yeni gorsellerle celisiyor: {c}; hicbir sey yazilmadi")
    if E.metin_yasak_kapisi("POST", f"/shops/{shop}/listings/{LID}/images", data={"alt_text": " ".join(g["alt"] for g in H["galeri"])}, mod="ENGEL"):
        dur("gorsel metninde yasak ifade var")
    galeri_denetle([dict(rank=g["sira"], listing_image_id=g["id"], alt_text=g["alt"]) for g in C["gorsel"]], Y, d)
    gorsel_siniri(C, Y, H, d)
    if H["ad"] == "yeni" and film_hali(C["film"], d) is None:      # geri donuste film sorunu gorsel, secenek ve metnin geri konmasini engellemez
        dur(f"ilandaki film taninmiyor: {C['film']}; hicbir sey yazilmadi (iki film birlikteyse once bu planda film.acik dolu mu bakilir; doluysa boga_basak_film.py'deki ELLE adimi)")
    if api.remaining is None or int(api.remaining) < ISTEK + E.KOTA_SINIRI:
        dur(f"kalan kota {api.remaining} < {ISTEK + E.KOTA_SINIRI}")
    api.yaz_izni = True
    try:
        if C["secenek"] != H["secenek"]:
            api.envanter_govde = govde(Y, H["secenek"])
            api.put_json(f"/listings/{LID}/inventory", api.envanter_govde)
            tekrar_oku(lambda: secenekler(api.get(f"/listings/{LID}/inventory")), lambda s: s == H["secenek"], "secenekler")
            E.log(f"SECENEK: {len(C['secenek'])} -> {len(H['secenek'])}")
        metin_yaz(api, shop, Y, H)
        ceviri_yaz(api, shop, Y, H)
        galeri_yaz(api, shop, H, Y, d, durum_yol)
        renk_bagla(api, shop, H)
    except (SystemExit, Exception):
        try:
            kaydet(Path(out, "YARIM.json"), canli_oku(api, shop))
        except (SystemExit, Exception) as e:
            E.log(f"::warning::yarim hal okunamadi: {e}")
        raise
    finally:
        api.yaz_izni = False
    return kontrol(api, shop, Y, H, d, out, tur=6)


def kontrol(api, shop, Y, H, d, out, tur=1):
    for i in range(tur):
        C = canli_oku(api if tur == 1 else TO.tekil(api) if i == tur - 1 else TO.tek(api, LID, haric=("videos", "personalization")), shop)      # yazimdan sonra film ve kutular (bu arac yazmaz, bayat okuma degisikligi gizler) kendi ucundan; son denemede her parca
        k = farklar(C, Y, H, d)
        if not k or i == tur - 1:
            break
        time.sleep(BEKLE_SN)
    canli = dict(resimler=[dict(sira=g["sira"], adres=g["adres"], alt=g["alt"]) for g in C["gorsel"]], film=[dict(video_id=v["id"], video_url=v["adres"], video_state=v["durum"]) for v in C["film"]],
                 bag=C["bag"], secenek=C["secenek"])
    kaydet(Path(out, "KONTROL.json"), dict(sonuc="FAIL" if k else "PASS", hedef=H["ad"], kotu=k, film_hali={PLAN["film"]["sha256"]: "yeni"}.get(h := film_hali(C["film"], d), h), celiski=celiskiler(C["alan"]["description"], C["ceviri"]), canli=canli,
                                           kalan_kota=api.remaining))
    E.log(f"KONTROL {LID} ({H['ad']}): {'FAIL ' + str(k) if k else 'PASS'} | gorsel {len(C['gorsel'])} | secenek {len(C['secenek'])} | film {len(C['film'])}{' (eski ve yeni; film-kaldir bekliyor)' if h == 'eski ve yeni' else ''} | kota {api.remaining}")
    return 1 if k else 0


# ---------------------------------------------------------------- yedek
def indir(u):
    if not CDN.match(u or ""):
        dur(f"beklenmeyen adres {str(u)[:60]}")
    r = requests.get(u, timeout=120)
    r.raise_for_status()
    return r.content


def yedek(api, shop, out):
    C = canli_oku(api, shop)
    ilan_mi(C)
    k = Path(out, "YEDEK")
    k.mkdir(parents=True, exist_ok=True)
    for g in C["gorsel"]:
        b = indir(g["adres"])
        g["dosya"], g["sha256"] = f"{g['sira']:02d}_{g['id']}.jpg", sha(b)
        (k / g["dosya"]).write_bytes(b)
    for i, v in enumerate(C["film"]):
        b = indir(v["adres"])
        v["dosya"], v["sha256"] = f"film_{i + 1}_{v['id']}.mp4", sha(b)
        (k / v["dosya"]).write_bytes(b)
    kaydet(k / "ILAN.json", C)
    c = celiskiler(C["alan"]["description"], C["ceviri"])
    boy = list(dict.fromkeys(x[0] for x in C["secenek"]))
    kaydet(Path(out, "OZET.json"), dict(ilan_sha256=sha((k / "ILAN.json").read_bytes()), celiski=c, boylar=boy, renkler=list(dict.fromkeys(x[1] for x in C["secenek"])),
                                        gorsel=len(C["gorsel"]), film=len(C["film"]), ceviri=sorted(C["ceviri"]), kota=api.remaining))
    E.log(f"YEDEK {LID}: {C['alan']['state']} | gorsel {len(C['gorsel'])} | film {len(C['film'])} | secenek {len(C['secenek'])} | ceviri {sorted(C['ceviri'])} | celiski {c} | kota {api.remaining}")
    return 0


def yedek_oku(klasor):
    p = Path(klasor, "ILAN.json")
    if not PLAN.get("yedek_sha256") or not p.is_file() or sha(p.read_bytes()) != PLAN["yedek_sha256"]:
        dur("yedek yok ya da planda sabitlenen yedek degil")
    Y = json.loads(p.read_text(encoding="utf-8"))
    ilan_mi(Y)
    return Y


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--mod", required=True, choices=("yedek", "yaz", "geri", "kontrol"))
    ap.add_argument("--hedef", choices=("yeni", "eski"), default="yeni")
    ap.add_argument("--confirm", default="")
    ap.add_argument("--medya", default="_medya")
    ap.add_argument("--yedek", default="_yedek")
    ap.add_argument("--durum", default="_work/DURUM.json")
    ap.add_argument("--out", default="_out")
    a = ap.parse_args(argv)
    if PLAN["ilan"] != LID:
        dur("plandaki ilan numarasi bu aracin ilani degil")
    if a.mod in ONAY and a.confirm != ONAY[a.mod]:
        dur(f"--confirm {ONAY[a.mod]} gerekli")
    shop = os.environ["ETSY_SHOP_ID"]
    k, s = os.environ.get("ETSY_API_KEY", ""), os.environ.get("ETSY_SHARED_SECRET", "")
    if a.mod != "yedek":
        Y = yedek_oku(a.yedek)
        eski = a.mod == "geri" or (a.mod == "kontrol" and a.hedef == "eski")
        H = hedef_eski(Y, a.yedek) if eski else hedef_yeni(Y, a.medya, a.yedek)
    store = E.TokenStore(os.environ["TOKEN_FILE"], k, s)
    if store.needs_refresh():
        store.refresh()
    api = Istemci(store)
    if a.mod == "yedek":
        return yedek(api, shop, a.out)
    if a.mod == "kontrol":
        return kontrol(api, shop, Y, H, oku_json(a.durum), a.out)
    return uygula(api, shop, Y, H, a.durum, a.out)


if __name__ == "__main__":
    sys.exit(main())
