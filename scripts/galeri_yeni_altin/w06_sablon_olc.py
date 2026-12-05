"""W06 k3 SABLON BANDI OLCUSU (Merkez 5 Ara, KARARLAR_20261205_59; yazi_merkez.py --w06-sablon). Yalniz olcu, kapi degil; Etsy / ag yok.
Kosul (Merkez gorev metni 1-6) icin rakamlari uretir:
  1) bant: tamami +-W06_BANT icinde kalan bilesenler (halka disi piksel yok); normal yol ile merkez farki (sapma) olculur;
  2) ayrik sablon: EGITIM = data/galeri_yeni_altin/w06_sablon_egitim.json 'egitim' (76 PW PNG kutusunun sirali cift indeksli yarisi);
     --tur png --turet: egitim yarisindan sablon yeniden turetilir ve yazi_merkez.W06_SABLON ile karsilastirilir (0.005 px);
     dogrulama = 'ayrik' yari (PNG) + galeri JPEG'leri (--tur jpeg; egitim / ayrik ayri raporlanir);
  3) --tur jpeg: galeri kartlari (<CIFT>_W06_GENEL.jpg, 3000x2250) k3 kutusu (hazirla.KUTU) kirpilir;
  4) normal yolun buldugu her kutuda sablon bandi (zorla) ile normal yol farki: halka cx / cy / r ve isimler / mesaj sapmasi; kapi d karari
     (cikti sapmasi --cikti JSON'dan) normal galeri ve sablon galeri ile; FAIL -> PASS donusu sayilir (0 olmali);
  5) kutu kaydirma (dx, dy) her kutuda: sablon bandi DUR vermeli;
  6) yazi_merkez.w06_uygun yalniz W06_GENEL k3 acik + 'halka bulunamadi' (W09 ve diger kutular girmez) burada da sayilir.
Kullanim: python w06_sablon_olc.py --tur png|jpeg --girdi DIR [--turet] [--cikti cikti_k3.json] --rapor W06_SABLON_OLC.json
"""
import argparse, json, os, sys
import numpy as np
from PIL import Image

KOK = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, KOK)
import yazi_merkez as Y  # noqa: E402

EGITIM = os.path.join(os.path.dirname(os.path.dirname(KOK)), 'data', 'galeri_yeni_altin', 'w06_sablon_egitim.json')
K3 = (2043, 497, 2470, 1052)            # hazirla.KUTU['W06_GENEL'][2] (acik)
PNG_BOY, PNG_X = (441, 555), 7          # kart_sablon izgara: PW_<CIFT>.png LANCZOS 441x555, kutu x0 = hucre x0 + 7
KAYMA = [(2, 0), (3, 0), (6, 0), (0, 3), (-4, 2), (-2, 0), (0, -2)]
PAY = 5.5                               # cikti_kapi.YAZI_FARK_PAY (yalniz karar sayimi; kapi degil)


def normal_tam(a):
    """normal yol halka uydurmasi yuvarlanmadan (son kasa cagrisi) + olc sonucu"""
    kay, k0 = [], Y.kasa
    Y.kasa = lambda x, y: kay.append(k0(x, y)) or kay[-1]
    try:
        r = Y.olc(Image.fromarray(a.astype(np.uint8)))
    finally:
        Y.kasa = k0
    return (None if str(r.get('hata', '')).startswith('halka') else list(kay[-1])), r


def sablon_tam(a, T):
    cx, cy, r, hm, b = Y.halka_w06_sablon(a.astype(np.int16), T)
    if cx is None:
        return None, b
    y = Y._yazi(a.astype(np.int16), cx, cy, r, hm)
    y.update(b)
    return [cx, cy, r], y


