#!/usr/bin/env python3
"""YAYINDAKI dijital cift ilani, ilan ilan. Serdar 24 Ara 2026 07:42 "Evet, tek ilanda dene": yalniz Boga-Basak dijital (4633975933); kalan 77 ayri onay ister.
Yazilabilen ilanlar dijital_cift_ilan.json icindeki "ilanlar" anahtarlaridir; baska ilana yazma yolu yoktur. Baslik, etiket, fiyat, adet, ozellik, dosya, durum degistirilmez.

  --mod yedek   : SALT OKUMA. Ilanin tamami + gorsel ve film DOSYALARI.
  --mod yaz     : --confirm DIJITAL_CIFT_CANLI (is akisinda serdar-yayin onayi). Canli hal planda sabitlenen yedekle ayniysa: siparis kutulari, aciklama, 9 ceviri,
                  gorseller (sirayla ustune yazilir), son adimda eski film kaldirilir; sonra her alan geri okunur. Yarida kalirsa yeniden kosulur.
  --mod geri    : --confirm DIJITAL_CIFT_GERI (serdar-yayin onayi). Ayni alanlar yedekten geri konur (son adim: eski film yeniden yuklenir).
  --mod prova   : SALT OKUMA. Yazimin on kosullari ve degisecek alanlar (yazmadan).
  --mod kontrol : SALT OKUMA. Canli hal hedefle karsilastirilir (--hedef yeni | eski).
Ortam: ETSY_API_KEY, ETSY_SHARED_SECRET, ETSY_SHOP_ID, TOKEN_FILE."""
import argparse
import html
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import etsy_common as E  # noqa: E402
import toplu_okuma as TO  # noqa: E402
from boga_basak_ilan import dur, duz, fiyat, indir, kaydet, oku_json, sha, sirali, tekrar_oku  # noqa: E402

PLAN = json.loads(Path(__file__).with_name("dijital_cift_ilan.json").read_text(encoding="utf-8"))
ONAY = {"yaz": "DIJITAL_CIFT_CANLI", "geri": "DIJITAL_CIFT_GERI"}
DILLER = ("de", "fr", "es", "it", "nl", "sv", "pl", "ja", "ru")
ALAN = ("state", "title", "description", "tags", "materials", "shop_section_id", "taxonomy_id", "shipping_profile_id", "return_policy_id", "who_made", "when_made",
        "is_supply", "should_auto_renew", "is_customizable", "is_personalizable", "listing_type", "processing_min", "processing_max", "language", "price",
        "production_partners")
SORU_EK = "?supports_multiple_personalization_questions=true"
ISTEK = 260          # en kotu durum: 12 gorsel x (okuma + yazim + 6 okuma) + 11 metin / form yazimi ve okumasi + film + 8 tam okuma (17 istek)
BEKLE_SN = 5


class Istemci(E.Etsy):
    """Yazma izin listesi: yalniz `lid`; form, metin ve silme yalniz onceden verilen icerik / numara ile."""
    lid = None
    yaz_izni = film_izni = False
    beklenen = None           # (yol, govde): form, aciklama ve ceviri yazimi
    silinebilir = None        # tek seferlik silme yolu

    def _izin(self, yontem, yol, veri=None):
        m = str(yontem).upper()
        if m == "GET":
            return
        k = rf"/shops/\d+/listings/{self.lid}"
        ok = self.lid in PLAN["ilanlar"] and self.yaz_izni and (
            (m == "POST" and re.fullmatch(k + "/images", yol))
            or (m == "POST" and re.fullmatch(k + "/videos", yol) and self.film_izni)
            or (m in ("POST", "PATCH", "PUT") and re.fullmatch(k + r"(/personalization\?supports_multiple_personalization_questions=true|/translations/[a-z]{2})?", yol)
                and self.beklenen == (yol, veri))
            or (m == "DELETE" and re.fullmatch(k + r"/(images|videos)/\d+", yol) and self.silinebilir == yol))
        if not ok:
            raise SystemExit(f"YASAK yazma: {m} {yol}")

    def _call(self, method, path, params=None, data=None, ok404=False, json_body=None, tek=False):
        self._izin(method, path, data if data is not None else json_body)
        return super()._call(method, path, params=params, data=data, ok404=ok404, json_body=json_body, tek=tek)

    def post_file(self, path, files, data=None, tekrar=3):
        self._izin("POST", path)
        return super().post_file(path, files, data=data, tekrar=tekrar)

    def icerik_yaz(self, gonder, yol, veri):
        self.beklenen = (yol, veri)
        try:
            with E.artwork_kabul():
                return gonder(yol, veri)
        finally:
            self.beklenen = None

    def sil(self, yol):
        self.silinebilir = yol
        try:
            self.delete(yol, ok404=True)
        finally:
            self.silinebilir = None


