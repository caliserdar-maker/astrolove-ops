# -*- coding: utf-8 -*-
"""v6 kapilari (ONERI v6 bolum 6): K1-K9 + altin j (oge basina) + PDF'ten sayim (K2/K3) + bagli isim alani (K7).
Her kapi PASS / FAIL dondurur; bilinen FAIL ornekleri test_v6_g1g2.py'de.
Kullanim: python kapi_v6.py --cikti DIZIN --maske-cikti DIZIN [--j]   (once g1_v6 / g2_v6 normal ve --maske uretimi)"""
import argparse
import ctypes
import json
import os
import re
import sys
from collections import Counter, defaultdict

KOK = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, KOK)
sys.path.insert(0, os.path.dirname(KOK))
REPO = os.path.abspath(os.path.join(KOK, "..", "..", "..", ".."))

BURCLAR = ["Aries", "Taurus", "Gemini", "Cancer", "Leo", "Virgo", "Libra", "Scorpio", "Sagittarius", "Capricorn",
           "Aquarius", "Pisces"]


# ---------------------------------------------------------------- metin cikarimi
def sayfa_metinleri(yol):
    import pypdfium2 as pdfium
    d = pdfium.PdfDocument(yol)
    out = []
    for i in range(len(d)):
        tp = d[i].get_textpage()
        out.append(tp.get_text_range().replace("\r", ""))
        tp.close()
    d.close()
    return out


def duz(t):
    return re.sub(r"\s+", " ", t.replace("\ufffe", "").replace("\u00ad", "")).strip()


# ---------------------------------------------------------------- K6 yasak ifade
YASAK = [r"\byou will\b", r"\bthe stars say\b", r"\bdestined\b", r"\bmeant to be\b", r"\beasiest\b", r"\bbest match\b",
         r"\bhe\b", r"\bshe\b", r"\bhim\b", r"\bher\b", r"\bhis\b", r"\bhers\b", r"\bherself\b", r"\bhimself\b",
         r"\bboyfriend", r"\bgirlfriend", r"\bhusband", r"\bwife\b", r"\bwives\b", r"love languages?\b",
         r"\bnewlywed", r"\u2014", r"\u2013", r"\bpersonali[sz]ed\b", r"\bpremium\b", r"\blong[- ]lasting\b",
         r"hahnem", r"\bgiclee\b", r"\bAI\b", r"artificial intelligence", r"\bgenerated\b",
         r"\b(?:%s) will\b" % "|".join(BURCLAR), r"\bcompatibility score\b", r"\b\d+ ?% (?:compatible|match)"]


def k6(metinler):
    bul = []
    for ad, t in metinler.items():
        for p in YASAK:
            for m in re.finditer(p, t, flags=re.I if p not in (r"\bAI\b",) else 0):
                bul.append((ad, p, t[max(0, m.start() - 40):m.end() + 40]))
    return dict(PASS=not bul, bulgu=bul[:50], n=len(bul))


# ---------------------------------------------------------------- K1 sablon
EDAT_AN = ("Aries", "Aquarius")


def k1(metinler, a="PISCES", b="SCORPIO"):
    import icerik as I
    bul = []
    for ad, t in metinler.items():
        for m in re.finditer(r"[{}]", t):
            bul.append((ad, "cozulmemis sablon", t[max(0, m.start() - 30):m.end() + 30]))
        for s in BURCLAR:
            yanlis = (r"\ba %s\b" % s) if s in EDAT_AN else (r"\ban %s\b" % s)
            for m in re.finditer(yanlis, t):
                bul.append((ad, "edat", t[max(0, m.start() - 20):m.end() + 20]))
        for m in re.finditer(r"Start at (\w+), count (\w+) signs around the zodiac wheel and you land on (\w+)\.", t):
            bas, n, son = m.groups()
            beklenen = I.sayim(a, b)[0]
            if m.group(0) != beklenen:
                bul.append((ad, "sayim", m.group(0) + " != " + beklenen))
        if a == b and re.search(r"your %s and your %s" % (I.AD[a], I.AD[a]), t):
            bul.append((ad, "ayni burc", ""))
    say = sum(len(re.findall(r"Start at \w+, count", t)) for t in metinler.values())
    return dict(PASS=not bul, bulgu=bul[:30], sayim_cumlesi=say)


