#!/usr/bin/env python3
"""dijital_cift_toplu testi: ag KAPALI, gercek etsy_common istemcisi, ilan basina bir sahte Etsy (test_dijital_cift_sahte). Kullanim: python3 scripts/etsy/test_dijital_cift_toplu.py"""
import copy
import csv
import hashlib
import html
import io
import json
import os
import re
import socket
import sys
import tarfile
import tempfile
from pathlib import Path


def _ag_yok(*a, **k):
    raise AssertionError("gercek ag acilmaya calisildi")


socket.socket.connect = _ag_yok
socket.create_connection = _ag_yok
sys.path.insert(0, str(Path(__file__).resolve().parent))
import boga_basak_ilan as BB  # noqa: E402
import dijital_cift_toplu as T  # noqa: E402
import u2_env_koruma as EK  # noqa: E402
from test_dijital_cift_sahte import Sahte, Token  # noqa: E402

M, E, C, HATA, KOK = T.M, T.E, T.C, [], Path(__file__).resolve().parents[2]
PILOT = M.PLAN["ilanlar"]["4633975933"]          # canlidaki Boga-Basak dijital
ASIL = copy.deepcopy(T.TOPLU)
E.mask = lambda v: None
E.time.sleep = lambda n: None
os.environ.update(ETSY_API_KEY="k", ETSY_SHARED_SECRET="s", ETSY_SHOP_ID="1", TOKEN_FILE="yok")


def kontrol(ad, kosul):
    print(("PASS " if kosul else "FAIL ") + ad)
    if not kosul:
        HATA.append(ad)


# --- plan
RENK = ["Midnight Blue", "Deep Black", "Pure White", "Burgundy Night", "Emerald Night", "Light Cream"]
BOY = ["5x7 in", "8x10 in", "11x14 in", "12x16 in", "12x18 in", "16x20 in", "16x24 in", "18x24 in", "20x30 in", "24x36 in", "A4", "A3", "A2"]
P = [T.plan_kur(c) for g in ASIL["gruplar"].values() for c in g["ciftler"]]
A = json.dumps(ASIL, ensure_ascii=False)
kontrol("plan: grup 1 = Soru 157'nin ilk 5 ilani; Boga-Basak yok; ilan numaralari dijital listeden", ASIL["gruplar"]["1"]["ciftler"] == ["PISCES_SCORPIO", "SCORPIO_TAURUS", "LEO_SAGITTARIUS", "CAPRICORN_LIBRA", "GEMINI_GEMINI"]
        and [p["ilan"] for p in P[:5]] == ["4633972427", "4633980028", "4633969439", "4633969542", "4633971534"] and set(ASIL["ilanlar"]) == {p["cift"] for p in P} and len(P) == len({p["cift"] for p in P}))
kontrol("plan: kutular ve yonergeler canlidaki pilotla ayni kalip", all(json.dumps(p["sorular"], sort_keys=True).replace(a, "X").replace(b, "Y").replace("X (Left)", "X").replace("X (Right)", "Y" if a != b else "X") ==
        json.dumps(PILOT["sorular"], sort_keys=True).replace("Taurus", "X").replace("Virgo", "Y" if a != b else "X") for p in P for a, b in [T.burclar(p["cift"])]))
kontrol("plan: 6 renk, 13 boy; soru <= 45, secenek <= 20, yonerge <= 120, isim 11, mesaj 35", all([o["label"] for o in p["sorular"][0]["options"]] == RENK and [o["label"] for o in p["sorular"][1]["options"]] == BOY
        and [q["max_allowed_characters"] for q in p["sorular"][2:]] == [11, 11, 35] and all(q["required"] and len(q["question_text"]) <= 45 and len(q.get("instructions", "")) <= 120 and
        all(len(o["label"]) <= 20 for o in q.get("options", [])) for q in p["sorular"]) for p in P))
kontrol("plan: hicbir ilan iki grupta degil, grup en cok 20 ilan", sum(len(g["ciftler"]) for g in ASIL["gruplar"].values()) == len(ASIL["ilanlar"]) and all(1 <= len(g["ciftler"]) <= 20 for g in ASIL["gruplar"].values()))
kontrol("plan: ayni burcta (Left) / (Right) ve ayri alt metin", [q["question_text"] for q in P[4]["sorular"][2:4]] == ["Name Under Gemini (Left)", "Name Under Gemini (Right)"]
        and P[4]["gorseller"][1]["alt"].startswith("Two Gemini signs") and P[0]["gorseller"][1]["alt"].startswith("Pisces and Scorpio zodiac signs"))
OKU = lambda ad: list(csv.DictReader(open(KOK / "data" / "pod" / ad, encoding="utf-8")))     # noqa: E731
POSTER, TEK = {r["cift"]: r["listing_id"] for r in OKU("pod78_ids.csv")}, {(r["burc"].capitalize(), r["teslim"]): r["listing_id"] for r in OKU("tek_burc12_ids.csv")}