# ---------------------------------------------------------------- okuma
def ham(t):
    return html.unescape(str(t or ""))


def soru_govde(qs):
    """Etsy'nin dondurdugu ya da plandaki sorular -> gonderilecek bicim (kimlikler atilir, dropdown'da instructions yok)."""
    out = []
    for q in qs:
        s = dict(question_type=q["question_type"], question_text=ham(q["question_text"]), required=bool(q.get("required")))
        if q["question_type"] == "dropdown":
            s["options"] = [dict(label=ham(o["label"])) for o in q["options"]]
        elif q["question_type"] == "text_input":
            s.update(instructions=ham(q.get("instructions")), max_allowed_characters=q.get("max_allowed_characters"))
        else:
            dur(f"beklenmeyen soru turu {q['question_type']}")
        out.append(s)
    return out


def galeri_oku(api):
    return sirali(api.get(f"/listings/{api.lid}", params={"includes": "images"}).get("images"))


def film_oku(api):
    return [dict(id=int(v.get("video_id") or 0), adres=v.get("video_url"), durum=v.get("video_state")) for v in
            (api.get(f"/listings/{api.lid}/videos", ok404=True) or {}).get("results") or []]


def soru_oku(api):
    return soru_govde((api.get(f"/listings/{api.lid}/personalization", ok404=True) or {}).get("personalization_questions") or [])


def canli_oku(api, shop):
    """Ilanin tum hali (yalniz GET). Adet okunur ama karsilastirilmaz: satis olunca degisir ve bu arac envantere yazmaz.
    api duz istemciyse her parca kendi ucundan; toplu_okuma.Hazir ise eldeki kayittan okunur ve gorsel listesi ayrica kendi ucuyla karsilastirilir (kayit bayatsa DUR)."""
    lid = api.lid
    L = api.get(f"/listings/{lid}", params={"includes": "images"})
    if isinstance(api, TO.Hazir):
        G = (api.get(f"/listings/{lid}/images") or {}).get("results")
        if [(x.get("listing_image_id"), duz(x.get("alt_text"))) for x in sirali(L.get("images"))] != [(x.get("listing_image_id"), duz(x.get("alt_text"))) for x in sirali(G)]:
            dur("gorsel listesi iki okumada farkli")
    inv = api.get(f"/listings/{lid}/inventory")
    ceviri = {}
    for d in DILLER:
        t = api.get(f"/shops/{shop}/listings/{lid}/translations/{d}", ok404=True)
        if t and (t.get("title") or t.get("description")):
            ceviri[d] = dict(title=ham(t.get("title")), description=ham(t.get("description")), tags=[ham(x) for x in t.get("tags") or []])
    oz = (api.get(f"/shops/{shop}/listings/{lid}/properties") or {}).get("results") or []
    dosya = (api.get(f"/shops/{shop}/listings/{lid}/files", ok404=True) or {}).get("results") or []
    alan = {a: L.get(a) for a in ALAN}
    alan.update(title=ham(L.get("title")), description=ham(L.get("description")), tags=[ham(x) for x in L.get("tags") or []], materials=[ham(x) for x in L.get("materials") or []],
                price=fiyat(L["price"]), production_partners=sorted(int(p["production_partner_id"]) for p in L.get("production_partners") or []))
    return dict(listing_id=str(L.get("listing_id")), alan=alan, ceviri=ceviri, soru=soru_oku(api), adet=L.get("quantity"),
                ozellik=sorted([int(p["property_id"]), sorted(map(int, p.get("value_ids") or []))] for p in oz),
                secenek=[[p.get("sku") or "", [[int(v["property_id"]), v.get("values")] for v in p.get("property_values") or []],
                          [[fiyat(o["price"]), bool(o.get("is_enabled"))] for o in p.get("offerings") or [] if not o.get("is_deleted")]]
                         for p in inv.get("products") or [] if not p.get("is_deleted")],
                dosya=sorted([int(f["listing_file_id"]), f.get("filename"), f.get("size_bytes")] for f in dosya),
                gorsel=[dict(sira=int(x["rank"]), id=int(x["listing_image_id"]), alt=duz(x.get("alt_text")), adres=x.get("url_fullxfull"), en=x.get("full_width"),
                             boy=x.get("full_height")) for x in sirali(L.get("images"))],
                film=film_oku(api))


