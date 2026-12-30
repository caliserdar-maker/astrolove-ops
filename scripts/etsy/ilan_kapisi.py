#!/usr/bin/env python3
"""ILAN KAPISI: bir ilanin metni, gorsel yazilari, gorsel aciklamalari, boylari, renkleri, fiyati, basligi, cevirileri ve siparis sistemi birbiriyle AYNI SEYI soyluyor mu?
Etsy istegi YOK, yalniz dosya okur. Serdar 25 Ara 2026: hazirlama "Evet", yazimlara baglama "Evet, bağla".
BAGLI: cift_poster_toplu.py ve dijital_cift_toplu.py, prova ve yaz (toplu_kapi, ilk Etsy isteginden once). geri / kontrol / yedek durmaz.

  ilan_kapisi.py YEDEK.json ...                       kayitli hal (bu depodaki araclarin yedekleri ya da Etsy'nin toplu okumasi)
  ilan_kapisi.py --plan poster:2 YEDEK.json ...       o yedeklere plan uygulaninca yazilacak hal (poster | dijital : grup, metin : hepsi)
Cikti: tek kisa liste (kural, kac ilan, ornek). Cikis 1 = DUR var. --json: ilan ilan dokum.
Her kural docs/HATA_DEFTERI.md'deki en az bir hatayi yakalar (test_ilan_kapisi.py defteri satir satir dener); kalan kurallar eksik / bos kaydi durdurur. Yeni hata = deftere bir satir; test FAIL verirse buraya kural.
Gorsel yazisi: data/ilan_kapisi/gorsel_yazi.json (dosya ozeti -> yazi; gorsel_yazi_oku.py bir kez okur). Yazisi okunmamis gorsel DUR verir. Etsy'nin toplu okumasinda gorsel ozeti yoktur: yazi --yazi ile, Etsy gorsel numarasi anahtariyla verilir.
--plan yazan araclarin kendi on kapilarinin yerine GECMEZ.
Birlestirilen eski kontroller: etsy_common (yasak ifade), boga_basak_ilan (cevirideki eski boy sayisi), siparis_yeni/girdi + ozel (siparis sistemi gercekten calistirilir)."""
import argparse
import collections
import csv
import html
import json
import re
import sys
from pathlib import Path

KOK = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(KOK / "scripts" / "etsy"), str(KOK / "scripts" / "siparis_yeni")]
import etsy_common as E  # noqa: E402
import girdi as G  # noqa: E402
import ozel  # noqa: E402
from boga_basak_ilan import CELISKI  # noqa: E402

KURAL = json.loads((KOK / "data/ilan_kapisi/kural.json").read_text(encoding="utf-8"))
YAZI = KOK / "data/ilan_kapisi/gorsel_yazi.json"
BURC = [b.capitalize() for b in G.BURCLAR]
ESKI_RENK = ("Champagne Ivory", "Warm Parchment")
RENKLER = [r.title() for r in G.RENK] + list(ESKI_RENK)
SAYI = {w: i for i, w in enumerate("ten eleven twelve thirteen fourteen fifteen".split(), 10)}
BOY_SAYI = re.compile(r"\b(\d{1,2}|" + "|".join(SAYI) + r")[\s-]+(?:[a-z][a-z-]*\s+){0,3}(?:sizes?|options)\b", re.I)
RENK_SAYI = re.compile(r"\b(\d{1,2}|six|five)\s+(?:background\s+)?colou?rs\b", re.I)
OLCU = re.compile(r"\b(\d{1,2})\s*[\"″”]?\s*(?:in\s*)?(?:[x×]|by)\s*(\d{1,2})\b|\b(A[2-5])\b")
YASAK = [(ad, rx) for ad, s, rx in E._METIN_RX if s == "KESIN"] + [("archival", re.compile(r"\barchival\b", re.I))]
SOZ = re.compile(r"arrives? on time|within \d+ business days|\d+ to \d+ business days after", re.I)
ISTEGE = re.compile(r"optional personalization|optional names|leave names|leave (?:it|them|both|name\w*)[^.|]{0,20} blank|add optional name", re.I)
PDF = re.compile(r"\b(\d)\s+(?:print-ready\s+)?(?:\d+ dpi\s+)?PDF\b|\ball (\d) high-resolution|\b(\d) print-ready sizes|digital (PDF)\b|your (PDF) files", re.I)
JPG_TEK = re.compile(r"\b(?:one|a single) high[- ]resolution JPG", re.I)
CIFT = re.compile(r"\b(" + "|".join(BURC) + r")\s*(?:&|and)\s*(" + "|".join(BURC) + r")\b", re.I)
ILAN_LINK = re.compile(r"etsy\.com/(?:[a-z-]+/)?listing/(\d+)")


