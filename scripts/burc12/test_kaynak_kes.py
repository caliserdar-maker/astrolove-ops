"""kaynak_kes.py testi (ag kapali, sentetik poster; tasarim dosyasi yok).
POSTER2000 = 7200 sentetik posterin LANCZOS kucultmesi (gercek iliski: POSTER2000 7200'un kucultulmusu). FAIL durumlarinda
referans, degistirilmis 7200 cizimin kucultmesidir; her FAIL testi TEK kapiyi dusurur ve digerlerinin GECTI kaldigini da sinar.
Bilinen PASS: konum olculur, 5 kapi GECTI, PNG tek_isaret/ altinda, tek_isaret_DUR/ yok.
Bilinen FAIL: farkli sekil; yakin sekil (halka yaricap 57/55: poster ve katman IoU); renk kaymasi (yalniz dE); ters taraf;
cikti zemini opak (alfa 255: yalniz kenar); kesit payi 36 -> 400 (kutu); DUR isaret tek_isaret_DUR/ altina.
Sinir testi: kapilar() esik degerinde GECTI, esigin hemen otesinde DUR (5 kapi).
ana: manifest farki, bos manifest, sinir asimi, kayipli kodlayici (piksel esitligi gercekten sinanir), RGBA olmayan kaynak -> DUR;
buyuk harf sha -> GECTI.
Kullanim: python test_kaynak_kes.py
"""
import os, socket, sys, tempfile, urllib.request, json
import numpy as np, cv2
from PIL import Image


def _ag_yok(*a, **k):
    raise AssertionError('gercek ag acilmaya calisildi')


socket.socket = _ag_yok
socket.create_connection = _ag_yok
urllib.request.urlopen = _ag_yok

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kaynak_kes as K  # noqa: E402

ALTIN = (215, 160, 45)


def poster(f, sag='daire', yer=1960, renk=ALTIN, r_sag=55):
    """2000x3000 tabanli sentetik poster, f olcek (1 ya da 3.6). Gercek posterin satir yapisi: acik halka, icinde sembol,
    altinda isaret satiri (sol / sag), isim satiri, mesaj satiri."""
    W, H = round(2000 * f), round(3000 * f)
    img = np.zeros((H, W, 3), np.uint8); img[:] = (2, 10, 45)
    def p(x): return int(round(x * f))
    cv2.ellipse(img, (p(1000), p(1100)), (p(800), p(800)), 0, 140, 400, renk, max(1, p(4)), cv2.LINE_AA)
    cv2.circle(img, (p(1000), p(1100)), p(300), renk, p(30), cv2.LINE_AA)
    cv2.line(img, (p(820), p(1100)), (p(1180), p(1100)), renk, p(26), cv2.LINE_AA)
    cv2.line(img, (p(540), p(yer - 60)), (p(660), p(yer + 60)), renk, p(10), cv2.LINE_AA)   # sol: X
    cv2.line(img, (p(660), p(yer - 60)), (p(540), p(yer + 60)), renk, p(10), cv2.LINE_AA)
    if sag == 'daire':
        cv2.circle(img, (p(1400), p(yer)), p(r_sag), renk, p(10), cv2.LINE_AA)
    else:
        pts = np.array([[p(1340), p(yer + 55)], [p(1400), p(yer - 60)], [p(1460), p(yer + 55)]], np.int32)
        cv2.polylines(img, [pts], True, renk, p(10), cv2.LINE_AA)
    for x0 in (450, 1250):
        cv2.rectangle(img, (p(x0), p(2160)), (p(x0 + 300), p(2240)), renk, -1)
    cv2.rectangle(img, (p(600), p(2500)), (p(1400), p(2580)), renk, -1)
    return Image.fromarray(img)


def jpg_adli(im, yol):
    """PNG icerik, .jpg ad (kayipsiz; betik ada degil icerige bakar)"""
    im.save(yol + '.png', 'PNG'); os.replace(yol + '.png', yol)


