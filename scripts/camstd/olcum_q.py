#!/usr/bin/env python3
"""Standee Q kapilarinin (standee_kisisel.dosya_kalitesi) esik olcumu ve bilinen PASS / FAIL kaniti.
12 temiz siparis yolu ornegi (farkli cift, isim uzunlugu 1-11 harf, mesaj 1-35 karakter, aksanli / Turkce / genis harf)
siparis_cam_std.kapilar -> standee_kisisel.uret ile uretilir, kaydedilir, dosyadan olculur; her ornege 10 gercekci bozulma
(standee_kisisel.BOZULMALAR) uygulanip yine dosyadan olculur.
Basari (cikis 0): 12/12 temiz ornek tum kapilardan gecer VE her bozulma her ornekte en az bir kapida yakalanir.

Kullanim:
  olcum_q.py --ciftler                                         (gereken katman klasorlerini yazar; agir modul yuklemez)
  olcum_q.py --motor M --katman-kok K --out OUT                (K/<CIFT>/ katmanlari; Actions 'olcum' modu)
  olcum_q.py --motor M --tek-katman standee_varlik --out OUT   (tum ornekler tek katmanla; CI testi, Drive yok)
"""
import argparse, json, os, sys

ORNEKLER = [('CANCER_LIBRA', 'Emily', 'James', 'It Began With a Kiss in the Rain'),
            ('AQUARIUS_ARIES', 'Al', 'Bo', 'Love'),
            ('GEMINI_VIRGO', 'Maximiliano', 'Alexandrina', 'Forever and Always, My Dearest Love'),
            ('LEO_LEO', 'Ana', 'Noah', None),   # None = ciftin tagline'i acikca yazilir (mesaj zorunlu; #123 2. tur ORTA-1: gorunmez mesaj artik FAIL); cizim eskisiyle ayni
            ('SCORPIO_TAURUS', 'Çağlayangül', 'şirin', 'Seni Seviyorum, Bir Ömür Boyu'),
            ('PISCES_SAGITTARIUS', 'WWWWWWWWWWW', 'MMMMMMMMMMM', 'Wherever You Go, I Will Follow You!'),
            ('CAPRICORN_LIBRA', "O'Neil", 'Mary-Ann', 'Two Hearts, One Home'),
            ('ARIES_CANCER', 'J.R.', 'Li', 'Est. 2019'),
            ('TAURUS_VIRGO', 'Sophia', 'Liam', 'Our Story Began Under the Stars'),
            ('AQUARIUS_AQUARIUS', 'Zoe', 'Elijah', 'i'),
            ('SAGITTARIUS_SCORPIO', 'Élodie', 'Bjørn', 'Toujours à toi, mon amour'),
            ('CANCER_LEO', 'IIIIIIIIIII', 'X', 'Always & Forever')]


# Cam uc durum ornekleri (cam mesaj siniri 32): en genis harfler, 11+11 harf, Turkce / aksan, tek harf mesaj. Hepsi C1-C4'ten gecmeli.
CAM_UCLAR = [('PISCES_SAGITTARIUS', 'WWWWWWWWWWW', 'MMMMMMMMMMM', 'Wherever You Go, I Will Follow!!'),
             ('GEMINI_VIRGO', 'Maximiliano', 'Alexandrina', 'Forever and Always, My Dear Love'),
             ('SCORPIO_TAURUS', 'Çağlayangül', 'şirin', 'Seni Seviyorum, Bir Ömür Boyu'),
             ('SAGITTARIUS_SCORPIO', 'Élodie', 'Bjørn', 'Toujours à toi, mon amour'),
             ('AQUARIUS_AQUARIUS', 'Zoe', 'Elijah', 'i'),
             ('CANCER_LIBRA', 'Emily', 'James', 'It Began With a Kiss in the Rain')]


def alanlar(c, i1, i2, m):
    import siparis_cam_std as S             # poster kutulari (Serdar 10 Ara, madde 43/44): etiket ilana ozel; sol = alfabetik ilk burcun ismi
    a, b = c.split('_')
    sol, sag = (i1, i2) if a <= b else (i2, i1)
    return dict(zip(S.kutu_etiketleri(*sorted((a, b))), (sol, sag, m)))


