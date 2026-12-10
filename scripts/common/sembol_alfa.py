#!/usr/bin/env python3
"""Ana sembol alfasi ortak kurallari (Merkez 10 Ara; bagimsiz alfa/leke incelemesi 9 Ara).

1) leke_sil: TEK leke kurali. alfa > LEKE_ALFA (8) piksellerinin 4-komsu bagli parcalarindan alani < LEKE_PX (100) olanlar silinir.
   Standee (standee/standee_toplu.py G1 referansi) bu fonksiyonu cagirir. Cam (camstd/siparis_cam_std.py) main'den geri alindi
   (71ff6ae); camstd yeniden main'e girerken kendi leke kopyasi yerine bu fonksiyonu ve kirpma_esit_mi sinamasini cagirmali.
   Olcum (9 Ara, motor 6da763 girdi78/ana 78 dosya): en buyuk leke 29 px, en kucuk gercek parca >= 188 px.
   10 Ara: eski cv2 (cam) ve scipy (standee) uygulamalari 78 dosyada birebir ayni sonucu verdi (fark 0).
2) temiz_kutu / kirpma_esit_mi: kirpma kutusu, leke silinmis alfanin sinir kutusuna esit mi (lekeli kutu sembolu kaydirir:
   GEMINI_VIRGO genislik 7383 -> 6953).
3) Kenar kapisi (yeni katman ya da yeni urun girisinde): posterdeki sembolun (standee katmani KATMAN_BILGI sembol kutu_poster,
   2000 olcek x 3.6) sol, ust ve sag kenari tasarim kutusuyla (motor yerlesim78.json u0/u1/v0 x cember.json R, 7200 olcek)
   karsilastirilir; |sol|, |ust| ya da |sag| > KENAR_ESIK_PX (60) ise FAIL. Alt kenar sinanmaz (sembolun kendi en-boy oranindan
   gelir). Merkez tabanli dy KULLANILMAZ (AQUARIUS_LEO: sol 0, ust -1, sag 0, alt -128 -> dy yanlis FAIL verir).
   Olcum (Merkez 9 Ara incelemesi): 74 temiz cift sol -40..+7, ust -13..+16, sag -34..+28; PASS en cok 40, FAIL en az 161.
4) Kabul listesi (data/standee/sembol_kenar_kabul.json): 78 mevcut katmanda bilinen 3 FAIL (ARIES_LEO, GEMINI_VIRGO, LEO_SCORPIO)
   "bilinen, kabul edildi"; canli gorsel duzeltilmez. Kapsam: yalniz standee 78 katman (kabul_yukle(urun='standee')).
   Kabul yalniz kayitli olcume (KABUL_TOLERANS_PX icinde) uyan cift icindir; kabul listesi disinda FAIL ya da kayitli olcumden
   sapan kabul cifti -> DUR. Yeni urun girisi (CLI) varsayilani BOS kabul: 3 cift orada FAIL verir; kabul ancak --kabul ile.
5) lekeli_kirpma_kaymasi: ana alfa lekeli (ham) kutusuyla kirpilip tasarim genisligine olceklenirse gorunur sembolun kenar kaymasi
   (bagimsiz tahmin). 10 Ara olcumu (motor 6da763, 78 alfa): ham kutu != temiz kutu olan 8 cift; 5'inde fark yalniz altta
   (AQUARIUS_CAPRICORN -99, AQUARIUS_TAURUS -851, AQUARIUS_VIRGO -500, LEO_VIRGO -3, VIRGO_VIRGO -6 px; alt sinanmaz, sol/ust/sag
   kaymasi 0); sol/ust/sag kaymasi esigi asan tam 3 cift (ARIES_LEO, GEMINI_VIRGO, LEO_SCORPIO), kabul kayitlariyla <= 1.1 px ayni.

CLI (yeni urun girisi; katman klasorlerini tarar; kabul BOS, bilinen 3 cift de FAIL verir):
  python3 sembol_alfa.py --katman KAT --motor MOTOR_GPT [--json OUT]
  (--kabul + --urun birlikte yalniz mevcut 78 standee katmaninin yeniden sinanmasi icindir; yeni urunde KULLANILMAZ.)
  KAT/<CIFT>/KATMAN_BILGI.json. Cikis 0 = tum ciftler PASS ya da kayitli kabul; 4 = DUR.
"""
import argparse, hashlib, json, os, sys
import numpy as np

