#!/usr/bin/env python3
"""camstd_etsy_olcum.py testleri: sahte Etsy + sahte OpenAPI, ag KAPALI. Bilinen PASS + bilinen FAIL.
Calistir: python3 scripts/etsy/test_camstd_etsy_olcum.py"""
import json
import re
import socket
import sys
import tempfile
import urllib.request
from pathlib import Path


def _ag_yok(*a, **k):
    raise RuntimeError("TEST AGI KAPALI")


socket.socket = _ag_yok                     # emsal: scripts/sosyal/test_metricool_yedek.py
socket.create_connection = _ag_yok
socket.getaddrinfo = _ag_yok
urllib.request.urlopen = _ag_yok

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import camstd_etsy_olcum as M  # noqa: E402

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


class Sahte:
    def __init__(self, kalan=4000, props=None, kesik=False):
        self.remaining, self.calls, self.cagri, self.props, self.kesik = kalan, 0, [], props or PROPS, kesik

    def get(self, yol, params=None, ok404=False):
        self.calls += 1; self.cagri.append((yol, dict(params or {})))
        if yol == "/seller-taxonomy/nodes":
            return {"count": 1, "results": AGAC}
        m = re.fullmatch(r"/seller-taxonomy/nodes/(\d+)/properties", yol)
        if m:
            r = self.props[int(m.group(1))]
            return {"count": len(r) + (1 if self.kesik else 0), "results": r}
        if yol == "/listings/active":
            t = params["taxonomy_id"]
            n = {69: 5000, 1799: 800}[t] // (1 if "keywords" not in params else 10)
            return {"count": n, "results": [{"title": f"T{t}-{i}"} for i in range(min(params["limit"], n))]}
        if yol == "/shops/1/production-partners":
            return {"count": 1, "results": [{"production_partner_id": 5817638, "partner_name": "Printify", "location": "USA"}]}
        raise AssertionError(yol)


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
# OAS'ta olusturma ucu varsa bildirilir
oas_post = json.loads(json.dumps(OAS_TAM))
oas_post["paths"]["/v3/application/shops/{shop_id}/production-partners"]["post"] = {"operationId": "createShopProductionPartner"}
s, _ = kos(Sahte(), lambda: oas_post)
k("B1 OAS'ta POST production-partners -> olusturma ucu VAR", s["oas"]["olusturma_var"] is True
  and s["oas"]["olusturma_ucu"] == [dict(yontem="POST", yol="/v3/application/shops/{shop_id}/production-partners", op="createShopProductionPartner")])
oas_op = {"paths": dict(OAS_TAM["paths"], **{"/v3/application/partners": {"put": {"operationId": "updateProductionPartner"}}})}
s, _ = kos(Sahte(), lambda: oas_op)
k("B2 yol adinda gecmese de operationId ProductionPartner ile yakalanir", s["oas"]["olusturma_var"] is True)
# karar degeri yanlis adla -> ad_uyar False (sessiz gecmez)
P2 = json.loads(json.dumps({str(a): b for a, b in PROPS.items()})); P2 = {int(a): b for a, b in P2.items()}
P2[69][1]["possible_values"] = deg((2, "Blue"), (1214, "Silver"))
s, _ = kos(Sahte(props=P2))
k("B3 Gold 1214 baska adla -> ad_uyar False", [x["ad_uyar"] for x in s["karar_deger"]["standee"]] == [True, True, False, True])
P3 = {74: [p for p in PROPS[74] if p["name"] != "Material"], 69: PROPS[69]}
s, _ = kos(Sahte(props=P3))
k("B4 Material niteligi yoksa Glass 'bulunan' bos (YOK)", s["malzeme"]["cam"]["bulunan"] == [] and s["malzeme"]["cam"]["material_niteligi"] == [])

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

# --- statik: yazma yok
kod = (HERE / "camstd_etsy_olcum.py").read_text(encoding="utf-8")
yazma = re.findall(r"\.(patch|put|post|delete|post_json|put_json|post_file)\(|requests\.|import requests|method=", kod)
k("S1 betikte yazma metodu yok", not yazma, str(yazma))
k("S2 bilinen FAIL: yazma iceren sahte kod yakalanir", bool(re.findall(r"\.(patch|put|post|delete|post_json|put_json|post_file)\(", "api.put_json('/x', {})")))
url = re.findall(r"urlopen\(([^,)]+)", kod)
k("S3 tek dis HTTP: urlopen(OAS) (GET, sabit adres)", url == ["OAS"], str(url))
k("S4 main SaltOkur: GET disi cagri DUR", 'if method != "GET":' in kod and "raise SystemExit(f\"YASAK" in kod)
print(f"\n{sum(sonuc)}/{len(sonuc)} PASS"); sys.exit(0 if all(sonuc) else 1)
