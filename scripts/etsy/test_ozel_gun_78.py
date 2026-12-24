#!/usr/bin/env python3
"""ozel_gun_78 testi: ag KAPALI, gercek etsy_common istemcisi, sahte requests (canli okuma 24 Ara 2026 bicimi)."""
import copy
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
import ozel_gun_78 as M  # noqa: E402

E, HATA = M.E, []
E.mask = lambda v: None
E.time.sleep = lambda n: None
E.log = lambda m: None
os.environ.update(ETSY_API_KEY="k", ETSY_SHARED_SECRET="s", ETSY_SHOP_ID="1", TOKEN_FILE="yok")
D, H, BB = M.PLAN["deneme"], str(M.OZELLIK), "4570226386"
HARIC_ASIL = copy.deepcopy(M.PLAN["haric"])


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
    """Etsy: ilanlar + ozellikler. bozuk(yazilan sayisi, self) her PUT'tan sonra cagrilir."""
    def __init__(self, kota=5000, holiday=(35, "Christmas"), ozel=None):
        self.L = {i: dict(listing_id=int(i), state="active", taxonomy_id=1027, title=f"{r['a']} and {r['b']} Print, Couple&#39;s Gift", tags=["a"], views=1,
                          shop_section_id=7) for i, r in M.ILANLAR.items()}
        self.P = {i: {"145330288592": ([2354], ["Bedroom"]), H: ([holiday[0]], [holiday[1]])} for i in self.L}
        self.kota, self.yazim, self.istek, self.put_kod, self.etkisiz, self.islenen_502, self.bozuk, self.okuma_hata = kota, [], 0, {}, set(), set(), None, set()
        for i, v in (ozel or {}).items():
            self.P[i][H] = v

    def request(self, method, url, params=None, data=None, json=None, headers=None, timeout=None):
        self.istek += 1
        self.kota -= 1
        for x in self.L.values():
            x["views"] += 1
        if url.endswith("/listings/batch"):
            assert method == "GET"
            return Yanit(dict(results=[self.L[i] for i in params["listing_ids"].split(",") if i in self.L]), self.kota)
        m = re.search(r"/shops/1/listings/(\d+)/properties(?:/(\d+))?$", url)
        assert m, url
        i = m.group(1)
        if method == "GET" and not m.group(2):
            if i in self.okuma_hata and i in self.yazim:
                return Yanit({}, self.kota, 502)
            return Yanit(dict(results=[dict(property_id=int(k), property_name=k, value_ids=v, values=[x.replace("'", "&#39;") for x in n], scale_id=None)
                                       for k, (v, n) in self.P[i].items()]), self.kota)
        assert method == "PUT" and m.group(2) == H and json is None and sorted(data) == ["value_ids", "values"], (method, url, data)
        self.yazim.append(i)
        if i in self.put_kod:
            return Yanit({}, self.kota, self.put_kod[i])
        if i not in self.etkisiz:
            self.P[i][H] = ([int(data["value_ids"])], [data["values"]])
        if self.bozuk:
            self.bozuk(self, i)
        return Yanit({}, self.kota, 502) if i in self.islenen_502 else Yanit(dict(property_id=int(H)), self.kota)


class Depo:
    api_key_header, access_token = "k:s", "t"

    def __init__(self, *a):
        pass

    def needs_refresh(self, margin=300):
        return False


E.TokenStore = Depo
E.kota_esigi = lambda *a, **k: (10, 10)


def kos(s, kapsam="kalan", mod="yaz", confirm=None, gun="2026-12-27", yedek=True, arada=None):
    """Is akisi gibi: oku (yedek), sonra yaz. -> (cikis, rapor ya da {})"""
    E.requests.request, M.bugun = s.request, lambda: gun
    with tempfile.TemporaryDirectory() as t:
        try:
            if yedek:
                M.main(["--mod", "oku", "--yon", "geri" if mod == "geri" else "yaz", "--kapsam", kapsam, "--out", t])
            if arada:
                arada(s)
            if mod == "oku":
                return 0, json.loads(Path(t, "PLAN.json").read_text())
            k = M.main(["--mod", mod, "--kapsam", kapsam, "--out", t, "--confirm", M.ONAY[mod] if confirm is None else confirm])
        except (SystemExit, FileNotFoundError) as x:
            k = f"{type(x).__name__} {x}"
        r = Path(t, "RAPOR.json")
        return k, json.loads(r.read_text()) if r.is_file() else {}


