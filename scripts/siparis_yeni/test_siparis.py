#!/usr/bin/env python3
"""siparis.sh / giris.py / bitir.py testi (23 Ara 2026). Ag YOK: rclone sahte arac (yerel klasor), GitHub API kapali adres. Uretim (hat.sh) burada sahte:
gercek uretim test_hat.sh'ta (tasarim paketi ister). Her kural bilinen dogru + bilinen yanlis ornekle; sizinti (isim / mesaj / siparis no) her kosuda aranir."""
import csv
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

KOK = Path(__file__).resolve().parents[2]
HATA = []
R = "9000000777"
GIZLI = ("Testanna", "Testbora", "gizli mesaj", R)

RCLONE = r'''#!/usr/bin/env python3
import json, os, shutil, sys, time
from pathlib import Path
D = Path(os.environ["SAHTE_DRIVE"]); a = [x for x in sys.argv[1:] if not x.startswith("-")]
y = lambda p: D / p[7:] if p.startswith("gdrive:") else Path(p)
k = a[0]; s = y(a[1])
if os.environ.get("SAHTE_BOZ") and os.environ["SAHTE_BOZ"] in " ".join(sys.argv[1:]): sys.exit(1)
if k == "copyto":
    h = y(a[2])
    if not s.is_file(): sys.exit(3)
    h.parent.mkdir(parents=True, exist_ok=True); shutil.copy(s, h)
elif k == "cat":
    if not s.is_file(): sys.exit(3)
    sys.stdout.write(s.read_text())
elif k in ("lsf", "lsjson"):
    if not s.is_dir(): sys.exit(3)
    L = sorted(s.iterdir())
    if "--dirs-only" in sys.argv: L = [p for p in L if p.is_dir()]
    if "--files-only" in sys.argv: L = [p for p in L if p.is_file()]
    if k == "lsf": print("\n".join(p.name + "/" * p.is_dir() for p in L))
    else: print(json.dumps([dict(Name=p.name, IsDir=p.is_dir(), Size=p.stat().st_size, ID="ID_" + p.name, ModTime=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(p.stat().st_mtime))) for p in L]))
else: sys.exit(9)
'''
HAT = r'''#!/usr/bin/env bash
# sahte uretim: gercek girdi kapisi + hazir dosya
set -euo pipefail
S="$(cd "$(dirname "$0")" && pwd)"; mkdir -p "$2"
"$PY" "$S/girdi.py" "$1" "$2/istek.json" || { echo "::error title=GIRDI::belirsiz"; exit 2; }
[ -z "${HAT_BOZ:-}" ] || { echo "::error title=KAPI::sahte durus"; exit "$HAT_BOZ"; }
ad=$("$PY" -c 'import json,sys;sys.path.insert(0,sys.argv[2]);import girdi;i=json.load(open(sys.argv[1]));print(girdi.dosya_adi(i)+(".png" if i["teslim"]=="baski" else ".jpg"))' "$2/istek.json" "$S")
u="$SAHTE_DRIVE/${CIKTI_UZAK#gdrive:}"; mkdir -p "$u"
n=$("$PY" -c 'import json,sys;i=json.load(open(sys.argv[1]));print(i["dosya_sayisi"] if i.get("urun") else 0)' "$2/istek.json")
if [ "$n" != 0 ]; then for x in $(seq $((n - ${HAT_EKSIK:-0}))); do echo x > "$u/${ad%.*}_$x.jpg"; done; echo x > "$u/${ad%.*}_Preview.jpg"; echo '{}' > "$u/KAPI.json"; exit 0; fi
case "$ad" in *_5_Oran.jpg) for n in 1_KILAVUZ.pdf 2.zip 3.zip 4.zip 5.zip Preview.jpg; do echo x > "$u/AstroLoveArt_$n"; done; mv "$u/AstroLoveArt_Preview.jpg" "$u/AstroLoveArt_a_Preview.jpg"; echo '{}' > "$u/KAPI.json"; [ -z "${HAT_EKSIK:-}" ] || rm "$u/AstroLoveArt_5.zip"; exit 0;; esac
if [[ "$ad" == *Set_of_3* ]]; then for n in 1_Left 2_Center 3_Right; do echo x > "$u/${ad%.*}_$n.png"; done; elif [[ "$ad" == *Set_of_2* ]]; then for n in 1_Left 2_Right; do echo x > "$u/${ad%.*}_$n.png"; done; else echo x > "$u/$ad"; fi
echo x > "$u/${ad%.*}_Preview.jpg"; echo '{}' > "$u/KAPI.json"
'''


def t(ad, kosul, ek=""):
    print(("ok   " if kosul else "HATA ") + ad + ("" if kosul else f" [{str(ek)[-700:]}]"))
    if not kosul:
        HATA.append(ad)


def kur(acik, tek=False, ana=False, set3=False, dij=False, set2=False, hayvan=False, altin=False, dalt=False, **ozel):
    g = Path(tempfile.mkdtemp(prefix="yeni_t_"))
    k = g / "depo"
    for d in ("siparis_yeni", "siparis_otomatik", "siparis_onizle"):
        shutil.copytree(KOK / "scripts" / d, k / "scripts" / d, ignore=shutil.ignore_patterns("__pycache__"))
    (k / "data/pod").mkdir(parents=True)
    for f in ("pod78_ids.csv", "dijital78_ids.csv", "tek_burc12_ids.csv", "ana_ilan_ids.csv", "set_ilan_ids.csv", "hayvan_ilan_ids.csv", "ozel_dijital_ids.csv", "sahte_senaryo.json", "sahte_kusur.json"):
        shutil.copy(KOK / "data/pod" / f, k / "data/pod" / f)
    (k / "config").mkdir()
    (k / "config/siparis_yeni.json").write_text(json.dumps({"acik": acik, "tek_burc_acik": tek, "ana_ilan_acik": ana, "set3_acik": set3, "set2_acik": set2, "hayvan_acik": hayvan, "tek_burc_dijital_acik": dij, "cift_yeni_altin": altin, "cift_dijital_yeni_altin": dalt, **ozel}))
    (k / "scripts/siparis_yeni/hat.sh").write_text(HAT)
    (g / "bin").mkdir()
    (g / "bin/rclone").write_text(RCLONE)
    (g / "bin/rclone").chmod(0o755)
    (g / "bin/pdftoppm").write_text("#!/bin/bash\n"), (g / "bin/pdftoppm").chmod(0o755)      # poppler.sh gercek kurulum denemesin
    (g / "drive/ASTROLOVE/SIPARIS").mkdir(parents=True)
    (g / "drive/OFIS").mkdir()
    return g


NO = [700]


def kos(g, ek=None, **girdi):
    NO[0] += 1
    is_ = g / f"is{NO[0]}"
    (g / "olay.json").write_text(json.dumps({"inputs": girdi}))
    e = dict(PATH=f"{g / 'bin'}:{os.environ['PATH']}", HOME=str(g), SAHTE_DRIVE=str(g / "drive"), PY=sys.executable, GITHUB_RUN_ID=str(NO[0]), GITHUB_REPOSITORY="sahte/depo",
             GITHUB_API_URL="http://127.0.0.1:9", GH_TOKEN="x", SAHIP_BEKLE_SN="0", LISTE_BEKLE_SN="0", CSV_DOGRULA_SN="0", RUNNER_TEMP=str(g), PYTHONDONTWRITEBYTECODE="1", **{"SIPARIS_IZ_ANAHTARI": "test", **(ek or {})})
    r = subprocess.run(["bash", str(g / "depo/scripts/siparis_yeni/siparis.sh"), str(g / "olay.json"), str(is_)], env=e, capture_output=True, text=True, timeout=120)
    o = r.stdout + r.stderr
    acik_ = "\n".join(s for s in o.splitlines() if not s.startswith("::add-mask::"))
    if any(x.casefold() in acik_.casefold() for x in GIZLI):
        t("SIZINTI yok", False, acik_)
    for a in ("isim1", "isim2", "mesaj", "receipt"):                     # maske VAR mi (yoklugu sizinti testinde gorunmez)
        if girdi.get(a) and "\n" not in girdi[a] and "tek satir" not in o and f"::add-mask::{girdi[a]}\n" not in o:
            t(f"{a} maskelendi", False, "maske satiri yok")
    return r.returncode, o


def durum(g):
    f = list((g / "drive/ASTROLOVE/SIPARIS/OTOMATIK_DURUM").glob("*.json"))
    return json.loads(f[0].read_text()) if len(f) == 1 else {"durum": f"{len(f)} dosya"}


def okuma(g, no=R, isim="Testbora", renk="Emerald Night", teslim="dijital", kosu=55, kalem=1, cift="ARIES_LEO"):
    sys.path.insert(0, str(KOK / "scripts/siparis_yeni"))
    from sahte_siparis import kur as sahte
    k = sahte(cift, renk, "5x7", teslim, isim, "Testanna", "gizli mesaj")
    k["receipt_id"] = int(no)
    k["kalemler"] *= kalem
    d = g / f"drive/ASTROLOVE/SIPARIS/{R}/OKUMA_{kosu}"
    d.mkdir(parents=True, exist_ok=True)
    (d / "KISISEL.json").write_text(json.dumps(k))


FORM = dict(kaynak="degisken", receipt="", burc1="LEO", isim1="Testanna", burc2="ARIES", isim2="Testbora", mesaj="gizli mesaj", renk="Emerald Night", olcu="5x7", teslim="baski")
sip = lambda g: sorted(p.name for p in (g / f"drive/ASTROLOVE/SIPARIS/{R}").glob("YENI_*/*"))

# --- anahtar kapali
g = kur(False)
rc, o = kos(g, **FORM)
d = list((g / "drive/ASTROLOVE/TEMP").glob("YENI_TASARIM_DENEME_*/*"))
t("deneme (siparis no bos): anahtar kapaliyken uretir; durum / link yazilmaz", rc == 0 and len(d) == 3 and not (g / "drive/ASTROLOVE/SIPARIS/OTOMATIK_DURUM").exists()
  and not list((g / "drive/OFIS").iterdir()), o)
