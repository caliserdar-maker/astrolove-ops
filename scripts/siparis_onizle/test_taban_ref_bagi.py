#!/usr/bin/env python3
"""Motor ref <-> halka_yama tabani bagi (10 Ara 2026, #120 incelemesi DUSUK-d). Ag KAPALI, git gerekmez.

siparis-giris GPT_REF varsayilani degisir de halka_yama/TABAN_<sha>.sha256 ve bindir.sh ayni commit'e cekilmezse, bindir.sh siparis
aninda 'motor tabani ... degil' ile cikis 1 verir (MB siparisi durur). Bu test bu kaymayi push aninda yakalar:
  1) halka_yama altinda TEK TABAN_*.sha256 var ve adi TABAN_<GPT_REF[:8]>.sha256.
  2) bindir.sh sha256sum -c satiri ve hata metni ayni dosyayi / kisa sha'yi kullanir.
  3) siparis-yardimci motor_gpt checkout ref'lerinin hepsi GPT_REF ile ayni (siparis_v2 de ayni motoru bindirir).
  4) bilinen FAIL: GPT_REF bir karakter degisince (sahte metin) 1) ve 3) FAIL verir (kontrol fonksiyonu gercekten ayirt eder)."""
import re
import socket
import sys
from pathlib import Path


def _ag_yok(*a, **k):
    raise AssertionError("gercek ag acilmaya calisildi")


socket.socket.connect = _ag_yok
socket.create_connection = _ag_yok
KOK = Path(__file__).resolve().parents[2]
HY = KOK / "scripts/siparis_onizle/halka_yama"
HATA = []


def kontrol(ad, kosul, ek=""):
    print(("PASS " if kosul else "FAIL ") + ad + (f" [{ek}]" if ek and not kosul else ""))
    if not kosul:
        HATA.append(ad)


def gpt_ref(giris):
    m = re.findall(r"^  GPT_REF: \$\{\{ vars\.SIPARIS_GPT_REF \|\| '([0-9a-f]{40})' \}\}", giris, re.M)
    return m[0] if len(m) == 1 else None


def yardimci_refler(yardimci):
    return re.findall(r'ref: "([0-9a-f]{40})", fetch-depth: 1, sparse-checkout: "motor_gpt"', yardimci)


def bag(ref, tabanlar, bindir, yrefler):
    """(taban_ok, bindir_ok, yardimci_ok) - yalniz metin ve dosya adlari uzerinden."""
    k = ref[:8] if ref else "YOK"
    return (tabanlar == [f"TABAN_{k}.sha256"],
            f'sha256sum -c --quiet "$Y/TABAN_{k}.sha256"' in bindir and f"motor tabani {k} degil" in bindir,
            bool(yrefler) and all(r == ref for r in yrefler))


giris = (KOK / ".github/workflows/siparis-giris.yml").read_text(encoding="utf-8")
yardimci = (KOK / ".github/workflows/siparis-yardimci.yml").read_text(encoding="utf-8")
bindir = (HY / "bindir.sh").read_text(encoding="utf-8")
tabanlar = sorted(p.name for p in HY.glob("TABAN_*.sha256"))
ref = gpt_ref(giris); yr = yardimci_refler(yardimci)
kontrol("siparis-giris GPT_REF varsayilani tek ve 40 hex", ref is not None, ref)
t_ok, b_ok, y_ok = bag(ref, tabanlar, bindir, yr)
kontrol(f"halka_yama tek taban dosyasi ve adi GPT_REF ile ayni (TABAN_{(ref or 'YOK')[:8]}.sha256)", t_ok, tabanlar)
kontrol("bindir.sh ayni taban dosyasini dogrular ve hata metni ayni kisa sha", b_ok)
kontrol(f"siparis-yardimci motor_gpt checkout ref'leri ({len(yr)}) GPT_REF ile ayni", y_ok, sorted(set(yr)))
kontrol("siparis-yardimci en az 1 motor_gpt checkout'u bulundu (desen eslesiyor)", len(yr) >= 1, len(yr))
# 4) bilinen FAIL: GPT_REF tek karakter farkli (sahte giris metni; dosyalar degismez)
if ref:
    sahte = giris.replace(ref, ("0" if ref[0] != "0" else "1") + ref[1:], 1)
    s_ref = gpt_ref(sahte); s_t, s_b, s_y = bag(s_ref, tabanlar, bindir, yr)
    kontrol("bilinen FAIL: GPT_REF degisip taban cekilmezse taban, bindir ve yardimci kontrolleri FAIL verir",
            s_ref != ref and not s_t and not s_b and not s_y, (s_t, s_b, s_y))
    kontrol("bilinen FAIL: ikinci TABAN dosyasi (eski taban unutuldu) -> FAIL",
            not bag(ref, tabanlar + ["TABAN_00000000.sha256"], bindir, yr)[0])
print("taban ref bagi testi: %d FAIL" % len(HATA))
sys.exit(1 if HATA else 0)
