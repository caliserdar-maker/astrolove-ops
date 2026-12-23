#!/usr/bin/env python3
"""ANINDA INDIRILEN dijital urun ilani: yalniz TASLAK (Serdar 23 Ara 2026 18:11 "uygun": Ayni Ay Seti taslak konsun; yayin ayrica sorulacak).
Icerik dijital_<urun>.json'dadir (urun basina bir dosya). Bu betikte YAYIN YOLU YOKTUR; taslaga updateListing gonderilmez (yayina alir), hicbir sey silinmez.

  --mod oku     : SALT OKUMA. Bolumler, kategori agaci ve ozellikleri, aciklamadaki linkler, ayni baslikli ilan, bir dijital ilanin dosya kaydi -> OKUMA.json.
  --mod taslak  : --confirm DIJITAL_ILAN_TASLAK. Taslagi acar ya da yarim taslagi tamamlar: gorseller, indirilecek dosyalar, ozellikler, varsa film; sonra geri okur.
  --mod kontrol : SALT OKUMA. Taslagin her alani plandakiyle karsilastirilir -> KONTROL.json.
SIPARISE OZEL urun (planda "sorular" var; iki telefon, Serdar 23 Ara 2026 19:17 "ok", 7.99 USD yalniz taslak): dosya siparisten sonra hazirlanir, ilanda
dosya YOKTUR (canli 78 kisisel dijital ilan gibi), when_made = made_to_order ve en fazla 5 kisisellestirme sorusu yazilir. Sorusuz planda davranis degismez.
Yeni urun: dijital_<urun>.json + URUNLER + dijital-ilan.yml'deki secenek. Film planda sonradan eklenebilir: taslak yeniden kosulunca yalniz film yuklenir.
Ortam: ETSY_API_KEY, ETSY_SHARED_SECRET, ETSY_SHOP_ID, TOKEN_FILE."""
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
import set_ilan_ac as S  # noqa: E402  (film adimi)

E = A.E
CONFIRM = "DIJITAL_ILAN_TASLAK"
URUNLER = ("ayniay", "ikitelefon", "bulusma", "baris", "venusmars")
PLAN_KOK = Path(__file__).resolve().parent
ISTEK, OKU_TUR = 120, 6
KISISEL = "personalization?supports_multiple_personalization_questions=true"
AZAMI_DOSYA, AZAMI_BOY = 5, 20 * 1024 * 1024          # Etsy: ilan basina 5 dosya, dosya basina 20 MB
SABIT = dict(who_made="i_did", is_supply=False, should_auto_renew=True)          # when_made plandan (yil araligi yilbasinda degisir)
GORSEL_BOY = (2000, 2000)
KESIN_RET = r"HATA: (POST \S+ -> (400|401|403|404|413|422):|429 kota)"          # istek islenmedi; 408 / 409 / 5xx belirsiz
MIME = {".pdf": "application/pdf", ".zip": "application/zip"}


class Istemci(A.Istemci):
    """Yazma izin listesi: taslak acma (yalniz izin aniyken); acilan taslaga gorsel, dosya, film ve ozellik. Guncelleme ve silme yok."""
    @property
    def yayin_izni(self):
        return False

    def _izin(self, yontem, yol, veri=None):
        m, l = str(yontem).upper(), str(self.lid or "")
        if m == "GET":
            return
        ok = self.ac_izni and m == "POST" and re.fullmatch(r"/shops/\d+/listings", yol)
        if l:
            ok = ok or (m == "POST" and re.fullmatch(rf"/shops/\d+/listings/{l}/(images|files|videos)", yol)) \
                or (m == "PUT" and re.fullmatch(rf"/shops/\d+/listings/{l}/properties/\d+", yol)) \
                or (m == "POST" and bool(A.PLAN.get("sorular")) and re.fullmatch(rf"/shops/\d+/listings/{l}/{re.escape(KISISEL)}", yol))
        if not ok:
            raise SystemExit(f"YASAK yazma: {m} {yol}")


