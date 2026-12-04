"""galeri-yeni-altin.yml mod=tani ciftler=TUM78 (kapi a olcumu, Serdar 4 Ara "hazirla"; KARARLAR_20261204_173 / _177) testi.
Bilinen PASS: gercek yml + kapi_a_olcum.py. Bilinen FAIL (mutasyon): ayni kontroller bozulmus kopyalarda FAIL vermeli.
Kontroller: plan adimi (gercek kabuk + python3, sahte girdi) TUM78 = 156 oge, ilk 6 kalibrasyon; AQUARIUS_PISCES ve eski varsayilan matris
DEGISMEDI (c337167f ifadesi); max-parallel; TUM78'de dala push adimi atlanir; tani adimi (gercek kabuk, sahte motor / rclone) isi + GOZ
yalniz hd=1 a FAIL'de ve yalniz Drive'a; ozet adimi (gercek kabuk, sahte curl / rclone) tum satirlar log'a, eksik = "yok", Drive yolu.
Ag KAPALI (CLAUDE.md TEST AGI): socket kapatilir, alt surec python3 sitecustomize ile, curl / rclone / unzip / sudo sahte.
Kullanim: python3 scripts/galeri_yeni_altin/test_kapi_a_olcum.py   (cikis 0 = PASS)
"""
import csv, json, os, re, shutil, socket, subprocess, sys, tempfile
from pathlib import Path


def _ag_yok(*a, **k):
    raise AssertionError('gercek ag acilmaya calisildi')


socket.socket.connect = _ag_yok; socket.socket.connect_ex = _ag_yok; socket.create_connection = _ag_yok; socket.getaddrinfo = _ag_yok

import yaml  # noqa: E402

KOK = Path(__file__).resolve().parents[2]
YML = KOK / '.github/workflows/galeri-yeni-altin.yml'
KOD = KOK / 'scripts/galeri_yeni_altin/kapi_a_olcum.py'
POD = KOK / 'data/pod/pod78_ids.csv'
PY = Path(sys.executable).as_posix()
# c337167f'teki tani matrisi ifadesi (eski davranis AYNEN kalmali)
ESKI_AP = '[{"ad":"AP_NONAME_8x10_HD1","cift":"AQUARIUS_PISCES","i1":"AQUARIUS","i2":"PISCES","hd":"1","olcu":"8x10","tt":"dijital"}]'
ESKI_VARS = ('[{"ad":"CL_HD1","cift":"CANCER_LIBRA","i1":"CANCER","i2":"LIBRA","hd":"1"},{"ad":"CL_HD0","cift":"CANCER_LIBRA","i1":"CANCER","i2":"LIBRA","hd":"0"},'
             '{"ad":"CL_EMILY_SERDAR_HD1","cift":"CANCER_LIBRA","i1":"EMILY","i2":"SERDAR","hd":"1"},{"ad":"CANCER_LEO_HD1","cift":"CANCER_LEO","i1":"CANCER","i2":"LEO","hd":"1"}]')
ESKI_IC = f"inputs.ciftler == 'AQUARIUS_PISCES' && '{ESKI_AP}' || '{ESKI_VARS}'"
SAY = {'n': 0}


def ok(k, m):
    if not k:
        raise AssertionError(m)
    SAY['n'] += 1


def ifade(s):
    """GitHub ifadesinin bu dosyada kullanilan alt kumesi -> Python (==, &&, ||, !, (), fromJSON, always())."""
    s = s.strip()
    assert s.startswith('${{') and s.endswith('}}'), s
    s = s[3:-2].strip()
    parca = re.split(r"('[^']*')", s)          # tirnak icini degistirme
    for i in range(0, len(parca), 2):
        p = parca[i].replace('&&', ' and ').replace('||', ' or ').replace('fromJSON', '_fj').replace('always()', 'True')
        p = re.sub(r'!(?!=)', ' not ', p)
        p = re.sub(r'\b(inputs|needs)\.([A-Za-z_.]+)', lambda m: f"_v['{m.group(1)}.{m.group(2)}']", p)
        parca[i] = p
    return ''.join(parca)


