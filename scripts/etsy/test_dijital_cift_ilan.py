#!/usr/bin/env python3
"""dijital_cift_ilan testi: ag KAPALI, gercek etsy_common istemcisi, sahte requests. Sahte Etsy canli okumadaki gibi davranir (metinler HTML kodlu doner, soru
kimlikleri her yazimda degisir, okuma bir sure bayat gelebilir). Kullanim: python3 scripts/etsy/test_dijital_cift_ilan.py"""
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
import boga_basak_ilan as BB  # noqa: E402
import dijital_cift_ilan as M  # noqa: E402

KOK = Path(__file__).resolve().parents[2]
E = M.E
HATA = []
E.mask = lambda v: None
E.time.sleep = lambda n: None
os.environ.update(ETSY_API_KEY="k", ETSY_SHARED_SECRET="s", ETSY_SHOP_ID="1", TOKEN_FILE="yok")
LID, MEDYA = 4633975933, tempfile.mkdtemp()
P = M.PLAN["ilanlar"][str(LID)]
P_ASIL = copy.deepcopy(P)
for g in P["gorseller"]:                        # gercek gorseller depoda yok
    Path(MEDYA, g["dosya"]).write_bytes(g["dosya"].encode())
    g["sha256"] = hashlib.sha256(g["dosya"].encode()).hexdigest()
ACIKLAMA = "DIGITAL \u2014 Taurus & Virgo's file.  \n\n\u2b50 One JPG.\n\nARTWORK NOTE\n" + E.ARTWORK_NOTE["en"] + "\n"
CEVIRI = {x: dict(title=f"{x} &amp; T", description=f"Metin &amp; {x}.  \n\nNOT\n" + E.ARTWORK_NOTE[x], tags=["a b", "c&#39;d"]) for x in M.DILLER}
ESKI_SORU = [dict(question_type="dropdown", question_text="Color", required=True, options=[dict(label=x) for x in ("Midnight Blue", "Champagne Ivory")]),
             *[dict(question_type="text_input", question_text=x, required=True, instructions="Up to 11 letters &amp; capitals.", max_allowed_characters=11) for x in ("Left name", "Right name")]]
