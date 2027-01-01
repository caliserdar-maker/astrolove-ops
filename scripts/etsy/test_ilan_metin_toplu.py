#!/usr/bin/env python3
"""ilan_metin_toplu testi: ag KAPALI, gercek etsy_common istemcisi, sahte requests. Sahte Etsy: metin HTML kodlu doner, kutu yaziminda numaralar degisir, envanter yazimi renk
baglarini dusurebilir, okuma bir sure bayat gelebilir, istek gitmeyebilir ya da yazilip cevabi kaybolabilir, taslaga PATCH onu yayina alir.
Kullanim: python3 scripts/etsy/test_ilan_metin_toplu.py"""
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
import ilan_metin_toplu as M  # noqa: E402

E, T = M.E, M.T
HATA = []
E.mask = lambda v: None
E.time.sleep = lambda n: None
os.environ.update(ETSY_API_KEY="k", ETSY_SHARED_SECRET="s", ETSY_SHOP_ID="1", TOKEN_FILE="yok")
ASIL, KOK_ASIL = copy.deepcopy(M.PLAN), M.KOK
RENK = ["Midnight Blue", "Deep Black", "Pure White", "Burgundy Night", "Emerald Night", "Light Cream"]
BOY = ['5×7"', 'A4', '8×10"', '11×14"', '12×16"', 'A3', '12×18"', '16×20"', '16×24"', '18×24"', '20×30"', '24×30"', '24×32"', '24×36"']
POSTER, DIJITAL, AKREP = "4645349750", "4644915186", "4644917222"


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


def eski_metin(lid):
    return f"Old text of {lid}, it's \"14 sizes\".  \n\nEvery couple symbol is original & hand-drawn\n"


