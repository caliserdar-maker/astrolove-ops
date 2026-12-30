#!/usr/bin/env python3
"""cift_poster_toplu testi: ag KAPALI, gercek etsy_common istemcisi, cok ilanli sahte Etsy (HTML kodlu metin, korunmayan yeni deger kimligi, ustune yazilan gorselin renk bagi duser).
Kullanim: python3 scripts/etsy/test_cift_poster_toplu.py"""
import copy
import csv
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
import cift_poster_toplu as T  # noqa: E402
import u2_env_koruma as EK  # noqa: E402

B, E, HATA = T.B, T.E, []
E.mask = lambda v: None
E.time.sleep = lambda n: None
os.environ.update(ETSY_API_KEY="k", ETSY_SHARED_SECRET="s", ETSY_SHOP_ID="1", TOKEN_FILE="yok")
ASIL = copy.deepcopy(T.TOPLU)
KOK = Path(__file__).resolve().parents[2]
FIYAT = [37.49, 49.99, 54.99, 62.49, 68.74, 74.99, 81.24, 87.49, 99.99, 124.99, 49.99, 62.49, 81.24]
UC = ["ARIES_GEMINI", "GEMINI_GEMINI", "ARIES_CANCER"]          # olagan, ayni burc, eski 5 renkli + Yengecli
CIFT_CUMLE = "\n\nEvery symbol is an original hand-drawn AstroLoveArt design."
MEDYA = tempfile.mkdtemp()


def kontrol(ad, kosul):
    print(("PASS " if kosul else "FAIL ") + ad)
    if not kosul:
        HATA.append(ad)


class Yanit:
    def __init__(self, j, kota, kod=200, icerik=b""):
        self._j, self.status_code, self.text, self.content, self.headers = copy.deepcopy(j), kod, "" if kod < 400 else "hata", icerik, {"x-remaining-today": str(kota)}

    def json(self):
        return self._j

    def raise_for_status(self):
        assert self.status_code < 400


class Token:
    access_token, api_key_header = "t", "k:s"

    def __init__(self, *a):
        pass

    def needs_refresh(self, *a):
        return False


class Ilan:
    """Tek ilanin canli hali."""
    def __init__(self, cift, no):
        r, eski, d = T.ILANLAR[cift], cift in ASIL["eski_renkli"], ASIL["donusum"]
        self.a, self.b, self.renk = r["a"], r["b"], d["eski_renk"] if eski else d["yeni_renk"]
        boy = list(zip(d["boy"] if eski else ASIL["boylar"], FIYAT))
        boy.insert(9, (ASIL["kaldir_boy_eski" if eski else "kaldir_boy"], 112.49))
        self.kim, self.taban = {}, no * 10000
        self.L = dict(listing_id=int(r["listing_id"]), state="active", title=html.escape(self.baslik("en")), description=html.escape(self.metin("en")), tags=["x gifts"], materials=["matte art paper"], shop_section_id=5,
                      taxonomy_id=1, shipping_profile_id=9, return_policy_id=8, who_made="i_did", when_made="made_to_order", is_supply=False, should_auto_renew=True, is_customizable=False,
                      is_personalizable=True, listing_type="physical", processing_min=4, processing_max=7, language="en-US", price=dict(amount=3749, divisor=100), production_partners=[dict(production_partner_id=6)])
        self.renk_once = eski                             # 17 eski ilanda once renk, sonra boy sorulur (canli okuma 24 Ara)
        self.inv = self.envanter([(b, c, f, 999, "", True, 4) for c in self.renk for b, f in boy] if eski else [(b, c, f, 999, "", True, 4) for b, f in boy for c in self.renk])
        self.R = [dict(listing_image_id=self.taban + i, alt_text=f"Old {i}", full_width=3000, full_height=3000, url_fullxfull=f"https://i.etsystatic.com/{self.taban + i}.jpg") for i in range(1, 13)]
        self.dosya = {x["listing_image_id"]: b"eski%d" % x["listing_image_id"] for x in self.R}
        self.bag = [dict(property_id=200, value_id=self.kim[(200, c)], image_id=self.taban + 7 + i) for i, c in enumerate(self.renk)]
        ad = [f"Name Under {self.a} (Left)", f"Name Under {self.a} (Right)"] if self.a == self.b else [f"Name Under {self.a}", f"Name Under {self.b}"]
        self.soru = [dict(question_text=t, required=True) for t in (*ad, "Your message")]
        self.cev = {x: dict(title=html.escape(self.baslik(x)), description=html.escape(self.metin(x)), tags=["a b", "c&#39;d"]) for x in B.DILLER}
        self.film = [dict(video_id=self.taban + 77, video_url=f"https://v.etsystatic.com/video/{self.taban + 77}.mp4", width=1, height=1, video_state="active")]

    def metin(self, x, yeni=False):
        c = ASIL["metin"] if x == "en" else ASIL["metin_ceviri"][x]
        c = c + ((ASIL["metin_yengec"] if x == "en" else ASIL["metin_yengec_ceviri"][x]) if "Cancer" in (self.a, self.b) else [])
        t = f"{self.a} & {self.b} print {x}{''.join(' ' + q[0] for q in c[5:])}.  \n⭐ AB. {c[4][0]}\n{c[0][0]}\n{c[1][0]}\n{c[3][0]}\n\nNOT\n{E.ARTWORK_NOTE[x]}{CIFT_CUMLE if x == 'en' else ''}\n"
        for e, y in c if yeni else []:
            t = t.replace(e, y)
        return t

    def baslik(self, x, yeni=False):
        c = (ASIL["baslik_yengec"] if x == "en" else ASIL["baslik_yengec_ceviri"][x])[0]
        return f"{self.a} & {self.b} {x}, {c[0 if 'Cancer' in (self.a, self.b) and not yeni else 1]}, {self.b} Gifts"

    def _k(self, p, v):
        return self.kim.setdefault((p, v), self.taban + 5000 + len(self.kim))

    def envanter(self, s):
        return dict(products=[dict(sku=k, is_deleted=False, property_values=[dict(property_id=513, property_name="Size", scale_id=None, values=[html.escape(b)], value_ids=[self._k(513, b)]),
                                                                             dict(property_id=200, property_name="Primary color", scale_id=None, values=[c], value_ids=[self._k(200, c)])][::-1 if self.renk_once else 1],
                                   offerings=[dict(price=dict(amount=round(f * 100), divisor=100), quantity=n, is_enabled=o, is_deleted=False, readiness_state_id=h)]) for b, c, f, n, k, o, h in s],
                    price_on_property=[513], quantity_on_property=[], sku_on_property=[], readiness_state_on_property=[])

    def hal(self):
        cev = {x: dict(title=B.duz(t["title"]), description=B.duz(t["description"]), tags=[B.duz(g) for g in t["tags"]]) for x, t in self.cev.items()}      # ceviriler Etsy'den HTML kodlu doner
        return copy.deepcopy((self.L, B.secenekler(self.inv), [x["alt_text"] for x in self.R], [self.dosya[x["listing_image_id"]] for x in self.R], cev, self.film, self.soru,
                              {next(c for (p, c), v in self.kim.items() if v == b["value_id"]): [x["listing_image_id"] for x in self.R].index(b["image_id"]) for b in self.bag},
                              [[v["property_id"] for v in p["property_values"]] for p in self.inv["products"]]))


