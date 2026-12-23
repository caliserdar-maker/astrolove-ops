#!/usr/bin/env python3
"""Printful duvar takvimi SALT OKUMA (Serdar 23 Ara 2026 "ok": fiziksel takvim arastirmasi).
Ag katmani ornament_katalog.istek: GET + yalniz kargo ucreti sorgusu (POST_IZIN). Siparis / urun / mockup / Etsy YOK.
Kullanim: takvim_katalog.py <cikti>   (env PRINTFUL_TOKEN)"""
import json
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ornament_katalog as ok  # noqa: E402

URUNLER = (804, 1643)            # Wall Calendar (blank), Wall Calendar (2027)
KARGO = {20424: "A4 (8.26x11.69)", 20423: "11x17"}
ULKELER = ("US", "CA", "GB", "DE", "AU")


def oku(cikti):
    token = os.environ["PRINTFUL_TOKEN"].strip()
    cikti = Path(cikti)
    cikti.mkdir(parents=True, exist_ok=True)
    L = ["# Printful takvim (salt okuma)"]
    hata = 0
    for u in URUNLER:
        k, j = ok.istek(f"/mockup-generator/printfiles/{u}", token)
        r = j.get("result") if isinstance(j, dict) and isinstance(j.get("result"), dict) else {}
        L.append(f"## {u} printfiles HTTP {k}")
        hata += k != 200
        L += [f"- dosya {p.get('printfile_id')}: {p.get('width')}x{p.get('height')} dpi {p.get('dpi')} {p.get('fill_mode')}" for p in r.get("printfiles", [])]
        L += [f"- varyant {v.get('variant_id')}: {json.dumps(v.get('placements'))}" for v in r.get("variant_printfiles", [])]
    for vid, ad in KARGO.items():
        for c in ULKELER:
            k, j = ok.istek("/shipping/rates", token, {"recipient": {"address1": "1 Main St", "country_code": c, **ok.ADRES[c]},
                                                       "items": [{"variant_id": vid, "quantity": 1}], "currency": "USD"})
            r = j.get("result") if isinstance(j, dict) else None
            if k == 200 and isinstance(r, list):
                L += [f"- kargo {ad} {c}: {x.get('name')} {x.get('rate')} {x.get('currency')} gun {x.get('minDeliveryDays')}-{x.get('maxDeliveryDays')}" for x in r]
            else:
                hata += 1
                L.append(f"- kargo {ad} {c}: HTTP {k} {json.dumps(r)[:200]}")
    (cikti / "PRINTFUL_TAKVIM.md").write_text("\n".join(L).replace(token, "***") + "\n", encoding="utf-8")
    return 1 if hata else 0     # 401 yesil gorunmesin (23 Ara kosu 51312165299)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    sys.exit(oku(sys.argv[1]))
