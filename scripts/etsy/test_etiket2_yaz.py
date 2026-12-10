#!/usr/bin/env python3
"""etiket2_yaz.py testleri (ag KAPALI; sahte Etsy requests katmaninda, gercek etsy_common kapilari calisir).
Bilinen PASS + bilinen FAIL ornekleri; mutasyon: izin listesi, geri okuma, FARK, kota, RU onayi, magaza dili, state."""
import copy
import hashlib
import json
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


POSTER = sorted(E.poster_idler())[0]          # gercek poster listesi (RU poster kapisi)
DIJ = "900000000001"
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
    for n, lid in enumerate([POSTER, DIJ]):
        ilanlar.append({"listing_id": lid, "grup": "poster" if lid == POSTER else "dijital", "cift": "Aries and Leo",
                        "en": blok("en", n), "ceviri": {d: blok(d, n) for d in Y.DILLER}})
    return {"is_adi": "test", "ilan_sayisi": 2, "ilanlar": ilanlar}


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
            L = dict(self.L[r.group(1)], state=self.state)
            return Yanit(200, L, self.kalan)
        r = re.fullmatch(r"/shops/\d+/listings/(\d+)", yol)
        if r and m == "PATCH":
            L = self.L[r.group(1)]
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
    p = pathlib.Path(d, "PLAN.json")
    p.write_text(json.dumps(plan, ensure_ascii=False), encoding="utf-8")
    sha = hashlib.sha256(p.read_bytes()).hexdigest()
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
    finally:
        os.environ.clear(); os.environ.update(eski_env)
    return kod, pathlib.Path(d, "out")


YAZ = {"ETIKET2_ONAY": "ETIKET2_YAZ"}
TUM8 = ",".join(x for x in Y.DILLER if x != "ru")

# 1. plan sha kapisi
plan = plan_kur()
kod, _ = kos(plan, SahteEtsy(plan), ["--oku"], {"_SHA": "0" * 64})
ok(isinstance(kod, str) and "plan sha256" in kod, "plan sha farkli -> DUR")

# 2. oku: hepsi eski -> exit 0, ESKI 2, magaza dilleri raporda
s = SahteEtsy(plan)
kod, out = kos(plan, s, ["--oku"])
oz = json.loads((out / "OZET.json").read_text(encoding="utf-8"))
ok(kod == 0 and oz["durum"]["ESKI"] == 2 and oz["magaza_dilleri"][0] == "en-US", "oku: eski -> ESKI, magaza dilleri")
ok(not s.yazimlar, "oku: hic yazma istegi yok")

# 3. oku: canli EN baska metin -> FARK, exit 1
s = SahteEtsy(plan); s.L[DIJ]["title"] = "Panelde degismis"
kod, out = kos(plan, s, ["--oku"])
ok(kod == 1 and json.loads((out / "OZET.json").read_text(encoding="utf-8"))["durum"]["FARK"] == 1, "oku: canli FARK -> exit 1")

# 4. yaz onaysiz -> DUR, istek yok
s = SahteEtsy(plan)
kod, _ = kos(plan, s, ["--yaz", "--alan", "tam", "--ids", DIJ])
ok(isinstance(kod, str) and "onayi yok" in kod and s.kalan == 4000, "yaz: ETIKET2_ONAY yok -> DUR, istek yok")

# 5. pilot tam (RU haric 8 dil): EN PATCH {title, description, tags} + 8 PUT; geri okuma PASS
s = SahteEtsy(plan)
kod, out = kos(plan, s, ["--yaz", "--alan", "tam", "--ids", f"{POSTER},{DIJ}", "--diller", TUM8], YAZ)
oz = json.loads((out / "OZET.json").read_text(encoding="utf-8"))
patch = [w for w in s.yazimlar if w[0] == "PATCH"]
put = [w for w in s.yazimlar if w[0] == "PUT"]
ok(kod == 0 and oz["pass_"] == 18 and oz["fail"] == 0, "yaz tam: 2 ilan x (EN + 8 dil) PASS")
ok(len(patch) == 2 and all(set(w[2]) == {"title", "description", "tags"} for w in patch), "yaz tam: EN PATCH yalniz 3 alan")
ok(len(put) == 16 and not any(w[1].endswith("/ru") for w in put), "yaz tam: RU yazilmadi (onay yok, dil listesinde yok)")
ok(s.L[DIJ]["tags"] == plan["ilanlar"][1]["en"]["yeni"]["tags"] and s.T[(DIJ, "ru")] == plan["ilanlar"][1]["ceviri"]["ru"]["eski"],
   "yaz tam: canli EN yeni, RU eski kaldi")
