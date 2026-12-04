"""KAPI A KUSUR DENEMESI (4 Ara 2026, Kapi-A-3A; Serdar "Evet", KARARLAR_20261204_186 / _187). YALNIZ OLCUM: galeri-yeni-altin.yml mod=tani
ciftler=TUM78, yalniz ARIES_ARIES / CANCER_LEO / LEO_LEO hd=1 islerinde EK ADIM (ek dispatch ve ek matris ogesi yok). Uretimdeki renk_uyum'a kanca
KONMAZ: bu betik uretimin yazdigi kodlama oncesi PNG'yi ({IS}/son/{c}/{c}_7200x10800_REF.png) okur, kusuru ekler, JPEG'i uretimle ayni
kodlayiciyla (halka_kodla.ycc_kaydet, seed 11, zemin agirligi teslim_jpg.zemin_maskesi) yazar ve iki kodu kosar:
  eski = bugunku kapi a (JPEG; kapi_a.olc = siparis_kapi.py kapi a formulu, testte d2b414ee ile ayni dict)
  yeni = HALKA_DUZELT=1 kapi a (PNG; kapi_a.olc) + kodlayici kontrolu (kapi_a.kodlayici); PASS = ikisi birden
Kusurlar (ayri ayri, temiz kaynaktan): temiz (kontrol); sembolde dE00 1 ve 2 renk kaymasi (yalniz L, koyulasma; alfa agirlikli, renk_uyum
yontemi); ana kutusunda zeminde leke (+15 RGB, kenar ceil(sqrt(2 * kume_esik))); ana sembolde 2 px kayma (sembol + 2 px pay saga);
yalniz JPEG'de +1 R kanal kaymasi; yalniz JPEG'de sifir ortalamali yerel blok (ust yari +20, alt yari -20; ayni kenar); yalniz JPEG'de
sembol +4 (alfa agirlikli); yalniz JPEG'de ana kutusu %0.4 piksel +-30.
Beklenen deger KODLAMADAN ONCE log'a yazilir: taban = uretimin KAPI json'undaki yeni ana_ort (temiz PNG);
  renk kaymasi: taban + TANI sembol orani x (sembol piksellerinde ham fark ortalamasi, kanallarin en buyugu)  [yaklasik: kenar dahil degil]
  leke / kayma: taban + ana kutusu ham fark ortalamasi; leke / kayma / blok kumesi = kusurun |fark| > 10 piksel sayisi (kume_esik ile)
  +1 kanal: kod_karo_max ~ 1 + temiz (esik 1.0); sembol +4: kod_karo_max ~ 4; ana +-30: kod_ana_p999 ~ 30 (esik 10)
v2 (4 Ara, KARARLAR_20261204_216): kodlayici = kod_karo_max <= 1.0 + kod_ana_p999 <= 10 + kod_p999 <= 10 + kume; bilgi_kod_ort_R/G/B bilgi.
Fark (bagimsiz inceleme 4 Ara DUSUK 4): uretim rng'si ycc_kaydet'ten once titresim dizisiyle tuketilir (renk_uyum.py:83); burada taze
default_rng(11) ve 8 bit PNG'den kodlanir -> "eski temiz" KAPI.json jpeg_a ile istatistikce esdeger, bayt ayni degil.
Poster hicbir yere yazilmaz: JPEG / PNG /tmp'de kalir ve silinir; cikti yalniz KUSUR json + kucuk isi haritasi (yalniz Drive).
Kullanim: python kapi_a_kusur.py --is /tmp/is --ref REF.jpg --kapi KAPI.json --tani TANI.json --json KUSUR.json [--isi ONEK] [--motor DIZIN]"""
import argparse, json, math, os, shutil, sys, tempfile, time

import numpy as np
import cv2
from PIL import Image

Image.MAX_IMAGE_PIXELS = None
T0 = time.time()
KUSURLAR = ('temiz', 'renk_dE1', 'renk_dE2', 'leke', 'kayma_2px', 'jpeg_kanal_+1', 'jpeg_blok', 'jpeg_sembol_+4', 'jpeg_ana_daginik_30')
# Son ikisi (bagimsiz inceleme 4 Ara YUKSEK 1): yalniz JPEG'de < 10 yerel kusur; v2'de kod_karo_max / kod_ana_p999 ile FAIL beklenir.


