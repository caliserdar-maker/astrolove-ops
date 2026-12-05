"""Yazi merkezi BAGIMSIZ goruntu olcusu (Merkez 29 Kas karar (a); inceleme W03 1. tur bulgu 1: kapi d degistir'in kendi ekseniyle yazdigi alani
okuyordu). Yalniz cikti goruntusunu okur; degistir.py'nin hicbir ic degerini kullanmaz.
Poster kutusu basina:
  altin maskesi: R - B > ESIK_RB (lacivert / siyah / beyaz / parsomen zeminde altin ve kahve murekkep R > B);
  HALKA: kutuya gore genis (>= 0.45 kutu eni) ve ince (doluluk < 0.05) en genis bilesen + ayni cembere oturan ince parcalar -> cember uydurma (Kasa) -> 2 tur ayiklama -> cx;
  SEMBOL: halka disi en buyuk alanli bilesen; YAZI SATIRLARI: sembol altindaki bilesenler y cakismasiyla satirlara; satir alani < %0.4 sembol
  alani olan satirlar (yildiz) atilir; satir icinde yukseklik < 0.4 satir en buyugu bilesenler (yildiz, nokta) merkez hesabina girmez.
  Harf satiri = en az 4 bilesen (yildiz satirlari 1-2). Son harf satiri = mesaj, sondan ikinci = isimler (+ sonsuz); ustundekiler burc isaretleri (bir isaret birden cok satira bolunebilir).
Cikti: her kutu icin halka_cx, isimler / mesaj merkez_x ve sapma (merkez - halka_cx) px; kutu eni ile oran.
W06 K3 SABLON BANDI (Merkez 5 Ara, KARARLAR_20261205_59; yalniz --w06-sablon ile ve YALNIZ galeri W06_GENEL kutu 3 (Pure White, acik)
  normal yol "halka bulunamadi" dediginde): ayni halka maskesinde (R - B > ESIK_HALKA) TAMAMI sablon cemberinin +-W06_BANT px bandinda kalan ve
  ortanca uzakligi normal yoldaki parca kosulunu (< max(3, 0.02 r)) saglayan >= 20 px bilesenler (banda kismen giren yazi / yildiz / sembol
  bilesenleri tumden disarida: halka disi piksel uydurmaya girmez) -> ayni Kasa uydurma + ayni 2 tur ayiklama. DUR kosullari (hata kalir):
  parca yok, ayiklama sonrasi < 50 piksel, aci kapsamasi < W06_KAPSAMA_MIN derece, uydurma sablondan herhangi bir parametrede > W06_SABLON_PAY px
  (kutu / halka kaymasi). Yazi olcusu normal yolun yazi bolumuyle (ayni fonksiyon), uydurulan cemberle. Sablon ayrik (hold-out) yontemle olculdu:
  scripts/galeri_yeni_altin/w06_sablon_olc.py (egitim = 76 PW PNG kutusunun cift sirali yarisi; dogrulama = diger yari + galeri JPEG'leri).
  Normal yolun buldugu kutularda hicbir sey degismez; W09 ve diger kutular bu yola girmez.
Kullanim: python yazi_merkez.py --girdi DIR --is IS.json [--ek _YENI_TUM_ALTIN.jpg] [--w06-sablon] --rapor YAZI_MERKEZ.json
"""
import argparse, json, os, sys
import numpy as np, cv2
from PIL import Image

ESIK_RB = 35          # yazi / sembol maskesi
ESIK_HALKA = 15       # halka maskesi: acik zeminli eski galeride (PW) halka ince ve soluk, R - B 15-40 (ARIES_CANCER W09_PW olcumu)
# W06 k3 sablon bandi (yukarida). Sablon = egitim yarisinda (38 PW PNG kutusu) bu yontemin uydurmalarinin ortancasi (w06_sablon_olc.py).
W06_SABLON = (213.08, 220.10, 157.99)     # [cx, cy, r] kutuya gore (W06_GENEL k3 kutusu 2043, 497, 2470, 1052)
W06_BANT = 6
W06_SABLON_PAY = 1.0
W06_KAPSAMA_MIN = 180                       # derece (1 derecelik dilim); olculen en az: rapor (w06_sablon_olc.py)
W06_EK, W06_KUTU = '_W06_GENEL.jpg', 3


def kasa(x, y):
    A = np.c_[2 * x, 2 * y, np.ones_like(x)]
    b = x * x + y * y
    c, *_ = np.linalg.lstsq(A, b, rcond=None)
    cx, cy = c[0], c[1]
    return float(cx), float(cy), float(np.sqrt(c[2] + cx * cx + cy * cy))


