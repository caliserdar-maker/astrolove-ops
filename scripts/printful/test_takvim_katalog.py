#!/usr/bin/env python3
"""printful/takvim_katalog testi: sahte Printful, dis ag kapali."""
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
t.ok.time.sleep = lambda s: None
GELEN = []


class R(io.BytesIO):
    status = 200


def sahte(req, timeout=0):
    yol = req.full_url.replace(t.ok.API, "")
    GELEN.append((req.get_method(), yol))
    if yol == "/shipping/rates":
        j = {"result": [{"name": "Flat", "rate": "8.79", "currency": "USD", "minDeliveryDays": 3, "maxDeliveryDays": 4}]}
    else:
        j = {"result": {"printfiles": [{"printfile_id": 1, "width": 2478, "height": 3507, "dpi": 300}],
                        "variant_printfiles": [{"variant_id": 20424, "placements": {"january": 1}}]}}
    return R(json.dumps(j).encode())


t.ok.urllib.request.urlopen = sahte
os.environ["PRINTFUL_TOKEN"] = "SAHTETOKEN"
with tempfile.TemporaryDirectory() as d:
    assert t.oku(d) == 0
    m = (Path(d) / "PRINTFUL_TAKVIM.md").read_text()
assert "2478x3507" in m and "8.79" in m and "SAHTETOKEN" not in m
assert {y for a, y in GELEN if a == "POST"} == {"/shipping/rates"}
t.ok.istek_asil, t.ok.istek = t.ok.istek, lambda *a: (401, {"result": "x"})
with tempfile.TemporaryDirectory() as d:
    assert t.oku(d) == 1, "401 FAIL vermeli"
t.ok.istek = t.ok.istek_asil
try:
    t.ok.istek("/orders", "x", {"a": 1})
except SystemExit:
    print("PASS")
else:
    raise AssertionError("izinsiz POST durmadi")
