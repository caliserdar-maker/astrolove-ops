#!/usr/bin/env python3
"""tek_burc_ilan testi: ag KAPALI, gercek etsy_common istemcisi, sahte requests. Sahte Etsy canli okumadaki gibi davranir: metinler HTML kodlu doner, kutu yaziminda
numaralar degisir, ustune yazilan / silinen gorselin renk bagi duser, okuma bir sure bayat gelebilir.
Kullanim: python3 scripts/etsy/test_tek_burc_ilan.py"""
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
import tek_burc_ilan as M  # noqa: E402

E, P = M.E, M.PLAN
HATA = []
E.mask = lambda v: None
E.time.sleep = lambda n: None
os.environ.update(ETSY_API_KEY="k", ETSY_SHARED_SECRET="s", ETSY_SHOP_ID="1", TOKEN_FILE="yok")
P_ASIL = copy.deepcopy(P)
MEDYA = tempfile.mkdtemp()
NO = {ad: int(v) for ad, v in M.ILANLAR.items()}
for ad_, p_ in P["ilanlar"].items():                        # gercek gorseller depoda yok
    Path(MEDYA, ad_).mkdir()
    for g_ in p_["gorseller"]:
        b_ = (ad_ + g_["dosya"]).encode()
        Path(MEDYA, ad_, g_["dosya"]).write_bytes(b_)
        g_["sha256"] = hashlib.sha256(b_).hexdigest()
RENK = [g["renk"] for g in P["ilanlar"]["poster"]["gorseller"] if g.get("renk")]
FIYAT = dict(zip(P["ilanlar"]["poster"]["boylar"], [37.49, 49.99, 54.99, 62.49, 68.74, 74.99, 81.24, 87.49, 99.99, 124.99, 49.99, 62.49, 81.24]))
ESKI_METIN = "Scorpio's print, 14 sizes.  \n\nPRINT\n⭐ museum-grade\n\nEvery zodiac pair symbol is an original hand-drawn AstroLoveArt design\n"      # canlidaki gibi: kapinin istedigi cumle yok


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


class Ilan:
    """Bir ilanin canli hali."""
    def __init__(self, ad, n_gorsel):
        self.ad, self.no, self.kim, self.satis, self.cev = ad, NO[ad], {}, 1, {}
        fiz = ad == "poster"
        self.L = dict(listing_id=self.no, state="active", title="Scorpio &amp; Poster", description=html.escape(ESKI_METIN), tags=["scorpio gift", "it&#39;s"],
                      materials=["Archival pigment inks"] if fiz else ["Digital PDF", "Printable JPG", "High resolution file"], shop_section_id=5, taxonomy_id=1027, shipping_profile_id=9 if fiz else None,
                      return_policy_id=8, who_made="i_did", when_made="made_to_order", is_supply=False, should_auto_renew=True, is_customizable=False, is_personalizable=True,
                      listing_type="physical" if fiz else "download", processing_min=4, processing_max=7, language="en-US", price=dict(amount=3749, divisor=100),
                      production_partners=[dict(production_partner_id=6)] if fiz else [], views=1)
        if fiz:
            boy = list(FIYAT.items())
            boy.insert(9, ('24×30"', 112.49))
            self.inv = self._inv([([(513, "Size", b), (200, "Primary color", r)], "SKU-" + b[:2], f, 999, r != "Pure White", 4) for b, f in boy for r in RENK])
        else:
            self.inv = self._inv([([], "DIJ", 9.99, 999, True, None)])
        self.R = [self.gorsel(self.no * 100 + i, f"Old card {i}", 1200) for i in range(1, n_gorsel + 1)]
        self.dosya = {x["listing_image_id"]: b"eski%d" % i for i, x in enumerate(self.R, 1)}
        self.bag = [dict(property_id=200, value_id=self.kim[(200, r)], image_id=self.R[n_gorsel - 6 + i]["listing_image_id"]) for i, r in enumerate(RENK)] if fiz else []
        self.soru = [dict(question_id=1, question_text="Name (Optional)", question_type="text_input", required=False, max_allowed_characters=500, instructions="Blank = Scorpio&#39;s name", max_allowed_files=None, options=None),
                     dict(question_id=2, question_text="Optional Birth Date or Short Note", question_type="text_input", required=False, max_allowed_characters=500, instructions="Note", max_allowed_files=None, options=None),
                     dict(question_id=3, question_text="Background Color", question_type="dropdown", required=True, max_allowed_characters=None, instructions=None, max_allowed_files=None,
                          options=[dict(option_id=10 + i, label=r) for i, r in enumerate(RENK)])]
        self.film, self.film_bayt = [self.film_kaydi(7)], {7: b"film"}

    def film_kaydi(self, i, durum="active"):
        return dict(video_id=i, video_url=f"https://v.etsystatic.com/video/{i}.mp4", video_state=durum)

    def gorsel(self, i, alt, en):
        return dict(listing_image_id=i, alt_text=html.escape(alt), full_width=en, full_height=en, url_fullxfull=f"https://i.etsystatic.com/{i}.jpg")

    def _inv(self, s):
        k = lambda p, v: self.kim.setdefault((p, v), 5000 + len(self.kim))      # noqa: E731
        return dict(products=[dict(sku=sku, is_deleted=False, property_values=[dict(property_id=p, property_name=a, scale_id=None, values=[html.escape(v)], value_ids=[k(p, v)]) for p, a, v in oz],
                                   offerings=[dict(price=dict(amount=round(f * 100), divisor=100), quantity=n, is_enabled=c, is_deleted=False, readiness_state_id=h)]) for oz, sku, f, n, c, h in s],
                    price_on_property=[513] if s[0][0] else [], quantity_on_property=[], sku_on_property=[], readiness_state_on_property=[])

    def galeri(self):
        return [dict(x, rank=i + 1) for i, x in enumerate(self.R)]


