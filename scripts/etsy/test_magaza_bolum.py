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


B = K.liste()
ESKI = [("Couple Printable Art", 11), ("Couple Wall Art", 60204164), ("2027 Couple Calendars", 62117850), ("Single Zodiac Printable", 12), ("Single Zodiac Art", 13)]
HEDEF = {i: b["ad"] for b in B for i in b.get("ilanlar", [])}
B = copy.deepcopy(B); K.liste = lambda: B          # planlardaki bolum_yeni sahte magazanin numaralarina gore verilir
PLANDA = {}
_pb = K.plan_bolumu; K.plan_bolumu = lambda B_, l: (lambda p: p and (p[0], PLANDA.get(p[0])))(_pb(B_, l))
AY = "4647765248"
CANLI = ["4647046047", "4647261837", "4647162792", "4647765248"]


class Magaza:
    def __init__(self, kota=5000, bolum=ESKI, yayinda=CANLI, boz=None, kes=None, sayi=0, yut=False, fazla=(), eksik=0, donuk=None, silik=None, ret=None):
        self.eksik = eksik; self.donuk, self.silik, self.ret, self.okundu = donuk, silik, ret, {}
        self.S = [dict(shop_section_id=n, title=html.escape(a), rank=i, active_listing_count=1) for i, (a, n) in enumerate(bolum)]
        self.L = {i: dict(listing_id=int(i), state="active" if i in yayinda else "draft", shop_section_id=11 if i == "4647765248" or i not in CANLI else 60204164, title="t" + i, description="d", views=1, price=dict(amount=1)) for i in HEDEF}
        self.kota, self.boz, self.kes, self.sayi, self.yut, self.fazla, self.yazim = kota, boz, kes, sayi, yut, list(fazla), []

    def request(self, method, url, params=None, data=None, json=None, headers=None, timeout=None):
        yol, y = url.replace(E.API, ""), lambda j, k=200: Yanit(j, self.kota, k)
        if method == "GET":
            if yol == "/shops/1/sections":
                return y(dict(count=len(self.S) + self.sayi, results=[dict(x) for x in self.S]))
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
        elif method == "POST":
            assert yol == "/shops/1/sections" and set(data) == {"title"}
            self.S.append(dict(shop_section_id=100 + len(self.S), title=html.escape(data["title"]), rank=len(self.S)))
        else:
            i = re.fullmatch(r"/shops/1/listings/(\d+)", yol).group(1)
            assert method == "PATCH" and set(data) == {"shop_section_id"} and self.L[i]["state"] == "active", (yol, data)
            self.L[i].update(data, views=9, **(self.boz or {}))
        return y({})

    def ad(self):
        return {html.unescape(x["title"]): x["shop_section_id"] for x in self.S}


def kos(s, mod, ilan="hepsi", confirm=K.CONFIRM):
    d = tempfile.mkdtemp()
    E.requests.request, E.TokenStore = s.request, Token
    try:
        r = K.main(["--mod", mod, "--confirm", confirm, "--ilan", ilan, "--out", d])
    except SystemExit as e:
        r = str(e.code)
    return r, {p.name: json.loads(p.read_text()) for p in Path(d).iterdir()}


s = Magaza(); r, c = kos(s, "kuru", "", "")
kontrol("kuru: yazim yok; 5 ad, 9 yeni, 4 tasima, taslaklar bekler", r == 0 and not s.yazim and len(c["PLAN.json"]["ad_degisecek"]) == 5 and len(c["PLAN.json"]["acilacak"]) == 9
        and sorted(c["PLAN.json"]["tasinacak"]) == sorted(CANLI) and len(c["PLAN.json"]["yayinda_degil"]) == len(HEDEF) - 4 and not c["PLAN.json"]["listede_olmayan"], (r, c.get("PLAN.json")))
