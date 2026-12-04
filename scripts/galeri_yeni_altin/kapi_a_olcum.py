"""KAPI A OLCUMU (Serdar 4 Ara 2026 "hazirla"; KARARLAR_20261204_173 ve _177). galeri-yeni-altin.yml mod=tani, ciftler=TUM78.
YALNIZ OLCUM: kapi, esik ve siparis kodu DEGISMEZ; poster hicbir yere yazilmaz; girdi sentetik (isim = burc adlari, mesaj sabit).
Alt komutlar (yalniz stdlib; runner sistem python3):
  plan   --pod78 data/pod/pod78_ids.csv          -> tani matrisi JSON (78 cift x hd 1 / 0 = 156; ilk 6 kalibrasyon)
  gorsel --kapi KAPI_<ad>.json --hd 1|0          -> "1" yalniz hd=1 ve kapi a FAIL (isi haritasi + GOZ, yalniz Drive), yoksa "0"
  ozet   --plan-json '<json>' --dizin D --csv OZET.csv -> her plan ogesi icin bir satir (eksik = "yok"); tum satirlar stdout'a;
         dizinde KUSUR_<ad>.json varsa (Kapi-A-3A kusur denemesi) KUSUR_OZET.csv (D icinde) + log'a
4 Ara Kapi-A-3A (KARARLAR_20261204_186 / _187): hd=1'de kapi a artik kodlama ONCESI PNG'den olculur (siparis_kapi + kapi_a.py). Yeni sutunlar:
  kaynak / sebep (png; PNG yok ya da boyut yanlis), a_png_PASS, kod_karo_max, kod_ana_p999, kod_p999, kod_kume_px, kod_PASS (kodlayici kontrolu, v2
  KARARLAR_20261204_216), bilgi_kod_ort_R/G/B (tum goruntu isaretli kanal ortalamasi; PASS'e girmez),
  jpeg_* (jpeg_a: ana kopya JPEG uzerinden bugunku kapi a, bilgi), kapi_a_sure_sn. hd=0 satirlarinda bu sutunlar "yok".
  tani_fark YENI ANLAMI: hd=1'de tani_ana_ort (noname_tani, ana kopya JPEG) - ana_ort (kapi a, PNG) = titresim + kodlamanin zemine ekledigi
  pay (+ ayrisim farki); hd=0'da eskisi gibi. tani_fark_jpeg = tani_ana_ort - jpeg_ana_ort (eski tani_fark anlami; ~0, en cok 0.0008).
"""
import argparse, csv, json, os, sys

KALIBRASYON = ('LEO_LEO', 'CANCER_LEO', 'ARIES_ARIES')      # Drive gece raporu RAPOR_HAT_TAMAMLAMA_20261204 (depoda yok): hd=1 ana_ort 0.514 / 0.476 / 0.482
# kapi a alanlari siparis_kapi.py ile ayni adlar. sembol / kenar / zemin ve tani_ana_ort noname_tani.py'den: ana kutu once kesilip bulaniklastirilir,
# kapi once bulaniklastirip keser (kutu kenarinda fark) -> tani_fark = tani_ana_ort - ana_ort; ayrisim yaklasiktir (inceleme bulgu 4)
SUTUN = ['cift', 'hd', 'durum', 'ana_ort', 'ana_p999', 'dis_ort', 'dis_p999', 'kume_px', 'kume_esik', 'a_PASS', 'kalinlik', 'ham_ana_ort', 'ham_dis_ort',
         'sembol_db', 'sembol_pay_yuzde', 'kenar_db', 'kenar_pay_yuzde', 'zemin_db', 'zemin_pay_yuzde',
         'sembol_oran', 'kenar_oran', 'zemin_oran', 'sembol_kenar_db', 'tani_ana_ort', 'tani_fark',
         'kaynak', 'sebep', 'a_png_PASS', 'kod_karo_max', 'kod_ana_p999', 'kod_p999', 'kod_kume_px', 'kod_PASS',
         'jpeg_ana_ort', 'jpeg_ana_p999', 'jpeg_dis_ort', 'jpeg_dis_p999', 'jpeg_kume_px', 'jpeg_a_PASS', 'tani_fark_jpeg', 'kapi_a_sure_sn',
         'bilgi_kod_ort_R', 'bilgi_kod_ort_G', 'bilgi_kod_ort_B']   # bilgi_*: PASS'e GIRMEZ (v2: eski (i) olcutu, KARARLAR_20261204_216)
