#!/usr/bin/env python3
"""15 sn poster videosu: ilk ve son kare = kapak, krem acilis yok (Serdar karari 9-10 Ara 2026, Merkez gorevi).

Kaynak: mevcut 24 sn video (720 kare, 30 fps, 1080x1920). Olcum (3a6e0a0aab524f34.mp4, cv2):
  kare 0-36 krem acilis, 37-44 gecis, 45 ilk tam lacivert kare; bitis karti 360'tan (12.0 sn) itibaren tam ve duragan.
Kaynak olcumu (v4, cv2; ust yazi bolgesi y240-420 x250-830, 99.5. yuzdelik parlaklik):
  "Two signs / Your shared symbol" kaynak 45-75 tam (~214), 76-99 soner (0.8 sn), 100'de yok. Ortak sembol kaynak 45'te tamam.
  Isimler (POPPY oo WYATT) 112-178 tam, kaynak 118-160 duragan (ardisik fark < 0.1). Bitis karti 360'tan tam ve duragan.
Cikti v4 (450 kare = 15.0 sn; Serdar 10 Ara: "Two signs your shared symbol ifadesi cok erken sonlaniyor"):
  0-17    kapak (0.6 sn)
  18-161  kaynak 45-75, sonra kaynak 75 sabit (113 kare); 18-53 kapaktan yumusak capraz gecis (1.2 sn, smootherstep)
          -> yazi 54-161 TAM gorunur (3.6 sn; sembol tamamlandiktan sonra 3.6 sn)
  162-185 kaynak 76-99: yazi yumusak soner (0.8 sn, kaynagin kendi sonmesi)
  186-231 isimler: kaynak 100-145 (isimler 112'den tam; 1.1 sn tam)
  232-305 duvarda poster + isimlerin sonmesi: kaynak 146.0-329.x, 74 kare, hareket esit dagitilmis kesirli zaman (POSTER_DUGUM)
  306-335 kaynak 330-359 (lacivert, Make it yours belirir)
  336-398 kaynak 360-422 Make it yours TAM (2.1 sn)
  399-434 kaynak 423-458 -> kapak yumusak capraz gecis (1.2 sn)
  435-449 kapak (0.5 sn); son kare = kapak
v3 (10 Ara, Serdar: "gecisler daha yumusak"): gecis 15 -> 36 kare, kosinus -> smootherstep (bas/son hiz ve ivme 0).
Kullanim:
  video15_kapak.py --kaynak K.mp4 --kapak K.jpg --raw -          # ham BGR kareleri stdout'a (ffmpeg'e boru)
  video15_kapak.py --kaynak K.mp4 --kapak K.jpg --kareler DIR     # yerel kontrol: secili kareler JPG + olcum json
"""
import argparse, json, os, sys
import numpy as np, cv2

N, BAS_K, GEC, SON_GEC_BAS = 450, 18, 36, 399
YAZI_TAM, YAZI_SON = (54, 161), (162, 185)  # olcum/rapor icin cikti kare araliklari


# Duvarda poster bolumu (kaynak 146.0 -> 330.0, 74 cikti karesi): hareket esit dagitilir (kaynak ardisik farki + 0.35 taban,
# birikimli egri esit bolundu; LEO_LIBRA kaynaginda olculdu, sosyal_tiktok_plan/ornek/v4_harita.py). Kesirli kaynak zamani iki
# komsu karenin dogrusal harmaniyla uretilir. Olcum: cikti ardisik farki en cok 6.4 (kaynagin kendi en buyugu 6.86).
POSTER_DUGUM = [[0, 146.0], [2, 168.48], [4, 184.46], [6, 199.54], [8, 218.35], [10, 227.97], [12, 233.87], [14, 238.94], [16, 243.37], [18, 247.18], [20, 250.55], [22, 253.76], [24, 256.74], [26, 259.59], [28, 262.34], [30, 264.98], [32, 267.76], [34, 270.46], [36, 273.31], [38, 276.23], [40, 279.35], [42, 282.67], [44, 286.6], [46, 291.65], [48, 302.42], [50, 310.3], [52, 312.69], [54, 314.59], [56, 316.22], [58, 317.73], [60, 319.16], [62, 320.54], [64, 321.91], [66, 323.33], [68, 324.79], [70, 326.31], [72, 328.02], [74, 330.0]]


def _kaynak_dizisi():
    d = list(range(45, 76)) + [75] * 113 + list(range(76, 100)) + list(range(100, 146))
    xs, ys = [a for a, _ in POSTER_DUGUM], [b for _, b in POSTER_DUGUM]
    d += [round(float(np.interp(i, xs, ys)), 3) for i in range(74)]
    d += list(range(330, 360)) + list(range(360, 423)) + list(range(423, 459))
    return d


KAYNAK = _kaynak_dizisi()  # cikti karesi BAS_K+i -> kaynak zamani KAYNAK[i] (kesirli ise iki kare harmani)
assert len(KAYNAK) == SON_GEC_BAS + GEC - BAS_K and all(b >= a for a, b in zip(KAYNAK, KAYNAK[1:])), 'kaynak dizisi bozuk'