class Sahte:
    """Plandaki 102 ilan."""
    def __init__(self, kota=5000):
        self.i, self.inv, self.bag, self.kim, self.no = {}, {}, {}, {}, 100
        self.kota, self.kes, self.kayip, self.yazim, self.istek, self.bayat, self.toplu_bayat, self._eski, self.bag_dusur, self.ret, self.sona, self.ayna = kota, None, None, [], [], 0, False, {}, True, None, False, None
        for lid, P in M.PLAN["ilanlar"].items():
            fiz, ad = P["tur"] == "poster", [x.capitalize() for x in P["kod"].split("_")]
            q = lambda t, z, s, y: dict(question_text=t, question_type="text_input", required=z, max_allowed_characters=s, instructions=html.escape(y), max_allowed_files=None, add_on_price=None)     # noqa: E731
            if P["aile"] == "tekburc":
                K = [q("Name (Optional)", False, 500, "Leave blank = sign's name"), q("Optional Birth Date or Short Note", False, 500, "Note")]
            else:
                adlar = [f"Name under {ad[0]} (Left)", f"Name under {ad[0]} (Right)"] if ad[0] == ad[1] else [f"Name under {x}" for x in ad]
                K = [q(x, True, 13, P["kutular"][x]["yonerge"]) for x in adlar] + [q("Optional: City, Special Dates & Note", False, 500, "Add your city")]
            renk = dict(question_text="Background Color", question_type="dropdown", required=True, max_allowed_characters=None, instructions=None, max_allowed_files=None, add_on_price=None, options=[dict(label=r) for r in RENK])
            self.i[lid] = dict(listing_id=int(lid), state="active", title="Zodiac &amp; Gift", description=html.escape(eski_metin(lid)), tags=["a gift", "it&#39;s"], materials=[] if lid == POSTER else ["Archival pigment inks"] if fiz else ["Digital PDF"],
                               shop_section_id=5, taxonomy_id=1027, shipping_profile_id=9 if fiz else None, return_policy_id=8, who_made="i_did", when_made="made_to_order", is_supply=False, should_auto_renew=True,
                               is_customizable=False, is_personalizable=True, listing_type="physical" if fiz else "download", processing_min=5, processing_max=10, language="en-US", price=dict(amount=3749, divisor=100),
                               production_partners=[dict(production_partner_id=6)] if fiz else [], views=1, quantity=999, _soru=self._no([renk, *K]), _cev={},
                               images=[dict(listing_image_id=int(lid) * 100 + n, rank=n, alt_text=f"Card &amp; {n}") for n in range(1, 14)], videos=[dict(video_id=7, video_state="active")])
            if fiz:
                self.inv[lid] = dict(products=[self._urun(b, r, round(30 + i * 7.49, 2), "SKU" if i else "") for i, b in enumerate(BOY) for r in RENK], price_on_property=[513], quantity_on_property=[], sku_on_property=[], readiness_state_on_property=[])
                self.bag[lid] = [dict(property_id=200, value_id=self.kim[(200, r)], image_id=int(lid) * 100 + 8 + n) for n, r in enumerate(RENK)]

    def _no(self, S):
        out = []
        for q in copy.deepcopy(S):
            self.no += 1
            q["question_id"] = self.no
            out.append(q)
        return out

    def _urun(self, b, r, f, sku, adet=999, h=4):
        k = lambda p, v: self.kim.setdefault((p, v), 5000 + len(self.kim))      # noqa: E731
        return dict(sku=sku, is_deleted=False, property_values=[dict(property_id=p, property_name=a, scale_id=None, values=[html.escape(v)], value_ids=[k(p, v)]) for p, a, v in ((513, "Size", b), (200, "Primary color", r))],
                    offerings=[dict(price=dict(amount=round(f * 100), divisor=100), quantity=adet, is_enabled=True, is_deleted=False, readiness_state_id=h)])

    def ilan(self, lid, toplu):
        x = {k: v for k, v in self.i[lid].items() if k[0] != "_"}
        if toplu:
            x.update(personalization=dict(personalization_questions=self.i[lid]["_soru"]), translations={"en-US": dict(title=x["title"], description=self.ayna or x["description"]), "de": self.i[lid]["_cev"].get("de"), "fr": None})
        return copy.deepcopy(x)

    def request(self, method, url, params=None, data=None, json=None, headers=None, timeout=None):
        yol = url.replace(E.API, "").split("?")[0]
        self.istek.append((method, yol))
        self.kota -= 1
        y = lambda j, kod=200: Yanit(j, self.kota, kod)     # noqa: E731
        if yol == "/listings/batch":
            L = params["listing_ids"].split(",")
            assert method == "GET" and len(L) <= 25 and params["includes"] == M.DAHIL, params
            out = []
            for lid in L:
                if lid in self._eski and (self._eski[lid][0] > 0 or self.toplu_bayat):
                    self._eski[lid][0] -= 1
                    out.append(copy.deepcopy(self._eski[lid][1]))
                elif lid in self.i:
                    out.append(self.ilan(lid, True))
            return y(dict(count=len(out), results=out))
        m = re.fullmatch(r"(?:/shops/1)?/listings/(\d+)(.*)", yol)
        lid, son = m[1], m[2]
        x = self.i[lid]
        if method == "GET":
            return y({"": lambda: self.ilan(lid, False), "/personalization": lambda: dict(personalization_questions=x["_soru"]), "/inventory": lambda: self.inv[lid], "/variation-images": lambda: dict(results=self.bag[lid])}[son]())
        self.yazim.append((method, yol))
        if self.kes == len(self.yazim):
            raise SystemExit("KESINTI (istek gitmedi)")
        if self.ret == (method, son):
            return y({}, 400)
        self._eski[lid] = [self.bayat, self.ilan(lid, True)]
        if method == "POST" and son == "/personalization":
            assert "supports_multiple_personalization_questions=true" in url
            assert all(len(q.get("instructions") or "") <= 120 and "question_id" not in q for q in json["personalization_questions"])
            x["_soru"] = self._no([{**dict(max_allowed_characters=None, instructions=None, options=None), **q, **({"instructions": html.escape(q["instructions"])} if q.get("instructions") else {})} for q in json["personalization_questions"]])
        elif method == "PUT" and son == "/inventory":
            if len({p["offerings"][0]["quantity"] for p in json["products"]}) > 1 and not json.get("quantity_on_property"):
                return y({}, 400)                          # Etsy: quantity must be consistent
            if self.sona:
                json = dict(json, products=sorted(json["products"], key=lambda p: "24×30" in p["property_values"][0]["values"][0]))
            self.inv[lid] = dict(products=[self._urun(*[v["values"][0] for v in p["property_values"]], p["offerings"][0]["price"], p["sku"], p["offerings"][0]["quantity"], p["offerings"][0]["readiness_state_id"]) for p in json["products"]],
                                 **{a: json.get(a, []) for a in T.ENV_ALAN})
            if self.bag_dusur:
                self.bag[lid] = []
        elif method == "POST" and son == "/variation-images":
            self.bag[lid] = json["variation_images"]
        elif method == "PATCH" and son == "":
            assert set(data) <= {"description", "materials"}, data
            if "description" in data:
                x["description"] = html.escape(data["description"])
            if "materials" in data:
                assert data["materials"], "bos malzeme olculmedi"
                x["materials"] = data["materials"].split(",")
            x["state"] = "active"                              # taslak kendiliginden yayina cikar
        else:
            raise AssertionError((method, yol))
        if self.kayip == len(self.yazim):
            raise SystemExit("KESINTI (yazildi, cevap kayip)")
        return y({"listing_id": int(lid)})


def kur(**k):
    """Yeni sahte magaza + alinmis ve plana sabitlenmis yedek."""
    M.PLAN.clear()
    M.PLAN.update(copy.deepcopy(ASIL))
    for lid, P in M.PLAN["ilanlar"].items():
        P["eski_sha256"] = E.ozet(M.duz(eski_metin(lid)))
    kok = Path(tempfile.mkdtemp())
    (kok / "config").mkdir()
    (kok / "data/pod").mkdir(parents=True)
    (kok / "data/pod/tek_burc12_ids.csv").write_bytes((KOK_ASIL / "data/pod/tek_burc12_ids.csv").read_bytes())
    ayar(kok, [x for x, P in M.PLAN["ilanlar"].items() if P["tur"] == "poster"], ["4644713098"])
    M.KOK = kok
    s = Sahte(**k)
    E.requests.request = s.request
    rc, h = kos("yedek", "hepsi", "hepsi")
    assert rc == 0 and h is None and not s.yazim, (rc, h)
    for a in M.AILE:
        M.PLAN["yedek"][a]["sha256"] = hashlib.sha256(Path(CIKTI, f"YEDEK_{a}.json").read_bytes()).hexdigest()
    s.yedek, s.yedek_istek, s.istek = CIKTI, s.istek, []
    return s


def ayar(kok, acik, bos):
    Path(kok, "config/siparis_yeni.json").write_text(json.dumps(dict(tek_burc_acik=acik, tek_burc_bos_yazisiz=bos)))


CIKTI = ""


