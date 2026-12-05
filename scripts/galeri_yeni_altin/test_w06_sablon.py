"""W06 k3 SABLON BANDI testi (Merkez 5 Ara, KARARLAR_20261205_59; yazi_merkez --w06-sablon, cikti_kapi korumasi, w06_yazi_kaydir).
Ag yok (socket kapali; yalniz yerel dosya). Veri: sentetik kartlar + gercek 3 PW k3 kesiti (test_veri/w06/K3_<CIFT>.png: dal kapak-ci-ref-20261029
ref/kapak_ci/PW_<CIFT>.png, LANCZOS 441x555, x 7-434). Bilinen PASS ve bilinen FAIL her kosulda; mutasyonlar (kod bozulunca test FAIL).
Kullanim: python test_w06_sablon.py
"""
import contextlib, io, json, os, socket, sys, tempfile
import numpy as np
from PIL import Image, ImageDraw

socket.socket = None
KOK = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, KOK)
import yazi_merkez as Y  # noqa: E402
import cikti_kapi as K  # noqa: E402
import w06_yazi_kaydir as WK  # noqa: E402
import altin_doku as AD  # noqa: E402
import denetim as DN  # noqa: E402
import w06_zaten as WZ  # noqa: E402

VERI = os.path.join(KOK, 'test_veri', 'w06')
K3 = [2043, 497, 2470, 1052]
KUTU = [[[523, 497, 950, 1052], 'koyu'], [[1283, 497, 1710, 1052], 'koyu'], [K3, 'acik']]
ALTIN = (200, 160, 90); ZEMIN = (250, 248, 245)
DURUM = []


def bekle(ad, kosul, ek=''):
    DURUM.append(bool(kosul)); print('OK  ' if kosul else 'HATA', ad, ek, flush=True)
    return bool(kosul)


def kutu_ciz(yay=((155, 217), (230, 318), (320, 387)), dx=0, dy=0, yazi_dx=2, leke=False, tam=False, zemin=ZEMIN, altin=ALTIN, leke2=False, cikinti=False):
    """427x555 Pure White kutusu: halka W06_SABLON (+dx, dy) uzerinde yaylar (kalinlik 3), sembol, 2 burc satiri, isimler + mesaj satiri"""
    W, H = 427, 555
    im = Image.new('RGB', (W * 4, H * 4), zemin); d = ImageDraw.Draw(im); ALTIN = altin
    # 4x cizim: kucuk goruntu piksel merkezi j <-> 4j + 1.5; PIL yay kalinligi bbox kenarindan iceri (cizgi ortasi = bbox yaricapi - 6)
    cx, cy, r = (Y.W06_SABLON[0] + dx) * 4 + 1.5, (Y.W06_SABLON[1] + dy) * 4 + 1.5, Y.W06_SABLON[2] * 4
    for a0, a1 in ((0, 360),) if tam else yay:
        d.arc((cx - r - 6, cy - r - 6, cx + r + 6, cy + r + 6), a0, a1, fill=ALTIN, width=12)
    d.ellipse((cx - 160, cy - 260, cx + 160, cy + 60), fill=ALTIN)                  # sembol (halka ici, en buyuk alan)
    mx = (Y.W06_SABLON[0] + yazi_dx) * 4 + 1.5
    for y0, n, hh in ((cy + 120, 6, 40), (cy + 200, 6, 40), (cy + 760, 9, 56), (cy + 880, 8, 48)):
        tg = (n - 1) * 44 + 28                                                      # satir eni; satir ortasi = mx
        for i in range(n):
            x = mx - tg / 2 + i * 44
            d.rectangle((x, y0, x + 28, y0 + hh), fill=ALTIN)
    if leke:            # banda kismen giren (halka disi) bilesen: yaricap r-3 .. r+8 (ortanca uzaklik ~2.75 < 3.16, en uzak 8 > bant 6), aci 96-100
        R8 = r + 8 * 4
        d.arc((cx - R8, cy - R8, cx + R8, cy + R8), 96, 100, fill=ALTIN, width=44)
    k = im.resize((W, H), Image.LANCZOS)
    if leke2:           # tamami bantta, cember disi (dogrudan piksel: yaricap r+4.0 .. r+5.8, aci 100-112; ortanca ~4.9 > 3.16): ortanca kosulu disarida tutmali
        a = np.asarray(k).copy(); yy, xx = np.mgrid[:H, :W]
        T = Y.W06_SABLON; dd = np.hypot(xx - T[0], yy - T[1]) - T[2]; ac = np.degrees(np.arctan2(yy - T[1], xx - T[0])) % 360
        a[(dd >= 4.0) & (dd <= 5.8) & (ac >= 100) & (ac <= 112)] = altin
        k = Image.fromarray(a)
    if cikinti:         # 250 derecedeki yaya bitisik disa cikinti (dogrudan piksel: yaricap r+1.5 .. r+5.9, 3 derece): ortanca kucuk, 2 tur ayiklama atmali
        a = np.asarray(k).copy(); yy, xx = np.mgrid[:H, :W]
        T = Y.W06_SABLON; dd = np.hypot(xx - T[0], yy - T[1]) - T[2]; ac = np.degrees(np.arctan2(yy - T[1], xx - T[0])) % 360
        a[(dd >= 1.5) & (dd <= 5.9) & (ac >= 254) & (ac <= 257)] = altin
        k = Image.fromarray(a)
    return k


