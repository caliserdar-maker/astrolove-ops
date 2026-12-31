#!/usr/bin/env python3
"""dijital_film_ekle testi: ag KAPALI, gercek istemci (etsy_common), sahte requests. Kullanim: python3 scripts/etsy/test_dijital_film_ekle.py"""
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
import dijital_film_ekle as G  # noqa: E402

E, F, K = G.E, G.F, G.K
E.mask = lambda v: None
E.time.sleep = F.time.sleep = K.time.sleep = G.time.sleep = lambda n: None
os.environ.update(ETSY_API_KEY="k", ETSY_SHARED_SECRET="s", ETSY_SHOP_ID="1", TOKEN_FILE="yok")
KOK = Path(__file__).resolve().parent
KOPUK = E.requests.exceptions.ConnectionError("koptu")
HATA = []


def kontrol(ad, ok):
    print(("PASS " if ok else "FAIL ") + ad)
    if not ok:
        HATA.append(ad)


GERCEK = copy.deepcopy(G.PLAN)
kontrol("plan: 4 ilan ve numaralari", {u: P["ilan"] for u, P in GERCEK.items()} == {"ayniay": "4647267092", "dolunay": "4647845919", "gokmetro": "4647835004", "akor": "4647849783"})
for u, P in GERCEK.items():
    kontrol(f"{u}: filmin yapildigi kapak ilanin kendi planindaki kapak", P["kapak"] == json.loads((KOK / f"dijital_{u}.json").read_text(encoding="utf-8"))["gorseller"][0]["sha256"])
    kontrol(f"{u}: ozet tam, ad temiz", re.fullmatch("[0-9a-f]{64}", P["film"]["sha256"]) and re.fullmatch(r"AstroLoveArt_[A-Za-z_]+\.mp4", P["film"]["ad"])
            and not E.metin_yasak_kapisi("POST", "/shops/1/listings/1/videos", data={"name": P["film"]["ad"]}, mod="UYARI"))
kontrol("dort film ayri dosya", len({P["film"]["sha256"] for P in GERCEK.values()}) == 4)

for i, (u, P) in enumerate(G.PLAN.items()):
    P["kapak_no"] = 100 * (i + 1) + 1
    P["film"]["sha256"] = hashlib.sha256(f"film {u}".encode()).hexdigest()
    P["film"].pop("video_id", None)
LID = {u: P["ilan"] for u, P in G.PLAN.items()}
A, B = LID["ayniay"], LID["dolunay"]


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
    """film_kod: siradaki yuklemelerin (kod, islendi) listesi, kod 0 = kopma. bozan(S, lid): yazimla birlikte olan yan etki."""
    def __init__(self, kota=900, film_kod=(), sil_kod=(), yavas=0, bozan=None, okuma=None):
        self.kota, self.film_kod, self.sil_kod, self.yavas, self.bozan, self.okuma = kota, list(film_kod), list(sil_kod), yavas, bozan, okuma
        self.yazim, self.no, self.yan, self.istek = [], 1000, {}, 0
        self.dir, self.ilan, self.film = Path(tempfile.mkdtemp()), {}, {}
        for i, (u, lid) in enumerate(LID.items()):
            R = [dict(listing_image_id=100 * (i + 1) + r, rank=r, alt_text=f"alt {r}", url_fullxfull="https://x/k.jpg") for r in range(1, 11)]
            self.ilan[lid] = dict(listing_id=int(lid), shop_id=1, state="active", title="t", description="d", tags=["a"], quantity=999, views=1, updated_timestamp=1, images=R)
            self.film[lid] = []
            y = self.dir / "medya" / u / "film.mp4"
            y.parent.mkdir(parents=True)
            y.write_bytes(f"film {u}".encode())

    def durum(self, u):
        y = self.dir / "durum" / u / "DURUM.json"
        return json.loads(y.read_text(encoding="utf-8")) if y.is_file() else None

    def request(self, method, url, params=None, data=None, json=None, headers=None, timeout=None):
        yol = url.replace(E.API, "")
        self.kota -= 1
        self.istek += 1
        lid, son = re.search(r"/listings/(\d+)", yol)[1], yol.split("/")[-1]
        if method == "GET":
            if self.okuma:
                self.okuma(self, lid, son)
            if yol == f"/listings/{lid}":
                self.ilan[lid]["views"] += 1
                return Yanit(self.ilan[lid], self.kota)
            if son == "videos":
                for v in self.film[lid]:
                    if v["video_state"] == "isleniyor":
                        self.yavas -= 1
                        if self.yavas <= 0:
                            v["video_state"] = "active"
                return Yanit(dict(results=self.film[lid]), self.kota)
            assert son in ("personalization", "properties", "inventory", "files", "variation-images"), yol
            return Yanit(self.yan.setdefault((lid, son), dict(results=[1])), self.kota)
        self.yazim.append((method, yol))
        assert method == "DELETE" and re.fullmatch(rf"/shops/1/listings/{lid}/videos/\d+", yol), (method, yol)
        kod, isle = self.sil_kod.pop(0) if self.sil_kod else (204, True)
        if isle:
            self.film[lid] = [v for v in self.film[lid] if v["video_id"] != int(son)]
        return Yanit({}, self.kota, kod)

    def post(self, url, files=None, data=None, headers=None, timeout=None):
        yol = url.replace(E.API, "")
        self.kota -= 1
        self.istek += 1
        lid = re.search(r"/listings/(\d+)", yol)[1]
        assert yol == f"/shops/1/listings/{lid}/videos" and list(files) == ["video"] and list(data) == ["name"]
        self.yazim.append(("YUKLE", yol))
        self.no += 1
        ic = files["video"][1].read().decode()
        kod, isle = self.film_kod.pop(0) if self.film_kod else (201, True)
        if isle:
            self.film[lid] = self.film[lid] + [dict(video_id=self.no, video_state="isleniyor" if self.yavas else "active", ic=ic)]
        if self.bozan:
            self.bozan(self, lid)
        if kod == 0:
            raise KOPUK
        return Yanit(dict(video_id=self.no) if kod < 300 else dict(error="x"), self.kota, kod)


