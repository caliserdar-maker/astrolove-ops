#!/usr/bin/env python3
"""fiyat_490.py yerel testi. AG KAPALI (bastan: socket / urllib / denetim kancasi; denenen her ag cagrisi kaydedilir, test FAIL olur).
Etsy taklidi TASIMA katmaninda (etsy_common.requests.request sahte): betik GERCEK ortak istemciden (etsy_common.Etsy._call: metin
yasak kapisi, RU kapisi, AI beyan kapisi, kota sert tabani, x-remaining-today) gecer. Sahte Etsy davranisi (olcumler): PUT inventory
?max_variations_supported=3 olmadan 409 (REFERANS_ILAN_CL.md:49); PUT urunleri yeniden kurar (yeni product_id / offering_id), fiyat
amount = round(price x 100); renk baglari PUT'ta korunur (dijital_fiyat_390 24 Eki 30 PUT olcumu); RU ceviri yoksa 404.
Sentetik ilanlar 9300000001..9300000078 (sahte pod78 listesi). Ilan: Format (514) x Primary color (200) x Size (513) = 3 x 2 x 2 = 12 urun.
Bilinen PASS: kuru (HAZIR, plan_damga, salt okuma: yazma istegi 0), pilot (tek PUT, yalniz hedef fiyat 490, BITTI, YARIM silindi),
toplu (pilot ZATEN, digerleri PASS), aciklamada 4.99 (PATCH, yalniz '9'->'0'; $14.99 dokunulmaz), tekrar kosu (hepsi ZATEN, yazim 0).
Bilinen FAIL: secenek yok / benzer iki ad / fiyat 4.99 degil / draft / Format price_on_property disi / RU'da 4,99 / aciklamada 4,99
(kuru HATA); canli != plan (PUT yok, kosu DUR); PUT yan etkisi (oteki teklif degisti) / PUT 400 / renk bagi dustu / PATCH hatasi (FAIL,
YARIM kalir, DUR); YARIM kaydi var; BITTI var ama canli farkli; pilotsuz toplu / pilot damgasi farkli / pilot onayi farkli; onay yok;
plan dosyasi degistirilmis; kota az (KALAN, yazim yok); Drive yedegi yazilamadi (sahte rclone cikis 1, PUT yok); magaza EUR;
78 listesi disi ilan; kuru kosuda yazma cagrisi salt_okur ile DUR.
Mutasyon: her kural kaynaktan bozulur, test takimi FAIL vermeli (MUTASYONLAR; zayif test olmasin, CLAUDE.md KALITE 3 ve 5).
Kullanim: python3 scripts/etsy/test_fiyat_490.py [--mutasyonsuz] -> SONUC n/n PASS (cikis 1 = FAIL)."""
import contextlib
import copy
import io
import json
import os
import shutil
import socket
import sys
import tempfile
import types
import urllib.parse
import urllib.request
from pathlib import Path

AG_DENEME = []


def _ag_yok(*a, **k):
    AG_DENEME.append(repr(a)[:80])
    raise AssertionError("gercek ag acilmaya calisildi")


socket.socket.connect = _ag_yok
socket.socket.connect_ex = _ag_yok
socket.create_connection = _ag_yok
socket.getaddrinfo = _ag_yok
urllib.request.urlopen = _ag_yok


def _kanca(olay, arg):
    if olay in ("socket.connect", "socket.getaddrinfo", "socket.gethostbyname", "socket.sendto"):
        if olay == "socket.connect" and getattr(arg[0], "family", None) == getattr(socket, "AF_UNIX", -1):
            return
        AG_DENEME.append(olay)
        raise AssertionError("gercek ag acilmaya calisildi: " + olay)


sys.addaudithook(_kanca)

KOK = Path(__file__).resolve().parents[2]
KAYNAK_PY = KOK / "scripts" / "etsy" / "fiyat_490.py"
sys.path.insert(0, str(KOK / "scripts" / "etsy"))
import etsy_common as E  # noqa: E402

_asil_init = E.Etsy.__init__


def _init(self, store):
    _asil_init(self, store)
    self.pace = 0


E.Etsy.__init__ = _init
SHOP = "777"
IDS = [str(9300000001 + i) for i in range(78)]
FORMATLAR = [("Personalized Print", 2490), ("Digital, No Names", 499), ("Personalized Digital", 990)]
RENKLER = [("Midnight Blue", 56285446057), ("Deep Black", 107492567559)]
BOYLAR = [("8x10", 1001), ("11x14", 1002)]
BEYAN = E.AI_BEYAN["en"]
SONUC = []


def k(ad, ok, ayr=""):
    SONUC.append(bool(ok))
    print(("PASS " if ok else "FAIL ") + ad + ("" if ok else f"  [{str(ayr)[:500]}]"), flush=True)


