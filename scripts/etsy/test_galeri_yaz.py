#!/usr/bin/env python3
"""galeri_yaz testi: ag KAPALI, gercek istemci (etsy_common), sahte requests. Kullanim: python3 scripts/etsy/test_galeri_yaz.py"""
import copy
import hashlib
import html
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
import galeri_yaz as G  # noqa: E402

E, K, F = G.E, G.K, G.F
E.mask = lambda v: None
E.time.sleep = F.time.sleep = K.time.sleep = G.time.sleep = lambda n: None
os.environ.update(ETSY_API_KEY="k", ETSY_SHARED_SECRET="s", ETSY_SHOP_ID="1", TOKEN_FILE="yok")
KOPUK = E.requests.exceptions.ConnectionError("koptu")
HATA = []


def kontrol(ad, ok):
    print(("PASS " if ok else "FAIL ") + ad)
    if not ok:
        HATA.append(ad)


SIRA = {"ayposteri": ["2", "9", "10"], "merkur": ["2", "3", "4", "6", "7", "8", "9"], "akrep_dijital": ["9", "10", "11", "12", "13", "14"], "akrep_poster": ["9", "10", "11", "12", "13", "14"],
        "venusmars": ["10"], "kapiaskisi": ["2", "12", "16"], "takimyildiz": ["5"], "bogabasak_takvim": ["13"], "akor": ["1", "2", "3", "4", "7", "8", "10"]}
kontrol("plan: ilanlar", {u: P["ilan"] for u, P in G.PLAN.items()} == {"ayposteri": "4647765248", "merkur": "4647639934", "akrep_dijital": "4644713098", "akrep_poster": "4644917222",
        "venusmars": "4647300326", "kapiaskisi": "4647633091", "takimyildiz": "4647668990", "bogabasak_takvim": "4644718607", "akor": "4647849783"})
kontrol("plan: yalniz onayli siralar; kapak yalniz Our Chord'da (Serdar 31 Ara 2026 \"Ok\": yeni kapak ve metin; yazim onayi ayri)", {u: list(P["gorsel"]) for u, P in G.PLAN.items()} == SIRA and [u for u in SIRA if "1" in SIRA[u]] == ["akor"])
for u, P in G.PLAN.items():
    t = [g[x] for g in P["gorsel"].values() for x in ("eski", "yeni")]
    kontrol(f"{u}: ozetler tam ve tekil, alt metinler temiz", len({x["sha256"] for x in t}) == len(t) and all(re.fullmatch("[0-9a-f]{64}", x["sha256"]) and not re.search("[–—]", x["alt"]) and 0 < len(x["alt"]) <= 250
            and not E.metin_yasak_kapisi("POST", "/shops/1/listings/1/images", data={"alt_text": x["alt"]}, mod="UYARI") for x in t))
    kontrol(f"{u}: kimlik tam, renk bagi sayisi", P["renk_bagi"] in (0, 6) and len(set(P["kimlik"])) == len(P["kimlik"]) >= int(SIRA[u][-1]) and all(type(x) is int for x in P["kimlik"]))
RENK = ["Midnight Blue", "Deep Black", "Pure White", "Burgundy Night", "Emerald Night", "Light Cream"]
kontrol("Akrep: iki ilanda ayni dosyalar, her sira kendi renginin alt metni", all([g[t]["sha256"] for g in G.PLAN["akrep_dijital"]["gorsel"].values()] == [g[t]["sha256"] for g in G.PLAN["akrep_poster"]["gorsel"].values()] for t in ("eski", "yeni"))
        and all(r in g[t]["alt"] for u in ("akrep_dijital", "akrep_poster") for r, g in zip(RENK, G.PLAN[u]["gorsel"].values()) for t in ("eski", "yeni")))

kontrol("gorsel eni: yalniz takvim 1500, kalan 2000; takvimin alt metni degismez", {u: P["en"] for u, P in G.PLAN.items() if "en" in P} == {"bogabasak_takvim": 1500}
        and all(g["eski"]["alt"] == g["yeni"]["alt"] for g in G.PLAN["bogabasak_takvim"]["gorsel"].values()))
for u in G.GRUP["ucilan"]:                              # "yeni" = yayindaki plan (dijital_<urun>.json; 30 Ara'da yazildi, kosu 52807014366), kimlik sayisi galerinin tamami
    M, P = json.loads(Path(__file__).with_name(f"dijital_{u}.json").read_text(encoding="utf-8")), G.PLAN[u]
    kontrol(f"{u}: yeni hal yayindaki planla ayni", len(P["kimlik"]) == len(M["gorseller"]) and all(g["yeni"] == {a: M["gorseller"][int(s) - 1][a] for a in ("sha256", "alt")} for s, g in P["gorsel"].items()))
    kontrol(f"{u}: indirme dosyasi yalniz Venus-Mars'ta", ("dosya" in P) == (u == "venusmars"))
M, P = json.loads(Path(__file__).with_name("dijital_akor.json").read_text(encoding="utf-8")), G.PLAN["akor"]      # "eski" ya da (yazimdan sonra esitlenince) "yeni" = yayindaki plan
kontrol("Our Chord: bir taraf yayindaki planla birebir ayni", any(all(g[t] == {a: M["gorseller"][int(s) - 1][a] for a in ("sha256", "alt")} for s, g in P["gorsel"].items()) and P["dosya"][t] == M["dosyalar"] for t in ("eski", "yeni")) and len(P["kimlik"]) == len(M["gorseller"]))
kontrol("Our Chord dosyalari: ad ve sira ayni, yalniz 1. PDF degisir", [f["dosya"] for f in P["dosya"]["eski"]] == [f["dosya"] for f in P["dosya"]["yeni"]] and [i for i, (a, b) in enumerate(zip(P["dosya"]["eski"], P["dosya"]["yeni"])) if a != b] == [0]
        and P["dosya"]["eski"][0]["bayt"] != P["dosya"]["yeni"][0]["bayt"] and all(0 < f["bayt"] <= G.D.AZAMI_BOY for f in P["dosya"]["yeni"]) and len(P["dosya"]["yeni"]) == 5)
kontrol("Our Chord metni: bir taraf yayindaki plan; yeni baslik 140 harf ve 15 kelime siniri, tire ve duz kesme yok, beyan ve ses atfi duruyor, yasak ifade yok", [u for u, Q in G.PLAN.items() if "metin" in Q] == ["akor"]
        and any(P["metin"][t] == dict(baslik=M["baslik"], aciklama=M["aciklama"]) for t in ("eski", "yeni")) and len(P["metin"]["yeni"]["baslik"]) <= 140 and len(P["metin"]["yeni"]["baslik"].split()) <= 15
        and not re.search("[–—']", P["metin"]["yeni"]["baslik"] + P["metin"]["yeni"]["aciklama"]) and "Alexander Holm, licensed under CC BY 3.0" in P["metin"]["yeni"]["aciklama"] and E.beyan_var(P["metin"]["yeni"]["aciklama"], "en")
        and all(K.duz(v) == v for m in P["metin"].values() for v in m.values()))
