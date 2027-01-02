#!/usr/bin/env python3
"""dijital_ilan_ac testi, SIPARISE OZEL urun (OZEL_URUN: ikitelefon | bulusma | onikiev | gelinoyun | dogumraporu | ciftraporu | ciftposteri | yilraporu | tarotgunluk | burcplan | yeminkitabi | takvim; 4 ya da 5 soru, ilanda dosya yok, made_to_order). Ag KAPALI; sahte Etsy test_dijital_ilan_ac.py'den okunur.
Kullanim: python3 scripts/etsy/test_dijital_ilan_ozel.py"""
import os
import sys
from pathlib import Path

BURASI = Path(__file__).resolve().parent
_kaynak, _ayrac, _ = (BURASI / "test_dijital_ilan_ac.py").read_text(encoding="utf-8").partition("\n# --- gercek plan")
assert _ayrac, "test_dijital_ilan_ac.py bicimi degismis"
exec(compile(_kaynak, "test_dijital_ilan_ac.py", "exec"))          # noqa: S102  Etsy_, Yanit, Token, kontrol, yeni

ANLIK = U
URUN = os.environ.get("OZEL_URUN") or "ikitelefon"
U = json.loads((BURASI / f"dijital_{URUN}.json").read_text(encoding="utf-8"))
U.pop("film", None)          # plana sonradan film eklenince de test ayni kalsin
METIN = json.dumps([U["baslik"], U["etiketler"], U["aciklama"], [g["alt"] for g in U["gorseller"]], U["sorular"]], ensure_ascii=False)
LINK, NG = re.findall(r"listing/(\d+)", U["aciklama"]), len(U["gorseller"])
CANLI = U["okuma_ornegi"]
SORU_YOL = f"/shops/1/listings/{YENI}/personalization?supports_multiple_personalization_questions=true"
TX = next(i for i, q in enumerate(U["sorular"]) if q["question_type"] == "text_input")          # ilk yazi sorusu
DI, DS = [i for i, q in enumerate(U["sorular"]) if q["question_type"] == "dropdown"][0], [i for i, q in enumerate(U["sorular"]) if q["question_type"] == "dropdown"][-1]          # ilk ve son liste
Temel = Etsy_


class Etsy_(Temel):          # noqa: F811
    """+ kisisel dijital canli ornek ve taslagin sorulari. Etsy'nin geri verdigi soruya kimlik ekler, metni HTML kodlar."""
    def __init__(self, *a, dosya404=False, soru_yayin=False, soru_ham=None, soru_bozuk=False, **k):
        super().__init__(*a, **k)
        self.soru, self.dosya404, self.soru_yayin, self.soru_ham, self.soru_bozuk = {}, dosya404, soru_yayin, soru_ham, soru_bozuk
        self.canli = dict(listing_id=int(CANLI), state="active", title="o", description="d", listing_type="download", when_made="made_to_order")
        self.canli_dosya = []
        self.canli_soru = [dict(question_text="Color", question_type="dropdown", required=True, options=[dict(label="Blue")])]

    def request(self, method, url, params=None, data=None, json=None, headers=None, timeout=None):
        yol, y = url.replace(E.API, ""), self.y
        if method == "GET":
            m = re.fullmatch(rf"(?:/shops/1)?/listings/({CANLI}|{YENI})(/\w+)?", yol)
            if m and m[1] == CANLI:
                self.gets += 1
                if m[2] == "/files" and self.dosya404:
                    return y({}, 404)
                return y({None: self.canli, "/files": dict(count=len(self.canli_dosya), results=self.canli_dosya), "/personalization": dict(personalization_questions=self.canli_soru), "/videos": dict(results=[]), "/properties": dict(results=[])}[m[2]])
            if yol == f"/listings/{U['sorusuz_ornek']}/personalization":
                self.gets += 1
                return y(dict(personalization_questions=[]))
            if m and m[2] == "/personalization":
                self.gets += 1
                if YENI in self.soru and not self.soru_bozuk:
                    return y(dict(personalization_questions=self.soru[YENI]))
                return y({}, 404) if self.soru_ham is None else y(self.soru_ham)          # soru_ham: sorusuz taslagin yaniti
            if m and m[2] == "/files" and self.dosya404:
                self.gets += 1
                return y({}, 404)
            return super().request(method, url, params=params)
        if yol.endswith(SORU_YOL.rsplit("/", 1)[1]):
            kes = self._yaz(method, yol)
            if kes and not self.islendi:
                return y({}, self.kod)
            assert (method, yol) == ("POST", SORU_YOL) and data is None and list(json) == ["personalization_questions"], (method, yol, json)
            self.soru[YENI] = [dict({k: html.escape(v) if isinstance(v, str) else v for k, v in q.items()}, question_id=i) for i, q in enumerate(copy.deepcopy(json["personalization_questions"]))]
            if self.soru_yayin:
                self.ilan[YENI]["state"] = "active"
            return y({}, self.kod if kes else 200)
        return super().request(method, url, params=params, data=data, json=json)


