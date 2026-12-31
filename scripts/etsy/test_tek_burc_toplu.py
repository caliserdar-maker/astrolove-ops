#!/usr/bin/env python3
"""tek_burc_toplu testi: ag KAPALI; sahte Etsy test_tek_burc_ilan.py'den alinir (tek kaynak), 22 ilana genisletilir.
Kullanim: python3 scripts/etsy/test_tek_burc_toplu.py"""
import copy
import hashlib
import html
import json
import os
import re
import sys
import tempfile
import zipfile
from pathlib import Path

D = Path(__file__).resolve().parent
sys.path[:0] = [str(D), str(D.parents[0] / "siparis_yeni")]
import tek_burc_toplu as T  # noqa: E402
import tek_burc_girdi as GI  # noqa: E402

M, E, TOPLU = T.M, T.E, T.TOPLU
ASIL, A_AYAR = copy.deepcopy(TOPLU), T.AYAR
HEPSI, PILOT, KALAN = (TOPLU["gruplar"][k] for k in ("hepsi", "pilot", "kalan"))

# --- sahte goruntuler (gercekleri depoda yok): ozet degisir, gorsel yazisi kaydi asil dosyadan tasinir
import ilan_kapisi as K  # noqa: E402
YAZI, MEDYA = K.yazilar(), tempfile.mkdtemp()
YENI_YAZI = {}
for no_, p_ in TOPLU["ilanlar"].items():
    b_, t_ = T.TABLO[no_]
    Path(MEDYA, b_, t_).mkdir(parents=True)
    for g_ in p_["gorseller"]:
        c_ = f"goruntu {g_['sha256']}".encode()
        YENI_YAZI[hashlib.sha256(c_).hexdigest()] = YAZI.get(g_["sha256"])
        Path(MEDYA, b_, t_, g_["dosya"]).write_bytes(c_)
        g_["sha256"] = hashlib.sha256(c_).hexdigest()
K.yazilar = lambda: YENI_YAZI

T.sec(T.plan_kur(HEPSI[0]))                                 # sahte Etsy'nin ilk kurulumu icin
M.PLAN = {"ilanlar": {t: T.plan_kur(HEPSI[i]) for i, t in enumerate(("poster", "dijital"))}}
M.ILANLAR = {t: HEPSI[i] for i, t in enumerate(("poster", "dijital"))}
kaynak = (D / "test_tek_burc_ilan.py").read_text(encoding="utf-8").split("\n# --- plan\n")[0]
S = {"__file__": str(D / "test_tek_burc_ilan.py"), "__name__": "sahte"}
exec(compile(kaynak, "test_tek_burc_ilan.py", "exec"), S)
Ilan, Yanit, Token, HATA, kontrol, hal = (S[k] for k in ("Ilan", "Yanit", "Token", "HATA", "kontrol", "hal"))
for no_, p_ in TOPLU["ilanlar"].items():                    # tabani kuran kod plan dosyalarini kendi sahtesiyle degistirmis olabilir
    for g_ in p_["gorseller"]:
        g_["sha256"] = hashlib.sha256(Path(MEDYA, *T.TABLO[no_], g_["dosya"]).read_bytes()).hexdigest()


def ilan(no, boy24=True, malzeme=None):
    burc, t = T.TABLO[no]
    S["NO"][t] = int(no)
    x = Ilan(t, 13)
    x.burc = burc
    x.L["title"] = f"{burc.capitalize()} Zodiac {'Poster' if t == 'poster' else 'Printable'}"
    x.L.update(processing_min=5, processing_max=10) if t == "poster" else None
    x.L["tags"] = [f"{burc.lower()} gift", "zodiac art"]
    for p in x.inv["products"]:
        p["offerings"][0]["is_enabled"] = True
    if not boy24:
        x.inv["products"] = [p for p in x.inv["products"] if html.unescape((p["property_values"] or [dict(values=[""])])[0]["values"][0]) != TOPLU["kaldir_boy"]]
    if malzeme:
        x.L["materials"] = malzeme
    return x


