#!/usr/bin/env python3
"""Yildiz haritasi birim testleri (U2, 18 Ara 2026). AG KAPALI (socket + urlopen bastan engellenir; emsal test_metricool_yedek.py:19-25).
de421.bsp GEREKMEZ: gokyuzu hesaplari sahte gokyuzuyle degistirilir; gercek dogruluk test_dogruluk.py (hat-o3-test yildiz-dogruluk isi).
Kapsam:
  A girdi kapisi: 22 gercekci kisisellestirme ornegi (bilinen TAMAM + bilinen BELIRSIZ / HATA): eksik saat, "NYC", "Paris",
    Turkce karakter, 03/04 gun-ay belirsizligi, iki haneli yil, AM/PM'siz saat, emoji, uzun isim, tek burc, Turkce burc, yaz saati.
  B yer: GeoNames eslesmesi, "Sehir, XX" ulke / eyalet kodu cakismasi (CA, IL), bulunamayan sehir; UTC / yaz saati.
  C izdusum, tarih / koordinat metni.
  D poster: yalniz Today's Graphics boylari (12x16 yok, argparse reddeder), surum kapisi (bilinen PASS + FAIL), sahte gokyuzu +
    sahte sembolle 8x10 uretim (boyut, KONTROL hatalar = []), sembol yoksa / YILDIZ_SEMBOL yoksa hata.
  E efemeris: dosya yok / sha256 farkli -> EfemerisHatasi; indir() sahte aciciyla (yanlis bayt -> hata + gecici dosya silinir; dogru
    bayt -> yerine tasinir); de421 sha256 sabiti KAYNAKLAR.json ile ayni.
Cikis: 0 PASS, 1 FAIL. Son satir "N/N PASS".
"""
import hashlib
import io
import json
import os
import socket
import sys
import tempfile
import traceback
import urllib.request
from contextlib import redirect_stdout
from datetime import datetime, timezone
from pathlib import Path


import skyfield.api  # noqa: E402,F401  (iokit ice aktarmada urlopen('') surum yoklamasi yapar: ag acmaz, ValueError bekler; ag kapanmadan once)


def _ag_yok(*a, **k):
    raise AssertionError("gercek ag acilmaya calisildi")


socket.socket = _ag_yok
socket.create_connection = _ag_yok
urllib.request.urlopen = _ag_yok

BURADA = Path(__file__).resolve().parent
KOK = BURADA.parents[1]
sys.path.insert(0, str(BURADA))
TMP = Path(tempfile.mkdtemp(prefix="test_yildiz_"))
os.environ.pop("YILDIZ_SEMBOL", None)

import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402

import efemeris  # noqa: E402
import gokyuzu  # noqa: E402
import poster  # noqa: E402
import yer  # noqa: E402
import yildiz_girdi as G  # noqa: E402

TESTLER = []


def test(f):
    TESTLER.append(f)
    return f


