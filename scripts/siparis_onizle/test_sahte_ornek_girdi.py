#!/usr/bin/env python3
"""sahte_ornek_girdi testi (4 Ara 2026, Siparis-Hatti-Tamamlama F). AG YOK. Bilinen PASS: gercek veriden (data/pod/etsy_varyasyon_adlari.json)
kurulan sahte KISISEL.json siparis_v2_girdi.py'den (gercek betik, alt surec, ag kapali) PASS gecer ve Format / Color / Size veriyle AYNEN ayni.
Ayni burclu cift (LEO_LEO, Left / Right name) da PASS (D2). Yalniz yml'nin kabul ettigi formatlar denenir (inceleme 3.2); kabul,
siparis-yardimci.yml girdi adiminin bash kosusundan (test_ilan_hat_bagi.kapi; O4 D1 / E, metin ayristirma yok).
Bilinen FAIL: Etsy'de olmayan (Format, renk, olcu), veride olmayan / hattan farkli alan adi, veride olmayan cift, ilan listesinde olmayan cift.
K (5 Ara 2026, Siparis-Test-Kosusu C; Merkez M1 / L2): SAHTE_KISISEL (b64 JSON) bilinen PASS (Unicode, bosluklu / tireli isim, emoji, Kiril dahil:
degerler KISISEL.json'a ve gercek girdi kapisi siparis_v2_girdi istegine aynen) + gercek kapinin bilinen FAIL'leri (mesaj 36, bos isim, iki satir)
+ bicim FAIL'leri (base64 / JSON / anahtar / senaryo ile) + No Names'te yok sayma + mutasyon."""
import base64
import json
import os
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
B = Path(__file__).resolve().parent
sys.path.insert(0, str(B))
import sahte_ornek_girdi as S  # noqa: E402
from kesit_olcum import olcu_oku  # noqa: E402
import test_ilan_hat_bagi as T  # noqa: E402

SONUC = []


def t(ad, kosul, ek=""):
    SONUC.append((ad, "PASS" if kosul else "FAIL", "" if kosul else ek))


def girdi(td, cift, olcu, renk, fmt):
    kod = ("import socket, runpy, sys\ndef _ag(*a, **k):\n    raise AssertionError('ag')\nsocket.socket.connect = _ag; socket.create_connection = _ag\n"
           f"sys.argv = {[str(B / 'siparis_v2_girdi.py'), str(td / 'K.json'), cift, olcu, renk, fmt, str(td / 'ist.json')]!r}; sys.path.insert(0, {str(B)!r})\n"
           f"runpy.run_path({str(B / 'siparis_v2_girdi.py')!r}, run_name='__main__')\n")
    return subprocess.run([sys.executable, "-I", "-c", kod], capture_output=True, text=True, timeout=60)


