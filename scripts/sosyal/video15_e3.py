#!/usr/bin/env python3
# v5e3 (Merkez 11 Ara karari c): yerel muzik_aday_20261210_v2/yolA_video/video_e3.py (sha256 e1f0323fbb15b599, 8 kare devir duzeltmesi dahil) ile birebir; tek fark esles kaydi modulu adi.
"""15 sn poster videosu: ilk ve son kare = kapak, krem acilis yok (Serdar karari 9-10 Ara 2026, Merkez gorevi).

Kaynak: mevcut 24 sn video (720 kare, 30 fps, 1080x1920). Olcum (3a6e0a0aab524f34.mp4, cv2):
  kare 0-36 krem acilis, 37-44 gecis, 45 ilk tam lacivert kare; bitis karti 360'tan (12.0 sn) itibaren tam ve duragan.
  "Two signs / Your shared symbol" (ust yazi, satir 264-420) kaynak 45-75 tam, 76-99 soner.
  Isimler + "Your names, your message" (alt yazi, satir 1110-1310) kaynak 112-178 tam, 118-160 duragan.
  Kaynak 75 ile 140 satir 1080-1110 ve 1320 alti arka planda ayni (ortalama fark < 1, p99.9 <= 5).
  Duvarda poster: kaynak 204-222 belirir, 222-289 duvar isigi acilir + uzaklasma, 290-310 duragan, 311-330 lacivertle soner.
Cikti v5 (450 kare = 15.0 sn; Serdar 10 Ara: "alttaki yazi gec gorunuyor, iki yazi ayni anda girsin ve sonsun, en az 4 sn;
8. saniyedeki gecis cok sert, tum gecisler ayni yumusaklikta"):
  B = yazi sahnesi: kaynak 75 (ust yazi + sembol) satir < 1080, kaynak 140 (alt yazi) satir >= 1100, 1080-1100 yumusak dikis.
  Iki yazi ayni katmanda: ayni giris karesi, ayni cikis karesi, ayni gecis suresi (yapi geregi).
  0-17    kapak (0.6 sn)
  18-53   kapak -> B capraz gecis (1.2 sn)
  54-173  B tam (4.0 sn)
  174-209 B -> duvarda poster capraz gecis (1.2 sn); poster katmani kaynak 228 -> 310, 132 karede yavas (duvar isigi yavasca acilir) (kesirli, iki kare harmani)
  210-269 duvarda poster (2.0 sn)
  270-305 poster -> lacivert (kaynak 330 sabit) capraz gecis (1.2 sn)
  306-398 kaynak 330-422 (Make it yours kaynagin kendi belirmesiyle; v4 ile ayni)
  399-434 kaynak 423-458 -> kapak capraz gecis (1.2 sn; v4 ile ayni)
  435-449 kapak (0.5 sn); son kare = kapak
Tum capraz gecisler 36 kare, smootherstep (bas/son hiz ve ivme 0).
Kullanim:
  video15_e3.py --kaynak K.mp4 --kapak K.jpg --raw - [zamanlama]         # ham BGR kareleri stdout'a (ffmpeg'e boru)
  video15_e3.py --kaynak K.mp4 --kapak K.jpg --kareler DIR [zamanlama]   # yerel kontrol: secili kareler JPG + olcum json
"""
import argparse, json, os, sys
import numpy as np, cv2

