#!/usr/bin/env python3
"""kapak_hediye testi: ag KAPALI, gercek istemci (etsy_common), sahte requests ve sahte Drive. Kullanim: python3 scripts/etsy/test_kapak_hediye.py"""
import copy
import hashlib
import html
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
from pathlib import Path


def _ag_yok(*a, **k):
    raise AssertionError("gercek ag acilmaya calisildi")


socket.socket.connect = _ag_yok
socket.create_connection = _ag_yok
sys.path.insert(0, str(Path(__file__).resolve().parent))
import cift_poster_girdi as GR  # noqa: E402
import kapak_hediye as M  # noqa: E402
import u2_env_koruma as EK  # noqa: E402

G, F, K, E, T, KOK = M.G, M.F, M.K, M.E, M.T, Path(__file__).resolve().parents[2]
E.mask = lambda v: None
E.time.sleep = F.time.sleep = K.time.sleep = G.time.sleep = lambda n: None
os.environ.update(ETSY_API_KEY="k", ETSY_SHARED_SECRET="s", ETSY_SHOP_ID="1", TOKEN_FILE="yok")
KOPUK, HATA = E.requests.exceptions.ConnectionError("koptu"), []
HEPSI = M.sec("hepsi")


def kontrol(ad, ok, not_=""):
    print(("PASS " if ok else "FAIL ") + ad + (f"  {not_}" if not ok and not_ else ""))
    if not ok:
        HATA.append(ad)


# ---------------------------------------------------------------- plan (gercek veriler)
N, KALAN = len(HEPSI), M.sec("kalan")                     # liste ve yazilar plandan; testte sabit cift adi yok
A_, B_, SON_ = KALAN[0], KALAN[1], KALAN[-1]
kontrol("plan: deneme ilani listede, liste tekil", N == len(M.ILANLAR) > 6 and M.sec("tek") == [M.TEK] == HEPSI[:1] and len(KALAN) == N - 1 and len({P["ilan"] for P in M.ILANLAR.values()}) == N and type(M.PLAN["liste_kesin"]) is bool)
M.plan_dogrula(HEPSI)
kontrol("plan: eski ya da yeni ozet poster planiyla, alt metin plan_kur ile ayni", all(g["gorseller"][0]["sha256"] == x[t]["sha256"] and g["gorseller"][0]["alt"] == x[t]["alt"]
        for c in HEPSI for g, x, t in [(T.plan_kur(c), M.ILANLAR[c]["gorsel"]["1"], "yeni" if c in T.TOPLU["hediye_kapak"] else "eski")]))
OZ = [x[t]["sha256"] for c in HEPSI for x in [M.ILANLAR[c]["gorsel"]["1"]] for t in ("eski", "yeni")]
ALT = [M.ILANLAR[c]["gorsel"]["1"]["yeni"]["alt"] for c in HEPSI]
kontrol("plan: butun ozetler farkli; alt metin 250 harfin altinda, uzun tire ve yasak ifade yok", len(set(OZ)) == 2 * N and all(re.fullmatch("[0-9a-f]{64}", x) for x in OZ)
        and all(len(a) <= 250 and not re.search("[–—]", a) and not E.metin_yasak_kapisi("POST", "/shops/1/listings/1/images", data={"alt_text": a}, mod="ENGEL") for a in ALT))


def kapi_farki(c):
    """Ilan kapisinin yeni kapak yuzunden verecegi EK hata (ayni ilan, tek fark 1. gorselin yazisi ve alt metni)."""
    Y, P, out = T.K.yazilar(), T.plan_kur(c), []
    for t in ("eski", "yeni"):
        x = M.ILANLAR[c]["gorsel"]["1"][t]
        g = [x, *P["gorseller"][1:]]
        a, b = T.ILANLAR[c]["a"], T.ILANLAR[c]["b"]
        L = dict(listing_id=P["ilan"], title=f"{a} and {b} Wall Art", description=f"{a} & {b} preview ship return", tags=["x"], listing_type="physical", processing_min=5, processing_max=10,
                 images=[dict(rank=i, listing_image_id=i, alt_text=q["alt"]) for i, q in enumerate(g, 1)], _secenek=[[s, r, "", 10.0] for s in T.TOPLU["boylar"] for r in T.TOPLU["donusum"]["yeni_renk"]])
        out.append({(k, m) for k, o, m in T.K.denetle(T.K.hal(L, {str(i): Y[q["sha256"]] for i, q in enumerate(g, 1)}))})
    return out[1] - out[0]


kontrol("ilan kapisi: yeni kapak yeni hata getirmez", not {c: f for c in HEPSI if (f := kapi_farki(c))})
_y = copy.deepcopy(M.ILANLAR[A_])
M.ILANLAR[A_]["gorsel"]["1"]["yeni"]["alt"] += ", 14 sizes"
kontrol("... ayni denetim bozuk alt metni yakalar (bilinen FAIL)", any("14 sizes" in m for _, m in kapi_farki(A_)))
M.ILANLAR[A_] = _y


def durdu(r, soz):
    return isinstance(r, str) and soz in r


def dene(f, *a):
    try:
        return f(*a)
    except SystemExit as e:
        return str(e.code)


for ad, soz, bozan in (("yazisi okunmamis kapak", "gorsel_yazi_oku", lambda P: P["gorsel"]["1"]["yeni"].update(sha256="0" * 64)), ("baska yazi", "plandaki yazi degil", lambda P: P.update(yazi="BASKA YAZI")),
                       ("yazinin yalniz sonu", "plandaki yazi degil", lambda P: P.update(yazi=P["yazi"].split(" ", 1)[1])), ("bos yazi", "plandaki yazi degil", lambda P: P.update(yazi="")),
                       ("alt metin eskiden baska", "alt metin", lambda P: P["gorsel"]["1"]["yeni"].update(alt="x")), ("baska ilan numarasi", "plan satiri", lambda P: P.update(ilan="4570226386")),
                       ("2. gorsel de planda", "plan satiri", lambda P: P["gorsel"].update({"2": P["gorsel"]["1"]}))):
    a = copy.deepcopy(M.ILANLAR[A_])
    bozan(M.ILANLAR[A_])
    kontrol(f"plan kapisi: {ad}", durdu(dene(M.plan_dogrula, [A_]), soz))
    M.ILANLAR[A_] = a
