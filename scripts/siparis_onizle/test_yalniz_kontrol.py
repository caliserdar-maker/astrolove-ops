#!/usr/bin/env python3
"""yalniz_kontrol.py + siparis-yardimci.yml "Gizli V2 klasorune yaz + dogrula" adimi testi (2 Ara 2026, ilk No Names siparisi). Ag kapali;
rclone PATH'e konan sahte aracla (copy = dizin kopyasi, check = karsilastirma; gercek rclone copy/check cikis 0 davranisi), musteri verisi yok
(receipt 900000001 sahte). Adim metni yml'den okunur, /tmp/ yollari gecici dizine cevrilir, is akisi kabugu: bash -e.
Bilinen PASS: yalniz kapi a FAIL + No Names -> YALNIZ_KONTROL_ dosyalari yazilir, adim yine FAIL (cikis 1); TUM_RC 0 -> normal dosyalar, cikis 0.
Bilinen FAIL (YALNIZ_KONTROL yazilmaz): kapi a PASS ama d FAIL; a ve b FAIL; a'nin ana_ort disi olcutu FAIL (leke / kume / dis); kapi eksik;
kesit kirmizi_nokta FAIL; halka FAIL / eksik tur; halka JSON yok; format Digital File (No Names degil); halka ham cikis kodu != 00 ya da tanimsiz; kosu_ayni None; YALNIZ dosyasi eksik."""
import copy, json, os, socket, subprocess, sys, tempfile
from pathlib import Path

import yaml


def _ag_yok(*a, **k):
    raise AssertionError("gercek ag acilmaya calisildi")


socket.socket.connect = _ag_yok
socket.create_connection = _ag_yok
KOK = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(KOK / "scripts/siparis_onizle"))
import yalniz_kontrol as Y  # noqa: E402
HATA = []


def kontrol(ad, kosul, ek=""):
    print(("PASS " if kosul else "FAIL ") + ad + (f" [{ek}]" if ek and not kosul else ""))
    if not kosul:
        HATA.append(ad)


# a: ana_ort 0.51 / ana_p999 9 / dis_ort 0.459 / kume 2 px = 29 Kas CL olcusu (PLAN_NONAME_TANI.md); dis_p999 6 ve kume_esik 1000 sentetik
KAPI = {"a": {"ana_ort": 0.51, "ana_p999": 9, "dis_ort": 0.459, "dis_p999": 6, "kume_px": 2, "kume_esik": 1000, "PASS": False}, "b": {"PASS": True}, "c": {"PASS": True}, "d": {"PASS": True}, "e": {"PASS": True},
        "g": {"PASS": True}, "h": {"PASS": True}, "i": {"PASS": True}, "PASS": False}
KESIT = {"girdi": {"PASS": True}, "teslim": {"PASS": True}, "kesit": {"PASS": True}, "kirmizi_nokta": {"PASS": True}, "onizleme": {"PASS": True},
         "uretim_kapilari": {"a": False, "b": True, "c": True, "d": True, "e": True, "g": True, "h": True, "i": True, "kapi_bu_dosyanin": True,
                             "kosu_ayni": True, "PASS": False}, "PASS": False}
HALKA = [{"tur": "baski", "PASS": True}, {"tur": "onizleme", "PASS": True}]


def degis(kapi=None, kesit=None, halka=None):
    k, s, h = copy.deepcopy(KAPI), copy.deepcopy(KESIT), copy.deepcopy(HALKA)
    for f in (kapi or []): f(k)
    for f in (kesit or []): f(s)
    for f in (halka or []): f(h)
    return k, s, h