def ilan_mi(C, lid):
    """Numara, tur ve ciftin dijital ilan listesindeki satiri tutmali (basliktan burc tahmin edilmez)."""
    satir = Path(__file__).resolve().parents[2].joinpath("data", "pod", "dijital78_ids.csv").read_text(encoding="utf-8").split()
    if C["listing_id"] != lid or C["alan"]["listing_type"] != "download" or f"{lid},{PLAN['ilanlar'][lid]['cift']}" not in satir:
        dur(f"ilan beklenen degil: {C['listing_id']} {C['alan']['listing_type']}")


def sabit(C):
    """Bu isin degistirmedigi her sey."""
    s = {k: C[k] for k in ("ozellik", "secenek", "dosya")}
    s.update({"alan." + a: v for a, v in C["alan"].items() if a != "description"}, **{f"ceviri.{d}": [t["title"], t["tags"]] for d, t in C["ceviri"].items()})
    return json.loads(json.dumps(s))


def metinler(C):
    return {"en": duz(C["alan"]["description"]), **{d: duz(t["description"]) for d, t in C["ceviri"].items()}}


# ---------------------------------------------------------------- hedef
def dosyalar(liste, klasor, ne):
    out = []
    for g in liste:
        p = Path(klasor, g["dosya"])
        if not p.is_file() or sha(p.read_bytes()) != g["sha256"]:
            dur(f"{ne} yok ya da beklenenden farkli: {g['dosya']}")
        out.append(dict(yol=p, sha=g["sha256"], alt=g.get("alt")))
    return out


def hedef_eski(Y, klasor):
    if len(Y["film"]) > 1:
        dur("yedekte birden cok film var")
    return dict(ad="eski", soru=Y["soru"], metin={"en": Y["alan"]["description"], **{d: t["description"] for d, t in Y["ceviri"].items()}},
                galeri=dosyalar(Y["gorsel"], klasor, "yedek gorseli"), film=(dosyalar(Y["film"], klasor, "yedek filmi") or [None])[0])


def hedef_yeni(Y, lid, medya, klasor):
    hedef_eski(Y, klasor)                                # geri donus dosyalari eksikse ya da bozuksa hic yazilmaz
    p = PLAN["ilanlar"][lid]
    if set(p["ceviri"]) != set(Y["ceviri"]) or {d: sha(t.encode()) for d, t in metinler(Y).items()} != p["eski_metin_sha256"]:
        dur("yedekteki metinler planin yazildigi metinler degil")
    return dict(ad="yeni", soru=soru_govde(p["sorular"]), metin={"en": p["aciklama"], **p["ceviri"]}, galeri=dosyalar(p["gorseller"], medya, "gorsel"), film=None)


def film_tamam(C, Y, H, d):
    no = [v["id"] for v in C["film"]]
    return no == [] if H["film"] is None else len(no) == 1 and no[0] in (Y["film"][0]["id"], d.get("film_no")) and C["film"][0]["durum"] == "active"


