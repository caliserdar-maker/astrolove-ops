#!/usr/bin/env python3
"""set_ilan_ac testi: ag KAPALI, gercek istemci. Sahte Etsy, test_ana_ilan_ac.py'deki sinifin aynisidir (oradan okunur), film ve link okumasi eklenir.
Kullanim: test_set_ilan_ac.py [uclu | ikili | kedi | kopek]; ad verilmezse hepsi ayri surecte kosar, biri FAIL ise cikis 1."""
import subprocess
import sys
from pathlib import Path

URUNLER = ("uclu", "ikili", "kedi", "kopek")
if len(sys.argv) == 1:
    RC = [subprocess.run([sys.executable, str(Path(__file__).resolve()), u]).returncode for u in URUNLER]
    print(dict(zip(URUNLER, RC)))
    sys.exit(1 if any(RC) else 0)
URUN = sys.argv[1]
assert URUN in URUNLER, URUN

BURASI = Path(__file__).resolve().parent
_kaynak, _ayrac, _ = (BURASI / "test_ana_ilan_ac.py").read_text(encoding="utf-8").partition("\ndef kos(s, mod, d")
assert _ayrac, "test_ana_ilan_ac.py bicimi degismis"
exec(compile(_kaynak, "test_ana_ilan_ac.py", "exec"))          # noqa: S102  ag kapatma, Yanit, Token, Sahte, kontrol
import set_ilan_ac as S  # noqa: E402

M.time.sleep = S.time.sleep = lambda n: None
U = json.loads((BURASI / f"set_{URUN}.json").read_text(encoding="utf-8"))
G = json.dumps(U, ensure_ascii=False)
LINK = re.findall(r"listing/(\d+)", U["aciklama"])
NG, NS = len(U["gorseller"]), len(U["boylar"]) * len(U["renkler"])
FILM = int(bool(U["film"]))
PET = {"kedi": "cat", "kopek": "dog"}.get(URUN)          # tek poster: 13 boy, 10 gorsel, sahibin adi istege bagli
FIYAT_ANA = [37.49, 49.99, 54.99, 62.49, 68.74, 74.99, 81.24, 87.49, 99.99, 124.99, 49.99, 62.49, 81.24]      # canli ana poster 4647046047 (envanter-oku 51421375951)
BOYLAR = ['5×7"', '8×10"', '11×14"', '12×16"', '12×18"', '16×20"', '16×24"', '18×24"', '20×30"', '24×36"', "A4", "A3", "A2"] if PET else ['8×10"', '11×14"', '12×16"', '12×18"', '16×20"', '16×24"', '18×24"']
OZ.update({"Art subject": (400394338806, 2534, "Zodiac"), "Orientation": (406291158455, 3460, "Vertical")})
# set basina onayli degerler: fiyatlar, isim / mesaj sinirlari, onayli metnin ozeti, film var mi
ONAYLI = {"uclu": ([59.99, 69.99, 79.99, 79.99, 89.99, 99.99, 99.99], [None, 11, None, 11, 35], "ee0eaef4db3f23f90608d8f374a78a703ae54f9585cf6fc076fb2d29da45920a", 1),
          "ikili": ([49.99, 59.99, 69.99, 69.99, 79.99, 89.99, 89.99], [None, 11, None, 11], "79c5b383509b9000bc6174bb27b7cbb552c83cb15ad6d406efeade179869925f", 0),
          "kedi": (FIYAT_ANA, [None, 11, None, 11, 35], "e4a65acb5ccd79d8dd3971bbf7c506bb9f0d6e2a1ebcac6e1eded1ed14a54df1", 0),
          "kopek": (FIYAT_ANA, [None, 11, None, 11, 35], "8eab07ed144f528c7c2911457fbcc0c36a6edad70bae0fe2569c71e468a2d4f5", 0)}[URUN]
