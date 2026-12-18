# Altin doku denetimi (18 Ara 2026): gorseldeki altin ogeleri ayirir, her ogeyi buyuk sembolle kiyaslar.
# Oge ayirma: zemin (kutu kenari ortancasi) Lab uzakligi > ESIK -> maske; bilesenler: halka (ince, genis kutu), sembol (en buyuk),
# sembol alti satirlar: ilk satir 'burc' (+ ortada sonsuz), yazi satirlari: sondan ikinci 'isimler', son 'mesaj' (tek yazi satiri: 'isimler'),
# satir ortasindaki bilesen 'sonsuz'; sembol ustu / satir disi kucuk bilesen 'yildiz'.
# Olcu (oge cekirdegi = zemin uzakliginin oge icindeki ust %40'i): Lab ortanca, dE00(oge, sembol), L yayilimi (P90-P10) ve oran.
import sys, json, os, numpy as np, cv2
from PIL import Image
from skimage.color import rgb2lab, deltaE_ciede2000
Image.MAX_IMAGE_PIXELS = None
ESIK_B = 12.0


def ayir(a):
    lab = rgb2lab(a / 255.0)
    h, w = a.shape[:2]; k = max(3, int(0.02 * min(h, w)))
    bg = np.median(lab[::4, ::4].reshape(-1, 3), 0)
    d = lab[..., 2] - bg[2]                                                # altin = zeminden sari yonde ayrilan (b* farki)
    C = np.hypot(lab[..., 1], lab[..., 2])
    m = ((d > ESIK_B) & (lab[..., 2] > 12) & (C > 14) & (lab[..., 0] > 15)).astype(np.uint8)
    n, L, st, cen = cv2.connectedComponentsWithStats(m, 8)
    R = {}
    ids = list(range(1, n))
    halka = [i for i in ids if st[i, 2] > 0.35 * w and st[i, 4] < 0.06 * st[i, 2] * st[i, 3]]
    if halka: R['halka'] = np.isin(L, halka)
    kalan = [i for i in ids if i not in halka]
    if not kalan: return R, lab, d, bg
    s = max(kalan, key=lambda i: st[i, 4]); R['sembol'] = L == s
    sy1 = st[s, 1] + st[s, 3]; amin = max(3, int(2e-4 * st[s, 4]))
    alt = sorted([i for i in kalan if i != s and st[i, 1] > sy1 and st[i, 4] >= amin], key=lambda i: st[i, 1])
    sat = []
    for i in alt:
        if sat and st[i, 1] <= sat[-1]['y1'] - 0.3 * (sat[-1]['y1'] - sat[-1]['y0']):
            sat[-1]['i'].append(i); sat[-1]['y1'] = max(sat[-1]['y1'], st[i, 1] + st[i, 3])
        else:
            sat.append({'i': [i], 'y0': st[i, 1], 'y1': st[i, 1] + st[i, 3]})
    sat = [q for q in sat if sum(st[i, 4] for i in q['i']) >= 0.003 * st[s, 4]]
    yildiz = [i for i in kalan if i != s and st[i, 4] < 0.003 * st[s, 4] and not any(i in q['i'] for q in sat)]
    sx = st[s, 0] + st[s, 2] / 2
    sonsuz = []
    for q in sat:
        orta = [i for i in q['i'] if abs(cen[i][0] - sx) < 0.05 * w and st[i, 2] > 1.3 * st[i, 3]]
        if orta and len(q['i']) >= 3:
            sonsuz += orta; q['i'] = [i for i in q['i'] if i not in orta]
    if sonsuz: R['sonsuz'] = np.isin(L, sonsuz)
    yazi = [q for q in sat if len(q['i']) >= 4]
    burc = [q for q in sat if len(q['i']) < 4 and (not yazi or q['y0'] < yazi[0]['y0'])]
    if burc: R['burc'] = np.isin(L, [i for q in burc for i in q['i']])
    if len(yazi) >= 2:
        R['isimler'] = np.isin(L, yazi[-2]['i']); R['mesaj'] = np.isin(L, yazi[-1]['i'])
    elif len(yazi) == 1:
        R['isimler'] = np.isin(L, yazi[0]['i'])
    if yildiz: R['yildiz'] = np.isin(L, yildiz)
    return R, lab, d, bg


def ozet(lab, d, mk):
    if mk.sum() < 30: return None
    dd = d[mk]; c = dd >= np.percentile(dd, 60)
    p = lab[mk][c]
    med = np.median(p, 0); Lp = p[:, 0]
    return dict(n=int(mk.sum()), lab=[round(float(x), 2) for x in med], L_yayilim=round(float(np.percentile(Lp, 90) - np.percentile(Lp, 10)), 2),
                L_std=round(float(Lp.std()), 2), C=round(float(np.hypot(med[1], med[2])), 2))


def lin(x):
    x = x / 255.0
    return np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4)