DP = copy.deepcopy(G.PLAN["venusmars"]["dosya"])
kontrol("Venus-Mars dosyalari: yeni = yayindaki plan; ad ve sira ayni, yalniz Letter ve A4 degisir, sinirlar", DP["yeni"] == json.loads(Path(__file__).with_name("dijital_venusmars.json").read_text(encoding="utf-8"))["dosyalar"]
        and [f["dosya"] for f in DP["eski"]] == [f["dosya"] for f in DP["yeni"]] and [i for i, (a, b) in enumerate(zip(DP["eski"], DP["yeni"])) if a != b] == [0, 2, 3]
        and all(a["bayt"] != b["bayt"] and a["sha256"] != b["sha256"] for a, b in zip(DP["eski"], DP["yeni"]) if a != b) and all(0 < f["bayt"] <= G.D.AZAMI_BOY for f in DP["yeni"]) and 2 <= len(DP["yeni"]) <= 5)

ADET = {"ayposteri": 10, "merkur": 10, "akrep_dijital": 14, "akrep_poster": 14, "venusmars": 13, "kapiaskisi": 17, "takimyildiz": 10, "bogabasak_takvim": 15, "akor": 10}
ICERIK = {}
for n, (u, P) in enumerate(G.PLAN.items(), 1):
    P["renk_bagi"] = 6 if u == "akrep_poster" else 0
    P["kimlik"] = [100 * n + r for r in range(1, ADET[u] + 1)]
    for s, g in P["gorsel"].items():
        for t in ("eski", "yeni"):
            ICERIK[u, s, t] = f"{u[:5]} {s} {t}".encode()
            g[t].update(sha256=hashlib.sha256(ICERIK[u, s, t]).hexdigest(), alt=f"{t} {s} & x")
LID = {u: P["ilan"] for u, P in G.PLAN.items()}
UR = {n: u for u, n in LID.items()}
EN = {u: 1500 if u == "bogabasak_takvim" else 2000 for u in LID}
DU, VM = "venusmars", LID["venusmars"]                  # sahte magazada dosyasi degisen ilan (sonda Our Chord)
DOSYA = {t: [(f["dosya"], (f"{t if i in (0, 2, 3) else 'ayni'} {i}" + "x" * i).encode()) for i, f in enumerate(DP[t])] for t in ("eski", "yeni")}
for i in (0, 2, 3):
    DOSYA["yeni"][i] = (DOSYA["yeni"][i][0], DOSYA["yeni"][i][1] + b"+")
G.PLAN["venusmars"]["dosya"] = {t: [dict(dosya=a, bayt=len(b), sha256=hashlib.sha256(b).hexdigest()) for a, b in L] for t, L in DOSYA.items()}


class Yanit:
    def __init__(self, j, kota, kod=200):
        self.j, self.status_code, self.text, self.headers = j, kod, json.dumps(j)[:300], {"x-remaining-today": str(kota)}

    def json(self):
        return copy.deepcopy(self.j)


class Token:
    api_key_header, access_token = "k", "t"

    def __init__(self, *a):
        pass

    def needs_refresh(self):
        return False


