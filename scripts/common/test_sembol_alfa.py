#!/usr/bin/env python3
"""sembol_alfa testleri: leke kurali, kirpma sinamasi, kenar kapisi (G5), kabul listesi, CLI. Her kapi bilinen PASS + bilinen FAIL.
Ag kapali. Gercek veri: scripts/standee/test_veri/sembol_kenar_5cift.json (standee-katman78 kosusu 48387454075 + motor 6da763),
standee_varlik/KATMAN_BILGI.json (onayli pilot), data/standee/sembol_kenar_kabul.json.
MOTOR_KOK ZORUNLU (motor 6da763 motor_gpt): test verisinin yerlesim/cember kayitlari gercek motor dosyasina esit mi; kabul kayitlari
78 ana alfadan BAGIMSIZ tahminle (lekeli kirpma kaymasi) ayni mi (inceleme bulgusu 3: test verisi ile kabul listesi ayni kaynaktan).
Kullanim: MOTOR_KOK=<motor_gpt> python3 -I scripts/common/test_sembol_alfa.py"""
import contextlib, io, json, os, socket, sys, tempfile
import numpy as np

socket.socket = lambda *a, **k: (_ for _ in ()).throw(RuntimeError('ag kapali'))   # test agi kapali
HERE = os.path.dirname(os.path.abspath(__file__)); KOK = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import sembol_alfa as A
MOT = os.environ.get('MOTOR_KOK') or sys.exit('MOTOR_KOK gerekli')

S = []
def k(ad, kosul, ek=''):
    S.append(bool(kosul)); print(('PASS ' if kosul else 'FAIL ') + ad + (f'  {ek}' if ek else ''))

# ---------------------------------------------------------------- leke kurali
def blok(alan_px, x0=0, y0=0, gen=10, boy=(300, 300)):
    a = np.zeros(boy, np.uint8); h = alan_px // gen; a[y0:y0 + h, x0:x0 + gen] = 255
    r = alan_px - h * gen
    if r: a[y0 + h, x0:x0 + r] = 255
    return a
a99 = blok(99); a100 = blok(100)
k('leke: 99 px parca silinir (bilinen FAIL tarafi)', A.leke_sil(a99).max() == 0)
k('leke: 100 px parca korunur (bilinen PASS)', np.array_equal(A.leke_sil(a100), a100))
k('leke: alfa 8 gorunur sayilmaz, 9 sayilir', A.kutu(np.full((3, 3), 8, np.uint8)) is None and A.kutu(np.full((3, 3), 9, np.uint8)) == (0, 0, 3, 3))
# 4-komsu: capraz degen iki 60 px parca 4-komsulukta ayri (ikisi de silinir), 8-komsulukta 120 px tek parca olurdu (korunurdu)
cap = np.zeros((50, 50), np.uint8); cap[0:6, 0:10] = 255; cap[6:12, 10:20] = 255
k('leke: 4-komsu (capraz degen 60+60 px silinir; 8-komsu olsa korunurdu)', A.leke_sil(cap).max() == 0)
yan = np.zeros((50, 50), np.uint8); yan[0:6, 0:10] = 255; yan[0:6, 10:20] = 255
k('leke: yan yana 60+60 px (4-komsu tek parca 120) korunur', np.array_equal(A.leke_sil(yan), yan))
f32 = blok(150).astype(np.float32); f32[290, 290] = 200.0; kopya = f32.copy()
t = A.leke_sil(f32)
k('leke: float alfa, tip korunur, girdi degismez', t.dtype == np.float32 and t[290, 290] == 0 and np.array_equal(f32, kopya))
try:
    A.leke_sil(np.zeros((4, 4, 4), np.uint8)); k('leke: 3B girdi reddedilir', False)
except ValueError:
    k('leke: 3B girdi reddedilir', True)

# ---------------------------------------------------------------- kirpma sinamasi
ham = np.zeros((400, 600), np.uint8); ham[50:250, 100:300] = 255; ham[398, 590] = 255   # 1 px leke sag altta
ham_kutu = A.kutu(ham); temiz = A.kutu(A.leke_sil(ham))
k('kirpma: leke silinmis kutu dogru', temiz == (100, 50, 300, 250), str(temiz))
k('kirpma PASS: kirpma kutusu = leke silinmis kutu', A.kirpma_esit_mi(temiz, ham)[0])
k('kirpma FAIL: lekeli (ham) kutu', not A.kirpma_esit_mi(ham_kutu, ham)[0], str(ham_kutu))
k('kirpma FAIL: 1 px kayik kutu', not A.kirpma_esit_mi((101, 50, 300, 250), ham)[0])
k('kirpma FAIL: bos kutu', not A.kirpma_esit_mi(None, ham)[0])

