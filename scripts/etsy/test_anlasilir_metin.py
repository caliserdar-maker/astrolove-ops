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
E.time.sleep = F.time.sleep = K.time.sleep = G.time.sleep = G.D.time.sleep = lambda n: None
os.environ.update(ETSY_API_KEY="k", ETSY_SHARED_SECRET="s", ETSY_SHOP_ID="1", TOKEN_FILE="yok")
KOPUK = E.requests.exceptions.ConnectionError("koptu")
HATA = []


def kontrol(ad, ok):
    print(("PASS " if ok else "FAIL ") + ad)
    if not ok:
        HATA.append(ad)


# ---------------------------------------------------------------- plan
LID = {u: P["ilan"] for u, P in D.PLAN.items()}
ONAYLI = dict(saturndefteri="4652683312", gokmetro="4647835004", dolunay="4647845919", venusgulu="4647847063", takimyildiz="4647668990", dogumayi="4652634172", venusmars="4647300326", ayniay="4647267092",
              ayposteri="4647765248", tutulma="4647667842", merkur="4647639934", misafiryildiz="4652641845", dogumgunu="4652655808", eklipskasasi="4652615757", bakim="4647651546", gerisayim="4647827556",
              gokdurumu="4652655090", anibileti="4652615091", ayabirlikte="4652660197", kapiaskisi="4647633091", kadehkonusmasi="4647841910", baris="4647291324")
kontrol("plan: 22 metin + Yukselen (yalniz dosya)", {u: LID[u] for u, P in D.PLAN.items() if P["metin"]} == ONAYLI and len(ONAYLI) == 22 and set(D.PLAN) - set(ONAYLI) == {"yukselen"} and LID["yukselen"] == "4652672960")
kontrol("plan: gruplar", D.GRUP["kalan"][-2:] == ["venusmars", "yukselen"] and len(D.GRUP["kalan"]) == 22 and D.ILK not in D.GRUP["kalan"] and set(D.GRUP["hepsi"]) == set(D.PLAN))
kontrol("plan: indirme dosyasi yalniz iki ilanda", [u for u, P in D.PLAN.items() if "dosya" in P] == ["venusmars", "yukselen"])
ESKI, YENI, SAYI = {}, {}, 0
for u, P in D.PLAN.items():
    t = None
    for ad in P["kaynak"]:                               # canlidaki metin = plan dosyasi, varsa ustune _yeni; yazimdan sonra yeni metne gecer: iki hal de kabul
        J = json.loads(Path(__file__).with_name(ad).read_text(encoding="utf-8"))
        t = J.get("aciklama") or t
    if P["metin"] and D.MD.ozet(t) == P["ozet"]["yeni"]:
        for c in P["metin"][::-1]:
            t = t.replace(c["yeni"], c["eski"])
    ESKI[u] = YENI[u] = t
    if not P["metin"]:
        continue
    YENI[u] = D.metin_isi(P, t, "yeni") or t
    link = [re.findall(r"https?://\S+", x) for x in (ESKI[u], YENI[u])]
    ok = K.duz(YENI[u]) != K.duz(ESKI[u]) and K.duz(D.metin_isi(P, YENI[u], "eski")) == K.duz(ESKI[u]) and D.metin_isi(P, YENI[u], "yeni") is None and link[0] == link[1]
    for c in P["metin"]:
        ok &= not re.search("[–—'\"]", c["yeni"].replace(c["eski"], "")) and "  " not in c["yeni"]
    for s in ("Instant download. Nothing is shipped.", "because the Etsy app cannot download them.", "No physical item will be sent."):
        ok &= (s in ESKI[u]) == (s in YENI[u])
    ok &= YENI[u].count("•") == ESKI[u].count("•") + sum(c["yeni"].count("•") - c["eski"].count("•") for c in P["metin"]) and not re.search(r"\n{3}", YENI[u])
    kontrol(f"{u}: metin iki yonde birebir, link ve indirme bilgisi degismez, duz kesme ve uzun tire yok", ok)
