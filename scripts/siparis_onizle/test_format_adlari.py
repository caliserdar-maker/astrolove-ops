#!/usr/bin/env python3
"""Format adlari testi (5 Ara 2026, Serdar KARARLAR_20261205_21). AG YOK (socket kapali; bash kosulari test_ilan_hat_bagi / test_hat_kusursuz
sahte araclariyla). Sahte veri: receipt 9000000001, isimler TESTA / TESTB / Milo / Harper. Etsy / Drive / musteri verisi YOK.
Yeni Etsy Format adlari: "Digital, Your Names" = "Personalized Digital", "Printed, Your Names" = "Personalized Print" (birebir esdeger);
"Digital, No Names" ayni. Eski adlar SILINMEZ. Tek kaynak: siparis_v2_on_denetim.py (FORMAT_ESDEGER, BASKI, DIJITAL, FORMATLAR).
  A  tek kaynak: kesit_olcum listeleri on denetimin AYNI nesneleri; her yeni ad esdeger eski adla ayni sinifta (baski / dijital), boyut siniri ayni.
  B  siparis_v2_girdi (gercek betik, alt surec): yeni adla PASS ve istek eski adla BAYT AYNI; dispatch yeni / Etsy eski -> DUR; bilinmeyen ad DUR;
     "Digital, Your Names" bos isimle DUR (No Names dalina dusmez); her yeni adda isimler dolu + mesaj bos DUR, mesaj dolu + isim bos DUR;
     Etsy adi harf / bosluk farkli (buyuk, kucuk, virgulden sonra bosluksuz) DUR; PW + "Printed, Your Names" PASS, PW + "Digital, Your Names" DUR.
  C  siparis-yardimci.yml Girdi adimi (bash) + on denetim adimi: yeni adlar kabul, TESLIM_TUR eski adla ayni; bilinmeyen ad iki adimda da ret.
  D  kesit_olcum gercek main (alt surec): BEKLENEN_FORMAT + Etsy Format yeni ad -> girdi PASS, format sinifi eski adla ayni.
  E  sahte_ornek_girdi: yeni ad Etsy verisinde (envanter fotografi) YOK -> cikis 1 (uydurma ad yok; inceleme YUKSEK 1); veride varsa PASS (sahte veri).
  M  mutasyonlar: yeni dijital adi No Names dalina baglama (B FAIL), baski adini dijital listeye tasima (A FAIL), yml case'te yeni adi
     dijitale tasima (C FAIL), siparis_v2_girdi bilinmeyen ad kurali silinir (B FAIL).
Kullanim: python3 scripts/siparis_onizle/test_format_adlari.py -> SONUC n/n PASS (cikis 1 = FAIL)"""
import base64
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
from pathlib import Path


def _ag_yok(*a, **k):
    raise AssertionError("gercek ag acilmaya calisildi")


socket.socket.connect = _ag_yok
socket.socket.connect_ex = _ag_yok
socket.create_connection = _ag_yok
socket.getaddrinfo = _ag_yok
B = Path(__file__).resolve().parent
KOK = B.parents[1]
sys.path.insert(0, str(B))
import siparis_v2_on_denetim as OD  # noqa: E402
import kesit_olcum as KO  # noqa: E402
import test_ilan_hat_bagi as T  # noqa: E402
import test_hat_kusursuz as HK  # noqa: E402
import sahte_ornek_girdi as S  # noqa: E402

YENI = {"Digital, Your Names": "Personalized Digital", "Printed, Your Names": "Personalized Print"}   # Serdar karari (beklenen, koddan bagimsiz)
BASKI_BEK = {"Print", "Personalized Print", "Printed, Your Names"}
DIJITAL_BEK = {"Digital File", "Digital, No Names", "Personalized Digital", "Digital, Your Names"}
TD = Path(tempfile.mkdtemp(prefix="fmt_"))
SONUC = []
AGSIZ = ("import socket, runpy, sys\ndef _ag(*a, **k):\n    raise AssertionError('ag')\nsocket.socket.connect = _ag; socket.create_connection = _ag\n"
         "sys.argv = sys.argv[1:]; sys.path.insert(0, __import__('os').path.dirname(sys.argv[0]))\nrunpy.run_path(sys.argv[0], run_name='__main__')\n")


def t(ad, kosul, ek=""):
    SONUC.append((ad, bool(kosul), "" if kosul else str(ek)[:400]))