class Sahte:
    """kod: siradaki yuklemelerin (http kodu, islendi) listesi, 0 = kopma. bozan(S, lid): yukleme aninda yan etki. bayat: yuklemeden sonra bu kadar okuma eski galeriyi gosterir."""
    def __init__(self, kota=900, kod=(), bozan=None, bayat=0, ekler=False):
        self.kota, self.kod, self.bozan, self.bayat, self.ekler = kota, list(kod), bozan, bayat, ekler
        self.mkod, self.mbayat, self.mkalan, self.meski, self.ceviri = [], 0, 0, None, {"en-US": {"title": "t", "description": "d"}}
        self.yazim, self.no, self.yan, self.kalan, self.eski, self.boy = [], 5000, {}, 0, None, 0
        self.dir, self.ilan, self.bag = Path(tempfile.mkdtemp()), {}, {}
        for u, P in G.PLAN.items():
            R = [dict(listing_image_id=no, rank=r, alt_text=html.escape(P["gorsel"][str(r)]["eski"]["alt"]) if str(r) in P["gorsel"] else f"alt {r}", full_width=EN[u], full_height=EN[u]) for r, no in enumerate(P["kimlik"], 1)]
            self.ilan[LID[u]] = dict(listing_id=int(LID[u]), shop_id=1, state="active", title=html.escape(P["metin"]["eski"]["baslik"]) if "metin" in P else "t", description=html.escape(P["metin"]["eski"]["aciklama"]) if "metin" in P else "d &amp; e", tags=["a"], quantity=999, views=1, updated_timestamp=1, images=R)
            self.bag[LID[u]] = [dict(property_id=200, value_id=v, value="x", image_id=P["kimlik"][7 + v]) for v in range(1, 7)] if u == "akrep_poster" else []
        for (u, s, t), b in ICERIK.items():
            y = self.dir / "medya" / u[:5] / t / f"ilan_{s}.jpg"
            y.parent.mkdir(parents=True, exist_ok=True)
            y.write_bytes(b)
        for t, L in DOSYA.items():
            for a, b in L:
                y = self.dir / "medya" / f"dosya-{t}" / a
                y.parent.mkdir(parents=True, exist_ok=True)
                y.write_bytes(b)
        self.dosya = [dict(listing_file_id=700 + i, filename=a, size_bytes=len(b), rank=i, ic=b) for i, (a, b) in enumerate(DOSYA["eski"], 1)]
        self.dkod, self.silkod, self.dbayat, self.dkalan, self.deski, self.en_az, self.dbozan = [], [], 0, 0, None, 5, None
        self.arsiv = {(x["filename"], x["ic"]): x["listing_file_id"] for x in self.dosya}      # ayni ad + ayni icerik yeniden yuklenince Etsy eski kimligi geri verir (30 Ara olcumu, kosu 52792505283)
        self.siki = True                                 # silinince kalanlar 1'den yeniden numaralanir (28 Ara olcumu: 5 degisimden sonra taban 1, son sira 5)

    def dosyalar(self):
        L = self.deski if self.dkalan else self.dosya
        self.dkalan = max(0, self.dkalan - 1)
        return dict(count=len(L), results=[{a: v for a, v in x.items() if a != "ic"} for x in L])

    def durum(self, u):
        return json.loads((self.dir / "durum" / u / "DURUM.json").read_text(encoding="utf-8"))

    def request(self, method, url, params=None, data=None, json=None, headers=None, timeout=None):
        yol = url.replace(E.API, "")
        self.kota -= 1
        if yol == "/listings/batch":
            assert method == "GET" and params == {"listing_ids": VM, "includes": "translations"}
            return Yanit(dict(count=1, results=[dict(listing_id=int(VM), language="en-US", **({} if self.ceviri is None else {"translations": self.ceviri}))]), self.kota)
        lid, son = re.search(r"/listings/(\d+)", yol)[1], yol.split("/")[-1]
        if method == "PATCH":
            assert yol == f"/shops/1/listings/{VM}" and set(data) == {"title", "description"} and not params and json is None and self.ilan[lid]["state"] == "active"
            kod, isle = self.mkod.pop(0) if self.mkod else (200, True)
            self.yazim.append(("METIN", lid))
            if isle:
                self.meski, self.mkalan = copy.deepcopy(self.ilan[lid]), self.mbayat
                self.ilan[lid].update({a: html.escape(v) for a, v in data.items()}, url=f"https://www.etsy.com/listing/{lid}/{re.sub('[^a-z0-9]+', '-', data['title'].lower())}")
            if kod == 0:
                raise KOPUK
            return Yanit({} if kod < 300 else dict(error="x"), self.kota, kod)
        if method == "GET":
            if yol == f"/listings/{lid}":
                if self.mkalan:
                    self.mkalan -= 1
                    return Yanit(self.meski, self.kota)
                if self.kalan and self.eski[0] == lid:
                    self.kalan -= 1
                    return Yanit(self.eski[1], self.kota)
                return Yanit(self.ilan[lid], self.kota)
            if son == "variation-images":
                return Yanit(dict(results=self.bag[lid]), self.kota)
            if son == "files" and lid == VM:
                return Yanit(self.dosyalar(), self.kota)
            assert son in ("personalization", "properties", "inventory", "files", "videos"), yol
            return Yanit(self.yan.setdefault((lid, son), dict(results=[1])), self.kota)
        if method == "DELETE":
            assert yol == f"/shops/1/listings/{VM}/files/{son}" and data is None and json is None
            kod = self.silkod.pop(0) if self.silkod else 204
            self.yazim.append(("SIL", int(son)))
            if kod in (204, 0):
                self.deski, self.dkalan = list(self.dosya), self.dbayat
                self.dosya = [x for x in self.dosya if x["listing_file_id"] != int(son)]
                if self.siki:
                    self.dosya = [dict(x, rank=i) for i, x in enumerate(sorted(self.dosya, key=lambda x: x["rank"]), 1)]
                self.en_az = min(self.en_az, len(self.dosya))
            if self.dbozan:
                self.dbozan(self)
            if kod == 0:
                raise KOPUK
            return Yanit({}, self.kota, kod)
        assert (method, yol) == ("POST", f"/shops/1/listings/{lid}/variation-images"), (method, yol)
        var = {x["listing_image_id"] for x in self.ilan[lid]["images"]}
        assert all(x["image_id"] in var for x in json["variation_images"]), "canlida olmayan gorsele bag"
        if getattr(self, "bag_kilit", False):
            return Yanit(dict(error="x"), self.kota, 400)
        self.yazim.append(("BAG", lid))
        self.bag[lid] = [dict(x, value="x") for x in json["variation_images"]]
        return Yanit(dict(results=self.bag[lid]), self.kota)

    def post(self, url, files=None, data=None, headers=None, timeout=None):
        yol = url.replace(E.API, "")
        self.kota -= 1
        lid = re.search(r"/listings/(\d+)", yol)[1]
        if yol.endswith("/files"):
            assert lid == VM and list(files) == ["file"] and set(data) == {"name", "rank"} and files["file"][0] == data["name"] and files["file"][2] == G.D.MIME[Path(data["name"]).suffix]
            assert len(self.dosya) < 5, "Etsy en cok 5 dosya"
            ic, (kod, isle) = files["file"][1].read(), self.dkod.pop(0) if self.dkod else (201, True)
            self.yazim.append(("DOSYA", data["name"], ic))
            self.no += 1
            no = self.arsiv.get((data["name"], ic), self.no)
            assert no not in {x["listing_file_id"] for x in self.dosya}, "duran dosyanin aynisi ikinci kez yuklendi (Etsy'nin ne yaptigi olculmedi)"
            if isle:
                self.arsiv[data["name"], ic] = no
                self.deski, self.dkalan = list(self.dosya), self.dbayat
                self.dosya = self.dosya + [dict(listing_file_id=no, filename=data["name"], size_bytes=len(ic), rank=int(data["rank"]), ic=ic)]
            if kod == 0:
                raise KOPUK
            return Yanit(dict(listing_file_id=no) if kod < 300 else dict(error="x"), self.kota, kod)
        assert yol == f"/shops/1/listings/{lid}/images" and list(files) == ["image"] and set(data) == {"rank", "overwrite", "alt_text"} and data["overwrite"] == "true"
        ad, f, tip = files["image"]
        ic = f.read()
        assert tip == "image/jpeg" and ic
        self.yazim.append(("YUKLE", lid, data["rank"], data["alt_text"], ic))
        kod, isle = self.kod.pop(0) if self.kod else (201, True)
        self.no += 1
        if isle:
            self.eski, self.kalan, R, i = (lid, copy.deepcopy(self.ilan[lid])), self.bayat, self.ilan[lid]["images"], int(data["rank"]) - 1
            self.bag[lid] = [x for x in self.bag[lid] if x["image_id"] != R[i]["listing_image_id"]]
            yeni = dict(listing_image_id=self.no, rank=i + 1, alt_text=html.escape(data["alt_text"]), full_width=self.boy or EN[UR[lid]], full_height=self.boy or EN[UR[lid]], ic=ic.decode())
            if self.ekler:                               # ustune yazma yerine araya eklerse
                R.insert(i, yeni)
                for r, x in enumerate(R, 1):
                    x["rank"] = r
            else:
                R[i] = yeni
        if self.bozan:
            self.bozan(self, lid)
        if kod == 0:
            raise KOPUK
        return Yanit(dict(listing_image_id=self.no) if kod < 300 else dict(error="x"), self.kota, kod)


def kos(S, mod="yaz", urun="ayposteri", confirm=None):
    E.requests.request, E.requests.post, E.TokenStore = S.request, S.post, Token
    S.out = Path(tempfile.mkdtemp())
    try:
        return G.main(["--mod", mod, "--urun", urun, "--confirm", G.CONFIRM.get(mod, "") if confirm is None else confirm, "--medya", str(S.dir / "medya"), "--durum", str(S.dir / "durum"), "--out", str(S.out)])
    except SystemExit as e:
        return str(e.code)
    except E.requests.exceptions.ConnectionError:            # dosya yuklemesi kopunca betik izle biter, kayit durur
        return "KOPTU"


def durdu(r, soz):
    return isinstance(r, str) and soz in r


def tamam(S, u, t):
    """Planli siralar t halinde, otekiler ilk halinde, renk baglari dogru sirada, kayit canliyla ayni."""
    P, R, d = G.PLAN[u], S.ilan[LID[u]]["images"], S.durum(u)
    if "metin" in P and G.metin_tarafi(S.ilan[LID[u]], P) != t:
        return False
    if u == DU and ([(x["filename"], x["ic"]) for x in sorted(S.dosya, key=lambda x: x["rank"])] != DOSYA[t] or d.get("dosya_taraf", "eski") != t or "degisim" in d or S.en_az < 4):
        return False
    iyi = [x["listing_image_id"] for x in R] == d["kimlik"] and not {"suren", "taban"} & set(d) and [x["rank"] for x in R] == list(range(1, ADET[u] + 1))
    for r, x in enumerate(R, 1):
        if str(r) in P["gorsel"]:
            iyi &= html.unescape(x["alt_text"]) == P["gorsel"][str(r)][t]["alt"] and x.get("ic", ICERIK[u, str(r), "eski"].decode()) == ICERIK[u, str(r), t].decode()
        else:
            iyi &= x["listing_image_id"] == P["kimlik"][r - 1] and x["alt_text"] == f"alt {r}"
    return iyi and [(x["value_id"], x["image_id"]) for x in S.bag[LID[u]]] == ([(v, R[7 + v]["listing_image_id"]) for v in range(1, 7)] if u == "akrep_poster" else [])