def deg(s, v):
    return eval(ifade(s), {'_fj': json.loads, '_v': v})


def adim(d, is_, ad=None, uses=None, son=False):
    st = d['jobs'][is_]['steps']
    x = [s for s in st if (ad and s.get('name') == ad) or (uses and s.get('uses', '').startswith(uses))]
    ok(x, f'adim yok: {is_} {ad or uses}')
    return x[-1] if son else x[0]


def kabuk(betik, cwd, env, td):
    b = Path(td) / f'adim_{SAY["n"]}.sh'; b.write_text(betik, encoding='utf-8', newline='\n')
    e = dict(os.environ); e.update(env)
    return subprocess.run([shutil.which('bash') or 'bash', '--noprofile', '--norc', '-eo', 'pipefail', str(b)], cwd=cwd, env=e, capture_output=True, text=True,
                          encoding='utf-8', errors='replace')


def sahte_bin(td):
    sb = Path(td) / 'bin'; sb.mkdir(exist_ok=True)
    ag = Path(td) / 'ag'; ag.mkdir(exist_ok=True)
    (ag / 'sitecustomize.py').write_text(
        "import socket\ndef _y(*a, **k):\n    raise AssertionError('gercek ag acilmaya calisildi')\n"
        "socket.socket.connect = _y\nsocket.socket.connect_ex = _y\nsocket.create_connection = _y\nsocket.getaddrinfo = _y\n", encoding='utf-8')
    def yaz(ad, govde):
        (sb / ad).write_text('#!/bin/bash\n' + govde + '\n', encoding='utf-8', newline='\n'); (sb / ad).chmod(0o755)
    yaz('python3', f'exec "{PY}" "$@"')
    yaz('curl', 'echo "curl $*" >> "$SAHTE_LOG"; for ((i=1;i<=$#;i++)); do if [ "${!i}" = -o ]; then j=$((i+1)); : > "${!j}"; fi; done')
    yaz('unzip', 'echo "unzip $*" >> "$SAHTE_LOG"')
    yaz('sudo', 'echo "sudo $*" >> "$SAHTE_LOG"')
    # rclone: cagriyi kaydeder; copy / copyto kaynagi sahte Drive'a (SAHTE_DRIVE/<hedef yol>) kopyalar
    yaz('rclone', 'echo "rclone $*" >> "$SAHTE_LOG"\n'
        'if [ "$1" = lsf ]; then D="$SAHTE_DRIVE/${2#gdrive:}"; [ -d "$D" ] && for x in "$D"/*/; do [ -d "$x" ] && printf "%s/\\n" "$(basename "$x")"; done; exit 0; fi\n'
        'if [ "$1" = copy ] || [ "$1" = copyto ]; then H="$SAHTE_DRIVE/${3#gdrive:}"\n'
        '  if [ "$1" = copy ]; then mkdir -p "$H"; cp -r "$2"/. "$H"/; else mkdir -p "$(dirname "$H")"; cp "$2" "$H"; fi; fi')
    return sb, ag


def plan_kos(d, kok, td, mod, c, sb, ag):
    st = [s for s in d['jobs']['plan']['steps'] if s.get('id') == 'p'][0]
    out = Path(td) / f'out_{mod}_{c}.txt'
    out.write_text('', encoding='utf-8')
    r = kabuk(st['run'], kok, {'MOD': mod, 'C': c, 'GITHUB_OUTPUT': out.as_posix(), 'GITHUB_RUN_ID': '123',
                               'PATH': f'{sb}{os.pathsep}{os.environ.get("PATH", "")}', 'PYTHONPATH': ag.as_posix()}, td)
    ok(r.returncode == 0, f'plan adimi FAIL ({mod} {c}): {r.stderr[-800:]}')
    o = dict(x.split('=', 1) for x in out.read_text(encoding='utf-8').splitlines() if '=' in x)
    return o


