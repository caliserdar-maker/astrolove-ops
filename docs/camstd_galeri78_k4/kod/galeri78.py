"""78 cift cam (5 sahne) + standee (4 sahne) galerisi. Pilot duzeni (yerlestir.py, roi=True), tasarim KODLA; AI yok, ucretsiz.
Cam kazima = siparis_cam_std (gercek baski dosyasi yolu, leke temizligi dahil). Ornek isim/mesaj tum ciftlerde pilotla ayni.
Standee tasarimi = Actions kosusu 48387454075 katmanlari (halka, sembol, burc_a, burc_b; 78/78 PASS) + pilot isimler/mesaj
(standee/katman_golgesiz), o1_v18_yap.py A duzeni; burc isareti x = pilot isim merkezi (poster kurali), y = kendi posteri.

Kapilar (her biri bilinen PASS + bilinen FAIL ile):
 K1 kurulum: CANCER_LIBRA standee tasarimi == standee/onizleme/O1_v18_poster.png (piksel). FAIL ornegi: AQUARIUS_TAURUS.
 K2 cam baski kapilari (siparis_cam_std.cam_kapilari: boyut, murekkep, kenar payi >= 20 px).
 K3 kimlik: her cikti gorselinden tasarim ters perspektifle geri cozulur; 78 ciftin beklenen tasarimiyla (ortak ogeler
    cikarilarak) korelasyon; en iyi eslesme kendisi olmali ve kendi skor >= K3_MIN. FAIL ornegi: CANCER_LIBRA adina LEO_VIRGO.
 K4 geometri: dortgenler/kirpma/en-boy pilot dortgenler.json ile ayni; tasarim_disari_px == 0.
Kullanim: python galeri78.py [--ciftler A_B,C_D] [--paralel 2]
"""
import argparse, json, os, sys, time, hashlib
from multiprocessing import Pool
import cv2
import numpy as np
from PIL import Image

D = '<KOK>/yeni_urun_plan/galeri_cam_std/'
KOK = '<KOK>/'
sys.path.insert(0, D)
sys.path.insert(0, KOK + 'yeni_urun_plan/siparis')
import yerlestir as Y            # noqa: E402
import siparis_cam_std as S      # noqa: E402

KATMAN = D + '_katman78/'                      # Drive TEMP/STANDEE_KATMAN78_20261209/48387454075 yerel kopyasi
KOSU = '48387454075'
GOLGESIZ = KOK + 'standee/katman_golgesiz/'
PB = json.load(open(KOK + 'altin_pilot_20261128/pin_kaynak/KATMAN_BILGI.json'))
O1_PILOT = KOK + 'standee/onizleme/O1_v18_poster.png'
OUT = D + 'galeri78/'
I1, I2, MESAJ = 'EMILY', 'JAMES', 'It Began With a Kiss in the Rain'     # pilot ornek (CANCER_LIBRA posteri)
PILOT = 'CANCER_LIBRA'
W, H, k = 1200, 1800, 0.6
DPI = 300
K3_MIN = 0.5
# K4 cam icerik anahtarlari: pilot/dortgenler.json pilot D1 tasarimiyla olculdu; galeri siparis yolu maskesini kullanir.
# Referans: pilot yolu (_arac/yerlestir_pilot_yedek.py, tam kare) PILOT ciftin siparis yolu tasarimiyla (_arac/k4ref/kontrol.py)
ICERIK = ['en_boy_sapma_yuzde', 'duzleme_geri_en_boy_sapma_yuzde']
K4_ICERIK_REF = D + '_arac/k4ref/K4_icerik_ref.json'
GEOM = {'cam': ['plaka_dis_TL_TR_BR_BL', 'tasarim_dortgeni_TL_TR_BR_BL', 'plaka_yukseklik_en', 'en_boy_sapma_yuzde', 'duzleme_geri_en_boy_sapma_yuzde'],
        'standee': ['panel_dortgeni_TL_TR_BR_BL', 'tasarim_kirpma_px_1200x1800', 'en_boy_sapma_yuzde', 'kenar_dogrusu_artik_px', 'kapanmayan_koyu_halka_px', 'panel_alani_px']}


def ciftler():
    import csv
    return [r['cift'] for r in csv.DictReader(open('<KOK>/ops_push/data/pod/pod78_ids.csv'))]


