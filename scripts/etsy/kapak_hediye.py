#!/usr/bin/env python3
"""YAYINDAKI cift posterlerin (plandaki liste) KAPAGINI (1. gorsel) ve onun alt metnini hediye yazili kapakla degistirir. Baska HICBIR alana yazma yolu yoktur. Plan: kapak_hediye.json.
Duzen onayi: Serdar 30 Ara 2026 18:59 UTC "ok". ETSY'YE YUKLEME ONAYI AYRI: her yazim Serdar'in "evet"i + GitHub onayi ister. Once tek ilan (Kova-Terazi), sonra kalan. Liste, yazilar ve deneme ilani YALNIZ plandadir; planda "liste_kesin" true olmadan yazilmaz.

  --mod kuru    : SALT OKUMA. Yedek (ILK.json) + dosya, gorsel yazisi, kayit ve canli karsilastirmasi (PLAN.json).
  --mod yaz     : --confirm KAPAK_HEDIYE_YAZ (serdar-yayin onayi). Once secilen BUTUN ilanlar okunur; biri tutmazsa hicbirine yazilmaz. Sonra ilan ilan: tam okuma (ONCE.json), kapak kendi sirasinin
                  USTUNE yazilir, tam geri okuma (SONRA.json): 2-14. gorseller, film, metin, etiket, fiyat, renk bagi ayni kalmali. Ilk sorunda durur; yeniden kosulunca kaldigi yerden surer.
  --mod geri    : --confirm KAPAK_HEDIYE_GERI (serdar-yayin onayi). Ayni yol, eski kapaga doner.
  --mod kontrol : SALT OKUMA. Canli kapak hedefte mi (--hedef yeni | eski), oteki 13 gorsel yerinde mi.
  --mod plan    : Etsy'siz, yerelde: LISTE.json + kapak dosyalarindan plani yeniden kurar (--liste, --klasor Drive'daki yeni kapak klasoru, --kesin: Serdar'in gordugu son liste,
                  --canlida-yok: listeden cikan ya da kapagi degisen cift Etsy'ye hic yazilmadi / geri alindi).
  --mod esitle  : Etsy'siz, yerelde: kontrol PASS'tan sonra cift_poster_toplu.json'daki 1. gorsel ozeti ve alt metni canliyla esitlenir (--hedef yeni | eski), sonra commit edilir.
Canli gorsel yalniz NUMARAYLA taninir: numara -> TEMP/CIFT_POSTER/DURUM/<ilan>.json "bizim" ozeti -> plandaki dosya. 14 gorselin 14'u de tutmali. Yazimdan sonra yeni numara ayni kayda eklenir:
ilan kapisi (ceviri_guncelle, cift_poster_toplu) gorselin yazisini bu zincirle bulur. Yazan kod galeri_yaz.py'dedir (24 ve 30 Ara'da canlida calisti); bu betik plani kurar.
Ortam: ETSY_API_KEY, ETSY_SHARED_SECRET, ETSY_SHOP_ID, TOKEN_FILE."""
import argparse
import hashlib
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import cift_poster_toplu as T  # noqa: E402  (14 gorselin ozetleri; toplu okuma)
import galeri_yaz as G  # noqa: E402  (denenmis yazim ve geri okuma)

F, K, E, dur, kaydet = G.F, G.K, G.E, G.dur, G.kaydet
PLAN = json.loads(Path(__file__).with_name("kapak_hediye.json").read_text(encoding="utf-8"))
ILANLAR, TEK = PLAN["ilanlar"], PLAN["tek"]
CONFIRM = {"yaz": "KAPAK_HEDIYE_YAZ", "geri": "KAPAK_HEDIYE_GERI"}
ADET, RENK_BAGI = 14, 6
YAZI = r"[A-Z]+( [A-Z]+)*"
ISTEK = 75          # ilan basina en kotu (5xx okuma tekrarlari haric): tam okuma 7 + kapak 1 + 3 + 6 + renk bagi 5 + son okumalar 6 x 7 = 64


def sec(ad):
    """tek | kalan | hepsi | virgullu cift adlari -> ciftler"""
    c = {"tek": [TEK], "kalan": [x for x in ILANLAR if x != TEK], "hepsi": [TEK, *(x for x in ILANLAR if x != TEK)]}.get(ad) or ad.split(",")
    if len(set(c)) != len(c) or not set(c) <= set(ILANLAR):
        dur(f"taninmayan ya da iki kez yazilan cift: {ad!r}")
    return c


