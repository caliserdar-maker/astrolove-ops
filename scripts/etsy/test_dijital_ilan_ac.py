#!/usr/bin/env python3
"""dijital_ilan_ac testi: ag KAPALI, gercek istemci (etsy_common), sahte requests. Yanit / Token / kontrol test_ana_ilan_ac.py'den okunur.
Sahte Etsy: metinler HTML kodlu doner, taslaga updateListing yayina alir, dosya adi ve baytlar geri okunur. Kullanim: python3 scripts/etsy/test_dijital_ilan_ac.py"""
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
            assert alan == "image" and mime == "image/jpeg" and int(data["rank"]) == len(self.ilan[YENI]["images"]) + 1
            self.ilan[YENI]["images"].append(dict(listing_image_id=len(self.yazim), rank=int(data["rank"]), alt_text=html.escape(data["alt_text"]), full_width=2000, full_height=2000, ham=ham))
        elif yol.endswith("/files"):
            assert alan == "file" and mime == ("application/pdf" if ad.endswith(".pdf") else "application/zip") and data["name"] == ad and int(data["rank"]) == len(self.dosya[YENI]) + 1
            self.dosya[YENI].append(dict(listing_file_id=len(self.yazim), filename=ad, size_bytes=len(ham), filesize="1 KB", rank=int(data["rank"]) - 1 + self.taban, ham=ham))
        else:
            assert yol.endswith("/videos") and mime == "video/mp4"
            self.film.setdefault(YENI, []).append(dict(video_id=1))
        return self.y({}, self.kod if kes else 201)


def plan(**ek):
    """Gercek plan; yalniz dosya ozetleri ve boylari test dosyalarininki, ozellikler sahte kategoriden."""
    p = dict(copy.deepcopy(U), ozellikler=OZ_PLAN, bolum=BOLUM, gecici=False)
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


def kos(s, mod, d, confirm=D.CONFIRM):
    E.requests.request, E.requests.post, E.TokenStore = s.request, s.post, Token
    try:
        return D.main(["--urun", "ayniay", "--mod", mod, "--out", d, "--durum", str(Path(d, "DURUM.json")), "--medya", MEDYA, "--confirm", confirm])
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
s2 = Etsy_(); s2.request_ = s2.request
def yayinda(*a, **k):
    y = s2.request_(*a, **k)
    if a[0] == "POST":
        y._j["state"] = "active"
    return y
s2.request = yayinda
kontrol("taslak: ilan taslak donmezse baska yazim yok", "taslak degil" in str(kos(s2, "taslak", yeni())) and len(s2.yazim) == 1)
s2 = Etsy_(); s2.post_ = s2.post
def sonradan(*a, **k):
    y = s2.post_(*a, **k)
    if a[0].endswith("/files"):
        s2.ilan[YENI]["state"] = "active"
    return y
s2.post = sonradan
kontrol("taslak: ilk dosyadan sonra yayina gectiyse hemen DUR", "taslak degil" in str(kos(s2, "taslak", yeni())) and len(s2.yazim) == 1 + NG + 1)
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

# --- izin: yayin yolu yok
D.plan_kur("ayniay")
E.requests.request = E.requests.post = lambda *a, **k: (_ for _ in ()).throw(AssertionError("istek gitti"))
api = D.Istemci(Token()); api.lid = str(YENI)
try:
    api.yayin_izni = True; ok = False
except AttributeError:
    ok = True
kontrol("izin: yayin izni acilamaz", ok)
for ad, f in {"yayin": lambda: api.patch(f"/shops/1/listings/{YENI}", {"state": "active"}), "metin guncelleme": lambda: api.patch(f"/shops/1/listings/{YENI}", {"title": "x"}), "put guncelleme": lambda: api.put(f"/shops/1/listings/{YENI}", {"state": "active"}),
              "baska ilana dosya": lambda: api.post_file("/shops/1/listings/5/files", files={}), "baska ilana gorsel": lambda: api.post_file("/shops/1/listings/5/images", files={}), "baska ilana ozellik": lambda: api.put("/shops/1/listings/5/properties/200", {}), "silme": lambda: api.delete(f"/listings/{YENI}"), "dosya silme": lambda: api.delete(f"/shops/1/listings/{YENI}/files/1"),
              "ikinci taslak": lambda: api.post("/shops/1/listings", {}), "envanter": lambda: api.put_json(f"/listings/{YENI}/inventory", {})}.items():
    try:
        f(); ok = False
    except SystemExit as e:
        ok = str(e.code).startswith("YASAK")
    kontrol(f"izin: {ad} engelli", ok)
kod = (BURASI / "dijital_ilan_ac.py").read_text(encoding="utf-8")
kontrol("kod: patch / delete cagrisi yok", not re.search(r"\.patch\(|\"PATCH\"|\.delete\(|A\.yayin\(|S\.taslak", kod))

print(f"\n{'FAIL ' + str(HATA) if HATA else 'HEPSI PASS'}")
sys.exit(1 if HATA else 0)
