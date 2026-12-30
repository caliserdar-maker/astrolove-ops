#!/usr/bin/env python3
"""ilan_kapisi testi: ag KAPALI. docs/HATA_DEFTERI.md'deki her satir temiz ornek ilana konur, kapi o kuralla yakalamali; temiz ornekler sessiz kalmali.
(set, ana ve ozel orneklerinde gorsel yazisi yerine gizli aciklama durur; hayvan ilani henuz yayinda olmadigi icin ornegi yok.)
Ornekler (data/ilan_kapisi/ornek.json) gercek ilanlarin duzeltilmis halidir. Kullanim: python3 scripts/etsy/test_ilan_kapisi.py"""
import contextlib
import copy
import io
import json
import re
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
import gorsel_yazi_oku as O  # noqa: E402
import ilan_kapisi as K  # noqa: E402

ORNEK = {k: dict(h, secenek=[tuple(s) for s in h["secenek"]] if h["secenek"] else None) for k, h in json.loads((K.KOK / "data/ilan_kapisi/ornek.json").read_text(encoding="utf-8")).items() if not k.startswith("_")}
ONCE = json.loads((K.KOK / "data/ilan_kapisi/ornek.json").read_text(encoding="utf-8"))["_poster_once"]
HATA = []


def bak(ad, tamam, ek=""):
    if not tamam:
        HATA.append(ad)
        print("FAIL", ad, ek)


def boz(h, yer, deger):
    """Temiz ilana defterdeki yanlisi koyar"""
    h = copy.deepcopy(h)
    ad, _, dil = yer.partition(":")
    if ad == "baslik":
        h["baslik"] = deger
    elif ad == "aciklama":
        h["aciklama"] = deger + "\n" + h["aciklama"]
    elif ad == "gizli":
        h["gorsel"][1]["alt"] += ". " + deger
    elif ad == "gorsel":
        h["gorsel"][1]["yazi"] += " | " + deger
    elif ad == "form":
        h["soru"][-2]["ad"] = deger
    elif ad == "ceviri":
        h["ceviri"][dil]["aciklama"] += "\n" + deger
    elif ad == "ceviribaslik":
        h["ceviri"][dil]["baslik"] = deger
    elif ad == "sinir":
        next(q for q in h["soru"] if "name" in q["ad"].lower())["sinir"] = int(deger)
    elif ad == "boy+":
        h["secenek"] += [(deger, r, f) for b, r, f in h["secenek"] if b == h["secenek"][0][0]]
    elif ad == "renk":
        son = h["secenek"][-1][1]
        h["secenek"] = [(b, deger if r == son else r, f) for b, r, f in h["secenek"]]
    elif ad == "fiyat":
        b, r, _ = h["secenek"][0]
        h["secenek"][0] = (b, r, float(deger))
    elif ad == "sure":
        h["sure"] = [int(x) for x in deger.split("-")]
    else:
        raise SystemExit(f"DUR: defterde bilinmeyen yer: {yer}")
    return h


def var(h):
    return {k for k, _, _ in K.denetle(h)}


def yakala(h, kural, yer=""):
    return any(k == kural and a.startswith(yer) for k, _, a in K.denetle(h))


# 1. temiz ornekler sessiz
for ad, h in ORNEK.items():
    bak(f"temiz {ad}", not K.denetle(h), K.denetle(h))

# 2. defterin her satiri
satir = [[c.strip() for c in s.strip().strip("|").split("|")] for s in (K.KOK / "docs/HATA_DEFTERI.md").read_text(encoding="utf-8").splitlines() if re.match(r"\| \d+ \|", s)]
bak("defter okundu", len(satir) >= 32 and [int(s[0]) for s in satir] == list(range(1, len(satir) + 1)), len(satir))
for no, _, hata, kural, deneme in satir:
    tur, yer, deger = [x.strip() for x in deneme.split(";", 2)]
    bak(f"defter {no} {hata}", kural in var(boz(ORNEK[tur], yer, deger)), var(boz(ORNEK[tur], yer, deger)))