yd = json.loads((out / "YEDEK.json").read_text(encoding="utf-8"))
ok(yd[DIJ]["en"]["title"] == plan["ilanlar"][1]["en"]["eski"]["title"] and yd[DIJ]["de"]["title"].startswith("Eski"),
   "yedek: yazimdan once eski metin")

# 6. ikinci kosu: hepsi yeni -> ZATEN_YENI, yazim yok
kod, out = kos(plan, s, ["--yaz", "--alan", "tam", "--ids", DIJ, "--diller", TUM8], YAZ)
s.yazimlar.clear()
kod, out = kos(plan, s, ["--yaz", "--alan", "tam", "--ids", DIJ, "--diller", TUM8], YAZ)
ok(kod == 0 and not s.yazimlar and json.loads((out / "OZET.json").read_text(encoding="utf-8"))["zaten"] == 9,
   "tekrar kosu: ZATEN_YENI, yazim yok")

# 7. RU: dil listesinde ama onay sha yok -> DUR; dogru sha -> RU poster dahil yazilir (RU poster kapisi izinli)
s = SahteEtsy(plan)
kod, _ = kos(plan, s, ["--yaz", "--alan", "tam", "--ids", POSTER, "--diller", "ru"], YAZ)
ok(isinstance(kod, str) and "ETIKET2_RU_ONAY" in kod and s.kalan == 4000, "RU onaysiz -> DUR, istek yok")
kod, _ = kos(plan, s, ["--yaz", "--alan", "tam", "--ids", POSTER, "--diller", "ru"], dict(YAZ, ETIKET2_RU_ONAY="ab" * 32))
ok(isinstance(kod, str) and "ETIKET2_RU_ONAY" in kod, "RU yanlis sha -> DUR")
kod, _ = kos(plan, s, ["--yaz", "--alan", "tam", "--ids", POSTER, "--diller", "ru"], dict(YAZ, ETIKET2_RU_ONAY=Y.ru_onay_sha(plan)))
ok(kod == 0 and s.T[(POSTER, "ru")]["title"] == plan["ilanlar"][0]["ceviri"]["ru"]["yeni"]["title"], "RU onayli sha -> poster RU yazildi")

# 8. canli FARK -> DUR, yazim yok
s = SahteEtsy(plan); s.L[POSTER]["tags"] = ["panel"]
kod, _ = kos(plan, s, ["--yaz", "--alan", "etiket", "--ids", POSTER], YAZ)
ok(isinstance(kod, str) and "canli EN" in kod and not s.yazimlar, "yaz: canli EN FARK -> DUR, yazim yok")
s = SahteEtsy(plan); s.T[(DIJ, "fr")]["title"] = "panel"
kod, _ = kos(plan, s, ["--yaz", "--alan", "tam", "--ids", DIJ, "--diller", TUM8], YAZ)
ok(isinstance(kod, str) and "fr canli ceviri" in kod and not any(w[1].endswith("/fr") for w in s.yazimlar), "yaz: FR FARK -> DUR, FR yazilmadi")

