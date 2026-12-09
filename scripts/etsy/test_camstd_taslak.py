#!/usr/bin/env python3
"""camstd_taslak.py testi (cam odul + standee 156 Etsy taslagi). AG KAPALI (TEST AGI kurali, emsal scripts/sosyal/test_metricool_yedek.py:19-25):
gercek Etsy yok; ortak istemcinin (etsy_common.Etsy) requests.request / requests.post cagrilari bellekteki sahte Etsy'ye gider, yani
gercek kapilar (html_coz, AI beyan, metin yasak, kota tabani) kosar. Her kapi bilinen PASS + bilinen FAIL. Calistir: python -I test_camstd_taslak.py
Mutasyon denemesi icin CAMSTD_MODUL_DIR = bozulmus kopyanin klasoru (bu test o klasordeki camstd_taslak.py'yi yukler).
Istege bagli: CAMSTD_GERCEK_METIN = yeni_urun_plan/ilan_metni klasoru (gercek 156 satir metin kapisindan gecer; yoksa ATLANDI)."""
import socket
import urllib.request


def _ag_yok(*a, **k):
    raise AssertionError("gercek ag acilmaya calisildi")


socket.socket = _ag_yok
socket.create_connection = _ag_yok
urllib.request.urlopen = _ag_yok

import csv  # noqa: E402
import json  # noqa: E402
import os  # noqa: E402
import re  # noqa: E402
import shutil  # noqa: E402
import struct  # noqa: E402
import sys  # noqa: E402
import tempfile  # noqa: E402
import time  # noqa: E402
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
        self.bolum, self.profil, self.hazirlik = [], {}, [dict(readiness_state_id=1530862376601, readiness_state="made_to_order",
                                                                min_processing_time=3, max_processing_time=5)]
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
                                      min_processing_time=U["hazirlik"][0], max_processing_time=U["hazirlik"][1]))
            self.bolum.append(dict(shop_section_id=len(self.bolum) + 61000000, title=U["bolum"]))
            pid = 320000000000 + len(self.profil)
            self.profil[pid] = dict(shipping_profile_id=pid, title=U["profil"], origin_country_iso="US",
                                    shipping_profile_destinations=[dict(destination_country_iso="US", primary_cost=dict(amount=990, divisor=100),
                                                                        secondary_cost=dict(amount=490, divisor=100))])

    def yaz(self):
        return [x for x in self.istekler if x[0] != "GET"]

    def _sayfa(self, liste, params):
        o, n = int((params or {}).get("offset", 0)), int((params or {}).get("limit", 100))
        return dict(count=len(liste), results=liste[o:o + n])

    def request(self, method, url, params=None, data=None, json=None, headers=None, timeout=None):
        assert url.startswith(EC.API), url
        p = url[len(EC.API):]
        self.istekler.append((method, p, params, data, json))
        self.kalan -= 1
        for rx, h in list(self.hata.items()):
            if re.search(rx, p) and method != "GET" and h[1] > 0:
                h[1] -= 1
                return Yanit(h[0], {"error": "sahte"}, self.kalan)
        js = self._yol(method, p, params, data, json)
        if js is None:
            return Yanit(404, {"error": "yok"}, self.kalan)
        return Yanit(201 if method == "POST" else 200, js, self.kalan)

    def post(self, url, files=None, data=None, headers=None, timeout=None):
        assert url.startswith(EC.API), f"token yenileme / dis adres beklenmiyor: {url}"
        p = url[len(EC.API):]
        self.istekler.append(("POST", p, None, data, "dosya"))
        self.kalan -= 1
        m = re.match(rf"^/shops/{SHOP}/listings/(\d+)/(images|videos)$", p)
        L = self.L[int(m.group(1))]
        if m.group(2) == "images":
            L["_ims"].append(dict(rank=int(data["rank"]), listing_image_id=800000 + len(L["_ims"]), full_width=3000, full_height=2250,
                                  alt_text=data.get("alt_text")))
            return Yanit(201, L["_ims"][-1], self.kalan)
        L["_vids"].append(dict(video_id=900001, video_state="active"))
        return Yanit(201, L["_vids"][-1], self.kalan)

    def _aktif(self, L, ne):
        if self.aktif_et == ne:
            L["state"] = "active"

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
                        "/images": lambda: dict(results=L["_ims"]), "/videos": lambda: dict(results=L["_vids"]),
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
                                  _inv=dict(products=[]), _ims=[], _vids=[], _per=[], _props={})
            return dict(listing_id=self.n)
        if m == "POST" and p == f"/shops/{S}/readiness-state-definitions":
            x = dict(readiness_state_id=950 + len(self.hazirlik), readiness_state=data["readiness_state"],
                     min_processing_time=data["min_processing_time"], max_processing_time=data["max_processing_time"])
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


