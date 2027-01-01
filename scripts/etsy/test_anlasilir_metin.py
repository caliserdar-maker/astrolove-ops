#!/usr/bin/env python3
"""anlasilir_metin testi: ag KAPALI, gercek istemci (etsy_common), sahte requests. Kullanim: python3 scripts/etsy/test_anlasilir_metin.py"""
import copy
import hashlib
import html
import io
import json
import os
import re
import shutil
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
EKLER = ["dosya_kapak", "ingilizce"]
kontrol("ek paketler: acik listesi yalniz bilinen paketler", list(D.EK["paket"]) == EKLER and D.EK["acik"] == [x for x in EKLER if x in D.EK["acik"]])


def ekler(*acik):
    D.EK["acik"] = list(acik)
    D.kur(acik)


ekler()                                                  # once kapali hal: temel is (22 metin + 2 ilanin dosyalari) eklerden etkilenmez
kontrol("ekler kapali: plan birebir temel plan", D.PLAN == D.TEMEL)
LID = {u: P["ilan"] for u, P in D.PLAN.items()}
ONAYLI = dict(saturndefteri="4652683312", gokmetro="4647835004", dolunay="4647845919", venusgulu="4647847063", takimyildiz="4647668990", dogumayi="4652634172", venusmars="4647300326", ayniay="4647267092",
              ayposteri="4647765248", tutulma="4647667842", merkur="4647639934", misafiryildiz="4652641845", dogumgunu="4652655808", eklipskasasi="4652615757", bakim="4647651546", gerisayim="4647827556",
              gokdurumu="4652655090", anibileti="4652615091", ayabirlikte="4652660197", kapiaskisi="4647633091", kadehkonusmasi="4647841910", baris="4647291324")
kontrol("plan: 22 metin + Yukselen (yalniz dosya)", {u: LID[u] for u, P in D.PLAN.items() if P["metin"]} == ONAYLI and len(ONAYLI) == 22 and set(D.PLAN) - set(ONAYLI) == {"yukselen"} and LID["yukselen"] == "4652672960")
kontrol("plan: gruplar", D.GRUP["kalan"][-2:] == ["venusmars", "yukselen"] and len(D.GRUP["kalan"]) == 22 and D.ILK not in D.GRUP["kalan"] and set(D.GRUP["hepsi"]) == set(D.PLAN))
kontrol("plan: indirme dosyasi yalniz iki ilanda", [u for u, P in D.PLAN.items() if "dosya" in P] == ["venusmars", "yukselen"])
ESKI, YENI, KAPALI = {}, {}, list(D.PLAN)


def metin_oku(u, P):
    t = None
    for ad in P["kaynak"]:                               # canlidaki metin = plan dosyasi, varsa ustune _yeni; yazimdan sonra yeni metne gecer: iki hal de kabul
        J = json.loads(Path(__file__).with_name(ad).read_text(encoding="utf-8"))
        t = J.get("aciklama") or t
    for c in D.BURC.get(u, {}).get("metin", []):         # Kaset: burc yazimindan sonra esitlenen plan, bu isin haline geri alinip bakilir
        t = t.replace(c["yeni"], c["eski"])
    if P["metin"] and D.MD.ozet(t) == P["ozet"]["yeni"]:
        for c in P["metin"][::-1]:
            t = t.replace(c["yeni"], c["eski"])
    ESKI[u] = YENI[u] = t
    if not P["metin"]:
        return
    YENI[u] = D.metin_isi(P, t, "yeni") or t
    link = [re.findall(r"https?://\S+", x) for x in (ESKI[u], YENI[u])]
    ok = K.duz(YENI[u]) != K.duz(ESKI[u]) and K.duz(D.metin_isi(P, YENI[u], "eski")) == K.duz(ESKI[u]) and D.metin_isi(P, YENI[u], "yeni") is None and link[0] == link[1]
    for c in P["metin"]:
        ok &= not re.search("[–—'\"]", c["yeni"].replace(c["eski"], "")) and "  " not in c["yeni"]
    for s in ("Instant download. Nothing is shipped.", "because the Etsy app cannot download them.", "No physical item will be sent."):
        ok &= (s in ESKI[u]) == (s in YENI[u])
    ok &= YENI[u].count("•") == ESKI[u].count("•") + sum(c["yeni"].count("•") - c["eski"].count("•") for c in P["metin"]) and not re.search(r"\n{3}", YENI[u])
    kontrol(f"{u}: metin iki yonde birebir, link ve indirme bilgisi degismez, duz kesme ve uzun tire yok", ok)


for u, P in D.PLAN.items():
    metin_oku(u, P)
for u, soz in (("ayposteri", "two separate programs"), ("tutulma", "were compared with NASA"), ("tutulma", "calculation, compared with"), ("venusmars", "checked against three other")):      # Serdar 1 Oca 2027 00:10 TR "Ok"
    kontrol(f"{u}: '{soz}' iddiasi cikti", soz in ESKI[u] and soz not in YENI[u])
kontrol("kaynak adlari ve atiflar durur", "Eclipse Predictions by Fred Espenak, NASA’s GSFC." in YENI["tutulma"] and "neither has reviewed or endorsed this kit." in YENI["tutulma"]
        and all("published by NASA’s Jet Propulsion Laboratory. NASA does not endorse this product." in YENI[u] for u in ("ayposteri", "venusmars")))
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

