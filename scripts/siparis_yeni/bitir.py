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
dosyalar = [f for f in bekle.lsjson(e["CIKTI_UZAK"], "-M") if f.get("Name", "").startswith("AstroLoveArt_") and not f.get("IsDir")] if rc == "0" else []
ad = {"2": "belirsiz", "3": "yarim" if e["TUR"] == "etsy" else "belirsiz"}.get(rc)   # yarim = Etsy okumasiyla yeniden denenebilir; formda duzeltilmis bilgi kaybolmasin
if rc == "0" and e["KONTROL"]:                             # cok urun / formdaki boy, renk farkli: "tamam" denmez
    ad = "kontrol_et"
    print(f"::warning title=KONTROL ET::{e['KONTROL']}")
sys.exit(bekle.sonuc(e, rc == "0", dosyalar, e["GITHUB_RUN_ID"], time.time(), e.get("NEDEN", "")[:300], durum_ad=ad))
