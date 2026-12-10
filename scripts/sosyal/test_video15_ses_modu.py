#!/usr/bin/env python3
"""video-15sn-ornek.yml mod=ses sahte testi (PR #119). AG KAPALI: bu surecte socket bastan engellenir; alt surec Python'larina
sitecustomize ile ayni engel konur; rclone / ffmpeg / ffprobe PATH'e konan sahte araclardir (Drive = yerel klasor).
Is akisinin ses isindeki GERCEK kabuk bloklari (yml'den okunur) bash -e ile kosar (GitHub varsayilani).
Sahte ffmpeg: -c copy olmadan birlestirme goruntu akisini degistirir (yeniden kodlama); atrim baslangici ses dosyasina islenir.
Bilinen PASS ve bilinen FAIL durumlari asagida (durumlar()); sinir degerleri (ses suresi 15.049 / 15.051, LUFS -17.0 / -17.05,
gercek tepe -1.1 / -1.0 dBTP) dahil; ozet adi OZET_SES_<kosu no>_<deneme no>.txt bicimiyle denetlenir.
rclone taramasi (rclone_denetimi) KAZARA GERILEME KORUMASIDIR, TAM GUVENLIK DEGILDIR: bilerek gizleme (r""clone, base64 | bash,
eval, printf ile komut kurma vb.) yakalanmaz; guvenlik siniri bagimsiz inceleme + izinli komut/bayrak listesidir.
Mutasyon: yml'deki kapilar tek tek bozulur, her mutasyonda en az bir durum kirmiziya donmeli (test FAIL veremiyorsa zayif test).
Kullanim: python3 -I scripts/sosyal/test_video15_ses_modu.py [--mutasyonsuz | --yalniz-mutasyon]"""
import csv
import hashlib
import json
import os
import random
import re
import shutil
import socket
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml


def _ag_yok(*a, **k):
    raise AssertionError('gercek ag acilmaya calisildi')


socket.socket = _ag_yok
socket.create_connection = _ag_yok

KOK = Path(__file__).resolve().parents[2]
YML = KOK / '.github/workflows/video-15sn-ornek.yml'
PY = sys.executable.replace('\\', '/')
KAYNAK = 'VIDEO15_KAYNAK_T'
CIKTI = 'VIDEO15_CIKTI_T'
KOSU_NO = str(random.SystemRandom().randrange(10**9, 10**11))
DENEME_NO = '2'


def bash_yolu():
    for b in (os.environ.get('TEST_BASH'), 'C:/Program Files/Git/bin/bash.exe'):
        if b and os.path.exists(b):
            return b
    return shutil.which('bash')


BASH = bash_yolu()

SITE = r'''
import socket, sys
def _ag_yok(*a, **k):
    raise AssertionError('gercek ag acilmaya calisildi')
socket.socket = _ag_yok
socket.create_connection = _ag_yok
for s in (sys.stdout, sys.stderr):
    try:
        s.reconfigure(newline='\n')
    except Exception:
        pass
'''

# Sahte araclar. Medya dosyasi = JSON (goruntu akisi ozeti v, kare, boyut, fps, ses codec, ses suresi, lufs, tepe, muzik kesiti).
SAHTE = r'''
import json, os, shutil, sys
arac, a = sys.argv[1], sys.argv[2:]
E = os.environ
DRIVE = E['FAKE_DRIVE']

def oku(p):
    with open(p) as f:
        return json.load(f)

def yaz(p, d, boyut=0):
    os.makedirs(os.path.dirname(os.path.abspath(p)), exist_ok=True)
    s = json.dumps(d)
    with open(p, 'w') as f:
        f.write(s + ' ' * max(0, boyut - len(s)))

def dyol(x):
    assert x.startswith('gdrive:'), x
    return os.path.join(DRIVE, x[len('gdrive:'):])

def arg(k):
    return a[a.index(k) + 1] if k in a else None

if arac == 'rclone':
    k = a[0]
    if k == 'lsf':
        yol = dyol(a[1])
        if not os.path.isdir(yol):
            sys.exit(3)
        if '--dirs-only' in a and '-R' not in a:
            for n in sorted(os.listdir(yol)):
                if os.path.isdir(os.path.join(yol, n)):
                    print(n + '/')
                    if E.get('FAKE_IKI_KAYNAK') and n == E['KAYNAK_KLASOR'] and yol.endswith('OFIS'):
                        print(n + '/')
                    if E.get('FAKE_IKI_CIKTI') and n == E['KLASOR'] and yol.endswith('OFIS'):
                        print(n + '/')
                    if E.get('FAKE_IKI_OFIS') and n == 'OFIS' and os.path.normpath(yol) == os.path.normpath(DRIVE):
                        print(n + '/')
        elif '--files-only' in a and '-R' in a:
            for r, _, fs in os.walk(yol):
                for f in fs:
                    print(os.path.relpath(os.path.join(r, f), yol).replace(os.sep, '/'))
        else:
            sys.exit('sahte rclone lsf: bilinmeyen bicim ' + ' '.join(a))
    elif k == 'mkdir':
        os.makedirs(dyol(a[1]), exist_ok=True)
    elif k == 'copyto':
        s, d = a[1], a[2]
        s = dyol(s) if s.startswith('gdrive:') else s
        d = dyol(d) if d.startswith('gdrive:') else d
        if not os.path.isfile(s):
            sys.exit(3)
        if a[2].startswith('gdrive:') and E.get('FAKE_YAZIM_HATA') and E['FAKE_YAZIM_HATA'] in a[2]:
            sys.exit(5)
        os.makedirs(os.path.dirname(os.path.abspath(d)), exist_ok=True)
        shutil.copyfile(s, d)
    else:
        sys.exit('sahte rclone: izinsiz komut ' + k)

elif arac == 'ffprobe':
    f = oku(a[-1])
    e = arg('-show_entries')
    st = arg('-select_streams') or ''
    m = {'format=duration': 'dur', 'stream=nb_read_frames': 'kare', 'stream=width,height': 'wh',
         'stream=r_frame_rate': 'r', 'stream=codec_name': 'ac'}
    if e == 'stream=duration' and st == 'a:0':
        print(f['ad'])
    elif e in m:
        print(f[m[e]])
    else:
        sys.exit('sahte ffprobe: bilinmeyen ' + e)

elif arac == 'ffmpeg':
    gir = [a[i + 1] for i, x in enumerate(a) if x == '-i']
    cik = a[-1]
    fmt = arg('-f')
    if fmt == 'null':
        if arg('-af') != 'ebur128=peak=true':
            sys.exit('sahte ffmpeg: olcum ebur128=peak=true olmali: ' + str(arg('-af')))
        f = oku(gir[0])
        lu, tp = f['lufs'], f.get('tp', -3.0)
        if os.path.basename(gir[0]) == 'yayin.mp4':
            lu = float(E.get('FAKE_LUFS_YAYIN', lu)); tp = float(E.get('FAKE_TP_YAYIN', tp))
        sys.stderr.write('[Parsed_ebur128_0 @ 0x1] t: 1.0  TARGET:-23 LUFS  M: -30.0 S:-120.7  I: -70.0 LUFS  LRA: 0.0 LU  TPK: -5.0 dBFS\n')
        sys.stderr.write('[Parsed_ebur128_0 @ 0x1] Summary:\n\n  Integrated loudness:\n    I:         %.1f LUFS\n'
                         '    Threshold: %.1f LUFS\n\n  Loudness range:\n    LRA:         4.0 LU\n\n'
                         '  True peak:\n    Peak:       %.1f dBFS\n' % (lu, lu - 10, tp))
    elif fmt == 'streamhash':
        f = oku(gir[0])
        if E.get('FAKE_AKIS_BOS'):
            sys.exit(0)
        if not f.get('v'):
            sys.exit(1)
        print('0,v,SHA256=' + f['v'])
    elif fmt == 'f32le':
        with open(cik, 'wb') as g:
            g.write(b'\0' * 16)
    elif 'pcm_f32le' in a:
        f = oku(gir[0])
        af = arg('-af')
        tr = [x for x in af.split(',') if x.startswith('atrim=')][0][6:]
        p = dict(x.split('=') for x in tr.split(':'))
        yaz(cik, {'lufs': f['lufs'], 'ad': 15.0, 'bas': float(p['start']), 'son': float(p['end'])})
    elif any(x.startswith('volume=') for x in a):
        f = oku(gir[0])
        g = float([x for x in a if x.startswith('volume=')][0][7:-2])
        d = {'lufs': round(f['lufs'] + g, 2), 'tp': float(E.get('FAKE_TP_SES', '-3.0')), 'ac': E.get('FAKE_SES_AC', 'aac'),
             'ad': float(E.get('FAKE_SES_AD', '15.0')), 'bas': f['bas'], 'son': f['son']}
        if E.get('FAKE_SES_LUFS'):
            d['lufs'] = float(E['FAKE_SES_LUFS'])
        if E.get('FAKE_SES_SESSIZ'):  # sessiz katman: ebur128 I -70.0 LUFS, tepe -inf
            d.update(lufs=-70.0, tp=float('-inf'))
        yaz(cik, d)
    elif '1:a' in a:
        v, s = oku(gir[0]), oku(gir[1])
        d = {k: v[k] for k in ('v', 'kare', 'wh', 'r')}
        d.update({k: s[k] for k in ('ac', 'ad', 'lufs', 'tp', 'bas', 'son')})
        kopya = arg('-c') == 'copy' or arg('-c:v') == 'copy'
        if not kopya:
            d['v'] = 'YENIDEN_KODLANDI_' + d['v']
        if E.get('FAKE_GORUNTU_DEGIS') == os.path.basename(cik):
            d['v'] += 'x'
        yaz(cik, d, int(E.get('FAKE_BOYUT_' + os.path.basename(cik).split('.')[0].upper(), '0')))
    else:
        sys.exit('sahte ffmpeg: bilinmeyen cagri ' + ' '.join(a))
'''

