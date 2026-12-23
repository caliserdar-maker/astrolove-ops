#!/usr/bin/env python3
"""dijital77 testleri: SAHTE Etsy (requests.request / post / get taklit), ag YOK, sir YOK. Cikis kodu 0 = hepsi PASS.
A kuru kosu (77 satir, baslik <= 140, ARTWORK NOTE, yasak ifade yok)  B kisisellestirme semasi  C kilit izin listesi (yasak yazimlar)
D kota kapisi  E tek ilan akisi (sahte sunucu: yalniz izinli uclar, taslak kalir, ceviri yok)  F geri okuma FAIL'inde DUR
G mutasyonlar: kapi / kilit / ARTWORK kontrolu kaldirilinca ilgili test KIRILMALI (FAIL veremeyen test sayilmaz)."""
import json
import os
import re
import socket
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import requests  # noqa: E402
import etsy_common as E  # noqa: E402
import dijital77 as D  # noqa: E402

# TEST AGI (CLAUDE.md, 9 Kas): ag bastan kapali; gercek baglanti denemesi testi FAIL eder
def _ag_yok(*a, **kw):
    raise AssertionError("TEST AGI: gercek ag baglantisi denendi")


socket.socket.connect = _ag_yok
socket.create_connection = _ag_yok

sonuc = []


def k(ad, kosul, d=""):
    sonuc.append(bool(kosul)); print(("PASS " if kosul else "FAIL ") + ad + (f" | {d}" if d else ""))


class Yanit:
    def __init__(self, j, kod=200, rem="500"):
        self._j, self.status_code, self.headers, self.text = j, kod, {"x-remaining-today": rem}, json.dumps(j)

    def json(self):
        return self._j


class Sunucu:
    """Sahte Etsy: istek kaydi; disaridan baska uc gelirse test FAIL (ag kapali taklidi)."""
    def __init__(self, bozuk_baslik=False, rem=500, create_500=False, eksik_gorsel=False, draft_baslik=None, gorsel_500=False, kisisel_bozuk=False):
        self.log, self.bozuk, self.rem = [], bozuk_baslik, rem
        self.create_500, self.eksik_gorsel, self.draft_baslik, self.gorsel_500 = create_500, eksik_gorsel, draft_baslik, gorsel_500
        self.kisisel_bozuk = kisisel_bozuk
        self.taslak = {}
        self.fiz = {"listing_id": 4570110121, "state": "active", "taxonomy_id": 1234, "materials": ["matte paper"],
                    "tags": [f"tag {i}" for i in range(13)],
                    "images": [{"listing_image_id": 900 + i, "rank": i, "url_fullxfull": f"https://i.etsystatic.com/{i}.jpg", "alt_text": f"alt {i}"}
                               for i in range(1, 11)],
                    "videos": [{"video_url": "https://i.etsystatic.com/v.mp4"}]}

    def istek(self, method, url, params=None, data=None, json=None, headers=None, timeout=None, files=None):
        yol = url.split("/v3/application", 1)[1]
        self.log.append((method, yol, data if data is not None else json))
        m = method.upper()
        r = lambda j, kod=200: Yanit(j, kod, str(self.rem))
        if m == "GET" and yol == "/listings/4570110121":
            return r(self.fiz)
        if m == "GET" and yol.endswith("/properties") and "4570110121" in yol:
            return r({"results": [{"property_id": 200, "value_ids": [1], "values": ["Unframed"]},
                                  {"property_id": 201, "value_ids": [2, 3], "values": ["Valentine's Day", "Birthday"], "scale_id": 5}]})
        if m == "GET" and yol.endswith("/sections"):
            return r({"results": [{"title": "Zodiac Couple Printable", "shop_section_id": 77}]})
        if m == "GET" and yol.endswith("/listings") or (m == "GET" and "/listings?" in yol):
            return r({"results": [{"title": self.draft_baslik}] if self.draft_baslik else []})
        if m == "POST" and re.fullmatch(r"/shops/\d+/listings", yol):
            self.taslak = dict(data, listing_id=999, state="draft")
            if self.create_500:
                return r({"error": "boom"}, 500)
            return r({"listing_id": 999}, 201)
        if m == "GET" and yol == "/listings/999":
            L = dict(self.taslak)
            L.update(tags=self.taslak["tags"].split(","), is_supply=False, should_auto_renew=True,
                     price={"amount": 990, "divisor": 100}, shop_section_id=77, listing_type="download", when_made="made_to_order",
                     quantity=int(self.taslak["quantity"]), return_policy_id=int(self.taslak.get("return_policy_id", 0)), materials=[], production_partners=[],
                     images=[{}] * (9 if self.eksik_gorsel else 10), videos=[{}])
            if self.bozuk:
                L["who_made"] = "someone_else"
            return r(L)
        if m == "GET" and yol == "/listings/999/personalization":
            qs = D.kisisel_sorular()
            if self.kisisel_bozuk:
                qs = qs[1:] + qs[:1]          # sira bozuk
            return r({"personalization_questions": qs})
        if m == "POST" and self.gorsel_500 and yol.endswith("/listings/999/images"):
            return r({"error": "boom"}, 500)
        if m in ("POST", "PUT") and re.search(r"/listings/999/(images|videos|personalization|properties/\d+)", yol):
            return r({}, 201)
        raise AssertionError(f"beklenmeyen uc: {m} {yol}")


class Depo:
    access_token, api_key_header = "t", "k"

    def refresh(self):
        pass

    def needs_refresh(self):
        return False


def api_kur(sun):
    a = D.Kilitli(Depo()); a.pace = 0
    E.requests.request = lambda method, url, **kw: sun.istek(method, url, **kw)
    E.requests.post = lambda url, **kw: sun.istek("POST", url, **kw)
    requests.get = lambda url, **kw: type("R", (), {"content": b"x", "raise_for_status": lambda s: None})()
    return a


def tek_kos(sun, mod=D):
    a = api_kur(sun)
    a.remaining = 500
    return mod.tek(a, "55", "4570110121", dict(mod.AYAR_VARSAYILAN), False), a


def calisir(f):
    try:
        f(); return "gecti"
    except SystemExit as e:
        return "DUR:" + str(e)[:60]


# ------------------------------------------------------------------ A kuru
with tempfile.TemporaryDirectory() as t:
    o = D.kuru(Path(t) / "k.json")
    rows = json.loads((Path(t) / "k.json").read_text())["ilanlar"]
k("A1 77 satir, benzersiz fiziksel id, pilot (ARIES_TAURUS) yok", o["satir"] == 77 and len({r["fiziksel_id"] for r in rows}) == 77
  and not any(r["fiziksel_id"] == D.PILOT_FIZ or r["cift"] == "ARIES_TAURUS" for r in rows))
k("A2 baslik <= 140 ve benzersiz", all(r["baslik_uzunluk"] <= 140 for r in rows) and len({r["baslik"] for r in rows}) == 77)
b, _ = D.baslik("Aries", "Taurus")
k("A3 pilot basligi birebir", b == "Aries and Taurus Couple Wall Art Digital File, Personalized Zodiac Printable, Aries Gift, Taurus Gift, Anniversary Gift, Two Names", b)
b2, _ = D.baslik("Leo", "Leo")
k("A4 ayni burc tekil bicim", b2.startswith("Leo Couple Wall Art") and "Leo and Leo" not in b2 and b2.count("Leo Gift") == 1, b2)
d = D.aciklama("Aries", "Taurus"); d2 = D.aciklama("Leo", "Leo")
with E.artwork_kabul():
    a5 = E.beyan_var(d, "en")
k("A5 aciklama: ARTWORK NOTE var (baglamda gecer, baglamsiz beyan SAYILMAZ), AI cumlesi YOK", a5 and not E.beyan_var(d, "en") and "AI tools" not in d and "We use AI" not in d)
k("A6 yasak ifade yok (premium / long-lasting / Hahnemuhle / Prodigi / giclee / cotton / uzun tire)",
  not re.search(r"premium|long-lasting|long lasting|Hahnemuhle|Prodigi|giclee|cotton|museum|[—–]", d + d2, re.I))
