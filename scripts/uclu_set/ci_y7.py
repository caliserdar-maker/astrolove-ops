"""Uclu set Y7 v4 CI kosucusu (KARARLAR_20261219_40 / _43). Laptop RAM'i yetmedigi icin agir cizim Actions'ta kosar.
main'deki genel kosucu kisisel-pilot.yml ile cagrilir (yan dal emsali: is akisi main'de, kod dal ref'inden; rclone yetkisi o is
akisinin mevcut sirlari, yeni sir yok). Etsy / Printify / musteri YOK.

Depo PUBLIC: tasarim dosyasi depoya ve artifact'a GIRMEZ (Merkez 19 Ara).
  - motor_gpt: depodaki sabit commit MOTOR_SHA'dan (ay-takvim-ornek.yml ile ayni sha), git archive; dosyalar git blob ozetiyle dogrulanir.
  - zemin, ana sembol, isaretler, harita onbellegi: Drive ASTROLOVE/TEMP/U2_Y7_CI/girdi (rclone), sha256 ile dogrulanir.
  - cikti (panel jpg, oda / duz, PANO, OLCUM json, log): Drive ASTROLOVE/TEMP/U2_Y7_CI/cikti/<kosu>_<renk>/.
  - artifact (out/): YALNIZ metin (OLCUM json + log); gorsel yok.
Kullanim (kisisel-pilot args): [--kuru] [--renk MB] [--surum bos,burc,isim] [--rol sol,orta,sag] [--isim1 X --isim2 Y]
  [--b1 PISCES --b2 SCORPIO] [--mesaj-b64 <UTF-8 base64>]   (mesaj bosluk icerir; kosucu args'i kelimelere boler -> base64)
--kuru: pip / cizim yok; indirme + dogrulama + yerlestirme + yukleme yolu (yerel test, sahte rclone / git ile)."""
import argparse
import base64
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time

BURADA = os.path.dirname(os.path.abspath(__file__))
DEPO = os.path.dirname(os.path.dirname(BURADA))
MOTOR_SHA = '6da763aa5b9820027420f73264fc69d30e120a33'
DRIVE = os.environ.get('UCLU_DRIVE', 'gdrive:ASTROLOVE/TEMP/U2_Y7_CI')
RCLONE = (os.environ.get('UCLU_RCLONE') or 'rclone').split()          # yalniz yerel test: sahte arac (bash <betik>)
PIP = ['pillow==13.0.0', 'numpy==2.5.5', 'opencv-python-headless==5.1.0.95', 'scipy==1.18.1', 'potracer==0.0.4', 'fonttools==4.69.1']
# yerel Y7 v4 ortami (laptop, 19 Ara olcumu): pillow 13.0.0, numpy 2.5.5, cv2 5.1.0, scipy 1.18.1, potracer 0.0.4, Python 3.12