# ---------- A ----------
def a_hatalari(od):
    h = []
    if set(od.BASKI) != BASKI_BEK or set(od.DIJITAL) != DIJITAL_BEK:
        h.append(f"siniflar {od.BASKI} {od.DIJITAL}")
    if set(od.FORMATLAR) != set(od.BASKI) | set(od.DIJITAL) or set(od.BASKI) & set(od.DIJITAL):
        h.append("FORMATLAR != BASKI + DIJITAL ya da kesisim")
    if dict(od.FORMAT_ESDEGER) != YENI:
        h.append(f"FORMAT_ESDEGER {od.FORMAT_ESDEGER}")
    for y, e in YENI.items():
        if (y in od.BASKI) != (e in od.BASKI) or (y in od.DIJITAL) != (e in od.DIJITAL):
            h.append(f"{y} ile {e} farkli sinifta")
    return h


# ---------- B ----------
def girdi_kos(fmt_d, fmt_e, renk="MIDNIGHT_BLUE", color="Midnight Blue", i1="Milo", i2="Harper", mesaj="Always-and-Forever Yours", betik=None):
    d = Path(tempfile.mkdtemp(dir=TD))
    var = [dict(ad="Name under Cancer", deger=i1), dict(ad="Name under Leo", deger=i2), dict(ad="Your message", deger=mesaj),
           dict(ad="Color", deger=color), dict(ad="Size", deger="11×14″ (28×36cm)"), dict(ad="Format", deger=fmt_e)]
    if fmt_e == KO.NONAME_FMT:
        var = [dict(ad="Color", deger=color), dict(ad="Size", deger="11×14″ (28×36cm)"), dict(ad="Format", deger=fmt_e)]
    (d / "K.json").write_text(json.dumps({"receipt_id": int(T.SAHTE_RECEIPT), "kalemler": [{"listing_id": 4570143387, "adet": 1, "varyasyon": var}]}),
                              encoding="utf-8")                        # 4570143387 = CANCER_LEO (data/pod/pod78_ids.csv)
    bt = str(betik or (B / "siparis_v2_girdi.py"))
    r = subprocess.run([sys.executable, "-I", "-c", AGSIZ, bt, str(d / "K.json"), "CANCER_LEO", "11x14", renk, fmt_d, str(d / "ist.json"), "--adet-zorunlu"],
                       capture_output=True, text=True, timeout=60)
    ist = (d / "ist.json").read_bytes() if (d / "ist.json").exists() else None
    g = [x for x in r.stdout.splitlines() if x.startswith("GIRDI ")]
    return r.returncode, ist, (json.loads(g[-1][6:]) if g else {})


def b_hatalari(betik=None):
    h = []
    for y, e in YENI.items():
        c1, i1, g1 = girdi_kos(y, y, betik=betik)
        c0, i0, g0 = girdi_kos(e, e, betik=betik)
        if not (c1 == 0 and c0 == 0 and i1 is not None and i1 == i0 and g1 == g0 and "isimler_dolu" in g1):
            h.append(f"{y}: yeni cikis {c1} eski {c0} istek ayni {i1 == i0} GIRDI ayni {g1 == g0} {g1}")   # GIRDI esit: ayni kural seti (Personalized dali)
        elif base64.b64decode(json.loads(i1)["mesaj_b64"]).decode() != "Always-and-Forever Yours" or json.loads(i1)["isim1"] != "Milo":
            h.append(f"{y}: istek musteri girdisini tasimiyor")
        c, i, g = girdi_kos(y, e, betik=betik)
        if c != 1 or i is not None or g.get("format_ayni") is not False:
            h.append(f"dispatch {y} / Etsy {e}: cikis {c} {g}")
    for y in YENI:                                                     # Merkez dogrulamasi PR #88 ORTA 1: kisisel dalin isim / mesaj sartlari yeni adda
        for ad, kw, alan in (("isimler dolu + mesaj bos", dict(mesaj=""), "mesaj_dolu"), ("mesaj dolu + 1. isim bos", dict(i1=""), "isimler_dolu"),
                             ("mesaj dolu + 2. isim bosluk", dict(i2="  "), "isimler_dolu")):
            c, i, g = girdi_kos(y, y, betik=betik, **kw)
            if c != 1 or i is not None or g.get(alan) is not False:
                h.append(f"{y} {ad}: cikis {c} {alan}={g.get(alan)}")
        for fe in (y.upper(), y.lower(), y.replace(", ", ",")):         # DUSUK 3: Etsy adi harf / bosluk farkli -> format_ayni DUR
            c, i, g = girdi_kos(y, fe, betik=betik)
            if c != 1 or g.get("format_ayni") is not False:
                h.append(f"dispatch {y} / Etsy {fe!r}: cikis {c} format_ayni={g.get('format_ayni')}")
    c, i, g = girdi_kos("Digital, Your Names", "Digital, Your Names", i1="", i2="", mesaj="", betik=betik)
    if c != 1 or g.get("isimler_dolu") is not False:
        h.append(f"Digital, Your Names bos isim: cikis {c} {g}")
    for bil in ("Printed, No Names", "Digital, Your names", "Printed Your Names"):
        c, i, g = girdi_kos(bil, bil, betik=betik)
        if c != 1 or i is not None or g.get("format_bilinen") is not False:
            h.append(f"bilinmeyen {bil!r}: cikis {c} {g}")
    c, i, g = girdi_kos("Printed, Your Names", "Printed, Your Names", renk="PURE_WHITE", color="Pure White", betik=betik)
    if c != 0:
        h.append(f"PW + Printed, Your Names: cikis {c} {g}")
    c, i, g = girdi_kos("Digital, Your Names", "Digital, Your Names", renk="PURE_WHITE", color="Pure White", betik=betik)
    if c != 1 or g.get("renk_format_izinli") is not False:
        h.append(f"PW + Digital, Your Names: cikis {c} {g}")
    return h


