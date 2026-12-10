"""#108 4. tur madde 1: eski kapi (eski siluet + leke) ile yeni kapi (yeni siluet + leke + beklenen) ve aday sikilastirmalar yan yana,
3 gercek kesit (BEK_*: son + once + A8/G8/dk) x kusur listesi. dE00 (ana ile) iki kapida ayni kod: ortak, burada olculmez."""
import sys, json, tempfile, os
from pathlib import Path
import numpy as np, cv2
from PIL import Image
OPS = Path(os.environ.get("OPS", Path(__file__).resolve().parents[3])); MOT = Path(os.environ["MOTOR"])   # OPS: bu depo; MOTOR: motor dalinin calisma kopyasi
sys.path.insert(0, str(MOT / "motor_gpt")); import amp_siluet as AS, amp_beklenen as AB
AA = np.asarray(Image.open(MOT / "motor_gpt/amp/AMP_ALFA.png")).astype(np.float32) / 65535
GY = np.asarray(Image.open(MOT / "motor_gpt/amp/AMP_YUZEY.png").convert("RGB")).astype(np.float32) / 255
iou = lambda s, m: float((s & m).sum() / max((s | m).sum(), 1))


def f_blok(Pc, a8):
    """siparis_kapi f: siluet (eski / yeni) IoU ve leke kumesi (dE00 haric)."""
    h, w = a8.shape; fv = Pc.astype(np.float32) / 255; m = a8 > 127
    As = cv2.resize(AA, (w, h), interpolation=cv2.INTER_AREA); Gs = cv2.resize(GY * AA[..., None], (w, h), interpolation=cv2.INTER_AREA) / np.maximum(As, 1e-4)[..., None]
    io_y = iou(AS.siluet(fv, m, Gs, As)[0], m); io_e = iou(AS.eski_siluet(fv), m)
    Lk = cv2.cvtColor(np.clip(Gs, 0, 1).astype(np.float32), cv2.COLOR_RGB2Lab)[..., 0]; Lp = cv2.cvtColor(fv.astype(np.float32), cv2.COLOR_RGB2Lab)[..., 0]
    icm = cv2.distanceTransform(m.astype(np.uint8), cv2.DIST_L2, 5) > 3; r_ = Lp - Lk; r_ -= np.median(r_[icm])
    kal = float(np.median(cv2.distanceTransform(m.astype(np.uint8), cv2.DIST_L2, 5)[m])) * 2
    n_, _, st_, _ = cv2.connectedComponentsWithStats(((np.abs(r_) > 6) & icm).astype(np.uint8), 8); kume = int(st_[1:, cv2.CC_STAT_AREA].max()) if n_ > 1 else 0
    return io_e, io_y, kume, int(0.5 * kal * kal)


def bek(z, son, d):
    ky, kx = (int(v) for v in z["kose"]); x, y = int(z["xy"][0]) - kx, int(z["xy"][1]) - ky; h, w = z["A8"].shape
    if not (d / "once.png").exists():
        Image.fromarray(z["once"]).save(d / "once.png"); np.save(d / "a.npy", z["A8"]); np.save(d / "g.npy", z["G8"])
        json.dump([dict(x=x, y=y, alfa=str(d / "a.npy"), yuzey=str(d / "g.npy"))], open(d / "amp.json", "w"))
    return AB.kapi(son, str(d / "once.png"), str(d / "amp.json"), {"amp1": z["dk"].tolist()}, [[x, y, h, w]], 1)["ampler"][0]


def geo(z):
    ky, kx = (int(v) for v in z["kose"]); return int(z["xy"][0]) - kx, int(z["xy"][1]) - ky, z["A8"].shape


