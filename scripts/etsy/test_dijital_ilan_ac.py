#!/usr/bin/env python3
"""dijital_ilan_ac testi: ag KAPALI, gercek istemci (etsy_common), sahte requests. Yanit / Token / kontrol test_ana_ilan_ac.py'den okunur.
Sahte Etsy: metinler HTML kodlu doner, taslaga updateListing yayina alir, dosya adi ve baytlar geri okunur. Kullanim: python3 scripts/etsy/test_dijital_ilan_ac.py"""
import subprocess
import sys
from pathlib import Path

BURASI = Path(__file__).resolve().parent
_kaynak, _ayrac, _ = (BURASI / "test_ana_ilan_ac.py").read_text(encoding="utf-8").partition("\nclass Sahte:")
assert _ayrac, "test_ana_ilan_ac.py bicimi degismis"
exec(compile(_kaynak, "test_ana_ilan_ac.py", "exec"))          # noqa: S102  ag kapatma, Yanit, Token, kontrol
import dijital_ilan_ac as D  # noqa: E402

M.time.sleep = D.time.sleep = D.S.time.sleep = lambda n: None
YENI = 888
U = json.loads((BURASI / "dijital_ayniay.json").read_text(encoding="utf-8"))
METIN = json.dumps([U["baslik"], U["etiketler"], U["aciklama"], [g["alt"] for g in U["gorseller"]]], ensure_ascii=False)
LINK = re.findall(r"listing/(\d+)", U["aciklama"])
NG, ND = len(U["gorseller"]), len(U["dosyalar"])
JPG = lambda ad, en=2000, boy=2000: b"\xff\xd8\xff\xe0\x00\x04ab\xff\xc0\x00\x11\x08" + boy.to_bytes(2, "big") + en.to_bytes(2, "big") + b"\x03" + ad.encode()     # en kucuk JPEG basligi
OZELLIK = {"Primary color": (200, {"Blue": 1}), "Occasion": (46803063641, {"Anniversary": 12, "Valentine's Day": 13}), "Craft type": (77, {"Printing": 5})}
OZ_PLAN = {"Occasion": ["Anniversary"], "Primary color": ["Blue"]}
ORNEK = 4242
BOLUM = "Kits & Games"
yeni = lambda: tempfile.mkdtemp()     # noqa: E731


class Etsy_:
    def __init__(self, kota=5000, kes=None, kod=400, islendi=False, bozuk=None, kesik=False, taban=1, gec=0, gecg=0, gecd=0):
        self.kota, self.kes, self.kod, self.islendi, self.bozuk, self.kesik = kota, kes, kod, islendi, bozuk or {}, kesik
        self.taban, self.gec, self.gecg, self.gecd, self.ornek = taban, gec, gecg, gecd, dict(count=2, results=[dict(filename="b.pdf", size_bytes=2, rank=taban + 1), dict(filename="a.pdf", size_bytes=1, rank=taban)])
        self.canli_ornek = True
        self.en_az, self.sira, self.no = 99, "sikisir", 1000          # sira: silmeden sonra numaralar sikisir / bosluk kalir (bosluk: aynen yazar, araya: cakisirsa kaydirir, kirp: 5 ustunu 5 yapar)
        self.yazim, self.gets, self.ilan, self.dosya, self.film, self.oz = [], 0, {}, {}, {}, {}
        self.link = {x: "active" for x in LINK}
        self.link_id = {int(x) for x in LINK}
        self.bolum = [dict(title=html.escape(BOLUM), shop_section_id=61), dict(title="Baska", shop_section_id=62)]

    def y(self, j, kod=200):
        return Yanit(j, self.kota, kod)

    def _yaz(self, m, yol):
        self.yazim.append((m, yol))
        return self.kes == len(self.yazim)

    def request(self, method, url, params=None, data=None, json=None, headers=None, timeout=None):
        yol, y = url.replace(E.API, ""), self.y
        if method == "GET":
            self.gets += 1
            if yol == "/shops/1/listings":
                r = [x for x in self.ilan.values() if x["state"] == params["state"]] + ([dict(listing_id=1, title="f", listing_type="physical")] + self.canli_ornek * [dict(listing_id=ORNEK, title="o", listing_type="download")] if params["state"] == "active" else [])
                return y(dict(count=len(r) + self.kesik, results=r[params["offset"]:params["offset"] + 100]))
            if yol == "/shops/1/sections":
                return y(dict(count=2, results=self.bolum))
            if yol == "/seller-taxonomy/nodes":
                return y(dict(results=[dict(id=1, name="Art & Collectibles", children=[dict(id=2, name="Prints", children=[dict(id=U["kategori"], name="Digital Prints", children=[])])]), dict(id=3, name="Weddings", children=[dict(id=4, name="Ring Bearer Pillows", children=[])])]))
            if yol == f"/seller-taxonomy/nodes/{U['kategori']}/properties":
                return y(dict(results=[dict(property_id=i, name=a, scales=[], possible_values=[dict(value_id=k, name=html.escape(v)) for v, k in d.items()]) for a, (i, d) in OZELLIK.items()]))
            lid, son = re.fullmatch(r"(?:/shops/1)?/listings/(\d+)(/\w+)?", yol).groups()
            if lid in self.link and not son:
                return y(dict(listing_id=int(lid), state=self.link[lid], title="t"))
            lid = int(lid)
            if lid in self.link_id:
                return y({}, 404) if son == "/files" else y(dict(results=[]))          # dosyasiz ilan
            if lid == ORNEK:
                return y({None: dict(listing_id=lid, state="active", title="o", listing_type="download", when_made="2020_2026"), "/files": self.ornek, "/videos": dict(results=[]), "/properties": dict(results=[])}[son])
            if son == "/files" and self.gec > 0:
                self.gec -= 1
                return y({}, 404) if self.gec % 2 else y(dict(count=0, results=[]))
            if son is None and self.gecg > 0 and self.ilan[lid]["images"]:          # son gorsel listede gec gorunur
                self.gecg -= 1
                return y(dict(self.ilan[lid], images=self.ilan[lid]["images"][:-1]))
            gor = self.dosya[lid][:-1] if self.gecd > 0 else self.dosya[lid]          # son dosya listede gec gorunur
            self.gecd -= son == "/files"
            return y({None: self.ilan[lid], "/files": dict(count=len(gor), results=[{k: v for k, v in f.items() if k != "ham"} for f in gor]),
                      "/videos": dict(results=self.film.get(lid, [])),
                      "/properties": dict(results=[dict(property_id=OZELLIK[a][0], property_name=a, value_ids=v, values=["x"]) for a, v in self.oz[lid].items()])}[son])
        kes = self._yaz(method, yol)
        if kes and not self.islendi:
            return y({}, self.kod)
        if method == "PATCH" and yol == f"/shops/1/listings/{YENI}" and data == {"state": "inactive"} and json is None:          # E.taslak_bekcisi
            self.ilan[YENI]["state"] = "inactive"
            return y(self.ilan[YENI])
        if method == "DELETE":
            no = int(re.fullmatch(rf"/shops/1/listings/{YENI}/files/(\d+)", yol).group(1))
            if no not in [f["listing_file_id"] for f in self.dosya[YENI]]:
                return y({}, 404)
            self.dosya[YENI] = [f for f in self.dosya[YENI] if f["listing_file_id"] != no]
            self.en_az = min(self.en_az, len(self.dosya[YENI]))
            for i, f in enumerate(self.dosya[YENI] if self.sira == "sikisir" else []):
                f["rank"] = i + self.taban
            if not self.dosya[YENI]:
                self.ilan[YENI]["listing_type"] = "physical"          # Etsy: son dosya silinince ilan fiziksel olur
            return y({}, self.kod if kes else 204)
        if method == "POST" and yol == "/shops/1/listings":
            assert data["type"] == "download" and data["who_made"] == "i_did" and data["when_made"] == U["when_made"] and "shipping_profile_id" not in data and "state" not in data and data["is_supply"] == "false" and data["should_auto_renew"] == "true", data
            self.ilan[YENI] = dict(listing_id=YENI, state="draft", title=html.escape(data["title"]), description=html.escape(data["description"]), tags=data["tags"].split(","), materials=[],
                                   who_made=data["who_made"], when_made=data["when_made"], url="u", is_supply=False, should_auto_renew=True, listing_type=data["type"], taxonomy_id=data["taxonomy_id"],
                                   shop_section_id=data["shop_section_id"], quantity=data["quantity"], price=dict(amount=round(data["price"] * 100), divisor=100, currency_code="USD"),
                                   production_partners=[], images=[], **self.bozuk)
            self.dosya[YENI], self.oz[YENI] = [], {}
            return y({} if kes else self.ilan[YENI], self.kod if kes else 201)
        assert yol.startswith(f"/shops/1/listings/{YENI}/properties/"), ("beklenmeyen yazim", method, yol)
        ad = next(a for a, (i, _) in OZELLIK.items() if i == int(yol.rsplit("/", 1)[1]))
        self.oz[YENI][ad] = [int(x) for x in data["value_ids"].split(",")]
        self.oz_yol = yol
        return y({}, self.kod if kes else 200)

    def post(self, url, files=None, data=None, headers=None, timeout=None):
        yol = url.replace(E.API, "")
        kes = self._yaz("POST", yol)
        if kes and not self.islendi:
            return self.y({}, self.kod)
        assert yol.startswith(f"/shops/1/listings/{YENI}/"), yol
        (alan, (ad, f, mime)), ham = next(iter(files.items())), None
        ham = f.read()
        if yol.endswith("/images"):
            if data.get("overwrite") == "true":
                assert alan == "image" and mime == "image/jpeg" and 1 <= int(data["rank"]) <= len(self.ilan[YENI]["images"])
                self.no += 1
                yeni_ = dict(listing_image_id=self.no, rank=int(data["rank"]), alt_text=html.escape(data["alt_text"]), full_width=2000, full_height=2000, ham=ham)
                self.ilan[YENI]["images"] = [yeni_ if x["rank"] == yeni_["rank"] else x for x in self.ilan[YENI]["images"]]
                return self.y({} if kes else dict(listing_image_id=self.no), self.kod if kes else 201)
            assert alan == "image" and mime == "image/jpeg" and (int(data["rank"]) == len(self.ilan[YENI]["images"]) + 1 or self.gecg > 10 ** 5)          # gecg: listede hic gorunmeyen gorselin ustune ikinci ekleme (Etsy'nin araya koydugu varsayilir)
            self.no += 1
            [x.update(rank=x["rank"] + 1) for x in self.ilan[YENI]["images"] if x["rank"] >= int(data["rank"])]
            self.ilan[YENI]["images"].append(dict(listing_image_id=self.no, rank=int(data["rank"]), alt_text=html.escape(data["alt_text"]), full_width=2000, full_height=2000, ham=ham))
            self.ilan[YENI]["images"].sort(key=lambda x: x["rank"])
            return self.y({} if kes else dict(listing_image_id=self.no), self.kod if kes else 201)       # Etsy yuklenen gorselin kaydini dondurur
        elif yol.endswith("/files"):
            assert alan == "file" and mime == ("application/pdf" if ad.endswith(".pdf") else "application/zip") and data["name"] == ad and int(data["rank"]) >= len(self.dosya[YENI]) + 1
            if len(self.dosya[YENI]) >= 5:                      # Etsy: en cok 5 dosya
                return self.y({}, 400)
            rank = int(data["rank"]) - 1 + self.taban
            if self.sira == "kirp":                             # sira numarasi 5'i asamazsa
                rank = min(rank, 4 + self.taban)
            if self.sira == "araya" and rank in [f["rank"] for f in self.dosya[YENI]]:
                [f.update(rank=f["rank"] + 1) for f in self.dosya[YENI] if f["rank"] >= rank]
            self.no += 1
            self.dosya[YENI].append(dict(listing_file_id=self.no, filename=ad, size_bytes=len(ham), filesize="1 KB", ham=ham, rank=rank))
        else:
            assert yol.endswith("/videos") and mime == "video/mp4"
            self.film.setdefault(YENI, []).append(dict(video_id=1))
            return self.y({} if kes else dict(video_id=1), self.kod if kes else 201)       # Etsy yuklenen filmin kaydini dondurur
        return self.y({}, self.kod if kes else 201)


