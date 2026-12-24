#!/usr/bin/env python3
"""tam_denetim_oku testi: ag KAPALI, gercek etsy_common istemcisi, sahte requests."""
import json
import os
import socket
import sys
import tempfile
from pathlib import Path


def _ag_yok(*a, **k):
    raise AssertionError("gercek ag acilmaya calisildi")


socket.socket.connect = _ag_yok
socket.create_connection = _ag_yok
sys.path.insert(0, str(Path(__file__).resolve().parent))
import tam_denetim_oku as M  # noqa: E402

E, HATA = M.E, []
E.mask = lambda v: None
E.time.sleep = lambda n: None


def kontrol(ad, k):
    print(("PASS " if k else "FAIL ") + ad)
    if not k:
        HATA.append(ad)


class Token:
    access_token, api_key_header = "t", "k:s"

    def needs_refresh(self, *a):
        return False


class Yanit:
    def __init__(self, j):
        self._j, self.status_code, self.text = j, 200, ""
        self.headers = {"x-remaining-today": "500"}

    def json(self):
        return self._j


YONTEM = []


def sahte(kesik):
    def istek(method, url, params=None, **k):
        YONTEM.append(method)
        p = url.split("/v3/application")[-1]
        if p.endswith("/listings"):
            idl = {"draft": [1], "active": [2, 3]}.get(params["state"], [])
            return Yanit({"count": len(idl) + (1 if kesik else 0), "results": [{"listing_id": i} for i in idl]})
        if p.endswith("/batch"):
            return Yanit({"results": [{"listing_id": int(i), "title": "A &amp; B", "user_id": 9, "listing_type": "download", "state_timestamp": 1798100000 if int(i) == 2 else 1, "inventory": {"products": [{"property_values": [{"property_name": "Size", "values": ["A4"]}], "offerings": [{"price": {"amount": 4999, "divisor": 100}, "quantity": 5, "is_enabled": True}]}]} if int(i) == 3 else None} for i in params["listing_ids"].split(",")]})
        if p.endswith("/inventory"):
            return Yanit({"products": [{"property_values": [{"property_name": "Size", "values": ["A4"]}], "offerings": [{"price": {"amount": 4999, "divisor": 100}, "quantity": 5, "is_enabled": True}]}]})
        return Yanit({"results": []})
    return istek


def kos(kesik=False):
    E.requests.request = sahte(kesik)
    t = tempfile.mkdtemp()
    return M.oku(M.Istemci(Token()), "1", t), Path(t)


s, t = kos()
a = json.loads((t / "acik/AKTIF.json").read_text())
kontrol("sayilar", s == dict(draft=1, active=2))
kontrol("baslik cozuldu, user_id yok, fiyat", a[0]["title"] == "A & B" and "user_id" not in a[0] and a[0]["_secenek"][0]["fiyat"] == 49.99)
kontrol("taslak acik klasorde yok", "1" not in {str(x["listing_id"]) for x in a} and (t / "gizli/TASLAK.json").exists())
kontrol("degisen ilan dosya + ozellik okur, degismeyen okumaz", "_dosya" in a[0] and "_ozellik" in a[0] and "_ozellik" not in a[1] and a[1]["_secenek"][0]["fiyat"] == 49.99)
kontrol("yalniz GET", set(YONTEM) == {"GET"})
try:
    kos(True)
    kontrol("kesik liste DUR", False)
except SystemExit as e:
    kontrol("kesik liste DUR", "kesik" in str(e))
try:
    M.Istemci(Token()).patch("/listings/2", {"title": "x"})
    kontrol("yazma yasak", False)
except SystemExit as e:
    kontrol("yazma yasak", "YASAK" in str(e))
sys.exit(1 if HATA else 0)