def plan(**ek):
    """Gercek plan; yalniz gorsel ozetleri test dosyalarininki, ozellikler sahte kategoriden."""
    p = dict(copy.deepcopy(U), ozellikler=OZ_PLAN, bolum=BOLUM, gecici=False)
    for g in p["gorseller"]:
        ham = JPG(g["dosya"])
        Path(MEDYA, g["dosya"]).write_bytes(ham)
        g["sha256"] = hashlib.sha256(ham).hexdigest()
    p.update(ek)
    D.PLAN_KOK = Path(tempfile.mkdtemp())
    (D.PLAN_KOK / f"dijital_{URUN}.json").write_text(json.dumps(p, ensure_ascii=False), encoding="utf-8")


def kos(s, mod, d, confirm=D.CONFIRM):
    E.requests.request, E.requests.post, E.TokenStore = s.request, s.post, Token
    try:
        return D.main(["--urun", URUN, "--mod", mod, "--out", d, "--durum", str(Path(d, "DURUM.json")), "--medya", MEDYA, "--confirm", confirm])
    except SystemExit as e:
        return str(e.code)


def soru(i, **ek):
    q = copy.deepcopy(U["sorular"])
    q[i] = {k: v for k, v in dict(q[i], **ek).items() if v is not None}
    return dict(sorular=q)


# --- gercek plan
D.plan_kur(URUN)
if URUN == "ikitelefon":
    kontrol("plan: 13 etiket, 12.49 USD, dosya yok, 10 gorsel, 5 zorunlu soru, made_to_order", (U["fiyat"], len(U["dosyalar"]), NG, len(U["sorular"]), U["when_made"]) == (12.49, 0, 10, 5, "made_to_order"))
    kontrol("plan: soru sirasi ve isim siniri", [(q["question_text"], q.get("max_allowed_characters")) for q in U["sorular"]] == [
        ("1st person: zodiac sign", None), ("1st person: first name", 12), ("2nd person: zodiac sign", None), ("2nd person: first name", 12), ("Background color", None)])
    kontrol("plan: 12 burc iki listede ayni, 6 onayli renk", U["sorular"][0]["options"] == U["sorular"][2]["options"] and len(U["sorular"][0]["options"]) == 12
            and [o["label"] for o in U["sorular"][4]["options"]] == ["Midnight Blue", "Burgundy Night", "Emerald Night", "Deep Black", "Light Cream", "Pure White"])
elif URUN == "onikiev":
    kontrol("plan: 13 etiket, 16.24 USD (yuzde 20 indirimle 12.99), dosya yok, 11 gorsel sirali, made_to_order", (len(U["etiketler"]), U["fiyat"], round(U["fiyat"] * .8, 2), len(U["dosyalar"]), U["when_made"], U["gecici"]) == (13, 16.24, 12.99, 0, "made_to_order", False)
            and [g["dosya"] for g in U["gorseller"]] == [f"ilan_{i:02d}{'_b' * (i in (3, 6, 9, 10))}.jpg" for i in range(1, 12)])
    kontrol("plan: kategori, bolum, adet ve ozellikler bulusma planiyla ayni", all(U[a] == json.loads((BURASI / "dijital_bulusma.json").read_text(encoding="utf-8"))[a] for a in ("kategori", "bolum", "adet", "ozellikler")))
    kontrol("plan: baslik ve urun sayilari sabit", U["baslik"] == "Zodiac Couple Question Game, Personalized Printable Date Night Activity, Astrology Anniversary Gift, Digital Download"
            and all(x in U["aciklama"] for x in ("with 156 prompts for date night", "21 pages and 156 prompts, 144 in the twelve houses and 12 on the page for your pair", "Five PDF files", "you play 18 of the 144 house prompts", "within 12 hours of your complete order")))
    kontrol("plan: soru sirasi ve isim siniri", [(q["question_text"], q.get("max_allowed_characters")) for q in U["sorular"]] == [
        ("1st person: zodiac sign", None), ("1st person: first name", 12), ("2nd person: zodiac sign", None), ("2nd person: first name", 12), ("Color", None)])
    kontrol("plan: 12 burc iki listede ayni, 6 onayli renk", U["sorular"][0]["options"] == U["sorular"][2]["options"] and len(U["sorular"][0]["options"]) == 12
            and [o["label"] for o in U["sorular"][4]["options"]] == ["Midnight Blue", "Burgundy Night", "Emerald Night", "Deep Black", "Light Cream", "Pure White"])
