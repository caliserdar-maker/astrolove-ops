#!/usr/bin/env python3
"""31 Ara 2026'da yayinlanan 34 anlik urunun aciklamasina ikiser magaza ici link satiri + YALNIZ Gok Pasaportu'nun (4652658475) basligi (Serdar 1 Oca 2027 08:19 TR "Evet").
Plan: ilan_link_34.json. "eski" metin anlasilir-metin isinin yazdigi haldir: o is bitmeden bu arac hicbir sey yazmaz (canli metin plandaki ozetle birebir ayni degilse DUR).
Aciklama yolu anlasilir_metin.py'nin AYNISIDIR (on kontrol, yedek, tek PATCH, geri okuma, kota hesabi); burada yalniz plan, ilk ilan ve onay sozu degisir. Etiket, fiyat, gorsel, dosya, durum yazma yolu YOKTUR.
Baslik yolu tektir: plandaki tek ilan, plandaki iki basliktan biri; hemen once durum okunur, sonra geri okunur, baska alan degistiyse DUR.

  --mod kuru : SALT OKUMA. 34 ilan toplu okunur (2 istek); degisecekler PLAN.json, baslik durumu BASLIK.json.
  --mod yaz  : --confirm ILAN_LINK_34_YAZ (is akisinda serdar-yayin onayi). Once yalniz gokpasaportu (aciklama + baslik), canli sayfaya bakilir, sonra 'kalan' (33 ilan).
               Gok Pasaportu'nun aciklamasi VE basligi canlida yeni halde degilse baska ilana yazilmaz. Yarida kalirsa ayni komut kaldigi yerden surer.
  --mod geri : --confirm ILAN_LINK_34_GERI (serdar-yayin onayi). Ayni yol, eski aciklama ve eski baslik.
Link verilen ilanlarin hepsi bu 34'un icindedir; biri yayinda degilse hicbir sey yazilmaz.
Ortam: ETSY_API_KEY, ETSY_SHARED_SECRET, ETSY_SHOP_ID, TOKEN_FILE."""
import argparse
import json
import os
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import anlasilir_metin as A  # noqa: E402

MD, K, E, M, dur, kaydet = A.MD, A.K, A.E, A.M, A.dur, A.kaydet
PLAN = json.loads(Path(__file__).with_name("ilan_link_34.json").read_text(encoding="utf-8"))
ILK = "gokpasaportu"                                                  # once tek ilan (aciklama + baslik), canli sayfaya bakilir
CONFIRM = {"yaz": "ILAN_LINK_34_YAZ", "geri": "ILAN_LINK_34_GERI"}
BASLIKLI = [u for u in PLAN if "baslik" in PLAN[u]]
BASLIK_ISTEK = 7 + 1 + 1 + 3 + 7 * K.TUR                              # en kotu: ilk okuma + durum okumasi + etsy_common'un yazim oncesi durum okumasi + PATCH 3 deneme + geri okumalar
BASLIK_OLAGAN = 17                                                    # 7 + 1 + 1 + 1 + 7 (sahte magazada sayildi; gercek olcum yok)


def kur():
    """anlasilir_metin'i bu planla kurar: ek paket yok, ilk ilan ve onay sozleri bu aracin."""
    A.TEMEL, A.EK, A.ILK, A.CONFIRM = PLAN, dict(acik=[], paket={}), ILK, CONFIRM
    A.kur([])


class Istemci(K.Istemci):
    """Izinli tek yazim: plandaki baslikli ilanin, plandaki iki basliktan biri. Baska her yazim YASAK."""

    def _call(self, method, path, params=None, data=None, ok404=False, json_body=None, tek=False):
        if str(method).upper() != "GET":
            n = re.fullmatch(r"/shops/\d+/listings/(\d+)", path)
            B = next((PLAN[u]["baslik"] for u in BASLIKLI if n and PLAN[u]["ilan"] == n[1]), None)
            if not B or not isinstance(data, dict) or set(data) != {"title"} or data["title"] not in (B["eski"], B["yeni"]):
                raise SystemExit(f"YASAK yazma: {method} {path}")
        return super()._call(method, path, params=params, data=data, ok404=ok404, json_body=json_body, tek=tek)


