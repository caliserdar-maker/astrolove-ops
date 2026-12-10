#!/usr/bin/env python3
"""Q4 (piksel tekrari) tanim deneyi (Merkez 10 Ara, #115 2. tur inceleme madde 1 ve 3). Kapi tanimi DEGISTIRMEZ; yalniz olcer.
Iki kume:
  bozulma: CIFTLER x 3 oge (isim1, isim2, mesaj) x TURLER x BOLGELER kismi piksel tekrari (+ EK). Her durumda dosyadan butun kapi
           (dosya_kalitesi: S1, S3, Q1-Q3, Q3 havuz) + her Q4 adayi. "eski yakalar, yeni kacirir" butun kapi duzeyinde sayilir.
  temiz:   olcum_kisa_isim.ciftler() (kisa / az pikselli isimler); her ogede her Q4 adayi.
Bozulma: bolgedeki pikseller (fy, fx) bloklarinin ortalamasiyla doldurulur (blok izgarasi goruntu koordinatinda, ofset oy, ox),
         boz('pixel2') ile ayni islem (INTER_AREA kucultme + en yakin komsu buyutme), yalniz bolgede.
Kullanim: MOTOR_KOK=<motor_gpt> python3 deney_q4.py --kume bozulma|temiz --out <klasor> [--parca i/n] [--hizli]   (ag kullanmaz)
Cikti: <out>/DENEY_Q4_<kume>[_i_n].json (satir basina aday degerleri ve diger kapilar)."""
import argparse, json, os, platform, shutil, sys, tempfile, time, socket
socket.socket = lambda *a, **k: (_ for _ in ()).throw(RuntimeError('ag kapali'))   # ag kapali (CLAUDE.md TEST AGI; inceleme #115 2. tur)
import numpy as np
sys.stdout.reconfigure(encoding='utf-8')
HERE = os.path.dirname(os.path.abspath(__file__)); KOK = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)

TAG = 'It Began With a Kiss in the Rain'
CIFTLER = [('I', 'I'), ('T', 'T'), ('I', 'Alexander'), ('Ill', 'Li'), ('J.R.', 'Christopher'), ('Alexander', 'Christopher')]
TURLER = {'p2': (2, 2, 0, 0), 'p2k': (2, 2, 1, 1), 'p3': (3, 3, 0, 0), 'p3k': (3, 3, 1, 2),
          'y2': (1, 2, 0, 0), 'd2': (2, 1, 0, 0), 'y3': (1, 3, 0, 0), 'd3': (3, 1, 0, 0)}
BOLGELER = ['tum', 'ust', 'alt', 'sol', 'sag', 'orta30_yatay', 'orta30_dikey', 'c_ust_sol', 'c_ust_sag', 'c_alt_sol', 'c_alt_sag']
EK = [(('I', 'I'), 'isim1', 'd2', 'tum'), (('I', 'I'), 'isim2', 'd2', 'tum')]      # madde 3: kisa isimde yalniz dikey 2x


