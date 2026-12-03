#!/usr/bin/env python3
"""poster_olcum sahte Printify testi. AG KAPALI (socket + audit kancasi; alt surecte sitecustomize); gercek istek YOK: kolye_katalog.ac taklit.
Sahte yanit bicimi GERCEK kayittan: Drive ASTROLOVE/TEMP/KOLYE_42645966373_printify (9 Kas 2026 salt okuma kosusu):
  bp_778_pp_99_variants.json  {"id","title","variants":[{"id","title","options":{"size","color"},"placeholders":[{"position",
                               "decoration_method","width","height"}],"decoration_methods":[..]}]}  (is_available alani YOK)
  bp_778_pp_48_shipping_v1.json {"handling_time":{"value","unit"},"profiles":[{"variant_ids","first_item":{"cost","currency"},
                               "additional_items":{..},"countries":[..]}]}
  bp_778_pp_99_shipping_v2.json {"data":[{"type":"shipping_method","id","attributes":{"name":"standard"}}],"links":{..}}
  bp_778_pp_99_shipping_v2_standard.json {"data":[{"type","id","attributes":{"shippingType","country":{"code"},"variantId",
                               "shippingPlanId","handlingTime":{"from","to"},"shippingCost":{"firstItem":{"amount","currency"},
                               "additionalItems":{..}}}}]}
  pp_99.json                  {"id","title","location":{"address1","city","country","region","zip"},"blueprints":[..]}
Bilinen PASS: aday secimi + dislama (kelime sinirli), zorunlu 282, 16x24 (cm / in / birim iki sayida), en yakin 2:3, DE v1 profil (varyanta
gore), REST_OF_THE_WORLD, v2 DE + variantId, oran / olcek / dpi hesabi, dikey once, rapor ag acmaz, gercek main() alt sureci.
Bilinen FAIL: anahtar yok, 401, izin disi yol, GET disi yontem, aday > sinir, tahmin > sinir, zorunlu 282 yok, variants / shipping /
print_providers API hatasi gorunur (cikis 3, POSTER_YOK nedeni), bicim farkli gorunur, rapor satirsiz -> 1, anahtar ham / logda yok."""
import contextlib
import csv
import io
import json
import os
import re
import socket
import subprocess
import sys
import tempfile
import urllib.error
import urllib.parse
from pathlib import Path


def _ag_yok(*a, **k):
    raise AssertionError("gercek ag acilmaya calisildi")


socket.socket.connect = _ag_yok
socket.create_connection = _ag_yok
socket.getaddrinfo = _ag_yok


def _kanca(olay, arg):
    if olay in ("socket.connect", "socket.getaddrinfo", "socket.gethostbyname"):
        raise AssertionError("gercek ag acilmaya calisildi: " + olay)


sys.addaudithook(_kanca)

BURADA = Path(__file__).resolve().parent
sys.path.insert(0, str(BURADA))
import kolye_katalog as K  # noqa: E402
import poster_olcum as P  # noqa: E402

K.time.sleep = lambda s: None
P.time.sleep = lambda s: None
ANAHTAR = "PYKEY_sahte_poster_99zz"
SONUC = []


def kontrol(ad, kosul):
    SONUC.append((ad, bool(kosul)))
    print(("PASS " if kosul else "FAIL ") + ad, flush=True)


class Yanit:
    def __init__(self, kod, veri):
        self.status, self._b = kod, json.dumps(veri).encode()

    def read(self, *a):
        return self._b

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


BPS = [{"id": 100, "title": "Satin Posters (210gsm)"}, {"id": 282, "title": "Matte Vertical Posters"}, {"id": 1220, "title": "Fine Art Posters"},
       {"id": 900, "title": "Framed Vertical Poster"}, {"id": 901, "title": "Poster with Wooden Hanger"},
       {"id": 902, "title": "Ceramic Mug"}, {"id": 903, "title": "Giclée Art Print"}, {"id": 904, "title": "Canvas Print"}]


def ph(w, h, pos="front"):
    return [{"position": pos, "decoration_method": "digital-printing", "width": w, "height": h}]


def vr(i, size, w, h, pos="front"):
    return {"id": i, "title": f"{size} / Matte", "options": {"size": size, "paper": "Matte"}, "placeholders": ph(w, h, pos),
            "decoration_methods": ["digital-printing"]}


