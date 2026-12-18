# GECICI DENEME (18 Ara 2026, PR #196 inceleme B1): motor kopyasinda doku_esle.py yerine konur; gercek modul doku_esle_gercek.py.
# DOKU_DOKUM verilirse esle() oncesi her oge bolgesi (P float16, alfa, konum) npz'ye yazilir; sonra gercek esle() aynen calisir.
# Yalniz altin-doku-b.yml deneme isinde kullanilir; uretim hattina girmez.
import os, importlib.util
import numpy as np

_y = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'doku_esle_gercek.py')
_sp = importlib.util.spec_from_file_location('doku_esle_gercek', _y)
G = importlib.util.module_from_spec(_sp); _sp.loader.exec_module(G)
olc, ana_tablo, cekirdek, ince = G.olc, G.ana_tablo, G.cekirdek, G.ince


def esle(P, z, K, ogeler, T=None):
    yol = os.environ.get('DOKU_DOKUM')
    if yol:
        n = 0
        while os.path.exists(yol if n == 0 else yol.replace('.npz', f'_{n}.npz')): n += 1
        yol = yol if n == 0 else yol.replace('.npz', f'_{n}.npz'); d = {}
        for ad in ['ana'] + [a for a in ogeler if a in K]:
            x, y = K[ad]; a = np.asarray(z[ad]); h, w = a.shape
            d[ad + '__rgb'] = np.asarray(P[y:y + h, x:x + w], np.float32).astype(np.float16)
            d[ad + '__a'] = a; d[ad + '__xy'] = np.array([x, y]); d[ad + '__PS'] = np.array(P.shape)
        np.savez_compressed(yol, **d)
        print('DOKU_DOKUM yazildi', yol, sorted(k for k in d if k.endswith('__a')), flush=True)
    return G.esle(P, z, K, ogeler, T)