class Cok(S["Sahte"]):
    """22 ilanlik magaza + toplu okuma uclari + istek sayaci."""
    def __init__(self, kota=5000, **k):
        super().__init__(kota=kota)
        self.i = {no: ilan(no, **k) for no in HEPSI}
        self.sayi, self.govde = {}, []

    def _say(self, no, ne):
        self.sayi.setdefault(no, {"oku": 0, "yaz": 0})[ne] += 1
        self.kota -= 1

    def request(self, method, url, params=None, data=None, json=None, headers=None, timeout=None):
        yol = url.replace(E.API, "").split("?")[0]
        if yol in ("/listings/batch", "/listings/batch/inventory"):
            assert method == "GET"
            self._say("toplu", "oku")
            L = [self.i[n] for n in params["listing_ids"].split(",")]
            if yol.endswith("inventory"):
                return Yanit(dict(results=[dict(listing_id=x.no, inventory=x.inv) for x in L]), self.kota)
            return Yanit(dict(results=[dict(x.L, images=x.galeri(), videos=x.film, translations=x.cev, personalization=dict(personalization_questions=x.soru)) for x in L]), self.kota)
        self._say(re.search(r"/listings/(\d+)", yol)[1], "oku" if method == "GET" else "yaz")
        if method != "GET":
            self.govde.append((method, yol, set(data or {}) | set(json or {}) | set(params or {})))
        return super().request(method, url, params=params, data=data, json=json, headers=headers, timeout=timeout)

    def post(self, url, **k):
        self._say(re.search(r"/listings/(\d+)", url)[1], "yaz")
        self.govde.append(("POST", url.replace(E.API, ""), set(k.get("data") or {})))
        return super().post(url, **k)


UZAK, ISTE = "gdrive:sahte/DURUM", {}


def _rclone(k, **_):
    assert k[:2] == ["rclone", "copyto"] and k[3].startswith(UZAK + "/")
    ISTE[k[3]] = json.loads(Path(k[2]).read_text())
    return type("R", (), dict(returncode=0))


M.durum_kaydet.__globals__["subprocess"].run = _rclone


KOVA = [n for n in ASIL["ilanlar"] if T.TABLO[n][0] == "AQUARIUS"]


def ayar(acik, kova=None):
    T.AYAR = Path(tempfile.mkdtemp(), "a.json")
    T.AYAR.write_text(json.dumps({"tek_burc_bos_yazisiz": acik, "tek_burc_kova_buyuk": [n for n in KOVA if n in acik] if kova is None else kova}))


def kos(s, mod, d, grup="hepsi", ilan="", confirm=None, hedef="yeni", medya=None, asama=None):
    TOPLU["yazim_asamasi"] = asama or ("pilot" if grup == "pilot" else "kalan")      # gercekte ayri commit; plandaki hali test_girdi sinar
    E.requests.request, E.requests.post, M.requests.get, E.TokenStore = s.request, s.post, s.get, Token
    if mod == "yaz" and grup == "pilot" and json.loads(T.AYAR.read_text())["tek_burc_bos_yazisiz"] == HEPSI:
        ayar(PILOT)                                       # gercek siradaki gibi: pilot yazilirken yalniz pilotun anahtari acik
    M.indir.__globals__["requests"].get = s.get
    try:
        return T.main(["--mod", mod, "--grup", grup, "--ilan", ilan, "--hedef", hedef, "--out", str(Path(d, "out")), "--durum", str(Path(d, "DURUM")), "--durum-uzak", UZAK, "--medya", medya or MEDYA,
                       "--yedek", str(Path(d, "yedek")), "--confirm", T.ONAY.get(mod, "") if confirm is None else confirm])
    except SystemExit as e:
        return str(e.code)


def kur(boz=None, **k):
    s, d = Cok(**k), tempfile.mkdtemp()
    if boz:
        boz(s)
    r = kos(s, "yedek", d)
    assert r == 0 and not s.yazim, r
    for no in HEPSI:
        t = T.TABLO[no][1]
        TOPLU["yedek"][no] = dict(kosu="1_1", sha256=json.loads(Path(d, "out", no, f"OZET_{t}.json").read_text())["ilan_sha256"])
        Path(d, "yedek").mkdir(exist_ok=True)
        Path(d, "out", no, "YEDEK").rename(Path(d, "yedek", no))
    ayar(HEPSI)
    return s, d


def yeni_mi(s, no):
    """Alti kalem + degismeyenler, musterinin gordugu halden."""
    x, p, e = s.i[no], T.plan_kur(no), hal(ilan(no))
    h = hal(x)
    poster = x.ad == "poster"
    return (h["metin"] == p["aciklama"] and h["malzeme"] == p["malzeme"] and (h["baslik"], h["etiket"], h["film"]) == (e["baslik"], e["etiket"], [] if TOPLU["film_sil"] else e["film"])
            and h["galeri"] == [(g["alt"], Path(MEDYA, x.burc, x.ad, g["dosya"]).read_bytes()) for g in p["gorseller"]]
            and [(q[2], q[3]) for q in h["soru"]] == [(11, p["kutular"]["Name (Optional)"]["yonerge"]), (35, p["kutular"]["Optional Birth Date or Short Note"]["yonerge"]), (None, "")]
            and [v[:2] + v[3:] for v in h["secenek"]] == [v[:2] + v[3:] for v in e["secenek"] if v[0][:1] != (TOPLU["kaldir_boy"],)]
            and h["bag"] == ({x.kim[(200, g["renk"])]: g["alt"] for g in p["gorseller"] if g.get("renk")} if poster else {}))


