#!/usr/bin/env python3
"""etiket13_yaz testi: ag KAPALI, gercek etsy_common istemcisi, sahte requests (Etsy davranisi: form listesinde son deger kalir)."""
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
import etiket13_yaz as M  # noqa: E402

E = M.E
LID = "4644926621"
HATA = []
E.mask = lambda v: None      # sahte anahtar "k" / "s" Actions logunda maske komutu olmasin
E.time.sleep = lambda n: None
ONAYLI = ["pisces gift", "pisces wall art", "pisces poster", "pisces zodiac", "pisces art print", "zodiac gift", "astrology gifts", "celestial wall art", "zodiac poster", "zodiac wall art", "zodiac print", "astrology print", "star sign gifts"]
os.environ.update(ETSY_API_KEY="k", ETSY_SHARED_SECRET="s", ETSY_SHOP_ID="1", TOKEN_FILE="yok")


def kontrol(ad, kosul):
    print(("PASS " if kosul else "FAIL ") + ad)
    if not kosul:
        HATA.append(ad)


class Yanit:
    def __init__(self, j, kota):
        self._j, self.status_code, self.text = copy.deepcopy(j), 200, ""
        self.headers = {"x-remaining-today": str(kota)}

    def json(self):
        return self._j


class Sahte:
    def __init__(self, state="active", tags=("zodiac birthday gift",), kota=5000, yan_etki=None, yazma_etkisiz=False, bolum=62121264,
                 patch_hata=None, geri_hata=False, lid=int(LID), baslik="Pisces Zodiac Poster, Test"):
        self.L = dict(listing_id=lid, state=state, tags=list(tags), title=baslik, shop_section_id=bolum,
                      description="Every symbol is an original hand-drawn AstroLoveArt design.", price=dict(amount=1, divisor=100), views=1)
        self.kota, self.yan, self.bos, self.yazim, self.istek = kota, yan_etki, yazma_etkisiz, [], 0
        self.patch_hata, self.geri_hata = patch_hata, geri_hata

    def request(self, method, url, params=None, data=None, json=None, headers=None, timeout=None):
        self.istek += 1
        self.L["views"] += 1
        if method == "GET":
            assert url.endswith(f"/listings/{self.L['listing_id']}") or self.L["listing_id"] == 1, url
            if self.geri_hata and self.yazim:
                return self.hata502()
        else:
            self.yazim.append((method, url, data))
            t = data["tags"]
            if not self.bos:
                self.L["tags"] = [t[-1]] if isinstance(t, list) else t.split(",")
            if self.yan:
                self.L.update(self.yan)
            if self.patch_hata == "zaman":
                raise E.requests.ReadTimeout("zaman asimi")
            if self.patch_hata == "502":
                return self.hata502()
        return Yanit(self.L, self.kota)

    def hata502(self):
        y = Yanit({}, self.kota)
        y.status_code = 502
        return y


class Token:
    access_token, api_key_header = "t", "k:s"

    def __init__(self, *a):
        pass

    def needs_refresh(self, *a):
        return False


def kos(s, *mod, out=None, confirm=M.ONAY, ilan=LID):
    """-> (cikis, out). SystemExit metni cikis olur."""
    out = out or tempfile.mkdtemp()
    E.requests.request, E.TokenStore, M.BEKLE_SN = s.request, Token, 0
    r = None
    for m in mod:
        try:
            r = M.main(["--mod", m, "--ilan", ilan, "--out", out, "--confirm", confirm])
        except SystemExit as e:
            return str(e.code), out
    return r, out


