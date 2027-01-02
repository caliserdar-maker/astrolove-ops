#!/usr/bin/env python3
"""sevgililer_soz testi: ag KAPALI, gercek istemci (etsy_common), sahte requests. Kullanim: python3 scripts/etsy/test_sevgililer_soz.py"""
import copy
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
import sevgililer_soz as D  # noqa: E402

E, K, PLAN = D.E, D.K, D.PLAN
E.mask = lambda v: None
E.time.sleep = K.time.sleep = D.time.sleep = lambda n: None
os.environ.update(ETSY_API_KEY="k", ETSY_SHARED_SECRET="s", ETSY_SHOP_ID="1", TOKEN_FILE="yok")
KOPUK = E.requests.exceptions.ConnectionError("koptu")
HATA = []
LID = {u: P["ilan"] for u, P in PLAN.items()}
ADRES = "https://www.etsy.com/listing/"


def kontrol(ad, ok):
    print(("PASS " if ok else "FAIL ") + ad)
    if not ok:
        HATA.append(ad)


# ---------------------------------------------------------------- plan: Serdar'in onayladigi tablo (SEVGILILER_EKSIKLER.md) burada ELLE yazilidir
V = "Valentine’s Day"
ONAYLI = {  # urun: (ilan, cikan etiketler, giren etiketler, eklenen cumle)
    "dolunay": ("4647845919", "couples questions", "valentines printable", f"A {V} gift for the whole year."),
    "gokdurumu": ("4652655090", "fridge chart", "funny valentine gift", f"A small, funny {V} gift."),
    "gokpasaportu": ("4652658475", "date night book", "valentines printable", f"A {V} gift for stargazers."),
    "gunesay": ("4652653277", "travel game", "valentines day game", f"A {V} game for two."),
    "semboldeste": ("4652655369", "zodiac sign gift", "valentines printable", f"A simple {V} gift."),
    "kararcarki": ("4652725409", "decision spinner", "valentines day game", f"A funny {V} gift."),
    "yildizgozlem": ("4652657643", "zodiac gift", "valentines date idea", f"A simple {V} date idea."),
    "akor": ("4647849783", "instant download", "valentines day gift", f"A gift for {V} or an anniversary."),
    "ayniay": ("4647267092", "countdown chain", "valentines day gift", f"A {V} gift for faraway couples."),
    "kapiaskisi": ("4647633091", "zodiac printable", "funny valentine gift", f"A funny {V} gift."),
    "kayipay": ("4652639234", "celestial gift", "valentines day game", f"A {V} game for two."),
    "venusmars": ("4647300326", "celestial printable", "valentines printable", f"A {V} gift for astrology lovers."),
    "ayabirlikte": ("4652660197", "", "", f"A {V} gift for two travelers."),
    "eklipscerceve": ("4652660941", "", "", f"A {V} photo gift."),
    "yildizavi": ("4652626815", "", "", f"A playful {V} idea."),
    "kaset": ("4652619466", "", "", f"A {V} gift for music lovers."),
    "odulgecesi": ("4652640176", "party awards,celestial party,award certificates", "galentines party,galentines day game,galentines games",
                   ("A printable party game for 4 to 12 friends", "A printable Galentine’s Day party game for 4 to 12 friends")),
    "gizemyemegi": ("4652644433", "space theme party,celestial party", "galentines party,galentines games",
                    ("A printable mystery game for a dinner party with 6 to 8 people", "A printable mystery game for a Galentine’s Day dinner, or any dinner party with 6 to 8 people"))}
INDIR = ("Download your files in a web browser on your phone or computer, because the Etsy app cannot download them.", "Download in a web browser, because the Etsy app cannot download them.")
ANLASILIR = json.loads(Path(__file__).with_name("anlasilir_metin.json").read_text(encoding="utf-8"))["metin"]
kontrol("plan: onayli 18 ilan, sirasi ve numaralari", list(PLAN) == list(ONAYLI) and all(LID[u] == o[0] for u, o in ONAYLI.items()) and len(set(LID.values())) == 18 and D.ILK == "dolunay")
kisa = 0
for u, (_, cik, gir, soz) in ONAYLI.items():
    P, a = PLAN[u], ANLASILIR[u]["yeni"]
    e, y = P["eski"], P["yeni"]
    bek = e["aciklama"].replace(soz[0], soz[1], 1) if isinstance(soz, tuple) else e["aciklama"].replace("\n\n", f" {soz}\n\n", 1)
    if bek != y["aciklama"]:
        bek, kisa = bek.replace(*INDIR), kisa + 1
    cik, gir = [x for x in cik.split(",") if x], [x for x in gir.split(",") if x]
    kontrol(f"{u}: eski metin ve baslik 1 Ocak yazimiyla ayni; yalniz onayli cumle (ve indirme cumlesi) ile etiketler degisir; en cok 300 kelime",
            set(P) == {"ilan", "baslik", "eski", "yeni"} and (P["baslik"], e["aciklama"]) == (a["baslik"], a["aciklama"]) and bek == y["aciklama"] and len(y["aciklama"].split()) <= 300
            and [x for x in e["etiket"] if x not in cik] == [x for x in y["etiket"] if x not in gir] and set(cik) <= set(e["etiket"]) and len(cik) == len(gir) and not set(gir) & set(e["etiket"]) and len(y["etiket"]) == 13
            and ("Valentine’s Day" in y["aciklama"] or "Galentine’s Day" in y["aciklama"]) and D.metin_kapisi(P, "eski") is None and D.metin_kapisi(P, "yeni") is None)