_k, _s = T.K.yazilar, M.ILANLAR[A_]["gorsel"]["1"]["yeni"]["sha256"]
_t = M.ILANLAR[A_]["yazi"]
for ad, okunan, gecer in (("okumanin iki yarisi ayni", f"{_t} || x | {_t}", True), ("daha uzun yazinin parcasi", f"BIG {_t} || BIG {_t}", False), ("yarilar farkli, biri plandaki daha uzun yazi", None, False)):
    if okunan is None:                                   # planda biri otekinin parcasi olan iki yazi varsa
        uzun = [P["yazi"] for P in M.ILANLAR.values() if P["yazi"].endswith(" " + _t)]
        if not uzun:
            uzun = [f"BIG {_t}"]
            _y2 = next(c for c in M.ILANLAR if c != A_)
            _y3, M.ILANLAR[_y2] = M.ILANLAR[_y2], dict(M.ILANLAR[_y2], yazi=uzun[0])
        okunan = f"{_t} || {uzun[0]}"
    T.K.yazilar = lambda o=okunan: {**_k(), _s: o}
    r = dene(M.plan_dogrula, [A_])
    kontrol(f"plan kapisi: {ad}", r is None if gecer else durdu(r, "plandaki yazi degil"), r)
T.K.yazilar = _k
if "_y3" in globals():
    M.ILANLAR[_y2] = _y3
_q = M.ILANLAR[A_]
for ad, t in (("kucuk harf", _t.title()), ("sonda bosluk", _t + " ")):
    M.ILANLAR[A_] = dict(_q, yazi=t)
    T.K.yazilar = lambda t=t: {**_k(), _s: t}
    kontrol(f"plan kapisi: yazi bicimi, {ad}", durdu(dene(M.plan_dogrula, [A_]), "plandaki yazi degil"))
T.K.yazilar, M.ILANLAR[A_] = _k, _q
kontrol("secim: taninmayan ve iki kez yazilan cift", durdu(dene(M.sec, "YOK_YOK"), "taninmayan") and durdu(dene(M.sec, f"{A_},{A_}"), "taninmayan"))

M.PLAN["liste_kesin"] = False
kontrol("liste kesin degilse yaz durur", durdu(dene(M.main, ["--mod", "yaz", "--cift", "tek", "--confirm", "KAPAK_HEDIYE_YAZ"]), "liste kesin degil"))
_e, ES = M.plan_esitle, []
M.plan_esitle = lambda *a: ES.append(a[:2])              # kilit bozulursa gercek plan dosyasina yazilmasin
kontrol("... poster planini yeni kapaga esitleme de durur, eskiye donus durmaz", durdu(dene(M.main, ["--mod", "esitle", "--cift", "tek"]), "liste kesin degil") and not ES
        and dene(M.main, ["--mod", "esitle", "--cift", "tek", "--hedef", "eski"]) is None and ES == [([M.TEK], "eski")])
M.plan_esitle = _e
M.PLAN["liste_kesin"] = True                             # asagidaki sahte magaza kosulari icin
# ---------------------------------------------------------------- sahte magaza
GERCEK = copy.deepcopy(M.ILANLAR)
ICERIK, YAZI = {}, T.K.yazilar()
for c in HEPSI:                                          # dosya icerikleri kisa; ozetler onlara gore
    for t in ("eski", "yeni"):
        ICERIK[c, t] = f"{c} {t}".encode()
        s = hashlib.sha256(ICERIK[c, t]).hexdigest()
        YAZI[s] = YAZI[M.ILANLAR[c]["gorsel"]["1"][t]["sha256"]]
        M.ILANLAR[c]["gorsel"]["1"][t]["sha256"] = s
T.K.yazilar = lambda: YAZI
LID = {c: M.ILANLAR[c]["ilan"] for c in HEPSI}
CIFT = {v: k for k, v in LID.items()}
DRIVE = dict(kapali=(), yazilan=[])


def _rclone(k, **_):
    assert k[:2] == ["rclone", "copyto"] and Path(k[2]).is_file() and re.fullmatch(r"gdrive:sahte/(DURUM/[A-Z_]+/DURUM|POSTER/\d{10})\.json", k[3]), k
    kapali = any(x in k[3] for x in DRIVE["kapali"])
    if not kapali:
        DRIVE["yazilan"].append(k[3])
    return type("R", (), dict(returncode=int(kapali)))


F.subprocess.run = _rclone


class Yanit:
    def __init__(self, j, kota, kod=200):
        self.j, self.status_code, self.text, self.headers = j, kod, json.dumps(j)[:300], {"x-remaining-today": str(kota)}

    def json(self):
        return copy.deepcopy(self.j)


class Token:
    api_key_header, access_token = "k", "t"

    def __init__(self, *a):
        pass

    def needs_refresh(self):
        return False


