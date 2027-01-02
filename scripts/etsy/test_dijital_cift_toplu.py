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
from test_dijital_cift_sahte import Sahte, Token, Yanit  # noqa: E402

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
OK_ = ASIL["ornek_kapak"]["cift"]
kontrol("plan: ornek isimli kapak aciklamasi yalniz grup 4, 5, 6'nin 42 ciftinde ve yalniz 01'de; yazilmis 35 ilan eski aciklamada", len(OK_) == 42 == len(set(OK_)) and set(OK_) == {c for x in "456" for c in ASIL["gruplar"][x]["ciftler"]}
        and all(p["gorseller"][0]["alt"].startswith(("{} and {} zodiac couple printable shown on a tablet: one gold symbol joining both signs on navy blue, " if p["cift"] in OK_ else "{} and {} zodiac couple printable poster on a tablet, ").format(*T.burclar(p["cift"])))
                and not any("June 14" in g["alt"] for g in p["gorseller"][1:]) for p in P))
kontrol("plan: 77 ilanin hepsi planda (Boga-Basak ayri)", {p["cift"] for p in P} == set(T.ILANLAR) - {T.DISARDA})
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
for ad, boz in (("Boga-Basak", dict(gruplar={"1": dict(ciftler=["TAURUS_VIRGO"])})), ("taninmayan cift", dict(gruplar={"1": dict(ciftler=["LEO_ARIES"])})), ("planda olmayan cift", dict(gruplar={"1": dict(ciftler=["ARIES_LEO"])}, ilanlar={c: v for c, v in ASIL["ilanlar"].items() if c != "ARIES_LEO"})), ("ayni ilan iki kez", dict(gruplar={"1": dict(ciftler=["GEMINI_GEMINI"] * 2)}))):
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


SURUM2 = ("PISCES_SCORPIO", "GEMINI_GEMINI")      # sahte magazada grup 4-6'nin ceviri yoluyla (ceviri_surum 2) yazilir; eski ceviri = depodaki kayit


def eski_cev(cift):
    return {d: dict(KAYIT[d])[cift] for d in ESKI} if T.TOPLU["ilanlar"][cift].get("ceviri_surum") else YENGECLI if "CANCER" in cift else ESKI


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

# --- ceviri surum 2: grup 4, 5, 6'nin 42 ilani (dil duzeltmesi + linkler)
LINK = re.compile(r"https://\S+")
YENI42 = [c for x in "456" for c in ASIL["gruplar"][x]["ciftler"]]
kontrol("ceviri 2: yalniz grup 4, 5, 6'nin 42 ilaninda acik; yazilmis 35 ilanda yok", {c for c, x in ASIL["ilanlar"].items() if x.get("ceviri_surum") == 2} == set(YENI42) and all("ceviri_surum" not in x or x["ceviri_surum"] == 2 for x in ASIL["ilanlar"].values()))
PK = {p["cift"]: p for p in P}
C42 = {c: T.ceviri_kur(PK[c], {d: dict(KAYIT[d])[c] for d in ESKI}) for c in YENI42}
kontrol("ceviri 2: 42x9 metinde linkler Ingilizcedekilerle ayni sirada, sonda tek blok, ilan kendine link vermiyor", all(LINK.findall(t) == LINK.findall(PK[c]["aciklama"]) and len(LINK.findall(t)) in (4, 6) and PK[c]["ilan"] not in t for c in YENI42 for t in C42[c].values()))


def geri2(c, d):
    """Duzeltmeler geri alininca metin = eski yol + link blogu (9 dil, birebir)."""
    (a, b), t = T.burclar(c), C42[c][d]
    for x, e, y in C.DUZELT:
        t = t.replace(y, e) if x == d else t
    if d == "it":
        e, y = (x.format(A=C.BURC["it"][a], B=C.BURC["it"][b]) for x in (C.IT_HEDIYE_AYNI if a == b else C.IT_HEDIYE))
        t = t.replace(y, e)
    return t == C.yeni(d, dict(KAYIT[d])[c], a, b).rstrip() + "\n\n" + C.baglar(d, PK[c]["aciklama"], a, b)


