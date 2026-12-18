#!/usr/bin/env python3
"""Any Sign Pair siparis akisi testleri (U2 18 Ara 2026): sahte receipt, sahte uretici, yerel Drive hedefi (gecici dizin), sahte rclone.
Ag kapali (alt surecte de: PYTHONPATH'e konan sitecustomize.py uretim adaptorunun alt surecinde soketi kapatir);
Etsy / Drive / musteri yok. pytest ile ya da tek basina kosar. Receipt numaralari 900000000N test bicimidir."""
import contextlib
import io
import json
import os
import shutil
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
socket.getaddrinfo = _ag_yok

# Alt surec (any_sign_uretim -> python -c) icin ag kapatma: PYTHONPATH'teki sitecustomize.py yorumlayici acilisinda yuklenir
# (PYTHON* adlari any_sign_uretim.suzulmus_ortam'dan gecer).
_AG_KAPAT = Path(tempfile.mkdtemp())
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
    assert sorted(p.name for p in k.iterdir()) == ["G1_PISCES_SCORPIO_0.pdf", "G1_PISCES_SCORPIO_1.pdf", A.NOT_DOSYA, A.TAMAM_DOSYA]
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
    assert sorted(p.name for p in k.iterdir()) == [A.UYARI_DOSYA, A.TAMAM_DOSYA]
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
    assert sorted(p.name for p in k.iterdir()) == [A.UYARI_DOSYA, A.TAMAM_DOSYA]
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


class SahteRclone:
    """subprocess.run yerine rclone taklidi: 'gdrive:...' uzagi yerel dizine eslenir. Gercek rclone davranisi: lsf olmayan klasorde
    'directory not found' + cikis 3; --dirs-only 'ad/' satirlari; -R --files-only goreli yollar; copy klasor icerigini kopyalar;
    copyto tek dosya. hata: 'copy_yarim' (ilk dosyadan sonra kesilir, cikis 1), 'copy_sessiz_eksik' (son dosya eksik, cikis 0),
    'tamam_yaz' (TAMAM isareti yazilamaz), 'lsf' (okuma hatasi)."""

    def __init__(self):
        self.dizin = Path(tempfile.mkdtemp())
        self.hata, self.cagri = set(), []

    def yol(self, u):
        assert u.startswith("gdrive:"), u
        return self.dizin / u[len("gdrive:"):]

    def __call__(self, arg, **k):
        self.cagri.append(list(arg))
        assert arg[0] == "rclone", arg

        def cp(rc=0, out="", err=""):
            return subprocess.CompletedProcess(arg, rc, out, err)
        if arg[1] == "lsf":
            y = self.yol(arg[2])
            if "lsf" in self.hata:
                return cp(1, "", "ERROR : boom")
            if not y.is_dir():
                return cp(3, "", "ERROR : error listing: directory not found")
            if "--dirs-only" in arg:
                return cp(0, "".join(p.name + "/\n" for p in sorted(y.iterdir()) if p.is_dir()))
            dosyalar = y.rglob("*") if "-R" in arg else y.iterdir()
            return cp(0, "".join(str(p.relative_to(y)).replace("\\", "/") + "\n" for p in sorted(dosyalar) if p.is_file()))
        if arg[1] == "copy":
            kaynak, hedef = Path(arg[2]), self.yol(arg[3])
            hedef.mkdir(parents=True, exist_ok=True)
            dosyalar = sorted(p for p in kaynak.rglob("*") if p.is_file())
            if "copy_sessiz_eksik" in self.hata:
                dosyalar = dosyalar[:-1]
            for i, p in enumerate(dosyalar):
                if "copy_yarim" in self.hata and i >= 1:
                    return cp(1, "", "ERROR : kesildi")
                h = hedef / p.relative_to(kaynak)
                h.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(p, h)
            return cp(0)
        if arg[1] == "copyto":
            h = self.yol(arg[3])
            if "tamam_yaz" in self.hata and h.name == A.TAMAM_DOSYA:
                return cp(1, "", "ERROR : kesildi")
            h.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(arg[2], h)
            return cp(0)
        raise AssertionError(f"beklenmeyen rclone komutu: {arg[1]}")


@contextlib.contextmanager
def sahte_rclone():
    s = SahteRclone()
    eski = A.subprocess.run
    A.subprocess.run = s
    try:
        yield s
    finally:
        A.subprocess.run = eski