P["eski_metin_sha256"] = {"en": M.sha(M.duz(ACIKLAMA).encode()), **{x: M.sha(M.duz(t["description"]).encode()) for x, t in CEVIRI.items()}}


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
    """kes: n. yazim islenmeden hata; kayip: n. yazim islenir ama cevap gelmez."""
    def __init__(self, n_gorsel=12, kota=5000, kes=None, kayip=None, film=True):
        self.kota, self.kes, self.kayip, self.yazim, self.sayac, self.bayat, self._eski = kota, kes, kayip, [], 9000, 0, None
        self.L = dict(listing_id=LID, state="active", title="Taurus &amp; Virgo", description=html.escape(ACIKLAMA), tags=["taurus gifts"], materials=[], quantity=998,
                      shop_section_id=5, taxonomy_id=1027, shipping_profile_id=None, return_policy_id=None, who_made="i_did", when_made="made_to_order", is_supply=False,
                      should_auto_renew=True, is_customizable=False, is_personalizable=True, listing_type="download", language="en-US", price=dict(amount=1249, divisor=100), views=1)
        self.inv = dict(products=[dict(sku="", property_values=[], offerings=[dict(price=dict(amount=1249, divisor=100), quantity=998, is_enabled=True)])])
        self.dosya = {100 + i: b"eski%d" % i for i in range(1, n_gorsel + 1)}
        self.R = [self._gorsel(100 + i, f"Old card {i}", 1500) for i in range(1, n_gorsel + 1)]
        self.cev = copy.deepcopy(CEVIRI)
        self.film, self.film_bayt = [self._film(7)] if film else [], {7: b"film"}
        self.soru, self.film_gec = self._soru(ESKI_SORU), 0      # film_gec: yuklenen film bu kadar okumada listede gorunmez

    def _soru(self, qs):
        self.sayac += 1
        return [dict(question_id=self.sayac * 100 + i, max_allowed_files=None, add_on_price=None, **{"instructions": None, "max_allowed_characters": None,
                **q, **({"options": [dict(o, option_id=self.sayac + j) for j, o in enumerate(q["options"])]} if "options" in q else {})}) for i, q in enumerate(qs)]

    def _film(self, i):
        return dict(video_id=i, video_url=f"https://v.etsystatic.com/video/{i}.mp4", width=1, height=1, video_state="active")

    def _gorsel(self, i, alt, en):
        return dict(listing_image_id=i, alt_text=html.escape(alt), full_width=en, full_height=en, url_fullxfull=f"https://i.etsystatic.com/{i}.jpg")

    def galeri(self):
        return [dict(x, rank=i + 1) for i, x in enumerate(self.R)]

    def _yaz(self, m, yol):
        self.yazim.append((m, yol))
        self._eski = [self.bayat, self.galeri(), self.soru, list(self.film)]
        return self.kes == len(self.yazim)

    def request(self, method, url, params=None, data=None, json=None, headers=None, timeout=None):
        yol = url.replace(E.API, "")
        y = lambda j, kod=200: Yanit(j, self.kota, kod)     # noqa: E731
        kisa = yol.replace("/shops/1", "")
        assert kisa.startswith(f"/listings/{LID}"), ("baska ilan", yol)
        son = kisa.split(str(LID), 1)[1]
        if method == "GET":
            G, Q, F = self.galeri(), self.soru, self.film
            if son == "/videos" and self.film_gec > 0 and [f for f in F if f["video_id"] != 7]:
                self.film_gec -= 1
                F = []
            if self._eski and self._eski[0] > 0 and son in ("", "/personalization", "/videos"):
                self._eski[0] -= 1
                _, G, Q, F = self._eski
            if son.startswith("/translations/"):
                t = self.cev.get(son.rsplit("/", 1)[1])
                return y(t) if t else y({}, 404)
            return y({"": dict(self.L, images=G), "/images": dict(results=G), "/inventory": self.inv, "/files": dict(results=[]),
                      "/personalization": dict(personalization_questions=Q), "/properties": dict(results=[dict(property_id=3, value_ids=[4])]), "/videos": dict(results=F)}[son])
        if self._yaz(method, yol):
            return y({}, 400)
        if method == "DELETE" and re.fullmatch(r"/(images|videos)/\d+", son):
            i = int(son.rsplit("/", 1)[1])
            assert i in [x["listing_image_id"] for x in self.R] + [f["video_id"] for f in self.film]
            self.R = [x for x in self.R if x["listing_image_id"] != i]
            self.film = [f for f in self.film if f["video_id"] != i]
        elif method == "POST" and son == "/personalization?supports_multiple_personalization_questions=true":
            for q in json["personalization_questions"]:
                assert set(q) == ({"question_type", "question_text", "required", "options"} if q["question_type"] == "dropdown" else
                                  {"question_type", "question_text", "required", "instructions", "max_allowed_characters"}), q
            self.soru = self._soru(json["personalization_questions"])
        elif method == "PATCH" and son == "":
            assert set(data) == {"description"} and self.L["state"] == "active"
            self.L["description"] = html.escape(data["description"])
        elif method == "PUT" and son.startswith("/translations/"):
            x = son.rsplit("/", 1)[1]
            assert set(data) == {"title", "description", "tags"} and x in self.cev and "&amp;" not in data["title"]
            self.cev[x] = dict(title=html.escape(data["title"]), description=html.escape(data["description"]), tags=[html.escape(g) for g in data["tags"].split(",")])
        else:
            raise AssertionError((method, yol))
        return y({}, 400) if self.kayip == len(self.yazim) else y(dict(self.L))

    def post(self, url, files=None, data=None, headers=None, timeout=None):
        yol = url.replace(E.API, "")
        assert yol in (f"/shops/1/listings/{LID}/images", f"/shops/1/listings/{LID}/videos"), url
        if self._yaz("POST", yol):
            return Yanit({}, self.kota, 500)
        self.sayac += 1
        if yol.endswith("/videos"):
            self.film_bayt[self.sayac] = files["video"][1].read()
            self.film = [*self.film, self._film(self.sayac)]
            return Yanit({}, self.kota, 502) if self.kayip == len(self.yazim) else Yanit(dict(video_id=self.sayac), self.kota, 201)
        i, g = int(data["rank"]) - 1, self._gorsel(self.sayac, data["alt_text"], 2000)
        self.dosya[self.sayac] = files["image"][1].read()
        if data.get("overwrite") == "true":
            self.R[i] = g
        else:
            assert i == len(self.R), "araya ekleme"
            self.R.append(g)
        return Yanit({}, self.kota, 502) if self.kayip == len(self.yazim) else Yanit(dict(listing_image_id=self.sayac), self.kota, 201)

    def get(self, url, timeout=None):
        m = re.fullmatch(r"https://[iv]\.etsystatic\.com/(?:video/)?(\d+)\.(jpg|mp4)", url)
        return Yanit({}, 0, 200, self.film_bayt[int(m[1])] if m[2] == "mp4" else self.dosya[int(m[1])])