kontrol("karar bilinen PASS: yalniz kapi a FAIL", Y.karar(KAPI, KESIT, HALKA) == [])
for ad, kw in (("kapi a PASS, d FAIL", dict(kapi=[lambda k: k["a"].update(PASS=True), lambda k: k["d"].update(PASS=False)])),
               ("a ve b FAIL", dict(kapi=[lambda k: k["b"].update(PASS=False)])),
               ("kesit kirmizi_nokta FAIL", dict(kesit=[lambda s: s["kirmizi_nokta"].update(PASS=False)])),
               ("kesit uretim_kapilari kosu_ayni None", dict(kesit=[lambda s: s["uretim_kapilari"].update(kosu_ayni=None)])),
               ("kesit uretim_kapilari d False", dict(kesit=[lambda s: s["uretim_kapilari"].update(d=False)])),
               ("halka onizleme FAIL", dict(halka=[lambda h: h[1].update(PASS=False)])),
               ("halka JSON yok", dict(halka=[lambda h: h.clear()])),
               ("kapi a yok", dict(kapi=[lambda k: k.pop("a")])),
               ("kapi a ana_ort PASS, ana_p999 11 (leke)", dict(kapi=[lambda k: k["a"].update(ana_ort=0.4, ana_p999=11)])),
               ("kapi a ana_ort 0.51 + ana_p999 11", dict(kapi=[lambda k: k["a"].update(ana_p999=11)])),
               ("kapi a ana_ort 0.51 + yerel kume asimi", dict(kapi=[lambda k: k["a"].update(kume_px=1001)])),
               ("kapi a ana_ort 0.51 + dis_ort 0.6", dict(kapi=[lambda k: k["a"].update(dis_ort=0.6)])),
               ("kapi a ana_ort 0.51 + dis_p999 11", dict(kapi=[lambda k: k["a"].update(dis_p999=11)])),
               ("kapi a olcusu eksik", dict(kapi=[lambda k: k["a"].pop("kume_esik")])),
               ("KAPI.json'da h yok", dict(kapi=[lambda k: k.pop("h")])),
               ("KAPI.json'da yalniz a", dict(kapi=[lambda k: [k.pop(x) for x in "bcdeghi"]])),
               ("halka yalniz baski", dict(halka=[lambda h: h.pop(1)])),
               ("halka iki kez baski", dict(halka=[lambda h: h[1].update(tur="baski")]))):
    k, s, h = degis(**kw)
    kontrol(f"karar bilinen FAIL: {ad}", Y.karar(k, s, h) != [], str(Y.karar(k, s, h)))

# --- yml adimi (kabuk) ---
yml = yaml.safe_load(open(KOK / ".github/workflows/siparis-yardimci.yml"))
ADIM = next(x["run"] for x in yml["jobs"]["siparis_v2"]["steps"] if x.get("name") == "Gizli V2 klasorune yaz + dogrula")
SAHTE_RCLONE = """#!/usr/bin/env python3
import sys, os, shutil, filecmp
a = sys.argv[1:]; K = os.environ['SAHTE_DRIVE']
yol = lambda x: os.path.join(K, x.split(':', 1)[1]) if x.startswith('gdrive:') else x
if a[0] == 'copy':
    s, t = yol(a[1]), yol(a[2]); os.makedirs(t, exist_ok=True)
    for n in os.listdir(s): shutil.copy(os.path.join(s, n), os.path.join(t, n))
elif a[0] == 'check':
    s, t = yol(a[1]), yol(a[2])
    sys.exit(0 if all(filecmp.cmp(os.path.join(s, n), os.path.join(t, n), shallow=False) for n in os.listdir(s)) else 1)
else:
    sys.exit(9)
"""


