#!/usr/bin/env python3
"""camstd-siparis girdi on denetimi (inceleme #115 madde 4): girdi JSON okunur; ilan_cift (BURC_BURC) ve urun (cam | standee)
dogrulanir. Gecerliyse stdout iki satir: cift, urun (cikis 0). Okunamaz / gecersizse OUT/kapi_rapor.json yazar
(durum FAIL, kisa neden; isim / mesaj / receipt degeri YOK) ve cikis 1: is akisi bu raporu Drive'a koyar.
Kullanim: python3 girdi_on.py girdi.json OUT"""
import json, os, re, sys


def denetle(yol):
    """-> (cift, urun) ya da ValueError (yalniz sabit neden metni)."""
    try:
        g = json.load(open(yol, encoding='utf-8'))
    except FileNotFoundError:
        raise ValueError('girdi dosyasi yok (Drive GIRDI indirilemedi)')
    except (UnicodeDecodeError, json.JSONDecodeError):
        raise ValueError('girdi JSON okunamadi (bozuk)')
    if not isinstance(g, dict):
        raise ValueError('girdi JSON nesne degil')
    c, u = g.get('ilan_cift'), g.get('urun')
    if not (isinstance(c, str) and re.fullmatch(r'[A-Z]+_[A-Z]+', c)):
        raise ValueError('ilan_cift yok ya da BURC_BURC degil')
    if u not in ('cam', 'standee'):
        raise ValueError('urun cam ya da standee degil')
    return c, u


def main(yol, out):
    try:
        c, u = denetle(yol)
    except ValueError as e:
        os.makedirs(out, exist_ok=True)
        json.dump(dict(durum='FAIL', neden=f'G0 {e}'), open(os.path.join(out, 'kapi_rapor.json'), 'w', encoding='utf-8'), indent=1)
        print(f'::error::G0 {e}', file=sys.stderr)
        return 1
    print(c); print(u)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1], sys.argv[2]))
