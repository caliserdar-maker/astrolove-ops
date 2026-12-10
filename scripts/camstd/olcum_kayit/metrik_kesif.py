# Aday kalite olculeri: temiz ornekler + gercekci bozulmalar. python metrik_kesif.py OPS MOT KAT TEMIZ
import sys, os, json, glob
import numpy as np, cv2
from PIL import Image
OPS, MOT, KAT, TEMIZ = sys.argv[1:5]
sys.path.insert(0, OPS + '/scripts/camstd'); os.environ['MOTOR_KOK'] = MOT
import standee_kisisel as K
M = K.Motor(MOT)
src = open(os.path.join(MOT, 'renk_uyum.py'), encoding='utf-8').read(); g = {'np': np, 'cv2': cv2}
exec(src[src.index('def de00'):src.index('lab = lambda')], g); de00 = g['de00']
Z = np.asarray(K.kes(K.zemin_rgba())).astype(np.float32)[..., :3] / 255
LZ = K.lab(Z)

def ogeler_ref(j):
    olc, tp, og, *_ = K.yerlesim(M, j['isim1'], j['isim2'], j['mesaj'])
    out = {}
    for ad, al, x0, y0 in og:
        a, x, y = K.ref_alfa(al, x0, y0); A = np.zeros((K.H, K.W), np.float32)
        h, w = a.shape; A[y:y + h, x:x + w] = a[:max(0, K.H - y), :max(0, K.W - x)]
        out[ad] = A
    return out

def olc(rgb, A, Lsem):
    L3 = K.lab(rgb); L = L3[..., 0]
    ys, xs = np.nonzero(A > 0.02); y0, y1, x0, x1 = ys.min() - 3, ys.max() + 4, xs.min() - 3, xs.max() + 4
    a = A[y0:y1, x0:x1]; Lb = L[y0:y1, x0:x1]; Lz = LZ[y0:y1, x0:x1, 0]
    core = cv2.erode((a > 0.98).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
    lab_med = np.median(L3[y0:y1, x0:x1][core], 0)
    q1 = float(de00(Lsem, lab_med))
    Lc = np.median(Lb[core]); cov = (Lb - Lz) / max(Lc - Lz.mean(), 1e-3)
    edge = (a > 0.1) & (a < 0.9); ring = (cv2.dilate((a > 0.02).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0) & (a <= 0.02)
    kenar_hata = float(np.abs(np.clip(cov, 0, 1.2) - a)[edge | ring].mean())
    cm = core.astype(np.float32); bl = cv2.GaussianBlur(Lb * cm, (0, 0), 1.0) / np.maximum(cv2.GaussianBlur(cm, (0, 0), 1.0), 1e-3)
    doku_hp = float((Lb - bl)[core].std()); doku_std = float(Lb[core].std()); doku_iqr = float(np.subtract(*np.percentile(Lb[core], [90, 10])))
    corr = float(np.corrcoef(np.clip(cov, 0, 1.2).ravel(), a.ravel())[0, 1])
    R = (rgb[y0:y1, x0:x1] * 255).round().astype(np.int16); msk = a[:, :-1] > 0.5
    eq = np.all(R[:, 1:] == R[:, :-1], 2) & msk
    blk = 0.0
    for f in (2, 3):
        r = [eq[:, p::f].sum() / max(msk[:, p::f].sum(), 1) for p in range(f)]
        blk = max(blk, max(r) - min(r))
    eqy = np.all(R[1:] == R[:-1], 2) & (a[:-1] > 0.5)
    for f in (2, 3):
        r = [eqy[p::f].sum() / max((a[:-1] > 0.5)[p::f].sum(), 1) for p in range(f)]
        blk = max(blk, max(r) - min(r))
    return dict(q1_dE=round(q1, 2), kenar_hata=round(kenar_hata, 4), corr=round(corr, 4), doku_hp=round(doku_hp, 3),
                doku_std=round(doku_std, 2), doku_iqr=round(doku_iqr, 2), blok=round(float(blk), 4))

def boz(rgb, A, tur):
    r = rgb.copy()
    if tur == 'blur1.0': return cv2.GaussianBlur(r, (0, 0), 1.0)
    if tur == 'blur0.7': return cv2.GaussianBlur(r, (0, 0), 0.7)
    if tur == 'pixel2': return cv2.resize(cv2.resize(r, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA), (K.W, K.H), interpolation=cv2.INTER_NEAREST)
    if tur == 'bilin2': return cv2.resize(cv2.resize(r, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA), (K.W, K.H), interpolation=cv2.INTER_LINEAR)
    if tur == 'duz':
        core = A > 0.98; c = np.median(r[core], 0); return Z * (1 - A[..., None]) + c * A[..., None]
    if tur == 'ic_bulanik':
        cm = (A > 0.5).astype(np.float32)[..., None]; b = cv2.GaussianBlur(r * cm, (0, 0), 3) / np.maximum(cv2.GaussianBlur(cm[..., 0], (0, 0), 3), 1e-3)[..., None]
        w = np.clip((A - 0.5) * 2, 0, 1)[..., None]; return r * (1 - w) + b * w
    if tur == 'olcek1.04':
        ys, xs = np.nonzero(A > 0.02); y0, y1, x0, x1 = ys.min() - 4, ys.max() + 5, xs.min() - 30, xs.max() + 31
        blok = r[y0:y1, x0:x1]; h, w = blok.shape[:2]; s = cv2.resize(blok, (round(w * 1.04), h), interpolation=cv2.INTER_LINEAR)
        d = (s.shape[1] - w) // 2; r[y0:y1, x0:x1] = s[:, d:d + w]; return r
    if tur == 'kayma2px': return np.roll(r, 2, axis=1)
    raise ValueError(tur)

TUR = ['blur0.7', 'blur1.0', 'pixel2', 'bilin2', 'duz', 'ic_bulanik', 'olcek1.04', 'kayma2px']
sonuc = {}
for p in sorted(glob.glob(TEMIZ + '/*.png')):
    j = json.load(open(p[:-4] + '.json', encoding='utf-8')); ad = os.path.basename(p)[:-4]
    rgb = np.asarray(Image.open(p).convert('RGBA')).astype(np.float32)[..., :3] / 255
    sa = np.asarray(K.kat(os.path.join(KAT, j['burc1'] + '_' + j['burc2'], 'KATMAN_sembol.png'))).astype(np.float32) / 255
    Lsem = np.median(K.lab(sa[..., :3])[K.icm(sa[..., 3])], 0)
    refs = ogeler_ref(j); sonuc[ad] = {}
    for e, A in refs.items():
        sonuc[ad][e] = {'temiz': olc(rgb, A, Lsem)}
        for t in TUR:
            sonuc[ad][e][t] = olc(np.clip(boz(rgb, A, t), 0, 1), A, Lsem)
    print(ad, json.dumps({e: v['temiz'] for e, v in sonuc[ad].items()}), flush=True)
json.dump(sonuc, open(TEMIZ + '/../metrik_kesif.json', 'w'), indent=1)
keys = list(next(iter(next(iter(sonuc.values())).values()))['temiz'])
for kk in keys:
    print('==', kk)
    for t in ['temiz'] + TUR:
        v = [sonuc[a][e][t][kk] for a in sonuc for e in sonuc[a]]
        print(f'  {t:11s} min {min(v):8.4f} p50 {np.median(v):8.4f} max {max(v):8.4f}')
