#!/usr/bin/env python3
"""etiket2_yaz.py testleri (ag KAPALI; sahte Etsy requests katmaninda, gercek etsy_common kapilari calisir).
Bilinen PASS + bilinen FAIL ornekleri; mutasyon: izin listesi, geri okuma, FARK, kota, RU onayi (sabit), magaza dili, state, pilot sinir
ve kaydi, kismi yazim yok (once tum diller), yalniz P1 kapisi, etiket modu tek alan, yazilmayan alanlar, yedek sirasi, son state."""
import copy
import hashlib
import json
import json as _json
import os
import pathlib
import socket
import sys
import tempfile
from urllib.parse import parse_qs


def _ag_yok(*a, **k):
    raise RuntimeError("TEST AGI KAPALI")


socket.socket.connect = _ag_yok
socket.create_connection = _ag_yok

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import etsy_common as E  # noqa: E402
import etiket2_yaz as Y  # noqa: E402

E.log = lambda *a, **k: None
Y.BEKLE_SN = 0
HATA = []


def ok(kosul, ad):
    print(("PASS " if kosul else "FAIL ") + ad)
    if not kosul:
        HATA.append(ad)


POSTER, POSTER2 = sorted(E.poster_idler())[:2]   # gercek poster listesi (RU poster kapisi)
DIJ = "4633961699"                                # data/pod/dijital78_ids.csv (plan pilot kapisi ilan_grubu ile bakar)
SHOP = "39729443"
NOT = E.ARTWORK_NOTE


def aciklama(dil, p1):
    return f"{p1}\n\nGovde satiri {dil}.\n\n{NOT[dil]}"


def blok(dil, n):
    return {"eski": {"title": f"Eski {dil} {n}", "description": aciklama(dil, f"Eski P1 {dil}"), "tags": [f"eski {dil}", "ortak"]},
            "yeni": {"title": f"Yeni {dil} {n}", "description": aciklama(dil, f"Yeni P1 {dil}"),
                     "tags": [f"yeni {dil}", "ortak", "aries gift"]}}


def plan_kur():
    ilanlar = []
    for n, lid in enumerate([POSTER, DIJ, POSTER2]):
        ilanlar.append({"listing_id": lid, "grup": "dijital" if lid == DIJ else "poster", "cift": "Aries and Leo",
                        "en": blok("en", n), "ceviri": {d: blok(d, n) for d in Y.DILLER}})
    return {"is_adi": "test", "ilan_sayisi": 3, "pilot": [POSTER, DIJ], "ilanlar": ilanlar}


class Yanit:
    def __init__(self, kod, j=None, kalan=4000):
        self.status_code, self._j = kod, j
        self.headers = {"x-remaining-today": str(kalan)}
        self.text = json.dumps(j)[:300] if j is not None else ""

    def json(self):
        return self._j


