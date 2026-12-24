#!/usr/bin/env python3
"""set_fiyat_yaz testi: ag KAPALI, gercek istemci (etsy_common), sahte requests, gercek ilan metinleri. Kullanim: python3 scripts/etsy/test_set_fiyat_yaz.py"""
import copy
import html
import json
import os
import re
import socket
import sys
import tempfile
from decimal import Decimal
from pathlib import Path


def _ag_yok(*a, **k):
    raise AssertionError("gercek ag acilmaya calisildi")


socket.socket.connect = _ag_yok
socket.create_connection = _ag_yok
sys.path.insert(0, str(Path(__file__).resolve().parent))
import set_fiyat_yaz as F  # noqa: E402

E, K = F.E, F.K
E.mask = lambda v: None
E.time.sleep = F.time.sleep = K.time.sleep = lambda n: None
os.environ.update(ETSY_API_KEY="k", ETSY_SHARED_SECRET="s", ETSY_SHOP_ID="1", TOKEN_FILE="yok")
KOK = Path(__file__).resolve().parent
EKLI = f"✦ {F.LINK['ad']}:\n{K.ADRES}{F.LINK['hedef']}\n"
METIN = {u: json.loads((KOK / f"set_{u}.json").read_text(encoding="utf-8"))["aciklama_yayin"].replace(EKLI, "") for u in F.FIYAT}
UN = {lid: u for u, (lid, _) in F.FIYAT.items()}
IK, UC = F.FIYAT["ikili"][0], F.FIYAT["uclu"][0]
KOPUK = E.requests.exceptions.ConnectionError("koptu")
HATA = []


def kontrol(ad, ok):
    print(("PASS " if ok else "FAIL ") + ad)
    if not ok:
        HATA.append(ad)


class Yanit:
    def __init__(self, j, kota, kod=200):
        self.j, self.status_code, self.text, self.headers = j, kod, json.dumps(j)[:300], {"x-remaining-today": str(kota)}

    def json(self):
        return copy.deepcopy(self.j)


class Token:
    api_key_header, access_token = "k", "t"

    def __init__(self, *a):
        pass

    def needs_refresh(self):
        return False