def jpg_boy(b):
    """JPEG basligindan (en, boy); JPEG degilse None."""
    if b[:2] != b"\xff\xd8":
        return None
    i = 2
    while i + 9 <= len(b) and b[i] == 0xFF:
        if 0xC0 <= b[i + 1] <= 0xCF and b[i + 1] not in (0xC4, 0xC8, 0xCC):
            return int.from_bytes(b[i + 7:i + 9], "big"), int.from_bytes(b[i + 5:i + 7], "big")
        i += 2 + int.from_bytes(b[i + 2:i + 4], "big")
    return None


def ayarlar():
    return dict(SABIT, when_made=A.PLAN["when_made"])


def sorular_gecerli(q):
    """Etsy sinirlari (dijital77.kisisel_sorular, oas 3.0.0): en fazla 5 soru, soru <= 45, secenek <= 20 karakter, dropdown'da instructions yok; metin sorusunda azami karakter zorunlu."""
    def tek(x):
        ort = {"question_type", "question_text", "required"}
        if x.get("required") is not True or not 0 < len(x.get("question_text") or "") <= 45:
            return False
        if x.get("question_type") == "dropdown":
            o = [y.get("label") for y in x.get("options") or [] if set(y) == {"label"}]
            return set(x) == ort | {"options"} and 2 <= len(o) == len(x["options"]) == len(set(o)) <= 30 and all(isinstance(y, str) and 0 < len(y) <= 20 for y in o)
        return x.get("question_type") == "text_input" and set(x) == ort | {"max_allowed_characters", "instructions"} \
            and type(x["max_allowed_characters"]) is int and x["max_allowed_characters"] > 0 and 0 < len(x["instructions"]) <= 120
    return 1 <= len(q) <= 5 and all(map(tek, q)) and len({x["question_text"] for x in q}) == len(q)


def plan_kur(urun):
    """Planin kendisi denetlenir; Etsy sinirlari ve eksik alan ilk istekten once yakalanir."""
    P = json.loads(Path(PLAN_KOK, f"dijital_{urun}.json").read_text(encoding="utf-8"))
    P.setdefault("kullanilmaz", [])
    P["aciklama_yayin"] = P["aciklama"]
    ads = [f["dosya"] for f in P["dosyalar"]]
    ozel = "sorular" in P                                     # siparise ozel: soru var, dosya yok, made_to_order
    kotu = [ad for ad, ok in {
        "baslik": 0 < len(P["baslik"]) <= 140, "etiket": len(set(P["etiketler"])) == len(P["etiketler"]) == 13 and all(0 < len(t) <= 20 for t in P["etiketler"]),
        "fiyat": isinstance(P["fiyat"], (int, float)) and .2 <= P["fiyat"] <= 100, "gorsel": 1 <= len(P["gorseller"]) <= 20,
        "alt metin": all(0 < len(g["alt"]) <= 250 for g in P["gorseller"]) and len({g["alt"] for g in P["gorseller"]}) == len(P["gorseller"]),
        "dosya": (not ads if ozel else 1 <= len(ads) <= AZAMI_DOSYA) and len(set(ads)) == len(ads) and all(re.fullmatch(r"[A-Za-z0-9_-]{1,60}\.(pdf|zip)", a) for a in ads),
        "when_made": P.get("when_made") == "made_to_order" if ozel else bool(re.fullmatch(r"20\d0_20\d\d", str(P.get("when_made")))),
        "soru": not ozel or sorular_gecerli(P["sorular"]), "beyan": E.beyan_var(P["aciklama"], "en")}.items() if not ok]
    if kotu:
        A.dur(f"plan hatali: {kotu}")
    A.PLAN = P
    return P


def dosyalar(klasor):
    """Indirilecek dosyalar: hepsi ilk yazimdan ONCE ozetle dogrulanir."""
    out = []
    for f in A.PLAN["dosyalar"]:
        p = Path(klasor, f["dosya"])
        if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest() != f["sha256"]:
            A.dur(f"dosya yok ya da onaylanandan farkli: {f['dosya']}")
        if not 0 < p.stat().st_size <= AZAMI_BOY:
            A.dur(f"dosya boyu sinir disinda: {f['dosya']} {p.stat().st_size}")
        out.append(p)
    return out