# ek paketler acikken: 11 yeni ilan (Yukselen planda zaten var), 12 "Written in English." satiri, 2 ilanda 5'er dosya, 3 kapak
KESKI, KYENI = dict(ESKI), dict(YENI)
ekler(*EKLER)
EKLID = {u: P["ilan"] for u, P in D.PLAN.items()}
ING = dict(yukselen="4652672960", onikigece="", dogumtutulma="", aydongu="", yildizgozlem="4652657643", gokpasaportu="4652658475", burcyildiz="", hayalpanosu="4652605210", kaset="4652619466", ikiyildiz="", yildonumu="", yildiztakip="")
kontrol("ek: 34 ilan, 12 ingilizce ilan bilinen numaralarla, numaralar tek", len(EKLID) == 34 and len(set(EKLID.values())) == 34 and set(D.EK["paket"]["ingilizce"]) == set(ING) and all(EKLID[u] == n for u, n in ING.items() if n))
kontrol("ek: temel isin metni ve dosyalari aynen durur", all({k: v for k, v in D.PLAN[u].items() if k in P and k not in ("metin", "kaynak")} == {k: v for k, v in P.items() if k not in ("metin", "kaynak")} and (D.PLAN[u]["metin"] == P["metin"] or u == "yukselen") for u, P in D.TEMEL.items()))
for u in ING:
    metin_oku(u, D.PLAN[u])
SATIR = "\n• Written in English.\n"
kontrol("ek ingilizce: yalniz tek satir eklenir", all(YENI[u].count(SATIR) == 1 and YENI[u].replace(SATIR, "\n") == ESKI[u] and "in English" not in ESKI[u] for u in ING))
for u, P in D.EK["paket"]["dosya_kapak"].items():
    J = json.loads(Path(__file__).with_name(f"dijital_{u}.json").read_text(encoding="utf-8"))
    if "dosya" in P:
        X = P["dosya"]
        kontrol(f"ek {u}: bugunku dosyalar yayindaki plan, 5 yeni dosya, 20 MB alti", [{a: f[a] for a in ("dosya", "bayt", "sha256")} for f in J["dosyalar"]] in (X["eski"], X["yeni"]) and len(X["yeni"]) == len({f["dosya"] for f in X["yeni"] + X["eski"]}) / 2 == 5
                and all(f["bayt"] < 20 * 1000 * 1000 and re.fullmatch("[0-9a-f]{64}", f["sha256"]) and re.fullmatch(r"AstroLoveArt_\w{1,57}\.(pdf|zip)", f["dosya"]) for f in X["yeni"]))
    if "gorsel" in P:
        g = P["gorsel"]["1"]
        kontrol(f"ek {u}: yalniz 1. gorsel, eski kapak yayindaki plan, alt metin ayni", list(P["gorsel"]) == ["1"] and {a: J["gorseller"][0][a] for a in ("sha256", "alt")} in (g["eski"], g["yeni"]) and g["eski"]["alt"] == g["yeni"]["alt"] and g["eski"]["sha256"] != g["yeni"]["sha256"] and type(P["kapak_no"]) is int)
kontrol("ek: dosya 2, kapak 3 ilanda", [u for u, P in D.EK["paket"]["dosya_kapak"].items() if "dosya" in P] == ["saturndefteri", "eklipskasasi"] and [u for u, P in D.EK["paket"]["dosya_kapak"].items() if "gorsel" in P] == ["saturndefteri", "gokmetro", "merkur"])
kontrol("hicbir yeni metinde kontrol / karsilastirma iddiasi yok", not [u for u in YENI if re.search(r"(?i)\b(were compared|compared with|checked (?!out)|tested|verified|two separate)\b", YENI[u])])
x = copy.deepcopy(D.EK["paket"])
D.EK["paket"]["ingilizce"]["dolunay"] = dict(D.EK["paket"]["ingilizce"]["kaset"], ilan=EKLID["dolunay"])


def cakisir():
    try:
        D.kur(EKLER)
        return False
    except SystemExit as e:
        return "cakisiyor" in str(e.code)
    finally:
        D.EK["paket"] = copy.deepcopy(x)


kontrol("ek: ayni ilanin metnini iki yer degistiremez", cakisir())
D.EK["paket"]["ingilizce"]["yukselen"]["ilan"] = "1"
kontrol("ek: ayni urunun ilan numarasi iki yerde farkli olamaz", cakisir())

DEGISEN = {"venusmars": (0, 1, 2, 3, 4), "yukselen": (0, 2, 3), "saturndefteri": (0, 1, 2, 3, 4), "eklipskasasi": (0, 1, 2, 3, 4)}
KAPAKLI = ("saturndefteri", "gokmetro", "merkur")
IC = {(u, t): [(f["dosya"], (f"{u} {t if i in DEGISEN[u] else 'ayni'} {i}" + "x" * i).encode()) for i, f in enumerate(D.PLAN[u]["dosya"][t])] for u in DEGISEN for t in ("eski", "yeni")}
KAP = {(u, t): f"kapak {u} {t}".encode() for u in KAPAKLI for t in ("eski", "yeni")}
for (u, t), L in IC.items():                             # sahte icerik: planin kendisinde degisir, kur() her kosuda buradan kurar
    (D.TEMEL if "dosya" in D.TEMEL[u] else D.EK["paket"]["dosya_kapak"])[u]["dosya"][t] = [dict(dosya=a, bayt=len(b), sha256=hashlib.sha256(b).hexdigest()) for a, b in L]
for (u, t), b in KAP.items():
    D.EK["paket"]["dosya_kapak"][u]["gorsel"]["1"][t]["sha256"] = hashlib.sha256(b).hexdigest()
    D.EK["paket"]["dosya_kapak"][u]["kapak_no"] = int(EKLID[u]) % 1000 * 100 + 1
