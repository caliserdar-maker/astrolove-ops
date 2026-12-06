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
sys.path.insert(0, str(KOK / 'scripts' / 'ops'))
import ci_parca  # noqa: E402  (6 Ara: CI parcalama; CI_PARCA yoksa 0/1 = eski davranis)
import cikti_kapi  # noqa: E402
from hazirla import KUTU  # noqa: E402
import numpy as np  # noqa: E402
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
        if ek in ('W07_MB', 'W08_DB', 'W09_PW', 'W10_WP'):
            for x in BASLIK_X:
                dr.rectangle((x + baslik_kay, 350, x + 24 + baslik_kay, 420), fill=murekkep)
        return im
    finally:
        GOLD = eski


def olcum(ek):
    v = dict(posterler=[dict(ogeler={o: {} for o in cikti_kapi.OGELER}, halka=list(ref)) for ref in cikti_kapi.HALKA_REF.get(ek, [])])
    v['baslik'] = dict(yazi_kutu=[BASLIK_X[0], 350, BASLIK_X[-1] + 24, 420]) if ek in ('W07_MB', 'W08_DB', 'W09_PW', 'W10_WP') else None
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
ESKI_ALTIN, ESKI_MUREKKEP = (150, 110, 40), (150, 100, 30)
KOSU2 = '222_1'


def baz():
    if not BAZ:
        BAZ.update(g6=kart('W06_GENEL', altin=ESKI_ALTIN), y6=kart('W06_GENEL'), y6k=kart('W06_GENEL', kay=12),
                   g7=kart('W07_MB', altin=ESKI_ALTIN, murekkep=ESKI_MUREKKEP), y7=kart('W07_MB'), y7b=kart('W07_MB', baslik_kay=30),
                   g10=kart('W10_WP', murekkep=ESKI_MUREKKEP), y10=kart('W10_WP'))
        a = np.asarray(BAZ['y7']).copy(); a[1600:2000] = np.roll(a[1600:2000], 40, axis=1)      # yazi bandi 40 px kaymis canli (bilinen FAIL)
        BAZ['y7kay'] = Image.fromarray(a)
    return BAZ


def duzenek(root, y6='y6', y7='y7', csv_sha_bozuk=False, hazirla_bozuk=False, hazirla_yok=False, olcum_yok=False, olcum_bozuk=False,
            olcum_degis=None, uretim_yok=False, galeri_yok=False, canli=True, canli_kaynak=None, bitti=None, yedek='20261205_120000',
            galeri_uretim=False):
    """cift dizini D (W06 + W07 kosu 111_1, W10 kosu 222_1), kaynak csv, BITTI dizini -> dict"""
    B = baz()
    D = root / 'D'
    kartlar = (('W06_GENEL', KOSU, 6, B['g6'], B[y6]), ('W07_MB', KOSU, 7, B[y7] if galeri_uretim else B['g7'], B[y7]), ('W10_WP', KOSU2, 10, B['g10'], B['y10']))
    satir, IS, OL, HZ = [], {}, {}, {}
    for kk, ko, r, g, y in kartlar:
        f = f'{CIFT}_{kk}.jpg'
        kaydet(g, D / 'g' / f)
        pp = D / 'uretim' / ko / 'yeni' / f'{CIFT}_{kk}_YENI_TUM_ALTIN.jpg'
        kaydet(y, pp)
        IS.setdefault(ko, {})[f] = KUTU[kk]
        OL.setdefault(ko, {})[f] = olcum(kk)
        HZ.setdefault(ko, {})[f] = dict(sha256=sha(D / 'g' / f))
        satir.append(dict(cift=CIFT, ilan_no=ILAN, kart=kk, rank=r, drive_yol=f'OFIS/GALERI_YENI_ALTIN/{CIFT}/{ko}/yeni/{CIFT}_{kk}_YENI_TUM_ALTIN.jpg',
                          sha256=sha(pp), drive_id='x', boyut_bayt=pp.stat().st_size, kaynak='test'))
    if csv_sha_bozuk:
        satir[0]['sha256'] = 'f' * 64
    if hazirla_bozuk:
        HZ[KOSU][f'{CIFT}_W06_GENEL.jpg']['sha256'] = '0' * 64
    if olcum_degis:
        olcum_degis(OL[KOSU], OL[KOSU2])
    for ko in (KOSU, KOSU2):
        kd = D / 'uretim' / ko
        (kd / 'IS.json').write_text(json.dumps(IS[ko]))
        if not hazirla_yok:
            (kd / 'HAZIRLA.json').write_text(json.dumps(dict(dosyalar=HZ[ko])))
        if not olcum_yok:
            (kd / 'yeni' / 'OLCUM_TUM.json').write_text('{' if olcum_bozuk else json.dumps(OL[ko]))
    cp = root / 'kaynak.csv'
    with open(cp, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=list(satir[0])); w.writeheader(); w.writerows(satir)
    if uretim_yok:
        (D / 'uretim' / KOSU / 'yeni' / f'{CIFT}_W06_GENEL_YENI_TUM_ALTIN.jpg').unlink()
    if galeri_yok:
        (D / 'g' / f'{CIFT}_W07_MB.jpg').unlink()
    if canli:
        cd = D / 'canli'; cd.mkdir(parents=True, exist_ok=True)
        (cd / 'GALERI.json').write_text(json.dumps(dict(gorseller=[dict(rank=i, listing_image_id=1000 + i) for i in range(1, 12)])))
        ck = {**dict(r6=B[y6], r7=B[y7], r10=B['y10']), **(canli_kaynak or {})}      # varsayilan: canli = uretim (yeniden kodlanmis q80)
        for ad, im in ck.items():
            kaydet(im if not isinstance(im, str) else B[im], cd / f'{ad}_10{ad[1:].zfill(2)}.jpg', q=80)
    bd = root / 'BITTI'; bd.mkdir(exist_ok=True)
    if bitti:
        (bd / f'{ILAN}.json').write_text(json.dumps(bitti(satir)))
    return dict(D=D, csv=cp, bitti=bd, yedek=yedek, satir=satir)


