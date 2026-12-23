#!/usr/bin/env python3
"""boga_basak_ilan testi: ag KAPALI, gercek etsy_common istemcisi, sahte requests. Sahte Etsy canli okumadaki gibi davranir: metinler HTML kodlu doner,
envanter yaziminda deger kimlikleri korunur, ustune yazilan / silinen gorselin renk bagi duser, okuma bir sure bayat gelebilir.
Kullanim: python3 scripts/etsy/test_boga_basak_ilan.py"""
import copy
import hashlib
import html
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
import boga_basak_ilan as M  # noqa: E402

E, P = M.E, M.PLAN
HATA = []
E.mask = lambda v: None
E.time.sleep = lambda n: None
os.environ.update(ETSY_API_KEY="k", ETSY_SHARED_SECRET="s", ETSY_SHOP_ID="1", TOKEN_FILE="yok")
LID, MEDYA = 4570226386, tempfile.mkdtemp()
P_ASIL = copy.deepcopy(P)
RENK = [g["renk"] for g in P["gorseller"] if g.get("renk")]
FIYAT = dict(zip(P["boylar"], [37.49, 49.99, 54.99, 62.49, 68.74, 74.99, 81.24, 87.49, 99.99, 124.99, 49.99, 62.49, 81.24]))
for g in P["gorseller"]:                        # gercek gorseller depoda yok
    Path(MEDYA, g["dosya"]).write_bytes(g["dosya"].encode())
    g["sha256"] = hashlib.sha256(g["dosya"].encode()).hexdigest()
NOT = E.ARTWORK_NOTE["en"]
ACIKLAMA = "Taurus & Virgo's print.\n\nSIZES\n13 sizes, from 5 x 7 to 24 x 36 inches, 11 x 14 included.\n\nARTWORK NOTE\n" + NOT


def kontrol(ad, kosul):
    print(("PASS " if kosul else "FAIL ") + ad)
    if not kosul:
        HATA.append(ad)


class Yanit:
    def __init__(self, j, kota, kod=200, icerik=b""):
        self._j, self.status_code, self.text, self.content = copy.deepcopy(j), kod, "" if kod < 400 else "hata", icerik
        self.headers = {"x-remaining-today": str(kota)}

    def json(self):
        return self._j

    def raise_for_status(self):
        assert self.status_code < 400


class Token:
    access_token, api_key_header = "t", "k:s"

    def __init__(self, *a):
        pass

    def needs_refresh(self, *a):
        return False


