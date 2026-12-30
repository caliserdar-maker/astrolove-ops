#!/usr/bin/env python3
"""set_ilan_ac testi, SECENEKSIZ urun (basili 2027 takvimi: tek fiyat, renk soruda, ABD'ye ucretsiz kargo profili plandan). Ag KAPALI; sahte Etsy test_ana_ilan_ac.py'den okunur.
Kullanim: python3 scripts/etsy/test_set_ilan_takvim.py"""
from pathlib import Path

BURASI = Path(__file__).resolve().parent
_kaynak, _ayrac, _ = (BURASI / "test_ana_ilan_ac.py").read_text(encoding="utf-8").partition("\ndef kos(s, mod, d")
assert _ayrac, "test_ana_ilan_ac.py bicimi degismis"
exec(compile(_kaynak, "test_ana_ilan_ac.py", "exec"))          # noqa: S102  ag kapatma, Yanit, Token, Sahte, kontrol
import set_ilan_ac as S  # noqa: E402

M.time.sleep = S.time.sleep = lambda n: None
U = json.loads((BURASI / "set_takvim.json").read_text(encoding="utf-8"))
HZ, KARGO, ORTAK = 510, dict(no=70, ad="US Free", ulkeler=[["US", 0.0, 0.0]]), 61
RENK = {"Blue": 1, "Gold": 2, "White": 3}
KAT = {"Occasion": {"Anniversary": 12, "Wedding": 13}, "Primary color": dict(RENK), "Secondary color": dict(RENK)}          # 12428, canli olcum 24 Ara 2026 (set-ilan oku): Holiday yok
OZ.update({"Occasion": (46803063641, 12, "Anniversary"), "Primary color": (200, 1, "Blue"), "Secondary color": (52047899002, 2, "Gold")})
OZEL = dict(gecici=False, kargo=KARGO, ortak=[ORTAK], ozellik_yeni=copy.deepcopy(U["ozellik_yeni"]))          # ozellikler gercek plandan
yeni = lambda: tempfile.mkdtemp()     # noqa: E731
para = lambda n: None if n is None else dict(amount=round(n * 100), divisor=100)     # noqa: E731


class TakvimSahte(Sahte):
    dijital = "active"

    def __init__(self, ulkeler=(("US", 0, 0),), **k):
        super().__init__(**k)
        self.profil = dict(shipping_profile_id=70, title="US Free", origin_country_iso="US", shipping_profile_destinations=[dict(destination_country_iso=u, primary_cost=para(a), secondary_cost=para(b)) for u, a, b in ulkeler])
        self.ortak, self.bos_teklif, self.gets, self.ucret, self.kesik, self.ref_durum = [dict(production_partner_id=61, partner_name="P", location="US")], False, 0, None, False, None

    def request(self, method, url, **k):
        yol = url.replace(E.API, "")
        self.gets += method == "GET"
        y = lambda j: Yanit(j, self.kota)     # noqa: E731
        if method == "GET":
            if yol == "/shops/1/readiness-state-definitions":
                r = [dict(readiness_state_id=n_, readiness_state="made_to_order", min_processing_days=a_, max_processing_days=b_) for n_, a_, b_ in ((4, 4, 7), (HZ, 5, 10))]
                return y(dict(count=2, results=r))
            if yol == "/shops/1/shipping-profiles":
                return y(dict(count=1 + self.kesik, results=[self.profil]))
            if yol == "/shops/1/shipping-profiles/70":
                return y(self.profil)
            if yol == "/shops/1/production-partners":
                return y(dict(count=1, results=self.ortak))
            if yol.startswith("/seller-taxonomy"):
                return y(dict(results=[dict(property_id=OZ[a][0], name=a, possible_values=[dict(value_id=i, name=html.escape(d)) for d, i in v.items()]) for a, v in KAT.items()]))
            if self.ref_durum and yol == f"/listings/{U['referans']}":
                r = super().request(method, url, **k)
                return y(dict(r.json(), state=self.ref_durum))
            if yol == "/listings/4647779164":          # dijital takvim: basilinin yayin metninde linki var
                return y(dict(listing_id=4647779164, state=self.dijital, title="d"))
            if yol == "/listings/4647046047":
                return y(dict(listing_id=4647046047, state="active", title="t"))
        if method == "PUT" and yol == f"/listings/{YENI}/inventory":
            if self._yaz(method, yol):
                return Yanit({}, self.kota, self.kod)
            j = k["json"]; p, = j["products"]; o, = p["offerings"]
            assert p["property_values"] == [] and j["price_on_property"] == j["quantity_on_property"] == j["sku_on_property"] == [], j
            self.inv[YENI] = self._tek(o["price"], o["quantity"], o["readiness_state_id"])
            return y(self.inv[YENI])
        return super().request(method, url, **k)

    @staticmethod
    def _tek(f, n, h, **ek):
        return dict(products=[dict(property_values=[], offerings=[dict(price=para(f), quantity=n, is_enabled=True, readiness_state_id=h, **ek)])], price_on_property=[])