class Yanit:
    def __init__(self, kod, j, kalan):
        self.status_code, self._j = kod, j
        self.headers = {"x-remaining-today": str(kalan)}
        self.text = json.dumps(j)[:300]

    def json(self):
        return self._j


class SahteEtsy:
    """bellekte magaza; requests.request yerine gecer."""
    def __init__(self, kalan=5000):
        self.kalan, self.istek, self.pid = kalan, [], 10 ** 9
        self.ilan, self.inv, self.vimg, self.ru, self.pers = {}, {}, {}, {}, {}
        self.para = "USD"
        self.ayar = dict(put_hata=False, put_yan_etki=False, vimg_dus=False, patch_hata=False, pers_dus=False)

    def yeni_id(self):
        self.pid += 1
        return self.pid

    def uygula(self, body):
        """PUT govdesi -> Etsy'nin dondurecegi envanter (yeni kimlikler)."""
        urunler = []
        for p in body["products"]:
            urunler.append({"product_id": self.yeni_id(), "sku": p.get("sku") or "", "is_deleted": False,
                            "offerings": [{"offering_id": self.yeni_id(), "quantity": o["quantity"], "is_enabled": o["is_enabled"],
                                           "is_deleted": False, "readiness_state_id": o.get("readiness_state_id"),
                                           "price": {"amount": round(float(o["price"]) * 100), "divisor": 100, "currency_code": "USD"}}
                                          for o in p["offerings"]],
                            "property_values": [{"property_id": pv["property_id"], "property_name": pv.get("property_name"),
                                                 "scale_id": pv.get("scale_id"), "scale_name": None, "value_ids": pv.get("value_ids") or [],
                                                 "values": pv["values"]} for pv in p["property_values"]]})
        return {"products": urunler, **{k: list(body.get(k) or []) for k in ("price_on_property", "quantity_on_property",
                                                                             "sku_on_property", "readiness_state_on_property")},
                "listing": None}   # gercek yanit bicimi: testdata_kupa_sade_4607613712.json (listing: null)

    def ilan_kur(self, lid, aciklama=None, state="active", formatlar=None, fiyat_bozuk=False, pop=(514, 200, 513), ru=None):
        formatlar = formatlar or FORMATLAR
        urunler = []
        for fi, (fad, fiyat) in enumerate(formatlar):
            for rad, rid in RENKLER:
                for bad, bid in BOYLAR:
                    pr = fiyat / 100
                    if fiyat_bozuk and fad == "Digital, No Names" and bad == "11x14" and rad == "Deep Black":
                        pr = 5.99
                    urunler.append({"sku": f"POD-X-{bad}" + ("" if fi == 0 else "-DIGITAL"),
                                    "offerings": [{"price": pr, "quantity": 999, "is_enabled": True,
                                                   "readiness_state_id": 1402336022581 if fi == 0 else 1517641240112}],
                                    "property_values": [{"property_id": 514, "property_name": "Format", "value_ids": [2000 + fi], "values": [fad]},
                                                        {"property_id": 200, "property_name": "Primary color", "value_ids": [rid], "values": [rad]},
                                                        {"property_id": 513, "property_name": "Size", "value_ids": [bid], "values": [bad]}]})
        self.inv[lid] = self.uygula({"products": urunler, "price_on_property": list(pop), "sku_on_property": [514, 513],
                                     "readiness_state_on_property": [514]})
        self.ilan[lid] = {"listing_id": int(lid), "state": state, "title": "Aries and Leo Zodiac Couple Poster",
                          "description": aciklama if aciklama is not None else f"Two signs, one story.\n\n{BEYAN}.",
                          "tags": ["zodiac couple", "aries leo"], "is_personalizable": True, "personalization_is_required": False,
                          "personalization_char_count_max": 256, "personalization_instructions": "Names", "price": {"amount": 499},
                          "last_modified_timestamp": 1}
        self.vimg[lid] = [{"property_id": 200, "value_id": rid, "value": rad, "image_id": 8000000 + i} for i, (rad, rid) in enumerate(RENKLER)]
        self.pers[lid] = {"personalization_questions": [{"question_id": 1, "question_text": "Name under Aries", "instructions": "Enter a name",
                                                         "question_type": "text_input", "required": False, "max_allowed_characters": 20,
                                                         "options": []}]}
        self.ru[lid] = ru if ru is not None else {"title": "Овен и Лев", "description": "Два знака. " + E.AI_BEYAN["ru"], "tags": ["зодиак"]}

    def __call__(self, method, url, params=None, data=None, json=None, headers=None, timeout=None):
        u = urllib.parse.urlsplit(url)
        yol, q = u.path.replace("/v3/application", ""), urllib.parse.parse_qs(u.query)
        self.istek.append((method, yol))
        self.kalan -= 1
        parca = yol.strip("/").split("/")

        def y(kod, j=None):
            return Yanit(kod, j if j is not None else {}, self.kalan)
        if method == "GET" and parca == ["shops", SHOP]:
            return y(200, {"shop_id": int(SHOP), "currency_code": self.para})
        if parca[0] == "listings" and parca[1] in self.ilan:
            lid = parca[1]
            if method == "GET" and len(parca) == 2:
                return y(200, copy.deepcopy(self.ilan[lid]))
            if len(parca) == 3 and parca[2] == "inventory":
                if method == "GET":
                    return y(200, copy.deepcopy(self.inv[lid]))
                if method == "PUT":
                    if q.get("max_variations_supported") != ["3"]:
                        return y(409, {"error": "maximum 2 variations"})
                    if self.ayar["put_hata"]:
                        return y(400, {"error": "sahte ret"})
                    self.inv[lid] = self.uygula(json)
                    if self.ayar["put_yan_etki"]:
                        self.inv[lid]["products"][0]["offerings"][0]["quantity"] = 998
                    if self.ayar["vimg_dus"]:
                        self.vimg[lid] = []
                    if self.ayar["pers_dus"]:
                        self.pers[lid] = {"personalization_questions": []}
                    return y(200, copy.deepcopy(self.inv[lid]))
            if method == "GET" and parca[2:] == ["personalization"]:
                return y(200, copy.deepcopy(self.pers[lid]))
            if method == "GET" and parca[2:] == ["translations", "ru"]:
                return y(200, copy.deepcopy(self.ru[lid])) if self.ru.get(lid) else y(404)
        if parca[:2] == ["shops", SHOP] and len(parca) == 5 and parca[2] == "listings" and parca[4] == "variation-images" and method == "GET":
            return y(200, {"results": copy.deepcopy(self.vimg.get(parca[3], []))})
        if parca[:3] == ["shops", SHOP, "listings"] and len(parca) == 4 and method == "PATCH":
            if self.ayar["patch_hata"]:
                return y(400, {"error": "sahte ret"})
            self.ilan[parca[3]].update(dict(data or {}))
            return y(200, copy.deepcopy(self.ilan[parca[3]]))
        return y(404, {"error": f"sahte: {method} {yol}"})

    def yazim(self):
        return [x for x in self.istek if x[0] != "GET"]


