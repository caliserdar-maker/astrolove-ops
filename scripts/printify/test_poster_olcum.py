#!/usr/bin/env python3
"""poster_olcum sahte Printify testi. AG KAPALI (socket + audit kancasi); gercek istek YOK: kolye_katalog.ac taklit.
Bilinen PASS: aday secimi + dislama, 16x24 secimi (dikey / yatay metin), 16x24 yoksa en yakin 2:3, cm boy, DE profil (varyanta gore),
REST_OF_THE_WORLD, oran / olcek / dpi hesabi, rapor ag acmaz, gercek main() alt sureci (oku + rapor).
Bilinen FAIL: anahtar yok, 401, izin disi yol, GET disi yontem, aday > sinir, tahmin > sinir, boy bulunamayan cift POSTER_YOK'a,
anahtar ham dosyada / logda yok, rapor satirsiz -> cikis 1."""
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


BPS = [{"id": 282, "title": "Matte Vertical Posters"}, {"id": 1220, "title": "Fine Art Posters"},
       {"id": 900, "title": "Framed Vertical Poster"}, {"id": 901, "title": "Poster with Wooden Hanger"},
       {"id": 902, "title": "Ceramic Mug"}, {"id": 903, "title": "Giclée Art Print"}]


def varyantlar(bid, pid):
    if bid == 282 and pid == 1:
        return [{"id": 1, "title": '12" x 18"', "options": {"size": '12" x 18"'}, "placeholders": [{"position": "front", "width": 3600, "height": 5400}]},
                {"id": 2, "title": '16″ x 24″ / Matte', "options": {"size": '16″ x 24″'}, "is_available": True,
                 "placeholders": [{"position": "front", "width": 4800, "height": 7200}]},
                {"id": 3, "title": '24" x 16"', "options": {"size": '24" x 16"'}, "placeholders": [{"position": "front", "width": 7200, "height": 4800}]}]
    if bid == 282 and pid == 2:     # 16x24 yok, 2:3: 12x18 ve 20x30 -> 20x30 (600) ile 12x18 (216): |600-384|=216 = |216-384|=168 -> 12x18
        return [{"id": 11, "title": "12x18 in", "options": {"size": "12x18"}, "placeholders": [{"position": "front", "width": 3675, "height": 5475}]},
                {"id": 12, "title": "20x30 in", "options": {"size": "20x30"}, "placeholders": [{"position": "front", "width": 6000, "height": 9000}]},
                {"id": 13, "title": "11x14 in", "options": {"size": "11x14"}, "placeholders": [{"position": "front", "width": 3300, "height": 4200}]},
                {"id": 14, "title": "18x24 in", "options": {"size": "18x24"}, "placeholders": [{"position": "front", "width": 5400, "height": 7200}]}]
    if bid == 1220:                 # cm boy: 40.64 x 60.96 cm = 16 x 24 in
        return [{"id": 21, "title": "40.64x60.96 cm", "options": {"size": "40.64 x 60.96 cm"},
                 "placeholders": [{"position": "front", "width": 4875, "height": 7275, "decoration_method": "print"}]}]
    return [{"id": 31, "title": "A4", "options": {"size": "A4"}, "placeholders": [{"position": "front", "width": 2480, "height": 3508}]}]


def kargo(bid, pid):
    if bid == 282 and pid == 1:
        return {"handling_time": {"value": 3, "unit": "day"}, "profiles": [
            {"variant_ids": [1, 2, 3], "first_item": {"cost": 899, "currency": "USD"}, "additional_items": {"cost": 199, "currency": "USD"},
             "countries": ["DE", "FR"]},
            {"variant_ids": [1, 2, 3], "first_item": {"cost": 1999, "currency": "USD"}, "additional_items": {"cost": 499, "currency": "USD"},
             "countries": ["REST_OF_THE_WORLD"]},
            {"variant_ids": [99], "first_item": {"cost": 5, "currency": "USD"}, "additional_items": {"cost": 1, "currency": "USD"},
             "countries": ["DE"]}]}
    return {"handling_time": {"value": 2, "unit": "day"}, "profiles": [
        {"variant_ids": [11, 12, 13, 21, 31], "first_item": {"cost": 1500, "currency": "EUR"}, "additional_items": {"cost": 300, "currency": "EUR"},
         "countries": ["REST_OF_THE_WORLD"]}]}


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
            return Yanit(200, {"variants": varyantlar(int(m.group(1)), int(m.group(2)))})
        m = re.fullmatch(r"/v1/catalog/blueprints/(\d+)/print_providers/(\d+)/shipping\.json", yol)
        if m:
            return Yanit(200, kargo(int(m.group(1)), int(m.group(2))))
        m = re.fullmatch(r"/v1/catalog/print_providers/(\d+)\.json", yol)
        if m:
            return Yanit(200, {"id": int(m.group(1)), "title": "X", "location": {"country": "DE" if m.group(1) == "1" else "US", "city": "C"}})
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