k("A7 ayni burc aciklama: 'A meaningful Leo gift for'", "A meaningful Leo gift for birthdays" in d2 and "Leo and Leo" not in d2)
k("A8 pilot aciklamasi: 'Aries gift or Taurus gift' + sablon basi", "A meaningful Aries gift or Taurus gift for birthdays" in d
  and d.startswith("Personalized Aries and Taurus couple wall art as a digital file:"))
k("A9 istek tahmini: 27 (gorsel yukle) / 17 (gorsel bagla), nitelik sayisi tahmini degisir, toplam = 77 x 27", D.istek_tahmini()["toplam"] == 27 and D.istek_tahmini(True)["toplam"] == 17
  and D.istek_tahmini(False, True, 12)["toplam"] == 31 and o["toplam_istek_tahmini"] == 77 * 27)

# ------------------------------------------------------------------ B kisisellestirme
q = D.kisisel_sorular()
k("B1 5 soru PILOT SIRASI (Color, Size, Left name, Right name, Your message), hepsi zorunlu, metin max 11/11/35, pilot talimat metinleri",
  [x["question_text"] for x in q] == ["Color", "Size", "Left name", "Right name", "Your message"] and all(x["required"] for x in q)
  and [x.get("max_allowed_characters") for x in q[2:]] == [11, 11, 35]
  and q[2]["instructions"] == q[3]["instructions"] == "Up to 11 letters. Printed in capitals."
  and q[4]["instructions"] == "Up to 35 characters, including spaces. Printed as you type it. No emoji.")
k("B2 dropdown: Color 5 + Size 14 secenek, instructions yok, secenek adi <= 20",
  [len(x["options"]) for x in q[:2]] == [5, 14] and all("instructions" not in x for x in q[:2]) and all(len(o["label"]) <= 20 for x in q[:2] for o in x["options"]))

# ------------------------------------------------------------------ C kilit
a = D.Kilitli(Depo()); a.lid = "999"
PERS = "/shops/55/listings/999/personalization?supports_multiple_personalization_questions=true"
iz = lambda m, p, **kw: calisir(lambda: a._izin(m, p, **kw))
k("C1 izinli: images / videos / personalization(?supports...) / properties", all(iz(m, p) == "gecti" for m, p in (
    ("POST", "/shops/55/listings/999/images"), ("POST", "/shops/55/listings/999/videos"), ("POST", PERS),
    ("PUT", "/shops/55/listings/999/properties/200"))))
k("C2 YASAK: ceviri (translations) yazimi", iz("PUT", "/listings/999/translations/ru").startswith("DUR") and iz("POST", "/shops/55/listings/999/translations/de").startswith("DUR"))
k("C3 YASAK: parametresiz personalization (409 riski) ve baska ilanin yazimi", iz("POST", "/shops/55/listings/999/personalization").startswith("DUR")
  and iz("PUT", "/shops/55/listings/4570110121/properties/200").startswith("DUR") and iz("POST", "/shops/55/listings/4570110121/images").startswith("DUR"))
k("C4 YASAK: pilot dijital / fiziksel", all(iz("POST", f"/shops/55/listings/{i}/images").startswith("DUR") for i in (D.PILOT_DIJ, D.PILOT_FIZ)))
k("C5 YASAK: DELETE, olusturma izni yokken createDraft", iz("DELETE", "/shops/55/listings/999").startswith("DUR") and iz("POST", "/shops/55/listings").startswith("DUR"))
k("C6 YASAK: PATCH state=active (onay yok), gecer: acil state=inactive", iz("PATCH", "/shops/55/listings/999", data={"state": "active"}).startswith("DUR")
  and iz("PATCH", "/shops/55/listings/999", data={"state": "inactive"}) == "gecti" and iz("PATCH", "/shops/55/listings/999", data={"title": "x"}).startswith("DUR"))
a.etkinlestir_id = "999"; os.environ.pop("DIJITAL77_ETKINLESTIR_ONAY", None)
c7a = iz("PATCH", "/shops/55/listings/999", data={"state": "active"})
os.environ["DIJITAL77_ETKINLESTIR_ONAY"] = "999"
c7b = iz("PATCH", "/shops/55/listings/999", data={"state": "active"}); os.environ.pop("DIJITAL77_ETKINLESTIR_ONAY")
k("C7 etkinlestirme: bayrak tek basina yetmez, ortam onayi (taslak id) ile gecer", c7a.startswith("DUR") and c7b == "gecti")
a.olustur_izni = True
k("C8 olustur_izni ile createDraft gecer, baska POST yolu hala yasak", iz("POST", "/shops/55/listings") == "gecti" and iz("POST", "/shops/55/listings/4570110121").startswith("DUR"))

# ------------------------------------------------------------------ D kota
a2 = D.Kilitli(Depo()); a2.remaining = None
k("D1 kalan bilinmiyor -> DUR", calisir(lambda: D.kota_kapisi(a2, 25)).startswith("DUR"))
a2.remaining = 34
k("D2 kalan 34 < 25 + 10 -> DUR", calisir(lambda: D.kota_kapisi(a2, 25)).startswith("DUR"))
a2.remaining = 35
k("D3 kalan 35 >= 25 + 10 -> gecer", calisir(lambda: D.kota_kapisi(a2, 25)) == "gecti")

# ------------------------------------------------------------------ E tek ilan akisi
sun = Sunucu()
lid, api = tek_kos(sun)
yaz = [(m, p) for m, p, _ in sun.log if m != "GET"]
k("E1 taslak 999 olustu; state draft kaldi; PATCH yok", lid == "999" and not any(m == "PATCH" for m, _ in yaz))
k("E2 yazimlar yalniz izinli uclar (1 create + 10 gorsel + 1 video + 1 kisisel + 2 nitelik)", len(yaz) == 15
  and sum("/images" in p for _, p in yaz) == 10 and sum(p.endswith("/videos") for _, p in yaz) == 1
  and sum("personalization?supports_multiple_personalization_questions=true" in p for _, p in yaz) == 1 and sum("/properties/" in p for _, p in yaz) == 2)
k("E3b createDraft govdesinde materials YOK (pilot dijital ilanda bos; fizikselin 'matte paper' kopyalanmaz)", "materials" not in next(x[2] for x in sun.log if x[0] == "POST" and x[1].endswith("/listings")) and sun.fiz["materials"])
k("E3 ceviri ucu hic cagrilmadi", not any("translations" in x[1] for x in sun.log))
gv = sun.taslak
k("E4 createDraft: type=download, who_made=i_did, is_supply=false, auto_renew, bolum 77, fiyat 9.90, 13 etiket fizikselden",
  gv["type"] == "download" and gv["who_made"] == "i_did" and gv["is_supply"] == "false" and gv["should_auto_renew"] == "true"
  and gv["shop_section_id"] == 77 and gv["price"] == "9.90" and gv["tags"].split(",") == sun.fiz["tags"] and "state" not in next(x[2] for x in sun.log if x[0] == "POST" and x[1].endswith("/listings")))
with E.artwork_kabul():
    e5 = E.beyan_var(gv["description"], "en")
k("E5 aciklama ARTWORK NOTE'lu (kapi gecti), baslik 140 icinde", e5 and len(gv["title"]) <= 140)
k("E6 gorsel alt metni fizikselden kopyalandi", any(m == "POST" and p.endswith("/images") and (d_ or {}).get("alt_text", "").startswith("alt ") for m, p, d_ in sun.log))
k("E7 son istek geri okuma (GET)", sun.log[-1][0] == "GET")
sun_b = Sunucu(); a_b = api_kur(sun_b); a_b.remaining = 500
D.tek(a_b, "55", "4570110121", dict(D.AYAR_VARSAYILAN), True)
k("E8 --gorsel-bagla: gorsel yuklenmez, image_ids 10 id ile gider", len(sun_b.taslak["image_ids"].split(",")) == 10
  and not any(m == "POST" and p.endswith("/images") for m, p, _ in sun_b.log))

