#!/usr/bin/env python3
"""Anlik indirilen urunun GERCEK plani (dijital_<URUN>.json) sahte Etsy'de bastan sona: plan kapisi, metin kapisi, taslak, geri okuma, bilinen FAIL ornekleri. Ag KAPALI.
Kullanim: URUN=baris python3 scripts/etsy/test_dijital_ilan_plan.py (URUN yoksa bu testin tanidigi butun urunler)"""
import os
import sys
from pathlib import Path

BURASI = Path(__file__).resolve().parent
_kaynak, _ayrac, _ = (BURASI / "test_dijital_ilan_ac.py").read_text(encoding="utf-8").partition("\n# --- gercek plan")
assert _ayrac, "test_dijital_ilan_ac.py bicimi degismis"
exec(compile(_kaynak, "test_dijital_ilan_ac.py", "exec"))          # noqa: S102  Etsy_, plan, kos, kontrol, yeni

KOK, TAM_OZELLIK = D.PLAN_KOK, dict(OZELLIK)
hepsi = [u for u in D.URUNLER if u != "ayniay" and "sorular" not in json.loads((KOK / f"dijital_{u}.json").read_text(encoding="utf-8"))]          # ayniay ve siparise ozel urunlerin kendi testi var
secili = [os.environ["URUN"]] if os.environ.get("URUN") in hepsi else hepsi
assert secili, "urun yok"
for urun in secili:
    U = json.loads((KOK / f"dijital_{urun}.json").read_text(encoding="utf-8"))
    LINK, NG, ND = re.findall(r"listing/(\d+)", U["aciklama"]), len(U["gorseller"]), len(U["dosyalar"])
    METIN = json.dumps([U["baslik"], U["etiketler"], U["aciklama"], [g["alt"] for g in U["gorseller"]]], ensure_ascii=False)
    NOZ = 0 if D.ozelliksiz(U) else len(OZ_PLAN)
    OZELLIK.clear(); OZELLIK.update({f"Custom{i}": (900 + i, {}) for i in (1, 2, 3)} if D.ozelliksiz(U) else TAM_OZELLIK)          # ozelliksiz planin kategorisi: yalniz Custom1-3 (canli okuma, 2 Oca 2027)
    D.PLAN_KOK = KOK
    D.plan_kur(urun)
    kontrol(f"{urun}: fiyat en cok 4.99, dosyalar 20 MB altinda, plan kesin", 0 < U["fiyat"] <= 4.99 and all(0 < f["bayt"] <= D.AZAMI_BOY for f in U["dosyalar"]) and not U["gecici"] and (U["ozellikler"] or D.ozelliksiz(U)))
    kontrol(f"{urun}: uzun tire, duz tirnak, 'checked by us' yok; magaza linki var", not re.search("[–—]|checked by us", METIN) and not re.search("[\"']", U["baslik"] + U["aciklama"]) and LINK)
    O = (json.loads(Y.read_text(encoding="utf-8")).get("yayin") if (Y := KOK / f"dijital_{urun}_yeni.json").is_file() else None) or {}
    kontrol(f"{urun}: eksigi kalmamis planda yayin sozu aracin kabul ettigi bicimde", O.get("eksik") != [] or D.onay_gecerli(O))          # 2 Oca 2027: bicim hatasi ancak Serdar'in onayindan sonra gorulmustu
    metin = dict(title=U["baslik"], description=U["aciklama"], tags=",".join(U["etiketler"]), alt_text=" ".join(g["alt"] for g in U["gorseller"]))
    kontrol(f"{urun}: metin kapisi temiz (ENGEL)", not E.metin_yasak_kapisi("POST", "/shops/1/listings", data=metin, mod="ENGEL"))
    p, s, d = plan(), Etsy_(), yeni()          # plan() dosyayi ayniay adiyla yazar, kos() onu kosar; icerik bu urunun
    kontrol(f"{urun}: taslak PASS, durum taslak", kos(s, "taslak", d) == 0 and s.ilan[YENI]["state"] == "draft")
    L = s.ilan[YENI]
    kontrol(f"{urun}: canli baslik, aciklama, etiket, fiyat planla ayni", (html.unescape(L["title"]), html.unescape(L["description"]), L["tags"], L["price"]["amount"]) == (U["baslik"], U["aciklama"], U["etiketler"], round(U["fiyat"] * 100)))
    kontrol(f"{urun}: gorsel ve dosyalar sirayla", [html.unescape(x["alt_text"]) for x in L["images"]] == [g["alt"] for g in U["gorseller"]] and [f["filename"] for f in s.dosya[YENI]] == [f["dosya"] for f in U["dosyalar"]])
    kontrol(f"{urun}: yazim sayisi tam, guncelleme (PATCH / PUT listing) ve silme yok", len(s.yazim) == 1 + NG + ND + NOZ and not [y for y in s.yazim if y[0] in ("PATCH", "DELETE") or (y[0] == "PUT" and "/properties/" not in y[1])])
    kontrol(f"{urun}: ayri kontrol PASS, yazim yok", kos(s, "kontrol", d, "") == 0 and len(s.yazim) == 1 + NG + ND + NOZ)
    n = len(s.yazim)
    L["images"][1]["alt_text"] = "baska"
    kontrol(f"{urun}: canli alt metin farkliysa kontrol FAIL", kos(s, "kontrol", d, "") == 1 and len(s.yazim) == n)
    plan(); s = Etsy_(); Path(MEDYA, U["dosyalar"][-1]["dosya"]).write_bytes(b"baska")
    kontrol(f"{urun}: dosya onaylanandan farkliysa DUR, yazim yok", "onaylanandan farkli" in str(kos(s, "taslak", yeni())) and not s.yazim)
    plan(); s = Etsy_(); s.link = {k: "inactive" for k in s.link}
    kontrol(f"{urun}: linkteki ilan yayinda degilse DUR, yazim yok", "yayinda degil" in str(kos(s, "taslak", yeni())) and not s.yazim)
print(f"\n{'FAIL ' + str(HATA) if HATA else 'HEPSI PASS ' + str(secili)}")
sys.exit(1 if HATA else 0)