# ------------------------------------------------------------------ standee tasarimi (o1_v18_yap.py A ile ayni)
def zemin_rgba():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.clip(np.sqrt(((xx - W / 2) / (W * .75)) ** 2 + ((yy - H * .4) / (H * .75)) ** 2), 0, 1)[..., None]
    c = np.array([2, 15, 60], np.float32) * (1 - d) + np.array([1, 2, 10], np.float32) * d
    return Image.fromarray(np.concatenate([c, np.full((H, W, 1), 255, np.float32)], 2).astype(np.uint8), "RGBA")


def kes(im):
    r = int(3 * DPI / 25.4); m = np.zeros((H, W), np.uint8)
    cv2.rectangle(m, (r, 0), (W - 1 - r, H - 1), 1, -1); cv2.rectangle(m, (0, r), (W - 1, H - 1 - r), 1, -1)
    for cx, cy in [(r, r), (W - 1 - r, r), (r, H - 1 - r), (W - 1 - r, H - 1 - r)]: cv2.circle(m, (cx, cy), r, 1, -1)
    return Image.fromarray(np.where(m[..., None] > 0, np.array(im), 0).astype(np.uint8))


def kat(yol):
    L = Image.open(yol); return L.resize((round(L.width * k), round(L.height * k)), Image.LANCZOS)


def o1_tasarim(c, katman=KATMAN):
    bil = json.load(open(f'{katman}{c}/KATMAN_BILGI.json'))
    im = zemin_rgba()
    for ad in ('halka', 'sembol'):
        o = bil[ad]['ofset']; im.alpha_composite(kat(f'{katman}{c}/KATMAN_{ad}.png'), (round(o[0] * k), round(o[1] * k)))
    for ad in ('burc_a', 'burc_b'):
        pk = PB[ad]['kutu_poster']; kp = bil[ad]['kutu_poster']; o = bil[ad]['ofset']
        x = (pk[0] + pk[2] / 2) - (kp[0] + kp[2] / 2 - o[0])          # isaret merkezi = pilot isim merkezi
        im.alpha_composite(kat(f'{katman}{c}/KATMAN_{ad}.png'), (round(x * k), round(o[1] * k)))
    for ad in ('isimler', 'mesaj'):
        o = PB[ad]['ofset']; im.alpha_composite(kat(f'{GOLGESIZ}KATMAN_{ad}.png'), (round(o[0] * k), round(o[1] * k)))
    return kes(im)


def cam_tasarim(c):
    b1, b2 = c.split('_')
    m = S.cam_maske(S.poster_maskesi(b1, b2, I1, I2, MESAJ))
    return m, S.cam_kapilari(m)


# ------------------------------------------------------------------ K3: ciktidan tasarimi geri coz
KC = (285, 450)     # cam tasarim uzayi kucuk (1425x2250 / 5)
KS = (240, 360)     # standee tasarim uzayi kucuk (1200x1800 / 5)


def geri_cam(img, ad, olcum):
    s = Y.sahne(ad)
    d = cv2.cvtColor(np.asarray(img), cv2.COLOR_RGB2GRAY).astype(np.float32) - cv2.cvtColor(s.astype(np.uint8), cv2.COLOR_RGB2GRAY).astype(np.float32)
    M = cv2.getPerspectiveTransform(np.float32([[0, 0], [1425, 0], [1425, 2250], [0, 2250]]), np.float32(olcum['tasarim_dortgeni_TL_TR_BR_BL']))
    g = cv2.warpPerspective(d, M, (1425, 2250), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP)
    g = cv2.resize(g, KC, interpolation=cv2.INTER_AREA)
    return np.clip(g / max(np.percentile(g, 99.5), 1e-3), 0, 1)


def geri_std(img, ad, olcum):
    x0, y0, cw, ch = olcum['tasarim_kirpma_px_1200x1800']
    src = np.float32([[x0, y0], [x0 + cw, y0], [x0 + cw, y0 + ch], [x0, y0 + ch]])
    M = cv2.getPerspectiveTransform(src, np.float32(olcum['panel_dortgeni_TL_TR_BR_BL']))
    g = cv2.cvtColor(np.asarray(img), cv2.COLOR_RGB2GRAY).astype(np.float32)
    g = cv2.warpPerspective(g, M, (W, H), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP)
    return cv2.resize(g, KS, interpolation=cv2.INTER_AREA) / 255


