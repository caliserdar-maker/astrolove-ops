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
LINK = re.findall(r"listing/(\d+)", U["aciklama"] + U.get("aciklama_yayin", ""))
NG, NS = len(U["gorseller"]), len(U["boylar"]) * len(U["renkler"])
FILM = int(bool(U["film"]))
PET = {"kedi": "cat", "kopek": "dog"}.get(URUN)          # tek poster: 13 boy, 10 gorsel, sahibin adi istege bagli
FIYAT_ANA = [37.49, 49.99, 54.99, 62.49, 68.74, 74.99, 81.24, 87.49, 99.99, 124.99, 49.99, 62.49, 81.24]      # canli ana poster 4647046047 (envanter-oku 51421375951)
BOYLAR = ['5×7"', '8×10"', '11×14"', '12×16"', '12×18"', '16×20"', '16×24"', '18×24"', '20×30"', '24×36"', "A4", "A3", "A2"] if PET else ['8×10"', '11×14"', '12×16"', '12×18"', '16×20"', '16×24"', '18×24"']
OZ.update({"Art subject": (400394338806, 2534, "Zodiac"), "Orientation": (406291158455, 3460, "Vertical")})
# set basina onayli degerler: fiyatlar, isim / mesaj sinirlari, onayli metnin ozeti, film var mi
ONAYLI = {"uclu": ([74.99, 87.49, 99.99, 99.99, 112.49, 124.99, 124.99], [None, 11, None, 11, 35], "c35ff78b3743b5cc24dfd9155627f637895132c4afaf5262d12425711630f466", 1),
          "ikili": ([62.49, 74.99, 87.49, 87.49, 99.99, 112.49, 112.49], [None, 11, None, 11], "1dc76e915b4a50366b85a8722d24ed1259db81acc8b7e96405b35035b4f7e036", 1),
          "kedi": (FIYAT_ANA, [None, 11, None, 11, 35], "60249f631c7bae1dd89d46a7c104a0a9cc93052f2c82a9a53dd37384eb887c0b", 0),
          "kopek": (FIYAT_ANA, [None, 11, None, 11, 35], "f211848da9c7f89719f9ba30c50a7ab173b1a335ab5c502e94058611f858b067", 0)}[URUN]
KAT = {a: {d: 900 + i for i, d in enumerate([*v, "Baska"])} for a, v in U["ozellik_yeni"].items()}
yeni = lambda: tempfile.mkdtemp()     # noqa: E731
HZ = 510          # sahte magazada 5-10 is gunluk tanimin no'su (referans poster 4: 4-7)


def durum(d_):
    return json.loads(Path(d_, "DURUM.json").read_text())


class SetSahte(Sahte):
    def __init__(self, film_gec=0, islendi=False, **k):
        super().__init__(**k)
        self.inv[REF] = self._inv([(html.escape(b), r, f, 999) for b, f in [*U["referans_boylar"], ['24×30"', 93.74]] for r in U["renkler"]])
        self.tanim = [dict(readiness_state_id=n_, readiness_state="made_to_order", min_processing_days=a_, max_processing_days=b_) for n_, a_, b_ in ((4, 4, 7), (HZ, 5, 10))]
        self.cok, self.islendi, self.gets, self.film, self.film_gec, self.link = [], islendi, 0, {}, film_gec, {x: "active" for x in LINK}

    def request(self, method, url, **k):
        yol = url.replace(E.API, "")
        self.gets += method == "GET"
        if method == "GET" and yol == "/shops/1/readiness-state-definitions":
            return Yanit(dict(count=len(self.tanim), results=self.tanim), self.kota)
        if method == "PUT" and yol == f"/listings/{YENI}/inventory":          # ust sinif referansin 4 no'lu tanimini bekler: once gelen no saklanir
            no = {p_["offerings"][0]["readiness_state_id"] for p_ in k["json"]["products"]}
            assert len(no) == 1, no
            y_ = super().request(method, url, **dict(k, json=dict(k["json"], products=[dict(p_, offerings=[dict(p_["offerings"][0], readiness_state_id=4)]) for p_ in k["json"]["products"]])))
            if y_.status_code == 200:
                for p_ in self.inv[YENI]["products"]:
                    p_["offerings"][0]["readiness_state_id"] = min(no)
            return y_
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
        m2 = re.fullmatch(rf"/shops/1/listings/{YENI}/videos/(\d+)", yol)
        if method == "DELETE":
            assert m2, ("beklenmeyen silme", yol)
            if self._yaz(method, yol):
                if self.islendi:
                    self.film[YENI] = []
                return Yanit({}, self.kota, self.kod)
            self.film[YENI] = [x for x in self.film[YENI] if str(x["video_id"]) != m2[1]]
            return Yanit({}, self.kota, 204)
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
        self.film.setdefault(YENI, []).append(dict(video_id=100 + len(self.yazim), height=1440, width=1440, video_state="active", video_url="https://v.etsystatic.com/x.mp4"))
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
        U["ozellik_yeni"], U["malzeme"], U["sorular"], *([U["aciklama_yayin"]] if "aciklama_yayin" in U else [])], ensure_ascii=False).encode()).hexdigest() == ONAYLI[2])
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
    kontrol("plan: beyan cumlesi var", all(E.beyan_var(U.get(a, U["aciklama"]), "en") for a in ("aciklama", "aciklama_yayin")))