TAKVIM = {v["baslik"]: k for k, v in json.loads(Path(__file__).with_name("etiket13_liste.json").read_text(encoding="utf-8")).items()}     # 77 takvim; listede olmayan tek cift: LISTESIZ
LISTESIZ = "VIRGO_VIRGO"


def baglanti(t, cift):
    """Ilan sonundaki linkler: poster, tek burc ve takvim numaralari depo listelerinden (LISTESIZ takvimin yalniz bicimi ve tekligi). Isim kutusu sirasi da burada."""
    a, b = T.burclar(cift)
    tek = [x for x in dict.fromkeys((a, b))]
    bek = [("Wall Poster Version", POSTER[cift]), ("2027 Couple Calendar", None if cift == LISTESIZ else TAKVIM[f"{a} {b} 2027 Calendar"]), *[(f"{x} Wall Poster", TEK[x, "baski"]) for x in tek], *[(f"{x} Printable", TEK[x, "dijital"]) for x in tek]]
    var = re.findall(r"✦ ([^\n]+):\nhttps://www\.etsy\.com/listing/(\d{10})(?=\n|$)", t)
    ad = f"Type {a} in both name boxes." if a == b else f"Type {a} in the first name box and {b} in the second."
    return ([v[0] for v in var] == [x[0] for x in bek] and all(y is None or v[1] == y for v, (_, y) in zip(var, bek)) and len({v[1] for v in var}) == len(var) == t.count("https://")
            and ad in t and f"MORE FOR {a.upper()} & {b.upper()}\n" in t)


kontrol("plan: linkler dogru ilana, isim kutusu sirasi formla ayni", all(baglanti(p["aciklama"], p["cift"]) for p in P) and len({re.search(r"Calendar:\n\S+/(\d+)", p["aciklama"])[1] for p in P}) == len(P))
kontrol("plan: yanlis link ve ters isim sirasi yakalanir", not baglanti(P[0]["aciklama"].replace(POSTER["PISCES_SCORPIO"], POSTER["LEO_LIBRA"]), "PISCES_SCORPIO") and
        not baglanti(P[0]["aciklama"].replace("Type Pisces in the first name box and Scorpio", "Type Scorpio in the first name box and Pisces"), "PISCES_SCORPIO"))
kontrol("plan: baska ciftin takvim linki yakalanir", not baglanti(P[1]["aciklama"].replace(TAKVIM["Scorpio Taurus 2027 Calendar"], TAKVIM["Leo Sagittarius 2027 Calendar"]), "SCORPIO_TAURUS"))
kontrol("plan: ilan basina 12, toplamda hep ayri gorsel, alt metin <= 250, uzun tire / eski renk / eski boy yok", len({g["sha256"] for p in P for g in p["gorseller"]}) == 12 * len(P) and all(len(p["gorseller"]) == 12 == len({g["alt"] for g in p["gorseller"]})
        and max(len(g["alt"]) for g in p["gorseller"]) <= 250 for p in P) and not re.search("[\u2013\u2014\u2192]|Champagne|Parchment|24 ?x ?30", A))
OLCU = [b.replace(" in", "").replace("x", " x ") for b in BOY]
BURC = {b for c in T.ILANLAR for b in T.burclar(c)}


def tam(t, a, b):
    """6 renk, 13 boy, klasik mesaj, sureler ve yalniz bu ciftin burclari."""
    return all(x in t for x in RENK + OLCU + ["Two Signs, One Bond", "300 dpi", "48", "12 hours", "11", "35"]) and {x for x in BURC if re.search(rf"\b{x}\b", t)} == {a, b}


kontrol("plan: Ingilizce aciklama tam ve yalniz kendi burclari", all(tam(p["aciklama"], *T.burclar(p["cift"])) for p in P))
kontrol("plan: eksik boy ya da baska burc yakalanir", not tam(P[0]["aciklama"].replace("20 x 30, ", ""), "Pisces", "Scorpio") and not tam(P[0]["aciklama"].replace("Pisces", "Libra", 1), "Pisces", "Scorpio"))
sys.path.insert(0, str(KOK / "scripts" / "siparis_yeni"))
import girdi as G  # noqa: E402
kontrol("siparis sistemi: renk, boy ve isim kutulari taniniyor", {r.lower() for r in RENK} == set(G.RENK) and all(G.olcu_coz(b) in G.OLCU for b in BOY) and
        all(G.isim_etiketi_kanonik(q["question_text"], p["cift"]) for p in P for q in p["sorular"][2:4]))
