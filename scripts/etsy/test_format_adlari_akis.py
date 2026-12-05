#!/usr/bin/env python3
"""format-adlari.yml kabuk adimlari testi (test_fiyat_490_akis.py'den uyarlandi) (CLAUDE.md HIZ VE KALITE 2: is akisi kabuk adimlari push oncesi yerelde sahte aracla ve is akisinin
kabuguyla; varsayilan `bash -e`, adimlar kendi `set -euo pipefail` satirini kosar). test_galeri_api_akis.py deseni. AG KAPALI (socket /
urllib engelli; rclone, curl, gh, wget PATH'te sahte). Sahte rclone: copy SRC DST (kaynak yoksa cikis 3, rclone "directory not found"),
copyto (kaynak yoksa 3), cat (yoksa 3), mkdir (varsa hata vermez; rclone belgesi). Betik cagrisi (format_adlari.py) adim metninde sahte
betikle degistirilir (argv ve cikis kodu kontrol); log_suz.py, sir_koru.py ve token_geri_yaz.sh GERCEK calisir.
Bilinen PASS: girdi kapisi (kuru, kuru bos liste = 78, yazim tek ilan, yazim toplu + pilot), durum BITTI / YARIM kilitten sonra (yoksa bos),
yazimda plan + GIRDI ayni, pilot RAPOR indirilir, betik argumanlari (kuru / yazim / tek / pilot / hat-kok / kayit-uzak / durum-dir); siparis hatti girdisi (sahte git),
KOD GITHUB_ENV'e, cikti + BITTI / YARIM Drive'a, KOD 0 yesil, iptal sinyali betige iletilir.
Bilinen FAIL: bozuk liste, tek ilan listede degil, yazimda onay / damga yok, toplu pilotsuz / pilot onayi farkli, tek ilanda pilot verilmis,
kuruda confirm / damga, plan yok, GIRDI yok / farkli (token indirilmez), main'de hat dosyasi yok, pilot RAPOR yok, KOD 1
kirmizi (cikti yine Drive'a), ciktida sir -> Drive'a yazilmaz. Yapi: yalniz workflow_dispatch, izinler, concurrency yok, kilit token /
durum / plan indirmeden ve betikten once."""
import json
import os
import re
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path


def _ag_yok(*a, **k):
    raise AssertionError("gercek ag acilmaya calisildi")


socket.socket = _ag_yok
socket.create_connection = _ag_yok
urllib.request.urlopen = _ag_yok

KOK = Path(__file__).resolve().parents[2]
YML = KOK / ".github" / "workflows" / "format-adlari.yml"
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
    if not s.exists():
        sys.exit(3)
    for p in s.rglob("*"):
        if p.is_file():
            q = d / p.relative_to(s); q.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(p, q)
    sys.exit(0)
