"""camstd_seo_donustur testi (ag yok). Calistir: python -I test_camstd_seo_donustur.py"""
import csv, os, sys, tempfile
from pathlib import Path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import camstd_seo_donustur as D
import camstd_taslak as C

def k(ad, kosul, ayr=""):
    print(("PASS " if kosul else "FAIL ") + ad + ("" if kosul else f" | {str(ayr)[:200]}"), flush=True); return bool(kosul)

def seo(yol, onek, urun, anahtar):
    sut = ["cift", "sku", "en_baslik", "en_etiketler", "en_aciklama"]
    with open(yol, "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f); w.writerow(sut)
        for c in C.CIFTLER:
            a, b = (x.capitalize() for x in c.split("_"))
            tags = ";".join(f"tag{i} {a.lower()}" for i in range(13))
            w.writerow([c, f"{onek}-{c}", C.baslik_beklenen({"urun": anahtar, "cift": c}), tags, f"Desc {c}\n" + C.ARTWORK_NOTE_CAM["en"]])

def main():
    ok = []
    with tempfile.TemporaryDirectory() as t:
        s, o = Path(t, "s"), Path(t, "o"); s.mkdir()
        seo(s / "CAM_SEO.csv", "CAM", "Glass Plaque", "cam"); seo(s / "AKR_SEO.csv", "AKR", "Acrylic Plaque", "standee")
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
        # --- PR #151 inceleme: yasaklar ve baslik kalibi (her biri bilinen FAIL + bilinen PASS)
        cam = next(i for i in il if i["sku"] == "CAM-ARIES_LIBRA"); std = next(i for i in il if i["sku"] == "STD-ARIES_LIBRA")
        def var(i, alan, ek):
            e = dict(i); e[alan] = (i[alan] + " " + ek) if alan != "etiketler" else i[alan][:-1] + [ek]; return C.metin_kontrol(e)
        for ad, i, ek, rx in [("award", cam, "award", "award / standee"), ("standee", std, "standee", "award / standee"),
                              ("Aufsteller", cam, "Aufsteller", "award / standee"), ("trophee", std, "trophée", "award / standee"),
                              ("nagroda", cam, "nagroda", "award / standee"), ("RU nagrada", std, "награда", "award / standee"),
                              ("JA awado", cam, "アワード", "award / standee"), ("cam printed", cam, "printed", "print"),
                              ("cam UV print", cam, "UV print", "print"), ("cam printing", cam, "printing", "print"),
                              ("akrilik engraved", std, "engraved", "engrave"), ("akrilik engraving", std, "engraving", "engrave"),
                              ("trophy", cam, "trophy", "award / standee"), ("trophies", std, "trophies", "award / standee"),
                              ("troféu", cam, "troféu", "award / standee"), ("RU nagradnoy", std, "наградной", "award / standee"),
                              ("cam printable", cam, "printable", "print")]:
            for alan in ("aciklama", "baslik"):
                ok.append(k(f"yasak {ad} {alan} FAIL", any(rx in e for e in var(i, alan, ek)), var(i, alan, ek)))
        ok.append(k("yasak etikette FAIL", any("print" in e for e in var(cam, "etiketler", "uv print")) and any("award" in e for e in var(std, "etiketler", "award"))))
        ok.append(k("cam gravur, akrilik print PASS", not [e for e in var(cam, "aciklama", "engraved") if "yasak" in e] and not [e for e in var(std, "aciklama", "printed") if "yasak" in e]))
        ok.append(k("kutu talimati 'Printed in capitals' camda yasak degil", not [e for e in C.metin_kontrol(cam) if "kutu" in e], C.metin_kontrol(cam)))
        ok.append(k("cam kutu/talimat 'Engraved in capitals' PASS, akrilik 'Printed'", "Engraved in capitals" in C.sorular(cam)[0]["instructions"]
                    and "Printed in capitals" in C.sorular(std)[0]["instructions"] and "Engraved as you type" in C.sorular(cam)[2]["instructions"]))
        ok.append(k("cam talimatinda printed FAIL", any("yasak" in e for e in C.metin_kontrol(dict(cam, talimat=cam["talimat"].replace("engraved in", "printed in"))))))
        ok.append(k("akrilik talimatinda engraved FAIL", any("yasak" in e for e in C.metin_kontrol(dict(std, talimat=std["talimat"].replace("printed in", "engraved in"))))))
        ok.append(k("156 baslik kaliba uyar (Cancer dahil)", all(C.baslik_beklenen(i) == i["baslik"] for i in il)))
        ok.append(k("beklenen baslik cam", C.baslik_beklenen(cam) == "Aries and Libra Glass Plaque, Custom Personalized Engraved Zodiac Gift, Aries Gifts, Libra Gifts", C.baslik_beklenen(cam)))
        ok.append(k("beklenen baslik akrilik", C.baslik_beklenen(std) == "Aries and Libra Acrylic Plaque, Custom Personalized Printed Zodiac Gift, Aries Gifts, Libra Gifts"))
        ok.append(k("beklenen baslik ayni burc tek Gifts", C.baslik_beklenen(z) == "Leo and Leo Acrylic Plaque, Custom Personalized Printed Zodiac Gift, Leo Gifts", C.baslik_beklenen(z)))
        ok.append(k("beklenen baslik Cancer", C.baslik_beklenen(dict(cam, cift="CANCER_LIBRA")) == "Cancer and Libra Glass Plaque, Custom Personalized Engraved Cancer Zodiac Gift, Cancer Gifts, Libra Gifts"))
        for ad, bas in [("fazladan sozcuk", cam["baslik"].replace("Custom", "Custom Lovely")), ("eksik Gifts", cam["baslik"].replace(", Libra Gifts", "")),
                        ("yanlis urun adi", cam["baslik"].replace("Glass", "Acrylic")), ("Printed camda", cam["baslik"].replace("Engraved", "Printed"))]:
            ok.append(k(f"baslik kalibi FAIL: {ad}", any("baslik kalibi" in e for e in C.metin_kontrol(dict(cam, baslik=bas)))))
        ok.append(k("profil / bolum adlari plaque", C.URUN["cam"]["profil"] == "Glass Plaque US" and C.URUN["standee"]["profil"] == "Acrylic Plaque US"
                    and C.URUN["cam"]["bolum"] == "Zodiac Glass Plaques" and C.URUN["standee"]["bolum"] == "Zodiac Acrylic Plaques"))
    print(f"{sum(ok)}/{len(ok)}")
    return 0 if all(ok) else 1

if __name__ == "__main__":
    sys.exit(main())
