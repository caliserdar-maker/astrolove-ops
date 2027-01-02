#!/usr/bin/env python3
"""alan_toplu testi: ag KAPALI, gercek istemci (etsy_common), sahte Etsy (canli okuma 2 Oca 2027 bicimi). Kullanim: python3 scripts/etsy/test_alan_toplu.py"""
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
import alan_toplu as M  # noqa: E402

E, X, HATA, LOG = M.E, M.X, [], []
E.mask = lambda v: None
E.time.sleep = lambda n: None
E.log = LOG.append
E.kota_esigi = lambda *a, **k: (10, 10)
os.environ.update(ETSY_API_KEY="k", ETSY_SHARED_SECRET="s", ETSY_SHOP_ID="1", TOKEN_FILE="yok")
GERCEK = copy.deepcopy(M.PLAN)
NOT256, PILOT, D36 = "4644625392", GERCEK["takvim"]["deneme"], GERCEK["dijital36"]["deneme"]
NOEL, MAVI, ALTIN, ODA = "46803063659", "200", "52047899002", "145330288592"


def kontrol(ad, kosul):
    print(("PASS " if kosul else "FAIL ") + ad)
    if not kosul:
        HATA.append(ad)


class Yanit:
    def __init__(self, j, kota, kod=200):
        self._j, self.status_code, self.text, self.headers = copy.deepcopy(j), kod, "" if kod < 400 else "hata", {"x-remaining-today": str(kota)}

    def json(self):
        return self._j


class Token:
    access_token, api_key_header = "t", "k:s"

    def __init__(self, *a):
        pass

    def needs_refresh(self, *a):
        return False


E.TokenStore = Token


def png(lid, t):
    return f"{lid}-{t}".encode()


# Sahte plan: gercek planin 4 takvimi + 3 dijitali; gorsel ozetleri testin kucuk dosyalarinin ozetidir
def kucuk(grup, idler):
    G = copy.deepcopy(GERCEK[grup])
    G["ilanlar"] = {i: G["ilanlar"][i] for i in idler}
    for i, v in G["ilanlar"].items():
        if "gorsel" in v:
            v["gorsel"].update({t: hashlib.sha256(png(i, t)).hexdigest() for t in ("eski", "yeni")})
    return G


TAK = [PILOT, NOT256, *[i for i in GERCEK["takvim"]["ilanlar"] if i not in (PILOT, NOT256)][:2]]
DIJ = [D36, *[i for i in GERCEK["dijital36"]["ilanlar"] if i != D36][:2]]
M.PLAN.clear()
M.PLAN.update(takvim=kucuk("takvim", sorted(TAK)), dijital36=kucuk("dijital36", sorted(DIJ)), dijital42=kucuk("dijital42", list(GERCEK["dijital42"]["ilanlar"])[:2]))
BEYAN = E.AI_BEYAN_KISA["en"]


