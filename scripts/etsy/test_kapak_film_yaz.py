#!/usr/bin/env python3
"""kapak_film_yaz testi: ag KAPALI, gercek istemci (etsy_common), sahte requests. Kullanim: python3 scripts/etsy/test_kapak_film_yaz.py"""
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
import kapak_film_yaz as F  # noqa: E402

E, K = F.E, F.K
E.mask = lambda v: None
E.time.sleep = F.time.sleep = K.time.sleep = lambda n: None
os.environ.update(ETSY_API_KEY="k", ETSY_SHARED_SECRET="s", ETSY_SHOP_ID="1", TOKEN_FILE="yok")
KOK = Path(__file__).resolve().parent
KOPUK = E.requests.exceptions.ConnectionError("koptu")
HATA = []


def kontrol(ad, ok):
    print(("PASS " if ok else "FAIL ") + ad)
    if not ok:
        HATA.append(ad)


GERCEK = copy.deepcopy(F.PLAN)
for u, P in GERCEK.items():
    Q = json.loads((KOK / P["plan"]).read_text(encoding="utf-8"))
    g = Q["gorseller"][0]
    kontrol(f"{u}: planin bir tarafi urunun kendi planiyla ayni", any(t and (t["kapak"]["sha256"], t["kapak"]["alt"], t["film"]["sha256"], t["film"]["ad"]) == (g["sha256"], g["alt"], Q["film"]["sha256"], Q["film"]["dosya"]) for t in (P["eski"], P["yeni"])))
    for t in filter(None, (P["eski"], P["yeni"])):
        kontrol(f"{u}: alt metin temiz, sha tam", not E.metin_yasak_kapisi("POST", "/shops/1/listings/1/images", data={"alt_text": t["kapak"]["alt"]}, mod="UYARI") and not re.search("[–—]", t["kapak"]["alt"])
                and all(re.fullmatch("[0-9a-f]{64}", t[n]["sha256"]) for n in ("kapak", "film")))
kontrol("ilan numaralari", {u: P["ilan"] for u, P in GERCEK.items()} == {"uclu": "4647162792", "ana": "4647046047"})

VERI = {(t, n): f"{t} {n}".encode() for t in ("eski", "yeni") for n in ("kapak", "film")}
SHA = {k: hashlib.sha256(v).hexdigest() for k, v in VERI.items()}
for u in F.PLAN:
    F.PLAN[u].update({t: dict(kapak=dict(sha256=SHA[t, "kapak"], alt=f"{t} cover & text"), film=dict(sha256=SHA[t, "film"], ad=f"{t}.mp4")) for t in ("eski", "yeni")})