def plan_dogrula(ciftler):
    """Etsy'siz: ilan numarasi depodaki tabloyla ayni; yeni kapagin okunan yazisi plandaki yazi; alt metin yalniz sonuna eklenen sozle degisir."""
    yazi = T.K.yazilar()
    for c in ciftler:
        P = ILANLAR[c]
        e, y = P["gorsel"]["1"]["eski"], P["gorsel"]["1"]["yeni"]
        if T.ILANLAR[c]["listing_id"] != P["ilan"] or list(P["gorsel"]) != ["1"]:
            dur(f"{c}: plan satiri bozuk")
        oku_ = yazi.get(y["sha256"]) or ""               # okunan satirin TAMAMI, ve plandaki yazilardan gorulen en uzunu: "ANNIVERSARY GIFT", "FIRST ANNIVERSARY GIFT" sanilmasin
        if P["yazi"] not in re.split(r" \|\|? ", oku_) or max((q["yazi"] for q in ILANLAR.values() if q["yazi"] in oku_), key=len, default="") != P["yazi"] or not re.fullmatch(YAZI, P["yazi"]) or e["sha256"] not in yazi:
            dur(f"{c}: kapagin yazisi data/ilan_kapisi/gorsel_yazi.json'da yok ya da plandaki yazi degil; once gorsel_yazi_oku.py")
        if y["alt"] != f"{e['alt']}, with the words {P['yazi'].title()} below the poster":
            dur(f"{c}: alt metin beklenen bicimde degil")


def dosyalar(medya, c):
    """Eski ve yeni kapak: ozeti plandaki, ADI da o ciftin (planda iki ciftin ozeti yer degistirse burada durur)."""
    D = G.dosyalar(medya, ILANLAR[c])
    for t, ad in (("eski", f"{c}_01_KAPAK.jpg"), ("yeni", f"{c}_01_KAPAK_HEDIYE.jpg")):
        if D["1"][t].name != ad:
            dur(f"{c}: {t} kapagin dosyasi baska adla: {D['1'][t].name}, beklenen {ad}")
    return D


# ---------------------------------------------------------------- kayitlar
class Is:
    """Bir ilan: plan, bu aracin kaydi (yalniz yarim is icin) ve poster aracinin gorsel kaydi."""
    def __init__(self, c, a):
        self.c, self.P = c, dict(ILANLAR[c], renk_bagi=RENK_BAGI, kimlik=None)
        y = Path(a.durum, c, "DURUM.json")
        if not y.is_file():
            kaydet(y.parent, y.name, {})
        self.k = F.Kayit(y, f"{a.uzak}/{c}/DURUM.json" if a.uzak else "")
        self.poster = F.Kayit(Path(a.poster, self.P["ilan"] + ".json"), f"{a.poster_uzak}/{self.P['ilan']}.json" if a.poster_uzak else "")
        if "suren" in self.poster.d:
            dur(f"{c}: poster aracinin yarim kalmis gorsel isi var; once o tamamlanir")
        if self.k.d and str(self.k.d.get("listing_id")) != self.P["ilan"]:
            dur(f"{c}: kayit baska ilanin")

    @property
    def yarim(self):
        return bool({"suren", "taban"} & set(self.k.d))

    def bizim(self):
        """Gorsel no -> dosya ozeti. Bu aracin tamamladigi kapak poster kaydina henuz yazilmamissa (kopan kosu) o da sayilir."""
        b, k = dict(self.poster.d.get("bizim") or {}), self.k.d
        if k.get("kimlik") and k.get("sha"):
            b.setdefault(str(k["kimlik"][0]), k["sha"]["1"])
        return b

    def esitle(self):
        """Yeni kapagin numarasi + ozeti poster kaydina (yerel + Drive). Drive yazilamazsa is akisi kosu sonunda yeniden dener, o da olmazsa kosu kirmizi biter."""
        b = self.bizim()
        if b != self.poster.d.get("bizim"):
            self.poster.yaz(sart=False, bizim=b)

    def tani(self, L, shop):
        """Canli ilan (gorselleriyle) -> kapak "eski" | "yeni" | "yarim". 14 gorselin numarasi kayittaki ve plandaki dosyalara cikmiyorsa DUR."""
        K.ilan_denetle(L, self.P["ilan"], shop, self.c)
        R, b, g = F.gorseller(dict(ilan=L)), self.bizim(), self.P["gorsel"]["1"]
        no = [x.get("listing_image_id") for x in R]
        if [x.get("rank") for x in R] != list(range(1, ADET + 1)):
            dur(f"{self.c}: canlida {len(R)} gorsel var ya da siralari bozuk, beklenen {ADET}")
        kotu = [i for i, (n, s) in enumerate(zip(no, T.TOPLU["gorsel_sha"][self.c]), 1) if i > 1 and b.get(str(n)) != s]
        if kotu:
            dur(f"{self.c}: {kotu}. gorsel plandaki dosya degil (elle ya da baska aracla degismis olabilir); elle bakilmali")
        taraf = "yarim"
        if "suren" not in self.k.d:
            taraf = next((t for t in ("eski", "yeni") if b.get(str(no[0])) == g[t]["sha256"]), None)
            if not taraf:
                dur(f"{self.c}: canlidaki kapak yayindaki ozetle ayni degil (numara {no[0]}); yazilmaz, elle bakilmali")
            if K.duz(R[0].get("alt_text")) != g[taraf]["alt"]:
                dur(f"{self.c}: kapagin alt metni beklenen ({taraf}) degil: {K.duz(R[0].get('alt_text'))!r}")
        self.P["kimlik"] = no
        if not self.yarim:                               # biten isin eski kaydi degil, az once dogrulanan canli hal esas
            self.k.d = dict(listing_id=self.P["ilan"], kimlik=no, sha={"1": g[taraf]["sha256"]})
        return taraf