class Magaza:
    def __init__(self, kota=5000, kes=None, kayip=None):
        self.I = {T.ILANLAR[c]["listing_id"]: Ilan(c, i + 1) for i, c in enumerate(UC)}
        self.araya = None                                 # envanter yazildiktan hemen sonra araya giren elle degisiklik
        self.kota, self.kes, self.kayip, self.yazim, self.sayac, self.dus, self.istek, self.boy_one = kota, kes, kayip, [], 900000, 0, 0, False

    def _yanit(self, j, kod=200):
        self.kota -= self.dus
        self.istek += 1
        return Yanit(j, self.kota, kod)

    toplu_n, toplu_eksik, toplu_boz, tek_boz = 0, None, None, None

    def _ekli(self, x, ek):
        """getListing / listings/batch + includes: olculen bicim (27 Ara 2026)."""
        assert ek == "Images,Videos,Translations,Personalization"
        return copy.deepcopy(dict(x.L, images=[dict(g, rank=i + 1) for i, g in enumerate(x.R)], videos=x.film, translations={d: dict(t, language=d) for d, t in x.cev.items()},
                                  personalization=dict(personalization_questions=x.soru)))

    def _bul(self, url):
        m = re.fullmatch(r"(/shops/1)?/listings/(\d+)(.*)", url.replace(E.API, ""))
        return self.I[m[2]], m[3]

    def request(self, method, url, params=None, data=None, json=None, headers=None, timeout=None):
        if method == "GET" and "/listings/batch" in url:
            ids = params["listing_ids"].split(",")
            assert 0 < len(ids) <= 100
            self.toplu_n += 1
            R = [dict(listing_id=int(i), inventory=copy.deepcopy(self.I[i].inv)) if url.endswith("/inventory") else self._ekli(self.I[i], params["includes"]) for i in ids if i != self.toplu_eksik]
            if self.toplu_boz:
                self.toplu_boz(R, url.endswith("/inventory"))
            return self._yanit(dict(results=R))
        x, son = self._bul(url)
        if method == "GET" and son == "" and "Translations" in str((params or {}).get("includes")):
            j = self._ekli(x, params["includes"])
            if self.tek_boz:
                self.tek_boz(j, self)
            return self._yanit(j)
        if method == "GET":
            if son.startswith("/translations/"):
                return self._yanit(x.cev[son[-2:]])
            G = [dict(g, rank=i + 1) for i, g in enumerate(x.R)]
            return self._yanit({"": dict(x.L, images=G), "/images": dict(results=G), "/inventory": x.inv, "/variation-images": dict(results=x.bag), "/personalization": dict(personalization_questions=x.soru),
                                "/properties": dict(results=[dict(property_id=3, value_ids=[4])]), "/videos": dict(results=x.film)}[son])
        self.yazim.append((method, x.L["listing_id"], son))
        if self.kes == len(self.yazim):
            return self._yanit({}, 400)
        if (method, son) == ("PUT", "/inventory"):
            assert json["price_on_property"] == [513]
            x.renk_once = json["products"][0]["property_values"][0]["property_id"] == 200 and not self.boy_one      # sahte Etsy gonderilen sirayi alir; boy_one: boyu kendisi one alir (gercekte olculmedi)
            v = [{q["property_id"]: q["values"][0] for q in p["property_values"]} for p in json["products"]]
            x.inv = x.envanter([(w[513], w[200], *(p["offerings"][0][k] for k in ("price", "quantity")), p["sku"], p["offerings"][0]["is_enabled"],
                                 p["offerings"][0]["readiness_state_id"]) for w, p in zip(v, json["products"])])
            var = {v["value_ids"][0] for p in x.inv["products"] for v in p["property_values"]}
            x.bag = [b for b in x.bag if b["value_id"] in var]
            if self.araya:
                self.araya(x)
        elif method == "DELETE" and son.startswith("/images/"):
            x.R = [g for g in x.R if g["listing_image_id"] != int(son[8:])]
            x.bag = [b for b in x.bag if b["image_id"] != int(son[8:])]
        elif (method, son) == ("POST", "/variation-images"):
            assert all(b["image_id"] in {g["listing_image_id"] for g in x.R} for b in json["variation_images"])
            x.bag = json["variation_images"]
        elif (method, son) == ("PATCH", ""):
            assert data and set(data) <= ({"description", "title"} if "Cancer" in (x.a, x.b) else {"description"})
            x.L.update({k: html.escape(v) for k, v in data.items()})
        elif method == "PUT" and son.startswith("/translations/"):
            x.cev[son[-2:]] = dict(title=html.escape(data["title"]), description=html.escape(data["description"]), tags=[html.escape(g) for g in data["tags"].split(",")])
        else:
            raise AssertionError((method, url))
        return self._yanit(x.L, 502 if self.kayip == len(self.yazim) else 200)

    def post(self, url, files=None, data=None, headers=None, timeout=None):
        x, son = self._bul(url)
        assert son == "/images", url
        self.yazim.append(("POST", x.L["listing_id"], son))
        if self.kes == len(self.yazim):
            return self._yanit({}, 500)
        self.sayac += 1
        i, n = int(data["rank"]) - 1, self.sayac
        g = dict(listing_image_id=n, alt_text=html.escape(data["alt_text"]), full_width=2000, full_height=2000, url_fullxfull=f"https://i.etsystatic.com/{n}.jpg")
        x.dosya[n] = files["image"][1].read()
        if data.get("overwrite") == "true":
            x.bag = [b for b in x.bag if b["image_id"] != x.R[i]["listing_image_id"]]
            x.R[i] = g
        else:
            assert i == len(x.R)
            x.R.append(g)
        return self._yanit({}, 502) if self.kayip == len(self.yazim) else self._yanit(dict(listing_image_id=n), 201)

    def get(self, url, timeout=None):
        m = re.fullmatch(r"https://[iv]\.etsystatic\.com/(?:video/)?(\d+)\.(jpg|mp4)", url)
        return Yanit({}, 0, 200, b"film" if m[2] == "mp4" else next(x.dosya[int(m[1])] for x in self.I.values() if int(m[1]) in x.dosya))


DRIVE = dict(kapali=False, n=0)


def _rclone(k, **_):
    assert k[:2] == ["rclone", "copyto"] and k[3].startswith("gdrive:sahte/") and k[3].endswith(Path(k[2]).name)
    DRIVE["n"] += 1
    return type("R", (), dict(returncode=int(DRIVE["kapali"])))


T.subprocess.run = _rclone


# sahte magazanin metni kisa: ilan kapisi burada yalniz cagriliyor mu diye izlenir, kurallari test_ilan_kapisi.py dener
KAPI = {"cagri": [], "dur": False}


def _kapi(isler):
    KAPI["cagri"].append(([P["ilan"] for P, _ in isler], SIMDI[0].istek))
    if KAPI["dur"]:
        raise SystemExit("DUR: ilan kapisi sahte")


SIMDI = [None]
T.K.toplu_kapi = _kapi


def kos(s, mod, d, confirm=None, hedef="yeni", ilan="", grup="t"):
    SIMDI[0] = s
    E.requests.request, E.requests.post, B.requests.get, E.TokenStore = s.request, s.post, s.get, Token
    yedek = Path(d, "yedek")
    try:
        return T.main(["--mod", mod, "--grup", grup, "--ilan", ilan, "--hedef", hedef, "--out", str(Path(d, "yedek_out" if mod == "yedek" else "out")), "--durum", str(Path(d, "DURUM")), "--durum-uzak", "gdrive:sahte",
                       "--medya", MEDYA, "--yedek", str(yedek), "--confirm", T.ONAY.get(mod, "") if confirm is None else confirm])
    except SystemExit as e:
        return str(e.code)