# ---------------------------------------------------------------- A girdi kapisi
ORNEKLER = [
    # (aciklama, kutu metni, beklenen durum, beklenen alan parcasi)
    ("pilot tam", "1. Emma & Liam\n2. 02/14/2024\n3. 9:00 PM\n4. New York, NY, USA\n5. Pisces + Scorpio",
     "TAMAM", dict(isimler="Emma & Liam", tarih="2024-02-14", saat="21:00", cift="PISCES_SCORPIO", tz="America/New_York")),
    ("eksik saat (numara 3 yok)", "1. Emma & Liam\n2. 02/14/2024\n4. Chicago\n5. Pisces & Scorpio",
     "TAMAM", dict(saat="", saat_hesap="21:00", utc="2024-02-15T03:00:00+00:00")),
    ("saat unknown", "1. Mia and Noah\n2. June 5, 2019\n3. unknown\n4. Austin, TX\n5. Leo, Virgo",
     "TAMAM", dict(saat="", tarih="2019-06-05", cift="LEO_VIRGO")),
    ("NYC", "Olivia & James\n07/04/2021\n8:30 pm\nNYC\nAries and Libra",
     "BELIRSIZ", None),   # 07/04 gun-ay belirsiz (NYC tek basina asagida ayri)
    ("NYC tek ve net tarih", "Olivia & James\n07/24/2021\n8:30 pm\nNYC\nAries and Libra",
     "TAMAM", dict(tarih="2021-07-24", saat="20:30", cift="ARIES_LIBRA", tz="America/New_York")),
    ("Paris yalniz", "1. Chloe & Lucas\n2. 14/07/2018\n3. 22:00\n4. Paris\n5. Cancer + Cancer",
     "BELIRSIZ", None),
    ("Paris, France", "1. Chloe & Lucas\n2. 14/07/2018\n3. 22:00\n4. Paris, France\n5. Cancer + Cancer",
     "TAMAM", dict(tarih="2018-07-14", saat="22:00", cift="CANCER_CANCER", tz="Europe/Paris")),
    ("Turkce karakter", "1. Ayşe & Çağrı\n2. 23.04.2015\n3. 21:30\n4. İstanbul, Türkiye\n5. Koç ve Balık",
     "TAMAM", dict(isimler="Ayşe & Çağrı", tarih="2015-04-23", cift="ARIES_PISCES", tz="Europe/Istanbul")),
    ("Turkce isim Gökşin Işıl", "1. Gökşin & Işıl\n2. 1 Mayıs 2020\n3. 23:00\n4. İzmir, Turkey\n5. Boğa / Yengeç",
     "TAMAM", dict(tarih="2020-05-01", cift="CANCER_TAURUS")),
    ("03/04 gun-ay belirsiz", "1. Emma & Liam\n2. 03/04/2022\n3. 9 PM\n4. London, UK\n5. Gemini & Leo", "BELIRSIZ", None),
    ("05/05 ayni sayi net", "1. Emma & Liam\n2. 05/05/2022\n3. 9 PM\n4. London, UK\n5. Gemini & Leo",
     "TAMAM", dict(tarih="2022-05-05", saat="21:00", tz="Europe/London")),
    ("iki haneli yil", "1. Emma & Liam\n2. 02/14/24\n3. 9 PM\n4. Boston, MA\n5. Gemini & Leo", "BELIRSIZ", None),
    ("AM/PM'siz saat", "1. Emma & Liam\n2. 2024-02-14\n3. 9:00\n4. Boston, MA\n5. Gemini & Leo", "BELIRSIZ", None),
    ("emoji isim", "1. Emma ❤ Liam\n2. 2024-02-14\n3. 21:00\n4. Boston, MA\n5. Gemini & Leo", "HATA", None),
    ("uzun isim", "1. Maximiliana-Josephine & Bartholomew\n2. 2024-02-14\n3. 21:00\n4. Boston, MA\n5. Gemini & Leo", "HATA", None),
    ("tek burc", "1. Emma & Liam\n2. 2024-02-14\n3. 21:00\n4. Boston, MA\n5. Gemini", "BELIRSIZ", None),
    ("tanınmayan burc", "1. Emma & Liam\n2. 2024-02-14\n3. 21:00\n4. Boston, MA\n5. Gemini & Ophiuchus", "BELIRSIZ", None),
    ("1899 tarih", "1. Emma & Liam\n2. 12/31/1899\n3. 21:00\n4. Boston, MA\n5. Gemini & Leo", "HATA", None),
    ("2051 tarih", "1. Emma & Liam\n2. January 1, 2051\n3. 21:00\n4. Boston, MA\n5. Gemini & Leo", "HATA", None),
    ("bulunamayan sehir", "1. Emma & Liam\n2. 2024-02-14\n3. 21:00\n4. Xyzzyville\n5. Gemini & Leo", "BELIRSIZ", None),
    ("Los Angeles, CA (CA Kanada degil)", "1. Ava & Ethan\n2. 12/25/2010\n3. 11:15 PM\n4. Los Angeles, CA\n5. Capricorn & Sagittarius",
     "TAMAM", dict(cift="CAPRICORN_SAGITTARIUS", tz="America/Los_Angeles", saat="23:15")),
    ("yaz saati gecisi olmayan saat", "1. Ava & Ethan\n2. 03/10/2024\n3. 2:30 AM\n4. Los Angeles, CA\n5. Leo & Leo", "BELIRSIZ", None),
    ("kutu 3 satir", "Emma & Liam, Feb 14 2024, NYC", "BELIRSIZ", None),
]


