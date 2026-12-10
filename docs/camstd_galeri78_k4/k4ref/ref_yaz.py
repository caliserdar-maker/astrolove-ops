# K4 cam icerik referansi: pilot yolu (tam kare, pilot kodu) PILOT ciftin siparis yolu tasarimiyla
import sys, json, hashlib
sys.path.insert(0, sys.argv[1]); import pilotyol as P
D = P.D; c = 'CANCER_LIBRA'; kose = json.load(open(D + 'pilot/kose_cam.json'))
P.D1 = D + 'galeri78/' + c + '/tasarim_cam_1425x2250.png'
olc = {ad: P.cam(ad, kose[ad]) for ad in P.CAM}
json.dump({'cift': c, 'tasarim_sha256': hashlib.sha256(open(P.D1, 'rb').read()).hexdigest(),
           'kod': '_arac/yerlestir_pilot_yedek.py (cikti yolu _arac/k4ref)', 'olcum': olc},
          open(D + '_arac/k4ref/K4_icerik_ref.json', 'w'), indent=1)
print('yazildi', {ad: (v['en_boy_sapma_yuzde'], v['duzleme_geri_en_boy_sapma_yuzde']) for ad, v in olc.items()})
