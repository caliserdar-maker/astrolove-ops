"""CAM_SEO.csv + AKR_SEO.csv (12 Ara SEO nihai, 10 dil) -> camstd_taslak.py girdisi (ILAN_METIN_156.csv + 2 aciklama dosyasi).
Yalniz yerel dosya okur/yazar; ag yok. Kullanim: python -I camstd_seo_donustur.py <seo_klasoru> <cikti_klasoru>
- sku: AKR-<CIFT> -> STD-<CIFT> (hat ici urun anahtari 'standee', onek STD).
- etiketler: en_etiketler (';' ayrik) aynen; kisisellestirme_talimati kodun bicimiyle uretilir.
- aciklama: ilana ozel en_aciklama (ILAN_METIN_156.csv'de 'aciklama' sutunu); ACIKLAMA_*.txt ilk satirdan yedek olarak yazilir.
RU etiket kolonu (ru_etiket_LENA_ONAY_BEKLER) ve ceviriler okunmaz."""
import csv
import sys
from pathlib import Path

csv.field_size_limit(10 ** 9)
SUT = ["sku", "urun", "cift", "baslik", "etiketler(13, ;)", "kisisellestirme_talimati", "aciklama"]
URUNLER = (("CAM_SEO.csv", "cam", "CAM-", "CAM-"), ("AKR_SEO.csv", "standee", "AKR-", "STD-"))


def talimat(cift, urun):
    a, b = (x.capitalize() for x in cift.split("_"))
    bas = f"Name under {a} (left), name under {a} (right)" if a == b else f"Name under {a}, name under {b}"
    fiil = "engraved" if urun == "cam" else "printed"   # cam gravur, akrilik baski (12 Ara Merkez)
    return f"{bas} (up to 11 letters each, {fiil} in capitals) and a message (up to 35 characters, including spaces). We send you a preview within 12 hours."


def donustur(seo, cikti):
    satir, acik = [], {}
    for ad, urun, eski, yeni in URUNLER:
        for r in csv.DictReader(open(Path(seo) / ad, encoding="utf-8-sig", newline="")):
            sku = r["sku"].strip()
            if not sku.startswith(eski):
                raise SystemExit(f"{ad}: beklenmeyen SKU {sku}")
            cift = r["cift"].strip()
            satir.append([yeni + sku[len(eski):], urun, cift, r["en_baslik"].strip(), r["en_etiketler"].strip(), talimat(cift, urun), r["en_aciklama"].strip()])
            acik.setdefault(urun, r["en_aciklama"].strip())
    Path(cikti).mkdir(parents=True, exist_ok=True)
    with open(Path(cikti) / "ILAN_METIN_156.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f); w.writerow(SUT); w.writerows(satir)
    (Path(cikti) / "ACIKLAMA_CAM.txt").write_text(acik["cam"], encoding="utf-8")
    (Path(cikti) / "ACIKLAMA_STANDEE.txt").write_text(acik["standee"], encoding="utf-8")
    return len(satir)


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    print("yazildi", donustur(sys.argv[1], sys.argv[2]), "satir")
