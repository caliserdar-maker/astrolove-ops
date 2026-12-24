#!/usr/bin/env python3
"""ana_ilan_ac testi: ag KAPALI, gercek etsy_common istemcisi, sahte requests. Sahte Etsy: form listesinde son deger kalir, metinler HTML kodlu doner,
secenek degerine kimlik verir, taslaga updateListing yayina alir. Kullanim: python3 scripts/etsy/test_ana_ilan_ac.py"""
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
import ana_ilan_ac as M  # noqa: E402

E, P = M.E, M.PLAN
HATA = []
E.mask = lambda v: None
E.time.sleep = lambda n: None
M.BEKLE_SN = 0
os.environ.update(ETSY_API_KEY="k", ETSY_SHARED_SECRET="s", ETSY_SHOP_ID="1", TOKEN_FILE="yok")
REF, YENI = int(P["referans"]), 777
MEDYA = tempfile.mkdtemp()
P.pop("film", None)                            # filmli senaryolar kendi filmini kurar (gercek film depoda yok)
P_ASIL = copy.deepcopy(P)
for g in P["gorseller"]:                        # gercek gorseller depoda yok: test dosyasi ve onun ozeti
    Path(MEDYA, g["dosya"]).write_bytes(g["dosya"].encode())
    g["sha256"] = hashlib.sha256(g["dosya"].encode()).hexdigest()
OZ = {"Framing": (145330288558, 2342, "Unframed"), "Holiday": (46803063659, 35, "Christmas"), "Material multi": (1, 5, "Paper"),
      "Occasion": (46803063641, 12, "Anniversary"), "Room": (145330288592, 2354, "Bedroom")}


def kontrol(ad, kosul):
    print(("PASS " if kosul else "FAIL ") + ad)
    if not kosul:
        HATA.append(ad)


class Yanit:
    def __init__(self, j, kota, kod=200):
        self._j, self.status_code, self.text = copy.deepcopy(j), kod, "" if kod == 200 else "hata"
        self.headers = {"x-remaining-today": str(kota)}

    def json(self):
        return self._j


class Token:
    access_token, api_key_header = "t", "k:s"

    def __init__(self, *a):
        pass

    def needs_refresh(self, *a):
        return False


