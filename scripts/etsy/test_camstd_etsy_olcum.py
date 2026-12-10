#!/usr/bin/env python3
"""camstd_etsy_olcum.py testleri: sahte Etsy + sahte OpenAPI, ag KAPALI. Bilinen PASS + bilinen FAIL.
10 Ara inceleme (ORTA 1-4, DUSUK 5-8): salt okur bekcisi iki katmanda ve main() gercek kosusunda; 404 BILINMIYOR; value_id; count yok
DUR; kota 10 / 9 ve kosu ortasi dusus; is akisi kilit + rclone_kur.sh + deneme no'lu Drive klasoru (kabuk adimi sahte rclone ile kosar).
Calistir: python3 scripts/etsy/test_camstd_etsy_olcum.py"""
import datetime
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
KOK = HERE.parents[1]
sys.path.insert(0, str(HERE))
import etsy_common as ec  # noqa: E402  (requests / ssl, ag kapatilmadan ONCE yuklenir: ssl socket sinifini miras alir)
import salt_okur_bekci as SO  # noqa: E402
import camstd_etsy_olcum as M  # noqa: E402

GERCEK_REQUESTS = ec.requests


def _ag_yok(*a, **k):
    raise RuntimeError("TEST AGI KAPALI")


socket.socket = _ag_yok                     # emsal: scripts/sosyal/test_metricool_yedek.py
socket.create_connection = _ag_yok
socket.getaddrinfo = _ag_yok
urllib.request.urlopen = _ag_yok
for _ad in ("request", "get", "post", "put", "patch", "delete", "head", "options"):
    setattr(GERCEK_REQUESTS, _ad, _ag_yok)   # gercek requests de kapali: testte sahte iletim kullanilmazsa FAIL

sonuc = []


def k(ad, kosul, d=""):
    sonuc.append(bool(kosul)); print(("PASS " if kosul else "FAIL ") + ad + (f" | {d}" if d else ""))


def deg(*c):
    return [{"value_id": i, "name": n} for i, n in c]


MALZ_74 = deg(*[(100 + i, f"M{i}") for i in range(80)], (4001, "Glass"), (4002, "Glass beads"))   # 60'tan sonra: eski kesme yakalayamazdi
PROPS = {74: [{"property_id": 507, "name": "Material", "is_required": False, "possible_values": MALZ_74},
              {"property_id": 200, "name": "Primary color", "possible_values": deg((1219, "Clear"), (2, "Blue"))},
              {"property_id": 46803063641, "name": "Occasion", "possible_values": deg((12, "Anniversary"))},
              {"property_id": 999, "name": "Style", "possible_values": deg((4001, "Glass"), (5, "Modern"))}],   # Material disi 'Glass' sayilmaz
         69: [{"property_id": 507, "name": "Material", "possible_values": deg((53, "Acrylic"), (54, "Wood"))},
              {"property_id": 200, "name": "Primary color", "possible_values": deg((2, "Blue"), (1214, "Gold"))},
              {"property_id": 46803063641, "name": "Occasion", "possible_values": deg((12, "Anniversary"))}]}
AGAC = [{"id": 1, "name": "Home", "children": [{"id": 74, "name": "Awards", "children": []},
                                                 {"id": 69, "name": "Figurines", "children": []},
                                                 {"id": 1799, "name": "Standees", "children": []}]}]
OAS_TAM = {"paths": dict({f"/p{i}": {"get": {"operationId": f"op{i}"}} for i in range(60)},
                         **{"/v3/application/shops/{shop_id}/production-partners": {"get": {"operationId": "getShopProductionPartners"}}})}
ORTAK = [{"production_partner_id": 5817638, "partner_name": "Printify", "location": "USA"}]


def kopya(o):
    return json.loads(json.dumps(o))