class SahteEtsy:
    """Canli Etsy davranisi: PATCH form 'tags' virgullu -> liste; GET ceviri yoksa 404; her yanitta x-remaining-today."""
    def __init__(self, plan, hal="eski", kalan=4000, diller=None):
        self.kalan, self.yazimlar, self.bozuk, self.sabit_boz, self.state = kalan, [], set(), False, "active"
        self.baslik_boz, self.yedek_yol, self.yedek_once, self.draft_get, self.get_say = False, None, [], None, None
        self.diller = diller or ["en-US", "de", "fr", "es", "it", "nl", "sv", "pl", "ja", "ru"]
        self.L, self.T = {}, {}
        for il in plan["ilanlar"]:
            lid = il["listing_id"]
            self.L[lid] = dict(il["en"][hal], listing_id=int(lid), state="active", price={"amount": 3800}, quantity=999,
                               taxonomy_id=1, shop_section_id=5, materials=["matte art paper"], who_made="i_did")
            for d, b in il["ceviri"].items():
                self.T[(lid, d)] = dict(b[hal])

    def __call__(self, method, url, params=None, data=None, json=None, headers=None, timeout=None):
        yol = url.split("/v3/application", 1)[1]
        self.kalan -= 1
        m = method.upper()
        if m != "GET":
            self.yazimlar.append((m, yol, dict(data or {})))
        if yol == f"/shops/{SHOP}" and m == "GET":
            return Yanit(200, {"shop_id": int(SHOP), "languages": self.diller}, self.kalan)
        import re
        r = re.fullmatch(r"/listings/(\d+)", yol)
        if r and m == "GET":
            if self.get_say is not None:
                self.get_say += 1
            st = "draft" if self.draft_get and self.get_say is not None and self.get_say >= self.draft_get else self.state
            L = dict(self.L[r.group(1)], state=st)
            return Yanit(200, L, self.kalan)
        r = re.fullmatch(r"/shops/\d+/listings/(\d+)", yol)
        if r and m == "PATCH":
            yy = self.yedek_yol and pathlib.Path(self.yedek_yol, "YEDEK.json")
            self.yedek_once.append(bool(yy and yy.exists() and r.group(1) in _json.loads(yy.read_text(encoding="utf-8"))))
            L = self.L[r.group(1)]
            if self.get_say is None:
                self.get_say = 0                    # PATCH sonrasi GET sayaci (1 geri okuma, 2 son state okumasi)
            if self.baslik_boz:
                L["title"] = L["title"] + " (Etsy)"
            for k, v in (data or {}).items():
                L[k] = [x for x in v.split(",") if x] if k == "tags" else v
            if r.group(1) in self.bozuk:
                L["tags"] = L["tags"][:-1]
            if self.sabit_boz:
                L["price"] = {"amount": 1}
            return Yanit(200, L, self.kalan)
        r = re.fullmatch(r"/shops/\d+/listings/(\d+)/translations/([a-z]{2})", yol)
        if r and m == "GET":
            t = self.T.get((r.group(1), r.group(2)))
            return Yanit(200, dict(t), self.kalan) if t else Yanit(404, {"error": "yok"}, self.kalan)
        if r and m == "PUT":
            t = {k: ([x for x in v.split(",") if x] if k == "tags" else v) for k, v in (data or {}).items()}
            if (r.group(1), r.group(2)) in self.bozuk:
                t["title"] = t["title"] + "x"
            self.T[(r.group(1), r.group(2))] = t
            return Yanit(200, dict(t), self.kalan)
        return Yanit(500, {"error": f"beklenmeyen {m} {yol}"}, self.kalan)


class Depo:
    access_token, api_key_header = "t", "k:s"

    def needs_refresh(self, m=300):
        return False

    def refresh(self):
        raise AssertionError("yenileme yok")


def kos(plan, sahte, argv, env=None):
    """Gercek main() yerine ayni yol: plan dosyasi + sha + Kilitli istemci. -> (cikis, out klasoru)"""
    d = tempfile.mkdtemp()
    sahte.yedek_yol = pathlib.Path(d, "out")
    p = pathlib.Path(d, "PLAN.json")
    p.write_text(json.dumps(plan, ensure_ascii=False), encoding="utf-8")
    sha = hashlib.sha256(p.read_bytes()).hexdigest()
    argv = [x.replace("{SHA}", sha) for x in argv]
    E.requests.request = sahte
    Y.E.TokenStore = lambda *a, **k: Depo()
    eski_env = dict(os.environ)
    os.environ.update({"ETSY_API_KEY": "k", "ETSY_SHARED_SECRET": "s", "ETSY_SHOP_ID": SHOP, "TOKEN_FILE": "x"})
    os.environ.pop("ETIKET2_ONAY", None); os.environ.pop("ETIKET2_RU_ONAY", None)
    os.environ.update(env or {})
    E.RU_POSTER_IZIN.clear()
    try:
        Y.main(["--plan", str(p), "--plan-sha", (env or {}).get("_SHA", sha), "--out", str(pathlib.Path(d, "out"))] + argv)
        kod = 0
    except SystemExit as e:
        kod = e.code if isinstance(e.code, int) else str(e.code)
        E.BEYAN_HATA.clear()
    finally:
        os.environ.clear(); os.environ.update(eski_env)
    return kod, pathlib.Path(d, "out")


YAZ = {"ETIKET2_ONAY": "ETIKET2_YAZ"}
PARTI_ONAY = {"ETIKET2_ONAY": "ETIKET2_PARTI"}
plan = plan_kur()
Y.RU_ONAY_SABIT = Y.ru_onay_sha(plan)            # test plani "onayli" kabul edilir (gercek sabit ayrica 7c'de)
TAM = dict(YAZ, ETIKET2_RU_ONAY=Y.RU_ONAY_SABIT)
PTAM = dict(PARTI_ONAY, ETIKET2_RU_ONAY=Y.RU_ONAY_SABIT)
PIL = ["--yaz", "--alan", "tam", "--pilot-yaz"]


