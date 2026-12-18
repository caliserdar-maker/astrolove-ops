# Uretim alfasiyla (z, K) uretim kapisinin doku olcusu (doku_esle.olc) bir cikti goruntusunde. Kullanim: doku_cikti.py GORSEL ALFA.npz CIKTI.json
import sys, os, json, numpy as np
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
sys.path.insert(0, os.environ['DE_YOL']); import doku_esle as de
g, a, o = sys.argv[1:4]
P = np.asarray(Image.open(g).convert('RGB')).astype(np.float32)
z = np.load(a); K = {str(n): (int(x), int(y)) for (x, y), n in zip(z['_konum'], z['_ad'])}
og = [x for x in ('kucuk1', 'kucuk2', 'sonsuz', 'isim1', 'isim2', 'tagline', 'cember') if x in K]
S = de.olc(P, z, K, og); json.dump(S, open(o, 'w'), indent=1); print(os.path.basename(g), json.dumps(S)[:1500])