for ad, boz in (("Boga-Basak", dict(gruplar={"1": dict(ciftler=["TAURUS_VIRGO"])})), ("planda olmayan cift", dict(gruplar={"1": dict(ciftler=["ARIES_LEO"])})), ("ayni ilan iki kez", dict(gruplar={"1": dict(ciftler=["GEMINI_GEMINI"] * 2)}))):
    T.TOPLU.update(boz)
    try:
        r = str(T.grup("1"))
    except SystemExit as e:
        r = str(e)
    kontrol(f"plan: {ad} -> DUR", r.startswith("DUR"))
    T.TOPLU.update(copy.deepcopy(ASIL))

# --- ceviri: pilotun canlidaki cevirisinden eski hali geri kurulur
ESKI = {}
for d, t in PILOT["ceviri"].items():
    t = t.replace("✦", "⭐")
    for e, y in C.D[d]:
        y = y.replace("{A}", "Taurus").replace("{B}", "Virgo")
        assert t.count(y) == 1, (d, y)
        t = t.replace(y, e)
    ESKI[d] = t
YENGECLI = {d: t.replace(C.YENGEC[d][1], C.YENGEC[d][0]) for d, t in ESKI.items()}


def eski_cev(cift):
    return YENGECLI if "CANCER" in cift else ESKI


kontrol("ceviri: iki ayri burcta sonuc canlidaki Boga-Basak cevirisiyle ayni", all(C.yeni(d, t, "Taurus", "Virgo") == PILOT["ceviri"][d] for d, t in ESKI.items()))
AYNI = {d: C.yeni(d, t, "Gemini", "Gemini") for d, t in ESKI.items()}
kontrol("ceviri: ayni burcta iki kutu tek cumle (9 dil), acik yer tutucu yok", all(t.count("Gemini") == 1 and C.IKI_KUTU[d][1].replace("{A}", "Gemini") in t and "{" not in t for d, t in AYNI.items()))
BEKLENEN = {"de": "Schreiben Sie Gemini in beide Namensfelder.", "fr": "Écrivez Gemini dans les deux champs de prénom.", "es": "Escribe Gemini en los dos campos de nombre.",
            "it": "Scrivi Gemini in entrambi i campi del nome.", "nl": "Typ Gemini in beide naamvelden.", "sv": "Skriv Gemini i båda namnfälten.", "pl": "Wpisz Gemini w obu polach na imię.",
            "ja": "両方のお名前欄にGeminiとご入力ください。", "ru": "Напишите Gemini в обоих полях для имени."}
kontrol("ceviri: ayni burc cumlesi 9 dilde beklenen (elle yazilmis)", all(x in AYNI[d] for d, x in BEKLENEN.items()) and set(BEKLENEN) == set(AYNI))
try:
    r = C.yeni("de", ESKI["de"].replace("Farbe und Größe", "Farbe"), "Leo", "Leo")
except SystemExit as e:
    r = str(e)
kontrol("ceviri: beklenen parca yoksa DUR", r.startswith("DUR: ceviri parcasi de: 0"))
try:
    r = C.yeni("de", ESKI["de"] + C.D["de"][0][0], "Leo", "Leo")
except SystemExit as e:
    r = str(e)
kontrol("ceviri: parca iki kez gecerse DUR", r.startswith("DUR: ceviri parcasi de: 2"))

kontrol("ceviri: Yengecli ciftte fazla soz kalkar, cumle oteki ciftlerinkiyle ayni (9 dil)", set(C.YENGEC) == set(ESKI) and all(YENGECLI[d] != ESKI[d] and C.yeni(d, YENGECLI[d], "Cancer", "Leo") == C.yeni(d, ESKI[d], "Aries", "Leo").replace("Aries", "Cancer") for d in ESKI))
kontrol("ceviri: Yengec ikinci burcken de kalkar", all(C.YENGEC[d][0] not in C.yeni(d, YENGECLI[d], "Aries", "Cancer") for d in ESKI))
CIFT = {r["listing_id"]: r["cift"] for r in OKU("dijital78_ids.csv")}
KAYIT = {d: [(CIFT[x["listing_id"]], x["description"]) for x in json.loads((KOK / "data" / "ilan_ceviri" / f"CEVIRI_{d}.json").read_text(encoding="utf-8")) if x["listing_id"] in CIFT] for d in ESKI}
kontrol("ceviri: kayitli 78x9 metinde fazla soz yalniz 12 Yengecli ilanda, tam bir kez; duzelen soz oteki 66'da tam bir kez", all(len(v) == 78 and sum("CANCER" in c for c, _ in v) == 12 and
        all((t.count(C.YENGEC[d][0]), t.count(C.YENGEC[d][1])) == ((1, 0) if "CANCER" in c else (0, 1)) for c, t in v) for d, v in KAYIT.items()))