def ease(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * x * (x * (6 * x - 15) + 10)


def plan(f):
    """cikti karesi -> (kaynak karesi ya da None, kapak agirligi)"""
    if f < BAS_K:
        return None, 1.0
    k = KAYNAK[f - BAS_K] if f < SON_GEC_BAS + GEC else None
    if f < BAS_K + GEC:
        return k, 1.0 - ease((f - BAS_K + 1) / (GEC + 1))
    if f < SON_GEC_BAS:
        return k, 0.0
    if f < SON_GEC_BAS + GEC:
        return k, ease((f - SON_GEC_BAS + 1) / (GEC + 1))
    return None, 1.0


def yazi_olc(fr):
    """Ust yazi bolgesi ("Two signs / Your shared symbol") parlakligi: gri, y240-420 x250-830, 99.5. yuzdelik."""
    g = cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY)[240:420, 250:830]
    return float(np.percentile(g, 99.5))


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
    son, onceki_kare = None, None
    for f in range(N):
        k, w = plan(f)
        if k is None:
            yield f, kap
            continue
        a = int(np.floor(k)); kes = float(k) - a
        gerek = a + 1 if kes > 1e-6 else a
        while son is None or son[0] < gerek:
            onceki_kare, son = son, next(akis)
        if kes > 1e-6:
            if onceki_kare is None or onceki_kare[0] != a or son[0] != a + 1:
                sys.exit(f'DUR: harman icin kareler yok {k}')
            fr = np.clip(onceki_kare[1].astype(np.float32) * (1 - kes) + son[1].astype(np.float32) * kes + 0.5, 0, 255).astype(np.uint8)
        elif son[0] == a:
            fr = son[1]
        elif onceki_kare is not None and onceki_kare[0] == a:
            fr = onceki_kare[1]
        else:
            sys.exit(f'DUR: kaynak sirasi bozuk {son[0]} != {k}')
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
    sec = {0, 17, 30, 54, 100, 161, 170, 178, 185, 200, 230, 245, 260, 280, 305, 320, 336, 398, 405, 417, 429, 434, 435, 449}
    onceki, fark, ilk, son, yazi = None, [], None, None, []
    for f, fr in kareler(g.kaynak, kap):
        x = cv2.resize(fr, (270, 480), interpolation=cv2.INTER_AREA).astype(np.float32)
        if onceki is not None:
            fark.append(float(np.abs(x - onceki).mean()))
        onceki = x
        yazi.append(yazi_olc(fr))
        if f in sec:
            cv2.imwrite(os.path.join(g.kareler, f'k{f:03d}.jpg'), fr, [cv2.IMWRITE_JPEG_QUALITY, 90])
        if f == 0:
            ilk = float(np.abs(fr.astype(np.float32) - kapf).max())
        if f == N - 1:
            son = float(np.abs(fr.astype(np.float32) - kapf).max())
    kf, p, ref = [], None, {}
    for i, fr in kaynak_akis(g.kaynak):
        if i in (60, 120):
            ref[i] = yazi_olc(fr)
        if i < 45:
            continue
        x = cv2.resize(fr, (270, 480), interpolation=cv2.INTER_AREA).astype(np.float32)
        if p is not None:
            kf.append(float(np.abs(x - p).mean()))
        p = x
    r = {'kare': len(fark) + 1, 'ilk_kare_kapak_max_fark': ilk, 'son_kare_kapak_max_fark': son, 'cikti_ardisik_fark_max': max(fark),
         'cikti_ardisik_fark_max_kare': int(np.argmax(fark)) + 1, 'kaynak_ardisik_fark_max_45_sonrasi': max(kf),
         'gecis_bas_fark': fark[BAS_K - 1:BAS_K + GEC], 'gecis_son_fark': fark[SON_GEC_BAS - 1:SON_GEC_BAS + GEC]}
    oran = [(y - ref[120]) / (ref[60] - ref[120]) for y in yazi]  # 1 = kaynaktaki tam yazi, 0 = yazi yok
    # yalniz poster bolumunden once (kare < 232): sonra duvar isigi ayni bolgeye girer, yazi olcumu degil
    tam = [f for f, o in enumerate(oran[:232]) if o >= 0.9]
    gor = [f for f, o in enumerate(oran[:232]) if o >= 0.1]
    r['yazi'] = {'tam_ilk_sn': round(tam[0] / 30, 2), 'tam_son_sn': round((tam[-1] + 1) / 30, 2), 'tam_sure_sn': round(len(tam) / 30, 2),
                 'gorunur_ilk_sn': round(gor[0] / 30, 2), 'gorunur_son_sn': round((gor[-1] + 1) / 30, 2),
                 'tam_kesintisiz': tam == list(range(tam[0], tam[-1] + 1)), 'oran_10_karede': [round(o, 2) for o in oran[::10]]}
    json.dump(r, open(os.path.join(g.kareler, 'olcum.json'), 'w'), indent=1)
    print(json.dumps({k: v for k, v in r.items() if 'gecis' not in k and k != 'yazi'}))
    print(json.dumps({k: v for k, v in r['yazi'].items() if k != 'oran_10_karede'}))


if __name__ == '__main__':
    main()
