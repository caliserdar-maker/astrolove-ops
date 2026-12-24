#!/usr/bin/env python3
"""Dogum haritasi urunlerinin BAGIMSIZ gok hesabi (24 Ara 2026; ozel_uret.py ve ozel_kapi.py kullanir). Urunun kendi hesap kodu (paketteki gok.py) cagrilmaz.
Gezegenler: astronomy-engine (yayinci: hata en cok 1 yay dakikasi), gercek tutulum, gunun ekinoksu. Yukselen ve tepe noktasi: gorunen yildiz zamanindan."""
import math
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

BURC = "Aries Taurus Gemini Cancer Leo Virgo Libra Scorpio Sagittarius Capricorn Aquarius Pisces".split()
GEZEGEN = ["Sun", "Moon", "Mercury", "Venus", "Mars", "Jupiter", "Saturn", "Uranus", "Neptune", "Pluto"]


def _zaman(z):
    import astronomy as A
    return A.Time((z - datetime(2000, 1, 1, 12, tzinfo=timezone.utc)).total_seconds() / 86400)


def boylam(z):
    """saat dilimli zaman -> {gezegen: tutulum boylami, derece}"""
    import astronomy as A
    t = _zaman(z)
    return {b: (A.SunPosition(t).elon if b == "Sun" else A.Ecliptic(A.GeoVector(getattr(A.Body, b), t, True)).elon) for b in GEZEGEN}


def koseler(z, enlem, boylam_):
    """(yukselen, tepe noktasi) derece"""
    import astronomy as A
    t = _zaman(z)
    e = math.radians(23.4392911 - .0130042 * t.ut / 36525)
    a, f = math.radians((A.SiderealTime(t) * 15 + boylam_) % 360), math.radians(enlem)
    return (math.degrees(math.atan2(math.cos(a), -(math.sin(a) * math.cos(e) + math.tan(f) * math.sin(e)))) % 360, math.degrees(math.atan2(math.sin(a), math.cos(a) * math.cos(e))) % 360)


def burc(l):
    return BURC[int(l % 360 // 30)]


def an(tarih, saat, tz):
    return datetime.fromisoformat(f"{tarih}T{saat}").replace(tzinfo=ZoneInfo(tz))


def gun(tarih, tz):
    """o yerde takvim gununun basi ve sonu"""
    b = an(tarih, "00:00", tz)
    return b, datetime.combine(b.date() + timedelta(1), b.time().replace(tzinfo=None), b.tzinfo)


def fark(a, b):
    return abs((a - b + 180) % 360 - 180)


def sinira(l):
    """burc sinirina uzaklik, derece"""
    return min(l % 30, 30 - l % 30)


def burc_kesin(tarih, saat, tz, urun):
    """urunun boylamlari (urun: [{gezegen: derece}], saatli: tek an; saatsiz: gunun basi ve sonu) bu hesapla ayni burclari veriyor ve burclar kesin mi (sinira .02 dereceden uzak).
    -> (gecti, neden): neden yalniz gezegen adi tasir"""
    anlar = [an(tarih, saat, tz)] if saat else list(gun(tarih, tz))
    for z, u in zip(anlar, urun, strict=True):
        b = boylam(z)
        for g in GEZEGEN:
            if fark(b[g], u[g]) > .25:
                return False, f"{g} hesabi tutmuyor"
            if burc(b[g]) != burc(u[g]) or sinira(b[g]) < .02:
                return False, f"{g} burc sinirinda"
    return True, ""
