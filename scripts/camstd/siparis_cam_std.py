# Cam odul (Printify 10602) + akrilik standee (Printify 2770) kisisel siparis dosyasi: girdi dogrulama, sayisal kapilar, cam PNG uretimi.
# PLAN v3 bolum 1 (adim 4) ve bolum 3. Etsy/Printify/fal'a hicbir istek yok; yalniz yerel dosya.
#
# Kullanim:
#   python -I siparis_cam_std.py GIRDI.json CIKTI_KLASORU        (urun: "cam" ya da "standee")
# girdi.json:
#   {"receipt": "1234567890", "urun": "cam", "ilan_cift": "CANCER_LIBRA",
#    "alanlar": {"Name Under Cancer": "EMILY", "Name Under Libra": "JAMES", "Your message": "It Began With a Kiss in the Rain"}}
#   Kutular poster ilanlariyla birebir, ucu de zorunlu (Serdar 10 Ara, madde 43/44). Etiket ilana ozel (kutu_etiketleri); sol isim =
#   alfabetik ilk burcun ismi; ayni burcta "Name Under Leo (Left)" / "Name Under Leo (Right)".
#
# CAM  : CAM_<receipt>.png (1425x2250, siyah + seffaf, RGBA), ONIZLEME_<receipt>.jpg (ayni maske, koyu zeminde acik gorunum), kapi_rapor.json.
#        Yerlesim: onayli D1 (cam_odul/onizleme_10602_yap.py d1()): poster yerlesimi tek katsayiyla; yalniz isim/mesaj degisir.
# STANDEE: yalniz kapilar + yerlesim plani (STD_PLAN_<receipt>.json). Altin dokulu O1_v18 PNG'si BU BETIKTE URETILMEZ:
#        isim/mesaj/burc dokusu motor C bolumu (standee/o1_v18_yap.py, C_CALISTIR=1) ister; yerelde 7200x10800 tuvali bellege sigmaz
#        (bos RAM ~1 GB) ve C bolumu hic calistirilmadi (KARARLAR_210). Cikis kodu 7 = "kapilar PASS, dosya uretilmedi".
import sys, os, json, re, unicodedata
from functools import lru_cache
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont
from fontTools.ttLib import TTFont

Image.MAX_IMAGE_PIXELS = None
HERE = os.path.dirname(os.path.abspath(__file__))
KOK = os.path.abspath(os.path.join(HERE, '..', '..'))
MOTOR = os.environ.get('MOTOR_KOK', os.path.join(KOK, 'standee', 'motor_gpt_6da763', 'motor_gpt'))
FONT_ISIM = os.path.join(MOTOR, 'font', 'Cinzel.ttf')
FONT_MESAJ = os.path.join(MOTOR, 'font', 'EBGaramond-Italic.ttf')

BURCLAR = ['ARIES', 'TAURUS', 'GEMINI', 'CANCER', 'LEO', 'VIRGO', 'LIBRA', 'SCORPIO', 'SAGITTARIUS', 'CAPRICORN', 'AQUARIUS', 'PISCES']
# Poster motoru sabitleri (olustur_alfa_sablon.py:24-30; standee/o1_v18_yap.py ile ayni)
W, H = 7200, 10800
KUCUK = {'AQUARIUS': ('KUCUK_1', [1095, 219, 2010, 600]), 'ARIES': ('KUCUK_1', [2257, 102, 2917, 717]),
         'CANCER': ('KUCUK_1', [175, 933, 859, 1527]), 'CAPRICORN': ('KUCUK_1', [1200, 880, 1905, 1580]),
         'GEMINI': ('KUCUK_1', [2285, 923, 2889, 1537]), 'LEO': ('KUCUK_1', [254, 1743, 781, 2357]),
         'LIBRA': ('KUCUK_2', [1001, 94, 1822, 709]), 'PISCES': ('KUCUK_2', [2023, 95, 2682, 708]),
         'SAGITTARIUS': ('KUCUK_2', [217, 875, 723, 1533]), 'SCORPIO': ('KUCUK_2', [1038, 897, 1784, 1512]),
         'TAURUS': ('KUCUK_2', [2045, 898, 2659, 1510]), 'VIRGO': ('KUCUK_2', [130, 1666, 811, 2349])}
