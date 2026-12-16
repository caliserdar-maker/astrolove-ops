#!/usr/bin/env python3
"""ilan_ceviri.py --denetim testleri (ag KAPALI; sahte Etsy). Bilinen PASS + bilinen FAIL ornekleri."""
import csv
import json
import pathlib
import socket
import sys
import tempfile

def _ag_yok(*a, **k):
    raise RuntimeError("TEST AGI KAPALI")
socket.socket.connect = _ag_yok
socket.create_connection = _ag_yok

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import ilan_ceviri as C  # noqa: E402

HATA = []


def ok(kosul, ad):
    print(("PASS " if kosul else "FAIL ") + ad)
    if not kosul:
        HATA.append(ad)


EN_FIZ = "A poster.\n\nShips in 7 days. Preview within 12 hours.\n\nNames up to 11 letters."
EN_DIJ = "A digital file.\n\nReady within 12 hours.\n\nNames up to 11 letters."
FIZ = {"listing_id": "1", "tur": "fiziksel", "description": EN_FIZ}
DIJ = {"listing_id": "2", "tur": "dijital", "description": EN_DIJ}
TR_FIZ_IYI = {"title": "Poster", "description": "Ein Poster.\n\nVersand in 7 Tagen. Vorschau in 12 Stunden.\n\nNamen bis 11 Buchstaben.",
              "tags": ["sternzeichen"]}

ok(C.degerlendir(FIZ, "de", None)["durum"] == "YOK", "ceviri yok -> YOK")
ok(C.degerlendir(FIZ, "de", TR_FIZ_IYI)["durum"] == "UYUMLU_GORUNUYOR", "iyi fiziksel DE -> uyumlu")
kotu = dict(TR_FIZ_IYI, description=TR_FIZ_IYI["description"] + "\n\nAuch als digitale Datei im Format JPG.")
r = C.degerlendir(FIZ, "de", kotu)
ok(r["durum"] == "UYUMSUZ" and "dijital/format" in r["bulgu"], "fizikselde digital izi -> UYUMSUZ")
eski = dict(TR_FIZ_IYI, description=TR_FIZ_IYI["description"].replace("12 Stunden", "24 Stunden"))
r = C.degerlendir(FIZ, "de", eski)
ok(r["durum"] == "UYUMSUZ" and "sayi farki" in r["bulgu"], "eski sure (24) -> sayi farki")
dij_kotu = {"title": "Datei", "description": "Eine Datei.\n\nDas Poster ist in 12 Stunden fertig.\n\nNamen bis 11.", "tags": ["x"]}
r = C.degerlendir(DIJ, "de", dij_kotu)
ok(r["durum"] == "UYUMSUZ" and "poster/kargo" in r["bulgu"], "dijitalde poster izi -> UYUMSUZ")
dij_iyi = {"title": "Datei", "description": "Eine Datei.\n\nFertig in 12 Stunden.\n\nNamen bis 11 Buchstaben.", "tags": ["x"]}
ok(C.degerlendir(DIJ, "de", dij_iyi)["durum"] == "UYUMLU_GORUNUYOR", "iyi dijital DE -> uyumlu")
ok(C.degerlendir(FIZ, "de", dict(TR_FIZ_IYI, tags=["a" * 21]))["durum"] == "UYUMSUZ", "21 karakter etiket -> UYUMSUZ")
ok(C.degerlendir(FIZ, "ru", {"title": "x", "description": EN_FIZ, "tags": ["y"]})["durum"] == "UYUMSUZ", "cevrilmemis -> UYUMSUZ")


class SahteEtsy:
    def __init__(self, kalan=5000):
        self.calls, self.remaining, self.yollar = 0, kalan, []

    def get(self, path, params=None, ok404=False):
        self.calls += 1
        self.remaining -= 1
        self.yollar.append((path, params))
        if path.endswith("/listings"):
            return {"count": 2, "results": [
                {"listing_id": 1, "listing_type": "physical", "title": "P", "tags": [], "description": EN_FIZ},
                {"listing_id": 2, "listing_type": "download", "title": "D", "tags": [], "description": EN_DIJ}]}
        if path == "/shops/9/listings/1/translations/de":
            return TR_FIZ_IYI
        return None   # 404

    def put(self, *a, **k):
        raise AssertionError("YAZIM YASAK")
    patch = post = delete = put_json = post_json = put