k = json.loads((g / f"is{NO[0]}/KISISEL.json").read_text())["kalemler"][0]["varyasyon"]
t("form: isim burcuyla birlikte alfabetik siraya gecer (Aries = Testbora solda)", [x["deger"] for x in k if x["ad"].startswith("Name Under")] == ["Testbora", "Testanna"], k)
rc, o = kos(g, **{**FORM, "isim1": "", "isim2": "", "mesaj": ""})
i = json.loads((g / f"is{NO[0]}/is/istek.json").read_text())
t("form: uc kutu bos -> klasik surum", rc == 0 and i["klasik"] and i["isim1"] == "ARIES", o)
rc, o = kos(g, **{**FORM, "burc1": "LEO", "burc2": "LEO", "isim1": "Testbora", "isim2": "Testanna"})
k = json.loads((g / f"is{NO[0]}/KISISEL.json").read_text())["kalemler"][0]["varyasyon"]
t("form: ayni burcta form sirasi kalir (1. isim solda)", [(x["ad"][-6:], x["deger"]) for x in k if x["ad"].startswith("Name Under")] == [("(Left)", "Testbora"), ("Right)", "Testanna")], k)
okuma(g)
rc, o = kos(g, kaynak="etsy", receipt=R)
t("anahtar kapali: gercek siparis (etsy) DURUR, dosya yok", rc == 1 and "BAGLI DEGIL" in o and not sip(g), o)
rc, o = kos(g, **{**FORM, "receipt": R})
t("anahtar kapali: gercek siparis (form) DURUR", rc == 1 and "BAGLI DEGIL" in o and not sip(g), o)
for ad, deg in (("satir sonu", {"mesaj": "gizli\nmesaj"}), ("satir ayirici", {"mesaj": "gizli\u2028mesaj"}), ("siparis no cok satir", {"receipt": "9\n0"}), ("teslim secilmedi", {"teslim": "-"}), ("renk secilmedi", {"renk": "-"}), ("siparis no rakam degil", {"receipt": "12a"}), ("kaynak bos", {"kaynak": ""})):
    rc, o = kos(g, **{**FORM, **deg})
    t(f"form hatali ({ad}) -> DURUR", rc == 1 and "title=GIRIS" in o, o)

for deg in ("false", "evet", 1, None):
    g = kur(deg)
    okuma(g)
    rc, o = kos(g, kaynak="etsy", receipt=R)
    t(f"anahtar bozuk ({deg!r}) -> gercek siparis DURUR", rc != 0 and not sip(g), o)

# --- anahtar acik
g = kur(True)
rc, o = kos(g, kaynak="etsy", receipt=R)
t("etsy: okuma yok -> DURUR, sahiplenme yok", rc == 1 and "okumasi yok" in o and not (g / "drive/ASTROLOVE/SIPARIS/OTOMATIK_DURUM").exists(), o)
okuma(g, no="9000000778")
rc, o = kos(g, kaynak="etsy", receipt=R)
t("etsy: okunan siparis baska -> DURUR", rc == 1 and "istenenle ayni degil" in o and not sip(g), o)
rc, o = kos(g, kaynak="etsy", receipt=R, isim1="Testanna")
t("etsy: forma isim yazilmis -> DURUR", rc == 1 and "doldurulmaz" in o, o)
okuma(g, kosu=9, isim="Eskiisim")                       # ayni siparisin eski okumasi: en yenisi (55) kullanilir
okuma(g)
rc, o = kos(g, ek={"SIPARIS_IZ_ANAHTARI": ""}, kaynak="etsy", receipt=R)
t("iz anahtari yok -> DURUR", rc == 1 and "SIPARIS_IZ_ANAHTARI yok" in o and not sip(g), o)
rc, o = kos(g, kaynak="etsy", receipt=R, burc1="-", teslim="baski")
t("etsy: iki okumadan en yenisi; isimler maskeli", json.loads((g / f"is{NO[0]}/is/istek.json").read_text())["isim1"] == "TESTBORA" and all(f"::add-mask::{x}\n" in o for x in GIZLI), o)
L = list(csv.DictReader(open(g / "drive/OFIS/SIPARIS_LINKLER.csv")))
t("etsy: gecerli siparis -> 3 dosya, durum tamam, tek link (onizleme ve rapor haric)", rc == 0 and len(sip(g)) == 3 and durum(g)["durum"] == "tamam" and len(L) == 1 and L[0]["sonuc"] == "PASS" and L[0]["etiket"] == R
  and L[0]["linkler"].count("https://") == 1 and L[0]["yol"] == "siparis_yeni" and L[0]["teslim"] == "dijital" and L[0]["renk"] == "EMERALD_NIGHT", o)
rc, o = kos(g, kaynak="etsy", receipt=R)
t("ayni siparis ikinci kez -> DURUR (cift uretim yok)", rc == 1 and "YENIDEN URETIM YOK" in o and len(sip(g)) == 3, o)
rc, o = kos(g, kaynak="etsy", receipt=R, yeniden_uret=True)
t("ayni siparis bilerek yeniden -> ayri klasor, eskisi durur", rc == 0 and len(sip(g)) == 6, o)
f = next((g / "drive/ASTROLOVE/SIPARIS/OTOMATIK_DURUM").glob("*.json"))
f.write_text(json.dumps(dict(durum="uretimde", kosu="1", deneme=1, zaman_epoch=0)))
rc, o = kos(g, kaynak="etsy", receipt=R, yeniden_uret=True)
t("baska kosu uretiyor olabilir -> bilerek yeniden de DURUR", rc == 1 and "BASKA KOSU" in o and len(sip(g)) == 6, o)
f.write_text("{bozuk")
rc, o = kos(g, kaynak="etsy", receipt=R)
t("durum dosyasi bozuk -> DURUR", rc == 1 and len(sip(g)) == 6, o)

g = kur(True)
okuma(g, renk="Champagne Ivory")
rc, o = kos(g, kaynak="etsy", receipt=R)
L = list(csv.DictReader(open(g / "drive/OFIS/SIPARIS_LINKLER.csv")))
t("eski renk adi -> belirsiz: dosya yok, neden gizli listede", rc == 1 and not sip(g) and durum(g)["durum"] == "belirsiz" and "GIRDI DUR RENK" in L[0]["sonuc"] and not L[0]["linkler"], (o, L))
rc, o = kos(g, **{**FORM, "receipt": R, "teslim": "dijital"})
t("eski renk adli siparisi form cozer -> dosya + link, ama secilen renge bakilsin: kontrol_et", rc == 0 and len(sip(g)) == 3 and durum(g)["durum"] == "kontrol_et" and "renk" in durum(g)["neden"], o)

g = kur(True)
rc, o = kos(g, **{**FORM, "receipt": R, "teslim": "dijital"})
t("form + siparis no: Etsy okumasi yok -> DURUR", rc == 1 and "okumasi yok" in o and not sip(g), o)
okuma(g)
for ad, deg in (("baska cift", {"burc1": "GEMINI"}), ("baski / dijital yanlis", {"teslim": "baski"})):
    rc, o = kos(g, **{**FORM, "receipt": R, "teslim": "dijital", **deg})
    t(f"form Etsy siparisine uymuyor ({ad}) -> DURUR, siparis kapanmaz", rc == 1 and "bu Etsy siparisinde yok" in o and not sip(g) and durum(g)["durum"] == "0 dosya", o)
okuma(g, kalem=2)
rc, o = kos(g, kaynak="etsy", receipt=R)
t("2 urunlu siparis -> belirsiz", rc == 1 and durum(g)["durum"] == "belirsiz" and not sip(g), o)
rc, o = kos(g, **{**FORM, "receipt": R, "teslim": "dijital"})
t("2 urunlu siparisin biri formla uretildi -> 'tamam' DEGIL, kontrol_et; link var", rc == 0 and len(sip(g)) == 3 and durum(g)["durum"] == "kontrol_et" and "2 urun var" in o
  and "https://" in list(csv.DictReader(open(g / "drive/OFIS/SIPARIS_LINKLER.csv")))[-1]["linkler"], o)
g = kur(True)
okuma(g)
rc, o = kos(g, ek={"HAT_BOZ": "3"}, kaynak="etsy", receipt=R)
d1 = durum(g)["durum"]
rc2, o2 = kos(g, kaynak="etsy", receipt=R)
t("Drive baglantisi koptu -> yarim, kosu kirmizi; ayni siparis yeniden baslatilinca uretir", rc == 1 and d1 == "yarim" and rc2 == 0 and durum(g)["durum"] == "tamam", o + o2)
rc, o = kos(g, **{**FORM, "receipt": R, "teslim": "dijital", "yeniden_uret": True})
rc2, o2 = kos(g, ek={"HAT_BOZ": "3"}, **{**FORM, "receipt": R, "teslim": "dijital", "isim1": "Testbora", "yeniden_uret": True})
d1, n = durum(g)["durum"], len(sip(g))
rc3, o3 = kos(g, kaynak="etsy", receipt=R)
rc4, o4 = kos(g, **{**FORM, "receipt": R, "teslim": "dijital", "isim1": "Testbora"})
t("formla duzeltilen siparis Drive'da koptu -> Etsy'deki ilk isimle URETILMEZ; ayni form yeniden uretir", rc == 0 and rc2 == 1 and d1 == "belirsiz" and rc3 == 1 and "YENIDEN URETIM YOK" in o3
  and rc4 == 0 and len(sip(g)) == n + 3 and durum(g)["durum"] == "kontrol_et", o2 + o3 + o4)
for ad, ok, ek, deg in (("adet 2", {}, 2, {}), ("boy farkli", {}, 1, {"olcu": "24x36"}), ("renk farkli", {}, 1, {"renk": "Pure White"}), ("eski renk adi, yanlis yeni renk", {"renk": "Champagne Ivory"}, 1, {"renk": "Deep Black"}), ("hicbir fark yok", {}, 1, {})):
    g = kur(True)
    okuma(g, **ok)
    f = g / f"drive/ASTROLOVE/SIPARIS/{R}/OKUMA_55/KISISEL.json"
    k = json.loads(f.read_text())
    k["kalemler"][0]["adet"] = ek
    f.write_text(json.dumps(k))
    rc, o = kos(g, **{**FORM, "receipt": R, "teslim": "dijital", **deg})
    ok = ad == "hicbir fark yok"
    t(f"form ({ad}) -> {'tamam' if ok else 'kontrol_et, link var'}", rc == 0 and len(sip(g)) == 3 and durum(g)["durum"] == ("tamam" if ok else "kontrol_et"), o)
    t(f"form ({ad}): neden gizli kayitta ve listede", ok or (durum(g)["neden"] and durum(g)["neden"] in list(csv.DictReader(open(g / "drive/OFIS/SIPARIS_LINKLER.csv")))[-1]["sonuc"]), durum(g))


def bozuk(**deg):
    """Etsy okumasi: alan adi -> deger (None: alan yok); adet ayri"""
    g = kur(True)
    okuma(g)
    f = g / f"drive/ASTROLOVE/SIPARIS/{R}/OKUMA_55/KISISEL.json"
    k = json.loads(f.read_text())
    x = k["kalemler"][0]
    if "adet" in deg:
        x["adet"] = deg.pop("adet")
    x["varyasyon"] = [dict(v, deger=deg.get(v["ad"], v["deger"])) for v in x["varyasyon"] if deg.get(v["ad"], "") is not None]
    f.write_text(json.dumps(k))
    return g


