#!/usr/bin/env python3
"""kategori_yaz testi: ag KAPALI, gercek istemci (etsy_common), sahte requests. Kategori degisince Etsy'nin ozelliklere ne yaptigi OLCULMEDI: sahte magaza uc ihtimali de oynar (gecersizi sil, hepsini sil, hic silme)."""
import copy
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
import kategori_yaz as M  # noqa: E402

E, HATA = M.E, []
E.mask = lambda v: None
E.time.sleep = lambda n: None
E.log = lambda m: None
os.environ.update(ETSY_API_KEY="k", ETSY_SHARED_SECRET="s", ETSY_SHOP_ID="1", TOKEN_FILE="yok")
TUM = M.PLAN["ilanlar"]
U, CUM, KALAN = [u for u, p in TUM.items() if "yeni" in p], [u for u, p in TUM.items() if "cumle" in p], [u for u, p in TUM.items() if p["grup"] == "kalan"]
I = {u: p["ilan"] for u, p in TUM.items()}
YIL, SAAT = "2020_2027", M.time.time
ODUL = "Designed by AstroLoveArt with the help of AI tools."
RENK, KONU, OCC = "200", "300", "400"
DEG = {RENK: {1: "Blue", 2: "Gold (metal)"}, KONU: {5: "Stars & celestial", 6: "Zodiac"}, OCC: {17: "Birthday"}}
AD = {RENK: "Primary color", KONU: "Art subject", OCC: "Occasion"}


def kontrol(ad, kosul):
    print(("PASS " if kosul else "FAIL ") + ad)
    if not kosul:
        HATA.append(ad)


class Yanit:
    def __init__(self, j, kota, kod=200):
        self._j, self.status_code, self.text = copy.deepcopy(j), kod, "hata" if kod != 200 else ""
        self.headers = {"x-remaining-today": str(kota)}

    def json(self):
        return self._j


class Sahte:
    def __init__(self, kota=5000, silme="gecersiz"):
        self.kota, self.silme, self.istek, self.yazim, self.kod, self.etkisiz, self.islenen_502, self.bozuk, self.raf_ek, self.gec = kota, silme, 0, [], {}, set(), set(), None, {}, None
        self.L = {p["ilan"]: dict(listing_id=int(p["ilan"]), state="active", listing_type="download", when_made="2008_2009" if p.get("yapim") else "made_to_order", taxonomy_id=2078, title=f"Couple&#39;s {p['soz'].title()} Printable",
                                  description="Couple&#39;s text\n" + (p["cumle"][0] + "\n" if "cumle" in p else "") + "\n" + ODUL, tags=["a"], views=1,
                                  price=dict(amount=499), quantity=999, images=[dict(listing_image_id=1, rank=1, alt_text="a")], updated_timestamp=1, last_modified_timestamp=1) for p in TUM.values()}
        self.P = {i: {RENK: [1], KONU: [5, 6], OCC: [17]} for i in self.L}
        self.D = {p["ilan"]: dict(count=1, results=[dict(listing_file_id=9, filename="a.pdf")]) if p.get("yapim") else dict(count=0, results=[]) for p in TUM.values()}

    def raf(self, no):
        return [x for x in ((RENK, OCC, KONU) if int(no) == 2078 else (RENK, OCC))] + list(self.raf_ek.get(int(no), []))

    def agac(self):
        kok = {}
        for no, yol in {**M.PLAN["raflar"], "2078": "Art & Collectibles > Prints > Digital Prints", "900": "Books > Zines", "901": "Weddings > Ring Bearer Pillows"}.items():
            d, p = kok, yol.split(" > ")
            for i, a in enumerate(p):
                d = d.setdefault(a, [None, {}])
                if i == len(p) - 1:
                    d[0] = int(no)
                d = d[1]
        say = [5000]

        def dok(d):
            out = []
            for a, (no, alt) in d.items():
                say[0] += 1
                out.append(dict(id=no or say[0], name=a.replace("&", "&amp;"), children=dok(alt)))
            return out
        return dok(kok)

    def request(self, method, url, params=None, data=None, json=None, headers=None, timeout=None):
        self.istek += 1
        self.kota -= 1
        for x in self.L.values():
            x["views"] += 1
        y = re.search(r"/application(/.*)$", url)[1]
        ok = lambda j: Yanit(j, self.kota)                          # noqa: E731
        if y == "/seller-taxonomy/nodes":
            return ok(dict(results=self.agac()))
        if (m := re.fullmatch(r"/seller-taxonomy/nodes/(\d+)/properties", y)):
            return ok(dict(results=[dict(property_id=int(k), name=AD.get(k, "Yeni alan"), is_required=k == "999", is_multivalued=k == KONU, possible_values=[dict(value_id=a, name=b) for a, b in DEG.get(k, {}).items()]) for k in self.raf(m[1])]))
        if y == "/listings/batch":
            return ok(dict(results=[self.L[i] for i in params["listing_ids"].split(",")]))
        m = re.search(r"/listings/(\d+)(/.*)?$", y)
        i, alt = m[1], m[2] or ""
        if method == "GET":
            if alt == "/properties":
                if self.gec and i in self.yazim_ilan() and len(self.yazim_ilan()) >= 2:
                    self.P[self.gec].pop(RENK, None)
                return ok(dict(results=[dict(property_id=int(k), property_name=AD.get(k, k), value_ids=v, values=[DEG[k][a].replace("&", "&amp;") for a in v], scale_id=None) for k, v in self.P[i].items()]))
            return ok({"": self.L[i], "/files": self.D[i]}.get(alt, dict(results=[])))
        assert json is None and not params, (method, url)
        self.yazim.append((method, i, alt, dict(data)))
        kod = self.kod.get((method, i))
        if kod == "kopma":
            raise E.requests.ConnectionError("koptu")
        if kod:
            return Yanit({}, self.kota, kod)
        if i not in self.etkisiz:
            if method == "PATCH":
                assert set(data) <= {"taxonomy_id", "when_made", "description"} and data and alt == "", data
                self.L[i].update(data, description=data.get("description", self.L[i]["description"]).replace("&#39;", "'").replace("'", "&#39;"))
                self.L[i]["last_modified_timestamp"] = int(SAAT())
                gecerli = set(self.raf(data.get("taxonomy_id", 2078)))
                if self.silme != "yok" and "taxonomy_id" in data:
                    self.P[i] = {k: v for k, v in self.P[i].items() if self.silme == "gecersiz" and k in gecerli}
            else:
                assert method == "PUT" and "(" not in data["values"], data
                self.P[i][alt.rsplit("/", 1)[1]] = [int(x) for x in data["value_ids"].split(",")]
        if self.bozuk:
            self.bozuk(self, i)
        return Yanit({}, self.kota, 502) if i in self.islenen_502 else ok({})

    def yazim_ilan(self):
        return [x[1] for x in self.yazim if x[0] == "PATCH"]


