#!/usr/bin/env python3
"""camstd_taslak.py testi (cam odul + standee 156 Etsy taslagi). AG KAPALI (TEST AGI kurali, emsal scripts/sosyal/test_metricool_yedek.py:19-25):
gercek Etsy yok; ortak istemcinin (etsy_common.Etsy) requests.request / requests.post cagrilari bellekteki sahte Etsy'ye gider, yani
gercek kapilar (html_coz, AI beyan, metin yasak, kota tabani) kosar. Her kapi bilinen PASS + bilinen FAIL. Calistir: python -I test_camstd_taslak.py
Mutasyon denemesi icin CAMSTD_MODUL_DIR = bozulmus kopyanin klasoru (bu test o klasordeki camstd_taslak.py'yi yukler).
Istege bagli: CAMSTD_GERCEK_METIN = yeni_urun_plan/ilan_metni klasoru (gercek 156 satir metin kapisindan gecer; yoksa ATLANDI)."""
import socket
import urllib.request


def poster_kutulari(kaynak=None, cift="LEO_LEO"):
    """Poster kutulari kaynak koddan: pod_listing_create.py'deki NAME_INSTRUCTION / MESSAGE_INSTRUCTION sabitleri ve
    personalization_questions fonksiyonu AST ile ayiklanir (modul import edilmez: agir bagimliliklar), verilen cift icin cagrilir.
    -> [(question_text, instructions, required, max_allowed_characters)]"""
    import ast
    kaynak = kaynak if kaynak is not None else (Path(__file__).resolve().parent / "pod_listing_create.py").read_text(encoding="utf-8")
    agac = ast.parse(kaynak)
    sec = [n for n in agac.body if (isinstance(n, ast.Assign) and any(getattr(t, "id", "") in ("NAME_INSTRUCTION", "MESSAGE_INSTRUCTION")
                                                                       for t in n.targets))
           or (isinstance(n, ast.FunctionDef) and n.name == "personalization_questions")]
    if len(sec) != 3:
        raise SystemExit(f"DUR: pod_listing_create.py poster kutu kaynagi bulunamadi ({len(sec)}/3)")
    ad = {}
    exec(compile(ast.Module(body=sec, type_ignores=[]), "pod_listing_create.py", "exec"), ad)
    return [(q["question_text"], q["instruction"], q["required"], q["max_allowed_characters"]) for q in ad["personalization_questions"](cift)]


def _ag_yok(*a, **k):
    raise AssertionError("gercek ag acilmaya calisildi")


socket.socket = _ag_yok
socket.create_connection = _ag_yok
urllib.request.urlopen = _ag_yok

import ast  # noqa: E402
import csv  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402
import re  # noqa: E402
import shutil  # noqa: E402
import struct  # noqa: E402
import sys  # noqa: E402
import tempfile  # noqa: E402
import time  # noqa: E402
import zlib  # noqa: E402
from datetime import datetime, timezone  # noqa: E402
from pathlib import Path  # noqa: E402

MOD_DIR = Path(os.environ.get("CAMSTD_MODUL_DIR") or Path(__file__).resolve().parent)
sys.path.insert(0, str(MOD_DIR))
import requests  # noqa: E402
import etsy_common as EC  # noqa: E402
import camstd_taslak as C  # noqa: E402

time.sleep = lambda *_: None          # Etsy tempo (0.25 sn) ve 404 beklemeleri testte beklenmez
SHOP = "39729443"
os.environ["ETSY_SHOP_ID"] = SHOP
os.environ.pop(C.ONAY, None)
SONUC = []


def k(ad, kosul, ayr=""):
    SONUC.append(bool(kosul))
    print(("PASS " if kosul else "FAIL ") + ad + ("" if kosul else f" | {str(ayr)[:300]}"), flush=True)


def hata_ver(f):
    """f() -> (SystemExit mesaji | None, kod)."""
    try:
        f()
        return None, None
    except SystemExit as e:
        return str(e.code), e.code


# ------------------------------------------------------------------ sahte Etsy
class Yanit:
    def __init__(self, kod, js, kalan):
        self.status_code, self._js = kod, js
        self.headers = {"x-remaining-today": str(kalan)}
        self.text = json.dumps(js)[:300]

    def json(self):
        return self._js


class SahteEtsy:
    def __init__(self, kalan=5000):
        self.kalan, self.istekler, self.L, self.n = kalan, [], {}, 7000000000
        self.aktif_et, self.hata = None, {}     # aktif_et: bu yazimdan sonra ilan active olur; hata: {yol_rx: [kod, kalan_sayi]}
        self.hata_sonra = {}                    # {yol_rx: [kod, kalan_sayi]}: istek ISLENIR, yanit hata kodu (5xx sonrasi kayit olusmus)
        self.kop = {}                           # {yol_rx: sayi}: istek ISLENIR, sonra baglanti kopar (zaman asimi taklidi)
        self.video_gorunmez = False             # video yuklendi ama GET videos bos (isleniyor)
        self.tuket = None                       # (yol_rx, kalan): eslesen GET'te kota disaridan bu degere duser (tek sefer)
        self.get_sonra = {}                     # {yol_rx: fn}: eslesen GET yanitlandiktan SONRA fn() bir kez (okuma arasi degisiklik taklidi)
        self.durum_deger = "active"             # aktif_et adiminda ilanin alacagi state
        self.say_ek = 0                         # ilan listesi count'una eklenir (kesik okuma taklidi)
        self.bolum, self.profil, self.hazirlik = [], {}, [dict(readiness_state_id=1530862376601, readiness_state="made_to_order",
                                                                min_processing_days=3, max_processing_days=5, shop_id=int(SHOP),
                                                                processing_days_display_label="3-5 days")]   # kuru 48499949432 olculen bicim
        self.ortak = [dict(production_partner_id=i, partner_name="Printing and Fulfillment Partner", location=y)
                      for i, y in ((5914871, "Riga, Latvia"), (5914869, "Charlotte, NC"), (5817638, "United States"))]
        self.iade = [dict(return_policy_id=C.IADE_ID, accepts_returns=False, accepts_exchanges=False)]
        self.agac = [dict(id=1, name="Home & Living", children=[dict(id=2001, name="Awards", children=[]),
                                                                dict(id=2002, name="Standees", children=[]),
                                                                dict(id=2003, name="Lamps", children=[])])]
        self.ozellik = {2001: [dict(property_id=500, name="Primary color", is_required=False, possible_values=[dict(value_id=1, name="Clear")])],
                        2002: [dict(property_id=501, name="Occasion", is_required=True, possible_values=[dict(value_id=7, name="Anniversary")])]}

    def kur_kayitlar(self):
        for u, U in C.URUN.items():
            self.hazirlik.append(dict(readiness_state_id=len(self.hazirlik) + 900, readiness_state="made_to_order",
                                      min_processing_days=U["hazirlik"][0], max_processing_days=U["hazirlik"][1]))
            self.bolum.append(dict(shop_section_id=len(self.bolum) + 61000000, title=U["bolum"]))
            pid = 320000000000 + len(self.profil)
            self.profil[pid] = dict(shipping_profile_id=pid, title=U["profil"], origin_country_iso="US",
                                    shipping_profile_destinations=[dict(destination_country_iso="US", primary_cost=dict(amount=990, divisor=100),
                                                                        secondary_cost=dict(amount=990, divisor=100)),
                                                                   dict(destination_country_iso=None, destination_region="none",
                                                                        primary_cost=dict(amount=990, divisor=100),
                                                                        secondary_cost=dict(amount=990, divisor=100))])

    def aktif_ilan(self, lid=4100000001, boyut=True):
        """Magazada var olan active ilan (kuru olcumu geri okuma GET'lerini bunda sayar)."""
        im = [dict(rank=i, listing_image_id=810000 + i, **(dict(full_width=3000, full_height=2250) if boyut else {})) for i in (1, 2)]
        self.L[lid] = dict(listing_id=lid, state="active", title="Var olan ilan", _inv=dict(products=[]), _ims=im, _vids=[], _per=[], _props={})

    def yaz(self):
        return [x for x in self.istekler if x[0] != "GET"]

    def _sayfa(self, liste, params):
        o, n = int((params or {}).get("offset", 0)), int((params or {}).get("limit", 100))
        return dict(count=len(liste) + self.say_ek, results=liste[o:o + n])

    def request(self, method, url, params=None, data=None, json=None, headers=None, timeout=None):
        assert url.startswith(EC.API), url
        p = url[len(EC.API):]
        self.istekler.append((method, p, params, data, json))
        if self.tuket and method == "GET" and re.search(self.tuket[0], p):
            self.kalan, self.tuket = self.tuket[1], None
        self.kalan -= 1
        for rx, h in list(self.hata.items()):
            if re.search(rx, p) and method != "GET" and h[1] > 0:
                h[1] -= 1
                return Yanit(h[0], {"error": "sahte"}, self.kalan)
        js = self._yol(method, p, params, data, json)
        for rx, h in list(self.hata_sonra.items()):
            if re.search(rx, p) and method != "GET" and h[1] > 0:
                h[1] -= 1
                return Yanit(h[0], {"error": "sahte (islendi)"}, self.kalan)
        if method == "GET":
            for rx in [rx for rx in self.get_sonra if re.search(rx, p)]:
                self.get_sonra.pop(rx)()
        self._kop(method, p)
        if js is None:
            return Yanit(404, {"error": "yok"}, self.kalan)
        return Yanit(201 if method == "POST" else 200, js, self.kalan)

    def post(self, url, files=None, data=None, headers=None, timeout=None):
        assert url.startswith(EC.API), f"token yenileme / dis adres beklenmiyor: {url}"
        p = url[len(EC.API):]
        self.istekler.append(("POST", p, None, data, "dosya"))
        self.kalan -= 1
        for rx, h in list(self.hata.items()):
            if re.search(rx, p) and h[1] > 0:
                h[1] -= 1
                return Yanit(h[0], {"error": "sahte"}, self.kalan)
        m = re.match(rf"^/shops/{SHOP}/listings/(\d+)/(images|videos)$", p)
        L = self.L[int(m.group(1))]
        # gonderilen dosya adi / mime / form verisi ayri kaydedilir (yuk ozetiyle karsilastirma, #124 inceleme DUSUK-1)
        ad_, _, mime_ = (files or {}).get("image" if m.group(2) == "images" else "video") or (None, None, None)
        L.setdefault("_gonder", []).append((m.group(2), ad_, mime_, dict(data or {})))
        if m.group(2) == "images":
            L["_ims"].append(dict(rank=int(data["rank"]), listing_image_id=800000 + len(L["_ims"]), full_width=3000, full_height=2250,
                                  alt_text=data.get("alt_text")))
            self._kop("POST", p)
            return Yanit(201, L["_ims"][-1], self.kalan)
        L["_vids"].append(dict(video_id=900001 + len(L["_vids"]), video_state="active"))
        self._kop("POST", p)
        return Yanit(201, L["_vids"][-1], self.kalan)

    def _kop(self, method, p):
        for rx, n in list(self.kop.items()):
            if method != "GET" and n > 0 and re.search(rx, p):
                self.kop[rx] = n - 1
                raise requests.exceptions.ConnectionError("sahte kopma (istek islendi, yanit gelmedi)")

    def _aktif(self, L, ne):
        if self.aktif_et == ne:
            L["state"] = self.durum_deger

    def _yol(self, m, p, params, data, js):  # noqa: C901
        S = SHOP
        if m == "GET":
            if p == f"/shops/{S}":
                return {}
            if p == "/seller-taxonomy/nodes":
                return dict(results=self.agac)
            r = re.match(r"^/seller-taxonomy/nodes/(\d+)/properties$", p)
            if r:
                return dict(results=self.ozellik.get(int(r.group(1)), []))
            if p == f"/shops/{S}/shipping-profiles":
                return self._sayfa([dict(shipping_profile_id=i, title=x["title"]) for i, x in self.profil.items()], params)
            r = re.match(rf"^/shops/{S}/shipping-profiles/(\d+)$", p)
            if r:
                return self.profil.get(int(r.group(1)))
            if p == f"/shops/{S}/sections":
                return self._sayfa(self.bolum, params)
            if p == f"/shops/{S}/readiness-state-definitions":
                return self._sayfa(self.hazirlik, params)
            if p == f"/shops/{S}/production-partners":
                return dict(count=len(self.ortak), results=self.ortak)
            if p == f"/shops/{S}/policies/return":
                return dict(count=len(self.iade), results=self.iade)
            if p == f"/shops/{S}/listings":
                st = (params or {}).get("state")
                return self._sayfa([dict(listing_id=i, title=L["title"], state=L["state"]) for i, L in sorted(self.L.items()) if L["state"] == st], params)
            r = re.match(r"^/listings/(\d+)(/inventory|/images|/videos|/personalization)?$", p)
            if r:
                L = self.L.get(int(r.group(1)))
                if L is None:
                    return None
                return {None: lambda: {a: v for a, v in L.items() if not a.startswith("_")}, "/inventory": lambda: L["_inv"],
                        "/images": lambda: dict(results=L["_ims"]), "/videos": lambda: dict(results=[] if self.video_gorunmez else L["_vids"]),
                        "/personalization": lambda: dict(personalization_questions=L["_per"])}[r.group(2)]()
            r = re.match(rf"^/shops/{S}/listings/(\d+)/properties$", p)
            if r:
                return dict(results=list(self.L[int(r.group(1))]["_props"].values()))
            raise AssertionError(f"sahte Etsy: taklit edilmeyen GET {p}")
        if m == "POST" and p == f"/shops/{S}/listings":
            self.n += 1
            d = data
            self.L[self.n] = dict(listing_id=self.n, state="draft", title=d["title"], description=d["description"], tags=d["tags"].split(","),
                                  materials=d["materials"].split(","), who_made=d["who_made"], when_made=d["when_made"], listing_type=d["type"],
                                  taxonomy_id=int(d["taxonomy_id"]), shipping_profile_id=int(d["shipping_profile_id"]),
                                  return_policy_id=int(d["return_policy_id"]), shop_section_id=int(d["shop_section_id"]),
                                  production_partners=[dict(production_partner_id=int(d["production_partner_ids"]))],
                                  price=dict(amount=round(float(d["price"]) * 100), divisor=100, currency_code="USD"),
                                  _inv=dict(products=[]), _ims=[], _vids=[], _per=[], _props={})
            return dict(listing_id=self.n)
        if m == "POST" and p == f"/shops/{S}/readiness-state-definitions":
            assert data["processing_time_unit"] in ("days", "weeks"), data   # Etsy enum (ornament_taslak.py:223; business_days 400)
            c_ = 7 if data["processing_time_unit"] == "weeks" else 1          # yanit birim dondurmez, gun cinsinden
            x = dict(readiness_state_id=950 + len(self.hazirlik), readiness_state=data["readiness_state"],
                     min_processing_days=int(data["min_processing_time"]) * c_, max_processing_days=int(data["max_processing_time"]) * c_)
            self.hazirlik.append(x); return x
        if m == "POST" and p == f"/shops/{S}/sections":
            x = dict(shop_section_id=62000000 + len(self.bolum), title=data["title"]); self.bolum.append(x); return x
        if m == "POST" and p == f"/shops/{S}/shipping-profiles":
            pid = 321000000000 + len(self.profil)
            self.profil[pid] = dict(shipping_profile_id=pid, title=data["title"], origin_country_iso=data["origin_country_iso"],
                                    shipping_profile_destinations=[dict(destination_country_iso=data["destination_country_iso"],
                                                                        primary_cost=dict(amount=round(data["primary_cost"] * 100), divisor=100),
                                                                        secondary_cost=dict(amount=round(data["secondary_cost"] * 100), divisor=100))])
            return self.profil[pid]
        r0 = re.match(rf"^/shops/{S}/shipping-profiles/(\d+)/destinations$", p)
        if m == "POST" and r0:
            sp = self.profil[int(r0.group(1))]
            x = dict(shipping_profile_destination_id=330000000000 + len(sp["shipping_profile_destinations"]),
                     destination_country_iso=data.get("destination_country_iso"), destination_region=data.get("destination_region"),
                     primary_cost=dict(amount=round(data["primary_cost"] * 100), divisor=100),
                     secondary_cost=dict(amount=round(data["secondary_cost"] * 100), divisor=100),
                     min_delivery_days=data.get("min_delivery_days"), max_delivery_days=data.get("max_delivery_days"))
            sp["shipping_profile_destinations"].append(x)
            return x
        r = re.match(rf"^/(?:shops/{S}/)?listings/(\d+)(/inventory|/personalization|/properties/(\d+))?$", p)
        if r:
            L = self.L[int(r.group(1))]
            if m == "PUT" and r.group(2) == "/inventory":
                L["_inv"] = dict(products=[dict(sku=x["sku"], property_values=[], offerings=[dict(o, price=dict(amount=round(o["price"] * 100), divisor=100))
                                                                                                for o in x["offerings"]]) for x in js["products"]])
                self._aktif(L, "inventory"); return L["_inv"]
            if m == "POST" and r.group(2) == "/personalization":
                L["_per"] = js["personalization_questions"]; self._aktif(L, "personalization"); return js
            if m == "PUT" and r.group(3):
                pid = int(r.group(3))
                L["_props"][pid] = dict(property_id=pid, value_ids=[int(v) for v in data["value_ids"].split(",")], values=data["values"].split(","))
                return L["_props"][pid]
            if m == "PATCH" and r.group(2) is None:
                L["state"] = data["state"]; return {a: v for a, v in L.items() if not a.startswith("_")}
        raise AssertionError(f"sahte Etsy: taklit edilmeyen {m} {p}")


def sahte_kur(f):
    requests.request = f.request
    requests.post = f.post
    EC.requests.request, EC.requests.post = f.request, f.post


# ------------------------------------------------------------------ fixture
ORTAK = ["zodiac couple gift", "astrology gift", "anniversary gift", "personalized gift", "couple names gift", "gift for girlfriend",
         "gift for wife", "tag one", "tag two", "tag three", "tag four", "tag five", "tag six"]


GORSELLI = ["CANCER_LIBRA", "AQUARIUS_AQUARIUS", "AQUARIUS_ARIES", "AQUARIUS_CANCER"]   # pilot 2 + parti5 (5 ilan) gorselli


def talimat(urun, cift):
    """CSV talimat bicimi (Serdar 10 Ara, madde 43/44: kutu etiketleriyle ayni sira, mesaj zorunlu): sol = cift anahtarindaki ilk burc."""
    a, b = (x.capitalize() for x in cift.split("_"))
    bas = f"Name under {a} (left), name under {a} (right)" if a == b else f"Name under {a}, name under {b}"
    fiil = "engraved" if urun == "cam" else "printed"
    return (f"{bas} (up to 11 letters each, {fiil} in capitals) and a message (up to {C.URUN[urun]['mesaj']} characters, "
            "including spaces). Latin script only, accents OK. We send a preview via Etsy Messages within 12 hours and make it only after you approve.")


