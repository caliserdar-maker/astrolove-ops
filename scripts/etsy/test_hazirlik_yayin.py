#!/usr/bin/env python3
"""hazirlik_yayin testi: ag KAPALI, gercek istemci (etsy_common), sahte magaza. Kullanim: python3 scripts/etsy/test_hazirlik_yayin.py"""
import copy
import html
import json
import os
import re
import socket
import sys
import tempfile
from pathlib import Path


def _ag_yok(*a, **k):
    raise AssertionError("gercek ag acilmaya calisildi")


socket.socket.connect = _ag_yok
socket.create_connection = _ag_yok
sys.path.insert(0, str(Path(__file__).resolve().parent))
import hazirlik_yayin as K  # noqa: E402

E, H = K.E, K.H
E.mask = lambda v: None
E.time.sleep = K.time.sleep = lambda n: None
os.environ.update(ETSY_API_KEY="k", ETSY_SHARED_SECRET="s", ETSY_SHOP_ID="1", TOKEN_FILE="yok")
D, P, YENI = K.DENEME, K.POSTER_TANIM, 1546514302363
SET, MUG, DIJ = "4647261837", "4600000001", "4600000002"
HATA = []


def kontrol(ad, ok):
    print(("PASS " if ok else "FAIL ") + ad)
    if not ok:
        HATA.append(ad)


class Yanit:
    def __init__(self, j, kota, kod=200):
        self.j, self.status_code, self.text, self.headers = j, kod, json.dumps(j), {"x-remaining-today": str(kota)}

    def json(self):
        return copy.deepcopy(self.j)


class Token:
    api_key_header, access_token = "k", "t"

    def __init__(self, *a):
        pass

    def needs_refresh(self):
        return False


