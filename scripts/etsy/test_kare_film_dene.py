#!/usr/bin/env python3
"""kare_film_dene testi: ag KAPALI, gercek etsy_common istemcisi, sahte requests. Kullanim: python3 scripts/etsy/test_kare_film_dene.py"""
import copy
import json
import os
import socket
import sys
import tempfile
from pathlib import Path


def _ag_yok(*a, **k):
    raise AssertionError("gercek ag acilmaya calisildi")


socket.socket.connect = _ag_yok
socket.create_connection = _ag_yok
sys.path.insert(0, str(Path(__file__).resolve().parent))
import kare_film_dene as M  # noqa: E402

E, HATA = M.E, []
E.mask = lambda v: None
E.time.sleep = lambda n: None
os.environ.update(ETSY_API_KEY="k", ETSY_SHARED_SECRET="s", ETSY_SHOP_ID="1", TOKEN_FILE="yok")
TASLAK, CANLI = 4000000001, 4000000002


def kontrol(ad, kosul):
    print(("PASS " if kosul else "FAIL ") + ad)
    if not kosul:
        HATA.append(ad)


class Yanit:
    def __init__(self, j, kota=5000, kod=200, icerik=b"x"):
        self._j, self.status_code, self.text, self.content = copy.deepcopy(j), kod, json.dumps(j), icerik
        self.headers = {"x-remaining-today": str(kota)}

    def json(self):
        return self._j


class Token:
    access_token, api_key_header = "t", "k:s"

    def __init__(self, *a):
        pass

    def needs_refresh(self, *a):
        return False


class Sahte:
    def __init__(self, kesik=False, videosuz=False, adres="https://v.etsystatic.com/a.mp4"):
        self.kesik, self.yontem = kesik, []
        v = dict(video_id=9, width=1080, height=1080, video_state="active", video_url=adres)
        self.ilan = [dict(listing_id=TASLAK, state="draft", title="T", images=[], videos=[]), dict(listing_id=CANLI, state="active", title="C", images=[], videos=[v])]
        if videosuz:
            del self.ilan[1]["videos"]

    def request(self, method, url, params=None, **k):
        self.yontem.append(method)
        assert url == E.API + "/shops/1/listings"
        r = [x for x in self.ilan if x["state"] == params["state"]]
        return Yanit(dict(count=len(r) + self.kesik, results=r))

    def get(self, url, timeout=None):
        return Yanit({}, icerik=b"film2")


def kos(s, *ek):
    E.requests.request, E.requests.get, E.TokenStore = s.request, s.get, Token
    d = tempfile.mkdtemp()
    try:
        return M.main(["--out", d, *ek]), d
    except SystemExit as e:
        return str(e.code), d


s = Sahte(); r, d = kos(s, "--indir", str(CANLI))
j = json.loads(Path(d, "OKU.json").read_text())
kontrol("oku: olcu, taslak, film indi, yalniz GET", r == 0 and set(s.yontem) == {"GET"} and j["video_olculeri"] == {"1080x1080": 1} and len(j["kare_videolar"]) == 1 and len(j["taslaklar"]) == 1
        and Path(d, f"{CANLI}_9.mp4").read_bytes() == b"film2")
s = Sahte(); r, d = kos(s)
kontrol("oku: istenmeyen film inmez", r == 0 and [p.name for p in Path(d).iterdir()] == ["OKU.json"])
kontrol("kesik liste -> DUR", kos(Sahte(kesik=True))[0].startswith("DUR"))
kontrol("videolar gelmezse -> DUR", kos(Sahte(videosuz=True))[0].startswith("DUR"))
kontrol("baska adres -> DUR", kos(Sahte(adres="https://x.com/a.mp4"), "--indir", str(CANLI))[0].startswith("DUR"))
api = M.Istemci(Token())
for ad, f in {"patch": lambda: api.patch("/shops/1/listings/5", {}), "delete": lambda: api.delete("/listings/5"), "post_file": lambda: api.post_file("/shops/1/listings/5/videos", files={})}.items():
    try:
        f(); kontrol(f"{ad} YASAK", False)
    except SystemExit as e:
        kontrol(f"{ad} YASAK", str(e.code).startswith("YASAK"))
print(f"SONUC: {'FAIL ' + str(HATA) if HATA else 'PASS'}")
sys.exit(1 if HATA else 0)
