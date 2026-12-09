# galeri78 MANIFEST'inde K4'u duzeltilmis tanimla yeniden hesaplar (render yok). Bilinen PASS + FAIL denemeli.
import json, os, copy, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import galeri78 as G
D, OUT = G.D, G.OUT
pilot_olc = json.load(open(D + 'pilot/dortgenler.json'))
ref = json.load(open(G.K4_ICERIK_REF))['olcum']
def k4(olc, ref, pilot):
    hata = []
    for ad, v in olc.items():
        for key in G.GEOM[v['urun']]:
            r = ref[ad][key] if (v['urun'] == 'cam' and key in G.ICERIK) else pilot[ad][key]
            if v[key] != r: hata.append(f'{ad}.{key}')
        if v['tasarim_disari_px'] != 0: hata.append(f'{ad}.tasarim_disari_px={v["tasarim_disari_px"]}')
    return hata or 'PASS'
m = json.load(open(OUT + 'MANIFEST.json'))
if not os.path.exists(OUT + 'MANIFEST_k4eski.json'): json.dump(m, open(OUT + 'MANIFEST_k4eski.json', 'w'), indent=1)
P = G.PILOT; olcP = json.load(open(OUT + P + '/olcum.json'))
# bilinen FAIL'ler
eski = {ad: pilot_olc[ad] for ad in pilot_olc}  # eski tanim: icerik anahtari D1 olcumuyle
f1 = k4(olcP, eski, pilot_olc) != 'PASS'
r2 = copy.deepcopy(ref); r2['cam_g8_kutu']['en_boy_sapma_yuzde'] += 0.01; f2 = k4(olcP, r2, pilot_olc) != 'PASS'
o3 = copy.deepcopy(olcP); o3['cam_g3_raf']['tasarim_dortgeni_TL_TR_BR_BL'][0][0] += 1; f3 = k4(o3, ref, pilot_olc) != 'PASS'
o4 = copy.deepcopy(olcP); o4['std_g9_raf']['panel_alani_px'] += 1; f4 = k4(o4, ref, pilot_olc) != 'PASS'
m['kapilar']['K4_tanim'] = ('geometri anahtarlari pilot/dortgenler.json ile birebir; cam icerik oranlari (' + ','.join(G.ICERIK) +
    ') pilot yolunun ayni (siparis yolu) tasarimla olcumuyle birebir (_arac/k4ref/K4_icerik_ref.json); tasarim_disari_px 0')
m['kapilar']['K4_bilinen_fail'] = dict(eski_D1_referansi=f1, ref_0_01_kaydirma=f2, cam_dortgen_1px=f3, std_panel_alani_1px=f4)
cl = sorted(m['ciftler'])
for c in cl:
    v = m['ciftler'][c]; v['K4'] = k4(json.load(open(OUT + c + '/olcum.json')), ref, pilot_olc)
    v['sonuc'] = 'PASS' if v['K4'] == 'PASS' and all(x['sonuc'] == 'PASS' for x in v['K3'].values()) else 'FAIL'
kalan = [c for c in cl if m['ciftler'][c]['sonuc'] != 'PASS']
m['ozet'].update(PASS=len(cl) - len(kalan), FAIL=kalan)
json.dump(m, open(OUT + 'MANIFEST.json', 'w'), indent=1)
print('K4 bilinen FAIL', m['kapilar']['K4_bilinen_fail']); print('SONUC', json.dumps(m['ozet']))
sys.exit(0 if not kalan and f1 and f2 and f3 and f4 else 1)