class Sahte:
    def __init__(self, kota=5000, bozuk=None, kes=None, kod=400, kesik=False):
        self.kota, self.bozuk, self.kes, self.kod, self.kesik, self.yazim, self.sayac = kota, bozuk or {}, kes, kod, kesik, [], 1000
        ortak = dict(taxonomy_id=1027, shop_section_id=60204164, who_made="i_did", when_made="made_to_order", is_supply=False, shipping_profile_id=9,
                     return_policy_id=8, should_auto_renew=True, is_customizable=True, listing_type="physical", production_partners=[dict(production_partner_id=6)])
        self.ilan = {REF: dict(ortak, listing_id=REF, state="active", title="Cancer Leo", description="x", tags=["a"] * 13, materials=["matte art paper", "ink"], images=[])}
        boy = [*P_ASIL["boylar"], ['24×30"', 93.74]]
        self.inv = {REF: self._inv([(html.escape(b), r, f, 999) for b, f in boy for r in P["renkler"]])}
        self.oz = {REF: dict(OZ)}
        self.soru, self.bag, self.dosya, self.uzerine = {}, {}, {}, True
        self.film, self.film_gec, self.film_kod, self.yukle_kayip, self.film_kota = {}, 0, 500, False, False      # film_gec: listede gorunmeden once bos donen okuma sayisi
        self.bayat, self.boysuz, self._eski, self.alt_yazilmaz = 0, set(), None, None      # bayat: yuklemeden sonraki ilk N okuma eski galeri; boysuz: boyu yazilmayan siralar

    def _inv(self, s):
        return dict(products=[dict(property_values=[dict(property_id=513, property_name="Size", values=[b], value_ids=[abs(hash(b)) % 10**9]),
                                                    dict(property_id=200, property_name="Primary color", values=[r], value_ids=[5000 + P["renkler"].index(r)])],
                                   offerings=[dict(price=dict(amount=round(f * 100), divisor=100), quantity=n, is_enabled=True, readiness_state_id=4)]) for b, r, f, n in s])

    def _yaz(self, m, yol):
        self.yazim.append((m, yol))
        return self.kes and self.kes == len(self.yazim)        # yalniz o istekte hata

    def request(self, method, url, params=None, data=None, json=None, headers=None, timeout=None):
        yol = url.replace(E.API, "")
        y = lambda j, kod=200: Yanit(j, self.kota, kod)     # noqa: E731
        if method != "GET" and self._yaz(method, yol):
            return y({}, self.kod)
        if yol == "/shops/1/listings" and method == "GET":
            r = [x for x in self.ilan.values() if x["state"] == params["state"]]
            return y(dict(count=len(r) + (1 if self.kesik else 0), results=r[params["offset"]:params["offset"] + 100]))
        if yol == "/shops/1/listings" and method == "POST":
            L = {k: (v[-1] if isinstance(v, list) else v) for k, v in data.items()}
            self.ilan[YENI] = dict(L, listing_id=YENI, state="draft", title=html.escape(L["title"]), description=html.escape(L["description"]), tags=L["tags"].split(","),
                                   materials=L["materials"].split(","), is_supply=L["is_supply"] == "true", should_auto_renew=L["should_auto_renew"] == "true",
                                   is_customizable=L["is_customizable"] == "true", listing_type=L["type"], images=[],
                                   production_partners=[dict(production_partner_id=int(x)) for x in str(L["production_partner_ids"]).split(",")], url="https://www.etsy.com/listing/777")
            self.ilan[YENI].update(self.bozuk)
            self.inv[YENI], self.oz[YENI] = dict(products=[dict(property_values=[], offerings=[])]), {}
            return y(self.ilan[YENI], 201)
        if yol.startswith("/seller-taxonomy"):
            return y(dict(results=[dict(property_id=OZ["Holiday"][0], name="Holiday", possible_values=[dict(value_id=35, name="Christmas"), dict(value_id=44, name="Valentine&#39;s Day")])]))
        lid = int(re.search(r"/listings/(\d+)", yol)[1])
        son = yol.split(str(lid), 1)[1]
        L = self.ilan[lid]
        if method == "GET":
            if son == "" and self._eski and self._eski[0] > 0:
                self._eski[0] -= 1
                L = dict(L, images=self._eski[1])
            if son == "" and self.film_kota and len(self.bag.get(lid, [])) == 6 and self.yazim[-1][1].endswith("/variation-images"):
                self.kota = 9                         # renk bagindan sonra, filmden hemen once kota biter
            if son == "/videos":
                if self.film.get(lid) and self.film_gec > 0:
                    self.film_gec -= 1
                    return y(dict(count=0, results=[]))
                return y(dict(results=[dict(video_id=i_, height=1440, width=1440, video_state="active", video_url="u") for i_, _ in enumerate(self.film.get(lid, []))]))
            return y({"": L, "/inventory": self.inv[lid], "/personalization": dict(personalization_questions=self.soru.get(lid, [])),
                      "/variation-images": dict(results=self.bag.get(lid, [])),
                      "/properties": dict(results=[dict(property_id=a, property_name=k, value_ids=[b], values=[html.escape(c)], scale_id=None) for k, (a, b, c) in self.oz[lid].items()])}[son])
        assert lid == YENI, ("baska ilana yazim", yol)
        if son == "" and method == "PATCH":
            L.update(data)
            L["state"] = data.get("state", "active")
        elif son == "/inventory":
            assert json["price_on_property"] == [513] and json["quantity_on_property"] == json["sku_on_property"] == []
            assert all([(v["property_id"], v["property_name"]) for v in p["property_values"]] == [(513, "Size"), (200, "Primary color")] and "value_ids" not in p["property_values"][0]
                       and p["offerings"][0]["readiness_state_id"] == 4 and p["offerings"][0]["is_enabled"] is True for p in json["products"])
            self.inv[lid] = self._inv([(html.escape(p["property_values"][0]["values"][0]), p["property_values"][1]["values"][0], p["offerings"][0]["price"], p["offerings"][0]["quantity"])
                                       for p in json["products"]])
        elif son.startswith("/personalization?supports"):
            self.soru[lid] = json["personalization_questions"]
        elif son == "/variation-images":
            self.bag[lid] = json["variation_images"]
        elif son.startswith("/properties/"):
            ad = next(k for k, v in OZ.items() if v[0] == int(son.rsplit("/", 1)[1]))
            assert "(" not in data["values"] and (OZ[ad][0], int(data["value_ids"]), data["values"]) in (OZ[ad], (OZ["Holiday"][0], 44, "Valentine's Day")), data
            self.oz[lid][ad] = (OZ[ad][0], int(data["value_ids"]), data["values"])
        else:
            raise AssertionError((method, yol))
        return y(L)

    def post(self, url, files=None, data=None, headers=None, timeout=None):
        if self._yaz("POST", url.replace(E.API, "")):
            return Yanit({}, self.kota, self.film_kod if url.endswith("/videos") else 500)
        if url.endswith(f"/shops/1/listings/{YENI}/videos"):
            assert self.ilan[YENI]["state"] == "active" and files["video"][2] == "video/mp4"
            self.film.setdefault(YENI, []).append(files["video"][1].read())
            return Yanit(dict(video_id=1), self.kota, 201)
        assert url.endswith(f"/shops/1/listings/{YENI}/images"), url
        self.sayac += 1
        self._eski = [self.bayat, copy.deepcopy(self.ilan[YENI]["images"])]
        yeni_ = [x for x in self.ilan[YENI]["images"] if not (data.get("overwrite") == "true" and self.uzerine and x["rank"] == int(data["rank"]))]
        eski_ = [x["listing_image_id"] for x in self.ilan[YENI]["images"] if x not in yeni_]
        self.bag[YENI] = [x for x in self.bag.get(YENI, []) if x["image_id"] not in eski_]          # gorsel gidince renk bagi da duser
        self.dosya[int(data["rank"])] = files["image"][1].read()
        self.ilan[YENI]["images"] = yeni_
        yeni_.append(dict(listing_image_id=self.sayac, rank=int(data["rank"]), alt_text=html.escape(self.alt_yazilmaz or data["alt_text"]), full_width=None if int(data["rank"]) in self.boysuz else 2000, full_height=2000))
        if self.yukle_kayip:
            self.yukle_kayip = False
            return Yanit({}, self.kota, 500)
        return Yanit(dict(listing_image_id=self.sayac), self.kota, 201)


def kos(s, mod, d, confirm=None, siparis=()):
    E.requests.request, E.requests.post, E.TokenStore = s.request, s.post, Token
    asil, M.siparis_hazir = M.siparis_hazir, lambda lid: list(siparis)
    try:
        return M.main(["--mod", mod, "--out", d, "--durum", str(Path(d, "DURUM.json")), "--medya", MEDYA, "--confirm", M.ONAY.get(mod, "") if confirm is None else confirm])
    except SystemExit as e:
        return str(e.code)
    finally:
        M.siparis_hazir = asil


yeni = lambda: tempfile.mkdtemp()     # noqa: E731

# --- plan
m = json.dumps(P_ASIL, ensure_ascii=False)
kontrol("plan: 13 etiket, 78 secenek, 18 gorsel, sinirlar", len(P["etiketler"]) == 13 == len(P["boylar"]) and len(P["renkler"]) == 6 and len(P["gorseller"]) == 18 and len(P["baslik"]) <= 140
        and max(map(len, P["etiketler"])) <= 20 and max(len(g["alt"]) for g in P["gorseller"]) <= 250 and len(P["sorular"]) == 5
        and all(len(q["question_text"]) <= 45 and all(len(o["label"]) <= 20 for o in q.get("options", [])) for q in P["sorular"]))