class HazirSahte(TakvimSahte):
    """Etsy yeni ilanda tek urunu kendisi kurar: istekteki fiyat / adet / hazirlik ile."""
    def request(self, method, url, **k):
        r = super().request(method, url, **k)
        if method == "POST" and url.endswith("/shops/1/listings") and r.status_code == 201:
            d = k["data"]
            self.inv[YENI] = self._tek(self.ucret or float(d["price"]), int(d["quantity"]), int(d["readiness_state_id"]))
        return r


def plan(**ek):
    p = dict(copy.deepcopy(U), **copy.deepcopy(OZEL), **ek) if not set(ek) & set(OZEL) else {**copy.deepcopy(U), **copy.deepcopy(OZEL), **ek}
    for g in p["gorseller"]:
        Path(MEDYA, g["dosya"]).write_bytes(g["dosya"].encode())
        g["sha256"] = hashlib.sha256(g["dosya"].encode()).hexdigest()
    S.PLAN_KOK = Path(tempfile.mkdtemp())
    (S.PLAN_KOK / "set_takvim.json").write_text(json.dumps(p, ensure_ascii=False), encoding="utf-8")


def kos(s, mod, d, confirm=S.CONFIRM):
    E.requests.request, E.requests.post, E.TokenStore = s.request, s.post, Token
    try:
        return S.main(["--urun", "takvim", "--mod", mod, "--out", d, "--durum", str(Path(d, "DURUM.json")), "--medya", MEDYA, "--confirm", confirm])
    except SystemExit as e:
        return str(e.code)


# --- gercek plan
kontrol("plan: 13 etiket, 62.49 USD (yuzde 20 indirimle 49.99), seceneksiz, 10 gorsel sirali, filmsiz, 5-10 is gunu", (len(set(U["etiketler"])), U["boylar"], round(62.49 * .8, 2), U["renkler"], U["tek"], U["film"], U["hazirlik_gun"]) == (13, [["", 62.49]], 49.99, [""], True, None, [5, 10])
        and [g["dosya"] for g in U["gorseller"]] == [f"ilan_{i:02d}.jpg" for i in range(1, 11)] and all(0 < len(g["alt"]) <= 250 for g in U["gorseller"]))
kontrol("plan: soru sirasi, sinirlar, 6 onayli renk; dijital takvimle ayni", [(q["question_text"], q.get("max_allowed_characters")) for q in U["sorular"]] == [("1st person: name and birthday", 60), ("2nd person: name and birthday", 60), ("Both zodiac signs", 200), ("Color", None), ("Dates and message, or none", 1024)]
        and [o["label"] for o in U["sorular"][3]["options"]] == ["Midnight Blue", "Burgundy Night", "Emerald Night", "Deep Black", "Light Cream", "Pure White"] and U["sorular"] == json.loads((BURASI / "dijital_takvim.json").read_text(encoding="utf-8"))["sorular"])
