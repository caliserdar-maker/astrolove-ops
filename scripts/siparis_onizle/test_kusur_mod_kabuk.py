#!/usr/bin/env python3
"""O2 (4 Ara 2026) test (c): siparis-yardimci.yml senaryo / kusur kapilari, GERCEK adim metni (yaml'dan) bash -e ile, sahte araclarla
(rclone, curl, gh, jq disi ag araci; motor python sahte ve cagrisi kaydedilir). Plan K2 ek esigi: sahte kapaliyken (mod sahte_ornek degil ya da
receipt dolu) senaryo / kusur girdisi verilen kosu Etsy / Drive okumasindan ONCE exit 1.
1) siparis_v2 isinin "O2 senaryo / kusur mod kapisi" adimi: ilk adim (checkout'tan hemen sonra; rclone, gizli anahtar, Girdi'den ONCE);
   kabul / ret tablosu (mod, receipt, renk, kimlik, katalog, gerekli senaryo); retlerde rclone / curl / gh cagrisi 0 ve GITHUB_ENV'e yazim yok.
2) "O2 kusur uygula" adimi: Uret ile Kapilar arasinda; yanlis mod / receipt / renk -> motor python cagrilmadan exit 1; if: env.KUSUR.
3) is if satirlari: siparis_v2 ailesi disindaki her is senaryo / kusur verilince atlanir; o2_girdi_kapisi o durumda calisir ve exit 1.
4) girdi tanimlari: senaryo, kusur var; girdi sayisi <= 25 (GitHub changelog 2025-12-04).
5) kusur_uygula.py'nin kendi mod kapisi (savunma): gercek betik MOD=siparis_v2 / receipt ile cikis 1, dosyaya dokunmaz.
Kullanim: python3 scripts/siparis_onizle/test_kusur_mod_kabuk.py -> SONUC n/n PASS (cikis 1 = FAIL)"""
import hashlib
import json
import os
import socket
import urllib.request
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml


def _ag_yok(*a, **k):
    raise AssertionError("gercek ag acilmaya calisildi")


# TEST AGI (CLAUDE.md:124; emsal scripts/ops/test_workflows.py:15-35): ad yamalari + denetim kancasi (AF_UNIX haric)
socket.socket.connect = _ag_yok
socket.socket.connect_ex = _ag_yok
socket.socket.sendto = _ag_yok
socket.create_connection = _ag_yok
socket.getaddrinfo = _ag_yok
urllib.request.urlopen = _ag_yok


def _ag_kanca(olay, arg):
    if olay in ("socket.connect", "socket.sendto", "socket.sendmsg"):
        if getattr(arg[0], "family", None) == getattr(socket, "AF_UNIX", -1):
            return
        raise AssertionError("gercek ag acilmaya calisildi: " + olay)
    if olay in ("socket.getaddrinfo", "socket.gethostbyname", "socket.gethostbyaddr", "socket.getnameinfo"):
        raise AssertionError("gercek ag acilmaya calisildi: " + olay)


sys.addaudithook(_ag_kanca)

KOK = Path(__file__).resolve().parents[2]
YML = KOK / ".github" / "workflows" / "siparis-yardimci.yml"
WF = yaml.safe_load(YML.read_text(encoding="utf-8"))
ON = WF.get("on") or WF.get(True)
GIR = ON["workflow_dispatch"]["inputs"]
IS = WF["jobs"]["siparis_v2"]["steps"]
SONUC = []
D = Path(tempfile.mkdtemp(prefix="o2kabuk_"))


def kontrol(ad, kosul, ayrinti=""):
    SONUC.append(bool(kosul))
    print(("PASS " if kosul else "FAIL ") + ad + ("" if kosul else f"  [{ayrinti}]"))


def ara(bas):
    a = [i for i, s in enumerate(IS) if s.get("name", "").startswith(bas)]
    return a[0] if len(a) == 1 else None


