#!/usr/bin/env python3
"""kare_film_dene testi: ag KAPALI, gercek etsy_common istemcisi, sahte requests. Kullanim: python3 scripts/etsy/test_kare_film_dene.py"""
import copy
import hashlib
import json
import os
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
import kare_film_dene as M  # noqa: E402

E, HATA = M.E, []
E.mask = lambda v: None
E.time.sleep = lambda n: None
os.environ.update(ETSY_API_KEY="k", ETSY_SHARED_SECRET="s", ETSY_SHOP_ID="1", TOKEN_FILE="yok")
TASLAK, CANLI = 4000000001, 4000000002
FILM = Path(tempfile.mkdtemp(), "film.mp4")
FILM.write_bytes(b"film")
SHA = hashlib.sha256(b"film").hexdigest()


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
    """red: yukleme kodu; boy: Etsy'nin verdigi olcu; gec: video kac okuma sonra gorunur; kayip: yanit gelmez ama video eklenir; yayin: yukleme yayina alir"""
    def __init__(self, red=None, boy=(1440, 1440), gec=0, isle=2, kayip=False, yayin=False, kota=5000, silmez=False, kesik=False):
        self.__dict__.update(red=red, boy=boy, gec=gec, isle=isle, kayip=kayip, yayin=yayin, kota=kota, silmez=silmez, kesik=kesik, yazim=[], bekleyen=[])
        self.ilan = {TASLAK: dict(listing_id=TASLAK, state="draft", title="T", description="d", tags=["a"], price=1, images=[dict(listing_image_id=5, rank=1)], videos=[]),
                     CANLI: dict(listing_id=CANLI, state="active", title="C", description="d", tags=[], price=1, images=[], videos=[dict(video_id=9, width=1440, height=1080, video_state="active")])}

    def request(self, method, url, params=None, data=None, json=None, headers=None, timeout=None):
        yol = url.replace(E.API, "")
        if method != "GET":
            self.yazim.append((method, yol))
        if yol == "/shops/1/listings" and method == "GET":
            r = [x for x in self.ilan.values() if x["state"] == params["state"]]
            return Yanit(dict(count=len(r) + self.kesik, results=r), self.kota)
        m = re.fullmatch(r"/shops/1/listings/(\d+)/videos/(\d+)", yol)
        if method == "DELETE" and m:
            L = self.ilan[int(m[1])]
            if not self.silmez:
                L["videos"] = [v for v in L["videos"] if v["video_id"] != int(m[2])]
                self.bekleyen = []
            return Yanit({}, self.kota)
        L = self.ilan[int(re.fullmatch(r"/listings/(\d+)", yol)[1])]
        assert method == "GET", (method, yol)
        if self.bekleyen:
            self.gec -= 1
            if self.gec < 0:
                L["videos"] += self.bekleyen
                self.bekleyen = []
        for v in L["videos"]:
            if v.get("isle"):
                v["isle"] -= 1
                if not v["isle"]:
                    v.update(video_state="active", width=self.boy[0], height=self.boy[1], video_url="https://v.etsystatic.com/a.mp4", thumbnail_url="https://i.etsystatic.com/a.jpg")
        return Yanit(L, self.kota)

    def post(self, url, files=None, data=None, headers=None, timeout=None):
        yol = url.replace(E.API, "")
        self.yazim.append(("POST", yol))
        assert yol == f"/shops/1/listings/{TASLAK}/videos" and files["video"][1].read() == b"film"
        if self.yayin:
            self.ilan[TASLAK]["state"] = "active"
        if self.red and not self.kayip:
            return Yanit(dict(error="Video aspect ratio"), self.kota, self.red)
        self.bekleyen = [dict(video_id=77, video_state="pending", isle=self.isle)]
        return Yanit({}, self.kota, 500) if self.kayip else Yanit(dict(video_id=77, video_state="pending"), self.kota, 201)

    def get(self, url, timeout=None):
        assert url.startswith(M.CDN)
        return Yanit({}, icerik=b"film2")


def kos(s, *ek, mod="dene", hedef=TASLAK, confirm=M.ONAY, sha=SHA):
    E.requests.request, E.requests.post, E.requests.get, E.TokenStore = s.request, s.post, s.get, Token
    d = tempfile.mkdtemp()
    try:
        r = M.main(["--mod", mod, "--confirm", confirm, "--hedef", str(hedef), "--film", str(FILM), "--sha", sha, "--out", d])
    except SystemExit as e:
        r = str(e.code)
    p = Path(d, "DENE.json" if mod == "dene" else "OKU.json")
    return r, json.loads(p.read_text()) if p.is_file() else None, d


