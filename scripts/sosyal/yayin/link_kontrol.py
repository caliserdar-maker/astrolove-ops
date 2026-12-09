#!/usr/bin/env python3
"""K5 link aktif kapisi icin Etsy salt okuma (sosyal-link-kontrol is akisi; kilit_bekle.py'den sonra).
78 poster ilani (data/pod/pod78_ids.csv) TEK istekle okunur: GET /listings/batch?listing_ids=<78> (yalniz x-api-key; OAuth/token yok;
ortak istemci etsy_common.Etsy + APIKeyStore: kota sert tabani KOTA_SINIRI=10 her istekten once). Sonuc Drive
<link_durum_yolu> (config/sosyal_icerik.json): {"olcum": ISO UTC, "kaynak", "ilanlar": {listing_id: state}}.
Kesik okuma (sonuc sayisi != istenen) DUR, dosya yazilmaz. Aktif olmayan ilan: dosya yazilir (sosyal-yayin o ilanin satirini
yayinlamaz) ve cikis 1. Yazim yok."""
import json
import os
import sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import icerik  # noqa: E402
from ortak import Hata, drive_yaz, log  # noqa: E402


def olc(api, ids, simdi=None):
    """(durum sozlugu, aktif olmayanlar). Kesik okumada Hata."""
    simdi = simdi or datetime.now(timezone.utc)
    j = api.get("/listings/batch", params={"listing_ids": ",".join(ids)}) or {}
    sonuc = j.get("results") or []
    ilan = {str(r.get("listing_id")): str(r.get("state") or "") for r in sonuc if isinstance(r, dict)}
    if len(sonuc) != len(ids) or set(ilan) != set(ids):
        raise Hata(f"kesik okuma: {len(ilan)}/{len(ids)} ilan dondu; dosya yazilmadi")
    pasif = sorted(i for i, st in ilan.items() if st != "active")
    return {"olcum": simdi.isoformat(), "kaynak": "Etsy GET /listings/batch (x-api-key, salt okuma)", "ilanlar": ilan}, pasif


def main(argv=None, api=None, simdi=None):
    ids = sorted(icerik.poster78())
    if len(ids) != 78:
        log(f"DUR: pod78_ids.csv {len(ids)} ilan (78 olmali)")
        return 2
    try:
        if api is None:
            sys.path.insert(0, str(icerik.KOK / "scripts/etsy"))
            import etsy_common as E
            api = E.Etsy(E.APIKeyStore(os.environ.get("ETSY_API_KEY", ""), os.environ.get("ETSY_SHARED_SECRET", "")))
        d, pasif = olc(api, ids, simdi)
        drive_yaz(icerik.ayar().get("link_durum_yolu") or "-", json.dumps(d, sort_keys=True))
    except Hata as e:
        log(f"DUR: {e}")
        return 2
    log(f"LINK: {len(ids)} ilan okundu, aktif {len(ids) - len(pasif)}, aktif degil {len(pasif)} {' '.join(pasif)}")
    return 1 if pasif else 0


if __name__ == "__main__":
    sys.exit(main())