def kur(ciftler=UC, **k):
    T.TOPLU.clear(); T.TOPLU.update(copy.deepcopy(ASIL))
    T.TOPLU.update(gruplar={"t": list(ciftler)}, eski_renkli_acik=list(ciftler))
    for c in UC:
        T.TOPLU["gorsel_sha"][c] = [hashlib.sha256(f"{c}{g['dosya']}".encode()).hexdigest() for g in ASIL["gorseller"]]
        Path(MEDYA, c).mkdir(exist_ok=True)
        for g in ASIL["gorseller"]:
            Path(MEDYA, c, g["dosya"]).write_bytes(f"{c}{g['dosya']}".encode())
    s, d = Magaza(**k), tempfile.mkdtemp()
    r = kos(s, "yedek", d)
    assert r == 0 and not s.yazim, r
    for lid, o in json.loads(Path(d, "yedek_out", "TOPLU.json").read_text())["ilanlar"].items():
        T.TOPLU["yedek"][lid] = dict(kosu="1_1", sha256=o["sha256"])
        Path(d, "yedek").mkdir(exist_ok=True)
        Path(d, "yedek_out", lid, "YEDEK").rename(Path(d, "yedek", lid))
    s.istek = 0
    return s, d


def tamam(s, c):
    """Ilan tam istenen halde mi (araçtan bagimsiz hesap)."""
    x, r, esk = s.I[T.ILANLAR[c]["listing_id"]], T.ILANLAR[c], Magaza().I[T.ILANLAR[c]["listing_id"]]
    L, sec, alt, dosya, cev, film, soru, bag, sira = x.hal()
    alt = [html.unescape(a) for a in alt]
    beklenen_alt = [(g.get("alt_ayni") if r["a"] == r["b"] and g.get("alt_ayni") else g["alt"]).replace("{a}", r["a"]).replace("{b}", r["b"]) for g in ASIL["gorseller"]]
    if c in ASIL["hediye_kapak"]:                        # kapak_hediye.py --mod esitle'den sonra
        beklenen_alt[0] += f", with the words {ASIL['hediye_kapak'][c]} below the poster"
    renk = ASIL["donusum"]["yeni_renk"]
    return (dosya == [f"{c}{g['dosya']}".encode() for g in ASIL["gorseller"]] and alt == beklenen_alt and sec == ([[b, k, "", f, 999, True, 4] for k in renk for b, f in zip(ASIL["boylar"], FIYAT)] if c in ASIL["eski_renkli"] else [[b, k, "", f, 999, True, 4] for b, f in zip(ASIL["boylar"], FIYAT) for k in renk])
            and sira == [[200, 513] if c in ASIL["eski_renkli"] else [513, 200]] * 78
            and html.unescape(L["description"]) == esk.metin("en", True) and cev == {d: dict(esk.hal()[4][d], title=esk.baslik(d, True), description=B.duz(esk.metin(d, True))) for d in B.DILLER} and {k: v for k, v in L.items() if k != "description"} == {**{k: v for k, v in esk.L.items() if k != "description"}, "title": html.escape(esk.baslik("en", True))}
            and film == esk.film and soru == esk.soru and bag == {k: 8 + i for i, k in enumerate(renk)})


# --- plan (gercek dosya)
ham = json.dumps(ASIL, ensure_ascii=False)
CSV = list(csv.DictReader(open(KOK / "data/pod/pod78_ids.csv", encoding="utf-8")))
kontrol("plan: 77 cift, her biri 14 dosya ozeti; Boga-Basak yok; butun ozetler farkli", len(ASIL["gorsel_sha"]) == 77 and set(ASIL["gorsel_sha"]) == {r["cift"] for r in CSV} - {T.DISARDA}
        and all(len(v) == 14 for v in ASIL["gorsel_sha"].values()) and len({x for v in ASIL["gorsel_sha"].values() for x in v}) == 77 * 14)
kontrol("plan: 17 eski renkli cift; donusum 13 boyu birebir karsilar", len(set(ASIL["eski_renkli"])) == 17 and set(ASIL["eski_renkli"]) <= set(ASIL["gorsel_sha"]) and list(ASIL["donusum"]["boy"].values()) == ASIL["boylar"]
        and all(re.sub(r"[″\"].*| \(.*", "", e) == y.rstrip('"') for e, y in ASIL["donusum"]["boy"].items()))
P1, P2 = (json.loads(Path(B.__file__).with_name(x).read_text(encoding="utf-8")) for x in B.PLANLAR[:2])
esit = lambda t, x, c: E.ARTWORK_NOTE_CERCEVESIZ[x].endswith(c[2][1]) or c[2][1] in E.ARTWORK_NOTE_CERCEVESIZ[x]      # noqa: E731
kontrol("plan: cumlelerin son hali Boga-Basak'ta onaylananla ayni", [y for _, y in ASIL["metin"][:3]] == [P1["metin"][0][1]] + [y for _, y in P2["metin"]]
        and all([y for _, y in ASIL["metin_ceviri"][x][:3]] == [y for _, y in P2["metin_ceviri"][x]] and esit(None, x, ASIL["metin_ceviri"][x]) for x in B.DILLER))
A4_NOTU = {
    "en": "Exception: A4 is printed in Europe, so it suits European orders best and can take longer to reach the US.",
    "de": "Ausnahme: A4 wird in Europa gedruckt und eignet sich daher am besten für Bestellungen in Europa. Die Lieferung in die USA kann länger dauern.",
    "fr": "Exception : le format A4 est imprimé en Europe. Il convient donc le mieux aux commandes en Europe et peut mettre plus de temps à arriver aux États-Unis.",
    "es": "Excepción: el A4 se imprime en Europa, por lo que es la mejor opción para pedidos en Europa y puede tardar más en llegar a Estados Unidos.",
    "it": "Eccezione: il formato A4 viene stampato in Europa, quindi è la scelta migliore per gli ordini in Europa e può impiegare più tempo ad arrivare negli Stati Uniti.",
    "nl": "Uitzondering: A4 wordt in Europa gedrukt en is daarom het meest geschikt voor bestellingen in Europa. De levering in de VS kan langer duren.",
    "sv": "Undantag: A4 trycks i Europa och passar därför bäst för beställningar i Europa. Leveransen till USA kan ta längre tid.",
    "pl": "Wyjątek: format A4 jest drukowany w Europie, dlatego najlepiej sprawdza się przy zamówieniach do Europy, a dostawa do USA może potrwać dłużej.",
    "ja": "例外：A4はヨーロッパで印刷するため、ヨーロッパ宛てのご注文に最適です。アメリカへのお届けには、より時間がかかる場合があります。",
    "ru": "Исключение: формат A4 печатается в Европе, поэтому он лучше всего подходит для заказов в Европу, а доставка в США может занять больше времени."}
D4 = {"en": ASIL["metin"], **ASIL["metin_ceviri"]}
D5 = {x: c + (ASIL["metin_yengec"] if x == "en" else ASIL["metin_yengec_ceviri"][x]) for x, c in D4.items()}
kontrol("plan: A4 notu (Serdar 24 Ara, Soru 152) 10 dilde birebir, teslim satirinin sonunda", set(D4) == {"en", *B.DILLER} and all(
    len(c) == 5 and c[3][1].endswith(("" if x == "ja" else " ") + A4_NOTU[x]) for x, c in D4.items()))
