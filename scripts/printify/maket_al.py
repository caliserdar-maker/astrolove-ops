#!/usr/bin/env python3
"""PRINTIFY URUN GORSELI (23 Ara 2026, Serdar onayi: "Evet, ac, gorseli al, sil").

TEK yayinlanmayan taslak urun acar, Printify'in urun gorsellerini indirir, taslagi ve yuklenen tasarimi kaldirir, silindigini dogrular.
SIPARIS / PUBLISH / Etsy YOK. Yalniz IZIN listesindeki uclar. Loga magaza, urun kimligi ve anahtar yazilmaz.
Kullanim: PRINTIFY_API_KEY=... maket_al.py oku <tasarim.jpg> <cikis>   |   maket_al.py temizle
"""
import base64
import json
import os
import re
import struct
import sys
import time
import urllib.error
import urllib.request

API = "https://api.printify.com"
GORSEL_HOST = "https://images.printify.com/"
ETIKET = "PRINTIFY_MAKET_SILINECEK"
BLUEPRINT = 282                 # Matte Vertical Posters (19 Ara taramasi)
BASICILAR = (99, 2)             # Printify Choice; yalniz urun ACILMAZSA (4xx) Sensaria denenir
BOY = re.compile(r'(?<!\d)16\s*["″”]?\s*[x×]\s*20\s*["″”]?(?!\d)', re.I)
FIYAT_CENT = 30000              # zorunlu alan; urun yayinlanmaz
DENEME, BEKLE = 12, 6.0         # gorsellerin hazir olmasi icin en cok ~70 sn
IZIN = [
    ("GET", r"/v1/catalog/blueprints/\d+/print_providers/\d+/variants\.json"),
    ("GET", r"/v1/shops\.json"),
    ("GET", r"/v1/shops/\d+/products\.json(\?limit=50&page=\d+)?"),
    ("GET", r"/v1/shops/\d+/products/[0-9a-f]+\.json"),
    ("POST", r"/v1/uploads/images\.json"),
    ("POST", r"/v1/uploads/[0-9a-f]+/archive\.json"),
    ("POST", r"/v1/shops/\d+/products\.json"),
    ("DELETE", r"/v1/shops/\d+/products/[0-9a-f]+\.json"),
]


class ApiHata(Exception):
    def __init__(self, kod, metin=""):
        super().__init__(f"HTTP {kod} {metin}")
        self.kod = kod


def http(yontem, url, govde=None, basliklar=None):
    """tek ag noktasi (testte degistirilir): (kod, bayt)"""
    r = urllib.request.Request(url, data=govde, method=yontem, headers=basliklar or {})
    try:
        with urllib.request.urlopen(r, timeout=120) as y:
            return y.status, y.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def istek(yontem, yol, js=None):
    if "order" in yol.lower() or "publish" in yol.lower() or not any(yontem == a and re.fullmatch(b, yol) for a, b in IZIN):
        raise SystemExit(f"DUR: izinsiz uc {yontem}")
    b = {"Authorization": "Bearer " + os.environ["PRINTIFY_API_KEY"], "User-Agent": "maket-oku", "Content-Type": "application/json"}
    for den in range(5):
        kod, ham = http(yontem, API + yol, None if js is None else json.dumps(js).encode(), b)
        # urun acma POST'u 5xx'te yinelenmez: ikinci taslak dogabilir (temizle adimi etiketle bulur)
        if kod == 429 or (kod >= 500 and yontem != "POST"):
            time.sleep(5 * (den + 1))
            continue
        break
    if kod >= 400:
        raise ApiHata(kod, re.sub(r"[0-9a-f]{20,}|\d{5,}", "<id>", ham.decode("utf-8", "replace"))[:300])
    return json.loads(ham) if ham.strip() else {}


def magaza():
    sh = istek("GET", "/v1/shops.json")
    if not sh:
        raise SystemExit("DUR: magaza yok")
    ayri = [s for s in sh if str(s.get("sales_channel", "")).lower() in ("custom_integration", "disconnected")]
    print(f"magaza sayisi {len(sh)}, kullanilan kanal {(ayri or sh)[0].get('sales_channel')}")
    return (ayri or sh)[0]["id"]


def urunler(shop):
    tum, s = [], 1
    while True:
        r = istek("GET", f"/v1/shops/{shop}/products.json?limit=50&page={s}")
        tum += r.get("data") or []
        if not r.get("data") or s >= int(r.get("last_page") or 1):
            return tum
        s += 1


def etiketli(shop):
    return [p for p in urunler(shop) if str(p.get("title", "")).startswith(ETIKET)]


def jpg_boyut(b):
    i = 2
    while i < len(b) - 9:
        if b[i] != 0xFF:
            raise SystemExit("DUR: tasarim JPEG okunamadi")
        m, n = b[i + 1], struct.unpack(">H", b[i + 2:i + 4])[0]
        if 0xC0 <= m <= 0xC3:
            h, w = struct.unpack(">HH", b[i + 5:i + 9])
            return w, h
        i += 2 + n
    raise SystemExit("DUR: tasarim boyutu yok")


