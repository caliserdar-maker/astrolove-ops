#!/usr/bin/env python3
"""pm_boy_tara sahte test (ag yok): boy ayristirma, yalniz GET + izin listesi, cikti dosyalari, anahtar ciktida yok."""
import io
import json
import os
import sys
import tempfile
from pathlib import Path
from urllib.parse import urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pm_boy_tara as T  # noqa: E402

K = T.K
HATA = []


def k(ad, kosul):
    print(("OK  " if kosul else "HATA") + " " + ad)
    if not kosul:
        HATA.append(ad)


for t, beklenen in [('5″ x 7″ / Matte', "5x7"), ('7" x 5"', "5x7"), ("24x30 / Glossy", "24x30"), ('30″ x 24″', "24x30"),
                    ('11.7" x 16.5" (Vertical) / Matte', "A3"), ("A4 / Matte", "A4"), ("13 x 18 cm", "5x7"), ('16″ x 20″', "16x20"),
                    ("One size", ""), ('9" x 11"', "diger 9x11")]:
    k(f"boy({t!r}) = {beklenen!r}", T.boy(t) == beklenen)


class Y(io.BytesIO):
    def __init__(self, j):
        super().__init__(json.dumps(j).encode())
        self.status = 200

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


AG = []


def sahte(req, timeout=60):
    AG.append((req.get_method(), req.full_url))
    y = urlparse(req.full_url).path
    if y == "/v1/catalog/blueprints.json":
        return Y([{"id": 282, "title": "Matte Vertical Posters"}, {"id": 1033, "title": "Photopaper Posters"},
                  {"id": 5, "title": "Unisex Tee"}, {"id": 900, "title": "Framed Poster"}, {"id": 901, "title": "Fine Art Prints"}])
    if y.startswith("/v1/catalog/print_providers/"):
        return Y({"title": "Sahte", "location": {"country": "US", "city": "X"}, "blueprints": [{"id": 901}, {"id": 5}]})
    if y.endswith("/print_providers.json"):
        return Y([{"id": 7, "title": "P7"}])
    if y.endswith("/variants.json"):
        return Y({"variants": [{"id": 1, "title": '5″ x 7″'}, {"id": 2, "title": '24" x 30"'}, {"id": 3, "title": '8″ x 10″'}]})
    if y.endswith("/shipping.json"):
        return Y({"profiles": [{"variant_ids": [1, 2], "first_item": {"cost": 499, "currency": "USD"}, "countries": ["US", "CA"]}]})
    raise AssertionError(y)


K.ac = sahte
K.BEKLE = 0
K.time.sleep = lambda s: None
os.environ["PRINTIFY_API_KEY"] = "SAHTEANAHTAR777"
d = tempfile.mkdtemp()
sys.argv = ["x", d]
T.main()
k("yalniz GET", all(m == "GET" for m, _ in AG))
k("her yol izinli", all(any(__import__("re").fullmatch(p, urlparse(u).path) for p in K.PY_IZIN) for _, u in AG))
k("tisort ve cerceveli taranmadi", not any("/blueprints/5/" in u or "/blueprints/900/" in u for _, u in AG))
k("413/226 poster benzeri blueprint eklendi (901)", any("/blueprints/901/" in u for _, u in AG))
h = list(__import__("csv").reader(open(Path(d) / "HEDEF_5x7_24x30.csv", encoding="utf-8")))
k("hedef satirlari (3 bp x 2 boy)", len(h) - 1 == 6 and all(r[9] == "True" for r in h[1:]))
hepsi = "".join(p.read_text(encoding="utf-8") for p in Path(d).iterdir())
k("anahtar ciktida yok", "SAHTEANAHTAR777" not in hepsi)
try:
    K.istek("POST", "/v1/shops/1/products.json", "x")
    k("POST DUR", False)
except SystemExit:
    k("POST DUR", True)
print("SONUC", "HATA " + str(HATA) if HATA else "TAMAM")
sys.exit(1 if HATA else 0)
