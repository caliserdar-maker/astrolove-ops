#!/usr/bin/env python3
"""boga_basak_ilan + boga_basak_film testi: ag KAPALI, gercek etsy_common istemcisi, sahte requests. Sahte Etsy canli okumadaki gibi davranir: metinler HTML kodlu doner,
envanter yaziminda deger kimlikleri korunur, ustune yazilan / silinen gorselin renk bagi duser, okuma bir sure bayat gelebilir.
Kullanim: python3 scripts/etsy/test_boga_basak_ilan.py"""
import copy
import hashlib
import html
import json
import os
import re
import socket
import subprocess
import sys
import tempfile
import textwrap
from pathlib import Path


def _ag_yok(*a, **k):
    raise AssertionError("gercek ag acilmaya calisildi")


socket.socket.connect = _ag_yok
socket.create_connection = _ag_yok
sys.path.insert(0, str(Path(__file__).resolve().parent))
os.environ.pop("BB_PLAN", None)                 # once plan 1; plan 2 dosyanin sonunda
import boga_basak_film as FM  # noqa: E402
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
Path(MEDYA, "FILM.mp4").write_bytes(b"yeni film")
P["film"].update(sha256=hashlib.sha256(b"yeni film").hexdigest(), eski_id=7, acik=["film-ekle", "film-kaldir"])
NOT = E.ARTWORK_NOTE["en"]
ESKI, YENI = P["metin"][0]
ACIKLAMA = "Taurus & Virgo's print.  \n\nPRINT\n⭐ Matte art paper. " + ESKI + "\n\nARTWORK NOTE\n" + NOT + "\n"
CEVIRI = {x: dict(title=f"{x} &amp; T", description=f"Metin &amp; {x}.  \n{'AB ' + c[0][0] if x == 'ja' else c[0][0]} 5 x 7, 24 x 36\n\nNOT\n" + E.ARTWORK_NOTE[x], tags=["a b", "c&#39;d"]) for x, c in P["metin_ceviri"].items()}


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
        self.kim, self.kota_film = {}, None
        boy = list(FIYAT.items())
        boy.insert(9, ['24×30"', 112.49])
        self.L = dict(listing_id=LID, state="active", title="Taurus &amp; Virgo", description=html.escape(aciklama), tags=["taurus gifts"], materials=["matte art paper", "ink"],
                      shop_section_id=5, taxonomy_id=1027, shipping_profile_id=9, return_policy_id=8, who_made="i_did", when_made="made_to_order", is_supply=False,
                      should_auto_renew=True, is_customizable=False, is_personalizable=True, listing_type="physical", processing_min=4, processing_max=7, language="en-US",
                      price=dict(amount=3749, divisor=100), production_partners=[dict(production_partner_id=6)], views=1)
        self.inv = self._inv([(b, r, f, 999, "SKU-" + b[:2], r != "Pure White", 4) for b, f in boy for r in RENK])      # bir renk kapali: acik / kapali hali de tasinmali
        self.dosya = {100 + i: b"eski%d" % i for i in range(1, n_gorsel + 1)}
        self.R = [self._gorsel(100 + i, f"Old card {i}", 3000) for i in range(1, n_gorsel + 1)]
        self.bag = [dict(property_id=200, value_id=self.kim[(200, r)], image_id=self.R[n_gorsel - 6 + i]["listing_image_id"]) for i, r in enumerate(RENK)]
        self.soru = [dict(question_text=t, required=True) for t in ("Name Under Taurus", "Name Under Virgo", "Your message")]
        self.cev = copy.deepcopy(CEVIRI if ceviri is None else ceviri)
        self.film, self.film_bayt, self.film_gec, self.film_tek, self.film_no, self.film_ek, self.film_bozar = [self._film(7)], {7: b"film"}, 0, False, None, False, False

    def _film(self, i):
        return dict(video_id=i, video_url=f"https://v.etsystatic.com/video/{i}.mp4", width=1, height=1, video_state="active")

    def _gorsel(self, i, alt, en):
        return dict(listing_image_id=i, alt_text=html.escape(alt), full_width=en, full_height=en, url_fullxfull=f"https://i.etsystatic.com/{i}.jpg")

    def _kimlik(self, p, v):
        return self.kim.setdefault((p, v), 5000 + len(self.kim))

    def _inv(self, s):
        return dict(products=[dict(sku=k, is_deleted=False, property_values=[
            dict(property_id=513, property_name="Size", scale_id=None, values=[html.escape(b)], value_ids=[self._kimlik(513, b)]),
            dict(property_id=200, property_name="Primary color", scale_id=None, values=[r], value_ids=[self._kimlik(200, r)])],
            offerings=[dict(price=dict(amount=round(f * 100), divisor=100), quantity=n, is_enabled=c, is_deleted=False, readiness_state_id=h)]) for b, r, f, n, k, c, h in s],
            price_on_property=[513], quantity_on_property=[], sku_on_property=[], readiness_state_on_property=[])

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
            F = self.film
            if son == "/videos" and self.film_gec > 0 and len(self.film) and self.film[-1]["video_id"] > 7:
                self.film_gec -= 1
                if self.film_ek and not self.film_gec:
                    self.film.append(self._film(8))
                F = [f for f in self.film if f["video_id"] == 7]
            if son == "/videos" and self.kota_film:          # ilk film okumasinda (yuklemeden hemen once) kota biter
                self.kota_film -= 1
                if not self.kota_film:
                    return Yanit(dict(results=F), 5)
            ek = dict(videos=F, translations={k: dict(t, language=k) for k, t in self.cev.items()}, personalization=dict(personalization_questions=self.soru)) if "Translations" in str((params or {}).get("includes")) else {}
            return y({"": dict(self.L, images=G, **ek), "/images": dict(results=G), "/inventory": self.inv, "/variation-images": dict(results=self.bag),
                      "/personalization": dict(personalization_questions=self.soru), "/properties": dict(results=[dict(property_id=3, value_ids=[4])]),
                      "/videos": dict(results=F)}[son])
        if self._yaz(method, yol):
            return y({}, 400)
        if method == "PUT" and yol == f"/listings/{LID}/inventory":
            assert all(set(v) == {"property_id", "property_name", "values"} and "&" not in v["values"][0] for p in json["products"] for v in p["property_values"])
            assert json["price_on_property"] == [513] and json["sku_on_property"] == [] and json["quantity_on_property"] == []
            self.inv = self._inv([(p["property_values"][0]["values"][0], p["property_values"][1]["values"][0], p["offerings"][0]["price"], p["offerings"][0]["quantity"], p["sku"],
                                   p["offerings"][0]["is_enabled"], p["offerings"][0]["readiness_state_id"])
                                  for p in json["products"]])
        elif method == "DELETE" and re.fullmatch(r"/images/\d+", son):
            i = int(son.rsplit("/", 1)[1])
            assert i in [x["listing_image_id"] for x in self.R]
            self.R = [x for x in self.R if x["listing_image_id"] != i]
            self._dus(i)
        elif method == "DELETE" and re.fullmatch(r"/videos/\d+", son):
            assert int(son.rsplit("/", 1)[1]) in [f["video_id"] for f in self.film]
            self.film = [f for f in self.film if f["video_id"] != int(son.rsplit("/", 1)[1])]
        elif method == "POST" and son == "/variation-images":
            idler = {x["listing_image_id"] for x in self.R}
            assert all(set(b) == {"property_id", "value_id", "image_id"} and b["image_id"] in idler for b in json["variation_images"])
            self.bag = json["variation_images"]
        elif method == "PATCH" and son == "":
            assert set(data) == {"description"} and self.L["state"] == "active"
            self.L["description"] = html.escape(data["description"])
        elif method == "PUT" and son.startswith("/translations/"):
            x = son.rsplit("/", 1)[1]
            assert set(data) == {"title", "description", "tags"} and x in self.cev and "&amp;" not in data["title"]
            self.cev[x] = dict(title=html.escape(data["title"]), description=html.escape(data["description"]), tags=[html.escape(g) for g in data["tags"].split(",")])
        else:
            raise AssertionError((method, yol))
        return y(dict(self.L))

    def post(self, url, files=None, data=None, headers=None, timeout=None):
        if url == f"{E.API}/shops/1/listings/{LID}/videos":
            if self._yaz("POST", url.replace(E.API, "")):
                return Yanit({}, self.kota, 400)
            self.sayac += 1
            i = self.film_no or self.sayac
            if i == -1:
                return Yanit({}, self.kota, 201)
            self.film_bayt[i] = files["video"][1].read()
            if self.film_bozar:
                self.L["title"] = "bozuldu"
            self.film = ([] if self.film_tek else self.film) + [self._film(i)]
            return Yanit({}, self.kota, 502) if self.kayip == len(self.yazim) else Yanit(dict(video_id=i), self.kota, 201)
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
        return Yanit({}, 0, 200, self.film_bayt[int(m[1])] if m[2] == "mp4" else self.dosya[int(m[1])])