def kart(kutu3, ad, d):
    im = Image.new('RGB', (3000, 2250), ZEMIN)
    for k, _ in KUTU[:2]:
        im.paste(kutu_ciz(tam=True, zemin=(20, 25, 45)), (k[0], k[1]))      # koyu kutu (MB / DB): tam halka, normal yol
    im.paste(kutu3, (K3[0], K3[1]))
    p = os.path.join(d, ad); im.save(p, quality=95, subsampling=0); return p


def yazi_kos(d, ad, sablon=True, ek='', kutular=KUTU):
    json.dump({ad: kutular}, open(os.path.join(d, 'IS.json'), 'w'))
    arg = ['--girdi', d, '--is', os.path.join(d, 'IS.json'), '--rapor', os.path.join(d, 'R.json')] + (['--w06-sablon'] if sablon else []) + (['--ek', ek] if ek else [])
    with contextlib.redirect_stdout(io.StringIO()):
        Y.main(arg)
    return json.load(open(os.path.join(d, 'R.json')))[ad]


def senaryolar(etiket=''):
    """True = tum beklenenler tuttu (mutasyon kosusunda False beklenir)"""
    s = []
    with tempfile.TemporaryDirectory() as d:
        kart(kutu_ciz(), 'X_Y_W06_GENEL.jpg', d)
        R = yazi_kos(d, 'X_Y_W06_GENEL.jpg', sablon=False)
        s.append(bekle(f'{etiket}bilinen FAIL normal yol kirik halka: halka bulunamadi', R[2].get('hata') == 'halka bulunamadi'))
        R = yazi_kos(d, 'X_Y_W06_GENEL.jpg')
        k3 = R[2]
        s.append(bekle(f'{etiket}bilinen PASS sablon bandi k3 (sapma ~2)', k3.get('halka_yontem') == 'w06_sablon' and not k3.get('hata')
                       and abs(k3['isimler']['sapma'] - 2) <= 1.0 and max(abs(x) for x in k3['sablon_fark']) <= 0.3, (k3.get('isimler'), k3.get('sablon_fark'), k3.get('hata'))))
        s.append(bekle(f'{etiket}k1 / k2 normal yol (sablon yok)', all('halka_yontem' not in R[j] for j in (0, 1))))
        # W09 ve baska kutular bu yola girmez (AQUARIUS_CAPRICORN W09 istisnasi galeri = null kalmali)
        os.rename(os.path.join(d, 'X_Y_W06_GENEL.jpg'), os.path.join(d, 'X_Y_W09_PW.jpg'))
        R = yazi_kos(d, 'X_Y_W09_PW.jpg')[2:]
        s.append(bekle(f'{etiket}bilinen FAIL W09 dosyasi: sablon yok, halka bulunamadi kalir', R[0].get('hata') == 'halka bulunamadi' and 'halka_yontem' not in R[0]))
        os.rename(os.path.join(d, 'X_Y_W09_PW.jpg'), os.path.join(d, 'X_Y_W06_GENEL.jpg'))
        R = yazi_kos(d, 'X_Y_W06_GENEL.jpg', kutular=[KUTU[0], KUTU[1], [K3, 'koyu']])
        s.append(bekle(f'{etiket}bilinen FAIL k3 koyu zemin etiketi: sablon yok', R[2].get('hata') == 'halka bulunamadi'))
        R = yazi_kos(d, 'X_Y_W06_GENEL.jpg', kutular=[[K3, 'acik'], KUTU[1], KUTU[0]])
        s.append(bekle(f'{etiket}bilinen FAIL k1 sirasinda ayni kutu: sablon yok', R[0].get('hata') == 'halka bulunamadi'))
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                Y.main(['--girdi', d, '--is', os.path.join(d, 'IS.json'), '--ek', '_X.jpg', '--w06-sablon', '--rapor', os.path.join(d, 'R2.json')])
            s.append(bekle(f'{etiket}bilinen FAIL --ek ile --w06-sablon DUR', False))
        except SystemExit as e:
            s.append(bekle(f'{etiket}bilinen FAIL --ek ile --w06-sablon DUR', 'DUR' in str(e)))
    # kutu / halka kaymasi -> DUR (normal yol bulamaz, sablon bandi sablondan uzak)
    for dx, dy in ((2, 0), (3, 0), (6, 0), (0, 3), (-4, 2), (0, -2), (1.5, 0)):
        a = np.asarray(kutu_ciz(dx=dx, dy=dy)).astype(np.int16)
        cx, _, _, _, b = Y.halka_w06_sablon(a)
        s.append(bekle(f'{etiket}bilinen FAIL halka kaymasi ({dx}, {dy}) DUR', cx is None and 'halka' not in str(Y.olc(Image.fromarray(a.astype(np.uint8))).get('isimler', '')), b.get('hata')))
    a = np.asarray(kutu_ciz(dx=0.5)).astype(np.int16)
    cx, _, _, _, b = Y.halka_w06_sablon(a)
    s.append(bekle(f'{etiket}bilinen PASS halka kaymasi 0.5 px (pay icinde)', cx is not None, b.get('sablon_fark')))
    a = np.asarray(kutu_ciz(yay=((230, 318),))).astype(np.int16)
    cx, _, _, _, b = Y.halka_w06_sablon(a)
    s.append(bekle(f'{etiket}bilinen FAIL kapsama < {Y.W06_KAPSAMA_MIN} derece DUR', cx is None and 'kapsama' in b.get('hata', ''), b.get('hata')))
    a = np.asarray(kutu_ciz(yay=())).astype(np.int16)
    cx, _, _, _, b = Y.halka_w06_sablon(a)
    s.append(bekle(f'{etiket}bilinen FAIL halkasiz kutu DUR', cx is None, b.get('hata')))
    a0 = np.asarray(kutu_ciz()).astype(np.int16); a1 = np.asarray(kutu_ciz(leke=True)).astype(np.int16)
    c0 = Y.halka_w06_sablon(a0); c1 = Y.halka_w06_sablon(a1)
    s.append(bekle(f'{etiket}banda kismen giren halka disi bilesen uydurmaya girmez', c0[0] is not None and c1[0] is not None
                   and c0[4]['piksel'] == c1[4]['piksel'] and abs(c0[0] - c1[0]) < 1e-9, (c0[4].get('piksel'), c1[4].get('piksel'))))
    c2 = Y.halka_w06_sablon(np.asarray(kutu_ciz(leke2=True)).astype(np.int16))
    s.append(bekle(f'{etiket}bantta ama cember disi bilesen (ortanca > 3.16) uydurmaya girmez', c2[0] is not None and c2[4]['piksel'] == c0[4]['piksel']
                   and c2[4]['parca'] == c0[4]['parca'], (c0[4].get('parca'), c2[4].get('parca'))))
    c3 = Y.halka_w06_sablon(np.asarray(kutu_ciz(cikinti=True)).astype(np.int16))
    s.append(bekle(f'{etiket}yaya bitisik cikinti 2 tur ayiklamayla atilir', c3[0] is not None and (c3[4]['ham_piksel'] - c3[4]['piksel']) > (c0[4]['ham_piksel'] - c0[4]['piksel']) + 3
                   and abs(c3[0] - c0[0]) < 0.15 and abs(c3[2] - c0[2]) < 0.15, (c0[4].get('ham_piksel'), c0[4].get('piksel'), c3[4].get('ham_piksel'), c3[4].get('piksel'), c3[0], c0[0])))
    # gercek PW k3 kesitleri
    E = {c: np.asarray(Image.open(os.path.join(VERI, f'K3_{c}.png')).convert('RGB')).astype(np.int16) for c in ('AQUARIUS_CAPRICORN', 'AQUARIUS_ARIES', 'AQUARIUS_LIBRA')}
    for c in ('AQUARIUS_CAPRICORN', 'AQUARIUS_ARIES'):
        n = Y.olc(Image.fromarray(E[c].astype(np.uint8)))
        o = Y.olc_w06_sablon(Image.fromarray(E[c].astype(np.uint8)))
        s.append(bekle(f'{etiket}gercek {c}: normal bulamaz, sablon bandi olcer (sablona <= 0.2, sapma 0-2.5)', n.get('hata') == 'halka bulunamadi' and not o.get('hata')
                       and max(abs(x) for x in o['sablon_fark']) <= 0.2 and 0 <= o['isimler']['sapma'] <= 2.5 and 0 <= o['mesaj']['sapma'] <= 2.5,
                       (o.get('sablon_fark'), (o.get('isimler') or {}).get('sapma'), (o.get('mesaj') or {}).get('sapma'), o.get('hata'))))
        sh = np.zeros_like(E[c]) + E[c][0, 0]; sh[:, 3:] = E[c][:, :-3]
        o = Y.olc_w06_sablon(Image.fromarray(sh.astype(np.uint8)))
        s.append(bekle(f'{etiket}gercek {c} 3 px kaydirilmis kutu: DUR', o.get('hata', '').startswith('halka bulunamadi; w06 sablon'), o.get('hata')))
    n = Y.olc(Image.fromarray(E['AQUARIUS_LIBRA'].astype(np.uint8))); o = Y.olc_w06_sablon(Image.fromarray(E['AQUARIUS_LIBRA'].astype(np.uint8)))
    s.append(bekle(f'{etiket}gercek AQUARIUS_LIBRA: normal ile sablon bandi sapma farki <= 0.3', not n.get('hata') and not o.get('hata')
                   and all(abs(n[x]['sapma'] - o[x]['sapma']) <= 0.3 for x in ('isimler', 'mesaj')), (n['halka'], o['halka'])))
    return all(s)