r, c = kos(s, "yaz", CANLI[0])
kontrol("basili ilan: numara planda yokken tasinmaz, hicbir sey yazilmaz", "bolum_yeni" in str(r) and not s.yazim, r)
kontrol("hepsi: ayni", "bolum_yeni" in str(kos(s, "yaz")[0]) and not s.yazim)
r, c = kos(s, "yaz", AY)
kontrol("pilot: 14 bolum, numaralar ayni, YALNIZ Ay Posteri tasindi; en uzun ad ilk", r == 0 and set(s.ad()) == {b["ad"] for b in B} and s.ad()["Couple Zodiac Posters"] == 60204164 and s.ad()["2027 Calendars"] == 62117850
        and [y for m, y, _ in s.yazim if m == "PATCH"] == [f"/shops/1/listings/{AY}"] and s.L[AY]["shop_section_id"] == 62117850 and len(s.yazim) == 15 and s.yazim[0][2] == {"title": "Birth Charts & Astrology"}
        and [m for m, *_ in s.yazim] == ["POST"] * 9 + ["PUT"] * 5 + ["PATCH"], (r, s.yazim))
e2 = [*ESKI, ("Zodiac Acrylic Plaques", 14), ("Zodiac Glass Plaques", 15)]
x = Magaza(bolum=e2); [q.update(active_listing_count=0) for q in x.S if q["shop_section_id"] in (14, 15)]; r, c = kos(x, "yaz", AY)
kontrol("eski plaket bolumleri (yayinda ilan yok) durdurmaz ve degismez", r == 0 and len(x.ad()) == 16 and x.ad()["Zodiac Acrylic Plaques"] == 14 and x.ad()["Zodiac Glass Plaques"] == 15 and len(x.yazim) == 15, (r, x.yazim))
x = Magaza(bolum=e2); kontrol("plaket bolumunde yayinda ilan varsa DUR", "listede olmayan bolum" in str(kos(x, "yaz", AY)[0]) and not x.yazim)
PLANDA.update(ana_ilan=1, set_ikili=s.ad()["Any Two Signs Posters"], set_uclu=s.ad()["Any Two Signs Posters"])
kontrol("planlardan biri yanlis numara: hicbiri tasinmaz", "ana_ilan.json" in str(kos(s, "yaz")[0]) and len(s.yazim) == 15)
PLANDA["ana_ilan"] = s.ad()["Any Two Signs Posters"]
r, c = kos(s, "yaz")
kontrol("hepsi: kalan 3 tasindi; taslaklara ve bolumlere dokunulmadi", r == 0 and len(s.yazim) == 18 and all(s.L[i]["shop_section_id"] == s.ad()[HEDEF[i]] for i in CANLI) and all(L["shop_section_id"] == 11 for i, L in s.L.items() if i not in CANLI), r)
r, c = kos(s, "yaz")
kontrol("yeniden kosu: yazacak bir sey yok", r == 0 and len(s.yazim) == 18)
s.L["4647639934"]["state"] = "active"; r, c = kos(s, "yaz")
kontrol("sonradan yayina giren dijital kendi bolumune tasinir", r == 0 and len(s.yazim) == 19 and s.L["4647639934"]["shop_section_id"] == s.ad()["Funny Zodiac Gifts"])
s.L["4647289776"].update(state="active", shop_section_id=60204164); r, _ = kos(s, "yaz")
kontrol("kedi yayina girdi: numarasi plana yazilmadan tasinmaz", "set_kedi" in str(r) and len(s.yazim) == 19)
s = Magaza(donuk=AY); r, _ = kos(s, "yaz", AY)
kontrol("ilan yazimdan hemen once taslaga dondu -> DUR, ilana HIC yazilmaz", "yayinda degil (draft)" in str(r) and not [1 for m, *_ in s.yazim if m == "PATCH"], (r, s.yazim))
s = Magaza(silik="4647651546"); r, c = kos(s, "kuru")
kontrol("bulunamayan ilan pilot olamaz", str(kos(Magaza(silik=AY), "yaz", AY)[0]).startswith("DUR"))
kontrol("silinmis taslak kuru kosuyu durdurmaz", r == 0 and c["PLAN.json"]["yayinda_degil"]["4647651546"] == "yok", r)
s = Magaza(ret="Birth"); r, _ = kos(s, "yaz", AY)
kontrol("Etsy en uzun adi reddederse baska hicbir sey degismez", r != 0 and set(s.ad()) == {a for a, _ in ESKI} and len(s.yazim) == 1, r)
for ad, s, bekle, n in (("confirm yanlis", Magaza(), "--confirm", 0), ("listede olmayan ilan", Magaza(), "--ilan", 0), ("ilan bos", Magaza(), "--ilan", 0), ("taslak no", Magaza(), "tasinacaklar arasinda degil", 0), ("kota az", Magaza(kota=60), "kota", 0), ("kesik bolum listesi", Magaza(sayi=1), "kesik", 0),
                        ("bilinmeyen bolum", Magaza(bolum=[*ESKI, ("Mugs", 9)]), "listede olmayan bolum", 0), ("eski ve yeni ad birlikte", Magaza(bolum=[*ESKI, ("2027 Calendars", 9)]), "hem eski hem yeni", 0),
                        ("bolum eksik", Magaza(bolum=ESKI[1:]), "bulunamadi", 0), ("bolum no farkli", Magaza(bolum=[ESKI[0], ("Couple Wall Art", 5), *ESKI[2:]]), "bolum no", 0),
                        ("ayni adli iki bolum", Magaza(bolum=[*ESKI, ("Couple Wall Art", 9)]), "ayni adli", 0), ("kesik ilan listesi", Magaza(eksik=3), "listesi kesik", 0), ("yazim islenmedi", Magaza(yut=True), "geri okunmadi", 1),
                        ("ilanin basligi degisti", Magaza(boz=dict(title="x")), "degisen baska alan ['title']", 15), ("ilan yayindan dustu", Magaza(boz=dict(state="inactive")), "['state']", 15)):
    r, _ = kos(s, "yaz", {"listede olmayan ilan": "123", "ilan bos": "", "taslak no": "4647639934"}.get(ad, AY), "x" if ad == "confirm yanlis" else K.CONFIRM)
    kontrol(f"yaz: {ad} -> DUR", str(r).startswith("DUR") and bekle in str(r) and len(s.yazim) == n, (r, len(s.yazim)))
