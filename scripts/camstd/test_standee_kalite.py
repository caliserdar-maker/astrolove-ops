#!/usr/bin/env python3
"""Standee Q kapilari: 12 temiz siparis yolu ornegi (bilinen PASS) + 10 gercekci bozulma (bilinen FAIL), olcum_q.py ile
(tek katman: standee_varlik; Drive yok) ve kontrol modu (S4: onayli O1_v18 ile renk + bozulmalar). Ag kapali.
Kullanim: MOTOR_KOK=<motor_gpt> python3 test_standee_kalite.py"""
import json, os, runpy, shutil, socket, sys, tempfile
socket.socket = lambda *a, **k: (_ for _ in ()).throw(RuntimeError('ag kapali'))   # test agi kapali (CLAUDE.md TEST AGI)
HERE = os.path.dirname(os.path.abspath(__file__)); KOK = os.path.abspath(os.path.join(HERE, '..', '..'))
MOT = os.environ.get('MOTOR_KOK') or sys.exit('MOTOR_KOK gerekli')
V = os.path.join(KOK, 'standee_varlik'); SONUC = []


def k(ad, kosul, ek=''):
    SONUC.append(bool(kosul)); print(('PASS ' if kosul else 'FAIL ') + ad + (f'  {ek}' if ek else ''), flush=True)


def calis(betik, argv):
    eski = sys.argv; sys.argv = [betik] + argv
    try:
        runpy.run_path(os.path.join(HERE, betik), run_name='__main__'); return 0
    except SystemExit as e:
        return e.code if isinstance(e.code, int) else 1
    finally:
        sys.argv = eski


out = tempfile.mkdtemp()
rc = calis('olcum_q.py', ['--motor', MOT, '--tek-katman', V, '--out', out])
r = json.load(open(os.path.join(out, 'OLCUM_Q.json'), encoding='utf-8'))
k('olcum_q: 12/12 temiz ornek tum kapilardan gecer (bilinen PASS)', rc == 0 and r['temiz_pass'] == 12 == r['ornek'], str(r['temiz_pass']))
k('olcum_q: her bozulma 12/12 ornekte yakalanir (bilinen FAIL)', all(v == 12 for v in r['tespit'].values()) and len(r['tespit']) == 10, json.dumps(r['tespit']))
oz = r['ozet']; E = r['esik']
k('pay: Q2 temiz en cok < esik < kenar bozulmalarinin en azi', oz['Q2_kenar']['temiz'][1] < E['Q2_kenar'] < min(oz['Q2_kenar'][t][0] for t in ['blur0.7', 'blur1.0', 'pixel2', 'bilin2']),
  json.dumps({t: oz['Q2_kenar'][t] for t in ['temiz', 'blur0.7']}))
k('pay: Q3 doku bozulmalarinin en cogu < esik < temiz en az', max(oz['Q3_doku'][t][1] for t in ['duz', 'ic_bulanik1.5', 'ic_bulanik3']) < E['Q3_doku'] < oz['Q3_doku']['temiz'][0],
  json.dumps({t: oz['Q3_doku'][t] for t in ['temiz', 'ic_bulanik1.5']}))
k('pay: Q4 temiz en cok < esik < pixel2 en az', oz['Q4_blok']['temiz'][1] < E['Q4_blok'] < oz['Q4_blok']['pixel2'][0], json.dumps(oz['Q4_blok']['pixel2']))
k('pay: Q1 temiz en cok < esik', oz['Q1_dE']['temiz'][1] < E['Q1_dE'], str(oz['Q1_dE']['temiz']))
print('OZET ' + json.dumps(dict(esik=E, ozet=oz, ortam=r.get('ortam')), ensure_ascii=False), flush=True)  # CI'da uretim ortami rakamlari

# kontrol modu (S4): CANCER_LIBRA katmani adiyla
T = tempfile.mkdtemp(); KAT = os.path.join(T, 'CANCER_LIBRA'); shutil.copytree(V, KAT); out2 = tempfile.mkdtemp()
rc = calis('standee_kisisel.py', ['--motor', MOT, '--katman', KAT, '--pilot', V, '--kontrol', os.path.join(V, 'O1_v18_poster.png'), '--out', out2])
kr = json.load(open(os.path.join(out2, 'KONTROL.json'), encoding='utf-8'))
k('kontrol: motor yolu Q kapilarindan ve onayli O1_v18 renginden gecer, 10 bozulma + renk kaymasi yakalanir', rc == 0 and kr['sonuc'] == 'PASS',
  json.dumps(dict(S4a=kr['S4a_renk'], yakalanmayan=[t for t, v in kr['bozulma'].items() if not v['yakalandi']])))
sys.path.insert(0, HERE); import standee_kisisel as KS
kap_, s4a_, fail_, s4f_ = kr['kapilar'], kr['S4a_renk'], kr['bozulma'], kr['S4a_bilinen_fail']
k('kontrol karari gercek KONTROL.json ile PASS (kontrol_sonuc)', KS.kontrol_sonuc(kap_, s4a_, fail_, s4f_))
k('kontrol bilinen FAIL: bir bozulma yakalanmamis sayilirsa karar FAIL',
  not KS.kontrol_sonuc(kap_, s4a_, {**fail_, 'blur0.7': dict(yakalandi=False)}, s4f_))
k('kontrol bilinen FAIL: renk kaymasi S4a PASS sayilirsa (yakalanmadi) karar FAIL',
  not KS.kontrol_sonuc(kap_, s4a_, fail_, {b: dict(v, PASS=True) for b, v in s4f_.items()}))
k('kontrol bilinen FAIL: motor yolu S4a renk FAIL ise karar FAIL',
  not KS.kontrol_sonuc(kap_, {b: dict(v, PASS=False) for b, v in s4a_.items()}, fail_, s4f_))
k('kontrol: renk kaymasi S4a\'da FAIL (bilinen FAIL)', not all(v['PASS'] for v in kr['S4a_bilinen_fail'].values()), json.dumps(kr['S4a_bilinen_fail']))
print(f'{sum(SONUC)}/{len(SONUC)}')
sys.exit(0 if all(SONUC) else 1)