def kapi_kos(d, f, yg, yc=None):
    e = K.ek_bul(f)
    O = {f: {'posterler': [{'halka': list(K.HALKA_REF[e][j]), 'ogeler': {o: {'IoU': 0.5} for o in K.OGELER}} for j in range(len(yg))],
             'baslik': {'yazi_kutu': [1100, 353, 1900, 420]} if e in K.BASLIKLI else None}}
    yc = yc or [{'isimler': {'sapma': 2.0}, 'mesaj': {'sapma': 1.0}} for _ in range(len(yg))]
    p = {k: os.path.join(d, k + '.json') for k in ('O', 'IS', 'YC', 'YG', 'R')}
    json.dump(O, open(p['O'], 'w')); json.dump({f: KUTU[:len(yg)]}, open(p['IS'], 'w')); json.dump({f: yc}, open(p['YC'], 'w')); json.dump({f: yg}, open(p['YG'], 'w'))
    with contextlib.redirect_stdout(io.StringIO()):
        rc = K.main(['--olcum', p['O'], '--is', p['IS'], '--yazi-cikti', p['YC'], '--yazi-galeri', p['YG'], '--rapor', p['R'],
                     '--istisna', os.path.join(os.path.dirname(os.path.dirname(KOK)), 'data', 'galeri_yeni_altin', 'kapi_istisna.json')])
    return rc, json.load(open(p['R']))


