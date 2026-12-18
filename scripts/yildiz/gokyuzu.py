#!/usr/bin/env python3
"""Yildiz haritasi: belirli bir an ve yerdeki gokyuzu (18 Ara 2026, U2 pilot). Ag cagrisi YOK.

Veri (data/yildiz, sha256 data/yildiz/KAYNAKLAR.json'da; YILDIZ_VERI ile degistirilebilir):
  stars.6.json              d3-celestial (BSD-3, (c) 2015 Olaf Frohn): V <= 6 yildizlar, J2000 RA/Dec (GeoJSON boylam = RA,
                            -180..180), mag, B-V.
  constellations.lines.json d3-celestial (BSD-3): 88 takimyildiz cizgisi (IAU tabanli), J2000.
  de421.bsp                 NASA JPL gezegen efemerisi (1900-2050); Dunya konumu (sapinma) ve gezegenler. DEPODA YOK:
                            efemeris.py indirir, sha256 dogrulanmadan yuklenmez (YILDIZ_EFEMERIS).
Hesap: skyfield (MIT). Gozlemci WGS84 enlem/boylam; gorunen konum (presesyon, nutasyon, sapinma); KIRILMA YOK
(gokyuzu haritasi geleneksel olarak geometrik ufku cizer; kirilma ufukta ~0,5 derece, 10 derecede ~0,1).
Izdusum: zenit merkezli stereografik; r = tan(z/2) (z = 90 - yukseklik), ufuk r = 1. Kuzey yukari, DOGU SOLDA
(basin ustunde tutulan gokyuzu haritasi gelenegi). x = -r sin(az), y = r cos(az).
"""
import json
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import efemeris  # noqa: E402

VERI = efemeris.VERI
GEZEGENLER = [("mercury", 199), ("venus", 299), ("mars", 499), ("jupiter barycenter", 5), ("saturn barycenter", 6)]


@lru_cache(maxsize=1)
def _sky():
    from skyfield.api import load, load_file
    ts = load.timescale(builtin=True)
    eph = load_file(str(efemeris.yol("de421")))          # sha256 dogrulanmis; yoksa EfemerisHatasi
    return ts, eph


@lru_cache(maxsize=1)
def yildizlar():
    d = json.loads((VERI / "stars.6.json").read_text(encoding="utf-8"))
    ids, ra, dec, mag, bv = [], [], [], [], []
    for f in d["features"]:
        lon, lat = f["geometry"]["coordinates"]
        ids.append(f["id"]); ra.append(lon % 360.0); dec.append(lat)
        mag.append(float(f["properties"]["mag"]))
        try:
            bv.append(float(f["properties"].get("bv") or 0.6))
        except ValueError:
            bv.append(0.6)
    return dict(id=np.array(ids), ra=np.array(ra), dec=np.array(dec), mag=np.array(mag), bv=np.array(bv))


@lru_cache(maxsize=1)
def cizgiler():
    d = json.loads((VERI / "constellations.lines.json").read_text(encoding="utf-8"))
    out = []
    for f in d["features"]:
        for parca in f["geometry"]["coordinates"]:
            out.append((f["id"], np.array([[lon % 360.0, lat] for lon, lat in parca])))
    return out


def _birim(ra, dec):
    ra, dec = np.radians(ra), np.radians(dec)
    return np.stack([np.cos(dec) * np.cos(ra), np.cos(dec) * np.sin(ra), np.sin(dec)], -1)


def _radec(v):
    v = v / np.linalg.norm(v, axis=-1, keepdims=True)
    return np.degrees(np.arctan2(v[..., 1], v[..., 0])) % 360.0, np.degrees(np.arcsin(np.clip(v[..., 2], -1, 1)))


def altaz(ra_deg, dec_deg, utc_dt, lat, lon):
    """J2000 (ICRS) RA/Dec dizileri -> gorunen yukseklik, azimut (derece; az kuzeyden doguya)."""
    from skyfield.api import Star, wgs84
    ts, eph = _sky()
    t = ts.from_datetime(utc_dt)
    gozlemci = eph["earth"] + wgs84.latlon(lat, lon)
    s = Star(ra_hours=np.asarray(ra_deg) / 15.0, dec_degrees=np.asarray(dec_deg))
    alt, az, _ = gozlemci.at(t).observe(s).apparent().altaz()
    return alt.degrees, az.degrees