# --- plan (gercek dosyadaki)
I = ASIL["ilanlar"]
kontrol("plan: 22 ilan, 11 burc x 2, Akrep yok, pilot 1 ilan, pilot + kalan = hepsi", len(I) == 22 == len(set(HEPSI)) and set(HEPSI) == set(I) == {n for n, (b, _) in T.TABLO.items() if b != "SCORPIO"}
        and len(PILOT) == 1 and sorted(PILOT + KALAN) == sorted(HEPSI))
kontrol("plan: 14 gorsel, 14 ayri alt metin (<= 250), 6 renk kendi dosyasinda, renk altta yazili", all(len(v["gorseller"]) == 14 == len({g["alt"] for g in v["gorseller"]}) == len({g["sha256"] for g in v["gorseller"]})
        and max(len(g["alt"]) for g in v["gorseller"]) <= 250 and [g["renk"].upper().replace(" ", "_") in g["dosya"] and g["renk"] in g["alt"] for g in v["gorseller"][8:]] == [True] * 6 for v in I.values()))
kontrol("plan: burc metinde, altta ve kutuda ayni; baska ilanin metni degil", all(v["aciklama"].count(b.capitalize()) >= 5 and f"type {b.capitalize()} " in v["aciklama"] and b.capitalize() in v["gorseller"][0]["alt"]
        and ASIL["kutular"][b]["Name (Optional)"]["yonerge"].endswith(f"type {b.capitalize()}.") for n, v in I.items() for b, _ in [T.TABLO[n]]))
YASAK = re.compile(r"premium|long.lasting|gicl|hahnem|museum|archival|100% cotton|prodigi|[–—]|scorpio.*scorpio", re.I)
kontrol("plan: yasakli soz ve uzun tire yok", not [n for n, v in I.items() if YASAK.search(v["aciklama"] + json.dumps(v["gorseller"], ensure_ascii=False))])
kontrol("plan: butun gorsellerin yazisi kayitta", not [1 for v in I.values() for g in v["gorseller"] if g["sha256"] not in YAZI])
TARIH = "These are the commonly listed dates. The exact days shift slightly from year to year, so for a birthday on or next to the first or last day, please look up the sign for that exact birth date."
kontrol("plan: tarih satirinin altinda sinir gunu notu, takvim linki (printable PDF), basilida renk iki kez notu (denetim O1, O8, O10)", not [n for n, v in I.items() for b, t in [T.TABLO[n]] for B_ in [b.capitalize()] if
        not re.search(rf"\n{B_}: \w+ \d+ to \w+ \d+, \w+ sign\.\n{re.escape(TARIH)}\n\n", v["aciklama"]) or v["aciklama"].count("2027 Calendar") != 1 or f"\n✦ {B_} & {B_} 2027 Calendar (printable PDF):\nhttps://" not in v["aciklama"]
        or v["aciklama"].count("commonly listed dates") != 1 or [v["aciklama"].count(x) for x in ("Choose your color twice", "If the two colors differ, we will message you")] != [int(t == "poster")] * 2])
KAPAK = {n: YAZI[ASIL["ilanlar"][n]["gorseller"][0]["sha256"]] for n in I}
kontrol("plan: kapakta kendi burcunun adi; basilida cerceve dahil degil, dijitalde PRINTABLE POSTER (Serdar 31 Ara)", not [n for n, y in KAPAK.items() for b, t in [T.TABLO[n]] if b not in y
        or [x for x in {b for b, _ in T.TABLO.values()} - {b} if x in y] or ("Frame not included" in y, "PRINTABLE POSTER" in y) != (t == "poster", t == "dijital")
        or ("frame not included" in I[n]["gorseller"][0]["alt"]) != (t == "poster")])
kontrol("plan: aciklamadaki magaza linkleri kendi esini gosteriyor", all(next(m for m, (b2, t2) in T.TABLO.items() if b2 == b and t2 != t) in v["aciklama"] and n not in v["aciklama"] for n, v in I.items() for b, t in [T.TABLO[n]]))