def kapi_senaryo(etiket=''):
    s = []
    f = 'X_Y_W06_GENEL.jpg'; n = {'isimler': {'sapma': 1.0}, 'mesaj': {'sapma': 1.0}}; sb = dict(n, halka_yontem='w06_sablon', sablon_fark=[0, 0, 0], kapsama=220)
    with tempfile.TemporaryDirectory() as d:
        rc, R = kapi_kos(d, f, [n, n, sb])
        s.append(bekle(f'{etiket}kapi bilinen PASS: sablon galeri k3', rc == 0 and 'k3_galeri_halka' in R['dosyalar'][f], R['hata']))
        rc, R = kapi_kos(d, f, [sb, n, n])
        s.append(bekle(f'{etiket}kapi bilinen FAIL: sablon galeri k1 DUR', rc == 1))
        rc, R = kapi_kos(d, 'X_Y_W07_MB.jpg', [sb])
        s.append(bekle(f'{etiket}kapi bilinen FAIL: sablon W07 DUR', rc == 1))
        rc, R = kapi_kos(d, f, [n, n, n], yc=[{'isimler': {'sapma': 2.0}, 'mesaj': {'sapma': 1.0}}] * 2 + [dict(isimler={'sapma': 2.0}, mesaj={'sapma': 1.0}, halka_yontem='w06_sablon')])
        s.append(bekle(f'{etiket}kapi bilinen FAIL: cikti olcusunde sablon DUR', rc == 1))
        rc, R = kapi_kos(d, f, [n, n, dict(sb, isimler={'sapma': -4.6})])
        s.append(bekle(f'{etiket}kapi bilinen FAIL: sablon galeri ile fark 6.6 > 5.5 DUR (esik ayni)', rc == 1 and K.YAZI_FARK_PAY == 5.5))
        rc, R = kapi_kos(d, f, [n, n, dict(sb, isimler={'sapma': -3.1})])
        s.append(bekle(f'{etiket}kapi bilinen PASS: sablon galeri fark 5.1 + 0.4 <= 5.5', rc == 0))
        rc, R = kapi_kos(d, f, [n, n, dict(sb, isimler={'sapma': -3.4})])
        s.append(bekle(f'{etiket}kapi bilinen FAIL: sablon galeri fark 5.4 + 0.4 > 5.5 (sikilastirma)', rc == 1))
        rc, R = kapi_kos(d, f, [n, n, dict(sb, isimler={'sapma': -3.2})])
        s.append(bekle(f'{etiket}kapi bilinen FAIL: sablon galeri fark 5.2 + 0.4 > 5.5', rc == 1))
        rc, R = kapi_kos(d, f, [n, n, dict(n, isimler={'sapma': -3.4})])
        s.append(bekle(f'{etiket}kapi bilinen PASS: normal galeri fark 5.4 <= 5.5 (normal yol degismedi)', rc == 0))
        rc, R = kapi_kos(d, f, [n, n, {'hata': 'halka bulunamadi; w06 sablon: kapsama 90 < 180 derece'}])
        s.append(bekle(f'{etiket}kapi bilinen FAIL: sablon DUR (galeri None) -> kapi DUR', rc == 1))
    return all(s)