def film_dosyasi(klasor):
    f = A.PLAN.get("film")
    if not f:
        return None
    p = Path(klasor, f["dosya"])
    if not p.is_file() or hashlib.sha256(p.read_bytes()).hexdigest() != f["sha256"]:
        A.dur(f"film yok ya da onaylanandan farkli: {f['dosya']}")
    return p


# ---------------------------------------------------------------- okuma
def canli_dosyalar(api, shop, lid, yuklenen=0):
    """[(ad, bayt)] sirayla; yanit bicimi beklenmedikse ya da daha once yuklenen dosya varken liste bulunamazsa DUR."""
    j = api.get(f"/shops/{shop}/listings/{lid}/files", ok404=True)
    if j is None:
        if yuklenen:
            A.dur(f"{lid} dosya listesi yok (404) ama {yuklenen} dosya yuklenmisti; elle bakilmali")
        return []
    r = j.get("results")
    if not isinstance(r, list) or j.get("count") != len(r) or any(not x.get("filename") or type(x.get("size_bytes")) is not int or type(x.get("rank")) is not int for x in r) or len({x["rank"] for x in r}) != len(r):
        A.dur(f"{lid} dosya listesi beklenen bicimde degil: {str(j)[:200]}")
    return [(x["filename"], x["size_bytes"]) for x in sorted(r, key=lambda x: x["rank"])]


def ozellik_oku(api, shop, lid):
    """{ozellik kimligi: secili degerler}; suzme yok (Primary color dahil)."""
    r = (api.get(f"/shops/{shop}/listings/{lid}/properties") or {}).get("results")
    if not isinstance(r, list):
        A.dur(f"{lid} ozellik yaniti beklenen bicimde degil")
    return {int(p["property_id"]): sorted(map(int, p["value_ids"])) for p in r if p.get("value_ids")}


def soru_oku(api, lid, bos_olur=False):
    """Canli sorular; yanit bicimi beklenmedikse DUR (bos liste ile bicim hatasi karismasin). 404 = soru yok. bos_olur (yazimdan once): icinde hic dolu deger olmayan yanit da soru yok sayilir."""
    j = api.get(f"/listings/{lid}/personalization", ok404=True)
    if j is None or (bos_olur and not any(j.values())):
        return []
    if not isinstance(j.get("personalization_questions"), list):
        A.dur(f"{lid} soru yaniti beklenen bicimde degil: {str(j)[:200]}")
    return j["personalization_questions"]


def taslak_mi(api, lid):
    """Yazimdan once ve her dosyadan sonra: ilan yayina gectiyse gurultulu DUR (betik geri almaz)."""
    L = api.get(f"/listings/{lid}", params={"includes": "images"}) or {}
    if L.get("state") != "draft":
        E.log(f"::error::{lid} TASLAK DEGIL ({L.get('state')}): Serdar'a hemen haber ver")
        A.dur(f"{lid} taslak degil: {L.get('state')}")
    return L


def linkler(api):
    out = []
    for l in re.findall(r"https://www\.etsy\.com/listing/(\d+)", A.PLAN["aciklama"]):
        x = api.get(f"/listings/{l}", ok404=True) or {}
        out.append((l, x.get("state"), A.duz(x.get("title"))))
        E.log(f"  link {out[-1]}")
    if not out or any(s != "active" for _, s, _ in out):
        A.dur(f"aciklamadaki link yayinda degil: {out}")
    return out


def bolumler(api, shop):
    return {A.duz(x["title"]): int(x["shop_section_id"]) for x in (api.get(f"/shops/{shop}/sections") or {}).get("results") or []}