def kos(mod, aile, parti, *ek, s=None):
    global CIKTI
    CIKTI = tempfile.mkdtemp()
    E.TokenStore = Token
    try:
        return M.main(["--mod", mod, "--aile", aile, "--parti", parti, "--confirm", M.ONAY.get(mod, ""), "--yedek", s.yedek if s else "yok", "--out", CIKTI, *ek]), None
    except SystemExit as e:
        return 1, str(e.code)


def rapor():
    return json.loads(Path(CIKTI, "RAPOR.json").read_text())


def tamam(s, lid, eski=False):
    """Canli hal tam olarak hedefte mi: sahte magazanin kendisinden, aracin karsilastirmasi kullanilmadan."""
    P, x, z = M.PLAN["ilanlar"][lid], s.i[lid], Sahte.__new__(Sahte)
    k = {q["question_text"]: (q["max_allowed_characters"], html.unescape(q["instructions"] or "")) for q in x["_soru"]}
    if eski:
        z.__init__()
        ok = html.unescape(x["description"]) == eski_metin(lid) and x["materials"] in (z.i[lid]["materials"], *([["matte art paper"]] if lid == POSTER else [])) and [{a: b for a, b in q.items() if a in ("question_text", "max_allowed_characters")} for q in x["_soru"]] == [
            {a: b for a, b in q.items() if a in ("question_text", "max_allowed_characters")} for q in z.i[lid]["_soru"]]
    else:
        ok = html.unescape(x["description"]) == P["aciklama"] and (not P["malzeme"] or x["materials"] == P["malzeme"]) and all(k.get(b.get("yeni_ad") or a) == (b["sinir"] or 500, b["yonerge"]) and (not b.get("yeni_ad") or a not in k) for a, b in P["kutular"].items())
    if P["tur"] == "poster":
        boy = [p["property_values"][0]["values"][0] for p in s.inv[lid]["products"]]
        ok = ok and len(boy) == (84 if eski or not P["kaldir_boy"] else 78) and (html.escape('24×30"') in boy) == (eski or not P["kaldir_boy"])
        ok = ok and {(b["value_id"], b["image_id"]) for b in s.bag[lid]} == {(s.kim[(200, r)], int(lid) * 100 + 8 + n) for n, r in enumerate(RENK)}
    return ok


# --- plan: gercek icerik
I = ASIL["ilanlar"]
L_ = [x for a in M.AILE for p in ("deneme", "kalan") for x in ASIL["parti"][a][p]]
kontrol("plan: 102 ilan tam bir kez, aile basina 1 deneme", sorted(L_) == sorted(I) and len(set(L_)) == 102 and all(len(ASIL["parti"][a]["deneme"]) == 1 for a in M.AILE) and sum(P["aile"] == "takvim" for P in I.values()) == 78)
kontrol("plan: 11 posterde malzeme + 24x30, baska yerde yok", {x for x, P in I.items() if P["malzeme"] or P["kaldir_boy"]} == {x for x, P in I.items() if P["tur"] == "poster" and P["kod"] != "SCORPIO"} and all(P["malzeme"] in (None, ["matte art paper"]) for P in I.values()))
kontrol("plan: Basak-Basak kalan partinin ilk takvimi", I[ASIL["parti"]["takvim"]["kalan"][0]]["kod"] == "VIRGO_VIRGO")
bozuk = []
for lid_, P_ in I.items():
    try:
        M.metin_kapisi(P_, "1", lid_, dict(metin=P_["aciklama"], malzeme=P_["malzeme"] or [], soru=[dict(instructions=k["yonerge"]) for k in P_["kutular"].values()]))
    except SystemExit as e_:
        bozuk.append(str(e_.code))
    if any(len(k["yonerge"]) > 120 or not (k["sinir"] is None and k.get("yeni_ad") or 0 < (k["sinir"] or 0) <= 256) or len(k.get("yeni_ad") or "") > 45 for k in P_["kutular"].values()):
        bozuk.append(lid_)
kontrol(f"plan: 102 metin yasak ifade / uzun tire / cizim notu kapisindan geciyor {bozuk[:2]}", not bozuk)
# takvim: ornek dogum gunu ilk isim kutusunun burcunda, kutu adi metinle ayni, dijital oldugu ilk paragrafta (Serdar 31 Ara: kolay anlasilir)
AY_ = "January February March April May June July August September October November December".split()
SON_ = dict(CAPRICORN=(1, 19), AQUARIUS=(2, 18), PISCES=(3, 20), ARIES=(4, 19), TAURUS=(5, 20), GEMINI=(6, 20), CANCER=(7, 22), LEO=(8, 22), VIRGO=(9, 22), LIBRA=(10, 22), SCORPIO=(11, 21), SAGITTARIUS=(12, 21))


def takvim_hata(P):
    t, k = P["aciklama"], P["kutular"].get("Optional: City, Special Dates & Note") or {}
    b = re.findall(r"Example: ([A-Z][a-z]+) (\d+), Olivia's birthday\. September 22, our anniversary\.", t)
    burc = next((x for x, z in SON_.items() if len(b) == 1 and (AY_.index(b[0][0]) + 1, int(b[0][1])) <= z), "CAPRICORN")
    ilk, (x, y) = t.split("\n")[0], (z.capitalize() for z in P["kod"].split("_"))
    return ["ornek"] * (len(b) != 1 or t.count("birthday.") != 1 or burc != P["kod"].split("_")[0]) + ["kutu"] * (k.get("yeni_ad") != "City, Special Dates & Note" or '"City, Special Dates & Note"' not in t or "Optional: City" in t) + [
        "ilk"] * (not ilk.startswith(f"Printable {x} and {y} 2027 wall calendar") or "digital PDF" not in ilk or "No physical item will be sent." not in ilk) + ["onizleme"] * ("We do not send a preview for approval." not in t) + [
        "beyan"] * (t.split("\n\n")[-1] != E.AI_BEYAN_KISA["en"] or len(re.findall(r"\bAI\b", t)) != 1 or "hand-drawn" in t) + ["uzun"] * (len(t.split()) > 450)


