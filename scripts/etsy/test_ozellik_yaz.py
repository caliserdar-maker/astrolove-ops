#!/usr/bin/env python3
"""ozellik_yaz testi: ag KAPALI, gercek etsy_common istemcisi, sahte requests (Etsy davranisi: form listesinde son deger kalir)."""
import copy
import json
import os
import socket
import sys
import tempfile
from pathlib import Path


def _ag_yok(*a, **k):
    raise AssertionError("gercek ag acilmaya calisildi")


socket.socket.connect = _ag_yok
socket.create_connection = _ag_yok
sys.path.insert(0, str(Path(__file__).resolve().parent))
import ozellik_yaz as M  # noqa: E402

E = M.E
LID = "4644914976"
HATA = []
E.mask = lambda v: None
E.time.sleep = lambda n: None
os.environ.update(ETSY_API_KEY="k", ETSY_SHARED_SECRET="s", ETSY_SHOP_ID="1", TOKEN_FILE="yok")
# Onayli plan (Serdar 23 Ara karti), listeden bagimsiz elle yazildi
AD = {"400394338806": {2534: "Zodiac", 2532: "Stars & celestial"}, "406291158455": {3460: "Vertical"}, "148789511775": {2315: "Yes"},
      "570246213622": {5179: "2:3", 5171: "3:4", 5174: "4:5", 5183: "5:7 (ISO ratio)", 5172: "11:14"}, "200": {2: "Blue"},
      "52047899002": {1214: "Gold"}, "145330288592": {2354: "Bedroom", 2351: "Living room", 2352: "Office"}, "145330288558": {2342: "Unframed"}}
PLAN = {k: sorted(v) for k, v in AD.items()}
OCC = {"46803063641": [19]}


def kontrol(ad, kosul):
    print(("PASS " if kosul else "FAIL ") + ad)
    if not kosul:
        HATA.append(ad)


class Yanit:
    def __init__(self, j, kota, kod=200):
        self._j, self.status_code, self.text = copy.deepcopy(j), kod, "hata" if kod != 200 else ""
        self.headers = {"x-remaining-today": str(kota)}

    def json(self):
        return self._j


class Sahte:
    def __init__(self, state="active", kota=5000, props=None, yan=None, etkisiz=(), hata=None, geri_hata=False, ham=None, lid=int(LID),
                 baslik="Capricorn Zodiac Print, Test", bolum=62121262, kategori=2078):
        self.L = dict(listing_id=lid, state=state, tags=["a", "b"], title=baslik, shop_section_id=bolum, taxonomy_id=kategori,
                      description="Every symbol is an original hand-drawn AstroLoveArt design.", views=1)
        self.no = LID if lid == 1 else str(lid)
        self.P = {k: list(v) for k, v in (OCC if props is None else props).items()}
        self.ham = ham or {}           # {pid: geri okumada ezilen alanlar}
        self.kota, self.yan, self.etkisiz, self.hata, self.geri_hata, self.yazim, self.istek = kota, yan, etkisiz, hata or {}, geri_hata, [], 0

    def request(self, method, url, params=None, data=None, json=None, headers=None, timeout=None):
        self.istek += 1
        self.L["views"] += 1
        if method == "GET":
            if self.geri_hata and self.yazim:
                return Yanit({}, self.kota, 502)
            if url.endswith("/properties"):
                assert url.endswith(f"/shops/1/listings/{self.no}/properties"), url
                return Yanit(dict(results=[dict(property_id=int(k), property_name=k, value_ids=v, scale_id=None,
                               values=[AD.get(k, {}).get(x, "Birthday") for x in v]) | self.ham.get(k, {}) for k, v in self.P.items()]), self.kota)
            assert url.endswith(f"/listings/{self.no}"), url
            return Yanit(self.L, self.kota)
        assert method == "PUT" and f"/shops/1/listings/{self.no}/properties/" in url and json is None, (method, url)
        pid = url.rsplit("/", 1)[1]
        self.yazim.append((pid, data))
        h = self.hata.get(pid)
        if h == 400 or "(" in str(data["values"]):          # canli davranis: parantezli metin 400
            return Yanit({}, self.kota, 400)
        v = data["value_ids"]
        if pid not in self.etkisiz and h != "yok502":
            self.P[pid] = [int(v[-1])] if isinstance(v, list) else [int(x) for x in v.split(",")]
        if self.yan:
            self.L.update(self.yan)
        if h == "zaman":
            raise E.requests.ReadTimeout("zaman asimi")
        if h == "yok502":
            return Yanit({}, self.kota, 502)
        return Yanit(dict(property_id=int(pid)), self.kota)


class Token:
    access_token, api_key_header = "t", "k:s"

    def __init__(self, *a):
        pass

    def needs_refresh(self, *a):
        return False