UZAK, DRIVE = "gdrive:sahte/DURUM.json", dict(kapali=False, icerik=None)


def _rclone(k, **_):
    assert k[:2] == ["rclone", "copyto"] and k[3] == UZAK
    if not DRIVE["kapali"]:
        DRIVE["icerik"] = json.loads(Path(k[2]).read_text())
    return type("R", (), dict(returncode=int(DRIVE["kapali"])))


GERCEK_RUN = subprocess.run
FM.subprocess.run = _rclone


def kos(s, mod, d, confirm=None, hedef="yeni"):
    if mod == "film":                                   # iki adim arka arkaya: ekle PASS ise kaldir
        return kos(s, "film-ekle", d, confirm) or kos(s, "film-kaldir", d, confirm)
    E.requests.request, E.requests.post, M.requests.get, E.TokenStore = s.request, s.post, s.get, Token
    try:
        if mod in FM.ONAY:
            return FM.main(["--mod", mod, "--out", str(Path(d, "out")), "--durum", str(Path(d, "DURUM.json")), "--medya", MEDYA, "--yedek", str(Path(d, "out", "YEDEK")),
                            "--durum-uzak", UZAK, "--confirm", FM.ONAY[mod] if confirm is None else confirm])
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


def ceviri_ham(s):
    return {x: html.unescape(t["description"]) for x, t in s.cev.items()}


def yeni_mi(s):
    ids = [x["listing_image_id"] for x in s.R]
    return ([f["video_id"] for f in s.film] == [7] and [html.unescape(x["alt_text"]) for x in s.R] == [g["alt"] for g in P["gorseller"]] and [s.dosya[i] for i in ids] == [g["dosya"].encode() for g in P["gorseller"]]
            and {b["value_id"]: b["image_id"] for b in s.bag} == {s.kim[(200, r)]: ids[8 + i] for i, r in enumerate(RENK)}
            and html.unescape(s.L["description"]) == ACIKLAMA.replace(ESKI, YENI) and ceviri_ham(s) == {x: html.unescape(t["description"]).replace("14", "13") for x, t in CEVIRI.items()} and M.secenekler(s.inv) == [[b, r, "SKU-" + b[:2], f, 999, r != "Pure White", 4] for b, f in FIYAT.items() for r in RENK])


# --- plan
m = json.dumps(P_ASIL, ensure_ascii=False)
kontrol("plan: 14 gorsel, 6 renk kendi dosyasinda, alt metin <= 250, uzun tire yok", len(P["gorseller"]) == 14 and len({g["alt"] for g in P["gorseller"]}) == 14 and len({g["sha256"] for g in P_ASIL["gorseller"]}) == 14
        and max(len(g["alt"]) for g in P["gorseller"]) <= 250 and not re.search("[–—]", m) and [g["renk"].upper().replace(" ", "_") in g["dosya"] for g in P["gorseller"][8:]] == [True] * 6)
kontrol("plan: metin yalniz onayli cumle, cevirilerde yalniz 14 -> 13", P["metin"] == [["14 sizes, from 5 x 7 to 24 x 36 inches, plus A4 to A2.", "13 sizes: 10 from 5 x 7 to 24 x 36 inches, plus A4, A3 and A2."]]
        and set(P["metin_ceviri"]) == set(M.DILLER) and all(len(c) == 1 and c[0][0].count("14") == 1 and c[0][0].replace("14", "13") == c[0][1] for c in P["metin_ceviri"].values()))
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
kontrol("yaz: 1 envanter + 1 aciklama + 9 ceviri + 14 gorsel + 1 bag, silme ve film yok", len(s.yazim) == 26 and [y[0] for y in s.yazim] == ["PUT", "PATCH"] + ["PUT"] * 9 + ["POST"] * 15 and not any("/videos" in y[1] for y in s.yazim))
kontrol("yaz: ceviri basligi ve etiketleri ayni", all((html.unescape(t["title"]), [html.unescape(g) for g in t["tags"]]) == (html.unescape(CEVIRI[x]["title"]), ["a b", "c'd"]) for x, t in s.cev.items()))
kontrol("yaz: soru, baslik degismedi; aciklamanin gerisi harfi harfine ayni", s.L["title"] == "Taurus &amp; Virgo"
        and html.unescape(s.L["description"]).replace(YENI, ESKI) == ACIKLAMA)
n = len(s.yazim)
kontrol("kontrol: PASS, yazim yok", kos(s, "kontrol", d) == 0 and len(s.yazim) == n)
kontrol("yaz: ikinci kosu yalniz renk bagini yeniler", kos(s, "yaz", d) == 0 and len(s.yazim) == n + 1 and yeni_mi(s))
kontrol("geri: PASS, yedekteki hal", kos(s, "geri", d) == 0 and html.unescape(s.L["description"]) == ACIKLAMA and ceviri_ham(s) == {x: html.unescape(t["description"]) for x, t in CEVIRI.items()} and [s.dosya[x["listing_image_id"]] for x in s.R] == [b"eski%d" % i for i in range(1, 13)] and len(M.secenekler(s.inv)) == 84
        and [s.film_bayt[f["video_id"]] for f in s.film] == [b"film"] and [x["alt_text"] for x in s.R] == [f"Old card {i}" for i in range(1, 13)] and {b["value_id"]: b["image_id"] for b in s.bag} == {s.kim[(200, r)]: s.R[6 + i]["listing_image_id"] for i, r in enumerate(RENK)})