# --- yedek, kuru, yazim, geri
s, d = kur()
kontrol("yedek: 22 ilan, yazim yok", len(TOPLU["yedek"]) == 22 and not s.yazim)
YEDEK_ISTEK = 5000 - s.kota
ilk = {n: hal(x) for n, x in s.i.items()}
r = kos(s, "kuru", d)
kontrol(f"kuru: 22 ilan PASS, yazim yok ({r})", r == 0 and not s.yazim)
KURU_ISTEK = 5000 - s.kota - YEDEK_ISTEK
ayar(PILOT)
r = kos(s, "yaz", d, "pilot")
kontrol(f"pilot: yalniz tek ilan degisti ({r})", r == 0 and yeni_mi(s, PILOT[0]) and {n: hal(x) for n, x in s.i.items() if n not in PILOT} == {n: v for n, v in ilk.items() if n not in PILOT})
r = kos(s, "yaz", d, "kalan")
kontrol(f"siparis anahtari kapali ilanlarda yazim yok ({str(r)[:60]})", "siparis anahtari" in str(r) and hal(s.i[KALAN[0]]) == ilk[KALAN[0]])
for kv, soz in (([], "tek_burc_kova_buyuk) bu ilanlarda kapali"), (KOVA[:1], "posteri ile dijitali birlikte acilir"), (False, "tek_burc_kova_buyuk liste degil")):
    ayar(HEPSI, kv)
    r = kos(s, "yaz", d, "kalan")
    kontrol(f"buyuk Kova sembolu siparis sisteminde kapaliyken yazim yok {kv} ({str(r)[:60]})", soz in str(r) and hal(s.i[KALAN[0]]) == ilk[KALAN[0]])
ayar(HEPSI)
r = kos(s, "yaz", d, "kalan", asama="pilot")
kontrol(f"asama pilotken kalan yazilmaz ({str(r)[:60]})", "yalniz pilot yazilir (21" in str(r) and hal(s.i[KALAN[0]]) == ilk[KALAN[0]])
kontrol("Kova ilanlari kalan grubunun basinda (ilan ile siparis sembolu en kisa sure ayri kalsin)", KALAN[:2] == KOVA)
TOPLU["geri_alinan"] = [KALAN[4]]
r = kos(s, "yaz", d, "kalan")
TOPLU["geri_alinan"] = []
kontrol(f"geri_alinan listesindeki ilan yazilmaz ({str(r)[:60]})", "geri_alinan listesindeki" in str(r) and hal(s.i[KALAN[0]]) == ilk[KALAN[0]])
s.sayi, onceki = {}, len(s.yazim)
r = kos(s, "yaz", d, "kalan")
kontrol(f"kalan 21 ilan yazildi, 22'si de yeni ({r})", r == 0 and all(yeni_mi(s, n) for n in HEPSI))
kontrol("etiket, baslik, bolum, yayin durumu ne planda ne giden isteklerde var; fiyat alani yazilmaz (24x30 kalkarsa envanter ayni fiyatlarla gider) (22 ilanin etiketi 22 Ocak 2027'ye kadar sabit)", len(s.govde) == len(s.yazim) > 300
        and not {"tags", "title", "price", "shop_section_id", "state"} & {a for _, _, g in s.govde for a in g} and {a for m, y, g in s.govde if m == "PATCH" for a in g} <= {"description", "materials"}
        and not {"tags", "title", "price", "shop_section_id", "state", "etiket", "baslik", "fiyat"} & {a for v in I.values() for a in v} and all(x.L["tags"] == ilan(n).L["tags"] for n, x in s.i.items()))
