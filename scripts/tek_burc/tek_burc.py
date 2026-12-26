#!/usr/bin/env python3
"""TEK BURC POSTERI uretici (CI: .github/workflows/tek-burc-poster.yml). Kaynak: laptop prototipi tek_burc_20261218/tb2.py (Merkez 18 Ara;
Serdar T1 secti, KARARLAR_20261218_70 / _65 / _66). tb2 mantigi AYNEN; degisen yalniz parametreler (burc, oran, isim / dogum, s olcegi,
yollar) ve kabul kurali (asagida).
Tasarim (tb2): koyu radyal zemin; ortada buyuk burc isareti (motor KUCUK alfasi); cevresinde 12 ozgun cift sembolu (<A>_<B>_ana.png,
alfabetik cift adi), her sembolun altinda burc adi; ortada posterdeki OZGUN eclips KALIN (kalinlik = halka capi x %0,67 = cember.json
kalinlik x 2,0 / 2R); altta baslik (burc adi) + tarih araligi (isimsiz) ya da isim + '<BURC> . <dogum>' (isimli).
Altin ogeler: main scripts/ay_takvim altin yolu (altin_ortak) + 'yumusat' on adimi (eclips, x2) + doku_esle x2 + j kapisi (main
siparis_kapi esikleri, son JPEG'den, oge basina). Bilinen FAIL kontrolleri: ayni sayfanin doku eslemesiz hali + duz renk kontrol ogesi.
KABUL: gorsel yalniz j PASS VE iki bilinen FAIL kontrolu de FAIL ise kabul edilir (bilinen FAIL PASS cikarsa kapi ayirt etmiyor demektir).
Kabul edilmeyen gorsel <ad>_FAIL.jpg adiyla ayrilir ve cikis kodu 1 olur. Her gorsel icin <ad>_OLCUM.json.
Bagimliliklar (hepsi depoda): altin_ortak.py / doku_kapi.py / eclips_oge.py / doku_esle.py (bu klasor; kaynaklari dosya basinda),
scripts/ay_takvim/ay_takvim_ornek.py (main), assets/fonts. Motor: siparis-gpt motor_gpt (MOTOR_SHA), semboller: Drive ANA_SEMBOL78_KATMAN.
Kullanim:
  tek_burc.py uret --burc SCORPIO|hepsi --oran A|B|C|hepsi|A,C --motor DIR --sembol DIR --cikti DIR --onbellek DIR
                   [--isim "Emily" --dogum "NOVEMBER 7, 1995"] [--s 1|2] [--krem oge1,oge2]
  tek_burc.py kuru  (ayni girdiler; agir degil: altin yolu yok, cekirdek olcusu + duz renk on izleme)
Cikis: 0 tum gorseller kabul; 1 en az bir gorsel FAIL; 2 girdi hatasi; 3 kaynak eksik / cokus."""
import argparse
import hashlib
import json
import math
import os
import sys
import time
import traceback
from pathlib import Path

KOK = Path(__file__).resolve().parent
sys.path.insert(0, str(KOK))
import girdi_kapi as G  # noqa: E402

DEPO = KOK.parent.parent
FD = DEPO / 'assets' / 'fonts'
MONT, CINZ = str(FD / 'Montserrat[wght].ttf'), str(FD / 'Cinzel.ttf')
Z = list(G.BURCLAR)
CARPAN = 2.0
KREM = (236, 228, 210)
DUZ_ALTIN = (214, 168, 62)
# tb2 (8x10, s = 1) olculeri; s ile carpilir. T1 (eski): sembol kutusu 270, isaret 560, ince halka r 455.
ALT = dict(A=dict(sym=250, isaret=640), B=dict(sym=235, isaret=720), C=dict(sym=220, isaret=800))
W1, H1, CX1, CY1, RS1 = 2400, 3000, 1200, 1230, 880
ECLIPS_PAY = 170                      # eclips ic yaricapi = isaret / 2 + 170
ETIKET = dict(px=48, var='Bold')      # tb2 TB2_ETIKET_PX / _VAR varsayilani
ALT_PX, ALT_VAR = 60, 'SemiBold'      # tb2 TB2_ALT_PX / _VAR varsayilani
BUYUK, Y0 = 170, 2470
GEN_ORAN = 0.86                       # alt yazilar sayfa genisliginin en cok %86'si (uzun isim; tb2 ornek metinlerinde etkisiz)


