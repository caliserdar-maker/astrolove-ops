#!/usr/bin/env python3
"""standee_toplu kapilari: bilinen PASS + bilinen FAIL (sentetik + onayli pilot katman). Ag yok."""
import os, socket, sys
socket.socket = lambda *a, **k: (_ for _ in ()).throw(RuntimeError('ag kapali'))   # test agi kapali
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import standee_toplu as T
import standee_katman as K

V = os.path.join(K.KOK, 'standee_varlik')
s = []
def k(ad, kosul, ek=''): s.append(bool(kosul)); print(('PASS ' if kosul else 'FAIL ') + ad + (f'  {ek}' if ek else ''))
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
hale = np.array(sem.convert('RGBA')); hale[0, :, 3] = 20     # gorunur hale: eski 40 esiginden gecerdi
k('G4 FAIL: kenarda alfa 20 hale', T.kenar_alfa(Image.fromarray(hale)) > T.KENAR_ESIK)
hale2 = np.array(sem.convert('RGBA')); hale2[0, :, 3] = 12
k('G4 PASS: olculen en buyuk 12 gecer', T.kenar_alfa(Image.fromarray(hale2)) <= T.KENAR_ESIK)
import json, tempfile
bil = json.load(open(os.path.join(V, 'KATMAN_BILGI.json')))
kat = {x: Image.open(os.path.join(V, f'KATMAN_{x}.png')).convert('RGBA') for x in K.PARCALAR}
tuval = Image.new('RGB', (2000, 3000), (8, 12, 40))
for x, im in kat.items():
    tuval.paste(im.convert('RGB'), tuple(bil[x]['ofset']), Image.fromarray((np.array(im)[..., 3] > 0).astype(np.uint8) * 255))
yol = os.path.join(tempfile.mkdtemp(), 'poster.png'); tuval.save(yol)
k('G3b PASS: katman = posterdeki altin', max(T.poster_de(kat, bil, yol).values()) <= T.G3B_PAY)
boyali = dict(kat); b = np.array(kat['sembol']); b[..., 0] = np.clip(b[..., 0].astype(int) - 40, 0, 255); boyali['sembol'] = Image.fromarray(b)
k('G3b FAIL: standee altini posterden farkli', max(T.poster_de(boyali, bil, yol).values()) > T.G3B_PAY)
# kapilar() gercek fonksiyonu: bilinen PASS + her kapi icin bilinen FAIL (sentetik burc/sembol maskeleri)
def sekil(n):
    m = np.zeros((128, 128), bool); yy, xx = np.mgrid[0:128, 0:128]
    return {0: (xx - 64) ** 2 + (yy - 64) ** 2 < 40 ** 2, 1: (abs(xx - 64) < 10) | (abs(yy - 64) < 10), 2: (xx + yy) % 40 < 12, 3: xx < 30}[n]
TUM = ['AA_BB', 'CC_DD']
ana = {'AA_BB': sekil(0), 'CC_DD': sekil(1)}
tpl = {'AA': sekil(2), 'BB': sekil(3), 'CC': sekil(0), 'DD': sekil(1)}
sab = lambda b, haric: tpl[b]
es2 = dict(de_esik=3.0, g3b_esik=1.0)
iyi = dict(sembol=sekil(0), burc_a=sekil(2), burc_b=sekil(3))
g5_iyi = dict(sol=4.7, ust=-8.6, sag=-0.9, alt=48.3)             # CANCER_LIBRA olcumu (sembol_alfa test verisi)
KAB = dict(ciftler={'AA_BB': dict(sol=-2.4, ust=1.3, sag=-160.3, alt=-155.2)})   # ARIES_LEO kaydi, sentetik cift adinda
KAB0 = dict(ciftler={})
olc = lambda **u: dict(dict(g3={'x': 0.5}, g3b={'x': 0.0}, g4={'x': 9}, g5=g5_iyi), **u)
def kapi_(m=iyi, o=None, kabul=KAB0):
    return T.kapilar('AA_BB', m, o or olc(), ana, TUM, sab, sorted(tpl), es2, kabul)