class Sahte:
    def __init__(self, n_gorsel=13, kota=5000):
        self.i = {str(NO[a]): Ilan(a, n_gorsel) for a in NO}
        self.p, self.d = self.i[str(NO["poster"])], self.i[str(NO["dijital"])]
        self.kota, self.kes, self.kayip, self.yazim, self.sayac, self.bayat, self._eski, self.film_kod = kota, None, None, [], 9000, 0, None, None

    def _yaz(self, m, yol, x):
        self.yazim.append((m, yol))
        self._eski = [self.bayat, x.galeri(), x.no]
        return self.kes == len(self.yazim)

    def _ilan(self, url):
        yol = url.replace(E.API, "").split("?")[0]
        m = re.fullmatch(r"(?:/shops/1)?/listings/(\d+)(.*)", yol)
        return yol, self.i[m[1]], m[2]

    def request(self, method, url, params=None, data=None, json=None, headers=None, timeout=None):
        yol, x, son = self._ilan(url)
        y = lambda j, kod=200: Yanit(j, self.kota, kod)     # noqa: E731
        if method == "GET":
            G = x.galeri()
            if son == "" and self._eski and self._eski[0] > 0 and self._eski[2] == x.no:
                self._eski[0] -= 1
                G = self._eski[1]
            if son.startswith("/translations/"):
                t = x.cev.get(son.rsplit("/", 1)[1])
                return y(t) if t else y({}, 404)
            return y({"": dict(x.L, images=G), "/images": dict(results=G), "/inventory": x.inv, "/variation-images": dict(results=x.bag), "/transactions": dict(count=x.satis, results=[]),
                      "/personalization": dict(personalization_questions=x.soru), "/properties": dict(results=[dict(property_id=3, value_ids=[4], values=["a"])]), "/videos": dict(results=x.film)}[son])
        if self._yaz(method, yol, x):
            return y({}, 400)
        if method == "PUT" and son == "/inventory":
            assert x.ad == "poster" and all(set(v) == {"property_id", "property_name", "values"} and "&" not in v["values"][0] for p in json["products"] for v in p["property_values"])
            assert json["price_on_property"] == [513] and json["sku_on_property"] == [] and json["quantity_on_property"] == [] and "readiness_state_on_property" not in json
            x.inv = x._inv([([(v["property_id"], v["property_name"], v["values"][0]) for v in p["property_values"]], p["sku"], p["offerings"][0]["price"], p["offerings"][0]["quantity"],
                             p["offerings"][0]["is_enabled"], p["offerings"][0]["readiness_state_id"]) for p in json["products"]])
        elif method == "DELETE" and re.fullmatch(r"/images/\d+", son):
            i = int(son.rsplit("/", 1)[1])
            assert i in [g["listing_image_id"] for g in x.R] and len(x.R) > 1
            x.R = [g for g in x.R if g["listing_image_id"] != i]
            x.bag = [b for b in x.bag if b["image_id"] != i]
        elif method == "DELETE" and re.fullmatch(r"/videos/\d+", son):
            assert int(son.rsplit("/", 1)[1]) in [f["video_id"] for f in x.film]
            x.film = [f for f in x.film if f["video_id"] != int(son.rsplit("/", 1)[1])]
        elif method == "POST" and son == "/variation-images":
            assert x.ad == "poster" and all(set(b) == {"property_id", "value_id", "image_id"} and b["image_id"] in {g["listing_image_id"] for g in x.R} for b in json["variation_images"])
            x.bag = json["variation_images"]
        elif method == "POST" and son == "/personalization":
            assert url.endswith("?supports_multiple_personalization_questions=true") and set(json) == {"personalization_questions"}
            q = json["personalization_questions"]
            assert len(q) <= 5 and all(len(a["question_text"]) <= 45 and len(a.get("instructions") or "") <= 120 and ("instructions" not in a or a["question_type"] != "dropdown") for a in q)
            assert not any("question_id" in a or None in a.values() for a in q) and all(set(o) == {"label"} for a in q for o in a.get("options") or [])
            self.sayac += 10
            x.soru = [{"max_allowed_files": None, "instructions": None, "max_allowed_characters": None, "options": None, **copy.deepcopy(a), "question_id": self.sayac + i} for i, a in enumerate(q)]
            for a in x.soru:
                a["instructions"] = html.escape(a["instructions"]) if a["instructions"] else None
        elif method == "PATCH" and son == "":
            assert set(data) <= {"description", "materials"} and x.L["state"] == "active"
            if "description" in data:
                x.L["description"] = html.escape(data["description"])
            if "materials" in data:
                x.L["materials"] = [v for v in data["materials"].split(",") if v]
        else:
            raise AssertionError((method, yol))
        return y(dict(x.L), 502 if self.kayip == len(self.yazim) else 200) if method != "DELETE" else y({}, 204)

    def post(self, url, files=None, data=None, headers=None, timeout=None):
        yol, x, son = self._ilan(url)
        if self._yaz("POST", yol, x):
            return Yanit({}, self.kota, 500)
        self.sayac += 1
        kayip = self.kayip == len(self.yazim)
        if son == "/videos":
            if self.film_kod:
                return Yanit({}, self.kota, self.film_kod)
            x.film_bayt[self.sayac] = files["video"][1].read()
            x.film.append(x.film_kaydi(self.sayac))
            return Yanit({}, self.kota, 502) if kayip else Yanit(dict(video_id=self.sayac), self.kota, 201)
        assert son == "/images", url
        i, g = int(data["rank"]) - 1, x.gorsel(self.sayac, data["alt_text"], 2000)
        x.dosya[self.sayac] = files["image"][1].read()
        if data.get("overwrite") == "true":
            x.bag = [b for b in x.bag if b["image_id"] != x.R[i]["listing_image_id"]]
            x.R[i] = g
        else:
            assert i == len(x.R) < 20, "araya ekleme ya da 20'den cok gorsel"
            x.R.append(g)
        return Yanit({}, self.kota, 502) if kayip else Yanit(dict(listing_image_id=self.sayac), self.kota, 201)

    def get(self, url, timeout=None):
        m = re.fullmatch(r"https://[iv]\.etsystatic\.com/(video/)?(\d+)\.(jpg|mp4)", url)
        return Yanit({}, 0, 200, next((x.film_bayt if m[1] else x.dosya)[int(m[2])] for x in self.i.values() if int(m[2]) in (x.film_bayt if m[1] else x.dosya)))


