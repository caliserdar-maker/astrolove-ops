#!/usr/bin/env python3
"""IKILI SET (4647261837) ve UCLU SET (4647162792): liste fiyati yukselir ki %20 indirimden sonra kurusu kurusuna bugunku fiyat ciksin (Serdar 24 Ara 2026 15:43).
Yontem ana ilanla ayni (37,49 -> 29,99). Ayni onayda ikili setin aciklamasina uclu setin linki de girer (Serdar 15:19 "evet"; ilan_link_ekle).
Yalniz FIYAT degisir: boy, renk, adet, SKU, hazirlik, kutu, gorsel, film, kargo okunur ve ayni kaldigi geri okunur. Indirimi bu betik ACMAZ (yalniz Serdar, Etsy sayfasindan).

  --mod kuru : SALT OKUMA. Yedek + tablo (PLAN.json).
  --mod yaz  : --confirm SET_FIYAT_YAZ (is akisinda serdar-yayin onayi). Once iki ilan da denetlenir; sonra ikili fiyat, uclu fiyat, ikili link; her adim geri okunur, ilk
               sorunda durur. Yazilmis adimi atlar; FAIL'den sonra yeniden kosmadan ONCE / SONRA kayitlari karsilastirilir.
  --mod geri : --confirm SET_FIYAT_GERI (serdar-yayin onayi). Fiyatlar bugunku haline doner; linke dokunmaz. ONCE ETSY'DE INDIRIMI KAPAT: aciksa musteri bugunku
               fiyatin da %20 altini oder. Yalniz bu modda, yarim yazilmis fiyat (boyun bugunku ya da yeni fiyati) kabul edilir.
Ortam: ETSY_API_KEY, ETSY_SHARED_SECRET, ETSY_SHOP_ID, TOKEN_FILE."""
import argparse
import os
import sys
import time
from decimal import ROUND_DOWN, ROUND_HALF_UP, Decimal
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ana_ilan_ac as A  # noqa: E402
import ilan_link_ekle as K  # noqa: E402

E, dur = K.E, K.dur
CONFIRM = {"yaz": "SET_FIYAT_YAZ", "geri": "SET_FIYAT_GERI"}
RENKLER = ("Midnight Blue", "Deep Black", "Pure White", "Burgundy Night", "Emerald Night", "Light Cream")
# boy: (bugun, yeni liste)
FIYAT = {
    "ikili": ("4647261837", {'8×10"': ("49.99", "62.49"), '11×14"': ("59.99", "74.99"), '12×16"': ("69.99", "87.49"), '12×18"': ("69.99", "87.49"),
                             '16×20"': ("79.99", "99.99"), '16×24"': ("89.99", "112.49"), '18×24"': ("89.99", "112.49")}),
    "uclu": ("4647162792", {'8×10"': ("59.99", "74.99"), '11×14"': ("69.99", "87.49"), '12×16"': ("79.99", "99.99"), '12×18"': ("79.99", "99.99"),
                            '16×20"': ("89.99", "112.49"), '16×24"': ("99.99", "124.99"), '18×24"': ("99.99", "124.99")}),
}
LINK = dict(ilan="4647261837", hedef="4647162792", ad="Zodiac Couple Set of 3 Prints")
BAG = ("price_on_property", "quantity_on_property", "sku_on_property", "readiness_state_on_property")
ISTEK = 160          # en kotu, on kontrolden sonra: 2 x (7 + 1 + 6 x 7) + link (7 + 1 + 1 + 6 x 7) = 151 istek (5xx tekrarlari haric)


def indirimli(f, yuzde=20):
    """%20 sonrasi; Etsy'nin yuvarlamasi bilinmese de sonuc ayni olmali (asagi ve yakin yuvarlama)."""
    x = Decimal(f) * (100 - yuzde) / 100
    k = {x.quantize(Decimal("0.01"), r) for r in (ROUND_DOWN, ROUND_HALF_UP)}
    return k.pop() if len(k) == 1 else dur(f"{f}: indirimli fiyat yuvarlamaya bagli {sorted(k)}")


class Istemci(K.Istemci):
    """Izinli yazimlar: hazirlanan envanter govdesi (tek ilan) ve link aracinin aciklama yazimi. Baska her yazim YASAK."""
    env_izni = None          # (yol, govde)

    def _call(self, method, path, params=None, data=None, ok404=False, json_body=None, tek=False):
        if str(method).upper() == "PUT" and self.env_izni and (path, json_body) == self.env_izni and not params and data is None:
            return E.Etsy._call(self, method, path, json_body=json_body)
        return super()._call(method, path, params=params, data=data, ok404=ok404, json_body=json_body, tek=tek)


