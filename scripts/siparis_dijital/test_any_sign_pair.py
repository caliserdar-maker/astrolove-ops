#!/usr/bin/env python3
"""Any Sign Pair siparis akisi testleri (U2 18 Ara 2026): sahte receipt, sahte uretici, yerel Drive hedefi (gecici dizin), sahte rclone.
Ag kapali; Etsy / Drive / musteri yok. pytest ile ya da tek basina kosar. Receipt numaralari 900000000N test bicimidir."""
import json
import socket
import subprocess
import sys
import tempfile
import textwrap
from pathlib import Path

BURADA = Path(__file__).resolve().parent
sys.path.insert(0, str(BURADA))


def _ag_yok(*a, **k):
    raise RuntimeError("TEST AGI KAPALI")


socket.socket.connect = _ag_yok
socket.socket.connect_ex = _ag_yok
socket.create_connection = _ag_yok

import any_sign_pair as A    # noqa: E402
import any_sign_uretim as AU  # noqa: E402

ILAN = {"1111111111": "G1", "2222222222": "G2"}
SIMDI = 1797552000.0


def rc(no, kalemler):
    """ham Etsy receipt bicimi (siparis_kisisel.ozet'in okudugu alanlar + ozet'in YAZMADIGI kimlik alanlari)."""
    return {"receipt_id": no, "name": "TEST ALICI", "buyer_email": "x@example.invalid", "first_line": "adres",
            "transactions": [{"listing_id": int(l), "sku": "", "quantity": q,
                              "variations": [{"formatted_name": a, "formatted_value": d} for a, d in v]} for l, q, v in kalemler]}


class SahteUretici:
    def __init__(self, boyut=1000, sayi=2, hata=None):
        self.cagri, self.boyut, self.sayi, self.hata = [], boyut, sayi, hata

    def __call__(self, urun, cift, out):
        self.cagri.append((urun, cift))
        if self.hata:
            raise AU.UretimHatasi(self.hata)
        out = Path(out)
        out.mkdir(parents=True, exist_ok=True)
        y = []
        for i in range(self.sayi):
            p = out / f"{urun}_{cift}_{i}.pdf"
            p.write_bytes(b"%PDF" + b"0" * self.boyut)
            y.append(p)
        return y


def kur():
    d = Path(tempfile.mkdtemp())
    return d, A.Hedef(d / "SIPARIS_DIJITAL")


def test_iki_alan_hazir_ve_not():
    d, h = kur()
    u = SahteUretici()
    r = rc(9000000001, [("1111111111", 1, [("Your sign", "Scorpio"), ("Partner's sign", "Pisces")])])
    assert A.receipt_isle(r, ILAN, h, SIMDI, uretici=u) == "hazir"
    assert u.cagri == [("G1", "PISCES_SCORPIO")]
    k = d / "SIPARIS_DIJITAL" / "9000000001"
    assert sorted(p.name for p in k.iterdir()) == ["G1_PISCES_SCORPIO_0.pdf", "G1_PISCES_SCORPIO_1.pdf", A.NOT_DOSYA]
    n = (k / A.NOT_DOSYA).read_text(encoding="utf-8")
    assert "#9000000001" in n and "Pisces & Scorpio" in n and "Complete order" in n and "Upload" in n
    assert "TEST ALICI" not in n and "example.invalid" not in n                 # musteri kimligi nota girmez


def test_tek_alan_turkce_g2():
    d, h = kur()
    u = SahteUretici()
    r = rc(9000000002, [("2222222222", 1, [("Personalization", "Akrep & Balık")])])
    assert A.receipt_isle(r, ILAN, h, SIMDI, uretici=u) == "hazir"
    assert u.cagri == [("G2", "PISCES_SCORPIO")]


def test_ilan_disi_dokunulmaz():
    d, h = kur()
    u = SahteUretici()
    r = rc(9000000003, [("3333333333", 1, [("Personalization", "Scorpio & Pisces")])])
    assert A.receipt_isle(r, ILAN, h, SIMDI, uretici=u) == "ilan_disi"
    assert u.cagri == [] and not (d / "SIPARIS_DIJITAL").exists()