# 3. defterde ornegi olmayan her kural da bilinen yanlisla denenir
P = ORNEK["poster"]
D = {"GORSEL_OKUNMADI": lambda h: h["gorsel"][0].update(yazi=None), "FORM_OKUNMADI": lambda h: h.update(secenek=None), "BOS_GIZLI_ACIKLAMA": lambda h: h["gorsel"][0].update(alt=""),
     "ETSY_SINIRI": lambda h: h["etiket"].append("x" * 21), "KENDI_LINKI": lambda h: h.update(aciklama=h["aciklama"] + f"\nhttps://www.etsy.com/listing/{h['no']}"),
     "SECENEK_EKSIK": lambda h: h["secenek"].pop(), "EKSIK_ALAN": lambda h: h.update(etiket=[]), "AILE_BILINMIYOR": lambda h: h.update(aile="diger", burc=[], no="5000000000"),
     "EKSIK_BILGI": lambda h: h.update(aciklama=re.sub("preview", "", h["aciklama"], flags=re.I)),
     "RENK_GORSELDE_YOK": lambda h: [g.update(alt=re.sub("light cream", "", g["alt"], flags=re.I), yazi=re.sub("light cream", "", g["yazi"], flags=re.I)) for g in h["gorsel"]]}
for k, f in D.items():
    h = copy.deepcopy(P)
    f(h)
    bak(f"kural {k}", k in var(h), var(h))
kaynak = set(re.findall(r'bul\("([A-Z0-9_]+)"', Path(K.__file__).read_text(encoding="utf-8")))
bak("denenmeyen kural yok", kaynak == {s[3] for s in satir} | set(D), kaynak ^ ({s[3] for s in satir} | set(D)))


# 3b. ayni yanlis HER yerde yakalanir (yalniz defterdeki yerde degil)
YER = {"baslik": "baslik", "aciklama": "aciklama", "gizli": "2. gorselin gizli", "gorsel": "2. gorselin yazisi", "form": "form"}
for kural, deger in (("YASAK_IFADE", "museum"), ("BOY_SAYISI", "14 different sizes"), ("BOY_YOK", '24"x30"'), ("RENK_YOK", "Warm Parchment"), ("RENK_SAYISI", "5 colors"), ("ISIM_ZORUNLU", "leave names blank"), ("TESLIM_SOZU", "arrives on time")):
    for yer, bas in YER.items():
        bak(f"{kural} {yer}", yakala(boz(P, yer, deger), kural, bas))
for yer in ("etiket", "malzeme"):
    bak(f"YASAK_IFADE {yer}", yakala(dict(P, **{yer: ["museum print"]}), "YASAK_IFADE", yer))
for yer in ("aciklama", "gizli", "gorsel"):
    bak(f"YANLIS_BURC {yer}", yakala(boz(P, yer, "Leo"), "YANLIS_BURC", YER[yer]))
CEV = (("ceviribaslik:de", "Löwe und Jungfrau Wandbild", "YANLIS_BURC"), ("ceviri:ru", "премиум Hahnemühle", "YASAK_IFADE"), ("ceviri:de", "Champagne Ivory", "RENK_YOK"), ("ceviri:de", "24″ × 30″", "CEVIRI_BOY"), ("ceviribaslik:de", "", "EKSIK_ALAN"))
for yer, deger, kural in CEV:
    bak(f"{kural} {yer}", kural in var(boz(P, yer, deger)))
bak("ceviri dili eksik", "EKSIK_ALAN" in var(dict(ORNEK["dijital"], ceviri={d: t for d, t in ORNEK["dijital"]["ceviri"].items() if d != "ja"})))
for ad, h in ORNEK.items():
    for alan, bosluk in (("baslik", ""), ("aciklama", ""), ("etiket", []), ("gorsel", []), ("soru", [])):
        bak(f"bos {alan} {ad}", "EKSIK_ALAN" in var(dict(h, **{alan: bosluk})))
    bak(f"yazisiz galeri {ad}", "GORSEL_OKUNMADI" in var(dict(h, gorsel=[dict(g, yazi="") for g in h["gorsel"]])))
    bak(f"aile bilinmiyor {ad}", "AILE_BILINMIYOR" in var(dict(h, aile="diger", burc=[], no="5000000000")))
    if h["fiziksel"]:
        bak(f"sure {ad}", "HAZIRLIK_SURESI" in var(boz(h, "sure", "4-7")))
        bak(f"siparis renk {ad}", "SIPARIS_SISTEMI" in var(boz(h, "renk", "Champagne Ivory")))
        bak(f"siparis boy {ad}", "SIPARIS_SISTEMI" in var(boz(h, "boy+", "10x20")))
        bak(f"secenek eksik {ad}", "SECENEK_EKSIK" in var(dict(h, secenek=h["secenek"][1:])))
        for f in (1.0, None):
            bak(f"fiyat {f} {ad}", "FIYAT" in var(dict(h, secenek=[(b, r, f) for b, r, _ in h["secenek"]])))
        bak(f"renge gore fiyat {ad}", any("renge gore" in a for k, _, a in K.denetle(boz(h, "fiyat", "1.00"))))
