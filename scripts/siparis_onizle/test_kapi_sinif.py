#!/usr/bin/env python3
"""kapi_sinif.py + is akisi baglantilari testi (6 Ara 2026, KARARLAR_20261206_93: kucuk gorsel bulgu UYARI, dosya teslim; ENGEL aynen FAIL).
Ag kapali (socket); rclone / jq PATH'e konan sahte aracla (rclone copy = dizin kopyasi, check = karsilastirma; jq yalniz .inputs.receipt okur).
Musteri verisi yok (receipt 900000001 sahte). Is akisi metni yml'den okunur, /tmp/ yollari gecici dizine cevrilir.
  A) birim: her ENGEL kapisi -> cikis 1, UYARI.txt yok; her UYARI kapisi -> cikis 10 + Turkce UYARI.txt; HALKA_KAPI_ATLA; dbpw bicimi.
  B) siparis-yardimci siparis_v2 kabugu (Kapilar siniflama parcasi + "Gizli V2 klasorune yaz" adimi): ENGEL -> musteri dosyasi yok, cikis 1;
     UYARI -> AstroLoveArt_* + UYARI.txt, cikis 0; ham PASS -> UYARI.txt yok; kusur kosusu UYARI'da da FAIL; YALNIZ_KONTROL yolu bozulmadi.
  C) siparis-giris yeni yol (DB / PW) siniflama parcasi: UYARI -> KAPI_RC 0 + UYARI.txt; ENGEL -> KAPI_RC 1.
  D) bekle.py: uretim kosusu yesil + klasorde UYARI.txt -> SIPARIS_LINKLER sonuc "UYARI", linkler yazilir, cikis 0.
  E) mutasyon: siniflama bozulunca (c UYARI'ya, kirmizi ENGEL'e, g halka ENGEL'e) A testleri kirmizi."""
import copy
import importlib.util
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import yaml


def _ag_yok(*a, **k):
    raise AssertionError("gercek ag acilmaya calisildi")


socket.socket.connect = _ag_yok
socket.create_connection = _ag_yok
KOK = Path(__file__).resolve().parents[2]
PY = Path(sys.executable).as_posix()
HATA = []


def kontrol(ad, kosul, ek=""):
    print(("PASS " if kosul else "FAIL ") + ad + (f" [{str(ek)[:300]} ... {str(ek)[-500:]}]" if ek and not kosul else ""))
    if not kosul:
        HATA.append(ad)


def yukle(yol, ad):
    sp = importlib.util.spec_from_file_location(ad, yol)
    m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
    return m


S = yukle(KOK / "scripts/siparis_onizle/kapi_sinif.py", "kapi_sinif")
G_OK = dict(PASS=True, bayt=9_000_000, sinir_bayt=20_000_000, boyut=[2400, 3000], hedef=[2400, 3000], ornekleme_444=True,
            dpi_teslim=[300, 300], dpi_ana=[300, 300], halka=0.05, halka_esik=0.10)
KAPI = {**{a: dict(PASS=True) for a in "abcdehi"}, "g": dict(G_OK), "PASS": True}
KESIT = dict(kok="x", girdi=dict(PASS=True), teslim=dict(PASS=True, boyut=[2400, 3000]), kesit=dict(PASS=True),
             kirmizi_nokta=dict(PASS=True, **{s: dict(piksel=0, kutu=None) for s in ("sol", "sag", "ust", "alt")}),
             onizleme=dict(PASS=True, var=True, musteri_oran_ayni=True, musteri_uzun_kenar=2000, musteri_icerik_fark=1.0, musteri_PASS=True),
             uretim_kapilari={**{a: True for a in "abcdeghi"}, "kapi_bu_dosyanin": True, "kosu_ayni": True, "PASS": True}, PASS=True)
HALKA = [dict(tur="baski", PASS=True), dict(tur="onizleme", PASS=True)]