PF = {True: 'PASS', False: 'FAIL'}
KUSUR_SUTUN = ['cift', 'kusur', 'beklenen', 'eski_ana_ort', 'eski', 'yeni_ana_ort', 'yeni_kapi_a', 'kod_karo_max', 'kod_ana_p999', 'kod_p999',
               'kod_kume_px', 'kume_esik', 'eski_kume_px', 'yeni_kume_px', 'kod', 'yeni',
               'bilgi_kod_ort_R', 'bilgi_kod_ort_G', 'bilgi_kod_ort_B']


def tum78(pod78):
    tum = [r['cift'] for r in csv.DictReader(open(pod78, encoding='utf-8'))]
    if len(tum) != 78 or len(set(tum)) != 78:
        raise SystemExit(f'pod78_ids: {len(tum)} cift')
    return tum


def plan(tum):
    eksik = [c for c in KALIBRASYON if c not in tum]
    if eksik:
        raise SystemExit(f'kalibrasyon cifti pod78 listesinde yok: {eksik}')
    sira = list(KALIBRASYON) + [c for c in tum if c not in KALIBRASYON]
    v = []
    for c in sira:
        b1, b2 = c.split('_')
        for hd in ('1', '0'):
            v.append(dict(ad=f'{c}_HD{hd}', cift=c, i1=b1, i2=b2, hd=hd))
    if len(v) != 156 or len({x['ad'] for x in v}) != 156:
        raise SystemExit(f'plan {len(v)} oge (beklenen 156)')
    return v


def _oku(yol):
    try:
        with open(yol, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, ValueError):
        return None


def gorsel(kapi, hd):
    a = (_oku(kapi) or {}).get('a')
    return '1' if hd == '1' and isinstance(a, dict) and a.get('PASS') is False else '0'


def satir(o, dizin):
    k = (_oku(os.path.join(dizin, f"KAPI_{o['ad']}.json")) or {}).get('a')
    t = _oku(os.path.join(dizin, f"TANI_{o['ad']}.json"))
    r = {s: 'yok' for s in SUTUN}
    r.update(cift=o['cift'], hd=o['hd'])
    if isinstance(k, dict):
        for s in ('ana_ort', 'ana_p999', 'dis_ort', 'dis_p999', 'kume_px', 'kume_esik', 'kalinlik', 'ham_ana_ort', 'ham_dis_ort'):
            r[s] = k.get(s, 'yok')
        r['a_PASS'] = {True: 'PASS', False: 'FAIL'}.get(k.get('PASS'), 'yok')
        for s in ('kaynak', 'sebep', 'kod_karo_max', 'kod_ana_p999', 'kod_p999', 'kod_kume_px', 'bilgi_kod_ort_R', 'bilgi_kod_ort_G', 'bilgi_kod_ort_B'):
            r[s] = k.get(s, 'yok')
        r['a_png_PASS'] = PF.get(k.get('a_png_PASS'), 'yok'); r['kod_PASS'] = PF.get(k.get('kod_PASS'), 'yok')
        j = k.get('jpeg_a')
        if isinstance(j, dict):
            for s in ('ana_ort', 'ana_p999', 'dis_ort', 'dis_p999', 'kume_px'):
                r[f'jpeg_{s}'] = j.get(s, 'yok')
            r['jpeg_a_PASS'] = PF.get(j.get('PASS'), 'yok')
        if isinstance(k.get('sure_sn'), dict):
            r['kapi_a_sure_sn'] = k['sure_sn'].get('toplam', 'yok')
    if isinstance(t, dict) and isinstance(t.get('bolge'), dict):
        b = t['bolge']
        for ad in ('sembol', 'kenar', 'zemin'):
            x = b.get(ad) or {}
            r[f'{ad}_db'] = x.get('db_ort') if x.get('db_ort') is not None else 'yok'
            r[f'{ad}_pay_yuzde'] = round(100 * x['toplam_pay'], 2) if x.get('toplam_pay') is not None else 'yok'
            r[f'{ad}_oran'] = x.get('piksel_orani') if x.get('piksel_orani') is not None else 'yok'
        try:                    # zemin disi (sembol + kenar) piksel agirlikli db ortalamasi (secenek 1 bilgisi; kapi DEGISMEZ)
            ws, wk = float(b['sembol']['piksel_orani']), float(b['kenar']['piksel_orani'])
            r['sembol_kenar_db'] = round((float(b['sembol']['db_ort']) * ws + float(b['kenar']['db_ort']) * wk) / (ws + wk), 4)
        except (KeyError, TypeError, ValueError, ZeroDivisionError):
            pass
        r['tani_ana_ort'] = t.get('ana_ort', 'yok')
        try:
            r['tani_fark'] = round(float(r['tani_ana_ort']) - float(r['ana_ort']), 4)
        except (TypeError, ValueError):
            pass
        try:
            r['tani_fark_jpeg'] = round(float(r['tani_ana_ort']) - float(r['jpeg_ana_ort']), 4)
        except (TypeError, ValueError):
            pass
    r['durum'] = 'tam' if isinstance(k, dict) and isinstance(t, dict) else ('yok' if k is None and t is None else 'kismi')
    return r


