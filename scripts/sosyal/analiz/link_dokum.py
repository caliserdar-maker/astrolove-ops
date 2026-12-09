#!/usr/bin/env python3
"""SALT OKUMA (Metricool yalniz GET): tum zamanlayici gonderilerinin ag / tarih / durum / Etsy linki dokumu (9 Ara 2026,
satilmayan urune giden link taramasi). stdout'a gonderi basina bir 'SATIR|' (JSON; sir, token, medya imzasi yok).
Kullanim: link_dokum.py TOKEN.json OUT   (OUT/ids.txt: benzersiz Etsy ilan kimlikleri)"""
import json
import os
import re
import sys
from datetime import datetime, timedelta

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
import metricool_yedek as my  # noqa: E402

ILAN = re.compile(r'etsy\.com/(?:[a-z]{2}(?:-[a-z]{2})?/)?listing/(\d+)', re.I)
URL = re.compile(r'(?:https?://)?[\w.-]*(?:etsy\.com|etsy\.me|pinterest\.com|astroloveart\.com)[^\s"\\\]\)]*', re.I)


def main():
    tok = json.load(open(sys.argv[1]))
    out = sys.argv[2]
    os.makedirs(out, exist_ok=True)
    t, son, gon = datetime(2026, 8, 1), datetime(2027, 2, 1), {}

    def oku(a, b):
        r = my.get(tok, f'{a:%Y-%m-%dT%H:%M:%S}', f'{b:%Y-%m-%dT%H:%M:%S}')
        if len(r) >= 50 and (b - a) > timedelta(hours=1):
            m = a + (b - a) / 2
            m = m.replace(microsecond=0)
            return oku(a, m) + oku(m, b)
        if len(r) >= 50:
            print(f'UYARI|kirpilma suphesi {a} {len(r)}')
        return r
    while t < son:
        e = min(t + timedelta(days=5), son)
        for p in oku(t, e):
            gon[my.anahtar(p)] = p
        t = e
    ids, alanlar = set(), set()
    for p in sorted(gon.values(), key=lambda x: ((x.get('publicationDate') or {}).get('dateTime') or '')):
        alanlar |= set(p.keys())
        ham = json.dumps(p, ensure_ascii=False)
        lid = sorted(set(ILAN.findall(ham)))
        ids |= set(lid)
        pin = p.get('pinterestData') or {}
        medya = []
        for m in (p.get('media') or []):
            u = m if isinstance(m, str) else (m.get('url') or '')
            medya.append(u.split('?')[0].rsplit('/', 1)[-1][-60:])
        urls = sorted({u.split('?')[0].rstrip('.,') for u in URL.findall(ham)})
        for pr in (p.get('providers') or [{}]):
            print('SATIR|' + json.dumps({
                'id': p.get('id'), 'uuid': p.get('uuid'), 'ag': pr.get('network'), 'durum': pr.get('status'), 'draft': p.get('draft'),
                'tarih': (p.get('publicationDate') or {}).get('dateTime'), 'kamu_url': (pr.get('publicUrl') or '').split('?')[0],
                'ag_id': pr.get('id'), 'pin_link': (pin.get('pinLink') or '') if (pr.get('network') or '').lower() == 'pinterest' else '',
                'ilan': lid, 'urls': [u for u in urls if 'pinterest.com' not in u][:6], 'medya': medya[:10],
                'metin': ' '.join(((pin.get('pinTitle') or '') + ' || ' + (p.get('text') or '')).split())[:400]}, ensure_ascii=False))
    open(os.path.join(out, 'ids.txt'), 'w').write('\n'.join(sorted(ids)))
    print(f'OZET|gonderi {len(gon)} | ilan {len(ids)} | istek {my.ISTEK[0]} | alanlar {",".join(sorted(alanlar))}')


if __name__ == '__main__':
    main()
