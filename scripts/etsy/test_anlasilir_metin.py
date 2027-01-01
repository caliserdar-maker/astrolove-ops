#!/usr/bin/env python3
"""anlasilir_metin testi: ag KAPALI, gercek istemci (etsy_common), sahte requests. Kullanim: python3 scripts/etsy/test_anlasilir_metin.py"""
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
import anlasilir_metin as D  # noqa: E402

E, K, F, G, M = D.E, D.K, D.F, D.G, D.M
E.mask = lambda v: None
E.time.sleep = F.time.sleep = K.time.sleep = G.time.sleep = G.D.time.sleep = D.time.sleep = lambda n: None
os.environ.update(ETSY_API_KEY="k", ETSY_SHARED_SECRET="s", ETSY_SHOP_ID="1", TOKEN_FILE="yok")
KOPUK = E.requests.exceptions.ConnectionError("koptu")
HATA = []


def kontrol(ad, ok):
    print(("PASS " if ok else "FAIL ") + ad)
    if not ok:
        HATA.append(ad)


def dener(f, *a):
    try:
        f(*a)
        return ""
    except SystemExit as e:
        return str(e.code)


def durdu(r, soz):
    return isinstance(r, str) and soz in r


# ---------------------------------------------------------------- gercek plan
def ana_plan(u):
    """Urunun yayindaki plani: dijital_<u>.json, ustune _yeni."""
    J = {}
    for ad in (f"dijital_{u}.json", f"dijital_{u}_yeni.json"):
        y = Path(__file__).with_name(ad)
        J.update(json.loads(y.read_text(encoding="utf-8")) if y.is_file() else {})
    return J


ILAN = dict(saturndefteri="4652683312", venusmars="4647300326", yukselen="4652672960", eklipskasasi="4652615757", kaset="4652619466", gerisayim="4647827556", gokmetro="4647835004", merkur="4647639934")
X = D.IS["dosya"]
kontrol("plan: dosya isi 6 ilan, kapak 3 ilan, numaralar", {u: P["ilan"] for u, P in X.items()} == ILAN and [u for u in X if "dosya" in X[u]] == list(ILAN)[:6] and [u for u in X if "gorsel" in X[u]] == ["saturndefteri", "gokmetro", "merkur"]
        and all(set(P) <= {"ilan", "kapak_no", "gorsel", "dosya"} for P in X.values()))
for u, degisen in dict(saturndefteri=5, venusmars=5, yukselen=[0, 2, 3], eklipskasasi=5, kaset=5, gerisayim=[0]).items():
    d, J = X[u]["dosya"], [{a: f[a] for a in ("dosya", "bayt", "sha256")} for f in ana_plan(u)["dosyalar"]]
    kontrol(f"{u}: bugunku dosyalar ana plan, 5 dosya, 20 MB alti, beklenenler degisir", J in (d["eski"], d["yeni"]) and [i for i, (a, b) in enumerate(zip(d["eski"], d["yeni"])) if a != b] == (list(range(5)) if degisen == 5 else degisen)
            and len(d["yeni"]) == len({f["dosya"] for f in d["yeni"]}) == 5 and all(f["bayt"] < 20 * 1000 * 1000 and re.fullmatch("[0-9a-f]{64}", f["sha256"]) and re.fullmatch(r"\w{1,66}\.(pdf|zip)", f["dosya"]) for f in d["yeni"]))
for u in ("saturndefteri", "gokmetro", "merkur"):
    g, J = X[u]["gorsel"]["1"], ana_plan(u)["gorseller"][0]
    kontrol(f"{u}: yalniz 1. gorsel, bugunku kapak ana plan", list(X[u]["gorsel"]) == ["1"] and {a: J[a] for a in ("sha256", "alt")} in (g["eski"], g["yeni"]) and g["eski"]["alt"] == g["yeni"]["alt"] and g["eski"]["sha256"] != g["yeni"]["sha256"] and type(X[u]["kapak_no"]) is int)
METIN = D.IS["metin"]
kontrol(f"plan: metin isi {len(METIN)} ilan; numaralar tek, dosya isiyle ayni numara", len({P["ilan"] for P in METIN.values()}) == len(METIN) and all(P["ilan"] == ILAN.get(u, P["ilan"]) and set(P) == {"ilan", "eski", "yeni"} for u, P in METIN.items()))
for u, P in METIN.items():                               # metinler onaylaninca plana girer; her biri buradan gecer
    J, e, y = ana_plan(u), P["eski"], P["yeni"]
    kontrol(f"{u}: eski hal ana plan, yeni metin kapidan gecer, duz kesme yok, link satirlari tam, dijital oldugu yazar", (K.duz(J["baslik"]), K.duz(J["aciklama"])) in ((e["baslik"], e["aciklama"]), (y["baslik"], y["aciklama"])) and e != y
            and not dener(D.metin_kapisi, P, "yeni") and not dener(D.metin_kapisi, P, "eski") and not re.search("['\"]", y["baslik"] + y["aciklama"]) and len(re.findall(r"https?://", y["aciklama"])) == len(re.findall(r"^https://www\.etsy\.com/listing/\d+$", y["aciklama"], re.M))
            and P["ilan"] not in D.linkler(y["aciklama"]) and "No physical item will be sent." in y["aciklama"] and "the Etsy app cannot download them." in y["aciklama"])