kontrol("ceviri 2: 9 dilde linksiz kisim = eski yol + yalniz listedeki cumleler", all(geri2(c, d) for c in YENI42 for d in ESKI))
kontrol("ceviri 2: 42 ilanin plandaki ceviri ozeti = kayitli metinden kurulan (incelenen) metin", all(T.metin_sha(C42[c]) == ASIL["ilanlar"][c]["ceviri_sha256"] for c in YENI42) and T.metin_sha(C42) == "d65086046ca27fde33d8939ba5ee0182d0db08a29cb1ca8e5e33d0770920a091")
kontrol("ceviri: yazilmis 35 ilanin ozeti eski yolla (C.yeni) hala tutuyor", len([c for c in ASIL["ilanlar"] if c not in YENI42]) == 35 and all(T.metin_sha({d: C.yeni(d, dict(KAYIT[d])[c], *T.burclar(c)) for d in ESKI}) == x["ceviri_sha256"] == T.metin_sha(T.ceviri_kur({**PK[c], "yalniz_ceviri": False}, {d: dict(KAYIT[d])[c] for d in ESKI})) for c, x in ASIL["ilanlar"].items() if c not in YENI42))
BLOK = {
    "de": ["MEHR FÜR KREBS & JUNGFRAU", "Wandposter-Version:", "Paarkalender 2027:", "Wandposter Krebs:", "Wandposter Jungfrau:", "Krebs zum Ausdrucken:", "Jungfrau zum Ausdrucken:"],
    "fr": ["PLUS POUR CANCER & VIERGE", "Version affiche murale :", "Calendrier de couple 2027 :", "Affiche murale Cancer :", "Affiche murale Vierge :", "Fichier Cancer à imprimer :", "Fichier Vierge à imprimer :"],
    "es": ["MÁS PARA CÁNCER Y VIRGO", "Versión en póster:", "Calendario de pareja 2027:", "Póster de Cáncer:", "Póster de Virgo:", "Archivo de Cáncer para imprimir:", "Archivo de Virgo para imprimir:"],
    "it": ["ALTRO PER CANCRO E VERGINE", "Versione poster da parete:", "Calendario di coppia 2027:", "Poster da parete Cancro:", "Poster da parete Vergine:", "File Cancro da stampare:", "File Vergine da stampare:"],
    "nl": ["MEER VOOR KREEFT & MAAGD", "Wandposterversie:", "Koppelkalender 2027:", "Wandposter Kreeft:", "Wandposter Maagd:", "Printbaar bestand Kreeft:", "Printbaar bestand Maagd:"],
    "sv": ["MER FÖR KRÄFTAN & JUNGFRUN", "Väggposterversion:", "Kalender för par 2027:", "Väggposter Kräftan:", "Väggposter Jungfrun:", "Utskrivbar fil Kräftan:", "Utskrivbar fil Jungfrun:"],
    "pl": ["WIĘCEJ DLA PARY RAK I PANNA", "Wersja jako plakat na ścianę:", "Kalendarz dla par 2027:", "Plakat na ścianę Rak:", "Plakat na ścianę Panna:", "Plik do druku Rak:", "Plik do druku Panna:"],
    "ja": ["蟹座と乙女座の関連商品", "ポスター版：", "2027年カップルカレンダー：", "蟹座のポスター：", "乙女座のポスター：", "蟹座の印刷用データ：", "乙女座の印刷用データ："],
    "ru": ["ЕЩЁ ДЛЯ ПАРЫ РАК И ДЕВА", "Версия в виде постера:", "Календарь для пары на 2027 год:", "Постер Рак:", "Постер Дева:", "Файл для печати Рак:", "Файл для печати Дева:"],
}      # elle yazilmis: baslik + 6 etiket
kontrol("ceviri 2: Yengec-Basak link etiketleri 9 dilde beklenen (elle yazilmis)", set(BLOK) == set(ESKI) and all([x for x in C42["CANCER_VIRGO"][d].split("\n")[-13:] if not x.startswith("https")] == [b[0], *("✦ " + x for x in b[1:])] for d, b in BLOK.items()))
kontrol("ceviri 2: eski cumle kalmadi, yenisi tam bir kez; uzun tire yok", all(C42[c][d].count(e) == 0 and C42[c][d].count(y) == 1 for c in YENI42 for d, e, y in C.DUZELT) and not any(x in t for v in C42.values() for t in v.values() for x in "\u2013\u2014"))
ILK, SHOP = "PERSONALIZED DIGITAL FILE, made for your order. No physical print is shipped. ", "drawn by hand for our shop."
kontrol("plan: yeni ilk cumle ve 'for our shop' yalniz 42 ilanda, yazilmis 35 eski cumlede; yeni metinde 'Etsy shop' yok", all((p["aciklama"].startswith(ILK) and p["aciklama"].count(SHOP) == 1 and "Etsy shop" not in p["aciklama"] and "DOWNLOAD ONLY" not in p["aciklama"]) if p["cift"] in YENI42 else
        (p["aciklama"].startswith("DIGITAL DOWNLOAD ONLY. ") and p["aciklama"].count("for our Etsy shop.") == 1) for p in P))