with tempfile.TemporaryDirectory() as d:
    api = SahteEtsy()
    oz = C.denetim(api, "9", pathlib.Path(d))
    ok(oz["denetlenen"] == 2 and oz["tur"] == {"fiziksel": 1, "dijital": 1}, "denetim: 2 ilan, tur ayrimi")
    ok(api.calls == 1 + 2 * 9, "denetim: istek sayisi 1 + 18")
    ok(all(p.startswith("/shops/9/") for p, _ in api.yollar), "yalniz GET /shops/9")
    js = json.loads((pathlib.Path(d) / "DENETIM.json").read_text(encoding="utf-8"))
    ok(js[0]["ceviri"]["de"]["title"] == "Poster" and js[0]["ceviri"]["fr"] is None, "DENETIM.json icerik")
    ok(oz["sayim"].get("fiziksel/de/UYUMLU_GORUNUYOR") == 1 and oz["sayim"].get("dijital/de/YOK") == 1, "sayim")
    try:
        C.denetim(SahteEtsy(kalan=20), "9", pathlib.Path(d))
        ok(False, "kota kapisi DUR vermeli")
    except SystemExit as e:
        ok("kota" in str(e), "kota kapisi DUR (kalan 19 < 18+10)")


# ================================================================== YAZIM (--yaz) testleri: gercek ortak istemci (etsy_common.Etsy, tum kapilar)
# + izin listesi; requests.request SAHTE sunucuya gider (ag kapali). Bilinen PASS + bilinen FAIL + mutasyon (kontrol kaldirilinca test kirilmali).
import os  # noqa: E402
import re  # noqa: E402
import etsy_common as E  # noqa: E402

POSTER = "4570140539"                       # pod78 poster listesinde (RU poster kapisi devrede)
DIJ_ID = "4633685425"
EN = {POSTER: {"title": "Aries and Taurus Poster", "description": "Poster EN.\n\nShips soon.", "tags": ["aries", "taurus"], "listing_type": "physical"},
      DIJ_ID: {"title": "Aries and Taurus Digital", "description": "Digital EN.\n\nReady soon.", "tags": ["aries gift", "taurus gift"], "listing_type": "download"}}
NOT = {d: E.ARTWORK_NOTE[d] for d in ("de", "ru")}
CEV = {d: [{"listing_id": lid, "tur": "fiziksel" if lid == POSTER else "dijital", "title": f"{d} titel {lid}",
            "description": f"{d} text {lid}.\n\n{NOT[d]}", "tags": [f"{d} tag", "zwei"]} for lid in EN] for d in ("de", "ru")}


def veri_kur(kok, cev=CEV):
    kok.mkdir(parents=True, exist_ok=True)
    man = {"dosya": {}, "en": {lid: {"tur": "x", "title": C.ozet(v["title"]), "description": C.ozet(v["description"]),
                                     "tags": C.ozet(",".join(v["tags"]))} for lid, v in EN.items()}}
    for d, js in cev.items():
        (kok / f"CEVIRI_{d}.json").write_text(json.dumps(js, ensure_ascii=False), encoding="utf-8")
        man["dosya"][f"CEVIRI_{d}.json"] = C.kanonik_sha(js)
    (kok / "MANIFEST.json").write_text(json.dumps(man), encoding="utf-8")
    C.RU_ONAY_KANONIK = man["dosya"].get("CEVIRI_ru.json", C.RU_ONAY_KANONIK)   # test verisi; gercek sabit Y13'te sinanir


class Yanit:
    def __init__(self, j, kod=200, rem=500):
        self._j, self.status_code, self.headers, self.text = j, kod, {"x-remaining-today": str(rem)}, json.dumps(j)

    def json(self):
        return self._j


class Sunucu:
    def __init__(self, en_kayma=False, bozuk_okuma=False, state="active", rem=500, put_sonra_state=None, etiket_ters=False):
        self.log, self.tr, self.en_kayma, self.bozuk, self.state, self.rem = [], {}, en_kayma, bozuk_okuma, state, rem
        self.put_sonra_state, self.etiket_ters = put_sonra_state, etiket_ters

    def istek(self, method, url, params=None, data=None, json=None, headers=None, timeout=None, files=None):
        yol = url.split("/v3/application", 1)[1]
        m = method.upper()
        self.log.append((m, yol, data))
        r = lambda j, kod=200: Yanit(j, kod, self.rem)
        mm = re.fullmatch(r"/listings/(\d+)", yol)
        if m == "GET" and mm and mm.group(1) in EN:
            L = dict(EN[mm.group(1)], listing_id=int(mm.group(1)), state=self.state)
            if self.en_kayma:
                L["description"] += " changed"
            return r(L)
        mm = re.fullmatch(r"/shops/9/listings/(\d+)/translations/([a-z]{2})", yol)
        if mm:
            k = (mm.group(1), mm.group(2))
            if m == "GET":
                return r(self.tr[k]) if k in self.tr else r({"error": "nf"}, 404)
            if m == "PUT":
                g = dict(data)
                g["tags"] = g.get("tags", "").split(",")
                if self.bozuk:
                    g["title"] += "!"
                if self.etiket_ters:
                    g["tags"] = g["tags"][::-1]
                if self.put_sonra_state:
                    self.state = self.put_sonra_state
                self.tr[k] = g
                return r(g)
        raise AssertionError(f"beklenmeyen uc: {m} {yol}")


