#!/usr/bin/env python3
"""camstd78_esdeger.py birim testleri (ag yok): esik alti/ustu, PASS/FAIL farki, eksik kapi, eksik referans, PSNR."""
import os, subprocess, sys, tempfile
import numpy as np, cv2
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import camstd78_esdeger as E  # noqa: E402

QC = ('FAIL b_ilk_son_kare {"esik": 2.157, "ilk": 2.23, "son": 2.136}\nPASS c_ihlal {"ihlal_en_buyuk": 0.0, "kare_sayisi": 149}\n'
      'PASS silinme_hayalet {"maske_px": 8299, "fark_R_B": 0.059, "sn": [0, 0.5]}\n'
      'PASS mesaj_isim {"b": {"en_buyuk": 24, "sicrama_ort": 0.083}}\n')


def t(ad, k):
    print(('OK  ' if k else 'FAIL'), ad); return k


def kapi(metin, **deg):
    for a, b in deg.items():
        metin = metin.replace(a, b)
    return metin


def video(yol, gurultu=0.0, kare=30):
    w = cv2.VideoWriter(yol, cv2.VideoWriter_fourcc(*'mp4v'), 30, (128, 128))
    rng = np.random.default_rng(1)
    for i in range(kare):
        f = np.full((128, 128, 3), 100 + i, np.uint8)
        if gurultu:
            f = np.clip(f.astype(np.float32) + rng.normal(0, gurultu, f.shape), 0, 255).astype(np.uint8)
        w.write(f)
    w.release()


