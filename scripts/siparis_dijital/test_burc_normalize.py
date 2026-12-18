#!/usr/bin/env python3
"""burc_normalize testleri (Any Sign Pair, U2 18 Ara 2026). Ag kapali. pytest ile ya da tek basina (python test_burc_normalize.py) kosar."""
import socket
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))


def _ag_yok(*a, **k):
    raise RuntimeError("TEST AGI KAPALI")


socket.socket.connect = _ag_yok
socket.socket.connect_ex = _ag_yok
socket.create_connection = _ag_yok

import burc_normalize as BN  # noqa: E402

try:
    import pytest
    _pz = pytest.mark.parametrize
except ImportError:          # CI (hat-o3-test) pytest kurmaz: ayni vakalar __main__ dongusuyle kosar
    _pz = None


def param(ad, vakalar):
    def deco(f):
        f._vakalar = vakalar
        return _pz(ad, vakalar)(f) if _pz else f
    return deco


# (alanlar, beklenen cift) -- PASS vakalari
DOGRU = [
    (["Your sign: Scorpio", "Partner's sign: Pisces"], "PISCES_SCORPIO"),
    (["Pisces", "Scorpio"], "PISCES_SCORPIO"),
    (["Scorpio", "Pisces"], "PISCES_SCORPIO"),                        # iki sira ayni anahtar
    (["Scorpio & Pisces"], "PISCES_SCORPIO"),
    (["scorpio and pisces"], "PISCES_SCORPIO"),
    (["SCORPIO / PISCES"], "PISCES_SCORPIO"),
    (["Sagittarius + Capricorn"], "CAPRICORN_SAGITTARIUS"),
    (["Aries, Leo"], "ARIES_LEO"),
    (["Me: Gemini\nHim: Virgo"], "GEMINI_VIRGO"),
    (["Leo", "Leo"], "LEO_LEO"),                                        # ayni burc cifti
    (["Leo and Leo"], "LEO_LEO"),
    (["Aquarius x Taurus"], "AQUARIUS_TAURUS"),
    (["Libra", "Cancer"], "CANCER_LIBRA"),
    # Turkce
    (["Akrep & Balık"], "PISCES_SCORPIO"),
    (["Koç ve İkizler"], "ARIES_GEMINI"),
    (["Benim burcum Yengeç, eşiminki Oğlak"], "CANCER_CAPRICORN"),
    (["BAŞAK", "TERAZİ"], "LIBRA_VIRGO"),
    (["Boğa", "Kova"], "AQUARIUS_TAURUS"),
    (["Yay / Aslan"], "LEO_SAGITTARIUS"),
    (["IKIZLER & AKREP"], "GEMINI_SCORPIO"),
    # yazim hatalari
    (["Saggitarius", "Capricorne"], "CAPRICORN_SAGITTARIUS"),
    (["Sagitarius & Scorpion"], "SAGITTARIUS_SCORPIO"),
    (["Scorpius", "Pices"], "PISCES_SCORPIO"),
    (["Aquarious + Gemeni"], "AQUARIUS_GEMINI"),
    (["Virgio, Libra"], "LIBRA_VIRGO"),
    (["Capricon", "Taurus"], "CAPRICORN_TAURUS"),                       # sozlukteki bilinen yazim hatasi
    (["Sagittarious", "Aquaris"], "AQUARIUS_SAGITTARIUS"),
    (["Aquaries", "Acquaries"], "AQUARIUS_AQUARIUS"),                   # sozlukteki bilinen yazim hatasi (#191 inceleme)
    # diger diller
    (["Escorpio y Piscis"], "PISCES_SCORPIO"),
    (["Widder und Löwe"], "ARIES_LEO"),
    (["Bélier & Vierge"], "ARIES_VIRGO"),
    # semboller
    (["♏ ♓"], "PISCES_SCORPIO"),
    (["♏️", "♓️"], "PISCES_SCORPIO"),                                   # emoji varyasyon secicisi
    (["Scorpio ♏ & Pisces ♓"], "PISCES_SCORPIO"),                      # ad + sembol tek grup
    (["Leo ♌ & Leo ♌"], "LEO_LEO"),
    (["Scorpio ♏", "Pisces"], "PISCES_SCORPIO"),
    # tarihler: yalniz ayni gruptaki ad / sembolle dogrulaninca
    (["Scorpio (11/15)", "Pisces"], "PISCES_SCORPIO"),                  # ad + ayni burc tarihi tek grup
    (["Scorpio ♏ (11/15)", "Pisces 02/25"], "PISCES_SCORPIO"),
    (["Leo (07/30)", "Leo"], "LEO_LEO"),
    (["Scorpio Nov 15", "Pisces"], "PISCES_SCORPIO"),
    # zayif karsilik: Turkce / Almanca ad temiz alanda ve tek dilli sipariste gecer; sembol dogrularsa gecer
    (["Your sign: Koç", "Partner's sign: Aslan"], "ARIES_LEO"),
    (["Kova", "Balık"], "AQUARIUS_PISCES"),
    (["Kova ♒", "Scorpio"], "AQUARIUS_SCORPIO"),                        # sembol dogruluyor
    (["Scorpio", "Lion ♌"], "LEO_SCORPIO"),
    # secenek / hitap olmayan normal Ingilizce metin
    (["Boyfriend's sign: Leo", "My sign: Virgo"], "LEO_VIRGO"),
    # Y1-Y3 olumlu: acik ayirici / ayri alan; 'Ayse' 'ay' sayilmaz; ay adi (Mayis) yukselen sayilmaz
    (["Akrep & Balık"], "PISCES_SCORPIO"),
    (["Yay / Aslan"], "LEO_SAGITTARIUS"),
    (["Boğa", "Kova"], "AQUARIUS_TAURUS"),
    (["Koç ve İkizler"], "ARIES_GEMINI"),
    (["Başak, Koç"], "ARIES_VIRGO"),
    (["Widder und Löwe"], "ARIES_LEO"),
    (["Your sign: Scorpio / Partner's sign: Pisces"], "PISCES_SCORPIO"),
    (["Ayşe: Leo, Mehmet: Pisces"], "LEO_PISCES"),
    (["Aslan ♌", "Kova ♒"], "AQUARIUS_LEO"),
]

