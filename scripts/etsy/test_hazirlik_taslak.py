#!/usr/bin/env python3
"""hazirlik_taslak testi: ag KAPALI, gercek istemci (etsy_common), sahte requests, gercek dort plan. Kullanim: python3 scripts/etsy/test_hazirlik_taslak.py"""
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
import hazirlik_taslak as H  # noqa: E402

A, E = H.A, H.E
E.mask = lambda v: None
E.time.sleep = H.time.sleep = A.time.sleep = lambda n: None
os.environ.update(ETSY_API_KEY="k", ETSY_SHARED_SECRET="s", ETSY_SHOP_ID="1", TOKEN_FILE="yok")
P = {u: json.loads((H.PLAN_KOK / f"set_{u}.json").read_text(encoding="utf-8")) for u in H.ILAN}
ESKI, YENI = 1517641240112, 1600000000001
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
    """Yalniz bu aracin kullandigi uclar; baska her istek AssertionError. bayat: PUT'tan sonraki ilk N envanter okumasi eski."""
    def __init__(self, kota=988, kes=None, kod=400, bayat=0, islendi=False, yayina_cikar=None, bozan=None):
        self.kota, self.kes, self.kod, self.bayat, self.islendi, self.yayina_cikar, self.bozan = kota, kes, kod, bayat, islendi, yayina_cikar, bozan
        self.yazim, self.gets, self._eski, self.fazla, self.acan = [], 0, {}, 0, None
        d = lambda n, t, a, b: dict(shop_id=1, readiness_state_id=n, readiness_state=t, min_processing_days=a, max_processing_days=b)     # noqa: E731
        self.tanim = [d(ESKI, "made_to_order", 4, 7), d(11, "made_to_order", 5, 7), d(12, "ready_to_ship", 1, 3), d(13, "ready_to_ship", 5, 10)]
        self.ilan, self.inv = {}, {}
        for i, (u, lid) in enumerate(H.ILAN.items()):
            self.ilan[lid] = dict(listing_id=int(lid), state="draft", title=html.escape(P[u]["baslik"]), description="d", tags=["a"], materials=["ink"], shipping_profile_id=9, return_policy_id=8,
                                  shop_section_id=1, taxonomy_id=2, quantity=999, price=dict(amount=1, divisor=1), processing_min=4, processing_max=7)
            self.inv[lid] = self._inv([(b, r, f, 999, ESKI) for b, f in P[u]["boylar"] for r in P[u]["renkler"]])

    @staticmethod
    def _inv(s):
        return dict(products=[dict(product_id=n, sku="", is_deleted=False, property_values=[dict(property_id=513, property_name="Size", values=[html.escape(b)], value_ids=[n]),
                                                                                             dict(property_id=200, property_name="Primary color", values=[r], value_ids=[n])],
                                   offerings=[dict(offering_id=n, is_deleted=False, price=dict(amount=round(f * 100), divisor=100), quantity=q, is_enabled=True, readiness_state_id=h)])
                              for n, (b, r, f, q, h) in enumerate(s)], price_on_property=[513], quantity_on_property=[], sku_on_property=[], readiness_state_on_property=[])

    def request(self, method, url, params=None, data=None, json=None, headers=None, timeout=None):
        yol = url.replace(E.API, "")
        self.kota -= 1
        y = lambda j, kod=200: Yanit(j, self.kota, kod)     # noqa: E731
        if method == "GET":
            self.gets += 1
            if yol == "/shops/1/readiness-state-definitions":
                return y(dict(count=len(self.tanim) + self.fazla, results=self.tanim[params["offset"]:params["offset"] + params["limit"]]))
            m = re.fullmatch(r"/listings/(\d+)(/inventory)?", yol)
            assert m and m[1] in self.ilan, yol
            if not m[2]:
                return y(self.ilan[m[1]])
            if self._eski.get(m[1]) and self.bayat:
                self.bayat -= 1
                return y(self._eski[m[1]])
            return y(self.inv[m[1]])
        self.yazim.append((method, yol, copy.deepcopy(data if data is not None else json)))
        hata = self.kes == len(self.yazim)
        if hata and not self.islendi:
            return y({}, self.kod)
        if (method, yol) == ("POST", "/shops/1/readiness-state-definitions"):
            assert data == dict(readiness_state="made_to_order", min_processing_time=5, max_processing_time=10, processing_time_unit="days"), data
            self.tanim.append(dict(shop_id=1, readiness_state_id=YENI, readiness_state="made_to_order", min_processing_days=5, max_processing_days=10))
            son = dict(self.tanim[-1])
            if self.acan:
                self.acan(self, son)
            return y({}, self.kod) if hata else y(son, 201)
        m = re.fullmatch(r"/listings/(\d+)/inventory", yol)
        if method == "PUT" and m:
            assert set(json) == {"products", "price_on_property", "quantity_on_property", "sku_on_property"} and json["price_on_property"] == [513], json.keys()
            self._eski[m[1]] = self.inv[m[1]]
            self.inv[m[1]] = self._inv([(p["property_values"][0]["values"][0], p["property_values"][1]["values"][0], p["offerings"][0]["price"], p["offerings"][0]["quantity"],
                                         p["offerings"][0]["readiness_state_id"]) for p in json["products"]])
            if self.yayina_cikar == m[1]:
                self.ilan[m[1]]["state"] = "active"
            if self.bozan:
                self.bozan(self, m[1])
            return y({}, self.kod) if hata else y(self.inv[m[1]])
        if method == "PATCH" and data == {"state": "inactive"}:
            self.ilan[yol.rsplit("/", 1)[1]]["state"] = "inactive"
            return y({})
        raise AssertionError(("beklenmeyen yazim", method, yol))


