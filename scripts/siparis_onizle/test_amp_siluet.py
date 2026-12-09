"""& kapisi (siparis_kapi f) siluet olcumu testi (9 Ara 2026, Serdar KARAR 1a Merkez araciligiyla: "Beyaz zeminde siluet, zemin rengine
uzakliktan olculecek; esik 0.90 AYNEN kalacak"). Ag kapali. GERCEK kod: motor 880bec9a amp_siluet.py + AMP_ALFA / AMP_YUZEY (git'ten; CI fetch
eder), uretimdeki & boyu (kosu 48351660053 siparis.json amp_olcek 0.3635, 201 x 205 px) ve cevresi.
  Bilinen PASS : PURE_WHITE zeminde temiz & (uzun mesajdaki ince &): yeni siluet IoU >= 0.90; eski formul ayni girdide < 0.90 (hatanin kendisi).
  Bilinen FAIL : kalinlasmis (2 px genisletilmis) ve kirik (ust %45 silinmis) & beyaz zeminde yeni siluetle IoU < 0.90.
  Regresyon    : DEEP_BLACK / MIDNIGHT_BLUE ve diger koyu zeminlerde (gurultulu dahil) siluet eski formulle BIT BIT ayni, yol 'eski'.
  Fail-closed  : maske ici bos / zemin ile & ayni renk -> bos siluet (IoU 0, FAIL).
  Kod bagi     : motor siparis_kapi.py ve halka_yama/siparis_kapi.py f blogu AYNI metin; ikisi de amp_siluet.siluet cagirir; esik 0.90 aynen.
Kullanim: python test_amp_siluet.py   (git: 880bec9a nesnesi gerekir)"""
import io
import socket
import subprocess
import sys
import tempfile
from pathlib import Path

import cv2
import numpy as np
from PIL import Image


def _ag_yok(*a, **k):
    raise AssertionError("gercek ag acilmaya calisildi")


socket.socket.connect = _ag_yok; socket.create_connection = _ag_yok
KOK = Path(__file__).resolve().parents[2]; REF = "880bec9ae8eed47559df3a2b5d4765fedbb01090"
HATA = []


def kontrol(ad, ok, ayrinti=""):
    print(("PASS " if ok else "FAIL ") + ad + ("" if ok else f"  [{ayrinti}]"), flush=True)
    if not ok:
        HATA.append(ad)


def git_bayt(yol):
    r = subprocess.run(["git", "-C", str(KOK), "show", f"{REF}:{yol}"], capture_output=True)
    if r.returncode != 0:
        raise SystemExit(f"FAIL {REF[:8]} okunamadi ({yol}); git fetch --depth=1 origin {REF} gerekli")
    return r.stdout


TD = Path(tempfile.mkdtemp())
(TD / "amp_siluet.py").write_bytes(git_bayt("motor_gpt/amp_siluet.py"))
sys.path.insert(0, str(TD))
import amp_siluet as AS  # noqa: E402

AA = np.asarray(Image.open(io.BytesIO(git_bayt("motor_gpt/amp/AMP_ALFA.png")))).astype(np.float32) / 65535
GY = np.asarray(Image.open(io.BytesIO(git_bayt("motor_gpt/amp/AMP_YUZEY.png"))).convert("RGB")).astype(np.float32) / 255
MOTOR_KAPI = git_bayt("motor_gpt/siparis_kapi.py").decode("utf-8")
YAMA_KAPI = (KOK / "scripts/siparis_onizle/halka_yama/siparis_kapi.py").read_text(encoding="utf-8")


def iou(sil, m):                                   # siparis_kapi f ile ayni formul (asagida metin olarak da denetlenir)
    return float((sil & m).sum() / max((sil | m).sum(), 1))