def varyantlar(bid, pid):
    if bid == 282 and pid == 1:
        return [vr(1, '12″ x 18″', 3600, 5400), vr(2, '16″ x 24″', 4800, 7200), vr(3, '24″ x 16″', 7200, 4800)]
    if bid == 282 and pid == 2:     # 16x24 yok; 2:3: 12x18 (alan 216, |216-384|=168) ve 20x30 (600, |600-384|=216) -> 12x18.
        # 18x24 (432, |432-384|=48) alana daha yakin ama 3:4; 11x14 2:3 degil
        return [vr(11, "12x18", 3675, 5475), vr(12, "20x30", 6000, 9000), vr(13, "11x14", 3300, 4200), vr(14, "18x24", 5400, 7200)]
    if bid == 1220:                 # birim her iki sayida: 40.6 cm x 61 cm = 15.98 x 24.02 in; front yok (ilk konum)
        return [vr(21, "40.6 cm x 61 cm", 4875, 7275, pos="back")]
    return [vr(31, "A4", 2480, 3508)]


def kargo(bid, pid):
    if bid == 282 and pid == 1:
        return {"handling_time": {"value": 3, "unit": "day"}, "profiles": [
            {"variant_ids": [1, 2, 3], "first_item": {"cost": 899, "currency": "USD"}, "additional_items": {"cost": 199, "currency": "USD"},
             "countries": ["AT", "DE", "FR"]},
            {"variant_ids": [1, 2, 3], "first_item": {"cost": 1999, "currency": "USD"}, "additional_items": {"cost": 499, "currency": "USD"},
             "countries": ["CA", "REST_OF_THE_WORLD"]},
            {"variant_ids": [99], "first_item": {"cost": 5, "currency": "USD"}, "additional_items": {"cost": 1, "currency": "USD"},
             "countries": ["DE"]}]}
    return {"handling_time": {"value": 2, "unit": "day"}, "profiles": [
        {"variant_ids": [11, 12, 13, 14, 21, 31], "first_item": {"cost": 1500, "currency": "EUR"},
         "additional_items": {"cost": 300, "currency": "EUR"}, "countries": ["REST_OF_THE_WORLD"]}]}


def v2_liste():
    return {"data": [{"type": "shipping_method", "id": "1", "attributes": {"name": "standard"}},
                     {"type": "shipping_method", "id": "2", "attributes": {"name": "express"}}], "links": {}}


def v2_yontem(yk, vid_ler):
    out = []
    for vid in vid_ler:
        for cc, amt in (("US", 589), ("DE", 1190 if yk == "standard" else 2590), ("DE", 1190 if yk == "standard" else 2590)):
            out.append({"type": f"variant_shipping_{yk}_{cc.lower()}", "id": str(vid), "attributes": {
                "shippingType": yk, "country": {"code": cc}, "variantId": vid, "shippingPlanId": "x",
                "handlingTime": {"from": 4, "to": 8} if cc == "DE" else {"from": 2, "to": 5},
                "shippingCost": {"firstItem": {"amount": amt + (vid == 99) * 7, "currency": "USD"},
                                 "additionalItems": {"amount": 249, "currency": "USD"}}}})
    return {"data": out}


