#!/usr/bin/env python3
"""standee_kisisel kapilari S1-S4: bilinen PASS + bilinen FAIL (onayli O1_v18 poster + sentetik bozulmalar). Ag yok, motor yuzeyi yok.
Kullanim: MOTOR_KOK=<motor_gpt> python3 test_standee_kisisel.py"""
import json, os, socket, sys
import numpy as np
from PIL import Image

socket.socket = lambda *a, **k: (_ for _ in ()).throw(RuntimeError('ag kapali'))   # test agi kapali
HERE = os.path.dirname(os.path.abspath(__file__)); KOK = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
import standee_kisisel as K

MOT = os.environ.get('MOTOR_KOK') or sys.exit('MOTOR_KOK gerekli')
src = open(os.path.join(MOT, 'renk_uyum.py'), encoding='utf-8').read(); g = {'np': np}
exec(src[src.index('def de00'):src.index('lab = lambda')], g); de00 = g['de00']
V = os.path.join(KOK, 'standee_varlik'); O1 = Image.open(os.path.join(V, 'O1_v18_poster.png')).convert('RGBA')
bil = json.load(open(os.path.join(V, 'KATMAN_BILGI.json')))
S = []


def k(ad, kosul):
    S.append(bool(kosul)); print(('PASS ' if kosul else 'FAIL ') + ad)


iyi = {'ogeler': {'isim1': dict(dE00_sonra=0.4, x_min=300, x_max=550), 'isim2': dict(dE00_sonra=0.6, x_min=650, x_max=900),
                  'mesaj': dict(dE00_sonra=0.5, x_min=230, x_max=970)}}
kd = K.kapilar_dosya(O1, iyi)
k('S1-S3 bilinen PASS: onayli O1_v18 + uygun olcum', all(kd.values()))
a = np.array(O1); a[0, 0, 3] = 255
k('S1 FAIL: kose kesimi seffaf degil', not K.kapilar_dosya(Image.fromarray(a), iyi)['S1'])
a = np.array(O1); a[900, 600, 3] = 0
k('S1 FAIL: govdede delik', not K.kapilar_dosya(Image.fromarray(a), iyi)['S1'])
k('S1 FAIL: boyut', not K.kapilar_dosya(O1.resize((1200, 1700)), iyi)['S1'])
k('S2 FAIL: mesaj dE 3.5', not K.kapilar_dosya(O1, {'ogeler': dict(iyi['ogeler'], mesaj=dict(dE00_sonra=3.5, x_min=230, x_max=970))})['S2'])
k('S3 FAIL: isim kenar payina tasiyor', not K.kapilar_dosya(O1, {'ogeler': dict(iyi['ogeler'], isim1=dict(dE00_sonra=0.4, x_min=60, x_max=550))})['S3'])
k('S3 FAIL: mesaj saga tasiyor', not K.kapilar_dosya(O1, {'ogeler': dict(iyi['ogeler'], mesaj=dict(dE00_sonra=0.5, x_min=230, x_max=1150))})['S3'])
s4 = K.kontrol_olc(O1, O1, bil, de00)
k('S4 bilinen PASS: onayli poster kendisiyle', all(v['PASS'] for v in s4.values()))
a = np.array(O1).astype(np.float32); a[..., 2] = np.clip(a[..., 2] + 60, 0, 255)
s4f = K.kontrol_olc(Image.fromarray(a.astype(np.uint8)), O1, bil, de00)
k('S4 FAIL: renk kaydirilmis', not any(v['PASS'] for v in s4f.values()))
a = np.array(O1).astype(np.float32)
import cv2
a[..., :3] = cv2.GaussianBlur(a[..., :3], (0, 0), 2.5)
s4d = K.kontrol_olc(Image.fromarray(a.astype(np.uint8)), O1, bil, de00)
k('S4 FAIL: doku silinmis (bulanik)', not all(v['PASS'] for v in s4d.values()))
print(f'{sum(S)}/{len(S)}')
sys.exit(0 if all(S) else 1)