def kos(s, mod="yaz", urun="hepsi", confirm=None, out=None):
    E.requests.request, E.requests.post, E.TokenStore = s.request, _ag_yok, Token
    s.out = out or tempfile.mkdtemp()
    try:
        return H.main(["--urun", urun, "--mod", mod, "--out", s.out, "--confirm", H.CONFIRM if confirm is None and mod == "yaz" else confirm or ""])
    except SystemExit as e:
        return str(e.code)


def hazirlik(s, u):
    return {o["readiness_state_id"] for p in s.inv[H.ILAN[u]]["products"] for o in p["offerings"]}


def sade(s, u):
    return [(p["property_values"][0]["values"], p["property_values"][1]["values"], p["offerings"][0]["price"], p["offerings"][0]["quantity"], p["offerings"][0]["is_enabled"], p["sku"]) for p in s.inv[H.ILAN[u]]["products"]]


# --- plan
kontrol("dort planda sure 5-10; onaylanan ilan numaralari", all(P[u]["hazirlik_gun"] == [5, 10] for u in P) and H.GUN == (5, 10)
        and H.ILAN == {"ikili": "4647261837", "uclu": "4647162792", "kedi": "4647289776", "kopek": "4647293482"})
# --- kuru
s = Sahte()
r = kos(s, "kuru")
j = json.loads(Path(s.out, "PLAN.json").read_text())
kontrol(f"kuru: PASS, yazim yok, {s.gets} okuma", r == 0 and not s.yazim and s.gets == 9 and {v["sonuc"] for v in j["ilanlar"].values()} == {"YAZILACAK"} and j["yeni_tanim"] is None)
# --- yaz
s, s0 = Sahte(), Sahte()
r = kos(s)
kontrol(f"yaz: dort taslak 5-10'a baglandi, fiyat / boy / renk / adet ayni, hepsi taslak (istek {988 - s.kota})", r == 0 and all(hazirlik(s, u) == {YENI} and sade(s, u) == sade(s0, u) for u in P)
        and all(x["state"] == "draft" for x in s.ilan.values()))
kontrol("yaz: yalniz 1 tanim + 4 envanter istegi; eski tanimlar ayni", [(m, y) for m, y, _ in s.yazim] == [("POST", "/shops/1/readiness-state-definitions"), *[("PUT", f"/listings/{x}/inventory") for x in H.ILAN.values()]]
        and s.tanim[:4] == s0.tanim)
kontrol("yaz: istek sayisi kota payinin icinde", 988 - s.kota <= H.ISTEK_SABIT + 4 * H.ISTEK_ILAN)
n = len(s.yazim)
kontrol("ikinci kosu hicbir sey yazmaz", kos(s) == 0 and len(s.yazim) == n)
s = Sahte()
kontrol("tek urun: yalniz o ilan", kos(s, urun="ikili") == 0 and hazirlik(s, "ikili") == {YENI} and all(hazirlik(s, u) == {ESKI} for u in ("uclu", "kedi", "kopek")))
kontrol("sonra hepsi: ayni tanim kullanilir, ikinci tanim acilmaz", kos(s) == 0 and all(hazirlik(s, u) == {YENI} for u in P) and sum(m == "POST" for m, _, _ in s.yazim) == 1)
s = Sahte(bayat=3)
kontrol("bayat geri okuma beklenir", kos(s) == 0)
s = Sahte()                                            # hazirlik_yayin degis sonrasi: posterlerin tanimi 5-10, taslaklar eski set taniminda (5-11)
s.tanim[0].update(min_processing_days=5, max_processing_days=10)
s.tanim.append(dict(s.tanim[0], readiness_state_id=77, max_processing_days=11))
for x in s.inv.values():
    for p in x["products"]:
        p["offerings"][0]["readiness_state_id"] = 77
