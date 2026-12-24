#!/usr/bin/env python3
"""YAYINDAKI ilanda KAPAK (1. gorsel) ve FILM degisimi: uclu set (4647162792) ve "istedigin iki burc" (4647046047). Baska HICBIR alana yazma yolu yoktur.
Plan: kapak_film.json. "eski" = bugun canlida olan, "yeni" = onaylanan (sha256 + alt metin; hazir degilse null ve yazim DUR verir).

  --mod kuru : SALT OKUMA. Yedek (ONCE.json) + dosya, kayit ve canli karsilastirmasi (PLAN.json).
  --mod yaz  : --confirm KAPAK_FILM_YAZ (is akisinda serdar-yayin onayi). Secilen her ilanda once kapak, sonra film: eski film silinir, yenisi yuklenir, hepsi geri okunur.
               Etsy yeni filmi kesin reddederse eski film ayni kosuda geri yuklenir. Ilk sorunda durur; yeniden kosulunca kaldigi yerden surer.
  --mod geri : --confirm KAPAK_FILM_GERI (serdar-yayin onayi). Ayni yol, "eski" kapak ve filme doner.
Eski ve yeni dosyalarin HEPSI ilk yazimdan once sha256 ile dogrulanir. Canlidaki kapak ve film yalniz NUMARAYLA taninir (urunun DURUM.json kaydi); taninmayan bir sey varsa DUR.
Film silme ile yukleme arasinda ilan kisa sure filmsiz kalir: iki filmin ayni anda durabildigi Etsy'de olculmedi.
Yarim kalan kosudan sonra karsilastirma tabani ilk kosununkidir (kayitta "kf_taban": renk bagi + alan ozetleri). Numarasi bilinmeyen film sahiplenilmez: sayfada
gozle teyit edilirse numarasi kapak_film.json'da o tarafin "film" kaydina "video_id" olarak yazilir ve yeniden kosulur.
DURUM.json urunun kendi kaydidir (ana_ilan_ac / set_ilan_ac ile ortak): PASS'tan sonra onlarin plani da yeni kapak + filmle esitlenmelidir, yoksa onlar DUR verir.
Ortam: ETSY_API_KEY, ETSY_SHARED_SECRET, ETSY_SHOP_ID, TOKEN_FILE."""
import argparse
import hashlib
import json
import os
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ilan_link_ekle as K  # noqa: E402

E, dur, kaydet = K.E, K.dur, K.kaydet
KOK = Path(__file__).resolve().parent
PLAN = json.loads((KOK / "kapak_film.json").read_text(encoding="utf-8"))
CONFIRM = {"yaz": "KAPAK_FILM_YAZ", "geri": "KAPAK_FILM_GERI"}
FILM_TUR, FILM_SN = 18, 10      # film Etsy'de islenirken bekleme (3 dk)
ISTEK = 200                     # ilan basina en kotu (5xx okuma tekrarlari haric): 7 + kapak 13 + renk 3 + film (silme 21 + 2 deneme x 22 + eski filmi geri yukleme 2 x 22) + son okuma 6 x 7 = 174
FILM_ISTEK = 75                 # film silinmeden once kalmasi gereken istek: silme 21 + yukleme 2 x 22 + pay (ilan kota yuzunden filmsiz kalmasin)


class Istemci(E.Etsy):
    """Izinli yazim: yalniz o an hazirlanan tek istek (yontem, yol, veri). Baska her yazim YASAK."""
    izin = None

    def _izin(self, m, yol, veri, params=None):
        if str(m).upper() != "GET" and (self.izin is None or params or (str(m).upper(), yol, veri) != self.izin):
            raise SystemExit(f"YASAK yazma: {m} {yol}")

    def _call(self, method, path, params=None, data=None, ok404=False, json_body=None, tek=False):
        self._izin(method, path, data if data is not None else json_body, params)
        return super()._call(method, path, params=params, data=data, ok404=ok404, json_body=json_body, tek=tek)

    def post_file(self, path, files, data=None, tekrar=3):
        self._izin("POST", path, data)
        return super().post_file(path, files, data=data, tekrar=tekrar)

    def bir(self, m, yol, veri, is_):
        """Tek yazim icin izin acar, is_() calisir, izin kapanir."""
        self.izin = (m, yol, veri)
        try:
            return is_()
        finally:
            self.izin = None