SAAT = {"en": "within 12 hours", "de": "innerhalb von 12 Stunden", "fr": "dans les 12 heures", "es": "12 horas", "it": "entro 12 ore", "nl": "binnen 12 uur", "sv": "inom 12 timmar", "pl": "12 godzin", "ja": "12時間以内", "ru": "в течение 12 часов"}
kontrol("plan: ilk paragrafta sayi yok; 12 saat bilgisi asagida tam iki kez (onizleme + dosya), 42 ilan x 10 dil", all(not re.search(r"\d", t.split("\n")[0]) and t.count(SAAT[d]) == 2
        for c in YENI42 for d, t in {**C42[c], "en": PK[c]["aciklama"]}.items()))
kontrol("ceviri 2: beyan kapisinin aradigi cumle 42x9 metinde birebir duruyor", all(" ".join(t.split()).count(" ".join(T.M.E.ARTWORK_NOTE[d].split())) == 1 for v in C42.values() for d, t in v.items()))
kontrol("ceviri 2: Italyanca hediye cumlesi iki burcta ve ayni burcta", "per i segni Gemelli e Leone, per compleanni" in C42["GEMINI_LEO"]["it"] and "per il segno Leone, per compleanni" in C42["LEO_LEO"]["it"])
EN_, DE_ = PK["ARIES_LEO"]["aciklama"], dict(KAYIT["de"])["ARIES_LEO"]
for ad, a in (("Ingilizcede link blogu yok", ("de", DE_, "Aries", "Leo", EN_.split("MORE FOR")[0])), ("baska ciftin blogu", ("de", DE_, "Aries", "Virgo", EN_)), ("bir satir eksik", ("de", DE_, "Aries", "Leo", EN_.strip().rsplit("\n", 1)[0])),
              ("etiket taninmiyor", ("de", DE_, "Aries", "Leo", EN_.replace("Leo Printable:", "Leo Mug:"))), ("adres Etsy ilani degil", ("de", DE_, "Aries", "Leo", EN_.replace("www.etsy.com", "example.com"))),
              ("ceviride zaten link var", ("de", DE_ + "\nhttps://www.etsy.com/listing/4570031205", "Aries", "Leo", EN_)), ("duzeltilecek cumle yok", ("ru", dict(KAYIT["ru"])["ARIES_LEO"].replace("Etsy Messages", "Etsy"), "Aries", "Leo", EN_)),
              ("Italyanca cumle baska ciftin", ("it", dict(KAYIT["it"])["ARIES_VIRGO"], "Aries", "Leo", EN_))):
    try:
        r = C.yeni2(*a)
    except SystemExit as e:
        r = str(e)
    kontrol(f"ceviri 2: {ad} -> DUR", r.startswith("DUR"))
