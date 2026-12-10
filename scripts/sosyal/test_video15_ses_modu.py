#!/usr/bin/env python3
"""video-15sn-ornek.yml mod=ses sahte testi (PR #119). AG KAPALI: bu surecte socket bastan engellenir; alt surec Python'larina
sitecustomize ile ayni engel konur; rclone / ffmpeg / ffprobe PATH'e konan sahte araclardir (Drive = yerel klasor).
Is akisinin ses isindeki GERCEK kabuk bloklari (yml'den okunur) bash -e ile kosar (GitHub varsayilani).
Bilinen PASS: gecerli girdi; 2 cift birlesir, goruntu akisi ayni, OLCUM yazilir; ses 15.04 sn; LUFS -15.2.
Bilinen FAIL: girdi hatalari; kaynak_klasor 0 ya da 2 adet (M19); cikti klasoru dolu + dur; muzik kisa; ses 15.06 sn (M06);
goruntu akisi degisti; kaynak OLCUM yok / sonuc FAIL / yazi_kapak_kapisi FAIL / sessiz ya da onizleme sha farkli; LUFS -17.5.
Mutasyon: yml'deki kapilar tek tek bozulur, her mutasyonda en az bir durum kirmiziya donmeli (test FAIL veremiyorsa zayif test).
Kullanim: python3 scripts/sosyal/test_video15_ses_modu.py [--mutasyonsuz]"""
import hashlib
import json
import os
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