def olc(crop):
    a = np.asarray(crop.convert('RGB')).astype(np.int16)
    h, w = a.shape[:2]
    mh = ((a[..., 0] - a[..., 2]) > ESIK_HALKA).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(mh, 8)
    # halka: en genis INCE bilesen (doluluk < 0.05; sembol parcalari 0.10+) ile basla; ayni cembere oturan diger ince parcalar eklenir
    ince = [i for i in range(1, n) if st[i, 2] >= 0.45 * w and st[i, 4] / max(1, st[i, 2] * st[i, 3]) < 0.05]
    if not ince:
        return dict(hata='halka bulunamadi')
    h0 = max(ince, key=lambda i: st[i, 2])
    ys, xs = np.where(lab == h0)
    cx, cy, r = kasa(xs.astype(float), ys.astype(float))
    hp = [h0]
    for i in range(1, n):
        if i == h0 or st[i, 4] / max(1, st[i, 2] * st[i, 3]) >= 0.05 or st[i, 4] < 20:
            continue
        yi, xi = np.where(lab == i)
        if np.median(np.abs(np.hypot(xi - cx, yi - cy) - r)) < max(3.0, 0.02 * r):
            hp.append(i)
    ys, xs = np.where(np.isin(lab, hp))
    cx, cy, r = kasa(xs.astype(float), ys.astype(float))
    for _ in range(2):
        d = np.abs(np.hypot(xs - cx, ys - cy) - r)
        k = d < max(3.0, 0.03 * r)
        if k.sum() < 50:
            return dict(hata='halka uydurma')
        xs, ys = xs[k], ys[k]; cx, cy, r = kasa(xs.astype(float), ys.astype(float))
    halka_m = cv2.dilate(np.isin(lab, hp).astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)
    return _yazi(a, cx, cy, r, halka_m)


def _yazi(a, cx, cy, r, halka_m):
    """yazi / sembol olcusu, verilen halka (cx, cy, r) ve halka piksel maskesiyle (normal yol ve W06 sablon bandi ayni fonksiyon)"""
    h, w = a.shape[:2]
    m = (((a[..., 0] - a[..., 2]) > ESIK_RB) & ~halka_m).astype(np.uint8)       # yazi / sembol: halka pikselleri disinda
    n, lab, st, _ = cv2.connectedComponentsWithStats(m, 8)
    hp = []
    diger = list(range(1, n))
    if not diger:
        return dict(hata='sembol yok', halka=[cx, cy, r])
    s = max(diger, key=lambda i: st[i, 4])
    s_alt = st[s, 1] + st[s, 3]
    alt = [i for i in diger if st[i, 1] > s_alt and st[i, 4] >= 3]
    alt.sort(key=lambda i: st[i, 1])
    sat = []
    for i in alt:
        if sat and st[i, 1] <= sat[-1]['y1'] + 0.012 * h:
            sat[-1]['i'].append(i); sat[-1]['y1'] = max(sat[-1]['y1'], st[i, 1] + st[i, 3])
        else:
            sat.append({'i': [i], 'y1': st[i, 1] + st[i, 3]})
    sat = [q for q in sat if sum(st[i, 4] for i in q['i']) >= 0.004 * st[s, 4]]
    if len(sat) < 3:
        return dict(hata=f'yazi satiri {len(sat)} < 3', halka=[round(cx, 1), round(cy, 1), round(r, 1)])

    def merkez(ids):
        # yildiz / nokta ayiklama: alan < %25 satir ortanca alani VE yukseklik < %60 en buyuk (kucuk harf "n" gibi x-yuksekligi harfler
        # alan olcutuyle kalir; LIBRA_VIRGO W09 olcumunde yalniz yukseklik olcutu son "n"yi dusurmustu: -19.9 px hatali)
        hm = max(st[i, 3] for i in ids); am = float(np.median([st[i, 4] for i in ids]))
        k = [i for i in ids if st[i, 4] >= 0.25 * am or st[i, 3] >= 0.6 * hm]
        x0 = min(st[i, 0] for i in k); x1 = max(st[i, 0] + st[i, 2] for i in k)
        y0 = min(st[i, 1] for i in k); y1 = max(st[i, 1] + st[i, 3] for i in k)
        return (x0 + x1) / 2, [int(x0), int(y0), int(x1), int(y1)], len(ids) - len(k)

    r_ = dict(halka=[round(cx, 1), round(cy, 1), round(r, 1)], kutu_eni=w, satir=len(sat))
    # isimler = sondan ikinci HARF satiri (>= 4 bilesen), mesaj = son harf satiri (burc isareti iki satira bolunebiliyor: Kova dalgalari, AQUARIUS_LIBRA W06 k3)
    yazi = [q for q in sat if len(q['i']) >= 4]          # harf satirlari; yildiz satirlari 1-2 bilesen
    if len(yazi) < 2:
        return dict(hata=f'yazi satiri {len(yazi)} < 2', halka=[round(cx, 1), round(cy, 1), round(r, 1)])
    for ad, ids in (('isimler', yazi[-2]['i']), ('mesaj', yazi[-1]['i'])):
        mx, kt, atl = merkez(ids)
        r_[ad] = dict(merkez_x=round(mx, 1), sapma=round(mx - cx, 1), sapma_oran=round((mx - cx) / w, 4), kutu=kt, atlanan_kucuk=atl)
    return r_