KUCUK_Y, TABAN_ISIM, CAP_H, SONSUZ_Y, BOSLUK, TABAN_TAG, TAG_PUNTO, ORTA = 7078.5, 8062, 298, 7945.5, 465, 9271, 372, 3600
KENAR, ISIM_PUNTO, TAG_ALT_SINIR = 700, 405, 200
SATIR_SINIR = W - 2 * KENAR                       # 5800 px (motor olcegi)

# Etsy alan sinirlari (PLAN v3 bolum 3). Cam isim siniri: ADAY (Printify onizlemesinde olculecek, plan adim 3).
# Serdar 10 Ara: kutular poster ilanlariyla ayni, mesaj cam ve standee 35 (cam 35 olcumu: KARAR_CAMSTD_TASLAK_v3 bolum 5.2).
SINIR = {'cam': dict(isim=11, mesaj=35), 'standee': dict(isim=11, mesaj=35)}
# Serdar 10 Ara (KARARLAR_20261210 madde 43/44): kutular poster ilanlariyla birebir, ucu de ZORUNLU. Isim etiketleri ilana ozel
# "Name Under <Burc>" (galeri karti 03 ile ayni); ayni burc ciftinde "(Left)" / "(Right)" eki (poster kutu oturumu onerisi: iki ozdes etiket
# Etsy siparis alanlarinda cakisir). camstd_taslak.kutu_etiketleri ile ayni (test_camstd_taslak A19 78 ciftte karsilastirir).
ALAN_MESAJ = 'Your message'

def kutu_etiketleri(burc_a, burc_b):
    """Alfabetik sirali iki burc -> (sol isim etiketi, sag isim etiketi, mesaj etiketi)."""
    a, b = burc_a.capitalize(), burc_b.capitalize()
    if a == b:
        return f'Name Under {a} (Left)', f'Name Under {a} (Right)', ALAN_MESAJ
    return f'Name Under {a}', f'Name Under {b}', ALAN_MESAJ

# Cam D1 yerlesimi (cam_odul/onizleme_10602_yap.py d1()): poster 2000 olcegindeki kutu (209,429)-(1791,2606), baski alani 1425x2250, genislik %88
CW, CH = 1425, 2250
_X0, _Y0, _X1, _Y1 = 209, 429, 209 + 1582, 2502 + 104
_S2000 = CW * 0.88 / (_X1 - _X0)
CAM_S = _S2000 / 3.6                               # 7200 olcegi -> 1425x2250
CAM_OX = (CW - (_X1 - _X0) * _S2000) / 2 - _X0 * _S2000
CAM_OY = (CH - (_Y1 - _Y0) * _S2000) / 2 - _Y0 * _S2000
MM_PX = 25.4 / 300
MM_PX_300 = MM_PX                                 # cam 300 dpi, standee 300 dpi (1200x1800 = 4x6 in)

DEFAULT_MESAJ = {}                                 # bos mesaj: ciftin posterdeki tagline'i (isim_tagline_78.csv); Merkez onayi bekliyor


class Kapi(Exception):
    """Kapi FAIL: dosya uretilmez."""


# ---------------------------------------------------------------- yazi tipi
_CMAP = {}
def _cmap(yol):
    if yol not in _CMAP:
        f = TTFont(yol)
        _CMAP[yol] = set(f.getBestCmap().keys())
    return _CMAP[yol]

def eksik_harf(metin, yol):
    return sorted({c for c in metin if ord(c) not in _cmap(yol)})

