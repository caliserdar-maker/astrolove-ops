#!/usr/bin/env python3
"""standee_kisisel siparis / kontrol yolu testleri (10 Ara bagimsiz inceleme bulgulari 3, 5, 8 ve maske yardimcisi).
Her kapi bilinen PASS + gercekci bilinen FAIL ile; ag kapali. Motor yuzeyi kullanilir (MOTOR_KOK = 6da763 motor_gpt).
Q esiklerinin 12 ornekli olcumu ayri: test_standee_kalite.py (olcum_q.py).
Kullanim: MOTOR_KOK=<motor_gpt> python3 test_standee_kisisel.py"""
import json, os, shutil, socket, subprocess, sys, tempfile, types
sys.stdout.reconfigure(encoding='utf-8')  # Windows cp1252 konsolunda Turkce harf
socket.socket = lambda *a, **k: (_ for _ in ()).throw(RuntimeError('ag kapali'))   # test agi kapali (CLAUDE.md TEST AGI)
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__)); KOK = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
MOT = os.environ.get('MOTOR_KOK') or sys.exit('MOTOR_KOK gerekli')
import standee_kisisel as K, siparis_cam_std as S
V = os.path.join(KOK, 'standee_varlik')
T = tempfile.mkdtemp(); KAT = os.path.join(T, 'CANCER_LIBRA'); shutil.copytree(V, KAT)      # siparis yolu klasor adini cift adiyla ister
SONUC = []


def k(ad, kosul, ek=''):
    SONUC.append(bool(kosul)); print(('PASS ' if kosul else 'FAIL ') + ad + (f'  {ek}' if ek else ''), flush=True)


M = K.Motor(MOT); Yz = K.Yuzey(MOT)
I1, I2, TAG = 'EMILY', 'JAMES', 'It Began With a Kiss in the Rain'
G = {'urun': 'standee', 'ilan_cift': 'CANCER_LIBRA', 'receipt': '9000000123',
     'alanlar': {'Name under Cancer': 'Emily', 'Name under Libra': 'James', 'Short message': TAG}}


def siparis(girdi, receipt, uret_sar=None):
    out = tempfile.mkdtemp(); yol = os.path.join(out, 'girdi.json'); json.dump(girdi, open(yol, 'w', encoding='utf-8'), ensure_ascii=False)
    a = types.SimpleNamespace(girdi=yol, receipt=receipt, katman=KAT, pilot=V, out=out)
    eski = K.uret
    if uret_sar: K.uret = uret_sar
    try:
        rc = K.siparis(a, M, Yz, S)
    finally:
        K.uret = eski
    r = json.load(open(os.path.join(out, 'kapi_rapor.json'), encoding='utf-8'))
    return rc, r, out, sorted(os.listdir(out))


# ---- bilinen PASS: tam siparis yolu, dosya kaydedilip yeniden okunarak tum kapilar
rc, r, out, ls = siparis(G, '9000000123')
k('PASS tam siparis: rc 0, STD_ + ONIZLEME_ yazilir, aday kalmaz', rc == 0 and r['durum'] == 'PASS' and 'STD_9000000123.png' in ls
  and 'ONIZLEME_9000000123.jpg' in ls and not any(x.startswith(('_aday', 'FAIL_')) for x in ls), json.dumps(r['kapilar']))
YOL_IYI = os.path.join(out, 'STD_9000000123.png')
AL = K.oge_alfalari(M, I1, I2, TAG)

# ---- bulgu 3: siparis modunda kalite kapisi FAIL verebilir (dosyadan); STD_ yazilmaz
for tur in ['duz', 'ic_bulanik1.5', 'blur1.0', 'pixel2', 'renk_mavi']:
    def bozuk_uret(M_, Yz_, kat, pil, i1, i2, tag, renk_kay=None, _t=tur):
        im, olc = K.__dict__['_gercek_uret'](M_, Yz_, kat, pil, i1, i2, tag)
        a_ = np.asarray(im).copy(); rgb = a_[..., :3].astype(np.float32) / 255
        a_[..., :3] = np.clip(np.round(K.boz(rgb, K.oge_alfalari(M_, i1, i2, tag), _t) * 255), 0, 255).astype(np.uint8)
        return Image.fromarray(a_, 'RGBA'), olc
    K._gercek_uret = K.uret
    rc, r, out, ls = siparis(G, '9000000123', bozuk_uret)
    k(f'FAIL siparis yolunda {tur}: rc 2, STD_ yok, FAIL_aday_ var', rc == 2 and r['durum'] == 'FAIL' and 'STD_9000000123.png' not in ls
      and 'FAIL_aday_9000000123.png' in ls and 'ONIZLEME_9000000123.jpg' not in ls, ','.join(x for x, v in r['kapilar'].items() if not v))