class Sahte:
    def __init__(self, n_gorsel=12, kota=5000, kes=None, kayip=None, aciklama=ACIKLAMA, ceviri=None):
        self.kota, self.kes, self.kayip, self.yazim, self.sayac, self.bayat, self._eski = kota, kes, kayip, [], 9000, 0, None
        self.kim = {}
        boy = list(FIYAT.items())
        boy.insert(9, ['24×30"', 112.49])
        self.L = dict(listing_id=LID, state="active", title="Taurus &amp; Virgo", description=html.escape(aciklama), tags=["taurus gifts"], materials=["matte art paper", "ink"],
                      shop_section_id=5, taxonomy_id=1027, shipping_profile_id=9, return_policy_id=8, who_made="i_did", when_made="made_to_order", is_supply=False,
                      should_auto_renew=True, is_customizable=False, is_personalizable=True, listing_type="physical", processing_min=4, processing_max=7, language="en-US",
                      price=dict(amount=3749, divisor=100), production_partners=[dict(production_partner_id=6)], views=1)
        self.inv = self._inv([(b, r, f, 999, "SKU-" + b[:2]) for b, f in boy for r in RENK])
        self.dosya = {100 + i: b"eski%d" % i for i in range(1, n_gorsel + 1)}
        self.R = [self._gorsel(100 + i, f"Old card {i}", 3000) for i in range(1, n_gorsel + 1)]
        self.bag = [dict(property_id=200, value_id=self.kim[(200, r)], image_id=self.R[n_gorsel - 6 + i]["listing_image_id"]) for i, r in enumerate(RENK)]
        self.soru = [dict(question_text=t, required=True) for t in ("Name Under Taurus", "Name Under Virgo", "Your message")]
        self.cev = ceviri or {}
        self.film = [dict(video_id=7, video_url="https://v.etsystatic.com/video/7.mp4", width=1, height=1)]

    def _gorsel(self, i, alt, en):
        return dict(listing_image_id=i, alt_text=html.escape(alt), full_width=en, full_height=en, url_fullxfull=f"https://i.etsystatic.com/{i}.jpg")

    def _kimlik(self, p, v):
        return self.kim.setdefault((p, v), 5000 + len(self.kim))

    def _inv(self, s):
        return dict(products=[dict(sku=k, is_deleted=False, property_values=[
            dict(property_id=513, property_name="Size", scale_id=None, values=[html.escape(b)], value_ids=[self._kimlik(513, b)]),
            dict(property_id=200, property_name="Primary color", scale_id=None, values=[r], value_ids=[self._kimlik(200, r)])],
            offerings=[dict(price=dict(amount=round(f * 100), divisor=100), quantity=n, is_enabled=True, is_deleted=False, readiness_state_id=4)]) for b, r, f, n, k in s],
            price_on_property=[513], quantity_on_property=[], sku_on_property=[513], readiness_state_on_property=[])

    def galeri(self):
        return [dict(x, rank=i + 1) for i, x in enumerate(self.R)]

    def _yaz(self, m, yol):
        self.yazim.append((m, yol))
        self._eski = [self.bayat, self.galeri()]
        return self.kes == len(self.yazim)

    def _dus(self, i):
        self.bag = [b for b in self.bag if b["image_id"] != i]

    def request(self, method, url, params=None, data=None, json=None, headers=None, timeout=None):
        yol = url.replace(E.API, "")
        y = lambda j, kod=200: Yanit(j, self.kota, kod)     # noqa: E731
        kisa = yol.replace("/shops/1", "")
        assert kisa.startswith(f"/listings/{LID}"), ("baska ilan", yol)
        son = kisa.split(str(LID), 1)[1]
        if method == "GET":
            G = self.galeri()
            if son == "" and self._eski and self._eski[0] > 0:
                self._eski[0] -= 1
                G = self._eski[1]
            if son.startswith("/translations/"):
                t = self.cev.get(son.rsplit("/", 1)[1])
                return y(t) if t else y({}, 404)
            return y({"": dict(self.L, images=G), "/images": dict(results=G), "/inventory": self.inv, "/variation-images": dict(results=self.bag),
                      "/personalization": dict(personalization_questions=self.soru), "/properties": dict(results=[dict(property_id=3, value_ids=[4])]),
                      "/videos": dict(results=self.film)}[son])
        if self._yaz(method, yol):
            return y({}, 400)
        if method == "PUT" and yol == f"/listings/{LID}/inventory":
            assert all(set(v) == {"property_id", "property_name", "values"} and "&" not in v["values"][0] for p in json["products"] for v in p["property_values"])
            assert json["price_on_property"] == [513] and json["sku_on_property"] == [513] and json["quantity_on_property"] == []
            self.inv = self._inv([(p["property_values"][0]["values"][0], p["property_values"][1]["values"][0], p["offerings"][0]["price"], p["offerings"][0]["quantity"], p["sku"])
                                  for p in json["products"]])
        elif method == "DELETE" and re.fullmatch(r"/images/\d+", son):
            i = int(son.rsplit("/", 1)[1])
            assert i in [x["listing_image_id"] for x in self.R]
            self.R = [x for x in self.R if x["listing_image_id"] != i]
            self._dus(i)
        elif method == "POST" and son == "/variation-images":
            idler = {x["listing_image_id"] for x in self.R}
            assert all(set(b) == {"property_id", "value_id", "image_id"} and b["image_id"] in idler for b in json["variation_images"])
            self.bag = json["variation_images"]
        elif method == "PATCH" and son == "":
            assert set(data) == {"description"} and self.L["state"] == "active"
            self.L["description"] = html.escape(data["description"])
        else:
            raise AssertionError((method, yol))
        return y(dict(self.L))

    def post(self, url, files=None, data=None, headers=None, timeout=None):
        assert url == f"{E.API}/shops/1/listings/{LID}/images", url
        if self._yaz("POST", url.replace(E.API, "")):
            return Yanit({}, self.kota, 500)
        self.sayac += 1
        i = int(data["rank"]) - 1
        g = self._gorsel(self.sayac, data["alt_text"], 2000)
        self.dosya[self.sayac] = files["image"][1].read()
        if data.get("overwrite") == "true":
            self._dus(self.R[i]["listing_image_id"])
            self.R[i] = g
        else:
            assert i == len(self.R), "araya ekleme"
            self.R.append(g)
        if self.kayip == len(self.yazim):              # yazildi ama cevap gelmedi
            return Yanit({}, self.kota, 502)
        return Yanit(dict(listing_image_id=self.sayac), self.kota, 201)

    def get(self, url, timeout=None):
        m = re.fullmatch(r"https://[iv]\.etsystatic\.com/(?:video/)?(\d+)\.(jpg|mp4)", url)
        return Yanit({}, 0, 200, b"film" if m[2] == "mp4" else self.dosya[int(m[1])])