def durum(kapi_fail=(), g=None, kapi_ek=None, kesit_deg=None, halka=None):
    """Temiz kume uzerinde bozulma; tutarli PASS alanlari ve cikis kodlari."""
    k, e, h = copy.deepcopy(KAPI), copy.deepcopy(KESIT), copy.deepcopy(HALKA if halka is None else halka)
    for a in kapi_fail:
        k[a] = dict(PASS=False, **({"sebep": "PNG yok"} if a == "a_sebep" else {}))
    if "a_sebep" in kapi_fail:
        k.pop("a_sebep"); k["a"] = dict(PASS=False, sebep="PNG yok")
    if "j_sebep" in kapi_fail:                                       # 19 Ara inceleme D1: j (doku, DOKU_ESLE=1) olculemedi -> ENGEL
        k.pop("j_sebep"); k["j"] = dict(PASS=False, ogeler={"isim1": dict(olculemedi=True)}, asim={}, sebep="olculemedi: isim1")
    if g:
        k["g"].update(g)
    if kapi_ek:
        k.update(copy.deepcopy(kapi_ek))
    k["PASS"] = all(v.get("PASS") for v in k.values() if isinstance(v, dict))
    for a, v in k.items():
        if isinstance(v, dict):
            e["uretim_kapilari"][a] = bool(v.get("PASS"))
    e["uretim_kapilari"]["PASS"] = k["PASS"]
    for yol, deger in (kesit_deg or {}).items():
        hedef = e
        for p in yol[:-1]:
            hedef = hedef[p]
        hedef[yol[-1]] = deger
    e["PASS"] = all(isinstance(e[a], dict) and e[a].get("PASS") for a in ("girdi", "teslim", "kesit", "kirmizi_nokta", "uretim_kapilari", "onizleme"))
    rc = dict(kapi=0 if k["PASS"] else 1, kesit=0 if e["PASS"] else 1, halka=sum(0 if x.get("PASS") else 1 for x in h))
    return k, e, h, rc


KIRMIZI = dict(PASS=False, ust=dict(piksel=0), alt=dict(piksel=0), sol=dict(piksel=0), sag=dict(piksel=0), tum_goruntu_ton_kutu=[2200, 100, 2210, 110],
               ton_kume_buyuk=1)
ENGEL_VAKA = {
    "kapi c": durum(kapi_fail="c"), "kapi d": durum(kapi_fail="d"), "kapi h": durum(kapi_fail="h"),
    "kapi g dosya bayt": durum(g=dict(PASS=False, bayt=25_000_000)), "kapi g dpi": durum(g=dict(PASS=False, dpi_teslim=[72, 72])),
    "kapi g 4:4:4": durum(g=dict(PASS=False, ornekleme_444=False)), "kapi g piksel": durum(g=dict(PASS=False, boyut=[2399, 3000])),
    "kapi g hata (dosya yok)": durum(g=dict(PASS=False, hata="teslim dosyasi yok")),
    "kapi g halka olculemedi": durum(g=dict(PASS=False, halka=None)),
    "kapi f (siniflanmamis)": durum(kapi_ek={"f": dict(PASS=False)}), "PW L leke": durum(kapi_ek={"L": dict(PASS=False)}),
    "PW K kesik uc": durum(kapi_ek={"K": dict(PASS=False)}), "bilinmeyen kapi": durum(kapi_ek={"z": dict(PASS=False)}),
    "kapi a sebep (olculemedi)": durum(kapi_fail=("a_sebep",)),
    "kapi j sebep (doku olculemedi)": durum(kapi_fail=("j_sebep",)),
    "kapi j sebep + olcu hatasi": durum(kapi_ek={"j": dict(PASS=False, ogeler={}, hata="KeyError", sebep="olcu hatasi: KeyError")}),
    "kapi j yerel leke (engel)": durum(kapi_ek={"j": dict(PASS=False, ogeler={"isim1": dict(yerel=dict(max6=9.0))}, asim={"isim1": ["yerel_leke"]},
                                                         engel=["yerel_leke: isim1"])}),
    "girdi": durum(kesit_deg={("girdi", "PASS"): False}), "teslim": durum(kesit_deg={("teslim", "PASS"): False}),
    "1:1 kesit": durum(kesit_deg={("kesit", "PASS"): False}),
    "kapi bu dosyanin degil": durum(kesit_deg={("uretim_kapilari", "kapi_bu_dosyanin"): False, ("uretim_kapilari", "PASS"): False}),
    "kosu ayni degil": durum(kesit_deg={("uretim_kapilari", "kosu_ayni"): False, ("uretim_kapilari", "PASS"): False}),
    "kirmizi olculemedi (hata)": durum(kesit_deg={("kirmizi_nokta",): dict(PASS=False, hata="teslim dosyasi yok")}),
    "onizleme dosyasi yok": durum(kesit_deg={("onizleme", "PASS"): False, ("onizleme", "var"): False}),
    "onizleme boyu": durum(kesit_deg={("onizleme", "PASS"): False, ("onizleme", "musteri_uzun_kenar"): 1999}),
    "halka JSON yok": (*durum(halka=[dict(tur="baski", PASS=True)])[:3], dict(kapi=0, kesit=0, halka=1)),   # gercekte halka_kapi cokmesi (cikis != 0)
    "halka hata": durum(halka=[dict(tur="baski", PASS=False, hata="kaynak boyutu farkli"), dict(tur="onizleme", PASS=True)]),
    "kapi g dosya + i birlikte": durum(kapi_fail="i", g=dict(PASS=False, bayt=25_000_000)),
}
UYARI_VAKA = {
    "kirmizi_nokta": durum(kesit_deg={("kirmizi_nokta",): KIRMIZI}),
    "kapi a": durum(kapi_fail="a"), "kapi b": durum(kapi_fail="b"), "kapi e": durum(kapi_fail="e"), "kapi i": durum(kapi_fail="i"),
    "kapi j (doku esik asimi, olculdu)": durum(kapi_ek={"j": dict(PASS=False, ogeler={"isim1": dict(dP50=5.0)}, asim={"isim1": ["dP50"]})}),
    "kapi j kaydirma asimi (UYARI)": durum(kapi_ek={"j": dict(PASS=False, ogeler={"isim1": dict(kaydirma_dE00=9.0)}, asim={"isim1": ["kaydirma"]})}),
    "kapi g halka": durum(g=dict(PASS=False, halka=0.2)),
    "halka baski": durum(halka=[dict(tur="baski", PASS=False), dict(tur="onizleme", PASS=True)]),
    "halka onizleme": durum(halka=[dict(tur="baski", PASS=True), dict(tur="onizleme", PASS=False)]),
    "onizleme icerik farki": durum(kesit_deg={("onizleme", "PASS"): False, ("onizleme", "musteri_icerik_fark"): 6.0}),
    "olay 47625555981 (i + kirmizi)": durum(kapi_fail="i", kesit_deg={("kirmizi_nokta",): KIRMIZI}),
}