class Sahte:
    """kod: siradaki yuklemelerin (http kodu, islendi) listesi, 0 = kopma. bozan(S, lid): yukleme aninda yan etki. bayat: yuklemeden sonra bu kadar okuma eski galeriyi gosterir."""
    def __init__(self, kota=5000, kod=(), bozan=None, bayat=0):
        self.kota, self.kod, self.bozan, self.bayat, self.no, self.kalan, self.eski = kota, list(kod), bozan, bayat, 90000, 0, None
        self.yazim, self.ilan, self.bag, self.yan, self.dir, self.toplu_boz = [], {}, {}, {}, Path(tempfile.mkdtemp()), None
        for n, c in enumerate(HEPSI, 1):
            oz = [M.ILANLAR[c]["gorsel"]["1"]["eski"]["sha256"], *T.TOPLU["gorsel_sha"][c][1:]]
            alt = [M.ILANLAR[c]["gorsel"]["1"]["eski"]["alt"]] + [f"alt {i} & y" for i in range(2, 15)]
            R = [dict(listing_image_id=n * 100 + i, rank=i, alt_text=html.escape(a), full_width=2000, full_height=2000) for i, a in enumerate(alt, 1)]
            self.ilan[LID[c]] = dict(listing_id=int(LID[c]), shop_id=1, state="active", title="t", description="d &amp; e", tags=["a"], quantity=999, views=1, updated_timestamp=1, price=dict(amount=3749, divisor=100), images=R)
            self.bag[LID[c]] = [dict(property_id=200, value_id=v, value="x", image_id=n * 100 + 8 + v) for v in range(1, 7)]
            y = self.dir / "poster" / f"{LID[c]}.json"
            y.parent.mkdir(exist_ok=True)
            y.write_text(json.dumps(dict(basladi="x", bizim={str(n * 100 + i): s for i, s in enumerate(oz, 1)}, bitti="x")), encoding="utf-8")
            for t in ("eski", "yeni"):
                y = self.dir / "medya" / t.upper() / f"{c}_01_KAPAK{'_HEDIYE' * (t == 'yeni')}.jpg"
                y.parent.mkdir(parents=True, exist_ok=True)
                y.write_bytes(ICERIK[c, t])

    def poster(self, c):
        return json.loads((self.dir / "poster" / f"{LID[c]}.json").read_text(encoding="utf-8"))

    def durum(self, c):
        return json.loads((self.dir / "durum" / c / "DURUM.json").read_text(encoding="utf-8"))

    def request(self, method, url, params=None, data=None, json=None, headers=None, timeout=None):
        yol = url.replace(E.API, "")
        self.kota -= 1
        if yol in ("/listings/batch", "/listings/batch/inventory"):
            assert method == "GET"
            R = [copy.deepcopy(self.ilan[i]) for i in params["listing_ids"].split(",")]
            if yol.endswith("inventory"):
                return Yanit(dict(results=[dict(listing_id=x["listing_id"], inventory=dict(products=[1])) for x in R]), self.kota)
            if self.toplu_boz:
                self.toplu_boz(R)
            return Yanit(dict(results=R), self.kota)
        lid, son = re.search(r"/listings/(\d+)", yol)[1], yol.split("/")[-1]
        if method == "GET":
            if yol == f"/listings/{lid}":
                if self.kalan and self.eski[0] == lid:
                    self.kalan -= 1
                    return Yanit(self.eski[1], self.kota)
                return Yanit(self.ilan[lid], self.kota)
            if son in getattr(self, "kapali", ()):
                return Yanit(dict(error="x"), self.kota, 500)
            if son == "variation-images":
                return Yanit(dict(results=self.bag[lid]), self.kota)
            assert son in ("personalization", "properties", "inventory", "files", "videos"), yol
            return Yanit(self.yan.setdefault((lid, son), dict(results=[1])), self.kota)
        raise AssertionError(f"beklenmeyen yazim {method} {yol}")      # renk bagi 9-14. gorsellerde: kapak degisince yazilmaz

    def post(self, url, files=None, data=None, headers=None, timeout=None):
        yol = url.replace(E.API, "")
        self.kota -= 1
        lid = re.search(r"/listings/(\d+)", yol)[1]
        assert yol == f"/shops/1/listings/{lid}/images" and list(files) == ["image"] and set(data) == {"rank", "overwrite", "alt_text"} and (data["rank"], data["overwrite"]) == ("1", "true")
        ic = files["image"][1].read()
        self.yazim.append((CIFT[lid], data["alt_text"], ic))
        kod, isle = self.kod.pop(0) if self.kod else (201, True)
        self.no += 1
        if isle:
            self.eski, self.kalan = (lid, copy.deepcopy(self.ilan[lid])), self.bayat
            self.ilan[lid]["images"][0] = dict(listing_image_id=self.no, rank=1, alt_text=html.escape(data["alt_text"]), full_width=2000, full_height=2000, ic=ic.decode())
        if self.bozan:
            self.bozan(self, lid)
        if kod == 0:
            raise KOPUK
        return Yanit(dict(listing_image_id=self.no) if kod < 300 else dict(error="x"), self.kota, kod)


def kos(S, mod="yaz", cift="tek", confirm=None, hedef="yeni"):
    E.requests.request, E.requests.post, E.TokenStore, S.out = S.request, S.post, Token, Path(tempfile.mkdtemp())
    try:
        return M.main(["--mod", mod, "--cift", cift, "--hedef", hedef, "--confirm", M.CONFIRM.get(mod, "") if confirm is None else confirm, "--medya", str(S.dir / "medya"), "--durum", str(S.dir / "durum"),
                       "--uzak", "gdrive:sahte/DURUM", "--poster", str(S.dir / "poster"), "--poster-uzak", "gdrive:sahte/POSTER", "--out", str(S.out)])
    except SystemExit as e:
        return str(e.code)


def tamam(S, c, t):
    """Kapak t halinde; 13 gorsel, renk bagi ilk halinde; poster kaydi canli numarayi dogru dosyaya baglar; yarim is yok."""
    n, R, d = (HEPSI.index(c) + 1) * 100, S.ilan[LID[c]]["images"], S.durum(c) if (S.dir / "durum" / c / "DURUM.json").is_file() else {}
    g = M.ILANLAR[c]["gorsel"]["1"][t]
    return (html.unescape(R[0]["alt_text"]) == g["alt"] and R[0].get("ic", ICERIK[c, "eski"].decode()) == ICERIK[c, t].decode() and [x["listing_image_id"] for x in R[1:]] == [n + i for i in range(2, 15)]
            and [x["image_id"] for x in S.bag[LID[c]]] == [n + 8 + v for v in range(1, 7)] and S.poster(c)["bizim"].get(str(R[0]["listing_image_id"])) == g["sha256"] and S.poster(c)["bitti"] == "x" and not {"suren", "taban"} & set(d))