# ---------------------------------------------------------------- duzenek
def modul(kaynak=None):
    src = kaynak if kaynak is not None else KAYNAK_PY.read_text(encoding="utf-8")
    m = types.ModuleType("fiyat_490_t")
    m.__file__ = str(KAYNAK_PY)
    exec(compile(src, str(KAYNAK_PY), "exec"), m.__dict__)
    m.OKUMA_BEKLE = 0
    return m


class Duzenek:
    def __init__(self, M, n=3, **ilan_ayar):
        self.M, self.d = M, Path(tempfile.mkdtemp(prefix="f490_"))
        _DIZIN.append(self.d)
        ids = self.d / "ids.csv"
        ids.write_text("listing_id\n" + "\n".join(IDS) + "\n")
        M.IDS_YOL = ids
        self.et = SahteEtsy()
        self.il = IDS[:n]
        for lid in self.il:
            self.et.ilan_kur(lid, **ilan_ayar)
        (self.d / "tok.json").write_text(json.dumps({"keystring": "sahteanahtar0000", "shared_secret": "sahtesir00000000",
                                                     "access_token": "sahte-erisim-0000000000", "refresh_token": "sahte-yenile-000000000",
                                                     "obtained_at": __import__("time").strftime("%Y-%m-%d %H:%M:%S", __import__("time").gmtime()),
                                                     "expires_in": 3600}))
        self.durum = self.d / "durum"
        (self.durum / "BITTI").mkdir(parents=True)
        (self.durum / "YARIM").mkdir(parents=True)
        self.n = 0

    def kos(self, argv, kosu):
        """-> (cikis, out dizini, RAPOR ya da None, yazim istekleri bu kosuda)"""
        self.n += 1
        out = self.d / f"out{self.n}"
        os.environ.update(TOKEN_FILE=str(self.d / "tok.json"), ETSY_SHOP_ID=SHOP)
        E.requests.request = self.et
        once = len(self.et.istek)
        buf = io.StringIO()
        try:
            with contextlib.redirect_stdout(buf):
                rc = self.M.main(["--out", str(out), "--kosu", str(kosu), "--durum-dir", str(self.durum)] + argv)
        except SystemExit as e:
            rc = e
        r = out / "RAPOR.json"
        R = json.loads(r.read_text()) if r.is_file() else None
        self.log = buf.getvalue()
        return rc, out, R, [x for x in self.et.istek[once:] if x[0] != "GET"]

    def durum_aktar(self, out):
        """is akisi always adimi: _out/BITTI ve _out/YARIM -> Drive sabit kayitlar (sonraki kosu _in/durum)."""
        for D in ("BITTI", "YARIM"):
            if (out / D).is_dir():
                for p in (out / D).iterdir():
                    shutil.copy2(p, self.durum / D / p.name)

    def kuru(self, kosu=100, ek=()):
        rc, out, R, yz = self.kos(["--kuru", "--ilanlar", ",".join(self.il), *ek], kosu)
        return rc, out, R, yz

    def plan(self, out):
        return json.loads((out / "PLAN_FIYAT_490.json").read_text())

    def yaz(self, out_kuru, kosu, ek=()):
        p = self.plan(out_kuru)
        return self.kos(["--ilanlar", ",".join(self.il), "--confirm", "FIYAT_490", "--plan", str(out_kuru / "PLAN_FIYAT_490.json"),
                         "--plan-damga", p["plan_damga"], *ek], kosu)