def kirp(tur, yol):
    im = Image.open(yol).convert('RGB')
    if tur == 'png':
        im = im.resize(PNG_BOY, Image.LANCZOS).crop((PNG_X, 0, PNG_X + K3[2] - K3[0], PNG_BOY[1]))
        return np.asarray(im).astype(np.int16), None
    if im.size != (3000, 2250):
        raise SystemExit(f'DUR: {yol} {im.size}')
    return np.asarray(im.crop(K3)).astype(np.int16), np.asarray(im).astype(np.int16)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--tur', choices=('png', 'jpeg'), required=True); ap.add_argument('--girdi', required=True)
    ap.add_argument('--turet', action='store_true'); ap.add_argument('--cikti', default=''); ap.add_argument('--rapor', required=True)
    a = ap.parse_args(argv)
    E = json.load(open(EGITIM))
    egit, ayrik = set(E['egitim']), set(E['ayrik'])
    T = Y.W06_SABLON
    dos = {}
    for f in sorted(os.listdir(a.girdi)):
        if a.tur == 'png' and f.startswith('PW_') and f.endswith('.png'):
            dos[f[3:-4]] = os.path.join(a.girdi, f)
        elif a.tur == 'jpeg' and f.endswith('_W06_GENEL.jpg'):
            dos[f[:-len('_W06_GENEL.jpg')]] = os.path.join(a.girdi, f)
    if not dos:
        raise SystemExit('DUR: girdi bos')
    rap = dict(tur=a.tur, sablon=list(T), bant=Y.W06_BANT, sablon_pay=Y.W06_SABLON_PAY, kapsama_min=Y.W06_KAPSAMA_MIN, kart={})
    A = {}
    for c, yol in dos.items():
        A[c] = kirp(a.tur, yol)
    if a.turet:
        if a.tur != 'png':
            raise SystemExit('DUR: --turet yalniz png')
        nh = {c: normal_tam(A[c][0])[0] for c in egit if c in A}
        eksik = [c for c in egit if not nh.get(c)]
        if eksik:
            raise SystemExit(f'DUR: egitim kutusunda normal halka yok {eksik}')
        tohum = tuple(np.median([nh[c] for c in egit], 0))
        uy = [sablon_tam(A[c][0], tohum)[0] for c in sorted(egit)]
        if any(u is None for u in uy):
            raise SystemExit('DUR: egitimde sablon uydurmasi yok')
        tur_ = [round(float(x), 3) for x in np.median(uy, 0)]
        rap['turetme'] = dict(egitim_n=len(egit), tohum=[round(float(x), 3) for x in tohum], sablon_turetilen=tur_,
                              sabit_fark=[round(tur_[j] - T[j], 3) for j in range(3)])
        rap['turetme']['gecti'] = max(abs(x) for x in rap['turetme']['sabit_fark']) <= 0.005
    C = json.load(open(a.cikti)) if a.cikti else {}
    for c, (k, tam) in A.items():
        nh, nr = normal_tam(k)
        sh, sr = sablon_tam(k, T)
        r = dict(grup='egitim' if c in egit else 'ayrik' if c in ayrik else 'disarida', normal=nh, normal_hata=nr.get('hata'),
                 sablon_uydurma=sh, sablon_hata=sr.get('hata'), sablon_fark=sr.get('sablon_fark'), kapsama=sr.get('kapsama'))
        for o in Y_OGE:
            r[f'{o}_normal'] = (nr.get(o) or {}).get('sapma'); r[f'{o}_sablon'] = (sr.get(o) or {}).get('sapma')
        if nh and sh:
            r['uydurma_fark'] = [round(sh[j] - nh[j], 3) for j in range(3)]
        # yazi_merkez ana yolu (--w06-sablon) ile ayni karar: yalniz normal 'halka bulunamadi'
        r['uygun'] = Y.w06_uygun(f'{c}_W06_GENEL.jpg', 3, 'acik', nr)
        # 5) kutu kaydirma: sablon bandi DUR vermeli
        kd = []
        for dx, dy in KAYMA:
            if tam is not None:
                kk = tam[K3[1] + dy:K3[3] + dy, K3[0] + dx:K3[2] + dx]
            else:
                p = np.pad(k, ((8, 8), (8, 8), (0, 0)), mode='edge'); kk = p[8 + dy:8 + dy + k.shape[0], 8 + dx:8 + dx + k.shape[1]]
            u, ur = sablon_tam(kk, T)
            kd.append(dict(kayma=[dx, dy], dur=u is None, hata=ur.get('hata'), sablon_fark=ur.get('sablon_fark')))
        r['kayma'] = kd
        cc = C.get(c) or {}
        for o in Y_OGE:
            ci = cc.get(o)
            if ci is not None and r[f'{o}_normal'] is not None and r[f'{o}_sablon'] is not None:
                fn, fs = round(ci - r[f'{o}_normal'], 1), round(ci - r[f'{o}_sablon'], 1)
                r[f'{o}_karar'] = dict(cikti=ci, fark_normal=fn, fark_sablon=fs, normal='PASS' if abs(fn) <= PAY else 'FAIL',
                                       sablon='PASS' if abs(fs) <= PAY else 'FAIL')
        rap['kart'][c] = r
    rap['ozet'] = ozet(rap['kart'])
    rap['esik_yakin'] = esik_yakin(rap['kart'])
    # KOSUL KAPISI (inceleme 1. tur bulgu 2): 4) normal yolun buldugu her kutuda yuvarlanmamis uydurma farki (cx, cy, r) <= UYUM_PAY; gercek kararlarda
    # FAIL -> PASS 0; 5) her kutu kaydirmasi DUR; sablon bandi hicbir kutuda DUR vermemeli (hedef uc kutu dahil); --turet: sabit = turetilen.
    T_ = rap['ozet']['tum']; hata = []
    if T_['normal_ile_uydurma_fark_max'] and max(T_['normal_ile_uydurma_fark_max']) > UYUM_PAY:
        hata.append(f"normal ile uydurma farki {T_['normal_ile_uydurma_fark_max']} > {UYUM_PAY}")
    if T_['fail_to_pass']:
        hata.append(f"FAIL -> PASS {T_['fail_to_pass']}")
    if T_['kayma_gecen']:
        hata.append(f"kayma DUR vermedi: {T_['kayma_gecen'][:5]}")
    if T_['sablon_dur']:
        hata.append(f"sablon bandi DUR: {T_['sablon_dur']}")
    if rap['esik_yakin']['fail_to_pass_kapi']:
        hata.append(f"esige yakin sentetik FAIL -> PASS (kapi kurali) {rap['esik_yakin']['fail_to_pass_kapi']}")
    if 'turetme' in rap and not rap['turetme']['gecti']:
        hata.append(f"turetilen sablon sabitten farkli {rap['turetme']['sabit_fark']}")
    rap['hata'] = hata; rap['durum'] = 'PASS' if not hata else 'FAIL'
    json.dump(rap, open(a.rapor, 'w'), indent=1)
    print(json.dumps(rap['ozet'], indent=1), flush=True)
    print('ESIK_YAKIN', json.dumps(rap['esik_yakin']))
    if 'turetme' in rap:
        print('TURETME', json.dumps(rap['turetme']))
    print('W06_SABLON_OLC', rap['durum'], hata, flush=True)
    return 0 if not hata else 1