class Dur(Exception):
    pass


def log(*a):
    print(*a, flush=True)


def sha256(yol):
    h = hashlib.sha256()
    with open(yol, 'rb') as f:
        for b in iter(lambda: f.read(1 << 20), b''):
            h.update(b)
    return h.hexdigest()


def cift_adi(a, b):
    x, y = sorted([a, b])
    return f'{x}_{y}'


class Ortam:
    """agir kutuphaneler yalniz burada (girdi kapisi ve testler hafif kalsin)."""

    def __init__(self, md, onb):
        global np, Image, AO, EC, DK, AT
        import numpy as np  # noqa: F401
        from PIL import Image  # noqa: F401
        import altin_ortak as AO  # noqa: F401
        import eclips_oge as EC  # noqa: F401
        import doku_kapi as DK  # noqa: F401
        AO.ayarla(md, onb)
        AT = AO.AT
        self.md = str(md)
        C = json.loads(open(os.path.join(self.md, 'cember.json')).read())['cember']
        self.C = C
        self.kal_oran = C['kalinlik'] * CARPAN / (2.0 * C['R'])


class Sayfa:
    def __init__(self, ort, sembol_dir, s, kuru=False):
        self.o, self.s = ort, s
        self.W, self.H = W1 * s, H1 * s
        self.c = bg(self.W, self.H); self.al = AO.Altin(); self.semb = []; self.kuru = kuru; self.bil = {}
        self.sd = sembol_dir; self._src = {}

    def sym(self, a, b, px):
        k = f'{cift_adi(a, b)}_ana.png'
        if k not in self._src:
            im = Image.open(os.path.join(self.sd, k)).convert('RGBA')
            self._src[k] = im.crop(im.getchannel('A').point(lambda v: 255 if v > 10 else 0).getbbox())
        s_ = self._src[k].copy(); s_.thumbnail((px, px), Image.LANCZOS)
        return s_

    def sembol(self, a, b, cx, cy, box):
        im = self.sym(a, b, box)
        x, y = int(cx - im.width / 2), int(cy - im.height / 2)
        self.semb.append((im, x, y))
        return y + im.height

    def yazi(self, ad, cx, y, metin, yol, px, var=None, maxw=None):
        self.al.ctext(ad, cx, y, metin, yol, px, var, maxw)
        self.bil[ad] = dict(metin=metin, px=px, var=var)

    def eclips(self, cx, cy, R_merkez):
        C = self.o.C
        R_ufuk = (C['R'] - C['kalinlik'] * CARPAN / 2.0) * (R_merkez / C['R'])
        o, b = EC.eclips_oge(self.o.md, CARPAN, cx, cy, R_ufuk)
        o['ad'] = 'eclips'
        self.al.ogeler.append(o)
        self.bil['eclips'] = dict(tur='ozgun eclips (motor cember)', **b)


def bg(W, H):
    small = Image.new('RGB', (200, 250)); p = small.load()
    c0, c1 = (14, 21, 46), (5, 8, 20)                    # T1: (26, 38, 78) -> (10, 16, 38)
    for y in range(250):
        for x in range(200):
            d = min(1, math.hypot(x - 100, (y - 125) * 0.8) / 141)
            p[x, y] = tuple(int(c0[i] + (c1[i] - c0[i]) * d ** 1.4) for i in range(3))
    return small.resize((W, H), Image.BICUBIC)