def alfabetik(c):
    return '_'.join(sorted(c.split('_')))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--ciftler', action='store_true'); ap.add_argument('--motor'); ap.add_argument('--katman-kok')
    ap.add_argument('--tek-katman'); ap.add_argument('--out')
    a = ap.parse_args()
    if a.ciftler:
        print('\n'.join(sorted({alfabetik(c) for c, *_ in ORNEKLER}))); return 0
    if not a.motor or not a.out or bool(a.katman_kok) == bool(a.tek_katman): ap.error('--motor, --out ve (--katman-kok | --tek-katman)')
    os.environ['MOTOR_KOK'] = a.motor
    here = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, here)
    import standee_kisisel as K, siparis_cam_std as S
    pilot = os.path.join(here, '..', '..', 'standee_varlik')
    M = K.Motor(a.motor); Yz = K.Yuzey(a.motor); os.makedirs(a.out, exist_ok=True)
    sonuc = {}
    for n, (c, i1, i2, m) in enumerate(ORNEKLER, 1):
        if m is None:
            m = S.varsayilan_mesaj(*sorted(c.split('_')))
        r = S.kapilar('standee', c, alanlar(c, i1, i2, m)); kc = r['burc1'] + '_' + r['burc2']
        kat = a.tek_katman or os.path.join(a.katman_kok, kc)
        ad = f'{n:02d}_{kc}'; y = os.path.join(a.out, ad + '.png')
        im, olc = K.uret(M, Yz, kat, pilot, r['isim1'], r['isim2'], r['mesaj']); im.save(y, dpi=(K.DPI, K.DPI))
        kap, q = K.dosya_kalitesi(y, M, kat, r['isim1'], r['isim2'], r['mesaj'], Yz.de00)
        AL = K.oge_alfalari(M, r['isim1'], r['isim2'], r['mesaj']); boz = {}
        for tur in K.BOZULMALAR:
            yb = os.path.join(a.out, f'_b_{tur}.png'); K.bozuk_kaydet(y, yb, AL, tur)
            kb, qb = K.dosya_kalitesi(yb, M, kat, r['isim1'], r['isim2'], r['mesaj'], Yz.de00, AL=AL); os.remove(yb)
            boz[tur] = dict(yakalandi=not all(kb.values()), dusen=sorted(k for k, v in kb.items() if not v), olcum=qb)
        sonuc[ad] = dict(isim_harf=[len(r['isim1']), len(r['isim2'])], mesaj_karakter=len(r['mesaj']), isim_olc=olc['isim_olc'],
                         mesaj_punto=olc['mesaj_punto'], temiz_pass=all(kap.values()), temiz_dusen=sorted(k for k, v in kap.items() if not v),
                         temiz=q, bozulma=boz)
        print(ad, 'temiz', 'PASS' if all(kap.values()) else 'FAIL', 'yakalanmayan', [t for t, v in boz.items() if not v['yakalandi']], flush=True)
    # ozet: her olcu icin temiz ve her bozulma min / max
    def deg(o, q): return [v[q] for e, v in o.items() if e != 'havuz' and v.get(q) is not None]
    ozet = {}
    for q in ['Q1_dE', 'Q2_kenar', 'Q3_doku', 'Q4_blok', 'Q4_blok_eski']:
        t = [x for s in sonuc.values() for x in deg(s['temiz'], q)]; ozet[q] = {'temiz': [min(t), max(t)]}
        for tur in K.BOZULMALAR:
            b = [x for s in sonuc.values() for x in deg(s['bozulma'][tur]['olcum'], q)]; ozet[q][tur] = [min(b), max(b)]
    ozet['Q3_havuz'] = {'temiz': [min(s['temiz']['havuz']['Q3_doku'] for s in sonuc.values()), max(s['temiz']['havuz']['Q3_doku'] for s in sonuc.values())]}
    for tur in K.BOZULMALAR:
        v = [s['bozulma'][tur]['olcum']['havuz']['Q3_doku'] for s in sonuc.values()]; ozet['Q3_havuz'][tur] = [min(v), max(v)]
    temiz = sum(s['temiz_pass'] for s in sonuc.values())
    tespit = {t: sum(s['bozulma'][t]['yakalandi'] for s in sonuc.values()) for t in K.BOZULMALAR}
    # cam uc durumlar (tam siparis yolu: calistir -> CAM_ + ONIZLEME_ + C1-C4)
    cam = {}; cd = os.path.join(a.out, 'cam'); os.makedirs(cd, exist_ok=True)
    for n, (c, i1, i2, m) in enumerate(CAM_UCLAR, 1):
        rc_ = f'900000010{n}'; od = os.path.join(cd, f'{n:02d}_{alfabetik(c)}')
        try:
            kod, rr = S.calistir(dict(receipt=rc_, urun='cam', ilan_cift=c, alanlar=alanlar(c, i1, i2, m)), od, rc_)
            cam[os.path.basename(od)] = dict(sonuc='PASS' if kod == 0 else f'KOD {kod}', isim_olcek=rr['isim_olcek'], mesaj_punto=rr['mesaj_punto'],
                                             isim_buyuk_harf_mm=rr['isim_buyuk_harf_mm'], kenar_pay_px=rr['kenar_pay_px'])
        except S.Kapi as e:
            cam[os.path.basename(od)] = dict(sonuc='FAIL', neden=str(e))
        print('cam', os.path.basename(od), cam[os.path.basename(od)]['sonuc'], flush=True)
    from PIL import features
    rap = dict(cam_uclar=cam, ornek=len(sonuc), temiz_pass=temiz, tespit=tespit, esik=K.Q_ESIK, ozet=ozet, ornekler=sonuc,
               ortam=dict(raqm=features.version('raqm'), freetype=features.version('freetype2')), katman='tek' if a.tek_katman else 'cift')
    json.dump(rap, open(os.path.join(a.out, 'OLCUM_Q.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    tamam = temiz == len(sonuc) and all(v == len(sonuc) for v in tespit.values()) and all(v['sonuc'] == 'PASS' for v in cam.values())
    print('SONUC', 'PASS' if tamam else 'FAIL', f'temiz {temiz}/{len(sonuc)}', json.dumps(tespit))
    for q, v in ozet.items(): print(q, json.dumps(v))
    return 0 if tamam else 1


if __name__ == '__main__':
    sys.exit(main())