class Sahte:
    """Yalniz aracin kullandigi uclar. bozan(self, lid): PUT ile birlikte olan yan etki; islendi / kod: PUT sonucu; bayat: PUT sonrasi ilk N envanter okumasi eski; kopuk: PUT sonrasi kopan okuma."""
    def __init__(self, kota=900, bozan=None, islendi=True, kod=200, bayat=0, kopuk=0, put_kop=False, i=0):
        self.kota, self.bozan, self.islendi, self.kod, self.bayat, self.kopuk, self.put_kop = kota, bozan, islendi, kod, bayat, kopuk, put_kop
        self.yan = {}
        self.yazim, self.eski, self.no, self.ilan, self.inv = [], {}, 0, {}, {}
        for u, (lid, T) in F.FIYAT.items():
            self.inv[lid] = self.kur([(b, r, float(f[i]), 999 - 5 * (b == '8×10"' and r == "Deep Black"), True, 77) for b, f in T.items() for r in F.RENKLER])
            self.ilan[lid] = dict(listing_id=int(lid), shop_id=1, state="active", title=f"{u} &amp; set", description=html.escape(METIN[u]), tags=["a"], quantity=999, views=1, updated_timestamp=1,
                                  shipping_profile_id=9, images=[dict(listing_image_id=1)], price=dict(amount=round(float(min(f[i] for f in T.values())) * 100), divisor=100))

    def kur(self, s):
        P = []
        for b, r, f, n, a, h in s:
            self.no += 1
            P.append(dict(product_id=self.no, sku="", is_deleted=False, property_values=[dict(property_id=513, property_name="Size", scale_id=None, value_ids=[1], values=[html.escape(b)]),
                                                                                        dict(property_id=200, property_name="Primary color", scale_id=None, value_ids=[2], values=[r])],
                          offerings=[dict(offering_id=self.no, quantity=n, is_enabled=a, is_deleted=False, price=dict(amount=round(f * 100), divisor=100), readiness_state_id=h)]))
        return dict(products=P, price_on_property=[513], quantity_on_property=[], sku_on_property=[], readiness_state_on_property=[])

    def request(self, method, url, params=None, data=None, json=None, headers=None, timeout=None):
        yol = url.replace(E.API, "")
        self.kota -= 1
        lid = re.search(r"/listings/(\d+)", yol)[1]
        if method == "GET":
            if yol == f"/listings/{lid}":
                return Yanit(self.ilan[lid] if params else {k: v for k, v in self.ilan[lid].items() if k != "images"}, self.kota)
            if yol == f"/listings/{lid}/inventory":
                if self.yazim and self.kopuk:
                    self.kopuk -= 1
                    raise KOPUK
                if lid in self.eski and self.bayat:
                    self.bayat -= 1
                    return Yanit(self.eski[lid], self.kota)
                return Yanit(self.inv[lid], self.kota)
            assert yol.split("/")[-1] in ("personalization", "properties", "videos", "variation-images", "files"), yol
            return Yanit(self.yan.setdefault((lid, yol.split("/")[-1]), dict(results=[1])), self.kota)
        self.yazim.append((method, yol, data or json))
        if method == "PUT":
            assert yol == f"/listings/{lid}/inventory" and data is None and params is None
            self.eski[lid] = self.inv[lid]
            if self.islendi:
                self.inv[lid] = self.kur([(p["property_values"][0]["values"][0], p["property_values"][1]["values"][0], *[p["offerings"][0][k] for k in ("price", "quantity", "is_enabled", "readiness_state_id")])
                                          for p in json["products"]])
                self.inv[lid].update({k: v for k, v in json.items() if k.endswith("_on_property")})
                self.ilan[lid].update(price=dict(amount=round(min(p["offerings"][0]["price"] for p in json["products"]) * 100), divisor=100), updated_timestamp=2)
            if self.bozan:
                self.bozan(self, lid)
            if self.put_kop:
                raise KOPUK
            return Yanit(self.inv[lid], self.kota, self.kod)
        assert method == "PATCH" and yol == f"/shops/1/listings/{lid}" and list(data) == ["description"], (method, yol)
        self.ilan[lid]["description"] = html.escape(data["description"])
        return Yanit(self.ilan[lid], self.kota)

    def fiyat(self, lid):
        return {(html.unescape(p["property_values"][0]["values"][0]), p["property_values"][1]["values"][0]): p["offerings"][0]["price"]["amount"] / 100 for p in self.inv[lid]["products"]}

    def adet(self, lid):
        return [(o["quantity"], o["readiness_state_id"], o["is_enabled"]) for p in self.inv[lid]["products"] for o in p["offerings"]]


def kos(S, mod="yaz", confirm=None):
    out = tempfile.mkdtemp()
    E.requests.request, E.TokenStore = S.request, Token
    try:
        r = F.main(["--mod", mod, "--confirm", F.CONFIRM.get(mod, "") if confirm is None else confirm, "--out", out])
    except SystemExit as e:
        r = str(e.code)
    return r, Path(out)


def beklenen(u, i):
    return {(b, r): float(f[i]) for b, f in F.FIYAT[u][1].items() for r in F.RENKLER}


def durdu(r, soz):
    return isinstance(r, str) and soz in r


ANA = [("37.49", "29.99"), ("49.99", "39.99"), ("54.99", "43.99"), ("62.49", "49.99"), ("68.74", "54.99"), ("74.99", "59.99"), ("81.24", "64.99"), ("87.49", "69.99"), ("99.99", "79.99"), ("124.99", "99.99")]
kontrol("yuvarlama: ana ilanin canli sayfasindaki 10 ayri fiyat (24 Ara) ile ayni", all(F.indirimli(a) == Decimal(b) for a, b in ANA))
try:
    F.indirimli("62.50")          # 50.00: yuvarlamasiz
    F.indirimli("62.52")          # 50.016
    kontrol("yuvarlamaya bagli fiyat DUR", False)