k('kapilar PASS: dogru sembol/burc/olcum', kapi_()['sonuc'] == 'PASS')
k('kapilar G1 FAIL: yanlis cift sembolu', kapi_(dict(iyi, sembol=sekil(1)))['kapi']['G1'] is False)
k('kapilar G2 FAIL: burclar yer degistirmis', kapi_(dict(iyi, burc_a=sekil(3), burc_b=sekil(2)))['kapi']['G2'] is False)
k('kapilar G3 FAIL: cift ici altin farki', kapi_(o=olc(g3={'x': 5.0}))['kapi']['G3'] is False)
k('kapilar G3b FAIL: kaynak posterden fark', kapi_(o=olc(g3b={'x': 2.0}))['kapi']['G3b'] is False)
k('kapilar G4 FAIL: kenar alfa 16', kapi_(o=olc(g4={'x': 16}))['sonuc'] == 'FAIL')
k('kapilar G5 PASS: AQUARIUS_LEO (alt -125 sinanmaz)', kapi_(o=olc(g5=dict(sol=-0.1, ust=-3.6, sag=0.3, alt=-125.5))) ['sonuc'] == 'PASS')
k('kapilar G5 FAIL: GEMINI_VIRGO sag -179.5 (kabul listesi bos)', kapi_(o=olc(g5=dict(sol=-20.4, ust=8.4, sag=-179.5, alt=-106.9))) ['sonuc'] == 'FAIL')
k('kapilar G5 FAIL: LEO_SCORPIO ust +162.4 (kabul listesi bos)', kapi_(o=olc(g5=dict(sol=-2.2, ust=162.4, sag=2.4, alt=209.0))) ['kapi']['G5'] is False)
ar = kapi_(o=olc(g5=KAB['ciftler']['AA_BB']), kabul=KAB)
k('kapilar G5 KABUL: kabul listesindeki kayitli olcum (ARIES_LEO kaydi)', ar['sonuc'] == 'KABUL' and ar['g5_durum'] == 'KABUL')
k('kapilar G5 FAIL: kabul cifti kayittan sapti (sag -300)', kapi_(o=olc(g5=dict(KAB['ciftler']['AA_BB'], sag=-300.0)), kabul=KAB)['sonuc'] == 'FAIL')
k('kapilar KABUL cifti baska kapidan FAIL ise sonuc FAIL', kapi_(o=olc(g5=KAB['ciftler']['AA_BB'], g4={'x': 16}), kabul=KAB)['sonuc'] == 'FAIL')
k('kapilar kabul cifti artik PASS ise sonuc FAIL (katman degismis)', kapi_(o=olc(), kabul=KAB)['sonuc'] == 'FAIL')
k('gercek kabul listesi yuklenir (3 cift, kapsam standee)', sorted(T.SA.kabul_yukle(urun='standee')['ciftler']) == ['ARIES_LEO', 'GEMINI_VIRGO', 'LEO_SCORPIO'])
k('kapilar kabul verilmezse bos kabul: kabul kaydi FAIL', T.kapilar('AA_BB', iyi, olc(g5=KAB['ciftler']['AA_BB']), ana, TUM, sab, sorted(tpl), es2)['sonuc'] == 'FAIL')
# main yolu (inceleme bulgusu 1): motor koku, G5 olcumu gercek veriyle, kosu karari / cikis kodu
k('motor_kok: is akisi yolu _sg/motor_gpt/girdi78/ana -> _sg/motor_gpt', T.motor_kok('_sg/motor_gpt/girdi78/ana') == os.path.abspath('_sg/motor_gpt'))
k('motor_kok: --motor verilirse o', T.motor_kok('_sg/x/y/ana', '/m') == '/m')
VERI = json.load(open(os.path.join(HERE, 'test_veri', 'sembol_kenar_5cift.json')))
YER = {c: v['yerlesim'] for c, v in VERI['ciftler'].items()}
g5p = T.g5_olc('CANCER_LIBRA', bil, YER, VERI['cember'])                      # onayli pilot KATMAN_BILGI (standee_varlik)
k('g5_olc bilinen PASS: onayli pilot CANCER_LIBRA', T.SA.kenar_gecer(g5p) and abs(g5p['sol'] - 4.7) < 0.1, str(g5p))
GERCEK_KAB = T.SA.kabul_yukle(urun='standee')
for c_, bek in (('AQUARIUS_LEO', 'PASS'), ('ARIES_LEO', 'KABUL'), ('GEMINI_VIRGO', 'KABUL'), ('LEO_SCORPIO', 'KABUL')):
    g = T.g5_olc(c_, {'sembol': {'kutu_poster': VERI['ciftler'][c_]['kutu_poster']}}, YER, VERI['cember'])
    d_ = T.SA.degerlendir({c_: g}, GERCEK_KAB)['durum'][c_]
    k(f'g5_olc + gercek kabul: {c_} -> {bek}', d_ == bek, str(g))
    k(f'g5_olc kabulsuz: {c_} -> {"PASS" if bek == "PASS" else "FAIL"}', T.SA.degerlendir({c_: g}, T.SA.BOS_KABUL)['durum'][c_] == ('PASS' if bek == 'PASS' else 'FAIL'))
