#!/usr/bin/env python3
"""15 sn poster videosu: ilk ve son kare = kapak, krem acilis yok (Serdar karari 9-10 Ara 2026, Merkez gorevi).

Kaynak: mevcut 24 sn video (720 kare, 30 fps, 1080x1920). Olcum (3a6e0a0aab524f34.mp4, cv2):
  kare 0-36 krem acilis, 37-44 gecis, 45 ilk tam lacivert kare; bitis karti 360'tan (12.0 sn) itibaren tam ve duragan.
  "Two signs / Your shared symbol" (ust yazi, satir 264-420) kaynak 45-75 tam, 76-99 soner.
  Isimler + "Your names, your message" (alt yazi, satir 1110-1310) kaynak 112-178 tam, 118-160 duragan.
  Kaynak 75 ile 140 satir 1080-1110 ve 1320 alti arka planda ayni (ortalama fark < 1, p99.9 <= 5).
  Duvarda poster: kaynak 204-222 belirir, 222-289 duvar isigi acilir + uzaklasma, 290-310 duragan, 311-330 lacivertle soner.
Cikti v5 (450 kare = 15.0 sn; Serdar 10 Ara: "alttaki yazi gec gorunuyor, iki yazi ayni anda girsin ve sonsun, en az 4 sn;
8. saniyedeki gecis cok sert, tum gecisler ayni yumusaklikta"):
  B = yazi sahnesi: kaynak 75 (ust yazi + sembol) satir < 1080, kaynak 140 (alt yazi) satir >= 1100, 1080-1100 yumusak dikis.
  Iki yazi ayni katmanda: ayni giris karesi, ayni cikis karesi, ayni gecis suresi (yapi geregi).
  0-17    kapak (0.6 sn)
  18-53   kapak -> B capraz gecis (1.2 sn)
  54-173  B tam (4.0 sn)
  174-209 B -> duvarda poster capraz gecis (1.2 sn); poster katmani kaynak 228 -> 310, 132 karede yavas (duvar isigi yavasca acilir) (kesirli, iki kare harmani)
  210-269 duvarda poster (2.0 sn)
  270-305 poster -> lacivert (kaynak 330 sabit) capraz gecis (1.2 sn)
  306-398 kaynak 330-422 (Make it yours kaynagin kendi belirmesiyle; v4 ile ayni)
  399-434 kaynak 423-458 -> kapak capraz gecis (1.2 sn; v4 ile ayni)
  435-449 kapak (0.5 sn); son kare = kapak
Tum capraz gecisler 36 kare, smootherstep (bas/son hiz ve ivme 0).
Kullanim:
  video15_kapak.py --kaynak K.mp4 --kapak K.jpg --raw -          # ham BGR kareleri stdout'a (ffmpeg'e boru)
  video15_kapak.py --kaynak K.mp4 --kapak K.jpg --kareler DIR     # yerel kontrol: secili kareler JPG + olcum json
"""
import argparse, json, os, sys
import numpy as np, cv2

N, GEC = 450, 36
B_GIR, B_CIK, P_CIK, MIY_BAS, SON_GEC_BAS, SON_KAPAK = 18, 174, 270, 306, 399, 435
POSTER_T0, POSTER_T1 = 228.0, 310.0           # poster katmani kaynak zamani, cikti B_CIK..MIY_BAS-1 boyunca dogrusal
UST_SATIR, ALT_SATIR = (240, 420), (1100, 1320)  # yazi olcum bolgeleri
DIKIS = (1080, 1100)                           # B dikis bandi
SABIT = (75, 120, 140, 330)                    # onceden okunan kaynak kareleri