# ---------------------------------------------------------------- olagan yol
S = Sahte()
r, n0 = kos(S, "kuru", "hepsi"), 5000 - S.kota
kontrol("kuru: yazim yok, her ilana yedek, plan", r == 0 and not S.yazim and all((S.out / c / "ILK.json").is_file() for c in HEPSI) and set(json.loads((S.out / "PLAN.json").read_text())["kapak"].values()) == {"eski"} and not DRIVE["yazilan"], r)
kontrol("yanlis onay sozu", durdu(kos(S, confirm="KAPAK_HEDIYE_GERI"), "--confirm KAPAK_HEDIYE_YAZ") and durdu(kos(S, "geri", confirm=""), "--confirm KAPAK_HEDIYE_GERI") and not S.yazim)
kontrol("tek ilandan once kalan yazilmaz", durdu(kos(S, cift="kalan"), "once tek ilan") and durdu(kos(S, cift="hepsi"), "once tek ilan") and not S.yazim)
k0 = S.kota
r = kos(S)
kontrol("yaz tek: yalniz Kova-Terazi, dogru icerik ve alt metin", r == 0 and tamam(S, M.TEK, "yeni") and S.yazim == [(M.TEK, M.ILANLAR[M.TEK]["gorsel"]["1"]["yeni"]["alt"], ICERIK[M.TEK, "yeni"])] and all(tamam(S, c, "eski") for c in M.sec("kalan")), r)
n1 = k0 - S.kota
kontrol("... kayitlar Drive'a da yazildi, yedek dosyalari", {f"gdrive:sahte/DURUM/{M.TEK}/DURUM.json", f"gdrive:sahte/POSTER/{LID[M.TEK]}.json"} <= set(DRIVE["yazilan"]) and all((S.out / M.TEK / x).is_file() for x in ("ONCE.json", "SONRA.json", "POSTER_KAYDI_ONCE.json", "eski/1.jpg")))
k0 = S.kota
kontrol("... ikinci kosu yazmaz, yalniz bir tekil okuma", kos(S) == 0 and len(S.yazim) == 1 and k0 - S.kota == 1)
k0 = S.kota
r = kos(S, cift="kalan")
n17 = k0 - S.kota
kontrol("yaz kalan: otekiler, her biri bir kez", r == 0 and all(tamam(S, c, "yeni") for c in HEPSI) and [x[0] for x in S.yazim[1:]] == M.sec("kalan"), r)
k0 = S.kota
kontrol("kontrol: yeni PASS, eski FAIL, yazim yok", kos(S, "kontrol", "hepsi") == 0 and (nk := k0 - S.kota) and durdu(kos(S, "kontrol", "hepsi", hedef="eski"), f"{N}/{N}") and len(S.yazim) == N)
kontrol("geri tek ilan, sonra hepsi, sonra yeniden yaz", kos(S, "geri", B_) == 0 and tamam(S, B_, "eski") and tamam(S, A_, "yeni") and kos(S, "geri", "hepsi") == 0 and all(tamam(S, c, "eski") for c in HEPSI)
        and kos(S, "kontrol", "hepsi", hedef="eski") == 0 and durdu(kos(S, cift="kalan"), "once tek ilan") and kos(S) == 0 and kos(S, cift="kalan") == 0 and all(tamam(S, c, "yeni") for c in HEPSI))
print(f"OLCUM sahte magazada istek: kuru hepsi {n0}, yaz tek {n1}, yaz kalan {n17}, kontrol {nk}; toplam {n0 + n1 + n17 + nk}")


# ---------------------------------------------------------------- on kontroller: hicbir sey yazilmaz
def bozuk(ad, soz, degis):
    S = Sahte()
    degis(S, S.ilan[LID[M.TEK]])
    r = kos(S)
    kontrol(f"on kontrol: {ad}", durdu(r, soz) and not S.yazim, r)


def poster_boz(S, f):
    y = S.dir / "poster" / f"{LID[M.TEK]}.json"
    d = json.loads(y.read_text())
    f(d)
    y.write_text(json.dumps(d))


