#!/usr/bin/env python3
"""video-15sn-ornek.yml mod=e3 KABUK testi (PR #129 incelemesi 1. bulgu). AG KAPALI.
e3 isinin GERCEK kabuk bloklari (yml'den okunur) bash -e ile kosar. rclone sahte (Drive = yerel klasor, PATH'te);
ffmpeg/ffprobe gercek; video15_e3_ses.py ve video15_ses_egrisi.py gercek; video15_e3.py ve video15_esles_kapi.py sahte
(duz renk 1080x1920 kareler; kapi sonucu ortam degiskeniyle). Muzik sentetik (test_video15_e3.sentetik).
Durumlar (bilinen PASS + bilinen FAIL):
  K1 gecerli -> cikis 0, YAYIN/SESSIZ/ONIZLEME/OLCUM yazilir, OLCUM sonuc PASS, kare 486
  K2 eslesen gecis kapisi FAIL -> cikis 1, yalniz FAIL/<slug>/, YAYIN yok
  K3 kodlanan kare 480, uretim olcumu 486 (QC kapisi tek basina) -> cikis 1, hata QC
  K3b uretim olcumu 480 kare -> kapak/kare kapisi FAIL (kodlamadan once)
  K4 muzik sha256 farkli -> ses adimi cikis 1, Drive'a yazim yok
  K5 cikti klasoru dolu -> ses adimi cikis 1
  K6 kapak kapisi FAIL (ilk kare kapak degil) -> cikis 1
  K8 kodlanmis mp4'te ilk/son kare kapaktan farkli -> mp4 kapak kapisi FAIL (K1'de PASS)
  K7 parca hesabi (e3_hazirla girdi blogu): HEPSI 13 x <= 6, tekrar tekillesir, bilinmeyen/gecersiz FAIL
Kullanim: python3 -I scripts/sosyal/test_video15_e3_kabuk.py (gercek ffmpeg PATH'te ya da FF/FFPROBE ortam degiskeni)"""
import hashlib, json, os, shutil, socket, stat, subprocess, sys, tempfile

def _ag_yok(*a, **k):
    raise AssertionError('gercek ag acilmaya calisildi')
socket.socket = _ag_yok; socket.create_connection = _ag_yok

import yaml
S = os.path.dirname(os.path.abspath(__file__)); KOK = os.path.dirname(os.path.dirname(S)); sys.path.insert(0, S)
import test_video15_e3 as tv  # noqa: E402  (sentetik muzik)

YML = os.path.join(KOK, '.github/workflows/video-15sn-ornek.yml')
SONUC = []
SITE = "import socket\ndef _y(*a, **k):\n    raise AssertionError('ag kapali')\nsocket.socket = _y; socket.create_connection = _y\n"

RCLONE = r'''#!/usr/bin/env python3
import os, shutil, sys
K = os.environ['SAHTE_DRIVE']
a = [x for x in sys.argv[1:] if x != '-q']
yol = lambda r: os.path.join(K, r.split(':', 1)[1]) if r.startswith('gdrive:') else r
if a[0] == 'lsf':
    p = yol(a[1]); d = '--dirs-only' in a; R = '-R' in a; fo = '--files-only' in a
    if not os.path.isdir(p): sys.exit(3)
    if R:
        for kok, ds, fs in os.walk(p):
            for f in sorted(fs): print(os.path.relpath(os.path.join(kok, f), p).replace(os.sep, '/'))
    else:
        for x in sorted(os.listdir(p)):
            if os.path.isdir(os.path.join(p, x)):
                if not fo: print(x + '/')
            elif not d: print(x)
elif a[0] == 'copyto':
    s, h = yol(a[1]), yol(a[2])
    if not os.path.isfile(s): sys.exit(3)
    os.makedirs(os.path.dirname(h) or '.', exist_ok=True); shutil.copyfile(s, h)
elif a[0] == 'mkdir':
    os.makedirs(yol(a[1]), exist_ok=True)
else:
    sys.exit('sahte rclone: bilinmeyen komut ' + a[0])
'''

