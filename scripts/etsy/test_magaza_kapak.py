#!/usr/bin/env python3
"""magaza_kapak testi: ag KAPALI, gercek istemci (etsy_common), sahte requests. Kullanim: python3 scripts/etsy/test_magaza_kapak.py"""
import copy
import hashlib
import html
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
import anlasilir_metin as D  # noqa: E402  (ayni aksam ayni ilanlara yazan arac)
import magaza_kapak as M  # noqa: E402

E, K, F = M.E, M.K, M.F
E.mask = lambda v: None
E.time.sleep = F.time.sleep = K.time.sleep = M.time.sleep = lambda n: None
os.environ.update(ETSY_API_KEY="k", ETSY_SHARED_SECRET="s", ETSY_SHOP_ID="1", TOKEN_FILE="yok")
KOPUK, HATA = E.requests.exceptions.ConnectionError("koptu"), []


def kontrol(ad, ok):
    print(("PASS " if ok else "FAIL ") + ad)
    if not ok:
        HATA.append(ad)


def durdu(r, soz):
    return isinstance(r, str) and soz in r


def jpg(ad, en=2000, boy=2000):
    """Yalniz basligi gercek JPEG (boyu okunur)."""
    return b"\xff\xd8\xff\xe0\x00\x04ab\xff\xc0\x00\x11\x08" + boy.to_bytes(2, "big") + en.to_bytes(2, "big") + b"\x03" + ad.encode() * 3


# 12 ilan: 0-4 renk bagli poster (4'un kapagi da renge bagli), 5-6 secenekli ama bagsiz takvim, 7-11 indirilebilir
NO = [str(4570000000 + 7 * i) for i in range(12)]
BAGLI, TAKVIM, DIJITAL = NO[:5], NO[5:7], NO[7:]
ALT = {i: f"New cover “{n}” by AstroLoveArt" for n, i in enumerate(NO)}
YENI, ESKI = {i: jpg("yeni" + i) for i in NO}, {i: jpg("eski" + i, 3000, 3000) for i in NO}


class Yanit:
    def __init__(self, j, kota, kod=200, ic=b""):
        self.j, self.status_code, self.text, self.headers, self.content = j, kod, str(j)[:300], {"x-remaining-today": str(kota)}, ic

    def json(self):
        return copy.deepcopy(self.j)


class Token:
    api_key_header, access_token = "k", "t"

    def __init__(self, *a):
        pass

    def needs_refresh(self):
        return False


