#!/usr/bin/env python3
"""Uretimdeki ESKI_RENK_REF'in test_isim_zemin.py'si, AG KAPALI ve CI'da (10 Ara 2026, #111 incelemesi). Ag YOK.

test_isim_zemin.py (Karar 2 isim_kalinti yerel zemin; A-E kontrolleri, kendi mutasyonlari dahil) siparis-baski-v1 soyundaki commit'te
yasar (scripts/medya_v1) ve hicbir CI'da kosmuyordu. Bu sarmalayici:
  1) ESKI_RENK_REF'i siparis-giris.yml varsayilanindan okur; kaynak-olcum renk_ref varsayilaniyla ayni olmali (iki giris ayni kodu kullanir).
  2) O commit'ten test_isim_zemin.py + siparis_dosyasi.py + testdata_zemin/ npz'yi `git show` ile gecici dizine cikarir
     (CI: hat-o3-test bu commit'i fetch eder; yoksa FAIL ve fetch ipucu).
  3) Testi alt surecte `python -I` ile kosar; alt surec basinda sys.addaudithook ile bir denetim kancasi kurulur (kaldirilamaz):
     her socket.* olayi (socket.__new__, connect, getaddrinfo ...; `import _socket` ve `importlib.reload(socket)` dahil, cunku olay C
     katmanindan gelir) ve her surec baslatma olayi (subprocess.Popen, os.system, os.exec*, os.posix_spawn, os.spawn*) TAM isaretli
     OSError ("AG KAPALI (test_isim_zemin_ref)") ile reddedilir ve _ag_denemesi.log'a yazilir. Alt surecin PATH'inin basinda sahte
     rclone / curl / gh / git / wget / tar vardir: kanca disi bir yol bu araclardan birini PATH'te ADIYLA ararsa (or. ctypes ile
     libc system("curl ...")) log'a yazar, cikis 1.
     Yoklama (urlopen) kapali agi TAM isaretle dogrular; baska OSError (DNS, agsiz runner) gecmez. Yoklamadan sonra log'a dusen HER
     deneme, kod hatayi yutsa bile testi FAIL eder (#121 incelemesi madde 2 ve 2. tur DUSUK-5; CLAUDE.md TEST AGI).
  4) bilinen PASS: ref'teki kod -> cikis 0, "0 FAIL", ag denemesi yok. bilinen FAIL: siparis_dosyasi._yerel_zemin harf maskesini yok
     sayacak bicimde bozulur (haric=None) -> test cikis 1 (A ya da C FAIL); yoklama isaret disi hatayla duserse ya da yoklama satiri
     yoksa ag kapali sayilmaz; N1-N5 (hatayi yutan kod): torun surecte soket, os.system curl, import _socket, importlib.reload(socket),
     ctypes libc system("curl ...") -> ag denemesi log'a duser, sonuc FAIL.
  5) bilinen sinir (#121 3. tur incelemesi; yakalanMAZ): araci mutlak yolla cagirmak (/usr/bin/curl), ctypes ile dogrudan libc
     socket / connect, _posixsubprocess.fork_exec ve os.spawnv benzeri kanca olayi uretmeyen alt duzey yollar, multiprocessing
     spawn baglaminda yeni yorumlayici, kodun _ag_denemesi.log'u (kaniti) silmesi. Bu sarmalayici kotu niyetli koda karsi kum
     havuzu degildir; ag ad alani yalitimi (unshare -rn) ve ctypes / dlopen reddi sonraki istir.
"""
import os
import re
import socket
import subprocess
import sys
import tempfile
from pathlib import Path


def _ag_yok(*a, **k):
    raise AssertionError("gercek ag acilmaya calisildi")


socket.socket = _ag_yok
socket.create_connection = _ag_yok
KOK = Path(__file__).resolve().parents[2]
HATA = []
DOSYALAR = ("scripts/medya_v1/test_isim_zemin.py", "scripts/medya_v1/siparis_dosyasi.py",
            "scripts/medya_v1/testdata_zemin/CI_11x14_uzun_isim_bant.npz")
