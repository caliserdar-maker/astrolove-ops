#!/usr/bin/env python3
"""Poster SETI ve kedi / kopek posteri ilani: yalniz TASLAK (Serdar 23 Ara 2026: 17:02 "ok" uclu set, 19:10 "1 ve 2'yi yap, sonra taslak" ikili set,
19:54 "ok" kedi ve kopek; yayin ayrica sorulacak).
ana_ilan_ac.py'nin denenmis adimlarini kullanir; icerik set_<urun>.json'dadir. Bu betikte YAYIN YOLU YOKTUR ve taslaga updateListing gonderilmez (yayina alir).

  --mod oku     : SALT OKUMA. Referans posterin ayarlari ve fiyatlari, aciklamadaki magaza linkleri, ayni baslikli ilan; kategorinin ozellikleri KATEGORI.json'a.
  --mod taslak  : --confirm SET_ILAN_TASLAK. Taslagi acar ya da yarim taslagi tamamlar; en son filmi yukler, her alani geri okur.
  --mod kontrol : SALT OKUMA. Taslagin her alani beklenenle karsilastirilir; Etsy'deki gorsel ve film adresleri KONTROL.json'a yazilir.
Ana ilandan farklari: fiyat plandan gelir (referanstan degil), renk-gorsel bagi yoktur, film vardir.
Filmsiz set: planda "film": null yazilidir; film yuklenmez, ilanda film varsa DUR / FAIL. Film sonradan plana yazilirsa ayni kosu ekler."""
import argparse
import hashlib
import json
import os
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ana_ilan_ac as A  # noqa: E402

E = A.E
CONFIRM = "SET_ILAN_TASLAK"
URUNLER = ("uclu", "ikili", "kedi", "kopek")
PLAN_KOK = Path(__file__).resolve().parent
FILM_TUR, FILM_SN = 12, 10
_referans, _kontrol, _dosyalar = A.referans, A.kontrol, A.gorsel_dosyalari


class Istemci(A.Istemci):
    """Ana ilan izin listesi + film yukleme. Yayin izni hicbir kosulda acilamaz."""
    @property
    def yayin_izni(self):
        return False

    def _izin(self, yontem, yol, veri=None):
        l = str(self.lid or "")
        if str(yontem).upper() == "POST" and l and l != A.PLAN["referans"] and re.fullmatch(rf"/shops/\d+/listings/{l}/videos", yol):
            return
        super()._izin(yontem, yol, veri)


def plan_kur(urun):
    P = json.loads(Path(PLAN_KOK, f"set_{urun}.json").read_text(encoding="utf-8"))
    if "film" not in P:                             # filmsizlik unutma degil, acik secim olmali
        A.dur(f"set_{urun}.json: film alani yok (filmsiz set icin null yazilir)")
    P["aciklama_yayin"] = P["aciklama"]
    A.PLAN, A.ISTEK = P, 200
    A.referans, A.kontrol, A.gorsel_dosyalari, A.renk_bagla = referans, kontrol, dosyalar, film_yukle
    return P


def referans(api, shop):
    """Referans posterin fiyati KENDI beklenen fiyatiyla denetlenir (canli ayar degismis mi); setin fiyati plandadir."""
    P = A.PLAN
    A.PLAN = dict(P, boylar=P["referans_boylar"])
    try:
        return _referans(api, shop)
    finally:
        A.PLAN = P


def filmler(api, lid):
    return (api.get(f"/listings/{lid}/videos", ok404=True) or {}).get("results") or []


def kontrol(api, shop, lid, ref, durum):
    k, canli = _kontrol(api, shop, lid, ref, durum)
    V = filmler(api, lid)
    R = A.gorseller(api.get(f"/listings/{lid}", params={"includes": "images"}))
    k["renk_gorsel"] = A.renk_bagi(api, shop, lid) == {}
    k["film"] = len(V) == (1 if A.PLAN["film"] else 0)
    canli["film"] = [{a: v.get(a) for a in ("video_id", "height", "width", "video_state", "video_url")} for v in V]
    canli["resimler"] = [dict(sira=x.get("rank"), adres=x.get("url_fullxfull"), alt=A.duz(x.get("alt_text"))) for x in R]
    return k, canli


def dosyalar(klasor):
    """Gorseller + film, hepsi ilk yazimdan ONCE ozetle dogrulanir."""
    f = A.PLAN["film"]
    if not f:
        return _dosyalar(klasor)
    p = Path(klasor, f["dosya"])
    if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest() != f["sha256"]:
        A.dur(f"film yok ya da onaylanandan farkli: {f['dosya']}")
    film_yukle.yol = p
    return _dosyalar(klasor)