F.PLAN["ana"]["eski"]["film"]["video_id"] = 502           # ana ilanin kaydinda numara yok
LID = {u: P["ilan"] for u, P in F.PLAN.items()}
UN = {v: k for k, v in LID.items()}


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
    """bozan(S, lid, tur): yazimla birlikte olan yan etki. film_kod: siradaki film yuklemelerinin (kod, islendi) listesi; kod 0 = kopma."""
    def __init__(self, kota=900, bozan=None, film_kod=(), kapak_kod=(), sil_kod=(), bag_duser=False, bayat_film=0, yavas=0):
        self.kota, self.bozan, self.film_kod, self.kapak_kod, self.sil_kod, self.bag_duser, self.bayat_film, self.yavas = kota, bozan, list(film_kod), list(kapak_kod), list(sil_kod), bag_duser, bayat_film, yavas
        self.yazim, self.no, self.yan, self.eski_film = [], 1000, {}, {}
        self.dir = Path(tempfile.mkdtemp())
        self.ilan, self.film, self.bag = {}, {}, {}
        for i, (u, lid) in enumerate(LID.items()):
            n = 20 if u == "uclu" else 18
            R = [dict(listing_image_id=100 * (i + 1) + r, rank=r, alt_text="eski cover &amp; text" if r == 1 else f"alt {r}", full_width=2000, full_height=2000) for r in range(1, n + 1)]
            self.ilan[lid] = dict(listing_id=int(lid), shop_id=1, state="active", title="t", description="d &amp; e", tags=["a"], quantity=999, views=1, updated_timestamp=1, images=R)
            self.film[lid] = [dict(video_id=501 + i, video_state="active")]
            self.bag[lid] = [dict(property_id=200, value_id=v, value="x", image_id=100 * (i + 1) + 12 + v) for v in range(1, 7)] if u == "ana" else []
            d = dict(listing_id=lid, gorsel={str(r): SHA["eski", "kapak"] if r == 1 else f"s{r}" for r in range(1, n + 1)}, kimlik={str(x["rank"]): x["listing_image_id"] for x in R}, film_deneme=SHA["eski", "film"], yayin_deneme=True)
            if u == "uclu":
                d["film_no"] = "501"
            K.kaydet(self.dir / "durum" / u, "DURUM.json", d)
            for (t, ne), b in VERI.items():
                y = self.dir / "medya" / u / t / ("kapak.jpg" if ne == "kapak" else "film.mp4")
                y.parent.mkdir(parents=True, exist_ok=True)
                y.write_bytes(b)

    def durum(self, u, **k):
        y = self.dir / "durum" / u / "DURUM.json"
        d = json.loads(y.read_text(encoding="utf-8"))
        if k:
            d.update(k)
            K.kaydet(y.parent, y.name, d)
        return d

    def yan_etki(self, lid, tur):
        if self.bozan:
            self.bozan(self, lid, tur)

    def request(self, method, url, params=None, data=None, json=None, headers=None, timeout=None):
        yol = url.replace(E.API, "")
        self.kota -= 1
        lid = re.search(r"/listings/(\d+)", yol)[1]
        son = yol.split("/")[-1]
        if method == "GET":
            if yol == f"/listings/{lid}":
                return Yanit(self.ilan[lid] if params else {k: v for k, v in self.ilan[lid].items() if k != "images"}, self.kota)
            if son == "videos":
                if self.bayat_film and lid in self.eski_film:
                    self.bayat_film -= 1
                    return Yanit(dict(results=self.eski_film[lid]), self.kota)
                for v in self.film[lid]:
                    if v["video_state"] == "isleniyor":
                        self.yavas -= 1
                        if self.yavas <= 0:
                            v["video_state"] = "active"
                return Yanit(dict(results=self.film[lid]), self.kota)
            if son == "variation-images":
                return Yanit(dict(results=self.bag[lid]), self.kota)
            assert son in ("personalization", "properties", "inventory", "files"), yol
            return Yanit(self.yan.setdefault((lid, son), dict(results=[1])), self.kota)
        self.yazim.append((method, yol, data or json))
        if method == "DELETE":
            no = int(son)
            assert yol == f"/shops/1/listings/{lid}/videos/{no}"
            kod, isle = self.sil_kod.pop(0) if self.sil_kod else (204, True)
            if isle:
                self.eski_film[lid] = copy.deepcopy(self.film[lid])
                self.film[lid] = [v for v in self.film[lid] if v["video_id"] != no]
            self.yan_etki(lid, "sil")
            return Yanit({}, self.kota, kod)
        assert method == "POST" and son == "variation-images", (method, yol)
        self.bag[lid] = [dict(x, value="x") for x in json["variation_images"]]
        return Yanit(dict(results=self.bag[lid]), self.kota)

    def post(self, url, files=None, data=None, headers=None, timeout=None):
        yol = url.replace(E.API, "")
        self.kota -= 1
        lid, son = re.search(r"/listings/(\d+)", yol)[1], yol.split("/")[-1]
        ad, f, tip = next(iter(files.values()))
        ic = f.read()
        self.yazim.append(("YUKLE", yol, data, ic))
        self.no += 1
        if son == "images":
            assert list(files) == ["image"] and data["rank"] == "1" and data["overwrite"] == "true" and tip == "image/jpeg"
            kod, isle = self.kapak_kod.pop(0) if self.kapak_kod else (201, True)
            if isle:
                self.ilan[lid]["images"][0] = dict(listing_image_id=self.no, rank=1, alt_text=html.escape(data["alt_text"]), full_width=2000, full_height=2000)
                if self.bag_duser:
                    self.bag[lid] = []
            self.yan_etki(lid, "kapak")
        else:
            assert son == "videos" and list(files) == ["video"] and tip == "video/mp4"
            kod, isle = self.film_kod.pop(0) if self.film_kod else (201, True)
            if isle:
                self.film[lid] = self.film[lid] + [dict(video_id=self.no, video_state="isleniyor" if self.yavas else "active", ic=ic.decode())]
            self.yan_etki(lid, "film")
        if kod == 0:
            raise KOPUK
        return Yanit(dict(video_id=self.no, listing_image_id=self.no) if kod < 300 else dict(error="x"), self.kota, kod)


def kos(S, mod="yaz", urun="ikisi", confirm=None, ek=()):
    E.requests.request, E.requests.post, E.TokenStore = S.request, S.post, Token
    S.out = Path(tempfile.mkdtemp())
    try:
        return F.main(["--mod", mod, "--urun", urun, "--confirm", F.CONFIRM.get(mod, "") if confirm is None else confirm, "--medya", str(S.dir / "medya"), "--durum", str(S.dir / "durum"), "--out", str(S.out), *ek])
    except SystemExit as e:
        return str(e.code)


def durdu(r, soz):
    return isinstance(r, str) and soz in r