def T1alt(p, X, oran, isim, dogum):
    s = p.s
    CX, CY, RS = CX1 * s, CY1 * s, RS1 * s
    sy, isr = oran['sym'] * s, oran['isaret'] * s
    if not p.kuru:
        p.al.isaret('isaret', X, isr, CX, CY)
        p.bil['isaret'] = dict(kaynak='motor KUCUK (kucuk1)', kutu_px=isr)
    if not p.kuru:                                   # eclips kaynagi buyuk (4895x5695); kuru olcude yok
        p.eclips(CX, CY, isr / 2 + ECLIPS_PAY * s)
    for i, Y in enumerate(Z):
        a = math.radians(-90 + 30 * i); x, y = CX + RS * math.cos(a), CY + RS * math.sin(a)
        alt = p.sembol(X, Y, x, y - 18 * s, sy)
        p.yazi(f'ad_{Y}', x, alt + 16 * s, Y.title(), MONT, ETIKET['px'] * s, ETIKET['var'])
    y0, buyuk, kucuk = Y0 * s, BUYUK * s, ALT_PX * s
    mw = GEN_ORAN * p.W
    if isim:
        p.yazi('isim', CX, y0, isim, CINZ, buyuk, maxw=mw)
        p.yazi('alt', CX, y0 + buyuk * 1.25, f'{X} \u00b7 {dogum}' if dogum else X, MONT, kucuk, ALT_VAR, maxw=mw)
    else:
        p.yazi('baslik', CX, y0, X, CINZ, buyuk, maxw=mw)
        p.yazi('alt', CX, y0 + buyuk * 1.25, G.TARIH[X], MONT, kucuk, ALT_VAR, maxw=mw)


def a8(A):
    return np.clip(np.round(A * 255), 0, 255).astype(np.uint8)


def yumusat(P, z, K, ad):
    DE = DK.DE
    reg, a8_ = DE._bolge(P, z, K, ad); Lr = DE._Lharita(reg); Lb = DE._taban(Lr[..., 0]); a = a8_.astype(np.float32) / 255
    X = Lr.copy(); X[..., 0] = Lr[..., 0] + a * (Lb - Lr[..., 0])
    reg[:] = DE.rgb(X.reshape(-1, 3)).reshape(reg.shape)


def duz(taban, ogeler, renk, sadece=None):
    arr = np.asarray(taban).astype(np.float32).copy()
    for o in ogeler:
        if sadece is not None and o['ad'] not in sadece:
            continue
        A = o['A']; h, w = A.shape; sl = arr[o['y']:o['y'] + h, o['x']:o['x'] + w]
        sl[:] = sl * (1 - A[..., None]) + np.array(renk, np.float32) * A[..., None]
    return arr


def gorsel_adi(X, n, isimli, s):
    boy = {1: '8x10', 2: '16x20'}[s]
    return f'TB_{X}_T1{n}_{"isimli" if isimli else "isimsiz"}_{boy}'


def sembol_kontrol(sembol_dir, X):
    eksik, sh = [], {}
    for Y in Z:
        f = os.path.join(sembol_dir, f'{cift_adi(X, Y)}_ana.png')
        if not os.path.isfile(f) or os.path.getsize(f) == 0:
            eksik.append(os.path.basename(f))
        else:
            sh[os.path.basename(f)] = sha256(f)
    if eksik:
        raise Dur(f'sembol eksik ({X}): {eksik}')
    return sh


def surumler():
    import cv2
    import PIL
    from PIL import features
    return dict(python=sys.version.split()[0], numpy=np.__version__, cv2=cv2.__version__, pillow=PIL.__version__,
                raqm=bool(features.check('raqm')), yazi_motoru='BASIC')