for soz in ("two separate programs", "were compared with NASA", "checked against three other"):
    kontrol(f"'{soz}' cumlesine dokunulmadi", any(soz in t for t in ESKI.values()) and all((soz in ESKI[u]) == (soz in YENI[u]) for u in ESKI))
INGILIZCE = {"saturndefteri", "dogumgunu", "dogumayi", "ayabirlikte", "misafiryildiz", "gokmetro", "venusgulu", "takimyildiz", "ayniay", "ayposteri", "tutulma"}
kontrol("dosyanin Ingilizce oldugu artik 22 ilanin hepsinde yazar; satir yalniz eksik olan 11 ilana eklenir", {u for u in ONAYLI if "Written in English." in YENI[u] and "Written in English." not in ESKI[u]} == INGILIZCE
        and all("English" in YENI[u] for u in ONAYLI) and all(YENI[u].count("\n• Written in English.\n") == 1 and "English" not in ESKI[u] for u in INGILIZCE))
VM_NOT = "• The pages for two playfully compare Venus and Mars only. In astrology, a full compatibility reading uses both people’s whole birth charts, based on birth date, time and place. This book does not do that."
kontrol("Venus-Mars: uyum notu ile yeni ilk cumle ayni yazimda, not 'You look up' maddesinin hemen altinda", YENI["venusmars"].startswith("A printable book that helps you find your Venus sign") and re.search(r"\n• You look up your own signs\.[^\n]*\n" + re.escape(VM_NOT) + "\n", YENI["venusmars"]))
for u, degisen in (("venusmars", [0, 1, 2, 3, 4]), ("yukselen", [0, 2, 3])):
    X = D.PLAN[u]["dosya"]
    J = json.loads(Path(__file__).with_name(f"dijital_{u}.json").read_text(encoding="utf-8"))["dosyalar"]
    J = [{a: f[a] for a in ("dosya", "bayt", "sha256")} for f in J]
    kontrol(f"{u}: eski dosyalar yayindaki plan, ad ve sira ayni, yalniz beklenenler degisir, 20 MB alti", J in (X["eski"], X["yeni"]) and [f["dosya"] for f in X["eski"]] == [f["dosya"] for f in X["yeni"]]
            and [i for i, (a, b) in enumerate(zip(X["eski"], X["yeni"])) if a != b] == degisen and all(f["bayt"] < 20 * 1000 * 1000 and re.fullmatch("[0-9a-f]{64}", f["sha256"]) for f in X["yeni"]) and len(X["yeni"]) == 5)

DEGISEN = {"venusmars": (0, 1, 2, 3, 4), "yukselen": (0, 2, 3)}
IC = {(u, t): [(f["dosya"], (f"{u} {t if i in DEGISEN[u] else 'ayni'} {i}" + "x" * i).encode()) for i, f in enumerate(D.PLAN[u]["dosya"][t])] for u in DEGISEN for t in ("eski", "yeni")}
for (u, t), L in IC.items():
    D.PLAN[u]["dosya"][t] = [dict(dosya=a, bayt=len(b), sha256=hashlib.sha256(b).hexdigest()) for a, b in L]