def hal(S, u):
    """-> (kapagin alt metni, filmin icerigi listesi)"""
    lid = LID[u]
    return html.unescape(S.ilan[lid]["images"][0]["alt_text"]), [v.get("ic", "ilk") for v in S.film[lid]]


def tutar(S, u, t):
    d = S.durum(u)
    return d["gorsel"]["1"] == SHA[t, "kapak"] and d["kimlik"]["1"] == S.ilan[LID[u]]["images"][0]["listing_image_id"] and d["film_deneme"] == SHA[t, "film"] and [str(v["video_id"]) for v in S.film[LID[u]]] == [d["film_no"]] \
        and not {"film_sil", "film_suren", "kapak_suren"} & set(d) and d["yayin_deneme"] is True


YENI, UCLU, ANA = ("yeni cover & text", ["yeni film"]), LID["uclu"], LID["ana"]
S = Sahte()
r = kos(S)
kontrol("yaz: iki ilanda kapak ve film yeni, kayit canliyla ayni", r == 0 and all(hal(S, u) == YENI and tutar(S, u, "yeni") for u in LID))
kontrol("yaz: istekler ve sirasi (ilan basina kapak, eski filmi sil, yeni film)", [(m, y) for m, y, *_ in S.yazim] == [x for lid, no in ((UCLU, 501), (ANA, 502)) for x in (
    ("YUKLE", f"/shops/1/listings/{lid}/images"), ("DELETE", f"/shops/1/listings/{lid}/videos/{no}"), ("YUKLE", f"/shops/1/listings/{lid}/videos"))])
kontrol("yaz: yuklenen dosya icerigi", [x[3] for x in S.yazim if x[0] == "YUKLE"] == [b"yeni kapak", b"yeni film"] * 2)
kontrol("yaz: yedek ve son hal dosyalari", all((S.out / u / x).is_file() for u in LID for x in ("ILK.json", "ONCE.json", "SONRA.json")) and json.loads((S.out / "uclu/ONCE.json").read_text(encoding="utf-8"))["film"]["results"][0]["video_id"] == 501)
kontrol("ikinci kosu hicbir sey yazmaz", kos(S) == 0 and len(S.yazim) == 6)
r = kos(S, "geri")
kontrol("geri: eski kapak ve film, kayit ayni", r == 0 and all(hal(S, u) == ("eski cover & text", ["eski film"]) and tutar(S, u, "eski") for u in LID))
kontrol("geri'den sonra yeniden yaz", kos(S) == 0 and all(hal(S, u) == YENI and tutar(S, u, "yeni") for u in LID))
S = Sahte()
kontrol("tek ilan secilince otekine dokunulmaz", kos(S, urun="uclu") == 0 and hal(S, "uclu") == YENI and hal(S, "ana") == ("eski cover & text", ["ilk"]) and all(UCLU in x[1] for x in S.yazim))
S = Sahte()
kontrol("kuru: yazim yok, plan yazilir", kos(S, "kuru") == 0 and not S.yazim and json.loads((S.out / "PLAN.json").read_text(encoding="utf-8"))["ana"]["film_no"] == ["502"])

S = Sahte(bag_duser=True)
once = F.bag(dict(results=S.bag[ANA]))
kontrol("renk bagi dusurse yedekten geri yazilir", kos(S, urun="ana") == 0 and F.bag(dict(results=S.bag[ANA])) == once != [])
S = Sahte(kapak_kod=[(500, True)])
kontrol("kapak cevabi 5xx: tekrar guvenli, PASS", kos(S, urun="uclu") == 0 and tutar(S, "uclu", "yeni"))
S = Sahte(kapak_kod=[(400, False)] * 3)
kontrol("kapak kesin ret: film degismez, kayit temiz", durdu(kos(S), "400") and hal(S, "uclu") == ("eski cover & text", ["ilk"]) and "kapak_suren" not in S.durum("uclu") and len(S.yazim) == 3)
S = Sahte(kapak_kod=[(500, False)] * 3)
r = kos(S)
kontrol("kapak belirsiz ve degismemis: DUR, sonraki kosu tamamlar", durdu(r, "kapak beklendigi gibi degismedi") and len(S.yazim) == 3 and kos(S) == 0 and all(tutar(S, u, "yeni") for u in LID))

S = Sahte(film_kod=[(400, False)])
kontrol("film ilk 400 gecici: ikinci deneme PASS", kos(S, urun="uclu") == 0 and tutar(S, "uclu", "yeni"))
S = Sahte(film_kod=[(400, False)] * 2)
r = kos(S)
kontrol("film kesin ret: eski film geri yuklenir, ana ilana gecilmez", durdu(r, "onceki film geri yuklendi") and hal(S, "uclu") == ("yeni cover & text", ["eski film"]) and S.durum("uclu")["film_deneme"] == SHA["eski", "film"]
        and S.durum("uclu")["film_no"] == str(S.film[UCLU][0]["video_id"]) and not any(ANA in x[1] for x in S.yazim))