# E3 muzigine gore yeniden zamanlama (Merkez karari a, 10 Ara 2026). Varsayilanlar v5'i birebir uretir.
#   --kes K   : v5 planinin ilk K karesi (duragan kapak) cikmaz -> her an K/30 sn erken
#   --kaydir D: poster->lacivert gecisi ve "Make it yours" kaynagi D kare erken (P_CIK, MIY_BAS)
#   --toplam T: cikti kare sayisi (sonda kapak bekler)
_ap = argparse.ArgumentParser(add_help=False)
_ap.add_argument('--kes', type=int, default=0); _ap.add_argument('--kaydir', type=int, default=0); _ap.add_argument('--toplam', type=int, default=450)
_ap.add_argument('--bgir_kaydir', type=int, default=0); _ap.add_argument('--s335', type=int, default=0); _ap.add_argument('--son_kaydir', type=int, default=0); _ap.add_argument('--esles', type=int, default=0)
_ap.add_argument('--cift')
_g, _ = _ap.parse_known_args()
CIFT = _g.cift   # esles: kaynak 204 sembol imzasi tablosunun anahtari (data/sosyal/video15_e3_sembol204.json)
KES, KAYDIR, BGK, S335, SONK, ESLES = _g.kes, _g.kaydir, _g.bgir_kaydir, _g.s335, _g.son_kaydir, _g.esles
#   --bgir_kaydir B: kapak->yazi gecisi B kare erken (hareket 1. kareden)
#   --s335 1: poster->lacivert gecis hedefi kaynak 335 (poster tam sonmus); v5'teki S330 'dur-kalk' kusurunu giderir
#   --s335 2: lacivert hedefi yavaslatilmis kaynak: P_CIK..MIY_BAS+5 boyunca 330 -> 336 kesirli (7 karelik durma ve hayalet izi gider; 2. inceleme 10 Ara)
#   --esles 1: yazi karti -> duvardaki tablo ESLESEN GECIS (Serdar 10 Ara): kart son ITME karede ozgun sembole yaklasir
#     (B sembolu kaynak 204'teki sembolle ayni yer/boy olur; olcek ECC ile olculur), capraz gecis boyunca iki katmanin sembolu ust uste ve
#     ekranda sabit; tablo katmani kaynak 204'ten (sembol tek, tablo cevresinde belirir) baslar, sonra kaynagin kendi geri acilisi.
#   --son_kaydir S: son gecis (Make it yours -> kapak) S kare gec (gecis ortasi muzigin son akor vurgusuna)
N, GEC = _g.toplam + KES, 36
B_GIR, B_CIK, P_CIK, MIY_BAS, SON_GEC_BAS, SON_KAPAK = 18 - BGK, 174, 270 - KAYDIR, 306 - KAYDIR, 399 + SONK, 435 + SONK
POSTER_T0, POSTER_T1 = (204.0 if ESLES else 228.0), 310.0
ZEMIN_DISI_ESIK, SEMBOL_OLCUM = 0, {}   # olcum: LEO_LIBRA, VIRGO_VIRGO, AQUARIUS_PISCES (12 Ara, tani)
ARTIK_ESIK = 0     # sembol artigi kapisi (12 Ara inceleme ORTA, Merkez KARARLAR 66); 78 olcumu kosu 48687066122: 78/78 artik 0, zemin disi 0
BIL_R, KUCUK_ORAN = 9, 0.10   # maske kaynagi denetimi (12 Ara delta inceleme ORTA-2): 9 px elipsle birlesen bilesenler; en buyugun
#                               %10'undan kucuk bilesen = sembol disi altin (harf, isaret) -> DUR. Sembol 2 buyuk parcali olabilir (LEO_LIBRA %23).
G204_KUTU = (520, 1000, 250, 830)   # y0, y1, x0, x1: kaynak 204 sembol kutusu (maske kaynagi; ek.hmaske_yap ayni kutu)
SEMBOL204 = None   # None: data/sosyal/video15_e3_sembol204.json okunur (testler sozluk verir)
SEMBOL_JSON = None  # --kareler verilince <kareler>/sembol.json: kapi kararindan ONCE yazilir (DUR olsa da deger kalir)
ITME, DEVIR = 30, 8                            # esles: sembol buyume suresi ve ondan onceki durgun devir (kare)           # poster katmani kaynak zamani, cikti B_CIK..MIY_BAS-1 boyunca dogrusal
UST_SATIR, ALT_SATIR = (240, 420), (1100, 1320)  # yazi olcum bolgeleri
DIKIS = (1080, 1100)                           # B dikis bandi
SABIT = (75, 120, 140, 204) + tuple(range(330, 338))                 # onceden okunan kaynak kareleri