class Sahte:
    """kod: {"KAPAK" | "BAG": [(http kodu, islendi), ...]}, 0 = kopma. yan(S, lid): kapak yazimindan sonra yan etki. dusur: ustune yazinca Etsy renk bagini siler. bayat: yazimdan sonra bu kadar okuma eski hali gosterir."""
    def __init__(self, kota=5000, kod=None, yan=None, dusur=(), bayat=0, liste=NO):
        self.kota = self.bas = kota
        self.kod, self.yan, self.dusur, self.bayat, self.yazim, self.no, self.iz = kod or {}, yan, set(dusur), bayat, [], 9000, []
        self.dir, self.ilan, self.bag, self.ek, self.kapak, self.anlik, self.kalan = Path(tempfile.mkdtemp()), {}, {}, {}, dict(ESKI), {}, {}
        for i in NO:
            n = int(i) % 1000 * 100
            R = [dict(listing_image_id=n + r, rank=r, alt_text=html.escape(f"alt {r} & <x>"), full_width=3000 if r == 1 else 2000, created_timestamp=1798000000, url_fullxfull=f"https://i.etsystatic.com/1/r/il/{i}.{n + r}.jpg") for r in range(1, 11)]
            self.ilan[i] = dict(listing_id=int(i), shop_id=1, state="active", title=f"Title {i}", description="d", tags=["a"], quantity=99, views=1, updated_timestamp=1, images=R, language="en-US", url=f"https://x/{i}", shop_section_id=NO.index(i) // 5,
                                has_variations=i not in DIJITAL, listing_type="download" if i in DIJITAL else "physical", price=dict(amount=499, divisor=100, currency_code="USD"), videos=[dict(video_id=1)], personalization=dict(personalization_questions=[dict(question_text="Name", question_type="text")]), translations={"de": dict(title="t")})
            self.bag[i] = [dict(property_id=200, value_id=v, value="Blue", image_id=n + v + (0 if i == NO[4] else 1)) for v in range(1, 7)] if i in BAGLI else []
        self.listele(liste)

    def listele(self, liste, **k):
        kl = self.dir / "liste"
        kl.mkdir(exist_ok=True)
        L = [dict(ilan=i, ad="x", alt=ALT[i], sha256=hashlib.sha256(YENI[i]).hexdigest()) | k.get(i, {}) for i in liste]
        for i in liste:
            (kl / f"{i}.jpg").write_bytes(YENI[i])
        (kl / "LISTE.json").write_text(json.dumps(L), encoding="utf-8")
        self.sha = hashlib.sha256((kl / "LISTE.json").read_bytes()).hexdigest()

    def get(self, url, timeout=None):                    # resim adresi: API hakki harcamaz
        i = re.fullmatch(r"https://i\.etsystatic\.com/1/r/il/(\d+)\.\d+\.jpg", url)[1]
        return Yanit({}, 0, 200, self.kapak[i])

    def _kod(self, ne):
        L = self.kod.get(ne)
        return L.pop(0) if L else (200, True)

    def request(self, method, url, params=None, data=None, json=None, headers=None, timeout=None):
        yol = url.replace(E.API, "")
        self.kota -= 1
        if yol == "/shops/1/listings":
            r = [x for x in self.ilan.values() if x["state"] == "active"]
            return Yanit(dict(count=len(r), results=r[params["offset"]:params["offset"] + 5]), self.kota)
        if yol.startswith("/listings/batch"):
            r = [self.ilan[i] for i in params["listing_ids"].split(",") if i in self.ilan]
            return Yanit(dict(results=[dict(listing_id=x["listing_id"], inventory=self.env(str(x["listing_id"]))) for x in r] if yol.endswith("inventory") else r), self.kota)
        lid, son = re.search(r"/listings/(\d+)", yol)[1], yol.split("/")[-1]
        if method == "GET":
            self.iz.append((lid, son))
            if son == lid:
                if self.kalan.get(lid):
                    self.kalan[lid] -= 1
                    return Yanit(self.anlik[lid], self.kota)
                return Yanit(self.ilan[lid], self.kota)
            if son == "variation-images":
                return Yanit(dict(results=self.bag[lid]), self.kota)
            assert son in ("personalization", "properties", "inventory", "files", "videos"), yol
            return Yanit(self.env(lid) if son == "inventory" else self.ek.setdefault((lid, son), dict(results=[])), self.kota)
        if method == "PATCH":                            # yalniz metin araci
            assert set(data) <= {"title", "description"}
            self.yazim.append(("METIN", lid))
            self.ilan[lid].update(data)
            return Yanit({}, self.kota)
        assert method == "POST" and yol == f"/shops/1/listings/{lid}/variation-images" and set(json) == {"variation_images"} and not data, (method, yol)
        kod, isle = self._kod("BAG")
        self.yazim.append(("BAG", lid))
        var = {x["listing_image_id"] for x in self.ilan[lid]["images"]}
        assert all(x["image_id"] in var for x in json["variation_images"]), "bag olmayan gorsele"
        if isle:
            self.bag[lid] = [dict(x, value="Blue") for x in json["variation_images"]]
        if kod == 0:
            raise KOPUK
        return Yanit({}, self.kota, kod)

    def env(self, lid):
        return dict(products=[dict(sku=lid, offerings=[dict(price=5, quantity=self.ilan[lid]["quantity"])])])

    def post(self, url, files=None, data=None, headers=None, timeout=None):
        yol = url.replace(E.API, "")
        lid = re.search(r"/listings/(\d+)", yol)[1]
        self.kota -= 1
        self.no += 1
        assert yol == f"/shops/1/listings/{lid}/images" and set(data) == {"rank", "overwrite", "alt_text"} and data["rank"] == "1" and data["overwrite"] == "true" and self.ilan[lid]["state"] == "active"
        ic, (kod, isle) = files["image"][1].read(), self._kod("KAPAK")
        self.yazim.append(("KAPAK", lid))
        if isle:
            self.anlik[lid], self.kalan[lid] = copy.deepcopy(self.ilan[lid]), self.bayat
            self.kapak[lid] = ic
            eski = self.ilan[lid]["images"][0]["listing_image_id"]
            self.ilan[lid]["images"][0] = dict(self.ilan[lid]["images"][0], listing_image_id=self.no, alt_text=html.escape(data["alt_text"]), full_width=M.jpeg_boyu(ic)[0])
            self.bag[lid] = [] if lid in self.dusur else [x for x in self.bag[lid] if x["image_id"] != eski]
        if self.yan:
            self.yan(self, lid)
        if kod == 0:
            raise KOPUK
        return Yanit(dict(listing_image_id=self.no) if kod < 300 else dict(error="x"), self.kota, kod)


def kos(S, mod, **k):
    E.requests.request, E.requests.post, E.requests.get, E.TokenStore = S.request, S.post, S.get, Token
    S.out, once = Path(tempfile.mkdtemp()), S.kota
    a = ["--mod", mod, "--confirm", k.get("confirm", M.CONFIRM.get(mod, "")), "--kayit", str(S.dir / "KAYIT.json"), "--eski", str(S.dir / "eski"), "--out", str(S.out), "--yarim", str(S.dir / "yarim"), "--uzak", k.get("uzak", ""), "--ilan", k.get("ilan", "")]
    a += ["--liste", str(S.dir / "liste"), "--liste-sha", k.get("sha", S.sha)] if k.get("liste", mod != "geri") else []
    try:
        return M.main(a)
    except SystemExit as e:
        return str(e.code)
    finally:
        S.istek = once - S.kota