except SystemExit:
    kontrol("yuvarlamaya bagli fiyat DUR", True)
for u in F.FIYAT:
    P = json.loads((KOK / f"set_{u}.json").read_text(encoding="utf-8"))["boylar"]
    kontrol(f"{u}: tablo plandaki boylar ve fiyatlarla ayni (yazimdan once bugunku, sonra yeni)", any([[b, float(f[i])] for b, f in F.FIYAT[u][1].items()] == P for i in (0, 1)))

S = Sahte()
once = {lid: S.adet(lid) for lid in UN}
r, out = kos(S)
kontrol("yaz: iki ilanda 42 secenek yeni fiyatta", r == 0 and all(S.fiyat(F.FIYAT[u][0]) == beklenen(u, 1) for u in F.FIYAT))
kontrol("yaz: adet, hazirlik, acik ayni", all(S.adet(lid) == once[lid] for lid in UN))
kontrol("yaz: sira ikili fiyat, uclu fiyat, ikili link; baska yazim yok", [(m, y) for m, y, _ in S.yazim] == [("PUT", f"/listings/{IK}/inventory"), ("PUT", f"/listings/{UC}/inventory"), ("PATCH", f"/shops/1/listings/{IK}")])
kontrol("yaz: link ikilide, uclunun metni ayni", EKLI in html.unescape(S.ilan[IK]["description"]) and html.unescape(S.ilan[UC]["description"]) == METIN["uclu"])
kontrol("yaz: yedekler var", all((out / x).is_file() for x in ("ikili/ILK.json", "ikili/ONCE.json", "uclu/ONCE.json", "uclu/SONRA.json", "link/ONCE.json", "PLAN.json")))
kontrol("ikinci kosu hicbir sey yazmaz", kos(S)[0] == 0 and len(S.yazim) == 3)
r, _ = kos(S, "geri")
kontrol("geri: fiyatlar bugunku, link durur", r == 0 and all(S.fiyat(F.FIYAT[u][0]) == beklenen(u, 0) for u in F.FIYAT) and EKLI in html.unescape(S.ilan[IK]["description"]) and len(S.yazim) == 5)
S = Sahte()
r, out = kos(S, "kuru")
T = json.loads((out / "PLAN.json").read_text(encoding="utf-8"))
kontrol("kuru: yazim yok; tabloda %20 sonrasi = canli fiyat", r == 0 and not S.yazim and all(x["canli"] == x["yuzde20_sonrasi"] < x["hedef"] for u in F.FIYAT for x in T[u]["tablo"]) and T["link"] == "YAZILACAK")

kontrol("bayat okuma: gec gelen dogru sonuc PASS", kos(Sahte(bayat=3))[0] == 0)
S = Sahte()
_istek, S.kalan, S.once_ilan = S.request, 2, copy.deepcopy(S.ilan)


def _bayat_ilan(method, url, **k):
    """PUT'tan sonra envanter taze, ilan kaydinin ilk iki okumasi eski."""
    y = _istek(method, url, **k)
    if method == "GET" and S.yazim and S.kalan and k.get("params") and re.search(r"/listings/\d+$", url):
        S.kalan -= 1
        return Yanit(S.once_ilan[re.search(r"(\d+)$", url)[1]], S.kota)
    return y


S.request = _bayat_ilan
kontrol("bayat ilan kaydi (ust fiyat gec gelir): beklenir, PASS", kos(S)[0] == 0 and S.kalan == 0)
kontrol("kopuk okuma: sonraki turda PASS", kos(Sahte(kopuk=2))[0] == 0)
S = Sahte(kopuk=99)
kontrol("geri okuma hep koparsa BELIRSIZ, uclu yazilmaz", durdu(kos(S)[0], "BELIRSIZ") and len(S.yazim) == 1)
kontrol("yazim cevabi kopsa da islendiyse PASS", kos(Sahte(put_kop=True))[0] == 0)
S = Sahte(kod=400, islendi=False)
kontrol("yazim reddedilirse FAIL, uclu ve link yazilmaz", durdu(kos(S)[0], "ikili geri okuma FAIL") and len(S.yazim) == 1)