class Depo:
    access_token, api_key_header = "t", "k"

    def refresh(self):
        pass

    def needs_refresh(self):
        return False


def api_kur(sun, yazim=True):
    a = C.kilitli_istemci(Depo(), yazim)
    a.pace, a.remaining = 0, sun.rem
    E.requests.request = lambda method, url, **kw: sun.istek(method, url, **kw)
    E.requests.post = lambda url, **kw: sun.istek("POST", url, **kw)
    E.RU_POSTER_IZIN.clear()
    return a


def kos(sun, kok, out, ids=(POSTER, DIJ_ID), diller=("de", "ru"), durum=None, mod=C, pilot_sart=False):
    a = api_kur(sun)
    try:
        mod.yaz(a, "9", out, list(ids), list(diller), veri_kok=kok, durum_yol=durum, bekle=0, pilot_sart=pilot_sart)
        return "gecti", a
    except SystemExit as e:
        return "DUR:" + str(e), a
    except E.BeyanYok as e:
        return "BEYAN:" + str(e), a


def yazmalar(sun):
    return [(m, y) for m, y, _ in sun.log if m not in ("GET", "HEAD", "OPTIONS")]


with tempfile.TemporaryDirectory() as d:
    d = pathlib.Path(d)
    kok = d / "veri"
    veri_kur(kok)
    # Y1 mutlu yol (pilot: 1 fiziksel poster + 1 dijital, de + ru)
    s = Sunucu()
    r, a = kos(s, kok, d / "o1")
    sonuc = list(csv.DictReader(open(d / "o1" / "SONUC.csv", encoding="utf-8-sig"))) if (d / "o1" / "SONUC.csv").exists() else []
    ok(r == "gecti" and len(sonuc) == 4 and all(x["durum"] == "PASS" for x in sonuc), f"Y1 pilot 2 ilan x 2 dil PASS ({r[:80]})")
    w = yazmalar(s)
    ok(len(w) == 4 and all(m == "PUT" and re.fullmatch(r"/shops/9/listings/\d+/translations/(de|ru)", y) for m, y in w), "Y1 yalniz ceviri PUT'u (4)")
    ok(s.tr[(POSTER, "ru")]["description"] == CEV["ru"][0]["description"], "Y1 RU poster yazildi (onayli dosya -> RU kapisi izni)")
    ok(E._ARTWORK_KABUL[0] == 0, "Y1 artwork_kabul baglami kapandi")
    ok(json.loads((d / "o1" / "durum.json").read_text())["tamam"] == [POSTER, DIJ_ID], "Y1 durum.json tamam")
    yed = json.loads((d / "o1" / "YEDEK.json").read_text())
    ok(yed[POSTER]["de"]["title"] is None, "Y1 yedek (once ceviri yoktu)")
    ok(a.calls <= 2 * C.ilan_istek(2), f"Y1 istek {a.calls} <= tahmin {2 * C.ilan_istek(2)}")
    ok(json.loads((d / "o1" / "durum.json").read_text())["diller"] == ["de", "ru"], "Y1 durum.json dilleri yazar")
    # Y2 ayni sunucuda yeniden: hepsi ATLA, yazma yok
    s.log.clear()
    r, _ = kos(s, kok, d / "o2")
    ok(r == "gecti" and not yazmalar(s), "Y2 zaten ayni -> ATLA, yazma yok")
    # Y3 durum.json: tamam ilanlar atlanir
    s3 = Sunucu()
    r, _ = kos(s3, kok, d / "o3", durum=d / "o1" / "durum.json")
    ok(r == "gecti" and not s3.log, "Y3 durum.json tamam -> hic istek yok")
    # Y3b parti: en_fazla tamamlananlar cikarildiktan sonra uygulanir (ikinci parti ilerler)
    s3b = Sunucu()
    a3b = api_kur(s3b)
    C.yaz(a3b, "9", d / "p1", [POSTER, DIJ_ID], ["de"], veri_kok=kok, bekle=0, en_fazla=1)
    C.yaz(a3b, "9", d / "p2", [POSTER, DIJ_ID], ["de"], veri_kok=kok, durum_yol=d / "p1" / "durum.json", bekle=0, en_fazla=1)
    ok(json.loads((d / "p2" / "durum.json").read_text())["tamam"] == [POSTER, DIJ_ID] and len(yazmalar(s3b)) == 2, "Y3b iki parti x 1 ilan -> 2 ilan")
    # Y4 EN kaymasi -> DUR, yazma yok
    s4 = Sunucu(en_kayma=True)
    r, _ = kos(s4, kok, d / "o4")
    ok(r.startswith("DUR:") and "canli EN" in r and not yazmalar(s4), "Y4 canli EN farkli -> DUR, yazma yok")
    # Y5 geri okuma birebir degil -> DUR, durum.json'da yok, SONUC FAIL
    s5 = Sunucu(bozuk_okuma=True)
    r, _ = kos(s5, kok, d / "o5")
    sn = list(csv.DictReader(open(d / "o5" / "SONUC.csv", encoding="utf-8-sig")))
    ok(r.startswith("DUR:") and "geri okuma" in r and json.loads((d / "o5" / "durum.json").read_text())["tamam"] == []
       and len(yazmalar(s5)) == 1, "Y5 geri okuma FAIL -> ilk dilde DUR")
    ok(any(x["durum"] == "FAIL" for x in sn) and not any(x["durum"] == "PASS" for x in sn), "Y5 SONUC'ta FAIL satiri, PASS yok")
    y5 = json.loads((d / "o5" / "YEDEK.json").read_text())
    ok(POSTER in y5 and "de" in y5[POSTER] and y5[POSTER]["de"]["title"] is None, "Y5 yarim ilanin yedegi YEDEK.json'da (O1)")
    # Y5b yedek PUT'tan ONCE diskte: PUT sirasinda YEDEK.json okunur
    s5b = Sunucu()
    eski_istek = s5b.istek
    gorulen = []

    def istek_izle(method, url, **kw):
        if method.upper() == "PUT":
            yy = d / "o5b" / "YEDEK.json"
            gorulen.append(yy.exists() and "de" in json.loads(yy.read_text()).get(POSTER, {}))
        return eski_istek(method, url, **kw)
    s5b.istek = istek_izle
    r, _ = kos(s5b, kok, d / "o5b", ids=(POSTER,), diller=("de",))
    ok(r == "gecti" and gorulen == [True], "Y5b YEDEK.json PUT'tan once diskte (O1)")
    # Y5c yazim sonrasi state active degil -> DUR (D1)
    s5c = Sunucu(put_sonra_state="inactive")
    r, _ = kos(s5c, kok, d / "o5c", ids=(POSTER,), diller=("de",))
    ok(r.startswith("DUR:") and "yazim sonrasi state" in r
       and json.loads((d / "o5c" / "durum.json").read_text())["tamam"] == [], "Y5c yazim sonrasi state inactive -> DUR (D1)")
    # Y5d Etsy etiket sirasini degistirirse PASS (sirasiz), harf farki FAIL (D2)
    r, _ = kos(Sunucu(etiket_ters=True), kok, d / "o5d", ids=(POSTER,), diller=("de",))
    ok(r == "gecti", "Y5d etiket sirasi farkli -> PASS (D2)")
    ok(not C.ayni({"title": "a", "description": "b", "tags": ["X"]}, {"title": "a", "description": "b", "tags": ["x"]}), "Y5d etiket harf farki -> ayni degil")
    # Y6 state inactive -> DUR
    s6 = Sunucu(state="inactive")
    r, _ = kos(s6, kok, d / "o6")
    ok(r.startswith("DUR:") and "state" in r and not yazmalar(s6), "Y6 inactive ilan -> DUR")
    # Y7 kota dusuk -> DUR
    s7 = Sunucu(rem=C.ilan_istek(2) + 9)
    r, _ = kos(s7, kok, d / "o7")
    ok(r.startswith("DUR:") and "kota" in r and not yazmalar(s7), "Y7 kota = en kotu ilan + 9 -> DUR (O2)")
    s7b = Sunucu(rem=C.ilan_istek(2) + 10)
    a7b = api_kur(s7b)
    try:
        C.kota(a7b, C.ilan_istek(2))
        ok(True, "Y7b kota = en kotu ilan + 10 -> baslar")
    except SystemExit:
        ok(False, "Y7b kota = en kotu ilan + 10 -> baslar")
    ok(C.ilan_istek(9) >= 2 + 9 * 5, "Y7c 9 dil en kotu tahmin >= 47 (O2)")
    # Y7h remaining None ile baslayan istemci (gercek kosu gibi): 1. ilan PUT'tan once kota kapisi DUR
    s7h = Sunucu(rem=C.ilan_istek(2) + 9)
    a7h = api_kur(s7h)
    a7h.remaining = None
    try:
        C.yaz(a7h, "9", d / "o7h", [POSTER, DIJ_ID], ["de", "ru"], veri_kok=kok, bekle=0)
        r = "gecti"
    except SystemExit as e:
        r = "DUR:" + str(e)
    ok(r.startswith("DUR:") and "kota" in r and not yazmalar(s7h), "Y7h kalan None ile baslangic, dusuk kota -> 1. ilan PUT'tan once DUR")
    # Y7d O4: durum.json dilleri farkli -> DUR; durum dosyasi yok -> DUR
    r, _ = kos(Sunucu(), kok, d / "o7d", diller=("de",), durum=d / "o1" / "durum.json")
    ok(r.startswith("DUR:") and "dilleri" in r, "Y7d durum dilleri farkli -> DUR (O4)")
    r, _ = kos(Sunucu(), kok, d / "o7e", durum=d / "yok.json")
    ok(r.startswith("DUR:") and "durum dosyasi yok" in r, "Y7e durum dosyasi yok -> DUR")
    # Y7f D3: hepsi pilot PASS olmadan DUR; pilot durum'u ile gecer
    s7f = Sunucu()
    r, _ = kos(s7f, kok, d / "o7f", pilot_sart=True)
    ok(r.startswith("DUR:") and "pilot" in r and not s7f.log, "Y7f hepsi pilotsuz -> DUR (D3)")
    C.PILOT, eski_pilot = (POSTER, DIJ_ID), C.PILOT
    r, _ = kos(Sunucu(), kok, d / "o7g", durum=d / "o1" / "durum.json", pilot_sart=True)
    C.PILOT = eski_pilot
    ok(r == "gecti", "Y7g hepsi pilot durum'u ile -> gecer")
    # Y8 dosya sha manifestle ayni degil -> DUR (hic istek yok)
    kok8 = d / "v8"
    veri_kur(kok8)
    bozuk = json.loads((kok8 / "CEVIRI_de.json").read_text(encoding="utf-8"))
    bozuk[0]["title"] += " x"
    (kok8 / "CEVIRI_de.json").write_text(json.dumps(bozuk, ensure_ascii=False), encoding="utf-8")
    s8 = Sunucu()
    r, _ = kos(s8, kok8, d / "o8", diller=("de",))
    ok(r.startswith("DUR:") and "manifest" in r and not s8.log, "Y8 CEVIRI sha != manifest -> DUR")
    # Y9 (KARARLAR_20261216_14) RU Lena sha kapisi yok: RU de manifest sha kapisindan gecer; RU dosyasi manifestten farkliysa DUR
    kok9 = d / "v9"
    veri_kur(kok9)
    ru2 = json.loads((kok9 / "CEVIRI_ru.json").read_text(encoding="utf-8"))
    ru2[1]["title"] += " x"
    (kok9 / "CEVIRI_ru.json").write_text(json.dumps(ru2, ensure_ascii=False), encoding="utf-8")
    s9 = Sunucu()
    r, _ = kos(s9, kok9, d / "o9")
    ok(r.startswith("DUR:") and "CEVIRI_ru.json" in r and "manifest" in r and not s9.log, "Y9 RU sha != manifest -> DUR (RU dahil)")
    # Y9b (16 Ara inceleme O1): manifest de guncellense RU Merkez onayli sha degilse DUR
    onay = C.RU_ONAY_KANONIK
    veri_kur(kok9, {"de": CEV["de"], "ru": ru2})
    C.RU_ONAY_KANONIK = onay
    s9b = Sunucu()
    r, _ = kos(s9b, kok9, d / "o9b")
    ok(r.startswith("DUR:") and "RU_ONAY_KANONIK" in r and not s9b.log, "Y9b RU manifest guncel ama onayli sha degil -> DUR (O1)")
    # Y10 ARTWORK NOTE'suz ceviri -> AI beyan kapisi (ortak istemci) PUT'u gondermez
    kok10 = d / "v10"
    de2 = [dict(x, description=x["description"].replace(NOT["de"], "")) for x in CEV["de"]]
    veri_kur(kok10, {"de": de2})
    s10 = Sunucu()
    r, _ = kos(s10, kok10, d / "o10", diller=("de",))
    ok(r.startswith("DUR:") and "ARTWORK NOTE beyani yok" in r and not yazmalar(s10), "Y10 ARTWORK NOTE yok -> PUT oncesi ceviri kapisi, yazma yok")
    E.BEYAN_HATA.clear()   # beklenen engel; atexit cikis kodunu bozmasin
    veri_kur(kok)
    # Y11 izin listesi: ceviri disi yazma ve denetim istemcisinde her yazma gonderilmeden DUR
    s11 = Sunucu()
    a11 = api_kur(s11)
    for f, ad in ((lambda: a11.patch(f"/shops/9/listings/{POSTER}", {"state": "inactive"}), "PATCH ilan"),
                  (lambda: a11.put(f"/shops/9/listings/{POSTER}/translations/en", {"title": "x"}), "PUT en"),
                  (lambda: a11.delete(f"/shops/9/listings/{POSTER}/translations/de"), "DELETE ceviri"),
                  (lambda: api_kur(s11, yazim=False).put(f"/shops/9/listings/{POSTER}/translations/de", {"title": "x"}), "denetim PUT")):
        try:
            f()
            ok(False, f"Y11 {ad} DUR vermeli")
        except SystemExit as e:
            ok("izin listesi" in str(e) and not s11.log, f"Y11 {ad} -> DUR, istek yok")
    # Y12 onay ortami yoksa main DUR (token / ag yok)
    eski_argv, eski_env = sys.argv, os.environ.pop("ILAN_CEVIRI_ONAY", None)
    for env, ad in ((None, "yok"), ("ILAN_CEVIRI_PILOT", "pilot onayi ile hepsi")):
        if env:
            os.environ["ILAN_CEVIRI_ONAY"] = env
        sys.argv = ["ilan_ceviri.py", "--yaz", "hepsi"]
        try:
            C.main()
            ok(False, f"Y12 onay {ad} -> DUR vermeli")
        except SystemExit as e:
            ok("onayi yok" in str(e), f"Y12 onay {ad} -> DUR")
    sys.argv = eski_argv
    os.environ.pop("ILAN_CEVIRI_ONAY", None)
    # Y13 gercek veri: 9 dil sha kapisi gecer, RU onayli sabit, 9 dilin hepsinde ARTWORK NOTE, pilotlar manifestte
    C.RU_ONAY_KANONIK = "0fe5312f6179ecd65a5b0b99e7a5a524c319d39e429295a69257ce384c22b42d"
    man, veri = C.veri_yukle(C.DILLER)
    ok(len(man["en"]) == 156 and all(len(veri[x]) == 156 for x in C.DILLER), "Y13 gercek veri 156 x 9, sha kapisi gecer")
    with E.artwork_kabul():
        ok(all(E.beyan_var(v["description"], x) for x in C.DILLER for v in veri[x].values()), "Y13 9 dilde ARTWORK NOTE var")
    ok(not E.beyan_var(veri["de"][POSTER]["description"], "de"), "Y13 baglam disinda DE beyan sayilmaz (kapi gevsemedi)")
    ok(all(p in man["en"] for p in C.PILOT) and len(C.PILOT) == 1, "Y13 tek pilot ilan, manifestte")
    # Y14 O3 (KARARLAR_20261206_141 m5): RU ARTWORK NOTE yalniz artwork_kabul icinde beyan; disinda RU kapisi eski (AI cumlesi)
    ru_not = "metin.\n\n" + E.ARTWORK_NOTE["ru"]
    ok(not E.beyan_var(ru_not, "ru"), "Y14 RU + ARTWORK NOTE baglam disi -> beyan degil")
    with E.artwork_kabul():
        ok(E.beyan_var(ru_not, "ru"), "Y14 RU + ARTWORK NOTE artwork_kabul icinde -> beyan (karar 141 m5, fiziksel + dijital)")
    ok(E.beyan_var("x " + E.AI_BEYAN["ru"], "ru"), "Y14 RU AI cumlesi baglam disi hala gecer (eski davranis)")
    # Y15 O3: karar 4 (beyansiz eski ceviri ayniysa gec) yalniz RU; DE'de artwork_kabul icinde bile DUR
    os.environ["RU_BEYANSIZ_CSV"] = str(d / "RU_BEYANSIZ.csv")      # yan etki gecici klasorde
    for dil_, bek in (("de", False), ("ru", True)):
        E.BEYAN_HATA.clear()
        try:
            with E.artwork_kabul():
                E.ai_beyan_kapisi("PUT", f"/shops/9/listings/{DIJ_ID}/translations/{dil_}", {"description": "eski beyansiz"},
                                  canli_ceviri=lambda: "eski beyansiz", baslik="Aries and Taurus")
            gecti = True
        except SystemExit:
            gecti = False
        ok(gecti == bek, f"Y15 karar 4 {dil_}: {'gecer' if bek else 'DUR'}")
    E.BEYAN_HATA.clear()
    E.RU_BEYANSIZ.clear()
    os.environ.pop("RU_BEYANSIZ_CSV", None)

    # Y16 (16 Ara inceleme O2/O3): yazim aninda kalite kapilari; biri FAIL -> HIC PUT yok (ilan yarim kalmaz)
    def kapi_dene(ad, de_degis=None, ru_degis=None, ids=(POSTER,)):
        kk = d / ("v16_" + ad)
        de_ = [dict(x, **(de_degis(x) if de_degis else {})) for x in CEV["de"]]
        ru_ = [dict(x, **(ru_degis(x) if ru_degis else {})) for x in CEV["ru"]]
        veri_kur(kk, {"de": de_, "ru": ru_})
        sv = Sunucu()
        rr, _ = kos(sv, kk, d / ("o16_" + ad), ids=ids)
        ok(rr.startswith("DUR:") and "ceviri kapisi" in rr and not yazmalar(sv), f"Y16 {ad} -> PUT oncesi DUR, hic yazma yok")
    kapi_dene("ru_premium_de_temiz", ru_degis=lambda x: {"title": x["title"] + " premium"})
    kapi_dene("etiket_25", de_degis=lambda x: {"tags": ["a" * 25, "zwei"]})
    kapi_dene("etiket_fazla", de_degis=lambda x: {"tags": x["tags"] + ["drei"]})
    kapi_dene("etiket_tekrar", de_degis=lambda x: {"tags": ["zwei", "zwei"]})
    kapi_dene("baslik_141", de_degis=lambda x: {"title": "x" * 141})
    kapi_dene("award", de_degis=lambda x: {"title": x["title"] + " Award Plaque"})
    kapi_dene("KI", de_degis=lambda x: {"description": "Mit KI erstellt.\n\n" + NOT["de"]})
    kapi_dene("hahnemuhle", de_degis=lambda x: {"description": "Hahnemühle Papier.\n\n" + NOT["de"]})
    kapi_dene("sayi_fazla", de_degis=lambda x: {"description": "In 9 Tagen.\n\n" + NOT["de"]})
    kapi_dene("paragraf", de_degis=lambda x: {"description": "a\n\nb\n\nc\n\nd\n\n" + NOT["de"]})
    kapi_dene("yer_tutucu", de_degis=lambda x: {"title": "{A} titel"})
    kapi_dene("dijitalde_poster", de_degis=lambda x: {"title": x["title"] + " Poster wird versendet"}, ids=(DIJ_ID,))
    kapi_dene("fizikselde_download", de_degis=lambda x: {"title": x["title"] + " Download"})
    veri_kur(kok)
    # Y17 (16 Ara inceleme D3): onayli tam cumle denetim izinden cikar; ayni kelime baska cumlede yine bulgu
    il_d = {"tur": "dijital", "description": "x"}
    ok(C.degerlendir(il_d, "de", {"title": "t", "description": "x\n\n⭐ Es wird nichts verschickt.", "tags": ["a"]})["durum"] == "UYUMLU_GORUNUYOR",
       "Y17 onayli olumsuz cumle (de dijital) bulgu vermez")
    ok(C.degerlendir(il_d, "de", {"title": "t", "description": "x\n\nDas Poster wird verschickt.", "tags": ["a"]})["durum"] == "UYUMSUZ",
       "Y17 baska cumlede 'verschickt' yine bulgu")
    ok(C.degerlendir(il_d, "de", {"title": "t", "description": "x\n\ny", "tags": ["poster deko"]})["durum"] == "UYUMSUZ",
       "Y17 etikette fiziksel izi de aranir")

    # M mutasyonlar: kontrol kaldirilinca ilgili test KIRILMALI
    kaynak = (pathlib.Path(__file__).resolve().parent / "ilan_ceviri.py").read_text(encoding="utf-8")

    def mutant(eski, yeni_):
        assert kaynak.count(eski) == 1, eski
        mk = type(sys)("ilan_ceviri_mut")
        mk.__dict__["__file__"] = C.__file__
        exec(compile(kaynak.replace(eski, yeni_), "mut", "exec"), mk.__dict__)
        mk.RU_ONAY_KANONIK = C.RU_ONAY_KANONIK
        return mk
    veri_kur(kok)
    m1 = mutant('raise SystemExit(f"DUR: ilan {lid} canli EN metni', 'print(f"DUR: ilan {lid} canli EN metni')
    s = Sunucu(en_kayma=True); r, _ = kos(s, kok, d / "m1", mod=m1)
    ok(bool(yazmalar(s)), "M1 EN kontrolu kaldirilinca Y4 kirilir (yazma olur)")
    m2 = mutant("            if ayni(son, h):", "            if True:")
    s = Sunucu(bozuk_okuma=True); r, _ = kos(s, kok, d / "m2", mod=m2)
    ok(r == "gecti", "M2 geri okuma kontrolu kaldirilinca Y5 kirilir")
    m3 = mutant("        with E.artwork_kabul():\n            api.put(", "        if True:\n            api.put(")
    s = Sunucu(); r, _ = kos(s, kok, d / "m3", diller=("de",), mod=m3)
    ok("AI beyan kapisi" in r and not yazmalar(s), "M3 artwork_kabul kaldirilinca yazim beyan kapisinda durur (baglam disinda kapi eski davranis)")
    E.BEYAN_HATA.clear()
    m4 = mutant("E.RU_POSTER_IZIN[lid] = E.ozet(h[\"description\"])", "pass")
    s = Sunucu(); r, _ = kos(s, kok, d / "m4", ids=(POSTER,), diller=("ru",), mod=m4)
    ok(r.startswith("DUR:") and "RU yazim kapisi" in r and not yazmalar(s), "M4 RU izni yoksa RU poster kapisi durdurur")
    m6 = mutant('    if st != "active":\n        satir.append', '    if False:\n        satir.append')
    s = Sunucu(put_sonra_state="inactive"); r, _ = kos(s, kok, d / "m6", ids=(POSTER,), diller=("de",), mod=m6)
    ok(r == "gecti", "M6 yazim sonrasi state kontrolu kaldirilinca Y5c kirilir (D1)")
    m7 = mutant("        if yedek_yol:  ", "        if False:  ")
    gor7 = []
    s7m = Sunucu()
    def izle7(method, url, **kw):
        if method.upper() == "PUT":
            gor7.append((d / "m7b" / "YEDEK.json").exists())
        return Sunucu.istek(s7m, method, url, **kw)
    s7m.istek = izle7
    kos(s7m, kok, d / "m7b", ids=(POSTER,), diller=("de",), mod=m7)
    ok(gor7 == [False], "M7 PUT oncesi yedek yazimi kaldirilinca Y5b kirilir (O1)")
    # M10 (16 Ara O2/O3): PUT oncesi ceviri kapisi kaldirilinca Y16 kirilir (ru yasak ifadesine kadar de yazilir)
    m10 = mutant("    if hata:\n        raise SystemExit(f\"DUR: ilan {lid} ceviri kapisi", "    if False:\n        raise SystemExit(f\"DUR: ilan {lid} ceviri kapisi")
    kok10m = d / "v10m"
    veri_kur(kok10m, {"de": CEV["de"], "ru": [dict(x, title=x["title"] + " premium") for x in CEV["ru"]]})
    m10.RU_ONAY_KANONIK = C.RU_ONAY_KANONIK
    s = Sunucu(); r, _ = kos(s, kok10m, d / "m10", ids=(POSTER,), mod=m10)
    ok(bool(yazmalar(s)), "M10 PUT oncesi tum dil kapisi kaldirilinca Y16 kirilir (de yazilir, ilan yarim)")
    veri_kur(kok)
    m8 = mutant('        if durum.get("diller") != list(diller):', '        if False:')
    r, _ = kos(Sunucu(), kok, d / "m8", diller=("de",), durum=d / "o1" / "durum.json", mod=m8)
    ok(not r.startswith("DUR:"), "M8 dil kontrolu kaldirilinca Y7d kirilir (O4)")
    m9 = mutant("    if pilot_sart and not all(", "    if False and not all(")
    s = Sunucu(); r, _ = kos(s, kok, d / "m9", pilot_sart=True, mod=m9)
    ok(r == "gecti", "M9 pilot sarti kaldirilinca Y7f kirilir (D3)")
    eck = (pathlib.Path(__file__).resolve().parent / "etsy_common.py").read_text(encoding="utf-8")
    assert eck.count('if m_c and dil == "ru" and canli_ceviri') == 1
    me = type(sys)("etsy_common_mut")
    me.__dict__["__file__"] = E.__file__
    exec(compile(eck.replace('if m_c and dil == "ru" and canli_ceviri', 'if m_c and canli_ceviri'), "ec_mut", "exec"), me.__dict__)
    os.environ["RU_BEYANSIZ_CSV"] = str(d / "RU_BEYANSIZ_m.csv")
    try:
        with me.artwork_kabul():
            me.ai_beyan_kapisi("PUT", f"/shops/9/listings/{DIJ_ID}/translations/de", {"description": "eski beyansiz"},
                               canli_ceviri=lambda: "eski beyansiz", baslik="Aries and Taurus")
        ok(True, "M10 karar 4 RU siniri kaldirilinca Y15 de kirilir (O3)")
    except SystemExit:
        ok(False, "M10 karar 4 RU siniri kaldirilinca Y15 de kirilir (O3)")
    me.BEYAN_HATA.clear()
    me.RU_BEYANSIZ.clear()
    os.environ.pop("RU_BEYANSIZ_CSV", None)
    m11 = mutant('''    L = api.get(f"/listings/{lid}") or {}
    kota(api, ilan_istek(len(diller)))''', '''    kota(api, ilan_istek(len(diller)))
    L = api.get(f"/listings/{lid}") or {}''')
    s = Sunucu(rem=C.ilan_istek(2) + 9)
    a11m = api_kur(s)
    a11m.remaining = None
    try:
        m11.yaz(a11m, "9", d / "m11", [POSTER], ["de", "ru"], veri_kok=kok, bekle=0)
    except SystemExit:
        pass
    ok(bool(yazmalar(s)), "M11 kota eski sirada (GET'ten once) -> Y7h kirilir (PUT gider)")
    m5 = mutant('ok = yazim and m == "PUT" and', 'ok = True or')
    s = Sunucu()
    api_kur(s)
    a5 = m5.kilitli_istemci(Depo(), True)
    a5.pace, a5.remaining = 0, 500
    try:
        a5.put(f"/shops/9/listings/{POSTER}/translations/en", {"title": "x", "tags": "a"})
    except SystemExit:
        pass
    ok(("PUT", f"/shops/9/listings/{POSTER}/translations/en") in yazmalar(s), "M5 izin listesi gevseyince istek sunucuya gider (Y11 kirilir)")

print(f"SONUC {'FAIL ' + str(HATA) if HATA else 'PASS'}")
sys.exit(1 if HATA else 0)