elif URUN == "gelinoyun":
    kontrol("plan: 13 etiket, liste 18.74 USD (yuzde 20 indirimle 14.99), dosya yok, 16 gorsel, 5 zorunlu soru, made_to_order", (len(U["etiketler"]), U["fiyat"], round(U["fiyat"] * .8, 2), len(U["dosyalar"]), NG, len(U["sorular"]), U["when_made"]) == (13, 18.74, 14.99, 0, 16, 5, "made_to_order"))
    kontrol("plan: kategori, bolum ve adet sabit; duz tirnak yok", (U["kategori"], U["bolum"], U["adet"]) == (1350, "Couple Printable Art", 999) and [g["dosya"] for g in U["gorseller"]] == [f"ilan_{i:02d}.jpg" for i in range(1, 17)] and not re.search("[\"']", U["baslik"] + U["aciklama"] + "".join(g["alt"] for g in U["gorseller"])))
    kontrol("plan: kesin, ozellikler canli okumadan (kosu 51547892491)", U["gecici"] is False and U["ozellikler"] == {"Occasion": ["Bridal shower"], "Primary color": ["Beige"], "Secondary color": ["Gold"]})
    kontrol("plan: baslik ve urun sayilari sabit", U["baslik"] == "Personalized Bridal Shower Games Printable, Zodiac Couple Trivia, Astrology Wedding Activity, Digital Download" and U["etiketler"][0] == "bridal shower games"
            and all(x in U["aciklama"] for x in ("9 printable games on 10 cards", "(13 cards in all), plus 7 pages for the host", "three about the zodiac and six about the couple", "20 pages each, with 7 host pages and 13 sheets", "take 110 sheets", "take 60 sheets", "within 2 business days", "You receive 5 files")))
    kontrol("plan: soru sirasi, uc etkinlik adi", [(q["question_text"], q.get("max_allowed_characters")) for q in U["sorular"]] == [("1st person: first name and birthday", 60), ("2nd person: first name and birthday", 60), ("Event", None), ("Both zodiac signs", 200), ("Answers for game 7", 1024)]
            and [o["label"] for o in U["sorular"][2]["options"]] == ["Bridal Shower", "Wedding Shower", "Couples Shower"])
    YP = BURASI / "dijital_gelinoyun_yeni.json"
    N = json.loads(YP.read_text(encoding="utf-8")) if YP.is_file() else U          # yayindan sonra liste ana plana islenir
    if "baslik" in N:          # sade hal (1 Oca 2027): son gorseldeki adim sayisi aciklamayla ayni, beyan en son satir
        ADIM = re.findall(r"^(\d)\. ", N["aciklama"].partition("\nHOW TO ORDER\n")[2].partition("\n\n")[0], re.M); ALT = [g["alt"] for g in N["gorseller"]]
        kontrol("yayin listesi: 16 gorsel, 4 adim hem metinde hem son gorselde, her soru kutusu metinde", len(ALT) == 16 and ADIM == ["1", "2", "3", "4"] and ALT[-1].startswith("How to order in four steps,")
                and all(x in N["aciklama"] for x in ("first name and birthday (month and day)", "Bridal Shower, Wedding Shower or Couples Shower", "Type both zodiac signs", "answers for game 7", "up to 20 characters", "Up to 60 characters each", "within 12 hours after we have your order and all the details", "13 cards, 5 x 7 inches: 10 for the games", "in six colors", "take 110 sheets", "5 files: four ZIP files and one PDF")))
        kontrol("yayin listesi: kisa beyan en son satir, tire ve duz tirnak yok, metin kapisi temiz", N["aciklama"].splitlines()[-1] == E.AI_BEYAN_KISA["en"] and not re.search("[–—\"']|astrolove(?!art)", N["baslik"] + N["aciklama"] + "".join(ALT), re.I)
                and D.INDIRME in N["aciklama"] and "not an instant download" in N["aciklama"] and not E.metin_yasak_kapisi("PATCH", "/shops/1/listings/1", data=dict(title=N["baslik"], description=N["aciklama"], alt_text=" ".join(ALT)), mod="ENGEL"))
