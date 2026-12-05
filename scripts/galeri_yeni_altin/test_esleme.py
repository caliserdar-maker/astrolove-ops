"""esleme.py testi: AG YOK (socket kapali; rclone PATH'e konan sahte aracla, test klasorundeki sahte Drive). Sahte rclone gercek davranisi
taklit eder (rclone belgeleri): lsjson --files-only dizi doner, drive arka ucunda her ogede "ID" alani vardir; olmayan klasorde cikis 3;
copyto olmayan kaynakta cikis 3. Bilinen PASS: 2 dosya; bilinen FAIL: eksik dosya, yanlis boyutlu gorsel, klasor yok, ilan no yok, boyut != lsjson, Drive ID yok.
Kullanim: python test_esleme.py
"""
import csv, hashlib, json, os, socket, subprocess, sys, tempfile
from PIL import Image

socket.socket = None
KOK = os.path.dirname(os.path.abspath(__file__))
SAHTE = r'''#!/usr/bin/env python3
import sys, os, json, shutil, hashlib
K = os.environ['SAHTE_DRIVE']; a = sys.argv[1:]
yol = lambda x: os.path.join(K, x.split(':', 1)[1]) if x.startswith('gdrive:') else x
if a[0] == 'lsjson':
    d = yol(a[1])
    if not os.path.isdir(d): sys.stderr.write('directory not found\n'); sys.exit(3)
    out = []
    for n in sorted(os.listdir(d)):
        p = os.path.join(d, n)
        if os.path.isdir(p): continue
        o = dict(Path=n, Name=n, Size=os.path.getsize(p) + (1 if os.environ.get('SAHTE_BOYUT_FARK') else 0), MimeType='image/jpeg', IsDir=False)
        if not os.environ.get('SAHTE_ID_YOK'): o['ID'] = hashlib.sha1(p.encode()).hexdigest()[:28]
        out.append(o)
    print(json.dumps(out))
elif a[0] == 'copyto':
    s, t = yol(a[1]), yol(a[2])
    if not os.path.isfile(s): sys.stderr.write('object not found\n'); sys.exit(3)
    shutil.copy(s, t)
else:
    sys.exit(9)
'''
DURUM = []


def bekle(ad, kosul):
    DURUM.append(bool(kosul)); print('OK ' if kosul else 'HATA', ad)