bak("metinde olmayan fiyat", yakala(boz(P, "aciklama", "only $1.00"), "FIYAT", "aciklama"))
for ad in ("dijital", "ozel"):                                # form secenegi siparis sisteminde yok
    h = copy.deepcopy(ORNEK[ad])
    next(q for q in h["soru"] if q["secim"] and "color" in q["ad"].lower())["secim"].append("Champagne Ivory")
    bak(f"siparis form {ad}", "SIPARIS_SISTEMI" in var(h))
leo = lambda t: re.sub("Aries", "Leo", t, flags=re.I)  # noqa: E731
for ad in ("tek_poster", "tek_dijital"):
    h = ORNEK[ad]
    bak(f"{ad} metni baska burc", yakala(dict(h, aciklama=leo(h["aciklama"])), "YANLIS_BURC", "aciklama"))
    bak(f"{ad} gorseli baska burc", any("gorselin yazisi" in a for k, _, a in K.denetle(dict(h, gorsel=[dict(g, yazi=leo(g["yazi"])) for g in h["gorsel"]])) if k == "YANLIS_BURC"))
bak("takvim kutusu baska burc", "KUTU_ADI" in var(boz(ORNEK["takvim"], "form", "Name under Leo")))
bak("ayni burclu poster", "FAZLA_BURC" in var(dict(P, burc=["Cancer", "Cancer"], baslik="Cancer and Cancer Wall Art, Custom Personalized Cancer Zodiac Couple Print")))
for uzun in ("baslik", "etiket"):
    bak(f"ETSY_SINIRI {uzun}", "ETSY_SINIRI" in var(dict(P, **{uzun: "Aries Cancer " * 11 if uzun == "baslik" else ["a"] * 14})))
for ne in ("ship", "return"):
    bak(f"EKSIK_BILGI {ne}", "EKSIK_BILGI" in var(dict(P, aciklama=re.sub(ne, "", P["aciklama"], flags=re.I))))

# 3c. --plan: yazimdan ONCEKI gercek kayit + plan = Etsy'den yazimdan SONRA okunan gercek hal (Koc-Yengec, 25 Ara)
yazi = K.yazilar()
import cift_poster_toplu as T  # noqa: E402
PL = T.plan_kur("ARIES_CANCER")
HEDEF_P = copy.deepcopy(P)                               # canli kayit 25 Ara'dan; kapak sonradan hediye yazili kapakla degistiyse yalniz 1. gorsel yeni planla karsilastirilir
if "ARIES_CANCER" in T.TOPLU["hediye_kapak"]:
    HEDEF_P["gorsel"][0].update(alt=PL["gorseller"][0]["alt"], yazi=yazi[PL["gorseller"][0]["sha256"]])
bak("plan = canli", K.planla("poster", "eski1", [ONCE], yazi) == [HEDEF_P])
eski = K.hal(dict(ONCE, gorsel=[dict(sira=i, alt=g["alt"]) for i, g in enumerate(P["gorsel"], 1)]), {})
bak("yazim oncesi hal durur", {"KALDIRILAN_BOY", "FAZLA_BURC", "SIPARIS_SISTEMI", "A4_ABD", "TESLIM_SOZU"} <= var(eski), var(eski))

