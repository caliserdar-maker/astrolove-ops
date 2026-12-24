#!/usr/bin/env python3
"""TEK ana ilan: "istedigin iki burc" baskili cift posteri (Serdar 23 Ara 2026: "her urun tek ilan", kapak karti ve "bugun yayinlanacak").
Icerik ana_ilan.json'dadir; magaza ayarlari (kargo, iade, uretim ortagi, hazirlik suresi) canli referans posterden AYNEN alinir. Baska ilana yazmaz.

  --mod oku     : SALT OKUMA. Referans poster + kategori ozellikleri + ayni baslikli ilan taramasi; beklenenle fark varsa FAIL.
  --mod taslak  : --confirm ANA_ILAN_TASLAK. Taslagi acar ya da DURUM.json'daki yarim taslagi tamamlar: her adim once okunur, eksikse yazilir
                  (gorseller, secenek/fiyat, kisisellestirme, ozellikler, renk-gorsel bagi). Taslaga updateListing gonderilmez (yayina alir).
  --mod gorsel  : --confirm ANA_ILAN_TASLAK. Yalniz TASLAKTA: plandaki ozeti degisen gorseller ayni sirada degistirilir (overwrite), renk bagi yenilenir.
  --mod canli   : --confirm ANA_ILAN_CANLI (is akisinda serdar-yayin onayi). Yalniz YAYINDAKI ilanda: plandaki degisen gorselleri ayni sirada degistirir,
                  renk bagini yeniler, planda film varsa ve ilanda film yoksa yukler; sonunda canliyi geri okur. PATCH yok: metin, fiyat, durum degismez.
  --mod kontrol : SALT OKUMA. Taslagin / ilanin her alani beklenenle karsilastirilir; canli soru adlari ve secenekler KONTROL.json'a yazilir.
  --mod yayin   : --confirm ANA_ILAN_YAYIN (is akisinda serdar-yayin onayi). Kontrol tam temiz + taslaktaki gorseller plandakiler + siparis sistemi bu ilani taniyor ve aciksa
                  state=active; sonra yeniden kontrol.
Ortam: ETSY_API_KEY, ETSY_SHARED_SECRET, ETSY_SHOP_ID, TOKEN_FILE."""
import argparse
import hashlib
import html
import importlib.util
import json
import os
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import etsy_common as E  # noqa: E402
from ozellik_yaz import gonderi  # noqa: E402  (canli 400: deger metninde parantez gonderilmez)

KOK = Path(__file__).resolve().parents[2]
PLAN = json.loads(Path(__file__).with_name("ana_ilan.json").read_text(encoding="utf-8"))
ONAY = {"taslak": "ANA_ILAN_TASLAK", "gorsel": "ANA_ILAN_TASLAK", "yayin": "ANA_ILAN_YAYIN", "canli": "ANA_ILAN_CANLI"}
P_BOY, P_RENK = 513, 200
DURUMLAR = ("draft", "active", "inactive", "expired", "sold_out")
CANLI_EK = 30       # canli: film adimi + kesintide renk bagi ve ek okuma
ISTEK = 185 + E.KAPAT_ISTEK         # en kotu durum: 18 gorsel x (yazim + okumalar) + 12 yazim + kontrol + taslak bekcisi
KOPYA = ("who_made", "when_made", "is_supply", "shipping_profile_id", "return_policy_id", "should_auto_renew", "is_customizable")
ZORUNLU = ("who_made", "when_made", "is_supply", "shipping_profile_id", "return_policy_id")
BEKLE_SN = 5
FILM_TUR, FILM_SN = 12, 10


def dur(m):
    raise SystemExit("DUR: " + m)


def duz(t):
    return re.sub(r"[ \t]+\n", "\n", html.unescape(str(t or "")).replace("\r\n", "\n")).strip()