def std_beklenen(o1):
    return cv2.resize(cv2.cvtColor(np.asarray(o1.convert('RGB')), cv2.COLOR_RGB2GRAY).astype(np.float32), KS, interpolation=cv2.INTER_AREA) / 255


def cam_beklenen(m):
    return cv2.resize(m.astype(np.float32), KC, interpolation=cv2.INTER_AREA)


def kimlik(geri, beklenen, gecerli):
    """beklenen: {cift: dizi}. Ortak ogeler (ortalama) cikarilir; Pearson korelasyonu. Donus (en_iyi, skorlar)."""
    ort = np.mean(list(beklenen.values()), 0)
    r = (geri - geri[gecerli].mean())[gecerli]
    sk = {}
    for c, b in beklenen.items():
        e = (b - ort)[gecerli]
        sk[c] = float(np.dot(r - r.mean(), e - e.mean()) / (np.linalg.norm(r - r.mean()) * np.linalg.norm(e - e.mean()) + 1e-9))
    return max(sk, key=sk.get), sk


# ------------------------------------------------------------------ is parcalari
K2_MIN = 20  # siparis_cam_std.cam_kapilari C3 ile ayni (kenar payi >= 20 px)


def k2_kontrol(pay):
    """K2: cam baski kenar payi (sol/sag/ust/alt) her yonde >= K2_MIN; onbellekten (tasarim_tamam.json) gelen deger de denetlenir."""
    return 'PASS' if isinstance(pay, dict) and set(pay) == {'sol', 'sag', 'ust', 'alt'} and min(pay.values()) >= K2_MIN else f'FAIL {pay}'


def jpg_saglam(yol):
    """Sahne gorseli kapisi: dosya var, JPEG ve tam cozulur (load). Yok, 0 bayt, bozuk, kesik ya da JPEG olmayan dosya False."""
    try:
        with Image.open(yol) as im:
            im.load()
            return im.format == 'JPEG'
    except Exception:
        return False


def k4_kontrol(olc, icerik_ref, pilot_olc, klasor=None):
    """K4 geometri (fail-closed): sahne kumesi ve her sahnenin anahtar kumesi pilot/dortgenler.json ile birebir; urun ayni;
    geometri anahtarlari birebir; cam icerik oranlari (ICERIK) pilot yolunun ayni tasarimla olcumuyle (K4_ICERIK_REF) birebir;
    tasarim_disari_px 0; klasor verilirse her sahnenin jpg'si var, JPEG ve tam acilir (jpg_saglam). Bos / eksik olcum FAIL. -> 'PASS' ya da hata listesi."""
    if not isinstance(olc, dict) or not olc:
        return ['olcum bos ya da sozluk degil']
    hata = []
    if set(olc) != set(pilot_olc):
        hata.append(f'sahne kumesi farkli: eksik {sorted(set(pilot_olc) - set(olc))} fazla {sorted(set(olc) - set(pilot_olc))}')
    for ad, P in pilot_olc.items():
        v = olc.get(ad)
        if not isinstance(v, dict):
            hata.append(f'{ad} olcum yok'); continue
        if set(v) != set(P):
            hata.append(f'{ad} anahtar kumesi farkli: {sorted(set(v) ^ set(P))}'); continue
        if v['urun'] != P['urun']:
            hata.append(f'{ad}.urun'); continue
        for key in GEOM[P['urun']]:
            ref = icerik_ref[ad][key] if (P['urun'] == 'cam' and key in ICERIK) else P[key]
            if v[key] != ref: hata.append(f'{ad}.{key}')
        if v['tasarim_disari_px'] != 0: hata.append(f'{ad}.tasarim_disari_px={v["tasarim_disari_px"]}')
        if klasor is not None and not jpg_saglam(klasor + ad + '.jpg'): hata.append(f'{ad}.jpg yok, bos ya da acilamiyor')
    return hata or 'PASS'


def cift_sonuc(v):
    """Cift sonucu (fail-closed): K2, K4 PASS ve K3 her sahne icin (Y.CAM + Y.STD, eksiksiz) PASS."""
    v['K2'] = k2_kontrol(v.get('K2_cam_kenar_payi'))
    k3 = v.get('K3') or {}
    return 'PASS' if v['K2'] == 'PASS' and v.get('K4') == 'PASS' and set(k3) == set(Y.CAM + Y.STD) \
        and all(x.get('sonuc') == 'PASS' for x in k3.values()) else 'FAIL'


