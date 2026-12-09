#!/usr/bin/env python3
"""dijital_materials testleri: SAHTE Etsy (requests.request taklit), ag YOK, sir YOK. Cikis kodu 0 = hepsi PASS.
A kilit: izinli disi her yazma YASAK  B oku modu yazmaz  C yaz: Paper silinir, geri okuma TAMAM  D beklenmeyen deger ATLA
E sunucu baska alani bozarsa FARK + DUR  F Paper baska adli nitelikte -> DUR  G kota kapisi  H zaten temiz
I mutasyonlar: kilit / karsilastirma / deger kontrolu bozulunca ilgili test KIRILMALI."""
import copy
import importlib
import json
import socket
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import etsy_common as E  # noqa: E402
import dijital_materials as M  # noqa: E402


def _ag_yok(*a, **kw):
    raise AssertionError("TEST AGI: gercek ag baglantisi denendi")


socket.socket.connect = _ag_yok
socket.create_connection = _ag_yok

sonuc = []


def k(ad, kosul, d=""):
    sonuc.append(bool(kosul)); print(("PASS " if kosul else "FAIL ") + ad + (f" | {d}" if d else ""))


class Yanit:
    def __init__(self, j, kod=200, rem="500"):
        self._j, self.status_code, self.headers, self.text = j, kod, {"x-remaining-today": rem}, json.dumps(j)

    def json(self):
        return self._j


def ilan(lid):
    return {"listing_id": int(lid), "title": f"T{lid}", "description": "D", "tags": ["a", "b"], "state": "active",
            "price": {"amount": 990, "divisor": 100}, "quantity": 998, "when_made": "made_to_order", "who_made": "i_did",
            "is_supply": False, "listing_type": "download", "taxonomy_id": 1, "shop_section_id": 5, "materials": [],
            "description_en": "x"}


MAT = {"property_id": 507, "property_name": "Materials", "scale_id": None, "value_ids": [1], "values": ["Paper"]}
ROOM = {"property_id": 900, "property_name": "Room", "scale_id": None, "value_ids": [2, 3], "values": ["Bedroom", "Living room"]}


class Sunucu:
    def __init__(self, props=None, bozan=None, rem="500"):
        self.L = {lid: ilan(lid) for lid in M.HEDEF_22}
        self.P = {lid: copy.deepcopy(props if props is not None else [MAT, ROOM]) for lid in M.HEDEF_22}
        self.yazimlar, self.bozan, self.rem, self.geri_okuma_patlat = [], bozan, rem, False

    def istek(self, method, url, **kw):
        yol = url.replace(E.API, "")
        m = method.upper()
        if m == "GET" and E.re.fullmatch(r"/shops/\d+", yol):
            return Yanit({"shop_id": 55}, rem=self.rem)
        ml = E.re.fullmatch(r"/listings/(\d+)", yol)
        if m == "GET" and ml:
            if self.geri_okuma_patlat and self.yazimlar:
                return Yanit({"error": "x"}, 400, self.rem)
            return Yanit(copy.deepcopy(self.L[ml.group(1)]), rem=self.rem)
        mm = E.re.fullmatch(r"/shops/\d+/listings/(\d+)(/properties(?:/(\d+))?)?", yol)
        if not mm or not mm.group(2):
            return Yanit({"error": "yok"}, 404, self.rem)
        lid, pr, pid = mm.group(1), mm.group(2), mm.group(3)
        if m == "GET" and pr and not pid:
            return Yanit({"count": len(self.P[lid]), "results": copy.deepcopy(self.P[lid])}, rem=self.rem)
        if m == "DELETE" and pid:
            self.yazimlar.append((m, yol))
            self.yedek_vardi = (Path(self.out) / "yedek" / f"{lid}.json").exists() if getattr(self, "out", None) else None
            self.P[lid] = [p for p in self.P[lid] if str(p["property_id"]) != pid]
            if self.bozan:
                self.bozan(self, lid)
            return Yanit({}, 204, self.rem)
        self.yazimlar.append((m, yol))
        return Yanit({}, 200, self.rem)


class Depo:
    access_token, api_key_header = "t", "k"

    def refresh(self):
        pass

    def needs_refresh(self):
        return False


def api_kur(sun, mod=M):
    a = mod.Kilitli(Depo()); a.pace = 0
    E.requests.request = lambda method, url, **kw: sun.istek(method, url, **kw)
    return a


