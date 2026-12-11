#!/usr/bin/env python3
"""standee_kisisel siparis / kontrol yolu testleri (10 Ara bagimsiz inceleme bulgulari 3, 5, 8 ve maske yardimcisi).
Her kapi bilinen PASS + gercekci bilinen FAIL ile; ag kapali. Motor yuzeyi kullanilir (MOTOR_KOK = 6da763 motor_gpt).
Q esiklerinin 12 ornekli olcumu ayri: test_standee_kalite.py (olcum_q.py).
Kullanim: MOTOR_KOK=<motor_gpt> python3 test_standee_kisisel.py"""
import json, os, shutil, socket, subprocess, sys, tempfile, types
sys.stdout.reconfigure(encoding='utf-8')  # Windows cp1252 konsolunda Turkce harf
socket.socket = lambda *a, **k: (_ for _ in ()).throw(RuntimeError('ag kapali'))   # test agi kapali (CLAUDE.md TEST AGI)
import numpy as np
from PIL import Image, ImageFont, features
_FONT_MOTOR = []                                   # #115 inceleme DUSUK-3: yerlesim motoru (raqm) kaydi
_tt_asil = ImageFont.truetype


def _tt_kayit(*a, **kw):
    F = _tt_asil(*a, **kw); _FONT_MOTOR.append((kw.get('layout_engine'), getattr(F, 'layout_engine', None))); return F


ImageFont.truetype = _tt_kayit
RAQM_ZORUNLU = os.environ.get('GITHUB_ACTIONS') == 'true' or os.environ.get('CAMSTD_RAQM_ZORUNLU') == '1'

HERE = os.path.dirname(os.path.abspath(__file__)); KOK = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
MOT = os.environ.get('MOTOR_KOK') or sys.exit('MOTOR_KOK gerekli')
import standee_kisisel as K, siparis_cam_std as S
V = os.path.join(KOK, 'standee_varlik')
T = tempfile.mkdtemp(); KAT = os.path.join(T, 'CANCER_LIBRA'); shutil.copytree(V, KAT)      # siparis yolu klasor adini cift adiyla ister
SONUC = []
AGSIZ = tempfile.mkdtemp()                       # alt surecler icin: sitecustomize agi kapatir (CLAUDE.md TEST AGI)
open(os.path.join(AGSIZ, 'sitecustomize.py'), 'w').write(
    "import socket\nsocket.socket = lambda *a, **k: (_ for _ in ()).throw(RuntimeError('ag kapali'))\n")
ENV = dict(os.environ, PYTHONPATH=AGSIZ + os.pathsep + os.environ.get('PYTHONPATH', ''))


def k(ad, kosul, ek=''):
    SONUC.append(bool(kosul)); print(('PASS ' if kosul else 'FAIL ') + ad + (f'  {ek}' if ek else ''), flush=True)


M = K.Motor(MOT); Yz = K.Yuzey(MOT)
I1, I2, TAG = 'EMILY', 'JAMES', 'It Began With a Kiss in the Rain'
G = {'urun': 'standee', 'ilan_cift': 'CANCER_LIBRA', 'receipt': '9000000123',
     'alanlar': {'Name Under Cancer': 'Emily', 'Name Under Libra': 'James', 'Your message': TAG}}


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
b = a0.copy(); b[ys.min():ys.max() + 1, 115, :3] = (230, 190, 90); Image.fromarray(b, 'RGBA').save(os.path.join(T, 's3d.png'))
k('FAIL S3 sol sinirin bir disi (x=115)', not K.dosya_kalitesi(os.path.join(T, 's3d.png'), M, KAT, I1, I2, TAG, de00, AL=AL)[0]['S3_mesaj'])
b = a0.copy(); b[ys.min():ys.max() + 1, 116, :3] = (230, 190, 90); Image.fromarray(b, 'RGBA').save(os.path.join(T, 's3e.png'))
k('PASS S3 sol sinirda (x=116)', K.dosya_kalitesi(os.path.join(T, 's3e.png'), M, KAT, I1, I2, TAG, de00, AL=AL)[0]['S3_mesaj'])