S = Sahte()
kontrol("yaz Ay Posteri: 3 gorsel, sirasiyla, dogru icerik", kos(S) == 0 and tamam(S, "ayposteri", "yeni") and S.yazim == [("YUKLE", LID["ayposteri"], s, f"yeni {s} & x", ICERIK["ayposteri", s, "yeni"]) for s in SIRA["ayposteri"]])
kontrol("yedek dosyalari", all((S.out / "ayposteri" / x).is_file() for x in ("ILK.json", "ONCE.json", "SONRA.json")) and (S.out / "ayposteri/eski/9.jpg").read_bytes() == ICERIK["ayposteri", "9", "eski"])
kontrol("ikinci kosu hicbir sey yazmaz", kos(S) == 0 and len(S.yazim) == 3)
kontrol("geri: eski gorseller ve alt metinler", kos(S, "geri") == 0 and tamam(S, "ayposteri", "eski"))
kontrol("geri'den sonra yeniden yaz", kos(S) == 0 and tamam(S, "ayposteri", "yeni"))
S = Sahte()
kontrol("kalan: Merkur + iki Akrep; renk bagi yeni gorsellere tasinir, Ay Posteri'ne dokunulmaz", kos(S, urun="kalan") == 0 and all(tamam(S, u, "yeni") for u in G.GRUP["kalan"]) and [x for x in S.yazim if x[0] == "BAG"] == [("BAG", LID["akrep_poster"])] and LID["ayposteri"] not in {x[1] for x in S.yazim})
kontrol("... geri: renk bagi da doner", kos(S, "geri", "akrep") == 0 and tamam(S, "akrep_poster", "eski") and tamam(S, "akrep_dijital", "eski") and tamam(S, "merkur", "yeni"))
S = Sahte()
kontrol("Boga-Basak takvimi: yalniz 13. gorsel, yaz / tekrar / geri", kos(S, urun="bogabasak_takvim") == 0 and tamam(S, "bogabasak_takvim", "yeni") and [x[:3] for x in S.yazim] == [("YUKLE", LID["bogabasak_takvim"], "13")]
        and kos(S, urun="bogabasak_takvim") == 0 and len(S.yazim) == 1 and kos(S, "geri", "bogabasak_takvim") == 0 and tamam(S, "bogabasak_takvim", "eski"))
S = Sahte()
S.boy = 2000
kontrol("... Etsy baska boyda gosterirse DUR", durdu(kos(S, urun="bogabasak_takvim"), "13. gorsel beklendigi gibi degismedi"))
S = Sahte()
S.ilan[LID["bogabasak_takvim"]]["images"][12]["full_width"] = 2000
kontrol("... canlidaki 1500 px degilse DUR", durdu(kos(S, urun="bogabasak_takvim"), "1500 px") and not S.yazim)
S = Sahte()
kontrol("... kuru: yazim yok", kos(S, "kuru", "bogabasak_takvim") == 0 and not S.yazim)
print(f"OLCUM takvim kuru: {900 - S.kota} istek")
S = Sahte()
kos(S, urun="bogabasak_takvim")
print(f"OLCUM takvim yaz: {900 - S.kota} istek; basta istenen {G.istek(G.PLAN['bogabasak_takvim']) + E.KOTA_SINIRI}")
S = Sahte()
kontrol("kuru: yazim yok, plan yazilir", kos(S, "kuru", "kalan") == 0 and not S.yazim and json.loads((S.out / "PLAN.json").read_text(encoding="utf-8"))["merkur"]["yazilacak"] == SIRA["merkur"])
kontrol("yanlis onay sozu", durdu(kos(S, confirm="GALERI_GERI"), "--confirm GALERI_YAZ") and durdu(kos(S, "geri", confirm="GALERI_YAZ"), "--confirm GALERI_GERI") and not S.yazim)
kontrol("kota yetmezse hic yazmaz", durdu(kos(Sahte(kota=80)), "hicbir sey yazilmadi"))
KIM = G.PLAN["ayposteri"]["kimlik"]
S = Sahte()
G.PLAN["ayposteri"]["kimlik"] = None
r = kos(S, "kuru")
kontrol("kimlik planda yokken: kuru numaralari yazar ve FAIL, yaz hic yazmaz", durdu(r, "kimlik") and json.loads((S.out / "PLAN.json").read_text(encoding="utf-8"))["ayposteri"]["kimlik"] == KIM and durdu(kos(S), "kimlik") and not S.yazim)
G.PLAN["ayposteri"]["kimlik"] = KIM


def bozuk(ad, soz, degis, urun="ayposteri"):
    S = Sahte()
    degis(S, S.ilan[LID["ayposteri"]])
    kontrol(f"on kontrol: {ad}", durdu(kos(S, urun=urun), soz) and not S.yazim)


bozuk("taslak", "yayindaki ilani degil", lambda S, L: L.update(state="draft"))
bozuk("elle degismis planli gorsel", "bilinen degil", lambda S, L: L["images"][8].update(listing_image_id=9))
bozuk("elle degismis kapak", "bilinen degil", lambda S, L: L["images"][0].update(listing_image_id=9))
bozuk("eksik gorsel", "bilinen 10", lambda S, L: L["images"].pop())
bozuk("bozuk sira", "elle bakilmali", lambda S, L: L["images"][3].update(rank=5))
bozuk("elle degismis alt metin", "alt metni beklenen degil", lambda S, L: L["images"][8].update(alt_text="baska"))
bozuk("renk baglari bos okundu", "beklenen 6", lambda S, L: S.bag.update({LID["akrep_poster"]: []}), "akrep_poster")
bozuk("canlidaki gorsel 2000 px degil", "2000 px", lambda S, L: L["images"][8].update(full_width=1500))
bozuk("yeni dosya eksik", "gorsel dosyasi yok", lambda S, L: (S.dir / "medya/aypos/yeni/ilan_9.jpg").unlink())
bozuk("eski dosya bozuk (geri donulemez)", "gorsel dosyasi yok", lambda S, L: (S.dir / "medya/aypos/eski/ilan_9.jpg").write_bytes(b"x"))
S = Sahte()
S.ilan[LID["akrep_poster"]]["images"][0]["listing_image_id"] = 9
kontrol("gruptaki SON ilan sorunluysa ilkine de yazilmaz", durdu(kos(S, urun="kalan"), "bilinen degil") and not S.yazim)