sys.exit(9)
'''
IL = "9300000001,9300000002"
_DIZIN = []


def kontrol(ad, kosul, ayr=""):
    print(("PASS " if kosul else "FAIL ") + ad + ("" if kosul else f"  [{str(ayr)[:300]}]"), flush=True)
    if not kosul:
        HATA.append(ad)


def adimlar(yml):
    out = {}
    for blok in yml.split("\n      - name: ")[1:]:
        ad = blok.split("\n", 1)[0].strip()
        m = re.search(r"\n        run: \|\n((?:          .*\n|\n)+)", blok + "\n")
        if m:
            out[ad] = "\n".join(x[10:] for x in m.group(1).splitlines())
    return out


def kur():
    tmp = Path(tempfile.mkdtemp(prefix="fada_"))
    _DIZIN.append(tmp)
    b = tmp / "bin"; b.mkdir()
    (b / "rclone").write_text(SAHTE_RCLONE)
    for ad in ("curl", "gh", "wget"):
        (b / ad).write_text("#!/bin/sh\necho \"sahte $0: ag yok\" >&2\nexit 97\n")
    for p in b.iterdir():
        p.chmod(0o755)
    (tmp / "iz.txt").write_text("")
    d = tmp / "drive"
    (d / "ASTROLOVE/TEMP").mkdir(parents=True)
    (d / "ASTROLOVE/TEMP/ETSY_TOKEN.json").write_text(json.dumps({"access_token": "SAHTE-ERISIM-0123456789abcdef"}))
    c = tmp / "c"
    (c / "scripts" / "etsy").mkdir(parents=True)
    shutil.copytree(KOK / "scripts" / "guvenlik", c / "scripts" / "guvenlik")
    shutil.copy2(KOK / "scripts" / "etsy" / "token_geri_yaz.sh", c / "scripts" / "etsy" / "token_geri_yaz.sh")
    return tmp, c


def kos(metin, tmp, cwd, env_ek, bas="-e"):
    ge = tmp / "github_env"; ge.touch()
    env = {"PATH": f"{tmp / 'bin'}:{os.environ['PATH']}", "HOME": str(tmp / "home"), "GITHUB_ENV": str(ge),
           "GITHUB_STEP_SUMMARY": str(tmp / "ozet.md"), "GITHUB_RUN_ID": "555", "RCLONE_IZ": str(tmp / "iz.txt"),
           "SAHTE_DRIVE": str(tmp / "drive"), "T": "gdrive:ASTROLOVE/TEMP", "O": "gdrive:OFIS/FORMAT_ADLARI", "K": "555"}
    for x in ge.read_text().splitlines():
        if "=" in x:
            k, v = x.split("=", 1); env[k] = v
    env.update(env_ek)
    return subprocess.run(["bash", *bas.split(), "-c", metin], cwd=cwd, env=env, capture_output=True, text=True, timeout=120)


def main():
    yml = YML.read_text(encoding="utf-8")
    A = adimlar(yml)
    for ad in ("Girdi kapisi", "Etsy kilidi (sira bekle, iptal yok)", "Durum, plan, token (kilitten sonra)", "Format adlari", "Siparis hatti girdisi (origin/main; Etsy disi, kilitten once)",
               "Token geri yaz + cikti Drive'a"):
        kontrol(f"adim var: {ad}", ad in A, sorted(A))
    ust = yml.split("\njobs:")[0]
    kontrol("tetik yalniz workflow_dispatch (push / schedule yok)", "workflow_dispatch" in ust and "push" not in ust and "schedule" not in ust)
    kontrol("izinler: actions read + contents read, concurrency yok",
            re.search(r"^permissions:\n  actions: read\n  contents: read\n", yml, re.M) is not None and "concurrency" not in yml)
    kontrol("kuru varsayilan true", re.search(r'kuru: \{description: "[^"]*", required: true, default: "true"\}', yml) is not None)
    i = {k: yml.index(v) for k, v in (("kilit", "python3 scripts/etsy/kilit_bekle.py"), ("durum", 'rclone copy "$O/$D" "_in/durum/$D"'),
                                      ("plan", "PLAN_FORMAT_ADLARI.json\" _work/"), ("token", "rclone copyto \"$T/ETSY_TOKEN.json\" _work/ETSY_TOKEN.json"),
                                      ("betik", "python3 scripts/etsy/format_adlari.py"))}
    kontrol("sira: kilit < durum < plan < token < betik", i["kilit"] < i["durum"] < i["plan"] < i["token"] < i["betik"], i)
    kontrol("kilit adimi GH_TOKEN ile, KILIT_T0 kilitten hemen sonra", "GH_TOKEN: ${{ github.token }}\n        run: |\n          python3 scripts/etsy/kilit_bekle.py\n"
            "          echo \"KILIT_T0=$(date +%s)\" >> \"$GITHUB_ENV\"" in yml)
    kontrol("token geri yazimi ve cikti always()", "if: ${{ always() }}\n        run: |\n          set -uo pipefail\n          TOKEN_RC=0; OUT_RC=0; bash scripts/etsy/token_geri_yaz.sh" in yml)
    kontrol("rclone sabit surum (rclone_kur.sh)", "bash scripts/rclone_kur.sh" in yml and "install.sh" not in yml)
    kontrol("cikti klasoru yeniden denemede ayri", "K: ${{ github.run_id }}${{ github.run_attempt != '1' && format('_d{0}', github.run_attempt) || '' }}" in yml)

    G = lambda **x: dict(dict(IL=IL, TK="", KURU="true", ONAY="", PD="", PK="", PO=""), **x)   # noqa: E731
    for ad, env, bek in (
        ("kuru liste", G(), 0),
        ("kuru bos liste (78)", G(IL=""), 0),
        ("yazim tek ilan", G(KURU="false", ONAY="FORMAT_ADLARI", PD="444_0123456789ab", TK="9300000001"), 0),
        ("yazim tek ilan, liste bos (78)", G(IL="", KURU="false", ONAY="FORMAT_ADLARI", PD="444_0123456789ab", TK="9300000001"), 0),
        ("yazim toplu + pilot", G(KURU="false", ONAY="FORMAT_ADLARI", PD="444_0123456789ab", PK="333", PO="333"), 0),
        ("yazim 78 (bos liste) + pilot", G(IL="", KURU="false", ONAY="FORMAT_ADLARI", PD="444_0123456789ab", PK="333", PO="333"), 0),
        ("yazim tek elemanli liste pilotsuz", G(IL="9300000001", KURU="false", ONAY="FORMAT_ADLARI", PD="444_0123456789ab"), 0),
        ("yazim toplu pilotsuz", G(KURU="false", ONAY="FORMAT_ADLARI", PD="444_0123456789ab"), 1),
        ("yazim 78 pilotsuz", G(IL="", KURU="false", ONAY="FORMAT_ADLARI", PD="444_0123456789ab"), 1),
        ("yazim toplu pilot onayi farkli", G(KURU="false", ONAY="FORMAT_ADLARI", PD="444_0123456789ab", PK="333", PO="334"), 1),
        ("yazim toplu pilot onaysiz", G(KURU="false", ONAY="FORMAT_ADLARI", PD="444_0123456789ab", PK="333"), 1),
        ("yazim tek ilanda pilot verilmis", G(KURU="false", ONAY="FORMAT_ADLARI", PD="444_0123456789ab", TK="9300000001", PK="333", PO="333"), 1),
        ("yazim onaysiz", G(KURU="false", PD="444_0123456789ab", TK="9300000001"), 1),
        ("yazim damga bozuk", G(KURU="false", ONAY="FORMAT_ADLARI", PD="444", TK="9300000001"), 1),
        ("tek ilan listede degil", G(KURU="false", ONAY="FORMAT_ADLARI", PD="444_0123456789ab", TK="9300000009"), 1),
        ("tek ilan alt dize", G(KURU="false", ONAY="FORMAT_ADLARI", PD="444_0123456789ab", TK="930000000"), 1),
        ("bozuk liste", G(IL="93,abc"), 1),
        ("kuru + confirm", G(ONAY="FORMAT_ADLARI"), 1),
        ("kuru + tek ilan", G(TK="9300000001"), 1),
        ("kuru + damga", G(PD="444_0123456789ab"), 1),
        ("kuru gecersiz", G(KURU="evet"), 1),
    ):
        tmp, c = kur()
        r = kos(A["Girdi kapisi"], tmp, tmp, env)
        kontrol(f"girdi kapisi {ad}: cikis {bek}", (r.returncode == 0) == (bek == 0), r.stderr[-200:] + r.stdout[-200:])

    def durum_adimi(kuru, girdi=None, plan=True, pk="", pilot=False, il=IL):
        tmp, c = kur()
        o = tmp / "drive" / "OFIS/FORMAT_ADLARI/444"
        o.mkdir(parents=True)
        if plan:
            (o / "PLAN_FORMAT_ADLARI.json").write_text("{}")
        if girdi is not None:
            (o / "GIRDI.txt").write_text(girdi + "\n")
        if pilot:
            (tmp / "drive" / "OFIS/FORMAT_ADLARI/333").mkdir(parents=True)
            (tmp / "drive" / "OFIS/FORMAT_ADLARI/333/RAPOR.json").write_text("{}")
        r = kos(A["Durum, plan, token (kilitten sonra)"], tmp, c, dict(KURU=kuru, PD="444_0123456789ab", IL=il, PK=pk))
        return tmp, c, r
    tmp, c, r = durum_adimi("true")
    kontrol("durum: Drive'da BITTI / YARIM yokken mkdir, bos indirme PASS, token + GIRDI, plan aranmaz", r.returncode == 0
            and (c / "_in/durum/BITTI").is_dir() and (c / "_in/durum/YARIM").is_dir() and (c / "_work/ETSY_TOKEN.json").exists()
            and (c / "_out/GIRDI.txt").read_text() == f"ilanlar={IL}\n" and "PLAN" not in (tmp / "iz.txt").read_text()
            and "mkdir gdrive:OFIS/FORMAT_ADLARI/BITTI" in (tmp / "iz.txt").read_text(), (r.returncode, r.stderr[-300:]))
    kontrol("durum: fiyat_490 BITTI / YARIM kilitten sonra _in/fiyat'a (bos klasor mkdir)", r.returncode == 0 and (c / "_in/fiyat/BITTI").is_dir()
            and (c / "_in/fiyat/YARIM").is_dir() and "copy gdrive:OFIS/FIYAT_490/BITTI _in/fiyat/BITTI" in (tmp / "iz.txt").read_text()
            and i["kilit"] < yml.index('rclone copy "gdrive:OFIS/FIYAT_490/$D"') < i["betik"], (r.returncode, r.stderr[-200:]))
    tmp0, c0 = kur()
    for d_, f_ in (("BITTI", "9300000001.json"), ("YARIM", "9300000002.json")):
        q = tmp0 / "drive" / "OFIS/FORMAT_ADLARI" / d_; q.mkdir(parents=True, exist_ok=True); (q / f_).write_text("{}")
    r0 = kos(A["Durum, plan, token (kilitten sonra)"], tmp0, c0, dict(KURU="true", PD="", IL=IL, PK=""))
    kontrol("durum: Drive BITTI ve YARIM kayitlari _in/durum'a indi", r0.returncode == 0 and (c0 / "_in/durum/BITTI/9300000001.json").is_file()
            and (c0 / "_in/durum/YARIM/9300000002.json").is_file() and "durum: BITTI 1, YARIM 1" in r0.stdout, (r0.returncode, r0.stdout[-300:]))
    tmp, c, r = durum_adimi("false", girdi=f"ilanlar={IL}")
    kontrol("yazim: plan + GIRDI ayni -> PASS", r.returncode == 0 and (c / "_work/PLAN_FORMAT_ADLARI.json").exists(), r.stderr[-300:])
    tmp, c, r = durum_adimi("false", girdi="ilanlar=", il="")
    kontrol("yazim: bos liste (78) GIRDI ayni -> PASS", r.returncode == 0, r.stderr[-300:])
    tmp, c, r = durum_adimi("false", girdi="ilanlar=9300000001")
    kontrol("yazim: GIRDI farkli (liste) -> FAIL, token indirilmez", r.returncode != 0 and not (c / "_work/ETSY_TOKEN.json").exists(), r.stdout[-200:])
    tmp, c, r = durum_adimi("false", girdi=None)
    kontrol("yazim: GIRDI yok -> FAIL", r.returncode != 0 and "GIRDI" in r.stdout + r.stderr, r.stdout[-200:])
    tmp, c, r = durum_adimi("false", girdi=f"ilanlar={IL}", plan=False)
    kontrol("yazim: plan yok -> FAIL", r.returncode != 0 and "PLAN_FORMAT_ADLARI.json yok" in r.stdout + r.stderr, r.stdout[-200:])
    tmp, c, r = durum_adimi("false", girdi=f"ilanlar={IL}", pk="333", pilot=True)
    kontrol("yazim: pilot RAPOR.json indirildi", r.returncode == 0 and (c / "_work/PILOT_RAPOR.json").exists(), r.stderr[-300:])
    tmp, c, r = durum_adimi("false", girdi=f"ilanlar={IL}", pk="333", pilot=False)
    kontrol("yazim: pilot RAPOR.json yok -> FAIL", r.returncode != 0 and "pilot" in r.stdout + r.stderr, r.stdout[-200:])

    # siparis hatti girdisi: sahte git (fetch: ag yok, 0; show FETCH_HEAD:<yol>: sahte main dosyasi; rev-parse)
    def hat_adimi(eksik=None):
        tmp, c = kur()
        m = tmp / "main"
        for f in ("scripts/siparis_onizle/kesit_olcum.py", "scripts/siparis_onizle/siparis_v2_on_denetim.py",
                  "scripts/siparis_onizle/siparis_v2_girdi.py", ".github/workflows/siparis-yardimci.yml"):
            if f != eksik:
                (m / f).parent.mkdir(parents=True, exist_ok=True); (m / f).write_text("icerik " + f + "\n")
        (tmp / "bin" / "git").write_text("#!/bin/sh\necho \"git $*\" >> \"$RCLONE_IZ\"\ncase \"$1\" in\n  fetch) exit 0;;\n"
                                         "  rev-parse) echo abc1234; exit 0;;\n  show) p=\"${2#FETCH_HEAD:}\"; [ -f \"$SAHTE_MAIN/$p\" ] && cat \"$SAHTE_MAIN/$p\" && exit 0; "
                                         "echo \"fatal: path\" >&2; exit 128;;\nesac\nexit 9\n")
        (tmp / "bin" / "git").chmod(0o755)
        r = kos(A["Siparis hatti girdisi (origin/main; Etsy disi, kilitten once)"], tmp, c, {"SAHTE_MAIN": str(m)})
        return tmp, c, r
    tmp, c, r = hat_adimi()
    kontrol("hat girdisi: main'den dort dosya _hat'a, fetch origin main", r.returncode == 0 and (c / "_hat/scripts/siparis_onizle/kesit_olcum.py").is_file()
            and (c / "_hat/scripts/siparis_onizle/siparis_v2_on_denetim.py").is_file() and (c / "_hat/scripts/siparis_onizle/siparis_v2_girdi.py").is_file()
            and (c / "_hat/.github/workflows/siparis-yardimci.yml").is_file() and "git fetch -q --depth=1 origin main" in (tmp / "iz.txt").read_text(),
            (r.returncode, r.stderr[-300:]))
    tmp, c, r = hat_adimi(eksik=".github/workflows/siparis-yardimci.yml")
    kontrol("hat girdisi: main'de dosya yok -> FAIL", r.returncode != 0, (r.returncode, r.stdout[-200:]))
    kontrol("sira: hat girdisi kilitten once", yml.index("- name: Siparis hatti girdisi") < yml.index("python3 scripts/etsy/kilit_bekle.py"))

    km = A["Format adlari"]
    kontrol("betik adimi: set +e, arka plan, trap, KOD = betik cikisi", km.startswith("set +e") and "trap 'kill -TERM \"$P\"" in km
            and 'echo "KOD=$RC"' in km)
    # iptal sinyali
    tmp, c = kur(); (c / "_out").mkdir(); (c / "_work").mkdir()
    sahte = tmp / "sahte_uzun.py"
    sahte.write_text("import signal, sys, time, pathlib\n"
                     "def h(n, f):\n    pathlib.Path(%r).write_text(f'sinyal {n}')\n    print('durdu', flush=True); sys.exit(3)\n"
                     "signal.signal(signal.SIGTERM, h); signal.signal(signal.SIGINT, h)\n"
                     "print('basladi', flush=True); pathlib.Path(%r).write_text('1')\n"
                     "time.sleep(30); sys.exit(0)\n" % (str(tmp / "sinyal.txt"), str(tmp / "basladi.txt")))
    m = km.replace("python3 scripts/etsy/format_adlari.py", f"python3 {sahte}")
    ge = tmp / "github_env"; ge.touch()
    env = {"PATH": f"{tmp / 'bin'}:{os.environ['PATH']}", "HOME": str(tmp / "home"), "GITHUB_ENV": str(ge), "O": "gdrive:X", "K": "555",
           "GITHUB_RUN_ID": "555", "KURU": "true", "IL": IL, "TK": "", "PD": "", "PO": "", "KILIT_T0": "1"}
    pr = subprocess.Popen(["bash", "-e", "-c", m], cwd=c, env=env, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
    for _ in range(100):
        if (tmp / "basladi.txt").exists():
            break
        time.sleep(0.1)
    time.sleep(0.3); pr.send_signal(signal.SIGINT)
    try:
        out, err = pr.communicate(timeout=20); rc = pr.returncode
    except subprocess.TimeoutExpired:
        pr.kill(); out, err = pr.communicate(); rc = "zaman asimi"
    kontrol("iptal: kabuga SIGINT -> betige SIGTERM, kabuk bekler, KOD=3", (tmp / "sinyal.txt").exists()
            and (tmp / "sinyal.txt").read_text() == f"sinyal {int(signal.SIGTERM)}" and "KOD=3" in ge.read_text(),
            (rc, ge.read_text(), out[-200:], err[-200:]))
    for ad, env, kod, bek in (
        ("kuru", dict(KURU="true", PD="", IL=IL, TK="", PO="", KILIT_T0="1700000000"), 0,
         ["--kuru", "--ilanlar", IL, "--hat-kok", "_hat", "--fiyat-durum", "_in/fiyat", "--t0", "1700000000", "--azami-dk", "60", "--kosu", "555"]),
        ("kuru 78 (liste bos)", dict(KURU="true", PD="", IL="", TK="", PO="", KILIT_T0="1"), 0, ["--kuru"]),
        ("yazim pilotlu", dict(KURU="false", PD="444_0123456789ab", IL=IL, TK="", PO="333", KILIT_T0="1"), 1,
         ["--confirm", "FORMAT_ADLARI", "--plan", "_work/PLAN_FORMAT_ADLARI.json", "--plan-damga", "444_0123456789ab", "--pilot-rapor",
          "_work/PILOT_RAPOR.json", "--pilot-onay", "333"]),
        ("yazim tek", dict(KURU="false", PD="444_0123456789ab", IL=IL, TK="9300000002", PO="", KILIT_T0="1"), 0,
         ["--tek", "9300000002", "--confirm", "FORMAT_ADLARI"]),
    ):
        tmp, c = kur(); (c / "_out").mkdir(); (c / "_work").mkdir()
        shutil.copy2(tmp / "drive" / "ASTROLOVE/TEMP/ETSY_TOKEN.json", c / "_work" / "ETSY_TOKEN.json")
        if "pilotlu" in ad:
            (c / "_work" / "PILOT_RAPOR.json").write_text("{}")
        sahte = tmp / "sahte_betik.py"
        sahte.write_text("import sys, json, pathlib\npathlib.Path(%r).write_text(json.dumps(sys.argv[1:]))\n"
                         "pathlib.Path('_out/RAPOR.md').write_text('# rapor\\n')\nprint('kosu satiri')\n"
                         "if '--confirm' in sys.argv:\n"
                         "    for d, f in (('BITTI', '9300000001.json'), ('YARIM', '9300000002.json')):\n"
                         "        pathlib.Path('_out', d).mkdir(exist_ok=True); pathlib.Path('_out', d, f).write_text('{}')\n"
                         "sys.exit(%d)\n" % (str(tmp / "argv.json"), kod))
        m = km.replace("python3 scripts/etsy/format_adlari.py", f"python3 {sahte}")
        r = kos(m, tmp, c, env)
        argv = json.loads((tmp / "argv.json").read_text()) if (tmp / "argv.json").exists() else []
        s = " ".join(argv)
        kontrol(f"betik {ad}: argumanlar + KOD={kod}", r.returncode == 0 and all(x in argv for x in bek) and f"KOD={kod}" in (tmp / "github_env").read_text()
                and ("--tek" in argv) == bool(env["TK"]) and ("--ilanlar" in argv) == bool(env["IL"])
                and "--kayit-uzak gdrive:OFIS/FORMAT_ADLARI/555" in s and "--durum-dir _in/durum" in s
                and ("--pilot-rapor" in argv) == ("pilotlu" in ad) and argv[argv.index("--hat-kok") + 1] == "_hat",
                (r.returncode, argv, r.stderr[-200:]))
        r2 = kos(A["Token geri yaz + cikti Drive'a"], tmp, c, {})
        dr = tmp / "drive" / "OFIS/FORMAT_ADLARI/555"
        kontrol(f"cikti {ad}: Drive'a yazildi, log suzuldu, cikis {'0' if kod == 0 else '1 (kirmizi)'}",
                (dr / "RAPOR.md").exists() and any(p.name.startswith("kosu_") for p in dr.iterdir()) and (r2.returncode == 0) == (kod == 0),
                (r2.returncode, r2.stdout[-300:], r2.stderr[-300:]))
        api = tmp / "drive" / "OFIS/FORMAT_ADLARI"
        yaz_ = "--confirm" in argv
        kontrol(f"cikti {ad}: BITTI / YARIM sabit kayitlari {'yazildi' if yaz_ else 'yok (kuru)'}",
                (api / "BITTI/9300000001.json").is_file() == yaz_ and (api / "YARIM/9300000002.json").is_file() == yaz_)
    tmp, c = kur(); (c / "_out").mkdir(); (c / "_work").mkdir()
    shutil.copy2(tmp / "drive" / "ASTROLOVE/TEMP/ETSY_TOKEN.json", c / "_work" / "ETSY_TOKEN.json")
    (c / "_out" / "RAPOR.md").write_text("sizinti SAHTE-ERISIM-0123456789abcdef\n")
    (tmp / "github_env").write_text("KOD=0\n")
    r = kos(A["Token geri yaz + cikti Drive'a"], tmp, c, {})
    kontrol("cikti: ciktida sir -> Drive'a yazilmaz, FAIL", r.returncode != 0 and not (tmp / "drive" / "OFIS/FORMAT_ADLARI/555").exists(), (r.returncode, r.stdout[-200:]))
    tmp, c = kur(); (c / "_out").mkdir(); (c / "_work").mkdir()
    (c / "_work" / "ETSY_TOKEN.json").write_text(json.dumps({"access_token": "YENI-ERISIM-0123456789abcdef"}))
    (c / "_work" / "ETSY_TOKEN.json.updated").write_text("1")
    (c / "_out" / "RAPOR.md").write_text("ok\n"); (tmp / "github_env").write_text("KOD=0\n")
    r = kos(A["Token geri yaz + cikti Drive'a"], tmp, c, {})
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