def kos(td, ad, k, e, h, rc, ek=(), bicim=None):
    t = Path(td) / re.sub(r"\W+", "_", ad); t.mkdir()
    json.dump(k, open(t / "KAPI.json", "w")); json.dump(e, open(t / "KESIT.json", "w"))
    hl = []
    for x in h:
        p = t / f"HALKA_KAPI_{x['tur']}.json"; json.dump(x, open(p, "w")); hl += ["--halka", str(p)]
    a = ["--kapi", str(t / "KAPI.json"), "--kesit", str(t / "KESIT.json"), "--halka-bekle", *hl,
         "--rc", f"kapi={rc['kapi']}", "--rc", f"kesit={rc['kesit']}", "--rc", f"halka={rc['halka']}", "--uyari-txt", str(t / "UYARI.txt"), *ek]
    r = subprocess.run([sys.executable, "-I", str(KOK / "scripts/siparis_onizle/kapi_sinif.py"), *a], capture_output=True, text=True, timeout=60)
    u = t / "UYARI.txt"
    return r.returncode, (u.read_text(encoding="utf-8") if u.exists() else None), r.stdout + r.stderr


def birim(mod=None):
    """A testleri; mod verilirse (mutasyon) bellekte siniflanir, FAIL sayisi doner."""
    if mod is not None:
        hata = 0
        for vk, (k, e, h, rc) in ENGEL_VAKA.items():
            en, uy, _ = mod.sinifla(k, e, h, True, False, rc); hata += not en
        for vk, (k, e, h, rc) in UYARI_VAKA.items():
            en, uy, _ = mod.sinifla(k, e, h, True, False, rc); hata += bool(en) or not uy
        return hata
    with tempfile.TemporaryDirectory() as td:
        k, e, h, rc = durum()
        c, u, log = kos(td, "temiz", k, e, h, rc)
        kontrol("A temiz -> cikis 0, UYARI.txt yok", c == 0 and u is None, log)
        for vk, (k, e, h, rc) in ENGEL_VAKA.items():
            c, u, log = kos(td, "E " + vk, k, e, h, rc)
            kontrol(f"A ENGEL {vk} -> cikis 1, UYARI.txt yok", c == 1 and u is None, log)
        for vk, (k, e, h, rc) in UYARI_VAKA.items():
            c, u, log = kos(td, "U " + vk, k, e, h, rc)
            kontrol(f"A UYARI {vk} -> cikis 10 + Turkce UYARI.txt", c == 10 and u is not None and "olabilir" in u and "Kontrol: " in u, log)
        c, u, _ = kos(td, "U kirmizi konum", *UYARI_VAKA["kirmizi_nokta"])
        kontrol("A kirmizi konum: 'Ust sag bolgede ... kirmizimsi leke'", u is not None and "Ust sag bolgede cok kucuk kirmizimsi leke" in u, u)
        k, e, h, rc = UYARI_VAKA["halka baski"]
        c, u, log = kos(td, "atla", k, e, h, rc, ek=("--halka-atla",))
        kontrol("A HALKA_KAPI_ATLA: halka FAIL sayilmaz -> TEMIZ", c == 0 and u is None, log)
        k, e, h, rc = durum(kapi_fail="c"); h = [dict(tur="baski", PASS=False), dict(tur="onizleme", PASS=True)]
        c, u, log = kos(td, "atla engel", k, e, h, rc, ek=("--halka-atla",))
        kontrol("A HALKA_KAPI_ATLA ENGEL'i gecirmez (c FAIL)", c == 1, log)
        k, e, h, rc = durum(); rc["kapi"] = 2
        c, u, log = kos(td, "cokme", k, e, h, rc)
        kontrol("A cikis kodu 2 (cokme) -> ENGEL", c == 1, log)
        k, e, h, rc = durum(); rc["kapi"] = 1
        c, u, log = kos(td, "celiski", k, e, h, rc)
        kontrol("A cikis 1 ama KAPI PASS (celiski) -> ENGEL", c == 1, log)
        t = Path(td) / "yok"; t.mkdir()
        r = subprocess.run([sys.executable, "-I", str(KOK / "scripts/siparis_onizle/kapi_sinif.py"), "--kapi", str(t / "YOK.json"),
                            "--kesit", str(t / "YOK2.json"), "--uyari-txt", str(t / "UYARI.txt")], capture_output=True, text=True)
        kontrol("A KAPI.json / KESIT yok -> ENGEL", r.returncode == 1 and not (t / "UYARI.txt").exists(), r.stdout)
        (t / "UYARI.txt").write_text("eski"); json.dump(KAPI, open(t / "K.json", "w"))
        k, e, h, rc = ENGEL_VAKA["kapi c"]; json.dump(k, open(t / "K.json", "w")); json.dump(e, open(t / "E.json", "w"))
        r = subprocess.run([sys.executable, "-I", str(KOK / "scripts/siparis_onizle/kapi_sinif.py"), "--kapi", str(t / "K.json"),
                            "--kesit", str(t / "E.json"), "--uyari-txt", str(t / "UYARI.txt")], capture_output=True, text=True)
        kontrol("A ENGEL eski UYARI.txt'yi siler", r.returncode == 1 and not (t / "UYARI.txt").exists(), r.stdout)
        # dbpw bicimi (siparis-giris yeni yol): renk -> olcu -> harf kapilari + L / K
        def dbpw(fail=None, ust=None):
            o = {**{a: dict(PASS=True) for a in "bcdehi"}, "g": dict(G_OK)}
            r_ = {"8x10": o, "L": dict(PASS=True), "K": dict(PASS=True), "N": dict(not_="bilgi")}
            if fail in o: o[fail] = dict(PASS=False)
            if fail in ("L", "K"): r_[fail] = dict(PASS=False)
            o["PASS"] = fail not in o; r_["PASS"] = fail is None
            return {"PURE_WHITE": r_, "PASS": fail is None} if ust is None else ust
        for f, bek in (("i", 10), ("b", 10), ("L", 1), ("K", 1), ("c", 1), ("d", 1), (None, 0)):
            json.dump(dbpw(f), open(t / "D.json", "w"))
            r = subprocess.run([sys.executable, "-I", str(KOK / "scripts/siparis_onizle/kapi_sinif.py"), "--kapi", str(t / "D.json"), "--bicim", "dbpw",
                                "--renk", "PURE_WHITE", "--olcu", "8x10", "--rc", f"kapi={0 if f is None else 1}"], capture_output=True, text=True)
            kontrol(f"A dbpw {f} FAIL -> cikis {bek}", r.returncode == bek, r.stdout + r.stderr)
        # 18 Ara B2: PW hattinda j (DOKU_ESLE=1, kapi_db_pw -> siparis_kapi) harf kapisi olarak gelir: olculdu + esik asimi UYARI (10),
        # olculemedi (sebep: kaynak sayfa yok, oge yok, olcu cokmesi) ENGEL (1); j PASS cikis 0.
        for ad_, jv, bek in (("j esik asimi", dict(PASS=False, asim={"isim1": ["leke_orani"]}), 10),
                             ("j sebep", dict(PASS=False, sebep="olcu hatasi: FileNotFoundError", asim={}), 1),
                             ("j yerel leke", dict(PASS=False, asim={"isim1": ["yerel_leke"]}, engel=["yerel_leke: isim1"]), 1),
                             ("j PASS", dict(PASS=True, asim={}), 0)):
            d_ = dbpw(); d_["PURE_WHITE"]["8x10"]["j"] = jv
            d_["PURE_WHITE"]["8x10"]["PASS"] = d_["PURE_WHITE"]["PASS"] = d_["PASS"] = bool(jv["PASS"])
            json.dump(d_, open(t / "D.json", "w"))
            r = subprocess.run([sys.executable, "-I", str(KOK / "scripts/siparis_onizle/kapi_sinif.py"), "--kapi", str(t / "D.json"), "--bicim", "dbpw",
                                "--renk", "PURE_WHITE", "--olcu", "8x10", "--rc", f"kapi={0 if jv['PASS'] else 1}"], capture_output=True, text=True)
            kontrol(f"A dbpw {ad_} -> cikis {bek}", r.returncode == bek, r.stdout + r.stderr)
        json.dump(dbpw(), open(t / "D.json", "w"))
        r = subprocess.run([sys.executable, "-I", str(KOK / "scripts/siparis_onizle/kapi_sinif.py"), "--kapi", str(t / "D.json"), "--bicim", "dbpw",
                            "--renk", "DEEP_BLACK", "--olcu", "8x10", "--rc", "kapi=1"], capture_output=True, text=True)
        kontrol("A dbpw renk yok -> ENGEL", r.returncode == 1, r.stdout)
    return None