S = Sahte(kod=[(500, True)])
kontrol("5xx ama islenmis: tekrar guvenli, PASS", kos(S) == 0 and tamam(S, "ayposteri", "yeni"))
S = Sahte(kod=[(0, True), (0, True), (0, True)])
kontrol("cevap hep kopuk ama islenmis: geri okumayla PASS", kos(S) == 0 and tamam(S, "ayposteri", "yeni"))
S = Sahte(kod=[(201, True)] + [(400, False)] * 3)
r = kos(S)
kontrol("2. gorsel kesin ret: DUR, ilki yeni kalir, kayit temiz", durdu(r, "9. gorsel beklendigi gibi degismedi") and "suren" not in S.durum("ayposteri") and [x["alt_text"].split()[0] for x in S.ilan[LID["ayposteri"]]["images"]][1:10:7] == ["yeni", "eski"])
S.kod = []
n = len(S.yazim)
kontrol("... sonraki kosu yalniz kalanlari yazar", kos(S) == 0 and tamam(S, "ayposteri", "yeni") and [x[2] for x in S.yazim[n:]] == ["9", "10"])
S = Sahte(kod=[(500, False)] * 3)
r = kos(S)
kontrol("belirsiz ve degismemis: DUR; sonraki kosu tamamlar", durdu(r, "2. gorsel") and S.durum("ayposteri")["suren"] == "2" and kos(S) == 0 and tamam(S, "ayposteri", "yeni"))
S = Sahte(kod=[(0, True)] * 3, bayat=99)
r = kos(S)
S.kalan = S.bayat = 0
kontrol("islenmis ama gorunmemis: DUR; sonraki kosu sahiplenip yeniden yazar", durdu(r, "2. gorsel") and kos(S) == 0 and tamam(S, "ayposteri", "yeni"))
S = Sahte(kod=[(0, True)] * 3, bayat=99)
kos(S)
S.kalan = S.bayat = 0
kontrol("... yarim halden geri donulur", kos(S, "geri") == 0 and tamam(S, "ayposteri", "eski"))
for u, son, tek in (("ayposteri", "9", 1), ("akrep_poster", "11", 2)):      # yarim kalan sira plandaki ILK sira degil
    S = Sahte(kod=[(201, True)] * tek + [(0, True)] * 3)
    S.bozan = lambda S, lid, n=tek: setattr(S, "bayat", 99 if len(S.yazim) >= n else 0)
    r = kos(S, urun=u)
    S.kalan = S.bayat = 0
    S.bozan = None
    kontrol(f"{u}: {son}. sira yarimken geri, sonra yaz", durdu(r, f"{son}. gorsel") and S.durum(u)["suren"] == son and kos(S, "geri", u) == 0 and tamam(S, u, "eski") and kos(S, urun=u) == 0 and tamam(S, u, "yeni"))
S = Sahte(bayat=2)
kontrol("bayat okuma beklenir", kos(S, urun="akrep_poster") == 0 and tamam(S, "akrep_poster", "yeni"))
S = Sahte(ekler=True)
kontrol("ustune yazmak yerine eklerse ilk gorselde DUR", durdu(kos(S), "2. gorsel beklendigi gibi degismedi") and len(S.yazim) == 1 and durdu(kos(S), "elle bakilmali") and len(S.yazim) == 1)
S = Sahte(kod=[(201, True)] * 2 + [(400, False)] * 3)
r = kos(S, urun="akrep_poster")
R = S.ilan[LID["akrep_poster"]]["images"]
kontrol("Akrep yarida kalirsa: renk baglari 6/6 dogru sirada durur", durdu(r, "11. gorsel") and [(x["value_id"], x["image_id"]) for x in S.bag[LID["akrep_poster"]]] == [(v, R[7 + v]["listing_image_id"]) for v in range(1, 7)])
S.kod = []
kontrol("... sonraki kosu tamamlar", kos(S, urun="akrep_poster") == 0 and tamam(S, "akrep_poster", "yeni"))
S = Sahte(bozan=lambda S, lid: S.ilan[lid].update(title="baska"))
kontrol("yazim sirasinda baska alan degisirse FAIL", durdu(kos(S), "ilan.title"))
S = Sahte(bozan=lambda S, lid: S.ilan[lid]["images"][0].update(alt_text="baska kapak"))
kontrol("yazim sirasinda kapagin alt metni degisirse FAIL", durdu(kos(S), "oteki gorseller"))
S = Sahte(bozan=lambda S, lid: S.yan.update({(lid, "videos"): dict(results=[])}))
kontrol("yazim sirasinda film kaybolursa FAIL", durdu(kos(S), "film"))
S = Sahte(bozan=lambda S, lid: S.ilan[lid]["images"][4].update(listing_image_id=77))
kontrol("yazim sirasinda baska gorsel degisirse ilk gorselde DUR", durdu(kos(S), "2. gorsel") and len(S.yazim) == 1)
S = Sahte(bozan=lambda S, lid: S.ilan[lid].update(description="baska"))
kontrol("yazim sirasinda aciklama degisirse FAIL", durdu(kos(S), "aciklama"))
S = Sahte(bozan=lambda S, lid: S.ilan[lid]["images"][1].update(listing_image_id=77))
kontrol("canlidaki yeni numara yukleme cevabindakinden baskaysa DUR", durdu(kos(S), "2. gorsel") and len(S.yazim) == 1)
S = Sahte(kod=[(0, True)] * 3, bayat=99)                 # yarim: canlida ayni alt metinli gorsel var, sonraki yukleme islenmezse eskisi "yeni" sanilmaz
kos(S)
S.kalan = S.bayat = 0
S.kod = [(500, False)] * 3
kontrol("yarim kalan sirada yeni yukleme islenmezse tamam sayilmaz", durdu(kos(S), "2. gorsel") and S.durum("ayposteri")["suren"] == "2")
S = Sahte(kod=[(0, True)] * 3, bayat=K.TUR)
r = kos(S, urun="akrep_poster")
kontrol("Akrep'te sonucu bilinmeyen gorsele bag kurulmaz, oteki 5 renk bagli kalir", durdu(r, "9. gorsel") and len(S.bag[LID["akrep_poster"]]) == 5)
S.kalan = S.bayat = 0
kontrol("... sonraki kosu 6 bagi tamamlar", kos(S, urun="akrep_poster") == 0 and tamam(S, "akrep_poster", "yeni"))
S = Sahte()
S.bag_kilit = True
kontrol("renk bagi yazilamazsa FAIL, kayit acik kalir; sonraki kosu yalniz bagi yazar", durdu(kos(S, urun="akrep_poster"), "renk bagi") and "taban" in S.durum("akrep_poster") and setattr(S, "bag_kilit", False) is None
        and kos(S, urun="akrep_poster") == 0 and tamam(S, "akrep_poster", "yeni") and sum(x[0] == "YUKLE" for x in S.yazim) == 6)