def adim(td, kapi, kesit, halka, fmt="Digital, No Names", tum_rc="1", bos=(), halka_rc="00"):
    t = Path(td)
    for d in ("is", "out", "bin", "drive"):
        (t / d).mkdir(exist_ok=True)
    (t / "bin/rclone").write_text(SAHTE_RCLONE); os.chmod(t / "bin/rclone", 0o755)
    kok = "AstroLoveArt_Aquarius_Pisces_Midnight_Blue"
    for f in (f"is/{kok}_8x10.jpg", f"is/{kok}_8x10_Preview.jpg", "is/siparis.json", f"out/KESIT_1x1_{kok}_8x10.jpg", "out/KONTROL_x.jpg", "is/SURE.json"):
        (t / f).write_bytes(b"" if f.startswith(bos) else b"x" * 10)
    json.dump(kapi, open(t / "is/KAPI.json", "w")); json.dump(kesit, open(t / "out/KESIT_OZET.json", "w"))
    for i, h in enumerate(halka):
        json.dump(h, open(t / f"out/HALKA_KAPI_{i}.json", "w"))
    ev = t / "event.json"; ev.write_text(json.dumps({"inputs": {"receipt": "900000001"}}))
    metin = ADIM.replace("/tmp/vo/bin/python", "@PY@").replace("/tmp/", str(t) + "/").replace("@PY@", sys.executable)
    env = {**({"KAPI_A_ISTISNA": os.environ["KAPI_A_ISTISNA"]} if os.environ.get("KAPI_A_ISTISNA") else {}), "PATH": f"{t}/bin:" + os.environ["PATH"], "SAHTE_DRIVE": str(t / "drive"), "GITHUB_EVENT_PATH": str(ev), "GITHUB_RUN_ID": "777",
           "TUM_RC": tum_rc, "FMT": fmt, **({"HALKA_RC": halka_rc} if halka_rc is not None else {}), "OLCU": "8x10", "PYTHONPATH": ""}
    r = subprocess.run(["bash", "-e", "-c", metin], capture_output=True, text=True, env=env, timeout=60, cwd=KOK)   # is akisi gibi depo kokunden
    hedef = t / "drive/ASTROLOVE/SIPARIS/900000001/V2_777"
    return r.returncode, sorted(os.listdir(hedef)) if hedef.exists() else [], r.stdout + r.stderr


with tempfile.TemporaryDirectory() as td:
    rc, ls, log = adim(td, KAPI, KESIT, HALKA)
    yk = [x for x in ls if x.startswith("YALNIZ_KONTROL_")]
    kontrol("kabuk bilinen PASS: yalniz kapi a FAIL + No Names -> 3 YALNIZ_KONTROL_ dosyasi, musteri adli dosya yok, adim cikis 1",
            rc == 1 and len(yk) == 3 and not any(x.startswith("AstroLoveArt_") for x in ls) and "siparis.json" not in ls, f"{rc} {ls} {log[-400:]}")
    kontrol("kabuk: receipt logda acik yok (maske satiri disinda)", not any("900000001" in s for s in log.splitlines() if "add-mask" not in s), log[-300:])
for ad, kw in (("Digital File (No Names degil)", dict(fmt="Digital File")), ("halka ham cikis 10 (JSON PASS olsa da)", dict(halka_rc="10")),
               ("HALKA_RC tanimsiz", dict(halka_rc=None)), ("kapi d de FAIL", dict(kapi=degis(kapi=[lambda k: k["d"].update(PASS=False)])[0])),
               ("halka FAIL", dict(halka=degis(halka=[lambda h: h[0].update(PASS=False)])[2])), ("halka JSON yok", dict(halka=[]))):
    with tempfile.TemporaryDirectory() as td:
        a = dict(kapi=KAPI, kesit=KESIT, halka=HALKA); a.update(kw)
        rc, ls, log = adim(td, **a)
        kontrol(f"kabuk bilinen FAIL: {ad} -> YALNIZ_KONTROL yok, musteri dosyasi yok, cikis 1",   # halka JSON yoksa cp daha once durur (mevcut davranis)
                rc == 1 and not any(x.startswith(("YALNIZ_KONTROL_", "AstroLoveArt_")) for x in ls) and ("KAPI.json" in ls or ad == "halka JSON yok"),
                f"{rc} {ls} {log[-300:]}")