# ---------------------------------------------------------------- ilan turu (YALNIZ numaradan)
def _tablo(ad):
    return csv.DictReader((KOK / "data/pod" / ad).open(encoding="utf-8-sig"))


def aileler():
    a = {r["listing_id"]: ("poster", r["cift"].split("_")) for r in _tablo("pod78_ids.csv")}
    a.update({r["listing_id"]: ("dijital", r["cift"].split("_")) for r in _tablo("dijital78_ids.csv")})
    a.update({r["listing_id"]: ("tek_poster" if r["teslim"] == "baski" else "tek_dijital", [r["burc"]]) for r in _tablo("tek_burc12_ids.csv")})
    a.update({r["listing_id"]: ("ana", []) for r in _tablo("ana_ilan_ids.csv")})
    a.update({r["listing_id"]: ("set" + r["set"], []) for r in _tablo("set_ilan_ids.csv")})
    a.update({r["listing_id"]: ("hayvan", []) for r in _tablo("hayvan_ilan_ids.csv")})
    a.update({r["listing_id"]: ("ozel", []) for r in _tablo("ozel_dijital_ids.csv")})
    plan = json.loads((KOK / "scripts/etsy/ilan_metin_toplu.json").read_text(encoding="utf-8"))["ilanlar"]
    a.update({no: ("takvim", p["kod"].split("_")) for no, p in plan.items() if p["aile"] == "takvim"})
    return a


AILE = aileler()


# ---------------------------------------------------------------- hal: her kaynaktan ayni bicim
def coz(t):
    return html.unescape(str(t or ""))


def _hal(no, alan, aciklama, soru, gorsel, secenek, ceviri):
    aile, burc = AILE.get(str(no), ("diger", []))
    return dict(no=str(no), aile=aile, burc=[b.capitalize() for b in burc], baslik=coz(alan.get("title")), aciklama=coz(aciklama), etiket=[coz(t) for t in alan.get("tags") or []],
                fiziksel=alan.get("listing_type") == "physical", sure=[alan.get("processing_min"), alan.get("processing_max")],
                soru=[dict(ad=coz(q["question_text"]), tur=q["question_type"], zorunlu=bool(q.get("required")), sinir=q.get("max_allowed_characters"),
                           yonerge=coz(q.get("instructions")), secim=[coz(o["label"]) for o in q.get("options") or []]) for q in soru or []],
                malzeme=[coz(m) for m in alan.get("materials") or []], gorsel=gorsel, secenek=secenek, ceviri={d: dict(baslik=coz(t.get("title")), aciklama=coz(t.get("description"))) for d, t in (ceviri or {}).items() if t and d not in ("en", "en-US")})


def _sec(s):
    """[boy, renk, sku, fiyat, ...] ya da {"sec"/"boy"...} -> (boy, renk, fiyat)"""
    if isinstance(s, dict):
        v = {o[1]: o[3] for o in s["oz"]} if "oz" in s else s.get("sec") or s.get("deger") or s
        return v.get("Size") or v.get("boy"), v.get("Primary color") or v.get("renk"), s.get("fiyat")
    return s[0], s[1], s[3]


def hal(x, yazi):
    """Etsy toplu okumasi | cift poster / dijital yedegi (ILAN.json) | tek burc + takvim yedegi"""
    no = x["listing_id"]
    if "alan" not in x:                                     # Etsy'nin kendi bicimi
        g = [dict(alt=coz(i.get("alt_text")), yazi=yazi.get(str(i.get("listing_image_id")), yazi.get(f"{no}_{i['rank']:02d}"))) for i in sorted(x.get("images") or [], key=lambda i: i["rank"])]
        return _hal(no, x, x.get("description"), (x.get("personalization") or {}).get("personalization_questions"), g, [_sec(s) for s in x["_secenek"]] if x.get("_secenek") else None, x.get("translations"))
    a, gg = x["alan"], x.get("gorsel") or []
    g = [dict(alt=coz(i["alt"]), yazi=yazi.get(i.get("sha256") or f"{no}_{i['sira']:02d}")) if isinstance(i, dict) else dict(alt=coz(i[2]), yazi=yazi.get(f"{no}_{i[0]:02d}")) for i in gg]
    s = x.get("secenek")
    if s and not isinstance(s[0], dict) and isinstance(s[0][1], list):
        s = [(None, None, o[0]) for p in s for o in p[2]]      # dijital yedek: [sku, ozellikler, [[fiyat, acik]]]; seceneksiz tek urun
    else:
        s = [_sec(i) for i in s] if s else None
    return _hal(no, dict(a, materials=x.get("malzeme") or a.get("materials")), x["aciklama"] if "aciklama" in x else a.get("description"), x["soru"], g, s, x["ceviri"] if isinstance(x.get("ceviri"), dict) else {})


