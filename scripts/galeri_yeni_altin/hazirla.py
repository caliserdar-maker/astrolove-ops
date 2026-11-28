"""D (galeri yeni altin) girdi kapisi: Drive asil galeri dosyalari -> degistir.py --is JSON'u.
Kutular Merkez pilotunun canli CL olcumu (altin_pilot.py:24-32, dal altin-pilot-kaynak c964f94a); v11 dosya adlariyla
(galeri_v11_liste.py:47-69): r03 = W03_KISISEL, r06 = W06_GENEL, r07-r09 = W07_MB / W08_DB / W09_PW, r10 = W10_WP, r11 = W01_KAPAK (CI).
r10 / r11 posterleri kahve murekkep: yalniz Canva basligi (kutu yok). r01 kapak ve video D disinda (KARARLAR_92).
KAPILAR (inceleme 1. tur bulgu 2 ve 5 sonrasi; DUR = cikis 1):
  a) her dosya var ve 3000x2250;
  b) koyu poster kutularinin olculen sinirlari pilot kutusundan en cok KUTU_PAY px (PLAN.md 6.2 tanimi); olculemezse DUR.
     Acik (PW) kutular burada olculemiyor (paspartu / poster ayni tonda); PW konumu cikti_kapi.py halka geometrisiyle denetlenir;
  c) W03 / W06 dosya sha256'si MANIFEST_W02_W06*.csv'deki ayni cift / ad satirinin sha256'si (durum PASS) ile ayni;
  d) CANLI ESLESME: her dosya, galeri yedegindeki canli Etsy kopyasiyla (r<sira>_<id>.jpg, galeri-v11-yedek-indir) 300x225 RGB
     ortalama mutlak farki <= CANLI_ESIK. Olcum (CL, 28 Kas): ayni kart q75 yeniden kodlama 0.80-1.11, farkli kartlar en az 2.80
     (W07 / W08). Eslesmeyen dosya ISLENMEZ (IS.json'a girmez), raporda listelenir; canli kopya hic yoksa DUR.
Kullanim: python hazirla.py --girdi DIR --cift C --manifest DIR --canli DIR --is-cikti is.json --rapor HAZIRLA.json
"""
import argparse, csv, glob, hashlib, json, os, re, sys
import numpy as np
from PIL import Image

KUTU = {
    'W03_KISISEL': [[[441, 498, 1581, 1923], 'koyu']],
    'W06_GENEL': [[[523, 497, 950, 1052], 'koyu'], [[1283, 497, 1710, 1052], 'koyu'], [[2043, 497, 2470, 1052], 'acik']],
    'W07_MB': [[[984, 680, 2023, 2031], 'koyu']],
    'W08_DB': [[[984, 680, 2023, 2031], 'koyu']],
    'W09_PW': [[[984, 680, 2023, 2031], 'acik']],
    'W10_WP': [],
    'W01_KAPAK': [],
}
SIRA = {'W03_KISISEL': 3, 'W06_GENEL': 6, 'W07_MB': 7, 'W08_DB': 8, 'W09_PW': 9, 'W10_WP': 10, 'W01_KAPAK': 11}
MANIFEST_AD = {'W03_KISISEL', 'W06_GENEL'}
BOYUT = (3000, 2250)
KUTU_PAY = 3
CANLI_ESIK = 1.9


def koyu_sinir(im, kutu, pay=40):
    """kutu +- pay icinde satir / sutunlarin %30'undan fazlasi koyu (L < 60) olan bolgenin sinirlari"""
    x0, y0, x1, y1 = kutu
    X0, Y0 = max(0, x0 - pay), max(0, y0 - pay)
    p = np.asarray(im.crop((X0, Y0, min(im.width, x1 + pay), min(im.height, y1 + pay))).convert('L')).astype(np.float32)
    m = p < 60
    r = np.where(m.mean(1) > 0.3)[0]; c = np.where(m.mean(0) > 0.3)[0]
    if not len(r) or not len(c):
        return None
    return [int(c.min() + X0), int(r.min() + Y0), int(c.max() + 1 + X0), int(r.max() + 1 + Y0)]