kontrol("plan: aciklama urunle ayni soyler; yer tutucu ve uzun tire yok", all(x in U["aciklama"] for x in ("14 x 11.5 inches", "Ships to US addresses only", "Etsy estimate", "Need it by a date?", "within 12 hours", "wire bound")) and not any(x in U["aciklama"] + U["aciklama_yayin"] for x in ("business day", "January 1, 2027")) and not re.search(r"[–—]|\[", U["aciklama"] + U["baslik"]))
kontrol("plan: metin kapisi temiz (ENGEL), beyan var", E.beyan_var(U["aciklama"], "en") and not E.metin_yasak_kapisi("POST", "/shops/1/listings", data=dict(title=U["baslik"], description=U["aciklama"], tags=",".join(U["etiketler"]), alt_text=" ".join(g["alt"] for g in U["gorseller"]), question_text=json.dumps(U["sorular"])), mod="ENGEL"))
kontrol("plan: kesinse kargo yalniz ABD ve ucretsiz, ortak ve ozellik dolu", U["gecici"] is True or (U["kargo"]["ulkeler"] == [["US", 0.0, 0.0]] and len(U["ortak"]) == 1 and bool(U["ozellik_yeni"])))

# --- gecici plan: yalniz olcum
plan(gecici=True, kargo=None, ortak=[], ozellik_yeni={}); s, d = TakvimSahte(), yeni()
r = kos(s, "oku", d, ""); j = json.loads(Path(d, "MAGAZA.json").read_text())
kontrol("gecici: oku yalniz okur, profil / ortak / kategori dosyalari yazilir", r == 0 and not s.yazim and j["profiller"][0]["ad"] == "US Free" and j["ortaklar"] == [dict(no=61, ad="P", yer="US")] and j["hazirlik"][str(HZ)] == ["made_to_order", 5, 10] and set(json.loads(Path(d, "KATEGORI.json").read_text())) == set(KAT))
s = TakvimSahte()
s.kesik = True
kontrol("olcum: kesik profil listesi DUR", "kesik" in str(kos(s, "oku", yeni(), "")))
s = TakvimSahte()
kontrol("gecici: taslak DUR, istek yok", "gecici" in str(kos(s, "taslak", yeni())) and not s.yazim and not s.gets)

# --- kapilar
plan(); s = TakvimSahte()
kontrol("oku: PASS, yazim yok", kos(s, "oku", yeni(), "") == 0 and not s.yazim)
for ad, s in {"baska ulke de var": TakvimSahte(ulkeler=(("US", 0, 0), ("CA", 0, 0))), "ABD ucretli": TakvimSahte(ulkeler=(("US", 5, 0),)), "ek adet ucretli": TakvimSahte(ulkeler=(("US", 0, 1),)), "hedef yok": TakvimSahte(ulkeler=()), "ucret bos": TakvimSahte(ulkeler=(("US", 0, None),))}.items():
    kontrol(f"kargo: {ad} -> DUR, yazim yok", "kargo profili" in str(kos(s, "taslak", yeni())) and not s.yazim)
s = TakvimSahte(); s.profil["title"] = "Baska"
kontrol("kargo: profil adi plandakinden farkli -> DUR, yazim yok", "kargo profili" in str(kos(s, "taslak", yeni())) and not s.yazim)
s = TakvimSahte(); s.ref_durum = "inactive"
kontrol("referans yayinda degil -> DUR, yazim yok", "yayinda degil" in str(kos(s, "taslak", yeni())) and not s.yazim)
s = TakvimSahte(); s.ortak = []
kontrol("ortak magazada yoksa DUR", "uretim ortagi" in str(kos(s, "taslak", yeni())) and not s.yazim)
plan(ozellik_yeni={"Occasion": ["Yok"]}); s = TakvimSahte()
kontrol("kategoride olmayan ozellik -> DUR", "kategori ozelligi" in str(kos(s, "taslak", yeni())) and not s.yazim)
for ad, ek in {"ortak": dict(ortak=[]), "kargo": dict(kargo=None), "ozellik": dict(ozellik_yeni={})}.items():
    plan(**{**OZEL, **ek}); s = TakvimSahte()
    kontrol(f"kesin planda {ad} bos -> DUR, istek yok", "dolu olmali" in str(kos(s, "taslak", yeni())) and not s.gets)
KAT["Occasion"]["Anniversary, Wedding"] = 14          # Etsy virgullu degeri boler: canlida olsa bile kullanilmaz
plan(ozellik_yeni={"Occasion": ["Anniversary, Wedding"]}); s = TakvimSahte()
kontrol("virgullu ozellik degeri -> DUR", "kategori ozelligi" in str(kos(s, "taslak", yeni())) and not s.yazim)
del KAT["Occasion"]["Anniversary, Wedding"]
plan(boylar=[["A4", 62.49]]); s = TakvimSahte()
kontrol("seceneksiz planda boy adi -> DUR, istek yok", "seceneksiz" in str(kos(s, "taslak", yeni())) and not s.gets)

