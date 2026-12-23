#!/usr/bin/env python3
"""maket_al.py testi: sahte Printify (ag kapali). Her senaryoda taslak kalmamali; hata senaryolari FAIL / DUR vermeli."""
import contextlib
import io
import json
import os
import re
import socket
import struct
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ["PRINTIFY_API_KEY"] = "SAHTE"


def _yasak(*a, **k):
    raise RuntimeError("TESTTE GERCEK AG YASAK")


socket.create_connection = _yasak
socket.socket.connect = _yasak
import maket_al as M  # noqa: E402

M.time.sleep = lambda s: None
JPG = b"\xff\xd8\xff\xc0\x00\x11\x08" + struct.pack(">HH", 3000, 2400) + b"\x03" + b"\0" * 20


class Sahte:
    def __init__(s, **k):
        s.k, s.urun, s.ist, s.arsiv, s.no = k, {"aa1": {"id": "aa1", "title": "Mevcut urun"}}, [], 0, 0

    def __call__(s, y, url, govde=None, b=None):
        s.ist.append((y, url))
        if url.startswith(M.GORSEL_HOST):
            return (200, b"\xff\xd8\xff" + b"x" * 50) if not s.k.get("resim_yok") else (404, b"")
        yol = url[len(M.API):]
        j = lambda d, kod=200: (kod, json.dumps(d).encode())
        if yol == "/v1/shops.json":
            return j([{"id": 1, "sales_channel": "etsy"}, {"id": 2, "sales_channel": "custom_integration"}])
        if "variants.json" in yol:
            return j({"variants": [{"id": 9, "title": '16" x 20" (Vertical) / Matte', "placeholders": [
                {"position": "front", "width": 4800, "height": s.k.get("ph", 6000)}]}, {"id": 8, "title": '16" x 24" (Vertical)'},
                {"id": 7, "title": "11″ x 14″"}]})
        if yol == "/v1/uploads/images.json":
            return j({"id": "ab12"})
        if yol.endswith("/archive.json"):
            s.arsiv += 1
            return j({})
        if y == "POST" and yol.endswith("/products.json"):
            assert yol.startswith("/v1/shops/2/")
            if s.k.get("ac_422") and "\"print_provider_id\": 99" in govde.decode():
                return j({"hata": "x"}, 422)
            s.no += 1
            pid = f"bb{s.no}"
            s.urun[pid] = {**json.loads(govde), "id": pid, "images": []}
            return j({"id": "c" * 24}, 500) if s.k.get("ac_500") else j(s.urun[pid])
        m = re.fullmatch(r"/v1/shops/2/products/(\w+)\.json", yol)
        if m and y == "GET":
            return j({**s.urun[m[1]], "images": [{"src": M.GORSEL_HOST + "m/9/a.jpg?camera_label=front"}, {"src": "https://baska.example/x.jpg"}]})
        if m and y == "DELETE":
            if s.k.get("silinmez"):
                return j({})
            s.urun.pop(m[1])
            return j({})
        if yol.startswith("/v1/shops/2/products.json?"):
            return j({"data": list(s.urun.values()), "last_page": 1})
        raise AssertionError(yol)


def kos(f, **k):
    s = Sahte(**k)
    M.http = s
    d = tempfile.mkdtemp()
    t = os.path.join(d, "t.jpg")
    open(t, "wb").write(JPG)
    c = io.StringIO()
    with contextlib.redirect_stdout(c):
        try:
            r = M.oku(t, d + "/o") if f == "oku" else M.temizle()
        except SystemExit as e:
            r = f"DUR {e}"
        except M.ApiHata as e:
            r = f"API {e.kod}"
    return r, s, c.getvalue(), d + "/o"


n = 0


def bekle(ad, kosul):
    global n
    if not kosul:
        sys.exit(f"FAIL {ad}")
    n += 1
    print("PASS", ad)


r, s, c, o = kos("oku")
bekle("normal: gorsel iner, taslak silinir", r == 0 and list(s.urun) == ["aa1"] and s.arsiv == 1 and s.no == 1 and os.path.exists(o + "/maket_01_front.jpg"))
bekle("log'da anahtar ve urun kimligi yok", "SAHTE" not in c and "bb1" not in c)
bekle("order / publish ucu cagrilmadi", not any("order" in u or "publish" in u for _, u in s.ist))
r, s, *_ = kos("oku", ac_422=True)
bekle("ilk basici 422: ikincide tek taslak", r == 0 and s.no == 1 and list(s.urun) == ["aa1"])
r, s, *_ = kos("oku", resim_yok=True)
bekle("gorsel inmezse FAIL ama taslak silinir", r == 1 and list(s.urun) == ["aa1"])
r, s, *_ = kos("oku", silinmez=True)
bekle("silme tutmazsa FAIL", r == 1)
r, s, *_ = kos("oku", ph=7000)
bekle("oran tutmazsa DUR, taslak acilmaz", str(r).startswith("DUR") and s.no == 0 and s.arsiv == 1)
r, s, *_ = kos("oku", ac_500=True)
bekle("acma 500: yinelenmez, hata verir", r == "API 500" and s.no == 1)
M_s = s
c = io.StringIO()
M.http = M_s
with contextlib.redirect_stdout(c):
    t = M.temizle()
bekle("temizle: yetim taslagi etiketle bulup siler", t == 0 and list(M_s.urun) == ["aa1"])
try:
    M.istek("POST", "/v1/shops/2/products/bb1/publish.json", {})
    bekle("publish engeli", False)
except SystemExit as e:
    bekle("publish engeli", str(e).startswith("DUR"))
print(f"TUM TESTLER PASS ({n})")