# ---- kontrol modu karari (kontrol_sonuc): bilinen PASS + her sart icin bilinen FAIL (inceleme #115 madde 2)
kap_ = dict(S1=True, Q1_isim1=True); s4a_ = dict(isimler=dict(PASS=True), mesaj=dict(PASS=True))
fail_ = {t: dict(yakalandi=True) for t in K.BOZULMALAR}; s4f_ = dict(isimler=dict(PASS=False), mesaj=dict(PASS=True))
k('PASS kontrol_sonuc: kapilar + S4a PASS, 10 bozulma yakalandi, renk kaymasi FAIL', K.kontrol_sonuc(kap_, s4a_, fail_, s4f_))
for ad_, arg_ in (('kapi FAIL', (dict(kap_, S1=False), s4a_, fail_, s4f_)),
                  ('S4a renk FAIL', (kap_, dict(s4a_, mesaj=dict(PASS=False)), fail_, s4f_)),
                  ('bir bozulma yakalanmadi', (kap_, s4a_, dict(fail_, pixel2=dict(yakalandi=False)), s4f_)),
                  ('bir bozulma hic denenmedi', (kap_, s4a_, {t: v for t, v in fail_.items() if t != 'renk_mavi'}, s4f_)),
                  ('renk kaymasi S4a PASS (yakalanmadi)', (kap_, s4a_, fail_, dict(isimler=dict(PASS=True), mesaj=dict(PASS=True)))),
                  ('bos sozlukler', ({}, {}, {}, {}))):
    k(f'FAIL kontrol_sonuc: {ad_}', not K.kontrol_sonuc(*arg_))

# ---- Q esik sinirlari (kalite_kapisi): esikte PASS, esigin otesinde FAIL; havuz ayri
iyi_q = dict(Q1_dE=3.0, Q2_kenar=0.035, Q3_doku=2.0, Q4_blok=0.36, Q4_blok_eski=0.5)
k('PASS Q1-Q4 tam esikte', all(K.kalite_kapisi(iyi_q).values()))
for q_, v_ in (('Q1_dE', 3.01), ('Q2_kenar', 0.0351), ('Q3_doku', 1.99), ('Q4_blok', 0.3601), ('Q4_blok_eski', 0.5001)):
    k(f'FAIL {q_}={v_} esik otesi', not K.kalite_kapisi(dict(iyi_q, **{q_: v_}))[q_.split('_')[0]])
k('PASS Q3 kucuk ogede olculmez (None), havuzda olculur', K.kalite_kapisi(dict(iyi_q, Q3_doku=None))['Q3'])
k('PASS esikler olcumle ayni (OLCUM_Q)', K.Q_ESIK == dict(Q1_dE=3.0, Q2_kenar=0.035, Q3_doku=2.0, Q4_blok=0.36, Q4_blok_eski=0.5) and K.Q4_SUTUN_MIN == 2)

# ---- Q4 tanimi (#115, Merkez karari C4 10 Ara): eski havuz kapisi (0.5) aynen + ek sart sutun ortalamasi (sutunda en az 2 cift) <= 0.36
# Altin degerler: uretim ortaminda (CI raqm, kosu 48558224482) motor ciktisindan 7 kirpim (sentetik isimler; olcum_kayit/q4_altin.npz).
# Tanimdaki her degisiklik (sutun maskesi, ortalama yerine medyan, alfa esigi, sutun alti, eksen, adim) en az bir degeri oynatir.
_rq = np.random.default_rng(3)
_Z = np.load(os.path.join(HERE, 'olcum_kayit', 'q4_altin.npz'))
ALTIN = {'T_T__isim1': (0.1579, 0.5988), 'T_T__isim2': (0.1211, 0.5721), 'I_I__isim1': (0.1417, 0.3579), 'Ill_Li__isim1': (0.1317, 0.3053),
         'I_Alexander__isim2__p2_tum': (0.93, 0.9704), 'Ill_Li__isim2__p3k_orta30_dikey': (0.4474, 0.3945), 'Ill_Li__isim2__p2_orta30_dikey': (0.3982, 0.3524)}
def _kap4(ad):
    q_, qe_ = K.q4_blok(_Z[ad + '__R'].astype(np.int16), _Z[ad + '__a'])
    return (round(float(q_), 4), round(float(qe_), 4)), K.kalite_kapisi(dict(iyi_q, Q4_blok=float(q_), Q4_blok_eski=float(qe_)))['Q4']