with tempfile.TemporaryDirectory() as td:                       # YALNIZ dosyasi eksik: hic YALNIZ yazilmaz ama JSON'lar Drive'a gider
    rc, ls, log = adim(td, KAPI, KESIT, HALKA, bos=("out/KESIT_1x1_",))
    kontrol("kabuk bilinen FAIL: YALNIZ dosyasi bos -> YALNIZ yok, KAPI.json Drive'da, cikis 1", rc == 1 and "KAPI.json" in ls
            and not any(x.startswith(("YALNIZ_KONTROL_", "AstroLoveArt_")) for x in ls), f"{rc} {ls} {log[-300:]}")
with tempfile.TemporaryDirectory() as td:
    k, s, h = degis(kapi=[lambda k: k["a"].update(PASS=True), lambda k: k.update(PASS=True)])
    rc, ls, log = adim(td, k, s, h, tum_rc="0")
    kontrol("kabuk bilinen PASS: TUM_RC 0 -> normal dosyalar (onek yok), cikis 0", rc == 0 and "AstroLoveArt_Aquarius_Pisces_Midnight_Blue_8x10.jpg" in ls
            and not any(x.startswith("YALNIZ_KONTROL_") for x in ls), f"{rc} {ls} {log[-300:]}")
# 2 Ara isim_duzen girdi kapisi (Girdi adimindaki case satiri, yml'den aynen)
GIRDI = next(x["run"] for x in yml["jobs"]["siparis_v2"]["steps"] if x.get("name") == "Girdi (KISISEL.json) + maske")
SATIR = next(l for l in GIRDI.splitlines() if l.strip().startswith('case "${ID_:-}"'))
for id_, fmt, bek in (("", "Print", 0), ("", "Digital, No Names", 0), ("A", "Digital, No Names", 0), ("A", "Digital File", 1), ("A", "Print", 1),
                      ("B", "Digital, No Names", 0), ("B", "Digital File", 1), ("C", "Digital, No Names", 1), ("a", "Digital, No Names", 1), ("A;", "Digital, No Names", 1)):
    r = subprocess.run(["bash", "-e", "-c", SATIR], capture_output=True, text=True, env={"PATH": os.environ["PATH"], "ID_": id_, "FMT": fmt}, timeout=10)
    kontrol(f"isim_duzen girdi kapisi {id_!r} + {fmt} -> cikis {bek}", r.returncode == bek, r.stdout + r.stderr)
# 3 Ara mesaj_satiri / b_bosluk girdi kapisi (yml satirlari aynen) + _NoText yeniden adlandirma
SAT2 = "\n".join(l for l in GIRDI.splitlines() if l.strip().startswith(('case "${MS_:-}"', 'case "${BB_:-}"')))
assert SAT2.count("case") == 2, SAT2
for id_, ms, bb_, bek in (("B", "yok", "", 0), ("B", "yok", "300", 0), ("B", "", "600", 0), ("", "", "", 0), ("A", "yok", "", 1), ("", "yok", "", 1),
                          ("B", "evet", "", 1), ("B", "yok", "450", 1), ("A", "", "300", 1), ("B", "yok;", "", 1)):
    with tempfile.TemporaryDirectory() as td:
        ge = os.path.join(td, "env")
        r = subprocess.run(["bash", "-e", "-c", "set -u\n" + SAT2], capture_output=True, text=True, timeout=10,
                           env={"PATH": os.environ["PATH"], "ID_": id_, "MS_": ms, "BB_": bb_, "GITHUB_ENV": ge})
        ok = r.returncode == bek and (bek or not bb_ or f"ISIM_DUZEN_B_BOSLUK={bb_}" in open(ge).read())
        kontrol(f"girdi kapisi isim_duzen={id_!r} mesaj_satiri={ms!r} b_bosluk={bb_!r} -> cikis {bek}", ok, r.stdout + r.stderr)