def tasarim_isi(c, yalniz_cam=False):
    d = OUT + c + '/'; os.makedirs(d, exist_ok=True)
    yc = d + 'tasarim_cam_1425x2250.png'
    if os.path.exists(yc):
        m = np.asarray(Image.open(yc).convert('L')) < 128; pay = S.cam_kapilari(m)
    else:
        m, pay = cam_tasarim(c)
        Image.fromarray(np.where(m, 0, 255).astype(np.uint8)).save(yc)   # siyah = kazinir (D1 bicimi)
    if not yalniz_cam:
        o = o1_tasarim(c); o.save(d + 'tasarim_standee_1200x1800.png', dpi=(DPI, DPI))
    return c, pay


def yalniz_cam_isi(c):
    return tasarim_isi(c, yalniz_cam=True)


def render_isi(c):
    d = OUT + c + '/'
    kose = json.load(open(D + 'pilot/kose_cam.json'))
    alfa = 1 - np.array(Image.open(d + 'tasarim_cam_1425x2250.png').convert('L')).astype(np.float32) / 255
    o1 = Image.open(d + 'tasarim_standee_1200x1800.png')
    r = {}
    for ad in Y.CAM:
        r[ad] = Y.cam(ad, kose[ad], d1=alfa, cikti=d + ad + '.jpg', roi=True)
    for ad in Y.STD:
        r[ad] = Y.std(ad, o1=o1, cikti=d + ad + '.jpg', roi=True)
    return c, r


def geri_isi(c, isim=None):
    """isim: ciktinin okunacagi cift klasoru (test icin baska cift); donus her sahne icin geri cozulmus kucuk dizi."""
    d = OUT + (isim or c) + '/'
    olc = json.load(open(d + 'olcum.json'))
    return {ad: (geri_cam if ad in Y.CAM else geri_std)(Image.open(d + ad + '.jpg').convert('RGB'), ad, olc[ad]) for ad in Y.CAM + Y.STD}