def yaz(metin, fontyol, wght, punto):
    """(alfa, murekkep sol x, murekkep sag x, taban y): motorun yaz() fonksiyonu."""
    F = ImageFont.truetype(fontyol, punto); F.set_variation_by_axes([wght])
    b = F.getbbox(metin, anchor='ls')
    im = Image.new('L', (b[2] - b[0] + 40, b[3] - b[1] + 40), 0)
    ImageDraw.Draw(im).text((20 - b[0], 20 - b[1]), metin, font=F, fill=255, anchor='ls')
    a = np.asarray(im)
    ys, xs = np.nonzero(a > 127)
    if xs.size == 0: raise Kapi(f'G4 murekkepsiz metin ({len(metin)} karakter)')
    return a, int(xs.min()), int(xs.max()) + 1, 20 - b[1]

@lru_cache(maxsize=20000)
def genislik(metin, fontyol, wght, punto):
    """Murekkep genisligi (yaz() ile ayni sonuc, ucuz): kapilarda kullanilir."""
    F = ImageFont.truetype(fontyol, punto); F.set_variation_by_axes([wght])
    b = F.getbbox(metin, anchor='ls')
    im = Image.new('L', (b[2] - b[0] + 40, b[3] - b[1] + 40), 0)
    ImageDraw.Draw(im).text((20 - b[0], 20 - b[1]), metin, font=F, fill=255, anchor='ls')
    xs = np.nonzero((np.asarray(im) > 127).any(0))[0]
    if xs.size == 0: raise Kapi(f'G4 murekkepsiz metin ({len(metin)} karakter)')
    return int(xs.max()) + 1 - int(xs.min())

_LOGO = {}
def sonsuz_ham():
    """LOGO_1.png'den kirpilmis sonsuz isareti (float32, motorla ayni)."""
    if 'a' not in _LOGO:
        a = np.asarray(Image.open(os.path.join(MOTOR, 'girdi', 'LOGO_1.png')).convert('L'))[192:388, 760:1396].astype(np.float32)
        ys, xs = np.nonzero(a > 8)
        _LOGO['a'] = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    return _LOGO['a']


# ---------------------------------------------------------------- girdi kapilari
def cift_coz(ilan_cift):
    p = str(ilan_cift).strip().upper().split('_')
    if len(p) != 2 or any(b not in BURCLAR for b in p):
        raise Kapi(f'G1 ilan cifti gecersiz: {ilan_cift!r}')
    return p[0], p[1]

def alanlari_coz(ilan_cift, alanlar):
    """Kutular poster ilanlariyla birebir (Serdar 10 Ara, KARARLAR_20261210 madde 43/44): "Name Under <Burc>" x 2 + "Your message", ucu
    de zorunlu. Sol isim = alfabetik ilk burcun ismi (ilan basligindaki ilk burc ve gorselde soldaki burc; dosya alfabetik ciftle uretilir,
    isim1 solda cizilir). Etiket burc adiyla eslenir (ilan cifti hangi sirayla gelirse gelsin); ayni burcta yalniz "(Left)" = isim1,
    "(Right)" = isim2. Ciftin burcu olmayan etiket, eski etiket (Left name, Short message, Name on the left), ayni
    burcta eksiz "Name Under Leo" (belirsiz) ya da eksik / bos alan G2 FAIL.
    Etiket karsilastirmasi buyuk/kucuk harf ve bosluk duyarsiz. Donus: (burc1, burc2, isim1, isim2, mesaj) -- burc1<=burc2 alfabetik."""
    b_a, b_b = sorted(cift_coz(ilan_cift))
    E = kutu_etiketleri(b_a, b_b)
    norm = lambda x: re.sub(r'\s+', ' ', str(x)).strip().lower()
    harita = {norm(E[0]): 'sol', norm(E[1]): 'sag', norm(E[2]): 'mesaj'}
    etiket = {}
    for k, v in alanlar.items():
        ad = harita.get(norm(k))
        if ad is None: raise Kapi(f'G2 tanimsiz alan adi: {k!r} (bu ilanda beklenen {list(E)})')
        if ad in etiket: raise Kapi(f'G2 ayni alan iki kez: {k!r}')
        etiket[ad] = v
    eksik = [a for a in ('sol', 'sag', 'mesaj') if a not in etiket]
    if eksik: raise Kapi(f'G2 alan eksik: {eksik} (beklenen {list(E)}; uc kutu da zorunlu)')
    if isinstance(etiket['mesaj'], str) and not etiket['mesaj'].strip():     # metin olmayan mesaj G3'te ('metin degil') duser
        raise Kapi('G2 mesaj bos (mesaj kutusu zorunlu)')
    return b_a, b_b, etiket['sol'], etiket['sag'], etiket['mesaj']