ILAN_ISTEK = {t: sorted({sum(v.values()) for n, v in s.sayi.items() if n in T.TABLO and T.TABLO[n][1] == t}) for t in ("poster", "dijital")}
kontrol(f"olculen ilan basi istek tavanin altinda {ILAN_ISTEK} <= {T.ILAN_ISTEK}", max(max(v) for v in ILAN_ISTEK.values()) <= T.ILAN_ISTEK)
s.kota = 5000
kontrol("kontrol yeni PASS, eski FAIL", kos(s, "kontrol", d) == 0 and kos(s, "kontrol", d, hedef="eski") == 1)
n0 = len(s.yazim)
kontrol("yeniden yaz: biten ilanlara yazim yok", kos(s, "yaz", d) == 0 and len(s.yazim) == n0)
kontrol("geri: siparis anahtari hala acikken yazim yok", "hala acik" in str(kos(s, "geri", d)) and len(s.yazim) == n0)
ayar(["1"], KOVA)
kontrol("geri: buyuk Kova sembolu siparis sisteminde hala acikken yazim yok", "tek_burc_kova_buyuk) bu ilanlarda hala acik" in str(kos(s, "geri", d)) and len(s.yazim) == n0)
ayar(["1"])
r = kos(s, "geri", d, ilan=HEPSI[3])
kontrol(f"geri tek ilan: o ilan eski, oburleri yeni ({r})", r == 0 and hal(s.i[HEPSI[3]]) == ilk[HEPSI[3]] and all(yeni_mi(s, n) for n in HEPSI if n != HEPSI[3]))
ayar(HEPSI)
kos(s, "yaz", d, ilan=HEPSI[3])
ayar([n for n in HEPSI if n not in PILOT])
r1_ = kos(s, "geri", d, "pilot")
ayar(HEPSI)
s.kota = 5000
r = kos(s, "yaz", d, "pilot", asama="kalan")
kontrol(f"geri alinan pilot 'kalan' asamasinda yeniden yazilir ({r1_}, {r})", r1_ == 0 and r == 0 and all(yeni_mi(s, n) for n in HEPSI))
ayar(["1"])
s.kota = 5000
r = kos(s, "geri", d)
kontrol(f"geri: 22 ilan musteri gozunden ilk haline dondu ({r})", r == 0 and {n: hal(x) for n, x in s.i.items()} == ilk)
ayar(HEPSI)
s.kota = 5000
kontrol("pilot bitmeden kalan yazilmaz", "pilot ilan bu planla bitmemis" in str(kos(s, "yaz", d)) and {n: hal(x) for n, x in s.i.items()} == ilk)
kontrol("geri sonrasi yeniden yazilabilir", kos(s, "yaz", d, "pilot") == 0 and ayar(HEPSI) is None and kos(s, "yaz", d) == 0 and all(yeni_mi(s, n) for n in HEPSI))

# --- yarida kalma: her yazim adiminda kesilir, yeniden kosulur
s, d = kur()
kos(s, "yaz", d, "pilot")
ADIM = len(s.yazim)
kotu = []
for ne in ("kes", "kayip"):
    for i in range(1, ADIM + 1):
        s, d = kur()
        ilk1 = hal(s.i[PILOT[0]])
        setattr(s, ne, i)
        r = kos(s, "yaz", d, "pilot")
        setattr(s, ne, None)
        if i % 2:
            r2, ok = kos(s, "yaz", d, "pilot"), lambda: yeni_mi(s, PILOT[0])
        else:
            ayar(["1"])
            r2, ok = kos(s, "geri", d, "pilot"), lambda: hal(s.i[PILOT[0]]) == ilk1
        if r == 0 and ne == "kes" or r2 != 0 or not ok():
            kotu.append((ne, i, r, r2))
kontrol(f"{ADIM} adimin her birinde kesinti ya da kayip cevap: yeniden yaz ve geri tamamlar {kotu[:3]}", not kotu)

# --- film karari: plan "kalksin" (Serdar 30 Ara 2026); yukaridaki akis planin kendi karariyla kostu. Burada once "kalsin" denenir; sonradan "kalksin" denirse yazilmis ilanda da uygulanir, geri donus filmi geri koyar
kontrol("plan: eski filmler kalkacak", ASIL["film_sil"] is True)
TOPLU["film_sil"] = False
s, d = kur()
ilk1 = hal(s.i[PILOT[0]])
kos(s, "kuru", d, "pilot")
r = json.loads(Path(d, "out", PILOT[0], "KURU_poster.json").read_text())["silinecek_film"]
kontrol(f"kuru: film kalacaksa silinecek film listesi bos ({r})", r == [])
kontrol("yaz: film kalir", kos(s, "yaz", d, "pilot") == 0 and yeni_mi(s, PILOT[0]) and not [y for y in s.yazim if "/videos" in y[1]])
TOPLU["film_sil"] = True
n0 = len(s.yazim)
r = kos(s, "yaz", d, "pilot")
s2_, d2_ = kur()
kos(s2_, "yaz", d2_, "pilot")
ayar(HEPSI)
TOPLU["film_sil"] = False
r2_ = str(kos(s2_, "yaz", d2_))
TOPLU["film_sil"] = True
kontrol(f"pilot baska planla yazilmissa kalan yazilmaz ({r2_[:50]})", "bu planla bitmemis" in r2_)
kontrol(f"film karari 'kalksin' olunca biten ilanda da film silinir ({r})", r == 0 and not s.i[PILOT[0]].film and [y[0] for y in s.yazim[n0:] if "/videos" in y[1]] == ["DELETE"])
ayar(["1"])
r = kos(s, "geri", d, "pilot")
kontrol(f"geri: silinen film de geri gelir ({r})", r == 0 and hal(s.i[PILOT[0]]) == ilk1)
TOPLU["film_sil"] = False
s, d = kur()
s.i[PILOT[0]].film = []
r = kos(s, "yaz", d, "pilot")
kontrol(f"DUR film kalacakti ama ilanda yok: eski film yeniden yuklenmez ({str(r)[:60]})", "film ilanda kalacakti" in str(r) and not s.yazim)