tk_ = {x: takvim_hata(P_) for x, P_ in I.items() if P_["aile"] == "takvim"}
kontrol(f"takvim: 78 metinde ornek tarih burca uyuyor, kutu adi, dijital ve onizleme sozu yerinde {[x for x in tk_.items() if x[1]][:2]}", len(tk_) == 78 and not any(tk_.values()))
_p = copy.deepcopy(I["4644718607"])
_p["aciklama"] = _p["aciklama"].replace("May 4, Olivia", "June 4, Olivia").replace("digital PDF", "PDF")
kontrol("takvim: yanlis burc tarihi ve eksik dijital sozu yakalanir", takvim_hata(_p) == ["ornek", "ilk"])
_p = copy.deepcopy(I["4644718607"])
_p["aciklama"] = _p["aciklama"].replace(" We do not send a preview for approval.", "")
_p["kutular"]["Optional: City, Special Dates & Note"]["yeni_ad"] = "City " * 10
_q = copy.deepcopy(I["4644718607"])
_q["aciklama"] += " Thank you."
kontrol("takvim: sonda tek basina durmayan yapay zeka satiri yakalanir", takvim_hata(_q) == ["beyan"])
kontrol("takvim: yanlis kutu adi ve eksik onizleme sozu yakalanir", takvim_hata(_p) == ["kutu", "onizleme"])
try:
    M.yeni_soru(_p, [dict(question_text=x, question_type="text_input") for x in _p["kutular"]])
    kontrol("takvim: 45 karakteri asan kutu adi yazilmaz", False)
except SystemExit as e_:
    kontrol("takvim: 45 karakteri asan kutu adi yazilmaz", "yeni kutu adi uzun" in str(e_.code))
_y = ASIL["yedek"]["takvim"]
kontrol("takvim: plandaki yedek ya bos (yazim baslamaz) ya da kosu no + sha256", _y == dict(kosu=None, sha256=None) or bool(re.fullmatch(r"\d{9,}_\d+", str(_y["kosu"])) and re.fullmatch(r"[0-9a-f]{64}", str(_y["sha256"]))))
for ad_, d_ in (("uzun tire", "a \u2014 b"), ("yasak ifade", "giclee")):
    P_ = I[DIJITAL]
    try:
        M.metin_kapisi(P_, "1", DIJITAL, dict(metin=d_ + " " + P_["aciklama"], malzeme=[], soru=[]))
        kontrol(f"metin kapisi: {ad_} yakalanir", False)
    except SystemExit:
        kontrol(f"metin kapisi: {ad_} yakalanir", True)

# --- temiz akis
s = kur()
kontrol("yedek: yalniz okuma, 5 toplu + poster basina 2 istek", len(s.yedek_istek) == 5 + 24 + 2 and {m for m, _ in s.yedek_istek} == {"GET"})
rc, h = kos("prova", "hepsi", "hepsi", s=s)
kontrol("prova PASS, yazim yok", rc == 0 and h is None and not s.yazim and len(rapor()) == 102 and len(s.istek) == 31)
rc, h = kos("yaz", "hepsi", "deneme", s=s)
kontrol(f"deneme: yalniz iki ilan yazildi {h or ''}", rc == 0 and {re.search(r"listings/(\d+)", y)[1] for _, y in s.yazim} == {POSTER, *ASIL["parti"]["takvim"]["deneme"]} and tamam(s, POSTER) and tamam(s, ASIL["parti"]["takvim"]["deneme"][0]))
once, s.istek = len(s.yazim), []
rc, h = kos("yaz", "hepsi", "kalan", s=s)
kontrol(f"kalan 100 ilan yazildi {h or ''}", rc == 0 and all(tamam(s, x) for x in I) and all(x[1] == "PASS" for x in rapor()))
print(f"     kalan yazim: {len(s.istek)} istek; ilan basina en cok {max(x[2] for x in rapor())}")
kontrol("yayindaki durum, baslik, etiket, gorsel, film degismedi", all((x["state"], x["title"], len(x["images"]), len(x["videos"]), x["price"]["amount"]) == ("active", "Zodiac &amp; Gift", 13, 1, 3749) for x in s.i.values()))
rc, h = kos("kontrol", "hepsi", "hepsi", s=s)
kontrol("kontrol yeni PASS", rc == 0 and h is None)
kontrol("kontrol eski FAIL", kos("kontrol", "hepsi", "hepsi", "--hedef", "eski", s=s)[0] == 1)
n = len(s.yazim)
rc, h = kos("yaz", "hepsi", "kalan", s=s)
kontrol("ikinci kosu: hepsi zaten tamam, yazim yok", rc == 0 and len(s.yazim) == n and {x[1] for x in rapor()} == {"ZATEN TAMAM"})
rc, h = kos("geri", "hepsi", "hepsi", "--ilan", POSTER, s=s)
kontrol(f"geri: tek ilan yedege dondu {h or ''}", rc == 0 and tamam(s, POSTER, eski=True) and tamam(s, DIJITAL))
rc, h = kos("geri", "hepsi", "hepsi", s=s)
kontrol(f"geri: hepsi yedege dondu {h or ''}", rc == 0 and all(tamam(s, x, eski=True) for x in I))