kontrol("plan: incelenen yeni cumleler degismedi (degisen metin yeniden incelenir, sonra bu ozet guncellenir)",
        B.sha(json.dumps({x: c for x, c in D5.items()}, ensure_ascii=False, sort_keys=True).encode()) == "dc932badde3288e5fe3fed0b7c38040e803dd8d968741b1986912f47dfeaf0a8")
kontrol("plan: teslim gunu ve 'zamaninda gelir' sozu kalmadi (10 dil); 'cancer' duzeltmesi yalniz 12 Yengecli ilanda", not any(re.search(r"(?<!\d)[578](?!\d)", y) for c in D4.values() for _, y in c[3:])
        and D4["en"][4][1] == "We print it as shown." and len([c for c in ASIL["gorsel_sha"] if len(T.plan_kur(c)["metin"]) == 6]) == 12 and all({len(v) for v in (T.plan_kur(c)["metin"], *T.plan_kur(c)["metin_ceviri"].values())} == {6 if "CANCER" in c else 5} for c in ASIL["gorsel_sha"]))
kontrol("plan: yeni cumlelerin hicbirinde yasak ifade ya da eski boy sayisi yok (10 dil)", not any(B.CELISKI.search(y) or E.RU_YASAK.search(y)
    or E.metin_yasak_kapisi("PATCH", "/shops/1/listings/1", data={"description": y}, mod="ENGEL") for c in D5.values() for _, y in c))
kontrol("plan: eski ceviri cumleleri 77 ilanin her birinde tam 1 kez (depodaki onayli metin)", all(
    all(B.duz(t["description"]).count(e) == 1 for e, _ in ASIL["metin_ceviri"][x]) for x in B.DILLER for t in json.loads((KOK / f"data/ilan_ceviri/CEVIRI_{x}.json").read_text(encoding="utf-8")) if str(t["listing_id"]) in {r["listing_id"] for r in CSV}))
OK_ = ASIL["ornek_kapak"]["cift"]
ESKI16 = [c for c in ASIL["eski_renkli"] if c != "ARIES_CANCER"]
_yazi = json.loads((Path(__file__).resolve().parents[2] / "data/ilan_kapisi/gorsel_yazi.json").read_text(encoding="utf-8"))["gorsel"]
_eksik = [f"{c}/{i + 1:02d}" for c, x in ASIL["gorsel_sha"].items() for i, h in enumerate(x) if h not in _yazi]
kontrol(f"plandaki her gorselin yazisi okunmus (gorsel_yazi_oku.py); eksik {len(_eksik)}: {_eksik[:3]}", not _eksik)
kontrol("plan: ornek isimli kapak aciklamasi yalniz grup 3'un 27 cifti + son 16 eski renkli ciftte ve yalniz 01'de; oteki 34 cift burc adli aciklamada", len(OK_) == 43 and OK_ == ASIL["gruplar"]["3"] + ESKI16
        and all((("Olivia and Liam and the date June 14, 2024" in g[0]["alt"], "Two Signs, One Bond" in g[0]["alt"]) == ((True, False) if c in OK_ else (False, True))) and g[0]["alt"].startswith(f"{T.ILANLAR[c]['a']} and {T.ILANLAR[c]['b']} zodiac couple poster")
                and g[1]["alt"].startswith("How ") and g[2]["alt"].startswith("Two versions") for c in ASIL["gorsel_sha"] for g in [T.plan_kur(c)["gorseller"]]))
kontrol("plan: uzun tire ve yasak ifade yok; gorsel yazilari 250 harfin altinda", not re.search("[–—]", ham) and not any(E.metin_yasak_kapisi("POST", "/shops/1/listings/1/images", data={"alt_text": g["alt"]}, mod="ENGEL") for c in ASIL["gorsel_sha"] for g in T.plan_kur(c)["gorseller"])
        and all(len(g["alt"]) <= 250 for c in ASIL["gorsel_sha"] for g in T.plan_kur(c)["gorseller"]))
kontrol("plan: grup varsa her ilani plandaki ciftten, ayni ilan iki grupta degil", all(c in ASIL["gorsel_sha"] for g in ASIL["gruplar"].values() for c in g) and len([c for g in ASIL["gruplar"].values() for c in g]) == len({c for g in ASIL["gruplar"].values() for c in g}))

B12 = {"en": ASIL["baslik_yengec"], **ASIL["baslik_yengec_ceviri"]}
kontrol("plan: baslik yalniz 12 Yengecli ilanda degisir, 10 dilde 1 soz; yasak ifade yok; ozet sabit", set(B12) == {"en", *B.DILLER} and all(len(c) == 1 for c in B12.values())
        and all((T.plan_kur(c)["baslik"], T.plan_kur(c)["baslik_ceviri"]) == ((B12["en"], ASIL["baslik_yengec_ceviri"]) if "CANCER" in c else ([], {})) for c in ASIL["gorsel_sha"])
        and not any(E.RU_YASAK.search(c[0][1]) or E.metin_yasak_kapisi("PATCH", "/shops/1/listings/1", data={"title": c[0][1]}, mod="ENGEL") for c in B12.values())
        and B.sha(json.dumps(B12, ensure_ascii=False, sort_keys=True).encode()) == "d2b05cc22f60d4e83e61731015d5d38470856e42eb139b6f69cacfd1b10f3ff1")
_yg = {r["listing_id"] for r in CSV if "CANCER" in r["cift"]}
_bs = {x: {str(t["listing_id"]): B.duz(t["title"]) for t in json.loads((KOK / f"data/ilan_ceviri/CEVIRI_{x}.json").read_text(encoding="utf-8"))} for x in B.DILLER}
kontrol("plan: eski baslik sozu 12 Yengecli ilanda tam 1 kez, oburlerinde yok; yeni soz oburlerinin kalibi; 140 harfi asmaz", len(_yg) == 12 and all(
    _bs[x][r["listing_id"]].count(B12[x][0][0]) == (r["listing_id"] in _yg) and (r["listing_id"] in _yg or B12[x][0][1] in _bs[x][r["listing_id"]]) and len(_bs[x][r["listing_id"]].replace(*B12[x][0])) <= 140 for x in B.DILLER for r in CSV))

# --- yazim
s, d = kur(); once = {i: x.hal() for i, x in s.I.items()}
kontrol("prova: uc ilan PASS, yazim yok", kos(s, "prova", d) == 0 and not s.yazim)
s.istek = 0
kontrol("yaz: uc ilan (olagan, ayni burc, eski 5 renkli) tam istenen halde", kos(s, "yaz", d) == 0 and all(tamam(s, c) for c in UC))
print("  olculen istek / ilan:", s.istek / 3)
kontrol("yaz: istek sayisi tahminin altinda", 50 < s.istek / 3 < B.ISTEK)
kontrol("yaz: her yukleme kaydi Drive'a yazildi", DRIVE["n"] >= 3 * 28)
n = len(s.yazim)
kontrol("ikinci kosu: biten ilanlar atlanir, yazim yok", kos(s, "yaz", d) == 0 and len(s.yazim) == n and [x[1] for x in json.loads(Path(d, "out", "RAPOR.json").read_text())] == ["ZATEN TAMAM"] * 3)
kontrol("kontrol: yeni PASS, eski FAIL", kos(s, "kontrol", d) == 0 and kos(s, "kontrol", d, hedef="eski") == 1)
tek = T.ILANLAR[UC[2]]["listing_id"]
kontrol("geri --ilan: yalniz o ilan yedege doner (eski renkler dahil)", kos(s, "geri", d, ilan=tek) == 0 and s.I[tek].hal() == once[tek] and all(tamam(s, c) for c in UC[:2]))
kontrol("geri: hepsi yedege doner", kos(s, "geri", d) == 0 and {i: x.hal() for i, x in s.I.items()} == once)
n = len(s.yazim)
kontrol("geri yeniden: yazilmamis ilana dokunmaz", kos(s, "geri", d) == 0 and len(s.yazim) == n)
kontrol("geri donen ilanlar yeniden yazilabilir", kos(s, "yaz", d) == 0 and all(tamam(s, c) for c in UC))