# ---------------------------------------------------------------- kenar kapisi (G5)
VERI = json.load(open(os.path.join(KOK, 'scripts', 'standee', 'test_veri', 'sembol_kenar_5cift.json'), encoding='utf-8'))
YER = {c: v['yerlesim'] for c, v in VERI['ciftler'].items()}; CEM = VERI['cember']
def fark(c, kutu_poster=None):
    return A.kenar_farki(A.katman_kutusu({'sembol': {'kutu_poster': kutu_poster or VERI['ciftler'][c]['kutu_poster']}}), A.tasarim_kutusu(c, YER, CEM))
F = {c: fark(c) for c in VERI['ciftler']}
for c in ('CANCER_LIBRA', 'AQUARIUS_LEO'):
    k(f'G5 bilinen PASS: {c}', A.kenar_gecer(F[c]), str(F[c]))
for c, ad in (('GEMINI_VIRGO', 'sag'), ('LEO_SCORPIO', 'ust'), ('ARIES_LEO', 'sag')):
    k(f'G5 bilinen FAIL: {c} ({ad})', not A.kenar_gecer(F[c]) and abs(F[c][ad]) > A.KENAR_ESIK_PX, str(F[c]))
k('G5 AQUARIUS_LEO alt -125 (sinanmaz); merkez dy kullanilsaydi FAIL olurdu',
  F['AQUARIUS_LEO']['alt'] < -100 and abs((F['AQUARIUS_LEO']['ust'] + F['AQUARIUS_LEO']['alt']) / 2) > A.KENAR_ESIK_PX)
bil = json.load(open(os.path.join(KOK, 'standee_varlik', 'KATMAN_BILGI.json')))
k('G5 onayli pilot dosyasi (standee_varlik CANCER_LIBRA) test verisiyle ayni ve PASS',
  bil['sembol']['kutu_poster'] == VERI['ciftler']['CANCER_LIBRA']['kutu_poster']
  and A.kenar_gecer(A.kenar_farki(A.katman_kutusu(bil), A.tasarim_kutusu('CANCER_LIBRA', YER, CEM))))
def sen(**u):
    return dict(dict(sol=0.0, ust=0.0, sag=0.0, alt=0.0), **u)
for ad in A.SINANAN:
    k(f'G5 sinir: {ad} +/-60 PASS', A.kenar_gecer(sen(**{ad: 60.0})) and A.kenar_gecer(sen(**{ad: -60.0})))
    k(f'G5 sinir: {ad} +/-60.1 FAIL', not A.kenar_gecer(sen(**{ad: 60.1})) and not A.kenar_gecer(sen(**{ad: -60.1})))
k('G5 alt kenar sinanmaz (alt -1000 PASS)', A.kenar_gecer(sen(alt=-1000.0)))
k('G5 esik 60 px (Merkez 10 Ara)', A.KENAR_ESIK_PX == 60)

# ---------------------------------------------------------------- kabul listesi
KAB = A.kabul_yukle(urun='standee')
try:
    A.kabul_yukle(urun='cam'); k('kabul kapsami: baska urunde yuklenmez', False)
except ValueError:
    k('kabul kapsami: baska urunde yuklenmez', True)
k('kabul listesi tam olarak 3 bilinen FAIL', sorted(KAB['ciftler']) == ['ARIES_LEO', 'GEMINI_VIRGO', 'LEO_SCORPIO'])
k('kabul kayitlari test verisinden hesaplanan olcumle ayni (tolerans icinde)', all(A.kabul_uyar_mi(c, F[c], KAB) for c in KAB['ciftler']))
d = A.degerlendir(F, KAB)
k('kabul: 5 cift -> 2 PASS + 3 KABUL, DUR yok', d['pass_'] == 2 and d['kabul'] == sorted(KAB['ciftler']) and not d['dur'], str(d['durum']))
kab2 = json.loads(json.dumps(KAB)); del kab2['ciftler']['GEMINI_VIRGO']
d = A.degerlendir(F, kab2)
k('kabul FAIL: liste disi FAIL (GEMINI_VIRGO listeden cikarilinca) DUR', d['dur'] and d['fail'] == ['GEMINI_VIRGO'])
F2 = dict(F); F2['ARIES_LEO'] = dict(F['ARIES_LEO'], sag=-300.0)
k('kabul FAIL: kabul cifti kayitli olcumden sapti (sag -300) DUR', A.degerlendir(F2, KAB)['fail'] == ['ARIES_LEO'])
F3 = dict(F); F3['ARIES_LEO'] = dict(F['ARIES_LEO'], sag=F['ARIES_LEO']['sag'] + A.KABUL_TOLERANS_PX + 0.5)
k('kabul FAIL: tolerans +0.5 px disi sapma DUR', A.degerlendir(F3, KAB)['dur'])
F4 = dict(F); F4['ARIES_LEO'] = sen()
k('kabul FAIL: kabul cifti artik PASS (katman degismis) DUR', A.degerlendir(F4, KAB)['fail'] == ['ARIES_LEO'])
F5 = dict(F); F5['CANCER_LIBRA'] = dict(F['CANCER_LIBRA'], sol=80.0)
k('kabul FAIL: yeni FAIL (CANCER_LIBRA sol +80) DUR', A.degerlendir(F5, KAB)['fail'] == ['CANCER_LIBRA'])
k('kabul: yalniz PASS ciftlerle (yeni urun alt kumesi) DUR yok', not A.degerlendir({c: F[c] for c in ('CANCER_LIBRA', 'AQUARIUS_LEO')}, KAB)['dur'])
# Merkez 10 Ara inceleme madde 1-2: tolerans degeri sabit (4 px) ve her kabul ciftinde sol / ust / sag ayri ayri sinanir
k('kabul toleransi 4 px (Merkez 10 Ara)', A.KABUL_TOLERANS_PX == 4)
for c in sorted(KAB['ciftler']):
    for ad in ('sol', 'ust', 'sag'):
        for dlt, bek in ((4.0, False), (-4.0, False), (5.0, True), (-5.0, True)):
            Fx = dict(F); Fx[c] = dict(F[c], **{ad: F[c][ad] + dlt})
            S_ = A.degerlendir(Fx, KAB)
            k(f'kabul {c} {ad} {dlt:+.0f} px -> {"DUR" if bek else "KABUL"}', S_['dur'] == bek and (c in S_['fail']) == bek)