# --- satilan adet korunur
s = kur()
def adetler(n=None):
    for p in s.inv[POSTER]["products"]:
        p["offerings"][0]["quantity"] = n or p["offerings"][0]["quantity"]
    return {p["offerings"][0]["quantity"] for p in s.inv[POSTER]["products"]}


adetler(998)
kontrol("satilan adet canlidaki gibi kalir", kos("yaz", "tekburc", "deneme", s=s)[0] == 0 and adetler() == {998})
adetler(997)
kontrol("yazimdan sonra satis: geri donus karisik adet gondermez", kos("geri", "tekburc", "deneme", s=s) == (0, None) and tamam(s, POSTER, eski=True) and adetler() == {997})

# --- yazimdan sonra baska degisiklik
s = kur()
kos("yaz", "hepsi", "deneme", s=s)
s.i[POSTER].update(title="January title", shop_section_id=6)
s.i[POSTER]["images"] = [dict(g, listing_image_id=g["listing_image_id"] + 50) for g in s.i[POSTER]["images"]]
yeni_bag = s.bag[POSTER] = [dict(b, image_id=b["image_id"] + 50) for b in s.bag[POSTER]]
for p_ in s.inv[POSTER]["products"]:
    p_["offerings"][0]["readiness_state_id"] = 77
kontrol("baska degisiklik olan bitmis ilan kalanlari durdurmaz", kos("yaz", "tekburc", "kalan", s=s) == (0, None))
kontrol("baska degisiklik geri donusu engellemez, o degisiklikler kalir", kos("geri", "hepsi", "hepsi", s=s) == (0, None) and s.i[POSTER]["title"] == "January title" and html.unescape(s.i[POSTER]["description"]) == eski_metin(POSTER)
        and len(s.inv[POSTER]["products"]) == 84 and {p["offerings"][0]["readiness_state_id"] for p in s.inv[POSTER]["products"]} == {77} and sorted(b["image_id"] for b in s.bag[POSTER]) == sorted(b["image_id"] for b in yeni_bag))
s = kur()
kos("yaz", "tekburc", "deneme", s=s)
s.sona = True
kontrol("Etsy geri eklenen boyu sona koyarsa ilan yarim kalmaz", kos("geri", "tekburc", "deneme", s=s) == (0, None) and len(s.bag[POSTER]) == 6)

KALAN = ASIL["parti"]["tekburc"]["kalan"]
ARIES = next(x for x in KALAN if I[x]["kod"] == "ARIES" and I[x]["tur"] == "poster")


def gorsel_degis(lid, bag=True):
    s.i[lid]["images"] = [dict(g, listing_image_id=g["listing_image_id"] + 50) for g in s.i[lid]["images"]]
    s.bag[lid] = [dict(b, image_id=b["image_id"] + 50) for b in s.bag[lid]] if bag else []


for ad_, boz_ in (("gorsel + bag", lambda: gorsel_degis(ARIES)), ("fiyat", lambda: s.inv[ARIES]["products"][2]["offerings"][0].update(price=dict(amount=100, divisor=100))), ("hazirlik", lambda: [p["offerings"][0].update(readiness_state_id=8) for p in s.inv[ARIES]["products"]])):
    s = kur()
    kos("yaz", "tekburc", "deneme", s=s)
    kos("yaz", "tekburc", "kalan", "--ilan", ARIES, s=s)
    assert tamam(s, ARIES)
    boz_()
    kontrol(f"kalan partide bitmis posterin {ad_} degisikligi arkadakileri durdurmaz", kos("yaz", "tekburc", "kalan", s=s) == (0, None) and all(tamam(s, x) for x in KALAN if x != ARIES))
s = kur()
kos("yaz", "tekburc", "deneme", s=s)
gorsel_degis(POSTER)
s.kayip = len(s.yazim) + 2                                 # kutu, envanter: baglar dustu, kosu kesildi
kos("geri", "tekburc", "deneme", s=s)
s.kayip = None
once_bag = json.loads(Path(CIKTI, "ONCE", f"{POSTER}.json").read_text())["bag"]
kontrol("geri yarida kesilip renk baglari kaybolursa sessizce PASS denmez, eski baglar ciktida durur", all(kos("geri", "tekburc", "deneme", s=s)[0] == 1 and "RENK BAGI EKSIK" in str(rapor()) for _ in (1, 2)) and set(once_bag) == set(RENK)
        and html.unescape(s.i[POSTER]["description"]) == eski_metin(POSTER))
s = kur()
kos("yaz", "tekburc", "deneme", s=s)
s.yazim = []
s.inv[POSTER]["readiness_state_on_property"] = [513]
kontrol("geri: hazirlik boya gore ayrildiysa ezilmez, hicbir sey yazilmaz", "elle bakilmali" in str(kos("geri", "tekburc", "deneme", s=s)[1]) and not s.yazim)
s, TK = kur(), ASIL["parti"]["takvim"]["deneme"][0]
s.kayip = 1
kos("yaz", "takvim", "deneme", s=s)                        # kutu yazildi, metin yazilmadi
s.kayip, s.toplu_bayat = None, True
kontrol("yarim takvimde bayat toplu okuma 'tamam' dedirtmez", kos("kontrol", "takvim", "deneme", "--hedef", "eski", s=s)[0] == 1 and kos("geri", "takvim", "deneme", s=s)[0] == 0 and tamam(s, TK, eski=True))
s = kur()
asil_b, sayac = s.request, [0]