UR = {v: k for k, v in LID.items()}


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
    """kod: {("PATCH"|"SIL"|"DOSYA"): [(http kodu, islendi), ...]}, 0 = kopma. yan(S, ne, lid): yazimdan sonra yan etki. ilk: Saturn onceden yazilmis. bayat: her yazimdan sonra bu kadar okuma eski hali gosterir."""
    def __init__(self, kota=5000, kod=None, yan=None, ceviri=(), ilk=True, bayat=0):
        self.bayat, self.bayat_kalan, self.anlik = bayat, {}, {}
        self.kota, self.bas, self.kod, self.yan, self.ceviri, self.yazim, self.no, self.en_az = kota, kota, kod or {}, yan, ceviri, [], 5000, 5
        self.dir, self.ilan, self.dosya, self.arsiv, self.ek = Path(tempfile.mkdtemp()), {}, {}, {}, {}
        for u, lid in LID.items():
            R = [dict(listing_image_id=int(lid) % 1000 * 100 + r, rank=r, alt_text=f"alt {r}", full_width=2000, full_height=2000) for r in range(1, 11)]
            m = YENI if ilk and u == D.ILK else ESKI
            self.ilan[lid] = dict(listing_id=int(lid), shop_id=1, state="active", title=u, description=html.escape(m[u]), tags=["a"], quantity=999, views=1, updated_timestamp=1, images=R, language="en-US",
                                  price=dict(amount=100, divisor=100, currency_code="USD"))
        for (u, t), L in IC.items():
            for a, b in L:
                y = self.dir / "medya" / u / t / a
                y.parent.mkdir(parents=True, exist_ok=True)
                y.write_bytes(b)
            if t == "eski":
                self.dosya[LID[u]] = [dict(listing_file_id=int(LID[u]) % 1000 * 10 + i, filename=a, size_bytes=len(b), rank=i, ic=b) for i, (a, b) in enumerate(L, 1)]
                self.arsiv.update({(LID[u], a, b): int(LID[u]) % 1000 * 10 + i for i, (a, b) in enumerate(L, 1)})      # ayni icerige Etsy eski kimligi geri verir (30 Ara)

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
            assert yol == f"/shops/1/listings/{lid}" and set(data) == {"description"} and self.ilan[lid]["state"] == "active"
            kod, isle = self._kod("PATCH", lid)
            self.yazim.append(("PATCH", lid))
            if isle:
                self.ilan[lid]["description"] = html.escape(data["description"])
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
        assert yol == f"/shops/1/listings/{lid}/files" and set(data) == {"name", "rank"} and files["file"][0] == data["name"] and len(self.dosya[lid]) < 5
        ic, (kod, isle) = files["file"][1].read(), self._kod("DOSYA", lid)
        self.yazim.append(("DOSYA", lid))
        self.no += 1
        no = self.arsiv.setdefault((lid, data["name"], ic), self.no)
        assert no not in {x["listing_file_id"] for x in self.dosya[lid]}, "duran dosyanin aynisi ikinci kez yuklendi"
        if isle:
            self.dosya[lid].append(dict(listing_file_id=no, filename=data["name"], size_bytes=len(ic), rank=int(data["rank"]), ic=ic))
        return self._bitir("DOSYA", lid, kod, dict(listing_file_id=no))


def kos(S, mod="yaz", urun="kalan", confirm=None):
    E.requests.request, E.requests.post, E.TokenStore = S.request, S.post, Token
    S.out = Path(tempfile.mkdtemp())
    try:
        return D.main(["--mod", mod, "--urun", urun, "--confirm", D.CONFIRM.get(mod, "") if confirm is None else confirm, "--medya", str(S.dir / "medya"), "--durum", str(S.dir / "durum"), "--out", str(S.out)])
    except SystemExit as e:
        return str(e.code)
    except E.requests.exceptions.ConnectionError:            # dosya yuklemesi kopunca betik izle biter, kayit durur
        return "KOPTU"


def durdu(r, soz):
    return isinstance(r, str) and soz in r


def hal(S, u, t):
    """Ilan t halinde (metin + dosyalar), baska hicbir sey degismemis, kayit temiz."""
    L, B = S.ilan[LID[u]], Sahte()
    ok = K.duz(L["description"]) == K.duz({"eski": ESKI, "yeni": YENI}[t][u]) and all(L[a] == B.ilan[LID[u]][a] for a in ("title", "state", "tags", "price", "images"))
    if u in DEGISEN:
        y = S.dir / "durum" / u / "DURUM.json"
        d = json.loads(y.read_text(encoding="utf-8")) if y.is_file() else {}
        ok &= [(x["filename"], x["ic"]) for x in sorted(S.dosya[LID[u]], key=lambda x: x["rank"])] == IC[u, t] and not {"taban", "degisim"} & set(d) and S.en_az >= 4
    return ok


def plan(S):
    return json.loads((S.out / "PLAN.json").read_text(encoding="utf-8"))