# (alanlar, uyarida gecmesi gereken parca) -- FAIL (uretim yok) vakalari
UYARI = [
    ([], "bos"),
    ([""], "bos"),
    (["   "], "bos"),
    (["Not sure"], "bulunamadi"),
    (["Scorpio"], "tek burc"),                                          # tek burc
    (["Scorpio ♏"], "tek burc"),                                        # ad + sembol tek burc sayilir
    (["Scorpio", ""], "tek burc"),
    (["Scorpio", "my love"], "tek burc"),
    (["Scorpio", "Leo", "Pisces"], "ikiden fazla"),
    (["Scorpio & Leo & Pisces"], "ikiden fazla"),
    (["Scorpio", "Pisces or Aries"], "ikiden fazla"),                   # ikinci alanda iki burc
    (["03/21", "Leo"], "cusp"),                                         # Aries baslangici
    (["10/23", "Leo"], "cusp"),                                         # Scorpio baslangici
    (["12/21", "Leo"], "cusp"),                                         # Capricorn baslangicindan 1 gun once
    (["11/05", "Leo"], "ay/gun"),                                       # 11 Mayis (Taurus) mi 5 Kasim (Scorpio) mu
    (["02/30", "Leo"], "gecersiz tarih"),
    (["Scorpio (11/30)", "Pisces"], "ikiden fazla"),                    # tarih ile ad celisiyor (11/30 = Sagittarius)
    (["cancel scorpio"], "tek burc"),                                   # 'cancel' burc sayilmaz
    # 1) DURAK sozlukten once; zayif karsilik (#191 inceleme)
    (["For Leon: Pisces"], "tek burc"),                                 # Leon kisi adi, Leo degil
    (["Scorpio", "his name is Leon"], "tek burc"),
    (["Arias & Pisces"], "tek burc"),
    (["Libre", "Pisces"], "tek burc"),
    (["Scorpio, yay!"], "zayif"),                                       # 'yay!' unlem, Sagittarius degil
    (["Başak (name): Pisces"], "zayif"),                                # Basak kisi adi
    (["Scorpio", "Kova"], "zayif"),                                     # karisik dil: kova sozcuk olabilir
    (["Aslan & Leo"], "zayif"),
    (["Ram & Lion"], "zayif"),                                          # Ingilizce gunluk sozcuk: hep UYARI
    (["Scorpio", "Fish"], "zayif"),
    (["Twins", "Archer"], "zayif"),
    (["Scorpio", "Balance"], "zayif"),
    (["Scorpio", "Ares"], "zayif"),
    (["Buenos Aires", "Leo"], "zayif"),
    (["Benim adim Aslan, burcum Akrep"], "zayif"),                      # alan temiz degil
    # 2) bulanik esleme her zaman UYARI
    (["Aqueries", "Leo"], "bulanik"),
    (["Cancorn", "Leo"], "bulanik"),
    (["Aslanim", "Akrep"], "bulanik"),                                  # Turkce hitap eki
    (["Aslanım", "Akrep"], "bulanik"),
    (["Yengecim", "Akrep"], "bulanik"),
    (["Scorpioo & Piscess"], "bulanik"),
    (["Capricornn", "Leo"], "bulanik"),
    # 3) ad / sembolle dogrulanmayan tarih
    (["Our wedding 10/10, I'm Leo"], "tarihten"),
    (["Anniversary June 5th - Leo"], "tarihten"),
    (["Leo, may 5"], "tarihten"),
    (["Scorpio", "Mar 3"], "tarihten"),
    (["11/15", "02/25"], "tarihten"),
    (["15/11", "25/02"], "tarihten"),
    (["1990-11-05", "Pisces"], "tarihten"),
    (["Nov 5 and 2 March"], "tarihten"),
    (["5 Kasım", "3 Mart"], "tarihten"),
    (["07/30", "Leo"], "tarihten"),
    # 5) gunes / ay / yukselen
    (["Scorpio sun Pisces moon"], "yukselen"),
    (["Scorpio", "Pisces rising"], "yukselen"),
    (["Scorpio ascendant & Pisces"], "yukselen"),
    (["Akrep", "Yükselen Balık"], "yukselen"),
    (["Akrep, ay burcu Balık"], "yukselen"),
    # duzeltme incelemesi Y1: boslukla yan yana zayif adlar ad soyad olabilir
    (["Başak Koç"], "zayif"),
    (["Başak Aslan"], "zayif"),
    (["Aslan Koç"], "zayif"),
    (["Lowe Widder"], "zayif"),
    # Y2: zayif ad + baska burcun sembolu / tarihi
    (["Başak ♓"], "zayif"),
    (["Aslan ♓"], "zayif"),
    (["Aslan: ♓"], "zayif"),
    (["Aslan", "♓"], "zayif"),
    (["Aslan", "02/25"], "zayif"),
    # Y3: gunes / ay / sol / luna / sembol
    (["Akrep güneş, Terazi ay"], "yukselen"),
    (["Güneş Akrep, Ay Terazi"], "yukselen"),
    (["Akrep, ayım Terazi"], "yukselen"),
    (["Scorpio sol, Libra luna"], "yukselen"),
    (["Scorpio soleil, Libra lune"], "yukselen"),
    (["Scorpio asc", "Libra"], "yukselen"),
    (["Scorpio ☉ Libra ☽"], "yukselen"),
    # 8) ad listesi en cok 6 + "+N"
    (["Aries & Taurus & Gemini & Cancer & Leo & Virgo & Libra & Scorpio"], "+2"),
]


