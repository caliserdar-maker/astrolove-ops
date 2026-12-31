#!/usr/bin/env python3
"""ilan_link_ekle testi: ag KAPALI, gercek istemci (etsy_common), sahte requests, gercek ilan metinleri. Kullanim: python3 scripts/etsy/test_ilan_link_ekle.py"""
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
import ilan_link_ekle as K  # noqa: E402

E = K.E
E.mask = lambda v: None
E.time.sleep = K.time.sleep = lambda n: None
os.environ.update(ETSY_API_KEY="k", ETSY_SHARED_SECRET="s", ETSY_SHOP_ID="1", TOKEN_FILE="yok")
KOK = Path(__file__).resolve().parent
IKILI = json.loads((KOK / "set_ikili.json").read_text(encoding="utf-8"))["aciklama_yayin"]
TAKVIM = json.loads((KOK / "dijital_takvim.json").read_text(encoding="utf-8"))["aciklama"]
LID, HEDEF, AD = "4647261837", "4647999999", "Zodiac Couple Set of 9 Prints"      # hedef / ad hicbir planda gecmez
EK = f"✦ {AD}:\nhttps://www.etsy.com/listing/{HEDEF}\n"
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
    """Yalniz aracin kullandigi uclar. bayat: PATCH'ten sonraki ilk N ilan okumasi eski; kod/islendi: PATCH cevabi; bozan(self): PATCH ile birlikte olan yan etki;
    ara(self, n): n. ilan okumasindan hemen once."""
    def __init__(self, metin=IKILI, kota=900, bayat=0, kod=200, islendi=True, bozan=None, ara=None, hedef=None, kopuk=0, kopma=E.requests.exceptions.ConnectionError("koptu"), patch_kop=False, **ilan):
        self.kota, self.bayat, self.kod, self.islendi, self.bozan, self.ara = kota, bayat, kod, islendi, bozan, ara
        self.kopma, self.patch_kop = kopma, patch_kop
        self.kopuk = kopuk          # PATCH'ten sonra kopan okuma sayisi
        self.yazim, self.eski, self.n = [], None, 0
        self.hedef = dict(listing_id=int(HEDEF), shop_id=1, state="active", **(hedef or {})) if not (hedef or {}).get("state") else dict(listing_id=int(HEDEF), shop_id=1, **hedef)
        self.ilan = dict(dict(listing_id=int(LID), shop_id=1, state="active", title="T &amp; T", description=html.escape(metin, quote=True), tags=["a"], price=dict(amount=4999, divisor=100), quantity=5,
                              views=3, num_favorers=1, updated_timestamp=1, last_modified_tsz=1, shipping_profile_id=9, images=[dict(listing_image_id=1, rank=1, alt_text="x")]), **ilan)
        s = f"/shops/1/listings/{LID}"
        self.alt = {f"/listings/{LID}/inventory": dict(products=[dict(sku="A", offerings=[dict(price=1)])]), f"/listings/{LID}/personalization": dict(personalization_questions=[1]),
                    s + "/properties": dict(results=[2]), f"/listings/{LID}/videos": dict(results=[3]), s + "/variation-images": dict(results=[4]), s + "/files": dict(results=[])}

    def request(self, method, url, params=None, data=None, json=None, headers=None, timeout=None):
        yol = url.replace(E.API, "")
        self.kota -= 1
        if method == "GET":
            if yol == f"/listings/{HEDEF}":
                return Yanit(self.hedef, self.kota)
            if yol == f"/listings/{LID}":
                self.n += 1
                if self.ara:
                    self.ara(self, self.n)
                if self.eski and self.bayat:
                    self.bayat -= 1
                    return Yanit(self.eski, self.kota)
                return Yanit(self.ilan if params == {"includes": "images"} else {k: v for k, v in self.ilan.items() if k != "images"}, self.kota)
            if self.kopuk and self.yazim:
                self.kopuk -= 1
                if self.kopma is not None:
                    raise self.kopma
                return Yanit(dict(error="x"), self.kota, 400)
            assert yol in self.alt, yol
            return Yanit(self.alt[yol], self.kota)
        assert (method, yol, json, params) == ("PATCH", f"/shops/1/listings/{LID}", None, None), (method, yol)
        self.yazim.append(data)
        self.eski = copy.deepcopy(self.ilan)
        if self.islendi:
            self.ilan.update(description=html.escape(data["description"], quote=True), updated_timestamp=2, last_modified_tsz=2, views=9)
        if self.bozan:
            self.bozan(self)
        if self.patch_kop:
            raise E.requests.exceptions.ConnectionError("koptu")
        return Yanit(self.ilan if self.kod == 200 else dict(error="x"), self.kota, self.kod)