def test_rclone_hedef_sahte():
    """rclone uzagi: var_mi / yukle / TAMAM isareti; eksik geri okuma DUR."""
    with sahte_rclone() as s:
        h = A.Hedef("gdrive:ASTROLOVE/SIPARIS_DIJITAL")
        assert not h.yerel and h.var_mi("9000000018") is False                 # hedef kok yok: directory not found -> yok
        k = Path(tempfile.mkdtemp()) / "9000000018"
        k.mkdir()
        (k / "a.pdf").write_bytes(b"%PDF")
        (k / "NOT_SERDAR.txt").write_text("x")
        h.yukle(k, "9000000018")
        assert ["rclone", "copy", str(k), "gdrive:ASTROLOVE/SIPARIS_DIJITAL/9000000018"] in s.cagri
        assert h.durum("9000000018") == "tamam" and h.var_mi("9000000018") is True
        assert (s.yol("gdrive:ASTROLOVE/SIPARIS_DIJITAL/9000000018") / A.TAMAM_DOSYA).is_file()
        s.hata = {"copy_sessiz_eksik"}
        try:
            h.yukle(k, "9000000019")
            assert False, "eksik geri okuma kabul edildi"
        except A.HedefHatasi:
            pass
        assert h.durum("9000000019") == "yarim"                                # TAMAM yazilmadi
        s.hata = {"lsf"}
        try:
            h.var_mi("9000000018")
            assert False, "okunamayan hedef 'yok' sayildi"
        except A.HedefHatasi:
            pass
    assert A.Hedef("G:/My Drive/ASTROLOVE/SIPARIS_DIJITAL").yerel


def _yarim_senaryo(hata):
    """sahte rclone ile yarim yukleme: 1. kosu HATA (+ _HATA/<r>_UYARI_SERDAR.txt), 2. kosu da HATA (atla / hazir DEGIL), uretim tekrarlanmaz."""
    with sahte_rclone() as s:
        h = A.Hedef("gdrive:ASTROLOVE/SIPARIS_DIJITAL")
        u = SahteUretici()
        r = rc(9000000031, [("1111111111", 1, [("Your sign", "Scorpio"), ("Partner's sign", "Pisces")])])
        s.hata = {hata}
        log = io.StringIO()
        with contextlib.redirect_stdout(log):
            say = A.isle([r], ILAN, h, SIMDI, uretici=u)
        assert say["hata"] == 1 and say["hazir"] == 0, say
        assert "HATA receipt *******031: HedefHatasi" in log.getvalue() and "9000000031" not in log.getvalue(), log.getvalue()
        kok = s.yol("gdrive:ASTROLOVE/SIPARIS_DIJITAL")
        assert not (kok / "9000000031" / A.TAMAM_DOSYA).exists()
        uy = (kok / A.HATA_KLASOR / f"9000000031_{A.UYARI_DOSYA}").read_text(encoding="utf-8")
        assert "HedefHatasi" in uy and "Scorpio" not in uy and "Pisces" not in uy
        s.hata = set()                                                         # Drive duzeldi: yine de yarim klasor ATLANMAZ, uretilmez
        with contextlib.redirect_stdout(io.StringIO()):
            say = A.isle([r], ILAN, h, SIMDI, uretici=u)
        assert say["hata"] == 1 and say["atla"] == 0 and say["hazir"] == 0, say
        assert len(u.cagri) == 1
        uy = (kok / A.HATA_KLASOR / f"9000000031_{A.UYARI_DOSYA}").read_text(encoding="utf-8")
        assert "yarim yukleme" in uy
        shutil.rmtree(kok / "9000000031")                                      # Serdar klasoru silince yeniden uretilir
        with contextlib.redirect_stdout(io.StringIO()):
            assert A.isle([r], ILAN, h, SIMDI, uretici=u)["hazir"] == 1
        assert (kok / "9000000031" / A.TAMAM_DOSYA).is_file()


def test_yarim_yukleme_copy_kesildi():
    _yarim_senaryo("copy_yarim")


def test_yarim_yukleme_tamam_yazilamadi():
    _yarim_senaryo("tamam_yaz")


def test_yarim_yukleme_geri_okuma_eksik():
    _yarim_senaryo("copy_sessiz_eksik")