UZAK, DRIVE = "gdrive:sahte/DURUM.json", dict(kapali=False, icerik=None)


def _rclone(k, **_):
    assert k[:2] == ["rclone", "copyto"] and k[3] == UZAK
    if not DRIVE["kapali"]:
        DRIVE["icerik"] = json.loads(Path(k[2]).read_text())
    return type("R", (), dict(returncode=int(DRIVE["kapali"])))


M.durum_kaydet.__globals__["subprocess"].run = _rclone


def kos(s, mod, d, ilan="ikisi", confirm=None, hedef="yeni"):
    E.requests.request, E.requests.post, M.requests.get, E.TokenStore = s.request, s.post, s.get, Token
    try:
        return M.main(["--mod", mod, "--ilan", ilan, "--hedef", hedef, "--out", str(Path(d, "out")), "--durum", str(Path(d, "DURUM.json")), "--medya", MEDYA, "--durum-uzak", UZAK, "--yedek", str(Path(d, "out", "YEDEK")),
                       "--confirm", M.ONAY.get(mod, "") if confirm is None else confirm])
    except SystemExit as e:
        return str(e.code)


def kur(boz=None, **k):
    """Sahte ilanlar + alinip plana sabitlenmis yedek."""
    s, d = Sahte(**k), tempfile.mkdtemp()
    if boz:
        boz(s)
    r = kos(s, "yedek", d)
    assert r == 0 and not s.yazim, r
    for ad in NO:
        P["ilanlar"][ad]["yedek_sha256"] = json.loads(Path(d, "out", f"OZET_{ad}.json").read_text())["ilan_sha256"]
    return s, d


def hal(x):
    """Musterinin gordugu her sey (numaralar haric)."""
    alt = {g["listing_image_id"]: html.unescape(g["alt_text"]) for g in x.R}
    return dict(metin=html.unescape(x.L["description"]), malzeme=x.L["materials"], baslik=x.L["title"], etiket=x.L["tags"], galeri=[(alt[g["listing_image_id"]], x.dosya[g["listing_image_id"]]) for g in x.R],
                secenek=[(M.anahtar(v), v["fiyat"], v["adet"], v["acik"], v["sku"]) for v in M.secenekler(x.inv)], bag={b["value_id"]: alt[b["image_id"]] for b in x.bag},
                soru=[(q["question_text"], q["required"], q["max_allowed_characters"], html.unescape(q["instructions"] or ""), [o["label"] for o in q["options"] or []]) for q in x.soru],
                film=[x.film_bayt[f["video_id"]] for f in x.film])