# ---------------------------------------------------------------- uc ilan ve indirme dosyalari
S = Sahte()
kontrol("kuru uc ilan: yazim yok, dosya degisecek diye yazar", kos(S, "kuru", "ucilan") == 0 and not S.yazim and json.loads((S.out / "PLAN.json").read_text(encoding="utf-8"))["venusmars"]["indirme"] is True)
kuru_hak = 900 - S.kota
S = Sahte()
r = kos(S, urun="ucilan")
kontrol("uc ilan: 5 gorsel + 5 dosya, icerik ve sira dogru, listede hep en az 4 dosya", r == 0 and all(tamam(S, u, "yeni") for u in G.GRUP["ucilan"]) and [x[0] for x in S.yazim].count("YUKLE") == 5 and [x[0] for x in S.yazim if x[0] in ("SIL", "DOSYA")] == ["SIL", "DOSYA"] * 5)
print(f"OLCUM sahte magazada istek: kuru {kuru_hak}, yaz {900 - S.kota}; tavan (basta istenen) {sum(G.istek(G.PLAN[u]) for u in G.GRUP['ucilan']) + E.KOTA_SINIRI}")
n = len(S.yazim)
kontrol("... ikinci kosu hicbir sey yazmaz", kos(S, urun="ucilan") == 0 and len(S.yazim) == n)
kontrol("... geri: eski dosyalar ve gorseller; sonra yeniden yaz", kos(S, "geri", "ucilan") == 0 and all(tamam(S, u, "eski") for u in G.GRUP["ucilan"]) and kos(S, urun="venusmars") == 0 and tamam(S, "venusmars", "yeni"))
S = Sahte()
S.siki = False
kontrol("Etsy sira numaralarini yenilemezse de yaz, geri, yaz", all(kos(S, m, "venusmars") == 0 and tamam(S, "venusmars", t) for m, t in (("yaz", "yeni"), ("geri", "eski"), ("yaz", "yeni"))))
S = Sahte()
S.dbayat = 3
kontrol("dosya listesi bayat okunursa beklenir", kos(S, urun="venusmars") == 0 and tamam(S, "venusmars", "yeni"))
RET, KOP = (400, False), (0, False)


def surdur(S, son):
    """Yarim halden yaz tamamlar. geri: ayni dosya iki kez duracaksa hicbir sey yazmadan DUR, once yaz sonra geri; yoksa dogrudan tamamlar."""
    n = len(S.yazim)
    x = kos(S, son, "venusmars")
    if son == "geri" and durdu(x, "ikinci kez"):
        return len(S.yazim) == n and kos(S, urun="venusmars") == 0 and tamam(S, "venusmars", "yeni") and kos(S, "geri", "venusmars") == 0
    return x == 0


for ad, dk, sk, sayi in (("ilk yukleme bir kez 400", [RET], [], 6), ("ucuncu dosya iki kez 400", [(201, True)] * 2 + [RET] * 2, [], 7), ("silme bir kez 400", [], [204, 400], 5)):
    S = Sahte()
    S.dkod, S.silkod = list(dk), list(sk)
    kontrol(f"{ad}: ayni kosu tamamlar", kos(S, urun="venusmars") == 0 and tamam(S, "venusmars", "yeni") and sum(x[0] == "DOSYA" for x in S.yazim) == sayi)
for ad, dk, sk, sayi in (("dosya hep reddedilirse", [(201, True)] * 2 + [RET] * 3, [], 5), ("yukleme cevapsiz ve islenmemis", [(201, True), KOP], [], 2), ("yukleme cevapsiz ama islenmis", [(201, True), (0, True)], [], 2),
                         ("yukleme 500 ve islenmemis", [(201, True), (500, False)], [], 2), ("yukleme 500 ama islenmis", [(201, True), (500, True)], [], 2),
                         ("silme hep reddedilirse", [], [204] + [400] * 3, 1), ("silme cevapsiz ama islenmis", [], [204, 0], 1)):
    for son in ("yaz", "geri"):
        S = Sahte()
        S.dkod, S.silkod = list(dk), list(sk)
        r, adlar = kos(S, urun="venusmars"), [x["filename"] for x in S.dosya]
        kontrol(f"{ad}: DUR, en cok bir dosya eksik, ayni dosyadan iki tane yok; sonra {son} tamamlar", isinstance(r, str) and sum(x[0] == "DOSYA" for x in S.yazim) == sayi and S.en_az >= 4 and len(set(adlar)) == len(adlar)
                and "degisim" in S.durum("venusmars") and surdur(S, son) and tamam(S, "venusmars", "yeni" if son == "yaz" else "eski"))
S = Sahte()
S.dkod, S.dbayat = [(201, True)] * 4 + [RET] * 2, G.D.OKU_TUR - 1
kontrol("dosya adiminin istek tavani tekrar ve bayat okumayla da tutuyor", kos(S, urun="venusmars") == 0 and tamam(S, "venusmars", "yeni") and 900 - S.kota <= 7 + G.istek(G.PLAN["venusmars"]))
print(f"OLCUM bayat okuma + iki ret: {900 - S.kota} istek, tavan {7 + G.istek(G.PLAN['venusmars'])}")
# 30 Ara canli hal (kosu 52792505283): 2. dosya ayni icerikle yuklendi, Etsy eski kimligini (702) geri verdi, eski surum burada durmustu
for son in ("yaz", "geri"):
    S = Sahte()
    S.dkod = [(201, True)] * 2 + [KOP]
    kos(S, urun="venusmars")
    y = S.dir / "durum" / "venusmars" / "DURUM.json"
    d = S.durum("venusmars")
    d["degisim"]["dosya"].update(silinen=2, yuklenen=2, deneme=2)
    S.dosya = [dict(x, rank=i) for i, x in enumerate([dict(listing_file_id=703, filename=DOSYA["eski"][2][0], size_bytes=len(DOSYA["eski"][2][1]), ic=DOSYA["eski"][2][1])] + S.dosya[:2] + S.dosya[2:], 1)]
    y.write_text(json.dumps(d), encoding="utf-8")
    kontrol(f"canli yarim hal: 5 dosya, 702 sonda; {son} tamamlar", [x["listing_file_id"] for x in S.dosya][:3] == [703, 704, 705] and S.dosya[-1]["listing_file_id"] == 702 and len(S.dosya) == 5 and surdur(S, son) and tamam(S, "venusmars", "yeni" if son == "yaz" else "eski"))


def desen(ayni):
    """Icerigi degismeyen siralar (0'dan) ayni olacak bicimde planin dosyalari."""
    for i in range(5):
        a, b = DOSYA["eski"][i]
        DOSYA["yeni"][i] = (a, b if i in ayni else b + b"+")
    G.PLAN["venusmars"]["dosya"] = {t: [dict(dosya=a, bayt=len(b), sha256=hashlib.sha256(b).hexdigest()) for a, b in L] for t, L in DOSYA.items()}


