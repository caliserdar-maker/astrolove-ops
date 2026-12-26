#!/usr/bin/env python3
"""G1/G2 ZENGIN ornek surum testleri (Z1, 18 Ara 2026). Ag KAPALI; sahte sembol + gecici onbellek test_dijital_g1g2'den.
Kapsam: G1 35 / G2 17 sayfa (Letter + A4), determinizm, cifte ozel metin, yazilabilir alan sayisi, yasak metin,
78 ciftin cifte ozel etiket/kuponlari (sayi, tekrar yok, kutuya sigma), altin kapisi (dokulu yazi PASS, duz altin FAIL; mutasyon),
onayli uret_g1/uret_g2 ciktisi degismedi (test_dijital_g1g2.test_altin_sha256).
v2 (Merkez karari): 36 hazir mektup (yalniz PISCES_SCORPIO burc mektuplari yazili), G2 date night sayfasi.
v3 (Merkez karari 18 Ara B): 10 pt alti yazi ve madde imi lacivert, 0.5 pt alti altin halka yok, rakam capraz gecis."""
import re
import sys
from pathlib import Path

BURADA = Path(__file__).resolve().parent
sys.path.insert(0, str(BURADA))
sys.path.insert(0, str(BURADA / "dijital_g1g2"))

import test_dijital_g1g2 as T      # noqa: E402  (ag kapatma, sahte onbellek, yardimcilar)
import numpy as np                  # noqa: E402
from PIL import Image               # noqa: E402
from reportlab.lib.units import inch  # noqa: E402
from reportlab.pdfgen import canvas   # noqa: E402

import g1g2_ortak as O              # noqa: E402
import zengin_ortak as Z            # noqa: E402
import zengin_g1                    # noqa: E402
import zengin_g2                    # noqa: E402
import zengin_mektup as M           # noqa: E402

A4 = tuple(round(x, 2) for x in T.A4)


def test_g1_35_sayfa_ve_icerik():
    pl, pa = zengin_g1.uret_teslim("Scorpio", "Pisces", klasor=str(T.tmp()))
    assert Path(pl).name == "ZENGIN_OpenWhen_Letters_Scorpio_Pisces_US_Letter.pdf"
    assert T.sayfalar(pl) == [T.LETTER] * 35 and T.sayfalar(pa) == [A4] * 35
    t = T.metin(pl)
    for p in ["Open When Letters", "What's inside", "Your signs", "Scorpio & Pisces", "Two water signs",
              "it's Scorpio season", "it's Pisces season", "you need an honest talk", "you need to dream a little",
              "you're proud of yourself", "Not sure what to write?", "Letter tracker", "Fold on the dotted lines", "OPEN ME FIRST",
              "Thank you for your order.", "www.etsy.com/shop/AstroLoveArt",
              "36 ready letters", "With love,", "I miss you too.", "Happy Scorpio season, my love.",
              "Scorpio and Pisces, our two signs"]:
        assert p in t, p
    from pypdf import PdfReader
    for p in (pl, pa):                                                  # hazir mektuplar s14-31, sayfa basina 2
        n = [sy.extract_text().count("With love,") for sy in PdfReader(str(p)).pages]
        assert n[13:31] == [2] * 18 and sum(n[13:31]) == 36, (Path(p).name, n)


def test_g2_17_sayfa_ve_icerik():
    pl, pa = zengin_g2.uret_teslim("PISCES_SCORPIO", klasor=str(T.tmp()))
    assert T.sayfalar(pl) == [T.LETTER] * 17 and T.sayfalar(pa) == [A4] * 17
    t = T.metin(pa)
    for p in ["Love Coupons", "Your signs", "Pisces & Scorpio", "Good for one playlist made just for you",
              "Good for one deep talk, phones off", "Good for one coffee date", "This coupon is good for:",
              "I promise you:", "COUPON RULES", "WILD CARD", "Happy Anniversary", "For the One I Love", "Coupon tracker", "Thank you for your order.",
              "DATE NIGHT", "12 date night idea cards", "Have breakfast for dinner", "Watch the sunset with your phones put away"]:
        assert p in t, p