elif URUN == "yeminkitabi":
    kontrol("plan: 13 etiket, liste 16.24 USD (yuzde 20 indirimle 12.99), dosya yok, 14 gorsel sirali, made_to_order", (len(U["etiketler"]), U["fiyat"], round(U["fiyat"] * .8, 2), len(U["dosyalar"]), U["when_made"], U["gecici"]) == (13, 16.24, 12.99, 0, "made_to_order", False)
            and [g["dosya"] for g in U["gorseller"]] == [f"ilan_{i:02d}.jpg" for i in range(1, 15)])
    kontrol("plan: kategori, bolum, adet ve ozellikler sabit; duz tirnak yok", (U["kategori"], U["bolum"], U["adet"]) == (2078, "Couple Printable Art", 999) and not re.search("[\"']", U["baslik"] + U["aciklama"] + "".join(g["alt"] for g in U["gorseller"]))
            and U["ozellikler"] == {"Occasion": ["Wedding"], "Orientation": ["Vertical"], "Primary color": ["Blue"], "Secondary color": ["Gold"], "Art subject": ["Zodiac", "Stars & celestial", "Love & friendship"]})
    kontrol("plan: baslik, urun sayilari ve ortak indirme cumlesi", U["baslik"] == "Personalized Wedding Vow Books Printable, Zodiac Couple Ceremony Booklet, Fillable Astrology Keepsake, Digital Download" and U["etiketler"][0] == "wedding vow books" and all(x in U["aciklama"] for x in ("INSIDE EACH 12-PAGE BOOK", "four pages to write on", "with three first lines to finish", "You receive 5 files", "Each book takes three sheets of paper", "All 78 zodiac pairs", "within 12 hours after we have your order and all the details", "No physical item is shipped.", D.INDIRME)))
    kontrol("plan: soru sirasi, sinirlar ve iki tarih bicimi", [(q["question_text"], q.get("max_allowed_characters")) for q in U["sorular"]] == [("1st person: first name and zodiac sign", 100), ("2nd person: first name and zodiac sign", 100), ("Wedding date", 40), ("Ceremony city and time", 100), ("How to write the date", None)]
            and [o["label"] for o in U["sorular"][4]["options"]] == ["September 18, 2027", "18 September 2027"])
elif URUN in ("dogumraporu", "ciftraporu"):
    cift = URUN == "ciftraporu"
    liste, net = (31.24, 24.99) if cift else (18.74, 14.99)          # dogumraporu 14.99: Serdar 2 Oca 2027 18:00 "ok"
    kontrol(f"plan: 13 etiket, liste {liste} USD (yuzde 20 indirimle {net}), dosya yok, 12 gorsel sirali, 5 zorunlu soru, made_to_order", (len(U["etiketler"]), U["fiyat"], round(U["fiyat"] * .8, 2), len(U["dosyalar"]), len(U["sorular"]), U["when_made"], U["gecici"]) == (13, liste, net, 0, 5, "made_to_order", False)
            and [g["dosya"] for g in U["gorseller"]] == [f"ilan_{i:02d}{'' if cift else '_c'}.jpg" for i in range(1, 13)])
    if not cift:          # alici insan yorumu beklemesin: baslik, kapak ve ilk paragraf hesaplanmis yazili rapor oldugunu soyler (30 Ara 2026)
        ilk = U["aciklama"].split("\n\n")[0]
        kontrol("plan: hesaplanmis, yazili rapor oldugu baslikta, kapak alt metninde ve ilk paragrafta", U["baslik"] == "Written Birth Chart Reading, Personalized Natal Report PDF, Calculated for You"
                and "Written PDF report, no physical item." in U["gorseller"][0]["alt"] and ilk.startswith("A written, personalized birth chart report in PDF") and "We calculate the chart from" in ilk and "not a live session" in ilk
                and "No astrologer interprets it by hand." in U["aciklama"] and "We use AI tools to help create the artwork and to draft the text." in U["aciklama"] and D.INDIRME in U["aciklama"])
        adim = re.findall(r"^(\d)\. ", U["aciklama"].split("HOW TO ORDER\n")[1].split("\n\n")[0], re.M)
        kontrol("plan: HOW TO ORDER adimlari soru sayisi kadar ve son gorselle ayni", adim == [str(i) for i in range(1, len(U["sorular"]) + 1)] and "in five steps" in U["gorseller"][-1]["alt"])
    kontrol("plan: kategori, bolum, adet ve ozellikler sabit", (U["kategori"], U["bolum"], U["adet"]) == (2078, "Couple Printable Art" if cift else "Single Zodiac Printable", 999) and U["ozellikler"] == dict(
        {"Occasion": ["Anniversary"], "Holiday": ["Valentine's Day"]} if cift else {"Occasion": ["Birthday"]}, **{"Orientation": ["Vertical"], "Primary color": ["Red" if cift else "Blue"], "Secondary color": ["Gold"], "Art subject": ["Zodiac", "Stars & celestial"] + ["Love & friendship"] * cift}))
    kontrol("plan: urun sayilari sabit", all(x in U["aciklama"] for x in (("about 30 illustrated pages", "You receive 4 files", "Length: 31 pages with both birth times, 29 or 30 if one or both are unknown", "up to 16 letters") if cift else ("28 illustrated pages", "The report then has 22 pages", "You receive 2 files", "up to 24 letters", "A phone version with large type", "We cannot make it for anyone under 18")) + ("within 12 hours after we have your order and all the details", "18 and older")))
    kontrol("plan: soru sirasi ve sinirlar", [(q["question_text"], q.get("max_allowed_characters")) for q in U["sorular"]] == ([("1st person", 200), ("2nd person", 200), ("Color", None), ("Your story", 1024), ("Dedication and letter, or none", 1024)] if cift else
            [("First name for the report", 24), ("Birth date and time", 60), ("City and country of birth", 100), ("Color", None), ("Gift dedication, or none", 300)]))
    kontrol("plan: 6 onayli renk", [[o["label"] for o in q["options"]] for q in U["sorular"] if q["question_type"] == "dropdown"] == [["Midnight Blue", "Burgundy Night", "Emerald Night", "Deep Black", "Light Cream", "Pure White"]])