def hedef(api, shop):
    """Planin adla yazilan magaza ayarlari -> canli kimlikler; ad canlida yoksa DUR."""
    P, b = A.PLAN, bolumler(api, shop)
    if P["bolum"] not in b:
        A.dur(f"magaza bolumu yok: {P['bolum']}; canli {sorted(b)}")
    kat = {A.duz(p.get("name")): p for p in (api.get(f"/seller-taxonomy/nodes/{P['kategori']}/properties") or {}).get("results") or []}
    oz = {}
    for a, deger in P["ozellikler"].items():
        v = {A.duz(x["name"]): int(x["value_id"]) for x in (kat.get(a) or {}).get("possible_values") or []}
        if not deger or any(d not in v for d in deger):
            A.dur(f"kategori ozelligi {a} / {deger} yok; canli {sorted(v)[:30]}")
        oz[a] = dict(property_id=int(kat[a]["property_id"]), value_ids=[v[d] for d in deger], values=list(deger))
    return dict(bolum=b[P["bolum"]], ozellik=oz)


def agac(j, yol=()):
    for n in j or []:
        y = (*yol, A.duz(n.get("name")))
        yield int(n["id"]), " > ".join(y)
        yield from agac(n.get("children"), y)


def ornek_oku(api, shop, son, out):
    """Dosyasi olan, anlik indirilen bir ilan (hangi durumda olursa olsun): alan bicimleri ve dosya listesi (rank tabani, size_bytes) buradan olculur."""
    adaylar, son["dijital_ilan"] = [str(A.PLAN["okuma_ornegi"])] if A.PLAN.get("okuma_ornegi") else [], {}
    for st in A.DURUMLAR:                                         # durum basina en cok 8 aday: siparise ozel dijitallerin dosyasi yoktur
        j = api.get(f"/shops/{shop}/listings", params={"state": st, "limit": 100, "offset": 0}) or {}
        d = [x for x in j.get("results") or [] if (x.get("listing_type") or x.get("type")) == "download"]
        son["dijital_ilan"][st] = len(d)
        adaylar += [str(x["listing_id"]) for x in sorted(d, key=lambda x: x.get("when_made") == "made_to_order")[:8]]
    son["ornek_dosya"] = None
    for r in adaylar:
        D = api.get(f"/shops/{shop}/listings/{r}/files", ok404=True)
        if not (D or {}).get("results"):
            if "ornek" in son:
                continue
        L = api.get(f"/listings/{r}", params={"includes": "images"})
        son["ornek"] = {k: L.get(k) for k in ("listing_id", *SABIT, "when_made", "state", "listing_type", "taxonomy_id", "shop_section_id", "price", "quantity", "return_policy_id", "shipping_profile_id", "readiness_state_id",
                                              "is_customizable", "materials", "production_partners", "processing_min", "file_data", "title")}
        son["ornek_dosya"] = D if (D or {}).get("results") else None
        son.setdefault("dosyasiz_yanit", D)
        A.kaydet(out, "OKUMA.json", son)                      # bicim beklenmedikse de ham yanit elde kalir
        son["ornek_video"] = api.get(f"/listings/{r}/videos", ok404=True)
        son["ornek_ozellik"] = api.get(f"/shops/{shop}/listings/{r}/properties")
        if not son["ornek_dosya"]:
            E.log(f"ORNEK (dosyasiz) {r}: {son['ornek']} | dosya yaniti {D} | video {str(son['ornek_video'])[:120]} | ozellik {str(son['ornek_ozellik'])[:200]}")
            continue
        E.log(f"ORNEK {r}: {son['ornek']['listing_type']} | when_made {son['ornek']['when_made']} | dosya {[(x.get('rank'), x.get('size_bytes')) for x in D['results']]} | {canli_dosyalar(api, shop, r)}")
        return