kontrol("kontrol eski: PASS; kontrol yeni: FAIL", kos(s, "kontrol", d, hedef="eski") == 0 and kos(s, "kontrol", d) == 1)
for ng in (9, 14, 17, 20):
    s, d = kur(n_gorsel=ng)
    a = kos(s, "yaz", d)
    kontrol(f"yaz: {ng} eski gorselle PASS, sonra geri PASS", a == 0 and yeni_mi(s) and kos(s, "geri", d) == 0 and len(s.R) == ng)
for ne in ("kes", "kayip"):                    # her yazim adiminda kesinti: sonraki kosu tamamlar
    for i in range(1, 30):                     # 1 envanter + 1 aciklama + 9 ceviri + 14 gorsel + 3 silme + 1 renk bagi
        s, d = kur(n_gorsel=17)
        setattr(s, ne, i)
        a, b = kos(s, "yaz", d), kos(s, "yaz", d)
        gorsel_adimi = 12 <= i <= 25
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
durur("film yok", lambda s: s.film.clear(), "taninmiyor")
durur("film yayinda degil", lambda s: s.film[0].update(video_state="inactive"), "taninmiyor")
durur("film elle degismis", lambda s: s.film.__setitem__(0, s._film(8)), "taninmiyor")
durur("ikinci bir film eklenmis", lambda s: s.film.append(s._film(8)), "taninmiyor")
durur("gorsel elle degismis", lambda s: s.R.__setitem__(4, s._gorsel(555, "elle konan", 2000)), "elle bakilmali")
durur("soru degismis", lambda s: s.soru[2].update(required=False), "yedekten farkli")
durur("secenek kapatilmis", lambda s: s.inv["products"][0]["offerings"][0].update(is_enabled=False), "secenek")
durur("kota az", lambda s: setattr(s, "kota", 100), "kalan kota")
durur("aciklamada baska 14 sizes", lambda s: None, "celisiyor", aciklama=ACIKLAMA + "\nAll 14 sizes ship free.")
durur("ceviride 24x30", lambda s: None, "celisiyor", ceviri={**CEVIRI, "de": dict(CEVIRI["de"], description=CEVIRI["de"]["description"] + " Bis 24 × 30 Zoll")})
durur("ceviri yedekten sonra degismis", lambda s: s.cev["fr"].update(description="x"), "yedekten farkli")
durur("ceviri basligi degismis", lambda s: s.cev["fr"].update(title="x"), "yedekten farkli")
durur("geri: baslik degismis", lambda s: s.L.update(title="x"), "yedekten farkli", mod="geri")
s, d = kur(); s.kes = 5; kos(s, "yaz", d); n = len(s.yazim)
kontrol("geri: hic degismemis gorseller yeniden yuklenmez", kos(s, "geri", d) == 0 and not any(y[1].endswith("/images") for y in s.yazim) and [x["listing_image_id"] for x in s.R] == list(range(101, 113)))

# --- film (boga_basak_film.py): gorsel kosusundan SONRA ayri kosu
YUK = lambda s: sum(y[1].endswith("/videos") for y in s.yazim)      # noqa: E731
SIL = lambda s: [int(y[1].rsplit("/", 1)[1]) for y in s.yazim if y[0] == "DELETE" and "/videos/" in y[1]]      # noqa: E731
BAYT = lambda s: [s.film_bayt[f["video_id"]] for f in s.film]      # noqa: E731


def kurf(**k):
    """Gorselleri degismis ilan; film kosusuna hazir."""
    s, d = kur()
    assert kos(s, "yaz", d) == 0
    s.yazim.clear()
    for a, v in k.items():
        setattr(s, a, v)
    return s, d


def durum(d):
    return json.loads(Path(d, "DURUM.json").read_text())


s, d = kurf()
kontrol("film: confirm yanlis -> DUR", str(kos(s, "film", d, confirm="BOGA_BASAK_CANLI")).startswith("DUR: --confirm") and not s.yazim)
kontrol("film: PASS; yalniz 1 yukleme + eski filmin silinmesi, baska hicbir sey degismez", kos(s, "film", d) == 0 and BAYT(s) == [b"yeni film"] and [y[0] for y in s.yazim] == ["POST", "DELETE"] and SIL(s) == [7]
        and [setattr(s, "film", [s._film(7)]), yeni_mi(s)][1])
IDS = lambda s: [f["video_id"] for f in s.film]      # noqa: E731
s, d = kurf()
kontrol("film-kaldir: yeni film eklenmeden DUR, yazim yok", "once film-ekle" in str(kos(s, "film-kaldir", d)) and not s.yazim)
kontrol("film-ekle: yalniz 1 yukleme, eski film durur, silme yok", kos(s, "film-ekle", d) == 0 and [y[0] for y in s.yazim] == ["POST"] and IDS(s)[0] == 7 and BAYT(s) == [b"film", b"yeni film"])
kontrol("film-ekle ikinci kez: yazim yok", kos(s, "film-ekle", d) == 0 and len(s.yazim) == 1)
kontrol("iki film birlikteyken gorsel kosusu, kontrol ve geri kilitlenmez, filmlere dokunmaz", kos(s, "kontrol", d) == 0 and json.loads(Path(d, "out", "KONTROL.json").read_text())["film_hali"] == "eski ve yeni" and kos(s, "yaz", d) == 0
        and kos(s, "geri", d) == 0 and kos(s, "yaz", d) == 0 and BAYT(s) == [b"film", b"yeni film"])
n = len(s.yazim)
kontrol("film-kaldir: yalniz eski film silinir, yukleme yok", kos(s, "film-kaldir", d) == 0 and [y[0] for y in s.yazim[n:]] == ["DELETE"] and SIL(s) == [7] and BAYT(s) == [b"yeni film"])
s, d = kurf(); kos(s, "film-ekle", d); s.film[1]["video_state"] = "inactive"
kontrol("film-kaldir: yeni film yayinda degilse eski silinmez", "hicbir film silinmedi" in str(kos(s, "film-kaldir", d)) and SIL(s) == [])
s, d = kurf(); kos(s, "film-ekle", d); s.film.append(s._film(8))
kontrol("film-kaldir: taninmayan ucuncu film varsa hicbiri silinmez", "taninmiyor" in str(kos(s, "film-kaldir", d)) and SIL(s) == [] and kos(s, "kontrol", d) == 1)
P["film"]["acik"] = ["film-ekle"]
s, d = kurf(); kos(s, "film-ekle", d)
kontrol("film-kaldir planda acik degilken DUR (ekleme onayi silmeyi acmaz)", "planda kapali" in str(kos(s, "film-kaldir", d)) and SIL(s) == [])
kontrol("film-ekle onay sozu film-kaldir'i calistirmaz", str(kos(s, "film-kaldir", d, confirm="BOGA_BASAK_FILM_EKLE")).startswith("DUR: --confirm"))
P["film"]["acik"] = ["film-ekle", "film-kaldir"]
kontrol("film_hali: eski + taninmayan ya da iki yeni film taninmaz", M.film_hali([s._film(7) | dict(id=7, durum="active"), dict(id=8, durum="active")], {}) is None
        and M.film_hali([dict(id=8, durum="active"), dict(id=9, durum="active")], {"bizim_film": {"8": P["film"]["sha256"], "9": P["film"]["sha256"]}}) is None)