kontrol("plan: 17 ilanda indirme cumlesi kisaldi, 14 ilanda etiket degisti", kisa == 17 and sum(PLAN[u]["eski"]["etiket"] != PLAN[u]["yeni"]["etiket"] for u in PLAN) == 14)


def durur(f, soz):
    try:
        f()
    except SystemExit as e:
        return soz in str(e.code)
    return False


def boz(**k):
    P = copy.deepcopy(PLAN["dolunay"])
    P["yeni"].update(k)
    return lambda: D.metin_kapisi(P, "yeni")


Y = PLAN["dolunay"]["yeni"]
kontrol("metin kapisi: uzun tire, yasak soz, beyansiz metin, 12 etiket, 21 harf, yinelenen ve virgullu etiket DUR",
        durur(boz(aciklama=Y["aciklama"] + " x – y"), "uzun tire") and durur(boz(aciklama="Premium. " + Y["aciklama"]), "yasak") and durur(boz(aciklama=Y["aciklama"].split("Designed by")[0].strip()), "beyan")
        and all(durur(boz(etiket=t), "13 benzersiz") for t in (Y["etiket"][:12], [*Y["etiket"][:12], "x" * 21], [*Y["etiket"][:12], Y["etiket"][0]], [*Y["etiket"][:12], "a,b"])))


# ---------------------------------------------------------------- sahte magaza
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
    """kod: [(http kodu, islendi), ...]; 0 = kopma. yan(S, lid): yazimdan sonra. ara(S, lid, n): n. tekil ilan okumasindan once (1 yedek, 2 yazimdan hemen once, 3+ geri okuma)."""
    def __init__(self, kota=5000, kod=None, yan=None, ceviri=(), ara=None):
        self.kota, self.bas, self.kod, self.yan, self.ceviri, self.ara, self.yazim, self.ek, self.tekil = kota, kota, kod or [], yan, ceviri, ara, [], {}, {}
        self.ilan = {P["ilan"]: dict(listing_id=int(P["ilan"]), shop_id=1, state="active", title=html.escape(P["baslik"]), description=html.escape(P["eski"]["aciklama"]), tags=list(P["eski"]["etiket"]), quantity=999, views=1,
                                     updated_timestamp=1, language="en-US", url=ADRES + P["ilan"], images=[dict(listing_image_id=r, rank=r, alt_text=f"alt {r}") for r in range(1, 4)], price=dict(amount=499, divisor=100, currency_code="USD"))
                     for P in PLAN.values()}

    def request(self, method, url, params=None, data=None, json=None, headers=None, timeout=None):
        yol = url.replace(E.API, "")
        self.kota -= 1
        if yol == "/listings/batch":
            assert method == "GET" and len(params["listing_ids"].split(",")) <= 25
            return Yanit(dict(results=[dict(self.ilan[i], personalization=None, videos=[], translations={"en-US": dict(title="t", description=self.ilan[i]["description"]), "de": dict(title="x", description="y") if i in self.ceviri else None})
                                       for i in params["listing_ids"].split(",") if i in self.ilan]), self.kota)
        lid, son = re.search(r"/listings/(\d+)", yol)[1], yol.split("/")[-1]
        if method == "GET":
            if yol == f"/listings/{lid}":
                self.tekil[lid] = self.tekil.get(lid, 0) + 1
                if self.ara:
                    self.ara(self, lid, self.tekil[lid])
                return Yanit(self.ilan[lid], self.kota)
            assert son in ("personalization", "properties", "inventory", "files", "videos", "variation-images"), yol
            return Yanit(self.ek.setdefault((lid, son), dict(results=[])), self.kota)
        assert method == "PATCH" and yol == f"/shops/1/listings/{lid}" and json is None and not params and "description" in data and set(data) <= {"description", "tags"} and self.ilan[lid]["state"] == "active", (method, yol, data)
        kod, isle = self.kod.pop(0) if self.kod else (200, True)
        self.yazim.append((lid, sorted(data)))
        if isle:
            self.ilan[lid]["description"] = html.escape(data["description"])
            if "tags" in data:
                assert isinstance(data["tags"], str)               # liste gonderilirse Etsy yalniz sonuncusunu tutar
                self.ilan[lid]["tags"] = data["tags"].split(",")
        if self.yan:
            self.yan(self, lid)
        if kod == 0:
            raise KOPUK
        return Yanit({} if kod < 300 else dict(error="x"), self.kota, kod)

    def post(self, *a, **k):
        raise AssertionError("POST")