def main():
    veri = json.loads(S.VERI.read_text(encoding="utf-8"))
    td = Path(tempfile.mkdtemp())
    uclu = veri["aileler"]["poster"]["uclu"]
    ymlm = (B.parents[1] / ".github" / "workflows" / "siparis-yardimci.yml").read_text(encoding="utf-8")
    CF = T.kabul_listeleri()["ciftler"]
    hat = T.hat_alanlari("CANCER_LEO")
    kabul = lambda f, c, s: T.kapi(ymlm, T.ist_kur(f, c, s, "CANCER_LEO", hat), CF)[0]   # inceleme 3.2 + O4: yml kabulu bash kosusundan
    mb = sorted({f for f, c, s in uclu if c == "Midnight Blue" and kabul(f, c, s)})
    t("A0 MB icin yml'de kabul edilen en az 3 Etsy formati var", len(mb) >= 3, str(mb))
    for cift in ("CANCER_LEO", "LEO_LEO"):                                # D2: ayni burclu cift Left / Right name
        for fmt in mb:
            f_, c_, s_ = next(x for x in uclu if x[0] == fmt and x[1] == "Midnight Blue")
            olcu = olcu_oku(s_)
            rc = S.main([cift, olcu, "MIDNIGHT_BLUE", fmt, str(td / "K.json")])
            k = json.loads((td / "K.json").read_text(encoding="utf-8")) if rc == 0 else {}
            v = {x["ad"]: x["deger"] for x in (k.get("kalemler") or [{}])[0].get("varyasyon", [])}
            t(f"A bilinen PASS {cift} {fmt} MB {olcu}: degerler veriyle aynen", rc == 0 and (v.get("Format"), v.get("Color"), v.get("Size")) == (f_, c_, s_)
              and set(v) - {"Format", "Color", "Size"} == set(veri["aileler"]["poster"]["cift_alanlar"][cift]), str(v)[:200])
            r = girdi(td, cift, olcu, "MIDNIGHT_BLUE", fmt)
            ist = json.loads((td / "ist.json").read_text(encoding="utf-8")) if (td / "ist.json").exists() and r.returncode == 0 else {}
            bek = (cift.split("_")[0], cift.split("_")[1]) if fmt == S.NONAME_FMT else ("TESTA", "TESTB")
            t(f"A zincir siparis_v2_girdi PASS {cift} {fmt}", r.returncode == 0 and '"PASS": true' in r.stdout and (ist.get("isim1"), ist.get("isim2")) == bek,
              (r.stdout + r.stderr)[-300:])
            t(f"A maske ilk sirada {cift} {fmt}", fmt == S.NONAME_FMT or r.stdout.lstrip().startswith("::add-mask::"), r.stdout[:80])
            (td / "ist.json").unlink(missing_ok=True)
    pw = sorted({f for f, c, s in uclu if c == "Pure White" and kabul(f, c, s)})
    t("A1 PW Personalized Print Etsy'de var", "Personalized Print" in pw, str(pw))
    t("B bilinen FAIL Etsy'de olmayan Format", S.main(["CANCER_LEO", "11x14", "MIDNIGHT_BLUE", "Personalized Gold", str(td / "x.json")]) == 1)
    t("B2 bilinen FAIL Etsy'de olmayan Format (Print: hat kabul eder, Etsy'de yok)", S.main(["CANCER_LEO", "11x14", "MIDNIGHT_BLUE", "Print", str(td / "x.json")]) == 1)
    for fe in ("Personalized Digital", "Digital, No Names"):              # 5 Ara R-79-1: Etsy'de VAR (veri uclusu), renk kurali reddeder
        var_ = any(f == fe and c == "Pure White" for f, c, _ in uclu)
        so_ = next((olcu_oku(s_) for f, c, s_ in uclu if f == fe and c == "Pure White"), "8x10")
        t(f"R-79-1 bilinen FAIL PURE_WHITE + {fe} (Etsy verisinde var: {var_}) -> cikis 1 (renk_format_izinli)",
          var_ and S.main(["CANCER_LEO", so_, "PURE_WHITE", fe, str(td / "x.json")]) == 1)
    t("R-79-1 ortak fonksiyon: sahte_ornek_girdi.renk_format_izinli is siparis_v2_girdi.renk_format_izinli",
      S.renk_format_izinli is __import__("siparis_v2_girdi").renk_format_izinli)
    t("D bilinen FAIL ilan listesinde olmayan cift", S.main(["LEO_OPHIUCHUS", "11x14", "MIDNIGHT_BLUE", "Personalized Print", str(td / "x.json")]) == 1)
    f0 = next(x for x in uclu if x[1] == "Midnight Blue" and x[0] == "Personalized Print")
    arg = [olcu_oku(f0[2]), "MIDNIGHT_BLUE", f0[0], str(td / "x.json")]
    for ad, cift, deg in (("CANCER_LEO veride Left / Right", "CANCER_LEO", ["Left name", "Right name", "Your message"]),
                          ("LEO_LEO veride Name under Leo", "LEO_LEO", ["Name under Leo", "Your message"]),
                          ("CANCER_LEO veride mesaj alani yok", "CANCER_LEO", ["Name under Cancer", "Name under Leo"])):
        v2 = json.loads(json.dumps(veri)); v2["aileler"]["poster"]["cift_alanlar"][cift] = deg
        (td / "v2.json").write_text(json.dumps(v2), encoding="utf-8")
        t(f"E bilinen FAIL {ad}", S.main([cift] + arg, veri_yol=td / "v2.json") == 1)
    v2 = json.loads(json.dumps(veri)); v2["aileler"]["poster"]["cift_alanlar"].pop("CANCER_LEO")
    (td / "v2.json").write_text(json.dumps(v2), encoding="utf-8")
    t("E bilinen FAIL cift veride yok", S.main(["CANCER_LEO"] + arg, veri_yol=td / "v2.json") == 1)
    # ---- K: SAHTE_KISISEL (5 Ara, Siparis-Test-Kosusu C; Merkez M1 / L2: icerik kapisi gercek siparis_v2_girdi) ----
    b64 = lambda d: base64.b64encode(json.dumps(d, ensure_ascii=False).encode("utf-8")).decode()
    pp = next(x for x in uclu if x[1] == "Midnight Blue" and x[0] == "Personalized Print")
    ol = olcu_oku(pp[2])

    def zincir(cift, d, fmt=pp[0], olcu=ol):
        os.environ["SAHTE_KISISEL"] = b64(d)                            # ortam degiskeni yolu (yml export ile ayni)
        try:
            rc = S.main([cift, olcu, "MIDNIGHT_BLUE", fmt, str(td / "K.json")])
        finally:
            del os.environ["SAHTE_KISISEL"]
        k = json.loads((td / "K.json").read_text(encoding="utf-8")) if rc == 0 else {}
        v = [x["deger"] for x in (k.get("kalemler") or [{}])[0].get("varyasyon", [])][:3]
        r = girdi(td, cift, olcu, "MIDNIGHT_BLUE", fmt) if rc == 0 else None
        ist = json.loads((td / "ist.json").read_text(encoding="utf-8")) if r is not None and r.returncode == 0 and (td / "ist.json").exists() else {}
        (td / "ist.json").unlink(missing_ok=True)
        return rc, v, r, ist
    for cift, d in (("CANCER_LEO", dict(isim1="q", isim2="MaXimiLianA", mesaj="Two hearts, one sky: forever & 7!")),
                    ("LEO_LEO", dict(isim1="Ayşe", isim2="José", mesaj="Seni seviyorum ❤")),
                    ("CANCER_LEO", dict(isim1="Mary Ann", isim2="Anne-Marie", mesaj="Навсегда вместе")),
                    ("CANCER_LEO", dict(isim1="Maximilianaaa", isim2="O'Neil", mesaj="a" * 35))):
        rc, v, r, ist = zincir(cift, d)
        t(f"K bilinen PASS {cift} {d['isim1']!r}: KISISEL.json'da aynen ve gercek girdi kapisi (siparis_v2_girdi) PASS, istek aynen",
          rc == 0 and v == [d["isim1"], d["isim2"], d["mesaj"]] and r is not None and r.returncode == 0
          and (ist.get("isim1"), ist.get("isim2"), base64.b64decode(ist.get("mesaj_b64", "")).decode()) == (d["isim1"], d["isim2"], d["mesaj"]),
          f"{rc} {v} {(r.stdout + r.stderr)[-200:] if r else ''}")
    gec = dict(isim1="Anna", isim2="Bob", mesaj="Hi")
    for ad, d, alan in (("mesaj 36", dict(gec, mesaj="a" * 36), "mesaj_35"), ("isim bos", dict(gec, isim2=""), "isimler_dolu"),
                        ("isim yalniz bosluk", dict(gec, isim1="   "), "isimler_dolu"), ("mesaj iki satir", dict(gec, mesaj="a\nb"), "mesaj_tek_satir"),
                        ("mesaj bos", dict(gec, mesaj=""), "mesaj_dolu")):
        rc, v, r, ist = zincir("CANCER_LEO", d)
        t(f"K bilinen FAIL (gercek girdi kapisi) {ad} -> sahte_ornek_girdi gecer, siparis_v2_girdi cikis 1 ({alan} false)",
          rc == 0 and r is not None and r.returncode == 1 and f'"{alan}": false' in r.stdout, f"{rc} {(r.stdout if r else '')[-200:]}")
    arg = ["CANCER_LEO", ol, "MIDNIGHT_BLUE", pp[0], str(td / "x.json")]
    for ad, sk in (("base64 degil", "!!yok"), ("JSON degil", base64.b64encode(b"isim").decode()), ("fazla anahtar", b64(dict(gec, adet="2"))),
                   ("eksik anahtar", b64(dict(isim1="A", isim2="B"))), ("isim sayi", b64(dict(gec, isim1=5))), ("liste", b64(["A", "B", "C"]))):
        t(f"K bilinen FAIL SAHTE_KISISEL bicim: {ad} -> cikis 1", S.main(arg, sahte_kisisel=sk) == 1)
    t("K bilinen FAIL SAHTE_KISISEL + senaryo -> cikis 1", S.main(arg, senaryo="C03", sahte_kisisel=b64(gec)) == 1)
    nn = next(x for x in uclu if x[1] == "Midnight Blue" and x[0] == S.NONAME_FMT)
    rc, v, r, ist = zincir("CANCER_LEO", gec, fmt=nn[0], olcu=olcu_oku(nn[2]))
    t("K L2 No Names + SAHTE_KISISEL -> isimler YOK SAYILIR: alanlar bos, gercek kapi PASS, uretim = burc adlari",
      rc == 0 and v == ["", "", ""] and r is not None and r.returncode == 0 and (ist.get("isim1"), ist.get("isim2")) == ("CANCER", "LEO"), f"{rc} {v}")
    kaynak = Path(S.__file__).read_text(encoding="utf-8")
    e = 'set(d) != {"isim1", "isim2", "mesaj"}'
    ns = {"__name__": "mut", "__file__": S.__file__}
    exec(compile(kaynak.replace(e, "False"), "mut", "exec"), ns) if kaynak.count(e) == 1 else None
    t("K mutasyon: anahtar kurali silinince fazla / eksik anahtar kabul edilir (test duyarli)", kaynak.count(e) == 1
      and ns["sahte_kisisel_oku"](b64(dict(gec, adet="2")))[0] is not None, f"desen {kaynak.count(e)}")
    for ad, s, e in SONUC:
        print(s, ad, e)
    gec = sum(1 for _, s, _ in SONUC if s == "PASS")
    print(f"SONUC: {gec}/{len(SONUC)} PASS")
    return 0 if gec == len(SONUC) and len(SONUC) >= 20 else 1


if __name__ == "__main__":
    sys.exit(main())