# ---------------------------------------------------------------- K8 burc adi sizintisi
def k8(sayfa_metin, a_ad, b_ad, kayit=None):
    """sayfa_metin: [(etiket, metin)] yalniz kapsamdaki sayfalar. kayit verilirse (KARARLAR_20261219_12) altin tekil isaret
    kayitlarindaki burc da ciftte olmali (isaret gorsel oldugu icin metinde gorunmez; siluetin burca uydugunu kimlik kapisi olcer)."""
    bul = []
    for et, t in sayfa_metin:
        for s in BURCLAR:
            if s in (a_ad, b_ad):
                continue
            if re.search(r"\b%s\b" % s, t):
                bul.append((et, s))
    for r in kayit or []:
        if r["tur"] == "isaret" and r.get("burc", "").title() not in (a_ad, b_ad):
            bul.append((f"isaret s{r['sayfa']}", r.get("burc")))
    return dict(PASS=not bul, bulgu=bul, sayfa=len(sayfa_metin))


# ---------------------------------------------------------------- K5 tekrar
DURAK = set("""a an the and or of to for in on at by with your you my me i we us our it its is are be this that one two
three good just make made some any all from as up out into over about after before every each than then so if not no
night day time favorite together both under back first place plan minute five tiny late dark choose show make
where even small start ten away put around""".split())


def _kelime(t):
    return [w.rstrip("s") for w in re.findall(r"[a-z']+", t.lower()) if w not in DURAK and len(w) > 2]


def _cumleler(t):
    return [s.strip().lower() for s in re.split(r"(?<=[.!?])\s+", t) if len(s.split()) >= 6]


def _incelendi():
    y = os.path.join(KOK, "k5_incelendi.json")
    if not os.path.exists(y):
        return set()
    return {(a, b) for a, b, *_ in json.load(open(y, encoding="utf-8"))["ciftler"]}


def _norm(t):
    return re.sub(r"\s+", " ", re.sub(r"[^a-z0-9' ]+", " ", t.lower().replace("\u2019", "'"))).strip()


def k5(ogeler, kupon_date, incelendi=None, sayfalar=None):
    """ogeler: [(grup, metin)] ayni urun + iki urun. kupon_date: [(tur, metin)] tur 'kupon' / 'date'.
    (a) normalize metin birebir tekrar 0; (b) 6+ kelimelik ayni cumle iki farkli ogede 0;
    (c) kupon <-> date night: ortak NADIR icerik kelimesi (havuzda en cok 4 ogede gecen) = aday; aday listesi raporda ve
    her biri icin FAIL (bilinen FAIL: playlist / picnic / coffee / movie ciftleri)."""
    incelendi = _incelendi() if incelendi is None else incelendi
    bul = dict(birebir=[], cumle=[], kupon_date=[])
    gor = defaultdict(list)
    for g, m in ogeler:
        gor[re.sub(r"\W+", " ", m.lower()).strip()].append(g)
    bul["birebir"] = [(k, v) for k, v in gor.items() if len(v) > 1]
    cs = defaultdict(set)
    for i, (g, m) in enumerate(ogeler):
        for s in _cumleler(m):
            cs[s].add(i)
    bul["cumle"] = [(s, sorted(v)) for s, v in cs.items() if len(v) > 1]
    df = Counter()
    kel = []
    for tur, m in kupon_date:
        k = set(_kelime(m.replace("Good for", "")))
        kel.append((tur, m, k))
        df.update(k)
    for i, (t1, m1, k1_) in enumerate(kel):
        for t2, m2, k2_ in kel[i + 1:]:
            if {t1, t2} != {"kupon", "date"}:
                continue
            ortak = {w for w in k1_ & k2_ if df[w] <= 4}
            if ortak and (m1, m2) not in incelendi:
                bul["kupon_date"].append((m1, m2, sorted(ortak)))
            elif ortak:
                bul.setdefault("incelendi", []).append((m1, m2))
    # (d) DI-12: oge cumlesi (6+ kelime) sabit sayfa metninde (icindekiler, nasil, burclar, kitapcik, takvim) birebir 0
    if sayfalar is not None:
        bul["sayfa"] = []
        ns = [(ad, " " + _norm(t) + " ") for ad, t in sayfalar]
        for g, m in ogeler:
            for c_ in _cumleler(m):
                n_ = _norm(c_)
                for ad, t in ns:
                    if " " + n_ + " " in t:
                        bul["sayfa"].append((g, c_, ad))
    inc = bul.pop("incelendi", [])
    return dict(PASS=not any(bul.values()), incelendi_n=len(inc), **{k: v[:40] for k, v in bul.items()},
                n={k: len(v) for k, v in bul.items()})


