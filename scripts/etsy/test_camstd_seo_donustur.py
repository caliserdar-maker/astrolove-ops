"""camstd_seo_donustur testi (ag yok). Calistir: python -I test_camstd_seo_donustur.py"""
import csv, os, sys, tempfile
from pathlib import Path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import camstd_seo_donustur as D
import camstd_taslak as C

def k(ad, kosul, ayr=""):
    print(("PASS " if kosul else "FAIL ") + ad + ("" if kosul else f" | {str(ayr)[:200]}"), flush=True); return bool(kosul)

def seo(yol, onek, urun):
    sut = ["cift", "sku", "en_baslik", "en_etiketler", "en_aciklama"]
    with open(yol, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f); w.writerow(sut)
        for c in C.CIFTLER:
            a, b = (x.capitalize() for x in c.split("_"))
            tags = ";".join(f"tag{i} {a.lower()}" for i in range(13))
            w.writerow([c, f"{onek}-{c}", f"{a} and {b} {urun}, Custom Gift", tags, f"Desc {c}\n" + C.ARTWORK_NOTE_CAM["en"]])

def main():
    ok = []
    with tempfile.TemporaryDirectory() as t:
        s, o = Path(t, "s"), Path(t, "o"); s.mkdir()
        seo(s / "CAM_SEO.csv", "CAM", "Glass Plaque"); seo(s / "AKR_SEO.csv", "AKR", "Acrylic Plaque")
        n = D.donustur(s, o)
        il, h = C.ilanlar_yukle(str(o / "ILAN_METIN_156.csv"), str(o / "ACIKLAMA_CAM.txt"), str(o / "ACIKLAMA_STANDEE.txt"))
        ok.append(k("156 satir, yapi hatasi yok", n == 156 and len(il) == 156 and not h, h))
        ok.append(k("AKR- SKU STD- olur", {x["sku"] for x in il if x["urun"] == "standee"} == {f"STD-{c}" for c in C.CIFTLER}))
        x = next(i for i in il if i["sku"] == "CAM-ARIES_LIBRA")
        ok.append(k("ilana ozel aciklama okunur", x["aciklama"].startswith("Desc ARIES_LIBRA"), x["aciklama"][:40]))
        ok.append(k("baslik kapisi 'Aries and Libra Glass Plaque'", not [e for e in C.metin_kontrol(x) if "baslik" in e], C.metin_kontrol(x)))
        y = dict(x, baslik="Aries Libra Zodiac Couple Glass Award, Gift")
        ok.append(k("eski baslik FAIL", any("baslik cift/urun" in e for e in C.metin_kontrol(y))))
        z = next(i for i in il if i["sku"] == "STD-LEO_LEO")
        ok.append(k("esit burc talimati left/right", z["talimat"].startswith("Name under Leo (left), name under Leo (right) (up to 11 letters each"), z["talimat"][:80]))
    print(f"{sum(ok)}/{len(ok)}")
    return 0 if all(ok) else 1

if __name__ == "__main__":
    sys.exit(main())