def _alanlar(p):
    """(ad, sayfa, rect) listesi; pypdf ile form alanlari."""
    from pypdf import PdfReader
    r = PdfReader(str(p))
    out = []
    for si, sy in enumerate(r.pages):
        W, H = float(sy.mediabox.width), float(sy.mediabox.height)
        for a in sy.get("/Annots") or []:
            a = a.get_object()
            if a.get("/FT") == "/Tx":
                x0, y0, x1, y1 = [float(v) for v in a["/Rect"]]
                assert 0 <= x0 < x1 <= W and 0 <= y0 < y1 <= H, (p, a["/T"], si)
                out.append((str(a["/T"]), si, (x0, y0, x1, y1)))
    return out


def test_yazilabilir_alanlar():
    g1 = zengin_g1.uret_teslim("PISCES_SCORPIO", klasor=str(T.tmp()))
    g2 = zengin_g2.uret_teslim("PISCES_SCORPIO", klasor=str(T.tmp()))
    for p in g1 + g2:
        a = _alanlar(p)
        adlar = [x[0] for x in a]
        assert len(adlar) == len(set(adlar)), p                       # ad benzersiz (ayni adli alanlar birlikte yazilir)
        n = 72 if "OpenWhen" in Path(p).name else 24                  # G1: 36 bos etiket x 2 satir; G2: 24 bos kupon
        assert len(a) == n, (Path(p).name, len(a))
        assert {x[1] for x in a} == ({6, 7, 8} if n == 72 else {7, 8, 9, 10}), (Path(p).name, {x[1] for x in a})
        # alanlar ust uste binmez
        for i in range(len(a)):
            for k in range(i + 1, len(a)):
                if a[i][1] == a[k][1]:
                    r1, r2 = a[i][2], a[k][2]
                    assert r1[2] <= r2[0] or r2[2] <= r1[0] or r1[3] <= r2[1] or r2[3] <= r1[1], (a[i][0], a[k][0])


def test_determinizm():
    for m in (zengin_g1, zengin_g2):
        x = [T.sha(p) for p in m.uret_teslim("PISCES_SCORPIO", klasor=str(T.tmp()))]
        y = [T.sha(p) for p in m.uret_teslim("PISCES_SCORPIO", klasor=str(T.tmp()))]
        assert x == y and x[0] != x[1], m.__name__


CINSIYET = re.compile(r"\b(he|she|his|him|her|hers|himself|herself|maiden|girl|boy|woman|man|wife|husband|"
                      r"king|queen|lady|gentleman|bride|groom)\b", re.I)


def test_yasak_metin_yok():
    pdfler = zengin_g1.uret_teslim("PISCES_SCORPIO", klasor=str(T.tmp()))          # G1: burc mektubu yalniz bu ornekte
    pdfler += zengin_g2.uret_teslim("LEO_LEO", klasor=str(T.tmp())) + zengin_g2.uret_teslim("PISCES_SCORPIO", klasor=str(T.tmp()))
    for p in pdfler:
        if True:
            t = T.metin(p)
            assert not CINSIYET.search(t), (Path(p).name, CINSIYET.search(t).group(0))
            assert "AstroLove " not in t.replace("AstroLoveArt", "")
            for r in T.YASAK:
                assert not r.search(t), (Path(p).name, r.pattern)
            assert "compatib" not in t.lower()
    # 78 ciftin tum ozel metinleri ve kod dosyalari da taranir (LEO_LEO PDF'i her burcu icermez)
    metinler = []
    for cf in O.cift_listesi():
        a, b = cf.split("_")
        metinler += Z.cift_etiketleri(a, b) + Z.cift_kuponlari(a, b, 6) + [Z.oge_cumle(a, b)]
    for v in Z.BURC.values():
        metinler += [str(x) for x in v.values()]
    # hazir mektuplar: klasik, astro (78 cift), her burcun mevsim mektubu, yazilmis burc mektuplari; date night
    metinler += list(M.KLASIK.values()) + [x for d in M.BURC.values() for x in d.values()] + zengin_g2.DATE_NIGHT
    for cf in O.cift_listesi():
        a, b = cf.split("_")
        metinler += [M.mektup(e, a, b) for e in M.ASTRO] + [M.mektup(f"it's {Z.BURC[a]['ad']} season", a, b)]
    kodlar = [k.read_text(encoding="utf-8") for k in Path(Z.__file__).parent.glob("zengin_*.py")]
    assert len(kodlar) == 4
    for m in metinler + kodlar:
        for r in T.YASAK:
            assert not r.search(m), (m[:60], r.pattern)
        assert "compatib" not in m.lower(), m[:60]
    # cinsiyet isareti yok (burc metinleri cinsiyetsiz kurali) ve marka tam yazilir
    for m in metinler:
        assert not CINSIYET.search(m), (m[:60], CINSIYET.search(m).group(0))
    for m in metinler + kodlar:
        assert "AstroLove " not in m.replace("AstroLoveArt", ""), m[:60]
    # mutasyon: tarama gercekten yakalar
    assert any(r.search("Good for one museum day") for r in T.YASAK)
    assert CINSIYET.search("The Maiden") and CINSIYET.search("tell her")