def farklar(C, Y, H, d):
    """Canli hal ile hedef arasindaki farklar ([] = tamam)."""
    a, b, k = sabit(C), sabit(Y), []
    k += [x for x in sorted({*a, *b}) if a.get(x) != b.get(x)]
    m, h = metinler(C), {x: duz(t) for x, t in H["metin"].items()}
    k += ["aciklama_" + x for x in sorted({*m, *h}) if m.get(x) != h.get(x)]
    if C["soru"] != H["soru"]:
        k.append("soru")
    if [(g["sira"], g["alt"]) for g in C["gorsel"]] != [(i + 1, g["alt"]) for i, g in enumerate(H["galeri"])]:
        k.append("gorsel")
    kim = {**{str(g["id"]): g["sha256"] for g in Y["gorsel"]}, **(d.get("bizim") or {})}
    if [kim.get(str(g["id"])) for g in C["gorsel"]] != [g["sha"] for g in H["galeri"]]:
        k.append("gorsel_kimlik")
    if H["ad"] == "yeni" and any((g["en"], g["boy"]) != (2000, 2000) for g in C["gorsel"]):
        k.append("gorsel_boy")
    if not film_tamam(C, Y, H, d):
        k.append("film")
    return k


# ---------------------------------------------------------------- yazim
def durum_kaydet(d, yol, uzak, sart=False):
    """DURUM her adimda Drive'a da yazilir (makine ortada olurse sonraki kosu yuklenen gorseli tanisin). sart=True: yazimdan ONCE; kaydedilemezse Etsy'ye yazilmaz."""
    kaydet(yol, d)
    if uzak and not any(subprocess.run(["rclone", "copyto", str(yol), uzak]).returncode == 0 for _ in range(3)):
        if sart:
            dur("durum Drive'a kaydedilemedi; bu adim yazilmadi")
        E.log("::warning::durum Drive'a kaydedilemedi; kosu sonunda yeniden denenecek")


def on_kosul(C, Y, d, lid):
    """Canli hal yedek ya da bu isin yarim hali degilse ilk yazimdan ONCE DUR."""
    if C["alan"]["state"] != "active":
        dur(f"ilan yayinda degil: {C['alan']['state']}")
    a, b, p = sabit(C), sabit(Y), PLAN["ilanlar"][lid]
    kotu = [x for x in sorted({*a, *b}) if a.get(x) != b.get(x)]
    eski, yeni = metinler(Y), {"en": duz(p["aciklama"]), **{x: duz(t) for x, t in p["ceviri"].items()}}
    kotu += ["aciklama_" + x for x, t in metinler(C).items() if t not in (eski.get(x), yeni.get(x))]
    if C["soru"] not in (Y["soru"], soru_govde(p["sorular"])):
        kotu.append("soru")
    if any(v["id"] not in [f["id"] for f in Y["film"]] + [d.get("film_no")] for v in C["film"]) and not d.get("film_deneme"):
        kotu.append("film")
    if kotu:
        dur(f"canli ilan yedekten farkli: {kotu}; once yeni yedek alinmali, hicbir sey yazilmadi")
    galeri_denetle([dict(rank=g["sira"], listing_image_id=g["id"], alt_text=g["alt"]) for g in C["gorsel"]], Y, d)


def galeri_denetle(R, Y, d):
    """Galeride yalniz yedekteki ya da bu aracin yukledigi gorsel var mi (cevabi gelmeyen son yukleme: sira + alt metinle taninir)."""
    bilinen, suren = {str(g["id"]) for g in Y["gorsel"]} | set(d.get("bizim") or {}), d.get("suren")
    yabanci = [x["rank"] for x in R if str(x["listing_image_id"]) not in bilinen]
    if yabanci and not (suren and yabanci == [suren["sira"]] and duz(R[suren["sira"] - 1].get("alt_text")) == suren["alt"]):
        dur(f"{yabanci}. siradaki gorsel yedekte yok, bu arac da yuklemedi; elle bakilmali")
    if [x.get("rank") for x in R] != list(range(1, len(R) + 1)):
        dur("gorsel sira numaralari ardisik degil")


