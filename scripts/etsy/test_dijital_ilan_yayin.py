#!/usr/bin/env python3
"""dijital_ilan_ac --mod yayin testi: ag KAPALI, sahte Etsy test_dijital_ilan_ac.py'den + PATCH (updateListing: taslagi yayina alir). Anlik indirilen (ayniay plani) ve siparise ozel (ikitelefon plani) urun.
Kullanim: python3 scripts/etsy/test_dijital_ilan_yayin.py"""
import sys
from pathlib import Path

BURASI = Path(__file__).resolve().parent
_kaynak, _ayrac, _ = (BURASI / "test_dijital_ilan_ac.py").read_text(encoding="utf-8").partition("\n# --- gercek plan")
assert _ayrac, "test_dijital_ilan_ac.py bicimi degismis"
exec(compile(_kaynak, "test_dijital_ilan_ac.py", "exec"))          # noqa: S102  Etsy_, Yanit, Token, kontrol, yeni, plan

Temel, KOK, ONAY = Etsy_, D.PLAN_KOK, "Serdar 24 Ara 2026 10:00: \"yayinla\""
IKI = json.loads((KOK / "dijital_ikitelefon.json").read_text(encoding="utf-8"))
IKI["fiyat"] = 7.99          # ana plana 12.49 islenince de fiyat testleri ayni kalsin
U.pop("film", None), IKI.pop("film", None)          # plana sonradan film eklenince de test ayni kalsin
YMEDYA = tempfile.mkdtemp()
U["aciklama"], IKI["aciklama"] = (x["aciklama"].replace(D.INDIRME, "").strip() for x in (U, IKI))          # yayindan sonra plana islenince de test ayni kalsin


class Etsy_(Temel):          # noqa: F811
    """+ PATCH, sorular. patch_kod: PATCH'in cevabi; patch_islendi: ilan yine de degisti mi; yanlis: yayindan sonra canlida bozulan alanlar."""
    def __init__(self, *a, patch_kod=200, patch_islendi=True, yanlis=None, **k):
        super().__init__(*a, **k)
        self.patch_kod, self.patch_islendi, self.yanlis, self.govdeler, self.soru = patch_kod, patch_islendi, yanlis or {}, [], {}
        self.fiyatlar, self.envanter, self.put_kod, self.put_islendi, self.put_yan, self.bayat, self.hazirlik = [], {}, 200, True, {}, 0, None          # bayat: yazimdan sonra eski fiyati gosteren okuma sayisi

    def request(self, method, url, params=None, data=None, json=None, headers=None, timeout=None):
        yol = url.replace(E.API, "")
        if yol.partition("?")[0].endswith("/personalization"):
            if method == "GET":
                self.gets += 1
                return self.y(dict(personalization_questions=self.soru.get(YENI, [])))
            self.yazim.append((method, yol)); self.soru[YENI] = copy.deepcopy(json["personalization_questions"])
            return self.y({})
        if yol == f"/listings/{YENI}/inventory":          # tek urun, tek teklif; ilan fiyati teklif fiyatindan gelir
            L = self.ilan[YENI]
            if method == "GET":
                self.gets += 1; self.bayat -= bool(self.bayat and self.fiyatlar)
                return self.y(copy.deepcopy(dict(dict(products=[dict(sku="", property_values=[], is_deleted=False, offerings=[dict(price=dict(L["price"], **({"amount": round(IKI["fiyat"] * 100)} if self.bayat and self.fiyatlar else {})), quantity=L["quantity"], is_enabled=True, is_deleted=False, readiness_state_id=self.hazirlik)])], price_on_property=[], quantity_on_property=[], sku_on_property=[]), **self.envanter)))
            assert method == "PUT" and data is None and L["state"] == "draft", (method, data, L["state"])
            assert set(json) == {"products", "price_on_property", "quantity_on_property", "sku_on_property"} and json["products"] == [dict(sku="", property_values=[], offerings=[dict(price=json["products"][0]["offerings"][0]["price"], quantity=L["quantity"], is_enabled=True, **({"readiness_state_id": self.hazirlik} if self.hazirlik else {}))])], json
            self.fiyatlar.append(json["products"][0]["offerings"][0]["price"]); self.yazim.append((method, yol))
            if self.put_islendi:
                L["price"]["amount"] = round(self.fiyatlar[-1] * 100); L.update({k: v for k, v in self.put_yan.items() if k != "hazirlik"}); self.hazirlik = self.put_yan.get("hazirlik", self.hazirlik)
            if self.put_kod == "kopar":
                raise RuntimeError("baglanti koptu")
            return self.y({}, self.put_kod)
        if method != "PATCH":
            return super().request(method, url, params=params, data=data, json=json)
        assert yol == f"/shops/1/listings/{YENI}" and json is None, (yol, json)
        self.yazim.append((method, yol)); self.govdeler.append(dict(data))
        if self.patch_islendi:
            self.ilan[YENI].update(state=data["state"], title=html.escape(data["title"]), description=html.escape(data["description"]), tags=data["tags"].split(","), **{k: v for k, v in data.items() if k == "shop_section_id"})
            self.ilan[YENI].update(self.yanlis)
        return self.y({} if self.patch_kod != 200 else self.ilan[YENI], self.patch_kod)


def kur(urun, U_, medya=True, onay=ONAY, eksik=(), **ek):
    """Plan + _yeni.json (yeni metin, istenirse yeni gorsel ve dosya)."""
    p = dict(copy.deepcopy(U_), ozellikler=OZ_PLAN, bolum=BOLUM, gecici=False)
    y = dict(copy.deepcopy({k: p[k] for k in ("gorseller", "dosyalar")}), yayin=dict(onay=onay, eksik=list(eksik)), baslik=("New " + p["baslik"][:100]).strip(),
             aciklama=p["aciklama"].replace("Designed by", "Made and designed by", 1) + "\n\n" + D.INDIRME, etiketler=p["etiketler"][::-1])
    for klasor, hedef, sur in ((MEDYA, p, ""), (YMEDYA, y, "v2" if medya else "")):
        for g in hedef["gorseller"] + hedef["dosyalar"]:
            ham = (JPG(g["dosya"] + sur) if g["dosya"].endswith("jpg") else (g["dosya"] + sur).encode())
            Path(klasor, g["dosya"]).write_bytes(ham); g["sha256"] = hashlib.sha256(ham).hexdigest()
            if "bayt" in g:
                g["bayt"] = len(ham)
    if not medya:
        del y["gorseller"], y["dosyalar"]
    y.update(ek)
    D.PLAN_KOK = Path(tempfile.mkdtemp())
    (D.PLAN_KOK / f"dijital_{urun}.json").write_text(json.dumps(p, ensure_ascii=False), encoding="utf-8")
    (D.PLAN_KOK / f"dijital_{urun}_yeni.json").write_text(json.dumps({k: v for k, v in y.items() if v is not None}, ensure_ascii=False), encoding="utf-8")
    return p, y


