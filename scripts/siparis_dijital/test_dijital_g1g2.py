#!/usr/bin/env python3
"""G1 (Open When) / G2 (ask kuponu) PDF uretim testleri (U2, 18 Ara 2026): sahte kucuk sembol PNG'si, gecici onbellek, ag KAPALI
(alt surecte de: PYTHONPATH'e konan sitecustomize.py). Drive / Etsy / musteri yok; rclone sahte (Python betigi).
Kapsam: onbellek hazirligi (yerel + sahte rclone, eksik kaynak, rclone hatasi 3 deneme, kaynak degisti kapisi, manifest ad kacisi), onbellek yok / cift yok / bozuk dosya / font uyusmazligi -> acik hata
ve PDF yok; G1 7 sayfa, G2 8 sayfa; US Letter 612x792 pt, A4 595.28x841.89 pt; determinizm (sha256, onbellek yeniden kurulunca da);
altin sha256 (4 PDF); surum kapisi + ANY_SIGN_PYTHON; bilinmeyen burc; ters sira; yasak metin (AI, 24 saat vaadi, premium vb.); any_sign_uretim adaptoru (alt surec) ve any_sign_pair akisi uctan uca.
Kurulum: scripts/siparis_dijital/dijital_g1g2/requirements.txt. pytest ile ya da tek basina kosar. Receipt no 900000000N test bicimi."""
import hashlib
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import textwrap
import atexit
from pathlib import Path

BURADA = Path(__file__).resolve().parent
URETIM = BURADA / "dijital_g1g2"
sys.path.insert(0, str(BURADA))
sys.path.insert(0, str(URETIM))


def _ag_yok(*a, **k):
    raise RuntimeError("TEST AGI KAPALI")


socket.socket.connect = _ag_yok
socket.socket.connect_ex = _ag_yok
socket.create_connection = _ag_yok
socket.getaddrinfo = _ag_yok

TMP_KOK = Path(tempfile.mkdtemp(prefix="test_dijital_g1g2_"))   # tum gecici klasorler bunun altinda; cikista silinir
atexit.register(shutil.rmtree, TMP_KOK, True)


def tmp():
    return Path(tempfile.mkdtemp(dir=TMP_KOK))


_AG_KAPAT = tmp()
(_AG_KAPAT / "sitecustomize.py").write_text(textwrap.dedent("""
    import socket
    def _ag_yok(*a, **k):
        raise RuntimeError("TEST AGI KAPALI (alt surec)")
    socket.socket.connect = _ag_yok
    socket.socket.connect_ex = _ag_yok
    socket.create_connection = _ag_yok
    socket.getaddrinfo = _ag_yok
"""), encoding="utf-8")
os.environ["PYTHONPATH"] = os.pathsep.join([str(_AG_KAPAT)] + [x for x in [os.environ.get("PYTHONPATH")] if x])

from PIL import Image, ImageDraw   # noqa: E402
import pypdfium2 as pdfium         # noqa: E402

import g1g2_ortak as O             # noqa: E402
import sembol_onbellek as S        # noqa: E402
import uret_g1                     # noqa: E402
import uret_g2                     # noqa: E402
import any_sign_uretim as AU       # noqa: E402
import any_sign_pair as A          # noqa: E402

LETTER = (612.0, 792.0)
A4 = (595.2756, 841.8898)
YASAK = [re.compile(r"\bAI\b"), re.compile(r"artificial", re.I), re.compile(r"within\s+24\s+hours", re.I),
         re.compile(r"24\s*hours", re.I), re.compile("—|–"),                 # AI beyani / ilan teslim vaadi / uzun-orta tire
         re.compile(r"premium", re.I), re.compile(r"museum", re.I), re.compile(r"gicl[eé]e", re.I),   # depo CLAUDE.md urun metni yasaklari
         re.compile(r"hahnem[uü]e?hle", re.I), re.compile(r"long[\s-]*lasting", re.I), re.compile(r"photo\s*rag", re.I)]