def kaydir_senaryo(etiket=''):
    """uretim isindeki w06_yazi_kaydir: tam halkali cikti (normal yol), kirik halkali galeri (sablon bandi); s = 0 PASS, +-6 / +-9 DUR"""
    s = []
    with tempfile.TemporaryDirectory() as d:
        os.makedirs(os.path.join(d, 'g')); os.makedirs(os.path.join(d, 'yeni'))
        f = 'X_Y_W06_GENEL.jpg'
        kart(kutu_ciz(yazi_dx=1), f, os.path.join(d, 'g'))
        kart(kutu_ciz(tam=True, yazi_dx=2), f.replace('.jpg', '_YENI_TUM_ALTIN.jpg'), os.path.join(d, 'yeni'))
        G = yazi_kos(os.path.join(d, 'g'), f)
        C = yazi_kos(os.path.join(d, 'yeni'), f, sablon=False, ek='_YENI_TUM_ALTIN.jpg')
        json.dump({f: G}, open(os.path.join(d, 'YG.json'), 'w')); json.dump({f: C}, open(os.path.join(d, 'YC.json'), 'w'))
        json.dump({f: KUTU}, open(os.path.join(d, 'IS.json'), 'w'))
        O = {f: {'posterler': [{'halka': list(K.HALKA_REF['W06_GENEL'][j]), 'ogeler': {o: {'IoU': 0.5} for o in K.OGELER}} for j in range(3)]}}
        json.dump(O, open(os.path.join(d, 'O.json'), 'w'))
        ist = os.path.join(os.path.dirname(os.path.dirname(KOK)), 'data', 'galeri_yeni_altin', 'kapi_istisna.json')
        with contextlib.redirect_stdout(io.StringIO()):
            rc = WK.main(['--yeni', os.path.join(d, 'yeni'), '--is', os.path.join(d, 'IS.json'), '--olcum', os.path.join(d, 'O.json'),
                          '--yazi-cikti', os.path.join(d, 'YC.json'), '--yazi-galeri', os.path.join(d, 'YG.json'), '--istisna', ist, '--rapor', os.path.join(d, 'W.json')])
        W = json.load(open(os.path.join(d, 'W.json')))
        D = {x['kayma']: x for x in W['deneme']}
        s.append(bekle(f'{etiket}yazi kaydirma: s = 0 PASS, +6 / -9 / +9 DUR (gercek cikti_kapi)', rc == 0 and len(D) == 5 and D[0]['kapi'] == 'PASS'
                       and D[6]['kapi'] == 'DUR' and D[9]['kapi'] == 'DUR' and D[-9]['kapi'] == 'DUR', [(k, v['fark'], v['kapi'], v['beklenen']) for k, v in D.items()]))
    return all(s)


def doku_senaryo(etiket=''):
    """altin_doku: eski altin (ALTIN) -> yeni altin (YENI_ALTIN) tum ogeler: PASS; cikti = eski: DUR; yalniz mesaj satiri eski kalmis: DUR (mesaj)"""
    s = []
    YA = (215, 150, 40)
    kod, ken = AD.DEGISMEYEN_UST, AD.REF_EN_AZ
    AD.REF_EN_AZ = 1                     # sentetik: tek referans kart (gercek kapi en az 60)
    try:
        with tempfile.TemporaryDirectory() as d:
            for x in ('g', 'yeni', 'ref', 'bf', 'kis'):
                os.makedirs(os.path.join(d, x))
            f = 'X_Y_W06_GENEL.jpg'; fy = f.replace('.jpg', '_YENI_TUM_ALTIN.jpg')
            def kart3(altin, ad, dd, mesaj_eski=False):
                im = Image.new('RGB', (3000, 2250), ZEMIN)
                for j, (k, z) in enumerate(KUTU):
                    b = kutu_ciz(tam=True, zemin=(20, 25, 45) if z == 'koyu' else ZEMIN, altin=altin)
                    if mesaj_eski:
                        e = kutu_ciz(tam=True, zemin=(20, 25, 45) if z == 'koyu' else ZEMIN, altin=ALTIN)
                        b.paste(e.crop((0, 430, 427, 470)), (0, 430))
                    im.paste(b, (k[0], k[1]))
                im.save(os.path.join(d, dd, ad), quality=95, subsampling=0)
            os.makedirs(os.path.join(d, 'parlak'))
            kart3(ALTIN, f, 'g'); kart3(YA, fy, 'yeni'); kart3(ALTIN, fy, 'bf'); kart3(YA, fy, 'kis', mesaj_eski=True)
            kart3(tuple(min(255, round(v * 1.06)) for v in ALTIN), fy, 'parlak')       # eski altin %6 parlatilmis (inceleme bulgu 10)
            kart3(YA, 'R_R_W06_GENEL_YENI_TUM_ALTIN.jpg', 'ref')
            json.dump({f: KUTU}, open(os.path.join(d, 'IS.json'), 'w'))
            def kos(yeni):
                with contextlib.redirect_stdout(io.StringIO()):
                    rc = AD.main(['--eski', os.path.join(d, 'g'), '--yeni', os.path.join(d, yeni), '--ref', os.path.join(d, 'ref'),
                                  '--is', os.path.join(d, 'IS.json'), '--rapor', os.path.join(d, 'D.json')])
                return rc, json.load(open(os.path.join(d, 'D.json')))
            rc, R = kos('yeni')
            s.append(bekle(f'{etiket}doku bilinen PASS: tum ogeler yeni altin', rc == 0, R['hata'][:3]))
            rc, R = kos('bf')
            s.append(bekle(f'{etiket}doku bilinen FAIL: cikti = eski galeri', rc == 1 and any('degismeyen' in h for h in R['hata']), len(R['hata'])))
            rc, R = kos('kis')
            s.append(bekle(f'{etiket}doku bilinen FAIL: yalniz mesaj satiri eski altin', rc == 1 and all(' mesaj:' in h or ' tum:' in h for h in R['hata']) and sum(' mesaj:' in h for h in R['hata']) >= 3, R['hata'][:3]))
            AD.DEGISMEYEN_UST = {t: 1.0 for t in kod}       # yalniz renk kapisi (a kapali): parlatilmis eski altini renk kapisi yakalamali
            rc, R = kos('parlak')
            s.append(bekle(f'{etiket}doku bilinen FAIL: eski altin %6 parlatilmis, yalniz renk kapisiyla', rc == 1
                           and any('isimler: renk yeni altin' in h for h in R['hata']) and any('mesaj: renk yeni altin' in h for h in R['hata']), len(R['hata'])))
            AD.DEGISMEYEN_UST = kod
            AD.REF_EN_AZ = 2
            rc, R = kos('yeni')
            s.append(bekle(f'{etiket}doku bilinen FAIL: referans sayisi < en az', rc == 1 and any('referans kart' in h for h in R['hata'])))
    finally:
        AD.DEGISMEYEN_UST, AD.REF_EN_AZ = kod, ken
    return all(s)