def plan(**ek):
    """Gercek plan; yalniz dosya ozetleri ve boylari test dosyalarininki, ozellikler sahte kategoriden."""
    p = dict(copy.deepcopy(U), ozellikler={} if D.ozelliksiz(U) else OZ_PLAN, bolum=BOLUM, gecici=False)
    p.pop("film", None)
    for g in p["gorseller"] + p["dosyalar"]:
        ham = JPG(g["dosya"]) if g["dosya"].endswith("jpg") else g["dosya"].encode()
        Path(MEDYA, g["dosya"]).write_bytes(ham)
        g["sha256"] = hashlib.sha256(ham).hexdigest()
    for g in p["dosyalar"]:
        g["bayt"] = len(g["dosya"])
    p.update(ek)
    D.PLAN_KOK = Path(tempfile.mkdtemp())
    (D.PLAN_KOK / "dijital_ayniay.json").write_text(json.dumps(p, ensure_ascii=False), encoding="utf-8")
    return p


def kos(s, mod, d, confirm=D.CONFIRM, medya=None, eski=None):
    E.requests.request, E.requests.post, E.TokenStore = s.request, s.post, Token
    try:
        return D.main(["--urun", "ayniay", "--mod", mod, "--out", d, "--durum", str(Path(d, "DURUM.json")), "--medya", medya or MEDYA, "--eski", eski or MEDYA, "--confirm", confirm])
    except SystemExit as e:
        return str(e.code)


# --- gercek plan
D.plan_kur("ayniay")
kontrol("plan: 13 etiket, 4.99 USD, 5 dosya, 12 gorsel, hepsi 20 MB altinda", (U["fiyat"], ND, NG) == (4.99, 5, 12) and all(0 < f["bayt"] <= D.AZAMI_BOY for f in U["dosyalar"]))
kontrol("plan: uzun tire, yil, 'checked by us' yok; beyan ve magaza linki var", not re.search("[–—]|checked by us", METIN) and E.beyan_var(U["aciklama"], "en") and LINK and not re.search(r"\b(19|20)\d\d\b", METIN.replace("2027 Couple Calendar", "")))
kontrol("plan: metin kapisi temiz (ENGEL)", not E.metin_yasak_kapisi("POST", "/shops/1/listings", data=dict(title=U["baslik"], description=U["aciklama"], tags=",".join(U["etiketler"]), alt_text=" ".join(g["alt"] for g in U["gorseller"])), mod="ENGEL"))
for ad, ek in {"etiket": dict(etiketler=U["etiketler"][:12]), "baslik": dict(baslik="x" * 141), "beyan": dict(aciklama="beyansiz https://www.etsy.com/listing/1"), "dosya": dict(dosyalar=U["dosyalar"] + [dict(dosya="a.pdf", bayt=1, sha256="")]),
               "fiyat": dict(fiyat=0), "when_made": dict(when_made="made_to_order"), "alt metin": dict(gorseller=[dict(U["gorseller"][0], alt="x" * 251)])}.items():
    plan(**ek); s = Etsy_()
    kontrol(f"plan: hatali {ad} -> DUR, istek yok", f"'{ad}'" in str(kos(s, "taslak", yeni())) and not s.yazim and not s.gets)

# --- oku
plan(); s, d = Etsy_(), yeni()
kontrol("oku: PASS, yazim yok", kos(s, "oku", d, "") == 0 and not s.yazim and json.loads(Path(d, "OKUMA.json").read_text())["kategori"] == "Art & Collectibles > Prints > Digital Prints")
kontrol("oku: OKUMA.json sir taramasina takilmaz (Ring Bearer), yalniz ilgili kategoriler", "Bearer" not in Path(d, "OKUMA.json").read_text() and [x[0] for x in json.loads(Path(d, "OKUMA.json").read_text())["agac"]] == [2, U["kategori"]])
s2 = Etsy_(); s2.ilan[ORNEK] = dict(listing_id=ORNEK, title="o", listing_type="download", state="inactive"); s2.canli_ornek = False
kontrol("oku: dosyali ornek yayinda degilse de bulunur", kos(s2, "oku", yeni(), "") == 0)
kontrol("oku: dosya listesi rank ile siralanir (0 ve 1 tabanli)", all(D.canli_dosyalar(type("X", (), {"get": lambda self, *a, **k: Etsy_(taban=t).ornek})(), 1, 1) == [("a.pdf", 1), ("b.pdf", 2)] for t in (0, 1)))
s, d = Etsy_(), yeni(); s.ornek = dict(count=0, results=[])
kontrol("oku: dosyali ornek yoksa uyari; dosyasiz ornegin ayarlari yazilir, sonraki kapilar kosar", kos(s, "oku", d, "") == 0 and (lambda o: o["ornek_dosya"] is None and "ornek" in o and "ayni" in o)(json.loads(Path(d, "OKUMA.json").read_text())))
for ad, boz in {"rank yok": dict(rank=None), "bayt metin": dict(size_bytes="1"), "ad yok": dict(filename="")}.items():
    s = Etsy_(); s.ornek["results"][0].update(boz)
    kontrol(f"oku: dosya kaydinda {ad} -> DUR", "bicimde degil" in str(kos(s, "oku", yeni(), "")))