# ---------------------------------------------------------------- sahte plan ve magaza
AI = "Designed by AstroLoveArt. We use AI tools to help create the artwork and the text."
LID = dict(ILAN, dolunay="4647845919", kadeh="4647841910", baris="4647291324")
LINK = "4647046047"                                      # yalniz link verilen ilan


def metni(u, t):
    return dict(baslik=f"{u} title {'Printable & More, ' * (t == 'eski')}Digital Download", aciklama=f"{u} {t}: “a” & <b>\n\nMORE FROM OUR SHOP\n✦ Poster:\nhttps://www.etsy.com/listing/{LINK}\n\n{AI}")


D.IS["metin"] = {u: dict(ilan=LID[u], eski=metni(u, "eski"), yeni=metni(u, "yeni")) for u in ("saturndefteri", "venusmars", "dolunay", "kadeh", "baris")}
D.IS["metin"]["kadeh"]["yeni"]["baslik"] = metni("kadeh", "eski")["baslik"]      # basligi 30 gun ayni kalacak urun
DOSYALI, KAPAKLI = list(ILAN)[:6], ("saturndefteri", "gokmetro", "merkur")
SABIT = {"yukselen": (1, 4), "gerisayim": (1, 2, 3, 4)}
IC = {(u, t): [(f["dosya"], (f"{u} {'ayni' if i in SABIT.get(u, ()) else t} {i}" + "x" * i).encode()) for i, f in enumerate(X[u]["dosya"][t])] for u in DOSYALI for t in ("eski", "yeni")}
KAP = {(u, t): f"kapak {u} {t}".encode() for u in KAPAKLI for t in ("eski", "yeni")}
for (u, t), L in IC.items():
    X[u]["dosya"][t] = [dict(dosya=a, bayt=len(b), sha256=hashlib.sha256(b).hexdigest()) for a, b in L]