# ---------------------------------------------------------------- akis
S = Sahte(ilk=False)
r = kos(S, "kuru", "hepsi")
kontrol(f"kuru hepsi: yazim yok, 23 ilanda is var, {S.bas - S.kota} istek", r == 0 and not S.yazim and all(plan(S)[u]["kalan_is"] for u in D.PLAN) and plan(S)["venusmars"]["kalan_is"] == ["metin", "dosya"] and plan(S)["yukselen"]["kalan_is"] == ["dosya"] and S.bas - S.kota == 15)
S = Sahte(ilk=False)
r = kos(S, urun=D.ILK)
tek = S.bas - S.kota
kontrol(f"yaz yalniz Saturn: {tek} istek, tek yazim, otekiler eski", r == 0 and S.yazim == [("PATCH", LID[D.ILK])] and hal(S, D.ILK, "yeni") and all(hal(S, u, "eski") for u in D.PLAN if u != D.ILK))
once = S.kota
r = kos(S)
cok = once - S.kota
kontrol(f"yaz kalan: {cok} istek, 22 ilan yeni, dosyali ilanlar sonda", r == 0 and all(hal(S, u, "yeni") for u in D.PLAN) and S.yazim[-21:] == [("PATCH", LID["venusmars"])] + [("SIL", LID["venusmars"]), ("DOSYA", LID["venusmars"])] * 5 + [("SIL", LID["yukselen"]), ("DOSYA", LID["yukselen"])] * 5)
kontrol("yedekler", all((S.out / "venusmars" / x).is_file() for x in ("ILK.json", "ONCE.json", "SONRA.json", "dosya/ONCE.json", "dosya/SONRA.json")) and (S.out / "TOPLU.json").is_file())
n = len(S.yazim)
kontrol("ikinci yaz hicbir sey yazmaz; kuru 'kalan is' bos", kos(S) == 0 and len(S.yazim) == n and kos(S, "kuru", "hepsi") == 0 and not any(plan(S)[u]["kalan_is"] for u in D.PLAN))
for u in D.PLAN:                                         # sonra kapaklar baska iste degisirse geri donus kilitlenmez
    S.ilan[LID[u]]["images"][0]["listing_image_id"] += 50
r = kos(S, "geri", "hepsi")
for u in D.PLAN:
    S.ilan[LID[u]]["images"][0]["listing_image_id"] -= 50
kontrol("geri hepsi: metin ve dosyalar eski (kapaklar arada degismis olsa da)", r == 0 and all(hal(S, u, "eski") for u in D.PLAN))
a, b = Sahte(), Sahte()
kos(a, urun="venusmars")
kos(b, urun="dolunay")
kontrol(f"olagan istek hesabi tutuyor (metin {b.bas - b.kota}, metin + dosya {a.bas - a.kota})", b.bas - b.kota <= D.OLAGAN["metin"] and a.bas - a.kota - 8 <= D.OLAGAN["metin"] + D.OLAGAN["dosya"])
kontrol("en kotu hesap: metin 53, dosya 190, ikisi 236", [D.istek(D.PLAN["venusmars"], dict(metin=m, dosya=d)) for m, d in ((1, 0), (0, 1), (1, 1))] == [53, 190, 236])
for u in ("venusmars", "yukselen", "dolunay"):          # Etsy yazimdan sonra bir sure eski hali gosterirse: biter ve en kotu hesabi asmaz
    c = Sahte(bayat=3)
    r = kos(c, urun=u)
    ust = D.istek(D.PLAN[u], dict(metin=bool(D.PLAN[u]["metin"]), dosya="dosya" in D.PLAN[u]))
    kontrol(f"bayat okuma {u}: tamam, {c.bas - c.kota} istek, en kotu {ust}", r == 0 and hal(c, u, "yeni") and c.bas - c.kota - 8 <= ust)

