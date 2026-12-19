"""TEK BURC POSTERI girdi kapisi (agir bagimlilik YOK: numpy / cv2 / PIL import etmez; birim testi laptopta hafif kosar).
Kurallar (Merkez gorev metni 19 Ara 2026):
  - burc: 12 burctan biri (Ingilizce buyuk harf) ya da 'hepsi'.
  - oran: A | B | C | hepsi ya da virgullu liste (A,C).
  - isim / dogum (opsiyonel): yalniz ASCII harf, bosluk, rakam, virgul, nokta; satir sonu / sekme / diger karakter RED; uzunluk siniri
    (isim 24, dogum 32 karakter); bas / son bosluk (yalniz ' ') kirpilir; burc / oran hic kirpilmaz; isimde en az bir harf. isim bossa poster ISIMSIZ (burc adi + tarih araligi);
    isim doluysa ISIMLI (isim + '<BURC> . <dogum>'). dogum isim olmadan verilemez.
  - s (olcek): 1 = 8x10 (2400x3000, 300 dpi); 2 = 16x20 (4800x6000). Yalniz 1 ve 2.
Hata: GirdiHatasi (mesajda girdinin kendisi YAZILMAZ; yalniz alan ve kural)."""
import re

BURCLAR = ('ARIES', 'TAURUS', 'GEMINI', 'CANCER', 'LEO', 'VIRGO', 'LIBRA', 'SCORPIO', 'SAGITTARIUS', 'CAPRICORN', 'AQUARIUS', 'PISCES')
# Burc tarih araliklari (isimsiz alt satir; tb2 SCORPIO: 'OCTOBER 23 \u2013 NOVEMBER 21', en tire)
TARIH = {
    'ARIES': 'MARCH 21 \u2013 APRIL 19',
    'TAURUS': 'APRIL 20 \u2013 MAY 20',
    'GEMINI': 'MAY 21 \u2013 JUNE 20',
    'CANCER': 'JUNE 21 \u2013 JULY 22',
    'LEO': 'JULY 23 \u2013 AUGUST 22',
    'VIRGO': 'AUGUST 23 \u2013 SEPTEMBER 22',
    'LIBRA': 'SEPTEMBER 23 \u2013 OCTOBER 22',
    'SCORPIO': 'OCTOBER 23 \u2013 NOVEMBER 21',
    'SAGITTARIUS': 'NOVEMBER 22 \u2013 DECEMBER 21',
    'CAPRICORN': 'DECEMBER 22 \u2013 JANUARY 19',
    'AQUARIUS': 'JANUARY 20 \u2013 FEBRUARY 18',
    'PISCES': 'FEBRUARY 19 \u2013 MARCH 20',
}
ORANLAR = ('A', 'B', 'C')
OLCEKLER = (1, 2)
ISIM_MAX, DOGUM_MAX = 24, 32
_METIN = re.compile(r'[A-Za-z0-9 ,.]+', re.ASCII)
_HARF = re.compile(r'[A-Za-z]', re.ASCII)


class GirdiHatasi(ValueError):
    pass


def burc_listesi(ham):
    if not isinstance(ham, str):
        raise GirdiHatasi('burc: metin degil')
    b = ham                                  # kirpma yok: satir sonu / bosluk iceren girdi RED
    if b.lower() == 'hepsi':
        return list(BURCLAR)
    if b not in BURCLAR:
        raise GirdiHatasi('burc: 12 burctan biri (ARIES..PISCES, buyuk harf) ya da hepsi olmali')
    return [b]


def oran_listesi(ham):
    if not isinstance(ham, str):
        raise GirdiHatasi('oran: metin degil')
    o = ham
    if o.lower() == 'hepsi':
        return list(ORANLAR)
    parca = o.split(',')
    if not parca or any(p not in ORANLAR for p in parca) or len(set(parca)) != len(parca):
        raise GirdiHatasi('oran: A, B, C, hepsi ya da tekrarsiz virgullu liste (A,C) olmali')
    return parca


def _metin(ham, alan, sinir):
    if ham is None:
        return ''
    if not isinstance(ham, str):
        raise GirdiHatasi(f'{alan}: metin degil')
    if any(c in ham for c in '\r\n\x0b\x0c\x85\u2028\u2029'):
        raise GirdiHatasi(f'{alan}: satir sonu yasak')
    m = ham.strip(' ')                       # yalniz bosluk kirpilir (sekme vb. kalir ve RED olur)
    if not m:
        return ''
    if len(m) > sinir:
        raise GirdiHatasi(f'{alan}: en cok {sinir} karakter')
    if not _METIN.fullmatch(m):
        raise GirdiHatasi(f'{alan}: yalniz harf (A-Z), bosluk, rakam, virgul, nokta')
    return m


def isim_dogum(isim, dogum):
    """-> (isim, dogum) temiz; ikisi de bos olabilir (isimsiz)."""
    i = _metin(isim, 'isim', ISIM_MAX)
    d = _metin(dogum, 'dogum', DOGUM_MAX)
    if i and not _HARF.search(i):
        raise GirdiHatasi('isim: en az bir harf olmali')
    if d and not i:
        raise GirdiHatasi('dogum: isim olmadan verilemez')
    return i, d.upper()


def olcek(ham):
    try:
        s = int(str(ham).strip())
    except ValueError:
        raise GirdiHatasi('s: 1 (8x10) ya da 2 (16x20) olmali') from None
    if s not in OLCEKLER:
        raise GirdiHatasi('s: 1 (8x10) ya da 2 (16x20) olmali')
    return s


def krem_listesi(ham, izinli):
    if not ham:
        return set()
    k = set(filter(None, (p.strip() for p in str(ham).split(','))))
    if not k <= set(izinli):
        raise GirdiHatasi('krem: bilinmeyen oge adi')
    return k


def dogrula(burc, oran, isim='', dogum='', s=1):
    """Hepsini dogrular. -> dict(burclar, oranlar, isim, dogum, isimli, s)."""
    i, d = isim_dogum(isim, dogum)
    return dict(burclar=burc_listesi(burc), oranlar=oran_listesi(oran), isim=i, dogum=d, isimli=bool(i), s=olcek(s))