UZAK, DRIVE = "gdrive:sahte/DURUM.json", dict(kapali=False, icerik=None)


def _rclone(k, **_):
    assert k[:2] == ["rclone", "copyto"] and k[3] == UZAK
    if not DRIVE["kapali"]:
        DRIVE["icerik"] = json.loads(Path(k[2]).read_text())
    return type("R", (), dict(returncode=int(DRIVE["kapali"])))


M.subprocess.run = _rclone


def kos(s, mod, d, confirm=None, hedef="yeni", ilan=str(LID)):
    E.requests.request, E.requests.post, BB.requests.get, E.TokenStore = s.request, s.post, s.get, Token
    try:
        return M.main(["--mod", mod, "--ilan", ilan, "--hedef", hedef, "--out", str(Path(d, "out")), "--durum", str(Path(d, "DURUM.json")), "--medya", MEDYA, "--durum-uzak", UZAK,
                       "--yedek", str(Path(d, "out", "YEDEK")), "--confirm", M.ONAY.get(mod, "") if confirm is None else confirm])
    except SystemExit as e:
        return str(e.code)


def kur(**k):
    """Sahte ilan + alinip plana sabitlenmis yedek."""
    s, d = Sahte(**k), tempfile.mkdtemp()
    r = kos(s, "yedek", d)
    assert r == 0 and not s.yazim, r
    P["yedek_sha256"] = json.loads(Path(d, "out", "OZET.json").read_text())["ilan_sha256"]
    return s, d


def metin(s):
    return {"en": html.unescape(s.L["description"]), **{x: html.unescape(t["description"]) for x, t in s.cev.items()}}


def gorseller(s):
    return [(html.unescape(x["alt_text"]), s.dosya[x["listing_image_id"]]) for x in s.R]


def disi_ayni(s):
    """Baslik, etiket, fiyat, adet ve cevirilerin basligi / etiketi degismedi."""
    t = Sahte()
    return {k: v for k, v in s.L.items() if k != "description"} == {k: v for k, v in t.L.items() if k != "description"} and s.inv == t.inv and all(
        [html.unescape(a) for a in (s.cev[x]["title"], *s.cev[x]["tags"])] == [html.unescape(a) for a in (c["title"], *c["tags"])] for x, c in CEVIRI.items())


def yeni_mi(s):
    return (s.film == [] and gorseller(s) == [(g["alt"], g["dosya"].encode()) for g in P["gorseller"]] and metin(s) == {"en": P["aciklama"], **P["ceviri"]}
            and M.soru_govde(s.soru) == P["sorular"] and disi_ayni(s))