for (u, t), b in KAP.items():
    X[u]["gorsel"]["1"][t]["sha256"] = hashlib.sha256(b).hexdigest()
    X[u]["kapak_no"] = int(LID[u]) % 1000 * 100 + 1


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
    hazir = True
    """kod: {("PATCH"|"SIL"|"DOSYA"|"KAPAK"): [(http kodu, islendi), ...]}, 0 = kopma. yan(S, ne, lid): yazimdan sonra yan etki. ilk: Saturn'un iki isi onceden bitmis. bayat: yazimdan sonra bu kadar okuma eski hali gosterir."""
    def __init__(self, kota=5000, kod=None, yan=None, ceviri=(), ilk=True, bayat=0):
        self.bayat, self.bayat_kalan, self.anlik = bayat, {}, {}
        self.kota, self.bas, self.kod, self.yan, self.ceviri, self.yazim, self.no, self.en_az = kota, kota, kod or {}, yan, ceviri, [], 5000, 5
        self.dir, self.ilan, self.dosya, self.arsiv, self.ek, self.govde = Path(tempfile.mkdtemp()), {}, {}, {}, {}, []
        self.kapak = {LID[u]: KAP[u, "yeni" if ilk and u == D.ILK else "eski"] for u in KAPAKLI}
        for u, lid in {**LID, "link": LINK}.items():
            m, n = metni(u, "eski") if u not in D.IS["metin"] else D.IS["metin"][u]["yeni" if ilk and u == D.ILK else "eski"], int(lid) % 1000 * 100
            R = [dict(listing_image_id=n + r, rank=r, alt_text=f"alt {r}", full_width=2000, full_height=2000) for r in range(1, 11)]
            R[0]["alt_text"] = html.escape(X[u]["gorsel"]["1"]["eski"]["alt"] if u in KAPAKLI else "alt 1")
            self.ilan[lid] = dict(listing_id=int(lid), shop_id=1, state="active", title=html.escape(m["baslik"]), description=html.escape(m["aciklama"]), tags=["a"], quantity=999, views=1, updated_timestamp=1, images=R, language="en-US",
                                  url=f"https://www.etsy.com/listing/{lid}/{m['baslik'][:9]}", price=dict(amount=100, divisor=100, currency_code="USD"))
        for (u, t), b in KAP.items():
            self._dosyaya(Path(u, f"{t}_kapak", "ilan_kapagi.jpg"), b)
        for (u, t), L in IC.items():
            for a, b in L:
                self._dosyaya(Path(u, t, a), b)
        for u in DOSYALI:
            L, n = IC[u, "yeni" if ilk and u == D.ILK else "eski"], int(LID[u]) % 1000 * 10
            self.dosya[LID[u]] = [dict(listing_file_id=n + i, filename=a, size_bytes=len(b), rank=i, ic=b) for i, (a, b) in enumerate(L, 1)]
            self.arsiv.update({(LID[u], a, b): n + i for i, (a, b) in enumerate(L, 1)})      # ayni icerige Etsy eski kimligi geri verir (30 Ara)
        if ilk:
            K.kaydet(self.dir / "durum" / D.ILK, "DURUM.json", dict(dosya_taraf="yeni", sha={"1": X[D.ILK]["gorsel"]["1"]["yeni"]["sha256"]}))

    def _dosyaya(self, y, b):
        y = self.dir / "medya" / y
        y.parent.mkdir(parents=True, exist_ok=True)
        y.write_bytes(b)

    def _kod(self, ne, lid):
        if self.bayat:
            self.anlik[lid] = copy.deepcopy((self.ilan[lid], self.dosya.get(lid)))
            self.bayat_kalan[lid, "ilan"] = self.bayat_kalan[lid, "files"] = self.bayat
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
            return Yanit(dict(results=[dict(self.ilan[i], personalization=None, videos=[], translations={"en-US": dict(title="t", description=self.ilan[i]["description"]), "de": dict(title="x", description="y") if i in self.ceviri else None})
                                       for i in params["listing_ids"].split(",") if i in self.ilan]), self.kota)
        lid, son = re.search(r"/listings/(\d+)", yol)[1], yol.split("/")[-1]
        if method == "GET":
            ne = "ilan" if yol == f"/listings/{lid}" else "files"
            if self.bayat_kalan.get((lid, ne)) and (ne == "ilan" or son == "files"):
                self.bayat_kalan[lid, ne] -= 1
                ilan, dosya = self.anlik[lid]
            else:
                ilan, dosya = self.ilan[lid], self.dosya.get(lid)
            if ne == "ilan":
                return Yanit(ilan, self.kota)
            if son == "files" and lid in self.dosya:
                return Yanit(dict(count=len(dosya), results=[{a: v for a, v in x.items() if a != "ic"} for x in dosya]), self.kota)
            assert son in ("personalization", "properties", "inventory", "files", "videos", "variation-images"), yol
            return Yanit(self.ek.setdefault((lid, son), dict(results=[])), self.kota)
        if method == "PATCH":
            assert yol == f"/shops/1/listings/{lid}" and data and set(data) <= {"title", "description"} and self.ilan[lid]["state"] == "active"
            kod, isle = self._kod("PATCH", lid)
            self.yazim.append(("PATCH", lid))
            self.govde.append(data)
            if isle:
                self.ilan[lid].update({a: html.escape(v) for a, v in data.items()})
                self.ilan[lid]["url"] = f"https://www.etsy.com/listing/{lid}/{self.ilan[lid]['title'][:9]}x"
            return self._bitir("PATCH", lid, kod, {})
        assert method == "DELETE" and yol == f"/shops/1/listings/{lid}/files/{son}" and lid in self.dosya and data is None and json is None, (method, yol)
        kod, isle = self._kod("SIL", lid)
        self.yazim.append(("SIL", lid))
        if isle:
            self.dosya[lid] = [dict(x, rank=i) for i, x in enumerate(sorted((x for x in self.dosya[lid] if x["listing_file_id"] != int(son)), key=lambda x: x["rank"]), 1)]
            self.en_az = min(self.en_az, len(self.dosya[lid]))
        return self._bitir("SIL", lid, kod, {})

    def post(self, url, files=None, data=None, headers=None, timeout=None):
        yol = url.replace(E.API, "")
        self.kota -= 1
        lid = re.search(r"/listings/(\d+)", yol)[1]
        self.no += 1
        if yol.endswith("/images"):
            assert yol == f"/shops/1/listings/{lid}/images" and lid in self.kapak and set(data) == {"rank", "overwrite", "alt_text"} and data["rank"] == "1" and data["overwrite"] == "true"
            ic, (kod, isle) = files["image"][1].read(), self._kod("KAPAK", lid)
            self.yazim.append(("KAPAK", lid))
            if isle:
                self.kapak[lid] = ic
                self.ilan[lid]["images"][0] = dict(self.ilan[lid]["images"][0], listing_image_id=self.no, alt_text=html.escape(data["alt_text"]))
            return self._bitir("KAPAK", lid, kod, dict(listing_image_id=self.no))
        assert yol == f"/shops/1/listings/{lid}/files" and set(data) == {"name", "rank"} and files["file"][0] == data["name"] and len(self.dosya[lid]) < 5
        ic, (kod, isle) = files["file"][1].read(), self._kod("DOSYA", lid)
        self.yazim.append(("DOSYA", lid))
        no = self.arsiv.setdefault((lid, data["name"], ic), self.no)
        assert no not in {x["listing_file_id"] for x in self.dosya[lid]}, "duran dosyanin aynisi ikinci kez yuklendi"
        if isle:
            self.dosya[lid].append(dict(listing_file_id=no, filename=data["name"], size_bytes=len(ic), rank=int(data["rank"]), ic=ic))
        return self._bitir("DOSYA", lid, kod, dict(listing_file_id=no))