s = Magaza(kes=8); r, _ = kos(s, "yaz", AY); n = len(s.yazim); s.kes = None; r2, _ = kos(s, "yaz", AY)
kontrol("kesinti: tek gonderim, sonraki kosu kaldigi yerden bitirir, cift bolum yok", r != 0 and n == 8 and r2 == 0 and len(s.S) == 14, (r, n, r2, len(s.S)))
s = Magaza(fazla=[dict(listing_id=5, state="active", title="Unutulan", shop_section_id=11)]); r, c = kos(s, "kuru")
kontrol("kuru: listede olmayan yayindaki dijital ilan uyarilir", r == 0 and c["PLAN.json"]["listede_olmayan"] == [["5", "Unutulan"]])
s = Magaza(fazla=[dict(listing_id=6, state="active", title="Kedi", shop_section_id=60204164)]); r, c = kos(s, "kuru")
kontrol("kuru: basili bolumde de uyarir", ["6", "Kedi"] in c["PLAN.json"]["listede_olmayan"])
tek = lambda n: [dict(listing_id=900 + i, state="active", title="Tek", shop_section_id=12) for i in range(n)]     # noqa: E731
kontrol("kuru: tek burc dijital bolumunde 12 ilan normal, 13. ilan uyari", kos(Magaza(fazla=tek(12)), "kuru")[1]["PLAN.json"]["listede_olmayan"] == [] and len(kos(Magaza(fazla=tek(13)), "kuru")[1]["PLAN.json"]["listede_olmayan"]) == 13)
kontrol("kuru: 100'den fazla ilan sayfa sayfa okunur", len(kos(Magaza(fazla=[dict(x, shop_section_id=11) for x in tek(130)]), "kuru")[1]["PLAN.json"]["listede_olmayan"]) == 130)
with tempfile.TemporaryDirectory() as t_:          # gercek plan_bolumu, gercek alan
    asil, K.LISTE = K.LISTE, Path(t_, "x.json"); Path(t_, "ana_ilan.json").write_text('{"bolum": 5, "bolum_yeni": 6}')
    kontrol("plan_bolumu bolum_yeni alanini okur; dijital ilanda None", _pb(B, CANLI[0]) == ("ana_ilan", 6) and _pb(B, AY) is None); K.LISTE = asil