kontrol("... sonraki kosu yeni filmi yukler", kos(S) == 0 and all(hal(S, u) == YENI and tutar(S, u, "yeni") for u in LID))
S = Sahte(film_kod=[(0, True)])
kontrol("film cevabi koptu ama yuklendi: tek film, PASS", kos(S, urun="uclu") == 0 and tutar(S, "uclu", "yeni") and hal(S, "uclu") == YENI)
S = Sahte(film_kod=[(503, False)])
kontrol("film 503 ve filmsiz: bir kez daha dener", kos(S, urun="uclu") == 0 and tutar(S, "uclu", "yeni"))
S = Sahte(film_kod=[(503, False)] * 2)
r = kos(S, urun="uclu")
kontrol("film iki kez belirsiz: DUR; sonraki kosu kaldigi yerden, kapak yeniden yuklenmez", durdu(r, "yayinda gorunmuyor") and S.film[UCLU] == [] and kos(S, urun="uclu") == 0 and tutar(S, "uclu", "yeni") and sum(x[1].endswith("/images") for x in S.yazim) == 1)
S = Sahte(film_kod=[(503, False)] * 2)
kos(S, urun="uclu")
S.film[UCLU] = [dict(video_id=777, video_state="active", ic="yeni film")]
r = kos(S, urun="uclu")
kontrol("... numarasi bilinmeyen film sahiplenilmez, DUR", durdu(r, "beklenmeyen film") and durdu(kos(S, "geri", "uclu"), "beklenmeyen film") and len(S.film[UCLU]) == 1)
F.PLAN["uclu"]["yeni"]["film"]["video_id"] = 777
kontrol("... gozle teyit plana yazilinca surer, ikinci kez yuklenmez", kos(S, urun="uclu") == 0 and tutar(S, "uclu", "yeni") and sum(x[1].endswith("/videos") for x in S.yazim) == 2)
del F.PLAN["uclu"]["yeni"]["film"]["video_id"]
S = Sahte(film_kod=[(503, False)] * 2)
kos(S, urun="uclu")
kontrol("... yarim halden geri donulur", kos(S, "geri", "uclu") == 0 and hal(S, "uclu") == ("eski cover & text", ["eski film"]) and tutar(S, "uclu", "eski"))
S = Sahte(sil_kod=[(403, False)])
r = kos(S, urun="uclu")
kontrol("silme kesin ret: eski film durur, yeni yuklenmez, kayit temiz", durdu(r, "403") and hal(S, "uclu")[1] == ["ilk"] and "film_sil" not in S.durum("uclu") and not any(x[1].endswith("/videos") for x in S.yazim))
S = Sahte(sil_kod=[(500, False)] * 9)
r = kos(S, urun="uclu")
kontrol("silme islenmezse yeni film yuklenmez; sonraki kosu tamamlar", durdu(r, "hala listede") and not any(x[1].endswith("/videos") for x in S.yazim) and (S.sil_kod.clear() or kos(S, urun="uclu") == 0) and tutar(S, "uclu", "yeni"))
S = Sahte(bayat_film=5)
kontrol("bayat film listesi beklenir", kos(S, urun="uclu") == 0 and tutar(S, "uclu", "yeni"))
S = Sahte(yavas=4)
kontrol("film islenirken beklenir", kos(S, urun="uclu") == 0 and tutar(S, "uclu", "yeni"))
S = Sahte(yavas=10 ** 6)
r = kos(S, urun="uclu")
kontrol("film hic yayina cikmazsa DUR, ikinci kez yuklenmez", durdu(r, "yayinda gorunmuyor") and sum(x[1].endswith("/videos") for x in S.yazim) == 1)


def on(ad, soz, f=None, mod="yaz", **k):
    S = Sahte(**k)
    f and f(S)
    kontrol(f"DUR, yazim yok: {ad}", durdu(kos(S, mod), soz) and not S.yazim)