def uret_bir(ort, a, X, n, sembol_sh, krem_oge):
    s, isim, dogum, isimli = a['s'], a['isim'], a['dogum'], a['isimli']
    out = a['cikti']; kontrol = os.path.join(out, '_kontrol'); os.makedirs(kontrol, exist_ok=True)
    t0 = time.time()
    ad = gorsel_adi(X, n, isimli, s)
    p = Sayfa(ort, a['sembol'], s); T1alt(p, X, ALT[n], isim, dogum)
    krem = [o for o in p.al.ogeler if o['ad'] in krem_oge]
    p.al.ogeler = [o for o in p.al.ogeler if o['ad'] not in krem_oge]
    Lana, D_ana = AO.sembol_ref(p.semb)
    ana_rgb, ana_a = DK.ana_serit([im for im, _, _ in p.semb])
    T = DK.ana_tablo(ana_rgb, ana_a)
    boya_l = p.al.boya_liste(Lana, D_ana)
    taban = np.asarray(Image.fromarray(np.clip(duz(p.c, krem, KREM), 0, 255).astype(np.uint8)))
    ogs = p.al.ogeler
    z = {o['ad']: a8(o['A']) for o in ogs}
    K = {o['ad']: (o['x'], o['y']) for o in ogs}
    adlar = [o['ad'] for o in ogs]
    ince = {'eclips'}

    def bindir(esle):
        ti = Image.fromarray(np.ascontiguousarray(AT.boya(taban, boya_l)))
        for im, x, y in p.semb:
            ti.paste(im, (x, y), im)
        P = np.asarray(ti.convert('RGB')).astype(np.float32)
        rap = {}
        if esle:
            # eclips 8x10'da ~6,6 px kalin: motor ince ayrintisi doku_esle'nin taban (bilateral) eslemesinde golge ucunu
            # aciyor (deney: golge dE00 4,8, dP10 +4). On adim: eclips L* kendi bilateral tabanina cekilir (x2, main
            # doku_esle._taban); sonra main doku_esle x2 (2. tur kucuk etiketlerin parlama tonunu oturtur). Kapi degismez.
            for _ in range(2):
                yumusat(P, z, K, 'eclips')
            rap = DK.doku_esle(P, z, K, adlar, T)
            rap2 = DK.doku_esle(P, z, K, adlar, T)
            rap = {k: dict(tur1=v, tur2=rap2.get(k)) for k, v in rap.items()}
        return np.clip(np.rint(P), 0, 255).astype(np.uint8), rap

    def kapi_dosya(U, yol):
        Image.fromarray(U).save(yol, quality=95, subsampling=0, dpi=(300, 300))
        Q = np.asarray(Image.open(yol).convert('RGB')).astype(np.float32)     # son JPEG
        return DK.kapi_j_serit(Q, z, K, adlar, ana_rgb, ana_a, ince)

    U0, _ = bindir(False)
    j0 = kapi_dosya(U0, os.path.join(kontrol, f'{ad}_eslemesiz.jpg'))
    # duz renk kontrol: bilinen FAIL beklenir (altin yolu / doku yok)
    Ud = np.clip(np.rint(duz(taban, ogs, DUZ_ALTIN, sadece={'isaret', 'eclips'})), 0, 255).astype(np.uint8)
    Ud_i = Image.fromarray(Ud)
    for im, x, y in p.semb:
        Ud_i.paste(im, (x, y), im)
    jd = DK.kapi_j_serit(DK.jpeg_geri(np.asarray(Ud_i)), {k: z[k] for k in ('isaret', 'eclips') if k in z},
                         {k: K[k] for k in ('isaret', 'eclips') if k in K}, [k for k in ('isaret', 'eclips') if k in z],
                         ana_rgb, ana_a, ince)
    del U0, Ud, Ud_i
    U, rap = bindir(True)
    yol = os.path.join(out, f'{ad}.jpg')
    j = kapi_dosya(U, yol)
    del U
    bilinen_ok = (not j0['PASS']) and (not jd['PASS'])
    kabul = bool(j['PASS']) and bilinen_ok
    neden = [] if kabul else ([] if j['PASS'] else ['j FAIL']) + ([] if bilinen_ok else ['bilinen FAIL kontrolu PASS cikti (kapi ayirt etmiyor)'])
    son = yol
    if not kabul:
        son = os.path.join(out, f'{ad}_FAIL.jpg')
        os.replace(yol, son)
    R = dict(ad=ad, dosya=os.path.basename(son), kabul=kabul, red_nedeni=neden, burc=X, oran_ad=n, oran=ALT[n], s=s,
             boyut_px=[p.W, p.H], isimli=isimli, ogeler=p.bil, krem=sorted(krem_oge & set(p.bil)), doku_esleme=rap, j=j,
             bilinen_fail_eslemesiz=j0, bilinen_fail_duz_renk=jd, sure_sn=round(time.time() - t0), sembol_sha256=sembol_sh,
             cember_kal_oran=round(ort.kal_oran, 6), sha256=sha256(son), ortam=surumler(),
             kod=dict(git_sha=os.environ.get('GITHUB_SHA', ''), motor_sha=os.environ.get('MOTOR_SHA', '')))
    with open(os.path.join(out, f'{ad}_OLCUM.json'), 'w', encoding='utf-8') as f:
        json.dump(R, f, indent=1, default=str, ensure_ascii=False)
    log(ad, 'j', 'PASS' if j['PASS'] else f"FAIL asim={j['asim']} olculemedi={j['olculemedi']}",
        '| eslemesiz', 'PASS' if j0['PASS'] else 'FAIL', '| duz renk', 'PASS' if jd['PASS'] else 'FAIL',
        '| KABUL' if kabul else '| RED', R['sure_sn'], 's')
    return kabul