def kos(S, is_, mod="yaz", urun="kalan", confirm=None):
    E.requests.request, E.requests.post, E.TokenStore = S.request, S.post, Token
    S.out = Path(tempfile.mkdtemp())
    for u in DOSYALI if is_ == "metin" and S.hazir else ():      # sira: once dosya isi; kayitlari Drive'da bitmis durur
        if not (S.dir / "durum" / u / "DURUM.json").is_file():
            K.kaydet(S.dir / "durum" / u, "DURUM.json", dict(dosya_taraf="yeni"))
    try:
        return D.main(["--is", is_, "--mod", mod, "--urun", urun, "--confirm", D.CONFIRM.get(mod, "") if confirm is None else confirm, "--medya", str(S.dir / "medya"), "--durum", str(S.dir / "durum"), "--out", str(S.out)])
    except SystemExit as e:
        return str(e.code)
    except E.requests.exceptions.ConnectionError:            # dosya yuklemesi kopunca betik izle biter, kayit durur
        return "KOPTU"


def plan(S):
    return json.loads((S.out / "PLAN.json").read_text(encoding="utf-8"))


def hal(S, metin=(), dosya=(), kapak=(), ilk=True):
    """Magazanin TAMAMI: yalniz sayilan ilanlarin metni, dosyasi, kapagi yeni; baska hicbir ilanda hicbir sey degismemis; kayitlarda yarim is yok."""
    B, ok = Sahte(ilk=ilk), S.en_az >= 4
    for u, lid in {**LID, "link": LINK}.items():
        L, O = S.ilan[lid], B.ilan[lid]
        bek = D.IS["metin"][u]["yeni"] if u in metin else dict(baslik=K.duz(O["title"]), aciklama=K.duz(O["description"]))
        ok &= K.duz(L["title"]) == bek["baslik"] and K.duz(L["description"]) == bek["aciklama"]
        ok &= {a: v for a, v in L.items() if a not in ("title", "description", "url", "images")} == {a: v for a, v in O.items() if a not in ("title", "description", "url", "images")}
        ok &= L["images"][1:] == O["images"][1:] and L["images"][0]["alt_text"] == O["images"][0]["alt_text"] and (u in kapak or L["images"][0]["listing_image_id"] == O["images"][0]["listing_image_id"] or u in KAPAKLI)
        if lid in S.kapak:
            ok &= S.kapak[lid] == (KAP[u, "yeni"] if u in kapak else B.kapak[lid])
        if lid in S.dosya:
            ok &= [(x["filename"], x["ic"]) for x in sorted(S.dosya[lid], key=lambda x: x["rank"])] == (IC[u, "yeni"] if u in dosya else [(x["filename"], x["ic"]) for x in B.dosya[lid]])
        y = S.dir / "durum" / u / "DURUM.json"
        ok &= not y.is_file() or not {"taban", "degisim", "suren"} & set(json.loads(y.read_text(encoding="utf-8")))
    return ok


