#!/usr/bin/env python3
"""Actions: girdi JSON'daki tum alan degerleri (isimler, mesaj) icin '::add-mask::' satirlari basar; degerin kendisi baska yere basilmaz.
Maskelenen bicimler: ham, temizlenmis (bosluk), str.upper, Turkce buyuk harf (siparis_cam_std.buyuk_harf), 3+ harfli kelimeler.
Kullanim: python3 maske_satirlari.py girdi.json   (girdi okunamazsa hicbir sey basmaz, cikis 0; sonraki adim girdiyi zaten reddeder)"""
import json, os, re, sys
sys.stdout.reconfigure(encoding='utf-8')  # Windows cp1252 konsolunda Turkce harf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))


def bicimler(v):
    from siparis_cam_std import buyuk_harf
    t = re.sub(r'\s+', ' ', v).strip(); out = {v, t, t.upper(), buyuk_harf(t)}
    for w in t.split(' '):
        if len(w) >= 3: out |= {w, w.upper(), buyuk_harf(w)}
    return {x for x in out if x and x.strip() and '\n' not in x and '\r' not in x}


def main(yol):
    try:
        g = json.load(open(yol, encoding='utf-8')); alan = g.get('alanlar') or {}
        degerler = [v for v in alan.values() if isinstance(v, str)]
    except Exception:
        return 0
    for v in degerler:
        for x in sorted(bicimler(v)): print(f'::add-mask::{x}')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1]))
