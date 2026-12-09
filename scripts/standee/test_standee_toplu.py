#!/usr/bin/env python3
"""standee_toplu kapilari: bilinen PASS + bilinen FAIL (sentetik + onayli pilot katman). Ag yok."""
import os, sys
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import standee_toplu as T
import standee_katman as K

V = os.path.join(K.KOK, 'standee_varlik')
s = []
def k(ad, kosul): s.append(bool(kosul)); print(('PASS ' if kosul else 'FAIL ') + ad)
sem = Image.open(os.path.join(V, 'KATMAN_sembol.png'))
es = T.pilot_esikleri(V)
k('P0 PASS: pilot katman kendisiyle fark 0', T.pilot_kiyas({a: Image.open(os.path.join(V, f'KATMAN_{a}.png')).convert('RGBA') for a in K.PARCALAR}, V)[1])
bozuk = {a: Image.open(os.path.join(V, f'KATMAN_{a}.png')).convert('RGBA') for a in K.PARCALAR}
a = np.array(bozuk['sembol']); a[a[..., 3] > 0, 0] = np.clip(a[a[..., 3] > 0, 0].astype(int) + 20, 0, 255); bozuk['sembol'] = Image.fromarray(a)
k('P0 FAIL: rengi kaydirilmis katman', not T.pilot_kiyas(bozuk, V)[1])
k('G3 PASS: ayni cift katmanlari <= esik', all(T.de00(T.lab_ortanca(sem), T.lab_ortanca(Image.open(os.path.join(V, f'KATMAN_{x}.png')))) <= es['de_esik'] for x in K.PARCALAR))
mavi = np.array(sem.convert('RGBA')); mavi[..., 2] = mavi[..., 0]; mavi[..., 0] = 40
k('G3 FAIL: altin olmayan renk', T.de00(T.lab_ortanca(sem), T.lab_ortanca(Image.fromarray(mavi))) > es['de_esik'])
k('G4 PASS: pilot kenar <= esik', all(T.kenar_alfa(Image.open(os.path.join(V, f'KATMAN_{x}.png'))) <= T.KENAR_ESIK for x in K.PARCALAR))
kesik = np.array(sem.convert('RGBA')); kesik[0, 10, 3] = 255
k('G4 FAIL: kenarda gorunur piksel', T.kenar_alfa(Image.fromarray(kesik)) > T.KENAR_ESIK)
daire = np.zeros((200, 200), np.uint8); yy, xx = np.mgrid[0:200, 0:200]; daire[(xx - 100) ** 2 + (yy - 100) ** 2 < 80 ** 2] = 255
cubuk = np.zeros((200, 200), np.uint8); cubuk[10:190, 90:110] = 255; cubuk[90:110, 10:190] = 255
dm, cm = T.maske(Image.fromarray(daire)), T.maske(Image.fromarray(cubuk))
k('G1/G2 PASS: ayni maske IoU 1', T.iou(dm, dm) == 1.0)
k('G1/G2 FAIL: farkli sekil IoU dusuk', T.iou(dm, cm) < 0.5)
k('cift listesi 78 ve tekil', len(T.ciftler()) == 78 and len(set(T.ciftler())) == 78)
print(f'\n{sum(s)}/{len(s)} PASS'); sys.exit(0 if all(s) else 1)