def sayim(r):
    n = [x["sonuc"] for x in r.values()]
    return {k: n.count(k) for k in set(n)}


SEV = ([44], ["Valentine's Day"])
KALAN = [i for i in M.ILANLAR if i not in M.PLAN["haric"]]
N = len(KALAN)

# ---- plan: Serdar'in onayladigi kapsam
kontrol("plan: 78 ilan, deneme yeni kurulumlu tek ilan, Boga-Basak ya haric ya planda", len(M.ILANLAR) == 78 and D not in M.PLAN["haric"] and set(M.PLAN["haric"]) <= {*M.ILANLAR})
kontrol("plan: 26 Aralik'tan once yazim yok; degerler Holiday 35 -> 44", M.PLAN["ilk_gun"] == "2026-12-26" and (M.OZELLIK, M.NOEL, M.SEVGILILER) == (46803063659, (35, "Christmas"), (44, "Valentine's Day")))

# ---- salt okuma
s = Sahte()
k, r = kos(s, mod="oku")
kontrol("oku: yazim yok, istek 1 + N", k == 0 and s.yazim == [] and s.istek == 1 + N and len(r) == N)

# ---- deneme
s = Sahte()
k, r = kos(s, "deneme")
kontrol("deneme: yalniz tek ilan yazilir, PASS, istek 2 + 5", k == 0 and s.yazim == [D] and sayim(r) == {"PASS": 1} and s.P[D][H] == SEV and s.istek == 7)
kontrol("deneme: diger ozellik ayni", s.P[D]["145330288592"] == ([2354], ["Bedroom"]))

# ---- kalan
s = Sahte()
k, r = kos(s)
kontrol("kalan: deneme yazilmadan DUR", "once deneme" in str(k) and not s.yazim)
s = Sahte(ozel={D: SEV})
k, r = kos(s)
kontrol("kalan: hepsi PASS, deneme atlanir, haric yazilmaz", k == 0 and sayim(r) == {"PASS": N - 1, "ZATEN_TAMAM": 1} and set(s.yazim) == set(KALAN) - {D} and len(s.yazim) == N - 1
        and all(s.P[i][H] == SEV for i in KALAN) and all(s.P[i][H][0] == [35] for i in M.PLAN["haric"]))
kontrol(f"kalan: istek sayisi 1 + N + 2 + 3(N-1) = {4 * N}", s.istek == 4 * N)
s.yazim.clear()
k, r = kos(s)
kontrol("kalan ikinci kosu: yazim yok", k == 0 and not s.yazim and sayim(r) == {"ZATEN_TAMAM": N})

# ---- geri
k, r = kos(s, mod="geri")
kontrol("geri: hepsi Christmas'a doner", k == 0 and all(s.P[i][H] == ([35], ["Christmas"]) for i in KALAN) and sayim(r) == {"PASS": N})

# ---- kapilar
for ad, a in {"tarih: 25 Aralik'ta DUR": dict(gun="2026-12-25"), "confirm yanlis DUR": dict(confirm="EVET"), "geri sozuyle yaz DUR": dict(confirm="OZEL_GUN_GERI"), "yedeksiz DUR": dict(yedek=False)}.items():
    s = Sahte(ozel={D: SEV})
    k, r = kos(s, **a)
    kontrol(ad, k not in (0, 1) and not s.yazim)
s = Sahte(ozel={D: SEV}, kota=4 * N)
k, r = kos(s)
kontrol("kota yetmezse hic baslamaz", "kalan kota" in str(k) and not s.yazim)

A, B_ = [i for i in KALAN if i != D][:2]
for ad, f in {"baska Holiday degeri": lambda s: s.P[A].update({H: ([36], ["Halloween"])}), "Holiday bos": lambda s: s.P[A].pop(H), "kategori": lambda s: s.L[A].update(taxonomy_id=2078),
              "baslik baska burc": lambda s: s.L[A].update(title="Leo Print"), "ilan yok": lambda s: s.L.pop(A)}.items():
    s = Sahte(ozel={D: SEV})
    f(s)
    k, r = kos(s)
    kontrol(f"{ad}: DUR, hic yazim yok", str(k).startswith("SystemExit DUR") and not s.yazim)