for t, n in ((ESKI["de"], 0), (YENGECLI["de"] + C.YENGEC["de"][0], 2)):
    try:
        r = C.yeni("de", t, "Cancer", "Leo")
    except SystemExit as e:
        r = str(e)
    kontrol(f"ceviri: Yengec sozu {n} kez -> DUR", r.startswith(f"DUR: ceviri parcasi de: {n}"))

# --- sahte magaza
YALNIZ = [c for c, x in ASIL["ilanlar"].items() if x.get("yalniz_ceviri")]
kontrol("plan: yalniz ceviri yazilacak tek ilan Yengec-Oglak", YALNIZ == ["CANCER_CAPRICORN"])
for c in YALNIZ:
    T.TOPLU["ilanlar"][c].pop("yalniz_ceviri")          # genel senaryolar bastan sona yenilemeyi dener; kendi senaryosu asagida
MEDYA, UZAK = tempfile.mkdtemp(), "gdrive:sahte/DURUM"
for p in P:
    for g, i in zip(p["gorseller"], range(12)):
        b = f"{p['cift']}/{g['dosya']}".encode()
        h = Path(MEDYA, p["cift"], g["dosya"])
        h.parent.mkdir(exist_ok=True)
        h.write_bytes(b)
        T.TOPLU["ilanlar"][p["cift"]]["gorsel_sha"][i] = hashlib.sha256(b).hexdigest()
DRIVE, KAPALI = {}, []
HEPSI, P = P, P[:5]          # senaryolar grup 1 ile; oteki gruplar en sonda bastan sona bir kez


class Magaza:
    """Ilan numarasina gore dogru sahteye gider; kota ortak."""
    def __init__(self, kota=5000):
        self.S = {p["ilan"]: Sahte(lid=int(p["ilan"]), aciklama=f"DIGITAL {p['cift']}.\n\nARTWORK NOTE\n" + E.ARTWORK_NOTE["en"], kota=kota,
                                   ceviri={d: dict(title=f"{d} {p['cift']}", description=html.escape(t), tags=["a"]) for d, t in eski_cev(p["cift"]).items()}) for p in P}

    def _s(self, url):
        return self.S[re.search(r"/listings/(\d{10})", url)[1]]

    def request(self, method, url, **k):
        return self._s(url).request(method, url, **k)

    def post(self, url, **k):
        return self._s(url).post(url, **k)

    def get(self, url, timeout=None):
        return next(iter(self.S.values())).get(url)          # yedek dosyalari butun sahtelerde ayni


# sahte magazanin metni kisa: ilan kapisi burada yalniz cagriliyor mu diye izlenir, kurallari test_ilan_kapisi.py dener
KAPI = {"cagri": [], "dur": False, "istek": 0}


def _kapi(isler):
    KAPI["cagri"].append(([P["ilan"] for P, _ in isler], KAPI["istek"]))
    if KAPI["dur"]:
        raise SystemExit("DUR: ilan kapisi sahte")


T.K.toplu_kapi = _kapi


def _request(method, url, **k):
    KAPI["istek"] += 1
    return SIMDI.request(method, url, **k)


def _post(url, **k):
    return SIMDI.post(url, **k)


def _rclone(k, **_):
    assert k[:2] == ["rclone", "copyto"] and k[3].startswith(UZAK + "/")
    if not KAPALI:
        DRIVE[k[3].rsplit("/", 1)[1]] = json.loads(Path(k[2]).read_text())
    return type("R", (), dict(returncode=int(bool(KAPALI))))


M.subprocess.run = _rclone


def kos(m, mod, d, *ek, confirm=None, grup="1"):
    global SIMDI
    SIMDI = m
    E.requests.request, E.requests.post, BB.requests.get, E.TokenStore = _request, _post, m.get, Token
    y = str(Path(d, "yedek"))
    if mod == "yedek":
        y = str(Path(d, "out"))
    try:
        return T.main(["--mod", mod, "--grup", grup, "--out", y if mod == "yedek" else str(Path(d, "out2")), "--durum", str(Path(d, "DURUM")), "--durum-uzak", UZAK, "--medya", MEDYA, "--yedek", y,
                       "--confirm", T.ONAY.get(mod, "") if confirm is None else confirm, *ek])
    except SystemExit as e:
        return str(e.code)


def yazimlar(m):
    return {lid: len(s.yazim) for lid, s in m.S.items()}


def kur(grup="1", ek=(), **k):
    m, d = Magaza(**k), tempfile.mkdtemp()
    Path(d, "DURUM").mkdir()
    r = kos(m, "yedek", d, *ek, grup=grup)
    assert r == 0 and not any(yazimlar(m).values()), r
    for p in P:
        x = T.TOPLU["ilanlar"][p["cift"]]
        x.update(yedek_kosu="1_1", yedek_sha256=json.loads(Path(d, "out", "TOPLU.json").read_text())["ilanlar"][p["ilan"]]["ilan_sha256"],
                 ceviri_sha256=T.metin_sha({y: C.yeni(y, t, *T.burclar(p["cift"])) for y, t in eski_cev(p["cift"]).items()}))
        Path(d, "yedek").mkdir(exist_ok=True)
        Path(d, "out", p["ilan"], "YEDEK").rename(Path(d, "yedek", p["ilan"]))
    return m, d