def yon(a, mk):
    """Kapsamadan bagimsiz renk yonu: dogrusal RGB'de piksel - yerel zemin = alfa * (altin - zemin); yon alfadan bagimsiz.
    Yerel zemin: oge maskesinin 6-14 px cevre bandi (maske disi) ortancasi. Donus: birim yon (ortanca) + guc ust %50 pikselleri."""
    if mk.sum() < 30: return None
    m8 = mk.astype(np.uint8)
    band = cv2.dilate(m8, np.ones((29, 29), np.uint8)).astype(bool) & ~cv2.dilate(m8, np.ones((13, 13), np.uint8)).astype(bool)
    if band.sum() < 30: return None
    L = lin(a)
    B = np.median(L[band], 0)
    v = L[mk] - B; g = np.linalg.norm(v, axis=1)
    v = v[g >= np.percentile(g, 50)]; v = v / np.linalg.norm(v, axis=1, keepdims=True)
    u = np.median(v, 0); return u / np.linalg.norm(u)


def olc(a):
    R, lab, d, bg = ayir(a)
    S = {k: ozet(lab, d, m) for k, m in R.items()}
    S = {k: v for k, v in S.items() if v}
    Y = {k: yon(a, R[k]) for k in S}
    if Y.get('sembol') is not None:
        for k, v in S.items():
            if Y.get(k) is not None:
                v['yon'] = [round(float(x), 4) for x in Y[k]]
                v['yon_aci_sembol'] = round(float(np.degrees(np.arccos(np.clip(np.dot(Y[k], Y['sembol']), -1, 1)))), 2)
    if 'sembol' in S:
        ref = np.array(S['sembol']['lab'])
        for k, v in S.items():
            v['dE00_sembol'] = round(float(deltaE_ciede2000(ref[None], np.array(v['lab'])[None])[0]), 2)
            v['doku_orani'] = round(v['L_yayilim'] / max(S['sembol']['L_yayilim'], 1e-6), 2)
    return dict(zemin_lab=[round(float(x), 1) for x in bg], ogeler=S), R


def pafta(a, R, yol, boy=360):
    """oge kirpimlari (tam boy, 1:1 piksel) yan yana: her oge kutusu, ayni yukseklige olceklenmez; buyukse ortadan kirpilir"""
    parca = []
    for k in ('sembol', 'halka', 'burc', 'sonsuz', 'isimler', 'mesaj', 'yildiz'):
        if k not in R: continue
        ys, xs = np.where(R[k])
        if k == 'halka':
            y0, x0 = ys.min(), int(np.median(xs[ys < ys.min() + 5])) - boy // 2
            y1, x1 = y0 + boy, x0 + boy
        elif k == 'sembol':
            cy, cx = int(np.median(ys)), int(np.median(xs)); y0, x0 = cy - boy // 2, cx - boy // 2; y1, x1 = y0 + boy, x0 + boy
        else:
            y0, y1, x0, x1 = ys.min() - 6, ys.max() + 7, xs.min() - 6, xs.max() + 7
            if y1 - y0 > boy: y1 = y0 + boy
            if x1 - x0 > 3 * boy: c_ = (x0 + x1) // 2; x0, x1 = c_ - 3 * boy // 2, c_ + 3 * boy // 2
        y0, x0 = max(0, y0), max(0, x0)
        p = a[y0:y1, x0:x1].astype(np.uint8)
        parca.append((k, p))
    if not parca: return
    H = max(p.shape[0] for _, p in parca) + 30; W = sum(p.shape[1] + 10 for _, p in parca)
    t = np.full((H, W, 3), 255, np.uint8); x = 0
    for k, p in parca:
        t[30:30 + p.shape[0], x:x + p.shape[1]] = p
        cv2.putText(t, k, (x + 2, 22), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 0, 0), 2); x += p.shape[1] + 10
    Image.fromarray(t).save(yol, quality=92)


if __name__ == '__main__':
    yol, kutu, cik = sys.argv[1], sys.argv[2], sys.argv[3]
    a = np.asarray(Image.open(yol).convert('RGB')).astype(np.float32)
    if kutu != '-':
        x0, y0, x1, y1 = map(int, kutu.split(',')); a = a[y0:y1, x0:x1]
    S, R = olc(a)
    S['dosya'] = yol; S['kutu'] = kutu
    os.makedirs(os.path.dirname(cik) or '.', exist_ok=True)
    json.dump(S, open(cik + '.json', 'w'), indent=1)
    pafta(a, R, cik + '_kirpim.jpg')
    # maske goruntusu (renkli oge haritasi) denetim icin
    renk = {'sembol': (255, 0, 0), 'halka': (0, 255, 0), 'burc': (0, 0, 255), 'sonsuz': (255, 255, 0), 'isimler': (255, 0, 255), 'mesaj': (0, 255, 255), 'yildiz': (255, 255, 255)}
    mm = np.zeros(a.shape, np.uint8)
    for k, m in R.items(): mm[m] = renk[k]
    sc = 1500 / max(a.shape[:2])
    Image.fromarray(cv2.resize(mm, None, fx=sc, fy=sc, interpolation=cv2.INTER_NEAREST) if sc < 1 else mm).save(cik + '_maske.png')
    print(json.dumps({k: {kk: v.get(kk) for kk in ('n', 'dE00_sembol', 'yon_aci_sembol', 'L_yayilim')} for k, v in S['ogeler'].items()}))