# ---------------------------------------------------------------- metin isi
KALAN, DKALAN = ["venusmars", "dolunay", "kadeh", "baris"], ["venusmars", "yukselen", "eklipskasasi", "kaset", "gerisayim"]
S = Sahte(ilk=False)
r = kos(S, "metin", "kuru", "hepsi")
kontrol(f"metin kuru: yazim yok, 5 ilan, {S.bas - S.kota} istek", r == 0 and not S.yazim and hal(S, ilk=False) and all(plan(S)[u]["kalan_is"] == ["metin"] for u in D.IS["metin"]) and S.bas - S.kota == 1)
kontrol("metin: Saturn yazilmadan kalan ve tek ilan yazilmaz", all(durdu(kos(S, "metin", urun=u), "once yalniz saturndefteri") for u in ("kalan", "dolunay")) and not S.yazim)
once = S.kota
r = kos(S, "metin", urun=D.ILK)
TEK = once - S.kota
kontrol(f"metin Saturn: {TEK} istek, tek PATCH, yalniz baslik + aciklama", r == 0 and S.yazim == [("PATCH", LID[D.ILK])] and hal(S, [D.ILK], ilk=False) and set(S.govde[0]) == {"title", "description"} and TEK - 1 <= D.OLAGAN["metin"])
r = kos(S, "metin")
kontrol("metin kalan: 4 ilan, ilan basina tek yazim, dosya ve kapaklar aynen", r == 0 and hal(S, D.IS["metin"], ilk=False) and len(S.yazim) == 5)
kontrol("basligi ayni kalan ilanda baslik hic gonderilmez", S.govde[3] == {"description": D.IS["metin"]["kadeh"]["yeni"]["aciklama"]})
kontrol("yedekler", all((S.out / "dolunay" / x).is_file() for x in ("ONCE.json", "SONRA.json")) and (S.out / "TOPLU.json").is_file())
kontrol("ikinci yaz bos; kuru kalan is bos", kos(S, "metin") == 0 and len(S.yazim) == 5 and kos(S, "metin", "kuru", "hepsi") == 0 and not any(plan(S)[u]["kalan_is"] for u in D.IS["metin"]))
kontrol("metin geri hepsi: birebir ilk hal", kos(S, "metin", "geri", "hepsi") == 0 and hal(S, ilk=False) and len(S.yazim) == 10)
S = Sahte(bayat=3)
r = kos(S, "metin", urun="dolunay")
ust = D.istek({}, dict(metin=True))
kontrol(f"bayat okuma: tamam, {S.bas - S.kota} istek, en kotu {ust}", r == 0 and hal(S, ["dolunay"]) and S.bas - S.kota - 1 <= ust == 53)
S = Sahte(bayat=99)
kontrol("okuma hep bayat: FAIL, sonraki ilana gecilmez, sonra ayni komut tamamlar", durdu(kos(S, "metin"), "YAZILMADI") and len(S.yazim) == 1 and not S.bayat_kalan.clear() and not setattr(S, "bayat", 0) and kos(S, "metin") == 0 and hal(S, KALAN))


def bozuk(ad, soz, degis, is_="metin", **k):
    S = Sahte(**k)
    degis(S)
    kontrol(f"{is_} on kontrol, hicbir sey yazilmaz: {ad}", durdu(kos(S, is_), soz) and not S.yazim)


SON = LID["baris"]
bozuk("taslak (son ilan)", "yayinda degil", lambda S: S.ilan[SON].update(state="draft"))
bozuk("aciklama elle degismis", "farkli", lambda S: S.ilan[SON].update(description=S.ilan[SON]["description"] + " x"))
bozuk("baslik elle degismis", "farkli", lambda S: S.ilan[SON].update(title="x"))
bozuk("baslik yeni, aciklama eski", "farkli", lambda S: S.ilan[SON].update(title=html.escape(D.IS["metin"]["baris"]["yeni"]["baslik"])))
bozuk("ceviri var", "ceviri var", lambda S: None, ceviri=(SON,))
bozuk("ilan toplu okumada yok", "toplu okuma", lambda S: S.ilan.pop(SON))
bozuk("link verilen ilan yayinda degil", "link verilecek", lambda S: S.ilan[LINK].update(state="inactive"))
bozuk("link verilen ilan yok", "toplu okuma", lambda S: S.ilan.pop(LINK))
bozuk("dosya isi yarim", "yarim kalmis", lambda S: K.kaydet(S.dir / "durum" / "venusmars", "DURUM.json", dict(taban={})))
bozuk("dosyalari henuz yenilenmemis ilan", "henuz yenilenmedi", lambda S: setattr(S, "hazir", False))
bozuk("dosyalari geri alinmis ilan", "henuz yenilenmedi", lambda S: K.kaydet(S.dir / "durum" / "venusmars", "DURUM.json", dict(dosya_taraf="eski")))
S = Sahte()
S.hazir = False
kontrol("dosyalar yenilenmeden: kuru ve geri calisir, dosyasiz ilan yazilir", kos(S, "metin", "kuru") == 0 and kos(S, "metin", urun="dolunay") == 0 and hal(S, ["dolunay"]) and kos(S, "metin", "geri", "hepsi") == 0)
S = Sahte(ceviri=(LID["yukselen"],))
S.ilan[LINK]["state"] = "inactive"
S.ilan[LID["saturndefteri"]].update(state="active")
kontrol("geri linklere bakmaz", kos(S, "metin", "geri", D.ILK) == 0)
kontrol("onay sozu, hepsi, bilinmeyen urun", durdu(kos(Sahte(), "metin", confirm="ANLASILIR_METIN_GERI"), "--confirm") and durdu(kos(Sahte(), "metin", "geri", confirm="x"), "--confirm") and durdu(kos(Sahte(), "metin", urun="hepsi"), "once yalniz")
        and durdu(kos(Sahte(), "metin", urun="yukselen"), "planinda yok") and durdu(kos(Sahte(), "dosya", urun="dolunay"), "planinda yok"))
