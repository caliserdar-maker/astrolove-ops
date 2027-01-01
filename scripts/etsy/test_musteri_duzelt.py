#!/usr/bin/env python3
"""musteri_duzelt testi: ag KAPALI, gercek istemci (etsy_common), sahte requests. Kullanim: python3 scripts/etsy/test_musteri_duzelt.py"""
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
import musteri_duzelt as D  # noqa: E402

E, K, F, G, M = D.E, D.K, D.F, D.G, D.M
E.mask = lambda v: None
E.time.sleep = F.time.sleep = K.time.sleep = G.time.sleep = D.time.sleep = lambda n: None
os.environ.update(ETSY_API_KEY="k", ETSY_SHARED_SECRET="s", ETSY_SHOP_ID="1", TOKEN_FILE="yok")
KOPUK = E.requests.exceptions.ConnectionError("koptu")
HATA = []


def kontrol(ad, ok):
    print(("PASS " if ok else "FAIL ") + ad)
    if not ok:
        HATA.append(ad)


# ---------------------------------------------------------------- plan
ISIMLI = {u: D.PLAN.pop(u) for u in D.GRUP.pop("isimli_takvim")}      # ayni iki ilanin 1 Oca 2027 isi; canlidaki metin ve kutular baska: kendi bolumunde (asagida)
LID = {u: P["ilan"] for u, P in D.PLAN.items()}
kontrol("plan: ilanlar", LID == {"basilitakvim": "4647802592", "ikiliset": "4647261837", "ucluset": "4647162792", "dijitaltakvim": "4647779164", "ayposteri": "4647765248", "tutulma": "4647667842", "anailan": "4647046047"})
kontrol("plan: yazimi istenmeyen uc ilan kapali", [u for u, P in D.PLAN.items() if P.get("kapali")] == ["ayposteri", "tutulma", "anailan"] and not set(D.GRUP["set_ve_dijital"]) & {"ayposteri", "tutulma", "anailan"})
ESKI, YENI, KUTU = {}, {}, {}
LINK = {"ikiliset": "ucluset anailan basilitakvim dijitaltakvim", "ucluset": "anailan ikiliset basilitakvim dijitaltakvim", "dijitaltakvim": "basilitakvim anailan",
        "anailan": "ikiliset ucluset basilitakvim dijitaltakvim"}      # yalniz bu ilanlarda link degisir, hepsi canli
for u, P in D.PLAN.items():
    J = json.loads(Path(__file__).with_name(P["kaynak"]).read_text(encoding="utf-8"))
    t = J.get("aciklama_yayin") or J["aciklama"]         # canlidaki metin; plan dosyasi yazimdan sonra yeni metne gecer: iki hal de kabul
    if D.ozet(t) == P["ozet"]["yeni"]:
        for c in P["metin"][::-1]:
            t = t.replace(c["yeni"], c["eski"])
    ESKI[u], S = t, copy.deepcopy(J.get("sorular") or [])
    for k in P["kutu"]:
        q = next(q for q in S if q["question_text"] == k["soru"])
        kontrol(f"{u}: kutu {k['soru']!r} plan dosyasindaki yonerge", q["instructions"] in (k["eski"], k["yeni"]) and 0 < len(k["yeni"]) <= 120 and k["eski"] != k["yeni"] and not re.search("[–—]", k["yeni"]))
        q["instructions"] = k["eski"]
    KUTU[u] = S
    YENI[u] = D.metin_hedefi(P, ESKI[u], "yeni")
    kontrol(f"{u}: metin iki yonde birebir", K.duz(YENI[u]) != K.duz(ESKI[u]) and K.duz(D.metin_hedefi(P, YENI[u], "eski")) == K.duz(ESKI[u]))
    link = [re.findall(r"etsy\.com/listing/(\d+)", t) for t in (ESKI[u], YENI[u])]
    kontrol(f"{u}: hedefteki metin yazilmaz, linkler planlanan ilanlara", D.metin_hedefi(P, YENI[u], "yeni") is None and link[1] == ([LID[x] for x in LINK[u].split()] if u in LINK else link[0]))
    if P.get("galeri"):
        s, = P["galeri"]["gorsel"]
        g = P["galeri"]["gorsel"][s]
        canli = J["gorseller"][int(s) - 1]
        kontrol(f"{u}: eski gorsel yayindaki planin {s}. gorseli, alt metin temiz", {a: canli[a] for a in ("sha256", "alt")} in (g["eski"], g["yeni"]) and s != "1" and g["eski"]["sha256"] != g["yeni"]["sha256"]
                and len(J["gorseller"]) == len(set(P["galeri"]["kimlik"])) and not re.search("[–—]", g["yeni"]["alt"]) and len(g["yeni"]["alt"]) <= 250)
