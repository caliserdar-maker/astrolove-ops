#!/usr/bin/env python3
"""SALT OKUMA (Etsy'ye yazma YOK): cam odul + standee ilanlari icin Etsy ayarlari (yeni_urun_plan/PLAN.md bolum 6, adim 9).
GET: shipping-profiles, sections, production-partners, readiness-state-definitions (islem suresi profilleri), policies/return.
Amac: (1) mevcut profil/bolum adlari "Zodiac Glass Plaques", "Zodiac Acrylic Plaques" (eski: Awards / Standees), cam/akrilik kargo profili ile cakisiyor mu;
(2) hangi uretim ortagi kayitli (Printify / Fulfill Engine / Chill var mi; by78 PARTNER 5817638 kim); (3) islem suresi profilleri; (4) iade politikasi.
Kota tabani 10 (CLAUDE.md). Cikti: <out>/CAM_STD_ETSY_AYAR.json + OZET.md. Sir/kimlik yazilmaz.
Kullanim: cam_std_etsy_oku.py --out OUT"""
import argparse
import json
import os
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))

KOTA_TABAN = 10
HEDEF_BOLUM = ("Zodiac Glass Plaques", "Zodiac Acrylic Plaques", "Zodiac Glass Awards", "Zodiac Acrylic Standees")   # eski adlar da cakisma sayilir
HEDEF_PROFIL = ("Glass Plaque US", "Acrylic Plaque US", "Cam odul US", "Standee US", "Glass Award US", "Acrylic Standee US")   # aday adlar (plan bolum 6: "Cam odul US", "Standee US")
ANAHTAR_ORTAK = ("printify", "fulfill", "chill")


def kota(api):
    if api.remaining is not None and int(api.remaining) < KOTA_TABAN:
        raise SystemExit(f"DUR: kota {api.remaining} < {KOTA_TABAN}")


def liste(api, yol, limit=100, anahtar="results"):
    """Sayfalayarak oku; Etsy 'count' ile okunan ayni degilse DUR (kesik okuma; astrolove-ops/CLAUDE.md 7 Kas olcumu)."""
    sonuc, ofs, toplam = [], 0, None
    while True:
        d = api.get(yol, params={"limit": limit, "offset": ofs}) or {}
        kota(api)
        toplam = d.get("count", toplam)
        r = d.get(anahtar) or []
        sonuc += r
        ofs += len(r)
        if not r or toplam is None or ofs >= toplam:
            break
    if toplam is not None and len(sonuc) != toplam:
        raise SystemExit(f"DUR: {yol} kesik okuma: {len(sonuc)} / {toplam}")
    return sonuc, toplam


def duz(api, yol):
    """Sayfalamasiz uc (limit parametresi yok): tek GET, 404 -> bos; count ile sonuc sayisi farkliysa DUR (kesik okuma)."""
    d = api.get(yol, ok404=True) or {}
    kota(api)
    r = d.get("results") or []
    if d.get("count") is not None and d["count"] != len(r):
        raise SystemExit(f"DUR: {yol} kesik okuma: {len(r)} / {d['count']}")
    return r, len(r)


def norm(t):
    """Bolum/profil adi: kucuk harf, sondaki ' (n)' sayac eki atilir."""
    return re.sub(r"\s*\(\d+\)\s*$", "", str(t).strip()).strip().lower()