def istisna_bos(root):
    p = root / 'ist.json'; p.write_text(json.dumps(dict(istisna=[]))); return p


def kos(M, root, d, ist=None, pafta=True, daha_yeni=''):
    r = root / 'R.json'
    with contextlib.redirect_stdout(io.StringIO()):
        rc = M.main(['denetle', '--kaynak', str(d['csv']), '--cift', CIFT, '--dizin', str(d['D']), '--bitti', str(d['bitti']),
                     '--istisna', str(ist or istisna_bos(root)), '--rapor', str(r), '--pafta', str(root / 'pafta') if pafta else '',
                     '--yedek', d['yedek'], '--daha-yeni', daha_yeni])
    o = json.loads(r.read_text())
    return rc, o, {x['kart']: x for x in o['kartlar']}


_CF = {}


def _canli_fark_bellek(asil):
    """hiz: hazirla.canli_fark saf fonksiyon (ayni iki dosya -> ayni sonuc); anahtar iki dosyanin sha256'si. Kural degil, test edilen kod degil."""
    def f(im, cdn_yol):
        key = (sha(im.filename), sha(cdn_yol))
        if key not in _CF:
            _CF[key] = asil(im, cdn_yol)
        return dict(_CF[key])
    return f


def modul_yukle(kaynak=None, ad='denetim'):
    if kaynak is None:
        spec = importlib.util.spec_from_file_location(ad, KAYNAK_PY)
        m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    else:
        m = importlib.util.module_from_spec(importlib.util.spec_from_loader(ad, loader=None))
        m.__file__ = str(KAYNAK_PY)
        exec(compile(kaynak, str(KAYNAK_PY), 'exec'), m.__dict__)
    if not getattr(m.hazirla.canli_fark, '_bellek', False):
        m.hazirla.canli_fark = _canli_fark_bellek(m.hazirla.canli_fark); m.hazirla.canli_fark._bellek = True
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

    def nd(K, x):
        return K[x]['neden']

    with gecici() as r:                                   # 1 bilinen PASS (iki uretim kosusu, W10 dahil)
        d = duzenek(r)
        rc, o, K = kos(M, r, d)
        t('bilinen PASS: W06 / W07 / W10 PASS, cift PASS', rc == 0 and o['sonuc'] == 'PASS' and all(K[x]['sonuc'] == 'PASS' for x in K) and len(K) == 3,
          [(x, nd(K, x)) for x in K])
        c6 = K['W06_GENEL'].get('cikti_olcum') or {}
        t('bilinen PASS: kapi d olculdu (k1 isimler fark 0)', (c6.get('k1_isimler_yazi') or {}).get('fark') == 0.0, c6)
        yz = K['W06_GENEL'].get('yazi') or {}
        t('ham yazi olcusu: W06 cikti ve galeri 3 kutu, halka var', all(len(yz.get(x) or []) == 3 and all(q.get('halka') for q in yz[x]) for x in ('cikti', 'galeri')), yz)
        t('bilinen PASS: baslik olculdu (IoU >= 0.95)', (K['W07_MB'].get('baslik_olcum') or {}).get('iou', 0) >= 0.95, K['W07_MB'].get('baslik_olcum'))
        t('canli: uc kart ESLESME_YENI (yumusak olcu uretimle gecer, galeriyle gecmez)',
          all(K[x]['canli']['durum'] == 'ESLESME_YENI' for x in K), [K[x]['canli'] for x in K])
        t('kapsam: W10 goruntu olcumu yok, W07 baslik_kapi goruntuden', K['W10_WP']['kapsam']['goruntu'] == [] and 'baslik_kapi' in K['W07_MB']['kapsam']['goruntu'],
          [K[x]['kapsam'] for x in K])
        t('bilinen PASS: pafta yok', not (r / 'pafta').exists() or not any((r / 'pafta').iterdir()))
    with gecici() as r:                                   # 2 kapi d FAIL (isimler 12 px kaymis) + istisna
        d = duzenek(r, y6='y6k')
        rc, o, K = kos(M, r, d)
        n6 = nd(K, 'W06_GENEL')
        t('kapi d FAIL: W06 FAIL, neden isimler yazi merkezi', K['W06_GENEL']['sonuc'] == 'FAIL' and K['W06_GENEL']['kapi'] == 'FAIL'
          and any('isimler yazi merkezi' in x for x in n6) and K['W07_MB']['sonuc'] == 'PASS' and o['sonuc'] == 'FAIL', n6)
        pf = r / 'pafta' / f'DENETIM_{CIFT}_W06_GENEL.jpg'
        t('kapi d FAIL: pafta yazildi', pf.is_file() and K['W06_GENEL'].get('pafta') == pf.name)
        if pf.is_file():
            w, h = Image.open(pf).size
            t('pafta: iki kart yan yana, en-boy korunur (6040 x 2340 olcegi)', abs(w / h - 6040 / 2340) < 0.01, (w, h))
        c = (K['W06_GENEL'].get('cikti_olcum') or {}).get('k1_isimler_yazi') or {}
        ist = r / 'ist.json'
        ist.write_text(json.dumps(dict(istisna=[dict(dosya=f'{CIFT}_W06_GENEL.jpg', kutu=1, oge='isimler', kapi='d', cikti=c.get('cikti'),
                                                     galeri=c.get('galeri'), onay='test', kosu='t')])))
        rc, o, K = kos(M, r, d, ist=ist)
        t('goz onayli istisna (birebir): W06 PASS, istisna raporda', K['W06_GENEL']['sonuc'] == 'PASS' and K['W06_GENEL'].get('istisna'),
          (nd(K, 'W06_GENEL'), K['W06_GENEL'].get('istisna')))
        ist.write_text(json.dumps(dict(istisna=[dict(dosya=f'{CIFT}_W06_GENEL.jpg', kutu=1, oge='isimler', kapi='d',
                                                     cikti=(c.get('cikti') or 0) + 1, galeri=c.get('galeri'), onay='test')])))
        rc, o, K = kos(M, r, d, ist=ist)
        t('istisna degeri farkli: W06 FAIL kalir', K['W06_GENEL']['sonuc'] == 'FAIL', nd(K, 'W06_GENEL'))
    with gecici() as r:                                   # 3 baslik FAIL
        d = duzenek(r, y7='y7b', canli_kaynak=dict(r7='y7b'))
        rc, o, K = kos(M, r, d)
        t('baslik FAIL: W07 FAIL (yazi sekli / iz)', K['W07_MB']['sonuc'] == 'FAIL' and any('yazi sekli' in x or 'iz' in x for x in nd(K, 'W07_MB'))
          and K['W06_GENEL']['sonuc'] == 'PASS', nd(K, 'W07_MB'))

    def ol_degis(f):
        with gecici() as r:
            d = duzenek(r, olcum_degis=f)
            return kos(M, r, d)
    rc, o, K = ol_degis(lambda a, b: a[f'{CIFT}_W06_GENEL.jpg']['posterler'][0]['ogeler'].pop('isimler'))
    t('kapi a kaydi (oge bulunamadi): W06 FAIL', K['W06_GENEL']['sonuc'] == 'FAIL' and any('oge bulunamadi' in x for x in nd(K, 'W06_GENEL')), nd(K, 'W06_GENEL'))
    rc, o, K = ol_degis(lambda a, b: a[f'{CIFT}_W06_GENEL.jpg']['posterler'][2].update(halka=[213, 225, 157]))
    t('kapi b kaydi (halka +5): W06 FAIL', K['W06_GENEL']['sonuc'] == 'FAIL' and any('halka' in x and 'referans' in x for x in nd(K, 'W06_GENEL')), nd(K, 'W06_GENEL'))
    rc, o, K = ol_degis(lambda a, b: b[f'{CIFT}_W10_WP.jpg'].update(baslik=dict(yazi_kutu=[905, 350, 2000, 420])))
    t('kapi c kaydi W10 (baslik payi 5 < 10): W10 FAIL', K['W10_WP']['sonuc'] == 'FAIL' and any('baslik yazisi' in x for x in nd(K, 'W10_WP'))
      and K['W06_GENEL']['sonuc'] == 'PASS', nd(K, 'W10_WP'))
    rc, o, K = ol_degis(lambda a, b: b[f'{CIFT}_W10_WP.jpg'].update(baslik=None))
    t('kapi c kaydi W10 (baslik yok): W10 FAIL', K['W10_WP']['sonuc'] == 'FAIL', nd(K, 'W10_WP'))
    for ad, kw, kart_, parca in (('sha256 kaynaktan farkli', dict(csv_sha_bozuk=True), 'W06_GENEL', 'sha256 kaynaktan farkli'),
                                 ('galeri girdisi HAZIRLA sha256 farkli', dict(hazirla_bozuk=True), 'W06_GENEL', 'galeri girdisi uretimdekinden farkli'),
                                 ('HAZIRLA yok: dogrulanamadi', dict(hazirla_yok=True), 'W07_MB', 'galeri girdisi dogrulanamadi'),
                                 ('OLCUM_TUM yok: kapi kosulamadi', dict(olcum_yok=True), 'W07_MB', 'kapi kosulamadi'),
                                 ('OLCUM_TUM bozuk: kapi hatasi', dict(olcum_bozuk=True), 'W06_GENEL', 'kapi hatasi'),
                                 ('uretim dosyasi yok', dict(uretim_yok=True), 'W06_GENEL', 'uretim dosyasi inmedi'),
                                 ('galeri girdisi yok', dict(galeri_yok=True), 'W07_MB', 'galeri girdisi inmedi')):
        with gecici() as r:
            d = duzenek(r, **kw)
            rc, o, K = kos(M, r, d)
            t(f'{ad}: {kart_} FAIL', K[kart_]['sonuc'] == 'FAIL' and any(parca in x for x in nd(K, kart_)), nd(K, kart_))
            if ad == 'uretim dosyasi yok':
                t('uretim dosyasi yok: W07 kapisi yine kosar, PASS', K['W07_MB']['sonuc'] == 'PASS', nd(K, 'W07_MB'))
    with gecici() as r:                                   # boyut
        d = duzenek(r)
        rows = list(csv.DictReader(open(d['csv'], encoding='utf-8')))
        rows[1]['boyut_bayt'] = str(int(rows[1]['boyut_bayt']) + 1)
        with open(d['csv'], 'w', newline='', encoding='utf-8') as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
        rc, o, K = kos(M, r, d)
        t('boyut kaynaktan farkli: W07 FAIL', K['W07_MB']['sonuc'] == 'FAIL' and any('boyutu' in x for x in nd(K, 'W07_MB')), nd(K, 'W07_MB'))
    with gecici() as r:                                   # IS.json'da kart yok
        d = duzenek(r)
        kd = d['D'] / 'uretim' / KOSU
        IS = json.loads((kd / 'IS.json').read_text()); IS.pop(f'{CIFT}_W07_MB.jpg'); (kd / 'IS.json').write_text(json.dumps(IS))
        rc, o, K = kos(M, r, d)
        t('IS.json icinde kart yok: W07 FAIL', K['W07_MB']['sonuc'] == 'FAIL' and any('IS.json icinde yok' in x for x in nd(K, 'W07_MB')), nd(K, 'W07_MB'))
    # ---- canli
    with gecici() as r:
        d = duzenek(r, canli_kaynak=dict(r7='g7'))
        rc, o, K = kos(M, r, d)
        t('canlida eski kart: W07 ESLESME_ESKI, kart FAIL (kapi PASS)', K['W07_MB']['canli']['durum'] == 'ESLESME_ESKI' and K['W07_MB']['sonuc'] == 'FAIL'
          and K['W07_MB']['kapi'] == 'PASS', K['W07_MB']['canli'])
    with gecici() as r:
        d = duzenek(r, canli_kaynak=dict(r7='y7kay'))
        rc, o, K = kos(M, r, d)
        t('canli 40 px kaymis: W07 FARKLI, kart FAIL', K['W07_MB']['canli']['durum'] == 'FARKLI' and K['W07_MB']['sonuc'] == 'FAIL', K['W07_MB']['canli'])
    with gecici() as r:
        d = duzenek(r, galeri_uretim=True)
        rc, o, K = kos(M, r, d)
        t('canli eski ve yeniyle eslesiyor: W07 BELIRSIZ, kart FAIL', K['W07_MB']['canli']['durum'] == 'BELIRSIZ' and K['W07_MB']['sonuc'] == 'FAIL', K['W07_MB']['canli'])
    with gecici() as r:
        d = duzenek(r)
        (d['D'] / 'canli' / 'r7_1007.jpg').write_bytes((d['D'] / 'canli' / 'r7_1007.jpg').read_bytes()[:5000])
        rc, o, K = kos(M, r, d)
        t('kesik canli JPEG: W07 HATA, kart FAIL, ciftin diger kartlari raporda', K['W07_MB']['canli']['durum'] == 'HATA' and K['W07_MB']['sonuc'] == 'FAIL'
          and K['W06_GENEL']['sonuc'] == 'PASS', K['W07_MB']['canli'])
    with gecici() as r:
        d = duzenek(r, galeri_yok=True)
        rc, o, K = kos(M, r, d)
        t('galeri girdisi yok: canli DOGRULANAMADI (yeni yazilmaz)', K['W07_MB']['canli']['durum'] == 'DOGRULANAMADI', K['W07_MB']['canli'])
    with gecici() as r:
        d = duzenek(r, canli=False)
        rc, o, K = kos(M, r, d)
        t('canli yedek yok: YOK, kart FAIL', all(K[x]['canli']['durum'] == 'YOK' and K[x]['sonuc'] == 'FAIL' and K[x]['kapi'] == 'PASS' for x in K),
          [(K[x]['canli'], nd(K, x)) for x in K])
    with gecici() as r:
        d = duzenek(r)
        rc, o, K = kos(M, r, d, daha_yeni='20261206_010000')
        t('daha yeni canli yedek: YEDEK_ESKI, kart FAIL', all(K[x]['canli']['durum'] == 'YEDEK_ESKI' and K[x]['sonuc'] == 'FAIL' for x in K),
          [K[x]['canli'] for x in K])
    bitti_iyi = lambda s_: dict(cift=CIFT, kosu='999', ts_utc='2026-12-05 11:00:00', galeri=[[i, 1000 + i, ''] for i in range(1, 12)],
                                dosyalar={x['kart']: dict(drive_yol=x['drive_yol'], sha256=x['sha256']) for x in s_})
    for ad, bf, kw, bek in (('BITTI kimlik: KIMLIK_YENI (id + sha + drive_yol)', bitti_iyi, {}, 'KIMLIK_YENI'),
                            ('BITTI farkli id: KIMLIK_FARKLI', lambda s_: dict(bitti_iyi(s_), galeri=[[i, 2000 + i, ''] for i in range(1, 12)]), {}, 'KIMLIK_FARKLI'),
                            ('BITTI sha indirilenden farkli: KIMLIK_FARKLI', lambda s_: dict(bitti_iyi(s_), dosyalar={x['kart']: dict(drive_yol=x['drive_yol'],
                                                                                         sha256='a' * 64) for x in s_}), {}, 'KIMLIK_FARKLI'),
                            ('BITTI drive_yol farkli: KIMLIK_FARKLI', lambda s_: dict(bitti_iyi(s_), dosyalar={x['kart']: dict(drive_yol='OFIS/x',
                                                                                    sha256=x['sha256']) for x in s_}), {}, 'KIMLIK_FARKLI'),
                            ('canli yedek BITTI kaydindan eski: KIMLIK_FARKLI', bitti_iyi, dict(yedek='20261205_100000'), 'KIMLIK_FARKLI'),
                            ('BITTI baska cift: kimlik kullanilmaz (ESLESME)', lambda s_: dict(bitti_iyi(s_), cift='LEO_LEO'), {}, 'ESLESME_YENI')):
        with gecici() as r:
            d = duzenek(r, bitti=bf, **kw)
            rc, o, K = kos(M, r, d)
            t(ad, all(K[x]['canli']['durum'] == bek for x in K) and all((K[x]['sonuc'] == 'PASS') == (bek in ('KIMLIK_YENI', 'ESLESME_YENI')) for x in K),
              [K[x]['canli'] for x in K])
    with gecici() as r:                                   # BITTI var, kaynakta sha bos: indirilen dosya sha'si ile karsilastirilir
        d = duzenek(r, bitti=bitti_iyi)
        rows = list(csv.DictReader(open(d['csv'], encoding='utf-8')))
        for x in rows:
            x['sha256'] = ''
        with open(d['csv'], 'w', newline='', encoding='utf-8') as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
        rc, o, K = kos(M, r, d)
        t('kaynakta sha bos + BITTI: KIMLIK_YENI, bilgi notu', all(K[x]['canli']['durum'] == 'KIMLIK_YENI' and any('kaynakta sha256 yok' in b for b in K[x]['bilgi'])
                                                                  for x in K), [(K[x]['canli'], K[x]['bilgi']) for x in K])
    with gecici() as r:                                   # liste + kaynak kapisi
        d = duzenek(r)
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            M.main(['liste', '--kaynak', str(d['csv']), '--cift', CIFT])
        L = buf.getvalue().split()
        bek = [f'{ko}/{x}' for ko in (KOSU, KOSU2) for x in ('IS.json', 'HAZIRLA.json', 'yeni/OLCUM_TUM.json')] + \
              [f'{KOSU}/yeni/{CIFT}_W06_GENEL_YENI_TUM_ALTIN.jpg', f'{KOSU}/yeni/{CIFT}_W07_MB_YENI_TUM_ALTIN.jpg', f'{KOSU2}/yeni/{CIFT}_W10_WP_YENI_TUM_ALTIN.jpg']
        t('liste: iki kosunun IS / HAZIRLA / OLCUM + 3 uretim dosyasi', sorted(L) == sorted(bek), L)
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
    with gecici() as r:                                   # ozet
        a = r / 'a'; a.mkdir()
        (a / f'DENETIM_{CIFT}.json').write_text(json.dumps(dict(cift=CIFT, ilan=ILAN, kartlar=[
            dict(kart='W06_GENEL', rank=6, sonuc='FAIL', kapi='FAIL', neden=['x farki'], bilgi=['kaynakta sha256 yok (dosya)'],
                 canli=dict(durum='ESLESME_YENI', uretim=dict(p999=5, max=9, gecti=True)), pafta='p.jpg'),
            dict(kart='W07_MB', rank=7, sonuc='PASS', kapi='PASS', neden=[], bilgi=[], canli=dict(durum='KIMLIK_YENI'), istisna=['ist1'])])))
        kc = r / 'k.csv'
        kc.write_text('cift,kart\n' + f'{CIFT},W06_GENEL\n{CIFT},W07_MB\nLEO_LEO,W07_MB\n')
        with contextlib.redirect_stdout(io.StringIO()):
            rc = M.main(['ozet', '--girdi', str(a), '--rapor', str(r / 'D.md'), '--json', str(r / 'D.json'), '--beklenen', CIFT, '--kosu', '1', '--yedek', 'y',
                         '--kaynak', str(kc)])
        md = (r / 'D.md').read_text()
        t('ozet: tum ciftler -> 0; sayim, FAIL satiri, kapsam, bilgi, beklenen', rc == 0 and 'kart: 2; PASS 1; FAIL 1' in md
          and '| W06_GENEL | 6 | FAIL | ESLESME_YENI | x farki | p.jpg' in md and 'ist1' in md and 'W10_WP / W11_CI: goruntuden olcum YOK' in md
          and 'sha256 bos kart: 1' in md and 'W06_GENEL | 1 | 1 | 0 | 1' in md and '5 / 9 gecti' in md, md[:1500])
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
if a[0] == 'lsf':                                       # rclone lsf: dizin yoksa 3; --dirs-only 'ad/', --files-only + --include
    src = yol(a[1])
    if not os.path.isdir(src): sys.exit(3)
    inc = [a[i + 1] for i in range(len(a)) if a[i] == '--include']
    for f in sorted(os.listdir(src)):
        q = os.path.join(src, f)
        if '--dirs-only' in a and os.path.isdir(q): print(f + '/')
        elif '--files-only' in a and os.path.isfile(q) and (not inc or any(fnmatch.fnmatch(f, x) for x in inc)): print(f)
    sys.exit(0)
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
        for kk in ('W07_MB', 'W10_WP'):
            shutil.copy(d['D'] / 'g' / f'{CIFT}_{kk}.jpg', T / 'POSTER_GALERI_V11' / G)
        shutil.copy(d['D'] / 'g' / f'{CIFT}_W06_GENEL.jpg', T / 'POSTER_GALERI_V11' / G / 'W02_W06' / W)
        Y = T / 'POSTER_GALERI_V11_YEDEK'
        shutil.copytree(d['D'] / 'canli', Y / YD / f'{ILAN}_{CIFT}')
        (Y / '20261204_090000' / f'{ILAN}_{CIFT}').mkdir(parents=True)              # eski yedek, GALERI.json VAR: yalniz tarih karsilastirmasi eler
        (Y / '20261204_090000' / f'{ILAN}_{CIFT}' / 'GALERI.json').write_text('{}')
        (O / 'API' / 'BITTI').mkdir(parents=True)
        ws = r / 'ws'
        (ws / 'data' / 'galeri_yeni_altin').mkdir(parents=True)
        os.symlink(KOK / 'scripts', ws / 'scripts')
        shutil.copy(d['csv'], ws / 'data' / 'galeri_yeni_altin' / 'k.csv')
        (ws / 'data' / 'galeri_yeni_altin' / 'kapi_istisna.json').write_text(json.dumps(dict(istisna=[])))
        b = r / 'bin'; b.mkdir(); (b / 'rclone').write_text(SAHTE_RCLONE); (b / 'rclone').chmod(0o755)
        sc = r / 'sc'; sc.mkdir(); (sc / 'sitecustomize.py').write_text(AG_KAPALI)
        env = dict(os.environ, PATH=f'{b}:{Path(sys.executable).parent}:{os.environ["PATH"]}', SAHTE_DRIVE=str(dr), SAHTE_LOG=str(r / 'rc.log'),
                   PYTHONPATH=str(sc), L=CIFT, G=G, W=W, YD=YD, KAYNAK='data/galeri_yeni_altin/k.csv', CI_DAMGA=CI)

        def kos_sh(**ek):
            if (ws / '_o').exists():
                shutil.rmtree(ws / '_o')
            p = subprocess.run(['bash', '-e', str(SH)], cwd=ws, env=dict(env, **ek), capture_output=True, text=True, timeout=600)
            R = json.loads((ws / '_o' / f'DENETIM_{CIFT}.json').read_text()) if (ws / '_o' / f'DENETIM_{CIFT}.json').is_file() else {}
            return p, {x['kart']: x for x in R.get('kartlar', [])}
        p, K = kos_sh()
        k('kabuk: sahte Drive ile cikis 0, rapor, uc kart PASS', p.returncode == 0 and len(K) == 3 and all(x['sonuc'] == 'PASS' for x in K.values()),
          (p.returncode, p.stderr[-800:], [(x['kart'], x.get('neden')) for x in K.values()]))
        k('kabuk: canli yedek ilan klasorunden okundu (ESLESME_YENI)', K.get('W06_GENEL', {}).get('canli', {}).get('durum') == 'ESLESME_YENI', K.get('W06_GENEL', {}).get('canli'))
        log = (r / 'rc.log').read_text()
        k('kabuk: rclone yalniz copy / copyto / lsf, hedef yerel (Drive yazimi yok)', all(x.split()[0] in ('copy', 'copyto', 'lsf') for x in log.splitlines())
          and all(not x.split()[2].startswith('gdrive:') for x in log.splitlines() if x.split()[0] != 'lsf'), log)
        k('kabuk: alt surecte ag denemesi yok', 'AG_DENEMESI' not in p.stdout + p.stderr)
        (Y / '20261206_010000' / f'{ILAN}_{CIFT}').mkdir(parents=True)
        (Y / '20261206_010000' / f'{ILAN}_{CIFT}' / 'GALERI.json').write_text('{}')
        p, K = kos_sh()
        k('kabuk: daha yeni canli yedek -> YEDEK_ESKI, kart FAIL', p.returncode == 0 and K and all(x['canli']['durum'] == 'YEDEK_ESKI' and x['sonuc'] == 'FAIL'
                                                                                        for x in K.values()), (p.returncode, [x.get('canli') for x in K.values()]))
        shutil.rmtree(Y / '20261206_010000')
        os.remove(O / CIFT / KOSU / 'yeni' / f'{CIFT}_W06_GENEL_YENI_TUM_ALTIN.jpg')
        p, K = kos_sh()
        k('kabuk: eksik uretim dosyasi kosuyu durdurmaz, kart FAIL', p.returncode == 0 and K.get('W06_GENEL', {}).get('sonuc') == 'FAIL',
          (p.returncode, p.stderr[-500:]))
        shutil.rmtree(O / 'API' / 'BITTI')
        p, K = kos_sh()
        k('kabuk: API/BITTI okunamaz -> cikis 1, rapor yok', p.returncode == 1 and not K and 'BITTI okunamadi' in p.stdout + p.stderr, (p.returncode, p.stderr[-300:]))
        (O / 'API' / 'BITTI').mkdir(parents=True)
        Y.rename(Y.parent / 'YEDEK_GECICI')
        p, K = kos_sh()
        k('kabuk: canli yedek klasoru listelenemez -> cikis 1 (sessiz atlama yok)', p.returncode == 1 and not K and 'listelenemedi' in p.stdout + p.stderr,
          (p.returncode, p.stderr[-300:]))
        (Y.parent / 'YEDEK_GECICI').rename(Y)
        for ad, ek in (('bos L', dict(L='')), ('bos YD', dict(YD=''))):
            p, K = kos_sh(**ek)
            k(f'kabuk: girdi {ad} -> cikis 1', p.returncode == 1 and 'girdi bos' in p.stdout + p.stderr, p.returncode)
        p, K = kos_sh(L='LEO_LEO')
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
                dict(kart='W06_GENEL', rank=6, sonuc='FAIL', kapi='FAIL', neden=['x'], bilgi=[], canli=dict(durum='ESLESME_YENI'), pafta='p.jpg')])))
            (ws / '_a' / 'pafta' / 'p.jpg').write_bytes(b'j')
            b = r / 'bin'; b.mkdir(); (b / 'rclone').write_text(SAHTE_RCLONE); (b / 'rclone').chmod(0o755)
            dr = r / 'drive'; dr.mkdir(); (r / 'home').mkdir()
            env = dict(os.environ, PATH=f'{b}:{Path(sys.executable).parent}:{os.environ["PATH"]}', SAHTE_DRIVE=str(dr), SAHTE_LOG=str(r / 'rc.log'),
                       HOME=str(r / 'home'), GITHUB_RUN_ID='777', GITHUB_STEP_SUMMARY=str(r / 'sum.md'), RCLONE_CONF_B64='W2dkcml2ZV0K',
                       GOOGLE_CLIENT_SECRET='', B=CIFT + (',LEO_LEO' if beklenen_eksik else ''), YD='20261205_120000', KAYNAK='k.csv')
            (ws / 'k.csv').write_text('cift,kart\n' + f'{CIFT},W06_GENEL\n')
            rc = [subprocess.run(['bash', '-e', '-c', adim[n]], cwd=ws, env=env, capture_output=True, text=True, timeout=120).returncode
                  for n in ('Ozet', 'Drive (OFIS/GALERI_YENI_ALTIN/DENETIM/<kosu>/)', 'Sonuc')]
            H = dr / 'OFIS' / 'GALERI_YENI_ALTIN' / 'DENETIM' / '777'
            ok = ('W06_GENEL | 1 | 1 |' in ((H / 'DURUM.md').read_text() if (H / 'DURUM.md').is_file() else '') and rc[:2] == [0, 0] and (rc[2] != 0) == beklenen_eksik and (H / 'DURUM.md').is_file() and (H / 'DENETIM.json').is_file()
                  and (H / 'pafta' / 'p.jpg').is_file() and (H / 'cift' / f'DENETIM_{CIFT}.json').is_file() and not (H / 'RC').exists())
            yazim = [x.split()[2] for x in (r / 'rc.log').read_text().splitlines()]
            k(f'yml ozet adimlari ({ad}): Drive DENETIM/777, Sonuc cikisi', ok, (rc, sorted(str(p.relative_to(dr)) for p in dr.rglob('*') if p.is_file())))
            k(f'yml ozet adimlari ({ad}): rclone hedefi yalniz DENETIM/777', yazim and all(x.startswith('gdrive:OFIS/GALERI_YENI_ALTIN/DENETIM/777') for x in yazim), yazim)