def kesin(e):
    """Etsy istegi kesin islemedi mi (ortak kural + 413 dosya buyuk)."""
    return isinstance(e, SystemExit) and (E.istek_islenmedi(e) or " -> 413:" in str(e.code))


# ---------------------------------------------------------------- kayit ve dosya
class Kayit:
    """Urunun DURUM.json'u; her degisiklik yerele ve (verildiyse) Drive'a yazilir."""
    def __init__(self, yol, uzak=""):
        self.yol, self.uzak = Path(yol), uzak
        if not self.yol.is_file():
            dur(f"kayit yok: {yol}")
        self.d = json.loads(self.yol.read_text(encoding="utf-8"))

    def _yerel(self):
        kaydet(self.yol.parent, self.yol.name + ".yeni", self.d)
        os.replace(self.yol.with_name(self.yol.name + ".yeni"), self.yol)      # yarim yazilmis kayit Drive'a gitmesin

    def _uzak(self):
        for i in range(3):
            i and time.sleep(5)
            try:
                if not subprocess.run(["rclone", "copyto", str(self.yol), self.uzak], timeout=90).returncode:
                    return True
            except subprocess.TimeoutExpired:            # takilan Drive istegi Etsy kilidini saatlerce tutmasin
                E.log("::warning::kayit yazimi 90 sn'de bitmedi")
        return False

    def yaz(self, sart=True, sil=(), **k):
        """sart: Drive'a yazilamazsa DUR (yazimdan ONCEKI kayitlar); degilse uyarir (yerel kayit durur, is akisi sonda yeniden dener)."""
        eski, self.d = self.d, {a: v for a, v in {**self.d, **k}.items() if a not in sil}
        self._yerel()
        if self.uzak and not self._uzak():
            if sart:
                self.d = eski
                self._yerel()
                dur("kayit Drive'a yazilamadi; Etsy'ye bu adim gonderilmedi")
            E.log(f"::warning::kayit Drive'a yazilamadi: {json.dumps(k, ensure_ascii=False)}")


def dosyalar(klasor, P):
    """-> {taraf: {"kapak": yol, "film": yol}}; yalniz planda olan taraflar, hepsi sha256 ile dogrulanir."""
    out = {}
    for t in ("eski", "yeni"):
        if P[t]:
            out[t] = {}
            for ne, ad in (("kapak", "kapak.jpg"), ("film", "film.mp4")):
                y = Path(klasor, t, ad)
                if not y.is_file() or hashlib.sha256(y.read_bytes()).hexdigest() != P[t][ne]["sha256"]:
                    dur(f"{t} {ne} dosyasi yok ya da onaylanandan farkli")
                out[t][ne] = y
    return out


# ---------------------------------------------------------------- canli hal
def gorseller(H):
    return sorted(H["ilan"].get("images") or [], key=lambda x: int(x.get("rank") or 99))


def filmler(j):
    return [v for v in (j or {}).get("results") or [] if v.get("video_state") != "deleted"]


def nolar(V):
    return [str(v.get("video_id")) for v in V]