def sahte_bin():
    b = D / "bin"; b.mkdir(exist_ok=True)
    for arac in ("rclone", "curl", "gh", "wget"):
        (b / arac).write_text(f"#!/bin/bash\necho \"{arac} $*\" >> {D}/cagri.log\nexit 0\n"); (b / arac).chmod(0o755)
    mp = D / "motorpy"; mp.write_text(f"#!/bin/bash\necho \"motorpy $*\" >> {D}/cagri.log\necho \"KUSUR $3 {{}}\"\nexit 0\n"); mp.chmod(0o755)
    return b, mp


BIN, MOTORPY = sahte_bin()


def kos(adim, env_, receipt="", ek=None):
    m = adim["run"].replace("/home/claude/blender/venv/bin/python", str(MOTORPY)).replace("/tmp/g/", f"{D}/g/")
    (D / "g").mkdir(exist_ok=True)
    (D / "adim.sh").write_text(m); (D / "olay.json").write_text(json.dumps({"inputs": {"receipt": receipt}}))
    (D / "genv").write_text(""); (D / "cagri.log").write_text("")
    env = {k: v for k, v in os.environ.items() if k not in ("GITHUB_ENV", "SENARYO", "KUSUR", "MOD", "RENK")}
    env.update(env_); env.update(ek or {})
    env.update(PATH=f"{BIN}:{env['PATH']}", GITHUB_ENV=str(D / "genv"), GITHUB_EVENT_PATH=str(D / "olay.json"))
    r = subprocess.run(["bash", "--noprofile", "--norc", "-e", str(D / "adim.sh")], cwd=KOK, capture_output=True, text=True, env=env, timeout=60)
    return r.returncode, (D / "genv").read_text(), (D / "cagri.log").read_text(), r.stdout + r.stderr


# 4) girdiler
kontrol("girdi senaryo ve kusur tanimli, varsayilan bos", GIR.get("senaryo", {}).get("default") == "" and GIR.get("kusur", {}).get("default") == "", "")
kontrol(f"girdi sayisi <= 25 ({len(GIR)})", len(GIR) <= 25, str(len(GIR)))

# 0) siparis_v2 isinin O2 disi adimlari 27adc334 (PR #79 basi) ile ayni sirada ve eksiksiz (inceleme YUKSEK 1: motor checkout silinmisti)
TABAN = [("actions/checkout@v4", None, None), ("actions/checkout@v4", "mg", "aed20f78e8335a1bcb150e44903c2e2b94cf59bf"),
         "rclone (motor SISTEM python3 ile, uretimle ayni)", ("actions/setup-python@v5", None, None), "olcum ortami", "rclone.conf",
         "Girdi (KISISEL.json) + maske", "Kaynak + motor ortami (siparis-giris yeni isi ile ayni)",
         "Uret (MB HALKA_DUZELT=1; PW onayli db_pw yolu, HALKA_DUZELT kapali)", "Kapilar", "Gizli V2 klasorune yaz + dogrula", (None, None, None)]
kimlik = [s.get("name") or (s.get("uses"), (s.get("with") or {}).get("path"), (s.get("with") or {}).get("ref")) for s in IS]
kontrol("siparis_v2: O2 disi adimlar taban (27adc334) ile ayni sira ve eksiksiz",
        [k for k in kimlik if not (isinstance(k, str) and k.startswith("O2 "))] == TABAN, kimlik)
kontrol("siparis_v2: motor checkout (aed20f78, path mg) var", any(s.get("uses") == "actions/checkout@v4" and (s.get("with") or {}).get("path") == "mg"
        and (s.get("with") or {}).get("ref", "").startswith("aed20f78") for s in IS), "yok")
kontrol("siparis_v2: O2 adimlari yalniz mod kapisi + kusur uygula", sorted(k for k in kimlik if isinstance(k, str) and k.startswith("O2 "))
        == sorted(["O2 senaryo / kusur mod kapisi (rclone, gizli anahtar ve Drive okumasindan ONCE)", "O2 kusur uygula (yalniz sahte_ornek; Uret ile Kapilar arasi)"]), kimlik)