s, d = Etsy_(), yeni(); s.ornek["results"][0]["rank"] = s.ornek["results"][1]["rank"]
kontrol("oku: yinelenen rank -> DUR, ham yanit OKUMA.json'da kalir", "bicimde degil" in str(kos(s, "oku", d, "")) and json.loads(Path(d, "OKUMA.json").read_text())["ornek_dosya"] == s.ornek)
s = Etsy_(); s.ornek["count"] = 3
kontrol("oku: dosya count tutmuyorsa DUR", "bicimde degil" in str(kos(s, "oku", yeni(), "")))
for ek in (dict(gecici=True), dict(ozellikler={})):
    plan(**ek); s, d = Etsy_(), yeni()
    kontrol(f"gecici plan ({list(ek)[0]}): oku calisir, taslak DUR", kos(s, "oku", d, "") == 0 and "gecici" in str(kos(s, "taslak", yeni())) and not s.yazim)
plan(); s = Etsy_(); s.link[LINK[0]] = "inactive"
kontrol("oku / taslak: link yayinda degilse DUR", "link yayinda degil" in str(kos(s, "oku", yeni())) and "link" in str(kos(s, "taslak", yeni())) and not s.yazim)
s = Etsy_(); s.bolum = s.bolum[1:]
kontrol("taslak: bolum yoksa DUR", "bolumu yok" in str(kos(s, "taslak", yeni())) and not s.yazim)
plan(ozellikler={"Occasion": ["Moon"]}); s = Etsy_()
kontrol("taslak: ozellik degeri yoksa DUR", "ozelligi" in str(kos(s, "taslak", yeni())) and not s.yazim)

# --- ozelliksiz kategori: plan acikca soyler, Etsy yaniti dogrular
CUSTOM = {f"Custom{i}": (900 + i, {}) for i in (1, 2, 3)}
eski_oz = dict(OZELLIK)
for ad, oz_, soz in (("doldurulabilir ozellik varsa DUR", eski_oz, "doldurulabilir"), ("kategori yaniti bossa DUR", {}, "doldurulabilir"), ("yalniz Custom1-3 varsa acilir", CUSTOM, None), ("Custom4 de varsa DUR", {**CUSTOM, "Custom4": (904, {})}, "doldurulabilir")):
    OZELLIK.clear(); OZELLIK.update(oz_); plan(ozellikler={}, ozelliksiz=True); s = Etsy_()
    r = kos(s, "taslak", yeni())
    kontrol(f"ozelliksiz plan: {ad}", (soz in str(r) and not s.yazim) if soz else r == 0 and not any("/properties/" in str(x) for x in s.yazim) and len(s.yazim) == 1 + NG + ND)
OZELLIK.clear(); OZELLIK.update(eski_oz)
plan(ozelliksiz=True); s = Etsy_()
kontrol("ozelliksiz isareti dolu ozelliklerle: celiski, DUR", "celisiyor" in str(kos(s, "taslak", yeni())) and not s.yazim)
for x in ("true", 1, None):
    plan(ozellikler={}, ozelliksiz=x); s = Etsy_()
    kontrol(f"ozelliksiz {x!r}: celiski, DUR", "celisiyor" in str(kos(s, "taslak", yeni())) and not s.yazim)

# --- taslak
plan(); s, d = Etsy_(), yeni()
kontrol("taslak: confirm yanlis -> DUR", str(kos(s, "taslak", d, "x")).startswith("DUR") and not s.yazim and not s.gets)
BEKLENEN = 1 + NG + ND + 2
r = kos(s, "taslak", d)
kontrol(f"taslak: PASS, {BEKLENEN} yazim, taslak kalir, PATCH / DELETE yok", r == 0 and len(s.yazim) == BEKLENEN and s.ilan[YENI]["state"] == "draft" and {m for m, _ in s.yazim} == {"POST", "PUT"})
kontrol("taslak: gorsel ve dosyalar dogru sirada ve icerikte", [x["ham"] for x in s.ilan[YENI]["images"]] == [JPG(g["dosya"]) for g in U["gorseller"]] and [x["ham"].decode() for x in s.dosya[YENI]] == [g["dosya"] for g in U["dosyalar"]])
_I = D.Istemci; tut = []
D.Istemci = lambda st: tut.append(_I(st)) or tut[-1]
kos(Etsy_(kes=1), "taslak", yeni()); kos(Etsy_(), "taslak", yeni()); D.Istemci = _I
kontrol("izin: taslak acma izni istekten sonra kapanir (ret ve basari)", len(tut) == 2 and not any(x.ac_izni for x in tut))
n = len(s.yazim)
kontrol("taslak: ikinci kosu ve kontrol yazmaz", kos(s, "taslak", d) == 0 and kos(s, "kontrol", d, "") == 0 and len(s.yazim) == n)
kontrol("taslak: durum dosyasi yokken ikinci ilan acilmaz", "ayni baslikli" in str(kos(s, "taslak", yeni())) and len(s.yazim) == n)
kontrol("kontrol: durum dosyasi yoksa DUR", "durum dosyasi yok" in str(kos(s, "kontrol", yeni(), "")))
kontrol("taslak: istek sayisi ISTEK tahmininin altinda", s.gets + len(s.yazim) <= D.ISTEK)
for kod, islendi in ((400, False), (408, False), (409, False), (500, False), (500, True)):
    kotu = []
    for kes in range(1, BEKLENEN + 1):
        x, d2 = Etsy_(kes=kes, kod=kod, islendi=islendi), yeni()
        a, b = kos(x, "taslak", d2), kos(x, "taslak", d2)
        if kes == 1 and islendi:                       # taslak acildi ama cevap gelmedi: ikinci taslak ACILMAZ, elle bakilir
            if "ayni baslikli" not in str(b) or len(x.yazim) != 1 or not json.loads(Path(d2, "DURUM.json").read_text()).get("ac_deneme"):
                kotu.append((kes, a, b))
            continue
        if kes == 1 and kod != 400:                    # belirsiz cevap: taslak gorunmese de ikinci istek yok
            x2 = len(x.yazim)
            if "daha once taslak acma" not in str(b) or x2 != 1:
                kotu.append((kes, a, b))
            continue
        gecti = b == 0 and len(x.ilan) == 1 and len(x.ilan[YENI]["images"]) == NG and len(x.dosya[YENI]) == ND
        if not gecti or (a == 0 and not (x.yazim[kes - 1][0] == "PUT")):
            kotu.append((kes, a, b))
    kontrol(f"taslak: {BEKLENEN} kesinti noktasi toparlanir ({kod}, {'islendi' if islendi else 'islenmedi'}) {kotu[:2]}", not kotu)
x = Etsy_(bozuk=dict(url="x")); x.bozuk = {}; x.ilan = {}
KAPAT = ("PATCH", f"/shops/1/listings/{YENI}")
s2 = Etsy_(); s2.request_ = s2.request
def yayinda(*a, **k):
    y = s2.request_(*a, **k)
    if a[0] == "POST":
        y._j["state"] = "active"
    return y
s2.request = yayinda
kontrol("taslak: ilan taslak donmezse yalniz kapatilir, baska yazim yok", "taslak degil" in str(kos(s2, "taslak", yeni())) and s2.yazim[1:] == [KAPAT])
s2 = Etsy_(); s2.post_ = s2.post
def sonradan(*a, **k):
    y = s2.post_(*a, **k)
    if a[0].endswith("/files"):
        s2.ilan[YENI]["state"] = "active"
    return y
s2.post = sonradan
kontrol("taslak: ilk dosyadan sonra yayina gectiyse hemen DUR", "taslak degil" in str(kos(s2, "taslak", yeni())) and len(s2.yazim) == 1 + NG + 1 + 1 and s2.yazim[-1] == KAPAT and s2.ilan[YENI]["state"] == "inactive")
for t in (0, 1):
    x = Etsy_(taban=t); kontrol(f"taslak: dosya sirasi {t} tabanli olsa da PASS", kos(x, "taslak", yeni()) == 0)
# yarim taslak: yuklenen dosyalar listede gec gorunuyor
x, d2 = Etsy_(kes=1 + NG + 3), yeni(); kos(x, "taslak", d2); n2 = len(x.yazim); x.gec = 4; x.kes = None
r = str(kos(x, "taslak", d2)); kontrol("taslak: liste gec / 404 gelirse yeniden yuklenmez", ("elle bakilmali" in r or r == "0") and len(x.dosya[YENI]) in (2, ND) and len({f["filename"] for f in x.dosya[YENI]}) == len(x.dosya[YENI]))
for alan, kes in (("gorsel", 1 + NG), ("gorsel", 3), ("dosya", 1 + NG + 3), ("dosya", BEKLENEN - 2)):          # islendi ama cevap 500: sonraki kosuda liste eski gelse de ikinci kez gonderilmez
    for bilinen in (False, True):                          # bilinen: basari cevabi gelmis, DURUM sayisi yazilmis
        z, d3 = Etsy_(kes=kes, kod=500, islendi=True), yeni(); kos(z, "taslak", d3); z.kes = None
        if bilinen:
            j = json.loads(Path(d3, "DURUM.json").read_text()); j[alan] = j.pop(alan + "_deneme"); Path(d3, "DURUM.json").write_text(json.dumps(j))
        z.gecg, z.gecd = (3, 0) if alan == "gorsel" else (0, 3)
        r = kos(z, "taslak", d3)
        kontrol(f"taslak: {alan} yazim {kes} cevapsiz islendi, liste gec -> cift yukleme yok ({'bilinen' if bilinen else 'belirsiz'})", r == 0 and len(z.yazim) == BEKLENEN and len(z.dosya[YENI]) == ND and len(z.ilan[YENI]["images"]) == NG)