KAT = {a: {d: 900 + i for i, d in enumerate([*v, "Baska"])} for a, v in U["ozellik_yeni"].items()}
yeni = lambda: tempfile.mkdtemp()     # noqa: E731


class SetSahte(Sahte):
    def __init__(self, film_gec=0, islendi=False, **k):
        super().__init__(**k)
        self.inv[REF] = self._inv([(html.escape(b), r, f, 999) for b, f in [*U["referans_boylar"], ['24×30"', 93.74]] for r in U["renkler"]])
        self.cok, self.islendi, self.gets, self.film, self.film_gec, self.link = [], islendi, 0, {}, film_gec, {x: "active" for x in LINK}

    def request(self, method, url, **k):
        yol = url.replace(E.API, "")
        self.gets += method == "GET"
        m = re.fullmatch(r"/listings/(\d+)(/videos)?", yol)
        if method == "GET" and m and m[2]:
            if self.film.get(int(m[1])) and self.film_gec > 0:
                self.film_gec -= 1
                return Yanit(dict(results=[]), self.kota)
            return Yanit(dict(count=0, results=self.film.get(int(m[1]), [])), self.kota)
        if PET and yol.startswith("/seller-taxonomy"):       # plandaki her yeni ozellik adi ve degeri, HTML kodlu
            return Yanit(dict(results=[dict(property_id=OZ[a][0], name=a, possible_values=[dict(value_id=v, name=html.escape(d, quote=False)) for d, v in KAT[a].items()]) for a in KAT]), self.kota)
        if method == "GET" and yol.endswith("/personalization") and self.soru.get(YENI):      # canli gibi HTML kodlu
            kod = lambda x: {a: html.escape(b) if isinstance(b, str) else [kod(o) for o in b] if isinstance(b, list) else b for a, b in x.items()}     # noqa: E731
            return Yanit(dict(personalization_questions=[kod(q) for q in self.soru[YENI]]), self.kota)
        o = re.fullmatch(r"(?:/shops/1)?/listings/777/properties(?:/(\d+))?", yol)
        if PET and method == "GET" and o:
            return Yanit(dict(results=self.cok), self.kota)
        if PET and method == "PUT" and o:             # cok degerli ozellik: kimlik ve ad sayisi esit, referans ya da kategori listesinden
            if self._yaz(method, yol):
                return Yanit({}, self.kota, self.kod)
            d = k["data"]; i, n = [int(x) for x in d["value_ids"].split(",")], d["values"].split(",")
            ad = next(a for a, v in OZ.items() if v[0] == int(o[1]))
            assert {**{OZ[ad][2]: OZ[ad][1]}, **KAT.get(ad, {})}.items() >= dict(zip(n, i)).items() and len(i) == len(n), d
            self.cok = [x for x in self.cok if x["property_name"] != ad] + [dict(property_id=int(o[1]), property_name=ad, value_ids=i, values=[html.escape(x) for x in n], scale_id=None)]
            return Yanit({}, self.kota)
        if method == "GET" and m and m[1] in self.link and int(m[1]) not in self.ilan:
            return Yanit(dict(listing_id=int(m[1]), state=self.link[m[1]], title="t"), self.kota)
        return super().request(method, url, **k)

    def post(self, url, files=None, data=None, headers=None, timeout=None):
        if not url.endswith("/videos"):
            return super().post(url, files=files, data=data, headers=headers, timeout=timeout)
        if self._yaz("POST", url.replace(E.API, "")):
            if self.islendi:                      # Etsy filmi aldi ama cevap 500
                self.film.setdefault(YENI, []).append(dict(video_id=1))
            return Yanit({}, self.kota, self.kod)
        assert url.endswith(f"/shops/1/listings/{YENI}/videos") and files["video"][2] == "video/mp4" and files["video"][1].read() == b"film", url
        self.film.setdefault(YENI, []).append(dict(video_id=1, height=1440, width=1440, video_state="active", video_url="https://v.etsystatic.com/x.mp4"))
        return Yanit(self.film[YENI][-1], self.kota, 201)