# ------------------------------------------------------------------ F geri okuma FAIL
sun_f = Sunucu(bozuk_baslik=True)
k("F1 geri okumada who_made yanlis -> DUR", calisir(lambda: tek_kos(sun_f)).startswith("DUR:DUR: geri okuma FAIL"))
sun_q = Sunucu(rem=30)
a_q = api_kur(sun_q)
r_q = calisir(lambda: D.tek(a_q, "55", "4570110121", dict(D.AYAR_VARSAYILAN), False))
k("F2 kalan 30 (< 35): ilan baslamaz, yazma 0", r_q.startswith("DUR") and not any(m != "GET" for m, _, _ in sun_q.log), r_q)

# ------------------------------------------------------------------ G mutasyon (kaynak metni degisir, test KIRILMALI)
src = (HERE / "dijital77.py").read_text(encoding="utf-8")


def mut_modul(ad, eski, yeni):
    assert eski in src, f"mutasyon hedefi yok: {ad}"
    mod = type(sys)("dijital77_mut"); mod.__file__ = str(HERE / "dijital77.py")
    exec(compile(src.replace(eski, yeni, 1), "dijital77_mut", "exec"), mod.__dict__)
    return mod


m1 = mut_modul("kota kapisi yok", "    kota_kapisi(api, istek_tahmini(gorsel_bagla, bool(video), len(props), len(fiz.get(\"images\") or []) or GORSEL_SAYISI)[\"toplam\"])\n", "")
sun_m = Sunucu(rem=30); a_m = api_kur(sun_m)
r_m = calisir(lambda: m1.tek(a_m, "55", "4570110121", dict(m1.AYAR_VARSAYILAN), False))
k("G1 MUTASYON kota kapisi kaldirildi: dusuk kotada yazim BASLAR (test r_q ile ayirt eder)", any(m != "GET" for m, _, _ in sun_m.log))
m2 = mut_modul("kilit", "        if not ok:\n            raise SystemExit(f\"YASAK yazma", "        if False:\n            raise SystemExit(f\"YASAK yazma")
am = m2.Kilitli(Depo()); am.lid = "999"
k("G2 MUTASYON kilit kaldirildi: ceviri yazimi gecer (C2 bunu yakalar)", calisir(lambda: am._izin("PUT", "/listings/999/translations/ru")) == "gecti"
  and iz("PUT", "/listings/999/translations/ru").startswith("DUR"))
m3 = mut_modul("etkinlestir", "and os.environ.get(\"DIJITAL77_ETKINLESTIR_ONAY\") == lid", "")
am3 = m3.Kilitli(Depo()); am3.lid = am3.etkinlestir_id = "999"; os.environ.pop("DIJITAL77_ETKINLESTIR_ONAY", None)
k("G3 MUTASYON ortam onayi kaldirildi: onaysiz etkinlestirme gecer (C7 yakalar)", calisir(lambda: am3._izin("PATCH", "/shops/55/listings/999", data={"state": "active"})) == "gecti" and c7a.startswith("DUR"))
m4 = mut_modul("baslik 140", "if len(t) <= BASLIK_MAX:", "if True:")
k("G4 MUTASYON baslik siniri kaldirildi: 140 asan baslik uretilir (A2 yakalar)", any(len(m4.baslik(x[2], x[3])[0]) > 140 for x in D.ciftler()) and all(r["baslik_uzunluk"] <= 140 for r in rows))

# G5: etsy_common ARTWORK kontrolu kaldirilirsa A5 / E5 / ai_beyan A11 kirilir
ec = (HERE / "etsy_common.py").read_text(encoding="utf-8")
hedef = "    return any(_beyan_norm(a) in n for a in _artwork_notlari(dil))"
assert hedef in ec
mm = type(sys)("ec_mut"); mm.__file__ = str(HERE / "etsy_common.py")
exec(compile(ec.replace(hedef, "    return False", 1), "ec_mut", "exec"), mm.__dict__)
with E.artwork_kabul():
    ic_var = E.beyan_var(d, "en")
k("G5 MUTASYON ARTWORK kabulu tamamen kaldirildi: baglam icinde bile beyansiz sayilir (E5 / A5 kirilirdi)",
  not mm.beyan_var(d, "en") and ic_var and mm.beyan_var("x " + E.AI_BEYAN["en"], "en"))
KAPSAM = "    if _ARTWORK_KABUL[0] > 0:\n        return [x for x in"          # _artwork_notlari (beyan_var bunu okur)
assert ec.count(KAPSAM) == 1
mk = type(sys)("ec_mut2"); mk.__file__ = str(HERE / "etsy_common.py")
exec(compile(ec.replace(KAPSAM, KAPSAM.replace("_ARTWORK_KABUL[0] > 0", "True"), 1), "ec_mut2", "exec"), mk.__dict__)
k("G6 MUTASYON kapsam kosulu kaldirildi: baglam DISINDA ARTWORK NOTE beyan sayilir (test_ai_beyan A12 yakalar; gercek kapi saymaz)",
  mk.beyan_var(d, "en") and not E.beyan_var(d, "en"))
m6 = mut_modul("tek gonderim", 'data=govde(fiz, bol[0]["shop_section_id"], ayar, gorsel_bagla, t, aciklama(a, b)), tek=True)', 'data=govde(fiz, bol[0]["shop_section_id"], ayar, gorsel_bagla, t, aciklama(a, b)))')
s500 = Sunucu(create_500=True); a6 = api_kur(s500); a6.remaining = 500
D.time_sleep = None
_ts = E.time.sleep; E.time.sleep = lambda x: None
r6 = calisir(lambda: m6.tek(a6, "55", "4570110121", dict(m6.AYAR_VARSAYILAN), False))
n_mut = sum(1 for m, p, _ in s500.log if m == "POST" and re.fullmatch(r"/shops/\d+/listings", p))
s500b = Sunucu(create_500=True); a6b = api_kur(s500b); a6b.remaining = 500
r6b = calisir(lambda: D.tek(a6b, "55", "4570110121", dict(D.AYAR_VARSAYILAN), False))
n_ok = sum(1 for m, p, _ in s500b.log if m == "POST" and re.fullmatch(r"/shops/\d+/listings", p))
E.time.sleep = _ts
k("G7 createDraft 5xx: gercek kod TEK POST gonderir ve DUR verir; tek=True kaldirilirsa 3 POST (cift taslak) -> MUTASYON yakalanir",
  n_ok == 1 and r6b.startswith("DUR") and n_mut == 3, f"gercek {n_ok} POST, mutasyon {n_mut} POST")
m7 = mut_modul("post_file kilidi", '        self._izin("POST", path)\n        return super().post_file', '        return super().post_file')
am7 = m7.Kilitli(Depo()); am7.pace = 0; am7.lid = "999"
sx = Sunucu(); E.requests.post = lambda url, **kw: sx.istek("POST", url, **kw)
def _pf(ap):
    try:
        ap.post_file("/shops/55/listings/4570110121/images", files={"image": ("a.jpg", b"x", "image/jpeg")}); return "gecti"
    except SystemExit as e:
        return "DUR"
    except AssertionError:
        return "gecti"      # sahte sunucu bilinmeyen uc gordu = istek GONDERILDI (kilit atlandi)