def kaydet(out, ad, veri):
    Path(out).mkdir(parents=True, exist_ok=True)
    Path(out, ad).write_text(json.dumps(veri, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


class Istemci(E.Etsy):
    """Yazma izin listesi: taslak acma (yalniz izin aniyken) ve YALNIZ bu ilan. Guncelleme yalniz state=active ve yalniz yayin aninda."""
    lid = None
    ac_izni = False
    yayin_izni = False
    film_izni = False
    yukledi = False      # bu kosu dosya yuklemeyi denedi mi

    def kapat_izni(self, m, yol, veri):
        """E.taslak_kapat'in tek istegi: bu kosunun kendiliginden yayina cikan taslagi -> inactive."""
        return bool(self._kapatilan) and m == "PATCH" and veri == {"state": "inactive"} and re.fullmatch(rf"/shops/\d+/listings/{self._kapatilan}", yol) is not None

    def _izin(self, yontem, yol, veri=None):
        m, l = str(yontem).upper(), str(self.lid or "")
        if m == "GET" or self.kapat_izni(m, yol, veri):
            return
        ok = self.ac_izni and m == "POST" and re.fullmatch(r"/shops/\d+/listings", yol)
        if l and l != PLAN["referans"]:
            ok = ok or (m == "POST" and re.fullmatch(rf"/shops/\d+/listings/{l}/(images|variation-images|personalization\?supports_multiple_personalization_questions=true)", yol)) \
                or (m == "PUT" and re.fullmatch(rf"(/listings/{l}/inventory|/shops/\d+/listings/{l}/properties/\d+)", yol)) \
                or (self.film_izni and m == "POST" and re.fullmatch(rf"/shops/\d+/listings/{l}/videos", yol)) \
                or (self.yayin_izni and m == "PATCH" and re.fullmatch(rf"/shops/\d+/listings/{l}", yol) and veri == yayin_govde())
        if not ok:
            raise SystemExit(f"YASAK yazma: {m} {yol}")

    def _call(self, method, path, params=None, data=None, ok404=False, json_body=None, tek=False):
        self._izin(method, path, data if data is not None else json_body)
        return super()._call(method, path, params=params, data=data, ok404=ok404, json_body=json_body, tek=tek)

    def post_file(self, path, files, data=None, tekrar=3):
        self._izin("POST", path)
        self.yukledi = True
        return super().post_file(path, files, data=data, tekrar=tekrar)


# ---------------------------------------------------------------- okuma
def yayin_govde():
    """Yayin PATCH'inin tek izinli govdesi. Metin duzeltmesi yayinla ayni istekte gider: taslaga ayri guncelleme ilani zaten yayina alirdi."""
    return {"state": "active", "description": PLAN["aciklama_yayin"]}


def fiyat(p):
    return round(float(p["amount"]) / float(p["divisor"]), 2) if isinstance(p, dict) else round(float(p), 2)


def secenekler(inv):
    """envanter -> [(boy, renk, fiyat, adet, acik, hazirlik)]; beklenmeyen bicimde DUR."""
    out = []
    for p in inv.get("products") or []:
        if p.get("is_deleted"):
            continue
        v = {int(x["property_id"]): x for x in p.get("property_values") or []}
        o = [x for x in p.get("offerings") or [] if not x.get("is_deleted")]
        if set(v) != {P_BOY, P_RENK} or len(o) != 1 or any(len(x.get("values") or []) != 1 for x in v.values()):
            dur("envanter bicimi beklenen degil (Size + Primary color, tek teklif)")
        out.append((duz(v[P_BOY]["values"][0]), duz(v[P_RENK]["values"][0]), fiyat(o[0]["price"]), o[0].get("quantity"), bool(o[0].get("is_enabled")),
                    o[0].get("readiness_state_id")))
    return out


def ozellikler(api, shop, lid):
    r = api.get(f"/shops/{shop}/listings/{lid}/properties")
    if not isinstance(r, dict) or not isinstance(r.get("results"), list):
        dur(f"{lid} ozellik yaniti beklenen bicimde degil")
    return {html.unescape(str(p.get("property_name"))): p for p in r["results"] if p.get("value_ids") and int(p["property_id"]) not in (P_BOY, P_RENK)}


def ortaklar(L):
    return sorted(int(p["production_partner_id"]) for p in L.get("production_partners") or [])


def ayni_baslik(api, shop, t):
    """Magazanin her durumundaki ilanlardan bu baslikta ya da ayni aciklamada olanlar; kesik okumada DUR."""
    bul = []
    for st in DURUMLAR:
        off, n, toplam = 0, 0, None
        while True:
            j = api.get(f"/shops/{shop}/listings", params={"state": st, "limit": 100, "offset": off}) or {}
            r = j.get("results") or []
            toplam = j.get("count") if toplam is None else toplam
            if not isinstance(toplam, int):
                dur(f"{st} listesi yanitinda count yok")
            bul += [(str(x["listing_id"]), st) for x in r if duz(x.get("title")) == t or duz(x.get("description")) in (duz(PLAN["aciklama"]), duz(PLAN["aciklama_yayin"]))]
            n += len(r)
            off += len(r)
            if len(r) < 100:
                break
        if n != toplam:
            dur(f"{st} listesi kesik okundu: {n} / {toplam}")
    return bul


def referans(api, shop):
    """Canli referans posterden kopyalanacak ayarlar; beklenen fiyat, bolum, kategori, renk ve boylarla ayni degilse DUR."""
    lid = PLAN["referans"]
    L = api.get(f"/listings/{lid}")
    if L.get("state") != "active" or (L.get("taxonomy_id"), L.get("shop_section_id")) != (PLAN["kategori"], PLAN["bolum"]):
        dur(f"referans {lid}: durum / kategori / bolum beklenen degil")
    if [k for k in ZORUNLU if L.get(k) in (None, "")] or not ortaklar(L):
        dur(f"referans {lid}: zorunlu ayar bos")
    s = secenekler(api.get(f"/listings/{lid}/inventory"))
    boy, hz = dict(PLAN["boylar"]), {x[5] for x in s}
    if len(hz) != 1 or None in hz:
        dur(f"referans hazirlik suresi tek degil: {hz}")
    canli = {(b, r): (f, n, a) for b, r, f, n, a, _ in s}
    fark = [(b, r) for b in boy for r in PLAN["renkler"] if canli.get((b, r)) != (boy[b], PLAN["miktar"], True)]
    if fark:
        dur(f"referans fiyat / adet beklenen degil: {fark[:4]} ({len(fark)}); canli {[canli.get(x) for x in fark[:4]]}")
    if [duz(m) for m in L.get("materials") or []] != PLAN["malzeme"]:
        dur(f"referans malzeme beklenen degil: {L.get('materials')}")
    oz = ozellikler(api, shop, lid)
    yok = [a for a in PLAN["ozellik_kopya"] if a not in oz]
    if yok:
        dur(f"referans ozelligi yok: {yok}; canli {sorted(oz)}")
    hedef = {a: dict(property_id=int(oz[a]["property_id"]), value_ids=[int(v) for v in oz[a]["value_ids"]], values=[html.unescape(v) for v in oz[a]["values"]])
             for a in PLAN["ozellik_kopya"]}
    if any("," in v for h in hedef.values() for v in h["values"]) or any(oz[a].get("scale_id") for a in PLAN["ozellik_kopya"]):
        dur("referans ozelliginde olcek ya da virgullu deger var; kopyalanamaz")
    kat = {html.unescape(str(p.get("name"))): p for p in (api.get(f"/seller-taxonomy/nodes/{PLAN['kategori']}/properties") or {}).get("results") or []}
    for a, deger in PLAN["ozellik_yeni"].items():
        v = {html.unescape(str(x["name"])): int(x["value_id"]) for x in (kat.get(a) or {}).get("possible_values") or []}
        if any(d not in v for d in deger):
            dur(f"kategori ozelligi {a} / {deger} yok; canli {sorted(v)[:30]}")
        hedef[a] = dict(property_id=int(kat[a]["property_id"]), value_ids=[v[d] for d in deger], values=list(deger))
    return dict(ayar={k: L[k] for k in KOPYA if L.get(k) is not None}, ortaklar=ortaklar(L), hazirlik=hz.pop(), ozellik=hedef,
                sira=[x[:2] for x in s if x[0] in boy])


# ---------------------------------------------------------------- kontrol
def soru_ozeti(qs):
    return [(html.unescape(str(x.get("question_text"))), x.get("question_type"), bool(x.get("required")), x.get("max_allowed_characters"),
             html.unescape(x.get("instructions") or "") or None, [html.unescape(str(o.get("label"))) for o in x.get("options") or []]) for x in qs]


def sorular(api, lid):
    j = api.get(f"/listings/{lid}/personalization", ok404=True) or {}
    return j.get("personalization_questions") or []


def renk_bagi(api, shop, lid):
    return {int(x["value_id"]): int(x["image_id"]) for x in (api.get(f"/shops/{shop}/listings/{lid}/variation-images", ok404=True) or {}).get("results") or []}


def renk_kimlikleri(inv):
    return {duz(x["values"][0]): int(x["value_ids"][0]) for p in inv.get("products") or [] for x in p.get("property_values") or []
            if int(x["property_id"]) == P_RENK and x.get("value_ids")}


def beklenen_secenek(ref):
    return [(b, r, f, PLAN["miktar"], True, ref["hazirlik"]) for b, f in PLAN["boylar"] for r in PLAN["renkler"]]


def bekle_bag(kimlik, resim):
    """{renk deger kimligi: gorsel kimligi}"""
    return {kimlik.get(g["renk"]): int(resim[i]["listing_image_id"]) for i, g in enumerate(PLAN["gorseller"]) if g.get("renk")}


def gorseller(L):
    return sorted(L.get("images") or [], key=lambda x: int(x.get("rank") or 99))


def film_listesi(api, lid):
    return (api.get(f"/listings/{lid}/videos", ok404=True) or {}).get("results") or []


def kontrol(api, shop, lid, ref, durum, film=True):
    """-> ({alan: bool}, canli ozet). Yalniz GET."""
    L = api.get(f"/listings/{lid}", params={"includes": "images"})
    inv = api.get(f"/listings/{lid}/inventory")
    q, oz, bag = sorular(api, lid), ozellikler(api, shop, lid), renk_bagi(api, shop, lid)
    R, kimlik, s = gorseller(L), renk_kimlikleri(inv), secenekler(inv)
    k = dict(ilan=str(L.get("listing_id")) == str(lid), durum=L.get("state") == durum, baslik=duz(L.get("title")) == PLAN["baslik"],
             aciklama=duz(L.get("description")) == duz(PLAN["aciklama_yayin" if durum == "active" else "aciklama"]), etiket=[duz(t) for t in L.get("tags") or []] == PLAN["etiketler"],
             malzeme=[duz(t) for t in L.get("materials") or []] == PLAN["malzeme"], kategori=L.get("taxonomy_id") == PLAN["kategori"],
             bolum=L.get("shop_section_id") in {PLAN["bolum"], PLAN.get("bolum_yeni") or PLAN["bolum"], PLAN.get("bolum_onceki") or PLAN["bolum"]}, tur=(L.get("listing_type") or L.get("type")) == "physical", ortak=ortaklar(L) == ref["ortaklar"],
             gorsel_sayi_alt=[duz(x.get("alt_text")) for x in R] == [g["alt"] for g in PLAN["gorseller"]],
             gorsel_sira=[x.get("rank") for x in R] == list(range(1, len(PLAN["gorseller"]) + 1)), gorsel_boy=bool(R) and all((x.get("full_width"), x.get("full_height")) == (2000, 2000) for x in R),
             secenek_fiyat=sorted(s) == sorted(beklenen_secenek(ref)), secenek_sirasi=[x[:2] for x in s] == [x[:2] for x in beklenen_secenek(ref)],
             soru=soru_ozeti(q) == soru_ozeti(PLAN["sorular"]),
             ozellik={a: sorted(map(int, p["value_ids"])) for a, p in oz.items()} == {a: sorted(h["value_ids"]) for a, h in ref["ozellik"].items()},
             renk_gorsel=len(R) == len(PLAN["gorseller"]) and bag == bekle_bag(kimlik, R) and None not in bag and len(bag) == len(PLAN["renkler"]))
    V = film_listesi(api, lid) if durum == "active" else []
    if durum == "active" and film and PLAN.get("film"):
        k["film"] = len(V) == 1
    k.update({"ayar_" + a: L.get(a) == v for a, v in ref["ayar"].items()})
    canli = dict(listing_id=str(lid), state=L.get("state"), url=L.get("url"), sorular=soru_ozeti(q), boylar=list(dict.fromkeys(x[0] for x in s)),
                 renkler=list(dict.fromkeys(x[1] for x in s)), secenek_adlari=sorted({str(v.get("property_name")) for p in inv.get("products") or [] for v in p["property_values"]}),
                 ozellikler={a: p.get("values") for a, p in oz.items()}, gorsel=len(R), secenek=len(s), ham_ayar={a: L.get(a) for a in (*KOPYA, "price", "quantity")},
                 resimler=[dict(sira=x.get("rank"), adres=x.get("url_fullxfull"), alt=duz(x.get("alt_text"))) for x in R],
                 film=[{a: v.get(a) for a in ("video_id", "height", "width", "video_state", "video_url")} for v in V])
    return k, canli


def kontrol_yaz(api, shop, lid, ref, durum, out, ad="KONTROL.json", tur=6, **ek):
    for i in range(tur):
        k, canli = kontrol(api, shop, lid, ref, durum, **ek)
        kotu = [a for a, v in k.items() if not v]
        if not kotu:
            break
        if i < tur - 1:
            time.sleep(BEKLE_SN)
    kaydet(out, ad, dict(sonuc="FAIL" if kotu else "PASS", kotu=kotu, canli=canli, kalan_kota=api.remaining))
    E.log(f"KONTROL {lid} ({durum}): {'FAIL ' + str(kotu) if kotu else 'PASS'} | {len(k)} alan | gorsel {canli['gorsel']} | secenek {canli['secenek']} | kota {api.remaining}")
    for q in canli["sorular"]:
        E.log(f"  soru: {q[0]!r} {q[1]} zorunlu={q[2]} azami={q[3]} {q[5]}")
    return not kotu


# ---------------------------------------------------------------- yazim
def gorsel_dosyalari(klasor):
    yol = []
    if set(ozetler().values()) & set(PLAN["kullanilmaz"]):
        dur("planda kullanilmayacak (lekeli) gorsel var")
    for g in PLAN["gorseller"]:
        p = Path(klasor, g["dosya"])
        if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest() != g["sha256"]:
            dur(f"gorsel yok ya da onaylanandan farkli: {g['dosya']}")
        yol.append(p)
    return yol


def govde(ref):
    b = dict(quantity=PLAN["miktar"], title=PLAN["baslik"], description=PLAN["aciklama"], price=min(f for _, f in PLAN["boylar"]), type="physical",
             taxonomy_id=PLAN["kategori"], shop_section_id=PLAN.get("bolum_yeni") or PLAN["bolum"], tags=",".join(PLAN["etiketler"]), materials=",".join(PLAN["malzeme"]),
             readiness_state_id=ref["hazirlik"], production_partner_ids=",".join(map(str, ref["ortaklar"])), **ref["ayar"])
    return {k: ("true" if v else "false") if isinstance(v, bool) else v for k, v in b.items()}


def envanter(ref):
    return dict(products=[dict(sku="", property_values=[dict(property_id=P_BOY, property_name="Size", values=[b]), dict(property_id=P_RENK, property_name="Primary color", values=[r])],
                               offerings=[dict(price=f, quantity=n, is_enabled=a, readiness_state_id=h)]) for b, r, f, n, a, h in beklenen_secenek(ref)],
                price_on_property=[P_BOY], quantity_on_property=[], sku_on_property=[])


def durum_oku(yol):
    return json.loads(Path(yol).read_text(encoding="utf-8")) if Path(yol).is_file() else {}


def durum_yaz(yol, d):
    kaydet(Path(yol).parent, Path(yol).name, d)


def ozetler():
    return {str(i + 1): g["sha256"] for i, g in enumerate(PLAN["gorseller"])}


def renk_bagla(api, shop, lid, inv):
    """Renk degerlerini 13-18. gorsellere baglar (ayniysa yazmaz)."""
    R = gorseller(api.get(f"/listings/{lid}", params={"includes": "images"}))
    if not alt_sirasi(R):
        dur(f"{lid} gorselleri beklenen sirada degil ({len(R)})")
    bag = bekle_bag(renk_kimlikleri(inv), R)
    if None in bag or len(bag) != len(PLAN["renkler"]):
        dur(f"renk kimligi okunamadi: {renk_kimlikleri(inv)}")
    if renk_bagi(api, shop, lid) != bag:
        api.post_json(f"/shops/{shop}/listings/{lid}/variation-images", {"variation_images": [dict(property_id=P_RENK, value_id=v, image_id=g) for v, g in bag.items()]})


def alt_sirasi(R):
    """Canli gorseller planin sirasinda mi: her alt metin plandaki ya da (kapak degisince) onun yazili eski hali 'alt_eski'."""
    return len(R) == len(PLAN["gorseller"]) and all(duz(x.get("alt_text")) in (g["alt"], g.get("alt_eski", g["alt"])) for x, g in zip(R, PLAN["gorseller"]))


def gorsel_yaz(api, shop, medya, durum_yol, durum):
    """'durum' (draft / active) halindeki ilanin gorsellerini plandakilerle degistirir, renk bagini yeniler; -> ilan no. DURUM.json 'gorsel' = sira -> yuklenen dosyanin ozeti; kayitsiz sira degismis sayilir."""
    yol, d, h = gorsel_dosyalari(medya), durum_oku(durum_yol), ozetler()
    lid = d.get("listing_id") or dur("durum dosyasi yok: taslak acilmamis")
    if E.metin_yasak_kapisi("POST", f"/shops/{shop}/listings/{lid}/images", data={"alt_text": " ".join(g["alt"] for g in PLAN["gorseller"])}, mod="ENGEL"):
        dur("gorsel metninde yasak ifade var")
    api.lid, var, kimlik = lid, d.setdefault("gorsel", {}), d.setdefault("kimlik", {})
    ilk = gorseller(api.get(f"/listings/{lid}", params={"includes": "images"}))
    canli = {str(x.get("rank")): x for x in ilk}
    degisen = [k for k in h if var.get(k) != h[k] or kimlik.get(k) != canli.get(k, {}).get("listing_image_id") or not canli[k].get("full_width")
              or duz(canli[k].get("alt_text")) != PLAN["gorseller"][int(k) - 1]["alt"]]     # boyu hic yazilmayan ve alt metni eski kalan da yenilenir
    if api.remaining is None or int(api.remaining) < ISTEK + (CANLI_EK if durum == "active" else 0) + E.KOTA_SINIRI:
        dur(f"kalan kota {api.remaining}")
    elle = [k for k in h if var.get(k) and kimlik.get(k) != canli.get(k, {}).get("listing_image_id")]
    if durum == "active" and elle:                        # yayinda: bizim yazmadigimiz bir gorselin ustune yazilmaz
        dur(f"{lid} uzerindeki {elle}. gorsel kayittaki degil (elle degismis ya da DURUM.json Drive'a yazilamamis olabilir); canli {canli and {k: canli[k].get('listing_image_id') for k in elle if k in canli}}, elle bakilmali")
    for k in degisen:
        i = int(k) - 1
        once = api.get(f"/listings/{lid}", params={"includes": "images"})
        A = [int(x["listing_image_id"]) for x in gorseller(once)]
        if [x.get("rank") for x in gorseller(once)] != list(range(1, len(h) + 1)):
            dur(f"{lid} gorsel sira numaralari 1-{len(h)} degil; ustune yazma yapilmaz")
        if once.get("state") != durum or not alt_sirasi(gorseller(once)):
            dur(f"{lid} {'taslak' if durum == 'draft' else 'yayinda'} degil ya da gorsel sirasi beklenen degil ({once.get('state')}, {len(A)})")
        if var.pop(k, None):                              # yarida kalirsa sonraki kosu bu sirayi bizim yarim isimiz sayar (elle degisim degil)
            durum_yaz(durum_yol, d)
        with yol[i].open("rb") as f:
            y = api.post_file(f"/shops/{shop}/listings/{lid}/images", files={"image": (yol[i].name, f, "image/jpeg")},
                              data={"rank": k, "overwrite": "true", "alt_text": PLAN["gorseller"][i]["alt"]}, tekrar=1)
        beklenen = [int(y["listing_image_id"]) if j == i else a for j, a in enumerate(A)]
        for tur in range(6):                              # galeri okumasi yuklemeden sonra bayat gelebilir
            B = [int(x["listing_image_id"]) for x in gorseller(api.get(f"/listings/{lid}", params={"includes": "images"}))]
            if B == beklenen and B[i] not in A:
                break
            time.sleep(BEKLE_SN)
        else:
            dur(f"{k}. gorsel beklendigi gibi degismedi: {len(A)} -> {len(B)}")
        var[k], kimlik[k] = h[k], B[i]
        durum_yaz(durum_yol, d)
        E.log(f"  gorsel {k} degisti: {yol[i].name}")
    E.log(f"GORSEL: {len(degisen)} degisti")
    renk_bagla(api, shop, lid, api.get(f"/listings/{lid}/inventory"))
    return lid


def gorsel(api, shop, ref, medya, durum_yol, out):
    return kontrol_yaz(api, shop, gorsel_yaz(api, shop, medya, durum_yol, "draft"), ref, "draft", out)


def film_dosyasi(klasor):
    """Plandaki film (yoksa None); ozeti onaylanandan farkliysa DUR."""
    f = PLAN.get("film")
    if not f:
        return None
    p = Path(klasor, f["dosya"])
    if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest() != f["sha256"]:
        dur(f"film yok ya da onaylanandan farkli: {f['dosya']}")
    return p


def film_durumu(api, lid, d):
    """-> film yuklenecek mi. Ilandaki tek film bizim kaydimizdaki plan filmi degilse DUR (silme / ustune yazma yok)."""
    V, sha = film_listesi(api, lid), PLAN["film"]["sha256"]
    if d.get("film_deneme") not in (None, sha):
        dur(f"{lid} icin daha once baska film gonderilmis; elle bakilmali")
    if len(V) > 1 or (V and not d.get("film_deneme")):
        dur(f"{lid} uzerinde bizim yuklemedigimiz film var ({len(V)}); elle bakilmali")
    return not V


def film_yaz(api, shop, lid, yol, durum_yol):
    """Yayindaki ilana plandaki filmi bir kez yukler. Deneme yuklemeden ONCE DURUM'a yazilir: cevap gelmese bile ikinci kez yuklenmez."""
    d = durum_oku(durum_yol)
    if not film_durumu(api, lid, d):
        return
    L = api.get(f"/listings/{lid}", params={"includes": "images"})
    if L.get("state") != "active" or [duz(x.get("alt_text")) for x in gorseller(L)] != [g["alt"] for g in PLAN["gorseller"]]:
        dur(f"{lid} yayinda degil ya da gorselleri beklenen sirada degil; film yuklenmez")
    if not d.get("film_deneme"):
        durum_yaz(durum_yol, dict(d, film_deneme=PLAN["film"]["sha256"]))
        api.film_izni = True
        try:
            with yol.open("rb") as f:
                api.post_file(f"/shops/{shop}/listings/{lid}/videos", files={"video": (yol.name, f, "video/mp4")}, data={"name": yol.name}, tekrar=1)
        except SystemExit as e:
            if re.search(r"/videos -> (400|401|403|404|413|422|429):", str(e.code)) or str(e.code).startswith("DUR: kota"):      # kesin ret ya da kota tabani (istek hic cikmadi) (408 / 409 / 5xx belirsiz, kilitli kalir)
                durum_yaz(durum_yol, d)
            raise
        finally:
            api.film_izni = False
    for _ in range(FILM_TUR):                             # film islenirken liste bos gelebilir
        if film_listesi(api, lid):
            E.log("  film yuklendi")
            return
        time.sleep(FILM_SN)
    dur(f"{lid} film gonderildi ama gorunmuyor; yeniden yuklenmez, elle bakilmali")


def canli(api, shop, ref, medya, durum_yol, out):
    """YAYINDAKI ilanda gorsel + film degisimi. Ilk yazimdan once: dosyalar, canlinin eski hali (ONCE.json) ve gorsel disi her alan denetlenir."""
    film, d = film_dosyasi(medya), durum_oku(durum_yol)
    gorsel_dosyalari(medya)
    lid = d.get("listing_id") or dur("durum dosyasi yok: taslak acilmamis")
    k, eski = kontrol(api, shop, lid, ref, "active")
    kotu = sorted({a for a, v in k.items() if not v} - {"gorsel_sayi_alt", "gorsel_boy", "renk_gorsel", "film"})
    kaydet(out, "ONCE.json", dict(kotu=[a for a, v in k.items() if not v], canli=eski))
    if kotu:
        dur(f"{lid} yayindaki hali beklenen degil: {kotu}; hicbir sey yazilmadi")
    if film:
        film_durumu(api, lid, d)
    try:
        gorsel_yaz(api, shop, medya, durum_yol, "active")
        if film:
            film_yaz(api, shop, lid, film, durum_yol)
    except (SystemExit, Exception):                       # yukleme basladiktan sonra yarida kalirsa yayindaki ilan renk bagsiz birakilmaz; canli hali YARIM.json (sonra --mod canli yeniden kosulur)
        for is_ in (lambda: api.yukledi and renk_bagla(api, shop, lid, api.get(f"/listings/{lid}/inventory")), lambda: kaydet(out, "YARIM.json", kontrol(api, shop, lid, ref, "active")[1])):
            try:
                is_()
            except (SystemExit, Exception) as e:
                E.log(f"::warning::yarida kalan kosu toparlanirken: {e}")
        raise
    return kontrol_yaz(api, shop, lid, ref, "active", out)


def taslak(api, shop, ref, medya, durum_yol, out):
    yol = gorsel_dosyalari(medya)
    metinler = dict(title=PLAN["baslik"], description=PLAN["aciklama"], tags=",".join(PLAN["etiketler"]), alt_text=" ".join(g["alt"] for g in PLAN["gorseller"]),
                    question_text=json.dumps(PLAN["sorular"], ensure_ascii=False))
    if E.metin_yasak_kapisi("POST", f"/shops/{shop}/listings", data=metinler, mod="ENGEL"):
        dur("ilan metninde yasak ya da baglamli ifade var")
    if api.remaining is None or int(api.remaining) < ISTEK + E.KOTA_SINIRI:
        dur(f"kalan kota {api.remaining} < {ISTEK + E.KOTA_SINIRI}")
    d = durum_oku(durum_yol)
    lid, ayni = d.get("listing_id"), ayni_baslik(api, shop, PLAN["baslik"])
    if (lid and ayni != [(lid, "draft")]) or (not lid and ayni):
        dur(f"ayni baslikli ilan: {ayni}, durum dosyasi: {lid}; ikinci ilan acilmaz")
    if not lid:
        api.ac_izni = True
        try:
            with E.artwork_kabul():
                r = api._call("POST", f"/shops/{shop}/listings", data=govde(ref), tek=True)      # tek gonderim: cevap gelmezse ikinci taslak acilmaz
        finally:
            api.ac_izni = False
        lid = str(r["listing_id"])
        d = dict(listing_id=lid, gorsel={})
        durum_yaz(durum_yol, d)
        E.log(f"TASLAK ACILDI: {lid}")
        if r.get("state") != "draft":
            dur(f"yeni ilan taslak degil: {r.get('state')}")
    api.lid = lid
    L = api.get(f"/listings/{lid}", params={"includes": "images"})
    if L.get("state") != "draft":
        dur(f"{lid} taslak degil: {L.get('state')}")
    R = gorseller(L)
    if [duz(x.get("alt_text")) for x in R] != [g["alt"] for g in PLAN["gorseller"][:len(R)]]:
        dur(f"{lid} gorselleri beklenen sirada degil ({len(R)}); elle bakilmali")
    for i in range(len(R), len(yol)):
        with yol[i].open("rb") as f:
            y = api.post_file(f"/shops/{shop}/listings/{lid}/images", files={"image": (yol[i].name, f, "image/jpeg")},
                              data={"rank": str(i + 1), "alt_text": PLAN["gorseller"][i]["alt"]}, tekrar=1)
        d.setdefault("gorsel", {})[str(i + 1)] = PLAN["gorseller"][i]["sha256"]
        d.setdefault("kimlik", {})[str(i + 1)] = int(y["listing_image_id"])
        durum_yaz(durum_yol, d)
        E.log(f"  gorsel {i + 1}/{len(yol)} {yol[i].name}")
    inv = api.get(f"/listings/{lid}/inventory")
    if len(inv.get("products") or []) != len(PLAN["boylar"]) * len(PLAN["renkler"]) or secenekler(inv) != beklenen_secenek(ref):
        api.put_json(f"/listings/{lid}/inventory", envanter(ref))
        inv = api.get(f"/listings/{lid}/inventory")
    if soru_ozeti(sorular(api, lid)) != soru_ozeti(PLAN["sorular"]):
        api.post_json(f"/shops/{shop}/listings/{lid}/personalization?supports_multiple_personalization_questions=true", {"personalization_questions": PLAN["sorular"]})
    oz = ozellikler(api, shop, lid)
    for a, h in ref["ozellik"].items():
        if a not in oz or sorted(map(int, oz[a]["value_ids"])) != sorted(h["value_ids"]):
            api.put(f"/shops/{shop}/listings/{lid}/properties/{h['property_id']}", gonderi(h))
    renk_bagla(api, shop, lid, inv)
    return kontrol_yaz(api, shop, lid, ref, "draft", out)


def siparis_hazir(lid, kok=KOK):
    """Siparis sistemi bu ilani taniyor, anahtari acik ve soru adlari ayni mi (yayindan once; aksi halde gelen siparis uretilemez)."""
    yol = Path(kok, "scripts", "siparis_yeni", "girdi.py")
    spec = importlib.util.spec_from_file_location("siparis_girdi", yol)
    G = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(yol.parent))
    try:
        spec.loader.exec_module(G)
    except FileNotFoundError:
        return ["siparis girdisi yok"]
    finally:
        sys.path.remove(str(yol.parent))
    if not all(hasattr(G, a) for a in ("ana_teslim", "ANA_KISI", "acik")):
        return ["siparis sistemi bu ilan turunu tanimiyor"]
    kotu = []
    if G.ana_teslim(lid) != "baski":
        kotu.append("ilan numarasi siparis tablosunda baski olarak yok")
    if not G.acik("ana_ilan_acik"):
        kotu.append("siparis anahtari kapali")
    if [a for k in G.ANA_KISI for a in k] + [G.MESAJ_ALAN.casefold()] != [q["question_text"].casefold() for q in PLAN["sorular"]]:
        kotu.append("soru adlari siparis sistemindekiyle ayni degil")
    return kotu


def yayin(api, shop, lid, ref, out, d=None, durum_yol=None):
    canli = {str(x.get("rank")): x.get("listing_image_id") for x in gorseller(api.get(f"/listings/{lid}", params={"includes": "images"}))}
    if (d or {}).get("gorsel") != ozetler() or d.get("kimlik") != canli or set(ozetler().values()) & set(PLAN["kullanilmaz"]):
        dur("taslaktaki gorseller plandaki (son onayli) gorseller degil; once --mod gorsel")
    if E.metin_yasak_kapisi("PATCH", f"/shops/{shop}/listings/{lid}", data=yayin_govde(), mod="ENGEL"):
        dur("yayin metninde yasak ya da baglamli ifade var")
    kotu = siparis_hazir(lid)
    if kotu:
        dur(f"siparis sistemi hazir degil: {kotu}; yayin yok")
    if ayni_baslik(api, shop, PLAN["baslik"]) != [(str(lid), "draft")]:
        dur("bu baslikta tek taslak yok; yayin yok")
    if not kontrol_yaz(api, shop, lid, ref, "draft", out):
        dur("taslak kontrolu temiz degil; yayin yok")
    if api.remaining is None or int(api.remaining) < 35 + E.KOTA_SINIRI:
        dur(f"kalan kota {api.remaining}")
    if durum_yol:                                        # PATCH'ten ONCE: yayin istegi gitmis ilani taslak bekcisi sonradan kapatmaz
        durum_yaz(durum_yol, dict(d, yayin_deneme=True))
    api.lid, api.yayin_izni = str(lid), True
    try:
        with E.artwork_kabul():
            api.patch(f"/shops/{shop}/listings/{lid}", yayin_govde())
    except SystemExit as e:
        if durum_yol and E.istek_islenmedi(e):
            durum_yaz(durum_yol, d)
        raise
    finally:
        api.yayin_izni = False
    return kontrol_yaz(api, shop, lid, ref, "active", out, ad="YAYIN.json", film=False)      # film yayindan sonra --mod canli ile eklenir


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mod", required=True, choices=["oku", "taslak", "gorsel", "canli", "kontrol", "yayin"])
    ap.add_argument("--confirm", default="")
    ap.add_argument("--medya", default="_medya")
    ap.add_argument("--durum", default="_work/DURUM.json")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    if a.confirm != ONAY.get(a.mod, a.confirm):
        dur(f"--mod {a.mod} icin --confirm {ONAY[a.mod]}")
    key, sec, shop = (os.environ[k] for k in ("ETSY_API_KEY", "ETSY_SHARED_SECRET", "ETSY_SHOP_ID"))
    E.mask(key)
    E.mask(sec)
    store = E.TokenStore(os.environ["TOKEN_FILE"], key, sec)
    if store.needs_refresh():
        store.refresh()
    api = Istemci(store)
    ref = referans(api, shop)
    if ref["sira"] != [x[:2] for x in beklenen_secenek(ref)]:
        E.log(f"::warning::referans secenek sirasi plandan farkli: {ref['sira'][:8]}")
    kaydet(a.out, "REFERANS.json", ref)
    E.log(f"REFERANS {PLAN['referans']} PASS: {len(PLAN['boylar'])} boy x {len(PLAN['renkler'])} renk fiyat ayni | ozellik {({k: v['values'] for k, v in ref['ozellik'].items()})} | kota {api.remaining}")
    if a.mod in ("taslak", "gorsel"):
        d = durum_oku(a.durum)
        with E.taslak_bekcisi(api, shop, d.get("listing_id"), kapat=not d.get("yayin_deneme")):
            return 0 if dict(taslak=taslak, gorsel=gorsel)[a.mod](api, shop, ref, a.medya, a.durum, a.out) else 1
    if a.mod == "canli":
        return 0 if canli(api, shop, ref, a.medya, a.durum, a.out) else 1
    if a.mod == "oku":
        ayni = ayni_baslik(api, shop, PLAN["baslik"])
        E.log(f"ayni baslikli ilan: {ayni or 'yok'}")
        return 0
    if not Path(a.durum).is_file():
        dur("durum dosyasi yok: taslak acilmamis")
    lid = str(json.loads(Path(a.durum).read_text(encoding="utf-8"))["listing_id"])
    if a.mod == "yayin":
        return 0 if yayin(api, shop, lid, ref, a.out, durum_oku(a.durum), a.durum) else 1
    durum = api.get(f"/listings/{lid}").get("state")
    return 0 if kontrol_yaz(api, shop, lid, ref, durum if durum == "active" else "draft", a.out) else 1


if __name__ == "__main__":
    sys.exit(main())