def kos(s, mod, d, urun="ayniay", confirm=None):          # noqa: F811
    E.requests.request, E.requests.post, E.TokenStore = s.request, s.post, Token
    try:
        return D.main(["--urun", urun, "--mod", mod, "--out", d, "--durum", str(Path(d, "DURUM.json")), "--medya", MEDYA if mod == "taslak" else YMEDYA, "--eski", MEDYA, "--confirm", D.ONAY.get(mod, "") if confirm is None else confirm])
    except SystemExit as e:
        return str(e.code)


def acik(urun="ayniay", **k):
    z, d = Etsy_(**k), yeni()
    r = kos(z, "taslak", d, urun)
    assert r == 0, r
    z.yazim, z.gets = [], 0
    return z, d


def bitti(z, p, y):
    L = z.ilan[YENI]
    G, F = y.get("gorseller", p["gorseller"]), y.get("dosyalar", p["dosyalar"])
    return (L["state"], html.unescape(L["title"]), html.unescape(L["description"]), L["tags"]) == ("active", y["baslik"], y["aciklama"], y["etiketler"]) \
        and [x["ham"] for x in L["images"]] == [Path(YMEDYA, g["dosya"]).read_bytes() for g in G] and [f["ham"] for f in z.dosya[YENI]] == [Path(YMEDYA, g["dosya"]).read_bytes() for g in F] \
        and [m for m, _ in z.yazim].count("PATCH") == 1 and L["price"]["amount"] == round(y.get("fiyat", p["fiyat"]) * 100)


durum = lambda d: json.loads(Path(d, "DURUM.json").read_text())          # noqa: E731
rapor = lambda d, ad="YAYIN.json": json.loads(Path(d, ad).read_text())          # noqa: E731

gercek = D.siparis_hazir
kur("ayniay", U); z, d = acik()
kontrol("yayin: dosya degisimi olculmeden (DOSYA_OLCULDU = False) yayin dosya degistirmez, DUR", D.DOSYA_OLCULDU or ("once --mod degistir" in str(kos(z, "yayin", d)) and not z.yazim))
D.DOSYA_OLCULDU = False
kontrol("yayin: ... degistir ayri kosulunca yayin gecer", kos(z, "degistir", d) == 0 and kos(z, "yayin", d) == 0 and z.ilan[YENI]["state"] == "active")
D.DOSYA_OLCULDU = True          # asagidaki denemeler tek kosuda degisim + yayin

# --- dogru yol: anlik indirilen urun
for medya, n in ((True, NG + 2 * ND + 1), (False, 1)):
    p, y = kur("ayniay", U, medya); z, d = acik(); r = kos(z, "yayin", d)
    kontrol(f"yayin: PASS, {n} yazim, son yazim tek PATCH, yeni metin ve {'yeni' if medya else 'ayni'} dosyalar yayinda", r == 0 and bitti(z, p, y) and len(z.yazim) == n and z.yazim[-1][0] == "PATCH" and rapor(d)["sonuc"] == "PASS")
    kontrol("yayin: PATCH govdesi yalniz durum, baslik, aciklama, etiket", z.govdeler == [dict(state="active", title=y["baslik"], description=y["aciklama"], tags=",".join(y["etiketler"]))])
    kontrol(f"yayin: istek sayisi tahminin altinda ({z.gets + len(z.yazim)})", z.gets + len(z.yazim) <= D.ISTEK_YAYIN + D.ISTEK_DEGISTIR * medya)
    n2 = len(z.yazim)
    kontrol("yayindan sonra: kontrol PASS; yayin yeniden kosarsa yazmaz; taslak ve degistir yazmaz", kos(z, "kontrol", d) == 0 and kos(z, "yayin", d) == 0 and "DUR" in str(kos(z, "taslak", d)) and "DUR" in str(kos(z, "degistir", d)) and len(z.yazim) == n2)
    (D.PLAN_KOK / "dijital_ayniay.json").write_text(json.dumps(dict(p, **{k: v for k, v in y.items() if k != "yayin"}), ensure_ascii=False)); (D.PLAN_KOK / "dijital_ayniay_yeni.json").unlink()
    kontrol("yayindan sonra: yeni liste ana plana islenince kontrol yine PASS", kos(z, "kontrol", d) == 0)
    z.ilan[YENI]["price"]["amount"] += 100
    kontrol("yayindan sonra: canli fiyat degisirse kontrol FAIL", kos(z, "kontrol", d) == 1)

# --- bolum: urunun kendi bolumu bugunku adiyla canlidaysa yayin istegiyle birlikte gider
YENI_AD = next(x["ad"] for x in json.loads((BURASI / "magaza_bolumleri.json").read_text(encoding="utf-8"))["bolumler"] if "ayniay" in x.get("planlar", []))
kur("ayniay", U, False); z, d = acik(); eski_no = z.ilan[YENI]["shop_section_id"]; z.bolum.append(dict(title=html.escape(YENI_AD), shop_section_id=63)); r = kos(z, "yayin", d)
kontrol("yayin: ilan kendi adli bolumunde yayina girer, tek PATCH", eski_no != 63 and r == 0 and len(z.govdeler) == 1 and z.govdeler[0].get("shop_section_id") == 63 and z.ilan[YENI]["shop_section_id"] == 63)
kontrol("yayindan sonra: kontrol ve yeniden kosu PASS, yazim yok", kos(z, "kontrol", d) == 0 and kos(z, "yayin", d) == 0 and len(z.govdeler) == 1)
kur("ayniay", U, False); z, d = acik(); z.bolum.append(dict(title=html.escape(YENI_AD), shop_section_id=63)); z.yanlis = dict(shop_section_id=eski_no)
kontrol("yayin: gonderilen bolum canlida yoksa sonuc FAIL", kos(z, "yayin", d) == 1 and rapor(d)["sonuc"] != "PASS")

# --- gorsel sayisi artan urun (10 -> 12)
EK = 2
def artan():
    p, y = kur("ayniay", U); p["gorseller"] = p["gorseller"][:NG - EK]
    (D.PLAN_KOK / "dijital_ayniay.json").write_text(json.dumps(p, ensure_ascii=False), encoding="utf-8")
    return p, y