def jpeg(yol, w, h, tuz):
    yol.parent.mkdir(parents=True, exist_ok=True)
    yol.write_bytes(b"\xff\xd8\xff\xe0" + struct.pack(">H", 4) + b"JF" + b"\xff\xc0" + struct.pack(">H", 17) + b"\x08"
                    + struct.pack(">HH", h, w) + b"\x03" + b"\x00" * 9 + b"\xff\xd9" + tuz.encode())


def png(yol, w, h, tuz):
    yol.parent.mkdir(parents=True, exist_ok=True)
    ihdr = b"IHDR" + struct.pack(">II", w, h) + bytes([8, 2, 0, 0, 0])
    yol.write_bytes(b"\x89PNG\r\n\x1a\n" + struct.pack(">I", 13) + ihdr + struct.pack(">I", zlib.crc32(ihdr)) + tuz.encode())


def fixture(d):
    with open(d / "metin.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["sku", "urun", "cift", "baslik", "baslik_uzunluk", "etiketler(13, ;)", "kisisellestirme_talimati"])
        for u, U in C.URUN.items():
            for c in C.CIFTLER:
                t = C.baslik_beklenen({"urun": u, "cift": c})
                w.writerow([f"{U['onek']}-{c}", u, c, t, len(t), ";".join(ORTAK), talimat(u, c)])
    (d / "cam.txt").write_text("Personalized zodiac couple glass plaque with your two names, engraved.\n\n" + EC.ARTWORK_NOTE_CAM["en"] + "\n", encoding="utf-8")
    (d / "std.txt").write_text("Personalized zodiac couple acrylic plaque with your two names, printed.\n\n" + EC.ARTWORK_NOTE_CAM["en"] + "\n", encoding="utf-8")
    satir = []
    for cf in GORSELLI:
        for sku, pre in ((f"CAM-{cf}", "cam"), (f"STD-{cf}", "std")):
            for s in (1, 2, 3):
                # #124 inceleme DUSUK-3: STD pilotun 3. gorseli png (mime image/png), CAM pilotun 2. alt metni bas/son bosluklu (yazimda kirpilir)
                uz = "png" if (sku, s) == (f"STD-{GORSELLI[0]}", 3) else "jpg"
                p = d / "galeri" / cf / f"{pre}_g{s}.{uz}"
                (png if uz == "png" else jpeg)(p, 3000, 2250, f"{sku}{s}")
                alt = f"  {pre} view {s} " if (sku, s) == (f"CAM-{GORSELLI[0]}", 2) else f"{pre} view {s}"
                satir.append([sku, s, "gorsel", f"{cf}/{pre}_g{s}.{uz}", C.sha256(p), alt])
            v = d / "galeri" / cf / f"{pre}_video.mp4"
            v.write_bytes(b"\x00\x00\x00\x18ftypmp42" + sku.encode())
            satir.append([sku, 0, "video", f"{cf}/{pre}_video.mp4", C.sha256(v), ""])
    # bozuk sira satiri (#124 inceleme DUSUK-3): gorselsiz bir ilanda sira sayi degil -> o ilanin gorsel kapisi FAIL, liste okumasi cokmez
    bz = d / "galeri" / "ARIES_ARIES" / "cam_g1.jpg"
    jpeg(bz, 3000, 2250, "bozuk_sira")
    satir.append(["CAM-ARIES_ARIES", "1x", "gorsel", "ARIES_ARIES/cam_g1.jpg", C.sha256(bz), "cam view 1"])
    gorsel_liste_yaz(d / "gorsel.csv", satir)
    karar = {"cam": {"taxonomy_id": 2001, "production_partner_id": 5914869,
                     "nitelikler": [{"property_id": 500, "value_ids": [1], "values": ["Clear"]}],
                     "kargo": {"origin_postal_code": "71203", "min_delivery_days": 2, "max_delivery_days": 6}},
             "standee": {"taxonomy_id": 2002, "production_partner_id": 5817638,
                         "nitelikler": [{"property_id": 501, "value_ids": [7], "values": ["Anniversary"]}],
                         "kargo": {"origin_postal_code": "10001", "min_delivery_days": 2, "max_delivery_days": 6}},
             "kisisel_onay": True}
    (d / "karar.json").write_text(json.dumps(karar), encoding="utf-8")
    tok = d / "token.json"
    tok.write_text(json.dumps(dict(keystring="k", shared_secret="s", refresh_token="r", access_token="a", expires_in=3600,
                                   obtained_at=datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S"))), encoding="utf-8")
    return dict(metin=str(d / "metin.csv"), aciklama_cam=str(d / "cam.txt"), aciklama_standee=str(d / "std.txt"),
                gorsel_liste=str(d / "gorsel.csv"), gorsel_kok=str(d / "galeri"), karar=str(d / "karar.json"))


def gorsel_liste_yaz(p, satir):
    with open(p, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["sku", "sira", "tur", "yol", "sha256", "alt_metin"])
        w.writerows(satir)


def il_by(il, sku):
    return next(x for x in il if x["sku"] == sku)


def argv(gi, out, *mod):
    return list(mod) + ["--metin", gi["metin"], "--aciklama-cam", gi["aciklama_cam"], "--aciklama-standee", gi["aciklama_standee"],
                        "--gorsel-liste", gi["gorsel_liste"], "--gorsel-kok", gi["gorsel_kok"], "--karar", gi["karar"], "--out", str(out)]


def istemci(sinif, tok):
    s = EC.TokenStore(str(tok), "k", "s")
    return sinif(s)


# ------------------------------------------------------------------ testler
def main():
    kok = Path(tempfile.mkdtemp(prefix="camstd_"))
    try:
        gi = fixture(kok)
        tok = kok / "token.json"
        os.environ["TOKEN_FILE"] = str(tok)
        il, yapi = C.ilanlar_yukle(gi["metin"], gi["aciklama_cam"], gi["aciklama_standee"])
        k("girdi yapisi 156 satir PASS + yazim sirasi pilot ilk", not yapi and len(il) == 156 and il[0]["sku"] == C.PILOT
          and il[1]["sku"] == "STD-CANCER_LIBRA", yapi)
        I = {x["sku"]: x for x in il}
        rows = list(csv.reader(open(gi["metin"], encoding="utf-8")))
        rows[2][3] = rows[1][3]
        with open(kok / "metin_cift.csv", "w", newline="", encoding="utf-8") as f_:
            csv.writer(f_).writerows(rows)
        _, y2 = C.ilanlar_yukle(str(kok / "metin_cift.csv"), gi["aciklama_cam"], gi["aciklama_standee"])
        k("girdi yapisi FAIL: iki ilanda ayni baslik (cift ilan korumasi baslik eslesmesine dayanir)", any("tekrarli baslik" in x for x in y2), y2)
        pil = I[C.PILOT]

        # --- A metin kapilari (bilinen PASS + bilinen FAIL)
        k("A1 PASS cam CANCER_LIBRA", C.metin_kontrol(pil) == [], C.metin_kontrol(pil))
        k("A2 PASS standee LEO_LEO (ayni burc)", C.metin_kontrol(I["STD-LEO_LEO"]) == [], C.metin_kontrol(I["STD-LEO_LEO"]))

        _SO = C.sorular

        def fail(ad, ilan, parca, sorular=None):
            if sorular:
                C.sorular = sorular                  # kutu kodu bozulmus gibi (metin_kontrol kutulari sorular()'dan alir); hemen geri
            try:
                h = C.metin_kontrol(ilan)
            finally:
                C.sorular = _SO
            k(ad, any(parca in x for x in h), h)
        fail("A3 FAIL beyansiz aciklama", dict(pil, aciklama="Personalized glass plaque."), "beyan")
        fail("A4 FAIL eski 'AI tools' cumlesi (yeni not olsa da)", dict(pil, aciklama=pil["aciklama"] + "\n" + EC.AI_BEYAN["en"] + "."), "eski AI")
        fail("A5 FAIL 14 etiket", dict(pil, etiketler=ORTAK + ["tag seven"]), "etiket sayisi")
        fail("A6 FAIL 21 karakterli etiket", dict(pil, etiketler=ORTAK[:12] + ["x" * 21]), "20 karakteri")
        fail("A7 FAIL 141 karakter baslik", dict(pil, baslik=pil["baslik"] + "x" * (141 - len(pil["baslik"]))), "baslik 141")
        k("A7b 140 karakter baslik uzunluk kapisini gecer (kalip kapisi ayri FAIL)", [e for e in C.metin_kontrol(dict(pil, baslik=pil["baslik"] + "x" * (140 - len(pil["baslik"])))) if "baslik" in e and "kalibi" not in e] == [])
        fail("A8 FAIL 'poster' baslikta", dict(pil, baslik=pil["baslik"] + " Poster"), "poster")
        fail("A9 FAIL camda 'crystal'", dict(pil, aciklama=pil["aciklama"] + " Crystal clear."), "crystal")
        fail("A10 FAIL standee'de 'wooden'", dict(I["STD-CANCER_LIBRA"], aciklama=I["STD-CANCER_LIBRA"]["aciklama"] + " wooden base"), "wooden")
        fail("A11 FAIL orta tire", dict(pil, baslik=pil["baslik"].replace(",", " –", 1)), "tire")
        fail("A12 FAIL cam talimatinda eski mesaj siniri 32", dict(pil, talimat=pil["talimat"].replace("35 characters", "32 characters")), "mesaj siniri")
        # --- A17-A24 kisisellestirme kutulari: poster ilanlariyla birebir (Serdar 10 Ara; KARARLAR_20261210 madde 43/44: ucu de ZORUNLU,
        # isim etiketleri ilana ozel "Name Under <Burc>", ayni burcta "(Left)" / "(Right)"). #123 inceleme ORTA-1: poster kutulari teste elle
        # yazilmaz; poster kaynagindan (pod_listing_create.py personalization_questions) AST ile, ilanin KENDI cifti icin okunur (78 cift).
        PK = (Path(__file__).resolve().parent / "pod_listing_create.py").read_text(encoding="utf-8")
        KAYNAK_TAS = (MOD_DIR / "camstd_taslak.py").read_text(encoding="utf-8")
        POSTER_C = {c: poster_kutulari(PK, c) for c in C.CIFTLER}
        kutular = {(x["urun"], x["cift"]): [(q["question_text"], q["instructions"], q["required"], q["max_allowed_characters"])
                                            for q in C.sorular(x)] for x in il}
        k("A17 156 ilanin hepsinde (cam + standee, ayni ve farkli burc) 3 kutu kendi ciftinin poster kutusuyla birebir",
          len(kutular) == 156 and all(v == (POSTER_C[c] if u == "standee" else [(a, b_.replace("Printed", "Engraved"), r, m) for a, b_, r, m in POSTER_C[c]]) for (u, c), v in kutular.items()),
          [(kv, POSTER_C[kv[0][1]]) for kv in kutular.items() if kv[1] != POSTER_C[kv[0][1]]][:2])
        POSTER = POSTER_C["CANCER_LIBRA"]
        k("A17b poster kaynagi okundu (CANCER_LIBRA: Name Under Cancer / Name Under Libra / Your message, ucu zorunlu, sinir 11/11/35; "
          "LEO_LEO: (Left) / (Right))",
          [t for t, *_ in POSTER] == ["Name Under Cancer", "Name Under Libra", "Your message"] and [m for *_, m in POSTER] == [11, 11, 35]
          and [r for _, _, r, _ in POSTER] == [True, True, True]
          and [t for t, *_ in POSTER_C["LEO_LEO"]][:2] == ["Name Under Leo (Left)", "Name Under Leo (Right)"], (POSTER, POSTER_C["LEO_LEO"]))
        k("A17c bilinen FAIL: kaynakta isim talimati degisirse A17 karsilastirmasi tutmaz",
          poster_kutulari(PK.replace('NAME_INSTRUCTION = "Up to 11 letters.', 'NAME_INSTRUCTION = "Up to 12 letters.'), "CANCER_LIBRA")[0][1] != POSTER[0][1])
        k("A17e bilinen FAIL: kaynakta mesaj kutusu istege bagli olursa A17 karsilastirmasi tutmaz (mesaj zorunlu)",
          poster_kutulari(PK.replace('"question_text": "Your message", "instruction": MESSAGE_INSTRUCTION, "question_type": "text", "required": True',
                                     '"question_text": "Your message", "instruction": MESSAGE_INSTRUCTION, "question_type": "text", "required": False'),
                          "CANCER_LIBRA")[2] != POSTER[2])
        try:
            poster_kutulari(PK.replace("def personalization_questions(", "def personalization_q_eski(")); _a17d = False
        except SystemExit as e:
            _a17d = "kaynagi bulunamadi" in str(e)
        k("A17d bilinen FAIL: kaynakta fonksiyon yoksa DUR (sessiz gecmez)", _a17d)
        k("A18 kutu etiketleri: farkli burc 'Name Under <Burc>' (sol = alfabetik ilk), ayni burc '(Left)' / '(Right)', mesaj 'Your message'",
          C.kutu_etiketleri("LIBRA_CANCER") == ("Name Under Cancer", "Name Under Libra", "Your message")
          and C.kutu_etiketleri("LEO_LEO") == ("Name Under Leo (Left)", "Name Under Leo (Right)", "Your message"), C.kutu_etiketleri("LEO_LEO"))
        fail("A18b FAIL eski etiket (Left name) kutuda", dict(pil), "siparis hattinda tanimsiz",
             sorular=lambda il_: [dict(q_, question_text=e_) for q_, e_ in zip(_SO(il_), ("Left name", "Right name", "Your message"))])
        fail("A18c FAIL mesaj kutusu istege bagli", dict(pil), "uc kutu da zorunlu",
             sorular=lambda il_: _SO(il_)[:2] + [dict(_SO(il_)[2], required=False)])
        sip = (Path(__file__).resolve().parents[1] / "camstd" / "siparis_cam_std.py").read_text(encoding="utf-8")
        _ss = {}
        _ka = ast.parse(sip); exec(compile(ast.Module(body=[n for n in _ka.body if (isinstance(n, ast.FunctionDef) and n.name == "kutu_etiketleri")
                                                         or (isinstance(n, ast.Assign) and any(getattr(t, "id", "") == "ALAN_MESAJ" for t in n.targets))],
                                           type_ignores=[]), "siparis_cam_std.py", "exec"), _ss)
        k("A19 siparis hatti (siparis_cam_std.kutu_etiketleri) 78 ciftte ayni etiketleri bekler; sinirlar ayni (kaynak metin)",
          all(_ss["kutu_etiketleri"](*sorted(c.split("_"))) == C.kutu_etiketleri(c) for c in C.CIFTLER)
          and "SINIR = {'cam': dict(isim=11, mesaj=35), 'standee': dict(isim=11, mesaj=35)}" in sip
          and (C.URUN["cam"]["mesaj"], C.URUN["standee"]["mesaj"], C.URUN["cam"]["isim"], C.URUN["standee"]["isim"]) == (35, 35, 11, 11))
        fail("A20 FAIL talimatta sol/sag burclar ters (sol alfabetik ilk burc olmali)",
             dict(pil, talimat=pil["talimat"].replace("Name under Cancer, name under Libra", "Name under Libra, name under Cancer")), "sol/sag")
        fail("A20b FAIL talimatta sol/sag burclar ters (ayni burc ciftinde (left)/(right) eksik)",
             dict(I["STD-LEO_LEO"], talimat=I["STD-LEO_LEO"]["talimat"].replace(" (left), name under Leo (right)", ", name under Leo")), "sol/sag")
        fail("A21 FAIL ayni burc ciftinde baska ciftin talimati", dict(I["STD-LEO_LEO"], talimat=talimat("standee", "LEO_VIRGO")), "sol/sag")
        fail("A22 FAIL eski CSV talimati (Left name (under ...))", dict(pil, talimat="Left name (under Cancer), right name (under Libra) (up to 11 letters "
                                                                "each, printed in capitals) and a message (up to 35 characters). Latin script only, accents OK."), "sol/sag")
        fail("A22b FAIL talimat mesaji istege bagli diyor (mesaj zorunlu)",
             dict(pil, talimat=pil["talimat"].replace("and a message (up to", "and an optional message (up to")), "istege bagli")
        # #123 2. tur YUKSEK-1: aciklama da mesaji zorunlu der; eski tek kutu cumlesi FAIL (v4 aciklamasinin adim 1'i birebir)
        fail("A22c FAIL aciklamada eski adim 1 (optional message + tekil personalization box)",
             dict(pil, aciklama=pil["aciklama"] + "\n1. Type the two names and an optional message in the personalization box."), "istege bagli")
        fail("A22d FAIL aciklamada yalniz 'optional'", dict(pil, aciklama=pil["aciklama"] + " Message is Optional."), "istege bagli")
        fail("A22e FAIL aciklamada tekil 'personalisation box'",
             dict(pil, aciklama=pil["aciklama"] + " Type the names in the personalisation  box."), "tek kisisellestirme kutusu")
        k("A22f PASS aciklamada v5 adim 1 (uc zorunlu kutu)", not C.metin_kontrol(dict(pil, aciklama=pil["aciklama"] + "\n1. Fill in all three required boxes: "
                                                                                   'a name in each "Name Under" box (one per zodiac sign; Left and Right if both signs are the same) '
                                                                                   'and your message in "Your message".')), "")
        fail("A23 FAIL talimat isim siniri 12", dict(pil, talimat=pil["talimat"].replace("up to 11 letters each", "up to 12 letters each")), "isim siniri")
        fail("A24 FAIL talimatta mesaj siniri yok (isim siniri mesaj sanilmaz)",
             dict(pil, talimat=pil["talimat"].replace("a message (up to 35 characters, including spaces)", "a message")), "mesaj siniri")
        # #123 inceleme D2 / C9: talimat isim siniri deseni gevsetilmez ("(up to N letters each" bicimi aynen aranir)
        fail("A25 FAIL talimatta isim siniri 'each' olmadan (bicim bozuk)",
             dict(pil, talimat=pil["talimat"].replace("(up to 11 letters each,", "(up to 11 letters,")), "isim siniri")
        fail("A26 FAIL talimatta isim siniri parantezsiz",
             dict(pil, talimat=pil["talimat"].replace("(up to 11 letters each,", "up to 11 letters each,")), "isim siniri")
        k("A27 PASS CSV bicimi (up to 11 letters each, ...) kabul", "(up to 11 letters each," in pil["talimat"] and C.metin_kontrol(pil) == [],
          C.metin_kontrol(pil))
        # #123 inceleme D2 / C10: question_type Etsy'nin canli degeri "text_input" (poster 4570143815 GET, 10 Ara); yazim hatasi FAIL
        tipler = {q["question_type"] for x in il for q in C.sorular(x)}
        k("A28 156 ilanin 3 kutusunda question_type yalniz 'text_input'", tipler == {"text_input"}, str(tipler))
        k("A29 geri okuma karsilastirmasi question_type'i icerir (yazim hatasi geri okumada da FAIL)",
          'q.get("question_type")) for q in per]' in KAYNAK_TAS and 'q["question_type"]) for q in Q]' in KAYNAK_TAS)
        fail("A13 FAIL baslik baska cift (satir kaymasi)", dict(pil, baslik=I["CAM-LEO_LEO"]["baslik"]), "baslik cift")
        fail("A14 FAIL poster ARTWORK NOTE'u (frame)", dict(pil, aciklama=pil["aciklama"] + "\n" + EC.ARTWORK_NOTE["en"]), "poster ARTWORK")
        fail("A15 FAIL 'premium'", dict(pil, aciklama=pil["aciklama"] + " premium glass"), "premium")
        gk = os.environ.get("CAMSTD_GERCEK_METIN")
        if gk and Path(gk, "ILAN_METIN_156.csv").exists():
            g_il, g_y = C.ilanlar_yukle(str(Path(gk, "ILAN_METIN_156.csv")), str(Path(gk, "ACIKLAMA_CAM.txt")), str(Path(gk, "ACIKLAMA_STANDEE.txt")))
            kotu = [(x["sku"], C.metin_kontrol(x)) for x in g_il if C.metin_kontrol(x)]
            k("A16 gercek ILAN_METIN_156.csv: yapi PASS + 156/156 metin kapisi PASS", not g_y and len(g_il) == 156 and not kotu, (g_y, kotu[:3]))
        else:
            print("ATLANDI A16 gercek metin (CAMSTD_GERCEK_METIN yok)")

        # --- B gorsel kapilari
        G = C.gorsel_liste_yukle(gi["gorsel_liste"])
        g, v, h = C.gorsel_kontrol(pil, G[C.PILOT], gi["gorsel_kok"])
        k("B1 PASS pilot 3 gorsel + video, sha tutuyor", not h and len(g) == 3 and v is not None, h)
        sat = [dict(r) for r in G[C.PILOT]]
        k("B2 FAIL eksik gorsel", any("eksik dosya" in x for x in C.gorsel_kontrol(pil, [dict(sat[0], yol="CANCER_LIBRA/yok.jpg")] + sat[1:], gi["gorsel_kok"])[2]))
        k("B3 FAIL sha uyusmazligi", any("sha uyusmazligi" in x for x in C.gorsel_kontrol(pil, [dict(sat[0], sha256="0" * 64)] + sat[1:], gi["gorsel_kok"])[2]))
        k("B4 FAIL sira boslugu (1,3)", any("1..N" in x for x in C.gorsel_kontrol(pil, [sat[0], sat[2], sat[3]], gi["gorsel_kok"])[2]))
        kucuk = kok / "galeri" / "CANCER_LIBRA" / "cam_kucuk.jpg"; jpeg(kucuk, 1500, 1500, "k")
        k("B5 FAIL kisa kenar 1500 < 2000", any("kisa kenar" in x for x in C.gorsel_kontrol(
            pil, [dict(sat[0], yol="CANCER_LIBRA/cam_kucuk.jpg", sha256=C.sha256(kucuk))] + sat[1:], gi["gorsel_kok"])[2]))
        ssat = [dict(r) for r in G["STD-CANCER_LIBRA"]]
        k("B6 FAIL cam ilaninda std_ gorseli", any("baska urunun" in x for x in C.gorsel_kontrol(pil, [sat[0], ssat[1], sat[2]], gi["gorsel_kok"])[2]))
        k("B7 FAIL listede ilan yok", C.gorsel_kontrol(pil, None, gi["gorsel_kok"])[2] != [])

        # --- C onay degiskeni
        f = SahteEtsy(); sahte_kur(f)
        out = kok / "out"
        m1, _ = hata_ver(lambda: C.main(argv(gi, out, "--yaz", "pilot")))
        os.environ[C.ONAY] = "parti5"
        m2, _ = hata_ver(lambda: C.main(argv(gi, out, "--yaz", "pilot")))
        os.environ.pop(C.ONAY, None)
        m3, _ = hata_ver(lambda: C.main(argv(gi, out, "--profil-olustur")))
        k("C1 onay degiskeni yok / yanlis -> --yaz ve --profil-olustur calismaz, tek istek yok",
          all(m and C.ONAY in m for m in (m1, m2, m3)) and f.istekler == [], (m1, m2, m3, len(f.istekler)))

        # --- D profil-olustur (onayli): 2 hazirlik + 2 bolum + 2 profil; ikinci kosu idempotent
        os.environ[C.ONAY] = "profil-olustur"
        R = C.main(argv(gi, out, "--profil-olustur"))
        y1 = [x[1] for x in f.yaz()]
        R2 = C.main(argv(gi, out, "--profil-olustur"))
        y2 = [x[1] for x in f.yaz()]
        os.environ.pop(C.ONAY, None)
        _hd = [("NONE", 9.9, 9.9), ("US", 9.9, 9.9)]
        _dg = [x[3] for x in f.yaz() if x[1].endswith("/destinations")]
        # sabit beklenen (Serdar 11 Ara: kargo 9.90, ek urun de 9.90; Merkez 11 Ara: dunya teslim 7-21 gun); koddan turetilmez
        _dunya_bek = {"destination_region": "none", "primary_cost": 9.90, "secondary_cost": 9.90, "min_delivery_days": 7, "max_delivery_days": 21}
        k("D1 profil-olustur: 8 POST (hazirlik, bolum, profil, everywhere else hedefi x 2), yalniz izinli uclar, profil US + dunya 9.9/9.9",
          len(y1) == 8 and all(re.search(r"/(readiness-state-definitions|sections|shipping-profiles|shipping-profiles/\d+/destinations)$", p) for p in y1)
          and R["cam"]["hedef"] == _hd and R["standee"]["hedef"] == _hd
          and len(_dg) == 2 and all(d == _dunya_bek for d in _dg), (y1, R, _dg))
        k("D2 profil-olustur ikinci kosu yeni kayit acmaz", len(y2) == 8 and R2["olaylar"] and all(" var " in x for x in R2["olaylar"]), R2)
        k("D3 fiyat ve kargo (Serdar 11 Ara): cam 89.90, standee 59.90, kargo 9.90, ek urun de 9.90 (4.90 yok), hedef ABD + dunya",
          C.URUN["cam"]["fiyat"] == 89.90 and C.URUN["standee"]["fiyat"] == 59.90 and (C.KARGO["ilk"], C.KARGO["ek"]) == (9.90, 9.90)
          and C.kargo_hedef() == _hd, (C.URUN, C.KARGO))

        # --- D3-D6 profil-olustur 5xx / cift tanim (inceleme 10 Ara DUSUK 2): POST tek gonderim, sonra GET; cift tanimda secim yok
        def prof_kos(f_):
            sahte_kur(f_); os.environ[C.ONAY] = "profil-olustur"
            try:
                return hata_ver(lambda: C.main(argv(gi, kok / "outd", "--profil-olustur")))[0]
            finally:
                os.environ.pop(C.ONAY, None)

        def post_say(f_, uc):
            return len([1 for m_, p, *_ in f_.yaz() if p.endswith(uc)])
        f = SahteEtsy(); f.hata = {r"/readiness-state-definitions$": [500, 3]}
        m_ = prof_kos(f)
        k("D3 hazirlik POST 500 (islenmedi) -> tek POST, GET'te kayit yok -> DUR, yeniden gonderim yok",
          m_ and "yeniden gonderilmedi" in m_ and post_say(f, "/readiness-state-definitions") == 1 and f.hazirlik[1:] == [], (m_, f.yaz()))
        f = SahteEtsy(); f.hata_sonra = {r"/sections$": [503, 1]}
        m_ = prof_kos(f)
        R3 = json.load(open(kok / "outd" / "PROFIL_OLUSTUR.json")) if m_ is None else {"olaylar": []}
        k("D4 bolum POST 503 ama islendi -> tek POST, GET ile bulunur, ikinci bolum acilmaz; kosu tamamlanir",
          m_ is None and post_say(f, "/sections") == 2 and len(f.bolum) == 2 and any("GET ile bulundu" in x for x in R3["olaylar"]), (m_, R3["olaylar"]))
        f = SahteEtsy(); f.hata_sonra = {r"/shipping-profiles$": [500, 1]}; f.hata = {}
        m_ = prof_kos(f)
        k("D4b profil POST 500 islendi -> GET ile bulunur, cam icin tek profil POST (toplam 2)", m_ is None and post_say(f, "/shipping-profiles") == 2
          and len(f.profil) == 2, (m_, post_say(f, "/shipping-profiles")))
        # --- D7-D8 everywhere else POST hatasi yutulur (:try/except); geri okuma kapisi karar verir, yeniden gonderim yok
        f = SahteEtsy(); f.hata = {r"/shipping-profiles/\d+/destinations$": [500, 9]}
        m_ = prof_kos(f)
        k("D7 bilinen-FAIL: dunya hedefi POST 500 (islenmedi) -> hata yutulur, geri okumada hedef eksik -> DUR, tek POST, yeniden gonderim yok",
          bool(m_) and "profil hedefleri" in m_ and post_say(f, "/destinations") == 1
          and len(f.profil) >= 1 and all(not any(d.get("destination_region") == "none" for d in sp["shipping_profile_destinations"])
                                         for sp in f.profil.values()), (m_, post_say(f, "/destinations")))
        f = SahteEtsy(); f.hata_sonra = {r"/shipping-profiles/\d+/destinations$": [500, 9]}
        m_ = prof_kos(f)
        k("D8 dunya hedefi POST 500 ama islendi -> geri okuma hedefi gorur, kosu tamamlanir, urun basina tek POST",
          m_ is None and post_say(f, "/destinations") == 2, (m_, post_say(f, "/destinations")))
        f = SahteEtsy(); U_ = C.URUN["cam"]
        f.hazirlik += [dict(readiness_state_id=990 + i, readiness_state="made_to_order", min_processing_days=U_["hazirlik"][0],
                            max_processing_days=U_["hazirlik"][1]) for i in range(2)]
        m_ = prof_kos(f)
        k("D5 profil-olustur: ayni tanimla 2 hazirlik -> DUR (sessiz secim yok), tek POST yok", m_ and "ayni adla / tanimla 2" in m_ and f.yaz() == [], m_)
        api = istemci(C.SaltOkur, tok); M_ = C.magaza_oku(api, SHOP, {})
        k("D6 magaza_oku: ayni tanimla 2 hazirlik -> kayit hatasi, hazirlik secilmez",
          any("2 hazirlik tanimi" in x for x in M_["kayit_hata"]) and M_["kayit"]["cam"]["hazirlik"] is None, M_["kayit_hata"])

        # --- E kuru (salt okuma): tum istekler GET, 156 yuk, Merkez karari / olusturulacak raporlanir
        f = SahteEtsy(); sahte_kur(f)
        gk_ = dict(gi, karar="")
        Rk = C.kuru(istemci(C.SaltOkur, tok), SHOP, gk_, kok / "kuru1")
        k("E1 kuru: Etsy'ye yazma cagrisi yok (tum istekler GET)", f.yaz() == [] and len(f.istekler) > 5, f.yaz()[:3])
        k("E2 kuru: 156 ilan yuku + KURU_RAPOR.json + KURU_OZET.md", len(Rk["ilanlar"]) == 156 and (kok / "kuru1" / "KURU_RAPOR.json").exists()
          and (kok / "kuru1" / "KURU_OZET.md").exists() and Rk["ilanlar"][0]["yuk"]["olustur"]["title"] == pil["baslik"], len(Rk["ilanlar"]))
        k("E3 kuru: kayit yokken 6 'olusturulacak' + Merkez karari (taxonomy, ortak, kisisel) + taxonomy adaylari okundu",
          len(Rk["olusturulacak"]) == 6 and any("taxonomy" in x for x in Rk["merkez_karari"]) and any("uretim ortagi" in x for x in Rk["merkez_karari"])
          and any("kisisellestirme" in x for x in Rk["merkez_karari"]) and [a for a, _ in Rk["taksonomi_adaylari"]["cam"]] == [2001]
          and [a for a, _ in Rk["taksonomi_adaylari"]["standee"]] == [2002], (Rk["olusturulacak"], Rk["merkez_karari"][:4]))
        f.kur_kayitlar(); f.aktif_ilan()
        n0 = len(f.istekler)
        Rk2 = C.kuru(istemci(C.SaltOkur, tok), SHOP, gi, kok / "kuru2")
        p0 = Rk2["ilanlar"][0]
        k("E4 kuru (karar + kayitlar tam): pilot PASS, gorselsiz ilan FAIL, Merkez karari yok, yazma yok",
          p0["sku"] == C.PILOT and p0["sonuc"] == "PASS" and Rk2["ilanlar"][8]["sonuc"] == "FAIL" and not Rk2["merkez_karari"]
          and not Rk2["olusturulacak"] and f.yaz() == [] and len(f.istekler) > n0, (p0["kapilar"], Rk2["merkez_karari"]))
        k("E5 kuru: pilot yuku (fiyat 89.9, SKU, 3 kutu, nitelik) ve istek tahmini = kod sayimi",
          p0["yuk"]["olustur"]["price"] == 89.9 and p0["yuk"]["envanter"]["products"][0]["sku"] == C.PILOT
          and [q["question_text"] for q in p0["yuk"]["kisisellestirme"]] == ["Name Under Cancer", "Name Under Libra", "Your message"]
          and p0["istek_tahmini"] == C.istek_ilan(3, True, 1), p0["istek_tahmini"])
        # yazma dedektoru: kuru koduna yazma eklenirse (a) SaltOkur durdurur, (b) istemci bypass edilse de istek kaydi yakalar
        eski = C.magaza_oku

        def yazan(api, shop, K):
            api.post(f"/shops/{shop}/sections", {"title": "x"})
            return eski(api, shop, K)
        C.magaza_oku = yazan
        f3 = SahteEtsy(); sahte_kur(f3)
        m, _ = hata_ver(lambda: C.kuru(istemci(C.SaltOkur, tok), SHOP, gi, kok / "kuru3"))
        cagri = C.SaltOkur._call
        C.SaltOkur._call = EC.Etsy._call
        try:
            hata_ver(lambda: C.kuru(istemci(C.SaltOkur, tok), SHOP, gi, kok / "kuru4"))
        except Exception:  # noqa: BLE001
            pass
        C.SaltOkur._call, C.magaza_oku = cagri, eski
        k("E6 kuru yazma dedektoru: SaltOkur yazmayi durdurur; bypass edilirse istek kaydinda POST gorulur (E1 FAIL verirdi)",
          m and "YASAK (kuru" in m and any(x[0] == "POST" for x in f3.istekler), (m, f3.yaz()[:2]))

        # --- O kuru olcumu (Merkez 10 Ara 2-4): olculen | kodda yan yana; uyusmazlik / olculemedi -> Merkez karari
        O2 = Rk2["olcum"]
        k("O1 kuru olcum: hazirlik gun alanlari (birim yok), geri okuma 6 GET + gorsel boyut alanlari, ortak gorsel yok: hepsi UYUMLU; OZET'te tablo",
          all(v["uyum"] is True for v in O2.values()) and O2["geri_okuma"]["olculen"]["get_tur"] == C.GERI_OKUMA_GET == 6
          and O2["hazirlik_birim"]["olculen"]["degerler"] == [] and set(C.HAZIRLIK_GUN) <= set(O2["hazirlik_birim"]["olculen"]["alanlar"])
          and O2["ortak_gorsel"]["olculen"] == {}
          and "## Olcum (olculen | kodda)" in (kok / "kuru2" / "KURU_OZET.md").read_text(encoding="utf-8"), O2)

        def kuru_olc(ad, hazir_bozan=None, aktif=True, boyut=True):
            f_ = SahteEtsy(); f_.kur_kayitlar()
            if aktif:
                f_.aktif_ilan(boyut=boyut)
            if hazir_bozan:
                for x in f_.hazirlik:
                    hazir_bozan(x)
            sahte_kur(f_)
            return C.kuru(istemci(C.SaltOkur, tok), SHOP, gi, kok / ad)
        Ra = kuru_olc("kuruo2", hazir_bozan=lambda x: x.pop("min_processing_days"))
        Rb = kuru_olc("kuruo3", hazir_bozan=lambda x: x.update(processing_time_unit="weeks"))
        Rc = kuru_olc("kuruo4", boyut=False)
        Rd = kuru_olc("kuruo5", aktif=False)
        eski_g = C.GERI_OKUMA_GET; C.GERI_OKUMA_GET = 7                          # kodda 7, olculen 6 -> uyusmuyor
        Re = kuru_olc("kuruo6")
        C.GERI_OKUMA_GET = eski_g
        mk_ = lambda R_, a: [x for x in R_["merkez_karari"] if x.startswith(f"OLCUM {a}")]   # noqa: E731
        k("O2 olcum bilinen FAIL: gun alani yok / birim weeks (hazirlik), gorsel boyut alani yok (geri okuma), active ilan yok, kodda GET sayisi 7 "
          "-> Merkez karari OLCUM (uyusmuyor / olculemedi)",
          Ra["olcum"]["hazirlik_birim"]["uyum"] is False and mk_(Ra, "hazirlik_birim") and Rb["olcum"]["hazirlik_birim"]["uyum"] is False
          and mk_(Rb, "hazirlik_birim") and Rc["olcum"]["geri_okuma"]["uyum"] is False and mk_(Rc, "geri_okuma")
          and Rd["olcum"]["geri_okuma"]["uyum"] is None and "olculemedi" in (mk_(Rd, "geri_okuma") or [""])[0]
          and Re["olcum"]["geri_okuma"]["uyum"] is False and Re["olcum"]["geri_okuma"]["olculen"]["get_tur"] == 6 and mk_(Re, "geri_okuma"),
          (Ra["olcum"]["hazirlik_birim"], Rc["olcum"]["geri_okuma"], mk_(Rd, "geri_okuma")))
        # ortak gorsel: 78 cam ciftinin HEPSINDE ayni sha -> olculur; ORTAK_GORSEL'e sabitlenmemisse uyusmuyor; sabitlenirse uyumlu
        ortk = kok / "galeri" / "ortak" / "cam_g6_olcu.jpg"; jpeg(ortk, 3000, 2250, "olcu")
        sh_o = C.sha256(ortk)
        camlar = [x for x in il if x["urun"] == "cam"]
        Go = {x["sku"]: [dict(yol=f"{x['cift']}/cam_g1.jpg", sha256=f"{n_:064x}"), dict(yol="ortak/cam_g6_olcu.jpg", sha256=sh_o)]
              for n_, x in enumerate(camlar)}
        M0 = dict(hazirlik=[], basliklar={})
        o_a = C.olcum(None, SHOP, M0, Go, il)["ortak_gorsel"]
        Go77 = dict(Go); Go77[camlar[5]["sku"]] = [Go[camlar[5]["sku"]][0]]        # 77 ciftte var, birinde yok
        o_b = C.olcum(None, SHOP, M0, Go77, il)["ortak_gorsel"]
        eski_o = C.ORTAK_GORSEL; C.ORTAK_GORSEL = {"cam_g6_olcu.jpg": sh_o}
        o_c = C.olcum(None, SHOP, M0, Go, il)["ortak_gorsel"]
        sat = [dict(r) for r in G[C.PILOT]]
        g_ok = C.gorsel_kontrol(pil, sat[:2] + [dict(sat[2], yol="ortak/cam_g6_olcu.jpg", sha256=sh_o)] + sat[3:], gi["gorsel_kok"])[2]
        C.ORTAK_GORSEL = {"cam_g6_olcu.jpg": "0" * 64}
        g_kotu = C.gorsel_kontrol(pil, sat[:2] + [dict(sat[2], yol="ortak/cam_g6_olcu.jpg", sha256=sh_o)] + sat[3:], gi["gorsel_kok"])[2]
        C.ORTAK_GORSEL = eski_o
        k("O3 ortak gorsel: 78 ciftte ayni sha -> olculur, sabitlenmemis UYUSMUYOR; 77'de ayni -> ortak degil; sabitlenince UYUMLU ve PASS; "
          "sabitlenen sha farkli -> FAIL",
          o_a["olculen"] == {"cam_g6_olcu.jpg": sh_o} and o_a["uyum"] is False and o_b["olculen"] == {} and o_b["uyum"] is True
          and o_c["uyum"] is True and g_ok == [] and any("ortak kart sha" in x for x in g_kotu), (o_a, o_b, o_c, g_ok, g_kotu))

        # --- F pilot yazim (onayli), istek sayimi, tam geri okuma
        f = SahteEtsy(); f.kur_kayitlar(); sahte_kur(f)
        os.environ[C.ONAY] = "pilot"
        outp = kok / "outp"
        C.main(argv(gi, outp, "--yaz", "pilot"))
        os.environ.pop(C.ONAY, None)
        D = json.load(open(outp / "DURUM.json"))
        Rp = json.load(open(outp / f"CAMSTD_TASLAK_{C.PILOT}.json"))
        Rs = json.load(open(outp / "CAMSTD_TASLAK_STD-CANCER_LIBRA.json"))
        lid = D["ilanlar"][C.PILOT]["listing_id"]
        lids = {str(D["ilanlar"][x]["listing_id"]) for x in C.PILOTLAR}
        yz = f.yaz()
        k("F1 pilot = iki ilan (CAM + STD CANCER_LIBRA): tamam, draft, 12/12 geri okuma (gorsel icerigi dahil) PASS, yalniz o iki taslaga yazim, PATCH/DELETE yok",
          D["tamam"] == C.PILOTLAR and all(f.L[int(x)]["state"] == "draft" for x in lids) and all(Rp["kontrol"].values()) and len(Rp["kontrol"]) == 12
          and all(Rs["kontrol"].values()) and len([1 for m_, p, *_ in yz if p == f"/shops/{SHOP}/listings"]) == 2
          and all(any(x in p for x in lids) or p == f"/shops/{SHOP}/listings" for _, p, *_ in yz) and not any(m_ in ("PATCH", "DELETE") for m_, *_ in yz),
          (Rp.get("kontrol"), D.get("tamam"), yz[:3]))
        L = f.L[lid]
        k("F2 pilot govde: fiyat/SKU/stok, bolum+profil+hazirlik+ortak+iade, 3 gorsel sirali + alt metin, video, 3 kutu, nitelik",
          L["shop_section_id"] == f.bolum[0]["shop_section_id"] and L["production_partners"] == [dict(production_partner_id=5914869)]
          and L["_inv"]["products"][0]["sku"] == C.PILOT and L["_inv"]["products"][0]["offerings"][0]["price"] == dict(amount=8990, divisor=100)
          and [x["rank"] for x in L["_ims"]] == [1, 2, 3] and L["_ims"][0]["alt_text"] == "cam view 1" and len(L["_vids"]) == 1
          and len(L["_per"]) == 3 and [q["required"] for q in L["_per"]] == [True, True, True] and list(L["_props"]) == [500], L)
        # F2b (#124 inceleme DUSUK-1): telden giden gorsel / video istegi (dosya adi, mime, form verisi; video "name" dahil) yuk ozetinin
        # gordugu istekle birebir ayni (yazim yolu yuk ozetinden saparsa FAIL) + kaynaktan bagimsiz sabit beklenti (png, kirpilmis alt metin)
        def gonderilen(x_):
            return [[ad_, mime_, d_] for _, ad_, mime_, d_ in f.L[int(D["ilanlar"][x_]["listing_id"])].get("_gonder", [])]

        def yuk_gorur(x_):
            sat_ = sorted((C.satir_coz(r_, None) for r_ in G[x_]), key=lambda t_: (t_[0], t_[2], t_[1].name))
            return [list(C.video_istek(I[x_])) if t_ == "video" else list(C.gorsel_istek(s_, p_, a_)) for t_, p_, s_, a_ in sat_]
        cl_ = GORSELLI[0]
        bek_ = {f"CAM-{cl_}": [["cam_g1.jpg", "image/jpeg", {"rank": "1", "alt_text": "cam view 1"}],
                               ["cam_g2.jpg", "image/jpeg", {"rank": "2", "alt_text": "cam view 2"}],
                               ["cam_g3.jpg", "image/jpeg", {"rank": "3", "alt_text": "cam view 3"}],
                               ["video.mp4", "video/mp4", {"name": f"AstroLoveArt_{cl_}_cam_video.mp4"}]],
                f"STD-{cl_}": [["std_g1.jpg", "image/jpeg", {"rank": "1", "alt_text": "std view 1"}],
                               ["std_g2.jpg", "image/jpeg", {"rank": "2", "alt_text": "std view 2"}],
                               ["std_g3.png", "image/png", {"rank": "3", "alt_text": "std view 3"}],
                               ["video.mp4", "video/mp4", {"name": f"AstroLoveArt_{cl_}_standee_video.mp4"}]]}
        k("F2b pilot gorsel/video istekleri (dosya adi, mime, rank, alt metin, video name) = yuk_ozet ile ayni yoldan (satir_coz + gorsel_istek / video_istek) kurulan istekler = sabit beklenti",
          sorted(bek_) == sorted(C.PILOTLAR) and all(gonderilen(x_) == yuk_gorur(x_) == bek_[x_] for x_ in C.PILOTLAR),
          {x_: (gonderilen(x_), yuk_gorur(x_)) for x_ in C.PILOTLAR})
        bz_ = "CAM-ARIES_ARIES"                      # fixture'daki bozuk sira satiri ('1x')
        gk_kotu = C.gorsel_kontrol(I[bz_], G[bz_], gi["gorsel_kok"])[2]
        gk_iyi = C.gorsel_kontrol(I[bz_], [dict(G[bz_][0], sira="1")], gi["gorsel_kok"])[2]
        k("F2c bozuk sira satiri ('1x') -> satir_coz sira 0, gorsel kapisi FAIL 'gorsel sirasi'; ayni satir sira 1 ile PASS",
          len(G[bz_]) == 1 and C.satir_coz(G[bz_][0], None)[2] == 0 and any("gorsel sirasi 1..N degil [0]" in x for x in gk_kotu) and gk_iyi == [],
          (gk_kotu, gk_iyi))
        # istek sayimi: yaz_ilan dogrudan (yeni ilan) = istek_ilan(3, video, 1)
        f = SahteEtsy(); f.kur_kayitlar(); sahte_kur(f)
        K = C.karar_yukle(gi["karar"])
        api = istemci(C.Kilitli, tok)
        M = C.magaza_oku(api, SHOP, K)
        n0 = len(f.istekler)
        (kok / "outs").mkdir()
        C.yaz_ilan(api, SHOP, kok / "outs", pil, M, K, G, gi["gorsel_kok"], {})
        k("F3 ilan basi istek (kod sayimi) = istek_ilan(3 gorsel, video, 1 nitelik) = 24",
          len(f.istekler) - n0 == C.istek_ilan(3, True, 1) == 24, (len(f.istekler) - n0, C.istek_ilan(3, True, 1)))

        # --- G parti pilotsuz calismaz
        os.environ[C.ONAY] = "parti5"
        m, _ = hata_ver(lambda: C.main(argv(gi, kok / "outq", "--yaz", "parti5")))
        os.environ.pop(C.ONAY, None)
        k("G1 parti5 pilot tamamlanmadan DUR", m and "once pilot" in m, m)

        # --- H ayni baslikli taslak / active ilan
        f = SahteEtsy(); f.kur_kayitlar(); sahte_kur(f)
        f.L[7100000001] = dict(listing_id=7100000001, state="draft", title=pil["baslik"], description="x", tags=[], materials=[], taxonomy_id=2001,
                               _inv=dict(products=[]), _ims=[], _vids=[], _per=[], _props={})
        api = istemci(C.Kilitli, tok); M = C.magaza_oku(api, SHOP, K)
        (kok / "outh").mkdir()
        m, _ = hata_ver(lambda: C.yaz_ilan(api, SHOP, kok / "outh", pil, M, K, G, gi["gorsel_kok"], {}))
        k("H1 DURUM'da kaydi olmayan ayni baslikli taslak -> DUR, yeni ilan acmaz, o taslaga da yazmaz",
          m and "kaydi olmayan" in m and f.yaz() == [], (m, f.yaz()[:3]))
        f.L[7100000001].update(state="draft", who_made="i_did")
        (kok / "outh3").mkdir()
        hata_ver(lambda: C.yaz_ilan(api, SHOP, kok / "outh3", pil, M, K, G, gi["gorsel_kok"], {"ilanlar": {C.PILOT: {"listing_id": 7100000001}}}))
        k("H3 DURUM kaydi olan ayni baslikli taslak: onu kullanir, yeni ilan acmaz", not any(p == f"/shops/{SHOP}/listings" and m_ == "POST" for m_, p, *_ in f.istekler)
          and any("7100000001" in p for m_, p, *_ in f.yaz()), f.yaz()[:3])
        f = SahteEtsy(); f.kur_kayitlar(); sahte_kur(f)
        f.L[7100000002] = dict(listing_id=7100000002, state="active", title=pil["baslik"], _inv={}, _ims=[], _vids=[], _per=[], _props={})
        api = istemci(C.Kilitli, tok); M = C.magaza_oku(api, SHOP, K)
        (kok / "outh2").mkdir()
        m, _ = hata_ver(lambda: C.yaz_ilan(api, SHOP, kok / "outh2", pil, M, K, G, gi["gorsel_kok"], {}))
        k("H2 ayni baslikli ilan active -> DUR, hicbir yazma yok", m and "draft degil" in m and f.yaz() == [], (m, f.yaz()[:2]))

        # --- I active gorulurse aninda inactive + DUR
        f = SahteEtsy(); f.kur_kayitlar(); f.aktif_et = "inventory"; sahte_kur(f)
        api = istemci(C.Kilitli, tok); M = C.magaza_oku(api, SHOP, K)
        (kok / "outi").mkdir()
        m, kod = hata_ver(lambda: C.yaz_ilan(api, SHOP, kok / "outi", pil, M, K, G, gi["gorsel_kok"], {}))
        yz = [(m_, p) for m_, p, *_ in f.yaz()]
        lid = max(f.L)
        k("I1 envanter sonrasi active -> PATCH state=inactive, cikis 2, sonra gorsel yuklenmez",
          kod == 2 and f.L[lid]["state"] == "inactive" and yz[-1][0] == "PATCH" and not any("/images" in p for _, p in yz), (kod, yz))

        # --- J kota dusuk -> baslamadan DUR
        f = SahteEtsy(kalan=40); f.kur_kayitlar(); sahte_kur(f)
        os.environ[C.ONAY] = "pilot"
        m, _ = hata_ver(lambda: C.main(argv(gi, kok / "outj", "--yaz", "pilot")))
        os.environ.pop(C.ONAY, None)
        k("J1 kota (kalan < ilan x istek + 10) -> DUR, hicbir yazma yok", m and "KOTA YETMEZ" in m and f.yaz() == [], (m, f.kalan))
        f = SahteEtsy(kalan=80); f.kur_kayitlar(); sahte_kur(f)        # magaza okumasindan sonra ~64: 1 ilan (34 + 10) sigar, 2 sigmaz
        os.environ[C.ONAY] = "pilot"
        m, _ = hata_ver(lambda: C.main(argv(gi, kok / "outj2", "--yaz", "pilot")))
        os.environ.pop(C.ONAY, None)
        k("J1b kota yetmezse mesaj bu kotayla kac ilan sigdigini ve modu yazar (1 ilan, oneri yok)",
          m and "KOTA YETMEZ" in m and "Bu kotayla 1 ilan sigar; oneri: yok" in m and f.yaz() == [], (m, f.kalan))
        f = SahteEtsy(); f.kur_kayitlar(); sahte_kur(f)
        api = istemci(C.Kilitli, tok); api.remaining = "9"
        m, _ = hata_ver(lambda: api.kota())
        k("J2 kota tabani 10: kalan 9 -> DUR", m and "kota" in m.lower(), m)
        api.remaining = "10"
        m, _ = hata_ver(lambda: api.kota())
        k("J2b kota tabani 10: kalan 10 -> gecer (bilinen PASS)", m is None, m)
        for v_ in (None, "", "abc"):
            api.remaining = v_
            m, _ = hata_ver(lambda: api.kota())
            k(f"J3 kota basligi yok / bicimsiz ({v_!r}) -> DUR (kapi kapali)", m and "okunamadi" in m, m)

        # --- K kaldigi yerden devam: kisisellestirme 500 -> DUR; ikinci kosu yeni ilan / gorsel acmaz, tamamlar
        f = SahteEtsy(); f.kur_kayitlar(); f.hata = {r"/personalization$": [500, 3]}; sahte_kur(f)
        os.environ[C.ONAY] = "pilot"
        outk = kok / "outk"
        m, _ = hata_ver(lambda: C.main(argv(gi, outk, "--yaz", "pilot")))
        D1 = json.load(open(outk / "DURUM.json"))
        n_ilan, n_g = len([1 for m_, p, *_ in f.yaz() if p == f"/shops/{SHOP}/listings"]), len([1 for m_, p, *_ in f.yaz() if p.endswith("/images")])
        C.main(argv(gi, outk, "--yaz", "pilot"))
        os.environ.pop(C.ONAY, None)
        D2 = json.load(open(outk / "DURUM.json"))
        k("K1 yarim ilan: ikinci kosu ayni taslakta devam (CAM 1 ilan 3 gorsel; sonra STD), iki pilot tamam",
          m and D1["ilanlar"][C.PILOT]["asama"] == "video" and n_ilan == 1 and n_g == 3 and D2["tamam"] == C.PILOTLAR
          and len([1 for m_, p, *_ in f.yaz() if p == f"/shops/{SHOP}/listings"]) == 2
          and len([1 for m_, p, *_ in f.yaz() if p.endswith("/images")]) == 6, (m, D1, D2))

        # --- L sha uyusmazliginda yazim yok
        f = SahteEtsy(); f.kur_kayitlar(); sahte_kur(f)
        bozuk = kok / "gorsel_bozuk.csv"
        rows = list(csv.reader(open(gi["gorsel_liste"], encoding="utf-8")))
        rows[1][4] = "f" * 64
        gorsel_liste_yaz(bozuk, rows[1:])
        os.environ[C.ONAY] = "pilot"
        m, _ = hata_ver(lambda: C.main(argv(dict(gi, gorsel_liste=str(bozuk)), kok / "outl", "--yaz", "pilot")))
        os.environ.pop(C.ONAY, None)
        k("L1 sha uyusmazligi -> DUR-ON, Etsy'ye tek istek yok", m and "sha uyusmazligi" in m and f.istekler == [], (m, len(f.istekler)))

        # --- M karar eksikse yaz calismaz
        f = SahteEtsy(); f.kur_kayitlar(); sahte_kur(f)
        kd = json.loads(Path(gi["karar"]).read_text()); kd["cam"]["taxonomy_id"] = None
        (kok / "karar2.json").write_text(json.dumps(kd))
        os.environ[C.ONAY] = "pilot"
        m, _ = hata_ver(lambda: C.main(argv(dict(gi, karar=str(kok / "karar2.json")), kok / "outm", "--yaz", "pilot")))
        os.environ.pop(C.ONAY, None)
        k("M1 Merkez karari eksik (taxonomy) -> --yaz DUR-ON, istek yok", m and "Merkez karari" in m and f.istekler == [], m)
        k("M2 nitelik kapisi: bu kategoride olmayan nitelik + zorunlu nitelik secilmedi FAIL; dogru secim PASS",
          C.nitelik_kontrol("cam", SahteEtsy().ozellik[2002], [{"property_id": 500, "value_ids": [1], "values": ["Clear"]}]) != []
          and C.nitelik_kontrol("standee", SahteEtsy().ozellik[2002], K["standee"]["nitelikler"]) == [])

        def kos(gi_, out_, mod, ek=None):
            """main --yaz mod; -> (SystemExit mesaji | istisna adi | None)."""
            os.environ[C.ONAY] = mod
            if ek:
                os.environ.update(ek)
            try:
                C.main(argv(gi_, out_, "--yaz", mod))
                return None
            except SystemExit as e:
                return str(e.code)
            except requests.exceptions.ConnectionError as e:
                return f"KOPMA {e}"
            finally:
                os.environ.pop(C.ONAY, None)
                for a_ in (ek or {}):
                    os.environ.pop(a_, None)

        def olustur_say(f_, baslik=None):
            return len([1 for m_, p, *r_ in f_.yaz() if p == f"/shops/{SHOP}/listings" and (baslik is None or (r_[1] or {}).get("title") == baslik)])

        # --- N1 createDraftListing 5xx: TEK gonderim (yeniden gonderilmez); ikinci kosu ikinci ilan acmaz
        f = SahteEtsy(); f.kur_kayitlar(); f.hata = {rf"^/shops/{SHOP}/listings$": [500, 1]}; sahte_kur(f)
        on = kok / "outn1"
        m1 = kos(gi, on, "pilot")
        D1 = json.load(open(on / "DURUM.json"))
        n1 = olustur_say(f)
        m2 = kos(gi, on, "pilot")
        k("N1 createDraftListing 5xx -> tek POST, DURUM BELIRSIZ; ikinci kosu ayni baslik yoksa DUR, ikinci POST yok",
          m1 and "500" in m1 and n1 == 1 and D1["ilanlar"][C.PILOT]["listing_id"] == "BELIRSIZ" and m2 and "BELIRSIZ" in m2 and olustur_say(f) == 1,
          (m1, n1, D1.get("ilanlar"), m2, olustur_say(f)))

        # --- N2 createDraftListing islendi, yanit gelmedi (zaman asimi): ikinci kosu AYNI taslakta devam, ilan basina tek taslak
        f = SahteEtsy(); f.kur_kayitlar(); f.kop = {rf"^/shops/{SHOP}/listings$": 1}; sahte_kur(f)
        on = kok / "outn2"
        m1 = kos(gi, on, "pilot")
        D1 = json.load(open(on / "DURUM.json"))
        m2 = kos(gi, on, "pilot")
        D2 = json.load(open(on / "DURUM.json"))
        k("N2 createDraftListing kopma -> BELIRSIZ; ikinci kosu basliktan bulur, devam eder; CAM ve STD birer taslak, iki pilot tamam",
          m1 and "KOPMA" in m1 and D1["ilanlar"][C.PILOT]["listing_id"] == "BELIRSIZ" and m2 is None and D2["tamam"] == C.PILOTLAR
          and olustur_say(f, I[C.PILOT]["baslik"]) == 1 and len([1 for L_ in f.L.values() if L_["title"] == I[C.PILOT]["baslik"]]) == 1
          and len(f.L) == 2, (m1, m2, D1.get("ilanlar"), D2.get("tamam"), len(f.L)))

        # --- N3 video POST islendi, yanit gelmedi; video henuz gorunmuyor: ikinci kosu ikinci video YUKLEMEZ (DUR)
        f = SahteEtsy(); f.kur_kayitlar(); f.kop = {r"/videos$": 1}; f.video_gorunmez = True; sahte_kur(f)
        on = kok / "outn3"
        m1 = kos(gi, on, "pilot")
        m2 = kos(gi, on, "pilot")
        vpost = lambda: len([1 for m_, p, *_ in f.yaz() if p.endswith("/videos")])   # noqa: E731
        v2 = vpost()
        f.video_gorunmez = False
        m3 = kos(gi, on, "pilot")
        D3 = json.load(open(on / "DURUM.json"))
        lidc = D3["ilanlar"][C.PILOT]["listing_id"]
        k("N3 video kopma + gorunmuyor -> ikinci kosu DUR, ikinci video yok; video gorununce tamamlanir, CAM'de tek video",
          m1 and "KOPMA" in m1 and m2 and "ikinci video" in m2 and v2 == 1 and m3 is None and D3["tamam"] == C.PILOTLAR
          and len(f.L[lidc]["_vids"]) == 1, (m1, m2, v2, m3, D3.get("tamam")))

        # --- N4 DURUM'daki taslagin kategorisi farkli -> DUR, yazma yok
        f = SahteEtsy(); f.kur_kayitlar(); sahte_kur(f)
        f.L[7100000005] = dict(listing_id=7100000005, state="draft", title=pil["baslik"], taxonomy_id=9999, _inv=dict(products=[]), _ims=[], _vids=[],
                               _per=[], _props={})
        api = istemci(C.Kilitli, tok); M = C.magaza_oku(api, SHOP, K)
        (kok / "outn4").mkdir()
        m, _ = hata_ver(lambda: C.yaz_ilan(api, SHOP, kok / "outn4", pil, M, K, G, gi["gorsel_kok"], {"ilanlar": {C.PILOT: {"listing_id": 7100000005}}}))
        k("N4 var olan taslak baska kategoride -> DUR, hicbir yazma yok", m and "kategori" in m and f.yaz() == [], (m, f.yaz()[:2]))

        # --- N5 parti: YALNIZ pilot onayi (CAMSTD_ONAYLI_TAMAM = iki pilot sku); partiler arasi onay yok + ilan basi kota kapisi
        f = SahteEtsy(); f.kur_kayitlar(); sahte_kur(f)
        on = kok / "outn5"
        kos(gi, on, "pilot")
        n0 = len(f.istekler)
        Dp = json.load(open(on / "DURUM.json"))
        PO = C.pilot_onay_deger(Dp)
        ma = kos(gi, on, "parti5")
        mb = kos(gi, on, "parti5", {C.PARTI_ONAY: "2"})
        mb2 = kos(gi, on, "parti5", {C.PARTI_ONAY: "CAM-CANCER_LIBRA,STD-CANCER_LIBRA"})     # eski (lid'siz) bicim
        k("N5a parti5: pilot onayi yok / yanlis ('2', eski lid'siz bicim) -> DUR-ON, tek istek yok; onay = sku:lid",
          PO == f"CAM-CANCER_LIBRA:{Dp['ilanlar']['CAM-CANCER_LIBRA']['listing_id']},STD-CANCER_LIBRA:{Dp['ilanlar']['STD-CANCER_LIBRA']['listing_id']}"
          and all(x and C.PARTI_ONAY in x for x in (ma, mb, mb2)) and len(f.istekler) == n0, (PO, ma, mb, mb2, len(f.istekler) - n0))
        f.tuket = (rf"^/shops/{SHOP}/listings/\d+/properties$", 30)    # 1. ilanin son okumasinda kota disaridan 30'a duser
        mc = kos(gi, on, "parti5", {C.PARTI_ONAY: PO})
        Dn = json.load(open(on / "DURUM.json"))
        k("N5b ilan basi kota kapisi: 1. ilandan sonra kalan < (ilan istegi + pay + 10) -> 2. ilana baslamadan DUR (yarim ilan yok)",
          mc and "kota" in mc.lower() and len(Dn["tamam"]) == 3 and olustur_say(f) == 3, (mc, Dn.get("tamam"), olustur_say(f)))
        f.kalan = 5000
        md_ = kos(gi, on, "parti5", {C.PARTI_ONAY: PO})          # ayni pilot onayi; parti basina yeni onay YOK
        Dn2 = json.load(open(on / "DURUM.json"))
        k("N5c partiler arasi onay yok: ayni pilot onayiyla sonraki parti kaldigi yerden devam eder (tamam 3 -> 8)",
          md_ is None and len(Dn2["tamam"]) == 8 and Dn2["tamam"][:3] == Dn["tamam"], (md_, Dn2.get("tamam")))
        # --- R pilot girdisi (inceleme 10 Ara ORTA-1): pilot aninda 5 girdinin sha'si DURUM'a; parti girdisi farkliysa DUR-ON, istek yok
        def pg_bek(g_=gi):
            il_ = C.ilanlar_yukle(g_["metin"], g_["aciklama_cam"], g_["aciklama_standee"])[0]
            return dict(C.girdi_sha(g_), yuk=C.yuk_ozet(il_, C.karar_yukle(g_["karar"]), C.gorsel_liste_yukle(g_["gorsel_liste"])))
        k("R1 pilot girdi sha'lari (metin, 2 aciklama, karar, gorsel listesi) + yazim yuku ozeti DURUM'da ve bugunku girdiyle ayni",
          Dp.get("pilot_girdi") == pg_bek() and set(Dp["pilot_girdi"]) == {"metin", "aciklama_cam", "aciklama_standee", "karar", "gorsel_liste", "yuk"}
          == set(C.PILOT_ANAHTAR) and all(isinstance(v, str) and len(v) == 64 for v in Dp["pilot_girdi"].values()), Dp.get("pilot_girdi"))
        for ad_ in C.PILOT_GIRDI:
            kp = kok / f"r2_{ad_}{Path(gi[ad_]).suffix}"
            kp.write_bytes(Path(gi[ad_]).read_bytes() + bytes([10]))
            n0 = len(f.istekler)
            mr = kos(dict(gi, **{ad_: str(kp)}), on, "parti5", {C.PARTI_ONAY: PO})
            k(f"R2 parti: {ad_} pilot onayindan sonra degisti -> DUR-ON (fark '{ad_}'), tek istek yok",
              mr and "DUR-ON" in mr and "pilot onayindaki girdiden farkli" in mr and f"'{ad_}'" in mr and len(f.istekler) == n0,
              (mr, len(f.istekler) - n0))
        Dx = json.load(open(on / "DURUM.json")); Dx.pop("pilot_girdi"); json.dump(Dx, open(on / "DURUM.json", "w"))
        n0 = len(f.istekler)
        mr = kos(gi, on, "parti5", {C.PARTI_ONAY: PO})
        k("R3 parti: DURUM'da pilot girdisi yok -> DUR-ON, tek istek yok", mr and "pilot onayindaki girdiden farkli" in mr and len(f.istekler) == n0,
          (mr, len(f.istekler) - n0))
        Dx["pilot_girdi"] = pg_bek(); json.dump(Dx, open(on / "DURUM.json", "w"))
        # R6 (inceleme 10 Ara 2. tur ORTA-B): koddaki yazim sabitleri pilot onayina bagli; pilotdan sonra degisirse parti DUR-ON
        _so, _go, _ge, _ng, _gi, _vi = C.sorular, C.govde_olustur, C.govde_envanter, C.nitelik_govde, C.gorsel_istek, C.video_istek
        _o = dict(fiyat=C.URUN["cam"]["fiyat"], stok=C.STOK, mesaj=C.URUN["standee"]["mesaj"], iade=C.IADE_ID, ek=C.KARGO["ek"])
        for ad_, deg, geri in (("fiyat", lambda: C.URUN["cam"].__setitem__("fiyat", _o["fiyat"] - 10), lambda: C.URUN["cam"].__setitem__("fiyat", _o["fiyat"])),
                               ("stok", lambda: setattr(C, "STOK", _o["stok"] - 1), lambda: setattr(C, "STOK", _o["stok"])),
                               ("kutu siniri", lambda: C.URUN["standee"].__setitem__("mesaj", _o["mesaj"] - 5), lambda: C.URUN["standee"].__setitem__("mesaj", _o["mesaj"])),
                               ("iade politikasi", lambda: setattr(C, "IADE_ID", 1), lambda: setattr(C, "IADE_ID", _o["iade"])),
                               ("kargo", lambda: C.KARGO.__setitem__("ek", _o["ek"] - 1), lambda: C.KARGO.__setitem__("ek", _o["ek"])),
                               ("kutu metni (sorular kodu)", lambda: setattr(C, "sorular", lambda il_: [dict(q_, instructions="x") for q_ in _so(il_)]),
                                lambda: setattr(C, "sorular", _so)),
                               ("olusturma govdesi kodu", lambda: setattr(C, "govde_olustur", lambda *a_: dict(_go(*a_), is_personalizable="false")),
                                lambda: setattr(C, "govde_olustur", _go)),
                               # #116 3. tur DUSUK 1 (inceleme m01, m03, m06 bilinen-FAIL): envanter kodu, nitelik kodu, yalniz Double ciftte kutu yolu
                               ("envanter kodu (m01)", lambda: setattr(C, "govde_envanter", lambda *a_: dict(_ge(*a_), price_on_property=[513])),
                                lambda: setattr(C, "govde_envanter", _ge)),
                               ("nitelik kodu (m03)", lambda: setattr(C, "nitelik_govde", lambda K_, u_: [(p_, dict(b_, values=b_["values"].upper()))
                                                                                                        for p_, b_ in _ng(K_, u_)] + [(-1, {})]),
                                lambda: setattr(C, "nitelik_govde", _ng)),
                               ("yalniz Double ciftlerde kutu yolu (m06)", lambda: setattr(C, "sorular", lambda il_: [dict(q_, required=False) for q_ in _so(il_)]
                                                                                       if len(set(il_["cift"].split("_"))) == 1 else _so(il_)),
                                lambda: setattr(C, "sorular", _so)),
                               # #116 3. tur DUSUK 3: baslik / aciklama / etiket donusumu, gorsel sirasi / alt metni, video adi
                               ("baslik donusumu", lambda: setattr(C, "govde_olustur", lambda *a_: dict(_go(*a_), title=_go(*a_)["title"].upper())),
                                lambda: setattr(C, "govde_olustur", _go)),
                               ("aciklama donusumu", lambda: setattr(C, "govde_olustur", lambda *a_: dict(_go(*a_), description=_go(*a_)["description"].strip() + " ")),
                                lambda: setattr(C, "govde_olustur", _go)),
                               ("etiket donusumu", lambda: setattr(C, "govde_olustur", lambda *a_: dict(_go(*a_), tags=_go(*a_)["tags"].replace(",", ", "))),
                                lambda: setattr(C, "govde_olustur", _go)),
                               ("gorsel sirasi", lambda: setattr(C, "gorsel_istek", lambda s_, p_, alt_: _gi(s_ + 1, p_, alt_)),
                                lambda: setattr(C, "gorsel_istek", _gi)),
                               ("gorsel alt metni", lambda: setattr(C, "gorsel_istek", lambda s_, p_, alt_: _gi(s_, p_, "")),
                                lambda: setattr(C, "gorsel_istek", _gi)),
                               ("video adi", lambda: setattr(C, "video_istek", lambda il_: (*_vi(il_)[:2], {"name": "video.mp4"})),
                                lambda: setattr(C, "video_istek", _vi))):
            n0 = len(f.istekler)
            deg()
            try:
                mr = kos(gi, on, "parti5", {C.PARTI_ONAY: PO})
            finally:
                geri()
            k(f"R6 parti: kod sabiti ({ad_}) pilot onayindan sonra degisti -> DUR-ON (fark 'yuk'), tek istek yok",
              mr and "DUR-ON" in mr and "'yuk'" in mr and len(f.istekler) == n0, (mr, len(f.istekler) - n0))
        k("R6 sonrasi sabitler ve fonksiyonlar geri yuklendi", C.sorular is _so and C.govde_olustur is _go and C.govde_envanter is _ge
          and C.nitelik_govde is _ng and C.gorsel_istek is _gi and C.video_istek is _vi and C.STOK == _o["stok"] and C.IADE_ID == _o["iade"]
          and C.URUN["cam"]["fiyat"] == _o["fiyat"] and C.URUN["standee"]["mesaj"] == _o["mesaj"] and C.KARGO["ek"] == _o["ek"], "")
        # R6p (#124 inceleme DUSUK-2, pilot_girdi_kapi 'elif P != S'): pilot SIRASINDA (pilot girdisi kayitli, pilot tamam degil) kod sabiti
        # degisirse pilot yeniden kosusu DUR-ON ('yuk'), tek istek yok; sabit geri alininca ayni pilot kaldigi yerden tamamlanir (bilinen PASS)
        fq = SahteEtsy(); fq.kur_kayitlar(); sahte_kur(fq)          # ayri sahte Etsy; R7 icin f geri kurulur
        op = kok / "outr6p"
        m0 = kos(gi, op, "pilot")
        Dq = json.load(open(op / "DURUM.json"))
        pg0 = dict(Dq.get("pilot_girdi") or {})
        Dq["tamam"] = []; Dq["ilanlar"][C.PILOT]["asama"] = "nitelik"
        json.dump(Dq, open(op / "DURUM.json", "w"))
        r6p = []
        for ad_, deg, geri in (("fiyat", lambda: C.URUN["cam"].__setitem__("fiyat", _o["fiyat"] - 10), lambda: C.URUN["cam"].__setitem__("fiyat", _o["fiyat"])),
                               ("video adi", lambda: setattr(C, "video_istek", lambda il_: (*_vi(il_)[:2], {"name": "video.mp4"})),
                                lambda: setattr(C, "video_istek", _vi))):
            n0 = len(fq.istekler)
            deg()
            try:
                mr = kos(gi, op, "pilot")
            finally:
                geri()
            r6p.append((ad_, mr, len(fq.istekler) - n0))
        Dr = json.load(open(op / "DURUM.json"))
        ms = kos(gi, op, "pilot")
        Ds = json.load(open(op / "DURUM.json"))
        k("R6p pilot sirasinda kod sabiti (fiyat, video adi) degisti -> pilot DUR-ON 'pilot sirasinda girdi degisti ['yuk']', tek istek yok, "
          "kayitli pilot girdisi degismez; geri alininca pilot tamamlanir",
          m0 is None and len(pg0) == len(C.PILOT_ANAHTAR) and Dr.get("pilot_girdi") == pg0 and Dr.get("tamam") == []
          and all(mr and "DUR-ON" in mr and "pilot sirasinda girdi degisti ['yuk']" in mr and n_ == 0 for _, mr, n_ in r6p)
          and ms is None and Ds.get("tamam") == C.PILOTLAR and Ds.get("pilot_girdi") == pg0,
          (m0, r6p, ms, Ds.get("tamam")))
        sahte_kur(f)
        k("R6p sonrasi sabitler geri yuklendi", C.video_istek is _vi and C.URUN["cam"]["fiyat"] == _o["fiyat"], "")
        # R7: ayni boyutlu girdi degisikligi (sha, boyut degil): bir bayt degisir, boyut ayni
        for ad_ in ("metin", "karar"):
            # metin: son satirdaki son 'a' -> 'b' (gecerli CSV); karar: ilk bosluk -> sekme (anlam ayni, JSON gecerli; yalniz sha yakalar)
            b_ = bytearray(Path(gi[ad_]).read_bytes())
            if ad_ == "metin":
                i_ = b_.rfind(b"a"); b_[i_:i_ + 1] = b"b"
            else:
                i_ = b_.find(b" "); b_[i_:i_ + 1] = b"\t"
            assert i_ > 0
            kp = kok / f"r7_{ad_}{Path(gi[ad_]).suffix}"; kp.write_bytes(bytes(b_))
            n0 = len(f.istekler)
            mr = kos(dict(gi, **{ad_: str(kp)}), on, "parti5", {C.PARTI_ONAY: PO})
            k(f"R7 parti: {ad_} ayni boyutta degisti ({len(b_)} bayt) -> DUR-ON (fark '{ad_}'), tek istek yok",
              kp.stat().st_size == Path(gi[ad_]).stat().st_size and mr and "DUR-ON" in mr and f"'{ad_}'" in mr and len(f.istekler) == n0,
              (mr, len(f.istekler) - n0))
        f.kalan = 5000
        mr = kos(gi, on, "parti5", {C.PARTI_ONAY: PO})
        k("R4 parti: ayni girdi (bilinen PASS) -> pilot girdi kapisi gecer, sonraki kapiya ulasir (test girdisinde 9. ilanin gorseli yok)",
          mr and "pilot onayindaki girdiden farkli" not in mr and "gorsel listesinde bu ilan yok" in mr, mr)
        Dy = {"tamam": [C.PILOT], "ilanlar": {C.PILOT: {"listing_id": 1, "asama": "tamam"}}}
        oy = kok / "outr5"; oy.mkdir(); json.dump(Dy, open(oy / "DURUM.json", "w"))
        n0 = len(f.istekler)
        mr = kos(gi, oy, "pilot")
        k("R5 pilot: bir pilot tamam ama pilot girdisi kaydi yok -> DUR-ON, tek istek yok",
          mr and "pilot girdisi yok" in mr and len(f.istekler) == n0, (mr, len(f.istekler) - n0))

        # --- N6 Kilitli._izin: izinsiz yazmalar istek gitmeden durur (bilinen FAIL) + izinli acil PATCH gecer (bilinen PASS)
        f = SahteEtsy(); f.kur_kayitlar(); sahte_kur(f)
        f.L[7100000006] = dict(listing_id=7100000006, state="draft", title="x", _inv=dict(products=[]), _ims=[], _vids=[], _per=[], _props={})
        api = istemci(C.Kilitli, tok); api.lid = 7100000006
        yasak = [("DELETE ilan", lambda: api._call("DELETE", f"/shops/{SHOP}/listings/7100000006")),
                 ("PATCH state=active", lambda: api._call("PATCH", f"/shops/{SHOP}/listings/7100000006", data={"state": "active"})),
                 ("PATCH inactive + baslik", lambda: api._call("PATCH", f"/shops/{SHOP}/listings/7100000006", data={"state": "inactive", "title": "y"})),
                 ("PATCH inactive + json", lambda: api._call("PATCH", f"/shops/{SHOP}/listings/7100000006", data={"state": "inactive"}, json_body={"a": 1})),
                 ("PUT updateListing", lambda: api._call("PUT", f"/shops/{SHOP}/listings/7100000006", data={"title": "y"})),
                 ("POST baska ilanin gorseli", lambda: api._call("POST", f"/shops/{SHOP}/listings/7100000007/images", data={})),
                 ("PUT baska ilanin envanteri", lambda: api._call("PUT", "/listings/7100000007/inventory", json_body={})),
                 ("createDraftListing taslak_olustur disinda", lambda: api._call("POST", f"/shops/{SHOP}/listings", data={"title": "y"})),
                 ("dosya baska ilana", lambda: api.post_file(f"/shops/{SHOP}/listings/7100000007/videos", files={})),
                 ("DELETE gorsel", lambda: api._call("DELETE", f"/shops/{SHOP}/listings/7100000006/images/1"))]
        sonuc_ = [(ad, hata_ver(fn)[0]) for ad, fn in yasak]
        k("N6a Kilitli: DELETE, PATCH (inactive disi / ek alan), updateListing, baska ilan, olustur disi POST -> YASAK, istek yok",
          all(m_ and "YASAK" in m_ for _, m_ in sonuc_) and f.istekler == [], [x for x in sonuc_ if not (x[1] and "YASAK" in x[1])] or len(f.istekler))
        api._call("PATCH", f"/shops/{SHOP}/listings/7100000006", data={"state": "inactive"})
        k("N6b Kilitli: acil PATCH {state: inactive} gecer (bilinen PASS)", f.L[7100000006]["state"] == "inactive" and len(f.yaz()) == 1, f.yaz())

        # --- N7 cift adi her gorsel ve video yolunda (ortak kart istisnasi yalniz ORTAK_GORSEL)
        ortak = kok / "galeri" / "ortak" / "cam_bilgi.jpg"; jpeg(ortak, 3000, 2250, "ortak")
        vb = kok / "galeri" / "ortak" / "cam_video.mp4"; vb.write_bytes(b"video-ortak")
        sat = [dict(r) for r in G[C.PILOT]]
        g7 = C.gorsel_kontrol(pil, sat[:2] + [dict(sat[2], yol="ortak/cam_bilgi.jpg", sha256=C.sha256(ortak))] + sat[3:], gi["gorsel_kok"])[2]
        v7 = C.gorsel_kontrol(pil, sat[:3] + [dict(sat[3], yol="ortak/cam_video.mp4", sha256=C.sha256(vb))], gi["gorsel_kok"])[2]
        bas = kok / "galeri" / "CANCER_LIBRAX" / "cam_g9.jpg"; jpeg(bas, 3000, 2250, "x")
        b7 = C.gorsel_kontrol(pil, sat[:2] + [dict(sat[2], yol="CANCER_LIBRAX/cam_g9.jpg", sha256=C.sha256(bas))] + sat[3:], gi["gorsel_kok"])[2]
        eski_o = C.ORTAK_GORSEL; C.ORTAK_GORSEL = {"cam_bilgi.jpg": C.sha256(ortak)}
        o7 = C.gorsel_kontrol(pil, sat[:2] + [dict(sat[2], yol="ortak/cam_bilgi.jpg", sha256=C.sha256(ortak))] + sat[3:], gi["gorsel_kok"])[2]
        C.ORTAK_GORSEL = eski_o
        k("N7 cift adi: 3. gorsel / video yolunda cift yok -> FAIL; CANCER_LIBRAX eslesmez; ORTAK_GORSEL'deki kart PASS",
          any("yolda cift" in x for x in g7) and any("yolda cift" in x for x in v7) and any("yolda cift" in x for x in b7) and o7 == [], (g7, v7, b7, o7))

        # --- N8 gorsel icerigi: kopmadan sonra ayni sirada BASKA dosya -> DUR (atlama sha'ya bakar); ayni dosya -> devam, cift yukleme yok
        def gorsel_degistir(gi_, sku, sira, tuz, ad):
            rows_ = list(csv.reader(open(gi_["gorsel_liste"], encoding="utf-8")))
            for r_ in rows_[1:]:
                if r_[0] == sku and r_[1] == str(sira):
                    p_ = Path(gi_["gorsel_kok"]) / r_[3]
                    yeni_p = p_.with_name(p_.stem + "_v2.jpg"); jpeg(yeni_p, 3000, 2250, tuz)
                    r_[3] = str(Path(r_[3]).with_name(yeni_p.name)).replace("\\", "/"); r_[4] = C.sha256(yeni_p)
            gorsel_liste_yaz(kok / ad, rows_[1:])
            return dict(gi_, gorsel_liste=str(kok / ad))
        f = SahteEtsy(); f.kur_kayitlar(); f.kop = {r"/images$": 2}; sahte_kur(f)        # 2. gorselin yaniti gelmez (1. kopma 1. gorselde)
        f.kop = {}
        on = kok / "outn8"
        say_ = {"n": 0}
        eski_post = f.post

        def post_2de_kop(url, **kw):
            y_ = eski_post(url, **kw)
            if url.endswith("/images"):
                say_["n"] += 1
                if say_["n"] == 2:
                    raise requests.exceptions.ConnectionError("sahte kopma 2. gorsel")
            return y_
        requests.post = EC.requests.post = post_2de_kop
        m1 = kos(gi, on, "pilot")
        sahte_kur(f)
        gi8 = gorsel_degistir(gi, C.PILOT, 2, "degisti", "gorsel_n8.csv")
        img0 = len([1 for m_, p, *_ in f.yaz() if p.endswith("/images")])
        mdis = kos(gi8, on, "pilot")
        k("N8d pilot sirasinda gorsel listesi degisti -> dis kapi (pilot girdisi) DUR-ON, yukleme yok",
          mdis and "pilot sirasinda girdi degisti ['gorsel_liste', 'yuk']" in mdis     # yuk gorsel isteklerini de kapsar (#116 3. tur DUSUK 3)
          and len([1 for m_, p, *_ in f.yaz() if p.endswith("/images")]) == img0, mdis)

        def pg_sil(o_):                              # ic kapilari (gorsel sha) ayrica sinamak icin dis kapi kaydi silinir
            d_ = json.load(open(o_ / "DURUM.json")); d_.pop("pilot_girdi", None); json.dump(d_, open(o_ / "DURUM.json", "w"))
        pg_sil(on)
        m2 = kos(gi8, on, "pilot")
        img1 = len([1 for m_, p, *_ in f.yaz() if p.endswith("/images")])
        pg_sil(on)
        m3 = kos(gi, on, "pilot")                    # ayni dosyalar: 2. sira BELIRSIZ kaydi Etsy id'siyle cozulur, yeniden yuklenmez
        D8 = json.load(open(on / "DURUM.json"))
        lid8 = D8["ilanlar"][C.PILOT]["listing_id"]
        k("N8a kopma sonrasi ayni sirada baska dosya -> DUR (kayit sha uyusmuyor), yukleme yok",
          m1 and "KOPMA" in m1 and m2 and "kayitla/icerikle" in m2 and img1 == img0 == 2, (m1, m2, img0, img1))
        k("N8b ayni dosyalarla devam: 2. sira yeniden yuklenmez, CAM'de 3 gorsel, iki pilot tamam",
          m3 is None and len(f.L[lid8]["_ims"]) == 3 and D8["tamam"] == C.PILOTLAR and D8["gorsel"][C.PILOT]["2"]["id"] == f.L[lid8]["_ims"][1]["listing_image_id"],
          (m3, len(f.L[lid8]["_ims"]), D8.get("gorsel", {}).get(C.PILOT)))
        # geri okuma icerige bakar: tamamlanmis ilanda gorsel listesi degisirse kontrol FAIL
        Dg = json.load(open(on / "DURUM.json")); Dg["tamam"] = []; Dg["ilanlar"][C.PILOT]["asama"] = "nitelik"; Dg.pop("pilot_girdi", None)
        json.dump(Dg, open(on / "DURUM.json", "w"))
        m4 = kos(gi8, on, "pilot")
        k("N8c geri okuma: Etsy'deki 2. gorsel kayitli sha ile yeni liste sha'si farkli -> FAIL kontrol 'gorsel icerigi'",
          m4 and "FAIL kontrol" in m4 and "gorsel icerigi" in m4, m4)

        # --- N9 hazirlik: olculen gun alanlari (min/max_processing_days) ile eslesir; gun alani yoksa DUR (cift tanim acilmaz)
        U_ = C.URUN["cam"]
        h_ = dict(readiness_state="made_to_order", min_processing_days=U_["hazirlik"][0], max_processing_days=U_["hazirlik"][1])
        h_eski = dict(readiness_state="made_to_order", min_processing_time=U_["hazirlik"][0], max_processing_time=U_["hazirlik"][1])
        k("N9a hazirlik_eslesir: gun araligi ayni True (birimsiz, olculen bicim) / birim days True; weeks / farkli aralik / ready_to_ship False; "
          "gun alani yok (yalniz *_time) / str gun None",
          C.hazirlik_eslesir(h_, U_) is True and C.hazirlik_eslesir(dict(h_, processing_time_unit="days"), U_) is True
          and C.hazirlik_eslesir(dict(h_, processing_time_unit="weeks"), U_) is False
          and C.hazirlik_eslesir(dict(h_, max_processing_days=U_["hazirlik"][1] + 1), U_) is False
          and C.hazirlik_eslesir(dict(h_, readiness_state="ready_to_ship"), U_) is False
          and C.hazirlik_eslesir(h_eski, U_) is None and C.hazirlik_eslesir(dict(h_, min_processing_days="4"), U_) is None)
        f = SahteEtsy(); f.kur_kayitlar()
        for x in f.hazirlik:
            x["processing_time_unit"] = "weeks"
        sahte_kur(f)
        M9 = C.magaza_oku(istemci(C.SaltOkur, tok), SHOP, K)
        f2_ = SahteEtsy()
        f2_.hazirlik.append(dict(h_eski, readiness_state_id=77))
        sahte_kur(f2_)
        os.environ[C.ONAY] = "profil-olustur"
        m9, _ = hata_ver(lambda: C.main(argv(gi, kok / "outn9", "--profil-olustur")))
        os.environ.pop(C.ONAY, None)
        k("N9b haftalik tanim eslesmez (hazirlik None); gun araligi okunamayan tanim varken profil-olustur DUR, POST yok",
          M9["kayit"]["cam"]["hazirlik"] is None and m9 and "gun araligi okunamadi" in m9 and f2_.yaz() == [], (M9["kayit"]["cam"], m9, f2_.yaz()[:2]))

        # --- N10 karar dosyasi token yenilemeden ONCE: suresi dolmus token + eksik karar -> DUR-ON, token istegi yok
        f = SahteEtsy(); f.kur_kayitlar(); sahte_kur(f)
        tj = json.loads(tok.read_text()); eski_tok = tok.read_text()
        tj["obtained_at"] = "2020-01-01 00:00:00"; tok.write_text(json.dumps(tj))
        kd = json.loads(Path(gi["karar"]).read_text()); kd["cam"]["kargo"]["origin_postal_code"] = ""
        (kok / "karar_n10.json").write_text(json.dumps(kd))
        try:
            ma = kos(dict(gi, karar=str(kok / "karar_n10.json")), kok / "outn10", "pilot")
            os.environ[C.ONAY] = "profil-olustur"
            mb, _ = hata_ver(lambda: C.main(argv(dict(gi, karar=str(kok / "karar_n10.json")), kok / "outn10b", "--profil-olustur")))
        except AssertionError as e:                  # sahte Etsy token adresini gorurse AssertionError (yenileme denendi)
            ma, mb = f"TOKEN YENILENDI {e}", None
        finally:
            os.environ.pop(C.ONAY, None)
            tok.write_text(eski_tok)
        k("N10 eksik karar + suresi dolmus token: --yaz ve --profil-olustur token yenilemeden DUR-ON, hicbir istek yok",
          ma and "Merkez karari" in ma and mb and "kargo karari" in mb and f.istekler == [], (ma, mb, len(f.istekler)))

        # --- P 2. tur inceleme: her mutasyona bilinen FAIL (M15 M33 M9 M11 M41-M44 M38 M39 M46 M47 M22)
        def kos_h(*a_, **kw_):                       # kos + beklenmeyen istisna da mesaj olur (test cokmesin, FAIL versin)
            try:
                return kos(*a_, **kw_)
            except Exception as e:  # noqa: BLE001
                return f"ISTISNA {type(e).__name__}: {e}"

        # P1 (M15) yalniz CAM pilotu tamam: parti DUR, Etsy'ye tek istek yok
        f = SahteEtsy(); f.kur_kayitlar(); sahte_kur(f)
        on = kok / "outo1"; on.mkdir()
        json.dump({"tamam": [C.PILOT]}, open(on / "DURUM.json", "w"))
        m_ = kos_h(gi, on, "parti5", {C.PARTI_ONAY: "CAM-CANCER_LIBRA:1,STD-CANCER_LIBRA:2"})
        m2_, _ = hata_ver(lambda: C.secim("parti5", il, {"tamam": [C.PILOT]}))
        k("P1 yalniz CAM pilotu tamam -> parti DUR (STD pilotu da sart), istek yok", m_ and "once pilot" in m_ and m2_ and "once pilot" in m2_
          and f.istekler == [], (m_, m2_, len(f.istekler)))

        # P2 (M33) iki pilot tamam: --yaz pilot hicbir sey yazmaz, ikinci taslak yok
        f = SahteEtsy(); f.kur_kayitlar(); sahte_kur(f)
        on_o = kok / "outo2"
        m1_ = kos_h(gi, on_o, "pilot")
        n0 = len(f.yaz())
        m2_ = kos_h(gi, on_o, "pilot")
        k("P2 iki pilot tamamken --yaz pilot: secim bos, yazma yok, ilan basina tek taslak",
          m1_ is None and C.secim("pilot", il, {"tamam": C.PILOTLAR}) == [] and len(f.yaz()) == n0 and olustur_say(f) == 2 and len(f.L) == 2,
          (m1_, m2_, len(f.yaz()) - n0, olustur_say(f)))
        lid_o = json.load(open(on_o / "DURUM.json"))["ilanlar"][C.PILOT]["listing_id"]
        # U1 --urun cam: parti secimi yalniz CAM (STD yok); U2 --urun standee yalniz STD; U3 varsayilan degismez; U4 gecersiz deger reddedilir
        Dt = {"tamam": list(C.PILOTLAR)}
        s_all = C.secim("parti5", il, Dt)
        s_cam = C.secim("parti5", il, Dt, "cam")
        s_std = C.secim("parti5", il, Dt, "standee")
        k("U1-U3 --urun filtresi: cam=yalniz CAM 5, standee=yalniz STD 5, filtresiz karisik (bilinen PASS + FAIL)",
          len(s_cam) == 5 and all(x["urun"] == "cam" for x in s_cam) and len(s_std) == 5 and all(x["urun"] == "standee" for x in s_std)
          and any(x["urun"] == "standee" for x in s_all) and not any(x["urun"] == "standee" for x in s_cam), (len(s_cam), len(s_std), len(s_all)))
        h_sku = s_cam[0]["sku"]
        s_hc = C.secim("hepsi", il, Dt, "cam")
        s_h = C.secim("hepsi", il, Dt, "cam", [h_sku])
        m_hb, _ = hata_ver(lambda: C.secim("parti5", il, Dt, "cam", ["CAM-YOK_YOK"]))
        m_hp, _ = hata_ver(lambda: C.secim("parti5", il, Dt, "cam", [C.PILOT]))
        m_hm, _ = hata_ver(lambda: C.secim("pilot", il, {"tamam": []}, None, [h_sku]))
        k("H1-H4 --haric: verilen SKU secilmez (digerleri kalir); listede olmayan / pilot / pilot modu DUR; haricsiz hepsi",
          s_h is not None and h_sku not in [x["sku"] for x in s_h] and len(s_h) == len(s_hc) - 1 and [x["sku"] for x in s_h] == [x["sku"] for x in s_hc[1:]]
          and h_sku in [x["sku"] for x in s_hc] and m_hb and "gecersiz" in m_hb and m_hp and "gecersiz" in m_hp and m_hm and "pilot modunda" in m_hm, (h_sku, m_hb, m_hp, m_hm))
        # H5-H6 uctan uca (main -> yaz_hazirla -> yaz): --haric SKU yazim kumesinde (sec) ve Etsy'de YOK; parti5 hala 5 ilan yazar (filtre dilimden ONCE)
        f = SahteEtsy(); f.kur_kayitlar(); sahte_kur(f)
        oh = kok / "outh"
        kos(gi, oh, "pilot")
        POh = C.pilot_onay_deger(json.load(open(oh / "DURUM.json")))
        Dh = json.load(open(oh / "DURUM.json"))
        h1 = C.secim("parti5", il, Dh)[0]["sku"]                      # haric olmasaydi ilk yazilacak ilan
        os.environ[C.PARTI_ONAY] = POh
        try:
            sec_h = C.yaz_hazirla(gi, oh, "parti5", None, [h1])[4]
        finally:
            os.environ.pop(C.PARTI_ONAY, None)
        k("H5 yaz_hazirla: haric SKU yazim kumesinde (sec) yok, kume tam 5 ilan (filtre dilimden once: 5 dolu)",
          h1 not in [x["sku"] for x in sec_h] and len(sec_h) == 5 and [x["sku"] for x in sec_h] == [x["sku"] for x in C.secim("hepsi", il, Dh, None, [h1])[:5]], (h1, [x["sku"] for x in sec_h]))
        os.environ[C.ONAY] = "parti5"; os.environ[C.PARTI_ONAY] = POh
        try:
            C.main(argv(gi, oh, "--yaz", "parti5") + ["--haric", h1]); mh = None
        except SystemExit as e:
            mh = str(e.code)
        finally:
            os.environ.pop(C.ONAY, None); os.environ.pop(C.PARTI_ONAY, None)
        Dh2 = json.load(open(oh / "DURUM.json"))
        yazilan = [x for x in Dh2["tamam"] if x not in C.PILOTLAR]
        basliklar = {L_["title"] for L_ in f.L.values()}
        k("H6 main --haric uctan uca: parti5 5 ilan yazar, haric SKU ne DURUM'da ne Etsy'de (baslik) var, 2 pilot + 5 = 7 taslak",
          mh is None and len(yazilan) == 5 and h1 not in Dh2["tamam"] and h1 not in Dh2["ilanlar"] and il_by(il, h1)["baslik"] not in basliklar and len(f.L) == 7, (mh, yazilan, h1, len(f.L)))
        try:
            C.main(["--yaz", "parti5", "--urun", "glass"]); u4 = None
        except SystemExit as e:
            u4 = e.code
        k("U4 gecersiz --urun degeri reddedilir", u4 not in (None, 0), u4)

        def geri_oku(boz, okuma_arasi=False):
            """Tamamlanmis CAM pilotunu yeniden geri okur; boz(L) sahte Etsy'deki ilani bozar (okuma_arasi: ilk L okumasindan sonra,
            geri okumanin videos GET'inden hemen sonra). -> (mesaj, yazma sayisi). Ilan sonra geri yuklenir."""
            Dg = json.load(open(on_o / "DURUM.json")); Dg["tamam"] = []; Dg["ilanlar"][C.PILOT]["asama"] = "nitelik"
            json.dump(Dg, open(on_o / "DURUM.json", "w"))
            yedek = json.loads(json.dumps(f.L[lid_o]))
            if okuma_arasi:
                f.get_sonra = {rf"^/listings/{lid_o}/videos$": lambda: boz(f.L[lid_o])}
            else:
                boz(f.L[lid_o])
            n0_ = len(f.yaz())
            m_ = kos_h(gi, on_o, "pilot")
            f.L[lid_o], f.get_sonra = yedek, {}
            return m_, len(f.yaz()) - n0_

        def ayarla(**d):
            return lambda L: L.update(d)

        m_, y_ = geri_oku(lambda L: None)
        k("P3 geri okuma bilinen PASS: bozulmamis pilot yeniden dogrulanir, yazma yok", m_ is None and y_ == 0, (m_, y_))
        bozuklar = [
            ("P4 (M9) gorsel listing_image_id farkli", lambda L: L["_ims"][1].update(listing_image_id=L["_ims"][1]["listing_image_id"] + 1), "gorsel icerigi"),
            ("P5 (M11) gorsel genislik 2999", lambda L: L["_ims"][1].update(full_width=2999), "gorsel icerigi"),
            ("P6 (M11) gorsel yukseklik 2249", lambda L: L["_ims"][2].update(full_height=2249), "gorsel icerigi"),
            ("P7 (M41) kargo profili farkli", lambda L: L.update(shipping_profile_id=L["shipping_profile_id"] + 1), "kargo iade bolum ortak"),
            ("P8 (M41) iade politikasi farkli", lambda L: L.update(return_policy_id=L["return_policy_id"] + 1), "kargo iade bolum ortak"),
            ("P9 (M41) bolum farkli", lambda L: L.update(shop_section_id=L["shop_section_id"] + 1), "kargo iade bolum ortak"),
            ("P10 (M41) uretim ortagi farkli", ayarla(production_partners=[dict(production_partner_id=1234567)]), "kargo iade bolum ortak"),
            ("P11 (M41) uretim ortagi fazla", lambda L: L["production_partners"].append(dict(production_partner_id=1234567)), "kargo iade bolum ortak"),
            ("P12 (M42) nitelik deger id farkli", lambda L: [v.update(value_ids=[999]) for v in L["_props"].values()], "nitelikler"),
            ("P13 (M42) nitelik yok", ayarla(_props={}), "nitelikler"),
            ("P14 (M43) 3. kutu talimati farkli", lambda L: L["_per"][2].update(instructions=L["_per"][2]["instructions"] + " x"), "3 kutu"),
            ("P15 (M43) kutu eksik", lambda L: L.update(_per=L["_per"][:2]), "3 kutu"),
            ("P16 (M43) kutu zorunluluk farkli", lambda L: L["_per"][0].update(required=not L["_per"][0]["required"]), "3 kutu"),
        ]
        for ad_, boz_, anahtar in bozuklar:
            m_, y_ = geri_oku(boz_)
            k(f"{ad_} -> FAIL kontrol '{anahtar}', yazma yok", m_ and "FAIL kontrol" in m_ and anahtar in m_ and y_ == 0, (m_, y_))
        m_, y_ = geri_oku(ayarla(state="inactive"), okuma_arasi=True)
        k("P17 (M44) geri okumada state inactive (ilk okuma draft) -> HATA son state, yazma yok", m_ and "son state inactive" in m_ and y_ == 0, (m_, y_))
        m_, y_ = geri_oku(lambda L: None)
        k("P18 geri yuklenince yine PASS (bozma testleri birbirini etkilemez)", m_ is None and y_ == 0, (m_, y_))

        # P19 (M38) yazim adimindan sonra state draft degil (inactive): DUR, sonraki adima gecilmez
        f = SahteEtsy(); f.kur_kayitlar(); f.aktif_et = "inventory"; f.durum_deger = "inactive"; sahte_kur(f)
        m_ = kos_h(gi, kok / "outo19", "pilot")
        y_ = [p for _, p, *__ in f.yaz()]
        k("P19 (M38) envanterden sonra state inactive -> DUR 'beklenmeyen state', gorsel / video / kutu yazimi yok",
          m_ and "beklenmeyen state inactive" in m_ and not any(re.search(r"/(images|videos|personalization)$", p) for p in y_), (m_, y_))

        # P20 (M39) gorsel POST 500: tek gonderim, yeniden yukleme yok (cift gorsel riski)
        f = SahteEtsy(); f.kur_kayitlar(); f.hata = {r"/images$": [500, 1]}; sahte_kur(f)
        m_ = kos_h(gi, kok / "outo20", "pilot")
        n_img = len([1 for _, p, *__ in f.yaz() if p.endswith("/images")])
        k("P20 (M39) gorsel POST 500 -> tek POST, DUR, yeniden gonderim yok", m_ and "500" in m_ and n_img == 1, (m_, n_img))

        # P21-O24 (M46) kargo profili: cikis ulkesi / hedef / ucret / fazla hedef farkliysa magaza kaydi FAIL, --yaz DUR, yazma yok
        def profil_boz(fn):
            f_ = SahteEtsy(); f_.kur_kayitlar(); fn(list(f_.profil.values())[0]); sahte_kur(f_)
            M_ = C.magaza_oku(istemci(C.SaltOkur, tok), SHOP, K)
            m_ = kos_h(gi, Path(tempfile.mkdtemp(dir=kok)), "pilot")
            return M_["kayit_hata"], m_, f_.yaz()
        dst = lambda sp: sp["shipping_profile_destinations"][0]   # noqa: E731
        for ad_, fn in (("P21 cikis ulkesi CA", lambda sp: sp.update(origin_country_iso="CA")),
                        ("P22 hedef DE", lambda sp: dst(sp).update(destination_country_iso="DE")),
                        ("P23 ilk urun ucreti 12.00", lambda sp: dst(sp).update(primary_cost=dict(amount=1200, divisor=100))),
                        ("P24 ek urun ucreti 5.90", lambda sp: dst(sp).update(secondary_cost=dict(amount=590, divisor=100))),
                        ("P25 fazla hedef GB", lambda sp: sp["shipping_profile_destinations"].append(dict(dst(sp), destination_country_iso="GB")))):
            kh_, m_, y_ = profil_boz(fn)
            k(f"{ad_} (M46) -> kayit hatasi 'hedefleri', --yaz DUR, yazma yok", any("hedefleri" in x for x in kh_) and m_ and "magaza kaydi" in m_
              and y_ == [], (kh_, m_, y_[:2]))

        # P26-O28 (M47) iade politikasi: iade ya da degisim kabul ediyor / politika yok -> kayit hatasi, --yaz DUR
        for ad_, iade_ in (("P26 iade kabul ediyor", [dict(return_policy_id=C.IADE_ID, accepts_returns=True, accepts_exchanges=False)]),
                           ("P27 degisim kabul ediyor", [dict(return_policy_id=C.IADE_ID, accepts_returns=False, accepts_exchanges=True)]),
                           ("P28 politika yok (baska id)", [dict(return_policy_id=C.IADE_ID + 1, accepts_returns=False, accepts_exchanges=False)])):
            f = SahteEtsy(); f.kur_kayitlar(); f.iade = iade_; sahte_kur(f)
            kh_ = C.magaza_oku(istemci(C.SaltOkur, tok), SHOP, K)["kayit_hata"]
            m_ = kos_h(gi, Path(tempfile.mkdtemp(dir=kok)), "pilot")
            k(f"{ad_} (M47) -> kayit hatasi 'iade politikasi', --yaz DUR, yazma yok", any("iade politikasi" in x for x in kh_) and m_
              and "magaza kaydi" in m_ and f.yaz() == [], (kh_, m_))

        # P29-O30 (M22) ayni baslikli iki taslak: DUR (DURUM kaydi olsa da), yazma yok
        for ad_, D_ in (("P29 DURUM'da kayit yok", None), ("P30 DURUM kaydi ikisinden birini gosteriyor", {"ilanlar": {C.PILOT: {"listing_id": 7100000101}}})):
            f = SahteEtsy(); f.kur_kayitlar(); sahte_kur(f)
            for lid_ in (7100000101, 7100000102):
                f.L[lid_] = dict(listing_id=lid_, state="draft", title=pil["baslik"], taxonomy_id=K["cam"]["taxonomy_id"], _inv=dict(products=[]),
                                 _ims=[], _vids=[], _per=[], _props={})
            on = Path(tempfile.mkdtemp(dir=kok))
            if D_:
                json.dump(D_, open(on / "DURUM.json", "w"))
            m_ = kos_h(gi, on, "pilot")
            k(f"{ad_} (M22) -> DUR 'ayni baslikli 2 ilan', yazma yok", m_ and "ayni baslikli 2 ilan" in m_ and f.yaz() == [], (m_, f.yaz()[:2]))

        # --- Q --yaz is akisi PR'i: pilot onayi listing_id'ye bagli, parti oncesi pilot state, 100 ustu taslakta ayni baslik
        k("Q1 pilot_onay_deger: iki pilot tamam + tamsayi lid -> 'sku:lid,sku:lid'; eksik / BELIRSIZ / str / bool / 0 / tamam degil -> None",
          C.pilot_onay_deger({"tamam": C.PILOTLAR, "ilanlar": {C.PILOTLAR[0]: {"listing_id": 11}, C.PILOTLAR[1]: {"listing_id": 12}}})
          == "CAM-CANCER_LIBRA:11,STD-CANCER_LIBRA:12"
          and all(C.pilot_onay_deger({"tamam": t_, "ilanlar": {C.PILOTLAR[0]: {"listing_id": 11}, C.PILOTLAR[1]: {"listing_id": v_}}}) is None
                  for t_, v_ in ((C.PILOTLAR, None), (C.PILOTLAR, "BELIRSIZ"), (C.PILOTLAR, "12"), (C.PILOTLAR, True), (C.PILOTLAR, 0),
                                 ([C.PILOT], 12))))
        f = SahteEtsy(); f.kur_kayitlar(); sahte_kur(f)
        on_q = kok / "outq2"
        kos(gi, on_q, "pilot")
        Dq = json.load(open(on_q / "DURUM.json")); POq = C.pilot_onay_deger(Dq)
        lq = Dq["ilanlar"][C.PILOT]["listing_id"]; lq2 = Dq["ilanlar"][C.PILOTLAR[1]]["listing_id"]
        Dx = json.loads(json.dumps(Dq)); Dx["ilanlar"][C.PILOT]["listing_id"] = lq + 1000       # pilot yeniden olustu (yeni lid)
        json.dump(Dx, open(on_q / "DURUM.json", "w"))
        n0 = len(f.istekler)
        m_ = kos_h(gi, on_q, "parti5", {C.PARTI_ONAY: POq})
        json.dump(Dq, open(on_q / "DURUM.json", "w"))
        k("Q2 pilot lid degisti (eski onay) -> DUR-ON, Etsy'ye tek istek yok", m_ and "DUR-ON" in m_ and C.PARTI_ONAY in m_
          and len(f.istekler) == n0, (m_, len(f.istekler) - n0))

        for ad_, po_ in (("STD lid yanlis, CAM dogru", f"CAM-CANCER_LIBRA:{lq},STD-CANCER_LIBRA:{lq2 + 1}"),
                         ("sonuna ek rakam", POq + "5"), ("CAM lid yanlis, STD dogru", f"CAM-CANCER_LIBRA:{lq + 1},STD-CANCER_LIBRA:{lq2}"),
                         ("sira ters", f"STD-CANCER_LIBRA:{lq2},CAM-CANCER_LIBRA:{lq}")):
            n0 = len(f.istekler)
            m_ = kos_h(gi, on_q, "parti5", {C.PARTI_ONAY: po_})
            k(f"Q2b pilot onayi {ad_} -> DUR-ON, Etsy'ye tek istek yok", m_ and "DUR-ON" in m_ and C.PARTI_ONAY in m_ and len(f.istekler) == n0,
              (m_, len(f.istekler) - n0))

        def pilot_boz(ad_, boz, lid_=lq):
            yedek = json.loads(json.dumps(f.L.get(lid_)))
            boz(f.L, lid_)
            n0_, nw_ = len(f.istekler), len(f.yaz())
            m_ = kos_h(gi, on_q, "parti5", {C.PARTI_ONAY: POq})
            pil_get = [p_ for m2, p_, *_ in f.istekler[n0_:] if m2 == "GET" and p_ in (f"/listings/{lq}", f"/listings/{lq2}")]
            f.L[lid_] = yedek
            k(f"Q3 parti oncesi pilot {ad_} -> DUR 'pilot', yazma yok (pilot GET okundu)", m_ and "pilot" in m_ and "parti baslamadi" in m_
              and len(f.yaz()) == nw_ and pil_get, (m_, len(f.yaz()) - nw_, pil_get))
        pilot_boz("CAM active", lambda L, i: L[i].update(state="active"))
        pilot_boz("CAM inactive", lambda L, i: L[i].update(state="inactive"))
        pilot_boz("CAM silinmis", lambda L, i: L.pop(i))
        pilot_boz("CAM baslik farkli", lambda L, i: L[i].update(title="Baska baslik"))
        pilot_boz("CAM kategori farkli", lambda L, i: L[i].update(taxonomy_id=2003))
        pilot_boz("STD active", lambda L, i: L[i].update(state="active"), lq2)
        # ORTA-B (inceleme 10 Ara 2. tur): pilot ilan bugunku magaza kaydiyla ayni olmali
        pilot_boz("CAM kargo profili farkli", lambda L, i: L[i].update(shipping_profile_id=L[i]["shipping_profile_id"] + 1))
        pilot_boz("CAM bolum farkli", lambda L, i: L[i].update(shop_section_id=L[i]["shop_section_id"] + 1))
        pilot_boz("CAM iade farkli", lambda L, i: L[i].update(return_policy_id=1))
        pilot_boz("CAM uretim ortagi farkli", lambda L, i: L[i].update(production_partners=[dict(production_partner_id=1234567)]))
        pilot_boz("CAM ilan fiyati farkli", lambda L, i: L[i].update(price=dict(amount=7990, divisor=100, currency_code="USD")))
        pilot_boz("STD ilan fiyati yok", lambda L, i: L[i].pop("price"), lq2)

        def inv_boz(**kw):
            def b_(L, i):
                o_ = L[i]["_inv"]["products"][0]["offerings"][0]
                for a_, v_ in kw.items():
                    if a_ == "sku":
                        L[i]["_inv"]["products"][0]["sku"] = v_
                    else:
                        o_[a_] = v_
            return b_
        pilot_boz("CAM envanter fiyati farkli", inv_boz(price=dict(amount=8000, divisor=100)))
        pilot_boz("CAM envanter stok farkli", inv_boz(quantity=5))
        pilot_boz("CAM envanter hazirlik farkli", inv_boz(readiness_state_id=1))
        pilot_boz("STD envanter sku farkli", inv_boz(sku="STD-ARIES_ARIES"), lq2)
        pilot_boz("CAM envanter iki urun", lambda L, i: L[i]["_inv"]["products"].append(json.loads(json.dumps(L[i]["_inv"]["products"][0]))))
        n0, nw = len(f.istekler), len(f.yaz())
        m_ = kos_h(gi, on_q, "parti5", {C.PARTI_ONAY: POq})
        Dq2 = json.load(open(on_q / "DURUM.json"))
        k("Q4 bilinen PASS: pilotlar draft + baslik + kategori dogru -> parti5 yazar (tamam 2 -> 7), iki pilot GET'i parti oncesi",
          m_ is None and len(Dq2["tamam"]) == 7 and len(f.yaz()) > nw
          and {p_ for m2, p_, *_ in f.istekler[n0:n0 + 40] if m2 == "GET"} >= {f"/listings/{lq}", f"/listings/{lq2}"}, (m_, Dq2.get("tamam")))

        # Q10 durum_ilanlari 3000 siniri (inceleme 10 Ara 2. tur DUSUK-1): count 3100 -> 31. sayfadan once DUR; 3000 tam -> PASS
        class SayfaApi:
            def __init__(s_, count): s_.count, s_.n = count, 0
            def get(s_, p_, params=None):
                s_.n += 1; off_ = params["offset"]
                return dict(count=s_.count, results=[dict(listing_id=off_ + j_ + 1, title="t") for j_ in range(min(100, max(0, s_.count - off_)))])
        a3 = SayfaApi(3001); m3, _ = hata_ver(lambda: C.durum_ilanlari(a3, SHOP, "draft"))
        a31 = SayfaApi(3100); m31, _ = hata_ver(lambda: C.durum_ilanlari(a31, SHOP, "draft"))
        a30 = SayfaApi(3000); L30, sf30 = C.durum_ilanlari(a30, SHOP, "draft")
        k("Q10 durum_ilanlari: count 3001 / 3100 -> ilk sayfada DUR '3000 ustu'; tam 3000 -> 30 sayfa, 3000 ilan (PASS)",
          m3 and "3000 ustu" in m3 and a3.n == 1 and m31 and "3000 ustu" in m31 and len(L30) == 3000 and sf30 == 30,
          (m3, a3.n, m31, len(L30), sf30))

        # Q5-Q8 ayni baslik taramasi TUM taslaklari okur (100 siniri yok); sayfa GET'leri kota planinda
        def taslak_doldur(f_, n_, bas=1):
            for i_ in range(n_):
                f_.L[7200000000 + bas + i_] = dict(listing_id=7200000000 + bas + i_, state="draft", title=f"Eski taslak {i_}", _inv=dict(products=[]),
                                                   _ims=[], _vids=[], _per=[], _props={})
        f = SahteEtsy(); f.kur_kayitlar(); sahte_kur(f); taslak_doldur(f, 150)
        api = istemci(C.Kilitli, tok); M = C.magaza_oku(api, SHOP, K)
        f.L[7299999999] = dict(listing_id=7299999999, state="draft", title=pil["baslik"], taxonomy_id=K["cam"]["taxonomy_id"],
                               _inv=dict(products=[]), _ims=[], _vids=[], _per=[], _props={})     # magaza okumasindan SONRA, 151. taslak
        (kok / "outq5").mkdir()
        m_, _ = hata_ver(lambda: C.yaz_ilan(api, SHOP, kok / "outq5", pil, M, K, G, gi["gorsel_kok"], {}))
        k("Q5 ayni baslikli taslak 100'un otesinde (151.) -> DUR 'kaydi olmayan ayni baslikli', ikinci ilan acilmaz, yazma yok",
          m_ and "kaydi olmayan ayni baslikli" in m_ and f.yaz() == [], (m_, f.yaz()[:2]))
        f = SahteEtsy(); f.kur_kayitlar(); sahte_kur(f); taslak_doldur(f, 150)
        api = istemci(C.Kilitli, tok); M = C.magaza_oku(api, SHOP, K)
        f.say_ek = 1                                                           # count 151, 150 donuyor
        (kok / "outq6").mkdir()
        m_, _ = hata_ver(lambda: C.yaz_ilan(api, SHOP, kok / "outq6", pil, M, K, G, gi["gorsel_kok"], {}))
        k("Q6 ayni baslik taramasi kesik (150 / 151) -> DUR 'kesik', yazma yok", m_ and "kesik" in m_ and f.yaz() == [], (m_, f.yaz()[:2]))
        f = SahteEtsy(); f.kur_kayitlar(); sahte_kur(f); taslak_doldur(f, 150)
        api = istemci(C.Kilitli, tok); M = C.magaza_oku(api, SHOP, K)
        (kok / "outq7").mkdir(); n0 = len(f.istekler)
        m_, _ = hata_ver(lambda: C.yaz_ilan(api, SHOP, kok / "outq7", pil, M, K, G, gi["gorsel_kok"], {}))
        sy_ = [x for x in f.istekler[n0:] if x[0] == "GET" and x[1] == f"/shops/{SHOP}/listings"]
        k("Q7 bilinen PASS 150 taslak: yazim tamam, ayni baslik 2 sayfa okur; ilan istegi = istek_ilan + taslak_sayfa_ek(150, 1) = 25",
          m_ is None and len(sy_) == 2 and [x[2]["offset"] for x in sy_] == [0, 100] and C.taslak_sayfa_ek(150, 1) == 1
          and len(f.istekler) - n0 == C.istek_ilan(3, True, 1) + C.taslak_sayfa_ek(150, 1) == 25, (m_, len(sy_), len(f.istekler) - n0))
        k("Q8 taslak_sayfa_ek: 0/2 -> 0, 98/2 -> 0, 99/2 -> 1, 150/2 -> 1, 199/2 -> 2, 1000/156 -> 11",
          [C.taslak_sayfa_ek(a_, b_) for a_, b_ in ((0, 2), (98, 2), (99, 2), (150, 2), (199, 2), (1000, 156))] == [0, 0, 1, 1, 2, 11])
        # Q9 kota plani taslak sayfalarini sayar: kalan (plan + 10) ile (plan + sayfa + 10) arasinda -> KOTA YETMEZ, yazma yok
        import contextlib, io

        def kota_kos(v_):
            f_ = SahteEtsy(); f_.kur_kayitlar(); sahte_kur(f_); taslak_doldur(f_, 150)
            f_.tuket = (rf"^/shops/{SHOP}/listings$", v_)
            b_ = io.StringIO()
            with contextlib.redirect_stdout(b_):
                m2 = kos_h(gi, Path(tempfile.mkdtemp(dir=kok)), "pilot")
            return f_, m2, b_.getvalue()
        fa, ma_, ca_ = kota_kos(4000)
        r_ = re.search(r"KOTA kalan (\d+), gerek (\d+)", ca_)
        ofs = 4000 - int(r_.group(1)) if r_ else None
        fb, mb_, _ = kota_kos(80 - 1 + ofs) if ofs is not None else (None, None, "")
        k("Q9 kota plani taslak sayfasi dahil: 150 taslak + 2 pilot -> gerek 2 x (34 + 1) + 10 = 80; kalan 79 -> KOTA YETMEZ, yazma yok",
          ma_ is None and r_ and int(r_.group(2)) == 80 and "taslak sayfa 1" in ca_ and mb_ and "KOTA YETMEZ" in mb_ and fb.yaz() == [],
          (ma_, r_ and r_.groups(), mb_))

        # --- N11 kota yetmezse kac ilan sigdigi ve parti onerisi
        k("N11 kota_oneri: 3 ilan x 34 + 10 = 112; kalan 80 -> 2 ilan, oneri yok; kalan 1000 / 5 ilan -> parti5",
          C.kota_oneri(80, [34, 34, 34]) == (2, "yok (kota yenilenince)") and C.kota_oneri(1000, [34] * 5) == (5, "parti5"))

        # --- V yalniz-video modu: yazilmis taslaga eksik video; baska hicbir sey yazilmaz
        def vkos(gi_, out_, mod, ekarg=(), ek=None):
            os.environ[C.ONAY] = mod
            if ek:
                os.environ.update(ek)
            try:
                C.main(argv(gi_, out_, "--yaz", mod, *ekarg))
                return None
            except SystemExit as e:
                return str(e.code)
            except requests.exceptions.ConnectionError as e:
                return f"KOPMA {e}"
            except Exception as e:  # noqa: BLE001
                return f"ISTISNA {type(e).__name__}: {e}"
            finally:
                os.environ.pop(C.ONAY, None)
                for a_ in (ek or {}):
                    os.environ.pop(a_, None)

        def vkur(ad):
            """pilot + parti5 yazilmis (8 tamam); parti5'in 2 ilaninin videosu Etsy'den ve DURUM'dan silinir (video-siz taslak)."""
            f_ = SahteEtsy(); f_.kur_kayitlar(); sahte_kur(f_)
            on_ = kok / ad
            kos(gi, on_, "pilot")
            D_ = json.load(open(on_ / "DURUM.json"))
            po_ = C.pilot_onay_deger(D_)
            kos(gi, on_, "parti5", {C.PARTI_ONAY: po_})
            D_ = json.load(open(on_ / "DURUM.json"))
            sk_ = [x for x in D_["tamam"] if x not in C.PILOTLAR]
            for x in sk_[:2]:
                f_.L[D_["ilanlar"][x]["listing_id"]]["_vids"] = []
                D_["video"].pop(x)
            json.dump(D_, open(on_ / "DURUM.json", "w"), indent=1)
            return f_, on_, D_, po_, sk_

        def vpostlar(f_):
            return [(m_, p_) for m_, p_, *_ in f_.yaz()]

        f, on, Dv, PO, sk = vkur("outv1")
        x1, x2 = sk[0], sk[1]
        l1, l2 = Dv["ilanlar"][x1]["listing_id"], Dv["ilanlar"][x2]["listing_id"]
        n0 = len(f.yaz())
        mv0 = vkos(gi, on, "video1")                                   # pilot onayi yok
        k("V1 video1: pilot onayi yok -> DUR-ON, tek istek yok (bilinen FAIL)", mv0 and "DUR-ON" in mv0 and len(f.yaz()) == n0, mv0)
        mv1 = vkos(gi, on, "video1", ek={C.PARTI_ONAY: PO})
        D1v = json.load(open(on / "DURUM.json"))
        yz = f.yaz()[n0:]
        k("V2 video1 (bilinen PASS): 1 ilana TEK video POST, baska yazma yok, state draft, DURUM video kaydi + tamam ayni, 2. ilan dokunulmadi",
          mv1 is None and [(m_, p_) for m_, p_, *_ in yz] == [("POST", f"/shops/{SHOP}/listings/{l1}/videos")]
          and len(f.L[l1]["_vids"]) == 1 and f.L[l1]["state"] == "draft" and D1v["video"][x1] == l1 and x2 not in D1v["video"]
          and D1v["tamam"] == Dv["tamam"] and f.L[l2]["_vids"] == [], (mv1, yz, D1v.get("video")))
        mv2 = vkos(gi, on, "video1", ek={C.PARTI_ONAY: PO})
        yz2 = f.yaz()[n0:]
        k("V3 video1 ikinci kosu: sirada x2 -> yalniz x2'ye video; x1'e ikinci video yok", mv2 is None and len(f.L[l1]["_vids"]) == 1 and len(f.L[l2]["_vids"]) == 1
          and len(yz2) == 2, (mv2, yz2))
        n1 = len(f.yaz())
        mv3 = vkos(gi, on, "video", ek={C.PARTI_ONAY: PO})
        k("V4 video: uygun ilan kalmadi -> yazma yok (cift yukleme yok)", mv3 is None and len(f.yaz()) == n1, (mv3, len(f.yaz()) - n1))

        # V5 --yalniz uygun degil (pilot / videosu gonderilmis / listede yok) -> DUR-ON, yazma yok
        n1 = len(f.yaz())
        r5 = [vkos(gi, on, "video1", ("--yalniz", y_), {C.PARTI_ONAY: PO}) for y_ in (C.PILOT, x1, "CAM-XXXX_YYYY")]
        k("V5 --yalniz pilot / videosu kayitli / listede olmayan -> DUR-ON, yazma yok (bilinen FAIL)",
          all(m_ and "DUR-ON" in m_ for m_ in r5) and len(f.yaz()) == n1, r5)

        # V6 Etsy'de video var ama DURUM'da kayit yok -> yuklenmez, kayda alinir
        f, on, Dv, PO, sk = vkur("outv6")
        l1 = Dv["ilanlar"][sk[0]]["listing_id"]
        f.L[l1]["_vids"] = [dict(video_id=1, video_state="active")]
        n0 = len(f.yaz())
        mv = vkos(gi, on, "video1", ("--yalniz", sk[0]), {C.PARTI_ONAY: PO})
        Dv6 = json.load(open(on / "DURUM.json"))
        k("V6 video Etsy'de zaten var -> POST yok, DURUM'a kaydedilir", mv is None and len(f.yaz()) == n0 and Dv6["video"][sk[0]] == l1 and len(f.L[l1]["_vids"]) == 1, (mv, Dv6.get("video")))

        # V7 video POST kopar + gorunmuyor -> ikinci kosu ikinci video YUKLEMEZ
        f, on, Dv, PO, sk = vkur("outv7")
        l1 = Dv["ilanlar"][sk[0]]["listing_id"]
        f.kop = {r"/videos$": 1}; f.video_gorunmez = True
        n0 = len(f.yaz())
        m1 = vkos(gi, on, "video1", ("--yalniz", sk[0]), {C.PARTI_ONAY: PO})
        m2 = vkos(gi, on, "video1", ("--yalniz", sk[0]), {C.PARTI_ONAY: PO})
        k("V7 video kopma + gorunmuyor: --yalniz sku, ikinci kosu UYGUN DEGIL DUR-ON, ikinci POST yok", m1 and "KOPMA" in m1 and m2 and "DUR-ON" in m2
          and len(f.yaz()) - n0 == 1, (m1, m2, len(f.yaz()) - n0))
        m3 = vkos(gi, on, "video1", ek={C.PARTI_ONAY: PO})
        k("V7b ayni durumda --yalniz'siz kosu da o ilana tekrar video yuklemez (kayit var)", len([1 for m_, p_, *_ in f.yaz()[n0:] if f"/{l1}/videos" in p_]) == 1, (m3,))

        # V8 taslak degil (active) -> dokunulmaz, istek yok
        f, on, Dv, PO, sk = vkur("outv8")
        l1 = Dv["ilanlar"][sk[0]]["listing_id"]
        f.L[l1]["state"] = "active"
        n0 = len(f.yaz())
        mv = vkos(gi, on, "video1", ("--yalniz", sk[0]), {C.PARTI_ONAY: PO})
        k("V8 ilan active -> 'draft/baslik/kategori uyusmuyor' DUR, yazma yok", mv and "uyusmuyor" in mv and len(f.yaz()) == n0, mv)

        # V9 video POST sonrasi ilan active olursa acil inactive
        f, on, Dv, PO, sk = vkur("outv9")
        l1 = Dv["ilanlar"][sk[0]]["listing_id"]
        eski_post_v = requests.post

        def post_aktif(url, **kw):
            y_ = eski_post_v(url, **kw)
            if url.endswith(f"/{l1}/videos"):
                f.L[l1]["state"] = "active"
            return y_
        requests.post = EC.requests.post = post_aktif
        mv = vkos(gi, on, "video1", ("--yalniz", sk[0]), {C.PARTI_ONAY: PO})
        requests.post = EC.requests.post = eski_post_v
        k("V9 video sonrasi active -> acil PATCH inactive, DUR (cikis 2)", mv is not None and f.L[l1]["state"] == "inactive", (mv, f.L[l1]["state"]))

        # V10 kota yetmez -> baslanmadi
        f, on, Dv, PO, sk = vkur("outv10")
        n0 = len(f.yaz())
        f.tuket = (r"/inventory$|/properties$|/listings$", 30)
        f.kalan = 25
        mv = vkos(gi, on, "video1", ek={C.PARTI_ONAY: PO})
        k("V10 kota yetmez (kalan 25 < 12 + 10) -> DUR KOTA YETMEZ, yazma yok", mv and "KOTA YETMEZ" in mv and len(f.yaz()) == n0, mv)

        # V11 girdi pilot onayindan sonra degisti -> DUR-ON
        f, on, Dv, PO, sk = vkur("outv11")
        kp = kok / "v11_metin.csv"; kp.write_bytes(Path(gi["metin"]).read_bytes() + bytes([10]))
        n0 = len(f.istekler)
        mv = vkos(dict(gi, metin=str(kp)), on, "video1", ek={C.PARTI_ONAY: PO})
        k("V11 girdi degisti -> DUR-ON pilot onayindaki girdiden farkli, tek istek yok", mv and "pilot onayindaki girdiden farkli" in mv and len(f.istekler) == n0, mv)

        # V13 VideoKilit: video modunda video POST + acil PATCH disi her yazma YASAK; ilan istegi VIDEO_ISTEK'i asmaz; --urun ile celisen --yalniz DUR-ON
        f, on, Dv, PO, sk = vkur("outv13")
        l1 = Dv["ilanlar"][sk[0]]["listing_id"]
        api = istemci(C.VideoKilit, tok); api.lid = l1; n13 = len(f.yaz())
        yas = [(ad_, hata_ver(fn)[0]) for ad_, fn in (
            ("PUT inventory", lambda: api._call("PUT", f"/listings/{l1}/inventory", data={})),
            ("POST images", lambda: api._call("POST", f"/shops/{SHOP}/listings/{l1}/images", data={})),
            ("POST personalization", lambda: api._call("POST", f"/shops/{SHOP}/listings/{l1}/personalization", data={})),
            ("PUT properties", lambda: api._call("PUT", f"/shops/{SHOP}/listings/{l1}/properties/1", data={})),
            ("baska ilana video", lambda: api._call("POST", f"/shops/{SHOP}/listings/{l1 + 1}/videos", data={})),
            ("PATCH active", lambda: api._call("PATCH", f"/shops/{SHOP}/listings/{l1}", data={"state": "active"})))]
        k("V13a VideoKilit: inventory / gorsel / kisisellestirme / nitelik / baska ilan / PATCH active -> YASAK, istek yok",
          all(m_ and "YASAK" in m_ for _, m_ in yas) and len(f.yaz()) == n13, yas)
        mv = vkos(gi, on, "video1", ("--yalniz", sk[0]), {C.PARTI_ONAY: PO})
        rp = json.load(open(on / f"CAMSTD_VIDEO_{sk[0]}.json"))
        k("V13b ilan basi istek sayisi <= VIDEO_ISTEK (rapor); basarili kosuda state draft", mv is None and 0 < rp["istek"] <= C.VIDEO_ISTEK, (mv, rp.get("istek")))
        import camstd_durum_kapi as DK13
        D13 = json.load(open(on / "DURUM.json"))
        k("V13d gercek video_ilan DURUM'u durum kapisindan gecer (ilk kosu ve onceki DURUM'a gore)", DK13.kapi("-", on / "DURUM.json") == []
          and DK13.kapi(on / "DURUM.json", on / "DURUM.json") == [] and D13["video"][sk[0]] == l1, (DK13.kapi("-", on / "DURUM.json"),))
        f, on14, Dv, PO, sk = vkur("outv14")
        l1 = Dv["ilanlar"][sk[0]]["listing_id"]
        eski_vp = requests.post

        def post_failed(url, **kw):
            y_ = eski_vp(url, **kw)
            if url.endswith(f"/{l1}/videos"):
                f.L[l1]["_vids"][-1]["video_state"] = "failed"
            return y_
        requests.post = EC.requests.post = post_failed
        mv = vkos(gi, on14, "video1", ("--yalniz", sk[0]), {C.PARTI_ONAY: PO})
        requests.post = EC.requests.post = eski_vp
        k("V13e video_state failed -> FAIL video", mv and "FAIL video" in mv and "basarisiz" in mv, mv)
        u_ = "standee" if sk[0].startswith("CAM-") else "cam"
        mu = vkos(gi, on, "video1", ("--yalniz", sk[0], "--urun", u_), {C.PARTI_ONAY: PO})
        k("V13c --urun ile celisen --yalniz SKU -> DUR-ON, yazma yok", mu and "celisen" in mu, mu)

        # V12 --yalniz yaz modlarinda reddedilir
        mv = vkos(gi, on, "parti5", ("--yalniz", sk[0]), {C.PARTI_ONAY: PO})
        k("V12 --yalniz yaz modunda -> DUR-ON, yazma yok", mv and "yalniz video" in mv, mv)
    finally:
        shutil.rmtree(kok, ignore_errors=True)
        EC.BEYAN_HATA.clear()
    n = sum(SONUC)
    print(f"{n}/{len(SONUC)}")
    return 0 if n == len(SONUC) else 1


if __name__ == "__main__":
    try:
        rc = main()
    except BaseException as e:  # noqa: BLE001
        import traceback
        traceback.print_exc()
        print(f"FAIL beklenmeyen hata {type(e).__name__}: {e}")
        rc = 1
    EC.BEYAN_HATA.clear()
    sys.stdout.flush()
    os._exit(rc)