kontrol("basili takvimde gecersiz 1 Ocak cumlesi kalmiyor", "January 1, 2027" in ESKI["basilitakvim"] and "January 1, 2027" not in YENI["basilitakvim"] and "January 1, 2027" not in D.PLAN["basilitakvim"]["galeri"]["gorsel"]["10"]["yeni"]["alt"])
kontrol("ay posterinin kaydi galeri ile ortak: ayni ilk numaralar, planlari cakismaz", D.PLAN["ayposteri"]["galeri"]["kimlik"] == G.PLAN["ayposteri"]["kimlik"] and not set(D.PLAN["ayposteri"]["galeri"]["gorsel"]) & set(G.PLAN["ayposteri"]["gorsel"]))

ICERIK = {}
for u, P in D.PLAN.items():
    for s, g in (P.get("galeri") or {}).get("gorsel", {}).items():
        for t in ("eski", "yeni"):
            ICERIK[u, s, t] = f"{u} {s} {t}".encode()
            g[t]["sha256"] = hashlib.sha256(ICERIK[u, s, t]).hexdigest()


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
    """kod: {("PATCH"|"KUTU"|"YUKLE"): [(http kodu, islendi), ...]}, 0 = kopma. yan(S, ne, lid): yazimdan sonra yan etki. bayat: kutu yazimindan sonra bu kadar kutu okumasi eski."""
    def __init__(self, kota=900, kod=None, yan=None, bayat=0, ceviri=()):
        self.kota, self.bas, self.kod, self.yan, self.bayat, self.ceviri, self.yazim, self.no, self.eski_kutu = kota, kota, kod or {}, yan, bayat, ceviri, [], 5000, {}
        self.dir, self.ilan, self.kutu, self.ek = Path(tempfile.mkdtemp()), {}, {}, {}
        for u, P in D.PLAN.items():
            g = P.get("galeri") or dict(kimlik=[1, 2], gorsel={})
            R = [dict(listing_image_id=no, rank=r, alt_text=html.escape(g["gorsel"][str(r)]["eski"]["alt"]) if str(r) in g["gorsel"] else f"alt {r}", full_width=2000, full_height=2000) for r, no in enumerate(g["kimlik"], 1)]
            self.ilan[LID[u]] = dict(listing_id=int(LID[u]), shop_id=1, state="active", title="t", description=html.escape(ESKI[u]), tags=["a"], quantity=999, views=1, updated_timestamp=1, images=R, language="en-US",
                                     personalization_instructions="x", price=dict(amount=100, divisor=100, currency_code="USD"))
            self.kutu[LID[u]] = [dict(q, question_id=i, instructions=html.escape(q["instructions"]) if q.get("instructions") else None) for i, q in enumerate(copy.deepcopy(KUTU[u]), 1)]
        for (u, s, t), b in ICERIK.items():
            y = self.dir / "medya" / u / t / f"{s}.jpg"
            y.parent.mkdir(parents=True, exist_ok=True)
            y.write_bytes(b)

    def _kod(self, ne):
        L = self.kod.get(ne)
        return L.pop(0) if L else (200, True)

    def _bitir(self, ne, lid, kod, j):
        if self.yan:
            self.yan(self, ne, lid)
        if kod == 0:
            raise KOPUK
        return Yanit(j if kod < 300 else dict(error="x"), self.kota, kod)

    def request(self, method, url, params=None, data=None, json=None, headers=None, timeout=None):
        yol = url.replace(E.API, "")
        self.kota -= 1
        if yol == "/listings/batch":
            return Yanit(dict(results=[dict(self.ilan[i], personalization=dict(personalization_questions=self.kutu[i]), videos=[], translations={"en-US": dict(title="t", description=self.ilan[i]["description"]), "de": dict(title="x", description="y") if i in self.ceviri else None})
                                       for i in params["listing_ids"].split(",")]), self.kota)
        lid, son = re.search(r"/listings/(\d+)", yol)[1], yol.split("/")[-1]
        if method == "GET":
            if yol == f"/listings/{lid}":
                return Yanit(self.ilan[lid], self.kota)
            if son == "personalization":
                n, e = self.eski_kutu.get(lid, (0, None))
                self.eski_kutu[lid] = (n - 1, e)
                return Yanit(dict(personalization_questions=e if n > 0 else self.kutu[lid]), self.kota)
            assert son in ("properties", "inventory", "files", "videos", "variation-images"), yol
            return Yanit(self.ek.setdefault((lid, son), dict(results=[])), self.kota)
        if method == "PATCH":
            assert yol == f"/shops/1/listings/{lid}" and set(data) == {"description"} and self.ilan[lid]["state"] == "active"
            kod, isle = self._kod("PATCH")
            self.yazim.append(("PATCH", lid))
            if isle:
                self.ilan[lid]["description"] = html.escape(data["description"])
            return self._bitir("PATCH", lid, kod, {})
        assert (method, yol) == ("POST", f"/shops/1/listings/{lid}/personalization?supports_multiple_personalization_questions=true"), (method, yol)
        assert all("question_id" not in q and len(q.get("instructions") or "") <= 120 for q in json["personalization_questions"])
        kod, isle = self._kod("KUTU")
        self.yazim.append(("KUTU", lid))
        if isle:
            self.eski_kutu[lid] = (self.bayat, copy.deepcopy(self.kutu[lid]))
            self.kutu[lid] = [dict(q, question_id=90 + i, instructions=html.escape(q["instructions"]) if q.get("instructions") else None) for i, q in enumerate(copy.deepcopy(json["personalization_questions"]))]
            self.ilan[lid]["personalization_instructions"] = "yeni ayna"
        return self._bitir("KUTU", lid, kod, {})

    def post(self, url, files=None, data=None, headers=None, timeout=None):
        yol = url.replace(E.API, "")
        self.kota -= 1
        lid = re.search(r"/listings/(\d+)", yol)[1]
        assert yol == f"/shops/1/listings/{lid}/images" and data["overwrite"] == "true"
        kod, isle = self._kod("YUKLE")
        self.yazim.append(("YUKLE", lid))
        self.no += 1
        if isle:
            self.ilan[lid]["images"][int(data["rank"]) - 1] = dict(listing_image_id=self.no, rank=int(data["rank"]), alt_text=html.escape(data["alt_text"]), full_width=2000, full_height=2000, ic=files["image"][1].read().decode())
        return self._bitir("YUKLE", lid, kod, dict(listing_image_id=self.no))