def kucuk(im):
    return np.asarray(im.convert('RGB').resize((300, 225), Image.LANCZOS)).astype(np.float32)


def manifest_sha(d, cift):
    s = {}
    for m in sorted(glob.glob(os.path.join(d, 'MANIFEST_W02_W06*.csv'))):
        for r in csv.DictReader(open(m, encoding='utf-8')):
            if r.get('cift') == cift and r.get('durum') == 'PASS':
                s[r['ad']] = r['sha256']
    return s


def canli_kopya(d):
    """{sira: dosya}; galeri-v11-yedek-indir adlari r<sira>_<listing_image_id>.jpg"""
    o = {}
    for p in glob.glob(os.path.join(d, 'r*_*.jpg')):
        m = re.match(r'r(\d+)_(\d+)\.jpg$', os.path.basename(p))
        if m:
            o[int(m.group(1))] = p
    return o


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--girdi', required=True); ap.add_argument('--cift', required=True)
    ap.add_argument('--manifest', required=True); ap.add_argument('--canli', required=True)
    ap.add_argument('--is-cikti', required=True); ap.add_argument('--rapor', required=True)
    a = ap.parse_args()
    IS, rap, hata, atla = {}, {'cift': a.cift, 'kutu_pay': KUTU_PAY, 'canli_esik': CANLI_ESIK, 'dosyalar': {}}, [], []
    msha = manifest_sha(a.manifest, a.cift)
    canli = canli_kopya(a.canli)
    rap['canli_sira'] = sorted(canli)
    if not canli:
        hata.append('canli kopya yok (galeri yedegi)')
    for ek, kutular in KUTU.items():
        f = f'{a.cift}_{ek}.jpg'
        yol = os.path.join(a.girdi, f)
        if not os.path.isfile(yol):
            hata.append(f'YOK {f}'); continue
        im = Image.open(yol)
        r = {'boyut': list(im.size), 'sha256': hashlib.sha256(open(yol, 'rb').read()).hexdigest()}
        if im.size != BOYUT:
            hata.append(f'BOYUT {f} {im.size} != {BOYUT}')
        r['koyu_sinir'] = []
        for k, z in kutular:
            if z != 'koyu':
                continue
            o = koyu_sinir(im, k)
            fark = None if o is None else [o[i] - k[i] for i in range(4)]
            r['koyu_sinir'].append(dict(pilot=k, olculen=o, fark=fark))
            if fark is None or max(abs(x) for x in fark) > KUTU_PAY:
                hata.append(f'KUTU {f} pilot {k} olculen {o} (pay {KUTU_PAY})')
        if ek in MANIFEST_AD:
            r['manifest_sha256'] = msha.get(ek)
            if msha.get(ek) != r['sha256']:
                hata.append(f'MANIFEST {f}: sha256 {r["sha256"][:12]} != manifest {str(msha.get(ek))[:12]}')
        c = canli.get(SIRA[ek])
        if c:
            mad = float(np.abs(kucuk(im) - kucuk(Image.open(c))).mean())
            r['canli'] = dict(dosya=os.path.basename(c), mad=round(mad, 3), gecti=mad <= CANLI_ESIK)
            if mad > CANLI_ESIK:
                atla.append(f'{f}: canli r{SIRA[ek]} MAD {mad:.2f} > {CANLI_ESIK}')
        else:
            r['canli'] = dict(dosya=None, gecti=False)
            if canli:
                atla.append(f'{f}: canli r{SIRA[ek]} yok')
        rap['dosyalar'][f] = r
        if r['canli']['gecti']:
            IS[f] = kutular
    rap['hata'], rap['islenmeyen'] = hata, atla
    rap['durum'] = 'DUR' if hata else ('PASS' if not atla else 'KISMI')
    json.dump(rap, open(a.rapor, 'w'), indent=1)
    json.dump(IS, open(a.is_cikti, 'w'), indent=1)
    print('HAZIRLA', rap['durum'], hata, atla, flush=True)
    return 0 if not hata and IS else 1


if __name__ == '__main__':
    sys.exit(main())