# ---------------------------------------------------------------- K2 / K3 PDF'ten sayim
def g1_say(ana_t, bonus_t):
    tum = "\n".join(ana_t)
    mektup = set()
    etiket = set()
    tk = set()
    for t in ana_t:
        for m in re.finditer(r"No\. (\d+) of (\d+)", t):
            mektup.add(int(m.group(1)))
        if re.search(r"Letters \d+ to \d+", t):                 # yalniz takip sayfalari (alt bilgi)
            tk |= {int(x) for x in re.findall(r"(?m)^(\d{1,3})\s", t)}
        for m in re.finditer(r"No\. (\d+)\s*·", t):
            etiket.add(int(m.group(1)))
    bonus = "\n".join(bonus_t)
    return dict(
        g1_mektup=len(mektup), g1_etiket_esli=len(etiket),
        g1_takip=len(tk),
        g1_hafta=len(set(re.findall(r"WEEK (\d+)", bonus))),
        g1_bos_mektup=len(set(re.findall(r"Your own letter (\d+) of 24", bonus))),
        g1_kagit=len(re.findall(r"Letter paper:", bonus)),
        g1_ozel_gun=sum(1 for t in bonus_t if "Occasion sets" in t for _ in re.findall(r"Letters No\.", t)),
        g1_soru_baslik=len(set(int(x) for t in bonus_t if "Writing prompts" in t for x in re.findall(r"No\. (\d+)\s*·", t))),
        g1_icine=len(set(int(x) for t in bonus_t if "What to put inside" in t for x in re.findall(r"No\. (\d+)\s", t))),
    )


def g2_say(ana_t, bonus_t):
    nolar = set()
    for t in ana_t + bonus_t:
        if "Coupon tracker" in t:
            continue
        nolar |= {int(x) for x in re.findall(r"No\. (\d+)", t)}
    tk = set()
    for t in ana_t:
        if re.search(r"Coupons \d+ to \d+", t):
            tk |= {int(x) for x in re.findall(r"(?m)^(\d{1,3})\s", t)}
    takip = len(tk & set(range(1, 1000)))
    bonus = "\n".join(bonus_t)
    return dict(g2_numarali=len(nolar), g2_hazir=len([n for n in nolar if n <= 170]),
                g2_takip=takip, g2_date=len(set(re.findall(r"Idea (\d+) of 52", bonus))),
                g2_soru_kart=sum(len(set(re.findall(r"(\d+) / 12", t))) for t in bonus_t))


# ---------------------------------------------------------------- K7 bagli alan (PDFium = Chrome PDF motoru)
def _ad(env, an, R):
    n = R.FPDFAnnot_GetFormFieldName(env.raw, an, None, 0)
    buf = ctypes.create_string_buffer(n)
    R.FPDFAnnot_GetFormFieldName(env.raw, an, ctypes.cast(buf, ctypes.POINTER(ctypes.c_ushort)), n)
    return buf.raw.decode("utf-16-le").rstrip("\x00")


def _deger(env, an, R):
    n = R.FPDFAnnot_GetFormFieldValue(env.raw, an, None, 0)
    buf = ctypes.create_string_buffer(n)
    R.FPDFAnnot_GetFormFieldValue(env.raw, an, ctypes.cast(buf, ctypes.POINTER(ctypes.c_ushort)), n)
    return buf.raw.decode("utf-16-le").rstrip("\x00")