P0 = copy.deepcopy(D.IS["metin"])
for ad, alan, f in (("uzun tire", "aciklama", lambda t: "a — b " + t), ("yasak soz", "aciklama", lambda t: "premium " + t), ("yasak soz baslikta", "baslik", lambda t: "Museum " + t), ("cizim cumlesi yok", "aciklama", lambda t: t.replace(AI, "x")),
                    ("uzun baslik", "baslik", lambda t: "a" * 141), ("iki &", "baslik", lambda t: "A & B & C"), ("iki +", "baslik", lambda t: "A + B + C"), ("susleme", "baslik", lambda t: "A ✦ B"), ("cift bosluk", "baslik", lambda t: "A  B"), ("bos", "baslik", lambda t: ""), ("cift kodlu", "aciklama", lambda t: "&lt; " + t), ("son bosluk", "aciklama", lambda t: t + "\n")):
    D.IS["metin"]["baris"]["yeni"][alan] = f(P0["baris"]["yeni"][alan])
    S = Sahte()
    r = kos(S, "metin")
    kontrol(f"metin kapisi, Etsy hic okunmaz: {ad}", durdu(r, "baris") and S.kota == S.bas)
    D.IS["metin"] = copy.deepcopy(P0)
D.IS["metin"]["baris"]["yeni"]["aciklama"] = P0["baris"]["yeni"]["aciklama"].replace(LINK, SON)
bozuk("ilan kendine link veriyor", "ilanin kendisi", lambda S: None)
D.IS["metin"] = copy.deepcopy(P0)
D.IS["metin"]["baris"]["yeni"] = D.IS["metin"]["baris"]["eski"]
bozuk("eski ve yeni metin ayni", "yazilacak bir sey yok", lambda S: None)
KISA = E.AI_BEYAN_KISA["en"]                             # Serdar 1 Oca 2027 09:28 TR "ok": tek satirlik cumle
D.IS["metin"] = copy.deepcopy(P0)
D.IS["metin"]["baris"]["yeni"]["aciklama"] = f"A kit.\n\n{KISA}"
S = Sahte()
kontrol("kisa yapay zeka cumlesi kendi satirinda gecer, yazilir", kos(S, "metin") == 0 and hal(S, KALAN))
for ad, t in (("cumle icinde", f"A kit. {KISA}"), ("baska sozle", "A kit.\n\nDesigned with the help of AI tools.")):
    D.IS["metin"]["baris"]["yeni"]["aciklama"] = t
    bozuk(f"kisa cumle {ad}", "baris", lambda S: None)
D.IS["metin"] = P0
S = Sahte()
kos(S, "metin", "kuru", "kalan")
gerek = 4 * D.OLAGAN["metin"] + 53 - D.OLAGAN["metin"] + E.KOTA_SINIRI
a, b = Sahte(kota=gerek + 1), Sahte(kota=gerek)
kontrol(f"kota siniri: on okumadan sonra {gerek} yeter, bir eksigi hic yazmaz", kos(a, "metin") == 0 and hal(a, KALAN) and durdu(kos(b, "metin"), "hicbir sey yazilmadi") and not b.yazim)
S = Sahte()
S.yan = lambda S, ne, lid: len(S.yazim) == 2 and setattr(S, "kota", 30)
kontrol("kota ortada eriyince ilan sinirinda durur, sonra surer", durdu(kos(S, "metin"), "bu ilana hicbir sey yazilmadi") and hal(S, KALAN[:2]) and not setattr(S, "kota", 3000) and not setattr(S, "yan", None) and kos(S, "metin") == 0 and hal(S, KALAN))
for kod in (400, 0, 500):
    for son in ("yaz", "geri"):
        S = Sahte(kod={"PATCH": [(kod, False)] * 9})
        r, S.kod = kos(S, "metin", urun="dolunay"), {}
        kontrol(f"PATCH {kod} islenmedi: DUR, sonra {son}", durdu(r, "YAZILMADI") and hal(S) and kos(S, "metin", son, "dolunay") == 0 and hal(S, ["dolunay"] * (son == "yaz")))
S = Sahte(kod={"PATCH": [(0, True)]})
kontrol("PATCH cevabi kopuk ama islenmis: geri okumayla PASS", kos(S, "metin", urun="dolunay") == 0 and hal(S, ["dolunay"]))
for ad, degis in (("etiket", dict(tags=["z"])), ("fiyat", dict(price=1)), ("durum", dict(state="inactive")), ("metin kirpildi", dict(title="kirpik"))):
    S = Sahte(yan=lambda S, ne, lid: S.ilan[lid].update(degis))
    kontrol(f"yazimdan sonra {ad} degisirse FAIL, sonraki ilana gecilmez", durdu(kos(S, "metin"), "geri okuma FAIL") and len(S.yazim) == 1)
S = Sahte()
S.istek0 = S.request


