#!/usr/bin/env python3
"""(DAL SURUMU) SALT OKUMA, en cok 18 istek: yayindaki 316 ilanin butun alanlari + magaza ayarlari + kategori agaci. Serdar 2 Oca 2027 'Baska hatalar varsa onu da bul.'"""
import json, os, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import etsy_common as E  # noqa: E402
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "guvenlik"))
from log_suz import say  # noqa: E402

AZAMI_ISTEK = 18
EK = "Images,Videos,Translations,Personalization"
MAGAZA = {"bolum": "sections", "iade": "policies/return", "hazirlik": "readiness-state-definitions", "ortak": "production-partners", "kargo": "shipping-profiles"}


class Istemci(E.Etsy):
    sayi = 0

    def _call(self, method, path, params=None, data=None, ok404=False, json_body=None, tek=False):
        if str(method).upper() != "GET":
            raise SystemExit(f"YASAK yazma: {method}")
        if self.sayi >= AZAMI_ISTEK:
            raise SystemExit("DUR: istek siniri")
        Istemci.sayi += 1
        return super()._call(method, path, params=params, data=data, ok404=ok404, json_body=json_body, tek=tek)

    def post_file(self, *a, **k):
        raise SystemExit("YASAK yazma")


def main():
    out = Path("_out"); out.mkdir(exist_ok=True)
    key, shared, shop = (os.environ[k] for k in ("ETSY_API_KEY", "ETSY_SHARED_SECRET", "ETSY_SHOP_ID"))
    E.mask(key); E.mask(shared)
    st = E.TokenStore(os.environ["TOKEN_FILE"], key, shared)
    if st.needs_refresh():
        st.refresh()
    api = Istemci(st)
    idler = json.loads((Path(__file__).parent / "tum_hata_idler.json").read_text())

    def yaz(ad, x):
        t = json.dumps(x, ensure_ascii=False, indent=1)
        if say(t):     # sir_koru.py ile ayni desen: supheli dosya hic yazilmaz, obur dosyalar kaybolmaz; asil tarama degismedi
            print(f"YAZILMADI (sir deseni): {ad}")
            return
        (out / ad).write_text(t, encoding="utf-8")
    nk = nv = 0
    for i in range(0, len(idler), 100):
        p = {"listing_ids": ",".join(idler[i:i + 100])}
        api.kota_kapisi("parca")
        K = (api.get("/listings/batch", params={**p, "includes": EK}) or {}).get("results") or []
        V = (api.get("/listings/batch/inventory", params=p) or {}).get("results") or []
        for x in K:
            x.pop("user_id", None)
        yaz(f"ILAN_{i // 100}.json", K); yaz(f"ENVANTER_{i // 100}.json", V)
        nk += len(K); nv += len(V)
    M = {"magaza": api.get(f"/shops/{shop}")}
    M["magaza"].pop("user_id", None)
    for ad, u in MAGAZA.items():
        M[ad] = api.get(f"/shops/{shop}/{u}", ok404=True)
    for ad, x in M.items():
        yaz(f"M_{ad}.json", x)
    yaz("ALAN.json", {n: api.get(f"/seller-taxonomy/nodes/{n}/properties", ok404=True) for n in ("1027", "2078", "12428")})
    yaz("OZELLIK.json", {n: api.get(f"/shops/{shop}/listings/{n}/properties", ok404=True) for n in ("4652633418",)})
    print(f"ilan {nk} envanter {nv} istek {api.sayi} kalan {api.remaining}")


main()