class Depo:
    api_key_header, access_token = "k:s", "t"

    def __init__(self, *a):
        pass

    def needs_refresh(self, margin=300):
        return False


E.TokenStore = Depo
E.kota_esigi = lambda *a, **k: (10, 10)
E.yazim_onay_kapisi = lambda *a, **k: None                       # calisma ani kilidi kendi testinde (test_yayin_kilidi)


def kos(s, mod="yaz", urun="hepsi", grup="ilk", confirm=None, eski=None, arada=None, oku=True):
    """Is akisi gibi: oku (yedek), sonra yaz. -> (cikis, RAPOR ya da PLAN, YEDEK, AGAC)"""
    E.requests.request = s.request
    with tempfile.TemporaryDirectory() as t:
        al = lambda ad: json.loads(Path(t, ad).read_text()) if Path(t, ad).is_file() else {}          # noqa: E731
        ek = []
        if eski:
            Path(t, "ESKI.json").write_text(json.dumps(eski))
            ek = ["--eski-yedek", str(Path(t, "ESKI.json"))]
        try:
            k = M.main(["--mod", "oku", "--yon", "geri" if mod == "geri" else "yaz", "--grup", grup, "--urun", urun, "--out", t]) if oku else 0
            if arada:
                arada(s)
            if mod != "oku":
                k = M.main(["--mod", mod, "--grup", grup, "--urun", urun, "--out", t, "--confirm", M.CONFIRM[mod] if confirm is None else confirm, *ek])
        except (SystemExit, FileNotFoundError) as x:
            k = f"{type(x).__name__} {x}"
        return k, al("PLAN.json" if mod == "oku" else "RAPOR.json"), al("YEDEK.json"), al("AGAC.json")


def sayim(r):
    n = [x["sonuc"] for x in r.values()]
    return {k: n.count(k) for k in set(n)}


