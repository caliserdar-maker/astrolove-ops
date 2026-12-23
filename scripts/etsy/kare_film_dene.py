#!/usr/bin/env python3
"""Etsy KARE (1:1) ilan filmini kabul ediyor mu? Olcum araci (Serdar 23 Ara 2026, kart: "Evet, taslakta dene").

  --mod oku  : SALT OKUMA. Taslaklarin ozeti + butun yayindaki ilan videolarinin en / boy olculeri (kare video zaten var mi).
  --mod dene : --confirm KARE_FILM_DENE. YALNIZ --hedef'teki, state=draft ve VIDEOSUZ ilana film yuklenir, Etsy'nin verdigi durum ve olcu
               okunur, Etsy'nin isledigi film indirilir, sonra film taslaktan geri silinir ve ilanin eski hali dogrulanir.
Ilana updateListing GONDERILMEZ (taslagi yayina alir). Yayindaki ilana yazma yolu yok.
Ortam: ETSY_API_KEY, ETSY_SHARED_SECRET, ETSY_SHOP_ID, TOKEN_FILE."""
import argparse
import hashlib
import html
import json
import os
import re
import sys
import time
from pathlib import Path

import requests

sys.path.insert(0, str(Path(__file__).resolve().parent))
import etsy_common as E  # noqa: E402

ONAY = "KARE_FILM_DENE"
CDN = ("https://v.etsystatic.com/", "https://i.etsystatic.com/")
ALAN = ("video_id", "video_state", "width", "height", "video_url", "thumbnail_url")
ISTEK = 45              # tahmin: 1 yukleme + 1 silme + en cok 30 bekleme okumasi + on / son okumalar
BEKLE_SN, BEKLE_TUR = 10, 30


def dur(m):
    raise SystemExit("DUR: " + m)