@test
def a_gercekci_ornekler():
    hata = []
    for ad, metin, beklenen, alan in ORNEKLER:
        r = G.kutu_kontrol(metin)
        if r["durum"] != beklenen:
            hata.append(f"{ad}: {r['durum']} != {beklenen} {r['nedenler']}")
            continue
        for k, v in (alan or {}).items():
            if r["alanlar"].get(k) != v:
                hata.append(f"{ad}: {k} {r['alanlar'].get(k)!r} != {v!r}")
        if beklenen != "TAMAM" and not r["nedenler"]:
            hata.append(f"{ad}: neden yazilmadi")
    assert not hata, "\n".join(hata)
    assert len(ORNEKLER) >= 20


@test
def a_nedenler_dogru_alan():
    r = G.kutu_kontrol("1. Emma & Liam\n2. 03/04/2022\n3. 9 PM\n4. Paris\n5. Gemini & Leo")
    assert r["durum"] == "BELIRSIZ"
    assert any(n.startswith("tarih:") and "gun / ay" in n for n in r["nedenler"]), r
    assert any(n.startswith("yer:") and "tek degil" in n for n in r["nedenler"]), r
    r = G.kontrol("Emma & Liam", "2024-02-14", "", "NYC", ["Scorpio", "Pisces"])
    assert r["durum"] == "TAMAM" and r["alanlar"]["cift"] == "PISCES_SCORPIO"     # ters sira -> alfabetik


@test
def a_saat_ve_tarih_bicimleri():
    s = G.saat_kontrol
    assert s("9pm") == "21:00" and s("9:05 a.m.") == "09:05" and s("12 AM") == "00:00" and s("12:30 PM") == "12:30"
    assert s("21.30") == "21:30" and s("00:15") == "00:15" and s("noon") == "12:00" and s("") == ""
    for kotu, durum in (("25:00", "HATA"), ("13 PM", "HATA"), ("midnight", "BELIRSIZ"), ("9", "BELIRSIZ"), ("12:00", "BELIRSIZ"), ("aksam", "BELIRSIZ")):
        try:
            s(kotu)
            raise AssertionError(f"saat {kotu} gecti")
        except G.GirdiSorunu as e:
            assert e.durum == durum, (kotu, e.durum)
    t = G.tarih_kontrol
    assert t("February 14th, 2024") == "2024-02-14" == t("14 Feb 2024") == t("14 Şubat 2024") == t("2024-02-14") == t("2/14/2024")
    for kotu, durum in (("02/30/2024", "HATA"), ("13/13/2024", "HATA"), ("last summer", "BELIRSIZ"), ("Feb 14 24", "BELIRSIZ")):
        try:
            t(kotu)
            raise AssertionError(f"tarih {kotu} gecti")
        except G.GirdiSorunu as e:
            assert e.durum == durum, (kotu, e.durum)


