#!/usr/bin/env python3
"""Gercek siparisin sonucu (23 Ara 2026): ozel Drive'da link satiri, sure olcumu ve siparis durumu. Yazma kurallari eski hatla ayni: siparis_otomatik/bekle.sonuc.
Ortam: R IZ TUR T0 CIKTI_UZAK HAT_RC (0 gecti, 2 siparis bilgisi belirsiz, 3 Drive baglantisi: yeniden denenebilir, baska: durdu) KONTROL (uretilse de insanin bakacagi neden; bos = yok) NEDEN ISTEK (istek.json; girdi durduysa yok) + bekle.py ortami. Cikis: 0 yalniz PASS."""
import json
import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "siparis_otomatik"))
import bekle  # noqa: E402

e = dict(os.environ)
p = Path(e["ISTEK"])
i = json.loads(p.read_text(encoding="utf-8")) if p.is_file() else {}
e.update(YOL="siparis_yeni", ETIKET=e["R"], CIFT=i.get("cift", "-"), RENK=i.get("renk_ad", "-").upper(), OLCU=i.get("olcu", "-"), TESLIM=i.get("teslim", "-"))
rc = e["HAT_RC"]
dosyalar = []
for n in range(3 if rc == "0" else 0):                     # hat.sh yazdi (rclone hatasiz bitti): bos liste gecici Drive hatasidir
    dosyalar = [f for f in bekle.lsjson(e["CIKTI_UZAK"], "-M") if f.get("Name", "").startswith("AstroLoveArt_") and not f.get("IsDir")]
    if sum(not f["Name"].endswith("_Preview.jpg") for f in dosyalar) >= (5 if i.get("olcu") == "5_Oran" else i.get("dosya_sayisi", 1)):   # tek burc dijital paketi: 4 ZIP + kilavuz; kisiye ozel dijital: urunun dosya sayisi
        break
    time.sleep(float(e.get("LISTE_BEKLE_SN") or 10) * (n < 2))
ad = {"2": "belirsiz", "3": "yarim" if e["TUR"] == "etsy" else "belirsiz"}.get(rc)   # yarim = Etsy okumasiyla yeniden denenebilir; formda duzeltilmis bilgi kaybolmasin
gecti, neden = rc == "0", e.get("NEDEN", "")
if rc == "0" and i.get("olcu") == "5_Oran" and sorted(f["Name"][-4:] for f in dosyalar if not f["Name"].endswith("_Preview.jpg")) != [".pdf"] + [".zip"] * 4:
    dosyalar = []                                          # eksik liste "tamam" diye yazilmasin
if rc == "0" and i.get("dosya_sayisi") and sum(not f["Name"].endswith("_Preview.jpg") for f in dosyalar) != i["dosya_sayisi"]:
    dosyalar = []
if rc == "0" and not dosyalar:
    gecti, ad, neden = None, "kontrol_et", f"dosyalar yazildi ama listelenemedi: Drive'da YENI_{e['GITHUB_RUN_ID']} klasorune bakilmali. {e['KONTROL']}".strip()
elif rc == "0" and e["KONTROL"]:                           # cok urun / form Etsy'den farkli: "tamam" denmez
    ad, neden = "kontrol_et", e["KONTROL"]
if ad == "kontrol_et":
    print(f"::warning title=KONTROL ET::{neden}")
if i.get("teslim") == "baski" and i.get("olcu") == "A4":      # Posterflow ve Print Pigeons ABD'ye gondermiyor (Printify yardim sayfasi 33398560291729, 24 Ara 2026)
    print("::notice title=PRINTIFY A4::Musterinin adresi ABD ise Printify'da basici olarak OPT OnDemand sec")
sys.exit(bekle.sonuc(e, gecti, dosyalar, e["GITHUB_RUN_ID"], time.time(), neden[:450], durum_ad=ad))