def denetle(H, P, k, hedef, shop):
    """Canli ilan, kayit ve plan birbirini tutuyor mu -> (kapak yazilacak mi, film yazilacak mi). Tutmuyorsa DUR."""
    K.ilan_denetle(H["ilan"], P["ilan"], shop, "ilan")
    d, R, kaynak = k.d, gorseller(H), "yeni" if hedef == "eski" else "eski"
    sha = {t: {ne: P[t][ne]["sha256"] for ne in ("kapak", "film")} for t in ("eski", "yeni") if P[t]}
    if str(d.get("listing_id")) != P["ilan"]:
        dur("kayit baska ilanin")
    if [x.get("rank") for x in R] != list(range(1, len(R) + 1)) or len(R) != len(d.get("kimlik") or {}):
        dur(f"canlida {len(R)} gorsel var, kayitta {len(d.get('kimlik') or {})}; elle bakilmali")
    if {str(i): x["listing_image_id"] for i, x in enumerate(R[1:], 2)} != {i: v for i, v in d["kimlik"].items() if i != "1"}:
        dur("2. ve sonraki gorseller kayittaki degil; elle bakilmali")
    suren, simdi = d.get("kapak_suren"), d["gorsel"].get("1")
    if not suren and (R[0]["listing_image_id"] != d["kimlik"].get("1") or simdi not in [x["kapak"] for x in sha.values()]):
        dur("canlidaki kapak kayittaki degil (elle degismis olabilir); elle bakilmali")
    V, fs = nolar(filmler(H["film"])), d.get("film_deneme")
    no = film_no(k, P, V)
    if fs not in [x["film"] for x in sha.values()]:
        dur("kayittaki film plandakilerden biri degil; elle bakilmali")
    if d.get("film_sil"):                                # silme istegi gitmis: film hala duruyor ya da gitmis olabilir
        if V not in ([], [d["film_sil"]]) or fs != sha.get(kaynak, {}).get("film") and fs != sha.get(hedef, {}).get("film"):
            dur(f"yarim kalan film silmeden sonra beklenmeyen film: {V}; elle bakilmali")
    elif d.get("film_suren"):                            # yukleme yarim: yalniz numarasi bilinen (cevaptan ya da gozle teyitle plandan) film kabul edilir
        if V not in ([], [no]) or V and V == [d["film_suren"]]:
            dur(f"yarim kalan film yuklemesinden sonra beklenmeyen film: {V}, kayittaki {no}; sayfada gozle bakilir, dogru filmse numarasi kapak_film.json'a video_id olarak yazilir")
    elif V != [no]:
        dur(f"canlidaki film {V}, kayittaki {no} degil; elle bakilmali")
    return bool(suren) or simdi != sha.get(hedef, {}).get("kapak"), bool(d.get("film_sil") or d.get("film_suren")) or fs != sha.get(hedef, {}).get("film")


def film_no(k, P, V):
    """Kayittaki filmin numarasi; kayitta yoksa plandaki ayni filmin gozle teyit edilmis numarasi ("video_id"). Yukleme yarimken (film_suren) plandaki numara
    yalniz canlida (V) gorunuyorsa gecerlidir: silinmis eski yuklemenin numarasi olabilir."""
    if k.d.get("film_no"):
        return str(k.d["film_no"])
    n = [P[t]["film"]["video_id"] for t in ("eski", "yeni") if P[t] and P[t]["film"]["sha256"] == k.d.get("film_deneme") and P[t]["film"].get("video_id")]
    return str(n[0]) if n and (not k.d.get("film_suren") or str(n[0]) in V) else None