BOS = {"isim1": "", "isim2": "", "mesaj": ""}
UC = ("Left name", "Right name", "Your message")
D_FORM = {**FORM, "receipt": R, "teslim": "dijital"}
for ad, etsy, deg in (("ucu de dolu", {}, BOS), ("yalniz isim dolu", {"Your message": "", "Right name": None}, BOS), ("eski renk adi", {"Color": "Warm Parchment"}, BOS)):
    g = bozuk(**etsy)
    rc, o = kos(g, **{**D_FORM, **deg})
    t(f"form isimsiz, Etsy'de {ad} -> DURUR, siparis kapanmaz", rc == 1 and "forma da yaz" in o and not sip(g) and durum(g)["durum"] == "0 dosya", o)
for ad, etsy, deg, bek in (("ikisi de bos", dict.fromkeys(UC, ""), BOS, "tamam"), ("Etsy 'Not requested', form bos", dict.fromkeys(UC, "Not requested on this item."), BOS, "tamam"),
                           ("Etsy none / N/A / -, form bos", dict(zip(UC, ("none", "N/A", "-"))), BOS, "kontrol_et"), ("isimler ters burca yazilmis", {}, {"isim1": "Testbora", "isim2": "Testanna"}, "kontrol_et"),
                           ("mesaj farkli", {}, {"mesaj": "gizli mesaj 2"}, "kontrol_et"), ("isim yalniz buyuk harf / bosluk farkli", {"Left name": " TESTBORA "}, {}, "tamam"),
                           ("Etsy adedi okunamadi", {"adet": None}, {}, "kontrol_et"), ("Etsy adedi 0", {"adet": 0}, {}, "kontrol_et"), ("Etsy boyu okunamadi", {"Size": "5x7 in (unframed)"}, {}, "kontrol_et"),
                           ("Etsy boyu yok", {"Size": None}, {}, "kontrol_et"), ("Etsy rengi bilinmiyor", {"Color": "Rose Gold"}, {}, "kontrol_et"), ("Etsy mesaj kutusu yok", {"Your message": None}, {}, "kontrol_et")):
    g = bozuk(**etsy)
    rc, o = kos(g, **{**D_FORM, **deg})
    t(f"form ({ad}) -> {bek}", rc == 0 and len(sip(g)) == 3 and durum(g)["durum"] == bek and (bek == "tamam") == (durum(g)["neden"] == ""), (o, durum(g)))
g = kur(True)
okuma(g)
rc, o = kos(g, ek={"SAHTE_BOZ": f"lsjson gdrive:ASTROLOVE/SIPARIS/{R}/YENI_"}, kaynak="etsy", receipt=R)
t("dosyalar yazildi, son liste okunamadi -> fail DEGIL: kontrol_et, kosu kirmizi", rc == 3 and len(sip(g)) == 3 and durum(g)["durum"] == "kontrol_et" and "listelenemedi" in durum(g)["neden"], (o, durum(g)))
for ad, ek_, form in (("boy alani iki kez", {"ad": "Size", "deger": "5x7 in"}, {}), ("iki renk alani", {"ad": "Primary color", "deger": "Emerald Night"}, {}), ("isimsiz form, fazladan alan", {"ad": "Format", "deger": "Digital"}, BOS)):
    g = bozuk(**(dict.fromkeys(UC, "") if form else {}))
    f = g / f"drive/ASTROLOVE/SIPARIS/{R}/OKUMA_55/KISISEL.json"
    k = json.loads(f.read_text())
    k["kalemler"][0]["varyasyon"].append(ek_)
    f.write_text(json.dumps(k))
    rc, o = kos(g, **{**D_FORM, **form})
    t(f"form ({ad}) -> kontrol_et", rc == 0 and len(sip(g)) == 3 and durum(g)["durum"] == "kontrol_et", o)
g = kur(True)
okuma(g)
(g / "depo/scripts/siparis_yeni/hat.sh").write_text(HAT.replace('echo x > "$u/$ad"', 'truncate -s 21M "$u/$ad"'))
rc, o = kos(g, **{**D_FORM, "olcu": "A4"})
t("dosya siniri asildi + form farkli -> fail, iki neden de kayitta, link yok", rc == 1 and durum(g)["durum"] == "fail" and "boyut siniri" in durum(g)["neden"] and "boy Etsy" in durum(g)["neden"], (o, durum(g)))
g = kur(True)
okuma(g)
rc, o = kos(g, ek={"GITHUB_RUN_ATTEMPT": "2"}, kaynak="etsy", receipt=R)
t("GitHub Re-run -> DURUR, durum degismez", rc == 1 and "Re-run kullanilmaz" in o and not sip(g) and durum(g)["durum"] == "0 dosya", o)
g = kur(True)
okuma(g)
rc, o = kos(g, ek={"HAT_BOZ": "1"}, kaynak="etsy", receipt=R)
t("dosya kontrolu FAIL -> durum fail, kosu kirmizi, link yok", rc == 1 and durum(g)["durum"] == "fail" and not list(csv.DictReader(open(g / "drive/OFIS/SIPARIS_LINKLER.csv")))[0]["linkler"], o)
g = kur(True)
okuma(g)
rc, o = kos(g, ek={"SAHTE_BOZ": "SIPARIS_LINKLER.csv"}, kaynak="etsy", receipt=R)
t("link listesi yazilamadi -> kosu yesil BITMEZ", rc != 0, o)

# --- tek burc posteri
TEK = dict(kaynak="degisken", receipt="", burc1="SCORPIO", isim1="Testanna", burc2="-", isim2="", mesaj="gizli mesaj", renk="Emerald Night", olcu="5x7", teslim="baski")


def tek_okuma(g, ek=None, **deg):
    from sahte_siparis import kur as sahte
    k = sahte("SCORPIO", "Emerald Night", "5x7", "baski", "Testanna", "", "gizli mesaj")
    k.update(receipt_id=int(R), kaynak="etsy")
    x = k["kalemler"][0]
    x["varyasyon"] = [dict(v, deger=deg.get(v["ad"][:4], v["deger"])) for v in x["varyasyon"]] + (ek or [])
    f = g / f"drive/ASTROLOVE/SIPARIS/{R}/OKUMA_55/KISISEL.json"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(k))


g = kur(False)
rc, o = kos(g, **TEK)
d_ = list((g / "drive/ASTROLOVE/TEMP").glob("YENI_TASARIM_DENEME_*/*"))
t("tek burc denemesi: iki anahtar da kapaliyken uretir", rc == 0 and "AstroLoveArt_Scorpio_Emerald_Night_5x7.png" in [x.name for x in d_], o)
rc, o = kos(g, **{**TEK, **BOS})
t("tek burc formu bos -> burc adi (ilan yazisiz listesinde degil)", rc == 0 and json.loads((g / f"is{NO[0]}/is/istek.json").read_text())["isim1"] == "SCORPIO", o)
rc, o = kos(g, **{**TEK, "isim2": "Testbora"})
t("tek burc: 2. isim var, 2. burc yok -> DURUR", rc == 1 and "2. burc secilmedi" in o, o)
rc, o = kos(g, **{**TEK, "burc1": "-", "burc2": "LEO"})
t("tek burc: yalniz 2. burc -> DURUR", rc == 1 and "title=GIRIS" in o, o)
for kaynak in ({"kaynak": "etsy", "receipt": R}, {**TEK, "receipt": R}):
    g = kur(True)
    tek_okuma(g)
    rc, o = kos(g, **kaynak)
    t(f"cift anahtari acik, tek burc kapali ({kaynak['kaynak']}) -> uretilmez, belirsiz", rc == 1 and not sip(g) and durum(g)["durum"] == "belirsiz" and "TEK_BURC_KAPALI" in durum(g)["neden"], (o, durum(g)))
g = kur(False, True)
tek_okuma(g)
rc, o = kos(g, kaynak="etsy", receipt=R)
t("tek burc anahtari tek basina yetmez (ana anahtar kapali) -> DURUR", rc == 1 and "BAGLI DEGIL" in o and not sip(g), o)
for ad, oku_, form, bek in (("etsy", {}, None, "tamam"), ("form ayni", {}, {}, "tamam"), ("form isimsiz, Etsy'de isim var", {}, BOS, "kontrol_et"), ("form notu farkli", {}, {"mesaj": "gizli mesaj 2"}, "kontrol_et"),
                            ("Etsy'de iki renk farkli", {"Back": "Deep Black"}, {}, "kontrol_et"), ("Etsy'de ikisi de baska renk", {"Back": "Deep Black", "Prim": "Deep Black"}, {}, "kontrol_et"), ("ikisi de bos", {"Name": "", "Opti": ""}, BOS, "tamam")):
    g = kur(True, True)
    tek_okuma(g, **oku_)
    rc, o = kos(g, **({"kaynak": "etsy", "receipt": R} if form is None else {**TEK, "receipt": R, **form}))
    if form is None:                                                       # Etsy'den gelen isim ve not, formda hic yokken de maskelenir
        t("tek burc (etsy): isim, not, siparis no maskeli", all(f"::add-mask::{x}\n" in o for x in ("Testanna", "gizli mesaj", R)), o)
    t(f"tek burc, iki anahtar acik ({ad}) -> {bek}", rc == 0 and len(sip(g)) == 3 and durum(g)["durum"] == bek, (o, durum(g)))
g = kur(True, True)
tek_okuma(g, Back="Deep Black")
rc, o = kos(g, kaynak="etsy", receipt=R)
t("tek burc: Etsy'de iki renk farkli -> belirsiz", rc == 1 and durum(g)["durum"] == "belirsiz" and "RENK_IKI_YERDE_FARKLI" in durum(g)["neden"] and not sip(g), (o, durum(g)))
for ad, deg in (("baska burc", {"burc1": "LEO"}), ("cift formu", {"burc2": "LEO"})):
    rc, o = kos(g, **{**TEK, "receipt": R, **deg})
    t(f"tek burc: form siparise uymuyor ({ad}) -> DURUR", rc == 1 and "bu Etsy siparisinde yok" in o and not sip(g), o)

# --- tek burc DIJITAL paketi: 4 ZIP + kilavuz, boy secilmez
EKSIK5 = {"HAT_EKSIK": "1"}
DIJ = {**TEK, "teslim": "dijital", "olcu": "-"}


