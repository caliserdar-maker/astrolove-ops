# Kisisel siparis posteri, yeni yol (8 Eki 2026): ChatGPT ana sembol KATMANI (onayli, hazir) + motor (isim/tagline ve
# diger ogeler onayli ayarla) + renk_uyum. ChatGPT GEREKMEZ.
# Kullanim: python siparis_uret.py CIFT ISIM1 ISIM2 MESAJ_B64 KATMAN_PNG IS_KLASORU
#   CIFT ters sirada gelirse alfabetige cevrilir ve isimler de yer degistirir (isim1 = cift adindaki ILK burc, solda).
# Cikti: IS_KLASORU/AstroLoveArt_<Burc1>_<Burc2>.jpg (7200x10800 JPEG q100 ana kopya, 300 dpi) + _<OLCU>.jpg (Etsy teslim: secilen olcunun
#        tam pikseli @300 dpi, 4:4:4, < 20 MB; ortam OLCU, varsayilan 24x36; olcu.py yontem B) + _2000 onizleme + siparis.json
import sys, os, json, time, base64, subprocess, numpy as np, cv2
from PIL import Image
Image.MAX_IMAGE_PIXELS = None
T0 = time.time()
def log(*a): print(f'[{time.time()-T0:6.1f}s]', *a, flush=True)
B = os.environ.get('MOTOR_KOK', '/home/claude/blender') + '/'
PY = os.environ.get('MOTOR_PY', B + 'venv/bin/python')
cift, isim1, isim2, mesaj_b64, katman, IS = sys.argv[1:7]
tag = base64.b64decode(mesaj_b64).decode('utf-8').strip()
# 35 karakter siniri MUSTERININ YAZDIGI metne uygulanir (8 Eki 2026: & -> "and" donusumu KALDIRILDI; & ChatGPT isaretiyle dizilir).
if len(tag) > 35:
    log(f'FAIL tagline {len(tag)} karakter > 35; kisaltma yapilmaz')
    os.makedirs(IS, exist_ok=True)
    json.dump(dict(cift=cift, tagline=tag, karakter=len(tag), hata='tagline > 35 karakter'), open(f'{IS}/siparis.json', 'w'), indent=1, ensure_ascii=False)
    sys.exit(6)
b1, b2 = cift.upper().split('_')
if [b1, b2] != sorted([b1, b2]):
    b1, b2 = b2, b1; isim1, isim2 = isim2, isim1; log('cift alfabetige cevrildi, isimler yer degistirdi')
c = f'{b1}_{b2}'
os.makedirs(f'{IS}/{c}', exist_ok=True)
K = json.load(open(B + 'KILIT_GPTGIRDI.json'))
ortam = dict(os.environ, **K['ortam'], AYAR=json.dumps(K['AYAR']))
ortam['PALET_KAYNAK'] = B + 'palet/chatgpt_altin.png'
# 1) sablon alfa (isim, tagline, kucuk semboller, sonsuz; ana yerlesimi)
p = subprocess.run([PY, B + 'olustur_alfa_sablon.py', c, isim1, isim2, tag, f'{IS}/{c}_alfa.npz'], env=ortam, capture_output=True, text=True)
if p.returncode: print(p.stdout[-800:], p.stderr[-1500:]); sys.exit(2)
log('sablon tamam')
# 2) ana: onayli ChatGPT katmani (alfa + yuzey)
z = dict(np.load(f'{IS}/{c}_alfa.npz'))
ad = [str(a) for a in z['_ad']]; kon = z['_konum'].copy()
ka = np.asarray(Image.open(katman).convert('RGBA')); kj = json.load(open(katman + '.json'))
i_ana = ad.index('ana')
# katman payli olabilir (kesik uc duzeltmesi, ders 171): kaynak kutusu sablonla ayni olmali, ana kutusu katmanin payli kutusu olur
kk_ = (kj.get('kaynak_x', kj['x']), kj.get('kaynak_y', kj['y']), kj.get('kaynak_h', kj['h']), kj.get('kaynak_w', kj['w']))
if (int(kon[i_ana][0]), int(kon[i_ana][1]), *z['ana'].shape) != tuple(int(v) for v in kk_) or ka.shape[:2] != (kj['h'], kj['w']):
    log('HATA ana konum/boyut uyusmuyor', tuple(kon[i_ana]), z['ana'].shape, kk_, ka.shape[:2]); sys.exit(3)
