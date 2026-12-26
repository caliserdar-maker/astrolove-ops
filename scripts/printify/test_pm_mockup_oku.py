#!/usr/bin/env python3
"""pm_mockup_oku sahte test (ag yok): izinsiz uc ve GET disi DUR; siparis projeksiyonunda adres/musteri alani yok; tablolar yazilir."""
import json
import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import kolye_katalog as K  # noqa: E402
import pm_mockup_oku as P  # noqa: E402

HATA = []


def k(ad, kosul):
    print(("OK  " if kosul else "HATA") + " " + ad)
    if not kosul:
        HATA.append(ad)


for yontem, yol in (("POST", "/v1/shops/1/products.json"), ("GET", "/v1/shops/1/products/abc.json"),
                    ("GET", "/v1/uploads/images.json"), ("GET", "/v1/shops/1/orders/abc.json"), ("PUT", "/v1/shops/1/orders.json")):
    try:
        K.istek(yontem, yol, "x")
        k(f"DUR {yontem} {yol}", False)
    except SystemExit:
        k(f"DUR {yontem} {yol}", True)

SAHTE = {
    "/v1/shops.json": [{"id": 1, "title": "AstroLoveArt", "sales_channel": "etsy"}],
    "/v1/shops/1/products.json": {"data": [{"id": "p1", "title": "Zodiac Poster", "blueprint_id": 282, "print_provider_id": 234,
                                            "external": {"id": "4570145103", "handle": "h"}, "variants": [{"title": "8x10", "is_enabled": True}],
                                            "images": [{"src": "https://evil.example.com/a.jpg", "position": "front", "variant_ids": [1]}]}],
                                  "last_page": 1},
    "/v1/shops/1/orders.json": {"data": [{"id": "o1", "created_at": "t", "status": "fulfilled", "address_to": {"first_name": "GIZLI",
                                          "address1": "GIZLI SOKAK", "email": "gizli@x"},
                                          "line_items": [{"product_id": "p1", "blueprint_id": 282, "print_provider_id": 234, "variant_id": 9,
                                                          "quantity": 1, "metadata": {"variant_label": "16x24", "country": "US", "title": "T"}}]}],
                                "last_page": 1},
    "/v1/catalog/blueprints/282.json": {"title": "Matte Vertical Posters", "images": []},
    "/v1/catalog/blueprints/282/print_providers.json": [{"id": 234, "title": "Today's Graphics", "location": {"country": "US"}}],
    "/v1/catalog/blueprints/282/print_providers/234/variants.json": {"variants": [{"id": 9, "title": "16\" x 24\""}]},
}
K.get = lambda yol, anahtar, params=None: (200, SAHTE.get(yol, {"_hata": 404})) if yol in SAHTE else (404, {"_hata": 404})
os.environ["PRINTIFY_API_KEY"] = "SAHTEANAHTAR123"
with tempfile.TemporaryDirectory() as d:
    sys.argv = ["x", d]
    P.main()
    tum = "".join(p.read_text(encoding="utf-8") for p in Path(d).glob("*.*"))
    k("adres/musteri ciktida yok", "GIZLI" not in tum and "gizli@" not in tum)
    k("anahtar ciktida yok", "SAHTEANAHTAR123" not in tum)
    oz = json.loads((Path(d) / "ozet.json").read_text(encoding="utf-8"))
    k("urun okundu, etsy id", oz["urunler"][0]["external_id"] == "4570145103")
    k("siparis satiri saglayici", oz["siparis_satir"][0]["print_provider_id"] == 234)
    k("izinsiz gorsel host indirilmez", oz["gorsel"][0]["sonuc"] == "izinsiz host")
    k("boy cozumu", oz["katalog"]["282"]["saglayicilar"][0]["varyant"][0]["boy"] == "16x24")
    k("tablolar", all((Path(d) / f).exists() for f in ("URUNLER.csv", "SIPARIS_SATIR.csv", "BOY_SAGLAYICI.csv", "GORSEL.csv", "RAPOR.md")))
print("SONUC", "HATA " + str(HATA) if HATA else "TAMAM")
sys.exit(1 if HATA else 0)