def eski_mi(s, n=12):
    return ([s.film_bayt[f["video_id"]] for f in s.film] == [b"film"] and gorseller(s) == [(f"Old card {i}", b"eski%d" % i) for i in range(1, n + 1)] and disi_ayni(s)
            and metin(s) == {"en": ACIKLAMA, **{x: html.unescape(t["description"]) for x, t in CEVIRI.items()}} and M.soru_govde(s.soru) == M.soru_govde(ESKI_SORU))


# --- plan
A = json.dumps(P_ASIL, ensure_ascii=False)
RENK = ["Midnight Blue", "Deep Black", "Pure White", "Burgundy Night", "Emerald Night", "Light Cream"]
BOY = ["5x7 in", "8x10 in", "11x14 in", "12x16 in", "12x18 in", "16x20 in", "16x24 in", "18x24 in", "20x30 in", "24x36 in", "A4", "A3", "A2"]
kontrol("plan: yalniz onayli ilan", list(M.PLAN["ilanlar"]) == [str(LID)] and P["cift"] == "TAURUS_VIRGO")
kontrol("plan: 12 ayri gorsel, alt metin <= 250, uzun tire ve eski renk / boy yok", len({g["sha256"] for g in P_ASIL["gorseller"]}) == len({g["alt"] for g in P["gorseller"]}) == 12
        and max(len(g["alt"]) for g in P["gorseller"]) <= 250 and not re.search("[\u2013\u2014\u2192]|Champagne|Parchment|24 ?x ?30", A))
kontrol("plan: kutular (6 renk, 13 boy, iki isim, mesaj; hepsi zorunlu; soru <= 45, secenek <= 20, yonerge <= 120)", [q["question_text"] for q in P["sorular"]] ==
        ["Color", "Size", "Name Under Taurus", "Name Under Virgo", "Your message"] and all(q["required"] for q in P["sorular"]) and [o["label"] for o in P["sorular"][0]["options"]] == RENK
        and [o["label"] for o in P["sorular"][1]["options"]] == BOY and [q["max_allowed_characters"] for q in P["sorular"][2:]] == [11, 11, 35]
        and all(len(q["question_text"]) <= 45 and len(q.get("instructions", "")) <= 120 and all(len(o["label"]) <= 20 for o in q.get("options", [])) for q in P["sorular"]))
OLCU = [b.replace(" in", "").replace("x", " x ") for b in BOY]


def tam(t):
    return all(x in t for x in RENK + OLCU + ["Two Signs, One Bond", "300 dpi", "13", "Taurus", "Virgo", "48", "12", "11", "35"])


kontrol("plan: her dilde 6 renk, 13 boy, klasik mesaj, sureler", set(P["ceviri"]) == set(M.DILLER) and all(tam(t) for t in [P["aciklama"], *P["ceviri"].values()]))
kontrol("plan: eksik renk ya da boy yakalanir", not tam(P["aciklama"].replace("Emerald Night", "")) and not tam(P["ceviri"]["de"].replace("20 x 30, ", "")))
sys.path.insert(0, str(KOK / "scripts" / "siparis_yeni"))
import girdi as G  # noqa: E402
kontrol("siparis sistemi: ilan dijital listede, renkler, boylar ve isim kutulari taniniyor", [c for c in G.DIJITAL_ILAN.read_text().split() if c.startswith(str(LID))] == [f"{LID},TAURUS_VIRGO"]
        and {r.lower() for r in RENK} == set(G.RENK) and all(G.olcu_coz(b) in G.OLCU for b in BOY) and all(G.isim_etiketi_kanonik(q["question_text"], P["cift"]) for q in P["sorular"][2:4]))

# --- yedek, prova
s, d = kur()
Y = json.loads(Path(d, "out", "YEDEK", "ILAN.json").read_text())
kontrol("yedek: gorsel ve film dosyalari, metin harfi harfine, yazim yok", len(Y["gorsel"]) == 12 and Path(d, "out", "YEDEK", Y["film"][0]["dosya"]).read_bytes() == b"film"
        and Y["alan"]["description"] == ACIKLAMA and not s.yazim)