def dij_okuma(g, ek=None, **deg):
    from sahte_siparis import kur as sahte
    k = sahte("SCORPIO", "Emerald Night", "-", "dijital", "Testanna", "", "gizli mesaj")
    k.pop("kaynak")                                                        # gercek Etsy okumasinda bu alan yok
    k["receipt_id"] = int(R)
    x = k["kalemler"][0]
    x["varyasyon"] = [dict(v, deger=deg.get(v["ad"][:4], v["deger"])) for v in x["varyasyon"]] + (ek or [])
    f = g / f"drive/ASTROLOVE/SIPARIS/{R}/OKUMA_55/KISISEL.json"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(k))


g = kur(False)
rc, o = kos(g, **DIJ)
t("tek dijital denemesi: anahtar kapaliyken uretir", rc == 0 and json.loads((g / f"is{NO[0]}/is/istek.json").read_text())["altin"] == 2 and len(list((g / "drive/ASTROLOVE/TEMP").glob("YENI_TASARIM_DENEME_*/*.zip"))) == 4, o)
rc, o = kos(g, **{**DIJ, "olcu": "8x10"})
t("tek dijital formunda boy secilmis -> DURUR", rc == 1 and "boy secilmez" in o, o)
rc, o = kos(g, **{**DIJ, "burc2": "LEO", "isim2": "Testbora"})
t("cift dijital formunda boy yok -> DURUR", rc == 1 and "secilmedi" in o, o)
for kaynak in ({"kaynak": "etsy", "receipt": R}, {**DIJ, "receipt": R}):
    g = kur(True, True, True)
    dij_okuma(g)
    rc, o = kos(g, **kaynak)
    t(f"tek dijital anahtari kapali ({kaynak['kaynak']}) -> uretilmez", rc == 1 and not sip(g) and "TEK_BURC_DIJITAL_KAPALI" in durum(g)["neden"], (o, durum(g)))
for ad, oku_, form, bek in (("etsy", {}, None, "tamam"), ("form ayni", {}, {}, "tamam"), ("form renk farkli", {}, {"renk": "Deep Black"}, "kontrol_et"), ("form notu farkli", {}, {"mesaj": "gizli mesaj 2"}, "kontrol_et"),
                            ("Etsy'de isim bos, formda yazili", {"Name": ""}, {}, "kontrol_et"), ("ikisi de isimsiz: ikisinde de burc adi", {"Name": ""}, {"isim1": ""}, "tamam"), ("Etsy'de isim bos, formda burc adi", {"Name": ""}, {"isim1": "Scorpio"}, "tamam"), ("Etsy'de eski renk", {"Back": "Champagne Ivory"}, {}, "kontrol_et")):
    g = kur(True, dij=True)
    dij_okuma(g, **oku_)
    rc, o = kos(g, **({"kaynak": "etsy", "receipt": R} if form is None else {**DIJ, "receipt": R, **form}))
    L = list(csv.DictReader(open(g / "drive/OFIS/SIPARIS_LINKLER.csv", encoding="utf-8")))
    t(f"tek dijital acik ({ad}) -> {bek}, 5 link", rc == 0 and durum(g)["durum"] == bek and len(L) == 1 and len(L[0]["linkler"].split()) == 5 and "Preview" not in L[0]["linkler"], (o, durum(g), L))
g = kur(True, dij=True)
dij_okuma(g)
rc, o = kos(g, EKSIK5, kaynak="etsy", receipt=R)
t("tek dijital: listede 4 dosya -> tamam DEGIL, kontrol_et", rc != 0 and durum(g)["durum"] == "kontrol_et", (o, durum(g)))
g = kur(True, dij=True)
dij_okuma(g, Name="")
rc, o = kos(g, kaynak="etsy", receipt=R)
t("tek dijital: Etsy'de isim bos -> burc adi yazilir", rc == 0 and durum(g)["durum"] == "tamam" and json.loads((g / f"is{NO[0]}/is/istek.json").read_text())["isim1"] == "SCORPIO", (o, durum(g)))
g = kur(True, dij=True)
dij_okuma(g)
f_ = g / f"drive/ASTROLOVE/SIPARIS/{R}/OKUMA_55/KISISEL.json"
k_ = json.loads(f_.read_text())
k_["kalemler"][0]["varyasyon"] = [v for v in k_["kalemler"][0]["varyasyon"] if v["ad"][:4] != "Name"]
f_.write_text(json.dumps(k_))
rc, o = kos(g, kaynak="etsy", receipt=R)
t("tek dijital: Etsy isim kutusunu hic gondermedi -> insana sorulur", rc == 1 and not sip(g) and durum(g)["durum"] == "belirsiz" and "ISIM_YA_DA_NOT_ALANI_YOK" in durum(g)["neden"], (o, durum(g)))
for ad, deg in (("baska burc", {"burc1": "LEO"}), ("poster", {"teslim": "baski", "olcu": "5x7"})):
    rc, o = kos(g, **{**DIJ, "receipt": R, **deg})
    t(f"tek dijital: form siparise uymuyor ({ad}) -> DURUR", rc == 1 and "bu Etsy siparisinde yok" in o and not sip(g), o)

# --- ana ilan: iki burcu alici listeden secer
def ana_okuma(g, b1="Leo", b2="Aries", **deg):
    (g / "depo/data/pod/ana_ilan_ids.csv").write_text("listing_id,teslim\n111,baski\n")
    v = {"Color": "Emerald Night", "Size": "5x7", "1st person: zodiac sign": b1, "1st person: name": "Testanna", "2nd person: zodiac sign": b2, "2nd person: name": "Testbora", "Your message": "gizli mesaj", **deg}
    f = g / f"drive/ASTROLOVE/SIPARIS/{R}/OKUMA_55/KISISEL.json"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(dict(receipt_id=int(R), kaynak="etsy", kalemler=[dict(listing_id=111, sku=None, adet=1, varyasyon=[dict(ad=a, deger=d) for a, d in v.items()])])))


g = kur(True, True)
ana_okuma(g)
rc, o = kos(g, kaynak="etsy", receipt=R)
t("ana ilan anahtari kapali -> uretilmez, belirsiz", rc == 1 and not sip(g) and durum(g)["durum"] == "belirsiz" and "ANA_ILAN_KAPALI" in durum(g)["neden"], (o, durum(g)))
g = kur(True, ana=True)
ana_okuma(g)
rc, o = kos(g, kaynak="etsy", receipt=R)
t("ana ilan (etsy): isimler ve mesaj maskeli", all(f"::add-mask::{x}\n" in o for x in GIZLI), o)
i = json.loads((g / f"is{NO[0]}/is/istek.json").read_text())
t("ana ilan (etsy): ters sirada secilse de isim burcunda; dosya cift ilanindakiyle ayni adda; yazim olculene kadar kontrol_et", rc == 0 and durum(g)["durum"] == "kontrol_et" and "eslesmesine" in durum(g)["neden"] and (i["cift"], i["isim1"], i["isim2"]) == ("ARIES_LEO", "TESTBORA", "TESTANNA") and i["altin"] == 2
  and "AstroLoveArt_Aries_Leo_Emerald_Night_5x7.png" in sip(g), (o, durum(g)))
for ad, oku_, form, bek in (("ayni", {}, {}, "kontrol_et"), ("isimler ters", {}, {"isim1": "Testbora", "isim2": "Testanna"}, "kontrol_et"), ("Etsy'de 2. burc bos", {"b2": ""}, {}, "kontrol_et"), ("Etsy'de burc taninmadi", {"b1": "Lion"}, {}, "kontrol_et")):
    g = kur(True, ana=True)
    ana_okuma(g, **oku_)
    rc, o = kos(g, kaynak="etsy", receipt=R) if oku_ else (1, "")
    t(f"ana ilan ({ad}): okunamayan burc -> belirsiz", not oku_ or (rc == 1 and not sip(g) and "BURC_SECIMI" in durum(g)["neden"]), o)
    rc, o = kos(g, **{**FORM, "receipt": R, **form})
    t(f"ana ilan formla ({ad}): yeni altin", json.loads((g / f"is{NO[0]}/is/istek.json").read_text())["altin"] == 2)
    t(f"ana ilan formla ({ad}) -> {bek}", rc == 0 and len(sip(g)) == 3 and durum(g)["durum"] == bek and (not oku_ or "burclar" in durum(g)["neden"]), (o, durum(g)))
g = kur(True, True)
ana_okuma(g)
rc, o = kos(g, **{**FORM, "receipt": R})
t("ana ilan anahtari kapali: form da asamaz -> DURUR", rc == 1 and "ANA_ILAN_KAPALI" in o and not sip(g), o)
g = kur(True, ana=True)
ana_okuma(g)
(g / "depo/data/pod/ana_ilan_ids.csv").write_text("listing_id,teslim\n111,baski\n111,dijital\n")
rc, o = kos(g, **{**FORM, "receipt": R})
t("ana ilan tablosu bozuk + form -> DURUR", rc == 1 and "title=GIRIS" in o and not sip(g), o)
for ad, deg in (("baska cift", {"burc1": "VIRGO"}), ("dijital", {"teslim": "dijital"}), ("tek burc", {"burc1": "ARIES", "burc2": "-", "isim2": ""}), ("isimsiz", {"isim1": "", "isim2": "", "mesaj": ""})):
    g = kur(True, ana=True)
    ana_okuma(g)
    rc, o = kos(g, **{**FORM, "receipt": R, **deg})
    t(f"ana ilan: form siparise uymuyor ({ad}) -> DURUR", rc == 1 and "title=GIRIS" in o and not sip(g), o)

# --- 3'lu poster seti: 1 siparis = 3 dosya; ayri anahtar
SETF = {**FORM, "urun": "set3"}                              # form sirasi: Leo SOL, Aries SAG
S3 = "AstroLoveArt_Leo_Aries_Set_of_3_Emerald_Night_8x10"


def set_okuma(g, kalem=(), b1="LEO", isim1="Testanna", n=3, **deg):
    from sahte_siparis import kur_set
    k = kur_set(b1, "ARIES", "Emerald Night", "8x10", isim1, "Testbora", "gizli mesaj", n)
    for a in k["kalemler"][0]["varyasyon"]:
        a["deger"] = deg.get(a["ad"].split()[0], a["deger"])
    k.update(receipt_id=int(R), kaynak="etsy", kalemler=[*k["kalemler"], *kalem])
    f = g / f"drive/ASTROLOVE/SIPARIS/{R}/OKUMA_55/KISISEL.json"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(k))