kontrol("plan: uzun tire yok, 24x30 yok", not re.search("[–—]", m) and "24×30" not in m)
with E.artwork_kabul():
    kontrol("plan: beyan cumlesi iki aciklamada da", E.beyan_var(P["aciklama"], "en") and E.beyan_var(P["aciklama_yayin"], "en"))
kontrol("plan: alt_eski yalniz kapakta, hicbir gorselin metnine esit degil", [i for i, g in enumerate(P["gorseller"]) if "alt_eski" in g] in ([], [0])
        and not {g.get("alt_eski") for g in P["gorseller"]} & {g["alt"] for g in P["gorseller"]} and len({g["alt"] for g in P["gorseller"]}) == 18)
renk_kart = [(g["dosya"], g["renk"]) for g in P["gorseller"] if g.get("renk")]
kontrol("plan: renk gorseli kendi renginin dosyasi", len(renk_kart) == 6 and all(r.upper().replace(" ", "_") in d for d, r in renk_kart))

# --- okuma
s, d = Sahte(), yeni()
kontrol("oku: PASS ve yazim yok", kos(s, "oku", d) == 0 and not s.yazim)
r = json.loads(Path(d, "REFERANS.json").read_text())
kontrol("oku: Holiday Sevgililer Gunu, gerisi referans", r["ozellik"]["Holiday"]["value_ids"] == [44] and r["ozellik"]["Room"]["value_ids"] == [2354] and r["hazirlik"] == 4)
s = Sahte(); s.inv[REF]["products"][0]["offerings"][0]["price"]["amount"] = 9999
kontrol("oku: referans fiyati farkli -> DUR", str(kos(s, "oku", yeni())).startswith("DUR: referans fiyat"))
s = Sahte(); s.ilan[REF]["production_partners"] = []
kontrol("oku: uretim ortagi yok -> DUR", str(kos(s, "oku", yeni())).startswith("DUR"))

# --- taslak
s, d = Sahte(), yeni()
kontrol("taslak: confirm yanlis -> DUR, yazim yok", str(kos(s, "taslak", d, confirm="x")).startswith("DUR") and not s.yazim)
kontrol("taslak: PASS", kos(s, "taslak", d) == 0 and s.ilan[YENI]["state"] == "draft")
kontrol("taslak: yazim sayisi 1+18+1+1+5+1, PATCH yok", len(s.yazim) == 27 and not any(m_ == "PATCH" for m_, _ in s.yazim))
k = json.loads(Path(d, "KONTROL.json").read_text())
kontrol("kontrol: gorsel adresleri raporda", [x["sira"] for x in k["canli"]["resimler"]] == list(range(1, len(P["gorseller"]) + 1)) and k["canli"]["film"] == [])
kontrol("taslak: canli sorular ve secenekler raporda", [q[0] for q in k["canli"]["sorular"]] == ["1st person: zodiac sign", "1st person: name", "2nd person: zodiac sign", "2nd person: name", "Your message"]
        and len(k["canli"]["sorular"][0][5]) == 12 and k["canli"]["secenek"] == 78 and len(k["canli"]["boylar"]) == 13)
kontrol("taslak: gorseller 1-18 sirasiyla", [x["rank"] for x in s.ilan[YENI]["images"]] == list(range(1, 19)))
n = len(s.yazim)
kontrol("taslak: ikinci kosu hicbir sey yazmaz", kos(s, "taslak", d) == 0 and len(s.yazim) == n)
kontrol("kontrol: PASS, yazim yok", kos(s, "kontrol", d) == 0 and len(s.yazim) == n)
kontrol("taslak: durum dosyasi yokken ayni baslik -> ikinci taslak acilmaz", str(kos(s, "taslak", yeni())).startswith("DUR: ayni baslikli") and len(s.yazim) == n)
for kes in range(1, 28):       # her yazim adiminda kesinti: sonraki kosu tek taslagi tamamlar
    s, d = Sahte(kes=kes), yeni()
    a = kos(s, "taslak", d)
    b = kos(s, "taslak", d)
    acilan = sum(y.endswith("/shops/1/listings") for _, y in s.yazim)
    if a == 0 or b != 0 or len(s.ilan) != 2 or acilan != (2 if kes == 1 else 1) or len(s.ilan[YENI]["images"]) != 18:
        kontrol(f"taslak: {kes}. yazimda kesinti toparlanir ({a} / {b})", False)
        break
else:
    kontrol("taslak: 27 kesinti noktasinin hepsi toparlanir, tek taslak", True)
s = Sahte(kes=1, kod=500); kos(s, "taslak", yeni())
kontrol("taslak: acarken 500 -> tek istek, tekrar yok", len(s.yazim) == 1)
s = Sahte(kesik=True)
kontrol("taslak: ilan listesi kesik okunursa DUR, yazim yok", "kesik" in str(kos(s, "taslak", yeni())) and not s.yazim)
s, d = Sahte(bozuk=dict(state="active")), yeni()
kontrol("taslak: yeni ilan yayinda donerse DUR ve hemen kapatilir (Serdar 24 Ara), baska yazim yok", "taslak degil" in str(kos(s, "taslak", d)) and s.yazim[1:] == [("PATCH", f"/shops/1/listings/{YENI}")]
        and s.ilan[YENI]["state"] == "inactive")