# 1) mod kapisi adimi: yer
i_kapi = ara("O2 senaryo / kusur mod kapisi")
i_ilk_rclone = min(i for i, s in enumerate(IS) if "rclone" in s.get("run", "") or "secrets." in json.dumps(s.get("env") or {}))
i_girdi = ara("Girdi (KISISEL.json)")
kontrol("mod kapisi adimi var ve tek", i_kapi is not None, "yok")
kontrol("mod kapisi ilk checkout'tan hemen sonra, ilk rclone / gizli anahtar / Girdi adimindan ONCE",
        i_kapi is not None and i_kapi == 1 and i_kapi < i_ilk_rclone and i_kapi < i_girdi, f"kapi {i_kapi} rclone {i_ilk_rclone} girdi {i_girdi}")
kapi = IS[i_kapi]
kontrol("mod kapisi adiminda kosul (if) yok: her zaman calisir", "if" not in kapi, kapi.get("if"))
kenv = kapi.get("env") or {}
kontrol("mod kapisi girdileri inputs'tan (mod, senaryo, kusur, renk)", kenv.get("MOD") == "${{ inputs.mod }}" and kenv.get("SEN") == "${{ inputs.senaryo }}"
        and kenv.get("KUS") == "${{ inputs.kusur }}" and kenv.get("RK") == "${{ inputs.renk }}", kenv)
TABLO = [  # (mod, senaryo, kusur, renk, receipt, beklenen cikis, beklenen GITHUB_ENV); receipt verili: ilk adim GECER, reddi Girdi adimi
           # SIPARIS_IZI notundan sonra yapar (KARARLAR_242 inceleme ORTA 1; ret testi test_ilan_hat_bagi R "O2 ...")
    ("sahte_ornek", "", "", "MIDNIGHT_BLUE", "", 0, ""),
    ("siparis_v2", "", "", "MIDNIGHT_BLUE", "900000001", 0, ""),
    ("sahte_ornek", "C04", "", "MIDNIGHT_BLUE", "", 0, ""),
    ("sahte_ornek", "", "A2", "MIDNIGHT_BLUE", "", 0, ""),
    ("sahte_ornek", "C06", "F2", "MIDNIGHT_BLUE", "", 0, ""),
    ("sahte_ornek", "N00", "YK1", "MIDNIGHT_BLUE", "", 0, ""),
    ("siparis_v2", "C04", "", "MIDNIGHT_BLUE", "900000001", 0, ""),
    ("siparis_v2", "", "A2", "MIDNIGHT_BLUE", "900000001", 0, ""),
    ("siparis_v2", "", "A2", "MIDNIGHT_BLUE", "", 1, ""),
    ("pw_ornek", "", "A2", "PURE_WHITE", "", 1, ""),
    ("pw_ornek", "C04", "", "PURE_WHITE", "", 1, ""),
    ("kosu_sil", "", "A2", "MIDNIGHT_BLUE", "", 1, ""),
    ("sahte_ornek", "C04", "", "MIDNIGHT_BLUE", "900000001", 0, ""),
    ("sahte_ornek", "", "A2", "MIDNIGHT_BLUE", "900000001", 0, ""),
    ("sahte_ornek", "", "A2", "PURE_WHITE", "", 1, ""),
    ("sahte_ornek", "ZZ9", "", "MIDNIGHT_BLUE", "", 1, ""),
    ("sahte_ornek", "c04", "", "MIDNIGHT_BLUE", "", 1, ""),
    ("sahte_ornek", "C04;id", "", "MIDNIGHT_BLUE", "", 1, ""),
    ("sahte_ornek", "", "Z9", "MIDNIGHT_BLUE", "", 1, ""),
    ("sahte_ornek", "", "A2 ", "MIDNIGHT_BLUE", "", 1, ""),
    ("sahte_ornek", "", "F2", "MIDNIGHT_BLUE", "", 1, ""),             # F2 C06 ister
    ("sahte_ornek", "S00", "YK1", "MIDNIGHT_BLUE", "", 1, ""),         # YK1 N00 ister
    ("sahte_ornek", "C04", "A2", "MIDNIGHT_BLUE", "", 0, ""),
]
for mod, sen, kus, rk, rc_, bek, benv in TABLO:
    ek = dict(MOD=mod, SEN=sen, KUS=kus, RK=rk)
    c, genv, cagri, out = kos(kapi, ek, receipt=rc_)
    yaz = "|".join(sorted(s for s in genv.splitlines() if s))
    ad = f"mod kapisi: mod={mod} senaryo={sen or '-'} kusur={kus or '-'} renk={rk} receipt={'dolu' if rc_ else 'bos'} -> cikis {bek}"
    kontrol(ad + " (GITHUB_ENV'e yazmaz: KARARLAR_242)", c == bek and yaz == "" and cagri == "", f"cikis {c} env {yaz!r} cagri {cagri!r} {out[-200:]}")
    if rc_:
        kontrol("  receipt maskeli (::add-mask::) ve acik yazilmadi", "::add-mask::" + rc_ in out and out.replace("::add-mask::" + rc_, "").count(rc_) == 0, out[-200:])