def kos(S, mod="yaz", urun="basilitakvim", confirm=None):
    E.requests.request, E.requests.post, E.TokenStore = S.request, S.post, Token
    S.out = Path(tempfile.mkdtemp())
    try:
        return D.main(["--mod", mod, "--urun", urun, "--confirm", D.CONFIRM.get(mod, "") if confirm is None else confirm, "--medya", str(S.dir / "medya"), "--durum", str(S.dir / "durum"), "--kapak-kayit", str(S.dir / "KAPAK.json"), "--out", str(S.out)])
    except SystemExit as e:
        return str(e.code)


def durdu(r, soz):
    return isinstance(r, str) and soz in r


def hal(S, u, t):
    """Ilanin aciklamasi, kutulari ve gorselleri t halinde; baska hicbir sey degismemis; kayit temiz."""
    P, L, B = D.PLAN[u], S.ilan[LID[u]], Sahte()
    beklenen = copy.deepcopy(KUTU[u])
    for k in P["kutu"]:
        next(q for q in beklenen if q["question_text"] == k["soru"])["instructions"] = k[t]
    iyi = K.duz(L["description"]) == K.duz({"eski": ESKI, "yeni": YENI}[t][u]) and D.soru_ayni(M.soru_duz(S.kutu[LID[u]]), beklenen)
    for i, (x, b) in enumerate(zip(L["images"], B.ilan[LID[u]]["images"]), 1):
        g = (P.get("galeri") or {}).get("gorsel", {}).get(str(i))
        iyi &= x == b if not g else html.unescape(x["alt_text"]) == g[t]["alt"] and x.get("ic", ICERIK[u, str(i), "eski"].decode()) == ICERIK[u, str(i), t].decode()
    y = S.dir / "durum" / u / "DURUM.json"
    d = json.loads(y.read_text(encoding="utf-8")) if y.is_file() else {}
    return iyi and not {"suren", "taban"} & set(d) and all(L[a] == B.ilan[LID[u]][a] for a in ("title", "state", "tags", "price"))


