"""& kapisi (f) beklenen goruntu kosulu testi (10 Ara 2026, #108 yeniden tasarim; Merkez karari). Ag kapali.
GERCEK kod: motor amp_beklenen.py (git REF nesnesi). Veri: testdata_amp_beklenen/BEK_*.npz = Actions tani 48437421820 gercek & kesitleri
(sahte isim; son sayfa + bindirme oncesi sayfa kesiti, +40 px cevre; A8 / G8 uretim alfasi ve yuzeyi; dk renk_olcum kaydirmasi).
  1) bilinen PASS: 3 gercek kesit (MB halka uzun, PW kisa, DB uzun) temiz PASS, kume 0
  2) bilinen FAIL: kayma 2 px, kalin 1 px, dis halka 2 px gumus, & %10 koyu, & silinmis, ic kenar 2 px gri -> her kesitte FAIL
  3) fail-closed: once sayfa yok / bozuk / boyut farkli, amp.json yok / bozuk, alfa yok, kaydirma yok / NaN, & sayisi ve konum
     tutmaz -> PASS=False ve 'hata' (sessiz PASS yok); once_yolu HALKA_DUZELT=1 -> .png, degilse .jpg (renk_uyum ile ayni)
  4) kod bagi: motor ve halka_yama siparis_kapi f blogu AYNI; beklenen kosul VE ile baglanir; ESIK 8; TABAN SHA
Kullanim: python test_amp_beklenen.py   (git: REF nesnesi gerekir)"""
import hashlib
import json
import os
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
KOK = Path(__file__).resolve().parents[2]; REF = "0121b844ef018c37d640a10fe3deb56a78af0197"
VERI = Path(__file__).resolve().parent / "testdata_amp_beklenen"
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
(TD / "amp_beklenen.py").write_bytes(git_bayt("motor_gpt/amp_beklenen.py"))
sys.path.insert(0, str(TD))
import amp_beklenen as AB  # noqa: E402


def kur(ad, d):
    """Gercek kesitten kapi girdileri: once sayfa (kayipsiz png), amp.json + npy, kaydirma, konum. Kesit = sayfa."""
    z = np.load(VERI / f"{ad}.npz"); d.mkdir(parents=True, exist_ok=True)
    ky, kx = (int(v) for v in z["kose"]); x, y = int(z["xy"][0]) - kx, int(z["xy"][1]) - ky; h, w = z["A8"].shape
    Image.fromarray(z["once"]).save(d / "once.png"); np.save(d / "a.npy", z["A8"]); np.save(d / "g.npy", z["G8"])
    json.dump([dict(x=x, y=y, alfa=str(d / "a.npy"), yuzey=str(d / "g.npy"))], open(d / "amp.json", "w"))
    return dict(P=z["son"].copy(), once=str(d / "once.png"), amp_json=str(d / "amp.json"), kaydirma={"amp1": z["dk"].tolist()},
                konum=[[x, y, h, w]], beklenen=1), z, (x, y, h, w)


def calis(g, **deg):
    a = dict(g, **deg)
    return AB.kapi(a["P"], a["once"], a["amp_json"], a["kaydirma"], a["konum"], a["beklenen"])