z, d3 = Etsy_(kes=1 + NG + 3), yeni(); kos(z, "taslak", d3); z.request_ = z.request; z.kes = None; n3 = len(z.yazim)
z.request = lambda m, u, **k: z.y({}, 404) if m == "GET" and u.endswith(f"{YENI}/files") else z.request_(m, u, **k)
kontrol("taslak: dosya yuklenmisken liste 404 -> DUR, yazim yok", "elle bakilmali" in str(kos(z, "taslak", d3)) and len(z.yazim) == n3)
for alan, ek in (("gorsel", dict(gecg=10**6)), ("dosya", dict(gecd=10**6))):
    z, d3 = Etsy_(), yeni(); kos(z, "taslak", d3); n3 = len(z.yazim); vars(z).update(ek)
    kontrol(f"taslak: yuklendigi bilinen {alan} listede hic gorunmezse DUR, yazim yok", "gorunmuyor" in str(kos(z, "taslak", d3)) and len(z.yazim) == n3)
x.gec = 99; n2 = len(x.yazim)
kontrol("taslak: liste hic gelmezse DUR, yazim yok", "elle bakilmali" in str(kos(x, "taslak", d2)) and len(x.yazim) == n2)
p = plan(); ad = p["gorseller"][2]["dosya"]; kucuk = JPG(ad, 1999); Path(MEDYA, ad).write_bytes(kucuk); p["gorseller"][2]["sha256"] = hashlib.sha256(kucuk).hexdigest()
(D.PLAN_KOK / "dijital_ayniay.json").write_text(json.dumps(p, ensure_ascii=False), encoding="utf-8"); x = Etsy_()
kontrol("taslak: 2000 x 2000 olmayan gorsel -> yazim yok", "JPEG olmali" in str(kos(x, "taslak", yeni())) and not x.yazim)
p = plan(); buyuk = D.AZAMI_BOY; D.AZAMI_BOY = 10; x = Etsy_()
kontrol("taslak: boy siniri asilirsa yazim yok", "sinir disinda" in str(kos(x, "taslak", yeni())) and not x.yazim); D.AZAMI_BOY = buyuk
kontrol("boy siniri 20 MB", D.AZAMI_BOY == 20 * 1024 * 1024)
x, d2 = Etsy_(), yeni(); kos(x, "taslak", d2); x.ilan[9] = dict(copy.deepcopy(x.ilan[YENI]), listing_id=9, state="active"); n2 = len(x.yazim)
kontrol("taslak: durum dosyasi varken ayni baslikli ikinci ilan varsa DUR", "ayni baslikli" in str(kos(x, "taslak", d2)) and len(x.yazim) == n2)
x = Etsy_(kota=D.ISTEK + E.KOTA_SINIRI - 1)
kontrol("taslak: kota az -> DUR", "kalan kota" in str(kos(x, "taslak", yeni())) and not x.yazim)
x = Etsy_(kesik=True)
kontrol("taslak: ilan listesi kesikse DUR", "kesik" in str(kos(x, "taslak", yeni())) and not x.yazim)
for ad in (U["dosyalar"][4]["dosya"], U["gorseller"][6]["dosya"]):
    plan(); Path(MEDYA, ad).write_bytes(b"baska"); x = Etsy_()
    kontrol(f"taslak: {ad} onaylanandan farkli -> yazim yok", "onaylanandan farkli" in str(kos(x, "taslak", yeni())) and not x.yazim)
p = plan(); p["dosyalar"][0]["bayt"] += 1; plan(dosyalar=p["dosyalar"]); x = Etsy_()
kontrol("taslak: plandaki dosya boyu yanlis -> yazim yok", "boylari" in str(kos(x, "taslak", yeni())) and not x.yazim)
plan(aciklama=U["aciklama"] + " premium"); x = Etsy_()
kontrol("taslak: yasak ifade -> yazim yok", "yasak" in str(kos(x, "taslak", yeni())) and not x.yazim)
# yarim taslakta beklenmeyen icerik: ustune yazilmaz
plan()
for ad, boz in {"gorselleri": lambda x: x.ilan[YENI]["images"].__setitem__(0, dict(x.ilan[YENI]["images"][0], alt_text="z")), "dosyalari": lambda x: x.dosya[YENI][0].update(rank=9),
                "taslak degil": lambda x: x.ilan[YENI].update(state="active")}.items():
    x, d2 = Etsy_(), yeni(); kos(x, "taslak", d2); boz(x); n2 = len(x.yazim); r = str(kos(x, "taslak", d2))
    kontrol(f"taslak: {ad} beklenmiyorsa DUR, yazim yok", r.startswith("DUR") and len(x.yazim) == n2)

# --- film sonradan
x, d2 = Etsy_(), yeni(); kos(x, "taslak", d2); n2 = len(x.yazim)
Path(MEDYA, "film.mp4").write_bytes(b"film")
plan(film=dict(dosya="film.mp4", sha256=hashlib.sha256(b"film").hexdigest()))
kontrol("film: plana sonradan eklenince yalniz film yuklenir", kos(x, "taslak", d2) == 0 and len(x.yazim) == n2 + 1 and x.yazim[-1][1].endswith("/videos"))
kontrol("film: ikinci kosu yeniden yuklemez", kos(x, "taslak", d2) == 0 and len(x.yazim) == n2 + 1)
Path(MEDYA, "film.mp4").write_bytes(b"baska"); y_ = Etsy_()
kontrol("film: onaylanandan farkliysa yazim yok", "film yok ya da" in str(kos(y_, "taslak", yeni())) and not y_.yazim)
plan()

# --- kontrol bozulmalari yakalar
for ad, boz in {"dosya": lambda x: x.dosya[YENI].pop(), "gorsel_sira_alt": lambda x: x.ilan[YENI]["images"].pop(), "fiyat": lambda x: x.ilan[YENI]["price"].update(amount=599), "durum": lambda x: x.ilan[YENI].update(state="active"),
                "tur": lambda x: x.ilan[YENI].update(listing_type="physical"), "film": lambda x: x.film.update({YENI: [{}]}), "ozellik": lambda x: x.oz[YENI].popitem(), "bolum": lambda x: x.ilan[YENI].update(shop_section_id=62),
                "etiket": lambda x: x.ilan[YENI]["tags"].pop(), "baslik": lambda x: x.ilan[YENI].update(title="z"), "para": lambda x: x.ilan[YENI]["price"].update(currency_code="TRY"), "adet": lambda x: x.ilan[YENI].update(quantity=1),
                "kategori": lambda x: x.ilan[YENI].update(taxonomy_id=1), "ortak_yok": lambda x: x.ilan[YENI].update(production_partners=[dict(production_partner_id=1)]), "malzeme_yok": lambda x: x.ilan[YENI].update(materials=["x"]),
                "ilan": lambda x: x.ilan[YENI].update(listing_id=5), "aciklama": lambda x: x.ilan[YENI].update(description="z"), "gorsel_boy": lambda x: x.ilan[YENI]["images"][3].update(full_width=1999),
                "ayar_when_made": lambda x: x.ilan[YENI].update(when_made="made_to_order")}.items():
    t = copy.deepcopy(s); boz(t); d2 = yeni(); Path(d2, "DURUM.json").write_text(Path(d, "DURUM.json").read_text())
    r = kos(t, "kontrol", d2)
    kontrol(f"kontrol: {ad} bozulursa FAIL", r == 1 and json.loads(Path(d2, "KONTROL.json").read_text())["kotu"] == [ad])

# --- degistir
YML = (BURASI.parents[1] / ".github/workflows/dijital-ilan.yml").read_text(encoding="utf-8")
def adim(ad):
    """is akisindaki adimin run blogu (kabukta kosulur)"""
    a, m = re.search(rf"      - name: {re.escape(ad)}.*?\n(?=      - |\Z)", YML, re.S).group(0), None
    m = re.search(r"        run: \|\n((?:          .*\n|\n)+)", a)
    return a, re.sub(r"^ {10}", "", m.group(1), flags=re.M)


def kabuk(kod, **k):
    k = {"cwd": None, **k}
    return subprocess.run(["bash", "-e", "-c", kod], capture_output=True, text=True, cwd=k.pop("cwd"), env={"PATH": k.pop("yol", "") + os.environ["PATH"], **k}).returncode


