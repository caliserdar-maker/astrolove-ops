#!/usr/bin/env python3
"""magaza_bolum + bolum adi eslemesi testi: ag KAPALI, gercek istemci, sahte magaza. Kullanim: python3 scripts/etsy/test_magaza_bolum.py"""
from pathlib import Path

BURASI = Path(__file__).resolve().parent
_kaynak, _ayrac, _ = (BURASI / "test_ana_ilan_ac.py").read_text(encoding="utf-8").partition("\nclass Sahte:")
assert _ayrac, "test_ana_ilan_ac.py bicimi degismis"
exec(compile(_kaynak, "test_ana_ilan_ac.py", "exec"))          # noqa: S102  ag kapatma, Yanit, Token, kontrol
_k = kontrol
import dijital_ilan_ac as D  # noqa: E402
import magaza_bolum as K  # noqa: E402

M.time.sleep = K.time.sleep = lambda n: None


def kontrol(ad, ok, ayrinti=""):
    if not ok:
        print("  ayrinti:", ayrinti)
    _k(ad, ok)


# 1. bolum: aracin genel davranisi, 24 Ara'daki 15 adli listenin donmus kopyasiyla. 28 Ara'nin 20 adi (gercek liste, gercek canli hal) asagida.
GERCEK, _liste, _dokunulmaz = K.LISTE, K.liste, K.dokunulmaz
K.LISTE = BURASI / "testdata_magaza_bolumleri_15.json"
B = K.liste()
# canli magazanin 24 Ara 16:41 hali (kosu 51627051432): 14 bolum
ESKI = [("Any Two Signs Posters", 62207406), ("Couple Zodiac Posters", 60204164), ("2027 Calendars", 62117850), ("Date Night & Games", 62207404), ("Love Notes & Keepsakes", 62220289), ("Wedding & Anniversary", 62207402), ("Birth Charts & Astrology", 62220287),
        ("Planners & Journals", 62220291), ("Moon, Stars & Eclipses", 62207400), ("Funny Zodiac Gifts", 62207408), ("Pet Zodiac Posters", 62220293), ("Single Zodiac Posters", 62121264), ("Printable Couple Posters", 59765723), ("Printable Zodiac Posters", 62121262)]
HEDEF = {i: b["ad"] for b in B for i in b.get("ilanlar", [])}
B = copy.deepcopy(B); K.liste = lambda: B          # planlardaki bolum_yeni sahte magazanin numaralarina gore verilir
PLANDA = {}
_pb = K.plan_bolumu; K.plan_bolumu = lambda B_, l: (lambda p: p and (p[0], PLANDA.get(p[0])))(_pb(B_, l))
AY = "4644914150"          # pilot: Aslan dijital
SET = ["4647046047", "4647261837", "4647162792"]
TEK = [i for i in HEDEF if i.startswith("4644")]
YERINDE = ["4647765248", "4647639934"]          # Ay Posteri, Merkur: bolumu degismez
TASI = SET + TEK
CANLI = TASI + YERINDE
YER = {**dict.fromkeys(SET, 62207406), **dict.fromkeys(TEK, 62121262), "4647765248": 62117850, "4647639934": 62207408}


DOK = ["Zodiac Acrylic Plaques", "Zodiac Glass Plaques", "Dolgu 1", "Dolgu 2"]
K.dokunulmaz = lambda: set(DOK)