def rapor(S, ad="RAPOR.json"):
    return json.loads((S.out / ad).read_text(encoding="utf-8"))


def kayit(S):
    return json.loads((S.dir / "KAYIT.json").read_text(encoding="utf-8"))["ilan"]


def hal(S, yeni, haric=()):
    """Magazanin TAMAMI: yalniz sayilan ilanlarin kapagi ve alt metni yeni; renk bagi ayni renkte ayni siraya bagli; baska hicbir sey degismemis; yarim kayit yok."""
    B, ok = Sahte(), True
    for i in NO:
        if i in haric:
            continue
        L, O = S.ilan[i], B.ilan[i]
        ok &= S.kapak[i] == (YENI if i in yeni else ESKI)[i] and K.duz(L["images"][0]["alt_text"]) == (ALT[i] if i in yeni else "alt 1 & <x>") and L["images"][0]["full_width"] == (2000 if i in yeni else 3000)
        ok &= {a: v for a, v in L.items() if a != "images"} == {a: v for a, v in O.items() if a != "images"} and L["images"][1:] == O["images"][1:]
        sira = [{x["listing_image_id"]: x["rank"] for x in q.ilan[i]["images"]} for q in (S, B)]
        ok &= [(x["value_id"], sira[0].get(x["image_id"])) for x in S.bag[i]] == [(x["value_id"], sira[1][x["image_id"]]) for x in B.bag[i]]
        ok &= "suren" not in kayit(S).get(i, {})
    return ok


def kopya(S):
    T = copy.deepcopy(S)
    T.dir = Path(tempfile.mkdtemp(), "x")
    shutil.copytree(S.dir, T.dir)
    return T


def hazir(**k):
    """Kuru + iki deneme bitmis magaza."""
    S = Sahte()
    assert kos(S, "kuru") == 0 and kos(S, "deneme") == 0, rapor(S)
    for a, v in k.items():
        setattr(S, a, v)
    S.yazim, S.iz = [], []
    return S


# ---------------------------------------------------------------- bastan sona
S = Sahte()
kontrol("yazim kuru kosudan once baslamaz", durdu(kos(S, "deneme"), "once kuru kosu") and not S.yazim and not (S.dir / "KAYIT.json").exists() and S.istek == 0)
r, p = kos(S, "kuru"), None
p = rapor(S, "PLAN.json")
kontrol(f"kuru: yazim yok, 12 ilan, {S.istek} istek", r == 0 and not S.yazim and p["durum"] == {"yaz": 12} and p["renk_bagli"] == 5 and p["kapagi_renge_bagli"] == [NO[4]] and p["tahmini_istek"] == 10 + 5 * 5 + 7 * 3 and not p["kayitsiz"])
kontrol("kuru: renk bagi secenekli ve ornek ilanlarda okunur (burada hepsi ornek), her turden ornek", {i for i, s in S.iz if s == "variation-images"} == set(NO) and {i for i, s in S.iz if s == "properties"} == set(p["ornek"]) == set(NO))
kontrol("kuru: eski kapaklar indi, kayitta ozetleri var", all((S.dir / "eski" / f"{i}_{int(i) % 1000 * 100 + 1}.jpg").read_bytes() == ESKI[i] and kayit(S)[i]["eski"]["sha256"] == hashlib.sha256(ESKI[i]).hexdigest() for i in NO))
kontrol("denemeden once kalan yazilmaz", durdu(kos(S, "kalan"), "once deneme") and not S.yazim)
kontrol("onay sozcugu ve liste ozeti sart", durdu(kos(S, "deneme", confirm=""), "--confirm") and durdu(kos(S, "deneme", sha="0" * 64), "onaylanan liste degil") and durdu(kos(S, "deneme", sha=""), "zorunlu") and not S.yazim)
r = kos(S, "deneme")
kontrol(f"deneme: 1 indirilebilir + 1 renk bagli (en az gorulen), {S.istek} istek", r == 0 and [i for n, i in S.yazim if n == "KAPAK"] == [NO[11], NO[4]] and hal(S, [NO[11], NO[4]]) and all((S.out / f"{NO[4]}_{x}.json").is_file() for x in ("ONCE", "SONRA")))
kontrol("deneme: kapagi renge bagli ilanda bag yeni kapaga tasindi", ("BAG", NO[4]) in S.yazim and S.bag[NO[4]][0]["image_id"] == S.ilan[NO[4]]["images"][0]["listing_image_id"])
S.iz, n = [], len(S.yazim)
r = kos(S, "kalan")
say = {i: sum(x == i for x, _ in S.iz) + sum(x == i for _, x in S.yazim[n:]) for i in NO}
kontrol(f"kalan: 10 ilan; bagsiz ilanda 3, renk bagli ilanda 5 istek; toplam {S.istek}", r == 0 and hal(S, NO) and {say[i] for i in TAKVIM + DIJITAL[:-1]} == {3} and {say[i] for i in BAGLI[:-1]} == {5} and say[NO[4]] == say[NO[11]] == 0)
kontrol("kalan: once en cok gorulen", [i for a, i in S.yazim[n:] if a == "KAPAK"] == NO[:4] + NO[5:11])
n = len(S.yazim)
kontrol("ikinci kosu bos", kos(S, "kalan") == 0 and len(S.yazim) == n and rapor(S)["zaten"] == 12)
r = kos(S, "kontrol")
kontrol(f"kontrol PASS, {S.istek} istek, yazim yok", r == 0 and len(S.yazim) == n and rapor(S, "KONTROL.json")["durum"] == {"tamam": 12})
for ad, soz, boz in (("2. gorsel", "oteki gorseller", lambda S: S.ilan[NO[9]]["images"][1].update(listing_image_id=1)), ("film", "film", lambda S: S.ilan[NO[9]].update(videos=[])), ("fiyat", "fiyat", lambda S: setattr(S, "env", lambda i: dict(products=[dict(sku=i)]))),
                     ("renk bagi", "renk bagi", lambda S: S.bag[NO[1]].pop()), ("indirme dosyasi", "dosya", lambda S: S.ek.update({(NO[9], "files"): dict(results=[1])})), ("kutular", "kutular", lambda S: S.ilan[NO[9]].update(personalization=None)),
                     ("kapagin alt metni", "alt metni", lambda S: S.ilan[NO[9]]["images"][0].update(alt_text="x"))):
    T = kopya(S)
    boz(T)
    kontrol(f"kontrol yakalar: {ad}", durdu(kos(T, "kontrol"), soz))
