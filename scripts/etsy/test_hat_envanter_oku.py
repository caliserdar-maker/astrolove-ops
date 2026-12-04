#!/usr/bin/env python3
"""hat_envanter_oku testleri (4 Ara 2026, Siparis-Hatti-Tamamlama B). AG YOK: socket kapali; taklit YALNIZ ag katmani
(etsy_common.requests.request), istekler gercek Etsy._call yolundan (kota sert tabani, kota_kapisi) gecer. Bilinen PASS + bilinen FAIL.
Sahte ilan kimlikleri 900000000N (emsal test_ornament_taslak.py). Kullanim: python3 scripts/etsy/test_hat_envanter_oku.py"""
import contextlib
import csv
import json
import re
import socket
import sys
import tempfile
from pathlib import Path


def _ag_yok(*a, **k):
    raise AssertionError("gercek ag acilmaya calisildi")


socket.socket.connect = _ag_yok
socket.create_connection = _ag_yok
sys.path.insert(0, str(Path(__file__).resolve().parent))
import etsy_common as EC  # noqa: E402
import hat_envanter_oku as H  # noqa: E402

SONUC = []


def t(ad, f):
    try:
        f(); SONUC.append((ad, "PASS", ""))
    except AssertionError as e:
        SONUC.append((ad, "FAIL", str(e)[:200]))
    except SystemExit as e:
        SONUC.append((ad, "FAIL", f"beklenmeyen DUR: {str(e.code)[:200]}"))
    except Exception as e:  # noqa: BLE001
        SONUC.append((ad, "FAIL", f"{type(e).__name__}: {str(e)[:200]}"))


def dur(f, metin):
    try:
        f()
    except SystemExit as e:
        assert metin in str(e.code), f"DUR metni farkli: {e.code}"
        return
    raise AssertionError("DUR bekleniyordu, gecti")


class Store:
    api_key_header = "k"
    access_token = "t"

    def needs_refresh(self, margin=300):
        return False


class Y:
    def __init__(self, kod, j, rem):
        self.status_code, self._j, self.headers, self.text = kod, j, {"x-remaining-today": str(rem)}, json.dumps(j)

    def json(self):
        return self._j


def pv(ad, v, pid=1):
    return {"property_id": pid, "property_name": ad, "value_ids": [1], "values": [v]}


POSTER = sorted(H.ids_oku("pod78_ids.csv"))[0]          # gercek poster ilan no (depo verisi) -> aile poster


class Sahte:
    def __init__(self, n=3, remaining=1000, durum="active"):
        self.remaining, self.istek = remaining, []
        self.ilan = [{"listing_id": int(POSTER), "state": durum, "title": "x", "skus": []}] + \
                    [{"listing_id": 9000000000 + i, "state": durum, "title": "Zodiac Couple Mug", "skus": []} for i in range(1, n)]
        self.say = None
        self.count_yok = self.tekrar = False

    def request(self, method, url, params=None, data=None, json=None, headers=None, timeout=None):
        yol = url[len(EC.API):]
        self.istek.append((method, yol))
        if method != "GET":
            return Y(500, {}, self.remaining)
        if re.fullmatch(r"/shops/1/listings", yol):
            o, lim = int(params["offset"]), int(params["limit"])
            j = {"count": self.say if self.say is not None else len(self.ilan), "results": self.ilan[o:o + lim]}
            if self.tekrar:
                j["results"] = j["results"][:1] * len(j["results"])
            if self.count_yok:
                j.pop("count")
        elif re.fullmatch(r"/listings/\d+/inventory", yol):
            lid = yol.split("/")[2]
            if lid == POSTER:
                pr = [{"sku": f"P-{f}", "property_values": [pv("Format", f, 514), pv("Primary color", "Pure White", 200), pv("Size", "11×14″ (28×36cm)", 100)],
                       "offerings": [{"is_enabled": True}]} for f in ("Personalized Print", "Digital, No Names")]
            else:
                pr = [{"sku": "KUPA-11", "property_values": [pv("Style", "Orchard")], "offerings": [{"is_enabled": False}]}]
            j = {"products": pr}
        elif re.fullmatch(r"/listings/\d+/personalization", yol):
            if yol.split("/")[2] == POSTER:
                j = {"personalization_questions": [
                    {"question_text": "Name under Cancer", "question_type": "text_input", "required": False, "max_allowed_characters": 11},
                    {"question_text": "Your message", "question_type": "text_input", "required": False, "max_allowed_characters": 35}]}
            else:
                return Y(404, {"error": "yok"}, self.remaining)
        else:
            return Y(404, {"error": "yok"}, self.remaining)
        self.remaining -= 1
        return Y(200, j, self.remaining)


@contextlib.contextmanager
def ag(F):
    o = EC.requests.request
    EC.requests.request = F.request
    try:
        yield
    finally:
        EC.requests.request = o