class Magaza:
    def __init__(self, kota=5000, bolum=ESKI, yayinda=CANLI, boz=None, kes=None, sayi=0, yut=False, fazla=(), eksik=0, donuk=None, silik=None, ret=None, sonda=False, karistir=False):
        self.sonda, self.karistir = sonda, karistir
        self.eksik = eksik; self.donuk, self.silik, self.ret, self.okundu = donuk, silik, ret, {}
        self.S = [dict(shop_section_id=n, title=html.escape(a), rank=i) for i, (a, n) in enumerate(bolum)]
        self.L = {i: dict(listing_id=int(i), state="active" if i in yayinda else "draft", shop_section_id=YER.get(i, 59765723), title="t" + i, description="d", views=1, price=dict(amount=1)) for i in HEDEF}
        self.kota, self.boz, self.kes, self.sayi, self.yut, self.fazla, self.yazim = kota, boz, kes, sayi, yut, list(fazla), []

    def request(self, method, url, params=None, data=None, json=None, headers=None, timeout=None):
        yol, y = url.replace(E.API, ""), lambda j, k=200: Yanit(j, self.kota, k)
        if method == "GET":
            if yol == "/shops/1/sections":
                return y(dict(count=len(self.S) + self.sayi, results=[dict(x, active_listing_count=sum(l["state"] == "active" and l["shop_section_id"] == x["shop_section_id"] for l in [*self.L.values(), *self.fazla])) for x in self.S]))
            if yol == "/shops/1/shop-sections/listings":
                r = [x for x in [*self.L.values(), *self.fazla] if x["shop_section_id"] == params["shop_section_ids"]]
                return y(dict(count=len(r) + self.eksik, results=r[params["offset"]:params["offset"] + 100]))
            i = re.fullmatch(r"/listings/(\d+)", yol).group(1)
            self.okundu[i] = self.okundu.get(i, 0) + 1
            if i == self.silik:
                return y({}, 404)
            if i == self.donuk and self.okundu[i] == 2:          # plan okumasindan sonra taslaga dondu
                self.L[i]["state"] = "draft"
            return y(dict(self.L[i]))
        self.yazim.append((method, yol, data))
        if self.ret and self.ret in str(data):
            return y({}, 400)
        if self.kes == len(self.yazim):
            return y({}, 500)
        if self.yut:
            return y({})
        if method == "PUT":
            next(x for x in self.S if x["shop_section_id"] == int(re.fullmatch(r"/shops/1/sections/(\d+)", yol).group(1)))["title"] = html.escape(data["title"])
            if self.karistir:          # Etsy adi degisen bolumu sona atarsa
                next(x for x in self.S if x["shop_section_id"] == int(yol.rsplit("/", 1)[1]))["rank"] = 99
        elif method == "POST":
            assert yol == "/shops/1/sections" and set(data) == {"title"}
            self.S.append(dict(shop_section_id=100 + len(self.S), title=html.escape(data["title"]), rank=len(self.S)))
        else:
            i = re.fullmatch(r"/shops/1/listings/(\d+)", yol).group(1)
            assert method == "PATCH" and set(data) == {"shop_section_id"} and self.L[i]["state"] == "active", (yol, data)
            if self.sonda:          # ilan yazimi sirasinda baska biri bolum adini geri cevirdi
                next(x for x in self.S if x["shop_section_id"] == 62207408)["title"] = "Funny Zodiac Gifts"
            self.L[i].update(data, views=9, **(self.boz or {}))
        return y({})

    def ad(self):
        return {html.unescape(x["title"]): x["shop_section_id"] for x in self.S}


def kos(s, mod, ilan="hepsi", confirm=K.CONFIRM, liste="guncel"):
    d, once_ = tempfile.mkdtemp(), K.LISTE
    E.requests.request, E.TokenStore = s.request, Token
    try:
        r = K.main(["--mod", mod, "--confirm", confirm, "--ilan", ilan, "--out", d, "--liste", liste])
    except SystemExit as e:
        r = str(e.code)
    K.LISTE = once_
    return r, {p.name: json.loads(p.read_text()) for p in Path(d).iterdir()}


s = Magaza(); r, c = kos(s, "kuru", "", "")
P_ = c.get("PLAN.json", {})
kontrol("kuru: yazim yok; 9 ad, 3 yeni, 15 tasima (3 poster + 12 tek burc dijital), taslaklar bekler", r == 0 and not s.yazim and len(P_["ad_degisecek"]) == 9 and P_["acilacak"] == ["Playing & Question Cards", "Greeting Cards & Tags", "Phone Wallpapers"]
        and len(TEK) == 12 and sorted(P_["tasinacak"]) == sorted(TASI) and len(P_["yayinda_degil"]) == len(HEDEF) - 17 and not P_["listede_olmayan"], (r, P_))
r, c = kos(s, "yaz", SET[0])
kontrol("basili ilan: numara planda yokken tasinmaz, hicbir sey yazilmaz", "bolum_yeni" in str(r) and not s.yazim, r)
kontrol("hepsi: ayni", "bolum_yeni" in str(kos(s, "yaz")[0]) and not s.yazim)
r, c = kos(s, "yaz", AY)
YENI15 = {b["ad"] for b in B}
kontrol("pilot: 15 bolum + bosalacak 2, numaralar ayni, YALNIZ pilot tasindi; en uzun ad ilk", r == 0 and set(s.ad()) == YENI15 | {"Any Two Signs Posters", "Printable Zodiac Posters"} and all(s.ad()[b["ad"]] == b["no"] for b in B if b.get("no"))
        and [y for m, y, _ in s.yazim if m == "PATCH"] == [f"/shops/1/listings/{AY}"] and s.L[AY]["shop_section_id"] == 59765723 and s.yazim[0][2] == {"title": "Playing & Question Cards"}
        and [m for m, *_ in s.yazim] == ["POST"] * 3 + ["PUT"] * 9 + ["PATCH"], (r, s.yazim))