def yarim(S, silinen, yuklenen, bayat):
    """Kayit + canli: silinen eski silinmis, yuklenen yeni yuklenmis; ilk okumalar bir onceki (silme islenmemis) listeyi gosterir."""
    kay = lambda no, x: dict(listing_file_id=no, filename=x[0], size_bytes=len(x[1]), ic=x[1])  # noqa: E731
    yeni = [kay(701 + i if DOSYA["yeni"][i] == DOSYA["eski"][i] else 9000 + i, DOSYA["yeni"][i]) for i in range(yuklenen)]
    sirala = lambda L: [dict(x, rank=i) for i, x in enumerate(L, 1)]  # noqa: E731
    S.deski = sirala([kay(701 + i, DOSYA["eski"][i]) for i in range(silinen - 1, 5)] + yeni)
    S.dosya, S.dkalan, S.en_az = sirala([kay(701 + i, DOSYA["eski"][i]) for i in range(silinen, 5)] + yeni), bayat, 4
    y = S.dir / "durum" / "venusmars" / "DURUM.json"
    d = S.durum("venusmars")
    d.pop("dosya_taraf", None)
    d.update(dosya_taban=1, degisim=dict(hedef="yeni", dosya=dict(eski=[701, 702, 703, 704, 705], silinen=silinen, yuklenen=yuklenen, deneme=yuklenen + 1, taban=1, son_sira=4)))
    y.write_text(json.dumps(d), encoding="utf-8")


ILK = tuple(i for i in range(5) if DOSYA["eski"][i] == DOSYA["yeni"][i])
for ayni in (ILK, (0,), (3, 4), (0, 1, 2, 3), (1, 2, 3, 4), ()):
    desen(ayni)
    for ek in (0, G.D.OKU_TUR - 1):
        S = Sahte()
        S.dbayat = ek
        kontrol(f"degismeyen siralar {ayni}, {ek} bayat okuma: yaz, geri, yaz", all(kos(S, m, "venusmars") == 0 and tamam(S, "venusmars", t) for m, t in (("yaz", "yeni"), ("geri", "eski"), ("yaz", "yeni"))))
    for m in range(1, 6):                                # silme islenmis, yukleme islenmemis; kosu bayat listeyle baslar
        S = Sahte()
        kos(S, urun="venusmars")
        yarim(S, m, m - 1, 4)
        kontrol(f"degismeyen siralar {ayni}, {m}. dosya eksik + bayat baslangic: yaz tamamlar, en az 4 dosya", kos(S, urun="venusmars") == 0 and tamam(S, "venusmars", "yeni"))
desen(ILK)
S = Sahte()
S.dbozan = lambda S: S.ilan[VM].update(state="inactive")
kontrol("degisim ortasinda ilan yayindan kalkarsa DUR", isinstance(kos(S, urun="venusmars"), str) and [x[0] for x in S.yazim].count("SIL") == 1)


def bozuk_dosya(ad, soz, degis):
    S = Sahte()
    degis(S)
    kontrol(f"on kontrol: {ad}", durdu(kos(S, urun="ucilan"), soz) and not S.yazim)


bozuk_dosya("canlidaki dosya baska boyda", "beklenen (eski) degil", lambda S: S.dosya[1].update(size_bytes=9))
bozuk_dosya("canlida dosya eksik", "beklenen (eski) degil", lambda S: S.dosya.pop())
bozuk_dosya("canlida dosya sirasi baska", "beklenen (eski) degil", lambda S: (S.dosya[0].update(rank=2), S.dosya[1].update(rank=1)))
bozuk_dosya("dosya listesi okunamadi", "beklenen bicimde degil", lambda S: setattr(S, "dosyalar", lambda: {"x": 1}))
bozuk_dosya("yeni dosya eksik", "indirme dosyasi yok", lambda S: (S.dir / "medya/dosya-yeni" / DP["yeni"][0]["dosya"]).unlink())
bozuk_dosya("eski dosya bozuk (geri donulemez)", "indirme dosyasi yok", lambda S: (S.dir / "medya/dosya-eski" / DP["eski"][2]["dosya"]).write_bytes(b"x"))
kontrol("tekli silme / ekleme izni dosya adimi disinda kapali", G.Istemci(Token()).dosya_ilan is None and G.D.taslak_mi.__module__ == "dijital_ilan_ac" and G.D.degisim_yaz.__module__ == "dijital_ilan_ac")
a2, kapi = G.Istemci(Token()), []
a2.dosya_ilan, a2.sil_izni = VM, 701
for m, y, v in (("DELETE", f"/shops/1/listings/{VM}/files/702", None), ("DELETE", f"/shops/1/listings/{VM}/images/701", None), ("DELETE", f"/shops/1/listings/{VM}", None), ("POST", f"/shops/1/listings/{VM}/files", {"name": "a", "rank": "1", "x": 1}),
                ("POST", "/shops/1/listings/1/files", {"name": "a", "rank": "1"}), ("PATCH", f"/shops/1/listings/{VM}", {"state": "active"})):
    try:
        a2._izin(m, y, v)
        kapi.append(False)
    except SystemExit:
        kapi.append(True)
a2._izin("DELETE", f"/shops/1/listings/{VM}/files/701", None)
a2._izin("POST", f"/shops/1/listings/{VM}/files", {"name": "a", "rank": "1"})
kontrol("dosya adiminda yalniz o ilana ekleme ve yalniz izinli dosyayi silme", kapi == [True] * 6)
api = G.Istemci(Token())
yasak = []
for m, y, v in (("PATCH", "/shops/1/listings/4647765248", {"price": 1}), ("DELETE", "/shops/1/listings/4647765248/images/102", None), ("POST", "/shops/1/listings/4647765248/images", None)):
    try:
        api._call(m, y, data=v)
    except SystemExit as e:
        yasak.append("YASAK" in str(e.code))
kontrol("hazirlanmayan yazim YASAK", yasak == [True] * 3)
for u in [u for u in G.PLAN if u != "akor"]:
    S = Sahte(bayat=K.TUR - 1)
    kos(S, urun=u)
    kontrol(f"{u}: istek tavani tutuyor ({900 - S.kota} <= {14 + G.istek(G.PLAN[u])})", 900 - S.kota <= 14 + G.istek(G.PLAN[u]) and tamam(S, u, "yeni"))

# Our Chord: kapak + 6 gorsel + 5 indirme dosyasi (yalniz 1. degisir)
AP = copy.deepcopy(G.PLAN["akor"]["dosya"])
DU, VM = "akor", LID["akor"]
DOSYA = {t: [(f["dosya"], (f"{t if i == 0 else 'ayni'} {i}" + ("+" if t == "yeni" and i == 0 else "")).encode()) for i, f in enumerate(AP[t])] for t in ("eski", "yeni")}
G.PLAN["akor"]["dosya"] = {t: [dict(dosya=a, bayt=len(b), sha256=hashlib.sha256(b).hexdigest()) for a, b in L] for t, L in DOSYA.items()}
S = Sahte()
kontrol("Our Chord kuru: yazim yok", kos(S, "kuru", "akor") == 0 and not S.yazim and json.loads((S.out / "PLAN.json").read_text(encoding="utf-8"))["akor"]["yazilacak"] == SIRA["akor"])
S = Sahte()
r = kos(S, urun="akor")
kontrol("Our Chord yaz: kapak ve 6 gorsel yerinde degisir, 5., 6., 9. ve oteki ilanlar ayni, dosyalar sirayla", r == 0 and tamam(S, "akor", "yeni") and [x[2] for x in S.yazim if x[0] == "YUKLE"] == SIRA["akor"] and {x[1] for x in S.yazim if x[0] == "YUKLE"} == {VM} and S.yazim[0] == ("METIN", VM) and [x[0] for x in S.yazim].count("METIN") == 1
        and [x[0] for x in S.yazim if x[0] in ("SIL", "DOSYA")] == ["SIL", "DOSYA"] * 5)