def ease(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * x * (x * (6 * x - 15) + 10)


def poster_t(f):
    return round(POSTER_T0 + (f - B_CIK) * (POSTER_T1 - POSTER_T0) / (MIY_BAS - 1 - B_CIK), 3)


def plan(f):
    """cikti karesi -> [(katman, agirlik)]; katman: 'kapak' | 'B' | kaynak zamani (float, kesirli ise harman)."""
    e = lambda bas: ease((f - bas + 1) / (GEC + 1))
    if f < B_GIR:
        return [('kapak', 1.0)]
    if f < B_GIR + GEC:
        return [('kapak', 1 - e(B_GIR)), ('B', e(B_GIR))]
    if f < B_CIK:
        if ESLES and f >= B_CIK - ITME - DEVIR:
            # once DEVIR karede sembol DURURKEN ozgun B'den sembol katmanina devir (e=0), sonra ITME karede buyume
            # (11 Ara inceleme: devir ile buyume ust uste binince 131-135'te cift kontur ve kolay giris kaybi)
            j = f - (B_CIK - ITME - DEVIR)
            if j < DEVIR:
                g = (j + 1) / (DEVIR + 1)
                return [('B', 1 - g), (('Bs', 0.0), g)]
            return [(('Bs', ease((j - DEVIR + 1) / (ITME + 1))), 1.0)]
        return [('B', 1.0)]
    if f < B_CIK + GEC:
        return [(('Bs', 1.0) if ESLES else 'B', 1 - e(B_CIK)), (poster_t(f), e(B_CIK))]
    if f < P_CIK:
        return [(poster_t(f), 1.0)]
    lt = lambda f: ('L', 330 + 6 * (f - P_CIK) / (MIY_BAS + 6 - P_CIK))  # yavas lacivert hedefi (s335=2)
    if f < MIY_BAS:
        return [(poster_t(f), 1 - e(P_CIK)), (lt(f) if S335 == 2 else 'S335' if S335 else 'S330', e(P_CIK))]
    k = 330 + (f - MIY_BAS)
    if S335 == 2 and k <= 335:
        return [(lt(f), 1.0)]
    if S335 and k <= 335:
        return [('S335', 1.0)]
    if f >= SON_GEC_BAS + GEC:
        return [('kapak', 1.0)]
    if f < SON_GEC_BAS:
        return [(float(k), 1.0)]
    if f < SON_KAPAK:
        return [(float(k), 1 - e(SON_GEC_BAS)), ('kapak', e(SON_GEC_BAS))]
    return [('kapak', 1.0)]


def kaynak_akis(yol):
    """Kaynak kareleri sirayla (bellekte tek kare); 720 kare, 1080x1920 degilse DUR."""
    cap = cv2.VideoCapture(yol)
    n = int(cap.get(cv2.CAP_PROP_FRAME_COUNT)); w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)); h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    if (n, w, h) != (720, 1080, 1920):
        sys.exit(f'DUR: kaynak 720 kare 1080x1920 degil ({n}, {w}x{h})')
    i = 0
    while True:
        ok, fr = cap.read()
        if not ok:
            break
        yield i, fr
        i += 1
    if i != 720:
        sys.exit(f'DUR: kaynaktan {i} kare okundu')


def sabit_kareler(yol):
    s = {}
    for i, fr in kaynak_akis(yol):
        if i in SABIT:
            s[i] = fr.astype(np.float32)
    return s