def yeni_mi(x):
    p, h, e = P["ilanlar"][x.ad], hal(x), hal(Ilan(x.ad, 13))
    ok = (h["metin"] == p["aciklama"] and h["malzeme"] == p["malzeme"] and h["film"] == [] and (h["baslik"], h["etiket"]) == (e["baslik"], e["etiket"])
          and h["galeri"] == [(g["alt"], (x.ad + g["dosya"]).encode()) for g in p["gorseller"]]
          and [q[2] for q in h["soru"]] == [11, 35, None] and [q[:2] + q[4:] for q in h["soru"]] == [q[:2] + q[4:] for q in e["soru"]]
          and [q[3] for q in h["soru"]] == [p["kutular"]["Name (Optional)"]["yonerge"], p["kutular"]["Optional Birth Date or Short Note"]["yonerge"], ""]
          and [v[:2] + v[3:] for v in h["secenek"]] == [v[:2] + v[3:] for v in e["secenek"] if v[0][:1] != ('24×30"',)])
    return ok and h["bag"] == ({x.kim[(200, g["renk"])]: g["alt"] for g in p["gorseller"] if g.get("renk")} if x.ad == "poster" else {})


# --- plan
A = P_ASIL["ilanlar"]
kontrol("plan: yalniz iki Akrep ilani; ilan basina 14 gorsel, ayri alt metin (<= 250)", {k: v["ilan"] for k, v in A.items()} == {"poster": "4644917222", "dijital": "4644713098"} == M.ILANLAR
        and all(len(v["gorseller"]) == 14 == len({g["alt"] for g in v["gorseller"]}) == len({g["sha256"] for g in v["gorseller"]}) and max(len(g["alt"]) for g in v["gorseller"]) <= 250 for v in A.values()))
kontrol("plan: 6 renk kendi dosyasinda", all([g["renk"].upper().replace(" ", "_") in g["dosya"] for g in v["gorseller"][8:]] == [True] * 6 for v in A.values()))
kontrol("plan: yasak ifade, uzun tire, 24x30, 14 sizes yok; kutu sinirlari 11 / 35", all(
    not E.metin_yasak_kapisi("PATCH", f"/shops/1/listings/{v['ilan']}", data={"description": v["aciklama"], "alt_text": json.dumps(v["gorseller"])}, mod="ENGEL")
    and not re.search(r"[–—]|24\s*x\s*30|\b14 sizes|premium|museum|archival", json.dumps({k: x for k, x in v.items() if k != "kaldir_boy"}, ensure_ascii=False), re.I)
    and [k and k["sinir"] for k in v["kutular"].values()] == [11, 35, None] and all(0 < len(k["yonerge"]) <= 120 for k in v["kutular"].values() if k) for v in A.values()))
kontrol("plan: her ilan obur ilana link verir, kendine vermez", all(A[b]["ilan"] in A[a]["aciklama"] and A[a]["ilan"] not in A[a]["aciklama"] for a, b in (("poster", "dijital"), ("dijital", "poster"))))

# --- yedek, kuru
s, d = kur()
YP = json.loads(Path(d, "out", "YEDEK", "poster", "ILAN.json").read_text())
kontrol("yedek: 13 gorsel + film dosyasi, 84 secenek, yazim yok", len(YP["gorsel"]) == 13 and len(YP["secenek"]) == 84 and Path(d, "out", "YEDEK", "poster", YP["film"][0]["dosya"]).read_bytes() == b"film" and not s.yazim)
kontrol("kuru: PASS, yazim yok, degisecekler dogru", kos(s, "kuru", d) == 0 and not s.yazim
        and json.loads(Path(d, "out", "KURU_poster.json").read_text())["degisecek"] == ["aciklama", "malzeme", "kutu", "secenek", "gorsel", "gorsel_kimlik", "gorsel_boy", "renk_bagi", "film"]
        and json.loads(Path(d, "out", "KURU_dijital.json").read_text())["degisecek"] == ["aciklama", "kutu", "gorsel", "gorsel_kimlik", "gorsel_boy", "renk_bagi", "film"])
s2 = Sahte(); s2.p.soru[0]["question_text"] = "Name Under Aries"
kontrol("yedek: baska kutulu ilan -> DUR", "beklenen degil" in str(kos(s2, "yedek", tempfile.mkdtemp())))

# --- yaz / geri
ESKI = {ad: hal(x) for ad, x in (("poster", s.p), ("dijital", s.d))}
for c in ("x", "AKREP_GERI", "BOGA_BASAK_CANLI"):
    kontrol(f"yaz: confirm {c} -> DUR", str(kos(s, "yaz", d, confirm=c)).startswith("DUR: --confirm") and not s.yazim)
