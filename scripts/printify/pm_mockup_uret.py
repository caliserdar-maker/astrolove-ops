#!/usr/bin/env python3
"""PM: Printify TASLAK urunle mockup uretimi (Genel Merkez gorev PM, 19 Ara 2026; Merkez karari "A ONAY", KARARLAR_20261219_21 Asama 1).
Amac: 3 ornek ilan tasariminin (ornek isim OLIVIA & LIAM, sahte siparis hattindan) Printify standart urun gorsellerini almak.

YAZIM SINIRI (Merkez sartlari 1 ve 4): yalniz su uclar, yalniz magaza 27254421 (tam eslesme izin listesi; disinda istek ATILMAZ, DUR):
  POST   /v1/uploads/images.json                       (tasarim gorseli yukleme)
  POST   /v1/shops/27254421/products.json              (TASLAK urun; yayin YOK)
  GET    /v1/shops/27254421/products/<id>.json         (mockup adresleri)
  GET    /v1/shops/27254421/products.json              (silme dogrulamasi: artik urun 0)
  DELETE /v1/shops/27254421/products/<id>.json         (yalniz bu kosunun actigi urunler)
Publish / publishing_succeeded / publishing_failed / unpublish / Etsy baglama / siparis / baska magaza: IZIN LISTESINDE YOK -> DUR.
Silme: yalniz bu kosuda POST ile alinan id'ler (OLUSAN listesi); baska urun id'si silinmez (DUR). Hata olsa da finally'de silinir.
Gorsel indirme: yalniz https images.printify.com / images-api.printify.com, Authorization basligi YOK.

Kullanim: pm_mockup_uret.py <girdi_json> <cikti>
  girdi_json: [{"kod": "CANCER_SCORPIO_MB_16x24", "dosya": "<yerel jpg>", "variant_id": 101113}, ...]  (en cok 3)
  env PRINTIFY_API_KEY. Cikti: URETIM.json (urun id, mockup listesi, silme kaniti), gorsel/<kod>_<kamera>.jpg"""
import base64
import io
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from http.client import HTTPException
from pathlib import Path

API = "https://api.printify.com"
UA = "AstroLoveArt-pm-mockup"
MAGAZA = 27254421
BP, PP = 282, 234                     # Matte Vertical Posters, Today's Graphics (siparislerde en cok kullanilan basici)
IZIN = [
    ("POST", r"/v1/uploads/images\.json"),
    ("POST", rf"/v1/shops/{MAGAZA}/products\.json"),
    ("GET", rf"/v1/shops/{MAGAZA}/products/[0-9a-f]{{24}}\.json"),
    ("GET", rf"/v1/shops/{MAGAZA}/products\.json"),
    ("DELETE", rf"/v1/shops/{MAGAZA}/products/[0-9a-f]{{24}}\.json"),
]
AZAMI_URUN = 3
AZAMI_ISTEK = 120
BEKLE = 0.7
GORSEL_HOST = {"images.printify.com", "images-api.printify.com"}
BASLIK_ONEK = "PM TASLAK mockup ornegi (silinecek)"
SIRLAR, ISTEKLER, OLUSAN = [], [], []
SAYAC = [0]


def maskele(m):
    for s in SIRLAR:
        if s:
            m = m.replace(s, "***")
    return m


def log(m):
    print(maskele(str(m)), flush=True)