bozuk("taslak", "yayindaki ilani degil", lambda S, L: L.update(state="draft"))
bozuk("elle degismis kapak", "yayindaki ozetle ayni degil", lambda S, L: L["images"][0].update(listing_image_id=9))
bozuk("elle degismis 7. gorsel", "[7]. gorsel", lambda S, L: L["images"][6].update(listing_image_id=9))
bozuk("elle degismis 2. gorsel", "[2]. gorsel", lambda S, L: L["images"][1].update(listing_image_id=9))
bozuk("yeni kapagin dosyasi baska ciftin adiyla", "baska adla", lambda S, L: (S.dir / "medya/YENI" / f"{M.TEK}_01_KAPAK_HEDIYE.jpg").rename(S.dir / "medya/YENI/YOK_YOK_01_KAPAK_HEDIYE.jpg"))
bozuk("elle degismis kapak alt metni", "alt metni beklenen", lambda S, L: L["images"][0].update(alt_text="baska"))
bozuk("eksik gorsel", "13 gorsel", lambda S, L: L["images"].pop())
bozuk("fazla gorsel", "15 gorsel", lambda S, L: L["images"].append(dict(L["images"][-1], rank=15, listing_image_id=8)))
bozuk("poster kaydinda kapak baska dosya", "yayindaki ozetle ayni degil", lambda S, L: poster_boz(S, lambda d: d["bizim"].update({str(L["images"][0]["listing_image_id"]): "0" * 64})))
bozuk("poster araci yarim", "yarim kalmis", lambda S, L: poster_boz(S, lambda d: d.update(suren=dict(sira=3, alt="x"))))
bozuk("poster kaydi yok", "kayit yok", lambda S, L: (S.dir / "poster" / f"{LID[M.TEK]}.json").unlink())
bozuk("yeni dosya bozuk", "gorsel dosyasi yok", lambda S, L: (S.dir / "medya/YENI" / f"{M.TEK}_01_KAPAK_HEDIYE.jpg").write_bytes(b"x"))
bozuk("eski dosya yok (geri donulemez)", "gorsel dosyasi yok", lambda S, L: (S.dir / "medya/ESKI" / f"{M.TEK}_01_KAPAK.jpg").unlink())
bozuk("canlidaki kapak 2000 px degil", "2000 px", lambda S, L: L["images"][0].update(full_width=1500))
bozuk("renk baglari bos okundu", "beklenen 6", lambda S, L: S.bag.update({LID[M.TEK]: []}))
S = Sahte(kota=M.ISTEK + E.KOTA_SINIRI)
r = kos(S)
kontrol("kota yetmezse yazmaz, cikis 1", r == 1 and not S.yazim, r)
S = Sahte()
kos(S)
S.ilan[LID[SON_]]["images"][0]["listing_image_id"] = 9
kontrol("gruptaki SON ilan sorunluysa ilkine de yazilmaz", durdu(kos(S, cift="kalan"), SON_) and len(S.yazim) == 1)
S = Sahte()
S.toplu_boz = lambda R: R[0]["images"][0].update(listing_image_id=9)
kontrol("kuru: toplu okuma bayatsa tekil okunur", kos(S, "kuru") == 0)
S.toplu_boz = None
asil = copy.deepcopy(S.ilan[LID[M.TEK]])
kos(S)
S.toplu_boz = lambda R: R.__setitem__(0, copy.deepcopy(asil))
kontrol("yazimdan sonra toplu okuma eski kapagi gosterse de kontrol ve ikinci yaz dogru", kos(S, "kontrol") == 0 and durdu(kos(S, "kontrol", hedef="eski"), "kapak yeni") and kos(S) == 0 and len(S.yazim) == 1)
asil = copy.deepcopy(S.ilan[LID[M.TEK]])
S.toplu_boz = None
kos(S, "geri")
S.toplu_boz = lambda R: R.__setitem__(0, copy.deepcopy(asil))
kontrol("geri'den sonra toplu okuma yeni kapagi gosterse de kontrol FAIL verir, yaz yazar", durdu(kos(S, "kontrol"), "kapak eski") and kos(S) == 0 and len(S.yazim) == 3 and tamam(S, M.TEK, "yeni"))
S = Sahte()
asil = copy.deepcopy(S.ilan[LID[M.TEK]])
S.ilan[LID[M.TEK]]["images"][0]["listing_image_id"] = 9
S.toplu_boz = lambda R: R.__setitem__(0, copy.deepcopy(asil))
kontrol("toplu okuma eskiyi gosterir, canli kapak elle degismis: yazilmaz", durdu(kos(S), "yayindaki ozetle ayni degil") and not S.yazim)

# ---------------------------------------------------------------- yarim isler
S = Sahte(kod=[(500, True)])
kontrol("5xx ama islenmis: PASS", kos(S) == 0 and tamam(S, M.TEK, "yeni"))
S = Sahte(kod=[(0, True)])
kontrol("cevap kopuk ama islenmis: geri okumayla PASS", kos(S) == 0 and tamam(S, M.TEK, "yeni"))
S = Sahte(bayat=2)
kontrol("bayat okuma beklenir", kos(S) == 0 and tamam(S, M.TEK, "yeni"))
S = Sahte(bayat=99)
r = kos(S)
S.kalan = S.bayat = 0
kontrol("yukleme sorunsuz ama geri okuma hep bayat: DUR, is yarim kalir; sonraki kosu tamamlar", durdu(r, "sorunsuz, numara") and "suren" in S.durum(M.TEK) and kos(S) == 0 and tamam(S, M.TEK, "yeni"), r)
S = Sahte(kod=[(400, False)] * 3)
r = kos(S)
kontrol("kesin ret: DUR, eski kapak durur; sonraki kosu tamamlar", durdu(r, "beklendigi gibi degismedi") and "suren" not in S.durum(M.TEK) and json.loads((S.out / "RAPOR.json").read_text())[M.TEK].startswith("DURDU") and kos(S) == 0 and tamam(S, M.TEK, "yeni"))
for son, t in (("yaz", "yeni"), ("geri", "eski")):
    S = Sahte(kod=[(500, True), (400, False), (400, False)], bayat=99)
    r = kos(S)
    S.kalan = S.bayat = 0
    kontrol(f"once islenmis 5xx, sonra ret, okuma bayat: is yarim kalir, {son} toparlar", durdu(r, "beklendigi gibi degismedi") and len(S.yazim) == 3 and "suren" in S.durum(M.TEK) and kos(S, son) == 0 and tamam(S, M.TEK, t), r)
    S = Sahte(kod=[(0, True)], bayat=99)
    r = kos(S)
    S.kalan = S.bayat = 0
    kontrol(f"islenmis ama gorunmemis: DUR, kayitsiz numara poster kaydina girmez; sonra {son}", durdu(r, "beklendigi gibi degismedi") and len(S.poster(M.TEK)["bizim"]) == 14 and "suren" in S.durum(M.TEK) and durdu(kos(S, "kontrol"), "yarim")
            and kos(S, son) == 0 and tamam(S, M.TEK, t))
S = Sahte(bozan=lambda S, l: setattr(S, "kapali", ("videos",)))
r = kos(S)
S.kapali, S.bozan = (), None
kontrol("kapak yazildi ama son okuma yapilamadi: DUR; sonraki kosu yazmadan tam okur ve kapatir", durdu(r, "okunamadi") and "taban" in S.durum(M.TEK) and durdu(kos(S, cift="kalan"), "once tek ilan") and kos(S) == 0 and tamam(S, M.TEK, "yeni") and len(S.yazim) == 1
        and (S.out / M.TEK / "SONRA.json").is_file(), r)
