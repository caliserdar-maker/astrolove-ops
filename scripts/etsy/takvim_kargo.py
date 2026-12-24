#!/usr/bin/env python3
"""Basili 2027 takvimi icin kargo profili: YALNIZ ABD, ucretsiz (Serdar 24 Ara 2026 13:24 "Evet": iki takvim ilani taslak). Takvim yalniz ABD'de basilir ve ABD'ye gider;
magazada boyle bir profil yoksa acilir. Hicbir ilana ve var olan hicbir profile yazmaz.

  --mod kuru : SALT OKUMA. Profil var mi, gonderilecek istek ne: PLAN.json.
  --mod yaz  : --confirm TAKVIM_KARGO_YAZ (is akisinda serdar-yayin onayi). Profil yoksa TEK istekle acar, geri okur; varsa yalniz denetler.
Cikis adresi (ulke, posta kodu) referans posterin profilinden alinir ve ABD degilse DUR. Ortam: ETSY_API_KEY, ETSY_SHARED_SECRET, ETSY_SHOP_ID, TOKEN_FILE."""
import argparse
import os
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import set_ilan_ac as S  # noqa: E402

A, E = S.A, S.E
CONFIRM = "TAKVIM_KARGO_YAZ"
REFERANS = "4570143387"                  # canli poster (set_takvim.json "referans")
AD, URETIM, TESLIM = "US Free Wall Calendar", (5, 10), (2, 5)          # teslim: Printify ABD standart 2-5 is gunu (urun sayfasi, 23 Ara okundu)
HEDEF = [("US", 0.0, 0.0)]
ISTEK, TUR = 12, 5


def govde(ulke, posta):
    b = dict(title=AD, origin_country_iso=ulke, primary_cost=0, secondary_cost=0, min_processing_time=URETIM[0], max_processing_time=URETIM[1], processing_time_unit="business_days",
             destination_country_iso="US", min_delivery_days=TESLIM[0], max_delivery_days=TESLIM[1])
    return dict(b, origin_postal_code=posta) if posta else b


class Istemci(A.Istemci):
    """Izinli tek yazim: hazirlanan govdeyle profil acmak (yalniz izin aniyken)."""
    profil_izni = None

    def _izin(self, yontem, yol, veri=None):
        m = str(yontem).upper()
        if m == "GET" or (self.profil_izni is not None and m == "POST" and re.fullmatch(r"/shops/\d+/shipping-profiles", yol) and veri == self.profil_izni):
            return
        raise SystemExit(f"YASAK yazma: {m} {yol}")


def profiller(api, shop):
    j = api.get(f"/shops/{shop}/shipping-profiles") or {}
    r = j.get("results")
    if not isinstance(r, list) or not r or j.get("count", len(r)) != len(r):
        A.dur(f"kargo profilleri okunamadi ya da kesik: {len(r or [])} / {j.get('count')}")
    return r


def bizim(p):
    return A.duz(p.get("title")).casefold() == AD.casefold()


def oteki(R):
    """Bizim olmayan profillerin ozeti: yazimdan once ve sonra ayni olmali."""
    return {x["shipping_profile_id"]: (x.get("title"), x.get("origin_country_iso"), S.hedef_ulkeler(x)) for x in R if not bizim(x)}


def uygun(p):
    h = p.get("shipping_profile_destinations") or []
    return S.hedef_ulkeler(p) == HEDEF and p.get("origin_country_iso") == "US" and (h[0].get("min_delivery_days"), h[0].get("max_delivery_days")) == TESLIM


def bul(R, bekle=False):
    """-> bizim profil ya da None; ayni adla birden cok profil DUR. Yapi beklenen gibi degilse DUR; bekle=True (yazimdan sonraki okuma) ise None (henuz hazir degil)."""
    v = [p for p in R if bizim(p)]
    if len(v) > 1:
        A.dur(f"{AD!r} adiyla {len(v)} profil var; elle bakilmali")
    if v and not uygun(v[0]):
        if bekle:
            return None
        A.dur(f"{AD!r} profili beklenen gibi degil: {S.hedef_ulkeler(v[0])}, cikis {v[0].get('origin_country_iso')}")
    return v[0] if v else None


def islem(p):
    """Profil duzeyindeki islem suresi (bilgi; ilanin suresini hazirlik tanimi belirler)."""
    return [p.get("min_processing_days"), p.get("max_processing_days")]


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mod", required=True, choices=["kuru", "yaz"])
    ap.add_argument("--confirm", default="")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    if a.mod == "yaz" and a.confirm != CONFIRM:
        A.dur(f"--mod yaz icin --confirm {CONFIRM}")
    key, sec, shop = (os.environ[k] for k in ("ETSY_API_KEY", "ETSY_SHARED_SECRET", "ETSY_SHOP_ID"))
    E.mask(key)
    E.mask(sec)
    store = E.TokenStore(os.environ["TOKEN_FILE"], key, sec)
    if store.needs_refresh():
        store.refresh()
    api = Istemci(store)
    once = profiller(api, shop)
    p, eski = bul(once), oteki(once)          # karsilastirma ozeti yazimdan ONCE hesaplanir
    if p:
        A.kaydet(a.out, "SONUC.json", dict(sonuc="VAR", no=p["shipping_profile_id"], islem=islem(p)))
        E.log(f"SONUC PASS: profil zaten var, no {p['shipping_profile_id']} | kota {api.remaining}")
        return 0
    L = api.get(f"/listings/{REFERANS}") or {}
    ref = [x for x in once if x.get("shipping_profile_id") == L.get("shipping_profile_id")]
    if L.get("state") != "active" or len(ref) != 1 or ref[0].get("origin_country_iso") != "US":
        A.dur(f"referans posterin profili bulunamadi ya da cikisi ABD degil: {[x.get('origin_country_iso') for x in ref]}")
    b = govde("US", ref[0].get("origin_postal_code"))
    A.kaydet(a.out, "PLAN.json", dict(istek=b, profil_sayisi=len(once)))
    E.log(f"PLAN: {AD!r} acilacak, yalniz ABD, ucretsiz, teslim {TESLIM} | kota {api.remaining}")
    if a.mod == "kuru":
        return 0
    if api.remaining is None or int(api.remaining) < ISTEK + E.KOTA_SINIRI:
        A.dur(f"kalan kota {api.remaining}; hicbir sey yazilmadi")
    api.profil_izni = b
    try:
        r = api._call("POST", f"/shops/{shop}/shipping-profiles", data=b, tek=True)          # tek gonderim: cevap gelmezse DUR, sonraki kosu listede bulur
    finally:
        api.profil_izni = None
    for i in range(TUR):
        i and time.sleep(A.BEKLE_SN)
        sonra = profiller(api, shop)
        p = bul(sonra, bekle=i < TUR - 1)
        if p:
            break
    if not p or p["shipping_profile_id"] != (r or {}).get("shipping_profile_id") or eski != oteki(sonra):
        A.dur(f"yeni profil beklenen gibi geri okunmadi (cevap {(r or {}).get('shipping_profile_id')}); yeniden yazmadan once --mod kuru")
    A.kaydet(a.out, "SONUC.json", dict(sonuc="ACILDI", no=p["shipping_profile_id"], islem=islem(p)))
    E.log(f"SONUC PASS: profil acildi, no {p['shipping_profile_id']} | oteki {len(once)} profil ayni | kota {api.remaining}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
