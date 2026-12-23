#!/usr/bin/env python3
"""TEK ILAN, YALNIZ FILM: yayindaki Boga-Basak posterinin (4570226386) eski filmi yerine onayli yeni film (Serdar 23 Ara 2026 20:35 "ok").
Gorsel, secenek, fiyat, metin yazma yolu YOKTUR (onlar boga_basak_ilan.py). Film planda (boga_basak_ilan.json "film") sha256 ile sabittir.

  --mod film : --confirm BOGA_BASAK_FILM (serdar-yayin onayi). Yeni kapak canlidaysa: yeni film yuklenir, listede yayinda gorununce eskisi silinir.
TEK YON: eski filme donus yolu yoktur (gerekirse yedekten elle ya da ayri is). Planda film.acik=false iken calismaz.
Filmler yalniz NUMARAYLA taninir (plandaki eski numara ya da DURUM.json'a yazilan numara); emin olunmayan her durumda hicbir film silinmez.
Yarida kalirsa yeniden kosulur; cevabi gelmeyen yukleme ikinci kez yapilmaz (elle bakilir)."""
import argparse
import os
import re
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import boga_basak_ilan as B  # noqa: E402

E, PLAN, LID, dur, kaydet = B.E, B.PLAN, B.LID, B.dur, B.kaydet
ONAY = {"film": "BOGA_BASAK_FILM"}
FILM_TUR, FILM_SN = 18, 10      # yuklenen film Etsy'de islenirken bekleme (3 dk)
ISTEK = 200                     # bir tam okuma ~17 istek: once 1, sonra en cok 6; film 2 yazim + en cok 26 okuma


class Istemci(B.Istemci):
    """Yazma izin listesi: YALNIZ bu ilanin filmi; silme yalniz onceden verilen numara ile."""
    film_izni = False
    silinebilir_film = None

    def _izin(self, yontem, yol, veri=None):
        m = str(yontem).upper()
        if m == "GET":
            return
        k = rf"/shops/\d+/listings/{LID}/videos"
        s = re.fullmatch(k + r"/(\d+)", yol)
        if not (self.yaz_izni and ((m == "POST" and self.film_izni and re.fullmatch(k, yol)) or (m == "DELETE" and s and int(s[1]) == self.silinebilir_film))):
            raise SystemExit(f"YASAK yazma: {m} {yol}")


ELLE = ("Ilan sayfasina bakilir. Yeni film orada YOKSA: DURUM.json'dan film_suren ve bizim_film kayitlari silinir. VARSA: numarasi bizim_film'e "
        "planin film sha256'siyla yazilir, film_suren silinir. Sonra yeniden kosulur")


def hedef(Y, medya, klasor):
    """Eski filmin yedegi de dogrulanir: yedegi bozuksa hicbir film silinmez."""
    B.film_yedegi(Y, klasor)
    return dict(yol=B.dosya_dogrula(Path(medya, PLAN["film"]["dosya"]), PLAN["film"]["sha256"], "film yok ya da onaylanandan farkli"), sha=PLAN["film"]["sha256"])


def hedef_mi(i, F, d):
    return i != PLAN["film"]["eski_id"] and (d.get("bizim_film") or {}).get(str(i)) == F["sha"]


def durum_yaz(d, yol, uzak):
    """DURUM'u yerele ve Drive'a yazar -> Drive yazimi oldu mu (uzak bos: yalniz test / yerel)."""
    kaydet(yol, d)
    return not uzak or subprocess.run(["rclone", "copyto", str(yol), uzak]).returncode == 0


def denetle(V, d):
    """Taninmayan ya da cevabi gelmemis film varsa DUR. Bos liste DUR degildir (film islenirken bos gelebilir)."""
    yabanci = [v["id"] for v in V if v["id"] != PLAN["film"]["eski_id"] and str(v["id"]) not in (d.get("bizim_film") or {})]
    if yabanci or len(V) > 2:
        dur(f"filmler taninmiyor ({[v['id'] for v in V]}); hicbir film silinmez, elle bakilmali. " + ELLE)
    if d.get("film_suren"):
        dur("onceki film yuklemesinin cevabi gelmemis; yeniden yuklenmez, elle bakilmali. " + ELLE)


def yukle(api, shop, F, d, durum_yol, V, uzak):
    d["film_suren"] = F["sha"]                            # yuklemeden ONCE yazilir: cevap gelmezse ikinci kez yuklenmez, baska film sahiplenilmez
    if not durum_yaz(d, durum_yol, uzak):                 # kosu yuklemeden sonra olse bile kayit Drive'da durur
        d.pop("film_suren")
        kaydet(durum_yol, d)
        dur("durum Drive'a yazilamadi; film yuklenmedi")
    api.film_izni = True
    try:
        with F["yol"].open("rb") as f:
            y = api.post_file(f"/shops/{shop}/listings/{LID}/videos", files={"video": (F["yol"].name, f, "video/mp4")}, data={"name": F["yol"].name}, tekrar=1)
    except SystemExit as e:
        if str(e.code).startswith("DUR: kota") or re.search(r"/videos -> (400|401|403|404|413|422|429):", str(e.code)):       # istek cikmadi ya da kesin ret: film yok
            d.pop("film_suren")
            durum_yaz(d, durum_yol, uzak)
        raise
    finally:
        api.film_izni = False
    i = int((y or {}).get("video_id") or 0)
    if not i or i in [v["id"] for v in V] or i == PLAN["film"]["eski_id"]:
        dur(f"yuklenen filmin numarasi anlasilmadi ({i}); hicbir film silinmez, elle bakilmali. " + ELLE)
    d.setdefault("bizim_film", {})[str(i)] = F["sha"]
    d.pop("film_suren")
    if not durum_yaz(d, durum_yol, uzak):
        E.log(f"::warning::durum Drive'a yazilamadi (is akisi sonunda yeniden denenir): film {i}")
    E.log(f"  film yuklendi: {i}")
    return i