def ozel_ornek_oku(api, shop, son, out):
    """Siparise ozel urun: canli bir kisisel dijital ilan (planda okuma_ornegi). Dosyasiz ilanin dosya yaniti, sorular ve ayarlar buradan olculur."""
    r = str(A.PLAN["okuma_ornegi"])
    son["ornek"] = {k: v for k, v in (api.get(f"/listings/{r}", params={"includes": "images"}) or {}).items() if k not in ("images", "description")}
    son["ornek_dosya"] = api.get(f"/shops/{shop}/listings/{r}/files", ok404=True)
    son["ornek_soru"] = api.get(f"/listings/{r}/personalization", ok404=True)
    A.kaydet(out, "OKUMA.json", son)                          # bicim beklenmedikse de ham yanit elde kalir
    son["ornek_video"] = api.get(f"/listings/{r}/videos", ok404=True)
    son["ornek_ozellik"] = api.get(f"/shops/{shop}/listings/{r}/properties")
    son["sorusuz_ornek"] = api.get(f"/listings/{A.PLAN['sorusuz_ornek']}/personalization", ok404=True)          # yazimdan onceki okumanin gorecegi yanit
    A.kaydet(out, "OKUMA.json", son)
    o, q = son["ornek"], A.soru_ozeti(soru_oku(api, r))
    E.log(f"ORNEK {r}: {o.get('state')} {o.get('listing_type')} | {({a: o.get(a) for a in (*SABIT, 'when_made', 'taxonomy_id', 'shop_section_id')})} | dosya {canli_dosyalar(api, shop, r)} | soru {[x[:4] for x in q]}")
    if canli_dosyalar(api, shop, r) or o.get("state") != "active" or o.get("listing_type") != "download" or o.get("when_made") != "made_to_order" or son["ornek_soru"] is None or not q:
        A.dur(f"okuma_ornegi {r} yayinda, sorulu, dosyasiz, siparise ozel bir dijital ilan degil: olcum gecersiz")


def oku(api, shop, out):
    """Olcum: yazan kodun kullandigi her okuma ucu gercek Etsy'de bir kez okunur (CLAUDE.md, Etsy okuma yolu olcumu)."""
    P, son = A.PLAN, {}
    son["bolumler"] = bolumler(api, shop)
    tum = list(agac((api.get("/seller-taxonomy/nodes") or {}).get("results")))
    son["kategori"] = dict(tum).get(P["kategori"])
    son["agac"] = [x for x in tum if x[1].startswith(("Art & Collectibles > Prints", "Paper & Party Supplies", "Toys & Games > Games"))]          # butun agac yazilmaz ("Ring Bearer ..." sir taramasina takilir)
    son["ozellikler"] = {A.duz(p.get("name")): dict(id=p.get("property_id"), coklu=p.get("is_multivalued"), olcek=[s.get("display_name") for s in p.get("scales") or []],
                         degerler=[A.duz(v.get("name")) for v in p.get("possible_values") or []]) for p in (api.get(f"/seller-taxonomy/nodes/{P['kategori']}/properties") or {}).get("results") or []}
    son["bilinen_bolum"] = P["bolum"] in son["bolumler"]
    A.kaydet(out, "OKUMA.json", son)                          # sonraki kapilar DUR verse de olcum elde kalir
    ozel = bool(P.get("sorular"))
    (ozel_ornek_oku if ozel else ornek_oku)(api, shop, son, out)
    son["kalan_kota"] = api.remaining
    A.kaydet(out, "OKUMA.json", son)
    E.log(f"OKUMA | bolum {len(son['bolumler'])}: {sorted(son['bolumler'])} | kategori {son['kategori']} | ozellik {list(son['ozellikler'])} | kota {api.remaining}")
    if not ozel and not son["ornek_dosya"]:
        E.log(f"::warning::dosyali anlik indirilen ilan yok: dosya listesi bicimi ilk taslakta olculecek (beklenmeyen bicimde DUR); dijital ilan sayisi (ilk 100'de) {son['dijital_ilan']}")
    son["linkler"], son["ayni"] = linkler(api), A.ayni_baslik(api, shop, P["baslik"])
    A.kaydet(out, "OKUMA.json", son)
    E.log(f"link {son['linkler']} | ayni baslikli {son['ayni'] or 'yok'}")
    if P.get("gecici") or not P["ozellikler"]:
        E.log("PLAN GECICI: bolum ve ozellikler bu okumadan secilecek; taslak acilamaz")
        return True
    h = hedef(api, shop)
    E.log(f"HEDEF PASS: {h}")
    return True