P["film"]["acik"] = []
kontrol("film_hali: film adimi planda kapaliyken iki film taninmaz (eski kapi)", M.film_hali([dict(id=7, durum="active"), dict(id=8, durum="active")], {"bizim_film": {"8": P["film"]["sha256"]}}) is None)
P["film"]["acik"] = ["film-ekle", "film-kaldir"]
IKI = {"bizim_film": {"8": P["film"]["sha256"]}}
kontrol("film_hali: iki filmden biri yayinda degilse taninmaz (sira fark etmez)", M.film_hali([dict(id=7, durum="active"), dict(id=8, durum="active")], IKI) == "eski ve yeni"
        and all(M.film_hali([dict(id=7, durum=a), dict(id=8, durum=b)], IKI) is None for a, b in (("active", "inactive"), ("inactive", "active"))))
s, d = kurf(kes=1); a = str(kos(s, "film-ekle", d))      # Etsy yuklemeyi aninda reddeder (400)
kontrol("film-ekle: aninda ret: ne yapilacagi yazar, kayit temiz, eski film durur", "Etsy filmi kabul etmedi" in a and "Serdar'a sorulur" in a and "film_suren" not in durum(d) and IDS(s) == [7] and SIL(s) == [])
kontrol("film-ekle: ret sonrasi gorsel kosusu ve kontrol calisir, yeniden film-ekle PASS", kos(s, "kontrol", d) == 0 and kos(s, "yaz", d) == 0 and kos(s, "film-ekle", d) == 0 and BAYT(s) == [b"film", b"yeni film"])
s, d = kurf(); kos(s, "film-ekle", d); D_ = durum(d); s.film.append(s._film(9)); D_["bizim_film"]["9"] = P["film"]["sha256"]; Path(d, "DURUM.json").write_text(json.dumps(D_))
kontrol("film-kaldir: yeni film iki kez yuklenmisse silmez, fazlasini soyler", "birden cok kez" in str(kos(s, "film-kaldir", d)) and SIL(s) == [])
s, d = kurf(); kos(s, "film", d); asil, y9 = P["film"]["eski_id"], IDS(s)[0]
P["film"]["eski_id"] = y9                                 # yanlis plan: eski_id yeni filmin numarasina cevrilmis, yedek de yeni filmden alinmis
sha0 = P["yedek_sha256"]
assert kos(s, "yedek", d) == 0
P["yedek_sha256"] = json.loads(Path(d, "out", "OZET.json").read_text())["ilan_sha256"]
kontrol("eski_id yanlislikla yeni film yapilirsa yeni film ne silinir ne ikinci kez yuklenir", all("plan yanlis" in str(kos(s, m_, d)) for m_ in ("film-kaldir", "film-ekle")) and IDS(s) == [y9])
P["yedek_sha256"] = sha0
P["film"]["eski_id"] = asil
s, d = kurf(); kos(s, "film", d)
kontrol("film: ikinci kosu hic yazmaz; kontrol PASS", kos(s, "film", d) == 0 and len(s.yazim) == 2 and kos(s, "kontrol", d) == 0)
kontrol("film degistikten sonra gorsel kosusu ve geri filme dokunmaz", kos(s, "yaz", d) == 0 and kos(s, "geri", d) == 0 and BAYT(s) == [b"yeni film"])
kontrol("kontrol: hangi filmin canlida oldugunu yazar", [kos(s, "kontrol", d, hedef="eski"), json.loads(Path(d, "out", "KONTROL.json").read_text())["film_hali"]] == [0, "yeni"])
P["film"]["acik"] = []
s, d = kurf()
kontrol("film: planda kapaliyken DUR, yazim yok", "planda kapali" in str(kos(s, "film", d)) and not s.yazim)
P["film"]["acik"] = ["film-ekle", "film-kaldir"]
s, d = kur()
kontrol("film: yeni kapak canlida degilse DUR, yazim yok", "yeni kapak canlida degil" in str(kos(s, "film", d)) and not s.yazim)
s, d = kurf(); s.inv["products"][0]["offerings"][0].update(quantity=998)
kontrol("film: arada satis olsa da PASS", kos(s, "film", d) == 0 and BAYT(s) == [b"yeni film"])
s, d = kurf(film_tek=True)
kontrol("film: Etsy eskiyi kendisi kaldirirsa PASS, silme yok", kos(s, "film", d) == 0 and BAYT(s) == [b"yeni film"] and SIL(s) == [])
s, d = kurf(film_gec=5)
kontrol("film: gec gorunurse bekler, PASS", kos(s, "film", d) == 0 and BAYT(s) == [b"yeni film"] and YUK(s) == 1)
s, d = kurf(film_gec=9999)
a, b = str(kos(s, "film", d)), str(kos(s, "film", d))
ok = "hicbir film silinmedi" in a and "hicbir film silinmedi" in b and YUK(s) == 1 and SIL(s) == [] and len(s.film) == 2
s.film_gec = 0
kontrol("film: hic gorunmezken 2 kosu tek yukleme, silme yok; gorununce toparlar", ok and kos(s, "film", d) == 0 and BAYT(s) == [b"yeni film"] and YUK(s) == 1)
s, d = kurf(film_gec=9999); kos(s, "film", d); s.film.pop(); s.film_gec = 0; r = str(kos(s, "film", d))
D_ = durum(d); D_.pop("bizim_film"); Path(d, "DURUM.json").write_text(json.dumps(D_))
kontrol("film: Etsy filmi reddederse eski film durur; mesajdaki elle adimdan sonra PASS", "bizim_film" in r and SIL(s) == [] and kos(s, "film", d) == 0 and BAYT(s) == [b"yeni film"])
for ad, dustu in (("ilana ulasmis", False), ("ulasmamis", True)):
    s, d = kurf(kayip=1); a = str(kos(s, "film", d))
    if dustu:
        s.film.pop()
    b = str(kos(s, "film", d))
    kontrol(f"film: cevap gelmemis, film {ad}: ne yeniden yuklenir ne silinir, yol gosterir", "502" in a and "elle bakilmali" in b and "bizim_film" in b and YUK(s) == 1 and SIL(s) == [] and s.film[0]["video_id"] == 7)
    D_ = durum(d); D_.pop("film_suren")
    if not dustu:
        D_.setdefault("bizim_film", {})[str(s.film[1]["video_id"])] = P["film"]["sha256"]
    Path(d, "DURUM.json").write_text(json.dumps(D_))
    kontrol(f"film: {ad}: mesajdaki elle adimdan sonra PASS", kos(s, "film", d) == 0 and BAYT(s) == [b"yeni film"] and YUK(s) == (2 if dustu else 1))
s, d = kurf(film_gec=9999); kos(s, "film", d)
for ad, kayit in (("yukleme cevabindan sonra", DRIVE["icerik"]), ("yukleme sirasinda", {**{k: v for k, v in DRIVE["icerik"].items() if not k.startswith("film_") and k != "bizim_film"}, "film_suren": P["film"]["sha256"]})):
    Path(d, "DURUM.json").write_text(json.dumps(kayit))          # makine oldu: yerel dosya yok, yalniz Drive'daki kayit
    kos(s, "film", d)
    kontrol(f"film: makine {ad} olurse Drive kaydi ikinci yuklemeyi onler", YUK(s) == 1 and SIL(s) == [])