# ---------------------------------------------------------------- Etsy
def oku(api, shop, isler, toplu):
    """-> ({cift: "eski" | "yeni" | "yarim"}, {cift: sorun}, okuyucular). kuru: toplu okuma (2 istek), tutmayan ilan kendi ucundan bir kez daha okunur, son soz onun.
    yaz, geri, kontrol: karar yalniz ilanin kendi ucundan (ilan basina 1 istek); toplu okuma bayat kalabilir."""
    hz, hal, kotu = T.B.TO.toplu(api, [i.P["ilan"] for i in isler]) if toplu else {}, {}, {}
    for i in isler:
        for o in ([hz[i.P["ilan"]]] if toplu else []) + [T.B.TO.tekil(api)]:
            try:
                hal[i.c] = i.tani(o.get(f"/listings/{i.P['ilan']}", params={"includes": "images"}), shop)
                kotu.pop(i.c, None)
                hz[i.P["ilan"]] = o                      # yedek de tutan okuyucudan alinir
                break
            except SystemExit as e:
                kotu[i.c] = str(e.code)
    return hal, kotu, hz


def kuru(api, shop, isler, hal, kotu, hz, out):
    """Her ilanin tam yedegi + yazim oncesi denetimin aynisi."""
    for i in isler:
        H = K.oku(hz[i.P["ilan"]], shop, i.P["ilan"])
        kaydet(Path(out, i.c), "ILK.json", H)
        if i.c not in kotu:
            try:
                G.denetle(H, i.P, i.k, "yeni", shop)
            except SystemExit as e:
                kotu[i.c] = str(e.code)


def yaz(api, shop, isler, hal, hedef, D, out):
    rapor, rc = {}, 0
    for i in isler:
        kaydet(Path(out, i.c), "POSTER_KAYDI_ONCE.json", i.poster.d)      # poster aracinin kaydi: degismeden onceki hali
        i.esitle()                                       # onceki kosu poster kaydini yazamadan koptuysa
        if hal[i.c] == hedef and not i.yarim:
            rapor[i.c] = "ZATEN TAMAM"
            continue
        if api.remaining is None or int(api.remaining) < ISTEK + E.KOTA_SINIRI:
            rapor[i.c], rc = f"KOTA YETMEDI ({api.remaining}); yarim ilan yok, yeniden kosulunca buradan surer", 1
            break
        api.kota_kapisi(i.c)
        try:
            G.uygula(api, shop, i.P, i.k, hedef, D[i.c], {}, Path(out, i.c))
            rapor[i.c] = "PASS"
        except BaseException as e:
            rapor[i.c] = f"DURDU: {str(e)[:300]}"
            raise
        finally:
            i.esitle()
            kaydet(out, "RAPOR.json", rapor)
        E.log(f"  {len(rapor)}/{len(isler)} {i.c} {i.P['ilan']}: PASS | kota {api.remaining}")
    kaydet(out, "RAPOR.json", rapor)
    E.log(f"SONUC {hedef}: {sum(x in ('PASS', 'ZATEN TAMAM') for x in rapor.values())}/{len(isler)} tamam | kota {api.remaining}")
    return rc