@param("alanlar,beklenen", DOGRU)
def test_dogru(alanlar, beklenen):
    r = BN.normalize(alanlar)
    assert r.ok, (alanlar, r.uyarilar)
    assert r.cift == beklenen, (alanlar, r.cift)


@param("alanlar,parca", UYARI)
def test_uyari(alanlar, parca):
    r = BN.normalize(alanlar)
    assert not r.ok and r.cift is None, (alanlar, r.cift)
    assert any(parca in u for u in r.uyarilar), (alanlar, r.uyarilar)


def test_78_cift_hepsi_eslesir():
    """12 x 12 sira cifti -> 78 anahtarin hepsi, iki sira ayni anahtar; anahtar CSV'de var."""
    anahtar = set()
    for a in BN.BURCLAR:
        for b in BN.BURCLAR:
            k = BN.normalize([a.lower(), b.title()]).cift
            assert k == BN.normalize([b, a]).cift and k in BN.ciftler(), (a, b, k)
            anahtar.add(k)
    assert len(anahtar) == 78


def test_cift_sirasi_csv_ile_ayni():
    """Anahtar 78 listesindeki sirayla (alfabetik): SAGITTARIUS_CAPRICORN degil CAPRICORN_SAGITTARIUS."""
    assert BN.cift_anahtari("SAGITTARIUS", "CAPRICORN") == "CAPRICORN_SAGITTARIUS"
    assert BN.cift_anahtari("SCORPIO", "PISCES") == "PISCES_SCORPIO"


