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
Inceleme 1. tur ekleri: PUT renk value_id yeniler (baglar tasinir -> PASS; duser -> ada gore tek POST, PASS; POST tutmaz -> FAIL), PUT 500 bir kez
(yeniden deneme PASS), PUT baslik / RU degistirir, PATCH baslik degistirir (FAIL), aciklamada HTML varligi (PASS), aciklamada 4.99 + AI beyani
yok (kuru HATA), urun sayisi URUN_N degil, hedef disi 4.99 teklif (rapor), secim alt kapilari, canli bag / RU / kisisellestirme plandan farkli,
BITTI sonrasi RU / kisisellestirme / bag farki, pilot raporu (mod / tek ilan / PASS / listede), --tek / --secenek, planda HATA -> ATLANDI (kosu
surer), sure ve ilan basi kota (KALAN), pod78 77 satir, kesinti (yazimda FAIL + YARIM; kuruda kalan KALAN), requests baglanti hatasi (RAPOR yazilir).
Sahte Etsy: sku_on_property / price_on_property uc ozellik, price_on_property 0 / 1 / 3 disi 400, bir teklif kapali (is_enabled false).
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
E.time.sleep = lambda *_a, **_k: None   # ortak istemcinin 5xx bekleme uykusu (test suresi; davranis ayni)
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
        self.ayar = dict(put_hata=False, put_yan_etki=False, vimg_dus=False, patch_hata=False, pers_dus=False, vid_yenile=None,
                         post_bag_yok=False, put_baslik=False, put_ru=False, patch_baslik=False, put_500_bir=False, put_kesinti=None,
                         get_kopuk=None)

    def yeni_id(self):
        self.pid += 1
        return self.pid

    def uygula(self, body):
        """PUT govdesi -> Etsy'nin dondurecegi envanter (yeni kimlikler). price_on_property 0, 1 ya da 3 ozellik (REFERANS_ILAN_CL.md:49)."""
        if len(body.get("price_on_property") or []) not in (0, 1, 3):
            raise ValueError("price_on_property zero, one, or all 3")
        urunler, yeni_vid = [], {}   # gonderilmeyen deger kimligi: ad basina tek yeni kimlik (pod_boy_15.py:125 emsali; olculmedi)
        for p in body["products"]:
            urunler.append({"product_id": self.yeni_id(), "sku": p.get("sku") or "", "is_deleted": False,
                            "offerings": [{"offering_id": self.yeni_id(), "quantity": o["quantity"], "is_enabled": o["is_enabled"],
                                           "is_deleted": False, "readiness_state_id": o.get("readiness_state_id"),
                                           "price": {"amount": round(float(o["price"]) * 100), "divisor": 100, "currency_code": "USD"}}
                                          for o in p["offerings"]],
                            "property_values": [{"property_id": pv["property_id"], "property_name": pv.get("property_name"),
                                                 "scale_id": pv.get("scale_id"), "scale_name": None,
                                                 "value_ids": pv.get("value_ids") or [yeni_vid.setdefault((pv["property_id"], pv["values"][0]),
                                                                                                      self.yeni_id())],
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
        urunler[3]["offerings"][0]["is_enabled"] = False   # Personalized Print / Deep Black / 11x14 kapali (gorunurluk korunmali)
        self.inv[lid] = self.uygula({"products": urunler, "price_on_property": list(pop), "sku_on_property": [514, 200, 513],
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
        if self.ayar["get_kopuk"] and method == "GET" and self.ayar["get_kopuk"] in yol:
            import requests as _rq
            raise _rq.exceptions.ConnectionError("sahte baglanti koptu")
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
                    if self.ayar["put_500_bir"]:
                        self.ayar["put_500_bir"] = False
                        return y(500, {"error": "sahte gecici"})
                    if self.ayar["put_kesinti"]:
                        raise self.ayar["put_kesinti"]("sinyal 15")
                    try:
                        self.inv[lid] = self.uygula(json)
                    except ValueError as e:
                        return y(400, {"error": str(e)})
                    if self.ayar["vid_yenile"]:   # Etsy PUT'ta renk value_id'lerini yenileyebilir (pod_inventory_update.py:262)
                        for p in self.inv[lid]["products"]:
                            for pv in p["property_values"]:
                                if pv["property_id"] == 200:
                                    pv["value_ids"] = [pv["value_ids"][0] + 1]
                        if self.ayar["vid_yenile"] == "tasi":
                            for b in self.vimg[lid]:
                                b["value_id"] += 1
                        else:
                            self.vimg[lid] = []
                    if self.ayar["put_baslik"]:
                        self.ilan[lid]["title"] += " x"
                    if self.ayar["put_ru"]:
                        self.ru[lid]["title"] += " x"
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
        if parca[:2] == ["shops", SHOP] and len(parca) == 5 and parca[2] == "listings" and parca[4] == "variation-images":
            if method == "GET":
                return y(200, {"results": copy.deepcopy(self.vimg.get(parca[3], []))})
            if method == "POST":   # belge: "overwrites all existing variation images"
                if not self.ayar["post_bag_yok"]:
                    ad = {(pv["property_id"], pv["value_ids"][0]): pv["values"][0] for p in self.inv[parca[3]]["products"]
                          for pv in p["property_values"]}
                    self.vimg[parca[3]] = [dict(x, value=ad.get((x["property_id"], x["value_id"]))) for x in json["variation_images"]]
                return y(200, {"results": copy.deepcopy(self.vimg[parca[3]])})
        if parca[:3] == ["shops", SHOP, "listings"] and len(parca) == 4 and method == "PATCH":
            if self.ayar["patch_hata"]:
                return y(400, {"error": "sahte ret"})
            self.ilan[parca[3]].update(dict(data or {}))
            if self.ayar["patch_baslik"]:
                self.ilan[parca[3]]["title"] += " x"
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
    m.URUN_N = len(FORMATLAR) * len(RENKLER) * len(BOYLAR)   # sentetik ilan 12 urun (canli 210)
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
            kk("yazim: planda HATA olan ilan -> ATLANDI (okunmaz), PUT yok, cikis 1", rc == 1 and not yz and R
               and R["ilanlar"][0]["durum"] == "ATLANDI", (rc, yz, R and R["ilanlar"]))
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
                     ("kisisellestirme sorulari dustu", "pers_dus")):   # renk bagi dusmesi: onarim senaryolari (bolum 11)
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


    # 11. inceleme 1. tur ek senaryolari
    def tek_kos(ayar_et=None, ilan_ayar=None, n=1, kosu=300, sonra=None):
        Dq = Duzenek(M, n=n, **(ilan_ayar or {}))
        rc, okq, Rk, _ = Dq.kuru(kosu=kosu)
        for k_, v_ in (ayar_et or {}).items():
            Dq.et.ayar[k_] = v_
        if sonra:
            sonra(Dq)
        rc, oq, R, yz = Dq.yaz(okq, kosu + 1, ["--tek", Dq.il[0]])
        return Dq, rc, oq, R, yz, Rk
    Dq, rc, oq, R, yz, _ = tek_kos(dict(vid_yenile="tasi"))
    kk("PUT renk value_id yeniledi, baglar tasindi -> PASS, bag POST'u yok", rc == 0 and [m_ for m_, _ in yz] == ["PUT"], (rc, R and R["ilanlar"], yz))
    Dq, rc, oq, R, yz, _ = tek_kos(dict(vid_yenile="dus"))
    lid = Dq.il[0]
    kk("PUT renk value_id yeniledi, baglar dustu -> ada gore tek POST, PASS, baglar yeni id'lerde",
       rc == 0 and [m_ for m_, _ in yz] == ["PUT", "POST"] and sorted((b["value"], b["image_id"]) for b in Dq.et.vimg[lid])
       == [("Deep Black", 8000001), ("Midnight Blue", 8000000)] and all(b["value_id"] in (56285446058, 107492567560) for b in Dq.et.vimg[lid])
       and "geri yazildi" in " ".join(R["ilanlar"][0]["neden"]), (rc, R and R["ilanlar"], yz, Dq.et.vimg[lid]))
    Dq, rc, oq, R, yz, _ = tek_kos(dict(vid_yenile="dus", post_bag_yok=True))
    kk("baglar dustu, geri yazim tutmadi -> FAIL, YARIM", rc == 1 and R["ilanlar"][0]["durum"] == "FAIL" and (oq / "YARIM" / f"{Dq.il[0]}.json").is_file(),
       (rc, R and R["ilanlar"]))
    Dq, rc, oq, R, yz, _ = tek_kos(dict(put_500_bir=True))
    kk("PUT once 500 (ortak istemci yeniden dener) -> PASS, 2 PUT", rc == 0 and [m_ for m_, _ in yz] == ["PUT", "PUT"], (rc, yz))
    for ad, ayar in (("PUT basligi degistirdi", "put_baslik"), ("PUT RU ceviriyi degistirdi", "put_ru")):
        Dq, rc, oq, R, yz, _ = tek_kos({ayar: True})
        kk(f"{ad} -> FAIL", rc == 1 and R["ilanlar"][0]["durum"] == "FAIL", (rc, R and R["ilanlar"]))
    Dq, rc, oq, R, yz, _ = tek_kos(dict(patch_baslik=True), dict(aciklama=f"US$4.99.\n{BEYAN}."))
    kk("PATCH basligi da degistirdi -> FAIL (PATCH sonrasi dogrulama)", rc == 1 and R["ilanlar"][0]["durum"] == "FAIL"
       and [m_ for m_, _ in yz] == ["PUT", "PATCH"], (rc, R and R["ilanlar"], yz))
    ac = f"It&#39;s ours. Only US$4.99.\n\n{BEYAN}."
    Dq, rc, oq, R, yz, _ = tek_kos(None, dict(aciklama=ac))
    kk("aciklamada HTML varligi + 4.99 -> PASS (karsilastirma varlik cozulmus)", rc == 0 and Dq.et.ilan[Dq.il[0]]["description"]
       == "It's ours. Only US$4.90.\n\n" + BEYAN + ".", (rc, R and R["ilanlar"], Dq.et.ilan[Dq.il[0]]["description"][:60]))
    Dx = Duzenek(M, n=1, aciklama="Only US$4.99 for the digital file.")
    rc, _, R, yz = Dx.kuru(kosu=320)
    kk("aciklamada 4.99 var, AI beyani yok -> kuru HATA (PUT'tan sonra PATCH reddi olmasin)", rc == 1 and R["ilanlar"][0]["durum"] == "HATA"
       and "AI beyani" in " ".join(R["ilanlar"][0]["neden"]), (rc, R and R["ilanlar"]))
    Dx = Duzenek(M, n=1, formatlar=FORMATLAR[:2])
    rc, _, R, yz = Dx.kuru(kosu=321)
    kk("urun sayisi URUN_N degil (8) -> kuru HATA", rc == 1 and "urun sayisi" in " ".join(R["ilanlar"][0]["neden"]), (rc, R and R["ilanlar"]))
    Dx = Duzenek(M, n=1, formatlar=[("Personalized Print", 2490), ("Digital, No Names", 499), ("Personalized Digital", 499)])
    rc, _, R, yz = Dx.kuru(kosu=322)
    kk("hedef disinda 4.99 teklif -> raporda (diger_teklif_4_99), ilan HAZIR", rc == 0 and R["diger_teklif_4_99"] == [Dx.il[0]], (rc, R and R["sayim"]))
    hedef_i = 4   # urun dizini: Format 1 (Digital, No Names), ilk renk, ilk boy
    for ad, fn, bek in (
        ("hedef teklif sayisi 2", lambda P: P[hedef_i]["offerings"].append(copy.deepcopy(P[hedef_i]["offerings"][0])), "teklif sayisi"),
        ("hedef teklif para birimi EUR", lambda P: P[hedef_i]["offerings"][0]["price"].update(currency_code="EUR"), "fiyat bicimi"),
        ("hedef Format value_ids tek degil", lambda P: P[hedef_i]["property_values"][0].update(value_ids=[2999]), "value_ids"),
        ("Format property_id tek degil", lambda P: P[0]["property_values"][0].update(property_id=999), "property_id tek degil"),
        ("bir urunde iki Format degeri", lambda P: P[hedef_i]["property_values"].append(copy.deepcopy(P[hedef_i]["property_values"][0])),
         "tek Format"),
    ):
        Dx = Duzenek(M, n=1)
        fn(Dx.et.inv[Dx.il[0]]["products"])
        rc, _, R, yz = Dx.kuru(kosu=330)
        kk(f"kuru {ad} -> HATA", rc == 1 and R and R["ilanlar"][0]["durum"] == "HATA" and bek in " ".join(R["ilanlar"][0]["neden"]),
           (rc, R and R["ilanlar"]))
    for ad, fn in (("renk bagi", lambda Dq: Dq.et.vimg[Dq.il[0]].__setitem__(0, dict(Dq.et.vimg[Dq.il[0]][0], image_id=1))),
                   ("RU ceviri", lambda Dq: Dq.et.ru[Dq.il[0]].update(title="baska")),
                   ("kisisellestirme sorusu", lambda Dq: Dq.et.pers[Dq.il[0]]["personalization_questions"][0].update(instructions="baska"))):
        Dq, rc, oq, R, yz, _ = tek_kos(sonra=fn)
        kk(f"canli {ad} plandan farkli -> HATA, PUT yok", rc == 1 and R["ilanlar"][0]["durum"] == "HATA" and not yz, (rc, R and R["ilanlar"], yz))
    for ad, fn in (("RU", lambda Dq: Dq.et.ru[Dq.il[0]].update(title="baska")),
                   ("kisisellestirme", lambda Dq: Dq.et.pers[Dq.il[0]]["personalization_questions"][0].update(instructions="baska")),
                   ("bag", lambda Dq: Dq.et.vimg[Dq.il[0]].__setitem__(0, dict(Dq.et.vimg[Dq.il[0]][0], image_id=1)))):
        Dq, rc, oq, R, yz, _ = tek_kos(kosu=340)
        Dq.durum_aktar(oq)
        fn(Dq)
        rc, _, R, yz = Dq.kuru(kosu=342)
        kk(f"BITTI var, canli {ad} farkli -> HATA", rc == 1 and R["ilanlar"][0]["durum"] == "HATA", (rc, R and R["ilanlar"]))
    Dp = Duzenek(M, n=3)
    rc, okp, Rk, _ = Dp.kuru(kosu=350)
    rc, op, Rp, _ = Dp.yaz(okp, 351, ["--tek", Dp.il[0]])
    Dp.durum_aktar(op)
    pr0 = json.loads((op / "RAPOR.json").read_text())
    for ad, deg in (("mod kuru", dict(mod="kuru")), ("iki ilanli", dict(ilanlar=pr0["ilanlar"] * 2)),
                    ("durum FAIL", dict(ilanlar=[dict(pr0["ilanlar"][0], durum="FAIL")])),
                    ("pilot ilani listede degil", dict(ilanlar=[dict(pr0["ilanlar"][0], ilan="9399999999")]))):
        (Dp.d / "pr.json").write_text(json.dumps(dict(pr0, **deg)))
        rc, _, R, yz = Dp.yaz(okp, 352, ["--pilot-rapor", str(Dp.d / "pr.json"), "--pilot-onay", "351"])
        kk(f"pilot raporu {ad} -> DUR, yazim yok", isinstance(rc, SystemExit) and "pilot" in str(rc) and not yz, (rc, yz))
    rc, _, R, yz = Dp.yaz(okp, 353, ["--tek", "9300000077"])
    kk("--tek ilan listesinde degil -> DUR", isinstance(rc, SystemExit) and "--tek" in str(rc) and not yz, (rc, yz))
    rc, _, R, yz = Dp.yaz(okp, 354, ["--tek", Dp.il[1], "--secenek", "Personalized Digital"])
    kk("--secenek kuru plandan farkli -> DUR", isinstance(rc, SystemExit) and "plan girdileri" in str(rc) and not yz, (rc, yz))
    Dp.et.ilan_kur(Dp.il[1], state="draft")
    rc, okp2, Rk2, _ = Dp.kuru(kosu=355)
    rc, op2, Rp2, _ = Dp.yaz(okp2, 356, ["--tek", Dp.il[2]])
    Dp.durum_aktar(op2)
    rc, _, R, yz = Dp.yaz(okp2, 357, ["--pilot-rapor", str(op2 / "RAPOR.json"), "--pilot-onay", "356"])
    kk("toplu: planda HATA -> ATLANDI, kosu surer (ZATEN, ATLANDI, ZATEN), cikis 1", rc == 1
       and [x["durum"] for x in R["ilanlar"]] == ["ZATEN", "ATLANDI", "ZATEN"] and not yz, (rc, R and [x["durum"] for x in R["ilanlar"]], yz))
    Dx = Duzenek(M, n=2)
    rc, _, R, yz = Dx.kos(["--kuru", "--ilanlar", ",".join(Dx.il), "--azami-dk", "0.5"], 360)
    kk("sure: azami dk asildi -> KALAN, ilan okunmadi", rc == 1 and [x["durum"] for x in R["ilanlar"]] == ["KALAN", "KALAN"]
       and len(Dx.et.istek) == 1, (rc, R and R["ilanlar"], len(Dx.et.istek)))
    Dx = Duzenek(M, n=2)
    Dx.et.kalan = M.ISTEK_KURU + M.KOTA_SINIRI
    rc, _, R, yz = Dx.kuru(kosu=361)
    kk("kota: ilan basinda kalan < tahmin + 10 -> KALAN, ilan okunmadi", rc == 1 and R["ilanlar"][0]["durum"] == "KALAN" and len(Dx.et.istek) == 1,
       (rc, R and R["ilanlar"], len(Dx.et.istek)))
    Dx = Duzenek(M, n=1)
    (Dx.d / "ids.csv").write_text("listing_id\n" + "\n".join(IDS[:77]) + "\n")
    rc, _, R, yz = Dx.kuru(kosu=362)
    kk("pod78 listesi 77 satir -> DUR", isinstance(rc, SystemExit) and "78" in str(rc), rc)
    Dq, rc, oq, R, yz, _ = tek_kos(dict(put_kesinti=M.Kesinti), n=1, kosu=370)
    kk("kesinti PUT sirasinda -> FAIL, YARIM, RAPOR yazildi", rc == 1 and R and R["ilanlar"][0]["durum"] == "FAIL"
       and (oq / "YARIM" / f"{Dq.il[0]}.json").is_file(), (rc, R and R["ilanlar"]))
    Dx = Duzenek(M, n=2)
    asil_oku = M.oku
    sayac = {"n": 0}

    def kesik_oku(api, shop, lid_):
        sayac["n"] += 1
        if sayac["n"] == 1:
            raise M.Kesinti("sinyal 15")
        return asil_oku(api, shop, lid_)
    M.oku = kesik_oku
    try:
        rc, _, R, yz = Dx.kuru(kosu=371)
    finally:
        M.oku = asil_oku
    kk("kuru kesinti -> ilk ilan HATA, kalan KALAN, RAPOR yazildi", rc == 1 and R and [x["durum"] for x in R["ilanlar"]] == ["HATA", "KALAN"],
       (rc, R and R["ilanlar"]))
    Dx = Duzenek(M, n=2)
    Dx.et.ayar["get_kopuk"] = f"/listings/{Dx.il[0]}/inventory"
    rc, _, R, yz = Dx.kuru(kosu=372)
    kk("kuru baglanti hatasi (requests ConnectionError) -> ilan HATA, digeri HAZIR, RAPOR yazildi", rc == 1 and R
       and [x["durum"] for x in R["ilanlar"]] == ["HATA", "HAZIR"], (rc, R and R["ilanlar"]))

    # inceleme 2. tur ekleri
    Dq, rc, oq, R, yz, _ = tek_kos(dict(vid_yenile="dus", put_yan_etki=True), kosu=380)
    kk("PUT baglari dusurdu VE envanter farkli -> FAIL, bag POST'u yok", rc == 1 and R["ilanlar"][0]["durum"] == "FAIL"
       and [m_ for m_, _ in yz] == ["PUT"], (rc, R and R["ilanlar"], yz))

    def cift_ad(Dq):
        Dq.et.ayar["vid_yenile"] = "dus"
        asil_u = Dq.et.uygula

        def u2(body):
            inv = asil_u(body)
            inv["products"][1]["property_values"][1]["value_ids"] = [777]   # ayni ad (Midnight Blue) ikinci value_id
            return inv
        Dq.et.uygula = u2
    Dq, rc, oq, R, yz, _ = tek_kos(sonra=cift_ad, kosu=382)
    kk("onarim: yeni envanterde ayni ad iki value_id -> FAIL, POST yok", rc == 1 and R["ilanlar"][0]["durum"] == "FAIL"
       and "iki value_id" in " ".join(R["ilanlar"][0]["neden"]) and "POST" not in [m_ for m_, _ in yz], (rc, R and R["ilanlar"], yz))
    # drive_kayit: sir taramasi (gercek sir_koru) ve Kesinti yutulmaz
    Dx = Duzenek(M, n=1)
    Dx.et.ilan[Dx.il[0]]["title"] = "Poster sahte-erisim-0000000000"
    rc, okx, _, _ = Dx.kuru(kosu=384)
    b = Dx.d / "bin"
    b.mkdir()
    (b / "rclone").write_text("#!/bin/sh\nexit 0\n")
    (b / "rclone").chmod(0o755)
    yol0 = os.environ["PATH"]
    os.environ["PATH"] = f"{b}:{yol0}"
    try:
        rc, _, R, yz = Dx.yaz(okx, 385, ["--tek", Dx.il[0], "--kayit-uzak", "gdrive:OFIS/FIYAT_490/385"])
    finally:
        os.environ["PATH"] = yol0
    kk("Drive kaydi: ilan kaydinda token degeri -> sir_koru FAIL, Drive'a yazilmaz, PUT yok", rc == 1 and R["ilanlar"][0]["durum"] == "HATA"
       and not yz, (rc, R and R["ilanlar"], yz))
    Dx = Duzenek(M, n=2)
    rc, okx, _, _ = Dx.kuru(kosu=386)
    rc, opx, _, _ = Dx.yaz(okx, 387, ["--tek", Dx.il[0]])
    Dx.durum_aktar(opx)
    asil_sp = M.subprocess

    class _SP:
        @staticmethod
        def run(*a, **k):
            raise M.Kesinti("sinyal 15")
    M.subprocess = _SP
    try:
        rc, _, R, yz = Dx.yaz(okx, 388, ["--pilot-rapor", str(opx / "RAPOR.json"), "--pilot-onay", "387", "--kayit-uzak", "gdrive:X"])
    finally:
        M.subprocess = asil_sp
    kk("kesinti Drive kaydi sirasinda -> yutulmaz (neden sinyal), PUT yok, RAPOR yazildi", rc == 1 and R
       and R["ilanlar"][1]["durum"] == "HATA" and "sinyal" in " ".join(R["ilanlar"][1]["neden"]) and not yz, (rc, R and R["ilanlar"], yz))
    # korumali bolum: sinyal bolum icinde ertelenir, bitince Kesinti
    olay = []

    def bolum():
        try:
            M._sinyal(15, None)
            olay.append("bolum surdu")
        finally:
            import signal as _sg
            _sg.signal(_sg.SIGINT, _sg.default_int_handler); _sg.signal(_sg.SIGTERM, _sg.SIG_DFL)
    try:
        M.korumali(bolum)()
        olay.append("kesinti yok")
    except M.Kesinti:
        olay.append("kesinti sonra")
    kk("korumali bolum: sinyal bolum bitince Kesinti", olay == ["bolum surdu", "kesinti sonra"], olay)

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
    ("pilot raporu mod kapisi yok", [('if R.get("mod") != "yazim" or R.get("plan_damga")', 'if R.get("plan_damga")')]),
    ("pilot raporu tek ilan kapisi yok", [(" or len(il) != 1 or il[0]", " or il[0]")]),
    ("pilot raporu PASS kapisi yok", [(' or il[0].get("durum") != "PASS":', ":")]),
    ("pilot ilani listede kapisi yok", [('    if il[0].get("ilan") not in L:\n', "    if False:\n")]),
    ("plan karsilastirmasi daraltildi", [('("inv_sha", "ozet_sha", "baglar", "ru_sha", "ru_ozet_sha", "pers_sha", "hedef", "format_pid", "aciklama_yeni_sha")',
                                          '("inv_sha", "ozet_sha")')]),
    ("BITTI karsilastirmasi daraltildi", [(' ("baglar", "baglar"),\n                           ("ru_ozet_sha", "ru_ozet_sha"), ("pers_sha", "pers_sha"))', ")")]),
    ("PATCH sonrasi dogrulama yok", [("        c1, f = geri_oku(api, shop, lid, inv_bek, k0, ozet1)\n", "        c1, f = c1, []\n")]),
    ("dogrulamada ozet yok", [('    if ilan_ozet(c1["listing"]) != ozet_bek:\n', "    if False:\n")]),
    ("dogrulamada RU yok", [('    if i1["ru_ozet_sha"] != k0["ru_ozet_sha"]:\n', "    if False:\n")]),
    ("sure kapisi yok", [("            if (time.time() - t0) / 60 + dk > a.azami_dk:\n", "            if False:\n")]),
    ("ilan basi kota kapisi yok", [("            if api.remaining is None or int(api.remaining) < gerek:\n", "            if False:\n")]),
    ("teklif sayisi kapisi yok", [("        if len(offs) != 1:\n", "        if False:\n")]),
    ("fiyat bicimi kapisi yok", [('        if not isinstance(pr, dict) or pr.get("divisor") != BOLEN or (pr.get("currency_code") or "") != PARA:\n',
                                  "        if not isinstance(pr, dict):\n")]),
    ("value_ids tek kapisi yok", [("    if hedef and len(vids) != 1:\n", "    if False:\n")]),
    ("property_id tek kapisi yok", [("    if len(pids) != 1:\n", "    if False:\n")]),
    ("tek Format degeri kapisi yok", [('        if len(fv) != 1 or len(fv[0].get("values") or []) != 1:\n',
                                       '        if len(fv[0].get("values") or []) != 1:\n')]),
    ("gorunurluk hep acik", [('"is_enabled": bool(o.get("is_enabled"))}', '"is_enabled": True}')]),
    ("--tek liste kapisi yok", [("            if a.tek not in L:\n", "            if False:\n")]),
    ("78 sayisi kapisi yok", [("    if len(ids) != IDS_N or len(set(ids)) != IDS_N:\n", "    if False:\n")]),
    ("plan secenek esitligi yok", [('        if g.get("secenek") != a.secenek or ', "        if ")]),
    ("urun sayisi kapisi yok", [("    if urun_n != URUN_N:\n", "    if False:\n")]),
    ("AI beyan on kontrolu yok", [('    if yeni is not None and not beyan_var(yeni, "en"):\n', "    if False:\n")]),
    ("aciklama varlik normallestirmesi yok", [('    return html.unescape(str(s or "")).replace("\\r\\n", "\\n")\n', '    return str(s or "")\n')]),
    ("bag onarimi yok", [('    if f and all(x.startswith("BAG:") for x in f):\n', "    if False:\n")]),
    ("baglar ham value_id ile", [('    if i1["baglar_ad"] != k0["baglar_ad"]:\n', '    if i1["baglar"] != k0["baglar"]:\n')]),
    ("kuru kesintide DUR yok", [("            if yazim or isinstance(e, Kesinti):\n", "            if yazim:\n")]),
    ("istisna yalniz SystemExit", [("        except (SystemExit, Exception, Kesinti) as e:", "        except (SystemExit, Kesinti) as e:")]),
    ("Kesinti yakalanmiyor", [("        except (SystemExit, Exception, Kesinti) as e:", "        except (SystemExit, Exception) as e:")]),
    ("Kesinti Exception (yutulur)", [("class Kesinti(BaseException):", "class Kesinti(Exception):")]),
    ("onarim any BAG", [('    if f and all(x.startswith("BAG:") for x in f):\n', '    if f and any(x.startswith("BAG:") for x in f):\n')]),
    ("onarim cift ad kapisi yok", [('        if any((x["property_id"], v) in cift for', '        if False and any((x["property_id"], v) in cift for')]),
    ("drive sir taramasi yok", [("        if t.returncode != 0:\n", "        if False:\n")]),
    ("korumali bolum yok", [("    if _KORUMA[\"n\"]:\n        _KORUMA[\"bekleyen\"] = no\n        return\n", "")]),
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
            except KeyboardInterrupt:
                raise
            except BaseException as e:   # noqa: BLE001 mutasyon takimi patlatti (Kesinti dahil) = yakalandi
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
