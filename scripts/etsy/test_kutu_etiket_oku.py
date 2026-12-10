#!/usr/bin/env python3
"""kutu_etiket_oku testi (10 Ara 2026): ag kapali, sahte Etsy istemcisi. Bilinen PASS (78 + 78 satir, eski -> yeni etiket, ayni burc
(Left) / (Right), kart 03 gorsel no, yalniz GET) + bilinen FAIL (2 soruluk ilan 'not' alaninda DUR; hedef etiket pod_listing_create ile ayni)."""
import csv, json, pathlib, socket, sys, tempfile

def _ag(*a, **k):
    raise AssertionError("gercek ag acilmaya calisildi")

socket.socket.connect = _ag; socket.create_connection = _ag
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import kutu_etiket_oku as K  # noqa: E402
import pod_listing_create as C  # noqa: E402
HATA = []

def kontrol(ad, kosul, ek=""):
    print(("PASS " if kosul else "FAIL ") + ad + (f" [{ek}]" if ek and not kosul else "")); HATA.append(ad) if not kosul else None

class Sahte:
    remaining = 5000
    def __init__(self, bozuk=None):
        self.cagri, self.bozuk = [], bozuk or set()
    def kota_kapisi(self, ne=""):
        pass
    def _q(self, lid):
        a, b = {**dict(K.ciftler(K.POSTER)), **dict(K.ciftler(K.DIJITAL))}[lid].split("_")
        n = ("Left name", "Right name", "Your message")
        q = [dict(question_id=i, question_type="text_input", question_text=t, instructions="x", required=False, max_allowed_characters=m)
             for i, (t, m) in enumerate(zip(n, (11, 11, 35)))]
        if lid in {x for x, _ in K.ciftler(K.DIJITAL)}:                   # dijital: Color / Size dropdown + 3 metin kutusu (5 soru)
            q = [dict(question_type="dropdown", question_text="Color", required=True, options=[]),
                 dict(question_type="dropdown", question_text="Size", required=True, options=[])] + q
        return q[:2] if lid in self.bozuk else q
    def get(self, path, params=None, ok404=False):
        self.cagri.append(("GET", path, params))
        p = path.strip("/").split("/")
        if p[0] == "shops" and len(p) == 2:
            return {"languages": ["en-US", "ru"]}
        if p[0] == "listings" and len(p) == 2:
            return {"listing_id": int(p[1]), "state": "active"}
        if p[-1] == "personalization":
            return {"personalization_questions": self._q(p[1])}
        if p[-1] == "images":
            return {"results": [dict(listing_image_id=int(p[1]) % 1000 * 10 + r, rank=r) for r in (1, 2, 3)]}
        if "translations" in p:
            return {"title": "t", "description": "d", "tags": []}
        raise AssertionError(path)

with tempfile.TemporaryDirectory() as t:
    s = Sahte(bozuk={"4570110641"})
    rc = K.main(api=s, shop="1", argv=["--out", t])
    P = list(csv.DictReader(open(pathlib.Path(t) / "KURU_POSTER.csv", encoding="utf-8")))
    D = list(csv.DictReader(open(pathlib.Path(t) / "DIJITAL.csv", encoding="utf-8")))
    kontrol("bilinen PASS: cikis 0, 78 poster + 78 dijital satir", rc == 0 and len(P) == 78 and len(D) == 78, f"{rc} {len(P)} {len(D)}")
    kontrol("yalniz GET istegi", all(m == "GET" for m, _, _ in s.cagri))
    r = {x["cift"]: x for x in P}
    kontrol("AQUARIUS_ARIES: Left name -> Name Under Aquarius, Right name -> Name Under Aries", r["AQUARIUS_ARIES"]["yeni_1"] == "Name Under Aquarius"
            and r["AQUARIUS_ARIES"]["yeni_2"] == "Name Under Aries" and r["AQUARIUS_ARIES"]["eski_1"] == "Left name")
    kontrol("LEO_LEO: (Left) / (Right)", r["LEO_LEO"]["yeni_1"] == "Name Under Leo (Left)" and r["LEO_LEO"]["yeni_2"] == "Name Under Leo (Right)")
    kontrol("hedef etiket pod_listing_create.personalization_questions ile ayni (78 cift)",
            all(list(K.hedef_etiketler(c)) == [q["question_text"] for q in C.personalization_questions(c)] for c in r))
    kontrol("kart 03 gorsel no (rank 3) yazildi", all(x["kart03_image_id"].endswith("3") for x in P))
    kontrol("bilinen FAIL: 2 soruluk ilan notta DUR", "DUR" in r["AQUARIUS_ARIES"]["not"] and r["AQUARIUS_ARIES"]["soru_sayisi"] == "2/2", r["AQUARIUS_ARIES"])
    kontrol("eski required False -> degisim True (78/78)", all(x["degisim"] == "True" for x in P))
    kontrol("dijital: dropdown sayilmaz, 3/5 metin kutusu, eski_1 Left name", all(x["soru_sayisi"] == "3/5" and x["eski_1"] == "Left name" for x in D), D[0])
    c = json.loads((pathlib.Path(t) / "CEVIRI.json").read_text(encoding="utf-8"))
    kontrol("ceviri: en disi dil ru, yoklama bir kez", c["diller"] == ["ru"] and list(c["yoklama"]) == ["ru"]
            and sum(1 for _, p, pr in s.cagri if p.endswith("/personalization") and pr) == 1, c)
    kontrol("yedek 156 ham dosya", len(list((pathlib.Path(t) / "YEDEK").glob("*.json"))) == 156)
print("kutu_etiket_oku testi: %d FAIL" % len(HATA))
sys.exit(1 if HATA else 0)
