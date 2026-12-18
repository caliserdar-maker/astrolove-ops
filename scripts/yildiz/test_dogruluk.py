#!/usr/bin/env python3
"""Dogruluk testi (18 Ara 2026): hattin yukseklik/azimutu bagimsiz bir hesapla karsilastirilir; sapma < 0,5 derece.

Hat      : d3-celestial katalog konumu + skyfield (de421) -> gokyuzu.altaz
Bagimsiz : astropy (ERFA; IERS otomatik indirme KAPALI) + SIMBAD ICRS konumu (koddaki sabit degerler; Sesame ag cagrisi YOK)
Ucuncu   : Yale BSC5 (ybsc5.gz, ayri katalog; depoda yok, efemeris.py --bsc5 indirir + sha256) konumu + astropy.
On kosul : de421.bsp ve ybsc5.gz sha256 dogrulanmis (efemeris.py); scripts/yildiz/requirements_test.txt venv'i.
           CI: hat-o3-test 'yildiz-dogruluk' isi (tek ag istisnasi indirme adimi; test adimi agsiz).
Ayrica   : ayni katalog konumuyla astropy (yalniz matematik farki) ve Polaris yuksekligi ~ enlem (+-0,7 derece) kontrolu.
Kirilma iki tarafta da KAPALI (astropy pressure=0; skyfield altaz() sicaklik/basinc verilmeden).
Cikis: 0 PASS, 1 FAIL. Sonuc JSON stdout + --json dosyasi.
"""
import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import efemeris  # noqa: E402
import gokyuzu  # noqa: E402

from astropy.utils import iers  # noqa: E402

iers.conf.auto_download = False          # test agsiz: astropy IERS-A indirmez (paketteki IERS-B kullanilir)


def _ag_yok(*a, **k):
    raise AssertionError("gercek ag acilmaya calisildi")


import skyfield.api  # noqa: E402,F401  (iokit ice aktarmada urlopen('') yoklamasi; ag kapanmadan once)
import socket  # noqa: E402
import urllib.request  # noqa: E402

socket.socket = _ag_yok                  # AG KAPALI (emsal test_metricool_yedek.py:19-25); dosyalar once efemeris.py ile indirilir
socket.create_connection = _ag_yok
urllib.request.urlopen = _ag_yok

# SIMBAD ICRS J2000 (18 Ara 2026 pilotunda Sesame ile ayni cikti)
SIMBAD_YEDEK = {"Sirius": (101.28715533, -16.71611586, 32349), "Betelgeuse": (88.79293899, 7.40706399, 27989),
                "Polaris": (37.95456067, 89.26410897, 11767), "Vega": (279.23473479, 38.78368896, 91262)}
SENARYO = [  # (ad, enlem, boylam, utc)
    ("New York 14 Feb 2024 21:00 EST", 40.71427, -74.00597, datetime(2024, 2, 15, 2, 0, tzinfo=timezone.utc)),
    ("Istanbul 1 Jul 2010 23:30 EEST", 41.01384, 28.94966, datetime(2010, 7, 1, 20, 30, tzinfo=timezone.utc)),
    ("Sydney 25 Dec 1995 22:00 AEDT", -33.86785, 151.20732, datetime(1995, 12, 25, 11, 0, tzinfo=timezone.utc)),
]
ESIK = 0.5


HR = {"Sirius": 2491, "Betelgeuse": 2061, "Polaris": 424, "Vega": 7001}


def bsc5(hr):
    """Yale BSC5 (ybsc5.gz, J2000; ayri katalog) -> RA, Dec derece."""
    import gzip
    for line in gzip.open(efemeris.yol("bsc5"), "rt", encoding="latin-1"):
        if int(line[0:4]) == hr:
            ra = (int(line[75:77]) + int(line[77:79]) / 60 + float(line[79:83]) / 3600) * 15
            dec = int(line[84:86]) + int(line[86:88]) / 60 + int(line[88:90]) / 3600
            return ra, (-dec if line[83] == "-" else dec)
    raise KeyError(hr)


def simbad(ad):
    ra, dec, _ = SIMBAD_YEDEK[ad]
    return ra, dec, "sabit"


