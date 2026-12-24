#!/usr/bin/env python3
"""printify_takvim.py testi: ag yok (sahte Printify). Tek komut, cikis 0 = PASS."""
import base64
import hashlib
import io
import json
import os
import re
import socket
import sys
import tempfile
import urllib.error
import urllib.request
from pathlib import Path

from PIL import Image


def _ag_yok(*a, **k):
    raise AssertionError("ag cagrisi")


socket.socket = socket.create_connection = _ag_yok
sys.path.insert(0, str(Path(__file__).resolve().parent))
import printify_takvim as P  # noqa: E402

HATA = 0


def k(ad, ok):
    global HATA
    HATA += not ok
    print("ok  " if ok else "FAIL", ad)


class Sahte:
    """gercek ucun bilinen davranisi: gelen gorseli saklar, urunu geri okutur"""

    def __init__(s, boz=None):
        s.boz, s.yol, s.gorsel, s.urun = boz, [], {}, None

    def __call__(s, r, timeout=0):
        yol, tur = r.full_url.split("/v1", 1)[1], r.get_method()
        s.yol.append((tur, yol))
        v = json.loads(r.data) if r.data else None
        if s.boz == "500" and tur == "POST":
            raise urllib.error.HTTPError(r.full_url, 500, "x", {}, io.BytesIO())
        if "variants" in yol:
            yer = [{"position": y, "width": 4275, "height": 3525} for y in P.YUZ.values()]
            c = {"variants": [{"id": 1, "placeholders": []}, {"id": P.SECENEK, "placeholders": yer[:-1] if s.boz == "yuz" else yer}]}
        elif yol == "/shops.json":
            c = [{"id": 7}] * (2 if s.boz == "magaza" else 1)
        elif "images" in yol:
            m = Image.open(io.BytesIO(base64.b64decode(v["contents"])))
            n = f"{len(s.gorsel):024x}"
            s.gorsel[n] = (v["file_name"], m.getpixel((2000, 1700)))
            c = {"id": n, "width": m.width, "height": m.height}
        elif tur == "GET" and "products.json" in yol:
            c = {"last_page": 2, "data": [{"title": "SIPARIS 900000001 2027 Takvim 5159999999" if s.boz == "var" and yol.endswith("page=2") else "x"}]}
        elif tur == "POST":
            s.urun = v
            c = {"id": "abc123"}
        else:
            g = json.loads(json.dumps(s.urun))
            if s.boz == "geri":
                y = g["print_areas"][0]["placeholders"]
                y[1]["images"], y[2]["images"] = y[2]["images"], y[1]["images"]
            g["variants"].append({"id": 5, "is_enabled": False})
            c = g
        return io.BytesIO(json.dumps(c).encode())


def kos(*a):
    try:
        P.main([str(x) for x in a])
        return ""
    except SystemExit as h:
        return str(h)


