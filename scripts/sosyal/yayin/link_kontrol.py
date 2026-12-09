#!/usr/bin/env python3
"""K5 link aktif kapisi icin Etsy salt okuma (sosyal-link-kontrol is akisi; kilit_bekle.py'den sonra).
Magazanin AKTIF ilan listesi okunur: GET /shops/{ETSY_SHOP_ID}/listings/active (limit 100, sayfali; yalniz x-api-key, OAuth/token
yok; ortak istemci etsy_common.Etsy + APIKeyStore). /listings/batch KULLANILMAZ: silinmis tek ilan tum istegi 404 yapar (depo
olcumu 9 Ara 2026, scripts/etsy/ilan_durum_magaza.py). 78 poster ilaninin (data/pod/pod78_ids.csv) her biri: aktif listede varsa
'active', yoksa 'aktif_listede_yok' (inactive / draft / silinmis / sold_out ayrilmaz; hepsi yayin yok).
Sayim uyusmazligi (toplanan != count, count degisti, sayfa siniri): dosya YINE yazilir ("kesik": true), listede gorunen ilan
kesin aktiftir, gorunmeyen 'aktif_listede_yok' (yalniz o ilan bloke olur, sistem durmaz), cikis 1. count yok ya da istemci DUR'u
(kota tabani, HTTP hatasi): dosya YAZILMAZ, cikis 2 (30 saat sonra K5 tum satirlari durdurur: fail closed, uyari dosyasi).
Sonuc Drive <link_durum_yolu>: {"olcum": ISO UTC, "kaynak", "ilanlar": {listing_id: durum}}. Aktif olmayan ilan: cikis 1.
Not: kota tabani (KOTA_SINIRI 10) istemcide ilk yanittan sonra her istekten once uygulanir; ilk istekte kalan kota bilinmez.
Bu uc noktanin bu magazadaki davranisi henuz olculmedi: ilk kosu (salt okuma) olcumdur; count / sayfa sayisi logda."""
import json
import os
import sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import icerik  # noqa: E402
from ortak import Hata, drive_yaz, log  # noqa: E402

AZAMI_SAYFA = 30


def olc(api, ids, dukkan, simdi=None):
    """(durum sozlugu, aktif olmayanlar, istek sayisi, kesik notu). count hic yoksa Hata."""
    simdi = simdi or datetime.now(timezone.utc)
    aktif, off, n, sayi, kesik = set(), 0, 0, None, ""
    while True:
        j = api.get(f"/shops/{dukkan}/listings/active", params={"limit": 100, "offset": off}) or {}
        n += 1
        s = j.get("results") or []
        c = j.get("count")
        if not isinstance(c, int):
            raise Hata("count yok; dosya yazilmadi")
        if sayi is not None and c != sayi:
            kesik = f"okuma sirasinda count degisti ({sayi} -> {c})"
        sayi = c
        aktif |= {str(x.get("listing_id")) for x in s if isinstance(x, dict)}
        off += len(s)
        if not s or off >= c:
            break
        if n >= AZAMI_SAYFA:
            kesik = f"{AZAMI_SAYFA} sayfa siniri"
            break
    if not kesik and (off != sayi or len(aktif) != sayi):
        kesik = f"{len(aktif)} ilan / count {sayi}"
    ilan = {i: ("active" if i in aktif else "aktif_listede_yok") for i in ids}
    pasif = sorted(i for i, st in ilan.items() if st != "active")
    d = {"olcum": simdi.isoformat(), "kaynak": "Etsy GET /shops/{id}/listings/active (x-api-key, salt okuma)", "ilanlar": ilan}
    if kesik:
        d["kesik"] = kesik
    return d, pasif, n, kesik


def main(argv=None, api=None, simdi=None):
    ids = sorted(icerik.poster78())
    yol = icerik.ayar().get("link_durum_yolu") or ""
    dukkan = os.environ.get("ETSY_SHOP_ID", "").strip()
    if len(ids) != 78 or not yol or not dukkan.isdigit():
        log(f"DUR: pod78_ids {len(ids)} ilan (78 olmali) / link_durum_yolu {'var' if yol else 'YOK'} / ETSY_SHOP_ID {'var' if dukkan else 'YOK'}")
        return 2
    try:
        if api is None:
            sys.path.insert(0, str(icerik.KOK / "scripts/etsy"))
            import etsy_common as E
            api = E.Etsy(E.APIKeyStore(os.environ.get("ETSY_API_KEY", ""), os.environ.get("ETSY_SHARED_SECRET", "")))
        d, pasif, n, kesik = olc(api, ids, dukkan, simdi)
        drive_yaz(yol, json.dumps(d, sort_keys=True))
    except Hata as e:
        log(f"DUR: {e}")
        return 2
    except SystemExit as e:   # etsy_common DUR'lari (kota tabani, HTTP hatasi) SystemExit verir
        log(f"DUR: Etsy istemcisi: {e}")
        return 2
    log(f"LINK: {len(ids)} poster ilani; aktif {len(ids) - len(pasif)}, aktif listede yok {len(pasif)} {' '.join(pasif)} | istek {n}"
        + (f" | KESIK OKUMA: {kesik}" if kesik else ""))
    return 1 if (pasif or kesik) else 0


if __name__ == "__main__":
    sys.exit(main())