SETF["olcu"] = "8x10"
istek = lambda g: json.loads((g / f"is{NO[0]}/is/istek.json").read_text())
g = kur(False)
rc, o = kos(g, **SETF)
d = sorted(p.name for p in (g / "drive/ASTROLOVE/TEMP").glob("YENI_TASARIM_DENEME_*/*"))
t("set denemesi: anahtar kapaliyken 3 pano + 1 onizleme; 1. kisi solda", rc == 0 and d == sorted(["KAPI.json", S3 + "_Preview.jpg", *(f"{S3}_{x}.png" for x in ("1_Left", "2_Center", "3_Right"))])
  and (istek(g)["burc1"], istek(g)["isim1"], istek(g)["burc2"], istek(g)["isim2"]) == ("LEO", "TESTANNA", "ARIES", "TESTBORA"), (o, d))
for ad, deg in (("isim yok", {"isim2": ""}), ("mesaj yok", {"mesaj": ""}), ("2. burc yok", {"burc2": "-"}), ("dijital", {"teslim": "dijital"}), ("satilmayan boy", {"olcu": "5x7"}), ("taninmayan urun", {"urun": "set4"}), ("2'lide mesaj", {"urun": "set2"})):
    rc, o = kos(g, **{**SETF, **deg})
    t(f"set denemesi ({ad}) -> DURUR", rc != 0 and ("title=GIRIS" in o or "title=GIRDI" in o), o)
for ad, girdi_ in (("etsy", dict(kaynak="etsy")), ("form", SETF)):
    g = kur(True, True, True)
    set_okuma(g)
    rc, o = kos(g, **{**girdi_, "receipt": R})
    t(f"set anahtari kapali ({ad}) -> uretilmez", rc == 1 and "SET_KAPALI" in o + str(durum(g)) and not sip(g), (o, durum(g)))
    g = kur(True, set3=True)
    set_okuma(g)
    rc, o = kos(g, **{**girdi_, "receipt": R})
    t(f"set acik ({ad}): 3 dosya, kontrol_et, fark yok", rc == 0 and len(sip(g)) == 5 and durum(g)["durum"] == "kontrol_et" and "listeden" in durum(g)["neden"] and "farkli" not in durum(g)["neden"] and istek(g)["isim1"] == "TESTANNA", (o, durum(g)))
    s = next((g / "drive/OFIS").glob("SIPARIS_LINKLER*")).read_text()
    t(f"set acik ({ad}): uc dosyanin da linki yazildi", all(f"ID_{S3}_{x}.png" in s for x in ("1_Left", "2_Center", "3_Right")), s)
for ad, oku_, form in (("isimler ters", {}, {"isim1": "Testbora", "isim2": "Testanna"}), ("burclar ters", {}, {"burc1": "ARIES", "burc2": "LEO"}), ("Etsy'de burc okunamadi", {"b1": "Lion"}, {}), ("baska boy", {}, {"olcu": "16x20"}), ("baska renk", {}, {"renk": "Deep Black"})):
    g = kur(True, set3=True)
    set_okuma(g, **oku_)
    rc, o = kos(g, **{**SETF, "receipt": R, **form})
    t(f"set formla ({ad}) -> uretilir ama fark yazilir", rc == 0 and durum(g)["durum"] == "kontrol_et" and "farkli" in durum(g)["neden"], (o, durum(g)))
g = kur(True, ana=True, set3=True)
set_okuma(g)
rc, o = kos(g, **{**FORM, "receipt": R})
t("sipariste yalniz set var, formda tek poster -> DURUR", rc == 1 and "bu Etsy siparisinde yok" in o and not sip(g), o)
g = kur(True, ana=True, set3=True)
okuma(g, teslim="baski")
rc, o = kos(g, **{**SETF, "receipt": R})
t("sipariste set yok, formda set -> DURUR", rc == 1 and "siparisinde yok" in o and not sip(g), o)
yol = next((g / f"drive/ASTROLOVE/SIPARIS/{R}").glob("OKUMA_*/KISISEL.json"))
set_okuma(g, kalem=json.loads(yol.read_text())["kalemler"])
rc, o = kos(g, **{**SETF, "receipt": R})
t("sette ve posterde ayni siparis: set uretilir, 2 urun uyarisi", rc == 0 and len(sip(g)) == 5 and "2 urun" in durum(g)["neden"], (o, durum(g)))

# 2'li set: ayni yol, 2 dosya, ayri anahtar
S2 = S3.replace("Set_of_3", "Set_of_2")
SETG = {**SETF, "urun": "set2", "mesaj": ""}
g = kur(False)
rc, o = kos(g, **SETG)
d = sorted(p.name for p in (g / "drive/ASTROLOVE/TEMP").glob("YENI_TASARIM_DENEME_*/*"))
t("2'li set denemesi: anahtar kapaliyken 2 pano + 1 onizleme; 1. kisi solda", rc == 0 and d == sorted(["KAPI.json", S2 + "_Preview.jpg", S2 + "_1_Left.png", S2 + "_2_Right.png"]) and (istek(g)["burc1"], istek(g)["isim1"], istek(g)["set"]) == ("LEO", "TESTANNA", 2), (o, d))


def set2_kur(**kw):
    g = kur(True, **kw)
    set_okuma(g, n=2)
    return g


for ad, girdi_ in (("etsy", dict(kaynak="etsy")), ("form", SETG)):
    g = set2_kur(set3=True)
    rc, o = kos(g, **{**girdi_, "receipt": R})
    t(f"2'li set anahtari kapali, 3'lu acik ({ad}) -> uretilmez", rc == 1 and "SET_KAPALI" in o + str(durum(g)) and not sip(g), (o, durum(g)))
    g = set2_kur(set2=True)
    rc, o = kos(g, **{**girdi_, "receipt": R})
    t(f"2'li set acik ({ad}): 2 dosya, kontrol_et, fark yok", rc == 0 and len(sip(g)) == 4 and durum(g)["durum"] == "kontrol_et" and "listeden" in durum(g)["neden"] and "farkli" not in durum(g)["neden"], (o, durum(g)))
g = set2_kur(set2=True, set3=True)
rc, o = kos(g, **{**SETF, "receipt": R})
t("sipariste 2'li set, formda 3'lu -> DURUR", rc == 1 and "siparisinde yok" in o and not sip(g), o)

# --- kedi / kopek posteri: ayri anahtar; sahip istege bagli
HF = {**FORM, "urun": "kedi", "isim1": "Testanna", "isim2": "Testbora", "olcu": "A3"}      # 1. burc hayvanin, 2. burc sahibin
for ad, deg, dosya in (("kedi + sahip", {}, "Cat_Leo_with_Aries"), ("yalniz kopek", {"urun": "kopek", "burc2": "-", "isim2": ""}, "Dog_Leo")):
    g = kur(False)
    rc, o = kos(g, **{**HF, **deg})
    d = sorted(p.name for p in (g / "drive/ASTROLOVE/TEMP").glob("YENI_TASARIM_DENEME_*/*"))
    t(f"{ad} denemesi: anahtar kapaliyken 1 poster + onizleme", rc == 0 and [x for x in d if x.endswith(".png")] == [f"AstroLoveArt_{dosya}_Emerald_Night_A3.png"] and len(d) == 3 and istek(g)["isim1"] == "TESTANNA" and istek(g)["burc1"] == "LEO", (o, d))
for ad, deg in (("hayvanin adi yok", {"isim1": ""}), ("mesaj yok", {"mesaj": ""}), ("sahip burcu var, adi yok", {"isim2": ""}), ("sahip adi var, burcu yok", {"burc2": "-"}), ("dijital", {"teslim": "dijital"}), ("satilmayan boy", {"olcu": "24x30"})):
    rc, o = kos(g, **{**HF, **deg})
    t(f"kedi denemesi ({ad}) -> DURUR", rc != 0 and ("title=GIRIS" in o or "title=GIRDI" in o), o)


def hayvan_kur(h="KEDI", b2="ARIES", i2="Testbora", **kw):
    from sahte_siparis import kur_hayvan
    g = kur(True, **kw)
    f = g / "depo/data/pod/hayvan_ilan_ids.csv"
    f.write_text("listing_id,hayvan,teslim\n990000003,KEDI,baski\n990000004,KOPEK,baski\n")
    k = kur_hayvan(h, "LEO", b2, "Emerald Night", "A3", "Testanna", i2, "gizli mesaj")
    k.update(receipt_id=int(R), kaynak="etsy")
    k["kalemler"][0]["listing_id"] = 990000003 if h == "KEDI" else 990000004
    f = g / f"drive/ASTROLOVE/SIPARIS/{R}/OKUMA_55/KISISEL.json"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(k))
    return g


for ad, girdi_ in (("etsy", dict(kaynak="etsy")), ("form", HF)):
    g = hayvan_kur(set2=True, set3=True)
    rc, o = kos(g, **{**girdi_, "receipt": R})
    t(f"hayvan anahtari kapali ({ad}) -> uretilmez", rc == 1 and "HAYVAN_KAPALI" in o + str(durum(g)) and not sip(g), (o, durum(g)))
    g = hayvan_kur(hayvan=True)
    rc, o = kos(g, **{**girdi_, "receipt": R})
    t(f"hayvan acik ({ad}): 1 poster, kontrol_et, fark yok", rc == 0 and len(sip(g)) == 3 and durum(g)["durum"] == "kontrol_et" and "listeden" in durum(g)["neden"] and "farkli" not in durum(g)["neden"], (o, durum(g)))
g = hayvan_kur(i2="", hayvan=True)
rc, o = kos(g, kaynak="etsy", receipt=R)
t("sahip burcu secili, adi bos -> uretilmez, belirsiz", rc == 1 and "SAHIP_SECILDI_AMA_ADI_YOK" in o + str(durum(g)) and not sip(g), (o, durum(g)))
rc, o = kos(g, **{**HF, "receipt": R})
t("ayni siparis formla cozulur: uretilir, fark yazilir", rc == 0 and len(sip(g)) == 3 and "farkli" in durum(g)["neden"], (o, durum(g)))
# Etsy bos kutuyu hic gondermez (olculdu 2 Ara siparisi): sahip adi kutusu gelmeyen "yalniz kedi" uretilir ama kontrol_et kalir ve yazilmayan alan yazilir
def hayvan_eksik(ad_, **kw):
    g = hayvan_kur(hayvan=True, **kw)
    f = g / f"drive/ASTROLOVE/SIPARIS/{R}/OKUMA_55/KISISEL.json"
    k = json.loads(f.read_text())
    v = k["kalemler"][0]["varyasyon"]
    k["kalemler"][0]["varyasyon"] = [x for x in v if ad_ not in x["ad"]]
    assert len(k["kalemler"][0]["varyasyon"]) == len(v) - 1
    f.write_text(json.dumps(k))
    return g