# 2) kusur adimi
i_uret, i_kus, i_kapilar = ara("Uret (MB"), ara("O2 kusur uygula"), ara("Kapilar")
kontrol("kusur adimi Uret ile Kapilar arasinda", None not in (i_uret, i_kus, i_kapilar) and i_uret + 1 == i_kus and i_kus + 1 == i_kapilar,
        (i_uret, i_kus, i_kapilar))
kus = IS[i_kus]
kontrol("kusur adimi yalniz KUSUR dolu VE mod=sahte_ornek iken (KARARLAR_242)", kus.get("if") == "${{ env.KUSUR != '' && inputs.mod == 'sahte_ornek' }}", kus.get("if"))
kontrol("kusur adimi HALKA_KAPI_ATLA'yi repo degiskeninden okur", (kus.get("env") or {}).get("HKA") == "${{ vars.HALKA_KAPI_ATLA }}", kus.get("env"))
for mod, rc_, rk, kim, bek, ad in (("sahte_ornek", "", "MIDNIGHT_BLUE", "A2", 0, "sahte_ornek dogru -> motor python cagrilir"),
                                   ("siparis_v2", "", "MIDNIGHT_BLUE", "A2", 1, "siparis_v2"),
                                   ("pw_ornek", "", "MIDNIGHT_BLUE", "A2", 1, "pw_ornek"),
                                   ("sahte_ornek", "900000001", "MIDNIGHT_BLUE", "A2", 1, "receipt dolu"),
                                   ("sahte_ornek", "", "PURE_WHITE", "A2", 1, "PURE_WHITE"),
                                   ("sahte_ornek", "", "MIDNIGHT_BLUE", "", 1, "KUSUR bos"),
                                   ("sahte_ornek", "", "MIDNIGHT_BLUE", "A2", 1, "HALKA_KAPI_ATLA=1")):
    (D / "g" / "kusur.log").parent.mkdir(exist_ok=True); (D / "g" / "kusur.log").write_text("KUSUR A2 {}\n")
    c, _, cagri, out = kos(kus, dict(MOD=mod, RENK=rk, KUSUR=kim, CIFT="CANCER_LEO", HKA="1" if "ATLA" in ad else ""), receipt=rc_)
    cagrildi = "motorpy" in cagri
    kontrol(f"kusur adimi: {ad} -> cikis {bek}, motor python {'cagrilir' if not bek else 'CAGRILMAZ'}",
            c == bek and cagrildi == (bek == 0) and "rclone" not in cagri, f"cikis {c} cagri {cagri!r} {out[-200:]}")
    if not bek:
        kontrol("  kusur_uygula /tmp/is, kimlik ve --ref ile cagrilir", "kusur_uygula.py" in cagri and " A2 --ref " in cagri, cagri)

