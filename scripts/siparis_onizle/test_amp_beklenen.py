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
KOK = Path(__file__).resolve().parents[2]; REF = "98383b697c615c97648218e650ab950a1ae33aad"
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
taban = (KOK / "scripts/siparis_onizle/halka_yama/TABAN_98383b69.sha256").read_text(encoding="utf-8")
for f in ("siparis_kapi.py", "amp_beklenen.py", "amp_siluet.py"):
    kontrol(f"4) TABAN_98383b69 {f} SHA = motor {REF[:8]}", f"{hashlib.sha256(git_bayt('motor_gpt/' + f)).hexdigest()}  {f}" in taban)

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
    s4 = q0["sinir4"]; n_ = int(np.ceil(np.sqrt(1.4 * s4)))      # dusuk esik sinirinin ~1.4 kati kare kume, D ~6 (4 ile 8 arasi: L -6)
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


def f_kos(kod):
    ns = dict(np=np, cv2=cv2, Image=Image, os=os, sys=sys, json=json, P=Pson, IS=str(TD / "uc"), c="C_D", B=str(B_) + "/", A8b=z["A8"], La=La_,
              de00=ns0["de00"], z=np.load(TD / "uc" / "alfa.npz"), K={"tagline": (0, 0)}, sonuc={},
              s=dict(tagline="LOVE & LIGHT", amp=dict(konum=g["konum"]), renk=dict(kaydirma=dict(g["kaydirma"], tagline=[0.0, 0.0, 0.0])),
                     amp_kapi=dict(once=g["once"], amp_json=g["amp_json"])), __file__=str(TD / "siparis_kapi.py"))
    exec(compile(kod, "siparis_kapi_f_blogu", "exec"), ns); return ns["sonuc"]["f"]


rf = f_kos(FB)
kontrol(f"5e) siparis_kapi f blogu uctan uca (& tagline): temiz PASS (iou {rf['ampler'][0].get('iou')}, beklenen {rf['beklenen_goruntu']['PASS']})", rf["PASS"], json.dumps(rf, default=str)[:400])
alt = "ak_.get('once') or amp_beklenen.once_yolu(IS, c)"
kontrol("5e) f blogu once'yi amp_kapi / once_yolu'ndan okur", FB.count(alt) == 1)
rf2 = f_kos(FB.replace(alt, repr(str(TD / "uc" / "son.png"))))
kontrol(f"5e) mutasyon: once = son sayfa -> f FAIL ({[(q.get('ic_kume4'), q.get('dis_kume4'), q.get('yaygin')) for q in rf2['beklenen_goruntu']['ampler']]})",
        rf2["PASS"] is False, json.dumps(rf2, default=str)[:400])

# 5f) ESIK 8 kumesi ESIK 4 kumesince kapsanir (D > 8 alt kumesi D > 4; sinir4 = 0.25 kal^2 <= sinir = 0.5 kal^2): ESIK 8 kosulu tek basina hicbir
#     kusuru yakalamaz (raporda "gereksiz"; kapi gevsetilmedi, kosul durur). Kanit: bu testin TUM kapi sonuclarinda (temiz + kusur) ESIK 8 FAIL iken ESIK 4 PASS yok.
q_ = [q for r in TUM for q in r.get("ampler", []) if "ic_kume4" in q]
k8f = [q for q in q_ if q["ic_kume"] > q["sinir"] or q["dis_kume"] > q["sinir"]]
tek8 = [q for q in k8f if q["ic_kume4"] <= q["sinir4"] and q["dis_kume4"] <= q["sinir4"]]
kontrol(f"5f) ESIK 8 kume FAIL olan her sonucta ESIK 4 kume de FAIL ({len(k8f)} ESIK 8 FAIL / {len(q_)} sonuc; tek basina ESIK 8: {len(tek8)}) ve her sonucta sinir4 <= sinir",
        len(k8f) >= 10 and not tek8 and all(q["sinir4"] <= q["sinir"] for q in q_), json.dumps(tek8[:2]))


print(f"\n{'FAIL' if HATA else 'PASS'}: {len(HATA)} FAIL")
sys.exit(1 if HATA else 0)