for h_ in ("KEDI", "KOPEK"):
    g = hayvan_eksik("Owner", h=h_, b2="", i2="")
    rc, o = kos(g, kaynak="etsy", receipt=R)
    t(f"{h_}: sahip adi kutusu gelmedi -> uretilir, kontrol_et, yazilmayan alan belli", rc == 0 and len(sip(g)) == 3 and istek(g)["isim2"] == istek(g)["burc2"] == "" and durum(g)["durum"] == "kontrol_et"
      and "SAHIP ADI yazmadi (Etsy kutuyu gondermedi)" in durum(g)["neden"], (o, durum(g)))
g = hayvan_eksik("Owner", b2="", i2="")
rc, o = kos(g, **{**HF, "burc2": "-", "isim2": "", "receipt": R})
t("ayni siparis formla: uretilir, fark yok, yazilmayan alan yine belli", rc == 0 and "farkli" not in durum(g)["neden"] and "SAHIP ADI yazmadi" in durum(g)["neden"], (o, durum(g)))
g = hayvan_eksik("Owner", b2="ARIES", i2="")
rc, o = kos(g, **{**HF, "receipt": R})
t("sahip adi musteriye soruldu, formla girildi: not 'yalniz hayvan' DEMEZ", rc == 0 and istek(g)["isim2"] == "TESTBORA" and "yalniz hayvanin" not in durum(g)["neden"] and "sahip adi formdan" in durum(g)["neden"], (o, durum(g)))
for ad_, form_, var_ in (("sahipli olan", {}, False), ("yalniz kedi", {"burc2": "-", "isim2": ""}, True)):        # iki kedi, iki poster
    g = hayvan_eksik("Owner", b2="", i2="")
    f = g / f"drive/ASTROLOVE/SIPARIS/{R}/OKUMA_55/KISISEL.json"
    k = json.loads(f.read_text())
    k["kalemler"] += json.loads((hayvan_kur(hayvan=True) / f"drive/ASTROLOVE/SIPARIS/{R}/OKUMA_55/KISISEL.json").read_text())["kalemler"]
    f.write_text(json.dumps(k))
    rc, o = kos(g, **{**HF, **form_, "receipt": R})
    t(f"iki kedili siparis, formda {ad_}: not dogru kaleme bakar", rc == 0 and ("yalniz hayvanin" in durum(g)["neden"]) == var_ and "2 urun" in durum(g)["neden"] and "farkli" not in durum(g)["neden"], (o, durum(g)))
g = hayvan_kur(hayvan=True, b2="")
f = g / f"drive/ASTROLOVE/SIPARIS/{R}/OKUMA_55/KISISEL.json"
f.write_text(f.read_text().replace("Owner's name (only if you add the owner)", "Owner's name"))
rc, o = kos(g, **{**HF, "burc2": "-", "isim2": "", "receipt": R})
t("sahip adi baska adli kutuda: 'yazmadi' denmez, siparise bak denir", rc == 0 and "yazmadi" not in durum(g)["neden"] and "siparise bak" in durum(g)["neden"], (o, durum(g)))
g = hayvan_kur(hayvan=True)
rc, o = kos(g, kaynak="etsy", receipt=R)
t("sahip adi yazilmissa 'yazmadi' denmez", rc == 0 and "yazmadi" not in durum(g)["neden"], (o, durum(g)))
for ad, eksik, b2, i2, neden in (("sahip burcu SECILI, adi gelmedi", "Owner", "ARIES", "", "SAHIP_SECILDI_AMA_ADI_YOK"), ("mesaj gelmedi", "message", "", "", "KISISELLESTIRME_EKSIK"), ("hayvanin adi gelmedi", "cat's name", "", "", "KISISELLESTIRME_EKSIK")):
    g = hayvan_eksik(eksik, b2=b2, i2=i2)
    rc, o = kos(g, kaynak="etsy", receipt=R)
    t(f"zorunlu bilgi eksik ({ad}) -> uretilmez, NE YAPILACAK yazar", rc == 1 and neden in durum(g)["neden"] and durum(g)["durum"] == "belirsiz" and "title=NE YAPILACAK" in o and not sip(g), (o, durum(g)))
g = hayvan_kur("KOPEK", hayvan=True)
rc, o = kos(g, **{**HF, "receipt": R})
t("sipariste kopek, formda kedi -> DURUR", rc == 1 and "siparisinde yok" in o and not sip(g), o)

# --- altin: cift ilani hep eski, ana ilan hep yeni altin
altin = lambda g: json.loads((g / f"is{NO[0]}/is/istek.json").read_text())["altin"]
g = kur(True, ana=True)
okuma(g, teslim="baski")
rc, o = kos(g, kaynak="etsy", receipt=R)
t("cift ilani (etsy): eski altin", rc == 0 and altin(g) == 1, o)
g = kur(True, ana=True)
okuma(g, teslim="baski")
rc, o = kos(g, **{**FORM, "receipt": R})
t("cift ilani (form): eski altin", rc == 0 and altin(g) == 1, o)
for olcu, bek in (("A4", True), ("16x20", False)):       # A4 baski: ABD adresinde basici uyarisi, siparis durumu degismez
    g = kur(True, ana=True)
    okuma(g, teslim="baski")
    rc, o = kos(g, **{**FORM, "receipt": R, "teslim": "baski", "olcu": olcu})
    t(f"{olcu} baski: OPT OnDemand uyarisi {bek}", rc == 0 and ("OPT OnDemand" in o) == bek, o)
# yeni altin cift cift: yalniz listedeki cift (Boga-Basak) yeni altin; Etsy okumasi ve form yolu ayni sonucu verir, digerleri aynen eski
TV = {**FORM, "receipt": R, "burc1": "VIRGO", "burc2": "TAURUS"}
for ayar, b_tv, b_al in ((["TAURUS_VIRGO"], 2, 1), (True, 2, 2), ([], 1, 1), (False, 1, 1)):
    for cift, form, bek in (("TAURUS_VIRGO", TV, b_tv), ("ARIES_LEO", {**FORM, "receipt": R}, b_al)):
        for yol_adi, girdi in (("etsy", dict(kaynak="etsy", receipt=R)), ("form", form)):
            g = kur(True, ana=True, altin=ayar)
            okuma(g, teslim="baski", cift=cift)
            rc, o = kos(g, **girdi)
            t(f"altin ayari {ayar}: {cift} ({yol_adi}) -> altin {bek}", rc == 0 and altin(g) == bek, o)
for ayar, teslim, ne in ((dict(altin=["TAURUS_VIRGO"]), "dijital", "poster listesi DIJITALI"), (dict(dalt=["TAURUS_VIRGO"]), "baski", "dijital listesi POSTERI")):
    for yol_adi, girdi in (("etsy", dict(kaynak="etsy", receipt=R)), ("form", {**TV, "teslim": teslim})):
        g = kur(True, ana=True, **ayar)
        okuma(g, teslim=teslim, cift="TAURUS_VIRGO")
        rc, o = kos(g, **girdi)
        t(f"altin: {ne} degistirmez ({yol_adi})", rc == 0 and altin(g) == 1, o)
for ayar, cift, bek in ((["TAURUS_VIRGO"], "TAURUS_VIRGO", 2), (["TAURUS_VIRGO"], "ARIES_LEO", 1), (False, "TAURUS_VIRGO", 1)):      # dijitalin kendi anahtari
    for yol_adi, girdi in (("etsy", dict(kaynak="etsy", receipt=R)), ("form", {**(TV if cift == "TAURUS_VIRGO" else FORM), "receipt": R, "teslim": "dijital"})):
        g = kur(True, ana=True, dalt=ayar)
        okuma(g, cift=cift)
        rc, o = kos(g, **girdi)
        t(f"dijital altin ayari {ayar}: {cift} ({yol_adi}) -> altin {bek}", rc == 0 and altin(g) == bek, o)
for ayar, teslim, neden in ((dict(altin=["VIRGO_TAURUS"]), "baski", "AYAR_CIFT_YENI_ALTIN"), (dict(dalt=["VIRGO_TAURUS"]), "dijital", "AYAR_CIFT_DIJITAL_YENI_ALTIN")):
    g = kur(True, ana=True, **ayar)
    okuma(g, teslim=teslim, cift="TAURUS_VIRGO")
    rc, o = kos(g, kaynak="etsy", receipt=R)
    t(f"altin listesinde bozuk cift adi ({teslim}) -> DURUR", rc != 0 and neden in o and not list(g.glob("is*/is/istek.json")), o)
g = kur(True, ana=True)
okuma(g, teslim="baski")
yol = next((g / f"drive/ASTROLOVE/SIPARIS/{R}").glob("OKUMA_*/KISISEL.json"))
cift_kalem = json.loads(yol.read_text())["kalemler"]
ana_okuma(g)
yol = max((g / f"drive/ASTROLOVE/SIPARIS/{R}").glob("OKUMA_*/KISISEL.json"), key=lambda p: int(p.parent.name[6:]))
k_ = json.loads(yol.read_text())
k_["kalemler"] = cift_kalem + k_["kalemler"]
yol.write_text(json.dumps(k_))
rc, o = kos(g, **{**FORM, "receipt": R})
t("ayni cift hem kendi ilanindan hem ana ilandan + form -> DURUR", rc == 1 and "ayri ayri" in o and not sip(g), o)
g = kur(False)
rc, o = kos(g, **{**FORM, "yeni_altin": True})
t("deneme + yeni altin secenegi: yeni altin", rc == 0 and altin(g) == 2, o)
rc, o = kos(g, **FORM)
t("deneme, secenek kapali: eski altin", rc == 0 and altin(g) == 1, o)
g = kur(True, ana=True)
okuma(g, teslim="baski")
rc, o = kos(g, **{**FORM, "receipt": R, "yeni_altin": "true"})
t("gercek sipariste yeni altin secenegi -> DURUR", rc == 1 and "yalniz denemede" in o and not sip(g), o)

