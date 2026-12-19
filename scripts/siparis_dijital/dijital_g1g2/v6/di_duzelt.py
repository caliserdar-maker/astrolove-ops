# -*- coding: utf-8 -*-
"""Onayli (v6 oncesi) modullerden gelen metinlere DI kapsamli inceleme duzeltmeleri (INCELEME_DIJITAL_G1G2_KAPSAMLI_20261219,
KARARLAR_20261219_22: tum bulgular uygulanir; duzeltme sablona). Onayli moduller (zengin_mektup, zengin_g2) DEGISMEZ: onayli eski
urunler ayni kalir. v6 icerigi bu tablodan gecer; her satir en az bir kez kullanilmali (kullanilmayan satir = HATA, kontrol())."""

# (bulgu, kaynak anahtari, eski, yeni): kaynak anahtari bilgi icindir; eslesme metin uzerinden.
ONAYLI = [
    ("DI-30", "ZM.KLASIK you miss me", "Being apart never lasts long, and when", "Being apart is only for now, and when"),
    ("DI-23", "ZM.BURC SCORPIO you need an honest talk", "We always find our way back to each other.",
     "We always end up on the same side again."),
    ("DI-22", "ZM.BURC SCORPIO you want to know a secret", "Here's a secret: you're on my mind far more often than I tell you.",
     "Here's a secret: I still replay our first long conversation in my head."),
    ("DI-04", "ZM.ASTRO there's a full moon", "Make a little wish for us, then come back inside and tell me what it was.",
     "Make a little wish for us. Keep it secret, or tell me about it later."),
    ("DI-56", "ZM.ASTRO Mercury is in retrograde",
     "Mercury is in retrograde, so if your phone acts up and plans keep changing, don't take it personally. Blame the planets!",
     "Mercury is in retrograde, the perfect excuse to blame the planets if your phone acts up and plans keep changing."),
    ("DI-28", "ZM.ASTRO you look up at the stars", "remember that {a} and {b}, our two signs, are up there too, in the same sky.",
     "remember that our two signs, {a} and {b}, share this same sky."),
    ("DI-34", "ZG2.KLASIK", "Good for one hug, anytime", "Good for one hug, any time"),
    ("DI-05", "ZM.KLASIK it's the holidays", "the lights, the food, the long cozy evenings.",
     "the lights, the food, the evenings together."),
    ("DI-28", "ZM.ASTRO_AYNI you look up at the stars (ayni burc ciftleri)",
     "remember that {a}, the sign we share, is up there too, in the same sky.",
     "remember that {a}, the sign we share, is part of this same sky."),
]
YALNIZ_FARKLI = {5}         # ZM.ASTRO (iki farkli burc) satiri: ayni burc ciftinde ASTRO_AYNI kullanilir
YALNIZ_AYNI = {8}           # ZM.ASTRO_AYNI satiri
_KULLANILDI = set()


def duzelt(metin):
    """Tablodaki her eski parca metinde varsa yeniyle degisir (sira onemsiz: parcalar ortusmez)."""
    for i, (_, _, eski, yeni) in enumerate(ONAYLI):
        if eski in metin:
            metin = metin.replace(eski, yeni)
            _KULLANILDI.add(i)
    return metin


def sifirla():
    _KULLANILDI.clear()


def kontrol(ayni=False):
    """Cifte uygulanan her satir en az bir kez kullanildi mi (sifirla() sonrasi bir cift uretimi)? Kullanilmayan varsa HATA.
    ayni: ayni burc cifti (a == b)."""
    gerek = [i for i in range(len(ONAYLI)) if i not in (YALNIZ_FARKLI if ayni else YALNIZ_AYNI)]
    eksik = [ONAYLI[i][:2] for i in gerek if i not in _KULLANILDI]
    if eksik:
        raise ValueError(f"DI onayli metin duzeltmesi uygulanamadi: {eksik}")
    return len(gerek)