def sahte_sembol(yol, renk=(201, 168, 90, 255), genis=False):
    """kucuk deterministik saydam PNG (kenarda saydam pay: kirpma da test edilir)."""
    w, h = (180, 70) if genis else (120, 110)
    im = Image.new("RGBA", (w + 40, h + 30), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.ellipse([20, 15, 20 + w // 2, 15 + h], fill=renk)
    d.rectangle([20 + w // 3, 15 + h // 4, 20 + w, 15 + 3 * h // 4], fill=(120, 90, 30, 255))
    im.save(yol)


KAYNAK = tmp() / "ANA_SEMBOL78"
KAYNAK.mkdir()
sahte_sembol(KAYNAK / "PISCES_SCORPIO_ana.png")
sahte_sembol(KAYNAK / "LEO_LEO_ana.png", renk=(180, 140, 60, 255))
sahte_sembol(KAYNAK / "AQUARIUS_AQUARIUS_ana.png", genis=True)
ONB = tmp() / "onbellek"
_YENI, _EKSIK, _DEGISTI = S.hazirla(str(KAYNAK), str(ONB), ["AQUARIUS_AQUARIUS", "LEO_LEO", "PISCES_SCORPIO"], log=lambda *_: None)
os.environ["ANY_SIGN_SEMBOL_ONBELLEK"] = str(ONB)


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def sayfalar(p):
    d = pdfium.PdfDocument(str(p))
    try:
        return [tuple(round(x, 2) for x in d[i].get_size()) for i in range(len(d))]
    finally:
        d.close()


def metin(p):
    d = pdfium.PdfDocument(str(p))
    try:
        return " ".join(" ".join(d[i].get_textpage().get_text_range() for i in range(len(d))).split())   # satir kirilimi = bosluk
    finally:
        d.close()


def onbellek_kopya():
    """fontlari ve sembolleri kopyalanmis yeni onbellek (font uretimi tekrarlanmaz)."""
    d = tmp() / "onb"
    shutil.copytree(ONB, d)
    return d


def hata_bekle(f, tur, parca):
    try:
        f()
    except tur as e:
        assert parca in str(e), (parca, str(e))
        return e
    raise AssertionError(f"{tur.__name__} beklenirdi ({parca})")


# ---------------------------------------------------------------- onbellek
def test_onbellek_hazirligi_manifest():
    assert _EKSIK == [] and _DEGISTI == [] and sorted(_YENI) == ["AQUARIUS_AQUARIUS", "LEO_LEO", "PISCES_SCORPIO"]
    m = json.loads((ONB / O.MANIFEST).read_text(encoding="utf-8"))
    k = m["ciftler"]["PISCES_SCORPIO"]
    assert k["kaynak_sha256"] == sha(KAYNAK / "PISCES_SCORPIO_ana.png")
    with Image.open(ONB / k["buyuk"]) as b, Image.open(ONB / k["kucuk"]) as c:
        assert b.width == O.BUYUK_PX and c.width == O.KUCUK_PX
        assert b.getchannel("A").getbbox() == (0, 0, b.width, b.height)          # saydam kenar kirpildi
    assert sorted(p.name for p in (ONB / "fonts").iterdir()) == sorted(v[1] for v in O.FONTLAR.values())


def test_onbellek_eksik_kaynak_cikis_1_manifest_disi():
    d = tmp() / "onb"
    shutil.copytree(ONB / "fonts", d / "fonts")
    assert S.main(["--kaynak", str(KAYNAK), "--onbellek", str(d), "--cift", "LEO_LEO", "ARIES_TAURUS"]) == 1
    c = O.manifest_oku(str(d))
    assert sorted(c) == ["LEO_LEO"]
    assert S.main(["--kaynak", str(KAYNAK), "--onbellek", str(d), "--cift", "Leo_Ofis"]) == 2          # bilinmeyen burc


def test_onbellek_sahte_rclone_salt_okuma():
    """rclone uzagi: yalniz `copy --include /<CIFT>_ana.png --max-depth 1` (okuma); uzakta yazim yok."""
    uzak = tmp()
    shutil.copytree(KAYNAK, uzak / "ASTROLOVE" / "ANA_SEMBOL78_KATMAN_20261008")
    (uzak / "ASTROLOVE" / "ANA_SEMBOL78_KATMAN_20261008" / "LEO_LEO_std_alfa.npz").write_bytes(b"x")
    log = tmp() / "rclone.log"
    eski = S.RCLONE
    S.RCLONE = [sys.executable, str(sahte_rclone_betigi()), str(uzak), str(log)]
    try:
        d = tmp() / "onb"
        shutil.copytree(ONB / "fonts", d / "fonts")
        once = sorted(str(p.relative_to(uzak)) for p in uzak.rglob("*"))
        assert S.main(["--kaynak", "gdrive:ASTROLOVE/ANA_SEMBOL78_KATMAN_20261008", "--onbellek", str(d),
                       "--cift", "PISCES_SCORPIO", "LEO_LEO"]) == 0
        assert sorted(str(p.relative_to(uzak)) for p in uzak.rglob("*")) == once                    # uzak degismedi
        cagri = [json.loads(s) for s in log.read_text(encoding="utf-8").splitlines()]
        assert [c[0] for c in cagri] == ["copy"] and "--max-depth" in cagri[0]
        assert sorted(c for i, c in enumerate(cagri[0]) if i and cagri[0][i - 1] == "--include") == ["/LEO_LEO_ana.png", "/PISCES_SCORPIO_ana.png"]
        assert sha(d / "PISCES_SCORPIO_sym_1500.png") == sha(ONB / "PISCES_SCORPIO_sym_1500.png")
        assert not (d / "LEO_LEO_std_alfa.npz").exists()
    finally:
        S.RCLONE = eski


def test_onbellek_yoksa_acik_hata_pdf_yok():
    bos = tmp() / "yok"
    out = tmp()
    eski = os.environ["ANY_SIGN_SEMBOL_ONBELLEK"]
    os.environ["ANY_SIGN_SEMBOL_ONBELLEK"] = str(bos)
    try:
        shutil.copytree(ONB / "fonts", bos / "fonts")                  # fontlar var, manifest yok
        hata_bekle(lambda: uret_g1.uret("PISCES_SCORPIO", str(out)), O.OnbellekHatasi, "sembol onbellegi yok")
        hata_bekle(lambda: uret_g2.uret("PISCES_SCORPIO", str(out)), O.OnbellekHatasi, "sembol onbellegi yok")
    finally:
        os.environ["ANY_SIGN_SEMBOL_ONBELLEK"] = eski
    assert not any(out.rglob("*.pdf"))


def test_onbellekte_cift_yok_hata():
    out = tmp()
    hata_bekle(lambda: uret_g1.uret("ARIES_TAURUS", str(out)), O.OnbellekHatasi, "onbellekte cift yok: ARIES_TAURUS")
    assert not any(out.rglob("*.pdf"))


def test_bozuk_onbellek_dosyasi_hata():
    d = onbellek_kopya()
    with open(d / "LEO_LEO_sym_480.png", "ab") as f:
        f.write(b"bozuk")
    (d / "PISCES_SCORPIO_sym_1500.png").unlink()
    out = tmp()
    hata_bekle(lambda: O.sembol_varliklari("LEO_LEO", str(d)), O.OnbellekHatasi, "eksik ya da bozuk")
    hata_bekle(lambda: O.sembol_varliklari("PISCES_SCORPIO", str(d)), O.OnbellekHatasi, "eksik ya da bozuk")
    (d / O.MANIFEST).write_text("{bozuk", encoding="utf-8")
    hata_bekle(lambda: O.manifest_oku(str(d)), O.OnbellekHatasi, "manifesti bozuk")
    assert not any(out.rglob("*.pdf"))


def test_font_sha_uyusmazsa_hata():
    """beklenen font sha'si tutmazsa (farkli fontTools surumu benzetimi) uretim yok."""
    d = onbellek_kopya()
    eski = O.FONTLAR["Mont-R"]
    O.FONTLAR["Mont-R"] = eski[:4] + ("0" * 64,)
    try:
        hata_bekle(lambda: O.fontlari_hazirla(str(d)), O.OnbellekHatasi, "font dogrulanamadi: Montserrat-Regular.ttf")
    finally:
        O.FONTLAR["Mont-R"] = eski
    # bozulmus font dosyasi yeniden uretilir ve dogrulanir
    with open(d / "fonts" / "Montserrat-Regular.ttf", "ab") as f:
        f.write(b"x")
    O.fontlari_hazirla(str(d))
    assert sha(d / "fonts" / "Montserrat-Regular.ttf") == O.FONTLAR["Mont-R"][4]
    O.fontlari_hazirla()                                               # kayitli fontlar yeniden ana onbellekten


def test_onbellek_rclone_hatasi_3_deneme_eski_manifest_korunur():
    uzak = tmp()
    (uzak / "_RCLONE_HATA").write_text("1", encoding="utf-8")
    log = tmp() / "rclone.log"
    d = onbellek_kopya()
    once = (d / O.MANIFEST).read_bytes()
    eski_rc, eski_b = S.RCLONE, S.BEKLE
    S.RCLONE, S.BEKLE = [sys.executable, str(sahte_rclone_betigi()), str(uzak), str(log)], (0, 0, 0)
    try:
        assert S.main(["--kaynak", "gdrive:ASTROLOVE/ANA_SEMBOL78_KATMAN_20261008", "--onbellek", str(d), "--cift", "LEO_LEO"]) == 1
    finally:
        S.RCLONE, S.BEKLE = eski_rc, eski_b
    assert len(log.read_text(encoding="utf-8").splitlines()) == 3                          # 3 deneme
    assert (d / O.MANIFEST).read_bytes() == once                                           # eski manifest aynen
    O.sembol_varliklari("LEO_LEO", str(d))                                                 # onbellek kullanilabilir


def test_onbellek_kaynak_degisti_kapisi():
    """ayni kaynak: atlanir (dosya yeniden yazilmaz); degisen kaynak: onbellek degismez, cikis 1; --yeniden: guncellenir."""
    kay = tmp() / "k"
    shutil.copytree(KAYNAK, kay)
    d = onbellek_kopya()
    m0 = O.manifest_oku(str(d))
    t0 = os.path.getmtime(d / "LEO_LEO_sym_480.png")
    assert S.main(["--kaynak", str(kay), "--onbellek", str(d), "--cift", "LEO_LEO"]) == 0
    assert os.path.getmtime(d / "LEO_LEO_sym_480.png") == t0 and O.manifest_oku(str(d)) == m0
    sahte_sembol(kay / "LEO_LEO_ana.png", renk=(10, 200, 10, 255))                       # kaynak degisti
    assert S.main(["--kaynak", str(kay), "--onbellek", str(d), "--cift", "LEO_LEO"]) == 1
    assert O.manifest_oku(str(d)) == m0 and sha(d / "LEO_LEO_sym_480.png") == m0["LEO_LEO"]["kucuk_sha256"]
    assert S.main(["--kaynak", str(kay), "--onbellek", str(d), "--cift", "LEO_LEO", "--yeniden"]) == 0
    m1 = O.manifest_oku(str(d))
    assert m1["LEO_LEO"]["kaynak_sha256"] == sha(kay / "LEO_LEO_ana.png") != m0["LEO_LEO"]["kaynak_sha256"]
    assert m1["LEO_LEO"]["kucuk_sha256"] != m0["LEO_LEO"]["kucuk_sha256"] and m1["PISCES_SCORPIO"] == m0["PISCES_SCORPIO"]
    O.sembol_varliklari("LEO_LEO", str(d))


def test_manifest_dosya_adi_yol_kacisi_reddedilir():
    d = onbellek_kopya()
    m = json.loads((d / O.MANIFEST).read_text(encoding="utf-8"))
    for kotu in ("../PISCES_SCORPIO_sym_1500.png", "alt/PISCES_SCORPIO_sym_1500.png", "LEO_LEO_sym_1500.png"):
        m["ciftler"]["PISCES_SCORPIO"]["buyuk"] = kotu
        (d / O.MANIFEST).write_text(json.dumps(m), encoding="utf-8")
        hata_bekle(lambda: O.sembol_varliklari("PISCES_SCORPIO", str(d)), O.OnbellekHatasi, "gecersiz dosya adi")


def test_onbellek_yoksa_font_uretimine_girmez():
    """eksik onbellek / cift once yakalanir: fontlari_hazirla (ilk sefer ~80 sn) cagrilmaz."""
    eski_f, eski_e = O.fontlari_hazirla, os.environ["ANY_SIGN_SEMBOL_ONBELLEK"]

    def patla(*a, **k):
        raise AssertionError("font hazirligi onbellek kontrolunden once cagrildi")
    O.fontlari_hazirla = patla
    try:
        hata_bekle(lambda: uret_g1.uret("ARIES_TAURUS", str(tmp())), O.OnbellekHatasi, "onbellekte cift yok")
        os.environ["ANY_SIGN_SEMBOL_ONBELLEK"] = str(tmp() / "yok")
        hata_bekle(lambda: uret_g2.uret("PISCES_SCORPIO", str(tmp())), O.OnbellekHatasi, "sembol onbellegi yok")
    finally:
        O.fontlari_hazirla = eski_f
        os.environ["ANY_SIGN_SEMBOL_ONBELLEK"] = eski_e


def test_surum_kapisi():
    """kurulu Pillow / reportlab / fontTools requirements.txt pinine esit olmali; farkta SurumHatasi, PDF yok."""
    pin = O.pinler()
    assert set(O.SURUM_PAKET) <= set(pin) and O.kurulu_surumler() == {k: pin[k] for k in O.SURUM_PAKET}
    O.surum_kontrol()
    for paket in O.SURUM_PAKET:
        k = dict(O.kurulu_surumler(), **{paket: "0.0.1"})
        hata_bekle(lambda: O.surum_kontrol(kurulu=k), O.SurumHatasi, paket)
    out = tmp()
    eski = O.kurulu_surumler
    O.kurulu_surumler = lambda: dict(eski(), pillow="11.0.0")
    try:
        hata_bekle(lambda: uret_g1.uret("PISCES_SCORPIO", str(out)), O.SurumHatasi, "pillow 11.0.0 != ")
    finally:
        O.kurulu_surumler = eski
    assert not any(out.rglob("*.pdf"))


def test_adaptor_surum_tutmazsa_uretim_hatasi_ve_any_sign_python():
    """alt surec: requirements pini farkli -> SurumHatasi -> UretimHatasi; ANY_SIGN_PYTHON gecersiz yol -> UretimHatasi."""
    d = tmp() / "uretim"
    shutil.copytree(URETIM, d, ignore=shutil.ignore_patterns("_onbellek", "__pycache__"))
    (d / "requirements.txt").write_text("pillow==0.0.1\nreportlab==0.0.1\nfonttools==0.0.1\n", encoding="utf-8")
    out = tmp() / "c"
    e = hata_bekle(lambda: AU.uret("G1", "PISCES_SCORPIO", out, dizin=d), AU.UretimHatasi, "SurumHatasi")
    assert not any(out.rglob("*.pdf")), e
    eski = os.environ.get("ANY_SIGN_PYTHON")
    os.environ["ANY_SIGN_PYTHON"] = str(tmp() / "yok" / "python")
    try:
        hata_bekle(lambda: AU.uret("G1", "PISCES_SCORPIO", out, dizin=URETIM), AU.UretimHatasi, "ANY_SIGN_PYTHON")
        os.environ["ANY_SIGN_PYTHON"] = sys.executable                                      # gecerli venv python'u
        assert len(AU.uret("G2", "PISCES_SCORPIO", out, dizin=URETIM)) == 2
    finally:
        if eski is None:
            os.environ.pop("ANY_SIGN_PYTHON", None)
        else:
            os.environ["ANY_SIGN_PYTHON"] = eski
    assert "ANY_SIGN_PYTHON" in AU.suzulmus_ortam({"ANY_SIGN_PYTHON": "x", "ETSY_API_KEY": "y"})


# ---------------------------------------------------------------- PDF
def test_g1_7_sayfa_letter_a4():
    out = tmp()
    pl, pa = uret_g1.uret("PISCES_SCORPIO", str(out))
    assert Path(pl).name == "OpenWhen_Letters_Pisces_Scorpio_US_Letter.pdf" and Path(pa).name == "OpenWhen_Letters_Pisces_Scorpio_A4.pdf"
    assert sayfalar(pl) == [LETTER] * 7 and sayfalar(pa) == [tuple(round(x, 2) for x in A4)] * 7
    t = metin(pl)
    for p in ["Open When Letters", "How to use", "you want to know how much I love you", "With love,", "Thank you for your order.",
              "www.etsy.com/shop/AstroLoveArt"]:
        assert p in t, p


def test_g2_8_sayfa_letter_a4():
    out = tmp()
    pl, pa = uret_g2.uret("PISCES_SCORPIO", str(out))
    assert Path(pl).name == "Love_Coupons_Pisces_Scorpio_US_Letter.pdf" and Path(pa).name == "Love_Coupons_Pisces_Scorpio_A4.pdf"
    assert sayfalar(pl) == [LETTER] * 8 and sayfalar(pa) == [tuple(round(x, 2) for x in A4)] * 8
    t = metin(pa)
    for p in ["Love Coupons", "Good for one yes day", "This coupon is good for:", "Made with love", "Thank you for your order."]:
        assert p in t, p


def test_genis_sembol_cift_uretilir():
    out = tmp()
    for m in (uret_g1, uret_g2):
        for p in m.uret("AQUARIUS_AQUARIUS", str(out / m.__name__)):
            assert Path(p).stat().st_size > 0


def test_determinizm_sha256():
    a, b = tmp(), tmp()
    for m in (uret_g1, uret_g2):
        x = [sha(p) for p in m.uret("PISCES_SCORPIO", str(a / m.__name__))]
        y = [sha(p) for p in m.uret("PISCES_SCORPIO", str(b / m.__name__))]
        assert x == y and x[0] != x[1], m.__name__
    # onbellek bastan yeniden kurulunca da ayni bayt (ayni sembol kaynagi)
    d = tmp() / "onb2"
    shutil.copytree(ONB / "fonts", d / "fonts")
    S.hazirla(str(KAYNAK), str(d), ["PISCES_SCORPIO"], log=lambda *_: None)
    assert sha(d / "PISCES_SCORPIO_sym_480.png") == sha(ONB / "PISCES_SCORPIO_sym_480.png")
    eski = os.environ["ANY_SIGN_SEMBOL_ONBELLEK"]
    os.environ["ANY_SIGN_SEMBOL_ONBELLEK"] = str(d)
    try:
        z = [sha(p) for p in uret_g1.uret("PISCES_SCORPIO", str(tmp()))]
    finally:
        os.environ["ANY_SIGN_SEMBOL_ONBELLEK"] = eski
    assert z == [sha(p) for p in sorted(Path(a / "uret_g1").glob("*.pdf"), key=lambda p: "A4" in p.name)]
    # farkli sembol farkli PDF (test FAIL verebilir: sembol PDF'e giriyor)
    assert [sha(p) for p in uret_g1.uret("LEO_LEO", str(tmp()))][0] != z[0]


# Altin sha256: testin sahte PISCES_SCORPIO sembolu + requirements.txt pinleri ile uretilen 4 PDF (18 Ara 2026, Windows Python 3.12 ve
# ubuntu-24.04 CI ayni). Kutuphane / font / kod kaynakli bayt kaymasi burada FAIL verir; bilincli degisiklikte yeniden olculup yazilir.
ALTIN = {
    ("G1", "OpenWhen_Letters_Pisces_Scorpio_US_Letter.pdf"): "100549016f7973efb0f2d7e3aba7da0323647e6911c526847de4c9b78d78adee",
    ("G1", "OpenWhen_Letters_Pisces_Scorpio_A4.pdf"): "65d273bac754fd1024f7d00337f8b718b5f666f38c09586c8e1758c5fadba2ad",
    ("G2", "Love_Coupons_Pisces_Scorpio_US_Letter.pdf"): "cff7abc628d4845fc4a26d565ead16a2a9029fb39245f6666089062c4f65d7f3",
    ("G2", "Love_Coupons_Pisces_Scorpio_A4.pdf"): "c66c07e09c928c167f9fe41f932fd87bf51c2186aaf4434cac95eca8dcc1526b",
}


def test_altin_sha256():
    olcum = {}
    for urun, m in (("G1", uret_g1), ("G2", uret_g2)):
        for p in m.uret("PISCES_SCORPIO", str(tmp())):
            olcum[(urun, Path(p).name)] = sha(p)
    if os.environ.get("ALTIN_YAZDIR"):
        print(json.dumps({f"{k[0]}|{k[1]}": v for k, v in olcum.items()}, indent=1))
    assert olcum == ALTIN, olcum


def test_bilinmeyen_burc_hata():
    out = tmp()
    for f in (lambda: uret_g1.uret_teslim("Scorpio", "Ophiuchus", klasor=str(out)),
              lambda: uret_g2.uret("PISCES_SCORPION", str(out)),
              lambda: uret_g1.uret("PISCES", str(out)),
              lambda: uret_g2.uret_teslim("Akrep", "Balik", klasor=str(out))):
        try:
            f()
            raise AssertionError("bilinmeyen burc kabul edildi")
        except ValueError as e:
            assert "Bilinmeyen burc" in str(e) or "Cift bicimi" in str(e), str(e)
    try:
        uret_g1.uret_teslim("Pisces", "Scorpio")
        raise AssertionError("klasorsuz uretim")
    except ValueError:
        pass
    assert not any(out.rglob("*.pdf"))


def test_ters_sira():
    """Burc sirasi sembolu degistirmez (tek dosya anahtari PISCES_SCORPIO). Modul duzeyinde gorunen ad / dosya adi alicinin sirasidir;
    siparis akisinda burc_normalize ayni anahtari verdigi icin iki sira AYNI dosya adini verir (test_any_sign_pair_uctan_uca)."""
    assert O.cift_coz("Scorpio", "Pisces")[0] == O.cift_coz("PISCES", "SCORPIO")[0] == O.cift_coz("scorpio_pisces")[0] == "PISCES_SCORPIO"
    a = uret_g1.uret_teslim("Pisces", "Scorpio", klasor=str(tmp()))
    b = uret_g1.uret_teslim("Scorpio", "Pisces", klasor=str(tmp()))
    assert Path(a[0]).name == "OpenWhen_Letters_Pisces_Scorpio_US_Letter.pdf"
    assert Path(b[0]).name == "OpenWhen_Letters_Scorpio_Pisces_US_Letter.pdf"
    assert sha(a[0]) != sha(b[0])                                          # kapak / kitapcikta gorunen sira farkli
    c = uret_g2.uret("PISCES_SCORPIO", str(tmp()))
    d = uret_g2.uret_teslim("PISCES", "SCORPIO", klasor=str(tmp()))
    assert [Path(p).name for p in c] == [Path(p).name for p in d] and [sha(p) for p in c] == [sha(p) for p in d]


def test_yasak_metin_yok_pdf_ve_kod():
    out = tmp()
    pdf = uret_g1.uret("LEO_LEO", str(out / "g1")) + uret_g2.uret("LEO_LEO", str(out / "g2"))
    for p in pdf:
        t = metin(p)
        for r in YASAK:
            assert not r.search(t), (Path(p).name, r.pattern)
        assert "AstroLove " not in t.replace("AstroLoveArt", "")                 # marka adi tam (MARKA ADI kurali)
    for k in URETIM.glob("*.py"):
        s = k.read_text(encoding="utf-8")
        for r in YASAK:
            assert not r.search(s), (k.name, r.pattern)
    # mutasyon: yasak tarama gercekten yakalar
    assert YASAK[0].search("made with AI") and YASAK[2].search("sent within 24 hours")


# ---------------------------------------------------------------- adaptor + akis
def test_adaptor_alt_surec_uctan_uca():
    """any_sign_uretim.uret varsayilan dizin = dijital_g1g2; ayri alt surecte (ag kapali) uretir, ara dosya kalmaz."""
    eski = os.environ.pop("ANY_SIGN_URETIM_DIR", None)
    try:
        assert AU.uretim_dizini().resolve() == URETIM.resolve()                  # varsayilan; ortam degiskeni yalniz gecersiz kilma
    finally:
        if eski is not None:
            os.environ["ANY_SIGN_URETIM_DIR"] = eski
    for urun, m in (("G1", uret_g1), ("G2", uret_g2)):
        out = tmp() / "c"
        r = AU.uret(urun, "PISCES_SCORPIO", out, dizin=URETIM)
        dogrudan = m.uret("PISCES_SCORPIO", str(tmp()))
        assert [p.name for p in r] == [Path(p).name for p in dogrudan]
        assert [sha(p) for p in r] == [sha(p) for p in dogrudan]
        assert sorted(p.name for p in out.iterdir()) == sorted(p.name for p in r)


def test_adaptor_onbellek_yoksa_uretim_hatasi():
    eski = os.environ["ANY_SIGN_SEMBOL_ONBELLEK"]
    os.environ["ANY_SIGN_SEMBOL_ONBELLEK"] = str(tmp() / "yok")
    out = tmp() / "c"
    try:
        e = hata_bekle(lambda: AU.uret("G1", "PISCES_SCORPIO", out, dizin=URETIM), AU.UretimHatasi, "onbellegi yok")
    finally:
        os.environ["ANY_SIGN_SEMBOL_ONBELLEK"] = eski
    assert "OnbellekHatasi" in str(e) and not any(out.rglob("*.pdf"))


SAHTE_RCLONE = r'''
import json, shutil, sys
from pathlib import Path
kok, log = Path(sys.argv[1]), Path(sys.argv[2])
arg = sys.argv[3:]
with open(log, "a", encoding="utf-8") as f:
    f.write(json.dumps(arg) + "\n")
if (kok / "_RCLONE_HATA").exists():                           # ag / yetki hatasi benzetimi
    sys.stderr.write("ERROR : Failed to copy: boom\n"); sys.exit(1)
def yol(u):
    assert u.startswith("gdrive:"), u
    return kok / u[len("gdrive:"):]
if arg[0] == "lsf":
    y = yol(arg[1])
    if not y.is_dir():
        sys.stderr.write("ERROR : error listing: directory not found\n"); sys.exit(3)
    if "--dirs-only" in arg:
        print("".join(p.name + "/\n" for p in sorted(y.iterdir()) if p.is_dir()), end="")
    else:
        dos = y.rglob("*") if "-R" in arg else y.iterdir()
        print("".join(str(p.relative_to(y)).replace("\\", "/") + "\n" for p in sorted(dos) if p.is_file()), end="")
elif arg[0] == "copy" and arg[1].startswith("gdrive:"):          # okuma: uzak -> yerel, --include /AD
    kay, hed = yol(arg[1]), Path(arg[2])
    inc = {arg[i + 1].lstrip("/") for i, a in enumerate(arg) if a == "--include"}
    hed.mkdir(parents=True, exist_ok=True)
    for p in sorted(kay.iterdir()):
        if p.is_file() and (not inc or p.name in inc):
            shutil.copy2(p, hed / p.name)
elif arg[0] == "copy":                                        # yazim: yerel -> uzak
    kay, hed = Path(arg[1]), yol(arg[2])
    for p in sorted(kay.rglob("*")):
        if p.is_file():
            h = hed / p.relative_to(kay); h.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(p, h)
elif arg[0] == "copyto":
    h = yol(arg[2]); h.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(arg[1], h)
else:
    sys.stderr.write("beklenmeyen rclone komutu\n"); sys.exit(9)
'''


def sahte_rclone_betigi():
    p = tmp() / "sahte_rclone.py"
    p.write_text(SAHTE_RCLONE, encoding="utf-8")
    return p


def test_any_sign_pair_uctan_uca():
    """receipt (ozet bicimi) -> burc_normalize -> adaptor -> GERCEK G1/G2 uretimi -> sahte rclone Drive hedefi (TAMAM isareti).
    Iki alici ters sirayla yazar: ayni dosya adlari ve ayni sha256."""
    uzak, log = tmp(), tmp() / "rclone.log"
    betik = sahte_rclone_betigi()
    eski_rc = A.Hedef._rc
    A.Hedef._rc = lambda self, arg: subprocess.run([sys.executable, str(betik), str(uzak), str(log), *arg], capture_output=True, text=True)
    ilan = {"1111111111": "G1", "2222222222": "G2"}

    def rc(no, lid, a, b):
        return {"receipt_id": no, "kalemler": [{"listing_id": int(lid), "sku": None, "adet": 1, "varyasyon": [
            {"ad": "Your sign", "deger": a}, {"ad": "Partner's sign", "deger": b}]}]}
    try:
        h = A.Hedef("gdrive:ASTROLOVE/SIPARIS_DIJITAL")
        say = A.isle([rc(9000000101, "1111111111", "Scorpio", "Pisces"), rc(9000000102, "1111111111", "Pisces", "Scorpio"),
                      rc(9000000103, "2222222222", "Scorpio", "Pisces"), rc(9000000104, "2222222222", "Aries", "Taurus")],
                     ilan, h, simdi=1797552000.0)
    finally:
        A.Hedef._rc = eski_rc
    assert say["hazir"] == 3 and say["uyari"] == 1 and say["hata"] == 0, say
    k = uzak / "ASTROLOVE" / "SIPARIS_DIJITAL"
    pdf = lambda r: sorted(p.name for p in (k / r).glob("*.pdf"))           # noqa: E731
    assert pdf("9000000101") == pdf("9000000102") == ["OpenWhen_Letters_Pisces_Scorpio_A4.pdf", "OpenWhen_Letters_Pisces_Scorpio_US_Letter.pdf"]
    assert [sha(k / "9000000101" / n) for n in pdf("9000000101")] == [sha(k / "9000000102" / n) for n in pdf("9000000102")]
    assert pdf("9000000103") == ["Love_Coupons_Pisces_Scorpio_A4.pdf", "Love_Coupons_Pisces_Scorpio_US_Letter.pdf"]
    for r in ("9000000101", "9000000103"):
        assert (k / r / A.TAMAM_DOSYA).is_file() and (k / r / A.NOT_DOSYA).is_file()
        for n in pdf(r):
            assert len(sayfalar(k / r / n)) == (7 if r.endswith("101") else 8)
    # onbellekte olmayan cift (ARIES_TAURUS): uretim hatasi -> UYARI, PDF yuklenmez
    assert pdf("9000000104") == [] and "onbellekte cift yok" in (k / "9000000104" / A.UYARI_DOSYA).read_text(encoding="utf-8")
    assert all(json.loads(s)[0] in ("lsf", "copy", "copyto") for s in log.read_text(encoding="utf-8").splitlines())


if __name__ == "__main__":
    n = 0
    for ad, f in list(globals().items()):
        if ad.startswith("test_") and callable(f):
            f()
            n += 1
    print(f"PASS test_dijital_g1g2 {n} test")