# 3d. toplu_kapi: yazan aracin gercek hedefi (hedef_yeni bicimi) ayni hali verir; bir ilan tutmazsa grup durur
T.sec(PL)
YENI = dict(ad="yeni", secenek=T.B.yeni_secenek(ONCE), galeri=[dict(sha=g["sha256"], alt=g["alt"]) for g in PL["gorseller"]], renk={g["renk"]: i for i, g in enumerate(PL["gorseller"]) if g.get("renk")}, metin=T.B.yeni_metin(ONCE), ceviri=T.B.yeni_ceviri(ONCE), baslik=T.B.basliklar(ONCE, True))
bak("poster hedefi = canli", K.yazilacak(ONCE, YENI, yazi) == HEDEF_P)
O_ = ORNEK["dijital"]
DY = dict(listing_id=O_["no"], alan=dict(title=O_["baslik"], description="eski", tags=O_["etiket"], listing_type="download"), secenek=[["", [], [[12.49, True]]]], soru=[], ceviri={d: dict(title=t["baslik"], description="eski") for d, t in O_["ceviri"].items()})
DH = dict(soru=[dict(question_text=q["ad"], question_type=q["tur"], required=q["zorunlu"], max_allowed_characters=q["sinir"], instructions=q["yonerge"], options=[{"label": s} for s in q["secim"]]) for q in O_["soru"]],
          metin={"en": O_["aciklama"], **{d: t["aciklama"] for d, t in O_["ceviri"].items()}}, galeri=[dict(sha=str(i), alt=g["alt"]) for i, g in enumerate(O_["gorsel"])])
dh = K.yazilacak(DY, DH, {str(i): g["yazi"] for i, g in enumerate(O_["gorsel"])})
bak("dijital hedefi", all(dh[k] == O_[k] for k in ("baslik", "aciklama", "soru", "gorsel", "ceviri")) and not K.denetle(dh), K.denetle(dh))

bak("dijital fiyat", "FIYAT" in var(K.yazilacak(dict(DY, secenek=[["", [], [[99.99, True]]]]), DH, {})))


def toplu(*isler):
    try:
        with contextlib.redirect_stdout(io.StringIO()):          # ::error:: satirlari CI'da sahte uyari olmasin
            K.toplu_kapi([(PL, x) for x in isler])
        return ""
    except SystemExit as e:
        return str(e)


bak("toplu temiz gecer", toplu((ONCE, YENI, None)) == "")
KOTU = dict(YENI, metin=YENI["metin"] + "\nmuseum paper")
bak("toplu bir hatali grubu durdurur", toplu((ONCE, YENI, None), (ONCE, KOTU, None)).startswith("DUR: ilan kapisi 1/2") and "YASAK_IFADE" in toplu((ONCE, KOTU, None)))
R_ = list(YENI["renk"])
bak("renk baska renge bagli", "RENK_BAGI" in toplu((ONCE, dict(YENI, renk=dict(zip(R_, [YENI["renk"][r] for r in R_[1:] + R_[:1]]))), None)))
for i, x in ((4, 0), (5, False)):
    bak(f"kapali secenek {i}", "KAPALI_SECENEK" in toplu((ONCE, dict(YENI, secenek=[[*YENI["secenek"][0][:i], x, *YENI["secenek"][0][i + 1:]], *YENI["secenek"][1:]]), None)))
bak("hata tek satirda", "\n" not in toplu((ONCE, dict(YENI, metin=YENI["metin"] + "\n14\nsizes"), None)))
bak("toplu bos liste durur", toplu().startswith("DUR"))
bak("toplu yeni gorselin yazisi yoksa durur", "GORSEL_OKUNMADI" in toplu((ONCE, dict(YENI, galeri=[dict(YENI["galeri"][0], sha="yok"), *YENI["galeri"][1:]]), None)))

# 4. kapi(): yeni hata durdurur; ilanda zaten duran hata, yalniz bir alan yazan araci durdurmaz
def durdu(*a):
    try:
        K.kapi(*a)
        return False
    except SystemExit:
        return True


eski = boz(P, "sure", "4-7")
bak("kapi temiz gecer", not durdu(P))
bak("kapi hatali durur", durdu(eski))
bak("kapi eski hata gecer", not durdu(eski, eski))
bak("kapi yeni hata durur", durdu(boz(eski, "aciklama", "arrives on time"), eski))
iki = boz(P, "aciklama", "museum shop")
bak("kapi ayni turden ikinci hata durur", durdu(boz(iki, "aciklama", "museum paper"), iki) and not durdu(iki, iki))
bak("kapi gorsel sirasi degisince eski hata gecer", not durdu(dict(boz(P, "gizli", "museum"), gorsel=boz(P, "gizli", "museum")["gorsel"][1:]), boz(P, "gizli", "museum")))
okunmadi = dict(P, gorsel=[dict(P["gorsel"][0], yazi=None)] + P["gorsel"][1:])
bak("kapi okunmamis gorsel hep durur", durdu(okunmadi, okunmadi))

