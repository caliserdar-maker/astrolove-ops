import os, sys, gc, tempfile
import numpy as np, cv2
sys.path.insert(0, r'C:\Users\Serdar\astrolove-deneme\burc12_wt\scripts\burc12')
import kaynak_kes as K
P2 = r'C:\Users\Serdar\astrolove-deneme\yeni_urun_plan\burc12_set\kaynak\poster2000'
SA = r'C:\Users\Serdar\inc_tmp\pr104v2_deneme\p7'
GE = r'C:\Users\Serdar\astrolove-deneme\yeni_urun_plan\burc12_set\_gercek7200\p7200'
def var(k, yer, ref):
    out = {}
    for esik in (32, 48, 64):
        for ac in (0, 2, 3):
            K.FARK_ALFA = esik
            orj = cv2.morphologyEx
            if ac == 0: cv2.morphologyEx = lambda m, *a, **kw: m
            elif ac == 2: cv2.morphologyEx = lambda m, op, ker, _o=orj: _o(m, op, np.ones((2, 2), np.uint8))
            try: out[f'{esik}/{ac}'] = K.fark_leke(k, yer, ref)
            finally: cv2.morphologyEx = orj
    return out
isler = [(b, SA) for b in K.ISARET] + [('CANCER', GE), ('LIBRA', GE)]
with tempfile.TemporaryDirectory() as tmp:
    for burc, kay in isler:
        cift, taraf = K.ISARET[burc]
        L, k_rgb, bil = K.isaret_kes(os.path.join(kay, f'{cift}_7200x10800.jpg'), cift, taraf, tmp)
        ref, ref_rgb, rk = K.ref_isaret(os.path.join(P2, f'{cift}.jpg'), taraf)
        yer = K.cikti_yeri(bil, k_rgb, ref_rgb, rk)
        h, w = L.shape[:2]
        m = L.copy(); m[h // 2 - 40:h // 2 + 40, w // 2 - 40:w // 2 + 40] = (215, 160, 45, 255)
        etiket = burc + ('_GERCEK' if kay == GE else '')
        print(etiket, 'asil', var(K.kucult_pm(L, K.S), yer, ref), flush=True)
        print(etiket, 'leke', var(K.kucult_pm(m, K.S), yer, ref), flush=True)
        K._PR.clear(); gc.collect()