_, kod_ = adim("Girdi kapisi")
for mod_, ref_, conf_, ok_ in (("degistir", "main", "DIJITAL_ILAN_DEGISTIR", True), ("degistir", "main", "DIJITAL_ILAN_TASLAK", False), ("degistir", "main", "", False), ("degistir", "x", "DIJITAL_ILAN_DEGISTIR", False),
                               ("taslak", "main", "DIJITAL_ILAN_TASLAK", True), ("taslak", "main", "DIJITAL_ILAN_DEGISTIR", False), ("oku", "x", "", True), ("yayin", "main", "", False), ("yayin", "main", "DIJITAL_ILAN_DEGISTIR", False), ("yayin", "x", "DIJITAL_ILAN_YAYIN", False), ("yayin", "main", "DIJITAL_ILAN_YAYIN", True)):
    kontrol(f"is akisi girdi kapisi: {mod_} {ref_} {conf_ or '-'} -> {'gecer' if ok_ else 'durur'}", (kabuk(kod_, URUN="ayniay", MOD=mod_, REF=f"refs/heads/{ref_}", CONFIRM=conf_) == 0) == ok_)
_, kod_ = adim("Durum + token geri yaz")
arac = yeni(); Path(arac, "sleep").write_text("#!/bin/sh\nexit 0\n"); Path(arac, "rclone").write_text('#!/bin/sh\necho x >> "$SAY"\n[ "$(wc -l < "$SAY")" -ge "$KAC" ] && cp "$2" "$HEDEF_YOL"\n'); [os.chmod(Path(arac, x), 0o755) for x in ("sleep", "rclone")]
for mod_, kac, ok_ in (("degistir", 1, True), ("degistir", 3, True), ("degistir", 4, False), ("taslak", 1, True), ("yayin", 2, True), ("yayin", 4, False), ("kontrol", 1, None)):
    t_ = yeni(); Path(t_, "_work").mkdir(); Path(t_, "_work/DURUM.json").write_text("{}")
    r_ = kabuk(kod_, cwd=t_, yol=arac + ":", MOD=mod_, HEDEF="h", HOME=t_, SAY=t_ + "/say", KAC=str(kac), HEDEF_YOL=t_ + "/drive.json")
    kontrol(f"is akisi: DURUM geri yazma ({mod_}, {kac}. denemede)", (r_ == 0, Path(t_, "drive.json").exists()) == ((True, True) if ok_ else (False, False) if ok_ is False else (True, False)))
YMEDYA = tempfile.mkdtemp()
tut2 = []; D.Istemci = lambda st: tut2.append(_I(st)) or tut2[-1]


def yeni_plan(gorsel=None, dosya=True, bayt_ayni=False, **ek):
    """dijital_ayniay_yeni.json: gorsel = degisen siralar (None: hepsi); dosya: butun dosyalar yeni"""
    y = {"gorseller": copy.deepcopy(E_["gorseller"]), "dosyalar": copy.deepcopy(E_["dosyalar"])}
    for i, g in enumerate(y["gorseller"]):
        ham = JPG(g["dosya"] + ("v8" if gorsel is None or i in gorsel else ""))
        Path(YMEDYA, g["dosya"]).write_bytes(ham); g["sha256"] = hashlib.sha256(ham).hexdigest()
        g["alt"] += " new" if gorsel is not None and i in gorsel else ""
    for g in y["dosyalar"]:
        ham = g["dosya"].upper().encode() if bayt_ayni else (g["dosya"] + "v8" * dosya).encode()
        Path(YMEDYA, g["dosya"]).write_bytes(ham); g.update(sha256=hashlib.sha256(ham).hexdigest(), bayt=len(ham))
    y.update(ek)
    (D.PLAN_KOK / "dijital_ayniay_yeni.json").write_text(json.dumps(y, ensure_ascii=False), encoding="utf-8")
    return y


def deg(s, d, confirm=D.CONFIRM_DEGISTIR):
    return kos(s, "degistir", d, confirm, YMEDYA)


def acik(**k):
    """v7 ile acilmis taslak + yeni liste"""
    z, d = Etsy_(**k), yeni()
    assert kos(z, "taslak", d) == 0
    z.yazim, z.gets = [], 0
    return z, d


def bitti(z, y):
    return ([(html.unescape(x["alt_text"]), x["ham"]) for x in z.ilan[YENI]["images"]] == [(g["alt"], Path(YMEDYA, g["dosya"]).read_bytes()) for g in y["gorseller"]]
            and [(f["filename"], f["ham"]) for f in z.dosya[YENI]] == [(g["dosya"], Path(YMEDYA, g["dosya"]).read_bytes()) for g in y["dosyalar"]]
            and z.ilan[YENI]["state"] == "draft" and z.ilan[YENI]["listing_type"] == "download" and z.en_az >= ND - 1)


E_ = plan(); y_ = yeni_plan(); TAM = NG + 2 * ND
for sira in ("sikisir", "bosluk", "araya"):
    for t in (0, 1):
        z, d2 = acik(taban=t); z.sira = sira; once = {k: v for k, v in z.ilan[YENI].items() if k != "images"}; r = deg(z, d2)
        kontrol(f"degistir: PASS, {TAM} yazim, icerik ve sira yeni, hep taslak ve dijital, en az {ND - 1} dosya ({sira}, taban {t})", r == 0 and bitti(z, y_) and len(z.yazim) == TAM and {m for m, _ in z.yazim} == {"POST", "DELETE"}
                and once == {k: v for k, v in z.ilan[YENI].items() if k != "images"})
kontrol("degistir: istek sayisi tahminin altinda", z.gets + len(z.yazim) <= D.ISTEK_DEGISTIR)
z, d2 = acik(); z.sira = "kirp"; r = str(deg(z, d2))
kontrol("degistir: Etsy sira numarasini kirparsa icerik tamamlanir, PASS / tamam yazilmaz", r != "0" and sorted(f["ham"] for f in z.dosya[YENI]) == sorted(Path(YMEDYA, g["dosya"]).read_bytes() for g in y_["dosyalar"]) and z.en_az >= ND - 1
        and not json.loads(Path(d2, "DURUM.json").read_text())["degisim"].get("tamam"))
z, d2 = acik(); r = kos(z, "degistir", d2, D.CONFIRM_DEGISTIR, YMEDYA, yeni())
kontrol("degistir: eski dosyalarin yedegi yoksa DUR, yazim yok", "onaylanandan farkli" in str(r) and not z.yazim)
YARIM_ = yeni(); [Path(YARIM_, g["dosya"]).write_bytes(Path(MEDYA, g["dosya"]).read_bytes()) for g in E_["gorseller"]]
z, d2 = acik(); r = kos(z, "degistir", d2, D.CONFIRM_DEGISTIR, YMEDYA, YARIM_)
kontrol("degistir: yedekte yalniz gorseller varsa da DUR, yazim yok", "onaylanandan farkli" in str(r) and not z.yazim)
z, d2 = acik(); assert deg(z, d2) == 0
kontrol("degistir: ikinci kosu ve kontrol yazmaz, PASS; taslak modu ustune yazmaz", deg(z, d2) == 0 and kos(z, "kontrol", d2, "") == 0 and "DUR" in str(kos(z, "taslak", d2)) and len(z.yazim) == TAM and bitti(z, y_))
z.ilan[YENI]["images"][0]["alt_text"] = "z"
kontrol("degistir: bittikten sonra bozulan gorsel kontrolde FAIL", kos(z, "kontrol", d2, "") == 1)
z, d2 = acik(); y2 = yeni_plan(gorsel=[2, 5], dosya=False); r = deg(z, d2)
kontrol("degistir: yalniz degisen 2 gorsel yazilir, dosyaya dokunulmaz", r == 0 and bitti(z, y2) and [m for m, _ in z.yazim] == ["POST", "POST"] and z.en_az == 99)
y3 = yeni_plan(gorsel=[], bayt_ayni=True); z, d2 = acik(); r = deg(z, d2)
kontrol("degistir: ad ve bayt ayni, icerik farkli dosyalar da degisir", r == 0 and bitti(z, y3) and len(z.yazim) == 2 * ND)
y_ = yeni_plan()
for kod, islendi in ((400, False), (409, False), (500, False), (500, True)):
    kotu = []
    for kes in range(1, TAM + 1):
        z, d2 = acik(); z.kes, z.kod, z.islendi = kes, kod, islendi; a = deg(z, d2); z.kes = None; ara = kos(z, "taslak", d2); n2 = len(z.yazim); b = deg(z, d2)
        if b != 0 or not bitti(z, y_) or (a != 0 and "yarim kalmis" not in str(ara)):
            kotu.append((kes, a, ara, b))
    kontrol(f"degistir: {TAM} kesinti noktasi toparlanir, arada taslak modu yazmaz ({kod}, {'islendi' if islendi else 'islenmedi'}) {kotu[:2]}", not kotu)