EGRI = r'''
import json, os, sys
json.dump({'sahte': True}, open(sys.argv[2], 'w'))
sys.exit(0 if os.environ.get('FAKE_SES_EGRI', 'PASS') == 'PASS' else 1)
'''


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def slug_of(c):
    a, b = c.lower().split('_')
    return f'{a}-and-{b}'


def adimlar(yml_metin):
    d = yaml.safe_load(yml_metin)
    st = d['jobs']['ses']['steps']
    bul = lambda bas: [s['run'] for s in st if s.get('name', '').startswith(bas)]
    g, k, b = bul('Girdi denetimi'), bul('Klasor + ses katmani'), bul('Birlestirme')
    assert len(g) == len(k) == len(b) == 1, 'ses isinde adim bulunamadi'
    return g[0], k[0], b[0]


class Ortam:
    def __init__(self, ciftler):
        self.t = Path(tempfile.mkdtemp(prefix='v15ses_'))
        self.bin, self.site, self.ws = self.t / 'bin', self.t / 'site', self.t / 'ws'
        self.drive, self.tmp = self.t / 'drive', self.t / 'runner_tmp'
        self.ofis = self.drive / 'OFIS'
        # tuzak klasorler: grep -cx yerine grep -c olursa ESKI_<ad>/ da sayilir (K14)
        for p in (self.bin, self.site, self.ws / 'scripts/sosyal', self.ws / 'data/pod', self.ofis, self.tmp,
                  self.drive / 'ESKI_OFIS', self.ofis / f'ESKI_{KAYNAK}', self.ofis / f'ESKI_{CIKTI}'):
            p.mkdir(parents=True, exist_ok=True)
        (self.site / 'sitecustomize.py').write_text(SITE)
        (self.bin / 'sahte.py').write_text(SAHTE)
        sp = str(self.bin / 'sahte.py').replace('\\', '/')
        for arac in ('rclone', 'ffmpeg', 'ffprobe'):
            (self.bin / arac).write_text(f'#!/bin/bash\nexec "{PY}" "{sp}" {arac} "$@"\n', newline='\n')
        (self.bin / 'python3').write_text(f'#!/bin/bash\nexec "{PY}" "$@"\n', newline='\n')
        for f in self.bin.iterdir():
            f.chmod(0o755)
        (self.ws / 'scripts/sosyal/video15_ses_egrisi.py').write_text(EGRI)
        shutil.copyfile(KOK / 'data/pod/pod78_ids.csv', self.ws / 'data/pod/pod78_ids.csv')
        self.ciftler = ciftler

    def kaynak_kur(self, bozuk):
        kk = self.ofis / KAYNAK
        for c in self.ciftler:
            slug = slug_of(c)
            v = {'v': 'G' + c, 'kare': 450, 'wh': '1080x1920', 'r': '30/1', 'ac': 'aac', 'ad': 15.0, 'lufs': -16.0}
            v.update(bozuk.get('kaynak_ek', {}))
            o = dict(v, v='O' + c)
            o.update(bozuk.get('onizleme_ek', {}))
            ps, po = kk / 'SESSIZ' / f'{slug}-15sn-sessiz.mp4', kk / 'ONIZLEME' / f'{slug}-15sn-onizleme.mp4'
            for p, d in ((ps, v), (po, o)):
                p.parent.mkdir(parents=True, exist_ok=True)
                p.write_text(json.dumps(d))
            ol = {'cift': c, 'sonuc': 'PASS', 'yazi_kapak_kapisi': 'PASS', 'sessiz_sha256': sha(ps), 'onizleme_sha256': sha(po)}
            for k2, v2 in bozuk.get('olcum', {}).items():
                if v2 is None:
                    ol.pop(k2, None)
                else:
                    ol[k2] = v2
            if bozuk.get('sessiz_degis'):
                ps.write_text(json.dumps(dict(v, ek=1)))
            if bozuk.get('onizleme_degis'):
                po.write_text(json.dumps(dict(o, ek=1)))
            op = kk / 'OLCUM' / f'{slug}.json'
            op.parent.mkdir(parents=True, exist_ok=True)
            if not bozuk.get('olcum_yok'):
                op.write_text(json.dumps(ol))
        m = self.ofis / 'MUZIK/aday.m4a'
        m.parent.mkdir(parents=True, exist_ok=True)
        m.write_text(json.dumps({'dur': 40.0, 'lufs': -21.3}))

    def kos(self, run, env_ek):
        f = self.t / 'adim.sh'
        f.write_text(run, newline='\n')
        env = dict(os.environ)
        env['PATH'] = str(self.bin) + os.pathsep + env['PATH']
        env['PYTHONPATH'] = str(self.site)
        env.update(FAKE_DRIVE=str(self.drive), GITHUB_WORKSPACE=str(self.ws).replace('\\', '/'), GITHUB_RUN_ID=KOSU_NO, GITHUB_RUN_ATTEMPT=DENEME_NO,
                   RUNNER_TEMP=str(self.tmp).replace('\\', '/'), KLASOR=CIKTI, KAYNAK_KLASOR=KAYNAK, VAR_OLAN='dur',
                   MUZIK='OFIS/MUZIK/aday.m4a', MUZIK_BAS='10', CIFTLER=','.join(self.ciftler))
        env.update(env_ek)
        r = subprocess.run([BASH, '-e', str(f).replace('\\', '/')], cwd=self.ws, env=env, capture_output=True, text=True,
                           timeout=900)
        return r.returncode, r.stdout + r.stderr

    def temizle(self):
        shutil.rmtree(self.t, ignore_errors=True)