s, d = kur([UC[0]]); kos(s, "yaz", d); tam = copy.deepcopy((s, len(s.yazim))); td = d
kontrol("yaz: ilan basina 26 yazim (secenek, aciklama, 9 ceviri, 14 gorsel, renk bagi)", tam[1] == 26)
kotu = []
for ne in ("kes", "kayip"):
    for i in range(27, 54):
        s, d = copy.deepcopy(tam[0]), tempfile.mkdtemp(); __import__("shutil").copytree(td, d, dirs_exist_ok=True); setattr(s, ne, i); kos(s, "geri", d); s.kes = s.kayip = None
        if kos(s, "geri", d) != 0 or s.I[T.ILANLAR[UC[0]]["listing_id"]].hal() != Magaza().I[T.ILANLAR[UC[0]]["listing_id"]].hal():
            kotu.append((ne, i))
kontrol(f"geri donus kesilirse yeniden geri toparlar {kotu[:4]}", not kotu)
for ne in ("kes", "kayip"):
    for c in UC:
        kotu = []
        for i in range(1, 27):
            s, d = kur([c]); setattr(s, ne, i); once = s.I[T.ILANLAR[c]["listing_id"]].hal(); ilk = kos(s, "yaz", d)
            s2 = copy.deepcopy(s); d2 = tempfile.mkdtemp(); __import__("shutil").copytree(d, d2, dirs_exist_ok=True)
            if kos(s, "yaz", d) != 0 or not tamam(s, c):
                kotu.append(("yaz", i, ilk))
            if kos(s2, "geri", d2) != 0 or s2.I[T.ILANLAR[c]["listing_id"]].hal() != once:
                kotu.append(("geri", i, ilk))
        kontrol(f"{ne} ({c}): 26 kesinti noktasinin hepsinde yeniden yaz ve geri toparlar {kotu[:3]}", not kotu)

# --- baslik (12 Yengecli ilan)
s, d = kur([UC[2]]); lid = T.ILANLAR[UC[2]]["listing_id"]; x = s.I[lid]; ilk = copy.deepcopy(x); kos(s, "yaz", d); n = len(s.yazim)
yarim = lambda: (lambda p: p.write_text(json.dumps({k: v for k, v in json.loads(p.read_text()).items() if k != "bitti"})))(Path(d, "DURUM", lid + ".json"))      # noqa: E731  biten ilan atlanir; yarim kalmis sayilsin
yarim(); x.L["title"], x.cev["fr"]["title"] = ilk.L["title"], ilk.cev["fr"]["title"]
kontrol("baslik: kontrol eski basligi FAIL sayar; yeniden yaz yalniz EN baslik + fr cevirisi (+ her kosuda yenilenen renk bagi) yazar", kos(s, "kontrol", d) == 1 and kos(s, "yaz", d) == 0 and tamam(s, UC[2]) and [(a, c) for a, _, c in s.yazim[n:]] == [("PATCH", ""), ("PUT", "/translations/fr"), ("POST", "/variation-images")])
for ad, boz in (("EN", lambda x: x.L.update(title="Aries & Cancer baska")), ("ceviri", lambda x: x.cev["de"].update(title="baska"))):
    for m_ in ("yaz", "geri"):
        yarim(); boz(s.I[lid]); n = len(s.yazim); r = str(kos(s, m_, d))
        kontrol(f"baslik: {ad} basligi ne eski ne yeni -> {m_} DUR, yazim yok", r.startswith("DUR") and "yedekten farkli" in r and len(s.yazim) == n)
        s.I[lid].L["title"], s.I[lid].cev["de"]["title"] = html.escape(ilk.baslik("en", True)), html.escape(ilk.baslik("de", True))
s, d = kur([UC[2]]); T.TOPLU["baslik_yengec"] = [["olmayan soz", "z"]]; r = str(kos(s, "yaz", d))
kontrol("baslik: soz baslikta yok -> DUR, istek yok", "basliginda" in r and "0 kez" in r and s.istek == 0)

for c in (UC[0], UC[2]):
    for ad, boz in (("EN basligi", lambda x: x.L.update(title="elle")), ("de basligi", lambda x: x.cev["de"].update(title="elle")), ("de etiketi", lambda x: x.cev["de"].update(tags=["elle"])), ("yayin durumu", lambda x: x.L.update(state="draft"))):
        s, d = kur([c]); s.araya = boz; r = str(kos(s, "yaz", d)); x = s.I[T.ILANLAR[c]["listing_id"]]; o = copy.deepcopy(x); boz(o)
        kontrol(f"kosu sirasinda elle degisen {ad} ({c}) -> DUR, ezilmez", r.startswith("DUR") and (x.L["title"], x.L["state"], x.cev["de"]) == (o.L["title"], o.L["state"], o.cev["de"]) and not any(y[2] in ("/translations/de", "/images") or (y[2] == "" and ad != "de basligi" and ad != "de etiketi") for y in s.yazim))

# --- durma
s, d = kur(); s.kes = 40; r = kos(s, "yaz", d); y = {b for _, b, _ in s.yazim}
kontrol("ikinci ilanda hata: ilki tamam, ucuncuye hic dokunulmaz, rapor yazilir", r != 0 and tamam(s, UC[0]) and int(T.ILANLAR[UC[2]]["listing_id"]) not in y and [x[1][:5] for x in json.loads(Path(d, "out", "RAPOR.json").read_text())] == ["PASS", "DURDU"])
s, d = kur(); s.kota, s.dus = 340, 1; r = kos(s, "yaz", d)
kontrol("kota yetmezse sonraki ilana baslanmaz, yazilan ilan yarim kalmaz", r == 1 and tamam(s, UC[0]) and {b for _, b, _ in s.yazim} <= {int(T.ILANLAR[c]["listing_id"]) for c in UC[:2]} and json.loads(Path(d, "out", "RAPOR.json").read_text())[-1][1] == "KOTA YETMEDI")
for ad, boz, soz in (("ilan taslak", lambda x: x.L.update(state="draft"), "yayinda degil"), ("isim kutusu baska burc", lambda x: x.soru[0].update(question_text="Name Under Leo"), "beklenen degil"),
                     ("satis olmus", lambda x: x.inv["products"][3]["offerings"][0].update(quantity=998), "adet"), ("metin degismis", lambda x: x.L.update(description="x"), "aciklama"),
                     ("gorsel elle degismis", lambda x: x.R[4].update(listing_image_id=5), "elle bakilmali"), ("film degismis", lambda x: x.film[0].update(video_id=5), "taninmiyor"), ("baslik degismis", lambda x: x.L.update(title="y"), "yedekten farkli")):
    s, d = kur([UC[0]]); boz(s.I[T.ILANLAR[UC[0]]["listing_id"]]); r = str(kos(s, "yaz", d))
    kontrol(f"yaz: {ad} -> DUR, yazim yok", r.startswith("DUR") and soz in r and not s.yazim)