def kos(S, mod="yaz", urun="ayniay", confirm=None, uzak=""):
    E.requests.request, E.requests.post, E.TokenStore = S.request, S.post, Token
    S.out = Path(tempfile.mkdtemp())
    try:
        return G.main(["--mod", mod, "--urun", urun, "--confirm", G.CONFIRM.get(mod, "") if confirm is None else confirm, "--medya", str(S.dir / "medya"), "--durum", str(S.dir / "durum"), "--out", str(S.out), "--uzak", uzak])
    except SystemExit as e:
        return str(e.code)


def durdu(r, soz):
    return isinstance(r, str) and soz in r


def tamam(S, u):
    d, V = S.durum(u), S.film[LID[u]]
    return [v["ic"] for v in V] == [f"film {u}"] and d["film_no"] == str(V[0]["video_id"]) and d["listing_id"] == LID[u] and not {"film_suren", "film_sil", "taban"} & set(d)


def yukleme(S):
    return sum(m == "YUKLE" for m, _ in S.yazim)


S = Sahte()
r = kos(S)
print(f"  olcum: tek ilan {S.istek} istek")
kontrol("yaz: tek yukleme, dogru ilan, kayit canliyla ayni", r == 0 and tamam(S, "ayniay") and S.yazim == [("YUKLE", f"/shops/1/listings/{A}/videos")])
kontrol("yaz: yedek ve son hal dosyalari", all((S.out / "ayniay" / x).is_file() for x in ("ILK.json", "ONCE.json", "SONRA.json")))
kontrol("ikinci kosu hicbir sey yazmaz", kos(S) == 0 and yukleme(S) == 1)
kontrol("geri: yalniz bizim film silinir, kayit bos", kos(S, "geri") == 0 and S.film[A] == [] and S.yazim[-1] == ("DELETE", f"/shops/1/listings/{A}/videos/1001") and set(S.durum("ayniay")) == {"listing_id"})
kontrol("geri: silinecek bir sey yoksa yazim yok", kos(S, "geri") == 0 and len(S.yazim) == 2)
kontrol("geri'den sonra yeniden yaz", kos(S) == 0 and tamam(S, "ayniay"))
S = Sahte()
r = kos(S, urun="kalan")
print(f"  olcum: uc ilan {S.istek} istek")
kontrol("kalan: oteki uc ilan, ilk ilana dokunulmaz", r == 0 and all(tamam(S, u) for u in ("dolunay", "gokmetro", "akor")) and S.film[A] == [] and yukleme(S) == 3)
S = Sahte()
kontrol("kuru: yazim yok, kapak numarasi ve is yazilir", kos(S, "kuru") == 0 and not S.yazim and json.loads((S.out / "PLAN.json").read_text(encoding="utf-8"))["ayniay"]["kapak_no"] == 101)
G.PLAN["ayniay"]["kapak_no"] = None
kontrol("kapak numarasi plansizken kuru gecer, yaz DUR", kos(Sahte(), "kuru") == 0 and durdu(kos(S), "kapak numarasi yok") and not S.yazim)
G.PLAN["ayniay"]["kapak_no"] = 101

