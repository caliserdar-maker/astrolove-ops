#!/usr/bin/env python3
"""TEK ILAN, YALNIZ FILM: yayindaki Boga-Basak posterine (4570226386) onayli yeni film (Serdar 23 Ara 2026 20:35 "ok"). IKI AYRI ADIM, iki ayri onay (24 Ara):
once yeni film EKLENIR, eskisi durur; canli sayfada gorulunce eskisi ayri kosuda KALDIRILIR. Yarida kalan is ilani filmsiz birakmaz, eski film ilk adimda hic silinmez.
Gorsel, secenek, fiyat, metin yazma yolu YOKTUR (onlar boga_basak_ilan.py). Film planda ("film") sha256 ile sabittir.

  --mod film-ekle   : --confirm BOGA_BASAK_FILM_EKLE (serdar-yayin onayi). Yeni kapak canlidaysa yeni film yuklenir, listede yayinda gorunmesi beklenir. SILME YOK.
  --mod film-kaldir : --confirm BOGA_BASAK_FILM_KALDIR (serdar-yayin onayi). Yeni film yayindaysa yalniz planda numarasi yazili eski film silinir. YUKLEME YOK.
Eski filme donus yolu yoktur (gerekirse yedekten elle ya da ayri is). film-ekle'den sonra gorseller geri alinirsa iki film kalir: yeni film Etsy'den elle silinir. Planda film.acik listesinde olmayan adim calismaz.
Iki film birlikteyken film.acik BOSALTILMAZ (["film-ekle"] -> ["film-kaldir"]) ve film-kaldir bitene kadar yaz / kontrol / geri hep ayni planla (is akisinda ayni tur) kosulur; yoksa iki film taninmaz.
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
ONAY = {"film-ekle": "BOGA_BASAK_FILM_EKLE", "film-kaldir": "BOGA_BASAK_FILM_KALDIR"}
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


ELLE = ("Ilan sayfasina bakilir (DURUM.json: Drive ASTROLOVE/TEMP/BOGA_BASAK_ILAN). Yeni film sayfada OYNUYORSA: numarasi bizim_film'e planin film sha256'siyla yazilir, film_suren silinir. "
        "Listede var ama sayfada yok ya da durumu active degilse: once o film Etsy'den elle silinir, sonra DURUM.json'dan film_suren ve bizim_film kayitlari silinir. "
        "Listede de YOKSA: yalniz film_suren ve bizim_film kayitlari silinir. Sonra yeniden kosulur")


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
    if not yabanci and len(V) > 2:
        dur(f"yeni film birden cok kez yuklenmis ({[v['id'] for v in V]}); hicbir film silinmedi. Fazlasi Etsy'den elle silinir, sonra yeniden kosulur")
    if yabanci:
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
        ret = re.search(r"/videos -> (400|401|403|404|413|422|429):", str(e.code))
        if ret or str(e.code).startswith("DUR: kota"):    # istek cikmadi ya da kesin ret: film yok
            d.pop("film_suren")
            durum_yaz(d, durum_yol, uzak)
        if d.get("film_suren"):
            E.log("::warning::yuklemenin sonucu belirsiz; yeniden yuklenmez. " + ELLE)
        if ret:
            dur(f"Etsy filmi kabul etmedi ({str(e.code)[:300]}); eski film duruyor, kayit temiz. Bir kez daha denenir; yine ret gelirse ikinci film eklenemiyor demektir, Serdar'a sorulur")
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


def bekle(api, d, no):
    """Yeni numara listede YAYINDA gorunene kadar bekler -> film listesi."""
    for t in range(FILM_TUR):
        V = B.film_listesi(api)
        if any(v["id"] == no and v["adres"] and v["durum"] == "active" for v in V):
            denetle(V, d)
            return V
        if t < FILM_TUR - 1:
            time.sleep(FILM_SN)
    dur(f"yuklenen film {no} listede yayinda gorunmuyor; hicbir film silinmedi, biraz sonra yeniden kosulmali. Hep boyle kalirsa: " + ELLE)


def yeni_no(V, F, d):
    """Listedeki ya da kayittaki yeni filmin numarasi (yoksa None)."""
    if str(PLAN["film"]["eski_id"]) in (d.get("bizim_film") or {}):
        dur("plandaki eski_id bu aracin yukledigi filmin numarasi; plan yanlis, film yuklenmedi ve silinmedi")
    yeni = [v["id"] for v in V if hedef_mi(v["id"], F, d)]
    if len(yeni) > 1:
        dur(f"yeni film iki kez var ({yeni}); hicbir film silinmedi. Fazlasi Etsy'den elle silinir, sonra yeniden kosulur")
    kayitli = [int(i) for i, h in (d.get("bizim_film") or {}).items() if h == F["sha"] and int(i) != PLAN["film"]["eski_id"]]
    return (yeni or kayitli[-1:] or [None])[0]            # kayitli ama listede yok: Etsy isliyor ya da liste bayat, ikinci kez YUKLENMEZ


def ekle(api, shop, F, d, durum_yol, uzak=""):
    """Yeni filmi yukler ve yayinda gorunmesini bekler. Hicbir film silinmez (ret gelirse eski film durur)."""
    V = B.film_listesi(api)
    denetle(V, d)
    no = yeni_no(V, F, d)
    if no is None:
        if len(V) > 1:
            dur(f"beklenmeyen film sayisi {len(V)}. " + ELLE)
        no = yukle(api, shop, F, d, durum_yol, V, uzak)
    bekle(api, d, no)


def kaldir(api, shop, F, d, durum_yol, uzak=""):
    """Yalniz plandaki eski filmi siler; yeni film yayinda degilse DUR."""
    V = B.film_listesi(api)
    denetle(V, d)
    no = yeni_no(V, F, d)
    if no is None:
        dur("yeni film ilanda yok; once film-ekle. Hicbir film silinmedi")
    V, eski = bekle(api, d, no), PLAN["film"]["eski_id"]
    if no == eski or no not in [v["id"] for v in V]:
        dur(f"yeni film ({no}) ile silinecek film ({eski}) ayrilamadi; hicbir film silinmedi")
    if any(v["id"] == eski for v in V):
        api.silinebilir_film = eski
        try:
            api.delete(f"/shops/{shop}/listings/{LID}/videos/{eski}", ok404=True)
        finally:
            api.silinebilir_film = None
        E.log(f"  onceki film silindi: {eski}")
    B.tekrar_oku(lambda: [v["id"] for v in B.film_listesi(api)], lambda x: x == [no], "film")


def film_tamam(V, F, d, mod):
    """kaldir: tek film, yeni. ekle: yeni film yayinda; yaninda yalniz eski film olabilir (Etsy eskiyi kendisi kaldirirsa da tamam)."""
    h = B.film_hali(V, d)
    return h == F["sha"] or (mod == "film-ekle" and h == "eski ve yeni")


def filmsiz(C):
    """Film disindaki her sey (adet haric: kosu sirasinda satis olabilir)."""
    return B.json.loads(B.json.dumps({k: v for k, v in C.items() if k not in ("film", "ham", "secenek")})), [x[:4] + x[5:] for x in C["secenek"]]


def uygula(api, shop, F, durum_yol, out, uzak, mod):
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
        (ekle if mod == "film-ekle" else kaldir)(api, shop, F, d, durum_yol, uzak)
    finally:
        api.yaz_izni = False
    for i in range(6):
        S = B.canli_oku(api, shop)
        k = [a for a, b in (("film", film_tamam(S["film"], F, d, mod)), ("film disi alan", filmsiz(S) == filmsiz(C))) if not b]
        if not k:
            break
        time.sleep(B.BEKLE_SN)
    kaydet(Path(out, "FILM.json"), dict(sonuc="FAIL" if k else "PASS", kotu=k, film=S["film"], kalan_kota=api.remaining))
    if not k and mod == "film-ekle":
        E.log("  eski film duruyor; film-kaldir ayri onay bekler (once canli sayfada yeni filmin oynadigina bakilir)" if len(S["film"]) == 2 else
              "::warning::eski film kosu basinda listedeydi, simdi yok: Etsy kendisi kaldirmis (bu arac silmedi)" if any(v["id"] == PLAN["film"]["eski_id"] for v in C["film"]) else "  ilanda yalniz yeni film var")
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
    if a.mod not in (PLAN["film"].get("acik") or []):
        dur(f"{a.mod} planda kapali (film.acik)")
    F = hedef(B.yedek_oku(a.yedek), a.medya, a.yedek)
    store = E.TokenStore(os.environ["TOKEN_FILE"], os.environ.get("ETSY_API_KEY", ""), os.environ.get("ETSY_SHARED_SECRET", ""))
    if store.needs_refresh():
        store.refresh()
    return uygula(Istemci(store), os.environ["ETSY_SHOP_ID"], F, a.durum, a.out, a.durum_uzak, a.mod)


if __name__ == "__main__":
    sys.exit(main())