# --- 24x30 ve malzeme daha once kalkmis (25 Ara toplu metin isi)
s, d = kur(boy24=False, malzeme=["matte art paper"])
for x in s.i.values():
    pass
p1 = PILOT[0]
r = kos(s, "yaz", d, "pilot")
kontrol(f"24x30 zaten yoksa envantere hic yazilmaz ({r})", r == 0 and yeni_mi(s, p1) and not [y for y in s.yazim if "inventory" in y[1]])

# --- durdurucular (hicbiri Etsy'ye yazmaz)


def dur_mu(ad, soz, boz=None, plan=None, **k):
    s, d = kur()
    yedek = copy.deepcopy(TOPLU)
    if boz:
        boz(s)
    if plan:
        plan()
    try:
        r = kos(s, "yaz", d, "pilot", **k)
    finally:
        TOPLU.clear()
        TOPLU.update(yedek)
    kontrol(f"DUR {ad} ({str(r)[:70]})", soz in str(r) and not s.yazim)


X = lambda s: s.i[PILOT[0]]      # noqa: E731
dur_mu("onay sozu yok", "--confirm", confirm="")
dur_mu("fiyat yedekten sonra degisti", "yedekten farkli", lambda s: X(s).inv["products"][0]["offerings"][0]["price"].update(amount=1))
dur_mu("yedekten sonra satis", "satis var", lambda s: setattr(X(s), "satis", 2))
dur_mu("ceviri var", "", lambda s: X(s).cev.update(de=dict(title="a", description="b")))
dur_mu("taninmayan gorsel", "yedekte yok", lambda s: X(s).R.__setitem__(0, dict(X(s).R[0], listing_image_id=77)))
dur_mu("ilan yayinda degil", "", lambda s: X(s).L.update(state="inactive"))
dur_mu("baslik elle degismis", "yedekten farkli", lambda s: X(s).L.update(title="x"))
dur_mu("kota az", "", lambda s: setattr(s, "kota", 200))
dur_mu("gorsel dosyasi yok", "yok ya da farkli", medya=tempfile.mkdtemp())
dur_mu("yanlis ilanin gorselleri", "yok ya da farkli", plan=lambda: TOPLU["ilanlar"][PILOT[0]].update(gorseller=TOPLU["ilanlar"][KALAN[1]]["gorseller"]))
dur_mu("baska burcun metni", "ilan kapisi", plan=lambda: TOPLU["ilanlar"][PILOT[0]].update(aciklama=TOPLU["ilanlar"][KALAN[1]]["aciklama"]))
dur_mu("yasakli soz", "DUR", plan=lambda: TOPLU["ilanlar"][PILOT[0]].update(aciklama=TOPLU["ilanlar"][PILOT[0]]["aciklama"] + " museum quality"))
dur_mu("Akrep bu aracla yazilamaz", "taninmayan", plan=lambda: TOPLU["gruplar"].update(pilot=["4644917222"]))
for a_ in ("yok", "", "bitti"):
    s, d = kur()
    r = kos(s, "yaz", d, "pilot", asama=a_ or "?")
    kontrol(f"DUR yazim_asamasi {a_!r} ({str(r)[:50]})", "yazim acik degil" in str(r) and not s.yazim)
s, d = kur()
r = kos(s, "yaz", d, "pilot", ilan=KALAN[0])
kontrol("DUR grup disi ilan", "bu grupta degil" in str(r) and not s.yazim)
T.sec(T.plan_kur(PILOT[0]))
api = M.Istemci(Token())
api.lid, api.yaz_izni = KALAN[0], True
try:
    api._izin("POST", f"/shops/1/listings/{KALAN[0]}/images")
    kontrol("izin listesi baska ilani yazmaz", False)
except SystemExit as e:
    kontrol("izin listesi baska ilani yazmaz", "YASAK" in str(e.code))