def yeni_mi(m, p):
    s, q = m.S[p["ilan"]], T.plan_kur(p["cift"])
    return (s.film == [] and [(html.unescape(x["alt_text"]), s.dosya[x["listing_image_id"]]) for x in s.R] == [(g["alt"], f"{p['cift']}/{g['dosya']}".encode()) for g in q["gorseller"]]
            and html.unescape(s.L["description"]) == q["aciklama"] and M.soru_govde(s.soru) == M.soru_govde(q["sorular"])
            and all(html.unescape(s.cev[x]["description"]) == C.yeni(x, t, *T.burclar(p["cift"])) and s.cev[x]["title"] == f"{x} {p['cift']}" for x, t in eski_cev(p["cift"]).items()))


def eski_mi(m, p):
    s = m.S[p["ilan"]]
    return (len(s.film) == 1 and [s.dosya[x["listing_image_id"]] for x in s.R] == [b"eski%d" % i for i in range(1, 13)] and html.unescape(s.L["description"]).startswith(f"DIGITAL {p['cift']}.")
            and all(html.unescape(s.cev[x]["description"]) == t for x, t in eski_cev(p["cift"]).items()) and s.soru[0]["options"][1]["label"] == "Champagne Ivory")


m, d = kur()
kontrol("prova: 5 ilan PASS, yazim yok, yalniz beklenen alanlar", kos(m, "prova", d) == 0 and not any(yazimlar(m).values()) and all(
    x["beklenmeyen"] == [] and "soru" in x["degisecek"] for x in json.loads(Path(d, "out2", "TOPLU.json").read_text())["ilanlar"].values()))
kontrol("yaz: confirm yanlis -> DUR", "--confirm" in str(kos(m, "yaz", d, confirm="x")) and not any(yazimlar(m).values()))
kontrol("yaz: tek kosuda 5 ilan PASS, hepsi hedefte, her ilanda 24 yazim", kos(m, "yaz", d) == 0 and all(yeni_mi(m, p) for p in P) and set(yazimlar(m).values()) == {24})
kontrol("yaz: durum ilan basina Drive'da, bitti isaretli", all(DRIVE[p["ilan"] + ".json"].get("bitti") for p in P))
kontrol("yaz: ikinci kosu hicbir sey yazmaz; kontrol PASS", kos(m, "yaz", d) == 0 and set(yazimlar(m).values()) == {24} and kos(m, "kontrol", d) == 0 and kos(m, "kontrol", d, "--hedef", "eski") == 1)
kontrol("geri --cift: yalniz o ilan yedege doner", kos(m, "geri", d, "--cift", "LEO_SAGITTARIUS") == 0 and eski_mi(m, P[2]) and all(yeni_mi(m, p) for p in P if p is not P[2]))
kontrol("geri: kalanlar da doner; sonra yeniden yaz PASS", kos(m, "geri", d) == 0 and all(eski_mi(m, p) for p in P) and kos(m, "yaz", d) == 0 and all(yeni_mi(m, p) for p in P))

for ne in ("kes", "kayip"):
    m, d = kur()
    setattr(m.S[P[2]["ilan"]], ne, 15)
    r = kos(m, "yaz", d)
    y = yazimlar(m)
    kontrol(f"yaz: 3. ilanda {ne} -> DURUR, sonraki ilanlara gecilmez", r != 0 and [y[p["ilan"]] for p in P] == [24, 24, 15, 0, 0] and
            "DURDU" in json.loads(Path(d, "out2", "RAPOR.json").read_text())[2][1])
    kontrol(f"yaz: {ne} sonrasi ikinci kosu tamamlar, bitenlere dokunmaz", kos(m, "yaz", d) == 0 and all(yeni_mi(m, p) for p in P) and [yazimlar(m)[p["ilan"]] for p in P[:2]] == [24, 24])
    m, d = kur()
    setattr(m.S[P[2]["ilan"]], ne, 15)
    kos(m, "yaz", d)
    kontrol(f"geri: {ne} sonrasi yarim ve biten ilanlar doner, baslanmamis ilana dokunulmaz", kos(m, "geri", d) == 0 and all(eski_mi(m, p) for p in P) and [yazimlar(m)[p["ilan"]] for p in P[3:]] == [0, 0])
m, d = kur()
kos(m, "yaz", d)
for p in P:
    Path(d, "DURUM", p["ilan"] + ".json").unlink()