_DIZIN = []


def fiyatlar(inv, fmt):
    return sorted({o["price"]["amount"] for p in inv["products"] for o in p["offerings"]
                   if [pv for pv in p["property_values"] if pv["property_name"] == "Format"][0]["values"][0] == fmt})


def kanon_fiyatsiz(inv):
    x = copy.deepcopy(inv)
    for p in x["products"]:
        p.pop("product_id", None)
        for o in p["offerings"]:
            o.pop("offering_id", None)
            if [pv for pv in p["property_values"] if pv["property_name"] == "Format"][0]["values"][0] == "Digital, No Names":
                o["price"]["amount"] = None
    return x


# ---------------------------------------------------------------- senaryolar
def takim(M, rapor=True):
    sonuc = []

    def kk(ad, ok, ayr=""):
        sonuc.append((ad, bool(ok)))
        if rapor:
            k(ad, ok, ayr)

    # 1. kuru -> pilot -> toplu -> tekrar (bilinen PASS)
    D = Duzenek(M)
    inv0 = {lid: copy.deepcopy(D.et.inv[lid]) for lid in D.il}
    rc, ok_, R, yz = D.kuru()
    kk("kuru: cikis 0, 3 HAZIR, yazma istegi 0, plan_damga <kosu>_<sha12>", rc == 0 and R and R["sayim"] == {"HAZIR": 3} and not yz
       and R["plan_damga"].startswith("100_") and len(R["plan_damga"]) == 16, (rc, R and R["sayim"], yz, D.log[-300:]))
    kk("kuru: ilan basina KURU_ONCE.json (yedek) ve RAPOR.md", all((ok_ / "ilanlar" / lid / "KURU_ONCE.json").is_file() for lid in D.il)
       and (ok_ / "RAPOR.md").is_file())
    rc, o1, R1, yz = D.yaz(ok_, 201, ["--tek", D.il[0]])
    lid = D.il[0]
    kk("pilot: cikis 0, PASS, tek PUT (?max_variations_supported=3), PATCH yok", rc == 0 and R1 and R1["sayim"] == {"PASS": 1}
       and yz == [("PUT", f"/listings/{lid}/inventory")], (rc, R1 and R1["ilanlar"], yz, D.log[-400:]))
    kk("pilot: hedef fiyat 490, oteki formatlar ayni, fiyat disi her alan ayni",
       fiyatlar(D.et.inv[lid], "Digital, No Names") == [490] and fiyatlar(D.et.inv[lid], "Personalized Print") == [2490]
       and fiyatlar(D.et.inv[lid], "Personalized Digital") == [990] and kanon_fiyatsiz(D.et.inv[lid]) == kanon_fiyatsiz(inv0[lid]))
    kk("pilot: BITTI yazildi, YARIM silindi, ONCE / SONRA kaydi", (o1 / "BITTI" / f"{lid}.json").is_file()
       and not (o1 / "YARIM" / f"{lid}.json").exists() and (o1 / "ilanlar" / lid / "ONCE.json").is_file()
       and (o1 / "ilanlar" / lid / "SONRA.json").is_file())
    kk("pilot: oteki ilanlara dokunulmadi", all(D.et.inv[x] == inv0[x] for x in D.il[1:]))
    D.durum_aktar(o1)
    rc, _, R, yz = D.yaz(ok_, 202)
    kk("toplu pilotsuz -> DUR, yazim yok", rc != 0 and R is None and not yz, (rc, yz))
    rc, _, R, yz = D.yaz(ok_, 203, ["--pilot-rapor", str(o1 / "RAPOR.json"), "--pilot-onay", "999"])
    kk("toplu pilot onayi farkli -> DUR, yazim yok", rc != 0 and not yz, (rc, yz))
    rc, o2, R2, yz = D.yaz(ok_, 204, ["--pilot-rapor", str(o1 / "RAPOR.json"), "--pilot-onay", "201"])
    kk("toplu: pilot ZATEN, 2 PASS, 2 PUT", rc == 0 and R2 and R2["sayim"] == {"ZATEN": 1, "PASS": 2} and len(yz) == 2
       and all(fiyatlar(D.et.inv[x], "Digital, No Names") == [490] for x in D.il), (rc, R2 and R2["ilanlar"], yz, D.log[-300:]))
    D.durum_aktar(o2)
    rc, _, R, yz = D.yaz(ok_, 205, ["--pilot-rapor", str(o1 / "RAPOR.json"), "--pilot-onay", "201"])
    kk("tekrar toplu: hepsi ZATEN, yazim 0", rc == 0 and R and R["sayim"] == {"ZATEN": 3} and not yz, (rc, R and R["sayim"], yz))
    rc, _, R, yz = D.kuru(kosu=106)
    kk("tekrar kuru (BITTI ile): hepsi ZATEN, cikis 0", rc == 0 and R and R["sayim"] == {"ZATEN": 3} and not yz, (rc, R and R["sayim"]))
    D.et.inv[D.il[1]]["products"][0]["offerings"][0]["quantity"] = 5
    rc, _, R, yz = D.yaz(ok_, 206, ["--pilot-rapor", str(o1 / "RAPOR.json"), "--pilot-onay", "201"])
    kk("BITTI var ama canli farkli -> HATA, kosu DUR, yazim yok", rc != 0 and R and R["ilanlar"][1]["durum"] == "HATA"
       and R["ilanlar"][2]["durum"] == "KALAN" and not yz, (rc, R and R["ilanlar"]))

    # 2. pilot damgasi farkli kuru plandan -> DUR
    D2 = Duzenek(M)
    rc, okA, _, _ = D2.kuru(kosu=110)
    rc, okB, _, _ = D2.kuru(kosu=111)
    rc, oP, RP, _ = D2.yaz(okA, 211, ["--tek", D2.il[0]])
    D2.durum_aktar(oP)
    rc, _, R, yz = D2.yaz(okB, 212, ["--pilot-rapor", str(oP / "RAPOR.json"), "--pilot-onay", "211"])
    kk("toplu: pilot baska plan_damga ile -> DUR, yazim yok", rc != 0 and not yz, (rc, yz))

    # 3. aciklamada 4.99
    ac = f"Digital, No Names: US$4.99. Print from $14.99 (degismez). 4.99 again.\n\n{BEYAN}."
    D3 = Duzenek(M, n=1, aciklama=ac)
    rc, ok3, R, _ = D3.kuru(kosu=120)
    kk("aciklama 4.99: kuru HAZIR, aciklamada_4_99 listesinde", rc == 0 and R and R["aciklamada_4_99"] == [D3.il[0]], (rc, R and R["ilanlar"]))
    rc, _, R, yz = D3.yaz(ok3, 221, ["--tek", D3.il[0]])
    yeni = D3.et.ilan[D3.il[0]]["description"]
    kk("aciklama 4.99: PUT + PATCH, yalniz 4.99 -> 4.90 ($14.99 ayni)", rc == 0 and [m for m, _ in yz] == ["PUT", "PATCH"]
       and yeni == ac.replace("US$4.99", "US$4.90").replace("4.99 again", "4.90 again"), (rc, yz, yeni[:120], D3.log[-300:]))

    # 4. kuru kapilari (bilinen FAIL)
    for ad, ayar, bek in (
        ("secenek yok (yalniz kucuk harf farkli ad)", dict(formatlar=[("Personalized Print", 2490), ("Digital, No names", 499),
                                                                      ("Personalized Digital", 990)]), "bulunamadi"),
        ("benzer iki ad", dict(formatlar=[("Personalized Print", 2490), ("Digital, No Names", 499), ("Digital No Names", 499)]), "benzer"),
        ("fiyat 4.99 degil (bir urun 5.99)", dict(fiyat_bozuk=True), "4.99 degil"),
        ("state draft", dict(state="draft"), "active degil"),
        ("Format price_on_property disi", dict(pop=(513,)), "price_on_property"),
        ("RU aciklamada 4,99", dict(ru={"title": "x", "description": "Цена 4,99 " + E.AI_BEYAN["ru"], "tags": []}), "ru_aciklama"),
        ("aciklamada 4,99", dict(aciklama=f"Only 4,99.\n{BEYAN}."), "'4,99'"),
        ("baslikta 4.99", dict(), "baslik"),
        ("kisisellestirme talimatinda 4.99", dict(), "kisisel_soru"),
    ):
        Dx = Duzenek(M, n=1, **ayar)
        if ad == "baslikta 4.99":
            Dx.et.ilan[Dx.il[0]]["title"] = "Poster $4.99"
        if ad == "kisisellestirme talimatinda 4.99":
            Dx.et.pers[Dx.il[0]]["personalization_questions"][0]["instructions"] = "No Names option is US$4.99"
        rc, ox, R, yz = Dx.kuru(kosu=130)
        s = R and R["ilanlar"][0]
        kk(f"kuru {ad}: HATA, cikis 1", rc == 1 and s and s["durum"] == "HATA" and bek in " ".join(s["neden"]) and not yz,
           (rc, s, D.log[-200:]))
        p = Dx.plan(ox) if R else {}
        if ad == "state draft" and p:
            p_yol = ox / "PLAN_FIYAT_490.json"
            rc, _, R, yz = Dx.yaz(ox, 231, ["--tek", Dx.il[0]])
            kk("yazim: planda HATA olan ilan -> HATA, PUT yok", rc != 0 and not yz and R and R["ilanlar"][0]["durum"] == "HATA", (rc, yz))
            assert p_yol.is_file()

    # 5. canli != plan -> PUT yok, kosu DUR
    D5 = Duzenek(M)
    rc, ok5, _, _ = D5.kuru(kosu=140)
    D5.et.inv[D5.il[0]]["products"][0]["offerings"][0]["price"]["amount"] = 2590   # oteki teklif canlida degisti
    rc, _, R, yz = D5.yaz(ok5, 241, ["--tek", D5.il[0]])
    kk("canli != plan (oteki teklif fiyati) -> HATA, PUT yok", rc == 1 and R["ilanlar"][0]["durum"] == "HATA" and not yz
       and "plandan farkli" in " ".join(R["ilanlar"][0]["neden"]), (rc, R and R["ilanlar"], yz))
    D5b = Duzenek(M, n=3)
    rc, ok5b, _, _ = D5b.kuru(kosu=142)
    rc, o5p, _, _ = D5b.yaz(ok5b, 243, ["--tek", D5b.il[0]])
    D5b.durum_aktar(o5p)
    D5b.et.ilan[D5b.il[1]]["description"] += " degisti"
    rc, _, R, yz = D5b.yaz(ok5b, 244, ["--pilot-rapor", str(o5p / "RAPOR.json"), "--pilot-onay", "243"])
    kk("toplu: canli aciklama plandan farkli -> HATA, PUT yok, sonraki ilan KALAN (kosu DUR)", rc == 1 and R["ilanlar"][1]["durum"] == "HATA"
       and R["ilanlar"][2]["durum"] == "KALAN" and not yz, (rc, R and R["ilanlar"], yz))
    D5c = Duzenek(M, n=3)
    rc, ok5c, _, _ = D5c.kuru(kosu=145)
    rc, o5q, _, _ = D5c.yaz(ok5c, 246, ["--tek", D5c.il[0]])
    D5c.durum_aktar(o5q)
    D5c.et.ayar["put_yan_etki"] = True
    rc, _, R, yz = D5c.yaz(ok5c, 247, ["--pilot-rapor", str(o5q / "RAPOR.json"), "--pilot-onay", "246"])
    kk("toplu: yazim FAIL -> sonraki ilan KALAN (kosu DUR), tek PUT", rc == 1 and [x["durum"] for x in R["ilanlar"]] == ["ZATEN", "FAIL", "KALAN"]
       and len(yz) == 1, (rc, R and [x["durum"] for x in R["ilanlar"]], yz))

    # 6. yazim sonrasi dogrulama (FAIL, YARIM kalir, DUR)
    for ad, ayar in (("PUT yan etkisi (oteki teklifin adedi degisti)", "put_yan_etki"), ("PUT 400", "put_hata"),
                     ("renk bagi dustu", "vimg_dus"), ("kisisellestirme sorulari dustu", "pers_dus")):
        Dy = Duzenek(M, n=2)
        rc, oky, _, _ = Dy.kuru(kosu=150)
        Dy.et.ayar[ayar] = True
        rc, oy, R, yz = Dy.yaz(oky, 251, ["--tek", Dy.il[0]])
        kk(f"yazim {ad}: FAIL, YARIM kaldi, BITTI yok", rc == 1 and R and R["ilanlar"][0]["durum"] == "FAIL"
           and (oy / "YARIM" / f"{Dy.il[0]}.json").is_file() and not (oy / "BITTI").exists(), (rc, R and R["ilanlar"], Dy.log[-300:]))
    Dz = Duzenek(M, n=1, aciklama=f"Price 4.99.\n{BEYAN}.")
    rc, okz, _, _ = Dz.kuru(kosu=155)
    Dz.et.ayar["patch_hata"] = True
    rc, oz, R, yz = Dz.yaz(okz, 255, ["--tek", Dz.il[0]])
    kk("yazim aciklama PATCH hatasi: FAIL, YARIM kaldi", rc == 1 and R["ilanlar"][0]["durum"] == "FAIL" and (oz / "YARIM" / f"{Dz.il[0]}.json").is_file(),
       (rc, R and R["ilanlar"]))
    # YARIM kaydi sonraki kosuda HATA
    Dz.durum_aktar(oz)
    Dz.et.ayar["patch_hata"] = False
    rc, _, R, yz = Dz.yaz(okz, 256, ["--tek", Dz.il[0]])
    kk("YARIM kaydi var -> HATA, yazim yok", rc == 1 and R["ilanlar"][0]["durum"] == "HATA" and "YARIM" in " ".join(R["ilanlar"][0]["neden"])
       and not yz, (rc, R and R["ilanlar"], yz))

    # 7. kota az -> KALAN, yazim yok
    D7 = Duzenek(M)
    rc, ok7, _, _ = D7.kuru(kosu=160)
    D7.et.kalan = M.ISTEK_YAZ + M.KOTA_SINIRI + 1
    rc, _, R, yz = D7.yaz(ok7, 261, ["--tek", D7.il[0]])
    kk("kota az (okuma sonrasi) -> KALAN, yazim yok", rc == 1 and R and R["ilanlar"][0]["durum"] == "KALAN" and not yz, (rc, R and R["ilanlar"], yz))

    # 8. Drive yedegi yazilamadi (gercek drive_kayit, sahte rclone cikis 1) -> PUT yok
    D8 = Duzenek(M)
    rc, ok8, _, _ = D8.kuru(kosu=170)
    b = D8.d / "bin"
    b.mkdir()
    (b / "rclone").write_text("#!/bin/sh\necho sahte rclone hata >&2\nexit 1\n")
    (b / "rclone").chmod(0o755)
    yol0 = os.environ["PATH"]
    os.environ["PATH"] = f"{b}:{yol0}"
    try:
        rc, _, R, yz = D8.yaz(ok8, 271, ["--tek", D8.il[0], "--kayit-uzak", "gdrive:OFIS/FIYAT_490/271"])
    finally:
        os.environ["PATH"] = yol0
    kk("Drive ONCE yedegi yazilamadi -> HATA, PUT yok", rc == 1 and R and R["ilanlar"][0]["durum"] == "HATA" and not yz, (rc, R and R["ilanlar"], yz))

    # 9. arguman / plan kapilari
    D9 = Duzenek(M)
    rc, ok9, _, _ = D9.kuru(kosu=180)
    p = D9.plan(ok9)
    rc, _, _, yz = D9.kos(["--ilanlar", ",".join(D9.il), "--confirm", "YANLIS", "--plan", str(ok9 / "PLAN_FIYAT_490.json"),
                           "--plan-damga", p["plan_damga"], "--tek", D9.il[0]], 281)
    kk("onay yanlis -> DUR, yazim yok", rc != 0 and not yz, (rc, yz))
    bozuk = copy.deepcopy(p)
    bozuk["girdiler"]["ilan"][D9.il[0]]["hedef"] = [0]
    (D9.d / "bozuk.json").write_text(json.dumps(bozuk))
    rc, _, _, yz = D9.kos(["--ilanlar", ",".join(D9.il), "--confirm", "FIYAT_490", "--plan", str(D9.d / "bozuk.json"),
                           "--plan-damga", p["plan_damga"], "--tek", D9.il[0]], 282)
    kk("plan dosyasi degistirilmis (sha256 tutmaz) -> DUR (plan_damga / sha256), yazim yok", isinstance(rc, SystemExit)
       and "sha256" in str(rc) and not yz, (rc, yz))
    rc, _, _, yz = D9.kos(["--ilanlar", D9.il[0], "--confirm", "FIYAT_490", "--plan", str(ok9 / "PLAN_FIYAT_490.json"),
                           "--plan-damga", p["plan_damga"]], 283)
    kk("ilan listesi kuru plandan farkli -> DUR, yazim yok", rc != 0 and not yz, (rc, yz))
    rc, _, _, yz = D9.kos(["--kuru", "--ilanlar", "9399999999"], 284)
    kk("78 listesi disi ilan -> DUR", rc != 0 and not yz, rc)
    D9.et.para = "EUR"
    rc, _, _, yz = D9.kuru(kosu=185)
    kk("magaza para birimi EUR -> DUR", rc != 0 and not yz, rc)
    D9.et.para = "USD"

    # 10. kuru kosuda yazma cagrisi salt_okur ile durur
    D10 = Duzenek(M, n=1)
    asil = M.calistir

    def yazmaya_calis(api, shop, a):
        api.put_json(f"/listings/{IDS[0]}/inventory?max_variations_supported=3", {"products": []})
        return [], {}
    M.calistir = yazmaya_calis
    try:
        rc, _, _, yz = D10.kuru(kosu=190)
    finally:
        M.calistir = asil
    kk("kuru: yazma cagrisi salt_okur ile DUR, istek gitmedi", rc != 0 and not yz and "salt okuma" in str(rc), (rc, yz))

    kk("ag: gercek ag cagrisi yok", not AG_DENEME, AG_DENEME[:3])
    return sonuc