kontrol("plan: metin kapisi temiz (ENGEL)", not E.metin_yasak_kapisi("POST", "/shops/1/listings", data=dict(title=U["baslik"], description=U["aciklama"] + U.get("aciklama_yayin", ""), tags=",".join(U["etiketler"]),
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
hz = lambda x: {p["offerings"][0]["readiness_state_id"] for p in x.inv[YENI]["products"]}     # noqa: E731
kontrol("hazirlik: planda 5-10, taslak o tanima baglanir (referansin 4-7'sine degil)", U["hazirlik_gun"] == [5, 10] and hz(s) == {HZ})
n = len(s.yazim)
kontrol("taslak: ikinci kosu ve kontrol yazmaz", kos(s, "taslak", d) == 0 and kos(s, "kontrol", d, "") == 0 and len(s.yazim) == n)
kontrol("taslak: durum dosyasi yokken ikinci ilan acilmaz", "ayni baslikli" in str(kos(s, "taslak", yeni())) and len(s.yazim) == n)
x = copy.deepcopy(s)
for p in x.inv[YENI]["products"]:
    p["offerings"][0]["readiness_state_id"] = 4
d2 = yeni(); Path(d2, "DURUM.json").write_text(Path(d, "DURUM.json").read_text())
kontrol("hazirlik: taslak hala 4-7 ise kontrol FAIL", kos(x, "kontrol", d2, "") == 1 and json.loads(Path(d2, "KONTROL.json").read_text())["kotu"] == ["secenek_fiyat"] and len(x.yazim) == n)
x = SetSahte(); x.tanim.pop()
kontrol("hazirlik: magazada 5-10 tanimi yoksa DUR, yazim yok", "hazirlik tanimi yok" in str(kos(x, "taslak", yeni())) and not x.yazim)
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
    kontrol("taslak: film islendi ama 500 dondu -> ikinci film yok, film sahiplenilmez", a != 0 and "cevabi alinamamis" in str(kos(x, "taslak", d2)) and not setattr(x, "film_gec", 0) and "sahiplenilmez" in str(kos(x, "taslak", d2)) and len(x.film[YENI]) == 1 and "film_no" not in durum(d2))
    plan(film=dict(dosya="F.mp4", sha256="", video_id=x.film[YENI][0].get("video_id")))
    x.film[YENI][0].update(video_state="active", video_url="u")
    kontrol("taslak: film gozle teyit edilip numarasi plana yazilinca tamamlanir", kos(x, "taslak", d2) == 0 and len(x.film[YENI]) == 1)
    plan()
    x, d2 = SetSahte(kes=BEKLENEN, kod=409, islendi=True, film_gec=20), yeni()
    kos(x, "taslak", d2); kos(x, "taslak", d2)
    kontrol("taslak: 409 belirsiz sayilir, ikinci film yok", len(x.film[YENI]) == 1)
    x, d2 = SetSahte(kes=BEKLENEN, kod=500), yeni()
    kos(x, "taslak", d2)
    kontrol("taslak: 500 ve film yok -> elle bakilir, kor tekrar yok", "elle" in str(kos(x, "taslak", d2)) and not x.film)
    x = SetSahte(film_gec=12); kos(x, "taslak", yeni())
    kontrol("taslak: gercek istek sayisi ISTEK tahmininin altinda", (20 if PET else 40) < x.gets + len(x.yazim) <= S.A.ISTEK == 200 + S.E.KAPAT_ISTEK)
else:
    x, d2 = SetSahte(), yeni()
    kos(x, "taslak", d2)
    kontrol("filmsiz: istek sayisi ISTEK tahmininin altinda, durumda film kaydi yok", (20 if PET else 40) < x.gets + len(x.yazim) <= S.A.ISTEK == 200 + S.E.KAPAT_ISTEK and "film_deneme" not in Path(d2, "DURUM.json").read_text())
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
kontrol("taslak: ilan yayinda donerse hemen kapatilir, baska yazim yok", "taslak degil" in str(kos(x, "taslak", yeni())) and x.yazim[1:] == [("PATCH", f"/shops/1/listings/{YENI}")] and x.ilan[YENI]["state"] == "inactive")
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
except SystemExit as e:
    ok = "yalniz --mod yayin" in str(e.code) and not api.yayin_izni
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
kontrol("kod: tek patch cagrisi, yalniz yayin()'da", len(re.findall(r"\.patch\(", kod)) == 1 and kod.index("def yayin(") < kod.index(".patch(") < kod.index("def linkler(") and "A.yayin(" not in kod)

# --- yenile + yayin: taslak ESKI planla acilir, sonra yeni plan (yeni gorseller, alt metin, film, aciklama)
ESKI_SHA, YENI_FILM = hashlib.sha256(b"film").hexdigest(), dict(dosya="YENI.mp4", sha256="")
METIN2 = U["aciklama"].replace("\n", "\nNew line for the test.\n", 1)


eski_no_ = [0]


def eski_taslak(**k):
    plan(film=dict(dosya="ESKI.mp4", sha256=""), aciklama_yayin=METIN2); x, d_ = SetSahte(**k), yeni()
    assert kos(x, "taslak", d_) == 0 and len(x.film[YENI]) == 1 and durum(d_)["film_no"] == str(x.film[YENI][0]["video_id"])
    eski_no_[0] = x.film[YENI][0]["video_id"]
    return x, d_


def yeni_plan(film=YENI_FILM, film_eski=dict(dosya="ESKI.mp4", sha256="e" * 64), **ek):
    """1. gorselin dosyasi, 2. gorselin alt metni degisir; test filminin icerigi hep b"film": ayirt etmek icin 'film_eski' ozeti durum dosyasina yazilir"""
    plan(film=copy.deepcopy(film), aciklama_yayin=METIN2)
    y_ = S.PLAN_KOK / f"set_{URUN}.json"; p_ = json.loads(y_.read_text())
    Path(MEDYA, p_["gorseller"][0]["dosya"]).write_bytes(b"yeni kapak"); p_["gorseller"][0]["sha256"] = hashlib.sha256(b"yeni kapak").hexdigest()
    p_["gorseller"][1].update(alt_eski=p_["gorseller"][1]["alt"], alt="Changed text for photo two")
    p_.update(film_eski=film_eski and dict(film_eski, video_id=eski_no_[0]), **ek); y_.write_text(json.dumps(p_, ensure_ascii=False))


def film_kaydi(d_, sha):
    y_ = Path(d_, "DURUM.json"); y_.write_text(json.dumps({k: v for k, v in dict(json.loads(y_.read_text()), film_deneme=sha).items() if k != "film_no"}))     # canli DURUM'da film_no yok (eski surum yazdi)


def senaryo(**k):
    x, d_ = eski_taslak(**k); film_kaydi(d_, "e" * 64); yeni_plan()
    return x, d_


HAZIR = S.siparis_hazir
KOP = ConnectionError("baglanti koptu")
YCONF = S.ONAY["yayin"]
x, d2 = senaryo(); n2, eski_no = len(x.yazim), x.film[YENI][0]["video_id"]
kontrol("yayin: eski gorsel / film dururken DUR", "once --mod yenile" in str(kos(x, "yayin", d2, YCONF)) and len(x.yazim) == n2)
kontrol("taslak: ilanda eski film varken basari demez", kos(x, "taslak", d2) != 0 and len(x.yazim) == n2)
kontrol("yenile: confirm yanlis -> DUR", all(str(kos(x, "yenile", d2, c_)).startswith("DUR") for c_ in ("x", "", S.CONFIRM)) and str(kos(x, "yenile", d2, YCONF)).startswith("DUR") and len(x.yazim) == n2)
r = kos(x, "yenile", d2, S.ONAY["yenile"])
kontrol("yenile: PASS, yalniz 2 gorsel + film sil + film yukle, taslak kalir, metin degismez", r == 0 and [m_ for m_, _ in x.yazim[n2:]] == ["POST", "POST", "DELETE", "POST"] and x.yazim[-2][1].endswith(f"/videos/{eski_no}")
        and x.ilan[YENI]["state"] == "draft" and len(x.film[YENI]) == 1 and x.film[YENI][0]["video_id"] != eski_no and x.dosya[1] == b"yeni kapak" and html.unescape(x.ilan[YENI]["description"]) == U["aciklama"])


def cikaran(x_, n_):
    """n_. yazimdan sonra Etsy ilani kendiliginden yayina alir (bir kez)"""
    def sar(f):
        def ic(*a_, **k_):
            y_ = f(*a_, **k_)
            if len(x_.yazim) >= n_ and not cikti:
                cikti.append(1); x_.ilan[YENI]["state"] = "active"
            return y_
        return ic
    cikti = []
    x_.request, x_.post = sar(x_.request), sar(x_.post)


for i_ in range(1, 5):
    x, dy = senaryo(); ny = len(x.yazim); cikaran(x, ny + i_)
    r = kos(x, "yenile", dy, S.ONAY["yenile"])
    kontrol(f"yenile: {i_}. yazimdan sonra yayina cikarsa baska yazim yok, hemen kapatilir", r != 0 and x.yazim[ny + i_:] == [("PATCH", f"/shops/1/listings/{YENI}")] and x.ilan[YENI]["state"] == "inactive")
x, d2 = senaryo(); n2, eski_no = len(x.yazim), x.film[YENI][0]["video_id"]; kos(x, "yenile", d2, S.ONAY["yenile"])
kontrol("yenile: durum yeni filmi gosterir", durum(d2)["film_deneme"] == ESKI_SHA and "film_sil" not in durum(d2))
n3 = len(x.yazim)
kontrol("yenile: ikinci kosu yazmaz", kos(x, "yenile", d2, S.ONAY["yenile"]) == 0 and len(x.yazim) == n3)
kontrol("yayin: gercek depoda siparis anahtari / tablo hazir degilse DUR", "siparis sistemi hazir degil" in str(kos(x, "yayin", d2, YCONF)) and len(x.yazim) == n3)
S.siparis_hazir = lambda lid: []
def dk(d_, **ek):
    """durum dosyasinin bozulmus kopyasi"""
    y_ = yeni(); Path(y_, "DURUM.json").write_text(json.dumps(dict(durum(d_), **ek))); return y_


D_ = durum(d2)
for ad, ek, ne in (("yalniz film kaydi eski", dict(film_deneme="e" * 64), "gorsel ya da film"), ("yalniz gorsel ozeti eski", dict(gorsel=dict(D_["gorsel"], **{"4": "0"})), "gorsel ya da film"),
                   ("film numarasi baska", dict(film_no="5"), "hazir film degil")):
    kontrol(f"yayin: {ad} -> DUR, yazim yok", ne in str(kos(x, "yayin", dk(d2, **ek), YCONF)) and len(x.yazim) == n3)
yeni_plan(kullanilmaz=[hashlib.sha256(b"yeni kapak").hexdigest()])
kontrol("yayin: kullanilmaz listesindeki gorsel -> DUR", "gorsel ya da film" in str(kos(x, "yayin", d2, YCONF)) and len(x.yazim) == n3)
yeni_plan()
t = copy.deepcopy(x); t.ilan[888] = dict(t.ilan[YENI], listing_id=888)
kontrol("yayin: ayni baslikta ikinci taslak -> DUR", "tek taslak yok" in str(kos(t, "yayin", d2, YCONF)) and len(t.yazim) == n3)


class Kopan(SetSahte):
    """yontem istegi islenir (isle) ya da islenmez, sonra 'kod' doner (None: baglanti kopar); 'tam' kez"""
    def ayarla(self, yontem, kod, isle, kez=99):
        self.k_ = [yontem, kod, isle, kez]
        return self

    def request(self, method, url, **k):
        if getattr(self, "k_", None) and self.k_[0] == method and self.k_[3] > 0:
            self.k_[3] -= 1
            self.an_ = durum(self.klasor)
            if self.k_[2]:
                super().request(method, url, **k)
            else:
                self.yazim.append((method, "red"))
            if self.k_[1] is None:
                raise KOP
            return Yanit({}, self.kota, self.k_[1])
        return super().request(method, url, **k)


def kos2(s_, *a):
    try:
        return kos(s_, *a)
    except ConnectionError:
        return "koptu"


for kod, isle, son in ((None, True, "active"), (500, True, "active"), (400, False, "draft"), (500, False, "draft"), (None, False, "draft")):
    t, d3 = copy.deepcopy(x), dk(d2); t.__class__ = Kopan; t.klasor = d3; t.ayarla("PATCH", kod, isle)
    a = kos2(t, "yayin", d3, YCONF); t.k_ = None
    b = kos(t, "kontrol", d3, "")
    kontrol(f"yayin: PATCH {kod} (islendi {isle}) -> basari denmez, kayit PATCH'ten once yazili, kontrol gercek hali ({son}) okur", a != 0 and t.an_.get("yayin_deneme") is True and t.ilan[YENI]["state"] == son and b == 0
            and json.loads(Path(d3, "KONTROL.json").read_text())["canli"]["state"] == son)
    kontrol(f"yayin: PATCH {kod} (islendi {isle}) -> yayin kaydi yalniz kesin rette geri alinir", ("yayin_deneme" in durum(d3)) == (kod != 400))
    if son == "draft":
        kontrol(f"yayin: PATCH {kod} sonrasi yeniden kosulunca yayinlar", kos(t, "yayin", d3, YCONF) == 0 and t.ilan[YENI]["state"] == "active")
t, d3 = copy.deepcopy(x), dk(d2); t.kes = None
_r = t.request
t.request = lambda m_, u_, **k_: (_r(m_, u_, **k_), t.soru[YENI].pop() if m_ == "PATCH" and t.soru[YENI] else None)[0]
kontrol("yayin: yayindan sonra canli bozuksa cikis 1", kos(t, "yayin", d3, YCONF) == 1 and t.ilan[YENI]["state"] == "active")
for ad, boz in {"film islemede / reddedilmis": lambda t: t.film[YENI][0].update(video_state="flagged"), "film adresi bos": lambda t: t.film[YENI][0].update(video_url=None),
                "film elle silinmis": lambda t: t.film.update({YENI: []}), "ikinci film": lambda t: t.film[YENI].append(dict(video_id=5)), "gorsel elle degismis": lambda t: t.ilan[YENI]["images"][3].update(listing_image_id=1),
                "fiyat bozuk": lambda t: t.inv[YENI]["products"][0]["offerings"][0]["price"].update(amount=4321), "zaten yayinda": lambda t: t.ilan[YENI].update(state="active"),
                "kota az": lambda t: setattr(t, "kota", S.YAYIN_ISTEK + E.KOTA_SINIRI - 1), "link yayinda degil": lambda t: t.link.update({re.findall(r"listing/(\d+)", METIN2)[-1]: "inactive"})}.items():
    t = copy.deepcopy(x); boz(t)
    kontrol(f"yayin: {ad} -> DUR, yazim yok", str(kos(t, "yayin", d2, YCONF)).startswith("DUR") and len(t.yazim) == n3)
# --- yenile_yayin: tek onayla once yenile, sonra yayin
YY = S.ONAY["yenile_yayin"]
YAZ_ = ["POST", "POST", "DELETE", "POST"]
x2, d5 = senaryo(); m0 = len(x2.yazim)
kontrol("yenile_yayin: confirm yanlis -> DUR", all(str(kos(x2, "yenile_yayin", d5, c_)).startswith("DUR") for c_ in ("", S.CONFIRM, S.ONAY["yenile"], YCONF)) and len(x2.yazim) == m0)
kontrol("yenile_yayin: gorsel + film, sonra tek PATCH; canli geri okuma temiz", kos(x2, "yenile_yayin", d5, YY) == 0 and [m_ for m_, _ in x2.yazim[m0:]] == [*YAZ_, "PATCH"]
        and x2.ilan[YENI]["state"] == "active" and html.unescape(x2.ilan[YENI]["description"]) == METIN2 and len(x2.film[YENI]) == 1 and durum(d5)["yayin_deneme"] is True)
m1 = len(x2.yazim)
kontrol("yenile_yayin: yayindan sonra yeniden kosulursa DUR, yazim yok", str(kos(x2, "yenile_yayin", d5, YY)).startswith("DUR") and len(x2.yazim) == m1 and x2.ilan[YENI]["state"] == "active")
for ad, ne, boz in (("taslak hala 4-7", "secenek_fiyat", lambda t: [p_["offerings"][0].update(readiness_state_id=4) for p_ in t.inv[YENI]["products"]]), ("magazada 5-10 tanimi yok", "hazirlik tanimi yok", lambda t: t.tanim.pop())):
    for mod_ad in ("yenile", "yenile_yayin"):
        t, d5 = senaryo(); m0 = len(t.yazim); boz(t); r = kos(t, mod_ad, d5, S.ONAY[mod_ad])
        kontrol(f"hazirlik: {mod_ad}, {ad} -> ILK yazimdan once DUR", ne in str(r) and str(r).startswith("DUR") and len(t.yazim) == m0 and t.ilan[YENI]["state"] == "draft")
t, d5 = senaryo(); assert kos(t, "yenile", d5, S.ONAY["yenile"]) == 0
m0 = len(t.yazim); [p_["offerings"][0].update(readiness_state_id=4) for p_ in t.inv[YENI]["products"]]
r = kos(t, "yayin", d5, YCONF)
kontrol("hazirlik: yayin, taslak hala 4-7 -> DUR, yazim yok", "taslak kontrolu temiz degil" in str(r) and len(t.yazim) == m0)
for ad, boz, ne in (("siparis hazir degil", lambda t: setattr(S, "siparis_hazir", lambda lid: ["anahtar kapali"]), "siparis sistemi"), ("ikinci taslak", lambda t: t.ilan.update({888: dict(t.ilan[YENI], listing_id=888)}), "tek taslak"),
                    ("yayin metni yasak", lambda t: yeni_plan(aciklama_yayin=METIN2 + " premium"), "yasak"), ("kota yalniz yenilemeye yeter", lambda t: setattr(t, "kota", S.A.ISTEK + S.YAYIN_ISTEK + E.KOTA_SINIRI - 1), "kalan kota"),
                    ("fiyat bozuk", lambda t: t.inv[YENI]["products"][0]["offerings"][0]["price"].update(amount=4321), "beklenen degil"), ("yayinda", lambda t: t.ilan[YENI].update(state="active"), "taslak")):
    t, d5 = senaryo(); m0 = len(t.yazim); boz(t); r = kos(t, "yenile_yayin", d5, YY); S.siparis_hazir = lambda lid: []; yeni_plan()
    kontrol(f"yenile_yayin: {ad} -> ILK yazimdan once DUR", ne in str(r) and len(t.yazim) == m0)
for i_ in range(1, 5):
    t, d5 = senaryo(); m0 = len(t.yazim); cikaran(t, m0 + i_); r = kos(t, "yenile_yayin", d5, YY)
    kontrol(f"yenile_yayin: {i_}. yazimdan sonra kendiliginden yayina cikarsa kapatilir, yayin istegi gitmez", r != 0 and t.yazim[m0 + i_:] == [("PATCH", f"/shops/1/listings/{YENI}")] and t.ilan[YENI]["state"] == "inactive" and "yayin_deneme" not in durum(d5))
t, d5 = senaryo(); m0 = len(t.yazim); _p = t.post
t.post = lambda *a_, **k_: (_p(*a_, **k_), [v_.update(video_state="processing") for v_ in t.film[YENI]])[0]
kontrol("yenile_yayin: film Etsy'de hazir degil -> yayinlanmaz, taslak kalir", kos(t, "yenile_yayin", d5, YY) != 0 and t.ilan[YENI]["state"] == "draft" and [m_ for m_, _ in t.yazim[m0:]] == YAZ_)
t.post = _p; t.film[YENI][0]["video_state"] = "active"; m1 = len(t.yazim)
kontrol("yenile_yayin: film hazir olunca yeniden kosulur, yalniz PATCH", kos(t, "yenile_yayin", d5, YY) == 0 and [m_ for m_, _ in t.yazim[m1:]] == ["PATCH"] and t.ilan[YENI]["state"] == "active")
t, d5 = senaryo(); m0 = len(t.yazim); _k = S.siparis_hazir; say_ = []
S.siparis_hazir = lambda lid: (say_.append(1), t.ilan[YENI].update(state="active") if len(say_) == 2 else None)[0] or []
r = kos(t, "yenile_yayin", d5, YY); S.siparis_hazir = _k
kontrol("yenile_yayin: yenileme ile yayin istegi arasinda ilan kendiliginden yayina cikarsa kapatilir, yayin istegi gitmez", r != 0 and [m_ for m_, _ in t.yazim[m0:]] == [*YAZ_, "PATCH"] and t.ilan[YENI]["state"] == "inactive"
        and "yayin_deneme" not in durum(d5) and html.unescape(t.ilan[YENI]["description"]) == U["aciklama"])
t, d5 = senaryo(); m0 = len(t.yazim); t.film[YENI][0]["video_id"] = 424242
kontrol("yenile: ilandaki film plandaki eski film degilse gorsel de yazilmaz", "eski film degil" in str(kos(t, "yenile", d5, S.ONAY["yenile"])) and len(t.yazim) == m0)
for kod, isle, son in ((None, True, "active"), (500, True, "active"), (500, False, "draft"), (400, False, "draft")):
    t, d5 = senaryo(); m0 = len(t.yazim); t.__class__ = Kopan; t.klasor = d5; t.ayarla("PATCH", kod, isle); r = kos2(t, "yenile_yayin", d5, YY)
    kontrol(f"yenile_yayin: PATCH {kod} (islendi {isle}) -> basari denmez, onayli yayin geri kapatilmaz ({son})", r != 0 and t.an_.get("yayin_deneme") is True and t.ilan[YENI]["state"] == son
            and ("yayin_deneme" in durum(d5)) == (kod != 400) and all(m_ == "PATCH" for m_, _ in t.yazim[m0 + 4:]))
t, d5 = senaryo(); m0 = len(t.yazim); t.film[YENI][0]["video_id"] = 424242; t.film_gec = 1
r = str(kos(t, "yenile", d5, S.ONAY["yenile"]))
kontrol("yenile: baska film ilk okumada gorunmezse de silinmez", "silinmez" in r and t.film_gec == 0 and not any("/videos" in y_ for _, y_ in t.yazim[m0:]) and len(t.film[YENI]) == 1)
t, d5 = senaryo(); mod_ = []; _y = S.A.gorsel_yaz
S.A.gorsel_yaz = lambda api, *a_: (mod_.append(api.yayin_modu), _y(api, *a_))[1]
kontrol("yenile_yayin: yenileme sirasinda yayin kapali", kos(t, "yenile_yayin", d5, YY) == 0 and mod_ == [False]); S.A.gorsel_yaz = _y
# --- soru yardim yazisi (yenile)
S5 = copy.deepcopy(U["sorular"]); S5[1]["instructions"] = "New help text."
t, d5 = senaryo(); m0 = len(t.yazim); yeni_plan(sorular=S5)
kontrol("yenile: yalniz yardim yazisi farkli -> sorular bir kez yazilir", kos(t, "yenile", d5, S.ONAY["yenile"]) == 0 and len([1 for _, y_ in t.yazim[m0:] if "/personalization" in y_]) == 1 and t.ilan[YENI]["state"] == "draft"
        and S.A.soru_ozeti(t.soru[YENI]) == S.A.soru_ozeti(S5))
for ad, ek in (("turu", dict(question_type="dropdown")), ("secenegi", dict(options=[dict(label="Aries")])), ("adi", dict(question_text="Other")), ("siniri", dict(max_allowed_characters=12)), ("zorunlulugu", dict(required=False))):
    S6 = copy.deepcopy(S5); S6[1].update(ek); t, d5 = senaryo(); m0 = len(t.yazim); yeni_plan(sorular=S6)
    kontrol(f"yenile: soru {ad} da farkli -> DUR, yazim yok", "sorulari plandakinden" in str(kos(t, "yenile", d5, S.ONAY["yenile"])) and len(t.yazim) == m0)
t, d5 = senaryo(); m0 = len(t.yazim); yeni_plan(sorular=S5); t.inv[YENI]["products"][0]["offerings"][0]["price"].update(amount=4321)
kontrol("yenile: yardim yazisi farki yaninda fiyat da bozuksa DUR, yazim yok", "secenek_fiyat" in str(kos(t, "yenile", d5, S.ONAY["yenile"])) and len(t.yazim) == m0)
yeni_plan(); t, d5 = senaryo(); m0 = len(t.yazim); d5 = dk(d5, yayin_deneme=True)
kontrol("yenile_yayin: yayin istegi kaydi varsa (ilan hala taslak) DUR, yazim yok", "daha once gonderilmis" in str(kos(t, "yenile_yayin", d5, YY)) and len(t.yazim) == m0)
S6 = copy.deepcopy(S5); S6[1]["instructions"] = "Museum quality."; t, d5 = senaryo(); m0 = len(t.yazim); yeni_plan(sorular=S6)
kontrol("yenile: yardim yazisinda yasak ifade -> yazim yok", "yasak" in str(kos(t, "yenile", d5, S.ONAY["yenile"])) and len(t.yazim) == m0)
yeni_plan()
yeni_plan(aciklama_yayin=METIN2 + " premium")
kontrol("yayin: yeni metinde yasak ifade -> yazim yok", "yasak" in str(kos(x, "yayin", d2, YCONF)) and len(x.yazim) == n3)
yeni_plan()
kontrol("yayin: confirm yanlis -> DUR", str(kos(x, "yayin", d2)).startswith("DUR") and str(kos(x, "yayin", d2, "")).startswith("DUR") and len(x.yazim) == n3)
r = kos(x, "yayin", d2, YCONF)
kontrol("yayin: PASS, tek PATCH, yayinda, yeni metin", r == 0 and x.yazim[n3:] == [("PATCH", f"/shops/1/listings/{YENI}")] and x.ilan[YENI]["state"] == "active" and html.unescape(x.ilan[YENI]["description"]) == METIN2)
kontrol("yayin: durum kaydi yayin istegini gosterir", durum(d2).get("yayin_deneme") is True)
kontrol("yayin: ikinci kez DUR; kontrol yayindaki ilani okur; yenile yayinda yazmaz", str(kos(x, "yayin", d2, YCONF)).startswith("DUR") and kos(x, "kontrol", d2, "") == 0 and str(kos(x, "yenile", d2, S.ONAY["yenile"])).startswith("DUR") and len(x.yazim) == n3 + 1)
S.siparis_hazir = HAZIR
for kes in range(1, 5):
    for kod, isl in ((400, False), (500, False), (500, True)):
        if kes < 3 or (kes == 4 and kod == 500):
            continue                                # gorsel kesintisi asagida; film yuklemede belirsiz cevap kilitli kalir (ayri test)
        x, d2 = senaryo(kod=kod, islendi=isl); x.kes = len(x.yazim) + kes
        a, b = kos(x, "yenile", d2, S.ONAY["yenile"]), kos(x, "yenile", d2, S.ONAY["yenile"])
        kontrol(f"yenile: {kes}. yazimda {kod} (islendi {isl}) -> toparlanir, tek film", b == 0 and len(x.film[YENI]) == 1 and x.dosya[1] == b"yeni kapak" and durum(d2)["film_deneme"] == ESKI_SHA)
for kes in (1, 2):
    x, d2 = senaryo(); x.kes = len(x.yazim) + kes
    a, b = kos(x, "yenile", d2, S.ONAY["yenile"]), kos(x, "yenile", d2, S.ONAY["yenile"])
    kontrol(f"yenile: {kes}. gorselde kesinti toparlanir, film o ana dek durur", a != 0 and b == 0 and len(x.film[YENI]) == 1 and len(x.ilan[YENI]["images"]) == NG)
for kod, isle in ((None, True), (500, True), (None, False), (500, False), (400, False)):
    x, d2 = senaryo(); x.__class__ = Kopan; x.klasor = d2; x.ayarla("DELETE", kod, isle)
    a = kos2(x, "yenile", d2, S.ONAY["yenile"]); x.k_ = None; ara = len(x.film[YENI])
    kontrol(f"yenile: DELETE {kod} (islendi {isle}) -> basari denmez, silme kaydi once yazili, sonra tek yeni film", a != 0 and x.an_.get("film_sil") == eski_no_[0] and ara == (0 if isle else 1)
            and kos(x, "yenile", d2, S.ONAY["yenile"]) == 0 and [f["video_id"] != eski_no_[0] for f in x.film[YENI]] == [True])
x, d2 = senaryo(); _s = x.request; geri_ = [3]


def gec_silinen(m_, u_, **k_):
    """silinen film listede 3 okuma daha gorunur"""
    if m_ == "GET" and u_.endswith(f"/listings/{YENI}/videos") and not x.film[YENI] and geri_[0] and any(y[0] == "DELETE" for y in x.yazim):
        geri_[0] -= 1
        return Yanit(dict(results=[dict(video_id=eski_no_[0], video_state="active", video_url="u")]), x.kota)
    return _s(m_, u_, **k_)


x.request = gec_silinen
kontrol("yenile: silinen film gec kaybolursa bekler, yeni film sonra yuklenir", kos(x, "yenile", d2, S.ONAY["yenile"]) == 0 and geri_[0] == 0 and len(x.film[YENI]) == 1)
x, d2 = senaryo(); _p = x.post; _d = x.request


def kota_biter(m_, u_, **k_):
    r_ = _d(m_, u_, **k_)
    if m_ == "DELETE":
        x.kota = E.KOTA_SINIRI - 1        # sonraki okumadan sonra istek cikmaz
    return r_


x.request = kota_biter; a = kos(x, "yenile", d2, S.ONAY["yenile"]); ara = durum(d2); x.kota = 5000; x.request = _d
kontrol("yenile: kota film yuklemesinden once biterse kilitlenmez", str(a).startswith("DUR: kota") and not x.film[YENI] and kos(x, "yenile", d2, S.ONAY["yenile"]) == 0 and len(x.film[YENI]) == 1)
x, d2 = senaryo(kod=500, islendi=True); x.kes = len(x.yazim) + 4; kos(x, "yenile", d2, S.ONAY["yenile"])
kontrol("yenile: film yuklemesi islendi ama 500 -> ikinci film yok, sahiplenilmez", "sahiplenilmez" in str(kos(x, "yenile", d2, S.ONAY["yenile"])) and len(x.film[YENI]) == 1 and "film_no" not in durum(d2))
S.siparis_hazir = lambda lid: []
x, d2 = senaryo(kod=500); x.kes = len(x.yazim) + 4; a = kos(x, "yenile", d2, S.ONAY["yenile"])
x.film[YENI] = [dict(video_id=555, video_state="active", video_url="u")]; n2 = len(x.yazim)
kontrol("yanlis film: yukleme 500, sonra elle baska film -> yenile ve yayin DUR, yazim yok", a != 0 and "sahiplenilmez" in str(kos(x, "yenile", d2, S.ONAY["yenile"])) and "hazir film degil" in str(kos(x, "yayin", d2, YCONF)) and len(x.yazim) == n2)
x.film[YENI][0]["video_id"] = eski_no_[0]
kontrol("yanlis film: eski film geri gorunurse yenile ve yayin DUR", str(kos(x, "yenile", d2, S.ONAY["yenile"])).startswith("DUR") and "hazir film degil" in str(kos(x, "yayin", d2, YCONF)) and len(x.yazim) == n2)
yeni_plan(film=dict(YENI_FILM, video_id=eski_no_[0]))
kontrol("yanlis film: eski filmin numarasi teyit diye yazilsa bile kabul edilmez", str(kos(x, "yenile", d2, S.ONAY["yenile"])).startswith("DUR") and str(kos(x, "yayin", d2, YCONF)).startswith("DUR") and len(x.yazim) == n2)
yeni_plan()
for ad, liste in {"yalniz eski": lambda y_: [dict(video_id=eski_no_[0], video_state="active", video_url="u")], "eski + yeni": lambda y_: [dict(video_id=eski_no_[0], video_state="active", video_url="u")] + y_}.items():
    x, d2 = senaryo(); _s2, bayat_, ilk_ = x.request, [2], len(x.yazim)

    def bayat_liste(m_, u_, _s2=_s2, x=x, liste=liste, bayat_=bayat_, ilk_=ilk_, **k_):
        """yuklemeden sonraki ilk 2 okuma silinen filmi hala gosterir"""
        if m_ == "GET" and u_.endswith(f"/listings/{YENI}/videos") and bayat_[0] and len(x.yazim) > ilk_ and x.yazim[-1][1].endswith("/videos") and x.film[YENI]:
            bayat_[0] -= 1
            return Yanit(dict(results=liste(x.film[YENI])), x.kota)
        return _s2(m_, u_, **k_)
    x.request = bayat_liste
    kontrol(f"yenile: yukleme sonrasi liste bayat ({ad}) -> dogru numara yazilir, yayin gecer", kos(x, "yenile", d2, S.ONAY["yenile"]) == 0 and bayat_[0] == 0 and durum(d2)["film_no"] == str(x.film[YENI][0]["video_id"]) != str(eski_no_[0]) and kos(x, "yayin", d2, YCONF) == 0)
x, d2 = senaryo(); _pf = S.Istemci.post_file


def token_yok(self, path, *a_, **k_):
    if path.endswith("/videos"):
        raise SystemExit("HATA: token yenileme 500: x")
    return _pf(self, path, *a_, **k_)


S.Istemci.post_file = token_yok; a = kos(x, "yenile", d2, S.ONAY["yenile"]); S.Istemci.post_file = _pf
kontrol("yenile: film yuklemesinde token yenilenemezse kilitlenmez", str(a).startswith("HATA: token") and "film_deneme" not in durum(d2) and kos(x, "yenile", d2, S.ONAY["yenile"]) == 0 and len(x.film[YENI]) == 1)
for ad, cevap in {"numarasiz": {}, "eski numarali": None}.items():
    x, d2 = senaryo()
    S.Istemci.post_file = lambda self, path, *a_, **k_: (_pf(self, path, *a_, **k_), cevap if cevap is not None else dict(video_id=eski_no_[0]))[1] if path.endswith("/videos") else _pf(self, path, *a_, **k_)
    a = kos(x, "yenile", d2, S.ONAY["yenile"]); S.Istemci.post_file = _pf
    kontrol(f"yenile: {ad} yukleme cevabi -> DUR, numara yazilmaz", "numara gecersiz" in str(a) and "film_no" not in durum(d2) and str(kos(x, "yayin", d2, YCONF)).startswith("DUR"))
x, d2 = senaryo(); kos(x, "yenile", d2, S.ONAY["yenile"])
t = copy.deepcopy(x); t.film[YENI].append(dict(video_id=9, video_state="deleted"))
kontrol("film: Etsy 'deleted' kaydi film sayilmaz", kos(t, "kontrol", d2, "") == 0 and kos(t, "yayin", dk(d2), YCONF) == 0)
for ad, boz in {"hazir degil": dict(video_state="inactive"), "adres yok": dict(video_url=""), "baska numara": dict(video_id=9)}.items():
    t = copy.deepcopy(x); t.film[YENI][0].update(boz)
    kontrol(f"kontrol: film {ad} -> FAIL", kos(t, "kontrol", d2, "") == 1 and json.loads(Path(d2, "KONTROL.json").read_text())["kotu"] == ["film"])
t = copy.deepcopy(x); t.kota = 60 + E.KOTA_SINIRI - 1
kontrol("yayin: kota tabani 60 + 10 (sabit sayi)", "kalan kota" in str(kos(t, "yayin", d2, YCONF)) and t.ilan[YENI]["state"] == "draft")
S.siparis_hazir = HAZIR
for ad, boz in {"baska film kaydi": lambda x, d_: film_kaydi(d_, "b" * 64), "iki film": lambda x, d_: x.film[YENI].append(dict(video_id=5)), "elle konmus baska film": lambda x, d_: x.film[YENI][0].update(video_id=424242), "film elle silinmis": lambda x, d_: x.film.update({YENI: []}),
                "kayitsiz film": lambda x, d_: Path(d_, "DURUM.json").write_text(json.dumps({k: v for k, v in durum(d_).items() if k != "film_deneme"}))}.items():
    x, d2 = senaryo(); boz(x, d2); ilk_ = len(x.yazim); r = kos(x, "yenile", d2, S.ONAY["yenile"])
    kontrol(f"yenile: {ad} -> film silinmez / yuklenmez", str(r).startswith("DUR") and not any("/videos" in y for _, y in x.yazim[ilk_:]))
x, d2 = senaryo(); x.inv[YENI]["products"][0]["offerings"][0]["price"].update(amount=4321); n2 = len(x.yazim)
kontrol("yenile: taslagin baska alani bozuksa hicbir sey yazilmaz", "hicbir sey yazilmadi" in str(kos(x, "yenile", d2, S.ONAY["yenile"])) and len(x.yazim) == n2)
x, d2 = senaryo(); yeni_plan(film=dict(dosya="ESKI.mp4", sha256=""), film_eski=dict(dosya="ESKI.mp4", sha256=ESKI_SHA)); n2 = len(x.yazim)
kontrol("yenile / yayin: planda hala eski film -> DUR", "ESKI film" in str(kos(x, "yenile", d2, S.ONAY["yenile"])) and "ESKI film" in str(kos(x, "yayin", d2, YCONF)) and len(x.yazim) == n2)
yeni_plan(film=None)
kontrol("yenile: film null -> eski film silinir, yenisi yuklenmez; yayin gecer", kos(x, "yenile", d2, S.ONAY["yenile"]) == 0 and x.film[YENI] == [] and "film_deneme" not in durum(d2))
S.siparis_hazir = lambda lid: []
kontrol("yayin: filmsiz gecer", kos(x, "yayin", d2, YCONF) == 0 and x.ilan[YENI]["state"] == "active")
S.siparis_hazir = HAZIR
if True:                                                    # dort urun
    S.plan_kur.__globals__["PLAN_KOK"] = BURASI; S.plan_kur(URUN)
    LID, AN = {"uclu": ("4647162792", "set3_acik"), "ikili": ("4647261837", "set2_acik"), "kedi": ("4647289776", "hayvan_acik"), "kopek": ("4647293482", "hayvan_acik")}[URUN]
    OKU_, KAPALI_ = ("oku_hayvan", "HAYVAN_KAPALI") if PET else ("oku_set", "SET_KAPALI")
    G_ = S.siparis_hazir(LID)
    kontrol("siparis: gercek depo urunu tanir, adlar ayni; yalniz anahtar eksik olabilir", G_ in ([], [f"siparis anahtari ({AN}) kapali"]))
    import shutil
    kok_ = Path(tempfile.mkdtemp())
    for y_ in ("scripts/siparis_yeni", "scripts/siparis_onizle", "data/pod", "config"):
        shutil.copytree(S.A.KOK / y_, kok_ / y_, ignore=lambda k_, a_: [n_ for n_ in a_ if not n_.endswith((".py", "_ids.csv", "siparis_yeni.json"))])
    for ana, set_, bek in ((True, True, []), (True, [LID], [AN]), ([LID], True, ["acik"]), (True, ["1"], [AN]), (False, True, ["acik"]), (True, False, [AN])):
        (kok_ / "config/siparis_yeni.json").write_text(json.dumps({"acik": ana, AN: set_}))
        kontrol(f"siparis: anahtarlar acik={ana} {AN}={set_} -> {bek or 'hazir'}", S.siparis_hazir(LID, kok_) == [f"siparis anahtari ({a}) kapali" for a in bek])
    for set_, kapali in ((True, False), ([LID], True), (False, True)):          # siparisi okuyan gercek kod ayni ayarda ne diyor
        (kok_ / "config/siparis_yeni.json").write_text(json.dumps({"acik": True, AN: set_}))
        r_ = subprocess.run([sys.executable, "-c", "import sys; sys.path.insert(0, sys.argv[1]); import girdi\ntry:\n girdi." + OKU_ + "({'kaynak': 'etsy'}, {'listing_id': sys.argv[2], 'varyasyon': []})\nexcept girdi.Dur as e: print(e)\nexcept Exception as e: print('gecti', type(e).__name__)",
                             str(kok_ / "scripts/siparis_yeni"), LID], capture_output=True, text=True).stdout
        kontrol(f"siparis: {AN}={set_} -> siparis kodu {'kapali' if kapali else 'acik'}, yayin kapisi ayni", bool(r_) and (KAPALI_ in r_) == kapali == bool(S.siparis_hazir(LID, kok_)))
    if PET:                                                 # plandaki her burc, sahip secenegi, boy ve renk siparis kodunun kendisinden gecer
        (kok_ / "config/siparis_yeni.json").write_text(json.dumps({"acik": True, AN: True}))
        s_ = [q["question_text"] for q in S.A.PLAN["sorular"]]; o_ = lambda i: [y["label"] for y in S.A.PLAN["sorular"][i]["options"]]
        istek_ = [(o_(0)[0], o_(2)[1], b, r) for b, _ in S.A.PLAN["boylar"] for r in S.A.PLAN["renkler"]] + [(a, c, S.A.PLAN["boylar"][0][0], S.A.PLAN["renkler"][0]) for a in o_(0) for c in o_(2)]
        kalem_ = [dict(listing_id=LID, adet=1, varyasyon=[dict(ad=k_, deger=v_) for k_, v_ in ((s_[0], a), (s_[1], "Luna"), (s_[2], c), (s_[3], "" if c.startswith("No") else "Emma"), (s_[4], "Best friends"), ("Size", b), ("Primary color", r))]) for a, c, b, r in istek_]
        r_ = subprocess.run([sys.executable, "-c", "import sys, json; sys.path.insert(0, sys.argv[1]); import girdi\nfor x in json.load(sys.stdin): i = girdi.oku({'kaynak': 'etsy', 'kalemler': [x]}); assert i['hayvan'] == sys.argv[2]; print('tamam')",
                             str(kok_ / "scripts/siparis_yeni"), {"kedi": "KEDI", "kopek": "KOPEK"}[URUN]], input=json.dumps(kalem_), capture_output=True, text=True)
        kontrol(f"siparis: plandaki {len(istek_)} secim gercek siparis kodundan gecer", r_.returncode == 0 and r_.stdout.count("tamam") == len(istek_) == 13 * 6 + 12 * 13)
    (kok_ / "config/siparis_yeni.json").write_text(json.dumps({"acik": True, AN: True}))
    asil = copy.deepcopy(S.A.PLAN)
    for ad_, boz_ in (("liste", lambda P: P["sorular"][0]["options"].pop()), ("liste", lambda P: P["sorular"][2]["options"][0].update(label="No thanks")), ("soru", lambda P: P["sorular"].reverse()), ("boy", lambda P: P["boylar"].pop())):
        boz_(S.A.PLAN); g_ = S.siparis_hazir(LID, kok_); S.A.PLAN.clear(); S.A.PLAN.update(copy.deepcopy(asil))
        kontrol(f"siparis: plan bozuk ({ad_}) -> yalniz o eksik soylenir", [a.split()[0] for a in g_] == [ad_])
    S.A.PLAN["sorular"][0]["question_text"] = "x"; S.A.PLAN["renkler"] = S.A.PLAN["renkler"][1:]
    kontrol("siparis: farkli soru / renk yakalanir, bilinmeyen ilan hazir degil", len([a for a in S.siparis_hazir(LID) if "adlari" in a]) == 2 and S.siparis_hazir("777") != [])
    S.A.PLAN = asil
if URUN == "uclu":
    if (U["film"] or {}).get("sha256") == U["film_eski"]["sha256"]:
        try:
            S.yeni_film_kapisi(); ok = False
        except SystemExit:
            ok = True
        kontrol("plan: reddedilen eski filmle yayin yolu kapali", ok)
api = S.Istemci(Token()); api.lid = str(YENI)
try:
    api.delete(f"/shops/1/listings/{YENI}/videos/3"); ok = False
except SystemExit as e:
    ok = str(e.code).startswith("YASAK")
kontrol("izin: film silme yalniz bildirilen numarayla", ok)

print(f"\n{'FAIL ' + str(HATA) if HATA else 'HEPSI PASS'}")
sys.exit(1 if HATA else 0)