C2 = [c for c in (r['cift'] for r in csv.DictReader(open(KOK / 'data/pod/pod78_ids.csv'))) if c in ('LEO_LIBRA', 'ARIES_VIRGO')]
assert len(C2) == 2, C2


def girdi_durumlari():
    # (ad, env, beklenen cikis 0 mi)
    return [('girdi gecerli', {}, True),
            ('girdi klasor bos', {'KLASOR': ''}, False),
            ('girdi klasor == kaynak_klasor', {'KLASOR': KAYNAK}, False),
            ('girdi klasor yol iceriyor', {'KLASOR': 'A/B'}, False),
            ('girdi muzik ..', {'MUZIK': 'OFIS/../x.m4a'}, False),
            ('girdi muzik uzantisi', {'MUZIK': 'OFIS/MUZIK/aday.txt'}, False),
            ('girdi muzik_bas -3', {'MUZIK_BAS': '-3'}, False),
            ('girdi var_olan', {'VAR_OLAN': 'sil'}, False),
            ('girdi ciftler kucuk harf', {'CIFTLER': 'leo_libra'}, False),
            ('girdi kaynak_klasor yol iceriyor', {'KAYNAK_KLASOR': 'A/B'}, False),
            ('girdi kaynak_klasor bos', {'KAYNAK_KLASOR': ''}, False),
            ('girdi muzik_bas 600 PASS (sinir)', {'MUZIK_BAS': '600'}, True),
            ('girdi muzik_bas 601', {'MUZIK_BAS': '601'}, False)]


def D(ad, k=True, b=True, ciftler=('LEO_LIBRA',), bozuk=None, env=None, hazirlik=None, b_rc=None, dosya=True, ozet=True,
      json_adet=None):
    """k: klasor adimi PASS mi; b: ciftlerin sonucu PASS mi (None: birlestirme kosulmaz); b_rc: birlestirme cikis kodu 0 mi
    (verilmezse b); dosya / ozet: Drive dosya ve ozet denetimi yapilsin mi; json_adet: islenen cift sayisi"""
    return dict(ad=ad, k=k, b=b if k else None, ciftler=list(ciftler), bozuk=bozuk or {}, env=env or {}, hazirlik=hazirlik,
                b_rc=b if b_rc is None else b_rc, dosya=dosya, ozet=ozet, json_adet=json_adet)


def durumlar():
    return [
        D('PASS 2 cift', ciftler=C2),
        D('M19 kaynak_klasor yok (KK=0)', k=False, hazirlik='kaynak_sil'),
        D('M19 kaynak_klasor 2 adet (KK=2)', k=False, env={'FAKE_IKI_KAYNAK': '1'}),
        D('cikti klasoru dolu + dur', k=False, hazirlik='dolu'),
        D('N24 cikti klasoru 2 adet', k=False, hazirlik='bos_cikti', env={'FAKE_IKI_CIKTI': '1', 'VAR_OLAN': 'devam'}),
        D('cikti klasoru dolu + devam', hazirlik='dolu', env={'VAR_OLAN': 'devam'}),
        D('cikti klasoru toplu klasoru (SESSIZ/)', k=False, hazirlik='sessiz_klasoru', env={'VAR_OLAN': 'devam'}),
        D('devam + SES ayni muzik', hazirlik='ayni_ses', env={'VAR_OLAN': 'devam'}),
        D('devam + SES baska muzik', k=False, hazirlik='baska_ses', env={'VAR_OLAN': 'devam'}),
        D('muzik kisa', k=False, env={'MUZIK_BAS': '30'}),
        D('M06 ses 15.049 sn PASS', env={'FAKE_SES_AD': '15.049'}),
        D('M06 ses 15.051 sn FAIL', b=False, env={'FAKE_SES_AD': '15.051'}),
        D('QC kare 449', b=False, bozuk={'kaynak_ek': {'kare': 449}}),
        D('QC boyut 1080x1918', b=False, bozuk={'kaynak_ek': {'wh': '1080x1918'}}),
        D('QC fps 25/1', b=False, bozuk={'kaynak_ek': {'r': '25/1'}}),
        D('QC ses codec mp3', b=False, env={'FAKE_SES_AC': 'mp3'}),
        D('yayin 10 MB ustu', b=False, env={'FAKE_BOYUT_YAYIN': '10000001'}),
        D('onizleme 6.5 MB ustu', b=False, env={'FAKE_BOYUT_ONIZLEME': '6500001'}),
        D('goruntu akisi degisti (yayin)', b=False, env={'FAKE_GORUNTU_DEGIS': 'yayin.mp4'}),
        D('goruntu akisi degisti (onizleme)', b=False, env={'FAKE_GORUNTU_DEGIS': 'onizleme.mp4'}),
        D('goruntu akisi ozeti bos', b=False, env={'FAKE_AKIS_BOS': '1'}),
        D('kaynak OLCUM yok', b=False, bozuk={'olcum_yok': 1}),
        D('kaynak OLCUM sonuc FAIL', b=False, bozuk={'olcum': {'sonuc': 'FAIL'}}),
        D('kaynak OLCUM sonuc eksik', b=False, bozuk={'olcum': {'sonuc': None}}),
        D('kaynak OLCUM yazi_kapak_kapisi FAIL', b=False, bozuk={'olcum': {'yazi_kapak_kapisi': 'FAIL'}}),
        D('kaynak OLCUM yazi_kapak_kapisi eksik', b=False, bozuk={'olcum': {'yazi_kapak_kapisi': None}}),
        D('kaynak sessiz sha farkli', b=False, bozuk={'sessiz_degis': 1}),
        D('kaynak onizleme sha farkli', b=False, bozuk={'onizleme_degis': 1}),
        D('ses egrisi kapisi FAIL', b=False, env={'FAKE_SES_EGRI': 'FAIL'}),
        D('LUFS -15.2 PASS', env={'FAKE_LUFS_YAYIN': '-15.2'}),
        D('LUFS -17.0 PASS (sinir)', env={'FAKE_LUFS_YAYIN': '-17.0'}),
        D('LUFS -17.05 FAIL', b=False, env={'FAKE_LUFS_YAYIN': '-17.05'}),
        D('LUFS -17.5 FAIL', b=False, env={'FAKE_LUFS_YAYIN': '-17.5'}),
        D('tepe -1.1 dBTP PASS (sinir)', env={'FAKE_TP_YAYIN': '-1.1'}),
        D('tepe -1.0 dBTP FAIL', b=False, env={'FAKE_TP_YAYIN': '-1.0'}),
        D('ses katmani tepe -1.1 dBTP PASS (sinir)', env={'FAKE_TP_SES': '-1.1'}),
        D('ses katmani tepe -1.0 dBTP FAIL', k=False, env={'FAKE_TP_SES': '-1.0'}),
        D('muzik_bas 20 kullanilir', env={'MUZIK_BAS': '20'}),
        D('B02 Drive kokunde 2 OFIS', k=False, env={'FAKE_IKI_OFIS': '1'}),
        D('B13 yalniz onizleme QC kare 449', b=False, bozuk={'onizleme_ek': {'kare': 449}}),
        D('B16 HEPSI 78 cift islenir', env={'CIFTLER': 'HEPSI'}, b_rc=False, json_adet=78),
        D('B17 Drive yazim hatasi yutulmaz', env={'FAKE_YAZIM_HATA': 'YAYIN/'}, b_rc=False, dosya=False),
        D('B18 OZET yazim hatasi yutulmaz', env={'FAKE_YAZIM_HATA': 'OZET_SES'}, b_rc=False, ozet=False),
        D('B08 ses katmani sessiz (-inf tepe)', k=False, env={'FAKE_SES_SESSIZ': '1'}),
        D('ses katmani LUFS -17.5 FAIL', k=False, env={'FAKE_SES_LUFS': '-17.5'}),
        D('ses katmani LUFS -15.0 PASS (sinir)', env={'FAKE_SES_LUFS': '-15.0', 'FAKE_LUFS_YAYIN': '-15.0'}),
    ]