def kos(S, mod="yaz", ilan=LID, hedef=HEDEF, ad=AD, confirm=None):
    """-> (cikis metni ya da 0, son aciklama, cikti klasoru)"""
    out = tempfile.mkdtemp()
    E.requests.request, E.TokenStore = S.request, Token
    try:
        r = K.main(["--mod", mod, "--ilan", ilan, "--hedef", hedef, "--ad", ad, "--confirm", K.CONFIRM.get(mod, "") if confirm is None else confirm, "--out", out])
    except SystemExit as e:
        r = str(e.code)
    return r, html.unescape(S.ilan["description"]), Path(out)


def durdu(r, soz):
    return isinstance(r, str) and soz in r


for ad, m, b in (("ikili set", IKILI, "MORE FROM OUR SHOP"), ("takvim", TAKVIM, "MORE FROM ASTROLOVEART")):
    S = Sahte(m)
    r, son, out = kos(S)
    kontrol(f"{ad}: link listenin basina girdi, eski metin harfi harfine ayni", r == 0 and son == m.replace(b + "\n", b + "\n" + EK) and son.count(EK) == 1)
    kontrol(f"{ad}: tek yazim, govde yalniz description", len(S.yazim) == 1 and list(S.yazim[0]) == ["description"])
    y = json.loads((out / "ONCE.json").read_text(encoding="utf-8"))
    kontrol(f"{ad}: yedekte eski metin ve oteki alanlar var", html.unescape(y["ilan"]["description"]) == m and y["envanter"]["products"] and y["kutu"] and y["film"])
    r2, son2, _ = kos(S)
    kontrol(f"{ad}: ikinci kosu yazmaz", r2 == 0 and son2 == son and len(S.yazim) == 1)
    r3, son3, _ = kos(S, "geri")
    kontrol(f"{ad}: geri, eski metne harfi harfine doner", r3 == 0 and son3 == m and len(S.yazim) == 2)
    r4, _, _ = kos(S, "geri")
    kontrol(f"{ad}: ikinci geri yazmaz", r4 == 0 and len(S.yazim) == 2)

S = Sahte()
r, son, out = kos(S, "kuru")
kontrol("kuru: yazim yok, plan yazildi", r == 0 and not S.yazim and EK in json.loads((out / "PLAN.json").read_text(encoding="utf-8"))["yeni"])
S = Sahte(IKILI.replace("\n", "\r\n"))
r, son, _ = kos(S)
kontrol("satir sonu CRLF gelse de dogru yazilir", r == 0 and son == IKILI.replace("MORE FROM OUR SHOP\n", "MORE FROM OUR SHOP\n" + EK))
S = Sahte()
r, _, _ = kos(S, ad="The same calendar, printed and shipped to you (US addresses)")
kontrol("takvimin link adi kabul edilir", r == 0 and len(S.yazim) == 1)
kontrol("bayat okuma: gec gelen dogru sonuc PASS", kos(Sahte(bayat=3))[0] == 0)
S = Sahte(kod=500)
kontrol("cevap 500 ama islendi: geri okuma dogruysa PASS", kos(S)[0] == 0)
kontrol("cevap 400, islenmedi: FAIL", durdu(kos(Sahte(kod=400, islendi=False))[0], "YAZILMADI"))
kontrol("cevap 200 ama metin degismedi: FAIL", durdu(kos(Sahte(islendi=False))[0], "YAZILMADI"))

for ad, bozan, alan in (("fiyat", lambda s: s.ilan.update(price=dict(amount=1, divisor=100)), "ilan.price"), ("gorsel", lambda s: s.ilan.update(images=[]), "ilan.images"),
                        ("baslik", lambda s: s.ilan.update(title="Y"), "ilan.title"), ("durum", lambda s: s.ilan.update(state="inactive"), "ilan.state"), ("etiket", lambda s: s.ilan.update(tags=[]), "ilan.tags"),
                        ("kargo", lambda s: s.ilan.update(shipping_profile_id=8), "ilan.shipping_profile_id"), ("adet", lambda s: s.ilan.update(quantity=4), "ilan.quantity"), ("yeni alan", lambda s: s.ilan.update(yeni=1), "ilan.yeni"),
                        ("secenek", lambda s: s.alt[f"/listings/{LID}/inventory"]["products"][0].update(sku="B"), "envanter"),
                        ("kutu", lambda s: s.alt[f"/listings/{LID}/personalization"].update(personalization_questions=[]), "kutu"),
                        ("film", lambda s: s.alt[f"/listings/{LID}/videos"].update(results=[]), "film"), ("renk bagi", lambda s: s.alt[f"/shops/1/listings/{LID}/variation-images"].update(results=[]), "renk_gorsel"),
                        ("ozellik", lambda s: s.alt[f"/shops/1/listings/{LID}/properties"].update(results=[]), "ozellik"), ("dosya", lambda s: s.alt[f"/shops/1/listings/{LID}/files"].update(results=[1]), "dosya")):
    kontrol(f"yazimla birlikte {ad} degisirse FAIL", durdu(kos(Sahte(bozan=bozan))[0], f"['{alan}']"))

