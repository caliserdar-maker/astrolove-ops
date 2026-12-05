"""W06-W09 (+ W03 / W10 / W11, 5 Ara) yeni altin galeri: ilan -> Drive dosyasi esleme CSV'si (Merkez 29 Kas, Serdar "evet"; Merkez Chrome yuklemesi icin).
ETSY YOK. Drive SALT OKUMA: gdrive:OFIS/GALERI_YENI_ALTIN/<CIFT>/<kosu>/yeni/<CIFT>_<KART>_YENI_TUM_ALTIN.jpg.
Girdi --kaynak (cift, kart, kosu, durum, not; data/galeri_yeni_altin/esleme_kaynak.csv; durum YUKLEME_YOK = dosya aranmaz, satir bilgi icin) + --ids (data/pod/pod78_ids.csv: listing_id, cift).
Her dosya: rclone lsjson (ad, boyut, Drive ID) + rclone copyto ile indirilip sha256 YEREL hesaplanir (Drive hash alanina guvenilmez);
kapilar: dosya var, Drive ID var, indirilen boyut = lsjson boyutu, JPEG 3000 x 2250, ilan no bulundu. Biri tutmazsa satir DUR ve cikis 1.
Cikti --cikti/ESLEME.csv: cift, ilan_no, kart, rank, drive_yol, drive_id, sha256, boyut_bayt, kosu, durum, not (+ ESLEME_OZET.json).
Kullanim: python esleme.py --kaynak K.csv --ids IDS.csv --cikti DIR
"""
import argparse, csv, hashlib, json, os, subprocess, sys
from PIL import Image

RANK = {'W03_KISISEL': 3, 'W06_GENEL': 6, 'W07_MB': 7, 'W08_DB': 8, 'W09_PW': 9, 'W10_WP': 10, 'W11_CI': 11}   # W03 / W10 / W11: Merkez 5 Ara KARARLAR_20261205_22 (eski altin 8 ilan)
KOK = 'gdrive:OFIS/GALERI_YENI_ALTIN'


def rclone(*a):
    return subprocess.run(['rclone', *a], capture_output=True, text=True)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--kaynak', required=True); ap.add_argument('--ids', required=True); ap.add_argument('--cikti', required=True)
    a = ap.parse_args(argv)
    os.makedirs(a.cikti, exist_ok=True); ind = os.path.join(a.cikti, '_indir'); os.makedirs(ind, exist_ok=True)
    ids = {r['cift']: r['listing_id'] for r in csv.DictReader(open(a.ids))}
    K = list(csv.DictReader(open(a.kaynak)))
    ls = {}
    sat, hata = [], []
    for r in K:
        c, k, kosu = r['cift'], r['kart'], r['kosu']
        d = f'{KOK}/{c}/{kosu}/yeni'
        if r['durum'] != 'YUKLEME_YOK' and d not in ls:
            p = rclone('lsjson', d, '--files-only')
            try:
                ls[d] = {x['Name']: x for x in json.loads(p.stdout)} if p.returncode == 0 else None
            except Exception:
                ls[d] = None
        ad = f'{c}_{k}_YENI_TUM_ALTIN.jpg'
        s = dict(cift=c, ilan_no=ids.get(c, ''), kart=k, rank=RANK.get(k, ''), drive_yol=f'OFIS/GALERI_YENI_ALTIN/{c}/{kosu}/yeni/{ad}',
                 drive_id='', sha256='', boyut_bayt='', kosu=kosu, durum=r['durum'], **{'not': r.get('not', '')})
        if r['durum'] == 'YUKLEME_YOK':                       # yuklenmeyecek kart (not'ta neden); dosya aranmaz
            s['drive_yol'] = ''; sat.append(s); continue
        e = []
        if not s['ilan_no']:
            e.append('ilan no yok')
        if k not in RANK:
            e.append('kart bilinmiyor')
        x = (ls[d] or {}).get(ad) if ls.get(d) is not None else None
        if ls.get(d) is None:
            e.append('klasor okunamadi')
        elif not x:
            e.append('dosya yok')
        else:
            s['drive_id'] = x.get('ID') or ''
            if not s['drive_id']:
                e.append('Drive ID yok')
            yerel = os.path.join(ind, f'{c}_{kosu}_{ad}')
            p = rclone('copyto', f'{d}/{ad}', yerel)
            if p.returncode != 0 or not os.path.isfile(yerel):
                e.append('indirilemedi')
            else:
                b = open(yerel, 'rb').read()
                s['sha256'] = hashlib.sha256(b).hexdigest(); s['boyut_bayt'] = len(b)
                if x.get('Size') is not None and int(x['Size']) != len(b):
                    e.append(f"boyut {len(b)} != lsjson {x['Size']}")
                try:
                    im = Image.open(yerel)
                    if im.format != 'JPEG' or im.size != (3000, 2250):
                        e.append(f'gorsel {im.format} {im.size}')
                except Exception as ex:
                    e.append(f'gorsel acilmadi {ex}')
                os.remove(yerel)
        if e:
            s['durum'] = 'DUR: ' + '; '.join(e); hata.append(f'{c} {k}: ' + '; '.join(e))
        sat.append(s)
    with open(os.path.join(a.cikti, 'ESLEME.csv'), 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(sat[0])); w.writeheader(); w.writerows(sat)
    oz = dict(satir=len(sat), cift=len({s['cift'] for s in sat}), durumlar={}, hata=hata)
    for s in sat:
        oz['durumlar'][s['durum'] if not s['durum'].startswith('DUR') else 'DUR'] = oz['durumlar'].get(s['durum'] if not s['durum'].startswith('DUR') else 'DUR', 0) + 1
    json.dump(oz, open(os.path.join(a.cikti, 'ESLEME_OZET.json'), 'w'), indent=1, ensure_ascii=False)
    os.rmdir(ind)
    print('ESLEME', json.dumps(oz, ensure_ascii=False)[:600], flush=True)
    return 0 if not hata else 1


if __name__ == '__main__':
    sys.exit(main())