def boz_dur(ad, boz, soz, sayi=0, hazir=None):
    z, d2 = acik(); boz(z, d2); n2 = len(z.yazim); r = str(deg(z, d2)); kontrol(f"degistir: {ad} -> DUR, yazim yok", soz in r and len(z.yazim) == n2 + sayi)


Dj = lambda d2: Path(d2, "DURUM.json")          # noqa: E731
boz_dur("durum dosyasi yok", lambda z, d2: Dj(d2).unlink(), "durum dosyasi yok")
boz_dur("ilan yayinda", lambda z, d2: z.ilan[YENI].update(state="active"), "taslak degil: active (kosu basi)")
boz_dur("fiyat elle degismis", lambda z, d2: z.ilan[YENI]["price"].update(amount=599), "beklenen degil")
boz_dur("dosya eksik", lambda z, d2: z.dosya[YENI].pop(), "beklenen degil")
boz_dur("alt metin farkli", lambda z, d2: z.ilan[YENI]["images"][3].update(alt_text="z"), "beklenen degil")
boz_dur("kota az", lambda z, d2: setattr(z, "kota", D.ISTEK_DEGISTIR + E.KOTA_SINIRI - 1), "kalan kota")
boz_dur("gorsel sira numarasi bozuk", lambda z, d2: z.ilan[YENI]["images"][-1].update(rank=20), "beklenen degil")
boz_dur("film var", lambda z, d2: z.film.update({YENI: [{}]}), "beklenen degil")
z, d2 = acik(); kontrol("degistir: confirm yanlis -> DUR, istek yok", "DIJITAL_ILAN_DEGISTIR" in str(deg(z, d2, D.CONFIRM)) and not z.gets)
for ad, ek, soz in (("gorsel sayisi farkli", dict(gorseller=y_["gorseller"][:-1]), "sayisi"), ("dosya sayisi farkli", dict(dosyalar=y_["dosyalar"][:-1]), "sayisi"), ("listede adet var", dict(adet=1), "olabilir"), ("listedeki fiyat yuzde 20 indirimle .99 bitmiyor", dict(fiyat=1), "indirimle"),
                    ("ozet yanlis", dict(dosyalar=[dict(y_["dosyalar"][0], sha256="0")] + y_["dosyalar"][1:]), "onaylanandan farkli"), ("alt metin yasak", dict(gorseller=[dict(y_["gorseller"][0], alt="premium")] + y_["gorseller"][1:]), "yasak")):
    yeni_plan(); z, d2 = acik(); yeni_plan(**ek); kontrol(f"degistir: {ad} -> DUR, yazim yok", soz in str(deg(z, d2)) and not z.yazim)
E_ = plan(dosyalar=E_["dosyalar"][:1]); yeni_plan(); z, d2 = acik()
kontrol("degistir: tek dosyali ilanda calismaz (son dosya silinmez)", "tek dosya" in str(deg(z, d2)) and not z.yazim)
E_ = plan(); y_ = yeni_plan()
# yarida: yabanci icerik
for ad, kes, boz, soz in (("yabanci gorsel", 5, lambda z: z.ilan[YENI]["images"][8].update(listing_image_id=7), "ne eski ne bizim"), ("yabanci dosya", NG + 4, lambda z: z.dosya[YENI][-1].update(listing_file_id=7, filename="x.pdf"), "beklenen duzende"),
                          ("yuklenen dosya kaybolmus", NG + 5, lambda z: z.dosya[YENI].pop(), "elle bakilmali"), ("yayina gecmis", NG + 4, lambda z: z.ilan[YENI].update(state="active"), "taslak degil: active (kosu basi)")):
    z, d2 = acik(); z.kes = kes; deg(z, d2); z.kes = None; boz(z); n2 = len(z.yazim); r = str(deg(z, d2))
    kontrol(f"degistir: yarida {ad} -> DUR, yazim yok", soz in r and len(z.yazim) == n2)
z, d2 = acik(); z.kes = 5; deg(z, d2); z.kes = None; yeni_plan(gorsel=[1]); n2 = len(z.yazim)
kontrol("degistir: yarim degisim varken baska liste -> DUR", "baska bir degisim" in str(deg(z, d2)) and len(z.yazim) == n2)
y_ = yeni_plan(); z, d2 = acik(); z.post_ = z.post
def gecis(*a, **k):
    y = z.post_(*a, **k)
    if a[0].endswith("/files"):
        z.ilan[YENI]["state"] = "active"
    return y
z.post = gecis
kontrol("degistir: ilk dosyadan sonra yayina gectiyse hemen DUR", "taslak degil" in str(deg(z, d2)) and len(z.yazim) == NG + 2 + 1 and z.yazim[-1] == KAPAT and z.ilan[YENI]["state"] == "inactive")
def kilitli(f):
    """Ortak yazim kilidi yalniz test dosyasindaki fonksiyonu serbest birakir: sarmal uretim dosyasinda tanimli gorunur, kilit CALISIR."""
    a = {"f": f}; exec(compile("def istek(*a, **k):\n    return f(*a, **k)\n", "/x/scripts/etsy/gonder.py", "exec"), a)          # noqa: S102
    return a["istek"]


CI = dict(GITHUB_ACTIONS="true", GITHUB_RUN_ID="5", GITHUB_RUN_ATTEMPT="1", GITHUB_REF="refs/heads/main", GITHUB_WORKFLOW_REF="a/b/.github/workflows/dijital-ilan.yml@refs/heads/main")
for mod in ("taslak", "degistir"):                              # hangi yazimdan sonra yayina cikarsa ciksin bekci kapatir; is bittikten sonra cikarsa da
    kotu, n = [], 1
    while True:
        z, d2 = acik() if mod == "degistir" else (Etsy_(), yeni()); yaz_, n0 = z._yaz, len(z.yazim); z.sinir = n0 + n
        def _yaz(m, yol, z=z, yaz_=yaz_):
            z.cik = len(z.yazim) + 1 == z.sinir
            return yaz_(m, yol)
        z._yaz, z.cik, ilk_ = _yaz, False, (z.request, z.post)
        def sar(f, z=z):
            def g(*a, **k):
                c = f(*a, **k)
                if z.cik:
                    z.cik = False; z.ilan[YENI]["state"] = "active"
                return c
            return g
        z.request, z.post = (kilitli(sar(f)) for f in ilk_); os.environ.update(CI, **({"SERDAR_YAYIN_ONAY": "5.1"} if mod == "degistir" else {}))
        r = deg(z, d2) if mod == "degistir" else kos(z, "taslak", d2)
        for a in (*CI, "SERDAR_YAYIN_ONAY"):
            os.environ.pop(a, None)
        if len(z.yazim) < z.sinir:
            break
        sonra_ = [("POST", f"/shops/1/listings/{YENI}/files")] if z.yazim[z.sinir - 1][0] == "DELETE" else []          # silinen dosyanin yenisi konmadan durulmaz
        if r == 0 or z.yazim[z.sinir:] != [*sonra_, KAPAT] or z.ilan[YENI]["state"] != "inactive":
            kotu.append((n, str(r)[:60], z.yazim[z.sinir:][:3]))
        n += 1
    kontrol(f"{mod}: {n - 1} yazimin hangisinden sonra yayina cikarsa ciksin tek istekle kapatilir, baska yazim yok (silinen dosyanin yenisi haric), is DURUR {kotu[:3]}", not kotu and n > NG and r == 0)
z, d2 = acik(); z.ilan[YENI]["state"] = "active"; n2 = len(z.yazim)
kontrol("degistir: kosu basinda zaten yayindaki ilana dokunulmaz", "DUR" in str(deg(z, d2)) and len(z.yazim) == n2 and z.ilan[YENI]["state"] == "active")
for alan in ("gecg", "gecd"):                                   # okuma bayat: son gorsel / dosya gec gorunur
    z, d2 = acik(); z.kes = NG + 2 if alan == "gecd" else 3; z.kod, z.islendi = 500, True; deg(z, d2); z.kes = None; setattr(z, alan, 2); r = deg(z, d2)
    kontrol(f"degistir: cevapsiz islenen yukleme liste gec gorunse de ({alan}) sonunda PASS, dosya iki kez gonderilmez", r == 0 and bitti(z, y_) and (alan == "gecg" or len(z.yazim) == TAM))
z, d2 = acik(); z.post_ = z.post
def boysuz(*a, **k):
    y = z.post_(*a, **k)
    if len(z.yazim) == 3:
        z.ilan[YENI]["images"][2].update(full_width=None)
    return y