S.ilan[NO[9]].update(quantity=98, title="baska", description="baska")
kontrol("kontrol: satis (adet) ve sonraki metin isi yalniz uyari", kos(S, "kontrol") == 0)
S.ilan[NO[9]].update(quantity=99, title=f"Title {NO[9]}", description="d")
kontrol("geri tek ilan, sonra hepsi: eski resim, eski alt metin, bag yerinde", kos(S, "geri", ilan=NO[0]) == 0 and hal(S, NO[1:]) and kos(S, "geri", ilan="hepsi") == 0 and hal(S, []))
kontrol("geri: yazilmamis ilan ve bozuk eski dosya kabul edilmez", durdu(kos(S, "geri", ilan=NO[0]), "bu arac yazmamis") and kos(S, "kalan") == 0 and hal(S, NO) and (S.dir / "eski" / kayit(S)[NO[3]]["eski"]["dosya"]).write_bytes(b"x") and durdu(kos(S, "geri", ilan="hepsi"), "eski kapak dosyasi"))

# ---------------------------------------------------------------- hatalar ve kaldigi yerden surme
S = hazir(dusur={NO[2]})
kontrol("Etsy bagi dusururse geri yazilir, 7 istek", kos(S, "kalan") == 0 and hal(S, NO) and ("BAG", NO[2]) in S.yazim and sum(i == NO[2] for i, _ in S.iz) + sum(i == NO[2] for _, i in S.yazim) == 7)
S = hazir(bayat=3)
kontrol("yazimdan sonra bayat okuma: beklenir, ikinci kez yuklenmez", kos(S, "kalan") == 0 and hal(S, NO) and sum(a == "KAPAK" for a, _ in S.yazim) == 10)
S = hazir(bayat=99)
r = kos(S, "kalan")
kontrol("okuma hep bayat: ilk ilanda durur", durdu(r, "beklendigi gibi degismedi") and [i for _, i in S.yazim] == [NO[0]] and rapor(S)["sonuc"] == {NO[0]: "DURDU"})
S.bayat, S.kalan = 0, {}
kontrol("... sonraki kosu yuklemeden tamamlar ve surer", kos(S, "kalan") == 0 and hal(S, NO) and sum(i == NO[0] and a == "KAPAK" for a, i in S.yazim) == 1)
for ad, kod, yukleme in (("bir kez 400", [(400, False)], 2), ("bir kez 500, islenmis", [(500, True)], 2), ("kopma, islenmis", [(0, True)], 1)):
    S = hazir(kod={"KAPAK": kod})
    kontrol(f"yukleme: {ad}: {yukleme} yukleme, sorunsuz", kos(S, "kalan") == 0 and hal(S, NO) and sum(x == ("KAPAK", NO[0]) for x in S.yazim) == yukleme)