class Sahte:
    """bozuk(self, lid, ne): her yazimdan sonra cagrilir (baska alani bozan Etsy)."""
    def __init__(self, kota=5000):
        self.i, self.p, self.kota, self.yazim, self.no = {}, {}, kota, [], 9900000000
        self.ret, self.kayip, self.kes, self.bayat, self.bozuk, self._eski, self.ayna_ceviri, self.etkisiz = {}, set(), None, 0, None, {}, None, set()
        for lid, v in M.PLAN["takvim"]["ilanlar"].items():
            a, b = [x.capitalize() for x in v["ad"].split("_")]
            adlar = [f"Name under {a} (Left)", f"Name under {a} (Right)"] if a == b else [f"Name under {a}", f"Name under {b}"]
            q = lambda t, z, s: dict(question_text=t.replace("&", "&amp;"), question_type="text_input", required=z, max_allowed_characters=s, instructions="it&#39;s", max_allowed_files=None, add_on_price=None, question_id=1)  # noqa: E731
            S = [dict(question_text="Background Color", question_type="dropdown", required=True, max_allowed_characters=None, instructions=None, max_allowed_files=None, add_on_price=None, question_id=2, options=[dict(option_id=3, label="Deep Black")]),
                 *[q(x, True, 13) for x in adlar], q("City, Special Dates & Note", False, 256 if lid == NOT256 else 500)]
            self._ekle(lid, 12428, f"It's a calendar\n\nGOOD TO KNOW\n{GERCEK['takvim']['ortak']['metin'][0]}\n\n{BEYAN}", ["cal gift"], S, v["gorsel"])
            self.p[lid] = {"1": ([7], ["Anniversary"])}
        for g in ("dijital36", "dijital42"):
            for lid, v in M.PLAN[g]["ilanlar"].items():
                self._ekle(lid, 1027, "Digital", v["etiket"]["eski"] if "etiket" in v else ["a gift", "it's"], [], None)
                self.p[lid] = {ODA: ([2354], ["Bedroom"]), NOEL: ([35], ["Christmas"])}
        self.ilk = copy.deepcopy((self.i, self.p))

    def _ekle(self, lid, kat, metin, etiket, soru, g):
        R = [dict(listing_image_id=int(lid) * 100 + n, rank=n, alt_text=f"Card &amp; {n}") for n in range(1, 16)]
        if g:
            R[g["sira"] - 1].update(listing_image_id=g["no"], alt_text=html.escape(g["alt"]))
        self.i[lid] = dict(listing_id=int(lid), state="active", title="Zodiac &amp; Gift", description=html.escape(metin), tags=[html.escape(t) for t in etiket], materials=[], shop_section_id=5, taxonomy_id=kat, shipping_profile_id=None,
                           return_policy_id=8, who_made="i_did", when_made="made_to_order", is_supply=False, should_auto_renew=True, is_customizable=False, is_personalizable=True, listing_type="download", processing_min=5,
                           processing_max=10, language="en-US", price=dict(amount=1499, divisor=100), production_partners=[], views=1, quantity=998, images=R, videos=[dict(video_id=7, video_state="active")], _soru=soru)

    def ilan(self, lid, toplu):
        x = {k: v for k, v in self.i[lid].items() if k[0] != "_"}
        if toplu:
            x.update(personalization=dict(personalization_questions=self.i[lid]["_soru"]), translations={"en-US": dict(title=x["title"], description=x["description"]), "de": self.ayna_ceviri, "fr": None})
        return copy.deepcopy(x)

    def post(self, url, files=None, data=None, headers=None, timeout=None):
        return self.request("POST", url, data=data, dosya=files["image"][1].read())

    def request(self, method, url, params=None, data=None, json=None, headers=None, timeout=None, dosya=None):
        yol = url.replace(E.API, "").split("?")[0]
        self.kota -= 1
        y = lambda j, kod=200: Yanit(j, self.kota, kod)     # noqa: E731
        if yol == "/listings/batch":
            assert params["includes"] == X.DAHIL
            out = []
            for lid in params["listing_ids"].split(","):
                if self._eski.get(lid, [0])[0] > 0:
                    self._eski[lid][0] -= 1
                    out.append(self._eski[lid][1])
                else:
                    out.append(self.ilan(lid, True))
            return y(dict(results=out))
        m = re.fullmatch(r"(?:/shops/1)?/listings/(\d+)(.*)", yol)
        lid, son = m[1], m[2]
        x, P = self.i[lid], self.p[lid]
        if method == "GET":
            return y({"": lambda: self.ilan(lid, False), "/personalization": lambda: dict(personalization_questions=x["_soru"]),
                      "/properties": lambda: dict(results=[dict(property_id=int(k), value_ids=v, values=[html.escape(n) for n in a], scale_id=None) for k, (v, a) in P.items()])}[son]())
        ne = (lid, method, son)
        self.yazim.append(ne)
        if self.kes == len(self.yazim):
            raise KeyboardInterrupt("kosu kesildi (istek gitmedi)")
        if (method, son) in self.ret:
            return y({}, self.ret[(method, son)])
        self._eski[lid], cevap = [self.bayat, self.ilan(lid, True)], {}
        if (method, son) in self.etkisiz:
            pass
        elif method == "PATCH" and son == "":
            assert data and set(data) <= {"description", "tags"}, data
            x["state"] = "active"                              # taslak kendiliginden yayina cikar
            if "description" in data:
                x["description"] = html.escape(data["description"])
            if "tags" in data:
                x["tags"] = [html.escape(t) for t in data["tags"].split(",")]
        elif method == "POST" and son == "/personalization":
            assert "supports_multiple_personalization_questions=true" in url and all("question_id" not in q for q in json["personalization_questions"])
            x["_soru"] = [{**dict(max_allowed_characters=None, instructions=None), **q, "question_id": 50 + n} for n, q in enumerate(json["personalization_questions"])]
        elif method == "PUT" and son.startswith("/properties/"):
            assert sorted(data) == ["value_ids", "values"] and son.split("/")[2] in (NOEL, MAVI, ALTIN)
            P[son.split("/")[2]] = ([int(data["value_ids"])], [data["values"]])
        elif method == "DELETE" and son.startswith("/properties/"):
            assert son.split("/")[2] in (NOEL, MAVI, ALTIN)
            P.pop(son.split("/")[2], None)
        elif method == "POST" and son == "/images":
            assert data["overwrite"] == "true" and sorted(data) == ["alt_text", "overwrite", "rank"]
            self.no += 1
            x["images"][int(data["rank"]) - 1] = dict(listing_image_id=self.no, rank=int(data["rank"]), alt_text=html.escape(data["alt_text"]), _b=dosya)
            cevap = dict(listing_image_id=self.no)
        else:
            raise AssertionError(ne)
        if self.bozuk:
            self.bozuk(self, *ne)
        if (method, son) in self.kayip:
            raise E.requests.ConnectionError("cevap kayip")
        return y(cevap)


