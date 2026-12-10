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
f8 = k4({}, ref, pilot_olc) != 'PASS'                                                     # bos olcum.json
o9 = copy.deepcopy(olcP); o9.pop('std_g4_hediye'); f9 = k4(o9, ref, pilot_olc) != 'PASS'    # eksik sahne
o10 = copy.deepcopy(olcP); o10['cam_g4_hediye'].pop('plaka_yukseklik_en'); f10 = k4(o10, ref, pilot_olc) != 'PASS'   # eksik anahtar
o11 = copy.deepcopy(olcP); o11['cam_g4_hediye']['fazla'] = 1; f11 = k4(o11, ref, pilot_olc) != 'PASS'                # fazla anahtar
o13 = copy.deepcopy(olcP); o13['cam_g99_fazla'] = copy.deepcopy(olcP['cam_g3_raf']); f13 = k4(o13, ref, pilot_olc) != 'PASS'   # fazla sahne
o14 = copy.deepcopy(olcP); o14['cam_g3_raf'] = None; f14 = k4(o14, ref, pilot_olc) != 'PASS'   # sahne kaydi bos (None)
import tempfile, shutil, hashlib, io
import numpy as np
from PIL import Image
tk = tempfile.mkdtemp() + '/'
_b = io.BytesIO(); Image.fromarray(np.random.default_rng(7).integers(0, 255, (96, 96, 3), dtype=np.uint8)).save(_b, 'JPEG', quality=90)
JPG = _b.getvalue()
for ad in pilot_olc: open(tk + ad + '.jpg', 'wb').write(JPG)
k4p_klasor = k4(olcP, ref, pilot_olc, tk) == 'PASS'                                        # bilinen PASS: tum jpg gercek ve tam
H = tk + 'std_g9_raf.jpg'
def jf(icerik):                                                                            # tek sahne jpg'si bozulur, kapi FAIL vermeli
    if icerik is None: os.remove(H)
    else: open(H, 'wb').write(icerik)
    r = k4(olcP, ref, pilot_olc, tk) != 'PASS'; open(H, 'wb').write(JPG); return r