# motor_gpt (MOTOR_SHA) icinde kullanilan dosyalar: git blob ozeti = laptoptaki u2/eclips/motor_gpt (19 Ara, git hash-object; 17/17 ayni)
MOTOR_BLOB = {
    'KILIT_GPTGIRDI.json': '8316a955955a27b970158a6aa78ba4d2215f4b00',
    'alfa_ogeler.npz': '05fdc1e27340a16073a2c5f39c87c091fe8b872d',
    'alfa_temizle.py': '45273834520efba0468d98fa3556100ecfd79d27',
    'cember.json': 'da0e4dd03f4f47b70564773bc9866fed808ae3ff',
    'font/Cinzel.ttf': 'd218a0b9c8879fd5a708872cc0ef357e507b35ca',          # = u2/yildiz/fonts/Cinzel.ttf (yerel S3.FONT)
    'font/EBGaramond-Italic.ttf': 'f9ad996001c8ee72fd43b4b8e67c8924b7f615b1',
    'girdi/KUCUK_1.png': 'a2e22bcaf2e5ca3ab648df257f14367a25fdeea8',
    'girdi/KUCUK_2.png': '9dcca246d621f050e7c4e1a5ca35e9aaec8bba5d',
    'girdi/LOGO_1.png': 'acd3fd76d1d78248379d910ca2ad3b4ed794ebc2',
    'girdi78/ana/pisces_scorpio_alfa.png': 'a96ef127a86dd183a6bb1313bdc8cf0c9e7d4d0a',
    'golge_motor.py': '67fdaeb7ca4c3336df9a14acdf2dbce8e89050a2',
    'kure/k4.npy': 'c93a76bae5a70e35ec473b98c121bc07118c2fa1',
    'palet/chatgpt_altin.png': '4e1b29be947b15d220b68006d8c754e568c290ec',
    'ref/ref.png': 'b97ddf7e65ecbf5fba69d0fec88fd6e314623e5a',
    'vektor_yuzey.py': 'ba236024293222d16233badcf02ce5f03de63c47',
    'yerlesim78.json': '315bf251d6e8ce40426096a9aa1f5f0f548bb8b7',
    'zemin_profil.json': 'b53e342a7b5ec9ddda2a411e552be97c1e4d9efd',
}
# Drive girdi/ (laptop dosyalarinin sha256'si, 19 Ara): kaynak u2/fiziksel/kaynak, u2/fiziksel/deneme18/ara, u2/eclips/onb,
# set_boylar_20261218/cikti/isaret_hr (S4 duzeltilmis isaretler; yerel --isaret-dizin)
GIRDI_SHA = {
    'kaynak/PISCES_SCORPIO_ana.png': '02b16a9aa92a660f1f67266879c179f88a91ba9e1036b395aae229111bd4be3d',
    'deneme18/ara/zemin_yaysiz.png': 'c4419b0ee9c2f9a25c7b3cc98adc6136c50f698d7bd809cc80cfac0c9dbf87aa',
    'onb/HARITA_PISCES_SCORPIO_6121e7c07d88c9ecc17e.pkl': '8ef018eb8b1f504cd16a599de24ecae72cf0dd42fcb910ae3f87846c0cb1cbd1',
    'isaret/AQUARIUS.png': 'fcedfa2a1c3a94f6d40bea0dc9a2b270a6017953b3df2adc24812055972fc5d9',
    'isaret/ARIES.png': 'dac830bec6c10f12ebb47ab36b5d26ee5b1ddede120d580582e85c9707f9a7bc',
    'isaret/CANCER.png': '0733d6e125f5d5c80a7a609879a3ad918eed32f5d2cff3ef0bb830551abbee6e',
    'isaret/CAPRICORN.png': '034adabea2fa1add3144add9130a6b2845b890e7860a80484b8ea0bdb2c433b3',
    'isaret/GEMINI.png': '4200855206ed255cada44325e5f24ec8c10281734202fe0b403e25972abfa957',
    'isaret/LEO.png': '92d93c3e75c97fb659be77a0e549e41e3bc3876ab38f49c08cf0a9c92dc48bc1',
    'isaret/LIBRA.png': '2707024046f14fd82390b7c4664a08fafccfbfec68d50801a22d44172533b311',
    'isaret/PISCES.png': '6c7847f69aedba0751016a2bb66488957b79603038b0c1249bb7b0670737b7bb',
    'isaret/SAGITTARIUS.png': '67021db30c593f4515fd7c7358160520ba385bcdf0d681790574236a7bfec9d1',
    'isaret/SCORPIO.png': 'be161343f6fe21808749e6d52ced58feceb0589e1fec04996747ac6e5dad86a6',
    'isaret/TAURUS.png': 'f25b5005aa1922b621467727bd1d577fe19660f81f5500c1bed2779b4fdacf6b',
    'isaret/VIRGO.png': 'd3f007d93ca5b335def936337b0907386850de996352d1ed2c27c33914ab8861',
}