s, d = kur(); T.TOPLU["yedek"][T.ILANLAR[UC[2]]["listing_id"]]["sha256"] = ""; r = str(kos(s, "yaz", d))
kontrol("yaz: son ilanin yedegi sabitlenmemis -> hicbir ilana istek yok", "yedek" in r and not s.yazim and s.istek == 0)
s, d = kur(); Path(MEDYA, UC[2], "14_LIGHT_CREAM.jpg").write_bytes(b"baska"); r = str(kos(s, "yaz", d))
kontrol("yaz: son ilanin bir dosyasi farkli -> hicbir ilana istek yok", "14_LIGHT_CREAM" in r and s.istek == 0)
s, d = kur([UC[0]]); x = s.I[T.ILANLAR[UC[0]]["listing_id"]]; T.TOPLU["metin"] = [["olmayan cumle", "z"]]; r = str(kos(s, "yaz", d))
kontrol("yaz: cumle metinde yok -> DUR, istek yok", "0 kez" in r and s.istek == 0)
s = Magaza(); x = s.I[T.ILANLAR[UC[2]]["listing_id"]]
s0, d = kur([UC[2]]); s0.I[T.ILANLAR[UC[2]]["listing_id"]].inv["products"][0]["offerings"][0]["price"]["amount"] = 1
__import__("shutil").rmtree(Path(d, "yedek")); __import__("shutil").rmtree(Path(d, "yedek_out")); kos(s0, "yedek", d)
o = json.loads(Path(d, "yedek_out", "TOPLU.json").read_text())["ilanlar"][T.ILANLAR[UC[2]]["listing_id"]]; T.TOPLU["yedek"][T.ILANLAR[UC[2]]["listing_id"]]["sha256"] = o["sha256"]
Path(d, "yedek").mkdir(); Path(d, "yedek_out", T.ILANLAR[UC[2]]["listing_id"], "YEDEK").rename(Path(d, "yedek", T.ILANLAR[UC[2]]["listing_id"]))
kontrol("eski renkli: bir boyun fiyati renkten renge farkliysa DUR", "renkten renge" in str(kos(s0, "yaz", d)) and not s0.yazim)
s, d = kur([UC[0]]); DRIVE["kapali"] = True; r = str(kos(s, "yaz", d)); DRIVE["kapali"] = False
kontrol("yaz: durum Drive'a yazilamiyorsa ilk yazimdan once DUR", "kaydedilemedi" in r and not s.yazim)
s, d = kur([UC[0]]); kos(s, "yaz", d); T.TOPLU["gorseller"][0]["alt"] += " x"; n = len(s.yazim)
kontrol("plan degisirse bitmis ilan atlanmaz", kos(s, "yaz", d) == 0 and len(s.yazim) > n and html.unescape(s.I[T.ILANLAR[UC[0]]["listing_id"]].R[0]["alt_text"]).endswith(" x"))
s, d = kur([UC[0]]); _asil = T.subprocess.run; T.subprocess.run = lambda k, **_: type("R", (), dict(returncode=int(len(s.yazim) > 0))); r = str(kos(s, "yaz", d)); T.subprocess.run = _asil
kontrol("yaz: yukleme kaydi Drive'a yazilamazsa gorsel yuklenmez", "kaydedilemedi" in r and not any(y[2] == "/images" for y in s.yazim) and kos(s, "yaz", d) == 0 and tamam(s, UC[0]))


def yedek_boz(c, boz):
    """Canli hal bozukken alinip sabitlenen yedek -> yaz sonucu."""
    s, d = kur([c]); lid = T.ILANLAR[c]["listing_id"]; boz(s.I[lid]); sh = __import__("shutil"); sh.rmtree(Path(d, "yedek")); sh.rmtree(Path(d, "yedek_out")); kos(s, "yedek", d)
    T.TOPLU["yedek"][lid]["sha256"] = json.loads(Path(d, "yedek_out", "TOPLU.json").read_text())["ilanlar"][lid]["sha256"]
    Path(d, "yedek").mkdir(); Path(d, "yedek_out", lid, "YEDEK").rename(Path(d, "yedek", lid))
    return str(kos(s, "yaz", d)) if not s.yazim else "YAZDI", s.yazim


def renk_boz(x):
    for p in x.inv["products"]:
        v = next(q for q in p["property_values"] if q["property_id"] == 200)
        v["values"] = ["Baska Renk" if v["values"][0] == "Warm Parchment" else v["values"][0]]


r = yedek_boz(UC[2], renk_boz)
kontrol("yedekte taninmayan renk -> DUR, yazim yok", r[0].startswith("DUR") and "secenekler beklenen degil" in r[0] and not r[1])
r = yedek_boz(UC[0], lambda x: x.inv.update(products=[p for p in x.inv["products"] if not (p["property_values"][0]["values"][0].startswith("24×30") and p["property_values"][1]["values"][0] == "Deep Black")]))
kontrol("yedekte 24x30 eksik -> DUR, yazim yok", r[0].startswith("DUR") and "secenekler beklenen degil" in r[0] and not r[1])
EY = dict(ham=dict(envanter=dict(products=[dict(property_values=[dict(property_id=i) for i in s_]) for s_ in ((200, 513), (513, 200))])))
try:
    B.renk_once(EY); y_ = ""
except SystemExit as e:
    y_ = str(e.code)
kontrol("secenek sirasi yedekte karisiksa DUR", "karisik" in y_)
s, d = kur(ciftler=(UC[2],)); s.boy_one = True; y_ = kos(s, "yaz", d)
kontrol("Etsy secenek sirasini kendisi degistirirse yaz ve kontrol PASS vermez", y_ != 0 and kos(s, "kontrol", d) != 0 and "secenek_sirasi" in "".join(p.read_text(encoding="utf-8") for p in Path(d).rglob("KONTROL.json")))
s, d = kur(); T.TOPLU["eski_renkli_acik"] = []
kontrol("eski 5 renkli ilan acik listede degilken grupta varsa DUR, istek yok", "eski 5 renkli" in str(kos(s, "yaz", d)) and s.istek == 0)
T.TOPLU["eski_renkli_acik"] = ["ARIES_LEO"]
kontrol("eski 5 renkli: baska ciftin acik olmasi bu ilani acmaz", "eski 5 renkli" in str(kos(s, "yaz", d)) and s.istek == 0)
kontrol("gercek plan: 17 eski renkli ciftin hepsi acik; Koc-Yengec grup eski1'de tek, son 16'si grup eski2'de; baska grupta eski renkli cift yok", sorted(ASIL["eski_renkli_acik"]) == sorted(ASIL["eski_renkli"]) and ASIL["gruplar"]["eski1"] == ["ARIES_CANCER"]
        and ASIL["gruplar"]["eski2"] == ESKI16 and len(ESKI16) == 16 and [c for g in ASIL["gruplar"].values() for c in g if c in ASIL["eski_renkli"]] == ["ARIES_CANCER", *ESKI16])
s, d = kur()
kontrol("onay sozu yanlis, grup yok, ilan grupta degil, Boga-Basak -> DUR, istek yok", all(str(r).startswith("DUR") for r in (kos(s, "yaz", d, confirm="x"), kos(s, "yaz", d, grup="yok"), kos(s, "yaz", d, ilan="4570226386"))) and s.istek == 0)
T.TOPLU["gruplar"]["t"] = [T.DISARDA]
kontrol("Boga-Basak bu aracla yazilamaz", str(kos(s, "yaz", d)).startswith("DUR") and s.istek == 0)
T.TOPLU["gruplar"]["t"] = [UC[0]]
api = B.Istemci(Token()); api.yaz_izni = True; T.sec(T.plan_kur(UC[0]))