def yanit_ver(yol, params, props, kesik=False, ortak="var", sayisiz=None):
    """Sahte Etsy yaniti (yol API kokune goreli). ortak: var | bos | 404 (None). sayisiz: props | ilan -> count alani yok."""
    if yol == "/seller-taxonomy/nodes":
        return {"count": 1, "results": AGAC}
    m = re.fullmatch(r"/seller-taxonomy/nodes/(\d+)/properties", yol)
    if m:
        r = props[int(m.group(1))]
        return {"results": r} if sayisiz == "props" else {"count": len(r) + (1 if kesik else 0), "results": r}
    if yol == "/listings/active":
        t = int(params["taxonomy_id"])
        n = {69: 5000, 1799: 800}[t] // (1 if "keywords" not in params else 10)
        d = {"count": n, "results": [{"title": f"T{t}-{i}"} for i in range(min(int(params["limit"]), n))]}
        if sayisiz == "ilan":
            d.pop("count")
        return d
    if yol == "/shops/1/production-partners":
        return None if ortak == "404" else {"count": 0 if ortak == "bos" else 1, "results": [] if ortak == "bos" else ORTAK}
    raise AssertionError(yol)


class Sahte:
    def __init__(self, kalan=4000, props=None, kesik=False, kalan_dizi=None, ortak="var", sayisiz=None):
        self.remaining, self.calls, self.cagri, self.props, self.kesik = kalan, 0, [], props or PROPS, kesik
        self.kalan_dizi, self.ortak, self.sayisiz = kalan_dizi, ortak, sayisiz

    def get(self, yol, params=None, ok404=False):
        self.calls += 1; self.cagri.append((yol, dict(params or {})))
        if self.kalan_dizi:
            self.remaining = self.kalan_dizi[min(self.calls, len(self.kalan_dizi)) - 1]
        d = yanit_ver(yol, params, self.props, self.kesik, self.ortak, self.sayisiz)
        if d is None and not ok404:
            raise SystemExit(f"HATA: GET {yol} -> 404")
        return d


def kos(api, oas=lambda: OAS_TAM):
    with tempfile.TemporaryDirectory() as d:
        s = M.calis(api, "1", d, oas_yukle=oas)
        return s, (Path(d) / "CAMSTD_OLCUM.json").exists() and (Path(d) / "OZET.md").exists()


def dur(ad, f, beklenen):
    try:
        f(); k(ad, False, "DUR gelmedi")
    except SystemExit as e:
        k(ad, beklenen in str(e), str(e)[:90])


# --- bilinen PASS
api = Sahte()
s, dosya = kos(api)
k("A1 Glass value_id 60. degerden sonra bile bulunur (tam liste, kesme yok)", s["malzeme"]["cam"]["bulunan"] == [(507, "Material", 4001, "Glass")],
  str(s["malzeme"]["cam"]["bulunan"]))
k("A2 'Glass beads' tam ad eslesmesi sayilmaz", all(x[3] == "Glass" for x in s["malzeme"]["cam"]["bulunan"]))
k("A3 standee Acrylic 53 bulunur", s["malzeme"]["standee"]["bulunan"] == [(507, "Material", 53, "Acrylic")])
k("A4 karar degerleri ad uyar (cam 2, standee 4)", [x["ad_uyar"] for x in s["karar_deger"]["cam"]] == [True, True]
  and [x["ad_uyar"] for x in s["karar_deger"]["standee"]] == [True] * 4)
k("A5 ilan sayilari 69 / 1799 (toplam + anahtar)", s["ilan_sayisi"] == {
    "69": dict(toplam=5000, anahtar="acrylic standee", anahtar_sayi=500, ornek_baslik=[f"T69-{i}" for i in range(25)]),
    "1799": dict(toplam=800, anahtar="acrylic standee", anahtar_sayi=80, ornek_baslik=[f"T1799-{i}" for i in range(25)])})
k("A6 OAS: yalniz GET ucu -> olusturma ucu YOK (okundu)", s["oas"]["okundu"] and s["oas"]["olusturma_var"] is False
  and [u["yontem"] for u in s["oas"]["uclar"]] == ["GET"])
k("A7 dugumler yaprak ve yolu var", all(v["yaprak"] for v in s["dugum"].values()) and s["dugum"]["1799"]["yol"] == "Home > Standees")
k("A8 yalniz beklenen GET yollari; istek sayisi 8", api.calls == 8 and {y for y, _ in api.cagri} == {
    "/seller-taxonomy/nodes", "/seller-taxonomy/nodes/74/properties", "/seller-taxonomy/nodes/69/properties", "/listings/active",
    "/shops/1/production-partners"}, str(api.calls))
k("A9 cikti dosyalari yazildi", dosya)
k("A11 ciktidaki nitelik deger listesi TAM (Material 82 deger; 1248 kuru kosudaki 60 kesmesi yok)",
  [len(n["degerler"]) for n in s["nitelik"]["cam"] if n["ad"] == "Material"] == [82])