kontrol("prova: PASS, yazim yok, yalniz beklenen alanlar", kos(s, "prova", d) == 0 and not s.yazim and json.loads(Path(d, "out", "PROVA.json").read_text())["degisecek"] ==
        sorted("aciklama_" + x for x in ("en", *M.DILLER)) + ["soru", "gorsel", "gorsel_kimlik", "gorsel_boy", "film"])
kontrol("kontrol: eski PASS, yeni FAIL", kos(s, "kontrol", d, hedef="eski") == 0 and kos(s, "kontrol", d) == 1 and not s.yazim)

# --- yaz / geri
kontrol("yaz: confirm yanlis ya da planda olmayan ilan -> DUR", str(kos(s, "yaz", d, confirm="x")).startswith("DUR: --confirm") and "planda yok" in str(kos(s, "yaz", d, ilan="4570226386")) and not s.yazim)
kontrol("yaz: PASS, hedef tam", kos(s, "yaz", d) == 0 and yeni_mi(s))
kontrol("yaz: 1 kutu + 1 aciklama + 9 ceviri + 12 gorsel + 1 film silme, bu sirayla", [y[0] for y in s.yazim] == ["POST", "PATCH"] + ["PUT"] * 9 + ["POST"] * 12 + ["DELETE"] and s.yazim[-1][1].endswith("/videos/7"))
n = len(s.yazim)
kontrol("kontrol PASS ve ikinci yaz hicbir sey yazmaz", kos(s, "kontrol", d) == 0 and kos(s, "yaz", d) == 0 and len(s.yazim) == n)
s.L["quantity"] = 997
s.inv["products"][0]["offerings"][0]["quantity"] = 997
kontrol("geri: satistan sonra da calisir (adet yazilmaz)", kos(s, "geri", d) == 0 and s.L["quantity"] == 997 and not any("inventory" in y[1] for y in s.yazim))
s.L["quantity"] = s.inv["products"][0]["offerings"][0]["quantity"] = 998
kontrol("geri: yedekteki hal tam (film dahil), kontrol eski PASS", eski_mi(s) and kos(s, "kontrol", d, hedef="eski") == 0)
kontrol("geri sonrasi yeniden yaz: PASS (geri yuklenen film taninir)", kos(s, "yaz", d) == 0 and yeni_mi(s))
for ng in (9, 14, 17):
    s, d = kur(n_gorsel=ng)
    kontrol(f"{ng} eski gorselle yaz PASS, geri PASS", kos(s, "yaz", d) == 0 and yeni_mi(s) and kos(s, "geri", d) == 0 and eski_mi(s, ng))
s, d = kur(film=False)
kontrol("filmsiz ilanda yaz PASS, geri film yuklemez", kos(s, "yaz", d) == 0 and yeni_mi(s) and kos(s, "geri", d) == 0 and not any("/videos" in y[1] for y in s.yazim))
for ne in ("kes", "kayip"):                    # her yazim adiminda kesinti: sonraki kosu tamamlar
    kotu = []
    for i in range(1, 30):                     # 1 + 1 + 9 + 12 + 5 silme + 1 film
        s, d = kur(n_gorsel=17)
        setattr(s, ne, i)
        a, b = kos(s, "yaz", d), kos(s, "yaz", d)
        if a == 0 or b != 0 or not yeni_mi(s):
            kotu.append((i, a, b))
    kontrol(f"yaz: {ne}: her kesinti noktasi ikinci kosuda toparlanir {kotu}", not kotu)
TAM = {"yaz": yeni_mi, "geri": eski_mi}
for ne in ("kes", "kayip"):                    # film disindaki her adimda kesinti; sonraki kosu ayni ya da TERS yonde: hepsi toparlanir
    for ilk, sonra in (("geri", "geri"), ("yaz", "geri"), ("geri", "yaz")):
        kotu = []
        for i in range(1, 24):                 # 1 kutu + 1 aciklama + 9 ceviri + 12 gorsel
            s, d = kur()
            if ilk == "geri":
                kos(s, "yaz", d)
            setattr(s, ne, len(s.yazim) + i)
            a, b = kos(s, ilk, d), kos(s, sonra, d)
            if a == 0 or b != 0 or not TAM[sonra](s):
                kotu.append((i, a, b))
        kontrol(f"{ilk} yarida ({ne}), sonra {sonra}: her nokta toparlanir {kotu}", not kotu)