class Sahte:
    """Ilanin suresi, bagli oldugu tanimdan hesaplanir (Etsy gibi). kod/islendi: PUT cevabi; bozan(self): PUT ile gelen yan etki; bayat: PUT'tan sonra eski kalan ilk N okuma."""
    def __init__(self, kota=900, kod=200, islendi=True, bozan=None, bayat=0, kopuk=0, put_kop=False):
        self.put_kop = put_kop
        self.bag_gorsel = [dict(property_id=200, value_id=1, image_id=7)]
        self.kota, self.kod, self.islendi, self.bozan, self.bayat, self.kopuk = kota, kod, islendi, bozan, bayat, kopuk
        self.yazim, self.eski, self.gets = [], None, 0
        self.tanim = {YENI: ["made_to_order", 5, 10], 11: ["made_to_order", 5, 7], P: ["made_to_order", 4, 7], 12: ["ready_to_ship", 1, 3]}
        self.bag = {**{k: P for k in K.hedefler()}, SET: YENI, MUG: 11}
        self.durum = {**{k: "active" for k in self.bag}, MUG: "draft", DIJ: "active"}
        self.ek = {}
        self.inv = dict(products=[dict(product_id=n, sku="S1" if n == 0 else "", is_deleted=False, property_values=[
            dict(property_id=513, property_name="Size", scale_id=None, scale_name=None, value_ids=[100 + n // 2], values=[html.escape(["8×10\"", "A4"][n // 2])]),
            dict(property_id=200, property_name="Primary color", scale_id=None, scale_name=None, value_ids=[n % 2 + 1], values=[["Blue", "Black"][n % 2]])],
            offerings=[dict(offering_id=n, is_deleted=False, is_enabled=n != 3, quantity=999 - n, price=dict(amount=3749 + 500 * (n // 2), divisor=100), readiness_state_id=P)]) for n in range(4)],
            price_on_property=[513], quantity_on_property=[], sku_on_property=[513, 200], readiness_state_on_property=[])

    def ilan(self, k):
        t = self.tanim.get(self.bag.get(k), [None, None, None])
        return dict(dict(listing_id=int(k), shop_id=1, state=self.durum[k], title=f"T &amp; {k}", description="d", tags=["a"], materials=[], quantity=999, price=dict(amount=3749, divisor=100), views=self.gets,
                         updated_timestamp=self.kota, listing_type="physical" if k in self.bag else "download", processing_min=t[1], processing_max=t[2], shipping_profile_id=9), **self.ek.get(k, {}))

    def hal(self):
        return copy.deepcopy((self.tanim, self.bag, self.inv))

    def oku(self, yol, params):
        if yol == "/shops/1/readiness-state-definitions":
            r = [dict(readiness_state_id=n, readiness_state=t, min_processing_days=a, max_processing_days=b) for n, (t, a, b) in self.tanim.items()]
            return dict(count=len(r), results=r)
        if yol == "/shops/1/listings":
            r = [self.ilan(k) for k in self.durum if self.durum[k] == params["state"]]
            return dict(count=len(r) + getattr(self, "fazla", 0), results=r[params["offset"]:params["offset"] + params["limit"]])
        if yol == f"/listings/{D}":
            o = [p["offerings"][0] for p in self.inv["products"]] or [dict(price=0, quantity=0)]        # Etsy gibi: ilan fiyati / adedi envanterden
            return dict(dict(self.ilan(D), price=min((x["price"] for x in o), key=lambda f: f["amount"] / f["divisor"] if f else 0), quantity=sum(x["quantity"] for x in o)), **self.ek.get(D, {}))
        if yol == f"/listings/{D}/inventory":
            return self.inv
        s = f"/shops/1/listings/{D}/"
        return {f"/listings/{D}/personalization": dict(personalization_questions=[1]), f"/listings/{D}/videos": dict(results=[]), s + "properties": dict(results=[2]),
                s + "variation-images": dict(results=self.bag_gorsel), s + "files": dict(results=[])}[yol]

    def request(self, method, url, params=None, data=None, json=None, headers=None, timeout=None):
        yol = url.replace(E.API, "")
        self.kota -= 1
        if method == "GET":
            self.gets += 1
            if self.yazim and self.kopuk:
                self.kopuk -= 1
                raise E.requests.exceptions.ConnectionError("koptu")
            if self.yazim and self.bayat:
                self.bayat -= 1
                simdi, (self.tanim, self.bag, self.inv) = self.hal(), copy.deepcopy(self.eski)
                try:
                    return Yanit(copy.deepcopy(self.oku(yol, params)), self.kota)
                finally:
                    self.tanim, self.bag, self.inv = simdi
            return Yanit(self.oku(yol, params), self.kota)
        assert method == "PUT" and params is None, (method, yol)
        self.eski = self.hal()
        self.yazim.append((yol, data, json))
        if self.islendi:
            if yol == f"/listings/{D}/inventory":
                assert set(json) == {"products", "price_on_property", "quantity_on_property", "sku_on_property"}
                yeni = []
                for n, p in enumerate(json["products"]):
                    assert set(p) == {"sku", "property_values", "offerings"} and all(v["value_ids"] and v["values"] and "scale_id" not in v for v in p["property_values"])
                    o = p["offerings"][0]
                    yeni.append(dict(product_id=900 + n, sku=p["sku"], is_deleted=False, property_values=[dict(v, scale_id=None, scale_name=None, values=[html.escape(x) for x in v["values"]]) for v in p["property_values"]],
                                     offerings=[dict(offering_id=900 + n, is_deleted=False, is_enabled=o["is_enabled"], quantity=o["quantity"], price=dict(amount=round(o["price"] * 100), divisor=100), readiness_state_id=o["readiness_state_id"])]))
                self.inv = dict(products=yeni, readiness_state_on_property=[], **{k: v for k, v in json.items() if k != "products"})
                self.bag[D] = yeni[0]["offerings"][0]["readiness_state_id"]
            else:
                m = re.fullmatch(r"/shops/1/readiness-state-definitions/(\d+)", yol)
                assert m and data["processing_time_unit"] == "days"
                self.tanim[int(m[1])] = [data["readiness_state"], data["min_processing_time"], data["max_processing_time"]]
        if self.bozan:
            self.bozan(self)
        if self.put_kop:
            raise E.requests.exceptions.ReadTimeout("koptu")
        return Yanit({"ok": 1} if self.kod == 200 else dict(error="x"), self.kota, self.kod)


def kos(s, mod, confirm=None, yedek=None):
    if yedek is None:
        yedek = YEDEK if mod in ("dene", "tanim") else ""
    E.requests.request, E.requests.post, E.TokenStore = s.request, _ag_yok, Token
    s.out = Path(tempfile.mkdtemp())
    try:
        return K.main(["--mod", mod, "--out", str(s.out), "--yedek", str(yedek), "--confirm", K.CONFIRM.get(mod, "") if confirm is None else confirm])
    except SystemExit as e:
        return str(e.code)


def sure(s):
    return {k: s.tanim[v][1:] for k, v in s.bag.items()}


def sade(s):
    return [(p["sku"], p["property_values"], [{k: v for k, v in o.items() if k not in ("offering_id", "readiness_state_id")} for o in p["offerings"]]) for p in s.inv["products"]]


H91 = K.hedefler()
s = Sahte()
YEDEK = Path(tempfile.mkdtemp(), "y.json")
E.requests.request, E.TokenStore = s.request, Token
YEDEK.write_text(json.dumps(K.L_.oku(K.Istemci(Token()), "1", D)))
s = Sahte()
r = kos(s, "kuru")
kontrol(f"kuru PASS, yazim yok ({s.gets} okuma); hedef 91", r == 0 and not s.yazim and len(H91) == 91 and (s.out / "PLAN.json").is_file())
# --- normal sira: dene -> tanim, sonra geri
s0 = Sahte()
r = kos(s, "tanim")
kontrol("deneme yapilmadan tanim DUR", "deneme ilani henuz" in str(r) and not s.yazim)
r = kos(s, "dene")
kontrol("dene: yalniz deneme ilani 5-10; fiyat, boy, renk, SKU, adet, kapali secenek, deger numaralari ayni", r == 0 and [y for y, _, _ in s.yazim] == [f"/listings/{D}/inventory"] and sade(s) == sade(s0)
        and {k for k, v in sure(s).items() if v == [5, 10]} == {D, SET} and {p["offerings"][0]["readiness_state_id"] for p in s.inv["products"]} == {YENI})
yedek = s.out / "ONCE_DENEME.json"
kontrol("dene: magaza yedegi yazildi", len(json.loads((s.out / "ONCE_MAGAZA.json").read_text())["ilanlar"]) == 94)
kontrol("dene: yedekte eski tanim var", {p["offerings"][0]["readiness_state_id"] for p in json.loads((s.out / "ONCE_DENEME.json").read_text())["envanter"]["products"]} == {P})
kontrol("ikinci dene yazmaz", kos(s, "dene", yedek=yedek) == 0 and "--yedek" in str(kos(s, "dene", yedek="")) and len(s.yazim) == 1)
kontrol("kuru ara halde de PASS", kos(s, "kuru") == 0)
k0 = s.kota
r = kos(s, "tanim")
kontrol(f"tanim: TEK istekle 91 poster 5-10, baska ilan / tanim ayni ({k0 - s.kota} istek)", r == 0 and len(s.yazim) == 2 and s.yazim[1] == (f"/shops/1/readiness-state-definitions/{P}", H.tanim_govde((5, 10)), None)
        and all(sure(s)[k] == [5, 10] for k in H91) and s.tanim == {**s0.tanim, P: ["made_to_order", 5, 10]} and sure(s)[MUG] == [5, 7])
kontrol("tanim sonrasi: kuru PASS, ikinci tanim yazmaz, dene yedeksiz DUR, yedekle ZATEN (yazmaz)", kos(s, "kuru") == 0 and kos(s, "tanim") == 0 and str(kos(s, "dene", yedek="")).startswith("DUR") and kos(s, "dene") == 0 and len(s.yazim) == 2)
kontrol("tanim sonrasi setlerin tanimi degismez (tanim_bul poster tanimini secmez)", H.tanim_bul({k: tuple(v) for k, v in s.tanim.items()}, (5, 10)) == YENI)
r = kos(s, "tanim-geri")
kontrol("tanim-geri: 90 poster 4-7", r == 0 and s.tanim == s0.tanim and sum(v == [4, 7] for v in sure(s).values()) == 90)
r = kos(s, "dene-geri", yedek=yedek)
kontrol("dene-geri: deneme ilani da eski tanimda, magaza bastaki halde", r == 0 and (s.tanim, s.bag, sade(s)) == (s0.tanim, s0.bag, sade(s0)) and len(s.yazim) == 4)


def denenmis(**k):
    x = Sahte(**k)
    x.bag[D] = YENI
    for p in x.inv["products"]:
        p["offerings"][0]["readiness_state_id"] = YENI
    return x


# --- bilinen FAIL: yazimdan once durur
for ad, boz in {"hedef disi yayindaki ilan 4-7": lambda s: s.bag.update({SET: P}), "hedef disi taslak 4-7": lambda s: s.bag.update({MUG: P}), "hedef ilan yayinda degil": lambda s: s.durum.update({sorted(H91)[0]: "inactive"}),
                "hedef ilan magazada yok": lambda s: s.durum.pop(sorted(H91)[3]), "hedef ilan baska surede": lambda s: s.bag.update({sorted(H91)[5]: 11}), "liste kesik": lambda s: setattr(s, "fazla", 1),
                "5-10 tanimi yok": lambda s: (s.tanim.pop(YENI), s.bag.pop(SET)), "poster tanimi baska surede": lambda s: s.tanim.update({P: ["made_to_order", 3, 7]}),
                "ikinci bir 4-7 tanimi": lambda s: s.tanim.update({99: ["made_to_order", 4, 7]}), "kota az": lambda s: setattr(s, "kota", 80)}.items():
    for mod, kur in (("dene", Sahte), ("tanim", denenmis)):
        s = kur()
        boz(s)
        r = kos(s, mod)
        kontrol(f"{mod}, {ad}: DUR, yazim yok", str(r).startswith("DUR") and not s.yazim)
for ad, boz in {"tek ama yabanci tanim": lambda s: [p["offerings"][0].update(readiness_state_id=11) for p in s.inv["products"]], "karisik tanim": lambda s: s.inv["products"][0]["offerings"][0].update(readiness_state_id=11), "sure secenege bagli": lambda s: s.inv.update(readiness_state_on_property=[513]),
                "iki teklif": lambda s: s.inv["products"][0]["offerings"].append(dict(s.inv["products"][0]["offerings"][0])), "envanter bos": lambda s: s.inv.update(products=[]),
                "ilan baska magazanin": lambda s: s.ek.update({D: dict(shop_id=2)})}.items():
    s = Sahte()
    boz(s)
    r = kos(s, "dene")
    kontrol(f"dene, {ad}: DUR, yazim yok", str(r).startswith("DUR") and not s.yazim)
for mod in K.CONFIRM:
    s = Sahte()
    kontrol(f"{mod}: confirm yanlis, istek yok", str(kos(s, mod, "x")).startswith("DUR") and not s.gets)
# --- cevap / geri okuma halleri
for ad, k in {"yazim cevabi zaman asimi ama islendi": dict(put_kop=True), "cevap 500 ama islendi": dict(kod=500), "bayat okuma": dict(bayat=4), "okuma koptu": dict(kopuk=3)}.items():
    kontrol(f"dene, {ad}: geri okuma PASS", kos(Sahte(**k), "dene") == 0)
    kontrol(f"tanim, {ad}: geri okuma PASS", kos(denenmis(**k), "tanim") == 0)
s = denenmis(kod=409, islendi=False)
r = kos(s, "tanim")
kontrol("tanim, Etsy reddetti: acik soylenir, tek gonderim, magaza ayni", "reddetti" in str(r) and len(s.yazim) == 1 and s.tanim == s0.tanim)
kontrol("dene, Etsy reddetti: FAIL", "geri okuma FAIL" in str(kos(Sahte(kod=400, islendi=False), "dene")))
for ad, boz in {"renk-gorsel bagi koptu": lambda s: s.bag_gorsel.clear(), "SKU bagi degisti": lambda s: s.inv.update(sku_on_property=[]), "fiyat degisti": lambda s: s.inv["products"][2]["offerings"][0].update(price=dict(amount=1, divisor=1)), "deger numarasi degisti": lambda s: s.inv["products"][2]["property_values"][0].update(value_ids=[5]),
                "sira degisti": lambda s: s.inv["products"].reverse(), "kapali secenek acildi": lambda s: s.inv["products"][3]["offerings"][0].update(is_enabled=True), "ilan kapandi": lambda s: s.durum.update({D: "inactive"}),
                "metin degisti": lambda s: s.ek.update({D: dict(description="x")}), "kargo degisti": lambda s: s.ek.update({D: dict(shipping_profile_id=1)}), "ilan suresi eski kaldi": lambda s: s.ek.update({D: dict(processing_max=7)})}.items():
    kontrol(f"dene, yazimdan sonra {ad}: FAIL", "geri okuma FAIL" in str(kos(Sahte(bozan=boz), "dene")))
for ad, boz in {"baska tanim degisti": lambda s: s.tanim[11].__setitem__(2, 9), "bir posterin suresi eski": lambda s: s.ek.update({sorted(H91)[1]: dict(processing_max=7)}), "baska ilanin suresi degisti": lambda s: s.bag.update({MUG: 12}),
                "bir ilanin fiyati degisti": lambda s: s.ek.update({SET: dict(price=dict(amount=1, divisor=1))}), "bir ilan kapandi": lambda s: s.durum.update({SET: "inactive"})}.items():
    kontrol(f"tanim, yazimdan sonra {ad}: FAIL", "geri okuma FAIL" in str(kos(denenmis(bozan=boz), "tanim")))
s = denenmis(put_kop=True, islendi=False)
r = kos(s, "tanim")
kontrol("tanim, yazim cevabi zaman asimi ve islenmedi: geri okuma FAIL, geri donus yazili", "geri okuma FAIL" in str(r) and "tanim-geri" in str(r) and (s.out / "SONRA_MAGAZA.json").is_file())
# --- geri donus, ihtiyac duyulan hallerde
for ad, boz in {"bir poster eski surede okunuyor": lambda s: s.ek.update({sorted(H91)[1]: dict(processing_min=4, processing_max=7)}), "bir poster kapandi": lambda s: s.durum.update({sorted(H91)[2]: "sold_out"}),
                "ikinci bir 4-7 tanimi acilmis": lambda s: s.tanim.update({99: ["made_to_order", 4, 7]}), "oteki 5-10 tanimi kalkmis": lambda s: (s.tanim.pop(YENI), s.bag.update({SET: 11, D: 11}))}.items():
    s = denenmis()
    kos(s, "tanim")
    boz(s)
    r = kos(s, "tanim-geri")
    kontrol(f"tanim-geri, {ad}: calisir", r == 0 and s.tanim[P] == ["made_to_order", 4, 7])
s = denenmis()
s.tanim.pop(P)
kontrol("tanim-geri, ortak tanim yok: DUR", str(kos(s, "tanim-geri")).startswith("DUR") and not s.yazim)
for ad, boz in {"fiyat bozulmus": lambda s: s.inv["products"][2]["offerings"][0].update(price=dict(amount=100, divisor=100)), "secenek eksilmis": lambda s: s.inv["products"].pop(),
                "ilan kapanmis": lambda s: s.durum.update({D: "inactive"})}.items():
    s = Sahte(bozan=boz)
    r, y = kos(s, "dene"), s.out / "ONCE_DENEME.json"
    s.bozan = None
    r2 = kos(s, "dene-geri", yedek=y)
    kontrol(f"dene FAIL ({ad}) sonrasi dene-geri: envanter yedekteki halde", "FAIL" in str(r) and r2 == 0 and sade(s) == sade(Sahte()) and s.bag[D] == P)
s = Sahte(bozan=lambda s: s.bag_gorsel.clear())
kos(s, "dene")
y, s.bozan = s.out / "ONCE_DENEME.json", None
kontrol("dene-geri, renk-gorsel bagi kopuk kaldi: FAIL (gizlenmez)", "renk_gorsel" in str(kos(s, "dene-geri", yedek=y)))
s = denenmis()
kontrol("dene-geri: yedek yok / yazimdan sonraki hal: DUR, istek yok", str(kos(s, "dene-geri")).startswith("DUR") and not s.gets and kos(s, "kuru") == 0 and "yedek deneme ilaninin" in str(kos(s, "dene-geri", yedek=s.out / "ONCE_DENEME.json")) and not s.yazim)
s = denenmis()
s.ek[D] = dict(processing_min=4, processing_max=7)
kontrol("ikinci dene, ilan suresi hala eski: PASS demez", str(kos(s, "dene", yedek=YEDEK)).startswith("DUR") and not s.yazim)
B = Path(tempfile.mkdtemp(), "b.json")
B.write_text(YEDEK.read_text().replace(D, SET))
s = denenmis()
kontrol("dene-geri: baska ilanin yedegi DUR", "yedek deneme ilaninin" in str(kos(s, "dene-geri", yedek=B)) and not s.yazim)
s.durum[D] = "draft"
kontrol("dene-geri: ilan taslaksa yazmaz", "taslak" in str(kos(s, "dene-geri", yedek=YEDEK)) and not s.yazim)
s = denenmis()
kontrol("tanim: yedek yok DUR, istek yok", "--yedek" in str(kos(s, "tanim", yedek="")) and not s.gets)
for ad, boz in {"fiyat bozuk": lambda s: s.inv["products"][2]["offerings"][0].update(price=dict(amount=100, divisor=100)), "renk-gorsel bagi kopuk": lambda s: s.bag_gorsel.clear()}.items():
    s = denenmis()
    boz(s)
    kontrol(f"bozuk biten deneme ({ad}): ikinci dene de tanim da DUR, yazim yok", all("yedege gore farkli" in str(kos(s, m, yedek=YEDEK)) for m in ("dene", "tanim")) and not s.yazim)
s = denenmis()
s.inv["products"][0]["offerings"][0]["quantity"] -= 1
kontrol("tanim: arada satis (stok 1 azaldi) engel degil", kos(s, "tanim") == 0)
for ad, boz in {"sure secenege bagli": lambda s: s.inv.update(readiness_state_on_property=[513]), "tanimsiz teklif": lambda s: s.inv["products"][0]["offerings"][0].update(readiness_state_id=None), "silinmis urun": lambda s: s.inv["products"][0].update(is_deleted=True),
                "envanter bos": lambda s: s.inv.update(products=[]), "en ucuz fiyat bozuk": lambda s: s.inv["products"][0]["offerings"][0].update(price=dict(amount=100, divisor=100))}.items():
    s = denenmis()
    boz(s)
    r = kos(s, "dene-geri", yedek=YEDEK)
    kontrol(f"dene-geri, canli envanter bozuk ({ad}): ilk kosuda duzelir", r == 0 and sade(s) == sade(Sahte()) and s.bag[D] == P and (s.out / "GERI_ONCESI_DENEME.json").is_file())
s = denenmis()
s.tanim[P] = ["made_to_order", 4, 7]
kontrol("tanim-geri: tanim 4-7 okunsa da yazar (bayat okuma olabilir)", kos(s, "tanim-geri") == 0 and len(s.yazim) == 1)
s = Sahte()
kontrol("dene-geri: 4-7 okunsa da yazar", kos(s, "dene-geri", yedek=YEDEK) == 0 and len(s.yazim) == 1)
s = denenmis()
kos(s, "tanim")
s.fazla = 1
r = kos(s, "tanim-geri")
kontrol("tanim-geri, magaza listesi kesik: yine yazar, sonuc FAIL diye soylenir", "geri okuma FAIL" in str(r) and s.tanim[P][1:] == [4, 7])
s = denenmis()
kos(s, "tanim")
s.bag[sorted(H91)[4]] = 12
kontrol("tanim sonrasi bir poster 1-3 ise kuru DUR", "5-10 olmaliydi" in str(kos(s, "kuru")))
s = Sahte(bozan=lambda s: s.bag_gorsel.clear())
kos(s, "dene")
s.bozan, s.yazim = None, []
r = kos(s, "dene-geri", yedek=YEDEK)
kontrol("bag koptu, dene-geri FAIL, ilan 4-7'ye dondu: ikinci dene DUR", "renk_gorsel" in str(r) and s.bag[D] == P and "yedege gore farkli" in str(kos(s, "dene")) and len(s.yazim) == 1)
for ad, ek in {"baslik": dict(title="X"), "aciklama": dict(description="X"), "kargo": dict(shipping_profile_id=8), "iade": dict(return_policy_id=8), "bolum": dict(shop_section_id=8)}.items():
    s = denenmis()
    s.ek[D] = ek
    kontrol(f"deneme sonrasi {ad} bozuk: dene ve tanim DUR, dene-geri yazar ama FAIL der", all("yedege gore farkli" in str(kos(s, m)) for m in ("dene", "tanim")) and not s.yazim and "geri okuma FAIL" in str(kos(s, "dene-geri", yedek=YEDEK)) and len(s.yazim) == 1)
kontrol("kuru + yedek: ayniysa PASS, bozuksa DUR", kos(Sahte(), "kuru", yedek=YEDEK) == 0 and "yedege gore farkli" in str(kos(s, "kuru", yedek=YEDEK)))
kontrol("dene: yedek yok DUR", "--yedek" in str(kos(Sahte(), "dene", yedek="")))
for m, y in (("tanim-geri", ""), ("dene-geri", YEDEK)):
    s = Sahte(kod=500, islendi=False)
    kontrol(f"{m}: istek hata verdi, okuma zaten 4-7: PASS degil", "BELIRSIZ" in str(kos(s, m, yedek=y)))
s = denenmis()
s.tanim[P] = ["made_to_order", 5, 7]
kontrol("tanim-geri: tanim beklenmedik degerde de geri yazar, yedek alanina bakmaz", kos(s, "tanim-geri", yedek=B) == 0 and s.tanim[P][1:] == [4, 7])
# --- izin listesi
s = Sahte()
E.requests.request = s.request
api = K.Istemci(Token())


def yasak(f):
    try:
        f()
    except SystemExit as e:
        return "YASAK" in str(e.code)
    return False


G = H.tanim_govde((5, 10))
api.izin = ("PUT", f"/shops/1/readiness-state-definitions/{P}", G, None)
kontrol("izin listesi: baska tanim, baska govde, PATCH, silme, POST, dosya, envanter YASAK", all(map(yasak, [
    lambda: api.put("/shops/1/readiness-state-definitions/11", G), lambda: api.put(f"/shops/1/readiness-state-definitions/{P}", H.tanim_govde((1, 2))), lambda: api.patch(f"/shops/1/listings/{D}", {"state": "active"}),
    lambda: api.delete(f"/shops/1/readiness-state-definitions/{P}"), lambda: api.post(f"/shops/1/readiness-state-definitions/{P}", G), lambda: api.post_file("/x", files={}), lambda: api.put_json(f"/listings/{D}/inventory", {})])) and not s.yazim)
print("FAIL " + str(HATA) if HATA else "HEPSI PASS")
sys.exit(1 if HATA else 0)
