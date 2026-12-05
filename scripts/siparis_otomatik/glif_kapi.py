#!/usr/bin/env python3
"""Glif kapisi (5 Ara 2026, Merkez KARARLAR_20261205_77 madde 3; SIKILASTIRMA): isim ve mesajdaki her karakter, motorun kullandigi gercek
yazi tipinin cmap tablosunda yoksa URETILMEZ. Yazi tipleri (olcum, sha256 ilk 16): isim Cinzel.ttf (f4d83d34d1f6c741), mesaj
EBGaramond-Italic.ttf (bba2c4499c93c961); motor d2b414ee motor_gpt/font ve kisisel-v1 assets/fonts AYNI dosyalar (siparis_v2, siparis-giris
yeni ve eski yol). Isim motorda BUYUK harfle cizilir (siparis_kapi.py isim.upper()): hem yazildigi hem BUYUK bicim denetlenir (siki).
Bosluk / bicim karakterleri de cmap'te olmali. Bagimlilik yok: sfnt 'cmap' tablosu (bicim 4 ve 12) burada okunur.
Deger BASMAZ: yalniz alan adi ve "glif yok" sayisi. Kullanim (modul): eksik_glifler(metin, font_yolu) -> eksik karakter SAYISI."""
import struct
from functools import lru_cache
from pathlib import Path


@lru_cache(maxsize=8)
def cmap(yol):
    """-> unicode kod noktasi kumesi (frozenset). Bicim 12 (3,10 / 0,4+) varsa o, yoksa bicim 4 (3,1 / 0,3)."""
    b = Path(yol).read_bytes()
    if b[:4] not in (b"\x00\x01\x00\x00", b"OTTO", b"true"):
        raise ValueError("sfnt degil")
    n = struct.unpack(">H", b[4:6])[0]
    tablo = None
    for i in range(n):
        etiket, _, ofs, _ = struct.unpack(">4sIII", b[12 + 16 * i: 28 + 16 * i])
        if etiket == b"cmap":
            tablo = ofs
    if tablo is None:
        raise ValueError("cmap yok")
    say = struct.unpack(">H", b[tablo + 2: tablo + 4])[0]
    alt = []
    for i in range(say):
        pid, eid, o = struct.unpack(">HHI", b[tablo + 4 + 8 * i: tablo + 12 + 8 * i])
        alt.append((pid, eid, tablo + o))
    kume = set()
    for pid, eid, o in alt:
        bicim = struct.unpack(">H", b[o:o + 2])[0]
        if bicim == 12 and (pid, eid) in ((3, 10), (0, 4), (0, 6)):
            ng = struct.unpack(">I", b[o + 12:o + 16])[0]
            for g in range(ng):
                bas, son, gid = struct.unpack(">III", b[o + 16 + 12 * g: o + 28 + 12 * g])
                kume.update(range(bas, son + 1))
        elif bicim == 4 and (pid, eid) in ((3, 1), (0, 3), (0, 4)):
            seg2 = struct.unpack(">H", b[o + 6:o + 8])[0]
            seg = seg2 // 2
            sonlar = struct.unpack(f">{seg}H", b[o + 14:o + 14 + seg2])
            baslar = struct.unpack(f">{seg}H", b[o + 16 + seg2:o + 16 + 2 * seg2])
            deltalar = struct.unpack(f">{seg}h", b[o + 16 + 2 * seg2:o + 16 + 3 * seg2])
            ro_ofs = o + 16 + 3 * seg2
            rolar = struct.unpack(f">{seg}H", b[ro_ofs:ro_ofs + seg2])
            for k in range(seg):
                for c in range(baslar[k], sonlar[k] + 1):
                    if c == 0xFFFF:
                        continue
                    if rolar[k] == 0:
                        gid = (c + deltalar[k]) & 0xFFFF
                    else:
                        p = ro_ofs + 2 * k + rolar[k] + 2 * (c - baslar[k])
                        gid = struct.unpack(">H", b[p:p + 2])[0]
                        gid = (gid + deltalar[k]) & 0xFFFF if gid else 0
                    if gid:
                        kume.add(c)
    if not kume:
        raise ValueError("desteklenen cmap alt tablosu yok")
    return frozenset(kume)


def eksik_glifler(metin, font_yolu, buyuk=False):
    k = cmap(str(font_yolu))
    m = str(metin) + (str(metin).upper() if buyuk else "")
    return sum(1 for ch in set(m) if ord(ch) not in k)
