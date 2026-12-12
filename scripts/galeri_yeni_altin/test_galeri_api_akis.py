#!/usr/bin/env python3
"""galeri-api.yml kabuk adimlari testi (CLAUDE.md HIZ VE KALITE 2: is akisi kabuk adimlari push oncesi yerelde sahte aracla ve is akisinin
kabuguyla; varsayilan `bash -e`, adimlar kendi `set -euo pipefail` satirini kosar). AG KAPALI (socket / urllib engelli; rclone, curl, gh,
wget PATH'te sahte). Sahte rclone: copy SRC DST [--files-from F] (rclone belgesi: --files-from listesindeki yollar kaynak kokune gore;
listede olup kaynakta olmayan dosya kopyalanmaz, is akisi sayi kapisi bunu yakalar), copyto, cat (yoksa cikis 3), mkdir (rclone belgesi:
"Make the path if it doesn't already exist"; varsa hata vermez), copy kaynagi yoksa cikis 3 (rclone "directory not found"), lsjson yok.
Betik cagrisi (galeri_api.py) adim metninde sahte betikle degistirilir (argv ve cikis kodu kontrol); log_suz.py, sir_koru.py ve
token_geri_yaz.sh GERCEK calisir.
Bilinen PASS: girdi kapisi (kuru / yazim / tek ilan), yeni kartlar indirilir (sayi = liste), yedek + token kilitten sonra, yazimda plan +
GIRDI ayni, BITTI / YARIM sabit kayitlari kilitten sonra indirilir (yoksa mkdir ile bos), always adiminda Drive API/BITTI ve
API/YARIM'e yazilir, betik argumanlari (kuru: --kuru; yazim: --confirm GALERI_API --plan --plan-damga --azami-ilan; --tek), KOD GITHUB_ENV'e,
cikti Drive'a, KOD 0 yesil. Bilinen FAIL: bozuk ilan listesi, tek ilan listede degil, yazimda onay / damga yok, kuruda confirm, bozuk
yedek damgasi, kaynakta olmayan ilan, eksik kart dosyasi, plan yok, GIRDI yok / farkli, KOD 1 kirmizi (cikti yine Drive'a), ciktida sir
-> Drive'a yazilmaz. Yapi: kilit token / yedek / plan indirmeden ve betikten once, yeni kart indirme kilitten once, izinler, tetik."""
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path


def _ag_yok(*a, **k):
    raise AssertionError("gercek ag acilmaya calisildi")


socket.socket = _ag_yok
socket.create_connection = _ag_yok
urllib.request.urlopen = _ag_yok

KOK = Path(__file__).resolve().parents[2]
YML = KOK / ".github" / "workflows" / "galeri-api.yml"
HATA = []
SAHTE_RCLONE = r'''#!/usr/bin/env python3
import os, shutil, sys
from pathlib import Path
kok = Path(os.environ["SAHTE_DRIVE"])
a = [x for x in sys.argv[1:] if x != "-q"]
open(os.environ["RCLONE_IZ"], "a").write(" ".join(a) + "\n")
def yol(x):
    return kok / x[len("gdrive:"):] if x.startswith("gdrive:") else Path(x)
k = a[0]
if k == "cat":
    p = yol(a[1]); sys.exit(sys.stdout.write(p.read_text()) and 0 if p.is_file() else 3)
if k == "mkdir":
    yol(a[1]).mkdir(parents=True, exist_ok=True); sys.exit(0)
if k == "copyto":
    s, d = yol(a[1]), yol(a[2])
    if not s.is_file():
        sys.exit(3)
    d.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(s, d); sys.exit(0)
if k == "copy":
    s, d = yol(a[1]), yol(a[2])
    ff = a[a.index("--files-from") + 1] if "--files-from" in a else None
    if not s.exists():
        sys.exit(3)
    liste = [x.strip() for x in open(ff) if x.strip()] if ff else [str(p.relative_to(s)) for p in s.rglob("*") if p.is_file()]
    for r in liste:
        if (s / r).is_file():
            (d / r).parent.mkdir(parents=True, exist_ok=True); shutil.copy2(s / r, d / r)
    sys.exit(0)
sys.exit(9)
'''
IL = "9200000001,9200000002"


def kontrol(ad, kosul, ayr=""):
    print(("PASS " if kosul else "FAIL ") + ad + ("" if kosul else f"  [{str(ayr)[:300]}]"), flush=True)
    if not kosul:
        HATA.append(ad)


def adimlar(yml):
    """'      - name: X' bloklarindan {ad: run metni} (yalniz 'run: |' bloklari, girinti 10 bosluk)."""
    out = {}
    for blok in yml.split("\n      - name: ")[1:]:
        ad = blok.split("\n", 1)[0].strip()
        m = re.search(r"\n        run: \|\n((?:          .*\n|\n)+)", blok + "\n")
        if m:
            out[ad] = "\n".join(x[10:] for x in m.group(1).splitlines())
    return out


_DIZIN = []