def _hata(yer, **d):
    return lambda s, lid: yer(s, lid).update(d)


ilan = lambda s, lid: s.ilan[lid]     # noqa: E731
tek = lambda s, lid: s.inv[lid]["products"][7]["offerings"][0]     # noqa: E731
for ad, b, soz in (("tek fiyat", _hata(tek, price=dict(amount=1, divisor=100)), "YANLIS"), ("tek adet", _hata(tek, quantity=1), "YANLIS"), ("tek secenek kapanirsa", _hata(tek, is_enabled=False), "YANLIS"),
                   ("hazirlik", _hata(tek, readiness_state_id=5), "YANLIS"), ("ust fiyat", _hata(ilan, price=dict(amount=1, divisor=100)), "ust fiyat"), ("aciklama", _hata(ilan, description="x"), "ust fiyat"),
                   ("durum", _hata(ilan, state="inactive"), "ilan.state"), ("etiket", _hata(ilan, tags=[]), "ilan.tags"), ("gorsel", _hata(ilan, images=[]), "ilan.images"),
                   *((x, lambda s, lid, x=x: s.yan[(lid, x)].update(results=[]), a) for x, a in (("personalization", "kutu"), ("properties", "ozellik"), ("videos", "film"), ("variation-images", "renk_gorsel"), ("files", "dosya"))),
                   ("secenek eksilirse", lambda s, lid: s.inv[lid]["products"].pop(), "BELIRSIZ")):
    S = Sahte(bozan=b)
    kontrol(f"yazimla birlikte {ad} degisirse FAIL ve durur", durdu(kos(S)[0], soz) and len(S.yazim) == 1)


def on(ad, soz, f=None, **k):
    S = Sahte(**k)
    f and f(S)
    kontrol(f"DUR, yazim yok: {ad}", durdu(kos(S)[0], soz) and not S.yazim)


on("ikili taslak", "yayindaki ilani degil", lambda s: s.ilan[IK].update(state="draft"))
on("uclu taslak (ikiliye de yazilmaz)", "yayindaki ilani degil", lambda s: s.ilan[UC].update(state="draft"))
on("baska magaza", "yayindaki ilani degil", lambda s: s.ilan[UC].update(shop_id=2))
on("tek fiyat tablodan farkli", "ne bugunku ne yeni", lambda s: tek(s, UC).update(price=dict(amount=6000, divisor=100)))
on("SKU var", "SKU", lambda s: s.inv[IK]["products"][0].update(sku="A"))
on("fiyat renge de bagli", "ozellik bagi", lambda s: s.inv[IK].update(price_on_property=[513, 200]))
on("adet secenege bagli", "ozellik bagi", lambda s: s.inv[IK].update(quantity_on_property=[513]))
on("boy eksik", "boy / renk", lambda s: s.inv[UC].update(products=s.inv[UC]["products"][6:]))
on("link listesi bozuk", "MORE FROM", lambda s: s.ilan[IK].update(description="x"))
on("hazirlik bos", "hazirlik", lambda s: tek(s, IK).update(readiness_state_id=None))
on("beyan cumlesi yok", "beyan", lambda s: s.ilan[IK].update(description=re.sub(r"ARTWORK NOTE.*?(?=MORE FROM)", "", METIN["ikili"], flags=re.S)))
_T = F.FIYAT["uclu"][1]
_T["18×24\""] = ("99.99", "125.99")
on("tablo %20 sonrasi bugunku fiyati vermiyor", "tablo tutmuyor")
_T["18×24\""] = ("99.99", "124.99")
on("kota az", "kalan kota", kota=180)
S = Sahte()
kontrol("DUR: confirm yok / yanlis", durdu(kos(S, confirm="")[0], "--confirm") and durdu(kos(S, "geri", "SET_FIYAT_YAZ")[0], "--confirm") and not S.yazim)
S = Sahte(bozan=lambda s, lid: lid == IK and s.ilan[UC].update(state="draft"))
kontrol("uclu, on kontrolden sonra taslaga donerse ucluye yazilmaz", durdu(kos(S)[0], "yayindaki ilani degil") and len(S.yazim) == 1)
S = Sahte(bozan=lambda s, lid: lid == IK and tek(s, UC).update(price=dict(amount=5000, divisor=100)))
kontrol("uclu fiyati on kontrolden sonra degisirse ucluye yazilmaz", durdu(kos(S)[0], "ne bugunku ne yeni") and len(S.yazim) == 1)
S = Sahte(bozan=lambda s, lid: s.yazim[-1][1].startswith(f"/listings/{UC}") and s.ilan[IK].update(state="inactive"))
kontrol("ikili linkten once kapanirsa link yazilmaz", durdu(kos(S)[0], "link ilani") and len(S.yazim) == 2)
S = Sahte(bayat=1)
_istek2 = S.request


