"""Pilot kodu (pilotyol = yerlestir_pilot_yedek.py, yalniz gorsel kayit yolu _arac/k4ref/) ESKI D1 + O1 ile:
dortgenler pilot/dortgenler.json ile birebir mi; uretilen PNG'ler pilot/ PNG'leriyle bayt bayt ayni mi. pilot/ klasorune yazmaz."""
import hashlib, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pilotyol as P
D = P.D; ORTAK = D + '_arac/k4ref/'
assert P.D1.endswith('cam_odul/onizleme/D1_kazima_SB_1425x2250.png'), P.D1
sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
kose = json.load(open(D + 'pilot/kose_cam.json'))
sonuc = {ad: P.cam(ad, kose[ad]) for ad in P.CAM}
sonuc.update({ad: P.std(ad) for ad in P.STD})
ref = json.load(open(D + 'pilot/dortgenler.json'))
fark = {ad: {k: (sonuc[ad].get(k), ref[ad].get(k)) for k in set(sonuc[ad]) | set(ref[ad]) if sonuc[ad].get(k) != ref[ad].get(k)} for ad in ref}
fark = {k: v for k, v in fark.items() if v}
png = {ad: dict(pilot=sha(D + 'pilot/' + ad + '.png'), yeniden=sha(ORTAK + ad + '.png')) for ad in P.CAM + P.STD}
for v in png.values(): v['ayni'] = v['pilot'] == v['yeniden']
out = dict(D1=P.D1, D1_sha=sha(P.D1), O1=P.O1, O1_sha=sha(P.O1), anahtar_ayni=sorted(sonuc) == sorted(ref),
           dortgenler_birebir=(not fark and sorted(sonuc) == sorted(ref)), fark=fark, png=png, png_hepsi_ayni=all(v['ayni'] for v in png.values()))
json.dump(out, open(ORTAK + 'pilot_yeniden_sonuc.json', 'w'), indent=1)
print('dortgenler birebir:', out['dortgenler_birebir'], '| png hepsi ayni:', out['png_hepsi_ayni'], '| fark:', json.dumps(fark)[:300])
for ad, v in png.items(): print(ad, 'AYNI' if v['ayni'] else 'FARKLI')
