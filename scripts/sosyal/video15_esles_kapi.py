"""Eslesen gecis kapisi: kart (itilmis B) ve tablo katmanlarinda ozgun sembol merkezi/olcegi (ECC, sablon kaynak 204 sembolu)
ve cikti mp4'te ekrandaki sembolun kare kare kaymasi. Kullanim: video15_esles_kapi.py cikti.mp4 klasor kaynak.mp4 [video15_e3 zamanlama argumanlari]
Cikis kodu: kapi PASS 0, FAIL 1 (esik: katman ve ekran merkez <= 2 px, olcek <= %1). Yerel esles_kapi.py ile ayni olcum."""
import sys, os, json, cv2, numpy as np
mp4, kl, KAYNAK = sys.argv[1], sys.argv[2], sys.argv[3]; os.makedirs(kl, exist_ok=True)
sys.argv = [sys.argv[0]] + sys.argv[4:]
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import video15_e3 as v, video15_esles_kayit as ek
C204 = ek.C204
s = v.sabit_kareler(KAYNAK); B = v.b_sahnesi(s); kat = {'B': B}; kat['W'], kat['kart_zemin'], kat['D'] = v.sembol_katmanlari(B, s[204])
u8 = lambda x: np.clip(x + 0.5, 0, 255).astype(np.uint8)
kay = {}
cap = cv2.VideoCapture(KAYNAK); i = 0
while True:
    ok, f = cap.read()
    if not ok or i > 260: break
    if i >= 200: kay[i] = f.astype(np.float32)
    i += 1
def poster(t):
    a = int(np.floor(t)); x = t - a
    return kay[a] * (1 - x) + (kay[a + 1] * x if x > 1e-9 else 0)
# 12 Ara (Merkez KARARLAR 65): kapi olcumu hedef karede yalniz sembol bolgesinde (ek.hmaske_yap: kaynak 204 altin sembolu,
# ek.GENISLET = 41 px). 78 kosusu 48675102647: AQUARIUS_PISCES'te kartin yan isaret/yazisi pencereye girip olcegi %1.08 kaydirdi
# (maskeli %0.07). Eski maskesiz olcum 'ekran_maskesiz' alaninda bilgi olarak kalir. Esikler degismedi (ek.ESIK_PX, ek.ESIK_YUZDE).
HMASKE = ek.hmaske_yap(s[204])
_onceki = {}
def olc(fr, anahtar='x', maskeli=True):
    # ECC yakinsamazsa onceki karenin sonucuyla yeniden dene (VIRGO_VIRGO, buyume evresi); yine olmazsa None.
    # Kapi penceresinde None -> FAIL (asagida).
    k = anahtar + ('m' if maskeli else '')
    r = ek.sembol_olc(s[204], fr, HMASKE if maskeli else None)
    if r is None and k in _onceki:
        r = ek.sembol_olc(s[204], fr, HMASKE if maskeli else None, ilk=_onceki[k])
    if r is None:
        return None
    _onceki[k] = r.pop('W')
    return r
# cikti kareleri
cap = cv2.VideoCapture(mp4); cik = {}; i = 0
bas, son = v.B_CIK - v.ITME - v.KES, v.B_CIK + v.GEC + 8 - v.KES
while True:
    ok, f = cap.read()
    if not ok or i > son: break
    if i >= bas - 2: cik[i] = f
    i += 1
sat = []
for o in range(bas - 2, son + 1):
    f = o + v.KES; p = v.plan(f); r = {'cikti_kare': o, 'sn': round(o / 30, 3), 'katman': [(str(k) if not isinstance(k, tuple) else f'{k[0]}:{k[1]:.3f}', round(w, 3)) for k, w in p]}
    kart = [k for k, w in p if isinstance(k, tuple) and k[0] == 'Bs']
    tab = [(k, w) for k, w in p if isinstance(k, float)]
    if kart:
        r['kart'] = olc(v.kart_sembol(kat, kart[0][1]), 'kart')
    if tab:
        r['tablo_kaynak'] = round(tab[0][0], 3); r['tablo'] = olc(poster(tab[0][0]), 'tablo')
    if r.get('kart') and r.get('tablo'):
        mf, of = ek.fark(r['kart'], r['tablo']); r['katman_merkez_fark_px'] = round(mf, 2); r['katman_olcek_fark_yuzde'] = round(of, 3)
    r['ekran'] = olc(cik[o], 'ekran'); r['ekran_maskesiz'] = olc(cik[o], 'ekran', maskeli=False)
    sat.append(r)