def kos(S, mod="yaz", urun="hepsi", confirm=None):
    E.requests.request, E.requests.post, E.TokenStore, S.out, S.tekil = S.request, S.post, Token, Path(tempfile.mkdtemp()), {}
    try:
        return D.main(["--mod", mod, "--urun", urun, "--confirm", D.CONFIRM.get(mod, "") if confirm is None else confirm, "--out", str(S.out)])
    except SystemExit as e:
        return str(e.code)


def durdu(r, soz):
    return isinstance(r, str) and soz in r


TEMIZ = Sahte()
ILK = LID[D.ILK]


def hal(S, u, t):
    L, T = S.ilan[LID[u]], TEMIZ.ilan[LID[u]]
    return K.duz(L["description"]) == PLAN[u][t]["aciklama"] and L["tags"] == PLAN[u][t]["etiket"] and all(L[a] == T[a] for a in L if a not in ("description", "tags"))


def plan(S):
    return json.loads((S.out / "PLAN.json").read_text(encoding="utf-8"))


# ---------------------------------------------------------------- akis
S = Sahte()
r = kos(S, "kuru")
kontrol(f"kuru: yazim yok, 18 ilanda is var, {S.bas - S.kota} istek", r == 0 and not S.yazim and all(plan(S)[u]["yazilacak"] for u in PLAN) and S.bas - S.kota == 1)
kontrol("onay sozu yanlissa yazim yok", all(durdu(kos(S, confirm=c), "--confirm SEVGILILER_SOZ_YAZ") for c in ("", "ANLASILIR_METIN_YAZ", "SEVGILILER_SOZ_GERI")) and durdu(kos(S, "geri", confirm="SEVGILILER_SOZ_YAZ"), "SEVGILILER_SOZ_GERI") and not S.yazim)
kontrol("ilk ilan yazilmadan baska tek ilan yazilmaz; planda olmayan urun DUR", durdu(kos(S, urun="kaset"), "once dolunay yazilir") and durdu(kos(S, urun="falkartlari"), "planda yok") and not S.yazim)
once = S.kota
r = kos(S)
harc = once - S.kota
kontrol(f"yaz hepsi: {harc} istek, once dolunay, 18 tek istek, hepsi yeni, baska alan ayni", r == 0 and S.yazim[0][0] == ILK and [x[0] for x in S.yazim] == list(LID.values()) and all(hal(S, u, "yeni") for u in PLAN))
kontrol("etiketi degismeyen 4 ilanda etiket hic gonderilmez", sorted(x[0] for x in S.yazim if "tags" not in x[1]) == sorted(LID[u] for u in ("ayabirlikte", "eklipscerceve", "yildizavi", "kaset")))
kontrol("kota hesabi gercek harcamadan az degil", harc == 1 + 18 * 16 and harc <= 1 + 18 * D.OLAGAN)
kontrol("yedekler: her ilan icin once / sonra", all((S.out / u / x).is_file() for u in PLAN for x in ("ONCE.json", "SONRA.json")))
kontrol("ikinci yaz yazmaz, kuru 'yazilacak' bos", kos(S) == 0 and len(S.yazim) == 18 and kos(S, "kuru") == 0 and not any(plan(S)[u]["yazilacak"] for u in PLAN))
r = kos(S, "geri")
kontrol("geri: 18 ilan ilk haline doner", r == 0 and len(S.yazim) == 36 and S.ilan == TEMIZ.ilan)