p, y = artan(); z, d = acik(); r = kos(z, "degistir", d); n = len(z.yazim); yarim_ = (z.ilan[YENI]["state"], len(z.ilan[YENI]["images"]))
kontrol(f"yayin +{EK} gorsel: once degistir (taslak kalir), sonra yayin yalniz tek PATCH", r == 0 and yarim_ == ("draft", NG) and kos(z, "yayin", d) == 0 and bitti(z, p, y) and len(z.yazim) == n + 1)
z, d = acik(); r = kos(z, "yayin", d)
kontrol(f"yayin +{EK} gorsel: tek kosuda da PASS, istek tahminin altinda", r == 0 and bitti(z, p, y) and z.gets + len(z.yazim) <= D.ISTEK_YAYIN + D.istek_degistir(p, y))
z, d = acik(); z.kota = D.ISTEK_YAYIN + D.istek_degistir(p, y) + E.KOTA_SINIRI - 1
kontrol(f"yayin +{EK} gorsel: kota esigi eklenen gorselle artar", "kalan kota" in str(kos(z, "yayin", d)) and not z.yazim)
for kes in (NG - EK + 1, NG):
    z, d = acik(); z.kes, z.kod, z.islendi = kes, 500, True; a = kos(z, "yayin", d); t = (z.ilan[YENI]["state"], list(z.govdeler)); z.kes = None; b = kos(z, "yayin", d)
    kontrol(f"yayin +{EK} gorsel: {kes}. sirada kopan kosu yarim ilani yayinlamaz, ikinci kosu tamamlar", a != 0 and t == ("draft", []) and b == 0 and bitti(z, p, y))
for ad, boz in {"eklenen gorselin kimligi baska": lambda R: R[-1].update(listing_image_id=7), "eklenen gorsel yok": lambda R: R.pop(), "sonradan ortaya cikan cift gorsel": lambda R: R.append(dict(R[-1], rank=len(R) + 1, listing_image_id=7))}.items():
    z, d = acik(); kos(z, "degistir", d); boz(z.ilan[YENI]["images"]); n = len(z.yazim)
    kontrol(f"yayin +{EK} gorsel: {ad} -> DUR, yayin yok", "bizim yazdiklarimiz degil" in str(kos(z, "yayin", d)) and len(z.yazim) == n)

# --- kapilar: hicbir sey yazilmaz
def dur(ad, soz, once=None, urun="ayniay", U_=U, medya=True, sayi=0, **ek):
    kur(urun, U_, medya); z, d = acik(urun)
    p, y = kur(urun, U_, medya, **ek)
    if once:
        once(z, d, p, y)
    r = str(kos(z, "yayin", d, urun))
    kontrol(f"yayin: {ad} -> DUR, yazim yok", soz in r and r.startswith(("DUR", "HATA")) and len(z.yazim) == sayi and "yayin_deneme" not in durum(d))


for ad, ek in {"onay sozu yok": dict(onay=""), "onay Serdar'in degil": dict(onay=ONAY.replace("Serdar", "Merkez")), "onay sablon": dict(onay="Serdar <tarih saat>: <sozu>"), "onay bekleniyor": dict(onay="Serdar onayi bekleniyor"), "onay saatsiz": dict(onay="Serdar 24 Ara 2026: \"yayinla\""), "onay belgedeki ornek": dict(onay="Serdar 24 Ara 2026 10:00: \"sozu\""), "onay tarihi yok": dict(onay=ONAY.replace("24 Ara", "31 Şub")), "onay ayi yanlis": dict(onay=ONAY.replace("Ara", "xyz")), "onay gelecekte": dict(onay=ONAY.replace("2026", "2099")), "onay saati yanlis": dict(onay=ONAY.replace("10:00", "99:99")), "onay sozu bos": dict(onay="Serdar 24 Ara 2026 10:00: \"\""), "eksik is var": dict(eksik=["18 sayfa okunacak"]), "yayin bolumu yok": dict(yayin=None), "yayin bolumunde fazla alan": dict(yayin=dict(onay=ONAY, eksik=[], x=1))}.items():
    dur(ad, "yayin onayi yok", **ek)
dur("indirme cumlesi birebir degil", "indirme cumlesi", aciklama=U["aciklama"] + " " + D.INDIRME.replace("because", "as"))
dur("yasak ifade", "yasak", baslik="Premium kit")
dur("baglamli ifade (300 dpi)", "yasak", baslik="Kit at 300 dpi")
dur("alt metinde yasak ifade", "yasak", gorseller=[dict(U["gorseller"][0], alt="premium")] + U["gorseller"][1:])
dur("beyansiz aciklama", "beyan", aciklama="Hello https://www.etsy.com/listing/1 " + D.INDIRME)
dur("yeni baslikta sonda bosluk", "'baslik'", baslik="Kit ")
dur("etikette virgul", "'etiket'", etiketler=["a,b"] + U["etiketler"][1:])
for f in (1, 12.5, 12.48, 10.99, "12.49", True, 12.492):
    dur(f"_yeni.json fiyati {f!r} yuzde 20 indirimle .99 bitmiyor", "indirimle", fiyat=f)
dur("_yeni.json'da izinsiz alan", "olabilir", adet=5)
dur("yeni metindeki link yayinda degil", "link yayinda degil", lambda z, d, p, y: z.link.update({k: "inactive" for k in z.link}))
dur("ilan zaten yayinda, istegi biz gondermedik", "taslak degil", lambda z, d, p, y: z.ilan[YENI].update(state="active"))
dur("ilan kapali", "taslak degil", lambda z, d, p, y: z.ilan[YENI].update(state="inactive"))
dur("durumda fiyat elle degismis", "beklenen degil", lambda z, d, p, y: z.ilan[YENI]["price"].update(amount=100))
dur("durumda fiyat elle degismis (gorsel degismeden)", "temiz degil", lambda z, d, p, y: z.ilan[YENI]["price"].update(amount=100), medya=False)
dur("eski yedek eksik", "onaylanandan farkli", lambda z, d, p, y: Path(MEDYA, p["gorseller"][0]["dosya"]).write_bytes(b"x"))
dur("yeni dosya onaylanandan farkli", "onaylanandan farkli", lambda z, d, p, y: Path(YMEDYA, y["dosyalar"][0]["dosya"]).write_bytes(b"x"))
dur("kota az", "kalan kota", lambda z, d, p, y: setattr(z, "kota", D.ISTEK_YAYIN + D.ISTEK_DEGISTIR + E.KOTA_SINIRI - 1))
ikiz = lambda alan: lambda z, d, p, y: z.ilan.update({9: {**copy.deepcopy(z.ilan[YENI]), "listing_id": 9, "title": "b", "description": "c", "state": "active", alan[0]: y[alan[1]]}})          # noqa: E731
dur("yeni baslik baska ilanda var", "tek taslak yok", ikiz(("title", "baslik")), medya=False)
dur("yeni aciklama baska ilanda var", "tek taslak yok", ikiz(("description", "aciklama")), medya=False)
def json_boz(z, d, p, y):
    p["gorseller"][0]["sha256"] = "0"; (D.PLAN_KOK / "dijital_ayniay.json").write_text(json.dumps(p, ensure_ascii=False))