for c in SURUM2:
    T.TOPLU["ilanlar"][c]["ceviri_surum"] = 2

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

        self.toplu_n, self.toplu_eksik, self.toplu_boz = 0, None, None

    def _s(self, url):
        return self.S[re.search(r"/listings/(\d{10})", url)[1]]

    def request(self, method, url, **k):
        if "/listings/batch" in url:
            ids, env = k["params"]["listing_ids"].split(","), url.endswith("/inventory")
            assert method == "GET" and 0 < len(ids) <= 100
            self.toplu_n += 1
            R = [dict(listing_id=int(i), inventory=copy.deepcopy(self.S[i].inv)) if env else self.S[i].ekli(k["params"]["includes"]) for i in ids if i != self.toplu_eksik]
            if self.toplu_boz:
                self.toplu_boz(R, env)
            return Yanit(dict(results=R), min(self.S[i].kota for i in ids))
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
                       "--kapak-kayit", str(Path(d, "KAYIT.json")), "--confirm", T.ONAY.get(mod, "") if confirm is None else confirm, *ek])
    except SystemExit as e:
        return str(e.code)


def yazimlar(m):
    return {lid: len(s.yazim) for lid, s in m.S.items()}


def ocak_kapagi(m, d):
    """Canlida 1 Ocak kapagi var, numarasi magaza-kapak kaydinda (grup 4-6)."""
    kay = {}
    for p in P:
        s, g = m.S[p["ilan"]], T.plan_kur(p["cift"])["gorseller"][0]
        s.dosya[s.R[0]["listing_image_id"]], s.R[0]["alt_text"] = f"{p['cift']}/{g['dosya']}".encode(), g["alt"]
        s.R[0].update(full_width=2000, full_height=2000)
        kay[p["ilan"]] = dict(eski=dict(no=1), yeni=dict(no=s.R[0]["listing_image_id"], sha256=g["sha256"], alt=g["alt"]))
    Path(d, "KAYIT.json").write_text(json.dumps(dict(ilan=kay)))


def kur(grup="1", ek=(), **k):
    m, d = Magaza(**k), tempfile.mkdtemp()
    if T.TOPLU["gruplar"][grup].get("kapak_paketi"):
        ocak_kapagi(m, d)
    Path(d, "DURUM").mkdir()
    r = kos(m, "yedek", d, *ek, grup=grup)
    assert r == 0 and not any(yazimlar(m).values()), r
    for p in P:
        x = T.TOPLU["ilanlar"][p["cift"]]
        x.update(yedek_kosu="1_1", yedek_sha256=json.loads(Path(d, "out", "TOPLU.json").read_text())["ilanlar"][p["ilan"]]["ilan_sha256"],
                 ceviri_sha256=T.metin_sha(T.ceviri_kur(T.plan_kur(p["cift"]), eski_cev(p["cift"]))))
        Path(d, "yedek").mkdir(exist_ok=True)
        Path(d, "out", p["ilan"], "YEDEK").rename(Path(d, "yedek", p["ilan"]))
    return m, d


def yeni_mi(m, p):
    s, q = m.S[p["ilan"]], T.plan_kur(p["cift"])
    return (s.film == [] and [(html.unescape(x["alt_text"]), s.dosya[x["listing_image_id"]]) for x in s.R] == [(g["alt"], f"{p['cift']}/{g['dosya']}".encode()) for g in q["gorseller"]]
            and html.unescape(s.L["description"]) == q["aciklama"] and M.soru_govde(s.soru) == M.soru_govde(q["sorular"])
            and all(html.unescape(s.cev[x]["description"]) == t and s.cev[x]["title"] == f"{x} {p['cift']}" for x, t in T.ceviri_kur({**T.plan_kur(p["cift"]), "yalniz_ceviri": False}, eski_cev(p["cift"])).items()))