kontrol("yaz: PASS, iki ilan da hedefte", kos(s, "yaz", d) == 0 and yeni_mi(s.p) and yeni_mi(s.d))
sira = [(m, y.split(str(NO["poster"]))[-1] if str(NO["poster"]) in y else "D" + y.split(str(NO["dijital"]))[-1]) for m, y in s.yazim]
kontrol("yaz: adim sirasi (once poster; film en son)", sira == [("POST", "/personalization"), ("PUT", "/inventory"), ("PATCH", "")] + [("POST", "/images")] * 14 + [("POST", "/variation-images"), ("DELETE", "/videos/7")]
        + [("POST", "D/personalization"), ("PATCH", "D")] + [("POST", "D/images")] * 14 + [("DELETE", "D/videos/7")])
n = len(s.yazim)
kontrol("kontrol: yeni PASS, eski FAIL, yazim yok", [kos(s, "kontrol", d), kos(s, "kontrol", d, hedef="eski"), len(s.yazim)] == [0, 1, n])
kontrol("yaz: ikinci kosu yalniz renk bagini yeniler", kos(s, "yaz", d) == 0 and len(s.yazim) == n + 1 and yeni_mi(s.p))
kontrol("geri: PASS, her sey yedekteki gibi (film dahil)", kos(s, "geri", d) == 0 and hal(s.p) == ESKI["poster"] and hal(s.d) == ESKI["dijital"])
n = len(s.yazim)
kontrol("geri: ikinci kosu filmi yeniden yuklemez", kos(s, "geri", d) == 0 and not any(y[1].endswith("/videos") for y in s.yazim[n:]) and hal(s.p) == ESKI["poster"])
kontrol("geri sonrasi yeniden yaz: PASS", kos(s, "yaz", d) == 0 and yeni_mi(s.p) and yeni_mi(s.d))
s, d = kur()
kontrol("yaz: yalniz poster; dijitale dokunulmaz", kos(s, "yaz", d, ilan="poster") == 0 and yeni_mi(s.p) and hal(s.d) == ESKI["dijital"] and not any(str(NO["dijital"]) in y[1] for y in s.yazim))
kontrol("geri: yalniz poster", kos(s, "geri", d, ilan="poster") == 0 and hal(s.p) == ESKI["poster"])
for ng in (9, 14, 17, 20):
    s, d = kur(n_gorsel=ng); e = hal(s.p)
    kontrol(f"yaz: {ng} eski gorselle PASS, sonra geri PASS", kos(s, "yaz", d) == 0 and yeni_mi(s.p) and yeni_mi(s.d) and kos(s, "geri", d) == 0 and hal(s.p) == e)
for mod in ("yaz", "geri"):
    for ne in ("kes", "kayip"):                # her yazim adiminda kesinti: sonraki kosu tamamlar
        kotu = []
        for i in range(1, 45):
            s, d = kur(n_gorsel=16)
            e = {a: hal(x) for a, x in (("poster", s.p), ("dijital", s.d))}
            if mod == "geri":
                assert kos(s, "yaz", d) == 0
            t0 = len(s.yazim)
            setattr(s, ne, t0 + i)
            a = kos(s, mod, d)
            if t0 + i > len(s.yazim):
                break
            if ne == "kes" and mod == "geri" and s.yazim[t0 + i - 1][1].endswith("/videos"):      # film yuklemesine 500: film gitti mi bilinmez -> yeniden yuklenmez, gerisi geri konmustur
                x = s.p if str(NO["poster"]) in s.yazim[-1][1] else s.d
                n = len(s.yazim)
                if "elle bakilmali" not in str(kos(s, mod, d, ilan=x.ad)) or any(y[1].endswith("/videos") for y in s.yazim[n:]) or dict(hal(x), film=0) != dict(e[x.ad], film=0):
                    kotu.append((i, "film", a))
                continue
            film_kayip = ne == "kayip" and s.yazim[t0 + i - 1][1].endswith("/videos")
            b = kos(s, mod, d)
            tamam = (yeni_mi(s.p) and yeni_mi(s.d)) if mod == "yaz" else (hal(s.p) == e["poster"] and hal(s.d) == e["dijital"])
            if b != 0 or not tamam or (film_kayip and a == 0):
                kotu.append((i, s.yazim[t0 + i - 1], a, b))
        kontrol(f"{mod}: {ne}: {i - 1} kesinti noktasinin hepsi ikinci kosuda toparlanir", not kotu and i > 35 or print(kotu[:3]))
s, d = kur(); s.bayat = 3
kontrol("yaz: bayat okumada beklenir, PASS", kos(s, "yaz", d) == 0 and yeni_mi(s.p) and yeni_mi(s.d))
s, d = kur(); s.kes = 5
kontrol("yaz: poster yarida kalirsa dijitale gecilmez, YARIM yazilir", kos(s, "yaz", d) != 0 and hal(s.d) == ESKI["dijital"] and not any(str(NO["dijital"]) in y[1] for y in s.yazim) and Path(d, "out", "YARIM_poster.json").is_file())
s, d = kur(); kos(s, "yaz", d); s.film_kod = 400
a = str(kos(s, "geri", d, ilan="poster")); f0 = hal(s.p); s.film_kod = None
kontrol("geri: Etsy filmi reddederse gerisi geri konmustur; sonraki kosu tamamlar", "/videos -> 400" in a and {k: v for k, v in f0.items() if k != "film"} == {k: v for k, v in ESKI["poster"].items() if k != "film"}
        and kos(s, "geri", d, ilan="poster") == 0 and hal(s.p) == ESKI["poster"])

