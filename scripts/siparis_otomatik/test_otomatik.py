#!/usr/bin/env python3
"""Siparis otomasyonu testi (5 Ara 2026). AG KAPALI (CLAUDE.md TEST AGI: soket + denetim kancasi; alt surec python3 sitecustomize; rclone /
gh / curl / wget sahte). Etsy / Drive / GitHub YOK. Her kapi bilinen PASS + bilinen FAIL + mutasyon (kapi kaldirilinca test FAIL verir).
Sahte isimler / mesaj / receipt yalniz bu dosyada; gercek siparis verisi YOK.
  G  otomatik_girdi: 5 renk x teslim yol karari; belirsiz / kural disi girdide URETIM YOK; gizlilik; kapi mutasyonu
  T  tara: cift islem, yarim kalma (yeniden deneme, deneme siniri), poster disi, kota kapisi, maske, zorunlu ayarlar; mutasyon
  B  bekle: 3 yolun PASS / FAIL / cikti yok / zaman asimi, boyut siniri, link / olcum / durum satirlari (isim / receipt yok), fail-closed CSV
  Y  is akisi adimlari (bash -e, sahte araclar): ilk adim maske + tek satir kapisi + set -f; girdi.sh / tetikle.sh uctan uca; tara_tetikle
     sirasi; #92 siparis-yardimci sahte_kisisel kapisi; H1 genis tarama (env / run / with / if); receipt log kapisi; kilit kumesi
  KV kanvas (19 Ara): kanvas.py K1-K6 (5 renk bilinen PASS, her kapiya bilinen FAIL / mutasyon), Paper Print / Canvas Print yolu, kapali
     boy, turetilmis KISISEL, kanvas poster yoluna dusmez (mutasyon), form teslim=kanvas, girdi.sh URUN + OKUMA, bekle kanvas adimi
Kullanim: python3 scripts/siparis_otomatik/test_otomatik.py   (cikis 0 = hepsi PASS)"""
import atexit
import base64
import contextlib
import io
import json
import os
import re
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

# ---------------------------------------------------------------- TEST AGI
def _ag_yok(*a, **k):
    raise AssertionError("gercek ag acilmaya calisildi")


socket.socket.connect = _ag_yok
socket.socket.connect_ex = _ag_yok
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
TD = Path(tempfile.mkdtemp(prefix="sot_"))
atexit.register(shutil.rmtree, TD, True)
(TD / "site").mkdir()
(TD / "site" / "sitecustomize.py").write_text(
    "import socket, sys\n"
    "def _y(*a, **k):\n    raise AssertionError('gercek ag acilmaya calisildi')\n"
    "socket.socket.connect = _y\nsocket.create_connection = _y\nsocket.getaddrinfo = _y\n"
    "def _k(o, a):\n"
    "    if o in ('socket.connect', 'socket.getaddrinfo') and not (o == 'socket.connect' and getattr(a[0], 'family', None) == getattr(socket, 'AF_UNIX', -1)):\n"
    "        raise AssertionError('gercek ag acilmaya calisildi: ' + o)\n"
    "sys.addaudithook(_k)\n", encoding="utf-8")

KOK = Path(__file__).resolve().parents[2]
SO = KOK / "scripts" / "siparis_otomatik"
sys.path.insert(0, str(SO))
sys.path.insert(0, str(KOK / "scripts" / "siparis_onizle"))
sys.path.insert(0, str(KOK / "scripts" / "etsy"))
os.environ["SIPARIS_IZ_ANAHTARI"] = "test-anahtar-sahte"
os.environ["CSV_DOGRULA_SN"] = "0"
import yaml  # noqa: E402

import ortak  # noqa: E402
import otomatik_girdi as OG  # noqa: E402
import siparis_v2_girdi as G  # noqa: E402

# Yazi tipleri: motor d2b414ee motor_gpt/font (CI hat-o3 kurulumu bu SHA'yi zaten ceker; git show yerel islem, ag yok)
FONT = TD / "font"
FONT.mkdir()
for _f in ("Cinzel.ttf", "EBGaramond-Italic.ttf"):
    _r = subprocess.run(["git", "-C", str(KOK), "show", f"d2b414ee270ec029bd5abcef4a6535414ae7d1e1:motor_gpt/font/{_f}"], capture_output=True)
    if _r.returncode != 0:
        raise SystemExit("FAIL d2b414ee yazi tipleri okunamadi (git fetch --depth=1 origin d2b414ee gerekli)")
    (FONT / _f).write_bytes(_r.stdout)
os.environ["FONT_KOK"] = str(FONT)
os.environ["SAHIP_BEKLE_SN"] = "0"

SONUC = []
I1, I2, MSJ = "Zeynepnur", "Kristoffer", "Forever under one sky"
GIZLI = (I1, I2, MSJ, "Zeynepnur".upper(), "Kristoffer".upper())


def t(ad, kosul, ek=""):
    SONUC.append((ad, bool(kosul), ek))


def sizinti(metin, degerler=GIZLI):
    """Deger yalniz ::add-mask:: satirinda gecebilir."""
    return [s[:60] for s in metin.splitlines() if not s.startswith("::add-mask::") and any(v in s for v in degerler)]


def b64(s):
    return base64.b64encode(s.encode("utf-8")).decode()


# ---------------------------------------------------------------- sahte araclar
BIN = TD / "bin"
BIN.mkdir()
DRIVE = TD / "drive"
LOG = TD / "arac.log"
SAHTE_RCLONE = r'''#!PY
import json, os, shutil, sys, hashlib, time
from pathlib import Path
D = Path(os.environ["SAHTE_DRIVE"]); L = os.environ["SAHTE_LOG"]
a = sys.argv[1:]
open(L, "a").write("rclone " + json.dumps(a) + "\n")
def yol(r):
    for p, k in (("gdrive,root_folder_id=12N9iS2i4byMbkH5c0Inmni_nIv2zyTzH:", "GPTROOT/"), ("gdrive:", "")):
        if r.startswith(p):
            return D / (k + r[len(p):]), True
    return Path(r), False
boz = [x for x in os.environ.get("SAHTE_BOZ", "").split(",") if x]
def bozuk(r):
    return any(r.endswith(b) for b in boz)
c = a[0]; ops = [x for x in a[1:] if x.startswith("-")]; arg = [x for x in a[1:] if not x.startswith("-")]
inc = [a[i + 1] for i, x in enumerate(a) if x == "--include"]
arg = [x for x in arg if x not in inc]
def ok_inc(n):
    import fnmatch
    return not inc or any(fnmatch.fnmatch(n, p.lstrip("/")) for p in inc)
if c in ("lsjson", "lsf"):
    p, _ = yol(arg[0])
    if not p.is_dir() or bozuk(arg[0]):
        sys.exit(3)
    out = []
    for f in sorted(p.iterdir()):
        if "--dirs-only" in ops and not f.is_dir(): continue
        if "--files-only" in ops and f.is_dir(): continue
        if not f.is_dir() and not ok_inc(f.name): continue
        st = f.stat()
        e = dict(Name=f.name, Size=-1 if f.is_dir() else st.st_size, IsDir=f.is_dir(),
                 ModTime=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(st.st_mtime)), ID=hashlib.sha1(str(f).encode()).hexdigest()[:20])
        if "-M" in ops:
            e["Metadata"] = {"btime": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(st.st_mtime))}
        out.append(e)
    if c == "lsjson":
        print(json.dumps(out))
    else:
        print("".join(x["Name"] + ("/" if x["IsDir"] else "") + "\n" for x in out), end="")
elif c == "cat":
    p, _ = yol(arg[0])
    if not p.is_file() or bozuk(arg[0]): sys.exit(3)
    sys.stdout.write(p.read_text())
elif c == "copyto":
    (s, sr), (h, hr) = yol(arg[0]), yol(arg[1])
    if not s.is_file() or bozuk(arg[0]) or bozuk(arg[1]): sys.exit(3)
    h.parent.mkdir(parents=True, exist_ok=True); shutil.copyfile(s, h)
elif c == "copy":
    (s, _), (h, _) = yol(arg[0]), yol(arg[1])
    if bozuk(arg[0]) or bozuk(arg[1]): sys.exit(3)
    fs = [s] if s.is_file() else ([f for f in s.iterdir() if f.is_file() and ok_inc(f.name)] if s.is_dir() else None)
    if fs is None: sys.exit(3)
    h.mkdir(parents=True, exist_ok=True)
    for f in fs: shutil.copyfile(f, h / f.name)
elif c == "mkdir":
    yol(arg[0])[0].mkdir(parents=True, exist_ok=True)
else:
    sys.exit(9)
'''.replace("#!PY", "#!" + sys.executable)
(BIN / "rclone").write_text(SAHTE_RCLONE)
(BIN / "gh").write_text("#!/bin/sh\necho \"gh $*\" >> \"$SAHTE_LOG\"\nexit ${SAHTE_GH_RC:-0}\n")
for a_ in ("curl", "wget"):
    (BIN / a_).write_text("#!/bin/sh\necho \"sahte $0: gercek ag yok\" >&2\nexit 97\n")
for f in BIN.iterdir():
    f.chmod(0o755)
(BIN / "python3").symlink_to(sys.executable)
os.environ["PATH"] = f"{BIN}:{os.environ.get('PATH', '')}"
os.environ["PYTHONPATH"] = str(TD / "site")
os.environ["SAHTE_DRIVE"] = str(DRIVE)
os.environ["SAHTE_LOG"] = str(LOG)


def drive_sifirla():
    if DRIVE.exists():
        shutil.rmtree(DRIVE)
    for d in ("OFIS", "ASTROLOVE/SIPARIS", "ASTROLOVE/TEMP/SIPARIS_ISIM/DIJITAL", "GPTROOT/SIPARIS_ISIM/GPT"):
        (DRIVE / d).mkdir(parents=True)
    LOG.write_text("")


def yaz(p, s=b"x", t_=None):
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(s if isinstance(s, bytes) else s.encode())
    if t_:
        os.utime(p, (t_, t_))


@contextlib.contextmanager
def yakala():
    o = io.StringIO()
    with contextlib.redirect_stdout(o):
        yield o


# ================================================================= G: girdi + yonlendirme
def kisisel_etsy(cift="CANCER_LEO", renk="Deep Black", olcu='11″ × 14″', fmt="Printed, Your Names", i1=I1, i2=I2, msj=MSJ, kalem=1, adet=1,
                 ek=None, lid=None, rid=9000777001):
    b1, b2 = sorted(cift.split("_"))
    from kesit_olcum import isim_alanlari
    a1, a2 = isim_alanlari(b1, b2)
    lid = lid or int(OG.ilan_bul(cift))
    var = [dict(ad="Format", deger=fmt), dict(ad="Color", deger=renk), dict(ad="Size", deger=olcu)]
    if fmt != "Digital, No Names":
        var += [dict(ad=a1, deger=i1), dict(ad=a2, deger=i2), dict(ad="Your message", deger=msj)]
    var += ek or []
    k = dict(listing_id=lid, sku=None, adet=adet, varyasyon=var)
    return dict(receipt_id=rid, kalemler=[k] * kalem)


def karar_kos(k, receipt="9000777001", modul=None):
    d = TD / "g"
    shutil.rmtree(d, ignore_errors=True)
    d.mkdir()
    (d / "K.json").write_text(json.dumps(k, ensure_ascii=False), encoding="utf-8")
    m = modul or OG
    with yakala() as o:
        rc = m.karar(str(d / "K.json"), receipt, str(d / "karar.json"), str(d / "istek.json"))
    kr = json.loads((d / "karar.json").read_text()) if (d / "karar.json").exists() else {}
    return rc, kr, (d / "istek.json").exists(), o.getvalue()


def degisken_kos(dd, receipt="9000777002"):
    d = TD / "gd"
    shutil.rmtree(d, ignore_errors=True)
    d.mkdir()
    (d / "D.json").write_text(json.dumps(dd, ensure_ascii=False), encoding="utf-8")
    with yakala() as o:
        rc = OG.degisken(str(d / "D.json"), receipt, str(d / "K.json"))
    k = json.loads((d / "K.json").read_text()) if (d / "K.json").exists() else None
    return rc, k, o.getvalue()


def g_testleri():
    tum_cikti = ""
    for renk, teslim, bek in (("MIDNIGHT_BLUE", "baski", "siparis_v2"), ("MIDNIGHT_BLUE", "dijital", "siparis_v2"), ("PURE_WHITE", "baski", "siparis_v2"),
                              ("PURE_WHITE", "dijital", "giris"), ("DEEP_BLACK", "baski", "giris"), ("DEEP_BLACK", "dijital", "giris"),
                              ("CHAMPAGNE_IVORY", "baski", "giris"), ("WARM_PARCHMENT", "dijital", "giris"), ("DEEP_BLACK", "", "giris")):
        rc1, k, o1 = degisken_kos(dict(burc1="CANCER", burc2="LEO", isim1=I1, isim2=I2, mesaj=MSJ, renk=renk, olcu="11x14", teslim=teslim))
        rc2, kr, ist, o2 = karar_kos(k, "9000777002") if k else (9, {}, False, "")
        tum_cikti += o1 + o2
        t(f"G1 degisken -> karar {renk} {teslim or '(bos=baski)'} -> {bek}", rc1 == 0 and rc2 == 0 and kr.get("yol") == bek and ist
          and kr.get("teslim") == (teslim or "baski"), f"{rc1} {rc2} {kr}")
    rc, kr, ist, o = karar_kos(kisisel_etsy())
    tum_cikti += o
    t("G2 Etsy bicimi (Name under, 11″ × 14″, Printed, Your Names) PASS -> giris", rc == 0 and kr.get("yol") == "giris" and kr.get("olcu") == "11x14", str(kr))
    rc, kr, ist, o = karar_kos(kisisel_etsy(cift="LEO_LEO", renk="Midnight Blue", fmt="Digital, Your Names"))
    t("G2 ayni burclu cift (Left / Right name) MB dijital -> siparis_v2", rc == 0 and kr.get("yol") == "siparis_v2", str(kr))
    rc, kr, ist, o = karar_kos(kisisel_etsy(renk="Midnight Blue", fmt="Digital, No Names"))
    t("G2 MB No Names -> siparis_v2", rc == 0 and kr.get("yol") == "siparis_v2" and kr.get("no_names") is True, str(kr))
    kotu = {
        "mesaj 36 karakter": kisisel_etsy(msj="x" * 36),
        "mesaj cok satir": kisisel_etsy(msj="one\ntwo"),
        "isim bos": kisisel_etsy(i1=""),
        "kalem 2": kisisel_etsy(kalem=2),
        "adet 2": kisisel_etsy(adet=2),
        "bilinmeyen alan": kisisel_etsy(ek=[dict(ad="Gift note", deger="hi there")]),
        "ilan poster78 degil": kisisel_etsy(lid=1234567890),
        "renk bilinmiyor": kisisel_etsy(renk="Rose Gold"),
        "olcu desteklenmiyor": kisisel_etsy(olcu="30x40 cm"),
        "format bilinmiyor": kisisel_etsy(fmt="Framed Print"),
        "No Names DB (onayli yol yok)": kisisel_etsy(fmt="Digital, No Names"),
        "receipt farkli": kisisel_etsy(rid=9000777099),
    }

    def g2(modul):
        h = []
        for ad, k in kotu.items():
            rc, kr, ist, o = karar_kos(k, modul=modul)
            if not (rc == 2 and kr.get("belirsiz") is True and not ist):
                h.append(ad)
        return h

    h = g2(OG)
    t("G3 bilinen FAIL (12 kural disi girdi) -> belirsiz, istek YOK, URETIM YOK", not h, str(h))
    base = dict(burc1="CANCER", burc2="LEO", isim1=I1, isim2=I2, mesaj=MSJ, renk="DEEP_BLACK", olcu="11x14", teslim="")
    # ters secim: 1. burc LEO (isim1), 2. burc CANCER (isim2) -> cift CANCER_LEO, isim1 LEO'nun altinda (Name under Leo)
    rc, k, o = degisken_kos({**base, "burc1": "LEO", "burc2": "CANCER"})
    v = {x["ad"]: x["deger"] for x in k["kalemler"][0]["varyasyon"]} if k else {}
    t("G3 form: burc sirasi ters secilse de isim kendi burcunun altinda (cift alfabetik)", rc == 0 and v.get("Name under Leo") == I1 and v.get("Name under Cancer") == I2, str(rc))
    rc, k, o = degisken_kos({**base, "mesaj": "Sevgiyle ş é ğ İ ü"})
    rc2, kr, ist, o2 = karar_kos(k, "9000777002") if k else (9, {}, False, "")
    t("G3 form: Unicode mesaj (ş é ğ İ ü) gercek kapidan gecer, maskelenir", rc == 0 and rc2 == 0 and "::add-mask::Sevgiyle ş é ğ İ ü" in o and not sizinti(o + o2, ("Sevgiyle",)), o2[-200:])
    rc, k, o = degisken_kos({**base, "mesaj": "Forever 💛 us"})
    rc2, kr, ist, o2 = karar_kos(k, "9000777002") if k else (9, {}, False, "")
    EMOJI = (rc, rc2)                                        # olcum: gercek kapi emojiyi ne yapiyor (rapor; kapi degistirilmez)
    t("G3 form: emoji mesaj gercek kapinin karariyla (degisken adimi gecer, karar = siparis_v2_girdi; deger basilmaz)", rc == 0 and rc2 in (0, 2)
      and not sizinti(o + o2, ("Forever 💛 us",)), f"emoji sonuc {EMOJI}")
    print(f"OLCUM emoji mesaj: degisken {rc}, karar {rc2} (0 = gecti, 2 = belirsiz)")
    for ad, dd in (("burc secilmedi", dict(burc1="-")), ("renk bilinmiyor", dict(renk="GOLD")), ("olcu", dict(olcu="9x9")),
                   ("teslim", dict(teslim="kargo")), ("isim cok satir", dict(isim1="Ali\nVeli")), ("mesaj cok satir", dict(mesaj="bir\niki")),
                   ("burc yok", dict(burc2="OPHIUCHUS"))):
        rc, k, o = degisken_kos({**base, **dd})
        t(f"G3 degisken bilinen FAIL: {ad} -> cikis 2, KISISEL yok", rc == 2 and k is None, str(rc))
    # mutasyon: gercek kapi (siparis_v2_girdi.main) cagrisi kaldirilinca kural disi girdi kabul edilir -> G3 FAIL verir
    import importlib
    M = importlib.import_module("otomatik_girdi")
    asil = M.G.main
    def sahte_main(a):
        Path(a[5]).write_text("{}")
        return 0
    M.G.main = sahte_main
    try:
        h_m = g2(M)
    finally:
        M.G.main = asil
    t("G4 mutasyon: Etsy girdi kapisi kaldirilinca kural disi girdiler gecer (G3 FAIL verir)", len(h_m) >= 5, str(h_m))   # olculen: 5 kural yalniz gercek kapida (diger 7 on denetimde)
    # mutasyon: yol tablosu PW dijitali siparis_v2'ye yollarsa G1 FAIL (siparis_v2 PW dijitali reddeder)
    y_, _ = ortak.yol_sec("PURE_WHITE", "dijital")
    t("G4 yol tablosu: PW dijital siparis_v2'ye GITMEZ (siparis_v2 renk kurali) ve DB / CI / WP siparis_v2'ye gitmez",
      y_ == "giris" and all(ortak.yol_sec(r, x)[0] == "giris" for r in ("DEEP_BLACK", "CHAMPAGNE_IVORY", "WARM_PARCHMENT") for x in ("baski", "dijital")))
    t("G5 gizlilik: isim / mesaj yalniz ::add-mask:: satirinda (tum G ciktilari)", not sizinti(tum_cikti), str(sizinti(tum_cikti))[:200])
    rc, kr, ist, o = karar_kos(kisisel_etsy(ek=[dict(ad="Gift note", deger="Gizli Not Degeri")]))
    t("G5 gizlilik: bilinmeyen alanin degeri de maskelenir, acik basilmaz", "::add-mask::Gizli Not Degeri" in o and not sizinti(o, ("Gizli Not Degeri",)), o[-200:])
    # 9 Ara 2026 (saglik testi; Merkez A1 / A2 / A4): dijital ilan (Format yok), poster "Printed", farkli burcta Left / Right
    def k_ham(lid, var, rid=9000777001):
        return dict(receipt_id=rid, kalemler=[dict(listing_id=lid, sku=None, adet=1, varyasyon=var)])
    LRv = [dict(ad="Left name", deger=I1), dict(ad="Right name", deger=I2), dict(ad="Your message", deger=MSJ)]
    DJ = 4633972427                                                     # dijital78_ids.csv: PISCES_SCORPIO
    for renk, bek in (("Deep Black", "giris"), ("Midnight Blue", "siparis_v2"), ("Pure White", "giris")):
        rc, kr, ist, o = karar_kos(k_ham(DJ, [dict(ad="Color", deger=renk), dict(ad="Size", deger="11x14 in")] + LRv))
        tum_cikti += o
        t(f"G6 A1 dijital ilan (Format yok, '11x14 in', Left / Right) {renk} -> {bek}, teslim dijital", rc == 0 and kr.get("yol") == bek
          and kr.get("teslim") == "dijital" and kr.get("fmt") == "Digital, Your Names" and kr.get("cift") == "PISCES_SCORPIO" and ist, str(kr))
    rc, kr, ist, o = karar_kos(k_ham(4570140539, [dict(ad="Format", deger="Printed"), dict(ad="Color", deger="Deep Black"), dict(ad="Size", deger='11″ × 14″'),
                                                   dict(ad="Name under Aries", deger=I1), dict(ad="Name under Taurus", deger=I2), dict(ad="Your message", deger=MSJ)]))
    tum_cikti += o
    t("G6 A2 poster Format 'Printed' -> baski, fmt Printed, Your Names", rc == 0 and kr.get("teslim") == "baski" and kr.get("fmt") == "Printed, Your Names", str(kr))
    PSv = [dict(ad="Format", deger="Printed, Your Names"), dict(ad="Color", deger="Deep Black"), dict(ad="Size", deger='11″ × 14″')]
    rc, kr, ist, o = karar_kos(k_ham(4570205473, PSv + LRv))
    tum_cikti += o
    t("G6 A4 poster PISCES_SCORPIO Left / Right -> giris, istek isim1 = Left", rc == 0 and kr.get("yol") == "giris" and ist
      and json.loads((TD / "g" / "istek.json").read_text(encoding="utf-8")).get("isim1") == I1, str(kr))
    kotu_a = {"A4 karisik (Left name + Name under Scorpio)": k_ham(4570205473, PSv + [dict(ad="Left name", deger=I1), dict(ad="Name under Scorpio", deger=I2),
                                                                                    dict(ad="Your message", deger=MSJ)]),
              "A4 tek alan (yalniz Left name)": k_ham(4570205473, PSv + [dict(ad="Left name", deger=I1), dict(ad="Your message", deger=MSJ)]),
              "A1 dijital ilanda Format 'Printed'": k_ham(DJ, [dict(ad="Format", deger="Printed"), dict(ad="Color", deger="Deep Black"),
                                                               dict(ad="Size", deger="11x14 in")] + LRv),
              "A1 poster ilaninda Format yok": k_ham(4570205473, PSv[1:] + LRv),
              "A2 Format 'printed' (kucuk harf)": k_ham(4570140539, [dict(ad="Format", deger="printed")] + PSv[1:] + LRv)}
    h = []
    for ad, k in kotu_a.items():
        rc, kr, ist, o = karar_kos(k)
        tum_cikti += o
        if not (rc == 2 and kr.get("belirsiz") is True and not ist):
            h.append(ad)
    t("G6 bilinen FAIL (A1 / A2 / A4 kural disi, 5 girdi) -> belirsiz, istek YOK", not h, str(h))
    t("G6 gizlilik: A1 / A2 / A4 ciktilarinda isim / mesaj yalniz maske satirinda", not sizinti(tum_cikti), str(sizinti(tum_cikti))[:200])