ag = D.Kilitli(Depo()); ag.pace = 0; ag.lid = "999"
k("G8 MUTASYON post_file kilidi kaldirildi: baska ilana gorsel yazimi gonderilir; gercek kod DUR", _pf(am7) == "gecti" and _pf(ag) == "DUR")
m8 = mut_modul("pilot dislama", " and lid not in (PILOT_FIZ, PILOT_DIJ)", "")
am8 = m8.Kilitli(Depo()); am8.lid = D.PILOT_DIJ; ag.lid = D.PILOT_DIJ
k("G9 MUTASYON pilot dislama kaldirildi: pilot dijital ilana yazim izinli olurdu; gercek kod YASAK",
  calisir(lambda: am8._izin("POST", f"/shops/55/listings/{D.PILOT_DIJ}/images")) == "gecti" and calisir(lambda: ag._izin("POST", f"/shops/55/listings/{D.PILOT_DIJ}/images")).startswith("DUR"))
s9 = Sunucu(eksik_gorsel=True)
k("G10 geri okuma: 9/10 gorsel -> DUR", calisir(lambda: tek_kos(s9)).startswith("DUR:DUR: geri okuma FAIL"))
s_ = Sunucu(); a_s = api_kur(s_); a_s.remaining = 500
pg = dict(D.AYAR_VARSAYILAN); pg["extra"] = {"state": "active"}
k("G11 ayar.extra izinsiz alan (state) -> DUR, yazim yok", calisir(lambda: D.tek(a_s, "55", "4570110121", pg, False)).startswith("DUR") and not any(m != "GET" for m, _, _ in s_.log))

# ------------------------------------------------------------------ H sabitler
k("H1 kod: Etsy yazimi ortak istemciden; dogrudan requests yazma cagrisi yok", not re.search(r"requests\.(post|put|patch|delete)\(", src))
k("H2 kodda ceviri ucu yazimi yok: '/translations' yalniz yorum / docstring / test metninde", "/translations" not in re.sub(r"#.*|\"\"\"[\s\S]*?\"\"\"", "", src))

# ------------------------------------------------------------------ I Faz 2: pilot-get (salt okuma), fark, ayar
class PilotSunucu(Sunucu):
    def istek(self, method, url, params=None, data=None, json=None, headers=None, timeout=None, files=None):
        yol = url.split("/v3/application", 1)[1]
        if method.upper() == "GET" and (D.PILOT_DIJ in yol or D.PILOT_FIZ in yol):
            self.log.append((method, yol, None))
            if yol in (f"/listings/{D.PILOT_DIJ}", f"/listings/{D.PILOT_FIZ}"):
                dij = D.PILOT_DIJ in yol
                return Yanit({"listing_id": 1, "listing_type": "download" if dij else "physical", "when_made": "made_to_order",
                              "title": "t", "description": "d" * 500, "tags": ["a"], "state": "active"})
            return Yanit({"results": []})
        if method.upper() == "GET" and yol.endswith("/sections"):
            self.log.append((method, yol, None)); return Yanit({"results": []})
        return super().istek(method, url, params=params, data=data, json=json, headers=headers, timeout=timeout, files=files)


ps = PilotSunucu()
_kur = D.kur_api
_kilitli_arg = []
D.kur_api = lambda kilitli=True: (_kilitli_arg.append(kilitli), (api_kur(ps), "55"))[1]
with tempfile.TemporaryDirectory() as t:
    D.pilot_get(str(Path(t) / "x" / "pg.json"))
    pg = json.loads((Path(t) / "x" / "pg.json").read_text())
D.kur_api = _kur

mpg = mut_modul("pilot kilitli", "api, shop = kur_api(kilitli=True)\n    sonuc = {}", "api, shop = kur_api(kilitli=False)\n    sonuc = {}")
_ka2 = []
mpg.kur_api = lambda kilitli=True: (_ka2.append(kilitli), (api_kur(PilotSunucu()), "55"))[1]
with tempfile.TemporaryDirectory() as t:
    mpg.pilot_get(str(Path(t) / "z.json"))
k("I0 pilot_get kilitli istemci ister (True); MUTASYON kilitli=False -> test yakalar", _kilitli_arg == [True] and _ka2 == [False])
k("I1 pilot-get: yalniz GET gider (yazma 0), cikti: iki ilan + bolumler + fark + istek sayisi",
  ps.log and all(m == "GET" for m, _, _ in ps.log) and {"dijital", "fiziksel", "bolumler", "fark", "istek_sayisi"} <= set(pg) and pg["istek_sayisi"] == len(ps.log))
k("I2 fark: listing_type dijital/fiziksel farki bulunur, ozdes alanlar (when_made) yok, uzun deger ozetlenir",
  pg["fark"].get("listing_type") == ["download", "physical"] and "when_made" not in pg["fark"] and D.fark({"a": "x" * 200}, {"a": "y"})["a"][0].startswith("<str uzunluk 200"))
a_ro = D.Kilitli(Depo()); a_ro.pace = 0
k("I3 pilot-get istemcisi kilitli: yazma denemesi YASAK (lid / olustur izni yok)", calisir(lambda: a_ro._izin("POST", "/shops/55/listings")).startswith("DUR")
  and calisir(lambda: a_ro._izin("PUT", f"/shops/55/listings/{D.PILOT_DIJ}/properties/1")).startswith("DUR"))
with tempfile.TemporaryDirectory() as t:
    ok_ = Path(t) / "a.json"; ok_.write_text(json.dumps({"when_made": "made_to_order", "extra": {"readiness_state_id": 5}}))
    kot = Path(t) / "b.json"; kot.write_text(json.dumps({"state": "active"}))
    k("I4 --ayar: bilinen anahtar gecer, bilinmeyen (state) DUR, extra icinde izinsiz alan govde()'de DUR",
      D.ayar_oku(str(ok_))["extra"] == {"readiness_state_id": 5} and calisir(lambda: D.ayar_oku(str(kot))).startswith("DUR")
      and calisir(lambda: D.govde({"taxonomy_id": 1, "tags": ["a"], "images": []}, 1, dict(D.AYAR_VARSAYILAN, extra={"state": "active"}), False, "t", "d")).startswith("DUR"))

# ------------------------------------------------------------------ J inceleme duzeltmeleri (Faz 2, 1. tur)
with tempfile.TemporaryDirectory() as t:
    def ay(d):
        f = Path(t) / "x.json"; f.write_text(json.dumps(d)); return calisir(lambda: D.ayar_oku(str(f)))
    k("J1 --ayar degerleri: type=physical / price / who_made / when_made / quantity / extra tipi DUR; gecerli ayar gecer",
      all(ay(x).startswith("DUR") for x in ({"type": "physical"}, {"price": "1.00"}, {"who_made": "someone_else"}, {"when_made": "1990s"},
                                             {"quantity": 0}, {"quantity": 1000}, {"extra": []}))
      and ay({"when_made": "2020_2026", "quantity": 5}) == "gecti")
s_t = Sunucu(draft_baslik=D.baslik("Aquarius", "Aquarius")[0]); a_t = api_kur(s_t); a_t.remaining = 500
r_t = calisir(lambda: D.tek(a_t, "55", "4570110121", dict(D.AYAR_VARSAYILAN), False))
k("J2 ayni baslikli taslak varsa DUR, yazma yok (FAIL ornegi; PASS ornegi E1)", r_t.startswith("DUR") and "ayni baslikli taslak" in r_t and not any(m != "GET" for m, _, _ in s_t.log), r_t)
s_y = Sunucu(gorsel_500=True); a_y = api_kur(s_y); a_y.remaining = 500
kay = []
r_y = calisir(lambda: D.tek(a_y, "55", "4570110121", dict(D.AYAR_VARSAYILAN), False, kayit=lambda f, l: kay.append((f, l))))
k("J3 yarim kalan taslak: gorsel 500 -> DUR ama taslak id kayit() ile ONCEDEN kaydedildi", r_y.startswith("DUR") and kay == [("4570110121", "999")], f"{r_y[:50]} {kay}")
k("J4 gorsel yukleme 5xx'te yeniden GONDERILMEZ (tekrar=1): tek POST /images",
  sum(1 for m, p, _ in s_y.log if m == "POST" and p.endswith("/listings/999/images")) == 1)
