"""& kapisi (f) beklenen goruntu kosulu testi (10 Ara 2026, #108 yeniden tasarim; Merkez karari). Ag kapali.
GERCEK kod: motor amp_beklenen.py (git REF nesnesi). Veri: testdata_amp_beklenen/BEK_*.npz = Actions tani 48437421820 gercek & kesitleri
(sahte isim; son sayfa + bindirme oncesi sayfa kesiti, +40 px cevre; A8 / G8 uretim alfasi ve yuzeyi; dk renk_olcum kaydirmasi).
  1) bilinen PASS: 3 gercek kesit (MB halka uzun, PW kisa, DB uzun) temiz PASS, kume 0
  2) bilinen FAIL: kayma 2 px, kalin 1 px, dis halka 2 px gumus, & %10 koyu, & silinmis, ic kenar 2 px gri -> her kesitte FAIL
  3) fail-closed: once sayfa yok / bozuk / boyut farkli, amp.json yok / bozuk, alfa yok, kaydirma yok / NaN, & sayisi ve konum
     tutmaz -> PASS=False ve 'hata' (sessiz PASS yok); once_yolu HALKA_DUZELT=1 -> .png, degilse .jpg (renk_uyum ile ayni)
  4) kod bagi: motor ve halka_yama siparis_kapi f blogu AYNI; beklenen kosul VE ile baglanir; ESIK 8; TABAN SHA
  5) 10 Ara aksam (#108 4. tur, Merkez): sikilastirmalar (yaygin fark, dusuk esik kumesi, dis halka 12 px, tagline kaydirmasi) ve mutasyon
     yakalayan kusurlar: bulanik sigma 0.4 / 0.5, kismi b+6 (&'in %30'u), daire silinme 49 px (altta once), dis halka 3-4 / 5-7 / 10-12 px,
     dusuk esik sinirinin 1.3 kati kume, 8-bagli (satranc) kume, kenar bandi (0.5 <= alfa < 0.9) dE ~3.5, iki & (farkli kaydirma),
     tagline kaydirmasi modellenmis PASS / modellenmemis FAIL / alfa verilmemis FAIL; renk_uyum formul bagi (metin);
     siparis_kapi f blogu uctan uca (& iceren tagline): dogru once PASS, once = son sayfa FAIL.
     Mutasyon turu ekleri: dis halka tam 12 px (kare, alfa > 0 sinirindan; a8 > 127 olcumu kacirir), yumusak tagline alfasi (rampa;
     0.003 < a < 0.5 pikselleri atlanirsa FAIL); tagline beklenen goruntusu testin kendi renk_uyum kopyasiyla (tag_kay) kurulur.
     5f) ESIK 8 kumesi ESIK 4 kumesince kapsanir: tum sonuclarda ESIK 8 FAIL iken ESIK 4 PASS yok (ESIK 8 kosulu tek basina yakalamaz).
  5e2) #108 5. tur: ISIMSIZ siparis (isim_duzen, HALKA_DUZELT=1): GERCEK siparis_kapi basi z'yi dict yapar (uctan uca degil: yalniz bas + f blogu); f blogu cokmez, temiz PASS;
     tagline alfasi yoksa FAIL (fail-closed); eski '.files' satiri dict'te coker (bilinen FAIL).
  5. tur mutasyon ekleri: sinir / sinir4 testte kal^2'den bagimsiz hesaplanir (kare kume boyu da); dis bolge alfa > 0 / > 127 farki kusuru.
  6) sinir testleri: yaygin %0.45 PASS / %0.55 FAIL (L-3.6), %0.8 L-2.2 PASS (YAYGIN_ESIK 3); ic esik bant 0.5-0.7 ve 0.5-0.58 FAIL / 0.3-0.5 ve 0.42-0.5 PASS (L-3.4), 0.1-0.5 L-6 FAIL (dis bolge ust siniri Aa < 0.5);
     beklenen sigma 0.5 (sentetik sigma 0.5 p99 <= 1, 0.45 / 0.55 dis p99 > 1.2); tagline tx / ty negatif ve pozitif (tasan alfa) PASS,
     eksen degisimi ve 1 px kayma FAIL; 6d2 duz alfa: ilk sutun / satir kaydirilmamis sayfa FAIL; 6g ESIK_DUSUK 4 davranisi (D 4-5 kare kume FAIL); q100 yeniden kodlama PASS (pay >= 3 kat); q100 kodlama bagi kaynaktan (6f). DUSUK_PAY 0.125.
  #108 takip: 3) alfa bos / ic bolge bos / yuzey boyutu kendi mesajiyla FAIL (cokme yok).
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
KOK = Path(__file__).resolve().parents[2]; REF = "aed20f78e8335a1bcb150e44903c2e2b94cf59bf"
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


TUM = []                                                            # her kapi sonucu (5f gereksizlik kontrolu)


def calis(g, **deg):
    a = dict(g, **deg)
    r = AB.kapi(a["P"], a["once"], a["amp_json"], a["kaydirma"], a["konum"], a["beklenen"], tagline=a.get("tagline")); TUM.append(r)
    return r


def lab_kay(Q, mask, d):
    L = cv2.cvtColor(Q.astype(np.float32) / 255, cv2.COLOR_RGB2Lab); L[mask] += np.asarray(d, np.float32)
    return np.clip(np.round(cv2.cvtColor(L, cv2.COLOR_Lab2RGB) * 255), 0, 255).astype(np.uint8)


def tag_kay(O, ta, d):
    """renk_uyum tagline adimi, testin kendi kopyasi (motor tagline_kaydir fonksiyonundan BAGIMSIZ; sayfa = tagline kutusu, konum 0, 0):
    a = alfa / 255, sec = a > 0.003, Lab(sec) += d * a."""
    R = O.astype(np.float32).copy(); a = ta.astype(np.float32) / 255; sec = a > 0.003
    L = cv2.cvtColor((R[sec].reshape(-1, 1, 3) / 255).astype(np.float32), cv2.COLOR_RGB2Lab).reshape(-1, 3) + np.asarray(d, np.float32)[None, :] * a[sec][:, None]
    R[sec] = np.clip(cv2.cvtColor(L.reshape(-1, 1, 3).astype(np.float32), cv2.COLOR_Lab2RGB).reshape(-1, 3) * 255, 0, 255)
    return R


def q100(S):
    """Son ana kopya yazimi (siparis_uret / renk_uyum: quality=100, subsampling=0) ile ayni JPEG q100 4:4:4 yeniden kodlama (kodlama bagi, 6e)."""
    import io
    b_ = io.BytesIO(); Image.fromarray(S).save(b_, "JPEG", quality=100, subsampling=0); return np.asarray(Image.open(io.BytesIO(b_.getvalue())).convert("RGB"))


def bindir_sg(O, A8, G8, dk, x, y, sg):
    """bindir ile ayni, alfa sigmasi sg (6c: beklenen sigma 0.5 ayirt edilir)."""
    h, w = A8.shape; R = O.astype(np.float32).copy()
    GL = cv2.cvtColor(G8.astype(np.float32) / 255, cv2.COLOR_RGB2Lab) + np.asarray(dk, np.float32)
    Gn = np.clip(cv2.cvtColor(GL, cv2.COLOR_Lab2RGB), 0, 1) * 255; Aa = cv2.GaussianBlur(A8.astype(np.float32) / 255, (0, 0), sg)[..., None]
    R[y:y + h, x:x + w] = Gn * Aa + R[y:y + h, x:x + w] * (1 - Aa); return R


def bindir(O, A8, G8, dk, x, y):
    """renk_uyum & bindirmesi (amp_beklenen ile ayni formul): Gn * Aa + O * (1 - Aa); O float."""
    h, w = A8.shape; R = O.astype(np.float32).copy()
    GL = cv2.cvtColor(G8.astype(np.float32) / 255, cv2.COLOR_RGB2Lab) + np.asarray(dk, np.float32)
    Gn = np.clip(cv2.cvtColor(GL, cv2.COLOR_Lab2RGB), 0, 1) * 255; Aa = cv2.GaussianBlur(A8.astype(np.float32) / 255, (0, 0), 0.5)[..., None]
    R[y:y + h, x:x + w] = Gn * Aa + R[y:y + h, x:x + w] * (1 - Aa); return R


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


def fc_mesaj(ad, deg, parca):
    """#108 takip DUSUK-1 / 2: belirli sart kendi mesajiyla FAIL (sart kaldirilirsa baska hata ya da cokme -> bu kontrol FAIL)."""
    try:
        r = calis(g, **deg); hata_ = " | ".join(a.get("hata", "") for a in r["ampler"])
    except Exception as e:                                          # noqa: BLE001  cokme = fail-closed degil
        r, hata_ = {"PASS": None}, f"COKTU {type(e).__name__}: {e}"
    kontrol(f"3) fail-closed: {ad} -> FAIL, hata '{parca}' ({hata_[:120]})", r["PASS"] is False and parca in hata_, hata_)