s, d = kurf(); DRIVE["kapali"] = True; a = str(kos(s, "film", d)); DRIVE["kapali"] = False
kontrol("film: durum Drive'a yazilamazsa film yuklenmez, kilit kalmaz", "film yuklenmedi" in a and not s.yazim and kos(s, "film", d) == 0)
s, d = kurf(); kos(s, "film", d); s.film.insert(0, s._film(7))
kontrol("film: silinen eski film listede bir sure daha gorunurse yeni film silinmez", [kos(s, "film", d), BAYT(s), YUK(s)] == [0, [b"yeni film"], 1])
s, d = kurf(); kos(s, "film", d); s.film = [s._film(7)]
kontrol("film: liste bayatlayip yalniz eskiyi gosterirse yeniden yuklenmez, silme yok", "hicbir film silinmedi" in str(kos(s, "film", d)) and YUK(s) == 1 and SIL(s) == [7])
s, d = kurf(kes=2); a = str(kos(s, "film", d))
kontrol("film: silme reddedilirse iki film kalir, sonraki kosu toparlar", a != "0" and len(s.film) == 2 and kos(s, "film", d) == 0 and BAYT(s) == [b"yeni film"] and YUK(s) == 1)
s, d = kurf(film_no=7)
kontrol("film: Etsy eski numarayi donerse DUR, silme yok", "numarasi anlasilmadi" in str(kos(s, "film", d)) and SIL(s) == [])
s, d = kurf(film_no=-1)
kontrol("film: numarasiz cevap -> DUR, silme yok", "numarasi anlasilmadi" in str(kos(s, "film", d)) and SIL(s) == [])
for alan, deger in (("video_state", "inactive"), ("video_url", None)):
    s, d = kurf(); asil_f = Sahte._film; Sahte._film = lambda self, i: dict(asil_f(self, i), **{alan: deger})
    r = str(kos(s, "film", d)); Sahte._film = asil_f
    kontrol(f"film: yeni filmde {alan}={deger} -> eski silinmez", "hicbir film silinmedi" in r and SIL(s) == [] and s.film[0]["video_id"] == 7)
s, d = kurf(film_gec=3, film_ek=True)
kontrol("film: beklerken elle film eklenirse hicbir film silinmez", "taninmiyor" in str(kos(s, "film", d)) and SIL(s) == [])
for ad, boz in (("baska film", lambda s: s.film.__setitem__(0, s._film(8))), ("ek film", lambda s: s.film.append(s._film(8))), ("ilan pasif", lambda s: s.L.update(state="inactive")),
                ("kota az", lambda s: setattr(s, "kota", 100)), ("baska burc", lambda s: s.soru[0].update(question_text="Name Under Aries"))):
    s, d = kurf(); boz(s)
    kontrol(f"film: {ad} -> DUR, yazim yok", str(kos(s, "film", d)).startswith("DUR") and not s.yazim)
s, d = kurf(); s.film.clear()
kontrol("film: ilan filmsizse yalniz yuklenir", kos(s, "film", d) == 0 and BAYT(s) == [b"yeni film"] and SIL(s) == [])
s, d = kurf(kota_film=1)
kontrol("film: kota tabaninda yuklenmez, kilit kalmaz", str(kos(s, "film", d)).startswith("DUR: kota") and "film_suren" not in durum(d) and not s.yazim and [setattr(s, "kota_film", None), kos(s, "film", d)][1] == 0)
s, d = kurf(); Path(d, "out", "YEDEK", "film_1_7.mp4").write_bytes(b"x")
kontrol("film: eski filmin yedegi bozuksa DUR", "yedek filmi" in str(kos(s, "film", d)) and not s.yazim)
s, d = kurf(); Path(MEDYA, "FILM.mp4").write_bytes(b"baska")
kontrol("film: film onaylanandan farkli -> DUR", "film yok ya da" in str(kos(s, "film", d)) and not s.yazim)
Path(MEDYA, "FILM.mp4").write_bytes(b"yeni film")
P["film"]["eski_id"] = 9
kontrol("film: planda baska eski film -> DUR", "plandaki film degil" in str(kos(s, "film", d)) and not s.yazim)
P["film"]["eski_id"] = 7
s, d = kurf(film_bozar=True)
kontrol("film: film kosusunda baska alan degisirse FAIL yazar", kos(s, "film", d) == 1 and json.loads(Path(d, "out", "FILM.json").read_text())["kotu"] == ["film disi alan"])

# --- geri okuma: tek alan bozulunca yalniz o alan FAIL
for ad, boz, bek in (("secenek", lambda s: s.inv["products"].pop(), "secenek"), ("alt metin", lambda s: s.R[3].update(alt_text="x"), "gorsel"), ("renk bagi", lambda s: s.bag.pop(), "renk_bagi"),
                     ("ayni alt metinli baska gorsel", lambda s: s.R.__setitem__(2, dict(s.R[2], listing_image_id=556)), "gorsel_kimlik"),
                     ("kucuk gorsel", lambda s: s.R[0].update(full_width=300, full_height=300), "gorsel_boy"), ("baska film", lambda s: s.film.__setitem__(0, s._film(8)), "film"), ("iki film", lambda s: s.film.append(s._film(7)), "film"),
                     ("soru", lambda s: s.soru.pop(), "soru"), ("aciklama", lambda s: s.L.update(description="x"), "aciklama_en"), ("RU aciklama", lambda s: s.cev["ru"].update(description="x"), "aciklama_ru"),
                     ("fiyat alani", lambda s: s.L.update(price=dict(amount=1, divisor=100)), "alan.price"), ("etiket", lambda s: s.cev["de"].update(tags=["z"]), "ceviri.de")):
    s, d = kur(); kos(s, "yaz", d); boz(s)
    r = kos(s, "kontrol", d), json.loads(Path(d, "out", "KONTROL.json").read_text())["kotu"]
    kontrol(f"kontrol: {ad} bozulunca yalniz [{bek}] FAIL", r == (1, [bek]))
s, d = kur(); P["gorseller"][0]["alt"] += " museum quality"
kontrol("yaz: alt metinde yasak ifade -> DUR, yazim yok", str(kos(s, "yaz", d)).startswith("DUR") and not s.yazim)
P["gorseller"][0]["alt"] = P_ASIL["gorseller"][0]["alt"]
s, d = kur(); p_ = Path(MEDYA, P["gorseller"][3]["dosya"]); asil = p_.read_bytes(); p_.write_bytes(b"x")
kontrol("yaz: gorsel onaylanandan farkli -> DUR", str(kos(s, "yaz", d)).startswith("DUR: gorsel") and not s.yazim)
p_.write_bytes(asil)
Path(d, "out", "YEDEK", "ILAN.json").write_text("{}")
kontrol("yaz: yedek sabitlenen degil -> DUR", str(kos(s, "yaz", d)).startswith("DUR: yedek") and not s.yazim)

# --- plan 2 (Serdar 24 Ara "Evet"): cerceve cumlesi, 9 ceviride boy cumlesi, 2. gorselin golgesi. Canli hal: plan 1 yazilmis ilan
P1 = copy.deepcopy(P)
P2 = json.loads(Path(M.__file__).with_name("boga_basak_ilan_2.json").read_text(encoding="utf-8"))
P2_ASIL = copy.deepcopy(P2)
for g in P2["gorseller"]:
    Path(MEDYA, g["dosya"]).write_bytes(g["dosya"].encode())
    g["sha256"] = hashlib.sha256(g["dosya"].encode()).hexdigest()
