"""PR104 kapi duzeltmesi olcumu: 12 burc (sahte 7200 = POSTER2000 3,6x LANCZOS) + gercek CANCER_LIBRA 7200. Temiz ve kusurlu cikti."""
import os, sys, gc, tempfile
import numpy as np, cv2
sys.path.insert(0, r'C:\Users\Serdar\astrolove-deneme\burc12_wt\scripts\burc12')
import kaynak_kes as K  # noqa
P2 = r'C:\Users\Serdar\astrolove-deneme\yeni_urun_plan\burc12_set\kaynak\poster2000'
SAHTE = r'C:\Users\Serdar\inc_tmp\pr104v2_deneme\p7'
GERCEK = r'C:\Users\Serdar\astrolove-deneme\yeni_urun_plan\burc12_set\_gercek7200\p7200'


def mut(L, bil):
    a = L[..., 3]; h, w = a.shape
    yield 'asil', L, bil
    m = L.copy(); m[10:-10, 10:-10, 3] = np.maximum(m[10:-10, 10:-10, 3], 127); yield 'ic_zemin_%50', m, bil
    m = L.copy(); m[h // 2 - 40:h // 2 + 40, w // 2 - 40:w // 2 + 40] = (215, 160, 45, 255); yield 'leke_80px', m, bil
    c = int(.08 * w); b2 = dict(bil, kutu_tam=[bil['kutu_tam'][0] + c] + bil['kutu_tam'][1:])
    yield 'soldan_%8', L[:, c:].copy(), b2
    m = L.copy(); m[..., 3] = cv2.erode(a, np.ones((7, 7), np.uint8)); yield 'asinma_3px', m, bil
    m = L.copy(); m[..., 3] = cv2.dilate(a, np.ones((7, 7), np.uint8)); yield 'kalinlasma_3px', m, bil


secim = sys.argv[1] if len(sys.argv) > 1 else 'sahte'
burclar = ['CANCER', 'LIBRA'] if secim == 'gercek' else list(K.ISARET)
with tempfile.TemporaryDirectory() as tmp:
    for burc in burclar:
        cift, taraf = K.ISARET[burc]
        p7 = os.path.join(GERCEK if secim == 'gercek' else SAHTE, f'{cift}_7200x10800.jpg'); p2 = os.path.join(P2, f'{cift}.jpg')
        L, k_rgb, bil = K.isaret_kes(p7, cift, taraf, tmp)
        ref, ref_rgb, rk = K.ref_isaret(p2, taraf)
        iou = K.iou_hizali(K.altin_rgb(k_rgb), K.altin_rgb(ref_rgb))
        print(burc, 'kutu7200k', bil['kutu_2000'], 'kutuP2000', rk, 'poster_iou %.4f' % iou, flush=True)
        for ad, m, b in mut(L, bil):
            k = K.kucult_pm(m, K.S)
            ck = K.altin(k) & (k[..., 3] > 242); cr = K.altin(ref) & (ref[..., 3] > 242)
            d = K.de2000(K.lab(k[..., :3][ck]), K.lab(ref[..., :3][cr])) if ck.sum() > 20 and cr.sum() > 20 else None
            yer = K.cikti_yeri(b, k_rgb, ref_rgb, rk)
            print('  %-15s katman=%.4f dE=%s kutuP2000=%.4f kutuK=%.4f kenar=%.2f pay=%d leke=%d yer=(%.1f,%.1f)' % (
                ad, K.iou_hizali(K.altin(k), K.altin(ref)), None if d is None else round(d, 2), K.kutu_fark(m, rk),
                K.kutu_fark(m, bil['kutu_2000']), K.kenar_alfa(m), K.altin_pay(m), K.fark_leke(k, yer, ref), *yer), flush=True)
        K._PR.clear(); gc.collect()