def ciz(olcek, bg, bozma=None, jpeg=95, pay=40, gurultu=0.0, rng=None, hale=0.0):
    """Uretimdeki gibi: & alfasi + altin yuzey, INTER_AREA ile olceklenir, zemine bindirilir, JPEG 4:4:4. Beklenen maske (a8 > 127) TEMIZ
    alfadan; bozma yalniz cizilen goruntuye uygulanir (kapi bozulmus &'i beklenen maskeyle kiyaslar)."""
    h, w = int(round(AA.shape[0] * olcek)), int(round(AA.shape[1] * olcek))
    A = cv2.resize(AA, (w, h), interpolation=cv2.INTER_AREA)
    Gs = cv2.resize(GY * AA[..., None], (w, h), interpolation=cv2.INTER_AREA) / np.maximum(A, 1e-4)[..., None]
    A = np.pad(A, pay); Gs = np.pad(np.clip(Gs, 0, 1), ((pay, pay), (pay, pay), (0, 0)), mode="edge")
    m = A * 255 > 127
    Ac = A.copy()
    if bozma == "kalin":
        Ac = cv2.dilate(Ac, np.ones((5, 5), np.uint8))
    elif bozma == "kirik":
        y0, y1 = np.where(m.any(1))[0][[0, -1]]; Ac[: y0 + int((y1 - y0) * 0.45)] = 0
    zem = np.ones(A.shape + (3,), np.float32) * (np.array(bg, np.float32) / 255)
    if gurultu:
        zem = np.clip(zem + rng.normal(0, gurultu, zem.shape).astype(np.float32), 0, 1)
    if hale:                                       # sicak hale MODELI (motor golge_motor isimasi yerine; olcu degil, mekanizma gosterimi)
        H = np.clip(cv2.GaussianBlur(Ac, (0, 0), 3.0) * hale - Ac, 0, 1)[..., None]
        zem = H * Gs + (1 - H) * zem
    img = Ac[..., None] * Gs + (1 - Ac[..., None]) * zem
    u8 = (np.clip(img, 0, 1) * 255).round().astype(np.uint8)
    if jpeg:
        b = io.BytesIO(); Image.fromarray(u8).save(b, "JPEG", quality=jpeg, subsampling=0); u8 = np.asarray(Image.open(b).convert("RGB"))
    return u8.astype(np.float32) / 255, m


OLCEK_URETIM = 0.3635                                      # kosu 48351660053 (PURE_WHITE 8x10 dijital) siparis.json amp.olcu.amp_olcek
OLCEKLER = (0.30, OLCEK_URETIM, 0.45)
BEYAZ = (255, 255, 255)                                    # PURE_WHITE plaka zemin_bg 255 (ayni siparis.json plaka PURE_WHITE_24x36)
KOYU = {"DEEP_BLACK": (14, 14, 16), "MIDNIGHT_BLUE": (12, 22, 58), "siyah0": (0, 0, 0), "koyu_gri": (60, 60, 60), "koyu_lacivert": (20, 30, 90)}

# 1) Bilinen PASS (beyaz zemin, temiz &) + hatanin kaniti (eski formul < 0.90)
#    Gercek girdi kaniti (uretim kodu, ayni iki hucre) bu testte DEGIL: dal kosusu (rapor). Burada sentetik cizim + sicak hale modeli.
eski_dusuk = 0
for o in OLCEKLER:
    for q in (95, 100, None):
        for hale in (0.0, 0.5):
            fv, m = ciz(o, BEYAZ, jpeg=q, hale=hale)
            sil, yol = AS.siluet(fv, m); io_y = iou(sil, m); io_e = iou(AS.eski_siluet(fv), m)
            eski_dusuk += hale > 0 and io_e < 0.90
            kontrol(f"bilinen PASS beyaz olcek {o} jpeg {q} hale {hale}: yeni IoU {io_y:.3f} >= 0.90 (eski {io_e:.3f}), yol acik",
                    io_y >= 0.90 and yol == "acik", f"{io_y:.3f} {yol}")
kontrol(f"mekanizma: sicak halede eski formul beyaz zeminde < 0.90, yeni >= 0.90 ({eski_dusuk} / 9 durum)", eski_dusuk > 0)