def kos(s, *mod, out=None, confirm=M.ONAY, ilan=LID):
    out = out or tempfile.mkdtemp()
    E.requests.request, E.TokenStore, M.BEKLE_SN = s.request, Token, 0
    r = None
    for m in mod:
        try:
            r = M.main(["--mod", m, "--ilan", ilan, "--out", out, "--confirm", confirm])
        except SystemExit as e:
            return str(e.code), out
    return r, out


def sonuc(o):
    return json.loads(Path(o, "SONUC.json").read_text())


def dur(ad, s, *mod, **k):
    r, _ = kos(s, *(mod or ("oku", "yaz")), **k)
    kontrol(ad + ": DUR, yazim yok", str(r).startswith("DUR") and not s.yazim)


TAM = {**OCC, **PLAN}
BURC = {"4644713098": "Scorpio", "4644859481": "Aries", "4644874294": "Taurus", "4644914150": "Leo",
        "4644914354": "Virgo", "4644914558": "Libra", "4644914976": "Capricorn", "4644915186": "Aquarius",
        "4644915406": "Pisces", "4644922475": "Gemini", "4644922655": "Cancer", "4644923537": "Sagittarius"}   # elle, canli basliklardan
kontrol("onayli liste: 12 tek burc dijital, 8 ozellik, degerler onayli plan", {k: h["baslik"] for k, h in M.ILANLAR.items()} == {
    k: b + " Zodiac Print" for k, b in BURC.items()} and all(M.beklenen(h) == TAM and h["yeni"] == M.ILANLAR[LID]["yeni"] for h in M.ILANLAR.values()))
s = Sahte(); r, o = kos(s, "oku")
kontrol("oku: yazim yok, yedekte ilan + ozellik", r == 0 and not s.yazim and json.loads(Path(o, "YEDEK.json").read_text())["ozellikler"][0]["value_ids"] == [19])
s = Sahte(); r, o = kos(s, "oku", "yaz")
kontrol("yaz: PASS, 8 PUT, cok degerliler tam, Occasion ayni", r == 0 and sonuc(o)["sonuc"] == "PASS" and len(s.yazim) == 8
        and {k: sorted(v) for k, v in s.P.items()} == TAM and all(set(d) == {"value_ids", "values"} for _, d in s.yazim))
kontrol("her PUT: ad / kimlik eslesmesi onayli", all(dict(zip(map(int, d["value_ids"].split(",")), d["values"].split(","))) == {i: a.replace(" (ISO ratio)", "") for i, a in AD[p].items()} for p, d in s.yazim))
kontrol("parantezli oran en son", s.yazim[-1][0] == "570246213622")
r, o = kos(s, "oku", "yaz")
kontrol("ikinci kosu: ZATEN_YENI", r == 0 and len(s.yazim) == 8 and sonuc(o)["sonuc"] == "ZATEN_YENI")
s = Sahte(props={**OCC, "200": [2]}); r, o = kos(s, "oku", "yaz")
kontrol("yarim kalan: yalniz eksik 7 yazilir", r == 0 and len(s.yazim) == 7 and "200" not in dict(s.yazim))
for st in ("draft", "inactive", "expired", "sold_out"):
    dur(f"state {st}", Sahte(state=st))
dur("dolu ozellik farkli deger", Sahte(props={**OCC, "200": [1]}))
dur("listede olmayan dolu ozellik", Sahte(props={**OCC, "46803063659": [35]}))
dur("Occasion yok", Sahte(props={}))
dur("Occasion baska", Sahte(props={"46803063641": [12]}))
dur("baska bolum", Sahte(bolum=1))
dur("baska kategori", Sahte(kategori=1027))
dur("baska baslik", Sahte(baslik="Leo Zodiac Print"))
dur("baska listing_id yaniti", Sahte(lid=1))
dur("onay sozcugu yanlis", Sahte(), confirm="ozellik")
s = Sahte(); dur("onaysiz ilan", s, ilan="4633968740"); kontrol("onaysiz ilan: istek de yok", s.istek == 0)
N = M.kota_istek(M.ILANLAR[LID]) + 10
dur(f"kota {N - 1}", Sahte(kota=N - 1))
s = Sahte(kota=N); r, _ = kos(s, "oku", "yaz"); kontrol(f"kota {N}: yazar", r == 0)
s = Sahte(); r, o = kos(s, "oku"); s.L["title"] += " x"; dur("yedekten sonra baslik degismis", s, "yaz", out=o)
s = Sahte(); r, o = kos(s, "oku"); s.P["200"] = [2]; dur("yedekten sonra ozellik degismis", s, "yaz", out=o)
for ad, y in (("etiket", dict(tags=["a"])), ("state", dict(state="draft"))):
    s = Sahte(yan=y); r, o = kos(s, "oku", "yaz")
    kontrol(f"{ad} yan etkisi: FAIL", r == 1 and sonuc(o)["diger_alan_farki"] == list(y))
