#!/usr/bin/env python3
"""Q4 (blok) kisa / az pikselli isim olcumu (Merkez 10 Ara, inceleme #115 madde 3): temiz siparis yolu ciktisinda (kapilar +
uret + dosyadan dosya_kalitesi) her ogenin Q4_blok degeri. Isimler: I, J, L, Li, Al, J.R., Ii, Ill, tek harf A-Z; her biri
kendisiyle ve uzun isimlerle (Alexander, Christopher) iki yonde eslenir. Kapi tanimi ve esigi DEGISMEZ (Q_ESIK); bu betik olcer.
Cikti: OUT/OLCUM_KISA_ISIM.json + 'OZET_Q4 {...}' satiri. Temiz ciktida beklenmeyen kapi FAIL ya da bilinen temiz FAIL ciftinin
(K.Q4_TEMIZ_FAIL_BILINEN, yalniz Q4) PASS vermesi -> cikis 1.
Kullanim: MOTOR_KOK=<motor_gpt> python3 olcum_kisa_isim.py --out <klasor> [--hizli] [--parca i/n]   (ag kullanmaz)"""
import argparse, json, os, platform, shutil, string, sys, tempfile, time, socket
socket.socket = lambda *a, **k: (_ for _ in ()).throw(RuntimeError('ag kapali'))   # ag kapali (CLAUDE.md TEST AGI; inceleme #115 2. tur)
sys.stdout.reconfigure(encoding='utf-8')
HERE = os.path.dirname(os.path.abspath(__file__)); KOK = os.path.abspath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)

KISA = ['I', 'J', 'L', 'Li', 'Al', 'J.R.', 'Ii', 'Ill'] + list(string.ascii_uppercase)
UZUN = ['Alexander', 'Christopher']
TAG = 'It Began With a Kiss in the Rain'


def ciftler(hizli=False):
    kisa = ['I', 'Ill'] if hizli else KISA
    uzun = UZUN[:1] if hizli else UZUN
    p = [(s, s) for s in kisa] + [(s, u) for s in kisa for u in uzun] + [(u, s) for s in kisa for u in uzun]
    return list(dict.fromkeys(p))


def bilinen_kontrol(sat, bilinen):
    """sat: olcum satirlari (isim, dusen; kapi_oncesi satirlarinda dusen yok). Donus: (bu parcadaki bilinen ciftler, beklenmeyen FAIL'ler,
    bilinen olup Q4'te dusmeyenler). Bilinen cift yalniz Q4 kapilarindan (Q4_*) dusebilir; baska kapi da duserse beklenmeyen sayilir."""
    bil = {tuple(x) for x in bilinen}
    bek = [tuple(x['isim']) for x in sat if tuple(x['isim']) in bil]
    beklenmeyen = [(x['isim'], x['dusen']) for x in sat if x.get('dusen') and (tuple(x['isim']) not in bil or any(not d.startswith('Q4_') for d in x['dusen']))]
    beklenmeyen += [(x['isim'], x['kapi_oncesi']) for x in sat if x.get('kapi_oncesi') and tuple(x['isim']) in bil]
    kayip = [c for c in bek if not any(tuple(x['isim']) == c and any(d.startswith('Q4_') for d in x.get('dusen') or []) for x in sat)]
    return bek, beklenmeyen, kayip


def main():
    ap = argparse.ArgumentParser(); ap.add_argument('--out', required=True); ap.add_argument('--hizli', action='store_true')
    ap.add_argument('--parca', default='1/1', help='i/n: ciftlerin i. dilimi (CI matrisi)')
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    mot = os.environ.get('MOTOR_KOK') or sys.exit('MOTOR_KOK gerekli')
    import standee_kisisel as K, siparis_cam_std as S
    from PIL import features
    V = os.path.join(KOK, 'standee_varlik'); T = tempfile.mkdtemp(); KAT = os.path.join(T, 'CANCER_LIBRA'); shutil.copytree(V, KAT)
    M = K.Motor(mot); Yz = K.Yuzey(mot)
    i_, n_ = (int(x) for x in a.parca.split('/')); assert 1 <= i_ <= n_
    P = ciftler(a.hizli)[i_ - 1::n_]; sat, t0 = [], time.time()
    for n, (i1, i2) in enumerate(P, 1):
        al = {'Name under Cancer': i1, 'Name under Libra': i2, 'Short message': TAG}
        try:
            r = S.kapilar('standee', 'CANCER_LIBRA', al)
        except S.Kapi as e:
            sat.append(dict(isim=[i1, i2], kapi_oncesi=str(e)[:80])); continue
        im, _ = K.uret(M, Yz, KAT, V, r['isim1'], r['isim2'], r['mesaj'])
        y = os.path.join(T, '_o.png'); im.save(y, dpi=(K.DPI, K.DPI))
        kap, q = K.dosya_kalitesi(y, M, KAT, r['isim1'], r['isim2'], r['mesaj'], Yz.de00)
        q4 = {o: v.get('Q4_blok') for o, v in q.items() if isinstance(v, dict) and 'Q4_blok' in v}
        q4e = [v.get('Q4_blok_eski') for v in q.values() if isinstance(v, dict) and v.get('Q4_blok_eski') is not None]
        sat.append(dict(isim=[i1, i2], q4=q4, q4_max=max((v for v in q4.values() if v is not None), default=None), q4_eski_max=max(q4e, default=None),
                        dusen=sorted(kk for kk, v in kap.items() if not v)))
        g = time.time() - t0
        print(f'ETA [{n}/{len(P)}] gecen {g:.0f} sn | kalan ~{g / n * (len(P) - n):.0f} sn | %{100 * n // len(P)}', flush=True)
    E = K.Q_ESIK['Q4_blok']
    olc = [x for x in sat if x.get('q4_max') is not None]
    en = max(olc, key=lambda x: x['q4_max']) if olc else None
    dusen = [x for x in sat if x.get('dusen')]
    oz = dict(parca=a.parca, cift=len(P), esik=E, olculen=len(olc), kapi_oncesi_red=len(sat) - len(olc), q4_en_buyuk=en and en['q4_max'], en_buyuk_isim=en and en['isim'],
              pay=en and round(E - en['q4_max'], 4), q4_eski_en_buyuk=max((x['q4_eski_max'] for x in olc if x.get('q4_eski_max') is not None), default=None), q4_ust5=sorted(((x['q4_max'], x['isim']) for x in olc), reverse=True)[:5],
              kapi_fail=[(x['isim'], x['dusen']) for x in dusen],
              ortam=dict(python=platform.python_version(), raqm=features.version('raqm'), freetype=features.version('freetype2')))
    json.dump(dict(ozet=oz, satirlar=sat), open(os.path.join(a.out, 'OLCUM_KISA_ISIM.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    print('OZET_Q4 ' + json.dumps(oz, ensure_ascii=False), flush=True)
    # Merkez 10 Ara (#115 karar B): bilinen temiz FAIL yalniz tek harf T ciftleri (K.Q4_TEMIZ_FAIL_BILINEN) ve yalniz Q4. Baska bir dusus
    # ya da bilinen ciftin PASS vermesi (kapi sessizce gevsedi) -> cikis 1.
    bek, beklenmeyen, kayip = bilinen_kontrol(sat, K.Q4_TEMIZ_FAIL_BILINEN)
    print('OZET_BILINEN ' + json.dumps(dict(bilinen_bu_parcada=bek, beklenmeyen_fail=beklenmeyen, bilinen_ama_pass=kayip), ensure_ascii=False), flush=True)
    return 1 if (beklenmeyen or kayip or not olc) else 0


if __name__ == '__main__':
    sys.exit(main())
