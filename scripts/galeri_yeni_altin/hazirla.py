"""D (galeri yeni altin) girdi kapisi: Drive asil galeri dosyalari -> degistir.py --is JSON'u.
Kutular Merkez pilotunun canli CL olcumu (altin_pilot.py:24-32, dal altin-pilot-kaynak c964f94a); v11 dosya adlariyla
(galeri_v11_liste.py:47-69): r03 = W03_KISISEL, r06 = W06_GENEL, r07-r09 = W07_MB / W08_DB / W09_PW, r10 = W10_WP, r11 = W11_CI (WA_CI_KART/20261030_190059; Serdar 29 Kas, RAPOR_D6 B).
r10 / r11 posterleri kahve murekkep: yalniz Canva basligi (kutu yok). r01 kapak ve video D disinda (KARARLAR_92).
KAPILAR (inceleme 1. tur bulgu 2 ve 5 sonrasi; DUR = cikis 1):
  a) her dosya var ve 3000x2250;
  b) koyu poster kutularinin olculen sinirlari pilot kutusundan en cok KUTU_PAY px (PLAN.md 6.2 tanimi); olculemezse DUR.
     Acik (PW) kutular burada olculemiyor (paspartu / poster ayni tonda); PW konumu cikti_kapi.py halka geometrisiyle denetlenir;
  c) W03 / W06 dosya sha256'si MANIFEST_W02_W06*.csv'deki ayni cift / ad satirinin sha256'si (durum PASS) ile ayni;
  d) CANLI ESLESME (Serdar 29 Kas "Ok", RAPOR_D6 A): her dosya, galeri yedegindeki canli Etsy kopyasiyla (r<sira>_<id>.jpg,
     galeri-v11-yedek-indir; boyut farkliysa Drive dosyasi CDN boyutuna) YUMUSAK olcu (yarim cozunurluk + Gauss 1 px, kanal max fark)
     p99.9 <= 25 ve max <= 60; tam cozunurluk farki yalniz bilgi (onceki 12 / 45 esigi gercek veride 30/30 yanlis DUR verdi, kosu
     46172902806). Eslesmeyen dosya ISLENMEZ (KISMI); canli kopya hic yoksa DUR.
  --sadece (Merkez 29 Kas: Karar 2 Serdar'da; W06-W09'a dokunma): yalniz verilen ekler (or. W03_KISISEL,W10_WP,W11_CI) denetlenir ve islenir.
  --duzen 11 | 9 (varsayilan 11): canli eslesme sirasi SIRA (11'li) ya da SIRA9 (9'lu galeri, 10 Ara yedegi); duzen 9'da yedek r1..r9 tam
     degilse DUR (yanlis karta bakmasin).
Kullanim: python hazirla.py --girdi DIR --cift C --manifest DIR --canli DIR [--sadece EK,EK] [--duzen 11|9] --is-cikti is.json --rapor HAZIRLA.json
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
    'W11_CI': [],
}
SIRA = {'W03_KISISEL': 3, 'W06_GENEL': 6, 'W07_MB': 7, 'W08_DB': 8, 'W09_PW': 9, 'W10_WP': 10, 'W11_CI': 11}
# 9'lu galeri (10 Ara okumasi 20261210_205601; galeri_api.DUZEN9['KART_RANK'] ile ayni, test_hazirla_duzen esitligi denetler): r2 sembol
# karti ve r3 W03 yerinde; 11'li galerinin r4 / r5 kartlari kaldirildi, W06-W11 iki sira yukari (r4-r9)
SIRA9 = {'W03_KISISEL': 3, 'W06_GENEL': 4, 'W07_MB': 5, 'W08_DB': 6, 'W09_PW': 7, 'W10_WP': 8, 'W11_CI': 9}
DUZEN_SIRA = {11: SIRA, 9: SIRA9}
# Serdar 29 Kas "Ok" (RAPOR_D6 B): r10 = W10_WP (POSTER_GALERI_V11/20261029_103607), r11 = W11_CI (WA_CI_KART/20261030_190059); yalniz baslik
ISLENEN = ('W03_KISISEL', 'W06_GENEL', 'W07_MB', 'W08_DB', 'W09_PW', 'W10_WP', 'W11_CI')
MANIFEST_AD = {'W03_KISISEL', 'W06_GENEL'}
BOYUT = (3000, 2250)
KUTU_PAY = 3
# Serdar 29 Kas "Ok" (RAPOR_D6 A): canli eslesme YUMUSAK olcu (yarim cozunurluk + Gauss 1 px) p99.9 <= 25 ve max <= 60; tam cozunurluk
# olcusu yalniz bilgi. Olcum (kosu 46172902806, 36 ayni kart): yumusak en cok 15 / 37; sentetik yakin varyant en az 55 (p99.9).
YUMUSAK_P999, YUMUSAK_MAX = 25, 60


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


def canli_fark(im, cdn_yol):
    """tam cozunurluk piksel farki (kanal max): p99.9, max; Drive dosyasi CDN boyutunda degilse CDN boyutuna (LANCZOS)"""
    c = Image.open(cdn_yol).convert('RGB'); a = im.convert('RGB')
    if a.size != c.size:
        a = a.resize(c.size, Image.LANCZOS)
    f = np.abs(np.asarray(a, np.int16) - np.asarray(c, np.int16)).max(2)
    p, mx = float(np.percentile(f, 99.9)), int(f.max())
    # BILGI (kapi degil): yarim cozunurluk + Gauss 1 px sonrasi fark (4:2:0 renk alt ornekleme gurultusu bastirilir); gercek CDN
    # verisinde olculup Merkez'e raporlanir (28 Kas: Etsy yeniden kodlamasinin p99.9 / max'a etkisi olculmedi)
    from PIL import ImageFilter
    y = lambda im_: np.asarray(im_.resize((im_.width // 2, im_.height // 2), Image.LANCZOS).filter(ImageFilter.GaussianBlur(1)), np.int16)
    g = np.abs(y(a) - y(c)).max(2)
    yp, ym = round(float(np.percentile(g, 99.9)), 2), int(g.max())
    return dict(dosya=os.path.basename(cdn_yol), cdn_boyut=list(c.size), yumusak_p999=yp, yumusak_max=ym,
                gecti=yp <= YUMUSAK_P999 and ym <= YUMUSAK_MAX, bilgi_tam_p999=round(p, 2), bilgi_tam_max=mx)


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
    ap.add_argument('--sadece', default='', help='virgullu ek listesi (bos = hepsi)')
    ap.add_argument('--duzen', type=int, default=11, choices=sorted(DUZEN_SIRA), help='canli galeri duzeni (11 | 9); canli eslesme bu siradan')
    a = ap.parse_args()
    sira = DUZEN_SIRA[a.duzen]
    sadece = [x for x in a.sadece.split(',') if x]
    bil = [x for x in sadece if x not in KUTU]
    if bil:
        print('HAZIRLA DUR bilinmeyen ek', bil); return 1
    IS, rap, hata, atla = {}, {'cift': a.cift, 'kutu_pay': KUTU_PAY, 'canli_esik': dict(yumusak_p999=YUMUSAK_P999, yumusak_max=YUMUSAK_MAX), 'dosyalar': {},
                               'kaynak_dogrulama': {}}, [], []
    msha = manifest_sha(a.manifest, a.cift)
    canli = canli_kopya(a.canli)
    rap['canli_sira'] = sorted(canli)
    rap['duzen'] = a.duzen
    if a.duzen == 9 and canli and sorted(canli) != list(range(1, 10)):   # canli yedekteki gorsel sayisi duzenle ayni olmali (yanlis karta bakmasin)
        hata.append(f'canli yedek siralari {sorted(canli)} != r1..r9 (duzen 9)')
    if not canli:
        hata.append('canli kopya yok (galeri yedegi)')
    rap['sadece'] = sadece
    for ek, kutular in KUTU.items():
        if sadece and ek not in sadece:
            continue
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
        c = canli.get(sira[ek])
        r['canli'] = canli_fark(im, c) if c else dict(dosya=None, gecti=False)
        rap['dosyalar'][f] = r
        if not r['canli']['gecti']:
            if canli:
                atla.append(f"{f}: canli r{sira[ek]} " + (f"yumusak p99.9 {r['canli']['yumusak_p999']} max {r['canli']['yumusak_max']}" if c else 'yok'))
            continue
        IS[f] = kutular
    if not IS and not hata:
        hata.append('islenecek dosya kalmadi (canli eslesme): ' + '; '.join(atla)[:300])
    rap['hata'], rap['islenmeyen'] = hata, atla
    rap['durum'] = 'DUR' if hata else ('PASS' if not atla else 'KISMI')
    json.dump(rap, open(a.rapor, 'w'), indent=1)
    json.dump(IS, open(a.is_cikti, 'w'), indent=1)
    print('HAZIRLA', rap['durum'], hata, atla, flush=True)
    return 0 if not hata and IS else 1


if __name__ == '__main__':
    sys.exit(main())