# ---- S1 / S3 (dosyadan): bilinen FAIL
de00 = Yz.de00
kap, q = K.dosya_kalitesi(YOL_IYI, M, KAT, I1, I2, TAG, de00, AL=AL)
k('PASS S1, S3, Q1-Q4 iyi dosyada', all(kap.values()), json.dumps({e: v for e, v in q.items()}))
a0 = np.array(Image.open(YOL_IYI))
b = a0.copy(); b[0, 0, 3] = 255; Image.fromarray(b, 'RGBA').save(os.path.join(T, 's1a.png'))
k('FAIL S1 kose kesimi seffaf degil', not K.dosya_kalitesi(os.path.join(T, 's1a.png'), M, KAT, I1, I2, TAG, de00, AL=AL)[0]['S1'])
b = a0.copy(); b[900, 600, 3] = 0; Image.fromarray(b, 'RGBA').save(os.path.join(T, 's1b.png'))
k('FAIL S1 govdede delik', not K.dosya_kalitesi(os.path.join(T, 's1b.png'), M, KAT, I1, I2, TAG, de00, AL=AL)[0]['S1'])
Image.fromarray(a0, 'RGBA').convert('RGB').save(os.path.join(T, 's1c.png'))
k('FAIL S1 RGB (alfasiz) dosya', not K.dosya_kalitesi(os.path.join(T, 's1c.png'), M, KAT, I1, I2, TAG, de00, AL=AL)[0]['S1'])
b = a0.copy(); ys = np.nonzero(AL['mesaj'].any(1))[0]; b[ys.min():ys.max() + 1, 60:70, :3] = (230, 190, 90)
Image.fromarray(b, 'RGBA').save(os.path.join(T, 's3.png'))
k('FAIL S3 mesaj satirinda kenar payinda altin piksel', not K.dosya_kalitesi(os.path.join(T, 's3.png'), M, KAT, I1, I2, TAG, de00, AL=AL)[0]['S3_mesaj'])
b = a0.copy(); b[ys.min():ys.max() + 1, 1085:1090, :3] = (230, 190, 90); Image.fromarray(b, 'RGBA').save(os.path.join(T, 's3b.png'))
k('FAIL S3 saga tasma (x=1085)', not K.dosya_kalitesi(os.path.join(T, 's3b.png'), M, KAT, I1, I2, TAG, de00, AL=AL)[0]['S3_mesaj'])
b = a0.copy(); b[ys.min():ys.max() + 1, 1084, :3] = (230, 190, 90); Image.fromarray(b, 'RGBA').save(os.path.join(T, 's3c.png'))
k('PASS S3 sinirda (x=1084, eski olcuyle ayni pay)', K.dosya_kalitesi(os.path.join(T, 's3c.png'), M, KAT, I1, I2, TAG, de00, AL=AL)[0]['S3_mesaj'])
k('PASS S3 sabitleri 116..1084 (eski S3: x_min >= KENAR_PX-1, x_max <= W-KENAR_PX+1)', (K.S3_SOL, K.S3_SAG) == (116, 1084))

# ---- Q esik sinirlari (kalite_kapisi): esikte PASS, esigin otesinde FAIL; havuz ayri
iyi_q = dict(Q1_dE=3.0, Q2_kenar=0.035, Q3_doku=2.0, Q4_blok=0.5)
k('PASS Q1-Q4 tam esikte', all(K.kalite_kapisi(iyi_q).values()))
for q_, v_ in (('Q1_dE', 3.01), ('Q2_kenar', 0.0351), ('Q3_doku', 1.99), ('Q4_blok', 0.501)):
    k(f'FAIL {q_}={v_} esik otesi', not K.kalite_kapisi(dict(iyi_q, **{q_: v_}))[q_.split('_')[0]])
k('PASS Q3 kucuk ogede olculmez (None), havuzda olculur', K.kalite_kapisi(dict(iyi_q, Q3_doku=None))['Q3'])
k('PASS esikler olcumle ayni (OLCUM_Q)', K.Q_ESIK == dict(Q1_dE=3.0, Q2_kenar=0.035, Q3_doku=2.0, Q4_blok=0.5))
b_ = os.path.join(T, 'duz.png'); K.bozuk_kaydet(YOL_IYI, b_, AL, 'duz'); kb_, qb_ = K.dosya_kalitesi(b_, M, KAT, I1, I2, TAG, de00, AL=AL)
k('FAIL duz renk: oge Q3 ve havuz Q3 ayri ayri dusmeli', not kb_['Q3_isim1'] and not kb_['Q3_isim2'] and not kb_['Q3_mesaj'] and not kb_['Q3_havuz'],
  json.dumps({x: qb_[x].get('Q3_doku') for x in qb_}))