S = Sahte()
S.ilan[LID[M.TEK]]["images"][0]["alt_text"] = "baska"
kontrol("kontrol modu bozuk alt metni gorur", durdu(kos(S, "kontrol", hedef="eski"), "alt metni"))
S = Sahte(kod=[(0, True)], bayat=99)
kos(S)
S.kalan = S.bayat = 0
kontrol("tek yarimken kalan yazilmaz", durdu(kos(S, cift="kalan"), "once tek ilan"))
S = Sahte()
kos(S)
S.kod = [(201, True)] * 3 + [(400, False)] * 3
r = kos(S, cift="kalan")
K_ = M.sec("kalan")
kontrol("4. ilanda ret: ilk 3 tamam, sonrasi dokunulmamis; sonraki kosu yalniz kalanlari yazar", durdu(r, "1. gorsel") and all(tamam(S, c, "yeni") for c in K_[:3]) and all(tamam(S, c, "eski") for c in K_[4:]) and (n := len(S.yazim)) and kos(S, cift="kalan") == 0
        and [x[0] for x in S.yazim[n:]] == K_[3:] and all(tamam(S, c, "yeni") for c in HEPSI))
S = Sahte()
kos(S)
S.kota = 2 + 5 * 20 + M.ISTEK
r = kos(S, cift="kalan")
n = len(S.yazim)
S.kota = 5000
kontrol("kota yarida biterse yarim ilan yok, sonra surer", r == 1 and 1 < n < N and not any({"suren", "taban"} & set(S.durum(c)) for c in HEPSI) and kos(S, cift="kalan") == 0 and len(S.yazim) == N and all(tamam(S, c, "yeni") for c in HEPSI), (r, n))
S = Sahte()
DRIVE["kapali"] = ("DURUM/",)
r = kos(S)
DRIVE["kapali"] = ()
kontrol("kendi kaydi Drive'a yazilamazsa Etsy'ye yazilmaz", durdu(r, "kayit Drive'a yazilamadi") and not S.yazim, r)
S = Sahte()
DRIVE["kapali"] = ("POSTER/",)
r = kos(S)
DRIVE["kapali"] = ()
kontrol("poster kaydi Drive'a yazilamazsa yerel kayit durur (is akisi sonda yeniden dener)", r == 0 and tamam(S, M.TEK, "yeni"))
b = S.poster(M.TEK)
b["bizim"].pop(str(S.ilan[LID[M.TEK]]["images"][0]["listing_image_id"]))
(S.dir / "poster" / f"{LID[M.TEK]}.json").write_text(json.dumps(b))
n = len(S.yazim)
kontrol("... hic yazilamadiysa sonraki yaz kaydi tamamlar, Etsy'ye yazmaz", kos(S) == 0 and tamam(S, M.TEK, "yeni") and len(S.yazim) == n)

for ad, f, soz in (("baslik", lambda S, l: S.ilan[l].update(title="baska"), "ilan.title"), ("aciklama", lambda S, l: S.ilan[l].update(description="baska"), "aciklama"), ("etiket", lambda S, l: S.ilan[l].update(tags=["b"]), "ilan.tags"),
                   ("fiyat", lambda S, l: S.yan.update({(l, "inventory"): dict(results=[2])}), "envanter"), ("film", lambda S, l: S.yan.update({(l, "videos"): dict(results=[])}), "film"),
                   ("5. gorselin alt metni", lambda S, l: S.ilan[l]["images"][4].update(alt_text="baska"), "oteki gorseller"), ("kutular", lambda S, l: S.yan.update({(l, "personalization"): dict(results=[3])}), "kutu")):
    S = Sahte(bozan=f)
    r = kos(S)
    kontrol(f"yazim sirasinda {ad} degisirse FAIL, kapak kaydi yine dogru", durdu(r, soz) and S.poster(M.TEK)["bizim"].get(str(S.ilan[LID[M.TEK]]["images"][0]["listing_image_id"])) == M.ILANLAR[M.TEK]["gorsel"]["1"]["yeni"]["sha256"], r)
S = Sahte(bozan=lambda S, l: S.ilan[l]["images"][4].update(listing_image_id=77))
kontrol("yazim sirasinda baska gorsel degisirse DUR", durdu(kos(S), "1. gorsel") and len(S.yazim) == 1)
api = G.Istemci(Token())
for m, yol in (("PATCH", "/shops/1/listings/4570113157"), ("DELETE", "/shops/1/listings/4570113157/images/1"), ("PUT", "/listings/4570113157/inventory")):
    kontrol(f"istemci baska yazimi reddeder: {m} {yol.split('/')[-1]}", durdu(dene(lambda: api._call(m, yol, data={"title": "x"})), "YASAK"))      # noqa: B023

# ---------------------------------------------------------------- plan esitleme (gercek plan, gecici kopya)
SAHTE = copy.deepcopy(M.ILANLAR)
M.ILANLAR.update(copy.deepcopy(GERCEK))
asil = Path(T.__file__).with_name("cift_poster_toplu.json")
y = Path(tempfile.mkdtemp(), "p.json")
shutil.copyfile(asil, y)
once = "yeni" if T.TOPLU["hediye_kapak"] else "eski"
if once == "yeni":                                       # depo zaten esitlenmisse deneme eski halden baslar
    M.plan_esitle(list(T.TOPLU["hediye_kapak"]), "eski", y)
bas_ = y.read_bytes()
M.plan_esitle([M.TEK], "yeni", y)
M.plan_esitle(M.sec("kalan"), "yeni", y)
d, e = json.loads(y.read_text(encoding="utf-8")), json.loads(bas_)
eski_t = copy.deepcopy(T.TOPLU)
T.TOPLU.clear()
T.TOPLU.update(d)
kontrol("esitle: ciftlerin 1. gorseli yeni ozet + alt metin, baska hicbir sey degismez", all((g[0]["sha256"], g[0]["alt"]) == (M.ILANLAR[c]["gorsel"]["1"]["yeni"]["sha256"], M.ILANLAR[c]["gorsel"]["1"]["yeni"]["alt"]) for c in HEPSI for g in [T.plan_kur(c)["gorseller"]])
        and all(d["gorsel_sha"][c][1:] == e["gorsel_sha"][c][1:] and (c in HEPSI or d["gorsel_sha"][c] == e["gorsel_sha"][c]) for c in d["gorsel_sha"]) and {k: v for k, v in d.items() if k not in ("gorsel_sha", "hediye_kapak")} == {k: v for k, v in e.items() if k not in ("gorsel_sha", "hediye_kapak")})