def g_glif_testleri():
    import glif_kapi as GK
    t("G6 cmap okuyucu: Cinzel 367 / EBGaramond-Italic 1972 kod noktasi (fontTools 4.55.0 ile olculen deger), A ve Ş var, emoji yok",
      len(GK.cmap(str(FONT / "Cinzel.ttf"))) == 367 and len(GK.cmap(str(FONT / "EBGaramond-Italic.ttf"))) == 1972
      and ord("Ş") in GK.cmap(str(FONT / "Cinzel.ttf")) and ord("💛") not in GK.cmap(str(FONT / "EBGaramond-Italic.ttf")))
    def kos(**k):
        return karar_kos(kisisel_etsy(**k))
    rc, kr, ist, o = kos(msj="Forever 💛 us")
    t("G6 glif: emoji mesaj -> belirsiz 'glif yok', istek YOK, deger basilmaz", rc == 2 and any("mesaj: glif yok" in x for x in kr.get("sebep", [])) and not ist
      and not sizinti(o, ("Forever 💛 us",)), str(kr))
    rc, kr, ist, o = kos(i1="Ali💛")
    t("G6 glif: emoji isim -> belirsiz", rc == 2 and any("isim1: glif yok" in x for x in kr.get("sebep", [])), str(kr))
    rc, kr, ist, o = kos(i1="Şükrü", i2="José", msj="Sevgiyle ğ İ ñ é ß")
    t("G6 glif: Türkçe / aksanli harfler (fontta var) DB yolunda gecer", rc == 0 and kr.get("yol") == "giris", str(kr))
    rc, kr, ist, o = kos(i1="Şükrü", renk="Warm Parchment")
    t("G7 eski yol (WP): isim ASCII disi -> belirsiz (siparis-dijital kurali uretimden ONCE)", rc == 2 and any("eski yol" in x for x in kr.get("sebep", [])), str(kr))
    rc, kr, ist, o = kos(i1="Mary Ann", i2="Jo-Ellen", renk="Champagne Ivory")
    t("G7 eski yol (CI): ASCII harf / bosluk / tire gecer", rc == 0, str(kr))
    import otomatik_girdi as M
    asil = M.ek_kapilar
    M.ek_kapilar = lambda ist, yol, renk: []
    try:
        rc_m, kr_m, _, _ = kos(msj="Forever 💛 us")
    finally:
        M.ek_kapilar = asil
    t("G6 mutasyon: glif kapisi kaldirilinca emoji mesaj gecer (G6 FAIL verir)", rc_m == 0, str(kr_m))
    fk = os.environ.pop("FONT_KOK")
    try:
        try:
            with yakala():
                kos()
            fc = False
        except SystemExit as e:
            fc = "FONT_KOK" in str(e)
    finally:
        os.environ["FONT_KOK"] = fk
    t("G6 fail-closed: yazi tipi yoksa uretim karari verilmez (SystemExit)", fc)


# ================================================================= T: tara
def receipt(rid, lid=None, cift="CANCER_LEO"):
    k = kisisel_etsy(cift=cift)["kalemler"][0]
    return dict(receipt_id=rid, transactions=[dict(listing_id=lid or k["listing_id"], sku=None, quantity=1,
                                                   variations=[dict(formatted_name=v["ad"], formatted_value=v["deger"]) for v in k["varyasyon"]])])


def t_testleri():
    import tara as TA
    sim = 2_000_000_000.0
    t("T1 karar_ver tablosu", TA.karar_ver(None, sim) == ("tetikle", 1)
      and TA.karar_ver(dict(durum="tamam", deneme=1), sim)[0] == "atla" and TA.karar_ver(dict(durum="belirsiz"), sim)[0] == "atla"
      and TA.karar_ver(dict(durum="fail", deneme=2), sim)[0] == "atla"
      and TA.karar_ver(dict(durum="tetiklendi", deneme=1, zaman_epoch=sim - 600), sim)[0] == "atla"
      and TA.karar_ver(dict(durum="tetiklendi", deneme=1, zaman_epoch=sim - 5 * 3600), sim) == ("tetikle", 2)
      and TA.karar_ver(dict(durum="yarim", deneme=1, zaman_epoch=sim - 60), sim) == ("tetikle", 2)
      and TA.karar_ver(dict(durum="tetiklendi", deneme=2, zaman_epoch=sim - 5 * 3600), sim)[0] == "fail"
      and TA.karar_ver(dict(durum="garip"), sim)[0] == "atla")
    post = TA.poster_ilanlari()

    def iki_tur(modul):
        dz, o1, o2 = TD / "dz", TD / "o1", TD / "o2"
        for x in (dz, o1, o2):
            shutil.rmtree(x, ignore_errors=True)
        dz.mkdir()
        rcs = [receipt(9000777101), receipt(9000777102, cift="ARIES_LEO"), receipt(9000777103, lid=1234567890)]
        s1 = modul.isle(rcs, dz, o1, sim, post)
        for f in (o1 / "durum_yaz").glob("*.json"):
            shutil.copy(f, dz / f.name)
        s2 = modul.isle(rcs, dz, o2, sim + 60, post)
        return s1, s2, (o1 / "tetikle.tsv").read_text(), (o2 / "tetikle.tsv").read_text()
    s1, s2, tsv1, tsv2 = iki_tur(TA)
    t("T2 ilk tur: 2 poster siparisi tetiklenir, poster disi 1 sayilir; KISISEL ve durum yazilir", s1["tetikle"] == 2 and s1["poster_degil"] == 1
      and len(tsv1.splitlines()) == 2 and all(len(x.split("\t")) == 3 for x in tsv1.splitlines()), f"{s1} {tsv1!r}")
    t("T2 cift islem YOK: ikinci tur (durum tetiklendi, yas < 120 dk) 0 tetikleme", s2["tetikle"] == 0 and s2["atla"] == 2 and tsv2 == "", str(s2))
    asil = TA.karar_ver
    TA.karar_ver = lambda d, s: ("tetikle", 1)
    try:
        _, s2m, _, _ = iki_tur(TA)
    finally:
        TA.karar_ver = asil
    t("T2 mutasyon: durum kontrolu kaldirilinca ikinci tur yeniden tetikler (T2 FAIL verir)", s2m["tetikle"] == 2, str(s2m))
    dz, o3 = TD / "dz3", TD / "o3"
    shutil.rmtree(dz, ignore_errors=True); shutil.rmtree(o3, ignore_errors=True); dz.mkdir()
    i_ = ortak.iz("9000777101")
    (dz / f"{i_}.json").write_text(json.dumps(dict(durum="tetiklendi", deneme=1, zaman_epoch=sim - 5 * 3600)))
    s3 = TA.isle([receipt(9000777101)], dz, o3, sim, post, aktif=lambda: False)
    t("T3 yarim kalan (tetiklendi, 5 saat) yeniden tetiklenir, deneme 2", s3["tetikle"] == 1 and (o3 / "tetikle.tsv").read_text().strip().endswith("\t2"), str(s3))
    (dz / f"{i_}.json").write_text(json.dumps(dict(durum="tetiklendi", deneme=2, zaman_epoch=sim - 5 * 3600)))
    shutil.rmtree(o3)
    s4 = TA.isle([receipt(9000777101)], dz, o3, sim, post, aktif=lambda: False)
    dy = json.loads((o3 / "durum_yaz" / f"{i_}.json").read_text())
    t("T3 deneme siniri: 2. deneme de yarim -> fail yazilir, tetikleme YOK", s4["fail"] == 1 and s4["tetikle"] == 0 and dy["durum"] == "fail", str(s4))
    k = os.environ.pop("SIPARIS_IZ_ANAHTARI")
    try:
        shutil.rmtree(o3)
        s5 = TA.isle([receipt(9000777101)], TD / "bos_yok", o3, sim, post)
    finally:
        os.environ["SIPARIS_IZ_ANAHTARI"] = k
    t("T3 iz anahtari yoksa siparis tetiklenmez (izsiz sayilir)", s5["izsiz"] == 1 and s5["tetikle"] == 0, str(s5))

    class SahteApi:
        def __init__(self, toplam, kalan):
            self.remaining, self.calls, self._t, self._k = None, 0, toplam, kalan
        def get(self, path, params=None):
            self.calls += 1
            ofs = params["offset"]
            n = max(0, min(100, self._t - ofs))
            self.remaining = self._k - self.calls
            return dict(count=self._t, results=[dict(receipt_id=9000800000 + ofs + i, transactions=[]) for i in range(n)])
    a = SahteApi(150, 500)
    with yakala() as o:
        r = TA.oku(a, "1", 1800000000)
    maske = [x for x in o.getvalue().splitlines() if x.startswith("::add-mask::")]
    t("T4 sayfali okuma: 150 siparis 2 istek; her receipt ONCE maskelenir", len(r) == 150 and a.calls == 2 and len(maske) == 150
      and len(o.getvalue().splitlines()) == 150, f"{len(r)} {a.calls}")
    a = SahteApi(250, 12)
    try:
        with yakala():
            TA.oku(a, "1", 1800000000)
        dur = False
    except SystemExit as e:
        dur = "kota kapisi" in str(e)
    t("T4 kota kapisi: kalan 11 < tahmini 2 + 10 -> DUR (2. sayfa istenmez)", dur and a.calls == 1, str(a.calls))
    for ad, env in (("BASLANGIC yok", {"BASLANGIC": ""}), ("BASLANGIC gecersiz", {"BASLANGIC": "123"}), ("iz anahtari yok", {"BASLANGIC": "1800000000", "SIPARIS_IZ_ANAHTARI": ""})):
        e = dict(os.environ, **env)
        r = subprocess.run([sys.executable, str(SO / "tara.py"), "--durum", str(TD), "--out", str(TD / "ox")], env=e, capture_output=True, text=True, timeout=60)
        t(f"T5 zorunlu ayar: {ad} -> cikis 2, Etsy istegi YOK", r.returncode == 2 and "::error::" in r.stdout, r.stdout[-200:] + r.stderr[-200:])
    t("T6 zaman_asimi atlanir; uretimde < 240 dk atlanir, >= 240 dk yeniden", TA.karar_ver(dict(durum="zaman_asimi", deneme=1), sim)[0] == "atla"
      and TA.karar_ver(dict(durum="uretimde", deneme=1, zaman_epoch=sim - 200 * 60), sim)[0] == "atla"
      and TA.karar_ver(dict(durum="uretimde", deneme=1, zaman_epoch=sim - 250 * 60), sim) == ("tetikle", 2))
    dz, o6 = TD / "dz6", TD / "o6"
    for aktif, bek in ((True, 0), (False, 1)):
        shutil.rmtree(dz, ignore_errors=True); shutil.rmtree(o6, ignore_errors=True); dz.mkdir()
        (dz / f"{i_}.json").write_text(json.dumps(dict(durum="uretimde", deneme=1, zaman_epoch=sim - 300 * 60)))
        s6 = TA.isle([receipt(9000777101), receipt(9000777102, cift="ARIES_LEO")], dz, o6, sim, post, aktif=lambda: aktif)
        t(f"T6 yeniden deneme, aktif uretim {'VAR -> ertelenir' if aktif else 'yok -> tetiklenir'}; yeni siparis her durumda tetiklenir",
          s6["tetikle"] == 1 + bek and s6["ertele"] == 1 - bek, str(s6))
    import importlib.util
    kaynak = (SO / "tara.py").read_text()
    m = kaynak.replace("        if durum and n > 1:", "        if False:", 1)
    M = importlib.util.module_from_spec(importlib.util.spec_from_loader("tara_m", loader=None))
    M.__dict__["__file__"] = str(SO / "tara.py")
    exec(compile(m, "tara_m", "exec"), M.__dict__)
    shutil.rmtree(o6, ignore_errors=True); shutil.rmtree(dz, ignore_errors=True); dz.mkdir()
    (dz / f"{i_}.json").write_text(json.dumps(dict(durum="uretimde", deneme=1, zaman_epoch=sim - 300 * 60)))
    s6m = M.isle([receipt(9000777101)], dz, o6, sim, post, aktif=lambda: True)
    t("T6 mutasyon: aktif uretim denetimi kaldirilinca aktifken de yeniden tetikler (T6 FAIL verir)", m != kaynak and s6m["tetikle"] == 1, str(s6m))


# ================================================================= B: bekle
BENIM = 47600000000


def b_env(**k):
    e = dict(R="9000777201", IZ=ortak.iz("9000777201"), YOL="siparis_v2", ALT="", RENK="MIDNIGHT_BLUE", OLCU="11x14", TESLIM="baski", URUN="poster",
             CIFT="CANCER_LEO", TUR="degisken", ETIKET="TEST 9000777201", T0=str(time.time() - 30), GITHUB_RUN_ID=str(BENIM),
             GITHUB_REPOSITORY="sahte/depo", AZAMI_DK="5", ARALIK_SN="0", RUNNER_TEMP=str(TD / "rt"))
    e.update(k)
    return e


def b_kos(env, kosular=None, tum_bitti=(False, False, False, False), saat=None):
    """saat: SahteZaman verilirse bekle.py'nin time modulu onunla degisir (gercek bekleme ve gercek zaman yarisi yok; kararsizlik giderme, 12 Ara)."""
    import bekle as BK
    BK.GH_ISTEK["n"] = 0
    asil_gh, asil_hb, asil_time = BK.gh, BK.hepsi_bitti, BK.time
    BK.gh = lambda yol: (kosular or {}).get(yol.rsplit("/", 1)[-1], {})
    BK.hepsi_bitti = lambda d, t0: tum_bitti
    if saat is not None:
        BK.time = saat
    os.environ.update(GITHUB_REPOSITORY=env["GITHUB_REPOSITORY"], GITHUB_RUN_ID=env["GITHUB_RUN_ID"])   # bekle.py modul fonksiyonlari ortamdan okur
    try:
        with yakala() as o:
            rc = BK.bekle(env)
    finally:
        BK.gh, BK.hepsi_bitti, BK.time = asil_gh, asil_hb, asil_time
    return rc, o.getvalue()


def csv_oku(p):
    p = DRIVE / p
    return p.read_text(encoding="utf-8") if p.exists() else ""


def b_ek_testleri():
    import bekle as BK
    kid = BENIM + 5
    # YUKSEK 1: yeni yol klasorunde ana kopya (7200x10800, olcusuz ad) + _2000 + _<olcu>: yalniz _<olcu> teslim; boyut siniri yalniz ona
    drive_sifirla()
    g = DRIVE / "GPTROOT/SIPARIS_ISIM/GPT/AstroLoveArt_9000777201"
    yaz(g / "SURE.json", json.dumps(dict(kosu=kid)))
    yaz(g / "AstroLoveArt_Cancer_Leo_Deep_Black.jpg", b"a" * 9000)
    yaz(g / "AstroLoveArt_Cancer_Leo_Deep_Black_2000.jpg", b"b" * 500)
    yaz(g / "AstroLoveArt_Cancer_Leo_Deep_Black_11x14.jpg", b"c" * 2500)
    kos2 = {str(kid): dict(status="completed", conclusion="success", path=".github/workflows/siparis-giris.yml")}
    env = b_env(YOL="giris", ALT="yeni", RENK="DEEP_BLACK", TESLIM="dijital")
    asil = dict(BK.BOYUT_SINIRI)
    BK.BOYUT_SINIRI["dijital"] = 5000                         # olcek: ana kopya (9 KB) asar, teslim (2.5 KB) asmaz
    try:
        rc, o = b_kos(env, kos2)
        li = csv_oku("OFIS/SIPARIS_LINKLER.csv")
        t("B10 yalniz AstroLoveArt_*_<OLCU>.jpg teslim: ana kopya / _2000 linklenmez, boyut kapisina takilmaz", rc == 0 and li.count("drive.google.com/file/d/") == 1, o[-200:] + li[-200:])
        fn = BK.teslim_dosyalari
        BK.teslim_dosyalari = lambda l_, o_, t_: [f for f in l_ if not f.get("IsDir") and f["Name"].startswith("AstroLoveArt_") and "SURE" not in f["Name"]]
        drive_sifirla(); yaz(g / "SURE.json", json.dumps(dict(kosu=kid))); yaz(g / "AstroLoveArt_Cancer_Leo_Deep_Black.jpg", b"a" * 9000); yaz(g / "AstroLoveArt_Cancer_Leo_Deep_Black_11x14.jpg", b"c" * 2500)
        rc_m, _ = b_kos(env, kos2)
        BK.teslim_dosyalari = fn
        t("B10 mutasyon: olcu suzgeci kaldirilinca ana kopya boyut kapisina takilir (B10 FAIL verir)", rc_m == 1)
    finally:
        BK.BOYUT_SINIRI.update(asil)
    # YUKSEK 3: eski yol ilgisiz kosulari BEKLEMEZ
    drive_sifirla()
    e_ = DRIVE / "ASTROLOVE/TEMP/SIPARIS_ISIM/DIJITAL/9000777201"
    yaz(e_ / "OZET.json", json.dumps(dict(gecti=True, tek_jpg=dict(dosya="AstroLoveArt_Leo_Virgo_Warm_Parchment_24x30.jpg", g=dict(mb=0.0)))))
    yaz(e_ / "AstroLoveArt_Leo_Virgo_Warm_Parchment_24x30.jpg", b"w" * 3000)
    rc, o = b_kos(b_env(YOL="giris", ALT="eski", RENK="WARM_PARCHMENT", OLCU="24x30", TESLIM="dijital", AZAMI_DK="1"), {}, (True, False, False, False))
    t("B11 eski yol: baska siparislerin kosulari surerken de OZET + kararli listeyle sonuclanir", rc == 0, o[-200:])
    # ORTA 5: GitHub API hatasi kosuyu dusurmez
    drive_sifirla()
    yaz(DRIVE / f"ASTROLOVE/SIPARIS/9000777201/V2_{kid}/AstroLoveArt_Cancer_Leo_Midnight_Blue_11x14.jpg", b"j")
    import bekle as BK2
    asil_gh = BK2.gh
    try:
        BK2.GH_ISTEK["n"] = 0
        os.environ.update(GITHUB_REPOSITORY="sahte/depo", GITHUB_RUN_ID=str(BENIM))
        def hata(yol):
            raise OSError("ag")
        BK2.urllib.request.urlopen = hata
        with yakala() as o:
            rc = BK2.bekle(b_env(T0=str(time.time() - 1), AZAMI_DK="0.03", ARALIK_SN="0.3"))
    finally:
        BK2.gh = asil_gh
        BK2.urllib.request.urlopen = _ag_yok
    du = json.loads((DRIVE / f"ASTROLOVE/SIPARIS/OTOMATIK_DURUM/{ortak.iz('9000777201')}.json").read_text())
    t("B12 GitHub API hatasi: traceback YOK, durum yazilir (zaman_asimi), cikis 3", rc == 3 and du["durum"] == "zaman_asimi", o.getvalue()[-200:])
    # hepsi_bitti gercek mantik (taklitsiz): kendi kosusundan eski kosu sayilmaz, suren kosu = bitmedi, API hatasi = bitmedi
    os.environ.update(GITHUB_REPOSITORY="sahte/depo", GITHUB_RUN_ID=str(BENIM))
    yanit = {"siparis-giris.yml": dict(workflow_runs=[dict(id=BENIM - 3, status="in_progress"), dict(id=BENIM + 2, status="completed", conclusion="success")]),
             "siparis-dijital.yml": dict(workflow_runs=[dict(id=BENIM + 4, status="completed", conclusion="failure")])}
    BK.gh = lambda yol: next((v for k, v in yanit.items() if f"/workflows/{k}/" in yol), None)
    r1 = BK.hepsi_bitti(["siparis-giris.yml", "siparis-dijital.yml"], time.time())
    yanit["siparis-dijital.yml"]["workflow_runs"].append(dict(id=BENIM + 6, status="in_progress"))
    r2 = BK.hepsi_bitti(["siparis-giris.yml", "siparis-dijital.yml"], time.time())
    BK.gh = lambda yol: None
    r3 = BK.hepsi_bitti(["siparis-giris.yml"], time.time())
    BK.gh = asil_gh
    t("B13 hepsi_bitti: eski kosu (id <= kendi) sayilmaz, suren kosu bitmedi, API hatasi bitmedi", r1 == (True, True, True, True) and r2[1] is False and r3 == (False, False, False, False), f"{r1} {r2} {r3}")
    # ORTA 4 / 6: durum oku-sonra-yaz
    drive_sifirla()
    iz_ = ortak.iz("9000777201")
    yaz(DRIVE / f"ASTROLOVE/SIPARIS/OTOMATIK_DURUM/{iz_}.json", json.dumps(dict(durum="uretimde", kosu=str(BENIM + 50), deneme=2)))
    with yakala():
        BK.durum_yaz(b_env(DENEME="1"), "fail", "FAIL", "x", TD / "rt2")
    d1 = json.loads((DRIVE / f"ASTROLOVE/SIPARIS/OTOMATIK_DURUM/{iz_}.json").read_text())
    yaz(DRIVE / f"ASTROLOVE/SIPARIS/OTOMATIK_DURUM/{iz_}.json", json.dumps(dict(durum="tetiklendi", deneme=2)))
    with yakala():
        BK.durum_yaz(b_env(DENEME="1"), "tamam", "PASS", "", TD / "rt2")
    d2 = json.loads((DRIVE / f"ASTROLOVE/SIPARIS/OTOMATIK_DURUM/{iz_}.json").read_text())
    os.environ["SAHTE_BOZ"] = f"OTOMATIK_DURUM/{iz_}.json"
    try:
        with yakala():
            ok_b = BK.durum_yaz(b_env(DENEME="1"), "fail", "FAIL", "x", TD / "rt2")
    finally:
        os.environ.pop("SAHTE_BOZ")
    t("B14 durum: baska kosunun 'uretimde' sahipligi ezilmez; deneme azalmaz (2 kalir)", d1["kosu"] == str(BENIM + 50) and d1["durum"] == "uretimde" and d2["deneme"] == 2 and d2["durum"] == "tamam", f"{d1} {d2}")
    t("B14 durum okunamazsa (dosya var) yazim da yok (fail-closed, kosu kirmizi)", ok_b is False)