# ---- bulgu 5: receipt eslesmesi
rc, r, out, ls = siparis({x: v for x, v in G.items() if x != 'receipt'}, '9000000123')
k('FAIL receipt JSON\'da yok -> G0, dosya yok', rc == 2 and r['neden'].startswith('G0') and not any(x.endswith('.png') for x in ls))
rc, r, out, ls = siparis(G, '9000000124')
k('FAIL receipt dispatch ile farkli -> G0', rc == 2 and r['neden'].startswith('G0') and not any(x.endswith('.png') for x in ls))
rc, r, out, ls = siparis(dict(G, receipt='TEST'), 'TEST')
k('FAIL receipt rakam degil -> G0', rc == 2 and r['neden'].startswith('G0'))
rc, r, out, ls = siparis(dict(G, urun='cam'), '9000000123')
k('FAIL urun cam iken standee yolu -> G0', rc == 2 and r['neden'].startswith('G0'))
rc, r, out, ls = siparis(dict(G, ilan_cift='LEO_VIRGO', alanlar={'Name under Leo': 'A1', 'Name under Virgo': 'B1'}), '9000000123')
k('FAIL katman klasoru ciftle ayni degil -> G1', rc == 2 and r['neden'].startswith('G1'))
rc, r, out, ls = siparis(dict(G, alanlar=None), '9000000123')
k('FAIL alanlar bozuk -> G0, cokme yok', rc == 2 and r['durum'] == 'FAIL')

# ---- bulgu 7-9 siparis yolunda
rc, r, out, ls = siparis(dict(G, alanlar=dict(G['alanlar'], **{'Name under Cancer': '.'})), '9000000123')
k('FAIL isim "." -> G3, dosya yok', rc == 2 and r['neden'].startswith('G3') and not any(x.endswith('.png') for x in ls))
rc, r, out, ls = siparis(dict(G, alanlar=dict(G['alanlar'], **{'Short message': '​'})), '9000000123')
k('PASS mesaj yalniz U+200B -> varsayilan mesaj, cokme yok, rapor var', rc == 0 and r['varsayilan_mesaj'] is True and 'STD_9000000123.png' in ls)
rc, r, out, ls = siparis(dict(G, alanlar=dict(G['alanlar'], **{'Name under Cancer': 'şirin'})), '9000000123')
k('PASS Turkce isim -> ŞİRİN, dosya yazilir', rc == 0 and r['isim1'] == 'ŞİRİN')

# ---- bulgu 8: beklenmeyen hata CLI'da kapi_rapor yazar (alt surec; ag yine kapali: sitecustomize yok, alt surec ag kullanmaz)
out = tempfile.mkdtemp(); yol = os.path.join(out, 'g.json'); open(yol, 'w').write('{bozuk')
p = subprocess.run([sys.executable, os.path.join(HERE, 'standee_kisisel.py'), '--motor', MOT, '--katman', KAT, '--pilot', V,
                    '--girdi', yol, '--receipt', '9000000123', '--out', out], capture_output=True, text=True)
rr = json.load(open(os.path.join(out, 'kapi_rapor.json'), encoding='utf-8'))
k('FAIL CLI bozuk JSON: cikis 2, kapi_rapor durum FAIL', p.returncode == 2 and rr['durum'] == 'FAIL')
p = subprocess.run([sys.executable, os.path.join(HERE, 'standee_kisisel.py'), '--motor', os.path.join(T, 'yok'), '--katman', KAT, '--pilot', V,
                    '--girdi', yol, '--receipt', '9000000123', '--out', out], capture_output=True, text=True)
rr = json.load(open(os.path.join(out, 'kapi_rapor.json'), encoding='utf-8'))
k('FAIL CLI motor yok: beklenmeyen hata da kapi_rapor durum HATA yazar, cikis != 0', p.returncode != 0 and rr['durum'] == 'HATA')
p = subprocess.run([sys.executable, os.path.join(HERE, 'standee_kisisel.py'), '--motor', MOT, '--katman', KAT, '--pilot', V,
                    '--girdi', yol, '--out', out], capture_output=True, text=True)
k('FAIL CLI --girdi var --receipt yok -> arguman hatasi', p.returncode == 2 and '--receipt' in p.stderr)

# ---- maske_satirlari.py (Actions): yalniz ::add-mask:: satirlari, Turkce buyuk harf dahil; bozuk JSON'da cikti yok
mj = os.path.join(T, 'm.json'); json.dump(dict(G, alanlar={'Name under Cancer': 'şirin', 'Name under Libra': 'Mary  Ann', 'Short message': 'Seni Seviyorum'}),
                                          open(mj, 'w', encoding='utf-8'), ensure_ascii=False)
p = subprocess.run([sys.executable, os.path.join(HERE, 'maske_satirlari.py'), mj], capture_output=True, text=True, encoding='utf-8')
sat = p.stdout.splitlines()
k('PASS maske: tum satirlar ::add-mask::, ŞİRİN / MARY ANN / SEVIYORUM var', p.returncode == 0 and sat and all(x.startswith('::add-mask::') for x in sat)
  and {'::add-mask::ŞİRİN', '::add-mask::MARY ANN', '::add-mask::SEVIYORUM', '::add-mask::şirin'} <= set(sat), str(len(sat)))
open(os.path.join(T, 'b.json'), 'w').write('{x')
p = subprocess.run([sys.executable, os.path.join(HERE, 'maske_satirlari.py'), os.path.join(T, 'b.json')], capture_output=True, text=True)
k('PASS maske: bozuk JSON -> cikti yok, cikis 0', p.returncode == 0 and p.stdout == '')

print(f'{sum(SONUC)}/{len(SONUC)}')
sys.exit(0 if all(SONUC) else 1)
