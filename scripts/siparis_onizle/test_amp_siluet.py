"""& kapisi (siparis_kapi f) siluet olcumu testi (9 Ara 2026 saglik testi; Merkez karari: siluet beklenen altin dokusuna (AMP_YUZEY) gore,
esik 0.90 AYNEN, olcum bolgesi AYNEN, tum zeminler). Ag kapali. GERCEK kod: motor aed20f78 amp_siluet.py + AMP_ALFA / AMP_YUZEY (git'ten; CI
fetch eder). GERCEK veri: testdata_amp/*.npz = uretimdeki & kesiti (siparis-giris tani kosulari 48381256983 PW uzun mesaj 8x10, 48381277300 PW kisa
mesaj 11x14, 48381291166 DB uzun mesaj 8x10; Pc = kapinin olctugu kutu, a8 = beklenen maske, cevre = kutu + 40 px).
  Bilinen PASS : 3 gercek temiz &: IoU >= 0.90, yol 'doku'. Hatanin kaniti: eski formul (8 Eki) PW uzun mesajda < 0.90.
  Bilinen FAIL : her gercek & uzerinde 9 kusur (2-3 px kayma, 1-2 px kalinlasma, %15 kirik, olcek 0.95 / 1.05, 3 derece donme): IoU < 0.90
                 (27 durum). Sentetik: beyaz ve 5 koyu zeminde kalin / kirik & FAIL, temiz & PASS. & silinmis (katalog kusuru) FAIL.
  Renk sapmasi : (10 Ara, #108 inceleme bulgu 1) her gercek & uzerinde kenar 2 / 3 px halka gri, siyah, beyaz, gumus, koyu gri,
                 doymasiz: IoU < 0.90 (36 durum). DIK = 0.22 olcumu: saglik_20261209/amp2/dik_olc.py.
  Mutasyon     : (bulgu 3) davranis testleri: ok kosulu (olculemeyen piksel siluete girmez), a > PAY isareti (zit yon girmez),
                 AYRIM (|G - zemin|^2 < 0.02 doku olculemedi), zemin ortancasi yalniz 7 px disindan, PAY 0.5 (a = 0.6 girer, 0.4 girmez),
                 olculemez oran siniri 0.5 (maskenin %45 / %30'u olculebilir -> olculemedi, %55 -> doku; #108 takip).
  Acik risk    : PW'de 1 px incelme PASS kalir (eski formul de PASS veriyordu); kenardan 1 px silme BILGI olarak yazilir (bulgu 4).
  Fail-closed  : maske ici yok / & zeminle ayni renk / zemin pikseli yok -> bos siluet (IoU 0, FAIL).
  Kod bagi     : motor siparis_kapi.py ve halka_yama/siparis_kapi.py f blogu AYNI metin; amp_siluet.siluet(fv, m, Gs, As); esik 0.90 aynen.
Kullanim: python test_amp_siluet.py   (git: aed20f78 nesnesi gerekir)"""
import hashlib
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
KOK = Path(__file__).resolve().parents[2]; REF = "aed20f78e8335a1bcb150e44903c2e2b94cf59bf"
VERI = Path(__file__).resolve().parent / "testdata_amp"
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


def doku(w, h):                                    # siparis_kapi f ile ayni As / Gs (asagida metin olarak da denetlenir)
    As = cv2.resize(AA, (w, h), interpolation=cv2.INTER_AREA)
    Gs = cv2.resize(GY * AA[..., None], (w, h), interpolation=cv2.INTER_AREA) / np.maximum(As, 1e-4)[..., None]
    return Gs, As


def olc(fv, m):
    Gs, As = doku(m.shape[1], m.shape[0]); sil, yol = AS.siluet(fv, m, Gs, As); return iou(sil, m), yol