dur("dijital_<urun>.json taslaktan sonra elle degismis", "taslaktaki liste degil", json_boz, medya=False)
dur("DURUM'da liste ozeti yok (bilinmeyen taslak)", "liste ozeti yok", lambda z, d, p, y: Path(d, "DURUM.json").write_text(json.dumps({k: v for k, v in durum(d).items() if k != "ozet"})), medya=False)
dur("durum dosyasi yok", "durum dosyasi yok", lambda z, d, p, y: (Path(d, "DURUM.json").unlink(), Path(d, "DURUM.json").write_text("{}")))
kur("ayniay", U); z, d = acik()
kontrol("yayin: confirm yanlis -> DUR, istek yok", "DIJITAL_ILAN_YAYIN" in str(kos(z, "yayin", d, confirm=D.CONFIRM)) and not z.gets)
(D.PLAN_KOK / "dijital_ayniay_yeni.json").unlink()
kontrol("yayin: _yeni.json yoksa DUR, istek yok", "_yeni.json yok" in str(kos(z, "yayin", d)) and not z.gets)
kur("ayniay", U, onay="", yayin=None); z, d = acik()
kontrol("degistir: yayin onayi olmadan da calisir, ilan TASLAK kalir ve PATCH yok", kos(z, "degistir", d) == 0 and z.ilan[YENI]["state"] == "draft" and not z.govdeler)
p, y = kur("ayniay", U); n2 = len(z.yazim)
kontrol("yayin: gorseller onceden degistirilmisse yalniz PATCH gider", kos(z, "yayin", d) == 0 and bitti(z, p, y) and len(z.yazim) == n2 + 1)

# --- yarida kalma
p, y = kur("ayniay", U)
for kod, islendi in ((400, False), (500, False), (500, True)):
    kotu = []
    for kes in range(1, NG + 2 * ND + 1):
        z, d = acik(); z.kes, z.kod, z.islendi = kes, kod, islendi; a = kos(z, "yayin", d); ara_ = (z.ilan[YENI]["state"], list(z.govdeler)); z.kes = None; b = kos(z, "yayin", d)
        if b != 0 or not bitti(z, p, y) or (a != 0 and ara_ != ("draft", [])):
            kotu.append((kes, a, b))
    kontrol(f"yayin: gorsel / dosya adiminda {NG + 2 * ND} kesinti noktasi; yarim ilan yayina girmez, ikinci kosu tamamlar ({kod}, {'islendi' if islendi else 'islenmedi'}) {kotu[:2]}", not kotu)
for kod, islendi, kayit in ((400, False, False), (500, False, True), (500, True, True), (409, False, True)):
    z, d = acik(patch_kod=kod, patch_islendi=islendi); a = kos(z, "yayin", d); k = "yayin_deneme" in durum(d); st = z.ilan[YENI]["state"]; g1 = len(z.govdeler); z.patch_kod, z.patch_islendi = 200, True
    ara_ = kos(z, "kontrol", d); b = kos(z, "yayin", d)
    kontrol(f"yayin: PATCH {kod} ({'islendi' if islendi else 'islenmedi'}) -> hata, kontrol gercek hali tanir, ikinci kosu {'yalniz geri okur' if islendi else 'yayinlar'}",
            a != 0 and k == kayit and st == ("active" if islendi else "draft") and ara_ == 0 and b == 0 and z.ilan[YENI]["state"] == "active" and len(z.govdeler) == g1 + (not islendi) and all(x == z.govdeler[0] for x in z.govdeler))
for alan, boz in {"baslik": dict(title="z"), "aciklama": dict(description="z"), "etiket": dict(tags=["z"]), "durum": dict(state="draft"), "tur": dict(listing_type="physical")}.items():
    z, d = acik(yanlis=boz); r = kos(z, "yayin", d)
    kontrol(f"yayin: yayindaki {alan} beklenenden farkliysa FAIL, YAYIN.json soyler", r == 1 and rapor(d)["kotu"] == [alan])
z, d = acik(); z.post_ = z.post
def gecis(*a, **k):
    r = z.post_(*a, **k)
    if a[0].endswith("/files"):
        z.ilan[YENI]["state"] = "active"
    return r
z.post = gecis
kontrol("yayin: degistirirken ilan kendiliginden yayina cikarsa hemen DUR, PATCH yok; sonraki kosu da ustune yazmaz", "taslak degil" in str(kos(z, "yayin", d)) and not z.govdeler and "taslak degil" in str(kos(z, "yayin", d)) and len(z.yazim) == NG + 2)
z, d = acik(); z.post_ = z.post; z.post = gecis; satir = []; gercek_log = E.log; E.log = satir.append; kos(z, "yayin", d); E.log = gercek_log
kontrol("yayin: degisim surerken yayina cikan ilan kapatilmaz (onayli kosu) ama log YARIM ILAN der", z.ilan[YENI]["state"] == "active" and any("YARIM ILAN YAYINDA OLABILIR" in x for x in satir))
def loglu(f):
    satir, once = [], E.log; E.log = satir.append
    try:
        return f(), satir
    except Exception as e:  # noqa: BLE001
        return e, satir
    finally:
        E.log = once


ALARM = lambda x: any("YARIM ILAN YAYINDA OLABILIR" in q for q in x)          # noqa: E731
z, d = acik(); z.post_ = z.post
def kopma(*a, **k):                                            # Etsy gorseli isler, ilan yayina cikar, baglanti kopar
    z.post_(*a, **k); z.ilan[YENI]["state"] = "active"
    raise ConnectionError("koptu")
z.post = kopma; r, x = loglu(lambda: kos(z, "yayin", d))
kontrol("yayin: baglanti koparken yayina cikan yarim ilan icin de alarm", r != 0 and ALARM(x) and not z.govdeler)
z, d = acik(); ab = D.A.ayni_baslik
def gec_yayin(*a):
    z.ilan[YENI]["state"] = "active"
    return ab(*a)