s, d = Sahte(), yeni(); kos(s, "taslak", d); s.ilan[YENI]["title"], s.ilan[YENI]["images"] = "baska", []; n = len(s.yazim)
kontrol("taslak: durum dosyasi yok, baslik degismis -> ayni aciklamadan taninir", "ayni baslikli" in str(kos(s, "taslak", yeni())) and len(s.yazim) == n)
s, d = Sahte(), yeni(); kos(s, "taslak", d); s.ilan[YENI]["state"], s.ilan[YENI]["images"] = "active", []; n = len(s.yazim)
kontrol("taslak: ilan yayindaysa hicbir sey yazilmaz", str(kos(s, "taslak", d)).startswith("DUR") and len(s.yazim) == n)
s = Sahte(kota=80)
kontrol("taslak: kota az -> DUR, yazim yok", str(kos(s, "taslak", yeni())).startswith("DUR: kalan kota") and not s.yazim)
bozuk = Path(MEDYA, P["gorseller"][0]["dosya"]); asil = bozuk.read_bytes(); bozuk.write_bytes(b"x"); s = Sahte()
kontrol("taslak: gorsel onaylanandan farkli -> DUR, yazim yok", str(kos(s, "taslak", yeni())).startswith("DUR: gorsel") and not s.yazim)
bozuk.write_bytes(asil)
for ad, b in dict(etiket=dict(tags=["gift"]), malzeme=dict(materials=["ink"]), aciklama=dict(description="x"), ayar_shipping_profile_id=dict(shipping_profile_id=1), ortak=dict(production_partners=[]), baslik=dict(title="x"), kategori=dict(taxonomy_id=5),
                  bolum=dict(shop_section_id=5), tur=dict(listing_type="download")).items():
    d = yeni()
    r = kos(Sahte(bozuk=b), "taslak", d)
    kontrol(f"kontrol: canlida {ad} farkli -> FAIL", r == 1 and json.loads(Path(d, "KONTROL.json").read_text())["kotu"] == [ad])
P["bolum_yeni"] = 777; s, d = Sahte(), yeni()
kontrol("bolum_yeni: yeni taslak yeni bolume acilir, referans eski bolumde kalir", kos(s, "taslak", d) == 0 and s.ilan[YENI]["shop_section_id"] == 777)
s.ilan[YENI]["shop_section_id"] = P["bolum"]
kontrol("bolum_yeni: eski bolumdeki ilan da PASS, baska bolum FAIL", kos(s, "kontrol", d) == 0 and (s.ilan[YENI].update(shop_section_id=5) or kos(s, "kontrol", d) == 1))
P.pop("bolum_yeni")
P["aciklama"] = P_ASIL["aciklama"].replace("drawn by hand. The room", "made. The room"); s = Sahte()
kontrol("taslak: beyan cumlesi yoksa yazim yok", kos(s, "taslak", yeni()) != 0 and not s.yazim and len(E.BEYAN_HATA) == 1)
E.BEYAN_HATA.clear()                           # beklenen engel; surec cikisinda FAIL sayilmasin
P["aciklama"] = P_ASIL["aciklama"] + " premium"; s = Sahte()
kontrol("taslak: yasak ifade -> DUR, yazim yok", str(kos(s, "taslak", yeni())).startswith("DUR: metin") and not s.yazim)
P["aciklama"] = P_ASIL["aciklama"]

# --- gorsel degistirme
s, d = Sahte(), yeni(); kos(s, "taslak", d); n = len(s.yazim)
kontrol("gorsel: degisen yoksa yazim yok", kos(s, "gorsel", d) == 0 and len(s.yazim) == n)
eski_plan = copy.deepcopy(P["gorseller"])


def plan_gorsel(sira, ek):
    for i in sira:
        g_ = P["gorseller"][i]; v = (g_["dosya"] + ek).encode()
        Path(MEDYA, g_["dosya"]).write_bytes(v); g_["sha256"] = hashlib.sha256(v).hexdigest()


plan_gorsel((0, 15, 16), "yeni")
kontrol("yayin: taslakta eski gorsel varken -> DUR", "gorseller plandaki" in str(kos(s, "yayin", d)) and s.ilan[YENI]["state"] == "draft")
once = [x["listing_image_id"] for x in s.ilan[YENI]["images"]]
kontrol("gorsel: confirm yanlis -> DUR", str(kos(s, "gorsel", d, confirm="")).startswith("DUR") and len(s.yazim) == n)
r = kos(s, "gorsel", d)
sonra = [x["listing_image_id"] for x in sorted(s.ilan[YENI]["images"], key=lambda x: x["rank"])]
kontrol("gorsel: yalniz 3 gorsel degisir, 18 kalir, renk bagi yenilenir, taslak kalir", r == 0 and [i for i in range(18) if once[i] != sonra[i]] == [0, 15, 16] and len(sonra) == 18
        and len(s.yazim) == n + 4 and s.dosya[17].endswith(b"yeni") and len(s.bag[YENI]) == 6 and s.ilan[YENI]["state"] == "draft")
kontrol("gorsel: sonrasinda yayin gecer", kos(copy.deepcopy(s), "yayin", d) == 0)
for kes in range(1, 20):          # DURUM'da gorsel kaydi olmayan taslak (ilk surumun actigi) + her adimda kesinti
    s, d = Sahte(), yeni(); kos(s, "taslak", d); lid_ = json.loads(Path(d, "DURUM.json").read_text())["listing_id"]
    Path(d, "DURUM.json").write_text(json.dumps(dict(listing_id=lid_))); s.kes = len(s.yazim) + kes
    a, b = kos(s, "gorsel", d), kos(s, "gorsel", d)
    if a == 0 or b != 0 or len(s.ilan[YENI]["images"]) != 18:
        kontrol(f"gorsel: {kes}. yazimda kesinti toparlanir ({a} / {b})", False)
        break
else:
    kontrol("gorsel: kayitsiz taslakta 18 gorsel de yenilenir, 19 kesinti noktasi toparlanir", True)