k("A10 listings/active taxonomy_id filtresiyle", all(p.get("taxonomy_id") in (69, 1799) for y, p in api.cagri if y == "/listings/active"))
k("A12 magaza ortaklari okunur (liste)", s["magaza_ortak"] == [dict(production_partner_id=5817638, partner_name="Printify", location="USA")])
# OAS'ta olusturma ucu varsa bildirilir
oas_post = kopya(OAS_TAM)
oas_post["paths"]["/v3/application/shops/{shop_id}/production-partners"]["post"] = {"operationId": "createShopProductionPartner"}
s, _ = kos(Sahte(), lambda: oas_post)
k("B1 OAS'ta POST production-partners -> olusturma ucu VAR", s["oas"]["olusturma_var"] is True
  and s["oas"]["olusturma_ucu"] == [dict(yontem="POST", yol="/v3/application/shops/{shop_id}/production-partners", op="createShopProductionPartner")])
oas_op = {"paths": dict(OAS_TAM["paths"], **{"/v3/application/partners": {"put": {"operationId": "updateProductionPartner"}}})}
s, _ = kos(Sahte(), lambda: oas_op)
k("B2 yol adinda gecmese de operationId ProductionPartner ile yakalanir", s["oas"]["olusturma_var"] is True)
# karar degeri yanlis adla -> ad_uyar False (sessiz gecmez)
P2 = {int(a): b for a, b in kopya({str(a): b for a, b in PROPS.items()}).items()}
P2[69][1]["possible_values"] = deg((2, "Blue"), (1214, "Silver"))
s, _ = kos(Sahte(props=P2))
k("B3 Gold 1214 baska adla -> ad_uyar False", [x["ad_uyar"] for x in s["karar_deger"]["standee"]] == [True, True, False, True])
P3 = {74: [p for p in PROPS[74] if p["name"] != "Material"], 69: PROPS[69]}
s, _ = kos(Sahte(props=P3))
k("B4 Material niteligi yoksa Glass 'bulunan' bos (YOK)", s["malzeme"]["cam"]["bulunan"] == [] and s["malzeme"]["cam"]["material_niteligi"] == [])
# inceleme ORTA 4: ayni ad BASKA value_id ile -> karar id'si bulunmaz (ad eslesmesi id'nin yerine gecmez)
P4 = {int(a): b for a, b in kopya({str(a): b for a, b in PROPS.items()}).items()}
P4[69][1]["possible_values"] = deg((2, "Blue"), (9999, "Gold"))
s, _ = kos(Sahte(props=P4))
g = s["karar_deger"]["standee"][2]
k("B5 Gold baska id'de (9999) -> karar 1214 bulunan bos, ad_uyar False", g["value_id"] == 1214 and g["bulunan"] == [] and g["ad_uyar"] is False,
  str(g))
k("B6 ayni kosuda dogru id'li degerler yine bulunur (Blue 2)", s["karar_deger"]["standee"][1]["bulunan"] == [(200, "Primary color", "Blue")])


# --- inceleme ORTA 3: production-partners 404 -> BILINMIYOR (bos liste DEGIL), cikti yazilir, sonra DUR
def kos_dizin(api):
    d = tempfile.mkdtemp()
    try:
        M.calis(api, "1", d, oas_yukle=lambda: OAS_TAM); hata = None
    except SystemExit as e:
        hata = str(e)
    oz = (Path(d) / "OZET.md").read_text(encoding="utf-8") if (Path(d) / "OZET.md").exists() else ""
    js = json.loads((Path(d) / "CAMSTD_OLCUM.json").read_text(encoding="utf-8")) if (Path(d) / "CAMSTD_OLCUM.json").exists() else None
    shutil.rmtree(d, ignore_errors=True)
    return hata, oz, js


hata, oz, js = kos_dizin(Sahte(ortak="404"))
k("C1 404 -> DUR 'BILINMIYOR' (cikti yazildiktan sonra)", hata is not None and "BILINMIYOR" in hata and js is not None, str(hata))
k("C2 404 -> JSON magaza_ortak null, OZET 'BILINMIYOR (production-partners 404)'",
  js is not None and js["magaza_ortak"] is None and "magaza ortaklari: BILINMIYOR (production-partners 404)" in oz)
