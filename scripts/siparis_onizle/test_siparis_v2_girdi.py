#!/usr/bin/env python3
"""siparis_v2_girdi testi (19 Kas). Ag kapali, sahte isimler. Bilinen PASS + bilinen FAIL (cift, olcu, renk, Format, bos isim, uzun / cok
satirli mesaj, iki kalem; 4 Ara: desteklenmeyen renk; PURE_WHITE bilinen PASS; 4 Ara gece D2: ayni burclu cift Left / Right name). Cikti denetimi: maske satirlari disinda hicbir satirda isim / mesaj parcasi yok; maske satirlari ilk sirada."""
import base64, json, socket, subprocess, sys, tempfile
from pathlib import Path


def _ag_yok(*a, **k):
    raise AssertionError("gercek ag acilmaya calisildi")


socket.socket.connect = _ag_yok
socket.create_connection = _ag_yok
BETIK = Path(__file__).resolve().parent / "siparis_v2_girdi.py"
HATA = []


def kontrol(ad, kosul, ek=""):
    print(("PASS " if kosul else "FAIL ") + ad + (f" [{ek}]" if ek and not kosul else ""))
    if not kosul:
        HATA.append(ad)


def kos(td, cift="CANCER_LEO", olcu="11x14", renk="MIDNIGHT_BLUE", fmt="Print", i1="Milo", i2="Harper", mesaj="Always-and-Forever Yours",
        size="11×14″ (28×36cm)", color="Midnight Blue", f_etsy="Print", iki=False, lid=4570143387):   # pod78_ids.csv: CANCER_LEO (5 Ara R-O4-1)
    var = [dict(ad="Name under Cancer", deger=i1), dict(ad="Name under Leo", deger=i2), dict(ad="Your message", deger=mesaj),
           dict(ad="Color", deger=color), dict(ad="Size", deger=size), dict(ad="Format", deger=f_etsy)]
    kal = [{"varyasyon": var, **({"listing_id": lid} if lid is not None else {})}] * (2 if iki else 1)
    (td / "K.json").write_text(json.dumps({"receipt_id": 900000001, "kalemler": kal}), encoding="utf-8"); ist = td / "istek.json"
    if ist.exists():
        ist.unlink()
    kod = ("import socket, runpy, sys\ndef _ag(*a, **k):\n    raise AssertionError('gercek ag acilmaya calisildi')\n"
           "socket.socket.connect = _ag; socket.create_connection = _ag\n"                     # inceleme F ORTA 8: alt surecte de ag kapali
           f"sys.argv = {[str(BETIK), str(td / 'K.json'), cift, olcu, renk, fmt, str(ist)]!r}; sys.path.insert(0, {str(BETIK.parent)!r})\n"
           f"runpy.run_path({str(BETIK)!r}, run_name='__main__')\n")
    r = subprocess.run([sys.executable, "-I", "-c", kod], capture_output=True, text=True, timeout=60)
    return r.returncode, r.stdout, r.stderr, (json.loads(ist.read_text()) if ist.exists() else None)


def sizinti(out, parcalar):
    sat = out.splitlines(); m = [i for i, s in enumerate(sat) if s.startswith("::add-mask::")]
    diger = [s for s in sat if not s.startswith("::add-mask::")]
    return (m == list(range(len(m)))) and not any(p in s for s in diger for p in parcalar)


