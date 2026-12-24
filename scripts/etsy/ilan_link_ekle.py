#!/usr/bin/env python3
"""YAYINDAKI TEK ILANIN aciklamasinin sonundaki "MORE FROM ..." listesinin BASINA TEK magaza ici link ekler (Serdar 24 Ara 2026 15:19 "evet": capraz linkler).
Ortak arac: ilan, linki verilecek ilan ve link adi parametredir. Eklenen iki satir: "✦ <ad>:" + "https://www.etsy.com/listing/<hedef>".
Gonderilen tek istek {"description": ...}; fiyat, gorsel, film, baslik, etiket, secenek, kutu ve kargo okunur ama yazilmaz. Taslaga / kapali ilana YAZMAZ
(updateListing taslagi yayina alir). Ceviriler okunmaz ve degismez.

  --mod kuru : SALT OKUMA. Yedek (ONCE.json) + eklenecek metin (PLAN.json).
  --mod yaz  : --confirm ILAN_LINK_YAZ (is akisinda serdar-yayin onayi). Yedek, yazim, geri okuma: metin beklenen + baska HICBIR alan degismemis.
               Link zaten listedeyse hicbir sey yazmaz (yeniden kosulabilir).
  --mod geri : --confirm ILAN_LINK_GERI (serdar-yayin onayi). Listenin BASINDAKI bu linki geri cikarir.
Ortam: ETSY_API_KEY, ETSY_SHARED_SECRET, ETSY_SHOP_ID, TOKEN_FILE."""
import argparse
import html
import json
import os
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import etsy_common as E  # noqa: E402

CONFIRM = {"yaz": "ILAN_LINK_YAZ", "geri": "ILAN_LINK_GERI"}
NO = r"[1-9]\d{8,11}"
ADRES = "https://www.etsy.com/listing/"
BASLIK = re.compile(r"MORE FROM (OUR SHOP|ASTROLOVEART)")
BASLIK_SATIRI = re.compile(rf"^{BASLIK.pattern}[ \t]*$", re.M)
AD = re.compile(r"[A-Z0-9][A-Za-z0-9 &,.'()/]{4,98}[A-Za-z0-9)]")      # tire, emoji, iki nokta, satir sonu yok
OYNAK = {"views", "num_favorers"}                                      # ziyaretciyle degisir; *_timestamp da oyle
TUR, BEKLE_SN, ISTEK = 6, 5, 60                                        # en kotu: 7 + 1 + 1 + 1 + 6 x 7 = 52 istek


def dur(m):
    raise SystemExit("DUR: " + m)


def coz(t):
    return html.unescape(str(t or "")).replace("\r\n", "\n")


def duz(t):
    return re.sub(r"[ \t]+\n", "\n", coz(t)).strip()