def test_belirsiz_uyari_uretim_yok():
    d, h = kur()
    u = SahteUretici()
    r = rc(9000000004, [("1111111111", 1, [("Your sign", "Scorpio"), ("Partner's sign", "not sure")])])
    assert A.receipt_isle(r, ILAN, h, SIMDI, uretici=u) == "uyari"
    assert u.cagri == []
    k = d / "SIPARIS_DIJITAL" / "9000000004"
    assert [p.name for p in k.iterdir()] == [A.UYARI_DOSYA]
    t = (k / A.UYARI_DOSYA).read_text(encoding="utf-8")
    assert "URETIM YAPILMADI" in t and "tek burc" in t


def test_bos_kisisellestirme_uyari():
    d, h = kur()
    r = rc(9000000005, [("1111111111", 1, [("Personalization", "Not requested on this item.")])])
    assert A.receipt_isle(r, ILAN, h, SIMDI, uretici=SahteUretici()) == "uyari"


def test_secenek_alanlari_burc_sayilmaz():
    """'Paper size: US Letter' gibi secenek varyasyonu burc metnine karismaz."""
    d, h = kur()
    u = SahteUretici()
    r = rc(9000000006, [("1111111111", 1, [("Paper size", "US Letter"), ("Your sign", "Leo"), ("Partner's sign", "Virgo")])])
    assert A.receipt_isle(r, ILAN, h, SIMDI, uretici=u) == "hazir" and u.cagri == [("G1", "LEO_VIRGO")]


def test_idempotent_ikinci_kosu_atlar():
    d, h = kur()
    u = SahteUretici()
    r = rc(9000000007, [("1111111111", 1, [("Personalization", "Aries & Leo")])])
    assert A.receipt_isle(r, ILAN, h, SIMDI, uretici=u) == "hazir"
    assert A.receipt_isle(r, ILAN, h, SIMDI, uretici=u) == "atla"
    assert len(u.cagri) == 1
    # UYARI klasoru de atlanir (Serdar / Merkez cozene kadar)
    r2 = rc(9000000008, [("1111111111", 1, [("Personalization", "Aries")])])
    assert A.receipt_isle(r2, ILAN, h, SIMDI, uretici=u) == "uyari"
    assert A.receipt_isle(r2, ILAN, h, SIMDI, uretici=u) == "atla"


def test_uretim_hatasi_uyari_ve_yarim_dosya_yok():
    d, h = kur()
    r = rc(9000000009, [("1111111111", 1, [("Personalization", "Aries & Leo")])])
    assert A.receipt_isle(r, ILAN, h, SIMDI, uretici=SahteUretici(hata="sembol yok")) == "uyari"
    k = d / "SIPARIS_DIJITAL" / "9000000009"
    assert [p.name for p in k.iterdir()] == [A.UYARI_DOSYA]
    assert "sembol yok" in (k / A.UYARI_DOSYA).read_text(encoding="utf-8")


def test_etsy_20mb_siniri():
    d, h = kur()
    r = rc(9000000010, [("1111111111", 1, [("Personalization", "Aries & Leo")])])
    assert A.receipt_isle(r, ILAN, h, SIMDI, uretici=SahteUretici(boyut=A.ETSY_DOSYA_MB + 1)) == "uyari"
    assert not list((d / "SIPARIS_DIJITAL" / "9000000010").glob("*.pdf"))


def test_etsy_5_dosya_siniri_siparis_toplami():
    d, h = kur()
    r = rc(9000000011, [("1111111111", 1, [("Personalization", "Aries & Leo")]),
                        ("2222222222", 1, [("Personalization", "Aries & Leo")]),
                        ("1111111111", 1, [("Personalization", "Pisces & Scorpio")])])
    assert A.receipt_isle(r, ILAN, h, SIMDI, uretici=SahteUretici(sayi=2)) == "uyari"   # 6 dosya > 5