@test
def a_glif_ve_sembol_kapisi():
    try:
        G.isim_kontrol("Emma & 李")
        raise AssertionError("Cinzel'de olmayan glif gecti")
    except G.GirdiSorunu as e:
        assert e.durum == "HATA" and "glif" in e.neden
    d = TMP / "sembol_yok"
    d.mkdir()
    r = G.kontrol("Emma & Liam", "2024-02-14", "21:00", "NYC", "Pisces Scorpio", sembol_dizini=d)
    assert r["durum"] == "HATA" and any("sembol dosyasi yok" in n for n in r["nedenler"]), r
    (d / "PISCES_SCORPIO_ana.png").write_bytes(b"x")
    assert G.kontrol("Emma & Liam", "2024-02-14", "21:00", "NYC", "Pisces Scorpio", sembol_dizini=d)["durum"] == "TAMAM"


@test
def a_yaz_saati_geri_alma_iki_kez():
    r = G.kontrol("Ava & Ethan", "November 3, 2024", "1:30 AM", "Los Angeles, CA", "Leo & Leo")
    assert r["durum"] == "BELIRSIZ" and any("yaz saati" in n for n in r["nedenler"]), r


# ---------------------------------------------------------------- B yer
@test
def b_yer_eslesme():
    r = yer.bul("New York, NY, USA")
    assert r["ulke"] == "US" and r["admin1"] == "NY" and r["tz"] == "America/New_York" and r["aday_sayisi"] == 1
    assert abs(r["lat"] - 40.71427) < 0.01 and abs(r["lon"] + 74.00597) < 0.01
    n = yer.bul("NYC")
    assert n["aday_sayisi"] == 1 and n["eslesme"] == "alternatif" and n["ad"] == "New York City"    # Manhattan 7 km: ayni yer
    assert yer.bul("Paris")["aday_sayisi"] > 1 and yer.bul("Paris, France")["aday_sayisi"] == 1
    for q in ("Perth", "Naples", "London"):
        assert yer.bul(q)["aday_sayisi"] > 1, q
    assert yer.bul("Springfield, IL")["admin1"] == "IL" and yer.bul("Los Angeles, CA")["ulke"] == "US"
    assert yer.bul("Toronto, CA")["ulke"] == "CA"
    try:
        yer.bul("Xyzzyville")
        raise AssertionError("olmayan sehir bulundu")
    except LookupError:
        pass


# #194 inceleme K1: alternatif adla daha kalabalik sehre gidiyordu (eski: Hopkinsville, Quincy, St. Charles / Charlestown, Greenwood,
# Springfield, Darwin, Arakli). Gercek ad once.
K1 = [("Elizabethtown, KY", "Elizabethtown", "US", "KY", "America/New_York"), ("Braintree, MA", "Braintree", "US", "MA", "America/New_York"),
      ("Charleston, IL", "Charleston", "US", "IL", "America/Chicago"), ("Greenfield, IN", "Greenfield", "US", "IN", "America/Indiana/Indianapolis"),
      ("Agawam, MA", "Agawam", "US", "MA", "America/New_York"), ("Palmerston, Australia", "Palmerston", "AU", "03", "Australia/Darwin"),
      ("Sürmene", "Sürmene", "TR", "61", "Europe/Istanbul"), ("Sürmene, Türkiye", "Sürmene", "TR", "61", "Europe/Istanbul")]


@test
def b_gercek_ad_once_k1():
    for q, ad, ulke, a1, tz in K1:
        r = yer.bul(q)
        assert (r["ad"], r["ulke"], r["admin1"], r["tz"], r["eslesme"], r["aday_sayisi"]) == (ad, ulke, a1, tz, "ad", 1), (q, r)
        k = G.kontrol("Emma & Liam", "2024-02-14", "9 PM", q, "Leo & Leo")
        assert k["durum"] == "TAMAM" and k["alanlar"]["geonames"].startswith(ad) and k["alanlar"]["tz"] == tz, (q, k)
        assert "yer_not" not in k["alanlar"]
    k = G.kontrol("Emma & Liam", "2024-02-14", "9 PM", "NYC", "Leo & Leo")
    assert k["durum"] == "TAMAM" and "New York City" in k["alanlar"]["yer_not"] and "NYC" in k["alanlar"]["yer_not"], k
    for q in ("Perth", "Naples", "London, ON", "Paris"):
        assert G.kontrol("Emma & Liam", "2024-02-14", "9 PM", q, "Leo & Leo")["durum"] == "BELIRSIZ", q