# ---------------------------------------------------------------- kontrol
def kontrol(api, shop, lid, h, yuklenen=0):
    P = A.PLAN
    L = api.get(f"/listings/{lid}", params={"includes": "images"})
    R, D, V, oz = A.gorseller(L), canli_dosyalar(api, shop, lid, yuklenen), S.filmler(api, lid), ozellik_oku(api, shop, lid)
    k = dict(ilan=str(L.get("listing_id")) == str(lid), durum=L.get("state") == "draft", baslik=A.duz(L.get("title")) == P["baslik"], aciklama=A.duz(L.get("description")) == A.duz(P["aciklama"]),
             etiket=[A.duz(t) for t in L.get("tags") or []] == P["etiketler"], fiyat=bool(L.get("price")) and A.fiyat(L["price"]) == P["fiyat"], para=(L.get("price") or {}).get("currency_code") == "USD",
             adet=L.get("quantity") == P["adet"], kategori=L.get("taxonomy_id") == P["kategori"], bolum=L.get("shop_section_id") == h["bolum"],
             tur=(L.get("listing_type") or L.get("type")) == "download", ortak_yok=not L.get("production_partners"), malzeme_yok=not L.get("materials"),
             gorsel_sira_alt=[(x.get("rank"), A.duz(x.get("alt_text"))) for x in R] == [(i + 1, g["alt"]) for i, g in enumerate(P["gorseller"])],
             gorsel_boy=bool(R) and all((x.get("full_width"), x.get("full_height")) == GORSEL_BOY for x in R),
             dosya=D == [(f["dosya"], f["bayt"]) for f in P["dosyalar"]], film=len(V) == (1 if P.get("film") else 0),
             ozellik=oz == {x["property_id"]: sorted(x["value_ids"]) for x in h["ozellik"].values()})
    k.update({"ayar_" + a: L.get(a) == v for a, v in ayarlar().items()})
    q = A.soru_ozeti(soru_oku(api, lid)) if P.get("sorular") else []
    if P.get("sorular"):
        k["soru"] = q == A.soru_ozeti(P["sorular"])
    return k, dict(sorular=q, listing_id=str(lid), state=L.get("state"), dosyalar=D, ozellikler=oz, gorsel=len(R), film=len(V), ham={a: L.get(a) for a in (*ayarlar(), "price", "quantity", "taxonomy_id", "shop_section_id", "tags", "return_policy_id")},
                   resimler=[dict(sira=x.get("rank"), adres=x.get("url_fullxfull"), alt=A.duz(x.get("alt_text"))) for x in R])


def kontrol_yaz(api, shop, lid, h, out, tur=6, yuklenen=0):
    for i in range(tur):
        k, canli = kontrol(api, shop, lid, h, yuklenen)
        kotu = [a for a, v in k.items() if not v]
        if not kotu:
            break
        if i < tur - 1:
            time.sleep(A.BEKLE_SN)
    if canli["state"] != "draft":
        E.log(f"::error::{lid} TASLAK DEGIL ({canli['state']}): Serdar'a hemen haber ver")
    A.kaydet(out, "KONTROL.json", dict(sonuc="FAIL" if kotu else "PASS", kotu=kotu, canli=canli, kalan_kota=api.remaining))
    E.log(f"KONTROL {lid}: {'FAIL ' + str(kotu) if kotu else 'PASS'} | {len(k)} alan | gorsel {canli['gorsel']} | dosya {len(canli['dosyalar'])} | film {canli['film']} | kota {api.remaining}")
    return not kotu


# ---------------------------------------------------------------- yazim
def govde(h):
    P = A.PLAN
    b = dict(quantity=P["adet"], title=P["baslik"], description=P["aciklama"], price=P["fiyat"], type="download", taxonomy_id=P["kategori"], shop_section_id=h["bolum"],
             tags=",".join(P["etiketler"]), **ayarlar())
    return {k: ("true" if v else "false") if isinstance(v, bool) else v for k, v in b.items()}


