"""denetim.py + denetim_cift.sh + galeri-denetim.yml testleri (Merkez 5 Ara karar 2). AG KAPALI (socket / urllib; alt surecte sitecustomize;
rclone sahte). Gercek kapi fonksiyonlari kosar (cikti_kapi, yazi_merkez, baslik_kapi): sentetik kart gorselleri (halka + sembol + 3 yazi satiri,
Canva basligi) ile her kapi icin bilinen PASS ve bilinen FAIL. Mutasyon: denetim.py'deki her kural kaynaktan bozulur, takim FAIL vermeli.
Kullanim: python test_denetim.py [--mutasyonsuz]
"""
import contextlib
import csv
import hashlib
import importlib.util
import io
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import urllib.request
from pathlib import Path

AG_DENEME = []


def _ag_yok(*a, **k):
    AG_DENEME.append(a[:1])
    raise AssertionError('gercek ag acilmaya calisildi')


socket.socket = _ag_yok
socket.create_connection = _ag_yok
urllib.request.urlopen = _ag_yok

HERE = Path(__file__).resolve().parent
KOK = HERE.parents[1]
KAYNAK_PY = HERE / 'denetim.py'
SH = HERE / 'denetim_cift.sh'
YML = KOK / '.github' / 'workflows' / 'galeri-denetim.yml'
sys.path.insert(0, str(HERE))
import cikti_kapi  # noqa: E402
from hazirla import KUTU  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

SONUC = []


def k(ad, ok, ayr=''):
    SONUC.append(bool(ok))
    print(('PASS ' if ok else 'FAIL ') + ad + ('' if ok else f'  ({str(ayr)[:300]})'), flush=True)


GOLD, KOYU, ACIK, ZEMIN, MUREKKEP = (205, 160, 70), (12, 16, 40), (250, 250, 248), (243, 238, 230), (45, 35, 30)
CIFT, ILAN, KOSU = 'ARIES_LEO', '9990001', '111_1'
BASLIK_X = [1150 + 60 * i for i in range(12)]