@test
def b_turkce_buyuk_harf():
    k = G.kontrol("Gökşin & Liam", "2024-02-14", "21:00", "Diyarbakır, Turkey", "Leo & Leo")
    assert k["durum"] == "TAMAM" and k["alanlar"]["isim_basilan"] == "GÖKŞİN & LIAM" and k["alanlar"]["yer_basilan"] == "DİYARBAKIR, TURKEY", k
    k = G.kontrol("Gizem & Liam", "2024-02-14", "21:00", "New York, NY, USA", "Leo & Leo")
    assert k["alanlar"]["isim_basilan"] == "GIZEM & LIAM" and k["alanlar"]["yer_basilan"] == "NEW YORK, NY, USA", k
    assert G.buyuk_isimler("Işıl & Liam") == "IŞIL & LIAM" and G.buyuk_yer("İzmir, Türkiye", "TR") == "İZMİR, TÜRKİYE"
    assert G.buyuk_yer("Gizem Park", "US") == "GIZEM PARK"


@test
def b_utc_yaz_saati():
    assert yer.utc_saat("2024-02-14", "21:00", "America/New_York").isoformat() == "2024-02-15T02:00:00+00:00"
    assert yer.utc_saat("2024-07-04", "21:00", "America/New_York").isoformat() == "2024-07-05T01:00:00+00:00"
    assert yer.utc_saat("2010-07-01", "23:30", "Europe/Istanbul").isoformat() == "2010-07-01T20:30:00+00:00"
    assert yer.utc_saat("1995-12-25", "22:00", "Australia/Sydney").isoformat() == "1995-12-25T11:00:00+00:00"


# ---------------------------------------------------------------- C izdusum / metin
@test
def c_izdusum_ve_metin():
    x, y = gokyuzu.izdusum(np.array([90.0, 0.0, 0.0, 0.0]), np.array([0.0, 0.0, 90.0, 180.0]))
    assert np.allclose(x, [0, 0, -1, 0], atol=1e-12) and np.allclose(y, [0, 1, 0, -1], atol=1e-12)   # dogu SOLDA, kuzey ustte
    assert poster.tarih_metni("2024-02-14", "21:00") == "February 14, 2024  ·  9:00 PM"
    assert poster.tarih_metni("2024-02-14", "") == "February 14, 2024"
    assert poster.tarih_metni("2024-02-14", "00:05") == "February 14, 2024  ·  12:05 AM"
    assert yer.koordinat_metni(40.7128, -74.006) == "40.7128° N  ·  74.0060° W"
    assert yer.koordinat_metni(-33.8678, 151.2073) == "33.8678° S  ·  151.2073° E"


# ---------------------------------------------------------------- D poster
@test
def d_yalniz_tg_boylari():
    assert set(poster.BOYLAR) == {"8x10", "11x14", "12x18", "16x20", "18x24", "20x30", "24x36"}
    eski = sys.argv
    sys.argv = ["poster.py", "--isimler", "A & B", "--tarih", "2024-02-14", "--yer", "X", "--cift", "LEO_LEO", "--boy", "12x16",
                "--cikti", str(TMP / "x.jpg")]
    try:
        with redirect_stdout(io.StringIO()), open(os.devnull, "w") as dn:
            e2, sys.stderr = sys.stderr, dn
            try:
                poster.main()
                raise AssertionError("12x16 kabul edildi")
            except SystemExit as e:
                assert e.code == 2
            finally:
                sys.stderr = e2
    finally:
        sys.argv = eski