def gorunmez_sil(s):
    """Bicim/kontrol karakterleri (Unicode Cf, Cc; U+200B, U+FEFF, U+200D vb.) silinir: yazi tipinde murekkep vermez,
    tek basina gelince bos satir cizimi coker (inceleme 10 Ara bulgu 8)."""
    return ''.join(c for c in s if unicodedata.category(c) not in ('Cf', 'Cc'))

TR_HARF = set('ıİğĞşŞ')                            # yalniz Turkcede olan harfler: varsa Turkce buyuk harf kurali (i -> İ, ı -> I)
ISIM_IZINLI_NOKTALAMA = set(" -'.&’")         # harf/rakam disinda isimde izinli karakterler

def buyuk_harf(t):
    """Turkce harf iceren isimde i -> İ (inceleme 10 Ara bulgu 9); digerlerinde str.upper (EMILY).
    ß (#123 inceleme D5): str.upper 'SS' verir (Cinzel'de buyuk ẞ yok); karakter siniri BUYUK HARF sonrasi sayilir: 11 harflik
    ß'li isim 12 olur ve G3 FAIL verir (sessiz kisaltma yok; siparis elle bakilir)."""
    if TR_HARF & set(t):
        t = t.replace('i', 'İ').replace('ı', 'I')
    return t.upper()

SATIR_SONU = re.compile('[\r\n\x0b\x0c\x85\u2028\u2029]')   # #123 inceleme D6: satir sonu sessizce bosluga cevrilmez (poster gibi FAIL)

def satir_sonu_kapi(s, ad):
    if SATIR_SONU.search(s): raise Kapi(f'G4 {ad} satir sonu iceriyor (tek satir alan; Etsy kutusu tek satir)')

def isim_temizle(s, ad):
    if not isinstance(s, str): raise Kapi(f'G3 {ad} metin degil')
    satir_sonu_kapi(s, ad)
    t = gorunmez_sil(re.sub(r'\s+', ' ', unicodedata.normalize('NFC', s))).strip()
    if not t: raise Kapi(f'G3 {ad} bos')
    if not any(c.isalpha() for c in t): raise Kapi(f'G3 {ad} harf icermiyor: {t!r}')       # bulgu 7: "." ya da "-" tek basina
    yabanci = sorted({c for c in t if not (c.isalnum() or c in ISIM_IZINLI_NOKTALAMA)})
    if yabanci: raise Kapi(f'G4 {ad} izinsiz karakter: {yabanci}')
    if not t[0].isalnum(): raise Kapi(f'G3 {ad} harf/rakamla baslamali: {t!r}')
    return buyuk_harf(t)