# 1-2) GERCEK & kesitleri: bilinen PASS (temiz) ve bilinen FAIL (9 kusur)
def kusurlar(z):
    C = z["cevre"].astype(np.float32); h, w = z["a8"].shape; o = (C.shape[0] - h) // 2, (C.shape[1] - w) // 2
    k = lambda X, dy=0, dx=0: X[o[0] + dy:o[0] + dy + h, o[1] + dx:o[1] + dx + w]
    bg = np.median(C[:20, :20].reshape(-1, 3), 0); acik = bg.max() > 127
    kal = cv2.erode if acik else cv2.dilate                              # acik zeminde altin koyu: min suzgec kalinlastirir; koyu zeminde tersi
    out = {"kayma 2,2": k(C, 2, 2), "kayma 0,3": k(C, 0, 3), "kalin 1 px": k(kal(C, np.ones((3, 3), np.uint8))),
           "kalin 2 px": k(kal(C, np.ones((5, 5), np.uint8)))}
    P = k(C).copy(); P[: int(h * 0.15)] = bg; out["kirik ust %15"] = P
    for s in (0.95, 1.05):
        M = cv2.getRotationMatrix2D((C.shape[1] / 2, C.shape[0] / 2), 0, s)
        out[f"olcek {s}"] = k(cv2.warpAffine(C, M, (C.shape[1], C.shape[0]), borderValue=tuple(map(float, bg))))
    M = cv2.getRotationMatrix2D((C.shape[1] / 2, C.shape[0] / 2), 3, 1)
    out["donme 3 derece"] = k(cv2.warpAffine(C, M, (C.shape[1], C.shape[0]), borderValue=tuple(map(float, bg))))
    P = k(C).copy(); P[:] = bg; out["& silinmis (zemin ortancasi)"] = P
    return k(C), out


dosyalar = sorted(VERI.glob("*.npz"))
kontrol("gercek veri: 3 & kesiti (PW uzun, PW kisa, DB uzun)", len(dosyalar) == 3, [d.name for d in dosyalar])
for d in dosyalar:
    z = np.load(d); m = z["a8"] > 127
    kontrol(f"{d.stem}: Pc = cevre ortasi (kesit tutarli)", np.array_equal(kusurlar(z)[0].astype(np.uint8), z["Pc"]))
    io_, yol = olc(z["Pc"].astype(np.float32) / 255, m)
    kontrol(f"bilinen PASS gercek {d.stem}: IoU {io_:.3f} >= 0.90, yol doku", io_ >= 0.90 and yol == "doku", f"{io_:.3f} {yol}")
    if d.stem.startswith("PW_uzun"):
        io_e = iou(AS.eski_siluet(z["Pc"].astype(np.float32) / 255), m)
        kontrol(f"hatanin kaniti: eski formul ayni gercek & uzerinde {io_e:.3f} < 0.90", io_e < 0.90, f"{io_e:.3f}")
    for ad, P in kusurlar(z)[1].items():
        io_, yol = olc(np.clip(P, 0, 255) / 255, m)
        kontrol(f"bilinen FAIL gercek {d.stem} {ad}: IoU {io_:.3f} < 0.90", io_ < 0.90, f"{io_:.3f} {yol}")


# 2b) Kenar renk sapmasi (bulgu 1) ve kenardan 1 px silme (bulgu 4, BILGI)
HALKA = {"gri": (128, 128, 128), "siyah": (0, 0, 0), "beyaz": (255, 255, 255), "gumus": (192, 192, 200), "koyu gri": (70, 70, 70)}
for d in dosyalar:
    z = np.load(d); m = z["a8"] > 127; P = z["Pc"].astype(np.float32)
    dt = cv2.distanceTransform(m.astype(np.uint8), cv2.DIST_L2, 5)
    for n in (2, 3):
        band = m & (dt <= n)
        for ad, c in list(HALKA.items()) + [("doymasiz", None)]:
            Q = P.copy(); Q[band] = np.repeat(Q[band].mean(1, keepdims=True), 3, 1) if c is None else c
            io_, yol = olc(Q / 255, m)
            kontrol(f"bilinen FAIL gercek {d.stem} kenar {n} px {ad}: IoU {io_:.3f} < 0.90", io_ < 0.90, f"{io_:.3f} {yol}")
    bg = np.median(z["cevre"][:20, :20].reshape(-1, 3).astype(np.float32), 0)
    Q = P.copy(); Q[m & (dt <= 1)] = bg; io_, _ = olc(Q / 255, m)
    print(f"BILGI {d.stem} kenardan 1 px silme (zemin rengi): IoU {io_:.3f} ({'PASS' if io_ >= 0.90 else 'FAIL'}; acik risk, test edilmez)")


