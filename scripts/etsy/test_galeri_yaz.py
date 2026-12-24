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


SIRA = {"ayposteri": ["2", "9", "10"], "merkur": ["2", "3", "4", "6", "7", "8", "9"], "akrep_dijital": ["9", "10", "11", "12", "13", "14"], "akrep_poster": ["9", "10", "11", "12", "13", "14"]}
kontrol("plan: ilanlar", {u: P["ilan"] for u, P in G.PLAN.items()} == {"ayposteri": "4647765248", "merkur": "4647639934", "akrep_dijital": "4644713098", "akrep_poster": "4644917222"})
kontrol("plan: yalniz onayli siralar, kapak yok", {u: list(P["gorsel"]) for u, P in G.PLAN.items()} == SIRA)
for u, P in G.PLAN.items():
    t = [g[x] for g in P["gorsel"].values() for x in ("eski", "yeni")]
    kontrol(f"{u}: ozetler tam ve tekil, alt metinler temiz", len({x["sha256"] for x in t}) == len(t) and all(re.fullmatch("[0-9a-f]{64}", x["sha256"]) and not re.search("[–—]", x["alt"]) and 0 < len(x["alt"]) <= 250
            and not E.metin_yasak_kapisi("POST", "/shops/1/listings/1/images", data={"alt_text": x["alt"]}, mod="UYARI") for x in t))
    kontrol(f"{u}: kimlik tam, renk bagi sayisi", P["renk_bagi"] in (0, 6) and len(set(P["kimlik"])) == len(P["kimlik"]) >= int(SIRA[u][-1]) and all(type(x) is int for x in P["kimlik"]))
RENK = ["Midnight Blue", "Deep Black", "Pure White", "Burgundy Night", "Emerald Night", "Light Cream"]
kontrol("Akrep: iki ilanda ayni dosyalar, her sira kendi renginin alt metni", all([g[t]["sha256"] for g in G.PLAN["akrep_dijital"]["gorsel"].values()] == [g[t]["sha256"] for g in G.PLAN["akrep_poster"]["gorsel"].values()] for t in ("eski", "yeni"))
        and all(r in g[t]["alt"] for u in ("akrep_dijital", "akrep_poster") for r, g in zip(RENK, G.PLAN[u]["gorsel"].values()) for t in ("eski", "yeni")))

ADET = {"ayposteri": 10, "merkur": 10, "akrep_dijital": 14, "akrep_poster": 14}
ICERIK = {}
for n, (u, P) in enumerate(G.PLAN.items(), 1):
    P["renk_bagi"] = 6 if u == "akrep_poster" else 0
    P["kimlik"] = [100 * n + r for r in range(1, ADET[u] + 1)]
    for s, g in P["gorsel"].items():
        for t in ("eski", "yeni"):
            ICERIK[u, s, t] = f"{u[:5]} {s} {t}".encode()
            g[t].update(sha256=hashlib.sha256(ICERIK[u, s, t]).hexdigest(), alt=f"{t} {s} & x")
LID = {u: P["ilan"] for u, P in G.PLAN.items()}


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
        self.yazim, self.no, self.yan, self.kalan, self.eski = [], 5000, {}, 0, None
        self.dir, self.ilan, self.bag = Path(tempfile.mkdtemp()), {}, {}
        for u, P in G.PLAN.items():
            R = [dict(listing_image_id=no, rank=r, alt_text=html.escape(P["gorsel"][str(r)]["eski"]["alt"]) if str(r) in P["gorsel"] else f"alt {r}", full_width=2000, full_height=2000) for r, no in enumerate(P["kimlik"], 1)]
            self.ilan[LID[u]] = dict(listing_id=int(LID[u]), shop_id=1, state="active", title="t", description="d &amp; e", tags=["a"], quantity=999, views=1, updated_timestamp=1, images=R)
            self.bag[LID[u]] = [dict(property_id=200, value_id=v, value="x", image_id=P["kimlik"][7 + v]) for v in range(1, 7)] if u == "akrep_poster" else []
        for (u, s, t), b in ICERIK.items():
            y = self.dir / "medya" / u[:5] / t / f"ilan_{s}.jpg"
            y.parent.mkdir(parents=True, exist_ok=True)
            y.write_bytes(b)

    def durum(self, u):
        return json.loads((self.dir / "durum" / u / "DURUM.json").read_text(encoding="utf-8"))

    def request(self, method, url, params=None, data=None, json=None, headers=None, timeout=None):
        yol = url.replace(E.API, "")
        self.kota -= 1
        lid, son = re.search(r"/listings/(\d+)", yol)[1], yol.split("/")[-1]
        if method == "GET":
            if yol == f"/listings/{lid}":
                if self.kalan and self.eski[0] == lid:
                    self.kalan -= 1
                    return Yanit(self.eski[1], self.kota)
                return Yanit(self.ilan[lid], self.kota)
            if son == "variation-images":
                return Yanit(dict(results=self.bag[lid]), self.kota)
            assert son in ("personalization", "properties", "inventory", "files", "videos"), yol
            return Yanit(self.yan.setdefault((lid, son), dict(results=[1])), self.kota)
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
            yeni = dict(listing_image_id=self.no, rank=i + 1, alt_text=html.escape(data["alt_text"]), full_width=2000, full_height=2000, ic=ic.decode())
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


def durdu(r, soz):
    return isinstance(r, str) and soz in r


def tamam(S, u, t):
    """Planli siralar t halinde, otekiler ilk halinde, renk baglari dogru sirada, kayit canliyla ayni."""
    P, R, d = G.PLAN[u], S.ilan[LID[u]]["images"], S.durum(u)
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
api = F.Istemci(Token())
yasak = []
for m, y, v in (("PATCH", "/shops/1/listings/4647765248", {"price": 1}), ("DELETE", "/shops/1/listings/4647765248/images/102", None), ("POST", "/shops/1/listings/4647765248/images", None)):
    try:
        api._call(m, y, data=v)
    except SystemExit as e:
        yasak.append("YASAK" in str(e.code))
kontrol("hazirlanmayan yazim YASAK", yasak == [True] * 3)
for u in G.PLAN:
    S = Sahte(bayat=K.TUR - 1)
    kos(S, urun=u)
    kontrol(f"{u}: istek tavani tutuyor ({900 - S.kota} <= {14 + G.istek(G.PLAN[u])})", 900 - S.kota <= 14 + G.istek(G.PLAN[u]) and tamam(S, u, "yeni"))

print(f"\n{'FAIL' if HATA else 'PASS'}: {len(HATA)} hata")
sys.exit(1 if HATA else 0)