# ---------------------------------------------------------------- bilinen FAIL'ler
HALSIZ = "eski ya da yeni hal degil"
for ad, degis, soz in (("aciklama elle degismis", dict(description="x"), HALSIZ), ("etiket elle degismis", dict(tags=["a"]), HALSIZ), ("baslik degismis", dict(title="Baska"), "baslik beklenen degil"), ("ilan yayinda degil", dict(state="draft"), "ilan yayinda degil")):
    S = Sahte()
    S.ilan[LID["kaset"]].update(degis)
    kontrol(f"{ad}: 18 ilanin hicbirine yazilmaz", durdu(kos(S), "on kontrol FAIL") and soz in plan(S)["kaset"]["sorun"] and not S.yazim)
S = Sahte()
S.ilan[LID["dolunay"]]["tags"] = list(PLAN["dolunay"]["yeni"]["etiket"])
kontrol("karma hal (etiket yeni, metin eski): hicbir sey yazilmaz", durdu(kos(S), "on kontrol FAIL") and not S.yazim)
S = Sahte(ceviri=(LID["akor"],))
kontrol("ilanda ceviri var: hicbir sey yazilmaz", durdu(kos(S), "ceviri var") and not S.yazim)
S = Sahte()
S.ilan[LID["akor"]]["tags"] = list(reversed(S.ilan[LID["akor"]]["tags"]))
S.ilan[LID["kaset"]]["tags"] = [t.title() for t in S.ilan[LID["kaset"]]["tags"]]
kontrol("etiket sirasi ya da buyuk harfi farkliysa ayni hal sayilir", kos(S, "kuru") == 0)
yedek, PLAN["kaset"]["yeni"]["aciklama"] = PLAN["kaset"]["yeni"]["aciklama"], "Premium. " + PLAN["kaset"]["yeni"]["aciklama"]
S = Sahte()
kontrol("plana yasak soz girerse hicbir sey yazilmaz, Etsy okunmaz", durdu(kos(S), "kaset: ") and S.kota == S.bas)
PLAN["kaset"]["yeni"]["aciklama"] = yedek
S = Sahte(kota=1 + 18 * D.OLAGAN + D.EN_COK - D.OLAGAN + E.KOTA_SINIRI - 1)
kontrol("kota yetmiyorsa hicbir sey yazilmaz", durdu(kos(S), "kalan kota") and not S.yazim)
S = Sahte(kota=1 + 18 * D.OLAGAN + D.EN_COK - D.OLAGAN + E.KOTA_SINIRI)
kontrol("kota tam sinirda: hepsi yazilir, 10'un altina inmez", kos(S) == 0 and len(S.yazim) == 18 and S.kota >= E.KOTA_SINIRI)
S = Sahte(kod=[(0, True)])
kontrol("yazim cevabi kayboldu ama islendi: PASS", kos(S) == 0 and all(hal(S, u, "yeni") for u in PLAN))
S = Sahte(kod=[(400, False)])
kontrol("ilk ilan yazilamadi: DUR, oteki 17'ye gecilmez", durdu(kos(S), "YAZILMADI") and {x[0] for x in S.yazim} == {ILK} and all(hal(S, u, "eski") for u in PLAN))
S.kod = []
kontrol("ayni komut kaldigi yerden bitirir", kos(S) == 0 and all(hal(S, u, "yeni") for u in PLAN))


def yan_kur(**k):
    return lambda S, lid: S.ilan[lid].update(k)


for ad, k, soz in (("baslik", dict(title="Baska"), "ilan.title"), ("durum", dict(state="inactive"), "ilan.state"), ("gorsel", dict(images=[]), "ilan.images"), ("stok", dict(quantity=5), "satis olmus olabilir")):
    S = Sahte(yan=yan_kur(**k))
    kontrol(f"yazarken {ad} degisti: ilk ilanda DUR, otekilere gecilmez", durdu(kos(S), soz) and [x[0] for x in S.yazim] == [ILK])
S = Sahte(yan=yan_kur(tags=["valentines printable"]))
kontrol("Etsy etiketlerin yalniz sonuncusunu tuttu: ilk ilanda DUR", durdu(kos(S), "IKI HALDEN DE FARKLI") and len(S.yazim) == 1)


def ara_kur(n, **k):
    return lambda S, lid, i: S.ilan[lid].update(k) if i == n else None