# --- B) siparis-yardimci kabugu ---
SAHTE_RCLONE = """import sys, os, shutil, filecmp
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
SAHTE_JQ = """import sys, json
a = [x for x in sys.argv[1:] if not x.startswith('-')]
assert a[0] == '.inputs.receipt // empty', a
v = json.load(open(a[1])).get('inputs', {}).get('receipt')
print(v if v else '')
"""


def arac(b, ad, govde):
    (b / f"{ad}.py").write_text(govde)
    (b / ad).write_text(f'#!/usr/bin/env bash\nexec "{PY}" -I "{(b / ad).as_posix()}.py" "$@"\n'); os.chmod(b / ad, 0o755)


def ortam(t):
    b = t / "bin"; b.mkdir(exist_ok=True)
    arac(b, "rclone", SAHTE_RCLONE); arac(b, "jq", SAHTE_JQ)
    yol = os.environ["PATH"]
    return {"PATH": f"{b.as_posix()}:{yol}", "SAHTE_DRIVE": str(t / "drive"), "GITHUB_RUN_ID": "777", "PYTHONPATH": "", **{k: os.environ[k] for k in ("SYSTEMROOT", "SYSTEMDRIVE", "TEMP", "TMP") if k in os.environ}}


def tmp_cevir(metin, t):
    return (metin.replace("/tmp/vo/bin/python", "@PY@").replace("python3 ops/scripts/", "@PY@ scripts/").replace("python3 ", "@PY@ ")
            .replace("/tmp/", t.as_posix() + "/").replace("@PY@", f'"{PY}"'))


YML = yaml.safe_load(open(KOK / ".github/workflows/siparis-yardimci.yml", encoding="utf-8"))
ADIMLAR = YML["jobs"]["siparis_v2"]["steps"]
KAPILAR = next(x["run"] for x in ADIMLAR if x.get("name") == "Kapilar")
YAZ = next(x["run"] for x in ADIMLAR if x.get("name") == "Gizli V2 klasorune yaz + dogrula")
BAS = KAPILAR.index("# 6 Ara (Serdar, KARARLAR_20261206_93): kapi SINIFI")
SON = KAPILAR.index('echo "TUM_RC=$TR" >> "$GITHUB_ENV"') + len('echo "TUM_RC=$TR" >> "$GITHUB_ENV"')
SINIF_PARCA = "set -uo pipefail\n" + KAPILAR[BAS:SON]


def v2_kabuk(td, ad, k, e, h, rc, kusur="", atla="", fmt="Digital File"):
    t = Path(td) / re.sub(r"\W+", "_", ad); t.mkdir()
    for d in ("is", "out", "drive"):
        (t / d).mkdir()
    env = ortam(t)
    kok = "AstroLoveArt_Aquarius_Pisces_Midnight_Blue"
    for f in (f"is/{kok}_8x10.jpg", f"is/{kok}_8x10_Preview.jpg", "is/siparis.json", f"out/KESIT_1x1_{kok}_8x10.jpg", "out/KONTROL_x.jpg", "is/SURE.json"):
        (t / f).write_bytes(b"x" * 10)
    json.dump(k, open(t / "is/KAPI.json", "w")); json.dump(e, open(t / "out/KESIT_OZET.json", "w"))
    for x in h:
        json.dump(x, open(t / f"out/HALKA_KAPI_{kok}_{x['tur']}.json", "w"))
    ge = t / "github_env"; ge.write_text("")
    ev = t / "event.json"; ev.write_text(json.dumps({"inputs": {"receipt": "900000001"}}))
    hrc = 1 if rc["halka"] and atla != "1" else 0
    e1 = {**env, "GITHUB_ENV": str(ge), "RENK": "MIDNIGHT_BLUE", "KRC": str(rc["kapi"]), "ERC": str(rc["kesit"]), "HRC": str(hrc), "PRC": "0",
          "HALKA_KAPI_ATLA": atla, "KUSUR": kusur}
    (t / "s1.sh").write_text(tmp_cevir(SINIF_PARCA, t), newline="\n")                # betik dosyadan (uzun -c argumani Windows'ta bozulabiliyor)
    r1 = subprocess.run(["bash", (t / "s1.sh").as_posix()], capture_output=True, text=True, env=e1, timeout=60, cwd=KOK)
    g = dict(x.split("=", 1) for x in ge.read_text().split("\n") if "=" in x)
    e2 = {**env, "GITHUB_EVENT_PATH": str(ev), "TUM_RC": g.get("TUM_RC", ""), "KAPI_SINIF": g.get("KAPI_SINIF", ""), "FMT": fmt, "HALKA_RC": "00",
          "OLCU": "8x10", "RENK": "MIDNIGHT_BLUE", "KUSUR": kusur}
    (t / "s2.sh").write_text(tmp_cevir(YAZ, t), newline="\n")
    r2 = subprocess.run(["bash", "-e", (t / "s2.sh").as_posix()], capture_output=True, text=True, env=e2, timeout=60, cwd=KOK)   # is akisi kabugu bash -e
    hedef = t / "drive/ASTROLOVE/SIPARIS/900000001/V2_777"
    ls = sorted(os.listdir(hedef)) if hedef.exists() else []
    u = (hedef / "UYARI.txt").read_text(encoding="utf-8") if (hedef / "UYARI.txt").exists() else None
    return r2.returncode, ls, u, g, r1.stdout + r1.stderr + r2.stdout + r2.stderr


def kabuk_testleri():
    musteri = lambda ls: [x for x in ls if x.startswith("AstroLoveArt_")]   # noqa: E731
    with tempfile.TemporaryDirectory() as td:
        c, ls, u, g, log = v2_kabuk(td, "temiz", *durum())
        kontrol("B v2 temiz -> musteri dosyalari, UYARI.txt yok, cikis 0", c == 0 and len(musteri(ls)) == 2 and u is None and g.get("KAPI_SINIF") == "TEMIZ", f"{c} {ls} {g} {log}")
        for vk, vaka in ENGEL_VAKA.items():
            c, ls, u, g, log = v2_kabuk(td, "E " + vk, *vaka)
            kontrol(f"B v2 ENGEL {vk} -> musteri dosyasi YOK, UYARI.txt yok, cikis 1", c == 1 and not musteri(ls) and u is None
                    and g.get("KAPI_SINIF") == "ENGEL", f"{c} {ls} {g} {log}")
        for vk, vaka in UYARI_VAKA.items():
            c, ls, u, g, log = v2_kabuk(td, "U " + vk, *vaka)
            kontrol(f"B v2 UYARI {vk} -> musteri dosyalari + UYARI.txt, cikis 0", c == 0 and len(musteri(ls)) == 2 and u is not None
                    and "siparis.json" in ls and g.get("TUM_RC") == "0", f"{c} {ls} {g} {log}")
        c, ls, u, g, log = v2_kabuk(td, "kusur", *UYARI_VAKA["kapi i"], kusur="A2")
        kontrol("B v2 kusur kosusu: UYARI da FAIL (katalog kapilari kanitlamaya devam), goruntu yok", c == 1 and not musteri(ls) and u is None, f"{c} {ls} {log}")
        c, ls, u, g, log = v2_kabuk(td, "atla", *UYARI_VAKA["halka baski"], atla="1")
        kontrol("B v2 HALKA_KAPI_ATLA=1 + halka FAIL -> bugunku gibi temiz teslim (UYARI.txt yok)", c == 0 and len(musteri(ls)) == 2 and u is None, f"{c} {ls} {g} {log}")
        k, e, h, rc = durum(kapi_fail="a"); k["a"].update(ana_ort=0.51, ana_p999=5, dis_ort=0.1, dis_p999=5, kume_px=1, kume_esik=10)
        c, ls, u, g, log = v2_kabuk(td, "noname", k, e, h, rc, fmt="Digital, No Names")
        kontrol("B v2 No Names yalniz kapi a -> artik UYARI ile normal teslim (YALNIZ_KONTROL yolu ENGEL'de korunur)",
                c == 0 and len(musteri(ls)) == 2 and u is not None, f"{c} {ls} {log}")
        k, e, h, rc = durum(kapi_fail="a"); k["a"].update(ana_ort=0.51, ana_p999=5, dis_ort=0.1, dis_p999=5, kume_px=1, kume_esik=10)
        c, ls, u, g, log = v2_kabuk(td, "noname kusur", k, e, h, rc, fmt="Digital, No Names", kusur="A2")
        kontrol("B v2 YALNIZ_KONTROL yolu (TUM_RC != 0) hala calisiyor: kusur kosusunda YALNIZ_KONTROL_ adlari, cikis 1",
                c == 1 and not musteri(ls) and "KUSUR_YAZILMAYAN.json" in ls, f"{c} {ls} {log}")


# --- C) siparis-giris yeni yol ---
YG = yaml.safe_load(open(KOK / ".github/workflows/siparis-giris.yml", encoding="utf-8"))
GK = next(x["run"] for j in YG["jobs"].values() for x in j.get("steps", []) if x.get("name") == "Kapilar" and "kapi_sinif.py" in x.get("run", ""))
G_PARCA = "set +e\n" + GK[GK.index("KRC=$?; SINIF=\"\"") + len("KRC=$?; SINIF=\"\""):GK.index('echo "KAPI_RC=$KRC" >> "$GITHUB_ENV"') + len('echo "KAPI_RC=$KRC" >> "$GITHUB_ENV"')]


def giris_testleri():
    with tempfile.TemporaryDirectory() as td:
        for f, renk, bek_rc, bek_s, uy in (("i", "PURE_WHITE", "0", "UYARI", True), ("e", "DEEP_BLACK", "0", "UYARI", True), ("c", "PURE_WHITE", "1", "ENGEL", False),
                                          ("L", "DEEP_BLACK", "1", "ENGEL", False), (None, "PURE_WHITE", "0", "", False)):
            t = Path(td) / f"g_{f}_{renk}"; (t / "is").mkdir(parents=True)
            o = {**{a: dict(PASS=True) for a in "bcdehi"}, "g": dict(G_OK)}; r_ = {"8x10": o, "L": dict(PASS=True), "K": dict(PASS=True)}
            if f in o: o[f] = dict(PASS=False)
            if f in ("L", "K"): r_[f] = dict(PASS=False)
            o["PASS"] = f not in o; r_["PASS"] = f is None
            json.dump({renk: r_, "PASS": f is None}, open(t / "is/KAPI.json", "w"))
            ge = t / "ge"; ge.write_text("")
            env = {**ortam(t), "GITHUB_ENV": str(ge), "RENK": renk, "OLCU": "8x10", "KRC": "0" if f is None else "1"}
            (t / "g.sh").write_text(tmp_cevir(G_PARCA, t), newline="\n")
            r = subprocess.run(["bash", (t / "g.sh").as_posix()], capture_output=True, text=True, env=env, timeout=60, cwd=KOK)
            g = dict(x.split("=", 1) for x in ge.read_text().split("\n") if "=" in x)
            kontrol(f"C giris yeni {renk} {f} FAIL -> KAPI_RC {bek_rc}, sinif '{bek_s}', UYARI.txt {uy}",
                    g.get("KAPI_RC") == bek_rc and g.get("KAPI_SINIF") == bek_s and (t / "is/UYARI.txt").exists() == uy, f"{g} {r.stdout} {r.stderr}")
    DY = next(x["run"] for j in YG["jobs"].values() for x in j.get("steps", []) if x.get("name") == "Drive'a yaz" and "UYARI.txt" in x.get("run", ""))
    kontrol("C giris Drive'a yaz: UYARI.txt yalniz G=1 ve KAPI_SINIF UYARI iken yuklenir",
            '[ "$G" = "1" ] && [ "${KAPI_SINIF:-}" = "UYARI" ]' in DY and '--include "UYARI.txt"' in DY, DY[-400:])
    SN = next(x["run"] for j in YG["jobs"].values() for x in j.get("steps", []) if x.get("name") == "Sonuc")
    kontrol("C giris Sonuc adimi KAPI_RC'ye bakar (UYARI = 0 -> yesil)", "KAPI_RC" in SN, SN)


# --- D) bekle.py ---
def bekle_testleri():
    B = yukle(KOK / "scripts/siparis_otomatik/bekle.py", "bekle")
    yaz = []
    B.csv_satir_ekle = lambda uzak, baslik, satir, tmp: yaz.append((uzak, satir)) or True
    B.durum_yaz = lambda *a, **k: True
    now = time.time()
    e = dict(YOL="siparis_v2", ALT="", R="900000001", T0=str(now - 10), OLCU="8x10", GITHUB_RUN_ID="100", ETIKET="TEST 1", RENK="MIDNIGHT_BLUE",
             TESLIM="dijital", URUN="poster", CIFT="AQUARIUS_PISCES", IZ="", AZAMI_DK="1", ARALIK_SN="0")
    ts = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(now))
    tes = dict(Name="AstroLoveArt_Aquarius_Pisces_Midnight_Blue_8x10.jpg", Size=1000, ID="abc", ModTime=ts)
    eski = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(now - 3600))
    for uy, conc, bek_s, bek_c in ((True, "success", "UYARI", 0), (False, "success", "PASS", 0), (True, "failure", "FAIL", 1), ("eski", "success", "PASS", 0)):
        yaz.clear()                                                    # "eski": onceki kosunun UYARI.txt'si (giris klasoru ortak) sayilmaz
        liste = [tes] + ([dict(Name="UYARI.txt", Size=50, ID="u1", ModTime=eski if uy == "eski" else ts)] if uy else [])
        B.lsjson = lambda uzak, *ek, _l=liste: [dict(Name="V2_200", IsDir=True)] if "--dirs-only" in ek else _l
        B.kosu_durumu = lambda kid, _c=conc: ("completed", _c, "siparis-yardimci.yml", now)
        os.environ.pop("GITHUB_STEP_SUMMARY", None)
        c = B.bekle(dict(e))
        lk = [s for u, s in yaz if u == B.LINKLER]
        kontrol(f"D bekle: kosu {conc} + UYARI.txt {uy} -> sonuc {bek_s}, cikis {bek_c}, link {'var' if bek_c == 0 else 'yok'}",
                c == bek_c and lk and lk[0]["sonuc"].startswith(bek_s) and (bool(lk[0]["linkler"]) == (bek_c == 0)), f"{c} {lk}")


def _j_sebep_yok(f):
    """Mutasyon: kapi j'nin 'sebep' alani yok sayilir (j olculemedi -> UYARI; 19 Ara oncesi davranis)."""
    def g(kapi, *a, **k):
        kapi = copy.deepcopy(kapi)
        if isinstance(kapi, dict) and isinstance(kapi.get("j"), dict):
            kapi["j"].pop("sebep", None)
        return f(kapi, *a, **k)
    return g