def planla(tur, grup, kayit, yazi):
    """Yedek + depodaki plan = yazilacak hal. Hesabi yazan araclarin kendi islevleri yapar; dosya ve Etsy gerekmez."""
    out, eksik = [], []
    K = {str(x["listing_id"]): x for x in kayit}
    if tur == "poster":
        import cift_poster_toplu as T
        for c in T.TOPLU["gruplar"][grup] if grup in T.TOPLU["gruplar"] else [grup]:
            P = T.plan_kur(c)
            Y = K.get(P["ilan"])
            if not Y or "ham" not in Y:
                eksik.append(c)
                continue
            T.sec(P)
            b, m = T.B.basliklar(Y, True), {"en": T.B.yeni_metin(Y), **T.B.yeni_ceviri(Y)}
            out.append(dict(Y, alan={**Y["alan"], "title": b["en"], "description": m["en"]}, secenek=T.B.yeni_secenek(Y), gorsel=[dict(g, sira=i + 1) for i, g in enumerate(P["gorseller"])],
                            ceviri={d: dict(t, title=b[d], description=m.get(d, t["description"])) for d, t in Y["ceviri"].items()}))
    elif tur == "dijital":
        import dijital_cift_toplu as T
        for c in T.TOPLU["gruplar"][grup]["ciftler"] if grup in T.TOPLU["gruplar"] else [grup]:
            P = T.plan_kur(c)
            Y = K.get(P["ilan"])
            if not Y or "alan" not in Y:
                eksik.append(c)
                continue
            C = T.ceviri_kur(dict(P, yalniz_ceviri=False), {d: t["description"] for d, t in Y["ceviri"].items()})
            out.append(dict(Y, alan={**Y["alan"], "description": P["aciklama"]}, soru=P["sorular"], gorsel=[dict(g, sira=i + 1) for i, g in enumerate(P["gorseller"])],
                            ceviri={d: dict(t, description=C[d]) for d, t in Y["ceviri"].items()}))
    elif tur == "metin":
        import ilan_metin_toplu as T
        for no, P in T.PLAN["ilanlar"].items():
            if no not in K or "alan" not in K[no]:
                eksik.append(no)
                continue
            H = T.hedef(P, K[no], False)
            out.append(dict(K[no], aciklama=H["metin"], soru=H["soru"], secenek=H["secenek"]))
    else:
        raise SystemExit(f"DUR: bilinmeyen plan {tur}")
    if eksik:
        raise SystemExit(f"DUR: su ilanlarin yedegi verilmedi: {', '.join(eksik)}")
    return [hal(x, yazi) for x in out]


# ---------------------------------------------------------------- kurallar
def boylar(h):
    q = next((q["secim"] for q in h["soru"] if q["ad"] == "Size" and q["secim"]), None)
    return list(dict.fromkeys(q or [s[0] for s in h["secenek"] or [] if s[0]]))


def renkler(h):
    q = [q["secim"] for q in h["soru"] if q["secim"] and "color" in q["ad"].lower()]
    return list(dict.fromkeys([r for s in q for r in s] + [s[1] for s in h["secenek"] or [] if s[1]]))


def olculer(t):
    return {(m[1] + "x" + m[2]) if m[1] else m[3] for m in OLCU.finditer(t or "")}


def sayi(m):
    return int(m) if m.isdigit() else {**SAYI, "five": 5, "six": 6}[m.lower()]


