#!/usr/bin/env python3
"""15 sn poster videosu: ilk ve son kare = kapak, krem acilis yok (Serdar karari 9-10 Ara 2026, Merkez gorevi).

Kaynak: mevcut 24 sn video (720 kare, 30 fps, 1080x1920). Olcum (3a6e0a0aab524f34.mp4, cv2):
  kare 0-36 krem acilis, 37-44 gecis, 45 ilk tam lacivert kare; bitis karti 360'tan (12.0 sn) itibaren tam ve duragan.
Cikti (450 kare = 15.0 sn), cikti karesi f -> kaynak karesi f + 27 (ORTA bolum, ses de 0.9 sn kaydirilir, senkron):
  0-17    kapak (0.6 sn)
  18-53   kapak -> kaynak 45-80 yumusak capraz gecis (1.2 sn, smootherstep egrisi)
  54-398  kaynak 81-425 (Two signs, isimler, duvarda poster, lacivert, Make it yours)
  399-434 kaynak 426-461 (duragan bitis karti) -> kapak yumusak capraz gecis (1.2 sn)
  435-449 kapak (0.5 sn); son kare = kapak
v3 (10 Ara, Serdar: "gecisler daha yumusak"): gecis 15 -> 36 kare, kosinus -> smootherstep (bas/son hiz ve ivme 0).
Kullanim:
  video15_kapak.py --kaynak K.mp4 --kapak K.jpg --raw -          # ham BGR kareleri stdout'a (ffmpeg'e boru)
  video15_kapak.py --kaynak K.mp4 --kapak K.jpg --kareler DIR     # yerel kontrol: secili kareler JPG + olcum json
"""
import argparse, json, os, sys
import numpy as np, cv2

N, KAY, BAS_K, GEC, SON_GEC_BAS = 450, 27, 18, 36, 399


def ease(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * x * (x * (6 * x - 15) + 10)


def plan(f):
    """cikti karesi -> (kaynak karesi ya da None, kapak agirligi)"""
    if f < BAS_K:
        return None, 1.0
    if f < BAS_K + GEC:
        return f + KAY, 1.0 - ease((f - BAS_K + 1) / (GEC + 1))
    if f < SON_GEC_BAS:
        return f + KAY, 0.0
    if f < SON_GEC_BAS + GEC:
        return f + KAY, ease((f - SON_GEC_BAS + 1) / (GEC + 1))
    return None, 1.0


def kaynak_akis(yol):
    """Kaynak kareleri sirayla (bellekte tek kare); 720 kare, 1080x1920 degilse DUR."""
    cap = cv2.VideoCapture(yol)
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)); w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)); h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    if (n, w, h) != (720, 1080, 1920):
        sys.exit(f'DUR: kaynak 720 kare 1080x1920 degil ({n}, {w}x{h})')
    i = 0
    while True:
        ok, fr = cap.read()
        if not ok:
            break
        yield i, fr
        i += 1
    if i != 720:
        sys.exit(f'DUR: kaynaktan {i} kare okundu')


def kareler(kaynak, kap):
    """Cikti karelerini sirayla uretir (kaynak sirasi artan oldugu icin akisli)."""
    kapf = kap.astype(np.float32)
    akis = kaynak_akis(kaynak)
    son = None
    for f in range(N):
        k, w = plan(f)
        if k is None:
            yield f, kap
            continue
        while son is None or son[0] < k:
            son = next(akis)
        if son[0] != k:
            sys.exit(f'DUR: kaynak sirasi bozuk {son[0]} != {k}')
        fr = son[1]
        if k == 45:
            m = fr.reshape(-1, 3).mean(0)
            if not (m[2] < 20 and m[0] > 20):
                sys.exit(f'DUR: kaynak 45 lacivert degil BGR={m}')
        if w <= 0:
            yield f, fr
        else:
            yield f, np.clip(fr.astype(np.float32) * (1 - w) + kapf * w + 0.5, 0, 255).astype(np.uint8)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--kaynak', required=True); ap.add_argument('--kapak', required=True)
    ap.add_argument('--raw'); ap.add_argument('--kareler')
    g = ap.parse_args()
    kap = cv2.imread(g.kapak)
    if kap is None:
        sys.exit('DUR: kapak okunamadi')
    if kap.shape != (1920, 1080, 3):
        sys.exit(f'DUR: kapak 1080x1920 degil {kap.shape}')
    if g.raw:
        out = sys.stdout.buffer
        for f, fr in kareler(g.kaynak, kap):
            out.write(fr.tobytes())
        out.flush()
        return
    kapf = kap.astype(np.float32)
    os.makedirs(g.kareler, exist_ok=True)
    sec = {0, 17, 18, 24, 30, 36, 42, 48, 53, 54, 60, 198, 318, 333, 398, 399, 405, 411, 417, 423, 429, 434, 435, 449}
    onceki, fark, ilk, son = None, [], None, None
    for f, fr in kareler(g.kaynak, kap):
        x = cv2.resize(fr, (270, 480), interpolation=cv2.INTER_AREA).astype(np.float32)
        if onceki is not None:
            fark.append(float(np.abs(x - onceki).mean()))
        onceki = x
        if f in sec:
            cv2.imwrite(os.path.join(g.kareler, f'k{f:03d}.jpg'), fr, [cv2.IMWRITE_JPEG_QUALITY, 90])
        if f == 0:
            ilk = float(np.abs(fr.astype(np.float32) - kapf).max())
        if f == N - 1:
            son = float(np.abs(fr.astype(np.float32) - kapf).max())
    kf, p = [], None
    for i, fr in kaynak_akis(g.kaynak):
        if i < 45:
            continue
        x = cv2.resize(fr, (270, 480), interpolation=cv2.INTER_AREA).astype(np.float32)
        if p is not None:
            kf.append(float(np.abs(x - p).mean()))
        p = x
    r = {'kare': len(fark) + 1, 'ilk_kare_kapak_max_fark': ilk, 'son_kare_kapak_max_fark': son, 'cikti_ardisik_fark_max': max(fark),
         'cikti_ardisik_fark_max_kare': int(np.argmax(fark)) + 1, 'kaynak_ardisik_fark_max_45_sonrasi': max(kf),
         'gecis_bas_fark': fark[BAS_K - 1:BAS_K + GEC], 'gecis_son_fark': fark[SON_GEC_BAS - 1:SON_GEC_BAS + GEC]}
    json.dump(r, open(os.path.join(g.kareler, 'olcum.json'), 'w'), indent=1)
    print(json.dumps({k: v for k, v in r.items() if 'gecis' not in k}))


if __name__ == '__main__':
    main()