def b_sahnesi(s):
    """Ust yazi + sembol kaynak 75'ten, alt yazi kaynak 140'tan; dikis bandinda dogrusal gecis."""
    a, b = s[75], s[140]
    y0, y1 = DIKIS
    w = np.zeros((1920, 1, 1), np.float32)
    w[y0:y1, 0, 0] = (np.arange(y0, y1) - y0 + 0.5) / (y1 - y0)
    w[y1:] = 1.0
    if float(np.abs(a[y0:y1] - b[y0:y1]).mean()) > 2.0:
        sys.exit('DUR: dikis bandinda kaynak 75 ve 140 arka plani farkli')
    m = a.reshape(-1, 3).mean(0)
    if not (m[2] < 20 and m[0] > 20):
        sys.exit(f'DUR: kaynak 75 lacivert degil BGR={m}')
    return a * (1 - w) + b * w


def kart_maske_kaynagi(B, g204, W):
    """Kartta silinecek altinin kaynagi (maske = bunun 25 px elips genisletmesi): kaynak 204 sembolu W ile karta tasinir.
    (12 Ara oncesi: B'de renk + sabit kutu 560-940 x 330-740; uzun burc adinin harfini de aliyordu.)"""
    return (cv2.warpAffine(g204.astype(np.float32), W, (1080, 1920), flags=cv2.INTER_LINEAR) > 0.5).astype(np.uint8)


def maske_kaynak_denetim(g):
    """Maskeden bagimsiz: maske kaynagindaki altin bilesenleri (BIL_R ile birlestirilmis). Doner: (kucuk bilesen piksel listesi, buyuk bilesen listesi).
    Kucuk = en buyugun KUCUK_ORAN'indan az altin pikseli = sembol disi (harf/isaret); varsa maske onu da siler."""
    n, et = cv2.connectedComponents(cv2.dilate(g, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (BIL_R, BIL_R))), connectivity=8)
    say = np.bincount(et[g > 0].ravel(), minlength=n)[1:]
    say = sorted((int(x) for x in say if x > 0), reverse=True)
    if not say:
        return [], []
    return [x for x in say if x < KUCUK_ORAN * say[0]], [x for x in say if x >= KUCUK_ORAN * say[0]]


def sembol204_tablo():
    if SEMBOL204 is not None:
        return SEMBOL204
    return json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'data', 'sosyal', 'video15_e3_sembol204.json'), encoding='utf8'))['cift']


def harf_mesafeleri(aB, gBs):
    """Bilgi (delta inceleme 3. tur ORTA-A olcumu): kartta sembol disi altin bilesenleri (>= 4 px; harf/isaret) arasi en kucuk
    uzaklik ve sembole (gBs) en kucuk uzaklik, px. Doner: (harf_sembol_min, harf_arasi listesi)."""
    n, et, st, _ = cv2.connectedComponentsWithStats(aB, connectivity=8)
    sem = set(int(x) for x in np.unique(et[cv2.dilate(gBs, np.ones((5, 5), np.uint8)) > 0])) - {0}
    harf = [i for i in range(1, n) if i not in sem and st[i, 4] >= 4]
    dts = cv2.distanceTransform((1 - gBs).astype(np.uint8), cv2.DIST_L2, 5)
    hs = round(float(min(dts[et == i].min() for i in harf)), 1) if harf else None
    hk = set(harf); ara = []
    for i in harf:
        x, y, w, h = st[i, :4]; x0, y0 = max(x - 30, 0), max(y - 30, 0)
        e = et[y0:y + h + 30, x0:x + w + 30]
        o = (e > 0) & (e != i) & np.isin(e, list(hk))
        if o.any():
            d = cv2.distanceTransform((e != i).astype(np.uint8), cv2.DIST_L2, 5); ara.append(round(float(d[o].min()), 1))
    return hs, ara