def siparis_dene(h):
    """Siparis sisteminin kendisi: formdaki her boy ve her renk sahte sipariste taninmali."""
    if h["aile"] == "ozel":
        u = ozel.urun(G._ben(), h["no"])
        ist = [(q["question_text"], [o["label"] for o in q.get("options") or []], q.get("max_allowed_characters")) for q in ozel.SORU[u]]
        return [] if [(q["ad"], q["secim"], q["sinir"]) for q in h["soru"]] == ist else [f"form sorulari siparis sistemindekiyle ayni degil ({u})"]
    if h["aile"] in ("diger", "takvim"):                      # hazir dosya; eski takvimlerin siparis yolu burada denenmez
        return []
    B, R, out = boylar(h) or [None], [s for s in dict.fromkeys(s[1] for s in h["secenek"] or []) if s], []
    listeler = {q["ad"]: q["secim"] for q in h["soru"] if q["secim"]}
    anahtar = next((a for a in listeler if "color" in a.lower()), None)
    dene = [(b, None) for b in B] + [(None, r) for r in renkler(h)]
    for b, r in dene:
        v = {}
        for q in h["soru"]:
            ad = q["ad"].lower()
            s = q["secim"]
            v[q["ad"]] = s[0] if s else "Two Signs, One Bond" if "message" in ad else "June 14" if "date" in ad else "Liam" if v and any(x == "Olivia" for x in v.values()) else "Olivia"
        if h["secenek"]:
            v.update({"Size": B[0], "Primary color": R[0]} if R else {"Size": B[0]})
        if b:
            v["Size"] = b
        if r:
            v.update({a: r for a in ("Primary color", anahtar) if a in v})
        elif anahtar and R:
            v[anahtar] = v["Primary color"]
        try:
            G.oku({"kaynak": "sahte", "kalemler": [{"listing_id": int(h["no"]), "adet": 1, "varyasyon": [{"ad": a, "deger": d} for a, d in v.items() if d is not None]}]})
        except G.Dur as e:
            out.append(f"{b or r or 'form'}: {e}")
    return sorted(set(out))