on("ana ilan taslak (ucluye de yazilmaz)", "yayindaki ilani degil", lambda s: s.ilan[ANA].update(state="draft"))
on("baska magaza", "yayindaki ilani degil", lambda s: s.ilan[UCLU].update(shop_id=2))
on("kapak elle degismis", "canlidaki kapak kayittaki degil", lambda s: s.ilan[UCLU]["images"][0].update(listing_image_id=5))
on("kayittaki kapak taninmiyor", "canlidaki kapak kayittaki degil", lambda s: s.durum("uclu", gorsel={"1": "x"}))
on("5. gorsel elle degismis", "2. ve sonraki", lambda s: s.ilan[UCLU]["images"][4].update(listing_image_id=5))
on("gorsel eksik", "19 gorsel", lambda s: s.ilan[UCLU]["images"].pop())
on("gorsel sirasi bosluklu", "gorsel var", lambda s: s.ilan[UCLU]["images"][19].update(rank=21))
on("film baska", "canlidaki film", lambda s: s.film[ANA][0].update(video_id=9))
on("iki film", "canlidaki film", lambda s: s.film[ANA].append(dict(video_id=9, video_state="active")))
on("film yok", "canlidaki film", lambda s: s.film[ANA].clear())
on("kayittaki film taninmiyor", "kayittaki film", lambda s: s.durum("uclu", film_deneme="x"))
on("kayit baska ilanin", "kayit baska", lambda s: s.durum("uclu", listing_id="1"))
on("yarim silmeden sonra baska film", "beklenmeyen film", lambda s: (s.durum("uclu", film_sil="501"), s.film[UCLU][0].update(video_id=9)))
on("yarim yuklemeden sonra iki film", "beklenmeyen film", lambda s: (s.durum("uclu", film_suren="501"), s.film[UCLU].append(dict(video_id=9, video_state="active"))))
on("yarim yuklemeden sonra eski film duruyor", "beklenmeyen film", lambda s: s.durum("uclu", film_suren="501"))
for t, n in VERI:
    on(f"{t} {n} dosyasi farkli", f"{t} {n} dosyasi", lambda s, t=t, n=n: (s.dir / "medya/ana" / t / ("kapak.jpg" if n == "kapak" else "film.mp4")).write_bytes(b"x"))
on("kota az", "kalan kota", kota=300)
S = Sahte()
kontrol("DUR: confirm yok / yanlis", durdu(kos(S, confirm=""), "--confirm") and durdu(kos(S, "geri", confirm="KAPAK_FILM_YAZ"), "--confirm") and not S.yazim)
_y, F.PLAN["ana"]["yeni"] = F.PLAN["ana"]["yeni"], None
on("yeni dosyalar planda yok", "planda yok")
kontrol("yeni yokken kuru calisir", kos(Sahte(), "kuru") == 0)
F.PLAN["ana"]["yeni"] = _y
F.PLAN["uclu"]["yeni"]["kapak"]["alt"] = "museum quality cover"
on("yasak kapak metni", "yasak")
F.PLAN["uclu"]["yeni"]["kapak"]["alt"] = "yeni cover & text"

for ad, b, soz in (("aciklama", lambda s, lid, t: s.ilan[lid].update(description="x"), "aciklama"), ("etiket", lambda s, lid, t: s.ilan[lid].update(tags=[]), "ilan.tags"),
                   ("envanter", lambda s, lid, t: s.yan[(lid, "inventory")].update(results=[]), "envanter"), ("3. gorselin alt metni", lambda s, lid, t: s.ilan[lid]["images"][2].update(alt_text="x"), "oteki gorseller"),
                   ("kapagin alt metni sonradan", lambda s, lid, t: t == "film" and s.ilan[lid]["images"][0].update(alt_text="x"), "'kapak'"),
                   ("durum", lambda s, lid, t: t == "film" and s.ilan[lid].update(state="inactive"), "ilan.state")):
    S = Sahte(bozan=b)
    kontrol(f"yazimla birlikte {ad} degisirse FAIL, ana ilana gecilmez", durdu(kos(S), soz) and not any(ANA in x[1] for x in S.yazim))
for ad, soz, f in (("renk bagi", "renk_gorsel", lambda s: s.bag[ANA].pop()), ("film", "'film'", lambda s: s.film[ANA].append(dict(video_id=9, video_state="active"))),
                   ("filmin durumu", "'film'", lambda s: s.film[ANA][0].update(video_state="processing")), ("kapak numarasi", "'kapak'", lambda s: s.ilan[ANA]["images"][0].update(listing_image_id=9))):
    S = Sahte()
    _istek = S.request

    def _son(method, url, f=f, S=S, _istek=_istek, **k):
        """Film yayina ciktiktan sonraki ilk ilan okumasinda (son geri okuma) degisen alan."""
        if method == "GET" and k.get("params") and any(x[1].endswith("/videos") for x in S.yazim) and not S.yan.get("bozuldu"):
            S.yan["bozuldu"] = True
            f(S)
        return _istek(method, url, **k)

    S.request = _son
    kontrol(f"is bittikten sonra {ad} farkliysa FAIL", durdu(kos(S, urun="ana"), soz))
S = Sahte(film_kod=[(503, False)])
_istek3, S.kalan = S.request, 3