hata, oz, js = kos_dizin(Sahte(ortak="bos"))
k("C3 gercek bos liste -> [] ve DUR yok (404'ten ayirt edilir)", hata is None and js["magaza_ortak"] == [] and "magaza ortaklari: []" in oz,
  str(hata))

# --- bilinen FAIL
dur("F1 kota < 10 DUR", lambda: kos(Sahte(kalan=5)), "kota")
dur("F2 nitelik listesi kesik (count != sonuc) DUR", lambda: kos(Sahte(kesik=True)), "kesik okuma")


def oas_hata():
    raise OSError("ag yok")


dur("F3 OAS okunamazsa 'yok' denmez: BILINMIYOR + DUR", lambda: kos(Sahte(), oas_hata), "BILINMIYOR")
dur("F4 eksik OAS (yol < 50) DUR", lambda: kos(Sahte(), lambda: {"paths": {"/a": {"get": {}}}}), "BILINMIYOR")
dur("F5 gercek OAS cagrisi ag kapali -> DUR (test aga cikmaz)", lambda: kos(Sahte(), M.oas_oku), "BILINMIYOR")
AG2 = [{"id": 1, "name": "Home", "children": [{"id": 74, "name": "A", "children": []}]}]


class SahteAgac(Sahte):
    def get(self, yol, params=None, ok404=False):
        if yol == "/seller-taxonomy/nodes":
            self.calls += 1; return {"count": 1, "results": AG2}
        return super().get(yol, params, ok404)


dur("F6 taxonomy agacta yoksa DUR", lambda: kos(SahteAgac()), "agacta yok")
# inceleme DUSUK 6: count yoksa kesiklik olculemez -> DUR ("YOK" denmez)
dur("F7 nitelik yanitinda count yok -> DUR", lambda: kos(Sahte(sayisiz="props")), "count yok")
dur("F8 listings/active yanitinda count yok -> DUR", lambda: kos(Sahte(sayisiz="ilan")), "count yok")
# inceleme DUSUK 7: kota tabani 10 (sinir), 9 DUR, kosu ortasinda dusus DUR
api = Sahte(kalan=10)
try:
    kos(api); k("K1 kalan tam 10 -> kosu biter (taban 10, '<')", api.calls == 8, str(api.calls))
except SystemExit as e:
    k("K1 kalan tam 10 -> kosu biter (taban 10, '<')", False, str(e)[:90])
dur("K2 kalan 9 -> DUR", lambda: kos(Sahte(kalan=9)), "kota 9 < 10")
api = Sahte(kalan_dizi=[4000, 4000, 9])
dur("K3 kosu ortasinda (3. istek) kalan 9 -> DUR", lambda: kos(api), "kota 9 < 10")
k("K4 dususten sonra yeni istek yok (3 istekte durdu)", api.calls == 3, str(api.calls))


# --- inceleme ORTA 1-2: salt okur bekcisi GERCEKTEN calisir (metin aramasi degil)
class Yanit:
    def __init__(self, kod, govde):
        self.status_code, self._g = kod, govde
        self.headers = {"x-remaining-today": "4000"}
        self.text = json.dumps(govde)[:300]

    def json(self):
        return self._g


class SahteIletim:
    """requests yerine: Etsy API'ye giden her istegi kaydeder ve sahte Etsy yanitini verir."""
    def __init__(self, ortak="var"):
        self.kayit, self.ortak = [], ortak

    def request(self, method, url, params=None, **kw):
        self.kayit.append((str(method).upper(), url))
        yol = url[len(ec.API):]
        if str(method).upper() != "GET":
            return Yanit(201, {})
        d = yanit_ver(yol, params or {}, PROPS, ortak=self.ortak)
        return Yanit(404, {"error": "yok"}) if d is None else Yanit(200, d)

    def get(self, url, *a, **kw):
        return self.request("GET", url, *a, **kw)

    def post(self, url, *a, **kw):
        self.kayit.append(("POST", url))
        if url == ec.TOKEN_URL:
            return Yanit(200, {"access_token": "yeni-a", "refresh_token": "yeni-r", "expires_in": 3600})
        return Yanit(201, {})

    def put(self, url, *a, **kw):
        self.kayit.append(("PUT", url)); return Yanit(200, {})

    def patch(self, url, *a, **kw):
        self.kayit.append(("PATCH", url)); return Yanit(200, {})

    def delete(self, url, *a, **kw):
        self.kayit.append(("DELETE", url)); return Yanit(200, {})

    def Session(self):
        self.kayit.append(("SESSION", "")); return self