def galeri_yaz(api, shop, H, Y, d, kayit):
    """Var olan siranin ustune yazar, eksik sirayi sona ekler, fazlayi sondan siler. Galeri basta bir kez okunur; her yazimdan sonra beklenen liste geri okunarak dogrulanir."""
    bizim, asil = d.setdefault("bizim", {}), {str(g["id"]): g["sha256"] for g in Y["gorsel"]}      # gorsel no -> dosya ozeti
    kimlik = lambda: [str(x["listing_image_id"]) for x in galeri_oku(api)]     # noqa: E731
    n, R = 0, galeri_oku(api)
    galeri_denetle(R, Y, d)
    A, alt = [str(x["listing_image_id"]) for x in R], [duz(x.get("alt_text")) for x in R]
    if d.get("suren"):                                    # denetimden gecti: cevabi gelmeyen yukleme bizim, icerigi kesin degil; ustune yeniden yazilir
        bizim.update({x: "belirsiz" for x in A if x not in {**asil, **bizim}})
        d.pop("suren")
        kayit(d, sart=True)
    for i, g in enumerate(H["galeri"]):
        if i < len(A) and bizim.get(A[i], asil.get(A[i])) == g["sha"] and alt[i] == g["alt"]:
            continue
        d["suren"] = dict(sira=i + 1, alt=g["alt"])       # cevap gelmezse sonraki kosu bu siradaki gorseli kendi yarim isi sayar
        kayit(d, sart=True)
        veri = {"rank": str(i + 1), "alt_text": g["alt"], **({"overwrite": "true"} if i < len(A) else {})}
        with g["yol"].open("rb") as f:
            y = str(int(api.post_file(f"/shops/{shop}/listings/{api.lid}/images", files={"image": (g["yol"].name, f, "image/jpeg")}, data=veri, tekrar=1)["listing_image_id"]))
        bizim[y] = g["sha"]
        d.pop("suren")
        kayit(d)
        A[i:i + 1], alt[i:i + 1] = [y], [g["alt"]]
        tekrar_oku(kimlik, lambda x: x == A, f"{i + 1}. gorsel")
        n += 1
        E.log(f"  gorsel {i + 1}/{len(H['galeri'])} {g['yol'].name}")
    kalan = A[:len(H["galeri"])]
    for iid in reversed(A[len(H["galeri"]):]):
        api.sil(f"/shops/{shop}/listings/{api.lid}/images/{iid}")
    if len(A) > len(kalan):
        tekrar_oku(kimlik, lambda x: x == kalan, "fazla gorsel silme")
    E.log(f"GORSEL: {n} yuklendi, {len(A) - len(kalan)} silindi")


def soru_yaz(api, shop, H):
    if soru_oku(api) != H["soru"]:
        api.icerik_yaz(api.post_json, f"/shops/{shop}/listings/{api.lid}/personalization{SORU_EK}", {"personalization_questions": H["soru"]})
        tekrar_oku(lambda: soru_oku(api), lambda s: s == H["soru"], "siparis kutulari")
        E.log("  siparis kutulari yazildi")


def metin_yaz(api, shop, Y, H):
    """updateListing taslagi yayina alir: state yazimdan hemen once okunur, yalniz yayindaki ilana yazilir. Cevirilerde baslik ve etiket yedekteki haliyle gider."""
    yol = f"/shops/{shop}/listings/{api.lid}"
    L = api.get(f"/listings/{api.lid}")
    if L.get("state") != "active":
        dur("ilan yayinda degil; metin yazilmaz")
    if duz(L.get("description")) != duz(H["metin"]["en"]):
        api.icerik_yaz(api.patch, yol, {"description": H["metin"]["en"]})
        E.log("  aciklama yazildi: en")
    for x, t in H["metin"].items():
        if x == "en" or duz(api.get(f"{yol}/translations/{x}").get("description")) == duz(t):
            continue
        c = Y["ceviri"][x]
        api.icerik_yaz(api.put, f"{yol}/translations/{x}", {"title": c["title"], "description": t, "tags": ",".join(c["tags"])})
        E.log(f"  aciklama yazildi: {x}")