def kos(s, mod="yaz", grup="takvim", confirm=None, durum=None, arada=None, ilan="", medya=("eski", "yeni"), kuru=True, hedef="yeni", bakildi=""):
    """Is akisi gibi: kuru (yedek), sonra yaz. durum: DURUM.json (degisir). -> (cikis, rapor ya da plan)"""
    E.requests.request, E.requests.post = s.request, s.post
    durum = {} if durum is None else durum
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        (t / "DURUM.json").write_text(json.dumps(durum))
        for i in M.PLAN["takvim"]["ilanlar"]:
            for x in medya:
                (t / "m" / i).mkdir(parents=True, exist_ok=True)
                (t / "m" / i / f"{x}.png").write_bytes(png(i, x))
        ortak = ["--grup", grup, "--durum", str(t / "DURUM.json"), "--out", str(t / "o"), "--ilan", ilan]
        try:
            k = 0
            if kuru:
                k = M.main(["--mod", "kuru" if mod in M.CONFIRM else mod, "--hedef", hedef, *ortak])
            if mod in M.CONFIRM and not k:
                if arada:
                    arada(s, t)
                k = M.main(["--mod", mod, "--confirm", M.CONFIRM[mod] if confirm is None else confirm, "--medya", str(t / "m"), "--bakildi", bakildi, *ortak])
        except (SystemExit, FileNotFoundError, KeyboardInterrupt) as e:
            k = f"{type(e).__name__} {e}"
        durum.clear()
        durum.update(json.loads((t / "DURUM.json").read_text()))
        r = t / "o" / ("RAPOR.json" if mod in M.CONFIRM else "PLAN.json")
        return k, json.loads(r.read_text()) if r.is_file() else {}


def ozet(s):
    """Numara ve resim bayti disinda magazanin tamami."""
    I = copy.deepcopy(s.i)
    for x in I.values():
        for g in x["images"]:
            g.pop("listing_image_id")
            g.pop("_b", None)
        for q in x["_soru"]:
            q.pop("question_id")
            q["question_text"], q["instructions"] = html.unescape(q["question_text"]), q.get("instructions") and html.unescape(q["instructions"])
            q["options"] = [o["label"] for o in q.get("options") or []]
            [q.pop(a, None) for a in ("max_allowed_files", "add_on_price")]
        x["tags"] = [html.unescape(t) for t in x["tags"]]
        x["description"] = html.unescape(x["description"])
    return I, {i: {k: [list(v[0]), list(v[1])] for k, v in p.items()} for i, p in s.p.items()}


def resim(s, lid):
    return s.i[lid]["images"][M.PLAN["takvim"]["ilanlar"][lid]["gorsel"]["sira"] - 1].get("_b")