def hazirla(o, h, klasor_run):
    c = o.ofis / CIKTI
    if h == 'kaynak_sil':
        shutil.rmtree(o.ofis / KAYNAK)
    elif h == 'dolu':
        p = c / 'YAYIN/eski.mp4'
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text('{}')
    elif h == 'bos_cikti':
        c.mkdir(parents=True)
    elif h == 'sessiz_klasoru':
        (c / 'SESSIZ').mkdir(parents=True)
    elif h == 'ayni_ses':
        rc, log = o.kos(klasor_run, {})
        assert rc == 0, 'hazirlik kosusu FAIL: ' + log[-500:]
        shutil.rmtree(o.ws / '_s')
    elif h == 'baska_ses':
        p = c / 'SES/muzik-15sn.m4a'
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps({'baska': 'muzik'}))


def durum_kos(yml_metin, d, ayrinti=False):
    _, k_run, b_run = adimlar(yml_metin)
    o = Ortam(d['ciftler'])
    env = d['env']
    try:
        o.kaynak_kur(d['bozuk'])
        hazirla(o, d['hazirlik'], k_run)
        rc, log = o.kos(k_run, env)
        sorun = []
        if (rc == 0) != d['k']:
            sorun.append(f'klasor adimi rc={rc} beklenen {"0" if d["k"] else "!=0"}')
        cik = o.ofis / CIKTI
        ses_lufs = float(env.get('FAKE_SES_LUFS', '-16.0'))
        if rc == 0 and d['k']:
            bilgi = json.loads((o.ws / '_s/ses_bilgi.json').read_text())
            if bilgi.get('ses_lufs') != ses_lufs:
                sorun.append(f"ses katmani {ses_lufs} LUFS degil: {bilgi.get('ses_lufs')}")
        if rc == 0 and d['b'] is not None:
            rc2, log2 = o.kos(b_run, env)
            log += log2
            if (rc2 == 0) != d['b_rc']:
                sorun.append(f'birlestirme rc={rc2} beklenen {"0" if d["b_rc"] else "!=0"}')
            ozetler = sorted(x.name for x in cik.glob('OZET_SES*'))
            if d['ozet'] and (ozetler != [f'OZET_SES_{KOSU_NO}_{DENEME_NO}.txt']
                              or not re.fullmatch(r'OZET_SES_[0-9]+_[0-9]+\.txt', ozetler[0])):
                sorun.append(f'ozet adi OZET_SES_<kosu no>_<deneme no>.txt degil: {ozetler}')
            if d['json_adet'] is not None and len(list((o.ws / '_a').glob('*.json'))) != d['json_adet']:
                sorun.append(f"islenen cift {len(list((o.ws / '_a').glob('*.json')))}, beklenen {d['json_adet']}")
            bas = float(env.get('MUZIK_BAS', '10'))
            for c in d['ciftler']:
                slug = slug_of(c)
                jp = o.ws / '_a' / f'{c}.json'
                if not jp.exists():
                    sorun.append(f'{c} json yok'); continue
                j = json.loads(jp.read_text())
                if (j['sonuc'] == 'PASS') != d['b']:
                    sorun.append(f"{c} sonuc {j['sonuc']} hata={j['hata']}")
                yay = cik / 'YAYIN' / f'{slug}-15sn.mp4'
                olc = cik / 'OLCUM' / f'{slug}.json'
                if not d['dosya']:
                    continue
                if d['b']:
                    if not (yay.exists() and olc.exists()):
                        sorun.append(f'{c} PASS ama YAYIN/OLCUM yazilmadi'); continue
                    oj = json.loads(olc.read_text())
                    if oj.get('lufs') is None or oj.get('lufs_kapisi') != 'PASS' or oj.get('tepe_kapisi') != 'PASS' or oj.get('tepe_dBTP') is None:
                        sorun.append(f'{c} OLCUM lufs/tepe alani eksik')
                    m = oj.get('muzik') or {}
                    if (m.get('muzik') != 'OFIS/MUZIK/aday.m4a' or m.get('muzik_bas') != bas
                            or m.get('muzik_sha256') != sha(o.ofis / 'MUZIK/aday.m4a')
                            or m.get('ses_sha256') != sha(cik / 'SES/muzik-15sn.m4a')
                            or m.get('ses_dosyasi') != 'SES/muzik-15sn.m4a'
                            or m.get('ses_tepe_dBTP') != float(env.get('FAKE_TP_SES', '-3.0'))
                            or m.get('ses_lufs') != ses_lufs):
                        sorun.append(f'{c} OLCUM muzik alanlari yanlis: {m}')
                    if not j['goruntu_ayni']:
                        sorun.append(f'{c} goruntu_ayni false')
                    yj = json.loads(yay.read_text())
                    if yj.get('bas') != bas or yj.get('son') != bas + 15:
                        sorun.append(f"{c} muzik kesiti {yj.get('bas')}-{yj.get('son')}, beklenen {bas}-{bas + 15}")
                else:
                    if yay.exists() or olc.exists():
                        sorun.append(f'{c} FAIL ama YAYIN/OLCUM yazildi')
                    if not (cik / 'FAIL' / slug / 'olcum.json').exists():
                        sorun.append(f'{c} FAIL olcumu FAIL/ altina yazilmadi')
        if ayrinti and sorun:
            print(f'--- {d["ad"]} ---\n' + log[-3000:])
        return sorun
    finally:
        o.temizle()


def girdi_kos(yml_metin, d):
    ad, env, beklenen = d
    g_run, _, _ = adimlar(yml_metin)
    o = Ortam(['LEO_LIBRA'])
    try:
        rc, log = o.kos(g_run, env)
        return [] if (rc == 0) == beklenen else [f'girdi rc={rc} beklenen {"0" if beklenen else "!=0"}: {log[-300:]}']
    finally:
        o.temizle()