def plan(d=None, **ek):
    """Gercek plan, yalniz dosya ozetleri test dosyalarininki."""
    p = copy.deepcopy(U)
    for g in p["gorseller"]:
        Path(MEDYA, g["dosya"]).write_bytes(g["dosya"].encode())
        g["sha256"] = hashlib.sha256(g["dosya"].encode()).hexdigest()
    p.update(ek)
    if p.get("film"):
        Path(MEDYA, p["film"]["dosya"]).write_bytes(b"film")
        p["film"]["sha256"] = hashlib.sha256(b"film").hexdigest()
    S.PLAN_KOK = Path(tempfile.mkdtemp())
    (S.PLAN_KOK / f"set_{URUN}.json").write_text(json.dumps(p, ensure_ascii=False), encoding="utf-8")


def kos(s, mod, d, confirm=S.CONFIRM):
    E.requests.request, E.requests.post, E.TokenStore = s.request, s.post, Token
    try:
        return S.main(["--urun", URUN, "--mod", mod, "--out", d, "--durum", str(Path(d, "DURUM.json")), "--medya", MEDYA, "--confirm", confirm])
    except SystemExit as e:
        return str(e.code)


# --- plan
kontrol("plan: 13 etiket, boy x 6 renk, gorsel sayisi, sinirlar", len(set(U["etiketler"])) == 13 and (len(U["boylar"]), len(U["renkler"]), NG) == ((13, 6, 10) if PET else (7, 6, 20)) and len(U["baslik"]) <= 140
        and max(map(len, U["etiketler"])) <= 20 and all(0 < len(g["alt"]) <= 250 for g in U["gorseller"]) and len({g["alt"] for g in U["gorseller"]}) == NG
        and all(len(q["question_text"]) <= 45 for q in U["sorular"]))
kontrol("plan: fiyatlar onayli fiyatlarla ayni", U["boylar"] == [[b, f] for b, f in zip(BOYLAR, ONAYLI[0])] and len(BOYLAR) == len(ONAYLI[0]))
kontrol("plan: soru sinirlari, uzun tire yok, gorseller 01den sirali", [q.get("max_allowed_characters") for q in U["sorular"]] == ONAYLI[1] and not re.search("[–—]", G)
        and [g["dosya"][:2] for g in U["gorseller"]] == [f"{i:02}" for i in range(1, NG + 1)])
kontrol("plan: onayli metin degismemis (baslik, etiket, aciklama, alt metin, ozellik, sorular)", hashlib.sha256(json.dumps([U["baslik"], U["etiketler"], U["aciklama"], [g["alt"] for g in U["gorseller"]],
        U["ozellik_yeni"], U["malzeme"], U["sorular"]], ensure_ascii=False).encode()).hexdigest() == ONAYLI[2])
kontrol("plan: film karari onayli gibi", FILM == ONAYLI[3])
BURC = [o["label"] for o in U["sorular"][0]["options"]]
if PET:
    Q, HAYIR = U["sorular"], f"No, just my {PET}"
    kontrol("plan: 5 kutu; yalniz sahibin adi istege bagli; sahip listesi 'No' ile baslar", [q["required"] for q in Q] == [True, True, True, False, True] and "Owner's name" in Q[3]["question_text"]
            and [o["label"] for o in Q[2]["options"]] == [HAYIR, *BURC] and len(BURC) == 12 and HAYIR in Q[3]["instructions"] and max(len(o["label"]) for q in Q for o in q.get("options") or []) <= 20
            and all(len(q.get("instructions") or "") <= 120 for q in Q))
    kontrol("plan: referanstan yalniz uc ozellik kopyalanir; yeni degerlerde virgul yok", U["ozellik_kopya"] == ["Framing", "Material multi", "Room"] and not any("," in d for v in U["ozellik_yeni"].values() for d in v))
    obur = json.loads((BURASI / ("set_kopek.json" if URUN == "kedi" else "set_kedi.json")).read_text(encoding="utf-8"))
    kontrol("plan: 10 ayri gorsel ozeti, obur hayvanla ortak dosya yok", len({g["sha256"] for g in U["gorseller"]}) == 10 and not {g["sha256"] for g in U["gorseller"]} & {g["sha256"] for g in obur["gorseller"]})
    kontrol("plan: obur hayvandan metin kalmamis", not re.search({"cat": r"\b(dog|puppy|milo)", "dog": r"\b(cat|kitten|luna)"}[PET] + r"s?\b", G, re.I) and len(re.findall(rf"\b{PET}", G, re.I)) > 40)