def denetle(h):
    """hal -> [(kural, onem, ayrinti)]; onem DUR | UYARI"""
    H, form_boy, form_renk = [], boylar(h), renkler(h)
    alt, gy = [g["alt"] for g in h["gorsel"]], [g["yazi"] or "" for g in h["gorsel"]]
    metin = ILAN_LINK.sub("", re.split(r"\nMORE (?:FOR|FROM) ", h["aciklama"])[0])          # magaza ici link basliklari baska burclari anar
    yer = [("baslik", h["baslik"]), ("aciklama", h["aciklama"]), ("etiket", " | ".join(h["etiket"])), ("malzeme", " | ".join(h["malzeme"])), *((f"{i}. gorselin gizli aciklamasi", t) for i, t in enumerate(alt, 1)), *((f"{i}. gorselin yazisi", t) for i, t in enumerate(gy, 1)),
           *((f"form: {q['ad']}", q["ad"] + " " + q["yonerge"]) for q in h["soru"])]

    cev = [(f"{d} ceviri {ne}", t[ne]) for d, t in h["ceviri"].items() for ne in ("baslik", "aciklama")]

    def bul(kural, ayrinti, onem="DUR"):
        if (kural, onem, ayrinti) not in H:
            H.append((kural, onem, ayrinti))

    okunmamis = [i for i, g in enumerate(h["gorsel"], 1) if g["yazi"] is None]
    if okunmamis:
        bul("GORSEL_OKUNMADI", f"yazisi okunmamis gorsel: {okunmamis}")
    elif not any(re.search(r"[A-Za-z]{4}", t) for t in gy):
        bul("GORSEL_OKUNMADI", "hicbir gorselde yazi yok")
    if h["aile"] == "diger" and h["no"] not in KURAL["ailesiz"]:
        bul("AILE_BILINMIYOR", "ilan data/pod tablolarinda yok; hangi urun oldugu bilinmeden denetlenemez")
    bos = [k for k in ("baslik", "aciklama", "etiket", "gorsel") + (("soru",) if h["aile"] != "diger" else ()) if not h[k]]
    dil = [d for d in KURAL["ceviri_dil"] if h["aile"] in ("poster", "dijital") and not all(h["ceviri"].get(d, {}).get(k) for k in ("baslik", "aciklama"))]
    if bos or dil:
        bul("EKSIK_ALAN", f"bos: {', '.join(bos + [d + ' ceviri' for d in dil])}")
    S = [(b, r) for b, r, _ in h["secenek"] or []]
    if len(S) != len(set(S)) or len(S) != len({b for b, _ in S}) * len({r for _, r in S}):
        bul("SECENEK_EKSIK", "her boyun her rengi bir kez yok")
    # boylar
    kisa = [G.olcu_coz(b) for b in form_boy]
    if form_boy:
        for ad, t in yer:
            for m in BOY_SAYI.finditer(t):
                if sayi(m[1]) != len(form_boy) and not (h["aile"] == "tek_dijital"):
                    bul("BOY_SAYISI", f"{ad}: \"{m[0]}\", formda {len(form_boy)} boy")
            fazla = {o for o in olculer(t) if G.olcu_coz(o)} - set(kisa)
            if fazla:
                bul("BOY_YOK", f"{ad}: {', '.join(sorted(fazla))} yaziyor, formda yok")
        for b in form_boy:
            if G.olcu_coz(b) in KURAL["kaldirilan_boy"]:
                bul("KALDIRILAN_BOY", f"formda {b} hala seciliyor")
        for ad, t in cev:
            c = ({x[0] for x in CELISKI.finditer(t)} if len(form_boy) == 13 else set()) | ({o for o in olculer(t) if G.olcu_coz(o)} - set(kisa))
            if c:
                bul("CEVIRI_BOY", f"{ad}: {', '.join(sorted(c))}, formda yok")
    elif h["aile"] == "tek_dijital":
        a, b = {o for o in olculer(metin) if o[0] == "A"}, {o for t in gy for o in olculer(t) if o[0] == "A"}
        if a and b and a != b:
            bul("BOY_METIN_GORSEL", f"metin {', '.join(sorted(a))}, gorsel {', '.join(sorted(b))}")
    # renkler
    if form_renk:
        for ad, t in yer + cev:
            for m in RENK_SAYI.finditer(t):
                if sayi(m[1]) != len(form_renk):
                    bul("RENK_SAYISI", f"{ad}: \"{m[0]}\", formda {len(form_renk)} renk")
            y = [r for r in RENKLER if r.lower() in t.lower() and r.lower() not in (x.lower() for x in form_renk)]
            if y:
                bul("RENK_YOK", f"{ad}: {', '.join(y)} var, formda yok")
        gor = " ".join(alt + gy).lower()
        y = [r for r in form_renk if r.lower() not in gor]
        if y and sum(r.lower() in gor for r in RENKLER) >= 3:
            bul("RENK_GORSELDE_YOK", f"formdaki {', '.join(y)} hicbir gorselde yok")
    # burclar (dogrusu ilan numarasindan; basliktan tahmin yok)
    if h["burc"]:
        kendi = set(h["burc"])
        ornek = re.compile(r"\b(" + "|".join(b for b in BURC if b not in kendi) + r")\b", re.I)
        tekli = h["aile"].startswith("tek_")                  # tek burcta 12 sembol halkasi obur burclari anar
        for ad, t in [("baslik", h["baslik"])] + ([] if tekli else [("aciklama", metin)]) + [y for y in yer if "gorselin" in y[0]]:
            if h["aile"] == "takvim":                         # takvim baska burclari da anar (tutulma, dolunay): yalniz "X & Y" cifti denetlenir
                t = " ".join(m[0] for m in CIFT.finditer(t) if {m[1].capitalize(), m[2].capitalize()} != kendi)
            elif tekli and "gorselin" in ad and (any(re.search(b, t, re.I) for b in kendi) or len({x.lower() for x in ornek.findall(t)}) > 1):   # 12 sembol halkasi
                continue
            for m in sorted({x.capitalize() for x in ornek.findall(t)}):
                bul("YANLIS_BURC", f"{ad}: {m}, ilan {' & '.join(h['burc'])}")
        for ad, t in [("baslik", h["baslik"]), ("aciklama", metin)]:
            if [b for b in kendi if not re.search(rf"\b{b}\b", t, re.I)]:
                bul("YANLIS_BURC", f"{ad}: {' & '.join(h['burc'])} gecmiyor")
        for d, t in h["ceviri"].items():
            if t["baslik"] and d in KURAL["burc_dil"] and [b for b in kendi if not re.search(KURAL["burc_dil"][d][b], t["baslik"], re.I)]:
                bul("YANLIS_BURC", f"{d} ceviri basligi: {' & '.join(h['burc'])} gecmiyor")
        isim = [q["ad"] for q in h["soru"] if q["tur"] == "text_input" and "name" in q["ad"].lower()]
        if not tekli and [sorted(b for b in BURC if b.lower() in q.lower()) for q in isim] != [[b] for b in h["burc"]]:
            bul("KUTU_ADI", f"isim kutulari {isim}, ilan {' & '.join(h['burc'])}")
        if len(kendi) == 2 or h["aile"] == "poster":          # ayni burclu dijitalde "Virgo Zodiac Couple" dogru anlatim
            a, b = h["burc"]
            fazla = re.compile(r"(?<!and )(?<!& )(?<!" + a + r" )\b(" + a + "|" + b + r")\s+zodiac (?:couple|printable)\b", re.I)
            for ad, t in [("baslik", h["baslik"]), ("aciklama", metin)]:
                for m in fazla.finditer(t):
                    bul("FAZLA_BURC", f"{ad}: \"{m[0]}\" yalniz bir burcu anlatiyor")
            fark = {}
            for d, t in h["ceviri"].items():
                n = [len(re.findall(KURAL["burc_dil"][d][x], t["baslik"], re.I)) for x in (a, b)] if d in KURAL["burc_dil"] else [0, 0]
                if n[0] != n[1]:
                    fark.setdefault(f"{a} {n[0]}, {b} {n[1]} kez", []).append(d)
            for n, d in fark.items():
                bul("FAZLA_BURC", f"ceviri basliginda {n} ({', '.join(d)})")
    # isim kutusu ve dosya sozu
    isim = [q for q in h["soru"] if q["tur"] == "text_input" and "name" in q["ad"].lower()]
    if isim and all(q["zorunlu"] for q in isim):
        for ad, t in yer:
            for m in ISTEGE.finditer(t):
                bul("ISIM_ZORUNLU", f"{ad}: \"{m[0]}\", formda isim zorunlu")
    if JPG_TEK.search(metin):
        for ad, t in yer:
            for m in PDF.finditer(t if ad != "aciklama" else ""):
                bul("DOSYA_SOZU", f"{ad}: \"{m[0]}\", teslim edilen 1 JPG")
    if h["aile"] == "takvim":
        for q in isim:
            if (q["sinir"] or 9999) > KURAL["takvim_isim_azami"]:
                bul("KUTU_SINIRI", f"\"{q['ad']}\" {q['sinir']} karakter aliyor, takvime en cok {KURAL['takvim_isim_azami']} sigiyor")
    for ad, t in yer:
        for e in KURAL["eski_cumle"]:
            for m in re.finditer(e["ara"], t, re.I) if h["aile"] in e.get("aile", [h["aile"]]) else ():
                bul("ESKI_CUMLE", f"{ad}: \"{m[0]}\" ({e['neden']})")
    m, t = re.search(r"example: ([A-Z][a-z]{2}) (\d+)", metin), re.search(r"\(([A-Z][a-z]{2}) (\d+) to ([A-Z][a-z]{2}) (\d+)", metin)
    if m and t and not ((m[1] == t[1] and int(m[2]) >= int(t[2])) or (m[1] == t[3] and int(m[2]) <= int(t[4]))):
        bul("ORNEK_TARIH", f"ornek tarih {m[1]} {m[2]}, burcun tarihi {t[1]} {t[2]} - {t[3]} {t[4]}")
    # siniri siparis sisteminden fazla olan kutu
    if h["aile"] in ("poster", "dijital", "tek_poster", "tek_dijital", "ana", "set3", "set2", "hayvan"):
        for q in h["soru"]:
            azami = G.MESAJ_AZAMI if re.search("message|note|date", q["ad"], re.I) else G.ISIM_AZAMI
            if q["tur"] == "text_input" and (q["sinir"] or 9999) > azami:
                bul("KUTU_SINIRI", f"\"{q['ad']}\" {q['sinir']} karakter aliyor, siparis sistemi en cok {azami}")
    if h["fiziksel"] and h["aile"] not in ("diger", "takvim") and not h["secenek"]:
        bul("FORM_OKUNMADI", "boy, renk ve fiyat listesi kayitta yok")
    else:
        for x in siparis_dene(h):
            bul("SIPARIS_SISTEMI", x)
    # fiyat
    F = collections.defaultdict(set)
    for b, _, f in h["secenek"] or []:
        F[G.olcu_coz(b or "") or b or ""].add(f or 0)
    for b, f in F.items():
        ist = KURAL["fiyat"].get(h["aile"], {}).get(b)
        if not all(f):
            bul("FIYAT", f"{b} fiyati bos")
        elif len(f) > 1:
            bul("FIYAT", f"{b} renge gore farkli: {sorted(f)}")
        elif ist and f != {ist}:
            bul("FIYAT", f"{b} {min(f)}, ailenin fiyati {ist}")
    var = {f"{f:.2f}" for s in F.values() for f in s if f}
    for ad, t in yer:
        y = {x for x in re.findall(r"\$\s?(\d+\.\d\d)", t)} - var
        if y:
            bul("FIYAT", f"{ad}: ${', $'.join(sorted(y))} yaziyor, formda yok")
    # sozler ve ifadeler
    for ad, t in yer + cev:
        for k, rx in YASAK + ([("RU", E.RU_YASAK)] if ad.startswith("ru ceviri") else []):
            if not (ad.endswith("yazisi") and "tire" in k):           # okuyucu ayrac cizgisini tire saniyor
                for m in rx.finditer(t):
                    bul("YASAK_IFADE", f"{ad}: \"{m[0]}\" ({k}) ... {t[max(0, m.start() - 15):m.end() + 15]!r}")
        for m in SOZ.finditer(t) if h["fiziksel"] else ():
            bul("TESLIM_SOZU", f"{ad}: \"{m[0]}\"")
    m = re.search(r"US orders are printed in the US(.{0,60})", metin, re.S)
    if m and "A4" in kisa and "A4" not in m[1]:
        bul("A4_ABD", "\"US orders are printed in the US\": A4 Avrupa'da basiliyor")
    if h["aile"].startswith("tek_") or h["aile"] in ("poster", "dijital"):
        for ne, rx in (("onizleme", r"\bpreview\b"), ("iade", r"\breturn")) + ((("kargo", r"\bship"),) if h["fiziksel"] else ()):
            if not re.search(rx, re.sub(r"preview images", "", metin), re.I):
                bul("EKSIK_BILGI", f"aciklamada {ne} bilgisi yok")
    if h["aile"] in ("poster", "tek_poster", "ana", "set2", "set3") and h["sure"] != KURAL["hazirlik_gunu"]:
        bul("HAZIRLIK_SURESI", f"{h['sure'][0]}-{h['sure'][1]} is gunu, olmasi gereken {KURAL['hazirlik_gunu'][0]}-{KURAL['hazirlik_gunu'][1]}")
    if not all(alt) and alt:
        bul("BOS_GIZLI_ACIKLAMA", f"gorsel {[i for i, t in enumerate(alt, 1) if not t]}", "UYARI")
    if len(h["baslik"]) > 140 or len(h["etiket"]) > 13 or any(len(t) > 20 for t in h["etiket"]):
        bul("ETSY_SINIRI", "baslik 140, etiket 13 adet / 20 karakter sinirini asiyor")
    if h["no"] in ILAN_LINK.findall(h["aciklama"]):
        bul("KENDI_LINKI", "ilan kendine link veriyor")
    c = collections.Counter(re.sub(r"^[^\w]+", "", s).strip() for s in re.split(r"(?<=[.!?])\s+|\n", metin))
    c["cizim beyani"] = len(re.findall(r"symbol is an original[^.]{0,30} AstroLoveArt design", metin))
    c.update(f"link {x}" + " " * 30 for x in ILAN_LINK.findall(h["aciklama"]))
    y = [s.strip() for s, n in c.items() if n > 1 and (len(s) > 30 or s == "cizim beyani")]
    if y:
        bul("TEKRAR", f"iki kez yazilmis: \"{y[0][:70]}\"", "UYARI")
    return H