def sha(p):
    return hashlib.sha256(open(p, 'rb').read()).hexdigest()


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--ciftler'); ap.add_argument('--paralel', type=int, default=2); ap.add_argument('--yalniz-cam', action='store_true')
    a = ap.parse_args()
    if a.yalniz_cam:                                   # katmanlar inerken cam tasarimlari (katmana bagli degil)
        with Pool(a.paralel) as p:
            for c, pay in p.imap_unordered(yalniz_cam_isi, ciftler()): print('cam', c, pay, flush=True)
        return
    t0 = time.time(); tum = ciftler(); assert len(tum) == 78 and PILOT in tum
    cl = a.ciftler.split(',') if a.ciftler else tum
    os.makedirs(OUT, exist_ok=True)
    rapor = dict(kosu_katman=KOSU, ornek=dict(isim1=I1, isim2=I2, mesaj=MESAJ), kapilar={}, ciftler={})
    # K1 kurulum (bilinen PASS + bilinen FAIL)
    pil = np.asarray(Image.open(O1_PILOT)); k1 = np.array_equal(np.asarray(o1_tasarim(PILOT)), pil)
    k1f = not np.array_equal(np.asarray(o1_tasarim('AQUARIUS_TAURUS')), pil)
    rapor['kapilar']['K1'] = dict(pilot_piksel_esit=k1, bilinen_fail_yakalandi=k1f)
    print('K1', k1, 'bilinen FAIL yakalandi', k1f, flush=True)
    if not (k1 and k1f): sys.exit('K1 FAIL')
    # tasarimlar (78; K3 icin hepsi gerekli)
    gerek = tum if not os.path.exists(OUT + 'tasarim_tamam.json') else [c for c in tum if not os.path.exists(OUT + c + '/tasarim_standee_1200x1800.png')]
    with Pool(a.paralel) as p:
        for c, pay in p.imap_unordered(tasarim_isi, gerek):
            rapor['ciftler'].setdefault(c, {})['K2_cam_kenar_payi'] = pay; print('tasarim', c, f'{time.time() - t0:.0f}s', flush=True)
    if os.path.exists(OUT + 'tasarim_tamam.json'):
        for c, v in json.load(open(OUT + 'tasarim_tamam.json')).items(): rapor['ciftler'].setdefault(c, {}).setdefault('K2_cam_kenar_payi', v)
    json.dump({c: rapor['ciftler'][c]['K2_cam_kenar_payi'] for c in tum}, open(OUT + 'tasarim_tamam.json', 'w'))
    # galeri gorselleri
    with Pool(a.paralel) as p:
        for c, r in p.imap_unordered(render_isi, cl):
            json.dump(r, open(OUT + c + '/olcum.json', 'w'), indent=1); print('galeri', c, f'{time.time() - t0:.0f}s', flush=True)
    # K4 geometri
    pilot_olc = json.load(open(D + 'pilot/dortgenler.json'))
    icerik_ref = json.load(open(K4_ICERIK_REF))['olcum']
    for c in cl:
        rapor['ciftler'].setdefault(c, {})['K4'] = k4_kontrol(json.load(open(OUT + c + '/olcum.json')), icerik_ref, pilot_olc, OUT + c + '/')
    # K3 kimlik
    bek_cam = {c: cam_beklenen(np.asarray(Image.open(OUT + c + '/tasarim_cam_1425x2250.png').convert('L')) < 128) for c in tum}
    bek_std = {c: std_beklenen(Image.open(OUT + c + '/tasarim_standee_1200x1800.png')) for c in tum}
    gec_cam = np.ones(KC[::-1], bool)
    def gec_std(ad):
        x0, y0, cw, ch = pilot_olc[ad]['tasarim_kirpma_px_1200x1800']; g = np.zeros(KS[::-1], bool)
        g[int(np.ceil(y0 / 5)) + 2:int((y0 + ch) / 5) - 2, int(np.ceil(x0 / 5)) + 2:int((x0 + cw) / 5) - 2] = True; return g
    def k3(c, geri):
        out = {}
        for ad, g in geri.items():
            en, sk = kimlik(g, bek_cam, gec_cam) if ad in Y.CAM else kimlik(g, bek_std, gec_std(ad))
            ikinci = max(v for kk, v in sk.items() if kk != c)
            out[ad] = dict(kendi=round(sk[c], 3), en_iyi=en, ikinci=round(ikinci, 3), sonuc='PASS' if en == c and sk[c] >= K3_MIN else 'FAIL')
        return out
    # bilinen FAIL: PILOT adina baska ciftin ciktisi (LEO_VIRGO) okunur
    if 'LEO_VIRGO' in cl and PILOT in cl:
        f = k3(PILOT, geri_isi(PILOT, isim='LEO_VIRGO'))
        rapor['kapilar']['K3_bilinen_fail'] = dict(yakalandi=all(v['sonuc'] == 'FAIL' for v in f.values()), ayrinti=f)
        print('K3 bilinen FAIL yakalandi:', rapor['kapilar']['K3_bilinen_fail']['yakalandi'], flush=True)
    for c in cl:
        rapor['ciftler'][c]['K3'] = k3(c, geri_isi(c))
    # sonuc
    for c in cl:
        v = rapor['ciftler'][c]
        v['sonuc'] = cift_sonuc(v)
        v['dosya'] = {f: sha(OUT + c + '/' + f) for f in sorted(os.listdir(OUT + c)) if f.endswith(('.jpg', '.png'))}
    kalan = [c for c in cl if rapor['ciftler'][c]['sonuc'] != 'PASS']
    k3d = [(x['kendi'], x['kendi'] - x['ikinci'], c, ad) for c in cl for ad, x in rapor['ciftler'][c]['K3'].items()]
    rapor['ozet'] = dict(cift=len(cl), PASS=len(cl) - len(kalan), FAIL=kalan, k3_en_dusuk_kendi=min(k3d)[:4] if k3d else None,
                         k3_en_kucuk_fark=min(k3d, key=lambda t: t[1]) if k3d else None, sure_s=round(time.time() - t0))
    json.dump(rapor, open(OUT + ('MANIFEST_test.json' if a.ciftler else 'MANIFEST.json'), 'w'), indent=1)
    print('SONUC', json.dumps(rapor['ozet']), flush=True)


if __name__ == '__main__':
    main()