def baglan():
    key, sec, shop = (os.environ[k] for k in ("ETSY_API_KEY", "ETSY_SHARED_SECRET", "ETSY_SHOP_ID"))
    E.mask(key)
    E.mask(sec)
    store = E.TokenStore(os.environ["TOKEN_FILE"], key, sec)
    if store.needs_refresh():
        store.refresh()
    return Istemci(store), shop


def baslik_kapisi(B):
    """Plandaki iki baslik da Etsy sinirinda ve yasaksiz mi."""
    for t in B.values():
        if not 1 <= len(t) <= 140 or len(t.split()) > 15 and t == B["yeni"] or re.search("[–—\n]", t) or "  " in t or t != t.strip():
            dur(f"baslik gecersiz: {t!r}")
        if E.metin_yasak_kapisi("PATCH", "/shops/1/listings/1", data={"title": t}, mod="ENGEL"):
            dur(f"baslikta yasak ya da baglamli ifade: {t!r}")


def baslik_hali(baslik, B):
    """Canli baslik -> 'eski' | 'yeni'; ikisi de degilse DUR."""
    t = K.duz(baslik)
    for h in ("eski", "yeni"):
        if t == B[h]:
            return h
    dur(f"canli baslik plandaki iki basliktan biri degil (elle ya da baska aracla degismis): {t!r}")


def baslik_fark(H, S):
    """Baslik ve basliktan turetilen adres disinda degisen her sey (aciklama dahil)."""
    return [f for f in K.farklar(H, S) if f not in ("ilan.title", "ilan.url")] + (["ilan.description"] if K.duz(S["ilan"].get("description")) != K.duz(H["ilan"].get("description")) else [])


