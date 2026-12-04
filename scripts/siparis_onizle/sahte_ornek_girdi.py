#!/usr/bin/env python3
"""SAHTE siparis girdisi, GERCEK Etsy adlariyla (4 Ara 2026, Siparis-Hatti-Tamamlama F; siparis-yardimci mod=sahte_ornek). Etsy OKUNMAZ,
receipt YOK, gercek siparis verisi YOK. pw_ornek_girdi.py tabani; fark: Format / Color / Size degerleri ve ciftin kisisellestirme alan adlari
uydurma degil, data/pod/etsy_varyasyon_adlari.json'dan (envanter-oku mod=hat salt okuma ciktisi) AYNEN alinir. Istenen (Format, renk, olcu)
Etsy'de yoksa, ciftin alan adlari veride yoksa ya da hattin okudugu adlarla (kesit_olcum.isim_alanlari + "Your message") ayni degilse
cikis 1 (uydurma adla kosu yapilmaz). Ayni burclu ciftte alanlar "Left name" / "Right name" (D2).
Isimler TESTA / TESTB, mesaj "Test message one"; "Digital, No Names"de isim / mesaj alanlari BOS (gercek No Names ilaninda oldugu gibi).
VARSAYIM: siparis okumasindaki ozellik adlari "Color" / "Size" / "Format" (siparis-kisisel-oku formatted_name; envanterde renk ozelliginin
adi "Primary color"). Bu dosya siparis okumasinin adlarini taklit eder; envanter adini degil.
Kullanim: sahte_ornek_girdi.py CIFT OLCU RENK FORMAT CIKTI_JSON"""
import csv
import json
import sys
from pathlib import Path

KOK = Path(__file__).resolve().parents[2]
ILANLAR = KOK / "data" / "pod" / "pod78_ids.csv"
VERI = KOK / "data" / "pod" / "etsy_varyasyon_adlari.json"
SAHTE = ("TESTA", "TESTB", "Test message one")
NONAME_FMT = "Digital, No Names"
sys.path.insert(0, str(Path(__file__).resolve().parent))
from kesit_olcum import isim_alanlari, olcu_oku  # noqa: E402


def uclu_bul(veri, fmt, renk, olcu):
    for f, c, s in veri["aileler"]["poster"]["uclu"]:
        if f == fmt and c.strip().upper().replace(" ", "_") == renk and olcu_oku(s) == olcu:
            return f, c, s
    return None


def main(a, veri_yol=VERI):
    cift, olcu, renk, fmt, cikti = a
    b1, b2 = sorted(cift.upper().split("_"))
    lid = next((r["listing_id"] for r in csv.DictReader(open(ILANLAR, encoding="utf-8")) if r["cift"].strip().upper() == f"{b1}_{b2}"), None)
    if lid is None:
        print(f"sahte_ornek_girdi: {b1}_{b2} ilani yok", file=sys.stderr)
        return 1
    veri = json.loads(Path(veri_yol).read_text(encoding="utf-8"))
    u = uclu_bul(veri, fmt, renk, olcu)
    if u is None:
        print(f"sahte_ornek_girdi: Etsy'de ({fmt!r}, {renk}, {olcu}) yok (etsy_varyasyon_adlari.json)", file=sys.stderr)
        return 1
    alanlar = set((veri["aileler"]["poster"].get("cift_alanlar") or {}).get(f"{b1}_{b2}") or [])
    adlar = (*isim_alanlari(b1, b2), "Your message")
    if alanlar != set(adlar):
        print(f"sahte_ornek_girdi: {b1}_{b2} alan adlari veride {sorted(alanlar)}, hat {sorted(adlar)}", file=sys.stderr)
        return 1
    deg = ("", "", "") if fmt == NONAME_FMT else SAHTE
    var = [dict(ad=adlar[0], deger=deg[0]), dict(ad=adlar[1], deger=deg[1]), dict(ad=adlar[2], deger=deg[2]),
           dict(ad="Color", deger=u[1]), dict(ad="Size", deger=u[2]), dict(ad="Format", deger=u[0])]
    Path(cikti).write_text(json.dumps({"receipt_id": None, "kalemler": [{"listing_id": int(lid), "sku": "SAHTE-HAT-ORNEK",
                                                                          "varyasyon": var}]}, ensure_ascii=False), encoding="utf-8")
    print(f"sahte_ornek_girdi: sahte KISISEL.json yazildi (gercek Etsy adlari; {'bos isim / mesaj' if fmt == NONAME_FMT else 'TESTA / TESTB'})")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
