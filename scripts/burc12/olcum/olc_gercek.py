"""burc12 kapi olcumu, GERCEK 7200 + POSTER2000 (12 burc), temiz cikti ve gercekci kusurlar (inceleme v2 ORTA-1, v3 ORTA-1/DUSUK-3).
Yalniz Actions'ta (burc12-pr-deneme.yml; laptopta kosulmaz). Log'a yalniz sayi. Esik dayanagi kaynak_kes.py ESIK satirlarinda.
Kusurlar (kesitten SONRA, cikti katmanina): ic %50 zemin (dis 10 px haric), ortaya 80 px leke, soldan %8 kirpik (kesit kutusu ile),
3 px asinma / kalinlasma, isaret ALANININ (alfa > 127) %10 / %25 / %40'i (ustten satir satir) renk degisimi (yesil 150,200,40 ve koyu
kahve 110,70,20; alfa ayni; ilk olcum 48407434856 'ust %X satir' kullandi, satir ust paya dusunce kusur isarete degmiyordu),
icte alfa 30 sis. Her satir: 7 kapi olcusu + renk_fark dagilimi (dE > 5 / 8 / 10 / 15 orani, p50 / p95 / p99).
Kosular: 48407434856 (satir bazli renk), 48409708913 (alan bazli renk, ESIK_RENK 0,03), sonraki (0,02); tablolar olc_gercek_<kosu>.md.
Kullanim: python olc_gercek.py --p7200 DIR --p2000 DIR"""
import argparse, gc, os, sys, tempfile
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import kaynak_kes as K  # noqa: E402


def alan_satir(a, yuzde):
    """ustten kac satir isaret alaninin (alfa > 127) yuzde'sini kapsar"""
    c = np.cumsum((a > 127).sum(1)); return int(np.searchsorted(c, c[-1] * yuzde / 100) + 1)


def kusurlar(L, bil):
    a = L[..., 3]; h, w = a.shape
    yield 'temiz', L, bil
    m = L.copy(); m[10:-10, 10:-10, 3] = np.maximum(m[10:-10, 10:-10, 3], 127); yield 'ic_zemin_50', m, bil
    m = L.copy(); m[h // 2 - 40:h // 2 + 40, w // 2 - 40:w // 2 + 40] = (215, 160, 45, 255); yield 'leke_80px', m, bil
    c = int(.08 * w); yield 'kirpik_sol_8', L[:, c:].copy(), dict(bil, kutu_tam=[bil['kutu_tam'][0] + c] + bil['kutu_tam'][1:])
    m = L.copy(); m[..., 3] = cv2.erode(a, np.ones((7, 7), np.uint8)); yield 'asinma_3px', m, bil
    m = L.copy(); m[..., 3] = cv2.dilate(a, np.ones((7, 7), np.uint8)); yield 'kalinlasma_3px', m, bil
    for ad, renk in (('yesil', (150, 200, 40)), ('kahve', (110, 70, 20))):
        for yuzde in (10, 25, 40):
            m = L.copy(); m[:alan_satir(a, yuzde), :, :3] = renk; yield f'renk_{ad}_alan{yuzde}', m, bil
    m = L.copy(); m[10:-10, 10:-10, 3] = np.maximum(m[10:-10, 10:-10, 3], 30); yield 'sis_alfa30', m, bil


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--p7200', required=True); ap.add_argument('--p2000', required=True)
    a = ap.parse_args()
    print('| burc | kusur | katman | dE med | kutu | kenar | pay | leke | renk n | dE>5 | dE>8 | dE>10 | dE>15 | p50 | p95 | p99 | DUSEN (8 kapi) |')
    print('|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|')
    with tempfile.TemporaryDirectory() as tmp:
        for burc, (cift, taraf) in K.ISARET.items():
            L, k_rgb, bil = K.isaret_kes(os.path.join(a.p7200, f'{cift}_7200x10800.jpg'), cift, taraf, tmp)
            ref, ref_rgb, rk = K.ref_isaret(os.path.join(a.p2000, f'{cift}.jpg'), taraf)
            iou = K.iou_hizali(K.altin_rgb(k_rgb), K.altin_rgb(ref_rgb))
            for ad, m, b in kusurlar(L, bil):
                k = K.kucult_pm(m, K.S)
                ck = K.altin(k) & (k[..., 3] > 242); cr = K.altin(ref) & (ref[..., 3] > 242)
                d = K.de2000(K.lab(k[..., :3][ck]), K.lab(ref[..., :3][cr])) if ck.sum() > 20 and cr.sum() > 20 else None
                yer = K.cikti_yeri(b, k_rgb, ref_rgb, rk)
                o = dict(iou=iou, iou_katman=K.iou_hizali(K.altin(k), K.altin(ref)), dE2000=d, kutu_fark=K.kutu_fark(m, rk),
                         kenar_alfa=K.kenar_alfa(m), altin_pay=K.altin_pay(m), fazla_leke=K.fark_leke(k, yer, ref),
                         renk_oran=K.renk_oran(k, yer, ref))
                kp = K.kapilar(o)
                rf = K.renk_fark(k, yer, ref)
                if rf is None:
                    rs = '| - ' * 8
                else:
                    rs = f"| {len(rf)} | " + ' | '.join(f'{(rf > t).mean():.4f}' for t in (5, 8, 10, 15)) + ' | ' + \
                         ' | '.join(f'{np.percentile(rf, q):.2f}' for q in (50, 95, 99)) + ' '
                print(f"| {burc} | {ad} | {o['iou_katman']:.4f} | {'-' if d is None else round(d, 2)} | {o['kutu_fark']:.4f} | "
                      f"{o['kenar_alfa']:.3f} | {o['altin_pay']} | {o['fazla_leke']} {rs}| {','.join(x for x, v in kp.items() if not v) or '-'} |",
                      flush=True)
            K._PR.clear(); gc.collect()


if __name__ == '__main__':
    main()