def oz(out):
    return json.loads((out / "OZET.json").read_text(encoding="utf-8"))


def dur(kod, *parca):
    return isinstance(kod, str) and all(x in kod for x in parca)


# 1. plan sha kapisi
kod, _ = kos(plan, SahteEtsy(plan), ["--oku"], {"_SHA": "0" * 64})
ok(dur(kod, "plan sha256"), "plan sha farkli -> DUR")

# 2. oku: hepsi eski -> exit 0, ESKI 3, magaza dilleri raporda
s = SahteEtsy(plan)
kod, out = kos(plan, s, ["--oku"])
ok(kod == 0 and oz(out)["durum"]["ESKI"] == 3 and oz(out)["magaza_dilleri"][0] == "en-US", "oku: eski -> ESKI, magaza dilleri")
ok(not s.yazimlar, "oku: hic yazma istegi yok")

# 3. oku: canli EN baska metin -> FARK, exit 1
s = SahteEtsy(plan); s.L[DIJ]["title"] = "Panelde degismis"
kod, out = kos(plan, s, ["--oku"])
ok(kod == 1 and oz(out)["durum"]["FARK"] == 1, "oku: canli FARK -> exit 1")

# 4. yaz onaysiz -> DUR, istek yok
s = SahteEtsy(plan)
kod, _ = kos(plan, s, PIL)
ok(dur(kod, "onayi yok") and s.kalan == 4000, "yaz: ETIKET2_ONAY yok -> DUR, istek yok")

# 5. pilot tam: EN PATCH {title, description, tags} + 9 dil PUT (RU dahil, tek gecis); geri okuma PASS; pilot kaydi
s = SahteEtsy(plan)
kod, out = kos(plan, s, PIL, TAM)
patch = [w for w in s.yazimlar if w[0] == "PATCH"]
put = [w for w in s.yazimlar if w[0] == "PUT"]
ok(kod == 0 and oz(out)["pass_"] == 20 and oz(out)["fail"] == 0, "pilot tam: 2 ilan x (EN + 9 dil) PASS")
ok(len(patch) == 2 and all(set(w[2]) == {"title", "description", "tags"} for w in patch), "pilot tam: EN PATCH yalniz 3 alan")
ok(len(put) == 18 and sum(w[1].endswith("/ru") for w in put) == 2, "pilot tam: RU dahil 9 dil yazildi")
ok(not any(POSTER2 in w[1] for w in s.yazimlar), "pilot: yalniz plan pilotu (pilot disi ilan yazilmadi)")
ok(s.T[(POSTER, "ru")]["title"] == plan["ilanlar"][0]["ceviri"]["ru"]["yeni"]["title"], "pilot tam: poster RU yazildi (RU poster kapisi izinli)")
yd = json.loads((out / "YEDEK.json").read_text(encoding="utf-8"))
ok(yd[DIJ]["en"]["title"] == plan["ilanlar"][1]["en"]["eski"]["title"] and yd[DIJ]["de"]["title"].startswith("Eski"),
   "yedek: yazimdan once eski metin")
ok(all(s.yedek_once) and len(s.yedek_once) == 2, "yedek: her EN PATCH'ten once diskte (M23)")
kayit = json.loads((out / "PILOT_KAYIT.json").read_text(encoding="utf-8"))
ok(kayit["alan"] == "tam" and kayit["ilanlar"] == [POSTER, DIJ] and kayit["fail"] == 0, "pilot kaydi yazildi")
PILOT_TAM = out / "PILOT_KAYIT.json"
s_pilot_sonra = s

# 6. ikinci kosu: hepsi yeni -> ZATEN_YENI, yazim yok
s.yazimlar.clear()
kod, out = kos(plan, s, PIL, TAM)
ok(kod == 0 and not s.yazimlar and oz(out)["zaten"] == 20, "tekrar kosu: ZATEN_YENI, yazim yok")