UYUM_PAY = 0.3                          # Merkez gorev metni madde 4


def esik_yakin(K):
    """esige yakin SENTETIK karar (inceleme bulgu 1: gercek veride esige yakin FAIL yok): her olculen kutu / ogede cikti = galeri(normal) + fark,
    fark = +-(5.5 + d), d in (0.05, 0.1, 0.2, 0.3) (normal yolda FAIL); sablon galeri sapmasiyla PASS olan sayisi ve en genis pencere.
    Not: sablon bandi yalniz normal yol 'halka bulunamadi' dediginde kullanilir; bu sayi normal yolun calistigi kutularda yontem farkinin
    karara ne kadar yansiyabilecegini gosterir (kapi degil, bilgi)."""
    import cikti_kapi
    n = gec = gec_kapi = 0; pen = 0.0
    for v in K.values():
        if not v.get('uydurma_fark'):
            continue
        for o in Y_OGE:
            gn, gs = v[f'{o}_normal'], v[f'{o}_sablon']
            if gn is None or gs is None:
                continue
            for d in (0.05, 0.1, 0.2, 0.3):
                for sg in (1, -1):
                    c = gn + sg * (PAY + d); n += 1
                    if abs(round(c - gs, 1)) <= PAY:
                        gec += 1; pen = max(pen, d)
                    if abs(round(c - gs, 1)) + cikti_kapi.SABLON_BELIRSIZLIK <= PAY:      # cikti_kapi'nin sablon kutusundaki gercek kurali
                        gec_kapi += 1
    return dict(deneme=n, fail_to_pass_ham=gec, en_genis_pencere_ham=pen, fail_to_pass_kapi=gec_kapi)


Y_OGE = ('isimler', 'mesaj')


def ozet(K):
    o = {}
    for g in ('egitim', 'ayrik', 'disarida', 'tum'):
        L = {c: v for c, v in K.items() if g == 'tum' or v['grup'] == g}
        if not L:
            continue
        sf = [v['sablon_fark'] for v in L.values() if v['sablon_fark'] and not v['sablon_hata']]
        uf = [v['uydurma_fark'] for v in L.values() if v.get('uydurma_fark')]
        sap = [abs(v[f'{x}_sablon'] - v[f'{x}_normal']) for v in L.values() for x in Y_OGE
               if v[f'{x}_sablon'] is not None and v[f'{x}_normal'] is not None]
        kar = [v[f'{x}_karar'] for v in L.values() for x in Y_OGE if v.get(f'{x}_karar')]
        o[g] = dict(n=len(L), normal_bulunan=sum(1 for v in L.values() if v['normal']),
                    sablon_dur=sorted(c for c, v in L.items() if v['sablon_hata']),
                    sablona_uzaklik_max=[round(float(max(abs(x[j]) for x in sf)), 3) for j in range(3)] if sf else None,
                    pay_kalan=round(Y.W06_SABLON_PAY - max(max(abs(t) for t in x) for x in sf), 3) if sf else None,
                    normal_ile_uydurma_fark_max=[round(float(max(abs(x[j]) for x in uf)), 3) for j in range(3)] if uf else None,
                    normal_ile_uydurma_fark_ort=[round(float(np.mean([x[j] for x in uf])), 3) for j in range(3)] if uf else None,
                    normal_ile_sapma_fark_max=round(max(sap), 2) if sap else None, normal_ile_sapma_n=len(sap),
                    kapsama_min=min((v['kapsama'] for v in L.values() if v['kapsama']), default=None),
                    kayma_dur=f"{sum(k['dur'] for v in L.values() for k in v['kayma'])}/{sum(len(v['kayma']) for v in L.values())}",
                    kayma_gecen=sorted({(c, tuple(k['kayma'])) for c, v in L.items() for k in v['kayma'] if not k['dur']}),
                    karar_n=len(kar), fail_to_pass=sum(1 for k in kar if k['normal'] == 'FAIL' and k['sablon'] == 'PASS'),
                    pass_to_fail=sum(1 for k in kar if k['normal'] == 'PASS' and k['sablon'] == 'FAIL'),
                    uygun=sorted(c for c, v in L.items() if v['uygun']))
    return o


if __name__ == '__main__':
    sys.exit(main())