# --- kota: yetmeyince sonraki ilana baslanmaz, sonra kaldigi yerden surer
s, d = kur()
kos(s, "yaz", d, "pilot")
ayar(HEPSI)
s.yazim.clear()
s.kota = 20 * T.ILAN_ISTEK + M.ISTEK + E.KOTA_SINIRI - 1
r = kos(s, "yaz", d)
kontrol(f"kota grubun tamamina yetmezse hic baslanmaz ({str(r)[:60]})", "tamamina yetmez" in str(r) and not s.yazim)
r = kos(s, "yaz", d, ilan=HEPSI[5])
kontrol(f"--ilan ile grubun geri kalani aciktayken yazilmaz ({str(r)[:60]})", "yazilmayacak 20 ilanda da acik" in str(r) and not s.yazim)
s.kota, T.ILAN_ISTEK, asil_ = M.ISTEK + E.KOTA_SINIRI + 150, 0, T.ILAN_ISTEK      # basta yeten kota kosarken baska yerden harcanirsa
r = kos(s, "yaz", d)
T.ILAN_ISTEK = asil_
b = [n for n in HEPSI if hal(s.i[n]) != ilk[n]]
yarim = [n for n in b if not yeni_mi(s, n)]
s.kota = 5000
kontrol(f"kota biterken yarim ilan kalmaz ({len(b)} ilan yazildi), sonra tamamlanir", r == 1 and 1 < len(b) < 22 and not yarim and kos(s, "yaz", d) == 0 and all(yeni_mi(s, n) for n in HEPSI))

r = kos(s, "yaz", d, ilan=HEPSI[5])
kontrol(f"grup bitince --ilan yeniden kosulabilir, yazim yok ({r})", r == 0)

# --- siparis sistemi: ayni ilanda bos kutu yazisiz, anahtarsiz ilanda burc adi
import girdi as G  # noqa: E402
bos = []
for no in HEPSI:
    burc, t = T.TABLO[no]
    v = {"Name (Optional)": "", "Optional Birth Date or Short Note": "", "Background Color": "Deep Black", **({"Size": '8×10"', "Primary color": "Deep Black"} if t == "poster" else {})}
    q = {}
    for acik in ([no], ["1"]):
        G.AYAR = Path(tempfile.mkdtemp(), "a.json")
        G.AYAR.write_text(json.dumps(dict(tek_burc_acik=True, tek_burc_dijital_acik=True, tek_burc_bos_yazisiz=acik)))
        o = G.oku({"kaynak": "sahte", "kalemler": [{"listing_id": int(no), "adet": 1, "varyasyon": [{"ad": a, "deger": b} for a, b in v.items()]}]})
        q[acik[0]] = [x["isim1"] for x in (o if isinstance(o, list) else o["isler"] if "isler" in o else [o])]
    if q != {no: [""], "1": [burc]}:
        bos.append((no, q))
kontrol(f"siparis: anahtar acilinca 22 ilanda bos kutu = yazi yok {bos[:2]}", not bos)

# --- gorsel paketi
kontrol("paket adi: Kova yeni paketten (30 Ara 2026), oburleri kendi adindan", GI.paket_adi("AQUARIUS") == "AQUARIUS_2" and GI.paket_adi("ARIES") == "ARIES" and set(TOPLU["gorsel_paketi"]) == {"AQUARIUS"})
z, m2 = Path(tempfile.mkdtemp(), "ARIES.zip"), tempfile.mkdtemp()
with zipfile.ZipFile(z, "w") as f:
    for t in ("poster", "dijital"):
        for p in sorted(Path(MEDYA, "ARIES", t).glob("*")):
            if t == "poster" or int(p.name[:2]) < 9:
                f.writestr(f"{t}/{p.name}", b"30 Ara kapagi" if p.name.startswith("01_") else p.read_bytes())      # burc paketinde eski kapak durur


def kapak_paketi(yol, atla="", ek=()):
    with zipfile.ZipFile(yol, "w") as f:
        for n in HEPSI:
            a = "/".join((*T.TABLO[n], TOPLU["ilanlar"][n]["gorseller"][0]["dosya"]))
            if a != atla:
                f.write(Path(MEDYA, a), a)
        for a in ek:
            f.writestr(a, "x")
    return yol