N = len(U) + len(CUM)
# ---- plan
kontrol("plan: 10 kategori + 3 cumle + 38 yapim yili, numaralar tek, hedef raflar listede, eski 2078", (len(U), len(CUM), len(KALAN)) == (10, 3, 38) and len(set(I.values())) == 51 and all(str(TUM[u]["yeni"]) in M.PLAN["raflar"] for u in U) and M.PLAN["eski"] == 2078
        and list(TUM)[0] == U[0] and all(TUM[u].get("yapim") for u in U + KALAN) and not any(TUM[u].get("yapim") for u in CUM) and M.PLAN["yapim"]["yeni"] == YIL)
for u, p in TUM.items():
    if u in KALAN:
        continue
    J = {}
    for ad in (f"dijital_{u}.json", f"dijital_{u}_yeni.json"):
        y = Path(__file__).with_name(ad)
        J.update(json.loads(y.read_text(encoding="utf-8")) if y.is_file() else {})
    kontrol(f"{u}: urun planiyla ayni is, baslikta aranan soz", ("sorular" in J) == (u in CUM) and bool(J["dosyalar"]) == (u in U) and p["soz"] in J["baslik"].lower() and (u in CUM or J["kategori"] in (2078, p["yeni"])))

# ---- salt okuma
s = Sahte()
k, r, y, a = kos(s, "oku")
kontrol("oku: yazim yok, istek 1 + raf + 7N", k == 0 and not s.yazim and s.istek == 1 + 1 + len(M.PLAN["raflar"]) + 7 * N)
kontrol("oku: silinecek ve kalacak onceden gorunur", all(r[u]["silinecek"] == {"Art subject": ["Stars & celestial", "Zodiac"]} and set(r[u]["kalacak"]) == {"Primary color", "Occasion"} and set(r[u]["alanlar"]) == {"taxonomy_id", "when_made"} for u in U) and all(r[u]["alanlar"] == {"description": "tek cumle"} for u in CUM))
kontrol("oku: Books ve Weddings dallari yazilir, Ring Bearer yazilmaz", [x[1] for x in a] == ["Books", "Books > Zines", "Weddings"])
M.PLAN["raflar"]["354"], saf = "Yanlis > Ad", M.PLAN["raflar"]["354"]
s = Sahte()
s.agac = lambda: [dict(id=354, name="Baska", children=[])]
k, *_ = kos(s, "oku")
kontrol("oku: kategori adi plandaki degilse DUR", "kategori adi" in str(k))
M.PLAN["raflar"]["354"] = saf
s = Sahte()
s.raf_ek = {1350: ["999"]}
k, *_ = kos(s)
kontrol("yeni rafta zorunlu eksik ozellik: DUR, yazim yok", "zorunlu" in str(k) and not s.yazim)

# ---- yaz
for silme, geri in {"gecersiz": 0, "hepsi": 2, "yok": 0}.items():
    s = Sahte(silme=silme)
    s.P[I[U[0]]][RENK] = [2]
    once = copy.deepcopy(s.L)
    k, r, y, _ = kos(s)
    kontrol(f"yaz ({silme}): hepsi PASS, yalniz kategori degisir", k == 0 and sayim(r) == {"PASS": N} and all({a for a in s.L[i] if s.L[i][a] != once[i][a]} <= ({"taxonomy_id", "when_made", "views", "last_modified_timestamp"} if i in map(I.get, U) else {"description", "views", "last_modified_timestamp"}) for i in s.L) and all((s.L[I[u]]["taxonomy_id"], s.L[I[u]]["when_made"]) == (TUM[u]["yeni"], YIL) for u in U)
            and all(s.L[I[u]]["description"] == once[I[u]]["description"].replace(TUM[u]["cumle"][0], "\n".join(TUM[u]["cumle"])) for u in CUM) and all(s.L[I[u]] == dict(once[I[u]], views=s.L[I[u]]["views"]) for u in KALAN))
    kontrol(f"yaz ({silme}): gecerli ozellikler eski degerinde, PUT {geri}/ilan", all(s.P[i][RENK] and s.P[i][OCC] == [17] for i in s.P) and s.P[I[U[0]]][RENK] == [2] and sum(x[0] == "PUT" for x in s.yazim) == geri * len(U))
    y1 = copy.deepcopy(y)
    n = len(s.yazim)
    k, r, *_ = kos(s)
    kontrol(f"yaz ({silme}): ikinci kosu yazmaz", k == 0 and len(s.yazim) == n and sayim(r) == {"ZATEN_TAMAM": N})
    k, r, *_ = kos(s, "geri", eski=y1)
    kontrol(f"geri ({silme}): kategori ve butun ozellikler ilk haline doner", k == 0 and sayim(r) == {"PASS": N} and all(L["taxonomy_id"] == 2078 and {k: v for k, v in L.items() if k not in ("views", "when_made", "last_modified_timestamp")} == {k: v for k, v in once[i].items() if k not in ("views", "when_made", "last_modified_timestamp")} for i, L in s.L.items()) and s.L[I[U[0]]]["when_made"] == YIL and all(s.P[i][KONU] == [5, 6] and s.P[i][OCC] == [17] for i in s.P) and s.P[I[U[0]]][RENK] == [2])