def kos(s, mod, d, confirm=None, hedef="yeni"):
    E.requests.request, E.requests.post, M.requests.get, E.TokenStore = s.request, s.post, s.get, Token
    try:
        return M.main(["--mod", mod, "--hedef", hedef, "--out", str(Path(d, "out")), "--durum", str(Path(d, "DURUM.json")), "--medya", MEDYA, "--yedek", str(Path(d, "out", "YEDEK")),
                       "--confirm", M.ONAY.get(mod, "") if confirm is None else confirm])
    except SystemExit as e:
        return str(e.code)


def kur(**k):
    """Sahte ilan + alinip plana sabitlenmis yedek."""
    s, d = Sahte(**k), tempfile.mkdtemp()
    r = kos(s, "yedek", d)
    assert r == 0 and not s.yazim, r
    P["yedek_sha256"] = json.loads(Path(d, "out", "OZET.json").read_text())["ilan_sha256"]
    return s, d


def yeni_mi(s):
    ids = [x["listing_image_id"] for x in s.R]
    return ([html.unescape(x["alt_text"]) for x in s.R] == [g["alt"] for g in P["gorseller"]] and [s.dosya[i] for i in ids] == [g["dosya"].encode() for g in P["gorseller"]]
            and {b["value_id"]: b["image_id"] for b in s.bag} == {s.kim[(200, r)]: ids[8 + i] for i, r in enumerate(RENK)}
            and [x[:4] for x in M.secenekler(s.inv)] == [[b, r, "SKU-" + b[:2], f] for b, f in FIYAT.items() for r in RENK])


# --- plan
m = json.dumps(P_ASIL, ensure_ascii=False)
kontrol("plan: 14 gorsel, 6 renk kendi dosyasinda, alt metin <= 250, uzun tire yok", len(P["gorseller"]) == 14 and len({g["alt"] for g in P["gorseller"]}) == 14 and len({g["sha256"] for g in P_ASIL["gorseller"]}) == 14
        and max(len(g["alt"]) for g in P["gorseller"]) <= 250 and not re.search("[–—]", m) and [g["renk"].upper().replace(" ", "_") in g["dosya"] for g in P["gorseller"][8:]] == [True] * 6)
kontrol("plan: yalniz bu ilan, dijital gorsel yok", P["ilan"] == M.LID == str(LID) and "DIJITAL" not in m and '24×30"' == P["kaldir_boy"] not in P["boylar"])
kontrol("celiski: bilinen kotu sozler yakalanir", all(M.CELISKI.search(t) for t in ("14 sizes, from 5 x 7", "24 x 30 inches", "24×30″", "in 14 Größen", "14種類のサイズ", "14 размеров", "all 14", "20 x 30, 24x30, 24 x 36")))
kontrol("celiski: olculer ve 13 boy yakalanmaz", not any(M.CELISKI.search(t) for t in ("13 sizes, from 5 x 7", "11 x 14, 12 x 16", "11x14", "11 × 14\"", "14 x 11", "24 x 36 inches", "114 pieces", "June 2014", "4570143387")))

# --- yedek
s, d = kur()
Y = json.loads(Path(d, "out", "YEDEK", "ILAN.json").read_text())
kontrol("yedek: 12 gorsel + film dosyasi, 84 secenek, yazim yok", len(Y["gorsel"]) == 12 and len(Y["secenek"]) == 84 and Path(d, "out", "YEDEK", Y["film"][0]["dosya"]).read_bytes() == b"film" and not s.yazim
        and Y["gorsel"][0]["sha256"] == hashlib.sha256(b"eski1").hexdigest())