def _bayat_eski(method, url, **k):
    """Cevabi gelmeyen yuklemeden sonraki ilk okumalar silinen eski filmi gosterir."""
    if method == "GET" and url.endswith("/videos") and S.kalan and any(x[1].endswith("/videos") for x in S.yazim):
        S.kalan -= 1
        return Yanit(dict(results=S.eski_film[UCLU]), S.kota)
    return _istek3(method, url, **k)


S.request = _bayat_eski
kontrol("bayat listedeki eski film yeni sanilmaz", kos(S, urun="uclu") == 0 and S.kalan == 0 and tutar(S, "uclu", "yeni"))
S = Sahte(bozan=lambda s, lid, t: t == "kapak" and s.ilan[lid]["images"].pop())
kontrol("kapakla birlikte gorsel dusurse DUR, film silinmez", durdu(kos(S), "kapak beklendigi gibi degismedi") and all(x[0] != "DELETE" for x in S.yazim))
S = Sahte(bozan=lambda s, lid, t: t == "kapak" and s.film[lid][0].update(video_id=9))
kontrol("film, silmeden once degismisse silinmez", durdu(kos(S), "silinmeden once degisti") and all(x[0] != "DELETE" for x in S.yazim))

UZAK = []


class Surec:
    """rclone taklidi: kod siradaki donus kodlari"""
    kod = []

    @staticmethod
    def run(a, **k):
        UZAK.append((a[:2], a[3], json.loads(Path(a[2]).read_text(encoding="utf-8"))))
        return type("R", (), dict(returncode=Surec.kod.pop(0) if Surec.kod else 0))


F.subprocess = Surec
S = Sahte()
kontrol("kayit her adimda Drive'a; silmeden once film_sil yazili", kos(S, urun="uclu", ek=("--uzak", "uclu=uzak:D")) == 0 and [sorted({"kapak_suren", "film_sil", "film_suren"} & set(x[2])) for x in UZAK] == [[], ["kapak_suren"], [], ["film_sil"], ["film_suren"], ["film_suren"], [], []]
        and {(*x[0], x[1]) for x in UZAK} == {("rclone", "copyto", "uzak:D")} and UZAK[-1][2] == S.durum("uclu"))
S, Surec.kod = Sahte(), [0, 0, 0, 1, 1, 1]
r = kos(S, urun="uclu", ek=("--uzak", "uclu=uzak:D"))
kontrol("silme kaydi Drive'a yazilamazsa film silinmez", durdu(r, "Drive'a yazilamadi") and all(x[0] != "DELETE" for x in S.yazim) and "film_sil" not in S.durum("uclu"))

S, Surec.kod = Sahte(), [0, 0, 0, 1, 1]
kontrol("Drive'a iki hatadan sonra yazilirsa surer", kos(S, urun="uclu", ek=("--uzak", "uclu=uzak:D")) == 0 and tutar(S, "uclu", "yeni"))
S, Surec.kod = Sahte(), [0, 0, 0, 0] + [1] * 99
kontrol("eski film silindikten sonra Drive hatasi ilani filmsiz birakmaz", kos(S, urun="uclu", ek=("--uzak", "uclu=uzak:D")) == 0 and tutar(S, "uclu", "yeni"))
S, Surec.kod = Sahte(), [0] + [1] * 3
kontrol("kapak kaydi Drive'a yazilamazsa kapak yuklenmez", durdu(kos(S, urun="uclu", ek=("--uzak", "uclu=uzak:D")), "Drive'a yazilamadi") and not S.yazim)
Surec.kod = []