ALT = {u: D.PLAN[u]["gorsel"]["1"]["eski"]["alt"] for u in KAPAKLI}
LID, AYENI, YENI = EKLID, YENI, KYENI                    # sahte magazada 34 ilanin hepsi var; YENI kapali hal, AYENI ekler acikken
ekler()
KAPALI_DOSYA = ("venusmars", "yukselen")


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
    def __init__(self, kota=5000, kod=None, yan=None, ceviri=(), ilk=True, bayat=0, kapakli=True):
        self.bayat, self.bayat_kalan, self.anlik = bayat, {}, {}
        self.kota, self.bas, self.kod, self.yan, self.ceviri, self.yazim, self.no, self.en_az, self.oku_hata = kota, kota, kod or {}, yan, ceviri, [], 5000, 5, False
        self.dir, self.ilan, self.dosya, self.arsiv, self.ek = Path(tempfile.mkdtemp()), {}, {}, {}, {}
        self.kapak = {LID[u]: KAP[u, "eski"] for u in KAPAKLI}
        for u, lid in LID.items():
            R = [dict(listing_image_id=int(lid) % 1000 * 100 + r, rank=r, alt_text=f"alt {r}", full_width=2000, full_height=2000) for r in range(1, 11)]
            m = YENI if ilk and u == D.ILK else ESKI
            R[0]["alt_text"] = html.escape(ALT.get(u, "alt 1"))
            self.ilan[lid] = dict(listing_id=int(lid), shop_id=1, state="active", title=u, description=html.escape(m[u]), tags=["a"], quantity=999, views=1, updated_timestamp=1, images=R, language="en-US",
                                  price=dict(amount=100, divisor=100, currency_code="USD"))
        for (u, t), b in KAP.items() if kapakli else ():
            y = self.dir / "medya" / u / f"{t}_kapak" / "ilan_kapagi.jpg"
            y.parent.mkdir(parents=True, exist_ok=True)
            y.write_bytes(b)
        for (u, t), L in IC.items():
            for a, b in L if kapakli or u not in D.EK["paket"]["dosya_kapak"] else ():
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
            if self.oku_hata and son == "inventory":
                return Yanit(dict(error="x"), self.kota, 500)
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
        if yol.endswith("/images"):
            assert yol == f"/shops/1/listings/{lid}/images" and lid in self.kapak and set(data) == {"rank", "overwrite", "alt_text"} and data["rank"] == "1" and data["overwrite"] == "true"
            ic, (kod, isle) = files["image"][1].read(), self._kod("KAPAK", lid)
            self.yazim.append(("KAPAK", lid))
            self.no += 1
            if isle:
                self.kapak[lid] = ic
                self.ilan[lid]["images"][0] = dict(self.ilan[lid]["images"][0], listing_image_id=self.no, alt_text=html.escape(data["alt_text"]))
            return self._bitir("KAPAK", lid, kod, dict(listing_image_id=self.no))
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


def hal(S, u, t, ek=False):
    """Ilan t halinde (metin + dosyalar + kapak), baska hicbir sey degismemis, kayit temiz. ek: ek paketler acikken."""
    L, B = S.ilan[LID[u]], Sahte(kapakli=False)
    ok = K.duz(L["description"]) == K.duz({"eski": ESKI, "yeni": AYENI if ek else YENI}[t][u]) and all(L[a] == B.ilan[LID[u]][a] for a in ("title", "state", "tags", "price"))
    ok &= L["images"][1:] == B.ilan[LID[u]]["images"][1:] and (L["images"][0]["alt_text"] == B.ilan[LID[u]]["images"][0]["alt_text"] if ek and u in KAPAKLI else L["images"] == B.ilan[LID[u]]["images"])
    if u in KAPAKLI:
        ok &= S.kapak[LID[u]] == KAP[u, t if ek else "eski"]
    if u in DEGISEN and not ek and u not in KAPALI_DOSYA:
        ok &= [(x["filename"], x["ic"]) for x in S.dosya[LID[u]]] == IC[u, "eski"]
    elif u in DEGISEN or ek and u in KAPAKLI:
        y = S.dir / "durum" / u / "DURUM.json"
        d = json.loads(y.read_text(encoding="utf-8")) if y.is_file() else {}
        ok &= (u not in DEGISEN or [(x["filename"], x["ic"]) for x in sorted(S.dosya[LID[u]], key=lambda x: x["rank"])] == IC[u, t]) and not {"taban", "degisim", "suren"} & set(d) and S.en_az >= 4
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
kontrol(f"yaz yalniz Saturn: {tek} istek, tek yazim, otekiler eski", r == 0 and S.yazim == [("PATCH", LID[D.ILK])] and hal(S, D.ILK, "yeni") and all(hal(S, u, "eski") for u in LID if u != D.ILK))
once = S.kota
r = kos(S)
cok = once - S.kota
kontrol(f"yaz kalan: {cok} istek, 22 ilan yeni, dosyali ilanlar sonda, eklerin ilanlarina dokunulmaz", r == 0 and all(hal(S, u, "yeni" if u in D.PLAN else "eski") for u in LID) and S.yazim[-21:] == [("PATCH", LID["venusmars"])] + [("SIL", LID["venusmars"]), ("DOSYA", LID["venusmars"])] * 5 + [("SIL", LID["yukselen"]), ("DOSYA", LID["yukselen"])] * 5)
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
kontrol("en kotu hesap: metin 53, dosya 190, ikisi 236", [D.istek(D.PLAN["venusmars"], dict(metin=m, dosya=d, kapak=0)) for m, d in ((1, 0), (0, 1), (1, 1))] == [53, 190, 236])
for u in ("venusmars", "yukselen", "dolunay"):          # Etsy yazimdan sonra bir sure eski hali gosterirse: biter ve en kotu hesabi asmaz
    c = Sahte(bayat=3)
    r = kos(c, urun=u)
    ust = D.istek(D.PLAN[u], dict(metin=bool(D.PLAN[u]["metin"]), dosya="dosya" in D.PLAN[u], kapak=False))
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