z.post = boysuz
a = deg(z, d2); t_ = json.loads(Path(d2, "DURUM.json").read_text())["degisim"].get("tamam"); n2 = len(z.yazim); b = deg(z, d2)
kontrol("degistir: boyu yazilmayan gorsel -> KONTROL FAIL, tamam yazilmaz; ikinci kosu yalniz onu yeniler", a == 1 and not t_ and b == 0 and len(z.yazim) == n2 + 1 and bitti(z, y_))
for eski_alt in (html.escape(E_["gorseller"][2]["alt"]), ""):          # alt metni eski kalan ya da bos yazilan gorsel
    y_ = yeni_plan(gorsel=range(NG)); z, d2 = acik(); z.post_ = z.post
    def altsiz(*a, z=z, **k):
        y = z.post_(*a, **k)
        if len(z.yazim) == 3:
            z.ilan[YENI]["images"][2].update(alt_text=eski_alt)
        return y
    z.post = altsiz; a = deg(z, d2); n2 = len(z.yazim); b = deg(z, d2)
    kontrol(f"degistir: alt metni {'eski' if eski_alt else 'bos'} kalan gorsel ikinci kosuda yenilenir", a == 1 and b == 0 and len(z.yazim) == n2 + 1 and bitti(z, y_))
y_ = yeni_plan(); z, d2 = acik(); z.kes, z.kod, z.islendi = 3, 500, True; deg(z, d2); z.kes = None; z.ilan[YENI]["images"][0].update(full_width=None); z.post_ = z.post
z.kes = len(z.yazim) + 2; deg(z, d2); z.kes = None; z.islendi = False
kontrol("degistir: cevapsiz siranin kaydi ezilmez, sonunda PASS", deg(z, d2) == 0 and bitti(z, y_))
for sira in ("sikisir", "bosluk", "araya"):                    # art arda iki degisim: taban ilk olcumden gelir
    for t in (0, 1):
        E2 = E_; z, d2 = acik(taban=t); z.sira = sira; a = deg(z, d2); PY = D.PLAN_KOK / "dijital_ayniay.json"; PY.write_text(json.dumps(dict(E_, **y_), ensure_ascii=False), encoding="utf-8")
        yd_ = tempfile.mkdtemp(); [Path(yd_, x.name).write_bytes(x.read_bytes()) for x in Path(YMEDYA).iterdir()]; E_ = dict(E_, **y_); y5 = yeni_plan(gorsel=[0], dosya=False); b = kos(z, "degistir", d2, D.CONFIRM_DEGISTIR, YMEDYA, yd_)
        kontrol(f"degistir: ikinci degisim de PASS ({sira}, taban {t})", (a, b) == (0, 0) and bitti(z, y5)); E_ = E2; PY.write_text(json.dumps(E_, ensure_ascii=False), encoding="utf-8"); y_ = yeni_plan()
kotu = []
for kes in range(NG + 1, TAM + 1):                             # ayni sira numarasi varken yarida kalsa da icerik tamamlanir
    z, d2 = acik(); z.sira = "kirp"; z.kes = kes; deg(z, d2); z.kes = None; deg(z, d2)
    if sorted(f["ham"] for f in z.dosya[YENI]) != sorted(Path(YMEDYA, g["dosya"]).read_bytes() for g in y_["dosyalar"]):
        kotu.append(kes)
kontrol(f"degistir: numaralar cakisirken yarim kalan degisim tamamlanir {kotu}", not kotu)
z, d2 = acik(); z.request_ = z.request; gecikme = {}
def gec_silinen(m, u, **k):
    yol = u.replace(E.API, "")
    if m == "DELETE":
        gecikme.update(kopya=copy.deepcopy(z.dosya[YENI]), n=2)
    if m == "GET" and yol.endswith("/files") and gecikme.get("n"):
        gecikme["n"] -= 1; simdi, z.dosya[YENI] = z.dosya[YENI], gecikme["kopya"]
        try:
            return z.request_(m, u, **k)
        finally:
            z.dosya[YENI] = simdi
    return z.request_(m, u, **k)
z.request = gec_silinen
kontrol("degistir: silinen dosya listede gec kaybolsa da ikinci silme / yukleme yok", deg(z, d2) == 0 and bitti(z, y_) and len(z.yazim) == TAM)
z, d2 = acik(); z.post_ = z.post
def baska_sira(*a, **k):
    y = z.post_(*a, **k)
    if len(z.yazim) == 2:
        z.ilan[YENI]["images"][7].update(listing_image_id=77)
    return y
z.post = baska_sira
kontrol("degistir: ustune yazma baska sirayi bozarsa hemen DUR", "beklendigi gibi degismedi" in str(deg(z, d2)) and len(z.yazim) == 2)
# erken isleme ve geri alma: karar plan dosyasindan degil kayittan
z, d2 = acik(); z.kes = 5; deg(z, d2); z.kes = None; PY = D.PLAN_KOK / "dijital_ayniay.json"; PY.write_text(json.dumps(dict(E_, **y_), ensure_ascii=False), encoding="utf-8")
kontrol("degistir: yarida kalan liste plana erken islense de hepsi degisir", deg(z, d2) == 0 and bitti(z, y_) and len(z.yazim) == TAM + 1)
PY.write_text(json.dumps(E_, ensure_ascii=False), encoding="utf-8"); (D.PLAN_KOK / "dijital_ayniay_yeni.json").write_text(json.dumps({k: E_[k] for k in ("gorseller", "dosyalar")}, ensure_ascii=False), encoding="utf-8"); n2 = len(z.yazim)
kontrol("degistir: onceki liste plana islenmeden geri alma baslamaz", "taslaktaki liste degil" in str(kos(z, "degistir", d2, D.CONFIRM_DEGISTIR, MEDYA, YMEDYA)) and len(z.yazim) == n2)
y_ = yeni_plan()
# bayat gorsel okumasi: cevapsiz ikinci deneme kaydi ezilmez
z, d2 = acik(); z.kes, z.kod, z.islendi = 1, 500, True; deg(z, d2); z.kes = None; J = json.loads(Path(d2, "DURUM.json").read_text()); J["degisim"]["gorsel"]["yeni"]["1"] = z.ilan[YENI]["images"][0]["listing_image_id"]; Path(d2, "DURUM.json").write_text(json.dumps(J)); n2 = len(z.yazim)
kontrol("degistir: deneme kaydi acik sira, kimlik tutsa da yeniden yazilir", deg(z, d2) == 0 and bitti(z, y_) and len(z.yazim) == n2 + TAM)
# DURUM kaybi: yanlis yazim ve yanlis tamam yok, ipucu yazilir
z, d2 = acik(); ilk_ = Path(d2, "DURUM.json").read_text(); z.kes = NG + 5; deg(z, d2); z.kes = None; Path(d2, "DURUM.json").write_text(ilk_); n2 = len(z.yazim)
kontrol("degistir: DURUM kaybolduysa DUR + ipucu, yazim yok", "yazilamamis olabilir" in str(deg(z, d2)) and len(z.yazim) == n2)
(D.PLAN_KOK / "dijital_ayniay_yeni.json").write_text("{", encoding="utf-8")
kontrol("bozuk _yeni.json oku ve taslak modunu etkilemez", kos(Etsy_(), "oku", yeni(), "") == 0 and kos(Etsy_(), "taslak", yeni()) == 0)
yeni_plan(gorsel=range(NG)); z, d2 = acik(); z.kes = NG + 1; deg(z, d2)
kontrol("kontrol modu yarim degisimde yeni listeyi kullanmaz", kos(z, "kontrol", d2, "") == 1 and json.loads(Path(d2, "KONTROL.json").read_text())["kotu"] == ["gorsel_sira_alt", "yarim_degisim_yok"])
y_ = yeni_plan()
z, d2 = acik(); deg(z, d2); (D.PLAN_KOK / "dijital_ayniay.json").write_text(json.dumps(dict(E_, **y_), ensure_ascii=False), encoding="utf-8"); E_ = dict(E_, **y_); ESKI_ = tempfile.mkdtemp(); [Path(ESKI_, x.name).write_bytes(x.read_bytes()) for x in Path(YMEDYA).iterdir()]; y4 = yeni_plan(gorsel=[0], dosya=False); n2 = len(z.yazim); r = kos(z, "degistir", d2, D.CONFIRM_DEGISTIR, YMEDYA, ESKI_)
kontrol("degistir: bitmis degisimden sonra yeni liste sifirdan kosar", r == 0 and len(z.yazim) == n2 + TAM and bitti(z, y4))
# gorsel sayisi artar (10 -> 12): eskiler ustune yazilir, fazlasi sona eklenir
TAM_E = plan(); y12 = {k: v for k, v in yeni_plan().items() if k in ("gorseller", "dosyalar")}; EK = 2; E_ = plan(gorseller=TAM_E["gorseller"][:NG - EK]); y_ = yeni_plan(**y12)
SIRA12 = lambda z: [x["rank"] for x in z.ilan[YENI]["images"]] == list(range(1, NG + 1)) and len({x["listing_image_id"] for x in z.ilan[YENI]["images"]}) == NG          # noqa: E731
z, d2 = acik(); r = deg(z, d2)
kontrol(f"degistir +{EK} gorsel: PASS, {TAM} yazim, hepsi yeni ve sirada, taslak kalir", r == 0 and bitti(z, y_) and SIRA12(z) and len(z.yazim) == TAM and z.gets + len(z.yazim) <= D.istek_degistir(E_, y_) == D.ISTEK_DEGISTIR + EK * D.ISTEK_EK_GORSEL)
kontrol(f"degistir +{EK} gorsel: ikinci kosu, kontrol ve taslak modu yazmaz", deg(z, d2) == 0 and kos(z, "kontrol", d2, "") == 0 and "DUR" in str(kos(z, "taslak", d2)) and len(z.yazim) == TAM)
for kod, islendi in ((400, False), (409, False), (500, False), (500, True)):
    kotu = []
    for kes in range(1, TAM + 1):
        z, d2 = acik(); z.kes, z.kod, z.islendi = kes, kod, islendi; a = deg(z, d2); z.kes = None; ara = kos(z, "taslak", d2); b = deg(z, d2)
        if b != 0 or not bitti(z, y_) or not SIRA12(z) or (a != 0 and "yarim kalmis" not in str(ara)):
            kotu.append((kes, a, ara, b))
    kontrol(f"degistir +{EK} gorsel: {TAM} kesinti noktasi toparlanir, cift gorsel yok ({kod}, {'islendi' if islendi else 'islenmedi'}) {kotu[:2]}", not kotu)