s = Sahte(); r, o = kos(s, "oku")
kontrol("oku: yazim yok, yedek var", r == 0 and not s.yazim and json.loads(Path(o, "YEDEK.json").read_text())["listing_id"] == int(LID))
s = Sahte(); r, o = kos(s, "oku", "yaz")
S = json.loads(Path(o, "SONUC.json").read_text())
kontrol("yaz: PASS, 13 etiket, tek PATCH, yalniz tags", r == 0 and S["sonuc"] == "PASS" and len(s.L["tags"]) == 13 and len(s.yazim) == 1
        and s.yazim[0][0] == "PATCH" and s.yazim[0][1].endswith(f"/shops/1/listings/{LID}") and set(s.yazim[0][2]) == {"tags"}
        and sorted(s.L["tags"]) == sorted(M.ILANLAR[LID]["yeni"]))
r, _ = kos(s, "oku", "yaz")
kontrol("ikinci kosu: ZATEN_YENI, yeni yazim yok", r == 0 and len(s.yazim) == 1)
for st in ("draft", "inactive", "expired", "sold_out"):
    s = Sahte(state=st); r, _ = kos(s, "oku", "yaz")
    kontrol(f"state {st}: DUR, yazim yok", str(r).startswith("DUR") and not s.yazim)
s = Sahte(tags=("baska", "iki")); r, _ = kos(s, "oku", "yaz")
kontrol("beklenmeyen etiket: DUR", str(r).startswith("DUR") and not s.yazim)
s = Sahte(bolum=1); r, _ = kos(s, "oku", "yaz")
kontrol("baska bolum: DUR", str(r).startswith("DUR") and not s.yazim)
s = Sahte(kota=25); r, _ = kos(s, "oku", "yaz")
kontrol("kota 25: DUR", str(r).startswith("DUR") and not s.yazim)
s = Sahte(kota=26); r, _ = kos(s, "oku", "yaz")
kontrol("kota 26: yazar", r == 0 and len(s.yazim) == 1)
s = Sahte(); r, _ = kos(s, "oku", "yaz", confirm="etiket13")
kontrol("onay sozcugu yanlis: DUR", str(r).startswith("DUR") and not s.yazim)
s = Sahte(); r, _ = kos(s, "oku", "yaz", ilan="4645346526")
kontrol("onaysiz ilan: DUR, istek yok", str(r).startswith("DUR") and s.istek == 0)
s = Sahte(); r, o = kos(s, "oku"); s.L["title"] += " x"; r, _ = kos(s, "yaz", out=o)
kontrol("yedekten sonra degisen ilan: DUR", str(r).startswith("DUR") and not s.yazim)
s = Sahte(yan_etki=dict(price=dict(amount=2, divisor=100))); r, o = kos(s, "oku", "yaz")
kontrol("baska alan degisirse FAIL", r == 1 and json.loads(Path(o, "SONUC.json").read_text())["diger_alan_farki"] == ["price"])
s = Sahte(yazma_etkisiz=True); r, _ = kos(s, "oku", "yaz")
kontrol("etiket yazilmadiysa FAIL", r == 1)
for ph in ("zaman", "502"):
    s = Sahte(patch_hata=ph); r, o = kos(s, "oku", "yaz"); S = json.loads(Path(o, "SONUC.json").read_text())
    kontrol(f"PATCH islendi ama yanit {ph}: geri okuma PASS, hata kayitli", r == 0 and S["sonuc"] == "PASS" and bool(S["hata"]))
    s = Sahte(patch_hata=ph, yazma_etkisiz=True); r, o = kos(s, "oku", "yaz")
    kontrol(f"PATCH islenmedi, yanit {ph}: FAIL", r == 1 and json.loads(Path(o, "SONUC.json").read_text())["sonuc"] == "FAIL")