class Sahte:
    def __init__(self, bps=None, kod_yol=None, yansit=False, saglayici=2):
        self.cagri, self.bps, self.kod_yol, self.yansit, self.saglayici = [], bps if bps is not None else BPS, kod_yol or {}, yansit, saglayici

    def __call__(self, req, timeout=None):
        url, y = req.full_url, req.get_method()
        self.cagri.append((y, url))
        u = urllib.parse.urlparse(url)
        assert u.netloc == "api.printify.com" and y == "GET", url
        yol = u.path
        for desen, kod in self.kod_yol.items():
            if re.search(desen, yol):
                raise urllib.error.HTTPError(url, kod, "x", {}, io.BytesIO(b'{"e":1}'))
        yan = {"yansima": req.headers.get("Authorization")} if self.yansit else {}
        if yol == "/v1/catalog/blueprints.json":
            return Yanit(200, self.bps)
        m = re.fullmatch(r"/v1/catalog/blueprints/(\d+)\.json", yol)
        if m:
            b = int(m.group(1))
            return Yanit(200, {"id": b, "title": next(x["title"] for x in self.bps if x["id"] == b), "brand": "B", "model": "M",
                               "description": "<p>Museum-grade 200 gsm matte paper, bright white</p>", **yan})
        if yol.endswith("/print_providers.json"):
            return Yanit(200, [{"id": i, "title": f"PP{i}"} for i in range(1, self.saglayici + 1)])
        m = re.fullmatch(r"/v1/catalog/blueprints/(\d+)/print_providers/(\d+)/variants\.json", yol)
        if m:
            return Yanit(200, {"id": int(m.group(2)), "title": "PP", "variants": varyantlar(int(m.group(1)), int(m.group(2)))})
        m = re.fullmatch(r"/v1/catalog/blueprints/(\d+)/print_providers/(\d+)/shipping\.json", yol)
        if m:
            return Yanit(200, kargo(int(m.group(1)), int(m.group(2))))
        m = re.fullmatch(r"/v2/catalog/blueprints/(\d+)/print_providers/(\d+)/shipping\.json", yol)
        if m:
            return Yanit(200, v2_liste())
        m = re.fullmatch(r"/v2/catalog/blueprints/(\d+)/print_providers/(\d+)/shipping/([a-z_]+)\.json", yol)
        if m:
            return Yanit(200, v2_yontem(m.group(3), [v["id"] for v in varyantlar(int(m.group(1)), int(m.group(2)))] + [99]))
        m = re.fullmatch(r"/v1/catalog/print_providers/(\d+)\.json", yol)
        if m:
            return Yanit(200, {"id": int(m.group(1)), "title": "X", "location": {"address1": "a", "country": "DE" if m.group(1) == "1" else "US",
                                                                                  "region": "", "city": "C", "zip": "1"}, "blueprints": []})
        raise AssertionError("beklenmeyen yol " + yol)


def sifirla(sahte):
    K.ISTEKLER.clear()
    K.GONDERIM[0] = 0
    K.SIRLAR.clear()
    K.ac = sahte


def kos(f, *a):
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        try:
            kod = f(*a)
        except SystemExit as e:
            kod = e.code
    return kod, out.getvalue()


def satirlar(p):
    return list(csv.DictReader(open(p, encoding="utf-8")))


def birim_testleri():
    beklenen = {'16″ x 24″': ((16, 24), "in"), '16" x 24" / Matte': ((16, 24), "in"), "16x24": ((16, 24), "yok"),
                '16 in. x 24 in.': ((16, 24), "in"), "16 x 24 inch": ((16, 24), "in"), "40cm x 60cm": ((15.75, 23.62), "cm"),
                "40 cm x 60 cm": ((15.75, 23.62), "cm"), "61cm x 41cm": ((24.02, 16.14), "cm"), "40x60 cm": ((15.75, 23.62), "cm"),
                "2 x 3 ft": ((24, 36), "ft"), "16’’ x 24’’": ((16, 24), "in"), "16-inch x 24-inch": ((16, 24), "in"), "40 cm x 60": ((15.75, 23.62), "cm"), '16" x 24': ((16, 24), "in"), "A2": (None, None), "One Size": (None, None), "406 mm x 610 mm": ((15.98, 24.02), "mm")}
    ok = True
    for metin, (wh, b) in beklenen.items():
        g, gb = P.boy_in(metin)
        if wh is None:
            ok &= g is None
        else:
            ok &= g is not None and all(abs(x - y) < 0.01 for x, y in zip(g, wh)) and gb == b
            if not (g is not None and all(abs(x - y) < 0.01 for x, y in zip(g, wh)) and gb == b):
                print("  boy:", metin, g, gb)
    kontrol("boy_in: birim her iki sayida / tek sayida / birimsiz / ft / mm / A2 yok", ok)
    kontrol("hedef16x24: 40.6x61 cm ve 41x61 cm evet; 40x60 cm hayir; 16x20 hayir",
            P.hedef16x24(P.boy_in("40.6 x 61 cm")[0]) and P.hedef16x24(P.boy_in("41 x 61 cm")[0]) and
            not P.hedef16x24(P.boy_in("40 x 60 cm")[0]) and not P.hedef16x24((16, 20)))
    a, d, pd = P.adaylar([{"id": i, "title": t} for i, t in enumerate(
        ["Matte Print", "Archival Matte Photo Print", "Unframed Art Paper", "Cardstock Poster", "Metallic Paper Posters",
         "Poster Showcase Set", "Textile Poster", "Fine Art Notebook", "Framed Poster", "Canvas Print", "Poster Frame Kit", "Ceramic Mug",
         "Print Pillow"], 1)])
    kontrol("adaylar: mat baslik alinir, card/metal/case/tile yanlis dislanmaz, notebook alinmaz, cerceve / tuval dislanir",
            sorted(a) == [1, 2, 3, 4, 5, 6, 7] and sorted(d) == [9, 11] and 8 not in a and 12 not in a and 10 not in a and 13 in pd)