r, _, out = kos(Sahte(kopuk=2))
kontrol("geri okuma iki kez koparsa sonraki turda PASS, SONRA.json var", r == 0 and (out / "SONRA.json").is_file())
r, son, out = kos(Sahte(kopuk=99))
kontrol("geri okuma hep koparsa BELIRSIZ diye FAIL", durdu(r, "BELIRSIZ") and EK in son and (out / "ONCE.json").is_file())
kontrol("geri okuma iki kez Etsy hatasi verirse sonraki turda PASS", kos(Sahte(kopuk=2, kopma=None))[0] == 0)
kontrol("geri okuma hep Etsy hatasi verirse BELIRSIZ", durdu(kos(Sahte(kopuk=99, kopma=None))[0], "BELIRSIZ"))
S = Sahte(bayat=1)
_req, S.sayac = S.request, 0


def _bayat_sonra_kopuk(method, url, **k):
    """PATCH'ten sonra: ilk tur (7 okuma) bayat, sonrakiler kopuk."""
    if S.yazim:
        S.sayac += 1
        if S.sayac > 7:
            raise E.requests.exceptions.ConnectionError("koptu")
    return _req(method, url, **k)


S.request = _bayat_sonra_kopuk
kontrol("bayat okumadan sonra hep kopuk: YAZILMADI degil BELIRSIZ", durdu(kos(S)[0], "BELIRSIZ") and S.sayac > 7)
kontrol("yazim cevabi koparsa ama islendiyse geri okumayla PASS", kos(Sahte(patch_kop=True))[0] == 0)
kontrol("yazim cevabi koptu, islenmedi: FAIL", durdu(kos(Sahte(patch_kop=True, islendi=False))[0], "YAZILMADI"))
try:
    kos(Sahte(kopuk=1, kopma=KeyboardInterrupt()))
    ok = False
except KeyboardInterrupt:
    ok = True
kontrol("elle durdurma yutulmaz", ok)
SB = "/shops/1/listings/" + LID + "/variation-images"
S = Sahte(bozan=lambda s: s.alt[SB]["results"].reverse())
S.alt[SB] = dict(results=[dict(value_id=1), dict(value_id=2)])
kontrol("renk bagi yalniz baska sirada gelirse alarm yok", kos(S)[0] == 0)
S = Sahte()
S.alt[SB] = None
kontrol("renk bagi hic yoksa cokmez", kos(S)[0] == 0)
S = Sahte()
S.alt[SB] = [1]
r = ""
try:
    kos(S)
except AttributeError:
    r = "durdu"
kontrol("beklenmeyen yanit bicimi yazimdan ONCE durdurur", r == "durdu" and not S.yazim)
S = Sahte()
r, son, _ = kos(S)
S.hedef["state"] = "inactive"
kontrol("geri: hedef ilan kapansa da link cikar", r == 0 and kos(S, "geri")[0] == 0 and html.unescape(S.ilan["description"]) == IKILI)
S = Sahte(re.sub(r"(MORE FROM OUR SHOP\n).*", r"\1" + EK.strip(), IKILI, flags=re.S))
kontrol("geri: listedeki tek link cikmaz", durdu(kos(S, "geri")[0], "tek link") and not S.yazim)