def k7(yol, ad, deger, png=None):
    """ad alaninin ilk widget'ina PDFium form ortaminda tiklayip deger yazar; tum widget'larin degerini okur.
    png verilirse ilk widget sayfasinin dolu render'ini kaydeder (gorunum kontrolu)."""
    import pypdfium2 as pdfium
    import pypdfium2.raw as R
    pdf = pdfium.PdfDocument(yol)
    pdf.init_forms()
    env = pdf.formenv
    hedef = []
    tut = []
    for i in range(len(pdf)):
        pg = pdf[i]
        tut.append(pg)
        for k in range(R.FPDFPage_GetAnnotCount(pg.raw)):
            an = R.FPDFPage_GetAnnot(pg.raw, k)
            if _ad(env, an, R) == ad:
                r = R.FS_RECTF()
                R.FPDFAnnot_GetRect(an, r)
                hedef.append((i, k, (r.left + r.right) / 2, (r.top + r.bottom) / 2))
            R.FPDFPage_CloseAnnot(an)
    if not hedef:
        return dict(PASS=False, widget=0)
    i, k, x, y = hedef[0]
    pg = pdf[i]
    R.FORM_OnAfterLoadPage(pg.raw, env.raw)
    R.FORM_OnLButtonDown(env.raw, pg.raw, 0, x, y)
    R.FORM_OnLButtonUp(env.raw, pg.raw, 0, x, y)
    for ch in deger:
        R.FORM_OnChar(env.raw, pg.raw, ord(ch), 0)
    R.FORM_ForceToKillFocus(env.raw)
    degerler = []
    sayfalar = {}
    for i2, k2, _, _ in hedef:
        if i2 not in sayfalar:
            sayfalar[i2] = pdf[i2]
        an = R.FPDFPage_GetAnnot(sayfalar[i2].raw, k2)
        degerler.append(_deger(env, an, R))
        R.FPDFPage_CloseAnnot(an)
    if png:
        son = hedef[-1][0]
        sayfalar[son].render(scale=150 / 72, may_draw_forms=True).to_pil().save(png)
    ok = all(v == deger for v in degerler)
    return dict(PASS=ok, widget=len(hedef), dolan=sum(v == deger for v in degerler),
                sayfa=len({h[0] for h in hedef}))


def alan_yapisi(yol):
    """Acrobat icin yapi: to_name / from_name tek alan + /Kids; ayni adli ikinci alan sozlugu yok."""
    from pypdf import PdfReader
    r = PdfReader(yol)
    af = r.trailer["/Root"].get("/AcroForm")
    if not af:
        return dict(PASS=False, neden="AcroForm yok")
    adlar = Counter(str(f.get_object().get("/T")) for f in af["/Fields"])
    kids = {str(f.get_object().get("/T")): len(f.get_object().get("/Kids", [])) for f in af["/Fields"]
            if str(f.get_object().get("/T")) in ("to_name", "from_name")}
    ok = adlar["to_name"] <= 1 and adlar["from_name"] <= 1 and all(v > 0 for v in kids.values()) and kids
    da = {str(f.get_object().get("/T")): str(f.get_object().get("/DA")) for f in af["/Fields"]
          if str(f.get_object().get("/T")) in ("to_name", "from_name")}
    return dict(PASS=bool(ok), kids=kids, da=da, alan_toplam=len(af["/Fields"]))