D.A.ayni_baslik = gec_yayin; r, x = loglu(lambda: kos(z, "yayin", d)); D.A.ayni_baslik = ab
kontrol("yayin: degisim bittikten sonra, yayin isteginden once yayina cikarsa alarm, PATCH yok", "DUR" in str(r) and ALARM(x) and not z.govdeler)
z, d = acik(); z.kes = 5; r, x = loglu(lambda: kos(z, "yayin", d))
kontrol("yayin: ilan taslak kaldiysa alarm yazilmaz", r != 0 and not ALARM(x))
z, d = acik(patch_kod=500); r, x = loglu(lambda: kos(z, "yayin", d)); z.patch_kod = 200
Path(d, "DURUM.json").write_text([q for q in x if q.startswith(D.DEGISIM_KAYDI)][-1][len(D.DEGISIM_KAYDI):])
kontrol("yayin: yayin istegi gittikten sonra kaybolan DURUM.json logdaki son satirdan geri konur, ikinci PATCH yok", kos(z, "yayin", d) == 0 and kos(z, "kontrol", d) == 0 and z.ilan[YENI]["state"] == "active" and len({str(g) for g in z.govdeler}) == 1)
kur("ayniay", U); z, d = acik(); j = durum(d); j["yayin_deneme"] = True; Path(d, "DURUM.json").write_text(json.dumps(j)); z.post_ = z.post; z.post = gecis; r, x = loglu(lambda: kos(z, "degistir", d))
kontrol("degistir: ilana daha once onayli yayin istegi gitmisse bekci kapatmaz, yalniz haber yazar", "DUR" in str(r) and z.ilan[YENI]["state"] == "active" and not z.govdeler and any("TASLAK DEGIL" in q for q in x))
z, d = acik(); z.ilan[YENI]["state"] = "inactive"
kontrol("yayin: pasif ilan -> toparlama belgesini gosterir, yazmaz", "Pasif kalan ilan" in str(kos(z, "yayin", d)) and not z.yazim)
z, d = acik(); z.kes = 5; kos(z, "yayin", d); z.kes = None; kur("ayniay", U, medya=False); n2 = len(z.yazim)
kontrol("yayin: yarim kalmis degisim varken yeni liste _yeni.json'dan cikarilirsa DUR", "yarim kalmis baska" in str(kos(z, "yayin", d)) and len(z.yazim) == n2)

z, d = acik(); p, y = kur("ayniay", U); z.kes = 5; kos(z, "degistir", d); z.kes = None
kontrol("kontrol: alt metinler ayniyken yarim degismis taslak FAIL", kos(z, "kontrol", d) == 1 and rapor(d, "KONTROL.json")["kotu"] == ["yarim_degisim_yok"])
for kes in (2, 5, NG + 2, NG + 5):                               # makine kapanir, DURUM.json Drive'a yazilmaz: logdaki son kayit geri konur
    z, d = acik(); satir = []; gercek_log = E.log; E.log = satir.append; z.kes = kes; a = kos(z, "degistir", d); E.log = gercek_log; z.kes = None
    kayit = [x for x in satir if x.startswith(D.DEGISIM_KAYDI)]; Path(d, "DURUM.json").write_text(kayit[-1][len(D.DEGISIM_KAYDI):])
    kontrol(f"degistir: {kes}. yazimda kopan kosu logdaki son kayittan tamamlanir", a != 0 and kos(z, "degistir", d) == 0 and durum(d)["degisim"]["tamam"] is True)
p, y = kur("ayniay", U); y_ = json.loads((D.PLAN_KOK / "dijital_ayniay_yeni.json").read_text()); y_.pop("dosyalar"); (D.PLAN_KOK / "dijital_ayniay_yeni.json").write_text(json.dumps(y_)); [Path(YMEDYA, f["dosya"]).write_bytes(Path(MEDYA, f["dosya"]).read_bytes()) for f in p["dosyalar"]]
z, d = acik(); a = kos(z, "degistir", d); z.dosya[YENI][1]["listing_file_id"] = 7777; n2 = len(z.yazim)
kontrol("yayin: yalniz gorsel degismisken canli dosyanin kimligi baskaysa DUR", a == 0 and "dosyalari bizim yazdiklarimiz degil" in str(kos(z, "yayin", d)) and len(z.yazim) == n2)
kur("ayniay", U); z, d = acik(); j = durum(d); j.pop("ozet"); Path(d, "DURUM.json").write_text(json.dumps(j))
kontrol("ozetsiz eski taslak: degistir ve yayin nedenini soyler, yazmaz", all("liste ozeti yok" in str(kos(z, m, d)) for m in ("degistir", "yayin")) and not z.yazim)
D.ILK_OZET[str(YENI)] = D.plan_ozeti(json.loads((D.PLAN_KOK / "dijital_ayniay.json").read_text()))
kontrol("ozetsiz eski taslak: ILK_OZET'e eklenince degistir ve yayin gecer", kos(z, "degistir", d) == 0 and kos(z, "yayin", d) == 0)
del D.ILK_OZET[str(YENI)]
for ad, boz in {"gorsel": lambda z: z.ilan[YENI]["images"][2].update(listing_image_id=7), "dosya": lambda z: None}.items():
    z, d = acik(); kos(z, "degistir", d); boz(z)
    if ad == "dosya":
        j = durum(d); j["degisim"]["dosya"]["eski"][0] = z.dosya[YENI][0]["listing_file_id"]; Path(d, "DURUM.json").write_text(json.dumps(j))
    n2 = len(z.yazim); kontrol(f"yayin: degisimden sonra {ad} kimligi bizim yazdigimiz degilse DUR", "bizim yazdiklarimiz degil" in str(kos(z, "yayin", d)) and len(z.yazim) == n2)
z, d = acik(); istek_, sira_ = z.request, [500, 400]
def belirsiz(m, u, **k):
    if m == "PATCH":
        z.patch_kod, z.patch_islendi = sira_.pop(0), len(sira_) == 1
    return istek_(m, u, **k)
z.request = belirsiz; a = kos(z, "yayin", d); z.request = istek_; z.patch_kod = 200
kontrol("yayin: PATCH 500 (islendi) ardindan 400 -> kayit durur, sonraki kosu yalniz geri okur", " -> 400" in str(a) and durum(d).get("yayin_deneme") is True and kos(z, "yayin", d) == 0 and len(z.govdeler) == 2)
_I, tut = D.Istemci, []; D.Istemci = lambda st: tut.append(_I(st)) or tut[-1]; z, d = acik(); kos(z, "yayin", d); D.Istemci = _I
kontrol("yayin: izin PATCH'ten sonra kapanir", tut[-1].yayin_modu and not tut[-1].yayin_izni)
p, y = kur("ayniay", U); z, d = acik(); (D.PLAN_KOK / "dijital_ayniay.json").write_text(json.dumps(dict(p, gorseller=y["gorseller"]), ensure_ascii=False)); [Path(MEDYA, g["dosya"]).write_bytes(Path(YMEDYA, g["dosya"]).read_bytes()) for g in y["gorseller"]]
kontrol("taslak: ana plan taslaktan sonra elle degismisse DUR", "bu gorsel / dosya listesiyle acilmadi" in str(kos(z, "taslak", d)) and not z.yazim)

