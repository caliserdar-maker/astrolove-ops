#!/usr/bin/env python3
"""kutu_etiket_yaz testi (10 Ara 2026): ag kapali, sahte Etsy (kisisellestirme sorulari, state, kota). Bilinen PASS: kuru (yalniz GET),
yazim (tek POST, yalniz etiket + required degisir, talimat / max / tip / sira aynen; geri okuma), zaten hedefte ATLA, ayni burc (Left) / (Right),
dijital ilanda dropdown'lar aynen. Bilinen FAIL: dijital ilan id, > 10 ilan, --pilot 2 ilan, state draft, 2 metin kutusu, bilinmeyen etiket,
geri okuma farki, kota < 50 (yazim yok), sonraki ilan yazilmaz.
#126 inceleme (10 Ara): kota ilk yanittan once None (gercek istemci gibi) -> ilk okuma 31 DUR; baslik hic yok DUR; yazim aninda < 50 DUR;
pilot yalniz PILOT_ID; parti pilot kaydi olmadan / gecersiz kayitla / pilot canlida hedefte degilken DUR; geri okuma ONCE yedegiyle (yalniz
etiket + required degisir; N4b / N15 benzeri bozulmalar yakalanir); ONCE yedegi POST'tan ONCE yazilir ve canliyla ayni (N7); yazim sonrasi
state draft DUR (N8); ayni burcta iki ozdes "Name under X" DUR."""
import copy, csv, json, pathlib, socket, sys, tempfile

def _ag(*a, **k):
    raise AssertionError("gercek ag acilmaya calisildi")

socket.socket.connect = _ag; socket.create_connection = _ag
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import kutu_etiket_yaz as Y  # noqa: E402
HATA = []

def kontrol(ad, kosul, ek=""):
    print(("PASS " if kosul else "FAIL ") + ad + (f" [{ek}]" if ek and not kosul else "")); HATA.append(ad) if not kosul else None

P = Y.poster_ciftleri()
LID = {c: l for l, c in P.items()}
NI = "Up to 11 letters. Printed in capitals."
MI = "Up to 35 characters, including spaces. Printed as you type it. No emoji."

def canli(adlar=("Left name", "Right name", "Your message"), req=False):
    return [dict(question_id=10 + i, question_type="text_input", question_text=t, instructions=ins, required=req, max_allowed_characters=m,
                 max_allowed_files=None, add_on_price=None) for i, (t, ins, m) in enumerate(zip(adlar, (NI, NI, MI), (11, 11, 35)))]

class Sahte:
    """remaining: gercek istemci (etsy_common.Etsy) gibi ilk yanittan once None olabilir (kalan=None + ilk_okuma); basliksiz: hic okunmaz."""
    def __init__(self, kalan=5000, state="active", sorular=None, bozuk_geri=False, ilk_okuma=None, basliksiz=False, state_sonra=None,
                 db=None, out=None):
        self.remaining, self.state, self.cagri, self.bozuk_geri = kalan, state, [], bozuk_geri
        self.ilk_okuma, self.basliksiz, self.state_sonra, self.out = ilk_okuma, basliksiz, state_sonra, out
        self.db = copy.deepcopy(db) if db else {}
        self.sorular = sorular
        self.once_post, self.govde = {}, {}
    def kota_kapisi(self, ne=""):
        if self.remaining is not None and self.remaining < 10:
            raise SystemExit("DUR: kota sert tabani")
    def _yanit(self):
        if self.basliksiz:
            return
        self.remaining = (self.ilk_okuma if self.ilk_okuma is not None else 5000) if self.remaining is None else self.remaining - 1
    def get(self, path, params=None, ok404=False):
        self.cagri.append(("GET", path)); self._yanit()
        p = path.strip("/").split("/")
        if len(p) == 2:
            return {"listing_id": int(p[1]), "state": self.state_sonra if (self.state_sonra and p[1] in self.db) else self.state}
        if p[-1] == "personalization":
            q = self.db.get(p[1])
            if q is None:
                q = copy.deepcopy(self.sorular) if self.sorular is not None else canli()
            if self.bozuk_geri and p[1] in self.db:
                q = copy.deepcopy(q); q[0]["instructions"] = "degisti"
            return {"personalization_questions": q}
        raise AssertionError(path)
    def post_json(self, path, body):
        self.cagri.append(("POST", path))
        lid = path.split("/")[4]
        f = pathlib.Path(self.out) / "ONCE" / f"{lid}.json" if self.out else None
        self.govde[lid] = copy.deepcopy(body["personalization_questions"])
        self.once_post[lid] = json.loads(f.read_text(encoding="utf-8")) if f and f.is_file() else None   # N7: POST aninda ONCE var mi
        self._yanit()
        self.db[lid] = [dict(question_id=99 + i, **{"max_allowed_files": None, "add_on_price": None, **x})   # Etsy GET bos alanlari null doner
                        for i, x in enumerate(copy.deepcopy(body["personalization_questions"]))]
        return {}