KILIT_GRUBU = 'video-15sn-ornek-${{ inputs.klasor || github.run_id }}'
IZINLI_RCLONE = {'copyto', 'copy', 'lsf', 'mkdir'}
BEKLENEN_KOSUL = {
    'kes': "inputs.mod == 'tek'",
    'hazirla': "inputs.mod == 'toplu'",
    'toplu': "inputs.mod == 'toplu'",
    'topla': "always() && inputs.mod == 'toplu' && needs.hazirla.result == 'success'",
    'ses': "inputs.mod == 'ses'",
    'mod_denetim': "inputs.mod != 'tek' && inputs.mod != 'toplu' && inputs.mod != 'ses'",
}


IZINLI_BAYRAK = {'-q', '-R', '--dirs-only', '--files-only'}
IZINLI_RCLONE_ORTAM = {'RCLONE_CONF_B64', 'RCLONE_CONFIG_GDRIVE_CLIENT_SECRET'}
# tarayicinin kendi bilinen PASS / FAIL ornekleri (statik() her kosuda dener)
RCLONE_PASS_ORNEK = ['mkdir -p ~/.config/rclone; umask 077', 'rm -rf "$RUNNER_TEMP/w" ~/.config/rclone',
                     'rm -rf ~/.config/rclone m.mp4 d.mp4', 'command -v rclone >/dev/null && break',
                     'curl -fsSL https://rclone.org/install.sh | sudo bash', 'printf x > ~/.config/rclone/rclone.conf',
                     'N=$(rclone lsf gdrive: --dirs-only | grep -cx x || true)', 'rclone copyto a "gdrive:b" -q || H=1',
                     'E=$(rclone lsf "gdrive:OFIS/$K" -R --files-only | wc -l)']
RCLONE_FAIL_ORNEK = ['/usr/bin/rclone delete gdrive:x', './rclone delete gdrive:x', '${RC:-rclone} delete gdrive:x',
                     'shell: /usr/bin/rclone delete {0}', 'rclone -q delete gdrive:x', 'rclone ' + chr(92) + '\n  deletefile gdrive:x',
                     'RC=rclone', 'RC=$(command -v rclone)', 'rc() { rclone "$@"; }', 'sh -c "rclone cleanup gdrive:"',
                     'rclone copyto a gdrive:b --backup-dir gdrive:c', 'rclone copyto a gdrive:b -q --suffix .eski',
                     'rclone copyto a gdrive:b --compare-dest=gdrive:c', 'X=1 RCLONE_BACKUP_DIR=gdrive:c true',
                     'alias r=rclone', 'rclone moveto a gdrive:b']


def rclone_denetimi(yml_metin):
    """Drive'da tasima / silme / esitleme / yan yazma yok: is akisindaki HER rclone gecisi bir cagri sayilir ve
    (1) alt komut IZINLI_RCLONE icinde, (2) tum bayraklari IZINLI_BAYRAK icinde olmali (--backup-dir, --suffix, --compare-dest,
    --delete-* vb. FAIL); (3) RCLONE_* ortam degiskeni yalniz IZINLI_RCLONE_ORTAM. Satir devami birlestirilir; yol onekli
    (/usr/bin/rclone, ./rclone) ve ${X:-rclone} gecisleri de cagridir. Cagri sayilmayanlar: yorum satirlari, ~/.config/rclone
    yapilandirma klasoru, rclone.org / rclone.conf adlari, `command -v rclone` varlik denetimi (yalniz $( ) disinda).
    KAZARA GERILEME KORUMASIDIR, TAM GUVENLIK DEGILDIR: r""clone, base64 | bash, eval ile kurulan komut yakalanmaz."""
    s = []
    for v in sorted(set(re.findall(r'RCLONE_[A-Z0-9_]+', yml_metin)) - IZINLI_RCLONE_ORTAM):
        s.append(f'izinsiz rclone ortam degiskeni: {v}')
    metin = re.sub(r'\\[ \t]*\r?\n[ \t]*', ' ', yml_metin)
    for satir in metin.splitlines():
        if satir.strip().startswith('#'):
            continue
        for m in re.finditer(r'(?<!\w)rclone(?![\w.-])', satir):
            once, sonra = satir[:m.start()], satir[m.end():]
            if once.endswith('~/.config/'):
                continue
            if re.search(r'command[ \t]+-v[ \t]+$', once) and not re.search(r'\$\([ \t]*command[ \t]+-v[ \t]+$', once) \
                    and re.match(r'[ \t]*(>|&&|\|\||;|$)', sonra):
                continue
            if re.search(r'=[ \t]*["\']?$', once) or re.search(r'(which|type|alias)[ \t]+$', once):
                s.append(f'rclone degiskene/takma ada atanmis: {satir.strip()[:120]}')
                continue
            parca = re.split(r'\|\||&&|[|;)>]', sonra, maxsplit=1)[0]
            alt = None
            for tok in parca.split():
                tok = tok.strip('"\'')
                if tok.startswith('-'):
                    if tok.split('=')[0] not in IZINLI_BAYRAK:
                        s.append(f'izinsiz rclone bayragi: {tok} ({satir.strip()[:120]})')
                    continue
                if alt is None:
                    alt = tok
            if alt not in IZINLI_RCLONE:
                s.append(f'izinsiz rclone komutu: {alt} ({satir.strip()[:120]})')
    return s


def tarayici_oz_denetimi():
    s = []
    for x in RCLONE_PASS_ORNEK:
        if rclone_denetimi(x):
            s.append(f'tarayici yanlis FAIL: {x} -> {rclone_denetimi(x)}')
    for x in RCLONE_FAIL_ORNEK:
        if not rclone_denetimi(x):
            s.append(f'tarayici kacirdi: {x}')
    return s


def statik(yml_metin):
    d = yaml.safe_load(yml_metin)
    s = []
    jobs = d['jobs']
    if set(jobs) != set(BEKLENEN_KOSUL):
        s.append(f'is listesi beklenenden farkli: {sorted(jobs)}')
    for ad, kosul in BEKLENEN_KOSUL.items():
        if str(jobs.get(ad, {}).get('if', '')).strip() != kosul:
            s.append(f'{ad} kosulu yanlis: {jobs.get(ad, {}).get("if")}')
    s += rclone_denetimi(yml_metin) + tarayici_oz_denetimi()
    k = d.get('concurrency') or {}
    if k.get('group') != KILIT_GRUBU or k.get('cancel-in-progress') is not False:
        s.append(f'kilit (concurrency) klasore bagli ve cancel-in-progress false degil: {k}')
    for k in ('purge', '--drive-use-trash', 'mod=cop'):
        if k in yml_metin:
            s.append(f'yml icinde "{k}" var')
    if 'exit 1' not in ''.join(x.get('run', '') for x in jobs.get('mod_denetim', {}).get('steps', [])):
        s.append('mod_denetim exit 1 yok')
    inp = d[True]['workflow_dispatch']['inputs'] if True in d else d['on']['workflow_dispatch']['inputs']
    if set(inp['mod'].get('options', [])) != {'tek', 'toplu', 'ses'} or inp['mod'].get('type') != 'choice':
        s.append('mod secenekleri tek/toplu/ses degil')
    if inp['klasor'].get('default', None) != '':
        s.append(f"klasor varsayilani bos degil: {inp['klasor'].get('default')}")
    return s