def test_78_cift_ozel_metin_sigar():
    O.fontlari_hazirla()
    tw_et = (3.5 - 0.09 - 0.13 - 1.3 - 0.24 - 0.09 - 0.14) * inch       # en genis sembol alani (1.3 in) ile en dar metin alani
    n = 0
    for cf in O.cift_listesi():
        a, b = cf.split("_")
        et = Z.cift_etiketleri(a, b)
        kp = Z.cift_kuponlari(a, b, 6)
        assert len(et) == 12 and len(set(et)) == 12, cf
        assert len(kp) == 6 and len(set(kp)) == 6, cf
        assert not (set(et) & set(zengin_g1.KLASIK)) and not (set(kp) & set(zengin_g2.KLASIK)), cf
        for m in et:
            O.sigdir(m, "Corm-SBI", tw_et, 0.78 * inch, bas=18, min_boy=11, max_satir=3)
        for m in kp:
            O.sigdir(m, "Corm-SB", 2.78 * inch, 1.14 * inch, bas=18, min_boy=12, max_satir=3, satir_k=1.1)
        assert Z.oge_cumle(a, b)
        n += 1
    assert n == 78


def _dokulu_sembol(yol):
    """altin boru benzeri dokulu sahte sembol: dikey parlaklik gecisli kalin serit."""
    h, w = 200, 160
    t = np.linspace(0, 1, h)[:, None]
    tepe = np.exp(-((t - 0.4) ** 2) / 0.02)
    r = 150 + 100 * tepe
    g = 100 + 135 * tepe
    b = 25 + 95 * tepe
    rgb = np.dstack([np.repeat(r, w, 1), np.repeat(g, w, 1), np.repeat(b, w, 1)])
    a = np.full((h, w, 1), 255.0)
    Image.fromarray(np.concatenate([rgb, a], 2).clip(0, 255).astype(np.uint8)).save(yol)


def _kapi(sym, duz=False):
    from scipy import ndimage
    p = T.tmp() / "k.pdf"
    c = canvas.Canvas(str(p), pagesize=(8 * inch, 2 * inch))
    if duz:
        c.setFillColor(O.ALTIN)
        c.setFont("Mont-SB", 64)
        c.drawCentredString(4 * inch, 0.6 * inch, "OPEN WHEN")
    else:
        Z.altin_yazi(c, sym, "OPEN WHEN", "Mont-SB", 64, 4 * inch, 0.6 * inch, aralik=4)
    c.save()
    im = np.asarray(O.pdf_sayfa_render(str(p), dpi=300)[0]).astype(float)
    m = ndimage.binary_erosion(im.min(2) < 235, iterations=3)
    return Z.altin_kapi(sym, im, m)