s, d = Sahte(), yeni(); kos(s, "taslak", d); plan_gorsel((3, 4), "2"); s.uzerine = False; n = len(s.yazim)
kontrol("gorsel: ustune yazma calismaz, eski kalirsa ilk gorselde DUR", "degismedi" in str(kos(s, "gorsel", d)) and len(s.yazim) == n + 1)
s, d = Sahte(), yeni(); kos(s, "taslak", d); plan_gorsel((3,), "3"); s.ilan[YENI]["state"] = "active"; n = len(s.yazim)
kontrol("gorsel: ilan yayindaysa yazim yok", str(kos(s, "gorsel", d)).startswith("DUR") and len(s.yazim) == n)
s, d = Sahte(), yeni(); kos(s, "taslak", d); plan_gorsel((3, 6), "4"); s.bayat = 3
kontrol("gorsel: galeri okumasi 3 kez bayat gelirse bekler, PASS", kos(s, "gorsel", d) == 0)
s, d = Sahte(), yeni(); kos(s, "taslak", d); plan_gorsel((3,), "5"); s.ilan[YENI]["images"][11]["rank"] = 19; n = len(s.yazim)
kontrol("gorsel: sira numarasi atlamissa yazim yok", "sira numaralari" in str(kos(s, "gorsel", d)) and len(s.yazim) == n)
s, d = Sahte(), yeni(); kos(s, "taslak", d); plan_gorsel((3,), "6"); s.boysuz = {4}
a = kos(s, "gorsel", d); s.boysuz = set()
kontrol("gorsel: boyu yazilmayan gorsel FAIL, sonraki kosu yeniler", a == 1 and kos(s, "gorsel", d) == 0)
t = copy.deepcopy(s); t.ilan[YENI]["images"][2]["listing_image_id"] = 5
kontrol("yayin: canli gorsel kimligi kayittakinden farkli -> DUR", "gorseller plandaki" in str(kos(t, "yayin", d)) and t.ilan[YENI]["state"] == "draft")
P["kullanilmaz"] = [P["gorseller"][3]["sha256"]]
kontrol("lekeli gorsel planda kalirsa gorsel ve yayin DUR", "lekeli" in str(kos(s, "gorsel", d)) and "gorseller plandaki" in str(kos(s, "yayin", d)) and s.ilan[YENI]["state"] == "draft")
P["kullanilmaz"] = []
kontrol("gorsel: taslak yoksa DUR", "taslak acilmamis" in str(kos(Sahte(), "gorsel", yeni())))
# alt metni degisen kapak
def alt_senaryo(eski_yazili=True, metin="New cover text"):
    P["gorseller"][:] = copy.deepcopy(eski_plan); s_, d_ = Sahte(), yeni(); g_ = P["gorseller"][0]; g_["alt"] = g_.pop("alt_eski", g_["alt"])
    for q in P["gorseller"]:
        Path(MEDYA, q["dosya"]).write_bytes(q["dosya"].encode())
    assert kos(s_, "taslak", d_) == 0
    plan_gorsel((0,), "alt"); eski_ = g_["alt"]; g_["alt"] = metin
    if eski_yazili:
        g_["alt_eski"] = eski_
    return s_, d_, eski_, len(s_.yazim)


s, d, eski_, n = alt_senaryo(); once = [x["listing_image_id"] for x in M.gorseller(s.ilan[YENI])]
r = kos(s, "gorsel", d); G = M.gorseller(s.ilan[YENI])
kontrol("alt: kapak yeni metniyle degisir, oteki 17 ayni kalir, yayin gecer", r == 0 and G[0]["alt_text"] == "New cover text" and [x["listing_image_id"] for x in G][1:] == once[1:]
        and G[0]["listing_image_id"] != once[0] and s.ilan[YENI]["state"] == "draft" and kos(copy.deepcopy(s), "yayin", d) == 0)
s, d, eski_, n = alt_senaryo(eski_yazili=False)
kontrol("alt: eski hali planda yazili degilse yazim yok", "sirasi beklenen degil" in str(kos(s, "gorsel", d)) and len(s.yazim) == n)
s, d, eski_, n = alt_senaryo(); a_, b_ = s.ilan[YENI]["images"][3], s.ilan[YENI]["images"][4]; a_["alt_text"], b_["alt_text"] = b_["alt_text"], a_["alt_text"]
kontrol("alt: baska iki gorsel yer degistirmisse yazim yok", "sirasi beklenen degil" in str(kos(s, "gorsel", d)) and len(s.yazim) == n)
s, d, eski_, n = alt_senaryo(); s.alt_yazilmaz = eski_; a = kos(s, "gorsel", d); t = kos(copy.deepcopy(s), "yayin", d); s.alt_yazilmaz = None
kontrol("alt: Etsy metni eski birakirsa basari denmez, yayin DUR, sonraki kosu duzeltir", a != 0 and str(t).startswith("DUR") and kos(s, "gorsel", d) == 0 and M.gorseller(s.ilan[YENI])[0]["alt_text"] == "New cover text")
s, d, eski_, n = alt_senaryo(metin="Premium giclee print")
kontrol("alt: yasak ifade -> DUR, yazim yok", "yasak" in str(kos(s, "gorsel", d)) and len(s.yazim) == n)
P["gorseller"][:] = eski_plan
for g in P["gorseller"]:
    Path(MEDYA, g["dosya"]).write_bytes(g["dosya"].encode())

# --- yayindaki ilanda gorsel + film (canli)
FILM = b"film-icerigi"


def canli_kur(sira=(0, 5, 14), film=True, **kw):
    """yayinlanmis ilan + planda degisen gorseller (+ film)"""
    P["gorseller"][:] = copy.deepcopy(eski_plan)
    for q in P["gorseller"]:
        Path(MEDYA, q["dosya"]).write_bytes(q["dosya"].encode())
    P.pop("film", None)
    s_, d_ = Sahte(), yeni()
    assert kos(s_, "taslak", d_) == 0 and kos(s_, "yayin", d_) == 0 and s_.ilan[YENI]["state"] == "active"
    plan_gorsel(sira, "canli")
    if film:
        Path(MEDYA, "FILM.mp4").write_bytes(FILM)
        P["film"] = dict(dosya="FILM.mp4", sha256=hashlib.sha256(FILM).hexdigest())
    for a_, b_ in kw.items():
        setattr(s_, a_, b_)
    return s_, d_, len(s_.yazim)


