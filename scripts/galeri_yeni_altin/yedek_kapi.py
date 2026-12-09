"""Canli galeri yedegi kapisi (Merkez 29 Kas, RAPOR_KART78_DUR karar 1; inceleme kart78 2. tur bulgu 1).
Yedek: Drive TEMP/POSTER_GALERI_V11_YEDEK/<damga>/<ilan>_<CIFT>/ (galeri-v11-yedek-oku GALERI.json + galeri-v11-yedek-indir r<rank>_<id>.jpg).
DUR (cikis 1):
  a) GALERI.json yok ya da gorsel listesi bos;
  b) GALERI.json'daki her gorsel icin r<rank>_<listing_image_id>.jpg yok, ya da JSON'da olmayan r dosyasi var (karisik / eski indirme);
  c) --daha-yeni: verilen damgadan YENI bir okuma (o ilan icin GALERI.json) var (kullanilan yedek son okumadan eski; 6 Kas yedegi
     25 Kas okumalari varken secilmisti).
Kullanim: python yedek_kapi.py --dizin DIR --damga D [--daha-yeni D2,D3] --rapor YEDEK.json
"""
import argparse, glob, json, os, re, sys


def kapi(dizin, damga, daha_yeni):
    hata, r = [], {'damga': damga, 'daha_yeni_okuma': daha_yeni}
    gj = os.path.join(dizin, 'GALERI.json')
    if not os.path.isfile(gj):
        return r, ['GALERI.json yok']
    g = json.load(open(gj, encoding='utf-8')).get('gorseller') or []
    if not g:
        return r, ['GALERI.json gorsel listesi bos']
    bek = {f"r{x['rank']}_{x['listing_image_id']}.jpg" for x in g}
    var = {os.path.basename(p) for p in glob.glob(os.path.join(dizin, 'r*_*.jpg')) if re.match(r'r\d+_\d+\.jpg$', os.path.basename(p))}
    r.update(gorsel=len(g), dosya=len(var))
    if bek - var:
        hata.append(f'indirilmemis: {sorted(bek - var)[:4]}')
    if var - bek:
        hata.append(f'GALERI.json disi dosya: {sorted(var - bek)[:4]}')
    if daha_yeni:
        hata.append(f'daha yeni okuma var: {daha_yeni[:3]} (yedek {damga} eski)')
    return r, hata


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--dizin', required=True); ap.add_argument('--damga', required=True)
    ap.add_argument('--daha-yeni', default=''); ap.add_argument('--rapor', required=True)
    a = ap.parse_args(argv)
    if not re.match(r'^\d{8}_\d{6}$', a.damga):
        print('YEDEK_KAPI DUR damga bicimi', a.damga); return 1
    dy = [x for x in a.daha_yeni.split(',') if x]
    r, hata = kapi(a.dizin, a.damga, dy)
    r['hata'] = hata; r['durum'] = 'DUR' if hata else 'PASS'
    json.dump(r, open(a.rapor, 'w'), indent=1)
    print('YEDEK_KAPI', r['durum'], a.damga, hata, flush=True)
    return 1 if hata else 0


if __name__ == '__main__':
    sys.exit(main())