def _j_engel_yok(f):
    """Mutasyon: kapi j'nin 'engel' alani (yerel leke) yok sayilir (yerel leke -> UYARI)."""
    def g(kapi, *a, **k):
        kapi = copy.deepcopy(kapi)
        if isinstance(kapi, dict) and isinstance(kapi.get("j"), dict):
            kapi["j"].pop("engel", None)
        return f(kapi, *a, **k)
    return g


def mutasyon_testleri():
    for ad, deg in (("c UYARI'ya", lambda m: (setattr(m, "ENGEL_KAPI", ("d", "h")), setattr(m, "UYARI_KAPI", ("a", "b", "c", "e", "i")))),
                    ("d UYARI'ya", lambda m: (setattr(m, "ENGEL_KAPI", ("c", "h")), setattr(m, "UYARI_KAPI", ("a", "b", "d", "e", "i")))),
                    ("i ENGEL'e", lambda m: (setattr(m, "ENGEL_KAPI", ("c", "d", "h", "i")), setattr(m, "UYARI_KAPI", ("a", "b", "e")))),
                    ("KESIT_OZET siniflamasi atlanir", lambda m: setattr(m, "_kesit", lambda *x: None)),
                    ("kirmizi_nokta ENGEL'e", lambda m: setattr(m, "UYARI_KAPI", ("a", "b", "e")) or setattr(m, "ENGEL_KAPI", ("c", "d", "h", "i"))),
                    ("j olculemedi UYARI'ya", lambda m: setattr(m, "sinifla", _j_sebep_yok(m.sinifla))),
                    ("j yerel leke UYARI'ya", lambda m: setattr(m, "sinifla", _j_engel_yok(m.sinifla))),
                    ("g halka ENGEL'e", lambda m: setattr(m, "g_bol", lambda g: (False, "yok") if g.get("PASS") is False else (True, "ok"))),
                    ("zorunlu kapi listesi bos", lambda m: setattr(m, "ZORUNLU_KAPI", ()))):
        m = yukle(KOK / "scripts/siparis_onizle/kapi_sinif.py", "kapi_sinif_mut"); deg(m)
        try:
            n = birim(m)
        except Exception:                                           # cokme de yakalanmis sayilir (is akisinda cokme = ENGEL)
            n = 1
        if ad == "zorunlu kapi listesi bos":                        # bu mutasyonu yakalayan vaka: kapi c hic yok
            k, e, h, rc = durum(); k.pop("c"); e["uretim_kapilari"].pop("c")
            n = int(not m.sinifla(k, e, h, True, False, rc)[0])
            k0 = S.sinifla(k, e, h, True, False, rc)[0]
            kontrol("E dogru kod: kapi c yok -> ENGEL", bool(k0), k0)
        kontrol(f"E mutasyon ({ad}) testlerce yakalanir", n > 0, n)
    kontrol("E dogru kod: A vakalarinda 0 hata", birim(S) == 0)


if __name__ == "__main__":
    birim()
    kabuk_testleri()
    giris_testleri()
    bekle_testleri()
    mutasyon_testleri()
    print(f"TOPLAM: {'FAIL ' + str(len(HATA)) if HATA else 'PASS'}")
    sys.exit(1 if HATA else 0)