SES = 'ses'   # degisiklik yalniz ses isinin icinde aranir
TUM = 'tum'
MUTASYONLAR = [
    # (ad, kapsam, [(eski, yeni), ...], yakalamasi beklenen durumlar)
    ('M06 ses suresi toleransi 0.05 -> 0.5', SES, [('- 15.0) < 0.05', '- 15.0) < 0.5')], ['M06 ses 15.051 sn FAIL']),
    ('K11 ses suresi toleransi 0.05 -> 0.055', SES, [('- 15.0) < 0.05', '- 15.0) < 0.055')], ['M06 ses 15.051 sn FAIL']),
    ('K11 ses suresi toleransi 0.05 -> 0.0489 (sinir PASS durumu)', SES, [('- 15.0) < 0.05', '- 15.0) <= 0.0489')], ['M06 ses 15.049 sn PASS']),
    ('M19 kaynak_klasor adet denetimi silindi', SES,
     [('          [ "$KK" = 1 ] || { echo "::error::OFIS altinda $KK adet $KAYNAK_KLASOR"; exit 1; }\n', '')],
     ['M19 kaynak_klasor yok (KK=0)', 'M19 kaynak_klasor 2 adet (KK=2)']),
    ('K14 OFIS grep -cx -> grep -c', SES, [("grep -cx 'OFIS/'", "grep -c 'OFIS/'")], ['PASS 2 cift']),
    ('K14 kaynak_klasor grep -cx -> grep -c', SES, [('grep -cx "$KAYNAK_KLASOR/"', 'grep -c "$KAYNAK_KLASOR/"')], ['PASS 2 cift']),
    ('K14 klasor grep -cx -> grep -c', SES, [('grep -cx "$KLASOR/"', 'grep -c "$KLASOR/"')], ['PASS 2 cift']),
    ('K01 kaynak OLCUM sonuc eksikse PASS sayildi', SES, [("o.get('sonuc') != 'PASS'", "o.get('sonuc', 'PASS') != 'PASS'")],
     ['kaynak OLCUM sonuc eksik']),
    ('kaynak OLCUM sonuc denetimi silindi', SES,
     [("          if o.get('sonuc') != 'PASS': h.append(f\"kaynak sonuc {o.get('sonuc')}\")\n", '')], ['kaynak OLCUM sonuc FAIL']),
    ('kaynak OLCUM yazi_kapak_kapisi denetimi silindi', SES,
     [("          if o.get('yazi_kapak_kapisi') != 'PASS': h.append(f\"kaynak yazi_kapak_kapisi {o.get('yazi_kapak_kapisi')}\")\n", '')],
     ['kaynak OLCUM yazi_kapak_kapisi FAIL', 'kaynak OLCUM yazi_kapak_kapisi eksik']),
    ('kaynak sessiz sha denetimi silindi', SES,
     [("          if not o.get('sessiz_sha256') or o['sessiz_sha256'] != sha('sessiz.mp4'): h.append('sessiz sha256 kaynak OLCUM ile ayni degil')\n", '')],
     ['kaynak sessiz sha farkli']),
    ('kaynak onizleme sha denetimi silindi', SES,
     [("          if not o.get('onizleme_sha256') or o['onizleme_sha256'] != sha('on_eski.mp4'): h.append('onizleme sha256 kaynak OLCUM ile ayni degil')\n", '')],
     ['kaynak onizleme sha farkli']),
    ('K06 birlestirme -c copy yerine yeniden kodlama', SES,
     [('-map 0:v -map 1:a -c copy -movflags +faststart "$2"', '-map 0:v -map 1:a -c:v libx264 -c:a copy -movflags +faststart "$2"')],
     ['PASS 2 cift']),
    # goruntu akisi iki yerde denetlenir (kabuk H + json goruntu_ayni); ikisi birlikte bozulur, yoksa es mutasyon olur
    ('yayin goruntu akisi denetimi silindi', SES, [('[ "$GA" = "$GB" ]', 'true'), ('ga == gb and', 'True and')],
     ['goruntu akisi degisti (yayin)']),
    ('K13 bos akis ozeti esit sayildi', SES,
     [('[ -n "$GA" ] && ', ''), ('[ -n "$GC" ] && ', ''), ('bool(ga) and ', ''), ('bool(gc) and ', '')], ['goruntu akisi ozeti bos']),
    ('K12 QC kare denetimi silindi', SES, [('if [ "$NB" = 450 ] && [ "$WH" = 1080x1920 ]', 'if [ "$WH" = 1080x1920 ]')], ['QC kare 449']),
    ('K12 QC boyut denetimi silindi', SES, [('[ "$WH" = 1080x1920 ] && [ "$R" = 30/1 ]', '[ "$R" = 30/1 ]')], ['QC boyut 1080x1918']),
    ('K12 QC fps denetimi silindi', SES, [('[ "$R" = 30/1 ] && [ "$AC" = aac ]', '[ "$AC" = aac ]')], ['QC fps 25/1']),
    ('K12 QC codec denetimi silindi', SES, [('[ "$AC" = aac ] && \\', '\\')], ['QC ses codec mp3']),
    ('K19 yayin 10 MB kapisi gevsetildi', SES, [('-lt 10000000 ]', '-lt 100000000 ]')], ['yayin 10 MB ustu']),
    ('K19 onizleme 6.5 MB kapisi gevsetildi', SES, [('-lt 6500000 ]', '-lt 65000000 ]')], ['onizleme 6.5 MB ustu']),
    ('LUFS toleransi 1.0 -> 2.0', SES, [('+ 16) <= 1.0 else 1)" "$LU"', '+ 16) <= 2.0 else 1)" "$LU"')], ['LUFS -17.5 FAIL']),
    ('K09 LUFS toleransi 1.0 -> 1.4', SES, [('+ 16) <= 1.0 else 1)" "$LU"', '+ 16) <= 1.4 else 1)" "$LU"')], ['LUFS -17.05 FAIL']),
    ('K09 LUFS <= -> <', SES, [('+ 16) <= 1.0 else 1)" "$LU"', '+ 16) < 1.0 else 1)" "$LU"')], ['LUFS -17.0 PASS (sinir)']),
    ('tepe kapisi -1.1 -> -1.0 (cift)', SES, [('float(sys.argv[1]) <= -1.1 else 1)" "$TP"', 'float(sys.argv[1]) <= -1.0 else 1)" "$TP"')],
     ['tepe -1.0 dBTP FAIL']),
    ('tepe kapisi <= -> < (cift)', SES, [('float(sys.argv[1]) <= -1.1 else 1)" "$TP"', 'float(sys.argv[1]) < -1.1 else 1)" "$TP"')],
     ['tepe -1.1 dBTP PASS (sinir)']),
    ('tepe kapisi -1.1 -> -1.0 (ses katmani)', SES,
     [('float(sys.argv[1]) <= -1.1 else 1)" "$TP1" ||', 'float(sys.argv[1]) <= -1.0 else 1)" "$TP1" ||')], ['ses katmani tepe -1.0 dBTP FAIL']),
    ('tepe kapisi <= -> < (ses katmani)', SES,
     [('float(sys.argv[1]) <= -1.1 else 1)" "$TP1" ||', 'float(sys.argv[1]) < -1.1 else 1)" "$TP1" ||')], ['ses katmani tepe -1.1 dBTP PASS (sinir)']),
    ('K18 muzik_bas yok sayildi', SES, [('atrim=start=$MUZIK_BAS:end=$SON', 'atrim=start=10:end=25')], ['muzik_bas 20 kullanilir']),
    ('DUSUK-1 toplu klasoru (SESSIZ/) denetimi silindi', SES,
     [('          [ "$TS" = 0 ] || { echo "::error::OFIS/$KLASOR bir toplu klasoru (SESSIZ/ var); ses modu icin yeni cikti klasoru verin"; exit 1; }\n', '')],
     ['cikti klasoru toplu klasoru (SESSIZ/)']),
    ('ORTA-1 devam karisik muzik denetimi silindi', SES, [('if [ "$ES" != 0 ]; then', 'if false; then')], ['devam + SES baska muzik']),
    ('ORTA-1 OLCUM muzik alanlari silindi', SES, [("          r['muzik'] = json.load(open('_s/ses_bilgi.json'))\n", '')],
     ['PASS 2 cift']),
    ('ORTA-1 ozet uzerine yazilir', SES, [('OZ="OZET_SES_${GITHUB_RUN_ID}_${GITHUB_RUN_ATTEMPT}.txt"', 'OZ="OZET_SES.txt"')], ['PASS 2 cift']),
    ('N08 ozet adinda deneme no yok', SES, [('OZ="OZET_SES_${GITHUB_RUN_ID}_${GITHUB_RUN_ATTEMPT}.txt"', 'OZ="OZET_SES_${GITHUB_RUN_ID}.txt"')],
     ['PASS 2 cift']),
    ('N08 ozet adi sabit kosu no', SES, [('OZ="OZET_SES_${GITHUB_RUN_ID}_${GITHUB_RUN_ATTEMPT}.txt"', 'OZ="OZET_SES_777_1.txt"')], ['PASS 2 cift']),
    ('N24 cikti klasoru adet denetimi silindi', SES,
     [('          [ "$K" -le 1 ] || { echo "::error::OFIS altinda $K adet $KLASOR"; exit 1; }\n', '')], ['N24 cikti klasoru 2 adet']),
    ('N01 OLCUM muzik.ses_tepe_dBTP silindi', SES, [(", 'ses_tepe_dBTP': float(tp)", '')], ['PASS 2 cift']),
    ('N04 OLCUM muzik.ses_dosyasi silindi', SES, [("'ses_dosyasi': 'SES/muzik-15sn.m4a', ", '')], ['PASS 2 cift']),
    ('kilit cancel-in-progress true', TUM, [('  cancel-in-progress: false\n', '  cancel-in-progress: true\n')], []),
    ('kilit grubu klasore bagli degil', TUM, [('  group: video-15sn-ornek-${{ inputs.klasor || github.run_id }}\n',
                                                '  group: video-15sn-ornek-${{ github.run_id }}\n')], []),
    ('kilit silindi', TUM, [('concurrency:\n  group: video-15sn-ornek-${{ inputs.klasor || github.run_id }}\n  cancel-in-progress: false\n', '')], []),
    ('N17 rclone bayrak + delete', SES, [('          mkdir -p _s\n', '          mkdir -p _s\n          rclone -q delete "gdrive:OFIS/$KLASOR/x"\n')], []),
    ('N18 rclone satir devami + deletefile', SES,
     [('          mkdir -p _s\n', '          mkdir -p _s\n          rclone \\\n            deletefile "gdrive:OFIS/$KLASOR/x"\n')], []),
    ('N19 degiskenle rclone delete', SES, [('          mkdir -p _s\n', '          mkdir -p _s\n          RC=rclone\n          $RC delete "gdrive:OFIS/$KLASOR/x"\n')], []),
    ('N20 command -v ile degisken + purge', SES,
     [('          mkdir -p _s\n', '          mkdir -p _s\n          RC=$(command -v rclone)\n          "$RC" purge "gdrive:OFIS/$KLASOR"\n')], []),
    ('rclone sarmalayici islev', SES, [('          mkdir -p _s\n', '          mkdir -p _s\n          rc() { rclone "$@"; }\n          rc rmdirs "gdrive:OFIS"\n')], []),
    ('rclone sh -c icinde', SES, [('          mkdir -p _s\n', '          mkdir -p _s\n          sh -c "rclone cleanup gdrive:"\n')], []),
    ('rclone bayrak degeri + move', SES, [('          mkdir -p _s\n', '          mkdir -p _s\n          rclone --retries 3 move a "gdrive:OFIS/x"\n')], []),
    ('B08 ses katmani LUFS kapisi silindi', SES, [('+ 16) <= 1.0 else 1)" "$I1" ||', '+ 16) <= 99 else 1)" "$I1" ||')],
     ['B08 ses katmani sessiz (-inf tepe)', 'ses katmani LUFS -17.5 FAIL']),
    ('ses katmani LUFS toleransi 1.0 -> 2.0', SES, [('+ 16) <= 1.0 else 1)" "$I1" ||', '+ 16) <= 2.0 else 1)" "$I1" ||')],
     ['ses katmani LUFS -17.5 FAIL']),
    ('ses katmani LUFS <= -> <', SES, [('+ 16) <= 1.0 else 1)" "$I1" ||', '+ 16) < 1.0 else 1)" "$I1" ||')],
     ['ses katmani LUFS -15.0 PASS (sinir)']),
    ('B02 Drive kokunde OFIS adet denetimi silindi', SES,
     [('          [ "$N" = 1 ] || { echo "::error::Drive kokunde $N adet OFIS"; exit 1; }\n', '')], ['B02 Drive kokunde 2 OFIS']),
    ('B05 kaynak_klasor girdi denetimi silindi', SES,
     [("          case \"$KAYNAK_KLASOR\" in *[!A-Za-z0-9_]*|'') echo \"::error::kaynak_klasor gecersiz\"; exit 1 ;; esac\n", '')],
     ['girdi kaynak_klasor yol iceriyor', 'girdi kaynak_klasor bos']),
    ('B13 QC yalniz yayina daraltildi', SES, [('for F in "$W/yayin.mp4" "$W/onizleme.mp4"; do', 'for F in "$W/yayin.mp4"; do')],
     ['B13 yalniz onizleme QC kare 449']),
    ('B16 HEPSI yerine ilk 6 cift', SES, [("sec = tum if c == 'HEPSI' else", "sec = tum[:6] if c == 'HEPSI' else")],
     ['B16 HEPSI 78 cift islenir']),
    ('B17 Drive yazim hatasi yutuldu', SES, [('Drive yazimi"; GENEL=1; }', 'Drive yazimi"; }')], ['B17 Drive yazim hatasi yutulmaz']),
    ('B18 OZET yazim hatasi yutuldu', SES, [('rclone copyto "_a/$OZ" "$D/$OZ" -q || GENEL=1', 'rclone copyto "_a/$OZ" "$D/$OZ" -q || true')],
     ['B18 OZET yazim hatasi yutulmaz']),
    ('B19 muzik_bas ust siniri kaldirildi', SES, [('0 <= b <= 600 else 1)', '0 <= b else 1)')], ['girdi muzik_bas 601']),
    ('B19 muzik_bas ust sinir <= -> <', SES, [('0 <= b <= 600 else 1)', '0 <= b < 600 else 1)')], ['girdi muzik_bas 600 PASS (sinir)']),
    ('B09 kilit grubu sirasi ters (run_id once)', TUM, [('  group: video-15sn-ornek-${{ inputs.klasor || github.run_id }}\n',
                                                        '  group: video-15sn-ornek-${{ github.run_id || inputs.klasor }}\n')], []),
    ('ORTA-1 /usr/bin/rclone delete', SES, [('          mkdir -p _s\n', '          mkdir -p _s\n          /usr/bin/rclone delete "gdrive:OFIS/$KLASOR/x"\n')], []),
    ('ORTA-1 ./rclone delete', SES, [('          mkdir -p _s\n', '          mkdir -p _s\n          ./rclone delete "gdrive:OFIS/$KLASOR/x"\n')], []),
    ('ORTA-1 ${RC:-rclone} delete', SES, [('          mkdir -p _s\n', '          mkdir -p _s\n          ${RC:-rclone} delete "gdrive:OFIS/$KLASOR/x"\n')], []),
    ('ORTA-1 shell: /usr/bin/rclone delete {0}', SES, [('      - name: Girdi denetimi\n        run: |\n',
                                                       '      - name: Girdi denetimi\n        shell: /usr/bin/rclone delete {0}\n        run: |\n')], []),
    ('ORTA-1 copyto --backup-dir', SES, [('          rclone copyto _s/ses.m4a "gdrive:OFIS/$KLASOR/SES/muzik-15sn.m4a" -q\n',
                                          '          rclone copyto _s/ses.m4a "gdrive:OFIS/$KLASOR/SES/muzik-15sn.m4a" -q --backup-dir "gdrive:OFIS/YEDEK"\n')], []),
    ('ORTA-1 copyto --suffix', SES, [('          rclone copyto _s/ses.m4a "gdrive:OFIS/$KLASOR/SES/muzik-15sn.m4a" -q\n',
                                      '          rclone copyto _s/ses.m4a "gdrive:OFIS/$KLASOR/SES/muzik-15sn.m4a" -q --suffix .eski\n')], []),
    ('ORTA-1 copyto --compare-dest=', SES, [('          rclone copyto _s/ses.m4a "gdrive:OFIS/$KLASOR/SES/muzik-15sn.m4a" -q\n',
                                             '          rclone copyto _s/ses.m4a "gdrive:OFIS/$KLASOR/SES/muzik-15sn.m4a" -q --compare-dest=gdrive:OFIS/X\n')], []),
    ('ORTA-1 ortam RCLONE_BACKUP_DIR', SES, [('      CIFTLER: ${{ inputs.ciftler }}\n', '      CIFTLER: ${{ inputs.ciftler }}\n      RCLONE_BACKUP_DIR: gdrive:OFIS/YEDEK\n')], []),
    ('klasor == kaynak_klasor denetimi silindi', SES,
     [('          [ "$KLASOR" != "$KAYNAK_KLASOR" ] || { echo "::error::klasor kaynak_klasor ile ayni olamaz"; exit 1; }\n', '')],
     ['girdi klasor == kaynak_klasor']),
    ('DUSUK-1 klasor varsayilani eski toplu klasoru', TUM, [("toplu klasoru olamaz)'\n        default: ''\n", "toplu klasoru olamaz)'\n        default: 'VIDEO15_78_20261210_TASLAK'\n")], []),
    ('K15 kes isi ses modunda da kosar', TUM, [("  kes:\n    if: inputs.mod == 'tek'", "  kes:\n    if: inputs.mod != 'toplu'")], []),
    ('mod_denetim isi silindi', TUM, [("  mod_denetim:\n", "  mod_denetim_x:\n")], []),
    ('K16 rclone moveto eklendi', SES, [('          rclone copyto _s/ses.m4a "gdrive:OFIS/$KLASOR/SES/muzik-15sn.m4a" -q\n',
                                         '          rclone moveto _s/ses.m4a "gdrive:OFIS/$KLASOR/SES/muzik-15sn.m4a" -q\n')], []),
    ('K16 rclone deletefile eklendi', SES, [('          mkdir -p _s\n', '          mkdir -p _s\n          rclone deletefile "gdrive:OFIS/$KLASOR/x"\n')], []),
    ('K17 rclone sync eklendi', SES, [('          mkdir -p _s\n', '          mkdir -p _s\n          rclone sync _s "gdrive:OFIS/$KLASOR"\n')], []),
    ('K17 rclone dedupe eklendi', SES, [('          mkdir -p _s\n', '          mkdir -p _s\n          rclone dedupe "gdrive:OFIS"\n')], []),
    ('cop isi geri geldi', TUM, [("  mod_denetim:\n", "  cop:\n    if: inputs.mod == 'cop'\n    runs-on: ubuntu-latest\n    steps:\n"
                                                   "      - run: rclone purge --drive-use-trash=true x\n\n  mod_denetim:\n")], []),
]