# madde 3: kabul listesi koda sabit (cift kumesi + sol/ust/sag ozeti); madde 6: eksik alan denetimi
def kabul_dosya(degis):
    d_ = json.loads(json.dumps(json.load(open(A.KABUL_YOLU, encoding='utf-8')))); degis(d_)
    p_ = os.path.join(tempfile.mkdtemp(), 'kabul.json'); json.dump(d_, open(p_, 'w')); return p_
def kabul_hata(ad, degis, ifade):
    try:
        A.kabul_yukle(kabul_dosya(degis), urun='standee'); k(ad, False, 'yuklendi')
    except ValueError as e:
        k(ad, ifade in str(e), str(e)[:80])
k('kabul sabiti: gercek dosya ozeti koddaki ozetle ayni', __import__('hashlib').sha256(A.kabul_ozet_metni(KAB).encode()).hexdigest() == A.KABUL_OZET)
k('kabul sabiti: bicim degisikligi (girinti) ozeti degistirmez', A.kabul_yukle(kabul_dosya(lambda d_: None), urun='standee')['ciftler'] == KAB['ciftler'])
kabul_hata('kabul sabiti FAIL: kayit degeri degisti (GEMINI_VIRGO sag -100)', lambda d_: d_['ciftler']['GEMINI_VIRGO'].update(sag=-100.0), 'kayitlari degisti')
kabul_hata('kabul sabiti FAIL: 4. cift eklendi', lambda d_: d_['ciftler'].update(CANCER_LIBRA=dict(sol=0.0, ust=0.0, sag=0.0)), 'cift kumesi')
kabul_hata('kabul sabiti FAIL: cift cikarildi', lambda d_: d_['ciftler'].pop('ARIES_LEO'), 'cift kumesi')
kabul_hata('kabul eksik alan FAIL: LEO_SCORPIO ust yok', lambda d_: d_['ciftler']['LEO_SCORPIO'].pop('ust'), 'eksik')
kabul_hata('kabul eksik alan FAIL: ARIES_LEO sol yok', lambda d_: d_['ciftler']['ARIES_LEO'].pop('sol'), 'eksik')

# ---------------------------------------------------------------- CLI (yeni urun girisi)
def cli(ciftler, degistir=None, ek=()):
    t = tempfile.mkdtemp(); mot = os.path.join(t, 'motor'); kat = os.path.join(t, 'kat'); os.makedirs(mot)
    json.dump(YER, open(os.path.join(mot, 'yerlesim78.json'), 'w')); json.dump({'cember': CEM}, open(os.path.join(mot, 'cember.json'), 'w'))
    for c in ciftler:
        os.makedirs(os.path.join(kat, c))
        kp = (degistir or {})[c] if c in (degistir or {}) else VERI['ciftler'][c]['kutu_poster']
        json.dump({'sembol': {'kutu_poster': kp}}, open(os.path.join(kat, c, 'KATMAN_BILGI.json'), 'w'))
    os.makedirs(kat, exist_ok=True)
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):                      # surec ici: ag kapali kalir
        rc = A.main(['--katman', kat, '--motor', mot, '--json', os.path.join(t, 'r.json'), *ek])
    return rc, buf.getvalue().strip()