def calisir(f):
    try:
        f(); return "gecti"
    except SystemExit as e:
        return "DUR:" + str(e)[:80]


tmp = Path(tempfile.mkdtemp())

# A kilit
sun = Sunucu(); a = api_kur(sun)
k("A1 PATCH ilan YASAK", calisir(lambda: a.patch("/shops/55/listings/4633970241", {"title": "x"})).startswith("DUR:YASAK"))
k("A2 izinsiz DELETE property YASAK", calisir(lambda: a.delete("/shops/55/listings/4633970241/properties/507")).startswith("DUR:YASAK"))
k("A3 hedef disi ilan DELETE YASAK (izin verilse bile)",
  (setattr(a, "izinli", frozenset({("4633944784", "507")})) or True)
  and calisir(lambda: a.delete("/shops/55/listings/4633944784/properties/507")).startswith("DUR:YASAK"))
a.izinli = frozenset()
k("A4 PUT property YASAK", calisir(lambda: a.put("/shops/55/listings/4633970241/properties/507", {"values": "x"})).startswith("DUR:YASAK"))
k("A5 hicbir yazim sunucuya gitmedi", sun.yazimlar == [])

# B oku
sun = Sunucu(); a = api_kur(sun)
s = M.calistir(a, "55", yaz=False, out=str(tmp / "B"))
k("B1 oku: 22 satir OKUNDU_YAZILACAK", len(s) == 22 and all(r["durum"] == "OKUNDU_YAZILACAK" for r in s))
k("B2 oku: yazim yok", sun.yazimlar == [])
k("B4 oku 22/22 -> basarili", M.basarili(s, False))
k("B5 yedek: 22 dosya, value_ids dahil", len(list((tmp / "B" / "yedek").glob("*.json"))) == 22
  and json.loads((tmp / "B" / "yedek" / "4633970241.json").read_text())["properties"][0]["value_ids"] == [1])
k("B3 SONUC.csv + ozet.json yazildi", (tmp / "B" / "SONUC.csv").exists() and json.loads((tmp / "B" / "ozet.json").read_text())["ozet"] == {"OKUNDU_YAZILACAK": 22})

# C yaz pilot + hepsi
sun = Sunucu(); sun.out = str(tmp / "C1"); a = api_kur(sun)
s = M.calistir(a, "55", yaz=True, en_fazla=1, out=str(tmp / "C1"))
k("C0 yedek DELETE'ten once yazildi", sun.yedek_vardi is True)
k("C1 pilot: yalniz 1 ilan, 1 DELETE", len(s) == 1 and sun.yazimlar == [("DELETE", "/shops/55/listings/4633970241/properties/507")])
k("C2 pilot TAMAM, Room korundu", s[0]["durum"] == "TAMAM" and s[0]["diger_alanlar"] == "ayni" and sun.P["4633970241"] == [ROOM])
k("C3 izin yazimdan sonra geri alindi", a.izinli == frozenset())
s = M.calistir(a, "55", yaz=True, out=str(tmp / "C2"))
k("C4 ikinci kosu: pilot ZATEN_TEMIZ, 21 TAMAM", s[0]["durum"] == "ZATEN_TEMIZ" and sum(r["durum"] == "TAMAM" for r in s) == 21)
k("C5 toplam 22 DELETE", len(sun.yazimlar) == 22)
k("C6 ikinci kosu basarili (pilot ZATEN_TEMIZ + 21 TAMAM)", M.basarili(s, True))

# D beklenmeyen deger
mat2 = dict(MAT, values=["Paper", "Ink"])
sun = Sunucu(props=[mat2, ROOM]); a = api_kur(sun)
s = M.calistir(a, "55", yaz=True, en_fazla=2, out=str(tmp / "D"))
k("D1 Paper+Ink: ATLA, ilk ilanda DUR, yazim yok", len(s) == 1 and s[0]["durum"] == "ATLA_BEKLENMEYEN_DEGER" and sun.yazimlar == [])
k("D2 ATLA -> basarisiz (cikis 1)", not M.basarili(s, True, 2))


# E sunucu baska alani bozar
def boz(sv, lid):
    sv.L[lid]["title"] = "BOZUK"