def b_eski_testleri():
    import threading
    import bekle as BK
    e_ = DRIVE / "ASTROLOVE/TEMP/SIPARIS_ISIM/DIJITAL/9000777201"
    ad = "AstroLoveArt_Leo_Virgo_Warm_Parchment_24x30.jpg"
    oz = json.dumps(dict(gecti=True, tek_jpg=dict(dosya=ad, g=dict(mb=0.02))))      # 20000 bayt
    env = b_env(YOL="giris", ALT="eski", RENK="WARM_PARCHMENT", OLCU="24x30", TESLIM="dijital", AZAMI_DK="0.06", ARALIK_SN="0.4")

    def senaryo(jpg_bayt=None, gecikme=None):
        # SAHTE SAAT (12 Ara kararsizlik duzeltmesi): onceki surum gercek threading.Timer(1.2 sn) + gercek 3,6 sn butce kullaniyordu; yavas
        # kosucuda JPG butce icinde dusemeyince B15 aralikli FAIL veriyordu. Simdi sleep() saati ilerletir, JPG sahte saatin t0+gecikme anindadir.
        drive_sifirla()
        yaz(e_ / "OZET.json", oz)
        t0_ = time.time()
        if jpg_bayt is not None and not gecikme:
            yaz(e_ / ad, b"x" * jpg_bayt)

        def kanca(tt):
            if jpg_bayt is not None and gecikme and tt - t0_ >= gecikme and not (e_ / ad).exists():
                yaz(e_ / ad, b"x" * jpg_bayt)
        rc, o = b_kos(dict(env, T0=str(t0_)), {}, (True, True, True, True), saat=SahteZaman(t0_, kanca))
        du = json.loads((DRIVE / f"ASTROLOVE/SIPARIS/OTOMATIK_DURUM/{ortak.iz('9000777201')}.json").read_text())
        return rc, du, csv_oku("OFIS/SIPARIS_LINKLER.csv")
    rc, du, li = senaryo(20000, gecikme=1.2)
    t("B15 eski yol: OZET once, JPG 1.2 sn sonra duser -> PASS (yanlis FAIL yok)", rc == 0 and du["durum"] == "tamam" and "drive.google.com" in li, li[-200:])
    rc, du, li = senaryo(None)
    t("B16 eski yol: JPG hic dusmez -> FAIL DEGIL, 'BEKLIYOR / KONTROL ET' + cikis 3, durum kontrol_et", rc == 3 and du["durum"] == "kontrol_et"
      and "BEKLIYOR / KONTROL ET" in li, li[-200:])
    rc, du, li = senaryo(50000)
    t("B17 eski yol: JPG boyutu OZET ile eslesmiyor -> kontrol_et (link YOK)", rc == 3 and du["durum"] == "kontrol_et" and "drive.google.com" not in li, li[-200:])
    asil = BK.eski_teslim_tamam
    BK.eski_teslim_tamam = lambda o, d, ol, t0: (True, "")
    try:
        rc_m, du_m, _ = senaryo(None)
    finally:
        BK.eski_teslim_tamam = asil
    t("B16 mutasyon: teslim dosyasi denetimi kaldirilinca JPG yokken FAIL yazilir (B16 FAIL verir)", rc_m == 1 and du_m["durum"] == "fail", str(du_m))
    import tara as TA
    t("B16 tara kontrol_et durumunu yeniden tetiklemez", TA.karar_ver(dict(durum="kontrol_et", deneme=1, zaman_epoch=0), 2_000_000_000.0)[0] == "atla")


def s_yaris_testleri():
    """KARARLAR_77 madde 2: ayni siparise es zamanli iki sahiplenme -> yalniz biri uretir (gercek betik, iki alt surec, sahte Drive)."""
    iz_ = ortak.iz("9000777701")

    def iki_kos(betik):
        drive_sifirla()
        (DRIVE / "ASTROLOVE/SIPARIS/OTOMATIK_DURUM").mkdir()
        e = dict(os.environ, SAHIP_BEKLE_SN="4", GITHUB_REPOSITORY="sahte/depo")   # 12 Ara: 1,5 -> 4 sn; yavas kosucuda 2. surec gec baslayinca ikisi de devralabiliyordu (yaris penceresi genisletildi)
        ps = [subprocess.Popen([sys.executable, str(betik), "etsy", iz_], env=dict(e, GITHUB_RUN_ID=str(BENIM + k)), stdout=subprocess.PIPE,
                               stderr=subprocess.STDOUT, text=True) for k in (1, 2)]
        return [p.wait(timeout=60) for p in ps]
    rcs = iki_kos(SO / "sahiplen.py")
    t("S7 es zamanli iki sahiplenme: yalniz BIRI devralir (yaz + bekle + geri oku)", sorted(rcs) == [0, 1], str(rcs))
    m = (SO / "sahiplen.py").read_text().replace("    if str(k) != kendi:", "    if False:", 1)
    mp = SO / "_sahiplen_mut_test.py"
    mp.write_text(m)
    try:
        rcs_m = iki_kos(mp)
    finally:
        mp.unlink()
    t("S7 mutasyon: geri okuma kontrolu kaldirilinca ikisi de devralir (S7 FAIL verir)", rcs_m == [0, 0], str(rcs_m))
    # form: ayni girdiler iki kez
    import sahiplen as SH
    os.environ.update(GITHUB_REPOSITORY="sahte/depo")
    drive_sifirla(); (DRIVE / "ASTROLOVE/SIPARIS/OTOMATIK_DURUM").mkdir()
    asil = SH.kosu_durumu
    SH.kosu_durumu = lambda k: "in_progress"
    try:
        os.environ["GITHUB_RUN_ID"] = str(BENIM + 1)
        with yakala():
            r1 = SH.form("f" + "a" * 15)
        os.environ["GITHUB_RUN_ID"] = str(BENIM + 2)
        with yakala():
            r2 = SH.form("f" + "a" * 15)
            r3 = SH.form("f" + "b" * 15)
    finally:
        SH.kosu_durumu = asil
        os.environ["GITHUB_RUN_ID"] = str(BENIM)
    t("S8 form: ayni form ilk kosu surerken ikinci kez -> DUR; farkli form -> devralir", (r1, r2, r3) == (0, 1, 0), str((r1, r2, r3)))


def s_testleri():
    import sahiplen as SH
    os.environ.update(GITHUB_REPOSITORY="sahte/depo", GITHUB_RUN_ID=str(BENIM))
    iz_ = ortak.iz("9000777601")
    yol = DRIVE / f"ASTROLOVE/SIPARIS/OTOMATIK_DURUM/{iz_}.json"
    genv = TD / "senv"

    def kos(kaynak, durum=None, st="completed", klasor=True, modul=SH):
        drive_sifirla()
        if klasor:
            (DRIVE / "ASTROLOVE/SIPARIS/OTOMATIK_DURUM").mkdir()
        if durum is not None:
            yaz(yol, durum if isinstance(durum, str) else json.dumps(durum))
        genv.write_text("")
        os.environ["GITHUB_ENV"] = str(genv)
        asil = modul.kosu_durumu
        modul.kosu_durumu = lambda k: st
        try:
            with yakala() as o:
                try:
                    rc = modul.main(kaynak, iz_)
                except SystemExit as e:
                    rc = 1 if e.code else 0
                    print(e.code)
        finally:
            modul.kosu_durumu = asil
            os.environ.pop("GITHUB_ENV")
        try:
            d = json.loads(yol.read_text()) if yol.exists() else {}
        except ValueError:
            d = {}
        return rc, d, genv.read_text(), o.getvalue()
    rc, d, ge, o = kos("degisken", klasor=False)
    t("S1 ilk kosu (durum klasoru yok): sahiplenir, uretimde + kosu, DENEME=1", rc == 0 and d.get("durum") == "uretimde" and d.get("kosu") == str(BENIM) and "DENEME=1" in ge, o)
    rc, d, ge, o = kos("etsy", dict(durum="tetiklendi", deneme=2))
    t("S2 taramanin yazdigi deneme 2 devralinir (DENEME=2)", rc == 0 and d.get("deneme") == 2 and "DENEME=2" in ge, o)
    rc, d, ge, o = kos("etsy", dict(durum="tamam", deneme=1))
    t("S3 tamam + etsy -> DUR (yeniden uretim yok)", rc == 1 and d.get("durum") == "tamam", o)
    rc, d, ge, o = kos("degisken", dict(durum="tamam", deneme=1))
    t("S3 tamam + degisken, yeniden_uret YOK -> DUR (kontrolsuz yeniden uretim yok, KARARLAR_81 m4)", rc == 1 and d.get("durum") == "tamam", o)
    os.environ["YENIDEN"] = "1"
    try:
        rc, d, ge, o = kos("degisken", dict(durum="tamam", deneme=1))
    finally:
        os.environ.pop("YENIDEN")
    t("S3 tamam + degisken + yeniden_uret -> bilerek sahiplenir", rc == 0 and d.get("durum") == "uretimde", o)
    for du_, kay, bek in (("fail", "etsy", 1), ("kontrol_et", "etsy", 1), ("zaman_asimi", "etsy", 1), ("belirsiz", "etsy", 1), ("yarim", "etsy", 0),
                          ("belirsiz", "degisken", 0), ("fail", "degisken", 1), ("zaman_asimi", "degisken", 1)):
        rc, d, ge, o = kos(kay, dict(durum=du_, deneme=1, kosu=str(BENIM - 9)))
        t(f"S9 {kay} + onceki durum {du_} -> {'DUR' if bek else 'devral'} (yeniden uretim yalniz taramanin kontrollu denemesi / yeniden_uret)", rc == bek
          and (du_ != "zaman_asimi" or "KONTROL ET" in o), o[-200:])
    for st, bek in (("in_progress", 1), ("queued", 1), (None, 1), ("completed", 1)):
        rc, d, ge, o = kos("etsy", dict(durum="uretimde", kosu=str(BENIM - 7), deneme=1), st=st)
        t(f"S4 etsy + baska kosu uretimde ({st or 'API hatasi'}) -> DUR (bitmis olsa da: yeniden deneme yalniz tara 'tetiklendi' ile)", rc == bek, o)
    os.environ["YENIDEN"] = "1"
    try:
        for st, bek in (("in_progress", 1), ("completed", 0)):
            rc, d, ge, o = kos("degisken", dict(durum="uretimde", kosu=str(BENIM - 7), deneme=1), st=st)
            t(f"S4 degisken + yeniden_uret + baska kosu uretimde ({st}) -> {'DUR (aktif)' if bek else 'devral'}", rc == bek, o)
    finally:
        os.environ.pop("YENIDEN")
    rc, d, ge, o = kos("etsy", "{bozuk")
    t("S5 durum dosyasi var ama bozuk -> DUR (fail-closed)", rc == 1, o)
    import importlib.util
    kaynak = (SO / "sahiplen.py").read_text()
    m = kaynak.replace('        if st is None or st in AKTIF:\n            return st or "okunamadi"', '        if False:\n            return ""', 1)
    sp = importlib.util.spec_from_loader("sahiplen_m", loader=None)
    M = importlib.util.module_from_spec(sp)
    M.__dict__["__file__"] = str(SO / "sahiplen.py")
    exec(compile(m, "sahiplen_m", "exec"), M.__dict__)
    os.environ["YENIDEN"] = "1"
    try:
        rc, d, ge, o = kos("degisken", dict(durum="uretimde", kosu=str(BENIM - 7), deneme=1), st="in_progress", modul=M)
    finally:
        os.environ.pop("YENIDEN")
    t("S6 mutasyon: aktif kosu denetimi kaldirilinca aktif baska kosu varken devralinir (S4 FAIL verir)", m != kaynak and rc == 0, o)


def b_testleri():
    import bekle as BK
    drive_sifirla()
    yaz(DRIVE / "OFIS/SIPARIS_HAT_OLCUM.csv", ",".join(ortak.OLCUM_BASLIK) + "\n2026-12-05,test,LEO_VIRGO,WARM_PARCHMENT,24x30,eski,1,a,b,c,d,e,PASS,yok,not\n")
    onceki = csv_oku("OFIS/SIPARIS_HAT_OLCUM.csv")
    kid = BENIM + 5
    v2 = DRIVE / f"ASTROLOVE/SIPARIS/9000777201/V2_{kid}"
    yaz(v2 / "AstroLoveArt_Cancer_Leo_Midnight_Blue_11x14.jpg", b"j" * 5000)
    yaz(v2 / "AstroLoveArt_Cancer_Leo_Midnight_Blue_11x14_Preview.jpg", b"p" * 100)
    yaz(v2 / "KESIT_OZET.json", "{}")
    yaz(DRIVE / f"ASTROLOVE/SIPARIS/9000777201/V2_{BENIM - 9}/AstroLoveArt_eski.jpg", b"e")       # eski kosu: dikkate alinmaz
    kos = {str(kid): dict(status="completed", conclusion="success", path=".github/workflows/siparis-yardimci.yml", updated_at="2026-12-05T17:00:00Z")}
    rc, o = b_kos(b_env(), kos)
    li, ol = csv_oku("OFIS/SIPARIS_LINKLER.csv"), csv_oku("OFIS/SIPARIS_HAT_OLCUM.csv")
    du = json.loads((DRIVE / f"ASTROLOVE/SIPARIS/OTOMATIK_DURUM/{ortak.iz('9000777201')}.json").read_text())
    t("B1 siparis_v2 PASS: cikis 0, link (yalniz teslim dosyasi, ozel Drive linki), olcum, durum tamam", rc == 0 and li.count("drive.google.com/file/d/") == 1
      and "TEST 9000777201" in li and "PASS" in li and du["durum"] == "tamam", o[-300:] + li)
    t("B1 olcum satiri: eski satirlar korunur, receipt YOK, opak iz var, ucretli_api yok", ol.startswith(onceki) and "9000777201" not in ol
      and f"iz={ortak.iz('9000777201')}" in ol and ",yok," in ol.splitlines()[-1], ol[-300:])
    t("B1 log: receipt / isim yok", "9000777201" not in o and not sizinti(o), o[-200:])
    drive_sifirla()
    yaz(DRIVE / f"ASTROLOVE/SIPARIS/9000777201/V2_{kid}/KESIT_OZET.json", "{}")
    kos[str(kid)]["conclusion"] = "failure"
    rc, o = b_kos(b_env(), kos)
    li = csv_oku("OFIS/SIPARIS_LINKLER.csv")
    t("B2 siparis_v2 kapi FAIL: cikis 1, link YOK, durum fail", rc == 1 and "drive.google.com" not in li and "FAIL" in li, o[-200:])
    drive_sifirla()
    g = DRIVE / "GPTROOT/SIPARIS_ISIM/GPT/AstroLoveArt_9000777201"
    yaz(g / "SURE.json", json.dumps(dict(kosu=kid)))
    yaz(g / "AstroLoveArt_Cancer_Leo_Deep_Black_11x14.jpg", b"j" * 2500)
    kos2 = {str(kid): dict(status="completed", conclusion="success", path=".github/workflows/siparis-giris.yml")}
    env = b_env(YOL="giris", ALT="yeni", RENK="DEEP_BLACK", TESLIM="dijital")
    rc, o = b_kos(env, kos2)
    t("B3 giris yeni dijital PASS (2.5 KB < 20 MB)", rc == 0, o[-200:])
    asil = dict(ortak.BOYUT_SINIRI)
    BK.BOYUT_SINIRI["dijital"] = 2000                       # olcek: 2.5 KB dosya > 2 KB sinir (20 MB'in yerine)
    try:
        drive_sifirla(); yaz(g / "SURE.json", json.dumps(dict(kosu=kid))); yaz(g / "AstroLoveArt_Cancer_Leo_Deep_Black_11x14.jpg", b"j" * 2500)
        rc, o = b_kos(env, kos2)
        li = csv_oku("OFIS/SIPARIS_LINKLER.csv")
        t("B3 boyut siniri: dijital sinir asilinca PASS kosu FAIL olur, link YOK", rc == 1 and "boyut siniri" in li and "drive.google.com" not in li, li[-200:])
        BK.BOYUT_SINIRI["dijital"] = 10 ** 12               # mutasyon: sinir kaldirildi -> ayni dosya gecer (B3 FAIL verir)
        drive_sifirla(); yaz(g / "SURE.json", json.dumps(dict(kosu=kid))); yaz(g / "AstroLoveArt_Cancer_Leo_Deep_Black_11x14.jpg", b"j" * 2500)
        BK.BOYUT_SINIRI["dijital"] = 10 ** 12
        rc_m, _ = b_kos(env, kos2)
        t("B3 mutasyon: boyut kapisi kaldirilinca asan dosya gecer (B3 FAIL verir)", rc_m == 0)
    finally:
        BK.BOYUT_SINIRI.update(asil)
    drive_sifirla()
    e_ = DRIVE / "ASTROLOVE/TEMP/SIPARIS_ISIM/DIJITAL/9000777201"
    yaz(e_ / "OZET.json", json.dumps(dict(gecti=True, tek_jpg=dict(dosya="AstroLoveArt_Leo_Virgo_Warm_Parchment_24x30.jpg", g=dict(mb=0.0)))))
    yaz(e_ / "AstroLoveArt_Leo_Virgo_Warm_Parchment_24x30.jpg", b"w" * 3000)
    env = b_env(YOL="giris", ALT="eski", RENK="WARM_PARCHMENT", OLCU="24x30", TESLIM="dijital", AZAMI_DK="1")
    rc, o = b_kos(env, {}, (True, True, True, True))
    t("B4 giris eski PASS: OZET gecti + iki ardisik ayni listeleme + kosular bitti", rc == 0 and "PASS" in csv_oku("OFIS/SIPARIS_LINKLER.csv"), o[-200:])
    drive_sifirla()
    yaz(e_ / "OZET.json", json.dumps(dict(gecti=False)))
    rc, o = b_kos(env, {}, (True, True, True, True))
    t("B4 giris eski FAIL: OZET gecti false -> cikis 1", rc == 1, o[-200:])
    drive_sifirla()
    rc, o = b_kos(b_env(T0=str(time.time() - 400), AZAMI_DK="10"), {}, (True, True, False, False))
    t("B5 cikti yok + hedef kosular bitti -> erken FAIL (zaman asimi beklenmez)", rc == 1 and "Drive ciktisi yok" in csv_oku("OFIS/SIPARIS_LINKLER.csv"), o[-200:])
    drive_sifirla()
    yaz(DRIVE / f"ASTROLOVE/SIPARIS/9000777201/V2_{BENIM - 9}/AstroLoveArt_eski.jpg", b"e")
    rc, o = b_kos(b_env(T0=str(time.time() - 1), AZAMI_DK="0.05", ARALIK_SN="0.5"), {}, (True, False, False, False))
    du = json.loads((DRIVE / f"ASTROLOVE/SIPARIS/OTOMATIK_DURUM/{ortak.iz('9000777201')}.json").read_text())
    t("B6 zaman asimi -> cikis 3, durum zaman_asimi (son durum: otomatik yeniden deneme YOK); eski kosu klasoru sayilmaz", rc == 3 and du["durum"] == "zaman_asimi", o[-200:])
    drive_sifirla()
    yaz(v2 / "AstroLoveArt_Cancer_Leo_Midnight_Blue_11x14.jpg", b"j")
    kos3 = {str(kid): dict(status="completed", conclusion="success", path=".github/workflows/baska.yml")}
    rc, o = b_kos(b_env(), kos3)
    t("B7 cikti klasorundeki kosu beklenen is akisi degil -> FAIL", rc == 1, o[-200:])
    drive_sifirla()
    yaz(DRIVE / "OFIS/SIPARIS_LINKLER.csv", "eski,icerik\n1,2\n")
    yaz(v2 / "AstroLoveArt_Cancer_Leo_Midnight_Blue_11x14.jpg", b"j")
    os.environ["SAHTE_BOZ"] = "OFIS/SIPARIS_LINKLER.csv"
    try:
        rc, o = b_kos(b_env(), kos)
    finally:
        os.environ.pop("SAHTE_BOZ")
    t("B8 fail-closed CSV: dosya var ama okunamiyor -> ustune YAZILMAZ, kosu FAIL", rc == 1 and csv_oku("OFIS/SIPARIS_LINKLER.csv") == "eski,icerik\n1,2\n"
      and "link / olcum / durum yazimi FAIL" in o, o[-200:])
    asil_u = ortak.uzak_var
    BK.csv_satir_ekle.__globals__["uzak_var"] = lambda u: False   # mutasyon: varlik kontrolu yok -> eski icerik ezilir
    try:
        yaz(DRIVE / "OFIS/SIPARIS_LINKLER.csv", "eski,icerik\n1,2\n")
        os.environ["SAHTE_BOZ"] = "OFIS/SIPARIS_LINKLER.csv.okuma"
        b_kos(b_env(), kos)
    finally:
        BK.csv_satir_ekle.__globals__["uzak_var"] = asil_u
        os.environ.pop("SAHTE_BOZ", None)
    t("B8 mutasyon: varlik kontrolu kaldirilinca eski satirlar kaybolur (B8 FAIL verir)", "eski,icerik" not in csv_oku("OFIS/SIPARIS_LINKLER.csv"))
    drive_sifirla()
    kr = TD / "karar_b.json"
    kr.write_text(json.dumps(dict(belirsiz=True, sebep=["mesaj > 35"])))
    e = b_env(KARAR=str(kr), YOL="", RENK="", OLCU="", TESLIM="", CIFT="")
    with yakala():
        rc = BK.belirsiz(e)
    li = csv_oku("OFIS/SIPARIS_LINKLER.csv")
    du = json.loads((DRIVE / f"ASTROLOVE/SIPARIS/OTOMATIK_DURUM/{ortak.iz('9000777201')}.json").read_text())
    t("B9 belirsiz kaydi: 'BELIRSIZ: Serdar degisken yazsin' + sebep, durum belirsiz, cikis 1", rc == 1 and "BELIRSIZ: Serdar degisken yazsin" in li
      and "mesaj > 35" in li and du["durum"] == "belirsiz", li)


