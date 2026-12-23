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
[ -z "${HAT_BOZ:-}" ] || { echo "::error title=KAPI::dosya kontrolu FAIL"; exit 1; }
ad=$("$PY" -c 'import json,sys;sys.path.insert(0,sys.argv[2]);import girdi;i=json.load(open(sys.argv[1]));print(girdi.dosya_adi(i)+(".png" if i["teslim"]=="baski" else ".jpg"))' "$2/istek.json" "$S")
u="$SAHTE_DRIVE/${CIKTI_UZAK#gdrive:}"; mkdir -p "$u"; echo x > "$u/$ad"; echo x > "$u/${ad%.*}_Preview.jpg"; echo '{}' > "$u/KAPI.json"
'''


def t(ad, kosul, ek=""):
    print(("ok   " if kosul else "HATA ") + ad + ("" if kosul else f" [{str(ek)[-700:]}]"))
    if not kosul:
        HATA.append(ad)


def kur(acik):
    g = Path(tempfile.mkdtemp(prefix="yeni_t_"))
    k = g / "depo"
    for d in ("siparis_yeni", "siparis_otomatik", "siparis_onizle"):
        shutil.copytree(KOK / "scripts" / d, k / "scripts" / d, ignore=shutil.ignore_patterns("__pycache__"))
    (k / "data/pod").mkdir(parents=True)
    for f in ("pod78_ids.csv", "dijital78_ids.csv", "sahte_senaryo.json", "sahte_kusur.json"):
        shutil.copy(KOK / "data/pod" / f, k / "data/pod" / f)
    (k / "config").mkdir()
    (k / "config/siparis_yeni.json").write_text(json.dumps({"acik": acik}))
    (k / "scripts/siparis_yeni/hat.sh").write_text(HAT)
    (g / "bin").mkdir()
    (g / "bin/rclone").write_text(RCLONE)
    (g / "bin/rclone").chmod(0o755)
    (g / "drive/ASTROLOVE/SIPARIS").mkdir(parents=True)
    (g / "drive/OFIS").mkdir()
    return g


NO = [700]


def kos(g, ek=None, **girdi):
    NO[0] += 1
    is_ = g / f"is{NO[0]}"
    (g / "olay.json").write_text(json.dumps({"inputs": girdi}))
    e = dict(PATH=f"{g / 'bin'}:{os.environ['PATH']}", HOME=str(g), SAHTE_DRIVE=str(g / "drive"), PY=sys.executable, GITHUB_RUN_ID=str(NO[0]), GITHUB_REPOSITORY="sahte/depo",
             GITHUB_API_URL="http://127.0.0.1:9", GH_TOKEN="x", SIPARIS_IZ_ANAHTARI="test", SAHIP_BEKLE_SN="0", CSV_DOGRULA_SN="0", PYTHONDONTWRITEBYTECODE="1", **(ek or {}))
    r = subprocess.run(["bash", str(g / "depo/scripts/siparis_yeni/siparis.sh"), str(g / "olay.json"), str(is_)], env=e, capture_output=True, text=True, timeout=120)
    o = r.stdout + r.stderr
    acik_ = "\n".join(s for s in o.splitlines() if not s.startswith("::add-mask::"))
    if any(x.casefold() in acik_.casefold() for x in GIZLI):
        t("SIZINTI yok", False, acik_)
    return r.returncode, o


def durum(g):
    f = list((g / "drive/ASTROLOVE/SIPARIS/OTOMATIK_DURUM").glob("*.json"))
    return json.loads(f[0].read_text()) if len(f) == 1 else {"durum": f"{len(f)} dosya"}


def okuma(g, no=R, isim="Testanna", renk="Emerald Night", teslim="dijital"):
    sys.path.insert(0, str(KOK / "scripts/siparis_yeni"))
    from sahte_siparis import kur as sahte
    k = sahte("ARIES_LEO", renk, "5x7", teslim, isim, "Testbora", "gizli mesaj")
    k["receipt_id"] = int(no)
    d = g / f"drive/ASTROLOVE/SIPARIS/{R}/OKUMA_55"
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
okuma(g)
rc, o = kos(g, kaynak="etsy", receipt=R)
t("anahtar kapali: gercek siparis (etsy) DURUR, dosya yok", rc == 1 and "BAGLI DEGIL" in o and not sip(g), o)
rc, o = kos(g, **{**FORM, "receipt": R})
t("anahtar kapali: gercek siparis (form) DURUR", rc == 1 and "BAGLI DEGIL" in o and not sip(g), o)
for ad, deg in (("satir sonu", {"mesaj": "gizli\nmesaj"}), ("renk secilmedi", {"renk": "-"}), ("siparis no rakam degil", {"receipt": "12a"}), ("kaynak bos", {"kaynak": ""})):
    rc, o = kos(g, **{**FORM, **deg})
    t(f"form hatali ({ad}) -> DURUR", rc == 1 and "title=GIRIS" in o, o)

# --- anahtar acik
g = kur(True)
rc, o = kos(g, kaynak="etsy", receipt=R)
t("etsy: okuma yok -> DURUR, sahiplenme yok", rc == 1 and "okumasi yok" in o and not (g / "drive/ASTROLOVE/SIPARIS/OTOMATIK_DURUM").exists(), o)
okuma(g, no="9000000778")
rc, o = kos(g, kaynak="etsy", receipt=R)
t("etsy: okunan siparis baska -> DURUR", rc == 1 and "istenenle ayni degil" in o and not sip(g), o)
rc, o = kos(g, kaynak="etsy", receipt=R, isim1="Testanna")
t("etsy: forma isim yazilmis -> DURUR", rc == 1 and "doldurulmaz" in o, o)
okuma(g)
rc, o = kos(g, kaynak="etsy", receipt=R, burc1="-", teslim="baski")
L = list(csv.DictReader(open(g / "drive/OFIS/SIPARIS_LINKLER.csv")))
t("etsy: gecerli siparis -> 3 dosya, durum tamam, tek link (onizleme ve rapor haric)", rc == 0 and len(sip(g)) == 3 and durum(g)["durum"] == "tamam" and len(L) == 1 and L[0]["sonuc"] == "PASS"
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
t("belirsiz siparisi form cozer -> tamam", rc == 0 and len(sip(g)) == 3 and durum(g)["durum"] == "tamam", o)

g = kur(True)
okuma(g)
rc, o = kos(g, ek={"HAT_BOZ": "1"}, kaynak="etsy", receipt=R)
t("dosya kontrolu FAIL -> durum fail, kosu kirmizi, link yok", rc == 1 and durum(g)["durum"] == "fail" and not list(csv.DictReader(open(g / "drive/OFIS/SIPARIS_LINKLER.csv")))[0]["linkler"], o)
g = kur(True)
okuma(g)
rc, o = kos(g, ek={"SAHTE_BOZ": "SIPARIS_LINKLER.csv"}, kaynak="etsy", receipt=R)
t("link listesi yazilamadi -> kosu yesil BITMEZ", rc != 0, o)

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

# --- depodaki anahtar + is akisi
ay = json.loads((KOK / "config/siparis_yeni.json").read_text(encoding="utf-8"))
t("depodaki anahtar true / false", isinstance(ay.get("acik"), bool), ay)
y = (KOK / ".github/workflows/siparis-yeni.yml").read_text(encoding="utf-8")
t("is akisi: girdi degerleri env / run'a girmez; Etsy anahtari yok; yazma yetkisi yok", "inputs." not in re.sub(r"(?m)^\s*#.*$", "", y) and "ETSY" not in re.sub(r"(?m)^\s*#.*$", "", y) and ": write" not in y)
sys.path.insert(0, str(KOK / "scripts/siparis_yeni"))
import girdi  # noqa: E402
sec = lambda k: [x.strip().strip('"') for x in re.search(rf"(?m)^\s+{k}: .*options: \[(.*)\]}}", y)[1].split(",")][1:]
t("form secenekleri = kabul edilen renk ve boylar", {x.casefold() for x in sec("renk")} == set(girdi.RENK) and tuple(sec("olcu")) == girdi.OLCU, (sec("renk"), sec("olcu")))
print("test_siparis", "FAIL" if HATA else "PASS")
sys.exit(1 if HATA else 0)
