"""W06-W09 ornek isim EMILY / JAMES (Serdar 29 Kas "B", Merkez mesaji): galerinin W06-W09 posterlerinde isim / mesaj her ciftte EMILY / JAMES,
"It Began With a Kiss in the Rain" kalir; yeni altin kaynagi EMILY / JAMES ile hazirlanir.
Yontem: W06-W09 katmanlari = cift _POSTER2000 katmanlari (sembol, burc_a, burc_b, halka; cifte ozel) + CANCER_LIBRA _POSTER2000 isimler ve
mesaj katmanlari (CL kaynak posteri EMILY / JAMES ve ayni mesaj; RAPOR_D CL pilotu). W03 / W10 / W11 cift katmanlariyla (degismez).
Alt komutlar:
  bol      --is IS.json --a IS_A.json --b IS_B.json      (B = W06-W09, A = digerleri)
  katman   --cift DIR --cl DIR --cikti DIR                (cift katmanlari + CL isimler / mesaj)
  birlestir --a DIR --b DIR --cikti DIR                    (yeni/ jpg'leri + OLCUM_TUM.json birlesimi; ayni dosya iki tarafta DUR)
  cikti_is --is IS.json --cikti IS_YENI.json               (metin kapisi cikti uzerinde: dosya adlari _YENI_TUM_ALTIN.jpg)
"""
import argparse, json, os, shutil, sys

B_EK = ('_W06_GENEL.jpg', '_W07_MB.jpg', '_W08_DB.jpg', '_W09_PW.jpg')
CL_KATMAN = ('isimler', 'mesaj')


def bol(a):
    IS = json.load(open(a.is_json))
    A = {f: v for f, v in IS.items() if not f.endswith(B_EK)}
    B = {f: v for f, v in IS.items() if f.endswith(B_EK)}
    json.dump(A, open(a.a, 'w'), indent=1); json.dump(B, open(a.b, 'w'), indent=1)
    print('EJ bol A', sorted(A), 'B', sorted(B))


def katman(a):
    os.makedirs(a.cikti, exist_ok=True)
    for ad in ('sembol', 'burc_a', 'burc_b', 'isimler', 'mesaj', 'halka'):
        k = a.cl if ad in CL_KATMAN else a.cift
        s = os.path.join(k, f'KATMAN_{ad}.png')
        if not os.path.isfile(s):
            raise SystemExit(f'DUR: katman yok {s}')
        shutil.copy(s, os.path.join(a.cikti, f'KATMAN_{ad}.png'))
    b = os.path.join(a.cift, 'KATMAN_BILGI.json')          # kaynak satir sirasi (degistir.kaynak_satir): ciftin kendi poster yerlesimi
    if os.path.isfile(b):
        shutil.copy(b, os.path.join(a.cikti, 'KATMAN_BILGI.json'))
    json.dump({'cift': a.cift, 'cl_isimler_mesaj': a.cl}, open(os.path.join(a.cikti, 'KATMAN_EJ.json'), 'w'), indent=1)
    print('EJ katman', a.cikti)


def birlestir(a):
    os.makedirs(a.cikti, exist_ok=True)
    O = {}
    for d in (a.a, a.b):
        if not os.path.isdir(d):
            continue
        p = os.path.join(d, 'OLCUM_TUM.json')
        o = json.load(open(p)) if os.path.isfile(p) else {}
        cak = set(O) & set(o)
        if cak:
            raise SystemExit(f'DUR: ayni dosya iki tarafta {sorted(cak)}')
        O.update(o)
        for f in os.listdir(d):
            if f.endswith('.jpg'):
                shutil.copy(os.path.join(d, f), os.path.join(a.cikti, f))
    json.dump(O, open(os.path.join(a.cikti, 'OLCUM_TUM.json'), 'w'), indent=1)
    print('EJ birlestir', sorted(O))


def cikti_is(a):
    IS = json.load(open(a.is_json))
    json.dump({f.replace('.jpg', '_YENI_TUM_ALTIN.jpg'): v for f, v in IS.items() if v}, open(a.cikti, 'w'), indent=1)


def main(argv=None):
    ap = argparse.ArgumentParser(); sp = ap.add_subparsers(dest='k', required=True)
    p = sp.add_parser('bol'); p.add_argument('--is', dest='is_json', required=True); p.add_argument('--a', required=True); p.add_argument('--b', required=True)
    p = sp.add_parser('katman'); p.add_argument('--cift', required=True); p.add_argument('--cl', required=True); p.add_argument('--cikti', required=True)
    p = sp.add_parser('birlestir'); p.add_argument('--a', required=True); p.add_argument('--b', required=True); p.add_argument('--cikti', required=True)
    p = sp.add_parser('cikti_is'); p.add_argument('--is', dest='is_json', required=True); p.add_argument('--cikti', required=True)
    a = ap.parse_args(argv)
    {'bol': bol, 'katman': katman, 'birlestir': birlestir, 'cikti_is': cikti_is}[a.k](a)
    return 0


if __name__ == '__main__':
    sys.exit(main())