def bolge_maske(A, bolge):
    ys, xs = np.nonzero(A > 0.02)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1; h, w = y1 - y0, x1 - x0
    M = np.zeros(A.shape, bool)
    if bolge == 'tum': M[y0:y1, x0:x1] = True
    elif bolge == 'ust': M[y0:y0 + h // 2, x0:x1] = True
    elif bolge == 'alt': M[y0 + h // 2:y1, x0:x1] = True
    elif bolge == 'sol': M[y0:y1, x0:x0 + w // 2] = True
    elif bolge == 'sag': M[y0:y1, x0 + w // 2:x1] = True
    elif bolge == 'orta30_yatay': M[y0 + round(h * .35):y0 + round(h * .65), x0:x1] = True
    elif bolge == 'orta30_dikey': M[y0:y1, x0 + round(w * .35):x0 + round(w * .65)] = True
    elif bolge.startswith('c_'):
        ya, yb = (y0, y0 + h // 2) if 'ust' in bolge else (y0 + h // 2, y1)
        xa, xb = (x0, x0 + w // 2) if bolge.endswith('sol') else (x0 + w // 2, x1)
        M[ya:yb, xa:xb] = True
    else: raise ValueError(bolge)
    return M


def tekrar(a8, M, fy, fx, oy, ox):
    """a8: uint8 (H,W,C). M bolgesinde (fy,fx) blok ortalamasi + en yakin komsu (yalniz bolge icindeki pikseller)."""
    ys, xs = np.nonzero(M); out = a8.copy()
    by, bx = (ys - oy) // fy, (xs - ox) // fx
    anah = (by - by.min()) * (bx.max() - bx.min() + 1) + (bx - bx.min())
    _, inv = np.unique(anah, return_inverse=True)
    t = np.zeros((inv.max() + 1, a8.shape[2])); n = np.bincount(inv).astype(np.float64)
    for c in range(a8.shape[2]): t[:, c] = np.bincount(inv, weights=a8[ys, xs, c].astype(np.float64))
    out[ys, xs] = np.round(t / n[:, None])[inv].astype(np.uint8)
    return out


# ------------------------------------------------------------------ Q4 adaylari: (R int16 kirpik, a alfa kirpik) -> deger
def _eq(R, a, eks):
    if eks: eq = np.all(R[:, 1:] == R[:, :-1], 2); m = (a[:, :-1] > 0.5) & (a[:, 1:] > 0.5)
    else: eq = np.all(R[1:] == R[:-1], 2).T; m = ((a[:-1] > 0.5) & (a[1:] > 0.5)).T
    return eq & m, m          # satir = dik eksen, sutun = cift konumu


def aday_eski(R, a):
    q = 0.0
    for eks in (1, 0):
        e2, m = _eq(R, a, eks); e, n = e2.sum(0), m.sum(0)
        for f in (2, 3):
            r = [e[p::f].sum() / max(n[p::f].sum(), 1) for p in range(f)]; q = max(q, max(r) - min(r))
    return q


def aday_v2(R, a, smin=2):
    q = 0.0
    for eks in (1, 0):
        e2, m = _eq(R, a, eks); e, n = e2.sum(0), m.sum(0); ok = n >= smin; poz = np.arange(len(n))
        for f in (2, 3):
            r = [float((e[ok & (poz % f == p)] / n[ok & (poz % f == p)]).mean()) if (ok & (poz % f == p)).any() else 0.0 for p in range(f)]
            q = max(q, max(r) - min(r))
    return q


def aday_b(R, a):            # Merkez karari B (10 Ara; sonra C4 ile degisti): sutun en az 4, esik 0.32. Uretim kapisi standee_kisisel.q4_blok
                             # (C4: sutun en az 2, esik 0.36, havuz sartiyla birlikte); bu aday yalniz deney kaydi icin kalir.
    return aday_v2(R, a, smin=4)


ADAYLAR = {'eski': aday_eski, 'v2': aday_v2, 'b': aday_b}


def adaylar(R, a):
    return {k: round(float(f(R, a)), 4) for k, f in ADAYLAR.items()}


def kirp(rgb8, A):
    H, W = A.shape; ys, xs = np.nonzero(A > 0.02)
    y0, y1, x0, x1 = max(0, ys.min() - 3), min(H, ys.max() + 4), max(0, xs.min() - 3), min(W, xs.max() + 4)
    return rgb8[y0:y1, x0:x1, :3].astype(np.int16), A[y0:y1, x0:x1]


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--kume', required=True, choices=['bozulma', 'temiz']); ap.add_argument('--out', required=True)
    ap.add_argument('--parca', default='1/1'); ap.add_argument('--hizli', action='store_true'); a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    mot = os.environ.get('MOTOR_KOK') or sys.exit('MOTOR_KOK gerekli')
    import standee_kisisel as K, siparis_cam_std as S, olcum_kisa_isim as OK_
    from PIL import Image, features
    V = os.path.join(KOK, 'standee_varlik'); T = tempfile.mkdtemp(); KAT = os.path.join(T, 'CANCER_LIBRA'); shutil.copytree(V, KAT)
    Mo = K.Motor(mot); Yz = K.Yuzey(mot)
    i_, n_ = (int(x) for x in a.parca.split('/'))
    P = (CIFTLER if a.kume == 'bozulma' else OK_.ciftler())[i_ - 1::n_]
    if a.hizli: P = P[:2]
    sat, t0, top, NPZ = [], time.time(), 0, {}       # NPZ: kirpiklar (yeni aday cevrimdisi degerlendirme icin)
    for n, (i1, i2) in enumerate(P, 1):
        try:
            r = S.kapilar('standee', 'CANCER_LIBRA', {'Name under Cancer': i1, 'Name under Libra': i2, 'Short message': TAG})
        except S.Kapi as e:
            sat.append(dict(isim=[i1, i2], kapi_oncesi=str(e)[:80])); continue
        im, _ = K.uret(Mo, Yz, KAT, V, r['isim1'], r['isim2'], r['mesaj'])
        y = os.path.join(T, '_o.png'); im.save(y, dpi=(K.DPI, K.DPI))
        AL = K.oge_alfalari(Mo, r['isim1'], r['isim2'], r['mesaj'])
        kap, q = K.dosya_kalitesi(y, Mo, KAT, r['isim1'], r['isim2'], r['mesaj'], Yz.de00, AL=AL)
        a8 = np.asarray(Image.open(y).convert('RGBA'))
        temiz = {o: adaylar(*kirp(a8, AL[o])) for o in AL}
        cid = f'{n}'
        for o in AL:
            Rk, ak = kirp(a8, AL[o]); NPZ[f'{cid}_{o}_a'] = ak.astype(np.float32); NPZ[f'{cid}_{o}_temiz'] = Rk.astype(np.uint8)
        sat.append(dict(isim=[i1, i2], cid=cid, durum='temiz', diger=sorted(kk for kk, v in kap.items() if not v and not kk.startswith('Q4')),
                        Q4=temiz, Q4_kod={o: q[o]['Q4_blok'] for o in AL}, Q4_kod_eski={o: q[o]['Q4_blok_eski'] for o in AL}))
        if a.kume == 'bozulma':
            isler = [(o, t, b) for o in AL for t in TURLER for b in BOLGELER] + [(o, t, b) for c, o, t, b in EK if c == (i1, i2)]
            for o, t, b in isler:
                b8 = tekrar(a8, bolge_maske(AL[o], b), *TURLER[t]); yb = os.path.join(T, '_b.png')
                Image.fromarray(b8, 'RGBA').save(yb, dpi=(K.DPI, K.DPI)); NPZ[f'{cid}_{o}_{t}_{b}'] = kirp(b8, AL[o])[0].astype(np.uint8)
                kb, qb = K.dosya_kalitesi(yb, Mo, KAT, r['isim1'], r['isim2'], r['mesaj'], Yz.de00, AL=AL)
                sat.append(dict(isim=[i1, i2], cid=cid, durum='bozuk', oge=o, tur=t, bolge=b,
                                diger=sorted(kk for kk, v in kb.items() if not v and not kk.startswith('Q4')),
                                Q4={oo: (adaylar(*kirp(b8, AL[oo])) if oo == o else temiz[oo]) for oo in AL},
                                Q4_kod={oo: qb[oo]['Q4_blok'] for oo in AL}))
                top += 1
        g = time.time() - t0
        print(f'ETA [{n}/{len(P)}] gecen {g:.0f} sn | kalan ~{g / n * (len(P) - n):.0f} sn | %{100 * n // len(P)} | bozuk {top}', flush=True)
    ad = f"DENEY_Q4_{a.kume}" + ('' if a.parca == '1/1' else '_' + a.parca.replace('/', '_')) + '.json'
    json.dump(dict(kume=a.kume, parca=a.parca, ortam=dict(python=platform.python_version(), raqm=features.version('raqm')),
                   turler=TURLER, bolgeler=BOLGELER, satirlar=sat), open(os.path.join(a.out, ad), 'w', encoding='utf-8'), ensure_ascii=False)
    np.savez_compressed(os.path.join(a.out, ad[:-5] + '.npz'), **NPZ)
    print('YAZILDI', ad, len(sat), flush=True)


if __name__ == '__main__':
    main()
