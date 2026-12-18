# Kusur denemesi (18 Ara, Merkez gorevi B madde 4 + leke kapisi bilinen FAIL): uretim ciktisina olculu kusur ekler, kapi j yeniden kosulur.
# Kullanim: kusur_ekle.py IS_KLASORU SAYFA.jpg ALFA.npz MOD PARAM CIKTI.json
#   MOD kum  : tagline + cember cekirdeginde parlaklik grenu; PARAM = hedef ince doku carpani (deneme 1 kumlanmasi ~4x)
#   MOD leke : kalin ogelerde (kucuk1/2, sonsuz, isim1/2) 6 px Gauss leke alani; PARAM = genlik (L* birimi, std)
# Sayfa yerinde yazilir (IS klasoru kopyadir). Kusur yalniz alfa > 0.5 icinde; JPEG kaynagin niceleme tablolariyla, 4:4:4.
import sys, os, json, numpy as np, cv2
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
sys.path.insert(0, os.environ['DE_YOL']); import doku_esle as de
IS, sayfa, alfa, mod, par, cikti = sys.argv[1:7]; par = float(par)
z = np.load(alfa); K = {str(n): (int(x), int(y)) for (x, y), n in zip(z['_konum'], z['_ad'])}
P = np.asarray(Image.open(sayfa).convert('RGB')).astype(np.float32)
rng = np.random.default_rng(20261218); rap = {}


def Lince(reg, a):
    Lr = de._Lharita(reg); return de.ince(Lr, de.cekirdek(a))


ogeler = ('tagline', 'cember') if mod == 'kum' else ('kucuk1', 'kucuk2', 'sonsuz', 'isim1', 'isim2')
for ad in ogeler:
    if ad not in K: continue
    x, y = K[ad]; a = np.asarray(z[ad]); h, w = a.shape; reg = P[y:y + h, x:x + w].copy(); m = (de._alfa01(a) > 0.5).astype(np.float32)
    if mod == 'kum':
        once = Lince(reg, a); N = rng.standard_normal((h, w)).astype(np.float32); lo, hi = 0.0, 60.0
        for _ in range(18):                                            # sigma ikili arama: ince(sonra) / ince(once) = par
            s_ = (lo + hi) / 2; r_ = np.clip(reg + (s_ * N * m)[..., None], 0, 255)
            lo, hi = (s_, hi) if Lince(r_, a) / once < par else (lo, s_)
        reg = np.clip(reg + (((lo + hi) / 2) * N * m)[..., None], 0, 255); rap[ad] = dict(sigma_rgb=round((lo + hi) / 2, 2), ince_once=round(once, 3), ince_sonra=round(Lince(reg, a), 3))
    else:
        F = cv2.GaussianBlur(rng.standard_normal((h, w)).astype(np.float32), (0, 0), 6.0); F /= max(F.std(), 1e-6)
        Lr = de._Lharita(reg); lo_ = de.leke(reg, a)
        Lr[..., 0] = np.clip(Lr[..., 0] + par * F * m, 0, 100)
        reg = np.clip(cv2.cvtColor(Lr, cv2.COLOR_Lab2RGB) * 255, 0, 255); rap[ad] = dict(genlik_L=par, leke_once=round(lo_, 4), leke_sonra=round(de.leke(reg, a), 4))
    P[y:y + h, x:x + w] = reg
Q_ = Image.open(sayfa).quantization                                  # ayni niceleme tablolari (yeniden kodlama greni olcuyu bozmasin)
Image.fromarray(np.round(P).astype(np.uint8)).save(sayfa, qtables=Q_, subsampling=0)
json.dump(dict(mod=mod, param=par, ogeler=rap), open(cikti, 'w'), indent=1); print('KUSUR', mod, par, json.dumps(rap))