# ---- gercek plan: Serdar'in onayladigi kapsam
T, G36, G42 = GERCEK["takvim"], GERCEK["dijital36"], GERCEK["dijital42"]
kontrol("plan: 78 takvim, 36 + 42 cift dijital; gruplar ayrik, 42 kapali", (len(T["ilanlar"]), len(G36["ilanlar"]), len(G42["ilanlar"])) == (78, 36, 42) and not {*G36["ilanlar"]} & {*G42["ilanlar"]} and (T["acik"], G36["acik"], G42["acik"]) == (True, True, False))
toplu = json.loads((Path(M.__file__).with_name("dijital_cift_toplu.json")).read_text(encoding="utf-8"))
k42 = {c for g in "456" for c in toplu["gruplar"][g]["ciftler"]}
kontrol("plan: kapali 42, cift dijital paketinin 4-6. gruplariyla ayni ciftler; 36 onlarin disinda", {v["ad"] for v in G42["ilanlar"].values()} == k42 and not {v["ad"] for v in G36["ilanlar"].values()} & k42)
kontrol("plan: takvimler metin aracinin takvim ilanlari, ad ayni", {i: v["ad"] for i, v in T["ilanlar"].items()} == {i: v["kod"] for i, v in X.PLAN["ilanlar"].items() if v["aile"] == "takvim"})
kontrol("plan: takvim etiketi yok (22 Ocak'a kadar dokunulmaz), baslik / fiyat hicbir yerde yok", "etiket" not in json.dumps(T) and not re.search('"(title|price|baslik|fiyat)"', json.dumps(GERCEK)))
renk = {MAVI: dict(eski=None, yeni=[2, "Blue"]), ALTIN: dict(eski=None, yeni=[1214, "Gold"])}
kontrol("plan: renkler Blue + Gold; Christmas yalniz dijitalde ve yalniz kalkar", T["ortak"]["ozellik"] == renk and all(g["ortak"]["ozellik"] == {NOEL: dict(eski=[35, "Christmas"], yeni=None), **renk} for g in (G36, G42)))
kontrol("plan: cumle yalniz ekler", T["ortak"]["metin"][1] == T["ortak"]["metin"][0] + "\n• The pages are in English.")
kontrol("plan: kutu siniri yalniz 4644625392", [i for i, v in T["ilanlar"].items() if "kutu" in v] == [NOT256] and T["ilanlar"][NOT256]["kutu"] == dict(ad="City, Special Dates & Note", eski=256, yeni=500))
et = [v["etiket"] for g in (G36, G42) for v in g["ilanlar"].values() if "etiket" in v]
kontrol("plan: etiketler 13'e tamamlanir, eskiler aynen kalir, en cok 20 karakter", len(et) == 11 and all(e["yeni"][:len(e["eski"])] == e["eski"] and len({*e["yeni"]}) == 13 and max(map(len, e["yeni"])) <= 20 for e in et))
gs = [v["gorsel"] for v in T["ilanlar"].values()]
kontrol("plan: 78 ayri gorsel numarasi ve 156 ayri dosya ozeti; alt metin o cifti soyler", len({g["no"] for g in gs}) == 78 and len({g[t] for g in gs for t in ("eski", "yeni")}) == 156
        and all(v["gorsel"]["alt"].startswith("{} and {} 2027".format(*[x.capitalize() for x in v["ad"].split("_")])) for v in T["ilanlar"].values()))

# ---- kuru
s = Sahte()
k, r = kos(s, "kuru")
kontrol("kuru: yazim yok, 4 takvim eski halde, deneme ilani basta", k == 0 and not s.yazim and list(r)[0] == PILOT and all(v == "eski" for x in r.values() for a, v in x.items() if a != "ad"))
n_kuru = 5000 - s.kota
kontrol(f"kuru istek N + 1 ({n_kuru})", n_kuru == 5)

# ---- yaz: takvim
s, d = Sahte(), {}
k, r = kos(s, durum=d)
B, P = copy.deepcopy(s.ilk[0]), copy.deepcopy(s.ilk[1])
bul, ek = (html.escape(x) for x in T["ortak"]["metin"])
for i in TAK:
    B[i]["description"] = B[i]["description"].replace(bul, ek)
    P[i] |= {MAVI: ([2], ["Blue"]), ALTIN: ([1214], ["Gold"])}
