#!/usr/bin/env python3
"""kutu_etiket_yaz testi (10 Ara 2026): ag kapali, sahte Etsy (kisisellestirme sorulari, state, kota). Bilinen PASS: kuru (yalniz GET),
yazim (tek POST, yalniz etiket + required degisir, talimat / max / tip / sira aynen; geri okuma), zaten hedefte ATLA, ayni burc (Left) / (Right),
dijital ilanda dropdown'lar aynen. Bilinen FAIL: dijital ilan id, > 10 ilan, --pilot 2 ilan, state draft, 2 metin kutusu, bilinmeyen etiket,
geri okuma farki, kota < 50 (yazim yok), sonraki ilan yazilmaz."""
import copy, csv, pathlib, socket, sys, tempfile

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
                 max_allowed_files=None, options=[]) for i, (t, ins, m) in enumerate(zip(adlar, (NI, NI, MI), (11, 11, 35)))]

class Sahte:
    def __init__(self, kalan=5000, state="active", sorular=None, bozuk_geri=False):
        self.remaining, self.state, self.cagri, self.bozuk_geri = kalan, state, [], bozuk_geri
        self.db = {}
        self.sorular = sorular
    def kota_kapisi(self, ne=""):
        if self.remaining < 10:
            raise SystemExit("DUR: kota sert tabani")
    def get(self, path, params=None, ok404=False):
        self.cagri.append(("GET", path)); self.remaining -= 1
        p = path.strip("/").split("/")
        if len(p) == 2:
            return {"listing_id": int(p[1]), "state": self.state}
        if p[-1] == "personalization":
            q = self.db.get(p[1])
            if q is None:
                q = copy.deepcopy(self.sorular) if self.sorular is not None else canli()
            if self.bozuk_geri and p[1] in self.db:
                q = copy.deepcopy(q); q[0]["instructions"] = "degisti"
            return {"personalization_questions": q}
        raise AssertionError(path)
    def post_json(self, path, body):
        self.cagri.append(("POST", path)); self.remaining -= 1
        lid = path.split("/")[4]
        self.db[lid] = [dict(question_id=99 + i, **x) for i, x in enumerate(copy.deepcopy(body["personalization_questions"]))]
        return {}

def kos(ids, *bay, **kw):
    s = Sahte(**kw)
    with tempfile.TemporaryDirectory() as t:
        try:
            rc = Y.main(api=s, shop="1", argv=["--ids", ",".join(ids), "--out", t, *bay])
        except SystemExit as e:
            rc = str(e)
        f = pathlib.Path(t) / "SONUC.csv"
        rows = list(csv.DictReader(open(f, encoding="utf-8"))) if f.exists() else []
    return rc, rows, s

GV = LID["GEMINI_VIRGO"]; LL = LID["LEO_LEO"]; AR = LID["AQUARIUS_ARIES"]
rc, rows, s = kos([GV, LL])
kontrol("bilinen PASS kuru: cikis 0, yalniz GET, 2 satir KURU", rc == 0 and all(m == "GET" for m, _ in s.cagri) and [r["durum"] for r in rows] == ["KURU", "KURU"], rows)
kontrol("kuru tablo: GEMINI_VIRGO Left name -> Name Under Gemini, required -> True", rows[0]["eski_1"] == "Left name" and rows[0]["yeni_1"] == "Name Under Gemini"
        and rows[0]["yeni_2"] == "Name Under Virgo" and rows[0]["eski_required"] == "False|False|False")
kontrol("kuru tablo: LEO_LEO (Left) / (Right)", rows[1]["yeni_1"] == "Name Under Leo (Left)" and rows[1]["yeni_2"] == "Name Under Leo (Right)")
rc, rows, s = kos([GV], "--yaz", "--pilot")
post = [x for x in s.cagri if x[0] == "POST"]
yaz = s.db.get(GV) or []
kontrol("bilinen PASS pilot yazim: tek POST, geri okuma True", rc == 0 and len(post) == 1 and rows[0]["durum"] == "YAZILDI" and rows[0]["geri_okuma"] == "True", (rc, rows))
kontrol("yazilan: yalniz etiket + required; talimat / max / tip / sira aynen; question_id gitmez",
        [(x["question_text"], x["required"], x["instructions"], x["max_allowed_characters"], x["question_type"]) for x in yaz]
        == [("Name Under Gemini", True, NI, 11, "text_input"), ("Name Under Virgo", True, NI, 11, "text_input"), ("Your message", True, MI, 35, "text_input")]
        and all(x["question_id"] >= 99 for x in yaz) and "max_allowed_files" not in yaz[0] and "options" not in yaz[0], yaz)
hedef = canli(("Name Under Gemini", "Name Under Virgo", "Your message"), req=True)
rc, rows, s = kos([GV], "--yaz", sorular=hedef)
kontrol("bilinen PASS: zaten hedefte -> ATLA, POST yok", rc == 0 and rows[0]["durum"].startswith("ATLA") and not any(m == "POST" for m, _ in s.cagri), rows)
dj = [dict(question_id=1, question_type="dropdown", question_text="Color", required=True, options=[{"label": "Midnight Blue", "x": 1}]),
      dict(question_id=2, question_type="dropdown", question_text="Size", required=True, options=[{"label": "8x10 in"}])] + canli()
rc, rows, s = kos([AR], "--yaz", sorular=dj)
kontrol("dropdown'lu yapi: dropdown aynen (yalniz label), metin kutulari yeni", rc == 0 and [x["question_text"] for x in s.db[AR]]
        == ["Color", "Size", "Name Under Aquarius", "Name Under Aries", "Your message"] and s.db[AR][0]["options"] == [{"label": "Midnight Blue"}], (rc, s.db.get(AR)))
# bilinen FAIL
dij = next(iter(l for l, _ in Y.csv.reader(open(Y.KOK / "data" / "pod" / "dijital78_ids.csv")) if l.isdigit()))
for ad, ids, bay, kw, bek in (
        ("dijital ilan id", [dij], ["--yaz"], {}, "dijital"),
        ("11 ilan yazim", list(P)[:11], ["--yaz"], {}, "en cok 10"),
        ("--pilot 2 ilan", [GV, LL], ["--yaz", "--pilot"], {}, "pilot tek"),
        ("tekrarli id", [GV, GV], [], {}, "tekrarli")):
    rc, rows, s = kos(ids, *bay, **kw)
    kontrol(f"bilinen FAIL: {ad} -> DUR, istek yok", isinstance(rc, str) and bek in rc and not s.cagri, rc)
for ad, kw, bek in (("state draft", dict(state="draft"), "state"), ("2 metin kutusu", dict(sorular=canli()[:2]), "metin kutusu"),
                    ("bilinmeyen etiket", dict(sorular=canli(("Name on the left", "Name on the right", "Your message"))), "etiket"),
                    ("mesaj kutusu adi farkli", dict(sorular=canli(("Left name", "Right name", "Message"))), "Your message"),
                    ("geri okuma farki", dict(bozuk_geri=True), "geri okuma"), ("kota 49", dict(kalan=49), "kota")):
    rc, rows, s = kos([GV, LL], "--yaz", **kw)
    posts = [x for x in s.cagri if x[0] == "POST"]
    kontrol(f"bilinen FAIL: {ad} -> cikis 1, DUR, ikinci ilan islenmez", rc == 1 and len(rows) == 1 and bek in rows[0]["not"]
            and len(posts) == (1 if ad == "geri okuma farki" else 0), (rc, rows, posts))
print("kutu_etiket_yaz testi: %d FAIL" % len(HATA))
sys.exit(1 if HATA else 0)