def _bayat_kopuk(method, url, **k):
    if method == "GET" and S.yazim and not S.bayat and url.endswith("/inventory"):
        raise KOPUK
    return _istek2(method, url, **k)


S.request = _bayat_kopuk
kontrol("bayat okumadan sonra hep kopuk: YANLIS degil BELIRSIZ", durdu(kos(S)[0], "BELIRSIZ"))
S = Sahte()
tek(S, IK).update(price=dict(amount=7499, divisor=100))
kontrol("yarim fiyat: yaz DUR, geri duzeltir", durdu(kos(S)[0], "ne bugunku ne yeni") and kos(S, "geri")[0] == 0 and S.fiyat(IK) == beklenen("ikili", 0) and len(S.yazim) == 1)
S = Sahte()
tek(S, IK).update(price=dict(amount=100, divisor=100))
kontrol("tabloda olmayan fiyat: geri de DUR", durdu(kos(S, "geri")[0], "ne bugunku ne yeni") and not S.yazim)
S = Sahte()
S.inv[IK] = S.kur([(b, r, float(f[1]), 999, True, 77) for b, f in F.FIYAT["ikili"][1].items() for r in F.RENKLER])
S.ilan[IK]["price"]["amount"] = 6249
r, _ = kos(S)
kontrol("yarim kalan is: yalniz uclu fiyat ve link yazilir", r == 0 and [m for m, *_ in S.yazim] == ["PUT", "PATCH"] and S.yazim[0][1] == f"/listings/{UC}/inventory")

api = F.Istemci(Token())
G = dict(products=[])
E.requests.request = Sahte().request
api.env_izni = (f"/listings/{IK}/inventory", G)
for ad, a in (("baska ilanin envanteri", dict(method="PUT", path=f"/listings/{UC}/inventory", json_body=G)), ("baska govde", dict(method="PUT", path=api.env_izni[0], json_body=dict(products=[1]))),
              ("ek params", dict(method="PUT", path=api.env_izni[0], json_body=G, params={"x": 1})), ("izinsiz aciklama", dict(method="PATCH", path=f"/shops/1/listings/{IK}", data={"description": "x"})),
              ("silme", dict(method="DELETE", path=f"/shops/1/listings/{IK}"))):
    try:
        api._call(**a)
        ok = False
    except SystemExit as e:
        ok = "YASAK" in str(e.code)
    kontrol(f"istemci yasagi: {ad}", ok)

api = F.Istemci(Token())
S = Sahte()
E.requests.request = S.request
F.fiyat_yaz(api, "1", "ikili", 1, tempfile.mkdtemp())
kontrol("envanter izni tek kullanimlik", len(S.yazim) == 1 and api.env_izni is None)

print(f"SONUC {'FAIL ' + str(HATA) if HATA else 'PASS'}")
sys.exit(1 if HATA else 0)