for ad, n, k, soz in (("yedekten once yayindan dusmus", 1, dict(state="draft"), "yayindaki ilani degil"), ("yedekten once etiket degismis", 1, dict(tags=["a"]), "on kontrolden sonra"), ("yedekten once baslik degismis", 1, dict(title="Baska"), "on kontrolden sonra"), ("yedekten sonra baslik degismis", 2, dict(title="Baska"), "yedekten sonra degisti"), ("yedekten sonra taslaga dusmus", 2, dict(state="draft"), "ilan yayinda degil; yazilmadi"),
                      ("yedekten sonra metin degismis", 2, dict(description="x"), "yedekten sonra degisti"), ("yedekten sonra etiket degismis", 2, dict(tags=["a"]), "yedekten sonra degisti")):
    S = Sahte(ara=ara_kur(n, **k))
    kontrol(f"{ad}: yazilmaz", durdu(kos(S), soz) and not S.yazim)


def bayat(S, lid, i):
    """Etsy yazimdan sonra iki geri okumada hala eski hali gosterir."""
    if lid == ILK and (lid, ["description", "tags"]) in S.yazim:
        S.ilan[lid].update({a: TEMIZ.ilan[lid][a] for a in ("description", "tags")} if i < 5 else dict(description=html.escape(PLAN["dolunay"]["yeni"]["aciklama"]), tags=list(PLAN["dolunay"]["yeni"]["etiket"])))


S = Sahte(ara=bayat)
kontrol("geri okuma once bayat, sonra yeni: PASS", kos(S) == 0 and all(hal(S, u, "yeni") for u in PLAN) and S.tekil[ILK] == 5)
S = Sahte()
kos(S)
kontrol("geri tek urun: yalniz o ilan doner", kos(S, "geri", "kaset") == 0 and hal(S, "kaset", "eski") and all(hal(S, u, "yeni") for u in PLAN if u != "kaset"))
kontrol("geri, dolunay once donmusken de baska tek ilani geri alir", kos(S, "geri", "dolunay") == 0 and kos(S, "geri", "gunesay") == 0 and hal(S, "gunesay", "eski") and hal(S, "dolunay", "eski") and kos(S, urun="dolunay") == 0 and kos(S) == 0)
S.ilan[LID["akor"]]["description"] = "x"
n = len(S.yazim)
r = kos(S, "geri")
kontrol("geri hepsi: arada degismis ilan atlanir, otekiler doner, kosu FAIL", durdu(r, "SONUC EKSIK") and "akor" in r and S.ilan[LID["akor"]]["description"] == "x" and all(hal(S, u, "eski") for u in PLAN if u != "akor") and len(S.yazim) == n + 17)
kontrol("geri tek urun, ilan iki halden de farkli: yazilmaz", durdu(kos(S, "geri", "akor"), "on kontrol FAIL") and len(S.yazim) == n + 17)


def kota_dusur(S, lid, i):
    if lid == LID["gokdurumu"] and i == 1:
        S.kota = D.EN_COK - 7 + E.KOTA_SINIRI + 5              # yedegin kalan 6 okumasindan sonra esigin 1 alti


S = Sahte(ara=kota_dusur)
kontrol("arada kota dustu: sonraki ilana hic baslanmaz, yarim ilan yok", durdu(kos(S), "gokdurumu: kalan kota") and [x[0] for x in S.yazim] == [ILK] and hal(S, "dolunay", "yeni") and hal(S, "gokdurumu", "eski"))

# ---------------------------------------------------------------- istemci izni
S = Sahte()
E.requests.request, E.requests.post = S.request, S.post
api, yol, iyi = D.Istemci(Token()), f"/shops/1/listings/{ILK}", D.govde(PLAN["dolunay"], "yeni")


def yasak(f):
    return durur(f, "YASAK yazma")


ok = yasak(lambda: api.patch(yol, iyi))                          # izin hazirlanmadan
for y, v in ((yol, {"title": "x"}), (yol, {"state": "active"}), (yol, {**iyi, "state": "active"}), (yol, {"tags": "a"}), (yol, {**iyi, "tags": "a"}), (yol, {"description": "x"}), (f"/shops/1/listings/{LID['kaset']}", iyi),
             ("/shops/1/listings/4647046047", iyi), (yol + "/images", iyi)):
    api.izin = (y, v)
    ok &= yasak(lambda: api.patch(y, v)) and yasak(lambda: api.put(y, v)) and yasak(lambda: api.post(y, v)) and yasak(lambda: api.delete(y))
api.izin = (yol, iyi)
ok &= yasak(lambda: api.put(yol, iyi)) and yasak(lambda: api.post(yol, iyi)) and yasak(lambda: api.delete(yol)) and yasak(lambda: api.post_file(yol + "/images", {}))
kontrol("istemci: yalniz plandaki ilanin plandaki iki hali; baska her yazim YASAK", ok and not S.yazim)

print(f"\n{'FAIL' if HATA else 'PASS'}: {len(HATA)} hata")
sys.exit(1 if HATA else 0)
