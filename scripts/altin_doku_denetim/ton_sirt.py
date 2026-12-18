# Ton ve sirt olcusu (18 Ara, Merkez C3: X 0,6 temiz ciktida gorsel kayip yok kaniti). Oge cekirdeginde L*: ortalama, p5, p95, aralik (p95 - p5;
# ton duzlesmesi = aralik kuculmesi) ve egim (Gauss 1 px sonrasi |grad L*| ortalamasi; sirt kaybi = egim dusmesi). Konumlar uretim alfasindan.
# Kullanim: ton_sirt.py SAYFA.jpg ALFA.npz CIKTI.json
import sys, os, json, numpy as np, cv2
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
sys.path.insert(0, os.environ['DE_YOL']); import doku_esle as de
sayfa, alfa, cikti = sys.argv[1:4]
z = np.load(alfa); K = {str(n): (int(x), int(y)) for (x, y), n in zip(z['_konum'], z['_ad'])}
P = np.asarray(Image.open(sayfa).convert('RGB')).astype(np.float32); R = {}
for ad in ('kucuk1', 'kucuk2', 'sonsuz', 'isim1', 'isim2', 'tagline', 'cember'):
    if ad not in K: continue
    x, y = K[ad]; a = np.asarray(z[ad]); h, w = a.shape; L = de._Lharita(P[y:y + h, x:x + w])[..., 0]; c = de.cekirdek(a)
    if c.sum() < 50: continue
    Lg = cv2.GaussianBlur(L, (0, 0), 1.0); g = np.hypot(cv2.Sobel(Lg, cv2.CV_32F, 1, 0, ksize=3), cv2.Sobel(Lg, cv2.CV_32F, 0, 1, ksize=3)) / 8.0
    p5, p95 = np.percentile(L[c], [5, 95])
    R[ad] = dict(L_ort=round(float(L[c].mean()), 2), p5=round(float(p5), 2), p95=round(float(p95), 2), aralik=round(float(p95 - p5), 2), egim=round(float(g[c].mean()), 3))
json.dump(R, open(cikti, 'w'), indent=1); print(json.dumps(R))