P2["film"].update(sha256=P1["film"]["sha256"], eski_id=7)
P.clear(); P.update(P2)
_not = lambda x: E.ARTWORK_NOTE[x]      # noqa: E731
A2 = "Taurus & Virgo's print.  \n\n⭐ Matte art paper. " + YENI + "\n" + P["metin"][0][0] + "\n\nARTWORK NOTE\n" + _not("en") + "\n"
C2 = {x: dict(title=f"{x} &amp; T", description=html.escape(f"Metin & {x}.  \n⭐ AB. {c[0][0]}\n{c[1][0]}\n\nNOT\n{_not(x)}\n"), tags=["a b", "c&#39;d"]) for x, c in P["metin_ceviri"].items()}
H2 = A2.replace(*P["metin"][0]).replace(*P["metin"][1])


def kur2(**k):
    """Plan 1 yazilmis ilan: 13 boy, aracin yukledigi 14 gorsel (DURUM kaydinda), plan 2 metninin eski hali; yedek yeni alinir."""
    s, d = Sahte(n_gorsel=14, aciklama=A2, ceviri=C2, **k), tempfile.mkdtemp()
    s.inv["products"] = [p for p in s.inv["products"] if "24" not in p["property_values"][0]["values"][0] or "36" in p["property_values"][0]["values"][0] or p["property_values"][0]["values"][0][:2] != "24"]
    for i, g in enumerate(P1["gorseller"]):
        s.R[i].update(alt_text=html.escape(g["alt"]), full_width=2000, full_height=2000)      # dosya Etsy'nin sikistirdigi kopya: ozeti asildan farkli
    Path(d, "DURUM.json").write_text(json.dumps(dict(bizim={str(x["listing_image_id"]): g["sha256"] for x, g in zip(s.R, P1["gorseller"])})))
    r = kos(s, "yedek", d)
    assert r == 0 and not s.yazim, r
    P["yedek_sha256"] = json.loads(Path(d, "out", "OZET.json").read_text())["ilan_sha256"]
    return s, d


def yeni2_mi(s, d):
    ids = [x["listing_image_id"] for x in s.R]
    return (ids[0] == 101 and ids[2:] == list(range(103, 115)) and ids[1] > 9000 and s.dosya[ids[1]] == b"02_TASARIM_HIKAYESI_2.jpg" and html.unescape(s.L["description"]) == H2 and [f["video_id"] for f in s.film] == [7]
            and {b["value_id"]: b["image_id"] for b in s.bag} == {s.kim[(200, r)]: ids[8 + i] for i, r in enumerate(RENK)} and len(M.secenekler(s.inv)) == 78
            and all(html.unescape(s.cev[x]["description"]) == html.unescape(C2[x]["description"]).replace(*c[0]).replace(*c[1]).replace(*c[2]) for x, c in P["metin_ceviri"].items()))


m2 = json.dumps(P2_ASIL, ensure_ascii=False)
kontrol("plan 2: yalniz 2. gorsel ve metin plan 1'den farkli; uzun tire yok; film adimlari gecerli; boy kalkmaz", [i for i, (a, b) in enumerate(zip(P_ASIL["gorseller"], P2_ASIL["gorseller"])) if a != b] == [1]
        and P2_ASIL["gorseller"][1]["alt"] == P_ASIL["gorseller"][1]["alt"] and P2_ASIL["boylar"] == P_ASIL["boylar"] and P2_ASIL["ilan"] == P_ASIL["ilan"] and not re.search("[–—]", m2) and set(P2_ASIL["film"]["acik"]) <= set(FM.ONAY) and P2_ASIL["kaldir_boy"] is None)
kontrol("plan 2: EN 2, her ceviride 3 cumle; son hali cercevesiz beyan notu", len(P["metin"]) == 2 and set(P["metin_ceviri"]) == set(M.DILLER) and all(len(c) == 3 for c in P["metin_ceviri"].values())
        and all(E.ARTWORK_NOTE[x].replace(*c[-1]) == E.ARTWORK_NOTE_CERCEVESIZ[x] != E.ARTWORK_NOTE[x] for x, c in {**P["metin_ceviri"], "en": P["metin"]}.items()))
kontrol("plan 2: cevirilerde 13, 10, 5 x 7, 24 x 36, A4, A3, A2 var", all(all(q in c[0][1] for q in ("13", "10", "5 x 7", "24 x 36", "A4", "A3", "A2")) and c[0][0].count("13") == 1 for c in P["metin_ceviri"].values()))
kontrol("plan 2: metinlerde yasak ifade yok", not E.metin_yasak_kapisi("PATCH", f"/shops/1/listings/{LID}", data={"description": " ".join(b for c in (P["metin"], *P["metin_ceviri"].values()) for _, b in c)}, mod="ENGEL"))
kontrol("plan 2: 2. gorselin dosyasi eskisinden farkli; metin onayli metin (sabit ozet)", P2_ASIL["gorseller"][1]["sha256"] != P_ASIL["gorseller"][1]["sha256"] and P2_ASIL["degisen_gorsel"] == [2]
        and hashlib.sha256(json.dumps([P2_ASIL["metin"], P2_ASIL["metin_ceviri"]], ensure_ascii=False, sort_keys=True).encode()).hexdigest() == "0ca32dc65782a2e6b62804e9699aed086a38438f64f1a83ef1d459c4bc8b2d9c")
s, d = kur2(); eski2 = (html.unescape(s.L["description"]), ceviri_ham(s))
kontrol("plan 2 yaz: PASS; yalniz 1 aciklama + 9 ceviri + 1 gorsel + 1 renk bagi", kos(s, "yaz", d) == 0 and yeni2_mi(s, d) and [y[0] for y in s.yazim] == ["PATCH"] + ["PUT"] * 9 + ["POST"] * 2 and not any("/inventory" in y[1] or "/videos" in y[1] for y in s.yazim))
kontrol("plan 2 kontrol: yeni PASS, eski FAIL", kos(s, "kontrol", d) == 0 and kos(s, "kontrol", d, hedef="eski") == 1)
n = len(s.yazim)
kontrol("plan 2 geri: PASS; metinler ve yalniz 2. gorsel geri konur", kos(s, "geri", d) == 0 and (html.unescape(s.L["description"]), ceviri_ham(s)) == eski2 and [x["listing_image_id"] for i, x in enumerate(s.R) if i != 1] == [101, *range(103, 115)]
        and s.dosya[s.R[1]["listing_image_id"]] == b"eski2" and sum(y[1].endswith("/images") for y in s.yazim[n:]) == 1)
for ne in ("kes", "kayip"):
    for i in range(1, 13):
        s, d = kur2(); setattr(s, ne, i); kos(s, "yaz", d)
        if kos(s, "yaz", d) != 0 or not yeni2_mi(s, d):
            kontrol(f"plan 2: {ne} {i}. yazimda toparlanir", False)
            break
    else:
        kontrol(f"plan 2: {ne}: her kesinti noktasi ikinci kosuda toparlanir", True)
