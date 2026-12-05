"""W06 SABLON BANDI BILINEN FAIL (yazi kaydirma mutasyonu; Merkez 5 Ara gorev metni madde 5). Uretim isinde, galeri olcusu sablon bandiyla
yapilan (YAZI_GALERI halka_yontem = w06_sablon) her kutu icin cikti goruntusunde isimler satiri yatayda s px kaydirilir, yazi_merkez.olc ile
yeniden olculur ve GERCEK cikti_kapi.main (ayni esik, ayni istisna listesi) kosulur. Beklenen: s = 0 -> PASS; |fark0 + s| > YAZI_FARK_PAY olan
her s -> DUR. Kapi kaydirmayi yakalamazsa cikis 1 (uretim DUR). Kapiya ve esige dokunmaz; yalniz kanit.
Kullanim: python w06_yazi_kaydir.py --yeni DIR --is IS.json --olcum OLCUM_TUM.json --yazi-cikti Y.json --yazi-galeri G.json --istisna I.json --rapor R.json
"""
import argparse, contextlib, io, json, os, sys, tempfile
import numpy as np
from PIL import Image

KOK = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, KOK)
import yazi_merkez as Y  # noqa: E402
import cikti_kapi as K  # noqa: E402

KAYMA = (0, 6, -6, 9, -9)


def kaydir(crop, kutu, s):
    """isimler satiri kutusu (+3 px) icinde yatay kaydirma; bosalan yer satir kutusu kenarinin ortanca rengi"""
    a = np.asarray(crop.convert('RGB')).copy()
    x0, y0, x1, y1 = kutu; x0, y0, x1, y1 = max(0, x0 - 3), max(0, y0 - 3), min(a.shape[1], x1 + 3), min(a.shape[0], y1 + 3)
    b = a[y0:y1, x0:x1].copy()
    kenar = np.concatenate([b[0], b[-1], b[:, 0], b[:, -1]])
    zem = np.median(kenar, 0).astype(a.dtype)
    a[y0:y1, x0:x1] = zem
    xa, xb = x0 + s, x1 + s
    sa, sb = max(0, -xa), (x1 - x0) - max(0, xb - a.shape[1])
    a[y0:y1, max(0, xa):min(a.shape[1], xb)] = b[:, sa:sb]
    return Image.fromarray(a)


def main(argv=None):
    ap = argparse.ArgumentParser()
    for k in ('--yeni', '--olcum', '--yazi-cikti', '--yazi-galeri', '--istisna', '--rapor'):
        ap.add_argument(k, required=True)
    ap.add_argument('--is', dest='is_json', required=True)
    a = ap.parse_args(argv)
    IS, YC, YG = json.load(open(a.is_json)), json.load(open(a.yazi_cikti)), json.load(open(a.yazi_galeri))
    rap, hata = {'kayma': list(KAYMA), 'deneme': []}, []
    for f, kutular in IS.items():
        g = YG.get(f)
        if not isinstance(g, list):
            continue
        for j, gk in enumerate(g):
            if gk.get('halka_yontem') != 'w06_sablon':
                continue
            yc = YC[f][j]
            if 'isimler' not in yc:
                hata.append(f'{f} k{j + 1}: cikti isimler olculemedi'); continue
            im = Image.open(os.path.join(a.yeni, f.replace('.jpg', '_YENI_TUM_ALTIN.jpg')))
            k = tuple(kutular[j][0]); crop = im.crop(k)
            f0 = yc['isimler']['sapma'] - gk['isimler']['sapma']
            for s in KAYMA:
                o = Y.olc(kaydir(crop, yc['isimler']['kutu'], s))
                yc2 = json.loads(json.dumps(YC)); yc2[f][j] = dict(kutu=list(k), zemin=kutular[j][1], **o)
                with tempfile.TemporaryDirectory() as d:
                    p = os.path.join(d, 'YC.json'); json.dump(yc2, open(p, 'w'))
                    tek = {f: IS[f]}; pi = os.path.join(d, 'IS.json'); json.dump(tek, open(pi, 'w'))
                    with contextlib.redirect_stdout(io.StringIO()):
                        rc = K.main(['--olcum', a.olcum, '--is', pi, '--yazi-cikti', p, '--yazi-galeri', a.yazi_galeri,
                                     '--istisna', a.istisna, '--rapor', os.path.join(d, 'R.json')])
                    R = json.load(open(os.path.join(d, 'R.json')))
                fk = R['dosyalar'].get(f, {}).get(f'k{j + 1}_isimler_yazi', {}).get('fark')
                bek = 'DUR' if s != 0 and abs(f0 + s) > K.YAZI_FARK_PAY + 0.5 else ('PASS' if abs(f0 + s) <= K.YAZI_FARK_PAY - 0.5 else 'SINIR')
                gercek = 'DUR' if rc else 'PASS'
                rap['deneme'].append(dict(dosya=f, kutu=j + 1, kayma=s, fark0=round(f0, 1), fark=fk, beklenen=bek, kapi=gercek))
                if bek != 'SINIR' and bek != gercek:
                    hata.append(f'{f} k{j + 1} kayma {s}: kapi {gercek}, beklenen {bek} (fark {fk}, fark0 {round(f0, 1)})')
                elif gercek == 'DUR' and bek == 'DUR' and (fk is None or abs(fk) <= K.YAZI_FARK_PAY or not any(f'k{j + 1}: isimler yazi merkezi' in h for h in R['hata'])):
                    hata.append(f'{f} k{j + 1} kayma {s}: DUR nedeni bu kutunun isimler farki degil (fark {fk}; {R["hata"][:2]})')     # inceleme bulgu 7
    n_dur = sum(1 for d_ in rap['deneme'] if d_['beklenen'] == 'DUR' and d_['kapi'] == 'DUR')
    if rap['deneme'] and n_dur == 0:
        hata.append('hicbir kaydirma DUR uretmedi')
    rap['hata'] = hata; rap['durum'] = 'PASS' if not hata else 'DUR'
    rap['ozet'] = f"{len(rap['deneme'])} deneme, beklenen DUR {sum(1 for d_ in rap['deneme'] if d_['beklenen'] == 'DUR')} / yakalanan {n_dur}"
    json.dump(rap, open(a.rapor, 'w'), indent=1)
    print('W06_YAZI_KAYDIR', rap['durum'], rap['ozet'], hata, flush=True)
    return 0 if not hata else 1


if __name__ == '__main__':
    sys.exit(main())