def mutasyon_uygula(yml, kapsam, degisiklikler):
    i = yml.index('\n  ses:\n')
    j = yml.index('\n  mod_denetim:\n')
    bas, orta, son = (yml[:i], yml[i:j], yml[j:]) if kapsam == SES else ('', yml, '')
    for e, y in degisiklikler:
        assert orta.count(e) == 1, f'mutasyon hedefi tek degil ({orta.count(e)}): {e[:60]}'
        orta = orta.replace(e, y, 1)
    return bas + orta + son


def suite(yml_metin, ayrinti=False, secim=None):
    kirmizi = [('statik', x) for x in statik(yml_metin)]
    for d in girdi_durumlari():
        if secim is None or d[0] in secim:
            kirmizi += [(d[0], x) for x in girdi_kos(yml_metin, d)]
    for d in durumlar():
        if secim is None or d['ad'] in secim:
            kirmizi += [(d['ad'], x) for x in durum_kos(yml_metin, d, ayrinti)]
    return kirmizi


def main():
    assert BASH, 'bash yok'
    yml = YML.read_text(encoding='utf-8')
    print(f'bash: {BASH}', flush=True)
    adlar = {d['ad'] for d in durumlar()} | {d[0] for d in girdi_durumlari()}
    for ad, _, _, hedef in MUTASYONLAR:
        assert set(hedef) <= adlar, f'mutasyon hedef durumu yok: {ad} {hedef}'
    n = 1 + len(girdi_durumlari()) + len(durumlar())
    if '--yalniz-mutasyon' not in sys.argv:
        k = suite(yml, ayrinti=True)
        for ad, x in k:
            print(f'KIRMIZI [{ad}] {x}')
        print(f'TABAN: {n} denetim (statik + {len(girdi_durumlari())} girdi + {len(durumlar())} durum), {len(k)} kirmizi', flush=True)
        if k:
            print('SONUC: FAIL (taban)')
            return 1
    if '--mutasyonsuz' in sys.argv:
        print('SONUC: PASS (mutasyonsuz)')
        return 0
    kacan = []
    for ad, kapsam, degisiklikler, hedef in MUTASYONLAR:
        m = mutasyon_uygula(yml, kapsam, degisiklikler)
        kk = suite(m, secim=set(hedef))
        print(f'MUTASYON {"YAKALANDI" if kk else "KACTI"}: {ad} -> {len(kk)} kirmizi '
              f'({"; ".join(f"[{a}] {x}" for a, x in kk[:2])})', flush=True)
        if not kk:
            kacan.append(ad)
    if kacan:
        print(f'SONUC: FAIL (kacan mutasyon {kacan})')
        return 1
    print(f'SONUC: PASS ({n} denetim, {len(MUTASYONLAR)}/{len(MUTASYONLAR)} mutasyon yakalandi)')
    return 0


if __name__ == '__main__':
    sys.exit(main())