# 7. RU onayi (ORTA-2 / ORTA-3): tam RU onaysiz -> DUR, istek yok; girdi plandan hesaplanan sha olsa da sabit degilse DUR
s = SahteEtsy(plan)
kod, _ = kos(plan, s, PIL, YAZ)
ok(dur(kod, "RU_ONAY_SABIT") and s.kalan == 4000, "tam RU onaysiz -> DUR, istek yok")
kod, _ = kos(plan, s, PIL, dict(YAZ, ETIKET2_RU_ONAY="ab" * 32))
ok(dur(kod, "RU_ONAY_SABIT") and s.kalan == 4000, "tam RU yanlis sha -> DUR")
p2 = copy.deepcopy(plan); p2["ilanlar"][0]["ceviri"]["ru"]["yeni"]["title"] = "Onaysiz RU baslik"
kod, _ = kos(p2, SahteEtsy(p2), PIL, dict(YAZ, ETIKET2_RU_ONAY=Y.ru_onay_sha(p2)))
ok(dur(kod, "RU_ONAY_SABIT"), "RU metni degisti: girdi = hesaplanan sha olsa da sabit degil -> DUR (G4)")
kod, _ = kos(p2, SahteEtsy(p2), PIL, dict(YAZ, ETIKET2_RU_ONAY=Y.RU_ONAY_SABIT))
ok(dur(kod, "RU_ONAY_SABIT"), "RU metni degisti: girdi = onayli sabit olsa da plan RU sha'si farkli -> DUR (plan denetimi)")
src = pathlib.Path(Y.__file__).read_text(encoding="utf-8")
import re as _re
ok(len(_re.findall(r'^RU_ONAY_SABIT = "[0-9a-f]{64}"$', src, _re.M)) == 1, "7c: kodda tek RU_ONAY_SABIT (64 hex)")
yml = pathlib.Path(Y.__file__).resolve().parents[2].joinpath(".github/workflows/etiket2-yaz.yml").read_text(encoding="utf-8")
ok(_re.search(r'^RU_ONAY_SABIT = "([0-9a-f]{64})"$', src, _re.M).group(1) in yml, "7d: workflow RU sabiti kodla ayni")
s = SahteEtsy(plan)
kod, out = kos(plan, s, ["--yaz", "--alan", "etiket", "--pilot-yaz"], YAZ)
ok(kod == 0 and not any(w[0] == "PUT" for w in s.yazimlar), "etiket RU onaysiz izinli, ceviri yazilmaz")
# M21: etiket modu yalniz {tags}; aciklama ve baslik canlida eski kalir
ok(all(set(w[2]) == {"tags"} for w in s.yazimlar) and len(s.yazimlar) == 2 and
   s.L[DIJ]["description"] == plan["ilanlar"][1]["en"]["eski"]["description"] and
   s.L[DIJ]["title"] == plan["ilanlar"][1]["en"]["eski"]["title"], "etiket modu: tek PATCH {tags}, aciklama/baslik eski (M21)")
PILOT_ETIKET = out / "PILOT_KAYIT.json"

# 8. canli FARK -> DUR, yazim yok; ORTA-5: bir dilde FARK -> ilana HIC yazim yok (EN dahil)
s = SahteEtsy(plan); s.L[POSTER]["tags"] = ["panel"]
kod, _ = kos(plan, s, ["--yaz", "--alan", "etiket", "--pilot-yaz"], YAZ)
ok(dur(kod, "canli EN") and not s.yazimlar, "yaz: canli EN FARK -> DUR, yazim yok")
s = SahteEtsy(plan); s.T[(POSTER, "fr")]["title"] = "panel"
kod, _ = kos(plan, s, PIL, TAM)
ok(dur(kod, "fr canli ceviri") and not s.yazimlar, "yaz: FR FARK -> DUR, EN dahil hic yazim yok (ORTA-5)")
s = SahteEtsy(plan); s.T[(POSTER, "ja")]["title"] = "panel"
kod, _ = kos(plan, s, PIL, TAM)
ok(dur(kod, "ja canli ceviri") and not s.yazimlar, "yaz: son dillerden JA FARK -> DUR, hic yazim yok (ORTA-5)")
# ORTA-5: AI beyan kapisi (RU aciklamada beyan yok) yazimdan ONCE -> hic yazim yok
p2 = copy.deepcopy(plan); p2["ilanlar"][0]["ceviri"]["ru"]["yeni"]["description"] = "Yeni P1 ru\n\nGovde satiri ru."
p2["ilanlar"][0]["ceviri"]["ru"]["eski"]["description"] = "Eski P1 ru\n\nGovde satiri ru."
Y.RU_ONAY_SABIT, eski_sabit = Y.ru_onay_sha(p2), Y.RU_ONAY_SABIT
s = SahteEtsy(p2)
kod, _ = kos(p2, s, PIL, dict(YAZ, ETIKET2_RU_ONAY=Y.RU_ONAY_SABIT))
Y.RU_ONAY_SABIT = eski_sabit
ok(isinstance(kod, str) and "beyan" in kod.lower() and not s.yazimlar, "RU aciklamada AI beyani yok -> DUR, EN dahil hic yazim yok (ORTA-5)")