def kapi(yeni, onceki=None):
    """Yazan arac icin: yazimdan hemen once cagrilir. onceki verilirse ilanda ZATEN var olan hata durdurmaz (yalniz bir alan yazan araclar), yeni hata durdurur."""
    def iz(k, a):
        return k, re.sub(r"\d+\. gorselin", "gorselin", a)          # gorsel sira degistirmis olabilir
    eski = {iz(k, a) for k, _, a in denetle(onceki)} if onceki else set()
    dur = [f"{k}: {a}" for k, o, a in denetle(yeni) if o == "DUR" and (k in ("GORSEL_OKUNMADI", "AILE_BILINMIYOR", "EKSIK_ALAN") or iz(k, a) not in eski)]
    if dur:
        raise SystemExit(f"DUR: ilan kapisi {yeni['no']}: " + " | ".join(dur))


def yazilacak(Y, H, yazi):
    """Yazan aracin GERCEK hedefi (hedef_yeni) + yazmadigi alanlar icin yedek -> hal"""
    m = H["metin"] if isinstance(H["metin"], dict) else {"en": H["metin"], **H["ceviri"]}
    b = H.get("baslik") or {}
    x = dict(Y, alan={**Y["alan"], "title": b.get("en", Y["alan"]["title"]), "description": m["en"]}, soru=H.get("soru") or Y["soru"], secenek=H.get("secenek") or Y.get("secenek"),
             gorsel=[dict(sira=i, alt=g["alt"], sha256=g["sha"]) for i, g in enumerate(H["galeri"], 1)],
             ceviri={d: dict(t, title=b.get(d, t["title"]), description=m.get(d, t["description"])) for d, t in Y["ceviri"].items()})
    return hal(x, yazi)