# ---------------------------------------------------------------- on kapilar
kontrol("yanlis onay sozu", durdu(kos(Sahte(), confirm="ANLASILIR_METIN_GERI"), "--confirm ANLASILIR_METIN_YAZ") and durdu(kos(Sahte(), "geri", confirm="x"), "--confirm ANLASILIR_METIN_GERI"))
S = Sahte()
kontrol("yaz hepsi yok: once tek ilan", durdu(kos(S, urun="hepsi"), "once yalniz") and S.kota == S.bas)
for u in ("kalan", "venusmars", "yukselen", "dolunay"):
    S = Sahte(ilk=False)
    kontrol(f"yaz {u}: Saturn henuz yazilmadiysa hicbir sey yazilmaz; geri serbest", durdu(kos(S, urun=u), "once yalniz saturndefteri") and not S.yazim and kos(S, "geri", u) == 0 and not S.yazim)


def bozuk(ad, soz, degis, **k):
    S = Sahte(**k)
    degis(S)
    kontrol(f"on kontrol, hicbir sey yazilmaz: {ad}", durdu(kos(S), soz) and not S.yazim)


SON, YK = LID["yukselen"], LID["kadehkonusmasi"]
bozuk("taslak (son ilan)", "yayinda degil", lambda S: S.ilan[SON].update(state="draft"))
bozuk("metin elle degismis", "farkli", lambda S: S.ilan[YK].update(description=S.ilan[YK]["description"] + " x"))
bozuk("cift kodlanmis isaret", "farkli", lambda S: S.ilan[YK].update(description=S.ilan[YK]["description"] + " &amp;lt;"))
bozuk("ceviri var", "ceviri var", lambda S: None, ceviri=(YK,))
bozuk("ilan toplu okumada yok", "toplu okuma", lambda S: S.ilan.pop(YK))
bozuk("canlida indirme dosyasi baska boyda", "beklenen (eski) degil", lambda S: S.dosya[SON][1].update(size_bytes=9))
bozuk("canlida indirme dosyasi eksik", "beklenen (eski) degil", lambda S: S.dosya[SON].pop())
bozuk("yeni dosya eksik", "indirme dosyasi yok", lambda S: (S.dir / "medya/venusmars/yeni" / IC["venusmars", "yeni"][0][0]).unlink())
bozuk("eski dosya bozuk (geri donulemez)", "indirme dosyasi yok", lambda S: (S.dir / "medya/yukselen/eski" / IC["yukselen", "eski"][2][0]).write_bytes(b"x"))
S = Sahte()
kos(S, "kuru", "kalan")
gerek = sum(plan(S)[u]["olagan_istek"] for u in D.GRUP["kalan"]) + max(plan(S)[u]["en_cok_istek"] - plan(S)[u]["olagan_istek"] for u in D.GRUP["kalan"]) + E.KOTA_SINIRI
a, b = Sahte(kota=gerek + 15), Sahte(kota=gerek + 14)    # 15 = on okuma
kontrol(f"kota siniri: on okumadan sonra {gerek} yeter, bir eksigi hic yazmaz", kos(a) == 0 and all(hal(a, u, "yeni") for u in D.GRUP["kalan"]) and durdu(kos(b), "hicbir sey yazilmadi") and not b.yazim)
print(f"ISTEK: kuru hepsi 15 | Saturn olagan {tek} | kalan olagan {cok}, baslarken en az {gerek + 15}")
S = Sahte()                                              # kota ortada baska nedenle eridi: ilan yarim kalmaz
S.yan = lambda S, ne, lid: len(S.yazim) == 5 and setattr(S, "kota", 40)
r = kos(S)
kontrol("kota ortada eriyince ilan sinirinda durur, sonra kaldigi yerden surer", durdu(r, "bu ilana hicbir sey yazilmadi") and S.kota >= E.KOTA_SINIRI and all(hal(S, u, "yeni") or hal(S, u, "eski") for u in D.PLAN)
        and not setattr(S, "kota", 3000) and not setattr(S, "yan", None) and kos(S) == 0 and all(hal(S, u, "yeni") for u in D.GRUP["kalan"]))

