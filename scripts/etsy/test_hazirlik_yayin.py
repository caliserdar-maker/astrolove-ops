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
D, P, Y = K.DENEME, K.POSTER_TANIM, K.SET_TANIM
SET, TAKVIM, KEDI, MUG, DIJ = "4647261837", "4647802592", "4647289776", "4600000001", "4600000002"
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
    """24 Ara 20:20'deki canli hal: 90 poster P (4-7); CANLI + TASLAK Y (5-10). Ilanin suresi bagli tanimdan hesaplanir; ayni degerde ikinci tanim 409 (kosu 51659722276).
    ret: {kacinci PUT: (kod, islendi mi)}; kop: cevabi kopan PUT'lar; bozan(self, n): PUT ile gelen yan etki; bayat: her PUT'tan sonra eski kalan ilk N okuma."""
    def __init__(self, kota=900, ret=None, bozan=None, bayat=0, kopuk=0, kop=()):
        self.bag_gorsel = [dict(property_id=200, value_id=1, image_id=7)]
        self.kota, self.ret, self.bozan, self.bayat, self.kopuk, self.kop = kota, ret or {}, bozan, bayat, kopuk, kop
        self.yazim, self.eski, self.gets, self.kalan_bayat = [], None, 0, 0
        self.tanim = {Y: ["made_to_order", 5, 10], 11: ["made_to_order", 5, 7], P: ["made_to_order", 4, 7], 12: ["ready_to_ship", 1, 3]}
        self.bag = {**{k: P for k in K.hedefler()}, **{k: Y for k in (*K.CANLI, *K.TASLAK)}, MUG: 11}
        self.durum = {**{k: "active" for k in self.bag}, **{k: "draft" for k in (*K.TASLAK, MUG)}, DIJ: "active"}
        self.ek = {}
        coklu = dict(products=[dict(product_id=n, sku="S1" if n == 0 else "", is_deleted=False, property_values=[
            dict(property_id=513, property_name="Size", scale_id=None, scale_name=None, value_ids=[100 + n // 2], values=[html.escape(["8×10\"", "A4"][n // 2])]),
            dict(property_id=200, property_name="Primary color", scale_id=None, scale_name=None, value_ids=[n % 2 + 1], values=[["Blue", "Black"][n % 2]])],
            offerings=[dict(offering_id=n, is_deleted=False, is_enabled=n != 3, quantity=999 - n, price=dict(amount=3749 + 500 * (n // 2), divisor=100), readiness_state_id=Y)]) for n in range(4)],
            price_on_property=[513], quantity_on_property=[], sku_on_property=[513, 200], readiness_state_on_property=[])
        tek = dict(products=[dict(product_id=1, sku="", is_deleted=False, property_values=[], offerings=[dict(offering_id=1, is_deleted=False, is_enabled=True, quantity=50, price=dict(amount=6249, divisor=100), readiness_state_id=Y)])],
                   price_on_property=[], quantity_on_property=[], sku_on_property=[], readiness_state_on_property=[])
        self.invs = {k: copy.deepcopy(tek if k == TAKVIM else coklu) for k in (*K.CANLI, *K.TASLAK)}

    @property
    def inv(self):
        return self.invs[D]

    def ilan(self, k):
        t = self.tanim.get(self.bag.get(k), [None, None, None])
        return dict(dict(listing_id=int(k), shop_id=1, state=self.durum[k], title=f"T &amp; {k}", description="d", tags=["a"], materials=[], quantity=999, price=dict(amount=3749, divisor=100), views=self.gets,
                         updated_timestamp=self.kota, listing_type="physical" if k in self.bag else "download", processing_min=t[1], processing_max=t[2], shipping_profile_id=9), **self.ek.get(k, {}))

    def hal(self):
        return copy.deepcopy((self.tanim, self.bag, self.invs))

    def oku(self, yol, params):
        if yol == "/shops/1/readiness-state-definitions":
            r = [dict(readiness_state_id=n, readiness_state=t, min_processing_days=a, max_processing_days=b) for n, (t, a, b) in self.tanim.items()]
            return dict(count=len(r), results=r)
        if yol == "/shops/1/listings":
            r = [self.ilan(k) for k in self.durum if self.durum[k] == params["state"]]
            return dict(count=len(r) + getattr(self, "fazla", 0), results=r[params["offset"]:params["offset"] + params["limit"]])
        lid = next(k for k in self.invs if k in yol)
        if yol == f"/listings/{lid}":
            o = [p["offerings"][0] for p in self.invs[lid]["products"]] or [dict(price=0, quantity=0)]        # Etsy gibi: ilan fiyati / adedi envanterden
            return dict(dict(self.ilan(lid), price=min((x["price"] for x in o), key=lambda f: f["amount"] / f["divisor"] if f else 0), quantity=sum(x["quantity"] for x in o)), **self.ek.get(lid, {}))
        if yol == f"/listings/{lid}/inventory":
            return self.invs[lid]
        s = f"/shops/1/listings/{lid}/"
        return {f"/listings/{lid}/personalization": dict(personalization_questions=[1]), f"/listings/{lid}/videos": dict(results=[]), s + "properties": dict(results=[2]),
                s + "variation-images": dict(results=self.bag_gorsel), s + "files": dict(results=[])}[yol]

    def request(self, method, url, params=None, data=None, json=None, headers=None, timeout=None):
        yol = url.replace(E.API, "")
        self.kota -= 1
        if method == "GET":
            self.gets += 1
            if self.yazim and self.kopuk:
                self.kopuk -= 1
                raise E.requests.exceptions.ConnectionError("koptu")
            if self.kalan_bayat:
                self.kalan_bayat -= 1
                simdi, (self.tanim, self.bag, self.invs) = self.hal(), copy.deepcopy(self.eski)
                try:
                    return Yanit(copy.deepcopy(self.oku(yol, params)), self.kota)
                finally:
                    self.tanim, self.bag, self.invs = simdi
            return Yanit(self.oku(yol, params), self.kota)
        assert method == "PUT" and params is None, (method, yol)
        self.eski = self.hal()
        self.yazim.append((yol, data, json))
        n, self.kalan_bayat = len(self.yazim), self.bayat
        kod, islendi = self.ret.get(n, (200, True))
        m = re.fullmatch(r"/shops/1/readiness-state-definitions/(\d+)", yol)
        if m and islendi and [k for k, v in self.tanim.items() if k != int(m[1]) and v == [data["readiness_state"], data["min_processing_time"], data["max_processing_time"]]]:
            kod, islendi = 409, False
        if m and max(data["min_processing_time"], data["max_processing_time"]) > 10:        # "Value must be <= 10" (kosu 51758818869)
            kod, islendi = 400, False
        if islendi:
            if not m:
                lid = yol.split("/")[2]
                assert yol == f"/listings/{lid}/inventory" and lid in self.invs
                assert set(json) == {"products", "price_on_property", "quantity_on_property", "sku_on_property"}
                yeni = []
                for i, p in enumerate(json["products"]):
                    assert set(p) == {"sku", "property_values", "offerings"} and all(v["value_ids"] and v["values"] and "scale_id" not in v for v in p["property_values"])
                    o = p["offerings"][0]
                    yeni.append(dict(product_id=900 + i, sku=p["sku"], is_deleted=False, property_values=[dict(v, scale_id=None, scale_name=None, values=[html.escape(x) for x in v["values"]]) for v in p["property_values"]],
                                     offerings=[dict(offering_id=900 + i, is_deleted=False, is_enabled=o["is_enabled"], quantity=o["quantity"], price=dict(amount=round(o["price"] * 100), divisor=100), readiness_state_id=o["readiness_state_id"])]))
                self.invs[lid] = dict(products=yeni, readiness_state_on_property=[], **{k: v for k, v in json.items() if k != "products"})
                self.bag[lid] = yeni[0]["offerings"][0]["readiness_state_id"]
            else:
                assert data["processing_time_unit"] == "days"
                self.tanim[int(m[1])] = [data["readiness_state"], data["min_processing_time"], data["max_processing_time"]]
        if self.bozan:
            self.bozan(self, n)
        if n in self.kop:
            raise E.requests.exceptions.ReadTimeout("koptu")
        return Yanit({"ok": 1} if kod == 200 else dict(error="x"), self.kota, kod)


def kos(s, mod, confirm=None, yedek=""):
    E.requests.request, E.requests.post, E.TokenStore = s.request, _ag_yok, Token
    s.out = Path(tempfile.mkdtemp())
    try:
        return K.main(["--mod", mod, "--out", str(s.out), "--yedek", str(yedek), "--confirm", K.CONFIRM.get(mod, "") if confirm is None else confirm])
    except SystemExit as e:
        return str(e.code)


def sure(s):
    return {k: s.tanim[v][1:] for k, v in s.bag.items()}


def sade(s):
    return {k: [(p["sku"], p["property_values"], [{a: v for a, v in o.items() if a not in ("offering_id", "readiness_state_id")} for o in p["offerings"]]) for p in i["products"]] for k, i in s.invs.items()}


def hal(s):
    return s.tanim, s.bag, sade(s)


def yollar(s):
    return [y for y, _, _ in s.yazim]


def tanim_yol(n):
    return f"/shops/1/readiness-state-definitions/{n}"


H91, H90 = K.hedefler(), K.hedefler() - {D}
s0 = Sahte()
SON = {**{k: [5, 10] for k in (*H91, *K.CANLI)}, **{k: [6, 10] for k in K.TASLAK}, MUG: [5, 7]}
s = Sahte()
r = kos(s, "kuru")
kontrol(f"kuru PASS, yazim yok ({s.gets} okuma)", r == 0 and not s.yazim and len(H90) == 90 and all((s.out / f"GOVDE_{k}.json").is_file() for k in K.CANLI))
# --- normal sira, sonra geri
r = kos(s, "degis")
top = 900 - s.kota
kontrol(f"degis: 90 poster + 4 canli ilan 5-10, kedi / kopek 6-10, oteki ilan ve tanimlar ayni ({len(s.yazim)} yazim)", r == 0 and sure(s) == SON and sade(s) == sade(s0) and {k: v for k, v in s.tanim.items() if k not in (P, Y)} == {k: v for k, v in s0.tanim.items() if k not in (P, Y)})
kontrol("degis: sira set tanimi, poster tanimi, dort envanter; taslaga istek yok", yollar(s) == [tanim_yol(Y), tanim_yol(P), *(f"/listings/{k}/inventory" for k in K.CANLI)] and not set(K.CANLI) & set(K.TASLAK))
kontrol("degis: yedekler yazildi", len(json.loads((s.out / "ONCE_MAGAZA.json").read_text())["ilanlar"]) == len(s.durum) and all((s.out / f"ONCE_{k}.json").is_file() for k in K.CANLI))
kota = s.kota
kontrol("ikinci degis yazmaz, kuru PASS", kos(s, "degis") == 0 and len(s.yazim) == 6 and kos(s, "kuru") == 0)
s2 = Sahte()
kos(s2, "degis")
kontrol(f"degis istek sayisi {900 - s2.kota}: baslangic esigi geri donuse de yeter", 900 - s2.kota + K.GEREK_DEVAM <= K.GEREK and 900 - s2.kota + 10 <= K.GEREK_DEVAM)
kontrol("set araclari degis sonrasi posterlerin tanimini, oncesinde kendi tanimini secer", H.tanim_bul({k: tuple(v) for k, v in s.tanim.items()}, (5, 10)) == P and H.tanim_bul({k: tuple(v) for k, v in s0.tanim.items()}, (5, 10)) == Y)
r = kos(s, "degis-geri")
kontrol("degis-geri: magaza bastaki halde", r == 0 and hal(s) == hal(s0))
E.requests.request = s0.request
Y0 = K.L_.oku(K.Istemci(Token()), "1", D)
for p in Y0["envanter"]["products"]:
    p["offerings"][0]["readiness_state_id"] = P
YEDEK = Path(tempfile.mkdtemp(), "y.json")
YEDEK.write_text(json.dumps(Y0))
r = kos(s, "dene-geri", yedek=YEDEK)
kontrol("dene-geri: Taurus da eski tanimda", r == 0 and s.bag[D] == P and sade(s) == sade(s0) and s.tanim == s0.tanim)
# --- yazimdan once durur
for ad, boz in {"listede olmayan ilan 4-7": lambda s: s.bag.update({MUG: P}), "listede olmayan ilan 5-10": lambda s: s.bag.update({MUG: Y}), "poster yayinda degil": lambda s: s.durum.update({sorted(H90)[0]: "inactive"}), "poster magazada yok": lambda s: s.durum.pop(sorted(H90)[3]),
                "poster baska surede": lambda s: s.bag.update({sorted(H90)[5]: 11}), "set yayinda degil": lambda s: s.durum.update({SET: "draft"}), "kedi kapali": lambda s: s.durum.update({KEDI: "inactive"}), "kedi onceden yayinda": lambda s: s.durum.update({KEDI: "active"}), "liste kesik": lambda s: setattr(s, "fazla", 1),
                "set tanimi yok": lambda s: (s.tanim.pop(Y), [s.bag.pop(k) for k in (*K.CANLI, *K.TASLAK)]), "poster tanimi baska surede": lambda s: s.tanim.update({P: ["made_to_order", 3, 7]}), "set tanimi hazir urun": lambda s: s.tanim[Y].__setitem__(0, "ready_to_ship"),
                "kota az": lambda s: setattr(s, "kota", 230), "bir ilan yabanci tanima bagli": lambda s: [p["offerings"][0].update(readiness_state_id=11) for p in s.invs[SET]["products"]], "karisik tanim": lambda s: s.inv["products"][0]["offerings"][0].update(readiness_state_id=P),
                "sure secenege bagli": lambda s: s.inv.update(readiness_state_on_property=[513]), "iki teklif": lambda s: s.invs[TAKVIM]["products"][0]["offerings"].append(dict(s.invs[TAKVIM]["products"][0]["offerings"][0])), "envanter bos": lambda s: s.inv.update(products=[])}.items():
    s = Sahte()
    boz(s)
    r = kos(s, "degis")
    kontrol(f"degis, {ad}: DUR, yazim yok", str(r).startswith("DUR") and not s.yazim)
for mod in K.CONFIRM:
    s = Sahte()
    kontrol(f"{mod}: confirm yanlis, istek yok", str(kos(s, mod, "x")).startswith("DUR") and not s.gets)
# --- cevap / geri okuma halleri
for ad, k in {"cevaplar zaman asimi ama islendi": dict(kop=range(1, 7)), "cevaplar 500 ama islendi": dict(ret={n: (500, True) for n in range(1, 7)}), "bayat okuma": dict(bayat=4), "okuma koptu": dict(kopuk=3)}.items():
    s = Sahte(**k)
    kontrol(f"degis, {ad}: PASS", kos(s, "degis") == 0 and sure(s) == SON)
s = Sahte()
s.tanim[13] = ["made_to_order", 6, 10]
r = kos(s, "degis")
kontrol("6-10 zaten varsa: 1. adim reddedilir, hicbir sey degismez", str(r).startswith("tanim") and len(s.yazim) == 1 and s.bag == s0.bag and s.tanim[Y][1:] == [5, 10] and s.tanim[P][1:] == [4, 7])
for ad, v in {"409": (409, False), "400": (400, False)}.items():
    s = Sahte(ret={2: v})
    r = kos(s, "degis")
    kontrol(f"2. adim olmadi ({ad}): 1. adim geri alinir, magaza bastaki halde", "geri alindi" in str(r) and hal(s) == hal(s0) and yollar(s) == [tanim_yol(Y), tanim_yol(P), tanim_yol(Y)])
s = Sahte(ret={2: (400, False), 3: (400, False)})
r = kos(s, "degis")
kontrol("2. adim da geri alma da olmadi: acik soylenir; yeniden degis tamamlar", "GERI ALINAMADI" in str(r) and s.tanim[Y][1:] == [6, 10] and kos(s, "degis") == 0 and sure(s) == SON)
s = Sahte(ret={2: (400, False), 3: (400, False)})
kos(s, "degis")
kontrol("ayni yarim hal: degis-geri bastaki hale dondurur", kos(s, "degis-geri") == 0 and hal(s) == hal(s0))
for n in range(3, 7):
    s = Sahte(ret={n: (400, False)})
    r = kos(s, "degis")
    kontrol(f"{n}. yazim (envanter) reddedildi: FAIL; yeniden kosu yalniz kalanlari yazar", "geri okuma FAIL" in str(r) and all(sure(s)[k] == [5, 10] for k in H90) and kos(s, "degis") == 0 and sure(s) == SON and len(s.yazim) == 7)
    s = Sahte(ret={n: (400, False)})
    kos(s, "degis")
    kontrol(f"{n}. yazim reddedildi, degis-geri: bastaki hal", kos(s, "degis-geri") == 0 and hal(s) == hal(s0))
for ad, boz in {"renk-gorsel bagi koptu": lambda s: s.bag_gorsel.clear(), "SKU bagi degisti": lambda s: s.inv.update(sku_on_property=[]), "fiyat degisti": lambda s: s.inv["products"][2]["offerings"][0].update(price=dict(amount=1, divisor=1)), "sira degisti": lambda s: s.inv["products"].reverse(),
                "kapali secenek acildi": lambda s: s.inv["products"][3]["offerings"][0].update(is_enabled=True), "ilan kapandi": lambda s: s.durum.update({D: "inactive"}), "metin degisti": lambda s: s.ek.update({D: dict(description="x")}),
                "kargo degisti": lambda s: s.ek.update({D: dict(shipping_profile_id=1)}), "ilan suresi eski kaldi": lambda s: s.ek.update({D: dict(processing_max=11)})}.items():
    s = Sahte(bozan=lambda s, n, boz=boz: n == 6 and boz(s))
    kontrol(f"Taurus yaziminda {ad}: FAIL", f"{D} geri okuma FAIL" in str(kos(s, "degis")))
for ad, boz in {"baska tanim degisti": lambda s: s.tanim[11].__setitem__(2, 9), "bir posterin suresi eski": lambda s: s.ek.update({sorted(H90)[1]: dict(processing_max=7)}), "baska ilanin suresi degisti": lambda s: s.bag.update({MUG: 12}), "dijital ilanin fiyati degisti": lambda s: s.ek.update({DIJ: dict(price=1)}),
                "bir poster kapandi": lambda s: s.durum.update({sorted(H90)[2]: "inactive"}), "kedi yayina cikti": lambda s: s.durum.update({KEDI: "active"})}.items():
    kontrol(f"son yazimda {ad}: FAIL", str(kos(Sahte(bozan=lambda s, n, boz=boz: n == 6 and boz(s)), "degis")).startswith("DUR: geri okuma FAIL"))
# --- geri donus, ihtiyac duyulan hallerde
for ad, boz in {"bir poster kapandi": lambda s: s.durum.update({sorted(H90)[2]: "sold_out"}), "listede olmayan ilan 5-10": lambda s: s.bag.update({MUG: P}), "magaza listesi kesik": lambda s: setattr(s, "fazla", 1)}.items():
    s = Sahte()
    kos(s, "degis")
    boz(s)
    r = kos(s, "degis-geri")
    kontrol(f"degis-geri, {ad}: yine yazar", s.tanim == s0.tanim and all(s.bag[k] == Y for k in K.CANLI) and (r == 0 or "geri okuma FAIL" in str(r)))
s = Sahte()
kontrol("dene-geri: yedek yok / yanlis yedek DUR, istek yok", str(kos(s, "dene-geri")).startswith("DUR") and "yedek deneme ilaninin" in str(kos(s, "dene-geri", yedek=(YEDEK.with_name("b.json").write_text(YEDEK.read_text().replace(D, SET)), YEDEK.with_name("b.json"))[1])) and not s.gets)
kos(s, "degis")
n = len(s.yazim)
kontrol("dene-geri, posterler 5-10 iken DUR", "once degis-geri" in str(kos(s, "dene-geri", yedek=YEDEK)) and len(s.yazim) == n)
for ad, boz in {"tanimsiz teklif": lambda s: s.inv["products"][0]["offerings"][0].update(readiness_state_id=None), "envanter bos": lambda s: s.inv.update(products=[]), "fiyat bozuk": lambda s: s.inv["products"][0]["offerings"][0].update(price=dict(amount=100, divisor=100))}.items():
    s = Sahte()
    boz(s)
    kontrol(f"dene-geri, canli envanter bozuk ({ad}): duzelir", kos(s, "dene-geri", yedek=YEDEK) == 0 and sade(s) == sade(s0) and s.bag[D] == P)
s = Sahte()
s.durum[D] = "draft"
kontrol("dene-geri: ilan taslaksa yazmaz", "taslak" in str(kos(s, "dene-geri", yedek=YEDEK)) and not s.yazim)
s = Sahte(ret={1: (400, False)})
s.bag[D], s.invs[D] = P, copy.deepcopy(Y0["envanter"])
kontrol("dene-geri: istek hata verdi, okuma zaten 4-7: PASS degil", "BELIRSIZ" in str(kos(s, "dene-geri", yedek=YEDEK)))
# --- yarim kalmis isin devami ve geri donusun sinirlari
for ad, boz in {"kapali ikili set": lambda s: s.durum.update({SET: "inactive"}), "ikili setin envanteri bozuk": lambda s: s.invs[SET].update(products=[])}.items():
    s = Sahte()
    kos(s, "degis")
    boz(s)
    r = kos(s, "degis-geri")
    kontrol(f"degis-geri, {ad}: oburleri 4-7'de kalmaz", all(sure(s)[k] == [5, 10] for k in K.CANLI if k != SET) and ((r == 0 or "geri okuma" in str(r)) and sure(s)[SET] == [5, 10] if "kapali" in ad else SET in str(r)))
s = Sahte(ret={2: (400, False), 3: (400, False), 4: (400, False)})
kos(s, "degis")
r = kos(s, "degis-geri")
kontrol("yarim halden degis-geri reddedilirse posterler 5-10'a cevrilmez", "bu kosuda hicbir sey degismedi" in str(r) and len(s.yazim) == 4 and s.tanim[P][1:] == [4, 7])
s = Sahte(ret={6: (400, False)})
kos(s, "degis")
s.kota, s.durum[sorted(H90)[1]] = 135, "sold_out"
kontrol("yarim is: bir poster kapali ve kota 135 iken degis tamamlar", kos(s, "degis") == 0 and sure(s) == SON)
s = Sahte()
kos(s, "degis")
s.kota = 90
n = len(s.yazim)
kontrol("degis-geri: kota 120'nin altinda yazmaz", "kalan kota" in str(kos(s, "degis-geri")) and len(s.yazim) == n)
s = Sahte()
kos(s, "degis")
s.bag[KEDI], s.durum[KEDI] = P, "active"
for p in s.invs[KEDI]["products"]:
    p["offerings"][0]["readiness_state_id"] = P
kontrol("kedi sonradan ortak tanima baglanip yayina girdi: kuru PASS, degis-geri onu da 5-10'da tutar", kos(s, "kuru") == 0 and kos(s, "degis-geri") == 0 and sure(s)[KEDI] == [5, 10] and sure(s)[SET] == [5, 10])
s = Sahte()
kos(s, "degis")
s.bag[KEDI] = P
kos(s, "degis-geri")
kontrol("kedi hala taslaksa ona yazilmaz", f"/listings/{KEDI}/inventory" not in yollar(s))
s = Sahte()
s.durum[KEDI] = "active"
kontrol("kuru, kedi onceden yayinda: DUR", str(kos(s, "kuru")).startswith("DUR"))
s = Sahte()
kos(s, "degis")
s.durum[KEDI] = "active"
kontrol("degis sonrasi kedi 6-10'de yayina cikti: yeni kosu PASS demez", "yayinda ama sure" in str(kos(s, "degis")))
for kesik in (0, 1):
    s = Sahte()
    kos(s, "degis")
    s.bag[KEDI], s.durum[KEDI] = P, "active"
    for p in s.invs[KEDI]["products"]:
        p["offerings"][0]["readiness_state_id"] = P
    s.ret, s.fazla = {n: (400, False) for n in range(len(s.yazim) + 1, 99) if n - len(s.yazim) == 7}, kesik
    r = kos(s, "degis-geri")
    s.ret, s.fazla = {}, 0
    kontrol(f"degis-geri, yayindaki kedi (magaza listesi kesik {kesik}): reddedilince FAIL, yeniden kosu duzeltir", str(r).startswith("DUR") and kos(s, "degis-geri") == 0 and sure(s)[KEDI] == [5, 10])
kontrol("kullanilmayan bir tanim degisti: FAIL", "tanimlar" in str(kos(Sahte(bozan=lambda s, n: n == 6 and s.tanim[12].__setitem__(2, 9)), "degis")))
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