def bayat_bag(method, url, **k):
    """Envanter yazimindan sonraki ilk renk bagi okumasi eski gelir."""
    eski_b = copy.deepcopy(s.bag[POSTER]) if method == "PUT" else None
    c = asil_b(method, url, **k)
    if method == "PUT":
        sayac[0] = eski_b
    elif method == "GET" and "variation-images" in url and sayac[0]:
        c, sayac[0] = Yanit(dict(results=sayac[0]), s.kota), 0
    return c


E.requests.request = bayat_bag
rc, h = kos("yaz", "tekburc", "deneme", s=s)
kontrol("renk bagi okumasi bayat gelirse PASS denmez", rc == 1 and "renk_bagi" in str(rapor()))
kontrol("  yeniden kosu baglari tamamlar", kos("yaz", "tekburc", "deneme", s=s)[0] == 0 and tamam(s, POSTER))

# --- dil kaydi ve deneme kapisi
s = kur()
rc, h = kos("yaz", "hepsi", "kalan", s=s)
kontrol("deneme yazilmadan kalan yazilmaz", rc == 1 and "once deneme" in str(h) and not s.yazim)
s.ayna = "old mirror"
rc, h = kos("yaz", "takvim", "deneme", s=s)
kontrol("dil kaydi eski kalirsa raporda yazar", rc == 0 and rapor()[0][-1] == "dil kaydi henuz eski")
n = len(s.yazim)
kontrol("  kontrol kirmizi, kalan yazilmaz", kos("kontrol", "takvim", "deneme", s=s)[0] == 1 and "dil_kaydi" in str(rapor()) and kos("yaz", "takvim", "kalan", s=s)[0] == 1 and len(s.yazim) == n)

# --- kesinti: her yazim adiminda, iki tur (istek gitmedi / yazildi ama cevap yok); yeniden kosunca tamamlanir, geri de calisir
for tur in ("kes", "kayip"):
    for yon in ("yaz", "geri"):
        son = []
        for adim in range(1, 6):
            s = kur()
            if yon == "geri":
                assert kos("yaz", "hepsi", "deneme", s=s)[0] == 0
            setattr(s, tur, len(s.yazim) + adim)
            rc, h = kos(yon, "hepsi", "deneme", s=s)
            r1 = rc == 1 and "KESINTI" in str(h) and "DURDU" in rapor()[-1][1]
            s.kes = s.kayip = None
            r2 = kos(yon, "hepsi", "deneme", s=s)[0] == 0 and all(tamam(s, x, eski=yon == "geri") for x in (POSTER, ASIL["parti"]["takvim"]["deneme"][0]))
            s2 = kos("geri" if yon == "yaz" else "yaz", "hepsi", "deneme", s=s)[0] == 0 and all(tamam(s, x, eski=yon == "yaz") for x in (POSTER, ASIL["parti"]["takvim"]["deneme"][0]))
            son.append(r1 and r2 and s2)
        kontrol(f"kesinti {tur} / {yon}: 5 adimin hepsinde toparlanir {son}", all(son))
s = kur()
s.kayip = 2
kos("yaz", "tekburc", "deneme", s=s)
s.kayip = None
kontrol("yarida kalan ilan dogrudan yedege doner", kos("geri", "tekburc", "deneme", s=s)[0] == 0 and tamam(s, POSTER, eski=True))

# --- bayat okuma, renk bagi, ret
s = kur()
s.bayat = 2
kontrol("bayat okuma beklenir", kos("yaz", "hepsi", "deneme", s=s)[0] == 0)
s = kur()
s.toplu_bayat = True
kontrol("toplu okuma hic yenilenmezse tek ilan okumasi dogrular", kos("yaz", "takvim", "deneme", s=s)[0] == 0)
kontrol("  bayat toplu okuma kontrolu ve geri donusu yaniltmaz", kos("kontrol", "takvim", "deneme", "--hedef", "eski", s=s)[0] == 1 and kos("geri", "takvim", "deneme", s=s)[0] == 0 and rapor()[0][1] != "ZATEN TAMAM")
s = kur()
s._eski[ASIL["parti"]["takvim"]["deneme"][0]] = [99, s.ilan(ASIL["parti"]["takvim"]["deneme"][0], True)]
s.i[ASIL["parti"]["takvim"]["deneme"][0]]["state"] = "draft"
rc, h = kos("yaz", "takvim", "deneme", s=s)
kontrol("toplu okuma bayat 'active' derken ilan taslaksa yazilmaz", rc == 1 and not s.yazim and "yayinda degil" in str(h))
s = kur()
s.bag_dusur = False
n = len(s.yazim)
kontrol("renk bagi dusmediyse yeniden yazilmaz", kos("yaz", "tekburc", "deneme", s=s)[0] == 0 and not any("variation" in y for _, y in s.yazim))
s = kur()
kos("yaz", "hepsi", "deneme", s=s)
s.yazim, s.ret = [], ("POST", "/personalization")
rc, h = kos("yaz", "hepsi", "kalan", s=s)
kontrol("Etsy kutuyu reddederse durur, metin degismez, ikinci ilana gecilmez", rc == 1 and not any(m == "PATCH" for m, _ in s.yazim) and len({y for _, y in s.yazim}) == 1)
s = kur()
kos("yaz", "takvim", "deneme", s=s)
asil = s.request