@test
def d_surum_kapisi():
    pin = poster.pinler()
    assert set(poster.SURUM_PAKET) <= set(pin) and pin["pillow"] == "13.0.0"
    poster.surum_kontrol(kurulu=dict(pin), pin=pin)                                  # bilinen PASS
    try:
        poster.surum_kontrol(kurulu=dict(pin, pillow="11.0.0"), pin=pin)             # bilinen FAIL (depo kok pini)
        raise AssertionError("yanlis Pillow gecti")
    except poster.SurumHatasi as e:
        assert "pillow 11.0.0 != 13.0.0" in str(e)
    poster.surum_kontrol()                                                           # bu test ortami pinli venv olmali


def sahte_gokyuzu(utc_dt, lat, lon, mag_sinir=6.0, gezegen=True):
    rng = np.random.default_rng(1)
    n = 600
    r = np.sqrt(rng.uniform(0, 1, n)) * 0.98
    a = rng.uniform(0, 2 * np.pi, n)
    yil = dict(x=r * np.cos(a), y=r * np.sin(a), mag=rng.uniform(-1, 6, n), bv=np.full(n, 0.6), id=np.arange(n))
    cizgi = [("Ori", np.array([[0.1, 0.1], [0.3, 0.2], [0.4, 0.5]]))]
    return dict(yildiz=yil, gezegen=[dict(ad="jupiter barycenter", x=-0.5, y=0.2, mag=-2.0, alt=30.0, az=270.0)], cizgi=cizgi)


def sahte_sembol(d):
    d.mkdir(parents=True, exist_ok=True)
    im = Image.new("RGBA", (400, 300), (0, 0, 0, 0))
    im.paste((216, 152, 47, 255), (50, 50, 350, 250))
    im.save(d / "PISCES_SCORPIO_ana.png")