def kusurlar(z):
    S0 = z["son"].astype(np.float32); O = z["once"].astype(np.float32); x, y, (h, w) = geo(z); A8 = z["A8"]
    mP = np.zeros(S0.shape[:2], bool); mP[y:y + h, x:x + w] = A8 > 127
    a0 = np.zeros(S0.shape[:2], bool); a0[y:y + h, x:x + w] = A8 > 0
    bg = np.median(S0[:15, :15].reshape(-1, 3), 0); acik = bg.max() > 127
    dt_ic = cv2.distanceTransform(mP.astype(np.uint8), cv2.DIST_L2, 5); dt_dis = cv2.distanceTransform((~a0).astype(np.uint8), cv2.DIST_L2, 5)
    B = (y, y + h, x, x + w)
    def bolge(f):                                                # & kutusu +12 px pencerede islem
        Q = S0.copy(); p = 12; ya, yb, xa, xb = y - p, y + h + p, x - p, x + w + p; Q[ya:yb, xa:xb] = f(S0[ya:yb, xa:xb]); return Q
    def kay(dy, dx):
        Q = S0.copy(); Q[y:y + h, x:x + w] = S0[y - dy:y - dy + h, x - dx:x - dx + w]; return Q
    def lab_kay(Q, mask, dlab):
        L = cv2.cvtColor(Q / 255, cv2.COLOR_RGB2Lab); L[mask] += np.array(dlab, np.float32); return np.clip(cv2.cvtColor(L, cv2.COLOR_Lab2RGB) * 255, 0, 255)
    out = {}
    for dy, dx in ((2, 2), (0, 3), (0, 1), (1, 0), (0, 2)):
        out[f"kayma {dy},{dx}"] = kay(dy, dx)
    kal_ = cv2.erode if acik else cv2.dilate
    out["kalin 1 px"] = bolge(lambda c: kal_(c, np.ones((3, 3), np.uint8))); out["kalin 2 px"] = bolge(lambda c: kal_(c, np.ones((5, 5), np.uint8)))
    ince = cv2.dilate if acik else cv2.erode
    out["ince 1 px"] = bolge(lambda c: ince(c, np.ones((3, 3), np.uint8)))
    Q = S0.copy(); Q[y:y + int(h * 0.15), x:x + w] = O[y:y + int(h * 0.15), x:x + w]; out["kirik ust %15 (alttaki once)"] = Q
    for s_, ad in ((0.95, "olcek 0.95"), (1.05, "olcek 1.05")):
        M = cv2.getRotationMatrix2D((x + w / 2, y + h / 2), 0, s_); out[ad] = cv2.warpAffine(S0, M, (S0.shape[1], S0.shape[0]), borderMode=cv2.BORDER_REPLICATE)
    M = cv2.getRotationMatrix2D((x + w / 2, y + h / 2), 3, 1); out["donme 3"] = cv2.warpAffine(S0, M, (S0.shape[1], S0.shape[0]), borderMode=cv2.BORDER_REPLICATE)
    out["& silinmis (once)"] = O.copy()
    for n in (1, 2, 3):
        band = mP & (dt_ic <= n)
        for ad, c in (("gri", (128, 128, 128)), ("siyah", (0, 0, 0)), ("beyaz", (255, 255, 255)), ("gumus", (192, 192, 200)), ("koyu gri", (70, 70, 70))):
            Q = S0.copy(); Q[band] = c; out[f"ic kenar {n} px {ad}"] = Q
        Q = S0.copy(); Q[band] = np.repeat(Q[band].mean(1, keepdims=True), 3, 1); out[f"ic kenar {n} px doymasiz"] = Q
        Q = S0.copy(); Q[band] = O[band]; out[f"ic kenar {n} px silme (once)"] = Q
    for r0, r1 in ((0, 2), (2, 4), (3, 5), (5, 7), (7, 10), (10, 12)):
        for ad, c in (("siyah", (0, 0, 0)), ("gumus", (192, 192, 200))):
            band = (~a0) & (dt_dis > r0) & (dt_dis <= r1); Q = S0.copy(); Q[band] = c; out[f"dis halka {r0}-{r1} px {ad}"] = Q
    for sg in (0.4, 0.5, 0.7, 1.0):
        out[f"bulanik sigma {sg}"] = np.clip(cv2.GaussianBlur(S0, (0, 0), sg).round(), 0, 255)
    out["& %10 koyu"] = np.where(mP[..., None], S0 * 0.9, S0)
    out["& renk b+8"] = lab_kay(S0, mP, (0, 0, 8)); out["& renk b-8"] = lab_kay(S0, mP, (0, 0, -8))
    yy, xx = np.nonzero(mP); xs = np.sort(xx)
    for oran, db in ((0.3, 6), (0.45, 6), (0.3, 7), (0.45, 7)):
        sinir = xs[int(len(xs) * oran)]; out[f"kismi b+{db} (&'in %{int(oran*100)}'i)"] = lab_kay(S0, mP & (np.arange(S0.shape[1])[None, :] <= sinir), (0, 0, db))
    cy, cx = int(np.median(yy)), int(np.median(xx))
    for alan in (30, 49, 80, 113, 200):
        r = np.sqrt(alan / np.pi); Y_, X_ = np.ogrid[:S0.shape[0], :S0.shape[1]]
        # daire, & cekirdeginde en kalin noktaya: dt_ic en buyuk
        py, px = np.unravel_index(np.argmax(dt_ic), dt_ic.shape); disk = (Y_ - py) ** 2 + (X_ - px) ** 2 <= r * r
        Q = S0.copy(); Q[disk] = O[disk]; out[f"daire silinme {alan} px (once)"] = Q
    py, px = np.unravel_index(np.argmax(dt_ic), dt_ic.shape); Y_, X_ = np.ogrid[:S0.shape[0], :S0.shape[1]]
    for alan in (30, 60):
        disk = (Y_ - py) ** 2 + (X_ - px) ** 2 <= alan / np.pi; Q = S0.copy(); Q[disk] *= 0.6; out[f"koyu leke {alan} px"] = Q
    return out