B[NOT256]["_soru"][-1]["max_allowed_characters"] = 500
bek = Sahte()
bek.i, bek.p = B, P
kontrol("yaz takvim: 4 PASS, magazanin geri kalani birebir ayni", k == 0 and [x["sonuc"] for x in r.values()] == ["PASS"] * 4 and ozet(s) == ozet(bek))
kontrol("yaz takvim: her ilana kendi yeni resmi ayni siraya; numara kayda gecti", all(resim(s, i) == png(i, "yeni") and d[i] == dict(no=s.i[i]["images"][M.PLAN["takvim"]["ilanlar"][i]["gorsel"]["sira"] - 1]["listing_image_id"], taraf="yeni") for i in TAK))
kontrol("yaz takvim: once deneme ilani; kutu yazimi yalniz 4644625392'de", s.yazim[0][0] == PILOT and [x[0] for x in s.yazim if x[2] == "/personalization"] == [NOT256] and len(s.yazim) == 17)
ilan_istek = (5000 - s.kota - n_kuru - 1) / 4
kontrol(f"yaz takvim istek ilan basina 8 (+ kutulu ilanda 2): {ilan_istek}", ilan_istek == 8.25)
n, k = len(s.yazim), None
k, r = kos(s, durum=d)
kontrol("yeniden yaz: hepsi ZATEN_TAMAM, yazim yok", k == 0 and len(s.yazim) == n and {x["sonuc"] for x in r.values()} == {"ZATEN_TAMAM"})
kontrol("kontrol yeni PASS, eski FAIL", kos(s, "kontrol", durum=d)[0] == 0 and kos(s, "kontrol", durum=d, hedef="eski")[0] == 1 and len(s.yazim) == n)
k, r = kos(s, "geri", durum=d, ilan=PILOT)
kontrol("geri tek ilan: yalniz o ilan", k == 0 and {x[0] for x in s.yazim[n:]} == {PILOT} and resim(s, PILOT) == png(PILOT, "eski") and resim(s, TAK[2]) == png(TAK[2], "yeni"))
k, r = kos(s, "geri", durum=d)
ilk = Sahte()
kontrol("geri hepsi: magaza ilk haline doner, eski resimler yerinde", k == 0 and ozet(s) == ozet(ilk) and all(resim(s, i) == png(i, "eski") for i in TAK) and {d[i]["taraf"] for i in TAK} == {"eski"})
k, r = kos(s, durum=d)
kontrol("geri'den sonra yeniden yaz calisir", k == 0 and ozet(s) == ozet(bek))

# ---- yaz: dijital36
s = Sahte()
k, r = kos(s, grup="dijital36")
kontrol("yaz dijital36: Noel kalkti, renkler geldi, oda durdu, etiket 13, takvimlere dokunulmadi", k == 0 and all(s.p[i] == {ODA: ([2354], ["Bedroom"]), MAVI: ([2], ["Blue"]), ALTIN: ([1214], ["Gold"])} for i in DIJ)
        and [html.unescape(t) for t in s.i[D36]["tags"]] == G36["ilanlar"][D36]["etiket"]["yeni"] and {x[0] for x in s.yazim} == {*DIJ} and [s.i[i] for i in TAK] == [s.ilk[0][i] for i in TAK])
kontrol("yaz dijital36: aciklama gonderilmez, PATCH yalniz etiketi eksik ilana", [x[0] for x in s.yazim if x[1] == "PATCH"] == [i for i in DIJ if "etiket" in G36["ilanlar"][i]])
k, r = kos(s, "geri", grup="dijital36")
kontrol("geri dijital36: ilk hal", k == 0 and ozet(s) == ozet(Sahte()))

# ---- durduran durumlar
def dur_(ad, bekle, hazir=None, yazim=0, **a):
    s = Sahte()
    hazir and hazir(s)
    k, r = kos(s, **a)
    kontrol(ad, k != 0 and re.search(bekle, str(k) + json.dumps(r) + str(LOG[-12:])) is not None and len(s.yazim) == yazim)
    return s, r


def ayar(i, **a):
    return lambda s: s.i[i].update(a)