def api_():
    a = EC.Etsy(Store()); a.pace = 0
    return a


def kos(F, parti=50):
    td = Path(tempfile.mkdtemp())
    with ag(F):
        oz = H.oku(api_(), "1", td, parti)
    return oz, list(csv.DictReader(open(td / "ENVANTER.csv", encoding="utf-8"))), td


def t_pass():
    F = Sahte()
    oz, s, td = kos(F)
    assert oz["ilan"] == 3 and oz["aile"]["poster"] == {"ilan": 1, "satir": 2} and oz["aile"]["kupa"]["ilan"] == 2, oz
    p = [r for r in s if r["aile"] == "poster"]
    assert [r["Format"] for r in p] == ["Personalized Print", "Digital, No Names"], p
    assert p[0]["Color"] == "Pure White" and p[0]["Size"] == "11×14″ (28×36cm)" and p[0]["diger_ozellikler"] == "", p[0]
    assert p[0]["ozellik_ham"] == "Format[514]=Personalized Print ; Primary color[200]=Pure White ; Size[100]=11×14″ (28×36cm)", p[0]["ozellik_ham"]
    assert (td / "ENVANTER.csv").exists() and not (td / "ENVANTER_YARIM.csv").exists()
    assert json.loads((td / "ENVANTER_OZET.json").read_text(encoding="utf-8"))["tam"] is True
    assert p[0]["kisisel_alanlar"] == "Name under Cancer | Your message", p[0]["kisisel_alanlar"]
    k = [r for r in s if r["aile"] == "kupa"][0]
    assert k["diger_ozellikler"] == "Style=Orchard" and k["aile_kaynak"] == "sku:KUPA" and k["urun_acik"] == "False", k
    assert all(m == "GET" for m, _ in F.istek), "yalniz GET"
    assert not any("receipt" in y for _, y in F.istek), "receipt okunmamali"


def t_parti():
    F = Sahte(n=5)
    _, s, _ = kos(F, parti=2)
    assert len({r["listing_id"] for r in s}) == 5


def t_kota_dur():
    F = Sahte(n=5, remaining=16)  # 1 sayfa + ilan basina 2 istek: sert taban 10'un altina inmeden DUR; parti 2 ile ilk parti yazilir
    td = Path(tempfile.mkdtemp())
    with ag(F):
        dur(lambda: H.oku(api_(), "1", td, 2), "kota")
    assert F.remaining >= EC.KOTA_SINIRI - 1, F.remaining
    assert (td / "ENVANTER_YARIM.csv").exists() and not (td / "ENVANTER.csv").exists() and not (td / "ENVANTER_OZET.json").exists(),         "yarim kosu ENVANTER.csv / OZET yazmamali"


def t_aktif_disi():
    F = Sahte(durum="draft")
    td = Path(tempfile.mkdtemp())
    with ag(F):
        dur(lambda: H.oku(api_(), "1", td, 50), "aktif disi")


def t_sayi_tutmuyor():
    F = Sahte(); F.say = 7
    td = Path(tempfile.mkdtemp())
    with ag(F):
        dur(lambda: H.oku(api_(), "1", td, 50), "tutmuyor")


def t_count_yok():
    F = Sahte(); F.count_yok = True
    td = Path(tempfile.mkdtemp())
    with ag(F):
        dur(lambda: H.oku(api_(), "1", td, 50), "count yok")


def t_tekrar():
    F = Sahte(); F.tekrar = True
    td = Path(tempfile.mkdtemp())
    with ag(F):
        dur(lambda: H.oku(api_(), "1", td, 50), "tutmuyor")


def t_aile():
    assert H.aile_bul("1", ["BY-CAN_LIB-STARLI-P"], "", set(), set()) == ("by", "sku:BY-")
    assert H.aile_bul("1", [], "Christmas Ornament", set(), set()) == ("ornament", "baslik:ornament")
    assert H.aile_bul("1", [], "zzz", set(), set()) == ("diger", "bilinmiyor")


for ad, f in [("A bilinen PASS: aile, Format/Color/Size aynen, alan adlari aynen, yalniz GET, receipt yok", t_pass),
              ("B parti=2 ile 5 ilan eksiksiz", t_parti), ("C bilinen FAIL: kota sert taban DUR", t_kota_dur),
              ("D bilinen FAIL: aktif disi ilan DUR", t_aktif_disi), ("E bilinen FAIL: sayi tutmuyor DUR", t_sayi_tutmuyor),
              ("F aile siniflama", t_aile), ("G bilinen FAIL: count yok DUR", t_count_yok), ("H bilinen FAIL: tekrar eden ilan DUR", t_tekrar)]:
    t(ad, f)
for ad, s, e in SONUC:
    print(s, ad, e)
gec = sum(1 for _, s, _ in SONUC if s == "PASS")
print(f"SONUC: {gec}/{len(SONUC)} PASS")
sys.exit(0 if gec == len(SONUC) else 1)