def yasak(f):
    try:
        f(); return False
    except SystemExit as e:
        return "YASAK (salt okuma)" in str(e)


def token_dosyasi(d, taze=True):
    t = datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=0 if taze else 5)
    p = Path(d) / "ETSY_TOKEN.json"
    p.write_text(json.dumps(dict(keystring="k", shared_secret="s", refresh_token="r", access_token="a",
                                 obtained_at=t.strftime("%Y-%m-%d %H:%M:%S"), expires_in=3600)), encoding="utf-8")
    return p


SALDIRI = [("api.post", lambda a: a.post("/shops/1/listings", {"x": 1})),
           ("api.delete", lambda a: a.delete("/shops/1/listings/5")),
           ("api.put_json", lambda a: a.put_json("/listings/5/inventory", {})),
           ("api.patch", lambda a: a.patch("/shops/1/listings/5", {"title": "x"})),
           ("api.post_json", lambda a: a.post_json("/shops/1/x", {})),
           ("api.post_file", lambda a: a.post_file("/shops/1/listings/5/images", {"image": ("a.jpg", None)})),
           ("api._call DELETE", lambda a: a._call("DELETE", "/shops/1/listings/5"))]


# G1: katman 1 (SaltOkur sinifi) TEK BASINA, ham sahte iletimle: GET disi hicbir istek iletime ulasmaz
il = SahteIletim(); ec.requests = il
S1 = SO.salt_okur_sinif(ec.Etsy)
with tempfile.TemporaryDirectory() as d:
    a1 = S1(ec.TokenStore(str(token_dosyasi(d)), "k", "s")); a1.pace = 0
    for ad, f in SALDIRI:
        k(f"G1 katman 1 (SaltOkur) {ad} -> YASAK", yasak(lambda: f(a1)))
    g_ok = a1.get("/seller-taxonomy/nodes") is not None
k("G1 katman 1: GET calisir, iletime GET disi istek ULASMADI", g_ok and [m for m, _ in il.kayit] == ["GET"], str(il.kayit))

# G2: katman 2 (requests bekcisi) TEK BASINA
il = SahteIletim(); B = SO.SaltOkurIstek(il, ec.TOKEN_URL)
for ad, f in [("request POST", lambda: B.request("POST", ec.API + "/x")), ("request DELETE", lambda: B.request("delete", ec.API + "/x")),
              ("post API", lambda: B.post(ec.API + "/shops/1/listings")), ("put", lambda: B.put(ec.API + "/x")),
              ("patch", lambda: B.patch(ec.API + "/x")), ("delete", lambda: B.delete(ec.API + "/x")), ("Session", lambda: B.Session())]:
    k(f"G2 katman 2 (requests bekcisi) {ad} -> YASAK", yasak(f))
B.get(ec.API + "/seller-taxonomy/nodes"); B.request("GET", ec.API + "/seller-taxonomy/nodes"); B.post(ec.TOKEN_URL)
k("G2 katman 2: GET ve token yenileme POST'u gecer, baska istek ULASMADI",
  il.kayit == [("GET", ec.API + "/seller-taxonomy/nodes")] * 2 + [("POST", ec.TOKEN_URL)], str(il.kayit))