gir = IS[ara("Girdi (KISISEL.json)")]
kontrol("Girdi adimi senaryo / kusur'u inputs'tan alir ve ret satiri Drive okumasindan ONCE",
        (gir.get("env") or {}).get("SEN") == "${{ inputs.senaryo }}" and (gir.get("env") or {}).get("KUS") == "${{ inputs.kusur }}"
        and gir["run"].index('[ "${MOD:-}" = "sahte_ornek" ] && [ -z "$RC_" ] ||') < gir["run"].index("rclone lsf"), "yok / sira")

# 3) is if satirlari
aile = ("siparis_v2", "o2_girdi_kapisi", "siparis_v2_on_denetim")      # 5 Ara (R-84-2): on denetim isi siparis_v2 ailesinde (if ayni, asagida)
kontrol("siparis_v2_on_denetim if'i siparis_v2 ile ayni ve siparis_v2 needs ile bagli", WF["jobs"].get("siparis_v2_on_denetim", {}).get("if")
        == WF["jobs"]["siparis_v2"]["if"] and WF["jobs"]["siparis_v2"].get("needs") == "siparis_v2_on_denetim", WF["jobs"].get("siparis_v2_on_denetim", {}).get("if"))
for ad, j in WF["jobs"].items():
    if ad in aile:
        continue
    k = str(j.get("if", "")).replace(" ", "")
    kontrol(f"is {ad}: senaryo / kusur verilince atlanir", "inputs.senaryo==''" in k and "inputs.kusur==''" in k, k)
g = WF["jobs"].get("o2_girdi_kapisi") or {}
k = str(g.get("if", "")).replace(" ", "")
kontrol("o2_girdi_kapisi: senaryo / kusur ve siparis_v2 ailesi disi modda calisir",
        "(inputs.senaryo!=''||inputs.kusur!='')" in k and all(f"inputs.mod!='{m}'" in k for m in ("siparis_v2", "pw_ornek", "sahte_ornek")), k)
c, _, cagri, _ = kos(g["steps"][0], {})
kontrol("o2_girdi_kapisi adimi exit 1 (kosu kirmizi)", c == 1 and cagri == "", c)
kontrol("siparis_v2 isi if'i degismedi (mod ailesi)", WF["jobs"]["siparis_v2"]["if"].replace(" ", "")
        == "${{inputs.mod=='siparis_v2'||inputs.mod=='pw_ornek'||inputs.mod=='sahte_ornek'}}", WF["jobs"]["siparis_v2"]["if"])

# 5) kusur_uygula.py savunma (gercek betik)
isd = D / "is"; isd.mkdir(exist_ok=True); (isd / "siparis.json").write_text("{}"); (isd / "x.jpg").write_bytes(b"x")
h0 = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in isd.iterdir()}
for mod, rc_, ad in (("siparis_v2", "", "siparis_v2"), ("sahte_ornek", "900000001", "receipt")):
    (D / "olay.json").write_text(json.dumps({"inputs": {"receipt": rc_}}))
    env = dict(os.environ, MOD=mod, GITHUB_EVENT_PATH=str(D / "olay.json"))
    r = subprocess.run([sys.executable, str(KOK / "scripts" / "siparis_onizle" / "kusur_uygula.py"), str(isd), "A2"], capture_output=True, text=True, env=env)
    h1 = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in isd.iterdir()}
    kontrol(f"kusur_uygula.py savunma ({ad}): cikis 1, dosya degismedi", r.returncode == 1 and h1 == h0, r.stderr[-200:])

print(f"SONUC: {sum(SONUC)}/{len(SONUC)} PASS")
sys.exit(0 if all(SONUC) and SONUC else 1)