def sabit(s_):
    """gorsel, film ve renk bagi disinda ilanin tamami"""
    return copy.deepcopy(({k_: v for k_, v in s_.ilan[YENI].items() if k_ != "images"}, s_.inv[YENI], s_.oz[YENI], s_.soru[YENI], s_.ilan[REF]))


s, d, n = canli_kur(); once, asil_ = [x["listing_image_id"] for x in M.gorseller(s.ilan[YENI])], sabit(s)
kontrol("canli: confirm yanlis -> DUR, yazim yok", all(str(kos(s, "canli", d, confirm=c)).startswith("DUR") for c in ("", "ANA_ILAN_TASLAK", "ANA_ILAN_YAYIN")) and len(s.yazim) == n)
r = kos(s, "canli", d); G = M.gorseller(s.ilan[YENI]); k = json.loads(Path(d, "KONTROL.json").read_text())
kontrol("canli: yalniz 3 gorsel + 1 renk bagi + 1 film yazilir, PATCH / PUT yok, geri kalan her sey ayni", r == 0 and [i for i in range(18) if once[i] != G[i]["listing_image_id"]] == [0, 5, 14]
        and [y.rsplit("/", 1)[1] for _, y in s.yazim[n:]] == ["images"] * 3 + ["variation-images", "videos"] and {m_ for m_, _ in s.yazim[n:]} == {"POST"} and sabit(s) == asil_)
kontrol("canli: geri okuma yayindaki ilandan, film raporda, eski hali ONCE.json'da", k["sonuc"] == "PASS" and k["canli"]["state"] == "active" and len(k["canli"]["film"]) == 1
        and len(json.loads(Path(d, "ONCE.json").read_text())["canli"]["resimler"]) == 18 and s.film[YENI] == [FILM])
n = len(s.yazim)
kontrol("canli: ikinci kosu ve kontrol hicbir sey yazmaz", kos(s, "canli", d) == 0 and kos(s, "kontrol", d) == 0 and len(s.yazim) == n)
t = copy.deepcopy(s); t.film = {}
kontrol("kontrol: planda film varken yayinda film yoksa FAIL", kos(t, "kontrol", d) == 1 and json.loads(Path(d, "KONTROL.json").read_text())["kotu"] == ["film"])
s, d, n = canli_kur(film=False)
kontrol("canli: planda film yoksa film yazilmaz, PASS", kos(s, "canli", d) == 0 and not s.film and len(s.yazim) == n + 4)
for kes in range(1, 6):
    s, d, n = canli_kur(); s.kes = n + kes; s.kod = 400
    a, b = kos(s, "canli", d), kos(s, "canli", d)
    # film icin 500 belirsizdir: kor tekrar yok
    if a == 0 or (b != 0 if kes < 5 else "yeniden yuklenmez" not in str(b)) or len(s.film.get(YENI, [])) != (1 if kes < 5 else 0) or len(s.ilan[YENI]["images"]) != 18:
        kontrol(f"canli: {kes}. yazimda kesinti toparlanir ({a} / {b})", False)
        break
else:
    kontrol("canli: gorsel ve renk bagi kesintileri toparlanir; cevapsiz film ikinci kez yuklenmez", True)
s, d, n = canli_kur(); s.kes, s.film_kod = n + 5, 413
kontrol("canli: film kesin reddedilirse kilit kalkar, sonraki kosu yukler", kos(s, "canli", d) != 0 and "film_deneme" not in json.loads(Path(d, "DURUM.json").read_text()) and kos(s, "canli", d) == 0 and len(s.film[YENI]) == 1)
s, d, n = canli_kur(film_gec=9)
kontrol("canli: film gec gorunurse bekler", kos(s, "canli", d) == 0 and len(s.film[YENI]) == 1)
s, d, n = canli_kur(yukle_kayip=True); a = kos(s, "canli", d); b = kos(s, "canli", d)
kontrol("canli: gorsel yuklenip cevabi kaybolursa sonraki kosu tamamlar (elle degisim sanmaz)", a != 0 and b == 0 and len(s.ilan[YENI]["images"]) == 18)

s, d, n = canli_kur(sira=(12, 13, 14, 15, 16, 17)); s.kes = n + 4; a = kos(s, "canli", d)
kontrol("canli: renk gorselleri yarida kalirsa bag yine tamamlanir, canli hal kayda gecer", a != 0 and len(s.bag[YENI]) == 6 and {x["image_id"] for x in s.bag[YENI]} <= {x["listing_image_id"] for x in s.ilan[YENI]["images"]}
        and json.loads(Path(d, "YARIM.json").read_text())["state"] == "active" and kos(s, "canli", d) == 0)
s, d, n = canli_kur(alt_yazilmaz=None); s.alt_yazilmaz = "bozuk"
kontrol("canli: son geri okuma temiz degilse basari denmez", kos(s, "canli", d) != 0)
s, d, n = canli_kur(film_kota=True); a = kos(s, "canli", d); s.kota, s.film_kota = 5000, False
kontrol("canli: film gonderilmeden kota biterse kilit kalmaz, sonraki kosu yukler", "kota" in str(a) and "film_deneme" not in json.loads(Path(d, "DURUM.json").read_text()) and kos(s, "canli", d) == 0 and len(s.film[YENI]) == 1)
s, d, n = canli_kur(); kos(s, "canli", d); n = len(s.yazim); Path(MEDYA, "FILM.mp4").write_bytes(b"yeni film"); P["film"]["sha256"] = hashlib.sha256(b"yeni film").hexdigest()
kontrol("canli: planda film degisirse DUR, ikinci film yok", "daha once baska film" in str(kos(s, "canli", d)) and len(s.yazim) == n)
s, d, n = canli_kur(); kos(s, "canli", d); s.film[YENI].append(b"ikinci"); n = len(s.yazim)
kontrol("canli: ilanda iki film varsa DUR; kontrol de FAIL", "film var (2)" in str(kos(s, "canli", d)) and len(s.yazim) == n and kos(s, "kontrol", d) == 1)
s, d, n = canli_kur(); api = M.Istemci(Token()); api.lid = str(YENI); E.requests.request, E.requests.post = s.request, s.post
s.ilan[YENI]["state"] = "inactive"
try:
    M.film_yaz(api, "1", str(YENI), Path(MEDYA, "FILM.mp4"), str(Path(d, "DURUM.json"))); ok = False