def w06_uygun(f, kutu_no, zemin, r_):
    """sablon bandi YALNIZ: galeri W06_GENEL dosyasi, kutu 3, acik zemin, normal yol tam olarak 'halka bulunamadi'"""
    return f.endswith(W06_EK) and kutu_no == W06_KUTU and zemin == 'acik' and r_.get('hata') == 'halka bulunamadi'


def halka_w06_sablon(a, T=W06_SABLON):
    """W06 k3 sablon bandi halka olcusu (dokuman basi). Donus: (cx, cy, r, halka_m, bilgi) ya da (None, ..., bilgi{hata})"""
    mh = ((a[..., 0] - a[..., 2]) > ESIK_HALKA).astype(np.uint8)
    n, lab, st, _ = cv2.connectedComponentsWithStats(mh, 8)
    yy, xx = np.mgrid[:a.shape[0], :a.shape[1]]
    d = np.abs(np.hypot(xx - T[0], yy - T[1]) - T[2])
    hp = []
    for i in range(1, n):
        if st[i, 4] < 20:
            continue
        di = d[lab == i]
        if di.max() <= W06_BANT and np.median(di) < max(3.0, 0.02 * T[2]):
            hp.append(i)
    if not hp:
        return None, None, None, None, dict(hata='w06 sablon: bantta halka parcasi yok')
    ys, xs = np.where(np.isin(lab, hp))
    xs, ys = xs.astype(float), ys.astype(float)
    ham = int(len(xs))
    cx, cy, r = kasa(xs, ys)
    for _ in range(2):                                   # normal yolla ayni ayiklama
        dd = np.abs(np.hypot(xs - cx, ys - cy) - r)
        k = dd < max(3.0, 0.03 * r)
        if k.sum() < 50:
            return None, None, None, None, dict(hata='w06 sablon: uydurma (< 50 piksel)')
        xs, ys = xs[k], ys[k]; cx, cy, r = kasa(xs, ys)
    kap = int(len(np.unique((np.degrees(np.arctan2(ys - cy, xs - cx)) % 360).astype(int))))
    sf = [round(cx - T[0], 3), round(cy - T[1], 3), round(r - T[2], 3)]
    bilgi = dict(halka_yontem='w06_sablon', sablon=list(T), sablon_fark=sf, kapsama=kap, piksel=int(len(xs)), ham_piksel=ham, parca=len(hp))
    if kap < W06_KAPSAMA_MIN:
        return None, None, None, None, dict(bilgi, hata=f'w06 sablon: kapsama {kap} < {W06_KAPSAMA_MIN} derece')
    if max(abs(x) for x in sf) > W06_SABLON_PAY:
        return None, None, None, None, dict(bilgi, hata=f'w06 sablon: uydurma sablondan {sf} (pay {W06_SABLON_PAY})')
    halka_m = cv2.dilate(np.isin(lab, hp).astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)
    return cx, cy, r, halka_m, bilgi


def olc_w06_sablon(crop):
    """normal yol 'halka bulunamadi' dedikten sonra (w06_uygun): sablon bandi + normal yazi olcusu. DUR kosulunda hata 'halka bulunamadi; ...'"""
    a = np.asarray(crop.convert('RGB')).astype(np.int16)
    cx, cy, r, halka_m, bilgi = halka_w06_sablon(a)
    if cx is None:
        return dict(bilgi, hata='halka bulunamadi; ' + bilgi['hata'])
    r_ = _yazi(a, cx, cy, r, halka_m)
    r_.update(bilgi)
    return r_


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--girdi', required=True); ap.add_argument('--is', dest='is_json', required=True)
    ap.add_argument('--ek', default='', help='dosya adina eklenecek son ek (or. _YENI_TUM_ALTIN.jpg); bos = girdi asli')
    ap.add_argument('--w06-sablon', action='store_true', help='yalniz galeri girdisi: W06_GENEL k3 halka bulunamadi -> sablon bandi (DUR kosullari ile)')
    ap.add_argument('--rapor', required=True)
    a = ap.parse_args(argv)
    if a.w06_sablon and a.ek:
        raise SystemExit('DUR: --w06-sablon yalniz galeri girdisinde (--ek ile cikti olcusunde kullanilmaz)')
    R = {}
    for f, kutular in json.load(open(a.is_json)).items():
        yol = os.path.join(a.girdi, f.replace('.jpg', a.ek) if a.ek else f)
        if not os.path.isfile(yol):
            R[f] = dict(hata=f'dosya yok {os.path.basename(yol)}'); continue
        im = Image.open(yol)
        R[f] = []
        for j, (k, z) in enumerate(kutular):
            r_ = olc(im.crop(tuple(k)))
            if a.w06_sablon and w06_uygun(f, j + 1, z, r_):
                r_ = olc_w06_sablon(im.crop(tuple(k)))
            R[f].append(dict(kutu=k, zemin=z, **r_))
    json.dump(R, open(a.rapor, 'w'), indent=1)
    for f, v in R.items():
        print('YAZI_MERKEZ', f, v if isinstance(v, dict) else [(x.get('isimler', {}).get('sapma'), x.get('mesaj', {}).get('sapma'), x.get('hata')) for x in v])
    return 0


if __name__ == '__main__':
    sys.exit(main())
