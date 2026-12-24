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
    TEMEL, AKIS, MOD2 = Sahte, "ana-ilan.yml", "gorsel"                                                                            # noqa: F821
    onay = lambda mod: M.ONAY[mod]                                                                                                               # noqa: E731,F821
else:
    sys.argv = [sys.argv[0], "uclu"]
    exec(compile((BURASI / "test_set_ilan_ac.py").read_text(encoding="utf-8").partition("\n# --- plan\n")[0].replace("Path(__file__)", f"Path({str(BURASI / 'x.py')!r})"), "test_set_ilan_ac.py", "exec"))   # noqa: S102
    plan()                                                                                                                                       # noqa: F821
    TEMEL, AKIS, MOD2 = SetSahte, "set-ilan.yml", "yenile"                                                                                  # noqa: F821
    onay = lambda mod: S.ONAY[mod]                                                                                                               # noqa: E731,F821
KAYIT, APILER = [], []
PLAN_ = lambda: M.PLAN                                          # noqa: E731,F821
_kur = M.Istemci.__init__                                       # noqa: F821


def _say(self, *a, **k):
    _kur(self, *a, **k); APILER.append(self)


M.Istemci.__init__ = _say                                       # noqa: F821


def degistir():
    """planda ilk gorselin dosyasi degisti (gorsel / yenile bunu yukler)"""
    oz = hashlib.sha256(b"degisti").hexdigest()                 # noqa: F821
    if ARAC == "ana":
        P["gorseller"][0]["sha256"] = oz                        # noqa: F821
    else:
        y = S.PLAN_KOK / "set_uclu.json"; p = json.loads(y.read_text()); p["gorseller"][0]["sha256"] = oz; y.write_text(json.dumps(p, ensure_ascii=False))      # noqa: F821


E.log = KAYIT.append                                                                                                                             # noqa: F821
YOL = f"/shops/1/listings/{YENI}"                                                                                                                # noqa: F821


class Kendi(TEMEL):
    """cik: bu sayidaki yazim ISLENDIKTEN sonra Etsy ilani kendiliginden yayina alir. kapat_bozuk: ilk N kapatma istegi hata; kapat_nasil: 500 (islenmez), kop (baglanti
    koptu, islenmedi), kayip (ISLENDI, cevap kayip). bayat: yayina ciktiktan / kapatildiktan sonra "taslak" donen okumalarin sirasi (kacinci okuma) -> donen state."""
    cik, kapat_bozuk, kapat_say, kapat_nasil, ac_kayip, kop = None, 0, 0, "500", False, None      # kop: (yazim sayisi, N): o kadar yazimdan sonra ilk N ilan okumasinda baglanti kopar

    def __init__(self, *a, **k):
        super().__init__(*a, **k)
        self.bayat_, self.okuma, self.ciktiktan = {}, 0, False

    def _sonra(self, r):
        if self.cik is not None and len(self.yazim) >= self.cik and YENI in self.ilan:                                                            # noqa: F821
            self.ilan[YENI]["state"], self.cik, self.ciktiktan = "active", None, True                                                            # noqa: F821
        return r

    def request(self, method, url, **k):
        if method == "GET" and url == E.API + f"/listings/{YENI}" and self.kop and len(self.yazim) >= self.kop[0] and self.kop[1] > 0:           # noqa: F821
            self.kop = (self.kop[0], self.kop[1] - 1)
            raise E.requests.exceptions.ConnectionError("baglanti koptu")                                                                        # noqa: F821
        if method == "PATCH" and k.get("data") == {"state": "inactive"}:
            self.kapat_say += 1
            if self.kapat_say <= self.kapat_bozuk:
                if self.kapat_nasil == "kayip":
                    super().request(method, url, **k)
                if self.kapat_nasil == "500":
                    return Yanit({}, self.kota, 500)                                                                                             # noqa: F821
                raise E.requests.exceptions.ConnectionError("baglanti koptu")                                                                    # noqa: F821
        r = super().request(method, url, **k)
        if method == "GET" and url == E.API + f"/listings/{YENI}" and self.ciktiktan:                                                            # noqa: F821
            self.okuma += 1
            if self.bayat_.get(self.okuma) == "KOP":
                raise E.requests.exceptions.ConnectionError("baglanti koptu")                                                                    # noqa: F821
            if self.okuma in self.bayat_:
                r._j["state"] = self.bayat_[self.okuma]
        if self.ac_kayip and method == "POST" and url.endswith("/shops/1/listings"):
            self.ilan[YENI]["state"] = "active"                                                                                                  # noqa: F821
            raise E.requests.exceptions.ReadTimeout("cevap gelmedi")                                                                             # noqa: F821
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
    except E.requests.exceptions.ConnectionError:              # noqa: F821   aracin kendi okumasinda koptu: kosu hatayla biter
        return "kop"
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
for nasil, boz, son, soz in (("500", 1, "inactive", "yayindan kaldirildi"), ("500", 7, "inactive", "yayindan kaldirildi"), ("500", 99, "active", "HALA YAYINDA"),
                             ("kop", 1, "inactive", "yayindan kaldirildi"), ("kop", 99, "active", "HALA YAYINDA"), ("kayip", 1, "inactive", "yayindan kaldirildi")):
    s = Kendi(); s.cik, s.kapat_bozuk, s.kapat_nasil = 3, boz, nasil
    r = calis(s, "taslak", yeni())                             # noqa: F821
    kontrol(f"{ARAC}: kapatma istegi {boz} kez {nasil} -> {son}, '{soz}'", durum_(s) == son and var(soz) and var("yayindan kaldirildi") == (son == "inactive") and r != 0)      # noqa: F821