@test
def d_poster_sahte_gokyuzu_8x10():
    sem = TMP / "sembol"
    sahte_sembol(sem)
    gercek = gokyuzu.gokyuzu
    gokyuzu.gokyuzu = sahte_gokyuzu
    os.environ["YILDIZ_SEMBOL"] = str(sem)
    eski = sys.argv
    out = TMP / "cikti" / "Y_8x10.jpg"
    try:
        sys.argv = ["poster.py", "--isimler", "Emma & Liam", "--tarih", "2024-02-14", "--saat", "21:00", "--yer", "New York, NY, USA",
                    "--cift", "PISCES_SCORPIO", "--lat", "40.7128", "--lon", "-74.0060", "--tz", "America/New_York", "--boy", "8x10",
                    "--cikti", str(out)]
        with redirect_stdout(io.StringIO()) as o:
            rc = poster.main()
        assert rc == 0, o.getvalue()
        assert Image.open(out).size == (2400, 3000)
        k = json.loads(out.with_suffix(".json").read_text(encoding="utf-8"))
        assert k["hatalar"] == [] and k["utc"] == "2024-02-15T02:00:00+00:00" and k["yildiz_sayisi"] == 600
        assert k["sha256"] == hashlib.sha256(out.read_bytes()).hexdigest()
        assert k["metinler"]["isim"] == "EMMA & LIAM" and all(v == 0 for v in k["glif_eksik"].values())
        assert not list(out.parent.glob(".*yaziliyor"))
        # Turkce buyuk harf posterde (O3): isim + TR sehir, glif kapisi ayni islevle
        tr = TMP / "cikti" / "TR_8x10.jpg"
        sys.argv = ["poster.py", "--isimler", "Gökşin & Liam", "--tarih", "2024-02-14", "--saat", "21:00", "--yer", "Diyarbakır, Turkey",
                    "--cift", "PISCES_SCORPIO", "--boy", "8x10", "--cikti", str(tr)]
        with redirect_stdout(io.StringIO()) as o:
            assert poster.main() == 0, o.getvalue()
        m = json.loads(tr.with_suffix(".json").read_text(encoding="utf-8"))
        assert m["metinler"]["isim"] == "GÖKŞİN & LIAM" and m["metinler"]["yer"] == "DİYARBAKIR, TURKEY" and m["glif_eksik"]["isim"] == 0
        # bilinen FAIL (O1): kapi TAMAM degil -> uretim yok, dosya yok
        for yer_m in ("London, ON", "Perth", "Naples"):
            x = TMP / "cikti" / f"X_{yer_m[:3]}.jpg"
            sys.argv = ["poster.py", "--isimler", "Emma & Liam", "--tarih", "2024-02-14", "--saat", "21:00", "--yer", yer_m,
                        "--cift", "PISCES_SCORPIO", "--boy", "8x10", "--cikti", str(x)]
            with redirect_stdout(io.StringIO()):
                assert poster.main() == 1, yer_m
            assert not x.exists() and not x.with_suffix(".json").exists(), yer_m
        # bilinen FAIL: ters cift sirasi ve 12 saat bicimi
        for ek in (["--cift", "SCORPIO_PISCES"], ["--saat", "9:00 PM"]):
            sys.argv = ["poster.py", "--isimler", "Emma & Liam", "--tarih", "2024-02-14", "--saat", "21:00", "--yer", "New York, NY, USA",
                        "--cift", "PISCES_SCORPIO", "--boy", "8x10", "--cikti", str(TMP / "cikti" / "Z.jpg")] + ek
            with redirect_stdout(io.StringIO()):
                assert poster.main() == 1, ek
        # bilinen FAIL (O2): uretim sonrasi kapi FAIL -> dosya YOK (eski PASS dosyasi da silinir), JSON hatalar dolu, gecici dosya yok
        az = lambda *a, **k: dict(sahte_gokyuzu(*a, **k), yildiz={kk: v[:100] for kk, v in sahte_gokyuzu(*a, **k)["yildiz"].items()})  # noqa: E731
        gokyuzu.gokyuzu = az
        sys.argv = ["poster.py", "--isimler", "Emma & Liam", "--tarih", "2024-02-14", "--saat", "21:00", "--yer", "New York, NY, USA",
                    "--cift", "PISCES_SCORPIO", "--boy", "8x10", "--cikti", str(out)]
        with redirect_stdout(io.StringIO()):
            assert poster.main() == 1
        assert not out.exists() and not list(out.parent.glob(".*yaziliyor"))
        assert "yildiz sayisi < 300" in json.loads(out.with_suffix(".json").read_text(encoding="utf-8"))["hatalar"]
        gokyuzu.gokyuzu = sahte_gokyuzu
        # bilinen FAIL: sembol yok -> kapi HATA, uretim yok
        sys.argv[sys.argv.index("PISCES_SCORPIO")] = "LEO_LEO"
        with redirect_stdout(io.StringIO()) as o:
            assert poster.main() == 1
        assert "sembol dosyasi yok" in o.getvalue()
        # bilinen FAIL: YILDIZ_SEMBOL yok
        os.environ.pop("YILDIZ_SEMBOL")
        sys.argv[sys.argv.index("LEO_LEO")] = "PISCES_SCORPIO"
        gokyuzu.gokyuzu = sahte_gokyuzu
        try:
            with redirect_stdout(io.StringIO()):
                poster.main()
            raise AssertionError("YILDIZ_SEMBOL'suz uretim gecti")
        except FileNotFoundError as e:
            assert "YILDIZ_SEMBOL" in str(e)
    finally:
        gokyuzu.gokyuzu = gercek
        os.environ.pop("YILDIZ_SEMBOL", None)
        sys.argv = eski