def toplu_kapi(isler):
    """isler: [(plan, (yedek, yeni hedef, eski hedef))]. Bir ilan bile tutmazsa grubun HICBIR ilanina yazilmaz; butun hatalar bir kerede yazilir."""
    yazi, kotu = yazilar(), []
    for _, (Y, yeni, *_) in isler:
        h = yazilacak(Y, yeni, yazi)
        s = [f"{k}: {a}" for k, o, a in denetle(h) if o == "DUR"]
        s += [f"RENK_BAGI: {r} secilince {i + 1}. gorsel cikiyor, o gorselde {r} yazmiyor" for r, i in (yeni.get("renk") or {}).items()
              if r.lower() not in (h["gorsel"][i]["alt"] + " " + (h["gorsel"][i]["yazi"] or "")).lower()]
        kapali = sorted({f"{x[0]} {x[1]}" for x in yeni.get("secenek") or [] if not (x[4] and x[5])})
        if kapali:
            s.append(f"KAPALI_SECENEK: satin alinamiyor: {', '.join(kapali[:6])} ({len(kapali)})")
        if s:
            kotu.append(" ".join(f"{h['no']}: {' | '.join(s)}".split()))        # tek satir: ::error:: satir sonunda kesilir
    for x in kotu:
        print("::error::ilan kapisi " + x)
    if kotu or not isler:
        raise SystemExit(f"DUR: ilan kapisi {len(kotu)}/{len(isler)} ilani durdurdu, hicbir ilana yazilmadi. " + "; ".join(kotu)[:1500])
    E.log(f"ilan kapisi: {len(isler)} ilan PASS")