dur_("42 kapali: yazim yok", "dijital42 kapali", grup="dijital42", kuru=False)
dur_("onay sozu yanlis", "--confirm ALAN_YAZ", confirm="ALAN_GERI")
dur_("yedeksiz yazim yok", "yedek bu kosunun", kuru=False)
dur_("yeni gorsel paketi yok: istek bile yok", "gorseli yok", medya=("eski",))
dur_("gecerli olmayan ilan", "grubunda degil", ilan="4647046047")
dur_("taslak ilan: kuru durdurur", "beklenen yayindaki", ayar(TAK[2], state="draft"))
dur_("baska kategori", "beklenen yayindaki", ayar(TAK[2], taxonomy_id=1027))
dur_("renk alani baska degerde", "ozellik.200\": null|'ozellik.200': None", lambda s: s.p[TAK[3]].update({MAVI: ([1], ["Black"])}))
dur_("gorsel elle degismis (numara taninmiyor)", "gorsel', None|'gorsel': None", lambda s: s.i[TAK[3]]["images"][M.PLAN["takvim"]["ilanlar"][TAK[3]]["gorsel"]["sira"] - 1].update(listing_image_id=5))
dur_("aciklamada aranan satir yok", "'metin': None", lambda s: s.i[TAK[3]].update(description="x " + BEYAN))
dur_("aciklamada satir iki kez", "'metin': None", lambda s: s.i[TAK[3]].update(description=s.i[TAK[3]]["description"] * 2))
dur_("ilanda ceviri var", "ceviri var", lambda s: setattr(s, "ayna_ceviri", dict(title="T", description="D")))
dur_("baska cifin ilani", "beklenen takvim", lambda s: s.i[TAK[3]].update(_soru=copy.deepcopy(s.i[PILOT]["_soru"])))
s, r = dur_("yedekten sonra taslaga dusen ilana hicbir yazim gitmez", "yayinda degil", arada=lambda s, t: s.i[PILOT].update(state="draft"))
kontrol("  taslak taslak kaldi", s.i[PILOT]["state"] == "draft")
dur_("yedekten sonra degisen ilan yazilmaz", "yedekten sonra degismis", arada=lambda s, t: s.i[PILOT].update(title="Baska"))
dur_("yedekten sonra baskasi renk yazmis: ezilmez", "yedekten sonra degismis", arada=lambda s, t: s.p[PILOT].update({MAVI: ([1], ["Black"])}))
dur_("yedekten sonra Holiday degismis: ezilmez", "yedekten sonra degismis", arada=lambda s, t: s.p[D36].update({NOEL: ([48], ["Valentine's Day"])}), grup="dijital36")
dur_("yedekten sonra kutu yonergesi degismis: ezilmez", "yedekten sonra degismis", arada=lambda s, t: s.i[NOT256]["_soru"][-1].update(instructions="yeni"), ilan=NOT256)
dur_("1 saatten eski yedek", "1 saatten eski", arada=lambda s, t: (t / "o/YEDEK.json").write_text(json.dumps({**json.loads((t / "o/YEDEK.json").read_text()), "saat": 1})))


def bozan(alan, v):
    return lambda s: setattr(s, "bozuk", lambda s, lid, m, son: son == "/images" and s.i[lid].update({alan: v}))


for ad, h in (("baslik", bozan("title", "x")), ("fiyat", bozan("price", dict(amount=1, divisor=100))), ("film", bozan("videos", [])), ("etiket", bozan("tags", ["x"])), ("malzeme", bozan("materials", ["x"])),
              ("oda / yildonumu alani", lambda s: setattr(s, "bozuk", lambda s, lid, m, son: s.p[lid].pop("1", None))),
              ("baska gorsel", lambda s: setattr(s, "bozuk", lambda s, lid, m, son: son == "/images" and s.i[lid]["images"][0].update(alt_text="x")))):
    s, r = dur_(f"ilk ilanda {ad} bozulursa kalanlar yazilmaz", "FAIL", h, yazim=4)
    kontrol("  yalniz deneme ilani", {x[0] for x in s.yazim} == {PILOT} and [x["sonuc"] for x in r.values()] == ["FAIL", "YAZILMADI", "YAZILMADI", "YAZILMADI"])
dur_("200 donen ama islenmeyen renk yazimi", "FAIL.*ozellik.200", lambda s: s.etkisiz.add(("PUT", "/properties/200")), yazim=4)
dur_("200 donen ama islenmeyen gorsel", "yeni gorsel gorunmuyor|FAIL", lambda s: s.etkisiz.add(("POST", "/images")), yazim=4)
s, r = dur_("Etsy 400: ilan FAIL, kalanlar yazilmaz", "FAIL", lambda s: s.ret.update({("PUT", "/properties/200"): 400}), yazim=2)