import inspect, re
_m = re.sub(r'\s+', ' ', inspect.getsource(T.main))     # main baglantisi (2. tur bulgusu 1): main e2e yalniz Actions'ta kosar
k('main baglantisi: G5 olcumu g5_olc ile', 'g5=g5_olc(c, bil, yerlesim, cember)' in _m)
k('main baglantisi: kabul standee kapsamiyla yuklenir', "kabul = SA.kabul_yukle(a.kabul, urun='standee')" in _m)
k('main baglantisi: kapilar kabul ile cagrilir', 'sorted(ornek), es, kabul))' in _m)
k('main baglantisi: karar ozet ile, cikis kodu rc', 'kalan, kabul_c, rc = ozet(cl, sonuc)' in _m and _m.rstrip().endswith('sys.exit(rc)'))
k('main baglantisi: motor koku motor_kok ile', 'SA.motor_yukle(motor_kok(a.ana, a.motor))' in _m)
# kapilar varsayilan kabul BOS (mutasyon M27): gercek kabul cifti adi + gercek olcum, kabul verilmezse FAIL, verilirse KABUL
TUM2 = ['ARIES_LEO', 'CC_DD']; ana2 = {'ARIES_LEO': sekil(0), 'CC_DD': sekil(1)}
tpl2 = {'ARIES': sekil(2), 'LEO': sekil(3), 'CC': sekil(0), 'DD': sekil(1)}
g5_ar = {x: GERCEK_KAB['ciftler']['ARIES_LEO'][x] for x in ('sol', 'ust', 'sag', 'alt')}
ar_bos = T.kapilar('ARIES_LEO', iyi, olc(g5=g5_ar), ana2, TUM2, lambda b_, h_: tpl2[b_], sorted(tpl2), es2)
ar_kab = T.kapilar('ARIES_LEO', iyi, olc(g5=g5_ar), ana2, TUM2, lambda b_, h_: tpl2[b_], sorted(tpl2), es2, GERCEK_KAB)
k('kapilar ARIES_LEO kabul verilmezse FAIL (varsayilan bos kabul)', ar_bos['sonuc'] == 'FAIL' and ar_bos['kapi']['G1'] and ar_bos['kapi']['G2'], ar_bos['sonuc'])
k('kapilar ARIES_LEO gercek kabul listesiyle KABUL', ar_kab['sonuc'] == 'KABUL', ar_kab['sonuc'])
CL = ['A_A', 'B_B', 'C_C']
k('ozet: PASS + KABUL -> cikis 0', T.ozet(CL, {'A_A': {'sonuc': 'PASS'}, 'B_B': {'sonuc': 'KABUL'}, 'C_C': {'sonuc': 'PASS'}}) == ([], ['B_B'], 0))
k('ozet: bir FAIL -> cikis 3', T.ozet(CL, {'A_A': {'sonuc': 'PASS'}, 'B_B': {'sonuc': 'FAIL'}, 'C_C': {'sonuc': 'KABUL'}}) == (['B_B'], ['C_C'], 3))
k('ozet: sonucu olmayan cift (hata) FAIL', T.ozet(CL, {'A_A': {'sonuc': 'PASS'}, 'B_B': {'sonuc': 'PASS'}})[0] == ['C_C'])
temiz = np.zeros((400, 400), np.uint8); temiz[50:250, 100:300] = 255; temiz[260:272, 100:112] = 255   # 144 px gercek parca
lekeli = temiz.copy(); lekeli[398, 5] = 255; lekeli[5:7, 390:393] = 255
m0 = T.maske(Image.fromarray(temiz))
k('leke: temizlenmeden maske bozulur (bilinen FAIL)', T.iou(T.maske(Image.fromarray(lekeli)), m0) < 0.8)
k('leke: temizlenince referans = temiz', np.array_equal(T.maske(T.referans_temizle(Image.fromarray(lekeli))), m0))
k('leke: 100 px ustu gercek parca korunur', np.array_equal(np.array(T.referans_temizle(Image.fromarray(temiz))), temiz))
k('leke: standee referansi ortak kuralla ayni (sembol_alfa.leke_sil)', np.array_equal(np.array(T.referans_temizle(Image.fromarray(lekeli))), T.SA.leke_sil(lekeli)))
k('cift listesi 78 ve tekil', len(T.ciftler()) == 78 and len(set(T.ciftler())) == 78)
print(f'\n{sum(s)}/{len(s)} PASS'); sys.exit(0 if all(s) else 1)