FILM_ELLE = "gorsel, kutu ve metinler tamam; Etsy sayfasinda filme elle bakilmali"


def film_yaz(api, shop, Y, H, d, kayit):
    """SON adim. yeni: yedekteki (dosyasi dogrulanmis) film kaldirilir. eski: film yoksa yedekten BIR kez yuklenir; cevap gelmez ya da film gec gorunurse ikinci kez yuklenmez."""
    V, yol = film_oku(api), f"/shops/{shop}/listings/{api.lid}/videos"
    bizim = [f["id"] for f in Y["film"]] + [d.get("film_no")]
    if any(v["id"] not in bizim for v in V):
        dur(f"taninmayan film {[v['id'] for v in V]}; dokunulmadi ({FILM_ELLE})")
    if not V and d.get("film_sil"):                       # film_sil: kaldirmayi bu arac istedi (cevabi gelmemis olabilir); listede yoksa kalkmistir
        for x in ("film_no", "film_deneme"):
            d.pop(x, None)
    if not V and (d.get("film_no") or d.get("film_deneme")):
        dur(f"eski film daha once gonderildi ({d.get('film_no') or 'cevap gelmedi'}), listede gorunmuyor; yeniden yuklenmez, birkac dakika sonra yeniden denenmeli ya da film yedekteki dosyadan "
            f"elle eklenmeli ({FILM_ELLE})")
    if H["film"] is None:
        if V:
            d["film_sil"] = True
            kayit(d, sart=True)
        for v in V:
            api.sil(f"{yol}/{v['id']}")
            E.log(f"  film kaldirildi: {v['id']}")
        if V:
            tekrar_oku(lambda: film_oku(api), lambda x: not x, "film kaldirma")
        for x in ("film_no", "film_deneme", "film_sil"):
            d.pop(x, None)
        kayit(d)
        return
    if not V:
        d.pop("film_sil", None)
        d["film_deneme"] = True
        kayit(d, sart=True)
        api.film_izni = True
        try:
            with H["film"]["yol"].open("rb") as f:
                r = api.post_file(yol, files={"video": (H["film"]["yol"].name, f, "video/mp4")}, data={"name": H["film"]["yol"].name}, tekrar=1)
        except SystemExit as e:
            if re.search(r"-> 4\d\d: ", str(e)):          # Etsy istegi reddetti: film islenmedi, sonraki kosu yeniden dener (5xx / kopma: belirsiz, yeniden yuklenmez)
                d.pop("film_deneme")
                kayit(d)
            raise
        finally:
            api.film_izni = False
        d["film_no"] = int(r["video_id"])
        d.pop("film_deneme")
        kayit(d)
        E.log(f"  eski film yeniden yuklendi: {d['film_no']}")
    for _ in range(18):                                   # Etsy filmi isler; yayina girmesi dakikalar surebilir
        if [v["durum"] for v in film_oku(api)] == ["active"]:
            return
        time.sleep(10)
    E.log("::warning::film henuz islenmedi; birkac dakika sonra --mod kontrol --hedef eski")


def kota_kapisi(api):
    if api.remaining is None or int(api.remaining) < ISTEK + E.KOTA_SINIRI:
        dur(f"kalan kota {api.remaining} < {ISTEK + E.KOTA_SINIRI}")