# ---------------------------------------------------------------- E efemeris
@test
def e_efemeris_kapisi():
    d = TMP / "efem"
    d.mkdir()
    try:
        efemeris.yol("de421", d)
        raise AssertionError("olmayan de421 kabul edildi")
    except efemeris.EfemerisHatasi as e:
        assert "yok" in str(e)
    (d / "de421.bsp").write_bytes(b"bozuk")
    try:
        efemeris.yol("de421", d)
        raise AssertionError("bozuk de421 kabul edildi")
    except efemeris.EfemerisHatasi as e:
        assert "sha256" in str(e)
    k = json.loads((KOK / "data" / "yildiz" / "KAYNAKLAR.json").read_text(encoding="utf-8"))
    de = [x for x in k if x["dosya"] == "de421.bsp"][0]
    assert de["sha256"] == efemeris.DOSYALAR["de421"]["sha256"] and de["bayt"] == efemeris.DOSYALAR["de421"]["bayt"]


@test
def e_depo_veri_sha256():
    """depodaki veri dosyalari KAYNAKLAR.json'daki indirme sha256'siyla bayt bayt ayni (#194 k7: .gitattributes -text)."""
    k = json.loads((KOK / "data" / "yildiz" / "KAYNAKLAR.json").read_text(encoding="utf-8"))
    n = 0
    for x in k:
        p = KOK / "data" / "yildiz" / x["dosya"]
        if x["dosya"] in ("stars.6.json", "constellations.lines.json", "cities15000.zip", "admin1CodesASCII.txt", "countryInfo.txt"):
            assert efemeris.sha256(p) == x["sha256"] and p.stat().st_size == x["bayt"], x["dosya"]
            n += 1
    assert n == 5


@test
def e_indir_sahte_acici():
    veri = b"sahte efemeris " * 100
    eski = dict(efemeris.DOSYALAR["de421"])
    efemeris.BEKLE, eski_bekle = (0, 0), efemeris.BEKLE
    d = TMP / "indir"

    class Cevap(io.BytesIO):
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    cagri = []
    try:
        efemeris.DOSYALAR["de421"].update(bayt=len(veri), sha256=hashlib.sha256(veri).hexdigest())
        try:
            efemeris.indir("de421", d, acici=lambda u, timeout: cagri.append(u) or Cevap(b"yanlis"))
            raise AssertionError("yanlis bayt kabul edildi")
        except efemeris.EfemerisHatasi:
            pass
        assert len(cagri) == 2 and not (d / "de421.bsp").exists() and not list(d.glob("*.indiriliyor"))
        p = efemeris.indir("de421", d, acici=lambda u, timeout: Cevap(veri))
        assert p.read_bytes() == veri
        assert efemeris.indir("de421", d, acici=lambda u, timeout: (_ for _ in ()).throw(AssertionError("tekrar indirdi"))) == p
    finally:
        efemeris.DOSYALAR["de421"].clear()
        efemeris.DOSYALAR["de421"].update(eski)
        efemeris.BEKLE = eski_bekle
        efemeris._DOGRU.clear()


@test
def e_gokyuzu_efemerissiz_durur():
    eski = os.environ.get("YILDIZ_EFEMERIS")
    os.environ["YILDIZ_EFEMERIS"] = str(TMP / "olmayan" / "de421.bsp")
    gokyuzu._sky.cache_clear()
    try:
        gokyuzu.altaz([0.0], [0.0], datetime(2024, 2, 15, 2, tzinfo=timezone.utc), 40.7, -74.0)
        raise AssertionError("efemerissiz hesap yapildi")
    except efemeris.EfemerisHatasi:
        pass
    finally:
        gokyuzu._sky.cache_clear()
        if eski is None:
            os.environ.pop("YILDIZ_EFEMERIS", None)
        else:
            os.environ["YILDIZ_EFEMERIS"] = eski


def main():
    gecen = 0
    for t in TESTLER:
        try:
            t()
            gecen += 1
            print(f"PASS {t.__name__}")
        except Exception:
            print(f"FAIL {t.__name__}")
            traceback.print_exc()
    print(f"{gecen}/{len(TESTLER)} PASS")
    return 0 if gecen == len(TESTLER) else 1


if __name__ == "__main__":
    sys.exit(main())