plan(ozellik_yeni={"Occasion": ["Anniversary"], "Primary color": ["Blue"]}); s, d = HazirSahte(), yeni()
kontrol("Primary color (200) geri okumada suzulur: planda olursa kontrol FAIL verir", kos(s, "taslak", d) == 1)
kontrol("plan: Primary color yok", "Primary color" not in U["ozellik_yeni"] and "Occasion" in U["ozellik_yeni"])

# --- taslak
for Sinif, env in ((TakvimSahte, 1), (HazirSahte, 0)):
    plan(); s, d = Sinif(), yeni()
    if env:                                       # Etsy fiyati farkli kurmussa envanter yazilir
        s = HazirSahte(); s.ucret = 10.0
    r = kos(s, "taslak", d); L = s.ilan.get(YENI, {})
    kontrol(f"taslak: PASS, taslak kalir, envanter yazimi {env}", r == 0 and L["state"] == "draft" and sum(y_.endswith("/inventory") for _, y_ in s.yazim) == env and len(s.yazim) == 1 + 10 + env + 1 + 2 and {m_ for m_, _ in s.yazim} <= {"POST", "PUT"})
    kontrol("taslak: kargo ve ortak plandan, fiyat 62.49, bolum / kategori takvim", (int(L["shipping_profile_id"]), L["production_partners"], int(L["taxonomy_id"]), int(L["shop_section_id"])) == (70, [dict(production_partner_id=61)], 12428, 62117850)
            and s.inv[YENI]["products"][0]["offerings"][0]["price"]["amount"] == 6249 and s.inv[YENI]["products"][0]["offerings"][0]["readiness_state_id"] == HZ)
    n = len(s.yazim)
    kontrol("taslak: ikinci kosu ve kontrol yazmaz; kaydi yokken ikinci ilan acilmaz", kos(s, "taslak", d) == 0 and kos(s, "kontrol", d, "") == 0 and "ayni baslikli" in str(kos(s, "taslak", yeni())) and len(s.yazim) == n)
    kontrol("yayin: siparis sistemi takvimi tanimadan kapali", "siparis sistemi" in str(kos(s, "yayin", d, "SET_ILAN_YAYIN")) and len(s.yazim) == n and L["state"] == "draft")
    for ad, boz in {"kargo": lambda x: x.ilan[YENI].update(shipping_profile_id=9), "fiyat": lambda x: x.inv.update({YENI: x._tek(50, 999, HZ)}), "hazirlik": lambda x: x.inv.update({YENI: x._tek(62.49, 999, 4)}), "ortak": lambda x: x.ilan[YENI].update(production_partners=[])}.items():
        x = copy.deepcopy(s); boz(x)
        kontrol(f"kontrol: {ad} farki FAIL", kos(x, "kontrol", d, "") == 1 and len(x.yazim) == n)
    for ad, cogalt in {"iki urun": lambda v: v["products"].append(copy.deepcopy(v["products"][0])), "iki teklif": lambda v: v["products"][0]["offerings"].append(copy.deepcopy(v["products"][0]["offerings"][0]))}.items():
        x = copy.deepcopy(s); cogalt(x.inv[YENI])
        kontrol(f"kontrol: {ad} -> DUR", "envanter bicimi" in str(kos(x, "kontrol", d, "")))
    x = copy.deepcopy(s); x.inv[YENI]["products"][0]["property_values"] = [dict(property_id=200, values=["a"])]
    kontrol("kontrol: secenekli envanter DUR", "envanter bicimi" in str(kos(x, "kontrol", d, "")))

# --- yayin: siparis yolu taniyip aciksa, link yayindaysa
def siparis(urun="takvim_basili", sorular=None, ayar=None, taniyor=True):
    """Sahte depo koku: siparis girdisi + anahtar dosyasi"""
    k = Path(tempfile.mkdtemp()); (k / "scripts/siparis_yeni").mkdir(parents=True)
    veri = dict(urun=urun, sorular=U["sorular"] if sorular is None else sorular)
    ayar = dict(acik=True, takvim_basili_acik=True) if ayar is None else ayar
    (k / "scripts/siparis_yeni/girdi.py").write_text(f"V, D = {veri!r}, {ayar!r}\nacik = lambda a, lid=None: D.get(a) is True or (isinstance(D.get(a), list) and lid is not None and str(lid) in D[a])\n" + (f"ozel_baski = lambda lid: V if lid == '{YENI}' else None\n" if taniyor else ""), encoding="utf-8")
    return k


