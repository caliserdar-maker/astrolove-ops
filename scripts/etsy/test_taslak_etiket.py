#!/usr/bin/env python3
"""Taslak acicilar: liste alanlari tek virgullu metin gider, eksik etiketli taslak DUR verir (23 Ara 2026). Gercek main() kosar; Etsy
sahte: istek govdesi requests ile gercekten kodlanir ve tekrar eden anahtarin yalniz SONUNCUSU tutulur (canlida olculen davranis:
99 ilan 1 etiket). Ag kapali. Mutasyon: eski liste bicimi yakalanmali."""
import importlib.util
import json
import socket
import sys
import tempfile
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from types import SimpleNamespace
from unittest import mock
from urllib.parse import parse_qs

import requests


def _ag_yok(*a, **k):
    raise AssertionError("test aga cikti")


socket.socket.connect = _ag_yok
socket.create_connection = _ag_yok

KOK = Path(__file__).resolve().parent
sys.path.insert(0, str(KOK))
import taslak_etiket  # noqa: E402

ETIKET = [f"etiket {i}" for i in range(1, 14)]
hata = 0


def bak(ad, ok):
    global hata
    print("PASS" if ok else "FAIL", ad)
    hata += not ok


def modul(ad):
    spec = importlib.util.spec_from_file_location(ad, KOK / f"{ad}.py")
    m = importlib.util.module_from_spec(spec)
    sys.modules[ad] = m
    spec.loader.exec_module(m)
    return m


class SahteEtsy:
    calls, remaining = 0, 9999

    def __init__(self, bozucu=None):
        self.ilan, self.bozucu, self.acilan, self.medya = {}, bozucu, 0, 0

    def kota_kapisi(self, *_):
        pass

    def _call(self, method, path, data=None, tek=False, **_):
        g = parse_qs(requests.Request(method, "http://localhost" + path, data=data).prepare().body)
        self.govde = g
        d = {k: v[-1] for k, v in g.items()}                     # Etsy: yalniz son deger
        self.acilan += 1
        no = 1000 + self.acilan
        etiket = d["tags"].split(",")
        self.ilan[no] = {"listing_id": no, "state": "draft", "tags": self.bozucu(etiket) if self.bozucu else etiket}
        return self.ilan[no]

    def get(self, path, params=None):
        no = path.rsplit("/", 1)[-1]
        return self.ilan.get(int(no), {"taxonomy_id": 1027, "state": "active"}) if no.isdigit() else {}

    def post_json(self, *a, **k):
        return {}

    put_json = post_json


def kos(m, etsy, klasor, ek=()):
    """Gercek main(): yalniz yerel dosya kontrolu, medya ve magaza aramalari taklit. -> cikis (0 ya da DUR metni)"""
    kl = Path(klasor)
    item = {"title": "T", "description": "D", "tags": list(ETIKET), "sign_id": "LEO", "pair_id": "ARIES_LEO", "custom_options": [],
            "listing_settings": {"price_usd": 9.99, "quantity": 5, "materials": ["matte art paper", "ink"]}}
    (kl / "m.json").write_text(json.dumps({"taxonomy_id": 1027, "listings": [item]}))

    def medya(*a, **k):
        etsy.medya += 1
        return {"image_ids": [1], "video_id": 2, "skipped_images": 0, "skipped_video": False}

    taklit = {"validate_item": lambda *a, **k: ([], Path("v.mp4"), [], []), "load_etsy_client": lambda *_: (SimpleNamespace(), etsy, "1"),
              "resolve_shop_section_id": lambda *a, **k: 5, "resolve_occasion_property": lambda *a, **k: None,
              "upload_listing_media": medya, "fetch_shop_sections": lambda *a, **k: {str(getattr(m, "SHOP_SECTION_TITLE", "")).strip().lower(): 5},
              "fetch_existing_titles": lambda *a, **k: {},
              "fetch_existing_listings": lambda *a, **k: ({}, {}),
              "resolve_physical_poster_profile": lambda *a, **k: {"source": "t", "shipping_profile_id": 1, "return_policy_id": 2,
                                                           "production_partner_ids": [11, 22], "taxonomy_id": 1027, "size_property_id": 513,
                                                           "readiness_state_id": 3}}
    arg = ["x", "--manifest", str(kl / "m.json"), "--state-file", str(kl / "d.json"), "--report-file", str(kl / "r.json"),
           "--confirm", m.CONFIRM_TOKEN, *ek]
    yamalar = [mock.patch.object(m, k, v) for k, v in taklit.items() if hasattr(m, k)] + [mock.patch.object(sys, "argv", arg)]
    for y in yamalar:
        y.start()
    try:
        with redirect_stdout(StringIO()):
            return m.main()
    except SystemExit as e:
        return str(e)
    finally:
        for y in reversed(yamalar):
            y.stop()