SAHTE_E3 = r'''#!/usr/bin/env python3
import json, os, sys
import numpy as np
a = sys.argv
n = int(os.environ.get('SAHTE_KARE', '486'))
if '--raw' in a:
    fr = np.full((1920, 1080, 3), 60, np.uint8).tobytes(); o = sys.stdout.buffer
    for _ in range(n): o.write(fr)
    o.flush()
else:
    d = a[a.index('--kareler') + 1]; os.makedirs(d, exist_ok=True)
    json.dump({'kare': int(os.environ.get('SAHTE_KARE_OLCUM', '486')), 'ilk_kare_kapak_max_fark': float(os.environ.get('SAHTE_KAPAK_FARK', '0')), 'son_kare_kapak_max_fark': 0.0},
              open(os.path.join(d, 'olcum.json'), 'w'))
    json.dump({'zemin_disi_altin_px': 0, 'sembol_artigi_px': 0}, open(os.path.join(d, 'sembol.json'), 'w'))
'''

SAHTE_KAPI = r'''#!/usr/bin/env python3
import json, os, sys
d = sys.argv[2]; os.makedirs(d, exist_ok=True)
k = os.environ.get('SAHTE_ESLES', 'PASS')
json.dump({'ozet': {'kapi': k}}, open(os.path.join(d, 'esles_kapi.json'), 'w')); print(k)
sys.exit(0 if k == 'PASS' else 1)
'''


def kontrol(ad, kosul, ayrinti=''):
    SONUC.append(bool(kosul)); print(('PASS ' if kosul else 'FAIL ') + ad + (f'  {ayrinti}' if ayrinti else ''))


def bloklar():
    y = yaml.safe_load(open(YML, encoding='utf8'))
    h = {s.get('name'): s for s in y['jobs']['e3_hazirla']['steps']}
    st = {s.get('name'): s for s in y['jobs']['e3']['steps']}
    return y['jobs']['e3']['env'], h['Klasor + muzik + ses katmani']['run'], st['Uretim + kapilar (cift cift)']['run']


def parca_kos(ciftler):
    y = yaml.safe_load(open(YML, encoding='utf8'))
    b = {s.get('name'): s for s in y['jobs']['e3_hazirla']['steps']}['Girdi denetimi + parcalar']['run']
    t = tempfile.mkdtemp()
    try:
        os.makedirs(os.path.join(t, 'data/pod')); shutil.copy(os.path.join(KOK, 'data/pod/pod78_ids.csv'), os.path.join(t, 'data/pod/pod78_ids.csv'))
        go = os.path.join(t, 'out'); open(go, 'w').close()
        e = dict(os.environ, CIFTLER=ciftler, KLASOR='CIKTI_T', MUZIK='OFIS/M/e3.mp3', MUZIK_SHA='a' * 64, GITHUB_OUTPUT=go)
        r = subprocess.run(['bash', '-e', '-c', b], cwd=t, env=e, capture_output=True, text=True)
        o = open(go).read()
        return r.returncode, (json.loads(o.split('parcalar=', 1)[1]) if 'parcalar=' in o else None)
    finally:
        shutil.rmtree(t, ignore_errors=True)


def kur(t, muzik_sha=None, dolu=False, kapak_renk=60):
    ws = os.path.join(t, 'ws'); bin_ = os.path.join(t, 'bin'); dr = os.path.join(t, 'drive'); site = os.path.join(t, 'site')
    for d in (ws + '/scripts/sosyal', ws + '/data/pod', bin_, dr, site):
        os.makedirs(d, exist_ok=True)
    open(os.path.join(site, 'sitecustomize.py'), 'w').write(SITE)
    for f in ('video15_e3_ses.py', 'video15_ses_egrisi.py'):
        shutil.copy(os.path.join(S, f), ws + '/scripts/sosyal/' + f)
    open(ws + '/scripts/sosyal/video15_e3.py', 'w').write(SAHTE_E3)
    open(ws + '/scripts/sosyal/video15_esles_kapi.py', 'w').write(SAHTE_KAPI)
    shutil.copy(os.path.join(KOK, 'data/pod/pod78_ids.csv'), ws + '/data/pod/pod78_ids.csv')
    r = os.path.join(bin_, 'rclone'); open(r, 'w').write(RCLONE.replace('/usr/bin/env python3', sys.executable)); os.chmod(r, os.stat(r).st_mode | stat.S_IEXEC)
    m = os.path.join(dr, 'OFIS/MUZIK_T'); os.makedirs(m); mz = os.path.join(m, 'e3.wav'); tv.sentetik(mz, bas_sessiz=0.6)  # kesit 0.5-16.7: muzik 0.6'da baslar, 16.1'de biter
    os.makedirs(os.path.join(dr, 'ASTROLOVE/TEMP/SOSYAL_VIDEO_P_78_20261020')); os.makedirs(os.path.join(dr, 'ASTROLOVE/TEMP/VIDEO_V9_20261012/KAPAK'))
    open(os.path.join(dr, 'ASTROLOVE/TEMP/SOSYAL_VIDEO_P_78_20261020/leo-and-libra-astroloveart-reel.mp4'), 'wb').write(b'sahte kaynak')
    import cv2, numpy as np  # kapak: sahte karelerle ayni duz renk (60); kapak_renk farkliysa mp4 kapak kapisi FAIL olmali
    cv2.imwrite(os.path.join(dr, 'ASTROLOVE/TEMP/VIDEO_V9_20261012/KAPAK/leo-and-libra-astroloveart-kapak.jpg'), np.full((1920, 1080, 3), kapak_renk, np.uint8), [cv2.IMWRITE_JPEG_QUALITY, 95])
    if dolu:
        os.makedirs(os.path.join(dr, 'OFIS/CIKTI_T/YAYIN')); open(os.path.join(dr, 'OFIS/CIKTI_T/YAYIN/eski.mp4'), 'w').write('x')
    sha = muzik_sha or hashlib.sha256(open(mz, 'rb').read()).hexdigest()
    return ws, bin_, dr, site, sha