s = Sahte()
k, r, *_ = kos(s, urun=U[2])
kontrol("tek urun: yalniz o ilan", k == 0 and s.yazim_ilan() == [I[U[2]]] and set(r) == {U[2]})

# ---- kapilar
for ad, a in {"confirm yanlis": dict(confirm="EVET"), "geri sozuyle yaz": dict(confirm="KATEGORI_GERI"), "yedeksiz": dict(oku=False), "geri eski yedeksiz": dict(mod="geri")}.items():
    s = Sahte()
    k, *_ = kos(s, **a)
    kontrol(f"{ad}: DUR, yazim yok", k not in (0, 1) and not s.yazim)
s = Sahte(kota=520)
k, *_ = kos(s)
kontrol("kota yetmezse hic baslamaz", "kalan kota" in str(k) and not s.yazim)
B = I[U[0]]
for ad, f in {"taslak": lambda s: s.L[B].update(state="draft"), "baslik baska urun": lambda s: s.L[B].update(title="Leo Print"), "kategori baska": lambda s: s.L[B].update(taxonomy_id=1027), "siparise ozel": lambda s: s.L[B].update(when_made="made_to_order"),
              "fiziksel": lambda s: s.L[B].update(listing_type="physical"), "dosyasiz": lambda s: s.D[B].update(results=[])}.items():
    s = Sahte()
    f(s)
    k, *_ = kos(s)
    kontrol(f"{ad}: okumada DUR, yazim yok", str(k).startswith("SystemExit") and not s.yazim)
    s = Sahte()
    k, r, *_ = kos(s, arada=f)
    kontrol(f"{ad} (yedekten sonra): ilk ilanda durur, yazim yok", k == 1 and not s.yazim and r[U[0]]["sonuc"] == "DURDU")
for alan in ("description", "price", "tags", "images"):
    s = Sahte()
    k, r, *_ = kos(s, arada=lambda s: s.L[B].update({alan: "baska"}))
    kontrol(f"yedekten sonra {alan} degismis: yazilmaz", k == 1 and not s.yazim)

# ---- yazim sirasinda
for ad, f in {"aciklama": lambda s, i: s.L[i].update(description="x"), "fiyat": lambda s, i: s.L[i].update(price=1), "durum": lambda s, i: s.L[i].update(state="inactive"), "dosya": lambda s, i: s.D[i].update(results=[1]), "beklenmeyen ozellik": lambda s, i: s.P[i].update({KONU: [6]})}.items():
    s = Sahte()
    s.bozuk = f
    k, r, *_ = kos(s)
    kontrol(f"yazimda {ad} bozulursa FAIL, ilk ilandan sonra durur", k == 1 and s.yazim_ilan() == [B] and r[U[0]]["sonuc"] == "FAIL" and sayim(r)["YAZILMADI"] == N - 1)
s = Sahte()
s.etkisiz = {B}
k, r, *_ = kos(s)
kontrol("Etsy 200 der ama yazmazsa FAIL", k == 1 and r[U[0]]["sonuc"] == "FAIL")
s = Sahte()
s.kod = {("PATCH", B): 400}
k, r, *_ = kos(s)
kontrol("kategori reddedilirse FAIL, durur, tek deneme", k == 1 and r[U[0]]["sonuc"] == "FAIL" and len(s.yazim) == 1)
s = Sahte()
s.islenen_502 = {B}
k, r, *_ = kos(s)
kontrol("502 ama islenmis: geri okuma dogru, surer", k == 0 and sayim(r) == {"PASS": N})
s = Sahte(silme="hepsi")
s.kod = {("PUT", B): 400}
k, r, y, _ = kos(s)
kontrol("ozellik geri konamazsa FAIL, durur", k == 1 and r[U[0]]["sonuc"] == "FAIL" and s.yazim_ilan() == [B])
s.kod = {}
k, r, *_ = kos(s, eski=y)
kontrol("yarim kalan: eski yedekle tamamlanir", k == 0 and sayim(r) == {"PASS": N} and s.P[B] == {RENK: [1], OCC: [17]})
s = Sahte()
s.gec = B
k, r, *_ = kos(s)
kontrol("gec silinen ozellik son bakista yakalanir", k == 1 and r[U[0]].get("son_bakis") == "FARKLI")