_p = io.BytesIO(); Image.new('RGB', (96, 96)).save(_p, 'PNG')
f12 = jf(None)                                                                             # eksik gorsel
f15 = jf(b'')                                                                              # 0 bayt
f16 = jf(b'bozuk' * 40)                                                                    # acilamayan dosya
f17 = jf(JPG[:len(JPG) // 2])                                                              # kesik JPEG (bas var, veri yarim)
f18 = jf(_p.getvalue())                                                                    # .jpg adli PNG
k4p_klasor = k4p_klasor and k4(olcP, ref, pilot_olc, tk) == 'PASS'                         # geri yuklenince yine PASS
shutil.rmtree(tk)
m['kapilar']['K4_tanim'] = ('geometri anahtarlari pilot/dortgenler.json ile birebir; cam icerik oranlari (' + ','.join(G.ICERIK) +
    ') pilot yolunun ayni (siparis yolu) tasarimla olcumuyle birebir (_arac/k4ref/K4_icerik_ref.json); tasarim_disari_px 0. '
    'FAIL kosullari (fail-closed): olcum bos ya da sozluk degil; sahne kumesi pilot ile farkli (eksik ya da fazla sahne); '
    'sahne kaydi sozluk degil (None dahil); sahnenin anahtar kumesi farkli (eksik ya da fazla anahtar); urun farkli; '
    'geometri anahtari farkli; tasarim_disari_px != 0; cikti klasorunde sahne jpg yok, 0 bayt, acilamiyor, kesik ya da JPEG degil '
    '(galeri78.jpg_saglam: Image.open + load + format JPEG)')
B = chr(92)
def _anon(s):
    for k in ('<KOK>', B.join(['C:', 'Users', 'Serdar', 'astrolove-deneme']),
              (B * 2).join(['C:', 'Users', 'Serdar', 'astrolove-deneme']), '<KOK>'):
        s = s.replace(k, '<KOK>')
    return s
def _sha(p, anon=False):
    b = open(p, 'rb').read()
    return hashlib.sha256(_anon(b.decode('utf-8')).encode('utf-8') if anon else b).hexdigest()
_kod = {'galeri78.py': os.path.abspath(G.__file__), 'k4_yeniden.py': os.path.abspath(__file__)}
m['kod_sha256'] = {ad: dict(yerel=_sha(p), depo_kopyasi=_sha(p, True)) for ad, p in _kod.items()}
m['kapilar']['K4_bilinen_fail'] = dict(eski_D1_referansi=f1, ref_0_01_kaydirma=f2, cam_dortgen_1px=f3, std_panel_alani_1px=f4, tasarim_disari_1px=f7,
                                       bos_olcum=f8, eksik_sahne=f9, eksik_anahtar=f10, fazla_anahtar=f11, eksik_gorsel=f12,
                                       fazla_sahne=f13, sahne_kaydi_bos=f14, gorsel_0_bayt=f15, gorsel_acilamiyor=f16,
                                       gorsel_kesik_jpeg=f17, gorsel_png=f18)
m['kapilar']['K4_bilinen_pass'] = dict(pilot_klasorlu=k4p_klasor)
# K2 bilinen PASS + FAIL (galeri78.k2_kontrol / cift_sonuc)
vP = copy.deepcopy(m['ciftler'][P]); k2p = G.cift_sonuc(vP) == 'PASS' and vP['K2'] == 'PASS'
v5 = copy.deepcopy(m['ciftler'][P]); v5['K2_cam_kenar_payi'] = dict(v5['K2_cam_kenar_payi'], alt=19); f5 = G.cift_sonuc(v5) == 'FAIL'
v6 = copy.deepcopy(m['ciftler'][P]); v6.pop('K2_cam_kenar_payi'); f6 = G.cift_sonuc(v6) == 'FAIL'
m['kapilar']['K2_bilinen'] = dict(pilot_PASS=k2p, kenar_19px_FAIL=f5, pay_kaydi_yok_FAIL=f6)
# cift_sonuc K3 / K4 bilinen FAIL (sart silinirse kirilir)
def cs(**d):
    v = copy.deepcopy(m['ciftler'][P]); v['K4'] = 'PASS'; v.update(d); return G.cift_sonuc(v)
k3k4 = dict(pilot_PASS=cs() == 'PASS', K4_FAIL=cs(K4=['x']) == 'FAIL', K4_yok=cs(K4=None) == 'FAIL',
            K3_bir_sahne_FAIL=cs(K3=dict(m['ciftler'][P]['K3'], cam_g8_kutu=dict(m['ciftler'][P]['K3']['cam_g8_kutu'], sonuc='FAIL'))) == 'FAIL',
            K3_bos=cs(K3={}) == 'FAIL',
            K3_eksik_sahne=cs(K3={a: x for a, x in m['ciftler'][P]['K3'].items() if a != 'std_g9_raf'}) == 'FAIL')
m['kapilar']['cift_sonuc_bilinen'] = k3k4
cl = sorted(m['ciftler'])
for c in cl:
    v = m['ciftler'][c]; v['K4'] = k4(json.load(open(OUT + c + '/olcum.json')), ref, pilot_olc, OUT + c + '/')
    v['sonuc'] = G.cift_sonuc(v)
kalan = [c for c in cl if m['ciftler'][c]['sonuc'] != 'PASS']
m['ozet'].update(PASS=len(cl) - len(kalan), FAIL=kalan)
json.dump(m, open(OUT + 'MANIFEST.json', 'w'), indent=1)
print('K4 bilinen FAIL', m['kapilar']['K4_bilinen_fail']); print('SONUC', json.dumps(m['ozet']))
print('K2 bilinen', m['kapilar']['K2_bilinen']); print('K4 bilinen PASS', m['kapilar']['K4_bilinen_pass'])
print('cift_sonuc bilinen', k3k4)
print('kod_sha256', json.dumps(m['kod_sha256']))
kf = m['kapilar']['K4_bilinen_fail']
print(f"K4 bilinen FAIL yakalanan {sum(kf.values())}/{len(kf)}; cift_sonuc {sum(k3k4.values())}/{len(k3k4)}")
sys.exit(0 if not kalan and all(kf.values()) and k4p_klasor and k2p and f5 and f6 and all(k3k4.values()) else 1)