# 9. geri okuma farki -> DUR
s = SahteEtsy(plan); s.bozuk.add(POSTER)
kod, out = kos(plan, s, ["--yaz", "--alan", "etiket", "--pilot-yaz"], YAZ)
ok(dur(kod, "geri okuma") and not any(DIJ in w[1] for w in s.yazimlar), "EN geri okuma farki -> DUR, sonraki ilan yok")
ok(not (out / "PILOT_KAYIT.json").exists(), "basarisiz pilot -> pilot kaydi yok")
s = SahteEtsy(plan); s.bozuk.add((POSTER, "de"))
kod, _ = kos(plan, s, PIL, TAM)
ok(dur(kod, "de geri okuma"), "DE geri okuma farki -> DUR")

# 10. yazilmayan alan degisti -> DUR (fiyat: SABIT; baslik: etiket modunda yazilmayan EN alani, M22)
s = SahteEtsy(plan); s.sabit_boz = True
kod, _ = kos(plan, s, ["--yaz", "--alan", "etiket", "--pilot-yaz"], YAZ)
ok(dur(kod, "geri okuma"), "yazim sonrasi fiyat degisti -> DUR")
s = SahteEtsy(plan); s.baslik_boz = True
kod, _ = kos(plan, s, ["--yaz", "--alan", "etiket", "--pilot-yaz"], YAZ)
ok(dur(kod, "geri okuma") and len(s.yazimlar) == 1, "etiket modunda baslik degisti (yazilmayan EN alani) -> DUR (M22)")

# 11. state taslak -> DUR, yazim yok; yazim sonrasi state degisirse DUR (M24)
s = SahteEtsy(plan); s.state = "draft"
kod, _ = kos(plan, s, ["--yaz", "--alan", "etiket", "--pilot-yaz"], YAZ)
ok(dur(kod, "state draft") and not s.yazimlar, "state draft -> DUR")
s = SahteEtsy(plan); s.draft_get = 2          # PATCH sonrasi GET 1 geri okuma (active), 2 son state okumasi (draft)
kod, _ = kos(plan, s, ["--yaz", "--alan", "etiket", "--pilot-yaz"], YAZ)
ok(dur(kod, "yazim sonrasi state draft") and len(s.yazimlar) == 1, "yazim sonrasi state draft -> DUR, sonraki ilan yok (M24)")

# 12. kota
s = SahteEtsy(plan, kalan=60)
kod, _ = kos(plan, s, PIL, TAM)
ok(dur(kod, "kota") and not s.yazimlar, "kota yetersiz (tam 9 dil) -> DUR, yazim yok")
s = SahteEtsy(plan, kalan=45)
kod, _ = kos(plan, s, ["--yaz", "--alan", "etiket", "--pilot-yaz"], YAZ)
ok(dur(kod, "kota") and not s.yazimlar, "kota < 50 -> DUR")

# 13. magaza dili plan disi -> DUR
s = SahteEtsy(plan, diller=["en-US", "de", "pt"])
kod, _ = kos(plan, s, PIL, TAM)
ok(dur(kod, "magaza dilleri") and not s.yazimlar, "magaza dili plan disi (pt) -> DUR")

