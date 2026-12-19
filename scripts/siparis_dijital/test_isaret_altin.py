#!/usr/bin/env python3
"""Tekil burc isareti testleri (KARARLAR_20261219_12; isaret_altin.py). Ag KAPALI (test_dijital_g1g2), sahte sembol ve sahte
isaret kaynaklari: PISCES = sahte sembolun kendisi, SCORPIO = yatay ayna, ARIES = 90 derece dondurulmus (ayni altin renk dagilimi,
farkli siluet). Her kapi bilinen PASS + bilinen FAIL ile: hazirla (zemin), yerlesim (en kucuk isaret), K9 (0.45 in FAIL),
j (isaret olculur; duz farkli altin FAIL), kimlik (yanlis burc / kayit-cizim uyusmazligi / tek isaret / ciftte olmayan burc FAIL),
yer (isaret yaziya binerse FAIL)."""
import os
import sys
from pathlib import Path

BURADA = Path(__file__).resolve().parent
sys.path.insert(0, str(BURADA))
sys.path.insert(0, str(BURADA / "dijital_g1g2"))
sys.path.insert(0, str(BURADA / "dijital_g1g2" / "v6"))

import test_dijital_g1g2 as T      # noqa: E402  (ag kapatma, sahte sembol onbellegi)
from PIL import Image               # noqa: E402
import g1g2_ortak as O              # noqa: E402
import altin_kayit as AK            # noqa: E402
import isaret_altin as IA           # noqa: E402
import kapi_v6 as K                 # noqa: E402

AK.bagla()
_ASIL_SEMBOL = O.sembol_ciz


def _kaynak(d, duz=None):
    """Sahte ISARETLER_HR: (40, 0, 0) zemin uzerinde sahte sembol (ve donusumleri)."""
    d.mkdir(parents=True, exist_ok=True)
    s = Image.open(T.KAYNAK / "PISCES_SCORPIO_ana.png").convert("RGBA")
    s = s.resize((s.width * 4, s.height * 4), Image.NEAREST)
    for burc, im in (("PISCES", s), ("SCORPIO", s.transpose(Image.FLIP_LEFT_RIGHT)), ("ARIES", s.rotate(90, expand=True))):
        if duz and burc == "PISCES":                           # bilinen FAIL: ayni siluet, duz farkli altin (j)
            im = Image.composite(Image.new("RGBA", im.size, duz + (255,)), Image.new("RGBA", im.size, (0, 0, 0, 0)),
                                 im.getchannel("A"))
        z = Image.new("RGB", (im.width + 40, im.height + 40), IA.ZEMIN)
        z.paste(im, (20, 20), im)
        z.save(d / f"{burc}.png")
    return d


def _onayli(d):
    return {b: IA._sha(os.path.join(d, f"{b}.png")) for b in ("PISCES", "SCORPIO", "ARIES")}


KAYNAK = _kaynak(T.tmp() / "ISARETLER_HR")
ONB = T.tmp() / "isaret_onb"
IA.hazirla(str(KAYNAK), str(ONB), ["PISCES", "SCORPIO", "ARIES"], px=600, onayli=_onayli(KAYNAK))
os.environ["ANY_SIGN_ISARET_ONBELLEK"] = str(ONB)
IN = 72.0