def arada(method, url, **k):                             # on okumadan sonra, yazimdan hemen once biri panelden metni degistirir / ilani kapatir
    r = S.istek0(method, url, **k)
    if url.endswith("/files"):
        S.ilan[LID["dolunay"]].update(S.arada)
    return r


for S.arada, soz in ((dict(description="elle"), "yedekten sonra"), (dict(state="inactive"), "yayinda degil")):
    S.request = arada
    kontrol(f"yazimdan hemen once degisirse yazilmaz: {soz}", durdu(kos(S, "metin", urun="dolunay"), soz) and not S.yazim)
    S.ilan = Sahte().ilan

# ---------------------------------------------------------------- dosya isi
S = Sahte()
r = kos(S, "dosya", "kuru", "kalan")
on = S.bas - S.kota
kontrol(f"dosya kuru kalan: {on} istek, yalniz bes dosyali ilan, kapaklar secilmez", r == 0 and not S.yazim and [u for u in plan(S) if u in LID] == DKALAN and all(plan(S)[u]["kalan_is"] == ["dosya"] for u in DKALAN))
gerek = sum(plan(S)[u]["olagan_istek"] for u in DKALAN) + max(plan(S)[u]["en_cok_istek"] - plan(S)[u]["olagan_istek"] for u in DKALAN) + E.KOTA_SINIRI
once = S.kota
r = kos(S, "dosya")
COK = once - S.kota
kontrol(f"dosya kalan: {COK} istek, metin ve kapak hic yazilmaz", r == 0 and hal(S, dosya=DKALAN) and {x for x, _ in S.yazim} == {"SIL", "DOSYA"} and len(S.yazim) == 50 and COK - on <= 5 * D.OLAGAN["dosya"])
kontrol("dosya ikinci yaz bos; geri kalan birebir ilk hal", kos(S, "dosya") == 0 and len(S.yazim) == 50 and kos(S, "dosya", "geri", "kalan") == 0 and hal(S))
a, b = Sahte(kota=gerek + on), Sahte(kota=gerek + on - 1)
kontrol(f"dosya kota siniri: baslarken {gerek + on}", kos(a, "dosya") == 0 and hal(a, dosya=DKALAN) and durdu(kos(b, "dosya"), "hicbir sey yazilmadi") and not b.yazim)
S = Sahte()
r = [kos(S, "dosya", urun="eklipskasasi"), S.bas - S.kota]
kontrol(f"tek dosyali ilan {r[1]} istek; metin isi dosyadan sonra da yurur", r[0] == 0 and kos(S, "metin") == 0 and hal(S, KALAN, ["eklipskasasi"]))
S = Sahte()
r = [kos(S, "dosya", urun="merkur"), S.bas - S.kota]
kontrol(f"kapak yalniz adiyla secilince, {r[1]} istek; geri eski kapak", r[0] == 0 and S.yazim == [("KAPAK", LID["merkur"])] and hal(S, kapak=["merkur"]) and r[1] - 8 <= D.OLAGAN["kapak"] and kos(S, "dosya", "geri", "merkur") == 0 and S.kapak[LID["merkur"]] == KAP["merkur", "eski"])
S.ilan[LID["gokmetro"]]["images"][0]["listing_image_id"] += 7
kontrol("bilinmeyen kapaga dokunulmaz", durdu(kos(S, "dosya", urun="gokmetro"), "bilinen kapak"))
y = Path("durum", D.ILK, "DURUM.json")
for ad, degis in (("is yarim", lambda d: d.update(taban={})), ("dosyalar yazilmamis", lambda d: d.pop("dosya_taraf")), ("dosyalar geri alinmis", lambda d: d.update(dosya_taraf="eski")), ("kapak yazilmamis", lambda d: d.pop("sha"))):
    S = Sahte()
    d = json.loads((S.dir / y).read_text(encoding="utf-8"))
    degis(d)
    (S.dir / y).write_text(json.dumps(d), encoding="utf-8")
    kontrol(f"dosya pilot kapisi: Saturn kaydinda {ad} ise yazilmaz", durdu(kos(S, "dosya"), "once yalniz saturndefteri") and not S.yazim)