def kontrol(yml_txt, kod_txt):
    d = yaml.safe_load(yml_txt)
    with tempfile.TemporaryDirectory() as td:
        sb, ag = sahte_bin(td)
        kok = Path(td) / 'kok'; (kok / 'data/pod').mkdir(parents=True); (kok / 'scripts/galeri_yeni_altin').mkdir(parents=True)
        shutil.copy(POD, kok / 'data/pod/pod78_ids.csv')
        (kok / 'scripts/galeri_yeni_altin/kapi_a_olcum.py').write_text(kod_txt, encoding='utf-8')
        tum = [r['cift'] for r in csv.DictReader(open(POD, encoding='utf-8'))]
        # 1) plan: TUM78 = 156, ilk 6 kalibrasyon, her cift x hd 1/0, isim = burc adlari, MB 11x14 baski (olcu / tt yok = varsayilan)
        o = plan_kos(d, kok, td, 'tani', 'TUM78', sb, ag)
        t = json.loads(o.get('tani') or '[]')
        ok(len(t) == 156, f'TUM78 tani {len(t)} oge (beklenen 156)')
        ok([x['ad'] for x in t[:6]] == ['LEO_LEO_HD1', 'LEO_LEO_HD0', 'CANCER_LEO_HD1', 'CANCER_LEO_HD0', 'ARIES_ARIES_HD1', 'ARIES_ARIES_HD0'],
           f'ilk 6 kalibrasyon degil: {[x["ad"] for x in t[:6]]}')
        ok({(x['cift'], x['hd']) for x in t} == {(c, h) for c in tum for h in ('1', '0')}, 'TUM78 78 cift x hd 1/0 degil')
        ok(all(x['i1'] == x['cift'].split('_')[0] and x['i2'] == x['cift'].split('_')[1] for x in t), 'isimler burc adi degil')
        ok(all('olcu' not in x and 'tt' not in x for x in t), 'TUM78 ogesinde olcu / tt (MB 11x14 baski varsayilani bozulur)')
        ok(json.loads(o['matris']) == {'cift': ['YOK']}, f'tani TUM78 matris degisti: {o["matris"]}')
        ok(len(json.loads(plan_kos(d, kok, td, 'tani', 'tum78', sb, ag).get('tani') or '[]')) == 156, 'tum78 (GitHub == harf duyarsiz) 156 degil')
        for mod, c in (('tani', 'AQUARIUS_PISCES'), ('tani', 'CANCER_LIBRA'), ('uret', 'TUM78'), ('kart78', 'TUM78')):
            o2 = plan_kos(d, kok, td, mod, c, sb, ag)
            ok(o2.get('tani', '') == '', f'{mod} {c}: tani ciktisi bos olmali')
            if mod == 'uret':
                ok(len(json.loads(o2['matris'])['cift']) == 78, 'uret TUM78 matrisi degisti')
        ok(d['jobs']['plan']['outputs'].get('tani') == '${{ steps.p.outputs.tani }}', 'plan outputs.tani yok')
        # 2) tani matrisi: TUM78 -> plan; AQUARIUS_PISCES ve diger degerler c337167f ifadesi AYNEN
        tj = d['jobs']['tani']['strategy']
        vx = tj['matrix']['v']
        ok(vx.replace(' ', '') == ("${{ fromJSON(inputs.ciftler == 'TUM78' && needs.plan.outputs.tani || (" + ESKI_IC + ")) }}").replace(' ', ''),
           'tani matrisi ifadesi: eski kisim degisti ya da TUM78 dali yok')
        v = lambda c, tn='': deg(vx, {'inputs.ciftler': c, 'needs.plan.outputs.tani': tn})
        ok(v('TUM78', o['tani']) == t, 'TUM78 matrisi plan ciktisi degil')
        ok(v('AQUARIUS_PISCES') == json.loads(ESKI_AP), 'AQUARIUS_PISCES matrisi degisti')
        for c in ('CANCER_LIBRA', 'CANCER_LEO', 'TUM77'):
            ok(v(c) == json.loads(ESKI_VARS), f'{c}: eski varsayilan tani matrisi degisti')
        mp = tj.get('max-parallel', '')
        ok(isinstance(mp, str) and deg(mp, {'inputs.ciftler': 'TUM78', 'inputs.paralel': '6'}) == 6, 'TUM78 max-parallel = paralel degil')
        ok(deg(mp, {'inputs.ciftler': 'CANCER_LIBRA', 'inputs.paralel': '1'}) >= 4, 'eski tani matrisi sinirlandi (4 is ayni anda)')
        ok(tj.get('fail-fast') is False, 'fail-fast')
        # 3) ozet isi: TUM78'de dala push adimi ATLANIR; diger modlarda kosar
        dal = adim(d, 'ozet', ad='Dala (standart-499-ornek; gizlilik taramasi)')
        kos = lambda m, c: deg(dal.get('if', '${{ True }}'), {'inputs.mod': m, 'inputs.ciftler': c})
        ok(kos('tani', 'TUM78') is False, 'TUM78 tani: dala push adimi atlanmiyor')
        ok(kos('tani', 'CANCER_LIBRA') and kos('tani', 'AQUARIUS_PISCES') and kos('uret', 'TUM78') and kos('kart78', 'TUM78'), 'diger modlarda dala push kalkti')
        oz = adim(d, 'ozet', ad='TUM78 kapi a OZET.csv (log + Drive)')
        dl = [s for s in d['jobs']['ozet']['steps'] if s.get('uses', '').startswith('actions/download-artifact') and 'gya_tani_' in str(s.get('with'))]
        kd = [s for s in d['jobs']['ozet']['steps'] if s.get('uses', '').startswith('actions/checkout') and (s.get('with') or {}).get('path') == '_kod']
        ok(dl and kd, 'TUM78 ozet: artifact indirme / _kod checkout yok')
        ok(dl[0].get('continue-on-error') is True, 'TUM78 artifact indirme: continue-on-error yok (hic artifact yoksa ozet atlanir)')
        for s in (oz, dl[0], kd[0]):
            ok('always()' in s.get('if', '') and deg(s['if'], {'inputs.mod': 'tani', 'inputs.ciftler': 'TUM78'}) is True
               and deg(s['if'], {'inputs.mod': 'tani', 'inputs.ciftler': 'CANCER_LIBRA'}) is False, f'TUM78 ozet adimi kosulu: {s.get("if")}')
        ok('always()' in d['jobs']['ozet']['if'] and 'tani' in d['jobs']['ozet']['needs'], 'ozet isi always / needs tani degil')
        # 4) tani adimi (gercek kabuk, sahte motor): isi + GOZ yalniz TUM78 hd=1 a FAIL, yalniz Drive; eski modda eskisi gibi _o/dal
        ua = adim(d, 'tani', ad='Uret + kapi + tani (yalniz olcu)')
        tum_ifade = ua['env']['TUM']
        (Path(td) / 'vpy.py').write_text(
            "import json, os, sys\nb = os.path.basename(sys.argv[1]); a = sys.argv[2:]\n"
            "if b == 'siparis_uret.py': sys.exit(0)\n"
            "if b == 'siparis_kapi.py':\n"
            "    if os.environ['SAHTE_A'] == 'COKUS': print('Traceback: sahte kapi cokusu', file=sys.stderr); sys.exit(1)\n"
            "    j = a[a.index('--json') + 1]; p = os.environ['SAHTE_A'] == 'PASS'\n"
            "    json.dump({'a': {'ana_ort': 0.4 if p else 0.51, 'ana_p999': 3, 'dis_ort': 0.1, 'dis_p999': 2, 'kume_px': 0, 'kume_esik': 10, 'PASS': p}}, open(j, 'w'))\n"
            "    sys.exit(0 if p else 1)\n"
            "if b == 'noname_tani.py':\n"
            "    json.dump({'ana_ort': 0.5}, open(a[a.index('--json') + 1], 'w'))\n"
            "    if '--isi' in a: open(a[a.index('--isi') + 1], 'w').write('x')\n"
            "    if '--onizle' in a: o = a[a.index('--onizle') + 1]; open(o + '_SEMBOL_1E1.jpg', 'w').write('x'); open(o + '_TAM.jpg', 'w').write('x')\n"
            "    sys.exit(0)\nsys.exit(9)\n", encoding='utf-8')
        (sb / 'vpy').write_text(f'#!/bin/bash\nexec "{PY}" "{(Path(td) / "vpy.py").as_posix()}" "$@"\n', encoding='utf-8', newline='\n'); (sb / 'vpy').chmod(0o755)
        betik = ua['run'].replace('/home/claude/blender/venv/bin/python', (sb / 'vpy').as_posix())
        ok(betik != ua['run'] and '/home/claude/blender/venv' not in betik, 'tani adimi motor yolu degisti')
        shutil.copytree(KOK / 'scripts/galeri_yeni_altin', kok / 'scripts/galeri_yeni_altin', dirs_exist_ok=True)
        (kok / 'scripts/galeri_yeni_altin/kapi_a_olcum.py').write_text(kod_txt, encoding='utf-8')
        for durum, c, hd, a, bek_gorsel, bek_dal in (('TUM78 hd1 FAIL', 'TUM78', '1', 'FAIL', True, False), ('TUM78 hd1 PASS', 'TUM78', '1', 'PASS', False, False),
                                                    ('TUM78 hd0 FAIL', 'TUM78', '0', 'FAIL', False, False), ('eski CL_HD1 PASS', 'CANCER_LIBRA', '1', 'PASS', False, True)):
            iw = Path(td) / f'is_{SAY["n"]}'; shutil.copytree(kok, iw)
            drv = Path(td) / f'drive_{SAY["n"]}'; lg = Path(td) / f'log_{SAY["n"]}.txt'
            vad = 'LEO_LEO_HD' + hd if c == 'TUM78' else 'CL_HD1'
            env = {'CIFT': 'LEO_LEO', 'VAD': vad, 'HALKA_DUZELT': hd, 'I1': 'LEO', 'I2': 'LEO', 'TUM': '1' if deg(tum_ifade, {'inputs.ciftler': c}) == '1' else '0',
                   'GITHUB_RUN_ID': '77', 'GITHUB_RUN_ATTEMPT': '1', 'SAHTE_A': a, 'SAHTE_DRIVE': drv.as_posix(), 'SAHTE_LOG': lg.as_posix(),
                   'PATH': f'{sb}{os.pathsep}{os.environ.get("PATH", "")}', 'PYTHONPATH': ag.as_posix()}
            r = kabuk(betik, iw, env, td)
            ok(r.returncode == 0, f'{durum}: tani adimi cikis {r.returncode}: {r.stdout[-400:]} {r.stderr[-600:]}')
            hedef = drv / 'OFIS/GALERI_YENI_ALTIN/NONAME_TANI/77_1'
            gd = sorted(p.name for p in hedef.glob('*')) if hedef.exists() else []
            gor = [g for g in gd if g.startswith(('ISI_', 'GOZ_'))]
            ok(len(gor) == (3 if (bek_gorsel or bek_dal) else 0), f'{durum}: Drive gorsel {gor}')
            ok(f'KAPI_{vad}.json' in gd and f'TANI_{vad}.json' in gd, f'{durum}: Drive KAPI / TANI json yok: {gd}')
            dal_gor = [p.name for p in (iw / '_o/dal').glob('*') if p.name.startswith(('ISI_', 'GOZ_'))]
            ok(bool(dal_gor) == bek_dal, f'{durum}: _o/dal (artifact -> ozet / dal) gorsel {dal_gor}')
        # 4b) KAPI json yazilmadan cokus (inceleme bulgu 1): adim DUR (cikis != 0, ::error::, log sonu), TANI yine Drive'da
        iw = Path(td) / 'is_cokus'; shutil.copytree(kok, iw); drv = Path(td) / 'drive_cokus'; lg = Path(td) / 'log_cokus.txt'
        env = {'CIFT': 'LEO_LEO', 'VAD': 'LEO_LEO_HD1', 'HALKA_DUZELT': '1', 'I1': 'LEO', 'I2': 'LEO', 'TUM': '1', 'GITHUB_RUN_ID': '77', 'GITHUB_RUN_ATTEMPT': '1',
               'SAHTE_A': 'COKUS', 'SAHTE_DRIVE': drv.as_posix(), 'SAHTE_LOG': lg.as_posix(), 'PATH': f'{sb}{os.pathsep}{os.environ.get("PATH", "")}', 'PYTHONPATH': ag.as_posix()}
        r = kabuk(betik, iw, env, td)
        ok(r.returncode != 0 and '::error::KAPI json yazilmadi' in r.stdout and 'sahte kapi cokusu' in r.stdout, f'cokus: DUR / log sonu yok: {r.returncode} {r.stdout[-300:]}')
        ok((drv / 'OFIS/GALERI_YENI_ALTIN/NONAME_TANI/77_1/TANI_LEO_LEO_HD1.json').exists(), 'cokus: TANI Drive\'a gitmedi')
        # 5) ozet adimi (gercek kabuk, sahte curl / rclone): tum satirlar log'a, eksik "yok", Drive yolu
        dz = Path(td) / 'oz'; (dz / '_t').mkdir(parents=True); shutil.copytree(kok, dz / '_kod')
        for x in t[:5]:
            pas = x['ad'] != 'LEO_LEO_HD1'
            json.dump({'a': {'ana_ort': 0.514 if not pas else 0.3, 'ana_p999': 4, 'dis_ort': 0.2, 'dis_p999': 3, 'kume_px': 1, 'kume_esik': 9, 'PASS': pas,
                             'kalinlik': 41.5, 'ham_ana_ort': 2.1, 'ham_dis_ort': 1.2}},
                      open(dz / '_t' / f"KAPI_{x['ad']}.json", 'w'))
            json.dump({'ana_ort': 0.5, 'bolge': {k: {'piksel_orani': w, 'db_ort': db, 'toplam_pay': p} for k, w, db, p in
                                                 (('sembol', 0.25, 0.4, 0.2), ('kenar', 0.25, 0.6, 0.3), ('zemin', 0.5, 0.5, 0.5))}},
                      open(dz / '_t' / f"TANI_{x['ad']}.json", 'w'))
        json.dump({'a': {'ana_ort': 0.2, 'PASS': True}}, open(dz / '_t' / f"KAPI_{t[5]['ad']}.json", 'w'))      # TANI yok -> kismi
        drv = Path(td) / 'drive_oz'; lg = Path(td) / 'log_oz.txt'
        env = {'TANI': o['tani'], 'RCLONE_CONF_B64': '', 'GOOGLE_CLIENT_SECRET': '', 'GITHUB_RUN_ID': '88', 'GITHUB_RUN_ATTEMPT': '2', 'HOME': (Path(td) / 'ev').as_posix(),
               'SAHTE_DRIVE': drv.as_posix(), 'SAHTE_LOG': lg.as_posix(), 'PATH': f'{sb}{os.pathsep}{os.environ.get("PATH", "")}', 'PYTHONPATH': ag.as_posix()}
        r = kabuk(oz['run'], dz, env, td)
        ok(r.returncode == 0, f'ozet adimi cikis {r.returncode}: {r.stderr[-600:]}')
        blok = r.stdout.split('OZET_CSV_BAS\n', 1)[-1].split('OZET_CSV_SON', 1)[0].strip().splitlines()
        ok(len(blok) == 157, f'log: OZET.csv {len(blok)} satir (beklenen 1 + 156)')
        rows = list(csv.DictReader(blok))
        ok([x['cift'] + '_HD' + x['hd'] for x in rows] == [x['ad'] for x in t], 'OZET satir sirasi plan sirasi degil')
        r0 = rows[0]
        ok(r0['a_PASS'] == 'FAIL' and r0['ana_ort'] == '0.514' and r0['durum'] == 'tam', f'LEO_LEO_HD1 satiri: {r0}')
        ok(r0['sembol_pay_yuzde'] == '20.0' and r0['zemin_pay_yuzde'] == '50.0' and r0['sembol_kenar_db'] == '0.5', f'pay / sembol_kenar_db: {r0}')
        ok(rows[1]['a_PASS'] == 'PASS', 'PASS satiri')
        ok(r0['kalinlik'] == '41.5' and r0['ham_ana_ort'] == '2.1' and r0['ham_dis_ort'] == '1.2' and r0['tani_fark'] == '-0.014', f'kalinlik / ham / tani_fark: {r0}')
        ok('Drive klasor sayisi: 1' in r.stdout and '::warning::' not in r.stdout, f'Drive klasor sayaci: {r.stdout[-300:]}')
        ok(rows[5]['durum'] == 'kismi' and rows[5]['zemin_db'] == 'yok' and rows[5]['ana_ort'] == '0.2', f'kismi satir: {rows[5]}')
        ok(all(x['durum'] == 'yok' and x['ana_ort'] == 'yok' and x['a_PASS'] == 'yok' for x in rows[6:]), 'eksik ogeler "yok" degil')
        ok('olcum eksik, 5/156' in r.stdout, 'olcum eksik sayaci')
        ok((drv / 'OFIS/GALERI_YENI_ALTIN/NONAME_TANI/88_2/OZET.csv').exists(), f'Drive OZET.csv yolu: {lg.read_text() if lg.exists() else ""}')
        ok('standart-499-ornek' not in (lg.read_text() if lg.exists() else ''), 'ozet adimi dala yaziyor')
        r = kabuk(oz['run'], dz, dict(env, TANI=''), td)
        ok(r.returncode != 0 and 'plan tani ciktisi bos' in r.stdout, 'bos TANI: ozet DUR vermedi')


