#!/usr/bin/env python3
"""camstd78_video.py birim testleri (ag yok, render yok): kapi karari + POSTER_SRC uretimi + motor/QC sarmalayicilarinin motor satirlarina baglanmasi."""
import json, os, socket, sys, tempfile
socket.socket = None  # ag kapali: dis cagri FAIL verir
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import camstd78_video as V  # noqa: E402

OK = ('FAIL a_bicim {"olcu": "1080x1080"}\nFAIL b_ilk_son_kare {"taban_420": 1.957, "esik": 2.157, "ilk": 2.23, "son": 2.136}\n'
      'PASS c_ihlal {}\nFAIL d_kutu_orani {}\nPASS silinme_hayalet {}\nPASS silme_artik {}\nPASS silme_halka_ici {}\nPASS mesaj_isim {}\nPASS e_kontak {}\nQC FAIL\n')


def t(ad, kosul):
    print(('OK  ' if kosul else 'FAIL'), ad)
    return kosul


def main():
    ok = True
    g, n = V.kapi_karari(OK); ok &= t('laptop CAPRICORN kapilari gecer (b +0,073)', g and n == ['b_asim_0.073'])
    ok &= t('b 0,1 ustu FAIL', not V.kapi_karari(OK.replace('"ilk": 2.23', '"ilk": 2.30'))[0])
    ok &= t('c FAIL dusurur', not V.kapi_karari(OK.replace('PASS c_ihlal', 'FAIL c_ihlal'))[0])
    ok &= t('silme_artik FAIL dusurur', not V.kapi_karari(OK.replace('PASS silme_artik', 'FAIL silme_artik'))[0])
    ok &= t('mesaj_isim FAIL dusurur', not V.kapi_karari(OK.replace('PASS mesaj_isim', 'FAIL mesaj_isim'))[0])
    ok &= t('NaN: PASS kapi degerinde NaN -> HAYIR', not V.kapi_karari(OK.replace('PASS c_ihlal {}', 'PASS c_ihlal {"x": NaN}'))[0])
    ok &= t('NaN: kabul edilen FAIL kapida (a_bicim) NaN -> HAYIR', not V.kapi_karari(OK.replace('{"olcu": "1080x1080"}', '{"olcu": NaN}'))[0])
    ok &= t('NaN: Infinity -> HAYIR', not V.kapi_karari(OK.replace('PASS e_kontak {}', 'PASS e_kontak {"sn": [Infinity]}'))[0])
    ok &= t('NaN: bilinen PASS (laptop CAPRICORN) hala gecer', V.kapi_karari(OK)[0])
    ok &= t('NaN: tasan sayi (1e999) -> HAYIR', not V.kapi_karari(OK.replace('PASS c_ihlal {}', 'PASS c_ihlal {"x": 1e999}'))[0])
    ok &= t('NaN: ic ice liste/sozlukte tasan sayi -> HAYIR', not V.kapi_karari(OK.replace('PASS e_kontak {}', 'PASS e_kontak {"a": {"b": [1, -1e999]}}'))[0])
    g, n = V.kapi_karari(OK.replace('FAIL b_ilk_son_kare {"taban_420": 1.957, "esik": 2.157,', 'FAIL b_ilk_son_kare {"taban_420": 1.957, "esik": 1e999,'))
    ok &= t('b esik 1e999 (b_asim_-inf kabulu) kapali -> HAYIR', not g and not any(x.startswith('b_asim') for x in n))
    ok &= t('dize deger "NaN" (isim) yanlis HAYIR vermez', V.kapi_karari(OK.replace('PASS c_ihlal {}', 'PASS c_ihlal {"isim": "NaN"}'))[0])
    ok &= t('dize deger "Infinity War" yanlis HAYIR vermez', V.kapi_karari(OK.replace('PASS e_kontak {}', 'PASS e_kontak {"film": "Infinity War", "x": 1}'))[0])
    ok &= t('bozuk JSON kapi satiri -> HAYIR', not V.kapi_karari(OK.replace('PASS c_ihlal {}', 'PASS c_ihlal {bozuk'))[0])
    ok &= t('eksik kapi satiri FAIL', not V.kapi_karari('PASS c_ihlal {}\n')[0])
    ok &= t('bos qc FAIL', not V.kapi_karari('')[0])
    ok &= t('8 kapi (e_kontak yok) FAIL', not V.kapi_karari(OK.replace('PASS e_kontak {}'+chr(10), ''))[0])
    ok &= t('fazla kapi adi FAIL', not V.kapi_karari(OK + 'PASS yeni_kapi {}'+chr(10))[0])
    ok &= t('tekrar eden kapi FAIL', not V.kapi_karari(OK + 'PASS c_ihlal {}'+chr(10))[0])
    ok &= t('kapi adlari tam 9', len(V.KAPI_ADLARI) == 9 and all(('PASS %s' % a in OK or 'FAIL %s' % a in OK) for a in V.KAPI_ADLARI))
    with tempfile.TemporaryDirectory() as d:
        ts = os.path.join(d, 't.png'); a = np.full((2250, 1425), 255, np.uint8); a[1000:1100, 500:900] = 0; Image.fromarray(a).save(ts)
        kj = os.path.join(d, 'k.jpg'); k = np.full((3072, 3072, 3), 20, np.uint8); Image.fromarray(k).save(kj)
        k[300:2000, 900:2200] = (225, 178, 131); Image.fromarray(k).save(kj, quality=95)
        renk, px = V.poster_src_cam(ts, kj, os.path.join(d, 'p.png'))
        with Image.open(os.path.join(d, 'p.png')) as ps:
            ok &= t('POSTER_SRC cam 2000x3158', ps.size == (2000, 3158) and px > 0)
        sa = np.full((1800, 1200, 4), 255, np.uint8); ts2 = os.path.join(d, 's.png'); Image.fromarray(sa).save(ts2)
        V.poster_src_akr(ts2, os.path.join(d, 'q.png'))
        with Image.open(os.path.join(d, 'q.png')) as q:
            ok &= t('POSTER_SRC akr 1168x1658', q.size == (1168, 1658))
    import camstd78_atla as A
    with tempfile.TemporaryDirectory() as d:
        kp, tp = os.path.join(d, 'k.jpg'), os.path.join(d, 't.png')
        open(kp, 'wb').write(b'kapak'); open(tp, 'wb').write(b'tasarim')
        iz = V.girdi_izi(kp, tp); iz['kod'] = 'abc'
        kj = dict(iz, gecti=True)
        ok &= t('atla: her sey ayni', A.atla_mi(kj, kp, tp, 'abc'))
        ok &= t('atla: gecti false = yeniden', not A.atla_mi(dict(kj, gecti=False), kp, tp, 'abc'))
        ok &= t('atla: kod sha farkli = yeniden', not A.atla_mi(kj, kp, tp, 'xyz'))
        ok &= t('atla: kod sha bos = yeniden', not A.atla_mi(dict(kj, kod=''), kp, tp, ''))
        open(kp, 'wb').write(b'kapak2')
        ok &= t('atla: kapak degisti = yeniden', not A.atla_mi(kj, kp, tp, 'abc'))
        ok &= t('atla: KAPI.json sha yok (eski) = yeniden', not A.atla_mi({'gecti': True}, kp, tp, 'abc'))
        ok &= t('atla: girdi yok = yeniden', not A.atla_mi(kj, os.path.join(d, 'yok'), tp, 'abc'))
    # --- motor_env (12 Ara): izin listesi + varsayilan bos = eski davranis ---
    e0 = V.ortam('/x/p.png')
    ok &= t('motor_env bos: ortam eski davranisla ayni (V7_DOLGU=nk, V7_HALKASIZ=1)', e0['V7_DOLGU'] == 'nk' and e0['V7_HALKASIZ'] == '1' and V.ortam('/x/p.png', '') == e0)
    ok &= t('motor_env telea: V7_DOLGU kalkar, V7_HALKASIZ ayni', 'V7_DOLGU' not in V.ortam('/x/p.png', 'V7_DOLGU=telea') and V.ortam('/x/p.png', 'V7_DOLGU=telea')['V7_HALKASIZ'] == '1')
    ok &= t('motor_env HALKASIZ=0 uygulanir', V.ortam('/x/p.png', 'V7_HALKASIZ=0')['V7_HALKASIZ'] == '0' and V.ortam('/x/p.png', 'V7_HALKASIZ=0')['V7_DOLGU'] == 'nk')
    for kotu in ('PATH=/x', 'V7_DOLGU=x', 'V7_DOLGU', 'V7_DOLGU=nk,V7_DOLGU=telea', 'V7_SILME=tam', 'V7_HALKASIZ=2', 'V6_C=/etc/passwd'):
        try:
            V.motor_env_ayristir(kotu); gec = True
        except ValueError:
            gec = False
        ok &= t('motor_env izin disi reddedilir: %s' % kotu, not gec)
    ok &= t('motor_env iki izinli anahtar birlikte', V.motor_env_ayristir('V7_DOLGU=telea,V7_HALKASIZ=0') == {'V7_DOLGU': 'telea', 'V7_HALKASIZ': '0'})
    with tempfile.TemporaryDirectory() as d2:
        k2, t2 = os.path.join(d2, 'k.jpg'), os.path.join(d2, 't.png'); open(k2, 'wb').write(b'k'); open(t2, 'wb').write(b't')
        kj2 = dict(V.girdi_izi(k2, t2), kod='abc', gecti=True)
        ok &= t('atla: motor_env bos/bos = atlar', A.atla_mi(dict(kj2, motor_env=''), k2, t2, 'abc', ''))
        ok &= t('atla: eski KAPI.json (motor_env alani yok) + bos env = atlar', A.atla_mi(kj2, k2, t2, 'abc', ''))
        ok &= t('atla: motor_env farkli = yeniden uretir', not A.atla_mi(dict(kj2, motor_env=''), k2, t2, 'abc', 'V7_DOLGU=telea'))
        ok &= t('atla: ayni motor_env = atlar', A.atla_mi(dict(kj2, motor_env='V7_DOLGU=telea'), k2, t2, 'abc', 'V7_DOLGU=telea'))
    # --- calistir sonucu KAPI.json'a motor_env yazar (sahte alt surec; mutasyon: yazim satiri silinirse FAIL) ---
    import importlib.util, subprocess as sp_, yaml
    KAPI_OK9 = OK.replace('FAIL a_bicim', 'PASS a_bicim')

    def kapi_calistir(modul, me):
        with tempfile.TemporaryDirectory() as dd:
            gd, td, cd = (os.path.join(dd, x) for x in ('g', 't', 'c'))
            os.makedirs(os.path.join(gd, 'AKR', 'X_Y')); os.makedirs(os.path.join(td, 'X_Y'))
            open(os.path.join(gd, 'AKR', 'X_Y', 'AKR_NB3_01_KAPAK_X_Y.jpg'), 'wb').write(b'k')
            Image.fromarray(np.full((1800, 1200, 4), 255, np.uint8)).save(os.path.join(td, 'X_Y', 'tasarim_standee_1200x1800.png'))
            gorulen = []

            def sahte(cmd, **kw):
                if 'camstd78_motor.py' in ' '.join(cmd):
                    gorulen.append(kw['env'])
                    open(cmd[4], 'wb').write(b'mp4')
                    return sp_.CompletedProcess(cmd, 0, '', '')
                return sp_.CompletedProcess(cmd, 0, KAPI_OK9, '')
            asil = modul.subprocess.run
            modul.subprocess.run = sahte
            old_me = os.environ.get('CAMSTD78_MOTOR_ENV')
            os.environ['CAMSTD78_MOTOR_ENV'] = me
            try:
                modul.calistir('AKR', 'X_Y', gd, td, cd)
            finally:
                modul.subprocess.run = asil
                if old_me is None:
                    os.environ.pop('CAMSTD78_MOTOR_ENV', None)
                else:
                    os.environ['CAMSTD78_MOTOR_ENV'] = old_me
            return json.load(open(os.path.join(cd, 'AKR', 'X_Y', 'KAPI.json'))), gorulen
    kj, ev = kapi_calistir(V, 'V7_DOLGU=telea')
    ok &= t('KAPI.json motor_env env degeriyle yazilir (telea)', kj.get('motor_env') == 'V7_DOLGU=telea' and kj.get('gecti') is True)
    ok &= t('calistir: motor alt surecine telea env uygulanir (V7_DOLGU yok), uretim + tozsuz', len(ev) == 2 and all('V7_DOLGU' not in e_ and e_['V7_HALKASIZ'] == '1' for e_ in ev))
    kj0, ev0 = kapi_calistir(V, '')
    ok &= t('KAPI.json motor_env bos env = bos metin', kj0.get('motor_env') == '' and all(e_['V7_DOLGU'] == 'nk' for e_ in ev0))
    kay = open(os.path.join(HERE, 'camstd78_video.py'), encoding='utf-8').read()
    mut = kay.replace("'motor_env': me}", "}", 1)
    ok &= t('mutasyon kaynagi gercekten degisti', mut != kay)
    with tempfile.TemporaryDirectory() as md:
        mp = os.path.join(md, 'camstd78_video_mut.py'); open(mp, 'w', encoding='utf-8').write(mut)
        sp = importlib.util.spec_from_file_location('camstd78_video_mut', mp); VM = importlib.util.module_from_spec(sp); sp.loader.exec_module(VM)
        kjm, _ = kapi_calistir(VM, 'V7_DOLGU=telea')
    ok &= t('mutasyon: motor_env yazim satiri silinirse KAPI.json testi FAIL verir (alan yok)', kjm.get('motor_env') != 'V7_DOLGU=telea')
    # --- workflow girdi kapisi (bash regex): ayni anahtar tekrari reddedilir ---
    wf = yaml.safe_load(open(os.path.join(HERE, '..', '..', '.github', 'workflows', 'camstd78-video.yml'), encoding='utf-8'))
    kapi_run = [s_ for s_ in wf['jobs']['video']['steps'] if s_.get('name') == 'Girdi kapisi'][0]['run']

    def kapi_rc(me):
        e_ = dict(C='CAPRICORN_SAGITTARIUS', G='OFIS/X', T='ASTROLOVE/T', NP='12', YENIDEN='false', CAMSTD78_MOTOR_ENV=me, PATH=os.environ.get('PATH', ''))
        return sp_.run(['bash', '-c', kapi_run], env=e_, capture_output=True).returncode
    for me_, beklenen in (('', 0), ('V7_DOLGU=telea', 0), ('V7_HALKASIZ=0', 0), ('V7_DOLGU=nk,V7_HALKASIZ=1', 0), ('V7_HALKASIZ=0,V7_DOLGU=telea', 0),
                          ('V7_DOLGU=nk,V7_DOLGU=telea', 1), ('V7_HALKASIZ=0,V7_HALKASIZ=1', 1), ('V7_DOLGU=telea,V7_DOLGU=telea', 1),
                          ('PATH=/x', 1), ('V7_DOLGU=x', 1), ('V7_DOLGU=telea,', 1)):
        ok &= t('girdi kapisi motor_env %r -> %s' % (me_, 'kabul' if beklenen == 0 else 'RET'), (kapi_rc(me_) == 0) == (beklenen == 0))
    # --- Drive yazim adimi: motor_env doluyken yalniz _ADAY, bos iken eski yol (sahte rclone) ---
    yaz_run = [s_ for s_ in wf['jobs']['video']['steps'] if str(s_.get('name', '')).startswith("Drive'a yaz")][0]['run']
    import stat
    def yaz_kos(me, gecti):
        with tempfile.TemporaryDirectory() as td:
            bd = os.path.join(td, 'bin'); os.makedirs(bd)
            log = os.path.join(td, 'rclone.log')
            fr = os.path.join(bd, 'rclone')
            open(fr, 'w', newline=chr(10)).write('#!/bin/bash' + chr(10) + 'echo "$@" >> "' + log.replace(chr(92), '/') + '"' + chr(10) + 'exit 0' + chr(10))
            os.chmod(fr, os.stat(fr).st_mode | stat.S_IEXEC)
            fp = os.path.join(bd, 'python3')  # python3 yoksa (Windows) ayni yorumlayiciya yonlendir
            open(fp, 'w', newline=chr(10)).write('#!/bin/bash' + chr(10) + 'exec "' + sys.executable.replace(chr(92), '/') + '" "$@"' + chr(10))
            os.chmod(fp, os.stat(fp).st_mode | stat.S_IEXEC)
            dd = os.path.join(td, 'cikti', 'AQUARIUS_AQUARIUS', 'CAM_STD'); os.makedirs(os.path.join(dd, 'qc'))
            for n_ in ('AQUARIUS_AQUARIUS_NB3_VIDEO_CAM_STD.mp4', 'qc.txt'):
                open(os.path.join(dd, n_), 'w').write('x')
            open(os.path.join(dd, 'qc', 'KONTAK.jpg'), 'w').write('x')
            open(os.path.join(dd, 'KAPI.json'), 'w').write('{"gecti": %s}' % ('true' if gecti else 'false'))
            open(os.path.join(td, '_isler.txt'), 'w', newline=chr(10)).write('AQUARIUS_AQUARIUS CAM_STD' + chr(10))
            e_ = dict(os.environ, G='OFIS/X', CAMSTD78_MOTOR_ENV=me, PATH=bd + os.pathsep + os.environ.get('PATH', ''))
            r_ = sp_.run(['bash', '-c', yaz_run], cwd=td, env=e_, capture_output=True)
            return r_.returncode, (open(log).read() if os.path.exists(log) else '')
    rc0, lg0 = yaz_kos('', True)
    ok &= t('yazim: motor_env bos + gecen = ana klasor, _ADAY yok', rc0 == 0 and 'gdrive:OFIS/X/AQUARIUS_AQUARIUS/CAM_STD/' in lg0 and '_ADAY' not in lg0 and 'KONTAK' not in lg0)
    rc1, lg1 = yaz_kos('V7_DOLGU=telea', True)
    ok &= t('yazim: motor_env dolu + gecen = yalniz _ADAY (ana klasor yok), KONTAK da gider', rc1 == 0 and 'gdrive:OFIS/X/_ADAY/AQUARIUS_AQUARIUS/CAM_STD/' in lg1 and 'gdrive:OFIS/X/AQUARIUS_AQUARIUS/' not in lg1 and 'KONTAK.jpg' in lg1)
    rc2, lg2 = yaz_kos('V7_DOLGU=telea', False)
    ok &= t('yazim: motor_env dolu + dusen = _HATA, _ADAY ve ana klasor yok', rc2 == 0 and '_HATA' in lg2 and '_ADAY' not in lg2 and 'gdrive:OFIS/X/AQUARIUS_AQUARIUS/' not in lg2)
    src = open(os.path.join(V.PV, 'poster_video_v7.py'), encoding='utf-8').read()
    import camstd78_motor as M
    ok &= t('motor satirlari tek (motor degismedi)', src.count(M.A1) == 1 and src.count(M.A2) == 1)
    ok &= t('kutu sabitleri', V.CAM_KUTU == [840, 236, 1367, 2158] and V.AKR_KUTU == [625, 83, 1786, 2535])
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