S = hazir(kod={"KAPAK": [(0, False)]})
r = kos(S, "kalan")
kontrol("yukleme: kopma, islenmemis: durur; sonraki kosu yeniden yukler", durdu(r, "beklendigi gibi") and len(S.yazim) == 1 and "suren" in kayit(S)[NO[0]] and kos(S, "kalan") == 0 and hal(S, NO))
S = hazir(kod={"KAPAK": [(400, False)] * 3})
kontrol("yukleme: 3 kez kesin ret: durur, kayitta yarim is kalmaz", durdu(kos(S, "kalan"), "beklendigi gibi") and len(S.yazim) == 3 and "suren" not in kayit(S)[NO[0]])
S = hazir(dusur={NO[0]}, kod={"BAG": [(400, False)]})
kontrol("bag yazilamazsa durur; sonraki kosu kapagi yeniden yuklemeden bagi kurar", durdu(kos(S, "kalan"), "bagi geri kurulamadi") and kos(S, "kalan") == 0 and hal(S, NO) and sum(x == ("KAPAK", NO[0]) for x in S.yazim) == 1)
S = hazir(dusur={NO[0]}, kod={"BAG": [(400, False)]})
kos(S, "kalan")
kontrol("yarim kalan ilan geri alinabilir, bag eski siralarda", kos(S, "geri", ilan="hepsi") == 0 and hal(S, []))
S = Sahte()
kos(S, "kuru")
S.kod, S.dusur = {"BAG": [(400, False)]}, {NO[4]}
kontrol("kapagi renge bagli ilanda bag yarim kalirsa: yeniden kosunca yeni kapaga, geri alinca eskiye baglanir", durdu(kos(S, "deneme"), "bagi geri") and (T := kopya(S)) and kos(S, "deneme") == 0 and hal(S, [NO[4], NO[11]]) and kos(T, "geri", ilan="hepsi") == 0 and hal(T, []))
S = hazir(yan=lambda S, i: S.ilan[i].update(quantity=S.ilan[i]["quantity"] - 1))
kontrol("yazim aninda satis (adet) kosuyu durdurmaz", kos(S, "kalan") == 0 and all(S.kapak[i] == YENI[i] for i in NO) and kos(S, "kontrol") == 0)
for ad, yan in (("2. gorsel silindi", lambda S, i: S.ilan[i]["images"].pop()), ("baslik degisti", lambda S, i: S.ilan[i].update(title="x")), ("film gitti", lambda S, i: S.ilan[i].update(videos=[])), ("kapak kuculdu", lambda S, i: S.ilan[i]["images"][0].update(full_width=800))):
    S = hazir(yan=yan)
    kontrol(f"geri okuma yakalar ve durur: {ad}", durdu(kos(S, "kalan"), "beklendigi gibi") and len(S.yazim) == 1)
S = Sahte(yan=lambda S, i: S.ek.update({(i, "properties"): dict(results=[7])}))
kos(S, "kuru")
kontrol("deneme: tam okuma ozellik degisimini yakalar", durdu(kos(S, "deneme"), "baska alan degismis: ['ozellik']") and len(S.yazim) == 1)
S = hazir(kota=M.ISTEK + 10 + 8 + 3 * 5)
r = kos(S, "kalan")
kontrol("hak yetmezse ilan yarim kalmadan durur, sonra surer", r == 1 and hal(S, [NO[4], NO[11], *NO[:len(S.yazim)]]) and 0 < len(S.yazim) < 10 and S.kota >= 10 and not setattr(S, "kota", 5000) and kos(S, "kalan") == 0 and hal(S, NO))
S = Sahte(kota=20)
r = kos(S, "kuru")
kontrol("kuru: hak biterse okunanlar kalir, sonraki kuru tamamlar", durdu(r, "kota") and 0 < len(kayit(S)) < 12 and S.kota >= 10 and not setattr(S, "kota", 5000) and kos(S, "kuru") == 0 and len(kayit(S)) == 12)

# ---------------------------------------------------------------- atlanan ilanlar
elle = lambda S, i, alt="by hand": S.ilan[i]["images"][0].update(listing_image_id=77, alt_text=html.escape(alt))  # noqa: E731
for ad, soz, boz in (("panelden degisen kapak", "elle degismis", lambda S: elle(S, NO[1])), ("taslaga dusen ilan", None, lambda S: S.ilan[NO[1]].update(state="draft")), ("silinen ilan", None, lambda S: S.ilan.pop(NO[1])),
                     ("baska aracin yarim isi", "yarim isi", lambda S: K.kaydet(S.dir / "yarim" / "x", "DURUM.json", dict(listing_id=int(NO[1]), taban={}))), ("panelden degisen renk bagi", "bagi kuru kosudan beri", lambda S: S.bag[NO[1]].pop())):
    S = hazir()
    boz(S)
    r = kos(S, "kalan")
    kontrol(f"{ad}: o ilana yazilmaz, oburleri yazilir", r == 0 and NO[1] not in [i for _, i in S.yazim] and hal(S, NO, haric=[NO[1]]) and (soz is None and rapor(S)["yayinda_degil"] == [NO[1]] or soz in json.dumps(rapor(S))))