CAG = []
GR.T, GR.ac, GR.kopya = T, lambda *a: None, lambda *a: None
GR.subprocess = type("P", (), dict(run=staticmethod(lambda k, **q: CAG.append(k))))
GRUP = max((g for g, v in T.TOPLU["gruplar"].items() if all(T.TOPLU["yedek"].get(T.ILANLAR[c]["listing_id"], {}).get("sha256") for c in v)), key=lambda g: sum(c in HEPSI for c in T.TOPLU["gruplar"][g]))
GRUP1 = T.TOPLU["gruplar"][GRUP]
GR.main(["--mod", "kontrol", "--grup", GRUP, "--uzak", "gdrive:ASTROLOVE/TEMP/CIFT_POSTER"])
kontrol("esitleden sonra poster araci yeni kapagi YENI klasorunden alir (yalniz hediyeli cift)", [k[2:4] for k in CAG] == [[f"gdrive:ASTROLOVE/TEMP/KAPAK_HEDIYE/{M.PLAN['yeni_klasor']}/{c}_01_KAPAK_HEDIYE.jpg", f"_medya/{c}/01_KAPAK.jpg"] for c in GRUP1 if c in HEPSI] and 0 < len(CAG) < len(GRUP1), CAG)
kontrol("plan kurma: esitlenmis planla durur", durdu(dene(M.plan_kur, "yok", "YENI", False, y), "once --mod esitle"))
T.TOPLU.clear()
T.TOPLU.update(e)                                        # esitlenmemis hal: liste degisince plan yeniden kurulur
kl = Path(tempfile.mkdtemp())
YENI_L = [M.TEK, *(c for c in T.TOPLU["gorsel_sha"] if c not in HEPSI)][:3]
for c in YENI_L:
    (kl / f"{c}_01_KAPAK_HEDIYE.jpg").write_bytes(c.encode())
SATIR = [dict(cift=c, ilan=T.ILANLAR[c]["listing_id"], yazi="PERSONALIZED GIFT", sha256=hashlib.sha256(c.encode()).hexdigest(), yayindaki_sha256=T.TOPLU["gorsel_sha"][c][0], alt_eski=q, alt_yeni=q + ", with the words Personalized Gift below the poster") for c in YENI_L for q in [T.plan_kur(c)["gorseller"][0]["alt"]]]


def plan_dene(satir, klasor="YENI_2", kesin=True, canlida_yok=True):
    (kl / "LISTE.json").write_text(json.dumps(satir), encoding="utf-8")
    return dene(M.plan_kur, str(kl / "LISTE.json"), klasor, kesin, kl / "plan.json", canlida_yok)


kontrol("plan kurma durur: cikan cift canlida yazili olabilir; plan yazilmaz", durdu(plan_dene(SATIR, canlida_yok=False), "--canlida-yok") and not (kl / "plan.json").exists())
plan_dene(SATIR)
yp = json.loads((kl / "plan.json").read_text(encoding="utf-8"))
kontrol("plan kurma: listeye giren yeni ciftler, yazi, klasor ve kesin isareti plana gecer", sorted(yp["ilanlar"]) == sorted(YENI_L) and (yp["yeni_klasor"], yp["liste_kesin"], yp["tek"]) == ("YENI_2", True, M.TEK) and all(
    (x["ilan"], x["yazi"], g["eski"], g["yeni"]) == (T.ILANLAR[c]["listing_id"], "PERSONALIZED GIFT", dict(sha256=q["sha256"], alt=q["alt"]), dict(sha256=hashlib.sha256(c.encode()).hexdigest(), alt=q["alt"] + ", with the words Personalized Gift below the poster"))
    for c, x in yp["ilanlar"].items() for g, q in [(x["gorsel"]["1"], T.plan_kur(c)["gorseller"][0])]))
for ad, satir, soz in (("baska ilan no", [dict(SATIR[0], ilan="1")], "ayni degil"), ("dosya ozeti", [dict(SATIR[0], sha256="0")], "ayni degil"), ("yayindaki ozet", [dict(SATIR[0], yayindaki_sha256="0")], "ayni degil"),
                       ("iki kez", [SATIR[0]] * 2, "iki kez"), ("bos yazi", [dict(SATIR[0], yazi="")], "beklenen bicimde"), ("yazi alt metinle ayni degil", [dict(SATIR[0], yazi="WEDDING GIFT")], "beklenen bicimde"),
                       ("sonda bosluk", [dict(SATIR[0], yazi="GIFT ", alt_yeni=SATIR[0]["alt_eski"] + ", with the words Gift  below the poster")], "beklenen bicimde"), ("alt metin yok", [{k: v for k, v in SATIR[0].items() if k != "alt_yeni"}], "beklenen bicimde"),
                       ("eski alt metin", [dict(SATIR[0], alt_eski="x")], "beklenen bicimde"), ("deneme ilani yok", SATIR[1:], "listede yok")):
    kontrol(f"plan kurma durur: {ad}", durdu(plan_dene(satir), soz))