elif URUN == "ciftposteri":
    kontrol("plan: 13 etiket, liste 18.74 USD (yuzde 20 indirimle 14.99), dosya yok, 10 gorsel sirali, 5 zorunlu soru, made_to_order", (len(U["etiketler"]), U["fiyat"], round(U["fiyat"] * .8, 2), len(U["dosyalar"]), len(U["sorular"]), U["when_made"], U["gecici"]) == (13, 18.74, 14.99, 0, 5, "made_to_order", False)
            and [g["dosya"] for g in U["gorseller"]] == [f"ilan_{i:02d}.jpg" for i in range(1, 11)])
    kontrol("plan: kategori, bolum, adet ve ozellikler sabit", (U["kategori"], U["bolum"], U["adet"]) == (2078, "Couple Printable Art", 999) and U["ozellikler"] == {"Occasion": ["Anniversary"], "Holiday": ["Valentine's Day"], "Orientation": ["Vertical"], "Primary color": ["Blue"], "Secondary color": ["Gold"], "Art subject": ["Zodiac", "Stars & celestial", "Love & friendship"]})
    kontrol("plan: baslik, urun sayilari ve ortak indirme cumlesi", U["baslik"].startswith("Couple Sun Moon Rising Print, ") and all(x in U["aciklama"] for x in ("A seven-page guide", "Your color in seven files", "You receive 5 files", "up to 14 letters", "all 78 pairs of signs", "within 12 hours after we have your order and all the details", "within 12 hours after you approve it", "18 and older", "No physical item is shipped.", D.INDIRME)))
    kontrol("plan: soru sirasi ve sinirlar", [(q["question_text"], q.get("max_allowed_characters")) for q in U["sorular"]] == [("1st person", 200), ("2nd person", 200), ("Closing line", 60), ("Color", None), ("Date at the bottom, or none", 48)])
    kontrol("plan: 6 onayli renk", [o["label"] for o in U["sorular"][3]["options"]] == ["Midnight Blue", "Burgundy Night", "Emerald Night", "Deep Black", "Light Cream", "Pure White"])
elif URUN == "takvim":
    kontrol("plan: 13 etiket, liste 24.99 USD (yuzde 20 indirimle 19.99), dosya yok, 14 gorsel sirali, made_to_order", (len(U["etiketler"]), U["fiyat"], round(U["fiyat"] * .8, 2), len(U["dosyalar"]), U["when_made"]) == (13, 24.99, 19.99, 0, "made_to_order")
            and [g["dosya"] for g in U["gorseller"]] == [f"ilan_{i:02d}.jpg" for i in range(1, 15)])
    kontrol("plan: bolum ve adet sabit; kesinse ozellik dolu; yer tutucu yok", (U["bolum"], U["adet"]) == ("2027 Couple Calendars", 999) and (U["gecici"] is True or bool(U["ozellikler"])) and "[" not in U["aciklama"])
    kontrol("plan: baslik, urun sayilari ve ortak indirme cumlesi", U["baslik"].startswith("Personalized 2027 Zodiac Calendar for Couples, ") and all(x in U["aciklama"] for x in ("20 pages, January to December 2027", "four PDF files", "two PDF files, US Letter and A4", "12 full moons and 13 new moons", "within 12 hours after we have all your details", "All 78 zodiac pairs", "No physical item is shipped.", D.INDIRME)))
    kontrol("plan: soru sirasi ve sinirlar", [(q["question_text"], q.get("max_allowed_characters")) for q in U["sorular"]] == [("1st person: name and birthday", 60), ("2nd person: name and birthday", 60), ("Both zodiac signs", 200), ("Color", None), ("Dates and message, or none", 1024)])
    kontrol("plan: 6 onayli renk", [o["label"] for o in U["sorular"][3]["options"]] == ["Midnight Blue", "Burgundy Night", "Emerald Night", "Deep Black", "Light Cream", "Pure White"])