def test_yerel_isaretsiz_klasor_atlanmaz():
    d, h = kur()
    (d / "SIPARIS_DIJITAL" / "9000000032").mkdir(parents=True)
    (d / "SIPARIS_DIJITAL" / "9000000032" / "G1_yarim.pdf").write_bytes(b"%PDF")
    u = SahteUretici()
    r = rc(9000000032, [("1111111111", 1, [("Personalization", "Aries & Leo")])])
    with contextlib.redirect_stdout(io.StringIO()):
        say = A.isle([r], ILAN, h, SIMDI, uretici=u)
    assert say["hata"] == 1 and say["atla"] == 0 and u.cagri == []
    assert (d / "SIPARIS_DIJITAL" / A.HATA_KLASOR / f"9000000032_{A.UYARI_DOSYA}").is_file()


def test_hata_logu_deger_yok():
    """receipt duzeyi hata: log yalniz tur + maskeli no; Drive UYARI dosyasina HedefHatasi disinda mesaj yazilmaz."""
    d, h = kur()
    r = rc(9000000033, [("1111111111", 1, [("Personalization", "Aries & Leo")])])

    def patla(*a, **k):
        raise KeyError("GIZLI_DEGER_xyz")
    log = io.StringIO()
    eski = A.BN.normalize
    A.BN.normalize = patla
    try:
        with contextlib.redirect_stdout(log):
            assert A.isle([r], ILAN, h, SIMDI, uretici=SahteUretici())["hata"] == 1
    finally:
        A.BN.normalize = eski
    assert "HATA receipt *******033: KeyError" in log.getvalue() and "GIZLI" not in log.getvalue()
    uy = (d / "SIPARIS_DIJITAL" / A.HATA_KLASOR / f"9000000033_{A.UYARI_DOSYA}").read_text(encoding="utf-8")
    assert "KeyError" in uy and "GIZLI" not in uy
    assert A.maskele("9000000033") == "*******033" and A.maskele("x") == "(gecersiz)"


def test_supheli_ciftler_uretilmez():
    """inceleme #191 vakalari akista da UYARI: uretim yok, PDF yok."""
    vakalar = [[("Personalization", "For Leon: Pisces")],
               [("Your sign", "Scorpio"), ("Partner's sign", "his name is Leon")],
               [("Personalization", "Scorpio, yay!")],
               [("Personalization", "Başak (name): Pisces")],
               [("Your sign", "Aqueries"), ("Partner's sign", "Leo")],
               [("Your sign", "Cancorn"), ("Partner's sign", "Leo")],
               [("Your sign", "Aslanim"), ("Partner's sign", "Akrep")],
               [("Your sign", "Yengecim"), ("Partner's sign", "Akrep")],
               [("Personalization", "Our wedding 10/10, I'm Leo")],
               [("Personalization", "Anniversary June 5th - Leo")],
               [("Personalization", "Leo, may 5")],
               [("Personalization", "Scorpio sun Pisces moon")],
               [("Your sign", "Scorpio"), ("Partner's sign", "Pisces rising")]]
    d, h = kur()
    u = SahteUretici()
    for i, v in enumerate(vakalar):
        no = 9000000100 + i
        assert A.receipt_isle(rc(no, [("1111111111", 1, v)]), ILAN, h, SIMDI, uretici=u) == "uyari", v
        assert not list((d / "SIPARIS_DIJITAL" / str(no)).rglob("*.pdf")), v
    assert u.cagri == []


def test_secenek_filtresi_sozcuk_siniri_ve_html():
    """'Boyfriend's sign' secenek DEGIL (boy sozcuk sinirli); formatted_value HTML kodlari cozulur."""
    d, h = kur()
    u = SahteUretici()
    r = rc(9000000034, [("1111111111", 1, [("Paper size", "A4"), ("Boyfriend&#39;s sign", "Leo"), ("Partner&#39;s sign", "Virgo")])])
    assert A.receipt_isle(r, ILAN, h, SIMDI, uretici=u) == "hazir" and u.cagri == [("G1", "LEO_VIRGO")]
    r = rc(9000000035, [("1111111111", 1, [("Personalization", "Scorpio &amp; Pisces")])])
    assert A.receipt_isle(r, ILAN, h, SIMDI, uretici=u) == "hazir" and u.cagri[-1] == ("G1", "PISCES_SCORPIO")
    n = (d / "SIPARIS_DIJITAL" / "9000000035" / A.NOT_DOSYA).read_text(encoding="utf-8")
    assert '"Scorpio & Pisces"' in n and "&amp;" not in n
    assert A.kisisel_degerler({"varyasyon": [{"ad": "Colors", "deger": "Red"}, {"ad": "Sizes", "deger": "A4"},
                                             {"ad": "Boyutlar", "deger": "x"}, {"ad": "Ölçü", "deger": "y"}]}) == ["x"]