# --- adet (satis)
s, d = kur(); kos(s, "yaz", d, ilan="poster")
s.p.inv["products"][0]["offerings"][0].update(quantity=998); s.p.satis = 2
kontrol("satis: yazimdan sonra satilan adet geri donuste korunur, geri PASS", kos(s, "geri", d, ilan="poster") == 0 and [v[2] for v in hal(s.p)["secenek"]] == [998] + [999] * 83)


def durur(ad, boz, soz, mod="yaz", once=None, ilan="poster"):
    s, d = kur(boz=once)
    boz(s)
    r = str(kos(s, mod, d, ilan=ilan))
    kontrol(f"{mod}: {ad} -> DUR, yazim yok", r.startswith("DUR") and soz in r and not s.yazim or print(r))


durur("yedekten sonra satis", lambda s: setattr(s.p, "satis", 2), "satis var")
durur("baslik degismis", lambda s: s.p.L.update(title="x"), "yedekten farkli")
durur("etiket degismis", lambda s: s.p.L.update(tags=["x"]), "yedekten farkli")
durur("ilan pasif", lambda s: s.p.L.update(state="inactive"), "yayinda degil")
durur("taslak", lambda s: s.p.L.update(state="draft"), "yayinda degil")
durur("fiyat degismis", lambda s: s.p.inv["products"][0]["offerings"][0]["price"].update(amount=1), "fiyat")
durur("secenek kapatilmis", lambda s: s.p.inv["products"][0]["offerings"][0].update(is_enabled=False), "secenek")
durur("aciklama degismis", lambda s: s.p.L.update(description="x"), "aciklama")
durur("malzeme degismis", lambda s: s.p.L.update(materials=["x"]), "malzeme")
durur("kutu yonergesi degismis", lambda s: s.p.soru[1].update(instructions="x"), "kutular")
durur("kutu adi degismis", lambda s: s.p.soru[1].update(question_text="x"), "beklenen degil")
durur("ceviri eklenmis", lambda s: s.p.cev.update(de=dict(title="a", description="b")), "yedekten farkli")
durur("yedekte ceviri var", lambda s: None, "ceviri var", once=lambda s: s.p.cev.update(de=dict(title="a", description="b")))
durur("yabanci film", lambda s: s.p.film.append(s.p.film_kaydi(8)), "taninmiyor")
durur("gorsel elle degismis", lambda s: s.p.R.__setitem__(4, s.p.gorsel(555, "elle", 2000)), "elle bakilmali")
durur("kota az", lambda s: setattr(s, "kota", 100), "kalan kota")
durur("dijital: baslik degismis", lambda s: s.d.L.update(title="x"), "yedekten farkli", ilan="dijital")
durur("geri: baslik degismis", lambda s: s.p.L.update(title="x"), "yedekten farkli", mod="geri")
durur("kuru: baslik degismis", lambda s: s.p.L.update(title="x"), "yedekten farkli", mod="kuru")
s, d = kur(); s.d.L.update(title="x")
kontrol("ikisi: dijital kapida durursa poster tamamdir, dijitale yazilmaz", "yedekten farkli" in str(kos(s, "yaz", d)) and yeni_mi(s.p) and not any(str(NO["dijital"]) in y[1] for y in s.yazim))


def plan_boz(ad, boz, soz):
    s, d = kur(); asil = copy.deepcopy(P["ilanlar"])
    boz(P["ilanlar"], d)
    r = str(kos(s, "yaz", d))
    P["ilanlar"].clear(); P["ilanlar"].update(asil)
    kontrol(f"plan / dosya: {ad} -> DUR, yazim yok", r.startswith("DUR") and soz in r and not s.yazim or print(r))


plan_boz("baska ilan numarasi", lambda p, d: p["poster"].update(ilan="4633975933"), "plandaki ilan")
plan_boz("yasak ifade", lambda p, d: p["poster"].update(aciklama=p["poster"]["aciklama"] + " museum quality"), "yasak kapisi")
plan_boz("uzun tire", lambda p, d: p["poster"].update(aciklama=p["poster"]["aciklama"] + " a — b"), "yasak kapisi")
plan_boz("ozgun cizim notu yok", lambda p, d: p["poster"].update(aciklama="Scorpio"), "cizim notu")
plan_boz("eksik boy", lambda p, d: p["poster"].update(boylar=p["poster"]["boylar"][1:]), "secenekler beklenen degil")
plan_boz("yedek sha farkli", lambda p, d: p["dijital"].update(yedek_sha256="0" * 64), "yedek yok")
plan_boz("yeni gorsel onaylanandan farkli", lambda p, d: p["dijital"]["gorseller"][3].update(sha256="0" * 64), "gorsel yok ya da farkli")
plan_boz("yedek gorseli bozuk", lambda p, d: next(Path(d, "out", "YEDEK", "poster").glob("03_*")).write_bytes(b"x"), "yedek gorseli")
plan_boz("yedek filmi yok", lambda p, d: next(Path(d, "out", "YEDEK", "poster").glob("film_*")).unlink(), "yedek filmi")

