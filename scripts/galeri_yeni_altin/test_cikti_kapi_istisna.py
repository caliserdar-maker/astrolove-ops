"""cikti_kapi goz onayli istisna testi (Serdar 29 Kas "evet"; data/galeri_yeni_altin/kapi_istisna.json). Ag yok (yalniz yerel JSON).
Gercek istisna listesi ve kosu 46268127426'nin olculen degerleri kullanilir. Beklenen:
  bilinen PASS: listedeki birebir deger -> cikis 0, durum PASS_ISTISNA, FAIL istisna_fail'de kaliyor
  bilinen FAIL: deger 0.1 px farkli, baska kutu / oge / dosya, istisna listesi verilmemis, istisna disi ek FAIL -> cikis 1 (DUR)
Kullanim: python test_cikti_kapi_istisna.py
"""
import json, os, socket, sys, tempfile, contextlib, io

socket.socket = None
KOK = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, KOK)
import cikti_kapi as K  # noqa: E402

IST = os.path.join(os.path.dirname(os.path.dirname(KOK)), 'data', 'galeri_yeni_altin', 'kapi_istisna.json')
OGE = {o: {'IoU': 0.5} for o in K.OGELER if o != 'halka'}
DURUM = []


def kos(d, f, yc, yg, istisna=True):
    O = {f: {'posterler': [{'halka': list(K.HALKA_REF['W09_PW'][0]), 'ogeler': dict(OGE, halka={'IoU': 0.5})}],
             'baslik': {'yazi_kutu': [1100, 353, 1900, 420]}}}
    IS = {f: [[[984, 680, 2023, 2031], 'acik']]}
    p = {k: os.path.join(d, k + '.json') for k in ('O', 'IS', 'YC', 'YG', 'R')}
    json.dump(O, open(p['O'], 'w')); json.dump(IS, open(p['IS'], 'w'))
    json.dump({f: [yc]}, open(p['YC'], 'w')); json.dump({f: [yg]}, open(p['YG'], 'w'))
    arg = ['--olcum', p['O'], '--is', p['IS'], '--yazi-cikti', p['YC'], '--yazi-galeri', p['YG'], '--rapor', p['R']] + (['--istisna', IST] if istisna else [])
    with contextlib.redirect_stdout(io.StringIO()):
        rc = K.main(arg)
    return rc, json.load(open(p['R']))


def bekle(ad, kosul, ek=''):
    DURUM.append(bool(kosul)); print('OK ' if kosul else 'HATA', ad, ek)


Y = lambda i, m: {'isimler': {'sapma': i}, 'mesaj': {'sapma': m}}
with tempfile.TemporaryDirectory() as d:
    f = 'CAPRICORN_SAGITTARIUS_W09_PW.jpg'
    rc, R = kos(d, f, Y(9.4, 0.4), Y(2.8, 2.8))
    bekle('bilinen PASS CAPRICORN_SAGITTARIUS birebir (6.6 px)', rc == 0 and R['durum'] == 'PASS_ISTISNA' and len(R.get('istisna_fail', [])) == 1, R['durum'])
    rc, R = kos(d, f, Y(9.5, 0.4), Y(2.8, 2.8))
    bekle('bilinen FAIL deger 0.1 px farkli', rc == 1 and R['durum'] == 'DUR')
    rc, R = kos(d, f, Y(9.4, 0.4), Y(2.8, 2.8), istisna=False)
    bekle('bilinen FAIL istisna listesi yok', rc == 1)
    rc, R = kos(d, f, Y(9.4, 9.0), Y(2.8, 2.8))
    bekle('bilinen FAIL istisna + liste disi mesaj FAIL', rc == 1 and len(R.get('istisna_fail', [])) == 1 and len(R['hata']) == 1)
    rc, R = kos(d, 'CAPRICORN_SAGITTARIUS_W08_DB.jpg'.replace('W08_DB', 'W09_PW').replace('CAPRICORN_SAGITTARIUS', 'CAPRICORN_LEO'), Y(9.4, 0.4), Y(2.8, 2.8))
    bekle('bilinen FAIL baska dosya ayni deger', rc == 1)
    f = 'AQUARIUS_CAPRICORN_W09_PW.jpg'
    rc, R = kos(d, f, Y(7.6, -0.4), {'hata': 'halka bulunamadi'})
    bekle('bilinen PASS AQUARIUS_CAPRICORN olculemeyen (isimler + mesaj)', rc == 0 and len(R.get('istisna_fail', [])) == 2, R['durum'])
    rc, R = kos(d, f, Y(7.6, -0.4), Y(3.0, 1.0))
    bekle('bilinen FAIL galeri olculurse istisna uymaz (fark 4.6 / -1.4 PASS ama istisna kullanilmaz)', rc == 0 and not R.get('istisna_fail'))
    rc, R = kos(d, f, Y(7.6, -0.4), Y(1.0, 1.0))
    bekle('bilinen FAIL galeri olculur ve fark 6.6 -> DUR (istisna galeri None icin)', rc == 1)

print('TEST', 'PASS' if all(DURUM) else 'FAIL', f'{sum(DURUM)}/{len(DURUM)}')
sys.exit(0 if all(DURUM) else 1)