except SystemExit as e:
    ok = "yayinda degil" in str(e.code)
kontrol("canli: film adimi yayinda olmayan ilana tek basina da yazmaz", ok and len(s.yazim) == n)
s.ilan[YENI]["state"] = "active"; s.ilan[YENI]["images"] = [dict(x, alt_text=html.escape(g_["alt"])) for x, g_ in zip(M.gorseller(s.ilan[YENI]), P["gorseller"])]
M.film_yaz(api, "1", str(YENI), Path(MEDYA, "FILM.mp4"), str(Path(d, "DURUM.json")))
kontrol("canli: film izni yalniz yukleme aninda acik", api.film_izni is False and len(s.film[YENI]) == 1)
P["film"] = dict(dosya="FILM.mp4", sha256="x"); P["gorseller"][:] = copy.deepcopy(eski_plan)
for q in P["gorseller"]:
    Path(MEDYA, q["dosya"]).write_bytes(q["dosya"].encode())
s, d = Sahte(), yeni(); kos(s, "taslak", d)
kontrol("yayin: planda film olsa da yayin film beklemez", kos(s, "yayin", d) == 0)

s, d, n = canli_kur(sira=(0, 12, 13)); g_ = P["gorseller"][0]; g_["alt_eski"], g_["alt"] = g_["alt"], "New live cover"; s.kes = n + 1; a = kos(s, "canli", d)
s.bag[YENI].pop(); s.kes = len(s.yazim) + 1; b = kos(s, "canli", d)
kontrol("canli: kapak eski alt metniyle kalmisken de eksik bag tamamlanir", a != 0 and b != 0 and M.gorseller(s.ilan[YENI])[0]["alt_text"] != "New live cover" and len(s.bag[YENI]) == 6 and kos(s, "canli", d) == 0)
s, d, n = canli_kur(); s.kota = 200
kontrol("canli: kota payi film ve toparlama dahil (200 yetmez)", "kalan kota" in str(kos(s, "canli", d)) and len(s.yazim) == n)


def film_bozuk(x):
    Path(MEDYA, "FILM.mp4").write_bytes(b"baska")


for ad, boz in {"ilan taslak": lambda x: x.ilan[YENI].update(state="draft"), "ilan kapali": lambda x: x.ilan[YENI].update(state="inactive"), "aciklama elle degismis": lambda x: x.ilan[YENI].update(description="x"), "etiket elle degismis": lambda x: x.ilan[YENI].update(tags=["gift"]), "malzeme elle degismis": lambda x: x.ilan[YENI].update(materials=["ink"]),
                "ozellik elle degismis": lambda x: x.oz[YENI].pop("Room"), "ortak elle degismis": lambda x: x.ilan[YENI].update(production_partners=[]), "sira numarasi atlamis": lambda x: x.ilan[YENI]["images"][17].update(rank=19), "baslik elle degismis": lambda x: x.ilan[YENI].update(title="x"),
                "fiyat elle degismis": lambda x: x.inv[YENI]["products"][3]["offerings"][0]["price"].update(amount=1), "soru elle degismis": lambda x: x.soru[YENI][0]["options"].pop(),
                "gorsel elle degismis": lambda x: x.ilan[YENI]["images"][8].update(listing_image_id=5), "degisecek gorsel elle degismis": lambda x: x.ilan[YENI]["images"][5].update(listing_image_id=5),
                "renk gorseli elle degismis, bagi dusmus": lambda x: x.ilan[YENI]["images"][13].update(listing_image_id=5) or x.bag[YENI].pop(1),
                "gorsel ve renk bagi elle degismis": lambda x: x.ilan[YENI]["images"][0].update(listing_image_id=5) or x.bag[YENI][0].update(image_id=1003),
                "kota az, bag eksik": lambda x: setattr(x, "kota", 200) or x.bag[YENI].pop(),
                "gorsel silinmis": lambda x: x.ilan[YENI]["images"].pop(),
                "gorsel sirasi degismis": lambda x: x.ilan[YENI]["images"][3].update(rank=5) or x.ilan[YENI]["images"][4].update(rank=4), "baska film var": lambda x: x.film.update({YENI: [b"baska"]}),
                "kota az": lambda x: setattr(x, "kota", 80), "film dosyasi farkli": film_bozuk,
                "gorsel dosyasi farkli": lambda x: Path(MEDYA, P["gorseller"][2]["dosya"]).write_bytes(b"baska")}.items():
    s, d, n = canli_kur(); boz(s); r = kos(s, "canli", d)
    kontrol(f"canli: {ad} -> DUR, hicbir yazim yok", str(r).startswith("DUR") and len(s.yazim) == n)
s, d, n = canli_kur()
kontrol("canli: durum dosyasi yoksa DUR", "taslak acilmamis" in str(kos(s, "canli", yeni())) and len(s.yazim) == n)
P["gorseller"][5]["alt"] += " premium"; P["gorseller"][5]["alt_eski"] = eski_plan[5]["alt"]
kontrol("canli: alt metinde yasak ifade -> DUR, yazim yok", "yasak" in str(kos(s, "canli", d)) and len(s.yazim) == n)
P.pop("film", None)
P["gorseller"][:] = eski_plan
for g in P["gorseller"]:
    Path(MEDYA, g["dosya"]).write_bytes(g["dosya"].encode())