YK = LID["yukselen"]
bozuk("taslak", "yayinda degil", lambda S: S.ilan[YK].update(state="draft"), "dosya")
bozuk("canlida dosya baska boyda", "beklenen (eski) degil", lambda S: S.dosya[YK][1].update(size_bytes=9), "dosya")
bozuk("canlida dosya eksik", "beklenen (eski) degil", lambda S: S.dosya[YK].pop(), "dosya")
bozuk("yeni dosya eksik", "indirme dosyasi yok", lambda S: (S.dir / "medya/venusmars/yeni" / IC["venusmars", "yeni"][0][0]).unlink(), "dosya")
bozuk("eski dosya bozuk (geri donulemez)", "indirme dosyasi yok", lambda S: (S.dir / "medya/kaset/eski" / IC["kaset", "eski"][2][0]).write_bytes(b"x"), "dosya")
for ne in ("SIL", "DOSYA"):
    for kod in (400, 0, 500):
        for son in ("yaz", "geri"):
            S = Sahte(kod={ne: [(200, True)] + [(kod, False)] * 9})
            r, S.kod = kos(S, "dosya", urun="venusmars"), {}
            ok = kos(S, "dosya", son, "venusmars")
            if ok != 0 and son == "geri" and "ikinci kez" in str(ok):      # belgede: once yaz biter, sonra geri
                ok = kos(S, "dosya", urun="venusmars") or kos(S, "dosya", "geri", "venusmars")
            kontrol(f"{ne} {kod} islenmedi: DUR, sonra {son} tamamlar", isinstance(r, str) and ok == 0 and hal(S, dosya=["venusmars"] * (son == "yaz")))
S = Sahte(kod={"DOSYA": [(200, True), (0, True)]})
kontrol("dosya cevabi kopuk ama islenmis: kaldigi yerden tamam", kos(S, "dosya", urun="yukselen") == "KOPTU" and kos(S, "dosya", urun="yukselen") == 0 and hal(S, dosya=["yukselen"]))
S = Sahte(yan=lambda S, ne, lid: S.ilan[lid].update(title="bozuldu"))
kontrol("dosya isinde baska alan degisirse FAIL ve durur", isinstance(kos(S, "dosya"), str) and {lid for _, lid in S.yazim} == {LID["venusmars"]})

S = Sahte()
r = [kos(S, "dosya", urun="venusmars"), kos(S, "metin", urun="venusmars"), len(S.yazim)]
kontrol("dosyalar, metin yeniyken geri alinmaz; once metin geri, sonra dosya geri", r[:2] == [0, 0] and durdu(kos(S, "dosya", "geri", "venusmars"), "once --is metin") and len(S.yazim) == r[2] and hal(S, ["venusmars"], ["venusmars"])
        and kos(S, "metin", "geri", "venusmars") == 0 and kos(S, "dosya", "geri", "venusmars") == 0 and hal(S))
S = Sahte(ilk=False)                                     # Saturn'un kaydi aracin yazdigi bicimde (Drive'daki gercek kayit gibi: listing_id, kimlik, dosya_taban)
r = [kos(S, "dosya", urun=D.ILK), kos(S, "dosya", "kuru", "hepsi"), kos(S, "dosya"), kos(S, "dosya", "geri", D.ILK)]
kontrol("gercek bicimli Saturn kaydiyla kuru hepsi, kalan ve geri", r == [0] * 4 and hal(S, dosya=DKALAN, ilk=False))

# ---------------------------------------------------------------- istemci
for is_, izinli, yasak in (("metin", [("PATCH", f"/shops/1/listings/{LID['dolunay']}", dict(title="a", description="b"))], [("PATCH", f"/shops/1/listings/{LID['dolunay']}", dict(title="a", price=1)), ("PATCH", f"/shops/1/listings/{LID['dolunay']}", dict(state="active")),
                            ("PATCH", f"/shops/1/listings/{YK}", dict(title="a")), ("DELETE", f"/shops/1/listings/{LID['venusmars']}/files/1", None), ("POST", f"/shops/1/listings/{LID['saturndefteri']}/images", dict(rank="1", overwrite="true", alt_text="a"))]),
                           ("dosya", [], [("PATCH", f"/shops/1/listings/{YK}", dict(title="a")), ("PATCH", f"/shops/1/listings/{YK}", dict(description="a")), ("DELETE", f"/shops/1/listings/{YK}/files/1", None), ("DELETE", f"/shops/1/listings/{YK}", None)])):
    D.kur(is_)
    api, ok = D.Istemci(Token()), True
    for m, yol, v in izinli + yasak:
        api.metin_izin = (yol, v)
        api.izin = (m, yol, v)
        ok &= bool(dener(api._izin, m, yol, v)) == ((m, yol, v) in yasak)
        api.metin_izin = None
        ok &= bool(dener(api._izin, m, yol, v))
    kontrol(f"istemci ({is_}): yalniz o an hazirlanan, plandaki ilanin izinli alanlari", ok)
print(f"ISTEK: metin tek ilan {TEK}, kalan {len(METIN) - 1} ilan ~{2 + 16 * (len(METIN) - 1)} (baslarken en az {2 + (len(METIN) - 1) * D.OLAGAN['metin'] + 53 - D.OLAGAN['metin'] + E.KOTA_SINIRI}) | dosya bes ilan {COK}, baslarken en az {gerek + on}, kuru {on}")
print("FAIL: " + "; ".join(HATA) if HATA else "HEPSI PASS")
sys.exit(1 if HATA else 0)
