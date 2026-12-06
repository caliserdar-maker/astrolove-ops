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
    def __init__(self, bozuk_baslik=False, rem=500, create_500=False, eksik_gorsel=False):
        self.log, self.bozuk, self.rem = [], bozuk_baslik, rem
        self.create_500, self.eksik_gorsel = create_500, eksik_gorsel
        self.taslak = {}
        self.fiz = {"listing_id": 4570110121, "state": "active", "taxonomy_id": 1234, "materials": ["matte paper"],
                    "tags": [f"tag {i}" for i in range(13)],
                    "images": [{"listing_image_id": 900 + i, "rank": i, "url_fullxfull": f"https://cdn.test/{i}.jpg", "alt_text": f"alt {i}"}
                               for i in range(1, 11)],
                    "videos": [{"video_url": "https://cdn.test/v.mp4"}]}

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
            return r({"results": []})
        if m == "POST" and re.fullmatch(r"/shops/\d+/listings", yol):
            self.taslak = dict(data, listing_id=999, state="draft")
            if self.create_500:
                return r({"error": "boom"}, 500)
            return r({"listing_id": 999}, 201)
        if m == "GET" and yol == "/listings/999":
            L = dict(self.taslak)
            L.update(tags=self.taslak["tags"].split(","), is_supply=False, should_auto_renew=True,
                     price={"amount": 990, "divisor": 100}, shop_section_id=77, listing_type="download", when_made="made_to_order",
                     images=[{}] * (9 if self.eksik_gorsel else 10), videos=[{}])
            if self.bozuk:
                L["who_made"] = "someone_else"
            return r(L)
        if m == "GET" and yol == "/listings/999/personalization":
            return r({"personalization_questions": [{}] * 5})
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
k("B1 5 soru, hepsi zorunlu, metin max 11/11/35", len(q) == 5 and all(x["required"] for x in q)
  and [x.get("max_allowed_characters") for x in q[:3]] == [11, 11, 35])
k("B2 dropdown: Color 5 + Size 14 secenek, instructions yok, secenek adi <= 20",
  [len(x["options"]) for x in q[3:]] == [5, 14] and all("instructions" not in x for x in q[3:]) and all(len(o["label"]) <= 20 for x in q[3:] for o in x["options"]))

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


m1 = mut_modul("kota kapisi yok", "    kota_kapisi(api, istek_tahmini(gorsel_bagla, bool(video), len(props))[\"toplam\"])\n", "")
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
hedef = "    a = ARTWORK_NOTE.get(dil)\n    return bool(a) and _ARTWORK_KABUL[0] > 0 and _beyan_norm(a) in n"
assert hedef in ec
mm = type(sys)("ec_mut"); mm.__file__ = str(HERE / "etsy_common.py")
exec(compile(ec.replace(hedef, "    return False", 1), "ec_mut", "exec"), mm.__dict__)
with E.artwork_kabul():
    ic_var = E.beyan_var(d, "en")
k("G5 MUTASYON ARTWORK kabulu tamamen kaldirildi: baglam icinde bile beyansiz sayilir (E5 / A5 kirilirdi)",
  not mm.beyan_var(d, "en") and ic_var and mm.beyan_var("x " + E.AI_BEYAN["en"], "en"))
mk = type(sys)("ec_mut2"); mk.__file__ = str(HERE / "etsy_common.py")
exec(compile(ec.replace("_ARTWORK_KABUL[0] > 0 and ", "", 1), "ec_mut2", "exec"), mk.__dict__)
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

print(f"\n{sum(sonuc)}/{len(sonuc)} PASS")
sys.exit(0 if all(sonuc) else 1)