# --- geri okuma: tek alan bozulunca yalniz o alan FAIL
for ad, boz, bek in (("secenek", lambda x: x.inv["products"].pop(), ["secenek"]), ("alt metin", lambda x: x.R[3].update(alt_text="x"), ["gorsel"]), ("renk bagi", lambda x: x.bag.pop(), ["renk_bagi"]),
                     ("ayni alt metinli baska gorsel", lambda x: x.R.__setitem__(2, dict(x.R[2], listing_image_id=556)), ["gorsel_kimlik"]), ("kucuk gorsel", lambda x: x.R[0].update(full_width=300), ["gorsel_boy"]),
                     ("film", lambda x: x.film.append(x.film_kaydi(7)), ["film"]), ("kutu", lambda x: x.soru[0].update(max_allowed_characters=500), ["kutu"]), ("aciklama", lambda x: x.L.update(description="x"), ["aciklama"]),
                     ("malzeme", lambda x: x.L.update(materials=["x"]), ["malzeme"]), ("baslik", lambda x: x.L.update(title="x"), ["alan.title"]), ("ceviri", lambda x: x.cev.update(de=dict(title="a")), ["ceviri"])):
    s, d = kur(); kos(s, "yaz", d); boz(s.p)
    r = kos(s, "kontrol", d), json.loads(Path(d, "out", "KONTROL_poster.json").read_text())["kotu"], json.loads(Path(d, "out", "KONTROL_dijital.json").read_text())["kotu"]
    kontrol(f"kontrol: {ad} bozulunca yalniz {bek} FAIL", r == (1, bek, []) or print(r))

# --- durum her adimda Drive'da: makine 4. gorselden sonra olur, yerel DURUM kaybolur, sonraki kosu Drive'dakiyle tamamlar
for kes in range(3, 20):
    s, d = kur()
    s.kes, DRIVE["icerik"] = kes, {}
    kos(s, "yaz", d)
    Path(d, "DURUM.json").write_text(json.dumps(DRIVE["icerik"]))
    s.kes = None
    if kos(s, "yaz", d) != 0:
        break
kontrol("durum: makine olunce Drive'daki kayitla tamamlanir", kes == 19)
s, d = kur()
DRIVE["kapali"] = True
r = str(kos(s, "yaz", d))
DRIVE["kapali"] = False
kontrol("durum: Drive'a kaydedilemezse gorsel yazilmaz", "durum Drive'a kaydedilemedi" in r and not any(y.endswith("/images") for _, y in s.yazim) or print(r, s.yazim))

# --- yaz cevapsiz kalir, geri de yarida kesilir: iki kayip yukleme ust uste gelse de geri ve yaz tamamlanir
kotu = []
for a_ in range(4, 12):
    for b_ in range(1, 12):
        for son in ("geri", "yaz"):
            s, d = kur()
            s.kayip = a_
            kos(s, "yaz", d, ilan="poster")
            s.kayip = len(s.yazim) + b_
            kos(s, "geri", d, ilan="poster")
            s.kayip = None
            if kos(s, son, d, ilan="poster") != 0 or kos(s, "kontrol", d, ilan="poster", hedef={"geri": "eski", "yaz": "yeni"}[son]) != 0:
                kotu.append((a_, b_, son))
kontrol("iki yonde kayip cevap ust uste -> toparlanir", not kotu or print(kotu[:9], len(kotu)))

# --- film kaydi Drive'a yazilamazsa film gonderilmez, sonraki geri donus kilitlenmez
s, d = kur()
kos(s, "yaz", d, ilan="poster")
asil_kayit, n_ = M.durum_kaydet, len(s.yazim)


def _filmde_dus(durum, yol, uzak, sart=False):
    if sart and any(v.get("film_suren") for v in durum.values()):
        M.kaydet(yol, durum)
        M.dur("durum Drive'a kaydedilemedi; bu adim yazilmadi")
    return asil_kayit(durum, yol, uzak, sart)


M.durum_kaydet = _filmde_dus
r = str(kos(s, "geri", d, ilan="poster"))
M.durum_kaydet = asil_kayit
kontrol("film: kayit dusunce film gitmez, sonraki geri tamamlanir", "kaydedilemedi" in r and not any(y.endswith("/videos") and m == "POST" for m, y in s.yazim)
        and kos(s, "geri", d, ilan="poster") == 0 or print(r, s.yazim[n_:]))