s = Sahte(silme="hepsi")
s.bozuk = lambda s, i: s.P[i].update({"777": [1]})
DEG["777"] = {1: "Oto"}
k, r, *_ = kos(s)
kontrol("Etsy kendiliginden ozellik eklerse: FAIL, durur, ama ilan yarim kalmaz (eski ozellikler geri konmus)", k == 1 and r[U[0]]["sonuc"] == "FAIL" and s.yazim_ilan() == [B] and s.P[B][RENK] == [1] and s.P[B][OCC] == [17])
for ad, urun in {"ilk ilan": "hepsi", "tek ilan": U[0]}.items():
    s, uyku = Sahte(), []
    def uyu(n, s=s, uyku=uyku):
        uyku.append(n)
        if n >= 45 and s.yazim:
            s.P[B].pop(RENK, None)
    M.time.sleep = uyu
    k, r, *_ = kos(s, urun=urun)
    M.time.sleep = lambda n: None
    kontrol(f"{ad}: ozellik dakikalar sonra silinirse FAIL, oburune gecilmez", k == 1 and s.yazim_ilan() == [B] and r[U[0]]["son_bakis"] == "FARKLI")
s = Sahte()
k, _, y1, _ = kos(s)
k, _, y2, _ = kos(s)
n = len(s.yazim)
k, *_ = kos(s, "geri", eski=y2)
kontrol("geri: yazimdan sonra alinmis yedek kabul edilmez", "ONCEKI hal degil" in str(k) and len(s.yazim) == n)
k, r, *_ = kos(s, "geri", eski=y1)
kontrol("geri: dogru yedekle butun ozellikler doner", k == 0 and all(v == {RENK: [1], KONU: [5, 6], OCC: [17]} for v in s.P.values()))

# ---- cumle
C0 = I[CUM[0]]
for ad, f in {"aranan satir yok": lambda s: s.L[C0].update(description=ODUL), "aranan satir iki kez": lambda s: s.L[C0].update(description=s.L[C0]["description"] * 2), "cumle baska yerde": lambda s: s.L[C0].update(description=TUM[CUM[0]]["cumle"][1] + "\n" + s.L[C0]["description"]),
              "satirin devami var": lambda s: s.L[C0].update(description=s.L[C0]["description"].replace(TUM[CUM[0]]["cumle"][0], TUM[CUM[0]]["cumle"][0] + " More text.")), "cift kodlanmis isaret": lambda s: s.L[C0].update(description=s.L[C0]["description"] + " &amp;amp;"),
              "anlik ilan": lambda s: s.L[C0].update(when_made=YIL)}.items():
    s = Sahte()
    f(s)
    k, *_ = kos(s)
    kontrol(f"cumle, {ad}: okumada DUR, yazim yok", "DUR" in str(k) and not s.yazim)
s = Sahte()
s.P[C0]["888"] = []
k, r, *_ = kos(s, arada=lambda s: None, urun=CUM[0])
kontrol("cumle: tek ilan, tek PATCH yalniz description", k == 0 and [(x[0], x[1], sorted(x[3])) for x in s.yazim] == [("PATCH", C0, ["description"])])
s = Sahte()
s.bozuk = lambda s, i: s.P[i].pop(RENK, None) if i == C0 else None
k, r, *_ = kos(s)
kontrol("cumle yazilirken ozellik kaybolursa FAIL", k == 1 and r[CUM[0]]["sonuc"] == "FAIL")