def baslik_yaz(api, shop, u, hedef, out):
    """Tek PATCH {"title"}. -> yazildi mi. Sonucu geri okuma soyler."""
    P = PLAN[u]
    lid, B = P["ilan"], P["baslik"]
    baslik_kapisi(B)
    H = K.oku(api, shop, lid)
    kaydet(out, "ONCE.json", H)
    K.ilan_denetle(H["ilan"], lid, shop, "ilan")
    if baslik_hali(H["ilan"].get("title"), B) == hedef:
        E.log(f"{u} {lid} baslik zaten {hedef} halde")
        return False
    if api.remaining is None or int(api.remaining) < BASLIK_ISTEK - 7 + E.KOTA_SINIRI:
        dur(f"{u}: kalan kota {api.remaining} < {BASLIK_ISTEK - 7 + E.KOTA_SINIRI}; baslik yazilmadi, ayni komut sonra kaldigi yerden surer")
    L = api.get(f"/listings/{lid}")                      # yazimdan HEMEN once: taslaga gonderilen guncelleme onu yayina alirdi
    if L.get("state") != "active":
        dur("ilan yayinda degil; baslik yazilmadi")
    if L.get("title") != H["ilan"].get("title") or L.get("description") != H["ilan"].get("description"):
        dur("baslik ya da aciklama yedekten sonra degisti; baslik yazilmadi")
    K.sabit(H)
    yol, hata, S, son_ok, ok, fark = f"/shops/{shop}/listings/{lid}", None, None, False, False, None
    api.izin = (yol, {"title": B[hedef]})
    try:
        api.patch(yol, {"title": B[hedef]})
    except (SystemExit, Exception) as e:  # noqa: BLE001  cevap kaybolmus olabilir: sonucu geri okuma soyler
        hata = f"{type(e).__name__}: {str(e)[:200]}"
        E.log(f"::warning::baslik yazim cevabi: {hata}")
    finally:
        api.izin = None
    for i in range(K.TUR):
        i and time.sleep(K.BEKLE_SN)
        son_ok = False
        try:
            S = K.oku(api, shop, lid)
        except (SystemExit, Exception) as e:  # noqa: BLE001  tek kopuk okuma sonucu gizlemesin: sonraki tur
            E.log(f"::warning::baslik geri okuma {i + 1}/{K.TUR}: {type(e).__name__}: {str(e)[:200]}")
            continue
        son_ok = True
        ok, fark = K.duz(S["ilan"].get("title")) == B[hedef] and S["ilan"].get("state") == "active", baslik_fark(H, S)
        if ok and not fark:
            break
    if S is None or not son_ok:
        dur(f"BELIRSIZ: baslik yazilmis OLABILIR, geri okuma tamamlanamadi; canli ilan bu kosunun baslik/ONCE.json'i ile karsilastirilmali (yazim cevabi {hata or 'sorunsuz'})")
    kaydet(out, "SONRA.json", S)
    if not ok or fark:
        dur(f"baslik geri okuma FAIL: baslik {'dogru' if ok else 'YAZILMADI'}, degisen baska alan {fark}, yazim cevabi {hata or 'sorunsuz'}")
    E.log(f"{u} {lid} baslik PASS ({hedef}): yazildi, geri okundu, baska alan degismedi | kota {api.remaining}")
    return True


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mod", required=True, choices=["kuru", "yaz", "geri"])
    ap.add_argument("--urun", required=True, choices=[ILK, "kalan", "hepsi"])
    ap.add_argument("--confirm", default="")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    kur()
    if BASLIKLI != [ILK]:
        dur("baslik yalniz ilk ilanda degisebilir")
    if a.mod in CONFIRM and a.confirm != CONFIRM[a.mod]:
        dur(f"--mod {a.mod} icin --confirm {CONFIRM[a.mod]}")
    if a.mod == "yaz" and a.urun == "hepsi":
        dur(f"once yalniz {ILK} yazilir ve canli sayfaya bakilir, sonra 'kalan'")
    hedef, B = "eski" if a.mod == "geri" else "yeni", PLAN[ILK]["baslik"]
    baslik_kapisi(B)
    api, shop = baglan()
    C = M.oku(api, sorted(P["ilan"] for P in PLAN.values()))              # 34 ilan = 2 istek; link verilen ilanlarin hepsi bunlarin icinde
    kapali = sorted(u for u, P in PLAN.items() if C[P["ilan"]]["alan"]["state"] != "active")
    if kapali:
        dur(f"yayinda olmayan ilan var, hicbir sey yazilmadi (linki kirik kalirdi): {kapali}")
    hal = baslik_hali(C[PLAN[ILK]["ilan"]]["alan"]["title"], B)
    baslik_isi = a.urun in (ILK, "hepsi") and hal != hedef
    kaydet(a.out, "BASLIK.json", dict(ilan=PLAN[ILK]["ilan"], canli=hal, hedef=hedef, yazilacak=baslik_isi, **B))
    E.log(f"BASLIK {ILK}: canli {hal}, hedef {hedef}{', YAZILACAK' if baslik_isi else ''} | kota {api.remaining}")
    if a.mod == "yaz" and a.urun == "kalan" and hal != "yeni":
        dur(f"once yalniz {ILK} yazilir ve canli sayfasina bakilir; basligi henuz yeni halde degil. Hicbir sey yazilmadi")
    if a.mod in CONFIRM and baslik_isi and (api.remaining is None or int(api.remaining) < BASLIK_ISTEK + A.istek(PLAN[ILK], dict(metin=True, dosya=False, kapak=False)) + E.KOTA_SINIRI):
        dur(f"kalan kota {api.remaining} aciklama + baslik icin yetmez; hicbir sey yazilmadi")
    bos = Path(a.out, "_yok")                                              # bu planda dosya ve kapak isi yok: medya ve kayit klasoru kullanilmaz
    r = A.main(["--mod", a.mod, "--urun", a.urun, "--confirm", a.confirm, "--medya", str(bos), "--durum", str(bos), "--out", a.out])
    if r or a.mod not in CONFIRM or a.urun not in (ILK, "hepsi"):
        return r
    api, shop = baglan()                                                   # uzun kosudan sonra taze baglanti
    baslik_yaz(api, shop, ILK, hedef, Path(a.out, "baslik"))
    E.log(f"SONUC PASS: aciklamalar ve {ILK} basligi {hedef} halde | kota {api.remaining}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