# ---------- C ----------
def c_hatalari(metin):
    h = []
    CF = T.kabul_listeleri()["ciftler"]
    al = T.hat_alanlari("CANCER_LEO")
    S8 = "8×10″ (20×25cm)"
    try:
        for y, e in YENI.items():
            for C in ("Midnight Blue", "Pure White"):
                ok1, ge1 = T.kapi(metin, T.ist_kur(y, C, S8, "CANCER_LEO", al), CF)
                ok0, ge0 = T.kapi(metin, T.ist_kur(e, C, S8, "CANCER_LEO", al), CF)
                if ok1 != ok0 or (ok1 and (ge1.get("TESLIM_TUR") != ge0.get("TESLIM_TUR") or ge1.get("FMT") != y)):
                    h.append(f"yml Girdi {y} {C}: kabul {ok1}/{ok0} TT {ge1.get('TESLIM_TUR')}/{ge0.get('TESLIM_TUR')}")
            if not T.kapi(metin, T.ist_kur(y, "Midnight Blue", S8, "CANCER_LEO", al), CF)[0]:
                h.append(f"yml Girdi {y} MB reddedildi")
        for bil in ("Printed, No Names", "Digital, Your names"):
            if T.kapi(metin, T.ist_kur(bil, "Midnight Blue", S8, "CANCER_LEO", al), CF)[0]:
                h.append(f"yml Girdi bilinmeyen {bil!r} kabul")
    except AssertionError as x:
        h.append(f"yml okunamadi: {str(x)[:200]}")
    temel = dict(mod="siparis_v2", receipt=T.SAHTE_RECEIPT, renk="MIDNIGHT_BLUE", tani="CANCER_LEO:8x10", isim_duzen="", hedef="", senaryo="", kusur="")
    for y in YENI:
        if HK.on_kos(metin, {**temel, "format": y})[0] != 0:
            h.append(f"on denetim {y} reddetti")
    if HK.on_kos(metin, {**temel, "format": "Printed, Your Names", "renk": "PURE_WHITE"})[0] != 0:
        h.append("on denetim PW + Printed, Your Names reddetti")
    if HK.on_kos(metin, {**temel, "format": "Digital, Your Names", "renk": "PURE_WHITE"})[0] != 1:
        h.append("on denetim PW + Digital, Your Names kabul")
    if HK.on_kos(metin, {**temel, "format": "Printed, No Names"})[0] != 1:
        h.append("on denetim bilinmeyen ad kabul")
    return h