else:
    kontrol("plan: 9-20 burc gorselinde dosya ve alt metin ayni burc", all(b.upper() in g["dosya"] and b in g["alt"] for b, g in zip(BURC, U["gorseller"][8:])) and len(BURC) == 12)
with E.artwork_kabul():
    kontrol("plan: beyan cumlesi var", E.beyan_var(U["aciklama"], "en"))
kontrol("plan: metin kapisi temiz (ENGEL)", not E.metin_yasak_kapisi("POST", "/shops/1/listings", data=dict(title=U["baslik"], description=U["aciklama"], tags=",".join(U["etiketler"]),
        alt_text=" ".join(g["alt"] for g in U["gorseller"]), question_text=json.dumps(U["sorular"])), mod="ENGEL"))

# --- okuma
plan(); s, d = SetSahte(), yeni()
kontrol("oku: PASS, yazim yok", kos(s, "oku", d, "") == 0 and not s.yazim)
s = SetSahte(); s.link[LINK[-1]] = "inactive"
kontrol("oku / taslak: aciklamadaki link yayinda degilse DUR, yazim yok", "link yayinda degil" in str(kos(s, "oku", yeni())) and "link" in str(kos(s, "taslak", yeni())) and not s.yazim)
s = SetSahte(); s.inv[REF]["products"][0]["offerings"][0]["price"]["amount"] = 5999
kontrol("oku: referans fiyati degismisse DUR", str(kos(s, "oku", yeni())).startswith("DUR: referans fiyat"))

if PET:
    d = yeni(); kos(SetSahte(), "oku", d, "")
    kontrol("oku: kategori ozellikleri yazilir", set(json.loads(Path(d, "KATEGORI.json").read_text())) == set(KAT))
    plan(ozellik_yeni={list(KAT)[0]: ["Yok boyle"]}); s = SetSahte()
    kontrol("taslak: kategoride olmayan ozellik degeri -> yazim yok", "yok; canli" in str(kos(s, "taslak", yeni())) and not s.yazim)
    plan(aciklama=re.sub(r"We use AI tools.*?\.", "", U["aciklama"])); s = SetSahte()
    kontrol("taslak: yapay zeka beyani yoksa ilan acilmaz", kos(s, "taslak", yeni()) != 0 and not s.yazim and len(E.BEYAN_HATA) == 1)
    E.BEYAN_HATA.clear()                          # beklenen ret; kalirsa etsy_common cikista kosuyu FAIL eder
    plan()

# --- taslak
s, d = SetSahte(), yeni()
kontrol("taslak: confirm yanlis -> DUR", str(kos(s, "taslak", d, "x")).startswith("DUR") and not s.yazim)
r = kos(s, "taslak", d)
BEKLENEN = 1 + NG + 1 + 1 + len(U["ozellik_kopya"]) + len(U["ozellik_yeni"]) + FILM
kontrol("taslak: PASS, taslak kalir", r == 0 and s.ilan[YENI]["state"] == "draft")
kontrol(f"taslak: {BEKLENEN} yazim, PATCH / renk bagi yok, film {FILM}, varsa en son", len(s.yazim) == BEKLENEN and {m_ for m_, _ in s.yazim} <= {"POST", "PUT"} and not any("variation" in y for _, y in s.yazim)
        and [y.endswith("/videos") for _, y in s.yazim] == [False] * (BEKLENEN - FILM) + [True] * FILM and len(s.film.get(YENI, [])) == FILM)