s2 = Sahte(); s2.soru[0]["question_text"] = "Name Under Aries"
kontrol("yedek: baska burcun ilani -> DUR", str(kos(s2, "yedek", tempfile.mkdtemp())).startswith("DUR: ilan beklenen degil"))

# --- yaz
kontrol("yaz: confirm yanlis -> DUR, yazim yok", str(kos(s, "yaz", d, confirm="x")).startswith("DUR: --confirm") and not s.yazim)
P["ilan"] = "4633975933"
kontrol("yaz: planda baska ilan -> DUR", "plandaki ilan" in str(kos(s, "yaz", d)) and not s.yazim)
P["ilan"] = M.LID
kontrol("yaz: PASS, hedef tam", kos(s, "yaz", d) == 0 and yeni_mi(s))
kontrol("yaz: 1 envanter + 14 gorsel + 1 bag, silme / PATCH yok", len(s.yazim) == 16 and {y[0] for y in s.yazim} == {"PUT", "POST"})
kontrol("yaz: film, soru, metin degismedi", s.film[0]["video_id"] == 7 and s.L["description"] == html.escape(ACIKLAMA))
n = len(s.yazim)
kontrol("kontrol: PASS, yazim yok", kos(s, "kontrol", d) == 0 and len(s.yazim) == n)
kontrol("yaz: ikinci kosu yalniz renk bagini yeniler", kos(s, "yaz", d) == 0 and len(s.yazim) == n + 1 and yeni_mi(s))
kontrol("geri: PASS, yedekteki hal", kos(s, "geri", d) == 0 and [s.dosya[x["listing_image_id"]] for x in s.R] == [b"eski%d" % i for i in range(1, 13)] and len(M.secenekler(s.inv)) == 84
        and [x["alt_text"] for x in s.R] == [f"Old card {i}" for i in range(1, 13)] and {b["value_id"]: b["image_id"] for b in s.bag} == {s.kim[(200, r)]: s.R[6 + i]["listing_image_id"] for i, r in enumerate(RENK)})
kontrol("kontrol eski: PASS; kontrol yeni: FAIL", kos(s, "kontrol", d, hedef="eski") == 0 and kos(s, "kontrol", d) == 1)
for ng in (9, 14, 17, 20):
    s, d = kur(n_gorsel=ng)
    a = kos(s, "yaz", d)
    kontrol(f"yaz: {ng} eski gorselle PASS, sonra geri PASS", a == 0 and yeni_mi(s) and kos(s, "geri", d) == 0 and len(s.R) == ng)
for ne in ("kes", "kayip"):                    # her yazim adiminda kesinti: sonraki kosu tamamlar
    for i in range(1, 20):                     # 1 envanter + 14 gorsel + 3 silme + 1 renk bagi
        s, d = kur(n_gorsel=17)
        setattr(s, ne, i)
        a, b = kos(s, "yaz", d), kos(s, "yaz", d)
        gorsel_adimi = 2 <= i <= 15
        if (a == 0) != (ne == "kayip" and not gorsel_adimi) or b != 0 or not yeni_mi(s):
            kontrol(f"yaz: {ne} {i}. yazimda toparlanir ({a} / {b})", False)
            break
    else:
        kontrol(f"yaz: {ne}: her kesinti noktasi ikinci kosuda toparlanir", True)
s, d = kur(); s.bayat = 3
kontrol("yaz: bayat okumada beklenir, PASS", kos(s, "yaz", d) == 0 and yeni_mi(s))


def durur(ad, boz, soz, mod="yaz", **k):
    s, d = kur(**k)
    boz(s)
    r = str(kos(s, mod, d))
    kontrol(f"{mod}: {ad} -> DUR, yazim yok", r.startswith("DUR") and soz in r and not s.yazim)