def uygula(api, shop, Y, H, durum_yol, out, uzak=None):
    C, d = canli_oku(api, shop), oku_json(durum_yol)
    kayit = lambda x, sart=False: durum_kaydet(x, durum_yol, uzak, sart)     # noqa: E731
    kaydet(Path(out, "ONCE.json"), C)
    ilan_mi(C, api.lid)
    on_kosul(C, Y, d, api.lid)
    yasak_denetle(shop, api.lid, H)
    kota_kapisi(api)
    api.yaz_izni = True
    try:
        soru_yaz(api, shop, H)
        metin_yaz(api, shop, Y, H)
        galeri_yaz(api, shop, H, Y, d, kayit)
        film_yaz(api, shop, Y, H, d, kayit)
    except (SystemExit, Exception):
        try:
            kaydet(Path(out, "YARIM.json"), canli_oku(api, shop))
        except (SystemExit, Exception) as e:
            E.log(f"::warning::yarim hal okunamadi: {e}")
        raise
    finally:
        api.yaz_izni = False
    return kontrol(api, shop, Y, H, d, out, tur=6)


def yasak_denetle(shop, lid, H):
    """Yalniz yeni metin: yasak soz, uzun tire ve 9 dilde beyan cumlesi ILK yazimdan once denenir (yarida durmasin)."""
    if H["ad"] != "yeni":
        return
    k = f"/shops/{shop}/listings/{lid}"
    for yol, m, veri in [(k + "/images", "POST", {"alt_text": " ".join(g["alt"] for g in H["galeri"])}), (k + "/personalization", "POST", {"question_text": json.dumps(H["soru"])}),
                         *[(k if x == "en" else f"{k}/translations/{x}", "PATCH" if x == "en" else "PUT", {"description": t}) for x, t in H["metin"].items()]]:
        if E.metin_yasak_kapisi(m, yol, data=veri, mod="ENGEL") or re.search("[\u2013\u2014]", next(iter(veri.values()))):
            dur(f"yeni metinde yasak ifade ya da uzun tire: {yol}")
        with E.artwork_kabul():
            E.ai_beyan_kapisi(m, yol, veri)
        E.ru_yazim_kapisi(m, yol, veri)


def okuma_disi(e):
    """Toplu / tek istekli okumanin bicimiyle ilgisiz durma: Etsy ya da token hatasi, kota. Yeniden okunmaz."""
    return isinstance(e, SystemExit) and (not str(e).startswith("DUR") or "kota" in str(e))


def kontrol(api, shop, Y, H, d, out, tur=1):
    """tur > 1: yazimdan sonra. Film ve kutular kendi ucundan, kalani az istekle okunur; son denemede her parca kendi ucundan (son soz onun)."""
    for i in range(tur):
        try:
            C = canli_oku(api if i == tur - 1 else TO.tek(api, api.lid, haric=("videos", "personalization")), shop)
        except (SystemExit, Exception) as e:
            if i == tur - 1 or okuma_disi(e):
                raise
            E.log(f"  az istekli okuma: {str(e)[:160]}; yeniden okunuyor")
            time.sleep(BEKLE_SN)
            continue
        ilan_mi(C, api.lid)
        k = farklar(C, Y, H, d)
        if not k or i == tur - 1:
            break
        time.sleep(BEKLE_SN)
    kaydet(Path(out, "KONTROL.json"), dict(sonuc="FAIL" if k else "PASS", hedef=H["ad"], kotu=k, canli=C, kalan_kota=api.remaining))
    E.log(f"KONTROL {api.lid} ({H['ad']}): {'FAIL ' + str(k) if k else 'PASS'} | gorsel {len(C['gorsel'])} | film {len(C['film'])} | kota {api.remaining}")
    return 1 if k else 0


def prova(api, shop, Y, H, d, out):
    """SALT OKUMA: yazimin on kosullari simdi tutuyor mu ve neler degisecek (hicbir istek gonderilmez)."""
    C = canli_oku(api, shop)
    ilan_mi(C, api.lid)
    on_kosul(C, Y, d, api.lid)
    yasak_denetle(shop, api.lid, H)
    kota_kapisi(api)
    k = farklar(C, Y, H, d)
    beklenen = {"soru", "gorsel", "gorsel_kimlik", "gorsel_boy", "film", *("aciklama_" + x for x in H["metin"])}
    kaydet(Path(out, "PROVA.json"), dict(degisecek=k, beklenmeyen=sorted(set(k) - beklenen), adet=C["adet"], kalan_kota=api.remaining))
    E.log(f"PROVA {api.lid} ({H['ad']}): degisecek {k} | beklenmeyen {sorted(set(k) - beklenen)} | adet {C['adet']} | kota {api.remaining}")
    return 1 if set(k) - beklenen else 0