# bayat cevaplar: 1. okuma yazim kilidinin okumasi (active: is durur), sonrakiler bekcinin
for ad, bayat, bozuk, son, soz in (("kilit active gordu, bekci bayat draft okudu", {2: "draft"}, 0, "inactive", "yayindan kaldirildi"),
                                   ("kapatma islemedi, geri okuma hep bayat draft", {i: "draft" for i in range(3, 99)}, 99, "active", "HALA YAYINDA"),
                                   ("kapatma islemedi, geri okumada durum yok", {i: None for i in range(3, 99)}, 99, "active", "HALA YAYINDA"),
                                   ("kapatma isledi, geri okuma gec", {i: "active" for i in range(3, 6)}, 0, "inactive", "yayindan kaldirildi")):
    s = Kendi(); s.cik, s.bayat_, s.kapat_bozuk = 3, bayat, bozuk
    r = calis(s, "taslak", yeni())                             # noqa: F821
    kontrol(f"{ARAC}: bayat okuma: {ad}", durum_(s) == son and var(soz) and var("yayindan kaldirildi (") == (son == "inactive") and r != 0)                     # noqa: F821
s = Kendi(); s.cik = N; s.bayat_ = {i: "draft" for i in range(1, 99) if i % 2}                                                                                  # son yazimdan sonra tek tek bayat okuma
r = calis(s, "taslak", yeni())                                 # noqa: F821
kontrol(f"{ARAC}: son yazimdan sonra yayina cikti, okumalarin yarisi bayat -> yine kapanir", durum_(s) == "inactive" and r != 0)                                # noqa: F821
for n in (1, 2, 3, 5):
    s = Kendi(); s.cik, s.kop = 3, (3, n)
    r = calis(s, "taslak", yeni())                             # noqa: F821
    kontrol(f"{ARAC}: yayina cikti ve art arda {n} okumada baglanti koptu -> yine kapanir", durum_(s) == "inactive" and kapatma(s) == 1 and r != 0)             # noqa: F821