def calis(api, shop, out):
    out = pathlib.Path(out); out.mkdir(parents=True, exist_ok=True)
    profiller, n_p = liste(api, f"/shops/{shop}/shipping-profiles")
    bolumler, n_b = liste(api, f"/shops/{shop}/sections")
    ortaklar, n_o = duz(api, f"/shops/{shop}/production-partners")
    hazirlik, n_h = liste(api, f"/shops/{shop}/readiness-state-definitions")
    iade, n_i = duz(api, f"/shops/{shop}/policies/return")
    ad = lambda x, k: str(x.get(k) or "")
    sonuc = dict(
        profiller=[dict(shipping_profile_id=p.get("shipping_profile_id"), title=ad(p, "title"), origin_country_iso=p.get("origin_country_iso"),
                        min_processing_days=p.get("min_processing_days"), max_processing_days=p.get("max_processing_days"),
                        processing_days_display_label=p.get("processing_days_display_label")) for p in profiller],
        bolumler=[dict(shop_section_id=b.get("shop_section_id"), title=ad(b, "title"), active_listing_count=b.get("active_listing_count")) for b in bolumler],
        uretim_ortaklari=[dict(production_partner_id=o.get("production_partner_id"), partner_name=ad(o, "partner_name"), location=ad(o, "location")) for o in ortaklar],
        hazirlik_tanimlari=[dict(readiness_state_id=h.get("readiness_state_id"), readiness_state=h.get("readiness_state"),
                                 min_processing_time=h.get("min_processing_time", h.get("min_processing_days")), max_processing_time=h.get("max_processing_time", h.get("max_processing_days")),
                                 processing_time_unit=h.get("processing_time_unit")) for h in hazirlik],
        iade_politikalari=[dict(return_policy_id=r.get("return_policy_id"), accepts_returns=r.get("accepts_returns"),
                                accepts_exchanges=r.get("accepts_exchanges"), return_deadline=r.get("return_deadline")) for r in iade])
    cakisma = dict(
        bolum=[b["title"] for b in sonuc["bolumler"] if norm(b["title"]) in {norm(x) for x in HEDEF_BOLUM}],
        profil=[p["title"] for p in sonuc["profiller"] if norm(p["title"]) in {norm(x) for x in HEDEF_PROFIL}],
        ortak_adaylari=[o for o in sonuc["uretim_ortaklari"] if any(k in (o["partner_name"] + " " + o["location"]).lower() for k in ANAHTAR_ORTAK)])
    sonuc["cakisma"] = cakisma
    sonuc["sayilar"] = dict(profil=n_p, bolum=n_b, ortak=n_o, hazirlik=n_h, iade=n_i, istek=api.calls, kota_kalan=api.remaining)
    (out / "CAM_STD_ETSY_AYAR.json").write_text(json.dumps(sonuc, ensure_ascii=False, indent=1), encoding="utf-8")
    md = ["# Cam / standee Etsy ayarlari (salt okuma)", "",
          f"- Kargo profili: {n_p}; bolum: {n_b}; uretim ortagi: {len(ortaklar)}; hazirlik tanimi: {len(hazirlik)}; iade politikasi: {len(iade)}",
          f"- Cakisan hedef bolum adi: {cakisma['bolum'] or 'yok'}; cakisan hedef profil adi: {cakisma['profil'] or 'yok'}",
          f"- Printify / Fulfill Engine / Chill ortak adayi: {[(o['production_partner_id'], o['partner_name'], o['location']) for o in cakisma['ortak_adaylari']] or 'yok'}",
          "- Uretim ortaklari: " + "; ".join(f"{o['production_partner_id']} {o['partner_name']} ({o['location']})" for o in sonuc["uretim_ortaklari"]),
          "- Bolumler: " + "; ".join(f"{b['title']} ({b['active_listing_count']})" for b in sonuc["bolumler"]),
          "- Kargo profilleri: " + "; ".join(f"{p['shipping_profile_id']} {p['title']}" for p in sonuc["profiller"])]
    (out / "OZET.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("OZET", json.dumps(sonuc["sayilar"], ensure_ascii=False), json.dumps({k: v for k, v in cakisma.items() if k != "ortak_adaylari"}, ensure_ascii=False))
    return sonuc


def main():
    from etsy_common import Etsy, TokenStore, mask
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="_out")
    a = ap.parse_args()
    k, s = os.environ.get("ETSY_API_KEY", ""), os.environ.get("ETSY_SHARED_SECRET", "")
    mask(k); mask(s)
    store = TokenStore(os.environ["TOKEN_FILE"], k, s)
    if store.needs_refresh():
        store.refresh()
    calis(Etsy(store), os.environ["ETSY_SHOP_ID"], a.out)


if __name__ == "__main__":
    main()