def denetim_senaryo(etiket=''):
    """galeri-denetim (denetim.kosu_kapilari) W06 k3 sablon yolu (Merkez 5 Ara PR #93 karari 2): kirik halkali galeri + tam halkali cikti, yazi ayni
    yerde -> PASS; ciktida isimler satiri +-6 / +-9 px kaydirilmis -> FAIL (|fark| + 0.4 > 5.5)"""
    s = []
    f = 'X_Y_W06_GENEL.jpg'
    for kay in (0, 6, -6, 9, -9):
        with tempfile.TemporaryDirectory() as d:
            D = __import__('pathlib').Path(d); kd = D / 'uretim' / '1_1'
            os.makedirs(kd / 'yeni'); os.makedirs(D / 'g')
            kart(kutu_ciz(yazi_dx=2), f, str(D / 'g'))
            c = kutu_ciz(tam=True, yazi_dx=2)
            if kay:
                o = Y.olc(c)
                c = WK.kaydir(c, o['isimler']['kutu'], kay)
            kart(c, f.replace('.jpg', '_YENI_TUM_ALTIN.jpg'), str(kd / 'yeni'))
            json.dump({f: KUTU}, open(kd / 'IS.json', 'w'))
            O = {f: {'posterler': [{'halka': list(K.HALKA_REF['W06_GENEL'][j]), 'ogeler': {o_: {'IoU': 0.5} for o_ in K.OGELER}} for j in range(3)]}}
            json.dump(O, open(kd / 'yeni' / 'OLCUM_TUM.json', 'w'))
            ist = os.path.join(os.path.dirname(os.path.dirname(KOK)), 'data', 'galeri_yeni_altin', 'kapi_istisna.json')
            with contextlib.redirect_stdout(io.StringIO()):
                R = DN.kosu_kapilari(D, 'X_Y', '1_1', [f], ist, D)
            r = R[f]; k3 = ((r.get('cikti_olcum') or {}).get('k3_isimler_yazi') or {})
            if kay == 0:
                s.append(bekle(f'{etiket}denetim bilinen PASS: W06 k3 sablon galeri, yazi ayni yerde', not r['cikti'] and not r['hata']
                               and 'k3_galeri_halka' in (r.get('cikti_olcum') or {}), (r['cikti'][:2], r['hata'][:1], k3)))
            else:
                s.append(bekle(f'{etiket}denetim bilinen FAIL: ciktida isimler {kay:+d} px', any('k3: isimler' in h for h in r['cikti']), (k3, r['cikti'][:1])))
    return all(s)