# ---------------------------------------------------------------- ek paketler
S = Sahte(ilk=False, kapakli=False)
kontrol("ekler kapali: eklerin medyasi olmadan temel is yurur", kos(S, "kuru", "hepsi") == 0 and S.bas - S.kota == 15 and kos(S, urun=D.ILK) == 0 and kos(S) == 0 and all(hal(S, u, "yeni" if u in D.PLAN else "eski") for u in LID))
S = Sahte()
kontrol("ekler kapali: yalniz ekte olan ilan yazilmaz, geri de alinmaz", all(durdu(kos(S, m, u), "kapali bir ek") for m in ("yaz", "geri", "kuru") for u in ("onikigece", "kaset")) and S.kota == S.bas)
S = Sahte(ilk=False)
r = kos(S, "kuru_ek", "hepsi")
T = plan(S)
kontrol(f"kuru_ek: ekler kapaliyken hepsini okur, hicbir sey yazmaz, {S.bas - S.kota} istek", r == 0 and not S.yazim and D.EK["acik"] == [] and all(T[u]["kalan_is"] for u in LID) and T[D.ILK]["kalan_is"] == ["metin", "dosya", "kapak"]
        and T["merkur"]["kalan_is"] == ["metin", "kapak"] and T["yukselen"]["kalan_is"] == ["metin", "dosya"] and T["kaset"]["kalan_is"] == ["metin"] and S.bas - S.kota == 44)
kontrol("kuru_ek sonrasi yaz yine kapali planla calisir", kos(S, urun=D.ILK) == 0 and hal(S, D.ILK, "yeni") and set(D.PLAN) == set(D.TEMEL))
ekler("ingilizce")
S = Sahte(ilk=False, kapakli=False)
kontrol("yalniz ingilizce acik: 34 ilan metni, kapak ve Saturn/Eklips dosyasi yok", kos(S, urun=D.ILK) == 0 and kos(S) == 0 and {x for x, _ in S.yazim} == {"PATCH", "SIL", "DOSYA"} and {i for x, i in S.yazim if x != "PATCH"} == {LID["venusmars"], LID["yukselen"]} and sum(x == "PATCH" for x, _ in S.yazim) == 34)
ekler("dosya_kapak")
S = Sahte(ilk=False)
kontrol("yalniz dosya_kapak acik: 11 yeni ilana dokunulmaz", kos(S, urun=D.ILK) == 0 and kos(S) == 0 and all(hal(S, u, "yeni" if u in D.PLAN else "eski", u in D.PLAN and u != "yukselen") for u in LID))
ekler(*EKLER)
S = Sahte(ilk=False)
r = kos(S, urun=D.ILK)
tek_ek = S.bas - S.kota
kontrol(f"ek acik, Saturn: {tek_ek} istek; metin, kapak, dosyalar tek kosuda", r == 0 and S.yazim == [("PATCH", LID[D.ILK]), ("KAPAK", LID[D.ILK])] + [("SIL", LID[D.ILK]), ("DOSYA", LID[D.ILK])] * 5 and hal(S, D.ILK, "yeni", True) and all(hal(S, u, "eski", True) for u in LID if u != D.ILK))
y = S.dir / "durum" / D.ILK / "DURUM.json"               # pilot kapisinin uc kosulu tek tek: yarim is, yalniz kapak, yalniz dosya
tamam, n = y.read_text(encoding="utf-8"), len(S.yazim)
for ad, degis in (("is yarim", lambda d: d.update(taban={})), ("dosyalar yazilmamis", lambda d: d.pop("dosya_taraf")), ("dosyalar geri alinmis", lambda d: d.update(dosya_taraf="eski")),
                  ("kapak yazilmamis", lambda d: d.pop("sha")), ("kapak geri alinmis", lambda d: d["sha"].update({"1": D.PLAN[D.ILK]["gorsel"]["1"]["eski"]["sha256"]}))):
    d = json.loads(tamam)
    degis(d)
    y.write_text(json.dumps(d), encoding="utf-8")
    kontrol(f"pilot kapisi: Saturn kaydinda {ad} ise kalan yazilmaz", durdu(kos(S), "once yalniz saturndefteri") and len(S.yazim) == n)
y.write_text(tamam, encoding="utf-8")
once, n = S.kota, len(S.yazim)
r = kos(S)
cok_ek = once - S.kota
kontrol(f"ek acik, kalan: {cok_ek} istek, 33 ilan yeni, her ilana tek metin yazimi", r == 0 and all(hal(S, u, "yeni", True) for u in LID) and sorted(i for x, i in S.yazim if x == "PATCH") == sorted(LID.values()) and [i for x, i in S.yazim if x == "KAPAK"] == [LID[u] for u in KAPAKLI])
n = len(S.yazim)
kontrol("ek acik: ikinci yaz ve kuru bos", kos(S) == 0 and kos(S, urun=D.ILK) == 0 and len(S.yazim) == n and kos(S, "kuru", "hepsi") == 0 and not any(plan(S)[u]["kalan_is"] for u in LID))
kontrol("ek acik: geri hepsi eski kapak, dosya ve metin; sonra yeniden yaz", kos(S, "geri", "hepsi") == 0 and all(hal(S, u, "eski", True) for u in LID) and kos(S, urun=D.ILK) == 0 and kos(S) == 0 and all(hal(S, u, "yeni", True) for u in LID))
S.ilan[LID["merkur"]]["images"][0]["listing_image_id"] += 7
kontrol("bizden sonra kapak baska iste degismisse geri almak onu ezmez", durdu(kos(S, "geri", "merkur"), "bilinen kapak") and kos(S, "geri", "gokmetro") == 0 and hal(S, "gokmetro", "eski", True))
M_ = D.EK["paket"]["dosya_kapak"].pop("merkur")          # belgedeki care: o ilanin kapagi plandan cikar, kalan is yurur, baska isin kapagi durur
kontrol("care: Merkur kapagi plandan cikinca geri hepsi yurur, baska isin kapagina dokunulmaz", kos(S, "geri", "hepsi") == 0 and all(hal(S, u, "eski", True) for u in LID if u != "merkur") and S.kapak[LID["merkur"]] == KAP["merkur", "yeni"]
        and K.duz(S.ilan[LID["merkur"]]["description"]) == K.duz(ESKI["merkur"]))