pencere = [r for r in sat if v.B_CIK - v.KES <= r['cikti_kare'] < v.B_CIK + v.GEC - v.KES]
eksik = [r['cikti_kare'] for r in pencere if r['ekran'] is None or ('kart' in r and r['kart'] is None) or ('tablo' in r and r['tablo'] is None)]
if eksik:  # kapi penceresinde olculemeyen kare -> FAIL (gevsetme yok)
    json.dump({'ozet': {'kapi': 'FAIL', 'olculemeyen_kare': eksik}, 'satirlar': sat}, open(os.path.join(kl, 'esles_kapi.json'), 'w'), indent=1)
    print(json.dumps({'kapi': 'FAIL', 'olculemeyen_kare': eksik})); sys.exit(1)
gec = [r for r in sat if 'katman_merkez_fark_px' in r]
ek_ = [r['ekran'] for r in pencere]
ref = ek_[0]
ard = [(a['ekran'], b['ekran']) for a, b in zip(sat, sat[1:]) if a['ekran'] and b['ekran']]
ozet = {'gecis_kare': len(gec),
        'katman_merkez_fark_max_px': max(r['katman_merkez_fark_px'] for r in gec),
        'katman_olcek_fark_max_yuzde': max(r['katman_olcek_fark_yuzde'] for r in gec),
        'ekran_merkez_kayma_max_px': round(max(float(np.hypot(x['cx'] - ref['cx'], x['cy'] - ref['cy'])) for x in ek_), 2),
        'ekran_olcek_fark_max_yuzde': round(max(100 * abs(x['olcek'] / ref['olcek'] - 1) for x in ek_), 3),
        'ekran_ardisik_kayma_max_px': round(max(float(np.hypot(b['cx'] - a['cx'], b['cy'] - a['cy'])) for a, b in ard), 2),
        'olculemeyen_kare_pencere_disi': [r['cikti_kare'] for r in sat if r['ekran'] is None],
        'olcum': 'hedefte sembol bolgesi maskeli (12 Ara); maskesiz deger satirlarda ekran_maskesiz',
        'ekran_cc_min_gecis': min(x['cc'] for x in ek_)}
ozet['kapi'] = 'PASS' if ek.kapi_gecer(ozet['katman_merkez_fark_max_px'], ozet['katman_olcek_fark_max_yuzde']) and ek.kapi_gecer(ozet['ekran_merkez_kayma_max_px'], ozet['ekran_olcek_fark_max_yuzde']) else 'FAIL'
json.dump({'ozet': ozet, 'satirlar': sat}, open(os.path.join(kl, 'esles_kapi.json'), 'w'), indent=1)
print(json.dumps(ozet))
for r in sat:
    print(r['cikti_kare'], r['sn'], r.get('katman_merkez_fark_px', '-'), r.get('katman_olcek_fark_yuzde', '-'), r['ekran'], 'maskesiz', r['ekran_maskesiz'])
# gorsel: gecis kareleri buyutulmus (sembol cevresi 2x) + katman ust uste (kirmizi kart, yesil tablo)
y0, y1, x0, x1 = 560, 950, 330, 760
pan = []
for o in [bas, bas + 15, v.B_CIK - v.KES - 1, v.B_CIK - v.KES + 6, v.B_CIK - v.KES + 12, v.B_CIK - v.KES + 18, v.B_CIK - v.KES + 24, v.B_CIK - v.KES + 35, son]:
    im = cv2.resize(cik[o][y0:y1, x0:x1], None, fx=1.0, fy=1.0); cv2.putText(im, f'{o} ({o/30:.2f}s)', (8, 28), 0, 0.8, (0, 255, 255), 2); pan.append(im)
cv2.imwrite(os.path.join(kl, 'gecis_kareleri_sembol.jpg'), np.vstack([np.hstack(pan[:5]), np.hstack(pan[5:] + [np.zeros_like(pan[0])])]))
ust = []
for r in gec[::6] + [gec[-1]]:
    f = r['cikti_kare'] + v.KES; e = [k for k, w in v.plan(f) if isinstance(k, tuple)][0][1]
    kb = v.kart_sembol(kat, e)
    tb = poster(r['tablo_kaynak'])
    g1, g2 = ek.kanal(kb)[y0:y1, x0:x1], ek.kanal(tb)[y0:y1, x0:x1]
    im = np.dstack([np.zeros_like(g1), g2, g1]) * 255
    im = np.clip(im * 1.6, 0, 255).astype(np.uint8); cv2.putText(im, f"{r['cikti_kare']} d={r['katman_merkez_fark_px']}px", (8, 28), 0, 0.8, (255, 255, 255), 2)
    yan = np.hstack([u8(kb[y0:y1, x0:x1]), u8(tb[y0:y1, x0:x1]), im]); ust.append(yan)
cv2.imwrite(os.path.join(kl, 'katman_ust_uste.jpg'), np.vstack(ust))
sys.exit(0 if ozet['kapi'] == 'PASS' else 1)