# ================================================================= Y: is akisi adimlari
WF = KOK / ".github" / "workflows"


def adim(wf, is_, ad_parca):
    y = yaml.safe_load((WF / wf).read_text(encoding="utf-8"))
    for s in y["jobs"][is_]["steps"]:
        if ad_parca in str(s.get("name", "")):
            return s
    raise KeyError(ad_parca)


def bash(betik, env, cwd=None):
    f = TD / "adim.sh"
    f.write_text(betik, encoding="utf-8")
    e = dict(os.environ, **env)
    r = subprocess.run(["/bin/bash", "--noprofile", "--norc", "-e", str(f)], cwd=cwd or str(KOK), env=e, capture_output=True, text=True, timeout=120)
    return r.returncode, r.stdout + r.stderr


def olay(**inputs):
    p = TD / "olay.json"
    p.write_text(json.dumps({"inputs": inputs}, ensure_ascii=False), encoding="utf-8")
    return str(p)


def y_testleri():
    ilk = adim("siparis-otomatik.yml", "uret", "Girdi kapisi")["run"]
    genv = TD / "genv"
    temel = dict(kaynak="degisken", receipt="", burc1="CANCER", isim1=I1, burc2="LEO", isim2=I2, mesaj=MSJ, renk="DEEP_BLACK", olcu="11x14", teslim="baski")
    gl = TD / "glob"; gl.mkdir(exist_ok=True); (gl / "dosya_glob_izi.txt").write_text("x")
    def ilk_kos(metin=ilk, **k):
        genv.write_text("")
        return bash(metin, dict(GITHUB_EVENT_PATH=olay(**{**temel, **k}), GITHUB_ENV=str(genv), GITHUB_OUTPUT=str(TD / "gout")), cwd=str(gl))
    rc, o = ilk_kos()
    t("Y1 ilk adim degisken PASS: isim / mesaj maskeli, acik basilmaz; SIPARIS_IZI notu", rc == 0 and not sizinti(o) and "title=SIPARIS_IZI" in o
      and f"::add-mask::{I1}" in o and f"::add-mask::{MSJ}" in o, o[-300:])
    rc, o = ilk_kos(receipt="3456789012\nGIZLI SATIR")
    t("Y1 cok satirli siparis no -> ret maskeden ONCE, ikinci satir loga dusmez", rc == 1 and "GIZLI SATIR" not in o, o[-200:])
    rc_m, o_m = ilk_kos(metin="\n".join(x for x in ilk.splitlines() if "test(\"^[0-9]*$\")" not in x), receipt="3456789012\nGIZLI SATIR")
    t("Y1 mutasyon: siparis no kapisi kaldirilinca ikinci satir loga duser", "GIZLI SATIR" in o_m, o_m[-200:])
    rc, o = ilk_kos(isim1=I1 + "\nIkinciSatirGizli")
    t("Y1 cok satirli isim -> ret, ikinci satir loga dusmez", rc == 1 and "IkinciSatirGizli" not in o, o[-200:])
    rc, o = ilk_kos(mesaj="bir\r\nIkiGizliSatir")
    t("Y1 cok satirli mesaj (API ile) -> ret maskeden ONCE, ikinci satir loga dusmez", rc == 1 and "IkiGizliSatir" not in o and "mesaj tek satir" in o, o[-200:])
    rc, o = ilk_kos(mesaj="Sevgiyle ş é 💛")
    t("Y1 Unicode / emoji mesaj: maskelenir, acik basilmaz", rc == 0 and "::add-mask::Sevgiyle ş é 💛" in o and not sizinti(o, ("Sevgiyle",)), o[-200:])
    rc, o = ilk_kos(isim1="*")
    t("Y1 set -f: '*' isim glob genisletmez (dosya adi maskelenmez / basilmaz)", rc == 0 and "dosya_glob_izi" not in o, o[-200:])
    rc_m, o_m = ilk_kos(metin=ilk.replace("set -f", ":", 1), isim1="* x")
    t("Y1 mutasyon: set -f kaldirilinca dosya adi loga duser (Y1 set -f testi FAIL verir)", "dosya_glob_izi" in o_m, o_m[-200:])
    rc_m, o_m = ilk_kos(metin=ilk.replace("case \"$v\" in *$'\\n'*|*$'\\r'*) echo \"::error::$k tek satir olmali (deger basilmadi)\"; exit 1;; esac; ", "", 1),
                        isim1=I1 + "\nIkinciSatirGizli")
    t("Y1 mutasyon: tek satir kapisi kaldirilinca ikinci satir loga duser", "IkinciSatirGizli" in o_m, o_m[-200:])
    bos = dict(burc1="-", burc2="-", isim1="", isim2="", mesaj="", renk="-", olcu="-")
    for ad, k, msg in (("etsy + isim", dict(kaynak="etsy", receipt="9000777301", burc1="-", burc2="-", renk="-", olcu="-"), "etsy kaynaginda isim1"),
                       ("etsy + burc secili", dict(kaynak="etsy", receipt="9000777301", **{**bos, "burc1": "LEO"}), "etsy kaynaginda burc1"),
                       ("etsy siparis no yok", dict(kaynak="etsy", **bos), "siparis no"), ("degisken renk secilmedi", dict(renk="-"), "renk secilmedi"),
                       ("degisken mesaj bos", dict(mesaj=""), "mesaj bos")):
        rc, o = ilk_kos(**k)
        t(f"Y1 bilinen FAIL: {ad}", rc == 1 and msg in o, o[-200:])
    rc, o = bash(ilk, dict(GITHUB_EVENT_PATH=olay(kaynak="etsy", receipt="9000777301"), GITHUB_ENV=str(genv), GITHUB_OUTPUT=str(TD / "gout")), cwd=str(gl))
    t("Y1 etsy bilinen PASS: taramanin gonderdigi bicim (yalniz kaynak + siparis no, diger alanlar yok)", rc == 0 and "9000777301" not in o.replace("::add-mask::9000777301", ""), o[-200:])
    rc, o = bash(ilk, dict(GITHUB_EVENT_PATH=olay(kaynak="etsy", receipt="9000777301", **bos, teslim="baski"), GITHUB_ENV=str(genv), GITHUB_OUTPUT=str(TD / "gout")), cwd=str(gl))
    t("Y1 etsy bilinen PASS: form varsayilanlari ('-', bos, teslim baski) ile", rc == 0, o[-200:])
    # ---- girdi.sh + tetikle.sh uctan uca (sahte rclone / gh)
    for renk, teslim, akis, isimli in (("MIDNIGHT_BLUE", "", "siparis-yardimci.yml", False), ("DEEP_BLACK", "dijital", "siparis-giris.yml", True),
                                       ("WARM_PARCHMENT", "baski", "siparis-giris.yml", True)):
        drive_sifirla()
        g = TD / "gg"; shutil.rmtree(g, ignore_errors=True)
        genv.write_text("")
        e = dict(GITHUB_ENV=str(genv), GITHUB_RUN_ID=str(BENIM), GITHUB_REPOSITORY="sahte/depo", PY=sys.executable, G_DIZIN=str(g),
                 ANAHTAR="f" + "%015x" % (hash(renk + teslim) & (16 ** 15 - 1)))
        ev = olay(**{**temel, "renk": renk, "teslim": teslim})
        rc1, o1 = bash(f'bash "{SO}/girdi.sh" degisken "" "{ev}"', e)
        r_ = (g / "R").read_text() if (g / "R").exists() else ""
        rc2, o2 = bash(f'bash "{SO}/tetikle.sh" "{r_}"', e) if rc1 == 0 else (9, "")
        log = LOG.read_text()
        ghs = [x for x in log.splitlines() if x.startswith("gh ")]
        okuma = list((DRIVE / "ASTROLOVE/SIPARIS" / r_).glob("OKUMA_*/KISISEL.json")) if r_ else []
        env_txt = genv.read_text()
        istekler = list((DRIVE / "ASTROLOVE/SIPARIS/OTOMATIK_ISTEK").glob("*.json")) if (DRIVE / "ASTROLOVE/SIPARIS/OTOMATIK_ISTEK").exists() else []
        ok = (rc1 == 0 and rc2 == 0 and re.fullmatch(r"9000\d{6}", r_) and len(ghs) == 1 and akis in ghs[0] and "--ref main" in ghs[0]
              and not any(v in ghs[0] for v in (I1, I2, MSJ, b64(MSJ))) and not sizinti(o1 + o2) and not any(v in env_txt for v in GIZLI) and "T0=" in env_txt
              and (bool(okuma) == (akis == "siparis-yardimci.yml"))
              and (not isimli or (re.search(r"istek=[0-9a-f]{16}( |$)", ghs[0]) and len(istekler) == 1 and I1 in istekler[0].read_text()
                                  and json.loads(istekler[0].read_text())["receipt"] == r_)))
        t(f"Y2 uctan uca degisken {renk} {teslim or 'bos'}: tekil TEST no, {akis} tetiklenir; isim / mesaj HICBIR dispatch girdisinde yok (giris: opak istek + gizli Drive dosyasi); log / GITHUB_ENV temiz", ok,
          f"{rc1} {rc2} {r_} {ghs} {o1[-300:]} {o2[-200:]}")
        if akis == "siparis-yardimci.yml":
            t("Y2 siparis_v2 tetiklemesi: mod=siparis_v2, tani CIFT:OLCU, format Printed, Your Names; KISISEL gizli OKUMA klasorunde",
              "mod=siparis_v2" in ghs[0] and "tani=CANCER_LEO:11x14" in ghs[0] and "format=Printed, Your Names" in ghs[0] and okuma, ghs[0] if ghs else "")
    drive_sifirla()
    g = TD / "gg"; shutil.rmtree(g, ignore_errors=True); genv.write_text("")
    e = dict(GITHUB_ENV=str(genv), GITHUB_RUN_ID=str(BENIM), GITHUB_REPOSITORY="sahte/depo", PY=sys.executable, G_DIZIN=str(g), CSV_DOGRULA_SN="0",
             ANAHTAR="f" + "c" * 15)
    rc1, o1 = bash(f'bash "{SO}/girdi.sh" degisken "" "{olay(**{**temel, "mesaj": "x" * 40})}"', e)
    li = csv_oku("OFIS/SIPARIS_LINKLER.csv")
    t("Y3 belirsiz (mesaj 40 > 35): URETILMEZ (gh cagrisi yok), kosu kirmizi, 'Serdar degisken yazsin' kaydi", rc1 == 1 and "gh " not in LOG.read_text()
      and "BELIRSIZ: Serdar degisken yazsin" in li and "title=BELIRSIZ" in o1, o1[-300:])
    drive_sifirla()
    yaz(DRIVE / "ASTROLOVE/SIPARIS/9000777401/OKUMA_100/KISISEL.json", json.dumps(kisisel_etsy(rid=9000777000)))
    yaz(DRIVE / "ASTROLOVE/SIPARIS/9000777401/OKUMA_99/KISISEL.json", json.dumps(kisisel_etsy(rid=9000777401)))
    g = TD / "gg"; shutil.rmtree(g, ignore_errors=True); genv.write_text("")
    rc1, o1 = bash(f'bash "{SO}/girdi.sh" etsy "9000777401" "{olay(kaynak="etsy", receipt="9000777401")}"', dict(e, G_DIZIN=str(g)))
    t("Y3 etsy: en yeni OKUMA klasoru okunur; receipt_id farkli -> belirsiz, uretim yok", rc1 == 1 and "gh " not in LOG.read_text(), o1[-200:])
    # ---- tara_tetikle sirasi
    drive_sifirla()
    o = TD / "to"; shutil.rmtree(o, ignore_errors=True); (o / "durum_yaz").mkdir(parents=True)
    satirlar = []
    for r_ in ("9000777501", "9000777502"):
        i_ = ortak.iz(r_); (o / i_).mkdir(); (o / i_ / "KISISEL.json").write_text("{}"); (o / "durum_yaz" / f"{i_}.json").write_text('{"durum": "tetiklendi"}')
        satirlar.append(f"{r_}\t{i_}\t1\n")
    (o / "tetikle.tsv").write_text("".join(satirlar))
    dzt = TD / "dzt"; shutil.rmtree(dzt, ignore_errors=True); dzt.mkdir()
    rc, out = bash(f'bash "{SO}/tara_tetikle.sh" "{o}" "{dzt}"', dict(GITHUB_RUN_ID=str(BENIM), GITHUB_REPOSITORY="sahte/depo"))
    log = LOG.read_text().splitlines()
    sira = [("durum" if "OTOMATIK_DURUM" in x else "gh") for x in log if ("OTOMATIK_DURUM" in x and '"copyto"' in x) or x.startswith("gh ")]
    t("Y4 tara_tetikle: her siparis icin durum yazimi tetiklemeden ONCE; 2 tetikleme; receipt loga yalniz maske", rc == 0 and sira == ["durum", "gh", "durum", "gh"]
      and "9000777501" not in out.replace("::add-mask::9000777501", ""), f"{sira} {out[-200:]}")
    drive_sifirla()
    rc, out = bash(f'bash "{SO}/tara_tetikle.sh" "{o}" "{dzt}"', dict(GITHUB_RUN_ID=str(BENIM), GITHUB_REPOSITORY="sahte/depo", SAHTE_BOZ="OTOMATIK_DURUM/" + ortak.iz("9000777501") + ".json"))
    ghs = [x for x in LOG.read_text().splitlines() if x.startswith("gh ")]
    t("Y4 durum yazilamazsa o siparis tetiklenmez, kosu kirmizi", rc == 1 and len(ghs) == 1 and "9000777502" in ghs[0], str(ghs))
    # ---- #92: siparis-yardimci sahte_kisisel kapisi (iki adim)
    for is_, ad in (("siparis_v2_on_denetim", "Girdi on denetimi"), ("siparis_v2", "Girdi (KISISEL.json)")):
        r = adim("siparis-yardimci.yml", is_, ad)["run"]
        sat = [x for x in r.splitlines() if "SK_" in x and ("SK_=$(" in x or "set -f; if" in x)]
        betik = "\n".join(sat) + "\necho SONRASI\n"
        sk_tek = b64(json.dumps(dict(isim1="* q", isim2="Kristoffer", mesaj="Forever under one sky")))
        sk_cok = base64.encodebytes(json.dumps(dict(isim1="Zeynepnur", isim2="Kristoffer", mesaj=MSJ * 4)).encode()).decode()
        rc, o_ = bash(betik, dict(GITHUB_EVENT_PATH=olay(sahte_kisisel=sk_cok)), cwd=str(gl))
        t(f"Y5 #92 {is_}: cok satirli sahte_kisisel -> ret, hicbir satiri basilmaz", rc == 1 and not any(x in o_ for x in sk_cok.splitlines()) and "SONRASI" not in o_, o_[-200:])
        rc, o_ = bash(betik, dict(GITHUB_EVENT_PATH=olay(sahte_kisisel=sk_tek)), cwd=str(gl))
        t(f"Y5 #92 {is_}: tek satir gecer; '*' isim glob genisletmez", rc == 0 and "SONRASI" in o_ and "dosya_glob_izi" not in o_ and f"::add-mask::{sk_tek}" in o_, o_[-200:])
        rc, o_ = bash(betik.replace("set -f;", ":;", 1), dict(GITHUB_EVENT_PATH=olay(sahte_kisisel=sk_tek)), cwd=str(gl))
        t(f"Y5 #92 {is_} mutasyon: set -f kaldirilinca dosya adi loga duser", "dosya_glob_izi" in o_, o_[-200:])
        m = betik.replace('[ -z "$SK_" ] || [[ "$SK_" =~ ^[A-Za-z0-9+/]+={0,2}$ ]] || { echo "::error::sahte_kisisel tek satir base64 olmali (deger basilmadi)"; exit 1; }; ', "", 1)
        rc, o_ = bash(m, dict(GITHUB_EVENT_PATH=olay(sahte_kisisel=sk_cok)), cwd=str(gl))
        t(f"Y5 #92 {is_} mutasyon: base64 kapisi kaldirilinca ikinci satir loga duser", m != betik and any(x in o_ for x in sk_cok.splitlines()[1:]), o_[-200:])
    # ---- H1 genis tarama: kisisel / receipt girdisi ${{ }} ile HICBIR alanda (env, run, with, if, name, run-name) kullanilmaz
    HASSAS = ("sahte_kisisel", "isim1", "isim2", "isim", "mesaj", "mesaj_b64", "receipt")
    RX = re.compile(r"\$\{\{[^}]*\b(?:inputs|github\.event\.inputs)\.(" + "|".join(HASSAS) + r")\b[^}]*\}\}")
    def tara_metin(metin):
        return [m.group(1) for m in RX.finditer(metin)] + (["github.event.inputs (butun)"] if re.search(r"toJSON\(\s*(github\.event\.)?inputs\s*\)", metin) else [])
    dosyalar = sorted(WF.glob("siparis*.yml"))
    bul = {f.name: tara_metin(f.read_text(encoding="utf-8")) for f in dosyalar}
    bul = {k: v for k, v in bul.items() if v}
    t(f"Y6 H1 genis: {len(dosyalar)} siparis is akisinda kisisel / receipt girdisi ${{{{ }}}} ile hicbir alanda yok (if dahil)", len(dosyalar) >= 10 and not bul, str(bul))
    for ek in ("        if: ${{ inputs.isim1 != '' }}\n", "      - run: echo \"${{ github.event.inputs.sahte_kisisel }}\"\n", "        with: {x: \"${{ inputs.receipt }}\"}\n"):
        t(f"Y6 mutasyon: {ek.strip()[:40]} eklenince tarama yakalar", bool(tara_metin((WF / "siparis-otomatik.yml").read_text() + ek)))
    # ---- receipt log kapisi + kilit kumesi + zamanlama kapisi
    sys.path.insert(0, str(KOK / "scripts" / "guvenlik"))
    import receipt_log_kapi as RK
    b_ = RK.denetle(str(WF / "siparis-otomatik.yml")) + RK.denetle(str(WF / "siparis-otomatik-tara.yml")) + RK.denetle(str(WF / "siparis-yardimci.yml"))
    t("Y7 receipt log kapisi: yeni is akislari + siparis-yardimci 0 bulgu", not b_, str(b_)[:300])
    import kilit_bekle as KB
    kume = KB.kilit_kumesi(str(KOK))
    t("Y7 Etsy kilidi: tara kumede, uretim / bekleme is akisi (siparis-otomatik) kumede DEGIL (uzun kosu Etsy kosularini bekletmez)",
      ".github/workflows/siparis-otomatik-tara.yml" in kume and ".github/workflows/siparis-otomatik.yml" not in kume)
    ty = yaml.safe_load((WF / "siparis-otomatik-tara.yml").read_text())
    tx = (WF / "siparis-otomatik-tara.yml").read_text()
    t("Y7 zamanlanmis tur yalniz SIPARIS_OTOMATIK_ACIK == '1' iken; elle kosu varsayilan kuru", "vars.SIPARIS_OTOMATIK_ACIK == '1'" in ty["jobs"]["tara"]["if"]
      and ty[True]["workflow_dispatch"]["inputs"]["kuru"]["default"] is True)
    t("Y7 sira: kilit -> token -> durum -> tara (token ve durum kilitten SONRA)", tx.index("kilit_bekle.py") < tx.index("ETSY_TOKEN.json") < tx.index("OTOMATIK_DURUM\" _durum") < tx.index("tara.py --durum"))