def secenek(inv, urun):
    """-> [(boy, renk, fiyat, adet, acik, hazirlik)]; tabloyla ayni boy ve renkler, bos SKU, fiyat yalniz boya bagli; degilse DUR."""
    s = A.secenekler(inv)
    if sorted(x[:2] for x in s) != sorted((b, r) for b in FIYAT[urun][1] for r in RENKLER):
        dur(f"{urun}: boy / renk listesi beklenen degil")
    if any(p.get("sku") for p in inv["products"]) or list(inv.get(BAG[0]) or []) != [A.P_BOY] or any(inv.get(k) for k in BAG[1:]) or None in {x[5] for x in s}:
        dur(f"{urun}: envanterde beklenmeyen SKU, ozellik bagi ya da bos hazirlik var; yazilirsa kaybolur")
    return s


def fiyatlar(s, urun, i):
    """i: 0 bugun, 1 yeni -> ayni secenekler, yalniz fiyat degisik"""
    T = FIYAT[urun][1]
    return [(b, r, float(T[b][i]), n, a, h) for b, r, _, n, a, h in s]


def govde(s):
    return dict(products=[dict(sku="", property_values=[dict(property_id=A.P_BOY, property_name="Size", values=[b]), dict(property_id=A.P_RENK, property_name="Primary color", values=[r])],
                               offerings=[dict(price=f, quantity=n, is_enabled=a, readiness_state_id=h)]) for b, r, f, n, a, h in s],
                price_on_property=[A.P_BOY], quantity_on_property=[], sku_on_property=[])


def denetle(H, urun, shop, hedef):
    """-> (secenekler, hedef secenekler); fiyatlar tamamen bugunku ya da tamamen yeni degilse DUR (geri: karisik da olur, baska fiyat olmaz)."""
    K.ilan_denetle(H["ilan"], FIYAT[urun][0], shop, urun)
    s = secenek(H["envanter"], urun)
    B, Y = fiyatlar(s, urun, 0), fiyatlar(s, urun, 1)
    if s not in (B, Y) and not (hedef == 0 and all(x in (b, y) for x, b, y in zip(s, B, Y))):
        dur(f"{urun}: canli fiyatlar ne bugunku ne yeni tablo: {sorted({(x[0], x[2]) for x in s})}")
    K.sabit(H)
    return s, fiyatlar(s, urun, hedef)


def fiyat_yaz(api, shop, urun, hedef, out):
    """Taze okuma, yazim, geri okuma. Zaten hedefteyse yazmaz."""
    lid = FIYAT[urun][0]
    H = K.oku(api, shop, lid)
    K.kaydet(out, "ONCE.json", H)
    s, y = denetle(H, urun, shop, hedef)
    if s == y:
        E.log(f"  {urun} {lid}: fiyatlar zaten istenen halde (oteki alanlar bu kosuda karsilastirilmadi)")
        return
    hata, yol = None, f"/listings/{lid}/inventory"
    api.env_izni = (yol, govde(y))
    try:
        api.put_json(yol, govde(y))
    except (SystemExit, Exception) as e:  # noqa: BLE001  cevap kaybolmus olabilir: sonucu geri okuma soyler
        hata = f"{type(e).__name__}: {str(e)[:200]}"
        E.log(f"::warning::yazim cevabi: {hata}")
    finally:
        api.env_izni = None
    S = None
    for i in range(K.TUR):
        i and time.sleep(K.BEKLE_SN)
        son_ok = False
        try:
            S = K.oku(api, shop, lid)
            canli = secenek(S["envanter"], urun)
        except (SystemExit, Exception) as e:  # noqa: BLE001
            E.log(f"::warning::geri okuma {i + 1}/{K.TUR}: {type(e).__name__}: {str(e)[:200]}")
            continue
        son_ok = True
        fark = [x for x in K.farklar(H, S) if x not in ("envanter", "ilan.price")]          # envanter: urun numaralari yenilenebilir, icerigi 'canli' denetler
        ust = A.fiyat(S["ilan"]["price"]) == min(x[2] for x in y) and H["ilan"].get("description") == S["ilan"].get("description")
        if canli == y and ust and not fark:
            break
    if S:
        K.kaydet(out, "SONRA.json", S)
    if not son_ok:
        dur(f"{urun} BELIRSIZ: fiyat yazilmis OLABILIR, geri okuma tamamlanamadi; canli ilan ONCE.json ile karsilastirilmali (yazim cevabi {hata or 'sorunsuz'})")
    if canli != y or not ust or fark:
        dur(f"{urun} geri okuma FAIL: secenek / fiyat {'dogru' if canli == y else 'YANLIS'} (yalniz adet farkliysa arada satis olmus olabilir), ust fiyat + aciklama {'dogru' if ust else 'YANLIS'}, degisen baska alan {fark}, yazim cevabi {hata or 'sorunsuz'}. Yeniden kosmadan ONCE / SONRA karsilastir")
    E.log(f"  {urun} {lid}: 42 secenek yazildi, geri okundu; baska alan degismedi | kota {api.remaining}")