k("J5 CDN: yalniz https *.etsystatic.com; baska konak / http DUR",
  D.cdn("https://i.etsystatic.com/1/r/a.jpg").endswith("a.jpg") and all(calisir(lambda u=u: D.cdn(u)).startswith("DUR") for u in
     ("http://i.etsystatic.com/a.jpg", "https://evil.example.com/a.jpg", "https://etsystatic.com.evil.io/a.jpg", "https://i.etsystatic.com@evil.io/a.jpg")))
k("J6 tahmin: fizikselin 14 gorseli tahmine girer (>10)", D.istek_tahmini(False, True, 8, 14)["toplam"] == 31)
srcD = src
k("J7 --sonuc / durum: main() hata yolunda sonuc.json yazilir (hata + yarim taslak id) [kaynak denetimi]",
  "finally:" in srcD and "hata=hata" in srcD and "kayit=depo.yarim" in srcD)

# ------------------------------------------------------------------ K inceleme 2. tur (Faz 2b)
k("K1 varsayilan ayar = pilot: quantity 998, return_policy_id 1; fizikselin return_policy_id'si DUR",
  D.AYAR_VARSAYILAN["quantity"] == 998 and D.AYAR_VARSAYILAN["extra"] == {"return_policy_id": 1}
  and str(sun.taslak.get("return_policy_id")) == "1" and str(sun.taslak.get("quantity")) == "998")
with tempfile.TemporaryDirectory() as t_:
    f_ = Path(t_) / "r.json"; f_.write_text(json.dumps({"extra": {"return_policy_id": 1513990287785}}))
    k("K2 --ayar return_policy_id fizikselin degeri -> DUR", calisir(lambda: D.ayar_oku(str(f_))).startswith("DUR"))
s_kb = Sunucu(kisisel_bozuk=True)
k("K3 geri okuma: kisisel sorular ayni sayida ama SIRA bozuk -> DUR (kisisel_icerik)", "kisisel_icerik" in calisir(lambda: tek_kos(s_kb)))
k("K4 kisisel_esit: pilot sorulari ile esit, metin degisince FARKLI", D.kisisel_esit({"personalization_questions": D.kisisel_sorular()}, D.kisisel_sorular())
  and not D.kisisel_esit({"personalization_questions": D.kisisel_sorular()[:4]}, D.kisisel_sorular()))
# ------------------------------------------------------------------ M Faz 3: parti, cift ilan, etkinlestir-hepsi, durum deposu
class CokSunucu(Sunucu):
    """Cok ilanli sahte Etsy: fiziksel id kumesi, durum basina baslik listesi, artan taslak id, PATCH state."""
    def __init__(self, fids, durumlar=None, bozuk_ids=(), kesik=False, **kw):
        super().__init__(**kw)
        self.kesik = kesik
        self.fids, self.durumlar, self.bozuk_ids = set(fids), durumlar or {}, set(bozuk_ids)
        self.L, self.sayac, self.olusturma, self.sorgulanan = {}, 998, 0, []

    def istek(self, method, url, params=None, data=None, json=None, headers=None, timeout=None, files=None):
        yol = url.split("/v3/application", 1)[1]
        m = method.upper()
        r = lambda j, kod=200: Yanit(j, kod, str(self.rem))
        mm = re.fullmatch(r"/listings/(\d+)", yol)
        if m == "GET" and mm and mm.group(1) in self.fids:
            self.log.append((method, yol, None)); return r(dict(self.fiz, listing_id=int(mm.group(1))))
        if m == "GET" and re.fullmatch(r"/shops/\d+/listings/(\d+)/properties", yol) and yol.split("/")[4] in self.fids:
            self.log.append((method, yol, None)); return r({"results": [{"property_id": 200, "value_ids": [1], "values": ["Unframed"]}]})
        if m == "GET" and yol.endswith("/listings") and params is not None and "state" in params:
            self.log.append((method, yol, None)); self.sorgulanan.append(params["state"])
            tum = [{"title": x} for x in self.durumlar.get(params["state"], [])] + [{"title": x["title"]} for x in self.L.values() if x["state"] == params["state"]]
            off, lim = params.get("offset", 0), params.get("limit", 100)
            sayfa = [] if (self.kesik and off > 0) else tum[off:off + (25 if self.kesik else lim)]      # kesik: yalniz ilk 25, sonrasi bos (Etsy kesme taklidi)
            return r({"count": len(tum), "results": sayfa})
        if m == "POST" and re.fullmatch(r"/shops/\d+/listings", yol):
            self.log.append((method, yol, data))
            self.sayac += 1; self.olusturma += 1
            self.L[str(self.sayac)] = dict(data, listing_id=self.sayac, state="draft")
            return r({"listing_id": self.sayac}, 201)
        ml = re.fullmatch(r"/listings/(\d+)(/personalization)?", yol)
        if m == "GET" and ml and ml.group(1) in self.L:
            self.log.append((method, yol, None))
            if ml.group(2):
                return r({"personalization_questions": D.kisisel_sorular()})
            x = self.L[ml.group(1)]
            L = dict(x, tags=x["tags"].split(","), is_supply=False, should_auto_renew=True, price={"amount": 990, "divisor": 100}, shop_section_id=77,
                     listing_type="download", when_made="made_to_order", quantity=int(x["quantity"]), return_policy_id=int(x.get("return_policy_id", 0)),
                     materials=[], production_partners=[], images=[{}] * 10, videos=[{}])
            if ml.group(1) in self.bozuk_ids:
                L["who_made"] = "someone_else"
            return r(L)
        mp = re.fullmatch(r"/shops/\d+/listings/(\d+)", yol)
        if m == "PATCH" and mp and mp.group(1) in self.L:
            self.log.append((method, yol, data)); self.L[mp.group(1)]["state"] = (data or {}).get("state"); return r({})
        if m in ("POST", "PUT") and re.search(r"/listings/(\d+)/(images|videos|personalization|properties/\d+)", yol):
            self.log.append((method, yol, data)); return r({}, 201)
        if m == "GET" and re.fullmatch(r"/listings/(\d+)(/personalization)?", yol) and re.fullmatch(r"/listings/(\d+)(/personalization)?", yol).group(1) not in self.L \
                and re.fullmatch(r"/listings/(\d+)(/personalization)?", yol).group(1) not in self.fids and "999" not in yol:
            self.log.append((method, yol, None)); return r({"error": "yok"}, 404)
        return super().istek(method, url, params=params, data=data, json=json, headers=headers, timeout=timeout, files=files)


SATIRLAR = [("4570110121", "AQUARIUS_AQUARIUS", "Aquarius", "Aquarius"), ("4570110122", "ARIES_GEMINI", "Aries", "Gemini"),
            ("4570110123", "LEO_LIBRA", "Leo", "Libra"), ("4570110124", "CANCER_VIRGO", "Cancer", "Virgo")]
_ciftler0 = D.ciftler
D.ciftler = lambda: SATIRLAR
_ts = E.time.sleep; E.time.sleep = lambda x: None


def depo_yeni():
    d = Path(tempfile.mkdtemp()); return D.DurumDeposu(d / "durum.json")


def pilot_yayin(sun, depo):
    """Gercek akis: once en_fazla=1 ile TEK ilan yayina alinir (ilk yayin pilotu); sonraki turlar bunun uzerine."""
    os.environ["DIJITAL77_YAYIN_ONAY"] = "DIJITAL77_YAYIN"
    a_ = api_kur(sun); a_.remaining = 500
    return D.etkinlestir_hepsi(a_, "55", dict(D.AYAR_VARSAYILAN), depo, en_fazla=1)


def parti_kos(sun, depo=None, mod=D, gorsel_bagla=False):
    ap_ = api_kur(sun); ap_.remaining = 500
    depo = depo or depo_yeni()
    return mod.parti(ap_, "55", dict(mod.AYAR_VARSAYILAN), gorsel_bagla, depo), ap_, depo