# ---- kalan: yapim yili
s = Sahte()
k, *_ = kos(s, grup="kalan")
kontrol("kalan: ilk grup yazilmadan DUR", "kalanlar yazilmaz" in str(k) and not s.yazim)
kos(s)
n = len(s.yazim)
k, *_ = kos(s, grup="kalan")
kontrol("kalan: ilk grubun ustunden 12 saat gecmeden DUR", "12 saat gecmedi" in str(k) and len(s.yazim) == n)
yaslan = lambda s, kac=10: [s.L[I[u]].update(last_modified_timestamp=int(SAAT()) - 13 * 3600) for u in U[:kac]]          # noqa: E731
yaslan(s, 4)
k, *_ = kos(s, grup="kalan")
kontrol("kalan: yalniz 4 ilan 12 saattir dokunulmamissa DUR", "12 saat gecmedi" in str(k) and len(s.yazim) == n)
yaslan(s, 6)
TAZE, once = copy.deepcopy((s.L, s.P)), copy.deepcopy(s.L)
for ad, sira, sonuc, kac in (("ilk ilanda ozellik silinirse hemen FAIL", 0, "FAIL", 1), ("sonraki ilanda ozellik silinirse son bakista yakalanir", 5, "PASS", 38)):
    x = Sahte()
    x.L, x.P = copy.deepcopy(TAZE)
    x.bozuk = lambda s, i: s.P[i].pop(OCC, None) if i == I[KALAN[sira]] else None
    k, r, y, _ = kos(x, grup="kalan")
    kontrol(f"kalan: {ad}", k == 1 and len(x.yazim) == kac and r[KALAN[sira]]["sonuc"] == sonuc and (sira == 0 or r[KALAN[sira]]["son_bakis"] == "FARKLI"))
    kontrol("kalan: yedekte butun ozellikler var", all(len(y[u]["ozellik"]["results"]) == 3 for u in KALAN))
s.istek = 0
k, r, *_ = kos(s, grup="kalan")
yeni = s.yazim[n:]
kontrol("kalan: 38 PASS, yalniz when_made gider", k == 0 and sayim(r) == {"PASS": 38} and [x[1] for x in yeni] == [I[u] for u in KALAN] and all(x[0] == "PATCH" and x[3] == {"when_made": YIL} for x in yeni) and all(s.L[i] == dict(once[i], views=s.L[i]["views"], last_modified_timestamp=s.L[i]["last_modified_timestamp"], when_made=YIL if i in map(I.get, KALAN) else once[i]["when_made"]) for i in s.L))
kontrol(f"kalan: istek {s.istek} <= 38 x 15 + 20", s.istek <= 38 * 15 + 20)
k, r, *_ = kos(s, grup="kalan")
kontrol("kalan: ikinci kosu yazmaz", k == 0 and len(s.yazim) == n + 38)
k, *_ = kos(s, "geri", grup="kalan", eski={"x": 1})
kontrol("kalan: geri yok", "geri yalniz" in str(k) and len(s.yazim) == n + 38)
s.L[I[U[3]]]["when_made"] = "2008_2009"
s.L[I[KALAN[0]]]["when_made"] = "2008_2009"
k, *_ = kos(s, grup="kalan")
kontrol("kalan: ilk gruptan bir ilanin yili geri donmusse DUR", "kalanlar yazilmaz" in str(k) and len(s.yazim) == n + 38)

s = Sahte()
s.bozuk = lambda s, i: s.L[i].update(when_made="2010_2019")
k, r, *_ = kos(s)
kontrol("yapim yili baska degere donerse FAIL, ilk ilandan sonra durur", k == 1 and s.yazim_ilan() == [B] and "when_made" in r[U[0]]["ayrinti"])

s, uyku = Sahte(), []
s.kod = {("PUT", B): 400}
s.silme = "hepsi"
_, _, y, _ = kos(s)
s.kod, C = {}, I[U[1]]
def uyu(n):
    if n >= 45 and C in s.yazim_ilan():
        s.P[C].pop(RENK, None)
M.time.sleep = uyu
k, r, *_ = kos(s, eski=y)
M.time.sleep = lambda n: None
kontrol("devam kosusu: gec bakis yeni KATEGORISI yazilan ilk ilana yapilir, oburlerine gecilmez", k == 1 and s.yazim_ilan() == [B, C] and r[U[1]]["son_bakis"] == "FARKLI")

# ---- istemci
api = M.Istemci(Depo())
for m, yol, v in (("PATCH", "/shops/1/listings/1", {"title": "x"}), ("POST", "/shops/1/listings", {}), ("DELETE", "/listings/1", None)):
    try:
        api._call(m, yol, data=v)
        kontrol(f"izinsiz {m} yasak", False)
    except SystemExit as x:
        kontrol(f"izinsiz {m} yasak", "YASAK" in str(x))
print("HEPSI PASS" if not HATA else f"FAIL {len(HATA)}: {HATA}")
sys.exit(1 if HATA else 0)