def y_giris_testleri():
    """KARARLAR_77 madde 4: siparis-giris istek modu (isim / mesaj girdide YOK, gizli Drive'dan) + elle kullanim aynen; madde 2 tara_tetikle."""
    k = adim("siparis-giris.yml", "yonlendir", "Karar")["run"]
    genv, gout = TD / "ye", TD / "yo"
    temel = dict(receipt="9000777801", cift="CANCER_LEO", renk="DEEP_BLACK", olcu="11x14", yeni_yol="anahtar", teslim="dijital", kuru="false", tagline_kerning="kapali")
    def kar(**i):
        genv.write_text(""); gout.write_text("")
        return bash(k, dict(GITHUB_EVENT_PATH=olay(**{**temel, **i}), GITHUB_ENV=str(genv), GITHUB_OUTPUT=str(gout), GITHUB_STEP_SUMMARY=str(TD / "ys"), ACIK="1",
                            GPT_REF="d2b414ee", ESKI_RENK_REF="b8c8c4b", WP_REF="360cbef"))
    r1, o1 = kar(istek="0123456789abcdef", isim1="", isim2="", mesaj_b64="")
    r2, o2 = kar(isim1=I1, isim2=I2, mesaj_b64=b64(MSJ), istek="")
    r3, o3 = kar(istek="0123456789abcdef", isim1=I1, isim2="", mesaj_b64="")
    r4, o4 = kar(istek="", isim1="", isim2=I2, mesaj_b64=b64(MSJ))
    r5, o5 = kar(istek="XYZ", isim1="", isim2="", mesaj_b64="")
    t("Y9 siparis-giris yonlendir: istek modu (isim bos) ve elle mod (uc deger) gecer; karisik / eksik / gecersiz istek -> ret",
      (r1, r2, r3, r4, r5) == (0, 0, 1, 1, 1), f"{(r1, r2, r3, r4, r5)} {o1[-150:]} {o3[-150:]}")
    # istek okuma adimi (eski + yeni isteki ayni metin): sahte Drive'dan oku, maskele, siparis eslesmesi
    for is_ in ("eski", "yeni"):
        r = adim("siparis-giris.yml", is_, "Otomasyon istegi")["run"]
        drive_sifirla()
        ist = TD / "ist_tmp"
        def oi(icerik, receipt="9000777801"):
            yaz(DRIVE / "ASTROLOVE/SIPARIS/OTOMATIK_ISTEK/0123456789abcdef.json", json.dumps(icerik))
            for f in ("/tmp/oi.json", "/tmp/istek.json", "/tmp/istek2.json"):
                Path(f).unlink(missing_ok=True)
            Path("/tmp/istek.json").write_text(json.dumps(dict(receipt=receipt, cift="CANCER_LEO", isim1="", isim2="", mesaj_b64="", renk="DEEP_BLACK", olcu="11x14")))
            return bash(r, dict(GITHUB_EVENT_PATH=olay(**{**temel, "receipt": receipt, "istek": "0123456789abcdef"})))
        rc, o = oi(dict(receipt="9000777801", isim1=I1, isim2=I2, mesaj_b64=b64(MSJ)))
        birlesik = json.loads(Path("/tmp/istek.json").read_text()) if is_ == "yeni" else json.loads(Path("/tmp/oi.json").read_text())
        t(f"Y9 siparis-giris {is_} istek adimi: Drive'dan okur, isim / mesaj maskeli, acik basilmaz; deger isin dosyasina gecer", rc == 0 and not sizinti(o)
          and f"::add-mask::{I1}" in o and f"::add-mask::{MSJ}" in o and birlesik.get("isim1") == I1, o[-200:])
        rc, o = oi(dict(receipt="9000777899", isim1=I1, isim2=I2, mesaj_b64=b64(MSJ)))
        t(f"Y9 siparis-giris {is_}: istek baska siparise ait -> ret", rc == 1 and "bu siparise ait degil" in o and not sizinti(o), o[-200:])
        rc, o = oi(dict(receipt="9000777801", isim1=I1 + "\nGizliIkinci", isim2=I2, mesaj_b64=b64(MSJ)))
        t(f"Y9 siparis-giris {is_}: istekte cok satirli isim -> ret, ikinci satir loga dusmez", rc == 1 and "GizliIkinci" not in o, o[-200:])
    for f in ("/tmp/oi.json", "/tmp/istek.json"):
        Path(f).unlink(missing_ok=True)
    # eski tetikleme: istek modunda gh argumanlari oi.json'dan; elle modda olaydan (davranis ayni)
    r = adim("siparis-giris.yml", "eski", "Eski yolu tetikle")["run"]
    for mod, ev, oi_ in (("istek", dict(temel, renk="WARM_PARCHMENT", istek="0123456789abcdef", isim1="", isim2="", mesaj_b64=""), dict(isim1=I1, isim2=I2, mesaj_b64=b64(MSJ))),
                         ("elle", dict(temel, renk="WARM_PARCHMENT", istek="", isim1=I1, isim2=I2, mesaj_b64=b64(MSJ)), None)):
        Path("/tmp/oi.json").unlink(missing_ok=True)
        if oi_:
            Path("/tmp/oi.json").write_text(json.dumps(oi_))
        LOG.write_text("")
        rc, o = bash(r, dict(GITHUB_EVENT_PATH=olay(**ev), GITHUB_REPOSITORY="sahte/depo", ESKI_RENK_REF="b8c8c4b", WP_REF="360cbef"))
        g_ = [x for x in LOG.read_text().splitlines() if x.startswith("gh ")]
        if mod == "istek":
            t("Y9 siparis-giris eski (istek modu): siparis-dijital'e isim / mesaj GITMEZ, opak istek aynen aktarilir (KARARLAR_79 madde 4)",
              rc == 0 and len(g_) == 1 and "istek=0123456789abcdef" in g_[0] and not any(v in g_[0] for v in (I1, I2, MSJ, b64(MSJ), "isim1=", "mesaj_b64=")), o[-200:] + str(g_))
        else:
            t("Y9 siparis-giris eski (elle mod): siparis-dijital ayni isim / mesajla tetiklenir (eski davranis aynen)", rc == 0 and len(g_) == 1
              and f"isim1={I1}" in g_[0] and "istek=" not in g_[0], o[-200:] + str(g_))
    Path("/tmp/oi.json").unlink(missing_ok=True)
    tx = (SO / "tetikle.sh").read_text()
    gl = tx[tx.index("gh workflow run siparis-giris.yml"):tx.index(";;", tx.index("gh workflow run siparis-giris.yml"))]
    t("Y10 statik: tetikle.sh siparis-giris cagrisinda isim1 / isim2 / mesaj_b64 argumani YOK, istek var", "istek=" in gl and not re.search(r"isim1=|isim2=|mesaj_b64=", gl), gl)
    # tara_tetikle: okumadan beri degisen durum ezilmez
    drive_sifirla()
    o = TD / "to2"; shutil.rmtree(o, ignore_errors=True); (o / "durum_yaz").mkdir(parents=True)
    dzt = TD / "dzt2"; shutil.rmtree(dzt, ignore_errors=True); dzt.mkdir()
    r_ = "9000777901"; i_ = ortak.iz(r_)
    (o / i_).mkdir(); (o / i_ / "KISISEL.json").write_text("{}"); (o / "durum_yaz" / f"{i_}.json").write_text('{"durum": "tetiklendi", "deneme": 2}')
    (dzt / f"{i_}.json").write_text('{"durum": "uretimde", "kosu": "1", "deneme": 1}')
    yaz(DRIVE / f"ASTROLOVE/SIPARIS/OTOMATIK_DURUM/{i_}.json", '{"durum": "uretimde", "kosu": "2", "deneme": 1}')
    (o / "tetikle.tsv").write_text(f"{r_}\t{i_}\t2\n")
    rc, out = bash(f'bash "{SO}/tara_tetikle.sh" "{o}" "{dzt}"', dict(GITHUB_RUN_ID=str(BENIM), GITHUB_REPOSITORY="sahte/depo"))
    d_ = json.loads((DRIVE / f"ASTROLOVE/SIPARIS/OTOMATIK_DURUM/{i_}.json").read_text())
    t("Y8 tara_tetikle: okumadan beri degisen durum (baska kosu sahiplendi) EZILMEZ, tetikleme YOK", rc == 0 and d_["kosu"] == "2"
      and not [x for x in LOG.read_text().splitlines() if x.startswith("gh ")], out[-200:])


class SahteZaman:
    """bekle.py icin enjekte saat: time() sahte, sleep() saati ilerletir (gercek bekleme yok); diger time islevleri gercek."""
    def __init__(self, t0, kanca=None):
        self.t, self.kanca = t0, kanca
    def time(self):
        return self.t
    def sleep(self, x):
        self.t += x
        if self.kanca:
            self.kanca(self.t)
    def __getattr__(self, ad):
        return getattr(time, ad)


def b4_testleri():
    """KARARLAR_79 madde 1: eski yol teslim dosyasi eksik / gec -> KONTROL ET (asla FAIL, asla PASS); GERCEK zaman asimi degerleri
    (AZAMI_DK 190, ARALIK_SN 45, erken-FAIL 180 sn) sahte saatle."""
    import importlib.util
    import bekle as BK
    e_ = DRIVE / "ASTROLOVE/TEMP/SIPARIS_ISIM/DIJITAL/9000777201"
    ad = "AstroLoveArt_Leo_Virgo_Warm_Parchment_24x30.jpg"

    def senaryo(modul, ozet_gecti=True, jpg_dk=None, bitis_dk=20):
        drive_sifirla()
        yaz(e_ / "OZET.json", json.dumps(dict(gecti=ozet_gecti, tek_jpg=dict(dosya=ad, g=dict(mb=0.02)))))
        t0 = time.time() - 10
        def kanca(t):
            if jpg_dk is not None and t - t0 >= jpg_dk * 60 and not (e_ / ad).exists():
                yaz(e_ / ad, b"x" * 20000)
        sz = SahteZaman(t0, kanca)
        env = {k: v for k, v in b_env(YOL="giris", ALT="eski", RENK="WARM_PARCHMENT", OLCU="24x30", TESLIM="dijital", T0=str(t0)).items()
               if k not in ("AZAMI_DK", "ARALIK_SN")}                 # gercek varsayilanlar
        asil_t, asil_gh, asil_hb = modul.time, modul.gh, modul.hepsi_bitti
        modul.time = sz
        modul.gh = lambda yol: {}
        modul.hepsi_bitti = lambda d, t0_: (True, sz.t - t0 >= bitis_dk * 60, True, True)
        os.environ.update(GITHUB_REPOSITORY="sahte/depo", GITHUB_RUN_ID=str(BENIM))
        try:
            with yakala():
                rc = modul.bekle(env)
        finally:
            modul.time, modul.gh, modul.hepsi_bitti = asil_t, asil_gh, asil_hb
        du = json.loads((DRIVE / f"ASTROLOVE/SIPARIS/OTOMATIK_DURUM/{ortak.iz('9000777201')}.json").read_text())
        return rc, du, csv_oku("OFIS/SIPARIS_LINKLER.csv"), (sz.t - t0) / 60
    rc, du, li, dk = senaryo(BK, jpg_dk=None)
    t("B18 gercek degerler: OZET PASS, JPG hic gelmez, uretim kosulari 20. dk bitti -> KONTROL ET (FAIL degil, PASS degil), kirmizi",
      rc == 3 and du["durum"] == "kontrol_et" and "BEKLIYOR / KONTROL ET" in li and "drive.google.com" not in li and dk < 30, f"{rc} {du['durum']} {dk:.1f} dk")
    rc, du, li, dk = senaryo(BK, jpg_dk=15)
    t("B18 gercek degerler: JPG 15. dk'da gec duser -> PASS", rc == 0 and du["durum"] == "tamam" and "drive.google.com" in li, f"{rc} {du['durum']} {dk:.1f} dk")
    rc, du, li, dk = senaryo(BK, ozet_gecti=False)
    t("B18 OZET gecti false (kapi FAIL) -> FAIL (dogru FAIL korunur)", rc == 1 and du["durum"] == "fail", f"{rc} {du['durum']}")
    rc, du, li, dk = senaryo(BK, jpg_dk=None, bitis_dk=10 ** 6)
    t("B18 gercek degerler: kosular hic bitmez -> 190 dk sonra KONTROL ET", rc == 3 and du["durum"] == "kontrol_et" and 189 < dk < 192, f"{rc} {du['durum']} {dk:.1f} dk")
    kaynak = (SO / "bekle.py").read_text()
    m = kaynak.replace("                    if eski_bekliyor:                              # OZET PASS goruldu", "                    if False:                              # OZET PASS goruldu", 1)
    M = importlib.util.module_from_spec(importlib.util.spec_from_loader("bekle_m", loader=None))
    M.__dict__["__file__"] = str(SO / "bekle.py")
    exec(compile(m, "bekle_m", "exec"), M.__dict__)
    rc_m, du_m, _, _ = senaryo(M, jpg_dk=None)
    t("B18 mutasyon: eski davranisa donulunce (erken dal FAIL yazar) test kirmizi", m != kaynak and rc_m == 1 and du_m["durum"] == "fail", str(du_m))


def anahtar_form_testleri():
    """KARARLAR_79 madde 2 (anahtar bos -> kirmizi) ve madde 3 (ayni form PASS kalici; yeniden_uret ile bilerek)."""
    y = yaml.safe_load((WF / "siparis-otomatik.yml").read_text())
    j = y["jobs"]["anahtar_kapisi"]
    r = j["steps"][0]["run"]
    sonuc_ = [bash(r, dict(A=a))[0] for a in ("", "abc", "0123456789abcdef", "f" + "1" * 15)]
    t("M2 anahtar kapisi: bos / bozuk anahtar -> KIRMIZI; dolu -> gecer; is iz basariliysa HER ZAMAN kosar", sonuc_ == [1, 1, 0, 0]
      and j["needs"] == "iz" and "always()" in j["if"] and "needs.iz.result == 'success'" in j["if"], str(sonuc_))
    m_ = r.replace('[[ "${A:-}" =~ ^[0-9a-f]{16}$ ]] || { echo', 'true || { echo', 1)
    t("M2 mutasyon: kapi denetimi kaldirilinca bos anahtar gecer (M2 FAIL verir)", m_ != r and bash(m_, dict(A=""))[0] == 0)
    t("M2 uret isi anahtar bossa atlanir (kirmiziyi anahtar_kapisi verir)", "needs.iz.outputs.anahtar != ''" in y["jobs"]["uret"]["if"])
    import sahiplen as SH
    import bekle as BK
    os.environ.update(GITHUB_REPOSITORY="sahte/depo")
    drive_sifirla(); (DRIVE / "ASTROLOVE/SIPARIS/OTOMATIK_DURUM").mkdir()
    A = "f" + "d" * 15
    asil = SH.kosu_durumu
    SH.kosu_durumu = lambda k: "completed"
    try:
        os.environ["GITHUB_RUN_ID"] = str(BENIM + 1)
        with yakala():
            r1 = SH.form(A)
        e = b_env(GITHUB_RUN_ID=str(BENIM + 1), FORM_ANAHTAR=A)          # ilk kosu PASS: bekle form durumunu 'tamam' yazar
        with yakala():
            BK.durum_yaz(e, "tamam", "PASS", "", TD / "rt3", ad=f"FORM_{A}")
        d_ = json.loads((DRIVE / f"ASTROLOVE/SIPARIS/OTOMATIK_DURUM/FORM_{A}.json").read_text())
        d_["zaman_epoch"] = time.time() - 48 * 3600                      # 2 gun sonra (uzun koşu / sure siniri yok)
        yaz(DRIVE / f"ASTROLOVE/SIPARIS/OTOMATIK_DURUM/FORM_{A}.json", json.dumps(d_))
        os.environ["GITHUB_RUN_ID"] = str(BENIM + 2)
        with yakala():
            r2 = SH.form(A)
        os.environ["YENIDEN"] = "1"
        with yakala():
            r3 = SH.form(A)
        os.environ.pop("YENIDEN")
    finally:
        SH.kosu_durumu = asil
        os.environ["GITHUB_RUN_ID"] = str(BENIM)
    t("M3 form: ilk PASS kalici; 2 gun sonra ayni form -> DUR; yeniden_uret secimiyle bilerek -> devralir", (r1, r2, r3) == (0, 1, 0), str((r1, r2, r3)))
    kaynak = (SO / "sahiplen.py").read_text()
    m = kaynak.replace('    if d.get("kosu") and str(d.get("kosu")) != kendi and os.environ.get("YENIDEN") != "1":', '    if False:', 1)
    import importlib.util
    M = importlib.util.module_from_spec(importlib.util.spec_from_loader("sahiplen_m3", loader=None))
    M.__dict__["__file__"] = str(SO / "sahiplen.py")
    exec(compile(m, "sahiplen_m3", "exec"), M.__dict__)
    M.kosu_durumu = lambda k: "completed"
    os.environ["GITHUB_RUN_ID"] = str(BENIM + 3)
    try:
        with yakala():
            r_m = M.form(A)
    finally:
        os.environ["GITHUB_RUN_ID"] = str(BENIM)
    t("M3 mutasyon: PASS kaydi yok sayilinca ayni form yeniden uretilir (M3 FAIL verir)", m != kaynak and r_m == 0)
    yy = yaml.safe_load((WF / "siparis-otomatik.yml").read_text())[True]["workflow_dispatch"]["inputs"]["yeniden_uret"]
    t("M3 formda acik yeniden_uret secimi (boolean, varsayilan hayir)", yy.get("type") == "boolean" and yy.get("default") is False)