s = Sahte(ozel={D: SEV})
s.L[A]["state"] = "inactive"
k, r = kos(s)
kontrol("yayinda olmayan ilan atlanir, kalani yazilir", k == 0 and A not in s.yazim and r[A]["sonuc"] == "YAYINDA_DEGIL" and len(s.yazim) == N - 2)
s = Sahte(ozel={D: SEV})
k, r = kos(s, arada=lambda s: s.L[B_].update(tags=["b"]))
kontrol("yedekten sonra ilan degismis: DUR, hic yazim yok", "yedekten sonra" in str(k) and not s.yazim)
s = Sahte(ozel={D: SEV})
k, r = kos(s, arada=lambda s: s.P[A].update({"145330288592": ([2351], ["Living room"])}))
kontrol("yedekten sonra ozellik degismis: o ilanda durur, yazmaz", k == 1 and A not in s.yazim and r[A]["sonuc"] == "DURDU" and sayim(r).get("YAZILMADI", 0) > 0)

# ---- yazim hatalari
s = Sahte(ozel={D: SEV})
s.put_kod = {B_: 400}
k, r = kos(s)
kontrol("PUT 400: FAIL, kalanlar gonderilmez", k == 1 and s.yazim[-1] == B_ and r[B_]["sonuc"] == "FAIL" and r[A]["sonuc"] == "PASS" and sayim(r)["YAZILMADI"] == N - 3)
s = Sahte(ozel={D: SEV})
s.etkisiz = {A}
k, r = kos(s)
kontrol("PUT 200 ama deger degismemis: FAIL", k == 1 and r[A]["sonuc"] == "FAIL" and s.yazim == [A])
s = Sahte(ozel={D: SEV})
s.islenen_502 = {A}
k, r = kos(s)
kontrol("PUT 502 ama islenmis: geri okuma PASS, devam", k == 0 and r[A]["sonuc"] == "PASS" and len(set(s.yazim)) == N - 1)
s = Sahte(ozel={D: SEV})
s.okuma_hata = {A}
k, r = kos(s)
kontrol("geri okunamazsa BELIRSIZ, durur", k == 1 and r[A]["sonuc"] == "BELIRSIZ" and s.yazim == [A])
s = Sahte(ozel={D: SEV})
s.bozuk = lambda s, i: i == A and s.L[A].update(tags=[])
k, r = kos(s)
kontrol("yazim baska alani degistirirse FAIL ve ilan raporda", k == 1 and r[A].get("diger_alan_farki") == ["tags"])
s = Sahte(ozel={D: SEV})
s.bozuk = lambda s, i: i == A and s.P[A].pop("145330288592")
k, r = kos(s)
kontrol("yazim baska ozelligi silerse FAIL, durur", k == 1 and r[A]["sonuc"] == "FAIL" and s.yazim == [A])

# ---- haric listesi bosalinca yalniz o ilan yazilir
M.PLAN["haric"] = {}
s = Sahte(ozel={i: SEV for i in M.ILANLAR if i != BB})
k, r = kos(s)
kontrol("haric bosalinca yalniz Boga-Basak yazilir", k == 0 and s.yazim == [BB] and len(r) == 78)
M.PLAN["haric"] = HARIC_ASIL

# ---- is akisi: Etsy'ye yazan adim onaysiz calismaz
Y = (Path(__file__).resolve().parents[2] / ".github/workflows/ozel-gun-78.yml").read_text(encoding="utf-8")
W = "(inputs.mod == 'yaz' && inputs.confirm == 'OZEL_GUN_CANLI') || (inputs.mod == 'geri' && inputs.confirm == 'OZEL_GUN_GERI')"
kontrol("is akisi: kapi, isaret, kilit token'dan once", Y.count(W) >= 3 and "environment: serdar-yayin" in Y and "SERDAR_YAYIN_ONAY=" in Y and Y.index("kilit_bekle.py") < Y.index('ETSY_TOKEN.json" _work'))

print(f"SONUC: {'FAIL ' + str(HATA) if HATA else 'PASS'}")
sys.exit(1 if HATA else 0)
