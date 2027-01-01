#!/usr/bin/env python3
"""YAYINDAKI urunlerde SADE METIN, DOSYA ve KAPAK yazimi. Uc ayri is, uc ayri kosu; fiyat, etiket, film, secenek, durum yazma yolu YOKTUR. Plan: anlasilir_metin.json.

  --is metin : butun BASLIK + butun ACIKLAMA (ilan basina tek son metin), tek istekte. Dosyaya ve gorsele dokunmaz.
  --is dosya : yalniz indirme dosyalari (Eklips, Yukselen, Venus-Mars, Kaset, Geri Sayim).
  --is kapak : yalniz 1. gorsel ve alt metni (plandaki urunler). Kaydi ayri: <durum>/KAPAK/<urun>. Ayni ilanda baska is yarimken hicbir is baslamaz.

  --mod kuru : SALT OKUMA. Butun ilanlar TEK toplu istekle (baslik, aciklama, durum, ceviri) + dosya isinde tam okuma (kapak isinde gorsel boylari icin ikinci toplu istek); degisecekler PLAN.json. Yazimdan sonra "kalan is" bos cikar.
  --mod yaz  : --confirm ANLASILIR_METIN_YAZ (is akisinda serdar-yayin onayi). Grubun BUTUN ilanlari ilk yazimdan once kapilardan gecer. Sonra ilan ilan: yedek, yazim, geri okuma; ilk hatada
               durur. Her iste once yalniz saturndefteri: onun isi bitmemisse baska ilana yazilmaz; metinde oteki kisiye ozel dijitallerden once bulusma. Yarida kalirsa ayni komut kaldigi yerden surer (biten ilan canli halinden anlasilir).
  --mod geri : --confirm ANLASILIR_METIN_GERI (serdar-yayin onayi). Ayni yol, eski metin, eski dosyalar ya da eski kapak.
Metinde HICBIR SEY yazilmaz: canli baslik + aciklama BIRLIKTE plandaki eski (ya da yeni) hal degilse, ilanda ceviri varsa, ilan yayinda degilse ya da yeni metin yayinda olmayan bir ilana link veriyorsa.
Parcalar denenmis araclardan: ilan_metin_toplu (toplu okuma), ilan_link_ekle (tam okuma, karsilastirma), galeri_yaz (indirme dosyalari, gorsel ustune yazma).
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
import musteri_duzelt as MD  # noqa: E402

G, K, F, E, M, dur, kaydet = MD.G, MD.K, MD.F, MD.E, MD.M, MD.dur, MD.kaydet
IS = json.loads(Path(__file__).with_name("anlasilir_metin.json").read_text(encoding="utf-8"))      # {"metin": {urun: ...}, "dosya": ..., "kapak": ...}
ILK = "saturndefteri"                                                # her iste once tek ilan, canli sayfaya bakilir
KISISEL = ("bulusma", "ikitelefon", "onikiev", "takvim_dijital")     # kisiye ozel dijital: musteri sayfasindaki teslimat yazisi yalniz panelde secilen bir ayara bagli ve API'de gorunmuyor (1 Oca 2027). Once ilki yazilir, sayfasina bakilir
CONFIRM = {"yaz": "ANLASILIR_METIN_YAZ", "geri": "ANLASILIR_METIN_GERI"}
OLAGAN = dict(metin=18, dosya=60, kapak=30)                          # bir ilanda olagan istek; sahte magazada metin 16, dosya 53, kapak 24; gercek olcum: metin 16 (52804362264), 5 dosya 33 (52807014366), metin + kapak + 5 dosya 65 (53092002724)
PLAN, GRUP = {}, {}


def kur(is_):
    """PLAN = yalniz bu isin ilanlari: istemci bu kosuda baska ilana ve baska alana yazamaz."""
    PLAN.clear()
    PLAN.update(IS[is_])
    GRUP.clear()
    GRUP["hepsi"] = list(PLAN)
    GRUP["kalan"] = [u for u in GRUP["hepsi"] if u != ILK]


class Istemci(G.Istemci):
    """Yalniz plandaki ilanlar; baslik + aciklama (o an hazirlanan tek istek) ya da dosya / kapak adimindaki tek istek. Baska her yazim YASAK."""
    metin_izin = None                                                # (yol, govde)

    def _izin(self, m, yol, veri, params=None):
        if str(m).upper() == "GET":
            return
        n = re.match(r"/shops/\d+/listings/(\d+)(?=/|$)", yol)
        P = next((P for P in PLAN.values() if n and P["ilan"] == n[1]), None)
        if not P:
            raise SystemExit(f"YASAK yazma: {m} {yol}")
        if str(m).upper() == "PATCH":
            if "yeni" not in P or self.metin_izin != (yol, veri) or params or not veri or not set(veri) <= {"title", "description"}:
                raise SystemExit(f"YASAK yazma: {m} {yol}")
            return
        if P.get("gorsel") and yol.endswith(f"/listings/{n[1]}/images") and set(veri or {}) == {"rank", "overwrite", "alt_text"} and veri["rank"] in P["gorsel"]:
            G.F.Istemci._izin(self, m, yol, veri, params)    # yalniz galeri_yaz'in o an hazirladigi tek istek
            return
        if not P.get("dosya") or not self.dosya_ilan or not re.fullmatch(rf"/shops/\d+/listings/{self.dosya_ilan}/files(/\d+)?", yol):
            raise SystemExit(f"YASAK yazma: {m} {yol}")
        super()._izin(m, yol, veri, params)


# ---------------------------------------------------------------- metin
def metin_kapisi(P, hedef):
    """Yazilacak metnin kendisi (Etsy okunmadan): yasak ifade, uzun tire, Etsy baslik kurallari, cizim / yapay zeka cumlesi."""
    b, a = P[hedef]["baslik"], P[hedef]["aciklama"]
    if not b or not a or any(html.unescape(x) != x or K.duz(x) != x for x in (b, a)):
        dur("baslik ya da aciklama bos, cift kodlanmis ya da bas / son bosluklu")
    if P["eski"] == P["yeni"]:
        dur("planda eski ve yeni metin ayni; yazilacak bir sey yok")
    if len(b) > 140 or re.search(r"[^\w ,.'’&:%+()/|-]|  ", b) or any(b.count(x) > 1 for x in "%:&+"):
        dur(f"baslik Etsy kuralina uymuyor (en cok 140 harf; % : & + en cok bir kez; yalniz harf, rakam ve basit isaret): {b!r}")
    if re.search("[–—]", b + a) or E.metin_yasak_kapisi("PATCH", f"/shops/1/listings/{P['ilan']}", data={"title": b, "description": a}, mod="ENGEL"):
        dur("metinde uzun tire ya da yasak ifade")
    K.beyan(a)


def linkler(t):
    return set(re.findall(r"etsy\.com/listing/(\d+)", t))


def taraf(baslik, aciklama, P):
    """Canli baslik ile aciklama BIRLIKTE plandaki hangi hal; ikisi de degilse None."""
    return next((t for t in ("eski", "yeni") if (K.duz(baslik), K.duz(aciklama)) == (P[t]["baslik"], P[t]["aciklama"])), None)


def metin_isi(P, baslik, aciklama, hedef):
    t = taraf(baslik, aciklama, P)
    if not t:
        dur("canlidaki baslik ya da aciklama plandaki eski ve yeni halden farkli (elle ya da baska aracla degismis); yazilmaz")
    return t != hedef


def farklar(a, b):
    """Baslik, aciklama ve basliktan tureyen adres disinda degisen her sey."""
    return [x for x in K.farklar(a, b) if x not in ("ilan.title", "ilan.url")]


def metin_yaz(api, shop, P, H, hedef, out):
    """Tek PATCH: yalniz degisecek alanlar. Hemen once durum yeniden okunur (taslaga giden guncelleme onu yayina alirdi). Sonucu geri okuma soyler."""
    lid, h = P["ilan"], P[hedef]
    L = api.get(f"/listings/{lid}")
    if L.get("state") != "active":
        dur("ilan yayinda degil; yazilmadi")
    if any(L.get(x) != H["ilan"].get(x) for x in ("title", "description")):
        dur("baslik ya da aciklama yedekten sonra degisti; yazilmadi")
    farklar(H, H)                                      # karsilastirma bu yanitlarla calisiyor mu: yazimdan ONCE belli olsun
    veri = {a: h[b] for a, b in (("title", "baslik"), ("description", "aciklama")) if K.duz(L.get(a)) != h[b]}
    yol, hata, S = f"/shops/{shop}/listings/{lid}", None, None
    api.metin_izin = (yol, veri)
    try:
        with K.beyan(h["aciklama"]):
            api.patch(yol, veri)
    except (SystemExit, Exception) as e:  # noqa: BLE001  cevap kaybolmus olabilir
        hata = f"{type(e).__name__}: {str(e)[:200]}"
        E.log(f"::warning::yazim cevabi: {hata}")
    finally:
        api.metin_izin = None
    for i in range(K.TUR):
        i and time.sleep(K.BEKLE_SN)
        son_ok = False
        try:
            S = K.oku(api, shop, lid)
        except (SystemExit, Exception) as e:  # noqa: BLE001  tek kopuk okuma sonucu gizlemesin
            E.log(f"::warning::geri okuma {i + 1}/{K.TUR}: {type(e).__name__}: {str(e)[:200]}")
            continue
        son_ok = True
        t, fark = taraf(S["ilan"].get("title"), S["ilan"].get("description"), P), farklar(H, S)
        if t == hedef and not fark:
            break
    if S is None or not son_ok:                        # elde kalan okuma varsa da kopmadan onceki, bayat olabilir
        dur(f"BELIRSIZ: metin yazilmis OLABILIR, geri okuma tamamlanamadi; canli ilan bu kosunun ONCE.json'i ile karsilastirilmali (yazim cevabi {hata or 'sorunsuz'})")
    kaydet(out, "SONRA.json", S)
    if t != hedef or fark:
        dur(f"geri okuma FAIL: metin {'dogru' if t == hedef else 'YAZILMADI' if t else 'IKI HALDEN DE FARKLI'}, degisen baska alan {fark}"
            f"{' (quantity / envanter: arada satis olmus olabilir)' if {'ilan.quantity', 'envanter'} & set(fark) else ''}, yazim cevabi {hata or 'sorunsuz'}")
    E.log(f"  {lid} {' + '.join(veri)} yazildi, geri okundu")


# ---------------------------------------------------------------- dosya ve kapak
def gp(P, H):
    """galeri_yaz'in bekledigi plan. Planda olmayan gorseller bugunku haliyle kabul edilir (baska iste degisebilirler)."""
    return dict(ilan=P["ilan"], gorsel=P.get("gorsel", {}), renk_bagi=0, kimlik=G.nolar(H), dosya=P.get("dosya"))