temiz = lambda s: s.ilan[TASLAK]["videos"] == [] and s.ilan[TASLAK]["state"] == "draft"      # noqa: E731

s = Sahte(); r, j, _ = kos(s, mod="oku")
kontrol("oku: yazim yok, taslak ve olculer", r == 0 and not s.yazim and len(j["taslaklar"]) == 1 and j["video_olculeri"] == {"1440x1080": 1} and not j["kare_videolar"])
s = Sahte(kesik=True)
kontrol("oku: kesik liste -> DUR", str(kos(s, mod="oku")[0]).startswith("DUR"))
s = Sahte(); r, j, d = kos(s)
kontrol("dene: kare kabul, film indi, geri silindi", r == 0 and j["karar"] == "KARE KABUL" and Path(d, "ETSY_FILM.mp4").read_bytes() == b"film2" and temiz(s) and j["temizlik"] == "PASS")
kontrol("dene: yalniz 1 yukleme + 1 silme", s.yazim == [("POST", f"/shops/1/listings/{TASLAK}/videos"), ("DELETE", f"/shops/1/listings/{TASLAK}/videos/77")])
s = Sahte(boy=(1440, 1080)); r, j, _ = kos(s)
kontrol("dene: olcu degisirse KARE KABUL denmez", r == 0 and j["karar"] == "KABUL AMA OLCU DEGISTI 1440x1080" and temiz(s))
s = Sahte(red=400); r, j, _ = kos(s)
kontrol("dene: red metni raporda, silme yok", r == 0 and j["karar"] == "YUKLEME REDDEDILDI" and "aspect" in j["red"] and len(s.yazim) == 1 and temiz(s))
s = Sahte(gec=4); r, j, _ = kos(s)
kontrol("dene: gec gorunen video da bulunur ve silinir", r == 0 and j["karar"] == "KARE KABUL" and temiz(s) and not s.bekleyen)
s = Sahte(kayip=True, gec=2); r, j, _ = kos(s)
kontrol("dene: yanit kaybolur ama video eklenirse yine silinir", temiz(s) and not s.bekleyen and j["temizlik"] == "PASS" and j["silinen"] == [77] and r == 1 and j["karar"] == "BILINMIYOR")
s = Sahte(isle=10 ** 6); r, j, _ = kos(s)
kontrol("dene: isleme bitmezse FAIL, yine silinir", r == 1 and j["karar"] == "BILINMIYOR" and temiz(s))
s = Sahte(silmez=True); r, j, _ = kos(s)
kontrol("dene: silinemezse FAIL", r == 1 and j["temizlik"] == "FAIL")
s = Sahte(yayin=True); r, j, _ = kos(s)
kontrol("dene: durum degisirse FAIL raporlanir", r == 1 and j["karar"] == "DURUM DEGISTI" and j["temizlik"] == "FAIL")
s = Sahte()
kontrol("dene: yayindaki ilana yazim yok", str(kos(s, hedef=CANLI)[0]).startswith("DUR") and not s.yazim)
s = Sahte(); s.ilan[TASLAK]["videos"] = [dict(video_id=1)]
kontrol("dene: videolu taslaga dokunulmaz", str(kos(s)[0]).startswith("DUR") and not s.yazim)
s = Sahte()
kontrol("dene: confirm / sha yanlis -> DUR", str(kos(s, confirm="x")[0]).startswith("DUR") and str(kos(s, sha="0" * 64)[0]).startswith("DUR") and not s.yazim)
s = Sahte(kota=40)
kontrol("dene: kota yetmez -> DUR", str(kos(s)[0]).startswith("DUR") and not s.yazim)
api = M.Istemci(Token()); api.lid = str(TASLAK); api.yukle_izni = True; api.silinebilir = frozenset({77})
for ad, f in {"updateListing": lambda: api.patch(f"/shops/1/listings/{TASLAK}", {"title": "x"}), "baska video silme": lambda: api.delete(f"/shops/1/listings/{TASLAK}/videos/78"),
              "ilan silme": lambda: api.delete(f"/listings/{TASLAK}"), "baska ilana yukleme": lambda: api.post_file(f"/shops/1/listings/{CANLI}/videos", files={}),
              "gorsel yukleme": lambda: api.post_file(f"/shops/1/listings/{TASLAK}/images", files={}), "taslak acma": lambda: api.post("/shops/1/listings", {})}.items():
    try:
        f(); kontrol(f"izin: {ad} YASAK", False)
    except SystemExit as e:
        kontrol(f"izin: {ad} YASAK", str(e.code).startswith("YASAK"))
print(f"SONUC: {'FAIL ' + str(HATA) if HATA else 'PASS'}")
sys.exit(1 if HATA else 0)