def kos(ad, muzik_sha=None, dolu=False, kare='486', esles='PASS', kapak_fark='0', kare_olcum='486', kapak_renk=60):
    jenv, ses_blok, uret_blok = bloklar()
    t = tempfile.mkdtemp()
    try:
        ws, bin_, dr, site, sha = kur(t, muzik_sha, dolu, kapak_renk)
        e = dict(os.environ)
        e.update({k: str(v) for k, v in jenv.items() if not str(v).startswith('${{')})
        e.update({'KLASOR': 'CIKTI_T', 'MUZIK': 'OFIS/MUZIK_T/e3.wav', 'MUZIK_SHA': sha, 'CIFTLER': 'LEO_LIBRA', 'GITHUB_WORKSPACE': ws,
                  'RUNNER_TEMP': os.path.join(t, 'rt'), 'SAHTE_DRIVE': dr, 'SAHTE_KARE': kare, 'SAHTE_ESLES': esles, 'SAHTE_KAPAK_FARK': kapak_fark, 'SAHTE_KARE_OLCUM': kare_olcum,
                  'PATH': bin_ + os.pathsep + os.path.dirname(sys.executable) + os.pathsep + e['PATH'], 'PYTHONPATH': site})
        os.makedirs(e['RUNNER_TEMP'])
        r1 = subprocess.run(['bash', '-e', '-c', ses_blok], cwd=ws, env=e, capture_output=True, text=True)
        r2 = subprocess.run(['bash', '-e', '-c', uret_blok], cwd=ws, env=e, capture_output=True, text=True) if r1.returncode == 0 else None
        cikti = os.path.join(dr, 'OFIS/CIKTI_T')
        dosyalar = sorted(os.path.relpath(os.path.join(k, f), cikti).replace(os.sep, '/') for k, _, fs in os.walk(cikti) for f in fs) if os.path.isdir(cikti) else []
        oj = os.path.join(ws, '_a/LEO_LIBRA/olcum.json')
        olcum = json.load(open(oj)) if os.path.exists(oj) else {}
        if os.environ.get('AYRINTI'):
            print(ad, r1.stdout[-500:], r1.stderr[-800:], r2 and r2.stdout[-800:], r2 and r2.stderr[-800:])
        if r1.returncode != 0 or (r2 and r2.returncode != 0):
            print(f'  [{ad}] ses adimi: {(r1.stdout + r1.stderr)[-400:]!r}' + (f' | uretim: {(r2.stdout + r2.stderr)[-600:]!r}' if r2 else ''))
        return r1.returncode, (r2.returncode if r2 else None), dosyalar, olcum, (r1.stderr + r1.stdout)[-300:]
    finally:
        shutil.rmtree(t, ignore_errors=True)