def main():
    os.environ["PRINTIFY_API_KEY"] = ANAHTAR
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        # PASS: oku + rapor
        s = Sahte(yansit=True)
        sifirla(s)
        kod, log = kos(P.oku, td / "c" / "ham")
        kontrol("oku cikis 0", kod == 0)
        ad = json.loads((td / "c" / "ham" / "_adaylar.json").read_text())
        kontrol("aday 282, 1220, 903; dislanan 900, 901; mug yok", sorted(ad["aday"]) == ["1220", "282", "903"] and sorted(ad["dislanan"]) == ["900", "901"])
        kontrol("yalniz GET", all(y == "GET" for y, _ in s.cagri))
        kontrol("pp bilgisi tekil okunur", sum(1 for _, u in s.cagri if re.search(r"/catalog/print_providers/\d+\.json", u)) == 2)
        ham_metin = "".join(p.read_text() for p in (td / "c" / "ham").glob("*.json"))
        kontrol("anahtar ham dosyada yok (yansima maskeli)", ANAHTAR not in ham_metin and "***" in ham_metin)
        kontrol("anahtar logda yok", ANAHTAR not in log)
        kod, log2 = kos(P.rapor, td / "c")
        kontrol("rapor cikis 0", kod == 0)
        rows = list(csv.DictReader(open(td / "c" / "POSTER_OLCUM.csv", encoding="utf-8")))
        r1 = [r for r in rows if r["blueprint_id"] == "282" and r["saglayici_id"] == "1"]
        kontrol("282/1: yalniz 16x24 varyanti (dikey 2 ve yatay 3)", sorted(r["varyant_id"] for r in r1) == ["2", "3"])
        d = next(r for r in r1 if r["varyant_id"] == "2")
        kontrol("282/1 v2: ph 4800x7200, oran fark +0.00, olcek 1, dpi 300", d["ph_w"] == "4800" and d["ph_h"] == "7200" and
                d["oran_fark_yuzde"] == "+0.00" and d["olcek_w"] == "1.0000" and d["dpi_hesap"] == "300.0x300.0" and d["tasma_px_300_hesap"] == "0x0")
        kontrol("282/1 v2: DE profil varyanta gore (8.99/1.99 USD, 0.05 profili degil)", d["de_ilk"] == "8.99" and d["de_ek"] == "1.99" and
                d["de_para"] == "USD" and d["de_not"] == "")
        kontrol("282/1 v2: konum DE", d["konum"].startswith("DE"))
        y = next(r for r in r1 if r["varyant_id"] == "3")
        kontrol("yatay ph isaretlenir", y["oran_fark_yuzde"] == "yatay ph" and y["yon_uyumu"] == "evet")
        r2 = [r for r in rows if r["blueprint_id"] == "282" and r["saglayici_id"] == "2"]
        kontrol("282/2: 16x24 yok -> en yakin 2:3 = 12x18 (18x24 alani daha yakin ama 3:4)", [r["varyant_id"] for r in r2] == ["11"] and r2[0]["secim"] == "en yakin 2:3")
        kontrol("282/2: ROW kargo notu", r2[0]["de_not"] == "REST_OF_THE_WORLD" and r2[0]["de_ilk"] == "15")
        kontrol("282/2: tasma hesabi 3675-3600=75", r2[0]["tasma_px_300_hesap"] == "75x75")
        r3 = [r for r in rows if r["blueprint_id"] == "1220"]
        kontrol("1220: cm boy 16x24 olarak secilir, ek ph alani yazilir", len(r3) == 2 and all(r["secim"] == "16x24" and r["ph_ek_alan"] == "decoration_method" for r in r3))
        kontrol("1220: oran fark +0.48 (4875/7275)", r3[0]["oran_fark_yuzde"] == f"{100 * ((4875 / 7275) / (2 / 3) - 1):+.2f}")
        yok = list(csv.DictReader(open(td / "c" / "POSTER_YOK.csv", encoding="utf-8")))
        kontrol("903: A4 -> POSTER_YOK (iki saglayici)", sorted((r["blueprint_id"], r["saglayici_id"]) for r in yok) == [("903", "1"), ("903", "2")])
        kontrol("kagit ipucu matte + 200 gsm", "matte" in d["kagit_ipucu"] and "200 gsm" in d["kagit_ipucu"])
        kontrol("MD tablo var", "| 282 |" in (td / "c" / "POSTER_OLCUM.md").read_text())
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
        cok = [{"id": 5000 + i, "title": f"Poster {i}"} for i in range(P.AZAMI_ADAY + 1)]
        sifirla(Sahte(bps=cok))
        kod, _ = kos(P.oku, td / "f" / "ham")
        kontrol("aday > sinir -> DUR, yalniz liste istegi", isinstance(kod, str) and "aday" in kod and len(K.ac.cagri) == 1)
        # FAIL: tahmin > sinir
        sifirla(Sahte(saglayici=250))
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
        r = subprocess.run([sys.executable, str(BURADA / "poster_olcum.py"), "rapor", str(td / "c")], capture_output=True, text=True, timeout=60,
                           env=env)
        kontrol("main rapor alt sureci cikis 0 (ag kullanmaz)", r.returncode == 0 and "OZET poster" in r.stdout)
    hata = [a for a, ok in SONUC if not ok]
    print(f"SONUC {len(SONUC) - len(hata)}/{len(SONUC)} PASS" + (f" | FAIL: {hata}" if hata else ""))
    return 1 if hata else 0


if __name__ == "__main__":
    sys.exit(main())