e2 = [*ESKI, ("Zodiac Acrylic Plaques", 14), ("Zodiac Glass Plaques", 15)]
x = Magaza(bolum=e2); r, c = kos(x, "yaz", AY)
kontrol("eski plaket bolumleri (yayinda ilan yok) durdurmaz ve degismez; 19 bolum", r == 0 and len(x.ad()) == 19 and x.ad()["Zodiac Acrylic Plaques"] == 14 and x.ad()["Zodiac Glass Plaques"] == 15 and len(x.yazim) == 13, (r, x.yazim))
x = Magaza(bolum=e2, fazla=[dict(listing_id=7, state="active", title="Plaket", shop_section_id=14)]); kontrol("plaket bolumunde yayinda ilan varsa DUR", "listede olmayan bolum" in str(kos(x, "yaz", AY)[0]) and not x.yazim)
PLANDA.update(ana_ilan=62207406, set_ikili=60204164, set_uclu=60204164)
kontrol("planlardan biri yanlis (eski) numara: hicbiri tasinmaz", "ana_ilan.json" in str(kos(s, "yaz")[0]) and len(s.yazim) == 13)
PLANDA["ana_ilan"] = 60204164
r, c = kos(s, "yaz")
kontrol("hepsi: kalan 14 tasindi; taslaklara, yerinde duranlara ve bolumlere dokunulmadi; bosalan 2 bolum bos", r == 0 and len(s.yazim) == 27 and all(s.L[i]["shop_section_id"] == s.ad()[HEDEF[i]] for i in CANLI)
        and all(L["shop_section_id"] == 59765723 for i, L in s.L.items() if i not in CANLI) and not [1 for L in s.L.values() if L["shop_section_id"] in (62207406, 62121262)], r)