kontrol("geri: durum kaydi kayipsa FAIL (sessizce tamam demez), yazmaz", kos(m, "geri", d) == 1 and set(yazimlar(m).values()) == {24} and "DURUM KAYDI YOK" in json.loads(Path(d, "out2", "RAPOR.json").read_text())[0][1])
m, d = kur()
KAPALI.append(1)
kontrol("yaz: durum Drive'a yazilamazsa hicbir ilana yazilmaz", "kaydedilemedi" in str(kos(m, "yaz", d)) and not any(yazimlar(m).values()))
KAPALI.clear()
m, d = kur()
farklar_asil = M.farklar
M.farklar = lambda *a: ["alan.price"]
kontrol("yaz: 1. ilanin geri okumasi FAIL -> sonraki ilana gecilmez, bitti yazilmaz", kos(m, "yaz", d) == 1 and [yazimlar(m)[p["ilan"]] for p in P[:3]] == [24, 0, 0] and not DRIVE[P[0]["ilan"] + ".json"].get("bitti"))
M.farklar = farklar_asil
m, d = Magaza(), tempfile.mkdtemp()
del m.S[P[3]["ilan"]].cev["ja"]
kontrol("yedek: bir ceviri eksikse FAIL", kos(m, "yedek", d) == 1 and [x["sonuc"] for x in json.loads(Path(d, "out", "TOPLU.json").read_text())["ilanlar"].values()][3] == "FAIL")
m, d = kur()
m.S[P[1]["ilan"]].L["title"] = "x"
kontrol("prova: bir ilan elle degismisse FAIL, otekiler yine okunur", kos(m, "prova", d) == 1 and [x["sonuc"] for x in json.loads(Path(d, "out2", "TOPLU.json").read_text())["ilanlar"].values()] == ["PASS", "FAIL"] + ["PASS"] * 3)
r = str(kos(m, "yaz", d))
kontrol("yaz: elle degismis ilana gelince DURUR, o ilana yazmaz", r.startswith("DUR: canli ilan yedekten farkli") and [yazimlar(m)[p["ilan"]] for p in P] == [24, 0, 0, 0, 0])
m, d = kur()
for s in m.S.values():
    s.kota = 100
kontrol("yaz: kota yetmezse hic baslamaz", kos(m, "yaz", d) == 1 and not any(yazimlar(m).values()) and "KOTA" in json.loads(Path(d, "out2", "RAPOR.json").read_text())[0][1])
m, d = kur()
m.S[P[0]["ilan"]].kota, m.S[P[1]["ilan"]].kota = 300, 200      # 1. ilandan sonra dusen kota
kontrol("yaz: kota ikinci ilanda yetmezse o ilana hic yazilmaz", kos(m, "yaz", d) != 0 and [yazimlar(m)[p["ilan"]] for p in P[:3]] == [24, 0, 0])
for ad, boz in (("gorsel farkli", lambda: Path(MEDYA, "GEMINI_GEMINI", "14_LIGHT_CREAM.jpg").write_bytes(b"x")), ("yedek bozuk", lambda: Path(d, "yedek", P[4]["ilan"], "ILAN.json").write_text("{}")),
                ("ceviri incelenen degil", lambda: T.TOPLU["ilanlar"]["GEMINI_GEMINI"].update(ceviri_sha256="0")), ("yedek sabitlenmemis", lambda: T.TOPLU["ilanlar"]["GEMINI_GEMINI"].update(yedek_sha256=""))):
    m, d = kur()
    boz()
    r = str(kos(m, "yaz", d))
    kontrol(f"yaz: 5. ilanda {ad} -> ILK ilana da yazilmaz ({r[:50]})", r.startswith("DUR") and not any(yazimlar(m).values()))
    Path(MEDYA, "GEMINI_GEMINI", "14_LIGHT_CREAM.jpg").write_bytes(b"GEMINI_GEMINI/14_LIGHT_CREAM.jpg")
T.sec(P[0])
api = M.Istemci(Token())
api.lid, api.yaz_izni = P[1]["ilan"], True
try:
    api._izin("POST", f"/shops/1/listings/{P[1]['ilan']}/images")
    r = "izin"
except SystemExit as e:
    r = str(e)
kontrol("izin: modul baska ilana bagliyken yazma YASAK", r.startswith("YASAK"))

# --- girdi (Drive paketleri)
m, d = kur()


def tar_parca(klasor, dosyalar):
    b = io.BytesIO()
    with tarfile.open(fileobj=b, mode="w") as t:
        for ad, v in dosyalar:
            i = tarfile.TarInfo(ad)
            i.size = len(v)
            t.addfile(i, io.BytesIO(v))
    b = b.getvalue()
    Path(klasor).mkdir(parents=True, exist_ok=True)
    for i in range(0, len(b), 20000):
        Path(klasor, f"PAKET.parca{i // 20000:03d}").write_bytes(b[i:i + 20000])