# --- film
Path(MEDYA, "f.mp4").write_bytes(b"film"); FILM = dict(dosya="f.mp4", sha256=hashlib.sha256(b"film").hexdigest())
for hazir in (True, False, "yabanci"):
    p, y = kur("ayniay", dict(U, film=FILM), medya=False); z, d = acik(); z.film[YENI] = [dict(video_id=1 if hazir != "yabanci" else 777, video_state="active" if hazir else "processing", video_url="u" if hazir else None)]
    r = kos(z, "yayin", d)
    kontrol(f"yayin: taslaktaki film {hazir}: yalniz bizim hazir filmimizle PASS", (r == 0 and bitti(z, p, y)) if hazir is True else ("hazir film degil" in str(r) and not z.yazim))

# --- siparise ozel urun
LINK += re.findall(r"listing/(\d+)", IKI["aciklama"]); U = IKI; NG, ND = len(IKI["gorseller"]), 0          # sahte magaza bu urunun ayarlarini bekler
SORU = json.dumps(IKI["sorular"])


def siparis(kod=None, ayar=None):
    """sahte depo koku: scripts/siparis_yeni/girdi.py"""
    k = Path(tempfile.mkdtemp()); (k / "scripts/siparis_yeni").mkdir(parents=True)
    if kod is not None:
        (k / "scripts/siparis_yeni/girdi.py").write_text(f"import json\nAYAR = {ayar!r}\ndef acik(ad):\n    return AYAR.get(ad) is True\n" + kod)
    return k


TANIR = f"def ozel_dijital(lid):\n    return dict(urun='ikitelefon', sorular=json.loads({SORU!r})) if str(lid) == '{YENI}' else None\n"
ACIK = dict(acik=True, ikitelefon_acik=True)
for ad, kok, soz in (("siparis girdisi yok", siparis(), "girdisi yok"), ("sistem urunu tanimiyor", siparis("", ACIK), "tanimiyor"), ("baska urun olarak taniyor", siparis(TANIR.replace("ikitelefon", "bulusma"), ACIK), "tanimiyor"),
                     ("urun anahtari kapali", siparis(TANIR, dict(acik=True)), "kapali"), ("genel anahtar kapali", siparis(TANIR, dict(ikitelefon_acik=True)), "kapali"),
                     ("sorular farkli", siparis(TANIR.replace("json.loads(", "[dict(x, question_text='z') for x in json.loads(").replace("))", ")])", 1), ACIK), "ayni degil")):
    D.siparis_hazir = lambda lid, kok=kok: gercek(lid, kok)
    dur(f"ozel urun, {ad}", soz, urun="ikitelefon", U_=IKI)
D.siparis_hazir = lambda lid: gercek(lid, siparis(TANIR, ACIK))
p, y = kur("ikitelefon", IKI); z, d = acik("ikitelefon"); r = kos(z, "yayin", d, "ikitelefon")
kontrol("ozel urun: siparis yolu hazirsa PASS; dosya yok, sorular korunur", r == 0 and bitti(z, p, y) and len(z.yazim) == NG + 1 and D.A.soru_ozeti(z.soru[YENI]) == D.A.soru_ozeti(IKI["sorular"]))


def yasak_soru(z, d, p, y):
    """Taslak yolu yasak soruyu acmaz: soru taslakta ve planda sonradan bozulmus sayilir."""
    p["sorular"][0]["question_text"] = z.soru[YENI][0]["question_text"] = "premium"
    (D.PLAN_KOK / "dijital_ikitelefon.json").write_text(json.dumps(p, ensure_ascii=False), encoding="utf-8")
    D.siparis_hazir = lambda lid: []


dur("soruda yasak ifade", "yasak", yasak_soru, urun="ikitelefon", U_=IKI)
D.siparis_hazir = gercek

# --- liste fiyati: yayin istegi tasimaz; taslaga envanterden, yayindan ONCE yazilir
D.siparis_hazir = lambda lid: []
F = dict(fiyat=12.49)
fark = lambda z: [m for m, y_ in z.yazim if y_.endswith("/inventory")]          # noqa: E731
for urun, U_, medya in (("ikitelefon", IKI, True), ("ikitelefon", IKI, False)):
    p, y = kur(urun, U_, medya, **F); z, d = acik(urun); r = kos(z, "yayin", d, urun)
    kontrol(f"fiyat: PASS, tek PUT, yayin PATCH'inden hemen once, yeni fiyat yayinda (medya {medya})", r == 0 and bitti(z, p, y) and z.fiyatlar == [12.49] and [m for m, _ in z.yazim[-2:]] == ["PUT", "PATCH"] and "price" not in z.govdeler[0])
    kontrol(f"fiyat: istek sayisi tahminin altinda ({z.gets + len(z.yazim)})", z.gets + len(z.yazim) <= D.ISTEK_YAYIN + D.ISTEK_FIYAT + (D.istek_degistir(p, y) if medya else 0))
    n2 = len(z.yazim); kontrol("fiyat: yayindan sonra kontrol PASS, yeniden kosu yazmaz", kos(z, "kontrol", d, urun) == 0 and kos(z, "yayin", d, urun) == 0 and len(z.yazim) == n2)
    z.ilan[YENI]["price"]["amount"] = round(p["fiyat"] * 100); kontrol("fiyat: yayinda eski fiyat duruyorsa kontrol FAIL", kos(z, "kontrol", d, urun) == 1)


def fdene(ad, ne, soz, put=None, urun="ikitelefon"):
    kur(urun, IKI, False, **F); z, d = acik(urun); ne(z, d); r = str(kos(z, "yayin", d, urun))
    kontrol(f"fiyat: {ad} -> yayin yok, ilan taslak", soz in r and not z.govdeler and (put is None or len(z.fiyatlar) == put) and "yayin_deneme" not in durum(d))
    return z, d


teklif = lambda **k: dict(products=[dict(sku=k.pop("sku", ""), property_values=k.pop("pv", []), offerings=[dict(dict(price=dict(amount=round(IKI["fiyat"] * 100), divisor=100), quantity=IKI["adet"], is_enabled=True), **k)])])          # noqa: E731
for ad, env, soz in (("envanterde SKU", teklif(sku="X"), "beklenmeyen SKU"), ("envanter fiyati baska", teklif(price=dict(amount=777, divisor=100)), "canli fiyat 7.77"), ("adet baska", teklif(quantity=3), "beklenmeyen SKU"),
                     ("teklif kapali", teklif(is_enabled=False), "beklenmeyen SKU"), ("secenekli ilan", teklif(pv=[dict(property_id=1)]), "envanter bicimi"), ("iki urun", dict(products=teklif()["products"] * 2), "envanter bicimi"),
                     ("fiyat ozellige bagli", dict(price_on_property=[1]), "beklenmeyen SKU")):
    fdene(ad, lambda z, d, env=env: setattr(z, "envanter", env), soz, 0)