# yarim kalan kosular
S = Sahte(yavas=10 ** 6)
kos(S, urun="uclu")
gizli, S.film[UCLU] = S.film[UCLU], []
r = kos(S, urun="uclu")
kontrol("yuklenen film listeye hic cikmasa da ikinci kez yuklenmez", durdu(r, "yeniden yuklenmez") and sum(x[1].endswith("/videos") for x in S.yazim) == 1)
S.film[UCLU], S.yavas = gizli, 2
kontrol("... sonra yayina cikinca tamamlanir", kos(S, urun="uclu") == 0 and tutar(S, "uclu", "yeni") and sum(x[1].endswith("/videos") for x in S.yazim) == 1)
S = Sahte(yavas=10 ** 6)
kos(S, urun="uclu")
S.yavas = 2
kontrol("... ya da geri istenirse o film silinip eskisi yuklenir", kos(S, "geri", "uclu") == 0 and hal(S, "uclu") == ("eski cover & text", ["eski film"]) and tutar(S, "uclu", "eski"))
S = Sahte(film_kod=[(503, False)] * 2)
kos(S, urun="uclu")
S.film_kod = [(503, False)] * 2
S.bozan = lambda s, lid, t: t == "film" and s.film[lid].append(dict(video_id=888, video_state="active", ic="yeni film")) if not s.film[lid] else None
r = kos(S, "geri", "uclu")
kontrol("yaz cevapsiz, geri cevapsiz: gec cikan yeni film eski sayilmaz", durdu(r, "yayinda gorunmuyor") and hal(S, "uclu")[1] == ["yeni film"] and "film_no" not in S.durum("uclu"))
S = Sahte(film_kod=[(503, False), (400, False)])
r = kos(S, urun="uclu")
kontrol("cevapsiz denemeden sonraki 400 kesin ret sayilmaz: eski film yuklenmez", durdu(r, "yayinda gorunmuyor") and sum(x[1].endswith("/videos") for x in S.yazim) == 2 and kos(S, urun="uclu") == 0 and tutar(S, "uclu", "yeni"))
S = Sahte(film_kod=[(413, False)] * 2)
kontrol("film cok buyuk (413): eski film geri yuklenir", durdu(kos(S, urun="uclu"), "onceki film geri yuklendi") and hal(S, "uclu")[1] == ["eski film"])
S = Sahte(sil_kod=[(404, True)])
kontrol("silme 404 (zaten silinmis): surer", kos(S, urun="uclu") == 0 and tutar(S, "uclu", "yeni"))
S = Sahte(kapak_kod=[(500, True), (400, False), (400, False)])
kontrol("kapak ilk denemede islendi, sonrakiler 400: kayit canliyla ayni", kos(S, urun="uclu") == 0 and tutar(S, "uclu", "yeni"))
S = Sahte(bozan=lambda s, lid, t: t == "kapak" and s.ilan[lid]["images"][0].update(full_width=None))
kontrol("olcusu yazilmayan kapak kabul edilmez", durdu(kos(S), "kapak beklendigi gibi degismedi"))
S = Sahte(kapak_kod=[(500, True), (400, False), (400, False)], bozan=lambda s, lid, t: t == "kapak" and s.ilan[lid]["images"][0].update(full_width=None))
kontrol("son kod ret ama kapak degismis: yarim kaydi durur", durdu(kos(S, urun="uclu"), "kapak beklendigi gibi degismedi") and "kapak_suren" in S.durum("uclu"))
F.PLAN["uclu"]["yeni"]["kapak"]["alt"] = "eski cover & text"
S = Sahte(kapak_kod=[(500, False)] * 3)
kontrol("alt metin ayni kalsa da degismeyen kapak yeni sayilmaz", durdu(kos(S, urun="uclu"), "kapak beklendigi gibi degismedi") and S.durum("uclu")["gorsel"]["1"] == SHA["eski", "kapak"])
F.PLAN["uclu"]["yeni"]["kapak"]["alt"] = "yeni cover & text"
S, once = Sahte(bag_duser=True, kapak_kod=[(500, False)] * 3), None
S.bozan = lambda s, lid, t: t == "kapak" and s.bag[lid].clear()
once = F.bag(dict(results=copy.deepcopy(S.bag[ANA])))
r = kos(S, urun="ana")
kontrol("kapak yarim kalsa da renk bagi ayni kosuda onarilir", durdu(r, "kapak beklendigi") and F.bag(dict(results=S.bag[ANA])) == once)
S.bag[ANA], S.bozan = [], None
kontrol("... sonraki kosu ilk kosunun bagina gore onarir", kos(S, urun="ana") == 0 and F.bag(dict(results=S.bag[ANA])) == once and "kf_taban" not in S.durum("ana"))
S = Sahte(film_kod=[(503, False)] * 2)
kos(S, urun="uclu")
S.ilan[UCLU]["title"] = "baska"
r = kos(S, urun="uclu")
kontrol("yarim kosudan beri degisen alan sonraki kosuda FAIL ile bildirilir, is tamamlanir; sonra kilit kalmaz", durdu(r, "ilan.title") and tutar(S, "uclu", "yeni") and kos(S, urun="uclu") == 0)
for ad, mod1, kod in (("yeni film ret, eski filmin geri yuklemesi cevapsiz", "yaz", [(400, False)] * 2 + [(503, False)] * 2), ("yaz tamam, geri yuklemesi cevapsiz", "geri", [(503, False)] * 2)):
    for son, t in (("yaz", "yeni"), ("geri", "eski")):
        S = Sahte()
        if mod1 == "geri":
            kos(S, urun="ana")
        S.film_kod = list(kod)
        r = kos(S, mod1, "ana")
        kontrol(f"ana (numara planda): {ad}; sonraki {son} filmi yukler, filmsiz kilit yok", durdu(r, "yayinda gorunmuyor") and S.film[ANA] == [] and kos(S, son, "ana") == 0 and tutar(S, "ana", t))