for kes in (NG - EK + 1, NG):                                   # eklenen gorsel islendi, cevap yok, liste gec: beklenir, ikinci kez eklenmez
    for gec in (1, D.OKU_TUR - 1):
        z, d2 = acik(); z.kes, z.kod, z.islendi = kes, 500, True; deg(z, d2); z.kes = None; z.gecg = gec + 1; r = deg(z, d2)          # + 1: kosu basindaki kontrol okumasi
        kontrol(f"degistir +{EK} gorsel: {kes}. sira cevapsiz islendi, liste {gec} okuma gec -> cift gorsel yok", r == 0 and bitti(z, y_) and SIRA12(z))
z, d2 = acik(); z.kes, z.kod, z.islendi = NG - EK + 1, 500, True; deg(z, d2); z.kes = None; z.gecg = 10 ** 6; r = str(deg(z, d2))
z.gecg = 0
kontrol(f"degistir +{EK} gorsel: cevapsiz eklenen gorsel butun kosu boyunca gorunmeyip sonra ortaya cikarsa (cift gorsel) kontrol FAIL", len(z.ilan[YENI]["images"]) == NG + 1 and kos(z, "kontrol", d2, "") == 1)
z, d2 = acik(); z.post_ = z.post
def bayat_ek(*a, z=z, **k):                                     # her eklemeden sonra galeri birkac okuma eski gelir
    y = z.post_(*a, **k)
    if a[0].endswith("/images") and len(z.yazim) > NG - EK:
        z.gecg = 3
    return y
z.post = bayat_ek
kontrol(f"degistir +{EK} gorsel: her eklemeden sonra bayat okuma -> PASS, fazla yazim yok", deg(z, d2) == 0 and bitti(z, y_) and len(z.yazim) == TAM)
for ad, kes, boz, soz in (("araya yabanci gorsel eklenmis", 3, lambda R: R.append(dict(R[0], rank=len(R) + 1, listing_image_id=7)), "sira numaralari"), ("eklenen gorsel baskasiyla degismis", NG + 1, lambda R: R[-1].update(listing_image_id=7), "ne eski ne bizim"),
                          ("eklenen gorsel silinmis", NG + 1, lambda R: R.pop(), "sira numaralari"), ("cevapsiz sirada yabanci gorsel", NG - EK + 1, lambda R: R.append(dict(R[0], rank=len(R) + 1, listing_image_id=7, alt_text="z")), "ne eski ne bizim")):
    z, d2 = acik(); z.kes = kes; deg(z, d2); z.kes = None; boz(z.ilan[YENI]["images"]); n2 = len(z.yazim); r = str(deg(z, d2))
    kontrol(f"degistir +{EK} gorsel: yarida {ad} -> DUR, yazim yok", soz in r and len(z.yazim) == n2)
z, d2 = acik(); z.kota = D.istek_degistir(E_, y_) + E.KOTA_SINIRI - 1
kontrol(f"degistir +{EK} gorsel: kota esigi eklenen gorselle artar", "kalan kota" in str(deg(z, d2)) and not z.yazim)
z, d2 = acik(); z.post_ = z.post
def yanlis_ek(*a, z=z, **k):                                    # Etsy eklemeyi baska siraya koyarsa
    y = z.post_(*a, **k); R = z.ilan[YENI]["images"]
    if len(z.yazim) == NG - EK + 1:
        R.insert(0, R.pop()); [x.update(rank=i + 1) for i, x in enumerate(R)]
    return y
z.post = yanlis_ek
kontrol(f"degistir +{EK} gorsel: eklenen gorsel yanlis siraya duserse hemen DUR", "beklendigi gibi degismedi" in str(deg(z, d2)) and len(z.yazim) == NG - EK + 1)
z, d2 = acik(); assert deg(z, d2) == 0; z.ilan[YENI]["images"].pop()
kontrol(f"degistir +{EK} gorsel: bitince eksilen gorsel kontrolde FAIL", kos(z, "kontrol", d2, "") == 1)
yeni_plan(gorseller=y12["gorseller"][:NG - EK - 1]); z, d2 = acik()
kontrol("degistir: gorsel sayisi AZALIRSA yine DUR, yazim yok", "az olmamali" in str(deg(z, d2)) and not z.yazim)
yeni_plan(gorseller=[dict(y12["gorseller"][0], alt=f"a{i}") for i in range(21)]); z, d2 = acik()
kontrol("degistir: 20'den fazla gorsel -> DUR, istek yok", "plan hatali" in str(deg(z, d2)) and not z.yazim)
E_ = plan(); y_ = yeni_plan()
kontrol("degistir: silme izni silmeden sonra kapanir", _I.sil_izni is None and tut2 and not any(x.sil_izni for x in tut2)); D.Istemci = _I
plan()

# --- izin: yayin yolu yok
D.plan_kur("ayniay")
E.requests.request = E.requests.post = lambda *a, **k: (_ for _ in ()).throw(AssertionError("istek gitti"))
api = D.Istemci(Token()); api.lid = str(YENI)
try:
    api.yayin_izni = True; ok = False
except SystemExit:
    ok = not api.yayin_izni
kontrol("izin: yayin izni --mod yayin disinda acilamaz", ok)
for ad, f in {"yayin": lambda: api.patch(f"/shops/1/listings/{YENI}", {"state": "active"}), "metin guncelleme": lambda: api.patch(f"/shops/1/listings/{YENI}", {"title": "x"}), "put guncelleme": lambda: api.put(f"/shops/1/listings/{YENI}", {"state": "active"}),
              "baska ilana dosya": lambda: api.post_file("/shops/1/listings/5/files", files={}), "baska ilana gorsel": lambda: api.post_file("/shops/1/listings/5/images", files={}), "baska ilana ozellik": lambda: api.put("/shops/1/listings/5/properties/200", {}), "silme": lambda: api.delete(f"/listings/{YENI}"), "dosya silme": lambda: api.delete(f"/shops/1/listings/{YENI}/files/1"),
              "ikinci taslak": lambda: api.post("/shops/1/listings", {}), "envanter": lambda: api.put_json(f"/listings/{YENI}/inventory", {})}.items():
    try:
        f(); ok = False
    except SystemExit as e:
        ok = str(e.code).startswith("YASAK")
    kontrol(f"izin: {ad} engelli", ok)
kod = (BURASI / "dijital_ilan_ac.py").read_text(encoding="utf-8")
kontrol("kod: tek patch (yayin) ve tek delete (dosya) cagrisi", len(re.findall(r"\.patch\(", kod)) == 1 and not re.search(r"\"PUT\", f\"/shops/\{shop\}/listings/\{lid\}\"|A\.yayin\(|S\.taslak|S\.yayin", kod) and re.findall(r"\.delete\((.*?),", kod) == ['f"/shops/{shop}/listings/{lid}/files/{e[0]}"'])
api.sil_izni = 3
for ad, yol_ in {"baska dosya": f"/shops/1/listings/{YENI}/files/33", "baska ilan": "/shops/1/listings/5/files/3", "gorsel": f"/shops/1/listings/{YENI}/images/3", "ilan": f"/listings/{YENI}"}.items():
    try:
        api.delete(yol_); ok = False
    except SystemExit as e:
        ok = str(e.code).startswith("YASAK")
    kontrol(f"izin: silme izni acikken {ad} silinemez", ok)

print(f"\n{'FAIL ' + str(HATA) if HATA else 'HEPSI PASS'}")
sys.exit(1 if HATA else 0)