for ne in ("kes", "kayip"):
    s, d = kur(); kos(s, "yaz", d); setattr(s, ne, len(s.yazim) + 24)
    a, b = kos(s, "geri", d), kos(s, "geri", d)
    kontrol(f"geri: film yuklemesinde {ne} -> ikinci kez yuklenmez, elle bakilir; gerisi tamam", a != 0 and "elle" in str(b) and sum("/videos" in y[1] and y[0] == "POST" for y in s.yazim) == 1
            and gorseller(s)[0] == ("Old card 1", b"eski1") and metin(s)["en"] == ACIKLAMA)
s, d = kur(); kos(s, "yaz", d); s.film_gec = 10
kontrol("geri: film gec gorunur -> beklenir, PASS", kos(s, "geri", d) == 0 and eski_mi(s))
s, d = kur(); kos(s, "yaz", d); s.film_gec = 60
a, b = kos(s, "geri", d), kos(s, "geri", d)
kontrol("geri: film cok gec gorunurse FAIL, ikinci kosu yeniden YUKLEMEZ", a == 1 and "yeniden yuklenmez" in str(b) and sum("/videos" in y[1] and y[0] == "POST" for y in s.yazim) == 1)
s.film_gec = 0
kontrol("geri: film gorununce ucuncu kosu PASS", kos(s, "geri", d) == 0 and eski_mi(s))
s, d = kur(); DRIVE["kapali"] = True
kontrol("yaz: durum Drive'a kaydedilemezse gorsel yazilmaz", "kaydedilemedi" in str(kos(s, "yaz", d)) and not any(y[1].endswith("/images") for y in s.yazim) and [DRIVE.update(kapali=False), kos(s, "yaz", d)][1] == 0
        and yeni_mi(s) and set(DRIVE["icerik"]["bizim"].values()) == {g["sha256"] for g in P["gorseller"]})
s, d = kur(); s.bayat = 3
kontrol("yaz: bayat okumada beklenir, PASS", kos(s, "yaz", d) == 0 and yeni_mi(s))


def durur(ad, boz, soz, mod="yaz", **k):
    s, d = kur(**k)
    boz(s)
    r, p = str(kos(s, mod, d)), str(kos(s, "prova", d))
    kontrol(f"{mod}: {ad} -> DUR, yazim yok", r.startswith("DUR") and soz in r and not s.yazim and p.startswith("DUR"))


durur("baslik degismis", lambda s: s.L.update(title="x"), "alan.title")
durur("etiket degismis", lambda s: s.L.update(tags=["x"]), "alan.tags")
durur("fiyat degismis", lambda s: s.inv["products"][0]["offerings"][0]["price"].update(amount=1), "secenek")
durur("taslak", lambda s: s.L.update(state="draft"), "yayinda degil")
durur("aciklama degismis", lambda s: s.L.update(description="x"), "aciklama_en")
durur("ceviri degismis", lambda s: s.cev["ja"].update(description="x"), "aciklama_ja")
durur("ceviri basligi degismis", lambda s: s.cev["ja"].update(title="x"), "ceviri.ja")
durur("kutu degismis", lambda s: s.soru[1].update(question_text="Name"), "soru")
durur("film elle degismis", lambda s: s.film.__setitem__(0, s._film(8)), "film")
durur("gorsel elle degismis", lambda s: s.R.__setitem__(4, s._gorsel(555, "elle konan", 2000)), "elle bakilmali")
durur("kota az", lambda s: setattr(s, "kota", 100), "kota")
for ad, boz in (("yasak soz", lambda: P.update(aciklama=P_ASIL["aciklama"] + " museum quality")), ("uzun tire", lambda: P.update(aciklama=P_ASIL["aciklama"] + " \u2014")),
                ("ceviride beyan yok", lambda: P["ceviri"].update(fr=P_ASIL["ceviri"]["fr"].replace(E.ARTWORK_NOTE["fr"], ""))),
                ("RU yasak soz", lambda: P["ceviri"].update(ru=P_ASIL["ceviri"]["ru"] + " хлопок"))):
    s, d = kur()
    boz()
    r = str(kos(s, "yaz", d))
    kontrol(f"yaz: yeni metinde {ad} -> yazim yok ({r[:60]})", r != "0" and not s.yazim)
    P.update(aciklama=P_ASIL["aciklama"], ceviri=copy.deepcopy(P_ASIL["ceviri"]))
