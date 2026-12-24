#!/usr/bin/env python3
"""Kendiliginden yayina cikan taslak hemen kapatilir (Serdar 24 Ara 2026 "Evet"; etsy_common.taslak_bekcisi / taslak_kapat). Ag KAPALI.
Gercek ana_ilan_ac ve set_ilan_ac (uclu) kosar; istekler gercek yazim kilidinden gecer (sahte magaza, test dosyasi disinda tanimli gibi gosterilir).
Kullanim: python3 scripts/etsy/test_taslak_bekcisi.py"""
import subprocess
import sys
from pathlib import Path

BURASI = Path(__file__).resolve().parent
if len(sys.argv) == 1:                          # iki arac ayri surecte: ikisi de ana_ilan_ac.PLAN'i degistirir
    ps = [subprocess.Popen([sys.executable, __file__, a]) for a in ("ana", "set")]
    rc = [p.wait() for p in ps]
    print("test_taslak_bekcisi", "PASS" if rc == [0, 0] else f"FAIL {rc}")
    sys.exit(int(rc != [0, 0]))
ARAC = sys.argv[1]
if ARAC == "ana":
    exec(compile((BURASI / "test_ana_ilan_ac.py").read_text(encoding="utf-8").partition("\n# --- plan\n")[0], "test_ana_ilan_ac.py", "exec"))      # noqa: S102
    TEMEL, AKIS = Sahte, "ana-ilan.yml"                                                                            # noqa: F821
    onay = lambda mod: M.ONAY[mod]                                                                                                               # noqa: E731,F821
else:
    sys.argv = [sys.argv[0], "uclu"]
    exec(compile((BURASI / "test_set_ilan_ac.py").read_text(encoding="utf-8").partition("\n# --- plan\n")[0].replace("Path(__file__)", f"Path({str(BURASI / 'x.py')!r})"), "test_set_ilan_ac.py", "exec"))   # noqa: S102
    plan()                                                                                                                                       # noqa: F821
    TEMEL, AKIS = SetSahte, "set-ilan.yml"                                                                                  # noqa: F821
    onay = lambda mod: S.ONAY[mod]                                                                                                               # noqa: E731,F821
KAYIT = []
E.log = KAYIT.append                                                                                                                             # noqa: F821
YOL = f"/shops/1/listings/{YENI}"                                                                                                                # noqa: F821


class Kendi(TEMEL):
    """cik: bu sayidaki yazim ISLENDIKTEN sonra Etsy ilani kendiliginden yayina alir. kapat_bozuk: ilk N kapatma 500 (islenmez)."""
    cik, kapat_bozuk, kapat_say = None, 0, 0

    def _sonra(self, r):
        if self.cik is not None and len(self.yazim) >= self.cik and YENI in self.ilan:                                                            # noqa: F821
            self.ilan[YENI]["state"], self.cik = "active", None                                                                                  # noqa: F821
        return r

    def request(self, method, url, **k):
        if method == "PATCH" and k.get("data") == {"state": "inactive"}:
            self.kapat_say += 1
            if self.kapat_say <= self.kapat_bozuk:
                return Yanit({}, self.kota, 500)                                                                                                 # noqa: F821
        r = super().request(method, url, **k)
        return self._sonra(r) if method != "GET" else r

    def post(self, url, **k):
        return self._sonra(super().post(url, **k))


def gercek_gibi(f):
    """kilit yalniz test dosyasinda tanimli fonksiyonu serbest birakir: sarmal uretim dosyasinda tanimli gorunur, kilit CALISIR"""
    a = {"f": f}
    exec(compile("def istek(*a, **k):\n    return f(*a, **k)\n", "/x/scripts/etsy/gonder.py", "exec"), a)                                         # noqa: S102
    return a["istek"]