z['ana'] = ka[..., 3].copy(); kon[i_ana] = (kj['x'], kj['y'])
# ChatGPT "&" (8 Eki 2026, Serdar onayli): tagline'daki her & icin amp_tagline kurallari (boy = buyuk harf, aralik = kelime boslugu)
amp = None
if '&' in tag:
    sys.path.insert(0, B); from amp_tagline import dizgi, amp_yukle
    amp = dizgi(tag, os.environ.get('FONT_KOK', '/home/claude/motor_klon/motor/font/'), *amp_yukle(B))
    i_t = ad.index('tagline'); z['tagline'] = amp['alfa']; kon[i_t] = (amp['x'], amp['y'])
    liste = []
    for i, q in enumerate(amp['ampler'], 1):
        np.save(f'{IS}/amp{i}_alfa.npy', q['alfa']); np.save(f'{IS}/amp{i}_yuzey.npy', q['yuzey'])
        liste.append(dict(x=q['x'], y=q['y'], alfa=f'{IS}/amp{i}_alfa.npy', yuzey=f'{IS}/amp{i}_yuzey.npy'))
    json.dump(liste, open(f'{IS}/amp.json', 'w'), indent=1)
    log('& dizgisi', json.dumps(amp['olcu']))
z['_konum'] = kon
if os.environ.get('HALKA_DUZELT') == '1':                              # 2 Ara 2026 ISIM_DUZEN (ilk No Names siparisi, musteri: burc adi yazisi yok)
    # ISIM_DUZEN bos = bugunku yol. A: isim1 / isim2 motordan ONCE alfadan cikar, diger ogeler yerinde. B: A + kucuk1 / kucuk2 sonsuzla ayni
    # satira (merkez y = sonsuz merkezi; sonsuz kutusundan ISIM_DUZEN_B_BOSLUK px; Serdar KARARLAR_20261202_137). Tam (isimli) sablon {c}_alfa_tam.npz.
    DUZEN = os.environ.get('ISIM_DUZEN', '')
    if DUZEN not in ('', 'A', 'B'):
        log('HATA ISIM_DUZEN', DUZEN); sys.exit(7)
    MESAJ_SATIRI = os.environ.get('MESAJ_SATIRI', '')                 # 3 Ara (musteri: mesaj satiri da olmasin): yok = tagline cizilmez; yalniz B
    if MESAJ_SATIRI not in ('', 'yok') or (MESAJ_SATIRI and DUZEN != 'B'):
        log('HATA MESAJ_SATIRI', MESAJ_SATIRI, 'ISIM_DUZEN', DUZEN); sys.exit(8)
    if DUZEN:
        np.savez_compressed(f'{IS}/{c}_alfa_tam.npz', **z)
        ad_ = [str(a) for a in z['_ad']]
        if DUZEN == 'B':                                               # Serdar 2 Ara (KARARLAR_20261202_137): sonsuz iki sembolun arasinda, tek satir;
            bos_ = int(os.environ.get('ISIM_DUZEN_B_BOSLUK', '600'))  # satir, ana / cember blogunun altiyla mesaj ustu arasinda DIKEY ORTADA
            # bosluk 600 px = 300 x 2 (Serdar 3 Ara kesin olcu: "mevcut boslugun 2 kati")
            def _bb(k_):                                               # (x0, y0, x1, y1) murekkep kutusu (alfa > 0), poster koordinati
                i_ = ad_.index(k_); a_ = z[k_]; ys_, xs_ = np.nonzero(a_ > 0); x_, y_ = kon[i_]
                return int(x_ + xs_.min()), int(y_ + ys_.min()), int(x_ + xs_.max() + 1), int(y_ + ys_.max() + 1)
            blok_alt = max(_bb('ana')[3], _bb('cember')[3]); tag_ust = _bb('tagline')[1]
            bk = {k_: _bb(k_) for k_ in ('kucuk1', 'sonsuz', 'kucuk2')}
            yuk = max(b_[3] - b_[1] for b_ in bk.values()); cy_ = (blok_alt + tag_ust) / 2
            # mesajsiz (Serdar 3 Ara 15:06 "dengelensin"): satir mesajli B ile AYNI yerde kalir; tum icerik motordan sonra dikeyde ortalanir (asagida KAYDIR)
            gen = {k_: b_[2] - b_[0] for k_, b_ in bk.items()}            # sonsuz TAM ortada (x 3600, Serdar "logo sembollerin arasina"); semboller
            s_sol = 3600 - gen['sonsuz'] / 2                            # sonsuzdan esit bos_ uzakta (inceleme 2 Ara YUKSEK 1: satir ortalamasi sonsuzu kaydiriyordu)
            xs_hedef = {'kucuk1': s_sol - bos_ - gen['kucuk1'], 'sonsuz': s_sol, 'kucuk2': s_sol + gen['sonsuz'] + bos_}
            for k_, b_ in bk.items():                                  # murekkep kutusu hedefe: x sol kenar, y dikey merkez cy_
                i_k = ad_.index(k_); dx_ = int(round(xs_hedef[k_])) - b_[0]; dy_ = int(round(cy_ - (b_[1] + b_[3]) / 2))
                kon[i_k] = (int(kon[i_k][0]) + dx_, int(kon[i_k][1]) + dy_)
            log('ISIM_DUZEN B satir merkez y', round(cy_, 1), 'blok alt', blok_alt, 'mesaj ust', tag_ust, 'satir yukseklik', yuk)
        cik_ = ('isim1', 'isim2') + (('tagline',) if MESAJ_SATIRI == 'yok' else ())
        kal = [i for i, a in enumerate(ad_) if a not in cik_]
        z = {k: v for k, v in z.items() if k not in cik_ + ('_ad', '_konum')}
        z['_konum'] = kon[kal]; z['_ad'] = np.array([ad_[i] for i in kal])
        log('ISIM_DUZEN', DUZEN, 'ogeler', [ad_[i] for i in kal])
        KAYDIR_DY = 0
        if DUZEN == 'B' and MESAJ_SATIRI == 'yok':                     # 3 Ara (Serdar 15:06 "dengelensin", Merkez secenek 2): icerik (tum ogelerin
            # KAYDIR-BAS                                               # murekkep ust .. alt) sayfada dikey ortalanir: ogeler VE zemin isima merkezi motor
            def _ya(k_):                                               # cizmeden ONCE dy kaydirilir (ayna dolgusu yok; zemin + yildiz motorda dogal)
                i_ = [str(a) for a in z['_ad']].index(k_); ys_ = np.nonzero((z[k_] > 0).any(1))[0]; y_ = int(z['_konum'][i_][1])
                return y_ + int(ys_.min()), y_ + int(ys_.max()) + 1
            yk_ = [_ya(str(a)) for a in z['_ad']]; ust_ = min(q[0] for q in yk_); alt_ = max(q[1] for q in yk_)
            KAYDIR_DY = int(round(((10800 - alt_) - ust_) / 2))
            kk_ = z['_konum'].copy(); kk_[:, 1] += KAYDIR_DY; z['_konum'] = kk_
            zt2_ = dict(np.load(f'{IS}/{c}_alfa_tam.npz')); kt_ = zt2_['_konum'].copy(); kt_[:, 1] += KAYDIR_DY; zt2_['_konum'] = kt_
            np.savez_compressed(f'{IS}/{c}_alfa_tam.npz', **zt2_)
            kj['y'] = int(kj['y']) + KAYDIR_DY                         # ChatGPT ana katmani bindirme konumu
            ZP_ = B + 'zemin_profil.json'; zpy_ = open(ZP_).read(); open(f'{IS}/zemin_profil.yedek.json', 'w').write(zpy_)
            zp_ = json.loads(zpy_); zp_['cy'] = zp_['cy'] + KAYDIR_DY * zp_['olcek'] / 7200; open(ZP_, 'w').write(json.dumps(zp_))
            log('KAYDIR dy', KAYDIR_DY, 'icerik', ust_, alt_, '-> ust bosluk', ust_ + KAYDIR_DY, 'alt bosluk', 10800 - alt_ - KAYDIR_DY, 'zemin cy', zp_['cy'])
            # KAYDIR-SON