# ---------------------------------------------------------------- mutasyonlar
MUTASYONLAR = [
    ('sha256 kapisi', [("            elif s != x['sha256']:\n", "            elif False:\n")]),
    ('boyut kapisi', [("            if x['boyut_bayt'] and int(x['boyut_bayt']) != b:", "            if False:")]),
    ('galeri girdisi kapisi', [("            elif hs != k['galeri_sha256']:", "            elif False:")]),
    ('HAZIRLA yok FAIL', [("                k['neden'].append('galeri girdisi dogrulanamadi (HAZIRLA kaydi / sha256 yok)')",
                           "                k['bilgi'].append('galeri girdisi dogrulanamadi (HAZIRLA kaydi / sha256 yok)')")]),
    ('galeri girdisi inmedi', [("            k['neden'].append('galeri girdisi inmedi'); g = None", "            g = None")]),
    ('cikti_kapi hatasi karta', [("        k['neden'] += r['hata'] + r['cikti'] + r['baslik']", "        k['neden'] += r['hata'] + r['baslik']")]),
    ('baslik hatasi karta', [("        k['neden'] += r['hata'] + r['cikti'] + r['baslik']", "        k['neden'] += r['hata'] + r['cikti']")]),
    ('kapi kosulamadi', [("        k['neden'] += r['hata'] + r['cikti'] + r['baslik']", "        k['neden'] += r['cikti'] + r['baslik']")]),
    ('kapi hatasi yakalanir', [("            sonuc[f]['hata'].append(f'kapi hatasi (yazi_merkez / cikti_kapi): {str(e)[:160]}')", "            pass")]),
    ('istisna kullanilir', [("'--istisna', istisna, '--rapor', str(cr)])", "'--rapor', str(cr)])")]),
    ('uretim dosyasi yok', [("            k['neden'].append('uretim dosyasi inmedi'); prod = None", "            prod = None")]),
    ('IS.json icinde yok', [("            sonuc[f]['hata'].append(f'kapi kosulamadi: {f} {kosu}/IS.json icinde yok')", "            pass")]),
    ('BITTI id', [("        if bid != iid:\n", "        if False:\n")]),
    ('BITTI sha indirilen', [("        if bd.get('sha256') != k.get('sha256'):", "        if False:")]),
    ('BITTI drive_yol', [("        if bd.get('drive_yol') != row['drive_yol']:", "        if False:")]),
    ('BITTI cift', [("    if bitti and bitti.get('cift') == cift and", "    if bitti and")]),
    ('yedek BITTI zamani', [("        if yedek and rakam(bitti.get('ts_utc')) > rakam(yedek):", "        if False:")]),
    ('daha yeni yedek', [("    if daha_yeni:\n", "    if False:\n")]),
    ('canli yeni yalniz galeri gecmezse', [("    if gu and not gg:", "    if gu:")]),
    ('canli eski', [("    if gg and not gu:", "    if False:")]),
    ('canli karta', [("        if k['canli']['durum'] not in CANLI_YENI:", "        if False:")]),
    ('canli olcu hatasi yakalanir', [("            return dict(r, durum='HATA', neden=f'canli olcu hatasi: {str(e)[:120]}')", "            raise")]),
    ('galeri yokken canli yeni yazilmaz', [("    if r.get('galeri') is None:\n", "    if False:\n")]),
    ('baslik kapisi kosar', [("    if any(f.endswith(e + '.jpg') for f in alt for e in BASLIKLI):", "    if False:")]),
    ('kaynak drive_yol kapisi', [("        if not m or m['c'] != cift or m['kart'] != x['kart'] or x['kart'] not in KARTLAR:", "        if not m:")]),
    ('ozet eksik cift', [("    return 1 if eksik or hata else 0", "    return 0")]),
    ('sonuc FAIL', [("        k['sonuc'] = 'FAIL' if k['neden'] else 'PASS'", "        k['sonuc'] = 'PASS'")]),
]


def mutasyon_kos():
    src = KAYNAK_PY.read_text(encoding='utf-8')
    idx = []
    for j, (kural, degis) in ci_parca.sec(MUTASYONLAR):
        idx.append(j)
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
    return idx


def main():
    ilk = ci_parca.oku()[0] == 0   # temel takim ve ag kontrolu yalniz parca 0'da (test sayisi parcalar toplaminda ayni kalir)
    idx = []
    if ilk:
        M = modul_yukle()
        senaryolar(M)
        yml_testi()
        kabuk_testi()
    if '--mutasyonsuz' not in sys.argv:
        idx = mutasyon_kos()
    if ilk:
        k('ag: hicbir gercek ag cagrisi denenmedi', not AG_DENEME, AG_DENEME[:3])
    elif AG_DENEME:
        k('ag: hicbir gercek ag cagrisi denenmedi (parca)', False, AG_DENEME[:3])
    n, p = len(SONUC), sum(SONUC)
    ci_parca.yaz('galeri_denetim', len(MUTASYONLAR), idx, SONUC)
    print(f'SONUC: {p}/{n} PASS', flush=True)
    return 0 if p == n else 1


if __name__ == '__main__':
    sys.exit(main())