KOK = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
LEKE_PX = 100           # 4-komsu parca alani bundan kucukse leke (9 Ara olcumu: leke <= 29, gercek parca >= 188)
LEKE_ALFA = 8           # alfa > 8 gorunur sayilir (cam ve standee kirpma esigi ile ayni)
KENAR_ESIK_PX = 60      # 7200 olcek; |sol|, |ust|, |sag| > 60 FAIL (Merkez 10 Ara; PASS en cok 40, FAIL en az 161)
POSTER_OLCEK = 7200 / 2000   # standee katmani 2000 olcekli posterden kesilir; tasarim kutusu 7200 olcekte
KABUL_TOLERANS_PX = 4   # kabul edilen ciftin kayitli olcumden en buyuk sapmasi (7200 olcek; 2000 olcekte ~1 px yuvarlama)
KABUL_YOLU = os.path.join(KOK, 'data', 'standee', 'sembol_kenar_kabul.json')
SINANAN = ('sol', 'ust', 'sag')
# Kabul listesi koda sabitlenir (Merkez 10 Ara, inceleme madde 3): cift kumesi ve sol/ust/sag kayitlarinin ozeti. Dosya degisirse
# kabul_yukle DUR verir; degisiklik ancak bu iki sabitin de bilincli guncellenmesiyle (Merkez/Serdar onayi) yapilir.
KABUL_ALANLAR = ('sol', 'ust', 'sag')          # SINANAN'dan bagimsiz (kapi mutasyonu kabul denetimini zayiflatmasin)
KABUL_CIFTLER = frozenset({'ARIES_LEO', 'GEMINI_VIRGO', 'LEO_SCORPIO'})
KABUL_OZET = '97b07d2a518166c823c73af2c818de2c03083711142c29b0b4a37cd005a1f7aa'   # sha256(kabul_ozet_metni)


# ---------------------------------------------------------------- leke
def leke_sil(a):
    """a: 2B alfa (uint8 ya da float). Donus: ayni tip, yeni dizi; 4-komsu alani < LEKE_PX olan gorunur parcalar 0."""
    import cv2
    a = np.array(a, copy=True)
    if a.ndim != 2:
        raise ValueError(f'leke_sil 2B alfa ister, boyut {a.shape}')
    n, l, st, _ = cv2.connectedComponentsWithStats((a > LEKE_ALFA).astype(np.uint8), connectivity=4)
    kucuk = st[:, cv2.CC_STAT_AREA] < LEKE_PX
    kucuk[0] = False
    a[kucuk[l]] = 0
    return a


def kutu(a):
    """alfa > LEKE_ALFA sinir kutusu (x0, y0, x1, y1), x1/y1 haric. Bos alfa -> None."""
    ys, xs = np.nonzero(np.asarray(a) > LEKE_ALFA)
    if not len(ys):
        return None
    return int(xs.min()), int(ys.min()), int(xs.max()) + 1, int(ys.max()) + 1


def temiz_kutu(ham):
    """Ham alfanin leke silindikten sonraki sinir kutusu."""
    return kutu(leke_sil(ham))


def kirpma_esit_mi(kirpma_kutusu, ham):
    """Sinama: kirpma kutusu, ham alfanin leke silinmis kutusuna esit mi? Donus (esit, beklenen_kutu)."""
    bek = temiz_kutu(ham)
    k = None if kirpma_kutusu is None else tuple(int(v) for v in kirpma_kutusu)
    return k == bek, bek