np.savez_compressed(f'{IS}/{c}_alfa.npz', **z)
# 3) motor
p = subprocess.run([PY, B + 'uret_tam.py', f'{IS}/{c}'], env=dict(ortam, ALFA=f'{IS}/{c}_alfa.npz'), capture_output=True, text=True)
if p.returncode: print(p.stderr[-1500:]); sys.exit(4)
log('motor tamam')
# 4) ana katmani bindir (gpt_birlestir2 ile ayni)
x0, y0 = kj['x'], kj['y']; H, W = ka.shape[:2]
Pp = np.asarray(Image.open(f'{IS}/{c}/SV_BLENDER_tam.png').convert('RGB')).astype(np.float32)
A = ka[..., 3].astype(np.float32) / 255; Gw = ka[..., :3].astype(np.float32)
reg = Pp[y0:y0 + H, x0:x0 + W]; a3 = A[..., None]
Pp[y0:y0 + H, x0:x0 + W] = Gw * a3 + reg * (1 - a3)
rs = np.random.default_rng(11)
out = np.clip(np.round(Pp + rs.random(Pp.shape, dtype=np.float32) - rs.random(Pp.shape, dtype=np.float32)), 0, 255).astype(np.uint8)
Image.fromarray(out).save(f'{IS}/{c}/{c}_GPT_7200x10800.jpg', quality=100, subsampling=0)
if os.environ.get('HALKA_DUZELT') == '1':                              # 18 Kas siparis V2B (bayrak; varsayilan KAPALI): kayipsiz ara kopya,
    Image.fromarray(out).save(f'{IS}/{c}/{c}_GPT_7200x10800.png', compress_level=1)   # renk_uyum JPEG gidis-donusu yapmaz (halka kaynagi)
