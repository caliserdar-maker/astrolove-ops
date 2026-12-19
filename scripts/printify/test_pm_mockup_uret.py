#!/usr/bin/env python3
"""pm_mockup_uret sahte test (ag yok). Bilinen-FAIL: publish / publishing_succeeded / unpublish / siparis / baska magaza / PUT / bu kosunun
acmadigi urunu silme -> DUR (istek atilmaz). Akis: yukle -> taslak urun -> mockup -> sil -> artik 0; hata olsa da silinir."""
import io
import json
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pm_mockup_uret as P  # noqa: E402

HATA = []
AG = []


def k(ad, kosul):
    print(("OK  " if kosul else "HATA") + " " + ad)
    if not kosul:
        HATA.append(ad)


class Yanit(io.BytesIO):
    def __init__(self, kod, j):
        super().__init__(json.dumps(j).encode())
        self.status = kod

    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


SILINEN = set()
YETKI = []
PID = "a" * 24


def sahte_ac(req, timeout=0):
    u = req.full_url if hasattr(req, "full_url") else str(req)
    m = req.get_method() if hasattr(req, "get_method") else "GET"
    AG.append((m, u))
    if "images.printify.com" in u:
        YETKI.append(req.get_header("Authorization"))
        return Yanit(200, {})
    if m == "POST" and u.endswith("/v1/uploads/images.json"):
        return Yanit(200, {"id": "up1"})
    if m == "POST" and u.endswith("/products.json"):
        return Yanit(200, {"id": PID})
    if m == "DELETE":
        SILINEN.add(PID)
        return Yanit(200, {})
    if m == "GET" and f"/products/{PID}.json" in u:
        if PID in SILINEN:
            raise P.urllib.error.HTTPError(u, 404, "nf", {}, io.BytesIO(b"{}"))
        return Yanit(200, {"visible": False, "external": None, "images": [
            {"src": f"https://images.printify.com/mockup/{PID}/1/2/x.jpg?camera_label=front"},
            {"src": "https://evil.example.com/x.jpg?camera_label=context-1"}]})
    if m == "GET" and "/products.json" in u:
        return Yanit(200, {"data": [] if PID in SILINEN else [{"id": PID, "title": P.BASLIK_ONEK}], "last_page": 1})
    raise AssertionError(f"beklenmeyen {m} {u}")


P.BEKLE = 0
P.time.sleep = lambda s: None
P._AC.open = sahte_ac

for y, yol in (("POST", f"/v1/shops/{P.MAGAZA}/products/{PID}/publish.json"),
               ("POST", f"/v1/shops/{P.MAGAZA}/products/{PID}/publishing_succeeded.json"),
               ("POST", f"/v1/shops/{P.MAGAZA}/products/{PID}/publishing_failed.json"),
               ("POST", f"/v1/shops/{P.MAGAZA}/products/{PID}/unpublish.json"),
               ("POST", f"/v1/shops/{P.MAGAZA}/orders.json"),
               ("GET", f"/v1/shops/{P.MAGAZA}/orders.json"),
               ("PUT", f"/v1/shops/{P.MAGAZA}/products/{PID}.json"),
               ("POST", "/v1/shops/999/products.json"),
               ("DELETE", f"/v1/shops/{P.MAGAZA}/products/{'b' * 24}.json"),
               ("GET", f"/v1/shops/{P.MAGAZA}/products/{PID}.json?x=1")):
    once = len(AG)
    try:
        P.istek(y, yol, "x")
        k(f"bilinen-FAIL {y} {yol}", False)
    except SystemExit:
        k(f"bilinen-FAIL {y} {yol} -> DUR, istek yok", len(AG) == once)

with tempfile.TemporaryDirectory() as d:
    from PIL import Image
    Image.new("RGB", (400, 600), "navy").save(Path(d) / "t.jpg")
    (Path(d) / "g.json").write_text(json.dumps([{"kod": "CANCER_SCORPIO_MB_16x24", "dosya": str(Path(d) / "t.jpg"), "variant_id": 101113}]))
    os.environ["PRINTIFY_API_KEY"] = "SAHTEANAHTAR999"
    sys.argv = ["x", str(Path(d) / "g.json"), str(Path(d) / "o")]
    P.main()
    s = json.loads((Path(d) / "o" / "URETIM.json").read_text())
    k("urun olustu ve silindi", s["silme"].get(PID) == 200 and s["silme"].get(f"{PID}_get") == 404)
    k("artik urun 0", s["artik_urun"] == [])
    k("izinsiz gorsel host indirilmez", any(m["sonuc"] == "izinsiz host" for m in s["urunler"][0]["mockup"]))
    k("anahtar ciktida yok", "SAHTEANAHTAR999" not in (Path(d) / "o" / "URETIM.json").read_text())
    k("yalniz izinli yontemler", {m for m, _ in AG} <= {"GET", "POST", "DELETE"})
    k("gorsel isteginde Authorization yok", YETKI and all(a is None for a in YETKI))

# hata ortasinda da silinir
SILINEN.clear(); P.OLUSAN.clear(); AG.clear()
eski = P.gorsel_indir
P.gorsel_indir = lambda u, h: (_ for _ in ()).throw(SystemExit("DUR: sahte hata"))
with tempfile.TemporaryDirectory() as d:
    from PIL import Image
    Image.new("RGB", (400, 600), "navy").save(Path(d) / "t.jpg")
    (Path(d) / "g.json").write_text(json.dumps([{"kod": "CANCER_SCORPIO_MB_16x24", "dosya": str(Path(d) / "t.jpg"), "variant_id": 101113}]))
    sys.argv = ["x", str(Path(d) / "g.json"), str(Path(d) / "o")]
    try:
        P.main()
        k("hata durumunda DUR", False)
    except SystemExit:
        s = json.loads((Path(d) / "o" / "URETIM.json").read_text())
        k("hata durumunda urun yine silindi", s["silme"].get(PID) == 200 and s["artik_urun"] == [])
P.gorsel_indir = eski
print("SONUC", "HATA " + str(HATA) if HATA else "TAMAM")
sys.exit(1 if HATA else 0)