def sembol_katmanlari(B, s204):
    """Kart (B) sabit kalir, ozgun sembol yerinde buyur (kaynagin 172-204 dili). Doner: W (204 -> B sembol afini),
    kart_zemin (B, sembolu silinmis), D (kaynak 204 sembol farki = 204 - 204 zemini; 204 koordinatinda)."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import video15_esles_kayit as ek
    u8 = lambda x: np.clip(x + 0.5, 0, 255).astype(np.uint8)
    s0 = 0.6743; ilk = np.array([[s0, 0, 542.0 - s0 * 542.5], [0, s0, 756.7 - s0 * 751.0]])
    W, cc = ek.kayit(u8(s204), u8(B), ilk)   # x_B = A x_204 + b
    if cc < 0.98:
        sys.exit(f'DUR: kart-tablo sembol kaydi zayif cc={cc:.4f}')
    # 12 Ara duzeltmesi (78 kosusu 48675102647, AQUARIUS_PISCES): kart maskesi B'de renk + sabit kutuyla aliniyordu; uzun burc adinda
    # (AQUARIUS) harf kutuya girip siliniyordu. Simdi kart maskesi kaynak 204 sembolunun W ile karta tasinmis halidir (yalniz sembol).
    altin = lambda fr: ((fr.astype(np.float32)[..., 2] - fr.astype(np.float32)[..., 0]) > 40).astype(np.uint8)
    gen = lambda m, r: cv2.dilate(m, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (r, r)))
    y0, y1, x0, x1 = G204_KUTU
    g204 = np.zeros((1920, 1080), np.uint8); g204[y0:y1, x0:x1] = altin(s204)[y0:y1, x0:x1]
    gBs = kart_maske_kaynagi(B, g204, W)
    mB = gen(gBs, 25); m204 = gen(g204, 25)  # golge dahil
    # maskeden bagimsiz kapi (delta inceleme ORTA-2): maske kaynaklari (kart: gBs, tablo: g204) yalniz sembol bilesenleri icermeli.
    # Kaynak bir harfi icine alirsa asagidaki iki olcum (maskeye gore) 0 cikar; bu denetim yakalar (eski maske AQUARIUS_PISCES, LEO_SAGITTARIUS: DUR).
    kk_B, bb_B = maske_kaynak_denetim(gBs); kk_204, bb_204 = maske_kaynak_denetim(g204)
    # 3. tur ORTA-A: goreli boyut kurali birlesen harfleri (bitisik iki harf, sembole bitisik harf) kacirir. Cift basina olculmus sabit
    # imza (78 kosusu 48697759925; bilesen piksel sayilari birebir) ile karsilastirilir: tek piksel fark DUR.
    imza = sorted(kk_204 + bb_204, reverse=True); bek = sembol204_tablo().get(CIFT) if CIFT else None
    # kart maske kaynagi, kaynak 204 sembolunun W ile tasinmis halinin 5 px cevresinde kalmali (kaynak fonksiyonundan bagimsiz yeniden hesap)
    ref = (cv2.warpAffine(g204.astype(np.float32), W, (1080, 1920), flags=cv2.INTER_LINEAR) > 0.5).astype(np.uint8)
    kart_kaynak_disi = int((gBs & (1 - gen(ref, 11))).sum())
    # kapi: kart zemininde sembol DISI altin (yazi, burc isareti) silinmez. Sembolden 7 px'ten uzak olup mB icinde kalan B altin pikseli
    aB = altin(B)
    disi = int((aB & mB & (1 - gen(gBs, 15))).sum())
    # ters yon (sembol artigi): kartta maskenin DISINDA kalip maske kenarina degen altin bilesen = silinmeyen sembol parcasi
    # (204'te olmayan ince kol vb.). Maskeden ayri duran yazi/isaret degmez, sayilmaz.
    n, et = cv2.connectedComponents(aB & (1 - mB), connectivity=8)
    kenar = np.unique(et[(gen(mB, 3) > 0) & (mB == 0)]); kenar = kenar[kenar > 0]
    artik = int(np.isin(et, kenar).sum())
    SEMBOL_OLCUM.update(zemin_disi_altin_px=disi, zemin_disi_esik=ZEMIN_DISI_ESIK, sembol_artigi_px=artik, sembol_artigi_esik=ARTIK_ESIK,
                        sembol_artigi_bilesen=int(len(kenar)), kayit_cc=round(float(cc), 4),
                        maske_kaynagi_kart_kucuk_bilesen=kk_B, maske_kaynagi_kart_buyuk_bilesen=bb_B,
                        maske_kaynagi_204_kucuk_bilesen=kk_204, maske_kaynagi_204_buyuk_bilesen=bb_204, kucuk_oran=KUCUK_ORAN, bil_r=BIL_R,
                        cift=CIFT, sembol204_imza=imza, sembol204_beklenen=bek, kart_kaynak_204_disi_px=kart_kaynak_disi)
    hs, ara = harf_mesafeleri(aB, gBs)
    SEMBOL_OLCUM.update(harf_sembol_min_px=hs, harf_arasi_min_px=min(ara) if ara else None, harf_arasi=sorted(ara))
    if SEMBOL_JSON:
        json.dump(SEMBOL_OLCUM, open(SEMBOL_JSON, 'w'), indent=1)
    hata = []
    if disi > ZEMIN_DISI_ESIK:
        hata.append(f'kart maskesi sembol disi altini siliyor ({disi} piksel > {ZEMIN_DISI_ESIK})')
    if bek is None:
        hata.append(f'kaynak 204 sembol imzasi tabloda yok (cift {CIFT}; --cift verilmeli)')
    elif imza != bek:
        hata.append(f'kaynak 204 sembol imzasi tabloyla ayni degil ({imza} != {bek}): kutuda sembol disi altin ya da kaynak degismis')
    if kart_kaynak_disi:
        hata.append(f'kart maske kaynagi kaynak 204 sembolunun disina tasiyor ({kart_kaynak_disi} piksel)')
    if kk_B or kk_204:
        hata.append(f'maske kaynaginda sembol disi altin bileseni (kart {kk_B}, 204 {kk_204})')
    if artik > ARTIK_ESIK:
        hata.append(f'kartta sembol artigi kaliyor ({artik} piksel > {ARTIK_ESIK})')
    if hata:
        sys.exit('DUR: ' + '; '.join(hata))
    zB = cv2.inpaint(u8(B), mB * 255, 7, cv2.INPAINT_TELEA).astype(np.float32)
    z204 = cv2.inpaint(u8(s204), m204 * 255, 7, cv2.INPAINT_TELEA).astype(np.float32)
    D = (s204 - z204) * cv2.GaussianBlur(m204.astype(np.float32), (0, 0), 3)[..., None]
    kart_zemin = B * (1 - mB[..., None]) + zB * mB[..., None]
    return W, kart_zemin, D


def kart_sembol(kat, e):
    M = (1 - e) * kat['W'] + e * np.eye(2, 3)        # 204 koordinati -> cikti; e=0 B'deki yer/boy, e=1 kaynak 204'teki yer/boy
    return kat['kart_zemin'] + cv2.warpAffine(kat['D'], M, (1080, 1920), flags=cv2.INTER_LINEAR, borderValue=0)


def b_itme_matrisi(B, s204):
    """Kart (B) -> cikti: B'deki ozgun sembolu kaynak 204'teki sembolun yerine ve boyuna tasiyan afin (ECC kaydi, tam itme)."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import video15_esles_kayit as ek
    u8 = lambda x: np.clip(x + 0.5, 0, 255).astype(np.uint8)
    s0 = 0.6743; ilk = np.array([[s0, 0, 542.0 - s0 * 542.5], [0, s0, 756.7 - s0 * 751.0]])
    W, cc = ek.kayit(u8(s204), u8(B), ilk)   # x_B = A x_204 + b
    if cc < 0.98:
        sys.exit(f'DUR: kart-tablo sembol kaydi zayif cc={cc:.4f}')
    A = W[:, :2]; Ai = np.linalg.inv(A)
    return np.hstack([Ai, (-Ai @ W[:, 2])[:, None]])   # x_204 = A^-1 (x_B - b)


