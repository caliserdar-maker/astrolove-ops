"""kaynak_kes.py testi (ag kapali, sentetik poster; tasarim dosyasi yok).
Bilinen PASS: ayni sentetik tasarim 2000 ve 7200 olcekte cizilir; isaret konumu olculur, IoU/dE kapisi GECTI.
Bilinen FAIL: (1) POSTER2000 referansinda sag isaret farkli sekil -> DUR (cikis 3); (2) sol/sag ters esleme -> DUR;
(3) ana: manifest sha farkli -> DUR; (4) ana: sinir asimi -> DUR, dosya yazilmaz; ana piksel esitligi gercek kod yoluyla.
Kullanim: python test_kaynak_kes.py
"""
import os, socket, sys, tempfile, urllib.request, json
import numpy as np, cv2
from PIL import Image


def _ag_yok(*a, **k):
    raise AssertionError('gercek ag acilmaya calisildi')


socket.socket = _ag_yok
socket.create_connection = _ag_yok
urllib.request.urlopen = _ag_yok

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kaynak_kes as K  # noqa: E402

ALTIN = (215, 160, 45)


def poster(f, sag='daire', yer=1960):
    """2000x3000 tabanli sentetik poster, f olcek (1 ya da 3.6). Gercek posterin satir yapisi: acik halka, icinde sembol,
    altinda isaret satiri (sol / sag), isim satiri, mesaj satiri."""
    W, H = round(2000 * f), round(3000 * f)
    img = np.zeros((H, W, 3), np.uint8); img[:] = (2, 10, 45)
    def p(x): return int(round(x * f))
    cv2.ellipse(img, (p(1000), p(1100)), (p(800), p(800)), 0, 140, 400, ALTIN, max(1, p(4)), cv2.LINE_AA)
    cv2.circle(img, (p(1000), p(1100)), p(300), ALTIN, p(30), cv2.LINE_AA)
    cv2.line(img, (p(820), p(1100)), (p(1180), p(1100)), ALTIN, p(26), cv2.LINE_AA)
    cv2.line(img, (p(540), p(yer - 60)), (p(660), p(yer + 60)), ALTIN, p(10), cv2.LINE_AA)   # sol: X
    cv2.line(img, (p(660), p(yer - 60)), (p(540), p(yer + 60)), ALTIN, p(10), cv2.LINE_AA)
    if sag == 'daire':
        cv2.circle(img, (p(1400), p(yer)), p(55), ALTIN, p(10), cv2.LINE_AA)
    else:
        pts = np.array([[p(1340), p(yer + 55)], [p(1400), p(yer - 60)], [p(1460), p(yer + 55)]], np.int32)
        cv2.polylines(img, [pts], True, ALTIN, p(10), cv2.LINE_AA)
    for x0 in (450, 1250):
        cv2.rectangle(img, (p(x0), p(2160)), (p(x0 + 300), p(2240)), ALTIN, -1)
    cv2.rectangle(img, (p(600), p(2500)), (p(1400), p(2580)), ALTIN, -1)
    return Image.fromarray(img)


def kur(tmp, sag2000='daire'):
    p7, p2 = os.path.join(tmp, 'p7'), os.path.join(tmp, 'p2')
    os.makedirs(p7, exist_ok=True); os.makedirs(p2, exist_ok=True)
    poster(3.6).save(os.path.join(p7, 'CANCER_LIBRA_7200x10800.png'), 'PNG')
    os.replace(os.path.join(p7, 'CANCER_LIBRA_7200x10800.png'), os.path.join(p7, 'CANCER_LIBRA_7200x10800.jpg'))
    poster(1, sag=sag2000).save(os.path.join(p2, 'CANCER_LIBRA.png'), 'PNG')
    os.replace(os.path.join(p2, 'CANCER_LIBRA.png'), os.path.join(p2, 'CANCER_LIBRA.jpg'))
    return p7, p2


def ana_yaz(tmp):
    rng = np.random.default_rng(3)
    a = np.zeros((300, 400, 4), np.uint8)
    a[60:240, 80:320, :3] = rng.integers(150, 255, (180, 240, 3)); a[60:240, 80:320, 3] = 255
    a[100:120, 100:300, 3] = 90
    y = os.path.join(tmp, 'CANCER_LIBRA_ana.png'); Image.fromarray(a, 'RGBA').save(y)
    return y, a


sonuc = []


def kontrol(ad, kosul):
    sonuc.append((ad, bool(kosul))); print(('PASS ' if kosul else 'FAIL ') + ad, flush=True)