# ---------------------------------------------------------------- plan kurma (Etsy'siz)
def plan_kur(liste, klasor, kesin, yol, canlida_yok=False):
    """LISTE.json satirlari (cift, ilan, yazi, sha256, yayindaki_sha256, alt_eski, alt_yeni) + yanindaki <CIFT>_01_KAPAK_HEDIYE.jpg -> kapak_hediye.json. Eski ozet ve alt metin poster planindan alinir, listeyle ayni olmali."""
    if T.TOPLU["hediye_kapak"]:
        dur("poster plani hediye kapakla esitlenmis; once --mod esitle --hedef eski")
    if not re.fullmatch(r"YENI[A-Za-z0-9_]*", klasor):     # is akisindaki kalipla ayni
        dur("--klasor yazilmali ve YENI ile baslamali")
    I = {}
    for x in json.loads(Path(liste).read_text(encoding="utf-8")):
        c = x["cift"]
        g, r = T.plan_kur(c)["gorseller"][0], T.ILANLAR[c]["listing_id"]
        s = hashlib.sha256(Path(liste).with_name(f"{c}_01_KAPAK_HEDIYE.jpg").read_bytes()).hexdigest()
        if c in I or (x["ilan"], x["sha256"], x["yayindaki_sha256"]) != (r, s, g["sha256"]):
            dur(f"{c}: listedeki ilan ya da ozet depoyla / dosyayla ayni degil, ya da cift iki kez yazili")
        alt = f"{g['alt']}, with the words {x['yazi'].title()} below the poster"
        if not re.fullmatch(YAZI, x["yazi"]) or (x.get("alt_eski"), x.get("alt_yeni")) != (g["alt"], alt):
            dur(f"{c}: listedeki yazi ya da alt metin beklenen bicimde degil")
        I[c] = dict(ilan=r, yazi=x["yazi"], gorsel={"1": dict(eski=dict(sha256=g["sha256"], alt=g["alt"]), yeni=dict(sha256=s, alt=alt))})
    if TEK not in I:
        dur(f"deneme ilani {TEK} listede yok")
    giden = [c for c, P in ILANLAR.items() if c not in I or I[c]["gorsel"]["1"]["yeni"] != P["gorsel"]["1"]["yeni"]]      # canlida yaziliysa yeni planla geri alinamaz
    print(f"cikan ya da kapagi degisen: {', '.join(giden) or 'yok'}\ngiren: {', '.join(c for c in I if c not in ILANLAR) or 'yok'}")
    if giden and not canlida_yok:
        dur("bu ciftlerin hicbiri canlida yazili degilse --canlida-yok; yaziliysa once ESKI planla --mod geri + kontrol")
    ne = f"{len(I)} cift posterin hediye yazili kapagi. Duzen onayi: Serdar 30 Ara 2026 18:59 UTC 'ok' (ornek Kova-Terazi). ETSY'YE YUKLEME ONAYI AYRI. Kaynak: proje klasoru ilan-gorselleri/{Path(liste).resolve().parent.name}/LISTE.json."
    yol.write_text(json.dumps({**PLAN, "aciklama": ne, "liste_kesin": kesin, "yeni_klasor": klasor, "ilanlar": dict(sorted(I.items()))}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    print(f"{yol.name}: {len(I)} cift, liste {'KESIN' if kesin else 'taslak'}")


# ---------------------------------------------------------------- plan esitleme (Etsy'siz)
def plan_esitle(ciftler, hedef, yol):
    """cift_poster_toplu.json: 1. gorselin ozeti + "hediye_kapak" (alt metne eklenen yazi). Dosyanin gerisi bayt bayt ayni."""
    s = yol.read_text(encoding="utf-8")
    h = dict(json.loads(s)["hediye_kapak"])
    for c in ciftler:
        g, y = ILANLAR[c]["gorsel"]["1"], ILANLAR[c]["yazi"].title()
        e, n = g["eski" if hedef == "yeni" else "yeni"]["sha256"], g[hedef]["sha256"]
        if s.count(e) + s.count(n) != 1:
            dur(f"{c}: kapak ozeti planda bir kez yok")
        s = s.replace(e, n)
        h.pop(c, None)
        h.update({c: y} if hedef == "yeni" else {})
    s, n = re.subn(r'"hediye_kapak": \{[^}]*\}', lambda m: '"hediye_kapak": ' + json.dumps(dict(sorted(h.items())), ensure_ascii=False), s)
    if n != 1:
        dur("planda hediye_kapak alani bir kez yok")
    yol.write_text(s, encoding="utf-8")
    print(f"{yol.name}: {len(ciftler)} cift {hedef} kapakla esitlendi, hediye_kapak {len(h)}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mod", required=True, choices=["kuru", "yaz", "geri", "kontrol", "plan", "esitle"])
    ap.add_argument("--cift", default="", help="tek | kalan | hepsi | CIFT,CIFT")
    ap.add_argument("--hedef", choices=("yeni", "eski"), default="yeni", help="yalniz kontrol ve esitle")
    ap.add_argument("--confirm", default="")
    ap.add_argument("--liste", default="", help="yalniz plan")
    ap.add_argument("--klasor", default="", help="yalniz plan (zorunlu)")
    ap.add_argument("--canlida-yok", action="store_true", help="yalniz plan: cikan ya da degisen ciftlerin hicbiri canlida yazili degil")
    ap.add_argument("--kesin", action="store_true", help="yalniz plan: son liste ve kapaklar Serdar'a gosterildi")
    ap.add_argument("--medya", default="_medya", help="eski ve yeni kapaklarin klasoru")
    ap.add_argument("--durum", default="_work/durum", help="<durum>/<cift>/DURUM.json (yoksa bos baslar)")
    ap.add_argument("--uzak", default="")
    ap.add_argument("--poster", default="_work/poster", help="poster aracinin kayitlari: <ilan>.json")
    ap.add_argument("--poster-uzak", default="")
    ap.add_argument("--out", default="_out")
    a = ap.parse_args(argv)
    if a.mod in CONFIRM and a.confirm != CONFIRM[a.mod]:
        dur(f"--mod {a.mod} icin --confirm {CONFIRM[a.mod]}")
    if a.mod == "plan":
        return plan_kur(a.liste, a.klasor, a.kesin, Path(__file__).with_name("kapak_hediye.json"), a.canlida_yok)
    if (a.mod == "yaz" or (a.mod, a.hedef) == ("esitle", "yeni")) and PLAN["liste_kesin"] is not True:
        dur("liste kesin degil (kapak_hediye.json liste_kesin); son liste ve kapaklar once Serdar'a gosterilir")
    ciftler = sec(a.cift)
    plan_dogrula(ciftler)
    if a.mod == "esitle":
        return plan_esitle(ciftler, a.hedef, Path(T.__file__).with_name("cift_poster_toplu.json"))
    D = {c: dosyalar(a.medya, c) for c in ciftler} if a.mod != "kontrol" else {}
    isler = [Is(c, a) for c in ciftler]
    if a.mod == "yaz" and ciftler != [TEK]:              # once tek ilan
        t = Is(TEK, a)
        if t.yarim or (t.k.d.get("sha") or {}).get("1") != t.P["gorsel"]["1"]["yeni"]["sha256"]:
            dur(f"once tek ilan ({TEK}) yazilip sayfasina bakilmali")
    key, sec_, shop = (os.environ[k] for k in ("ETSY_API_KEY", "ETSY_SHARED_SECRET", "ETSY_SHOP_ID"))
    E.mask(key)
    E.mask(sec_)
    store = E.TokenStore(os.environ["TOKEN_FILE"], key, sec_)
    if store.needs_refresh():
        store.refresh()
    api = G.Istemci(store)
    hal, kotu, hz = oku(api, shop, isler, a.mod == "kuru")
    if a.mod == "kontrol":
        kotu.update({c: f"kapak {t}, beklenen {a.hedef}" for c, t in hal.items() if t != a.hedef})
    if a.mod == "kuru":
        kuru(api, shop, isler, hal, kotu, hz, a.out)
    ozet = dict(mod=a.mod, kapak=hal, kotu=kotu, kalan_kota=api.remaining)
    kaydet(a.out, "PLAN.json", ozet)
    if kotu:
        dur(f"{len(kotu)}/{len(isler)} ilan tutmadi, hicbir sey yazilmadi: {json.dumps(kotu, ensure_ascii=False)[:1500]}")
    E.log(f"{a.mod.upper()} okuma PASS: {len(isler)} ilan {json.dumps(hal)} | kota {api.remaining}")
    return yaz(api, shop, isler, hal, "eski" if a.mod == "geri" else "yeni", D, a.out) if a.mod in CONFIRM else 0


if __name__ == "__main__":
    sys.exit(main())