def girdi(kendi_ek=(), eksik=None, ek=()):
    k = Path(tempfile.mkdtemp())
    al = lambda poster: [(f"{p['cift']}/{g['dosya']}", f"{p['cift']}/{g['dosya']}".encode()) for p in P for g in ASIL["gorseller"] if bool(g.get("poster")) == poster and g["dosya"] != eksik]     # noqa: E731
    tar_parca(k / "D/GORSEL_1", [*al(False), *kendi_ek])
    tar_parca(k / "P/GORSEL_1", [*al(True), ("GEMINI_GEMINI/01_POSTER_KAPAK.jpg", b"poster")])

    def kopya(a, b):
        kaynak = Path(d, "yedek", a.split("/")[-2]) if a.endswith("/YEDEK") else k / a
        Path(b).mkdir(parents=True, exist_ok=True)
        for x in kaynak.iterdir():
            Path(b, x.name).write_bytes(x.read_bytes())
    T.kopya, eskiyer = kopya, os.getcwd()
    os.chdir(k)
    try:
        return T.main(["--mod", "girdi", "--grup", "1", "--uzak", "D", "--uzak-poster", "P", *ek]), sorted(str(x) for x in Path("_medya").rglob("*.jpg"))
    except SystemExit as e:
        return str(e.code), []
    finally:
        os.chdir(eskiyer)


r, f = girdi()
kontrol("girdi: iki paketten 60 gorsel, poster paketinin fazlasi alinmaz", r == 0 and len(f) == 12 * len(ASIL["gruplar"]["1"]["ciftler"]) and not any("POSTER" in x for x in f))
r, f = girdi(ek=("--cift", "GEMINI_GEMINI"))
kontrol("girdi: --cift ile yalniz o cift", r == 0 and len(f) == 12 and all("GEMINI_GEMINI" in x for x in f))
kontrol("girdi: pakette beklenmeyen dosya -> DUR", "beklenmeyen" in str(girdi(kendi_ek=[("../x.jpg", b"")])[0]))
kontrol("girdi: eksik gorsel -> DUR", str(girdi(eksik="10_DEEP_BLACK.jpg")[0]).startswith("DUR: gorsel"))

# --- oteki gruplar: yedek, prova, yaz, kontrol, geri
for ad in [x for x in ASIL["gruplar"] if x != "1"]:
    P = [p for p in HEPSI if p["cift"] in ASIL["gruplar"][ad]["ciftler"]]
    m, d = kur(grup=ad)
    r = [kos(m, "prova", d, grup=ad), kos(m, "yaz", d, grup=ad), all(yeni_mi(m, p) for p in P), kos(m, "kontrol", d, grup=ad), kos(m, "geri", d, grup=ad), all(eski_mi(m, p) for p in P)]
    kontrol(f"grup {ad}: {len(P)} ilan yazilir, geri okunur, yedege doner {r}", r == [0, 0, True, 0, 0, True])

# --- yalniz ceviri: 26 Ara'da fazla sozle yenilenmis Yengec-Oglak
P = [p for p in HEPSI if p["cift"] in YALNIZ]
IK, X = ("--cift", YALNIZ[0]), T.TOPLU["ilanlar"][YALNIZ[0]]


def yenilenmis():
    """Ilan eski kodla (fazla soz kalarak) yenilenir, yeni yedek alinir, plan o yedege baglanir."""
    X.pop("yalniz_ceviri", None)
    asil, C.yengec = C.yengec, lambda d, t: t
    try:
        m, d = kur(grup="2", ek=IK)
        assert kos(m, "yaz", d, *IK, grup="2") == 0
    finally:
        C.yengec = asil
    k = tempfile.mkdtemp()
    Path(k, "DURUM").mkdir()
    for f in Path(d, "DURUM").iterdir():
        Path(k, "DURUM", f.name).write_bytes(f.read_bytes())
    s = m.S[P[0]["ilan"]]
    s.yazim.clear()
    asil_get = m.get                                     # Etsy'nin verdigi kopya yuklenen dosyayla bayt bayt ayni degildir

    def cdn(url, timeout=None):
        r = asil_get(url)
        r.content += b"cdn"
        return r
    m.get = cdn
    assert kos(m, "yedek", k, *IK, grup="2") == 0
    Path(k, "yedek").mkdir()
    Path(k, "out", P[0]["ilan"], "YEDEK").rename(Path(k, "yedek", P[0]["ilan"]))
    X.update(yalniz_ceviri=True, yedek_sha256=json.loads(Path(k, "out", "TOPLU.json").read_text())["ilanlar"][P[0]["ilan"]]["ilan_sha256"],
             ceviri_sha256=T.metin_sha({x: C.yeni(x, t, *T.burclar(YALNIZ[0])) for x, t in YENGECLI.items()}))
    return m, k, s