def kur(tmp):
    _DIZIN.append(tmp)
    b = tmp / "bin"; b.mkdir()
    (b / "rclone").write_text(SAHTE_RCLONE)
    for ad in ("curl", "gh", "wget"):
        (b / ad).write_text("#!/bin/sh\necho \"sahte $0: ag yok\" >&2\nexit 97\n")
    for p in b.iterdir():
        p.chmod(0o755)
    (tmp / "iz.txt").write_text("")
    d = tmp / "drive"
    for c, lid in (("ARIES_LEO", "9200000001"), ("CANCER_VIRGO", "9200000002")):
        for kart in ("W03_KISISEL", "W06_GENEL", "W07_MB", "W08_DB", "W09_PW", "W10_WP", "W11_CI"):
            p = d / f"OFIS/GALERI_YENI_ALTIN/{c}/46243503818_1/yeni/{c}_{kart}_YENI_TUM_ALTIN.jpg"
            p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(b"jpg " + kart.encode())
        y = d / f"ASTROLOVE/TEMP/POSTER_GALERI_V11_YEDEK/20261129_070727/{lid}_{c}/GALERI.json"
        y.parent.mkdir(parents=True, exist_ok=True); y.write_text("{}")
        p = d / f"OFIS/GALERI_DUZELTME_20261211/kart/{c}_W06_GENEL.jpg"   # duzen 9 (galeri duzeltme): duz klasor
        p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(b"jpg W06 duzen9")
    (d / "ASTROLOVE/TEMP/ETSY_TOKEN.json").write_text(json.dumps({"access_token": "SAHTE-ERISIM-0123456789abcdef"}))
    return b


def calisma(tmp):
    c = tmp / "c"
    (c / "scripts" / "etsy").mkdir(parents=True); (c / "data" / "galeri_yeni_altin").mkdir(parents=True)
    shutil.copytree(KOK / "scripts" / "guvenlik", c / "scripts" / "guvenlik")
    shutil.copy2(KOK / "scripts" / "etsy" / "token_geri_yaz.sh", c / "scripts" / "etsy" / "token_geri_yaz.sh")
    rows = ["cift,ilan_no,kart,rank,drive_yol,sha256,kaynak"]
    for c_, lid in (("ARIES_LEO", "9200000001"), ("CANCER_VIRGO", "9200000002")):
        for kart, r in (("W03_KISISEL", 3), ("W06_GENEL", 6), ("W07_MB", 7), ("W08_DB", 8), ("W09_PW", 9), ("W10_WP", 10), ("W11_CI", 11)):
            rows.append(f"{c_},{lid},{kart},{r},OFIS/GALERI_YENI_ALTIN/{c_}/46243503818_1/yeni/{c_}_{kart}_YENI_TUM_ALTIN.jpg,,test")
    (c / "data" / "galeri_yeni_altin" / "galeri_api_kaynak.csv").write_text("\n".join(rows) + "\n")
    (c / "data" / "galeri_duzeltme").mkdir(parents=True)
    (c / "data" / "galeri_duzeltme" / "galeri9_kaynak.csv").write_text("cift,ilan_no,kart,rank,drive_yol,sha256,kaynak\n" + "".join(
        f"{c_},{lid},W06_GENEL,4,OFIS/GALERI_DUZELTME_20261211/kart/{c_}_W06_GENEL.jpg,,test\n"
        for c_, lid in (("ARIES_LEO", "9200000001"), ("CANCER_VIRGO", "9200000002"))))
    return c


def kos(metin, tmp, cwd, env_ek, bas="-e"):
    ge = tmp / "github_env"; ge.touch()
    env = {"PATH": f"{tmp / 'bin'}:{os.environ['PATH']}", "HOME": str(tmp / "home"), "GITHUB_ENV": str(ge),
           "GITHUB_STEP_SUMMARY": str(tmp / "ozet.md"), "GITHUB_RUN_ID": "555", "RCLONE_IZ": str(tmp / "iz.txt"),
           "SAHTE_DRIVE": str(tmp / "drive"), "T": "gdrive:ASTROLOVE/TEMP", "O": "gdrive:OFIS/GALERI_YENI_ALTIN/API", "K": "555",
           "KAYNAK": "data/galeri_yeni_altin/galeri_api_kaynak.csv", "DZ": "11", "DZ_EK": ""}   # is akisi duzeyi env (duzen 11 varsayilan)
    for x in ge.read_text().splitlines():
        if "=" in x:
            k, v = x.split("=", 1); env[k] = v
    env.update(env_ek)
    return subprocess.run(["bash", *bas.split(), "-c", metin], cwd=cwd, env=env, capture_output=True, text=True, timeout=120)