# ---------------------------------------------------------------- hatalar
for ne, soz in (("PATCH", "YAZILMADI"), ("SIL", ""), ("DOSYA", "")):
    for kod in (400, 0, 500):
        for son in ("yaz", "geri"):
            S = Sahte(kod={ne: [(200, True)] * (ne != "PATCH") + [(kod, False)] * 9})
            r = kos(S, urun="venusmars")
            S.kod = {}
            kontrol(f"{ne} {kod} islenmedi: DUR, sonra {son} tamamlar", isinstance(r, str) and soz in r and (kos(S, son, "venusmars") == 0 and hal(S, "venusmars", "yeni" if son == "yaz" else "eski") or (son == "geri" and "ikinci kez" in str(kos(S, "geri", "venusmars")) and kos(S, urun="venusmars") == 0 and kos(S, "geri", "venusmars") == 0 and hal(S, "venusmars", "eski"))))
S = Sahte(ceviri=(SON,))
kontrol("ceviri yalniz metni degisen ilanda durdurur: Yukselen dosyalari yazilir", kos(S, urun="yukselen") == 0 and hal(S, "yukselen", "yeni"))
S = Sahte(kod={"PATCH": [(0, True)]})
kontrol("PATCH cevabi kopuk ama islenmis: geri okumayla PASS", kos(S, urun="dolunay") == 0 and hal(S, "dolunay", "yeni"))
S = Sahte(kod={"DOSYA": [(200, True), (0, True)]})
r = kos(S, urun="yukselen")
kontrol("dosya cevabi kopuk ama islenmis: kaldigi yerden tamam", r == "KOPTU" and kos(S, urun="yukselen") == 0 and hal(S, "yukselen", "yeni"))
S = Sahte(yan=lambda S, ne, lid: ne == "PATCH" and S.ilan[lid].update(title="bozuldu"))
kontrol("baska alan degisirse FAIL ve sonraki ilana gecilmez", durdu(kos(S), "geri okuma FAIL") and len(S.yazim) == 1)
S = Sahte(yan=lambda S, ne, lid: ne == "PATCH" and lid == LID["venusmars"] and S.ilan[lid].update(state="inactive"))
kontrol("ilan metinden sonra yayindan cikarsa dosyalara dokunulmaz", isinstance(kos(S, urun="venusmars"), str) and S.yazim == [("PATCH", LID["venusmars"])])

# ---------------------------------------------------------------- istemci
api, P1 = D.Istemci(Token()), f"/shops/1/listings/{LID['venusmars']}"
S = Sahte()
E.requests.request, E.requests.post = S.request, S.post


def yasak(f, **izin):
    api.izin = api.dosya_ilan = api.sil_izni = None
    for a, v in izin.items():
        setattr(api, a, v)
    try:
        f()
        return False
    except SystemExit as e:
        return "YASAK" in str(e.code)


V = dict(dosya_ilan=LID["venusmars"], sil_izni=7)
kontrol("istemci: izinsiz, baska alan, baska ilan, gorsel ve kutu yazimi hep yasak", all((
    yasak(lambda: api.patch(P1, {"description": "x"})), yasak(lambda: api.patch(P1, {"state": "active"}), izin=(P1, {"state": "active"})),
    yasak(lambda: api.patch("/shops/1/listings/999", {"description": "x"}), izin=("/shops/1/listings/999", {"description": "x"})),
    yasak(lambda: api.delete(P1 + "/files/8"), **V), yasak(lambda: api.delete(P1 + "/files/7")), yasak(lambda: api.post_file(P1 + "/files", {}, data={"name": "a", "rank": "1"})),
    yasak(lambda: api.post_file(f"/shops/1/listings/{SON}/files", {}, data={"name": "a", "rank": "1"}), **V),
    yasak(lambda: api.post_file(P1 + "/images", {}, data={"rank": "1"}), izin=("POST", P1 + "/images", {"rank": "1"})),
    yasak(lambda: api.post_json(P1 + "/personalization", {"a": 1}), izin=("POST", P1 + "/personalization", {"a": 1})), yasak(lambda: api.delete(P1), izin=("DELETE", P1, None)))) and not S.yazim)
if HATA:
    raise SystemExit(f"FAIL {len(HATA)}: {HATA}")
print("HEPSI PASS")