for ad, boz, soz in (("2. gorsel elle degismis", lambda s: s.R.__setitem__(1, s._gorsel(555, "elle", 2000)), "elle bakilmali"), ("satis olmus", lambda s: s.inv["products"][0]["offerings"][0].update(quantity=998), "adet"),
                     ("aciklama degismis", lambda s: s.L.update(description="x"), "aciklama"), ("24x30 geri gelmis", lambda s: s.inv["products"].append(copy.deepcopy(s.inv["products"][0])), "secenek"), ("film degismis", lambda s: s.film.__setitem__(0, s._film(8)), "taninmiyor")):
    s, d = kur2(); boz(s); r = str(kos(s, "yaz", d))
    kontrol(f"plan 2 yaz: {ad} -> DUR, yazim yok", r.startswith("DUR") and soz in r and not s.yazim)
s, d = kur2(); Path(d, "DURUM.json").write_text("{}"); r = str(kos(s, "yaz", d))
kontrol("plan 2 yaz: yukleme kaydi yoksa 14 gorsel yeniden yuklenmez -> DUR, yazim yok", r.startswith("DUR") and "yalniz [2]" in r and not s.yazim)
s, d = kur2(); s.R[2]["alt_text"] = "elle"; r = str(kos(s, "yaz", d))
kontrol("plan 2 yaz: 3. gorselin yazisi degismis -> DUR, yazim yok", r.startswith("DUR") and not s.yazim)
P["not"] = ""
s, d = kur2(); r = str(kos(s, "yaz", d))
kontrol("plan 2: cercevesiz not baglami olmadan beyan kapisi ceviriyi durdurur", r != "0" and not any("/translations/" in y[1] for y in s.yazim))
P["not"] = "cercevesiz"
E.BEYAN_HATA.clear()
N_ = E.ARTWORK_NOTE["de"], E.ARTWORK_NOTE_CERCEVESIZ["de"]
with E.artwork_kabul():
    a_ = [E.beyan_var(t, "de") for t in N_]
with E.artwork_kabul_cercevesiz():
    b_ = [E.beyan_var(t, "de") for t in N_]
kontrol("beyan: eski baglam yalniz eski notu, yeni baglam yalniz yeni notu kabul eder; baglamsiz ikisi de yok", (a_, b_, [E.beyan_var(t, "de") for t in N_]) == ([True, False], [False, True], [False, False]))

# --- plan 3 (Serdar 24 Ara 20:45 "Evet", hazirlik): teslim + A4 notu, tekrar eden cumle, onizleme cumlesi, ornek isimli 10-14. Canli hal: plan 2 yazilmis ilan
P3 = json.loads(Path(M.__file__).with_name("boga_basak_ilan_3.json").read_text(encoding="utf-8"))
P3_ASIL = copy.deepcopy(P3)
TP = json.loads(Path(M.__file__).with_name("cift_poster_toplu.json").read_text(encoding="utf-8"))
_foto = "All product and room photos are digital mockups for display."
kontrol("plan 3: teslim ve onizleme cumleleri 77 ilaninkiyle birebir; yalniz 10-14 gorselleri plan 2'den farkli, yazilari 77'nin kalibi", P3["metin"][1:] == TP["metin"][3:] and P3["metin_ceviri"] == {x: c[3:] for x, c in TP["metin_ceviri"].items()}
        and P3["metin"][0] == [_foto + "\n\nEvery symbol is an original hand-drawn AstroLoveArt design.", _foto]
        and [i + 1 for i, (a, b) in enumerate(zip(P2_ASIL["gorseller"], P3["gorseller"])) if a != b] == P3["degisen_gorsel"] == [10, 11, 12, 13, 14] and [g["alt"] for g in P3["gorseller"][9:]] == [g["alt"].format(a="Taurus", b="Virgo") for g in TP["gorseller"][9:]]
        and all(a["dosya"] != b["dosya"] and a["sha256"] != b["sha256"] and a["renk"] == b["renk"] for a, b in zip(P2_ASIL["gorseller"][9:], P3["gorseller"][9:])) and P3["boylar"] == P2_ASIL["boylar"] and P3["ilan"] == P2_ASIL["ilan"] and P3["film"]["acik"] == [])
for g in P3["gorseller"]:
    Path(MEDYA, g["dosya"]).write_bytes(g["dosya"].encode())
    g["sha256"] = hashlib.sha256(g["dosya"].encode()).hexdigest()
P3["film"].update(sha256=P1["film"]["sha256"], eski_id=7)
P.clear(); P.update(P3)
_yn = lambda x: E.ARTWORK_NOTE_CERCEVESIZ[x]      # noqa: E731
A3 = "Taurus & Virgo's print.  \n\n" + P["metin"][2][0] + "\n" + P["metin"][1][0] + "\n\nARTWORK NOTE\n" + _yn("en") + "\n\nEvery symbol is an original hand-drawn AstroLoveArt design.\n"
C3 = {x: dict(title=f"{x} &amp; T", description=html.escape(f"Metin & {x}.  \n{c[1][0]}\n{c[0][0]}\n\nNOT\n{_yn(x)}\n"), tags=["a b", "c&#39;d"]) for x, c in P["metin_ceviri"].items()}


def kur3(**k):
    """Plan 2 yazilmis ilan."""
    global A2, C2
    asil2, A2, C2, P1["gorseller"] = (A2, C2, P1["gorseller"]), A3, C3, P2["gorseller"]
    try:
        return kur2(**k)
    finally:
        A2, C2, P1["gorseller"] = asil2


def yeni3_mi(s, d):
    ids, m = [x["listing_image_id"] for x in s.R], A3
    for c in P["metin"]:
        m = m.replace(*c)
    return (ids[:9] == list(range(101, 110)) and all(i > 9000 and s.dosya[i] == g["dosya"].encode() for i, g in zip(ids[9:], P["gorseller"][9:])) and html.unescape(s.L["description"]) == m and [f["video_id"] for f in s.film] == [7]
            and {b["value_id"]: b["image_id"] for b in s.bag} == {s.kim[(200, r)]: ids[8 + i] for i, r in enumerate(RENK)} and len(M.secenekler(s.inv)) == 78 and s.L["title"] == "Taurus &amp; Virgo"
            and all(html.unescape(s.cev[x]["description"]) == html.unescape(C3[x]["description"]).replace(*c[0]).replace(*c[1]) and s.cev[x]["title"] == C3[x]["title"] for x, c in P["metin_ceviri"].items()))