def dijital_istek_testleri():
    """KARARLAR_79 madde 4: siparis-dijital istek modu (6 is ayni adim), elle kullanim aynen; surucu.girdi() birlesik dosyadan okur."""
    y = yaml.safe_load((WF / "siparis-dijital.yml").read_text())
    oi_metin = {j: next((x["run"] for x in v["steps"] if str(x.get("name", "")).startswith("Otomasyon istegi")), None) for j, v in y["jobs"].items()}
    plan_yok = oi_metin.pop("plan") is None
    t("D1 siparis-dijital: plan DISINDAKI 5 iste ayni istek adimi, rclone.conf'tan SONRA; plan isinde istek adimi YOK (KARARLAR_81 m1)",
      plan_yok and len(oi_metin) == 5 and all(oi_metin.values()) and len(set(oi_metin.values())) == 1 and all(
          [str(x.get("name", "")) for x in v["steps"]].index(next(n for n in [str(x.get("name", "")) for x in v["steps"]] if n.startswith("Otomasyon istegi")))
          > [str(x.get("name", "")) for x in v["steps"]].index("rclone.conf olustur") for jn, v in y["jobs"].items() if jn != "plan"), str({k: bool(v) for k, v in oi_metin.items()}))
    plan = next(x["run"] for x in y["jobs"]["plan"]["steps"] if str(x.get("name", "")).startswith("Girdi"))
    temel = dict(receipt="9000777801", cift="LEO_VIRGO", isler="wp:16x20", wp_ref="", tagline_kerning="kapali", sira="", onceki_kosu="", tek_olcu="24x30")
    r1 = bash(plan, dict(GITHUB_EVENT_PATH=olay(**temel, istek="0123456789abcdef", isim1="", isim2="", mesaj_b64=""), WP_REF="x"))[0]
    r2 = bash(plan, dict(GITHUB_EVENT_PATH=olay(**temel, istek="", isim1="ALI", isim2="VELI", mesaj_b64=b64(MSJ)), WP_REF="x"))[0]
    r3 = bash(plan, dict(GITHUB_EVENT_PATH=olay(**temel, istek="0123456789abcdef", isim1="ALI", isim2="", mesaj_b64=""), WP_REF="x"))[0]
    r4 = bash(plan, dict(GITHUB_EVENT_PATH=olay(**temel, istek="", isim1="", isim2="VELI", mesaj_b64=b64(MSJ)), WP_REF="x"))[0]
    t("D2 siparis-dijital plan: istek modu ve elle mod gecer; karisik / eksik -> ret", (r1, r2, r3, r4) == (0, 0, 1, 1), str((r1, r2, r3, r4)))
    renk = next(x["run"] for x in y["jobs"]["renk"]["steps"] if str(x.get("name", "")).startswith("Girdi"))
    r5 = bash(renk, dict(GITHUB_EVENT_PATH=olay(**temel, istek="", isim1="Şükrü", isim2="VELI", mesaj_b64=b64(MSJ))))[0]
    r6 = bash(renk, dict(GITHUB_EVENT_PATH=olay(**temel, istek="0123456789abcdef", isim1="", isim2="", mesaj_b64="")))[0]
    t("D2 elle modda isim kurali aynen (ASCII disi -> ret); istek modunda kural istek adiminda", r5 == 1 and r6 == 0, str((r5, r6)))
    oi = oi_metin["renk"]
    genv = TD / "denv"
    def kos(icerik, receipt="9000777801"):
        drive_sifirla()
        yaz(DRIVE / "ASTROLOVE/SIPARIS/OTOMATIK_ISTEK/0123456789abcdef.json", json.dumps(icerik))
        for f in ("/tmp/oi.json", "/tmp/sg_girdi.json"):
            Path(f).unlink(missing_ok=True)
        genv.write_text("")
        return bash(oi, dict(GITHUB_EVENT_PATH=olay(**{**temel, "receipt": receipt}, istek="0123456789abcdef", isim1="", isim2="", mesaj_b64=""), GITHUB_ENV=str(genv)))
    rc, o = kos(dict(receipt="9000777801", isim1="Zeynep", isim2="Kristoffer", mesaj_b64=b64(MSJ)))
    ok_girdi = False
    if rc == 0 and "SIPARIS_GIRDI_JSON=/tmp/sg_girdi.json" in genv.read_text():
        sys.path.insert(0, str(KOK / "scripts" / "siparis_dijital"))
        import surucu
        os.environ["SIPARIS_GIRDI_JSON"] = "/tmp/sg_girdi.json"
        try:
            g_ = surucu.girdi()
            ok_girdi = (g_["isim1"], g_["isim2"], g_["mesaj"], g_["cift"], g_["receipt"]) == ("KRISTOFFER", "ZEYNEP", MSJ, "LEO_VIRGO", "9000777801") or \
                (g_["isim1"], g_["isim2"], g_["mesaj"]) == ("ZEYNEP", "KRISTOFFER", MSJ)
        finally:
            os.environ.pop("SIPARIS_GIRDI_JSON")
    t("D3 istek adimi: Drive'dan okur, maskeler (acik deger yok), surucu.girdi() birlesik dosyadan dogru isim / mesaj / cift okur", rc == 0 and ok_girdi
      and "::add-mask::Kristoffer" in o and not sizinti(o, ("Kristoffer", "Zeynep", MSJ)), o[-200:])
    rc, o = kos(dict(receipt="9000777801", isim1="Şükrü", isim2="Kristoffer", mesaj_b64=b64(MSJ)))
    t("D3 istek adimi: eski yol isim kurali (ASCII) Drive degerine de uygulanir", rc == 1 and "isim1 bicimi" in o and "Şükrü" not in o.replace("::add-mask::Şükrü", "").replace("::add-mask::ŞÜKRÜ", ""), o[-200:])
    rc, o = kos(dict(receipt="9000777899", isim1="Zeynep", isim2="Kristoffer", mesaj_b64=b64(MSJ)))
    t("D3 istek adimi: baska siparisin istegi -> ret", rc == 1 and "bu siparise ait degil" in o, o[-200:])
    for f in ("/tmp/oi.json", "/tmp/sg_girdi.json"):
        Path(f).unlink(missing_ok=True)
    gx = (WF / "siparis-giris.yml").read_text()
    blok = gx[gx.index('if [ -n "$IST" ]; then KI=('):gx.index("          else\n", gx.index('if [ -n "$IST" ]; then KI=('))]
    t("D4 statik: siparis-giris -> siparis-dijital istek dalinda isim1 / isim2 / mesaj_b64 argumani YOK", "istek=" in blok and not re.search(r"isim1|isim2|mesaj_b64", blok), blok)


RENK_BURC_PARCA = ("ivory", "champagne", "parchment", "warm", "black", "deep", "white", "pure", "midnight", "blue",
                   "aries", "taurus", "gemini", "cancer", "leo", "virgo", "libra", "scorpio", "sagittarius", "capricorn", "aquarius", "pisces")


def bes_testleri():
    """KARARLAR_81 (5. tur) madde 1-5."""
    import importlib.util
    # ---- m1a: iz isi anahtari kayitli hicbir maskeyi icermez (belirlenimli yeniden turetme); mutasyon: turetme kaldirilinca maske icerir
    ilk = adim("siparis-otomatik.yml", "iz", "Girdi kapisi")["run"]
    gout, genv = TD / "m1out", TD / "m1env"
    def iz_kos(metin, **i):
        gout.write_text(""); genv.write_text("")
        rc, o = bash(metin, dict(GITHUB_EVENT_PATH=olay(**{**dict(kaynak="degisken", receipt="9000778801", burc1="CANCER", burc2="LEO", isim1=I1, isim2=I2,
                                                                     mesaj=MSJ, renk="DEEP_BLACK", olcu="11x14", teslim="baski"), **i}),
                                 GITHUB_OUTPUT=str(gout), GITHUB_ENV=str(genv)))
        a = re.search(r"anahtar=(\S*)", gout.read_text())
        maske = {x[len("::add-mask::"):] for x in o.splitlines() if x.startswith("::add-mask::")}
        return rc, (a.group(1) if a else ""), maske
    rc, a0, _ = iz_kos(ilk)
    taban = ortak.iz("9000778801")
    carpis = " ".join([a0[i:i + 3] for i in range(0, 12, 3)] + list(RENK_BURC_PARCA))   # anahtarin 3'lu parcalari + renk / burc parcalari
    rc, a1, maske = iz_kos(ilk, mesaj=carpis[:300], isim1="Ivory Champagne", isim2="Deep Midnight")
    t("M1 iz anahtari: mesaj anahtarin parcalarini + tum renk / burc adlarini icerirken anahtar dolu, 16 hex, HICBIR maskeyi icermez (output bosalmaz)",
      rc == 0 and a0 == taban and re.fullmatch(r"[0-9a-f]{16}", a1 or "") and a1 != a0 and not any(m and m in a1 for m in maske), f"{rc} {a0} {a1}")
    rc, a2, _ = iz_kos(ilk, mesaj=carpis[:300], isim1="Ivory Champagne", isim2="Deep Midnight")
    t("M1 iz anahtari belirlenimli: ayni girdi -> ayni anahtar (ayni sira grubu)", a2 == a1, f"{a1} {a2}")
    m_ = ilk.replace("for n in range(5000) if not any(x in a(n) for x in m)", "for n in range(1) if True", 1)
    rc, a3, maske3 = iz_kos(m_, mesaj=carpis[:300], isim1="Ivory Champagne", isim2="Deep Midnight")
    t("M1 mutasyon: yeniden turetme kaldirilinca anahtar maskeli parca icerir (runner output'u bosaltirdi; M1 FAIL verir)", m_ != ilk and any(m and m in a3 for m in maske3))
    t("M1 iz ve uret islerinin ilk adimi AYNI metin (ayni anahtar)", ilk == adim("siparis-otomatik.yml", "uret", "Girdi kapisi")["run"])
    # ---- m1b: siparis-dijital plan isi istek modunda kisisel maske kaydetmez; plan output'lari (her renk / burc) bosalmaz
    y = yaml.safe_load((WF / "siparis-dijital.yml").read_text())
    plan = next(x["run"] for x in y["jobs"]["plan"]["steps"] if str(x.get("name", "")).startswith("Girdi"))
    rc, o = bash(plan, dict(GITHUB_EVENT_PATH=olay(receipt="9000778801", cift="LEO_VIRGO", isler="wp:16x20", wp_ref="", tagline_kerning="kapali", sira="",
                                                    onceki_kosu="", tek_olcu="24x30", istek="0123456789abcdef", isim1="", isim2="", mesaj_b64=""), WP_REF="x"))
    maske = {x[len("::add-mask::"):] for x in o.splitlines() if x.startswith("::add-mask::")}
    cikti = "\n".join(["renk=" + json.dumps({"include": [{"renk": r} for r in ortak.RENKLER]}), "sayfa=" + json.dumps({"include": [{"renk": r, "oran": "2x3"} for r in ortak.RENKLER]}),
                        "wp=" + json.dumps({"include": [{"boy": "24x36"}]}), "cift=" + "_".join(["CAPRICORN", "SAGITTARIUS"]), "normalize=evet"])
    t("M1 siparis-dijital plan (istek modu): kisisel maske yok (yalniz siparis no), plan output'lari hicbir maskeyi icermez",
      rc == 0 and maske <= {"9000778801"} and not any(m in cikti for m in maske) and all(not v.get("outputs") for jn, v in y["jobs"].items() if jn != "plan"), str(maske))
    # ---- m2: FORM kaydi uctan uca (girdi.sh -> bekle.sonuc -> girdi.sh) + 3 mutasyon
    def form_senaryo(kok_so):
        drive_sifirla()
        bk_spec = importlib.util.spec_from_file_location("bekle_e2e_" + str(abs(hash(str(kok_so)))), kok_so / "bekle.py")
        BKx = importlib.util.module_from_spec(bk_spec); sys.path.insert(0, str(kok_so)); bk_spec.loader.exec_module(BKx); sys.path.pop(0)
        sonuclar, notlar = [], []
        for n, yeniden in ((1, False), (2, False), (3, True)):
            g = TD / f"fe{n}"; shutil.rmtree(g, ignore_errors=True); genv.write_text("")
            e = dict(GITHUB_ENV=str(genv), GITHUB_RUN_ID=str(BENIM + 100 + n), GITHUB_REPOSITORY="sahte/depo", PY=sys.executable, G_DIZIN=str(g),
                     ANAHTAR="f" + "e" * 15, SAHIP_BEKLE_SN="0")
            ev = olay(kaynak="degisken", receipt="", burc1="CANCER", isim1=I1, burc2="LEO", isim2=I2, mesaj=MSJ, renk="DEEP_BLACK", olcu="11x14",
                      teslim="baski", **({"yeniden_uret": True} if yeniden else {}))
            rc, o = bash(f'bash "{kok_so}/girdi.sh" degisken "" "{ev}"', e)
            sonuclar.append(rc); notlar.append(o)
            if n == 1 and rc == 0:                                  # ilk kosu PASS: bekle sonuc() gercek yolu GITHUB_ENV'den
                ge = dict(x.split("=", 1) for x in genv.read_text().splitlines() if "=" in x)
                be = b_env(GITHUB_RUN_ID=str(BENIM + 101), R=(g / "R").read_text(), IZ=(g / "IZ").read_text(), ETIKET=(g / "ETIKET").read_text(),
                           YOL=ge.get("YOL", ""), ALT=ge.get("ALT", ""), RENK=ge.get("RENK", ""), OLCU=ge.get("OLCU", ""), TESLIM=ge.get("TESLIM", ""),
                           CIFT=ge.get("CIFT", ""), URUN=ge.get("URUN", ""), **({"FORM_ANAHTAR": ge["FORM_ANAHTAR"]} if "FORM_ANAHTAR" in ge else {}))
                with yakala():
                    BKx.sonuc(be, True, [dict(Name="AstroLoveArt_Cancer_Leo_Deep_Black_11x14.jpg", Size=10, ID="x", ModTime="2026-12-05T00:00:00Z")],
                              None, time.time(), "")
                fd = DRIVE / f"ASTROLOVE/SIPARIS/OTOMATIK_DURUM/FORM_{'f' + 'e' * 15}.json"
                notlar.append(json.loads(fd.read_text()).get("durum") if fd.exists() else "yok")
        return sonuclar, notlar
    rs, nt = form_senaryo(SO)
    t("M2 FORM uctan uca: 1. kosu PASS -> FORM kaydi KALICI 'tamam' -> 2. kosu (ayni form) DUR ('son durum tamam') -> 3. kosu yeniden_uret ile gecer",
      rs == [0, 1, 0] and nt[1] == "tamam" and "son durum tamam" in nt[2], f"{rs} {nt[1]}")
    def kopya(dosya, eski, yeni):
        k = TD / ("mk_" + dosya.replace(".", "_")); shutil.rmtree(k, ignore_errors=True)
        (k / "scripts").mkdir(parents=True); shutil.copytree(SO, k / "scripts" / "siparis_otomatik")
        os.symlink(KOK / "scripts" / "siparis_onizle", k / "scripts" / "siparis_onizle"); os.symlink(KOK / "data", k / "data")
        f = k / "scripts" / "siparis_otomatik" / dosya; m0 = f.read_text(); f.write_text(m0.replace(eski, yeni, 1))
        return k / "scripts" / "siparis_otomatik", m0 != f.read_text()
    for ad, dosya, eski, yeni in (("bekle FORM dali kapali", "bekle.py", '    if e.get("FORM_ANAHTAR"):', '    if False:'),
                                  ("girdi.sh FORM_ANAHTAR satiri silindi", "girdi.sh", '    echo "FORM_ANAHTAR=$ANAHTAR" >> "$GITHUB_ENV"', '    :'),
                                  ("girdi.sh yeniden_uret hep acik", "girdi.sh", 'if [ "$YN" = "true" ]; then YN=1; else YN=0; fi', 'YN=1')):
        kso, degisti = kopya(dosya, eski, yeni)
        rs_m, nt_m = form_senaryo(kso)
        t(f"M2 mutasyon ({ad}): kalici PASS kaydi yazilmaz ya da 2. kosu yeniden uretir -> M2 testi kirmizi olur",
          degisti and not (rs_m == [0, 1, 0] and nt_m[1] == "tamam" and "son durum tamam" in nt_m[2]), f"{rs_m} {nt_m[1]}")
    # ---- m3: yaris benzetimi (inceleme DUSUK-3): gercek degerler, sahte saat
    import bekle as BK
    e_ = DRIVE / "ASTROLOVE/TEMP/SIPARIS_ISIM/DIJITAL/9000777201"
    ad_ = "AstroLoveArt_Leo_Virgo_Warm_Parchment_24x30.jpg"
    def yaris(modul, oz_dk, jpg_dk, bitis_dk=20, karar_aninda_oz=False):
        drive_sifirla()
        t0 = time.time() - 10
        def kanca(tt):
            if oz_dk is not None and tt - t0 >= oz_dk * 60 and not (e_ / "OZET.json").exists():
                yaz(e_ / "OZET.json", json.dumps(dict(gecti=True, tek_jpg=dict(dosya=ad_, g=dict(mb=0.02)))))
            if jpg_dk is not None and tt - t0 >= jpg_dk * 60 and not (e_ / ad_).exists():
                yaz(e_ / ad_, b"x" * 20000)
        sz = SahteZaman(t0, kanca)
        env = {k: v for k, v in b_env(YOL="giris", ALT="eski", RENK="WARM_PARCHMENT", OLCU="24x30", TESLIM="dijital", T0=str(t0)).items()
               if k not in ("AZAMI_DK", "ARALIK_SN")}
        a_t, a_g, a_h = modul.time, modul.gh, modul.hepsi_bitti
        modul.time, modul.gh = sz, (lambda yol: {})
        sayac = {"n": 0}
        def hb(d, t0_):                                         # karar_aninda_oz: OZET, karar turunun listelemesi ile karar ARASINDA duser
            bitti_ = sz.t - t0 >= bitis_dk * 60
            sayac["n"] += bitti_
            if karar_aninda_oz and sayac["n"] == 2 and not (e_ / "OZET.json").exists():
                yaz(e_ / "OZET.json", json.dumps(dict(gecti=True, tek_jpg=dict(dosya=ad_, g=dict(mb=0.02)))))
            return (True, bitti_, True, True)
        modul.hepsi_bitti = hb
        try:
            with yakala():
                rc = modul.bekle(env)
        finally:
            modul.time, modul.gh, modul.hepsi_bitti = a_t, a_g, a_h
        return rc, json.loads((DRIVE / f"ASTROLOVE/SIPARIS/OTOMATIK_DURUM/{ortak.iz('9000777201')}.json").read_text())["durum"]
    s1 = yaris(BK, 20.5, 20.5)
    s2 = yaris(BK, 21.0, None)
    s3 = yaris(BK, 20.9, 22.0)
    t("M3 yaris: OZET + JPG kosular bittikten 30 sn sonra -> FAIL DEGIL (PASS)", s1 == (0, "tamam"), str(s1))
    t("M3 yaris: OZET kosular bittikten 1 dk sonra, JPG hic -> KONTROL ET (FAIL degil)", s2 == (3, "kontrol_et"), str(s2))
    t("M3 yaris: OZET var, JPG karar aninda yok -> KONTROL ET (FAIL degil)", s3[1] in ("kontrol_et", "tamam") and s3[0] != 1, str(s3))
    kaynak = (SO / "bekle.py").read_text()
    m = kaynak.replace('                    if alt == "eski":                              # 5. tur', '                    if False:                              # 5. tur', 1)
    M = importlib.util.module_from_spec(importlib.util.spec_from_loader("bekle_m5", loader=None))
    M.__dict__["__file__"] = str(SO / "bekle.py")
    exec(compile(m, "bekle_m5", "exec"), M.__dict__)
    s4 = yaris(BK, None, None, karar_aninda_oz=True)
    t("M3 yaris: OZET listeleme ile karar arasinda duser, JPG yok -> KONTROL ET (FAIL degil)", s4 == (3, "kontrol_et"), str(s4))
    t("M3 mutasyon: karar anindaki taze okuma kaldirilinca ayni yarista FAIL yazilir (M3 FAIL verir)", m != kaynak
      and yaris(M, None, None, karar_aninda_oz=True) == (1, "fail"))
    # ---- m5: bos deger karsilastirmasi + temizlik
    oi = next(x["run"] for x in y["jobs"]["renk"]["steps"] if str(x.get("name", "")).startswith("Otomasyon istegi"))
    gx = yaml.safe_load((WF / "siparis-giris.yml").read_text())
    oi_g = [next(x["run"] for x in gx["jobs"][j]["steps"] if str(x.get("name", "")).startswith("Otomasyon istegi")) for j in ("eski", "yeni")]
    t("M5 istek adimlarinda siparis no karsilastirmasi [ -n ] korumali (siparis-dijital 5 is + siparis-giris 2 is)",
      all('[ -n "$_m" ] && [ "$(jq -r \'.receipt // empty\' /tmp/oi.json)" = "$_m" ]' in r_ for r_ in [oi] + oi_g))
    drive_sifirla()
    yaz(DRIVE / "ASTROLOVE/SIPARIS/OTOMATIK_ISTEK/0123456789abcdef.json", json.dumps(dict(receipt="", isim1="Zeynep", isim2="Kristoffer", mesaj_b64=b64(MSJ))))
    rc, o = bash(oi, dict(GITHUB_EVENT_PATH=olay(receipt="", cift="LEO_VIRGO", istek="0123456789abcdef", isim1="", isim2="", mesaj_b64="", isler="", onceki_kosu="",
                                                 tek_olcu="", sira=""), GITHUB_ENV=str(TD / "m5env")))
    t("M5 bilinen FAIL: siparis no bos + istek siparis no bos -> ret (bos esitlik gecmez)", rc == 1 and "bu siparise ait degil" in o, o[-150:])
    for f in ("/tmp/oi.json", "/tmp/sg_girdi.json"):
        Path(f).unlink(missing_ok=True)
    temiz = [x for jn, v in y["jobs"].items() for x in v["steps"] if "rm -rf" in str(x.get("run", "")) and "sg_girdi.json" in str(x.get("run", ""))
             and "always()" in str(x.get("if", ""))]
    t("M5 siparis-dijital 6 iste /tmp/sg_girdi.json ve /tmp/oi.json is sonunda (always) silinir", len(temiz) == 6, str(len(temiz)))