def ease(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * x * (x * (6 * x - 15) + 10)


def poster_t(f):
    return round(POSTER_T0 + (f - B_CIK) * (POSTER_T1 - POSTER_T0) / (MIY_BAS - 1 - B_CIK), 3)


def plan(f):
    """cikti karesi -> [(katman, agirlik)]; katman: 'kapak' | 'B' | kaynak zamani (float, kesirli ise harman)."""
    e = lambda bas: ease((f - bas + 1) / (GEC + 1))
    if f < B_GIR:
        return [('kapak', 1.0)]
    if f < B_GIR + GEC:
        return [('kapak', 1 - e(B_GIR)), ('B', e(B_GIR))]
    if f < B_CIK:
        return [('B', 1.0)]
    if f < B_CIK + GEC:
        return [('B', 1 - e(B_CIK)), (poster_t(f), e(B_CIK))]
    if f < P_CIK:
        return [(poster_t(f), 1.0)]
    if f < MIY_BAS:
        return [(poster_t(f), 1 - e(P_CIK)), ('S330', e(P_CIK))]
    k = 330 + (f - MIY_BAS)
    if f < SON_GEC_BAS:
        return [(float(k), 1.0)]
    if f < SON_KAPAK:
        return [(float(k), 1 - e(SON_GEC_BAS)), ('kapak', e(SON_GEC_BAS))]
    return [('kapak', 1.0)]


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


def sabit_kareler(yol):
    s = {}
    for i, fr in kaynak_akis(yol):
        if i in SABIT:
            s[i] = fr.astype(np.float32)
    return s


def b_sahnesi(s):
    """Ust yazi + sembol kaynak 75'ten, alt yazi kaynak 140'tan; dikis bandinda dogrusal gecis."""
    a, b = s[75], s[140]
    y0, y1 = DIKIS
    w = np.zeros((1920, 1, 1), np.float32)
    w[y0:y1, 0, 0] = (np.arange(y0, y1) - y0 + 0.5) / (y1 - y0)
    w[y1:] = 1.0
    if float(np.abs(a[y0:y1] - b[y0:y1]).mean()) > 2.0:
        sys.exit('DUR: dikis bandinda kaynak 75 ve 140 arka plani farkli')
    m = a.reshape(-1, 3).mean(0)
    if not (m[2] < 20 and m[0] > 20):
        sys.exit(f'DUR: kaynak 75 lacivert degil BGR={m}')
    return a * (1 - w) + b * w


def kareler(kaynak, kap, s=None):
    """Cikti karelerini sirayla uretir; kaynak zamanlari artan oldugu icin akisli, sabit katmanlar onceden okunur."""
    s = s or sabit_kareler(kaynak)
    kat = {'kapak': kap.astype(np.float32), 'B': b_sahnesi(s), 'S330': s[330]}
    akis = kaynak_akis(kaynak)
    son, onceki_kare = None, None
    for f in range(N):
        top = np.zeros((1920, 1080, 3), np.float32)
        for k, w in plan(f):
            if w <= 0:
                continue
            if isinstance(k, str):
                top += kat[k] * w
                continue
            a = int(np.floor(k)); kes = float(k) - a
            gerek = a + 1 if kes > 1e-6 else a
            while son is None or son[0] < gerek:
                onceki_kare, son = son, next(akis)
            if kes > 1e-6:
                if onceki_kare is None or onceki_kare[0] != a or son[0] != a + 1:
                    sys.exit(f'DUR: harman icin kareler yok {k}')
                fr = onceki_kare[1].astype(np.float32) * (1 - kes) + son[1].astype(np.float32) * kes
            elif son[0] == a:
                fr = son[1].astype(np.float32)
            elif onceki_kare is not None and onceki_kare[0] == a:
                fr = onceki_kare[1].astype(np.float32)
            else:
                sys.exit(f'DUR: kaynak sirasi bozuk {son[0]} != {k}')
            top += fr * w
        yield f, np.clip(top + 0.5, 0, 255).astype(np.uint8)


def yazi_opaklik(fr, bolge, maske, zemin, tam_fark):
    """Yazi pikselleri ile yakin zemin piksellerinin parlaklik farki / B sahnesindeki fark (1 = tam, 0 = yok)."""
    g = cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY).astype(np.float32)[bolge[0]:bolge[1], 100:980]
    return float((g[maske].mean() - g[zemin].mean()) / tam_fark)