YAZ = next(x["run"] for x in yml["jobs"]["siparis_v2"]["steps"] if x.get("name") == "Gizli V2 klasorune yaz + dogrula")
RN = YAZ[YAZ.index('if [ "${MESAJ_SATIRI:-}" = "yok" ]; then'):YAZ.index("ls /tmp/yuk")]
for ms, bek in (("yok", ["AstroLoveArt_A_B_Midnight_Blue_8x10_NoText.jpg", "AstroLoveArt_A_B_Midnight_Blue_8x10_NoText_Preview.jpg",
                         "KAPI.json", "KESIT_1x1_AstroLoveArt_A_B_Midnight_Blue_8x10_NoText.jpg"]),
                ("", ["AstroLoveArt_A_B_Midnight_Blue_8x10.jpg", "AstroLoveArt_A_B_Midnight_Blue_8x10_Preview.jpg", "KAPI.json",
                      "KESIT_1x1_AstroLoveArt_A_B_Midnight_Blue_8x10.jpg"])):
    with tempfile.TemporaryDirectory() as td:
        y = os.path.join(td, "yuk"); os.makedirs(y)
        for n in ("AstroLoveArt_A_B_Midnight_Blue_8x10.jpg", "AstroLoveArt_A_B_Midnight_Blue_8x10_Preview.jpg", "KAPI.json", "KESIT_1x1_AstroLoveArt_A_B_Midnight_Blue_8x10.jpg"):
            open(os.path.join(y, n), "w").write("x")
        r = subprocess.run(["bash", "-e", "-c", "set -euo pipefail\n" + RN.replace("/tmp/yuk", y)], capture_output=True, text=True, timeout=10,
                           env={"PATH": os.environ["PATH"], "MESAJ_SATIRI": ms})
        kontrol(f"_NoText adlandirma MESAJ_SATIRI={ms!r}", r.returncode == 0 and sorted(os.listdir(y)) == sorted(bek), f"{r.stderr} {sorted(os.listdir(y))}")
# 3 Ara inceleme ORTA 3: Kapilar adimi b_bosluk denetimi (uretim siparis.json == dispatch girdisi; bos girdi = 600)
KAP = next(x["run"] for x in yml["jobs"]["siparis_v2"]["steps"] if x.get("name") == "Kapilar")
BBK = KAP[KAP.index('if [ "${ISIM_DUZEN:-}" = "B" ]; then'):]
BBK = BBK[:BBK.index("\nfi\n") + 4]
for duz, girdi, uret, bek in (("B", "300", 300, "0"), ("B", "", 600, "0"), ("B", "600", 600, "0"), ("B", "300", 600, "1"), ("B", "", 300, "1"),
                              ("B", "300", None, "1"), ("", "", None, "0")):
    with tempfile.TemporaryDirectory() as td:
        ev = os.path.join(td, "ev.json"); json.dump({"inputs": {"b_bosluk": girdi}}, open(ev, "w"))
        sj = os.path.join(td, "siparis.json"); json.dump({} if uret is None else {"b_bosluk": uret}, open(sj, "w"))
        r = subprocess.run(["bash", "-c", "set -uo pipefail\nKRC=0\n" + BBK.replace("/tmp/is/siparis.json", sj) + "\necho KRC=$KRC"], capture_output=True, text=True,
                           timeout=10, env={"PATH": os.environ["PATH"], "ISIM_DUZEN": duz, "GITHUB_EVENT_PATH": ev})
        kontrol(f"b_bosluk denetimi duzen={duz!r} girdi={girdi!r} uretim={uret} -> KRC={bek}", f"KRC={bek}" in r.stdout, r.stdout + r.stderr)
