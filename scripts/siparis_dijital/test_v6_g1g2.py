#!/usr/bin/env python3
"""G1/G2 v6 pilot testleri (18 Ara 2026; ONERI v6, KARARLAR_20261218_81). Ag KAPALI; sahte sembol + gecici onbellek
test_dijital_g1g2'den. Her kapi bilinen PASS + bilinen FAIL ile denenir (CLAUDE.md KALITE KURALLARI 3).
Kapsam: sayfa sayisi (plan 120 / 76 -> 75, 39 / 49), PDF'ten sayim = veri (K2) ve takip satiri = oge (K3), K1 sablon,
K5 tekrar, K6 yasak ifade, K7 bagli isim alani (PDFium), K8 burc adi sizintisi, altin j (oge basina; duz altin FAIL,
kayit disi altin FAIL), determinizm, onayli uret_g1 / uret_g2 degismedi."""
import sys
from pathlib import Path

BURADA = Path(__file__).resolve().parent
sys.path.insert(0, str(BURADA))
sys.path.insert(0, str(BURADA / "dijital_g1g2"))
sys.path.insert(0, str(BURADA / "dijital_g1g2" / "v6"))

import test_dijital_g1g2 as T      # noqa: E402  (ag kapatma, sahte onbellek)
import g1g2_ortak as O              # noqa: E402
import zengin_ortak as Z            # noqa: E402
import altin_kayit as AK            # noqa: E402
import g1_v6                        # noqa: E402
import g2_v6                        # noqa: E402
import icerik as I                  # noqa: E402
import kapi_v6 as K                 # noqa: E402
import metin_g2 as T2               # noqa: E402

_URETIM = {}


def uretim():
    if not _URETIM:
        d = T.tmp()
        _URETIM["d"] = d
        _URETIM["g1"] = g1_v6.uret("PISCES_SCORPIO", str(d))
        _URETIM["g2"] = g2_v6.uret("PISCES_SCORPIO", str(d))
    return _URETIM


def test_sayfa_sayilari_ve_boy():
    u = uretim()
    bek = {("g1", "ana"): 120, ("g1", "bonus"): 76, ("g2", "ana"): 39, ("g2", "bonus"): 50}   # bonus: +1 Start here, G1 -1 takimyildiz
    for (urun, dosya), n in bek.items():
        for boy, olcu in (("Letter", T.LETTER), ("A4", tuple(round(x, 2) for x in T.A4))):
            y = u[urun][(dosya, boy)]["yol"]
            assert T.sayfalar(y) == [olcu] * n, (urun, dosya, boy, len(T.sayfalar(y)))


def test_k2_k3_pdf_sayimi_veriye_esit():
    u = uretim()
    veri = I.sayilar("PISCES_SCORPIO")
    assert veri == {k: v for k, v in I.PLAN.items()}, "veri sayilari plan sayilarindan farkli"
    for boy in ("Letter", "A4"):
        g1a = K.sayfa_metinleri(u["g1"][("ana", boy)]["yol"])
        g1b = K.sayfa_metinleri(u["g1"][("bonus", boy)]["yol"])
        g2a = K.sayfa_metinleri(u["g2"][("ana", boy)]["yol"])
        g2b = K.sayfa_metinleri(u["g2"][("bonus", boy)]["yol"])
        p1, p2 = K.g1_say(g1a, g1b), K.g2_say(g2a, g2b)
        for k in ("g1_mektup", "g1_etiket_esli", "g1_takip", "g1_hafta", "g1_bos_mektup", "g1_kagit", "g1_ozel_gun", "g1_icine"):
            assert p1[k] == veri[k], (boy, k, p1[k], veri[k])
        for k in ("g2_hazir", "g2_takip", "g2_date", "g2_soru_kart"):
            assert p2[k] == veri[k], (boy, k, p2[k], veri[k])
    # bilinen FAIL: bir mektup sayfasi ve takip sayfalarinin biri eksikse sayim tutmaz
    eksik = [t for i, t in enumerate(g1a) if i != 30]
    assert K.g1_say(eksik, g1b)["g1_mektup"] < veri["g1_mektup"]
    takipsiz = [t for t in g1a if "Letters 109 to 144" not in t]
    assert K.g1_say(takipsiz, g1b)["g1_takip"] == 108 != veri["g1_takip"]