kontrol("plan kurma durur: klasor adi", all(durdu(plan_dene(SATIR, k), "YENI ile") for k in ("ESKI", "", "YENI\u00e7", "YENI/x")))
SATIR2 = [dict(x, sha256=hashlib.sha256(b"baska").hexdigest()) if x["cift"] == M.TEK else x for x in SATIR]
(kl / f"{M.TEK}_01_KAPAK_HEDIYE.jpg").write_bytes(b"baska")
_i = copy.deepcopy(M.ILANLAR)
M.ILANLAR.clear()
M.ILANLAR.update(yp["ilanlar"])
kontrol("plan kurma durur: kapagi degisen cift; ayni liste --canlida-yok istemez", durdu(plan_dene(SATIR2, canlida_yok=False), "--canlida-yok") and [(kl / f"{M.TEK}_01_KAPAK_HEDIYE.jpg").write_bytes(M.TEK.encode()), plan_dene(SATIR, canlida_yok=False)][1] is None)
kontrol("plan kurma durur: yalniz cikan cift", durdu(plan_dene(SATIR[:-1], canlida_yok=False), "--canlida-yok"))
kontrol("plan kurma: aciklama yeni listeyi anlatir", yp["aciklama"].startswith(f"{len(YENI_L)} cift ") and f"{kl.resolve().name}/LISTE.json" in yp["aciklama"], yp["aciklama"])
M.ILANLAR.clear()
M.ILANLAR.update(_i)
T.TOPLU.clear()
T.TOPLU.update(eski_t)
M.plan_esitle(HEPSI, "eski", y)
_z = M.ILANLAR[M.TEK]["gorsel"]["1"]["eski"]["sha256"]
M.ILANLAR[M.TEK]["gorsel"]["1"]["eski"]["sha256"] = "0" * 64
kontrol("esitle: planda olmayan ozette DUR", durdu(dene(M.plan_esitle, [M.TEK], "yeni", y), "bir kez yok"))
M.ILANLAR[M.TEK]["gorsel"]["1"]["eski"]["sha256"] = _z
kontrol("esitle geri: dosya bayt bayt ilk hali", y.read_bytes() == bas_)

# ---------------------------------------------------------------- is akisi
Y = (KOK / ".github/workflows/kapak-hediye.yml").read_text(encoding="utf-8")
W = "(inputs.mod == 'yaz' && inputs.confirm == 'KAPAK_HEDIYE_YAZ') || (inputs.mod == 'geri' && inputs.confirm == 'KAPAK_HEDIYE_GERI')"
kontrol("is akisi: onay kapisi sablonu birebir, once kilit sonra token ve kayitlar", EK.kapili_if(W) in Y and EK.onay_sonucu_metni(W) in Y and "environment: serdar-yayin" in Y and Y.index('"$YENI" ESKI; do rclone copy') < Y.index("kilit_bekle.py") < Y.index("ETSY_TOKEN.json\" _work") < Y.index("_work/poster --include"))
yaml_ = __import__("yaml").safe_load(Y)
adim = {a.get("name", "").split(" (")[0]: a["run"] for a in yaml_["jobs"]["kapak-hediye"]["steps"] if "run" in a}


def kabuk(metin, env, e=True):
    return subprocess.Popen(["bash", *(["-e"] if e else []), "-c", metin], env={"PATH": os.environ["PATH"], "HOME": env.get("HOME", "/nonexistent"), **env}, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, cwd=env.get("CWD"))


BEK = []
for env, bek in ((dict(MOD="kuru", CIFT="hepsi", YON="yeni"), 0), (dict(MOD="kontrol", CIFT="tek", YON="eski"), 0), (dict(MOD="yaz", CIFT="tek", YON="yeni", REF="refs/heads/main", CONFIRM="KAPAK_HEDIYE_YAZ"), 0), (dict(MOD="geri", CIFT=f"{A_},{B_}", YON="yeni", REF="refs/heads/main", CONFIRM="KAPAK_HEDIYE_GERI"), 0),
                 (dict(MOD="yaz", CIFT="tek", YON="yeni", REF="refs/heads/x", CONFIRM="KAPAK_HEDIYE_YAZ"), 1), (dict(MOD="yaz", CIFT="tek", YON="yeni", REF="refs/heads/main", CONFIRM="KAPAK_HEDIYE_GERI"), 1), (dict(MOD="yaz", CIFT="tek", YON="yeni", REF="refs/heads/main", CONFIRM=""), 1),
                 (dict(MOD="kuru", CIFT="tek; ls", YON="yeni"), 1), (dict(MOD="kuru", CIFT="", YON="yeni"), 1), (dict(MOD="sil", CIFT="tek", YON="yeni"), 1), (dict(MOD="kontrol", CIFT="tek", YON="x"), 1)):
    BEK.append((env, bek, kabuk(adim["Girdi kapisi"], dict(dict(REF="", CONFIRM=""), **env))))
kontrol("is akisi: girdi kapisi 4 gecer, 7 durur", not [(e, p.returncode) for e, b, p in BEK if (p.communicate(), p.returncode)[1] != b])
SON, P_ = adim["Kayit + token geri yaz + cikti Drive'a"], []
for mod, bozuk_, bek, kopya in (("yaz", "", 0, 2), ("yaz", "CIFT_POSTER", 1, 2), ("kuru", "", 0, 0)):      # sahte rclone: kaydi yazar, istenen hedefte hata verir
    k = Path(tempfile.mkdtemp())
    (k / "bin").mkdir()
    (k / "bin/rclone").write_text(f'#!/bin/bash\necho "$@" >> {k}/log\n[ -n "{bozuk_}" ] && [[ "$4 $3" == *"{bozuk_}"* ]] && exit 1\nexit 0\n')
    (k / "bin/sleep").write_text("#!/bin/bash\n")
    for x in ("rclone", "sleep"):
        (k / "bin" / x).chmod(0o755)
    for x in ("_work/durum/A_B", "_work/poster"):
        (k / x).mkdir(parents=True)
    (k / "_work/durum/A_B/DURUM.json").write_text("{}")
    P_.append((k, bek, kopya, kabuk(SON, dict(PATH=f"{k}/bin:{os.environ['PATH']}", HOME=str(k), CWD=str(k), MOD=mod, HEDEF="gdrive:H", POSTER="gdrive:CIFT_POSTER/DURUM", GITHUB_RUN_ID="1", GITHUB_RUN_ATTEMPT="1"))))
sonuc = [((p.communicate(), p.returncode)[1] == b, len({s for s in ((k / "log").read_text() if (k / "log").is_file() else "").splitlines() if "DURUM" in s}) == n) for k, b, n, p in P_]
kontrol("is akisi: son adim iki kaydi da yazar; poster kaydi yazilamazsa kosu kirmizi; kuru hicbir kayit yazmaz", all(a and b for a, b in sonuc), sonuc)
print(f"{'FAIL' if HATA else 'PASS'}: {len(HATA)} hata")
sys.exit(1 if HATA else 0)
