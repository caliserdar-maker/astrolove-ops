#!/usr/bin/env python3
"""createDraftListing form govdesi icin liste alanlari (23 Ara 2026). Etsy tekrar eden form anahtarinin yalniz SONUNCUSUNU tutar
(tags=a&tags=b -> b): 99 ilan 1 etiketle acildi. Liste alanlari tek virgullu metin olarak gider, taslaktan sonra geri okunup
karsilastirilir. Eksik cikan taslak durum kaydinda etiket_ok=false kalir; betik o kayit elle cozulmeden yeniden kosmaz."""
from __future__ import annotations

import html

import etsy_common

EN_COK, EN_UZUN = 13, 20


def _parcala(deger) -> list[str]:
    ham = deger.split(",") if isinstance(deger, str) else list(deger or [])
    return [str(x).strip() for x in ham if str(x).strip()]


def _yasak(ad, liste):
    for kural, sinif, rx in etsy_common._METIN_RX:
        for x in liste:
            if sinif == "KESIN" and rx.search(x):
                raise SystemExit(f"DUR: {ad} yasak ifade ({kural}): {x!r}")


def etiket_alani(tags) -> str:
    liste = [str(x).strip() for x in tags]
    if not liste or len(liste) > EN_COK or any(not x or "," in x or len(x) > EN_UZUN for x in liste):
        raise SystemExit(f"DUR: etiket listesi gecersiz: {liste}")
    if len({x.casefold() for x in liste}) != len(liste):
        raise SystemExit(f"DUR: tekrar eden etiket: {liste}")
    _yasak("etiket", liste)
    return ",".join(liste)


def malzeme_alani(materials) -> str:
    liste = _parcala(materials)
    _yasak("materials", liste)
    return ",".join(liste)


def kimlik_alani(kimlikler) -> str:
    return ",".join(str(int(x)) for x in kimlikler)


def etiket_tamam(beklenen, canli) -> bool:
    """Harf buyuklugu ve HTML kacisi farki sayilmaz; eksik, fazla ya da farkli etiket False."""
    def kume(x):
        return sorted(html.unescape(str(t)).strip().casefold() for t in x or [])
    return kume(beklenen) == kume(canli)


def durum_kapisi(created) -> None:
    """Onceki kosuda etiketi eksik kalan taslak varsa DUR (sessizce 'tamam' sayilmaz)."""
    bozuk = {k: v.get("listing_id") for k, v in (created or {}).items() if v.get("etiket_ok") is False}
    if bozuk:
        raise SystemExit(f"DUR: etiketi eksik taslak var: {bozuk}. Etiketi Etsy'de duzelt, sonra durum kaydinda etiket_ok=true yap.")
    eski = [k for k, v in (created or {}).items() if "etiket_ok" not in v]
    if eski:
        print(f"[UYARI] etiketi dogrulanmamis eski kayit: {len(eski)} ({', '.join(map(str, eski[:12]))})", flush=True)


def sonuc_kapisi(res) -> None:
    """Durum kaydedildikten SONRA cagrilir (yeniden kosuda cift taslak acilmasin)."""
    if res.get("etiket_ok") is not True:
        raise SystemExit(f"DUR: {res.get('listing_id')} etiketleri Etsy'de eksik ya da farkli")