# 9. geri okuma farki -> DUR (EN etiket eksik doner)
s = SahteEtsy(plan); s.bozuk.add(POSTER)
kod, out = kos(plan, s, ["--yaz", "--alan", "etiket", "--ids", f"{POSTER},{DIJ}"], YAZ)
ok(isinstance(kod, str) and "geri okuma" in kod and not any(DIJ in w[1] for w in s.yazimlar), "EN geri okuma farki -> DUR, sonraki ilan yok")
s = SahteEtsy(plan); s.bozuk.add((DIJ, "de"))
kod, _ = kos(plan, s, ["--yaz", "--alan", "tam", "--ids", DIJ, "--diller", TUM8], YAZ)
ok(isinstance(kod, str) and "de geri okuma" in kod, "DE geri okuma farki -> DUR")

# 10. yazilmayan alan degisti (fiyat) -> DUR
s = SahteEtsy(plan); s.sabit_boz = True
kod, _ = kos(plan, s, ["--yaz", "--alan", "etiket", "--ids", POSTER], YAZ)
ok(isinstance(kod, str) and "geri okuma" in kod, "yazim sonrasi fiyat degisti -> DUR")

# 11. state taslak -> DUR, yazim yok
s = SahteEtsy(plan); s.state = "draft"
kod, _ = kos(plan, s, ["--yaz", "--alan", "etiket", "--ids", POSTER], YAZ)
ok(isinstance(kod, str) and "state draft" in kod and not s.yazimlar, "state draft -> DUR")

# 12. kota < 50 -> DUR (ilan baslamadi)
s = SahteEtsy(plan, kalan=60)
kod, _ = kos(plan, s, ["--yaz", "--alan", "tam", "--ids", DIJ, "--diller", TUM8], YAZ)
ok(isinstance(kod, str) and "kota" in kod and not s.yazimlar, "kota yetersiz (tam 8 dil) -> DUR, yazim yok")
s = SahteEtsy(plan, kalan=45)
kod, _ = kos(plan, s, ["--yaz", "--alan", "etiket", "--ids", DIJ], YAZ)
ok(isinstance(kod, str) and "kota" in kod and not s.yazimlar, "kota < 50 -> DUR")

# 13. magaza dili plan disi -> DUR
s = SahteEtsy(plan, diller=["en-US", "de", "pt"])
kod, _ = kos(plan, s, ["--yaz", "--alan", "tam", "--ids", DIJ, "--diller", TUM8], YAZ)
ok(isinstance(kod, str) and "magaza dilleri" in kod and not s.yazimlar, "magaza dili plan disi (pt) -> DUR")

# 14. izin listesi: izinsiz yazma istegi gonderilmez (mutasyon: Kilitli gevserse FAIL)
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

# 15. parti: pilot gerekli; pilot ilanlar partiye girmez
ok(Y.hedef_ids(plan, parti=1, pilot=[POSTER]) == [DIJ], "parti 1 pilotu disarida birakir")
s = SahteEtsy(plan)
kod, _ = kos(plan, s, ["--yaz", "--alan", "etiket", "--parti", "1"], YAZ)
ok(isinstance(kod, str) and "--pilot" in kod and not s.yazimlar, "parti pilotsuz -> DUR")

# 16. plan kurali: 21 karakter etiket ya da 141 karakter baslik -> DUR
p2 = copy.deepcopy(plan); p2["ilanlar"][0]["ceviri"]["de"]["yeni"]["tags"].append("a" * 21)
kod, _ = kos(p2, SahteEtsy(p2), ["--oku"])
ok(isinstance(kod, str) and "etiket kurali" in kod, "plan: 21 karakter etiket -> DUR")
p2 = copy.deepcopy(plan); p2["ilanlar"][1]["en"]["yeni"]["title"] = "x" * 141
kod, _ = kos(p2, SahteEtsy(p2), ["--oku"])
ok(isinstance(kod, str) and "140" in kod, "plan: 141 karakter baslik -> DUR")

# 17. norm: HTML varlikli canli metin esit sayilir; CRLF esit
ok(Y.norm("Valentine&#39;s Day\r\nx") == "Valentine's Day\nx", "norm: HTML varligi + CRLF")

print(f"\n{'TUM TESTLER PASS' if not HATA else 'FAIL: ' + '; '.join(HATA)}")
sys.exit(1 if HATA else 0)