# Sahte araclar. Medya dosyasi = JSON (goruntu akisi ozeti v, kare, boyut, fps, ses codec, ses suresi, lufs).
SAHTE = r'''
import json, os, shutil, sys
arac, a = sys.argv[1], sys.argv[2:]
E = os.environ
DRIVE = E['FAKE_DRIVE']

def oku(p):
    with open(p) as f:
        return json.load(f)

def yaz(p, d):
    os.makedirs(os.path.dirname(os.path.abspath(p)), exist_ok=True)
    with open(p, 'w') as f:
        json.dump(d, f)

def dyol(x):
    assert x.startswith('gdrive:'), x
    return os.path.join(DRIVE, x[len('gdrive:'):])

if arac == 'rclone':
    k = a[0]
    if k == 'lsf':
        yol = dyol(a[1])
        if not os.path.isdir(yol):
            sys.exit(3)
        if '--dirs-only' in a:
            for n in sorted(os.listdir(yol)):
                if os.path.isdir(os.path.join(yol, n)):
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
        os.makedirs(os.path.dirname(os.path.abspath(d)), exist_ok=True)
        shutil.copyfile(s, d)
    else:
        sys.exit('sahte rclone: bilinmeyen komut ' + k)

elif arac == 'ffprobe':
    f = oku(a[-1])
    e = a[a.index('-show_entries') + 1]
    st = a[a.index('-select_streams') + 1] if '-select_streams' in a else ''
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
    if '-f' in a and a[a.index('-f') + 1] == 'null':
        f = oku(gir[0])
        lu = f['lufs']
        if os.path.basename(gir[0]) == 'yayin.mp4' and E.get('FAKE_LUFS_YAYIN'):
            lu = float(E['FAKE_LUFS_YAYIN'])
        sys.stderr.write('[Parsed_ebur128_0 @ 0x1] t: 1.0  TARGET:-23 LUFS  M: -30.0 S:-120.7  I: -70.0 LUFS  LRA: 0.0 LU\n')
        sys.stderr.write('[Parsed_ebur128_0 @ 0x1] Summary:\n\n  Integrated loudness:\n    I:         %.1f LUFS\n'
                         '    Threshold: %.1f LUFS\n' % (lu, lu - 10))
    elif '-f' in a and a[a.index('-f') + 1] == 'streamhash':
        f = oku(gir[0])
        if not f.get('v'):
            sys.exit(1)
        print('0,v,SHA256=' + f['v'])
    elif '-f' in a and a[a.index('-f') + 1] == 'f32le':
        with open(cik, 'wb') as g:
            g.write(b'\0' * 16)
    elif 'pcm_f32le' in a:
        f = oku(gir[0])
        yaz(cik, {'lufs': f['lufs'], 'ad': 15.0})
    elif any(x.startswith('volume=') for x in a):
        f = oku(gir[0])
        g = float([x for x in a if x.startswith('volume=')][0][7:-2])
        yaz(cik, {'lufs': round(f['lufs'] + g, 2), 'ac': 'aac', 'ad': float(E.get('FAKE_SES_AD', '15.0'))})
    elif '1:a' in a:
        v, s = oku(gir[0]), oku(gir[1])
        d = {k: v[k] for k in ('v', 'kare', 'wh', 'r')}
        d.update(ac=s['ac'], ad=s['ad'], lufs=s['lufs'])
        if E.get('FAKE_GORUNTU_DEGIS') == os.path.basename(cik):
            d['v'] += 'x'
        yaz(cik, d)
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
        for p in (self.bin, self.site, self.ws / 'scripts/sosyal', self.ws / 'data/pod', self.drive / 'OFIS', self.tmp):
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

    def kaynak_kur(self, bozuk=None):
        bozuk = bozuk or {}
        kk = self.drive / 'OFIS' / KAYNAK
        if True:
            for c in self.ciftler:
                a, b = c.lower().split('_')
                slug = f'{a}-and-{b}'
                v = {'v': 'G' + c, 'kare': 450, 'wh': '1080x1920', 'r': '30/1', 'ac': 'aac', 'ad': 15.0, 'lufs': -16.0}
                o = dict(v, v='O' + c)
                ps, po = kk / 'SESSIZ' / f'{slug}-15sn-sessiz.mp4', kk / 'ONIZLEME' / f'{slug}-15sn-onizleme.mp4'
                for p, d in ((ps, v), (po, o)):
                    p.parent.mkdir(parents=True, exist_ok=True)
                    p.write_text(json.dumps(d))
                ol = {'cift': c, 'sonuc': 'PASS', 'yazi_kapak_kapisi': 'PASS', 'sessiz_sha256': sha(ps), 'onizleme_sha256': sha(po)}
                ol.update(bozuk.get('olcum', {}))
                if bozuk.get('sessiz_degis'):
                    ps.write_text(json.dumps(dict(v, kare=450, ek=1)))
                if bozuk.get('onizleme_degis'):
                    po.write_text(json.dumps(dict(o, ek=1)))
                op = kk / 'OLCUM' / f'{slug}.json'
                op.parent.mkdir(parents=True, exist_ok=True)
                if not bozuk.get('olcum_yok'):
                    op.write_text(json.dumps(ol))
        m = self.drive / 'OFIS/MUZIK/aday.m4a'
        m.parent.mkdir(parents=True, exist_ok=True)
        m.write_text(json.dumps({'dur': 40.0, 'lufs': -21.3}))

    def kos(self, run, env_ek):
        f = self.t / 'adim.sh'
        f.write_text(run, newline='\n')
        env = dict(os.environ)
        env['PATH'] = str(self.bin) + os.pathsep + env['PATH']
        env['PYTHONPATH'] = str(self.site)
        env.update(FAKE_DRIVE=str(self.drive), GITHUB_WORKSPACE=str(self.ws).replace('\\', '/'),
                   RUNNER_TEMP=str(self.tmp).replace('\\', '/'), KLASOR=CIKTI, KAYNAK_KLASOR=KAYNAK, VAR_OLAN='dur',
                   MUZIK='OFIS/MUZIK/aday.m4a', MUZIK_BAS='10', CIFTLER=','.join(self.ciftler))
        env.update(env_ek)
        r = subprocess.run([BASH, '-e', str(f).replace('\\', '/')], cwd=self.ws, env=env, capture_output=True, text=True,
                           timeout=600)
        return r.returncode, r.stdout + r.stderr

    def temizle(self):
        shutil.rmtree(self.t, ignore_errors=True)


def cift_listesi():
    import csv
    return [r['cift'] for r in csv.DictReader(open(KOK / 'data/pod/pod78_ids.csv'))]


C2 = [c for c in cift_listesi() if c in ('LEO_LIBRA', 'ARIES_VIRGO')]
assert len(C2) == 2, C2


def girdi_durumlari():
    # (ad, env, beklenen cikis 0 mi)
    return [('girdi gecerli', {}, True),
            ('girdi klasor == kaynak_klasor', {'KLASOR': KAYNAK}, False),
            ('girdi klasor yol iceriyor', {'KLASOR': 'A/B'}, False),
            ('girdi muzik ..', {'MUZIK': 'OFIS/../x.m4a'}, False),
            ('girdi muzik uzantisi', {'MUZIK': 'OFIS/MUZIK/aday.txt'}, False),
            ('girdi muzik_bas -3', {'MUZIK_BAS': '-3'}, False),
            ('girdi var_olan', {'VAR_OLAN': 'sil'}, False),
            ('girdi ciftler kucuk harf', {'CIFTLER': 'leo_libra'}, False)]


def durumlar():
    """(ad, ciftler, kaynak bozma, kaynak adedi, cikti klasoru onceden dolu, env, klasor adimi PASS mi, birlestirme PASS mi)"""
    L = ['LEO_LIBRA']
    return [
        ('PASS 2 cift', C2, {}, 1, False, {}, True, True),
        ('M19 kaynak_klasor yok (KK=0)', L, {}, 0, False, {}, False, None),
        ('M19 kaynak_klasor 2 adet (KK=2)', L, {}, 2, False, {}, False, None),
        ('cikti klasoru dolu + dur', L, {}, 1, True, {}, False, None),
        ('cikti klasoru dolu + devam', L, {}, 1, True, {'VAR_OLAN': 'devam'}, True, True),
        ('muzik kisa', L, {}, 1, False, {'MUZIK_BAS': '30'}, False, None),
        ('M06 ses 15.04 sn PASS', L, {}, 1, False, {'FAKE_SES_AD': '15.04'}, True, True),
        ('M06 ses 15.06 sn FAIL', L, {}, 1, False, {'FAKE_SES_AD': '15.06'}, True, False),
        ('goruntu akisi degisti (yayin)', L, {}, 1, False, {'FAKE_GORUNTU_DEGIS': 'yayin.mp4'}, True, False),
        ('goruntu akisi degisti (onizleme)', L, {}, 1, False, {'FAKE_GORUNTU_DEGIS': 'onizleme.mp4'}, True, False),
        ('kaynak OLCUM yok', L, {'olcum_yok': 1}, 1, False, {}, True, False),
        ('kaynak OLCUM sonuc FAIL', L, {'olcum': {'sonuc': 'FAIL'}}, 1, False, {}, True, False),
        ('kaynak OLCUM yazi_kapak_kapisi FAIL', L, {'olcum': {'yazi_kapak_kapisi': 'FAIL'}}, 1, False, {}, True, False),
        ('kaynak OLCUM yazi_kapak_kapisi eksik', L, {'olcum': {'yazi_kapak_kapisi': None}}, 1, False, {}, True, False),
        ('kaynak sessiz sha farkli', L, {'sessiz_degis': 1}, 1, False, {}, True, False),
        ('kaynak onizleme sha farkli', L, {'onizleme_degis': 1}, 1, False, {}, True, False),
        ('ses egrisi kapisi FAIL', L, {}, 1, False, {'FAKE_SES_EGRI': 'FAIL'}, True, False),
        ('LUFS -15.2 PASS', L, {}, 1, False, {'FAKE_LUFS_YAYIN': '-15.2'}, True, True),
        ('LUFS -17.5 FAIL', L, {}, 1, False, {'FAKE_LUFS_YAYIN': '-17.5'}, True, False),
    ]


def kaynak_adet_ayarla(o, adet):
    ofis = o.drive / 'OFIS'
    if adet == 0:
        shutil.rmtree(ofis / KAYNAK, ignore_errors=True)
    elif adet == 2:
        # Drive ayni adli iki klasor tutabilir; yerelde taklit: sahte lsf ciktisina ikinci satir eklenir
        sp = o.bin / 'sahte.py'
        sp.write_text(sp.read_text().replace(
            "                    print(n + '/')",
            "                    print(n + '/')\n                    if n == os.environ['KAYNAK_KLASOR'] and yol.endswith('OFIS'):\n"
            "                        print(n + '/')"))


def durum_kos(yml_metin, d, ayrinti=False):
    ad, ciftler, bozuk, adet, dolu, env, k_pass, b_pass = d
    _, k_run, b_run = adimlar(yml_metin)
    o = Ortam(ciftler)
    try:
        o.kaynak_kur(bozuk=bozuk)
        kaynak_adet_ayarla(o, adet)
        if dolu:
            p = o.drive / 'OFIS' / CIKTI / 'YAYIN/eski.mp4'
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text('{}')
        rc, log = o.kos(k_run, env)
        sorun = []
        if (rc == 0) != k_pass:
            sorun.append(f'klasor adimi rc={rc} beklenen {"0" if k_pass else "!=0"}')
        if rc == 0 and k_pass:
            bilgi = (o.ws / '_s/ses_bilgi.txt').read_text()
            if 'ses_lufs=-16.0' not in bilgi:
                sorun.append('ses katmani -16 LUFS degil: ' + bilgi.splitlines()[0])
        if rc == 0 and b_pass is not None:
            rc2, log2 = o.kos(b_run, env)
            log += log2
            if (rc2 == 0) != b_pass:
                sorun.append(f'birlestirme rc={rc2} beklenen {"0" if b_pass else "!=0"}')
            for c in ciftler:
                a, b = c.lower().split('_')
                slug = f'{a}-and-{b}'
                jp = o.ws / '_a' / f'{c}.json'
                if not jp.exists():
                    sorun.append(f'{c} json yok'); continue
                j = json.loads(jp.read_text())
                if (j['sonuc'] == 'PASS') != b_pass:
                    sorun.append(f"{c} sonuc {j['sonuc']} hata={j['hata']}")
                yay = o.drive / 'OFIS' / CIKTI / 'YAYIN' / f'{slug}-15sn.mp4'
                olc = o.drive / 'OFIS' / CIKTI / 'OLCUM' / f'{slug}.json'
                if b_pass:
                    if not (yay.exists() and olc.exists()):
                        sorun.append(f'{c} PASS ama YAYIN/OLCUM yazilmadi')
                    elif json.loads(olc.read_text()).get('lufs') is None or json.loads(olc.read_text()).get('lufs_kapisi') != 'PASS':
                        sorun.append(f'{c} OLCUM lufs alani eksik')
                    elif not j['goruntu_ayni']:
                        sorun.append(f'{c} goruntu_ayni false')
                else:
                    if yay.exists() or olc.exists():
                        sorun.append(f'{c} FAIL ama YAYIN/OLCUM yazildi')
                    if not (o.drive / 'OFIS' / CIKTI / 'FAIL' / slug / 'olcum.json').exists():
                        sorun.append(f'{c} FAIL olcumu FAIL/ altina yazilmadi')
        if ayrinti and sorun:
            print(log[-3000:])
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


def statik(yml_metin):
    d = yaml.safe_load(yml_metin)
    s = []
    jobs = d['jobs']
    if 'cop' in jobs:
        s.append('cop isi duruyor')
    for k in ('purge', 'rclone delete', 'rclone rmdir', 'rclone purge', 'mod=cop'):
        if k in yml_metin:
            s.append(f'yml icinde "{k}" var')
    md = jobs.get('mod_denetim', {})
    if md.get('if', '').replace(' ', '') != "inputs.mod!='tek'&&inputs.mod!='toplu'&&inputs.mod!='ses'":
        s.append('mod_denetim kosulu yanlis: ' + str(md.get('if')))
    if 'exit 1' not in ''.join(x.get('run', '') for x in md.get('steps', [])):
        s.append('mod_denetim exit 1 yok')
    modlar = {'tek', 'toplu', 'ses'}
    gorulen = set()
    for ad, j in jobs.items():
        k = str(j.get('if', ''))
        for m in modlar:
            if f"inputs.mod == '{m}'" in k:
                gorulen.add(m)
    if gorulen != modlar:
        s.append(f'mod kosullari eksik: {gorulen}')
    inp = d[True]['workflow_dispatch']['inputs'] if True in d else d['on']['workflow_dispatch']['inputs']
    if set(inp['mod'].get('options', [])) != modlar:
        s.append('mod secenekleri tek/toplu/ses degil')
    return s


MUTASYONLAR = [
    ('M06 ses suresi toleransi 0.05 -> 0.5', '- 15.0) < 0.05 else 1)" "$AD_"; then :;', '- 15.0) < 0.5 else 1)" "$AD_"; then :;'),
    ('M19 kaynak_klasor adet denetimi silindi',
     '          [ "$KK" = 1 ] || { echo "::error::OFIS altinda $KK adet $KAYNAK_KLASOR"; exit 1; }\n', ''),
    ('kaynak OLCUM sonuc denetimi silindi',
     "          if o.get('sonuc') != 'PASS': h.append(f\"kaynak sonuc {o.get('sonuc')}\")\n", ''),
    ('kaynak OLCUM yazi_kapak_kapisi denetimi silindi',
     "          if o.get('yazi_kapak_kapisi') != 'PASS': h.append(f\"kaynak yazi_kapak_kapisi {o.get('yazi_kapak_kapisi')}\")\n", ''),
    ('kaynak sessiz sha denetimi silindi',
     "          if not o.get('sessiz_sha256') or o['sessiz_sha256'] != sha('sessiz.mp4'): h.append('sessiz sha256 kaynak OLCUM ile ayni degil')\n", ''),
    ('kaynak onizleme sha denetimi silindi',
     "          if not o.get('onizleme_sha256') or o['onizleme_sha256'] != sha('on_eski.mp4'): h.append('onizleme sha256 kaynak OLCUM ile ayni degil')\n", ''),
    ('LUFS toleransi 1.0 -> 2.0', 'abs(float(sys.argv[1]) + 16) <= 1.0', 'abs(float(sys.argv[1]) + 16) <= 2.0'),
    # goruntu akisi iki yerde denetlenir (kabuk H + json goruntu_ayni); ikisi birlikte bozulur, yoksa es mutasyon olur
    ('yayin goruntu akisi denetimi silindi', ('[ "$GA" = "$GB" ]', "ga == gb and"), ('true', "True and")),
    ('klasor == kaynak_klasor denetimi silindi',
     '          [ "$KLASOR" != "$KAYNAK_KLASOR" ] || { echo "::error::klasor kaynak_klasor ile ayni olamaz"; exit 1; }\n', ''),
    ('mod_denetim isi silindi', "  mod_denetim:\n", "  mod_denetim_x:\n"),
    ('cop isi geri geldi', "  mod_denetim:\n", "  cop:\n    if: inputs.mod == 'cop'\n    runs-on: ubuntu-latest\n    steps:\n      - run: rclone purge x\n\n  mod_denetim:\n"),
]


def suite(yml_metin, ayrinti=False, secim=None):
    kirmizi = []
    for x in statik(yml_metin):
        kirmizi.append(('statik', x))
    for d in girdi_durumlari():
        if secim and d[0] not in secim:
            continue
        for x in girdi_kos(yml_metin, d):
            kirmizi.append((d[0], x))
    for d in durumlar():
        if secim and d[0] not in secim:
            continue
        for x in durum_kos(yml_metin, d, ayrinti):
            kirmizi.append((d[0], x))
    return kirmizi


# Her mutasyonun yakalanmasi beklenen durumlar (hizli kosu icin; statik kontrol her zaman kosar)
HEDEF = {
    'M06': ['M06 ses 15.06 sn FAIL'],
    'M19': ['M19 kaynak_klasor yok (KK=0)', 'M19 kaynak_klasor 2 adet (KK=2)'],
    'kaynak OLCUM sonuc': ['kaynak OLCUM sonuc FAIL'],
    'kaynak OLCUM yazi_kapak': ['kaynak OLCUM yazi_kapak_kapisi FAIL', 'kaynak OLCUM yazi_kapak_kapisi eksik'],
    'kaynak sessiz sha': ['kaynak sessiz sha farkli'],
    'kaynak onizleme sha': ['kaynak onizleme sha farkli'],
    'LUFS': ['LUFS -17.5 FAIL'],
    'yayin goruntu': ['goruntu akisi degisti (yayin)'],
    'klasor ==': ['girdi klasor == kaynak_klasor'],
}


def main():
    assert BASH, 'bash yok'
    yml = YML.read_text(encoding='utf-8')
    print(f'bash: {BASH}')
    k = [] if '--yalniz-mutasyon' in sys.argv else suite(yml, ayrinti=True)
    n = 1 + len(girdi_durumlari()) + len(durumlar())
    for ad, x in k:
        print(f'KIRMIZI [{ad}] {x}')
    print(f'TABAN: {n} denetim, {len(k)} kirmizi')
    if k:
        print('SONUC: FAIL (taban)')
        return 1
    if '--mutasyonsuz' in sys.argv:
        print('SONUC: PASS (mutasyonsuz)')
        return 0
    kacan = []
    for ad, eski, yeni in MUTASYONLAR:
        m = yml
        for e, y in (zip(eski, yeni) if isinstance(eski, tuple) else [(eski, yeni)]):
            assert m.count(e) == 1, f'mutasyon hedefi tek degil ({m.count(e)}): {ad}'
            m = m.replace(e, y, 1)
        secim = next((v for kk, v in HEDEF.items() if ad.startswith(kk)), ['__yok__'])
        kk = suite(m, secim=secim)
        durum = 'YAKALANDI' if kk else 'KACTI'
        print(f'MUTASYON {durum}: {ad} -> {len(kk)} kirmizi ({"; ".join(f"[{a}] {x}" for a, x in kk[:3])})')
        if not kk:
            kacan.append(ad)
    if kacan:
        print(f'SONUC: FAIL (kacan mutasyon {kacan})')
        return 1
    print(f'SONUC: PASS ({n} denetim, {len(MUTASYONLAR)}/{len(MUTASYONLAR)} mutasyon yakalandi)')
    return 0


if __name__ == '__main__':
    sys.exit(main())