S = Sahte(kapak_kod=[(400, False)] * 3)
kos(S, urun="ana")
kontrol("kapak kesin ret: taban kayitta kalmaz (sonradan degisen renk bagi geri alinmaz)", "kf_taban" not in S.durum("ana"))
S = Sahte(film_kod=[(503, False)] * 2)
kos(S, urun="ana")
S.ilan[ANA]["images"][13]["listing_image_id"] = 9999
S.durum("ana", kimlik={**S.durum("ana")["kimlik"], "14": 9999})
S.bag[ANA] = [dict(x, image_id=9999 if x["image_id"] == 214 else x["image_id"]) for x in S.bag[ANA]]
n = len(S.yazim)
r = kos(S, urun="ana")
kontrol("silinmis gorsele bag yazilmaz; bir kez FAIL, sonra kilit kalmaz", durdu(r, "renk_gorsel") and not any(x[1].endswith("variation-images") for x in S.yazim[n:]) and tutar(S, "ana", "yeni") and kos(S, urun="ana") == 0)
S = Sahte(film_kod=[(503, False)] * 2)
kos(S, urun="uclu")
S.bag[UCLU] = [dict(property_id=200, value_id=1, value="x", image_id=105)]
kontrol("taban bagsizken bag eklenirse bir kez FAIL, sonra kilit kalmaz", durdu(kos(S, urun="uclu"), "renk_gorsel") and kos(S, urun="uclu") == 0)
S = Sahte(film_kod=[(503, False)] * 2)
kos(S, urun="uclu")
S.film_kod = [(400, False)] * 2
kontrol("onceki yabanci yukleme belirsizken ret: ucuncu film denenmez", durdu(kos(S, "geri", "uclu"), "400") and sum(x[1].endswith("/videos") for x in S.yazim) == 4 and kos(S, "geri", "uclu") == 0 and tutar(S, "uclu", "eski"))
S = Sahte(bag_duser=True)
_istek5 = S.request
S.request = lambda method, url, **k: Yanit(dict(error="x"), S.kota, 400) if method == "POST" else _istek5(method, url, **k)
r = kos(S, urun="ana")
kontrol("renk bagi onarilamazsa FAIL ve taban kalir; sonraki kosu onarir", durdu(r, "renk_gorsel") and "kf_taban" in S.durum("ana") and setattr(S, "request", _istek5) is None and kos(S, urun="ana") == 0 and len(S.bag[ANA]) == 6)
S = Sahte(kota=230)
_istek4 = S.request


def _az_kota(method, url, **k):
    if any(x[1].endswith("/images") for x in S.yazim):
        S.kota = min(S.kota, 60)
    return _istek4(method, url, **k)


S.request = _az_kota
kontrol("kota film icin yetmezse eski film silinmez", durdu(kos(S, urun="uclu"), "film silinmedi") and hal(S, "uclu")[1] == ["ilk"])
S = Sahte()
_post = S.post


def _kota_dur(url, **k):
    if url.endswith("/videos"):
        S.yazim.append(("DENEME", url))
        raise SystemExit("DUR: kota tabani")
    return _post(url, **k)


S.post = _kota_dur
kontrol("yuklemede kota / kilit DUR'u: tekrar ve eski film denenmez", durdu(kos(S, urun="uclu"), "kota tabani") and sum(x[0] == "DENEME" for x in S.yazim) == 1)
S = Sahte()
S.durum("ana", film_deneme=SHA["eski", "film"])
_v = F.PLAN["ana"]["eski"]["film"].pop("video_id")
r = kos(S, "kuru")
kontrol("kuru: numara eksikse PLAN.json yine yazilir, sonuc FAIL", durdu(r, "on kontrol FAIL") and json.loads((S.out / "PLAN.json").read_text(encoding="utf-8"))["ana"]["film_no"] == ["502"])
F.PLAN["ana"]["eski"]["film"]["video_id"] = _v

api = F.Istemci(Token())
E.requests.request, E.requests.post = Sahte().request, Sahte().post
Y = f"/shops/1/listings/{UCLU}"
api.izin = ("DELETE", f"{Y}/videos/501", None)
for ad, is_ in (("baska filmi silme", lambda: api.delete(f"{Y}/videos/502")), ("ilani silme", lambda: api.delete(f"/listings/{UCLU}")), ("aciklama", lambda: api.patch(Y, {"description": "x"})),
                ("izinsiz yukleme", lambda: api.post_file(f"{Y}/images", files={}, data={"rank": "1"}))):
    try:
        is_()
        ok = False
    except SystemExit as e:
        ok = "YASAK" in str(e.code)
    kontrol(f"istemci yasagi: {ad}", ok)

print(f"SONUC {'FAIL ' + str(HATA) if HATA else 'PASS'}")
sys.exit(1 if HATA else 0)