# ---------------------------------------------------------------- komut
def yazilar():
    d = json.loads(YAZI.read_text(encoding="utf-8")) if YAZI.is_file() else {"yazi": [], "gorsel": {}}
    return {k: d["yazi"][i] for k, i in d["gorsel"].items()}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("dosya", nargs="+")
    ap.add_argument("--plan", default="")
    ap.add_argument("--yazi", nargs="*", default=[], help="ek gorsel yazisi: {\"<ilan>_<sira>\" ya da ozet: yazi}")
    ap.add_argument("--json", default="")
    a = ap.parse_args(argv)
    yazi, kayit = yazilar(), []
    for y in a.yazi:
        yazi.update(json.loads(Path(y).read_text(encoding="utf-8")))
    for y in a.dosya:
        d = json.loads(Path(y).read_text(encoding="utf-8"))
        kayit += d if isinstance(d, list) else [d] if "listing_id" in d else list(d.values())
    no = [str(x["listing_id"]) for x in kayit]
    if len(no) != len(set(no)):
        raise SystemExit(f"DUR: ayni ilan iki kez verildi: {sorted({n for n in no if no.count(n) > 1})[:5]}")
    H = planla(*(a.plan.split(":") + [""])[:2], kayit, yazi) if a.plan else [hal(x, yazi) for x in kayit]
    S = {h["no"]: denetle(h) for h in H}
    if a.json:
        Path(a.json).write_text(json.dumps(S, ensure_ascii=False, indent=1), encoding="utf-8")
    T = collections.defaultdict(list)
    for no, s in S.items():
        for k, o, x in s:
            T[o, k].append((no, x))
    durdu = {no for (o, _), v in T.items() if o == "DUR" for no, _ in v}
    for (o, k), v in sorted(T.items(), key=lambda t: (t[0][0], -len({n for n, _ in t[1]}))):
        print(f"{o:5} {k:18} {len({n for n, _ in v}):3} ilan | or. {v[0][0]} {v[0][1]}")
    print(f"SONUC: {len(S)} ilan, {len(durdu)} DUR, {len(S) - len(durdu)} gecti")
    return 1 if durdu or not S else 0


if __name__ == "__main__":
    sys.exit(main())