def zaten_senaryo(etiket=''):
    """w06_zaten (Merkez PR #93 karari 1): canli r6 = uretim dosyasi (q90 yeniden kodlama) -> ZATEN_YENI; canli = eski galeri -> DUR;
    uretim k3 yazisi 9 px kaymis -> DUR; --canli-yok -> URETIM_PASS"""
    s = []
    YA = (215, 150, 40)
    ken = AD.REF_EN_AZ; AD.REF_EN_AZ = 1
    try:
        for ad, canli, kay, cy in (('PASS', 'yeni', 0, False), ('FAIL canli eski', 'eski', 0, False), ('FAIL yazi 9 px', 'yeni', 9, False), ('PASS canli yok', None, 0, True)):
            with tempfile.TemporaryDirectory() as d:
                D = __import__('pathlib').Path(d); kd = D / 'uretim' / '1_1'
                for x in (kd / 'yeni', D / 'g', D / 'canli', D / 'ref'):
                    os.makedirs(x)
                f = 'X_Y_W06_GENEL.jpg'; fy = f.replace('.jpg', '_YENI_TUM_ALTIN.jpg')
                im_g = Image.new('RGB', (3000, 2250), ZEMIN); im_y = im_g.copy()
                for j, (k, z) in enumerate(KUTU):
                    zm = (20, 25, 45) if z == 'koyu' else ZEMIN
                    im_g.paste(kutu_ciz(tam=(j < 2), zemin=zm, yazi_dx=2), (k[0], k[1]))
                    c = kutu_ciz(tam=True, zemin=zm, altin=YA, yazi_dx=2)
                    if kay and j == 2:
                        c = WK.kaydir(c, Y.olc(c)['isimler']['kutu'], kay)
                    im_y.paste(c, (k[0], k[1]))
                im_g.save(D / 'g' / f, quality=95, subsampling=0); im_y.save(kd / 'yeni' / fy, quality=95, subsampling=0)
                ref = im_y if not kay else Image.open(kd / 'yeni' / fy)
                ref.save(D / 'ref' / 'R_R_W06_GENEL_YENI_TUM_ALTIN.jpg', quality=95, subsampling=0)
                if kay:          # referans kaymasiz yeni kart (doku araligi icin)
                    im_r = Image.new('RGB', (3000, 2250), ZEMIN)
                    for j, (k, z) in enumerate(KUTU):
                        im_r.paste(kutu_ciz(tam=True, zemin=(20, 25, 45) if z == 'koyu' else ZEMIN, altin=YA, yazi_dx=2), (k[0], k[1]))
                    im_r.save(D / 'ref' / 'R_R_W06_GENEL_YENI_TUM_ALTIN.jpg', quality=95, subsampling=0)
                if canli:
                    (im_y if canli == 'yeni' else im_g).save(D / 'canli' / 'r6_123.jpg', quality=90)
                json.dump({f: KUTU}, open(kd / 'IS.json', 'w'))
                O = {f: {'posterler': [{'halka': list(K.HALKA_REF['W06_GENEL'][j]), 'ogeler': {o_: {'IoU': 0.5} for o_ in K.OGELER}} for j in range(3)]}}
                json.dump(O, open(kd / 'yeni' / 'OLCUM_TUM.json', 'w'))
                ist = os.path.join(os.path.dirname(os.path.dirname(KOK)), 'data', 'galeri_yeni_altin', 'kapi_istisna.json')
                with contextlib.redirect_stdout(io.StringIO()):
                    rc = WZ.main(['--cift', 'X_Y', '--kosu', '1_1', '--dizin', d, '--ref', str(D / 'ref'), '--istisna', ist, '--rapor', str(D / 'Z.json')] + (['--canli-yok'] if cy else []))
                Z = json.load(open(D / 'Z.json'))
                bek = {'PASS': 'ZATEN_YENI', 'PASS canli yok': 'URETIM_PASS'}.get(ad, 'DUR')
                s.append(bekle(f'{etiket}zaten {ad}', Z['durum'] == bek and (rc == 0) == (bek != 'DUR'), (Z['durum'], Z['hata'][:2])))
    finally:
        AD.REF_EN_AZ = ken
    return all(s)


ok = senaryolar() & kapi_senaryo() & kaydir_senaryo() & doku_senaryo() & denetim_senaryo() & zaten_senaryo()
# MUTASYONLAR: kod / sabit bozulunca en az bir senaryo FAIL vermeli
print('-- mutasyonlar (her biri en az bir HATA vermeli)')
n0 = len(DURUM)
MUT = 0; YAK = 0
orj = dict(PAY=Y.W06_SABLON_PAY, BANT=Y.W06_BANT, KAP=Y.W06_KAPSAMA_MIN, uygun=Y.w06_uygun, ESIK=K.YAZI_FARK_PAY, BEL=K.SABLON_BELIRSIZLIK, AR=AD.ARALIK_TUR, kaydir=WK.kaydir, YAZI=K.YAZI, DTOL=AD.DEGISMEYEN_TOL)


def mut(ad, uygula, fn):
    global MUT, YAK
    MUT += 1; uygula()
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            r = fn('[M] ')
    except Exception:
        r = False
    finally:
        Y.W06_SABLON_PAY, Y.W06_BANT, Y.W06_KAPSAMA_MIN, Y.w06_uygun, K.YAZI_FARK_PAY = orj['PAY'], orj['BANT'], orj['KAP'], orj['uygun'], orj['ESIK']
        WK.kaydir, K.YAZI, AD.DEGISMEYEN_TOL, K.SABLON_BELIRSIZLIK, AD.ARALIK_TUR = orj['kaydir'], orj['YAZI'], orj['DTOL'], orj['BEL'], orj['AR']
    YAK += (not r); print('MUT', 'YAKALANDI' if not r else 'KACTI', ad, flush=True)