s = Kendi(); calis(s, "taslak", yeni()); KAYIT.clear()         # noqa: F821
E.requests.request = gercek_gibi(s.request)                    # noqa: F821
api = M.Istemci(Token()); api.lid = str(YENI)                  # noqa: F821
with E.taslak_bekcisi(api, "1", YENI):                         # noqa: F821
    s.kop = (0, 3)
kontrol(f"{ARAC}: saglam taslak, is sonunda 3 okumada baglanti koptu -> yanlis alarm yok", s.kop[1] == 0 and durum_(s) == "draft" and not var("::error"))      # noqa: F821
def ikinci_kopuk():
    """saglam taslak: is sonundaki IKINCI okuma iki kez kopar -> True: yanlis alarm"""
    s_ = Kendi(); calis(s_, "taslak", yeni())                  # noqa: F821
    E.requests.request = gercek_gibi(s_.request)               # noqa: F821
    a_ = M.Istemci(Token()); a_.lid = str(YENI); KAYIT.clear()                                                                                   # noqa: F821
    try:
        with E.taslak_bekcisi(a_, "1", YENI):                  # noqa: F821
            s_.ciktiktan, s_.okuma, s_.bayat_ = True, 0, {2: "KOP", 3: "KOP"}
    except SystemExit:
        return True
    return var("::error") or s_.okuma != 4


kontrol(f"{ARAC}: saglam taslak, is sonunda ikinci okuma koptu -> yanlis alarm yok", not ikinci_kopuk())                                                       # noqa: F821
for deneme, son in ((True, "active"), (False, "inactive")):       # ikincisi bilinen FAIL: kayit olmasa bayat iki okuma ilani kapattirirdi
    s, d = Kendi(), yeni(); calis(s, "taslak", d); s.ilan[YENI]["state"], s.ciktiktan, s.bayat_ = "active", True, {1: "draft", 2: "draft"}                 # noqa: F821
    y = Path(d, "DURUM.json"); y.write_text(json.dumps(dict(json.loads(y.read_text()), yayin_deneme=deneme))); n = kapatma(s)                               # noqa: F821
    r = calis(s, MOD2, d, onayli=ARAC == "set")
    kontrol(f"{ARAC}: --mod {MOD2}, onayli yayin istegi gitmis mi {deneme}, iki bayat okuma -> {son}", durum_(s) == son and kapatma(s) == n + (not deneme) and r != 0 and (not deneme or var("TASLAK DEGIL")))   # noqa: F821
s = Kendi(); s.ac_kayip = True
try:
    r = calis(s, "taslak", yeni())                             # noqa: F821
except E.requests.exceptions.ReadTimeout:                      # noqa: F821
    r = "kop"
kontrol(f"{ARAC}: taslak acma cevabi kayip -> 'ILAN ACILMIS OLABILIR' yazilir", r == "kop" and var("ILAN ACILMIS OLABILIR"))                                    # noqa: F821
s, d = Kendi(), yeni(); calis(s, "taslak", d); s.ilan[YENI]["state"] = "active"; s.ciktiktan, s.bayat_ = True, {1: "draft"}; n = len(s.yazim)                  # noqa: F821
r = calis(s, MOD2, d)
kontrol(f"{ARAC}: --mod {MOD2}: zaten yayindaki ilanin ilk okumasi bayat draft -> yine DOKUNULMAZ", durum_(s) == "active" and len(s.yazim) == n and str(r).startswith("DUR"))   # noqa: F821
s, d = Kendi(), yeni(); calis(s, "taslak", d)                  # noqa: F821
s.cik = len(s.yazim) + 1; Path(MEDYA, PLAN_()["gorseller"][0]["dosya"]).write_bytes(b"degisti")                                                                 # noqa: F821
degistir()
r = calis(s, MOD2, d, onayli=ARAC == "set")
kontrol(f"{ARAC}: --mod {MOD2} sirasinda yayina cikan taslak da kapatilir ({str(r)[:80]})", durum_(s) == "inactive" and kapatma(s) == 1 and r != 0)             # noqa: F821
kontrol(f"{ARAC}: kapatma izni is bitince kapali", all(getattr(a, "_kapatilan") is None for a in APILER) and len(APILER) > 3)                                   # noqa: F821
if ARAC == "ana":
    s, d = Kendi(), yeni(); calis(s, "taslak", d)              # noqa: F821
    n = kapatma(s)                                                                                            # noqa: F821
    r = calis(s, "yayin", d, onayli=False)
    kontrol("ana: onaysiz yayin istegi kilitte durur, yayin kaydi kalmaz", "YAZIM KILIDI" in str(r) and "yayin_deneme" not in json.loads(Path(d, "DURUM.json").read_text()) and kapatma(s) == n)   # noqa: F821
    r = calis(s, "yayin", d, onayli=True)
    kontrol("ana: onayli yayin istegi kayda gecer", json.loads(Path(d, "DURUM.json").read_text()).get("yayin_deneme") is True)                                  # noqa: F821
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
    KAYIT.clear(); E.taslak_kapat(api_, "1", YENI)             # noqa: F821
    return durum_(s_) == "inactive"


