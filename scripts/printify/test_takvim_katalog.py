#!/usr/bin/env python3
"""takvim_katalog testi: sahte Printify, dis ag kapali."""
import io
import json
import os
import socket
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import takvim_katalog as t  # noqa: E402


def _yok(*a, **k):
    raise AssertionError("TEST: gercek ag cagrisi")


socket.socket.connect = _yok
socket.create_connection = _yok
kk = t.kk
kk.BEKLE = 0
kk.time.sleep = lambda s: None
B = "/v1/catalog/blueprints"
Y = {f"{B}.json": [{"id": 5, "title": "Wall Calendars (2027)"}, {"id": 6, "title": "Poster"}],
     f"{B}/5.json": {"id": 5, "title": "Wall Calendars (2027)", "description": "<p>14 pages</p>"},
     f"{B}/5/print_providers.json": [{"id": 9, "title": "Basici"}],
     f"{B}/5/print_providers/9/variants.json": {"variants": [{"title": "11x8", "is_available": True, "placeholders": [
         {"position": "front_cover", "width": 10, "height": 8}, {"position": "january", "width": 10, "height": 8}]}]},
     f"{B}/5/print_providers/9/shipping.json": {"handling_time": {"value": 3, "unit": "day"}, "profiles": [
         {"countries": ["US"], "first_item": {"cost": 599}, "additional_items": {"cost": 100}}]},
     "/v2/catalog/blueprints/5/print_providers/9/shipping.json": {"data": []},
     "/v1/catalog/print_providers/9.json": {"location": {"country": "US"}}}
GELEN = []


class R(io.BytesIO):
    status = 200


def sahte(req, timeout=0):
    assert req.get_method() == "GET"
    yol = req.full_url.replace(kk.API, "").split("?")[0]
    GELEN.append(yol)
    return R(json.dumps(Y[yol]).encode())


kk.ac = sahte
os.environ["PRINTIFY_API_KEY"] = "SAHTEANAHTAR"
with tempfile.TemporaryDirectory() as d:
    assert kk.oku(Path(d) / "ham") == 0
    assert t.rapor(d) == 0
    m = (Path(d) / "TAKVIM_KATALOG.md").read_text()
    assert "january=10x8" in m and "599" in m and "14 pages" in m and "SAHTEANAHTAR" not in m
    assert not any("/6" in y for y in GELEN), "poster aday olmamali"
for y, u in (("POST", f"{B}.json"), ("GET", "/v1/shops.json"), ("DELETE", "/v1/shops/1/products/a.json")):
    try:
        kk.istek(y, u, "x")
    except SystemExit:
        continue
    raise AssertionError(f"izinsiz istek durmadi {y} {u}")
print("PASS")
