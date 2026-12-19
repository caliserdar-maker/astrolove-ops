#!/usr/bin/env python3
"""pm_mockup_uret sahte test (ag yok, durumlu sahte Printify).
Bilinen-FAIL: publish / publishing_* / unpublish / siparis / baska magaza / PUT / bu kosunun olmayan urunu silme -> DUR, istek yok.
Senaryolar: normal akis; POST zaman asimi (sunucu urunu acti) -> yeniden deneme YOK, etiketle bulunup silinir; DELETE 500 -> cikis != 0;
liste 502 -> cikis != 0; liste dizi -> URETIM.json yine yazilir, cikis != 0; DELETE 409 -> yeniden denenir; ana butce dolunca temizlik yine
calisir; KeyboardInterrupt / genel hata ortasinda silinir; baska etiketli / etiketsiz urun silinmez; her istek yolu izinli()."""
import io
import json
import os
import sys
import tempfile
from pathlib import Path
from urllib.parse import urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent))
import pm_mockup_uret as P  # noqa: E402

HATA = []
ETIKET = f"{P.BASLIK_ONEK} 123-1-0123abcd"
YABANCI = {"f" * 24: "Baska urun", "e" * 24: f"{P.BASLIK_ONEK} 999-1-ffffffff X"}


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


class Sunucu:
    def __init__(self, **ayar):
        self.urun = dict(YABANCI)
        self.ag, self.yetki, self.ayar, self.sayac = [], [], ayar, 0
        self.silinen_yol, self.govde = [], []

    def hata(self, u, kod):
        raise P.urllib.error.HTTPError(u, kod, "x", {}, io.BytesIO(b"{}"))

    def __call__(self, req, timeout=0):
        u, m = req.full_url, req.get_method()
        self.ag.append((m, u))
        if "images.printify.com" in u:
            self.yetki.append(req.get_header("Authorization"))
            return Yanit(200, {})
        yol = urlparse(u).path
        if m == "POST" and yol.endswith("/uploads/images.json"):
            return Yanit(200, {"id": "up1"})
        if m == "POST" and yol.endswith("/products.json"):
            self.sayac += 1
            pid = f"{self.sayac:024x}"
            self.govde.append(json.loads(req.data))
            self.urun[pid] = self.govde[-1]["title"]
            if self.ayar.get("post_zaman"):
                raise TimeoutError("zaman")
            return Yanit(200, {"id": pid})
        if m == "DELETE":
            pid = yol.rsplit("/", 1)[-1].split(".")[0]
            self.silinen_yol.append(pid)
            if self.ayar.get("del500"):
                self.hata(u, 500)
            if self.ayar.get("del409") and self.silinen_yol.count(pid) == 1:
                self.hata(u, 409)
            self.urun.pop(pid, None)
            return Yanit(200, {})
        if m == "GET" and yol.endswith("/products.json"):
            if self.ayar.get("liste502"):
                self.hata(u, 502)
            if self.ayar.get("liste_dizi"):
                return Yanit(200, [])
            return Yanit(200, {"data": [{"id": i, "title": t} for i, t in self.urun.items()], "last_page": 1})
        if m == "GET":
            pid = yol.rsplit("/", 1)[-1].split(".")[0]
            if pid not in self.urun:
                self.hata(u, 404)
            return Yanit(200, {"visible": False, "external": None, "images": [
                {"src": f"https://images.printify.com/mockup/{pid}/1/2/x.jpg?camera_label=front"},
                {"src": "https://evil.example.com/x.jpg?camera_label=context-1"}]})
        raise AssertionError(f"beklenmeyen {m} {u}")


P.BEKLE = 0
P.time.sleep = lambda s: None
os.environ["PRINTIFY_API_KEY"] = "SAHTEANAHTAR999"
os.environ["PM_ETIKET"] = ETIKET


def sifirla(s):
    P._AC.open = s
    P.OLUSAN.clear(); P.ISTEKLER.clear()
    P.SAYAC.update(ana=0, temizlik=0); P.KIP[0] = "ana"


def kos(s, n=1):
    sifirla(s)
    d = tempfile.mkdtemp()
    from PIL import Image
    g = []
    for i in range(n):
        Image.new("RGB", (400, 600), "navy").save(Path(d) / f"t{i}.jpg")
        g.append({"kod": ["CANCER_SCORPIO_MB_16x24", "LEO_SAGITTARIUS_PW_16x20", "PISCES_TAURUS_MB_11x14"][i],
                  "dosya": str(Path(d) / f"t{i}.jpg"), "variant_id": 101113})
    (Path(d) / "g.json").write_text(json.dumps(g))
    sys.argv = ["x", "uret", str(Path(d) / "g.json"), str(Path(d) / "o")]
    cikis = 0
    try:
        P.main()
    except SystemExit as e:
        cikis = e.code or 1
    f = Path(d) / "o" / "URETIM.json"
    return cikis, (json.loads(f.read_text()) if f.exists() else None), f


def yollar_izinli(s):
    return all(P.izinli(m, urlparse(u).path) for m, u in s.ag if "printify.com/mockup" not in u)