E.BEYAN_HATA.clear()                            # bilerek denenen beyansiz ceviri: kapinin surec sonu hatasi bu testin sonucu degil
s, d = kur(); p_ = Path(MEDYA, P["gorseller"][3]["dosya"]); asil = p_.read_bytes(); p_.write_bytes(b"x")
kontrol("yaz: gorsel onaylanandan farkli -> DUR", str(kos(s, "yaz", d)).startswith("DUR: gorsel") and not s.yazim)
p_.write_bytes(asil)
Path(d, "out", "YEDEK", "film_7.mp4").write_bytes(b"x")
kontrol("yaz: eski filmin yedegi bozuksa DUR (yedeksiz film silinmez)", "yedek filmi" in str(kos(s, "yaz", d)) and not s.yazim)
Path(d, "out", "YEDEK", "ILAN.json").write_text("{}")
kontrol("yaz: yedek sabitlenen degil -> DUR", str(kos(s, "yaz", d)).startswith("DUR: yedek") and not s.yazim)
for ad, boz, bek in (("alt metin", lambda s: s.R[3].update(alt_text="x"), ["gorsel"]), ("baska gorsel", lambda s: s.R.__setitem__(2, dict(s.R[2], listing_image_id=556)), ["gorsel_kimlik"]),
                     ("kucuk gorsel", lambda s: s.R[0].update(full_width=300), ["gorsel_boy"]), ("film", lambda s: s.film.append(s._film(8)), ["film"]), ("kutu", lambda s: s.soru.pop(), ["soru"]),
                     ("RU aciklama", lambda s: s.cev["ru"].update(description="x"), ["aciklama_ru"]), ("fiyat", lambda s: s.L.update(price=dict(amount=1, divisor=100)), ["alan.price"])):
    s, d = kur(); kos(s, "yaz", d); boz(s)
    kontrol(f"kontrol: {ad} bozulunca yalniz {bek} FAIL", (kos(s, "kontrol", d), json.loads(Path(d, "out", "KONTROL.json").read_text())["kotu"]) == (1, bek))

# --- izin listesi
api = M.Istemci(Token())
api.lid, api.yaz_izni = str(LID), True


def yasak(m_, yol, veri=None):
    try:
        api._izin(m_, yol, veri)
    except SystemExit as e:
        return str(e.code).startswith("YASAK")
    return False


K = f"/shops/1/listings/{LID}"
kontrol("izin: baska ilan, durum degisimi, serbest silme, envanter, dosya, film yasak; gorsel serbest", not yasak("POST", K + "/images") and all([
    yasak("POST", "/shops/1/listings/4570226386/images"), yasak("PATCH", K, {"state": "active"}), yasak("POST", "/shops/1/listings"), yasak("DELETE", f"/listings/{LID}"), yasak("DELETE", K + "/images/5"),
    yasak("DELETE", K + "/files/5"), yasak("PUT", f"/listings/{LID}/inventory", {}), yasak("POST", K + "/videos"), yasak("DELETE", K + "/videos/7"), yasak("PUT", K + "/translations/de", {}),
    yasak("POST", K + "/personalization" + M.SORU_EK, {}), [setattr(api, "yaz_izni", False), yasak("POST", K + "/images")][1], [setattr(api, "yaz_izni", True), setattr(api, "lid", "4570226386"), yasak("POST", "/shops/1/listings/4570226386/images")][2]]))