r, c = kos(s, "yaz")
kontrol("yeniden kosu: yazacak bir sey yok", r == 0 and len(s.yazim) == 27)
s.L["4647847063"].update(state="active", shop_section_id=62207400); r, c = kos(s, "yaz")
kontrol("eski bolume acilmis taslak (Venus Gulu) yayina girince kendi bolumune tasinir", r == 0 and len(s.yazim) == 28 and s.L["4647847063"]["shop_section_id"] == s.ad()["Digital Posters"])
s.L["4647289776"].update(state="active", shop_section_id=60204164); r, _ = kos(s, "yaz")
kontrol("kedi yayina girdi: numarasi plana yazilmadan tasinmaz", "set_kedi" in str(r) and len(s.yazim) == 28)
s = Magaza(donuk=AY); r, _ = kos(s, "yaz", AY)
kontrol("ilan yazimdan hemen once taslaga dondu -> DUR, ilana HIC yazilmaz", "yayinda degil (draft)" in str(r) and not [1 for m, *_ in s.yazim if m == "PATCH"], (r, s.yazim))
s = Magaza(silik="4647651546"); r, c = kos(s, "kuru")
kontrol("bulunamayan ilan pilot olamaz", str(kos(Magaza(silik=AY), "yaz", AY)[0]).startswith("DUR"))
kontrol("silinmis taslak kuru kosuyu durdurmaz", r == 0 and c["PLAN.json"]["yayinda_degil"]["4647651546"] == "yok", r)
s = Magaza(ret="Playing"); r, _ = kos(s, "yaz", AY)
kontrol("Etsy en uzun adi reddederse baska hicbir sey degismez", r != 0 and set(s.ad()) == {a for a, _ in ESKI} and len(s.yazim) == 1, r)
for ad, s, bekle, n in (("confirm yanlis", Magaza(), "--confirm", 0), ("listede olmayan ilan", Magaza(), "--ilan", 0), ("ilan bos", Magaza(), "--ilan", 0), ("taslak no", Magaza(), "tasinacaklar arasinda degil", 0), ("kota az", Magaza(kota=90), "kota", 0), ("kesik bolum listesi", Magaza(sayi=1), "kesik", 0),
                        ("bilinmeyen bolum", Magaza(bolum=[*ESKI, ("Mugs", 9)]), "listede olmayan bolum", 0), ("eski ve yeni ad birlikte", Magaza(bolum=[*ESKI, ("2027 Couple Calendars", 9)]), "hem eski hem yeni", 0),
                        ("sinir 20 asilir", Magaza(bolum=[*ESKI, *[(a, 20 + i) for i, a in enumerate(DOK)]]), "sinir asilir", 0), ("eski adi olmayan bolum yok", Magaza(bolum=[x for x in ESKI if x[0] != "Pet Zodiac Posters"]), "bolum bulunamadi: ['Pet", 0), ("bolum sonda kayboldu", Magaza(sonda=True), "bolumler plandaki gibi degil", 13),
                        ("bolum eksik", Magaza(bolum=ESKI[:1] + ESKI[2:]), "bulunamadi", 0), ("bolum no farkli", Magaza(bolum=[ESKI[0], ("Couple Zodiac Posters", 5), *ESKI[2:]]), "bolum no", 0), ("bosalan bolum no farkli", Magaza(bolum=[("Any Two Signs Posters", 5), *ESKI[1:]]), "bolum no", 0),
                        ("ayni adli iki bolum", Magaza(bolum=[*ESKI, ("Couple Zodiac Posters", 9)]), "ayni adli", 0), ("kesik ilan listesi", Magaza(eksik=3), "listesi kesik", 0), ("yazim islenmedi", Magaza(yut=True), "geri okunmadi", 1),
                        ("ilanin basligi degisti", Magaza(boz=dict(title="x")), "degisen baska alan ['title']", 13), ("ilan yayindan dustu", Magaza(boz=dict(state="inactive")), "['state']", 13)):
    r, _ = kos(s, "yaz", {"listede olmayan ilan": "123", "ilan bos": "", "taslak no": "4647651546"}.get(ad, AY), "x" if ad == "confirm yanlis" else K.CONFIRM)
    kontrol(f"yaz: {ad} -> DUR", str(r).startswith("DUR") and bekle in str(r) and len(s.yazim) == n, (r, len(s.yazim)))
s = Magaza(kes=8); r, _ = kos(s, "yaz", AY); n = len(s.yazim); s.kes = None; r2, _ = kos(s, "yaz", AY)
kontrol("kesinti: tek gonderim, sonraki kosu kaldigi yerden bitirir, cift bolum yok", r != 0 and n == 8 and r2 == 0 and len(s.S) == 17, (r, n, r2, len(s.S)))
s = Magaza(fazla=[dict(listing_id=5, state="active", title="Unutulan", shop_section_id=59765723)]); r, c = kos(s, "kuru")
kontrol("kuru: listede olmayan yayindaki dijital ilan uyarilir", r == 0 and c["PLAN.json"]["listede_olmayan"] == [["5", "Unutulan"]])
s = Magaza(fazla=[dict(listing_id=6, state="active", title="Kedi", shop_section_id=60204164)]); r, c = kos(s, "kuru")
kontrol("kuru: basili bolumde de uyarir", ["6", "Kedi"] in c["PLAN.json"]["listede_olmayan"])
fz = lambda n, no: [dict(listing_id=900 + i, state="active", title="Tek", shop_section_id=no) for i in range(n)]     # noqa: E731
kontrol("kuru: bosalan bolumde listede olmayan ilan uyarilir (yoksa bolum bos kalmaz)", len(kos(Magaza(fazla=fz(1, 62121262)), "kuru")[1]["PLAN.json"]["listede_olmayan"]) == 1 and len(kos(Magaza(fazla=fz(1, 62207406)), "kuru")[1]["PLAN.json"]["listede_olmayan"]) == 1)
kontrol("kuru: 12 tek burc posteri normal, 13. ilan uyari", kos(Magaza(fazla=[dict(listing_id=4645346526, state="active", title="Koc", shop_section_id=62121264)]), "kuru")[1]["PLAN.json"]["listede_olmayan"] == [] and len(kos(Magaza(fazla=fz(1, 62121264)), "kuru")[1]["PLAN.json"]["listede_olmayan"]) == 1)
kontrol("kuru: 100'den fazla ilan sayfa sayfa okunur", len(kos(Magaza(fazla=fz(130, 59765723)), "kuru")[1]["PLAN.json"]["listede_olmayan"]) == 130)
with tempfile.TemporaryDirectory() as t_:          # gercek plan_bolumu, gercek alan
    asil, K.LISTE = K.LISTE, Path(t_, "x.json"); Path(t_, "ana_ilan.json").write_text('{"bolum": 5, "bolum_yeni": 6}')
    kontrol("plan_bolumu bolum_yeni alanini okur; dijital ilanda None", _pb(B, SET[0]) == ("ana_ilan", 6) and _pb(B, AY) is None); K.LISTE = asil