def calis(s, mod, d, onayli=False):
    KAYIT.clear()
    for a in ("SERDAR_YAYIN_ONAY",):
        os.environ.pop(a, None)                                                                                                                  # noqa: F821
    os.environ.update(GITHUB_ACTIONS="true", GITHUB_RUN_ID="5", GITHUB_RUN_ATTEMPT="1", GITHUB_REF="refs/heads/main",                            # noqa: F821
                      GITHUB_WORKFLOW_REF=f"a/b/.github/workflows/{AKIS}@refs/heads/main", **({"SERDAR_YAYIN_ONAY": "5.1"} if onayli else {}))
    r, p = s.request, s.post
    s.request, s.post = gercek_gibi(r), gercek_gibi(p)
    try:
        return kos(s, mod, d, onay(mod))                                                                                                         # noqa: F821
    finally:
        del s.request, s.post


durum_ = lambda s: s.ilan[YENI]["state"]                       # noqa: E731,F821
kapatma = lambda s: sum(x == ("PATCH", YOL) for x in s.yazim)  # noqa: E731
var = lambda m: any(m in x for x in KAYIT)                     # noqa: E731

s, d = Kendi(), yeni()                                         # noqa: F821
rc = calis(s, "taslak", d)
N = len(s.yazim)
kontrol(f"{ARAC}: olagan kosu PASS ({N} yazim), kapatma istegi yok", rc == 0 and durum_(s) == "draft" and not kapatma(s) and not var("::error"))                # noqa: F821
kotu = []
for n in range(1, N + 1):
    s = Kendi(); s.cik = n
    r = calis(s, "taslak", yeni())                             # noqa: F821
    fazla = [x for x in s.yazim[n:] if x != ("PATCH", YOL)]
    if durum_(s) != "inactive" or kapatma(s) != 1 or r == 0 or fazla or not var("yayindan kaldirildi (geri okunan durum inactive)"):
        kotu.append((n, r, durum_(s), kapatma(s), fazla[:2]))
kontrol(f"{ARAC}: {N} yazimin hangisinden sonra yayina cikarsa ciksin: baska yazim yok, tek kapatma, geri okundu, is DURDU {kotu[:3]}", not kotu)               # noqa: F821
s, d = Kendi(), yeni(); calis(s, "taslak", d); s.ilan[YENI]["state"] = "active"; n = len(s.yazim)                                                               # noqa: F821
r = calis(s, "taslak", d)
kontrol(f"{ARAC}: kosu basinda zaten yayindaki ilana DOKUNULMAZ (Serdar yayina almis olabilir)", len(s.yazim) == n and durum_(s) == "active" and str(r).startswith("DUR"))   # noqa: F821
for boz, son, soz in ((1, "inactive", "yayindan kaldirildi"), (4, "inactive", "yayindan kaldirildi"), (99, "active", "HALA YAYINDA")):
    s = Kendi(); s.cik, s.kapat_bozuk = 3, boz
    r = calis(s, "taslak", yeni())                             # noqa: F821
    kontrol(f"{ARAC}: kapatma istegi {boz} kez 500 -> {son}, '{soz}'", durum_(s) == son and var(soz) and r != 0)                                                # noqa: F821