cs = CokSunucu([x[0] for x in SATIRLAR])
rp, ap_, depo_p = parti_kos(cs)
creates = [x for x in cs.log if x[0] == "POST" and re.fullmatch(r"/shops/\d+/listings", x[1])]
k("M1 parti: 4 cift, 3+1 gruplar halinde 4 taslak, hepsi tamam, durum dosyasi dolu", len(creates) == 4 and len(rp["olusturulan"]) == 4 and len(depo_p.tamam_) == 4
  and json.loads(depo_p.tamam_yol.read_text()) == depo_p.tamam_ and len(set(depo_p.tamam_.values())) == 4)
k("M2 parti: hicbir PATCH (etkinlestirme) yok; taslaklar draft", not any(x[0] == "PATCH" for x in cs.log) and all(v["state"] == "draft" for v in cs.L.values()))
k("M3 mevcut_basliklar: TUM durumlar sorgulanir (draft active inactive expired sold_out)", sorted(set(cs.sorgulanan)) == sorted(D.DURUMLAR))
# cift ilan: baslik YAYINDA (active) bir ilanda var -> ATLANIR
t_aries = D.baslik("Aries", "Gemini")[0]
cs2 = CokSunucu([x[0] for x in SATIRLAR], durumlar={"active": [t_aries], "inactive": [D.baslik("Leo", "Libra")[0]]})
rp2, _, _ = parti_kos(cs2)
k("M4 cift ilan: ayni baslik active / inactive'de varsa o cift ATLANIR + raporlanir, kalani islenir (4 -> 2 olusturma)", cs2.olusturma == 2
  and sorted(x[0] for x in rp2["atlanan"]) == ["ARIES_GEMINI", "LEO_LIBRA"] and len(rp2["olusturulan"]) == 2)
# tamam olan tekrar islenmez (durum birlestirme)
cs3 = CokSunucu([x[0] for x in SATIRLAR])
d3 = depo_yeni(); d3.tamam("4570110121", "555")
rp3, _, _ = parti_kos(cs3, d3)
k("M5 onceki kosuda tamam olan cift tekrar islenmez", cs3.olusturma == 3 and any(x[1] == "onceki kosuda tamam" for x in rp3["atlanan"]))
# ilk FAIL durdurur
cs4 = CokSunucu([x[0] for x in SATIRLAR], bozuk_ids={"1000"})
r4 = calisir(lambda: parti_kos(cs4))
k("M6 ilk FAIL (2. ilan geri okuma) partiyi durdurur: 3. ve 4. ilan HIC acilmaz", r4.startswith("DUR") and cs4.olusturma == 2, f"{r4[:70]} olusturma={cs4.olusturma}")
# kota kapisi grup oncesi
cs5 = CokSunucu([x[0] for x in SATIRLAR], rem=60)
r5 = calisir(lambda: parti_kos(cs5))
k("M7 grup oncesi kota kapisi: kalan 60 < 3 x 27 + 10 -> DUR, yazma 0", r5.startswith("DUR") and cs5.olusturma == 0 and not any(x[0] not in ("GET",) for x in cs5.log), r5[:70])
# mutasyonlar
src3 = (HERE / "dijital77.py").read_text(encoding="utf-8")


def mut3(ad, eski, yeni):
    assert eski in src3, f"mutasyon hedefi yok: {ad}"
    mod = type(sys)("dijital77_mut3"); mod.__file__ = str(HERE / "dijital77.py")
    exec(compile(src3.replace(eski, yeni, 1), "dijital77_mut3", "exec"), mod.__dict__)
    mod.ciftler = lambda: SATIRLAR
    return mod


mA = mut3("cift ilan atlama yok", "        elif t in mevcut:\n", "        elif False:\n")
csA = CokSunucu([x[0] for x in SATIRLAR], durumlar={"active": [t_aries]})
try:
    parti_kos(csA, mod=mA)
except SystemExit:
    pass
rA = calisir(lambda: parti_kos(CokSunucu([x[0] for x in SATIRLAR], durumlar={"active": [t_aries]}), mod=mA))
k("M8 MUTASYON cift ilan atlama kaldirildi: yayindaki baslik icin olusturma denenir (tek() DUR verir); gercek kod ATLAR (M4)",
  rA.startswith("DUR") and "ayni baslikli ilan zaten var" in rA and "ARIES_GEMINI" in [x[0] for x in rp2["atlanan"]], rA[:70])
mB = mut3("grup kota kapisi yok", "        kota_kapisi(api, len(parca) * istek_tahmini(gorsel_bagla)[\"toplam\"])\n", "")
csB = CokSunucu([x[0] for x in SATIRLAR], rem=60)
rB = calisir(lambda: parti_kos(csB, mod=mB))
k("M9 MUTASYON grup kota kapisi kaldirildi: kalan 60'ta yazim BASLAR (grup 3 x 27 + 10 = 91 > 60 ama tek ilan kapisi 37 <= 60); gercek kod 0 yazim",
  csB.olusturma > 0 and cs5.olusturma == 0 and r5.startswith("DUR"))

# etkinlestir-hepsi
os.environ["DIJITAL77_YAYIN_ONAY"] = "DIJITAL77_YAYIN"
csE = CokSunucu([x[0] for x in SATIRLAR])
_, apE, depoE = parti_kos(csE)
pilot_yayin(csE, depoE)
apE2 = api_kur(csE); apE2.remaining = 500
yE = D.etkinlestir_hepsi(apE2, "55", dict(D.AYAR_VARSAYILAN), depoE)
patches = [x for x in csE.log if x[0] == "PATCH"]
k("M10 etkinlestir-hepsi: 4 temiz taslak yayina alinir (PATCH state=active x4), canli okuma active", len(patches) == 4 and all(x[2] == {"state": "active"} for x in patches)
  and all(v["state"] == "active" for v in csE.L.values()) and len(yE["yayinda"]) == 3)
yE2 = D.etkinlestir_hepsi(apE2, "55", dict(D.AYAR_VARSAYILAN), depoE)
k("M11 tekrar kosu: canli okumada draft olmayan ilana DOKUNULMAZ (PATCH sayisi 4 kalir)", len([x for x in csE.log if x[0] == "PATCH"]) == 4 and not yE2["yayinda"] and len(yE2["atlanan"]) == 4)
csF = CokSunucu([x[0] for x in SATIRLAR])
_, _, depoF = parti_kos(csF)
pilot_yayin(csF, depoF)
csF.bozuk_ids = {"1000"}
apF = api_kur(csF); apF.remaining = 500
rF = calisir(lambda: D.etkinlestir_hepsi(apF, "55", dict(D.AYAR_VARSAYILAN), depoF))
k("M12 yayin oncesi geri okuma FAIL (2. ilan): DUR; 1. yayinda, 2.-4. ilan HIC yayina alinmaz", rF.startswith("DUR") and "geri okuma FAIL" in rF
  and sorted(v["state"] for v in csF.L.values()).count("active") == 1, rF[:90])
_s0 = D.ciftler
D.ciftler = lambda: [(D.PILOT_FIZ, "ARIES_TAURUS", "Aries", "Taurus")]       # pilot satiri listede olsa bile etkinlestir-hepsi dokunmaz
dP = depo_yeni(); dP.tamam(D.PILOT_FIZ, D.PILOT_DIJ)
csP = CokSunucu([D.PILOT_FIZ], durumlar={"active": [D.baslik("Aries", "Taurus")[0]]})
apP = api_kur(csP); apP.remaining = 500
yP = D.etkinlestir_hepsi(apP, "55", dict(D.AYAR_VARSAYILAN), dP)
mP = mut3("pilot dislama (etkinlestir_hepsi)", "        if lid in (PILOT_FIZ, PILOT_DIJ) or fid in (PILOT_FIZ, PILOT_DIJ) or fid not in satir:", "        if fid not in satir:")
mP.ciftler = D.ciftler
csP2 = CokSunucu([D.PILOT_FIZ], durumlar={"active": [D.baslik("Aries", "Taurus")[0]]})
apP2 = api_kur(csP2); apP2.remaining = 500
try:
    rP2 = calisir(lambda: mP.etkinlestir_hepsi(apP2, "55", dict(mP.AYAR_VARSAYILAN), dP))