def kusur_ozet(dizin, csv_yol):
    """KUSUR_<ad>.json (kapi_a_kusur.py) -> kusur x cift satirlari; dosya yoksa 0 doner, CSV yazilmaz."""
    S = []
    for ad in sorted(os.listdir(dizin)) if os.path.isdir(dizin) else []:
        if not (ad.startswith('KUSUR_') and ad.endswith('.json')):
            continue
        k = _oku(os.path.join(dizin, ad)) or {}
        for ku, v in (k.get('kusurlar') or {}).items():
            e, y = v.get('eski') or {}, v.get('yeni') or {}
            S.append(dict(cift=k.get('cift', ad[6:-5]), kusur=ku, beklenen=json.dumps(v.get('beklenen'), sort_keys=True, separators=(',', ':')),
                          eski_ana_ort=e.get('ana_ort', 'yok'), eski=PF.get(e.get('PASS'), 'yok'), yeni_ana_ort=y.get('ana_ort', 'yok'),
                          yeni_kapi_a=PF.get(y.get('a_png_PASS'), 'yok'), kod_karo_max=y.get('kod_karo_max', 'yok'),
                          kod_ana_p999=y.get('kod_ana_p999', 'yok'), kod_p999=y.get('kod_p999', 'yok'), kod_kume_px=y.get('kod_kume_px', 'yok'),
                          kume_esik=y.get('kume_esik', 'yok'), eski_kume_px=e.get('kume_px', 'yok'), yeni_kume_px=y.get('kume_px', 'yok'),
                          kod=PF.get(y.get('kod_PASS'), 'yok'), yeni=PF.get(y.get('PASS'), 'yok'),
                          bilgi_kod_ort_R=y.get('bilgi_kod_ort_R', 'yok'), bilgi_kod_ort_G=y.get('bilgi_kod_ort_G', 'yok'),
                          bilgi_kod_ort_B=y.get('bilgi_kod_ort_B', 'yok')))
    if not S:
        return 0
    with open(csv_yol, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=KUSUR_SUTUN); w.writeheader(); w.writerows(S)
    print(f'KUSUR_SAY {len(S)} satir')
    print('KUSUR_CSV_BAS')
    print(open(csv_yol, encoding='utf-8').read().rstrip('\n'))
    print('KUSUR_CSV_SON')
    return len(S)


def ozet(plan_v, dizin, csv_yol):
    S = [satir(o, dizin) for o in plan_v]
    with open(csv_yol, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=SUTUN); w.writeheader(); w.writerows(S)
    tam = sum(1 for r in S if r['durum'] == 'tam')
    print(f'OZET_SAY tam {tam} / {len(S)}' + ('' if tam == len(S) else f' (olcum eksik, {tam}/{len(S)})'))
    print('OZET_CSV_BAS')
    print(open(csv_yol, encoding='utf-8').read().rstrip('\n'))
    print('OZET_CSV_SON')
    kusur_ozet(dizin, os.path.join(os.path.dirname(csv_yol) or '.', 'KUSUR_OZET.csv'))
    return tam


def main(argv=None):
    ap = argparse.ArgumentParser(); alt = ap.add_subparsers(dest='k', required=True)
    p = alt.add_parser('plan'); p.add_argument('--pod78', required=True)
    g = alt.add_parser('gorsel'); g.add_argument('--kapi', required=True); g.add_argument('--hd', required=True, choices=('0', '1'))
    o = alt.add_parser('ozet'); o.add_argument('--plan-json', required=True); o.add_argument('--dizin', required=True); o.add_argument('--csv', required=True)
    a = ap.parse_args(argv)
    if a.k == 'plan':
        print(json.dumps(plan(tum78(a.pod78)), separators=(',', ':')))
    elif a.k == 'gorsel':
        print(gorsel(a.kapi, a.hd))
    else:
        v = json.loads(a.plan_json)
        if not isinstance(v, list) or len(v) != 156:
            raise SystemExit(f'plan-json {len(v) if isinstance(v, list) else type(v).__name__} oge (beklenen 156)')
        ozet(v, a.dizin, a.csv)
    return 0


if __name__ == '__main__':
    sys.exit(main())