def test_iki_kalem_alt_klasor():
    d, h = kur()
    u = SahteUretici()
    r = rc(9000000012, [("1111111111", 1, [("Personalization", "Aries & Leo")]),
                        ("2222222222", 2, [("Personalization", "♏ ♓")])])
    assert A.receipt_isle(r, ILAN, h, SIMDI, uretici=u) == "hazir"
    k = d / "SIPARIS_DIJITAL" / "9000000012"
    assert (k / "kalem1_G1_ARIES_LEO").is_dir() and (k / "kalem2_G2_PISCES_SCORPIO").is_dir()
    assert "Adet 1'den fazla" in (k / A.NOT_DOSYA).read_text(encoding="utf-8")


def test_bir_kalem_belirsizse_hic_uretim_yuklenmez():
    d, h = kur()
    r = rc(9000000013, [("1111111111", 1, [("Personalization", "Aries & Leo")]),
                        ("2222222222", 1, [("Personalization", "Leo")])])
    assert A.receipt_isle(r, ILAN, h, SIMDI, uretici=SahteUretici()) == "uyari"
    assert not list((d / "SIPARIS_DIJITAL" / "9000000013").rglob("*.pdf"))


def test_isle_sayim_ve_kuru():
    d, h = kur()
    rcs = [rc(9000000014, [("1111111111", 1, [("Personalization", "Aries & Leo")])]),
           rc(9000000015, [("3333333333", 1, [])]),
           rc(9000000016, [("2222222222", 1, [("Personalization", "?")])]),
           {"receipt_id": "bozuk", "transactions": [{"listing_id": 1111111111}]}]
    say = A.isle(rcs, ILAN, h, SIMDI, uretici=SahteUretici(), kuru=True)
    assert (say["kuru_hazir"], say["kuru_uyari"], say["ilan_disi"], say["hata"]) == (1, 1, 1, 1)
    assert not (d / "SIPARIS_DIJITAL").exists()                                    # kuru: Drive yazimi yok
    say = A.isle(rcs, ILAN, h, SIMDI, uretici=SahteUretici())
    assert (say["hazir"], say["uyari"], say["ilan_disi"], say["hata"]) == (1, 1, 1, 1)


def test_config_bos_ve_bozuk():
    d = Path(tempfile.mkdtemp())
    c = d / "c.json"
    c.write_text(json.dumps({"ilanlar": {}}), encoding="utf-8")
    assert A.ilanlari_oku(c) == {}
    assert A.main(["--receipt-json", str(c), "--config", str(c), "--hedef", str(d / "h")]) == 0
    c.write_text(json.dumps({"ilanlar": {"123": "G3"}}), encoding="utf-8")
    try:
        A.ilanlari_oku(c)
        assert False, "bozuk config kabul edildi"
    except ValueError:
        pass
    assert A.main(["--receipt-json", str(c), "--config", str(c), "--hedef", str(d / "h")]) == 2
    assert A.ilanlari_oku(A.CONFIG) == {}                                        # depodaki config pilot oncesi bos


def test_main_receipt_json_ozet_bicimi():
    """siparis-kisisel-oku / tara ciktisi (KISISEL.json, ozet bicimi) dogrudan girdi olur."""
    d = Path(tempfile.mkdtemp())
    c = d / "c.json"
    c.write_text(json.dumps({"ilanlar": ILAN}), encoding="utf-8")
    kj = d / "KISISEL.json"
    kj.write_text(json.dumps({"receipt_id": 9000000017, "kalemler": [
        {"listing_id": 1111111111, "sku": None, "adet": 1, "varyasyon": [{"ad": "Personalization", "deger": "Leo / Leo"}]}]}),
        encoding="utf-8")
    eski = AU.uret
    u = SahteUretici()
    try:
        AU.uret = u
        assert A.main(["--receipt-json", str(kj), "--config", str(c), "--hedef", str(d / "h")]) == 0
    finally:
        AU.uret = eski
    assert u.cagri == [("G1", "LEO_LEO")] and (d / "h" / "9000000017" / A.NOT_DOSYA).is_file()