# ---------------------------------------------------------------- yedek
def yedek(api, shop, out):
    C = canli_oku(api, shop)
    ilan_mi(C, api.lid)
    k = Path(out, "YEDEK")
    k.mkdir(parents=True, exist_ok=True)
    for x, ad in [(g, f"{g['sira']:02d}_{g['id']}.jpg") for g in C["gorsel"]] + [(v, f"film_{v['id']}.mp4") for v in C["film"]]:
        b = indir(x["adres"])
        x["dosya"], x["sha256"] = ad, sha(b)
        (k / ad).write_bytes(b)
    kaydet(k / "ILAN.json", C)
    kaydet(Path(out, "OZET.json"), dict(ilan_sha256=sha((k / "ILAN.json").read_bytes()), gorsel=len(C["gorsel"]), film=len(C["film"]), dosya=len(C["dosya"]), adet=C["adet"],
                                        ceviri=sorted(C["ceviri"]), kota=api.remaining))
    E.log(f"YEDEK {api.lid}: {C['alan']['state']} | gorsel {len(C['gorsel'])} | film {len(C['film'])} | dosya {len(C['dosya'])} | adet {C['adet']} | ceviri {sorted(C['ceviri'])} | kota {api.remaining}")
    return 0


def yedek_oku(lid, klasor):
    p, h = Path(klasor, "ILAN.json"), PLAN["ilanlar"][lid].get("yedek_sha256")
    if not h or not p.is_file() or sha(p.read_bytes()) != h:
        dur("yedek yok ya da planda sabitlenen yedek degil")
    Y = json.loads(p.read_text(encoding="utf-8"))
    ilan_mi(Y, lid)
    return Y


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--mod", required=True, choices=("yedek", "prova", "yaz", "geri", "kontrol"))
    ap.add_argument("--ilan", required=True)
    ap.add_argument("--hedef", choices=("yeni", "eski"), default="yeni")
    ap.add_argument("--confirm", default="")
    ap.add_argument("--medya", default="_medya")
    ap.add_argument("--yedek", default="_yedek")
    ap.add_argument("--durum", default="_work/DURUM.json")
    ap.add_argument("--durum-uzak", default="")
    ap.add_argument("--out", default="_out")
    a = ap.parse_args(argv)
    if a.ilan not in PLAN["ilanlar"]:
        dur(f"{a.ilan} planda yok (Serdar'in onayladigi ilan degil)")
    if a.mod in ONAY and a.confirm != ONAY[a.mod]:
        dur(f"--confirm {ONAY[a.mod]} gerekli")
    shop = os.environ["ETSY_SHOP_ID"]
    if a.mod != "yedek":
        Y = yedek_oku(a.ilan, a.yedek)
        eski = a.mod == "geri" or (a.mod == "kontrol" and a.hedef == "eski")
        H = hedef_eski(Y, a.yedek) if eski else hedef_yeni(Y, a.ilan, a.medya, a.yedek)
    store = E.TokenStore(os.environ["TOKEN_FILE"], os.environ.get("ETSY_API_KEY", ""), os.environ.get("ETSY_SHARED_SECRET", ""))
    if store.needs_refresh():
        store.refresh()
    api = Istemci(store)
    api.lid = a.ilan
    if a.mod == "yedek":
        return yedek(api, shop, a.out)
    if a.mod == "prova":
        return prova(api, shop, Y, H, oku_json(a.durum), a.out)
    if a.mod == "kontrol":
        return kontrol(api, shop, Y, H, oku_json(a.durum), a.out)
    return uygula(api, shop, Y, H, a.durum, a.out, a.durum_uzak)


if __name__ == "__main__":
    sys.exit(main())