kontrol("taslak: gorsel dosyalari dogru sirada", [s.dosya[i + 1].decode() for i in range(NG)] == [g["dosya"] for g in U["gorseller"]] and [html.unescape(x["alt_text"]) for x in s.ilan[YENI]["images"]] == [g["alt"] for g in U["gorseller"]])
canli = {(html.unescape(p["property_values"][0]["values"][0]), p["property_values"][1]["values"][0]): p["offerings"][0]["price"]["amount"] / 100 for p in s.inv[YENI]["products"]}
kontrol(f"taslak: {NS} secenek setin fiyatiyla (poster fiyatiyla degil)", canli == {(b, c): f for b, f in U["boylar"] for c in U["renkler"]} and len(canli) == NS)
n = len(s.yazim)
kontrol("taslak: ikinci kosu ve kontrol yazmaz", kos(s, "taslak", d) == 0 and kos(s, "kontrol", d, "") == 0 and len(s.yazim) == n)
kontrol("taslak: durum dosyasi yokken ikinci ilan acilmaz", "ayni baslikli" in str(kos(s, "taslak", yeni())) and len(s.yazim) == n)
for kes in range(1, BEKLENEN + 1):
    x, d2 = SetSahte(kes=kes), yeni()
    a, b = kos(x, "taslak", d2), kos(x, "taslak", d2)
    if a == 0 or b != 0 or len(x.ilan) != 2 or len(x.ilan[YENI]["images"]) != NG or len(x.film.get(YENI, [])) != FILM:
        kontrol(f"taslak: {kes}. yazimda kesinti toparlanir ({a} / {b})", False)
        break
else:
    kontrol(f"taslak: {BEKLENEN} kesinti noktasinin hepsi toparlanir, tek taslak, film {FILM}", True)
if FILM:
    x = SetSahte(film_gec=5)
    kontrol("taslak: film gec gorunurse bekler", kos(x, "taslak", yeni()) == 0 and len(x.film[YENI]) == 1)
    x, d2 = SetSahte(film_gec=99), yeni()
    a = kos(x, "taslak", d2)
    kontrol("taslak: film gec gorunurse DUR; sonraki kosu yeniden yuklemez", "yeniden yuklenmez" in str(a) and "yeniden yuklenmez" in str(kos(x, "taslak", d2)) and len(x.film[YENI]) == 1)
    x.film_gec = 0
    kontrol("taslak: film sonunda gorununce tamamlanir", kos(x, "taslak", d2) == 0 and len(x.film[YENI]) == 1)
    x, d2 = SetSahte(kes=BEKLENEN, kod=500, islendi=True, film_gec=5), yeni()
    a = kos(x, "taslak", d2)
    kontrol("taslak: film islendi ama 500 dondu -> ikinci film yok", a != 0 and kos(x, "taslak", d2) == 0 and len(x.film[YENI]) == 1)
    x, d2 = SetSahte(kes=BEKLENEN, kod=409, islendi=True, film_gec=20), yeni()
    kos(x, "taslak", d2); kos(x, "taslak", d2)
    kontrol("taslak: 409 belirsiz sayilir, ikinci film yok", len(x.film[YENI]) == 1)
    x, d2 = SetSahte(kes=BEKLENEN, kod=500), yeni()
    kos(x, "taslak", d2)
    kontrol("taslak: 500 ve film yok -> elle bakilir, kor tekrar yok", "elle" in str(kos(x, "taslak", d2)) and not x.film)
    x = SetSahte(film_gec=12); kos(x, "taslak", yeni())
    kontrol("taslak: gercek istek sayisi ISTEK tahmininin altinda", (20 if PET else 40) < x.gets + len(x.yazim) <= S.A.ISTEK == 200)