def test_rclone_hedef_sahte():
    """rclone uzagi: var_mi / yukle komutlari ve geri okuma farki DUR (sahte subprocess.run)."""
    cagri = []
    durum = {"lsf_dirs": "", "lsf_files": "a.pdf\nNOT_SERDAR.txt\n"}

    def sahte(arg, **k):
        cagri.append(arg)
        out = durum["lsf_dirs"] if "--dirs-only" in arg else durum["lsf_files"] if "-R" in arg else ""
        return subprocess.CompletedProcess(arg, 0, out, "")

    eski = A.subprocess.run
    A.subprocess.run = sahte
    try:
        h = A.Hedef("gdrive:ASTROLOVE/SIPARIS_DIJITAL")
        assert not h.yerel and h.var_mi("9000000018") is False
        durum["lsf_dirs"] = "9000000018/\n"
        assert h.var_mi("9000000018") is True
        k = Path(tempfile.mkdtemp()) / "9000000018"
        k.mkdir()
        (k / "a.pdf").write_bytes(b"%PDF")
        (k / "NOT_SERDAR.txt").write_text("x")
        h.yukle(k, "9000000018")
        assert ["rclone", "copy", str(k), "gdrive:ASTROLOVE/SIPARIS_DIJITAL/9000000018"] in cagri
        durum["lsf_files"] = "a.pdf\n"
        try:
            h.yukle(k, "9000000018")
            assert False, "eksik geri okuma kabul edildi"
        except RuntimeError:
            pass
    finally:
        A.subprocess.run = eski
    assert A.Hedef("G:/My Drive/ASTROLOVE/SIPARIS_DIJITAL").yerel


def _modul_dizini(govde):
    d = Path(tempfile.mkdtemp())
    for m in ("uret_g1", "uret_g2"):
        (d / f"{m}.py").write_text(textwrap.dedent(govde), encoding="utf-8")
    return d


def test_adaptor_uret_arayuzu():
    d = _modul_dizini("""
        import os
        def uret(cift, out):
            p = os.path.join(out, "OpenWhen_" + cift + "_A4.pdf")
            open(p, "wb").write(b"%PDF-1.4")
            return [p]
    """)
    out = Path(tempfile.mkdtemp()) / "o"
    y = AU.uret("G1", "PISCES_SCORPIO", out, dizin=d)
    assert [p.name for p in y] == ["OpenWhen_PISCES_SCORPIO_A4.pdf"] and y[0].is_file()


def test_adaptor_calistir_arayuzu_kopyalar():
    """U2 pilot kodunun calistir(cift, sadece_pdf=True) -> (letter, a4) arayuzu: PDF'ler cikti dizinine kopyalanir."""
    d = _modul_dizini("""
        import os
        def calistir(cift, sadece_pdf=False):
            assert sadece_pdf
            os.makedirs("out", exist_ok=True)
            y = []
            for b in ("US_Letter", "A4"):
                p = os.path.abspath(os.path.join("out", cift + "_" + b + ".pdf"))
                open(p, "wb").write(b"%PDF-1.4")
                y.append(p)
            return y[0], y[1]
    """)
    out = Path(tempfile.mkdtemp()) / "o"
    y = AU.uret("G2", "LEO_LEO", out, dizin=d)
    assert sorted(p.name for p in y) == ["LEO_LEO_A4.pdf", "LEO_LEO_US_Letter.pdf"] and all(p.parent == out for p in y)


def test_adaptor_hatalar():
    out = Path(tempfile.mkdtemp())
    for govde, parca in [("def uret(c, o):\n    raise SystemExit(3)\n", "cikis 3"),
                         ("def uret(c, o):\n    return []\n", "dosya vermedi"),
                         ("def uret(c, o):\n    return ['yok.pdf']\n", "gecersiz cikti"),
                         ("x = 1\n", "uret / calistir yok")]:
        try:
            AU.uret("G1", "LEO_LEO", out, dizin=_modul_dizini(govde))
            assert False, govde
        except AU.UretimHatasi as e:
            assert parca in str(e), (parca, str(e))
    try:
        AU.uret("G1", "LEO_LEO", out, dizin=Path(tempfile.mkdtemp()))
        assert False
    except AU.UretimHatasi as e:
        assert "uretim kodu yok" in str(e)
    try:
        AU.uret("G9", "LEO_LEO", out)
        assert False
    except AU.UretimHatasi:
        pass


if __name__ == "__main__":
    n = 0
    for ad, f in list(globals().items()):
        if ad.startswith("test_") and callable(f):
            f()
            n += 1
    print(f"PASS test_any_sign_pair {n} test")