for _k, _v in ALTIN.items():
    _d, _ = _kap4(_k)
    k(f'ALTIN Q4 {_k} = (sutun, havuz) {_v}', abs(_d[0] - _v[0]) < 1e-4 and abs(_d[1] - _v[1]) < 1e-4, _d)
for _k in ('I_I__isim1', 'Ill_Li__isim1'):
    k(f'PASS Q4 temiz {_k}: iki sart da gecer', _kap4(_k)[1], _kap4(_k)[0])
for _k in ('T_T__isim1', 'T_T__isim2'):
    k(f'BILINEN FAIL Q4 temiz tek harf T {_k}: eski havuz kapisi duser (ek sart gecer)', not _kap4(_k)[1] and _kap4(_k)[0][0] <= K.Q_ESIK['Q4_blok'], _kap4(_k)[0])
for _k in ('Ill_Li__isim2__p3k_orta30_dikey', 'Ill_Li__isim2__p2_orta30_dikey'):   # eskinin kacirdigi 11 bozulmadan: yalniz ek sart yakalar
    k(f'FAIL Q4 kazanc {_k}: eski kapi gecer, ek sart dusurur', not _kap4(_k)[1] and _kap4(_k)[0][1] <= K.Q_ESIK['Q4_blok_eski'], _kap4(_k)[0])
k('FAIL Q4 2x tekrar kirpimi (I-Alexander p2): iki sart da dusurur', not _kap4('I_Alexander__isim2__p2_tum')[1])
k('BILINEN temiz FAIL listesi tam 3 tek harf T cifti (kucultulmez)', K.Q4_TEMIZ_FAIL_BILINEN == {('T', 'T'), ('T', 'Christopher'), ('T', 'Alexander')})
import olcum_kisa_isim as OKI                         # CI kisa_isim_q4 isinin karar fonksiyonu: bilinen temiz FAIL sessizce kaybolamaz
_bil = K.Q4_TEMIZ_FAIL_BILINEN
_sat = [dict(isim=['T', 'T'], dusen=['Q4_isim1', 'Q4_isim2']), dict(isim=['I', 'I'], dusen=[]), dict(isim=['T', 'Alexander'], dusen=['Q4_isim1'])]
k('PASS kisa isim karari: bilinen T ciftleri yalniz Q4 duser, digerleri gecer', OKI.bilinen_kontrol(_sat, _bil)[1:] == ([], []), OKI.bilinen_kontrol(_sat, _bil))
for _ad, _s2 in (('bilinen cift PASS (kapi gevsedi)', [dict(isim=['T', 'T'], dusen=[])]),
                 ('bilinen cift Q1 de duser', [dict(isim=['T', 'T'], dusen=['Q1_isim1', 'Q4_isim1'])]),
                 ('bilinmeyen cift Q4 duser', [dict(isim=['I', 'I'], dusen=['Q4_isim1'])]),
                 ('bilinen cift kapi oncesi red', [dict(isim=['T', 'T'], kapi_oncesi='G2')])):
    _r = OKI.bilinen_kontrol(_s2, _bil)
    k(f'FAIL kisa isim karari: {_ad}', bool(_r[1] or _r[2]), _r)
