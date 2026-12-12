#!/usr/bin/env python3
"""camstd-taslak-yaz: DURUM.json Drive'a geri yazilmadan ONCE kapi (Merkez 10 Ara: DURUM kalici yer).

Kullanim: python3 scripts/etsy/camstd_durum_kapi.py <ilk_DURUM.json | -> <yeni_DURUM.json>
  ilk = kilitten sonra Drive'dan inen DURUM (ilk kosu: "-"). Cikis 0 = yazilabilir, 1 = YAZMA (Drive'daki DURUM korunur).
Kapilar:
  sema: ust anahtarlar yalniz ilanlar / tamam / gorsel / video / pilot_girdi (5 girdi adi + yuk ozeti -> sha256 hex); tamam = sku listesi; ilanlar = {sku: {listing_id, asama}};
        listing_id pozitif tamsayi ya da "BELIRSIZ"; sku bilinen 156 ilandan (CAM-/STD- + 78 cift).
  sir: token / secret / Bearer / refresh / access_token metni yok.
  geri gitme yok: ilk DURUM'daki her 'tamam' sku yeni DURUM'da da tamam; ilk DURUM'daki her tamsayi listing_id yeni DURUM'da ayni;
        ilk DURUM'da pilot_girdi varsa yeni DURUM'da birebir ayni (pilot onayinin girdisi degismez / silinmez).
"""
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from camstd_taslak import CIFTLER, PILOT_ANAHTAR  # noqa: E402

ANAHTAR = {"ilanlar", "tamam", "gorsel", "video", "pilot_girdi"}
HEX64 = re.compile(r"[0-9a-f]{64}")
SKU = {f"{u}-{c}" for u in ("CAM", "STD") for c in CIFTLER}
SIR = re.compile(r"(token|secret|bearer|refresh|password)", re.I)


def lid_dogru(v):
    return v == "BELIRSIZ" or (type(v) is int and v > 0)


def sema(D):
    h = []
    if not isinstance(D, dict):
        return ["DURUM sozluk degil"]
    if not set(D) <= ANAHTAR:
        h.append(f"beklenmeyen anahtar {sorted(set(D) - ANAHTAR)}")
    t = D.get("tamam", [])
    if not isinstance(t, list) or not all(isinstance(x, str) and x in SKU for x in t) or len(set(t)) != len(t):
        h.append("tamam listesi gecersiz")
    I = D.get("ilanlar", {})
    if not isinstance(I, dict):
        h.append("ilanlar sozluk degil")
    else:
        for sku, T in I.items():
            if sku not in SKU or not isinstance(T, dict):
                h.append(f"ilan kaydi gecersiz {sku[:40]}")
            elif "listing_id" in T and not lid_dogru(T["listing_id"]):
                h.append(f"{sku} listing_id gecersiz")
    for a in ("gorsel", "video"):
        if not isinstance(D.get(a, {}), dict) or not set(D.get(a, {})) <= SKU:
            h.append(f"{a} gecersiz")
    if isinstance(D.get("video"), dict) and isinstance(I, dict):      # video[sku] = o ilanin listing_id'si (video_ilan / yaz_ilan kaydi)
        for sku, v in D["video"].items():
            if not (type(v) is int and v > 0 and ((I.get(sku) or {}).get("listing_id") == v)):
                h.append(f"{sku} video kaydi ilanin listing_id'sine esit degil")
    if "pilot_girdi" in D:
        P = D["pilot_girdi"]
        if not isinstance(P, dict) or set(P) != set(PILOT_ANAHTAR) or not all(isinstance(v, str) and HEX64.fullmatch(v) for v in P.values()):
            h.append("pilot_girdi gecersiz")
    if SIR.search(json.dumps(D)):
        h.append("DURUM'da sir benzeri metin")
    return h


def geri_gitme(D0, D1):
    h = []
    eksik = set(D0.get("tamam") or []) - set(D1.get("tamam") or [])
    if eksik:
        h.append(f"tamam geri gitti {sorted(eksik)[:5]}")
    for sku, T in (D0.get("ilanlar") or {}).items():
        v = (T or {}).get("listing_id")
        if type(v) is int and ((D1.get("ilanlar") or {}).get(sku) or {}).get("listing_id") != v:
            h.append(f"{sku} listing_id {v} degisti / silindi")
    for sku, v in (D0.get("video") or {}).items():          # video kaydi geri gitmez: silinirse ikinci video yuklenebilir (inceleme 12 Ara ORTA-1)
        if (D1.get("video") or {}).get(sku) != v:
            h.append(f"{sku} video kaydi {v} degisti / silindi")
    for sku, T in (D0.get("ilanlar") or {}).items():
        a0, a1 = (T or {}).get("asama"), (((D1.get("ilanlar") or {}).get(sku)) or {}).get("asama")
        if a0 == "tamam" and a1 != "tamam":
            h.append(f"{sku} asama tamam'dan geri gitti ({a1})")
    if "pilot_girdi" in D0 and D1.get("pilot_girdi") != D0["pilot_girdi"]:
        h.append("pilot_girdi degisti / silindi")
    return h


def kapi(ilk, yeni):
    try:
        D1 = json.loads(Path(yeni).read_text(encoding="utf-8"))
    except Exception as e:  # noqa: BLE001
        return [f"yeni DURUM okunamadi {type(e).__name__}"]
    h = sema(D1)
    if ilk != "-":
        try:
            D0 = json.loads(Path(ilk).read_text(encoding="utf-8"))
        except Exception as e:  # noqa: BLE001
            return h + [f"ilk DURUM okunamadi {type(e).__name__}"]
        h += geri_gitme(D0, D1)
    return h


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("kullanim: camstd_durum_kapi.py <ilk | -> <yeni>")
    H = kapi(sys.argv[1], sys.argv[2])
    for x in H:
        print(f"::error::DURUM kapisi: {x}")
    print("DURUM kapisi " + ("FAIL" if H else "PASS"))
    sys.exit(1 if H else 0)