# ---------------------------------------------------------------- kenar kapisi
def tasarim_kutusu(cift, yerlesim, cember):
    """7200 olcek tasarim kutusu (x0, y0, x1, y1): motor yerlesim78.json + cember.json (siparis_cam_std ile ayni formul)."""
    C = cember.get('cember', cember)
    y = yerlesim[cift]
    R = C['R']
    return (C['cx'] + y['u0'] * R, C['cy'] + y['v0'] * R, C['cx'] + y['u1'] * R, C['cy'] + y['v1'] * R)


def katman_kutusu(bilgi):
    """Standee KATMAN_BILGI.json sembol kutu_poster (2000 olcek x, y, w, h) -> 7200 olcek (x0, y0, x1, y1)."""
    x, y, w, h = bilgi['sembol']['kutu_poster']
    k = POSTER_OLCEK
    return (x * k, y * k, (x + w) * k, (y + h) * k)


def kenar_farki(sembol, tasarim):
    """Kenar farklari (sembol - tasarim), 7200 px: sol, ust, sag, alt (alt yalniz bilgi)."""
    return {ad: round(float(sembol[i] - tasarim[i]), 1) for i, ad in enumerate(('sol', 'ust', 'sag', 'alt'))}


def kenar_gecer(fark):
    """PASS: |sol|, |ust|, |sag| <= KENAR_ESIK_PX. Alt kenar sinanmaz."""
    return all(abs(fark[ad]) <= KENAR_ESIK_PX for ad in SINANAN)


BOS_KABUL = dict(kapsam=dict(urun=None), ciftler={})


def kabul_yukle(yol=KABUL_YOLU, *, urun):
    """Kabul listesi. urun ZORUNLU ve dosyanin kapsam.urun degeriyle ayni olmali (baska urune sessizce uygulanmaz)."""
    d = json.load(open(yol, encoding='utf-8'))
    if not urun or d.get('kapsam', {}).get('urun') != urun:
        raise ValueError(f'kabul listesi kapsami {d.get("kapsam")} != urun {urun!r}')
    for c, v in d['ciftler'].items():
        if not all(ad in v for ad in KABUL_ALANLAR):
            raise ValueError(f'kabul kaydi eksik: {c}')
    if set(d['ciftler']) != KABUL_CIFTLER:
        raise ValueError(f'kabul cift kumesi degisti: {sorted(d["ciftler"])} != {sorted(KABUL_CIFTLER)}')
    oz = hashlib.sha256(kabul_ozet_metni(d).encode()).hexdigest()
    if oz != KABUL_OZET:
        raise ValueError(f'kabul kayitlari degisti: ozet {oz[:12]} != {KABUL_OZET[:12]}')
    return d


def kabul_ozet_metni(d):
    """Kabul kayitlarinin kanonik metni (satir sonu / bicimden bagimsiz): {cift: {sol, ust, sag}} sirali JSON."""
    return json.dumps({c: {a: v[a] for a in KABUL_ALANLAR} for c, v in d['ciftler'].items()}, sort_keys=True, separators=(',', ':'))


def kabul_uyar_mi(cift, fark, kabul):
    """Cift kabul listesinde ve sol/ust/sag olcumu kayitli degerden en cok KABUL_TOLERANS_PX sapiyorsa True."""
    v = kabul['ciftler'].get(cift)
    return v is not None and all(abs(fark[ad] - v[ad]) <= KABUL_TOLERANS_PX for ad in KABUL_ALANLAR)