# G3-G6: main() GERCEK kosusu (sahte iletim + sahte token dosyasi + sahte OAS)
def main_kos(saldiri=None, taze=True, ortak="var"):
    il = SahteIletim(ortak); ec.requests = il
    eski_argv, eski_calis, eski_oas, eski_env = sys.argv, M.calis, M.oas_oku, dict(os.environ)
    d = tempfile.mkdtemp()
    sonuc_ = dict(hata=None, saldiri={}, api=None)
    try:
        tok = token_dosyasi(d, taze)
        os.environ.update(ETSY_API_KEY="k", ETSY_SHARED_SECRET="s", ETSY_SHOP_ID="1", TOKEN_FILE=str(tok))
        sys.argv = ["camstd_etsy_olcum.py", "--out", str(Path(d) / "_out")]
        M.oas_oku = lambda: OAS_TAM
        if saldiri:
            def calis_saldir(api, shop, out, oas_yukle=None):
                sonuc_["api"] = api; api.pace = 0
                api.get("/seller-taxonomy/nodes")
                for ad, f in saldiri:
                    sonuc_["saldiri"][ad] = yasak(lambda: f(api))
            M.calis = calis_saldir
        try:
            M.main()
        except SystemExit as e:
            sonuc_["hata"] = str(e)
        sonuc_["cikti"] = (Path(d) / "_out" / "CAMSTD_OLCUM.json").exists()
        sonuc_["bekci"] = isinstance(ec.requests, SO.SaltOkurIstek)
    finally:
        sys.argv, M.calis, M.oas_oku = eski_argv, eski_calis, eski_oas
        os.environ.clear(); os.environ.update(eski_env)
        shutil.rmtree(d, ignore_errors=True)
        ec.requests = GERCEK_REQUESTS
    sonuc_["kayit"] = il.kayit
    return sonuc_


r = main_kos()
k("G3 main() gercek kosu: cikti yazildi, DUR yok", r["hata"] is None and r["cikti"], str(r["hata"]))
k("G3 main() iletimde yalniz Etsy API GET (8 istek)", len(r["kayit"]) == 8 and all(m == "GET" and u.startswith(ec.API) for m, u in r["kayit"]),
  str(r["kayit"][:3]))
k("G3 main() bekciyi takti (etsy_common.requests = SaltOkurIstek)", r["bekci"])
DOGRUDAN = [("requests.post API", lambda a: ec.requests.post(ec.API + "/shops/1/listings", data={})),
            ("requests.request PUT", lambda a: ec.requests.request("PUT", ec.API + "/listings/5")),
            ("requests.delete", lambda a: ec.requests.delete(ec.API + "/listings/5")),
            ("requests.Session", lambda a: ec.requests.Session())]
r = main_kos(saldiri=SALDIRI + DOGRUDAN)
for ad, _ in SALDIRI + DOGRUDAN:
    k(f"G4 main() icinde {ad} -> YASAK", r["saldiri"].get(ad) is True, str(r["saldiri"].get(ad)))
k("G4 main() saldiri kosusunda iletime GET disi istek ULASMADI", [m for m, _ in r["kayit"]] == ["GET"], str(r["kayit"]))
r = main_kos(taze=False)
k("G5 main() suresi dolmus token: yenileme POST'u (TOKEN_URL) gecer, kosu biter", r["hata"] is None and r["cikti"]
  and r["kayit"][0] == ("POST", ec.TOKEN_URL) and all(m == "GET" for m, _ in r["kayit"][1:]), str(r["kayit"][:2]))
r = main_kos(ortak="404")
k("G6 main() production-partners 404 -> cikti yazilir, DUR BILINMIYOR", r["cikti"] and "BILINMIYOR" in str(r["hata"]), str(r["hata"]))

# --- statik: betikte yazma yok
kod = (HERE / "camstd_etsy_olcum.py").read_text(encoding="utf-8")
yazma = re.findall(r"\.(patch|put|post|delete|post_json|put_json|post_file)\(|requests\.|import requests|method=", kod)
k("S1 betikte yazma metodu yok", not yazma, str(yazma))
k("S2 bilinen FAIL: yazma iceren sahte kod yakalanir", bool(re.findall(r"\.(patch|put|post|delete|post_json|put_json|post_file)\(", "api.put_json('/x', {})")))
url = re.findall(r"urlopen\(([^,)]+)", kod)
k("S3 tek dis HTTP: urlopen(OAS) (GET, sabit adres)", url == ["OAS"], str(url))

# --- inceleme DUSUK 5 / 8: is akisi
import yaml  # noqa: E402

YML = KOK / ".github/workflows/camstd-etsy-olcum.yml"
ymt = YML.read_text(encoding="utf-8")
wf = yaml.safe_load(ymt)
adimlar = wf["jobs"]["olc"]["steps"]


def adim_bul(kosul):
    return [i for i, a in enumerate(adimlar) if kosul(a)]