def son_testleri():
    """KARARLAR_87: surucu.girdi() alan yoksa (istek modu) dogru kaynak / acik FAIL; elle yol ayni. Madde 4 kalan mutasyonlari kapatan testler."""
    import importlib.util
    sys.path.insert(0, str(KOK / "scripts" / "siparis_dijital"))
    import surucu
    taban = dict(receipt="9000779901", cift="LEO_VIRGO", isler="wp:16x20", onceki_kosu="", tek_olcu="24x30", sira="")
    olay_yol, birlesik = TD / "k_olay.json", TD / "k_birlesik.json"

    def gir(olay_inputs, birlesik_inputs=None, isim_gerekli=True, modul=surucu):
        olay_yol.write_text(json.dumps({"inputs": olay_inputs}))
        e = {"GITHUB_EVENT_PATH": str(olay_yol)}
        if birlesik_inputs is not None:
            birlesik.write_text(json.dumps(birlesik_inputs)); e["SIPARIS_GIRDI_JSON"] = str(birlesik)
        eski = {k: os.environ.get(k) for k in ("GITHUB_EVENT_PATH", "SIPARIS_GIRDI_JSON")}
        os.environ.pop("SIPARIS_GIRDI_JSON", None); os.environ.update(e)
        try:
            return modul.girdi(isim_gerekli=isim_gerekli) if isim_gerekli is not None else modul.girdi()
        except SystemExit as x:
            return "FAIL:" + str(x)
        finally:
            for k, v in eski.items():
                os.environ.pop(k, None)
                if v is not None:
                    os.environ[k] = v
    isimli = dict(isim1="Zeynep", isim2="Kristoffer", mesaj_b64=b64(MSJ))
    k1 = gir({**taban, "istek": "0123456789abcdef"}, {**taban, **isimli})
    t("K1 alan olayda YOK + istek dosyasinda VAR -> PASS (isimler istek dosyasindan)", isinstance(k1, dict) and (k1["isim1"], k1["isim2"], k1["mesaj"]) in
      (("KRISTOFFER", "ZEYNEP", MSJ), ("ZEYNEP", "KRISTOFFER", MSJ)), str(k1)[:120])
    k2 = gir({**taban, "istek": "0123456789abcdef"})
    k2b = gir(dict(taban), isim_gerekli=False)
    t("K2 alan ne olayda ne istek dosyasinda -> acik FAIL (uretim asamasi; plan'da da istek yoksa FAIL), deger basilmaz",
      str(k2).startswith("FAIL:HATA: girdi alanlari yok") and str(k2b).startswith("FAIL:"), f"{k2} | {k2b}")
    k3 = gir({**taban, "istek": "0123456789abcdef"}, isim_gerekli=False)
    t("K3 plan asamasi (isim kullanmaz) + gecerli istek -> bos isimle yalniz cift / matris", isinstance(k3, dict) and k3["isim1"] == "" and k3["cift"] == "LEO_VIRGO", str(k3)[:120])
    # K4 beklenen degerler SABIT (git gecmisi okunmaz; CI checkout derinligi 1): main 263c2525 surucu.girdi() ile 5 Ara 2026'da olculdu
    BEKLENEN = [
        {"receipt": "9000779901", "cift": "LEO_VIRGO", "isim1": "ZEYNEP", "isim2": "KRISTOFFER", "mesaj": MSJ, "normalize": False,
         "cift_girdi": "LEO_VIRGO", "isler": "wp:16x20", "onceki_kosu": "", "tek_olcu": "24x30", "sira": ""},
        {"receipt": "9000779901", "cift": "LEO_VIRGO", "isim1": "MARY ANN", "isim2": "JO", "mesaj": "One sky", "normalize": False,
         "cift_girdi": "LEO_VIRGO", "isler": "wp:16x20", "onceki_kosu": "", "tek_olcu": "24x30", "sira": ""},
        {"receipt": "9000779901", "cift": "LEO_VIRGO", "isim1": "B", "isim2": "A", "mesaj": "x", "normalize": True,
         "cift_girdi": "VIRGO_LEO", "isler": "wp:16x20", "onceki_kosu": "", "tek_olcu": "24x30", "sira": ""}]
    girdiler = (dict(isim1="Zeynep", isim2="Kristoffer", mesaj_b64=b64(MSJ)), dict(isim1="Mary Ann", isim2="Jo", mesaj_b64=b64("One sky")),
                dict(isim1="A", isim2="B", mesaj_b64=b64("x"), cift="VIRGO_LEO"))
    gercek = [gir({**taban, **x}) for x in girdiler]
    t("K4 elle yol (uc alan olayda): girdi() ciktisi main 263c252 ile BIREBIR ayni (sabit beklenen, gecmis okunmaz)", gercek == BEKLENEN, str(gercek)[:200])
    m = (KOK / "scripts" / "siparis_dijital" / "surucu.py").read_text().replace(
        "        if isim_gerekli or not re.fullmatch(r'[0-9a-f]{16}', str(g.get('istek') or '')):", "        if False:", 1)
    M = importlib.util.module_from_spec(importlib.util.spec_from_loader("surucu_m", loader=None))
    M.__dict__["__file__"] = str(KOK / "scripts" / "siparis_dijital" / "surucu.py")
    exec(compile(m, "surucu_m", "exec"), M.__dict__)
    t("K2 mutasyon: acik FAIL kaldirilinca bos isimle devam eder (K2 FAIL verir)", isinstance(gir({**taban, "istek": "0123456789abcdef"}, modul=M), dict))
    # ---- madde 4 kalan mutasyonlar (inceleme 5. tur ORTA-2)
    import sahiplen as SH
    os.environ.update(GITHUB_REPOSITORY="sahte/depo")
    A = "f" + "9" * 15
    def form_kos(onceki, yeniden=False):
        drive_sifirla(); (DRIVE / "ASTROLOVE/SIPARIS/OTOMATIK_DURUM").mkdir()
        yaz(DRIVE / f"ASTROLOVE/SIPARIS/OTOMATIK_DURUM/FORM_{A}.json", json.dumps(dict(durum=onceki, kosu=str(BENIM - 3))))
        a_ = SH.kosu_durumu; SH.kosu_durumu = lambda k: "completed"
        os.environ["GITHUB_RUN_ID"] = str(BENIM + 9)
        if yeniden:
            os.environ["YENIDEN"] = "1"
        try:
            with yakala():
                return SH.form(A)
        finally:
            SH.kosu_durumu = a_; os.environ.pop("YENIDEN", None); os.environ["GITHUB_RUN_ID"] = str(BENIM)
    fr = {d: form_kos(d) for d in ("fail", "kontrol_et", "zaman_asimi", "belirsiz", "uretimde")}
    t("S10 form: onceki kayit fail / kontrol_et / zaman_asimi / belirsiz / bitmis uretimde -> ikinci kosu DUR; yeniden_uret ile gecer",
      set(fr.values()) == {1} and form_kos("fail", yeniden=True) == 0, str(fr))
    iz_ = ortak.iz("9000779902")
    def main_kos(kaynak, onceki, yeniden=False):
        drive_sifirla(); (DRIVE / "ASTROLOVE/SIPARIS/OTOMATIK_DURUM").mkdir()
        yaz(DRIVE / f"ASTROLOVE/SIPARIS/OTOMATIK_DURUM/{iz_}.json", json.dumps(dict(durum=onceki, kosu=str(BENIM - 3), deneme=1)))
        a_ = SH.kosu_durumu; SH.kosu_durumu = lambda k: "completed"
        if yeniden:
            os.environ["YENIDEN"] = "1"
        try:
            with yakala():
                return SH.main(kaynak, iz_)
        finally:
            SH.kosu_durumu = a_; os.environ.pop("YENIDEN", None)
    t("S10 degisken + siparis no + onceki tetiklendi / kontrol_et / fail -> DUR (yeniden_uret yoksa)",
      [main_kos("degisken", d) for d in ("tetiklendi", "kontrol_et", "fail")] == [1, 1, 1])
    t("S10 etsy kosusu yeniden_uret'i YOK sayar: onceki tamam / fail / kontrol_et + YENIDEN=1 -> DUR",
      [main_kos("etsy", d, yeniden=True) for d in ("tamam", "fail", "kontrol_et")] == [1, 1, 1])
    # girdi.sh: etsy kosusunda olaydaki yeniden_uret YOK sayilir (YN=0)
    drive_sifirla(); (DRIVE / "ASTROLOVE/SIPARIS/OTOMATIK_DURUM").mkdir()
    yaz(DRIVE / f"ASTROLOVE/SIPARIS/OTOMATIK_DURUM/{iz_}.json", json.dumps(dict(durum="fail", kosu=str(BENIM - 3), deneme=1)))
    yaz(DRIVE / "ASTROLOVE/SIPARIS/9000779902/OKUMA_100/KISISEL.json", json.dumps(kisisel_etsy(rid=9000779902)))
    g = TD / "gs10"; shutil.rmtree(g, ignore_errors=True)
    genv = TD / "s10env"; genv.write_text("")
    rc, o = bash(f'bash "{SO}/girdi.sh" etsy "9000779902" "{olay(kaynak="etsy", receipt="9000779902", yeniden_uret=True)}"',
                 dict(GITHUB_ENV=str(genv), GITHUB_RUN_ID=str(BENIM + 11), GITHUB_REPOSITORY="sahte/depo", PY=sys.executable, G_DIZIN=str(g), SAHIP_BEKLE_SN="0"))
    t("S10 girdi.sh etsy + olayda yeniden_uret=true + onceki fail -> DUR (etsy'de yeniden_uret yok sayilir)", rc == 1 and "YENIDEN URETIM YOK" in o, o[-200:])


# ================================================================= KV: kanvas secenegi (19 Ara 2026; KARARLAR_20261219_2 / _5 / _6 / _19)
KV_RENK = {"MIDNIGHT_BLUE": (14, 24, 64), "DEEP_BLACK": (14, 14, 16), "PURE_WHITE": (246, 246, 244), "CHAMPAGNE_IVORY": (240, 230, 210),
           "WARM_PARCHMENT": (232, 218, 190)}
KV_ALTIN = (212, 170, 70)
KV7_KAYMA = 8                                                # K7 mutasyonu: uzatma zemini yumusak kayma (inceleme B1: 8 gri duzeyi cerceve gozle secilir)


def kv_poster(yol_, renk="MIDNIGHT_BLUE", W=2400, H=3000, yaricap=0.33, tohum=1, kucuk_satir=None, doku=False):
    """Sentetik poster (gercek tasarim degil): renk zemini + radyal golge + gren + kucuk altin yildizlar (kenarlarda) + altin icerik
    (ince halka, sembol bloku, harf bloklu iki yazi satiri). yaricap: halka yaricapi / W (0,33 -> kenar payi 0,17 W < 1,5 in: kucultme gerekir)."""
    import numpy as np
    from PIL import Image
    rng = np.random.default_rng(tohum)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    r = np.hypot((xx - W / 2) / W, (yy - H / 2) / H)
    z = np.array(KV_RENK[renk], np.float32)[None, None] * (1.08 - 0.25 * r[..., None]) + rng.normal(0, 1.6, (H, W, 3))
    a = np.clip(z, 0, 255)
    if doku:                                                 # WP benzeri kagit dokusu (inceleme B3): koyu kahve lekeler (r 7-14 px, icerik harfinden
        n_ = 0                                               # buyuk D, murekkep renginden farkli kromatiklik); gercek WP gibi merkez temiz (vinyet: doku
        while n_ < 2500:                                     # kenarda; 19 Ara olcum: merkezdeki D > 100 piksellerin rengi murekkeple ayni), yazi satirlari dahil dis halkada
            x, y, rr = int(rng.integers(0, W)), int(rng.integers(0, H)), int(rng.integers(7, 15))
            if np.hypot((x - W / 2) / W, (y - H / 2) / H) < 0.3:
                continue
            n_ += 1
            y0_, y1_, x0_, x1_ = max(0, y - rr), min(H, y + rr), max(0, x - rr), min(W, x + rr)
            d2 = (yy[y0_:y1_, x0_:x1_] - y) ** 2 + (xx[y0_:y1_, x0_:x1_] - x) ** 2 < rr * rr
            a[y0_:y1_, x0_:x1_][d2] = (110, 55, 15)
    alt = np.array(KV_ALTIN, np.float32)
    cx, cy, R = W / 2, 0.42 * H, yaricap * W
    halka = np.abs(np.hypot(xx - cx, yy - cy) - R) < 3
    a[halka] = alt
    a[int(cy - 0.12 * H):int(cy + 0.12 * H), int(cx - 0.12 * W):int(cx - 0.08 * W)] = alt
    a[int(cy - 0.12 * H):int(cy + 0.12 * H), int(cx + 0.08 * W):int(cx + 0.12 * W)] = alt
    for sy in (0.70, 0.80):
        y0, y1 = int(sy * H), int(sy * H + 0.025 * H)
        for i in range(12):
            x0 = int(0.25 * W + i * 0.042 * W)
            a[y0:y1, x0:x0 + int(0.03 * W)] = alt
    for _ in range(40):                                      # yildiz: 4 px kare, kenar bandinda (icerik sayilmamali)
        x, y = int(rng.integers(5, W - 10)), int(rng.choice([rng.integers(5, 300), rng.integers(H - 300, H - 10)]))
        a[y:y + 4, x:x + 4] = alt
    if kucuk_satir is not None:                              # inceleme B2: kucuk harf satiri (harf 20x24 px, H_N'de ~22 px < E_ICERIK; aralik 12 px:
        for i in range(12):                                  # 6 px'te D halesi harfleri birlestirmeden de birlestirir, 18 px'te YATAY da birlestirmez; olculdu)
            x0 = int(0.5 * W - 6 * 32 + i * 32)
            a[kucuk_satir - 24:kucuk_satir, x0:x0 + 20] = alt
    Image.fromarray(a.astype(np.uint8)).save(yol_, "JPEG", quality=97, subsampling=0, dpi=(300, 300))
    return yol_


def kv_donustur(poster, olcu="8x10", ad="k"):
    import kanvas as KV
    c, j = TD / f"kv_{ad}.jpg", TD / f"kv_{ad}.json"
    for p in (c, j):
        p.unlink(missing_ok=True)
    with yakala() as o:
        rc = KV.donustur(str(poster), olcu, str(c), str(j))
    d = json.loads(j.read_text(encoding="utf-8")) if j.exists() else {}
    return rc, d, c.exists(), o.getvalue()


def kv_kapi_testleri():
    import numpy as np
    import kanvas as KV
    from kesit_olcum import PX
    t("KV0 kanvas boylari: kanvas.YER anahtarlari == ortak.KANVAS_OLCULER (9 boy; 12x18, 5x7, A4 / A3 / A2 YOK), piksel == kesit_olcum.PX",
      tuple(KV.YER) == ortak.KANVAS_OLCULER and all(KV.YER[o] == PX[o] for o in KV.YER)
      and not {"12x18", "5x7", "A4", "A3", "A2"} & set(KV.YER) and len(KV.YER) == 9, str(KV.YER))
    for renk in KV_RENK:
        rc, d, var, o = kv_donustur(kv_poster(TD / f"kvp_{renk}.jpg", renk), ad=renk)
        t(f"KV1 bilinen PASS {renk} 8x10 (icerik kenara yakin, kucultme + zemin uzatma): K1-K6 PASS, cikti var",
          rc == 0 and d.get("PASS") is True and var and d.get("olcek", 1) < 1 and all(v.get("gecti") for v in d["kapi"].values()), json.dumps(d)[:400])
    for renk in KV_RENK:
        d = json.loads((TD / f"kv_{renk}.json").read_text(encoding="utf-8"))
        t(f"KV1 {renk} sentetik duz zemin: doku modu KAPALI (cerceve D p99 <= {KV.DOKU_P99})", d.get("doku") is False, json.dumps(d)[:200])
    dk = kv_poster(TD / "kvp_doku.jpg", "WARM_PARCHMENT", doku=True)
    rc, d, var, o = kv_donustur(dk, ad="dk")
    # sentetik icerik geometrisi: halka 0,33 W yaricap, merkez (0,5 W, 0,42 H) -> beklenen kutu x 0,17-0,83 W (408-1992), y 0,42 H - 0,33 W (468)
    ik = d.get("icerik_kutusu") or [0, 0, 0, 0]
    t("KV1 bilinen PASS dokulu zemin (WP benzeri lekeler) dedektoru: doku modu ACIK, K5 PASS, icerik kutusu halka geometrisinde (+-30 px)",
      d.get("doku") is True and d["kapi"].get("K5", {}).get("gecti") is True
      and abs(ik[0] - 408) <= 30 and abs(ik[2] - 1992) <= 30 and abs(ik[1] - 468) <= 30, json.dumps(d)[:400])
    t("KV1 dokulu zemin uzatmasi (WP; 19 Ara: kenar dokusu uzatmada yok, dikis) kapidan GECMEZ -> FAIL, cikti YOK (WP kanvas kapali, fail-closed)",
      rc == 1 and not var and not all(v.get("gecti") for v in d["kapi"].values()), json.dumps(d.get("kapi", {}))[:300])
    for ad_, deg_, ack_ in (("DOKU_P99", 10 ** 6, "doku modu kapatilinca (eski dedektor) lekeler icerik sayilir"),
                            ("DOKU_RENK", 10.0, "murekkep renk suzgeci kapatilinca lekeler icerik sayilir")):
        asil_ = getattr(KV, ad_)
        setattr(KV, ad_, deg_)
        try:
            rc, d, var, o = kv_donustur(dk, ad="dkm")
        finally:
            setattr(KV, ad_, asil_)
        t(f"KV3 doku mutasyonu ({ad_}): {ack_} -> FAIL, cikti YOK (bilinen FAIL)", rc == 1 and not var, json.dumps(d)[:300])
    rc, d, var, o = kv_donustur(kv_poster(TD / "kvp_ic.jpg", yaricap=0.25), ad="ic")
    from PIL import Image
    esit = var and np.array_equal(np.asarray(Image.open(TD / "kv_ic.jpg").convert("RGB")).shape, (3000, 2400, 3))
    t("KV1 bilinen PASS icerik zaten >= 1,5 in iceride: s = 1, uzatma yok, poster aynen (K2 ortalama <= 1)", rc == 0 and d.get("olcek") == 1.0
      and esit and d["kapi"]["K2"]["ortalama"] <= 1.0, json.dumps(d)[:300])
    mb = TD / "kvp_MIDNIGHT_BLUE.jpg"
    Image.open(mb).crop((0, 0, 2400, 2999)).save(TD / "kvp_kotu_boy.jpg", quality=97)
    rc, d, var, o = kv_donustur(TD / "kvp_kotu_boy.jpg", ad="k1")
    t("KV2 K1 bilinen FAIL: poster pikseli kanvas yer tutucusu degil (2400x2999) -> FAIL, cikti YOK", rc == 1 and not var and d["kapi"]["K1"]["gecti"] is False, json.dumps(d)[:200])
    rc, d, var, o = kv_donustur(mb, olcu="12x18", ad="k1b")
    t("KV2 kapali boy (12x18) -> FAIL, cikti YOK", rc == 1 and not var and "olcu kanvasta yok" in d.get("sebep", ""), json.dumps(d)[:200])
    rc, d, var, o = kv_donustur(kv_poster(TD / "kvp_genis.jpg", yaricap=0.48), ad="k5")
    t("KV2 K5 bilinen FAIL: icerik kenara cok yakin (halka 0,48 W) -> s < 0,75, FAIL, cikti YOK", rc == 1 and not var and d["kapi"]["K5"]["gecti"] is False, json.dumps(d)[:200])

    def mutasyon(ad, fn_ad, yeni):
        asil = getattr(KV, fn_ad)
        setattr(KV, fn_ad, yeni(asil))
        try:
            return kv_donustur(mb, ad=ad)
        finally:
            setattr(KV, fn_ad, asil)

    def bozk2(asil):
        def f(P, s, gk):
            out, y = asil(P, s, gk)
            out = out.copy(); out[1400:1460, 1100:1160] = np.clip(out[1400:1460, 1100:1160].astype(int) + 40, 0, 255).astype(np.uint8)
            return out, y
        return f
    rc, d, var, o = mutasyon("m2", "uzat", bozk2)
    t("KV3 K2 mutasyon: poster ici degisince K2 FAIL, cikti YOK", rc == 1 and not var and d["kapi"]["K2"]["gecti"] is False, json.dumps(d.get("kapi", {}))[:300])
    rc, d, var, o = mutasyon("m3", "olcek", lambda asil: (lambda kutu, W, H: (1.0, asil(kutu, W, H)[1])))
    t("KV3 K3 mutasyon: olcek kapatilinca (s = 1) icerik 1,5 in payina girer -> K3 FAIL", rc == 1 and not var and d["kapi"]["K3"]["gecti"] is False, json.dumps(d.get("kapi", {}))[:300])

    def bozk4(asil):
        def f(P, s, gk):
            out, y = asil(P, s, gk)
            m = np.ones(out.shape[:2], bool); m[y["oy"]:y["oy"] + y["Hs"], y["ox"]:y["ox"] + y["Ws"]] = False
            out = out.copy(); out[m] = np.clip(out[m].astype(int) + 8, 0, 255).astype(np.uint8)
            return out, y
        return f
    rc, d, var, o = mutasyon("m4", "uzat", bozk4)
    t("KV3 K4 mutasyon: uzatma zemini +8 kayinca poster kenarinda dikis -> K4 FAIL", rc == 1 and not var and d["kapi"]["K4"]["gecti"] is False, json.dumps(d.get("kapi", {}))[:300])

    def bozk6(asil):
        def f(P, s, gk):
            out, y = asil(P, s, gk)
            out = out.copy()
            for yy in range(10, out.shape[0] - 10, 40):
                for xx in list(range(10, y["ox"] - 5, 40)) + list(range(y["ox"] + y["Ws"] + 5, out.shape[1] - 10, 40)):
                    out[yy:yy + 3, xx:xx + 3] = KV_ALTIN
            return out, y
        return f
    rc, d, var, o = mutasyon("m6", "uzat", bozk6)
    t("KV3 K6 mutasyon: uzatma alanina altin nokta artefakti -> K6 FAIL", rc == 1 and not var and d["kapi"]["K6"]["gecti"] is False, json.dumps(d.get("kapi", {}))[:300])
    asil_e = KV.E_ICERIK
    KV.E_ICERIK = 10 ** 6
    try:
        rc, d, var, o = kv_donustur(mb, ad="me")
    finally:
        KV.E_ICERIK = asil_e
    t("KV3 dedektor mutasyonu: icerik bulunamazsa fail-closed (FAIL, cikti YOK)", rc == 1 and not var and "icerik bulunamadi" in d.get("sebep", ""), json.dumps(d)[:200])
    asil_e = KV.ESIK_D
    KV.ESIK_D = 10 ** 6
    try:
        rc, d, var, o = kv_donustur(mb, ad="me2")
    finally:
        KV.ESIK_D = asil_e
    t("KV3 dedektor mutasyonu 2: sapma esigi kaldirilinca da fail-closed", rc == 1 and not var, json.dumps(d)[:200])

    def bozk7(asil):                                         # inceleme B1: uzatma zemini YUMUSAK rampa ile kayar (cerceve); keskin basamak yok
        def f(P, s, gk):
            out, y = asil(P, s, gk)
            H, W = out.shape[:2]
            ax, ay = np.zeros(W, np.float32), np.zeros(H, np.float32)
            xs, ys = np.arange(y["Ws"], dtype=np.float32), np.arange(y["Hs"], dtype=np.float32)
            ax[y["ox"]:y["ox"] + y["Ws"]] = KV._yumusak(np.minimum(xs + 0.5, y["Ws"] - xs - 0.5) / y["gecis"])
            ay[y["oy"]:y["oy"] + y["Hs"]] = KV._yumusak(np.minimum(ys + 0.5, y["Hs"] - ys - 0.5) / y["gecis"])
            A = (ay[:, None] * ax[None, :])[:, :, None]
            return np.clip(out.astype(np.float32) + KV7_KAYMA * (1 - A) + 0.5, 0, 255).astype(np.uint8), y
        return f
    rc, d, var, o = mutasyon("m7", "uzat", bozk7)
    t(f"KV3 K7 mutasyon: uzatma zemini +{KV7_KAYMA} YUMUSAK kayinca (cerceve) K7 FAIL, cikti YOK", rc == 1 and not var and d["kapi"]["K7"]["gecti"] is False,
      json.dumps(d.get("kapi", {}))[:400])
    # inceleme B2: kucuk harf satiri (tek tek E_ICERIK altinda) icerik sayilir; satir kanvas kenarindan >= KENAR kalir (bagimsiz geometri)
    alt_y = 3000 - 306
    ks = kv_poster(TD / "kvp_kucuk.jpg", kucuk_satir=alt_y)

    def satir_payi(d):
        y = d.get("yerlesim") or {}
        return None if not y else 3000 - (y["oy"] + alt_y * y["Hs"] / 3000)
    rc, d, var, o = kv_donustur(ks, ad="ks")
    p = satir_payi(d)
    t("KV3 kucuk harf satiri: satir icerik sayilir, kanvasta kenardan >= 450 px (bilinen PASS)", rc == 0 and var and p is not None and p >= KV.KENAR,
      f"pay {p} " + json.dumps(d)[:300])
    asil_y = KV.YATAY
    KV.YATAY = 1
    try:
        rc, d, var, o = kv_donustur(ks, ad="ks2")
    finally:
        KV.YATAY = asil_y
    p = satir_payi(d)
    t("KV3 kucuk harf mutasyonu: satir birlestirme kapatilinca satir 450 px payina girer (eski dedektor acigi; bilinen FAIL)",
      p is not None and p < KV.KENAR, f"pay {p}")