def dur(m):
    print(f'::error title=DUR::{m}', flush=True)
    sys.exit(1)


def kos(cmd, **kw):
    print('$', ' '.join(cmd), flush=True)
    r = subprocess.run(cmd, **kw)
    if r.returncode != 0:
        dur(f'komut FAIL ({r.returncode}): {cmd[0]} {cmd[1] if len(cmd) > 1 else ""}')
    return r


def sha256(yol):
    h = hashlib.sha256()
    with open(yol, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def blob(yol):
    d = open(yol, 'rb').read()
    return hashlib.sha1(b'blob %d\0' % len(d) + d).hexdigest()


def motor_al(hedef):
    kos(['git', '-C', DEPO, 'fetch', '-q', '--depth', '1', 'origin', MOTOR_SHA])
    r = subprocess.run(['git', '-C', DEPO, 'rev-parse', 'FETCH_HEAD'], capture_output=True, text=True)
    if r.stdout.strip() != MOTOR_SHA:
        dur(f'motor sha farkli: {r.stdout.strip()}')
    os.makedirs(hedef, exist_ok=True)
    arc = subprocess.Popen(['git', '-c', 'core.autocrlf=false', '-C', DEPO, 'archive', MOTOR_SHA, 'motor_gpt'], stdout=subprocess.PIPE)
    kos(['tar', '-x', '-f', '-', '-C', hedef], stdin=arc.stdout)
    if arc.wait() != 0:
        dur('git archive FAIL')
    md = os.path.join(hedef, 'motor_gpt')
    for f, b in MOTOR_BLOB.items():
        y = os.path.join(md, f)
        if not os.path.isfile(y) or blob(y) != b:
            dur(f'motor dosyasi eksik / farkli: {f}')
    print(f'motor {MOTOR_SHA[:8]}: {len(MOTOR_BLOB)}/{len(MOTOR_BLOB)} dosya blob ozeti ayni', flush=True)
    return md


def girdi_al(kok, b1, b2):
    kos([*RCLONE, 'copy', f'{DRIVE}/girdi', kok, '--transfers', '8', '-q'])
    for f, h in GIRDI_SHA.items():
        y = os.path.join(kok, f)
        if not os.path.isfile(y):
            dur(f'girdi yok: {f}')
        if sha256(y) != h:
            dur(f'girdi sha256 farkli: {f}')
    cift = '_'.join(sorted((b1, b2)))
    gerek = [f'kaynak/{cift}_ana.png', 'deneme18/ara/zemin_yaysiz.png', f'isaret/{b1}.png', f'isaret/{b2}.png']
    for f in gerek:
        y = os.path.join(kok, f)
        if not os.path.isfile(y):
            dur(f'girdi yok: {f}')
        if f not in GIRDI_SHA:
            print(f'UYARI {f} sha listesinde yok (yeni cift); sha256 {sha256(y)}', flush=True)
    print(f'girdi: {len(GIRDI_SHA)}/{len(GIRDI_SHA)} sha256 ayni; cift {cift}', flush=True)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--kuru', action='store_true')
    ap.add_argument('--renk', default='MB')
    ap.add_argument('--surum', default='bos,burc,isim')
    ap.add_argument('--rol', default='sol,orta,sag')
    ap.add_argument('--isim1', default='OLIVIA')
    ap.add_argument('--isim2', default='LIAM')
    ap.add_argument('--b1', default='PISCES')
    ap.add_argument('--b2', default='SCORPIO')
    ap.add_argument('--mesaj-b64', default='')
    ap.add_argument('--is-kok', default=os.environ.get('RUNNER_TEMP') or os.path.join(DEPO, '_uclu_is'))
    a = ap.parse_args()
    b1, b2 = a.b1.upper(), a.b2.upper()
    kosu = os.environ.get('GITHUB_RUN_ID') or time.strftime('yerel_%Y%m%d_%H%M%S')
    renk_ad = a.renk.replace(',', '-')
    is_ = os.path.join(a.is_kok, 'uclu_y7')
    if os.path.isdir(is_):
        shutil.rmtree(is_)
    kok, cik = os.path.join(is_, 'girdi'), os.path.join(is_, 'cikti', 'y7_v4')
    os.makedirs(cik, exist_ok=True)
    t0 = time.time()
    md = motor_al(is_)
    girdi_al(kok, b1, b2)
    env = dict(os.environ, UCLU_KOK=kok, UCLU_MOTOR=md, UCLU_ONB=os.path.join(kok, 'onb'), UCLU_FONT=os.path.join(md, 'font'),
               UCLU_CIKTI=cik, UCLU_B1=b1, UCLU_B2=b2, PYTHONUNBUFFERED='1')
    cmd = [sys.executable, os.path.join(BURADA, 'y7_v4.py'), '--isaret-dizin', os.path.join(kok, 'isaret'), '--surum', a.surum,
           '--rol', a.rol, '--renk', a.renk, '--isim1', a.isim1, '--isim2', a.isim2, '--b1', b1, '--b2', b2]
    if a.mesaj_b64:
        cmd += ['--mesaj', base64.b64decode(a.mesaj_b64).decode('utf-8')]
    log = os.path.join(cik, 'LOG_Y7_V4.txt')
    rc = 0
    if a.kuru:
        print('KURU: pip ve cizim atlandi; komut:', json.dumps(cmd[1:], ensure_ascii=False), flush=True)
        open(log, 'w', encoding='utf-8').write('kuru\n')
    else:
        kos([sys.executable, '-m', 'pip', 'install', '-q', *PIP])
        subprocess.run([sys.executable, '-c', 'import sys, PIL, numpy, cv2, scipy; print("python", sys.version.split()[0], "pillow", '
                        'PIL.__version__, "numpy", numpy.__version__, "cv2", cv2.__version__, "scipy", scipy.__version__)'])
        with open(log, 'w', encoding='utf-8') as lf:
            p = subprocess.Popen(cmd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding='utf-8')
            for satir in p.stdout:
                sys.stdout.write(satir); lf.write(satir)
            rc = p.wait()
        print(f'y7_v4 cikis kodu {rc} ({time.time() - t0:.0f} sn)', flush=True)
    hedef = f'{DRIVE}/cikti/{kosu}_{renk_ad}'
    kos([*RCLONE, 'copy', cik, hedef, '--transfers', '8', '-q'])
    r = subprocess.run([*RCLONE, 'lsf', '-R', '--files-only', '--format', 'ps', hedef], capture_output=True, text=True)
    print(f'Drive {hedef}:\n{r.stdout}', flush=True)
    yerel = sorted(os.path.relpath(os.path.join(d, f), cik).replace(os.sep, '/') for d, _, fs in os.walk(cik) for f in fs)
    uzak = sorted(s.split(';')[0] for s in r.stdout.splitlines() if s.strip())
    if r.returncode != 0 or yerel != uzak:
        dur(f'Drive yukleme dogrulanamadi: yerel {len(yerel)} uzak {len(uzak)}')
    out = os.path.join(DEPO, 'out')                                          # artifact: yalniz metin
    os.makedirs(out, exist_ok=True)
    for f in ('OLCUM_Y7_V4.json', 'LOG_Y7_V4.txt'):
        if os.path.isfile(os.path.join(cik, f)):
            shutil.copy2(os.path.join(cik, f), out)
    ozet = os.environ.get('GITHUB_STEP_SUMMARY')
    if ozet:
        with open(ozet, 'a', encoding='utf-8') as f:
            f.write(f'uclu set Y7 v4: renk {a.renk}, cikis {rc}, Drive {hedef} ({len(uzak)} dosya)\n')
    print('SONUC', 'PASS' if rc == 0 else 'FAIL', f'Drive {hedef}', flush=True)
    return rc


if __name__ == '__main__':
    sys.exit(main())
