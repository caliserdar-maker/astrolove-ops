#!/usr/bin/env python3
"""ilan_ceviri.py --denetim testleri (ag KAPALI; sahte Etsy). Bilinen PASS + bilinen FAIL ornekleri."""
import json
import pathlib
import socket
import sys
import tempfile

def _ag_yok(*a, **k):
    raise RuntimeError("TEST AGI KAPALI")
socket.socket.connect = _ag_yok
socket.create_connection = _ag_yok

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import ilan_ceviri as C  # noqa: E402

HATA = []


def ok(kosul, ad):
    print(("PASS " if kosul else "FAIL ") + ad)
    if not kosul:
        HATA.append(ad)


EN_FIZ = "A poster.\n\nShips in 7 days. Preview within 12 hours.\n\nNames up to 11 letters."
EN_DIJ = "A digital file.\n\nReady within 12 hours.\n\nNames up to 11 letters."
FIZ = {"listing_id": "1", "tur": "fiziksel", "description": EN_FIZ}
DIJ = {"listing_id": "2", "tur": "dijital", "description": EN_DIJ}
TR_FIZ_IYI = {"title": "Poster", "description": "Ein Poster.\n\nVersand in 7 Tagen. Vorschau in 12 Stunden.\n\nNamen bis 11 Buchstaben.",
              "tags": ["sternzeichen"]}

ok(C.degerlendir(FIZ, "de", None)["durum"] == "YOK", "ceviri yok -> YOK")
ok(C.degerlendir(FIZ, "de", TR_FIZ_IYI)["durum"] == "UYUMLU_GORUNUYOR", "iyi fiziksel DE -> uyumlu")
kotu = dict(TR_FIZ_IYI, description=TR_FIZ_IYI["description"] + "\n\nAuch als digitale Datei im Format JPG.")
r = C.degerlendir(FIZ, "de", kotu)
ok(r["durum"] == "UYUMSUZ" and "dijital/format" in r["bulgu"], "fizikselde digital izi -> UYUMSUZ")
eski = dict(TR_FIZ_IYI, description=TR_FIZ_IYI["description"].replace("12 Stunden", "24 Stunden"))
r = C.degerlendir(FIZ, "de", eski)
ok(r["durum"] == "UYUMSUZ" and "sayi farki" in r["bulgu"], "eski sure (24) -> sayi farki")
dij_kotu = {"title": "Datei", "description": "Eine Datei.\n\nDas Poster ist in 12 Stunden fertig.\n\nNamen bis 11.", "tags": ["x"]}
r = C.degerlendir(DIJ, "de", dij_kotu)
ok(r["durum"] == "UYUMSUZ" and "poster/kargo" in r["bulgu"], "dijitalde poster izi -> UYUMSUZ")
dij_iyi = {"title": "Datei", "description": "Eine Datei.\n\nFertig in 12 Stunden.\n\nNamen bis 11 Buchstaben.", "tags": ["x"]}
ok(C.degerlendir(DIJ, "de", dij_iyi)["durum"] == "UYUMLU_GORUNUYOR", "iyi dijital DE -> uyumlu")
ok(C.degerlendir(FIZ, "de", dict(TR_FIZ_IYI, tags=["a" * 21]))["durum"] == "UYUMSUZ", "21 karakter etiket -> UYUMSUZ")
ok(C.degerlendir(FIZ, "ru", {"title": "x", "description": EN_FIZ, "tags": ["y"]})["durum"] == "UYUMSUZ", "cevrilmemis -> UYUMSUZ")


class SahteEtsy:
    def __init__(self, kalan=5000):
        self.calls, self.remaining, self.yollar = 0, kalan, []

    def get(self, path, params=None, ok404=False):
        self.calls += 1
        self.remaining -= 1
        self.yollar.append((path, params))
        if path.endswith("/listings"):
            return {"count": 2, "results": [
                {"listing_id": 1, "listing_type": "physical", "title": "P", "tags": [], "description": EN_FIZ},
                {"listing_id": 2, "listing_type": "download", "title": "D", "tags": [], "description": EN_DIJ}]}
        if path == "/shops/9/listings/1/translations/de":
            return TR_FIZ_IYI
        return None   # 404

    def put(self, *a, **k):
        raise AssertionError("YAZIM YASAK")
    patch = post = delete = put_json = post_json = put


with tempfile.TemporaryDirectory() as d:
    api = SahteEtsy()
    oz = C.denetim(api, "9", pathlib.Path(d))
    ok(oz["denetlenen"] == 2 and oz["tur"] == {"fiziksel": 1, "dijital": 1}, "denetim: 2 ilan, tur ayrimi")
    ok(api.calls == 1 + 2 * 9, "denetim: istek sayisi 1 + 18")
    ok(all(p.startswith("/shops/9/") for p, _ in api.yollar), "yalniz GET /shops/9")
    js = json.loads((pathlib.Path(d) / "DENETIM.json").read_text(encoding="utf-8"))
    ok(js[0]["ceviri"]["de"]["title"] == "Poster" and js[0]["ceviri"]["fr"] is None, "DENETIM.json icerik")
    ok(oz["sayim"].get("fiziksel/de/UYUMLU_GORUNUYOR") == 1 and oz["sayim"].get("dijital/de/YOK") == 1, "sayim")
    try:
        C.denetim(SahteEtsy(kalan=20), "9", pathlib.Path(d))
        ok(False, "kota kapisi DUR vermeli")
    except SystemExit as e:
        ok("kota" in str(e), "kota kapisi DUR (kalan 19 < 18+10)")

print(f"SONUC {'FAIL ' + str(HATA) if HATA else 'PASS'}")
sys.exit(1 if HATA else 0)