# ---------------------------------------------------------------- akis
BT = LID["basilitakvim"]
S = Sahte()
r = kos(S, "kuru")
kontrol("kuru: yazim yok, uc is de listede, 8 istek", r == 0 and not S.yazim and json.loads((S.out / "PLAN.json").read_text(encoding="utf-8"))["basilitakvim"]["kalan_is"] == ["kutu", "metin", "gorsel"] and S.bas - S.kota == 8)
S = Sahte()
r = kos(S)
kontrol("yaz basili takvim: aciklama, gorsel, kutu; baska ilana dokunulmaz", r == 0 and hal(S, "basilitakvim", "yeni") and S.yazim == [("PATCH", BT), ("YUKLE", BT), ("KUTU", BT)] and all(hal(S, u, "eski") for u in D.PLAN if u != "basilitakvim"))
OLAGAN = {"basilitakvim": S.bas - S.kota}
kontrol("yedekler", all((S.out / "basilitakvim" / x).is_file() for x in ("ILK.json", "ONCE.json", "SONRA.json", "KUTU_ONCE.json", "KUTU_SONRA.json", "gorsel/ONCE.json", "gorsel/eski/10.jpg")))
kontrol("ikinci yaz hicbir sey yazmaz; kuru 'kalan is' bos", kos(S) == 0 and len(S.yazim) == 3 and kos(S, "kuru") == 0 and json.loads((S.out / "PLAN.json").read_text(encoding="utf-8"))["basilitakvim"]["kalan_is"] == [])
kontrol("geri: hepsi eski; sonra yeniden yaz", kos(S, "geri") == 0 and hal(S, "basilitakvim", "eski") and kos(S) == 0 and hal(S, "basilitakvim", "yeni"))
S = Sahte()
r = kos(S, urun="set_ve_dijital")
kontrol("iki set + dijital takvim", r == 0 and all(hal(S, u, "yeni") for u in D.GRUP["set_ve_dijital"]) and hal(S, "basilitakvim", "eski") and S.yazim == [("PATCH", LID["ikiliset"]), ("PATCH", LID["ucluset"]), ("KUTU", LID["ucluset"]), ("PATCH", LID["dijitaltakvim"]), ("KUTU", LID["dijitaltakvim"])])
OLAGAN["set_ve_dijital"] = S.bas - S.kota
kontrol("... geri", kos(S, "geri", "set_ve_dijital") == 0 and all(hal(S, u, "eski") for u in D.PLAN))
for u in ("istege_bagli", "ayposteri", "tutulma", "anailan"):
    S = Sahte()
    kontrol(f"{u}: kapali, yaz calismaz ve hic istek harcamaz; kuru calisir", durdu(kos(S, urun=u), "kapali") and S.kota == S.bas and kos(S, "kuru", u) == 0 and not S.yazim)
KAPALI = {u: D.PLAN[u].pop("kapali") for u in ("ayposteri", "tutulma", "anailan")}
for u in ("istege_bagli", "anailan"):                   # acilinca ayni yol calisir
    S = Sahte()
    kontrol(f"{u} (acilmis): yaz, geri", kos(S, urun=u) == 0 and all(hal(S, x, "yeni" if x in D.GRUP.get(u, [u]) else "eski") for x in D.PLAN) and not OLAGAN.update({u: S.bas - S.kota}) and kos(S, "geri", u) == 0 and all(hal(S, x, "eski") for x in D.PLAN))
S = Sahte()                                              # ay posteri: galeri aracinin 24 Ara kaydi (2, 9, 10 degismis) canliyla uyusur
for r_, no in ((2, 11), (9, 12), (10, 13)):
    S.ilan[LID["ayposteri"]]["images"][r_ - 1]["listing_image_id"] = no
K.kaydet(S.dir / "durum/ayposteri", "DURUM.json", dict(listing_id=LID["ayposteri"], kimlik=[x["listing_image_id"] for x in S.ilan[LID["ayposteri"]]["images"]], sha={"2": "a", "9": "b", "10": "c"}))
r = kos(S, urun="ayposteri")
d = json.loads((S.dir / "durum/ayposteri/DURUM.json").read_text(encoding="utf-8"))
kontrol("ay posteri: galeri aracinin kaydi okunur, eski kayitlari korunur", r == 0 and d["sha"] == {"2": "a", "9": "b", "10": "c", "5": D.PLAN["ayposteri"]["galeri"]["gorsel"]["5"]["yeni"]["sha256"]} and d["kimlik"] == [x["listing_image_id"] for x in S.ilan[LID["ayposteri"]]["images"]])
for u, v in KAPALI.items():
    D.PLAN[u]["kapali"] = v

S = Sahte(kod={"YUKLE": [(500, False)] * 3})             # yarim gorsel isi + arada elle degisen baska gorsel: bir kez FAIL, sonra tamamlanir (kalici kilit yok)
kos(S)
S.ilan[BT]["images"][2]["alt_text"] = "elle"
kontrol("yarim iste baska gorselin alt metni degisirse kalici kilitlenmez", durdu(kos(S), "geri okuma FAIL") and kos(S) == 0 and K.duz(S.ilan[BT]["description"]) == K.duz(YENI["basilitakvim"]) and S.yazim[-1] == ("KUTU", BT))
S = Sahte(kod={"KUTU": [(400, False)] * 3})              # metin yazilmis, kutu kalmis: link ilani sonradan kapansa da kutu tamamlanir
kos(S, urun="dijitaltakvim")
S.kod, S.ilan[BT]["state"] = {}, "inactive"
kontrol("link kapisi yalniz metin yazilacaksa", kos(S, urun="dijitaltakvim") == 0 and hal(S, "dijitaltakvim", "yeni"))