elif URUN in ("yilraporu", "tarotgunluk", "burcplan"):
    fiyat, net, ng, yon, renk, tatil, sayilar, soru_ = {
        "yilraporu": (24.99, 19.99, 12, "Vertical", "Green", {"Holiday": ["New Year's"]}, ("about 35 illustrated pages", "The report then has about 33 pages", "1 PDF in US Letter size", "1 ZIP file with your calendar file (.ics)"),
                      [("First name for the report", 24), ("Birth date and time", 60), ("Birth city, and the city you live in now", 200), ("Color", None), ("Gift dedication or start month, or none", 200)]),
        "tarotgunluk": (14.99, 11.99, 13, "Vertical", "Red", {}, ("about 57 pages", "WHAT YOU GET: 5 PDF FILES", "The cards themselves are not included", "Two finished days as an example"),
                        [("Name for the cover", 24), ("Birthday with year", 40), ("Birth time and city, or unknown", 100), ("Color", None)]),
        "burcplan": (14.99, 11.99, 13, "Horizontal", "Blue", {}, ("135 landscape pages", "1 PDF planner, 135 pages, 11 x 8.25 inches", "1 ZIP file with 28 stickers", "One finished week as an example"),
                     [("Name for the cover", 24), ("Birthday, birth time and city", 120), ("Time zone you live in now", 80), ("Week starts on", None), ("Color", None)])}[URUN]
    kontrol(f"plan: 13 etiket, liste {fiyat} USD (yuzde 20 indirimle {net}), dosya yok, {ng} gorsel sirali, made_to_order", (len(U["etiketler"]), U["fiyat"], round(U["fiyat"] * .8, 2), len(U["dosyalar"]), U["when_made"], U["gecici"]) == (13, fiyat, net, 0, "made_to_order", False)
            and [g["dosya"] for g in U["gorseller"]] == [f"ilan_{i:02d}.jpg" for i in range(1, ng + 1)])
    kontrol("plan: kategori, bolum, adet ve ozellikler sabit", (U["kategori"], U["bolum"], U["adet"]) == (2078, "Single Zodiac Printable", 999)
            and U["ozellikler"] == {"Occasion": ["Birthday"], **tatil, "Orientation": [yon], "Primary color": [renk], "Secondary color": ["Gold"], "Art subject": ["Zodiac", "Stars & celestial"]})
    kontrol("plan: urun sayilari ve ortak indirme cumlesi", all(x in U["aciklama"] for x in (*sayilar, "within 12 hours after we have your order and all the details", "18 and older", D.INDIRME)))
    kontrol("plan: soru sirasi ve sinirlar", [(q["question_text"], q.get("max_allowed_characters")) for q in U["sorular"]] == soru_)
    kontrol("plan: 6 onayli renk", [o["label"] for o in next(q for q in U["sorular"] if q["question_text"] == "Color")["options"]] == ["Midnight Blue", "Burgundy Night", "Emerald Night", "Deep Black", "Light Cream", "Pure White"])
else:
    kontrol("plan: kesin, ozellikler canli okumadan (kosu 51430481251)", U["gecici"] is False and U["ozellikler"] == {"Occasion": ["Anniversary"], "Holiday": ["Valentine's Day"], "Orientation": ["Vertical"], "Primary color": ["Blue"], "Secondary color": ["Gold"], "Art subject": ["Zodiac", "Stars & celestial", "Love & friendship"]})
    kontrol("plan: kategori, bolum ve adet sabit", (U["kategori"], U["bolum"], U["adet"]) == (2078, "Couple Printable Art", 999) and [g["dosya"] for g in U["gorseller"]] == [f"ilan_{i:02d}{'_b' * (i in (2, 3, 4, 8, 9))}.jpg" for i in range(1, 13)])
    kontrol("plan: 13 etiket, 12.49 USD, dosya yok, 12 gorsel, 5 zorunlu soru, made_to_order", (len(U["etiketler"]), U["fiyat"], len(U["dosyalar"]), NG, len(U["sorular"]), U["when_made"]) == (13, 12.49, 0, 12, 5, "made_to_order"))
    kontrol("plan: soru sirasi, 6 onayli renk", [(q["question_text"], q.get("max_allowed_characters")) for q in U["sorular"]] == [("Your color", None), ("1st person: first name and birthday", 40), ("2nd person: first name and birthday", 40), ("Both zodiac signs", 200), ("Special date, place and song", 160)]
            and [o["label"] for o in U["sorular"][0]["options"]] == ["Midnight Blue", "Burgundy Night", "Emerald Night", "Deep Black", "Light Cream", "Pure White"])