mut('sablon payi 1.0 -> 10', lambda: setattr(Y, 'W06_SABLON_PAY', 10.0), senaryolar)
mut('bant 6 -> 40', lambda: setattr(Y, 'W06_BANT', 40), senaryolar)
mut('kapsama 180 -> 0', lambda: setattr(Y, 'W06_KAPSAMA_MIN', 0), senaryolar)
mut('w06_uygun her zaman True', lambda: setattr(Y, 'w06_uygun', lambda *a: True), senaryolar)
mut('w06_uygun dosya kosulu yok', lambda: setattr(Y, 'w06_uygun', lambda f, k, z, r: k == 3 and z == 'acik' and r.get('hata') == 'halka bulunamadi'), senaryolar)
mut('kapi esigi 5.5 -> 7', lambda: setattr(K, 'YAZI_FARK_PAY', 7.0), kapi_senaryo)
mut('sablon belirsizlik payi 0.4 -> 0.3', lambda: setattr(K, 'SABLON_BELIRSIZLIK', 0.3), kapi_senaryo)
mut('kaydirma uygulanmiyor (no-op)', lambda: setattr(WK, 'kaydir', lambda crop, kutu, s_: crop), kaydir_senaryo)
mut('kapi d yazi farki kontrolu yok', lambda: setattr(K, 'YAZI', ()), kaydir_senaryo)
mut('doku degismeyen tolerans 8 -> 255', lambda: setattr(AD, 'DEGISMEYEN_TOL', 300), doku_senaryo)
mut('doku renk araligi kapisi yok', lambda: setattr(AD, 'ARALIK_TUR', ()), doku_senaryo)
KAYNAK = open(os.path.join(KOK, 'yazi_merkez.py')).read()


def mut_kaynak(ad, eski, yeni):
    """yazi_merkez.py kaynak mutasyonu (inceleme bulgu 4): degistirilmis kaynak ayri modul olarak yuklenir, senaryolar onunla kosar"""
    global Y, MUT, YAK
    import types
    assert KAYNAK.count(eski) == 1, ad
    m = types.ModuleType('yazi_merkez_mut'); m.__file__ = os.path.join(KOK, 'yazi_merkez.py')
    exec(compile(KAYNAK.replace(eski, yeni), 'yazi_merkez_mut', 'exec'), m.__dict__)
    y0 = Y; Y = m; MUT += 1
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            r = senaryolar('[K] ')
    except Exception:
        r = False
    finally:
        Y = y0
    YAK += (not r); print('MUT', 'YAKALANDI' if not r else 'KACTI', ad, flush=True)


DN_KAYNAK = open(os.path.join(KOK, 'denetim.py')).read()


def mut_denetim(ad, eski, yeni):
    """denetim.py kaynak mutasyonu: bayrak kaldirilirsa denetim senaryosu FAIL vermeli"""
    global DN, MUT, YAK
    import types
    assert DN_KAYNAK.count(eski) == 1, ad
    m = types.ModuleType('denetim_mut'); m.__file__ = os.path.join(KOK, 'denetim.py')
    exec(compile(DN_KAYNAK.replace(eski, yeni), 'denetim_mut', 'exec'), m.__dict__)
    d0 = DN; DN = m; MUT += 1
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            r = denetim_senaryo('[D] ')
    except Exception:
        r = False
    finally:
        DN = d0
    YAK += (not r); print('MUT', 'YAKALANDI' if not r else 'KACTI', ad, flush=True)


mut_denetim('denetim --w06-sablon bayragi kaldirildi', "'--is', str(isp), '--w06-sablon', '--rapor', str(yg)]", "'--is', str(isp), '--rapor', str(yg)]")
mut_kaynak('ortanca kosulu kaldirildi', "if di.max() <= W06_BANT and np.median(di) < max(3.0, 0.02 * T[2]):", "if di.max() <= W06_BANT:")
mut_kaynak('sablon yolunda ayiklama kapali', "        k = dd < max(3.0, 0.03 * r)\n        if k.sum() < 50:\n            return None, None, None, None, dict(hata='w06 sablon: uydurma (< 50 piksel)')",
           "        k = dd < 1e9\n        if k.sum() < 50:\n            return None, None, None, None, dict(hata='w06 sablon: uydurma (< 50 piksel)')")
mut_kaynak('sablon fark kontrolu yok', "    if max(abs(x) for x in sf) > W06_SABLON_PAY:", "    if False:")
mut_kaynak('kapsama kontrolu yok', "    if kap < W06_KAPSAMA_MIN:", "    if False:")
del DURUM[n0:]
print('TEST', 'PASS' if ok and YAK == MUT else 'FAIL', f'{sum(DURUM)}/{len(DURUM)}', f'mutasyon {YAK}/{MUT}')
sys.exit(0 if ok and YAK == MUT else 1)