def kaydet(out, ad, veri):
    Path(out).mkdir(parents=True, exist_ok=True)
    Path(out, ad).write_text(json.dumps(veri, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")


class Istemci(E.Etsy):
    """Yazma izin listesi: YALNIZ lid ilanina video yukleme ve YALNIZ bu kosuda yuklenen videonun silinmesi. Baska her yazma DUR."""
    lid = None
    yukle_izni = False
    silinebilir = frozenset()

    def _izin(self, yontem, yol):
        m, l = str(yontem).upper(), str(self.lid or "")
        if m == "GET":
            return
        yukle = l and self.yukle_izni and m == "POST" and re.fullmatch(rf"/shops/\d+/listings/{l}/videos", yol)
        sil = re.fullmatch(rf"/shops/\d+/listings/{l}/videos/(\d+)", yol) if l and m == "DELETE" else None
        if not (yukle or (sil and int(sil.group(1)) in self.silinebilir)):
            raise SystemExit(f"YASAK yazma: {m} {yol}")

    def _call(self, method, path, params=None, data=None, ok404=False, json_body=None, tek=False):
        self._izin(method, path)
        return super()._call(method, path, params=params, data=data, ok404=ok404, json_body=json_body, tek=tek)

    def post_file(self, path, files, data=None, tekrar=3):
        self._izin("POST", path)
        return super().post_file(path, files, data=data, tekrar=tekrar)


def video_ozet(v):
    return {a: v.get(a) for a in ALAN}


def ilanlar(api, shop, durum):
    out, off, toplam = [], 0, None
    while True:
        j = api.get(f"/shops/{shop}/listings", params={"state": durum, "limit": 100, "offset": off, "includes": "Videos,Images"}) or {}
        r = j.get("results") or []
        toplam = j.get("count") if toplam is None else toplam
        out += r
        off += len(r)
        if len(r) < 100:
            break
    if not isinstance(toplam, int) or len(out) != toplam:
        dur(f"{durum} listesi kesik okundu: {len(out)} / {toplam}")
    return out


def oku(api, shop, out):
    taslak = [dict(listing_id=x["listing_id"], baslik=html.unescape(str(x.get("title"))), tur=x.get("listing_type"), gorsel=len(x.get("images") or []),
                   video=[video_ozet(v) for v in x.get("videos") or []], olusma=x.get("original_creation_timestamp"), degisme=x.get("last_modified_timestamp"))
              for x in ilanlar(api, shop, "draft")]
    olcu, kare, n = {}, [], 0
    for x in ilanlar(api, shop, "active"):
        if not isinstance(x.get("videos"), list):
            dur(f"{x.get('listing_id')} videolari listede gelmedi")
        for v in x.get("videos") or []:
            n += 1
            a = f"{v.get('width')}x{v.get('height')}"
            olcu[a] = olcu.get(a, 0) + 1
            if v.get("width") and v.get("width") == v.get("height"):
                kare.append(dict(listing_id=x["listing_id"], **video_ozet(v)))
    kaydet(out, "OKU.json", dict(taslaklar=taslak, yayindaki_video=n, video_olculeri=olcu, kare_videolar=kare, kalan_kota=api.remaining))
    E.log(f"OKU: taslak {len(taslak)} | yayindaki video {n} | olculer {olcu} | kare {len(kare)} | kota {api.remaining}")


def hal(api, lid):
    """ilanin karsilastirilan hali: durum, metin ozeti, gorsel ve video kimlikleri."""
    L = api.get(f"/listings/{lid}", params={"includes": "Images,Videos"})
    if not isinstance(L, dict) or str(L.get("listing_id")) != str(lid) or not L.get("state") or L.get("videos") is None or L.get("images") is None:
        dur(f"{lid} okunamadi (durum / videolar / gorseller yok)")
    ozet = hashlib.sha256(json.dumps([L.get("title"), L.get("description"), L.get("tags"), L.get("price")], sort_keys=True).encode()).hexdigest()
    return dict(state=L["state"], metin=ozet, gorsel=[int(i["listing_image_id"]) for i in sorted(L["images"], key=lambda i: int(i.get("rank") or 99))],
                video=sorted(int(v["video_id"]) for v in L["videos"])), L


def indir(url, yol):
    if not str(url or "").startswith(CDN):
        return "indirilmedi: beklenmeyen adres " + str(url)
    r = requests.get(url, timeout=120)
    if r.status_code != 200:
        return f"indirilmedi: {r.status_code}"
    Path(yol).write_bytes(r.content)
    return f"{len(r.content)} bayt"


def dene(api, shop, lid, film, sha, out):
    p = Path(film)
    if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest() != sha:
        dur("film yok ya da beklenen dosya degil")
    once, _ = hal(api, lid)
    if once["state"] != "draft":
        dur(f"{lid} taslak degil: {once['state']}; yazim yok")
    if once["video"]:
        dur(f"{lid} taslaginda zaten video var; yazim yok")
    if api.remaining is None or int(api.remaining) < ISTEK + E.KOTA_SINIRI:
        dur(f"kalan kota {api.remaining} < {ISTEK + E.KOTA_SINIRI}")
    s = dict(hedef=str(lid), film=p.name, once=once, karar="BILINMIYOR", iz=[])
    api.lid = str(lid)
    try:
        api.yukle_izni = True
        try:
            with p.open("rb") as f:
                r = api.post_file(f"/shops/{shop}/listings/{lid}/videos", files={"video": (p.name, f, "video/mp4")}, data={"name": p.name}, tekrar=1)
            s["yukleme"] = video_ozet(r)
        except SystemExit as e:
            s["red"] = str(e.code)
        finally:
            api.yukle_izni = False
        for _ in range(BEKLE_TUR if "red" not in s else 1):
            simdi, L = hal(api, lid)
            if simdi["state"] != "draft":
                s["karar"] = "DURUM DEGISTI"
                break
            v = [video_ozet(x) for x in L["videos"]]
            if not s["iz"] or s["iz"][-1] != v:
                s["iz"].append(v)
            if v and v[0]["video_state"] not in (None, "", "pending", "processing"):
                break
            time.sleep(BEKLE_SN)
        son = s["iz"][-1][0] if s["iz"] and s["iz"][-1] else {}
        if s["karar"] == "BILINMIYOR":
            if son.get("video_state") == "active" and son.get("width") and son.get("height"):
                s["karar"] = "KARE KABUL" if son["width"] == son["height"] else f"KABUL AMA OLCU DEGISTI {son['width']}x{son['height']}"
            elif re.search(r"-> 4\d\d:", s.get("red", "")) and not son:          # 5xx / zaman asimi red sayilmaz
                s["karar"] = "YUKLEME REDDEDILDI"
        if son.get("video_state") == "active":
            for a, ad in (("video_url", "ETSY_FILM.mp4"), ("thumbnail_url", "ETSY_KAPAK_KARE.jpg")):
                s[ad] = indir(son.get(a), Path(out, ad))
    except Exception as e:  # noqa: BLE001 temizlik her durumda kosar
        s["hata"] = f"{type(e).__name__}: {e}"[:300]
    finally:
        temizle(api, shop, lid, once, s)
        kaydet(out, "DENE.json", dict(s, kalan_kota=api.remaining))
    E.log(f"DENE {lid}: {s['karar']} | temizlik {s['temizlik']} | {s.get('red', '')} | kota {api.remaining}")
    return s["karar"] not in ("BILINMIYOR", "DURUM DEGISTI") and s["temizlik"] == "PASS" and "hata" not in s


def temizle(api, shop, lid, once, s):
    """Bu kosunun videosunu siler: yukleme yanitindaki kimlik + taslakta sonradan beliren (once hic video yoktu). Video gec gorunebilir:
    ilan arka arkaya 3 okumada onceki haliyle ayniysa PASS."""
    try:
        yuklenen = (s.get("yukleme") or {}).get("video_id")
        sil, ayni = {int(yuklenen)} if yuklenen else set(), 0
        for tur in range(12):
            simdi, _ = hal(api, lid)
            sil |= set(simdi["video"]) - set(once["video"])
            hedef = sil if tur == 0 else sil & set(simdi["video"])
            api.silinebilir = frozenset(sil)
            for v in sorted(hedef):
                api.delete(f"/shops/{shop}/listings/{lid}/videos/{v}", ok404=True)
            ayni = ayni + 1 if simdi == once and not hedef else 0
            if ayni == 3:
                break
            time.sleep(BEKLE_SN)
        s["silinen"], s["sonra"], s["temizlik"] = sorted(sil), simdi, "PASS" if ayni == 3 else "FAIL"
    except (Exception, SystemExit) as e:  # noqa: BLE001
        s["temizlik"] = f"FAIL: {e}"[:300]


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--mod", choices=("oku", "dene"), required=True)
    ap.add_argument("--confirm", default="")
    ap.add_argument("--hedef", default="")
    ap.add_argument("--film", default="")
    ap.add_argument("--sha", default="")
    ap.add_argument("--out", default="_out")
    a = ap.parse_args(argv)
    if a.mod == "dene" and (a.confirm != ONAY or not re.fullmatch(r"\d{9,11}", a.hedef) or not re.fullmatch(r"[0-9a-f]{64}", a.sha)):
        dur(f"dene icin --confirm {ONAY}, --hedef ilan no ve --sha gerekli")
    key, shared, shop = (os.environ.get(k, "") for k in ("ETSY_API_KEY", "ETSY_SHARED_SECRET", "ETSY_SHOP_ID"))
    if not (key and shared and shop.isdigit()):
        dur("ortam eksik")
    E.mask(key)
    E.mask(shared)
    store = E.TokenStore(os.environ["TOKEN_FILE"], key, shared)
    if store.needs_refresh():
        store.refresh()
    api = Istemci(store)
    Path(a.out).mkdir(parents=True, exist_ok=True)
    if a.mod == "oku":
        oku(api, shop, a.out)
        return 0
    return 0 if dene(api, shop, a.hedef, a.film, a.sha, a.out) else 1


if __name__ == "__main__":
    sys.exit(main())