def yasak(yol):
    try:
        api._izin("POST", yol)
    except SystemExit:
        return True


kontrol("izin: baska ilan ve film yasak, secili ilanin gorseli serbest", yasak(f"/shops/1/listings/{tek}/images") and yasak(f"/shops/1/listings/{T.ILANLAR[UC[0]]['listing_id']}/videos") and not yasak(f"/shops/1/listings/{T.ILANLAR[UC[0]]['listing_id']}/images"))

# --- girdi paketi
import io  # noqa: E402
import tarfile  # noqa: E402

import cift_poster_girdi as GR  # noqa: E402


def paket(adlar, eksik=None):
    k, m, b = Path(tempfile.mkdtemp()), tempfile.mkdtemp(), io.BytesIO()
    with tarfile.open(fileobj=b, mode="w") as t:
        for ad in adlar:
            i = tarfile.TarInfo(ad); i.size = 3000; t.addfile(i, io.BytesIO(b"z" * 3000))
    for i in range(0, len(b.getvalue()), 4000):
        if i // 4000 != eksik:
            (k / f"PAKET.parca{i // 4000:03d}").write_bytes(b.getvalue()[i:i + 4000])
    try:
        GR.ac(k, m)
        return sorted(str(x.relative_to(m)) for x in Path(m).rglob("*.jpg"))
    except SystemExit as e:
        return str(e.code)


kontrol("paket: parcalar birlesir, dosyalar cikar", paket(["ARIES_LEO/01_KAPAK.jpg", "ARIES_LEO/04_6_RENK.jpg"]) == ["ARIES_LEO/01_KAPAK.jpg", "ARIES_LEO/04_6_RENK.jpg"])
kontrol("paket: eksik parca, yabanci ad ve klasor disina cikan ad -> DUR", all(str(paket(a_, e_)).startswith("DUR") for a_, e_ in ((["ARIES_LEO/01_KAPAK.jpg"] * 3, 1), (["ARIES_LEO/x.jpg"], None), (["../01_KAPAK.jpg"], None), (["TAURUS_VIRGO/01_KAPAK.jpg"], None))))

# --- toplu okuma (toplu_okuma.py)
def say(s, mod, d, **k):
    n = s.istek
    return kos(s, mod, d, **k), s.istek - n


s, d = kur(); TO = B.TO
r1, r2, r3 = say(s, "prova", d), say(s, "yaz", d), say(s, "kontrol", d)
print("  olculen istek (3 ilan): prova", r1, "yaz", r2, "kontrol", r3)
kontrol("istek: prova ilan basina 3, ayri okuma 5 (+ grup basina 2); yazim ilan basina 78", (r1, r3) == ((0, 11), (0, 17)) and r2[0] == 0 and r2[1] == 3 * 78 + 1)
for ad, boz in (("ceviri", lambda x: x.cev["ja"].update(title="elle")), ("fiyat", lambda x: x.inv["products"][5]["offerings"][0]["price"].update(amount=1)), ("film", lambda x: x.film.append(dict(x.film[0], video_id=3))),
                ("kutu", lambda x: x.soru[2].update(question_text="baska")), ("gorsel sirasi", lambda x: x.R.reverse()), ("etiket", lambda x: x.L.update(tags=["elle"]))):
    s, d = kur(); lid = T.ILANLAR[UC[1]]["listing_id"]; boz(s.I[lid]); r = kos(s, "prova", d); o = json.loads(Path(d, "out", "TOPLU.json").read_text())["ilanlar"]
    kontrol(f"prova: elle degisen {ad} yalniz o ilanda FAIL", r == 1 and [i for i in o if o[i]["sonuc"] == "FAIL"] == [lid])
s, d = kur(); s.toplu_boz = lambda R, env: None if env else R[0]["translations"]["de"].update(description="bayat")
kontrol("prova: toplu okuma bayat gelirse o ilan tekil uclardan okunur, dogru sonuc", say(s, "prova", d) == (0, 11 + 16))
s, d = kur(); s.toplu_boz = lambda R, env: None if env else [x["translations"].pop("sv") for x in R] and None
kontrol("prova: toplu okumada eksik gelen dil kendi ucundan okunur", say(s, "prova", d) == (0, 11 + 3))
s, d = kur(); s.toplu_boz = lambda R, env: None if env else [x.update(videos=None, personalization=None, translations=["de"]) for x in R] and None
kontrol("prova: beklenmeyen bicim tekil uclara doner", say(s, "prova", d) == (0, 11 + 3 * 11))
for mod in ("yedek", "prova"):
    s, d = kur(); s.toplu_eksik = T.ILANLAR[UC[1]]["listing_id"]; r = str(kos(s, mod, d))
    kontrol(f"{mod}: toplu okumada ilan eksikse DUR", "eksik ilan" in r and s.toplu_eksik in r)
s, d = kur(); s.toplu_boz = lambda R, env: R[0].update(inventory=None) if env else None
kontrol("prova: toplu envanter bos gelirse DUR", "eksik ilan" in str(kos(s, "prova", d)))


ILK = Magaza()


def bayat_cev(j, s):                                       # EN taze, 9 ceviri hep yedekteki hal (karma bayatlik)
    j["translations"] = {x: dict(t, language=x) for x, t in ILK.I[str(j["listing_id"])].cev.items()}


for ne in ("kosudan once", "envanterden sonra"):
    s, d = kur([UC[0]]); s.tek_boz = bayat_cev; elle = lambda x: x.cev["de"].update(title="elle")      # noqa: E731
    if ne == "kosudan once":
        elle(s.I[T.ILANLAR[UC[0]]["listing_id"]])
    else:
        s.araya = elle
    r = str(kos(s, "yaz", d))
    kontrol(f"yaz: {ne} elle degisen ceviri, toplu okuma bayat olsa da ezilmez", r.startswith("DUR") and s.I[T.ILANLAR[UC[0]]["listing_id"]].cev["de"]["title"] == "elle")
for ad, boz, bayat in (("film", lambda x: x.film.append(dict(x.film[0], video_id=3)), lambda j, s: j.update(videos=j["videos"][:1])),
                       ("kutu", lambda x: x.soru[2].update(question_text="baska"), lambda j, s: j["personalization"]["personalization_questions"][2].update(question_text="Your message"))):
    s, d = kur([UC[0]]); s.araya, s.tek_boz = boz, bayat
    kontrol(f"yaz: kosu sirasinda degisen {ad}, toplu okuma bayat olsa da sonda FAIL", kos(s, "yaz", d) == 1)
for ad, boz, bayat in (("ceviri", lambda x: x.cev["de"].update(title="elle"), bayat_cev), ("film", lambda x: x.film.append(dict(x.film[0], video_id=3)), lambda j, s: j.update(videos=j["videos"][:1])),
                       ("kutu", lambda x: x.soru[2].update(question_text="baska"), lambda j, s: j["personalization"]["personalization_questions"][2].update(question_text="Your message"))):
    s, d = kur([UC[0]]); s.tek_boz = bayat; boz(s.I[T.ILANLAR[UC[0]]["listing_id"]])
    kontrol(f"yaz: kosudan once elle degisen {ad}, toplu okuma bayat olsa da -> DUR, yazim yok", str(kos(s, "yaz", d)).startswith("DUR") and not s.yazim)