with tempfile.TemporaryDirectory() as tmp:
    # 1) bilinen PASS
    p7, p2 = kur(os.path.join(tmp, 'a'))
    y, kay = ana_yaz(tmp)
    ms = K.sha_dosya(y)
    out = os.path.join(tmp, 'o1')
    rc = K.main(['--p7200', p7, '--p2000', p2, '--ana', y, '--manifest_sha', ms, '--cikti', out, '--burclar', 'CANCER,LIBRA'])
    r = json.load(open(os.path.join(out, 'OLCUM.json')))
    kontrol('PASS kosusu cikis 0', rc == 0)
    kontrol('iki isaret GECTI', all(r['tek_isaret'][b]['kapi'] == 'GECTI' for b in ('CANCER', 'LIBRA')))
    c = r['tek_isaret']['CANCER']; l = r['tek_isaret']['LIBRA']
    kontrol('sol isaret konumu olculdu (merkez x 600*3.6 +-15)', abs(c['merkez_tam'][0] - 2160) <= 15)
    kontrol('sag isaret konumu olculdu (merkez x 1400*3.6 +-15)', abs(l['merkez_tam'][0] - 5040) <= 15)
    kontrol('isaret merkez y (1960*3.6 +-15)', abs(r['konum_y']['en_az'] - 7056) <= 15)
    kontrol('tek_isaret PNG yazildi', all(os.path.exists(os.path.join(out, 'tek_isaret', f'{b}.png')) for b in ('CANCER', 'LIBRA')))
    kontrol('ana kapi GECTI, manifest ayni', r['ana']['kapi'] == 'GECTI' and r['ana']['manifest_ayni'] is True)
    yaz = os.path.join(out, 'ana', r['ana']['yazilan'])
    geri = np.asarray(Image.open(yaz).convert('RGBA'))
    kontrol('ana kayipsiz: cozulen dosya kaynakla piksel esit', np.array_equal(geri, kay))
    kontrol('OLCUM.md var ve GECTI', 'Sonuc: GECTI' in open(os.path.join(out, 'OLCUM.md'), encoding='utf-8').read())

    # 2) bilinen FAIL: referansta sag isaret farkli sekil
    p7b, p2b = kur(os.path.join(tmp, 'b'), sag2000='ucgen')
    out = os.path.join(tmp, 'o2')
    rc = K.main(['--p7200', p7b, '--p2000', p2b, '--cikti', out, '--burclar', 'LIBRA'])
    r = json.load(open(os.path.join(out, 'OLCUM.json')))
    kontrol('FAIL: farkli sekil -> cikis 3', rc == 3)
    kontrol('FAIL: farkli sekil -> LIBRA DUR', r['tek_isaret']['LIBRA']['kapi'] == 'DUR')

    # 3) bilinen FAIL: taraf ters (sol isaret sag referansla)
    eski = dict(K.ISARET)
    K.ISARET['LIBRA'] = ('CANCER_LIBRA', 'a')
    def ref_ters(p, t, _f=K.ref_isaret): return _f(p, 'b')
    K.ref_isaret = ref_ters
    out = os.path.join(tmp, 'o3')
    rc = K.main(['--p7200', p7, '--p2000', p2, '--cikti', out, '--burclar', 'LIBRA'])
    K.ref_isaret = ref_ters.__defaults__[0]; K.ISARET.clear(); K.ISARET.update(eski)
    kontrol('FAIL: ters esleme -> cikis 3', rc == 3)

    # 4) bilinen FAIL: ana manifest farkli
    out = os.path.join(tmp, 'o4')
    rc = K.main(['--p7200', p7, '--p2000', p2, '--ana', y, '--manifest_sha', '0' * 64, '--cikti', out, '--burclar', 'CANCER'])
    r = json.load(open(os.path.join(out, 'OLCUM.json')))
    kontrol('FAIL: manifest farkli -> ana DUR, cikis 3', rc == 3 and r['ana']['kapi'] == 'DUR' and r['ana']['manifest_ayni'] is False)

    # 5) bilinen FAIL: boyut siniri asimi -> dosya yazilmaz
    s0 = K.SINIR; K.SINIR = 100
    out = os.path.join(tmp, 'o5')
    rc = K.main(['--p7200', p7, '--p2000', p2, '--ana', y, '--manifest_sha', ms, '--cikti', out, '--burclar', 'CANCER'])
    K.SINIR = s0
    r = json.load(open(os.path.join(out, 'OLCUM.json')))
    kontrol('FAIL: sinir asimi -> ana DUR, dosya yok', rc == 3 and r['ana']['kapi'] == 'DUR' and not os.path.exists(os.path.join(out, 'ana')))

    # 6) kayipsiz kontrol gercekten FAIL verebiliyor mu (mutasyon): kayipli kayit esit sayilmamali
    b = __import__('io').BytesIO(); Image.fromarray(kay, 'RGBA').save(b, 'WEBP', quality=80)
    geri = np.asarray(Image.open(b).convert('RGBA'))
    kontrol('mutasyon: kayipli WEBP piksel esit DEGIL', not np.array_equal(geri, kay))

bas = sum(1 for _, k in sonuc if k)
print(f'{bas}/{len(sonuc)} PASS')
sys.exit(0 if bas == len(sonuc) else 1)