except AssertionError:
    rP2 = "dokundu"
D.ciftler = _s0
k("M13 pilot etkinlestir-hepsi'de HARIC (atlanir; PATCH / ilan istegi yok); MUTASYON dislama kaldirilinca pilot ilana dokunulur",
  len(yP["atlanan"]) == 1 and not yP["yayinda"] and not any(x[0] in ("PATCH",) or D.PILOT_DIJ in x[1] for x in csP.log)
  and (rP2 == "dokundu" or any(D.PILOT_DIJ in x[1] or x[0] == "PATCH" for x in csP2.log)))
os.environ.pop("DIJITAL77_YAYIN_ONAY", None)
csO = CokSunucu([x[0] for x in SATIRLAR])
_, _, depoO = parti_kos(csO)
pilot_yayin(csO, depoO); os.environ.pop("DIJITAL77_YAYIN_ONAY", None)
apO = api_kur(csO); apO.remaining = 500
rO = calisir(lambda: D.etkinlestir_hepsi(apO, "55", dict(D.AYAR_VARSAYILAN), depoO))
k("M14 YAYIN_ONAY ortami yoksa Kilitli PATCH active'i REDDEDER (YASAK), hicbir ilan yayina girmez", rO.startswith("DUR:YASAK") and sorted(v["state"] for v in csO.L.values()).count("active") == 1, rO[:60])
aK = D.Kilitli(Depo()); aK.lid = "1001"
k("M15 Kilitli: listede olmayan lid icin PATCH active YASAK; pilot id etkinlestir_ids'te olsa bile YASAK",
  (os.environ.__setitem__("DIJITAL77_YAYIN_ONAY", "DIJITAL77_YAYIN"), calisir(lambda: aK._izin("PATCH", "/shops/55/listings/1001", data={"state": "active"})))[1].startswith("DUR")
  and (setattr(aK, "etkinlestir_ids", frozenset({D.PILOT_DIJ})), setattr(aK, "lid", D.PILOT_DIJ),
       calisir(lambda: aK._izin("PATCH", f"/shops/55/listings/{D.PILOT_DIJ}", data={"state": "active"})))[2].startswith("DUR"))
os.environ.pop("DIJITAL77_YAYIN_ONAY", None)
# mutasyonlar etkinlestir
mC = mut3("yayin oncesi kontrol yok", "        if not all(kontrol.values()):\n            raise SystemExit(f\"DUR: yayin oncesi geri okuma FAIL", "        if False:\n            raise SystemExit(f\"DUR: yayin oncesi geri okuma FAIL")
os.environ["DIJITAL77_YAYIN_ONAY"] = "DIJITAL77_YAYIN"
csC = CokSunucu([x[0] for x in SATIRLAR]); _, _, depoC = parti_kos(csC); pilot_yayin(csC, depoC); csC.bozuk_ids = {"1000"}
apC = api_kur(csC); apC.remaining = 500
mC.etkinlestir_hepsi(apC, "55", dict(mC.AYAR_VARSAYILAN), depoC)
k("M16 MUTASYON yayin oncesi kontrol kaldirildi: bozuk ilan da yayina girer (M12 yakalar; gercek kod DUR)", sorted(v["state"] for v in csC.L.values()).count("active") == 4 and rF.startswith("DUR"))
os.environ.pop("DIJITAL77_YAYIN_ONAY", None)
# durum deposu
with tempfile.TemporaryDirectory() as td:
    td = Path(td); (td / "a").mkdir(); (td / "b").mkdir()
    (td / "a/durum.json").write_text(json.dumps({"1": "10", "2": "20"})); (td / "a/durum.tamam.json").write_text(json.dumps({"1": "10"}))
    (td / "b/durum.json").write_text(json.dumps({"3": "30"})); (td / "b/durum.tamam.json").write_text(json.dumps({"3": "30"}))
    dd = D.DurumDeposu(td / "yeni/durum.json", td)
    (td / "c").mkdir(); (td / "c/durum.json").write_text(json.dumps({"9": 5}))
    k("M17 durum deposu: onceki kosularin durum / tamam dosyalari birlestirilir", dd.bitti == {"1": "10", "2": "20", "3": "30"} and dd.tamam_ == {"1": "10", "3": "30"})
    k("M18 durum deposu: gecersiz bicimli onceki dosya DUR", calisir(lambda: D.DurumDeposu(td / "y/durum.json", td)).startswith("DUR"))
# ------------------------------------------------------------------ N Faz 3 inceleme duzeltmeleri
class SahteApi:
    remaining = 500
    def __init__(self, j): self.j = j
    def get(self, path, params=None, ok404=False): return self.j


kesik = CokSunucu([x[0] for x in SATIRLAR], kesik=True, durumlar={"active": [f"t{i}" for i in range(130)]})
ak = api_kur(kesik); ak.remaining = 500
k("N1 count'a esit olmayan (kesik) okuma DUR: 130 ilan, Etsy ilk 25'i verip keser", calisir(lambda: D.mevcut_basliklar(ak, "55")).startswith("DUR:DUR: active listesi kesik okundu"))
mS = mut3("kesik okuma kapisi", "        if okunan != toplam:\n            raise SystemExit", "        if False:\n            raise SystemExit")
ak2 = api_kur(CokSunucu([x[0] for x in SATIRLAR], kesik=True, durumlar={"active": [f"t{i}" for i in range(130)]})); ak2.remaining = 500
k("N2 MUTASYON kesik okuma kapisi kaldirildi: 25 baslikla sessizce gecer (N1 yakalar)", len(mS.mevcut_basliklar(ak2, "55")) == 25)
k("N3 count alani yoksa DUR", calisir(lambda: D.mevcut_basliklar(SahteApi({"results": []}), "55")).startswith("DUR:DUR:") )
ap_ = api_kur(CokSunucu([x[0] for x in SATIRLAR], durumlar={"active": [f"t{i}" for i in range(130)]})); ap_.remaining = 500
k("N4 sayfalama: 130 baslik 2 sayfada (100 + 30) eksiksiz okunur", len(D.mevcut_basliklar(ap_, "55")) == 130)
dY = depo_yeni(); dY.yarim("4570110121", "777")
csN5 = CokSunucu([x[0] for x in SATIRLAR])
k("N5 durumda DOGRULANAMAYAN yarim taslak (canlida yok) varsa parti ve etkinlestir-hepsi DUR; hicbir yazim yok",
  all(calisir(lambda f=f: f(api_kur(csN5), "55", dict(D.AYAR_VARSAYILAN), dY)).startswith("DUR:") for f in (
      lambda a_, s_, ay_, d_: D.parti(a_, s_, ay_, False, d_), D.etkinlestir_hepsi))
  and not any(x[0] != "GET" for x in csN5.log))
# N6: yarim DOGRULAMA (Faz 2 biciminde durum: tamam kaydi yok, taslak canlida temiz) -> tamam'a alinir, tekrar ACILMAZ, yazim yok
csL = CokSunucu([x[0] for x in SATIRLAR])
dL0 = depo_yeni(); aL0 = api_kur(csL); aL0.remaining = 500
lid_l = D.tek(aL0, "55", "4570110122", dict(D.AYAR_VARSAYILAN), False, kayit=dL0.yarim)           # tamam callback VERILMEZ (Faz 2 davranisi)
dL = depo_yeni(); dL.yarim("4570110122", lid_l)
n_yaz0 = sum(1 for x in csL.log if x[0] != "GET")
rL, _, _ = parti_kos(csL, dL)
k("N6 Faz 2 biciminde durum (tamam kaydi yok, taslak temiz): salt okuma dogrulanir -> tamam; ayni cift TEKRAR acilmaz, kalan 3 cift islenir",
  "4570110122" in dL.tamam_ and csL.olusturma == 4 and len(rL["olusturulan"]) == 3 and dL.yarim_liste() == [])