kontrol("degis sonrasi kedi, sonra kopek ortak 5-10 tanimina baglanir; yeni tanim acilmaz", kos(s, urun="kedi") == 0 and kos(s, urun="kopek") == 0 and hazirlik(s, "kedi") == hazirlik(s, "kopek") == {ESKI} and [m for m, _, _ in s.yazim] == ["PUT", "PUT"])
# --- bilinen FAIL: ilk yazimdan once durur
for ad, boz in {"ilan yayinda": lambda s: s.ilan[H.ILAN["kopek"]].update(state="active"), "baslik baska": lambda s: s.ilan[H.ILAN["kedi"]].update(title="x"),
                "fiyat plandan farkli": lambda s: s.inv[H.ILAN["uclu"]]["products"][5]["offerings"][0].update(price=dict(amount=1, divisor=100)),
                "secenek kapali": lambda s: s.inv[H.ILAN["uclu"]]["products"][5]["offerings"][0].update(is_enabled=False),
                "secenek eksik": lambda s: s.inv[H.ILAN["ikili"]]["products"].pop(), "sira farkli": lambda s: s.inv[H.ILAN["ikili"]]["products"].reverse(),
                "SKU var": lambda s: s.inv[H.ILAN["ikili"]]["products"][0].update(sku="A"), "adet baglantisi var": lambda s: s.inv[H.ILAN["ikili"]].update(quantity_on_property=[513]),
                "sure ozellige bagli": lambda s: s.inv[H.ILAN["ikili"]].update(readiness_state_on_property=[513]),
                "hazirlik karisik": lambda s: s.inv[H.ILAN["kedi"]]["products"][0]["offerings"][0].update(readiness_state_id=11),
                "baska tanima bagli": lambda s: [p["offerings"][0].update(readiness_state_id=11) for p in s.inv[H.ILAN["kedi"]]["products"]],
                "fiyat boya bagli degil": lambda s: s.inv[H.ILAN["ikili"]].update(price_on_property=[513, 200]), "tanim listesi kesik": lambda s: setattr(s, "fazla", 1),
                "tanim listesi bos": lambda s: s.tanim.clear(), "tanim gun alani yok": lambda s: s.tanim[1].pop("max_processing_days")}.items():
    s = Sahte()
    boz(s)
    r = kos(s)
    kontrol(f"{ad}: DUR, yazim yok", str(r).startswith("DUR") and not s.yazim)
s = Sahte(kota=127)
kontrol("kota yetmezse hic yazmaz", "kalan kota" in str(kos(s)) and not s.yazim)
s = Sahte()
kontrol("confirm yanlis: DUR, istek yok", str(kos(s, confirm="x")).startswith("DUR") and s.gets == 0)
eski_plan = H.PLAN_KOK
H.PLAN_KOK = Path(tempfile.mkdtemp())
for u in P:
    (H.PLAN_KOK / f"set_{u}.json").write_text(json.dumps(dict(P[u], hazirlik_gun=[3, 5])), encoding="utf-8")
s = Sahte()
kontrol("plandaki sure onaylanan degilse DUR", str(kos(s)).startswith("DUR") and s.gets == 0)
H.PLAN_KOK = eski_plan
# --- yarida kalma
s = Sahte(kes=1, kod=500)
r = kos(s)
kontrol("tanim istegi 500: tek gonderim, ilana dokunulmaz", "500" in str(r) and len(s.yazim) == 1 and all(hazirlik(s, u) == {ESKI} for u in P))
s = Sahte(kes=1, kod=500, islendi=True)
r = kos(s)
s.kes = None
kontrol("tanim acildi ama cevap kayip: sonraki kosu onu kullanir", "500" in str(r) and kos(s) == 0 and sum(m == "POST" for m, _, _ in s.yazim) == 1 and all(hazirlik(s, u) == {YENI} for u in P))
for ad, boz in {"cevaptaki no listedekiyle ayni degil": lambda s, x: x.update(readiness_state_id=5), "baska bir tanim degismis": lambda s, x: s.tanim[1].update(max_processing_days=9),
                "yeni tanim listede yok": lambda s, x: s.tanim.pop()}.items():
    s = Sahte()
    s.acan = boz
    r = kos(s)
    kontrol(f"tanim acilinca {ad}: DUR, ilana dokunulmaz", str(r).startswith("DUR") and len(s.yazim) == 1)