def taslak(api, shop, h, medya, durum_yol, out):
    P = A.PLAN
    if P.get("gecici") or not P["ozellikler"]:
        A.dur("plan gecici ya da ozellikleri bos: bolum ve ozellikler once oku ciktisindan secilir")
    yol, ek, film = A.gorsel_dosyalari(medya), dosyalar(medya), film_dosyasi(medya)
    if [p.stat().st_size for p in ek] != [f["bayt"] for f in P["dosyalar"]]:
        A.dur("plandaki dosya boylari dosyalarla ayni degil")
    if any(jpg_boy(p.read_bytes()) != GORSEL_BOY for p in yol):
        A.dur(f"gorsellerin hepsi {GORSEL_BOY} JPEG olmali")
    if E.metin_yasak_kapisi("POST", f"/shops/{shop}/listings", data=dict(title=P["baslik"], description=P["aciklama"], tags=",".join(P["etiketler"]), alt_text=" ".join(g["alt"] for g in P["gorseller"]), question_text=P.get("sorular", [])), mod="ENGEL"):
        A.dur("ilan metninde yasak ya da baglamli ifade var")
    if api.remaining is None or int(api.remaining) < ISTEK + E.KOTA_SINIRI:
        A.dur(f"kalan kota {api.remaining} < {ISTEK + E.KOTA_SINIRI}")
    d = A.durum_oku(durum_yol)
    lid, ayni = d.get("listing_id"), A.ayni_baslik(api, shop, P["baslik"])
    if (lid and ayni != [(lid, "draft")]) or (not lid and ayni):
        A.dur(f"ayni baslikli ilan: {ayni}, durum dosyasi: {lid}; ikinci ilan acilmaz")
    if not lid:
        if d.get("ac_deneme"):
            A.dur("daha once taslak acma istegi gonderilmis ama ilan no yazilamamis; Etsy'de elle bakilmali, ikinci taslak acilmaz")
        A.durum_yaz(durum_yol, dict(ac_deneme=P["baslik"]))                                  # istekten ONCE: cevap kaybolsa da ikinci taslak acilmaz
        api.ac_izni = True
        try:
            r = api._call("POST", f"/shops/{shop}/listings", data=govde(h), tek=True)          # tek gonderim
        except SystemExit as e:
            if re.match(KESIN_RET, str(e.code)):                 # kesin ret: taslak yok
                A.durum_yaz(durum_yol, {})
            raise
        finally:
            api.ac_izni = False
        lid = str(r["listing_id"])
        d = dict(listing_id=lid)
        A.durum_yaz(durum_yol, d)
        E.log(f"TASLAK ACILDI: {lid}")
        if r.get("state") != "draft":
            E.log(f"::error::{lid} TASLAK DEGIL ({r.get('state')}): Serdar'a hemen haber ver")
            A.dur(f"yeni ilan taslak degil: {r.get('state')}")
    api.lid = lid
    ng, nd = d.get("gorsel", 0), d.get("dosya", 0)             # yuklendigi bilinenler; liste gec gorunurse beklenir, yeniden yuklenmez
    bg, bd = max(ng, d.get("gorsel_deneme", 0)), max(nd, d.get("dosya_deneme", 0))          # cevabi gelmemis yukleme islenmis olabilir: listede gorunmesi beklenir
    for i in range(OKU_TUR):
        L = taslak_mi(api, lid)
        R, D = A.gorseller(L), canli_dosyalar(api, shop, lid, nd)
        if len(R) >= bg and len(D) >= bd:
            break
        if i == OKU_TUR - 1 and len(R) >= ng and len(D) >= nd:
            E.log(f"  cevabi gelmemis yukleme {OKU_TUR} okumada da gorunmedi, yeniden gonderilir: gorsel {len(R)} / {bg}, dosya {len(D)} / {bd}")
            break
        if i == OKU_TUR - 1:
            A.dur(f"{lid} yuklenen gorsel / dosya gorunmuyor: {len(R)} / {ng}, {len(D)} / {nd}; elle bakilmali")
        time.sleep(A.BEKLE_SN)
    if any(type(x.get("rank")) is not int for x in R) or [A.duz(x.get("alt_text")) for x in R] != [g["alt"] for g in P["gorseller"][:len(R)]]:
        A.dur(f"{lid} gorselleri beklenen sirada degil ({len(R)}); elle bakilmali")
    if D != [(f["dosya"], f["bayt"]) for f in P["dosyalar"][:len(D)]]:
        A.dur(f"{lid} dosyalari beklenen sirada degil: {D}; elle bakilmali")
    for i in range(len(R), len(yol)):
        d = dict(d, gorsel_deneme=i + 1)
        A.durum_yaz(durum_yol, d)
        with yol[i].open("rb") as f:
            api.post_file(f"/shops/{shop}/listings/{lid}/images", files={"image": (yol[i].name, f, "image/jpeg")}, data={"rank": str(i + 1), "alt_text": P["gorseller"][i]["alt"]}, tekrar=1)
        d = dict(d, gorsel=i + 1)
        A.durum_yaz(durum_yol, d)
        E.log(f"  gorsel {i + 1}/{len(yol)} {yol[i].name}")
    for i in range(len(D), len(ek)):
        d = dict(d, dosya_deneme=i + 1)
        A.durum_yaz(durum_yol, d)
        with ek[i].open("rb") as f:
            api.post_file(f"/shops/{shop}/listings/{lid}/files", files={"file": (ek[i].name, f, MIME[ek[i].suffix])}, data={"name": ek[i].name, "rank": str(i + 1)}, tekrar=1)
        d = dict(d, dosya=i + 1)
        A.durum_yaz(durum_yol, d)
        E.log(f"  dosya {i + 1}/{len(ek)} {ek[i].name}")
        taslak_mi(api, lid)                                      # her dosyadan sonra ilan hala taslak mi
    q = A.soru_ozeti(soru_oku(api, lid, bos_olur=True)) if P.get("sorular") else []
    if q and q != A.soru_ozeti(P["sorular"]):
        A.dur(f"{lid} uzerinde plandan farkli sorular var, ustune yazilmaz; elle bakilmali: {q}")
    if P.get("sorular") and not q:
        api.post_json(f"/shops/{shop}/listings/{lid}/{KISISEL}", {"personalization_questions": P["sorular"]})
        E.log(f"  {len(P['sorular'])} soru yazildi")
        taslak_mi(api, lid)
    oz = ozellik_oku(api, shop, lid)
    for x in h["ozellik"].values():
        if oz.get(x["property_id"]) != sorted(x["value_ids"]):
            api.put(f"/shops/{shop}/listings/{lid}/properties/{x['property_id']}", A.gonderi(x))
    if film:
        S.film_yukle.yol, S.film_yukle.durum = film, durum_yol
        S.film_yukle(api, shop, lid, None)
    return kontrol_yaz(api, shop, lid, h, out, yuklenen=len(ek))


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
    plan_kur(a.urun)
    key, sec, shop = (os.environ[k] for k in ("ETSY_API_KEY", "ETSY_SHARED_SECRET", "ETSY_SHOP_ID"))
    E.mask(key)
    E.mask(sec)
    store = E.TokenStore(os.environ["TOKEN_FILE"], key, sec)
    if store.needs_refresh():
        store.refresh()
    api = Istemci(store)
    if a.mod == "oku":
        return 0 if oku(api, shop, a.out) else 1
    h = hedef(api, shop)
    if a.mod == "taslak":
        linkler(api)
        return 0 if taslak(api, shop, h, a.medya, a.durum, a.out) else 1
    d = A.durum_oku(a.durum)
    lid = d.get("listing_id") or A.dur("durum dosyasi yok: taslak acilmamis")
    return 0 if kontrol_yaz(api, shop, lid, h, a.out, yuklenen=d.get("dosya", 0)) else 1


if __name__ == "__main__":
    sys.exit(main())