s, d = Sahte(), {}                                       # inceleme bulgusu: bozulan deneme ilani yeni yedekte "normal" gorunup kalanlari actirmasin
bozan("title", "x")(s)
kos(s, durum=d)
s.bozuk, n = None, len(s.yazim)
k = [kos(s, durum=d)[0], kos(s, durum=d, bakildi=TAK[2])[0]]
kontrol("deneme FAIL kayitta kalir: yeniden kosu kalanlari yazmaz", all("ilaninda FAIL ile durdu" in str(x) for x in k) and len(s.yazim) == n and list(d["dur"]) == [PILOT])
kontrol("  geri donus engellenmez, kaydi da silmez", kos(s, "geri", durum=d, ilan=PILOT)[0] == 0 and list(d["dur"]) == [PILOT] and "ile durdu" in str(kos(s, durum=d)[0]))
kontrol("  oteki grup etkilenmez", kos(s, grup="dijital36", durum=d)[0] == 0 and list(d["dur"]) == [PILOT])
kontrol("  bakildi ile surer ve kayit silinir", kos(s, durum=d, bakildi=PILOT)[0] == 0 and not d["dur"])
s, d = Sahte(), {}                                       # yazim gitti, butun geri okumalar koptu
n_oku = M.ozellik_oku
M.ozellik_oku = lambda api, shop, lid: n_oku(api, shop, lid) if not s.yazim else (_ for _ in ()).throw(SystemExit("HATA: 502"))
k, r = kos(s, durum=d)
M.ozellik_oku = n_oku
kontrol("geri okunamazsa BELIRSIZ, kayda gecer", r[PILOT]["sonuc"] == "BELIRSIZ" and d["dur"][PILOT]["sonuc"] == "BELIRSIZ")
s, d = Sahte(), {}
kos(s, durum=d, arada=lambda s, t: s.i[PILOT].update(title="Baska"))
kontrol("DURDU (yazim gitmedi) kayda gecmez", not d.get("dur") and not s.yazim)

# ---- kaybolan cevap, bayat okuma, yarim kosu
for ne in (("POST", "/images"), ("PUT", "/properties/52047899002"), ("PATCH", "")):
    s, d = Sahte(), {}
    s.kayip.add(ne)
    k, r = kos(s, durum=d)
    if ne[1] == "/images":
        kontrol("gorsel cevabi kaybolur: geri okuma PASS, tek yukleme, numara kayitta", k == 0 and len([x for x in s.yazim if x[2] == "/images"]) == 4 and all("suren" not in v for v in d.values()) and not d["dur"] and ozet(s) == ozet(bek))
    else:
        ilk_r = list(r.values())[0]["sonuc"]
        kontrol(f"{ne} cevabi kaybolur: kalan parcalar yazilmadigi icin durur", k == 1 and ilk_r == "FAIL")
        s.kayip.clear()
        n = len(s.yazim)
        k0 = kos(s, durum=d)[0]
        kontrol("  bakilmadan yeniden kosulamaz", "ilaninda FAIL ile durdu" in str(k0) and len(s.yazim) == n)
        k, r = kos(s, durum=d, bakildi=PILOT)
        kontrol("  ayni komut kaldigi yerden bitirir", k == 0 and ozet(s) == ozet(bek))
for b in (1, 2, 5):
    s = Sahte()
    s.bayat = b
    k, r = kos(s, durum={})
    kontrol(f"toplu okuma {b} kez bayat: PASS, fazladan yazim yok", k == 0 and len(s.yazim) == 17)
for n in range(1, 10):
    s, d = Sahte(), {}
    s.kes = n
    k, _ = kos(s, durum=d)
    s.kes = None
    i0 = s.yazim[-1][0]
    k1 = kos(s, durum=d)[0]                                # kesilen ilana once bakilir
    k2, r = kos(s, durum=d, bakildi=i0)
    if "SURUYOR ile durdu" not in str(k1) or "KeyboardInterrupt" not in str(k) or k2 or ozet(s) != ozet(bek) or any(resim(s, i) != png(i, "yeni") for i in TAK):
        kontrol(f"kosu {n}. yazimda kesilir: yeniden kosu bitirir", False)