for _f in (2, 3):                                      # gercek piksel tekrari: yeni tanim da dusurmeli
    _s = _rq.integers(0, 255, (96 // _f, 96 // _f, 3)).astype(np.int16)
    _q, _qe = K.q4_blok(np.repeat(np.repeat(_s, _f, 0), _f, 1), np.ones((96, 96)))
    k(f'FAIL Q4 {_f}x en yakin komsu buyutme: yeni ve eski >= 0.9', _q >= 0.9 and _qe >= 0.9, (_q, _qe))
for _eks, _ad in ((1, 'yatay'), (0, 'dikey')):        # tek eksende 2x tekrar: o eksen tek basina yakalamali
    _s = _rq.integers(0, 255, (96, 48, 3) if _eks == 1 else (48, 96, 3)).astype(np.int16)   # eks 1: sutun tekrari (yatay komsu)
    _q, _qe = K.q4_blok(np.repeat(_s, 2, _eks), np.ones((96, 96)))     # #115 inceleme ORTA-1: havuz (eski) degeri de, her eksende
    k(f'FAIL Q4 yalniz {_ad} 2x tekrar: yeni ve eski >= 0.9', _q >= 0.9 and _qe >= 0.9, (_q, _qe))
_s = _rq.integers(0, 255, (48, 48, 3)).astype(np.int16)
_ab = np.ones((96, 96)); _ab[:, 40:42] = 0             # oge icinde bosluk: sutun dislanir, tekrar yine yakalanir
_q, _ = K.q4_blok(np.repeat(np.repeat(_s, 2, 0), 2, 1), _ab)
k('FAIL Q4 2x tekrar, oge bosluklu', _q >= 0.9, _q)
_q, _qe = K.q4_blok(_rq.integers(0, 255, (96, 96, 3)).astype(np.int16), np.ones((96, 96)))
k('PASS Q4 tekrarsiz gurultu ~0', _q < 0.05 and _qe < 0.05, (_q, _qe))
def _tuval(ad):                                        # siparis yolu olcumu (kalite_olc) ayni tanimi kullanir: kirpim tuvale yerlesir
    R_, a_ = _Z[ad + '__R'], _Z[ad + '__a']; rgb_ = _rq.random((K.H, K.W, 3)).astype(np.float32); A_ = np.zeros((K.H, K.W), np.float32)
    rgb_[200:200 + R_.shape[0], 300:300 + R_.shape[1]] = R_ / 255; A_[200:200 + a_.shape[0], 300:300 + a_.shape[1]] = a_
    return K.kalite_olc(rgb_, A_, np.zeros(3), de00)[0]
_o = _tuval('I_I__isim1')
k('PASS Q4 kalite_olc temiz I: altin degerler, kapi gecer', (_o['Q4_blok'], _o['Q4_blok_eski']) == ALTIN['I_I__isim1'] and K.kalite_kapisi(dict(iyi_q, **{x: _o[x] for x in ('Q4_blok', 'Q4_blok_eski')}))['Q4'], _o)
_o = _tuval('T_T__isim1')
k('BILINEN FAIL Q4 kalite_olc temiz T: altin degerler, eski kapi duser', (_o['Q4_blok'], _o['Q4_blok_eski']) == ALTIN['T_T__isim1'] and not K.kalite_kapisi(dict(iyi_q, **{x: _o[x] for x in ('Q4_blok', 'Q4_blok_eski')}))['Q4'], _o)
_o = _tuval('Ill_Li__isim2__p3k_orta30_dikey')
k('FAIL Q4 kalite_olc kazanc bozulmasi: siparis yolu ek sarti uygular', (_o['Q4_blok'], _o['Q4_blok_eski']) == ALTIN['Ill_Li__isim2__p3k_orta30_dikey'] and not K.kalite_kapisi(dict(iyi_q, **{x: _o[x] for x in ('Q4_blok', 'Q4_blok_eski')}))['Q4'], _o)
_A = np.zeros((K.H, K.W), np.float32); _A[100:106, 100:140] = 1; _A[106:406, 118:120] = 1
_s = _rq.random((K.H // 2, K.W // 2, 3)).astype(np.float32)
_o, _ = K.kalite_olc(np.repeat(np.repeat(_s, 2, 0), 2, 1), _A, np.zeros(3), de00)
k('FAIL Q4 kalite_olc 2x tekrar: Q4_blok >= 0.9', _o['Q4_blok'] >= 0.9, _o)
b_ = os.path.join(T, 'duz.png'); K.bozuk_kaydet(YOL_IYI, b_, AL, 'duz'); kb_, qb_ = K.dosya_kalitesi(b_, M, KAT, I1, I2, TAG, de00, AL=AL)
k('FAIL duz renk: oge Q3 ve havuz Q3 ayri ayri dusmeli', not kb_['Q3_isim1'] and not kb_['Q3_isim2'] and not kb_['Q3_mesaj'] and not kb_['Q3_havuz'],
  json.dumps({x: qb_[x].get('Q3_doku') for x in qb_}))

# ---- Q4 uctan uca (#115 inceleme 2. tur M8 + madde 3): kisa isimler uret -> PNG -> dosya_kalitesi
def _kisa(i1, i2):
    r_ = S.kapilar('standee', 'CANCER_LIBRA', dict(zip(S.kutu_etiketleri('CANCER', 'LIBRA'), (i1, i2, TAG))))
    im_, _ = K.uret(M, Yz, KAT, V, r_['isim1'], r_['isim2'], r_['mesaj']); y_ = os.path.join(T, f'kisa_{i1}_{i2}.png'); im_.save(y_, dpi=(K.DPI, K.DPI))
    al_ = K.oge_alfalari(M, r_['isim1'], r_['isim2'], r_['mesaj'])
    return y_, al_, K.dosya_kalitesi(y_, M, KAT, r_['isim1'], r_['isim2'], r_['mesaj'], de00, AL=al_), r_
yII, alII, (kII, qII), rII = _kisa('I', 'I')
k('PASS uctan uca I,I: tum kapilar (Q4 dahil) temiz dosyada gecer', all(kII.values()), json.dumps({o: v.get('Q4_blok') for o, v in qII.items() if isinstance(v, dict)}))
b_ = os.path.join(T, 'II_dikey2.png'); K.bozuk_kaydet(yII, b_, alII, 'dikey2')
kb_, qb_ = K.dosya_kalitesi(b_, M, KAT, rII['isim1'], rII['isim2'], rII['mesaj'], de00, AL=alII)
k('FAIL uctan uca I,I yalniz dikey 2x tekrar (dosyanin tamami): Q4 dusurur', not all(v for x, v in kb_.items() if x.startswith('Q4_')),
  json.dumps({o: v.get('Q4_blok') for o, v in qb_.items() if isinstance(v, dict)}))
yTT, _, (kTT, qTT), _ = _kisa('T', 'T')
k('BILINEN FAIL uctan uca T,T (tek harf T): yalniz Q4 duser, Q1-Q3 / S gecer', not all(kTT.values()) and all(v for x, v in kTT.items() if not x.startswith('Q4_')),
  json.dumps({x: v for x, v in kTT.items() if not v}))

# ---- bulgu 5: receipt eslesmesi
rc, r, out, ls = siparis({x: v for x, v in G.items() if x != 'receipt'}, '9000000123')
k('FAIL receipt JSON\'da yok -> G0, dosya yok', rc == 2 and r['neden'].startswith('G0') and not any(x.endswith('.png') for x in ls))
rc, r, out, ls = siparis(G, '9000000124')
k('FAIL receipt dispatch ile farkli -> G0', rc == 2 and r['neden'].startswith('G0') and not any(x.endswith('.png') for x in ls))
rc, r, out, ls = siparis(dict(G, receipt='TEST'), 'TEST')
k('FAIL receipt rakam degil -> G0', rc == 2 and r['neden'].startswith('G0'))
rc, r, out, ls = siparis(dict(G, urun='cam'), '9000000123')
k('FAIL urun cam iken standee yolu -> G0', rc == 2 and r['neden'].startswith('G0'))
rc, r, out, ls = siparis(dict(G, ilan_cift='LEO_VIRGO', alanlar={'Name Under Leo': 'A1', 'Name Under Virgo': 'B1', 'Your message': 'x'}), '9000000123')
k('FAIL katman klasoru ciftle ayni degil -> G1', rc == 2 and r['neden'].startswith('G1'))
rc, r, out, ls = siparis(dict(G, alanlar=None), '9000000123')
k('FAIL alanlar bozuk -> G0, cokme yok', rc == 2 and r['durum'] == 'FAIL')

# ---- bulgu 7-9 siparis yolunda
rc, r, out, ls = siparis(dict(G, alanlar=dict(G['alanlar'], **{'Name Under Cancer': '.'})), '9000000123')
k('FAIL isim "." -> G3, dosya yok', rc == 2 and r['neden'].startswith('G3') and not any(x.endswith('.png') for x in ls))
rc, r, out, ls = siparis(dict(G, alanlar=dict(G['alanlar'], **{'Your message': '​'})), '9000000123')
k('FAIL mesaj yalniz U+200B -> G2 mesaj bos, dosya yok, cokme yok (#123 2. tur ORTA-1)', rc == 2 and r['neden'].startswith('G2 mesaj bos') and not any(x.endswith('.png') for x in ls))
rc, r, out, ls = siparis(dict(G, alanlar=dict(G['alanlar'], **{'Name Under Cancer': 'şirin'})), '9000000123')
k('PASS Turkce isim -> ŞİRİN, dosya yazilir', rc == 0 and r['isim1'] == 'ŞİRİN')

# ---- bulgu 8: beklenmeyen hata CLI'da kapi_rapor yazar (alt surec; ag yine kapali: sitecustomize yok, alt surec ag kullanmaz)
out = tempfile.mkdtemp(); yol = os.path.join(out, 'g.json'); open(yol, 'w').write('{bozuk')
p = subprocess.run([sys.executable, os.path.join(HERE, 'standee_kisisel.py'), '--motor', MOT, '--katman', KAT, '--pilot', V,
                    '--girdi', yol, '--receipt', '9000000123', '--out', out], capture_output=True, text=True, env=ENV)
rr = json.load(open(os.path.join(out, 'kapi_rapor.json'), encoding='utf-8'))
k('FAIL CLI bozuk JSON: cikis 2, kapi_rapor durum FAIL', p.returncode == 2 and rr['durum'] == 'FAIL')
p = subprocess.run([sys.executable, os.path.join(HERE, 'standee_kisisel.py'), '--motor', os.path.join(T, 'yok'), '--katman', KAT, '--pilot', V,
                    '--girdi', yol, '--receipt', '9000000123', '--out', out], capture_output=True, text=True, env=ENV)
rr = json.load(open(os.path.join(out, 'kapi_rapor.json'), encoding='utf-8'))
k('FAIL CLI motor yok: beklenmeyen hata da kapi_rapor durum HATA yazar, cikis != 0', p.returncode != 0 and rr['durum'] == 'HATA')
p = subprocess.run([sys.executable, os.path.join(HERE, 'standee_kisisel.py'), '--motor', MOT, '--katman', KAT, '--pilot', V,
                    '--girdi', yol, '--out', out], capture_output=True, text=True, env=ENV)
k('FAIL CLI --girdi var --receipt yok -> arguman hatasi', p.returncode == 2 and '--receipt' in p.stderr)

# ---- maske_satirlari.py (Actions): yalniz ::add-mask:: satirlari, Turkce buyuk harf dahil; bozuk JSON'da cikti yok
mj = os.path.join(T, 'm.json'); json.dump(dict(G, alanlar={'Name Under Cancer': 'şirin', 'Name Under Libra': 'Mary  Ann', 'Your message': 'Seni Seviyorum'}),
                                          open(mj, 'w', encoding='utf-8'), ensure_ascii=False)
p = subprocess.run([sys.executable, os.path.join(HERE, 'maske_satirlari.py'), mj], capture_output=True, text=True, encoding='utf-8', env=ENV)
sat = p.stdout.splitlines()
k('PASS maske: tum satirlar ::add-mask::, ŞİRİN / MARY ANN / SEVIYORUM var', p.returncode == 0 and sat and all(x.startswith('::add-mask::') for x in sat)
  and {'::add-mask::ŞİRİN', '::add-mask::MARY ANN', '::add-mask::SEVIYORUM', '::add-mask::şirin'} <= set(sat), str(len(sat)))
k('PASS maske: ham degerler (cift bosluklu ad, kucuk harfli mesaj) da maskelenir',
  {'::add-mask::Mary  Ann', '::add-mask::Seni Seviyorum'} <= set(sat), str(len(sat)))
open(os.path.join(T, 'b.json'), 'w').write('{x')
p = subprocess.run([sys.executable, os.path.join(HERE, 'maske_satirlari.py'), os.path.join(T, 'b.json')], capture_output=True, text=True, env=ENV)
k('PASS maske: bozuk JSON -> cikti yok, cikis 0', p.returncode == 0 and p.stdout == '')


# ---- alt surec agi kapali mi (bilinen FAIL: ENV ile soket acilamaz; bilinen PASS: ENV'siz acilir, baglanti kurulmaz)
p = subprocess.run([sys.executable, '-c', 'import socket; socket.socket(); print("acik")'], capture_output=True, text=True, env=ENV)
p2 = subprocess.run([sys.executable, '-c', 'import socket; socket.socket().close(); print("acik")'], capture_output=True, text=True)
k('PASS alt surec agi kapali (ENV): soket acilamaz; ENV olmadan acilir (sitecustomize etkili)', p.returncode != 0 and 'ag kapali' in p.stderr
  and p2.returncode == 0 and p2.stdout.strip() == 'acik', (p.returncode, p.stderr[-120:]))

# ---- girdi_on.py (is akisi: bozuk / eksik girdide Drive'a kisa kapi_rapor; inceleme #115 madde 4)
def on(icerik):
    d = tempfile.mkdtemp(); y = os.path.join(d, 'g.json'); o = os.path.join(d, 'out')
    if icerik is not None:
        open(y, 'w', encoding='utf-8').write(icerik)
    p = subprocess.run([sys.executable, os.path.join(HERE, 'girdi_on.py'), y, o], capture_output=True, text=True, env=ENV)
    rp = os.path.join(o, 'kapi_rapor.json')
    return p.returncode, p.stdout.split(), (json.load(open(rp, encoding='utf-8')) if os.path.exists(rp) else None)
rc_, so_, rr_ = on(json.dumps(G))
k('PASS girdi_on: gecerli girdi -> cift + urun, rapor yok', rc_ == 0 and so_ == ['CANCER_LIBRA', 'standee'] and rr_ is None, (rc_, so_))
for ad_, ic_, ner_ in (('bozuk JSON', '{bozuk', 'bozuk'), ('dosya yok', None, 'yok'), ('ilan_cift kucuk harf', json.dumps(dict(G, ilan_cift='cancer_libra')), 'ilan_cift'),
                       ('urun poster', json.dumps(dict(G, urun='poster')), 'urun'), ('dizi', '[1]', 'nesne')):
    rc_, so_, rr_ = on(ic_)
    k(f'FAIL girdi_on {ad_}: cikis 1, kapi_rapor FAIL kisa neden, deger yok', rc_ == 1 and so_ == [] and rr_ and rr_['durum'] == 'FAIL'
      and ner_ in rr_['neden'] and set(rr_) == {'durum', 'neden'} and 'Emily' not in json.dumps(rr_), (rc_, rr_))

# #115 inceleme DUSUK-3: raqm'siz yerlesim sessizce gecmez. Uretim ortaminda (CI ya da CAMSTD_RAQM_ZORUNLU=1) raqm sart ve testte
# olusan her font RAQM motoruyla; her ortamda hicbir kod BASIC motoru acikca istemez.
k('yerlesim: testte font olustu (kayit bos degil)', len(_FONT_MOTOR) > 0, len(_FONT_MOTOR))
k('yerlesim: hicbir font BASIC motoru acikca istemedi', all(i != ImageFont.Layout.BASIC for i, _ in _FONT_MOTOR),
  sorted({str(i) for i, _ in _FONT_MOTOR}))
import re as _re                                       # is akisi raqm adimi: gercekten calistirilir; raqm yoksa cikis != 0 (DUR)
for _wf in ('camstd-siparis.yml', 'camstd-test.yml'):
    _sat = [x.strip() for x in open(os.path.join(KOK, '.github', 'workflows', _wf), encoding='utf-8') if "features.version('raqm')" in x]
    _m = _re.fullmatch(r'python3 -c "(.*)"', _sat[0]) if len(_sat) == 1 else None
    _rc = subprocess.run([sys.executable, '-c', _m.group(1)], capture_output=True, text=True).returncode if _m else None
    k(f'yerlesim: {_wf} raqm adimi raqm yoksa DUR (bu ortam raqm {features.check("raqm")}, cikis {_rc})',
      _m is not None and (_rc == 0) == bool(features.check('raqm')), _sat)
if RAQM_ZORUNLU:
    k('yerlesim: Pillow raqm var (uretim ortami)', features.check('raqm'), features.version('raqm'))
    k('yerlesim: tum fontlar RAQM motoruyla', all(m == ImageFont.Layout.RAQM for _, m in _FONT_MOTOR), sorted({str(m) for _, m in _FONT_MOTOR}))
else:
    print(f'BILGI yerlesim: raqm {features.version("raqm")}; raqm sarti yalniz CI ya da CAMSTD_RAQM_ZORUNLU=1 ile (yerel olcum uretim degil)')
print(f'{sum(SONUC)}/{len(SONUC)}')
sys.exit(0 if all(SONUC) else 1)