def yutan(method, url, **k):
    """Etsy 200 der ama aciklamayi degistirmez."""
    if method == "PATCH":
        s.yazim.append((method, url))
        return Yanit({}, s.kota)
    return asil(method, url, **k)


E.requests.request = yutan
rc, h = kos("yaz", "takvim", "kalan", s=s)
kontrol("geri okuma tutmazsa FAIL ve durur", rc == 1 and len(rapor()) == 1 and "aciklama" in rapor()[0][1])


# --- hicbir sey yazmadan durma
def durur(ad, boz, aile="tekburc", parti="deneme", mod="yaz", soz="", ek=()):
    s = kur()
    if parti == "kalan":
        assert kos("yaz", aile, "deneme", s=s)[0] == 0
        s.yazim = []
    boz(s)
    rc, h = kos(mod, aile, parti, *ek, s=s)
    kontrol(f"durur: {ad}", rc == 1 and not s.yazim and soz in str(h or (rapor() if Path(CIKTI, "RAPOR.json").is_file() else "")))


X = POSTER
durur("canli aciklama baska", lambda s: s.i[X].update(description="Someone edited"), soz="yedekten farkli")
durur("canli baslik baska", lambda s: s.i[X].update(title="New"), soz="alan.title")
durur("canli fiyat baska", lambda s: s.inv[X]["products"][3]["offerings"][0].update(price=dict(amount=1, divisor=100)), soz="secenek")
durur("hazirlik tanimi baska (90 poster suresi yedekten sonra degistiyse)", lambda s: s.inv[X]["products"][3]["offerings"][0].update(readiness_state_id=5), soz="secenek")
durur("renk bagi baska", lambda s: s.bag[X][0].update(image_id=1), soz="renk_bagi")
durur("gorsel degismis", lambda s: s.i[X]["images"][0].update(listing_image_id=1), soz="gorsel")
durur("film degismis", lambda s: s.i[X].update(videos=[]), soz="film")
durur("kutu baska", lambda s: s.i[X]["_soru"][1].update(max_allowed_characters=40), soz="kutu")
durur("taslaga cekilmis", lambda s: s.i[X].update(state="draft"), soz="yayinda degil")
s = kur()
kos("yaz", "tekburc", "deneme", s=s)
s.yazim = []
s.i[X]["state"] = "draft"
rc, h = kos("geri", "tekburc", "deneme", s=s)
kontrol("durur: taslakta geri alma da yok", rc == 1 and not s.yazim and "yayinda degil" in str(h))
durur("ceviri gelmis", lambda s: s.i[X]["_cev"].update(de=dict(title="x", description="y")), soz="ceviri")
s = kur()
s.i[X]["_cev"].update(de=dict(title="x", description="y"))
kos("yedek", "tekburc", "hepsi")
M.PLAN["yedek"]["tekburc"]["sha256"], s.yedek = hashlib.sha256(Path(CIKTI, "YEDEK_tekburc.json").read_bytes()).hexdigest(), CIKTI
rc, h = kos("yaz", "tekburc", "deneme", s=s)
kontrol("durur: ceviri yedekte de var", rc == 1 and not s.yazim and "celisir" in str(h))
durur("yedekten sonra malzeme baska", lambda s: s.i[X].update(materials=["paper"]), soz="malzeme")
durur("envanter ayari baska", lambda s: s.inv[X].update(price_on_property=[513, 200]), soz="envanter_alan")
durur("kutu adi beklenen degil", lambda s: s.i[X]["_soru"][1].update(question_text="Name"), soz="beklenen tekburc")
durur("takvimde son kutunun adi baska", lambda s: s.i[ASIL["parti"]["takvim"]["deneme"][0]]["_soru"][3].update(question_text="City"), aile="takvim", soz="beklenen takvim")
durur("dijital sanilan ilan fiziksel", lambda s: s.i[ASIL["parti"]["takvim"]["deneme"][0]].update(listing_type="physical"), aile="takvim", soz="beklenen takvim")
durur("toplu okumada ilan eksik", lambda s: s.i.pop(X), soz="beklenen ilanlari vermedi")
durur("planlanan kutu ilanda yok", lambda s: M.PLAN["ilanlar"][X]["kutular"].update({"Baska": dict(sinir=5, yonerge="x")}), soz="planlanan kutu")
durur("yedek tek ilan icin alinmaz", lambda s: None, mod="yedek", soz="tamami icin")
durur("geri: yedekte olmayan secenek", lambda s: s.inv[X]["products"].append(s._urun("B9", RENK[0], 5, "")), mod="geri", soz="yedekte olmayan secenek")
s = kur()
s.inv[X]["products"].pop()
rc, h = kos("yedek", "tekburc", "hepsi")
kontrol("yedek: 14 boy x 6 renk degilse durur", rc == 1 and "14 boy" in str(h))
asil_ilan, s = Sahte.ilan, kur()
Sahte.ilan = lambda self, lid, toplu: {k: v for k, v in asil_ilan(self, lid, toplu).items() if k != "translations"}
rc, h = kos("yedek", "tekburc", "hepsi")
Sahte.ilan = asil_ilan
kontrol("toplu okuma alani eksikse durur", rc == 1 and "eksik alan" in str(h))
s, saat = kur(), [0]
asil_saat, M.time.time = M.time.time, lambda: saat.__setitem__(0, saat[0] + 100) or saat[0]
asil_y = s.request


def cek(method, url, **k):
    """Kutu yazimindan sonra ilan taslaga cekilir."""
    c = asil_y(method, url, **k)
    if method == "POST" and "personalization" in url:
        s.i[X]["state"] = "draft"
    return c