# --- yazim aninda taslak: kapilardan sonra taslaga donen ilana metin yazilmaz (updateListing yayina alirdi)
s, d = kur()
asil_kapi = M.kapilar
M.kapilar = lambda *a, **k: (asil_kapi(*a, **k), s.p.L.update(state="draft"))
r = str(kos(s, "yaz", d))
M.kapilar = asil_kapi
kontrol("yazim aninda taslak -> metin yazilmaz", "yayinda degil" in r and not any(m == "PATCH" for m, _ in s.yazim) or print(r, s.yazim))

# --- izin listesi
api = M.Istemci(Token())
api.yaz_izni, api.lid = True, M.ILANLAR["poster"]
K = f"/shops/1/listings/{api.lid}"


def yasak(m_, yol, veri=None):
    try:
        api._izin(m_, yol, veri)
    except SystemExit as e:
        return str(e.code).startswith("YASAK")
    return False


kontrol("izin: baska ilan, durum degisimi, serbest metin / envanter / kutu / silme / film yasak", all([
    yasak("POST", "/shops/1/listings/4570226386/images"), yasak("POST", f"/shops/1/listings/{M.ILANLAR['dijital']}/images"), yasak("PATCH", K, {"state": "active"}), yasak("POST", "/shops/1/listings"),
    yasak("DELETE", f"/listings/{api.lid}"), yasak("DELETE", K + "/images/5"), yasak("DELETE", K + "/videos/7"), yasak("POST", K + "/videos"), yasak("PUT", f"/listings/{api.lid}/inventory", {}),
    yasak("POST", K + "/personalization?supports_multiple_personalization_questions=true", {}), yasak("PUT", K + "/translations/de", {}), yasak("PUT", K + "/properties/3", {})]))
api.izinli_govde = ("PATCH", K, {"description": "a"})
kontrol("izin: verilen govde gecer, farkli govde gecmez", not yasak("PATCH", K, {"description": "a"}) and yasak("PATCH", K, {"description": "a", "state": "inactive"}))
api.izinli_govde = ("PUT", K + "/translations/de", {})
kontrol("izin: govde verilse de izinsiz uc gecmez", yasak("PUT", K + "/translations/de", {}))
api.lid = "4570226386"
kontrol("izin: islenen ilan bu ikisinden biri degilse yasak", yasak("POST", "/shops/1/listings/4570226386/images"))
api.lid, api.yaz_izni = M.ILANLAR["poster"], False
kontrol("izin: kapaliyken gorsel de yasak", yasak("POST", K + "/images"))

# --- is akisi: yazan iki mod Serdar onay kapisina bagli (sablon birebir), kapi metni bozulunca FAIL
import u2_env_koruma as EK  # noqa: E402
W = "(inputs.mod == 'yaz' && inputs.confirm == 'AKREP_CANLI') || (inputs.mod == 'geri' && inputs.confirm == 'AKREP_GERI')"
YML = (Path(__file__).resolve().parents[2] / ".github" / "workflows" / "tek-burc-ilan.yml").read_text(encoding="utf-8")


def kapili(t):
    kapi = EK.kapi_job_metni(W, "@@").split("@@")[1].split("\n", 1)[1]
    return (kapi in t and EK.KAPI_BAGLANTI.format(kif=EK.kapili_if(W)) in t and "    steps:\n" + EK.onay_sonucu_metni(W) in t and len(re.findall(r"^  [a-z-]+:\n", t.split("\njobs:\n")[1], re.M)) == 2
            and t.index("kilit_bekle.py") < t.index("TEMP/ETSY_TOKEN.json") < t.index("secrets.ETSY_API_KEY"))


RENKLI = re.compile(r"(09|1[0-4])_")
esit = {a: [(g["dosya"], g["sha256"]) for g in json.loads(Path(M.__file__).with_name("tek_burc_ilan.json").read_text(encoding="utf-8"))["ilanlar"][a]["gorseller"] if RENKLI.match(g["dosya"])] for a in NO}
kontrol("is akisi: 09-14 posterden kopyalanir, planda ayni dosyalar", "cp _medya/poster/09_* _medya/poster/1[0-4]_* _medya/dijital/" in YML and len(esit["poster"]) == 6 and esit["poster"] == esit["dijital"])
kontrol("is akisi: kapi sablonu birebir, kilit tokendan once", kapili(YML))
kontrol("is akisi: bozuk kapi yakalanir", not any(kapili(YML.replace(a_, b_, 1)) for a_, b_ in (("    environment: serdar-yayin\n", ""), ("    needs: serdar-onay\n", ""), ('[ "$REF" = "refs/heads/main" ]', "true"),
                                                                                             ("AKREP_GERI')", "X')"))))

print(f"\n{'FAIL ' + str(HATA) if HATA else 'TUMU PASS'}")
sys.exit(1 if HATA else 0)