# 2) Bilinen FAIL (beyaz zemin): kalin ve kirik &
for o in OLCEKLER:
    for boz, hale in (("kalin", 0.0), ("kirik", 0.0), ("kalin", 0.5), ("kirik", 0.5)):
        fv, m = ciz(o, BEYAZ, bozma=boz, hale=hale)
        sil, yol = AS.siluet(fv, m); io_y = iou(sil, m)
        kontrol(f"bilinen FAIL beyaz {boz} hale {hale} olcek {o}: yeni IoU {io_y:.3f} < 0.90", io_y < 0.90, f"{io_y:.3f}")

# 3) Regresyon: koyu zeminde eski formulle BIT BIT ayni (temiz, kalin, kirik, gurultulu)
rng = np.random.default_rng(9)
for ad, bg in KOYU.items():
    for boz in (None, "kalin", "kirik"):
        for gur in (0.0, 0.02):
            fv, m = ciz(OLCEK_URETIM, bg, bozma=boz, gurultu=gur, rng=rng, hale=0.5 if gur else 0.0)
            sil, yol = AS.siluet(fv, m)
            kontrol(f"regresyon {ad} {boz or 'temiz'} gurultu {gur}: yol eski ve siluet bit bit ayni",
                    yol == "eski" and np.array_equal(sil, AS.eski_siluet(fv)), yol)
fv, m = ciz(OLCEK_URETIM, KOYU["DEEP_BLACK"])
kontrol("regresyon DEEP_BLACK temiz: IoU >= 0.90 (bugunku PASS korunur)", iou(AS.siluet(fv, m)[0], m) >= 0.90)
fv, m = ciz(OLCEK_URETIM, KOYU["DEEP_BLACK"], bozma="kirik")
kontrol("regresyon DEEP_BLACK kirik: IoU < 0.90 (bugunku FAIL korunur)", iou(AS.siluet(fv, m)[0], m) < 0.90)

# 4) Fail-closed
fv, m = ciz(OLCEK_URETIM, BEYAZ)
z = np.zeros_like(m); z[60:62, 60:62] = True
sil, yol = AS.siluet(fv, z)
kontrol("fail-closed: maske ici yok -> bos siluet (olculemedi)", yol == "olculemedi" and not sil.any(), yol)
duz = np.ones_like(fv)
sil, yol = AS.siluet(duz, m)
kontrol("fail-closed: & zeminle ayni renk (beyaz uzerine beyaz) -> bos siluet, IoU 0", yol == "olculemedi" and iou(sil, m) == 0.0, yol)

# 5) Kod bagi: motor ve halka_yama f blogu ayni; esik 0.90 aynen; iou formulu ayni


def f_blogu(src):
    a = src.index("if '&' in s['tagline']:\n    sys.path.insert"); b = src.index("sonuc['f'] = f", a)
    return src[a:b]


fm, fy = f_blogu(MOTOR_KAPI), f_blogu(YAMA_KAPI)
kontrol("motor 880bec9a ve halka_yama siparis_kapi f blogu AYNI metin", fm == fy)
kontrol("f blogu amp_siluet.siluet(fv, m) cagirir", "sil, sil_yol = amp_siluet.siluet(fv, m)" in fm)
kontrol("f blogu esik AYNEN: io >= 0.90 ve leke / dE00 kosullari degismedi",
        "PASS=bool(io >= 0.90 and kume <= int(0.5 * kal * kal) and de <= 1.0)" in fm)
kontrol("f blogu IoU formulu testtekiyle ayni", "io = float((sil & m).sum() / max((sil | m).sum(), 1))" in fm)
kontrol("koyu zeminde KAPI.json alanlari degismez (siluet alani yalniz acik / olculemedi yolunda)",
        "if sil_yol != 'eski': f['ampler'][-1]['siluet'] = sil_yol" in fm)
taban = (KOK / "scripts/siparis_onizle/halka_yama/TABAN_880bec9a.sha256").read_text(encoding="utf-8")
import hashlib  # noqa: E402
kontrol("TABAN_880bec9a siparis_kapi.py SHA = motor 880bec9a siparis_kapi.py",
        f"{hashlib.sha256(MOTOR_KAPI.encode('utf-8')).hexdigest()}  siparis_kapi.py" in taban)

print(f"\n{'FAIL' if HATA else 'PASS'}: {len(HATA)} FAIL")
sys.exit(1 if HATA else 0)