s, d = kur([UC[0]]); kos(s, "yaz", d); s.I[T.ILANLAR[UC[0]]["listing_id"]].soru[2].update(question_text="baska"); s.toplu_boz = lambda R, env: None if env else R[0]["personalization"]["personalization_questions"][2].update(question_text="Your message")
kontrol("ayri okuma: degisen kutu, toplu okuma bayat olsa da FAIL", kos(s, "kontrol", d) == 1)
for mod in ("yedek", "prova"):
    s, d = kur(); __import__("shutil").rmtree(Path(d, "yedek_out"), ignore_errors=True); s.toplu_boz = lambda R, env: None if env else R[1]["images"][3].update(alt_text="bayat alt metin")
    r = say(s, mod, d); g = json.loads(next(Path(d, "yedek_out", T.ILANLAR[UC[1]]["listing_id"]).rglob("ILAN.json")).read_text())["gorsel"][3]["alt"] if mod == "yedek" else "Old 4"
    kontrol(f"{mod}: toplu gorsel listesi bayatsa yalniz o ilan tekil okunur, bayat alt metin yedege girmez", r[0] == 0 and r[1] == (17 - 4 if mod == "yedek" else 11 - 2) + 16 and g == "Old 4")


def bayat_son(j, s):                                       # butun yazimlardan sonra tek istekli okuma hep eski ceviriyi gosterir
    if any(y[2] == "/variation-images" for y in s.yazim):
        j["translations"]["fr"]["description"] = "bayat"


s, d = kur([UC[0]]); s.tek_boz = bayat_son
kontrol("yaz: son kontrolde son denemeyi tekil uclar yapar", kos(s, "yaz", d) == 0 and tamam(s, UC[0]))
s, d = kur([UC[0]]); kos(s, "yaz", d); x = s.I[T.ILANLAR[UC[0]]["listing_id"]]; x.R[2], x.R[3] = x.R[3], x.R[2]
kontrol("ayri okuma: iki gorsel yer degistirmisse FAIL", kos(s, "kontrol", d) == 1)
eski_post, kac = Magaza.post, []


def kaydiran(self, url, **k):                              # 5. gorselden sonra galeri sirasi kayar
    r = eski_post(self, url, **k); kac.append(1)
    if len(kac) == 5:
        x = self._bul(url)[0]; x.R[0], x.R[1] = x.R[1], x.R[0]
    return r


s, d = kur([UC[0]]); Magaza.post = kaydiran; r = str(kos(s, "yaz", d)); Magaza.post = eski_post
kontrol("yaz: gorsel sirasi kayarsa hemen o gorselde DUR (6. gorsel yuklenmez)", "5. gorsel beklendigi gibi" in r and len(kac) == 5)
_u = type("U", (), dict(remaining=1, get=lambda self, p, params=None, ok404=False: "UC"))()
_h = TO.Hazir(_u, dict(listing_id=1, images=[], translations=dict(de=dict(language="fr", title="t", description="d", tags=[]), nl=dict(language="nl", title="t", description="d", tags=[]))), dict(products=[1]))
kontrol("Hazir: baska ilanin ya da baska dilin kaydi verilmez, ucundan okunur", (_h.get("/listings/2/inventory"), _h.get("/listings/2", {"includes": "images"}), _h.get("/shops/1/listings/1/translations/de"), _h.get("/listings/1/images")) == ("UC",) * 4
        and _h.get("/shops/1/listings/1/translations/nl")["language"] == "nl" and _h.get("/listings/1/inventory") == dict(products=[1]))
kontrol("plan: gorsel klasoru eslemesi yalniz var olan gruplar icin", set(ASIL["gorsel_klasoru"]) <= set(ASIL["gruplar"]) and ASIL["gorsel_klasoru"] == {"2a": "2"})
h = TO.Hazir(None, dict(listing_id=1))
kontrol("Hazir: yazma yolu yok", not any(hasattr(h, a) for a in ("post", "put", "patch", "delete", "post_json", "put_json", "post_file", "_call")))
kontrol("toplu: 150 ilan 2 parca, 4 istek", (lambda L: (TO.toplu(type("A", (), dict(get=lambda self, p, params=None, ok404=False: L.append(p) or dict(results=[dict(listing_id=i, inventory=dict(products=[1])) for i in params["listing_ids"].split(",")])))(), range(150)), len(L))[1])([]) == 4)

s, d = kur(); __import__("shutil").rmtree(Path(d, "yedek_out"), ignore_errors=True); x = s.I[T.ILANLAR[UC[0]]["listing_id"]]; x.film[0].update(video_id=x.taban + 78, video_url=f"https://v.etsystatic.com/video/{x.taban + 78}.mp4")
s.toplu_boz = lambda R, env: None if env else R[0]["videos"][0].update(video_id=1)
r = say(s, "yedek", d); g = json.loads(next(Path(d, "yedek_out", T.ILANLAR[UC[0]]["listing_id"]).rglob("ILAN.json")).read_text())["film"]
kontrol("yedek: toplu okuma eski filmi gosterse de yedege canlidaki film girer (ilan basina 5 + grup basina 2 istek)", r == (0, 17) and [v["id"] for v in g] == [x.taban + 78])

# --- is akisi
W = "(inputs.mod == 'yaz' && inputs.confirm == 'CIFT_POSTER_CANLI') || (inputs.mod == 'geri' && inputs.confirm == 'CIFT_POSTER_GERI')"
YML = (KOK / ".github" / "workflows" / "cift-poster-toplu.yml").read_text(encoding="utf-8")


def kapili(t):
    kapi = EK.kapi_job_metni(W, "@@").split("@@")[1].split("\n", 1)[1]
    return (kapi in t and EK.KAPI_BAGLANTI.format(kif=EK.kapili_if(W)) in t and "    steps:\n" + EK.onay_sonucu_metni(W) in t and len(re.findall(r"^  [a-z-]+:\n", t.split("\njobs:\n")[1], re.M)) == 2
            and t.index("kilit_bekle.py") < t.index("TEMP/ETSY_TOKEN.json") < t.index("secrets.ETSY_API_KEY"))


kontrol("is akisi: kapi sablonu birebir, kilit tokendan once", kapili(YML))
kontrol("is akisi: bozuk kapi yakalanir", not any(kapili(YML.replace(a_, b_, 1)) for a_, b_ in (("    environment: serdar-yayin\n", ""), ("    needs: serdar-onay\n", ""), ('[ "$REF" = "refs/heads/main" ]', "true"), ("CIFT_POSTER_GERI')", "X')"))))

# --- ilan kapisi: prova ve yaz'da ilk istekten ONCE, butun grupla bir kez; durursa hic istek yok; geri / kontrol / yedek kapiyi cagirmaz
s, d = kur()
for mod, bek in (("prova", True), ("yaz", True), ("kontrol", False), ("geri", False), ("yedek", False)):
    KAPI.update(cagri=[], dur=True)
    n = s.istek
    r = kos(s, mod, d)
    kontrol(f"ilan kapisi {mod}: {'durdurur, istek yok' if bek else 'cagrilmaz'}", KAPI["cagri"] == ([([T.ILANLAR[c]["listing_id"] for c in UC], n)] if bek else []) and (not bek or (str(r).startswith("DUR: ilan kapisi") and s.istek == n and not s.yazim)))
KAPI["dur"] = False

print(f"\n{'FAIL ' + str(HATA) if HATA else 'TUMU PASS'}")
sys.exit(1 if HATA else 0)