def kapilar(urun, ilan_cift, alanlar):
    """Tum sayisal kapilar. Donus: rapor sozlugu (FAIL'de Kapi atar)."""
    if urun not in SINIR: raise Kapi(f'G0 urun cam ya da standee olmali: {urun!r}')
    s = SINIR[urun]
    b1, b2, i1, i2, mesaj = alanlari_coz(ilan_cift, alanlar)
    i1, i2 = isim_temizle(i1, 'isim 1'), isim_temizle(i2, 'isim 2')
    for ad, i in (('isim 1', i1), ('isim 2', i2)):
        if len(i) > s['isim']: raise Kapi(f'G3 {ad} {len(i)} karakter > {s["isim"]}')
        e = eksik_harf(i, FONT_ISIM)
        if e: raise Kapi(f'G4 {ad} yazi tipinde olmayan karakter: {e}')
    if not isinstance(mesaj, str): raise Kapi('G3 mesaj metin degil')
    satir_sonu_kapi(mesaj, 'mesaj')
    mesaj = gorunmez_sil(re.sub(r'\s+', ' ', unicodedata.normalize('NFC', mesaj))).strip()
    while mesaj and unicodedata.category(mesaj[0]).startswith('M'):   # basta tabansiz birlestirici isaret (U+0301 tek basina) cizilmez
        mesaj = mesaj[1:].strip()
    varsayilan = False   # #123 2. tur ORTA-1: mesaj zorunlu; temizlik sonrasi bos mesaj varsayilan tagline'a DUSMEZ, FAIL (elle bakim)
    if not mesaj:
        raise Kapi('G2 mesaj bos (gorunmez / isaret karakterleri silinince bos kaldi; mesaj kutusu zorunlu)')
    if len(mesaj) > s['mesaj']: raise Kapi(f'G3 mesaj {len(mesaj)} karakter > {s["mesaj"]}')
    e = eksik_harf(mesaj, FONT_MESAJ)
    if e: raise Kapi(f'G4 mesaj yazi tipinde olmayan karakter: {e}')
    if urun == 'cam' and '&' in mesaj:
        pass  # cam: & yazi tipinden (standee'de ChatGPT & isareti, amp/ asset'i)
    if not os.path.exists(ana_yol(b1, b2)): raise Kapi(f'G1 sembol alfasi yok: {ana_yol(b1, b2)}')
    # sigma olcumu (motor kurallari)
    olc, p, w1, w2, lg_w, top = isim_olc(i1, i2)
    tp, tw = tag_olc(mesaj)
    if tw > SATIR_SINIR: raise Kapi(f'G5 mesaj tasiyor: punto {tp} (alt sinir {TAG_ALT_SINIR}) iken satir {tw} px > {SATIR_SINIR} px')
    f = CAM_S if urun == 'cam' else 1 / 6                 # motor olcegi (7200) -> cikti pikseli
    rapor = dict(urun=urun, burc1=b1, burc2=b2, isim1=i1, isim2=i2, mesaj=mesaj, varsayilan_mesaj=varsayilan,
                 isim_olcek=round(olc, 4), isim_satir_px_motor=round(top), isim_satir_sinir_px=SATIR_SINIR,
                 mesaj_punto=tp, mesaj_kucultme=round(tp / TAG_PUNTO, 3),
                 isim_buyuk_harf_mm=round(CAP_H * olc * f * MM_PX_300, 2),
                 mesaj_satir_mm=round(tw * f * MM_PX_300, 1))
    return rapor

def varsayilan_mesaj(b1, b2):
    if not DEFAULT_MESAJ:
        import csv
        for r in csv.DictReader(open(os.path.join(MOTOR, 'isim_tagline_78.csv'), encoding='utf-8')):
            DEFAULT_MESAJ[r['cift']] = r['tagline']
    return DEFAULT_MESAJ[f'{b1}_{b2}']

def ana_yol(b1, b2):
    return os.path.join(MOTOR, 'girdi78', 'ana', f'{b1.lower()}_{b2.lower()}_alfa.png')

@lru_cache(maxsize=5000)
def isim_olc(i1, i2, olc=1.0):
    def satir(o):
        p = int(round(ISIM_PUNTO * o))
        w1 = genislik(i1, FONT_ISIM, 500, p); w2 = genislik(i2, FONT_ISIM, 500, p)
        lg = sonsuz_ham(); lw = cv2.resize(lg, None, fx=0.994 * o, fy=0.994 * o, interpolation=cv2.INTER_AREA).shape[1]
        return p, w1, w2, lw, w1 + w2 + lw + 2 * BOSLUK * o
    p, w1, w2, lw, top = satir(olc)
    if top > SATIR_SINIR:
        olc = SATIR_SINIR / top; p, w1, w2, lw, top = satir(olc)
    return olc, p, w1, w2, lw, top