kontrol("kosu 1-9. yazimda kesilir: yeniden kosu once 'bakildi' ister, sonra kaldigi yerden bitirir", True)
s, d = Sahte(), {}                                       # yukleme islendi, kosu kayittan once oldu
k, _ = kos(s, durum=d)
d[PILOT] = dict(suren="yeni")
k, r = kos(s, durum=d)
kontrol("kayit 'suren' kaldiysa ustune yeniden yazilir, numara kayda gecer", k == 0 and r[PILOT]["sonuc"] == "PASS" and resim(s, PILOT) == png(PILOT, "yeni") and "suren" not in d[PILOT])
s, d = Sahte(), {}
s.ret[("POST", "/images")] = 400
k, r = kos(s, durum=d)
s.ret.clear()
k2, _ = kos(s, "kuru", durum=d)
kontrol("gorsel kesin ret: kayit eski halinde, kuru yine taniyor", k == 1 and "suren" not in d.get(PILOT, {}) and k2 == 0)

# ---- kota
s, d = Sahte(kota=5 + 8 + 40), {}
k, r = kos(s, durum=d)
n_yaz = [x["sonuc"] for x in r.values()].count("PASS")
kontrol(f"kota yetmez: baslanan ilan biter ({n_yaz}), kalan YAZILMADI, taban 10 korunur", k == 1 and n_yaz and "FAIL" not in json.dumps(r) and s.kota >= 10)
s.kota = 5000
kontrol("  ertesi gun kalanlar", kos(s, durum=d)[0] == 0 and ozet(s) == ozet(bek))

# ---- Drive kaydi yazilamazsa yukleme baslamaz
eski_uzak = M.F.Kayit._uzak
M.F.Kayit._uzak = lambda self: False
s = Sahte()
E.requests.request, E.requests.post = s.request, s.post
with tempfile.TemporaryDirectory() as t:
    Path(t, "D.json").write_text("{}")
    k = M.F.Kayit(Path(t, "D.json"), "uzak")
    try:
        M.gorsel_yaz(M.F.Istemci(Token()), "1", PILOT, M.PLAN["takvim"]["ilanlar"][PILOT], {}, k, "yeni", Path(t, "D.json"))
        x = ""
    except SystemExit as e:
        x = str(e)
kontrol("Drive kaydi yazilamazsa gorsel gonderilmez", "kayit Drive'a yazilamadi" in x and not s.yazim)
M.F.Kayit._uzak = eski_uzak

# ---- is akisi
Y = (Path(__file__).resolve().parents[2] / ".github/workflows/alan-toplu.yml").read_text(encoding="utf-8")
W = "(inputs.mod == 'yaz' && inputs.confirm == 'ALAN_YAZ') || (inputs.mod == 'geri' && inputs.confirm == 'ALAN_GERI')"
kontrol("is akisi: kapi, isaret, kilit token'dan once", Y.count(W) >= 3 and "environment: serdar-yayin" in Y and "SERDAR_YAYIN_ONAY=" in Y and Y.index("kilit_bekle.py") < Y.index('ETSY_TOKEN.json" _work'))
o, z = Y[Y.index("- name: Oku + yedek"):Y.index('- name: "Yaz + geri oku')], Y[Y.index('- name: "Yaz + geri oku'):Y.index("- name: Kayit + token geri yaz")]
kontrol("is akisi: yedek Drive'a yazilmadan yazima gecilmez", "set -euo pipefail" in o and re.search(r"(?m)^          rclone copyto _out/YEDEK.json \S+$", o) is not None and "continue-on-error" not in Y and "if: ${{ inputs.mod == 'yaz' || inputs.mod == 'geri' }}" in z)
kontrol("is akisi: bakildi, hedef ve numara denetimi betige ulasir", '--bakildi "$BAKILDI"' in z and '--hedef "$YON"' in o and 'for N in "$ILAN" "$BAKILDI"; do' in Y and "BAKILDI: ${{ inputs.bakildi }}" in Y and "YON: ${{ inputs.hedef }}" in Y)
kontrol("is akisi: gruplar ve ilan girdisi betikle ayni", "options: [takvim, dijital36, dijital42]" in Y and '--ilan "$ILAN"' in o and '--ilan "$ILAN"' in z and '--uzak "$HEDEF/DURUM.json"' in z)

print(f"SONUC: {'FAIL ' + str(HATA) if HATA else 'PASS'}")
sys.exit(1 if HATA else 0)