m, d, s = yenilenmis()
once = {x: html.unescape(c["description"]) for x, c in s.cev.items()}
kontrol("yalniz ceviri: prova PASS, degisecek tek sey 9 ceviri", not yeni_mi(m, P[0]) and kos(m, "prova", d, *IK, grup="2") == 0 and not s.yazim and
        sorted(json.loads(Path(d, "out2", "TOPLU.json").read_text())["ilanlar"][P[0]["ilan"]]["degisecek"]) == sorted("aciklama_" + x for x in ESKI))
r = kos(m, "yaz", d, *IK, grup="2")
kontrol("yalniz ceviri: yaz tam 9 yazim, hepsi ceviri; ilan hedefte; ikinci kosu yazmaz", r == 0 and len(s.yazim) == 9 and all("/translations/" in str(x) for x in s.yazim) and yeni_mi(m, P[0])
        and kos(m, "yaz", d, *IK, grup="2") == 0 and len(s.yazim) == 9)
r = kos(m, "geri", d, *IK, grup="2")
kontrol("yalniz ceviri: geri yalniz 9 ceviriyi doner, galeriye dokunmaz", r == 0 and len(s.yazim) == 18 and {x: html.unescape(c["description"]) for x, c in s.cev.items()} == once)
m, d, s = yenilenmis()
for f in Path(d, "DURUM").iterdir():
    f.unlink()
r = kos(m, "prova", d, *IK, grup="2"), kos(m, "yaz", d, *IK, grup="2")
kontrol("yalniz ceviri: durum kaydi kayipsa prova FAIL, yaz DUR, yazim yok", r[0] == 1 and "durum kaydi" in str(r[1]) and not s.yazim)
m, d = kur(grup="2", ek=IK)
X.update(yalniz_ceviri=True, ceviri_sha256=T.metin_sha({x: C.yengec(x, t) for x, t in YENGECLI.items()}))
r = kos(m, "yaz", d, *IK, grup="2")
kontrol("yalniz ceviri: yedek yenilenmemis halse DUR, yazim yok", "yedek yenilenmis hal degil" in str(r) and not any(yazimlar(m).values()))

# --- ilan kapisi: prova ve yaz'da ilk istekten ONCE, butun grupla bir kez; durursa hic istek yok; geri / kontrol / yedek kapiyi cagirmaz
P = HEPSI[:5]
m, d = kur()
for mod, bek in (("prova", True), ("yaz", True), ("kontrol", False), ("geri", False), ("yedek", False)):
    KAPI.update(cagri=[], dur=True, istek=0)
    r = kos(m, mod, d)
    kontrol(f"ilan kapisi {mod}: {'durdurur, istek yok' if bek else 'cagrilmaz'}", KAPI["cagri"] == ([([p["ilan"] for p in P], 0)] if bek else []) and (not bek or (str(r).startswith("DUR: ilan kapisi") and not KAPI["istek"] and not any(yazimlar(m).values()))))
KAPI["dur"] = False

# --- is akisi
W = "(inputs.mod == 'yaz' && inputs.confirm == 'DIJITAL_TOPLU_CANLI') || (inputs.mod == 'geri' && inputs.confirm == 'DIJITAL_TOPLU_GERI')"
YML = (KOK / ".github" / "workflows" / "dijital-cift-toplu.yml").read_text(encoding="utf-8")


def kapili(t):
    kapi = EK.kapi_job_metni(W, "@@").split("@@")[1].split("\n", 1)[1]
    return (kapi in t and EK.KAPI_BAGLANTI.format(kif=EK.kapili_if(W)) in t and "    steps:\n" + EK.onay_sonucu_metni(W) in t and len(re.findall(r"^  [a-z-]+:\n", t.split("\njobs:\n")[1], re.M)) == 2
            and t.index("--mod girdi") < t.index("kilit_bekle.py") < t.index("TEMP/ETSY_TOKEN.json") < t.index("secrets.ETSY_API_KEY"))


kontrol("is akisi: kapi sablonu birebir, girdi kilitten once, kilit tokendan once", kapili(YML))
kontrol("is akisi: bozuk kapi yakalanir", not any(kapili(YML.replace(a_, b_, 1)) for a_, b_ in (("    environment: serdar-yayin\n", ""), ("    needs: serdar-onay\n", ""), ('[ "$REF" = "refs/heads/main" ]', "true"), ("DIJITAL_TOPLU_GERI')", "X')"))))

print(f"\n{'FAIL ' + str(HATA) if HATA else 'TUMU PASS'}")
sys.exit(1 if HATA else 0)