def kareler(kaynak, kap, s=None):
    """Cikti karelerini sirayla uretir; kaynak zamanlari artan oldugu icin akisli, sabit katmanlar onceden okunur."""
    s = s or sabit_kareler(kaynak)
    kat = {'kapak': kap.astype(np.float32), 'B': b_sahnesi(s), 'S330': s[330], 'S335': s[335]}
    if ESLES:
        kat['W'], kat['kart_zemin'], kat['D'] = sembol_katmanlari(kat['B'], s[204])
    akis = kaynak_akis(kaynak)
    son, onceki_kare = None, None
    for f in range(KES, N):
        top = np.zeros((1920, 1080, 3), np.float32)
        for k, w in plan(f):
            if w <= 0:
                continue
            if isinstance(k, str):
                top += kat[k] * w
                continue
            if isinstance(k, tuple) and k[0] == 'Bs':  # kart sabit, ozgun sembol yerinde buyur: kart_zemin + sembol farki (kaynak 204) M(e) ile
                top += kart_sembol(kat, k[1]) * w
                continue
            if isinstance(k, tuple):  # ('L', kaynak zamani): onceden okunmus 330-337 karelerinden kesirli harman
                a = int(np.floor(k[1])); x = k[1] - a
                top += (s[a] * (1 - x) + (s[a + 1] * x if x > 1e-9 else 0)) * w
                continue
            a = int(np.floor(k)); kes = float(k) - a
            gerek = a + 1 if kes > 1e-6 else a
            while son is None or son[0] < gerek:
                onceki_kare, son = son, next(akis)
            if kes > 1e-6:
                if onceki_kare is None or onceki_kare[0] != a or son[0] != a + 1:
                    sys.exit(f'DUR: harman icin kareler yok {k}')
                fr = onceki_kare[1].astype(np.float32) * (1 - kes) + son[1].astype(np.float32) * kes
            elif son[0] == a:
                fr = son[1].astype(np.float32)
            elif onceki_kare is not None and onceki_kare[0] == a:
                fr = onceki_kare[1].astype(np.float32)
            else:
                sys.exit(f'DUR: kaynak sirasi bozuk {son[0]} != {k}')
            top += fr * w
        yield f - KES, np.clip(top + 0.5, 0, 255).astype(np.uint8)


