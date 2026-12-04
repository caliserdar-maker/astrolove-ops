"""KAPI A OLCUMU (Serdar 4 Ara 2026 "hazirla"; KARARLAR_20261204_173 ve _177). galeri-yeni-altin.yml mod=tani, ciftler=TUM78.
YALNIZ OLCUM: kapi, esik ve siparis kodu DEGISMEZ; poster hicbir yere yazilmaz; girdi sentetik (isim = burc adlari, mesaj sabit).
Alt komutlar (yalniz stdlib; runner sistem python3):
  plan   --pod78 data/pod/pod78_ids.csv          -> tani matrisi JSON (78 cift x hd 1 / 0 = 156; ilk 6 kalibrasyon)
  gorsel --kapi KAPI_<ad>.json --hd 1|0          -> "1" yalniz hd=1 ve kapi a FAIL (isi haritasi + GOZ, yalniz Drive), yoksa "0"
  ozet   --plan-json '<json>' --dizin D --csv OZET.csv -> her plan ogesi icin bir satir (eksik = "yok"); tum satirlar stdout'a
"""
import argparse, csv, json, os, sys

KALIBRASYON = ('LEO_LEO', 'CANCER_LEO', 'ARIES_ARIES')      # RAPOR_HAT_TAMAMLAMA_20261204: hd=1 ana_ort 0.514 / 0.476 / 0.482
SUTUN = ['cift', 'hd', 'durum', 'ana_ort', 'ana_p999', 'dis_ort', 'dis_p999', 'kume_px', 'kume_esik', 'a_PASS',
         'sembol_db', 'sembol_pay_yuzde', 'kenar_db', 'kenar_pay_yuzde', 'zemin_db', 'zemin_pay_yuzde',
         'sembol_oran', 'kenar_oran', 'zemin_oran', 'sembol_kenar_db', 'tani_ana_ort']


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
        for s in ('ana_ort', 'ana_p999', 'dis_ort', 'dis_p999', 'kume_px', 'kume_esik'):
            r[s] = k.get(s, 'yok')
        r['a_PASS'] = {True: 'PASS', False: 'FAIL'}.get(k.get('PASS'), 'yok')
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
    r['durum'] = 'tam' if isinstance(k, dict) and isinstance(t, dict) else ('yok' if k is None and t is None else 'kismi')
    return r


def ozet(plan_v, dizin, csv_yol):
    S = [satir(o, dizin) for o in plan_v]
    with open(csv_yol, 'w', newline='', encoding='utf-8') as f:
        w = csv.DictWriter(f, fieldnames=SUTUN); w.writeheader(); w.writerows(S)
    tam = sum(1 for r in S if r['durum'] == 'tam')
    print(f'OZET_SAY tam {tam} / {len(S)}' + ('' if tam == len(S) else f' (olcum eksik, {tam}/{len(S)})'))
    print('OZET_CSV_BAS')
    print(open(csv_yol, encoding='utf-8').read().rstrip('\n'))
    print('OZET_CSV_SON')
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