D.EK["paket"]["dosya_kapak"]["merkur"] = M_
a, b = Sahte(), Sahte(bayat=3)
kos(a, "kuru", "merkur")
once = a.kota
kos(a, urun="venusmars")                                 # Saturn'un dosya ve kapagi yazilmadi: DUR
kontrol("ek acik: Saturn'un yalniz metni yeniyse baska ilana yazilmaz", not a.yazim and durdu(kos(a, urun="merkur"), "once yalniz saturndefteri") and not a.yazim and kos(a, urun=D.ILK) == 0 and ("PATCH", LID[D.ILK]) not in a.yazim)
once = a.kota
kontrol("tek kapakli ilan", kos(a, urun="merkur") == 0 and hal(a, "merkur", "yeni", True))
P = D.PLAN["merkur"]
kontrol(f"olagan istek: metin + kapak {once - a.kota}", once - a.kota - 8 <= D.OLAGAN["metin"] + D.OLAGAN["kapak"] and tek_ek - 8 <= sum(D.OLAGAN.values()))
hepsi = dict(metin=1, dosya=1, kapak=1)
kontrol("en kotu hesap, kapakli: metin 53, kapak 76, kapak + dosya 200, hepsi 246", [D.istek(D.PLAN[D.ILK], dict(metin=m, dosya=d, kapak=c)) for m, d, c in ((1, 0, 0), (0, 0, 1), (0, 1, 1), (1, 1, 1))] == [53, 76, 200, 246])
ok = kos(b, "geri", D.ILK) == 0 and kos(b, urun=D.ILK) == 0 and hal(b, D.ILK, "yeni", True)
once = b.kota
ok &= kos(b, "geri", D.ILK) == 0 and hal(b, D.ILK, "eski", True)
ust = D.istek(D.PLAN[D.ILK], hepsi)
kontrol(f"bayat okuma, Saturn hepsi: {once - b.kota} istek, en kotu {ust}", ok and once - b.kota - 8 <= ust)
a, b = Sahte(ilk=False, kota=ust + 18), Sahte(ilk=False, kota=ust + 17)      # 8 on okuma + en kotu + alt sinir 10
kontrol(f"ek acik, Saturn: baslarken {ust + 18} yeter, bir eksigi hic yazmaz", kos(a, urun=D.ILK) == 0 and durdu(kos(b, urun=D.ILK), "hicbir sey yazilmadi") and not b.yazim)


def hazir(**k):
    """Ekler acik, Saturn bitmis magaza."""
    S = Sahte(**k)
    assert kos(S, urun=D.ILK) == 0
    S.yazim.clear()
    return S


def ek_bozuk(ad, soz, degis, urun="kalan"):
    S = hazir()
    degis(S)
    kontrol(f"ek on kontrol, hicbir sey yazilmaz: {ad}", durdu(kos(S, urun=urun), soz) and not S.yazim)


MK, EK_ = LID["merkur"], LID["eklipskasasi"]
ek_bozuk("canlidaki kapak plandaki numarada degil", "bilinen kapak", lambda S: S.ilan[MK]["images"][0].update(listing_image_id=5))
ek_bozuk("kapagin alt metni baska", "alt metni beklenen degil", lambda S: S.ilan[MK]["images"][0].update(alt_text="x"))
ek_bozuk("yeni kapak dosyasi yok", "gorsel dosyasi yok", lambda S: (S.dir / "medya/merkur/yeni_kapak/ilan_kapagi.jpg").unlink())
ek_bozuk("eski kapak dosyasi yok (geri donulemez)", "gorsel dosyasi yok", lambda S: (S.dir / "medya/gokmetro/eski_kapak/ilan_kapagi.jpg").write_bytes(b"x"))
ek_bozuk("Eklips yeni dosyasi eksik", "indirme dosyasi yok", lambda S: (S.dir / "medya/eklipskasasi/yeni" / IC["eklipskasasi", "yeni"][4][0]).unlink())
ek_bozuk("Eklips canli dosyasi baska", "beklenen (eski) degil", lambda S: S.dosya[EK_][0].update(size_bytes=1))
ek_bozuk("12 ilandan birinde ceviri var", "ceviri var", lambda S: setattr(S, "ceviri", (LID["kaset"],)))
ek_bozuk("12 ilandan biri yayinda degil", "yayinda degil", lambda S: S.ilan[LID["onikigece"]].update(state="draft"))
S = Sahte(ilk=False)
S.kod = {"DOSYA": [(0, False)]}
kontrol("Saturn yarim kaldiysa kalan yazilmaz; ek kapatilinca da DUR", kos(S, urun=D.ILK) == "KOPTU" and durdu(kos(S), "once yalniz saturndefteri") and not ekler() and durdu(kos(S, urun=D.ILK), "ek paket kapatilmis") and durdu(kos(S, "kuru", "hepsi"), "ek paket kapatilmis")
        and not ekler(*EKLER) and kos(S, urun=D.ILK) == 0 and hal(S, D.ILK, "yeni", True))
for kod in (400, 0, 500):
    for islendi in (False, True) if kod != 400 else (False,):
        for u in ("merkur", D.ILK):
            for son in ("yaz", "geri"):
                S = Sahte(ilk=False) if u == D.ILK else hazir()
                S.kod = {"KAPAK": [(kod, islendi)] * 9}
                r = kos(S, urun=u)
                S.kod = {}
                kontrol(f"KAPAK {kod} {'islendi' if islendi else 'islenmedi'} {u}: {'tamam' if r == 0 else 'DUR'}, sonra {son} tamamlar", (r == 0 or durdu(r, "beklendigi gibi degismedi")) and kos(S, son, u) == 0 and hal(S, u, "yeni" if son == "yaz" else "eski", True))