fdene("taslaktaki fiyat iki degerden biri degil", lambda z, d: z.ilan[YENI]["price"].update(amount=777), "taslak kontrolu temiz degil", 0)
fdene("kota az", lambda z, d: setattr(z, "kota", D.ISTEK_YAYIN + D.ISTEK_FIYAT + E.KOTA_SINIRI - 1), "kalan kota", 0)
fdene("PUT 400", lambda z, d: (setattr(z, "put_kod", 400), setattr(z, "put_islendi", False)), "400")
fdene("PUT 200 ama fiyat degismedi", lambda z, d: setattr(z, "put_islendi", False), "geri okumada", 1)
satir = []; gercek_log = E.log; E.log = satir.append
fdene("PUT ilani yayina aldi", lambda z, d: setattr(z, "put_yan", dict(state="active")), "taslak degil", 1); E.log = gercek_log
kontrol("fiyat: ... ve YARIM ILAN alarmi yazilir", any("YARIM ILAN" in s for s in satir))
for islendi in (True, False):
    kur("ikitelefon", IKI, True, **F); z, d = acik("ikitelefon"); z.put_kod, z.put_islendi = "kopar", islendi
    try:
        a = kos(z, "yayin", d, "ikitelefon")
    except RuntimeError as e:
        a = str(e)
    ara_ = (z.ilan[YENI]["state"], list(z.govdeler)); z.put_kod, z.put_islendi = 200, True; k = kos(z, "kontrol", d, "ikitelefon"); n2 = len(fark(z)); b = kos(z, "yayin", d, "ikitelefon"); y = json.loads((D.PLAN_KOK / "dijital_ikitelefon_yeni.json").read_text()); p = json.loads((D.PLAN_KOK / "dijital_ikitelefon.json").read_text())
    kontrol(f"fiyat: PUT'ta kopan kosu (Etsy isledi mi: {islendi}) yayinlamaz, kontrol PASS, ikinci kosu tamamlar", a != 0 and ara_ == ("draft", []) and k == 0 and b == 0 and bitti(z, p, y) and len(fark(z)) - n2 == (not islendi))
kur("ikitelefon", IKI, False, **F); z, d = acik("ikitelefon"); z.patch_kod, z.patch_islendi = 400, False; a = kos(z, "yayin", d, "ikitelefon"); z.patch_kod, z.patch_islendi = 200, True
ara_ = (a != 0, z.ilan[YENI]["state"], z.ilan[YENI]["price"]["amount"])
kontrol("fiyat: PATCH reddinden sonra taslak yeni fiyatla kalir; ikinci kosu fiyati yeniden yazmadan yayinlar", ara_ == (True, "draft", 1249) and (kos(z, "yayin", d, "ikitelefon") == 0 and z.fiyatlar == [12.49] and z.ilan[YENI]["state"] == "active"))
for ad, ne in (("baslik baska", lambda z, d: z.ilan[YENI].update(title="Another draft")), ("gorsel eksik", lambda z, d: z.ilan[YENI]["images"].pop())):          # yanlis taslak: kapilar fiyattan ONCE
    fdene(ad + ": fiyat da yazilmaz", ne, "DUR", 0)
fdene("para birimi USD degil: fiyat yazilmaz", lambda z, d: z.ilan[YENI]["price"].update(currency_code="EUR"), "DUR", 0)
fdene("yazimda hazirlik tanimi degisti", lambda z, d: setattr(z, "put_yan", dict(hazirlik=7)), "geri okumada", 1)
for ad, alan, deger in (("ilk 5 geri okuma bayat", "bayat", 5), ("hazirlik tanimi varsa korunur", "hazirlik", 5)):
    p, y = kur("ikitelefon", IKI, False, **F); z, d = acik("ikitelefon"); setattr(z, alan, deger); r = kos(z, "yayin", d, "ikitelefon")
    kontrol(f"fiyat: {ad} -> PASS, tek yazim", r == 0 and z.fiyatlar == [12.49] and bitti(z, p, y))
kur("ikitelefon", IKI, False, **F); z, d = acik("ikitelefon"); z.bayat = 99
kontrol("fiyat: envanter hep bayat -> DUR, sonra ayni kosu tamamlar", "geri okumada" in str(kos(z, "yayin", d, "ikitelefon")) and not z.govdeler and not setattr(z, "bayat", 0) and kos(z, "yayin", d, "ikitelefon") == 0)
_I, tut = D.Istemci, []; D.Istemci = lambda st: tut.append(_I(st)) or tut[-1]
fdene("PUT 400: izin yine kapanir", lambda z, d: (setattr(z, "put_kod", 400), setattr(z, "put_islendi", False)), "400"); D.Istemci = _I
kontrol("fiyat: ... izin kapali", tut[-1].yayin_modu and tut[-1].fiyat_izni is None and tut[-1].lid is None)
kur("ikitelefon", IKI, False, **F); z, d = acik("ikitelefon"); a = kos(z, "kontrol", d, "ikitelefon"); z.envanter = teklif(sku="X")
kontrol("fiyat: kontrol modu envanteri yalniz okur; bicim beklenmeyense DUR, yazim yok", a == 0 and "beklenmeyen SKU" in str(kos(z, "kontrol", d, "ikitelefon")) and not z.yazim)
kur("ikitelefon", IKI, True, **F); z, d = acik("ikitelefon"); a = kos(z, "degistir", d, "ikitelefon")
kontrol("fiyat: degistir modu fiyata dokunmaz, kontrol PASS, sonraki yayin yazar", a == 0 and not z.fiyatlar and kos(z, "kontrol", d, "ikitelefon") == 0 and kos(z, "yayin", d, "ikitelefon") == 0 and z.fiyatlar == [12.49])
D.siparis_hazir = gercek

# --- izin listesi: yayin izni acikken bile yalniz bu govde, yalniz bu ilan
D.PLAN_KOK = KOK; D.plan_kur("ayniay")
E.requests.request = E.requests.post = lambda *a, **k: (_ for _ in ()).throw(AssertionError("istek gitti"))
api = D.Istemci(Token()); api.lid, api.yayin_modu = str(YENI), True
G = D.yayin_govde()


def yasak(yol, g, m="PATCH"):
    try:
        api._call(m, yol, data=g)
    except SystemExit as e:
        return str(e.code).startswith("YASAK")
    except AssertionError:
        return False


def yasak_put(yol, b):
    try:
        api.put_json(yol, b)
    except SystemExit as e:
        return str(e.code).startswith("YASAK")
    except AssertionError:
        return False