# ---------------------------------------------------------------- mutasyonlar
MUTASYONLAR = [   # (kural, [(eski, yeni)]) eski metin kaynakta TAM BIR kez gecmeli
    ("yanlis secenege yazma", [("        if v == secenek:\n", "        if v != secenek:\n")]),
    ("oteki teklifin fiyatini degistirme", [('"price": YENI if i in hset else para(o.get("price"))',
                                             '"price": YENI if i in hset else round(para(o.get("price")) - 0.01, 2)')]),
    ("plan uyusmazliginda yazma", [("    if farklar:\n", "    if False:\n")]),
    ("dogrulama atlama", [("        f = dogrula(c1, inv_bek, k0, ozet_bek)\n", "        f = []\n")]),
    ("beklenen fiyat yeni degil", [('        pr["amount"] = round(YENI * pr["divisor"])\n', '        pr["amount"] = pr["amount"]\n')]),
    ("eski fiyat 4.99 kapisi yok", [('        elif pr.get("amount") != round(ESKI * BOLEN):\n', '        elif False:\n')]),
    ("state kapisi yok", [('    if L.get("state") != "active":\n', '    if False:\n')]),
    ("YARIM kapisi yok", [("            if yk and yk.is_file():\n", "            if False:\n")]),
    ("pilot kapisi yok", [("        if len(L) > 1:\n            pilot_kapisi", "        if False:\n            pilot_kapisi")]),
    ("benzer ad kapisi yok", [("    elif len(benzer) > 1:\n", "    elif False:\n")]),
    ("price_on_property kapisi yok", [("    if pid is not None and pid not in (inv.get(\"price_on_property\") or []):\n",
                                       "    if False:\n")]),
    ("kuru salt okuma yok", [("        salt_okur(api)\n", "        pass\n")]),
    ("kisisellestirme sorulari dogrulamasi yok", [('    if i1["pers_sha"] != k0["pers_sha"]:\n', "    if False:\n")]),
    ("RU / baslik metin kapisi yok", [('        if alan != "aciklama" and (s["nokta"] or s["virgul"]):\n', "        if False:\n")]),
    ("kota kapisi yok (okuma sonrasi)", [("    if api.remaining is None or int(api.remaining) < ISTEK_YAZ + KOTA_SINIRI:\n", "    if False:\n")]),
    ("BITTI esitligi yok", [("                if not bs:\n", "                if True:\n")]),
    ("Drive yedek kapisi yok", [("    if not drive_kayit(a.kayit_uzak, ilan_dir, lid):\n", "    if False:\n")]),
    ("aciklama tum 4.99 alt dizileri", [('        yeni = FIYAT_NOKTA.sub("4.90", d0)\n', '        yeni = d0.replace("4.99", "4.90")\n')]),
    ("plan sha256 kapisi yok", [("    if p.get(\"plan_damga\") != damga or sha(p.get(\"girdiler\") or {})[:12] != damga.split(\"_\", 1)[1] \\\n",
                                 "    if p.get(\"plan_damga\") != damga or False \\\n")]),
    ("hata sonrasi DUR yok", [('            if d in ("FAIL", "HATA"):\n                dur = f"onceki ilan {lid} {d}"\n',
                               '            if d in ("FAIL", "HATA"):\n                pass\n')]),
    ("para birimi kapisi yok", [('    if (S.get("currency_code") or "").upper() != PARA:\n', "    if False:\n")]),
]


def mutasyon_kos():
    asil = KAYNAK_PY.read_text(encoding="utf-8")
    for kural, degis in MUTASYONLAR:
        m = asil
        for eski, yeni in degis:
            if m.count(eski) != 1:
                k(f"MUTASYON {kural}: kaynak metni {m.count(eski)} kez (1 olmali)", False, eski[:80])
                break
            m = m.replace(eski, yeni)
        else:
            try:
                fail = [ad for ad, ok in takim(modul(m), rapor=False) if not ok]
            except (Exception, SystemExit) as e:   # noqa: BLE001 mutasyon takimi patlatti = yakalandi
                fail = [f"istisna {str(e)[:80]}"]
            k(f"MUTASYON {kural}: takim FAIL veriyor ({len(fail)} test)", bool(fail), "mutasyon yakalanmadi")


def main():
    try:
        takim(modul())
        if "--mutasyonsuz" not in sys.argv:
            mutasyon_kos()
    finally:
        for d in _DIZIN:
            shutil.rmtree(d, ignore_errors=True)
    n, ok = len(SONUC), sum(SONUC)
    print(f"SONUC: {ok}/{n} PASS", flush=True)
    return 0 if ok == n and n else 1


if __name__ == "__main__":
    sys.exit(main())