def main():
    ok = True
    with tempfile.TemporaryDirectory() as d:
        def yaz(ad, m):
            p = os.path.join(d, ad); open(p, 'w').write(m); return p
        lq = yaz('l.txt', QC)
        ka = E.kapilar(lq)
        ok &= t('ayni qc tamam', E.kapi_karsilastir(ka, E.kapilar(lq))[0])
        ok &= t('b: mutlak degerler kayar ama asim farki 0,017 tamam (gercek 12 Ara olcumu)', E.kapi_karsilastir(ka, E.kapilar(yaz('a.txt', kapi(QC, **{'"esik": 2.157, "ilk": 2.23, "son": 2.136': '"esik": 2.041, "ilk": 2.097, "son": 1.979'}))))[0])
        ok &= t('b: asim farki 0,06 HAYIR', not E.kapi_karsilastir(ka, E.kapilar(yaz('b.txt', kapi(QC, **{'"ilk": 2.23': '"ilk": 2.29'}))))[0])
        ok &= t('mesaj_isim alt olcum kaymasi karar degismedikce tamam', E.kapi_karsilastir(ka, E.kapilar(yaz('m.txt', kapi(QC, **{'"sicrama_ort": 0.083': '"sicrama_ort": 0.236'}))))[0])
        ok &= t('mesaj_isim PASS/FAIL farki HAYIR', not E.kapi_karsilastir(ka, E.kapilar(yaz('m2.txt', kapi(QC, **{'PASS mesaj_isim': 'FAIL mesaj_isim'}))))[0])
        ok &= t('kodlayici-duyarsiz kapida 0,06 fark HAYIR (fark_R_B)', not E.kapi_karsilastir(ka, E.kapilar(yaz('d.txt', kapi(QC, **{'"fark_R_B": 0.059': '"fark_R_B": 0.2'}))))[0])
        ok &= t('sayac %0,2 icinde (8299 -> 8310) tamam', E.kapi_karsilastir(ka, E.kapilar(yaz('c.txt', kapi(QC, **{'8299': '8310'}))))[0])
        ok &= t('sayac %0,2 disinda (8299 -> 8400) HAYIR', not E.kapi_karsilastir(ka, E.kapilar(yaz('e.txt', kapi(QC, **{'8299': '8400'}))))[0])
        ok &= t('PASS/FAIL farki HAYIR', not E.kapi_karsilastir(ka, E.kapilar(yaz('f.txt', kapi(QC, **{'PASS c_ihlal': 'FAIL c_ihlal'}))))[0])
        ok &= t('eksik kapi HAYIR', not E.kapi_karsilastir(ka, E.kapilar(yaz('g.txt', kapi(QC, **{'PASS c_ihlal {"ihlal_en_buyuk": 0.0, "kare_sayisi": 149}\n': ''}))))[0])
        ok &= t('liste (sn) farki HAYIR', not E.kapi_karsilastir(ka, E.kapilar(yaz('h.txt', kapi(QC, **{'[0, 0.5]': '[0, 0.9]'}))))[0])
        ok &= t('b asim 0,073', abs(E.b_asim(ka) - 0.073) < 1e-9)
        # --- 12 Ara Merkez sinirlari: b durum cevirmesi kabul; sart iki tarafta asim <= 0,1 VE |fark| <= 0,05; silme_artik karar bazli ---
        def bq(durum, asim):
            return '%s b_ilk_son_kare {"taban_420": 1.8, "esik": 2.0, "ilk": %r, "son": 1.0}\n' % (durum, round(2.0 + asim, 4))
        def bk(a, b):
            return E.kapi_karsilastir(E.kapilar(yaz('x1.txt', bq('FAIL' if a > 0 else 'PASS', a))), E.kapilar(yaz('x2.txt', bq('FAIL' if b > 0 else 'PASS', b))))[0]
        ok &= t('b: durum cevirmesi (laptop FAIL +0,022 / actions PASS -0,011) tamam (gercek AKR pilot)', bk(0.022, -0.011))
        ok &= t('b: sinir asim 0,1 ve fark 0,05 (0,05 / 0,1) tamam', bk(0.05, 0.1))
        ok &= t('b: asim 0,1001 HAYIR (fark 0,0401)', not bk(0.06, 0.1001))
        ok &= t('b: laptop tarafi 0,1001 HAYIR', not bk(0.1001, 0.06))
        ok &= t('b: fark 0,0501 HAYIR', not bk(0.0, 0.0501))
        ok &= t('b: fark 0,05 tamam', bk(0.0, 0.05))
        ok &= t('b: durum ayni ama fark 0,06 HAYIR', not bk(-0.2, -0.14))
        E0 = (E.B_ASIM_KABUL, E.B_ASIM_FARK)
        E.B_ASIM_KABUL, E.B_ASIM_FARK = 1.0, 1.0
        ok &= t('mutasyon: esikler gevsetilince sinir testleri kirmizi olurdu (0,1001 gecer)', bk(0.06, 0.1001) and bk(0.0, 0.0501))
        E.B_ASIM_KABUL, E.B_ASIM_FARK = E0
        sa = lambda st, z: '%s silme_artik {"artik": 0, "zemin_max": %s, "esik": 15.0}\n' % (st, z)
        ok &= t('silme_artik: PASS/PASS deger farki 1 -> tamam (yalniz bilgi)', E.kapi_karsilastir(E.kapilar(yaz('s1.txt', sa('PASS', 7))), E.kapilar(yaz('s2.txt', sa('PASS', 8))))[0])
        ok &= t('silme_artik: PASS/FAIL farki HAYIR', not E.kapi_karsilastir(E.kapilar(yaz('s3.txt', sa('PASS', 7))), E.kapilar(yaz('s4.txt', sa('FAIL', 20))))[0])
        ok &= t('c_ihlal sikiligi korunur (deger farki 0,2 HAYIR)', not E.kapi_karsilastir(E.kapilar(yaz('c1.txt', 'PASS c_ihlal {"ihlal_en_buyuk": 0.0}\n')), E.kapilar(yaz('c2.txt', 'PASS c_ihlal {"ihlal_en_buyuk": 0.2}\n')))[0])
        # --- NaN / inf = HAYIR (Merkez 12 Ara takip) ---
        nq = lambda ad, js: E.kapilar(yaz('n_%s.txt' % abs(hash(js)), 'PASS %s %s' % (ad, js) + chr(10)))
        for ad, js, ad_ok in (('c_ihlal', '{"ihlal_en_buyuk": NaN}', 'c NaN'), ('c_ihlal', '{"ihlal_en_buyuk": Infinity}', 'c Infinity'),
                              ('c_ihlal', '{"ihlal_en_buyuk": -Infinity}', 'c -Infinity'), ('c_ihlal', '{"ihlal_en_buyuk": 1e999}', 'c 1e999'),
                              ('mesaj_isim', '{"b": {"en_buyuk": NaN}}', 'mesaj_isim NaN (karar bazli kapi)'), ('silme_artik', '{"zemin_max": NaN}', 'silme_artik NaN')):
            norm = {'c_ihlal': '{"ihlal_en_buyuk": 0.0}', 'mesaj_isim': '{"b": {"en_buyuk": 24}}', 'silme_artik': '{"zemin_max": 7}'}[ad]
            ok &= t('NaN/inf: %s -> HAYIR' % ad_ok, not E.kapi_karsilastir(nq(ad, norm), nq(ad, js))[0])
            ok &= t('NaN/inf: %s laptop tarafinda -> HAYIR' % ad_ok, not E.kapi_karsilastir(nq(ad, js), nq(ad, norm))[0])
        bn = lambda v: E.kapilar(yaz('bn.txt', 'FAIL b_ilk_son_kare {"esik": 2.0, "ilk": %s, "son": 1.0}' % v + chr(10)))
        ok &= t('NaN: b ilk NaN -> HAYIR', not E.kapi_karsilastir(bn('2.05'), bn('NaN'))[0])
        ok &= t('NaN: b esik inf (1e999) -> HAYIR', not E.kapi_karsilastir(bn('2.05'), E.kapilar(yaz('bi.txt', 'FAIL b_ilk_son_kare {"esik": 1e999, "ilk": 2.0, "son": 1.0}' + chr(10))))[0])
        ok &= t('NaN: normal degerler hala tamam (bilinen PASS)', E.kapi_karsilastir(nq('c_ihlal', '{"ihlal_en_buyuk": 0.0}'), nq('c_ihlal', '{"ihlal_en_buyuk": 0.0}'))[0])
        sakla = E._sonlu_degil
        E._sonlu_degil = lambda c: float('nan')
        ok &= t('mutasyon: NaN reddi kaldirilirsa karar bazli kapida NaN gecerdi (test bunu yakalar)', E.kapi_karsilastir(nq('mesaj_isim', '{"b": {"en_buyuk": 24}}'), nq('mesaj_isim', '{"b": {"en_buyuk": NaN}}'))[0])
        E._sonlu_degil = sakla
        v1, v2, v3 = (os.path.join(d, n) for n in ('v1.mp4', 'v2.mp4', 'v3.mp4'))
        video(v1); video(v2); video(v3, gurultu=25.0)
        run = lambda *a: subprocess.run([sys.executable, '-I', os.path.join(HERE, 'camstd78_esdeger.py')] + list(a), capture_output=True, text=True)
        r = run(v1, lq, v2, lq); ok &= t('ayni video + qc cikis 0 ESDEGER EVET', r.returncode == 0 and 'ESDEGER: EVET' in r.stdout)
        r = run(v1, lq, v3, lq); ok &= t('gurultulu video PSNR<40 cikis 1', r.returncode == 1 and 'ESDEGER: HAYIR' in r.stdout)
        r = run(v1, lq, v2, yaz('b2.txt', kapi(QC, **{'"ilk": 2.23': '"ilk": 2.29'}))); ok &= t('kapi esik ustu cikis 1', r.returncode == 1)
        r = run(v1, lq, os.path.join(d, 'yok.mp4'), lq); ok &= t('actions mp4 yok cikis 1', r.returncode == 1 and 'dosya yok' in r.stdout)
        r = run(os.path.join(d, 'ref_yok.mp4'), lq, v2, lq); ok &= t('referans yok cikis 1', r.returncode == 1)
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())