def yazi_opaklik(fr, bolge, maske, zemin, tam_fark):
    """Yazi pikselleri ile yakin zemin piksellerinin parlaklik farki / B sahnesindeki fark (1 = tam, 0 = yok)."""
    g = cv2.cvtColor(fr, cv2.COLOR_BGR2GRAY).astype(np.float32)[bolge[0]:bolge[1], 100:980]
    return float((g[maske].mean() - g[zemin].mean()) / tam_fark)


def yazi_olcer(s, B):
    """Ust ve alt yazi icin maske: B'de yazi var, yazisiz referansta yok (ust: kaynak 120, alt: kaynak 75)."""
    gri = lambda x: cv2.cvtColor(np.clip(x, 0, 255).astype(np.uint8), cv2.COLOR_BGR2GRAY).astype(np.float32)
    gb, o = gri(B), {}
    for ad, bolge, ref in (('ust', UST_SATIR, s[120]), ('alt', ALT_SATIR, s[75])):
        b = gb[bolge[0]:bolge[1], 100:980]; r = gri(ref)[bolge[0]:bolge[1], 100:980]
        maske = (b - r) > 60; zemin = np.abs(b - r) < 3
        if maske.sum() < 500 or zemin.sum() < 5000:
            sys.exit(f'DUR: {ad} yazi maskesi kucuk ({maske.sum()}, {zemin.sum()})')
        o[ad] = (bolge, maske, zemin, float(b[maske].mean() - b[zemin].mean()))
    return o


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--kes', type=int, default=0); ap.add_argument('--kaydir', type=int, default=0); ap.add_argument('--toplam', type=int, default=450)
    ap.add_argument('--bgir_kaydir', type=int, default=0); ap.add_argument('--s335', type=int, default=0); ap.add_argument('--son_kaydir', type=int, default=0); ap.add_argument('--esles', type=int, default=0)
    ap.add_argument('--kaynak', required=True); ap.add_argument('--kapak', required=True)
    ap.add_argument('--raw'); ap.add_argument('--kareler'); ap.add_argument('--cift')
    g = ap.parse_args()
    kap = cv2.imread(g.kapak)
    if kap is None:
        sys.exit('DUR: kapak okunamadi')
    if kap.shape != (1920, 1080, 3):
        sys.exit(f'DUR: kapak 1080x1920 degil {kap.shape}')
    if g.raw:
        out = sys.stdout.buffer
        for f, fr in kareler(g.kaynak, kap):
            out.write(fr.tobytes())
        out.flush()
        return
    os.makedirs(g.kareler, exist_ok=True)
    global SEMBOL_JSON
    SEMBOL_JSON = os.path.join(g.kareler, 'sembol.json')
    s = sabit_kareler(g.kaynak)
    olc = yazi_olcer(s, b_sahnesi(s))
    kapf = kap.astype(np.float32)
    os.makedirs(g.kareler, exist_ok=True)
    sec = {0, 17, 30, 54, 120, 173, 185, 192, 200, 209, 230, 269, 285, 305, 320, 336, 398, 417, 434, 435, 449}
    onceki, fark, ilk, son, yazi = None, [], None, None, {'ust': [], 'alt': []}
    for f, fr in kareler(g.kaynak, kap, s):
        x = cv2.resize(fr, (270, 480), interpolation=cv2.INTER_AREA).astype(np.float32)
        if onceki is not None:
            fark.append(float(np.abs(x - onceki).mean()))
        onceki = x
        for ad in yazi:
            yazi[ad].append(yazi_opaklik(fr, *olc[ad]))
        if f in sec:
            cv2.imwrite(os.path.join(g.kareler, f'k{f:03d}.jpg'), fr, [cv2.IMWRITE_JPEG_QUALITY, 90])
        if f == 0:
            ilk = float(np.abs(fr.astype(np.float32) - kapf).max())
        if f == N - KES - 1:
            son = float(np.abs(fr.astype(np.float32) - kapf).max())
    r = {'kare': len(fark) + 1, 'ilk_kare_kapak_max_fark': ilk, 'son_kare_kapak_max_fark': son, 'cikti_ardisik_fark_max': max(fark),
         'cikti_ardisik_fark_max_kare': int(np.argmax(fark)) + 1,
         'sn7_9_ardisik_fark_max': max(fark[209:269]), 'sembol': dict(SEMBOL_OLCUM), 'ardisik_fark': [round(v, 3) for v in fark]}
    for ad, o in yazi.items():
        bit = MIY_BAS - KES  # poster/lacivert sonrasi yazi olcumu degil
        tam = [f for f in range(bit) if o[f] >= 0.9]; gor = [f for f in range(bit) if o[f] >= 0.1]
        r['yazi_' + ad] = {'tam_ilk_kare': tam[0], 'tam_son_kare': tam[-1], 'gorunur_ilk_kare': gor[0], 'gorunur_son_kare': gor[-1],
                           'tam_sure_sn': round(len(tam) / 30, 2), 'tam_kesintisiz': tam == list(range(tam[0], tam[-1] + 1)),
                           'oran': [round(v, 3) for v in o[:bit]]}
    json.dump(r, open(os.path.join(g.kareler, 'olcum.json'), 'w'), indent=1)
    print(json.dumps({k: v for k, v in r.items() if k not in ('ardisik_fark',) and not k.startswith('yazi')}))
    for ad in yazi:
        print(ad, json.dumps({k: v for k, v in r['yazi_' + ad].items() if k != 'oran'}))


if __name__ == '__main__':
    main()