kilit = adim_bul(lambda a: str(a.get("run") or "").strip() == "python3 scripts/etsy/kilit_bekle.py")
token = adim_bul(lambda a: bool(re.search(r'rclone copyto "?gdrive:ASTROLOVE/TEMP/ETSY_TOKEN\.json"? _work/ETSY_TOKEN\.json', str(a.get("run") or ""))))
calis_ = adim_bul(lambda a: "scripts/etsy/camstd_etsy_olcum.py" in str(a.get("run") or "") and "test_" not in str(a.get("run") or ""))
k("W1 kilit adimi tek, GH_TOKEN github.token ile", len(kilit) == 1 and (adimlar[kilit[0]].get("env") or {}).get("GH_TOKEN") == "${{ github.token }}",
  str(kilit))
k("W2 kilit token indirmeden ve Etsy kosusundan ONCE", len(kilit) == 1 and len(token) == 1 and len(calis_) == 1 and kilit[0] < token[0] < calis_[0],
  f"{kilit} {token} {calis_}")
k("W3 permissions actions: read (kilit_bekle kosu listesi)", (wf.get("permissions") or {}).get("actions") == "read")
rclone = adim_bul(lambda a: "bash scripts/rclone_kur.sh" in str(a.get("run") or ""))
k("W4 rclone yalniz rclone_kur.sh ile (sabit surum + SHA256); install.sh / curl yok",
  len(rclone) == 1 and rclone[0] < token[0] if token else False)
k("W5 surumsuz rclone kurulumu yok", not re.search(r"rclone\.org/install\.sh|curl[^\n]*rclone|apt(-get)? install[^\n]*rclone", ymt))
k("W6 concurrency kullanilmaz (bekleyen kosuyu iptal eder)", "concurrency" not in wf and "concurrency" not in wf["jobs"]["olc"])
son = adim_bul(lambda a: "ETSY_OLCUM_" in str(a.get("run") or ""))


def son_adim_kos(run_id, deneme):
    """Son adimin kabugunu sahte rclone + sahte python3 ile kosar (bash -e, is akisi varsayilani). -> (rc, rclone cagrilari)."""
    with tempfile.TemporaryDirectory() as d:
        b = Path(d) / "bin"; b.mkdir()
        (b / "rclone").write_text('#!/bin/bash\necho "$@" >> "$RLOG"\n', encoding="utf-8", newline="\n")
        (b / "python3").write_text("#!/bin/bash\nexit 0\n", encoding="utf-8", newline="\n")
        for f in b.iterdir():
            f.chmod(0o755)
        (Path(d) / "_out").mkdir(); (Path(d) / "_out" / "OZET.md").write_text("x", encoding="utf-8")
        sb = str(b) if os.name != "nt" else "/" + str(b)[0].lower() + str(b)[2:].replace("\\", "/")   # Git Bash yolu
        env = dict(os.environ, SAHTE_BIN=sb, RLOG=str(Path(d) / "rlog"), GITHUB_RUN_ID=run_id, GITHUB_RUN_ATTEMPT=deneme)
        p = subprocess.run([shutil.which("bash") or "bash", "-e", "-c", 'export PATH="$SAHTE_BIN:$PATH"\n' + adimlar[son[0]]["run"]],
                           cwd=d, env=env, capture_output=True, text=True)
        rl = (Path(d) / "rlog").read_text(encoding="utf-8").splitlines() if (Path(d) / "rlog").exists() else []
        return p.returncode, rl


if len(son) == 1:
    rc, rl = son_adim_kos("123", "2")
    k("W7 Drive klasoru deneme no'lu: ETSY_OLCUM_123_2 (yeniden denemede ezilmez)", rc == 0 and any(
        x == "copy _out gdrive:ASTROLOVE/TEMP/CAM_STD_20261209/ETSY_OLCUM_123_2 -q" for x in rl), f"rc {rc} {rl}")
    rc2, rl2 = son_adim_kos("123", "1")
    k("W8 deneme 1 ve 2 farkli klasor", rc2 == 0 and any("ETSY_OLCUM_123_1 " in x for x in rl2) and not any("ETSY_OLCUM_123_1" in x for x in rl))
    rc3, rl3 = son_adim_kos("123", "")
    k("W9 bos GITHUB_RUN_ATTEMPT -> DUR, Drive'a yazim yok", rc3 != 0 and not any(x.startswith("copy ") for x in rl3), f"rc {rc3} {rl3}")
else:
    k("W7 son adim bulunamadi", False, str(son))
print(f"\n{sum(sonuc)}/{len(sonuc)} PASS"); sys.exit(0 if all(sonuc) else 1)