for u, ne in (("merkur", "KAPAK"), ("eklipskasasi", "DOSYA"), (D.ILK, "DOSYA")):      # her sey yazildi, yalniz son geri okuma yapilamadi: yeniden kosu yazmadan kaydi kapatir
    S = Sahte(ilk=False) if u == D.ILK else hazir()
    S.yan = lambda S, ne_, lid: (ne_ == ne and sum(x == ne for x, _ in S.yazim) == (1 if ne == "KAPAK" else 5)) and setattr(S, "oku_hata", True)      # noqa: B023
    r, n = kos(S, urun=u), len(S.yazim)
    S.oku_hata, S.yan = False, None
    kontrol(f"{u}: son geri okuma yapilamadi: FAIL, yeniden kosu yeni yazim yapmadan tamamlar", durdu(r, "geri okuma FAIL") and kos(S, urun=u) == 0 and len(S.yazim) == n and hal(S, u, "yeni", True))
for ne in ("SIL", "DOSYA"):
    for kod in (400, 0, 500):
        S = hazir(kod=None)
        S.kod = {ne: [(200, True)] + [(kod, False)] * 9}
        r = kos(S, urun="eklipskasasi")
        S.kod = {}
        kontrol(f"Eklips {ne} {kod}: DUR, sonra geri ve yaz tamamlar", isinstance(r, str) and kos(S, "geri", "eklipskasasi") == 0 and hal(S, "eklipskasasi", "eski", True) and kos(S, urun="eklipskasasi") == 0 and hal(S, "eklipskasasi", "yeni", True))
S = hazir()
kos(S, "kuru", "kalan")
gerek_ek = sum(plan(S)[u]["olagan_istek"] for u in D.GRUP["kalan"]) + max(plan(S)[u]["en_cok_istek"] - plan(S)[u]["olagan_istek"] for u in D.GRUP["kalan"]) + E.KOTA_SINIRI
on = 2 + 7 * sum(D.tam(D.PLAN[u]) for u in D.GRUP["kalan"])
a, b = hazir(), hazir()
a.kota, b.kota = gerek_ek + on, gerek_ek + on - 1
kontrol(f"ek acik kota siniri: on okuma {on}, sonra {gerek_ek}", kos(a) == 0 and all(hal(a, u, "yeni", True) for u in LID) and durdu(kos(b), "hicbir sey yazilmadi") and not b.yazim)
print(f"ISTEK, ekler acik: kuru hepsi 44 | Saturn olagan {tek_ek} (baslarken en az {ust + 18}) | kalan olagan {cok_ek}, baslarken en az {gerek_ek + on}")
api = D.Istemci(Token())
ekler()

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
ekler(*EKLER)
G1, GV = f"/shops/1/listings/{MK}/images", {"rank": "1", "overwrite": "true", "alt_text": "a"}
kontrol("istemci, ekler acik: kapak yalniz izinli tek istekle, yalniz plandaki ilanda ve yalniz 1. sirada", all((
    yasak(lambda: api.post_file(G1, {}, data=GV)), yasak(lambda: api.post_file(G1, {}, data=dict(GV, rank="2")), izin=("POST", G1, dict(GV, rank="2"))),
    yasak(lambda: api.post_file(G1, {}, data={"rank": "1"}), izin=("POST", G1, {"rank": "1"})), yasak(lambda: api.delete(G1 + "/5"), izin=("DELETE", G1 + "/5", None)),
    yasak(lambda: api.post_file(P1 + "/images", {}, data=GV), izin=("POST", P1 + "/images", GV)), not yasak(lambda: api.post_file(G1, {"image": ("a.jpg", io.BytesIO(b"a"), "image/jpeg")}, data=GV), izin=("POST", G1, GV)))) and S.yazim == [("KAPAK", MK)])
# ---------------------------------------------------------------- burc (ayri plan; oteki isin bittigi magazadan baslar)
KAYNAK, BU = {u: dict(x) for u, x in (("eski", {}), ("yeni", {}))}, {"kutlama": "4652650256", "kedi": "4647289776", "kopek": "4647293482", "gerisayim": "4647827556", "kaset": "4652619466"}
kontrol("burc plan: yalniz 5 ilan; metin 4, dosya 2, kapak yok; dosyalilar sonda", {u: P["ilan"] for u, P in D.BURC.items()} == BU and D.GRUP["burc"] == ["kutlama", "kedi", "kopek", "gerisayim", "kaset"] and all(set(P) <= {"ilan", "kaynak", "metin", "ozet", "dosya"} for P in D.BURC.values())
        and [u for u, P in D.BURC.items() if P["metin"]] == ["kutlama", "kedi", "kopek", "kaset"] and EKLID["kaset"] == BU["kaset"] and EKLID["gerisayim"] == BU["gerisayim"])
for u, P in D.BURC.items():
    J = [json.loads(Path(__file__).with_name(ad).read_text(encoding="utf-8")) for ad in P["kaynak"]]
    t = AYENI[u] if u in EKLID else J[-1].get("aciklama_yayin") or J[-1]["aciklama"]      # Kaset, Geri Sayim: 34 ilanin isinden SONRAKI metin; Kedi, Kopek: yayindaki aciklama
    if P["metin"] and D.MD.ozet(t) == P["ozet"]["yeni"]:
        t = t.replace(P["metin"][0]["yeni"], P["metin"][0]["eski"])
    KAYNAK["eski"][u] = KAYNAK["yeni"][u] = t
    if P["metin"]:
        c, y = P["metin"][0], D.metin_isi(P, t, "yeni")
        KAYNAK["yeni"][u] = y
        kontrol(f"burc {u}: tek cumle, iki yonde birebir", len(P["metin"]) == 1 and y == t.replace(c["eski"], c["yeni"]) != t and K.duz(D.metin_isi(P, y, "eski")) == K.duz(t) and not re.search("[–—'\"]", c["yeni"]) and "shift by a day" not in y and len(c["yeni"]) - len(c["eski"]) < 40)