# ---------------------------------------------------------------- on kapilar
kontrol("yanlis onay sozu", durdu(kos(Sahte(), confirm="MUSTERI_DUZELT_GERI"), "--confirm MUSTERI_DUZELT_YAZ") and durdu(kos(Sahte(), "geri", confirm="x"), "--confirm MUSTERI_DUZELT_GERI"))


def bozuk(ad, soz, degis, urun="set_ve_dijital", **k):
    S = Sahte(**k)
    degis(S)
    kontrol(f"on kontrol, hicbir sey yazilmaz: {ad}", durdu(kos(S, urun=urun), soz) and not S.yazim)


DT = LID["dijitaltakvim"]                               # gruptaki SON ilan: ilklerine de yazilmamali
bozuk("taslak", "yayindaki ilani degil", lambda S: S.ilan[DT].update(state="draft"))
bozuk("aciklama elle degismis", "farkli", lambda S: S.ilan[DT].update(description=S.ilan[DT]["description"] + " x"))
bozuk("cift kodlanmis isaret", "cift kodlanmis", lambda S: S.ilan[DT].update(description=S.ilan[DT]["description"] + " &amp;lt;"))
bozuk("kutu yonergesi elle degismis", "beklenen halde degil", lambda S: S.kutu[DT][4].update(instructions="x"))
bozuk("kutu eksik", "kutu adlari", lambda S: S.kutu[DT].pop(0))
bozuk("kutular okunamadi (bos)", "kutu adlari", lambda S: S.kutu.update({DT: []}))
bozuk("link verilecek ilan yayinda degil", "link verilecek", lambda S: S.ilan[BT].update(state="inactive"))
bozuk("ceviri var", "ceviri var", lambda S: None, ceviri=(DT,))
bozuk("kota yetmez", "hicbir sey yazilmadi", lambda S: None, kota=150)
bozuk("gorsel elle degismis", "bilinen degil", lambda S: S.ilan[BT]["images"][9].update(listing_image_id=9), "basilitakvim")
bozuk("kapak elle degismis", "bilinen degil", lambda S: S.ilan[BT]["images"][0].update(listing_image_id=9), "basilitakvim")
bozuk("yeni gorsel dosyasi eksik", "gorsel dosyasi yok", lambda S: (S.dir / "medya/basilitakvim/yeni/10.jpg").unlink(), "basilitakvim")
S = Sahte()
S.ilan[DT]["description"] += " x"
r = kos(S, "kuru", "set_ve_dijital")
kontrol("kuru: fark olan ilan FAIL, canli metin PLAN.json'da", durdu(r, "on kontrol FAIL") and json.loads((S.out / "PLAN.json").read_text(encoding="utf-8"))["dijitaltakvim"]["canli_aciklama"].endswith(" x"))

# ---------------------------------------------------------------- hatalar
for ne, soz in (("PATCH", "YAZILMADI"), ("YUKLE", "10. gorsel"), ("KUTU", "kutular beklendigi")):
    for kod in (400, 0, 500):
        S = Sahte(kod={ne: [(kod, False)] * 6})
        r = kos(S)
        S.kod = {}
        kontrol(f"{ne} {kod} islenmedi: DUR, sonra kaldigi yerden tamam", durdu(r, soz) and kos(S) == 0 and hal(S, "basilitakvim", "yeni"))
        S = Sahte(kod={ne: [(kod, False)] * 6})
        kos(S)
        S.kod = {}
        kontrol(f"{ne} {kod} islenmedi: DUR, sonra geri", kos(S, "geri") == 0 and hal(S, "basilitakvim", "eski"))
    S = Sahte(kod={ne: [(0, True)] * 6})
    kontrol(f"{ne} cevabi kopuk ama islenmis: geri okumayla PASS", kos(S) == 0 and hal(S, "basilitakvim", "yeni"))
S = Sahte(bayat=3)
kontrol("kutu bayat okunursa beklenir", kos(S) == 0 and hal(S, "basilitakvim", "yeni") and S.yazim.count(("KUTU", BT)) == 1)
for ne in ("PATCH", "YUKLE", "KUTU"):
    S = Sahte(yan=lambda S, n, lid, ne=ne: n == ne and S.ilan[lid].update(title="bozuldu"))
    kontrol(f"{ne} sirasinda baska alan degisirse FAIL ve sonraki adim yok", durdu(kos(S), "FAIL") and S.yazim[-1][0] == ne)