def main():
    t("A tek kaynak: kesit_olcum BASKI / DIJITAL / FORMATLAR on denetimin ayni nesneleri", KO.BASKI_FORMATLAR is OD.BASKI and KO.DIJITAL_FORMATLAR is OD.DIJITAL
      and KO.FORMATLAR is OD.FORMATLAR)
    h = a_hatalari(OD)
    t("A yeni adlar esdeger eski adla ayni sinifta, eski adlar duruyor, siniflar karar tablosuyla ayni", not h, h)
    t("A boyut siniri yeni ad == eski ad (baski 100 MB, dijital 20 MB)", all(KO.boyut_siniri(y) == KO.boyut_siniri(e) for y, e in YENI.items())
      and KO.boyut_siniri("Printed, Your Names") == 100_000_000 and KO.boyut_siniri("Digital, Your Names") == 20_000_000)
    h = b_hatalari()
    t("B siparis_v2_girdi: yeni ad PASS (istek eski adla bayt ayni), dispatch/Etsy farkli ad DUR, bilinmeyen DUR, bos isimli Digital, Your Names DUR, PW kurali",
      not h, h)
    h = c_hatalari(T.YML.read_text(encoding="utf-8"))
    t("C yml Girdi adimi + on denetim: yeni adlar kabul, TESLIM_TUR eski adla ayni, PW kurali, bilinmeyen ad ret", not h, h)
    # D: kesit_olcum gercek main, sentetik uretim klasoru (test_kesit_olcum duzenegi yerine yalniz girdi blogu: format sinifi + girdi PASS)
    for y, e in YENI.items():
        oz = {}
        for f_ in (y, e):
            d = Path(tempfile.mkdtemp(dir=TD)); ur = d / "ur"; ur.mkdir()
            json.dump(dict(cift="CANCER_LEO", isim1="Milo", isim2="Harper", tagline="Always-and-Forever Yours", olcu="11x14", renk_secim="MIDNIGHT_BLUE"),
                      open(ur / "siparis.json", "w"))
            var = [dict(ad="Name under Cancer", deger="Milo"), dict(ad="Name under Leo", deger="Harper"), dict(ad="Your message", deger="Always-and-Forever Yours"),
                   dict(ad="Color", deger="Midnight Blue"), dict(ad="Size", deger="11x14 in"), dict(ad="Format", deger=f_)]
            json.dump({"kalemler": [{"listing_id": 4570143387, "varyasyon": var}]}, open(d / "K.json", "w"))
            subprocess.run([sys.executable, "-I", "-c", AGSIZ, str(B / "kesit_olcum.py"), str(ur), str(d / "K.json"), str(d / "out")], capture_output=True,
                           text=True, timeout=300, env={"PATH": os.environ.get("PATH", ""), "BEKLENEN_FORMAT": f_, "URETIM_KOSU": ""})
            o = json.load(open(d / "out" / "KESIT_OZET.json")) if (d / "out" / "KESIT_OZET.json").exists() else {}
            oz[f_] = o.get("girdi", {})
        g1, g0 = oz[y], oz[e]
        t(f"D kesit_olcum gercek main: {y} -> girdi PASS, format sinifi {g0.get('format')} (eski adla ayni)", g1.get("PASS") is True and g1.get("format_gecerli") is True
          and g1.get("format") == g0.get("format") and g0.get("format") in ("baski", "dijital"), f"{g1} | {g0}")
    # E: sahte_ornek_girdi (fail-closed: veride olmayan ad uydurulmaz)
    veri = json.loads(S.VERI.read_text(encoding="utf-8"))
    for y, e in YENI.items():
        var_ = S.uclu_bul(veri, y, "MIDNIGHT_BLUE", "8x10") is not None
        rc = S.main(["CANCER_LEO", "8x10", "MIDNIGHT_BLUE", y, str(TD / "x.json")])
        t(f"E sahte_ornek_girdi {y}: Etsy verisinde {'VAR -> cikis 0' if var_ else 'YOK -> cikis 1 (uydurma yok)'}", rc == (0 if var_ else 1), f"rc {rc}")
        v2 = json.loads(json.dumps(veri)); u0 = S.uclu_bul(veri, e, "MIDNIGHT_BLUE", "8x10")
        v2["aileler"]["poster"]["uclu"].append([y, u0[1], u0[2]])          # sahte veri: Etsy'de ad degismis gibi
        (TD / "v2.json").write_text(json.dumps(v2), encoding="utf-8")
        k = TD / "k2.json"
        rc = S.main(["CANCER_LEO", "8x10", "MIDNIGHT_BLUE", y, str(k)], veri_yol=TD / "v2.json")
        r = subprocess.run([sys.executable, "-I", "-c", AGSIZ, str(B / "siparis_v2_girdi.py"), str(k), "CANCER_LEO", "8x10", "MIDNIGHT_BLUE", y, str(TD / "i.json")],
                           capture_output=True, text=True, timeout=60) if rc == 0 else None
        t(f"E sahte_ornek_girdi {y}: veride varsa (sahte veri) cikis 0 ve siparis_v2_girdi zinciri PASS", rc == 0 and r is not None and r.returncode == 0, f"{rc}")
    t("E sahte_ornek_girdi bilinmeyen ad -> cikis 1", S.main(["CANCER_LEO", "8x10", "MIDNIGHT_BLUE", "Printed, No Names", str(TD / "x.json")]) == 1)
    # M: mutasyonlar
    kop = TD / "kopya" / "scripts" / "siparis_onizle"; kop.mkdir(parents=True)
    (TD / "kopya" / "data" / "pod").mkdir(parents=True)
    shutil.copy(KOK / "data" / "pod" / "pod78_ids.csv", TD / "kopya" / "data" / "pod" / "pod78_ids.csv")
    for f in ("kesit_olcum.py", "siparis_v2_on_denetim.py"):
        shutil.copy(B / f, kop / f)
    g_src = (B / "siparis_v2_girdi.py").read_text(encoding="utf-8")
    for ad, e_, y_ in (("Digital, Your Names No Names dalina", "    if fmt == NONAME_FMT:  ", '    if fmt in (NONAME_FMT, "Digital, Your Names"):  '),
                       ("bilinmeyen ad kurali silinir", " format_bilinen=fmt in FORMATLAR,", ""),
                       ("yeni dijital adda mesaj sarti gevser (ORTA 1)", "mesaj_dolu=bool(mesaj.strip()),", 'mesaj_dolu=bool(mesaj.strip()) or fmt == "Digital, Your Names",'),
                       ("yeni baski adinda isim sarti gevser (ORTA 1)", "isimler_dolu=all(str(x).strip() for x in isim_deg) and alan_say == 2,",
                        'isimler_dolu=(all(str(x).strip() for x in isim_deg) or fmt == "Printed, Your Names") and alan_say == 2,'),
                       ("format_ayni harf duyarsiz (DUSUK 3)", 'format_ayni=v.get("Format", "") == fmt,', 'format_ayni=v.get("Format", "").lower() == fmt.lower(),')):
        n = g_src.count(e_)
        (kop / "siparis_v2_girdi.py").write_text(g_src.replace(e_, y_), encoding="utf-8")
        t(f"M siparis_v2_girdi mutasyonu ({ad}) -> B FAIL", n == 1 and b_hatalari(kop / "siparis_v2_girdi.py") != [], f"desen {n} kez")
    od_src = (B / "siparis_v2_on_denetim.py").read_text(encoding="utf-8")
    e_ = 'BASKI = ("Print", "Personalized Print", "Printed, Your Names")'
    mut = od_src.replace(e_, 'BASKI = ("Print", "Personalized Print")').replace(
        'DIJITAL = ("Digital File", "Digital, No Names", "Personalized Digital", "Digital, Your Names")',
        'DIJITAL = ("Digital File", "Digital, No Names", "Personalized Digital", "Digital, Your Names", "Printed, Your Names")')
    ns = {"__file__": str(B / "siparis_v2_on_denetim.py"), "__name__": "od_mut"}
    exec(compile(mut, "od_mut", "exec"), ns)
    t("M on denetim mutasyonu (Printed, Your Names dijital listeye) -> A FAIL", od_src.count(e_) == 1 and a_hatalari(type("M", (), ns)) != [])
    y = T.YML.read_text(encoding="utf-8")
    e_ = 'Print|"Personalized Print"|"Printed, Your Names") TT=baski;; "Digital File"|'
    t("M yml mutasyonu (Printed, Your Names case'te dijitale) -> C FAIL", y.count(e_) == 1
      and c_hatalari(y.replace(e_, 'Print|"Personalized Print") TT=baski;; "Printed, Your Names"|"Digital File"|')) != [])
    t("G bash / alt surec ag cagrisi yok", not T.ag_cagrisi(), " ".join(T.ag_cagrisi())[:200])
    for ad, ok, ek in SONUC:
        print(("PASS " if ok else "FAIL ") + ad + ("" if ok else f"  [{ek}]"))
    gec = sum(1 for _, ok, _ in SONUC if ok)
    print(f"SONUC: {gec}/{len(SONUC)} PASS")
    shutil.rmtree(TD, ignore_errors=True)
    return 0 if gec == len(SONUC) else 1


if __name__ == "__main__":
    sys.exit(main())
