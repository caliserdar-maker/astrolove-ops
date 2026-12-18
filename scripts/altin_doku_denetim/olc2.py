# Bagimsiz doku olcusu (19 Ara, inceleme D1/D2 duzeltmesi): olc.ayir ile oge ayirma (uretim alfasi KULLANILMAZ), her oge maskesi
# 1 px (yarim cozunurlukte; tam boyda ~2 px) asindirilir = cekirdek; cekirdekte L* P10/P50/P90, parlama / golge tonu (ust / alt %10 L*
# ortancasi) dE00 sembolle, yerel egim (cekirdek ortanca |grad L*|) orani. Kullanim: olc2.py GORSEL CIKTI.json
import sys, os, json, numpy as np, cv2
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import olc
from skimage.color import rgb2lab, deltaE_ciede2000
Image.MAX_IMAGE_PIXELS = None


def ozellik(lab, gm, m):
    if m.sum() < 50: return None
    X = lab[m]; L = X[:, 0]; p10, p50, p90 = np.percentile(L, [10, 50, 90])
    return dict(n=int(m.sum()), P10=float(p10), P50=float(p50), P90=float(p90), parlama=np.median(X[L >= p90], 0), golge=np.median(X[L <= p10], 0),
                egim=float(np.median(gm[m])))


def olc2(a):
    R, lab, d, bg = olc.ayir(a)
    gx = cv2.Sobel(lab[..., 0].astype(np.float32), cv2.CV_32F, 1, 0, ksize=3); gy = cv2.Sobel(lab[..., 0].astype(np.float32), cv2.CV_32F, 0, 1, ksize=3)
    gm = np.hypot(gx, gy)
    F = {k: ozellik(lab, gm, cv2.erode(m.astype(np.uint8), np.ones((3, 3), np.uint8)) > 0) for k, m in R.items() if k != 'yildiz'}
    A = F.get('sembol'); S = {}
    for k, o in F.items():
        if o is None or A is None: S[k] = dict(olculemedi=True); continue
        S[k] = dict(n=o['n'], L=[round(o['P10'], 2), round(o['P50'], 2), round(o['P90'], 2)], dP10=round(o['P10'] - A['P10'], 2),
                    dP50=round(o['P50'] - A['P50'], 2), dP90=round(o['P90'] - A['P90'], 2),
                    parlama_dE00=round(float(deltaE_ciede2000(A['parlama'][None], o['parlama'][None])[0]), 2),
                    golge_dE00=round(float(deltaE_ciede2000(A['golge'][None], o['golge'][None])[0]), 2),
                    egim_orani=round(o['egim'] / max(A['egim'], 1e-6), 3))
    return S


if __name__ == '__main__':
    im = Image.open(sys.argv[1]).convert('RGB'); W, H = im.size
    if W > 4000: im = im.resize((W // 2, H // 2), Image.LANCZOS)
    S = olc2(np.asarray(im).astype(np.float32))
    json.dump(S, open(sys.argv[2], 'w'), indent=1)
    print(os.path.basename(sys.argv[1]), json.dumps({k: (v.get('dP10'), v.get('dP50'), v.get('dP90'), v.get('parlama_dE00'), v.get('golge_dE00')) for k, v in S.items()}))
