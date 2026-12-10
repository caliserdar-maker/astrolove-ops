# galeri78 MANIFEST'inde K4'u duzeltilmis tanimla yeniden hesaplar (render yok). Bilinen PASS + FAIL denemeli.
import json, os, copy, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import galeri78 as G
D, OUT = G.D, G.OUT
pilot_olc = json.load(open(D + 'pilot/dortgenler.json'))
ref = json.load(open(G.K4_ICERIK_REF))['olcum']
k4 = G.k4_kontrol  # galeri78.py'deki GERCEK kapi (kopya fonksiyon yok)
m = json.load(open(OUT + 'MANIFEST.json'))
if not os.path.exists(OUT + 'MANIFEST_k4eski.json'): json.dump(m, open(OUT + 'MANIFEST_k4eski.json', 'w'), indent=1)
P = G.PILOT; olcP = json.load(open(OUT + P + '/olcum.json'))
# bilinen FAIL'ler
eski = {ad: pilot_olc[ad] for ad in pilot_olc}  # eski tanim: icerik anahtari D1 olcumuyle
f1 = k4(olcP, eski, pilot_olc) != 'PASS'
r2 = copy.deepcopy(ref); r2['cam_g8_kutu']['en_boy_sapma_yuzde'] += 0.01; f2 = k4(olcP, r2, pilot_olc) != 'PASS'
o3 = copy.deepcopy(olcP); o3['cam_g3_raf']['tasarim_dortgeni_TL_TR_BR_BL'][0][0] += 1; f3 = k4(o3, ref, pilot_olc) != 'PASS'
o4 = copy.deepcopy(olcP); o4['std_g9_raf']['panel_alani_px'] += 1; f4 = k4(o4, ref, pilot_olc) != 'PASS'
o7 = copy.deepcopy(olcP); o7['cam_g5_yakin']['tasarim_disari_px'] = 1; f7 = k4(o7, ref, pilot_olc) != 'PASS'
m['kapilar']['K4_tanim'] = ('geometri anahtarlari pilot/dortgenler.json ile birebir; cam icerik oranlari (' + ','.join(G.ICERIK) +
    ') pilot yolunun ayni (siparis yolu) tasarimla olcumuyle birebir (_arac/k4ref/K4_icerik_ref.json); tasarim_disari_px 0')
m['kapilar']['K4_bilinen_fail'] = dict(eski_D1_referansi=f1, ref_0_01_kaydirma=f2, cam_dortgen_1px=f3, std_panel_alani_1px=f4, tasarim_disari_1px=f7)
# K2 bilinen PASS + FAIL (galeri78.k2_kontrol / cift_sonuc)
vP = copy.deepcopy(m['ciftler'][P]); k2p = G.cift_sonuc(vP) == 'PASS' and vP['K2'] == 'PASS'
v5 = copy.deepcopy(m['ciftler'][P]); v5['K2_cam_kenar_payi'] = dict(v5['K2_cam_kenar_payi'], alt=19); f5 = G.cift_sonuc(v5) == 'FAIL'
v6 = copy.deepcopy(m['ciftler'][P]); v6.pop('K2_cam_kenar_payi'); f6 = G.cift_sonuc(v6) == 'FAIL'
m['kapilar']['K2_bilinen'] = dict(pilot_PASS=k2p, kenar_19px_FAIL=f5, pay_kaydi_yok_FAIL=f6)
cl = sorted(m['ciftler'])
for c in cl:
    v = m['ciftler'][c]; v['K4'] = k4(json.load(open(OUT + c + '/olcum.json')), ref, pilot_olc)
    v['sonuc'] = G.cift_sonuc(v)
kalan = [c for c in cl if m['ciftler'][c]['sonuc'] != 'PASS']
m['ozet'].update(PASS=len(cl) - len(kalan), FAIL=kalan)
json.dump(m, open(OUT + 'MANIFEST.json', 'w'), indent=1)
print('K4 bilinen FAIL', m['kapilar']['K4_bilinen_fail']); print('SONUC', json.dumps(m['ozet']))
print('K2 bilinen', m['kapilar']['K2_bilinen'])
sys.exit(0 if not kalan and f1 and f2 and f3 and f4 and f7 and k2p and f5 and f6 else 1)