class YonlendirmeYok(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


_AC = urllib.request.build_opener(YonlendirmeYok)


def izinli(yontem, yol):
    if not (isinstance(yol, str) and yol.startswith("/") and "//" not in yol and ".." not in yol and "?" not in yol):
        return False
    return any(yontem == y and re.fullmatch(p, yol) for y, p in IZIN)


def istek(yontem, yol, anahtar, govde=None, params=None):
    yontem = str(yontem).upper()
    if not izinli(yontem, yol):
        raise SystemExit(f"DUR: izinsiz uc (istek atilmadi): {yontem} {yol}")
    if yontem == "DELETE":
        pid = yol.rsplit("/", 1)[-1].split(".")[0]
        if pid not in OLUSAN:
            raise SystemExit(f"DUR: bu kosunun acmadigi urun silinmez: {pid}")
    q = ("?" + urllib.parse.urlencode(params)) if params else ""
    veri = json.dumps(govde).encode() if govde is not None else None
    for deneme in range(4):
        if SAYAC[0] >= AZAMI_ISTEK:
            raise SystemExit(f"DUR: istek siniri {AZAMI_ISTEK}")
        SAYAC[0] += 1
        time.sleep(BEKLE)
        h = {"Authorization": f"Bearer {anahtar}", "User-Agent": UA, "Accept": "application/json"}
        if veri is not None:
            h["Content-Type"] = "application/json"
        req = urllib.request.Request(API + yol + q, data=veri, headers=h, method=yontem)
        try:
            with _AC.open(req, timeout=120) as r:
                kod, b = r.status, r.read()
        except urllib.error.HTTPError as e:
            kod = e.code
            try:
                b = e.read()
            except (OSError, HTTPException):
                b = b""
            if kod in (401, 403):
                ISTEKLER.append({"y": yontem, "yol": yol, "http": kod})
                raise SystemExit(f"DUR: Printify {kod} (anahtar ya da kapsam): {yontem} {yol}")
            if (kod == 429 or kod >= 500) and deneme < 3:
                time.sleep(5 * 2 ** deneme)
                continue
        except (OSError, HTTPException) as e:
            if deneme < 3:
                time.sleep(10)
                continue
            kod, b = 0, type(e).__name__.encode()
        ISTEKLER.append({"y": yontem, "yol": yol, "http": kod})
        try:
            j = json.loads(b.decode(errors="replace")) if b else {}
        except ValueError:
            j = {"_metin": maskele(b.decode(errors="replace"))[:300]}
        return kod, j
    raise SystemExit(f"DUR: 4 deneme basarisiz: {yontem} {yol}")


def gorsel_indir(url, hedef):
    u = urllib.parse.urlparse(str(url))
    if u.scheme != "https" or u.hostname not in GORSEL_HOST:
        return "izinsiz host"
    try:
        with _AC.open(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=90) as r:
            b = r.read(20 * 1024 * 1024)
    except Exception as e:  # noqa: BLE001
        return f"hata {type(e).__name__}"
    hedef.write_bytes(b)
    return f"ok {len(b)}"


def kucult(dosya, uzun=3600):
    """Taslak mockup icin tasarim kucultulur (mockup 1200 px; baski yok). Oran ve icerik ayni."""
    from PIL import Image
    im = Image.open(dosya).convert("RGB")
    o = uzun / max(im.size)
    if o < 1:
        im = im.resize((round(im.size[0] * o), round(im.size[1] * o)), Image.LANCZOS)
    bio = io.BytesIO()
    im.save(bio, "JPEG", quality=92)
    return bio.getvalue(), im.size


def kamera(src):
    m = re.search(r"camera_label=([a-z0-9-]+)", str(src))
    return m.group(1) if m else "x"


def main():
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    girdi = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    cikti = Path(sys.argv[2])
    (cikti / "gorsel").mkdir(parents=True, exist_ok=True)
    if not isinstance(girdi, list) or not 1 <= len(girdi) <= AZAMI_URUN:
        raise SystemExit(f"DUR: girdi 1..{AZAMI_URUN} kayit olmali")
    anahtar = os.environ.get("PRINTIFY_API_KEY", "").replace("\ufeff", "").strip()
    if not anahtar or re.search(r"\s", anahtar):
        raise SystemExit("DUR: Printify anahtari yok ya da bicimsiz")
    SIRLAR[:] = [anahtar]
    sonuc = {"magaza": MAGAZA, "blueprint": BP, "saglayici": PP, "urunler": [], "silme": {}, "artik_urun": None}
    try:
        for g in girdi:
            kod_, dosya, vid = str(g["kod"]), Path(g["dosya"]), int(g["variant_id"])
            if not re.fullmatch(r"[A-Z_]+_(MB|PW)_\d+x\d+", kod_):
                raise SystemExit(f"DUR: kod bicimi {kod_}")
            b, boy = kucult(dosya)
            k, up = istek("POST", "/v1/uploads/images.json", anahtar,
                          {"file_name": f"pm_{kod_.lower()}.jpg", "contents": base64.b64encode(b).decode()})
            if k not in (200, 201) or not up.get("id"):
                raise SystemExit(f"DUR: yukleme HTTP {k} {str(up)[:200]}")
            log(f"YUKLEME {kod_}: {up.get('id')} {boy}")
            govde = {"title": f"{BASLIK_ONEK} {kod_}", "description": "Temporary draft for mockup preview. Not for sale.",
                     "blueprint_id": BP, "print_provider_id": PP,
                     "variants": [{"id": vid, "price": 2999, "is_enabled": True}],
                     "print_areas": [{"variant_ids": [vid], "placeholders": [
                         {"position": "front", "images": [{"id": up["id"], "x": 0.5, "y": 0.5, "scale": 1, "angle": 0}]}]}]}
            k, p = istek("POST", f"/v1/shops/{MAGAZA}/products.json", anahtar, govde)
            pid = str(p.get("id") or "")
            if k not in (200, 201) or not re.fullmatch(r"[0-9a-f]{24}", pid):
                raise SystemExit(f"DUR: urun olusturma HTTP {k} {str(p)[:300]}")
            OLUSAN.append(pid)
            log(f"URUN {kod_}: {pid} (taslak, yayin yok)")
            imgs = []
            for _ in range(6):                    # mockup listesi dolana kadar kisa bekleme
                k, d = istek("GET", f"/v1/shops/{MAGAZA}/products/{pid}.json", anahtar)
                imgs = [i for i in (d.get("images") or []) if isinstance(i, dict)]
                if imgs:
                    break
                time.sleep(5)
            kayit = {"kod": kod_, "urun_id": pid, "upload_id": up.get("id"), "variant_id": vid, "visible": d.get("visible"),
                     "external": d.get("external"), "mockup": []}
            for i in imgs:
                cam = kamera(i.get("src"))
                hedef = cikti / "gorsel" / f"{kod_}_{cam}.jpg"
                kayit["mockup"].append({"kamera": cam, "src": i.get("src"), "is_default": i.get("is_default"),
                                        "sonuc": gorsel_indir(i.get("src"), hedef)})
            log(f"MOCKUP {kod_}: {[(m['kamera'], m['sonuc'][:12]) for m in kayit['mockup']]}")
            sonuc["urunler"].append(kayit)
    finally:
        for pid in list(OLUSAN):
            try:
                k, _ = istek("DELETE", f"/v1/shops/{MAGAZA}/products/{pid}.json", anahtar)
                sonuc["silme"][pid] = k
                log(f"SIL {pid}: HTTP {k}")
            except SystemExit as e:
                sonuc["silme"][pid] = f"HATA {e}"
                log(f"SIL {pid}: HATA {e}")
        try:
            kalan, sayfa = [], 1
            while sayfa <= 10:
                k, j = istek("GET", f"/v1/shops/{MAGAZA}/products.json", anahtar, params={"limit": 50, "page": sayfa})
                veri = [x for x in (j.get("data") or []) if isinstance(x, dict)]
                kalan += [x.get("id") for x in veri if x.get("id") in OLUSAN or str(x.get("title", "")).startswith(BASLIK_ONEK)]
                if not veri or sayfa >= (j.get("last_page") or 1):
                    break
                sayfa += 1
            for pid in OLUSAN:                    # tekil GET: 404 beklenir
                k, _ = istek("GET", f"/v1/shops/{MAGAZA}/products/{pid}.json", anahtar)
                sonuc["silme"][f"{pid}_get"] = k
            sonuc["artik_urun"] = kalan
            log(f"ARTIK URUN (bu kosu / onek): {len(kalan)} {kalan}")
        except SystemExit as e:
            sonuc["artik_urun"] = f"DOGRULANAMADI {e}"
        sonuc["istekler"] = ISTEKLER
        (cikti / "URETIM.json").write_text(maskele(json.dumps(sonuc, indent=1, ensure_ascii=False)), encoding="utf-8")
    if sonuc["artik_urun"] != []:
        raise SystemExit("DUR: artik urun dogrulanamadi ya da kaldi")


if __name__ == "__main__":
    main()