def _sayfa(d, ad, maske, duzen="A", cizme=False, isaretler=None, yazi_ustune=False, ters_kayit=False, olcek=1.0):
    """Kapak benzeri sayfa: buyuk sembol + duzene gore isaretler (ya da elle verilen isaretler)."""
    from reportlab.pdfgen import canvas
    AK.sifirla(maske)
    IA.CIZME = cizme
    sym_b, sym_k, oran, _ = O.sembol_varliklari("PISCES_SCORPIO")
    O.fontlari_hazirla()
    y = str(d / ad)
    c = canvas.Canvas(y, pagesize=(612, 792), invariant=1)
    c.setTitle("TEST")
    c.setFont("Mont-SB", 14)
    c.drawCentredString(306, 120, "OPEN WHEN LETTERS FOR TWO")
    if isaretler is None:
        IA.bagla(duzen, "PISCES", "SCORPIO", {"TEST": {1}})
        O.sembol_ciz(c, sym_b, oran, 306, 470, yukseklik=4.2 * IN, genislik=5 * IN)
        O.sembol_ciz = _ASIL_SEMBOL
    else:
        _ASIL_SEMBOL(c, sym_b, oran, 306, 520, yukseklik=3.0 * IN)
        for burc, x, yy, h in isaretler:
            if ters_kayit:                                      # kayit PISCES der, cizilen ARIES (kimlik FAIL beklenir)
                gercek = IA.yol
                IA.yol = lambda b_, d_=None: gercek("ARIES" if b_ == "PISCES" else b_, d_)
                IA._OKU.clear()
                IA._SIL.clear()
                IA.ciz(c, burc, x, yy, h)
                IA.yol = gercek
                IA._OKU.clear()
                IA._SIL.clear()
            elif olcek != 1.0:                                  # kutu kayitli boyda, cizim olcek kadar (kimlik esigi testi)
                i = AK._yeni(c, "isaret", AK._kutu(c, x - h * IA.oran(burc) / 2, yy - h / 2, x + h * IA.oran(burc) / 2, yy + h / 2),
                             boy=h, burc=burc)
                hh = h * olcek
                c.drawImage(IA._siluet(IA.yol(burc), i) if maske else IA._okuyucu(IA.yol(burc)), x - hh * IA.oran(burc) / 2,
                            yy - hh / 2, hh * IA.oran(burc), hh, mask="auto")
            else:
                IA.ciz(c, burc, x, yy, h)
    if yazi_ustune:
        IA.ciz(c, "PISCES", 306, 125, 0.7 * IN)                 # yazinin ustune binen isaret (yer FAIL beklenir)
        IA.ciz(c, "SCORPIO", 420, 300, 0.7 * IN)
    c.showPage()
    c.save()
    IA.CIZME = False
    return y, list(AK.KAYIT)


def test_hazirla_zemin_ve_onbellek():
    import json
    man = json.load(open(ONB / "_ISARET.json"))
    assert set(man) == {"PISCES", "SCORPIO", "ARIES"} and all(len(v["kaynak_sha256"]) == 64 for v in man.values())
    im = Image.open(IA.yol("PISCES"))
    assert im.mode == "RGBA" and max(im.size) == 600 and im.getchannel("A").getextrema() == (0, 255)
    # bilinen FAIL: zemini (40, 0, 0) olmayan kaynak; bozulan onbellek dosyasi
    k = T.tmp() / "kotu"
    k.mkdir()
    Image.new("RGB", (50, 50), (0, 0, 0)).save(k / "LEO.png")
    T.hata_bekle(lambda: IA.hazirla(str(k), str(T.tmp() / "o2"), ["LEO"], onayli={"LEO": IA._sha(k / "LEO.png")}), ValueError, "zemin")
    # bilinen FAIL: goz kontrolu listesinde olmayan kaynak (yanlis etiketli dosya; sha farkli)
    T.hata_bekle(lambda: IA.hazirla(str(KAYNAK), str(T.tmp() / "o3"), ["PISCES"]), ValueError, "onayli listede yok")
    T.hata_bekle(lambda: IA.hazirla(str(KAYNAK), str(T.tmp() / "o4"), ["SCORPIO"], onayli={"SCORPIO": _onayli(KAYNAK)["PISCES"]}),
                 ValueError, "onayli listede yok")
    b = T.tmp() / "bozuk"
    import shutil
    shutil.copytree(ONB, b)
    Image.new("RGBA", (10, 10)).save(b / "SCORPIO_isaret.png")
    T.hata_bekle(lambda: IA.yol("SCORPIO", str(b)), O.OnbellekHatasi, "dogrulanamadi")