def test_k1_sablon():
    u = uretim()
    t = {k: K.duz(" ".join(K.sayfa_metinleri(v["yol"]))) for k, v in u["g1"].items() if k[1] == "Letter"}
    r = K.k1({str(k): v for k, v in t.items()})
    assert r["PASS"] and r["sayim_cumlesi"] >= 1, r
    for kotu in ("Hello {fixed_sign}.", "This is a Aries day.", "an Pisces dream",
                 "Start at Scorpio, count three signs around the zodiac wheel and you land on Pisces."):
        assert not K.k1({"x": kotu})["PASS"], kotu


def test_k5_tekrar_bilinen_fail():
    kd = [("kupon", "Good for one playlist made just for you"), ("date", "Make a playlist of songs from the year you met"),
          ("kupon", "Good for one picnic for two"), ("date", "Have a picnic on the living room floor"),
          ("kupon", "Good for one coffee date"), ("date", "Try a coffee place neither of you has been to")]
    r = K.k5([("a", "Same line here."), ("b", "Same line here.")], kd)
    assert not r["PASS"] and r["n"]["birebir"] == 1 and r["n"]["kupon_date"] == 3, r["n"]
    cift = "PISCES_SCORPIO"
    kup = I.g2_kuponlar(cift)
    dn = I.date_night(cift)
    for eski in T2.DATE_ESKI_CIKAN:                                   # v6'da cikarilan 4 eski kart bugunku metinlerde yok
        assert eski not in [m for m, _ in dn]
    og = [("mektup", m.govde) for m in I.g1_mektuplar(cift)] + [("kupon", k.metin) for k in kup] + [("date", m) for m, _ in dn]
    r = K.k5(og, [])
    assert r["n"]["birebir"] == 0 and r["n"]["cumle"] == 0, r


def test_k6_yasak_ifade():
    u = uretim()
    for urun in ("g1", "g2"):
        for k, v in u[urun].items():
            r = K.k6({str(k): K.duz(" ".join(K.sayfa_metinleri(v["yol"])))})
            assert r["PASS"], r["bulgu"][:3]
    for kotu in ("Scorpio will always find you.", "Tell her you love her.", "We are meant to be.", "a \u2014 b",
                 "the best match", "5 Love Languages coupons", "your husband"):
        assert not K.k6({"x": kotu})["PASS"], kotu


def test_k7_bagli_isim_alani():
    u = uretim()
    for urun in ("g1", "g2"):
        v = u[urun][("ana", "Letter")]
        y = K.alan_yapisi(v["yol"])
        assert y["PASS"] and "/TiIt" in y["da"]["from_name"], y
        r = K.k7(v["yol"], "from_name", "Şule Zoë")
        bek = sum(1 for a in v["alan"] if a[1] == "from_name")
        assert r["PASS"] and r["widget"] == bek and r["sayfa"] > 1, (r, bek)
    # bilinen FAIL: ayri adli (yazim hatali) alan dolmaz -> beklenen widget sayisi tutmaz
    from reportlab.pdfgen import canvas
    import sayfa_ortak as S
    import alan_bagla
    p = T.tmp() / "alan.pdf"
    c = canvas.Canvas(str(p), pagesize=(300, 300))
    S.ALAN_KAYIT.clear()
    S.isim_alani(c, "from", 20, 200, 120)
    S.isim_alani(c, "from", 20, 150, 120)
    c.acroForm.textfield(name="from_nam", x=20, y=100, width=120, height=18, fontName="Times-Italic", fontSize=12)
    c.showPage()
    c.save()
    p.write_bytes(alan_bagla.bagla(p.read_bytes()))
    r = K.k7(str(p), "from_name", "LIAM")
    assert r["widget"] == 2 != 3, r