# ---------------------------------------------------------------- yazim
def kapak_yaz(api, shop, P, k, hedef, D, H, taban_vardi):
    lid, g, R = P["ilan"], P[hedef]["kapak"], gorseller(H)
    A, yol, veri = [x["listing_image_id"] for x in R], f"/shops/{shop}/listings/{lid}/images", {"rank": "1", "overwrite": "true", "alt_text": g["alt"]}
    if E.metin_yasak_kapisi("POST", yol, data=veri, mod="ENGEL"):
        dur("kapak metninde yasak ifade var")
    onceki = k.d
    k.yaz(kapak_suren=g["sha256"])                       # ustune yazma tekrarlanabilir: yarim kalirsa sonraki kosu yeniden yukler
    hata = ret = n = None
    try:
        with D[hedef]["kapak"].open("rb") as f:
            api.bir("POST", yol, veri, lambda: api.post_file(yol, files={"image": (f"{lid}_kapak.jpg", f, "image/jpeg")}, data=veri, tekrar=3))
    except (SystemExit, Exception) as e:  # noqa: BLE001
        hata, ret = f"{type(e).__name__}: {str(e)[:200]}", kesin(e)
        E.log(f"::warning::kapak yukleme cevabi: {hata}")
    for i in range(K.TUR):
        i and time.sleep(K.BEKLE_SN)
        try:
            B = gorseller(dict(ilan=api.get(f"/listings/{lid}", params={"includes": "images"})))
        except (SystemExit, Exception) as e:  # noqa: BLE001
            E.log(f"::warning::kapak geri okuma: {str(e)[:200]}")
            n = None
            continue
        n = [x["listing_image_id"] for x in B]
        if n[1:] == A[1:] and n[:1] != A[:1] and K.duz(B[0].get("alt_text")) == g["alt"] and B[0].get("full_width"):
            k.yaz(sart=False, sil=("kapak_suren",), gorsel={**k.d["gorsel"], "1": g["sha256"]}, kimlik={**k.d["kimlik"], "1": n[0]})
            E.log(f"  kapak degisti: {n[0]}")
            return
    if ret and n == A and "kapak_suren" not in onceki:   # son kod kesin ret VE canli ayni: onceki denemelerden biri de islenmemis
        k.yaz(sart=False, sil=("kapak_suren",) if taban_vardi else ("kapak_suren", "kf_taban"))      # hicbir sey degismedi
    dur(f"kapak beklendigi gibi degismedi (yukleme cevabi {hata or 'sorunsuz'}); film degismedi. Canli kapaga bakilmali, sonra yeniden kosulur")


def bag(j):
    return sorted((v["property_id"], v["value_id"], v["image_id"]) for v in (j or {}).get("results") or [])


def bag_kurulur(taban, R):
    """Tabandaki renk bagi (bos degilse) bu gorsellerle aynen kurulabilir mi."""
    return bool(taban["bag"]) and {x[2] for x in taban["bag"]} <= {x["listing_image_id"] for x in R}


def renk_koru(api, shop, lid, taban):
    """Kapak degisince Etsy renk-gorsel bagini dusururse tabandaki bag aynen geri yazilir. Hata isi durdurmaz: eksik bagi son_hal FAIL ile bildirir, taban kalir."""
    yol, B = f"/shops/{shop}/listings/{lid}/variation-images", sorted(tuple(x) for x in taban["bag"])
    try:
        if B and bag(api.get(yol, ok404=True)) != B and bag_kurulur(taban, gorseller(dict(ilan=api.get(f"/listings/{lid}", params={"includes": "images"})))):
            veri = {"variation_images": [dict(property_id=p, value_id=v, image_id=g) for p, v, g in B]}
            api.bir("POST", yol, veri, lambda: api.post_json(yol, veri))
            E.log("  renk-gorsel bagi yedekten geri yazildi")
    except (SystemExit, Exception) as e:  # noqa: BLE001
        E.log(f"::warning::renk-gorsel bagi onarilamadi: {str(e)[:200]}")