S = Sahte(yan=lambda S, n, lid: n == "YUKLE" and S.ilan[lid].update(state="inactive"))
kontrol("ilan arada yayindan cikarsa kutu yazilmaz", isinstance(kos(S), str) and ("KUTU", BT) not in S.yazim)
S = Sahte(yan=lambda S, n, lid: n == "KUTU" and S.ilan[lid].update(description="bozuldu"))
kontrol("kutu yaziminda aciklama bozulursa FAIL", durdu(kos(S), "aciklama"))

# ---------------------------------------------------------------- istemci ve kota
api, P1 = D.Istemci(Token()), f"/shops/1/listings/{BT}"
S = Sahte()
E.requests.request, E.requests.post = S.request, S.post


def yasak(f, izin=None):
    api.izin = izin
    try:
        f()
        return False
    except SystemExit as e:
        return "YASAK" in str(e.code)


kontrol("istemci: izinsiz her yazim yasak", all(yasak(f) for f in (lambda: api.patch(P1, {"description": "x"}), lambda: api.post_json(P1 + D.KUTU_UC, {}), lambda: api._call("DELETE", P1 + "/images/1"), lambda: api.post_file(P1 + "/images", {}, data={}))))
kontrol("istemci: baska alan ve baska ilan, izin acik olsa da yasak", yasak(lambda: api.patch(P1, {"state": "active"}), (P1, {"state": "active"})) and yasak(lambda: api.patch("/shops/1/listings/999", {"description": "x"}), ("/shops/1/listings/999", {"description": "x"})) and not S.yazim)
EN_COK = {}
for g in (*D.PLAN, *D.GRUP):
    n = sum(D.istek(D.PLAN[u], dict(kutu=D.PLAN[u]["kutu"], metin=1, gorsel=D.PLAN[u].get("galeri"))) for u in D.GRUP.get(g, [g])) + 1 + 7 * len(D.GRUP.get(g, [g]))
    EN_COK[g] = n + E.KOTA_SINIRI
print("ISTEK olagan (sahte magaza):", OLAGAN, "| baslarken en az:", EN_COK)
kontrol("kota: olagan < en kotu", all(v < EN_COK[g] for g, v in OLAGAN.items()))
for u in ("basilitakvim", "set_ve_dijital"):             # sinirin tam ustunde calisir, bir altinda hic yazmaz
    a, b = Sahte(kota=EN_COK[u]), Sahte(kota=EN_COK[u] - 1)
    kontrol(f"kota siniri {u}: {EN_COK[u]} yeter, bir eksigi yazmaz", kos(a, urun=u) == 0 and durdu(kos(b, urun=u), "hicbir sey yazilmadi") and not b.yazim)

# ---------------------------------------------------------------- isimli iki takvim (1 Oca 2027): 20 ic gorsel + kutu ornekleri, metin ayni, kapak numarasi magaza-kapak kaydindan
AM = json.loads(Path(D.__file__).with_name("anlasilir_metin.json").read_text(encoding="utf-8"))["metin"]
D.PLAN, D.GRUP["isimli_takvim"] = ISIMLI, [*ISIMLI]
LID, ICERIK = {u: P["ilan"] for u, P in ISIMLI.items()}, {}
IB, IJ = LID["isimli_basili"], LID["isimli_dijital"]
kontrol("isimli: iki ilan, 8 + 12 gorsel, kapak ve degismeyen gorsel planda yok", LID == {"isimli_basili": "4647802592", "isimli_dijital": "4647779164"}
        and [*ISIMLI["isimli_basili"]["galeri"]["gorsel"]] == [str(i) for i in (2, 3, 4, 5, 6, 7, 8, 10)] and [*ISIMLI["isimli_dijital"]["galeri"]["gorsel"]] == [str(i) for i in (*range(2, 13), 14)])