# --- is akisi: yazan iki mod Serdar onay kapisina bagli (sablon birebir), kapi metni bozulunca FAIL
import u2_env_koruma as EK  # noqa: E402
W = "(inputs.mod == 'yaz' && inputs.confirm == 'DIJITAL_CIFT_CANLI') || (inputs.mod == 'geri' && inputs.confirm == 'DIJITAL_CIFT_GERI')"
YML = (KOK / ".github" / "workflows" / "dijital-cift-ilan.yml").read_text(encoding="utf-8")


def kapili(t):
    kapi = EK.kapi_job_metni(W, "@@").split("@@")[1].split("\n", 1)[1]
    return (kapi in t and EK.KAPI_BAGLANTI.format(kif=EK.kapili_if(W)) in t and "    steps:\n" + EK.onay_sonucu_metni(W) in t and len(re.findall(r"^  [a-z-]+:\n", t.split("\njobs:\n")[1], re.M)) == 2
            and t.index("kilit_bekle.py") < t.index("TEMP/ETSY_TOKEN.json") < t.index("secrets.ETSY_API_KEY"))




def ilan_bagi(t):
    """Secilen ad -> ilan numarasi: ILAN ve HEDEF ayni ifade, her secenek plandaki tek ilana gider, ham girdi baska yerde kullanilmaz."""
    ad = [x.strip() for x in re.search(r"^      ilan: .*options: \[([^\]]*)\]", t, re.M).group(1).split(",")]
    e = re.findall(r"^      (?:ILAN: |HEDEF: gdrive:ASTROLOVE/TEMP/DIJITAL_CIFT/)\$\{\{ (.*?) \}\}", t, re.M)
    if len(e) != 2 or e[0] != e[1] or not e[0].endswith(" || ''") or t.count("inputs.ilan") != 2 * len(ad):
        return False
    es = dict(re.findall(r"inputs\.ilan == '([a-z]+)' && '(\d{10})'", e[0]))
    return e[0] == " || ".join([f"inputs.ilan == '{a}' && '{es.get(a)}'" for a in ad] + ["''"]) and sorted(es.values()) == sorted(M.PLAN["ilanlar"])


kontrol("is akisi: kapi sablonu birebir, kilit tokendan once, secilebilen ilanlar = plan", kapili(YML) and ilan_bagi(YML))
kontrol("is akisi: yanlis ilan bagi yakalanir", not any(ilan_bagi(x) for x in (
    YML.replace("'4633975933'", "'4570226386'"), YML.replace("'4633975933'", "'4570226386'", 1), YML.replace("options: [bogabasak]", "options: [bogabasak, kocboga]"),
    YML.replace("DIJITAL_CIFT/${{ inputs.ilan == 'bogabasak' && '4633975933' || '' }}", "DIJITAL_CIFT/${{ inputs.ilan }}"))))
sys.path.insert(0, str(KOK / "scripts" / "guvenlik"))
import receipt_log_kapi as RK  # noqa: E402
import yaml  # noqa: E402
kontrol("is akisi: receipt log kapisi temiz (secenekte 10-12 haneli sayi yok)", RK.denetle_veri(yaml.safe_load(YML), "dijital-cift-ilan.yml") == [] and
        RK.denetle_veri(yaml.safe_load(YML.replace("options: [bogabasak]", 'options: ["4633975933"]')), "dijital-cift-ilan.yml") != [])
kontrol("is akisi: bozuk kapi yakalanir", not any(kapili(YML.replace(a_, b_, 1)) for a_, b_ in (("    environment: serdar-yayin\n", ""), ("    needs: serdar-onay\n", ""), ('[ "$REF" = "refs/heads/main" ]', "true"),
                                                                                             ("DIJITAL_CIFT_GERI')", "X')"))))

print(f"\n{'FAIL ' + str(HATA) if HATA else 'TUMU PASS'}")
sys.exit(1 if HATA else 0)