E.requests.request = cek
rc, h = kos("yaz", "tekburc", "deneme", s=s)
M.time.time = asil_saat
kontrol("yazim uzun surduyse aciklamadan once durum yeniden okunur", rc == 1 and "artik yayinda degil" in str(h) and s.i[X]["state"] == "draft")
durur("siparis yolu kapali poster", lambda s: ayar(M.KOK, [AKREP], []), soz="siparis yolu kapali")
durur("siparis sistemi bos kutuyu yazisiz sayiyor", lambda s: ayar(M.KOK, True, True), soz="yazisiz")
durur("partideki SON ilan bozuksa ilkine de yazilmaz", lambda s: s.i[ASIL["parti"]["takvim"]["kalan"][-1]].update(title="New"), aile="takvim", parti="kalan", soz="yedekten farkli")
durur("kota yetmez", lambda s: setattr(s, "kota", 35), soz="KOTA YETMEDI")
durur("yedek ozeti planda yok", lambda s: M.PLAN["yedek"]["tekburc"].update(sha256=""), soz="sabitlenen")
durur("yedek dosyasi degismis", lambda s: Path(s.yedek, "YEDEK_tekburc.json").write_text("{}"), soz="sabitlenen")
durur("plan baska metne dayaniyor", lambda s: M.PLAN["ilanlar"][X].update(eski_sha256="0"), soz="dayandigi metin")
durur("deneme ve kalan tek kosuda yazilmaz", lambda s: None, parti="hepsi", soz="once deneme")
durur("onay sozcugu yok", lambda s: None, ek=("--confirm", ""), soz="METIN_CANLI gerekli")
s = kur()
kos("yaz", "takvim", "deneme", s=s)
s.kota = 40
rc, h = kos("yaz", "takvim", "kalan", s=s)
kontrol("kota biterse ilan yarim kalmaz, kalan sonra surer", rc == 1 and "KOTA YETMEDI" in rapor()[-1][1] and all(tamam(s, x) or tamam(s, x, eski=True) for x in I) and s.kota >= 10)
s.kota = 5000
kontrol("  kota gelince kaldigi yerden tamamlar", kos("yaz", "takvim", "kalan", s=s)[0] == 0 and all(tamam(s, x) for x in ASIL["parti"]["takvim"]["kalan"]))
s = kur()
s.i[X]["description"] = "PLAN DISI"
kontrol("yedek: canli metin planin dayandigi metin degilse kirmizi", kos("yedek", "tekburc", "hepsi")[0] == 1)

# --- izin listesi
api = M.Istemci(Token())


def yasak(m, yol, veri=None, izin=True):
    api.izinli = (m, yol, veri) if izin else None
    try:
        api._izin(m, yol, veri)
    except SystemExit as e:
        return str(e.code).startswith("YASAK")
    return False


kur()
api.lid, Y1 = X, f"/shops/1/listings/{X}"
kontrol("izin: aciklama gecer; durum, baslik, fiyat, gorsel, film, silme, yeni ilan, baska ilan gecmez", not yasak("PATCH", Y1, {"description": "a"}) and all((
    yasak("PATCH", Y1, {"description": "a", "state": "active"}), yasak("PATCH", Y1, {"title": "a"}), yasak("PATCH", Y1, {}), yasak("POST", Y1 + "/images"), yasak("POST", Y1 + "/videos"), yasak("DELETE", Y1 + "/images/5"),
    yasak("DELETE", f"/listings/{X}"), yasak("POST", "/shops/1/listings"), yasak("PATCH", "/shops/1/listings/4570226386", {"description": "a"}), yasak("PATCH", Y1, {"description": "a"}, izin=False), yasak("PUT", Y1 + "/translations/de", {}))))
api.lid = "4570226386"
kontrol("izin: plan disi ilan islenemez", yasak("PATCH", "/shops/1/listings/4570226386", {"description": "a"}))

# --- is akisi
import u2_env_koruma as EK  # noqa: E402
W = "(inputs.mod == 'yaz' && inputs.confirm == 'METIN_CANLI') || (inputs.mod == 'geri' && inputs.confirm == 'METIN_GERI')"
YML = (KOK_ASIL / ".github/workflows/ilan-metin-toplu.yml").read_text(encoding="utf-8")


def kapili(t):
    kapi = EK.kapi_job_metni(W, "@@").split("@@")[1].split("\n", 1)[1]
    return (kapi in t and EK.KAPI_BAGLANTI.format(kif=EK.kapili_if(W)) in t and "    steps:\n" + EK.onay_sonucu_metni(W) in t and len(re.findall(r"^  [a-z-]+:\n", t.split("\njobs:\n")[1], re.M)) == 2
            and t.index("kilit_bekle.py") < t.index("TEMP/ETSY_TOKEN.json") < t.index("secrets.ETSY_API_KEY"))


kontrol("is akisi: kapi sablonu birebir, kilit tokendan once", kapili(YML))
kontrol("is akisi: bozuk kapi yakalanir", not any(kapili(YML.replace(a_, b_, 1)) for a_, b_ in (("    environment: serdar-yayin\n", ""), ("    needs: serdar-onay\n", ""), ('[ "$REF" = "refs/heads/main" ]', "true"), ("METIN_GERI')", "X')"))))

print(f"\n{'FAIL ' + str(HATA) if HATA else 'TUMU PASS'}")
sys.exit(1 if HATA else 0)