api = K.Istemci(Token())
E.requests.request = Magaza().request; api.yaz("PUT", "/shops/1/sections/62207406", {"title": "x"})
kontrol("izin yazimdan sonra kapanir", api.izin is None)
for m_, y_ in (("PATCH", "/shops/1/listings/5"), ("DELETE", "/shops/1/sections/9"), ("POST", "/shops/1/sections"), ("PUT", "/shops/1/sections/9")):
    try:
        api._call(m_, y_, data={"title": "x"}); ok = False
    except SystemExit as e:
        ok = str(e.code).startswith("YASAK")
    kontrol(f"izin: {m_} {y_} YASAK", ok)

# ================================================ 28 Ara 2026: 20 ad, gercek liste ve gercek canli hal
K.LISTE, K.liste, K.dokunulmaz, K.plan_bolumu = GERCEK, _liste, _dokunulmaz, _pb
CANLI28 = json.loads((BURASI / "testdata_magaza_canli_20261228.json").read_text(encoding="utf-8"))
ONAYLI = ["Printed Couple Posters", "Printed Zodiac Posters", "Digital Posters", "2027 Calendars", "Long Distance Love Set", "Eclipse Guides", "Funny Gifts & Door Signs", "Couple Games", "Date Night Cards", "Venus & Mars Signs",
          "Draw Your Constellation", "Venus Rose Posters", "Our Chord: MP3 & Poster", "Love Countdowns", "Full Moon Letters", "Zodiac Wedding Toasts", "Bridal Shower Games", "Zodiac Gift Tags", "Couple Phone Wallpapers", "Cat & Dog Posters"]
B = K.liste()
HEDEF = {i: b["ad"] for b in B for i in b.get("ilanlar", [])}
kontrol("Serdar'in onayladigi 20 ad, eksik ve fazla yok; hepsi en cok 24 karakter", sorted(ONAYLI) == sorted(b["ad"] for b in B) and len(B) == 20 and max(len(a) for a in ONAYLI) <= 24, [b["ad"] for b in B])


def magaza28(**kw):
    s = Magaza(**kw)
    s.S = [dict(x, title=html.escape(x["title"])) for x in copy.deepcopy(CANLI28["bolumler"])]
    s.L = {i: dict(listing_id=int(i), state=d, shop_section_id=n, title="t" + i, description="d", views=1, price=dict(amount=1)) for i, (d, n) in CANLI28["ilanlar"].items()}
    return s


sira = [x["shop_section_id"] for x in sorted(CANLI28["bolumler"], key=lambda x: x["rank"])]
kontrol("liste sirasi = magazanin bugunku sirasi (panelde suruklemek gerekmez); yalniz yeni bolum sonda", [b.get("no") for b in B] == [*sira, None])
s = magaza28(); r, c = kos(s, "kuru", "", ""); P28 = c.get("PLAN.json", {})
kontrol("20 ad kuru: yazim yok; 17 ad degisir, 1 bolum acilir, HICBIR ilan tasinmaz, unutulan yok", r == 0 and not s.yazim and len(P28["ad_degisecek"]) == 17 and P28["acilacak"] == ["Zodiac Gift Tags"] and P28["tasinacak"] == {} and not P28["listede_olmayan"], (r, P28))
once = copy.deepcopy(s.L); r, c = kos(s, "yaz")
kontrol("20 ad yaz: 1 POST + 17 PUT, ilana HIC yazilmaz; ilk yazim musteriye gorunmeyen iki noktali ad, gorunen bolumler en son", r == 0 and [m for m, *_ in s.yazim] == ["PUT", "POST"] + ["PUT"] * 16 and s.L == once and s.yazim[0][2]["title"] == "Our Chord: MP3 & Poster"
        and {x[2]["title"] for x in s.yazim[-4:]} == {"Printed Couple Posters", "Long Distance Love Set", "Eclipse Guides", "Funny Gifts & Door Signs"}, (r, s.yazim))