# 3 Ara kapi_a_istisna=tum (Serdar siparis karari, KARARLAR_20261202_132 emsali): olculen 47109409303 degerleri
TUM_A = {"ana_ort": 0.763, "ana_p999": 11, "dis_ort": 0.972, "dis_p999": 28, "kume_px": 3, "kume_esik": 1056, "PASS": False}
k_tum = dict(copy.deepcopy(KAPI), a=dict(TUM_A))
kontrol("tum-a bilinen PASS: kapi a tum olculeri FAIL, diger her kapi PASS", Y.karar(k_tum, KESIT, HALKA, tum_a=True) == [])
kontrol("tum-a olmadan ayni deger: HAYIR (varsayilan dar istisna)", Y.karar(k_tum, KESIT, HALKA) != [])
k2 = copy.deepcopy(k_tum); k2["d"]["PASS"] = False
kontrol("tum-a bilinen FAIL: kapi d de FAIL", Y.karar(k2, KESIT, HALKA, tum_a=True) != [])
k3 = copy.deepcopy(k_tum); k3["a"].pop("dis_p999")
kontrol("tum-a bilinen FAIL: kapi a olcusu eksik", Y.karar(k3, KESIT, HALKA, tum_a=True) != [])
kontrol("tum-a bilinen FAIL: halka onizleme FAIL", Y.karar(k_tum, KESIT, [HALKA[0], dict(HALKA[1], PASS=False)], tum_a=True) != [])
k4 = copy.deepcopy(k_tum); k4["a"]["PASS"] = True
kontrol("tum-a bilinen FAIL: kapi a FAIL degil (istisna gereksiz)", Y.karar(k4, KESIT, HALKA, tum_a=True) != [])
k5 = copy.deepcopy(k_tum); k5["a"]["dis_p999"] = 255
kontrol("tum-a bilinen FAIL: olculen tavani asan yeni kusur (dis_p999 255)", Y.karar(k5, KESIT, HALKA, tum_a=True) != [])
k6 = copy.deepcopy(k_tum); k6["a"]["ana_ort"] = 0.8
kontrol("tum-a bilinen FAIL: ana_ort 0.8 > 0.763", Y.karar(k6, KESIT, HALKA, tum_a=True) != [])
k7 = copy.deepcopy(KESIT); k7["kesit"]["PASS"] = False
kontrol("tum-a bilinen FAIL: kesit (dikey denge dahil) FAIL", Y.karar(k_tum, k7, HALKA, tum_a=True) != [])
SAT3 = next(l for l in GIRDI.splitlines() if l.strip().startswith('case "${KI_:-}"'))
for ki, fmt, id_, ms, bek in (("", "Print", "", "", 0), ("tum", "Digital, No Names", "B", "yok", 0), ("tum", "Digital File", "B", "yok", 1),
                              ("hepsi", "Digital, No Names", "B", "yok", 1), ("tum", "Digital, No Names", "B", "", 1), ("tum", "Digital, No Names", "", "", 1)):
    r = subprocess.run(["bash", "-c", "set -euo pipefail\n" + SAT3], capture_output=True, text=True, timeout=10,
                       env={"PATH": os.environ["PATH"], "KI_": ki, "FMT": fmt, "ID_": id_, "MS_": ms})
    kontrol(f"kapi_a_istisna girdi kapisi {ki!r} + {fmt} + {id_!r} + {ms!r} -> cikis {bek}", r.returncode == bek, r.stdout + r.stderr)
for ki, bek_yk in (("tum", 3), ("", 0)):
    with tempfile.TemporaryDirectory() as td:
        os.environ["KAPI_A_ISTISNA"] = ki
        rc, ls, log = adim(td, k_tum, KESIT, HALKA)
        os.environ.pop("KAPI_A_ISTISNA", None)
        yk = [x for x in ls if x.startswith("YALNIZ_KONTROL_")]
        kontrol(f"kabuk: KAPI_A_ISTISNA={ki!r}, kapi a tum FAIL -> YALNIZ dosya {bek_yk}, cikis 1", rc == 1 and len(yk) == bek_yk, f"{rc} {ls} {log[-300:]}")
print("yalniz_kontrol testi: %d FAIL" % len(HATA))
sys.exit(1 if HATA else 0)