S = Sahte()
elle(S, NO[1], ALT[NO[1]])
kontrol("kuru kosudan once elle eklenen yeni kapak: alt metninden taninir, yazilmaz", kos(S, "kuru") == 0 and NO[1] in rapor(S, "PLAN.json")["atlanan"] and kos(S, "deneme") == 0 and kos(S, "kalan") == 0 and NO[1] not in [i for _, i in S.yazim])
S = hazir(yan=lambda S, i: elle(S, NO[3]) if i == NO[0] else None)
kontrol("kosu surerken elle degisen kapak: hemen onceki okumada gorulur, yazilmaz", kos(S, "kalan") == 0 and NO[3] not in [i for _, i in S.yazim] and "elle degismis" in rapor(S)["sonuc"][NO[3]])
S = hazir(yan=lambda S, i: S.ilan[NO[3]].update(state="draft") if i == NO[0] else None)
kontrol("kosu surerken yayindan cikan ilan: yazilmaz (taslak yayina cikmaz)", kos(S, "kalan") == 0 and NO[3] not in [i for _, i in S.yazim])
S = hazir()
S.ilan[NO[1]]["images"][0]["url_fullxfull"] = "https://baska.example/x.jpg"
K.kaydet(S.dir, "KAYIT.json", dict(ilan={i: x for i, x in kayit(S).items() if i != NO[1]}))
kontrol("eski kapagi inmeyen ilan: kuru kirmizi, kayda girmez, kosu baslamaz", kos(S, "kuru") == 1 and rapor(S, "PLAN.json")["kayitsiz"] == [NO[1]] and durdu(kos(S, "kalan"), "kaydi olmayan") and not S.yazim)
S = Sahte()
S.ilan[NO[6]]["images"][0]["alt_text"] = "Premium museum giclee"
ok = [kos(S, x) for x in ("kuru", "deneme", "kalan")] == [0] * 3 and not setattr(S, "yazim", [])
kontrol("eski alt metni yasak sozlu ilan: geri onu atlar, oburlerini geri alir; kontrol listeler", ok and kos(S, "geri", ilan="hepsi") == 0 and S.kapak[NO[6]] == YENI[NO[6]] and hal(S, [], haric=[NO[6]]) and "yasak" in rapor(S)["sonuc"][NO[6]])
S = Sahte()
S.ilan[NO[6]]["images"][0]["alt_text"] = "Premium museum giclee"
kontrol("kuru: geri alinamaz ilan planda yazar", kos(S, "kuru") == 0 and rapor(S, "PLAN.json")["geri_alinamaz"] == [NO[6]])
S = Sahte()
S.bag[NO[9]] = copy.deepcopy(S.bag[NO[0]])
kontrol("kuru: seceneksiz gorunen ilanda renk bagi varsa durur, yeniden kosunca da", durdu(kos(S, "kuru"), "seceneksiz gorunen") and durdu(kos(S, "kuru"), "seceneksiz gorunen"))
S = Sahte()
for i in (NO[1], NO[8]):                                 # alt metin yapistirilmamis
    elle(S, i, "alt 1 & <x>")
    S.ilan[i]["images"][0]["created_timestamp"] = M.ELLE_SINIR + 60
ok = [kos(S, x) for x in ("kuru", "deneme", "kalan")] == [0] * 3
kontrol("kuru kosudan once elle eklenen kapak, alt metni yapistirilmamis olsa da yukleme zamanindan taninir", ok and not {NO[1], NO[8]} & {i for _, i in S.yazim} and hal(S, NO, haric=[NO[1], NO[8]]) and "elle yenilenmis" in rapor(S)["atlanan"][NO[8]])
kontrol("... sonra geri ve yeniden yazim: bizim yukledigimiz resim elle sanilmaz", kos(S, "geri", ilan=NO[0]) == 0 and kos(S, "kalan") == 0 and S.kapak[NO[0]] == YENI[NO[0]])


def elle_magaza(liste=NO, **ek):
    """Kuru kosudan once NO[1] (alt metni listedeki) ve NO[8] (alt metni eski) elle yuklenmis; ek: {ilan: {"ustune": no}}."""
    S = Sahte()
    for i, alt in ((NO[1], ALT[NO[1]]), (NO[8], "alt 1 & <x>")):
        elle(S, i, alt)
        S.ilan[i]["images"][0]["created_timestamp"] = M.ELLE_SINIR + 60
    S.listele(liste, **ek)
    return S


S = elle_magaza(**{NO[1]: dict(ustune=77), NO[8]: dict(ustune=77)})
ok = [kos(S, x) for x in ("kuru", "deneme", "kalan")] == [0] * 3
kontrol("ustune: listede numarasi yazan elle kapagin ustune yazilir (alt metin ayni olsa da), kontrol PASS, yeniden kosuda is kalmaz", ok and S.kapak[NO[1]] == YENI[NO[1]] and S.kapak[NO[8]] == YENI[NO[8]] and hal(S, NO) and kos(S, "kontrol") == 0
        and not setattr(S, "yazim", []) and kos(S, "kalan") == 0 and not S.yazim)