def talimat(urun, cift):
    a, b = (x.capitalize() for x in cift.split("_"))
    alan = "the name for the left side and the name for the right side" if a == b else f"the name that goes under {a} and the name that goes under {b}"
    return (f"Enter {alan} (up to 11 letters each) and, if you like, a short message (up to {C.URUN[urun]['mesaj']} characters). "
            "We email a preview within 12 hours; nothing is made until you approve it.")


def jpeg(yol, w, h, tuz):
    yol.parent.mkdir(parents=True, exist_ok=True)
    yol.write_bytes(b"\xff\xd8\xff\xe0" + struct.pack(">H", 4) + b"JF" + b"\xff\xc0" + struct.pack(">H", 17) + b"\x08"
                    + struct.pack(">HH", h, w) + b"\x03" + b"\x00" * 9 + b"\xff\xd9" + tuz.encode())


def fixture(d):
    with open(d / "metin.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["sku", "urun", "cift", "baslik", "baslik_uzunluk", "etiketler(13, ;)", "kisisellestirme_talimati"])
        for u, U in C.URUN.items():
            for c in C.CIFTLER:
                t = f"{C.cift_ad(c)} {U['baslik_urun']}, Personalized Names Gift"
                w.writerow([f"{U['onek']}-{c}", u, c, t, len(t), ";".join(ORTAK), talimat(u, c)])
    (d / "cam.txt").write_text("Personalized zodiac couple glass award with your two names.\n\n" + EC.ARTWORK_NOTE_CAM["en"] + "\n", encoding="utf-8")
    (d / "std.txt").write_text("Personalized zodiac couple acrylic standee with your two names.\n\n" + EC.ARTWORK_NOTE_CAM["en"] + "\n", encoding="utf-8")
    satir = []
    for sku, pre in (("CAM-CANCER_LIBRA", "cam"), ("STD-CANCER_LIBRA", "std")):
        for s in (1, 2, 3):
            p = d / "galeri" / "CANCER_LIBRA" / f"{pre}_g{s}.jpg"
            jpeg(p, 3000, 2250, f"{sku}{s}")
            satir.append([sku, s, "gorsel", f"CANCER_LIBRA/{pre}_g{s}.jpg", C.sha256(p), f"{pre} view {s}"])
        v = d / "galeri" / "CANCER_LIBRA" / f"{pre}_video.mp4"
        v.write_bytes(b"\x00\x00\x00\x18ftypmp42" + sku.encode())
        satir.append([sku, 0, "video", f"CANCER_LIBRA/{pre}_video.mp4", C.sha256(v), ""])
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

        def fail(ad, ilan, parca):
            h = C.metin_kontrol(ilan)
            k(ad, any(parca in x for x in h), h)
        fail("A3 FAIL beyansiz aciklama", dict(pil, aciklama="Personalized glass award."), "beyan")
        fail("A4 FAIL eski 'AI tools' cumlesi (yeni not olsa da)", dict(pil, aciklama=pil["aciklama"] + "\n" + EC.AI_BEYAN["en"] + "."), "eski AI")
        fail("A5 FAIL 14 etiket", dict(pil, etiketler=ORTAK + ["tag seven"]), "etiket sayisi")
        fail("A6 FAIL 21 karakterli etiket", dict(pil, etiketler=ORTAK[:12] + ["x" * 21]), "20 karakteri")
        fail("A7 FAIL 141 karakter baslik", dict(pil, baslik=pil["baslik"] + "x" * (141 - len(pil["baslik"]))), "baslik 141")
        k("A7b PASS 140 karakter baslik", C.metin_kontrol(dict(pil, baslik=pil["baslik"] + "x" * (140 - len(pil["baslik"])))) == [])
        fail("A8 FAIL 'poster' baslikta", dict(pil, baslik=pil["baslik"] + " Poster"), "poster")
        fail("A9 FAIL camda 'crystal'", dict(pil, aciklama=pil["aciklama"] + " Crystal clear."), "crystal")
        fail("A10 FAIL standee'de 'wooden'", dict(I["STD-CANCER_LIBRA"], aciklama=I["STD-CANCER_LIBRA"]["aciklama"] + " wooden base"), "wooden")
        fail("A11 FAIL orta tire", dict(pil, baslik=pil["baslik"].replace(",", " –", 1)), "tire")
        fail("A12 FAIL cam talimatinda mesaj siniri 35", dict(pil, talimat=pil["talimat"].replace("32", "35")), "mesaj siniri")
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
        k("D1 profil-olustur: 6 POST (hazirlik, bolum, profil x 2), yalniz izinli uclar, profil US 9.9/4.9",
          len(y1) == 6 and all(re.search(r"/(readiness-state-definitions|sections|shipping-profiles)$", p) for p in y1)
          and R["cam"]["hedef"] == [("US", 9.9, 4.9)] and R["standee"]["hedef"] == [("US", 9.9, 4.9)], (y1, R))
        k("D2 profil-olustur ikinci kosu yeni kayit acmaz", len(y2) == 6 and R2["olaylar"] and all(" var " in x for x in R2["olaylar"]), R2)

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
        f.kur_kayitlar()
        n0 = len(f.istekler)
        Rk2 = C.kuru(istemci(C.SaltOkur, tok), SHOP, gi, kok / "kuru2")
        p0 = Rk2["ilanlar"][0]
        k("E4 kuru (karar + kayitlar tam): pilot PASS, gorselsiz ilan FAIL, Merkez karari yok, yazma yok",
          p0["sku"] == C.PILOT and p0["sonuc"] == "PASS" and Rk2["ilanlar"][5]["sonuc"] == "FAIL" and not Rk2["merkez_karari"]
          and not Rk2["olusturulacak"] and f.yaz() == [] and len(f.istekler) > n0, (p0["kapilar"], Rk2["merkez_karari"]))
        k("E5 kuru: pilot yuku (fiyat 89.9, SKU, 3 kutu, nitelik) ve istek tahmini = kod sayimi",
          p0["yuk"]["olustur"]["price"] == 89.9 and p0["yuk"]["envanter"]["products"][0]["sku"] == C.PILOT
          and [q["question_text"] for q in p0["yuk"]["kisisellestirme"]] == ["Name under Cancer", "Name under Libra", "Short message"]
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

        # --- F pilot yazim (onayli), istek sayimi, tam geri okuma
        f = SahteEtsy(); f.kur_kayitlar(); sahte_kur(f)
        os.environ[C.ONAY] = "pilot"
        outp = kok / "outp"
        C.main(argv(gi, outp, "--yaz", "pilot"))
        os.environ.pop(C.ONAY, None)
        D = json.load(open(outp / "DURUM.json"))
        Rp = json.load(open(outp / f"CAMSTD_TASLAK_{C.PILOT}.json"))
        lid = D["ilanlar"][C.PILOT]["listing_id"]
        yz = f.yaz()
        k("F1 pilot: tamam, draft, 11/11 geri okuma PASS, yalniz o taslaga yazim, PATCH/DELETE yok",
          D["tamam"] == [C.PILOT] and f.L[lid]["state"] == "draft" and all(Rp["kontrol"].values()) and len(Rp["kontrol"]) == 11
          and all(str(lid) in p or p == f"/shops/{SHOP}/listings" for _, p, *_ in yz) and not any(m_ in ("PATCH", "DELETE") for m_, *_ in yz),
          (Rp.get("kontrol"), yz[:3]))
        L = f.L[lid]
        k("F2 pilot govde: fiyat/SKU/stok, bolum+profil+hazirlik+ortak+iade, 3 gorsel sirali + alt metin, video, 3 kutu, nitelik",
          L["shop_section_id"] == f.bolum[0]["shop_section_id"] and L["production_partners"] == [dict(production_partner_id=5914869)]
          and L["_inv"]["products"][0]["sku"] == C.PILOT and L["_inv"]["products"][0]["offerings"][0]["price"] == dict(amount=8990, divisor=100)
          and [x["rank"] for x in L["_ims"]] == [1, 2, 3] and L["_ims"][0]["alt_text"] == "cam view 1" and len(L["_vids"]) == 1
          and len(L["_per"]) == 3 and L["_per"][2]["required"] is False and list(L["_props"]) == [500], L)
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
        hata_ver(lambda: C.yaz_ilan(api, SHOP, kok / "outh", pil, M, K, G, gi["gorsel_kok"], {}))
        k("H1 ayni baslikli taslak varsa onu kullanir, yeni ilan acmaz", not any(p == f"/shops/{SHOP}/listings" and m_ == "POST" for m_, p, *_ in f.istekler)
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
        f = SahteEtsy(); f.kur_kayitlar(); sahte_kur(f)
        api = istemci(C.Kilitli, tok); api.remaining = "9"
        m, _ = hata_ver(lambda: api.kota())
        k("J2 kota tabani 10: kalan 9 -> DUR", m and "kota" in m.lower(), m)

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
        k("K1 yarim ilan: ikinci kosu ayni taslakta devam (1 ilan, 3 gorsel), tamam",
          m and D1["ilanlar"][C.PILOT]["asama"] == "video" and n_ilan == 1 and n_g == 3 and D2["tamam"] == [C.PILOT]
          and len([1 for m_, p, *_ in f.yaz() if p == f"/shops/{SHOP}/listings"]) == 1
          and len([1 for m_, p, *_ in f.yaz() if p.endswith("/images")]) == 3, (m, D1, D2))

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