def main():
    yml = YML.read_text(encoding="utf-8")
    A = adimlar(yml)
    for ad in ("Girdi kapisi", "Yeni kartlar (Drive, Etsy disi girdi; kilitten once)", "Yedek, plan, token (kilitten sonra)",
               "Galeri yeni altin (API)", "Token geri yaz + cikti Drive'a"):
        kontrol(f"adim var: {ad}", ad in A, sorted(A))
    # --- yapi
    ust = yml.split("\njobs:")[0]
    kontrol("tetik yalniz workflow_dispatch (push / schedule yok)", "workflow_dispatch" in ust and "push" not in ust and "schedule" not in ust)
    kontrol("izinler: contents read + actions read, concurrency yok", re.search(r"^permissions:\n  actions: read\n  contents: read\n", yml, re.M)
            is not None and "concurrency" not in yml)
    i = {k: yml.index(v) for k, v in (("kart", "- name: Yeni kartlar"), ("kilit", "python3 scripts/etsy/kilit_bekle.py"),
                                      ("yedek", "POSTER_GALERI_V11_YEDEK/$YD\" _in/yedek"), ("plan", "PLAN_GALERI_API.json\" _work/"),
                                      ("token", "rclone copyto \"$T/ETSY_TOKEN.json\" _work/ETSY_TOKEN.json"),
                                      ("betik", "python3 scripts/galeri_yeni_altin/galeri_api.py"))}
    kontrol("sira: yeni kart indirme < kilit < yedek / plan / token < betik", i["kart"] < i["kilit"] < i["yedek"] < i["plan"] < i["token"] < i["betik"], i)
    kontrol("sira: BITTI / YARIM indirme kilitten sonra, betikten once", i["kilit"] < yml.index('rclone copy "$O/$D" "_in/durum/$D"') < i["betik"])
    kontrol("kilit adimi GH_TOKEN ile, KILIT_T0 kilitten hemen sonra", "GH_TOKEN: ${{ github.token }}\n        run: |\n          python3 scripts/etsy/kilit_bekle.py\n"
            "          echo \"KILIT_T0=$(date +%s)\" >> \"$GITHUB_ENV\"" in yml)
    kontrol("cikti klasoru yeniden denemede ayri (K: run_id[_d<deneme>])", "K: ${{ github.run_id }}${{ github.run_attempt != '1' && format('_d{0}', github.run_attempt) || '' }}" in yml)
    kontrol("token geri yazimi ve cikti always()", "if: ${{ always() }}\n        run: |\n          set -uo pipefail\n          TOKEN_RC=0; OUT_RC=0; bash scripts/etsy/token_geri_yaz.sh" in yml)
    kontrol("rclone sabit surum (rclone_kur.sh)", "bash scripts/rclone_kur.sh" in yml and "install.sh" not in yml)

    # --- girdi kapisi
    for ad, env, bek in (
        ("kuru liste", dict(IL=IL, TK="", KURU="true", ONAY="", PD="", AI="0", YD="20261129_070727", PK="", PO=""), 0),
        ("yazim 2 ilan + pilot", dict(IL=IL, TK="", KURU="false", ONAY="GALERI_API", PD="555_0123456789ab", AI="5", YD="20261129_070727", PK="444", PO="444"), 0),
        ("yazim 2 ilan pilot onaysiz", dict(IL=IL, TK="", KURU="false", ONAY="GALERI_API", PD="555_0123456789ab", AI="5", YD="20261129_070727", PK="444", PO=""), 1),
        ("yazim 2 ilan pilot onayi farkli", dict(IL=IL, TK="", KURU="false", ONAY="GALERI_API", PD="555_0123456789ab", AI="5", YD="20261129_070727", PK="444", PO="445"), 1),
        ("yazim 2 ilan pilotsuz", dict(IL=IL, TK="", KURU="false", ONAY="GALERI_API", PD="555_0123456789ab", AI="5", YD="20261129_070727", PK="", PO=""), 1),
        ("yazim tek ilan pilotsuz", dict(IL=IL, TK="9200000001", KURU="false", ONAY="GALERI_API", PD="555_0123456789ab", AI="0", YD="20261129_070727", PK="", PO=""), 0),
        ("yazim tek elemanli liste pilotsuz", dict(IL="9200000001", TK="", KURU="false", ONAY="GALERI_API", PD="555_0123456789ab", AI="0", YD="20261129_070727", PK="", PO=""), 0),
        ("yazim pilot bozuk", dict(IL=IL, TK="", KURU="false", ONAY="GALERI_API", PD="555_0123456789ab", AI="0", YD="20261129_070727", PK="44a", PO="44a"), 1),
        ("tek ilan listede", dict(IL=IL, TK="9200000002", KURU="true", ONAY="", PD="", AI="0", YD="20261129_070727", PK="", PO=""), 0),
        ("bozuk liste", dict(IL="92,abc", TK="", KURU="true", ONAY="", PD="", AI="0", YD="20261129_070727", PK="", PO=""), 1),
        ("bos liste", dict(IL="", TK="", KURU="true", ONAY="", PD="", AI="0", YD="20261129_070727", PK="", PO=""), 1),
        ("tek ilan listede degil", dict(IL=IL, TK="9200000009", KURU="true", ONAY="", PD="", AI="0", YD="20261129_070727", PK="", PO=""), 1),
        ("tek ilan alt dize (920000000)", dict(IL=IL, TK="920000000", KURU="true", ONAY="", PD="", AI="0", YD="20261129_070727", PK="", PO=""), 1),
        ("yazim onaysiz", dict(IL=IL, TK="", KURU="false", ONAY="", PD="555_0123456789ab", AI="0", YD="20261129_070727", PK="", PO=""), 1),
        ("yazim damga bozuk", dict(IL=IL, TK="", KURU="false", ONAY="GALERI_API", PD="555", AI="0", YD="20261129_070727", PK="", PO=""), 1),
        ("kuru + confirm", dict(IL=IL, TK="", KURU="true", ONAY="GALERI_API", PD="", AI="0", YD="20261129_070727", PK="", PO=""), 1),
        ("yedek damga bozuk", dict(IL=IL, TK="", KURU="true", ONAY="", PD="", AI="0", YD="../x", PK="", PO=""), 1),
        ("azami ilan 3 hane", dict(IL=IL, TK="", KURU="true", ONAY="", PD="", AI="100", YD="20261129_070727", PK="", PO=""), 1),
        ("duzen 9 + 10 Ara yedegi", dict(IL=IL, TK="", KURU="true", ONAY="", PD="", AI="0", YD="20261210_205601", PK="", PO="", DZ="9"), 0),
        ("duzen 9 + 29 Kas yedegi", dict(IL=IL, TK="", KURU="true", ONAY="", PD="", AI="0", YD="20261129_070727", PK="", PO="", DZ="9"), 1),
        ("duzen 9 + baska yedek damgasi (DUSUK-6)", dict(IL=IL, TK="", KURU="true", ONAY="", PD="", AI="0", YD="20261211_010203", PK="", PO="", DZ="9"), 1),
        ("dogrula tek ilan duzen 9 (12 Ara)", dict(IL=IL, TK="9200000001", KURU="false", ONAY="GALERI_API", PD="555_0123456789ab", AI="0", YD="20261210_205601", PK="", PO="", DZ="9", DK="48866844279"), 0),
        ("dogrula tek_ilan yok", dict(IL=IL, TK="", KURU="false", ONAY="GALERI_API", PD="555_0123456789ab", AI="0", YD="20261210_205601", PK="", PO="", DZ="9", DK="48866844279"), 1),
        ("dogrula duzen 11", dict(IL=IL, TK="9200000001", KURU="false", ONAY="GALERI_API", PD="555_0123456789ab", AI="0", YD="20261129_070727", PK="", PO="", DZ="11", DK="48866844279"), 1),
        ("dogrula kuru=true", dict(IL=IL, TK="9200000001", KURU="true", ONAY="", PD="", AI="0", YD="20261210_205601", PK="", PO="", DZ="9", DK="48866844279"), 1),
        ("dogrula kosu bozuk", dict(IL=IL, TK="9200000001", KURU="false", ONAY="GALERI_API", PD="555_0123456789ab", AI="0", YD="20261210_205601", PK="", PO="", DZ="9", DK="../x"), 1),
        ('on kosu 2 ilan duzen 9 (12 Ara b)', dict(IL=IL, TK="", KURU="false", ONAY="GALERI_API", PD="555_0123456789ab", AI="0", YD="20261210_205601", PK="", PO="", DZ="9", KO="true"), 0),
        ('on kosu duzen 11', dict(IL=IL, TK="", KURU="false", ONAY="GALERI_API", PD="555_0123456789ab", AI="0", YD="20261129_070727", PK="", PO="", DZ="11", KO="true"), 1),
        ('on kosu kuru=true', dict(IL=IL, TK="", KURU="true", ONAY="", PD="", AI="0", YD="20261210_205601", PK="", PO="", DZ="9", KO="true"), 1),
        ('on kosu + dogrula', dict(IL=IL, TK="9200000001", KURU="false", ONAY="GALERI_API", PD="555_0123456789ab", AI="0", YD="20261210_205601", PK="", PO="", DZ="9", KO="true", DK="333"), 1),
        ('on kosu + on_kayit', dict(IL=IL, TK="", KURU="false", ONAY="GALERI_API", PD="555_0123456789ab", AI="0", YD="20261210_205601", PK="", PO="", DZ="9", KO="true", ONK="true"), 1),
        ('on kosu bozuk deger', dict(IL=IL, TK="", KURU="false", ONAY="GALERI_API", PD="555_0123456789ab", AI="0", YD="20261210_205601", PK="", PO="", DZ="9", KO="evet"), 1),
        ('duzen 9 yazim on_kayit yok', dict(IL=IL, TK="", KURU="false", ONAY="GALERI_API", PD="555_0123456789ab", AI="0", YD="20261210_205601", PK="444", PO="444", DZ="9"), 1),
        ('duzen 9 yazim on_kayit true', dict(IL=IL, TK="", KURU="false", ONAY="GALERI_API", PD="555_0123456789ab", AI="0", YD="20261210_205601", PK="444", PO="444", DZ="9", ONK="true"), 0),
        ('on_kayit kuru', dict(IL=IL, TK="", KURU="true", ONAY="", PD="", AI="0", YD="20261210_205601", PK="", PO="", DZ="9", ONK="true"), 1),
        ('on_kayit duzen 11', dict(IL=IL, TK="", KURU="false", ONAY="GALERI_API", PD="555_0123456789ab", AI="0", YD="20261129_070727", PK="444", PO="444", DZ="11", ONK="true"), 1),
        ("duzen 7", dict(IL=IL, TK="", KURU="true", ONAY="", PD="", AI="0", YD="20261210_205601", PK="", PO="", DZ="7"), 1),
        ("duzen bos", dict(IL=IL, TK="", KURU="true", ONAY="", PD="", AI="0", YD="20261210_205601", PK="", PO="", DZ=""), 1),
    ):
        tmp = Path(tempfile.mkdtemp(prefix="gak_")); kur(tmp)
        r = kos(A["Girdi kapisi"], tmp, tmp, env)
        kontrol(f"girdi kapisi {ad}: cikis {bek}", (r.returncode == 0) == (bek == 0), r.stderr[-200:] + r.stdout[-200:])

    # --- yeni kartlar
    def kart_adimi(il, sil=None):
        tmp = Path(tempfile.mkdtemp(prefix="gak_")); kur(tmp); c = calisma(tmp)
        if sil:
            (tmp / "drive" / sil).unlink()
        r = kos(A["Yeni kartlar (Drive, Etsy disi girdi; kilitten once)"], tmp, c, {"IL": il})
        return tmp, c, r
    tmp, c, r = kart_adimi(IL)
    n = len(list((c / "_in" / "dosya").rglob("*_YENI_TUM_ALTIN.jpg")))
    kontrol("yeni kartlar: 14 dosya indirildi, yedek listesi 2", r.returncode == 0 and n == 14
            and len((c / "_work" / "yedek.txt").read_text().splitlines()) == 2, (r.returncode, n, r.stderr[-300:]))
    tmp9 = Path(tempfile.mkdtemp(prefix="gak_")); kur(tmp9); c9 = calisma(tmp9)
    r9 = kos(A["Yeni kartlar (Drive, Etsy disi girdi; kilitten once)"], tmp9, c9, {"IL": IL, "KAYNAK": "data/galeri_duzeltme/galeri9_kaynak.csv"})
    kontrol("yeni kartlar duzen 9: 2 W06 dosyasi (duz klasor) indirildi", r9.returncode == 0
            and len(list((c9 / "_in" / "dosya").rglob("*.jpg"))) == 2 and "kapsam: 2 ilan, 2 kart" in r9.stdout, (r9.returncode, r9.stderr[-300:]))
    kontrol("yapi duzen 9: O ve KAYNAK duzene gore, ayri cikti klasoru",
            "O: ${{ inputs.duzen == '9' && 'gdrive:OFIS/GALERI_DUZELTME_20261211/API' || 'gdrive:OFIS/GALERI_YENI_ALTIN/API' }}" in yml
            and "KAYNAK: ${{ inputs.duzen == '9' && 'data/galeri_duzeltme/galeri9_kaynak.csv' || 'data/galeri_yeni_altin/galeri_api_kaynak.csv' }}" in yml
            and "DZ_EK: ${{ inputs.duzen == '9' && ' duzen9' || '' }}" in yml)
    _, _, r = kart_adimi("9200000001,9299999999")
    kontrol("yeni kartlar: kaynakta olmayan ilan -> FAIL", r.returncode != 0, r.stdout[-200:])
    _, _, r = kart_adimi(IL, sil="OFIS/GALERI_YENI_ALTIN/CANCER_VIRGO/46243503818_1/yeni/CANCER_VIRGO_W10_WP_YENI_TUM_ALTIN.jpg")
    kontrol("yeni kartlar: eksik dosya (13 != 14) -> FAIL", r.returncode != 0 and "indirilen kart 13" in r.stdout + r.stderr, r.stdout[-200:])

    # --- yedek, plan, token
    def yedek_adimi(kuru, girdi=None, plan=True, pk="", pilot=False):
        tmp, c, r0 = kart_adimi(IL)
        o = tmp / "drive" / "OFIS/GALERI_YENI_ALTIN/API/444"
        o.mkdir(parents=True)
        if plan:
            (o / "PLAN_GALERI_API.json").write_text("{}")
        if girdi is not None:
            (o / "GIRDI.txt").write_text(girdi + "\n")
        if pilot:
            (tmp / "drive" / "OFIS/GALERI_YENI_ALTIN/API/333").mkdir(parents=True)
            (tmp / "drive" / "OFIS/GALERI_YENI_ALTIN/API/333/RAPOR.json").write_text("{}")
        r = kos(A["Yedek, plan, token (kilitten sonra)"], tmp, c,
                dict(KURU=kuru, PD="444_0123456789ab", IL=IL, YD="20261129_070727", TK="", PK=pk))
        return tmp, c, r
    tmp, c, r = yedek_adimi("true")
    kontrol("durum: Drive'da BITTI / YARIM yokken mkdir ile bos olusur, indirme PASS", r.returncode == 0 and (c / "_in" / "durum" / "BITTI").is_dir()
            and (c / "_in" / "durum" / "YARIM").is_dir() and "mkdir gdrive:OFIS/GALERI_YENI_ALTIN/API/BITTI" in (tmp / "iz.txt").read_text(),
            (r.returncode, r.stderr[-300:]))
    tmp0, c0, r0 = kart_adimi(IL)
    for d_, f_ in (("BITTI", "9200000001.json"), ("YARIM", "9200000002.json")):
        q = tmp0 / "drive" / "OFIS/GALERI_YENI_ALTIN/API" / d_; q.mkdir(parents=True, exist_ok=True); (q / f_).write_text("{}")
    r0 = kos(A["Yedek, plan, token (kilitten sonra)"], tmp0, c0, dict(KURU="true", PD="", IL=IL, YD="20261129_070727", TK="", PK=""))
    kontrol("durum: Drive'daki BITTI ve YARIM kayitlari _in/durum'a indi", r0.returncode == 0 and (c0 / "_in/durum/BITTI/9200000001.json").is_file()
            and (c0 / "_in/durum/YARIM/9200000002.json").is_file() and "durum: BITTI 1, YARIM 1" in r0.stdout, (r0.returncode, r0.stdout[-300:]))
    kontrol("yedek: kuru, 2 GALERI.json + token + GIRDI.txt, plan aranmaz", r.returncode == 0 and len(list((c / "_in" / "yedek").rglob("GALERI.json"))) == 2
            and (c / "_work" / "ETSY_TOKEN.json").exists() and (c / "_out" / "GIRDI.txt").read_text().strip() == f"{IL} 20261129_070727"
            and "PLAN" not in (tmp / "iz.txt").read_text(), (r.returncode, r.stderr[-300:]))
    tmp, c, r = yedek_adimi("false", girdi=f"{IL} 20261129_070727")
    kontrol("yedek: yazim, plan + GIRDI ayni -> PASS", r.returncode == 0 and (c / "_work" / "PLAN_GALERI_API.json").exists(), r.stderr[-300:])
    tmp, c, r = yedek_adimi("false", girdi="9200000001 20261129_070727")
    kontrol("yedek: yazim, GIRDI farkli (ilan listesi) -> FAIL, token indirilmez", r.returncode != 0 and not (c / "_work" / "ETSY_TOKEN.json").exists(),
            r.stdout[-200:])
    tmp, c, r = yedek_adimi("false", girdi=None)
    kontrol("yedek: yazim, GIRDI yok -> FAIL", r.returncode != 0 and "GIRDI" in r.stdout + r.stderr, r.stdout[-200:])
    tmp, c, r = yedek_adimi("false", girdi=f"{IL} 20261129_070727", plan=False)
    tmp, c, r = yedek_adimi("false", girdi=f"{IL} 20261129_070727", pk="333", pilot=True)
    kontrol("yedek: yazim, pilot RAPOR.json indirildi", r.returncode == 0 and (c / "_work" / "PILOT_RAPOR.json").exists(), r.stderr[-300:])
    tmp, c, r = yedek_adimi("false", girdi=f"{IL} 20261129_070727", pk="333", pilot=False)
    kontrol("yedek: yazim, pilot RAPOR.json yok -> FAIL", r.returncode != 0 and "pilot" in r.stdout + r.stderr, r.stdout[-200:])
    tmp, c, r = yedek_adimi("false", girdi=f"{IL} 20261129_070727", plan=False)
    kontrol("yedek: yazim, plan yok -> FAIL", r.returncode != 0 and "PLAN_GALERI_API.json yok" in r.stdout + r.stderr, r.stdout[-200:])

    # yalniz dogrulama: onceki yazim kosusunun ilan kayitlari (KAPAK.json) _in/kapak'a iner; yoksa FAIL
    for ad_, var_ in (("var", True), ("yok", False)):
        tmp, c, r0 = kart_adimi(IL)
        o = tmp / "drive" / "OFIS/GALERI_YENI_ALTIN/API/444"; o.mkdir(parents=True)
        (o / "PLAN_GALERI_API.json").write_text("{}"); (o / "GIRDI.txt").write_text(f"{IL} 20261129_070727\n")
        if var_:
            q = tmp / "drive" / "OFIS/GALERI_YENI_ALTIN/API/333/ilanlar/9200000001_ARIES_LEO"; q.mkdir(parents=True); (q / "KAPAK.json").write_text("{}")
        r = kos(A["Yedek, plan, token (kilitten sonra)"], tmp, c, dict(KURU="false", PD="444_0123456789ab", IL=IL, YD="20261129_070727", TK="9200000001", PK="", DK="333"))
        kontrol(f"yedek: dogrula_kosu, onceki kosu ilan kayitlari {ad_}", (r.returncode == 0) == var_ and ((c / "_in/kapak/9200000001_ARIES_LEO/KAPAK.json").is_file() == var_),
                (r.returncode, r.stdout[-200:], r.stderr[-200:]))
    # yazim + on_kayit: Drive API/KAPAK_ON -> _in/kapak_on; yoksa FAIL
    for ad_, var_ in (("var", True), ("yok", False)):
        tmp, c, r0 = kart_adimi(IL)
        o = tmp / "drive" / "OFIS/GALERI_YENI_ALTIN/API/444"; o.mkdir(parents=True)
        (o / "PLAN_GALERI_API.json").write_text("{}"); (o / "GIRDI.txt").write_text(f"{IL} 20261129_070727\n")
        if var_:
            q = tmp / "drive" / "OFIS/GALERI_YENI_ALTIN/API/KAPAK_ON"; q.mkdir(parents=True); (q / "9200000001.json").write_text("{}")
        r = kos(A["Yedek, plan, token (kilitten sonra)"], tmp, c, dict(KURU="false", PD="444_0123456789ab", IL=IL, YD="20261129_070727", TK="", PK="", ONK="true"))
        kontrol(f"yedek: on_kayit, KAPAK_ON kayitlari {ad_}", (r.returncode == 0) == var_ and ((c / "_in/kapak_on/9200000001.json").is_file() == var_),
                (r.returncode, r.stdout[-200:], r.stderr[-200:]))
    # --- betik adimi (sahte betik) + cikti adimi
    kos_metin = A["Galeri yeni altin (API)"]
    kontrol("betik adimi: set +e, betik arka planda, sinyal iletimi (trap), KOD = betik cikisi", kos_metin.startswith("set +e")
            and "trap 'kill -TERM \"$P\"" in kos_metin and 'echo "KOD=$RC"' in kos_metin)
    # iptal: adim kabuguna SIGINT (Actions iptali) -> betige SIGTERM iletilir, kabuk betigi bekler, KOD = betik cikisi, log tam
    import signal as _sg, time as _tm
    tmp = Path(tempfile.mkdtemp(prefix="gak_")); kur(tmp); c = calisma(tmp)
    (c / "_out").mkdir(); (c / "_work").mkdir()
    sahte = tmp / "sahte_uzun.py"
    sahte.write_text("import signal, sys, time, pathlib\n"
                     "def h(n, f):\n    pathlib.Path(%r).write_text(f'sinyal {n}')\n    print('YARIM kaydi yazildi', flush=True); sys.exit(3)\n"
                     "signal.signal(signal.SIGTERM, h); signal.signal(signal.SIGINT, h)\n"
                     "print('basladi', flush=True); pathlib.Path(%r).write_text('1')\n"
                     "time.sleep(30); sys.exit(0)\n" % (str(tmp / "sinyal.txt"), str(tmp / "basladi.txt")))
    m = kos_metin.replace("python3 scripts/galeri_yeni_altin/galeri_api.py", f"python3 {sahte}")
    ge = tmp / "github_env"; ge.touch()
    env = {"PATH": f"{tmp / 'bin'}:{os.environ['PATH']}", "HOME": str(tmp / "home"), "GITHUB_ENV": str(ge), "O": "gdrive:X", "K": "555",
           "KURU": "true", "IL": IL, "TK": "", "PD": "", "AI": "0", "PO": "", "KILIT_T0": "1"}
    pr = subprocess.Popen(["bash", "-e", "-c", m], cwd=c, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    for _ in range(100):
        if (tmp / "basladi.txt").exists():
            break
        _tm.sleep(0.1)
    _tm.sleep(0.3); pr.send_signal(_sg.SIGINT)
    try:
        out, err = pr.communicate(timeout=20); rc = pr.returncode
    except subprocess.TimeoutExpired:
        pr.kill(); out, err = pr.communicate(); rc = "zaman asimi"
    kontrol("iptal: kabuga SIGINT -> betige SIGTERM, kabuk betigi bekler, KOD=3, log tam",
            (tmp / "sinyal.txt").exists() and (tmp / "sinyal.txt").read_text() == f"sinyal {int(_sg.SIGTERM)}"
            and "KOD=3" in ge.read_text() and "YARIM kaydi yazildi" in (c / "_work" / "kosu.log").read_text(),
            (rc, (tmp / "sinyal.txt").read_text() if (tmp / "sinyal.txt").exists() else "sinyal yok", ge.read_text(), out[-200:], err[-200:]))
    for ad, env, kod, bek_arg in (
        ("kuru", dict(KURU="true", PD="", IL=IL, TK="", AI="0", KILIT_T0="1700000000"), 0, ["--t0", "1700000000", "--azami-dk", "60", "--kuru"]),
        ("yazim (pilotlu)", dict(KURU="false", PD="444_0123456789ab", IL=IL, TK="", AI="3", KILIT_T0="1700000000", PO="333"), 1,
         ["--confirm", "GALERI_API", "--plan", "_work/PLAN_GALERI_API.json", "--plan-damga", "444_0123456789ab", "--azami-ilan", "3",
          "--pilot-rapor", "_work/PILOT_RAPOR.json", "--pilot-onay", "333"]),
        ("yazim tek ilan", dict(KURU="false", PD="444_0123456789ab", IL=IL, TK="9200000002", AI="0", KILIT_T0="1700000000"), 0,
         ["--tek", "9200000002", "--confirm"]),
        ("dogrula (12 Ara)", dict(KURU="false", PD="444_0123456789ab", IL=IL, TK="9200000001", AI="0", KILIT_T0="1700000000", DZ="9", DK="333",
                                  KAYNAK="data/galeri_duzeltme/galeri9_kaynak.csv"), 0,
         ["--plan", "_work/PLAN_GALERI_API.json", "--plan-damga", "444_0123456789ab", "--dogrula-kapak", "_in/kapak", "--tek", "9200000001",
          "--duzen", "9", "--alt-hedef", "data/galeri_duzeltme/alt_hedef9.csv"]),
        ("on kosu (12 Ara b)", dict(KURU="false", PD="444_0123456789ab", IL=IL, TK="", AI="0", KILIT_T0="1700000000", DZ="9", KO="true",
                                    KAYNAK="data/galeri_duzeltme/galeri9_kaynak.csv"), 0,
         ["--plan", "_work/PLAN_GALERI_API.json", "--plan-damga", "444_0123456789ab", "--kapak-on-al",
          "--duzen", "9", "--alt-hedef", "data/galeri_duzeltme/alt_hedef9.csv"]),
        ("yazim on kayit (12 Ara b)", dict(KURU="false", PD="444_0123456789ab", IL=IL, TK="9200000002", AI="0", KILIT_T0="1700000000", DZ="9", ONK="true",
                                           KAYNAK="data/galeri_duzeltme/galeri9_kaynak.csv"), 0,
         ["--tek", "9200000002", "--confirm", "--kapak-on-kayit", "_in/kapak_on", "--duzen", "9"]),
        ("kuru duzen 9", dict(KURU="true", PD="", IL=IL, TK="", AI="0", KILIT_T0="1700000000", DZ="9",
                              KAYNAK="data/galeri_duzeltme/galeri9_kaynak.csv"), 0,
         ["--duzen", "9", "--alt-hedef", "data/galeri_duzeltme/alt_hedef9.csv", "--kaynak", "data/galeri_duzeltme/galeri9_kaynak.csv", "--kuru"]),
    ):
        tmp = Path(tempfile.mkdtemp(prefix="gak_")); kur(tmp); c = calisma(tmp)
        (c / "_out").mkdir(); (c / "_work").mkdir()
        if "pilotlu" in ad:
            (c / "_work" / "PILOT_RAPOR.json").write_text("{}")
        sahte = tmp / "sahte_betik.py"
        sahte.write_text("import sys, json, pathlib\npathlib.Path(%r).write_text(json.dumps(sys.argv[1:]))\n"
                         "pathlib.Path('_out/RAPOR.md').write_text('# rapor\\n')\nprint('kosu satiri')\n"
                         "if '--confirm' in sys.argv:\n"
                         "    for d, f in (('BITTI', '9200000001.json'), ('YARIM', '9200000002.json')):\n"
                         "        pathlib.Path('_out', d).mkdir(exist_ok=True); pathlib.Path('_out', d, f).write_text('{}')\n"
                         "sys.exit(%d)\n" % (str(tmp / "argv.json"), kod))
        m = kos_metin.replace("python3 scripts/galeri_yeni_altin/galeri_api.py", f"python3 {sahte}")
        r = kos(m, tmp, c, env, bas="-e")
        argv = json.loads((tmp / "argv.json").read_text()) if (tmp / "argv.json").exists() else []
        s = " ".join(argv)
        kontrol(f"betik {ad}: argumanlar + KOD={kod} GITHUB_ENV", r.returncode == 0 and all(x in argv for x in bek_arg)
                and " ".join(bek_arg[:2]) in s and f"KOD={kod}" in (tmp / "github_env").read_text()
                and ("--tek" in argv) == bool(env["TK"]) and "--kayit-uzak gdrive:OFIS/GALERI_YENI_ALTIN/API/555" in s
                and ("--duzen 9 --alt-hedef data/galeri_duzeltme/alt_hedef9.csv" in s) == (env.get("DZ") == "9")
                and "--durum-dir _in/durum" in s
                and ("--pilot-rapor" in argv) == ("pilotlu" in ad)
                and ("--confirm" in argv) == ("--confirm" in bek_arg) and ("--dogrula-kapak" in argv) == ("dogrula" in ad)
                and ("--kapak-on-al" in argv) == ("on kosu" in ad) and ("--kapak-on-kayit" in argv) == ("on kayit" in ad),
                (r.returncode, argv, r.stderr[-200:]))
        r2 = kos(A["Token geri yaz + cikti Drive'a"], tmp, c, {}, bas="-e")
        dr = tmp / "drive" / "OFIS/GALERI_YENI_ALTIN/API/555"
        kontrol(f"cikti {ad}: Drive'a yazildi, log suzuldu, cikis {'0' if kod == 0 else '1 (kirmizi)'}",
                (dr / "RAPOR.md").exists() and any(p.name.startswith("kosu_") for p in dr.iterdir()) and (r2.returncode == 0) == (kod == 0),
                (r2.returncode, r2.stdout[-300:], r2.stderr[-300:]))
        api = tmp / "drive" / "OFIS/GALERI_YENI_ALTIN/API"
        yaz_ = "--confirm" in argv
        kontrol(f"cikti {ad}: BITTI / YARIM sabit kayitlari {'API/BITTI ve API/YARIM' if yaz_ else 'yok (kuru)'}",
                (api / "BITTI/9200000001.json").is_file() == yaz_ and (api / "YARIM/9200000002.json").is_file() == yaz_,
                (r2.stdout[-300:], sorted(str(x.relative_to(api)) for x in api.rglob("*.json"))))
    # sir: ciktida token degeri -> Drive'a yazilmaz
    tmp = Path(tempfile.mkdtemp(prefix="gak_")); kur(tmp); c = calisma(tmp)
    (c / "_out").mkdir(); (c / "_work").mkdir()
    shutil.copy2(tmp / "drive" / "ASTROLOVE/TEMP/ETSY_TOKEN.json", c / "_work" / "ETSY_TOKEN.json")
    (c / "_out" / "RAPOR.md").write_text("sizinti SAHTE-ERISIM-0123456789abcdef\n")
    (tmp / "github_env").write_text("KOD=0\n")
    r = kos(A["Token geri yaz + cikti Drive'a"], tmp, c, {}, bas="-e")
    kontrol("cikti: ciktida sir -> Drive'a yazilmaz, FAIL", r.returncode != 0 and not (tmp / "drive" / "OFIS/GALERI_YENI_ALTIN/API/555").exists(),
            (r.returncode, r.stdout[-200:]))
    # token yenilendiyse geri yazilir
    tmp = Path(tempfile.mkdtemp(prefix="gak_")); kur(tmp); c = calisma(tmp)
    (c / "_out").mkdir(); (c / "_work").mkdir()
    (c / "_work" / "ETSY_TOKEN.json").write_text(json.dumps({"access_token": "YENI-ERISIM-0123456789abcdef"}))
    (c / "_work" / "ETSY_TOKEN.json.updated").write_text("1")
    (c / "_out" / "RAPOR.md").write_text("ok\n"); (tmp / "github_env").write_text("KOD=0\n")
    r = kos(A["Token geri yaz + cikti Drive'a"], tmp, c, {}, bas="-e")
    kontrol("cikti: yenilenen token Drive'a geri yazildi", r.returncode == 0 and "YENI-ERISIM" in (tmp / "drive" / "ASTROLOVE/TEMP/ETSY_TOKEN.json").read_text(),
            (r.returncode, r.stdout[-200:]))

    print(f"SONUC: {'PASS' if not HATA else 'FAIL ' + str(len(HATA))}", flush=True)
    return 1 if HATA else 0


if __name__ == "__main__":
    try:
        rc = main()
    finally:
        for d in _DIZIN:
            shutil.rmtree(d, ignore_errors=True)
    sys.exit(rc)
