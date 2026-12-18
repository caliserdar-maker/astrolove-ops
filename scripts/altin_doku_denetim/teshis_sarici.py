# GECICI DENEME (18 Ara 2026, Merkez (a): AQ cember farkd6 tabani teshisi): motor kopyasinda doku_esle.py yerine konur; gercek modul
# doku_esle_gercek.py. DOKU_TESHIS verilirse esle() sirasinda oge basina L* dokulur: I = esleme girdisi, T = esleme hedefi (rgb() kirpmasindan
# ONCE, yerel sinir + kaydirma dahil), O = esleme cikisi (kirpma sonrasi). Sonra gercek esle() sonucu aynen doner. Uretim hattina girmez.
import os, importlib.util
import numpy as np
import cv2

_y = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'doku_esle_gercek.py')
_sp = importlib.util.spec_from_file_location('doku_esle_gercek', _y)
G = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(G)
globals().update({k: v for k, v in vars(G).items() if not k.startswith('__') and k != 'esle'})


def _L(reg):
    return cv2.cvtColor(np.asarray(reg, np.float32) / 255, cv2.COLOR_RGB2Lab)[..., 0]


def esle(P, z, K, ogeler, T=None):
    yol = os.environ.get('DOKU_TESHIS')
    if not yol: return G.esle(P, z, K, ogeler, T)
    I = {}; hedef = {}; su = [None]
    for ad in [a for a in ogeler if a in K]:
        x, y = K[ad]; h, w = np.asarray(z[ad]).shape; I[ad] = _L(P[y:y + h, x:x + w])
    b0, r0 = G._bolge, G.rgb
    def _b(P_, z_, K_, ad):
        su[0] = ad; return b0(P_, z_, K_, ad)
    def _r(X):
        hedef[su[0]] = np.asarray(X, np.float32)[:, 0].copy(); return r0(X)
    G._bolge, G.rgb = _b, _r
    try: rap = G.esle(P, z, K, ogeler, T)
    finally: G._bolge, G.rgb = b0, r0
    d = {}
    for ad in I:
        x, y = K[ad]; a = np.asarray(z[ad]); h, w = a.shape; sec = G._alfa01(a) > 0.003
        Tm = I[ad].copy()
        if ad in hedef: Tm[sec] = hedef[ad]
        d[ad + '__I'] = I[ad].astype(np.float16); d[ad + '__T'] = Tm.astype(np.float16); d[ad + '__O'] = _L(P[y:y + h, x:x + w]).astype(np.float16)
        d[ad + '__xy'] = np.array([x, y])
    np.savez(yol, **d); print('DOKU_TESHIS yazildi', yol, sorted(I), flush=True)
    return rap
