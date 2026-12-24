#!/usr/bin/env python3
"""Basili 2027 takvimi: uretilmis 26 sayfayi Printify'da siparise ozel URUN olarak hazirlar (24 Ara 2026). KAPALI: config "printify_takvim_acik".
Yapmaz: Printify siparisi, odeme, musteri adresi, yayin. Urun hazir olunca siparisi Serdar Printify'da kendisi acar (adresi orada yazar).
Kullanim: printify_takvim.py plan SAYFALAR SIPARIS_NO KOSU KAPI.json PLAN.json      ag yok: 26 dosyayi denetler, ne gonderilecegini yazar
          printify_takvim.py urun SAYFALAR SIPARIS_NO KOSU KAPI.json PLAN.json      PRINTIFY_API_KEY ile; anahtar kapaliysa hicbir istek atmaz
Urun: Printify 1368 "Wall Calendars (Blank)", District Photo (28), 14 x 11,5 inc mat, secenek 109703, 26 yuz 4275 x 3525 (katalog okumasi 23 Ara, kosu 51311183302).
Yuzler ADLA eslenir, sirayla degil. Sayfalar, son kontrolden (KAPI.json) gecen dosyalarin aynisi olmali. Ekrana siparis no ve dosya adi (musteri ismi) yazilmaz.
PLAN.json "denendi": urun istegi gonderildi mi (gonderildiyse Printify'da bakilmadan yeniden denenmez; gonderilmediyse adim guvenle yeniden kosulur)."""
import base64
import hashlib
import io
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

from PIL import Image

CONFIG = Path(__file__).resolve().parents[2] / "config/siparis_yeni.json"
API, BLUEPRINT, BASICI, SECENEK, BOY = "https://api.printify.com/v1", 1368, 28, 109703, (4275, 3525)
AY = "January February March April May June July August September October November December".split()
YUZ = {"00_Front_Cover": "front_cover", "25_Back_Cover": "back_cover",
       **{f"{n:02d}_{a}_{s}": a.lower() + e for n, a in enumerate(AY, 1) for s, e in (("Top", ""), ("Bottom", "_grid"))}}     # dosya adinin sonu -> Printify'daki yuz
UC = [("GET", r"/shops\.json"), ("GET", rf"/catalog/blueprints/{BLUEPRINT}/print_providers/{BASICI}/variants\.json"), ("POST", r"/uploads/images\.json"),
      ("GET", r"/shops/\d+/products\.json\?limit=50&page=\d+"), ("POST", r"/shops/\d+/products\.json"), ("GET", r"/shops/\d+/products/[0-9a-f]+\.json")]      # siparis, yayin, silme ucu YOK


def dur(n):
    raise SystemExit(f"DUR: {n}")


def sayfalar(K, gecen=None):
    """{yuz: dosya}: tam 26 sayfa, hepsi ayni siparisten, dogru olcude, birbirinden farkli"""
    D = {}
    for p in sorted(Path(K).glob("*.png")):
        m = re.fullmatch(r"(AstroLoveArt_Calendar_2027_[A-Za-z0-9._-]+)_Print_(\d\d_[A-Za-z_]+)\.png", p.name)
        if not m or m[2] not in YUZ:
            dur("takvim sayfasi olmayan dosya var")
        D[YUZ[m[2]]] = (p, m[1])
    if set(D) != set(YUZ.values()):
        dur(f"{len(D)} sayfa var, 26 olmali")
    if len({s for _, s in D.values()}) != 1:
        dur("sayfalar ayni siparisten degil")
    if gecen is not None and {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p, _ in D.values()} != gecen:
        dur("sayfalar son kontrolden gecen dosyalar degil")
    ozet = set()
    for p, _ in D.values():
        with Image.open(p) as m:
            if m.format != "PNG" or m.mode != "RGB" or m.size != BOY:
                dur("sayfa olcusu ya da bicimi yanlis")
            ozet.add(hashlib.sha256(m.tobytes()).digest())
    if len(ozet) != 26:
        dur("iki sayfa birbirinin aynisi")
    return {y: D[y][0] for y in YUZ.values()}


def plan(K, no, kosu, gecen):
    if not re.fullmatch(r"\d{6,12}", no) or not re.fullmatch(r"\d{6,15}", kosu):
        dur("siparis numarasi yalniz rakam olmali")
    return {"denendi": False, "gonderildi": False, "baslik": f"SIPARIS {no} 2027 Takvim {kosu}", "blueprint": BLUEPRINT, "basici": BASICI, "secenek": SECENEK,
            "sayfalar": [{"yuz": y, "dosya": p.name, "sha256": hashlib.sha256(p.read_bytes()).hexdigest()} for y, p in sayfalar(K, gecen).items()]}


def istek(yol, veri=None):
    """izinli uca tek istek. Yazan istek YENIDEN DENENMEZ (cift urun acilmasin); okuma 3 kez denenir"""
    tur = "GET" if veri is None else "POST"
    if not any(tur == t and re.fullmatch(u, yol) for t, u in UC):
        dur("izinsiz Printify istegi (gonderilmedi)")
    r = urllib.request.Request(API + yol, method=tur, data=None if veri is None else json.dumps(veri).encode(),
                               headers={"Authorization": f"Bearer {os.environ['PRINTIFY_API_KEY']}", "User-Agent": "AstroLoveArt", "Content-Type": "application/json"})
    for n in range(3 if veri is None else 1):
        try:
            with urllib.request.urlopen(r, timeout=180) as c:
                return json.load(c)
        except urllib.error.HTTPError as h:
            neden = f"Printify {tur} {re.sub(r'[0-9a-f]{6,}', '*', yol)}: {h.code}"
        except (OSError, ValueError) as h:
            neden = f"Printify {tur}: {type(h).__name__}"
        time.sleep(5 * n)
    dur(neden)


