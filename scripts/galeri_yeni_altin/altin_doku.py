"""YENI ALTIN DOKU KAPISI (Merkez 5 Ara kapsam eki; Serdar 5 Ara: "sadece halka degil, ogeler de yeni altin dokulu olacak"). Uretilen kartin
her altin poster kutusunda (hazirla.KUTU) her altin oge (halka, sembol, burc isaretleri, isimler, mesaj) yeni altin dokuda olmali; eski altin kalmamali.
Oge ayirma: yazi_merkez ile ayni maske ve satir mantigi (halka = yazi_merkez halkasi +-4 px bandi; sembol = halka disi en buyuk bilesen; sembol alti
satirlar: son = mesaj, sondan ikinci = isimler, ustundekiler = burc). Oge basina olcu:
  a) DEGISMEYEN: ogenin cikti altin pikselleri (R - B > 35) icinde eski galeri pikseliyle her kanalda farki <= DEGISMEYEN_TOL olanlarin orani
     (eski altin aynen kalmis piksel). Kapi: <= DEGISMEYEN_UST;
  b) RENK OLCUSU (BILGI, kapi degil): oge cekirdek pikselleri (R - B >= ogenin %60 dilimi) HSV ortancasi (ton derece, doygunluk %, parlaklik %);
     ayni kart / kutu / oge turunde bilinen yeni altin kartlarin (--ref; kendi cifti haric) en az / ortanca / en cok degeri ve cikti bu aralikta mi.
     Yerel olcu (OLCTAM 1:1 paftalari, 2 cift): sembol / burc ortancasi tasarima bagli, eski ile yeni ayrimi tutarsiz (bilinen yeni sembol eskiye
     daha yakin cikti); bu yuzden kapi yalniz (a). Isimler / mesaj doygunlugu: eski 22-55, yeni 46-64 (bilgi).
Olculemeyen oge (ciktida maske < 30 altin piksel) DUR. DEGISMEYEN_UST w06olc olcusunden (bilinen yeni kartlarin eski girdisine gore en buyugu; rapor).
Ek ogeler (inceleme bulgu 11): 'diger' = oge maskelerine girmeyen altin pikseller (>= 30 ise olculur ve kapiya girer), 'tum' = kutudaki tum altin.
Kullanim: python altin_doku.py --eski DIR --yeni DIR --ref DIR --is IS.json --rapor DOKU.json [--olcu]   (--olcu: kapi yok, yalniz olcu)
"""
import argparse, json, os, sys
import numpy as np, cv2
from PIL import Image

KOK = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, KOK)
import yazi_merkez as Y  # noqa: E402

ESIK_RB = 35
DEGISMEYEN_TOL = 8
DEGISMEYEN_UST = None          # w06olc olcusunden sonra yazilir; None iken kapi kosulmaz (DUR)
TUR = ('halka', 'sembol', 'burc', 'isimler', 'mesaj', 'diger', 'tum')


def ogeler(a):
    """a: int16 RGB kutu -> {tur: bool maske} (yazi_merkez ile ayni maske / satir mantigi)"""
    h, w = a.shape[:2]
    rb = a[..., 0] - a[..., 2]
    o = Y.olc(Image.fromarray(a.astype(np.uint8)))
    hl = o.get('halka')
    R = {}
    m = rb > ESIK_RB
    if hl and 'hata' not in o:
        yy, xx = np.mgrid[:h, :w]
        hm = (np.abs(np.hypot(xx - hl[0], yy - hl[1]) - hl[2]) <= 4) & (rb > Y.ESIK_HALKA)
        R['halka'] = hm
        m = m & ~cv2.dilate(hm.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)
    n, lab, st, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8), 8)
    if n < 2:
        return R
    s = max(range(1, n), key=lambda i: st[i, 4]); R['sembol'] = lab == s
    alt = sorted([i for i in range(1, n) if st[i, 1] > st[s, 1] + st[s, 3] and st[i, 4] >= 3], key=lambda i: st[i, 1])
    sat = []
    for i in alt:
        if sat and st[i, 1] <= sat[-1]['y1'] + 0.012 * h:
            sat[-1]['i'].append(i); sat[-1]['y1'] = max(sat[-1]['y1'], st[i, 1] + st[i, 3])
        else:
            sat.append({'i': [i], 'y1': st[i, 1] + st[i, 3]})
    sat = [q for q in sat if sum(st[i, 4] for i in q['i']) >= 0.004 * st[s, 4]]
    yazi = [q for q in sat if len(q['i']) >= 4]
    if len(yazi) >= 2:
        R['isimler'] = np.isin(lab, yazi[-2]['i']); R['mesaj'] = np.isin(lab, yazi[-1]['i'])
        ust = [i for q in sat[:sat.index(yazi[-2])] for i in q['i']]
        if ust:
            R['burc'] = np.isin(lab, ust)
    return R


def ogeler_tam(a):
    """ogeler + 'diger' (R - B > ESIK_RB olup hicbir oge maskesinde olmayan altin; inceleme bulgu 11: kacan oge) + 'tum' (kutudaki tum altin)"""
    R = ogeler(a)
    g = (a[..., 0] - a[..., 2]) > ESIK_RB
    kap = np.zeros(g.shape, bool)
    for m in R.values():
        kap |= m
    R['diger'] = g & ~kap
    R['tum'] = g | R.get('halka', np.zeros(g.shape, bool))
    return R