# --- tarama ve eski akis anahtari
for acik in (False, True):
    g = kur(acik)
    e = dict(os.environ, PYTHONDONTWRITEBYTECODE="1")
    n = subprocess.run([sys.executable, "-c", "import tara;print(len(tara.poster_ilanlari()))"], cwd=g / "depo/scripts/siparis_otomatik", env=e, capture_output=True, text=True).stdout.strip()
    t(f"tarama (anahtar {acik}): {'78 poster + 78 dijital' if acik else 'yalniz 78 poster'}", n == ("156" if acik else "78"), n)
    (g / "bin/gh").write_text('#!/bin/bash\necho "$*" >> "$SAHTE_DRIVE/gh"\n')
    (g / "bin/gh").chmod(0o755)
    iz = "0123456789abcdef"
    (g / "o" / iz).mkdir(parents=True), (g / "o/durum_yaz").mkdir(), (g / "dz").mkdir()
    (g / "o" / iz / "KISISEL.json").write_text("{}"), (g / f"o/durum_yaz/{iz}.json").write_text('{"durum":"tetiklendi"}'), (g / "o/tetikle.tsv").write_text(f"{R}\t{iz}\t1\n")
    # sahte rclone 'copy' tanimaz: KISISEL yazimi icin ayri sahte
    (g / "bin/rclone").write_text('#!/bin/bash\n[ "$1" = cat ] && exit 3\nexit 0\n')
    env = dict(PATH=f"{g / 'bin'}:{os.environ['PATH']}", SAHTE_DRIVE=str(g / "drive"), GITHUB_RUN_ID="5", GITHUB_REPOSITORY="sahte/depo")
    r = subprocess.run(["bash", str(g / "depo/scripts/siparis_otomatik/tara_tetikle.sh"), str(g / "o"), str(g / "dz")], env=env, capture_output=True, text=True)
    s = (g / "drive/gh").read_text() if (g / "drive/gh").exists() else ""
    t(f"tarama tetigi (anahtar {acik}) -> {'siparis-yeni' if acik else 'siparis-otomatik'}", r.returncode == 0 and s.startswith(f"workflow run {'siparis-yeni' if acik else 'siparis-otomatik'}.yml "), r.stdout + r.stderr + s)
    r = subprocess.run(["bash", str(g / "depo/scripts/siparis_otomatik/girdi.sh"), "etsy", R, "/yok"], env=dict(env, G_DIZIN=str(g / "gg")), capture_output=True, text=True)
    t(f"eski akis (anahtar {acik}) {'DURUR: eski tasarim uretilmez' if acik else 'anahtardan etkilenmez'}", ("title=ESKI AKIS" in r.stdout) is acik and r.returncode != 0, r.stdout + r.stderr)

g = kur("evet")
(g / "o").mkdir(), (g / "o/tetikle.tsv").write_text(f"{R}\t0123456789abcdef\t1\n")
(g / "bin/rclone").write_text('#!/bin/bash\n[ "$1" = cat ] && exit 3\nexit 0\n')
(g / "bin/gh").write_text('#!/bin/bash\necho x >> "$SAHTE_DRIVE/gh"\n'), (g / "bin/gh").chmod(0o755)
for ad, kom in (("tarama tetigi", ["tara_tetikle.sh", str(g / "o"), str(g)]), ("eski akis", ["girdi.sh", "etsy", R, "/yok"])):
    x = subprocess.run(["bash", str(g / "depo/scripts/siparis_otomatik" / kom[0]), *kom[1:]], env=dict(env, PATH=f"{g / 'bin'}:{os.environ['PATH']}", SAHTE_DRIVE=str(g / "drive"), G_DIZIN=str(g / "gg")), capture_output=True, text=True)
    t(f"anahtar bozuk -> {ad} DURUR", x.returncode != 0 and not (g / "drive/gh").exists() and (kom[0] != "girdi.sh" or "title=ESKI AKIS" in x.stdout), x.stdout + x.stderr)

# --- kisiye ozel dijital urun (ozel.py): form "cevaplar", Etsy okumasi, anahtar
import ozel  # noqa: E402
OZ = dict(kaynak="degisken", urun="ikitelefon", cevaplar=json.dumps(["Virgo", "Testbora", "Taurus", "Testanna", "Deep Black"]))


def ozokuma(g, *c, ek=(), adet=1, u="ikitelefon"):
    x = dict(ozel.kalem(u, list(c)), adet=adet)
    f = g / f"drive/ASTROLOVE/SIPARIS/{R}/OKUMA_55"
    f.mkdir(parents=True, exist_ok=True)
    (f / "KISISEL.json").write_text(json.dumps(dict(receipt_id=int(R), kaynak="etsy", kalemler=[x, *ek])))


VT = ("Virgo", "Testbora", "Taurus", "Testanna", "Deep Black")
g = kur(True)
rc, o = kos(g, **OZ)
d = list((g / "drive/ASTROLOVE/TEMP").glob("YENI_TASARIM_DENEME_*/*"))
t("ozel deneme: anahtar yokken uretir; yazilan isimler maskeli, burc ve renk maskesiz", rc == 0 and len(d) == 6 and all(f"::add-mask::{x}\n" in o for x in GIZLI[:2]) and "::add-mask::Virgo" not in o and "::add-mask::Deep Black" not in o, o)
for ad, deg in (("cevaplar bos", {"cevaplar": ""}), ("liste degil", {"cevaplar": "Virgo, Testbora"}), ("eksik cevap", {"cevaplar": json.dumps(VT[:4])}), ("urun secilmedi", {"urun": "-"}), ("isim de yazilmis", {"isim1": "Testanna"}), ("renk de secilmis", {"renk": "Deep Black"}), ("iki satir", {"cevaplar": '["Virgo",\n"Testbora"]'}), ("eski urunle", {"urun": "set2"}), ("yeni altin", {"yeni_altin": True})):
    rc, o = kos(g, **{**OZ, **deg})
    t(f"ozel form hatali ({ad}) -> DURUR", rc == 1 and "title=GIRIS" in o, o)
ozokuma(g, *VT)
for ad, f in (("etsy", dict(kaynak="etsy", receipt=R)), ("form", {**OZ, "receipt": R})):
    rc, o = kos(g, **f)
    t(f"ozel, anahtar kapali: gercek siparis ({ad}) DURUR, dosya yok", rc == 1 and "KAPALI" in o and not sip(g), o)
rc, o = kos(kur(True), kaynak="etsy", receipt=R, cevaplar=OZ["cevaplar"])
t("ozel, etsy: cevaplar da yazilmis -> DURUR", rc == 1 and "doldurulmaz" in o, o)
g = kur(True, ikitelefon_acik=True)
ozokuma(g, *VT)
rc, o = kos(g, kaynak="etsy", receipt=R)
t("ozel, anahtar acik: 4 dosya + onizleme + rapor; ilk siparislerde kontrol_et; isimler maskeli", rc == 0 and len(sip(g)) == 6 and durum(g)["durum"] == "kontrol_et" and "karsilastir" in durum(g)["neden"] and all(f"::add-mask::{x}\n" in o for x in GIZLI[:2]), (o, durum(g)))
rc, o = kos(g, ek={"HAT_EKSIK": "1"}, kaynak="etsy", receipt=R, yeniden_uret=True)
t("ozel: Drive'da dosya eksik -> tamam DENMEZ, link yok", "listelenemedi" in durum(g)["neden"], (o, durum(g)))
for ad, c, ek, bek in (("ayni", VT, (), False), ("isim farkli", ("Virgo", "Testboraa", "Taurus", "Testanna", "Deep Black"), (), True), ("Etsy'de okunamayan isim", ("Virgo", "Testbora7", "Taurus", "Testanna", "Deep Black"), (), True), ("iki urun", VT, ({"listing_id": 1, "adet": 1, "varyasyon": []},), False)):
    g = kur(True, ikitelefon_acik=True)
    ozokuma(g, *c, ek=ek)
    rc, o = kos(g, **{**OZ, "receipt": R})
    n = durum(g).get("neden", "")
    t(f"ozel, form ({ad}) -> kontrol_et; fark {'yazar' if bek else 'yok'}", rc == 0 and len(sip(g)) == 6 and durum(g)["durum"] == "kontrol_et" and ("farkli" in n) is bek and ("2 urun var" in n) is bool(ek), (o, n))
K2 = ("Testbora, March 8", "Testanna, October 28")
for u, c in (("bulusma", ("Midnight Blue", *K2, "Pisces, Scorpio", "none")), ("onikiev", ("Pisces", "Testbora", "Scorpio", "Testanna", "Emerald Night")), ("gelinoyun", (*K2, "Bridal Shower", "Pisces and Scorpio", "none")),
             ("dogumraporu", ("Testbora", "October 28, 1996, 7:42 PM", "Chicago, Illinois, USA", "Midnight Blue", "none")), ("takvim", (*K2, "Pisces, Scorpio", "Emerald Night", "none")), ("takvim_basili", (*K2, "Pisces, Scorpio", "Emerald Night", "none"))):
    assert u in ozel.SORU
    g = kur(True, **{f"{u}_acik": True})
    if u != "dogumraporu":                                 # ilani henuz yok: gercek siparisi olamaz
        ozokuma(g, *c, u=u)
        rc, o = kos(g, kaynak="etsy", receipt=R)
        t(f"{u}: gercek siparis bastan sona, butun dosyalar, isim maskeli", rc == 0 and len(sip(g)) > 3 and durum(g)["durum"] == "kontrol_et" and "::add-mask::Testbora" in o, (o, durum(g)))
    rc, o = kos(g, kaynak="degisken", urun=u, cevaplar=json.dumps(c))
    t(f"{u}: sahte siparis bastan sona", rc == 0 and len(list((g / "drive/ASTROLOVE/TEMP").glob("YENI_TASARIM_DENEME_*/*"))) > 3 and "::add-mask::Testbora" in o, o)
g = kur(True, ikitelefon_acik=True)
okuma(g)
rc, o = kos(g, **{**OZ, "receipt": R})
t("ozel, form: urun bu sipariste yok -> DURUR", rc == 1 and "bu Etsy siparisinde yok" in o and not sip(g), o)
g = kur(True, ikitelefon_acik=True)
ozokuma(g, *VT)
rc, o = kos(g, **{**FORM, "receipt": R, "teslim": "dijital"})
t("ozel siparis, formda cift posteri -> DURUR", rc == 1 and not sip(g), o)

# --- depodaki anahtar + is akisi
import yaml  # noqa: E402
for f, bek in (("siparis-otomatik.yml", ["config/siparis_yeni.json"]), ("siparis-otomatik-tara.yml", ["config/", "data/pod/dijital78_ids.csv", "data/pod/pod78_ids.csv"])):
    s = [x["with"]["sparse-checkout"].split() for j in yaml.safe_load((KOK / ".github/workflows" / f).read_text(encoding="utf-8"))["jobs"].values() for x in j["steps"]
         if "scripts/siparis_otomatik/" in str((x.get("with") or {}).get("sparse-checkout"))]
    t(f"{f}: anahtar ve ilan listeleri indirilen dosyalar arasinda", len(s) == 1 and set(bek) <= set(s[0]), s)