def kv_yol_testleri():
    tum = ""
    # Paper Print (yeni kagit adi) -> poster yolu, kanonik baski
    rc, kr, ist, o = karar_kos(kisisel_etsy(fmt="Paper Print"))
    tum += o
    t("KV4 'Paper Print' -> poster (urun poster), fmt Printed, Your Names, teslim baski, yol giris (DB)", rc == 0 and kr.get("urun") == "poster"
      and kr.get("fmt") == "Printed, Your Names" and kr.get("teslim") == "baski" and kr.get("yol") == "giris" and kr.get("etsy_fmt") == "Paper Print", str(kr))
    rc, kr, ist, o = karar_kos(kisisel_etsy())
    t("KV4 eski 'Printed, Your Names' poster yolunda kalir (urun poster)", rc == 0 and kr.get("urun") == "poster", str(kr))
    for renk, bek in (("Midnight Blue", "siparis_v2"), ("Deep Black", "giris"), ("Pure White", "siparis_v2"), ("Champagne Ivory", "giris"), ("Warm Parchment", "giris")):
        rc, kr, ist, o = karar_kos(kisisel_etsy(renk=renk, olcu='16″ × 20″', fmt="Canvas Print"))
        tum += o
        tur = TD / "g" / "KISISEL_URETIM.json"
        tj = json.loads(tur.read_text(encoding="utf-8")) if tur.exists() else {}
        fm = [x["deger"] for x in (tj.get("kalemler") or [{}])[0].get("varyasyon", []) if x["ad"] == "Format"]
        t(f"KV4 'Canvas Print' {renk} 16x20 -> urun kanvas, yol {bek}, motor formati Printed, Your Names (ayni olcu), turetilmis KISISEL urun=kanvas",
          rc == 0 and ist and kr.get("urun") == "kanvas" and kr.get("yol") == bek and kr.get("fmt") == "Printed, Your Names" and kr.get("olcu") == "16x20"
          and kr.get("etsy_fmt") == "Canvas Print" and tj.get("urun") == "kanvas" and tj.get("etsy_format") == "Canvas Print" and fm == ["Printed, Your Names"], str(kr))
    # turetilmis dosya yeniden okununca (OKUMA_<kosu>) kanvas yolu korunur
    rc, kr, ist, o = karar_kos(kisisel_etsy(renk="Midnight Blue", olcu='16″ × 20″', fmt="Canvas Print"))
    tur = json.loads((TD / "g" / "KISISEL_URETIM.json").read_text(encoding="utf-8"))
    rc, kr, ist, o = karar_kos(tur)
    t("KV4 turetilmis KISISEL yeniden okununca (etsy yeniden kosu) yine kanvas (poster yoluna DUSMEZ)", rc == 0 and kr.get("urun") == "kanvas", str(kr))
    kotu = {}
    for o_ in ("12″ × 18″", "5″ × 7″", "A4 (21 × 29.7 cm)", "A3 (29.7 × 42 cm)", "A2 (42 × 59.4 cm)"):
        kotu[f"kanvas kapali boy {o_}"] = kisisel_etsy(olcu=o_, fmt="Canvas Print")
    kotu["kanvas kucuk harf 'canvas print'"] = kisisel_etsy(fmt="canvas print", olcu='16″ × 20″')
    kotu["kanvas iki Format alani"] = kisisel_etsy(fmt="Canvas Print", olcu='16″ × 20″', ek=[dict(ad="Format", deger="Canvas Print")])
    bozuk1 = dict(tur, urun="poster")
    bozuk2 = dict(tur, etsy_format="Paper Print")
    bozuk3 = json.loads(json.dumps(tur))
    for x in bozuk3["kalemler"][0]["varyasyon"]:
        if x["ad"] == "Format":
            x["deger"] = "Canvas Print"
    kotu["turetilmis urun=poster"] = bozuk1
    kotu["turetilmis etsy_format yanlis"] = bozuk2
    kotu["turetilmis Format uretim adi degil"] = bozuk3
    DJ = 4633972427
    kotu["dijital ilanda Canvas Print"] = dict(receipt_id=9000777001, kalemler=[dict(listing_id=DJ, sku=None, adet=1, varyasyon=[
        dict(ad="Format", deger="Canvas Print"), dict(ad="Color", deger="Deep Black"), dict(ad="Size", deger="16x20 in"),
        dict(ad="Left name", deger=I1), dict(ad="Right name", deger=I2), dict(ad="Your message", deger=MSJ)])])

    def kv_g(modul=None):
        h = []
        for ad, k in kotu.items():
            rc, kr, ist, o = karar_kos(k, modul=modul)
            if not (rc == 2 and kr.get("belirsiz") is True and not ist):
                h.append(ad)
        return h
    h = kv_g()
    t(f"KV5 bilinen FAIL ({len(kotu)} kanvas kural disi girdi: kapali boy, ad, turetilmis dosya bozuk, dijital ilan) -> belirsiz, istek YOK", not h, str(h))
    # mutasyon: kanvas boy kapisi kaldirilinca kapali boylar gecer (KV5 FAIL verir)
    asil = OG.KANVAS_OLCULER
    OG.KANVAS_OLCULER = ortak.OLCULER
    try:
        h_m = kv_g(OG)
    finally:
        OG.KANVAS_OLCULER = asil
    t("KV5 mutasyon: kanvas boy kapisi kaldirilinca kapali boylar uretime gider (KV5 FAIL verir)", any("kapali boy" in x for x in h_m), str(h_m))
    # en kotu mutasyon: kanvas tanima kaldirilsa ve 'Canvas Print' kanonik poster adina eslense bile kanvas siparisi poster yolundan
    # 'urun=poster' ile cikar -> KV6 bunu yakalar (kanvas siparisi poster yoluna dusmez kurali)
    import kesit_olcum as KO

    def kanvas_poster_mu(modul):
        rc, kr, ist, o = karar_kos(kisisel_etsy(renk="Midnight Blue", olcu='16″ × 20″', fmt="Canvas Print"), modul=modul)
        return rc == 0 and kr.get("urun") != "kanvas"
    t("KV6 'Canvas Print' poster yoluna (urun poster) HIC dusmez", not kanvas_poster_mu(OG))
    asil_k, asil_fk = OG.KANVAS, dict(KO.FORMAT_KANONIK)
    OG.KANVAS = ()
    try:
        rc, kr, ist, o = karar_kos(kisisel_etsy(renk="Midnight Blue", olcu='16″ × 20″', fmt="Canvas Print"))
        t("KV6 kanvas tanima kaldirilsa bile 'Canvas Print' FORMATLAR'da olmadigi icin belirsiz (fail-closed, uretim yok)", rc == 2 and not ist, str(kr))
        KO.FORMAT_KANONIK["Canvas Print"] = "Printed, Your Names"
        t("KV6 mutasyon: kanvas tanima kaldirilip 'Canvas Print' poster adina eslenirse poster yoluna duser (KV6 FAIL verir)", kanvas_poster_mu(OG))
    finally:
        OG.KANVAS = asil_k
        KO.FORMAT_KANONIK.clear(); KO.FORMAT_KANONIK.update(asil_fk)
    # form (degisken) teslim=kanvas
    rc1, k, o1 = degisken_kos(dict(burc1="CANCER", burc2="LEO", isim1=I1, isim2=I2, mesaj=MSJ, renk="WARM_PARCHMENT", olcu="24x30", teslim="kanvas"))
    rc2, kr, ist, o2 = karar_kos(k, "9000777002") if k else (9, {}, False, "")
    tum += o1 + o2
    t("KV7 form teslim=kanvas (WP 24x30) -> KISISEL Format 'Canvas Print' -> karar urun kanvas, teslim baski, yol giris", rc1 == 0 and rc2 == 0
      and kr.get("urun") == "kanvas" and kr.get("teslim") == "baski" and kr.get("yol") == "giris" and kr.get("olcu") == "24x30", f"{rc1} {rc2} {kr}")
    for o_ in ("12x18", "5x7", "A3"):
        rc1, k, o1 = degisken_kos(dict(burc1="CANCER", burc2="LEO", isim1=I1, isim2=I2, mesaj=MSJ, renk="DEEP_BLACK", olcu=o_, teslim="kanvas"))
        t(f"KV7 form teslim=kanvas kapali boy {o_} -> cikis 2, KISISEL yok", rc1 == 2 and k is None, str(rc1))
    t("KV7 gizlilik: kanvas ciktilarinda isim / mesaj yalniz maske satirinda", not sizinti(tum), str(sizinti(tum))[:200])


def kv_hat_testleri():
    """girdi.sh (kanvas + siparis_v2: turetilmis KISISEL OKUMA'ya; URUN GITHUB_ENV'e) + bekle.py kanvas adimi (sahte rclone; kanvas.py gercek)."""
    import bekle as BK
    genv = TD / "genv_kv"
    temel = dict(kaynak="degisken", receipt="", burc1="CANCER", isim1=I1, burc2="LEO", isim2=I2, mesaj=MSJ, renk="MIDNIGHT_BLUE", olcu="16x20", teslim="kanvas")
    drive_sifirla()
    g = TD / "gkv"; shutil.rmtree(g, ignore_errors=True); genv.write_text("")
    e = dict(GITHUB_ENV=str(genv), GITHUB_RUN_ID=str(BENIM), GITHUB_REPOSITORY="sahte/depo", PY=sys.executable, G_DIZIN=str(g), ANAHTAR="f" + "a" * 15)
    rc1, o1 = bash(f'bash "{SO}/girdi.sh" degisken "" "{olay(**temel)}"', e)
    r_ = (g / "R").read_text() if (g / "R").exists() else ""
    rc2, o2 = bash(f'bash "{SO}/tetikle.sh" "{r_}"', e) if rc1 == 0 else (9, "")
    env_txt = genv.read_text()
    ok_ = list((DRIVE / "ASTROLOVE/SIPARIS" / r_).glob(f"OKUMA_{BENIM}/KISISEL.json")) if r_ else []
    kj = json.loads(ok_[0].read_text(encoding="utf-8")) if ok_ else {}
    ghs = [x for x in LOG.read_text().splitlines() if x.startswith("gh ")]
    t("KV8 girdi.sh + tetikle.sh form kanvas MB 16x20: URUN=kanvas, OKUMA_<kosu>/KISISEL.json turetilmis (urun=kanvas, Format uretim), siparis_v2 format Printed, Your Names",
      rc1 == 0 and rc2 == 0 and "URUN=kanvas" in env_txt and kj.get("urun") == "kanvas" and len(ghs) == 1 and "format=Printed, Your Names" in ghs[0]
      and "tani=CANCER_LEO:16x20" in ghs[0] and not sizinti(o1 + o2) and not any(v in env_txt for v in GIZLI), f"{rc1} {rc2} {o1[-300:]} {ghs}")
    drive_sifirla(); shutil.rmtree(g, ignore_errors=True); genv.write_text("")
    rc1, o1 = bash(f'bash "{SO}/girdi.sh" degisken "" "{olay(**dict(temel, renk="DEEP_BLACK", teslim="baski", olcu="11x14"))}"', dict(e, ANAHTAR="f" + "b" * 15))
    t("KV8 poster formu: URUN=poster (kanvas adimi kosmaz)", rc1 == 0 and "URUN=poster" in genv.read_text(), o1[-200:])
    # ---- bekle kanvas adimi
    kid = BENIM + 7
    kos = {str(kid): dict(status="completed", conclusion="success", path=".github/workflows/siparis-yardimci.yml", updated_at="2026-12-19T10:00:00Z")}

    def senaryo(yaricap=0.33, sonuc_="success", olcu="8x10", yol_="siparis_v2", alt="", renk="MIDNIGHT_BLUE", kpy=sys.executable):
        drive_sifirla()
        ad = f"AstroLoveArt_Cancer_Leo_{renk.title()}_{olcu}.jpg"
        if yol_ == "siparis_v2":
            d = DRIVE / f"ASTROLOVE/SIPARIS/9000777201/V2_{kid}"
            kk = dict(kos); kk[str(kid)] = dict(kos[str(kid)], conclusion=sonuc_)
        else:
            d = DRIVE / "GPTROOT/SIPARIS_ISIM/GPT/AstroLoveArt_9000777201"
            yaz(d / "SURE.json", json.dumps(dict(kosu=kid)))
            kk = {str(kid): dict(status="completed", conclusion=sonuc_, path=".github/workflows/siparis-giris.yml")}
        d.mkdir(parents=True, exist_ok=True)
        if olcu in ("8x10",):
            kv_poster(d / ad, renk, yaricap=yaricap)
        else:
            yaz(d / ad, b"j" * 3000)
        yaz(d / ad.replace(".jpg", "_Preview.jpg"), b"p" * 100)
        rc, o = b_kos(b_env(URUN="kanvas", OLCU=olcu, KANVAS_PY=kpy, YOL=yol_, ALT=alt, RENK=renk), kk)
        kv = DRIVE / f"ASTROLOVE/SIPARIS/9000777201/KANVAS_{BENIM}"
        return rc, o, csv_oku("OFIS/SIPARIS_LINKLER.csv"), kv
    rc, o, li, kv = senaryo()
    kan = kv / "AstroLoveArt_Cancer_Leo_Midnight_Blue_Canvas_8x10.jpg"
    kapi = json.loads((kv / "KANVAS_KAPI.json").read_text()) if (kv / "KANVAS_KAPI.json").exists() else {}
    import hashlib
    kid_link = hashlib.sha1(str(kan).encode()).hexdigest()[:20]
    t("KV9 bekle kanvas PASS (siparis_v2 MB 8x10): kanvas dosyasi + KANVAS_KAPI.json (PASS) Drive KANVAS_<kosu>/; link YALNIZ kanvas dosyasi, teslim kanvas, saglayici notu",
      rc == 0 and kan.exists() and kapi.get("PASS") is True and li.count("drive.google.com/file/d/") == 1 and kid_link in li and ",kanvas," in li
      and "SwiftPOD" in li and "Jondo" in li, o[-400:] + li[-300:])
    t("KV9 log: receipt / isim yok", "9000777201" not in o and not sizinti(o), o[-200:])
    rc, o, li, kv = senaryo(renk="DEEP_BLACK", yol_="giris", alt="yeni")
    t("KV9 bekle kanvas PASS (giris yeni DB 8x10)", rc == 0 and (kv / "AstroLoveArt_Cancer_Leo_Deep_Black_Canvas_8x10.jpg").exists()
      and li.count("drive.google.com/file/d/") == 1, o[-300:] + li[-200:])
    rc, o, li, kv = senaryo(yaricap=0.48)
    t("KV10 bilinen FAIL: kanvas kapisi FAIL (K5) -> sonuc FAIL, link YOK (poster linki de yok), kanvas dosyasi Drive'da yok",
      rc == 1 and "drive.google.com" not in li and "kanvas kapisi FAIL" in li and "K5" in li and not list(kv.glob("*Canvas*")), o[-300:] + li[-200:])
    rc, o, li, kv = senaryo(sonuc_="failure")
    t("KV10 bilinen FAIL: poster kosusu FAIL -> kanvas uretilmez, link YOK", rc == 1 and "drive.google.com" not in li and not kv.exists(), li[-200:])
    rc, o, li, kv = senaryo(olcu="12x18")
    t("KV10 savunma: kapali boy (12x18) bekle'ye gelse de FAIL, link YOK", rc == 1 and "drive.google.com" not in li and "kapali" in li, li[-200:])
    asil = BK.kanvas_uret
    BK.kanvas_uret = lambda e, asil_, kid_: (True, asil_, "")      # mutasyon: kanvas adimi atlanir -> poster dosyasi kanvas diye linklenir
    try:
        rc, o, li, kv = senaryo(yaricap=0.48)
    finally:
        BK.kanvas_uret = asil
    t("KV10 mutasyon: kanvas adimi atlaninca kapisiz poster linki verilir (KV10 FAIL verir)", rc == 0 and "drive.google.com" in li, li[-200:])
    rc, o, li, kv = senaryo(kpy=str(TD / "yok" / "python"))
    t("KV11 kanvas ortami yok (inceleme B5): traceback yok, sonuc FAIL satiri yazilir, link YOK", rc == 1 and "kanvas ortami yok" in li
      and "drive.google.com" not in li and "Traceback" not in o, o[-300:] + li[-200:])
    for ad, urun in (("URUN yok", None), ("URUN gecersiz", "Kanvas")):
        env = {k: v for k, v in b_env().items() if k != "URUN"}
        if urun:
            env["URUN"] = urun
        env.update({k: os.environ[k] for k in ("PATH", "SYSTEMROOT") if k in os.environ})
        r = subprocess.run([sys.executable, str(SO / "bekle.py")], env=env, capture_output=True, text=True, timeout=60)
        t(f"KV11 bekle main {ad} (inceleme B6): cikis 2, varsayilan poster YOK", r.returncode == 2 and "URUN" in r.stdout, (r.stdout + r.stderr)[-200:])


def main():
    for f in (g_testleri, g_glif_testleri, t_testleri, b_testleri, b_ek_testleri, b_eski_testleri, b4_testleri, s_testleri, s_yaris_testleri,
              anahtar_form_testleri, y_testleri, y_giris_testleri, dijital_istek_testleri, bes_testleri, son_testleri,
              kv_kapi_testleri, kv_yol_testleri, kv_hat_testleri):
        try:
            f()
        except Exception as e:   # noqa: BLE001
            import traceback
            traceback.print_exc()
            t(f"{f.__name__} istisna: {type(e).__name__}", False, str(e)[:300])
    for ad, ok, ek in SONUC:
        print(("PASS " if ok else "FAIL ") + ad + ("" if ok else f"  [{ek}]"))
    gec = sum(1 for _, ok, _ in SONUC if ok)
    dusen = [(ad, ek) for ad, ok, ek in SONUC if not ok]
    if dusen:   # CI logu son 40 satiri gosterir: dusen maddelerin adi SONUC satirindan hemen once yeniden yazilir
        print("DUSEN MADDELER:")
        for ad, ek in dusen:
            print("  FAIL " + ad + (f"  [{ek}]" if ek else ""))
    print(f"SONUC: {gec}/{len(SONUC)} PASS")
    return 0 if gec == len(SONUC) else 1


if __name__ == "__main__":
    sys.exit(main())