HAZIR, DIJITAL = S.siparis_hazir, "4647779164"
YENI_METIN = U["aciklama"] + "\n✦ The same calendar as a printable PDF (digital, no physical item):\nhttps://www.etsy.com/listing/" + DIJITAL


def yayin_dene(kok, dijital="active", **ek):
    S.siparis_hazir = HAZIR
    plan(); s, d = HazirSahte(), yeni()
    assert kos(s, "taslak", d) == 0
    plan(aciklama_yayin=YENI_METIN, **ek); s.dijital, n = dijital, len(s.yazim)
    S.siparis_hazir = lambda lid: HAZIR(lid, kok)
    r = kos(s, "yayin", d, "SET_ILAN_YAYIN")
    S.siparis_hazir = HAZIR
    return r, s.ilan[YENI], len(s.yazim) - n


r, L, n = yayin_dene(siparis())
kontrol("yayin: tek yazim, yayinda, aciklamada dijitalin linki", r == 0 and L["state"] == "active" and n == 1 and html.unescape(L["description"]) == YENI_METIN)
for ad, kok_, ne in (("siparis girdisi tanimiyor", siparis(taniyor=False), "tanimiyor"), ("dijital urun adi donerse", siparis(urun="takvim"), "tanimiyor"), ("ana anahtar kapali", siparis(ayar=dict(acik=False, takvim_basili_acik=True)), "(acik) kapali"),
                     ("takvim anahtari kapali", siparis(ayar=dict(acik=True, takvim_acik=True)), "takvim_basili_acik"), ("anahtar liste", siparis(ayar=dict(acik=True, takvim_basili_acik=[str(YENI)])), "takvim_basili_acik"),
                     ("soru eksik", siparis(sorular=U["sorular"][:4]), "sorular"), ("soru siniri farkli", siparis(sorular=[dict(q, max_allowed_characters=99) if q.get("max_allowed_characters") else q for q in U["sorular"]]), "sorular"), ("soru listesi bos", siparis(sorular=[]), "sorular"),
                     ("yonerge farkli", siparis(sorular=[dict(U["sorular"][0], instructions="x"), *U["sorular"][1:]]), "sorular"), ("soru zorunlu degil", siparis(sorular=[dict(U["sorular"][0], required=False), *U["sorular"][1:]]), "sorular"),
                     ("bir renk adi farkli", siparis(sorular=[dict(q, options=[dict(label="Navy"), *q["options"][1:]]) if q.get("options") else q for q in U["sorular"]]), "sorular")):
    r, L, n = yayin_dene(kok_)
    kontrol(f"yayin: {ad} -> DUR, yazim yok, taslak kalir", ne in str(r) and L["state"] == "draft" and n == 0)
G_ = type("G", (), dict(ozel_baski=staticmethod(lambda lid: dict(urun="takvim_basili", sorular=[])), acik=staticmethod(lambda a, lid=None: True)))
plan(); S.plan_kur("takvim"); S.A.PLAN["sorular"] = []
kontrol("yayin: planda soru yoksa hazir degil", S.siparis_tek(G_, YENI) == ["sorular siparis sistemindekiyle ayni degil"])
r, L, n = yayin_dene(siparis(), "draft")
kontrol("yayin: dijital henuz yayinda degilse DUR, yazim yok", "link yayinda degil" in str(r) and L["state"] == "draft" and n == 0)

# --- oteki setler etkilenmez
S.PLAN_KOK = BURASI
S.plan_kur("takvim"); S.plan_kur("kedi")
kontrol("oteki urunde ana ilanin secenek / referans kurallari geri gelir", (S.A.secenekler, S.A.envanter, S.A.referans) == (S._secenekler, S._envanter, S.referans))
print(f"\n{'FAIL ' + str(HATA) if HATA else 'HEPSI PASS'}")
sys.exit(1 if HATA else 0)