else:
    x, d2 = SetSahte(), yeni()
    kos(x, "taslak", d2)
    kontrol("filmsiz: istek sayisi ISTEK tahmininin altinda, durumda film kaydi yok", (20 if PET else 40) < x.gets + len(x.yazim) <= S.A.ISTEK == 200 and "film_deneme" not in Path(d2, "DURUM.json").read_text())
    n2, x.film = len(x.yazim), {YENI: [dict(video_id=9)]}
    kontrol("filmsiz: taslakta film cikarsa taslak DUR, kontrol FAIL, yazim yok", "planda yok" in str(kos(x, "taslak", d2)) and kos(x, "kontrol", d2, "") == 1
            and json.loads(Path(d2, "KONTROL.json").read_text())["kotu"] == ["film"] and len(x.yazim) == n2)
    x.film = {}
    plan(film=dict(dosya="F.mp4", sha256=""))
    kontrol("filmsiz: film sonradan plana girerse ayni taslaga yalniz film eklenir", kos(x, "taslak", d2) == 0 and len(x.yazim) == n2 + 1 and x.yazim[-1][1].endswith("/videos") and len(x.film[YENI]) == 1)
    plan(); p = json.loads((S.PLAN_KOK / f"set_{URUN}.json").read_text()); del p["film"]; (S.PLAN_KOK / f"set_{URUN}.json").write_text(json.dumps(p)); x = SetSahte()
    kontrol("filmsiz: planda film alani hic yoksa DUR", "film alani yok" in str(kos(x, "taslak", yeni())) and not x.yazim)
    plan()
for ad, boz in {"galeri sirasi": lambda x: x.ilan[YENI]["images"][0].update(alt_text="z"), "taslak degil": lambda x: x.ilan[YENI].update(state="active"),
                "iki film": lambda x: x.film.update({YENI: [{}, {}]})}.items():
    x, d2 = SetSahte(), yeni(); kos(x, "taslak", d2); x.film = {}; boz(x); n2 = len(x.yazim)
    j = json.loads(Path(d2, "DURUM.json").read_text()); j.pop("film_deneme", None); Path(d2, "DURUM.json").write_text(json.dumps(j))        # deneme kaydi yokken de korumalar tek basina durdurmali
    S.film_yukle.durum = str(Path(d2, "DURUM.json")); api = S.Istemci(Token()); api.lid = str(YENI)
    try:
        S.film_yukle(api, "1", str(YENI), None); ok = False
    except SystemExit as e:
        ok = str(e.code).startswith("DUR")
    kontrol(f"film: {ad} -> yukleme yok", ok and len(x.yazim) == n2)
x = SetSahte(bozuk=dict(state="active"))
kontrol("taslak: ilan taslak donmezse baska yazim yok", "taslak degil" in str(kos(x, "taslak", yeni())) and len(x.yazim) == 1)
x = SetSahte(kota=S.A.ISTEK + E.KOTA_SINIRI - 1)
kontrol("taslak: kota az -> DUR", "kalan kota" in str(kos(x, "taslak", yeni())) and not x.yazim)
for ad in [U["gorseller"][-1]["dosya"], *([U["film"]["dosya"]] if FILM else [])]:
    plan(); Path(MEDYA, ad).write_bytes(b"baska"); x = SetSahte()
    kontrol(f"taslak: {ad} onaylanandan farkli -> yazim yok", "onaylanandan farkli" in str(kos(x, "taslak", yeni())) and not x.yazim)
plan(aciklama=U["aciklama"] + " premium"); x = SetSahte()
kontrol("taslak: yasak ifade -> yazim yok", "yasak" in str(kos(x, "taslak", yeni())) and not x.yazim)
plan()