for ad, soz, boz in (("baska film varsa", "taninmayan film", lambda S: S.film[A].append(dict(video_id=5, video_state="active"))),
                     ("taslaksa", "yayindaki ilani degil", lambda S: S.ilan[A].update(state="draft")),
                     ("baska magazanin ilaniysa", "yayindaki ilani degil", lambda S: S.ilan[A].update(shop_id=2)),
                     ("kapak degismisse", "kapak plandaki degil", lambda S: S.ilan[A]["images"][0].update(listing_image_id=9)),
                     ("film dosyasi farkliysa", "film dosyasi", lambda S: (S.dir / "medya/ayniay/film.mp4").write_bytes(b"x")),
                     ("kota yetmezse", "kalan kota", lambda S: setattr(S, "kota", G.ISTEK + 16))):
    S = Sahte()
    boz(S)
    r = kos(S)
    kontrol(f"{ad}: DUR, yazim yok", durdu(r, "FAIL" if soz not in ("film dosyasi", "kalan kota") else soz) and not S.yazim and (soz in ("film dosyasi", "kalan kota") or soz in json.dumps(json.loads((S.out / "PLAN.json").read_text(encoding="utf-8")), ensure_ascii=False)))
S = Sahte()
S.film[B].append(dict(video_id=5, video_state="active"))
kontrol("kalan: birinde sorun varsa hicbirine yazilmaz", durdu(kos(S, urun="kalan"), "on kontrol FAIL") and not S.yazim)
S = Sahte()
kontrol("yanlis confirm: DUR, istek yok", durdu(kos(S, confirm="X"), "--confirm") and S.istek == 0)
SAY = {"n": 0}


def sonradan(S, lid, son):                              # on okumalardan sonra, yuklemeden hemen once panelden film eklenmis
    SAY["n"] += son == "videos"
    if SAY["n"] == 3 and not S.film[lid]:
        S.film[lid].append(dict(video_id=5, video_state="active"))


S = Sahte(okuma=sonradan)
kontrol("yuklemeden hemen once film cikarsa: DUR, yazim yok", durdu(kos(S), "yuklemeden once degisti") and not S.yazim)

S = Sahte(film_kod=[(400, False)])
kontrol("ilk 400 gecici: ikinci deneme PASS", kos(S) == 0 and tamam(S, "ayniay"))
for kodlar in ([(413, False)], [(400, False)] * 2, [(403, False)]):
    S = Sahte(film_kod=kodlar)
    r = kos(S)
    kontrol(f"kesin ret {kodlar[0][0]}: {len(kodlar)} deneme, DUR, kayit temiz; sonraki kosu yukler", durdu(r, str(kodlar[0][0])) and yukleme(S) == len(kodlar) and set(S.durum("ayniay")) == {"listing_id"} and kos(S) == 0 and tamam(S, "ayniay"))