def ozellik(a, mk):
    p = a[mk]
    if len(p) < 30:
        return None
    rb = p[:, 0] - p[:, 2]
    c = p[rb >= np.percentile(rb, 60)]
    hsv = cv2.cvtColor(c.reshape(-1, 1, 3).astype(np.uint8), cv2.COLOR_RGB2HSV).reshape(-1, 3).astype(float)
    return [round(float(np.median(hsv[:, 0]) * 2), 2), round(float(np.median(hsv[:, 1]) / 2.55), 2), round(float(np.median(hsv[:, 2]) / 2.55), 2)]


def kart_olc(yol, kutular):
    im = np.asarray(Image.open(yol).convert('RGB')).astype(np.int16)
    R = []
    for k, _ in kutular:
        a = im[k[1]:k[3], k[0]:k[2]]
        og = ogeler_tam(a)
        R.append(dict(a=a, og=og, oz={t: ozellik(a, og[t]) for t in og}))
    return R


def degismeyen(yeni_a, eski_a, mk):
    g = mk & ((yeni_a[..., 0] - yeni_a[..., 2]) > ESIK_RB)
    if g.sum() < 30:
        return None
    d = np.abs(yeni_a - eski_a).max(axis=2)
    return round(float((d[g] <= DEGISMEYEN_TOL).mean()), 4)


REF_ON = {}


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--eski', required=True); ap.add_argument('--yeni', required=True); ap.add_argument('--ref', required=True)
    ap.add_argument('--is', dest='is_json', required=True); ap.add_argument('--rapor', required=True); ap.add_argument('--olcu', action='store_true')
    a = ap.parse_args(argv)
    if not a.olcu and DEGISMEYEN_UST is None:
        raise SystemExit('DUR: DEGISMEYEN_UST olculmeden kapi kosulmaz')
    IS = json.load(open(a.is_json))
    rap, hata = dict(degismeyen_tol=DEGISMEYEN_TOL, degismeyen_ust=DEGISMEYEN_UST, dosyalar={}, referans={}), []
    for f, kutular in IS.items():
        ek = f.split('_', 2)[-1]                                   # or. W06_GENEL.jpg
        refs = sorted(x for x in os.listdir(a.ref) if x.endswith('_' + ek.replace('.jpg', '_YENI_TUM_ALTIN.jpg')))
        cift = f[:-len(ek) - 1]
        refs = [x for x in refs if not x.startswith(cift + '_')]      # kendi karti referans olmaz
        if not refs:
            hata.append(f'{f}: yeni referans kart yok'); continue
        RF = []
        for x in refs:                                              # referans olcusu bir kez (oz yalniz; dizi tutulmaz)
            ck = (x, json.dumps(kutular))
            if ck not in REF_ON:
                REF_ON[ck] = [dict(oz=b['oz']) for b in kart_olc(os.path.join(a.ref, x), kutular)]
            RF.append(REF_ON[ck])
        E = kart_olc(os.path.join(a.eski, f), kutular)
        N = kart_olc(os.path.join(a.yeni, f.replace('.jpg', '_YENI_TUM_ALTIN.jpg')), kutular)
        rd = []
        for j in range(len(kutular)):
            kr = {}
            for t in TUR:
                rv = [r[j]['oz'].get(t) for r in RF if r[j]['oz'].get(t)]
                yo, eo = N[j]['oz'].get(t), E[j]['oz'].get(t)
                if t in ('burc', 'diger') and yo is None and (t == 'diger' or eo is None):
                    continue                                       # diger: kalan altin < 30 piksel ise olcu yok (oge maskeleri hepsini kapsadi)                                       # burc satiri sembolle birlesmis olabilir: iki tarafta da yoksa olcu yok
                ref = [[round(float(f_([v[i] for v in rv])), 2) for i in range(3)] for f_ in (np.min, np.median, np.max)] if rv else None
                dg = degismeyen(N[j]['a'], E[j]['a'], N[j]['og'][t]) if t in N[j]['og'] else None
                kr[t] = dict(cikti=yo, eski=eo, yeni_ref_min_ort_max=ref, ref_n=len(rv), degismeyen=dg,
                             ref_aralikta=None if not yo or not ref else all(ref[0][i] <= yo[i] <= ref[2][i] for i in range(3)))
                if not a.olcu:
                    if dg is None:
                        hata.append(f'{f} k{j + 1} {t}: olculemedi (ciktida oge / altin piksel yok)')
                    elif dg > DEGISMEYEN_UST:
                        hata.append(f'{f} k{j + 1} {t}: degismeyen eski altin piksel orani {dg} > {DEGISMEYEN_UST}')
            rd.append(kr)
        rap['dosyalar'][f] = rd; rap['referans'][f] = refs
    rap['hata'] = hata; rap['durum'] = 'OLCU' if a.olcu else ('PASS' if not hata else 'DUR')
    json.dump(rap, open(a.rapor, 'w'), indent=1)
    print('ALTIN_DOKU', rap['durum'], hata[:10], flush=True)
    return 0 if (a.olcu or not hata) else 1


if __name__ == '__main__':
    sys.exit(main())