def dosya_isi(P, H, k, hedef, shop):
    """-> dict(dosya, kapak): yapilacak is var mi. Tutmuyorsa DUR."""
    if "taban" not in k.d:
        kim = k.d.pop("kimlik", None)                    # biten isin gorsel numaralari eskir; yalniz yarim iste gecerlidir
        if P.get("gorsel"):                              # degisecek kapak ise yalniz numarasiyla taninir: planda bugunku, bizim yazimimizdan sonra kayitta
            if kim:
                k.d["kapak_no"] = kim[0]
            bilinen, canli = k.d.get("kapak_no") or P["kapak_no"], (G.nolar(H) or [None])[0]
            if canli != bilinen:
                dur(f"canlidaki kapak ({canli}) bilinen kapak ({bilinen}) degil; elle ya da baska iste degismis, dokunulmaz")
    Q, yarim = gp(P, H), "taban" in k.d
    kapak = bool(G.denetle(H, Q, k, hedef, shop))
    dosya = G.dosya_denetle(H, Q, k, hedef)
    return dict(dosya=bool(P.get("dosya")) and (dosya or yarim), kapak=kapak or yarim and not P.get("dosya"))


def bitti(P, y):
    """Ilanin dosya ve kapak isi kayda gore bitti mi."""
    d = json.loads(y.read_text(encoding="utf-8")) if y.is_file() else {}
    return "taban" not in d and (not P.get("dosya") or d.get("dosya_taraf") == "yeni") and all((d.get("sha") or {}).get(s) == g["yeni"]["sha256"] for s, g in P.get("gorsel", {}).items())