KPZ = kapak_paketi(Path(tempfile.mkdtemp(), "k.zip"))
B, PK = z.read_bytes(), z.parent
z.unlink()
for i in range(3):
    Path(PK, f"ARIES.parca{i}").write_bytes(B[i * (len(B) // 3 + 1):(i + 1) * (len(B) // 3 + 1)])
z = GI.birlestir(PK, "ARIES")
GI.ac(z, "ARIES", m2)
for sil in (1, 2):
    Path(PK, f"ARIES.parca{sil}").rename(Path(PK, "x"))
    try:
        GI.birlestir(PK, "ARIES")
        kontrol(f"paket: {sil}. parca eksikse DUR", False)
    except SystemExit as e:
        kontrol(f"paket: {sil}. parca eksikse DUR", "ARIES gorsel paketi" in str(e.code))
    Path(PK, "x").rename(Path(PK, f"ARIES.parca{sil}"))
asil_kopya, istenen, burasi, bos_ = GI.kopya, [], os.getcwd(), tempfile.mkdtemp()      # girdi betiginin tamami, sahte rclone ile: burc yeni adli paketten de acilir
TOPLU["gorsel_paketi"]["ARIES"] = "ARIES_2"


def sahte_kopya(a, b, *ek):
    istenen.append((a.rsplit("/", 1)[-1], *ek))
    if a.endswith("/GORSEL"):
        Path(b).mkdir(exist_ok=True)
        if TOPLU["kapak_paketi"] in ek[1]:
            v = KPZ.read_bytes()
            for i in range(2):
                Path(b, f"{TOPLU['kapak_paketi']}.parca{i}").write_bytes(v[i * (len(v) // 2 + 1):(i + 1) * (len(v) // 2 + 1)])
            return
        for x in PK.glob("ARIES.parca*"):
            Path(b, x.name.replace("ARIES", ek[1][1:].split(".parca")[0])).write_bytes(x.read_bytes())


try:
    os.chdir(bos_)
    GI.kopya = sahte_kopya
    r = GI.main(["--mod", "kuru", "--grup", "pilot", "--uzak", "u:x"])
    M.dosyalar(TOPLU["ilanlar"][PILOT[0]]["gorseller"], Path(bos_, "_medya/ARIES", T.TABLO[PILOT[0]][1]), "gorsel")
    kontrol("girdi betigi: kapak ayri paketten gelir, eski kapagin yerine gecer, kosuda olmayan burc yazilmaz", ("GORSEL", "--include", "/KAPAK_31ARA.parca*") in istenen
            and [x.name for x in Path(bos_, "_medya").iterdir()] == ["ARIES"])
    kontrol(f"girdi betigi: yeni adli paket indirilir ve acilir {istenen[0]}", r == 0 and istenen[0] == ("GORSEL", "--include", "/ARIES_2.parca*"))
finally:
    os.chdir(burasi)
    GI.kopya = asil_kopya
    del TOPLU["gorsel_paketi"]["ARIES"]
z = GI.birlestir(PK, "ARIES")
try:
    M.dosyalar(TOPLU["ilanlar"][HEPSI[0]]["gorseller"], Path(m2, "ARIES", "poster"), "gorsel")
    kontrol("paket: eski kapakla yazilamaz", False)
except SystemExit as e:
    kontrol("paket: eski kapakla yazilamaz", "01_KAPAK" in str(e.code))
for ad, ek in (("eksik kapak", dict(atla="PISCES/dijital/01_KAPAK.jpg")), ("fazla dosya", dict(ek=["../kotu.txt"])), ("ayni ad iki kez", dict(ek=["ARIES/poster/01_KAPAK.jpg"]))):
    try:
        GI.kapak_ac(kapak_paketi(Path(tempfile.mkdtemp(), "k.zip"), **ek), ["ARIES"], tempfile.mkdtemp())
        kontrol(f"kapak paketi: {ad} DUR", False)
    except SystemExit as e:
        kontrol(f"kapak paketi: {ad} DUR", "kapak paketi beklenen 22" in str(e.code))
GI.kapak_ac(KPZ, ["ARIES"], m2)
kontrol("paket: 22 dosyadan 28 gorsel, ozetler tutuyor", all(len(M.dosyalar(TOPLU["ilanlar"][n]["gorseller"], Path(m2, "ARIES", T.TABLO[n][1]), "gorsel")) == 14 for n in HEPSI[:2]))
with zipfile.ZipFile(z, "a") as f:
    f.writestr("../kotu.txt", "x")
try:
    GI.ac(z, "ARIES", tempfile.mkdtemp())
    kontrol("paket: beklenmeyen ad DUR", False)
except SystemExit:
    kontrol("paket: beklenmeyen ad DUR", True)

print(f"ISTEK: yedek {YEDEK_ISTEK}, kuru {KURU_ISTEK}, ilan basina yazim {ILAN_ISTEK}")
print(f"test_tek_burc_toplu: {'FAIL ' + str(len(HATA)) if HATA else 'PASS'}")
sys.exit(1 if HATA else 0)