def test_ara_dosyalar_yuklenmez():
    """uretici donmeyen ara dosya birakirsa yuklenen klasorde yalniz donen PDF'ler + NOT + TAMAM kalir."""
    class Kirli(SahteUretici):
        def __call__(self, urun, cift, out):
            y = super().__call__(urun, cift, out)
            (Path(out) / "ara.png").write_bytes(b"x")
            (Path(out) / "tmp").mkdir()
            (Path(out) / "tmp" / "log.txt").write_text("x")
            return y
    d, h = kur()
    r = rc(9000000036, [("1111111111", 1, [("Personalization", "Aries & Leo")])])
    assert A.receipt_isle(r, ILAN, h, SIMDI, uretici=Kirli()) == "hazir"
    k = d / "SIPARIS_DIJITAL" / "9000000036"
    assert sorted(str(p.relative_to(k)) for p in k.rglob("*")) == ["G1_ARIES_LEO_0.pdf", "G1_ARIES_LEO_1.pdf", A.NOT_DOSYA, A.TAMAM_DOSYA]


def test_uretim_klasor_disi_dosya_uyari():
    class Disari(SahteUretici):
        def __call__(self, urun, cift, out):
            p = Path(tempfile.mkdtemp()) / "baska.pdf"
            p.write_bytes(b"%PDF")
            return [p]
    d, h = kur()
    r = rc(9000000037, [("1111111111", 1, [("Personalization", "Aries & Leo")])])
    assert A.receipt_isle(r, ILAN, h, SIMDI, uretici=Disari()) == "uyari"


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


def test_adaptor_ortam_suzulur_ve_ara_dosya_silinir():
    """alt surece TOKEN_FILE / ETSY_* / GH_TOKEN / RCLONE_* gecmez; ANY_SIGN_* ve PATH gecer; donmeyen ara dosya cikti klasorunden silinir."""
    d = _modul_dizini("""
        import json, os
        def uret(cift, out):
            open(os.path.join(out, "ara.png"), "wb").write(b"x")
            p = os.path.join(out, "G_" + cift + ".pdf")
            open(p, "wb").write(b"%PDF" + json.dumps(sorted(k.upper() for k in os.environ)).encode())
            return [p]
    """)
    sirlar = {"TOKEN_FILE": "t", "ETSY_API_KEY": "k", "ETSY_SHARED_SECRET": "s", "GH_TOKEN": "g", "RCLONE_CONFIG_GDRIVE_TOKEN": "r",
              "ANY_SIGN_DENEME": "1"}
    eski = {k: os.environ.get(k) for k in sirlar}
    os.environ.update(sirlar)
    try:
        out = Path(tempfile.mkdtemp()) / "o"
        y = AU.uret("G1", "LEO_LEO", out, dizin=d)
    finally:
        for k, v in eski.items():
            if v is None:
                os.environ.pop(k, None)
            else:
                os.environ[k] = v
    gorulen = set(json.loads(y[0].read_bytes()[4:]))
    assert not gorulen & {"TOKEN_FILE", "ETSY_API_KEY", "ETSY_SHARED_SECRET", "GH_TOKEN", "RCLONE_CONFIG_GDRIVE_TOKEN"}, gorulen
    assert {"ANY_SIGN_DENEME", "PATH", "PYTHONPATH", "PYTHONIOENCODING"} <= gorulen, gorulen
    assert sorted(p.name for p in out.iterdir()) == ["G_LEO_LEO.pdf"]


def test_adaptor_alt_surecte_ag_kapali():
    d = _modul_dizini("""
        import socket
        def uret(cift, out):
            socket.create_connection(("example.invalid", 80), timeout=1)
            return []
    """)
    try:
        AU.uret("G1", "LEO_LEO", Path(tempfile.mkdtemp()), dizin=d)
        assert False, "alt surec aga cikabildi"
    except AU.UretimHatasi as e:
        assert "TEST AGI KAPALI" in str(e), str(e)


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