def yer(durum, u, is_):
    return Path(durum, *["KAPAK"] * (is_ == "kapak"), u, "DURUM.json")


def yarim(durum, u, is_):
    """Ayni ilanda BASKA isin yarim kaydi: onun karsilastirmasi ilk haliyle yapilir, arada baska alan degisirse o is kilitlenirdi."""
    return [x for x in ("dosya", "kapak") if x != is_ and (y := yer(durum, u, x)).is_file() and "taban" in json.loads(y.read_text(encoding="utf-8"))]


# ---------------------------------------------------------------- ilan
def istek(P, r):
    """Bir ilanda en kotu istek (5xx okuma tekrarlari haric): ilk okuma + metin (1 + PATCH 3 deneme + 7 x TUR) ya da galeri_yaz'in hesabi."""
    return 7 + (4 + 7 * K.TUR if r.get("metin") else 0) + (G.istek(dict(gorsel=P["gorsel"] if r.get("kapak") else {}, dosya=P["dosya"] if r.get("dosya") else None)) if r.get("dosya") or r.get("kapak") else 0)


def olagan(r):
    return sum(OLAGAN[a] for a in r if r[a])


def uygula(api, shop, ad, P, k, hedef, R, I, out):
    H = K.oku(api, shop, P["ilan"])
    kaydet(out, "ONCE.json", H)
    K.ilan_denetle(H["ilan"], P["ilan"], shop, "ilan")
    r = dosya_isi(P, H, k, hedef, shop) if k else dict(metin=metin_isi(P, H["ilan"].get("title"), H["ilan"].get("description"), hedef))
    gerek = istek(P, r) - 7 + E.KOTA_SINIRI              # ilk okuma yapildi
    if any(r.values()) and (api.remaining is None or int(api.remaining) < gerek):
        dur(f"{ad}: kalan kota {api.remaining} < {gerek}; bu ilana hicbir sey yazilmadi, ayni komut sonra kaldigi yerden surer")
    if r.get("metin"):
        metin_yaz(api, shop, P, H, hedef, out)
    elif any(r.values()):
        G.uygula(api, shop, gp(P, H), k, hedef, R, I, Path(out, "dosya"))
    E.log(f"{ad} {P['ilan']} PASS ({hedef}): {[a for a in r if r[a]] or 'zaten bu halde'} | kota {api.remaining}")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--is", dest="is_", required=True, choices=["metin", "dosya", "kapak"])
    ap.add_argument("--mod", required=True, choices=["kuru", "yaz", "geri"])
    ap.add_argument("--urun", required=True, help="saturndefteri | kalan | hepsi (yalniz kuru ve geri) | plandaki tek urun")
    ap.add_argument("--confirm", default="")
    ap.add_argument("--medya", required=True, help="dosya ve kapak isinde eski ve yeni dosyalar: <medya>/<urun>/...")
    ap.add_argument("--durum", required=True, help="<durum>/<urun>/DURUM.json (dosya), <durum>/KAPAK/<urun>/DURUM.json (kapak); yoksa bos baslar")
    ap.add_argument("--uzak", default="", help="kayitlarin Drive klasoru")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    kur(a.is_)
    if a.urun not in {*PLAN, *GRUP}:
        dur(f"{a.urun} bu isin ({a.is_}) planinda yok")
    if a.mod in CONFIRM and a.confirm != CONFIRM[a.mod]:
        dur(f"--mod {a.mod} icin --confirm {CONFIRM[a.mod]}")
    urunler, hedef = GRUP.get(a.urun, [a.urun]), "eski" if a.mod == "geri" else "yeni"
    if not urunler or ILK not in PLAN:
        dur(f"planda bu is icin ilan yok ({a.is_} {a.urun})")
    if a.mod == "yaz" and a.urun == "hepsi":
        dur(f"once yalniz {ILK} yazilir ve canli sayfaya bakilir, sonra 'kalan'")
    R, I, kayit = {}, {}, {}
    for u in urunler:
        y = yer(a.durum, u, a.is_)
        if yarim(a.durum, u, a.is_):
            dur(f"{u}: {yarim(a.durum, u, a.is_)} isi yarim kalmis; once o bitirilir")
        if a.is_ == "metin":
            try:
                metin_kapisi(PLAN[u], hedef)
            except SystemExit as e:
                dur(f"{u}: {e.code}")
            if hedef == "yeni" and u in IS["dosya"] and not bitti(IS["dosya"][u], y):      # yeni metin yeni dosyalari anlatir
                if a.mod == "yaz":
                    dur(f"{u}: indirme dosyalari henuz yenilenmedi; once --is dosya yazilir")
                E.log(f"::warning::{u}: indirme dosyalari henuz yenilenmedi; bu haliyle 'yaz' DURUR")
            continue
        R[u] = G.dosyalar(Path(a.medya, u), dict(gorsel=PLAN[u].get("gorsel", {})))
        I[u] = G.indirilecekler(Path(a.medya, u), PLAN[u])
        if not y.is_file():
            kaydet(y.parent, y.name, {})
        kayit[u] = F.Kayit(y, f"{a.uzak}/{'KAPAK/' * (a.is_ == 'kapak')}{u}/DURUM.json" if a.uzak else "")
    key, sec, shop = (os.environ[k] for k in ("ETSY_API_KEY", "ETSY_SHARED_SECRET", "ETSY_SHOP_ID"))
    E.mask(key)
    E.mask(sec)
    store = E.TokenStore(os.environ["TOKEN_FILE"], key, sec)
    if store.needs_refresh():
        store.refresh()
    api, T = Istemci(store), {}
    link = {u: linkler(PLAN[u]["yeni"]["aciklama"]) if a.is_ == "metin" and hedef == "yeni" else set() for u in urunler}
    C = M.oku(api, sorted({PLAN[u]["ilan"] for u in [*urunler, ILK, *(KISISEL[:1] if a.is_ == "metin" and KISISEL[0] in PLAN else ())]} | {n for L in link.values() for n in L}))      # 25 ilanda bir istek; bulunamayan ilan DUR
    kaydet(a.out, "TOPLU.json", C)
    Q = {}                                               # kapak isi: gorsellerin boyuyla ham toplu okuma; ilan basina 7 okuma harcanmaz, tam okumayi uygula yazimdan hemen once yapar
    for i in range(0, len(urunler) if a.is_ == "kapak" else 0, 25):
        Q.update({str(x.get("listing_id")): x for x in (api.get("/listings/batch", params={"listing_ids": ",".join(PLAN[u]["ilan"] for u in urunler[i:i + 25]), "includes": "images"}) or {}).get("results") or []})
    if Q:
        kaydet(a.out, "TOPLU_GORSEL.json", Q)
    for u in urunler:                                    # ilk yazimdan ONCE hepsi
        P = PLAN[u]
        c, T[u] = C[P["ilan"]], dict(ilan=P["ilan"], baslik=C[P["ilan"]]["alan"]["title"])
        try:
            if c["alan"]["state"] != "active":
                dur(f"ilan yayinda degil: {c['alan']['state']}")
            if a.is_ == "metin":
                if c["ceviri"]:
                    dur(f"ilanda ceviri var ({c['ceviri']}); yeni metinle celisirdi")
                if c["ayna"] not in (None, K.duz(c["aciklama"])):
                    E.log(f"::warning::{u}: ilanin kendi dil kaydi (translations) aciklamadan farkli; canli sayfada bakilmali")
                r = dict(metin=metin_isi(P, c["alan"]["title"], c["aciklama"], hedef))
                kapali = sorted(n for n in link[u] if C[n]["alan"]["state"] != "active")
                if r["metin"] and (kapali or P["ilan"] in link[u]):
                    dur(f"link verilecek ilan yayinda degil ya da ilanin kendisi: {kapali or P['ilan']}")
            elif a.is_ == "kapak":
                if not isinstance((Q.get(P["ilan"]) or {}).get("images"), list):
                    dur("toplu okuma gorselleri vermedi")
                r = dosya_isi(P, dict(ilan=Q[P["ilan"]], renk_gorsel=None), kayit[u], hedef, shop)
            else:
                H = K.oku(api, shop, P["ilan"])
                kaydet(Path(a.out, u), "ILK.json", H)
                if hedef == "eski" and u in IS["metin"] and taraf(H["ilan"].get("title"), H["ilan"].get("description"), IS["metin"][u]) == "yeni":
                    dur("ilanin metni yeni dosyalari anlatiyor; once --is metin --mod geri")
                r = dosya_isi(P, H, kayit[u], hedef, shop)
            T[u].update(kalan_is=[x for x in r if r[x]], olagan_istek=olagan(r), en_cok_istek=istek(P, r) if any(r.values()) else 7)
        except SystemExit as e:
            T[u].update(sorun=str(e.code), canli_aciklama=c["aciklama"])
    kaydet(a.out, "PLAN.json", dict(T, **{"is": a.is_, "mod": a.mod, "kalan_kota": api.remaining}))
    if [u for u in T if "sorun" in T[u]]:
        dur(f"on kontrol FAIL, hicbir sey yazilmadi: { {u: x['sorun'] for u, x in T.items() if 'sorun' in x} }")
    is_ = [u for u in urunler if T[u]["kalan_is"]]
    c = C[PLAN[ILK]["ilan"]]
    if a.mod == "yaz" and [u for u in is_ if u != ILK] and not (taraf(c["alan"]["title"], c["aciklama"], PLAN[ILK]) == "yeni" if a.is_ == "metin" else bitti(PLAN[ILK], yer(a.durum, ILK, a.is_))):
        dur(f"once yalniz {ILK} yazilir ve canli sayfasina bakilir; onun {a.is_} isi henuz bitmedi. Hicbir sey yazilmadi")
    c = C[PLAN[KISISEL[0]]["ilan"]] if a.is_ == "metin" and KISISEL[0] in PLAN else None
    if c and hedef == "yeni" and set(is_) & set(KISISEL[1:]) and taraf(c["alan"]["title"], c["aciklama"], PLAN[KISISEL[0]]) != "yeni":
        soz = f"kisiye ozel dijitallerden once yalniz {KISISEL[0]} yazilir ve canli sayfasindaki teslimat yazisina bakilir"
        if a.mod == "yaz":
            dur(f"{soz}. Hicbir sey yazilmadi")
        E.log(f"::warning::{soz}; bu haliyle 'yaz' DURUR")
    # olagan harcama + en pahali ilanin en kotu hali: kota ortada bitip is ikinci onaya kalmasin. Her ilandan once o ilanin en kotu hali ayrica aranir (uygula)
    gerek = sum(T[u]["olagan_istek"] for u in is_) + max([T[u]["en_cok_istek"] - T[u]["olagan_istek"] for u in is_] or [0]) + E.KOTA_SINIRI
    E.log(f"ON KONTROL PASS ({a.is_}): {len(urunler)} ilan yayinda, beklenen halde | yapilacak {len(is_)} ilan: { {u: T[u]['kalan_is'] for u in is_} } | yazim icin en az {gerek if is_ else 0} istek | kota {api.remaining}")
    if a.mod not in CONFIRM:
        return 0
    if is_ and (api.remaining is None or int(api.remaining) < gerek):
        dur(f"kalan kota {api.remaining} < {gerek}; hicbir sey yazilmadi")
    for n, u in enumerate(is_, 1):
        uygula(api, shop, u, PLAN[u], kayit.get(u), hedef, R.get(u), I.get(u), Path(a.out, u))
        E.log(f"ILERLEME {n}/{len(is_)}")
    E.log(f"SONUC PASS: {len(is_)} ilan {hedef} halde ({len(urunler) - len(is_)} ilan zaten bu haldeydi) | kota {api.remaining}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