def kaydet(out, ad, veri):
    Path(out).mkdir(parents=True, exist_ok=True)
    Path(out, ad).write_text(json.dumps(veri, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


class Istemci(E.Etsy):
    """Izinli tek yazim: bu ilanin hazirlanan aciklamasi. Baska her yazim YASAK."""
    izin = None          # (yol, govde)

    def _call(self, method, path, params=None, data=None, ok404=False, json_body=None, tek=False):
        if str(method).upper() != "GET" and not (str(method).upper() == "PATCH" and self.izin and (path, data) == self.izin and not params and json_body is None):
            raise SystemExit(f"YASAK yazma: {method} {path}")
        return super()._call(method, path, params=params, data=data, ok404=ok404, json_body=json_body, tek=tek)

    def post_file(self, path, files, data=None, tekrar=3):
        raise SystemExit(f"YASAK yazma: POST {path}")


# ---------------------------------------------------------------- metin
def liste(metin):
    """Aciklamanin SONUNDAKI link listesi -> [(ad, ilan no)]. Baslik tek ve listeden sonra hicbir sey yok; degilse DUR."""
    s = duz(metin).split("\n")
    b = [i for i, x in enumerate(s) if BASLIK.fullmatch(x)]
    if len(b) != 1:
        dur(f"aciklamada tek 'MORE FROM' listesi yok ({len(b)})")
    k = [x for x in s[b[0] + 1:] if x]
    cift = list(zip(k[::2], k[1::2]))
    if not cift or len(k) % 2 or any(not a.startswith("✦ ") or not a.endswith(":") or not re.fullmatch(re.escape(ADRES) + NO, u) for a, u in cift):
        dur("'MORE FROM' listesi beklenen bicimde degil ya da aciklamanin sonunda degil")
    return [(a[2:-1], u[len(ADRES):]) for a, u in cift]


def yeni_metin(metin, mod, hedef, ad):
    """-> yazilacak aciklama; zaten istenen haldeyse None. Eski metin harfi harfine kalir."""
    L, ek, t = liste(metin), f"\n✦ {ad}:\n{ADRES}{hedef}", coz(metin)
    if html.unescape(t) != t:                          # duz yazilmis "&lt;" gibi: gonderimde bozulurdu
        dur("aciklamada cift kodlanmis isaret var; yazilmaz")
    var = (ad, hedef) in L
    if not var and (ADRES + hedef in t or ad in [a for a, _ in L]):
        dur("bu ilan ya da bu ad aciklamada zaten baska bicimde geciyor")
    if var == (mod == "yaz"):
        return None
    if mod == "geri" and (L[0] != (ad, hedef) or len(L) < 2 or t.count(ek) != 1):
        dur("link listenin basinda degil ya da listedeki tek link; geri alinmaz")
    yeni = BASLIK_SATIRI.sub(lambda m: m[0] + ek, t, count=1) if mod == "yaz" else t.replace(ek, "")
    beklenen = [(ad, hedef), *L] if mod == "yaz" else L[1:]
    if liste(yeni) != beklenen or duz(yeni.replace(ek, "")) != duz(t.replace(ek, "")):
        dur("yeni metin beklenen gibi kurulmadi")
    return yeni


def beyan(metin):
    """Aciklamadaki beyan cumlesine uyan baglam (metin degismiyor, yalniz link ekleniyor); hicbiri yoksa DUR."""
    for b in (E.artwork_kabul, E.artwork_kabul_cercevesiz):
        with b():
            if E.beyan_var(metin, "en"):
                return b()
    dur("aciklamada beyan cumlesi yok")


# ---------------------------------------------------------------- okuma
def oku(api, shop, lid):
    """Ilanin ham hali (7 GET): yedek ve karsilastirma ayni okumadan."""
    s = f"/shops/{shop}/listings/{lid}"
    return dict(ilan=api.get(f"/listings/{lid}", params={"includes": "images"}), envanter=api.get(f"/listings/{lid}/inventory"),
                kutu=api.get(f"/listings/{lid}/personalization", ok404=True), ozellik=api.get(s + "/properties"), film=api.get(f"/listings/{lid}/videos", ok404=True),
                renk_gorsel=api.get(s + "/variation-images", ok404=True), dosya=api.get(s + "/files", ok404=True))


def sabit(H):
    """Aciklama ve ziyaretciyle degisen sayaclar disinda her sey."""
    x = json.loads(json.dumps(H))
    x["ilan"] = {k: v for k, v in x["ilan"].items() if k != "description" and k not in OYNAK and not k.endswith(("_timestamp", "_tsz"))}
    if isinstance((x["renk_gorsel"] or {}).get("results"), list):          # Etsy siralama sozu vermiyor
        x["renk_gorsel"]["results"].sort(key=lambda v: json.dumps(v, sort_keys=True))
    return x


def farklar(a, b):
    a, b = sabit(a), sabit(b)
    return [f"ilan.{k}" for k in sorted({*a["ilan"], *b["ilan"]}) if a["ilan"].get(k) != b["ilan"].get(k)] + [k for k in a if k != "ilan" and a[k] != b[k]]


def ilan_denetle(L, lid, shop, ne):
    if str(L.get("listing_id")) != lid or str(L.get("shop_id")) != str(shop) or L.get("state") != "active":
        dur(f"{ne} {lid}: bu magazanin yayindaki ilani degil ({L.get('state')}); hicbir sey yazilmaz")


# ---------------------------------------------------------------- yazim
def yaz(api, shop, lid, H, yeni, out):
    L = api.get(f"/listings/{lid}")                    # yazimdan HEMEN once: taslaga gonderilen guncelleme onu yayina alirdi
    if L.get("state") != "active":
        raise SystemExit("DUR: ilan yayinda degil; yazilmadi")
    if L.get("description") != H["ilan"].get("description"):
        dur("aciklama yedekten sonra degisti; yazilmadi")
    sabit(H)                                           # karsilastirma bu yanitlarla calisiyor mu: yazimdan ONCE belli olsun
    yol, hata = f"/shops/{shop}/listings/{lid}", None
    api.izin = (yol, {"description": yeni})
    try:
        with beyan(yeni):
            api.patch(yol, {"description": yeni})
    except (SystemExit, Exception) as e:  # noqa: BLE001  cevap kaybolmus olabilir: sonucu geri okuma soyler
        hata = f"{type(e).__name__}: {str(e)[:200]}"
        E.log(f"::warning::yazim cevabi: {hata}")
    finally:
        api.izin = None
    S = None
    for i in range(TUR):
        i and time.sleep(BEKLE_SN)
        son_ok = False
        try:
            S = oku(api, shop, lid)
        except (SystemExit, Exception) as e:  # noqa: BLE001  tek kopuk okuma sonucu gizlemesin: sonraki tur
            E.log(f"::warning::geri okuma {i + 1}/{TUR}: {type(e).__name__}: {str(e)[:200]}")
            continue
        son_ok = True
        metin, fark = duz(S["ilan"].get("description")) == duz(yeni), farklar(H, S)
        if metin and not fark:
            break
    if S is None or not son_ok:                        # elde kalan okuma varsa da kopmadan onceki, bayat olabilir
        dur(f"BELIRSIZ: aciklama yazilmis OLABILIR, geri okuma tamamlanamadi; canli ilan bu kosunun ONCE.json'i ile karsilastirilmali (yazim cevabi {hata or 'sorunsuz'})")
    kaydet(out, "SONRA.json", S)
    if not metin or fark:
        dur(f"geri okuma FAIL: aciklama {'dogru' if metin else 'YAZILMADI'}, degisen baska alan {fark}{' (quantity / envanter: arada satis olmus olabilir)' if {'ilan.quantity', 'envanter'} & set(fark) else ''}, yazim cevabi {hata or 'sorunsuz'}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mod", required=True, choices=["kuru", "yaz", "geri"])
    ap.add_argument("--ilan", required=True, help="aciklamasi degisecek yayindaki ilan")
    ap.add_argument("--hedef", required=True, help="linki eklenecek yayindaki ilan")
    ap.add_argument("--ad", required=True, help="linkin ustundeki ad (Ingilizce, iki nokta olmadan)")
    ap.add_argument("--confirm", default="")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    if a.mod != "kuru" and a.confirm != CONFIRM[a.mod]:
        dur(f"--mod {a.mod} icin --confirm {CONFIRM[a.mod]}")
    if not re.fullmatch(NO, a.ilan) or not re.fullmatch(NO, a.hedef) or a.ilan == a.hedef:
        dur("ilan numarasi gecersiz")
    if not AD.fullmatch(a.ad) or "  " in a.ad:
        dur("link adi gecersiz (5-100 harf; tire, iki nokta, emoji yok)")
    if E.metin_yasak_kapisi("PATCH", f"/shops/1/listings/{a.ilan}", data={"description": a.ad}, mod="ENGEL"):
        dur("link adinda yasak ya da baglamli ifade var")
    key, sec, shop = (os.environ[k] for k in ("ETSY_API_KEY", "ETSY_SHARED_SECRET", "ETSY_SHOP_ID"))
    E.mask(key)
    E.mask(sec)
    store = E.TokenStore(os.environ["TOKEN_FILE"], key, sec)
    if store.needs_refresh():
        store.refresh()
    api = Istemci(store)
    if a.mod != "geri":
        hl = api.get(f"/listings/{a.hedef}")
        ilan_denetle(hl, a.hedef, shop, "link verilecek ilan")
        E.log(f"LINK VERILECEK ILAN {a.hedef}: {coz(hl.get('title'))}")
    H = oku(api, shop, a.ilan)
    kaydet(a.out, "ONCE.json", H)
    ilan_denetle(H["ilan"], a.ilan, shop, "ilan")
    E.log(f"ACIKLAMASI DEGISECEK ILAN {a.ilan}: {coz(H['ilan'].get('title'))}")
    yeni = yeni_metin(H["ilan"].get("description"), "yaz" if a.mod == "kuru" else a.mod, a.hedef, a.ad)
    if yeni:
        beyan(yeni)
    kaydet(a.out, "PLAN.json", dict(mod=a.mod, ilan=a.ilan, baslik=coz(H["ilan"].get("title")), hedef=a.hedef, ad=a.ad, yazilacak=bool(yeni), eski=coz(H["ilan"].get("description")), yeni=yeni, kalan_kota=api.remaining))
    E.log(f"ON KONTROL PASS: {a.ilan} yayinda | liste {[n for _, n in liste(H['ilan']['description'])]} | {'YAZILACAK' if yeni else 'ZATEN istenen halde (oteki alanlar bu kosuda karsilastirilmadi)'} | kota {api.remaining}")
    if a.mod == "kuru" or not yeni:
        return 0
    if api.remaining is None or int(api.remaining) < ISTEK + E.KOTA_SINIRI:
        dur(f"kalan kota {api.remaining} < {ISTEK + E.KOTA_SINIRI}; hicbir sey yazilmadi")
    yaz(api, shop, a.ilan, H, yeni, a.out)
    E.log(f"SONUC PASS: {a.ilan} aciklamasi {'yazildi' if a.mod == 'yaz' else 'geri alindi'}, geri okundu; baska alan degismedi (ceviriler okunmadi) | kota {api.remaining}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