@lru_cache(maxsize=5000)
def tag_olc(tag):
    tp = TAG_PUNTO; w = genislik(tag, FONT_MESAJ, 400, tp)
    while w > SATIR_SINIR and tp > TAG_ALT_SINIR:
        tp -= 4; w = genislik(tag, FONT_MESAJ, 400, tp)
    return tp, w


# ---------------------------------------------------------------- cam uretimi
LEKE_PX = 100   # sembol alfasindaki leke siniri (px); 9 Ara olcumu: en buyuk leke 29, en kucuk gercek parca >= 188


def leke_sil(src):
    """1-29 px'lik lekeler sinir kutusunu buyutup sembolu kucultuyor/kaydiriyordu (GEMINI_VIRGO: +430 px)."""
    n, l, st, _ = cv2.connectedComponentsWithStats((src > 8).astype(np.uint8), connectivity=4)
    kucuk = st[:, cv2.CC_STAT_AREA] < LEKE_PX
    kucuk[0] = False
    src[kucuk[l]] = 0
    return src

def _yapistir(maske, a, x0, y0):
    """a (uint8/float) maskeye max ile yapistirir (tuval disi kismi keser)."""
    h, w = a.shape
    xa, ya = max(0, x0), max(0, y0); xb, yb = min(W, x0 + w), min(H, y0 + h)
    if xb <= xa or yb <= ya: return
    src = a[ya - y0:yb - y0, xa - x0:xb - x0]
    maske[ya:yb, xa:xb] = np.maximum(maske[ya:yb, xa:xb], np.clip(src, 0, 255).astype(np.uint8))