def link_yaz(api, shop, out):
    H = K.oku(api, shop, LINK["ilan"])
    K.kaydet(out, "ONCE.json", H)
    K.ilan_denetle(H["ilan"], LINK["ilan"], shop, "link ilani")
    yeni = K.yeni_metin(H["ilan"].get("description"), "yaz", LINK["hedef"], LINK["ad"])
    if yeni:
        K.yaz(api, shop, LINK["ilan"], H, yeni, out)
    E.log(f"  link: {'yazildi, geri okundu' if yeni else 'zaten var'} | kota {api.remaining}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mod", required=True, choices=["kuru", "yaz", "geri"])
    ap.add_argument("--confirm", default="")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    if a.mod != "kuru" and a.confirm != CONFIRM[a.mod]:
        dur(f"--mod {a.mod} icin --confirm {CONFIRM[a.mod]}")
    for u, (_, T) in FIYAT.items():
        if [b for b, (bugun, yeni) in T.items() if indirimli(yeni) != Decimal(bugun)]:
            dur(f"{u}: tablo tutmuyor; %20 sonrasi bugunku fiyat cikmiyor")
    key, sec, shop = (os.environ[k] for k in ("ETSY_API_KEY", "ETSY_SHARED_SECRET", "ETSY_SHOP_ID"))
    E.mask(key)
    E.mask(sec)
    store = E.TokenStore(os.environ["TOKEN_FILE"], key, sec)
    if store.needs_refresh():
        store.refresh()
    api, hedef, P = Istemci(store), 0 if a.mod == "geri" else 1, {}
    for u, (lid, T) in FIYAT.items():                  # yazimdan ONCE ikisi de
        H = K.oku(api, shop, lid)
        K.kaydet(Path(a.out, u), "ILK.json", H)
        s, y = denetle(H, u, shop, hedef)
        P[u] = dict(ilan=lid, baslik=K.coz(H["ilan"].get("title")), sonuc="ZATEN" if s == y else "YAZILACAK",
                    tablo=[dict(boy=b, canli=next(x[2] for x in s if x[0] == b), hedef=float(T[b][hedef]), yuzde20_sonrasi=float(indirimli(T[b][1]))) for b in T])
        if u == "ikili" and a.mod != "geri":
            metin = K.yeni_metin(H["ilan"].get("description"), "yaz", LINK["hedef"], LINK["ad"])
            metin and K.beyan(metin)
            P["link"] = "YAZILACAK" if metin else "ZATEN"
        E.log(f"  {u} {lid} {P[u]['baslik']}: {P[u]['sonuc']} {[(x['boy'], x['canli'], x['hedef']) for x in P[u]['tablo']]}")
    K.kaydet(a.out, "PLAN.json", dict(P, mod=a.mod, kalan_kota=api.remaining))
    if a.mod == "geri":
        E.log("::warning::GERI: once Etsy'de %20 indirim kapali olmali; aciksa musteri bugunku fiyatin da %20 altini oder")
    E.log(f"ON KONTROL PASS | link {P.get('link', '-')} | kota {api.remaining}")
    if a.mod == "kuru":
        return 0
    if api.remaining is None or int(api.remaining) < ISTEK + E.KOTA_SINIRI:
        dur(f"kalan kota {api.remaining} < {ISTEK + E.KOTA_SINIRI}; hicbir sey yazilmadi")
    for u in FIYAT:
        fiyat_yaz(api, shop, u, hedef, Path(a.out, u))
    if a.mod == "yaz":
        link_yaz(api, shop, Path(a.out, "link"))
    E.log(f"SONUC PASS: {'yeni liste fiyatlari + link' if a.mod == 'yaz' else 'fiyatlar bugunku haline dondu'} | INDIRIMI BU ARAC ACMAZ | kota {api.remaining}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