for u, P in ISIMLI.items():
    a, g = {"isimli_basili": "takvim_baski", "isimli_dijital": "takvim_dijital"}[u], P["galeri"]
    ESKI[u] = YENI[u] = AM[a]["yeni"]["aciklama"]
    kontrol(f"{u}: metin canlidaki sade metin, yazilmaz", AM[a]["ilan"] == P["ilan"] and not P["metin"] and P["ozet"]["eski"] == P["ozet"]["yeni"] and D.metin_hedefi(P, ESKI[u], "yeni") is None and D.metin_hedefi(P, ESKI[u], "eski") is None)
    KUTU[u] = copy.deepcopy(json.loads(Path(D.__file__).with_name("set_takvim.json").read_text(encoding="utf-8"))["sorular"])
    for k in P["kutu"]:
        q = next(q for q in KUTU[u] if q["question_text"] == k["soru"])
        x, y = k["eski"].split("Example: "), k["yeni"].split("Example: ")
        kontrol(f"{u}: kutu {k['soru']!r} yalniz ornegi degisir", q["instructions"] in (k["eski"], k["yeni"]) and x[0] == y[0] and x[1] != y[1] and x[1].partition(". ")[2] == y[1].partition(". ")[2] and len(k["yeni"]) <= 120)
        q["instructions"] = k["eski"]
    kontrol(f"{u}: ornekler Aslan-Balik", [k["yeni"].split("Example: ")[1].split(". ")[0] for k in P["kutu"]] == ["Olivia, August 10", "Liam, March 8", "Leo, Pisces"])
    kontrol(f"{u}: numaralar tam, kapak numarasi planda bos, alt metinler temiz", re.fullmatch("[0-9a-f]{64}", g["kapak_sha"]) and g["kimlik"][0] is None and len({*g["kimlik"]}) == len(g["kimlik"]) == {"isimli_basili": 10, "isimli_dijital": 14}[u] and all(type(n) is int for n in g["kimlik"][1:])
            and all(0 < len(v["yeni"]["alt"]) <= 250 and not re.search("[–—]|Pisces and Scorpio|Our Day", v["yeni"]["alt"]) and v["eski"]["sha256"] != v["yeni"]["sha256"] for v in g["gorsel"].values()))
    for s, v in g["gorsel"].items():
        for t in ("eski", "yeni"):
            ICERIK[u, s, t] = f"{u} {s} {t}".encode()
            v[t]["sha256"] = hashlib.sha256(ICERIK[u, s, t]).hexdigest()


def kapak_kaydi(S, hal_, no, sha=None, canli=False):
    """magaza-kapak kaydi; canli: o arac canlidaki kapagi da degistirmis."""
    for n, P in enumerate(ISIMLI.values()):
        if canli:
            S.ilan[P["ilan"]]["images"][0].update(listing_image_id=no + n)
    d = {P["ilan"]: {"eski": dict(no=5)} | {hal_: dict(no=no + n, sha256=sha or P["galeri"]["kapak_sha"])} for n, P in enumerate(ISIMLI.values())}
    (S.dir / "KAPAK.json").write_text(json.dumps(dict(ilan=d)), encoding="utf-8")


def isimli(kapak=("yeni", 77), **k):
    """Sahte magaza + kapak kaydi; canli kapak numarasi kayittakidir."""
    for n, P in enumerate(ISIMLI.values()):              # Sahte plandaki numaralari canli sayar
        P["galeri"]["kimlik"][0] = kapak[1] + n
    S = Sahte(**k)
    kapak_kaydi(S, *kapak)
    for P in ISIMLI.values():
        P["galeri"]["kimlik"][0] = None
    return S


TAM = [("YUKLE", IB)] * 8 + [("KUTU", IB)] + [("YUKLE", IJ)] * 12 + [("KUTU", IJ)]
S = isimli(("eski", 5))
kontrol("isimli kuru: yeni kapak yazilmadan da calisir, yazim yok", kos(S, "kuru", "isimli_takvim") == 0 and not S.yazim and all(json.loads((S.out / "PLAN.json").read_text(encoding="utf-8"))[u]["kalan_is"] == ["kutu", "gorsel"] for u in ISIMLI))
S = isimli(("eski", 5))
kontrol("isimli yaz: yeni kapak yazilmadan calismaz, hic istek harcamaz", durdu(kos(S, urun="isimli_takvim"), "once magaza-kapak") and S.kota == S.bas)
S = isimli()
kapak_kaydi(S, "yeni", 77, "0" * 64)
kontrol("isimli yaz: kayittaki kapak plandaki degilse calismaz; kuru calisir", durdu(kos(S, urun="isimli_takvim"), "once magaza-kapak") and not S.yazim and kos(S, "kuru", "isimli_takvim") == 0)
S = isimli(("suren", 5))
kontrol("isimli: kapak isi yarimken calismaz", durdu(kos(S, urun="isimli_takvim"), "once magaza-kapak") and durdu(kos(S, "kuru", "isimli_takvim"), "once magaza-kapak") and not S.yazim)
S = isimli()
(S.dir / "KAPAK.json").unlink()
kontrol("isimli: kapak kaydi yoksa calismaz", durdu(kos(S, "kuru", "isimli_takvim"), "once magaza-kapak"))
S = isimli()
r = kos(S, urun="isimli_takvim")
kontrol("isimli yaz: 20 gorsel + iki kutu, aciklama yazilmaz, kapak ve oteki gorseller ayni", r == 0 and S.yazim == TAM and all(hal(S, u, "yeni") for u in ISIMLI) and [S.ilan[x]["images"][0]["listing_image_id"] for x in (IB, IJ)] == [77, 78])
n = S.bas - S.kota
en_cok = sum(D.istek(P, dict(kutu=1, metin=None, gorsel=1)) + 7 for P in ISIMLI.values()) + 1 + E.KOTA_SINIRI
print("ISTEK isimli olagan:", n, "| baslarken en az:", en_cok)
kontrol("isimli: ikinci yaz bos, kuru 'kalan is' bos, geri eski hale doner", kos(S, urun="isimli_takvim") == 0 and len(S.yazim) == 22 and kos(S, "kuru", "isimli_takvim") == 0 and json.loads((S.out / "PLAN.json").read_text(encoding="utf-8"))["isimli_dijital"]["kalan_is"] == []
        and kos(S, "geri", "isimli_takvim") == 0 and all(hal(S, u, "eski") for u in ISIMLI))