S = elle_magaza(**{NO[1]: dict(ustune=76), NO[8]: dict(ustune=78)})
ok = [kos(S, x) for x in ("kuru", "deneme", "kalan")] == [0] * 3
p = rapor(S)["atlanan"]
kontrol("ustune baska numara: elle kapaga dokunulmaz", ok and {NO[1], NO[8]} == set(p) and not {NO[1], NO[8]} & {i for _, i in S.yazim})
S = elle_magaza(**{NO[8]: dict(ustune=77)})
ok = [kos(S, x) for x in ("kuru", "deneme")] == [0] * 2
S.ilan[NO[8]]["images"][0]["listing_image_id"] = 79
kontrol("ustune: kuru kosudan sonra kapak elle yine degistiyse yazilmaz", ok and kos(S, "kalan") == 0 and NO[8] not in [i for _, i in S.yazim] and "elle degismis" in rapor(S)["atlanan"][NO[8]])
S = elle_magaza(**{NO[8]: dict(ustune=77)})
kos(S, "kuru")
p = {x["ilan"]: (x["no"], x["elle"]) for x in rapor(S, "PLAN.json")["ilanlar"]}
kontrol("kuru: PLAN.json elle yuklenmis kapagi ve numarasini yazar", p[NO[8]] == (77, True) and p[NO[1]] == (77, True) and not p[NO[0]][1])
S = elle_magaza()
ok = kos(S, "kuru") == 0
p = {x["ilan"]: x["no"] for x in rapor(S, "PLAN.json")["ilanlar"] if x["elle"]}
S.listele(NO, **{i: dict(ustune=n) for i, n in p.items()})
ok = ok and set(p) == {NO[1], NO[8]} and [kos(S, x) for x in ("kuru", "deneme", "kalan")] == [0] * 3
kontrol("gercek akis: ustune'siz kuru, numaralar PLAN'dan listeye, ikinci kuru, yazim: hepsi yeni halde", ok and hal(S, NO) and not rapor(S)["atlanan"])
for deger in ("77", 0, True, None):
    S = elle_magaza(**{NO[8]: dict(ustune=deger)})
    kontrol(f"ustune {deger!r}: liste bozuk, istek yok", durdu(kos(S, "kuru"), "ustune") and S.istek == 0)
S = Sahte()
S.ilan[NO[8]]["images"][0].pop("created_timestamp")
kontrol("yukleme zamani okunamazsa kuru durur", durdu(kos(S, "kuru"), "yukleme zamani"))
S = Sahte()
S.kapak[NO[6]] = ESKI[NO[6]].replace(b"\x0b\xb8\x03", b"\x0b\xb8\x01")
kontrol("eski kapak gri JPEG: yedeklenir, ilan kilitlenmez", kos(S, "kuru") == 0 and NO[6] in kayit(S))
S = hazir(kod={"KAPAK": [(0, False)]})
kos(S, "kalan")
n = len(S.yazim)
kontrol("yukleme hic islenmediyse geri, duran eski kapaga dokunmaz", kos(S, "geri", ilan=NO[0]) == 0 and len(S.yazim) == n and S.kapak[NO[0]] == ESKI[NO[0]])
S = hazir(bayat=99)
kos(S, "kalan")
S.bayat, S.kalan = 0, {}
S.listele(NO, **{NO[0]: dict(alt="Corrected words by AstroLoveArt"), NO[11]: dict(alt="Also corrected by AstroLoveArt")})
kontrol("ayni resim, duzeltilmis alt metin: yarim ve bitmis ilanda yeniden yazilir", kos(S, "kalan") == 0 and [K.duz(S.ilan[i]["images"][0]["alt_text"]) for i in (NO[0], NO[11])] == ["Corrected words by AstroLoveArt", "Also corrected by AstroLoveArt"] and rapor(S)["atlanan"] == {})
saat = iter(range(0, 10 ** 6, 20))
S, M.time.monotonic = hazir(), lambda: next(saat)
asil, M.F.Kayit.yaz = M.F.Kayit.yaz, lambda self, **k: (asil(self, **k), "suren" in k.get("ilan", {}).get(NO[0], {}) and elle(S, NO[0]))[0]
r = kos(S, "kalan")
M.F.Kayit.yaz, M.time.monotonic = asil, __import__("time").perf_counter
S2, M.time.monotonic = hazir(dusur={NO[0]}, kod={"BAG": [(400, False)]}), lambda: next(saat)
kos(S2, "kalan")
kontrol("Drive yazimi uzarken yarim ilan geri alinir, atlanmaz", kos(S2, "geri", ilan="hepsi") == 0 and hal(S2, []))
M.time.monotonic = __import__("time").perf_counter
kontrol("Drive yazimi uzarsa karar tazelenir: o arada elle degisen kapaga yazilmaz", r == 0 and NO[0] not in [i for _, i in S.yazim] and "son anda" in rapor(S)["sonuc"][NO[0]] and "suren" not in kayit(S)[NO[0]])
YENI2 = jpg("ikinci surum")
S = hazir()
kos(S, "kalan")
(S.dir / "liste" / f"{NO[0]}.jpg").write_bytes(YENI2)
L = json.loads((S.dir / "liste" / "LISTE.json").read_text())
L[0].update(sha256=hashlib.sha256(YENI2).hexdigest(), alt="Second version by AstroLoveArt")
(S.dir / "liste" / "LISTE.json").write_text(json.dumps(L))
S.sha, S.yazim = hashlib.sha256((S.dir / "liste" / "LISTE.json").read_bytes()).hexdigest(), []
kontrol("bizim yazdigimiz kapak yeni listeyle degisebilir, yalniz o ilan yazilir", kos(S, "kalan") == 0 and S.yazim == [("KAPAK", NO[0])] and S.kapak[NO[0]] == YENI2 and kos(S, "geri", ilan=NO[0]) == 0 and hal(S, NO[1:]))