# 14. izin listesi
api = Y.Kilitli(Depo()); E.requests.request = SahteEtsy(plan)
for ad, fn in [("izin yokken PATCH", lambda: api.patch(f"/shops/{SHOP}/listings/{DIJ}", {"tags": "x"})),
               ("baska ilan PATCH", lambda: (setattr(api, "izin", (POSTER, ("tags",), ())), api.patch(f"/shops/{SHOP}/listings/{DIJ}", {"tags": "x"}))),
               ("fazla alan PATCH", lambda: (setattr(api, "izin", (DIJ, ("tags",), ())), api.patch(f"/shops/{SHOP}/listings/{DIJ}", {"tags": "x", "price": 1}))),
               ("izinsiz dil PUT", lambda: (setattr(api, "izin", (DIJ, (), ("de",))), api.put(f"/shops/{SHOP}/listings/{DIJ}/translations/ru", {"title": "a", "description": "b", "tags": "c"}))),
               ("DELETE", lambda: api.delete(f"/shops/{SHOP}/listings/{DIJ}")),
               ("dosya", lambda: api.post_file(f"/shops/{SHOP}/listings/{DIJ}/images"))]:
    try:
        fn(); r = False
    except SystemExit as e:
        r = "izin listesi disi" in str(e)
    ok(r, f"izin listesi: {ad} -> DUR")
api.izin = None

# 15. pilot ve parti (ORTA-4)
ok(Y.hedef_ids(plan, parti=1) == [POSTER2], "parti 1 plan pilotunu disarida birakir")
s = SahteEtsy(plan)
kod, _ = kos(plan, s, ["--yaz", "--alan", "etiket", "--ids", ",".join([POSTER, DIJ, POSTER2])], YAZ)
ok(dur(kod, "--pilot-yaz") and not s.yazimlar, "yazimda --ids -> DUR (pilot siniri, G1)")
kod, _ = kos(plan, s, ["--yaz", "--alan", "etiket", "--pilot-yaz", "--parti", "1"], PARTI_ONAY)
ok(dur(kod, "--pilot-yaz") and not s.yazimlar, "--pilot-yaz + --parti -> DUR")
for ad, pl in [("3 ilan", [POSTER, DIJ, POSTER2]), ("iki poster", [POSTER, POSTER2]), ("grup yanlis", [DIJ, POSTER])]:
    p2 = copy.deepcopy(plan); p2["pilot"] = pl
    if ad == "grup yanlis":
        p2["ilanlar"][0]["grup"], p2["ilanlar"][1]["grup"] = "dijital", "poster"
    kod, _ = kos(p2, SahteEtsy(p2), ["--oku"])
    ok(dur(kod, "pilot listesi"), f"plan pilot {ad} -> DUR")
s = SahteEtsy(plan)
kod, _ = kos(plan, s, ["--yaz", "--alan", "etiket", "--parti", "1"], PARTI_ONAY)
ok(dur(kod, "pilot kaydi okunamadi") and not s.yazimlar, "parti pilot kaydisiz -> DUR")
kod, _ = kos(plan, s, ["--yaz", "--alan", "etiket", "--parti", "1", "--pilot-kayit", str(PILOT_TAM)], PARTI_ONAY)
ok(dur(kod, "pilot kaydi bu plan") and not s.yazimlar, "parti etiket + tam pilot kaydi (alan/sha farkli) -> DUR")
# dogru kayit: pilot tam kosusunun kaydi ayni plan sha ile (kos ayni plan dosyasi icerigi -> ayni sha)
s = copy.deepcopy(s_pilot_sonra); s.yazimlar.clear(); s.kalan = 4000
kod, out = kos(plan, s, ["--yaz", "--alan", "tam", "--parti", "1", "--pilot-kayit", str(PILOT_TAM)], PTAM)
ok(kod == 0 and {w[1].split("/")[4] for w in s.yazimlar} == {POSTER2} and oz(out)["pass_"] == 10, "parti tam: kayitli pilottan sonra yalniz pilot disi ilan")
s = SahteEtsy(plan)                         # pilot canlida eski (kayit var ama canli yeni degil)
kod, _ = kos(plan, s, ["--yaz", "--alan", "tam", "--parti", "1", "--pilot-kayit", str(PILOT_TAM)], PTAM)
ok(dur(kod, "pilot", "canli EN yeni degil") and not s.yazimlar, "parti: pilot canlida yeni degil -> DUR")
k2 = json.loads(PILOT_TAM.read_text(encoding="utf-8")); k2["satir"] = [r for r in k2["satir"] if r["dil"] != "ru"]
y2 = pathlib.Path(tempfile.mkdtemp(), "K.json"); y2.write_text(json.dumps(k2), encoding="utf-8")
s = copy.deepcopy(s_pilot_sonra); s.yazimlar.clear(); s.kalan = 4000
kod, _ = kos(plan, s, ["--yaz", "--alan", "tam", "--parti", "1", "--pilot-kayit", str(y2)], PTAM)
ok(dur(kod, "basarili geri okuma eksik") and not s.yazimlar, "parti: pilot kaydinda RU satiri eksik -> DUR")