# 1 bilinen-FAIL uclar
s = Sunucu(); sifirla(s)
PID = "a" * 24
for y, yol in (("POST", f"/v1/shops/{P.MAGAZA}/products/{PID}/publish.json"),
               ("POST", f"/v1/shops/{P.MAGAZA}/products/{PID}/publishing_succeeded.json"),
               ("POST", f"/v1/shops/{P.MAGAZA}/products/{PID}/publishing_failed.json"),
               ("POST", f"/v1/shops/{P.MAGAZA}/products/{PID}/unpublish.json"),
               ("POST", f"/v1/shops/{P.MAGAZA}/orders.json"), ("GET", f"/v1/shops/{P.MAGAZA}/orders.json"),
               ("PUT", f"/v1/shops/{P.MAGAZA}/products/{PID}.json"), ("POST", "/v1/shops/999/products.json"),
               ("DELETE", f"/v1/shops/{P.MAGAZA}/products/{'f' * 24}.json"),
               ("GET", f"/v1/shops/{P.MAGAZA}/products/{PID}.json?x=1"), ("GET", f"/V1/shops/{P.MAGAZA}/products.json")):
    once = len(s.ag)
    try:
        P.istek(y, yol, "x")
        k(f"bilinen-FAIL {y} {yol}", False)
    except SystemExit:
        k(f"bilinen-FAIL {y} {yol} -> DUR, istek yok", len(s.ag) == once)

# 2 normal akis (3 urun)
s = Sunucu(); c, r, _ = kos(s, 3)
k("normal: cikis 0", c == 0)
k("normal: 3 urun acildi, 3'u de silindi (dogru id)", len(P.OLUSAN) == 3 and sorted(s.silinen_yol) == sorted(P.OLUSAN) and all(r["silme"][p] == 200 for p in P.OLUSAN))
k("normal: tekil GET 404 ve artik 0", all(r["silme"][f"{p}_get"] == 404 for p in P.OLUSAN) and r["artik_urun"] == [])
k("normal: yabanci urunler duruyor", all(i in s.urun for i in YABANCI))
k("normal: her istek yolu izinli()", yollar_izinli(s))
k("normal: gorsel isteginde Authorization yok", s.yetki and all(a is None for a in s.yetki))
k("normal: izinsiz gorsel host indirilmez", any(m["sonuc"] == "izinsiz host" for m in r["urunler"][0]["mockup"]))
k("normal: anahtar ciktida yok", "SAHTEANAHTAR999" not in json.dumps(r))
k("normal: visible=false ve etiketli baslik gonderildi", len(s.govde) == 3 and all(g["visible"] is False and g["title"].startswith(ETIKET + " ") for g in s.govde))

# 3 POST zaman asimi: yeniden deneme yok, etiketle bulunup silinir
s = Sunucu(post_zaman=True); c, r, _ = kos(s)
k("post zaman asimi: POST urun 1 kez", sum(1 for m, u in s.ag if m == "POST" and u.endswith("/products.json")) == 1)
k("post zaman asimi: cikis != 0", c != 0)
k("post zaman asimi: etiketli urun silindi, artik 0", r["artik_urun"] == [] and len(s.silinen_yol) == 1 and all(i in s.urun for i in YABANCI))

# 4 DELETE 500 -> cikis != 0
s = Sunucu(del500=True); c, r, _ = kos(s)
k("delete 500: cikis != 0, basari False", c != 0 and r["silinen_ve_dogrulanan"] is False)

# 5 liste 502 -> cikis != 0
s = Sunucu(liste502=True); c, r, _ = kos(s)
k("liste 502: cikis != 0, artik DOGRULANAMADI", c != 0 and r["artik_urun"] == "DOGRULANAMADI")

# 6 liste dizi -> URETIM.json yazilir, cikis != 0
s = Sunucu(liste_dizi=True); c, r, f = kos(s)
k("liste dizi: URETIM.json var, cikis != 0", f.exists() and c != 0)

# 7 DELETE 409 -> yeniden denenir
s = Sunucu(del409=True); c, r, _ = kos(s)
k("delete 409: yeniden denendi, cikis 0", c == 0 and len(s.silinen_yol) == 2)

# 8 ana butce dolu -> temizlik yine calisir
eski = P.AZAMI_ISTEK
P.AZAMI_ISTEK = 2
s = Sunucu(); c, r, _ = kos(s)
P.AZAMI_ISTEK = eski
k("butce dolu: cikis != 0 ama urun silindi, artik 0", c != 0 and r["artik_urun"] == [] and r["silinen_ve_dogrulanan"] is True)

# 9 KeyboardInterrupt / genel hata ortasinda silinir
eski_g = P.gorsel_indir
for istisna in (KeyboardInterrupt, RuntimeError):
    def bozuk(u, h, _e=istisna):
        raise _e("sahte")
    P.gorsel_indir = bozuk
    s = Sunucu(); c, r, _ = kos(s)
    k(f"{istisna.__name__}: urun silindi, artik 0, cikis != 0", c != 0 and r["artik_urun"] == [] and len(s.silinen_yol) == 1)
P.gorsel_indir = eski_g

# 10 temizle kipi: yalniz bu etiket
s = Sunucu(); sifirla(s)
s.urun["c" * 24] = f"{ETIKET} PISCES_TAURUS_MB_11x14"
d = tempfile.mkdtemp()
sys.argv = ["x", "temizle", d]
P.main()
t = json.loads((Path(d) / "TEMIZLE.json").read_text())
k("temizle: yalniz bu etiketli urun silindi", s.silinen_yol == ["c" * 24] and t["artik_urun"] == [] and all(i in s.urun for i in YABANCI))

# 11 etiket bicimi
os.environ["PM_ETIKET"] = "PM TASLAK baska"
try:
    P.ortam(); k("bicimsiz etiket DUR", False)
except SystemExit:
    k("bicimsiz etiket DUR", True)
print("SONUC", "HATA " + str(HATA) if HATA else "TAMAM")
sys.exit(1 if HATA else 0)