def test_yerlesim_en_kucuk_isaret():
    for gw, gh in ((355, 333), (92, 86), (46, 43)):
        for L in "ABCD":
            s, isr, _ = IA.yerlesim(L, "PISCES", "SCORPIO", 0, 0, gw, gh)
            assert [b for b, *_ in isr] == ["PISCES", "SCORPIO"] and isr[0][1] < isr[1][1]
            assert all(h >= IA.ISARET_MIN_PT for *_, h in isr), (L, gw, isr)
            assert s[3] <= gh + 1e-6
            assert s[3] >= max(h for *_, h in isr) - 1e-6, (L, gw, "sembol isaretten kucuk")     # inceleme bulgusu 8
            # isaret ile sembol arasi > yer kapisinin payi (kodun kendi sabitine degil kapinin payina bagli: oz-referans yok)
            import inspect
            pay = inspect.signature(IA.yer_kapisi).parameters["pay_pt"].default
            for burc, x, y, h in isr:
                w = h * IA.oran(burc)
                dx = abs(x - s[0]) - w / 2 - s[2] / 2
                dy = abs(y - s[1]) - h / 2 - s[3] / 2
                assert max(dx, dy) >= pay + 1, (L, gw, burc, dx, dy)
    for gh in range(30, 400, 7):                         # her boyda (0.42-5.5 in) ayni ozellikler
        for L in "ABCD":
            s, isr, _ = IA.yerlesim(L, "PISCES", "SCORPIO", 0, 0, gh * 1.07, gh)
            assert min(h for *_, h in isr) >= IA.ISARET_MIN_PT, (L, gh)
            if gh >= IA.ISARET_MIN_PT:
                assert s[3] >= max(h for *_, h in isr) - 1e-6, (L, gh)
            else:                                        # sembol 0.55 in'den kucuk: sembol ayni boy, isaretler yanda (sembolden buyuk)
                assert abs(s[3] - gh) < 1e-6 and isr[0][2] == isr[1][2] == s[1], (L, gh)


def test_isaretli_sayfa_tum_kapilar_pass_ve_k9_bilinen_fail():
    d = T.tmp()
    for L in "ABCD":
        y, kay = _sayfa(d, f"{L}.pdf", False, L)
        m, _ = _sayfa(d, f"M_{L}.pdf", True, L)
        t, _ = _sayfa(d, f"T_{L}.pdf", False, L, cizme=True)
        isr = [r for r in kay if r["tur"] == "isaret"]
        assert len(isr) == 2, L
        assert K.k9(kay)["PASS"], L
        j = K.j_kapisi(y, m, kay, is_sayisi=2)
        assert j["dagilim"].get("isaret") == 2 and not j["olculemedi"] and not j["kayit_disi_px"], (L, j)
        assert not [f for f in j["fail"] if f["tur"] == "isaret"], (L, j["fail"])
        if L == "D":                                           # sonsuz kaydi yer kapisina girer
            son = [r for r in kay if r.get("sonsuz")]
            assert len(son) == 1 and son[0]["tur"] == "yazi", kay
            assert IA.yer_kapisi(t, [(r["sayfa"], r["kutu"]) for r in son])["PASS"]
        if L != "D":                                           # D'nin altin ∞ yazisi sahte (iki duz renk) sembolde olculemez esit;
            assert j["PASS"], (L, j["fail"])                   # gercek dokudaki sonucu isaret_alternatif kosusu verir
        k = IA.kimlik_kapisi(y, kay, "PISCES", "SCORPIO")
        assert k["PASS"] and k["n"] == 2, (L, k)
        assert IA.yer_kapisi(t, [(r["sayfa"], r["kutu"]) for r in isr])["PASS"], L
    # bilinen FAIL: 0.45 in isaret (j olcumunde SCORPIO 0.45 in FAIL verdi) ve burcu kayitsiz isaret
    assert not K.k9([dict(sayfa=1, tur="isaret", boy=0.45 * IN, burc="PISCES")])["PASS"]
    assert not K.k9([dict(sayfa=1, tur="isaret", boy=0.8 * IN)])["PASS"]
    assert K.k9([dict(sayfa=1, tur="isaret", boy=0.55 * IN, burc="PISCES")])["PASS"]


def test_kimlik_bilinen_fail():
    d = T.tmp()
    iki = [("PISCES", 200, 200, 1.0 * IN), ("SCORPIO", 412, 200, 1.0 * IN)]
    y, kay = _sayfa(d, "dogru.pdf", False, isaretler=iki)
    assert IA.kimlik_kapisi(y, kay, "PISCES", "SCORPIO")["PASS"]
    y, kay = _sayfa(d, "yanlis_burc.pdf", False, isaretler=[("ARIES", 200, 200, IN), ("SCORPIO", 412, 200, IN)])
    r = IA.kimlik_kapisi(y, kay, "PISCES", "SCORPIO")
    assert not r["PASS"] and any("ciftte olmayan" in h["neden"] for h in r["hata"]), r
    y, kay = _sayfa(d, "ters.pdf", False, isaretler=iki, ters_kayit=True)
    r = IA.kimlik_kapisi(y, kay, "PISCES", "SCORPIO")
    assert not r["PASS"] and any("siluete uymuyor" in h["neden"] for h in r["hata"]), r
    y, kay = _sayfa(d, "tek.pdf", False, isaretler=iki[:1])
    r = IA.kimlik_kapisi(y, kay, "PISCES", "SCORPIO")
    assert not r["PASS"] and any("beklenen" in h["neden"] for h in r["hata"]), r