kontrol("plan: uzun tire yok; beyan, magaza linki ve 'not an instant download' var", not re.search("[–—]", METIN) and E.beyan_var(U["aciklama"], "en") and LINK == (["4647046047", "4570205473", "4644695644", "4633972427"] if URUN == "onikiev" else ["4647046047", "4644695644", "4633972427"] if URUN in ("gelinoyun", "yeminkitabi") else ["4647046047"]) and "not an instant download" in U["aciklama"])
kontrol("plan: metin kapisi temiz (ENGEL)", not E.metin_yasak_kapisi("POST", "/shops/1/listings", data=dict(title=U["baslik"], description=U["aciklama"], tags=",".join(U["etiketler"]), alt_text=METIN), mod="ENGEL"))
for alan, ad, ek in [("dosya", "dosya varken", dict(dosyalar=[dict(dosya="a.pdf", bayt=1, sha256="")])), ("when_made", "yil araligi", dict(when_made="2020_2026")), ("soru", "bos liste", dict(sorular=[])),
                     ("soru", "6 soru", dict(sorular=U["sorular"] + [dict(U["sorular"][TX], question_text=f"x{i}") for i in range(6 - len(U["sorular"]))])), ("soru", "ayni soru iki kez", dict(sorular=[U["sorular"][0]] * 2)), ("soru", "46 karakter", soru(TX, question_text="x" * 46)),
                     ("soru", "21 karakterlik secenek", soru(DS, options=[dict(label="x" * 21), dict(label="y")])), ("soru", "yinelenen secenek", soru(DS, options=[dict(label="x")] * 2)), ("soru", "dropdown'da instructions", soru(DI, instructions="x")),
                     ("soru", "azami karakter yok", soru(TX, max_allowed_characters=None)), ("soru", "zorunlu degil", soru(TX, required=False)), ("soru", "secenekte fazla alan", soru(DS, options=[dict(label="x", ek=1), dict(label="y")])), ("soru", "bilinmeyen tur", soru(TX, question_type="file")), ("soru", "instructions uzun", soru(TX, instructions="x" * 121))]:
    plan(**ek); s = Etsy_()
    kontrol(f"plan: {ad} -> DUR, istek yok", f"['{alan}']" in str(kos(s, "taslak", yeni())) and not s.yazim and not s.gets)

# --- oku
for d404 in (False, True):
    plan(gecici=True, ozellikler={}, bolum="?"); s, d = Etsy_(dosya404=d404), yeni()
    r = kos(s, "oku", d, ""); j = json.loads(Path(d, "OKUMA.json").read_text())
    kontrol(f"oku: PASS, yazim yok, canli sorular ve dosya yaniti elde ({'404' if d404 else 'bos liste'})", r == 0 and not s.yazim and j["ornek_soru"]["personalization_questions"] == s.canli_soru and (j["ornek_dosya"] is None) == d404 and j["sorusuz_ornek"] == dict(personalization_questions=[]))
for ad, boz in {"anlik ilan": lambda x: x.canli.update(when_made="2020_2026"), "yayinda degil": lambda x: x.canli.update(state="inactive"), "fiziksel": lambda x: x.canli.update(listing_type="physical"), "sorusuz": lambda x: x.canli_soru.clear(), "dosyali": lambda x: x.canli_dosya.append(dict(filename="a.pdf", size_bytes=1, rank=1))}.items():
    s, d = Etsy_(), yeni(); boz(s)
    kontrol(f"oku: ornek {ad} -> DUR, ham yanit kalir", "olcum gecersiz" in str(kos(s, "oku", d, "")) and Path(d, "OKUMA.json").is_file())
s = Etsy_(); s.canli_soru = None
kontrol("oku: soru yaniti bicimi degisikse DUR", "soru yaniti" in str(kos(s, "oku", yeni(), "")))
plan(gecici=True, ozellikler={}); s = Etsy_()
kontrol("gecici plan: taslak DUR", "gecici" in str(kos(s, "taslak", yeni())) and not s.yazim)

# --- taslak
BEKLENEN = 1 + NG + 1 + 2          # ilan, gorseller, sorular, 2 ozellik
for d404 in (False, True):
    plan(); s, d = Etsy_(dosya404=d404), yeni(); r = kos(s, "taslak", d); n = len(s.yazim)
    kontrol(f"taslak: PASS, {BEKLENEN} yazim, taslak kalir, dosya yuklenmez, PATCH / DELETE yok ({'404' if d404 else 'bos liste'})", r == 0 and n == BEKLENEN and s.ilan[YENI]["state"] == "draft" and not s.dosya[YENI] and {m for m, _ in s.yazim} == {"POST", "PUT"})
    kontrol("taslak: sorular aynen yazildi, ikinci kosu ve kontrol yazmaz", D.A.soru_ozeti(s.soru[YENI]) == D.A.soru_ozeti(U["sorular"]) and kos(s, "taslak", d) == 0 and kos(s, "kontrol", d, "") == 0 and len(s.yazim) == n)
kontrol("taslak: gorseller dogru sirada", [x["ham"] for x in s.ilan[YENI]["images"]] == [JPG(g["dosya"]) for g in U["gorseller"]])
kontrol("taslak: istek sayisi ISTEK tahmininin altinda", s.gets + n <= D.ISTEK)
for kod, islendi in ((400, False), (500, False), (500, True)):
    kotu = []
    for kes in range(2, BEKLENEN + 1):
        x, d2 = Etsy_(kes=kes, kod=kod, islendi=islendi), yeni(); a, b = kos(x, "taslak", d2), kos(x, "taslak", d2)
        if b != 0 or len(x.ilan) != 1 or len(x.ilan[YENI]["images"]) != NG or len(x.soru[YENI]) != len(U["sorular"]):
            kotu.append((kes, a, b))
    kontrol(f"taslak: her kesinti noktasi toparlanir ({kod}, {'islendi' if islendi else 'islenmedi'}) {kotu[:2]}", not kotu)