kontrol("20 ad yaz: canlida tam onayli 20 ad, eski 19 numara ayni", sorted(s.ad()) == sorted(ONAYLI) and [x["shop_section_id"] for x in s.S][:19] == [x["shop_section_id"] for x in CANLI28["bolumler"]] and all(s.ad()[b["ad"]] == b["no"] for b in B if b.get("no")))
yer = lambda i: next(a for a, n in s.ad().items() if n == s.L[i]["shop_section_id"])     # noqa: E731
kontrol("yayindaki her yeni urun kendi adli bolumunde", {i: yer(i) for i in ("4647267092", "4647667842", "4647291324", "4647639934", "4647765248", "4647046047")} == {"4647267092": "Long Distance Love Set", "4647667842": "Eclipse Guides",
        "4647291324": "Funny Gifts & Door Signs", "4647639934": "Funny Gifts & Door Signs", "4647765248": "2027 Calendars", "4647046047": "Printed Couple Posters"})
n = len(s.yazim); r, _ = kos(s, "yaz"); kontrol("20 ad yeniden kosu: yazacak bir sey yok", r == 0 and len(s.yazim) == n)
for i in [i for i, L in s.L.items() if L["state"] == "draft"]:          # her taslak sirayla yayina girer, tek kosu hepsini yerine tasir
    s.L[i]["state"] = "active"
r, _ = kos(s, "yaz"); kontrol("taslaklar yayina girince hepsi kendi adli bolumune tasinir", r == 0 and all(yer(i) == HEDEF[i] for i in HEDEF), (r, {i: yer(i) for i in HEDEF if yer(i) != HEDEF[i]}))
yalniz = [a for a in ONAYLI if a not in ("Printed Couple Posters", "Printed Zodiac Posters", "Digital Posters", "2027 Calendars", "Funny Gifts & Door Signs", "Cat & Dog Posters")]
kontrol("her yeni urunun bolumunde baska urun yok", all(list(HEDEF.values()).count(a) == 1 for a in yalniz))
for ad_, no_ in (("Zodiac Glass Plaques", 61978701), ("Printable Zodiac Posters", 62121262), ("Bos bir oyun bolumu", 62207404), ("Aynı Ay'in bolumu", 62220289)):
    x = magaza28(fazla=[dict(listing_id=8, state="active", title="Yabanci", shop_section_id=no_)]); r, _ = kos(x, "yaz"); r2, c2 = kos(x, "kuru")
    kontrol(f"{ad_}: listemizde olmayan yayindaki ilan varsa DUR, hicbir sey yazilmaz; kuru yalniz uyarir", "beklenmeyen yayindaki ilan" in str(r) and not x.yazim and r2 == 0 and len(c2["PLAN.json"]["sayim_farki"]) == 1, r)
x = magaza28(); [kos(x, "yaz")]; x.fazla.append(dict(listing_id=8, state="active", title="Plaket", shop_section_id=61978701)); n = len(x.yazim); r, _ = kos(x, "yaz")
kontrol("ad degistikten SONRA da ayni koruma (yanlislikla yayina giren plaket)", "beklenmeyen yayindaki ilan" in str(r) and len(x.yazim) == n, r)
x = magaza28(karistir=True); r, _ = kos(x, "yaz"); kontrol("ad degisince sira bozulursa ilk (gorunmeyen) yazimda DUR", "DEGISTI" in str(r) and len(x.yazim) == 1, (r, x.yazim))
x = magaza28(); [x.L[i_].update(state="active") for i_ in ("4647300326", "4647668990", "4647633091")]; r, _ = kos(x, "yaz"); yx = {html.unescape(q["title"]): q["shop_section_id"] for q in x.S}
kontrol("bugun yayina giren uc urun ayni kosuda kendi bolumune tasinir, baska ilana yazilmaz", r == 0 and sorted(y.rsplit("/", 1)[1] for m, y, _ in x.yazim if m == "PATCH") == ["4647300326", "4647633091", "4647668990"]
        and [x.L[i_]["shop_section_id"] for i_ in ("4647300326", "4647668990", "4647633091")] == [yx["Venus & Mars Signs"], yx["Draw Your Constellation"], yx["Funny Gifts & Door Signs"]], (r, x.yazim))