s = Sahte(etkisiz=("200",)); r, o = kos(s, "oku", "yaz")
kontrol("yazilmayan ozellik: FAIL", r == 1 and list(sonuc(o)["ozellik_farki"]) == ["200"])
s = Sahte(hata={"148789511775": 400}); r, o = kos(s, "oku", "yaz")
kontrol("PUT 400: kalanlar gonderilmez, FAIL, hata kayitli", r == 1 and len(s.yazim) == 3 and sonuc(o)["sonuc"] == "FAIL" and "400" in sonuc(o)["hata"])
kontrol("parantez gonderilmez, kimlik gider", dict(value_ids="5179,5171,5174,5183,5172", values="2:3,3:4,4:5,5:7,11:14") == M.gonderi(M.ILANLAR[LID]["yeni"]["570246213622"]))
s = Sahte(props={**OCC, **{k: v for k, v in PLAN.items() if k != "570246213622"}}); r, o = kos(s, "oku", "yaz")
kontrol("canli yarim durum (7 yazili): yalniz oran yazilir, PASS", r == 0 and [p for p, _ in s.yazim] == ["570246213622"])
_g, M.gonderi = M.gonderi, lambda y: {"value_ids": ",".join(map(str, y["value_ids"])), "values": ",".join(y["values"])}
s = Sahte(); r, o = kos(s, "oku", "yaz"); M.gonderi = _g
kontrol("mutasyon: parantez gonderilirse diger 7 yazili, FAIL", r == 1 and len(s.yazim) == 8 and list(sonuc(o)["ozellik_farki"]) == ["570246213622"])
dur("kimliksiz ama metinli kayit", Sahte(props={**OCC, "9": []}, ham={"9": dict(values=["x"])}))
for ad, h_ in (("ad", dict(values=["Red"])), ("olcek", dict(scale_id=5))):
    s = Sahte(ham={"200": h_}, props=OCC); r, o = kos(s, "oku", "yaz")
    kontrol(f"geri okumada {ad} farkli: FAIL", r == 1 and list(sonuc(o)["metin_farki"]) == ["200"])
s = Sahte(ham={"570246213622": dict(values=["2:3", "3:4", "4:5", "5:7", "11:14"])}); r1, _ = kos(s, "oku", "yaz"); n = len(s.yazim); r2, o = kos(s, "oku", "yaz")
kontrol("ad farki FAIL'i ikinci kosuda da FAIL, yeni yazim yok", r1 == 1 and r2 == 1 and sonuc(o)["sonuc"] == "FAIL" and len(s.yazim) == n == 8)
s = Sahte(ham={"400394338806": dict(values=["Zodiac", "Stars &amp; celestial"])}); r, o = kos(s, "oku", "yaz")
kontrol("geri okumada HTML kodlu ad: PASS", r == 0)
s = Sahte(hata={"570246213622": "zaman"}); r, o = kos(s, "oku", "yaz")
kontrol("son PUT islendi, yanit zaman asimi: geri okuma PASS, hata kayitli", r == 0 and bool(sonuc(o)["hata"]))
s = Sahte(hata={"570246213622": "yok502"}); r, o = kos(s, "oku", "yaz")
kontrol("son PUT islenmedi, 502: FAIL", r == 1 and sonuc(o)["sonuc"] == "FAIL")
s = Sahte(geri_hata=True); r, o = kos(s, "oku", "yaz")
kontrol("geri okunamadi: BELIRSIZ, cikis 1", r == 1 and sonuc(o)["sonuc"] == "BELIRSIZ")

for _l, _b in BURC.items():
    s = Sahte(lid=int(_l), baslik=_b + " Zodiac Print, Test"); r, o = kos(s, "oku", "yaz", ilan=_l)
    kontrol(f"{_l} {_b}: yazar, dogru ilan", r == 0 and len(s.yazim) == 8 and {k: sorted(v) for k, v in s.P.items()} == TAM)

# Mutasyon: degerler liste gonderilseydi (1 etiket hatasi) FAIL cikmali
_put = E.Etsy.put
E.Etsy.put = lambda self, p, d: _put(self, p, {k: v.split(",") for k, v in d.items()})
s = Sahte(); r, o = kos(s, "oku", "yaz")
kontrol("mutasyon: liste gonderilirse FAIL", r == 1 and set(sonuc(o)["ozellik_farki"]) == {"400394338806", "570246213622", "145330288592"})
E.Etsy.put = _put


def plan_dur(**d):
    h = copy.deepcopy(M.ILANLAR[LID]); h.update(d)
    try:
        M.plan_kapisi(h)
    except SystemExit:
        return True
    return False


kontrol("plan kapisi: onayli gecer, bozuk DUR", not plan_dur() and all(plan_dur(yeni=y) for y in (
    {}, {"46803063641": dict(ad="a", value_ids=[1], values=["x"])}, {"5": dict(ad="a", value_ids=[1, 2], values=["x"])},
    {"5": dict(ad="a", value_ids=[1], values=["x,y"])}, {"5": dict(ad="a", value_ids=[1, 1], values=["x", "y"])})))
print(f"SONUC: {'FAIL ' + str(len(HATA)) if HATA else 'PASS'}")
sys.exit(1 if HATA else 0)