# ---------------------------------------------------------------- altin j (oge basina, 600 dpi)
def _id_renk(i):
    return (40 + 13 * (i % 16), 40 + 13 * ((i // 16) % 16), 40 + 13 * ((i // 256) % 16))


def _j_sayfa(arg):
    """Bir sayfa: normal + maske render (600 dpi), sayfadaki her altin oge icin doku olcusu; kayit disi altin taramasi."""
    import numpy as np
    import cv2
    import pypdfium2 as pdfium
    sys.path.insert(0, os.path.join(REPO, "scripts", "siparis_onizle", "halka_yama"))
    import doku_esle as DE
    yol, myol, sayfa, ogeler, dpi, ana = arg
    s = dpi / 72.0
    d, dm = pdfium.PdfDocument(yol), pdfium.PdfDocument(myol)
    P = np.asarray(d[sayfa - 1].render(scale=s).to_pil().convert("RGB")).astype(np.float32)
    M = np.asarray(dm[sayfa - 1].render(scale=s).to_pil().convert("RGB")).astype(np.int16)
    Hpx = P.shape[0]
    sonuc = []
    kayitli = np.zeros(M.shape[:2], bool)
    for o in ogeler:
        x0, y0, x1, y1 = o["kutu"]
        c0, c1 = max(0, int(x0 * s) - 4), min(P.shape[1], int(x1 * s) + 5)
        r0, r1 = max(0, int(Hpx - y1 * s) - 4), min(Hpx, int(Hpx - y0 * s) + 5)
        mb = M[r0:r1, c0:c1]
        if o["tur"] == "sembol":
            eslesen = (mb[..., 0] < 60) & (mb[..., 1] > 190) & (mb[..., 2] < 60)
        else:
            hedef = np.array(_id_renk(o["id"]), np.int16)
            eslesen = np.all(np.abs(mb - hedef) <= 3, axis=2)
        if o["tur"] == "sembol":
            hale = ((mb[..., 1] - mb[..., 0]) > 25) & ((mb[..., 1] - mb[..., 2]) > 25)
            kayitli[r0:r1, c0:c1] |= eslesen | hale
            continue
        kayitli[r0:r1, c0:c1] |= eslesen
        reg = P[r0:r1, c0:c1]
        a8 = (eslesen * 255).astype(np.uint8)
        A = ana
        f = DE._ozellik(reg, a8)
        if f is None:
            sonuc.append(dict(sayfa=sayfa, tur=o["tur"], id=o["id"], olculemedi=True))
            continue
        r = dict(sayfa=sayfa, tur=o["tur"], id=o["id"], n=f["n"],
                 dP10=round(f["P10"] - A["P10"], 2), dP50=round(f["P50"] - A["P50"], 2), dP90=round(f["P90"] - A["P90"], 2),
                 parlama=round(DE._de00(f["parlama"], A["parlama"]), 2), golge=round(DE._de00(f["golge"], A["golge"]), 2),
                 ince=round(f["ince"] / max(A["ince"], 1e-6), 3))
        r["PASS"] = bool(max(abs(r["dP10"]), abs(r["dP50"]), abs(r["dP90"])) <= 4.0 and r["parlama"] <= 3.0
                         and r["golge"] <= 3.0 and r["ince"] <= 3.0)
        sonuc.append(r)
    # kayit disi altin: normal render'da altin sinifi piksel (R - B > 60, R > 110) kayitli bolgenin (6 px genisletilmis) disinda
    genis = cv2.dilate(kayitli.astype(np.uint8), np.ones((13, 13), np.uint8)) > 0
    altin = ((P[..., 0] - P[..., 2]) > 60) & (P[..., 0] > 110)
    disari = int((altin & ~genis).sum())
    d.close()
    dm.close()
    return sayfa, sonuc, disari


def ana_olcu(yol, myol, kayit, dpi=600):
    """Referans: kapak sayfasindaki buyuk sembol (1500 px kaynak), ayni render yolu ve ayni cekirdek tanimi."""
    import numpy as np
    import pypdfium2 as pdfium
    sys.path.insert(0, os.path.join(REPO, "scripts", "siparis_onizle", "halka_yama"))
    import doku_esle as DE
    buy = [k for k in kayit if k["tur"] == "sembol" and k.get("buyuk")]
    o = max(buy, key=lambda k: (k["kutu"][2] - k["kutu"][0]) * (k["kutu"][3] - k["kutu"][1]))   # dosyadaki en buyuk sembol
    s = dpi / 72.0
    d, dm = pdfium.PdfDocument(yol), pdfium.PdfDocument(myol)
    P = np.asarray(d[o["sayfa"] - 1].render(scale=s).to_pil().convert("RGB")).astype(np.float32)
    M = np.asarray(dm[o["sayfa"] - 1].render(scale=s).to_pil().convert("RGB")).astype(np.int16)
    x0, y0, x1, y1 = o["kutu"]
    H = P.shape[0]
    reg = P[int(H - y1 * s):int(H - y0 * s), int(x0 * s):int(x1 * s)]
    mb = M[int(H - y1 * s):int(H - y0 * s), int(x0 * s):int(x1 * s)]
    a8 = (((mb[..., 0] < 60) & (mb[..., 1] > 190) & (mb[..., 2] < 60)) * 255).astype(np.uint8)
    return DE._ozellik(reg, a8)


def j_kapisi(yol, myol, kayit, dpi=600, is_sayisi=4):
    from multiprocessing import Pool
    ana = ana_olcu(yol, myol, kayit, dpi)
    sayfalar = defaultdict(list)
    for k in kayit:
        sayfalar[k["sayfa"]].append(k)
    args = [(yol, myol, p, og, dpi, ana) for p, og in sorted(sayfalar.items())]
    with Pool(is_sayisi) as pool:
        sonuc = pool.map(_j_sayfa, args)
    ogeler = [r for _, rs, _ in sonuc for r in rs]
    disari = {p: n for p, _, n in sonuc if n}
    olculemedi = [r for r in ogeler if r.get("olculemedi")]
    fail = [r for r in ogeler if not r.get("olculemedi") and not r["PASS"]]
    olc = [r for r in ogeler if not r.get("olculemedi")]
    en = lambda k, f=max: f((abs(r[k]) for r in olc), default=None)
    return dict(PASS=not olculemedi and not fail and not disari, oge=len(ogeler), pass_=len(olc) - len(fail),
                fail=fail, fail_n=len(fail), olculemedi=olculemedi[:20], olculemedi_n=len(olculemedi),
                olculemedi_sayfa=sorted({r["sayfa"] for r in olculemedi}),
                kayit_disi_px=disari, en_kotu=dict(dP=max(en("dP10") or 0, en("dP50") or 0, en("dP90") or 0),
                                                    golge=en("golge"), parlama=en("parlama"), ince=en("ince")),
                dagilim=dict(Counter(r["tur"] for r in ogeler)),
                ana=dict(P10=ana["P10"], P50=ana["P50"], P90=ana["P90"], n=ana["n"]))


# ---------------------------------------------------------------- K4b yazi cakismasi (inceleme bulgusu 1-2)
def cakisma(yol, oran_esik=0.25):
    """Sayfadaki karakter kutulari: metin akisinda bitisik olmayan (|i - j| > 2) iki karakterin kutusu, kucuk olanin
    alaninin oran_esik'inden fazla kesisirse cakisma. Bosluk ve sifir alanli kutular disarida."""
    import pypdfium2 as pdfium
    d = pdfium.PdfDocument(yol)
    bul = []
    for s in range(len(d)):
        tp = d[s].get_textpage()
        kutu = []
        for i in range(tp.count_chars()):
            ch = tp.get_text_range(i, 1)
            if not ch.strip():
                continue
            l_, b_, r_, t_ = tp.get_charbox(i)
            if r_ - l_ < 0.5 or t_ - b_ < 0.5:
                continue
            kutu.append((i, ch, l_, b_, r_, t_))
        izgara = defaultdict(list)
        for k in kutu:
            for gx in range(int(k[2] // 20), int(k[4] // 20) + 1):
                for gy in range(int(k[3] // 20), int(k[5] // 20) + 1):
                    izgara[(gx, gy)].append(k)
        gor = set()
        for hucre in izgara.values():
            for x in range(len(hucre)):
                for y in range(x + 1, len(hucre)):
                    a, b = hucre[x], hucre[y]
                    if abs(a[0] - b[0]) <= 2 or (a[0], b[0]) in gor:
                        continue
                    w = min(a[4], b[4]) - max(a[2], b[2])
                    h = min(a[5], b[5]) - max(a[3], b[3])
                    if w <= 0 or h <= 0:
                        continue
                    kucuk_alan = min((a[4] - a[2]) * (a[5] - a[3]), (b[4] - b[2]) * (b[5] - b[3]))
                    if w * h > oran_esik * kucuk_alan:
                        gor.add((a[0], b[0]))
                        bul.append(dict(sayfa=s + 1, a=tp.get_text_range(max(0, a[0] - 6), 14), b=tp.get_text_range(max(0, b[0] - 6), 14)))
        tp.close()
    d.close()
    return dict(PASS=not bul, n=len(bul), ornek=bul[:15], sayfa=sorted({x["sayfa"] for x in bul}))


# ---------------------------------------------------------------- K9 altin yuku (kayittan, olcerek)
def k9(kayit, yazi_min=None, lw_min=None):
    """Her altin kaydi esikle karsilastirilir: yazi boy >= KUCUK_YAZI_PT, cerceve/hat lw >= INCE_HALKA_MIN.
    Olcusu kayitli olmayan yazi/cerceve/hat da FAIL (olculmeyen oge kalmaz). Sembol j kapisinda olculmez (onayli sembol).
    Tekil isaret (KARARLAR_20261219_12): boy >= isaret_altin.ISARET_MIN_PT (0.55 in, j olcumu) ve burc kayitli."""
    import zengin_ortak as Z
    yazi_min = Z.KUCUK_YAZI_PT if yazi_min is None else yazi_min
    lw_min = Z.INCE_HALKA_MIN if lw_min is None else lw_min
    kotu = []
    for r in kayit:
        if r["tur"] == "yazi":
            if r.get("boy") is None or r["boy"] < yazi_min:
                kotu.append(dict(sayfa=r["sayfa"], tur="yazi", boy=r.get("boy")))
        elif r["tur"] in ("cerceve", "hat"):
            if r.get("lw") is None or r["lw"] < lw_min:
                kotu.append(dict(sayfa=r["sayfa"], tur=r["tur"], lw=r.get("lw")))
        elif r["tur"] == "isaret":
            import isaret_altin as IA
            if r.get("boy") is None or r["boy"] < IA.ISARET_MIN_PT or not r.get("burc"):
                kotu.append(dict(sayfa=r["sayfa"], tur="isaret", boy=r.get("boy"), burc=r.get("burc")))
        elif r["tur"] != "sembol":
            kotu.append(dict(sayfa=r["sayfa"], tur=r["tur"], neden="bilinmeyen tur"))
    yz = [r["boy"] for r in kayit if r["tur"] == "yazi" and r.get("boy") is not None]
    lw = [r["lw"] for r in kayit if r["tur"] in ("cerceve", "hat") and r.get("lw") is not None]
    return dict(PASS=not kotu, kotu=kotu[:15], kotu_n=len(kotu), yazi_en_kucuk=min(yz) if yz else None,
                lw_en_ince=min(lw) if lw else None, dagilim=dict(Counter(r["tur"] for r in kayit)))


# ---------------------------------------------------------------- dosya ile cift eslemesi
def cift_esleme(yol, a_ad, b_ad, kayit=None):
    """Dosya adi, PDF basligi ve kapak sayfasi metninde iki burc adi var; baska burc adi yok.
    Kapak: MAIN dosyada 1. sayfa, BONUS dosyada 2. sayfa (1. sayfa Start here, 2. sayfa Our Zodiac Story kapagi).
    kayit verilirse: dosyadaki altin tekil isaretlerin burclari tam olarak ciftin iki burcu (ne eksik ne fazla)."""
    import pypdfium2 as pdfium
    ad = os.path.basename(yol)
    d = pdfium.PdfDocument(yol)
    baslik = d.get_metadata_dict().get("Title", "")
    ks = 1 if "_BONUS_" in ad and len(d) > 1 else 0
    s1 = duz(d[ks].get_textpage().get_text_range())
    d.close()
    hata = []
    for yer, t in (("dosya_adi", ad), ("baslik", baslik), (f"sayfa{ks + 1}", s1)):
        for b in (a_ad, b_ad):
            if b.lower() not in t.lower():
                hata.append(f"{yer}: {b} yok")
        for b in BURCLAR:
            if b not in (a_ad, b_ad) and re.search(r"\b" + b + r"\b", t, re.I):
                hata.append(f"{yer}: yabanci burc {b}")
    isr = {r.get("burc", "").title() for r in kayit or [] if r["tur"] == "isaret"}
    if isr and isr != {a_ad, b_ad}:
        hata.append(f"isaretler {sorted(isr)} (beklenen {a_ad} ve {b_ad})")
    return dict(PASS=not hata, hata=hata, baslik=baslik)


# ---------------------------------------------------------------- K7 dosya kapisi (yapi + PDFium dolum + widget sayisi)
def k7_dosya(yol, alan_kayit, degerler, png=None):
    """alan_kayit: uretimde cizilen bagli alanlar (sayfa, ad, ...). PASS = Kids yapisi var, her ada yazilan deger o adin
    TUM widget'larina doldu ve widget sayisi = uretimde cizilen alan sayisi."""
    bek = Counter(a[1] for a in alan_kayit)
    y = alan_yapisi(yol)
    r = {}
    for ad in ("to_name", "from_name"):
        if bek.get(ad) or ad in degerler:
            r[ad] = k7(yol, ad, degerler.get(ad, "LIAM"), png=png if ad == "from_name" else None)
    sayi_ok = all(r[ad]["widget"] == bek.get(ad, 0) for ad in r)
    return dict(yapi=y, to=r.get("to_name"), from_=r.get("from_name"), beklenen=dict(bek),
                PASS=y["PASS"] and all(x["PASS"] for x in r.values()) and sayi_ok)


# ---------------------------------------------------------------- YAZI8: en kucuk yazi (Merkez karari 19 Ara, madde 3)
YAZI_MIN = 8.0


def yazi_boy(yol, esik=YAZI_MIN):
    """PDFium: her karakterin efektif boyu (font boyu x metin matrisi olcegi). Esik altindaki kelimeler FAIL."""
    import ctypes
    import pypdfium2 as pdfium
    import pypdfium2.raw as R
    d = pdfium.PdfDocument(yol)
    kotu, en_kucuk = [], 99.0
    for i in range(len(d)):
        tp = d[i].get_textpage()
        kelime, bk = "", None
        for j in range(R.FPDFText_CountChars(tp.raw)):
            ch = chr(R.FPDFText_GetUnicode(tp.raw, j))
            if ch.isspace() or ch in "\ufffe":
                if kelime and bk is not None and bk < esik - 0.05:
                    kotu.append((i + 1, round(bk, 2), kelime))
                kelime, bk = "", None
                continue
            b = R.FPDFText_GetFontSize(tp.raw, j)
            m = R.FS_MATRIX()
            if R.FPDFText_GetMatrix(tp.raw, j, ctypes.byref(m)):
                o = (m.c ** 2 + m.d ** 2) ** 0.5
                b = b * o if o > 0 else b
            en_kucuk = min(en_kucuk, b)
            kelime += ch
            bk = b if bk is None else min(bk, b)
        if kelime and bk is not None and bk < esik - 0.05:
            kotu.append((i + 1, round(bk, 2), kelime))
        tp.close()
    d.close()
    return dict(PASS=not kotu, en_kucuk=round(en_kucuk, 2), n=len(kotu), ornek=kotu[:20])


# ---------------------------------------------------------------- ZARF: zarf onu ile icerik arasi bosluk (DI-13, Merkez karari 4)
ZARF_MIN_MM = 5.0


def zarf_boslugu(kayit, esik_mm=ZARF_MIN_MM):
    """kayit: S.ZARF_KAYIT. Icerik zarfa en uygun yonde girer (uzun kenar uzun kenara), ortalanir. Olcu: TEK YAN bosluk
    (= (zarf - icerik) / 2), iki yonde. Kapi (Merkez karari 4): A4 sayfasi icin katli sayfa / yarim sayfa zarflarinda tek yan
    >= esik_mm. A4 dosyasindaki her zarf (sayfa, yarim sayfa, kupon) kapida; Letter bilgi icin olculur (karar A4 icin)."""
    mm = 25.4 / 72
    satir = []
    for sw, sh, ad, iw, ih, zw, zh in kayit:
        i1, i2 = sorted((iw, ih), reverse=True)
        z1, z2 = sorted((zw, zh), reverse=True)
        b1, b2 = round((z1 - i1) * mm / 2, 2), round((z2 - i2) * mm / 2, 2)
        sayfa = "A4" if abs(sw - 595.28) < 1 else "Letter" if abs(sw - 612) < 1 else f"{sw}x{sh}"
        kapi = sayfa == "A4"
        satir.append(dict(sayfa=sayfa, icerik=ad, tek_yan_mm=(b1, b2), kapi=kapi, PASS=(min(b1, b2) >= esik_mm) if kapi else None))
    k = [r for r in satir if r["kapi"]]
    return dict(PASS=bool(k) and all(r["PASS"] for r in k), esik_mm=esik_mm, olcu="tek yan", olcum=satir)