def test_k8_burc_adi_sizintisi():
    u = uretim()
    t = K.sayfa_metinleri(u["g1"][("bonus", "Letter")]["yol"])[:8]
    assert K.k8([(str(i), x) for i, x in enumerate(t)], "Pisces", "Scorpio")["PASS"]
    assert not K.k8([("x", t[3] + " Sagittarius")], "Pisces", "Scorpio")["PASS"]


def _j_pdf(d, ad, maske, duz_altin=False, kayitsiz=False):
    from reportlab.pdfgen import canvas
    from reportlab.lib.colors import HexColor
    from reportlab.lib.units import inch
    AK.bagla()
    AK.sifirla(maske)
    sym_b, sym_k, oran, _ = O.sembol_varliklari("PISCES_SCORPIO")
    O.fontlari_hazirla()
    y = str(d / ad)
    c = canvas.Canvas(y, pagesize=(612, 792), invariant=1)
    O.sembol_ciz(c, sym_b, oran, 306, 500, yukseklik=300)
    Z.altin_yazi(c, sym_k, "OPEN WHEN", "Mont-SB", 18, 306, 200, aralik=2)
    if duz_altin:                                         # kayitli ama duz renk altin yazi (gecis yok)
        i = AK._yeni(c, "yazi", (100, 90, 400, 130))
        c.setFillColor(AK._renk(i) if maske else HexColor("#A8812F"))
        c.setFont("Mont-SB", 24)
        c.drawString(110, 100, "FLAT GOLD")
    if kayitsiz:                                          # kayit disi duz altin dikdortgen
        c.setFillColor(HexColor("#A8812F"))
        c.rect(1.0 * inch, 0.6 * inch, 2 * inch, 0.3 * inch, stroke=0, fill=1)
    c.showPage()
    c.save()
    return y, list(AK.KAYIT)


def test_altin_j_bilinen_fail():
    d = T.tmp()
    y, kay = _j_pdf(d, "duz.pdf", False, duz_altin=True)
    ym, _ = _j_pdf(d, "duz_m.pdf", True, duz_altin=True)
    r = K.j_kapisi(y, ym, kay, dpi=300, is_sayisi=1)
    assert not r["PASS"] and (r["fail_n"] + r["olculemedi_n"]) >= 1, r
    y, kay = _j_pdf(d, "kd.pdf", False, kayitsiz=True)
    ym, _ = _j_pdf(d, "kd_m.pdf", True, kayitsiz=True)
    r = K.j_kapisi(y, ym, kay, dpi=300, is_sayisi=1)
    assert not r["PASS"] and sum(r["kayit_disi_px"].values()) > 1000, r
    AK.sifirla(False)


def test_k4_yazi_cakismasi():
    u = uretim()
    for urun in ("g1", "g2"):
        for k, v in u[urun].items():
            r = K.cakisma(v["yol"])
            assert r["PASS"], (urun, k, r["ornek"][:3])
    from reportlab.pdfgen import canvas
    p = T.tmp() / "cakisma.pdf"
    c = canvas.Canvas(str(p), pagesize=(300, 300))
    c.setFont("Helvetica", 14)
    c.drawString(20, 150, "September")
    c.drawString(60, 152, "Open in")                       # bilinen FAIL: ust uste binen iki yazi
    c.showPage()
    c.save()
    assert not K.cakisma(str(p))["PASS"]


def test_determinizm():
    d = T.tmp()
    a = g2_v6.uret("PISCES_SCORPIO", str(d))
    b = uretim()["g2"]
    for k in a:
        assert T.sha(a[k]["yol"]) == T.sha(b[k]["yol"]), k


def test_onayli_surum_degismedi():
    T.test_altin_sha256()


if __name__ == "__main__":
    import time
    n = 0
    for ad, f in list(globals().items()):
        if ad.startswith("test_") and callable(f) and f.__module__ == __name__:
            t0 = time.time()
            f()
            n += 1
            print(f"ok {ad} {time.time() - t0:.0f} sn", flush=True)
    print(f"PASS test_v6_g1g2 {n} test")