x = magaza28(ret="Our Chord"); r, _ = kos(x, "yaz"); kontrol("Etsy iki noktali adi reddederse eski adlarin hicbiri degismez", r != 0 and [m for m, *_ in x.yazim] == ["PUT"] and set(a["title"] for a in CANLI28["bolumler"]) == set(x.ad()), (r, x.yazim))
x = magaza28(kes=9); r, _ = kos(x, "yaz"); x.kes = None; r2, _ = kos(x, "yaz"); kontrol("20 ad kesinti: sonraki kosu kaldigi yerden bitirir, cift bolum yok", r != 0 and r2 == 0 and sorted(x.ad()) == sorted(ONAYLI) and len(x.S) == 20, (r, r2))
# geri alma: canli liste dosyasi degismeden, is akisindaki yolla (--liste geri)
eski28 = {x["title"]: x["shop_section_id"] for x in CANLI28["bolumler"]}; etiketsiz = lambda s: {a: v for a, v in s.ad().items() if a != "Zodiac Gift Tags"}     # noqa: E731
s = magaza28(); kos(s, "yaz"); once = copy.deepcopy(s.L); n = len(s.yazim); r, _ = kos(s, "yaz", liste="geri")
kontrol("geri alma: 28 Ara'daki 19 ad ayni numaralarla geri gelir, ilana yazilmaz; yeni bolum bos kalir", r == 0 and etiketsiz(s) == eski28 and s.L == once and [m for m, *_ in s.yazim[n:]] == ["PUT"] * 17, (r, s.ad()))
s = magaza28(kes=9); kos(s, "yaz"); s.kes = None; r, _ = kos(s, "yaz", liste="geri"); kontrol("yarida kalan yazim da geri alinir", r == 0 and etiketsiz(s) == eski28, r)
s = magaza28(); r, _ = kos(s, "yaz", liste="geri"); kontrol("geri listesi hic degismemis magazada bir sey yazmaz, bolum acmaz", r == 0 and not s.yazim and s.ad() == eski28, (r, s.yazim))
s = magaza28(); [L.update(state="active") for L in s.L.values()]; r0, _ = kos(s, "yaz"); r, _ = kos(s, "yaz", liste="geri")
kontrol("butun urunler yayindayken de geri alinir: adlar eski, hicbir ilan plaket bolumunde kalmaz", r0 == r == 0 and etiketsiz(s) == eski28 and not [1 for L in s.L.values() if L["shop_section_id"] in (61978701, 61962604)], (r0, r))
UC = {"4647300326": "Birth Chart Reports", "4647668990": "Stargazing Maps & Guides", "4647633091": "Joke Gifts to Print"}          # 28 Ara 14:23'te Digital Posters'ta yayina girdi
s = magaza28(); [s.L[i_].update(state="active") for i_ in UC]; r1, _ = kos(s, "yaz", "4647300326"); p1 = [y.rsplit("/", 1)[1] for m, y, _ in s.yazim if m == "PATCH"]; r2, _ = kos(s, "yaz"); r3, _ = kos(s, "yaz", liste="geri")
kontrol("pilot (tek ilan), kalan ikisi, sonra geri alma: uc ilan Digital Posters'a degil 24 Ara'da onaylanan 15 adli listedeki bolumune doner", r1 == r2 == r3 == 0 and p1 == ["4647300326"] and etiketsiz(s) == eski28 and {i_: next(a for a, n_ in s.ad().items() if n_ == s.L[i_]["shop_section_id"]) for i_ in UC} == UC, (r1, r2, r3, p1))
GERI = json.loads((BURASI / K.LISTELER["geri"]).read_text(encoding="utf-8"))
kontrol("geri listesi ayni ilanlari ve ayni bolumleri tanir", {i for b in GERI["bolumler"] for i in b.get("ilanlar", [])} == set(HEDEF) and {b.get("no") for b in GERI["bolumler"]} == {b.get("no") for b in B})
isakis = (BURASI.parents[1] / ".github/workflows/magaza-bolum.yml").read_text(encoding="utf-8")
kontrol("is akisi: liste girdisi betikteki adlarla ayni ve betige gider", f"options: [{', '.join(K.LISTELER)}], default: guncel" in isakis and '--liste "$LISTE"' in isakis)