S = Sahte(film_kod=[(0, True)])
kontrol("cevap koptu ama yuklendi: tek film, PASS", kos(S) == 0 and tamam(S, "ayniay") and yukleme(S) == 1)
S = Sahte(film_kod=[(503, False)])
r = kos(S)
kontrol("cevap belirsiz: ayni kosuda ikinci yukleme YOK, DUR; sonraki kosu film hala yoksa yukler", durdu(r, "yayinda gorunmuyor") and yukleme(S) == 1 and "film_suren" in S.durum("ayniay") and kos(S) == 0 and tamam(S, "ayniay"))
S = Sahte(film_kod=[(503, False)])
kos(S)
S.film[A] = [dict(video_id=777, video_state="active", ic="film ayniay")]
n = yukleme(S)
kontrol("... numarasi bilinmeyen film sahiplenilmez ve silinmez", durdu(kos(S), "FAIL") and durdu(kos(S, "geri"), "FAIL") and yukleme(S) == n and len(S.film[A]) == 1)
G.PLAN["ayniay"]["film"]["video_id"] = 777
kontrol("... gozle teyit plana yazilinca surer, ikinci kez yuklenmez", kos(S) == 0 and tamam(S, "ayniay") and yukleme(S) == n)
(S.dir / "durum/ayniay/DURUM.json").unlink()
kontrol("kayit kaybolursa plandaki teyitli numara kabul edilir ve kayda gecer", kos(S) == 0 and yukleme(S) == n and tamam(S, "ayniay"))
(S.dir / "durum/ayniay/DURUM.json").unlink()
kontrol("... geri de calisir", kos(S, "geri") == 0 and S.film[A] == [])
kontrol("canlida olmayan plan numarasi yok sayilir: normal yukleme", kos(S) == 0 and tamam(S, "ayniay") and S.film[A][0]["video_id"] != 777)
del G.PLAN["ayniay"]["film"]["video_id"]
S.film[A][0]["video_id"] = 888
(S.dir / "durum/ayniay/DURUM.json").unlink()
kontrol("kayit yok, plan numarasi yok: canlidaki filme dokunulmaz", durdu(kos(S, "geri"), "FAIL") and durdu(kos(S), "FAIL") and len(S.film[A]) == 1)
GEC = {"n": 0}


def gec(S, lid, son):                                    # onceki kosunun filmi ancak yeni kosu beklerken ortaya cikar
    GEC["n"] += son == "videos"
    if GEC["n"] == 5:
        S.film[lid].append(dict(video_id=778, video_state="isleniyor", ic="film ayniay"))


S = Sahte(film_kod=[(503, False)])
kos(S)
S.okuma = gec
kontrol("onceki yukleme gec ortaya cikarsa ikinci kez yuklenmez", durdu(kos(S), "ortaya cikti") and yukleme(S) == 1)
S = Sahte(film_kod=[(503, False)])
kos(S)
kontrol("geri: cevapsiz yuklemeden vazgecilir, Etsy'ye yazim yok, kayit temiz", kos(S, "geri") == 0 and len(S.yazim) == 1 and set(S.durum("ayniay")) == {"listing_id"})
S = Sahte(film_kod=[(503, False)])
kos(S)
GEC["n"], S.okuma = 0, gec
kontrol("... film o sirada ortaya cikarsa DUR, silme yok", durdu(kos(S, "geri"), "ortaya cikti") and len(S.yazim) == 1 and "film_suren" in S.durum("ayniay"))
S = Sahte()
KES = {"acik": True}


def kopuk_son(S, lid, son):
    if KES["acik"] and S.film[lid] and son == "files":
        raise KOPUK


S.okuma = kopuk_son
r = kos(S)
KES["acik"] = False
kontrol("son okuma kopuksa FAIL; sonraki kosu yuklemeden tamamlar, taban kalmaz", durdu(r, "okunamadi") and "taban" in S.durum("ayniay") and kos(S) == 0 and tamam(S, "ayniay") and yukleme(S) == 1)
S = Sahte(yavas=10 ** 6, bozan=lambda S, lid: S.ilan[lid].update(title="bozuldu"))
kos(S)
S.yavas, S.bozan = 1, None
r = kos(S)
kontrol("ilk yarim kosuda bozulan alan ikinci kosuda yakalanir, sonra kilit kalmaz", durdu(r, "ilan.title") and kos(S) == 0 and yukleme(S) == 1)
S = Sahte()
K.kaydet(S.dir / "durum/ayniay", "DURUM.json", dict(listing_id=B))
kontrol("kayit baska ilaninsa DUR", durdu(kos(S), "FAIL") and not S.yazim)
S = Sahte()
kos(S)
S.film[A][0]["video_state"] = "isleniyor"
S.yavas = 10 ** 6
kontrol("kayitli film yayinda degilse PASS denmez", durdu(kos(S), "yayinda gorunmuyor") and yukleme(S) == 1)
SON = {"acik": False}


def sonda_yok(S, lid, son):                              # film yayinda gorunduktan sonra, son okumada kaybolur
    if son == "files" and S.film[lid]:
        S.film[lid] = []
    if son == "videos" and SON["acik"]:
        S.film[lid] = []
    SON["acik"] = SON["acik"] or bool(S.film[lid])


