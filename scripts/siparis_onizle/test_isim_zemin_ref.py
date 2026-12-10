#!/usr/bin/env python3
"""Uretimdeki ESKI_RENK_REF'in test_isim_zemin.py'si, AG KAPALI ve CI'da (10 Ara 2026, #111 incelemesi). Ag YOK.

test_isim_zemin.py (Karar 2 isim_kalinti yerel zemin; A-E kontrolleri, kendi mutasyonlari dahil) siparis-baski-v1 soyundaki commit'te
yasar (scripts/medya_v1) ve hicbir CI'da kosmuyordu. Bu sarmalayici:
  1) ESKI_RENK_REF'i siparis-giris.yml varsayilanindan okur; kaynak-olcum renk_ref varsayilaniyla ayni olmali (iki giris ayni kodu kullanir).
  2) O commit'ten test_isim_zemin.py + siparis_dosyasi.py + testdata_zemin/ npz'yi `git show` ile gecici dizine cikarir
     (CI: hat-o3-test bu commit'i fetch eder; yoksa FAIL ve fetch ipucu).
  3) Testi alt surecte `python -I` ile kosar; alt surec basinda socket.socket (tamami), create_connection ve getaddrinfo kapatilir; bir
     yoklama ile kapali oldugu TAM isaretle ("AG KAPALI (test_isim_zemin_ref)") dogrulanir: baska OSError (DNS, agsiz runner) gecmez
     (#121 incelemesi madde 2; siparis_dosyasi urllib.request import eder).
  4) bilinen PASS: ref'teki kod -> cikis 0, "0 FAIL". bilinen FAIL: siparis_dosyasi._yerel_zemin harf maskesini yok sayacak bicimde
     bozulur (haric=None) -> test cikis 1 (A ya da C FAIL). Ag yoklamasi kaldirilirsa sarmalayici bunu da gorur (YOKLAMA satiri yok -> FAIL)."""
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
import socket, sys, runpy
ISARET = "@@ISARET@@"
class _SoketYok:                                                    # socket.socket'in TAMAMI kapali (test_metricool_yedek emsali)
    def __init__(self, *a, **k):
        raise OSError(ISARET)
def _ag_yok(*a, **k):
    raise OSError(ISARET)
socket.socket = _SoketYok; socket.create_connection = _ag_yok; socket.getaddrinfo = _ag_yok
try:
    import urllib.request; urllib.request.urlopen("http://example.com", timeout=2); print("YOKLAMA AG ACIK")
except Exception as e:                                              # noqa: BLE001  isaret disindaki hata (DNS vb.) yoklamayi gecirmez
    print("YOKLAMA HATA " + repr(e))
if sys.argv[1] == "--yalniz-yoklama":
    sys.exit(0)
sys.argv = [sys.argv[1]]
runpy.run_path(sys.argv[0], run_name="__main__")
'''


def kontrol(ad, kosul, ek=""):
    print(("PASS " if kosul else "FAIL ") + ad + (f" [{ek}]" if ek and not kosul else ""))
    if not kosul:
        HATA.append(ad)


def git_bayt(ref, yol):
    r = subprocess.run(["git", "-C", str(KOK), "show", f"{ref}:{yol}"], capture_output=True)
    if r.returncode:
        raise SystemExit(f"FAIL {ref[:8]}:{yol} okunamadi; git fetch --depth=1 origin {ref} gerekli ({r.stderr.decode()[:200]})")
    return r.stdout


def kos(d, isaret=ISARET, arg=None):
    (d / "_ag_kapat.py").write_text(AG_KAPAT.replace("@@ISARET@@", isaret), encoding="utf-8")
    r = subprocess.run([sys.executable, "-I", str(d / "_ag_kapat.py"), arg or str(d / "scripts/medya_v1/test_isim_zemin.py")],
                       capture_output=True, text=True, cwd=str(d), timeout=900)
    return r.returncode, r.stdout + r.stderr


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
        rc, out = kos(d)
        son = [s for s in out.splitlines() if s.strip()][-1:] or [""]
        kontrol(f"ag kapali: alt surecte yoklama TAM isaretle reddedildi ({REF[:8]})", yoklama_ok(out), out[:300])
        _, outb = kos(d, isaret="baska OSError (or. DNS cozulemedi)", arg="--yalniz-yoklama")
        kontrol("bilinen FAIL: yoklama isaret disi bir hatayla dustugunde ag kapali SAYILMAZ", not yoklama_ok(outb) and "YOKLAMA HATA" in outb, outb[:300])
        kontrol("bilinen FAIL: yoklama satiri yoksa (kapatma / yoklama kaldirildi) ag kapali SAYILMAZ", not yoklama_ok("8 PASS / 0 FAIL"))
        kontrol(f"bilinen PASS: {REF[:8]} test_isim_zemin.py cikis 0, 0 FAIL ({son[0]})", rc == 0 and son[0].endswith("/ 0 FAIL"), out[-600:])
        sdp = d / "scripts/medya_v1/siparis_dosyasi.py"
        kaynak = sdp.read_text(encoding="utf-8")
        sdp.write_text(kaynak + "\n\n_ESKI_YZ_ = _yerel_zemin\n\n\ndef _yerel_zemin(L, k, haric=None, kaydir=0.0):   # MUTASYON: harf maskesi yok sayilir\n"
                       "    return _ESKI_YZ_(L, k, None, kaydir)\n", encoding="utf-8")
        rc2, out2 = kos(d)
        f2 = [s for s in out2.splitlines() if s.startswith("FAIL ")]
        kontrol(f"bilinen FAIL: _yerel_zemin harf maskesini yok sayarsa test cikis 1 ({len(f2)} FAIL: {[s[:60] for s in f2[:3]]})",
                rc2 == 1 and bool(f2), out2[-600:])
print("isim zemin ref testi: %d FAIL" % len(HATA))
sys.exit(1 if HATA else 0)