def log(*a):
    print(f'[{time.time() - T0:6.1f}s] KUSUR', *a, flush=True)


def lab(x):
    return cv2.cvtColor((x.reshape(-1, 1, 3) / 255).astype(np.float32), cv2.COLOR_RGB2Lab).reshape(-1, 3)


def rgb(L):
    return np.clip(cv2.cvtColor(L.reshape(-1, 1, 3).astype(np.float32), cv2.COLOR_Lab2RGB).reshape(-1, 3) * 255, 0, 255)


def de00_yukle(motor):
    src = open(os.path.join(motor, 'renk_uyum.py'), encoding='utf-8').read(); ns = {}
    exec('import numpy as np\n' + src[src.index('def de00'):src.index('lab = lambda')], ns)          # siparis_kapi / renk_uyum ile AYNI de00
    return ns['de00']


def renk_kaydir(Q, z, K, de00, hedef):
    """sembol (ana) Lab'ini yalniz L ekseninde koyulastirir; buyukluk de00(Lana, Lana - dL) = hedef olacak sekilde (ikiye bolme)."""
    x, y = K['ana']; a = z['ana'].astype(np.float32) / 255; h, w = a.shape
    m = cv2.erode((a > 0.95).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
    reg = Q[y:y + h, x:x + w]; La = np.median(lab(reg[m]), 0)
    lo, hi = 0.0, 30.0
    for _ in range(60):
        dl = (lo + hi) / 2
        if de00(La, La - np.array([dl, 0, 0])) < hedef: lo = dl
        else: hi = dl
    d = np.array([-dl, 0, 0], np.float32); sec = a > 0.003
    L = lab(reg[sec]) + d[None, :] * a[sec][:, None]
    Q[y:y + h, x:x + w][sec] = rgb(L)                                  # yerinde (bellek): cagiran taze kopya verir
    return Q, dict(dL=round(-dl, 3), dE00=round(float(de00(La, La + d)), 3), Lana=[round(float(v), 2) for v in La])


def zemin_kare(z, K, s):
    """ana kutusu icinde, sembolden (alfa > 0, 40 px genisletilmis) uzak s x s kare; kutu merkezine en yakin. Doner mutlak (y, x)."""
    x, y = K['ana']; a = cv2.dilate((z['ana'] > 0).astype(np.uint8), np.ones((81, 81), np.uint8)) > 0
    ii = np.pad(a.astype(np.int64).cumsum(0).cumsum(1), ((1, 0), (1, 0))); h, w = a.shape; en = None
    for yy in range(0, h - s, 16):
        for xx in range(0, w - s, 16):
            if ii[yy + s, xx + s] - ii[yy, xx + s] - ii[yy + s, xx] + ii[yy, xx] == 0:
                dd = (yy + s / 2 - h / 2) ** 2 + (xx + s / 2 - w / 2) ** 2
                if en is None or dd < en[0]:
                    en = (dd, yy, xx)
    if en is None:
        raise SystemExit('KUSUR: ana kutusunda zemin karesi yok')
    return int(y + en[1]), int(x + en[2])


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--is', dest='is_dir', required=True); ap.add_argument('--ref', required=True); ap.add_argument('--kapi', required=True)
    ap.add_argument('--tani', required=True); ap.add_argument('--json', required=True); ap.add_argument('--isi', default='')
    ap.add_argument('--motor', default=os.environ.get('MOTOR_KOK', '/home/claude/blender'))
    a = ap.parse_args(argv)
    sys.path.insert(0, a.motor)
    import kapi_a as KA, halka_kodla as HK, teslim_jpg as TJ                      # motordaki (bindir.sh) kopyalar: uretimle ayni kod
    s = json.load(open(os.path.join(a.is_dir, 'siparis.json'))); c = s['cift']
    if s.get('isim_duzen') or '&' in s.get('tagline', ''):
        raise SystemExit('KUSUR: isim_duzen / & iceren tagline bu denemede yok (tani girdisi sabit)')
    z = dict(np.load(os.path.join(a.is_dir, f'{c}_alfa.npz'))); K = {str(n): (int(x), int(y)) for (x, y), n in zip(z['_konum'], z['_ad'])}

    def kutu(ad, pay=0):                                                       # siparis_kapi.py kutu ile ayni
        x, y = K[ad]; h, w = z[ad].shape; return max(0, y - pay), min(10800, y + h + pay), max(0, x - pay), min(7200, x + w + pay)
    kapi = json.load(open(a.kapi))['a']; tani = json.load(open(a.tani))
    if kapi.get('kaynak') != 'png' or 'ana_ort' not in kapi:
        raise SystemExit(f'KUSUR: KAPI json HALKA_DUZELT=1 (png) kapi a degil: {str(kapi)[:200]}')
    taban, esik = float(kapi['ana_ort']), int(kapi['kume_esik'])
    s_or = float(tani['bolge']['sembol']['piksel_orani'])
    kenar = int(math.ceil(math.sqrt(2 * esik))); kenar += kenar % 2
    de00 = de00_yukle(a.motor); ref_alfa = os.environ.get('REF_ALFA')
    png = KA.png_yolu(a.is_dir, c)
    R = np.asarray(Image.open(a.ref).convert('RGB')).astype(np.int16)
    Q8 = np.asarray(Image.open(png).convert('RGB'))                           # bellek: kayan nokta kopya yalniz kusur basina (G), kodlamadan sonra silinir
    ag = TJ.zemin_maskesi(Q8.shape, z, [])
    y0, y1, x0, x1 = kutu('ana'); sm = z['ana'] > 127; ly, lx = zemin_kare(z, K, kenar)
    log(c, 'taban (KAPI yeni ana_ort)', taban, 'kume_esik', esik, 'kenar', kenar, 'sembol_orani (TANI)', s_or, 'leke/blok yeri (x, y)', [lx, ly])
    td = tempfile.mkdtemp(prefix='kusur_'); sonuc = dict(cift=c, taban=taban, kume_esik=esik, kenar=kenar, sembol_orani=s_or, leke_yeri=[lx, ly], kusurlar={})
    try:
        for ad in KUSURLAR:
            bilgi = {}; jpeg_yalniz = ad.startswith('jpeg_')
            if ad.startswith('renk_dE'):
                G, bilgi = renk_kaydir(Q8.astype(np.float32), z, K, de00, float(ad[-1]))
            else:
                G = Q8.astype(np.float32)
            if ad == 'leke':
                G[ly:ly + kenar, lx:lx + kenar] += 15
            elif ad == 'kayma_2px':
                B_ = G[y0:y1, x0:x1]; S2 = B_.copy(); S2[:, 2:] = B_[:, :-2]
                al = z['ana'][: y1 - y0, : x1 - x0] > 0; m = cv2.dilate((al | np.roll(al, 2, 1)).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
                B_[m] = S2[m]; del S2
            P8 = Q8 if (ad == 'temiz' or jpeg_yalniz) else np.clip(np.rint(G), 0, 255).astype(np.uint8)   # yeni kodun PNG'si (kaynak_yaz yuvarlamasi)
            if ad == 'jpeg_kanal_+1':                                          # bundan sonrasi YALNIZ JPEG girdisi (P8 = temiz PNG)
                G[..., 0] += 1
            elif ad == 'jpeg_blok':
                G[ly:ly + kenar // 2, lx:lx + kenar] += 20; G[ly + kenar // 2:ly + kenar, lx:lx + kenar] -= 20
            elif ad == 'jpeg_sembol_+4':
                G[y0:y1, x0:x1] += 4 * (z['ana'][: y1 - y0, : x1 - x0].astype(np.float32) / 255)[..., None]
            elif ad == 'jpeg_ana_daginik_30':
                rr = np.random.default_rng(7); mm = rr.random((y1 - y0, x1 - x0)) < 0.004
                G[y0:y1, x0:x1][mm] += np.where(rr.random(int(mm.sum())) < 0.5, -30, 30).astype(np.float32)[:, None]
            # --- beklenen (kodlamadan ONCE) ---
            fark = np.abs(P8[y0:y1, x0:x1].astype(np.int16) - Q8[y0:y1, x0:x1].astype(np.int16)).max(2)
            if ad.startswith('renk_dE'):
                dS = float(fark[sm[: y1 - y0, : x1 - x0]].mean()); bek = dict(ana_ort=round(taban + s_or * dS, 3), sembol_ham_fark=round(dS, 3),
                                                                             formul='taban + sembol_orani x sembol ham fark', **bilgi)
            elif ad in ('leke', 'kayma_2px'):
                bek = dict(ana_ort=round(taban + float(fark.mean()), 3), kusur_px_fark_gt10=int((fark > 10).sum()), kume_esik=esik,
                           formul='taban + kutu ham fark ortalamasi; kume = kusurun |fark| > 10 piksel sayisi')
            elif ad == 'jpeg_kanal_+1':
                bek = dict(kod_karo_max='~1 + temiz', esik=KA.KOD_KARO, ana_ort=taban)
            elif ad == 'jpeg_blok':
                bek = dict(kod_kume_px=kenar * kenar, kume_esik=esik, ana_ort=taban)
            elif ad == 'jpeg_sembol_+4':
                bek = dict(kod_karo_max='~4', esik=KA.KOD_KARO, ana_ort=taban, not_='yalniz JPEG; sembol +4')
            elif ad == 'jpeg_ana_daginik_30':
                bek = dict(kod_ana_p999='~30', esik=KA.KOD_ANA_P999, kod_p999_tum='<= 10 beklenebilir', ana_ort=taban, not_='yalniz JPEG; %0.4 ana kutusu pikseli +-30')
            else:
                bek = dict(ana_ort=taban)
            log(ad, 'BEKLENEN (kodlama oncesi)', json.dumps(bek))
            del fark
            jy = os.path.join(td, 'k.jpg')
            HK.ycc_kaydet(G, jy, np.random.default_rng(11), agirlik=ag); del G
            J = np.asarray(Image.open(jy).convert('RGB')).astype(np.int16); os.remove(jy)
            eski = KA.olc(J, R, z, kutu, ref_alfa)
            PA = P8.astype(np.int16)
            if P8 is not Q8:
                del P8
            yeni = KA.olc(PA, R, z, kutu, ref_alfa); yeni['a_png_PASS'] = yeni['PASS']
            yeni.update(KA.kodlayici(J, PA, yeni['kume_esik'], ana=(y0, y1, x0, x1))); yeni['PASS'] = bool(yeni['a_png_PASS'] and yeni['kod_PASS'])
            if a.isi:                                                          # kucuk isi haritasi (yeni: PNG - REF, ana kutusu; yalniz Drive)
                db = np.zeros((y1 - y0, x1 - x0), np.float32)
                for ch in range(3):
                    db = np.maximum(db, np.abs(cv2.GaussianBlur((PA[y0:y1, x0:x1, ch] - R[y0:y1, x0:x1, ch]).astype(np.float32), (0, 0), 2)))
                k = 800 / max(db.shape)
                Image.fromarray(cv2.resize(np.clip(db * 60, 0, 255).astype(np.uint8), (int(db.shape[1] * k), int(db.shape[0] * k)), interpolation=cv2.INTER_AREA)).save(
                    f'{a.isi}_{ad}.png')
                del db
            del J, PA
            sonuc['kusurlar'][ad] = dict(beklenen=bek, eski=eski, yeni=yeni)
            log(ad, 'SONUC', json.dumps(dict(eski_ana_ort=eski['ana_ort'], eski=('PASS' if eski['PASS'] else 'FAIL'), eski_kume=eski['kume_px'], eski_p999=eski['ana_p999'],
                                             yeni_ana_ort=yeni['ana_ort'], yeni_kapi_a=('PASS' if yeni['a_png_PASS'] else 'FAIL'), yeni_kume=yeni['kume_px'],
                                             yeni_p999=yeni['ana_p999'], kod=('PASS' if yeni['kod_PASS'] else 'FAIL'),
                                             karo=yeni.get('kod_karo_max'), ana_p999=yeni.get('kod_ana_p999'), kod_p999=yeni['kod_p999'], kod_kume=yeni['kod_kume_px'],
                                             bilgi_kod_ort=[yeni.get('bilgi_kod_ort_R'), yeni.get('bilgi_kod_ort_G'), yeni.get('bilgi_kod_ort_B')],
                                             yeni=('PASS' if yeni['PASS'] else 'FAIL'))))
            json.dump(sonuc, open(a.json, 'w'), indent=1)
    finally:
        shutil.rmtree(td, ignore_errors=True)
    try:
        import resource
        log('TEPE_RSS_MB', round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024))
    except ImportError:
        pass
    return 0


if __name__ == '__main__':
    sys.exit(main())