def poster_maskesi(b1, b2, i1, i2, mesaj, temiz=True):
    """7200x10800 alfa maskesi: halka + ana sembol + 2 burc isareti + 2 isim + sonsuz + mesaj (poster motoru kurallari)."""
    if temiz:
        sys.path.insert(0, MOTOR)
        from alfa_temizle import temizle
    m = np.zeros((H, W), np.uint8)
    # halka (onayli, alfa_ogeler.npz)
    z = np.load(os.path.join(MOTOR, 'alfa_ogeler.npz'))
    ad = [str(a) for a in z['_ad']]; kon = z['_konum']
    k = ad.index('cember'); _yapistir(m, z['cember'], int(kon[k][0]), int(kon[k][1]))
    # ana sembol: ciftin alfasi, cembere gore yerlesim (yerlesim78.json)
    src = np.asarray(Image.open(ana_yol(b1, b2))).astype(np.float32)
    src = leke_sil(src)
    ys, xs = np.nonzero(src > 8); src = src[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    Y = json.load(open(os.path.join(MOTOR, 'yerlesim78.json')))[f'{b1}_{b2}']
    C = json.load(open(os.path.join(MOTOR, 'cember.json')))['cember']
    gx0, gx1 = C['cx'] + Y['u0'] * C['R'], C['cx'] + Y['u1'] * C['R']; gy0 = C['cy'] + Y['v0'] * C['R']
    s = (gx1 - gx0) / src.shape[1]
    t = cv2.resize(src, None, fx=s, fy=s, interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_CUBIC)
    t = np.clip(t, 0, 255).astype(np.uint8)
    if temiz: t, _ = temizle(t)
    _yapistir(m, t, int(round(gx0)), int(round(gy0)))
    # isim satiri
    olc, p, w1, w2, lw, top = isim_olc(i1, i2)
    r1 = yaz(i1, FONT_ISIM, 500, p); r2 = yaz(i2, FONT_ISIM, 500, p)
    x = ORTA - top / 2
    _yapistir(m, r1[0], int(round(x - r1[1])), int(round(TABAN_ISIM - r1[3])))
    c1 = x + w1 / 2
    x += w1 + BOSLUK * olc
    lg = cv2.resize(sonsuz_ham(), None, fx=0.994 * olc, fy=0.994 * olc, interpolation=cv2.INTER_AREA)
    lg8 = np.clip(lg, 0, 255).astype(np.uint8); q = 0
    if temiz: q = 40; lg8, _ = temizle(np.pad(lg8, q))
    _yapistir(m, lg8, int(round(x)) - q, int(round(SONSUZ_Y - lg.shape[0] / 2)) - q)
    x += lw + BOSLUK * olc
    _yapistir(m, r2[0], int(round(x - r2[1])), int(round(TABAN_ISIM - r2[3])))
    c2 = x + w2 / 2
    # kucuk burc isaretleri: x = isim merkezi
    for burc, cx_ in ((b1, c1), (b2, c2)):
        sayfa, kk = KUCUK[burc]
        a = np.asarray(Image.open(os.path.join(MOTOR, 'girdi', sayfa + '.png')).convert('L')).astype(np.float32)[kk[1]:kk[3], kk[0]:kk[2]]
        ys, xs = np.nonzero(a > 8); a = a[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
        a8 = np.clip(a, 0, 255).astype(np.uint8); q = 0
        if temiz: q = 40; a8, _ = temizle(np.pad(a8, q))
        _yapistir(m, a8, int(round(cx_ - a.shape[1] / 2)) - q, int(round(KUCUK_Y - a.shape[0] / 2)) - q)
    # mesaj
    tp, _w = tag_olc(mesaj)
    rt = yaz(mesaj, FONT_MESAJ, 400, tp)
    _yapistir(m, rt[0], int(round(ORTA - (rt[2] - rt[1]) / 2 - rt[1])), int(round(TABAN_TAG - rt[3])))
    return m

def cam_maske(m7200):
    """7200x10800 maskesi -> 1425x2250 ikili baski maskesi (D1 yerlesimi, tek katsayi). Donus bool (H,W)."""
    M = np.array([[CAM_S, 0, CAM_OX], [0, CAM_S, CAM_OY]], np.float32)
    out = cv2.warpAffine(m7200, M, (CW, CH), flags=cv2.INTER_AREA, borderValue=0)
    return out > 128

def cam_png(maske, yol):
    """Siyah + seffaf: alfa 255 = kazinacak, RGB 0."""
    a = np.zeros((CH, CW, 4), np.uint8); a[..., 3] = np.where(maske, 255, 0)
    Image.fromarray(a, 'RGBA').save(yol, dpi=(300, 300))

def cam_onizleme(maske, yol):
    """Ayni maske, koyu notr zeminde acik gorunum (cam_odul/onizleme_10602_yap.py ile ayni renkler)."""
    img = np.zeros((CH, CW, 3), np.uint8); img[:] = (58, 62, 66); img[maske] = (226, 228, 230)
    Image.fromarray(img).save(yol, quality=92)

def cam_kapilari(maske):
    """Cikti dosyasi kapilari: boyut, mürekkep var, baski alani kenarina degmiyor, kenar payi."""
    if maske.shape != (CH, CW): raise Kapi(f'C1 boyut {maske.shape}')
    ys, xs = np.nonzero(maske)
    if ys.size < 20000: raise Kapi(f'C2 mürekkep cok az ({ys.size} px)')
    pay = dict(sol=int(xs.min()), sag=int(CW - 1 - xs.max()), ust=int(ys.min()), alt=int(CH - 1 - ys.max()))
    if min(pay.values()) < 20: raise Kapi(f'C3 baski alani kenarina {min(pay.values())} px yakin: {pay}')
    return pay


def cam_dosya_kapisi(yol, maske):
    """C4: kaydedilen PNG yeniden okunur: 1425x2250 RGBA, RGB 0, alfa yalniz 0/255 ve maskeyle birebir, 300 dpi."""
    im = Image.open(yol); im.load()
    if im.mode != 'RGBA' or im.size != (CW, CH): raise Kapi(f'C4 dosya bicimi {im.mode} {im.size}')
    a = np.asarray(im)
    if a[..., :3].any(): raise Kapi('C4 RGB sifir degil')
    if not np.isin(a[..., 3], (0, 255)).all(): raise Kapi('C4 alfa ikili degil')
    if not np.array_equal(a[..., 3] == 255, maske): raise Kapi('C4 dosya maskeyle ayni degil')
    if tuple(round(v) for v in im.info.get('dpi', (0, 0))) != (300, 300): raise Kapi(f"C4 dpi {im.info.get('dpi')}")

def tolerans_f(a, b, r=3):
    """Iki ikili maske arasinda toleransli F (r px): sadakat.py ile ayni fikir. a: uretilen, b: referans."""
    k = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1))
    da = cv2.dilate(a.astype(np.uint8), k) > 0; db = cv2.dilate(b.astype(np.uint8), k) > 0
    P = (a & db).sum() / max(1, a.sum()); R = (b & da).sum() / max(1, b.sum())
    return float(2 * P * R / max(1e-9, P + R))