for ad in ("tek_burc_12_taslak_ac", "tek_burc_poster_12_taslak_ac", "takvim_77_taslak_ac"):
    m = modul(ad)
    with tempfile.TemporaryDirectory() as t:
        e = SahteEtsy()
        bak(f"{ad}: temiz kosu", kos(m, e, t) == 0 and next(iter(e.ilan.values()))["tags"] == ETIKET)
        bak(f"{ad}: materials tek alan", e.govde["materials"] == ["matte art paper,ink"])
        if "poster" in ad:
            bak(f"{ad}: iki basici tek alan", e.govde["production_partner_ids"] == ["11,22"])
        bak(f"{ad}: ikinci kosu yeniden acmaz", kos(m, e, t) == 0 and e.acilan == 1)
    for isim, boz in (("eksik", lambda x: x[-1:]), ("farkli 13", lambda x: x[:-1] + ["baska"])):
        with tempfile.TemporaryDirectory() as t:
            e = SahteEtsy(boz)
            ilk = str(kos(m, e, t))
            kayit = json.loads((Path(t) / "d.json").read_text())["created"]
            bak(f"{ad}: {isim} etiket DUR + durum kayitli",
                ilk.startswith("DUR") and [v["etiket_ok"] for v in kayit.values()] == [False])
            bak(f"{ad}: {isim} sonrasi kosu da DUR, cift taslak yok", str(kos(m, e, t)).startswith("DUR") and e.acilan == 1)
    with tempfile.TemporaryDirectory() as t, mock.patch.object(taslak_etiket, "etiket_alani", lambda x: list(x)):
        bak(f"{ad}: mutasyon (eski liste bicimi) yakalandi", str(kos(m, SahteEtsy(), t)).startswith("DUR"))

m = sys.modules["takvim_77_taslak_ac"]
for isim, etiket, beklenen in (("eksik", ETIKET[-1:], "DUR"), ("tam", ETIKET, "0")):
    with tempfile.TemporaryDirectory() as t:
        e = SahteEtsy()
        e.ilan[77] = {"listing_id": 77, "state": "draft", "tags": etiket}
        s = str(kos(m, e, t, ("--pair", "ARIES_LEO", "--resume-listing-id", "77")))
        bak(f"takvim resume {isim} etiket", s.startswith(beklenen) and e.medya == (0 if beklenen == "DUR" else 1) and e.acilan == 0)


def durur(f, *a):
    try:
        f(*a)
        return False
    except SystemExit:
        return True


b = StringIO()
with redirect_stdout(b):
    taslak_etiket.durum_kapisi({"LEO": {"listing_id": 1}})
bak("eski bicim kayit uyari verir", "dogrulanmamis eski kayit: 1" in b.getvalue())
bak("etiket: tekrar/uzun/virgul/bos/14 DUR", all(durur(taslak_etiket.etiket_alani, x) for x in
    (["a", "A"], ["x" * 21], ["a,b"], [], ["museum print"], [str(i) for i in range(14)])))
bak("materials: museum DUR, temiz gecer", durur(taslak_etiket.malzeme_alani, "Museum-grade matte paper, Archival pigment inks")
    and taslak_etiket.malzeme_alani("matte art paper, ink") == "matte art paper,ink")
bak("karsilastirma: harf/HTML farki sayilmaz", taslak_etiket.etiket_tamam(["Him & Her"], ["him &amp; her"]))
print("SONUC:", "FAIL" if hata else "PASS")
sys.exit(1 if hata else 0)