def test_sayfa_secimi_kapsam_disi_sayfaya_isaret_yok():
    from reportlab.pdfgen import canvas
    AK.sifirla(False)
    sym_b, sym_k, oran, _ = O.sembol_varliklari("PISCES_SCORPIO")
    c = canvas.Canvas(str(T.tmp() / "secim.pdf"), pagesize=(612, 792))
    c.setTitle("TEST")
    IA.bagla("B", "PISCES", "SCORPIO", {"TEST": {2}})
    O.sembol_ciz(c, sym_b, oran, 306, 470, yukseklik=3 * IN)          # sayfa 1: kapsam disi
    c.showPage()
    O.sembol_ciz(c, sym_b, oran, 306, 470, yukseklik=3 * IN)          # sayfa 2: kapsamda
    c.showPage()
    O.sembol_ciz = _ASIL_SEMBOL
    isr = [r["sayfa"] for r in AK.KAYIT if r["tur"] == "isaret"]
    assert isr == [2, 2], isr


def test_kimlik_esigi_ve_k8_cift_isaret():
    d = T.tmp()
    iki = [("PISCES", 200, 200, 1.0 * IN), ("SCORPIO", 412, 200, 1.0 * IN)]
    # dogru isaret ama kutusunun %85'i boyunda cizilmis: IoU ~0.7 < 0.80 -> FAIL (esik 0.3'e gevserse PASS olur: mutasyon yakalanir)
    y, kay = _sayfa(d, "olcek85.pdf", False, isaretler=iki, olcek=0.85)
    r = IA.kimlik_kapisi(y, kay, "PISCES", "SCORPIO")
    assert not r["PASS"] and 0.5 < r["en_dusuk_iou"] < IA.IOU_ESIK, r["olcum"]
    y, kay = _sayfa(d, "olcek97.pdf", False, isaretler=iki, olcek=0.97)
    assert IA.kimlik_kapisi(y, kay, "PISCES", "SCORPIO")["PASS"]
    # K8 ve dosya-cift eslemesi isaret kayitlarini da denetler
    yanlis = [dict(sayfa=1, tur="isaret", burc="ARIES", boy=40, kutu=(0, 0, 1, 1))]
    dogru = [dict(sayfa=1, tur="isaret", burc=b_, boy=40, kutu=(0, 0, 1, 1)) for b_ in ("PISCES", "SCORPIO")]
    assert not K.k8([("s1", "Pisces and Scorpio")], "Pisces", "Scorpio", kayit=yanlis)["PASS"]
    assert K.k8([("s1", "Pisces and Scorpio")], "Pisces", "Scorpio", kayit=dogru)["PASS"]
    p = d / "Love_Coupons_Pisces_Scorpio_MAIN_US_Letter.pdf"
    from reportlab.pdfgen import canvas
    c = canvas.Canvas(str(p), pagesize=(612, 792))
    c.setTitle("Love Coupon Book - Pisces & Scorpio")
    c.drawString(200, 400, "Pisces and Scorpio")
    c.showPage()
    c.save()
    assert K.cift_esleme(str(p), "Pisces", "Scorpio", kayit=dogru)["PASS"]
    assert not K.cift_esleme(str(p), "Pisces", "Scorpio", kayit=yanlis + dogru)["PASS"]
    assert not K.cift_esleme(str(p), "Pisces", "Scorpio", kayit=dogru[:1])["PASS"]