ONUNDE = {
    "ilan taslak": (Sahte(state="draft"), {}, "yayindaki ilani degil"),
    "ilan kapali": (Sahte(state="inactive"), {}, "yayindaki ilani degil"),
    "baska magazanin ilani": (Sahte(shop_id=2), {}, "yayindaki ilani degil"),
    "hedef taslak": (Sahte(hedef=dict(state="draft")), {}, "link verilecek ilan"),
    "yedekten sonra taslaga dondu": (Sahte(ara=lambda s, n: n == 2 and s.ilan.update(state="draft")), {}, "yazilmadi"),
    "yedekten sonra metin degisti": (Sahte(ara=lambda s, n: n == 2 and s.ilan.update(description="x")), {}, "yedekten sonra degisti"),
    "yanit baska ilanin": (Sahte(listing_id=4647000001), {}, "yayindaki ilani degil"),
    "cift kodlanmis isaret": (Sahte(IKILI.replace("WHY", "&lt; WHY", 1) if "WHY" in IKILI else "&lt;" + IKILI), {}, "cift kodlanmis"),
    "liste yok": (Sahte(IKILI.replace("MORE FROM OUR SHOP", "MORE")), {}, "listesi yok"),
    "iki liste": (Sahte("MORE FROM OUR SHOP\n" + IKILI), {}, "listesi yok"),
    "listeden sonra baska metin": (Sahte(IKILI + "\nThank you"), {}, "beklenen bicimde degil"),
    "liste yabanci adresli": (Sahte(IKILI.replace("https://www.etsy.com/listing/4647046047", "https://example.com/1")), {}, "beklenen bicimde degil"),
    "ayni ilan baska adla var": (Sahte(IKILI + f"\n✦ Baska:\n{K.ADRES}{HEDEF}"), {}, "zaten baska bicimde"),
    "ayni ad baska ilanla var": (Sahte(), dict(ad="Couple Poster for Any Two Signs"), "zaten baska bicimde"),
    "beyan cumlesi yok": (Sahte(re.sub(r"ARTWORK NOTE.*?(?=MORE FROM)", "", IKILI, flags=re.S)), {}, "beyan"),
    "kota az": (Sahte(kota=75), {}, "kalan kota"),
    "confirm yok": (Sahte(), dict(confirm=""), "--confirm"),
    "geri icin yaz confirm'i": (Sahte(), dict(mod="geri", confirm="ILAN_LINK_YAZ"), "--confirm"),
    "kendine link": (Sahte(), dict(hedef=LID), "numarasi gecersiz"),
    "numara bozuk": (Sahte(), dict(hedef="46471627x2"), "numarasi gecersiz"),
    "adda uzun tire": (Sahte(), dict(ad="Set of 3 \u2014 Prints"), "adi gecersiz"),
    "adda satir sonu": (Sahte(), dict(ad="Set of 3\nPrints"), "adi gecersiz"),
    "adda iki nokta": (Sahte(), dict(ad="Set of 3 Prints:"), "adi gecersiz"),
    "adda yasak soz": (Sahte(), dict(ad="Premium Set of 3 Prints"), ""),
}
for ad, (S, ek, soz) in ONUNDE.items():
    r, _, _ = kos(S, **ek)
    kontrol(f"DUR, yazim yok: {ad}", durdu(r, soz) and not S.yazim)

S = Sahte(IKILI + "\n" + EK.strip())
kontrol("geri: link basta degilse DUR", durdu(kos(S, "geri")[0], "basinda degil") and not S.yazim)
api = K.Istemci(Token())
E.requests.request = Sahte().request
for m, y, d in (("PATCH", f"/shops/1/listings/{LID}", {"description": "x", "state": "active"}), ("PATCH", f"/shops/1/listings/{HEDEF}", {"description": "x"}),
                ("PUT", f"/listings/{LID}/inventory", {"description": "x"}), ("DELETE", f"/shops/1/listings/{LID}", None)):
    api.izin = (f"/shops/1/listings/{LID}", {"description": "x"})
    try:
        api._call(m, y, data=d)
        ok = False
    except SystemExit as e:
        ok = "YASAK" in str(e.code)
    kontrol(f"istemci yasagi: {m} {y} {list(d or {})}", ok)

api.izin = (f"/shops/1/listings/{LID}", {"description": "x"})
for ad, f in (("dosya yukleme", lambda: api.post_file(f"/shops/1/listings/{LID}/images", {})), ("ek params", lambda: api._call("PATCH", api.izin[0], data=api.izin[1], params={"state": "active"})),
              ("ek json", lambda: api._call("PATCH", api.izin[0], data=api.izin[1], json_body={"state": "active"}))):
    try:
        f()
        ok = False
    except SystemExit as e:
        ok = "YASAK" in str(e.code)
    kontrol(f"istemci yasagi: {ad}", ok)
api2 = K.Istemci(Token())
S = Sahte()
E.requests.request = S.request
K.yaz(api2, "1", LID, K.oku(api2, "1", LID), K.yeni_metin(IKILI, "yaz", HEDEF, AD), tempfile.mkdtemp())
kontrol("izin tek kullanimlik", len(S.yazim) == 1 and api2.izin is None)

print(f"SONUC {'FAIL ' + str(HATA) if HATA else 'PASS'}")
sys.exit(1 if HATA else 0)