# --- kontrol tek tek bozulmalari yakalar
s, d = Sahte(), yeni(); kos(s, "taslak", d)
for ad, boz in {"soru": lambda x: x.soru[YENI][0]["options"].pop(), "renk_gorsel": lambda x: x.bag[YENI][0].update(image_id=1001), "ozellik": lambda x: x.oz[YENI].pop("Room"),
                "secenek_fiyat": lambda x: x.inv[YENI]["products"][3]["offerings"][0]["price"].update(amount=1), "gorsel_sayi_alt": lambda x: x.ilan[YENI]["images"][2].update(alt_text="z"),
                "gorsel_boy": lambda x: x.ilan[YENI]["images"][2].update(full_width=900), "secenek_sirasi": lambda x: x.inv[YENI]["products"].reverse(),
                "gorsel_sira": lambda x: x.ilan[YENI]["images"][17].update(rank=19), "durum": lambda x: x.ilan[YENI].update(state="inactive")}.items():
    t = copy.deepcopy(s); boz(t); d2 = yeni(); Path(d2, "DURUM.json").write_text(Path(d, "DURUM.json").read_text())
    r = kos(t, "kontrol", d2)
    kontrol(f"kontrol: {ad} bozulursa FAIL", r == 1 and ad in json.loads(Path(d2, "KONTROL.json").read_text())["kotu"])

# --- yayin
n = len(s.yazim)
kontrol("yayin: confirm yok -> DUR", str(kos(s, "yayin", d, confirm="")).startswith("DUR") and len(s.yazim) == n)
kontrol("yayin: siparis sistemi hazir degil -> DUR", "siparis sistemi" in str(kos(s, "yayin", d, siparis=["kapali"])) and s.ilan[YENI]["state"] == "draft")
t = copy.deepcopy(s); t.ilan[888] = dict(t.ilan[YENI], listing_id=888)
kontrol("yayin: ayni baslikta ikinci taslak -> DUR", str(kos(t, "yayin", d)).startswith("DUR: bu baslikta") and t.ilan[YENI]["state"] == "draft")
t = copy.deepcopy(s); t.bag[YENI].pop()
kontrol("yayin: taslak temiz degil -> DUR", str(kos(t, "yayin", d)).startswith("DUR: taslak") and t.ilan[YENI]["state"] == "draft")
P["aciklama_yayin"] = P_ASIL["aciklama_yayin"] + " premium"
kontrol("yayin: yeni metinde yasak ifade -> yazim yok", "yasak" in str(kos(s, "yayin", d)) and s.ilan[YENI]["state"] == "draft" and len(s.yazim) == n)
P["aciklama_yayin"] = P_ASIL["aciklama_yayin"]
kontrol("yayin: PASS, tek PATCH, active", kos(s, "yayin", d) == 0 and s.yazim[n:] == [("PATCH", f"/shops/1/listings/{YENI}")] and s.ilan[YENI]["state"] == "active")
kontrol("yayin: canlida duzeltilmis metin; eski metin kalirsa kontrol FAIL", s.ilan[YENI]["description"] == P["aciklama_yayin"] != P["aciklama"] and kos(s, "kontrol", d) == 0)
t = copy.deepcopy(s); t.ilan[YENI]["description"] = P["aciklama"]
kontrol("kontrol: yayinda eski metin -> FAIL", kos(t, "kontrol", d) == 1)
kontrol("yayin: ikinci kez -> DUR", str(kos(s, "yayin", d)).startswith("DUR") and len(s.yazim) == n + 1)

# --- yazma izin listesi
api = M.Istemci(Token())
api.lid = str(YENI)
for ad, f in {"baska ilan": lambda: api.put_json("/listings/5/inventory", {}), "referans": lambda: api.put_json(f"/listings/{REF}/inventory", {}), "silme": lambda: api.delete(f"/listings/{YENI}"),
              "yayin izni yokken PATCH": lambda: api.patch(f"/shops/1/listings/{YENI}", M.yayin_govde()), "ikinci taslak": lambda: api.post("/shops/1/listings", {}),
              "film izni yokken film": lambda: api.post_file(f"/shops/1/listings/{YENI}/videos", files={})}.items():
    try:
        f(); ok = False
    except SystemExit as e:
        ok = str(e.code).startswith("YASAK")
    kontrol(f"izin: {ad} engelli", ok)


api.yayin_izni = True
try:
    api.patch(f"/shops/1/listings/{YENI}", {"state": "active"}); ok = False
except SystemExit as e:
    ok = str(e.code).startswith("YASAK")
kontrol("izin: yayin izniyle bile yalniz tam yayin govdesi gider", ok)


# --- siparis baglantisi (gercek fonksiyon, sahte depo koku)
def kok(kisi, tablo, acik):
    k_ = Path(yeni()); (k_ / "scripts/siparis_yeni").mkdir(parents=True)
    (k_ / "scripts/siparis_yeni/girdi.py").write_text(f"ANA_KISI = {kisi!r}\nMESAJ_ALAN = 'Your message'\ndef ana_teslim(l):\n    return {tablo!r}.get(str(l))\ndef acik(a):\n    return {acik!r}\n")
    return k_


K = (("1st person: zodiac sign", "1st person: name"), ("2nd person: zodiac sign", "2nd person: name"))
kontrol("siparis: hazir", M.siparis_hazir("777", kok(K, {"777": "baski"}, True)) == [])
kontrol("siparis: numara yok / kapali / ad farkli yakalanir", all(len(M.siparis_hazir("777", kok(*x))) == 1 for x in ((K, {}, True), (K, {"777": "baski"}, False), ((K[1], K[0]), {"777": "baski"}, True))))
kontrol("siparis: gercek depo okunur, bilinmeyen numara hazir degil", M.siparis_hazir("777") != [])

print(f"\n{'FAIL ' + str(HATA) if HATA else 'HEPSI PASS'}")
sys.exit(1 if HATA else 0)