rc, o = cli(list(VERI['ciftler']))
k('CLI varsayilan (yeni urun, kabul bos): bilinen 3 FAIL DUR (cikis 4)', rc == 4 and all(c in o for c in KAB['ciftler']), o)
KEK = ('--kabul', A.KABUL_YOLU, '--urun', 'standee')
rc, o = cli(list(VERI['ciftler']), ek=KEK)
k('CLI --kabul standee: 5 cift (3 kabul) cikis 0', rc == 0, o)
rc, o = cli(['CANCER_LIBRA', 'AQUARIUS_LEO'])
k('CLI bilinen PASS: 2 temiz cift, kabulsuz cikis 0', rc == 0, o)
rc, o = cli(list(VERI['ciftler']), ek=('--kabul', A.KABUL_YOLU))
k('CLI --kabul --urun olmadan DUR', rc == 4, o)
rc, o = cli(['CANCER_LIBRA'], ek=('--urun', 'standee'))
k('CLI --urun --kabul olmadan DUR', rc == 4, o)
try:
    A.kabul_yukle(); k('kabul_yukle urun verilmeden yuklenmez', False)
except TypeError:
    k('kabul_yukle urun verilmeden yuklenmez', True)
kp = list(VERI['ciftler']['CANCER_LIBRA']['kutu_poster']); kp[0] += 20      # 20 px (2000 olcek) = 72 px sol kaymasi
rc, o = cli(list(VERI['ciftler']), {'CANCER_LIBRA': kp}, ek=KEK)
k('CLI bilinen FAIL: CANCER_LIBRA sol +72 px cikis 4', rc == 4 and 'CANCER_LIBRA' in o, o)
rc, o = cli([])
k('CLI bos katman klasoru DUR (cikis 4)', rc == 4, o)
try:
    cli(['CANCER_LIBRA', 'BILINMEYEN_CIFT'], {'BILINMEYEN_CIFT': [520, 680, 960, 900]}); k('CLI yerlesim78 disi cift atlanmaz (KeyError)', False)
except KeyError as e:
    k('CLI yerlesim78 disi cift atlanmaz (KeyError)', 'yerlesim78' in str(e), str(e))

# ---------------------------------------------------------------- gercek motor (MOTOR_KOK verilirse)
if True:
    y, c = A.motor_yukle(MOT)
    k('motor: test verisi yerlesim/cember kayitlari gercek motor dosyasiyla ayni', all(y[x] == YER[x] for x in YER) and c['cember'] == CEM and len(y) == 78)
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = None
    g = np.asarray(Image.open(os.path.join(MOT, 'girdi78', 'ana', 'gemini_virgo_alfa.png')))
    gk, tk = A.kutu(g), A.temiz_kutu(g)
    k('motor: GEMINI_VIRGO ham kutu genislik 7383, leke silinmis 6953', (gk[2], tk[2]) == (7383, 6953), f'{gk} {tk}')
    k('motor: GEMINI_VIRGO kirpma sinamasi ham kutuda FAIL, temiz kutuda PASS', not A.kirpma_esit_mi(gk, g)[0] and A.kirpma_esit_mi(tk, g)[0])
    del g
    # bagimsiz kaynak: 78 ana alfada lekeli kirpma kaymasi (katman verisinden ve kabul dosyasindan bagimsiz)
    tah = {}
    for x in sorted(y):
        a_ = np.asarray(Image.open(os.path.join(MOT, 'girdi78', 'ana', x.lower() + '_alfa.png')))
        tah[x] = A.lekeli_kirpma_kaymasi(a_, y[x], c); del a_
    kay = sorted(x for x, v in tah.items() if not A.kenar_gecer(dict(v, alt=0.0)))
    k('bagimsiz: 78 alfada kenar kapisini asan tahmin tam kabul listesi', kay == sorted(KAB['ciftler']), str(kay))
    # kayan kenar: kabul kaydi = tahmin (tolerans icinde); diger kenarlar posterin dogal payi (|.| <= esik, tahmin 0)
    k('bagimsiz: kabul kayitlarinin kayan kenari tahminle tolerans icinde, diger kenarlar esik icinde',
      all((abs(tah[x][ad] - KAB['ciftler'][x][ad]) <= A.KABUL_TOLERANS_PX) if abs(tah[x][ad]) > A.KENAR_ESIK_PX
          else (tah[x][ad] == 0.0 and abs(KAB['ciftler'][x][ad]) <= A.KENAR_ESIK_PX) for x in KAB['ciftler'] for ad in A.SINANAN),
      str({x: tah[x] for x in KAB['ciftler']}))
    k('bagimsiz: kalan 75 ciftte lekeli kirpma kaymasi 0', all(v == dict(sol=0.0, ust=0.0, sag=0.0) for x, v in tah.items() if x not in KAB['ciftler']))

print(f'\n{sum(S)}/{len(S)} PASS'); sys.exit(0 if all(S) else 1)