def test_j_duz_altin_isaret_bilinen_fail():
    kd = _kaynak(T.tmp() / "duz", duz=(236, 214, 150))
    od = T.tmp() / "duz_onb"
    IA.hazirla(str(kd), str(od), ["PISCES", "SCORPIO", "ARIES"], px=600, onayli=_onayli(kd))
    eski = os.environ["ANY_SIGN_ISARET_ONBELLEK"]
    os.environ["ANY_SIGN_ISARET_ONBELLEK"] = str(od)
    IA._OKU.clear()
    IA._SIL.clear()
    try:
        d = T.tmp()
        iki = [("PISCES", 200, 200, 1.0 * IN), ("SCORPIO", 412, 200, 1.0 * IN)]
        y, kay = _sayfa(d, "n.pdf", False, isaretler=iki)
        m, _ = _sayfa(d, "m.pdf", True, isaretler=iki)
        j = K.j_kapisi(y, m, kay, is_sayisi=2)
        kotu = [f for f in j["fail"] if f["tur"] == "isaret"]
        assert not j["PASS"] and len(kotu) == 1, j["fail"]           # yalniz duz PISCES FAIL, SCORPIO PASS
    finally:
        os.environ["ANY_SIGN_ISARET_ONBELLEK"] = eski
        IA._OKU.clear()
        IA._SIL.clear()


def test_yer_bilinen_fail():
    d = T.tmp()
    t, kay = _sayfa(d, "yer.pdf", False, isaretler=[], yazi_ustune=True)
    isr = [r for r in kay if r["tur"] == "isaret"]
    tt, _ = _sayfa(d, "yer_t.pdf", False, isaretler=[], yazi_ustune=True, cizme=True)
    r = IA.yer_kapisi(tt, [(x["sayfa"], x["kutu"]) for x in isr])
    assert not r["PASS"] and r["n"] == 2 and r["hata_n"] == 1, r       # yaziya binen FAIL, bos zemindeki PASS
    # pay sabiti: yazinin 2 pt ustunde biten kutu (dokunmuyor ama pay 4 pt icinde) FAIL; 8 pt uzak PASS
    from reportlab.pdfgen import canvas
    from reportlab.pdfbase import pdfmetrics
    O.fontlari_hazirla()
    tp = d / "pay.pdf"
    c = canvas.Canvas(str(tp), pagesize=(612, 792))
    c.setFont("Mont-SB", 14)
    c.drawString(100, 300, "MMMMMMMMMM")
    c.showPage()
    c.save()
    import numpy as np
    import pypdfium2 as pdfium
    dd = pdfium.PdfDocument(str(tp))
    g = np.asarray(dd[0].render(scale=4).to_pil().convert("L")) < 200
    dd.close()
    ust = (g.shape[0] - np.nonzero(g.any(1))[0].min()) / 4.0          # murekkebin ust siniri (pt, olculdu)
    assert pdfmetrics.getAscent("Mont-SB", 14) > ust - 300 > 5
    assert not IA.yer_kapisi(str(tp), [(1, (120, ust + 2, 160, ust + 42))])["PASS"]
    assert not IA.yer_kapisi(str(tp), [(1, (120, ust + 3.2, 160, ust + 43.2))])["PASS"]   # pay 4 pt'yi sabitler (2.5'e inerse PASS olur)
    assert IA.yer_kapisi(str(tp), [(1, (120, ust + 8, 160, ust + 48))])["PASS"]
    # renk esigi sabiti: zeminden 25 birim acik gri nokta (esik 12) FAIL; esik 40'a gevserse PASS olur
    gp = d / "gri.pdf"
    c = canvas.Canvas(str(gp), pagesize=(612, 792))
    c.setFillGray(230 / 255)
    c.rect(325, 325, 6, 6, stroke=0, fill=1)
    c.showPage()
    c.save()
    assert not IA.yer_kapisi(str(gp), [(1, (300, 300, 360, 360))])["PASS"]
    # oran sabiti: kutunun ~%2'sini kaplayan kucuk yabanci nokta FAIL (oran esigi %0.1)
    np_ = d / "nokta.pdf"
    c = canvas.Canvas(str(np_), pagesize=(612, 792))
    c.circle(330, 330, 2.5, stroke=0, fill=1)
    c.showPage()
    c.save()
    r = IA.yer_kapisi(str(np_), [(1, (300, 300, 360, 360))])
    assert not r["PASS"] and 0.001 < r["en_kotu"] < 0.05, r


if __name__ == "__main__":
    import time
    n = 0
    for ad, f in list(globals().items()):
        if ad.startswith("test_") and callable(f) and f.__module__ == __name__:
            t0 = time.time()
            f()
            n += 1
            print(f"ok {ad} {time.time() - t0:.0f} sn", flush=True)
    print(f"PASS test_isaret_altin {n} test")