with tempfile.TemporaryDirectory() as d:
    b = os.path.join(d, 'bin'); os.makedirs(b); open(os.path.join(b, 'rclone'), 'w').write(SAHTE); os.chmod(os.path.join(b, 'rclone'), 0o755)
    dr = os.path.join(d, 'drive'); y = os.path.join(dr, 'OFIS/GALERI_YENI_ALTIN/A_B/1_1/yeni'); os.makedirs(y)
    Image.new('RGB', (3000, 2250), (10, 20, 30)).save(os.path.join(y, 'A_B_W06_GENEL_YENI_TUM_ALTIN.jpg'), quality=90)
    Image.new('RGB', (3000, 2250), (40, 20, 30)).save(os.path.join(y, 'A_B_W07_MB_YENI_TUM_ALTIN.jpg'), quality=90)
    Image.new('RGB', (1200, 900), (40, 20, 30)).save(os.path.join(y, 'A_B_W08_DB_YENI_TUM_ALTIN.jpg'), quality=90)
    Image.new('RGB', (3000, 2250), (70, 20, 30)).save(os.path.join(y, 'A_B_W10_WP_YENI_TUM_ALTIN.jpg'), quality=90)
    Image.new('RGB', (3000, 2250), (75, 20, 30)).save(os.path.join(y, 'A_B_W03_KISISEL_YENI_TUM_ALTIN.jpg'), quality=90)
    Image.new('RGB', (3000, 2250), (80, 20, 30)).save(os.path.join(y, 'A_B_W11_CI_YENI_TUM_ALTIN.jpg'), quality=90)
    Image.new('RGB', (3000, 2250), (90, 20, 30)).save(os.path.join(y, 'A_B_W02_TWO_YENI_TUM_ALTIN.jpg'), quality=90)
    ids = os.path.join(d, 'ids.csv'); open(ids, 'w').write('listing_id,cift,a,b\n4570000001,A_B,A,B\n')
    env = dict(os.environ, PATH=b + os.pathsep + os.environ['PATH'], SAHTE_DRIVE=dr)

    def kos(satirlar, ad):
        k = os.path.join(d, ad + '.csv')
        with open(k, 'w', newline='') as f:
            w = csv.writer(f); w.writerow(['cift', 'kart', 'kosu', 'durum', 'not']); w.writerows([tuple(x) + ('',) * (5 - len(x)) for x in satirlar])
        o = os.path.join(d, 'o_' + ad)
        p = subprocess.run([sys.executable, '-I', os.path.join(KOK, 'esleme.py'), '--kaynak', k, '--ids', ids, '--cikti', o],
                           env=env, capture_output=True, text=True)
        return p.returncode, list(csv.DictReader(open(os.path.join(o, 'ESLEME.csv')))) if os.path.isfile(os.path.join(o, 'ESLEME.csv')) else []

    rc, R = kos([('A_B', 'W06_GENEL', '1_1', 'YUKLE'), ('A_B', 'W07_MB', '1_1', 'YUKLE')], 'pass')
    sha = hashlib.sha256(open(os.path.join(y, 'A_B_W06_GENEL_YENI_TUM_ALTIN.jpg'), 'rb').read()).hexdigest()
    bekle('bilinen PASS cikis 0', rc == 0)
    bekle('bilinen PASS sha256 dosyanin kendisi', R and R[0]['sha256'] == sha and R[0]['rank'] == '6' and R[0]['ilan_no'] == '4570000001')
    bekle('bilinen PASS Drive ID dolu', R and all(r['drive_id'] for r in R) and all(r['durum'] == 'YUKLE' for r in R))
    rc, R = kos([('A_B', 'W06_GENEL', '1_1', 'YUKLE', 'onay notu'), ('A_B', 'W09_PW', '9_9', 'YUKLEME_YOK', 'istisna kapsami disi')], 'yok')
    bekle('YUKLEME_YOK satiri dosya aramaz, not tasinir', rc == 0 and len(R) == 2 and R[0]['not'] == 'onay notu' and R[1]['durum'] == 'YUKLEME_YOK'
          and R[1]['sha256'] == '' and R[1]['not'] == 'istisna kapsami disi')
    rc, R = kos([('A_B', 'W03_KISISEL', '1_1', 'YUKLE'), ('A_B', 'W10_WP', '1_1', 'YUKLE'), ('A_B', 'W11_CI', '1_1', 'YUKLE')], 'w10')
    bekle('bilinen PASS W03 / W10 / W11 (5 Ara), rank 3 / 10 / 11', rc == 0 and [r['rank'] for r in R] == ['3', '10', '11'] and all(r['sha256'] for r in R))
    rc, R = kos([('A_B', 'W02_TWO', '1_1', 'YUKLE')], 'w02')
    bekle('bilinen FAIL tanimsiz kart (W02_TWO): kart bilinmiyor', rc == 1 and R and 'kart bilinmiyor' in R[0]['durum'])
    rc, R = kos([('A_B', 'W09_PW', '1_1', 'YUKLE')], 'eksik')
    bekle('bilinen FAIL eksik dosya', rc == 1 and R and 'dosya yok' in R[0]['durum'])
    rc, R = kos([('A_B', 'W08_DB', '1_1', 'YUKLE')], 'boyut')
    bekle('bilinen FAIL yanlis boyut', rc == 1 and R and '(1200, 900)' in R[0]['durum'])
    rc, R = kos([('A_B', 'W06_GENEL', '9_9', 'YUKLE')], 'klasor')
    bekle('bilinen FAIL klasor yok', rc == 1 and R and 'klasor okunamadi' in R[0]['durum'])
    rc, R = kos([('X_Y', 'W06_GENEL', '1_1', 'YUKLE')], 'ilan')
    bekle('bilinen FAIL ilan no yok', rc == 1 and R and 'ilan no yok' in R[0]['durum'])
    env['SAHTE_BOYUT_FARK'] = '1'
    rc, R = kos([('A_B', 'W06_GENEL', '1_1', 'YUKLE')], 'boyutfark')
    bekle('bilinen FAIL indirilen boyut != lsjson', rc == 1 and R and 'lsjson' in R[0]['durum'])
    del env['SAHTE_BOYUT_FARK']
    env['SAHTE_ID_YOK'] = '1'
    rc, R = kos([('A_B', 'W07_MB', '1_1', 'YUKLE')], 'id')
    bekle('bilinen FAIL Drive ID yok', rc == 1 and R and 'Drive ID yok' in R[0]['durum'])

print('TEST', 'PASS' if all(DURUM) else 'FAIL', f'{sum(DURUM)}/{len(DURUM)}')
sys.exit(0 if all(DURUM) else 1)