def kur(tmp, **ref):
    """7200 girdi hep varsayilan tasarim; POSTER2000 = (ref degisiklikli) 7200 cizimin LANCZOS kucultmesi"""
    p7, p2 = os.path.join(tmp, 'p7'), os.path.join(tmp, 'p2')
    os.makedirs(p7, exist_ok=True); os.makedirs(p2, exist_ok=True)
    b = poster(3.6)
    jpg_adli(b, os.path.join(p7, 'CANCER_LIBRA_7200x10800.jpg'))
    r = poster(3.6, **ref) if ref else b
    jpg_adli(r.resize((2000, 3000), Image.LANCZOS), os.path.join(p2, 'CANCER_LIBRA.jpg'))
    return p7, p2


def ana_yaz(tmp, kip='RGBA'):
    rng = np.random.default_rng(3)
    a = np.zeros((300, 400, 4), np.uint8)
    a[60:240, 80:320, :3] = rng.integers(150, 255, (180, 240, 3)); a[60:240, 80:320, 3] = 255
    a[100:120, 100:300, 3] = 90
    y = os.path.join(tmp, f'CANCER_LIBRA_ana_{kip}.png')
    im = Image.fromarray(a, 'RGBA'); (im if kip == 'RGBA' else im.convert(kip)).save(y)
    return y, a


sonuc = []


def kontrol(ad, kosul):
    sonuc.append((ad, bool(kosul))); print(('PASS ' if kosul else 'FAIL ') + ad, flush=True)


def kos(p7, p2, burclar, *ek):
    out = os.path.join(TMP, f'o{len(sonuc)}_{burclar.replace(",", "_")}')
    rc = K.main(['--p7200', p7, '--p2000', p2, '--cikti', out, '--burclar', burclar] + list(ek))
    return rc, json.load(open(os.path.join(out, 'OLCUM.json'))), out


def tek_kapi(r, burc, dusen):
    """yalniz 'dusen' kapisi DUR, digerleri GECTI"""
    kp = r['tek_isaret'][burc].get('kapilar', {})
    return kp.get(dusen) is False and all(v for k, v in kp.items() if k != dusen) and len(kp) == 5