with tempfile.TemporaryDirectory() as t:
    td = Path(t)
    rc, so, se, ist = kos(td)
    kontrol("bilinen PASS: cikis 0, istek dogru (isim1 = Cancer altindaki, isim2 = Leo)", rc == 0 and ist and ist["isim1"] == "Milo" and ist["isim2"] == "Harper"
            and ist["cift"] == "CANCER_LEO" and base64.b64decode(ist["mesaj_b64"]).decode() == "Always-and-Forever Yours" and ist["olcu"] == "11x14", f"{rc} {se[-300:]}")
    kontrol("maske once, deger sizmiyor", sizinti(so, ["Milo", "Harper", "Always", "Forever", "Yours", "MILO", "milo"]), so[-300:])
    kontrol("maskeler kelime ve buyuk harf bicimini kapsiyor", all(f"::add-mask::{x}" in so for x in ("Milo", "MILO", "HARPER", "Forever", "FOREVER", "Always-and-Forever Yours")))
    kontrol("receipt_id maskeli ve acik basilmaz", "::add-mask::900000001" in so
            and not any("900000001" in s for s in so.splitlines() if not s.startswith("::add-mask::")), so[-200:])
    rc, so, se, ist = kos(td, cift="LEO_CANCER")
    kontrol("bilinen FAIL: cift alfabetik degil", rc == 1 and ist is None)
    for ad, kw in (("cift farki (VIRGO)", dict(cift="CANCER_VIRGO")), ("olcu farki", dict(size="16x20 in")), ("renk farki", dict(color="Deep Black")),
                   ("Format Digital File", dict(f_etsy="Digital File")), ("bos isim", dict(i2=" ")), ("mesaj 36 karakter", dict(mesaj="x" * 36)),
                   ("cok satirli mesaj", dict(mesaj="Milo\nHarper")), ("iki kalem", dict(iki=True)),
                   ("renk DEEP_BLACK (siparis_v2'de yol yok)", dict(renk="DEEP_BLACK", color="Deep Black")),
                   ("renk PURE_WHITE ama Etsy Midnight Blue", dict(renk="PURE_WHITE")), ("renk bos", dict(renk="", color="")),
                   ("renk MIDNIGHT_BLUE ama Etsy Pure White", dict(color="Pure White"))):
        rc, so, se, ist = kos(td, **kw)
        kontrol(f"bilinen FAIL: {ad} -> cikis 1, istek yok, sizinti yok", rc == 1 and ist is None and sizinti(so, ["Milo", "Harper", "Forever"]), f"{rc} {so[-200:]}")
    rc, so, se, ist = kos(td, renk="PURE_WHITE", color="Pure White", olcu="16x24", size="16x24 in")
    kontrol("bilinen PASS (4 Ara): PURE_WHITE + Etsy Pure White + 16x24 -> istek renk PURE_WHITE, olcu 16x24", rc == 0 and ist is not None
            and ist["renk"] == "PURE_WHITE" and ist["olcu"] == "16x24" and sizinti(so, ["Milo", "Harper", "Forever"]), f"{rc} {so[-300:]}")
    rc, so, se, ist = kos(td, mesaj="Milo & Harper 50% yours")
    kontrol("yuzde isareti kacisli maske (%25)", rc == 0 and "::add-mask::Milo & Harper 50%25 yours" in so)
    # 2 Ara: "Digital, No Names" (isim alanlari bos / yok, mesaj bos; uretim = burc adlari + standart mesaj)
    def kos_nn(td, var, cift="AQUARIUS_PISCES", olcu="8x10", fmt="Digital, No Names", lid=4570113675, adet="yok", kalem=1, zorunlu=False):   # pod78_ids.csv: AQUARIUS_PISCES
        kal = {"varyasyon": var, **({"listing_id": lid} if lid is not None else {}), **({} if adet == "yok" else {"adet": adet})}
        (td / "K.json").write_text(json.dumps({"receipt_id": 900000001, "kalemler": [kal] * kalem}), encoding="utf-8"); ist = td / "istek.json"
        if ist.exists():
            ist.unlink()
        kod = ("import socket, runpy, sys\ndef _ag(*a, **k):\n    raise AssertionError('gercek ag acilmaya calisildi')\n"
               "socket.socket.connect = _ag; socket.create_connection = _ag\n"
               f"sys.argv = {[str(BETIK), str(td / 'K.json'), cift, olcu, 'MIDNIGHT_BLUE', fmt, str(ist)] + (['--adet-zorunlu'] if zorunlu else [])!r}; sys.path.insert(0, {str(BETIK.parent)!r})\n"
               f"runpy.run_path({str(BETIK)!r}, run_name='__main__')\n")
        r = subprocess.run([sys.executable, "-I", "-c", kod], capture_output=True, text=True, timeout=60)
        return r.returncode, r.stdout, (json.loads(ist.read_text()) if ist.exists() else None)
    TEMEL = [dict(ad="Color", deger="Midnight Blue"), dict(ad="Size", deger="8×10″ (20×25cm)"), dict(ad="Format", deger="Digital, No Names")]
    BOS = [dict(ad="Name under Aquarius", deger=""), dict(ad="Name under Pisces", deger=" "), dict(ad="Your message", deger="")]
    for ad, var in (("alan yok", TEMEL), ("alanlar bos", BOS + TEMEL)):
        rc, so, ist = kos_nn(td, var)
        kontrol(f"bilinen PASS No Names ({ad}): isim = AQUARIUS / PISCES, mesaj Two Signs, One Story, 8x10", rc == 0 and ist
                and ist["isim1"] == "AQUARIUS" and ist["isim2"] == "PISCES" and ist["cift"] == "AQUARIUS_PISCES" and ist["olcu"] == "8x10"
                and base64.b64decode(ist["mesaj_b64"]).decode() == "Two Signs, One Story" and ist.get("no_names") is True, f"{rc} {so[-300:]}")
    for ad, var, kw in (("dolu isim", [dict(ad="Name under Aquarius", deger="Milo")] + TEMEL, {}),
                        ("dolu mesaj", [dict(ad="Your message", deger="Forever Yours")] + TEMEL, {}),
                        ("bilinmeyen alan", [dict(ad="Personalization", deger="Milo & Harper")] + TEMEL, {}),
                        ("baska cift alani", [dict(ad="Name under Leo", deger="")] + TEMEL, {}),
                        ("Etsy Format Digital File", [dict(ad="Format", deger="Digital File") if x["ad"] == "Format" else x for x in TEMEL], {}),
                        ("olcu farki", [dict(ad="Size", deger="11x14 in") if x["ad"] == "Size" else x for x in TEMEL], {}),
                        ("renk farki", [dict(ad="Color", deger="Deep Black") if x["ad"] == "Color" else x for x in TEMEL], {}),
                        ("cift ters", TEMEL, dict(cift="PISCES_AQUARIUS")),
                        ("dispatch Digital File iken No Names okumasi", TEMEL, dict(fmt="Digital File")),
                        ("ilan baska cift (AQUARIUS_AQUARIUS ilani)", TEMEL, dict(lid=4570110121)),
                        ("ilan no yok", TEMEL, dict(lid=None)),
                        ("dispatch cifti ilanla tutmuyor (ARIES_PISCES)", TEMEL, dict(cift="ARIES_PISCES")),
                        ("null isim degeri dolu sayilmaz ama mesaj dolu", [dict(ad="Name under Aquarius", deger=None), dict(ad="Your message", deger="Forever")] + TEMEL, {})):
        rc, so, ist = kos_nn(td, var, **kw)
        kontrol(f"bilinen FAIL No Names: {ad} -> cikis 1, istek yok, sizinti yok", rc == 1 and ist is None and sizinti(so, ["Milo", "Harper", "Forever"]),
                f"{rc} {so[-200:]}")
    # 4 Ara gece (D2): ayni burclu cift; Etsy isim alanlari "Left name" (isim1, sol) / "Right name" (isim2, sag); envanter: 12 ilan
    def kos_v(td, var, cift="LEO_LEO", olcu="11x14", fmt="Personalized Print", lid=4570155945):   # pod78_ids.csv: LEO_LEO
        kal = {"varyasyon": var, **({"listing_id": lid} if lid is not None else {})}
        (td / "K.json").write_text(json.dumps({"receipt_id": 900000001, "kalemler": [kal]}), encoding="utf-8"); ist = td / "istek.json"
        if ist.exists():
            ist.unlink()
        kod = ("import socket, runpy, sys\ndef _ag(*a, **k):\n    raise AssertionError('gercek ag acilmaya calisildi')\n"
               "socket.socket.connect = _ag; socket.create_connection = _ag\n"
               f"sys.argv = {[str(BETIK), str(td / 'K.json'), cift, olcu, 'MIDNIGHT_BLUE', fmt, str(ist)]!r}; sys.path.insert(0, {str(BETIK.parent)!r})\n"
               f"runpy.run_path({str(BETIK)!r}, run_name='__main__')\n")
        r = subprocess.run([sys.executable, "-I", "-c", kod], capture_output=True, text=True, timeout=60)
        return r.returncode, r.stdout, (json.loads(ist.read_text()) if ist.exists() else None)
    T2 = [dict(ad="Color", deger="Midnight Blue"), dict(ad="Size", deger="11×14″ (28×36cm)"), dict(ad="Format", deger="Personalized Print")]
    LR = [dict(ad="Left name", deger="Milo"), dict(ad="Right name", deger="Harper"), dict(ad="Your message", deger="Always-and-Forever Yours")]
    rc, so, ist = kos_v(td, LR + T2)
    kontrol("bilinen PASS (D2): LEO_LEO Left / Right name -> isim1 = Left (Milo), isim2 = Right (Harper)", rc == 0 and ist
            and ist["cift"] == "LEO_LEO" and ist["isim1"] == "Milo" and ist["isim2"] == "Harper"
            and base64.b64decode(ist["mesaj_b64"]).decode() == "Always-and-Forever Yours", f"{rc} {so[-300:]}")
    kontrol("D2 maske: Left / Right degerleri maskeli, sizinti yok", sizinti(so, ["Milo", "Harper", "Always", "Forever", "MILO"])
            and all(f"::add-mask::{x}" in so for x in ("Milo", "MILO", "Harper", "HARPER")), so[-300:])
    rc, so, ist = kos_v(td, [LR[1], LR[0], LR[2]] + T2)
    kontrol("bilinen PASS (D2): alan sirasi ters gelse de isim1 = Left", rc == 0 and ist and ist["isim1"] == "Milo" and ist["isim2"] == "Harper", f"{rc} {so[-200:]}")
    for ad, var, kw in (("LEO_LEO Name under Leo alani (Left / Right yok)", [dict(ad="Name under Leo", deger="Milo"), LR[2]] + T2, {}),
                        ("LEO_LEO yalniz Left name", [LR[0], LR[2]] + T2, {}),
                        ("LEO_LEO Right name bos", [LR[0], dict(ad="Right name", deger=" "), LR[2]] + T2, {}),
                        ("LEO_LEO Left / Right + Name under Leo", [dict(ad="Name under Leo", deger="Zed")] + LR + T2, {}),
                        ("LEO_LEO ilani, dispatch ARIES_ARIES (inceleme D2 YUKSEK 1)", LR + T2, dict(cift="ARIES_ARIES")),
                        ("LEO_LEO, ilan no yok", LR + T2, dict(lid=None)),
                        ("LEO_LEO, ilan baska cift (CANCER_LEO ilani)", LR + T2, dict(lid=4570143387)),
                        ("CANCER_LEO Left / Right name (farkli burc)", LR + T2, dict(cift="CANCER_LEO", lid=4570143387)),
                        ("CANCER_LEO Name under + fazladan Left name", [dict(ad="Name under Cancer", deger="Milo"), dict(ad="Name under Leo", deger="Harper"),
                                                                        dict(ad="Left name", deger="Zed"), LR[2]] + T2, dict(cift="CANCER_LEO", lid=4570143387))):
        rc, so, ist = kos_v(td, var, **kw)
        kontrol(f"bilinen FAIL (D2): {ad} -> cikis 1, istek yok, sizinti yok", rc == 1 and ist is None and sizinti(so, ["Milo", "Harper", "Forever", "Zed"]),
                f"{rc} {so[-200:]}")
    TN = [dict(ad="Color", deger="Midnight Blue"), dict(ad="Size", deger="8×10″ (20×25cm)"), dict(ad="Format", deger="Digital, No Names")]
    rc, so, ist = kos_v(td, [dict(ad="Left name", deger=""), dict(ad="Right name", deger=" "), dict(ad="Your message", deger="")] + TN,
                        cift="AQUARIUS_AQUARIUS", olcu="8x10", fmt="Digital, No Names", lid=4570110121)
    kontrol("bilinen PASS (D2): AQUARIUS_AQUARIUS No Names, Left / Right bos -> isim AQUARIUS / AQUARIUS", rc == 0 and ist
            and ist["isim1"] == "AQUARIUS" and ist["isim2"] == "AQUARIUS" and ist.get("no_names") is True, f"{rc} {so[-300:]}")
    for ad, var, kw in (("AQUARIUS_AQUARIUS No Names Left name dolu", [dict(ad="Left name", deger="Milo")] + TN, dict(cift="AQUARIUS_AQUARIUS", lid=4570110121)),
                        ("AQUARIUS_AQUARIUS No Names Name under Aquarius alani", [dict(ad="Name under Aquarius", deger="")] + TN,
                         dict(cift="AQUARIUS_AQUARIUS", lid=4570110121)),
                        ("AQUARIUS_PISCES No Names Left name alani (bos)", [dict(ad="Left name", deger="")] + TN, dict(cift="AQUARIUS_PISCES", lid=4570113675))):
        rc, so, ist = kos_v(td, var, olcu="8x10", fmt="Digital, No Names", **kw)
        kontrol(f"bilinen FAIL (D2) No Names: {ad} -> cikis 1, istek yok, sizinti yok", rc == 1 and ist is None and sizinti(so, ["Milo"]), f"{rc} {so[-200:]}")
    import importlib.util
    sp = importlib.util.spec_from_file_location("ko", BETIK.parent / "kesit_olcum.py"); ko = importlib.util.module_from_spec(sp); sp.loader.exec_module(ko)
    sp = importlib.util.spec_from_file_location("g2", BETIK); g2 = importlib.util.module_from_spec(sp); sp.loader.exec_module(g2)
    rc, so, ist = kos_nn(td, [dict(ad="Name under Aquarius", deger=None)] + TEMEL)
    kontrol("bilinen PASS: null isim degeri cokmez, bos sayilir", rc == 0 and ist and ist["isim1"] == "AQUARIUS", f"{rc} {so[-200:]}")
    kontrol("ilan_cifti iki betikte ayni (AP, AA, yok)", all(ko.ilan_cifti(x) == g2.ilan_cifti(x) for x in (4570113675, "4570110121", None, "1"))
            and g2.ilan_cifti(4570113675) == "AQUARIUS_PISCES" and g2.ilan_cifti(None) == "")
    kontrol("standart mesaj ve format adi iki betikte ayni", ko.NONAME_MESAJ == g2.NONAME_MESAJ and ko.NONAME_FMT == g2.NONAME_FMT == "Digital, No Names")
    # ===== 5 Ara 2026 (Siparis-Hatti-Kusursuz) =====
    def girdi_json(so):
        x = [l for l in so.splitlines() if l.startswith("GIRDI ")]
        return json.loads(x[-1][6:]) if x else {}
    # R-O4-1: farkli burclu ciftte de ilan no <-> dispatch cifti (once yalniz ayni burc / No Names)
    for ad, kw in (("ilan baska cift (AQUARIUS_PISCES ilani)", dict(lid=4570113675)), ("ilan no yok", dict(lid=None)),
                   ("ilan ayni burclu baska cift (LEO_LEO ilani)", dict(lid=4570155945))):
        rc, so, se, ist = kos(td, f_etsy="Personalized Print", fmt="Personalized Print", **kw)
        g = girdi_json(so)
        kontrol(f"R-O4-1 bilinen FAIL: CANCER_LEO Personalized, {ad} -> cikis 1, yalniz ilan_cift false", rc == 1 and ist is None
                and g.get("ilan_cift") is False and [k for k, v in g.items() if v is False] == ["ilan_cift", "PASS"], f"{rc} {g}")
    rc, so, se, ist = kos(td, f_etsy="Personalized Print", fmt="Personalized Print")
    kontrol("R-O4-1 bilinen PASS: CANCER_LEO kendi ilani -> ilan_cift true, cikis 0", rc == 0 and girdi_json(so).get("ilan_cift") is True, f"{rc} {so[-200:]}")
    # R-78-3: mesaj siniri Etsy "Your message" max_allowed_characters plani ile ayni (metin_78.py kisisel_alanlar); bos / > sinir DUR
    import ast
    plan = None
    for n in ast.walk(ast.parse((BETIK.parents[1] / "pod" / "metin_78.py").read_text(encoding="utf-8"))):
        if isinstance(n, ast.FunctionDef) and n.name == "kisisel_alanlar":
            for d_ in ast.walk(n):
                if isinstance(d_, ast.Dict):
                    kv = {k.value: v for k, v in zip(d_.keys, d_.values) if isinstance(k, ast.Constant)}
                    if isinstance(kv.get("ad"), ast.Constant) and kv["ad"].value == "Your message":
                        plan = (ast.literal_eval(kv["max"]), ast.literal_eval(kv["zorunlu"]))
    sp_ = __import__("importlib.util").util.spec_from_file_location("g2b", BETIK); g2b = __import__("importlib.util").util.module_from_spec(sp_); sp_.loader.exec_module(g2b)
    kontrol("R-78-3: MESAJ_AZAMI == Etsy Your message plani (metin_78.py kisisel_alanlar max) ve alan zorunlu", plan == (g2b.MESAJ_AZAMI, True) == (35, True),
            f"plan {plan} betik {g2b.MESAJ_AZAMI}")
    for ad, m_, bek in (("tam 35 karakter", "a" * 34 + "z", 0), ("36 karakter", "a" * 35 + "z", 1), ("bos", "", 1), ("yalniz bosluk", "   ", 1)):
        rc, so, se, ist = kos(td, mesaj=m_)
        g = girdi_json(so)
        kontrol(f"R-78-3: mesaj {ad} -> cikis {bek}" + ("" if bek == 0 else ", istek yok (kesilmez)"), rc == bek and (ist is None) == bool(bek)
                and (bek == 0 or g.get("mesaj_35") is False or g.get("mesaj_dolu") is False), f"{rc} {g}")
    # R-79-1: renk / format kurali (PURE_WHITE yalniz baski) gercek girdi betiginde de
    for fe in ("Personalized Digital", "Digital File"):
        rc, so, se, ist = kos(td, renk="PURE_WHITE", color="Pure White", fmt=fe, f_etsy=fe)
        kontrol(f"R-79-1 bilinen FAIL: PURE_WHITE + {fe} (Etsy ile tutarli) -> cikis 1, renk_format_izinli false", rc == 1 and ist is None
                and girdi_json(so).get("renk_format_izinli") is False, f"{rc} {so[-200:]}")
    kontrol("R-79-1: renk_format_izinli tablosu (MB her format, PW yalniz Print / Personalized Print, baska renk hayir)",
            [g2b.renk_format_izinli(r, f) for r in ("MIDNIGHT_BLUE", "PURE_WHITE", "DEEP_BLACK") for f in ("Print", "Personalized Print", "Digital File",
             "Digital, No Names", "Personalized Digital")] == [True] * 5 + [True, True, False, False, False] + [False] * 5)
    # R-O4-3: No Names yolunda adet / kalem kotu girdileri (gercek siparis bayragi --adet-zorunlu)
    rc, so, ist = kos_nn(td, TEMEL, adet=1, zorunlu=True)
    kontrol("R-O4-3 bilinen PASS: No Names adet 1, --adet-zorunlu -> cikis 0", rc == 0 and ist is not None, f"{rc} {so[-200:]}")
    for ad, kw, alan in (("adet 2", dict(adet=2), "adet_1"), ("adet alani yok (--adet-zorunlu)", dict(adet="yok"), "adet_1"),
                         ("adet metin '1'", dict(adet="1"), "adet_1"), ("adet 0", dict(adet=0), "adet_1"), ("iki kalem", dict(adet=1, kalem=2), "kalem_1")):
        rc, so, ist = kos_nn(td, TEMEL, zorunlu=True, **kw)
        g = girdi_json(so)
        kontrol(f"R-O4-3 bilinen FAIL No Names: {ad} -> cikis 1, istek yok, {alan} false, ADET hatasi", rc == 1 and ist is None and g.get(alan) is False
                and "::error title=ADET::" in so, f"{rc} {g}")
print("siparis_v2_girdi testi: %d FAIL" % len(HATA))
sys.exit(1 if HATA else 0)