with tempfile.TemporaryDirectory() as d:
    d = Path(d)
    K = d / "s"
    K.mkdir()
    on = "AstroLoveArt_Calendar_2027_Ay_Su_Light_Cream_Print_"
    renk = {}
    for n, (s, y) in enumerate(P.YUZ.items()):
        renk[y] = (n * 9, 100, 200)
        Image.new("RGB", P.BOY, renk[y]).save(K / f"{on}{s}.png", compress_level=1)
    def kj(**ek):                                          # son kontrolun kaydi
        (d / "KAPI.json").write_text(json.dumps({"gecti": True, "sha256": {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in K.glob("*.png")}, **ek}))
        return d / "KAPI.json"
    k("26 yuz, adlar tek", len(set(P.YUZ.values())) == 26 and P.YUZ["03_March_Top"] == "march" and P.YUZ["03_March_Bottom"] == "march_grid")
    k("plan yazilir", kos("plan", K, "900000001", "5160000001", kj(), d / "p.json") == "" and json.loads((d / "p.json").read_text())["gonderildi"] is False)
    k("kontrolden gecmemis takvim durur", "gecmemis" in kos("plan", K, "900000001", "5160000001", kj(gecti=False), d / "p.json"))
    h_ = json.loads(kj().read_text())["sha256"]
    k("kontrolden sonra degisen sayfa durur", "gecen dosyalar" in kos("plan", K, "900000001", "5160000001", kj(sha256={**h_, sorted(h_)[3]: "0"}), d / "p.json"))
    k("numara rakam degilse durur", "rakam" in kos("plan", K, "90x", "5160000001", kj(), d / "p.json"))
    k("depoda anahtar KAPALI", json.loads(P.CONFIG.read_text()).get("printify_takvim_acik") is False)
    os.environ["PRINTIFY_API_KEY"] = "sahte"
    P.time.sleep = lambda s: None
    f = Sahte()
    urllib.request.urlopen = f
    k("kapaliyken hic istek yok", "kapali" in kos("urun", K, "900000001", "5160000001", kj(), d / "p.json") and not f.yol)
    P.CONFIG = d / "c.json"
    P.CONFIG.write_text('{"printify_takvim_acik": true}')
    k("acikken urun hazir", kos("urun", K, "900000001", "5160000001", kj(), d / "p.json") == "" and json.loads((d / "p.json").read_text())["gonderildi"] is True)
    son = {y["position"]: f.gorsel[y["images"][0]["id"]] for y in f.urun["print_areas"][0]["placeholders"]}
    k("her yuzde kendi sayfasi", set(son) == set(renk) and all(son[y][0] == f"{y}.jpg" and max(abs(a - b) for a, b in zip(son[y][1], renk[y])) <= 3 for y in renk))
    k("siparis / yayin / silme istegi yok", not any(re.search("order|publish", y) or t not in ("GET", "POST") for t, y in f.yol) and sum(t == "POST" for t, _ in f.yol) == 27)
    for ad, boz, soz in (("yuzler degismis", "yuz", "degismis"), ("iki magaza", "magaza", "tek magaza"), ("ayni siparis var", "var", "zaten var")):
        f = urllib.request.urlopen = Sahte(boz)
        k(f"{ad}: yazmadan durur", soz in kos("urun", K, "900000001", "5160000001", kj(), d / "p.json") and not any(t == "POST" for t, _ in f.yol))
    f = urllib.request.urlopen = Sahte("500")
    k("yazma hatasi yeniden denenmez", "500" in kos("urun", K, "900000001", "5160000001", kj(), d / "p.json") and sum(t == "POST" for t, _ in f.yol) == 1 and json.loads((d / "p.json").read_text())["denendi"] is False)
    f = urllib.request.urlopen = Sahte("geri")
    k("geri okuma farkli: durur, urun no kayitta", "farkli" in kos("urun", K, "900000001", "5160000001", kj(), d / "p.json") and json.loads((d / "p.json").read_text())["urun"] == "abc123" and json.loads((d / "p.json").read_text())["denendi"] is True)
    try:
        P.istek("/shops/7/orders.json", {})
        k("siparis ucu kapali", False)
    except SystemExit as h:
        k("siparis ucu kapali", "izinsiz" in str(h))
    a, b = K / f"{on}03_March_Top.png", K / f"{on}04_April_Top.png"
    ham = a.read_bytes()
    a.write_bytes(b.read_bytes())
    k("ayni iki sayfa durur", "aynisi" in kos("plan", K, "900000001", "5160000001", kj(), d / "p.json"))
    Image.new("RGB", (100, 100)).save(a)
    k("yanlis olcu durur", "olcusu" in kos("plan", K, "900000001", "5160000001", kj(), d / "p.json"))
    a.unlink()
    k("eksik sayfa durur", "26 olmali" in kos("plan", K, "900000001", "5160000001", kj(sha256=h_), d / "p.json"))
    (K / f"{on.replace('Ay_Su', 'Ay_Can')}03_March_Top.png").write_bytes(ham)
    k("baska siparisin sayfasi durur", "ayni siparisten" in kos("plan", K, "900000001", "5160000001", kj(), d / "p.json"))
print("HEPSI PASS" if not HATA else f"{HATA} FAIL")
sys.exit(bool(HATA))