# ------------------------------------------------ taslak / yayin araci: ad degismeden once ve sonra
P = dict(bolum="Couple Printable Art", urun="merkur")


def dur_mu(P_, b):
    try:
        D.bolum_sec(P_, b)
    except SystemExit as e:
        return str(e.code).startswith("DUR")
    return False


J20 = {b["ad"]: b.get("no") or 999 for b in B}
kabul = lambda u, bolum, j: D.bolum_sec(dict(bolum=bolum, urun=u), j)     # noqa: E731
kontrol("ad degismeden once ve sonra ayni numara", kabul("merkur", "Couple Printable Art", eski28) == kabul("merkur", "Couple Printable Art", J20) == (62207408, (59765723, 62207408)))
kontrol("bolumu henuz acilmamis urun (hediye etiketi) Digital Posters'a; acilinca kendi bolumune", kabul("bakim", "Couple Printable Art", eski28)[0] == 59765723 and kabul("bakim", "Couple Printable Art", J20)[0] == 999)
kontrol("takvim: ayni numara", kabul("takvim", "2027 Couple Calendars", eski28) == kabul("takvim", "2027 Couple Calendars", J20) == (62117850, (62117850, 62117850)))
kontrol("20 bolumde yeri olmayan plan baska urunun bolumune degil Digital Posters'a acilir", all(D.bolum_sec(dict(json.loads((BURASI / f"dijital_{u}.json").read_text(encoding="utf-8")), urun=u), J20)[0] == 59765723 for u in json.loads(GERCEK.read_text(encoding="utf-8"))["yersiz"]))
kontrol("bolum yok / iki ad birlikte -> DUR", dur_mu(P, {"Baska": 1, "Funny Gifts & Door Signs": 77}) and dur_mu(P, {"Couple Printable Art": 11, "Digital Posters": 12}))
# Etsy'deki her dijital ilanin / taslagin bugunku yeri, ad degisiminden once ve sonra kontrolden gecer
PLAN_NO = {b["planlar"][0]: b["ilanlar"][0] for b in B if len(b.get("planlar", [])) == 1 and len(b.get("ilanlar", [])) == 1} | dict(baris="4647291324", kapiaskisi="4647633091", merkur="4647639934", ayposteri="4647765248", gokmetro="4647835004", onikiev="4647666036", bulusma="4647292832")
bak = {(u, ad_): CANLI28["ilanlar"][i][1] in D.bolum_sec(dict(json.loads((BURASI / f"dijital_{u}.json").read_text(encoding="utf-8")), urun=u), j)[1] for u, i in PLAN_NO.items() for ad_, j in (("once", eski28), ("sonra", J20))}
kontrol("Etsy'deki 19 dijital urunun bugunku bolumu kabul", len(PLAN_NO) == 19 and all(bak.values()), (len(PLAN_NO), [k for k, v in bak.items() if not v]))
kontrol("kedi / kopek plani Cat & Dog Posters numarasini tasir", all(json.loads((BURASI / f"{u}.json").read_text(encoding="utf-8"))["bolum_yeni"] == J20["Cat & Dog Posters"] for u in ("set_kedi", "set_kopek")))

# ------------------------------------------------ her urunun bir bolumu var
plan = K.planlar()
liste = [u for b in B for u in b.get("planlar", [])]
kontrol("yersiz listesindeki her planin gercekten bolumu yok", set(json.loads(GERCEK.read_text(encoding="utf-8"))["yersiz"]) <= set(K.plansiz()), K.plansiz())
kontrol("listede olmayan plan ve tekrar yok", len(liste) == len(set(liste)) and not set(liste) - plan, sorted(set(liste) - plan))
if K.plansiz():          # yeni urun planini ekleyen oturumun CI'ini dusurmez; kuru kosu ve taslak araci da ayni uyariyi verir
    print(f"::warning::bolumu secilmemis plan {K.plansiz()}: magaza_bolumleri.json'a eklenmeli (o zamana kadar eski bolume acilir)")
eskiler = {a for b in [*B, *K.bosalan()] for a in K.adlar(b)}
kontrol("her dijital planin bolum adi canliya eslenir", all(json.loads((BURASI / f"dijital_{u}.json").read_text(encoding="utf-8"))["bolum"] in eskiler for u in D.URUNLER))
print(f"\n{'FAIL ' + str(HATA) if HATA else 'HEPSI PASS'}")
sys.exit(1 if HATA else 0)
