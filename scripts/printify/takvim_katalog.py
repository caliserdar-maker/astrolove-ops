#!/usr/bin/env python3
"""Printify TAKVIM katalog SALT OKUMA (Serdar 23 Ara 2026 "ok": fiziksel takvim arastirmasi, yalniz okuma).
Ag katmani kolye_katalog.py'dan gelir: YALNIZ GET ve yalniz /catalog uclari (PY_IZIN). Urun, taslak, siparis, yukleme YOK. Etsy YOK.
Maliyet katalog API'sinde yoktur; rapora "API vermedi" yazilir.
Kullanim: takvim_katalog.py oku <cikti>   (env PRINTIFY_API_KEY)  |  takvim_katalog.py rapor <cikti>   (ag yok)"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kolye_katalog as kk  # noqa: E402

kk.ADAY_RX = re.compile(r"\bcalendars?\b", re.I)
kk.ZORUNLU = {}
kk.UA = "katalog-okuma"


def rapor(cikti):
    ham = Path(cikti) / "ham"
    a = kk.jy(ham, "_adaylar.json") or {}
    L = ["# Printify takvim katalogu (salt okuma, yalniz GET)", "Maliyet: API vermedi."]
    for bid in sorted(a, key=int):
        bp = kk.sozluk(kk.jy(ham, f"bp_{bid}.json"))
        L += ["", f"## {bid} {bp.get('title') or a[bid].get('baslik')} | {bp.get('brand')} | {bp.get('model')}", kk.duz(bp.get("description"))]
        for p in kk.liste(kk.jy(ham, f"bp_{bid}_print_providers.json")):
            pid = p.get("id")
            yer = kk.sozluk(kk.sozluk(kk.jy(ham, f"pp_{pid}.json")).get("location"))
            L += ["", f"### basici {pid} {p.get('title')} | {yer.get('country')} {yer.get('region')} {yer.get('city')}"]
            for v in kk.liste(kk.sozluk(kk.jy(ham, f"bp_{bid}_pp_{pid}_variants.json")).get("variants")):
                ph = kk._ph(v)
                L.append(f"- {v.get('title')} | stok {v.get('is_available')} | alan {len(ph)}: "
                         + "; ".join(f"{n}={w}x{h}" for n, w, h in ph))
            s1 = kk.sozluk(kk.jy(ham, f"bp_{bid}_pp_{pid}_shipping_v1.json"))
            L.append(f"- hazirlik {s1.get('handling_time')}")
            for pr in kk.liste(s1.get("profiles")):
                c = pr.get("countries") or []
                L.append(f"- kargo {','.join(c[:12])}{' ...' + str(len(c)) if len(c) > 12 else ''}: ilk {pr.get('first_item')} ek {pr.get('additional_items')}")
            for f in sorted(ham.glob(f"bp_{bid}_pp_{pid}_shipping_v2_*.json")):
                gor = set()
                for d in kk.liste(kk.sozluk(kk.jy(ham, f.name)).get("data")):
                    at = kk.sozluk(d.get("attributes"))
                    cc = at.get("country")
                    cc = kk.sozluk(cc).get("code") if isinstance(cc, dict) else cc
                    if cc in kk.ULKELER or cc == "REST_OF_THE_WORLD":
                        gor.add(f"{cc}: {at.get('shippingCost')} {at.get('handlingTime')}")
                L += [f"- v2 {f.stem.split('shipping_v2_', 1)[1]} {g}" for g in sorted(gor)]
    (Path(cikti) / "TAKVIM_KATALOG.md").write_text(kk.maskele("\n".join(L)) + "\n", encoding="utf-8")
    kk.log(f"OZET aday {len(a)}")
    return 0 if a else 1


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] not in ("oku", "rapor"):
        sys.exit(__doc__)
    sys.exit(kk.oku(Path(sys.argv[2]) / "ham") if sys.argv[1] == "oku" else rapor(sys.argv[2]))