# 2c) Mutasyon yakalayan davranis testleri (bulgu 3): duz renk sentetik kutu
def kutu(bg, g, hw=(80, 120), ic=(20, 60, 30, 90)):
    fv = np.ones(hw + (3,), np.float32) * np.array(bg, np.float32); m = np.zeros(hw, bool)
    m[ic[0]:ic[1], ic[2]:ic[3]] = True; fv[m] = g
    Gs = np.ones(hw + (3,), np.float32) * np.array(g, np.float32); As = m.astype(np.float32)
    return fv, m, Gs, As


ALTIN = (0.80, 0.65, 0.30)
fv, m, Gs, As = kutu((0.5, 0.5, 0.5), ALTIN); sil, yol = AS.siluet(fv, m, Gs, As)
kontrol("davranis: duz altin & gri zeminde IoU 1, yol doku", yol == "doku" and iou(sil, m) > 0.99, f"{iou(sil, m):.3f} {yol}")
SOLUK = (0.65, 0.60, 0.40)                                              # |G - zemin| 0.206: ters yondeki piksel DIK'e takilmaz
fvs, ms, Gss, Ass = kutu((0.5, 0.5, 0.5), SOLUK); fvs[30:40, 40:50] = 0.5 - (np.array(SOLUK) - 0.5)   # a = -1, dik uzaklik 0.206 < DIK
sil, _ = AS.siluet(fvs, ms, Gss, Ass)
kontrol("davranis (a > PAY isareti): zemine gore altinin TERSI yondeki piksel siluete girmez", not sil[30:40, 40:50].any())
for a_, beklenen in ((0.6, True), (0.4, False)):
    fv2 = fv.copy(); fv2[30:40, 40:50] = 0.5 + a_ * (np.array(ALTIN) - 0.5); sil, _ = AS.siluet(fv2, m, Gs, As)
    kontrol(f"davranis (PAY 0.5): a = {a_} karisim pikseli {'girer' if beklenen else 'girmez'}",
            bool(sil[30:40, 40:50].all()) if beklenen else not sil[30:40, 40:50].any())
Gs2 = Gs.copy(); yakin = np.array((0.6, 0.5, 0.5), np.float32); Gs2[20:40, 30:90] = yakin   # |G - zemin|^2 = 0.01 < AYRIM (m'nin yarisi)
fv2 = fv.copy(); fv2[20:40, 30:90] = (0.7, 0.5, 0.5); sil, yol = AS.siluet(fv2, m, Gs2, As)  # a = 2, dik 0: yalniz ok kosulu dislar
kontrol("davranis (ok kosulu): dokunun zeminden ayrilmadigi bolge (|G - zemin|^2 0.01) siluete girmez", yol == "doku" and not sil[20:40, 30:90].any(), yol)
for k_, bek_ in ((22, "olculemedi"), (28, "olculemedi"), (18, "doku")):   # #108 takip DUSUK-2: olculemez oran siniri 0.5 (maske 40 satir)
    Gs3 = Gs.copy(); Gs3[20:20 + k_, 30:90] = yakin; sil, yol = AS.siluet(fv, m, Gs3, As)
    kontrol(f"davranis (olculemez oran 0.5): maskenin %{100 - 100 * k_ // 40} olculebilir -> {bek_}", yol == bek_ and (yol == "doku" or not sil.any()), yol)
sil, yol = AS.siluet(fv, m, np.ones_like(Gs) * np.array((0.55, 0.55, 0.55), np.float32), As)
kontrol("davranis (AYRIM 0.02): |G - zemin|^2 0.0075 her yerde -> olculemedi, bos siluet", yol == "olculemedi" and not sil.any(), yol)
fv, m, Gs, As = kutu((0.5, 0.5, 0.5), ALTIN, hw=(60, 100), ic=(10, 50, 10, 90))   # & kutunun %53'u: tum kutu ortancasi altin olur
sil, yol = AS.siluet(fv, m, Gs, As)
kontrol("davranis (zemin ortancasi yalniz & disindan): & kutunun yarisindan buyukken yol doku, IoU 1", yol == "doku" and iou(sil, m) > 0.99,
        f"{iou(sil, m):.3f} {yol}")