sun = Sunucu(bozan=boz); a = api_kur(sun)
s = M.calistir(a, "55", yaz=True, out=str(tmp / "E"))
k("E1 baslik degisti -> FARK, ilk ilanda DUR", len(s) == 1 and s[0]["durum"] == "FARK" and "BOZUK" in s[0]["diger_alanlar"])


def boz2(sv, lid):
    sv.P[lid] = []


sun = Sunucu(bozan=boz2); a = api_kur(sun)
s = M.calistir(a, "55", yaz=True, out=str(tmp / "E2"))
k("E2 Room nitelik kayboldu -> FARK, DUR", len(s) == 1 and s[0]["durum"] == "FARK")

def boz3(sv, lid):
    sv.P[lid][0]["value_ids"] = [2]


sun = Sunucu(bozan=boz3); a = api_kur(sun)
s = M.calistir(a, "55", yaz=True, out=str(tmp / "E3"))
k("E3 Room value_ids degisti (values ayni) -> FARK", len(s) == 1 and s[0]["durum"] == "FARK")
sun = Sunucu(); sun.geri_okuma_patlat = True; a = api_kur(sun)
s = M.calistir(a, "55", yaz=True, out=str(tmp / "E4"))
k("E4 DELETE sonrasi geri okuma hatasi -> FARK satiri yazildi, DUR", len(s) == 1 and s[0]["durum"] == "FARK"
  and "geri okuma" in s[0]["diger_alanlar"] and (tmp / "E4" / "yedek" / "4633970241.json").exists()
  and "4633970241" in (tmp / "E4" / "SONUC.csv").read_text())

# F Paper baska adli nitelikte
sun = Sunucu(props=[dict(MAT, property_name="Primary color", property_id=200), ROOM]); a = api_kur(sun)
k("F1 Paper baska nitelikte -> DUR", calisir(lambda: M.calistir(a, "55", yaz=True, out=str(tmp / "F"))).startswith("DUR:DUR: 'Paper'"))
k("F2 yazim yok", sun.yazimlar == [])
sun = Sunucu(props=[MAT, dict(MAT, property_id=508), ROOM]); a = api_kur(sun)
k("F3 iki Materials niteligi -> DUR", calisir(lambda: M.calistir(a, "55", yaz=True, out=str(tmp / "F3"))).startswith("DUR:DUR: birden fazla"))

# G kota
sun = Sunucu(rem="14"); a = api_kur(sun)
k("G1 kalan 14 < 5+10 -> DUR, yazim yok", calisir(lambda: M.calistir(a, "55", yaz=True, out=str(tmp / "G1"))).startswith("DUR:DUR: kota kapisi") and sun.yazimlar == [])
sun = Sunucu(rem="15"); a = api_kur(sun)
k("G2 kalan 15 -> ilk ilan basladi", calisir(lambda: M.calistir(a, "55", yaz=True, en_fazla=1, out=str(tmp / "G2"))) == "gecti")

# H zaten temiz
sun = Sunucu(props=[ROOM]); a = api_kur(sun)
s = M.calistir(a, "55", yaz=True, en_fazla=3, out=str(tmp / "H1"))
k("H1 Materials yok: pilot ZATEN_TEMIZ, 2. ilan BEKLENMEYEN_TEMIZ -> DUR, yazim yok",
  [r["durum"] for r in s] == ["ZATEN_TEMIZ", "BEKLENMEYEN_TEMIZ"] and sun.yazimlar == [] and not M.basarili(s, True, 3))
sun = Sunucu(props=[dict(MAT, property_name="Material type", values=["Paper and card"]), ROOM]); a = api_kur(sun)
s = M.calistir(a, "55", yaz=False, out=str(tmp / "H2"))
k("H2 oku: ad eslesmez -> BEKLENMEYEN_TEMIZ, DUR, basarisiz", s[0]["durum"] == "BEKLENMEYEN_TEMIZ" and len(s) == 1 and not M.basarili(s, False))
GERCEK = [{"property_id": 145330288558, "property_name": "Framing", "scale_id": None, "value_ids": [2342], "values": ["Unframed"]},
          {"property_id": 148789511893, "property_name": "Material multi", "scale_id": None, "value_ids": [196], "values": ["Paper"]},
          {"property_id": 46803063641, "property_name": "Occasion", "scale_id": None, "value_ids": [12], "values": ["Anniversary"]},
          {"property_id": 145330288592, "property_name": "Room", "scale_id": None, "value_ids": [2354, 2351], "values": ["Bedroom", "Living room"]},
          {"property_id": 46803063659, "property_name": "Holiday", "scale_id": None, "value_ids": [35], "values": ["Christmas"]}]