for u, degisen in (("kaset", [0, 1, 2, 3, 4]), ("gerisayim", [0])):
    X = D.BURC[u]["dosya"]
    J = {}
    for ad in (f"dijital_{u}.json", f"dijital_{u}_yeni.json"):
        J.update(json.loads(Path(__file__).with_name(ad).read_text(encoding="utf-8")) if Path(__file__).with_name(ad).is_file() else {})
    kontrol(f"burc {u}: eski dosyalar yayindaki plan, ad ve sira ayni, yalniz beklenenler degisir, 20 MB alti", [{a: f[a] for a in ("dosya", "bayt", "sha256")} for f in J["dosyalar"]] in (X["eski"], X["yeni"]) and [f["dosya"] for f in X["eski"]] == [f["dosya"] for f in X["yeni"]]
            and [i for i, (a, b) in enumerate(zip(X["eski"], X["yeni"])) if a != b] == degisen and len(X["yeni"]) == 5 and all(f["bayt"] < 20 * 1000 * 1000 and re.fullmatch("[0-9a-f]{64}", f["sha256"]) for f in X["yeni"]))
    DEGISEN[u] = tuple(degisen)
    for t in ("eski", "yeni"):
        IC[u, t] = [(f["dosya"], (f"{u} {t if i in degisen else 'ayni'} {i}" + "x" * i).encode()) for i, f in enumerate(X[t])]
        X[t] = [dict(dosya=a, bayt=len(b), sha256=hashlib.sha256(b).hexdigest()) for a, b in IC[u, t]]
ekler(*EKLER)
LID = {**EKLID, **BU}
ESKI.update({u: KAYNAK["eski"][u] for u in BU if u not in EKLID})
YENI.update({u: KAYNAK["eski"][u] for u in BU if u not in EKLID})
BITMIS = Sahte(ilk=False)
assert kos(BITMIS, urun=D.ILK) == 0 and kos(BITMIS) == 0


def sonra(kota=5000, kod=None, **k):
    """34 ilanin isi bitmis magaza (gercek aracla yazilmis)."""
    S = Sahte(kota=kota, kod=kod, **k)
    for a in ("ilan", "dosya", "arsiv", "kapak", "ek", "no"):
        setattr(S, a, copy.deepcopy(getattr(BITMIS, a)))
    shutil.copytree(BITMIS.dir / "durum", S.dir / "durum")
    return S


def bhal(S, t, urunler=tuple(BU)):
    """Burc ilanlari t halinde; magazadaki baska hicbir sey (fiyat, baslik, gorsel, oteki ilanlar) degismemis, kayit temiz."""
    ok = S.kapak == BITMIS.kapak and all(S.dosya[i] == x for i, x in BITMIS.dosya.items() if i not in (LID["kaset"], LID["gerisayim"])) and S.en_az >= 4
    for u, lid in LID.items():
        L, B = S.ilan[lid], BITMIS.ilan[lid]
        ok &= {k: v for k, v in L.items() if k != "description"} == {k: v for k, v in B.items() if k != "description"}
        ok &= K.duz(L["description"]) == K.duz(KAYNAK[t if u in urunler else "eski"][u] if u in BU else B["description"])
    for u in ("kaset", "gerisayim"):
        y = S.dir / "durum" / u / "DURUM.json"
        ok &= [(x["filename"], x["ic"]) for x in sorted(S.dosya[LID[u]], key=lambda x: x["rank"])] == IC[u, t if u in urunler else "eski"] and not {"taban", "degisim", "suren"} & set(json.loads(y.read_text(encoding="utf-8")) if y.is_file() else {})
    return ok