def main():  # noqa: C901
    birim_testleri()
    os.environ["PRINTIFY_API_KEY"] = ANAHTAR
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        # PASS: oku + rapor
        s = Sahte(yansit=True)
        sifirla(s)
        kod, log = kos(P.oku, td / "c" / "ham")
        kontrol("oku cikis 0", kod == 0)
        ad = json.loads((td / "c" / "ham" / "_adaylar.json").read_text())
        kontrol("aday 100, 282 (zorunlu), 1220, 903; dislanan 900, 901; Canvas Print print_disi; mug yok",
                sorted(ad["aday"]) == ["100", "1220", "282", "903"] and sorted(ad["dislanan"]) == ["900", "901"] and ad["aday"]["282"].get("zorunlu")
                and sorted(ad["print_disi"]) == ["904"])
        kontrol("yalniz GET", all(y == "GET" for y, _ in s.cagri))
        kontrol("pp bilgisi tekil okunur", sum(1 for _, u in s.cagri if re.search(r"/catalog/print_providers/\d+\.json", u)) == 2)
        ilk_variants = next(u for _, u in s.cagri if "variants" in u)
        kontrol("282 ciftleri once okunur (id 100 daha kucuk olsa da)", "/blueprints/282/" in ilk_variants)
        v2 = [u for _, u in s.cagri if "/v2/" in u]
        kontrol("v2: 282 ciftleri + AB saglayici (pp1 DE) okunur; US pp2 1220/903 icin okunmaz",
                any("/282/print_providers/2/shipping.json" in u for u in v2) and any("/1220/print_providers/1/shipping.json" in u for u in v2)
                and not any("/1220/print_providers/2/" in u for u in v2) and not any("/903/print_providers/2/" in u for u in v2)
                and not any("/100/print_providers/2/" in u for u in v2))
        ham_metin = "".join(p.read_text() for p in (td / "c" / "ham").glob("*.json"))
        kontrol("anahtar ham dosyada yok (yansima maskeli)", ANAHTAR not in ham_metin and "***" in ham_metin)
        kontrol("anahtar logda yok", ANAHTAR not in log)
        kod, log2 = kos(P.rapor, td / "c")
        kontrol("rapor cikis 0 (hata yok)", kod == 0)
        rows = satirlar(td / "c" / "POSTER_OLCUM.csv")
        r1 = [r for r in rows if r["blueprint_id"] == "282" and r["saglayici_id"] == "1"]
        kontrol("282/1: yalniz 16x24 varyantlari, dikey once (2, sonra yatay 3)", [r["varyant_id"] for r in r1] == ["2", "3"])
        d = r1[0]
        kontrol("282/1 v2: ph 4800x7200, oran fark +0.00, olcek 1/1, dpi 300, tasma 0", d["ph_w"] == "4800" and d["ph_h"] == "7200" and
                d["oran_fark_yuzde"] == "+0.00" and d["olcek_kisa"] == "1.0000" and d["olcek_uzun"] == "1.0000" and
                d["dpi_hesap"] == "300.0x300.0" and d["tasma_px_300_hesap"] == "0x0" and d["ph_dikey_ref_ile"] == "evet")
        kontrol("282/1 v2: DE v1 profil varyanta gore (8.99/1.99 USD; 0.05 profili degil)", d["de_ilk"] == "8.99" and d["de_ek"] == "1.99" and
                d["de_para"] == "USD" and d["de_not"] == "")
        kontrol("282/1 v2: v2 DE + variantId (standard 11.9, express 25.9; 99 varyanti karismaz; handlingTime 4-8)",
                "standard: 11.9/2.49 USD handlingTime 4-8 gun" in d["de_v2"] and "express: 25.9/2.49 USD handlingTime 4-8 gun" in d["de_v2"]
                and "11.97" not in d["de_v2"])
        kontrol("282/1 v2: konum DE, baski yontemi, secenekler (paper)", d["konum"].startswith("DE") and d["baski_yontemi"] == "digital-printing"
                and '"paper": "Matte"' in d["secenekler"])
        y = r1[1]
        kontrol("yatay varyant: yon yatay, ph dikey degil isareti", y["yon"] == "yatay" and y["ph_dikey_ref_ile"].startswith("hayir"))
        r2 = [r for r in rows if r["blueprint_id"] == "282" and r["saglayici_id"] == "2"]
        kontrol("282/2: 16x24 yok -> en yakin 2:3 = 12x18 (18x24 alani daha yakin ama 3:4)", [r["varyant_id"] for r in r2] == ["11"] and
                r2[0]["secim"] == "en yakin 2:3")
        kontrol("282/2: ROW kargo notu, 15 EUR", r2[0]["de_not"] == "REST_OF_THE_WORLD" and r2[0]["de_ilk"] == "15" and r2[0]["de_para"] == "EUR")
        kontrol("282/2: tasma hesabi 3675-3600=75, 5475-5400=75", r2[0]["tasma_px_300_hesap"] == "75x75")
        r3 = [r for r in rows if r["blueprint_id"] == "1220"]
        kontrol("1220: '40.6 cm x 61 cm' 16x24 secilir (birim cm), front yok isaretlenir", len(r3) == 2 and
                all(r["secim"] == "16x24" and r["birim"] == "cm" and r["konum_ph"].startswith("front yok") for r in r3))
        kontrol("1220: oran fark (4875/7275)/(2/3)-1 = +0.52", r3[0]["oran_fark_yuzde"] == "+0.52")
        kontrol("1220/2 (US): v2 okunmadi", next(r for r in r3 if r["saglayici_id"] == "2")["de_v2"] == "v2 okunmadi")
        yok = satirlar(td / "c" / "POSTER_YOK.csv")
        kontrol("903: A4 -> POSTER_YOK (iki saglayici, neden boy yok)",
                sorted((r["blueprint_id"], r["saglayici_id"], r["neden"]) for r in yok if r["blueprint_id"] == "903") ==
                [("903", "1", "16x24 ve 2:3 boy yok"), ("903", "2", "16x24 ve 2:3 boy yok")])
        kontrol("kagit ipucu matte + 200 gsm", "matte" in d["kagit_ipucu"] and "200 gsm" in d["kagit_ipucu"])
        md = (td / "c" / "POSTER_OLCUM.md").read_text()
        kontrol("MD tablo + API HATASI 0", "| 282 |" in md and "API HATASI / YARIM OKUMA: 0" in md)

        # FAIL: API hatalari gorunur (variants 500, shipping 404, 1220 print_providers 404)
        sifirla(Sahte(kod_yol={r"/282/print_providers/2/variants\.json$": 404, r"/v1/catalog/blueprints/282/print_providers/1/shipping\.json$": 404,
                               r"/1220/print_providers\.json$": 404}))
        kod, _ = kos(P.oku, td / "e2" / "ham")
        kod, _ = kos(P.rapor, td / "e2")
        rows = satirlar(td / "e2" / "POSTER_OLCUM.csv")
        yok = satirlar(td / "e2" / "POSTER_YOK.csv")
        kontrol("API hatasi: rapor cikis 3", kod == 3)
        kontrol("variants 404 -> POSTER_YOK 'variants API hata 404'",
                any(r["blueprint_id"] == "282" and r["saglayici_id"] == "2" and r["neden"] == "variants API hata 404" for r in yok))
        kontrol("shipping 404 -> de_not 'API hata 404' (profil yok degil)",
                all(r["de_not"] == "API hata 404" for r in rows if r["blueprint_id"] == "282" and r["saglayici_id"] == "1"))
        kontrol("print_providers 404 -> 1220 POSTER_YOK'ta gorunur", any(r["blueprint_id"] == "1220" and "print_providers API hata 404" in r["neden"]
                                                                       for r in yok))
        kontrol("MD API HATASI 3", "API HATASI / YARIM OKUMA: 3" in (td / "e2" / "POSTER_OLCUM.md").read_text())
        # FAIL: bicim farkli gorunur
        hm = td / "c" / "ham"
        (hm / "bp_903_pp_1_variants.json").write_text(json.dumps({"items": []}))
        (hm / "bp_282_pp_2_shipping_v1.json").write_text(json.dumps({"shipping": []}))
        kod, _ = kos(P.rapor, td / "c")
        kontrol("bicim farkli: variants -> POSTER_YOK nedeni, shipping -> de_not, cikis 3, MD hata 2 (ikisi de sayilir)", kod == 3 and
                "API HATASI / YARIM OKUMA: 2 " in (td / "c" / "POSTER_OLCUM.md").read_text() and
                any(r["neden"] == "variants bicim farkli (variants listesi yok)" for r in satirlar(td / "c" / "POSTER_YOK.csv")) and
                any(r["de_not"] == "bicim farkli (profiles yok)" for r in satirlar(td / "c" / "POSTER_OLCUM.csv")))
        # FAIL: yarim kosu (variants dosyasi yok)
        (hm / "bp_903_pp_1_variants.json").unlink()
        kos(P.rapor, td / "c")
        kontrol("yarim kosu: 'variants okunmadi (kosu yarida)'", any(r["neden"] == "variants okunmadi (kosu yarida)"
                                                                     for r in satirlar(td / "c" / "POSTER_YOK.csv")))
        # v2: string variantId, ROW yedegi, sayfalama isareti, v2 500 sayilir
        hm = td / "c" / "ham"
        (hm / "bp_903_pp_1_variants.json").write_text(json.dumps({"variants": varyantlar(903, 1)}))
        (hm / "bp_282_pp_2_shipping_v1.json").write_text(json.dumps(kargo(282, 2)))
        kod, _ = kos(P.rapor, td / "c")
        kontrol("onarilan ham -> rapor cikis 0 (bicim farkli shipping v1 sayiliyordu)", kod == 0)
        st = json.loads((hm / "bp_282_pp_1_shipping_v2_standard.json").read_text())
        for x in st["data"]:
            x["attributes"]["variantId"] = str(x["attributes"]["variantId"])
        (hm / "bp_282_pp_1_shipping_v2_standard.json").write_text(json.dumps(st))
        ex = {"data": [{"attributes": {"country": {"code": "REST_OF_THE_WORLD"}, "variantId": 2, "handlingTime": {"from": 9, "to": 15},
                                       "shippingCost": {"firstItem": {"amount": 3000, "currency": "USD"}, "additionalItems": {"amount": 500, "currency": "USD"}}}}]}
        (hm / "bp_282_pp_1_shipping_v2_express.json").write_text(json.dumps(ex))
        kod, _ = kos(P.rapor, td / "c")
        d2 = next(r for r in satirlar(td / "c" / "POSTER_OLCUM.csv") if r["varyant_id"] == "2")
        kontrol("v2: string variantId eslesir; DE yoksa REST_OF_THE_WORLD yedegi", "standard: 11.9/2.49 USD handlingTime 4-8 gun" in d2["de_v2"]
                and "express: REST_OF_THE_WORLD 30/5 USD handlingTime 9-15 gun" in d2["de_v2"] and kod == 0)
        ex["links"] = {"next": "https://api.printify.com/x?page=2"}
        (hm / "bp_282_pp_1_shipping_v2_express.json").write_text(json.dumps(ex))
        kod, _ = kos(P.rapor, td / "c")
        d2 = next(r for r in satirlar(td / "c" / "POSTER_OLCUM.csv") if r["varyant_id"] == "2")
        kontrol("v2 sayfali yanit isaretlenir ve hata sayilir", "SAYFALI" in d2["de_v2"] and kod == 3)
        sifirla(Sahte(kod_yol={r"/v2/catalog/blueprints/282/print_providers/1/shipping\.json$": 500}))
        kos(P.oku, td / "v5" / "ham")
        kod, _ = kos(P.rapor, td / "v5")
        kontrol("v2 500 -> de_v2 'v2 API hata 500', cikis 3, MD hata 2 (v2 x iki 16x24 varyanti)",
                kod == 3 and any(r["de_v2"] == "v2 API hata 500" for r in satirlar(td / "v5" / "POSTER_OLCUM.csv"))
                and "API HATASI / YARIM OKUMA: 2" in (td / "v5" / "POSTER_OLCUM.md").read_text())
        # FAIL: zorunlu 282 yok
        sifirla(Sahte(bps=[b for b in BPS if b["id"] != 282]))
        kod, _ = kos(P.oku, td / "z2" / "ham")
        kontrol("282 katalogda yok -> DUR, yalniz liste istegi", isinstance(kod, str) and "282" in kod and len(K.ac.cagri) == 1)
        # FAIL: anahtar yok
        os.environ["PRINTIFY_API_KEY"] = ""
        sifirla(Sahte())
        kod, _ = kos(P.oku, td / "d" / "ham")
        kontrol("anahtar yok -> DUR", isinstance(kod, str) and "anahtari yok" in kod)
        os.environ["PRINTIFY_API_KEY"] = ANAHTAR
        # FAIL: 401
        sifirla(Sahte(kod_yol={r"/blueprints\.json$": 401}))
        kod, _ = kos(P.oku, td / "e" / "ham")
        kontrol("401 -> DUR", isinstance(kod, str) and "401" in kod)
        # FAIL: izin disi yol ve GET disi
        sifirla(Sahte())
        kod, _ = kos(K.istek, "GET", "/v1/shops/1/products.json", ANAHTAR)
        kontrol("izin disi yol -> DUR", isinstance(kod, str) and "izinsiz" in kod)
        kod, _ = kos(K.istek, "POST", "/v1/catalog/blueprints.json", ANAHTAR)
        kontrol("GET disi -> DUR", isinstance(kod, str) and "GET disi" in kod)
        kontrol("izin disi / GET disi istek atilmadi", K.ac.cagri == [])
        # FAIL: aday > sinir
        cok = [{"id": 282, "title": "Matte Vertical Posters"}] + [{"id": 5000 + i, "title": f"Poster {i}"} for i in range(P.AZAMI_ADAY)]
        sifirla(Sahte(bps=cok))
        kod, _ = kos(P.oku, td / "f" / "ham")
        kontrol("aday > sinir -> DUR, yalniz liste istegi", isinstance(kod, str) and "aday" in kod and len(K.ac.cagri) == 1)
        # FAIL: tahmin > sinir
        sifirla(Sahte(saglayici=150))
        kod, _ = kos(P.oku, td / "g" / "ham")
        kontrol("tahmin > sinir -> DUR, varyant istegi yok", isinstance(kod, str) and "tahmin" in kod and
                not any("variants" in u for _, u in K.ac.cagri))
        # FAIL: rapor satirsiz -> 1
        (td / "h" / "ham").mkdir(parents=True)
        (td / "h" / "ham" / "_adaylar.json").write_text(json.dumps({"aday": {}, "dislanan": {}}))
        kod, _ = kos(P.rapor, td / "h")
        kontrol("rapor satirsiz -> 1", kod == 1)
        # gercek main() alt sureci; alt surecte de ag kapali (sitecustomize, PYTHONPATH)
        ag = td / "ag"
        ag.mkdir()
        (ag / "sitecustomize.py").write_text(
            "import socket, sys\n"
            "def _y(*a, **k):\n    raise AssertionError('gercek ag acilmaya calisildi')\n"
            "socket.socket.connect = _y\nsocket.create_connection = _y\nsocket.getaddrinfo = _y\n"
            "def _k(o, a):\n    if o in ('socket.connect', 'socket.getaddrinfo', 'socket.gethostbyname'):\n        raise AssertionError(o)\n"
            "sys.addaudithook(_k)\nprint('AG_KAPALI', file=sys.stderr)\n")
        env = {k: v for k, v in os.environ.items() if k != "PRINTIFY_API_KEY"}
        env["PYTHONPATH"] = str(ag)
        r = subprocess.run([sys.executable, str(BURADA / "poster_olcum.py")], capture_output=True, text=True, timeout=60, env=env)
        kontrol("main argumansiz -> cikis != 0 + kullanim (alt surec ag kapali)", r.returncode != 0 and "Kullanim" in r.stderr and "AG_KAPALI" in r.stderr)
        r = subprocess.run([sys.executable, str(BURADA / "poster_olcum.py"), "oku", str(td / "z" / "ham")], capture_output=True, text=True,
                           timeout=60, env=env)
        kontrol("main oku anahtarsiz alt surec -> DUR, istek yok", r.returncode != 0 and "anahtari yok" in r.stderr)
        r = subprocess.run([sys.executable, str(BURADA / "poster_olcum.py"), "rapor", str(td / "e2")], capture_output=True, text=True, timeout=60,
                           env=env)
        kontrol("main rapor alt sureci cikis 3 (API hata) ve OZET (ag kullanmaz)", r.returncode == 3 and "OZET poster" in r.stdout)
    hata = [a for a, ok in SONUC if not ok]
    print(f"SONUC {len(SONUC) - len(hata)}/{len(SONUC)} PASS" + (f" | FAIL: {hata}" if hata else ""))
    return 1 if hata else 0


if __name__ == "__main__":
    sys.exit(main())