def test_altin_kapisi_pass_ve_fail():
    O.fontlari_hazirla()
    sym = str(T.tmp() / "doku.png")
    _dokulu_sembol(sym)
    iyi = _kapi(sym)
    assert iyi["PASS"], iyi
    kotu = _kapi(sym, duz=True)               # onayli surumun duz altini: doku yok -> FAIL
    assert not kotu["PASS"] and kotu["doku_orani"] < 0.3, kotu
    # mutasyon: gecis duraklari tek renge inerse kapi FAIL vermeli
    Z._ALTIN.pop(sym, None)
    eski = Z.DURAK
    try:
        Z.DURAK = 2
        med = Z.sembol_altini(sym)
        Z._ALTIN[sym] = (med[0], [(0.0, med[0]), (1.0, med[0])], med[2])
        assert not _kapi(sym)["PASS"]
    finally:
        Z.DURAK = eski
        Z._ALTIN.pop(sym, None)


def test_hazir_mektuplar():
    """36 etiketin her biri icin mektup; yazilmamis burc mektubu sessizce atlanmaz (bilinen FAIL: LEO_LEO)."""
    O.fontlari_hazirla()
    et = zengin_g1.KLASIK + Z.cift_etiketleri("PISCES", "SCORPIO")
    assert len(et) == 36 and len(set(et)) == 36
    gov = [M.mektup(e, "PISCES", "SCORPIO") for e in et]
    assert len(set(gov)) == 36 and all(40 <= len(g.split()) <= 110 for g in gov), [len(g.split()) for g in gov]
    for s in ("PISCES", "SCORPIO"):
        assert set(M.BURC[s]) == set(Z.BURC[s]["etiket"]), s           # burcun 3 etiketi icin 3 mektup
    # ayni burclu cift: "Leo and Leo, our two signs" yerine tek burc
    ll = M.mektup("you look up at the stars", "LEO", "LEO")
    assert "the sign we share" in ll and "Leo and Leo" not in ll, ll
    assert "Leo and Pisces, our two signs" in M.mektup("you look up at the stars", "LEO", "PISCES")
    try:
        zengin_g1.uret_teslim("LEO_LEO", klasor=str(T.tmp()))
        raise AssertionError("LEO_LEO mektupsuz uretildi")
    except M.MektupEksik:
        pass
    # sigma: sayfa en uzun mektupta tasarsa hazir_mektup_sayfasi ValueError verir (mutasyon)
    c = canvas.Canvas(str(T.tmp() / "m.pdf"), pagesize=O.SAYFALAR["Letter"])
    sym_b, sym_k, oran, _ = O.sembol_varliklari("PISCES_SCORPIO")
    try:
        zengin_g1.hazir_mektup_sayfasi(c, *O.SAYFALAR["Letter"], sym_k, oran, [("you miss me", gov[0] * 3)] * 2)
        raise AssertionError("tasan mektup yakalanmadi")
    except ValueError as h:
        assert "sigmiyor" in str(h), h
    # son satirda tek kelime kalmaz (yetim_yok)
    yetim_eski = 0
    for W, H in O.SAYFALAR.values():
        mw = W - 2 * 1.15 * inch
        for g in gov:
            assert len(Z.satirla(g, "Corm-SB", 14.5, mw, yetim_yok=True)[-1].split()) >= 2, g[:50]
            yetim_eski += len(Z.satirla(g, "Corm-SB", 14.5, mw)[-1].split()) < 2
    assert yetim_eski >= 1          # bilinen FAIL: duzeltme kapaliyken yetim satir olusur (test FAIL verebilir)