def main():
    a, b, f, o, _ = kos('K1')
    kontrol('K1 gecerli: cikis 0/0', (a, b) == (0, 0), f'{a} {b} {o.get("hata")}')
    kontrol('K1 OLCUM json kart sembol olcumunu tasir (zemin_disi_altin_px, sembol_artigi_px)', o.get('sembol', {}).get('zemin_disi_altin_px') == 0 and 'sembol_artigi_px' in o.get('sembol', {}), str(o.get('sembol')))
    kontrol('K1 YAYIN/SESSIZ/ONIZLEME/OLCUM/SES yazildi', {'YAYIN/leo-and-libra-e3.mp4', 'SESSIZ/leo-and-libra-e3-sessiz.mp4', 'ONIZLEME/leo-and-libra-e3-onizleme.mp4',
                                                       'OLCUM/leo-and-libra.json', 'SES/e3-ses-16.2sn.m4a'} <= set(f), str(f))
    kontrol('K1 OLCUM sonuc PASS, tepe <= -1.1, LUFS -16 +-0.5, mp4 kapak PASS', o.get('sonuc') == 'PASS' and o.get('kapak_mp4_yayin', {}).get('kapi') == 'PASS' and o['tepe_dBTP'] <= -1.1 and abs(o['lufs'] + 16) <= 0.5,
            str({k: o.get(k) for k in ('sonuc', 'tepe_dBTP', 'lufs', 'qc', 'ses_egrisi_kapisi')}))
    a, b, f, o, _ = kos('K2', esles='FAIL')
    kontrol('K2 eslesen gecis FAIL -> cikis 1, YAYIN yok, FAIL/ var', b == 1 and not any(x.startswith('YAYIN/') for x in f) and any(x.startswith('FAIL/leo-and-libra/') for x in f)
            and o.get('esles_kapisi') == 'FAIL', str(f))
    a, b, f, o, _ = kos('K3', kare='480')
    kontrol('K3 480 kare -> QC FAIL', b == 1 and o.get('qc') == 'FAIL' and 'QC' in o.get('hata', '') and not any(x.startswith('YAYIN/') for x in f), o.get('hata', '')[:120])
    a, b, f, o, _ = kos('K3b', kare='480', kare_olcum='480')
    kontrol('K3b uretim olcumu 480 kare -> kodlamadan once FAIL', b == 1 and o.get('kapak_kapisi') == 'FAIL' and not o.get('crf'), o.get('hata', '')[:120])
    a, b, f, o, m = kos('K4', muzik_sha='0' * 64)
    kontrol('K4 muzik sha farkli -> ses adimi FAIL, yazim yok', a == 1 and b is None and not f, m[-120:])
    a, b, f, o, m = kos('K5', dolu=True)
    kontrol('K5 cikti klasoru dolu -> ses adimi FAIL', a == 1 and b is None and f == ['YAYIN/eski.mp4'], m[-120:])
    a, b, f, o, _ = kos('K6', kapak_fark='40')
    kontrol('K6 kapak kapisi FAIL', b == 1 and o.get('kapak_kapisi') == 'FAIL' and not any(x.startswith('YAYIN/') for x in f), o.get('hata', '')[:120])
    a, b, f, o, _ = kos('K8', kapak_renk=120)
    kontrol('K8 mp4 ilk/son kare kapak degil -> mp4 kapak kapisi FAIL', b == 1 and 'mp4 kapak kapisi' in o.get('hata', '') and not any(x.startswith('YAYIN/') for x in f), o.get('hata', '')[:120])
    rc, pr = parca_kos('HEPSI')
    kontrol('K7 HEPSI -> 13 parca, 78 cift, her parca <= 6', rc == 0 and pr and len(pr) == 13 and sum(len(x.split(',')) for x in pr) == 78
            and max(len(x.split(',')) for x in pr) <= 6, str(pr and len(pr)))
    rc, pr = parca_kos('LEO_LIBRA,LEO_LIBRA')
    kontrol('K7 tekrar eden cift tekillesir', rc == 0 and pr == ['LEO_LIBRA'], str(pr))
    rc, pr = parca_kos('LEO_LIBRA,LIBRA_LEO')
    kontrol('K7 bilinmeyen cift (ters sira) FAIL', rc != 0, str(rc))
    rc, pr = parca_kos('leo_libra')
    kontrol('K7 gecersiz karakter FAIL', rc != 0, str(rc))
    print(f'{sum(SONUC)}/{len(SONUC)} PASS')
    sys.exit(0 if all(SONUC) else 1)


if __name__ == '__main__':
    main()