# ---------------------------------------------------------------- bozuk liste
for ad, soz, k in (("baska dosya", "ozeti baska", {NO[2]: dict(sha256="0" * 64)}), ("uzun tire", "alt metin", {NO[2]: dict(alt="a – b")}), ("cift bosluk", "alt metin", {NO[2]: dict(alt="a  b")}), ("bos alt", "alt metin", {NO[2]: dict(alt="")}), ("251 harf", "alt metin", {NO[2]: dict(alt="a" * 251)}),
                   ("yasak soz", "yasak", {NO[2]: dict(alt="premium poster")}), ("yalniz AstroLove", "alt metin", {NO[2]: dict(alt="by AstroLove")}), ("ayni ilan iki kez", "iki kez", {NO[2]: dict(ilan=NO[1])}), ("gecersiz numara", "dosya yok", {NO[2]: dict(ilan="../x")})):
    S = Sahte()
    S.listele(NO, **k)
    r = kos(S, "kuru")
    kontrol(f"bozuk liste, hic istek yok: {ad}", isinstance(r, str) and soz in r and S.istek == 0)
S = Sahte()
(S.dir / "liste" / f"{NO[2]}.jpg").write_bytes(jpg("k", 1500, 2000))
kontrol("gri ya da CMYK JPEG kabul edilmez", M.jpeg_boyu(YENI[NO[0]]) == (2000, 2000) and M.jpeg_boyu(YENI[NO[0]].replace(b"\x07\xd0\x03", b"\x07\xd0\x04")) is None)
S.listele(NO[:2] + NO[3:])
L = json.loads((S.dir / "liste" / "LISTE.json").read_text()) + [dict(ilan=NO[2], alt="a", sha256=hashlib.sha256(jpg("k", 1500, 2000)).hexdigest())]
(S.dir / "liste" / "LISTE.json").write_text(json.dumps(L))
kontrol("bozuk liste: kare olmayan kapak", durdu(kos(S, "kuru", sha=""), "2000 x 2000"))

# ---------------------------------------------------------------- oteki is: once kapak, sonra metin (ve tersi)
AI = "We use AI tools to help create the artwork."
for sira in (("kapak", "metin"), ("metin", "kapak")):
    S = Sahte()
    mt = {t: dict(baslik=f"{t} Digital Download", aciklama=f"{t} text\n\n{AI}") for t in ("eski", "yeni")}
    for i in NO:
        S.ilan[i].update(title=mt["eski"]["baslik"], description=mt["eski"]["aciklama"], translations={})
    D.IS["metin"] = {"saturndefteri": dict(ilan=NO[11], **mt), "dolunay": dict(ilan=NO[10], **mt)}
    K.kaydet(S.dir / "durum" / "saturndefteri", "DURUM.json", dict(dosya_taraf="yeni"))      # dosya isi onceden bitmis
    ok = kos(S, "kuru") == 0
    for is_ in sira:
        for a in (("deneme",), ("kalan",)) if is_ == "kapak" else (("saturndefteri",), ("kalan",)):
            if is_ == "kapak":
                ok &= kos(S, a[0]) == 0
            else:
                try:
                    ok &= D.main(["--is", "metin", "--mod", "yaz", "--urun", a[0], "--confirm", "ANLASILIR_METIN_YAZ", "--medya", "x", "--durum", str(S.dir / "durum"), "--out", str(S.out / "m")]) == 0
                except SystemExit as e:
                    ok = bool(print("  ", e.code))
    ok &= kos(S, "kontrol") == 0
    kontrol(f"ayni ilanlar, sira {' > '.join(sira)}: iki arac birbirini durdurmaz", ok and all(S.kapak[i] == YENI[i] for i in NO) and [K.duz(S.ilan[i]["title"]) for i in NO[9:]] == ["eski Digital Download"] + ["yeni Digital Download"] * 2)

print("HEPSI PASS" if not HATA else f"{len(HATA)} FAIL: {HATA}")
sys.exit(bool(HATA))