x = Etsy_(soru_yayin=True)
kontrol("taslak: sorudan sonra yayina gectiyse hemen DUR", "taslak degil" in str(kos(x, "taslak", yeni())) and [q[1] for q in x.yazim[-2:]] == [SORU_YOL, f"/shops/1/listings/{YENI}"] and x.yazim[-1][0] == "PATCH" and x.ilan[YENI]["state"] == "inactive")
for ham in ({}, dict(personalization_questions=None), dict(personalization_questions=[]), dict(count=0, results=[])):
    x = Etsy_(soru_ham=ham)
    kontrol(f"taslak: sorusuz taslagin yaniti {ham} olsa da sorular bir kez yazilir", kos(x, "taslak", yeni()) == 0 and [b for _, b in x.yazim].count(SORU_YOL) == 1)
x, d2 = Etsy_(soru_ham=dict(questions=[dict(question_text="x")])), yeni()
kontrol("taslak: taninmayan DOLU soru yaniti -> soru yazilmaz, DUR", "soru yaniti" in str(kos(x, "taslak", d2)) and SORU_YOL not in [b for _, b in x.yazim])
x = Etsy_(soru_ham=dict(results=[]), soru_bozuk=True)
kontrol("kontrol: yazimdan sonra soru yaniti bicimi degisikse DUR", "soru yaniti" in str(kos(x, "taslak", yeni())))
x, d2 = Etsy_(), yeni(); kos(x, "taslak", d2); x.soru[YENI][TX]["instructions"] = "elle"; n2 = len(x.yazim)
kontrol("taslak: elle degismis sorunun ustune yazilmaz", "plandan farkli sorular" in str(kos(x, "taslak", d2)) and len(x.yazim) == n2)
for kotu in ("premium name", "a\npremium name"):
    plan(**soru(TX, instructions=kotu)); x = Etsy_()
    kontrol(f"taslak: soruda yasak ifade {kotu!r} -> yazim yok", "yasak" in str(kos(x, "taslak", yeni())) and not x.yazim)
plan(**soru(DS, options=[dict(label="premium"), dict(label="y")])); x = Etsy_()
kontrol("taslak: secenekte yasak ifade -> yazim yok", "yasak" in str(kos(x, "taslak", yeni())) and not x.yazim)
plan()

# --- kontrol bozulmalari yakalar
for ad, boz in {"soru": lambda x: x.soru[YENI].pop(), "soru ": lambda x: x.soru[YENI][TX].update(max_allowed_characters=11), "soru  ": lambda x: x.soru[YENI][DS]["options"].pop(), "soru   ": lambda x: x.soru[YENI].reverse(),
                "soru    ": lambda x: x.soru[YENI][0].update(required=False), "dosya": lambda x: x.dosya[YENI].append(dict(filename="a.pdf", size_bytes=1, rank=1)), "ayar_when_made": lambda x: x.ilan[YENI].update(when_made="2020_2026")}.items():
    t = copy.deepcopy(s); t.dosya404 = False; boz(t); d2 = yeni(); Path(d2, "DURUM.json").write_text(Path(d, "DURUM.json").read_text())
    kontrol(f"kontrol: {ad.strip()} bozulursa FAIL", kos(t, "kontrol", d2) == 1 and json.loads(Path(d2, "KONTROL.json").read_text())["kotu"] == [ad.strip()])

# --- izin
E.requests.request = E.requests.post = lambda *a, **k: (_ for _ in ()).throw(AssertionError("istek gitti"))


def yasak(lid, yol):
    api = D.Istemci(Token()); api.lid = lid
    try:
        api.post_json(yol, {"personalization_questions": []})
    except SystemExit as e:
        return str(e.code).startswith("YASAK")
    except AssertionError:
        return False


D.PLAN_KOK = BURASI; D.plan_kur(URUN)
kontrol("izin: soru yalniz acilan taslaga", not yasak(str(YENI), SORU_YOL) and yasak(None, SORU_YOL) and yasak("5", SORU_YOL) and yasak(str(YENI), SORU_YOL + "&x=1") and yasak(str(YENI), SORU_YOL.partition("?")[0]))
D.plan_kur("ayniay")
kontrol("izin: sorusuz (anlik indirilen) planda soru yazimi kapali", yasak(str(YENI), SORU_YOL))

print(f"\n{'FAIL ' + str(HATA) if HATA else 'HEPSI PASS'}")
sys.exit(1 if HATA else 0)