def main():
    yml, kod = YML.read_text(encoding='utf-8'), KOD.read_text(encoding='utf-8')
    kontrol(yml, kod)
    print(f'PASS bilinen PASS (gercek yml + kapi_a_olcum.py): {SAY["n"]} kontrol')
    MUT = [
        ('kalibrasyon sirasi', None, ("KALIBRASYON = ('LEO_LEO', 'CANCER_LEO', 'ARIES_ARIES')", "KALIBRASYON = ('CANCER_LEO', 'LEO_LEO', 'ARIES_ARIES')")),
        ('yalniz hd=1', None, ("for hd in ('1', '0'):", "for hd in ('1',):")),
        ('gorsel hd0 da', None, ("return '1' if hd == '1' and", "return '1' if hd in '01' and")),
        ('eksik satir atlaniyor', None, ("S = [satir(o, dizin) for o in plan_v]", "S = [x for x in (satir(o, dizin) for o in plan_v) if x['durum'] != 'yok']")),
        ('pay yuzde degil', None, ("round(100 * x['toplam_pay'], 2)", "round(x['toplam_pay'], 2)")),
        ('AP matrisi', ('"olcu":"8x10","tt":"dijital"}]\' || \'[{"ad":"CL_HD1"', '"olcu":"8x10","tt":"baski"}]\' || \'[{"ad":"CL_HD1"'), None),
        ('eski varsayilan', ('{"ad":"CANCER_LEO_HD1","cift":"CANCER_LEO","i1":"CANCER","i2":"LEO","hd":"1"}]\')) }}',
                             '{"ad":"CANCER_LEO_HD1","cift":"CANCER_LEO","i1":"CANCER","i2":"LEO","hd":"0"}]\')) }}'), None),
        ('dala push TUM78', ("        if: ${{ !(inputs.mod == 'tani' && inputs.ciftler == 'TUM78') }}\n", ''), None),
        ('max-parallel', ("max-parallel: ${{ inputs.ciftler == 'TUM78' && fromJSON(inputs.paralel) || 20 }}", "max-parallel: 20"), None),
        ('gorsel _o/dal', ('EK=(--isi "_o/gorsel/ISI_${VAD}.png" --onizle "_o/gorsel/GOZ_${VAD}")', 'EK=(--isi "_o/dal/ISI_${VAD}.png" --onizle "_o/dal/GOZ_${VAD}")'), None),
        ('ozet always yok', ("        if: ${{ always() && inputs.mod == 'tani' && inputs.ciftler == 'TUM78' }}\n        env:\n          TANI:",
                             "        if: ${{ inputs.mod == 'tani' && inputs.ciftler == 'TUM78' }}\n        env:\n          TANI:"), None),
        ('artifact indirme continue-on-error yok', ("        continue-on-error: true\n        with:\n          pattern: gya_tani_*", "        with:\n          pattern: gya_tani_*"), None),
        ('KAPI cokusu Drive once degil', ('            rclone copy _o/dal "gdrive:OFIS/GALERI_YENI_ALTIN/NONAME_TANI/${GITHUB_RUN_ID}_${GITHUB_RUN_ATTEMPT}" -q\n            if [ -n',
                                          '            if [ -n'), None),
        ('KAPI cokusu DUR yok', ('            if [ ! -s "_o/dal/KAPI_${VAD}.json" ]; then tail -15 /tmp/kapi.log; echo "::error::KAPI json yazilmadi (siparis_kapi cikis $KRC)"; exit 1; fi\n', ''), None),
        ('ham alanlar yok', None, ("'kume_esik', 'kalinlik', 'ham_ana_ort', 'ham_dis_ort'):", "'kume_esik'):")),
        ('Drive yolu', ('copyto _t/OZET.csv "gdrive:OFIS/GALERI_YENI_ALTIN/NONAME_TANI/${GITHUB_RUN_ID}_${GITHUB_RUN_ATTEMPT}/OZET.csv"',
                        'copyto _t/OZET.csv "gdrive:OFIS/GALERI_YENI_ALTIN/NONAME_TANI/OZET.csv"'), None),
    ]
    yakalanan = 0
    for ad, ym, km in MUT:
        y2, k2 = yml, kod
        if ym:
            assert y2.count(ym[0]) == 1, f'mutasyon deseni yok / tekrar: {ad}'
            y2 = y2.replace(ym[0], ym[1])
        if km:
            assert k2.count(km[0]) == 1, f'mutasyon deseni yok / tekrar: {ad}'
            k2 = k2.replace(km[0], km[1])
        SAY['n'] = 0
        try:
            kontrol(y2, k2)
        except AssertionError as e:
            yakalanan += 1; print(f'PASS mutasyon yakalandi: {ad}: {str(e)[:120]}')
        else:
            print(f'FAIL mutasyon YAKALANMADI: {ad}')
    if yakalanan != len(MUT):
        print(f'test_kapi_a_olcum: FAIL ({len(MUT) - yakalanan} mutasyon yakalanmadi)'); return 1
    print(f'test_kapi_a_olcum: 0 FAIL ({len(MUT)} mutasyon yakalandi)')
    return 0


if __name__ == '__main__':
    sys.exit(main())