# 5. uc yedek bicimi ayni hali verir; komutun cikis kodu dogru
A = {"materials": P["malzeme"], "title": P["baslik"], "tags": P["etiket"], "listing_type": "physical", "processing_min": 5, "processing_max": 10}
soru = [dict(question_text=q["ad"], question_type=q["tur"], required=q["zorunlu"], max_allowed_characters=q["sinir"], instructions=q["yonerge"], options=[{"label": s} for s in q["secim"]]) for q in P["soru"]]
cev = {d: dict(title=t["baslik"], description=t["aciklama"]) for d, t in P["ceviri"].items()}
Y = {f"{P['no']}_{i:02d}": g["yazi"] for i, g in enumerate(P["gorsel"], 1)}
bicim = {"etsy": dict(A, listing_id=int(P["no"]), description=P["aciklama"], personalization=dict(personalization_questions=soru), translations=dict(cev, pt=None),
                      images=[dict(rank=i, alt_text=g["alt"]) for i, g in enumerate(P["gorsel"], 1)], _secenek=[dict(sec={"Size": b, "Primary color": r}, fiyat=f) for b, r, f in P["secenek"]]),
         "poster": dict(listing_id=P["no"], alan=dict(A, description=P["aciklama"]), soru=soru, ceviri=cev, gorsel=[dict(sira=i, alt=g["alt"]) for i, g in enumerate(P["gorsel"], 1)],
                        secenek=[[b, r, "", f, 999, True, 1] for b, r, f in P["secenek"]]),
         "tekburc": dict(listing_id=P["no"], alan=A, aciklama=P["aciklama"], soru=soru, ceviri=cev, gorsel=[[i, 0, g["alt"]] for i, g in enumerate(P["gorsel"], 1)],
                         secenek=[dict(oz=[[513, "Size", None, b], [200, "Primary color", None, r]], fiyat=f) for b, r, f in P["secenek"]])}
for ad, x in bicim.items():
    bak(f"bicim {ad}", K.hal(x, Y) == P, [k for k in P if K.hal(x, Y)[k] != P[k]])
with tempfile.TemporaryDirectory() as t:
    t = Path(t)
    (t / "yazi.json").write_text(json.dumps(Y))
    for ad, x, bek in (("temiz", bicim["etsy"], 0), ("hatali", dict(bicim["etsy"], title="Leo Wall Art"), 1)):
        (t / "y.json").write_text(json.dumps([x]))
        r = subprocess.run([sys.executable, K.__file__, str(t / "y.json"), "--yazi", str(t / "yazi.json")], capture_output=True, text=True)
        bak(f"komut {ad}", r.returncode == bek and "SONUC: 1 ilan" in r.stdout, r.stdout + r.stderr)
    r = subprocess.run([sys.executable, K.__file__, str(t / "y.json"), str(t / "y.json")], capture_output=True, text=True)
    bak("ayni ilan iki kez durur", r.returncode == 1 and "iki kez" in r.stderr, r.stderr[-300:])
    r = subprocess.run([sys.executable, K.__file__, str(t / "y.json"), "--plan", "poster:2"], capture_output=True, text=True)
    bak("plan yedeksiz durur", r.returncode == 1 and "yedegi verilmedi" in r.stderr, r.stderr[-300:])
    # 6. gorsel yazisi kaydi: ayni yazi bir kez, eskisi silinmez
    O.kaydet({"a": "x", "b": "x"}, t / "k.json")
    O.kaydet({"c": "y"}, t / "k.json")
    d = json.loads((t / "k.json").read_text())
    bak("yazi kaydi", d["yazi"] == ["x", "y"] and {k: d["yazi"][i] for k, i in d["gorsel"].items()} == {"a": "x", "b": "x", "c": "y"}, d)

print(f"{'FAIL' if HATA else 'PASS'}: {len(satir)} defter satiri, {len(kaynak)} kural, {len(HATA)} hata")
sys.exit(1 if HATA else 0)
