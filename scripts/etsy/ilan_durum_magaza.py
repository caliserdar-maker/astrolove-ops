#!/usr/bin/env python3
"""SALT OKUMA (Etsy'ye yazma YOK): verilen ilanlarin bugunku state'i, magaza listesinden (active, inactive, expired, sold_out,
draft; GET /shops/{id}/listings, sayfali). Hicbir listede yoksa 'MAGAZADA_YOK' (silinmis). /listings/batch silinmis ilan olunca
tum istegi 404 yaptigi icin bu yol (9 Ara 2026). Kota tabani 10. Kullanim: ilan_durum_magaza.py --ids-dosya F"""
import argparse
import json
import os
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from etsy_common import Etsy, TokenStore, log, mask  # noqa: E402

DURUMLAR = ('active', 'inactive', 'expired', 'sold_out', 'draft')


def main():
    a = argparse.ArgumentParser(); a.add_argument('--ids-dosya', required=True); o = a.parse_args()
    ids = set(pathlib.Path(o.ids_dosya).read_text().split())
    k, s = os.environ.get('ETSY_API_KEY', ''), os.environ.get('ETSY_SHARED_SECRET', '')
    mask(k); mask(s)
    store = TokenStore(os.environ['TOKEN_FILE'], k, s)
    if store.needs_refresh():
        store.refresh()
    api, shop, bulunan = Etsy(store), os.environ['ETSY_SHOP_ID'], {}
    for d in DURUMLAR:
        off = 0
        while True:
            r = api.get(f'/shops/{shop}/listings', {'state': d, 'limit': 100, 'offset': off}) or {}
            sayfa = r.get('results') or []
            for x in sayfa:
                bulunan[str(x.get('listing_id'))] = {'state': x.get('state'), 'title': x.get('title'), 'tip': x.get('listing_type')}
            if api.remaining is not None and int(api.remaining) < 10:
                raise SystemExit(f'DUR: kota {api.remaining} < 10')
            off += len(sayfa)
            if not sayfa or off >= (r.get('count') or 0):
                break
        log(f'{d}: {r.get("count")}')
    for i in sorted(ids):
        print('DURUM|' + json.dumps({'ilan': i, **bulunan.get(i, {'state': 'MAGAZADA_YOK', 'title': '', 'tip': ''})}, ensure_ascii=False))
    log(f'META cagri {api.calls} | kota {api.remaining}')


if __name__ == '__main__':
    main()