api = K.Istemci(Token())
E.requests.request = Magaza().request; api.yaz("PUT", "/shops/1/sections/11", {"title": "x"})
kontrol("izin yazimdan sonra kapanir", api.izin is None)
for m_, y_ in (("PATCH", "/shops/1/listings/5"), ("DELETE", "/shops/1/sections/9"), ("POST", "/shops/1/sections"), ("PUT", "/shops/1/sections/9")):
    try:
        api._call(m_, y_, data={"title": "x"}); ok = False
    except SystemExit as e:
        ok = str(e.code).startswith("YASAK")
    kontrol(f"izin: {m_} {y_} YASAK", ok)

# ------------------------------------------------ taslak / yayin araci: ad degismeden once, degisirken ve sonra
P = dict(bolum="Couple Printable Art", urun="merkur")


def dur_mu(P_, b):
    try:
        D.bolum_sec(P_, b)
    except SystemExit as e:
        return str(e.code).startswith("DUR")
    return False


kontrol("ad degismeden: eski bolum", D.bolum_sec(P, {"Couple Printable Art": 11}) == (11, (11, 11)))
kontrol("ad degisti, urunun bolumu yok: ayni numara", D.bolum_sec(P, {"Printable Couple Posters": 11}) == (11, (11, 11)))
kontrol("urunun bolumu acildi: yeni taslak ona, eski taslak da kabul", D.bolum_sec(P, {"Printable Couple Posters": 11, "Funny Zodiac Gifts": 77}) == (77, (11, 77)))
kontrol("takvim: ad degisince ayni numara", D.bolum_sec(dict(bolum="2027 Couple Calendars", urun="takvim"), {"2027 Calendars": 62117850}) == (62117850, (62117850, 62117850)))
kontrol("bolum yok / iki ad birlikte -> DUR", dur_mu(P, {"Baska": 1, "Funny Zodiac Gifts": 77}) and dur_mu(P, {"Couple Printable Art": 11, "Printable Couple Posters": 12}))

# ------------------------------------------------ her urunun bir bolumu var
plan = K.planlar()
liste = [u for b in B for u in b.get("planlar", [])]
kontrol("listede olmayan plan ve tekrar yok", len(liste) == len(set(liste)) and not set(liste) - plan, sorted(set(liste) - plan))
if K.plansiz():          # yeni urun planini ekleyen oturumun CI'ini dusurmez; kuru kosu ve taslak araci da ayni uyariyi verir
    print(f"::warning::bolumu secilmemis plan {K.plansiz()}: magaza_bolumleri.json'a eklenmeli (o zamana kadar eski bolume acilir)")
eskiler = {b.get("eski") for b in B}
kontrol("her dijital planin bolum adi canliya eslenir", all(json.loads((BURASI / f"dijital_{u}.json").read_text(encoding="utf-8"))["bolum"] in eskiler for u in D.URUNLER))
print(f"\n{'FAIL ' + str(HATA) if HATA else 'HEPSI PASS'}")
sys.exit(1 if HATA else 0)