s = Sahte(geri_hata=True); r, o = kos(s, "oku", "yaz")
kontrol("geri okunamadi: BELIRSIZ, cikis 1", r == 1 and json.loads(Path(o, "SONUC.json").read_text())["sonuc"] == "BELIRSIZ")
s = Sahte(baslik="Leo Zodiac Poster"); r, _ = kos(s, "oku", "yaz")
kontrol("baska baslik: DUR", str(r).startswith("DUR") and not s.yazim)
s = Sahte(lid=1); r, _ = kos(s, "oku", "yaz")
kontrol("baska listing_id yaniti: DUR", str(r).startswith("DUR") and not s.yazim)
s = Sahte(); r, o = kos(s, "oku"); s.L["tags"] = list(ONAYLI); r, _ = kos(s, "yaz", out=o)
kontrol("yedekten sonra etiket degismis: DUR", str(r).startswith("DUR") and not s.yazim)
TAKVIM = {k: h for k, h in M.ILANLAR.items() if h["bolum"] == 62117850}
TEK = {k: h for k, h in M.ILANLAR.items() if k not in TAKVIM}
BURC = {h["baslik"].split()[0].lower() for h in TEK.values()}
kontrol("onayli liste: 22 tek burc, 10 poster + 12 dijital, bolum dogru",
        M.ILANLAR[LID]["yeni"] == ONAYLI and len(TEK) == 22 and all(h["bolum"] == (62121264 if h["baslik"].endswith("Poster") else 62121262) for h in TEK.values())
        and sorted(h["baslik"].split()[-1] for h in TEK.values()) == ["Poster"] * 10 + ["Print"] * 12)
kontrol("takvim: 77 ilan, 77 ayri cift (Basak-Basak yok), baslik iki burc + 2027 Calendar", len(TAKVIM) == 77 and len({h["baslik"] for h in TAKVIM.values()}) == 77
        and "4644625392" not in TAKVIM and not any(h["baslik"].startswith("Virgo Virgo") for h in TAKVIM.values()) and len(BURC) == 12 and all(
    h["baslik"].endswith(" 2027 Calendar") and len(h["baslik"].split()) == 4 and (h["eski"] == ["printable calendar"] or (len(h["eski"]) == 13 and h["yeni"] == ["anniversary calendar"] + h["eski"][1:]))
    and {b.lower() for b in h["baslik"].split()[:2]} <= BURC for h in TAKVIM.values()))


kontrol("takvim: iki farkli burcta cift adi etiketi yok (yalniz Boga-Basak kiyasi)", [k for k, h in TAKVIM.items() if len(
    set(h["baslik"].split()[:2])) == 2 and any(b.lower() in t.split() and c.lower() in t.split() for b, c in [h["baslik"].split()[:2]] for t in h["yeni"])] == ["4644718607"])


def burclar(h):
    return {b for b in BURC if b in h["baslik"].lower().split()}


kontrol("etiketlerde ilanin burclari var; baska burc adi yok", all(
    {b for b in BURC for t in h["yeni"] if b in t.split()} == burclar(h) and h["yeni"][0 if h["yeni"][0] != "anniversary calendar" else 1].split()[0] in burclar(h) for h in M.ILANLAR.values()))
for _l, _h in M.ILANLAR.items():
    s = Sahte(lid=int(_l), baslik=_h["baslik"] + ", Test", tags=_h["eski"], bolum=_h["bolum"]); r, _ = kos(s, "oku", "yaz", ilan=_l)
    kontrol(f"{_l} {_h['baslik']}: yazar, dogru ilan", r == 0 and sorted(s.L["tags"]) == sorted(_h["yeni"]) and s.yazim[0][1].endswith(_l))
for _h in M.ILANLAR.values():
    M.plan_kapisi(_h)                                      # kurala uymazsa SystemExit: test FAIL


def plan_dur(liste):
    try:
        M.plan_kapisi(dict(yeni=liste))
    except SystemExit:
        return True
    return False


kontrol("plan kapisi: onayli liste gecer", not plan_dur(ONAYLI))
kontrol("plan kapisi: tekrar / 12 / 21 karakter / virgul DUR", all(plan_dur(x) for x in (
    ONAYLI[:12] + ONAYLI[:1], ONAYLI[:12], ONAYLI[:12] + ["a" * 21], ONAYLI[:12] + ["a,b"])))
print(f"SONUC: {'FAIL ' + str(len(HATA)) if HATA else 'PASS'}")
sys.exit(1 if HATA else 0)