def kuru_bir(ort, a, X, n):
    out = os.path.join(a['cikti'], 'kuru'); os.makedirs(out, exist_ok=True)
    p = Sayfa(ort, a['sembol'], a['s'], kuru=True); T1alt(p, X, ALT[n], a['isim'], a['dogum'])
    ad = gorsel_adi(X, n, a['isimli'], a['s'])
    R = {o['ad']: int(DK.DE.cekirdek(a8(o['A'])).sum()) for o in p.al.ogeler}
    arr = duz(p.c, p.al.ogeler, DUZ_ALTIN)
    im_ = Image.fromarray(np.clip(arr, 0, 255).astype(np.uint8))
    for im, x, y in p.semb:
        im_.paste(im, (x, y), im)
    im_.save(os.path.join(out, f'{ad}.jpg'), quality=88)
    with open(os.path.join(out, f'{ad}_CEKIRDEK.json'), 'w') as f:
        json.dump(R, f, indent=1)
    log(ad, 'en kucuk cekirdek', min(R.items(), key=lambda kv: kv[1]))


def arguman(argv):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('mod', choices=['uret', 'kuru'])
    ap.add_argument('--burc', required=True)
    ap.add_argument('--oran', required=True)
    ap.add_argument('--isim', default='')
    ap.add_argument('--dogum', default='')
    ap.add_argument('--isim-env', default='', help='isim bu ortam degiskeninden okunur (CI: kabuk satirina gomulmez)')
    ap.add_argument('--dogum-env', default='')
    ap.add_argument('--s', default='1')
    ap.add_argument('--krem', default='')
    ap.add_argument('--motor', required=True)
    ap.add_argument('--sembol', required=True)
    ap.add_argument('--cikti', required=True)
    ap.add_argument('--onbellek', default='')
    return ap.parse_args(argv)


def main(argv=None):
    a = arguman(argv)
    isim = os.environ.get(a.isim_env, '') if a.isim_env else a.isim
    dogum = os.environ.get(a.dogum_env, '') if a.dogum_env else a.dogum
    try:
        g = G.dogrula(a.burc, a.oran, isim, dogum, a.s)
        krem = G.krem_listesi(a.krem, ['isaret', 'eclips', 'isim', 'baslik', 'alt'] + [f'ad_{Y}' for Y in Z])
    except G.GirdiHatasi as e:
        log(f'::error title=GIRDI::{e}')
        return 2
    g.update(motor=os.path.abspath(a.motor), sembol=os.path.abspath(a.sembol), cikti=os.path.abspath(a.cikti))
    os.makedirs(g['cikti'], exist_ok=True)
    try:
        if not os.path.isfile(os.path.join(g['motor'], 'cember.json')):
            raise Dur('motor_gpt/cember.json yok')
        for f in (MONT, CINZ):
            if not os.path.isfile(f):
                raise Dur(f'font yok: {os.path.basename(f)}')
        sh = {X: sembol_kontrol(g['sembol'], X) for X in g['burclar']}
        ort = Ortam(g['motor'], a.onbellek or os.path.join(g['cikti'], '_onb'))
    except Dur as e:
        log(f'::error title=KAYNAK::{e}')
        return 3
    toplam = len(g['burclar']) * len(g['oranlar']); i = 0; t0 = time.time(); red = 0
    for X in g['burclar']:
        for n in g['oranlar']:
            i += 1
            try:
                if a.mod == 'kuru':
                    kuru_bir(ort, g, X, n)
                elif not uret_bir(ort, g, X, n, sh[X], krem):
                    red += 1
            except Exception:
                traceback.print_exc()
                log(f'::error title=COKUS::{X} {n}')
                return 3
            gecen = time.time() - t0
            log(f'[{i}/{toplam} %{100 * i // toplam}] gecen {gecen:.0f} sn kalan ~{gecen / i * (toplam - i):.0f} sn')
    return 1 if red else 0


if __name__ == '__main__':
    sys.exit(main())