s = Sahte()
s.tanim += [dict(s.tanim[1], readiness_state_id=n, max_processing_days=10) for n in (40, 30)]
kontrol("iki 5-10 tanimi varsa hep en kucuk no, yenisi acilmaz", kos(s) == 0 and hazirlik(s, "kedi") == {30} and len(s.yazim) == 4)
s = Sahte(kes=3)
r = kos(s)
kontrol("ikinci taslakta ret: durur, birincisi tamam, oteki ikisine dokunulmaz", "400" in str(r) and [hazirlik(s, u) == {YENI} for u in H.ILAN] == [True, False, False, False]
        and json.loads(Path(s.out, "SONUC.json").read_text())["ilanlar"]["uclu"]["sonuc"] == "YARIM")
s.kes = None
kontrol("yeniden kosu kalani tamamlar", kos(s) == 0 and all(hazirlik(s, u) == {YENI} for u in P))
s = Sahte(yayina_cikar=H.ILAN["ikili"])
r = kos(s)
kontrol("taslak kendiliginden yayina cikarsa: hemen kapatilir, sonraki ilana gecilmez", str(r).startswith("DUR") and s.ilan[H.ILAN["ikili"]]["state"] == "inactive" and sum(m == "PUT" for m, _, _ in s.yazim) == 1)
s = Sahte(bozan=lambda s, l: s.ilan[l].update(shipping_profile_id=5))
r = kos(s)
kontrol("yazimdan sonra kargo degismisse FAIL, durur", "shipping_profile_id" in str(r) and sum(m == "PUT" for m, _, _ in s.yazim) == 1)
s = Sahte(bozan=lambda s, l: s.inv[l]["products"][3]["offerings"][0].update(price=dict(amount=5, divisor=1)))
kontrol("yazimdan sonra fiyat degismisse FAIL", "geri okuma FAIL" in str(kos(s)))
# --- izin listesi: gercek istemci, baska yazim YASAK
s = Sahte()
E.requests.request, E.TokenStore = s.request, Token
api = H.Istemci(Token())
IK = H.ILAN["ikili"]
api.lid, api.env_izni, api.tanim_izni = IK, {"a": 1}, True


def yasak(f):
    try:
        f()
    except SystemExit as e:
        return "YASAK" in str(e.code)
    return False


kontrol("izin listesi: baska ilan, baska govde, PATCH, silme, tanim degistirme, gorsel YASAK", all(map(yasak, [
    lambda: api.put_json("/listings/4570143387/inventory", {"a": 1}), lambda: api.put_json(f"/listings/{H.ILAN['kedi']}/inventory", {"a": 1}), lambda: api.put_json(f"/listings/{IK}/inventory", {"a": 2}),
    lambda: api.patch(f"/shops/1/listings/{IK}", {"state": "active"}), lambda: api.patch(f"/shops/1/listings/{IK}", {"state": "inactive"}), lambda: api.delete(f"/shops/1/listings/{IK}"),
    lambda: api.put(f"/shops/1/readiness-state-definitions/{ESKI}", H.tanim_govde(H.GUN)), lambda: api.post("/shops/1/readiness-state-definitions", H.tanim_govde((4, 7))),
    lambda: api.post("/shops/1/listings", {"title": "x"}), lambda: api.post_file(f"/shops/1/listings/{IK}/images", files={})])) and not s.yazim)
api.lid, api.env_izni = "4570143387", {"a": 1}
kontrol("izin listesi: 'lid' yayindaki ilan olsa bile YASAK", yasak(lambda: api.put_json("/listings/4570143387/inventory", {"a": 1})) and not s.yazim)
s = Sahte()
E.requests.request = s.request
api = H.Istemci(Token())
H.tanim_ac(api, "1", H.tanimlar(api, "1"))
kontrol("tanim acildiktan sonra tanim izni kapanir", len(s.yazim) == 1 and yasak(lambda: api.post("/shops/1/readiness-state-definitions", H.tanim_govde(H.GUN))) and len(s.yazim) == 1)
print(f"{'FAIL ' + str(HATA) if HATA else 'HEPSI PASS'}")
sys.exit(1 if HATA else 0)