def yazi_olcer(s, B):
    """Ust ve alt yazi icin maske: B'de yazi var, yazisiz referansta yok (ust: kaynak 120, alt: kaynak 75)."""
    gri = lambda x: cv2.cvtColor(np.clip(x, 0, 255).astype(np.uint8), cv2.COLOR_BGR2GRAY).astype(np.float32)
    gb, o = gri(B), {}
    for ad, bolge, ref in (('ust', UST_SATIR, s[120]), ('alt', ALT_SATIR, s[75])):
        b = gb[bolge[0]:bolge[1], 100:980]; r = gri(ref)[bolge[0]:bolge[1], 100:980]
        maske = (b - r) > 60; zemin = np.abs(b - r) < 3
        if maske.sum() < 500 or zemin.sum() < 5000:
            sys.exit(f'DUR: {ad} yazi maskesi kucuk ({maske.sum()}, {zemin.sum()})')
        o[ad] = (bolge, maske, zemin, float(b[maske].mean() - b[zemin].mean()))
    return o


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
    s = sabit_kareler(g.kaynak)
    olc = yazi_olcer(s, b_sahnesi(s))
    kapf = kap.astype(np.float32)
    os.makedirs(g.kareler, exist_ok=True)
    sec = {0, 17, 30, 54, 120, 173, 185, 192, 200, 209, 230, 269, 285, 305, 320, 336, 398, 417, 434, 435, 449}
    onceki, fark, ilk, son, yazi = None, [], None, None, {'ust': [], 'alt': []}
    for f, fr in kareler(g.kaynak, kap, s):
        x = cv2.resize(fr, (270, 480), interpolation=cv2.INTER_AREA).astype(np.float32)
        if onceki is not None:
            fark.append(float(np.abs(x - onceki).mean()))
        onceki = x
        for ad in yazi:
            yazi[ad].append(yazi_opaklik(fr, *olc[ad]))
        if f in sec:
            cv2.imwrite(os.path.join(g.kareler, f'k{f:03d}.jpg'), fr, [cv2.IMWRITE_JPEG_QUALITY, 90])
        if f == 0:
            ilk = float(np.abs(fr.astype(np.float32) - kapf).max())
        if f == N - 1:
            son = float(np.abs(fr.astype(np.float32) - kapf).max())
    r = {'kare': len(fark) + 1, 'ilk_kare_kapak_max_fark': ilk, 'son_kare_kapak_max_fark': son, 'cikti_ardisik_fark_max': max(fark),
         'cikti_ardisik_fark_max_kare': int(np.argmax(fark)) + 1,
         'sn7_9_ardisik_fark_max': max(fark[209:269]), 'ardisik_fark': [round(v, 3) for v in fark]}
    for ad, o in yazi.items():
        bit = MIY_BAS  # poster/lacivert sonrasi yazi olcumu degil
        tam = [f for f in range(bit) if o[f] >= 0.9]; gor = [f for f in range(bit) if o[f] >= 0.1]
        r['yazi_' + ad] = {'tam_ilk_kare': tam[0], 'tam_son_kare': tam[-1], 'gorunur_ilk_kare': gor[0], 'gorunur_son_kare': gor[-1],
                           'tam_sure_sn': round(len(tam) / 30, 2), 'tam_kesintisiz': tam == list(range(tam[0], tam[-1] + 1)),
                           'oran': [round(v, 3) for v in o[:bit]]}
    json.dump(r, open(os.path.join(g.kareler, 'olcum.json'), 'w'), indent=1)
    print(json.dumps({k: v for k, v in r.items() if k not in ('ardisik_fark',) and not k.startswith('yazi')}))
    for ad in yazi:
        print(ad, json.dumps({k: v for k, v in r['yazi_' + ad].items() if k != 'oran'}))


if __name__ == '__main__':
    main()