csL2 = CokSunucu([x[0] for x in SATIRLAR]); dL2 = depo_yeni(); aL2 = api_kur(csL2); aL2.remaining = 500
lid2 = D.tek(aL2, "55", "4570110122", dict(D.AYAR_VARSAYILAN), False, kayit=dL2.yarim); csL2.bozuk_ids = {lid2}
dLb = depo_yeni(); dLb.yarim("4570110122", lid2); n0 = sum(1 for x in csL2.log if x[0] != "GET")
rLb = calisir(lambda: parti_kos(csL2, dLb))
k("N6b yarim taslagin geri okumasi temiz degilse DUR; yeni yazim yok", rLb.startswith("DUR:DUR: yarim taslak") and sum(1 for x in csL2.log if x[0] != "GET") == n0, rLb[:70])

dC = depo_yeni(); dC.yarim("1", "10")
k("N7 ayni fiziksel id icin baska taslak id'si: DUR (cift taslak izi kaybolmaz)", calisir(lambda: dC.yarim("1", "11")).startswith("DUR:DUR:") and dC.bitti["1"] == "10")
cs8 = CokSunucu([x[0] for x in SATIRLAR]); r8, _, _ = parti_kos(cs8)
cs9 = CokSunucu([x[0] for x in SATIRLAR]); a9 = api_kur(cs9); a9.remaining = 500
r9 = D.parti(a9, "55", dict(D.AYAR_VARSAYILAN), False, depo_yeni(), en_fazla=2)
k("N8 en_fazla=2: yalniz 2 ilan olusturulur", cs9.olusturma == 2 and len(r9["olusturulan"]) == 2)
cs10 = CokSunucu([x[0] for x in SATIRLAR]); a10 = api_kur(cs10); a10.remaining = 500
r10 = D.parti(a10, "55", dict(D.AYAR_VARSAYILAN), False, depo_yeni(), azami_dk=-1)
k("N9 sure butcesi dolunca parti TEMIZ durur (sure_doldu), hicbir ilan yarim kalmaz", r10["sure_doldu"] and cs10.olusturma == 0)
os.environ["DIJITAL77_YAYIN_ONAY"] = "DIJITAL77_YAYIN"
csZ = CokSunucu([x[0] for x in SATIRLAR]); _, _, dZ = parti_kos(csZ)
dZ.tamam_.pop("4570110124"); dZ.bitti.pop("4570110124")                    # 4. cift ne tamam ne yayinda
aZ = api_kur(csZ); aZ.remaining = 500
rZ = calisir(lambda: D.etkinlestir_hepsi(aZ, "55", dict(D.AYAR_VARSAYILAN), dZ))
k("N10 yayin oncesi SAYIM KAPISI: bir cift ne tamam ne yayinda -> DUR, hicbir ilan yayina girmez", rZ.startswith("DUR:DUR: yayin oncesi sayim") and not any(x[0] == "PATCH" for x in csZ.log), rZ[:80])
mZ = mut3("sayim kapisi", "    if eksik:\n        raise SystemExit(f\"DUR: yayin oncesi sayim", "    if False:\n        raise SystemExit(f\"DUR: yayin oncesi sayim")
csZ2 = CokSunucu([x[0] for x in SATIRLAR]); _, _, dZ2 = parti_kos(csZ2); pilot_yayin(csZ2, dZ2); dZ2.tamam_.pop("4570110124"); dZ2.bitti.pop("4570110124")
aZ2 = api_kur(csZ2); aZ2.remaining = 500; yZ2 = mZ.etkinlestir_hepsi(aZ2, "55", dict(mZ.AYAR_VARSAYILAN), dZ2)
k("N11 MUTASYON sayim kapisi kaldirildi: eksik cift varken yayin yapilir (N10 yakalar)", len(yZ2["yayinda"]) == 2)
csE1 = CokSunucu([x[0] for x in SATIRLAR]); _, _, dE1 = parti_kos(csE1); aE1 = api_kur(csE1); aE1.remaining = 500
yE1 = D.etkinlestir_hepsi(aE1, "55", dict(D.AYAR_VARSAYILAN), dE1, en_fazla=1)
k("N12 etkinlestir-hepsi en_fazla=1: tek PATCH (ilk yayin pilotu)", len(yE1["yayinda"]) == 1 and len([x for x in csE1.log if x[0] == "PATCH"]) == 1)
k("N13 yayin kotasi: ilan basina tahmin 8 (olculen 6 + 2 pay)", "kota_kapisi(api, 8)" in src3)
# ------------------------------------------------------------------ O 2. tur duzeltmeleri
class CountAz(CokSunucu):
    def istek(self, method, url, params=None, **kw):
        r_ = super().istek(method, url, params=params, **kw)
        if method.upper() == "GET" and params and "state" in params and r_._j.get("count"):
            r_._j["count"] = 100            # gercek 130 ama count 100 donuyor
        return r_


ac = api_kur(CountAz([x[0] for x in SATIRLAR], durumlar={"active": [f"t{i}" for i in range(130)]})); ac.remaining = 500
k("O1 count gercekten AZ donerse (130 / count 100) DUR; sessiz gecmez", calisir(lambda: D.mevcut_basliklar(ac, "55")).startswith("DUR:DUR: active listesi kesik okundu"))
with tempfile.TemporaryDirectory() as t_:
    t_ = Path(t_); (t_ / "a").mkdir(); (t_ / "b").mkdir()
    (t_ / "a/durum.json").write_text(json.dumps({"1": "10"})); (t_ / "b/durum.json").write_text(json.dumps({"1": "11"}))
    k("O2 onceki durum dosyalarinda ayni fiziksel id icin farkli taslak id'si: __init__ DUR", calisir(lambda: D.DurumDeposu(t_ / "y/durum.json", t_)).startswith("DUR:DUR:"))
csQ = CokSunucu([x[0] for x in SATIRLAR]); _, _, dQ = parti_kos(csQ); aQ = api_kur(csQ); aQ.remaining = 500
os.environ["DIJITAL77_YAYIN_ONAY"] = "DIJITAL77_YAYIN"
rQ = calisir(lambda: D.etkinlestir_hepsi(aQ, "55", dict(D.AYAR_VARSAYILAN), dQ))
k("O3 yayinda tamam ilan yokken en_fazla=1 degilse DUR (ilk yayin pilotu zorunlu); PATCH yok", rQ.startswith("DUR:DUR: ilk yayin") and not any(x[0] == "PATCH" for x in csQ.log), rQ[:70])
mQ = mut3("pilot zorunlu", "    if not onceden and en_fazla != 1:\n        raise SystemExit", "    if False:\n        raise SystemExit")
csQ2 = CokSunucu([x[0] for x in SATIRLAR]); _, _, dQ2 = parti_kos(csQ2); aQ2 = api_kur(csQ2); aQ2.remaining = 500
yQ2 = mQ.etkinlestir_hepsi(aQ2, "55", dict(mQ.AYAR_VARSAYILAN), dQ2)
k("O4 MUTASYON ilk-yayin-pilotu kaldirildi: 4 ilan birden yayina girer (O3 yakalar)", len(yQ2["yayinda"]) == 4)
os.environ.pop("DIJITAL77_YAYIN_ONAY", None)
k("O5 sure butcesi varsayilan 100 dk (kilit 120 dk sinirinin altinda)", "azami_dk=100" in src3 and "default=100" in src3)
os.environ.pop("DIJITAL77_YAYIN_ONAY", None)
D.ciftler = _ciftler0; E.time.sleep = _ts

print(f"\n{sum(sonuc)}/{len(sonuc)} PASS")
sys.exit(0 if all(sonuc) else 1)