Y, V = f"/shops/1/listings/{YENI}", f"/listings/{YENI}/inventory"
kontrol("izin: fiyat izni acilmadan envanter yazimi yok (govde None da)", yasak_put(V, dict(a=1)) and yasak_put(V, None))
api.fiyat_izni = dict(a=1); gecer = not yasak_put(V, dict(a=1)); kapali = yasak_put(V, dict(a=2)) and yasak_put("/listings/9/inventory", dict(a=1)); api.yayin_modu = False
kontrol("izin: fiyat izni yalniz ayni govde, yalniz bu ilan, yalniz yayin modu", gecer and kapali and yasak_put(V, dict(a=1))); api.fiyat_izni, api.yayin_modu = None, True
kontrol("izin: yayin izni acilmadan PATCH yok", yasak(Y, G))
api.yayin_izni = True
kontrol("izin: izin acikken yalniz yayin govdesi, yalniz bu ilan (bilinen gecen: dogru govde)", not yasak(Y, G) and yasak(Y, dict(G, price=1)) and yasak(Y, dict(state="active")) and yasak(Y, dict(G, title="z")) and yasak("/shops/1/listings/5", G) and yasak(Y, G, "PUT") and yasak(f"/listings/{YENI}", G) and yasak(Y, None, "DELETE"))

# --- is akisi: girdi indirme adimi sahte rclone ile (yeni dosya eskisinin ustune gelir, eski parcalar karismaz)
YML = (BURASI.parents[1] / ".github/workflows/dijital-ilan.yml").read_text(encoding="utf-8")
blok = re.sub(r"^ {10}", "", re.search(r"        run: \|\n((?:          .*\n|\n)+)", YML.partition("      - name: rclone.conf")[2]).group(1), flags=re.M)
ARAC = tempfile.mkdtemp()
Path(ARAC, "rclone").write_text("""#!/bin/bash
S="$DRIVE/${2#gdrive:}"
case "$1" in lsf) ls -p "$S" ;; copy) [ -d "$S" ] || exit 3; mkdir -p "$3"; cp -r "$S"/. "$3"/ ;; *) exit 9 ;; esac
"""); os.chmod(Path(ARAC, "rclone"), 0o755)


def indir(mod, dosyalar, urun="ayniay"):
    """dosyalar: {Drive yolu: icerik} -> (cikis, _medya, _eski)"""
    t = Path(tempfile.mkdtemp()); is_ = t / "is"; is_.mkdir(); (is_ / "scripts").symlink_to(BURASI.parent)          # is akisi ortak betigi cagirir: dijital_ilan_indir.sh
    for a, b in dosyalar.items():
        q = t / "drive/H" / a; q.parent.mkdir(parents=True, exist_ok=True); q.mkdir() if b is None else q.write_text(b)
    r = subprocess.run(["bash", "-e", "-c", blok], cwd=is_, capture_output=True, text=True, env=dict(PATH=ARAC + ":" + os.environ["PATH"], HOME=str(t), DRIVE=str(t / "drive"), HEDEF="gdrive:H", MOD=mod, URUN=urun, RCLONE_CONF_B64="eA==", GITHUB_ENV=str(t / "env")))
    oku_ = lambda k: {q.name: q.read_text() for q in sorted((is_ / k).glob("*")) if ".parca" not in q.name} if (is_ / k).is_dir() else None          # noqa: E731
    indir.cikti = r.stdout
    return r.returncode, oku_("_medya"), oku_("_eski")


ESKI = {"GORSEL/1.jpg": "a", "GORSEL/2.jpg": "b", "DOSYA/x.zip.parca0": "1", "DOSYA/x.zip.parca1": "2", "DOSYA/x.zip.parca2": "3", "DOSYA/y.pdf": "y", "DOSYA/z.zip.parca0": "z", "DOSYA/z.zip.parca1": "z"}
YENI_ = {"YENI/GORSEL/2.jpg": "B", "YENI/DOSYA/x.zip.parca0": "8", "YENI/DOSYA/x.zip.parca1": "9", "YENI/DOSYA/z.zip": "Z", "YENI/DOSYA/y.pdf.parca0": "Y", "YENI/DOSYA/y.pdf.parca1": "Y"}
E1 = {"1.jpg": "a", "2.jpg": "b", "x.zip": "123", "y.pdf": "y", "z.zip": "zz"}
kontrol("is akisi indirme: taslak yalniz ana klasoru alir, YENI'ye bakmaz", indir("taslak", ESKI | YENI_) == (0, E1, None))
for m_ in ("degistir", "yayin"):
    kontrol(f"is akisi indirme: {m_} yeni dosyalari ustune koyar, eskiler yedekte, parcalar karismaz", indir(m_, ESKI | YENI_) == (0, {"1.jpg": "a", "2.jpg": "B", "x.zip": "89", "y.pdf": "YY", "z.zip": "Z"}, E1))
kontrol("is akisi indirme: YENI yoksa yayin eskilerle surer", indir("yayin", ESKI) == (0, E1, E1))
kontrol("is akisi indirme: yalniz YENI/GORSEL varsa dosyalar eski kalir", indir("yayin", ESKI | {"YENI/GORSEL/1.jpg": "A"}) == (0, dict(E1, **{"1.jpg": "A"}), E1))
kontrol("is akisi indirme: ozel urunde DOSYA klasoru yok; anlik urunde yoksa durur", indir("yayin", {"GORSEL/1.jpg": "a", "YENI/GORSEL/1.jpg": "A"}, "ikitelefon") == (0, {"1.jpg": "A"}, {"1.jpg": "a"}) and indir("yayin", {"GORSEL/1.jpg": "a"})[0] != 0)
kontrol("is akisi indirme: bos YENI klasorunde acik hata", indir("yayin", ESKI | {"YENI/DOSYA": None})[0] == 1 and "klasoru bos" in indir.cikti)
kontrol("is akisi: Serdar'in onay ekraninda adim ve urun gorunur", re.search(r"^run-name: .*inputs\.mod.*inputs\.urun", YML, re.M) is not None)
kontrol("is akisi indirme: oku ve kontrol hicbir girdi indirmez", indir("kontrol", ESKI)[1:] == (None, None) and indir("oku", ESKI)[1:] == (None, None))

# --- 23 / 24 Ara'da bu surumden once acilan taslaklarin sabit ozetleri kazayla degismesin
kontrol("ILK_OZET: sabit", hashlib.sha256(json.dumps(D.ILK_OZET, sort_keys=True).encode()).hexdigest() == "dad9a1d08bcd2dc12918768a9880b66155a6c66e554dd028e1ff5d9846dbdbea")

print(f"\n{'FAIL ' + str(HATA) if HATA else 'HEPSI PASS'}")
sys.exit(1 if HATA else 0)