def kos(ids, *bay, kanit=None, **kw):
    with tempfile.TemporaryDirectory() as t:
        s = Sahte(out=t, **kw)
        if kanit is not None:
            bay = (*bay, "--pilot-kanit", pilot_kayit(pathlib.Path(t) / "_pilot", **kanit))
        try:
            rc = Y.main(api=s, shop="1", argv=["--ids", ",".join(ids), "--out", t, *bay])
        except SystemExit as e:
            rc = str(e)
        f = pathlib.Path(t) / "SONUC.csv"
        rows = list(csv.DictReader(open(f, encoding="utf-8"))) if f.exists() else []
    return rc, rows, s

def pilot_kayit(d, durum="YAZILDI", geri="True", lid=None, satir=1, once=True, sonra=True):
    d.mkdir(parents=True, exist_ok=True)
    lid = lid or Y.PILOT_ID
    with open(d / "SONUC.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=Y.SUTUN); w.writeheader()
        for _ in range(satir):
            w.writerow(dict(listing_id=lid, cift=P.get(lid, ""), durum=durum, geri_okuma=geri))
    for alt, var in (("ONCE", once), ("SONRA", sonra)):
        (d / alt).mkdir(exist_ok=True)
        if var:
            (d / alt / f"{lid}.json").write_text(json.dumps({"personalization_questions": canli()}), encoding="utf-8")
    return str(d)

GV = LID["GEMINI_VIRGO"]; LL = LID["LEO_LEO"]; AR = LID["AQUARIUS_ARIES"]
kontrol("pilot ilan GEMINI_VIRGO (Merkez onayi c)", Y.PILOT_ID == GV == "4570155327")
PILOT_HEDEF = {GV: [dict(question_id=99 + i, **x) for i, x in enumerate(
    [Y.temiz(q) for q in canli(("Name Under Gemini", "Name Under Virgo", "Your message"), req=True)])]}
rc, rows, s = kos([GV, LL])
kontrol("bilinen PASS kuru: cikis 0, yalniz GET, 2 satir KURU", rc == 0 and all(m == "GET" for m, _ in s.cagri) and [r["durum"] for r in rows] == ["KURU", "KURU"], rows)
kontrol("kuru tablo: GEMINI_VIRGO Left name -> Name Under Gemini, required -> True", rows[0]["eski_1"] == "Left name" and rows[0]["yeni_1"] == "Name Under Gemini"
        and rows[0]["yeni_2"] == "Name Under Virgo" and rows[0]["eski_required"] == "False|False|False")
kontrol("kuru tablo: LEO_LEO (Left) / (Right)", rows[1]["yeni_1"] == "Name Under Leo (Left)" and rows[1]["yeni_2"] == "Name Under Leo (Right)")
rc, rows, s = kos([GV], "--yaz", "--pilot")
post = [x for x in s.cagri if x[0] == "POST"]
yaz = s.govde.get(GV) or []
kontrol("bilinen PASS pilot yazim: tek POST, geri okuma True", rc == 0 and len(post) == 1 and rows[0]["durum"] == "YAZILDI" and rows[0]["geri_okuma"] == "True", (rc, rows))
kontrol("N7: ONCE yedegi POST'tan ONCE yazildi ve canli okumayla ayni", s.once_post.get(GV) == {"personalization_questions": canli()}, s.once_post)
kontrol("yazilan: yalniz etiket + required; talimat / max / tip / sira aynen; question_id gitmez",
        [(x["question_text"], x["required"], x["instructions"], x["max_allowed_characters"], x["question_type"]) for x in yaz]
        == [("Name Under Gemini", True, NI, 11, "text_input"), ("Name Under Virgo", True, NI, 11, "text_input"), ("Your message", True, MI, 35, "text_input")]
        and not any("question_id" in x for x in yaz) and "max_allowed_files" not in yaz[0] and "options" not in yaz[0], yaz)
hedef = canli(("Name Under Gemini", "Name Under Virgo", "Your message"), req=True)
rc, rows, s = kos([GV], "--yaz", "--pilot", sorular=hedef)
kontrol("bilinen PASS: zaten hedefte -> ATLA, POST yok", rc == 0 and rows[0]["durum"].startswith("ATLA") and not any(m == "POST" for m, _ in s.cagri), rows)
dj = [dict(question_id=1, question_type="dropdown", question_text="Color", required=True, options=[{"label": "Midnight Blue", "option_id": 5}]),
      dict(question_id=2, question_type="dropdown", question_text="Size", required=True, options=[{"label": "8x10 in"}])] + canli()
rc, rows, s = kos([AR], "--yaz", sorular=dj, kanit={}, db=PILOT_HEDEF)
kontrol("dropdown'lu yapi: dropdown aynen (yalniz label), metin kutulari yeni", rc == 0 and [x["question_text"] for x in s.db[AR]]
        == ["Color", "Size", "Name Under Aquarius", "Name Under Aries", "Your message"] and s.govde[AR][0]["options"] == [{"label": "Midnight Blue"}], (rc, s.db.get(AR)))
djx = copy.deepcopy(dj); djx[0]["options"][0]["add_on_price"] = 3
rc, rows, s = kos([AR], "--yaz", sorular=djx, kanit={}, db=PILOT_HEDEF)
kontrol("bilinen FAIL: dropdown seceneginde label disi alan (yazimda dusurulur) -> ONCE farki DUR", rc == 1 and rows[0]["geri_okuma"] == "False", rows)
# bilinen FAIL
dij = next(iter(l for l, _ in Y.csv.reader(open(Y.KOK / "data" / "pod" / "dijital78_ids.csv")) if l.isdigit()))
for ad, ids, bay, kw, bek in (
        ("dijital ilan id", [dij], ["--yaz"], {}, "dijital"),
        ("11 ilan yazim", list(P)[:11], ["--yaz"], {}, "en cok 10"),
        ("--pilot 2 ilan", [GV, LL], ["--yaz", "--pilot"], {}, "pilot tek"),
        ("tekrarli id", [GV, GV], [], {}, "tekrarli"),
        ("pilot baska ilan", [LL], ["--yaz", "--pilot"], {}, "pilot yalniz"),
        ("parti, pilot kaydi yok", [LL, AR], ["--yaz"], {}, "pilot kaydi"),
        ("parti, pilot kaydi KURU", [LL], ["--yaz"], dict(kanit=dict(durum="KURU")), "gecersiz"),
        ("parti, pilot geri okuma False", [LL], ["--yaz"], dict(kanit=dict(geri="False")), "gecersiz"),
        ("parti, pilot kaydi baska ilan", [LL], ["--yaz"], dict(kanit=dict(lid=LL)), "gecersiz"),
        ("parti, pilot kaydi 2 satir", [LL], ["--yaz"], dict(kanit=dict(satir=2)), "gecersiz"),
        ("parti, pilot ONCE yedegi yok", [LL], ["--yaz"], dict(kanit=dict(once=False)), "ONCE"),
        ("parti, pilot SONRA yedegi yok", [LL], ["--yaz"], dict(kanit=dict(sonra=False)), "SONRA"),
        ("pilot + pilot-kanit birlikte", [GV], ["--yaz", "--pilot"], dict(kanit={}), "birlikte")):
    rc, rows, s = kos(ids, *bay, **kw)
    kontrol(f"bilinen FAIL: {ad} -> DUR, istek yok", isinstance(rc, str) and bek in rc and not s.cagri, rc)
for ad, kw, bek in (("state draft", dict(state="draft"), "state"), ("2 metin kutusu", dict(sorular=canli()[:2]), "metin kutusu"),
                    ("bilinmeyen etiket", dict(sorular=canli(("Name on the left", "Name on the right", "Your message"))), "etiket"),
                    ("mesaj kutusu adi farkli", dict(sorular=canli(("Left name", "Right name", "Message"))), "Your message"),
                    ("geri okuma farki", dict(bozuk_geri=True), "geri okuma"), ("kota 49", dict(kalan=49), "kota")):
    rc, rows, s = kos([LL, AR], "--yaz", kanit={}, db=PILOT_HEDEF, **kw)
    posts = [x for x in s.cagri if x[0] == "POST"]
    kontrol(f"bilinen FAIL: {ad} -> cikis 1, DUR, ikinci ilan islenmez", rc == 1 and len(rows) == 1 and bek in rows[0]["not"]
            and len(posts) == (1 if ad == "geri okuma farki" else 0), (rc, rows, posts))
# bilinen PASS parti: gecerli pilot kaydi + pilot canlida hedefte -> 2 ilan yazilir, pilot ilana POST yok
rc, rows, s = kos([LL, AR], "--yaz", kanit={}, db=PILOT_HEDEF)
posts = [p_ for m, p_ in s.cagri if m == "POST"]
kontrol("bilinen PASS parti: pilot kaydi gecerli -> 2 YAZILDI, geri okuma True, pilot ilana POST yok", rc == 0
        and [r["durum"] for r in rows] == ["YAZILDI", "YAZILDI"] and all(r["geri_okuma"] == "True" for r in rows) and len(posts) == 2
        and not any(GV in p_ for p_ in posts) and s.cagri[0] == ("GET", f"/listings/{GV}/personalization"), (rc, rows, s.cagri[:2]))
rc, rows, s = kos([LL, AR], "--yaz", kanit={})
kontrol("bilinen FAIL parti: pilot ilan canlida hedefte degil -> DUR, yalniz pilot GET, POST yok", rc == 1 and not rows
        and s.cagri == [("GET", f"/listings/{GV}/personalization")], (rc, s.cagri))
# kota: gercek istemci gibi ilk yanittan once None
for ad, kw in (("kota None, ilk okuma 31", dict(kalan=None, ilk_okuma=31)), ("kota basligi hic yok (None kalir)", dict(kalan=None, basliksiz=True)),
               ("kota 51, yazim aninda 49", dict(kalan=51))):
    rc, rows, s = kos([GV], "--yaz", "--pilot", **kw)
    kontrol(f"bilinen FAIL: {ad} -> DUR, POST yok", rc == 1 and not any(m == "POST" for m, _ in s.cagri) and rows and "kota" in rows[0]["not"],
            (rc, rows, s.remaining))
rc, rows, s = kos([GV], "--yaz", "--pilot", kalan=None, ilk_okuma=60)
kontrol("bilinen PASS: kota None, ilk okuma 60 -> yazim", rc == 0 and rows[0]["durum"] == "YAZILDI", (rc, rows))
# N8: yazim sonrasi state draft
rc, rows, s = kos([GV], "--yaz", "--pilot", state_sonra="draft")
kontrol("bilinen FAIL N8: yazim sonrasi state draft -> geri okuma False, DUR", rc == 1 and rows[0]["geri_okuma"] == "False", rows)
# ONCE karsilastirmasi: POST govdesi bozulursa (temiz / hedef_sorular hatasi) geri okuma govdeyle ayni olsa da ONCE farki DUR
for ad, boz in (("talimat degisti", lambda o: o.update(instructions="x")), ("max degisti", lambda o: o.update(max_allowed_characters=20)),
                ("dropdown secenek etiketi", lambda o: o.get("options") and o["options"][0].update(label="Deep Black")),
                ("dropdown required", lambda o: o.get("question_type") == "dropdown" and o.update(required=False))):
    asil = Y.temiz
    def bozuk(x, _a=asil, _b=boz):
        o = _a(x); _b(o); return o
    Y.temiz = bozuk
    try:
        rc, rows, s = kos([GV], "--yaz", "--pilot", sorular=dj)
    finally:
        Y.temiz = asil
    kontrol(f"bilinen FAIL ONCE karsilastirmasi: {ad} -> DUR", rc == 1 and rows and rows[0]["geri_okuma"] == "False", (rc, rows))
O = dj
def d(f):
    x = copy.deepcopy(O); f(x); return x
kontrol("once_ile_ayni birim: yalniz etiket + required + question_id degisirse True",
        Y.once_ile_ayni(O, d(lambda x: [x[2].update(question_text="Name Under Gemini", required=True, question_id=555), x[0].update(question_id=7)])))
for ad, f in (("dropdown secenek eklendi", lambda x: x[0]["options"].append({"label": "Pure White"})),
              ("dropdown secenek ek alani (x)", lambda x: x[0]["options"][0].update(x=2)),
              ("dropdown etiketi", lambda x: x[1].update(question_text="Dimension")),
              ("dropdown required", lambda x: x[0].update(required=False)),
              ("metin kutusu talimati", lambda x: x[3].update(instructions="y")),
              ("metin kutusu max", lambda x: x[4].update(max_allowed_characters=40)),
              ("metin kutusu tipi", lambda x: x[2].update(question_type="dropdown")),
              ("add_on_price", lambda x: x[2].update(add_on_price=1)),
              ("sira degisti", lambda x: x.insert(0, x.pop(2))), ("soru eksik", lambda x: x.pop()),
              ("soru fazla", lambda x: x.append(copy.deepcopy(x[2])))):
    kontrol(f"once_ile_ayni birim FAIL: {ad}", not Y.once_ile_ayni(O, d(f)))
# ayni burc ozdes eski etiket
rc, rows, s = kos([LL], "--yaz", "--pilot", sorular=canli(("Name under Leo", "Name under Leo", "Your message")))
kontrol("bilinen FAIL: ayni burc iki ozdes 'Name under Leo' -> DUR (pilot kapisi once: istek yok)", rc != 0 and not s.cagri, rc)
rc, rows, s = kos([LL], sorular=canli(("Name under Leo", "Name under Leo", "Your message")))
kontrol("bilinen FAIL kuru: ayni burc iki ozdes 'Name under Leo' -> DUR, ayni etiket", rc == 1 and "ayni etiket" in rows[0]["not"], rows)
kontrol("eski_etiketler: ayni burcta yalniz Left/Right name; farkli burcta Name under ikilisi de",
        Y.eski_etiketler("LEO_LEO") == {("Left name", "Right name")} and ("Name under Gemini", "Name under Virgo") in Y.eski_etiketler("GEMINI_VIRGO"))
print("kutu_etiket_yaz testi: %d FAIL" % len(HATA))
sys.exit(1 if HATA else 0)
