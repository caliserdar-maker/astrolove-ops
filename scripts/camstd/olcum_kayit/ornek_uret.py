# S4/Q kalite olcumu icin temiz standee ornekleri (siparis yolu: S.kapilar -> uret). Cikti: <OUT>/<n>_<cift>.png + .json
import sys, os, json, time
OPS, MOT, KAT, OUT = sys.argv[1:5]
sys.path.insert(0, OPS + '/scripts/camstd'); os.environ['MOTOR_KOK'] = MOT
import standee_kisisel as K, siparis_cam_std as S
ORN = [('CANCER_LIBRA', 'Emily', 'James', 'It Began With a Kiss in the Rain'),
       ('AQUARIUS_ARIES', 'Al', 'Bo', 'Love'),
       ('GEMINI_VIRGO', 'Maximiliano', 'Alexandrina', 'Forever and Always, My Dearest Love'),
       ('LEO_LEO', 'Ana', 'Noah', ''),
       ('SCORPIO_TAURUS', 'Çağlayangül', 'şirin', 'Seni Seviyorum, Bir Ömür Boyu'),
       ('PISCES_SAGITTARIUS', 'WWWWWWWWWWW', 'MMMMMMMMMMM', 'Wherever You Go, I Will Follow You!'),
       ('CAPRICORN_LIBRA', "O'Neil", 'Mary-Ann', 'Two Hearts, One Home'),
       ('ARIES_CANCER', 'J.R.', 'Li', 'Est. 2019'),
       ('TAURUS_VIRGO', 'Sophia', 'Liam', 'Our Story Began Under the Stars'),
       ('AQUARIUS_AQUARIUS', 'Zoe', 'Elijah', 'i'),
       ('SAGITTARIUS_SCORPIO', 'Élodie', 'Bjørn', 'Toujours à toi, mon amour'),
       ('CANCER_LEO', 'IIIIIIIIIII', 'X', 'Always & Forever')]
alan = lambda c, i1, i2, m: ({'Name on the left': i1, 'Name on the right': i2} if c.split('_')[0] == c.split('_')[1]
                             else {f'Name under {c.split("_")[0].title()}': i1, f'Name under {c.split("_")[1].title()}': i2}) | {'Short message': m}
M = K.Motor(MOT); Yz = K.Yuzey(MOT); os.makedirs(OUT, exist_ok=True)
for n, (c, i1, i2, m) in enumerate(ORN, 1):
    t = time.time(); r = S.kapilar('standee', c, alan(c, i1, i2, m))
    im, olc = K.uret(M, Yz, os.path.join(KAT, r['burc1'] + '_' + r['burc2']), OPS + '/standee_varlik', r['isim1'], r['isim2'], r['mesaj'])
    ad = f'{n:02d}_{r["burc1"]}_{r["burc2"]}'; im.save(os.path.join(OUT, ad + '.png'))
    json.dump(dict(r, olcum=olc), open(os.path.join(OUT, ad + '.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(ad, r['isim1'], r['isim2'], len(r['mesaj']), f'{time.time() - t:.0f}s', flush=True)