ISARET = "AG KAPALI (test_isim_zemin_ref)"
AG_KAPAT = r'''
import os, sys, runpy
ISARET = "@@ISARET@@"
KAYIT = sys.argv[2]
_SUREC = {"subprocess.Popen", "os.system", "os.exec", "os.posix_spawn", "os.spawn", "os.startfile"}
_yoklama = [True]
def _kanca(olay, arg):                                              # denetim kancasi kaldirilamaz; olay C katmanindan gelir
    if (olay.startswith("socket.") and olay != "socket.gethostname") or olay in _SUREC:
        if not _yoklama[0]:
            with open(KAYIT, "a", encoding="utf-8") as f:
                f.write("KANCA " + olay + " " + repr(arg)[:160] + "\n")
        raise OSError(ISARET + " " + olay)
sys.addaudithook(_kanca)
try:
    import urllib.request; urllib.request.urlopen("http://example.com", timeout=2); print("YOKLAMA AG ACIK")
except Exception as e:                                              # noqa: BLE001  isaret disindaki hata (DNS vb.) yoklamayi gecirmez
    print("YOKLAMA HATA " + repr(e))
_yoklama[0] = False
if sys.argv[1] == "--yalniz-yoklama":
    sys.exit(0)
sys.argv = [sys.argv[1]]
runpy.run_path(sys.argv[0], run_name="__main__")
'''
SAHTE_ARAC = ("rclone", "curl", "gh", "git", "wget", "tar")
N_KOD = {                                                           # hatayi yutan ag denemeleri (2. tur N1-N4 + ctypes yolu)
    "N1 torun surecte soket": "import subprocess, sys\nsubprocess.run([sys.executable, '-c', \"import socket; "
                              "socket.create_connection(('example.com', 80), 2)\"], timeout=20)",
    "N2 os.system curl": "import os\nos.system('curl -s -m 2 http://example.com')",
    "N3 import _socket": "import _socket\ns = _socket.socket()\ns.settimeout(2)\ns.connect(('93.184.215.14', 80))",
    "N4 importlib.reload(socket)": "import importlib, socket\nimportlib.reload(socket)\nsocket.create_connection(('example.com', 80), 2)",
    "N5 ctypes libc system curl": "import ctypes, sys\nlibc = ctypes.cdll.msvcrt if sys.platform == 'win32' else ctypes.CDLL(None)\n"
                                  "libc.system(b'curl -s -m 2 http://example.com')",
}


def kontrol(ad, kosul, ek=""):
    print(("PASS " if kosul else "FAIL ") + ad + (f" [{ek}]" if ek and not kosul else ""))
    if not kosul:
        HATA.append(ad)


def git_bayt(ref, yol):
    r = subprocess.run(["git", "-C", str(KOK), "show", f"{ref}:{yol}"], capture_output=True)
    if r.returncode:
        raise SystemExit(f"FAIL {ref[:8]}:{yol} okunamadi; git fetch --depth=1 origin {ref} gerekli ({r.stderr.decode()[:200]})")
    return r.stdout


def sahte_bin(d):
    """Alt surec PATH'inin basina konan sahte ag araclari: cagrilirsa _ag_denemesi.log'a yazar, cikis 1 (emsal test_kolye_pazar)."""
    b = d / "_sahte_bin"; b.mkdir(exist_ok=True); kayit = d / "_ag_denemesi.log"
    for a in SAHTE_ARAC:
        (b / a).write_text(f'#!/bin/sh\necho "PATH {a} $*" >> "{kayit.as_posix()}"\nexit 1\n', encoding="utf-8")
        (b / a).chmod(0o755)
        (b / f"{a}.cmd").write_text(f'@echo PATH {a} %* >> "{kayit}"\r\n@exit /b 1\r\n', encoding="utf-8")
    return b


def kos(d, isaret=ISARET, arg=None):
    """Alt surec: (cikis, stdout+stderr, ag denemesi log'u)."""
    (d / "_ag_kapat.py").write_text(AG_KAPAT.replace("@@ISARET@@", isaret), encoding="utf-8")
    kayit = d / "_ag_denemesi.log"
    kayit.unlink(missing_ok=True)
    env = dict(os.environ, PATH=str(sahte_bin(d)) + os.pathsep + os.environ.get("PATH", ""))
    r = subprocess.run([sys.executable, "-I", str(d / "_ag_kapat.py"), arg or str(d / "scripts/medya_v1/test_isim_zemin.py"), str(kayit)],
                       capture_output=True, text=True, cwd=str(d), timeout=900, env=env)
    return r.returncode, r.stdout + r.stderr, kayit.read_text(encoding="utf-8", errors="replace") if kayit.exists() else ""