for f_ in ('SV_BLENDER_tam.png', 'SV_BLENDER_tam_q100.jpg', 'SV_BLENDER_2000.jpg'):
    if os.path.exists(f'{IS}/{c}/{f_}'): os.remove(f'{IS}/{c}/{f_}')
log('ana bindirildi')
# 5) renk uyumu (ogeler -> ana altini)
p = subprocess.run([PY, B + 'renk_uyum.py', c, IS, f'{IS}/son'], capture_output=True, text=True,
                   env=dict(os.environ, TESLIM_JPG=f'{IS}/son/{c}_teslim.jpg', CJPEG=B + 'bin/cjpeg-mozjpeg-4.1.1', **({'AMP_JSON': f'{IS}/amp.json'} if amp else {})))
print(p.stdout[-600:])
if p.returncode: print(p.stderr[-1500:]); sys.exit(5)
if os.environ.get('HALKA_DUZELT') == '1':                              # 3 Ara: KAYDIR zemin profili renk_uyum / teslim (olcu.py) sonrasi geri yuklenir
    if os.path.exists(f'{IS}/zemin_profil.yedek.json'):
        open(B + 'zemin_profil.json', 'w').write(open(f'{IS}/zemin_profil.yedek.json').read()); os.remove(f'{IS}/zemin_profil.yedek.json')
ad1, ad2 = b1.capitalize(), b2.capitalize()
son = f'{IS}/AstroLoveArt_{ad1}_{ad2}.jpg'
os.replace(f'{IS}/son/{c}/{c}_7200x10800.jpg', son)
os.replace(f'{IS}/son/{c}/{c}_2000.jpg', f'{IS}/AstroLoveArt_{ad1}_{ad2}_2000.jpg')
OLCU = os.environ.get('OLCU', '24x36')                                   # 9 Eki 2026 (Serdar): 1 dosya = secilen olcu, AstroLoveArt_<B1>_<B2>_<Olcu>.jpg
os.replace(f'{IS}/son/{c}_teslim.jpg', f'{IS}/AstroLoveArt_{ad1}_{ad2}_{OLCU}.jpg')     # Etsy teslim dosyasi (300 dpi); _<ad>.jpg q100 ana kopya (2:3)
if os.environ.get('HALKA_DUZELT') == '1':                              # 19 Kas: musteri onizlemesi teslim dosyasiyla ayni kayan noktadan (yoksa HATA)
    os.replace(f'{IS}/son/{c}_teslim_Preview.jpg', f'{IS}/AstroLoveArt_{ad1}_{ad2}_{OLCU}_Preview.jpg')
json.dump(dict(cift=c, isim1=isim1, isim2=isim2, tagline=tag, katman=os.path.basename(katman), olcu=OLCU, renk_secim=os.environ.get('RENK', 'MIDNIGHT_BLUE'),
               amp=None if amp is None else dict(olcu=amp['olcu'], konum=[[q['x'], q['y'], *q['alfa'].shape] for q in amp['ampler']]),
               renk=json.load(open(f'{IS}/son/{c}/renk_olcum.json')), sure_sn=round(time.time() - T0, 1)),
          open(f'{IS}/siparis.json', 'w'), indent=1, ensure_ascii=False)
if os.environ.get('HALKA_DUZELT') == '1':                              # 2 Ara: isim duzeni siparis.json'a (kapilar okur)
    if DUZEN:
        s_ = json.load(open(f'{IS}/siparis.json')); s_['isim_duzen'] = DUZEN
        if MESAJ_SATIRI:
            s_['mesaj_satiri'] = MESAJ_SATIRI
        if KAYDIR_DY:
            s_['kaydir_dy'] = KAYDIR_DY                                # kapi a (referans ayni kaydirma) ve halka kapisi (merkez) okur
        if DUZEN == 'B':                                               # 3 Ara inceleme ORTA 3: kullanilan bosluk kayitli (kapi c + yml dispatch girdisi)
            s_['b_bosluk'] = int(os.environ.get('ISIM_DUZEN_B_BOSLUK', '600'))
        json.dump(s_, open(f'{IS}/siparis.json', 'w'), indent=1, ensure_ascii=False)
log('bitti', son)