s, d = kur3(); P["yedek_sha256"] = ""; r = str(kos(s, "yaz", d))
kontrol("plan 3: yedek sabitlenmeden yaz DUR, yazim yok", r.startswith("DUR") and "yedek" in r and not s.yazim)
s, d = kur3(); P["film"]["eski_id"] = None; q = json.loads(Path(d, "DURUM.json").read_text()); q["bizim_film"] = {"7": P["film"]["sha256"]}; Path(d, "DURUM.json").write_text(json.dumps(q)); r = str(kos(s, "yaz", d)); P["film"]["eski_id"] = 7
kontrol("plan 3: film numarasi bosken yaz DUR, yazim yok", r.startswith("DUR") and "eski_id" in r and not s.yazim)
kontrol("plan 3: yedek ve film birlikte sabit; film yeni film (kaldirilan eskisi degil)", re.fullmatch(r"\d+_\d+", P3_ASIL["yedek_kosu"]) and re.fullmatch("[0-9a-f]{64}", P3_ASIL["yedek_sha256"]) and P3_ASIL["film"]["eski_id"] == 862563271 != P2_ASIL["film"]["eski_id"])
s, d = kur3(); eski3 = (html.unescape(s.L["description"]), ceviri_ham(s))
kontrol("plan 3 yaz: PASS; 1 aciklama + 9 ceviri + 5 gorsel + 1 renk bagi", kos(s, "yaz", d) == 0 and yeni3_mi(s, d) and [y[0] for y in s.yazim] == ["PATCH"] + ["PUT"] * 9 + ["POST"] * 6)
kontrol("plan 3 kontrol: yeni PASS, eski FAIL", kos(s, "kontrol", d) == 0 and kos(s, "kontrol", d, hedef="eski") == 1)
kontrol("plan 3 geri: PASS; metin ve yalniz 10-14 geri konur", kos(s, "geri", d) == 0 and (html.unescape(s.L["description"]), ceviri_ham(s)) == eski3 and [x["listing_image_id"] for x in s.R[:9]] == list(range(101, 110)) and [s.dosya[x["listing_image_id"]] for x in s.R[9:]] == [b"eski%d" % i for i in range(10, 15)])
for ne in ("kes", "kayip"):
    kotu = []
    for i in range(1, 17):
        s, d = kur3(); setattr(s, ne, i); kos(s, "yaz", d)
        if kos(s, "yaz", d) != 0 or not yeni3_mi(s, d):
            kotu.append(i)
    kontrol(f"plan 3: {ne}: her kesinti noktasi ikinci kosuda toparlanir {kotu}", not kotu)
s, d = kur3(); s.film[0] = s._film(8); r = str(kos(s, "yaz", d))
kontrol("plan 3 yaz: film plandaki degil -> DUR, yazim yok", r.startswith("DUR") and "taninmiyor" in r and not s.yazim)
P.clear(); P.update(P1)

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
    yasak("POST", f"/shops/1/listings/{LID}/videos"), yasak("DELETE", f"/shops/1/listings/{LID}/videos/7"), yasak("PUT", f"/shops/1/listings/{LID}/translations/de", veri={})]))
fapi = FM.Istemci(Token()); fapi.yaz_izni = fapi.film_izni = True; fapi.silinebilir_film = 7
api_, api = api, fapi
kontrol("izin (film): yalniz bu ilana film yukleme ve verilen numarayi silme", not yasak("POST", f"/shops/1/listings/{LID}/videos") and not yasak("DELETE", f"/shops/1/listings/{LID}/videos/7") and all([
    yasak("DELETE", f"/shops/1/listings/{LID}/videos/8"), yasak("POST", "/shops/1/listings/4633975933/videos"), yasak("POST", f"/shops/1/listings/{LID}/images"), yasak("PATCH", f"/shops/1/listings/{LID}", veri={}),
    yasak("PUT", f"/listings/{LID}/inventory", veri={}), [setattr(fapi, "film_izni", False), yasak("POST", f"/shops/1/listings/{LID}/videos")][1]]))
api = api_
kontrol("izin: bu ilanin gorseli serbest, izin kapaliyken yasak", not yasak("POST", f"/shops/1/listings/{LID}/images") and [setattr(api, "yaz_izni", False), yasak("POST", f"/shops/1/listings/{LID}/images")][1])

# --- is akisi: yazan uc mod Serdar onay kapisina bagli (sablon birebir), kapi metni bozulunca FAIL
import u2_env_koruma as EK  # noqa: E402
W = "(inputs.mod == 'yaz' && inputs.confirm == 'BOGA_BASAK_CANLI') || (inputs.mod == 'geri' && inputs.confirm == 'BOGA_BASAK_GERI') || (inputs.mod == 'film-ekle' && inputs.confirm == 'BOGA_BASAK_FILM_EKLE') || (inputs.mod == 'film-kaldir' && inputs.confirm == 'BOGA_BASAK_FILM_KALDIR')"
YML = (M.Path(__file__).resolve().parents[2] / ".github" / "workflows" / "boga-basak-ilan.yml").read_text(encoding="utf-8")


def kapili(t):
    kapi = EK.kapi_job_metni(W, "@@").split("@@")[1].split("\n", 1)[1]
    return (kapi in t and EK.KAPI_BAGLANTI.format(kif=EK.kapili_if(W)) in t and "    steps:\n" + EK.onay_sonucu_metni(W) in t and len(re.findall(r"^  [a-z-]+:\n", t.split("\njobs:\n")[1], re.M)) == 2
            and t.index("kilit_bekle.py") < t.index("TEMP/ETSY_TOKEN.json") < t.index("secrets.ETSY_API_KEY"))


kontrol("is akisi: tur 1 -> plan 1, tur 3 -> plan 3, tur 2 -> plan 2; kosu adinda plan yazar", "BB_PLAN: ${{ inputs.tur == '1' && 'boga_basak_ilan.json' || inputs.tur == '3' && 'boga_basak_ilan_3.json' || 'boga_basak_ilan_2.json' }}\n" in YML and 'options: ["3", "2", "1"], default: "2"' in YML
        and "\nrun-name: boga-basak-ilan ${{ inputs.mod }} plan ${{ inputs.tur }}\n" in YML)
kontrol("is akisi: kapi sablonu birebir, kilit tokendan once", kapili(YML))
kontrol("is akisi: bozuk kapi yakalanir", not any(kapili(YML.replace(a_, b_, 1)) for a_, b_ in (("    environment: serdar-yayin\n", ""), ("    needs: serdar-onay\n", ""), ('[ "$REF" = "refs/heads/main" ]', "true"),
                                                                                             ("BOGA_BASAK_GERI')", "X')"))))

GIRDI = textwrap.dedent(YML.split("      - name: Girdi kapisi\n        run: |\n")[1].split("      - uses:")[0])
SOZ = {"yaz": "BOGA_BASAK_CANLI", "geri": "BOGA_BASAK_GERI", "film-ekle": "BOGA_BASAK_FILM_EKLE", "film-kaldir": "BOGA_BASAK_FILM_KALDIR"}


def girdi(mod, soz):
    return GERCEK_RUN(["bash", "-e", "-c", GIRDI], env={"PATH": os.environ["PATH"], "MOD": mod, "CONFIRM": soz, "YON": "yeni"}, capture_output=True).returncode == 0


kontrol("is akisi: girdi kapisi her yazim modunu yalniz kendi onay sozuyle gecirir", all(girdi(m_, z) == (z == SOZ[m_]) for m_ in SOZ for z in (*SOZ.values(), "")) and girdi("kontrol", "") and not girdi("film", SOZ["film-ekle"]))
kontrol("is akisi: durum kaydi yedek ve kontrol disindaki butun modlarda Drive'a yazilir", YML.count('if [ "$MOD" != "yedek" ] && [ "$MOD" != "kontrol" ] && [ -f _work/DURUM.json ]; then') == 1)

print(f"\n{'FAIL ' + str(HATA) if HATA else 'TUMU PASS'}")
sys.exit(1 if HATA else 0)