a, b = isimli(kota=en_cok), isimli(kota=en_cok - 1)
kontrol("isimli kota: olagan < en kotu, sinirin bir altinda hic yazmaz", n < en_cok and kos(a, urun="isimli_takvim") == 0 and durdu(kos(b, urun="isimli_takvim"), "hicbir sey yazilmadi") and not b.yazim)
S = isimli(kod={"YUKLE": [(200, True)] * 3 + [(400, False)] * 3})
r = kos(S, urun="isimli_takvim")
S.kod = {}
kontrol("isimli: 4. gorselde ret olursa DUR, ayni komut kaldigi yerden bitirir", durdu(r, "gorsel") and kos(S, urun="isimli_takvim") == 0 and all(hal(S, u, "yeni") for u in ISIMLI) and sum(x[0] == "YUKLE" for x in S.yazim) == 23)
S = isimli()                                             # is bittikten sonra kapak magaza-kapak ile yeniden yazilir, sonra geri alinir: kilit yok
r = kos(S, urun="isimli_takvim")
kapak_kaydi(S, "yeni", 177, canli=True)
n = len(S.yazim)
kontrol("isimli: kapak sonradan yeniden yazilirsa kuru ve yaz calisir, yazacak is yok", r == 0 and kos(S, "kuru", "isimli_takvim") == 0 and kos(S, urun="isimli_takvim") == 0 and len(S.yazim) == n)
kapak_kaydi(S, "eski", 277, canli=True)
kontrol("isimli: kapak geri alindiktan sonra geri de calisir, kapaga dokunulmaz", kos(S, "geri", "isimli_takvim") == 0 and S.ilan[IJ]["images"][0]["listing_image_id"] == 278 and all(S.ilan[P["ilan"]]["images"][int(s) - 1]["ic"] == ICERIK[u, s, "eski"].decode() for u, P in ISIMLI.items() for s in P["galeri"]["gorsel"])
        and D.soru_ayni(M.soru_duz(S.kutu[IB]), KUTU["isimli_basili"]))
S = isimli(kod={"YUKLE": [(200, True)] * 3 + [(500, False)] * 3})      # is yarimken kapak yeniden yazilir: bir kez FAIL olabilir, sonra tamamlanir
r = kos(S, urun="isimli_takvim")
S.kod = {}
kapak_kaydi(S, "yeni", 177, canli=True)
r2 = kos(S, urun="isimli_takvim")
kontrol("isimli: is yarimken kapak yeniden yazilirsa kalici kilit yok", isinstance(r, str) and (r2 == 0 or durdu(r2, "geri okuma FAIL")) and kos(S, urun="isimli_takvim") == 0 and all(S.ilan[P["ilan"]]["images"][int(s) - 1].get("ic") == ICERIK[u, s, "yeni"].decode() for u, P in ISIMLI.items() for s in P["galeri"]["gorsel"]))
for ad, degis in (("kapak kayittaki degil", lambda S: S.ilan[IJ]["images"][0].update(listing_image_id=9)), ("degismeyecek gorsel elle degismis", lambda S: S.ilan[IB]["images"][8].update(listing_image_id=9))):
    S = isimli()
    degis(S)
    kontrol(f"isimli on kontrol: {ad}", durdu(kos(S, urun="isimli_takvim"), "bilinen degil") and not S.yazim)
S = isimli()
S.kutu[IJ][0].update(instructions="x")
kontrol("isimli on kontrol: kutu elle degismisse ilk ilana da yazilmaz", durdu(kos(S, urun="isimli_takvim"), "beklenen halde degil") and not S.yazim)
S = isimli()
S.ilan[IJ]["state"] = "draft"
kontrol("isimli on kontrol: taslak", durdu(kos(S, urun="isimli_takvim"), "yayindaki ilani degil") and not S.yazim)
if HATA:
    raise SystemExit(f"FAIL {len(HATA)}: {HATA}")
print("HEPSI PASS")