def gezegenler(utc_dt, lat, lon):
    from skyfield.api import wgs84
    from skyfield.magnitudelib import planetary_magnitude
    ts, eph = _sky()
    t = ts.from_datetime(utc_dt)
    gozlemci = eph["earth"] + wgs84.latlon(lat, lon)
    out = []
    for ad, _ in GEZEGENLER:
        ast = gozlemci.at(t).observe(eph[ad])
        alt, az, _ = ast.apparent().altaz()
        try:
            m = float(planetary_magnitude(ast))
        except Exception:
            m = 0.0
        if not np.isfinite(m):
            m = 0.0
        out.append(dict(ad=ad, alt=float(alt.degrees), az=float(az.degrees), mag=m))
    return out


def izdusum(alt, az):
    """-> x, y (ufuk = 1; kuzey +y, dogu -x)."""
    z = np.radians(90.0 - np.asarray(alt))
    r = np.tan(z / 2.0)
    a = np.radians(az)
    return -r * np.sin(a), r * np.cos(a)


def cizgi_parcalari(utc_dt, lat, lon, adim=12):
    """Takimyildiz cizgileri: her kenar buyuk daire boyunca `adim` noktaya bolunur, ufkun altindaki kisim kirpilir.
    -> [(takimyildiz, Nx2 xy dizisi), ...]"""
    parcalar = cizgiler()
    noktalar, sahip = [], []
    for k, (tid, p) in enumerate(parcalar):
        v = _birim(p[:, 0], p[:, 1])
        for i in range(len(v) - 1):
            a, b = v[i], v[i + 1]
            om = np.arccos(np.clip(np.dot(a, b), -1, 1))
            t = np.linspace(0, 1, adim)
            if om < 1e-9:
                seg = np.repeat(a[None], adim, 0)
            else:
                seg = (np.sin((1 - t) * om)[:, None] * a + np.sin(t * om)[:, None] * b) / np.sin(om)
            noktalar.append(seg); sahip.append((tid, k, i))
    tum = np.concatenate(noktalar)
    ra, dec = _radec(tum)
    alt, az = altaz(ra, dec, utc_dt, lat, lon)
    x, y = izdusum(alt, az)
    out = []
    for j, (tid, _, _) in enumerate(sahip):
        s = slice(j * adim, (j + 1) * adim)
        al, xs, ys = alt[s], x[s], y[s]
        ust = al >= 0
        if not ust.any():
            continue
        # ufkun ustundeki ardisik parcalar; ufuk gecisinde dogrusal kirpma
        i = 0
        while i < adim:
            if not ust[i]:
                i += 1; continue
            j0 = i
            while i < adim and ust[i]:
                i += 1
            j1 = i
            px, py = list(xs[j0:j1]), list(ys[j0:j1])
            if j0 > 0:
                f = al[j0] / (al[j0] - al[j0 - 1])
                px.insert(0, xs[j0] + f * (xs[j0 - 1] - xs[j0])); py.insert(0, ys[j0] + f * (ys[j0 - 1] - ys[j0]))
            if j1 < adim:
                f = al[j1 - 1] / (al[j1 - 1] - al[j1])
                px.append(xs[j1 - 1] + f * (xs[j1] - xs[j1 - 1])); py.append(ys[j1 - 1] + f * (ys[j1] - ys[j1 - 1]))
            if len(px) >= 2:
                out.append((tid, np.stack([px, py], -1)))
    return out


def gokyuzu(utc_dt, lat, lon, mag_sinir=6.0, gezegen=True):
    """Ufkun ustundeki yildizlar (+ gezegenler) ve cizgiler, izdusum koordinatlariyla."""
    y = yildizlar()
    sec = y["mag"] <= mag_sinir
    alt, az = altaz(y["ra"][sec], y["dec"][sec], utc_dt, lat, lon)
    ust = alt >= 0
    x, yy = izdusum(alt[ust], az[ust])
    yildiz = dict(x=x, y=yy, mag=y["mag"][sec][ust], bv=y["bv"][sec][ust], id=y["id"][sec][ust])
    gz = []
    if gezegen:
        for g in gezegenler(utc_dt, lat, lon):
            if g["alt"] >= 0:
                gx, gy = izdusum(g["alt"], g["az"])
                gz.append(dict(g, x=float(gx), y=float(gy)))
    return dict(yildiz=yildiz, gezegen=gz, cizgi=cizgi_parcalari(utc_dt, lat, lon))