durur("baslik yedekten sonra degismis", lambda s: s.L.update(title="x"), "yedekten farkli")
durur("ilan yayinda degil", lambda s: s.L.update(state="inactive"), "yayinda degil")
durur("taslak", lambda s: s.L.update(state="draft"), "yayinda degil")
durur("fiyat degismis", lambda s: s.inv["products"][0]["offerings"][0]["price"].update(amount=1), "fiyat")
durur("adet degismis (satis)", lambda s: s.inv["products"][0]["offerings"][0].update(quantity=998), "adet")
durur("aciklama degismis", lambda s: s.L.update(description="x"), "aciklama")
durur("film degismis", lambda s: s.film.clear(), "yedekten farkli")
durur("kota az", lambda s: setattr(s, "kota", 100), "kalan kota")
durur("aciklamada 14 sizes", lambda s: None, "celisiyor", aciklama=ACIKLAMA.replace("13 sizes", "14 sizes"))
durur("ceviride 24x30", lambda s: None, "celisiyor", ceviri={"de": dict(title="T", description="Bis 24 × 30 Zoll", tags=[])})
durur("geri: baslik degismis", lambda s: s.L.update(title="x"), "yedekten farkli", mod="geri")
s, d = kur(); s.R[2] = s._gorsel(555, "elle konan", 2000)
r = str(kos(s, "yaz", d))
kontrol("yaz: elle degismis gorselin ustune yazilmaz", "elle bakilmali" in r and not any(y[1].endswith("/images") for y in s.yazim))
s, d = kur(); p_ = Path(MEDYA, P["gorseller"][3]["dosya"]); asil = p_.read_bytes(); p_.write_bytes(b"x")
kontrol("yaz: gorsel onaylanandan farkli -> DUR", str(kos(s, "yaz", d)).startswith("DUR: gorsel") and not s.yazim)
p_.write_bytes(asil)
Path(d, "out", "YEDEK", "ILAN.json").write_text("{}")
kontrol("yaz: yedek sabitlenen degil -> DUR", str(kos(s, "yaz", d)).startswith("DUR: yedek") and not s.yazim)

# --- izin listesi
api = M.Istemci(Token())
api.yaz_izni = True


def yasak(m_, yol, **k):
    try:
        api._izin(m_, yol, k.get("veri"))
    except SystemExit as e:
        return str(e.code).startswith("YASAK")
    return False


kontrol("izin: baska ilan, baska uc, durum degisimi, serbest silme ve serbest envanter yasak", all([
    yasak("POST", "/shops/1/listings/4633975933/images"), yasak("PATCH", f"/shops/1/listings/{LID}", veri={"state": "active"}), yasak("POST", "/shops/1/listings"),
    yasak("DELETE", f"/listings/{LID}"), yasak("DELETE", f"/shops/1/listings/{LID}/images/5"), yasak("PUT", f"/listings/{LID}/inventory", veri={"products": []}),
    yasak("POST", f"/shops/1/listings/{LID}/videos"), yasak("PUT", f"/shops/1/listings/{LID}/translations/de", veri={})]))
kontrol("izin: bu ilanin gorseli serbest, izin kapaliyken yasak", not yasak("POST", f"/shops/1/listings/{LID}/images") and [setattr(api, "yaz_izni", False), yasak("POST", f"/shops/1/listings/{LID}/images")][1])

# --- is akisi: yazan iki mod Serdar onay kapisina bagli (sablon birebir), kapi metni bozulunca FAIL
import u2_env_koruma as EK  # noqa: E402
W = "(inputs.mod == 'yaz' && inputs.confirm == 'BOGA_BASAK_CANLI') || (inputs.mod == 'geri' && inputs.confirm == 'BOGA_BASAK_GERI')"
YML = (M.Path(__file__).resolve().parents[2] / ".github" / "workflows" / "boga-basak-ilan.yml").read_text(encoding="utf-8")


def kapili(t):
    kapi = EK.kapi_job_metni(W, "@@").split("@@")[1].split("\n", 1)[1]
    return (kapi in t and EK.KAPI_BAGLANTI.format(kif=EK.kapili_if(W)) in t and "    steps:\n" + EK.onay_sonucu_metni(W) in t and len(re.findall(r"^  [a-z-]+:\n", t.split("\njobs:\n")[1], re.M)) == 2
            and t.index("kilit_bekle.py") < t.index("TEMP/ETSY_TOKEN.json") < t.index("secrets.ETSY_API_KEY"))


kontrol("is akisi: kapi sablonu birebir, kilit tokendan once", kapili(YML))
kontrol("is akisi: bozuk kapi yakalanir", not any(kapili(YML.replace(a_, b_, 1)) for a_, b_ in (("    environment: serdar-yayin\n", ""), ("    needs: serdar-onay\n", ""), ('[ "$REF" = "refs/heads/main" ]', "true"),
                                                                                             ("BOGA_BASAK_GERI')", "X')"))))

print(f"\n{'FAIL ' + str(HATA) if HATA else 'TUMU PASS'}")
sys.exit(1 if HATA else 0)