def degerlendir(farklar, kabul):
    """farklar: {cift: kenar_farki}. Donus: sonuc sozlugu; 'dur' True ise is durur.
    PASS: kenar kapisi gecti. KABUL: kapi FAIL ama kabul listesinde ve kayitli olcume uyuyor.
    FAIL: kabul listesi disinda FAIL ya da kabul cifti kayitli olcumden sapmis (kabul cifti PASS olmussa da sapmadir)."""
    durum = {}
    for c, f in farklar.items():
        gec = kenar_gecer(f)
        if c in kabul['ciftler']:
            durum[c] = 'KABUL' if (not gec and kabul_uyar_mi(c, f, kabul)) else 'FAIL'
        else:
            durum[c] = 'PASS' if gec else 'FAIL'
    fail = sorted(c for c, d in durum.items() if d == 'FAIL')
    return dict(durum=durum, fail=fail, kabul=sorted(c for c, d in durum.items() if d == 'KABUL'),
                pass_=sum(d == 'PASS' for d in durum.values()), dur=bool(fail))


def lekeli_kirpma_kaymasi(ham, y, cember):
    """Ana alfa ham (lekeli) kutusuyla kirpilip tasarim genisligine olceklenirse gorunur (leke silinmis) sembolun sol/ust/sag
    kaymasi, 7200 px. y: ciftin yerlesim78 kaydi. Lekesiz ya da leke kutu icindeyse 0."""
    C = cember.get('cember', cember)
    r, t = kutu(ham), temiz_kutu(ham)
    s = (y['u1'] - y['u0']) * C['R'] / (r[2] - r[0])
    return dict(sol=round((t[0] - r[0]) * s, 1), ust=round((t[1] - r[1]) * s, 1), sag=round((t[2] - r[2]) * s, 1))


def motor_yukle(motor):
    y = os.path.join(motor, 'yerlesim78.json'); c = os.path.join(motor, 'cember.json')
    for p in (y, c):
        if not os.path.isfile(p):
            raise FileNotFoundError(f'motor dosyasi yok: {p}')
    return json.load(open(y, encoding='utf-8')), json.load(open(c, encoding='utf-8'))


def katman_tara(katman, yerlesim, cember):
    """katman/<CIFT>/KATMAN_BILGI.json -> {cift: kenar_farki}."""
    out = {}
    for c in sorted(os.listdir(katman)):
        p = os.path.join(katman, c, 'KATMAN_BILGI.json')
        if not os.path.isfile(p):
            continue
        if c not in yerlesim:
            raise KeyError(f'{c} yerlesim78.json icinde yok')
        out[c] = kenar_farki(katman_kutusu(json.load(open(p, encoding='utf-8'))), tasarim_kutusu(c, yerlesim, cember))
    return out


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--katman', required=True); ap.add_argument('--motor', required=True)
    ap.add_argument('--kabul', help='kabul listesi (verilmezse BOS: yeni urunde bilinen 3 cift de FAIL)')
    ap.add_argument('--urun', help='--kabul ile zorunlu: kabul kapsami (or. standee)'); ap.add_argument('--json')
    a = ap.parse_args(argv)
    yer, cem = motor_yukle(a.motor)
    farklar = katman_tara(a.katman, yer, cem)
    if not farklar:
        print('DUR: katman klasorunde KATMAN_BILGI.json yok'); return 4
    if bool(a.kabul) != bool(a.urun):
        print('DUR: --kabul ve --urun birlikte verilir'); return 4
    s = degerlendir(farklar, kabul_yukle(a.kabul, urun=a.urun) if a.kabul else BOS_KABUL)
    rapor = dict(esik_px=KENAR_ESIK_PX, kabul_tolerans_px=KABUL_TOLERANS_PX, cift_sayisi=len(farklar), farklar=farklar, **s)
    if a.json:
        json.dump(rapor, open(a.json, 'w'), indent=1)
    print('KENAR', 'DUR' if s['dur'] else 'PASS', 'cift', len(farklar), 'PASS', s['pass_'], 'KABUL', s['kabul'], 'FAIL', s['fail'])
    return 4 if s['dur'] else 0


if __name__ == '__main__':
    sys.exit(main())