def yoklama_ok(out):
    """Yoklama satiri TAM isareti tasimali: baska bir OSError (DNS, ag yok, zaman asimi) kapali ag sayilmaz."""
    y = [s for s in out.splitlines() if s.startswith("YOKLAMA ")]
    return len(y) == 1 and y[0].startswith("YOKLAMA HATA ") and ISARET in y[0]


giris = (KOK / ".github/workflows/siparis-giris.yml").read_text(encoding="utf-8")
olcum = (KOK / ".github/workflows/kaynak-olcum.yml").read_text(encoding="utf-8")
m = re.findall(r"^  ESKI_RENK_REF: \$\{\{ vars\.ESKI_RENK_REF \|\| '([0-9a-f]{40})' \}\}", giris, re.M)
REF = m[0] if len(m) == 1 else None
mo = re.findall(r'renk_ref: \{description: "[^"]*", required: false, default: "([0-9a-f]{40})"\}', olcum)
kontrol("siparis-giris ESKI_RENK_REF varsayilani tek ve 40 hex", REF is not None, m)
kontrol("kaynak-olcum renk_ref varsayilani ESKI_RENK_REF ile ayni", REF is not None and mo == [REF], (REF, mo))
if REF:
    with tempfile.TemporaryDirectory() as t:
        d = Path(t)
        for yol in DOSYALAR:
            (d / yol).parent.mkdir(parents=True, exist_ok=True); (d / yol).write_bytes(git_bayt(REF, yol))
        rc, out, ag = kos(d)
        son = [s for s in out.splitlines() if s.strip()][-1:] or [""]
        kontrol(f"ag kapali: alt surecte yoklama TAM isaretle reddedildi ({REF[:8]})", yoklama_ok(out), out[:300])
        _, outb, _ = kos(d, isaret="baska OSError (or. DNS cozulemedi)", arg="--yalniz-yoklama")
        kontrol("bilinen FAIL: yoklama isaret disi bir hatayla dustugunde ag kapali SAYILMAZ", not yoklama_ok(outb) and "YOKLAMA HATA" in outb, outb[:300])
        kontrol("bilinen FAIL: yoklama satiri yoksa (kapatma / yoklama kaldirildi) ag kapali SAYILMAZ", not yoklama_ok("8 PASS / 0 FAIL"))
        kontrol(f"bilinen PASS: {REF[:8]} test_isim_zemin.py cikis 0, 0 FAIL ({son[0]}), ag denemesi yok",
                rc == 0 and son[0].endswith("/ 0 FAIL") and not ag, (out[-600:], ag[:300]))
        for ad, kod in N_KOD.items():                                # hatayi yutan kod: yalniz log yakalar
            nk = d / "_n.py"
            nk.write_text("try:\n" + "".join("    " + x + "\n" for x in kod.split("\n")) + "except Exception:\n    pass\n"
                          "print('8 PASS / 0 FAIL')\n", encoding="utf-8")
            rcn, outn, agn = kos(d, arg=str(nk))
            temiz = rcn == 0 and yoklama_ok(outn) and outn.strip().endswith("/ 0 FAIL") and not agn
            kontrol(f"bilinen FAIL: {ad} (hata yutulsa da) -> ag denemesi log'da, sonuc FAIL ({agn.strip()[:70]})", not temiz and bool(agn),
                    (rcn, outn[-300:], agn[:300]))
        sdp = d / "scripts/medya_v1/siparis_dosyasi.py"
        kaynak = sdp.read_text(encoding="utf-8")
        sdp.write_text(kaynak + "\n\n_ESKI_YZ_ = _yerel_zemin\n\n\ndef _yerel_zemin(L, k, haric=None, kaydir=0.0):   # MUTASYON: harf maskesi yok sayilir\n"
                       "    return _ESKI_YZ_(L, k, None, kaydir)\n", encoding="utf-8")
        rc2, out2, _ = kos(d)
        f2 = [s for s in out2.splitlines() if s.startswith("FAIL ")]
        kontrol(f"bilinen FAIL: _yerel_zemin harf maskesini yok sayarsa test cikis 1 ({len(f2)} FAIL: {[s[:60] for s in f2[:3]]})",
                rc2 == 1 and bool(f2), out2[-600:])
print("isim zemin ref testi: %d FAIL" % len(HATA))
sys.exit(1 if HATA else 0)