if ARAC == "ana":
    s, d = Kendi(), yeni(); calis(s, "taslak", d); P["gorseller"][4] = dict(P["gorseller"][4]); s.cik = len(s.yazim) + 1                                        # noqa: F821
    Path(MEDYA, P["gorseller"][4]["dosya"]).write_bytes(b"yeni"); P["gorseller"][4]["sha256"] = hashlib.sha256(b"yeni").hexdigest()                             # noqa: F821
    r = calis(s, "gorsel", d)
    kontrol("ana: --mod gorsel sirasinda yayina cikan taslak da kapatilir", durum_(s) == "inactive" and kapatma(s) == 1 and r != 0)                            # noqa: F821
    s, d = Kendi(), yeni(); calis(s, "taslak", d)              # noqa: F821
    s.ilan[YENI]["images"] and calis(s, "gorsel", d); n = kapatma(s)                                                                                            # noqa: F821
    r = calis(s, "yayin", d, onayli=True)
    kontrol("ana: onayli yayin kosusunda ilan yayinda kalir, kapatma istegi yok", durum_(s) == "active" and kapatma(s) == n + 1 and r == 0)                     # noqa: F821
    api = M.Istemci(Token()); api.lid = str(YENI)              # noqa: F821
    for ad, veri in (("bekci disinda", {"state": "inactive"}), ("yayina alma", {"state": "active"})):
        try:
            api._izin("PATCH", YOL, veri); ok = False
        except SystemExit as e:
            ok = "YASAK" in str(e.code)
        kontrol(f"ana: {ad} state yazimi izin listesinde yok", ok)                                                                                              # noqa: F821
    api._kapatilan = "778"
    try:
        api._izin("PATCH", YOL, {"state": "inactive"}); ok = False
    except SystemExit:
        ok = True
    kontrol("ana: baska ilanin izniyle kapatma yok", ok)                                                                                                       # noqa: F821

# --- mutasyonlar: bilinen FAIL
kaynak = Path(E.__file__).read_text(encoding="utf-8")          # noqa: F821


def mutasyon(ad, a, b, dene):
    assert kaynak.count(a) == 1, a
    alan = {"__name__": "etsy_mut", "__file__": E.__file__}    # noqa: F821
    asil_ = {x: getattr(E, x) for x in ("taslak_kapat", "taslak_bekcisi")}                                                                                      # noqa: F821
    parca = kaynak.replace(a, b)
    parca = parca[parca.index("KAPAT_OKUMA, KAPAT_SN"):]
    alan.update({k: getattr(E, k) for k in ("log", "artwork_kabul", "contextlib", "time")})                                                                     # noqa: F821
    exec(compile(parca, "etsy_mut", "exec"), alan)             # noqa: S102
    try:
        E.taslak_kapat, E.taslak_bekcisi = alan["taslak_kapat"], alan["taslak_bekcisi"]                                                                         # noqa: F821
        kontrol(f"{ARAC}: mutasyon bilinen FAIL: {ad}", dene())                                                                                                 # noqa: F821
    finally:
        for x, v in asil_.items():
            setattr(E, x, v)                                   # noqa: F821


def yayindaki():
    """ilan no biliniyor ama bu kosuda ne acildi ne taslak olarak okundu -> True: kapatildi (hata)"""
    s_, d_ = Kendi(), yeni(); calis(s_, "taslak", d_); s_.ilan[YENI]["state"] = "active"                                                                        # noqa: F821
    E.requests.request = gercek_gibi(s_.request)               # noqa: F821
    api_ = M.Istemci(Token()); api_.lid = str(YENI)            # noqa: F821
    KAYIT.clear(); st = E.taslak_kapat(api_, "1", YENI)        # noqa: F821
    return st == "inactive" and durum_(s_) == "inactive"


kontrol(f"{ARAC}: bu kosunun taslagi oldugu kanitlanmayan yayindaki ilan kapatilmaz, haber verilir", not yayindaki() and var("bu kosu dokunmadi"))             # noqa: F821


def kendi_cikan():
    s_ = Kendi(); s_.cik = 3
    calis(s_, "taslak", yeni())                                # noqa: F821
    return durum_(s_) == "active"                              # yayinda kaldi: hata yakalanir


mutasyon("bu kosunun taslagi mi kontrolu yok", ' or lid not in api._kosu_taslaklari', "", yayindaki)
mutasyon("hatayla durunca bekci bakmaz", "        if no():\n            try:", "        if False:\n            try:", kendi_cikan)
print(f"{ARAC}: {'FAIL ' + str(HATA) if HATA else 'PASS'}")    # noqa: F821
sys.exit(int(bool(HATA)))                                      # noqa: F821