with tempfile.TemporaryDirectory() as TMP:
    # 1) bilinen PASS
    p7, p2 = kur(os.path.join(TMP, 'a'))
    y, kay = ana_yaz(TMP)
    ms = K.sha_dosya(y)
    rc, r, out = kos(p7, p2, 'CANCER,LIBRA', '--ana', y, '--manifest_sha', ms)
    kontrol('PASS kosusu cikis 0', rc == 0)
    kontrol('iki isaret GECTI, 5 kapi GECTI', all(r['tek_isaret'][b]['kapi'] == 'GECTI' and len(r['tek_isaret'][b]['kapilar']) == 5
                                                  and all(r['tek_isaret'][b]['kapilar'].values()) for b in ('CANCER', 'LIBRA')))
    c = r['tek_isaret']['CANCER']; l = r['tek_isaret']['LIBRA']
    print('  PASS olcum:', {b: {k: r['tek_isaret'][b][k] for k in ('iou', 'iou_katman', 'dE2000', 'kutu_fark', 'kenar_alfa')} for b in ('CANCER', 'LIBRA')})
    kontrol('sol isaret konumu olculdu (merkez x 600*3.6 +-15)', abs(c['merkez_tam'][0] - 2160) <= 15)
    kontrol('sag isaret konumu olculdu (merkez x 1400*3.6 +-15)', abs(l['merkez_tam'][0] - 5040) <= 15)
    kontrol('isaret merkez y (1960*3.6 +-15)', abs(r['konum_y']['en_az'] - 7056) <= 15)
    kontrol('tek_isaret PNG yazildi, tek_isaret_DUR yok', all(os.path.exists(os.path.join(out, 'tek_isaret', f'{b}.png')) for b in ('CANCER', 'LIBRA'))
            and not os.path.exists(os.path.join(out, 'tek_isaret_DUR')))
    kontrol('ana kapi GECTI, manifest ayni', r['ana']['kapi'] == 'GECTI' and r['ana']['manifest_ayni'] is True)
    geri = np.asarray(Image.open(os.path.join(out, 'ana', r['ana']['yazilan'])).convert('RGBA'))
    kontrol('ana kayipsiz: cozulen dosya kaynakla piksel esit', np.array_equal(geri, kay))
    kontrol('OLCUM.md var ve GECTI', 'Sonuc: GECTI' in open(os.path.join(out, 'OLCUM.md'), encoding='utf-8').read())

    # 2) bilinen FAIL: referansta sag isaret farkli sekil; DUR cikti ayri klasorde
    p7b, p2b = kur(os.path.join(TMP, 'b'), sag='ucgen')
    rc, r, out = kos(p7b, p2b, 'LIBRA')
    kontrol('FAIL: farkli sekil -> cikis 3, LIBRA DUR', rc == 3 and r['tek_isaret']['LIBRA']['kapi'] == 'DUR')
    kontrol('FAIL: DUR isaret tek_isaret_DUR/ altinda, tek_isaret/ altinda YOK',
            os.path.exists(os.path.join(out, 'tek_isaret_DUR', 'LIBRA.png')) and not os.path.exists(os.path.join(out, 'tek_isaret', 'LIBRA.png')))

    # 3) bilinen FAIL (esige yakin): halka yaricap 57 / 55 -> poster ve katman IoU esik altinda (0,5 esikte gecerdi)
    p7c, p2c = kur(os.path.join(TMP, 'c'), r_sag=57)
    rc, r, out = kos(p7c, p2c, 'LIBRA')
    v = r['tek_isaret']['LIBRA']; print('  yakin sekil:', v.get('iou'), v.get('iou_katman'))
    kontrol('FAIL: yakin sekil -> cikis 3, poster IoU ve katman IoU DUR, ikisi de 0,5 ustu',
            rc == 3 and v['kapilar']['iou'] is False and v['kapilar']['iou_katman'] is False and v['iou'] > 0.5 and v['iou_katman'] > 0.5)

    # 4) bilinen FAIL: renk kaymasi -> yalniz dE DUR
    p7d, p2d = kur(os.path.join(TMP, 'd'), renk=(200, 180, 70))
    rc, r, out = kos(p7d, p2d, 'LIBRA')
    print('  renk:', r['tek_isaret']['LIBRA'].get('dE2000'))
    kontrol('FAIL: renk kaymasi -> cikis 3, yalniz dE2000 DUR', rc == 3 and tek_kapi(r, 'LIBRA', 'dE2000'))

    # 5) bilinen FAIL: taraf ters (sol isaret sag referansla)
    eski = dict(K.ISARET)
    K.ISARET['LIBRA'] = ('CANCER_LIBRA', 'a')
    def ref_ters(p, t, _f=K.ref_isaret): return _f(p, 'b')
    K.ref_isaret = ref_ters
    rc, r, out = kos(p7, p2, 'LIBRA')
    K.ref_isaret = ref_ters.__defaults__[0]; K.ISARET.clear(); K.ISARET.update(eski)
    kontrol('FAIL: ters esleme -> cikis 3', rc == 3)

    # 6) bilinen FAIL: cikti zemini opak (katman alfasi 255) -> yalniz kenar DUR
    def opak(img, gen=31, _f=K.katman_tam):
        L = _f(img, gen); L[..., 3] = 255; return L
    K.katman_tam = opak
    rc, r, out = kos(p7, p2, 'CANCER')
    K.katman_tam = opak.__defaults__[1]
    kontrol('FAIL: opak zemin -> cikis 3, yalniz kenar DUR', rc == 3 and tek_kapi(r, 'CANCER', 'kenar'))

    # 7) bilinen FAIL: kesit payi 36 -> 400 -> kutu DUR
    K.PAD = 400
    rc, r, out = kos(p7, p2, 'CANCER')
    K.PAD = 36
    kontrol('FAIL: kesit payi 400 -> cikis 3, kutu DUR', rc == 3 and r['tek_isaret']['CANCER']['kapilar']['kutu'] is False)

    # 8) sinir testi: kapilar() esikte GECTI, esigin hemen otesinde DUR
    taban = dict(iou=K.ESIK_IOU, iou_katman=K.ESIK_IOU_K, dE2000=K.ESIK_DE, kutu_fark=K.ESIK_KUTU, kenar_alfa=K.ESIK_KENAR)
    kontrol('sinir: tam esikte 5 kapi GECTI', all(K.kapilar(taban).values()))
    otesi = dict(iou=-1e-4, iou_katman=-1e-4, dE2000=1e-4, kutu_fark=1e-4, kenar_alfa=1e-4)
    KAPI_ADI = dict(iou='iou', iou_katman='iou_katman', dE2000='dE2000', kutu_fark='kutu', kenar_alfa='kenar')
    for ad, dlt in otesi.items():
        o = dict(taban); o[ad] = o[ad] + dlt; kp = K.kapilar(o); ka = KAPI_ADI[ad]
        kontrol(f'sinir: {ad} esigin otesinde DUR, digerleri GECTI', kp[ka] is False and all(v for k, v in kp.items() if k != ka))
    kontrol('sinir: dE2000 None -> DUR', K.kapilar(dict(taban, dE2000=None))['dE2000'] is False)
    kontrol('esikler beklenen degerde (0,90 / 0,85 / 2,0 / 0,10 / 5,0)',
            (K.ESIK_IOU, K.ESIK_IOU_K, K.ESIK_DE, K.ESIK_KUTU, K.ESIK_KENAR) == (0.90, 0.85, 2.0, 0.10, 5.0))

    # 9) ana: manifest farkli / bos -> DUR, dosya yok; buyuk harf sha -> GECTI
    rc, r, out = kos(p7, p2, 'CANCER', '--ana', y, '--manifest_sha', '0' * 64)
    kontrol('FAIL: manifest farkli -> ana DUR, cikis 3, dosya yok', rc == 3 and r['ana']['kapi'] == 'DUR' and r['ana']['manifest_ayni'] is False
            and not os.path.exists(os.path.join(out, 'ana')))
    rc, r, out = kos(p7, p2, 'CANCER', '--ana', y)
    kontrol('FAIL: manifest bos -> ana DUR, cikis 3, dosya yok', rc == 3 and r['ana']['kapi'] == 'DUR' and not os.path.exists(os.path.join(out, 'ana')))
    rc, r, out = kos(p7, p2, 'CANCER', '--ana', y, '--manifest_sha', ' ' + ms.upper() + ' ')
    kontrol('buyuk harf / bosluklu sha -> ana GECTI', rc == 0 and r['ana']['kapi'] == 'GECTI')

    # 10) ana: boyut siniri asimi -> DUR, dosya yazilmaz
    s0 = K.SINIR; K.SINIR = 100
    rc, r, out = kos(p7, p2, 'CANCER', '--ana', y, '--manifest_sha', ms)
    K.SINIR = s0
    kontrol('FAIL: sinir asimi -> ana DUR, dosya yok', rc == 3 and r['ana']['kapi'] == 'DUR' and not os.path.exists(os.path.join(out, 'ana')))

    # 11) ana: kayipli kodlayici -> piksel esit DEGIL -> DUR (kaynak_kes'in esitlik kodu gercekten sinanir)
    import io
    def kayipli(kay):
        b = io.BytesIO(); Image.fromarray(kay, 'RGBA').save(b, 'WEBP', quality=80); return b.getvalue()
    eski_k = dict(K.KODLA); K.KODLA.update(webp=kayipli, png=kayipli)
    rc, r, out = kos(p7, p2, 'CANCER', '--ana', y, '--manifest_sha', ms)
    K.KODLA.clear(); K.KODLA.update(eski_k)
    kontrol('FAIL: kayipli kodlayici -> piksel esit degil, ana DUR, dosya yok',
            rc == 3 and r['ana']['kapi'] == 'DUR' and not any(c['piksel_esit'] for c in r['ana']['aday']) and not os.path.exists(os.path.join(out, 'ana')))

    # 12) ana: kaynak RGBA degil (RGB) -> DUR
    y2, _ = ana_yaz(TMP, 'RGB')
    rc, r, out = kos(p7, p2, 'CANCER', '--ana', y2, '--manifest_sha', K.sha_dosya(y2))
    kontrol('FAIL: kaynak kipi RGB -> ana DUR', rc == 3 and r['ana']['kapi'] == 'DUR' and r['ana']['kaynak_kip'] == 'RGB')

bas = sum(1 for _, k in sonuc if k)
print(f'{bas}/{len(sonuc)} PASS')
sys.exit(0 if bas == len(sonuc) else 1)