fv, m, Gs, As = kutu((0.5, 0.5, 0.5), ALTIN, hw=(60, 100), ic=(10, 50, 10, 90))     # & cevresinde 2-7 px altin rengi hale (1632 px), disinda 3 px zemin (924 px)
hal = (cv2.dilate(m.astype(np.uint8), np.ones((15, 15), np.uint8)) > 0) & ~(cv2.dilate(m.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0)
fv[hal] = ALTIN; sil, yol = AS.siluet(fv, m, Gs, As)
kontrol("davranis (dis bolge 15 px): & cevresindeki 7 px hale zemin ortancasina girmez (yol doku)", yol == "doku", yol)


# 3) Sentetik: uretim gibi cizim (alfa + yuzey, INTER_AREA, JPEG 4:4:4), beyaz + koyu zeminler
def ciz(olcek, bg, bozma=None, jpeg=95, pay=40, golge=0.0):
    h, w = int(round(AA.shape[0] * olcek)), int(round(AA.shape[1] * olcek))
    Gs, A = doku(w, h)
    A = np.pad(A, pay); Gs = np.pad(np.clip(Gs, 0, 1), ((pay, pay), (pay, pay), (0, 0)), mode="edge")
    Gs = AS.beklenen_doku(Gs, A)                   # cizim: maske disina (kalin kusurun tasan kenari) en yakin altin; yoksa kenar siyah cizilir
    m = A * 255 > 127; Ac = A.copy()
    if bozma == "kalin":
        Ac = cv2.dilate(Ac, np.ones((5, 5), np.uint8))
    elif bozma == "kirik":
        y0, y1 = np.where(m.any(1))[0][[0, -1]]; Ac[: y0 + int((y1 - y0) * 0.45)] = 0
    zem = np.ones(A.shape + (3,), np.float32) * (np.array(bg, np.float32) / 255)
    if golge:                                      # gri golge MODELI (sag alta 3 px kaymis, bulanik alfa; olcu degil, mekanizma)
        S = np.roll(np.roll(cv2.GaussianBlur(Ac, (0, 0), 2.0), 3, 0), 3, 1)[..., None] * golge
        zem = zem * (1 - S)
    img = Ac[..., None] * Gs + (1 - Ac[..., None]) * zem
    u8 = (np.clip(img, 0, 1) * 255).round().astype(np.uint8)
    if jpeg:
        b = io.BytesIO(); Image.fromarray(u8).save(b, "JPEG", quality=jpeg, subsampling=0); u8 = np.asarray(Image.open(b).convert("RGB"))
    G2, A2 = doku(w, h)
    return u8.astype(np.float32) / 255, m, np.pad(np.clip(G2, 0, 1), ((pay, pay), (pay, pay), (0, 0)), mode="edge"), np.pad(A2, pay)


ZEMIN = {"PURE_WHITE": (255, 255, 255), "DEEP_BLACK": (14, 14, 16), "MIDNIGHT_BLUE": (12, 22, 58), "siyah0": (0, 0, 0),
         "koyu_gri": (60, 60, 60), "koyu_lacivert": (20, 30, 90)}
for ad, bg in ZEMIN.items():
    for o in (0.30, 0.3635, 0.45):                 # 0.3635: kosu 48351660053 siparis.json amp_olcek (uzun mesaj)
        for boz in (None, "kalin", "kirik"):
            for golge in (0.0, 0.3):
                fv, m, Gs, As = ciz(o, bg, bozma=boz, golge=golge)
                sil, yol = AS.siluet(fv, m, Gs, As); io_ = iou(sil, m)
                ok = (io_ >= 0.90 and yol == "doku") if boz is None else io_ < 0.90
                kontrol(f"sentetik {ad} olcek {o} {boz or 'temiz'} golge {golge}: IoU {io_:.3f} {'>=' if boz is None else '<'} 0.90", ok,
                        f"{io_:.3f} {yol}")

# 4) Fail-closed
fv, m, Gs, As = ciz(0.3635, ZEMIN["PURE_WHITE"])
z0 = np.zeros_like(m); z0[60:62, 60:62] = True
sil, yol = AS.siluet(fv, z0, Gs, As)
kontrol("fail-closed: maske ici yok -> bos siluet (olculemedi)", yol == "olculemedi" and not sil.any(), yol)
sil, yol = AS.siluet(fv, m, np.ones_like(Gs), As)
kontrol("fail-closed: beklenen doku zeminle ayni renk (beyaz uzerine beyaz) -> bos siluet, IoU 0", yol == "olculemedi" and iou(sil, m) == 0.0, yol)
sil, yol = AS.siluet(fv[40:-40, 40:-40], np.ones(fv[40:-40, 40:-40].shape[:2], bool), Gs[40:-40, 40:-40], As[40:-40, 40:-40])
kontrol("fail-closed: zemin pikseli yok -> bos siluet", yol == "olculemedi" and not sil.any(), yol)
sil, yol = AS.siluet(fv, m, Gs, np.zeros_like(As))
kontrol("fail-closed: beklenen alfa bos -> bos siluet", yol == "olculemedi" and not sil.any(), yol)


# 5) Kod bagi: motor ve halka_yama f blogu ayni; esik 0.90 aynen; iou / Gs / As formulu ayni; TABAN SHA
def f_blogu(src):
    a = src.index("if '&' in s['tagline']:\n    sys.path.insert"); b = src.index("sonuc['f'] = f", a)
    return src[a:b]


fm, fy = f_blogu(MOTOR_KAPI), f_blogu(YAMA_KAPI)
kontrol("motor aed20f78 ve halka_yama siparis_kapi f blogu AYNI metin", fm == fy)
kontrol("f blogu amp_siluet.siluet(fv, m, Gs, As) cagirir", "sil, sil_yol = amp_siluet.siluet(fv, m, Gs, As)" in fm)
kontrol("f blogu Gs / As testtekiyle ayni", "As = cv2.resize(AA, (w, h), interpolation=cv2.INTER_AREA); Gs = cv2.resize(G_ * AA[..., None], (w, h), "
        "interpolation=cv2.INTER_AREA) / np.maximum(As, 1e-4)[..., None]" in fm)
kontrol("f blogu esik AYNEN: io >= 0.90 ve leke / dE00 kosullari degismedi",
        "PASS=bool(io >= 0.90 and kume <= int(0.5 * kal * kal) and de <= 1.0)" in fm)
kontrol("f blogu IoU formulu testtekiyle ayni", "io = float((sil & m).sum() / max((sil | m).sum(), 1))" in fm)
kontrol("f blogu eski formulu kullanmaz (eski_siluet cagrisi yok)", "eski_siluet" not in fm and "sari = fv" not in fm)
kontrol("amp_siluet PAY 0.5 (eski formuldeki etkin %50)", AS.PAY == 0.5)
kontrol("amp_siluet DIK 0.22 (10 Ara olcumu)", AS.DIK == 0.22)
taban = (KOK / "scripts/siparis_onizle/halka_yama/TABAN_aed20f78.sha256").read_text(encoding="utf-8")
kontrol("TABAN_aed20f78 siparis_kapi.py SHA = motor aed20f78 siparis_kapi.py",
        f"{hashlib.sha256(MOTOR_KAPI.encode('utf-8')).hexdigest()}  siparis_kapi.py" in taban)
kontrol("TABAN_aed20f78 amp_siluet.py SHA = motor aed20f78 amp_siluet.py (bulgu 5)",
        f"{hashlib.sha256(git_bayt('motor_gpt/amp_siluet.py')).hexdigest()}  amp_siluet.py" in taban)

print(f"\n{'FAIL' if HATA else 'PASS'}: {len(HATA)} FAIL")
sys.exit(1 if HATA else 0)
