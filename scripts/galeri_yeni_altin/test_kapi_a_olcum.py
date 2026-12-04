"""galeri-yeni-altin.yml mod=tani ciftler=TUM78 (kapi a olcumu, Serdar 4 Ara "hazirla"; KARARLAR_20261204_173 / _177) testi.
Bilinen PASS: gercek yml + kapi_a_olcum.py. Bilinen FAIL (mutasyon): ayni kontroller bozulmus kopyalarda FAIL vermeli.
Kontroller: plan adimi (gercek kabuk + python3, sahte girdi) TUM78 = 156 oge, ilk 6 kalibrasyon; AQUARIUS_PISCES ve eski varsayilan matris
DEGISMEDI (c337167f ifadesi); max-parallel; TUM78'de dala push adimi atlanir; tani adimi (gercek kabuk, sahte motor / rclone) isi + GOZ
yalniz hd=1 a FAIL'de ve yalniz Drive'a; ozet adimi (gercek kabuk, sahte curl / rclone) tum satirlar log'a, eksik = "yok", Drive yolu.
4 Ara Kapi-A-3A: KAPI_A log satiri kesilmez (jpeg_a / kod_* dahil tam JSON); kusur denemesi (kapi_a_kusur.py) YALNIZ TUM78 + hd=1 +
LEO_LEO / CANCER_LEO / ARIES_ARIES'te kosar, KUSUR json + isi haritasi Drive'a (isi _o/dal'a degil); cokerse is FAIL; ANA_KOPYA_SHA256 log'a;
ozet yeni sutunlari (kaynak, kod_*, jpeg_*, tani_fark_jpeg) ve KUSUR_OZET.csv (log + Drive).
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
            "open(os.environ['SAHTE_LOG'], 'a').write('vpy ' + b + ' ' + ' '.join(a) + '\\n')\n"
            "if b == 'siparis_uret.py': sys.exit(0)\n"
            "if b == '-c':   # PNG yazim suresi satiri: ayni ayar (compress_level=1) ve log adi denetlenir, sonra sahte sure\n"
            "    k = a[0]; ok = 'compress_level=1' in k and \"'KAPI_A_PNG_YAZIM'\" in k and a[1].endswith('_7200x10800_REF.png')\n"
            "    print('KAPI_A_PNG_YAZIM', a[2], '0.1 sn') if ok else None; sys.exit(0 if ok else 4)\n"
            "if b == 'kapi_a_kusur.py':\n"
            "    if os.environ.get('SAHTE_KUSUR') == 'COKUS': sys.exit(3)\n"
            "    json.dump({'cift': 'LEO_LEO', 'kusurlar': {'leke': {'beklenen': {'ana_ort': 0.3}, 'eski': {'ana_ort': 0.6, 'PASS': False}, 'yeni': {'ana_ort': 0.3, 'PASS': False}}}},"
            " open(a[a.index('--json') + 1], 'w'))\n"
            "    open(a[a.index('--isi') + 1] + '_leke.png', 'w').write('x'); sys.exit(0)\n"
            "if b == 'siparis_kapi.py':\n"
            "    if os.environ['SAHTE_A'] == 'COKUS': print('Traceback: sahte kapi cokusu', file=sys.stderr); sys.exit(1)\n"
            "    j = a[a.index('--json') + 1]; p = os.environ['SAHTE_A'] == 'PASS'\n"
            "    json.dump({'a': {'ana_ort': 0.4 if p else 0.51, 'ana_p999': 3, 'dis_ort': 0.1, 'dis_p999': 2, 'kume_px': 0, 'kume_esik': 10, 'PASS': p,"
            " 'kaynak': 'png', 'kod_karo_max': 0.7, 'jpeg_a': {'ana_ort': 0.514, 'not': 'x' * 400, 'PASS': False}, 'SON_ALAN': 'kesilmedi'}}, open(j, 'w'))\n"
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
        for durum, c, hd, a, bek_gorsel, bek_dal, cf in (('TUM78 hd1 FAIL', 'TUM78', '1', 'FAIL', True, False, 'LEO_LEO'),
                                                        ('TUM78 hd1 PASS', 'TUM78', '1', 'PASS', False, False, 'LEO_LEO'),
                                                        ('TUM78 hd1 PASS CANCER_LEO', 'TUM78', '1', 'PASS', False, False, 'CANCER_LEO'),
                                                        ('TUM78 hd1 PASS ARIES_ARIES', 'TUM78', '1', 'PASS', False, False, 'ARIES_ARIES'),
                                                        ('TUM78 hd1 PASS AQUARIUS_PISCES (kusur yok)', 'TUM78', '1', 'PASS', False, False, 'AQUARIUS_PISCES'),
                                                        ('TUM78 hd0 FAIL', 'TUM78', '0', 'FAIL', False, False, 'LEO_LEO'),
                                                        ('eski CL_HD1 PASS', 'CANCER_LIBRA', '1', 'PASS', False, True, 'LEO_LEO')):
            iw = Path(td) / f'is_{SAY["n"]}'; shutil.copytree(kok, iw)
            drv = Path(td) / f'drive_{SAY["n"]}'; lg = Path(td) / f'log_{SAY["n"]}.txt'
            vad = f'{cf}_HD' + hd if c == 'TUM78' else 'CL_HD1'
            env = {'CIFT': cf, 'VAD': vad, 'HALKA_DUZELT': hd, 'I1': cf.split('_')[0], 'I2': cf.split('_')[1], 'TUM': '1' if deg(tum_ifade, {'inputs.ciftler': c}) == '1' else '0',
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
            sl = lg.read_text(encoding='utf-8') if lg.exists() else ''
            bek_k = c == 'TUM78' and hd == '1' and cf in ('LEO_LEO', 'CANCER_LEO', 'ARIES_ARIES')
            ok(('vpy kapi_a_kusur.py' in sl) == bek_k, f'{durum}: kusur denemesi kosusu {"bekleniyordu" if bek_k else "beklenmiyordu"}')
            ok((f'KUSUR_{vad}.json' in gd) == bek_k and (f'KUSUR_ISI_{vad}_leke.png' in gd) == bek_k, f'{durum}: Drive KUSUR json / isi {gd}')
            ok(not any(p.name.startswith('KUSUR_ISI_') for p in (iw / '_o/dal').glob('*')), f'{durum}: KUSUR isi haritasi _o/dal (artifact) icinde')
            if bek_k:
                ok(f'--kapi _o/dal/KAPI_{vad}.json --tani _o/dal/TANI_{vad}.json' in sl, f'{durum}: kusur girdileri {sl[-300:]}')
            if c == 'TUM78':
                kl = [x for x in r.stdout.splitlines() if x.startswith('KAPI_A ')]
                try:
                    tam = bool(kl) and json.loads(kl[0][7:]).get('SON_ALAN') == 'kesilmedi'
                except ValueError:
                    tam = False
                ok(tam, f'{durum}: KAPI_A log satiri kesik / yok: {kl[:1]}')
                ok(f'ANA_KOPYA_SHA256 {vad}' in r.stdout, f'{durum}: ANA_KOPYA_SHA256 log satiri yok')
                png = hd == '1'
                ok((f'KAPI_A_PNG_YAZIM {vad} 0.1 sn' in r.stdout) == png and (f'KAPI_A_PNG_LOG {vad}' in r.stdout) == png
                   and (f'KAPI_A_PNG {vad}' in r.stdout) == png and 'olculemedi' not in r.stdout, f'{durum}: KAPI_A_PNG satirlari: {r.stdout[-500:]}')
        # 4c) kusur denemesi cokerse is FAIL (KUSUR yine Drive'a denenir)
        iw = Path(td) / 'is_kcokus'; shutil.copytree(kok, iw); drv = Path(td) / 'drive_kcokus'; lg = Path(td) / 'log_kcokus.txt'
        env = {'CIFT': 'LEO_LEO', 'VAD': 'LEO_LEO_HD1', 'HALKA_DUZELT': '1', 'I1': 'LEO', 'I2': 'LEO', 'TUM': '1', 'GITHUB_RUN_ID': '77', 'GITHUB_RUN_ATTEMPT': '1',
               'SAHTE_A': 'PASS', 'SAHTE_KUSUR': 'COKUS', 'SAHTE_DRIVE': drv.as_posix(), 'SAHTE_LOG': lg.as_posix(), 'PATH': f'{sb}{os.pathsep}{os.environ.get("PATH", "")}',
               'PYTHONPATH': ag.as_posix()}
        r = kabuk(betik, iw, env, td)
        ok(r.returncode != 0 and '::error::kusur denemesi cokti' in r.stdout, f'kusur cokusu: is FAIL degil: {r.returncode} {r.stdout[-300:]}')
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
                             'kalinlik': 41.5, 'ham_ana_ort': 2.1, 'ham_dis_ort': 1.2,
                             **({'kaynak': 'png', 'a_png_PASS': True, 'kod_karo_max': 0.81, 'kod_ana_p999': 7, 'kod_p999': 6, 'kod_kume_px': 4,
                                 'bilgi_kod_ort_R': 0.339, 'bilgi_kod_ort_G': -0.003, 'bilgi_kod_ort_B': 0.02, 'kod_PASS': False, 'jpeg_a': {'ana_ort': 0.49, 'ana_p999': 9, 'dis_ort': 0.45, 'dis_p999': 8, 'kume_px': 2, 'PASS': True},
                                 'sure_sn': {'toplam': 21.5}} if x['ad'] == 'LEO_LEO_HD0' else {})}},
                      open(dz / '_t' / f"KAPI_{x['ad']}.json", 'w'))
            json.dump({'ana_ort': 0.5, 'bolge': {k: {'piksel_orani': w, 'db_ort': db, 'toplam_pay': p} for k, w, db, p in
                                                 (('sembol', 0.25, 0.4, 0.2), ('kenar', 0.25, 0.6, 0.3), ('zemin', 0.5, 0.5, 0.5))}},
                      open(dz / '_t' / f"TANI_{x['ad']}.json", 'w'))
        json.dump({'a': {'ana_ort': 0.2, 'PASS': True}}, open(dz / '_t' / f"KAPI_{t[5]['ad']}.json", 'w'))      # TANI yok -> kismi
        json.dump({'cift': 'LEO_LEO', 'kusurlar': {'leke': {'beklenen': {'ana_ort': 0.31}, 'eski': {'ana_ort': 0.62, 'kume_px': 900, 'PASS': False},
                                                            'yeni': {'ana_ort': 0.33, 'a_png_PASS': False, 'kume_px': 900, 'kume_esik': 800, 'kod_karo_max': 0.77,
                                                                     'kod_ana_p999': 8, 'kod_p999': 5, 'kod_kume_px': 0, 'kod_PASS': True, 'PASS': False,
                                                                     'bilgi_kod_ort_R': 0.34, 'bilgi_kod_ort_G': 0.03, 'bilgi_kod_ort_B': -0.02}}}},
                  open(dz / '_t' / 'KUSUR_LEO_LEO_HD1.json', 'w'))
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
        ok(r0['kaynak'] == 'yok' and r0['kod_PASS'] == 'yok' and r0['jpeg_ana_ort'] == 'yok' and r0['tani_fark_jpeg'] == 'yok', f'yeni alan yok -> "yok": {r0}')
        r1 = rows[1]
        ok(r1['kaynak'] == 'png' and r1['a_png_PASS'] == 'PASS' and r1['kod_karo_max'] == '0.81' and r1['kod_ana_p999'] == '7'
           and r1['kod_p999'] == '6' and r1['kod_kume_px'] == '4' and r1['kod_PASS'] == 'FAIL', f'kodlayici sutunlari: {r1}')
        ok(r1['bilgi_kod_ort_R'] == '0.339' and r1['bilgi_kod_ort_G'] == '-0.003' and r1['bilgi_kod_ort_B'] == '0.02' and r0['bilgi_kod_ort_R'] == 'yok'
           and 'kod_ort_R' not in r1, f'bilgi sutunlari: {r1}')
        ok(r1['jpeg_ana_ort'] == '0.49' and r1['jpeg_ana_p999'] == '9' and r1['jpeg_dis_ort'] == '0.45' and r1['jpeg_dis_p999'] == '8' and r1['jpeg_kume_px'] == '2'
           and r1['jpeg_a_PASS'] == 'PASS' and r1['kapi_a_sure_sn'] == '21.5', f'jpeg_a sutunlari: {r1}')
        ok(r1['tani_fark'] == '0.2' and r1['tani_fark_jpeg'] == '0.01', f'tani_fark (PNG) / tani_fark_jpeg (JPEG): {r1}')
        kb = r.stdout.split('KUSUR_CSV_BAS\n', 1)[-1].split('KUSUR_CSV_SON', 1)[0].strip().splitlines() if 'KUSUR_CSV_BAS' in r.stdout else []
        kr = list(csv.DictReader(kb))
        ok(len(kr) == 1 and kr[0]['kusur'] == 'leke' and kr[0]['eski'] == 'FAIL' and kr[0]['yeni'] == 'FAIL' and kr[0]['yeni_kapi_a'] == 'FAIL'
           and kr[0]['eski_ana_ort'] == '0.62' and kr[0]['yeni_kume_px'] == '900' and kr[0]['kume_esik'] == '800'
           and kr[0]['kod_karo_max'] == '0.77' and kr[0]['kod_ana_p999'] == '8' and kr[0]['bilgi_kod_ort_R'] == '0.34', f'KUSUR_OZET log: {kr}')
        ok((drv / 'OFIS/GALERI_YENI_ALTIN/NONAME_TANI/88_2/KUSUR_OZET.csv').exists(), 'Drive KUSUR_OZET.csv yok')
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
        ('KAPI_A log kesik', ("print('KAPI_A', json.dumps(k.get('a'), default=str))\" \"_o/dal/KAPI_${VAD}.json\"\n            # 4 Ara",
                             "print('KAPI_A', json.dumps(k.get('a'), default=str)[:400])\" \"_o/dal/KAPI_${VAD}.json\"\n            # 4 Ara"), None),
        ('kusur ciftinden biri eksik', ('LEO_LEO_HD1|CANCER_LEO_HD1|ARIES_ARIES_HD1)', 'LEO_LEO_HD1|CANCER_LEO_HD1)'), None),
        ('kusur tum ciftlerde', ('LEO_LEO_HD1|CANCER_LEO_HD1|ARIES_ARIES_HD1)', '*_HD1)'), None),
        ('kusur cokusu yutuluyor', ('            [ "$KUS" = 0 ] || exit 1\n', ''), None),
        ('kusur isi _o/dal', ('--isi "_o/gorsel/KUSUR_ISI_${VAD}"', '--isi "_o/dal/KUSUR_ISI_${VAD}"'), None),
        ('kod sutunlari bos', None, ("        for s in ('kaynak', 'sebep', 'kod_karo_max', 'kod_ana_p999', 'kod_p999', 'kod_kume_px', 'bilgi_kod_ort_R', 'bilgi_kod_ort_G', 'bilgi_kod_ort_B'):",
                                     "        for s in ('kaynak', 'sebep'):")),
        ('bilgi sutunlari bos', None, ("'kod_kume_px', 'bilgi_kod_ort_R', 'bilgi_kod_ort_G', 'bilgi_kod_ort_B'):", "'kod_kume_px'):")),
        ('kusur karo sutunu yok', None, ("kod_karo_max=y.get('kod_karo_max', 'yok')", "kod_karo_max='yok'")),
        ('kusur ana_p999 sutunu yok', None, ("kod_ana_p999=y.get('kod_ana_p999', 'yok')", "kod_ana_p999='yok'")),
        ('PNG yazim ayari farkli', ("a.save('/tmp/_png_sure.png', compress_level=1)", "a.save('/tmp/_png_sure.png', compress_level=6)"), None),
        ('PNG yazim satiri yok', ("print('KAPI_A_PNG_YAZIM', sys.argv[2]", "print('KAPI_A_PNG_SURE', sys.argv[2]"), None),
        ('tani_fark_jpeg eski ana_ort', None, ("r['tani_fark_jpeg'] = round(float(r['tani_ana_ort']) - float(r['jpeg_ana_ort']), 4)",
                                              "r['tani_fark_jpeg'] = round(float(r['tani_ana_ort']) - float(r['ana_ort']), 4)")),
        ('KUSUR ozeti yok', None, ("    kusur_ozet(dizin, os.path.join(os.path.dirname(csv_yol) or '.', 'KUSUR_OZET.csv'))\n", "")),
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