def film_yaz(api, shop, F, d, durum_yol, uzak=""):
    """Hedef filmi yukler; yeni numara listede YAYINDA gorununce oburunu siler. Sira: once yukle, sonra sil (ilan filmsiz kalmaz, ret gelirse eski film durur)."""
    V = B.film_listesi(api)
    denetle(V, d)
    no, kayitli = [v["id"] for v in V], [int(i) for i, h in (d.get("bizim_film") or {}).items() if h == F["sha"]]
    yeni = [i for i in no if hedef_mi(i, F, d)]
    if len(yeni) > 1:
        dur(f"yeni film iki kez var ({yeni}); hicbir film silinmedi. Fazlasi Etsy'den elle silinir, sonra yeniden kosulur")
    if not yeni and kayitli:                              # daha once yuklendi, Etsy isliyor ya da liste bayat: ikinci kez YUKLENMEZ, beklenir
        yeni = kayitli[-1:]
    if not yeni:
        if len(V) > 1:
            dur(f"beklenmeyen film sayisi {len(V)}. " + ELLE)
        yeni = [yukle(api, shop, F, d, durum_yol, V, uzak)]
    for t in range(FILM_TUR):
        V = B.film_listesi(api)
        if any(v["id"] == yeni[0] and v["adres"] and v["durum"] == "active" for v in V):
            break
        if t < FILM_TUR - 1:
            time.sleep(FILM_SN)
    else:
        dur(f"yuklenen film {yeni[0]} listede yayinda gorunmuyor; hicbir film silinmedi, biraz sonra yeniden kosulmali. Hep boyle kalirsa: " + ELLE)
    denetle(V, d)
    for i in [v["id"] for v in V if v["id"] != yeni[0]]:
        api.silinebilir_film = i
        try:
            api.delete(f"/shops/{shop}/listings/{LID}/videos/{i}", ok404=True)
        finally:
            api.silinebilir_film = None
        E.log(f"  onceki film silindi: {i}")
    B.tekrar_oku(lambda: [v["id"] for v in B.film_listesi(api)], lambda x: x == yeni, "film")


def filmsiz(C):
    """Film disindaki her sey (adet haric: kosu sirasinda satis olabilir)."""
    return B.json.loads(B.json.dumps({k: v for k, v in C.items() if k not in ("film", "ham", "secenek")})), [x[:4] + x[5:] for x in C["secenek"]]


def uygula(api, shop, F, durum_yol, out, uzak):
    C, d = B.canli_oku(api, shop), B.oku_json(durum_yol)
    kaydet(Path(out, "ONCE.json"), C)
    B.ilan_mi(C)
    if C["alan"]["state"] != "active":
        dur(f"ilan yayinda degil: {C['alan']['state']}")
    if not C["gorsel"] or (d.get("bizim") or {}).get(str(C["gorsel"][0]["id"])) != PLAN["gorseller"][0]["sha256"]:
        dur("yeni kapak canlida degil; once gorsel kosusu (filmin ilk karesi yeni kapakla ayni)")
    if api.remaining is None or int(api.remaining) < ISTEK + E.KOTA_SINIRI:
        dur(f"kalan kota {api.remaining} < {ISTEK + E.KOTA_SINIRI}")
    api.yaz_izni = True
    try:
        film_yaz(api, shop, F, d, durum_yol, uzak)
    finally:
        api.yaz_izni = False
    for i in range(6):
        S = B.canli_oku(api, shop)
        k = [a for a, b in (("film", B.film_hali(S["film"], d) is not None and hedef_mi(S["film"][0]["id"], F, d)), ("film disi alan", filmsiz(S) == filmsiz(C))) if not b]
        if not k:
            break
        time.sleep(B.BEKLE_SN)
    kaydet(Path(out, "FILM.json"), dict(sonuc="FAIL" if k else "PASS", kotu=k, film=S["film"], kalan_kota=api.remaining))
    E.log(f"FILM {LID}: {'FAIL ' + str(k) if k else 'PASS'} | {[(v['id'], v['durum'], v['en'], v['boy']) for v in S['film']]} | kota {api.remaining}")
    return 1 if k else 0


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--mod", required=True, choices=tuple(ONAY))
    ap.add_argument("--confirm", default="")
    ap.add_argument("--medya", default="_medya")
    ap.add_argument("--yedek", default="_yedek")
    ap.add_argument("--durum", default="_work/DURUM.json")
    ap.add_argument("--durum-uzak", default="", help="DURUM.json'in Drive yolu; yuklemeden once oraya da yazilir")
    ap.add_argument("--out", default="_out")
    a = ap.parse_args(argv)
    if PLAN["ilan"] != LID:
        dur("plandaki ilan numarasi bu aracin ilani degil")
    if a.confirm != ONAY[a.mod]:
        dur(f"--confirm {ONAY[a.mod]} gerekli")
    if PLAN["film"].get("acik") is not True:
        dur("film adimi planda kapali (film.acik)")
    F = hedef(B.yedek_oku(a.yedek), a.medya, a.yedek)
    store = E.TokenStore(os.environ["TOKEN_FILE"], os.environ.get("ETSY_API_KEY", ""), os.environ.get("ETSY_SHARED_SECRET", ""))
    if store.needs_refresh():
        store.refresh()
    return uygula(Istemci(store), os.environ["ETSY_SHOP_ID"], F, a.durum, a.out, a.durum_uzak)


if __name__ == "__main__":
    sys.exit(main())