def astropy_altaz(ra, dec, lat, lon, utc):
    import astropy.units as u
    from astropy.coordinates import AltAz, EarthLocation, SkyCoord
    from astropy.time import Time
    yer = EarthLocation(lat=lat * u.deg, lon=lon * u.deg, height=0 * u.m)
    c = SkyCoord(ra=ra * u.deg, dec=dec * u.deg, frame="icrs")
    aa = c.transform_to(AltAz(obstime=Time(utc), location=yer, pressure=0 * u.hPa))
    return float(aa.alt.deg), float(aa.az.deg)


def acisal(a1, z1, a2, z2):
    a1, z1, a2, z2 = map(np.radians, (a1, z1, a2, z2))
    c = np.sin(a1) * np.sin(a2) + np.cos(a1) * np.cos(a2) * np.cos(z1 - z2)
    return float(np.degrees(np.arccos(np.clip(c, -1, 1))))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--json")
    a = ap.parse_args()
    kat = gokyuzu.yildizlar()
    satirlar, gecti = [], True
    for sen, lat, lon, utc in SENARYO:
        for ad, (_, _, hip) in SIMBAD_YEDEK.items():
            i = int(np.where(kat["id"] == hip)[0][0])
            kra, kdec = float(kat["ra"][i]), float(kat["dec"][i])
            h_alt, h_az = (float(v[0]) for v in gokyuzu.altaz([kra], [kdec], utc, lat, lon))
            sra, sdec, kaynak = simbad(ad)
            b_alt, b_az = astropy_altaz(sra, sdec, lat, lon, utc)
            m_alt, m_az = astropy_altaz(kra, kdec, lat, lon, utc)
            y_alt, y_az = astropy_altaz(*bsc5(HR[ad]), lat, lon, utc)
            d_bsc = acisal(h_alt, h_az, y_alt, y_az)
            ok_bsc = d_bsc < ESIK
            d_bag = acisal(h_alt, h_az, b_alt, b_az)
            d_mat = acisal(h_alt, h_az, m_alt, m_az)
            ok = d_bag < ESIK and ok_bsc
            gecti &= ok
            satirlar.append(dict(senaryo=sen, yildiz=ad, hat_alt=round(h_alt, 4), hat_az=round(h_az, 4),
                                 astropy_simbad_alt=round(b_alt, 4), astropy_simbad_az=round(b_az, 4),
                                 sapma_derece=round(d_bag, 5), sapma_ayni_katalog=round(d_mat, 5), sapma_bsc5_astropy=round(d_bsc, 5),
                                 simbad_kaynak=kaynak, gecti=ok))
            print(f"{sen:34s} {ad:10s} hat alt {h_alt:8.3f} az {h_az:8.3f} | astropy+SIMBAD alt {b_alt:8.3f} az {b_az:8.3f}"
                  f" | sapma {d_bag:.4f} (ayni katalog {d_mat:.4f}; BSC5 {d_bsc:.4f}) [{kaynak}] {'OK' if ok else 'FAIL'}")
        # Polaris ~ enlem (kuzey yarimkure)
        if lat > 0:
            i = int(np.where(kat["id"] == 11767)[0][0])
            p_alt = float(gokyuzu.altaz([kat["ra"][i]], [kat["dec"][i]], utc, lat, lon)[0][0])
            ok = abs(p_alt - lat) < 0.75
            gecti &= ok
            satirlar.append(dict(senaryo=sen, kontrol="Polaris yuksekligi - enlem", fark=round(p_alt - lat, 4), gecti=ok))
            print(f"{sen:34s} Polaris yukseklik {p_alt:.3f} - enlem {lat:.3f} = {p_alt - lat:+.3f} {'OK' if ok else 'FAIL'}")
    maks = max(s["sapma_derece"] for s in satirlar if "sapma_derece" in s)
    sonuc = dict(esik_derece=ESIK, en_buyuk_sapma=maks, gecti=bool(gecti), satirlar=satirlar)
    if a.json:
        Path(a.json).write_text(json.dumps(sonuc, ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"EN BUYUK SAPMA {maks:.4f} derece (esik {ESIK}) -> {'PASS' if gecti else 'FAIL'}")
    return 0 if gecti else 1


if __name__ == "__main__":
    sys.exit(main())