kontrol(f"{ARAC}: bu kosunun taslagi oldugu kanitlanmayan yayindaki ilan kapatilmaz, haber verilir", not yayindaki() and var("bu kosu dokunmadi"))             # noqa: F821


def kendi_cikan():
    s_ = Kendi(); s_.cik = 3
    calis(s_, "taslak", yeni())                                # noqa: F821
    return durum_(s_) == "active"                              # yayinda kaldi: hata yakalanir


def bayat_kapanis():
    s_ = Kendi(); s_.cik, s_.kapat_bozuk, s_.bayat_ = 3, 99, {i: "draft" for i in range(3, 99)}
    calis(s_, "taslak", yeni())                                # noqa: F821
    return var("yayindan kaldirildi (")                        # yalan soyledi: hata yakalanir


def bayat_bekci():
    s_ = Kendi(); s_.cik, s_.bayat_ = 3, {2: "draft", 3: "draft"}
    calis(s_, "taslak", yeni())                                # noqa: F821
    return durum_(s_) == "active"


def bayat_basi():
    s_, d_ = Kendi(), yeni(); calis(s_, "taslak", d_); s_.ilan[YENI]["state"], s_.ciktiktan, s_.bayat_ = "active", True, {1: "draft"}                           # noqa: F821
    calis(s_, MOD2, d_)
    return durum_(s_) == "inactive"


def kopuk():
    s_ = Kendi(); s_.cik, s_.kop = 3, (3, 2)
    calis(s_, "taslak", yeni())                                # noqa: F821
    return durum_(s_) == "active"


mutasyon("okuma koparsa yeniden denenmez", "    st = _bekci_oku_inat(api, lid)\n    if st", "    st = _bekci_oku(api, lid)\n    if st", kopuk)
mutasyon("ikinci okuma koparsa yeniden denenmez", "        st = _bekci_oku_inat(api, lid)\n        if st", "        st = _bekci_oku(api, lid)\n        if st", ikinci_kopuk)
mutasyon("bu kosunun taslagi mi kontrolu yok", "if lid not in api._kosu_taslaklari or (", "if (", yayindaki)
mutasyon("hatayla durunca bekci bakmaz", "        bak()                    #", "        pass                    #", kendi_cikan)
mutasyon("kapandi = active disindaki her durum", 'if son == "inactive":', 'if son != "active":', bayat_kapanis)
mutasyon("active goruldugu unutulur", " and lid not in api._yayinda_gorulen:\n        time.sleep", ":\n        time.sleep", bayat_bekci)
mutasyon("kosu basinda tek okuma", "for i in range(2):", "for i in range(1):", bayat_basi)
print(f"{ARAC}: {'FAIL ' + str(HATA) if HATA else 'PASS'}")    # noqa: F821
sys.exit(int(bool(HATA)))                                      # noqa: F821