S = sonra()
r = kos(S, "kuru", "burc")
kuru_b = S.bas - S.kota
kontrol(f"burc kuru: yazim yok, 5 ilanda is var, {kuru_b} istek", r == 0 and not S.yazim and {u: x["kalan_is"] for u, x in plan(S).items() if u in BU} == dict(kutlama=["metin"], kedi=["metin"], kopek=["metin"], gerisayim=["dosya"], kaset=["metin", "dosya"]) and set(D.PLAN) == set(BU))
once = S.kota
r = kos(S, urun="burc")
yaz_b = once - S.kota
SD = [("SIL", "DOSYA")] * 5
kontrol(f"burc yaz: {yaz_b} istek; yalniz planlanan yazimlar, sirayla", r == 0 and bhal(S, "yeni") and S.yazim == [("PATCH", LID[u]) for u in ("kutlama", "kedi", "kopek")] + [(n, LID["gerisayim"]) for x in SD for n in x] + [("PATCH", LID["kaset"])] + [(n, LID["kaset"]) for x in SD for n in x])
n = len(S.yazim)
kontrol("burc: ikinci yaz hicbir sey yazmaz, kuru bos", kos(S, urun="burc") == 0 and len(S.yazim) == n and kos(S, "kuru", "burc") == 0 and not any(plan(S)[u]["kalan_is"] for u in BU))
kontrol("burc yazildiktan sonra 34'un aracinda Kaset DUR verir, hicbir sey yazilmaz", durdu(kos(S, "geri", "hepsi"), "farkli") and durdu(kos(S), "farkli") and len(S.yazim) == n)
kontrol("burc geri: 34'un biraktigi hale doner, sonra 34 de geri alinabilir", kos(S, "geri", "burc") == 0 and bhal(S, "eski") and kos(S, "geri", "hepsi") == 0)
kontrol("burc: yanlis onay sozu, kuru_ek", durdu(kos(sonra(), urun="burc", confirm="x"), "--confirm ANLASILIR_METIN_YAZ") and durdu(kos(sonra(), "geri", "burc", confirm="ANLASILIR_METIN_YAZ"), "--confirm ANLASILIR_METIN_GERI") and durdu(kos(sonra(), "kuru_ek", "burc"), "ayri plan"))
S = Sahte(ilk=False)
ok = all(durdu(kos(S, m, "burc"), "once 34 ilanin isi biter") for m in ("kuru", "yaz")) and not S.yazim
S = Sahte(ilk=False)                                     # bugunku magaza: yalniz Saturn yazilmis
ok &= kos(S, urun=D.ILK) == 0 and not S.yazim.clear() and all(isinstance(kos(S, m, "burc"), str) for m in ("kuru", "yaz", "geri")) and not S.yazim
S = sonra()                                              # 34'un son ilani (Yukselen dosyalari) bitmemis
(S.dir / "durum/yukselen/DURUM.json").unlink()
kontrol("burc: 34 ilanin isi bitmeden hicbir sey yazilmaz", ok and durdu(kos(S, urun="burc"), "['yukselen']") and not S.yazim)
S = sonra()
S.ilan[LID["dolunay"]]["description"] = html.escape(ESKI["dolunay"])
kontrol("burc: 34'ten birinin metni eskiyse DUR", durdu(kos(S, urun="burc"), "['dolunay']") and not S.yazim)
for ad, soz, degis, k in (("taslak", "yayinda degil", lambda S: S.ilan[LID["kopek"]].update(state="draft"), {}), ("metin elle degismis", "farkli", lambda S: S.ilan[LID["kedi"]].update(description="x"), {}), ("ceviri var", "ceviri var", lambda S: None, dict(ceviri=(LID["kedi"],))),
                          ("canli dosya baska", "beklenen (eski) degil", lambda S: S.dosya[LID["gerisayim"]][3].update(size_bytes=1), {}), ("Drive'da yeni dosya yok", "indirme dosyasi yok", lambda S: (S.dir / "medya/kaset/yeni" / IC["kaset", "yeni"][4][0]).unlink(), {})):
    S = sonra(**k)
    degis(S)
    kontrol(f"burc on kontrol, hicbir sey yazilmaz: {ad}", durdu(kos(S, urun="burc"), soz) and not S.yazim)
S = sonra()
kos(S, "kuru", "burc")
T = {u: plan(S)[u] for u in BU}
gerek_b = sum(x["olagan_istek"] for x in T.values()) + max(x["en_cok_istek"] - x["olagan_istek"] for x in T.values()) + E.KOTA_SINIRI + kuru_b
a, b = sonra(kota=gerek_b), sonra(kota=gerek_b - 1)
kontrol(f"burc kota siniri: baslarken {gerek_b} yeter, bir eksigi hic yazmaz", kos(a, urun="burc") == 0 and bhal(a, "yeni") and durdu(kos(b, urun="burc"), "hicbir sey yazilmadi") and not b.yazim)
S = sonra(bayat=3)
r = kos(S, urun="burc")
kontrol(f"burc, bayat okuma: tamam, {S.bas - S.kota} istek", r == 0 and bhal(S, "yeni"))
for ne in ("PATCH", "SIL", "DOSYA"):
    for kod in (400, 0, 500):
        for son in ("yaz", "geri"):
            S = sonra(kod={ne: [(200, True)] * (3 if ne == "PATCH" else 6) + [(kod, False)] * 9})      # Kaset'in metni ya da 2. dosyasi
            r, S.kod = kos(S, urun="burc"), {}
            r2 = kos(S, son, "burc")
            if son == "geri" and durdu(r2, "ikinci kez"):    # bilinen sinir: once yaz tamamlanir, sonra geri
                r2 = kos(S, urun="burc") or kos(S, "geri", "burc")
            kontrol(f"burc Kaset {ne} {kod}: DUR, sonra {son} tamamlar", isinstance(r, str) and r2 == 0 and bhal(S, "yeni" if son == "yaz" else "eski"))
for ne in ("SIL", "DOSYA"):
    for kod in (400, 0, 500):
        for n_ in (0, 1, 4):                             # Geri Sayim: 1., 2. ya da 5. dosyada ariza (2-5 eski ve yeni listede ayni dosya)
            S = sonra(kod={ne: [(200, True)] * n_ + [(kod, False)] * 9})
            r, S.kod = kos(S, urun="burc"), {}
            kontrol(f"burc Geri Sayim {n_ + 1}. dosya {ne} {kod}: DUR, sonra yaz tamamlar, geri doner", isinstance(r, str) and kos(S, urun="burc") == 0 and bhal(S, "yeni") and kos(S, "geri", "burc") == 0 and bhal(S, "eski"))
D.kur_burc()
izinli = f"/shops/1/listings/{LID['dolunay']}"
kontrol("burc: istemci 5 ilan disinda hicbir ilana, 5 ilanda da gorsele yazamaz", yasak(lambda: api.patch(izinli, {"description": "x"}), izin=(izinli, {"description": "x"})) and yasak(lambda: api.post_file(f"/shops/1/listings/{LID['kedi']}/images", {}, data=GV), izin=("POST", f"/shops/1/listings/{LID['kedi']}/images", GV))
        and yasak(lambda: api.patch(f"/shops/1/listings/{LID['kedi']}", {"title": "x"}), izin=(f"/shops/1/listings/{LID['kedi']}", {"title": "x"})))
print(f"ISTEK, burc: kuru {kuru_b} | yaz olagan {yaz_b}, baslarken en az {gerek_b}")
if HATA:
    raise SystemExit(f"FAIL {len(HATA)}: {HATA}")
print("HEPSI PASS")