def ozet(H):
    """Kapak, film ve renk bagi disindaki her alanin ozeti (aciklama ve 2. gorselden sonrasi dahil)."""
    x = K.sabit(H)
    alan = {f"ilan.{a}": v for a, v in x["ilan"].items() if a != "images"} | {a: v for a, v in x.items() if a not in ("ilan", "film", "renk_gorsel")}
    alan |= {"aciklama": H["ilan"].get("description"), "oteki gorseller": gorseller(H)[1:]}
    return {a: hashlib.sha256(json.dumps(v, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:16] for a, v in alan.items()}


def film_bekle(api, lid, uygun):
    """uygun(filmler) dogru olana kadar okur -> filmler; sure dolarsa None."""
    for i in range(FILM_TUR):
        i and time.sleep(FILM_SN)
        try:
            V = filmler(api.get(f"/listings/{lid}/videos", ok404=True))
        except (SystemExit, Exception) as e:  # noqa: BLE001
            E.log(f"::warning::film okuma: {str(e)[:200]}")
            continue
        if uygun(V):
            return V
    return None


def film_yukle(api, shop, P, k, taraf, D, eski_no):
    """Filmsiz ilana bir film yukler, yayinda gorunmesini bekler."""
    lid, yol, veri = P["ilan"], f"/shops/{shop}/listings/{P['ilan']}/videos", {"name": P[taraf]["film"]["ad"]}
    sha, d = P[taraf]["film"]["sha256"], k.d
    # numarasi hic ogrenilemeyen BASKA film yuklemesi sonradan ortaya cikabilir: o zaman cevapsiz film sahiplenilmez
    yabanci = bool(d.get("film_yabanci") or d.get("film_suren") and not d.get("film_ret") and d.get("film_deneme") != sha)
    k.yaz(sart=False, sil=("film_sil", "film_no", "film_ret"), film_suren=eski_no, film_deneme=sha, film_yabanci=yabanci)      # eski film silindi: Drive hatasi ilani filmsiz birakmasin
    belirsiz = False
    uygun = lambda V: len(V) == 1 and nolar(V) != [eski_no] and (nolar(V) == [no] or no is None and not yabanci) and V[0].get("video_state") == "active"  # noqa: E731
    for deneme in (1, 2):                                # ilk 400 gecici olabilir (B37); cevapsiz kalan yukleme ancak ilan hala filmsizse tekrarlanir
        no = ret = None
        try:
            with D[taraf]["film"].open("rb") as f:
                y = api.bir("POST", yol, veri, lambda: api.post_file(yol, files={"video": (veri["name"], f, "video/mp4")}, data=veri, tekrar=1))
            no = str((y or {}).get("video_id") or "") or None
        except (SystemExit, Exception) as e:  # noqa: BLE001
            E.log(f"::warning::film yukleme cevabi ({deneme}): {type(e).__name__}: {str(e)[:200]}")
            if kesin(e) and str(e.code).startswith("DUR:"):       # kota ya da yazim kilidi: istek hic cikmadi, tekrari da cikmaz
                raise
            ret = e if kesin(e) and not belirsiz else None        # onceki deneme cevapsizsa 400 "film yok" demek degildir
        if no == eski_no:
            no = None
        if no:
            k.yaz(sart=False, film_no=no)                # cevap gelir gelmez: sonraki kosu ayni filmi ikinci kez yuklemesin
        V = None if ret else film_bekle(api, lid, uygun)
        belirsiz = belirsiz or not ret
        if V is None and no is None and deneme == 1 and film_bekle(api, lid, lambda V: True) == []:
            time.sleep(FILM_SN)
            continue
        break
    if ret:
        k.yaz(sart=False, film_ret=True)
        raise ret
    if V is None:
        dur(f"film gonderildi ({no or 'cevap yok'}) ama yayinda gorunmuyor; canli sayfaya bakilmali, sonra yeniden kosulur")
    k.yaz(sart=False, sil=("film_suren", "film_yabanci"), film_no=nolar(V)[0])
    E.log(f"  film yayinda: {taraf} {nolar(V)[0]}")


def film_yaz(api, shop, P, k, hedef, D):
    lid, kaynak = P["ilan"], "yeni" if hedef == "eski" else "eski"
    no = film_no(k, P, nolar(filmler(api.get(f"/listings/{P['ilan']}/videos", ok404=True))))
    if k.d.get("film_suren") and no:                     # yuklenmis, yayinda gorunmesi beklenen film: ikinci kez YUKLENMEZ
        if film_bekle(api, lid, lambda V: nolar(V) == [no] and V[0].get("video_state") == "active") is None:
            dur(f"onceki kosuda yuklenen film {no} hala yayinda degil; yeniden yuklenmez. Etsy sayfasina bakilir; film orada da YOKSA urunun DURUM.json'undan yalniz film_no silinir, sonra yeniden kosulur")
        k.yaz(sil=("film_suren", "film_yabanci"), film_no=no)
        E.log(f"  onceki kosunun filmi yayinda: {no}")
        if k.d["film_deneme"] == P[hedef]["film"]["sha256"]:
            return
    V, no = nolar(filmler(api.get(f"/listings/{lid}/videos", ok404=True))), k.d.get("film_sil") or k.d.get("film_suren") or no
    if V:
        if V != [no]:
            dur(f"film silinmeden once degisti: {V}; elle bakilmali")
        if int(api.remaining) < FILM_ISTEK + E.KOTA_SINIRI:
            dur(f"kalan kota {api.remaining}; film silinmedi")
        k.yaz(film_sil=no)
        yol = f"/shops/{shop}/listings/{lid}/videos/{no}"
        try:
            api.bir("DELETE", yol, None, lambda: api.delete(yol, ok404=True))
        except (SystemExit, Exception) as e:  # noqa: BLE001
            if kesin(e):
                k.yaz(sart=False, sil=("film_sil",))
                raise
            E.log(f"::warning::film silme cevabi: {str(e)[:200]}")
    if film_bekle(api, lid, lambda V: not V) is None:
        dur("eski film silme istegi gitti ama film hala listede; yenisi yuklenmedi, yeniden kosulur")
    E.log(f"  onceki film kalkti: {no}")
    try:
        film_yukle(api, shop, P, k, hedef, D, no)
    except SystemExit as e:
        if not kesin(e) or str(e.code).startswith("DUR:") or k.d.get("film_yabanci"):
            raise
        E.log(f"::error::Etsy filmi kabul etmedi: {str(e.code)[:200]}; onceki film geri yukleniyor")
        film_yukle(api, shop, P, k, kaynak, D, no)
        dur("Etsy yeni filmi kabul etmedi; onceki film geri yuklendi. Kapak degisti, film degismedi")


def son_hal(api, shop, P, k, hedef, out):
    """Tam geri okuma: kapak ve film hedefte, baska HICBIR alan (yarim kalan ilk kosudan beri) degismemis."""
    g, S, kotu, asil = P[hedef], None, ["okunamadi"], []
    for i in range(K.TUR):
        i and time.sleep(K.BEKLE_SN)
        try:
            S = K.oku(api, shop, P["ilan"])
        except (SystemExit, Exception) as e:  # noqa: BLE001
            E.log(f"::warning::son okuma: {str(e)[:200]}")
            kotu = ["okunamadi"]
            continue
        B, V, T, o = gorseller(S), filmler(S["film"]), k.d["kf_taban"], ozet(S)
        renk = ["renk_gorsel"] * (sorted(tuple(x) for x in T["bag"]) != bag(S["renk_gorsel"]))
        asil = renk * bag_kurulur(T, B)                  # aynen kurulamayan bag yalniz bildirilir, kalici kilit olmaz
        asil += ["kapak"] * (not B or B[0]["listing_image_id"] != k.d["kimlik"]["1"] or K.duz(B[0].get("alt_text")) != g["kapak"]["alt"])
        asil += ["film"] * (nolar(V) != [film_no(k, P, nolar(V))] or V[0].get("video_state") != "active")
        kotu = asil + [x for x in renk if x not in asil] + sorted(a for a in {*T["ozet"], *o} if T["ozet"].get(a) != o.get(a))
        if not kotu:
            break
    if S:
        kaydet(out, "SONRA.json", S)
    if kotu != ["okunamadi"] and not asil:               # is bitti; baska alan degistiyse bir kez FAIL ile bildirilir, taban birakilir (satis ya da elle degisim kalici kilit olmasin)
        k.yaz(sart=False, sil=("kf_taban",))
    if kotu:
        dur(f"{P['ilan']} geri okuma FAIL: {kotu} (envanter: arada satis olmus olabilir); ONCE.json / SONRA.json karsilastirilmali")


def uygula(api, shop, P, k, hedef, D, out):
    H = K.oku(api, shop, P["ilan"])
    kaydet(out, "ONCE.json", H)
    kapak, film = denetle(H, P, k, hedef, shop)
    vardi = "kf_taban" in k.d
    T = k.d.get("kf_taban") or dict(bag=[list(x) for x in bag(H["renk_gorsel"])], ozet=ozet(H))
    if kapak or film:
        k.yaz(kf_taban=T)
    k.d["kf_taban"] = T
    try:
        if kapak:
            kapak_yaz(api, shop, P, k, hedef, D, H, vardi)
    finally:                                             # kapak yarim kalsa da, onceki kosu yarim birakmis olsa da renk bagi onarilir
        renk_koru(api, shop, P["ilan"], T)
    if film:
        film_yaz(api, shop, P, k, hedef, D)
    son_hal(api, shop, P, k, hedef, out)
    E.log(f"  {P['ilan']} PASS: kapak {'degisti' if kapak else 'zaten'}, film {'degisti' if film else 'zaten'}; baska alan degismedi | kota {api.remaining}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mod", required=True, choices=["kuru", "yaz", "geri"])
    ap.add_argument("--urun", required=True, choices=[*PLAN, "ikisi"])
    ap.add_argument("--confirm", default="")
    ap.add_argument("--medya", required=True, help="<medya>/<urun>/<eski|yeni>/kapak.jpg + film.mp4")
    ap.add_argument("--durum", required=True, help="<durum>/<urun>/DURUM.json")
    ap.add_argument("--uzak", action="append", default=[], help="<urun>=<DURUM.json'in Drive yolu>")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    if a.mod != "kuru" and a.confirm != CONFIRM[a.mod]:
        dur(f"--mod {a.mod} icin --confirm {CONFIRM[a.mod]}")
    urunler, hedef, uzak = list(PLAN) if a.urun == "ikisi" else [a.urun], "eski" if a.mod == "geri" else "yeni", dict(x.split("=", 1) for x in a.uzak)
    if a.mod != "kuru" and [u for u in urunler if not PLAN[u]["yeni"]]:
        dur("yeni kapak ve film planda yok; hicbir sey yazilmadi")
    D = {u: dosyalar(Path(a.medya, u), PLAN[u]) for u in urunler}
    kayit = {u: Kayit(Path(a.durum, u, "DURUM.json"), uzak.get(u, "")) for u in urunler}
    key, sec, shop = (os.environ[k] for k in ("ETSY_API_KEY", "ETSY_SHARED_SECRET", "ETSY_SHOP_ID"))
    E.mask(key)
    E.mask(sec)
    store = E.TokenStore(os.environ["TOKEN_FILE"], key, sec)
    if store.needs_refresh():
        store.refresh()
    api, T = Istemci(store), {}
    for u in urunler:                                    # ilk yazimdan ONCE hepsi
        H, P = K.oku(api, shop, PLAN[u]["ilan"]), PLAN[u]
        kaydet(Path(a.out, u), "ILK.json", H)
        V = filmler(H["film"])
        E.log(f"  {u} {P['ilan']}: {len(gorseller(H))} gorsel, film {nolar(V)}, kayittaki film {film_no(kayit[u], P, nolar(V))}, yeni dosyalar {'hazir' if P['yeni'] else 'YOK'}")
        try:
            kapak, film = denetle(H, P, kayit[u], hedef, shop)
        except SystemExit as e:
            if a.mod != "kuru":
                raise
            T[u] = dict(ilan=P["ilan"], sorun=str(e.code), film_no=nolar(V))
            continue
        T[u] = dict(ilan=P["ilan"], kapak="YAZILACAK" if kapak else "ZATEN", film="YAZILACAK" if film else "ZATEN", film_no=nolar(V))
    kaydet(a.out, "PLAN.json", dict(T, mod=a.mod, kalan_kota=api.remaining))
    if [u for u in T if "sorun" in T[u]]:
        dur(f"on kontrol FAIL {T}")
    E.log(f"ON KONTROL PASS {T} | kota {api.remaining}")
    if a.mod == "kuru":
        return 0
    if api.remaining is None or int(api.remaining) < ISTEK * len(urunler) + E.KOTA_SINIRI:
        dur(f"kalan kota {api.remaining} < {ISTEK * len(urunler) + E.KOTA_SINIRI}; hicbir sey yazilmadi")
    for u in urunler:
        uygula(api, shop, PLAN[u], kayit[u], hedef, D[u], Path(a.out, u))
    E.log(f"SONUC PASS: {urunler} {hedef} kapak + film | kota {api.remaining}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