def film_yukle(api, shop, lid, inv):
    """taslak()'in son yazim adimi. Galeri tam ve sirali degilse, ilan taslak degilse ya da film varsa yukleme yok."""
    L = api.get(f"/listings/{lid}", params={"includes": "images"})
    R = A.gorseller(L)
    if [A.duz(x.get("alt_text")) for x in R] != [g["alt"] for g in A.PLAN["gorseller"]]:
        A.dur(f"{lid} gorselleri beklenen sirada degil ({len(R)})")
    if L.get("state") != "draft":
        A.dur(f"{lid} taslak degil: {L.get('state')}")
    V = filmler(api, lid)
    if not A.PLAN["film"]:
        if V:
            A.dur(f"{lid} uzerinde film var, planda yok; elle bakilmali")
        return
    if len(V) > 1:
        A.dur(f"{lid} uzerinde {len(V)} film var; elle bakilmali")
    if V:
        return
    d = A.durum_oku(film_yukle.durum)
    if not d.get("film_deneme"):                    # deneme yuklemeden ONCE yazilir: cevap gelmese ya da film gec gorunse bile ikinci kez yuklenmez
        A.durum_yaz(film_yukle.durum, dict(d, film_deneme=A.PLAN["film"]["sha256"]))
        with film_yukle.yol.open("rb") as f:
            try:
                api.post_file(f"/shops/{shop}/listings/{lid}/videos", files={"video": (film_yukle.yol.name, f, "video/mp4")}, data={"name": film_yukle.yol.name}, tekrar=1)
            except SystemExit as e:
                if re.search(r"/videos -> (400|401|403|404|413|422|429):", str(e.code)):       # kesin ret: film yok (408 / 409 / 5xx belirsiz, kilitli kalir)
                    A.durum_yaz(film_yukle.durum, d)
                raise
    for _ in range(FILM_TUR):                       # film islenirken liste bos gelebilir
        if filmler(api, lid):
            E.log("  film yuklendi")
            return
        time.sleep(FILM_SN)
    A.dur(f"{lid} film gonderildi ama gorunmuyor; yeniden yuklenmez, elle bakilmali")


def kategori(api):
    """Kategorinin ozellik adlari -> degerleri (salt okuma)."""
    r = (api.get(f"/seller-taxonomy/nodes/{A.PLAN['kategori']}/properties") or {}).get("results") or []
    return {A.duz(p.get("name")): dict(coklu=p.get("is_multivalued"), azami=p.get("max_values_allowed"), degerler=[A.duz(v.get("name")) for v in p.get("possible_values") or []]) for p in r}


def linkler(api):
    """Aciklamadaki magaza linkleri yayinda mi -> [(ilan, durum, baslik)]; yayinda olmayan varsa DUR."""
    out = []
    for l in re.findall(r"https://www\.etsy\.com/listing/(\d+)", A.PLAN["aciklama"]):
        x = api.get(f"/listings/{l}", ok404=True) or {}
        out.append((l, x.get("state"), A.duz(x.get("title"))))
        E.log(f"  link {out[-1]}")
    if not out or any(s != "active" for _, s, _ in out):
        A.dur(f"aciklamadaki link yayinda degil: {out}")
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--urun", required=True, choices=URUNLER)
    ap.add_argument("--mod", required=True, choices=["oku", "taslak", "kontrol"])
    ap.add_argument("--confirm", default="")
    ap.add_argument("--medya", default="_medya")
    ap.add_argument("--durum", default="_work/DURUM.json")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    if a.mod == "taslak" and a.confirm != CONFIRM:
        A.dur(f"--mod taslak icin --confirm {CONFIRM}")
    P = plan_kur(a.urun)
    film_yukle.durum = a.durum
    key, sec, shop = (os.environ[k] for k in ("ETSY_API_KEY", "ETSY_SHARED_SECRET", "ETSY_SHOP_ID"))
    E.mask(key)
    E.mask(sec)
    store = E.TokenStore(os.environ["TOKEN_FILE"], key, sec)
    if store.needs_refresh():
        store.refresh()
    api = Istemci(store)
    if a.mod == "oku":                              # referanstan ONCE: ozellik adi yanlissa asagidaki DUR'dan once liste elde kalsin
        A.kaydet(a.out, "KATEGORI.json", kategori(api))
    ref = A.referans(api, shop)
    A.kaydet(a.out, "REFERANS.json", dict(ref, linkler=linkler(api) if a.mod != "kontrol" else None))
    E.log(f"REFERANS {P['referans']} PASS | set {len(P['boylar'])} boy x {len(P['renkler'])} renk | ozellik {({k: v['values'] for k, v in ref['ozellik'].items()})} | kota {api.remaining}")
    if a.mod == "taslak":
        return 0 if A.taslak(api, shop, ref, a.medya, a.durum, a.out) else 1
    if a.mod == "oku":
        E.log(f"ayni baslikli ilan: {A.ayni_baslik(api, shop, P['baslik']) or 'yok'}")
        return 0
    lid = A.durum_oku(a.durum).get("listing_id") or A.dur("durum dosyasi yok: taslak acilmamis")
    return 0 if A.kontrol_yaz(api, shop, lid, ref, "draft", a.out) else 1


if __name__ == "__main__":
    sys.exit(main())