def ac(shop, gorsel, en, boy):
    """TEK taslak acar; (urun, basici)"""
    son = None
    for bas in BASICILAR:
        v = [x for x in istek("GET", f"/v1/catalog/blueprints/{BLUEPRINT}/print_providers/{bas}/variants.json").get("variants") or []
             if BOY.search(str(x.get("title", ""))) and "horizontal" not in str(x.get("title", "")).lower()]
        if len(v) != 1:
            print(f"basici {bas}: 16x20 dikey varyant {len(v)} adet, atlandi")
            continue
        v = v[0]
        yer = [p for p in v.get("placeholders") or [] if p.get("position") == "front"]
        if len(yer) != 1:
            raise SystemExit("DUR: baski alani tek 'front' degil")
        pw, ph = yer[0]["width"], yer[0]["height"]
        olcek = max(1.0, (ph / pw) / (boy / en))      # alani tam kapla
        print(f"varyant {v['title']} | baski alani {pw}x{ph} | olcek {olcek:.4f}")
        if olcek > 1.03:
            raise SystemExit("DUR: baski alani orani tasarimdan %3'ten fazla sapiyor")
        try:
            return istek("POST", f"/v1/shops/{shop}/products.json", {
                "title": f"{ETIKET} TAURUS_VIRGO", "description": "Gecici taslak. Otomatik silinir.", "blueprint_id": BLUEPRINT,
                "print_provider_id": bas, "variants": [{"id": v["id"], "price": FIYAT_CENT, "is_enabled": True}],
                "print_areas": [{"variant_ids": [v["id"]], "placeholders": [{"position": "front", "images": [
                    {"id": gorsel, "x": 0.5, "y": 0.5, "scale": olcek, "angle": 0}]}]}]}), bas
        except ApiHata as e:
            son = e
            if e.kod not in (400, 404, 422):
                raise
            print(f"basici {bas}: urun acilmadi ({e})")
    raise SystemExit(f"DUR: taslak acilamadi ({son})")


def indir(gorseller, cikis):
    n = 0
    for i, g in enumerate(gorseller, 1):
        src = str(g.get("src", ""))
        if not src.startswith(GORSEL_HOST):
            print("gorsel adresi beklenen sunucuda degil, atlandi")
            continue
        for ek in ("s=2048", ""):
            kod, b = http("GET", src + (("&" if "?" in src else "?") + ek if ek else ""), None, {"User-Agent": "maket-oku"})
            if kod == 200 and (b[:3] == b"\xff\xd8\xff" or b[:8] == b"\x89PNG\r\n\x1a\n" or b[8:12] == b"WEBP"):
                uz = "jpg" if b[:3] == b"\xff\xd8\xff" else ("png" if b[:4] == b"\x89PNG" else "webp")
                kam = re.search(r"camera_label=([\w-]+)", src)
                ad = f"maket_{i:02d}_{kam.group(1) if kam else g.get('position') or 'x'}.{uz}"
                with open(os.path.join(cikis, ad), "wb") as f:
                    f.write(b)
                n += 1
                print(f"{ad} {len(b)} bayt")
                break
    return n


def temizle():
    shop = magaza()
    for p in etiketli(shop):
        istek("DELETE", f"/v1/shops/{shop}/products/{p['id']}.json")
        print("etiketli taslak silindi")
    kalan = len(etiketli(shop))
    print(f"DOGRULAMA etiketli kalan taslak: {kalan}")
    return 0 if kalan == 0 else 1


def oku(tasarim, cikis):
    os.makedirs(cikis, exist_ok=True)
    with open(tasarim, "rb") as f:
        ham = f.read()
    en, boy = jpg_boyut(ham)
    shop = magaza()
    if etiketli(shop):
        raise SystemExit("DUR: onceki etiketli taslak duruyor, once temizle")
    once = {p["id"] for p in urunler(shop)}
    gorsel = istek("POST", "/v1/uploads/images.json", {"file_name": "maket_tasarim.jpg", "contents": base64.b64encode(ham).decode()})["id"]
    n, pid = 0, None
    try:
        u, bas = ac(shop, gorsel, en, boy)
        pid = u["id"]
        for _ in range(DENEME):
            if u.get("images"):
                break
            time.sleep(BEKLE)
            u = istek("GET", f"/v1/shops/{shop}/products/{pid}.json")
        time.sleep(BEKLE)
        n = indir(u.get("images") or [], cikis)
    finally:
        try:
            if pid:
                istek("DELETE", f"/v1/shops/{shop}/products/{pid}.json")
                print("taslak silindi")
        finally:
            istek("POST", f"/v1/uploads/{gorsel}/archive.json")
            print("yuklenen tasarim arsivlendi")
    sonra = {p["id"] for p in urunler(shop)}
    temiz = pid not in sonra and once == sonra
    print(f"OZET gorsel {n} | basici {bas} | urun sayisi once {len(once)} sonra {len(sonra)} | {'PASS' if temiz and n else 'FAIL'}")
    with open(os.path.join(cikis, "OZET.json"), "w") as f:
        json.dump({"gorsel": n, "basici": bas, "blueprint": BLUEPRINT, "boy": "16x20", "taslak_silindi": pid not in sonra,
                   "urun_sayisi_once": len(once), "urun_sayisi_sonra": len(sonra)}, f, indent=1)
    return 0 if temiz and n else 1


if __name__ == "__main__":
    if not os.environ.get("PRINTIFY_API_KEY"):
        sys.exit("DUR: anahtar yok")
    a = sys.argv[1:]
    if len(a) == 3 and a[0] == "oku":
        sys.exit(oku(a[1], a[2]))
    if a == ["temizle"]:
        sys.exit(temizle())
    sys.exit(__doc__)