def eski_mi(m, p):
    s = m.S[p["ilan"]]
    k1 = f"{p['cift']}/01_KAPAK_DIJITAL.jpg".encode() if p["cift"] in {c for g in T.TOPLU["gruplar"].values() if g.get("kapak_paketi") for c in g["ciftler"]} else b"eski1"
    return (len(s.film) == 1 and [s.dosya[x["listing_image_id"]] for x in s.R] == [k1] + [b"eski%d" % i for i in range(2, 13)] and html.unescape(s.L["description"]).startswith(f"DIGITAL {p['cift']}.")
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


def girdi(kendi_ek=(), eksik=None, ek=(), kapak=None):
    k = Path(tempfile.mkdtemp())
    al = lambda poster: [(f"{p['cift']}/{g['dosya']}", f"{p['cift']}/{g['dosya']}".encode()) for p in P for g in ASIL["gorseller"] if bool(g.get("poster")) == poster and g["dosya"] != eksik]     # noqa: E731
    tar_parca(k / "D/GORSEL_1", [*((x, b"eski kapak" if kapak is not None and x.endswith("/01_KAPAK_DIJITAL.jpg") else v) for x, v in al(False)), *kendi_ek])
    if kapak is not None:
        tar_parca(k / "D/KAPAK_1OCAK", [x for x in al(False) if x[0].endswith("/01_KAPAK_DIJITAL.jpg")][kapak:] + [("BASKA_CIFT/01_KAPAK_DIJITAL.jpg", b"x"), (f"{P[0]['cift']}/02_X.jpg", b"x")])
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

T.TOPLU["gruplar"]["1"]["kapak_paketi"] = "KAPAK_1OCAK"
r, f = girdi(kapak=0)
kontrol("girdi: kapak paketi eski paketteki 01'in yerine gecer, baska dosya eklemez", r == 0 and len(f) == 60)
kontrol("girdi: kapak paketinde bir cift eksikse (eski kapak kalirsa) -> DUR", str(girdi(kapak=1)[0]).startswith("DUR: gorsel"))
del T.TOPLU["gruplar"]["1"]["kapak_paketi"]
kontrol("plan: grup 4, 5, 6'nin kapagi 1 Ocak paketinden", all((ASIL["gruplar"][g].get("kapak_paketi") == "KAPAK_1OCAK") == (g in "456") for g in ASIL["gruplar"]))

# --- toplu okuma (toplu_okuma.py)
def say(m, mod, d, *ek):
    n = m.toplu_n + sum(s.istek for s in m.S.values())
    return kos(m, mod, d, *ek), m.toplu_n + sum(s.istek for s in m.S.values()) - n


def sonuc(d):
    return {i: x["sonuc"] for i, x in json.loads(Path(d, "out2", "TOPLU.json").read_text())["ilanlar"].items()}


TO, L1 = T.TO, P[1]["ilan"]
m, d = kur()
yed = m.toplu_n + sum(s.istek for s in m.S.values())
r1, r2, r3 = say(m, "prova", d), say(m, "yaz", d), say(m, "kontrol", d)
print("  olculen istek (5 ilan): yedek", yed, "prova", r1, "yaz", r2, "kontrol", r3)
kontrol("istek: yedek ilan basina 4, prova 3, ayri okuma 5 (+ grup basina 2), yazim 73", (yed, r1, r3) == (22, (0, 17), (0, 27)) and r2 == (0, 5 * 73 + 1))
EL = {"ceviri": lambda s: s.cev["ja"].update(title="elle"), "fiyat": lambda s: s.inv["products"][0]["offerings"][0]["price"].update(amount=1), "film": lambda s: s.film.append(s._film(3)),
      "kutu": lambda s: s.soru[2].update(question_text="baska"), "etiket": lambda s: s.L.update(tags=["elle"]), "aciklama": lambda s: s.L.update(description="elle")}
for ad, boz in EL.items():
    m, d = kur()
    boz(m.S[L1])
    r = kos(m, "prova", d)
    kontrol(f"prova: elle degisen {ad} yalniz o ilanda FAIL", r == 1 and [i for i, x in sonuc(d).items() if x == "FAIL"] == [L1])
m, d = kur()
m.toplu_boz = lambda R, env: None if env else R[0]["translations"]["de"].update(description="bayat")
kontrol("prova: toplu okuma bayatsa o ilan tekil okunur, dogru sonuc", say(m, "prova", d) == (0, 17 + 15))
m, d = kur()
m.toplu_boz = lambda R, env: None if env else [x["translations"].pop("sv") for x in R] and None
kontrol("prova: eksik gelen dil kendi ucundan okunur", say(m, "prova", d) == (0, 17 + 5))
m, d = kur()
m.toplu_boz = lambda R, env: None if env else [x.update(videos=None, personalization=None, translations=["de"]) for x in R] and None
kontrol("prova: beklenmeyen bicim tekil uclara doner", say(m, "prova", d) == (0, 17 + 5 * 11))
m, d = kur()
m.toplu_eksik = L1
kontrol("prova: toplu okumada ilan eksikse butun ilanlar tekil okunur", say(m, "prova", d) == (0, 2 + 5 * 15))
m, d = kur()
m.toplu_boz = lambda R, env: R[0].update(inventory=None) if env else None
kontrol("prova: toplu envanter bossa butun ilanlar tekil okunur", say(m, "prova", d) == (0, 2 + 5 * 15))
m, d = kur()
for s in m.S.values():
    s.kota = 100
kontrol("prova: kota yetmezse FAIL ve ikinci okuma yok", say(m, "prova", d) == (1, 17))
for mod in ("yedek", "prova"):
    m, d = kur()
    m.toplu_boz = lambda R, env: None if env else R[1]["images"][3].update(alt_text="bayat alt metin")
    r = say(m, mod, d)
    g = json.loads(Path(d, "out", L1, "YEDEK", "ILAN.json").read_text())["gorsel"][3]["alt"] if mod == "yedek" else "Old card 4"
    kontrol(f"{mod}: toplu gorsel listesi bayatsa yalniz o ilan tekil okunur, bayat alt metin yedege girmez", r == (0, (22 - 3 if mod == "yedek" else 17 - 2) + 15) and g == "Old card 4")
m, d = kur()
m.S[L1].film = []
m.toplu_boz = lambda R, env: None if env else R[1].update(videos=[Sahte()._film(7)])
kontrol("yedek: kaldirilmis film toplu okumada bayat gorunse de yedege girmez", kos(m, "yedek", d) == 0 and json.loads(Path(d, "out", L1, "YEDEK", "ILAN.json").read_text())["film"] == [])
m, d = kur()
m.toplu_boz = lambda R, env: None if env else (R[0].pop("price"), R[1].update(videos=[None]))
kontrol("prova: bozuk kayit kosuyu cokertmez, tekil okunur", kos(m, "prova", d) == 0)
m, d = kur()
kos(m, "yaz", d)
m.toplu_boz = lambda R, env: None if env else R[0]["translations"]["de"].update(description="bayat")
kontrol("ayri okuma: toplu okuma bayat FAIL verirse tekil okunur, PASS", say(m, "kontrol", d) == (0, 27 + 15))
m, d = kur()
asil_req = m.request


def hatali(method, url, **k):
    return Yanit({}, 5000, 400) if "/listings/batch" in url else asil_req(method, url, **k)


m.request = hatali
kontrol("prova: Etsy hatasinda durur, tekil yola sapmaz", str(kos(m, "prova", d)).startswith("HATA") and not sum(s.istek for s in m.S.values()) > 5 * 15)
m, d = kur()
s = m.S[P[0]["ilan"]]
s.tek_boz = lambda j, _: j["translations"].update({x: dict(title=c["title"], description=html.escape(T.ceviri_kur(T.plan_kur(P[0]["cift"]), eski_cev(P[0]["cift"]))[x]), tags=c["tags"], language=x) for x, c in s.cev.items()})
kontrol("yaz: tek istekli okuma cevirileri yanlislikla yazilmis gosterse de hepsi yazilir (yazmadan once kendi ucundan)", kos(m, "yaz", d) == 0 and yeni_mi(m, P[0]))
_cag = []
for e_, bek in ((SystemExit("HATA: 500"), 1), (SystemExit("DUR: kota sert tabani"), 1), (SystemExit("DUR: x"), 2), (KeyError("price"), 2)):
    _cag.clear()

    def _is(o, e_=e_):
        _cag.append(o)
        if o == "hazir":
            raise e_
        return 0
    try:
        T.iki_yol(_is, "hazir", "api")
    except SystemExit:
        pass
    kontrol(f"iki_yol: {e_!r} -> {'tekil okunur' if bek == 2 else 'aynen gecer'}", len(_cag) == bek)
_cag.clear()
kontrol("iki_yol: FAIL tekil okunur, son soz onun", T.iki_yol(lambda o: _cag.append(o) or 1, "hazir", "api") == 1 and _cag == ["hazir", "api"])
BAYAT = {"film": lambda j, s: j.update(videos=[s._film(7)]), "kutu": lambda j, s: j["personalization"]["personalization_questions"][2].update(question_text="Left name"),
         "ceviri": lambda j, s: j["translations"]["ja"].update(title="ja " + P[0]["cift"])}
for ad, bayat in BAYAT.items():
    m, d = kur()
    s = m.S[P[0]["ilan"]]
    s.tek_boz = bayat
    EL[ad](s)
    kontrol(f"yaz: kosudan once elle degisen {ad}, tek istekli okuma bayat olsa da -> DUR, yazim yok", str(kos(m, "yaz", d)).startswith("DUR") and not any(yazimlar(m).values()))
m, d = kur()
kos(m, "yaz", d)
s = m.S[P[0]["ilan"]]
iyi, kutu = copy.deepcopy(s.film), copy.deepcopy(s.soru)
s.film.append(s._film(3))
m.toplu_boz = lambda R, env: None if env else R[0].update(videos=[])
kontrol("ayri okuma: geri gelen film, toplu okuma bayat olsa da FAIL", kos(m, "kontrol", d) == 1)
s.film = iyi
s.soru[2]["question_text"] = "baska"
m.toplu_boz = lambda R, env: None if env else R[0]["personalization"].update(personalization_questions=kutu)
kontrol("ayri okuma: degisen kutu, toplu okuma bayat olsa da FAIL", kos(m, "kontrol", d) == 1)
s.soru = kutu
s.R[2], s.R[3] = s.R[3], s.R[2]
kontrol("ayri okuma: iki gorsel yer degistirmisse FAIL", kos(m, "kontrol", d) == 1)


def bozuk_yaz(tek_boz):
    m, d = kur()
    m.S[P[0]["ilan"]].tek_boz = tek_boz
    return kos(m, "yaz", d), m


r, m = bozuk_yaz(lambda j, s: j["translations"]["fr"].update(description="bayat"))
kontrol("yaz: son kontrolde son denemeyi tekil uclar yapar", r == 0 and all(yeni_mi(m, p) for p in P))
r, m = bozuk_yaz(lambda j, s: j["images"].reverse() or [x.update(rank=i + 1) for i, x in enumerate(j["images"])])
kontrol("yaz: son kontrolde gorsel listesi bayatsa DUR yerine yeniden okunur, sonunda tekil", r == 0 and all(yeni_mi(m, p) for p in P))
for ad in ("film", "kutu"):
    m, d = kur()
    s = m.S[P[0]["ilan"]]
    sil = s.request

    def araya(method, url, *a, s=s, sil=sil, ad=ad, **k):      # film kaldirildiktan SONRA (son yazim) biri filmi / kutuyu degistirir, tek istekli okuma eski hali gosterir
        r = sil(method, url, *a, **k)
        if method == "DELETE" and "/videos/" in url:
            iyi = copy.deepcopy(s.soru)
            s.tek_boz = lambda j, _: j.update(videos=[], personalization=dict(personalization_questions=iyi))
            if ad == "kutu":
                s.soru[2]["question_text"] = "baska"
            else:
                s.degis_film = True
        elif getattr(s, "degis_film", False) and method == "GET" and url.endswith("/videos"):
            s.degis_film = False
            s.film.append(s._film(3))
        return r
    s.request = araya
    r = kos(m, "yaz", d)
    kontrol(f"yaz: son yazimdan sonra degisen {ad}, tek istekli okuma bayat olsa da FAIL", r == 1 and not DRIVE[P[0]["ilan"] + ".json"].get("bitti"))

# --- oteki gruplar: yedek, prova, yaz, kontrol, geri
for ad in [x for x in ASIL["gruplar"] if x != "1"]:
    P = [p for p in HEPSI if p["cift"] in ASIL["gruplar"][ad]["ciftler"]]
    m, d = kur(grup=ad)
    k0 = {p["ilan"]: m.S[p["ilan"]].R[0]["listing_image_id"] for p in P}
    ayni = lambda: k0 == {p["ilan"]: m.S[p["ilan"]].R[0]["listing_image_id"] for p in P}     # noqa: E731
    r = [kos(m, "prova", d, grup=ad), kos(m, "yaz", d, grup=ad), all(yeni_mi(m, p) for p in P), ayni(), kos(m, "kontrol", d, grup=ad), kos(m, "geri", d, grup=ad), all(eski_mi(m, p) for p in P), ayni(),
         kos(m, "kontrol", d, "--hedef", "eski", grup=ad), kos(m, "yaz", d, grup=ad), ayni()]
    oc = ad in "456"                                       # 1 Ocak kapagi: numarasi yazimda ve geri donuste hic degismez
    kontrol(f"grup {ad}: {len(P)} ilan yazilir, geri okunur, yedege doner; {'kapak yerinde' if oc else 'kapak yenilenir'} {r}", r == [0, 0, True, oc, 0, 0, True, oc, 0, 0, oc])
    if oc:
        for ne, boz in (("kayit yok", lambda x: {}), ("baska numara", lambda x: {**x, "yeni": {**x["yeni"], "no": 5}}), ("baska dosya", lambda x: {**x, "yeni": {**x["yeni"], "sha256": "0" * 64}}), ("yarim yukleme", lambda x: {**x, "suren": {"no": 1}})):
            m, d = kur(grup=ad)
            j = json.loads(Path(d, "KAYIT.json").read_text())
            x = P[1]["ilan"]                               # ortadaki ilan: ondan oncekine de yazilmamali
            j["ilan"][x] = boz(j["ilan"][x])
            Path(d, "KAYIT.json").write_text(json.dumps(j))
            x = str(kos(m, "yaz", d, grup=ad))
            kontrol(f"grup {ad}: magaza-kapak kaydi tutmuyor ({ne}): yazim yok", "1 Ocak kapagi ayni degil" in x and not any(yazimlar(m).values()) and kos(m, "prova", d, grup=ad) == 1)
        m, d = kur(grup=ad)
        eski_alt, T.TOPLU["ornek_kapak"]["alt"] = T.TOPLU["ornek_kapak"]["alt"], "Another cover"
        x = str(kos(m, "yaz", d, grup=ad))
        T.TOPLU["ornek_kapak"]["alt"] = eski_alt
        kontrol(f"grup {ad}: kapagin alt metni plandaki degil: yazim yok", "1 Ocak kapagi ayni degil" in x and not any(yazimlar(m).values()))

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
_Y = (Path(__file__).resolve().parents[2] / ".github/workflows/dijital-cift-toplu.yml").read_text(encoding="utf-8")
kontrol("is akisi: grup 4-6'da magaza-kapak kaydi iner ve betige verilir", 'case "$GRUP" in 4|5|6) rclone copyto "gdrive:ASTROLOVE/TEMP/MAGAZA_KAPAK/KAYIT.json" _work/KAYIT.json; test -s' in _Y and "--kapak-kayit _work/KAYIT.json" in _Y)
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