ay = json.loads((KOK / "config/siparis_yeni.json").read_text(encoding="utf-8"))
t("depodaki anahtarlar true / false", isinstance(ay.get("acik"), bool) and all(isinstance(v, bool) or (isinstance(v, list) and v and all(isinstance(n, str) and n.isdigit() for n in v)) for v in (ay.get("tek_burc_acik"), ay.get("tek_burc_bos_yazisiz"))) and isinstance(ay.get("ana_ilan_acik"), bool) and isinstance(ay.get("set3_acik"), bool) and isinstance(ay.get("set2_acik"), bool) and isinstance(ay.get("hayvan_acik"), bool), ay)
al_ = ay.get("cift_yeni_altin")
t("depodaki yeni altin anahtari: false ya da izinli cift listesi", al_ is False or (isinstance(al_, list) and set(al_) <= {"TAURUS_VIRGO", "PISCES_SCORPIO", "SCORPIO_TAURUS", "LEO_SAGITTARIUS", "CAPRICORN_LIBRA", "GEMINI_GEMINI", "ARIES_CANCER", "CANCER_CAPRICORN", "CANCER_GEMINI", "CANCER_LEO", "CANCER_LIBRA", "CANCER_PISCES", "CANCER_SAGITTARIUS", "CANCER_SCORPIO", "AQUARIUS_GEMINI", "AQUARIUS_LEO", "AQUARIUS_LIBRA", "AQUARIUS_PISCES", "AQUARIUS_SAGITTARIUS", "AQUARIUS_SCORPIO", "AQUARIUS_TAURUS", "AQUARIUS_VIRGO", "ARIES_CAPRICORN", "ARIES_GEMINI", "ARIES_LIBRA", "ARIES_PISCES", "ARIES_SAGITTARIUS", "ARIES_SCORPIO", "ARIES_TAURUS", "CAPRICORN_CAPRICORN", "CAPRICORN_GEMINI", "CAPRICORN_LEO", "CAPRICORN_PISCES", "CAPRICORN_SAGITTARIUS", "CAPRICORN_SCORPIO", "LEO_LIBRA", "CAPRICORN_VIRGO", "GEMINI_LEO", "GEMINI_LIBRA", "GEMINI_PISCES", "GEMINI_SAGITTARIUS", "GEMINI_SCORPIO", "GEMINI_TAURUS", "GEMINI_VIRGO", "LEO_PISCES", "LEO_SCORPIO", "LEO_TAURUS", "LEO_VIRGO", "LIBRA_LIBRA", "LIBRA_SCORPIO", "LIBRA_TAURUS", "LIBRA_VIRGO", "PISCES_PISCES", "PISCES_SAGITTARIUS", "PISCES_TAURUS", "PISCES_VIRGO", "SAGITTARIUS_SCORPIO", "SAGITTARIUS_TAURUS", "SAGITTARIUS_VIRGO", "SCORPIO_SCORPIO", "SCORPIO_VIRGO", "TAURUS_TAURUS", "LEO_LEO", "CANCER_CANCER", "ARIES_ARIES", "ARIES_VIRGO", "CANCER_TAURUS", "CANCER_VIRGO", "CAPRICORN_TAURUS", "LIBRA_SAGITTARIUS", "SAGITTARIUS_SAGITTARIUS", "LIBRA_PISCES", "VIRGO_VIRGO", "AQUARIUS_CAPRICORN", "AQUARIUS_CANCER", "AQUARIUS_ARIES", "AQUARIUS_AQUARIUS", "ARIES_LEO"} and len(al_) == len(set(al_))), al_)   # yeni cift = Serdar onayi: bu kume de degisir
dj_ = ay.get("cift_dijital_yeni_altin")                    # acilis ilan ilan: gorselleri canli olan cift listeye eklenir (Serdar 24 Ara 13:11 Soru 157 "1" + 20:09 "Evet": ilk 5 dijital ilan); baska cift = yeni onay, bu kume de degisir
DJ_IZIN = {"TAURUS_VIRGO", "PISCES_SCORPIO", "SCORPIO_TAURUS", "LEO_SAGITTARIUS", "CAPRICORN_LIBRA", "GEMINI_GEMINI", "AQUARIUS_AQUARIUS", "AQUARIUS_CAPRICORN", "AQUARIUS_LEO", "AQUARIUS_LIBRA", "AQUARIUS_PISCES", "ARIES_CAPRICORN", "CANCER_CAPRICORN", "CAPRICORN_CAPRICORN", "CAPRICORN_GEMINI", "CAPRICORN_LEO", "CAPRICORN_PISCES", "CAPRICORN_SAGITTARIUS", "CAPRICORN_SCORPIO", "CAPRICORN_TAURUS", "CAPRICORN_VIRGO", "AQUARIUS_GEMINI", "AQUARIUS_SAGITTARIUS", "AQUARIUS_SCORPIO", "AQUARIUS_TAURUS", "AQUARIUS_VIRGO", "ARIES_GEMINI", "ARIES_PISCES", "ARIES_SCORPIO", "ARIES_TAURUS", "CANCER_GEMINI", "CANCER_LEO", "CANCER_LIBRA", "CANCER_PISCES", "CANCER_SAGITTARIUS", "CANCER_SCORPIO"}
t("depodaki dijital yeni altin anahtari: false ya da izinli cift listesi", dj_ is False or (isinstance(dj_, list) and "TAURUS_VIRGO" in dj_ and set(dj_) <= DJ_IZIN and len(dj_) == len(set(dj_))), dj_)
y = (KOK / ".github/workflows/siparis-yeni.yml").read_text(encoding="utf-8")
# ana adim: olay dosyasindan BUTUN girdiler (yml'deki liste) siparis.sh'a gider; siparis no maskelenir; siparis.sh yerine sahte (dosyayi aynen basar)
wf_ = yaml.safe_load(y)
girdi_ = {a: ("9000000123" if a == "receipt" else True if a == "yeni_altin" else f"d {a} '\"") for a in wf_[True]["workflow_dispatch"]["inputs"]}
adim_ = next(s["run"] for s in wf_["jobs"]["uret"]["steps"] if "siparis.sh" in str(s.get("run")))
g = Path(tempfile.mkdtemp(prefix="yeni_t_"))
(g / "scripts/siparis_yeni").mkdir(parents=True)
(g / "scripts/siparis_yeni/siparis.sh").write_text('cp "$1" "$SON"; echo "IS=$2"')
(g / "o.json").write_text(json.dumps({"inputs": girdi_, "sender": {"login": "x"}}))
for no in ("9000000123", ""):
    (g / "o.json").write_text(json.dumps({"inputs": {**girdi_, "receipt": no}, "sender": {"login": "x"}}))
    r_ = subprocess.run(["bash", "-e", "-c", adim_], cwd=g, env={**os.environ, "GITHUB_EVENT_PATH": str(g / "o.json"), "SON": str(g / "son.json")}, capture_output=True, text=True)
    t(f"is akisi ana adimi: butun girdiler gider, ekrana yalniz maske (no {'dolu' if no else 'bos'})", r_.returncode == 0 and json.loads((g / "son.json").read_text()) == {**girdi_, "receipt": no}
      and r_.stdout.splitlines() == ([f"::add-mask::{no}"] if no else []) + ["IS=/tmp/g"], r_.stdout + r_.stderr)
Path("/tmp/olay_yeni.json").unlink(missing_ok=True)
t("is akisi: girdi degerleri env / run'a girmez; Etsy anahtari yok; yazma yetkisi yok", not re.search(r"\$\{\{[^}]*inputs", y) and "ETSY" not in re.sub(r"(?m)^\s*#.*$", "", y) and ": write" not in y)
Y = yaml.safe_load(y)
u = Y["jobs"]["uret"]
t("is akisi: siparis basina sira, iz anahtari, kosu okuma yetkisi, sabit paket", u["needs"] == "iz" and "needs.iz.outputs.a" in u["concurrency"]["group"] and u["concurrency"]["cancel-in-progress"] is False
  and any("SIPARIS_IZ_ANAHTARI" in (s.get("env") or {}) and "GH_TOKEN" in s["env"] and "siparis.sh" in s["run"] for s in u["steps"]) and Y["permissions"] == {"contents": "read", "actions": "read"}
  and re.fullmatch("[0-9a-f]{64}", u["env"]["PAKET_SHA"]) and u["env"]["PAKET_SHA"][:8] in u["env"]["PAKET_UZAK"] and re.fullmatch("[0-9a-f]{64}", u["env"]["ALTIN_SHA"]) and u["env"]["ALTIN_SHA"][:8] in u["env"]["ALTIN_UZAK"])
g = Path(tempfile.mkdtemp())
for no, bek in (("", (0, "")), (R, (0, "a="))):
    (g / "o.json").write_text(json.dumps({"inputs": {"receipt": no}})), (g / "out").write_text("")
    x = subprocess.run(["bash", "-e", "-c", Y["jobs"]["iz"]["steps"][0]["run"]], env=dict(os.environ, GITHUB_EVENT_PATH=str(g / "o.json"), GITHUB_OUTPUT=str(g / "out"), SIPARIS_IZ_ANAHTARI="test"), capture_output=True, text=True)
    s = (g / "out").read_text()
    t(f"iz isi (siparis no {'dolu' if no else 'bos'})", (x.returncode, s[:2]) == bek and R not in x.stdout.replace("::add-mask::" + R, "") and (not no or re.fullmatch("a=[0-9a-f]{16}\n", s)), x.stdout + x.stderr)
for no in ("12a", "1\n2", "1\n"):
    (g / "o.json").write_text(json.dumps({"inputs": {"receipt": no}}))
    x = subprocess.run(["bash", "-e", "-c", Y["jobs"]["iz"]["steps"][0]["run"]], env=dict(os.environ, GITHUB_EVENT_PATH=str(g / "o.json"), GITHUB_OUTPUT=str(g / "out"), SIPARIS_IZ_ANAHTARI="test"), capture_output=True, text=True)
    t(f"iz isi: gecersiz no {no!r} -> DURUR", x.returncode != 0 and no not in x.stdout, x.stdout)
sys.path.insert(0, str(KOK / "scripts/siparis_yeni"))
import girdi  # noqa: E402
sec = lambda k: [x.strip().strip('"') for x in re.search(rf"(?m)^\s+{k}: .*options: \[(.*)\]}}", y)[1].split(",")][1:]
t("form urun secenekleri = setler, kedi / kopek ve ozel urunler", set(sec("urun")) == {"set3", "set2", "kedi", "kopek", *ozel.SORU}, sec("urun"))
t("form secenekleri = kabul edilen renk ve boylar", {x.casefold() for x in sec("renk")} == set(girdi.RENK) and tuple(sec("olcu")) == girdi.OLCU, (sec("renk"), sec("olcu")))
print("test_siparis", "FAIL" if HATA else "PASS")
sys.exit(1 if HATA else 0)