# ---------------------------------------------------------------- CLI
def calistir(girdi, cikti, beklenen_receipt=None):
    os.makedirs(cikti, exist_ok=True)
    rc = girdi.get('receipt')                                   # bulgu 5: receipt zorunlu; dispatch receipt'i verildiyse ayni olmali
    if not isinstance(rc, str) or not re.fullmatch(r'[0-9]{1,20}', rc): raise Kapi('G0 receipt yok ya da gecersiz (yalniz rakam)')
    if beklenen_receipt is not None and rc != beklenen_receipt: raise Kapi('G0 girdi receipt dispatch receipt ile ayni degil')
    r = kapilar(girdi['urun'], girdi['ilan_cift'], girdi['alanlar'])
    if girdi['urun'] == 'cam':
        m = poster_maskesi(r['burc1'], r['burc2'], r['isim1'], r['isim2'], r['mesaj'])
        mk = cam_maske(m); r['kenar_pay_px'] = cam_kapilari(mk)
        aday = os.path.join(cikti, f'_aday_CAM_{rc}.png'); cam_png(mk, aday); cam_dosya_kapisi(aday, mk)   # C4 dosyadan
        os.replace(aday, os.path.join(cikti, f'CAM_{rc}.png')); cam_onizleme(mk, os.path.join(cikti, f'ONIZLEME_{rc}.jpg'))
        r['dosya'] = f'CAM_{rc}.png'; r['durum'] = 'PASS'
        json.dump(r, open(os.path.join(cikti, 'kapi_rapor.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
        return 0, r
    r['durum'] = 'KAPILAR_PASS_DOSYA_URETILMEDI'
    r['not'] = 'Standee altin dokulu O1_v18 PNG motor C bolumu ister; bu betikte uretilmez.'
    json.dump(r, open(os.path.join(cikti, f'STD_PLAN_{rc}.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    return 7, r

if __name__ == '__main__':
    # python siparis_cam_std.py GIRDI.json CIKTI [RECEIPT]   (Actions siparis modu RECEIPT verir)
    os.makedirs(sys.argv[2], exist_ok=True)
    def _yaz(d): json.dump(d, open(os.path.join(sys.argv[2], 'kapi_rapor.json'), 'w', encoding='utf-8'), indent=1, ensure_ascii=False)
    try:
        g = json.load(open(sys.argv[1], encoding='utf-8'))
        rc, r = calistir(g, sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None)
    except Kapi as e:
        _yaz(dict(durum='FAIL', neden=str(e))); print('FAIL kapi_rapor.json'); sys.exit(2)
    except Exception as e:                                       # bulgu 8: beklenmeyen hata da rapor yazar
        _yaz(dict(durum='HATA', neden=type(e).__name__)); raise
    print(json.dumps(dict(durum=r['durum']))); sys.exit(rc)