def test_altin_gecis_yapisi():
    """Cerceve gecisi CERCEVE_TEKRAR kez tekrarli, yazi tek yon ve duraklar ogenin ic govde dagiliminda (mutasyon: tekrar 1,
    duz konum ya da 15 durak bu testi dusurur)."""
    O.fontlari_hazirla()
    sym = O.sembol_varliklari("PISCES_SCORPIO")[1]
    Z.sembol_altini(sym)
    assert Z.DURAK == 41 and Z.CERCEVE_TEKRAR == 3
    kayit = []

    class Kanvas:
        def linearGradient(self, x0, y0, x1, y1, renk, yer, extend=True):
            kayit.append((renk, yer))
    Z._gecis(Kanvas(), sym, 0, 100, 100, 0, konum=Z._halka_konum(100, 80, 6), tekrar=Z.CERCEVE_TEKRAR, faz=True)
    renk, yer = kayit[-1]
    assert len(renk) == 3 * Z.DURAK - 2 and yer == sorted(yer) and yer[0] == 0.0 and yer[-1] == 1.0
    # tek rakamda duraklar duz aralikli DEGIL (ic govde dagilimi); 'H' gibi esit dagilimli harfte yaklasik duz
    (ux, u), (ax, a_), k = Z._yazi_profil("Mont-SB", "2", 10.5)
    y2 = k([i / (Z.DURAK - 1) for i in range(Z.DURAK)])
    duz = [i / (Z.DURAK - 1) for i in range(Z.DURAK)]
    assert max(abs(p - q) for p, q in zip(y2, duz)) > 0.05, y2
    assert ux == ax == 0.0 and u > a_ and 0.6 < u < 0.8 and -0.05 < a_ < 0.05, (u, a_)
    # capraz gecis (rakam): parlak uc sol-ustte, koyu uc sag-altta; duraklar monoton, 0..1 kapsar
    (px, py), (qx, qy), k = Z._yazi_profil("Mont-SB", "2", Z.RAKAM_PT, Z.RAKAM_ACI)
    yc = k(duz)
    assert px < qx and py > qy and yc == sorted(yc) and yc[0] <= 0.0 and yc[-1] >= 1.0, (px, py, qx, qy)
    renk_tek = [d[1] for d in Z._ALTIN_TEK[sym]]
    L = [0.2126 * c.red + 0.7152 * c.green + 0.0722 * c.blue for c in renk_tek]
    assert L == sorted(L, reverse=True)                                   # ust parlak -> alt koyu


def _altin_var(p):
    """PDF'in ilk sayfasinda altin maskesi (r - b > 60, r > 120) pikseli sayisi (150 dpi)."""
    im = np.asarray(O.pdf_sayfa_render(str(p), dpi=150)[0]).astype(int)
    return int(((im[..., 0] - im[..., 2] > 60) & (im[..., 0] > 120)).sum())


def test_kucuk_altin_yok_ince_halka_yok():
    """Merkez karari 18 Ara (B): 10 pt alti yazi ve madde imi altin degil (lacivert; koyu zeminde krem); 0.5 pt alti altin
    halka yok. Bilinen FAIL: ayni yazi 10 pt'de altin cikar; 0.35 pt halka hata verir."""
    O.fontlari_hazirla()
    sym = O.sembol_varliklari("PISCES_SCORPIO")[1]
    assert Z.KUCUK_YAZI_PT == 10.0 and Z.INCE_HALKA_MIN == 0.5

    def ciz(f):
        p = T.tmp() / "y.pdf"
        c = canvas.Canvas(str(p), pagesize=(4 * inch, 1 * inch))
        f(c)
        c.save()
        return _altin_var(p)
    assert ciz(lambda c: Z.altin_yazi(c, sym, "OPEN WHEN", "Mont-SB", 9.9, 2 * inch, 0.4 * inch, aralik=2)) == 0
    assert ciz(lambda c: Z.altin_yazi(c, sym, "OPEN WHEN", "Mont-SB", 10, 2 * inch, 0.4 * inch, aralik=2)) > 100
    assert ciz(lambda c: Z.madde_imi(c, 2 * inch, 0.5 * inch, 1.8)) == 0
    try:
        ciz(lambda c: Z.altin_cerceve(c, sym, 10, 10, 200, 50, 4, 0.35))
        raise AssertionError("0.35 pt altin halka cizildi")
    except ValueError as h:
        assert "ince" in str(h), h
    assert ciz(lambda c: Z.altin_cerceve(c, sym, 10, 10, 200, 50, 4, 0.8)) > 100



def test_onayli_surum_degismedi():
    T.test_altin_sha256()


if __name__ == "__main__":
    n = 0
    for ad, f in list(globals().items()):
        if ad.startswith("test_") and callable(f) and f.__module__ == __name__:
            import time
            t0 = time.time()
            f()
            n += 1
            print(f"ok {ad} {time.time() - t0:.0f} sn", flush=True)
    print(f"PASS test_zengin_g1g2 {n} test")