def jpg(p):
    """Printify'a yuklenecek sayfa (PNG 5 MB'i asiyor): ayni piksel boyu, renk kaybi en az"""
    b = io.BytesIO()
    with Image.open(p) as m:
        m.save(b, "JPEG", quality=95, subsampling=0, dpi=(300, 300))
    return b.getvalue()


def urun(K, no, P):
    """26 sayfayi yukler, YAYINLANMAMIS tek urun acar, geri okur"""
    if json.loads(CONFIG.read_text(encoding="utf-8")).get("printify_takvim_acik") is not True:
        dur("Printify adimi kapali (Serdar'in ayri onayi gerekir): hicbir istek atilmadi")
    if not os.environ.get("PRINTIFY_API_KEY", "").strip():
        dur("Printify anahtari yok")
    v = [x for x in istek(f"/catalog/blueprints/{BLUEPRINT}/print_providers/{BASICI}/variants.json")["variants"] if x["id"] == SECENEK]
    yer = {x["position"]: (x["width"], x["height"]) for x in v[0]["placeholders"]} if v else {}
    if yer != {y: BOY for y in YUZ.values()}:
        dur("Printify'daki takvim sayfalari degismis: once kod uyarlanmali")
    M = istek("/shops.json")
    if len(M) != 1:
        dur("Printify'da tek magaza bekleniyordu")
    m, n = M[0]["id"], 1
    while True:                                            # ayni siparis iki kez acilmasin
        s = istek(f"/shops/{m}/products.json?limit=50&page={n}")
        if any(x["title"].startswith(f"SIPARIS {no} ") for x in s["data"]):
            dur("bu siparisin takvimi Printify'da zaten var (ayni sipariste ikinci takvim varsa Printify'da elle acilir)")
        if n >= s["last_page"]:
            break
        n += 1
    no_ = {}
    D = sayfalar(K)
    for x in P["sayfalar"]:
        if hashlib.sha256(D[x["yuz"]].read_bytes()).hexdigest() != x["sha256"]:
            dur("sayfa plandan sonra degismis")
        c = istek("/uploads/images.json", {"file_name": f"{x['yuz']}.jpg", "contents": base64.b64encode(jpg(D[x["yuz"]])).decode()})
        if (c["width"], c["height"]) != BOY:
            dur("Printify sayfayi baska boyda aldi")
        no_[x["yuz"]] = c["id"]
    P["denendi"] = True
    u = istek(f"/shops/{m}/products.json", {
        "title": P["baslik"], "description": "Siparise ozel takvim", "blueprint_id": BLUEPRINT, "print_provider_id": BASICI,
        "variants": [{"id": SECENEK, "price": 6249, "is_enabled": True}],
        "print_areas": [{"variant_ids": [SECENEK], "placeholders": [{"position": y, "images": [{"id": k, "x": .5, "y": .5, "scale": 1, "angle": 0}]} for y, k in no_.items()]}]})
    P["urun"] = u["id"]                                    # acildi: geri okuma dursa da kayda gecer
    g = istek(f"/shops/{m}/products/{u['id']}.json")
    son = {y["position"]: [(r["id"], r["x"], r["y"], r["scale"], r["angle"]) for r in y["images"]] for a in g["print_areas"] for y in a["placeholders"] if y["images"]}
    if son != {y: [(k, .5, .5, 1, 0)] for y, k in no_.items()} or [x["id"] for x in g["variants"] if x["is_enabled"]] != [SECENEK] or g["print_provider_id"] != BASICI:
        dur("urun acildi ama geri okunan sayfalar farkli: Printify'da bakilmali, siparis verilmemeli")
    P["gonderildi"] = True


def main(a):
    if len(a) != 6 or a[0] not in ("plan", "urun"):
        dur("kullanim: plan | urun SAYFALAR SIPARIS_NO KOSU KAPI.json PLAN.json")
    kapi = json.loads(Path(a[4]).read_text(encoding="utf-8"))
    if kapi.get("gecti") is not True or len(kapi.get("sha256") or {}) != 26:
        dur("takvim son kontrolden gecmemis")
    P = plan(a[1], a[2], a[3], kapi["sha256"])
    try:
        if a[0] == "urun":
            urun(a[1], a[2], P)
    finally:
        Path(a[5]).write_text(json.dumps(P, indent=1), encoding="utf-8")
    print("TAKVIM", "PRINTIFY'DA HAZIR (siparis verilmedi)" if P["gonderildi"] else "PLANI yazildi (gonderilmedi)", len(P["sayfalar"]), "sayfa")


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except Exception as h:                                 # hata metninde dosya adi (musteri ismi) olabilir: yalniz turu yazilir
        dur(f"beklenmeyen hata: {type(h).__name__}, satir {h.__traceback__.tb_lineno}")