def test_tarih_tablosu():
    assert BN.tarihten_burc(1, 1) == ("CAPRICORN", False)
    assert BN.tarihten_burc(12, 31) == ("CAPRICORN", False)
    assert BN.tarihten_burc(2, 29) == ("PISCES", False)
    assert BN.tarihten_burc(3, 20)[1] and BN.tarihten_burc(3, 22)[1]   # cusp penceresi +-1 gun
    assert BN.tarihten_burc(3, 25) == ("ARIES", False)


def test_bulanik_belirsizlik_kapisi():
    """iki burca esit yakin sozcuk tahminle secilmez: esik dusurulunce 'Scorpisces' Scorpio ve Pisces'e yakin -> belirsiz UYARI;
    varsayilan esikte hic eslesmez (tek burc UYARI). Tek adayli bulanik esleme de UYARI (#191): tahmin edilen burc metinde yazar."""
    eski = BN.BULANIK_ESIK
    try:
        BN.BULANIK_ESIK = 0.6
        r = BN.normalize(["Scorpisces", "Leo"])
        assert not r.ok and any("bulanik esleme belirsiz" in u for u in r.uyarilar), r.uyarilar
    finally:
        BN.BULANIK_ESIK = eski
    assert not BN.normalize(["Scorpisces", "Leo"]).ok
    r = BN.normalize(["Capricornn", "Leo"])
    assert r.cift is None and r.burclar == ("CAPRICORN", "LEO"), r
    assert any("bulanik" in u and "Capricorn" in u for u in r.uyarilar), r.uyarilar


def test_ay_adi_sozcuk_siniri():
    """'may' / 'mar' baska sozcugun parcasiyken tarih sayilmaz."""
    for metin in ("dismay 5", "5 marching", "summary 5", "mayday 3", "5 maryland", "5mart"):
        assert BN._tarih_bul(BN.sade(metin), [], [])[0] == [], metin
    assert [b.burc for b in BN._tarih_bul("may 25", [], [])[0]] == ["GEMINI"]
    assert [b.burc for b in BN._tarih_bul("3 mart", [], [])[0]] == ["PISCES"]


def test_durak_sozlukte_yok():
    for a in ("leon", "arias", "libre"):
        assert a not in BN.SOZLUK and a in BN.DURAK
    assert not (set(BN.SOZLUK) & BN.DURAK)


def test_liste_kisaltma():
    assert BN.liste("abcdefgh") == "a, b, c, d, e, f +2"
    assert BN.liste("abc") == "a, b, c"


def test_sozluk_cakismasiz_ve_tam():
    for b in BN.BURCLAR:
        assert BN.SOZLUK[b.lower()] == b
    assert len(DOGRU) + len(UYARI) >= 100


if __name__ == "__main__":
    n = 0
    for ad, f in list(globals().items()):
        if ad.startswith("test_") and callable(f):
            for v in getattr(f, "_vakalar", [None]):
                f(*v) if v is not None else f()
                n += 1
    print(f"PASS test_burc_normalize {n} test")