def yaygin(z, S):
    """Aday sikilastirma (madde 1b): beklenen goruntuye gore ic bolgede D > 3 piksel orani."""
    x, y, (h, w) = geo(z); A8 = z["A8"]; E = z["once"].astype(np.float32).copy(); G8 = z["G8"].astype(np.float32)
    GL = cv2.cvtColor(G8 / 255, cv2.COLOR_RGB2Lab) + z["dk"]; Gn = np.clip(cv2.cvtColor(GL, cv2.COLOR_Lab2RGB), 0, 1) * 255
    Aa = cv2.GaussianBlur(A8.astype(np.float32) / 255, (0, 0), 0.5)[..., None]; E[y:y + h, x:x + w] = Gn * Aa + E[y:y + h, x:x + w] * (1 - Aa)
    AaP = np.zeros(S.shape[:2], np.float32); AaP[y:y + h, x:x + w] = Aa[..., 0]
    D = np.sqrt(((AB._lab(S.astype(np.float32)) - AB._lab(E)) ** 2).sum(2)); ic = AaP >= 0.5
    return float((D[ic] > 3).mean())


if __name__ == "__main__":
    YAY = float(os.environ.get("YAY", "0.005"))
    satirlar = []
    for ad in ("BEK_PW_kisa", "BEK_DB_uzun", "BEK_MB_halka_uzun"):
        z = np.load(OPS / f"scripts/siparis_onizle/testdata_amp_beklenen/{ad}.npz"); d = Path(tempfile.mkdtemp())
        x, y, (h, w) = geo(z)
        durum = {"TEMIZ": z["son"].astype(np.float32)}; durum.update(kusurlar(z))
        for kad, S in durum.items():
            S8 = np.clip(np.round(S), 0, 255).astype(np.uint8)
            ie, iy, lk, ls = f_blok(S8[y:y + h, x:x + w], z["A8"]); b = bek(z, S8, d); yo = yaygin(z, S8)
            eski = ie >= 0.90 and lk <= ls; yeni = iy >= 0.90 and lk <= ls and b["PASS"]; yeni2 = yeni and yo <= YAY
            neden_e = ",".join(n for n, ok in (("siluet", ie >= 0.90), ("leke", lk <= ls)) if not ok)
            neden_y = ",".join(n for n, ok in (("siluet", iy >= 0.90), ("leke", lk <= ls), ("beklenen", b["PASS"])) if not ok)
            r = dict(kesit=ad, kusur=kad, eski="PASS" if eski else "FAIL", eski_neden=neden_e, yeni="PASS" if yeni else "FAIL", yeni_neden=neden_y,
                     yeni2="PASS" if yeni2 else "FAIL", iou_e=round(ie, 3), iou_y=round(iy, 3), leke=f"{lk}/{ls}", ic=b.get("ic_kume"), dis=b.get("dis_kume"),
                     sinir=b.get("sinir"), ic_p99=b.get("ic_p99"), dis_p99=b.get("dis_p99"), yaygin=round(100 * yo, 2))
            satirlar.append(r)
            isaret = " <== ESKI FAIL / YENI PASS" if (not eski and yeni) else ""
            isaret2 = " <== ESKI FAIL / YENI2 PASS" if (not eski and yeni2) else ""
            print(f"{ad[4:]:13} {kad:34} eski {r['eski']}({neden_e}) yeni {r['yeni']}({neden_y}) yeni2 {r['yeni2']} | IoU e {ie:.3f} y {iy:.3f} leke {lk}/{ls} bek ic {b.get('ic_kume')} dis {b.get('dis_kume')}/{b.get('sinir')} yaygin %{100*yo:.2f}{isaret}{isaret2}", flush=True)
    json.dump(satirlar, open(os.environ.get("CIKTI", "yan_yana.json"), "w"), indent=0)