KESIT = ["BEK_MB_halka_uzun", "BEK_PW_kisa", "BEK_DB_uzun"]
for ad in KESIT:
    g, z, (x, y, h, w) = kur(ad, TD / ad)
    r = calis(g); q = r["ampler"][0]
    kontrol(f"1) temiz PASS: {ad} (kume ic {q.get('ic_kume')} dis {q.get('dis_kume')} sinir {q.get('sinir')}, p99 {q.get('ic_p99')}/{q.get('dis_p99')})",
            r["PASS"] and q.get("ic_kume") == 0 and q.get("dis_kume") == 0, json.dumps(r))
    S = g["P"]; A8 = z["A8"]; m = np.zeros(S.shape[:2], np.uint8); m[y:y + h, x:x + w] = A8
    acik = float(np.median(S[:10, :10])) > 127
    K = {}
    T = S.copy(); T[2:, 2:] = S[:-2, :-2]; K["kayma 2,2"] = T
    K["kalin 1 px"] = (cv2.erode if acik else cv2.dilate)(S, np.ones((3, 3), np.uint8))
    dto = cv2.distanceTransform((m < 13).astype(np.uint8), cv2.DIST_L2, 5)
    T = S.copy(); T[(m < 13) & (dto <= 2)] = (192, 192, 200); K["dis halka 2 px gumus"] = T
    T = S.astype(np.float32); ic = m > 127; T[ic] *= 0.9; K["& %10 koyu"] = np.clip(T, 0, 255).astype(np.uint8)
    T = S.copy(); sil = cv2.dilate((m > 0).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
    T[sil] = np.median(S[~cv2.dilate((m > 0).astype(np.uint8), np.ones((15, 15), np.uint8)).astype(bool)], 0); K["& silinmis"] = T
    dt = cv2.distanceTransform((m > 127).astype(np.uint8), cv2.DIST_L2, 5)
    T = S.copy(); T[(m > 127) & (dt <= 2)] = (128, 128, 128); K["ic kenar 2 px gri"] = T
    for k, Q in K.items():
        r = calis(g, P=Q); q = r["ampler"][0]
        kontrol(f"2) kusur FAIL: {ad} {k} (kume ic {q.get('ic_kume')} dis {q.get('dis_kume')} sinir {q.get('sinir')})", not r["PASS"], json.dumps(r))

# 3) fail-closed
g, z, _ = kur(KESIT[1], TD / "fc")
d = TD / "fc"


def fc(ad, r):
    kontrol(f"3) fail-closed: {ad}", r["PASS"] is False and any("hata" in a for a in r["ampler"]), json.dumps(r)[:300])


fc("once sayfa yok", calis(g, once=str(d / "yok.png")))
(d / "bozuk.png").write_bytes(open(d / "once.png", "rb").read()[:2000]); fc("once sayfa bozuk (kesik dosya)", calis(g, once=str(d / "bozuk.png")))
Image.fromarray(z["once"][:-4]).save(d / "kucuk.png"); fc("once sayfa boyutu son sayfadan farkli", calis(g, once=str(d / "kucuk.png")))
fc("amp.json yok", calis(g, amp_json=str(d / "yok.json")))
(d / "bozuk.json").write_text("[{", encoding="utf-8"); fc("amp.json bozuk", calis(g, amp_json=str(d / "bozuk.json")))
Q = json.load(open(d / "amp.json")); Q[0]["alfa"] = str(d / "yok.npy"); json.dump(Q, open(d / "a2.json", "w"))
fc("alfa dosyasi yok", calis(g, amp_json=str(d / "a2.json")))
fc("kaydirma yok", calis(g, kaydirma={}))
fc("kaydirma NaN", calis(g, kaydirma={"amp1": [float("nan"), 0, 0]}))
fc("& sayisi tutmaz (tagline 2, amp.json 1)", calis(g, beklenen=2))
k2 = [list(g["konum"][0])]; k2[0][0] += 3; fc("konum siparis.json ile tutmaz", calis(g, konum=k2))
os.environ.pop("HALKA_DUZELT", None); a = AB.once_yolu("/is", "C_D")
os.environ["HALKA_DUZELT"] = "1"; b = AB.once_yolu("/is", "C_D"); os.environ.pop("HALKA_DUZELT")
kontrol("3) once_yolu: bayrak yok .jpg, HALKA_DUZELT=1 .png (renk_uyum kaynagi ile ayni)",
        a == "/is/C_D/C_D_GPT_7200x10800.jpg" and b == "/is/C_D/C_D_GPT_7200x10800.png", f"{a} {b}")


# 4) kod bagi
def f_blogu(src):
    a = src.index("if '&' in s['tagline']:\n    sys.path.insert"); b = src.index("sonuc['f'] = f", a)
    return src[a:b]


MOTOR_KAPI = git_bayt("motor_gpt/siparis_kapi.py").decode("utf-8")
YAMA_KAPI = (KOK / "scripts/siparis_onizle/halka_yama/siparis_kapi.py").read_text(encoding="utf-8")
fm, fy = f_blogu(MOTOR_KAPI), f_blogu(YAMA_KAPI)
kontrol("4) motor ve halka_yama siparis_kapi f blogu AYNI metin", fm == fy)
kontrol("4) f blogu amp_beklenen.kapi cagirir ve PASS'e VE ile baglar",
        "f['beklenen_goruntu'] = amp_beklenen.kapi(P," in fm and "f['PASS'] = bool(f['PASS'] and f['beklenen_goruntu']['PASS'])" in fm)
kontrol("4) f blogu eski kosullar AYNEN (IoU 0.90, leke, dE00)", "PASS=bool(io >= 0.90 and kume <= int(0.5 * kal * kal) and de <= 1.0)" in fm)
kontrol("4) ESIK 8 dE, PAD 40", AB.ESIK == 8.0 and AB.PAD == 40)
kdb = git_bayt("motor_gpt/kapi_db_pw.py").decode("utf-8")
kontrol("4) kapi_db_pw: D siparis.json amp_kapi (renk sayfasinin bindirme oncesi .jpg, IS amp.json)",
        "amp_kapi=dict(once=f'{TB}/{c}/{c}_GPT_7200x10800.jpg', amp_json=f'{IS}/amp.json')" in kdb)
taban = (KOK / "scripts/siparis_onizle/halka_yama/TABAN_0121b844.sha256").read_text(encoding="utf-8")
for f in ("siparis_kapi.py", "amp_beklenen.py", "amp_siluet.py"):
    kontrol(f"4) TABAN_0121b844 {f} SHA = motor {REF[:8]}", f"{hashlib.sha256(git_bayt('motor_gpt/' + f)).hexdigest()}  {f}" in taban)

print(f"\n{'FAIL' if HATA else 'PASS'}: {len(HATA)} FAIL")
sys.exit(1 if HATA else 0)
