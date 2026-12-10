#!/usr/bin/env python3
"""Q4 kok neden tanisi (Merkez 10 Ara, #115 "T" yanlis FAIL): ayni isim ogesi alt piksel kaydirilinca (motor olcegi 1/6 px adim)
Q4 nasil degisiyor; hangi eksen ve adim (f=2/3) baskin; oge icinde esit komsu sayisi. Kapi degismez; yalniz olcer.
Kullanim: MOTOR_KOK=<motor_gpt> python3 tani_q4_hiza.py --out <klasor> [--isim T,T] [--kayma 0,1,2,3,4,5]"""
import argparse, json, os, platform, shutil, sys, tempfile, socket
socket.socket = lambda *a, **k: (_ for _ in ()).throw(RuntimeError('ag kapali'))   # ag kapali (CLAUDE.md TEST AGI; inceleme #115 2. tur)
import numpy as np
sys.stdout.reconfigure(encoding='utf-8')
HERE = os.path.dirname(os.path.abspath(__file__)); KOK = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)


def q4_ayrinti(rgb, A, H, W):
    """kalite_olc'teki Q4 ile ayni hesap; eksen / adim / faz basina oranlar ve m sayilari."""
    ys, xs = np.nonzero(A > 0.02)
    y0, y1, x0, x1 = max(0, ys.min() - 3), min(H, ys.max() + 4), max(0, xs.min() - 3), min(W, xs.max() + 4)
    a = A[y0:y1, x0:x1]; R = np.round(rgb[y0:y1, x0:x1] * 255).astype(np.int16); out = {}
    for eks in (1, 0):
        if eks: eq = np.all(R[:, 1:] == R[:, :-1], 2); m = (a[:, :-1] > 0.5) & (a[:, 1:] > 0.5)
        else: eq = np.all(R[1:] == R[:-1], 2); m = (a[:-1] > 0.5) & (a[1:] > 0.5)
        for f in (2, 3):
            if eks: r = [((eq & m)[:, p::f].sum(), m[:, p::f].sum()) for p in range(f)]
            else: r = [((eq & m)[p::f].sum(), m[p::f].sum()) for p in range(f)]
            oran = [e / max(n, 1) for e, n in r]
            out[f"{'yatay' if eks else 'dikey'}_f{f}"] = dict(fark=round(max(oran) - min(oran), 4), esit=[int(e) for e, _ in r], m=[int(n) for _, n in r])
    return out


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--out', required=True); ap.add_argument('--isim', default='T,T')
    ap.add_argument('--kayma', default='0,1,2,3,4,5'); a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    mot = os.environ.get('MOTOR_KOK') or sys.exit('MOTOR_KOK gerekli')
    import standee_kisisel as K, siparis_cam_std as S
    from PIL import Image, features
    V = os.path.join(KOK, 'standee_varlik'); T = tempfile.mkdtemp(); KAT = os.path.join(T, 'CANCER_LIBRA'); shutil.copytree(V, KAT)
    M = K.Motor(mot); Yz = K.Yuzey(mot)
    i1, i2 = a.isim.split(',')
    r = S.kapilar('standee', 'CANCER_LIBRA', {'Name under Cancer': i1, 'Name under Libra': i2, 'Short message': 'It Began With a Kiss in the Rain'})
    gercek = K.yerlesim; sat = []
    for eksen in ('y', 'x'):
        for d in (int(x) for x in a.kayma.split(',')):
            if eksen == 'x' and d == 0: continue
            def kay(M_, a1, a2, tg, _d=d, _e=eksen):
                o = gercek(M_, a1, a2, tg)
                og = [(ad, al, x0 + (_d if _e == 'x' else 0), y0 + (_d if _e == 'y' else 0)) if ad.startswith('isim') else (ad, al, x0, y0)
                      for ad, al, x0, y0 in o[2]]
                return (o[0], o[1], og) + tuple(o[3:])
            K.yerlesim = kay
            try:
                im, _ = K.uret(M, Yz, KAT, V, r['isim1'], r['isim2'], r['mesaj'])
                y = os.path.join(T, '_o.png'); im.save(y, dpi=(K.DPI, K.DPI))
                kap, q = K.dosya_kalitesi(y, M, KAT, r['isim1'], r['isim2'], r['mesaj'], Yz.de00)
                AL = K.oge_alfalari(M, r['isim1'], r['isim2'], r['mesaj'])
                rgb = np.asarray(Image.open(y).convert('RGB')).astype(np.float32) / 255
                ay = {o: q4_ayrinti(rgb, AL[o], K.H, K.W) for o in ('isim1', 'isim2')}
            finally:
                K.yerlesim = gercek
            s = dict(eksen=eksen, kayma_motor=d, kayma_px=round(d / 6, 3), Q4={o: q[o]['Q4_blok'] for o in ('isim1', 'isim2', 'mesaj')},
                     Q4_eski={o: q[o].get('Q4_blok_eski') for o in ('isim1', 'isim2', 'mesaj')},
                     Q4_PASS=all(v for kk, v in kap.items() if kk.startswith('Q4')), ayrinti=ay)
            sat.append(s); print('SATIR', json.dumps(dict(eksen=eksen, kayma_px=s['kayma_px'], Q4=s['Q4'], Q4_eski=s['Q4_eski'])), flush=True)
    json.dump(dict(isim=[i1, i2], ortam=dict(python=platform.python_version(), raqm=features.version('raqm')), satirlar=sat),
              open(os.path.join(a.out, 'TANI_Q4.json'), 'w'), indent=1)
    print('TANI_Q4 ' + json.dumps([(s['eksen'], s['kayma_px'], s['Q4']['isim1'], s['Q4']['isim2']) for s in sat]), flush=True)


if __name__ == '__main__':
    main()