Qj = json.load(open(d / "amp.json")); A8_ = np.load(Qj[0]["alfa"]); G8_ = np.load(Qj[0]["yuzey"])
np.save(d / "a_bos.npy", np.minimum(A8_, 120).astype(np.uint8)); Qj[0]["alfa"] = str(d / "a_bos.npy"); json.dump(Qj, open(d / "a_bos.json", "w"))
fc_mesaj("alfa > 127 pikseli yok (alfa en cok 120)", dict(amp_json=str(d / "a_bos.json")), "alfa bos")
A8t = np.zeros_like(A8_); A8t[A8_.shape[0] // 2, A8_.shape[1] // 2] = 140; np.save(d / "a_tek.npy", A8t)   # Aa en cok ~0.35: ic bolge bos
Qj[0]["alfa"] = str(d / "a_tek.npy"); json.dump(Qj, open(d / "a_tek.json", "w"))
fc_mesaj("ic bolge bos (alfa tek piksel 140; percentile bos dizide cokmemeli)", dict(amp_json=str(d / "a_tek.json")), "olcum bolgesi bos")
Qj = json.load(open(d / "amp.json")); np.save(d / "g_kisa.npy", G8_[:-1]); Qj[0]["yuzey"] = str(d / "g_kisa.npy"); json.dump(Qj, open(d / "g_kisa.json", "w"))
fc_mesaj("yuzey boyutu alfadan farkli (1 satir eksik)", dict(amp_json=str(d / "g_kisa.json")), "yuzey")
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
kontrol("4) 5. tur sabitleri: DUSUK_PAY 0.125 (sikilastirma), ESIK_DUSUK 4, YAYGIN 3 / %0.5, DIS_PX 12",
        AB.DUSUK_PAY == 0.125 and AB.ESIK_DUSUK == 4.0 and AB.YAYGIN_ESIK == 3.0 and AB.YAYGIN_ORAN == 0.005 and AB.DIS_PX == 12,
        f"{AB.DUSUK_PAY} {AB.ESIK_DUSUK} {AB.YAYGIN_ESIK} {AB.YAYGIN_ORAN} {AB.DIS_PX}")
kdb = git_bayt("motor_gpt/kapi_db_pw.py").decode("utf-8")
kontrol("4) kapi_db_pw: D siparis.json amp_kapi (renk sayfasinin bindirme oncesi .jpg, IS amp.json)",
        "amp_kapi=dict(once=f'{TB}/{c}/{c}_GPT_7200x10800.jpg', amp_json=f'{IS}/amp.json')" in kdb)
taban = (KOK / "scripts/siparis_onizle/halka_yama/TABAN_aed20f78.sha256").read_text(encoding="utf-8")
for f in ("siparis_kapi.py", "amp_beklenen.py", "amp_siluet.py"):
    kontrol(f"4) TABAN_aed20f78 {f} SHA = motor {REF[:8]}", f"{hashlib.sha256(git_bayt('motor_gpt/' + f)).hexdigest()}  {f}" in taban)

# 5) 10 Ara aksam sikilastirmalari ve mutasyon yakalayan kusurlar
for ad in KESIT:
    g, z, (x, y, h, w) = kur(ad, TD / ("5_" + ad))
    S = g["P"]; A8 = z["A8"]; m = np.zeros(S.shape[:2], np.uint8); m[y:y + h, x:x + w] = A8
    r0 = calis(g); q0 = r0["ampler"][0]
    kontrol(f"5) temiz PASS ve yeni olcutler payli: {ad} (dusuk kume ic {q0.get('ic_kume4')} dis {q0.get('dis_kume4')} / {q0.get('sinir4')}, "
            f"yaygin {q0.get('yaygin')} / {q0.get('yaygin_sinir')})",
            r0["PASS"] and q0.get("ic_kume4", 99) <= 3 and q0.get("dis_kume4", 99) <= 3 and q0.get("yaygin", 1) <= 0.001, json.dumps(r0))
    ic = m > 127; a0 = m > 0; dto = cv2.distanceTransform((~a0).astype(np.uint8), cv2.DIST_L2, 5); dti = cv2.distanceTransform(ic.astype(np.uint8), cv2.DIST_L2, 5)
    AaP = np.zeros(S.shape[:2], np.float32); AaP[y:y + h, x:x + w] = cv2.GaussianBlur(A8.astype(np.float32) / 255, (0, 0), 0.5)
    py, px = np.unravel_index(np.argmax(dti), dti.shape); YY, XX = np.ogrid[:S.shape[0], :S.shape[1]]
    K = {}
    for sg in (0.4, 0.5):
        K[f"bulanik sigma {sg}"] = np.clip(np.round(cv2.GaussianBlur(S.astype(np.float32), (0, 0), sg)), 0, 255).astype(np.uint8)
    xs = np.sort(np.nonzero(ic)[1]); K["kismi b+6 (&'in %30'u)"] = lab_kay(S, ic & (np.arange(S.shape[1])[None, :] <= xs[int(0.3 * len(xs))]), (0, 0, 6))
    disk = (YY - py) ** 2 + (XX - px) ** 2 <= 49 / np.pi; T = S.copy(); T[disk] = z["once"][disk]; K["daire silinme 49 px (altta once)"] = T
    for r_a, r_b, c_ in ((3, 4, (0, 0, 0)), (5, 7, (0, 0, 0)), (10, 12, (192, 192, 200))):
        T = S.copy(); T[(~a0) & (dto > r_a) & (dto <= r_b)] = c_; K[f"dis halka {r_a}-{r_b} px"] = T
    k12 = (cv2.dilate(a0.astype(np.uint8), np.ones((25, 25), np.uint8)) > 0) & ~(cv2.dilate(a0.astype(np.uint8), np.ones((23, 23), np.uint8)) > 0)
    T = S.copy(); T[k12] = (0, 0, 0); K[f"dis halka tam 12 px kare (alfa > 0 sinirindan; {int(k12.sum())} px)"] = T   # a8 > 0 yerine > 127 olcerse kacar
    mA = A8 > 127; kal_t = float(np.median(cv2.distanceTransform(mA.astype(np.uint8), cv2.DIST_L2, 5)[mA])) * 2   # sinirlar testte bagimsiz hesaplanir
    s4 = int(0.125 * kal_t * kal_t); n_ = int(np.ceil(np.sqrt(1.4 * s4)))      # dusuk esik sinirinin ~1.4 kati kare kume, D ~6 (4 ile 8 arasi: L -6)
    kontrol(f"5) sinirlar spesifikasyonla ayni: {ad} sinir4 {q0.get('sinir4')} = int(0.125 kal^2) {s4}, sinir {q0.get('sinir')} = int(0.5 kal^2) {int(0.5 * kal_t * kal_t)}",
            q0.get("sinir4") == s4 and q0.get("sinir") == int(0.5 * kal_t * kal_t), json.dumps(q0))
    oz_ = (cv2.dilate(a0.astype(np.uint8), np.ones((25, 25), np.uint8)) > 0) & ~(cv2.dilate(ic.astype(np.uint8), np.ones((25, 25), np.uint8)) > 0)
    T = S.copy(); T[oz_] = (0, 0, 0); K[f"dis bolge alfa > 0 ile alfa > 127 genislemesi arasi ({int(oz_.sum())} px; dis bolge a8 > 127'den olculurse kacar)"] = T
    kare = (YY >= py - n_ // 2) & (YY < py - n_ // 2 + n_) & (XX >= px - n_ // 2) & (XX < px - n_ // 2 + n_) & ic
    K[f"kare kume ~1.4 x dusuk sinir ({int(kare.sum())} px, sinir4 {s4}) L-6"] = lab_kay(S, kare, (-6, 0, 0))
    bant = (AaP >= 0.5) & (AaP < 0.9)
    K[f"kenar bandi 0.5<=alfa<0.9 b+3.5 ({int(bant.sum())} px)"] = lab_kay(S, bant, (0, 0, 3.5))
    for k, Q in K.items():
        r = calis(g, P=Q); q = r["ampler"][0]
        kontrol(f"5) kusur FAIL: {ad} {k} (ic {q.get('ic_kume')}/{q.get('sinir')}, dusuk ic {q.get('ic_kume4')} dis {q.get('dis_kume4')}/{q.get('sinir4')}, yaygin {q.get('yaygin')})",
                not r["PASS"], json.dumps(r))
    if ad == "BEK_PW_kisa":                                        # 8-bagli kume (satranc 9x9): yaygin sinirinin altinda, yalniz 8-baglantiyla tek kume
        sat = (np.abs(YY - py) <= 4) & (np.abs(XX - px) <= 4) & (((YY + XX) % 2) == 0)
        T = S.copy(); T[sat] = (0, 0, 0); r = calis(g, P=T); q = r["ampler"][0]
        kontrol(f"5) 8-bagli satranc kume ({int(sat.sum())} px > sinir4 {q.get('sinir4')}; yaygin {q.get('yaygin')} <= {AB.YAYGIN_ORAN}) FAIL (4-bagli olsaydi PASS)",
                not r["PASS"] and q.get("yaygin", 1) <= AB.YAYGIN_ORAN and q.get("ic_kume", 0) > q.get("sinir4", 0), json.dumps(r))

# 5b) iki & (farkli kaydirma): kaydirma amp<i> her & icin kendi anahtarindan okunur
g, z, (x, y, h, w) = kur(KESIT[2], TD / "iki")
O = z["once"]; dk1 = z["dk"].astype(np.float32); dk2 = dk1 + np.array([0, 0, 6], np.float32)
O2 = np.concatenate([O, O], 1); x2 = x + O.shape[1]
S2 = bindir(bindir(O2, z["A8"], z["G8"], dk1, x, y), z["A8"], z["G8"], dk2, x2, y)
S2 = np.clip(np.round(S2), 0, 255).astype(np.uint8); d2 = TD / "iki2"; d2.mkdir()
Image.fromarray(O2).save(d2 / "once.png"); np.save(d2 / "a.npy", z["A8"]); np.save(d2 / "g.npy", z["G8"])
json.dump([dict(x=x, y=y, alfa=str(d2 / "a.npy"), yuzey=str(d2 / "g.npy")), dict(x=x2, y=y, alfa=str(d2 / "a.npy"), yuzey=str(d2 / "g.npy"))], open(d2 / "amp.json", "w"))
g2 = dict(P=S2, once=str(d2 / "once.png"), amp_json=str(d2 / "amp.json"), kaydirma={"amp1": dk1.tolist(), "amp2": dk2.tolist()},
          konum=[[x, y, h, w], [x2, y, h, w]], beklenen=2)
r = calis(g2); kontrol(f"5b) iki & farkli kaydirma temiz PASS ({[(q.get('ic_kume4'), q.get('yaygin')) for q in r['ampler']]})", r["PASS"], json.dumps(r)[:400])
r = calis(g2, kaydirma={"amp1": dk1.tolist(), "amp2": dk1.tolist()})
kontrol(f"5b) ikinci & yanlis kaydirmayla (amp1'inki) FAIL ({[(q.get('ic_kume4'), q.get('yaygin')) for q in r['ampler']]})", not r["PASS"] and r["ampler"][0]["PASS"], json.dumps(r)[:400])

# 5c) tagline kaydirmasi: renk_uyum tagline ogesini & bindirmesinden ONCE kaydirir (alfa & glifini ve cevresini kapsar)
g, z, (x, y, h, w) = kur(KESIT[1], TD / "tag")
O = z["once"].astype(np.float32); H_, W_ = O.shape[:2]
ta = np.zeros((H_, W_), np.uint8); ta[max(0, y - 20):y + h + 20, max(0, x - 30):x + w + 30] = 255   # tagline alfasi: &'i ve 12 px dis bandi kapsar
ta = cv2.GaussianBlur(ta, (0, 0), 2); dtg = np.array([3.0, 1.0, 7.0], np.float32)
St = bindir(tag_kay(O, ta, dtg), z["A8"], z["G8"], z["dk"], x, y)
St = np.clip(np.round(St), 0, 255).astype(np.uint8)
kay_t = {"amp1": z["dk"].tolist(), "tagline": dtg.tolist()}
r = calis(g, P=St, kaydirma=kay_t, tagline=(ta, 0, 0))
kontrol(f"5c) tagline kaydirmasi modellenmis: temiz PASS ({[(q.get('dis_kume4'), q.get('yaygin')) for q in r['ampler']]})", r["PASS"], json.dumps(r)[:400])
r = calis(g, P=St)
kontrol(f"5c) tagline kaydirmasi modellenmeseydi FAIL (kanit: & cevresi dE {np.linalg.norm(dtg):.1f}) ({[(q.get('dis_kume4'), q.get('dis_kume')) for q in r['ampler']]})",
        not r["PASS"], json.dumps(r)[:400])
r = calis(g, P=St, kaydirma=kay_t)
kontrol("5c) kaydirmada tagline var, tagline alfasi verilmedi -> FAIL ve hata", r["PASS"] is False and any("hata" in q for q in r["ampler"]), json.dumps(r)[:300])
# 5c2) yumusak tagline alfasi (&'in ustunde soldan saga 0 -> 255 rampa): 0.003 < a < 0.5 pikselleri de kaydirilir (renk_uyum sec = a > 0.003)
ta2 = np.zeros((H_, W_), np.uint8); XX2 = np.arange(W_)[None, :].repeat(H_, 0).astype(np.float32)
ta2[:] = np.clip((XX2 - (x - 12)) / (w + 24) * 255, 0, 255).astype(np.uint8); dtg2 = np.array([4.0, 2.0, 12.0], np.float32)
St2 = np.clip(np.round(bindir(tag_kay(O, ta2, dtg2), z["A8"], z["G8"], z["dk"], x, y)), 0, 255).astype(np.uint8)
r = calis(g, P=St2, kaydirma={"amp1": z["dk"].tolist(), "tagline": dtg2.tolist()}, tagline=(ta2, 0, 0))
kontrol(f"5c2) yumusak tagline alfasi (rampa) modellenmis: temiz PASS ({[(q.get('ic_kume4'), q.get('dis_kume4'), q.get('yaygin')) for q in r['ampler']]})", r["PASS"], json.dumps(r)[:400])
St3 = np.clip(np.round(bindir(tag_kay(O, np.where(ta2 > 127, ta2, 0).astype(np.uint8), dtg2), z["A8"], z["G8"], z["dk"], x, y)), 0, 255).astype(np.uint8)
r = calis(g, P=St3, kaydirma={"amp1": z["dk"].tolist(), "tagline": dtg2.tolist()}, tagline=(ta2, 0, 0))
kontrol(f"5c2) tagline yalniz a > 0.5'te kaydirilmis (0.003-0.5 bandi atlanmis) -> FAIL ({[(q.get('ic_kume4'), q.get('dis_kume4'), q.get('yaygin')) for q in r['ampler']]})", not r["PASS"], json.dumps(r)[:400])

# 5d) renk_uyum formul bagi (renk_uyum degisirse kirilir)
RU = git_bayt("motor_gpt/renk_uyum.py").decode("utf-8")
bag = ["    a = z[ad].astype(np.float32) / 255", "reg = P[y:y + h, x:x + w]; sec = a > 0.003",
       "L = lab(reg[sec]) + d[None, :] * a[sec][:, None]",
       "GL = cv2.cvtColor(G8.astype(np.float32) / 255, cv2.COLOR_RGB2Lab); dk = Lana - np.median(GL[icm], 0); GL += dk",
       "Gn = np.clip(cv2.cvtColor(GL, cv2.COLOR_Lab2RGB), 0, 1) * 255",
       "Aa = cv2.GaussianBlur(A8.astype(np.float32) / 255, (0, 0), 0.5)[..., None]",
       "reg = P[y:y + h, x:x + w]; P[y:y + h, x:x + w] = Gn * Aa + reg * (1 - Aa)", "kay[f'amp{i}'] = np.round(dk, 2).tolist()",
       "OGELER = ('kucuk1', 'kucuk2', 'sonsuz', 'isim1', 'isim2', 'tagline', 'cember')", "src = f'{TB}/{c}/{c}_GPT_7200x10800.jpg'"]
eksik = [b_ for b_ in bag if b_ not in RU]
sira = RU.index("for ad in OGELER:") < RU.index("if os.environ.get('AMP_JSON'):")
kontrol(f"5d) renk_uyum formulu amp_beklenen ile ayni (tagline Lab += d * a, a > 0.003; & Lab + dk, Aa sigma 0.5; tagline & bindirmesinden once) eksik {eksik}",
        not eksik and sira, eksik)
AB_SRC = git_bayt("motor_gpt/amp_beklenen.py").decode("utf-8")
kontrol("5d) amp_beklenen ayni formulu kullanir", all(t_ in AB_SRC for t_ in ("sec = a > 0.003", "+ np.asarray(d, np.float32)[None, :] * a[sec][:, None]",
        "GL = cv2.cvtColor(G8 / 255, cv2.COLOR_RGB2Lab) + dk", "Aa = cv2.GaussianBlur(A8.astype(np.float32) / 255, (0, 0), 0.5)[..., None]",
        "E[oy:oy + h, ox:ox + w] = Gn * Aa + E[oy:oy + h, ox:ox + w] * (1 - Aa)")))
kontrol("5d) amp_beklenen'de assert yok (python -O ile de FAIL dali calisir)", "\n        assert " not in AB_SRC and "\n            assert " not in AB_SRC)

# 5e) siparis_kapi f blogu uctan uca (& iceren tagline); 'once' son sayfaya cevrilirse FAIL
g, z, (x, y, h, w) = kur(KESIT[1], TD / "uc")
B_ = TD / "uc_B"; (B_ / "amp").mkdir(parents=True)
for f_ in ("AMP_YUZEY.png", "AMP_ALFA.png"):
    (B_ / "amp" / f_).write_bytes(git_bayt("motor_gpt/amp/" + f_))
(TD / "amp_siluet.py").write_bytes(git_bayt("motor_gpt/amp_siluet.py"))
Pson = g["P"]; Image.fromarray(Pson).save(TD / "uc" / "son.png")
ta0 = np.zeros((8, 8), np.uint8); np.savez(TD / "uc" / "alfa.npz", tagline=ta0)
icm = cv2.erode((z["A8"] > 242).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
La_ = np.median(cv2.cvtColor(Pson[y:y + h, x:x + w].astype(np.float32) / 255, cv2.COLOR_RGB2Lab)[icm], 0)
ns0 = {}; exec("import numpy as np\n" + RU[RU.index("def de00"):RU.index("lab = lambda")], ns0)
FB = f_blogu(YAMA_KAPI) + "sonuc['f'] = f\n"


S_UC = dict(tagline="LOVE & LIGHT", amp=dict(konum=g["konum"]), renk=dict(kaydirma=dict(g["kaydirma"], tagline=[0.0, 0.0, 0.0])),
            amp_kapi=dict(once=g["once"], amp_json=g["amp_json"]))


def f_kos(kod, on_kod=None, IS_=None):
    """on_kod None: f blogu ns'deki z (NpzFile) ile; on_kod verilirse once GERCEK siparis_kapi basi (siparis.json, alfa.npz, isim_duzen) kosar."""
    ns = dict(np=np, cv2=cv2, Image=Image, os=os, sys=sys, json=json, P=Pson, IS=str(IS_ or TD / "uc"), c="C_D", B=str(B_) + "/", A8b=z["A8"], La=La_,
              de00=ns0["de00"], z=np.load(TD / "uc" / "alfa.npz"), K={"tagline": (0, 0)}, sonuc={}, s=S_UC, __file__=str(TD / "siparis_kapi.py"))
    if on_kod is not None:
        exec(compile(on_kod, "siparis_kapi_basi", "exec"), ns)
    exec(compile(kod, "siparis_kapi_f_blogu", "exec"), ns); return ns["sonuc"]["f"]


rf = f_kos(FB)
kontrol(f"5e) siparis_kapi f blogu uctan uca (& tagline): temiz PASS (iou {rf['ampler'][0].get('iou')}, beklenen {rf['beklenen_goruntu']['PASS']})", rf["PASS"], json.dumps(rf, default=str)[:400])
alt = "ak_.get('once') or amp_beklenen.once_yolu(IS, c)"
kontrol("5e) f blogu once'yi amp_kapi / once_yolu'ndan okur", FB.count(alt) == 1)
rf2 = f_kos(FB.replace(alt, repr(str(TD / "uc" / "son.png"))))
kontrol(f"5e) mutasyon: once = son sayfa -> f FAIL ({[(q.get('ic_kume4'), q.get('dis_kume4'), q.get('yaygin')) for q in rf2['beklenen_goruntu']['ampler']]})",
        rf2["PASS"] is False, json.dumps(rf2, default=str)[:400])

# 5e2) ISIMSIZ siparis (isim_duzen A / B, HALKA_DUZELT=1): siparis_kapi basi z'yi dict yapar (z = dict(z)); f blogu dict'te cokmemeli
#      (#108 5. tur YUKSEK-1: 'tagline' in z.files -> AttributeError, KAPI.json yazilmiyordu). KAPSAM (uctan uca DEGIL): siparis_kapi.py'nin
#      yalniz iki parcasi kosar: basi (siparis.json okuma, alfa.npz + alfa_tam.npz, isim_duzen dict donusumu) ve f blogu, ayni exec'te,
#      P = son sayfa (int16). Oteki bloklar, KAPI.json yazimi ve betigin komut satiri kosmaz (#108 takip DUSUK-3).
bas_a = YAMA_KAPI.index("s = json.load(open(f'{IS}/siparis.json'))"); bas_b = YAMA_KAPI.index("def kutu(", bas_a)
BAS = YAMA_KAPI[bas_a:bas_b]
kontrol("5e2) siparis_kapi basi isim_duzen'de z'yi dict yapar (test bu yolu kosar)", "z = dict(z); z['isim1'], z['isim2'] = zt_['isim1'], zt_['isim2']" in BAS)
UC2 = TD / "uc_isimsiz"; UC2.mkdir()
json.dump(dict(S_UC, cift="C_D", isim_duzen="A"), open(UC2 / "siparis.json", "w"))
Image.fromarray(Pson).save(UC2 / "AstroLoveArt_C_D.jpg", format="PNG")          # kayipsiz (Image.open icerikten tanir)
np.savez(UC2 / "C_D_alfa.npz", tagline=ta0, _konum=np.array([[0, 0]]), _ad=np.array(["tagline"]))
np.savez(UC2 / "C_D_alfa_tam.npz", isim1=ta0, isim2=ta0, tagline=ta0, _konum=np.array([[0, 0], [0, 0], [0, 0]]), _ad=np.array(["isim1", "isim2", "tagline"]))
os.environ["HALKA_DUZELT"] = "1"
try:
    rd = f_kos(FB, BAS, UC2); hata_ = None
except Exception as e_:                                             # noqa: BLE001
    rd, hata_ = None, f"{type(e_).__name__}: {e_}"
kontrol(f"5e2) isimsiz siparis (z dict; siparis_kapi basi + f blogu): f blogu cokmez, temiz PASS, tagline alfasi verildi ({hata_ or rd['beklenen_goruntu']['PASS']})",
        hata_ is None and rd["PASS"] and rd["beklenen_goruntu"]["PASS"], json.dumps(rd, default=str)[:300] if rd else hata_)
np.savez(UC2 / "C_D_alfa.npz", digeri=ta0, _konum=np.array([[0, 0]]), _ad=np.array(["tagline"]))   # tagline alfasi YOK (K'da var)
try:
    rd = f_kos(FB, BAS, UC2); hata_ = None
except Exception as e_:                                             # noqa: BLE001
    rd, hata_ = None, f"{type(e_).__name__}: {e_}"
kontrol("5e2) isimsiz siparis, alfa.npz'de tagline yok: cokmez, FAIL ve hata (fail-closed)",
        hata_ is None and rd["PASS"] is False and any("hata" in q for q in rd["beklenen_goruntu"]["ampler"]), json.dumps(rd, default=str)[:300] if rd else hata_)
np.savez(UC2 / "C_D_alfa.npz", tagline=ta0, _konum=np.array([[0, 0]]), _ad=np.array(["tagline"]))
mut_ = "'tagline' in K and 'tagline' in z else None"
try:
    f_kos(FB.replace(mut_, "'tagline' in K and 'tagline' in z.files else None"), BAS, UC2); hata_ = None
except AttributeError as e_:
    hata_ = str(e_)
kontrol(f"5e2) mutasyon: eski '.files' satiri dict z'de coker (bu test o hatayi yakalar: {hata_})", FB.count(mut_) == 1 and hata_ is not None)
os.environ.pop("HALKA_DUZELT", None)

# 6) sinir testleri (#108 5. tur DUSUK-2; incelemede 9 mutasyon kaciyordu): YAYGIN_ORAN / YAYGIN_ESIK, ic esik (Aa >= 0.5), beklenen sigma 0.5,
#    tagline tx / ty ve negatif konum; q100 kodlama bagimliligi (DUSUK-3)
for ad in KESIT:
    g, z, (x, y, h, w) = kur(ad, TD / ("6_" + ad)); S = g["P"]
    AaP = np.zeros(S.shape[:2], np.float32); AaP[y:y + h, x:x + w] = cv2.GaussianBlur(z["A8"].astype(np.float32) / 255, (0, 0), 0.5)
    ic6 = AaP >= 0.5; nic = int(ic6.sum()); izg = np.zeros_like(ic6); izg[::3, ::3] = True; ad6 = np.argwhere(ic6 & izg)   # 3 px izgara: 8-bagsiz tek pikseller

    def seyrek(oran, dL):
        n = int(np.ceil(oran * nic)); mm = np.zeros_like(ic6); sec_ = ad6[np.linspace(0, len(ad6) - 1, n).astype(int)]; mm[sec_[:, 0], sec_[:, 1]] = True
        return lab_kay(S, mm, (dL, 0, 0))
    for oran, dL, bek in ((0.0045, -3.6, True), (0.0055, -3.6, False), (0.008, -2.2, True)):
        r = calis(g, P=seyrek(oran, dL)); q = r["ampler"][0]
        kontrol(f"6a) yaygin sinir: {ad} seyrek tek piksel %{oran * 100:.2f} L{dL} -> {'PASS' if bek else 'FAIL'} (yaygin {q.get('yaygin')} / {AB.YAYGIN_ORAN}; "
                f"dusuk kume ic {q.get('ic_kume4')} dis {q.get('dis_kume4')} / {q.get('sinir4')})",
                r["PASS"] is bek and q.get("ic_kume4", 99) <= q.get("sinir4", 0) and q.get("dis_kume4", 99) <= q.get("sinir4", 0)
                and (abs(q.get("yaygin", 0) - oran) < 0.0003 if dL == -3.6 else q.get("yaygin", 1) < AB.YAYGIN_ORAN), json.dumps(r))
    for lo, hi, bek, dL6 in ((0.5, 0.7, False, -3.4), (0.5, 0.58, False, -3.4), (0.3, 0.5, True, -3.4), (0.42, 0.5, True, -3.4),
                             (0.1, 0.5, False, -6.0)):   # dar bantlar: ic esik +-0.1 kaymasini ayirir; son satir: 0.1-0.5 dis bolgede (D 4-8 kume; dis ust siniri 0.4 olursa PW'de kume 65 -> 18 / 18, kacar)
        b6 = (AaP >= lo) & (AaP < hi); r = calis(g, P=lab_kay(S, b6, (dL6, 0, 0))); q = r["ampler"][0]
        kontrol(f"6b) ic esik Aa >= 0.5: {ad} bant {lo}<=Aa<{hi} L{dL6} ({int(b6.sum())} px) -> {'PASS' if bek else 'FAIL'} (yaygin {q.get('yaygin')}, "
                f"dusuk ic {q.get('ic_kume4')} dis {q.get('dis_kume4')} / {q.get('sinir4')})", r["PASS"] is bek, json.dumps(r))
    mA6 = z["A8"] > 127; kal6 = float(np.median(cv2.distanceTransform(mA6.astype(np.uint8), cv2.DIST_L2, 5)[mA6])) * 2; s46 = int(0.125 * kal6 * kal6)
    dti6 = np.zeros(S.shape[:2], np.float32); dti6[y:y + h, x:x + w] = cv2.distanceTransform(mA6.astype(np.uint8), cv2.DIST_L2, 5)
    cy6, cx6 = np.unravel_index(np.argmax(dti6), dti6.shape); n6 = int(np.ceil(np.sqrt(1.6 * s46))); YY6, XX6 = np.ogrid[:S.shape[0], :S.shape[1]]
    kare6 = (YY6 >= cy6 - n6 // 2) & (YY6 < cy6 - n6 // 2 + n6) & (XX6 >= cx6 - n6 // 2) & (XX6 < cx6 - n6 // 2 + n6) & ic6
    r = calis(g, P=lab_kay(S, kare6, (-4.6, 0, 0))); q = r["ampler"][0]   # #108 takip DUSUK-2: ESIK_DUSUK davranisi (5 olursa D 4.6 kume gorulmez, PASS)
    kontrol(f"6g) ESIK_DUSUK 4 davranis: {ad} ic kare {int(kare6.sum())} px (~1.6 x sinir4 {s46}) L-4.6 (D 4-5) -> FAIL yalniz dusuk esik kumesinden "
            f"(dusuk ic {q.get('ic_kume4')} / {q.get('sinir4')}, ESIK 8 ic {q.get('ic_kume')}, yaygin {q.get('yaygin')})",
            r["PASS"] is False and q.get("ic_kume4", 0) > s46 and q.get("ic_kume", 99) <= q.get("sinir", 0) and q.get("yaygin", 1) <= AB.YAYGIN_ORAN, json.dumps(r))
    p99 = {}
    for sg in (0.45, 0.5, 0.55):                                    # testin kendi bindir'i (renk_uyum formulu), yalniz alfa sigmasi degisir
        Ss = np.clip(np.round(bindir(z["once"], z["A8"], z["G8"], z["dk"], x, y) if sg == 0.5 else bindir_sg(z["once"], z["A8"], z["G8"], z["dk"], x, y, sg)), 0, 255).astype(np.uint8)
        r = calis(g, P=Ss); q = r["ampler"][0]; p99[sg] = (r["PASS"], q.get("ic_p99"), q.get("dis_p99"))
    kontrol(f"6c) beklenen sigma 0.5: {ad} sentetik sigma 0.5 sayfa PASS ve p99 <= 1.0; sigma 0.45 / 0.55 sayfada dis p99 > 1.2 ({p99})",
            p99[0.5][0] and p99[0.5][1] <= 1.0 and p99[0.5][2] <= 1.0 and p99[0.45][2] > 1.2 and p99[0.55][2] > 1.2, json.dumps(p99))
    rq = calis(g, P=q100(S)); q = rq["ampler"][0]; k4 = max(q.get("ic_kume4", 99), q.get("dis_kume4", 99))
    kontrol(f"6e) q100 4:4:4 yeniden kodlanmis temiz sayfa PASS ve dusuk kume payi >= 3 kat ({k4} / {q.get('sinir4')}; yaygin {q.get('yaygin')})",
            rq["PASS"] and 3 * max(k4, 1) <= q.get("sinir4", 0) and q.get("yaygin", 1) * 3 <= AB.YAYGIN_ORAN, json.dumps(rq))

# 6d) tagline tx / ty (asimetrik) ve negatif konum: alfa sayfadan buyuk, sol-ustten tasar (tx -37, ty -11) ya da sag-alttan tasar (pozitif konum);
#     dama deseni (8 px) -> yanlis konum / eksen degisimi / 1 px kirpma hatasi genis fark verir. Beklenen: testin kendi tag_kay'i, alfa sayfaya
#     elle yerlestirilip kirpilir (motor tagline_kaydir'dan bagimsiz).
g, z, (x, y, h, w) = kur(KESIT[1], TD / "6d"); O = z["once"].astype(np.float32); H_, W_ = O.shape[:2]


def dama(hh, ww):
    YY_, XX_ = np.mgrid[:hh, :ww]; return np.where(((YY_ // 8 + XX_ // 8) % 2) == 0, 230, 40).astype(np.uint8)


def yerlestir(ta_, tx_, ty_):
    T_ = np.zeros((H_, W_), np.uint8); hh, ww = ta_.shape
    ya_, xa_, yb_, xb_ = max(ty_, 0), max(tx_, 0), min(ty_ + hh, H_), min(tx_ + ww, W_)
    T_[ya_:yb_, xa_:xb_] = ta_[ya_ - ty_:yb_ - ty_, xa_ - tx_:xb_ - tx_]; return T_


dtg6 = np.array([4.0, 2.0, 12.0], np.float32); kay6 = {"amp1": z["dk"].tolist(), "tagline": dtg6.tolist()}
for etiket, ta6, tx6, ty6 in (("negatif (tx -37, ty -11; sol-ust tasar)", dama(H_ + 30, W_ + 60), -37, -11),
                              ("pozitif (tx x-41, ty y-23; sag-alt tasar)", dama(H_, W_), x - 41, y - 23),
                              ("&'in ortasindan baslar (ilk satir / sutun & icinde: kirpma 1 px kaymasi gorunur)", dama(H_, W_), x + w // 2 + 3, y + h // 2 - 5)):
    St6 = np.clip(np.round(bindir(tag_kay(O, yerlestir(ta6, tx6, ty6), dtg6), z["A8"], z["G8"], z["dk"], x, y)), 0, 255).astype(np.uint8)
    r = calis(g, P=St6, kaydirma=kay6, tagline=(ta6, tx6, ty6)); q = r["ampler"][0]
    kontrol(f"6d) tagline {etiket}: dogru konum PASS ({q.get('ic_kume4')}, {q.get('dis_kume4')}, {q.get('yaygin')})", r["PASS"], json.dumps(r)[:300])
    for yanlis, (ux, uy) in (("tx / ty yer degistirmis", (ty6, tx6)), ("x +1 px", (tx6 + 1, ty6)), ("y -1 px", (tx6, ty6 - 1))):
        r = calis(g, P=St6, kaydirma=kay6, tagline=(ta6, ux, uy)); q = r["ampler"][0]
        kontrol(f"6d) tagline {etiket}: {yanlis} -> FAIL ({q.get('ic_kume4')}, {q.get('dis_kume4')}, {q.get('yaygin')})", r["PASS"] is False, json.dumps(r)[:300])

# 6d2) duz tagline alfasi (230) &'in 3 px sol-ustunden baslar: ilk sutun / satir & cevresindeki dis bolgede uzun bir cizgidir (dama deseninde
#      8 px'lik parcalara bolunur, sinir alti). Kirpma 1 px kayarsa (motor x0 / y0 + 1: ilk sutun / satir kaydirilmaz) dis kume 85-89 px FAIL.
ta_d = np.full((H_, W_), 230, np.uint8); txd, tyd = x - 3, y - 3
St_d = np.clip(np.round(bindir(tag_kay(O, yerlestir(ta_d, txd, tyd), dtg6), z["A8"], z["G8"], z["dk"], x, y)), 0, 255).astype(np.uint8)
r = calis(g, P=St_d, kaydirma=kay6, tagline=(ta_d, txd, tyd)); q = r["ampler"][0]
kontrol(f"6d2) duz tagline alfasi (tx x-3, ty y-3): dogru konum PASS ({q.get('ic_kume4')}, {q.get('dis_kume4')})", r["PASS"], json.dumps(r)[:300])
for yanlis, (ux, uy) in (("ilk sutun kaydirilmamis (tx + 1)", (txd + 1, tyd)), ("ilk satir kaydirilmamis (ty + 1)", (txd, tyd + 1))):
    Sb = np.clip(np.round(bindir(tag_kay(O, yerlestir(ta_d[uy - tyd:, ux - txd:], ux, uy), dtg6), z["A8"], z["G8"], z["dk"], x, y)), 0, 255).astype(np.uint8)
    r = calis(g, P=Sb, kaydirma=kay6, tagline=(ta_d, txd, tyd)); q = r["ampler"][0]
    kontrol(f"6d2) sayfada {yanlis} -> FAIL ({q.get('ic_kume4')}, {q.get('dis_kume4')} / {q.get('sinir4')})", r["PASS"] is False, json.dumps(r)[:300])

# 6f) q100 kodlama bagimliligi (DUSUK-3): paylar son ana kopya q100 4:4:4 iken olculdu; uretim bu yazimi degistirirse test kirilir
URET_M = git_bayt("motor_gpt/siparis_uret.py").decode("utf-8")
RU_Y = (KOK / "scripts/siparis_onizle/halka_yama/renk_uyum.py").read_text(encoding="utf-8")
HK_Y = (KOK / "scripts/siparis_onizle/halka_yama/halka_kodla.py").read_text(encoding="utf-8")
q_bag = {"motor renk_uyum ana kopya q100 4:4:4": "Image.fromarray(out).save(f'{OD}/{c}/{c}_7200x10800.jpg', quality=100, subsampling=0, dpi=(300, 300))" in RU,
         "motor siparis_uret bindirme oncesi q100 4:4:4": "Image.fromarray(out).save(f'{IS}/{c}/{c}_GPT_7200x10800.jpg', quality=100, subsampling=0)" in URET_M,
         "yama renk_uyum ana kopya ycc_kaydet qtables'siz (q100)": "halka_kodla.ycc_kaydet(P, f'{OD}/{c}/{c}_7200x10800.jpg', rs, agirlik=_ag)\n" in RU_Y,
         "halka_kodla qtables None -> quality=100, subsampling=0": "k = dict(quality=100, subsampling=0, dpi=(300, 300)) if qtables is None else" in HK_Y
         and "def ycc_kaydet(rgb, yol, rng, agirlik=None, kroma_sigma=KROMA_SIGMA, icc=None, qtables=None):" in HK_Y,
         "amp_beklenen q100 bagimliligini yazar": "(6) KODLAMA BAGIMLILIGI (q100)" in AB_SRC}
kontrol(f"6f) q100 kodlama bagi (ana kopya ve bindirme oncesi sayfa q100 4:4:4; degisirse paylar yeniden olculur) {[k_ for k_, v_ in q_bag.items() if not v_]}",
        all(q_bag.values()))

# 5f) ESIK 8 kumesi ESIK 4 kumesince kapsanir (D > 8 alt kumesi D > 4; sinir4 = DUSUK_PAY (0.125) kal^2 <= sinir = 0.5 kal^2): ESIK 8 kosulu tek basina hicbir
#     kusuru yakalamaz (raporda "gereksiz"; kapi gevsetilmedi, kosul durur). Kanit: bu testin TUM kapi sonuclarinda (temiz + kusur) ESIK 8 FAIL iken ESIK 4 PASS yok.
q_ = [q for r in TUM for q in r.get("ampler", []) if "ic_kume4" in q]
k8f = [q for q in q_ if q["ic_kume"] > q["sinir"] or q["dis_kume"] > q["sinir"]]
tek8 = [q for q in k8f if q["ic_kume4"] <= q["sinir4"] and q["dis_kume4"] <= q["sinir4"]]
kontrol(f"5f) ESIK 8 kume FAIL olan her sonucta ESIK 4 kume de FAIL ({len(k8f)} ESIK 8 FAIL / {len(q_)} sonuc; tek basina ESIK 8: {len(tek8)}) ve her sonucta sinir4 <= sinir",
        len(k8f) >= 10 and not tek8 and all(q["sinir4"] <= q["sinir"] for q in q_), json.dumps(tek8[:2]))


print(f"\n{'FAIL' if HATA else 'PASS'}: {len(HATA)} FAIL")
sys.exit(1 if HATA else 0)