S = Sahte(okuma=sonda_yok)
kontrol("son okumada film yoksa FAIL", durdu(kos(S), "geri okuma FAIL: ['film']"))
kontrol("ISTEK en kotu kosuyu karsilar, esik calisir", 95 <= G.ISTEK)
G.EN_BUYUK = 5
S = Sahte()
kontrol("100 MB ustu film: DUR, istek yok", durdu(kos(S), "buyuk") and S.istek == 0)
G.EN_BUYUK = 100_000_000
S = Sahte(yavas=6)
kontrol("film islenirken beklenir", kos(S) == 0 and tamam(S, "ayniay"))
S = Sahte(yavas=10 ** 6)
r = kos(S)
S.yavas = 1
kontrol("film hic yayina cikmazsa DUR; sonraki kosu ayni filmi bekler, ikinci kez yuklemez", durdu(r, "yayinda gorunmuyor") and kos(S) == 0 and tamam(S, "ayniay") and yukleme(S) == 1)
S = Sahte()
kos(S)
S.film[A] = []
kontrol("bizim film elle silinmisse yaz DUR, geri kaydi temizler, yaz yeniden ekler", durdu(kos(S), "FAIL") and yukleme(S) == 1 and kos(S, "geri") == 0 and kos(S) == 0 and tamam(S, "ayniay"))
for alan, deger in (("title", "baska"), ("description", "baska"), ("state", "inactive"), ("tags", [])):
    S = Sahte(bozan=lambda S, lid, a=alan, d=deger: S.ilan[lid].update({a: d}))
    kontrol(f"yazimla birlikte {alan} degisirse FAIL", durdu(kos(S), "geri okuma FAIL"))
S = Sahte(bozan=lambda S, lid: S.ilan[lid]["images"].pop())
kontrol("yazimla birlikte gorsel eksilirse FAIL", durdu(kos(S, urun="kalan"), "geri okuma FAIL") and yukleme(S) == 1)
S = Sahte(sil_kod=[(403, False)])
kos(S)
kontrol("geri kesin ret: film ve kayit durur", durdu(kos(S, "geri"), "403") and tamam(S, "ayniay") and kos(S, "geri") == 0 and S.film[A] == [])
S = Sahte(sil_kod=[(500, False)] * 9)
kos(S)
r = kos(S, "geri")
S.sil_kod.clear()
kontrol("geri islenmezse DUR; yarim geri varken yaz yok; geri tamamlar", durdu(r, "hala listede") and durdu(kos(S), "FAIL") and kos(S, "geri") == 0 and S.film[A] == [])
S = Sahte(film_kod=[(503, False)])
kos(S)
G.PLAN["ayniay"]["film"]["sha256"], asil = hashlib.sha256(b"yeni").hexdigest(), G.PLAN["ayniay"]["film"]["sha256"]
(S.dir / "medya/ayniay/film.mp4").write_bytes(b"yeni")
n = yukleme(S)
kontrol("yarim yukleme varken plan filmi degisirse DUR", durdu(kos(S), "FAIL") and yukleme(S) == n)
G.PLAN["ayniay"]["film"]["sha256"] = asil

CAGRI = []


class R:
    def __init__(self, k):
        self.returncode = k


F.subprocess.run = lambda c, **k: CAGRI.append(c) or R(1)
S = Sahte()
kontrol("kayit Drive'a yazilamazsa yuklenmez", durdu(kos(S, uzak="gdrive:K"), "Drive'a yazilamadi") and not S.yazim and CAGRI[0][-1] == "gdrive:K/ayniay/DURUM.json")
api = F.Istemci.__new__(F.Istemci)
api.izin = None
for m, y in (("PATCH", f"/shops/1/listings/{A}"), ("DELETE", f"/shops/1/listings/{A}/images/1"), ("POST", f"/shops/1/listings/{A}/images")):
    try:
        api._izin(m, y, None)
        ok = False
    except SystemExit as e:
        ok = "YASAK" in str(e)
    kontrol(f"izinsiz yazim yasak: {m} {y.split('/')[-1]}", ok)

print(f"SONUC: {'FAIL ' + str(HATA) if HATA else 'PASS'}")
sys.exit(1 if HATA else 0)