def poster(dr, kutu, zemin, ref, kay=0):
    x0, y0, x1, y1 = kutu
    dr.rectangle(kutu, fill=KOYU if zemin == 'koyu' else ACIK)
    cx, cy, r = ref
    X, Y = x0 + cx, y0 + cy
    dr.ellipse((X - r, Y - r, X + r, Y + r), outline=GOLD, width=2)
    s = int(r * 0.45)
    dr.ellipse((X - s, Y - s, X + s, Y + int(s * 0.6)), fill=GOLD)
    q = max(1, r // 60)
    yb = Y + r + 10 * q
    for i in (-1, 1):                                                 # burc isaretleri (2 bilesen)
        dr.rectangle((X + i * 30 * q - 4 * q, yb, X + i * 30 * q + 4 * q, yb + 8 * q), fill=GOLD)
    yi = yb + 20 * q
    for i in range(5):                                                # isimler (5 bilesen), kay = yatay kayma (bilinen FAIL)
        xa = X - 2 * 14 * q + i * 14 * q + kay
        dr.rectangle((xa - 3 * q, yi, xa + 3 * q, yi + 9 * q), fill=GOLD)
    ym = yi + 22 * q
    for i in range(6):                                                # mesaj (6 bilesen)
        xa = X - int(2.5 * 12 * q) + i * 12 * q
        dr.rectangle((xa - 2 * q, ym, xa + 2 * q, ym + 6 * q), fill=GOLD)


def kart(ek, kay=0, baslik_kay=0, altin=GOLD, murekkep=MUREKKEP):
    global GOLD
    eski, GOLD = GOLD, altin
    try:
        im = Image.new('RGB', (3000, 2250), ZEMIN)
        dr = ImageDraw.Draw(im)
        for (kutu, z), ref in zip(KUTU[ek], cikti_kapi.HALKA_REF.get(ek, [])):
            poster(dr, kutu, z, ref, kay if kutu is KUTU[ek][0][0] else 0)
        if ek in ('W07_MB', 'W08_DB', 'W09_PW'):
            for x in BASLIK_X:
                dr.rectangle((x + baslik_kay, 350, x + 16 + baslik_kay, 420), fill=murekkep)
        return im
    finally:
        GOLD = eski


def olcum(ek):
    v = dict(posterler=[dict(ogeler={o: {} for o in cikti_kapi.OGELER}, halka=list(ref)) for ref in cikti_kapi.HALKA_REF.get(ek, [])])
    v['baslik'] = dict(yazi_kutu=[BASLIK_X[0], 350, BASLIK_X[-1] + 16, 420]) if ek in ('W07_MB', 'W08_DB', 'W09_PW') else None
    return v


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


_ONBELLEK, _OB_DIZIN = {}, Path(tempfile.mkdtemp(prefix='dnt_ob_'))


def kaydet(im, p, q=95):
    key = (id(im), q)
    p = Path(p); p.parent.mkdir(parents=True, exist_ok=True)
    if key not in _ONBELLEK:
        _ONBELLEK[key] = _OB_DIZIN / f'{len(_ONBELLEK)}.jpg'
        im.save(_ONBELLEK[key], quality=q)
    shutil.copyfile(_ONBELLEK[key], p)


BAZ = {}


def baz():
    if not BAZ:
        BAZ.update(g6=kart('W06_GENEL', altin=(180, 140, 60)), y6=kart('W06_GENEL'), y6k=kart('W06_GENEL', kay=12),
                   g7=kart('W07_MB', altin=(180, 140, 60), murekkep=(90, 60, 20)), y7=kart('W07_MB'), y7b=kart('W07_MB', baslik_kay=30))
    return BAZ


def duzenek(root, y6='y6', y7='y7', csv_sha_bozuk=False, hazirla_bozuk=False, olcum_yok=False, uretim_yok=False, canli=True,
            bitti=None, yedek='20261205_120000'):
    """cift dizini D, kaynak csv, BITTI dizini -> dict"""
    B = baz()
    D = root / 'D'; kd = D / 'uretim' / KOSU
    f6, f7 = f'{CIFT}_W06_GENEL.jpg', f'{CIFT}_W07_MB.jpg'
    kaydet(B['g6'], D / 'g' / f6); kaydet(B['g7'], D / 'g' / f7)
    p6, p7 = kd / 'yeni' / f'{CIFT}_W06_GENEL_YENI_TUM_ALTIN.jpg', kd / 'yeni' / f'{CIFT}_W07_MB_YENI_TUM_ALTIN.jpg'
    kaydet(B[y6], p6); kaydet(B[y7], p7)
    (kd / 'IS.json').write_text(json.dumps({f6: KUTU['W06_GENEL'], f7: KUTU['W07_MB']}))
    if not olcum_yok:
        (kd / 'yeni' / 'OLCUM_TUM.json').write_text(json.dumps({f6: olcum('W06_GENEL'), f7: olcum('W07_MB')}))
    hz = {f6: dict(sha256=sha(D / 'g' / f6)), f7: dict(sha256=sha(D / 'g' / f7))}
    if hazirla_bozuk:
        hz[f6]['sha256'] = '0' * 64
    (kd / 'HAZIRLA.json').write_text(json.dumps(dict(dosyalar=hz)))
    satir = []
    for kk, p, r in (('W06_GENEL', p6, 6), ('W07_MB', p7, 7)):
        s = sha(p)
        if csv_sha_bozuk and kk == 'W06_GENEL':
            s = 'f' * 64
        satir.append(dict(cift=CIFT, ilan_no=ILAN, kart=kk, rank=r, drive_yol=f'OFIS/GALERI_YENI_ALTIN/{CIFT}/{KOSU}/yeni/{CIFT}_{kk}_YENI_TUM_ALTIN.jpg',
                          sha256=s, drive_id='x', boyut_bayt=p.stat().st_size, kaynak='test'))
    cp = root / 'kaynak.csv'
    with open(cp, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(satir[0])); w.writeheader(); w.writerows(satir)
    if uretim_yok:
        p6.unlink()
    if canli:
        cd = D / 'canli'; cd.mkdir(parents=True, exist_ok=True)
        (cd / 'GALERI.json').write_text(json.dumps(dict(gorseller=[dict(rank=i, listing_image_id=1000 + i) for i in range(1, 12)])))
        kaydet(B[y6], cd / 'r6_1006.jpg', q=80)      # W06 canli yeni (yeniden kodlanmis)
        kaydet(B['g7'], cd / 'r7_1007.jpg', q=80)                                             # W07 canli eski
    bd = root / 'BITTI'; bd.mkdir(exist_ok=True)
    if bitti:
        (bd / f'{ILAN}.json').write_text(json.dumps(bitti(satir)))
    return dict(D=D, csv=cp, bitti=bd, yedek=yedek, satir=satir)


def istisna_bos(root):
    p = root / 'ist.json'; p.write_text(json.dumps(dict(istisna=[]))); return p


def kos(M, root, d, ist=None, pafta=True):
    r = root / 'R.json'
    with contextlib.redirect_stdout(io.StringIO()):
        rc = M.main(['denetle', '--kaynak', str(d['csv']), '--cift', CIFT, '--dizin', str(d['D']), '--bitti', str(d['bitti']),
                     '--istisna', str(ist or istisna_bos(root)), '--rapor', str(r), '--pafta', str(root / 'pafta') if pafta else '',
                     '--yedek', d['yedek']])
    o = json.loads(r.read_text())
    return rc, o, {x['kart']: x for x in o['kartlar']}


def modul_yukle(kaynak=None, ad='denetim'):
    if kaynak is None:
        spec = importlib.util.spec_from_file_location(ad, KAYNAK_PY)
        m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    else:
        m = importlib.util.module_from_spec(importlib.util.spec_from_loader(ad, loader=None))
        m.__file__ = str(KAYNAK_PY)
        exec(compile(kaynak, str(KAYNAK_PY), 'exec'), m.__dict__)
    return m


@contextlib.contextmanager
def gecici():
    d = Path(tempfile.mkdtemp(prefix='dnt_'))
    try:
        yield d
    finally:
        shutil.rmtree(d, ignore_errors=True)


def senaryolar(M, rapor=True):
    out = []

    def t(ad, ok, ayr=''):
        out.append((ad, bool(ok)))
        if rapor:
            k(ad, ok, ayr)

    with gecici() as r:                                   # 1 bilinen PASS
        d = duzenek(r)
        rc, o, K = kos(M, r, d)
        t('bilinen PASS: W06 ve W07 PASS, cift PASS', rc == 0 and o['sonuc'] == 'PASS' and K['W06_GENEL']['sonuc'] == 'PASS'
          and K['W07_MB']['sonuc'] == 'PASS', [K[x]['neden'] for x in K])
        c6 = K['W06_GENEL'].get('cikti_olcum') or {}
        t('bilinen PASS: kapi d olculdu (k1 isimler fark 0)', (c6.get('k1_isimler_yazi') or {}).get('fark') == 0.0, c6)
        yz = K['W06_GENEL'].get('yazi') or {}
        t('ham yazi olcusu: W06 cikti ve galeri 3 kutu, halka var', all(len(yz.get(x) or []) == 3 and all(q.get('halka') for q in yz[x]) for x in ('cikti', 'galeri')), yz)
        t('bilinen PASS: baslik olculdu (IoU >= 0.95)', (K['W07_MB'].get('baslik_olcum') or {}).get('iou', 0) >= 0.95, K['W07_MB'].get('baslik_olcum'))
        t('canli icerik: W06 ICERIK_YENI, W07 ICERIK_ESKI', K['W06_GENEL']['canli']['durum'] == 'ICERIK_YENI'
          and K['W07_MB']['canli']['durum'] == 'ICERIK_ESKI', [K[x]['canli'] for x in K])
        t('bilinen PASS: pafta yok', not (r / 'pafta').exists() or not any((r / 'pafta').iterdir()))
    with gecici() as r:                                   # 2 kapi d FAIL (isimler 12 px kaymis)
        d = duzenek(r, y6='y6k')
        rc, o, K = kos(M, r, d)
        n6 = K['W06_GENEL']['neden']
        t('kapi d FAIL: W06 FAIL, neden isimler yazi merkezi', K['W06_GENEL']['sonuc'] == 'FAIL' and any('isimler yazi merkezi' in x for x in n6)
          and K['W07_MB']['sonuc'] == 'PASS' and o['sonuc'] == 'FAIL', n6)
        t('kapi d FAIL: pafta yazildi (en-boy korunur)', (r / 'pafta' / f'DENETIM_{CIFT}_W06_GENEL.jpg').is_file()
          and K['W06_GENEL'].get('pafta') == f'DENETIM_{CIFT}_W06_GENEL.jpg')
        if (r / 'pafta' / f'DENETIM_{CIFT}_W06_GENEL.jpg').is_file():
            w, h = Image.open(r / 'pafta' / f'DENETIM_{CIFT}_W06_GENEL.jpg').size
            t('pafta: iki kart yan yana, en-boy korunur (6040 x 2340 olcegi)', abs(w / h - 6040 / 2340) < 0.01, (w, h))
        c = (K['W06_GENEL'].get('cikti_olcum') or {}).get('k1_isimler_yazi') or {}
        ist = r / 'ist.json'
        ist.write_text(json.dumps(dict(istisna=[dict(dosya=f'{CIFT}_W06_GENEL.jpg', kutu=1, oge='isimler', kapi='d', cikti=c.get('cikti'),
                                                     galeri=c.get('galeri'), onay='test', kosu='t')])))
        rc, o, K = kos(M, r, d, ist=ist)
        t('goz onayli istisna (birebir): W06 PASS, istisna raporda', K['W06_GENEL']['sonuc'] == 'PASS' and K['W06_GENEL'].get('istisna'),
          (K['W06_GENEL']['neden'], K['W06_GENEL'].get('istisna')))
        ist.write_text(json.dumps(dict(istisna=[dict(dosya=f'{CIFT}_W06_GENEL.jpg', kutu=1, oge='isimler', kapi='d',
                                                     cikti=(c.get('cikti') or 0) + 1, galeri=c.get('galeri'), onay='test')])))
        rc, o, K = kos(M, r, d, ist=ist)
        t('istisna degeri farkli: W06 FAIL kalir', K['W06_GENEL']['sonuc'] == 'FAIL', K['W06_GENEL']['neden'])
    with gecici() as r:                                   # 3 baslik FAIL
        d = duzenek(r, y7='y7b')
        rc, o, K = kos(M, r, d)
        t('baslik FAIL: W07 FAIL (yazi sekli / iz)', K['W07_MB']['sonuc'] == 'FAIL' and any('yazi sekli' in x or 'iz' in x for x in K['W07_MB']['neden'])
          and K['W06_GENEL']['sonuc'] == 'PASS', K['W07_MB']['neden'])
    with gecici() as r:                                   # 4 dosya sha256 kaynaktan farkli
        d = duzenek(r, csv_sha_bozuk=True)
        rc, o, K = kos(M, r, d)
        t('sha256 kaynaktan farkli: W06 FAIL', K['W06_GENEL']['sonuc'] == 'FAIL' and any('sha256 kaynaktan farkli' in x for x in K['W06_GENEL']['neden']),
          K['W06_GENEL']['neden'])
    with gecici() as r:                                   # 5 boyut farkli
        d = duzenek(r)
        rows = list(csv.DictReader(open(d['csv'], encoding='utf-8')))
        rows[1]['boyut_bayt'] = str(int(rows[1]['boyut_bayt']) + 1)
        with open(d['csv'], 'w', newline='', encoding='utf-8') as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
        rc, o, K = kos(M, r, d)
        t('boyut kaynaktan farkli: W07 FAIL', K['W07_MB']['sonuc'] == 'FAIL' and any('boyutu' in x for x in K['W07_MB']['neden']), K['W07_MB']['neden'])
    with gecici() as r:                                   # 6 galeri girdisi uretimdekinden farkli
        d = duzenek(r, hazirla_bozuk=True)
        rc, o, K = kos(M, r, d)
        t('galeri girdisi HAZIRLA sha256 farkli: W06 FAIL', any('galeri girdisi uretimdekinden farkli' in x for x in K['W06_GENEL']['neden']),
          K['W06_GENEL']['neden'])
    with gecici() as r:                                   # 7 OLCUM_TUM yok
        d = duzenek(r, olcum_yok=True)
        rc, o, K = kos(M, r, d)
        t('OLCUM_TUM yok: iki kart FAIL (kapi kosulamadi)', all(K[x]['sonuc'] == 'FAIL' and any('kapi kosulamadi' in y for y in K[x]['neden']) for x in K),
          [K[x]['neden'] for x in K])
    with gecici() as r:                                   # 8 uretim dosyasi inmedi
        d = duzenek(r, uretim_yok=True)
        rc, o, K = kos(M, r, d)
        t('uretim dosyasi yok: W06 FAIL, W07 kapisi yine kosar', K['W06_GENEL']['sonuc'] == 'FAIL' and 'uretim dosyasi inmedi' in K['W06_GENEL']['neden']
          and K['W07_MB']['sonuc'] == 'PASS', [K[x]['neden'] for x in K])
    with gecici() as r:                                   # 9 IS.json'da kart yok
        d = duzenek(r)
        kd = d['D'] / 'uretim' / KOSU
        IS = json.loads((kd / 'IS.json').read_text()); IS.pop(f'{CIFT}_W07_MB.jpg'); (kd / 'IS.json').write_text(json.dumps(IS))
        rc, o, K = kos(M, r, d)
        t('IS.json icinde kart yok: W07 FAIL', K['W07_MB']['sonuc'] == 'FAIL' and any('IS.json icinde yok' in x for x in K['W07_MB']['neden']),
          K['W07_MB']['neden'])
    bitti_iyi = lambda s: dict(cift=CIFT, kosu='999', ts_utc='2026-12-05 11:00:00', galeri=[[i, 1000 + i, ''] for i in range(1, 12)],
                               dosyalar={x['kart']: dict(drive_yol=x['drive_yol'], sha256=x['sha256']) for x in s})
    with gecici() as r:                                   # 10 BITTI kimlik
        d = duzenek(r, bitti=bitti_iyi)
        rc, o, K = kos(M, r, d)
        t('BITTI kimlik: KIMLIK_YENI (id + sha)', all(K[x]['canli']['durum'] == 'KIMLIK_YENI' for x in K), [K[x]['canli'] for x in K])
    with gecici() as r:
        d = duzenek(r, bitti=lambda s: dict(bitti_iyi(s), galeri=[[i, 2000 + i, ''] for i in range(1, 12)]))
        rc, o, K = kos(M, r, d)
        t('BITTI kimlik farkli id: KIMLIK_FARKLI', all(K[x]['canli']['durum'] == 'KIMLIK_FARKLI' for x in K), [K[x]['canli'] for x in K])
    with gecici() as r:
        d = duzenek(r, bitti=lambda s: dict(bitti_iyi(s), dosyalar={x['kart']: dict(sha256='a' * 64) for x in s}))
        rc, o, K = kos(M, r, d)
        t('BITTI sha farkli: KIMLIK_FARKLI', all(K[x]['canli']['durum'] == 'KIMLIK_FARKLI' for x in K), [K[x]['canli'] for x in K])
    with gecici() as r:
        d = duzenek(r, bitti=bitti_iyi, yedek='20261205_100000')
        rc, o, K = kos(M, r, d)
        t('canli yedek BITTI kaydindan eski: KIMLIK_FARKLI', all(K[x]['canli']['durum'] == 'KIMLIK_FARKLI' and 'eski' in K[x]['canli']['neden'] for x in K),
          [K[x]['canli'] for x in K])
    with gecici() as r:
        d = duzenek(r, bitti=lambda s: dict(bitti_iyi(s), cift='LEO_LEO'))
        rc, o, K = kos(M, r, d)
        t('BITTI baska cift: kimlik kullanilmaz (icerik)', all(K[x]['canli']['durum'].startswith('ICERIK') for x in K), [K[x]['canli'] for x in K])
    with gecici() as r:                                   # 11 canli yok
        d = duzenek(r, canli=False)
        rc, o, K = kos(M, r, d)
        t('canli yedek yok: YOK (kart sonucu degismez)', all(K[x]['canli']['durum'] == 'YOK' and K[x]['sonuc'] == 'PASS' for x in K),
          [(K[x]['canli'], K[x]['neden']) for x in K])
    with gecici() as r:                                   # 12 liste + kaynak kapisi
        d = duzenek(r)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            M.main(['liste', '--kaynak', str(d['csv']), '--cift', CIFT])
        L = buf.getvalue().split()
        t('liste: IS / HAZIRLA / OLCUM + 2 uretim dosyasi', sorted(L) == sorted([f'{KOSU}/IS.json', f'{KOSU}/HAZIRLA.json', f'{KOSU}/yeni/OLCUM_TUM.json',
                                                                                f'{KOSU}/yeni/{CIFT}_W06_GENEL_YENI_TUM_ALTIN.jpg',
                                                                                f'{KOSU}/yeni/{CIFT}_W07_MB_YENI_TUM_ALTIN.jpg']), L)
        rows = list(csv.DictReader(open(d['csv'], encoding='utf-8')))
        rows[0]['drive_yol'] = rows[0]['drive_yol'].replace('W06_GENEL_YENI', 'W07_MB_YENI')
        with open(d['csv'], 'w', newline='', encoding='utf-8') as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                M.main(['liste', '--kaynak', str(d['csv']), '--cift', CIFT])
            t('kaynak: drive_yol karti tutmuyor -> DUR', False)
        except SystemExit as e:
            t('kaynak: drive_yol karti tutmuyor -> DUR', 'DUR' in str(e.code), e.code)
    with gecici() as r:                                   # 13 ozet
        a = r / 'a'; a.mkdir()
        (a / f'DENETIM_{CIFT}.json').write_text(json.dumps(dict(cift=CIFT, ilan=ILAN, kartlar=[
            dict(kart='W06_GENEL', rank=6, sonuc='FAIL', neden=['x farki'], canli=dict(durum='ICERIK_YENI'), pafta='p.jpg'),
            dict(kart='W07_MB', rank=7, sonuc='PASS', neden=[], canli=dict(durum='ICERIK_ESKI', neden='eski'), istisna=['ist1'])])))
        with contextlib.redirect_stdout(io.StringIO()):
            rc = M.main(['ozet', '--girdi', str(a), '--rapor', str(r / 'D.md'), '--json', str(r / 'D.json'), '--beklenen', CIFT, '--kosu', '1', '--yedek', 'y'])
        md = (r / 'D.md').read_text()
        t('ozet: tum ciftler var -> 0; FAIL satiri ve sayim', rc == 0 and 'kart: 2; PASS 1; FAIL 1' in md and '| W06_GENEL | 6 | ICERIK_YENI | x farki | p.jpg' in md
          and 'ist1' in md and 'ICERIK_ESKI' in md, md[:600])
        with contextlib.redirect_stdout(io.StringIO()):
            rc = M.main(['ozet', '--girdi', str(a), '--rapor', str(r / 'D.md'), '--json', str(r / 'D.json'), '--beklenen', f'{CIFT},LEO_LEO'])
        t('ozet: eksik cift -> cikis 1', rc == 1 and 'LEO_LEO' in (r / 'D.md').read_text())
        (a / 'DENETIM_BOZUK.json').write_text('{')
        with contextlib.redirect_stdout(io.StringIO()):
            rc = M.main(['ozet', '--girdi', str(a), '--rapor', str(r / 'D.md'), '--json', str(r / 'D.json'), '--beklenen', CIFT])
        t('ozet: okunamayan rapor -> cikis 1', rc == 1)
    return out


# ---------------------------------------------------------------- kabuk adimi (sahte rclone) ve is akisi
SAHTE_RCLONE = r'''#!/usr/bin/env python3
import fnmatch, os, shutil, sys
KOK = os.environ['SAHTE_DRIVE']
def yol(s):
    return os.path.join(KOK, s[len('gdrive:'):]) if s.startswith('gdrive:') else s
a = sys.argv[1:]
open(os.environ['SAHTE_LOG'], 'a').write(' '.join(a) + '\n')
cmd, src, dst = a[0], yol(a[1]), yol(a[2])
inc, exc, ff, i = [], [], None, 3
while i < len(a):
    if a[i] == '--include': inc.append(a[i + 1]); i += 2
    elif a[i] == '--exclude': exc.append(a[i + 1]); i += 2
    elif a[i] == '--files-from': ff = a[i + 1]; i += 2
    elif a[i] in ('--max-depth',): i += 2
    else: i += 1
if cmd == 'copyto':
    if not os.path.isfile(src): sys.exit(4)            # rclone: 4 = dosya yok
    os.makedirs(os.path.dirname(dst) or '.', exist_ok=True); shutil.copyfile(src, dst); sys.exit(0)
assert cmd == 'copy', cmd
if not os.path.isdir(src): sys.exit(3)                  # rclone: 3 = dizin yok
rc = 0
if ff:
    for r in [x.strip() for x in open(ff) if x.strip()]:
        s = os.path.join(src, r)
        if not os.path.isfile(s): rc = 1; continue
        os.makedirs(os.path.dirname(os.path.join(dst, r)), exist_ok=True); shutil.copyfile(s, os.path.join(dst, r))
    sys.exit(rc)
os.makedirs(dst, exist_ok=True)
for f in os.listdir(src):
    if os.path.isfile(os.path.join(src, f)) and (not inc or any(fnmatch.fnmatch(f, p) for p in inc)) and not any(fnmatch.fnmatch(f, p) for p in exc):
        shutil.copyfile(os.path.join(src, f), os.path.join(dst, f))
sys.exit(0)
'''

AG_KAPALI = "import socket, urllib.request\ndef _y(*a, **k):\n    raise SystemExit('AG_DENEMESI')\nsocket.socket = _y\nsocket.create_connection = _y\nurllib.request.urlopen = _y\n"


def kabuk_testi():
    with gecici() as r:
        d = duzenek(r / 'kur', bitti=None)
        dr = r / 'drive'
        O = dr / 'OFIS' / 'GALERI_YENI_ALTIN'
        shutil.copytree(d['D'] / 'uretim', O / CIFT)
        G, W, YD, CI = '20261029_103607', '40879133310', '20261205_120000', '20261030_190059'
        T = dr / 'ASTROLOVE' / 'TEMP'
        (T / 'POSTER_GALERI_V11' / G / 'W02_W06' / W).mkdir(parents=True)
        shutil.copy(d['D'] / 'g' / f'{CIFT}_W07_MB.jpg', T / 'POSTER_GALERI_V11' / G)
        shutil.copy(d['D'] / 'g' / f'{CIFT}_W06_GENEL.jpg', T / 'POSTER_GALERI_V11' / G / 'W02_W06' / W)
        shutil.copytree(d['D'] / 'canli', T / 'POSTER_GALERI_V11_YEDEK' / YD / f'{ILAN}_{CIFT}')
        (O / 'API' / 'BITTI').mkdir(parents=True)
        ws = r / 'ws'
        (ws / 'data' / 'galeri_yeni_altin').mkdir(parents=True)
        os.symlink(KOK / 'scripts', ws / 'scripts')
        shutil.copy(d['csv'], ws / 'data' / 'galeri_yeni_altin' / 'k.csv')
        (ws / 'data' / 'galeri_yeni_altin' / 'kapi_istisna.json').write_text(json.dumps(dict(istisna=[])))
        b = r / 'bin'; b.mkdir(); (b / 'rclone').write_text(SAHTE_RCLONE); (b / 'rclone').chmod(0o755)
        sc = r / 'sc'; sc.mkdir(); (sc / 'sitecustomize.py').write_text(AG_KAPALI)
        env = dict(os.environ, PATH=f'{b}:{Path(sys.executable).parent}:{os.environ["PATH"]}', SAHTE_DRIVE=str(dr), SAHTE_LOG=str(r / 'rc.log'), PYTHONPATH=str(sc),
                   L=CIFT, G=G, W=W, YD=YD, KAYNAK='data/galeri_yeni_altin/k.csv', CI_DAMGA=CI)
        p = subprocess.run(['bash', '-e', str(SH)], cwd=ws, env=env, capture_output=True, text=True, timeout=600)
        R = json.loads((ws / '_o' / f'DENETIM_{CIFT}.json').read_text()) if (ws / '_o' / f'DENETIM_{CIFT}.json').is_file() else {}
        K = {x['kart']: x for x in R.get('kartlar', [])}
        k('kabuk: sahte Drive ile cikis 0, rapor, iki kart PASS', p.returncode == 0 and K and all(x['sonuc'] == 'PASS' for x in K.values()),
          (p.returncode, p.stderr[-800:], [x.get('neden') for x in K.values()]))
        k('kabuk: canli yedek ilan klasorunden okundu', K.get('W06_GENEL', {}).get('canli', {}).get('durum') == 'ICERIK_YENI', K.get('W06_GENEL', {}).get('canli'))
        log = (r / 'rc.log').read_text()
        k('kabuk: rclone yalniz copy / copyto, hedef yerel (Drive yazimi yok)', all(x.split()[0] in ('copy', 'copyto') for x in log.splitlines())
          and all(not x.split()[2].startswith('gdrive:') for x in log.splitlines()), log)
        k('kabuk: alt surecte ag denemesi yok', 'AG_DENEMESI' not in p.stdout + p.stderr)
        shutil.rmtree(ws / '_o')
        os.remove(O / CIFT / KOSU / 'yeni' / f'{CIFT}_W06_GENEL_YENI_TUM_ALTIN.jpg')
        p = subprocess.run(['bash', '-e', str(SH)], cwd=ws, env=env, capture_output=True, text=True, timeout=600)
        R = json.loads((ws / '_o' / f'DENETIM_{CIFT}.json').read_text()) if (ws / '_o' / f'DENETIM_{CIFT}.json').is_file() else {}
        K = {x['kart']: x for x in R.get('kartlar', [])}
        k('kabuk: eksik uretim dosyasi kosuyu durdurmaz, kart FAIL', p.returncode == 0 and K.get('W06_GENEL', {}).get('sonuc') == 'FAIL',
          (p.returncode, p.stderr[-500:]))
        for ad, ek in (('bos L', dict(L='')), ('bos YD', dict(YD=''))):
            p = subprocess.run(['bash', '-e', str(SH)], cwd=ws, env=dict(env, **ek), capture_output=True, text=True, timeout=60)
            k(f'kabuk: girdi {ad} -> cikis 1', p.returncode == 1 and 'girdi bos' in p.stdout + p.stderr, p.returncode)
        p = subprocess.run(['bash', '-e', str(SH)], cwd=ws, env=dict(env, L='LEO_LEO'), capture_output=True, text=True, timeout=60)
        k('kabuk: kaynakta olmayan cift -> cikis 1', p.returncode == 1, (p.returncode, p.stderr[-300:]))


def yml_testi():
    import yaml
    Y = yaml.safe_load(YML.read_text())
    on = Y.get(True) or Y.get('on')
    k('yml: yalniz workflow_dispatch', list(on) == ['workflow_dispatch'])
    k('yml: permissions yalniz contents read', Y['permissions'] == {'contents': 'read'})
    t = YML.read_text()
    k('yml: Etsy sirri / token / kilit yok', all(x not in t for x in ('secrets.ETSY', 'etsy_common', 'kilit_bekle', 'TOKEN.json', 'scripts/etsy')))
    rc = [l.strip() for l in t.splitlines() if 'rclone ' in l and not l.strip().startswith('#')]
    yaz = [l for l in rc if l.startswith('rclone copy _') or l.startswith('if [ -d _a/pafta ]; then rclone copy')]
    k('yml: Drive yazimi yalniz DENETIM/<kosu> (H)', yaz and all('"$H' in l for l in yaz) and 'H="gdrive:OFIS/GALERI_YENI_ALTIN/DENETIM/$GITHUB_RUN_ID"' in t, yaz)
    k('yml: denetle adimi betigi cagirir', 'bash scripts/galeri_yeni_altin/denetim_cift.sh' in t)
    k('yml: surumler galeri-yeni-altin ile ayni', t.count('pillow==12.3.0 numpy==2.5.3 opencv-python-headless==5.0.0.93') == 2)
    ozet_adim_testi(Y)
    for ad, v, beklenen in (('yedek bos', '', 1), ('yedek dogru', '20261205_120000', 0), ('yedek bozuk', '2026120_120000', 1)):
        adim = next(s for s in Y['jobs']['plan']['steps'] if s.get('name') == 'Girdi kapisi')
        env = dict(os.environ, YD=v, G='20261029_103607', W='40879133310', C='TUM78')
        p = subprocess.run(['bash', '-e', '-c', adim['run']], env=env, capture_output=True, text=True)
        k(f'yml girdi kapisi: {ad} -> {beklenen}', (p.returncode != 0) == bool(beklenen), p.returncode)


def ozet_adim_testi(Y):
    """ozet isinin Ozet / Drive / Sonuc adimlari yerelde bash -e ile (sahte rclone): Drive'a yalniz DENETIM/<kosu>."""
    adim = {s.get('name'): s['run'] for s in Y['jobs']['ozet']['steps'] if s.get('name')}
    for ad, beklenen_eksik in (('tum ciftler', False), ('eksik cift', True)):
        with gecici() as r:
            ws = r / 'ws'; (ws / '_a' / 'pafta').mkdir(parents=True); os.symlink(KOK / 'scripts', ws / 'scripts')
            (ws / '_a' / f'DENETIM_{CIFT}.json').write_text(json.dumps(dict(cift=CIFT, ilan=ILAN, kartlar=[
                dict(kart='W06_GENEL', rank=6, sonuc='FAIL', neden=['x'], canli=dict(durum='ICERIK_YENI'), pafta='p.jpg')])))
            (ws / '_a' / 'pafta' / 'p.jpg').write_bytes(b'j')
            b = r / 'bin'; b.mkdir(); (b / 'rclone').write_text(SAHTE_RCLONE); (b / 'rclone').chmod(0o755)
            dr = r / 'drive'; dr.mkdir(); (r / 'home').mkdir()
            env = dict(os.environ, PATH=f'{b}:{Path(sys.executable).parent}:{os.environ["PATH"]}', SAHTE_DRIVE=str(dr), SAHTE_LOG=str(r / 'rc.log'),
                       HOME=str(r / 'home'), GITHUB_RUN_ID='777', GITHUB_STEP_SUMMARY=str(r / 'sum.md'), RCLONE_CONF_B64='W2dkcml2ZV0K',
                       GOOGLE_CLIENT_SECRET='', B=CIFT + (',LEO_LEO' if beklenen_eksik else ''), YD='20261205_120000')
            rc = [subprocess.run(['bash', '-e', '-c', adim[n]], cwd=ws, env=env, capture_output=True, text=True, timeout=120).returncode
                  for n in ('Ozet', 'Drive (OFIS/GALERI_YENI_ALTIN/DENETIM/<kosu>/)', 'Sonuc')]
            H = dr / 'OFIS' / 'GALERI_YENI_ALTIN' / 'DENETIM' / '777'
            ok = (rc[:2] == [0, 0] and (rc[2] != 0) == beklenen_eksik and (H / 'DURUM.md').is_file() and (H / 'DENETIM.json').is_file()
                  and (H / 'pafta' / 'p.jpg').is_file() and (H / 'cift' / f'DENETIM_{CIFT}.json').is_file() and not (H / 'RC').exists())
            yazim = [x.split()[2] for x in (r / 'rc.log').read_text().splitlines()]
            k(f'yml ozet adimlari ({ad}): Drive DENETIM/777, Sonuc cikisi', ok, (rc, sorted(str(p.relative_to(dr)) for p in dr.rglob('*') if p.is_file())))
            k(f'yml ozet adimlari ({ad}): rclone hedefi yalniz DENETIM/777', yazim and all(x.startswith('gdrive:OFIS/GALERI_YENI_ALTIN/DENETIM/777') for x in yazim), yazim)


# ---------------------------------------------------------------- mutasyonlar
MUTASYONLAR = [
    ('sha256 kapisi', [("            elif s != x['sha256']:\n", "            elif False:\n")]),
    ('boyut kapisi', [("            if x['boyut_bayt'] and int(x['boyut_bayt']) != b:", "            if False:")]),
    ('galeri girdisi kapisi', [("            elif hs != k['galeri_sha256']:", "            elif False:")]),
    ('cikti_kapi hatasi karta', [("        k['neden'] += r['hata'] + r['cikti'] + r['baslik']", "        k['neden'] += r['hata'] + r['baslik']")]),
    ('baslik hatasi karta', [("        k['neden'] += r['hata'] + r['cikti'] + r['baslik']", "        k['neden'] += r['hata'] + r['cikti']")]),
    ('kapi kosulamadi', [("        k['neden'] += r['hata'] + r['cikti'] + r['baslik']", "        k['neden'] += r['cikti'] + r['baslik']")]),
    ('istisna kullanilir', [("'--istisna', istisna, '--rapor', str(cr)])", "'--rapor', str(cr)])")]),
    ('uretim dosyasi yok', [("            k['neden'].append('uretim dosyasi inmedi'); prod = None", "            prod = None")]),
    ('IS.json icinde yok', [("            sonuc[f]['hata'].append(f'kapi kosulamadi: {f} {kosu}/IS.json icinde yok')", "            pass")]),
    ('BITTI id', [("        if bid != iid:\n", "        if False:\n")]),
    ('BITTI sha', [("        elif bsha != row['sha256']:", "        elif False:")]),
    ('BITTI cift', [("    if bitti and bitti.get('cift') == cift and", "    if bitti and")]),
    ('yedek BITTI zamani', [("        if yedek and rakam(bitti.get('ts_utc')) > rakam(yedek):", "        if False:")]),
    ('icerik eski', [("    if m_eski is not None and m_eski <= m_yeni:", "    if False:")]),
    ('baslik kapisi kosar', [("    if any(f.endswith(e + '.jpg') for f in alt for e in BASLIKLI):", "    if False:")]),
    ('kaynak drive_yol kapisi', [("        if not m or m['c'] != cift or m['kart'] != x['kart'] or x['kart'] not in KARTLAR:", "        if not m:")]),
    ('ozet eksik cift', [("    return 1 if eksik or hata else 0", "    return 0")]),
    ('sonuc FAIL', [("        k['sonuc'] = 'FAIL' if k['neden'] else 'PASS'", "        k['sonuc'] = 'PASS'")]),
]


def mutasyon_kos():
    src = KAYNAK_PY.read_text(encoding='utf-8')
    for kural, degis in MUTASYONLAR:
        m = src
        for eski, yeni in degis:
            if m.count(eski) != 1:
                k(f'MUTASYON {kural}: kaynak metni bulunamadi ({m.count(eski)} kez)', False, eski[:80]); break
            m = m.replace(eski, yeni)
        else:
            try:
                with contextlib.redirect_stdout(io.StringIO()):
                    r = senaryolar(modul_yukle(m, ad=f'dnt_mut_{abs(hash(kural))}'), rapor=False)
                fail = [a for a, ok in r if not ok]
            except (Exception, SystemExit) as e:   # noqa: BLE001
                fail = [f'istisna {str(e)[:80]}']
            k(f'MUTASYON {kural}: takim FAIL veriyor ({len(fail)} test)', bool(fail), 'mutasyon yakalanmadi')


def main():
    M = modul_yukle()
    senaryolar(M)
    yml_testi()
    kabuk_testi()
    if '--mutasyonsuz' not in sys.argv:
        mutasyon_kos()
    k('ag: hicbir gercek ag cagrisi denenmedi', not AG_DENEME, AG_DENEME[:3])
    n, p = len(SONUC), sum(SONUC)
    print(f'SONUC: {p}/{n} PASS', flush=True)
    return 0 if p == n else 1


if __name__ == '__main__':
    sys.exit(main())