# --- kontrol bozulmalari yakalar
for ad, boz in {"film": lambda x: x.film.pop(YENI) if FILM else x.film.update({YENI: [dict(video_id=9)]}), "renk_gorsel": lambda x: x.bag.update({YENI: [dict(value_id=1, image_id=2)]}), "gorsel_sayi_alt": lambda x: x.ilan[YENI]["images"].pop(),
                "secenek_fiyat": lambda x: x.inv[YENI]["products"][0]["offerings"][0]["price"].update(amount=4321), "durum": lambda x: x.ilan[YENI].update(state="active"),
                "soru": lambda x: x.soru[YENI].pop(),
                **{f"soru:{n_}": (lambda x, i=i, a=a, v=v: x.soru[YENI][i].update({a: v})) for n_, i, a, v in (
                    ("zorunluluk", len(U["sorular"]) - 2, "required", not U["sorular"][-2]["required"]), ("azami", 1, "max_allowed_characters", 12),
                    ("aciklama", 1, "instructions", "x"), ("liste", 2, "options", U["sorular"][2]["options"][1:]))},
                **{a: (lambda x, y=y, v=v: x.ilan[YENI].update({y: v})) for a, y, v in (
                    ("baslik", "title", "x"), ("aciklama", "description", "x"), ("etiket", "tags", U["etiketler"][:-1]), ("malzeme", "materials", ["ink"]), ("kategori", "taxonomy_id", 1),
                    ("bolum", "shop_section_id", 1), ("ortak", "production_partners", []), ("ayar_shipping_profile_id", "shipping_profile_id", 1), ("ayar_return_policy_id", "return_policy_id", 1))},
                "gorsel_boy": lambda x: x.ilan[YENI]["images"][3].update(full_width=1000), "ozellik": lambda x: x.cok.pop() if PET else x.oz[YENI].popitem(),
                "ozellik:fazla": lambda x: x.cok.append(dict(property_id=46803063659, property_name="Holiday", value_ids=[35], values=["Christmas"], scale_id=None)) if PET else x.oz[YENI].update(Fazla=(7, 7, "x"))}.items():
    ad = ad.split(":")[0]
    t = copy.deepcopy(s); boz(t); d2 = yeni(); Path(d2, "DURUM.json").write_text(Path(d, "DURUM.json").read_text())
    r = kos(t, "kontrol", d2)
    kontrol(f"kontrol: {ad} bozulursa FAIL", r == 1 and ad in json.loads(Path(d2, "KONTROL.json").read_text())["kotu"])

# --- izin: yayin yolu yok
api = S.Istemci(Token()); api.lid = str(YENI)
try:
    api.yayin_izni = True
    ok = False
except AttributeError:
    ok = True
kontrol("izin: yayin izni acilamaz", ok)
for ad, f in {"yayin": lambda: api.patch(f"/shops/1/listings/{YENI}", M.yayin_govde()), "baska ilana film": lambda: api.post_file("/shops/1/listings/5/videos", files={}),
              "referansa film": lambda: api.post_file(f"/shops/1/listings/{REF}/videos", files={}), "silme": lambda: api.delete(f"/listings/{YENI}"), "ikinci taslak": lambda: api.post("/shops/1/listings", {})}.items():
    try:
        f(); ok = False
    except SystemExit as e:
        ok = str(e.code).startswith("YASAK")
    kontrol(f"izin: {ad} engelli", ok)
api.lid = str(REF)
try:
    api.post_file(f"/shops/1/listings/{REF}/videos", files={}); ok = False
except SystemExit as e:
    ok = str(e.code).startswith("YASAK")
kontrol("izin: kimlik referans ilana ayarli olsa bile film engelli", ok)
kod = (BURASI / "set_ilan_ac.py").read_text(encoding="utf-8")
kontrol("kod: patch cagrisi yok", not re.search(r"\.patch\(|\"PATCH\"|A\.yayin\(", kod))

print(f"\n{'FAIL ' + str(HATA) if HATA else 'HEPSI PASS'}")
sys.exit(1 if HATA else 0)