print(f"OLCUM Our Chord yaz: {900 - S.kota} istek; basta istenen {G.istek(G.PLAN['akor']) + E.KOTA_SINIRI}")
n = len(S.yazim)
kontrol("... ikinci kosu hicbir sey yazmaz; geri eski kapaga ve dosyalara doner; yeniden yaz", kos(S, urun="akor") == 0 and len(S.yazim) == n and kos(S, "geri", "akor") == 0 and tamam(S, "akor", "eski") and kos(S, urun="akor") == 0 and tamam(S, "akor", "yeni"))
for ad, k_ in (("kesin ret", [RET] * 3), ("kopma, islenmemis", [KOP]), ("kopma, islenmis", [(0, True)])):
    S = Sahte(kod=k_)
    r = kos(S, urun="akor")
    kontrol(f"Our Chord kapak yuklemesi {ad}: ilan 10 gorselli kalir, sonraki kosu tamamlar", (r == 0 or isinstance(r, str)) and len(S.ilan[VM]["images"]) == 10 and not [x for x in S.yazim if r != 0 and x[0] == "SIL"] and kos(S, urun="akor") == 0 and tamam(S, "akor", "yeni"))
S = Sahte()
S.ilan[VM]["images"][0]["listing_image_id"] = 9
kontrol("Our Chord: kapak elle degismisse hic yazilmaz", durdu(kos(S, urun="akor"), "bilinen degil") and not S.yazim)
S = Sahte(bayat=K.TUR - 1)
kontrol("Our Chord: istek tavani tutuyor", kos(S, urun="akor") == 0 and 900 - S.kota <= 14 + G.istek(G.PLAN["akor"]) and tamam(S, "akor", "yeni"))

for ad, mk, ilk in (("kesin ret", [(400, False)], "metin"), ("kopma, islenmemis", [(0, False)], "metin"), ("kopma ama islenmis", [(0, True)], None), ("500 ama islenmis", [(500, True)], None)):
    S = Sahte()
    S.mkod = list(mk)
    r = kos(S, urun="akor")
    kontrol(f"Our Chord metin yazimi {ad}: " + ("DUR, gorsel ve dosyaya dokunulmaz, sonraki kosu tamamlar" if ilk else "geri okuma dogrular, is biter"),
            (durdu(r, "aciklama beklendigi gibi degismedi") and {x[0] for x in S.yazim} == {"METIN"} if ilk else r == 0) and kos(S, urun="akor") == 0 and tamam(S, "akor", "yeni"))
S = Sahte()
S.ceviri = []
kontrol("Our Chord: bos ceviri listesi = ceviri yok", kos(S, urun="akor") == 0 and tamam(S, "akor", "yeni"))
S = Sahte()
S.mbayat = K.TUR - 1
kontrol("Our Chord metni bayat okunursa beklenir", kos(S, urun="akor") == 0 and tamam(S, "akor", "yeni"))
S = Sahte(kod=[(201, True), KOP])
r = kos(S, urun="akor")
kontrol("Our Chord: metin yazilip 2. gorselde kopma; sonraki kosu metni yeniden yazmadan tamamlar", durdu(r, "2. gorsel") and kos(S, urun="akor") == 0 and tamam(S, "akor", "yeni") and [x[0] for x in S.yazim].count("METIN") == 1)
S = Sahte(kod=[(201, True), KOP])
kos(S, urun="akor")
kontrol("Our Chord: yarim kosudan sonra geri, eski metin ve gorsellere doner", kos(S, "geri", "akor") == 0 and tamam(S, "akor", "eski"))
for ad, soz, degis in (("baslik elle degismis", "plandakilerden biri degil", lambda S: S.ilan[VM].update(title="x")), ("yalniz aciklama yeni", "plandakilerden biri degil", lambda S: S.ilan[VM].update(description=G.PLAN["akor"]["metin"]["yeni"]["aciklama"])),
                       ("ceviri var", "ceviri var", lambda S: S.ceviri.update(de={"title": "a", "description": ""})), ("ceviri kaydi okunamadi", "okunamadi", lambda S: setattr(S, "ceviri", None)), ("ilan taslak", "yayindaki ilani degil", lambda S: S.ilan[VM].update(state="draft"))):
    S = Sahte()
    degis(S)
    kontrol(f"Our Chord on kontrol: {ad} -> hic yazilmaz", durdu(kos(S, urun="akor"), soz) and not S.yazim)
S = Sahte(bozan=lambda S, lid: S.ilan[lid].update(description="baska"))
kontrol("Our Chord: yazim sirasinda aciklama baskasinca degisirse FAIL", durdu(kos(S, urun="akor"), "baslik / aciklama"))
# PATCH'ten hemen onceki kapilar: on kontrol gectikten SONRA degisen ilan
for ad, soz, alan in (("taslaga donerse", "yayinda degil", dict(state="draft")), ("aciklamasi degisirse", "on kontrolden sonra degisti", dict(description="x"))):
    S = Sahte()
    asil = G.metin_yaz
    G.metin_yaz = lambda *a, S=S, alan=alan: (S.ilan[VM].update(alan), asil(*a))[1]
    r = kos(S, urun="akor")
    G.metin_yaz = asil
    kontrol(f"Our Chord on kontrolden sonra {ad}: PATCH gitmez", durdu(r, soz) and not S.yazim)
M = G.PLAN["akor"]["metin"]["yeni"]
for ad, yeni, soz in (("yasak ifade", M["aciklama"] + "\nPrinted on premium paper.", "yasak kapisi"), ("beyan eksigi", "Two notes.", "beyan cumlesi yok")):
    asil, M["aciklama"] = M["aciklama"], yeni
    S = Sahte()
    r = [kos(S, m, "akor") for m in ("kuru", "yaz")]
    M["aciklama"] = asil
    kontrol(f"Our Chord metninde {ad}: kuru da yaz da DUR", all(durdu(x, soz) for x in r) and not S.yazim)
api = G.Istemci(Token())
yasak = []
for v in ({"title": "a"}, {"title": "a", "description": "b"}, {"title": "a", "description": "b", "state": "active"}):
    try:
        api._call("PATCH", f"/shops/1/listings/{VM}", data=v)
    except SystemExit as e:
        yasak.append("YASAK" in str(e.code))
kontrol("hazirlanmayan metin yazimi YASAK", yasak == [True] * 3)

print(f"\n{'FAIL' if HATA else 'PASS'}: {len(HATA)} hata")
sys.exit(1 if HATA else 0)