sun = Sunucu(props=GERCEK); a = api_kur(sun)
s = M.calistir(a, "55", yaz=False, out=str(tmp / "R1"))
k("R1 gercek sekil (oku 48392177343): oku 22/22 OKUNDU_YAZILACAK", M.basarili(s, False) and sun.yazimlar == [])
sun = Sunucu(props=GERCEK); a = api_kur(sun)
s = M.calistir(a, "55", yaz=True, en_fazla=1, out=str(tmp / "R2"))
k("R2 gercek sekil pilot: yalniz Material multi silinir, 4 nitelik aynen kalir",
  s[0]["durum"] == "TAMAM" and sun.yazimlar == [("DELETE", "/shops/55/listings/4633970241/properties/148789511893")]
  and [p["property_name"] for p in sun.P["4633970241"]] == ["Framing", "Occasion", "Room", "Holiday"])
k("H3 en_fazla 0 -> DUR", calisir(lambda: M.calistir(api_kur(Sunucu()), "55", yaz=True, en_fazla=0, out=str(tmp / "H3"))).startswith("DUR:DUR: en_fazla"))
k("H4 post_file YASAK", calisir(lambda: api_kur(Sunucu()).post_file("/shops/55/listings/4633970241/images", {})).startswith("DUR:YASAK"))

# I mutasyonlar
src = (HERE / "dijital_materials.py").read_text(encoding="utf-8")


def mutant(eski, yeni):
    assert src.count(eski) == 1, eski
    d = Path(tempfile.mkdtemp()); (d / "dijital_materials_mut.py").write_text(src.replace(eski, yeni), encoding="utf-8")
    sys.path.insert(0, str(d))
    mod = importlib.import_module("dijital_materials_mut")
    sys.path.pop(0); del sys.modules["dijital_materials_mut"]
    return mod


m1 = mutant('raise SystemExit(f"YASAK yazma: {m} {path}")', "pass")
a = api_kur(Sunucu(), m1)
k("I1 kilit kaldirilinca A2 kirilir", calisir(lambda: a.delete("/shops/55/listings/4633970241/properties/507")) == "gecti")
m2 = mutant("ok = pid2 is None and ozet_props(props2) == beklenen and not fark_ilan", "ok = pid2 is None and ozet_props(props2) == beklenen")
sun = Sunucu(bozan=boz); a = api_kur(sun, m2)
s = m2.calistir(a, "55", yaz=True, en_fazla=1, out=str(tmp / "I2"))
k("I2 karsilastirma kaldirilinca E1 kirilir", s[0]["durum"] == "TAMAM")
m3 = mutant('if deger != ["Paper"]:', "if False:")
sun = Sunucu(props=[mat2, ROOM]); a = api_kur(sun, m3)
m3.calistir(a, "55", yaz=True, en_fazla=1, out=str(tmp / "I3"))
k("I3 deger kontrolu kaldirilinca D1 kirilir", len(sun.yazimlar) == 1)

m4 = mutant('durum="ZATEN_TEMIZ" if (yaz and lid == HEDEF_22[0]) else "BEKLENMEYEN_TEMIZ"', 'durum="ZATEN_TEMIZ"')
sun = Sunucu(props=[ROOM]); a = api_kur(sun, m4)
s = m4.calistir(a, "55", yaz=True, en_fazla=3, out=str(tmp / "I4"))
k("I4 BEKLENMEYEN_TEMIZ kaldirilinca H1 kirilir", len(s) == 3)
m5 = mutant("    yedek_yaz(out, lid, L, props)\n", "")
sun = Sunucu(); sun.out = str(tmp / "I5"); a = api_kur(sun, m5)
m5.calistir(a, "55", yaz=True, en_fazla=1, out=str(tmp / "I5"))
k("I5 yedek kaldirilinca C0 kirilir", sun.yedek_vardi is False)

print(f"{sum(sonuc)}/{len(sonuc)} PASS")
sys.exit(0 if all(sonuc) else 1)