# 15b. ayri parti onayi (PR127 2. tur DUSUK): pilot onayi partiyi acmaz, parti onayi pilotu acmaz
s = SahteEtsy(plan)
kod, _ = kos(plan, s, ["--yaz", "--alan", "etiket", "--parti", "1", "--pilot-kayit", str(PILOT_ETIKET)], YAZ)
ok(dur(kod, "ETIKET2_PARTI") and s.kalan == 4000, "parti ETIKET2_YAZ ile -> DUR, istek yok")
kod, _ = kos(plan, s, ["--yaz", "--alan", "etiket", "--pilot-yaz"], PARTI_ONAY)
ok(dur(kod, "ETIKET2_YAZ") and s.kalan == 4000, "pilot ETIKET2_PARTI ile -> DUR, istek yok")

# 16. plan kurali
p2 = copy.deepcopy(plan); p2["ilanlar"][0]["ceviri"]["de"]["yeni"]["tags"].append("a" * 21)
kod, _ = kos(p2, SahteEtsy(p2), ["--oku"])
ok(dur(kod, "etiket kurali"), "plan: 21 karakter etiket -> DUR")
p2 = copy.deepcopy(plan); p2["ilanlar"][1]["en"]["yeni"]["title"] = "x" * 141
kod, _ = kos(p2, SahteEtsy(p2), ["--oku"])
ok(dur(kod, "140"), "plan: 141 karakter baslik -> DUR")

# 17. yalniz P1 kapisi (ORTA-6)
p2 = copy.deepcopy(plan); p2["ilanlar"][1]["ceviri"]["fr"]["yeni"]["description"] += " Livraison offerte."
kod, _ = kos(p2, SahteEtsy(p2), ["--oku"])
ok(dur(kod, "govdesi P1 disinda"), "plan: FR govde degisti -> DUR (G2)")
p2 = copy.deepcopy(plan); p2["ilanlar"][0]["en"]["yeni"]["description"] += "\n\nYeni paragraf."
kod, _ = kos(p2, SahteEtsy(p2), ["--oku"])
ok(dur(kod, "govdesi P1 disinda"), "plan: EN paragraf eklendi -> DUR")
GOV = "\n\nGovde.\n\nNot"
ok(Y.yalniz_p1_kapisi("4570110641", "en", "Eski" + GOV, "Yeni" + GOV + ".") is None, "P1 kapisi: 4570110641 EN nokta istisnasi gecer")
for ad, args in [("baska ilan nokta", ("4570110642", "en", "Eski" + GOV, "Yeni" + GOV + ".")),
                 ("ayni ilan DE nokta", ("4570110641", "de", "Eski" + GOV, "Yeni" + GOV + ".")),
                 ("istisna ilaninda baska ek", ("4570110641", "en", "Eski" + GOV, "Yeni" + GOV + "!")),
                 ("P1 2. satir degisti", ("1", "ru", "Eski\nНа фото A" + GOV, "Yeni\nНа фото B" + GOV)),
                 ("P1 2. satir silindi", ("1", "ru", "Eski\nНа фото A" + GOV, "Yeni" + GOV)),
                 ("P1 degismedi", ("1", "de", "Ayni" + GOV, "Ayni" + GOV))]:
    try:
        Y.yalniz_p1_kapisi(*args); r = False
    except SystemExit:
        r = True
    ok(r, f"P1 kapisi: {ad} -> DUR")
ok(Y.yalniz_p1_kapisi("1", "ru", "Eski\nНа фото A" + GOV, "Yeni\nНа фото A" + GOV) is None, "P1 kapisi: 1. satir degisir, 2. satir ayni -> gecer")

# 18. norm
ok(Y.norm("Valentine&#39;s Day\r\nx") == "Valentine's Day\nx", "norm: HTML varligi + CRLF")

print(f"\n{'TUM TESTLER PASS' if not HATA else 'FAIL: ' + '; '.join(HATA)}")
sys.exit(1 if HATA else 0)
