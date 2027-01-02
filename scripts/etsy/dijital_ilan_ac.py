#!/usr/bin/env python3
"""DIJITAL urun ilani: taslak ac, taslagi yenile, YAYINLA (Serdar 23 Ara 2026 18:11 "uygun": taslak; 24 Ara 08:08 "Evet": ortak yayin adimi hazirlansin; her urunde Serdar'in kendi sozu ve GitHub onayi. 31 Ara 16:33: gunun ilk urununden sonra 2-4 urun tek GitHub onayiyla, dijital_ilan_sirali.py).
Icerik dijital_<urun>.json'dadir (urun basina bir dosya) = TASLAKTAKI hal. Yayinla birlikte degisecek her sey dijital_<urun>_yeni.json'dadir; dijital_<urun>.json taslak
acildiktan sonra ELLE DEGISTIRILMEZ (ozet tutmazsa DUR), cunku taslaga updateListing onu yayina alir: yeni metin yalniz yayin istegiyle gider.

  --mod oku     : SALT OKUMA. Bolumler, kategori agaci ve ozellikleri, aciklamadaki linkler, ayni baslikli ilan, bir dijital ilanin dosya kaydi -> OKUMA.json.
  --mod taslak  : --confirm DIJITAL_ILAN_TASLAK. Taslagi acar ya da yarim taslagi tamamlar: gorseller, indirilecek dosyalar, ozellikler, varsa film; sonra geri okur.
  --mod kontrol : SALT OKUMA. Taslagin (yayindaysa ilanin) her alani plandakiyle karsilastirilir -> KONTROL.json.
  --mod degistir: --confirm DIJITAL_ILAN_DEGISTIR + Serdar'in GitHub onayi (serdar-yayin). Acik TASLAGIN gorsellerini ve indirme dosyalarini _yeni.json'dakilerle degistirir
                  (dosya sayisi ayni; gorsel sayisi ayni ya da FAZLA, fazlasi sona eklenir, azaltma ve eski sayiya geri donus yok); ilan taslak kalir. Yarida kalirsa ayni komutla kaldigi yerden surer. Eski dosyalar --eski klasorunde ozetle dogrulanmadan (yedek) hicbir sey yazilmaz.
  --mod yayin   : --confirm DIJITAL_ILAN_YAYIN + Serdar'in GitHub onayi. Sirayla: kapilar (Serdar'in o urune ozel onayi _yeni.json'da, eksik listesi bos, siparis yolu hazir, metin
                  temiz, linkler yayinda), gerekiyorsa degistir, taslagin her alani dogru mu, TEK istekle yayin + yeni baslik / aciklama / etiket, yayindaki ilan geri okunur -> YAYIN.json.
dijital_<urun>_yeni.json: {"yayin": {"onay": "Serdar 24 Ara 2026 10:00: \\"sozu\\"", "eksik": []}} + yalniz degisecekler: "gorseller", "dosyalar", "baslik", "aciklama", "etiketler", "fiyat".
"fiyat" (liste fiyati, USD; Serdar 30 Ara 2026 21:53 "İndirimli 9.99 olsun ya": yuzde 20 indirimle .99 bitmeli): yayin istegi fiyat tasimaz, bu yuzden --mod yayin fiyati yayindan hemen once, ilan hala TASLAKKEN envanter kaydina yazar ve geri okur; --mod kontrol ayni kaydi yalniz okuyup dener. Fiyat taslaga yazildiktan sonra karar degisirse DURUM.json'daki "fiyat_yazim" ve ana plan birlikte ele alinir (arac durur, yazmaz).
"yayin" yalniz --mod yayin icin sarttir; "eksik": yayindan once yapilmasi gerekenler, bosalmadan yayin yok. Yayindan sonra liste dijital_<urun>.json'a islenir, _yeni.json silinir.
SIPARISE OZEL urun (planda "sorular" var; iki telefon, Serdar 23 Ara 2026 19:17 "ok", 7.99 USD yalniz taslak): dosya siparisten sonra hazirlanir, ilanda
dosya YOKTUR (canli 78 kisisel dijital ilan gibi), when_made = made_to_order ve en fazla 5 kisisellestirme sorusu yazilir. Sorusuz planda davranis degismez.
Boyle urun ancak siparis sistemi onu taniyorsa yayina girer (siparis_hazir).
Yeni urun: dijital_<urun>.json + dijital_urunler.json + magaza_bolumleri.json (kod ve is akisi degismez). Birden cok urunun yayini: dijital_ilan_sirali.py. Film planda sonradan eklenebilir: taslak yeniden kosulunca yalniz film yuklenir.
Filmli taslakta gorsel / dosya degismez; sira: once degistir, liste dijital_<urun>.json'a islenir, sonra film (taslak), sonra yayin.
Ortam: ETSY_API_KEY, ETSY_SHARED_SECRET, ETSY_SHOP_ID, TOKEN_FILE."""
import argparse
import contextlib
import datetime
import hashlib
import importlib.util
import json
import os
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ana_ilan_ac as A  # noqa: E402
import set_ilan_ac as S  # noqa: E402  (film adimi)
from dijital_urunler import URUNLER  # noqa: E402  (liste: dijital_urunler.json)

E = A.E
CONFIRM, CONFIRM_DEGISTIR, CONFIRM_YAYIN = "DIJITAL_ILAN_TASLAK", "DIJITAL_ILAN_DEGISTIR", "DIJITAL_ILAN_YAYIN"
ONAY = dict(taslak=CONFIRM, degistir=CONFIRM_DEGISTIR, yayin=CONFIRM_YAYIN)
ONAY_BICIM = r"Serdar (\d{1,2}) (\w{3}) (20\d\d) (\d{2}):(\d{2}): \"([^\"<>]{2,})\""                    # Serdar 24 Ara 2026 10:00: "sozu"
AYLAR = "Oca Şub Mar Nis May Haz Tem Ağu Eyl Eki Kas Ara".split()
INDIRME = "Download your files in a web browser on your phone or computer, because the Etsy app cannot download them."          # ortak cumle (standart/ILAN_METNI/OKU.md): yayina giren her dijital ilanda birebir
DURUM_IPUCU = "DURUM.json Drive'a yazilamamis olabilir: onceki kosunun logundaki icerik geri konur; yoksa elle bakilmali"
MEDYA, METIN = ("gorseller", "dosyalar"), ("baslik", "aciklama", "etiketler")
PLAN_KOK = Path(__file__).resolve().parent
ISTEK, OKU_TUR = 120 + E.KAPAT_ISTEK, 6                  # KAPAT_ISTEK: taslak bekcisinin okumalari ve kapatmasi
DOSYA_OLCULDU = True                                    # gercek Etsy'de olculdu (24 Ara 2026, kosu 51615380782, taslak 4647639934): 5 dosya degisti, sira tabani 1, son sira 5, adlar ve baytlar geri okumada ayni
ISTEK_DEGISTIR = 200 + E.KAPAT_ISTEK                                    # bayat okumalarla (her yazimdan sonra 4 okuma) olculen 167 + pay
ISTEK_EK_GORSEL = 10                                    # sona eklenen her gorsel icin ek pay (tahmin: 1 yazim + bayat okumalar)
ISTEK_FIYAT = 40                                        # taslakta fiyat yazimi: 2 okuma + en cok 3 yazim (5xx) + en cok 6 tur x 2 geri okuma + ikinci taslak kontrolu + pay
ISTEK_YAYIN = 120                                       # degistir haric yayin adimi (iki ayni baslik taramasi, linkler, taslak ve yayin kontrolu)
# 23 / 24 Ara'da bu surumden once acilan taslaklarin DURUM.json'unda liste ozeti yok: taslagi acan kosudaki dijital_<urun>.json'un ozeti (sonrakiler DURUM'a yazar)
ILK_OZET = {"4647267092": "eaf0621f9d7c0adc906d92df0af79ccc3041496db9a6011205cb810b50ca0595",
            "4647291324": "f679a79731ab76c0df20af555d2629428465a812019f79c4abe20de4d7234283",
            "4647292832": "fddd876bfb6d8d51b7b7089330cef45e635c6db4239e66437294d153bc33f424",
            "4647256084": "16489f3662fbe20360101599baa635c2255aef6c1b2a58294bfba3bcdddb5deb",
            "4647300326": "d7f79efc5006a97f04ca0bac1bc17fbb089249922531d2a32eaa581ba2a3c058",
            "4647633091": "68f73ea86d85d291523fa79ea11d398e88606a07cd7ba4693c56dc920dcd5abf",
            "4647639934": "e6cef6ffd87125369bafcd13a6190227dc2cade44511e223372640bd02ead18c",
            "4647651546": "27fece9da59cbb31af218d3df771d1935bfe753b48a0874b9bb7c9078e538d16",
            "4647665612": "67b13f469643a5de6d796015c7bc4744f4589a2d3c79df2027c2bafc84c19393",
            "4647666036": "0af98f188d3302f48acd2b0f4fb54e273d9ed9d330fe1a73c04cad3b3fff9aae"}
KISISEL = "personalization?supports_multiple_personalization_questions=true"
AZAMI_DOSYA, AZAMI_BOY = 5, 20 * 1024 * 1024          # Etsy: ilan basina 5 dosya, dosya basina 20 MB
SABIT = dict(who_made="i_did", is_supply=False, should_auto_renew=True)          # when_made plandan (yil araligi yilbasinda degisir)
GORSEL_BOY = (2000, 2000)
OZET_IPUCU = "taslak acildiktan sonra dijital_<urun>.json degistirilmez, yeni liste dijital_<urun>_yeni.json'a yazilir; tamamlanmis degisim ise dijital_<urun>.json'a islenir"
DEGISIM_KAYDI = "DEGISIM KAYDI (DURUM.json kaybolursa logdaki son satir geri konur): "
KESIN_RET = r"HATA: (POST \S+ -> (400|401|403|404|413|422):|429 kota)"          # istek islenmedi; 408 / 409 / 5xx belirsiz
MIME = {".pdf": "application/pdf", ".zip": "application/zip"}


class Istemci(A.Istemci):
    """Yazma izin listesi: taslak acma (yalniz izin aniyken); acilan taslaga gorsel, dosya, film ve ozellik. Silme yalniz sil_izni'ndeki tek dosya (degistir / yayin modu).
    Guncelleme yalniz --mod yayin'da, yalniz yayin aninda ve yalniz yayin_govde() ile."""
    sil_izni = None
    yayin_modu = False
    fiyat_izni = None          # gonderilebilecek tek envanter govdesi (yalniz fiyat_yaz acar)
    _yayin = False

    @property
    def yayin_izni(self):
        return self._yayin

    @yayin_izni.setter
    def yayin_izni(self, v):
        if v and not self.yayin_modu:
            A.dur("yayin izni yalniz --mod yayin'da acilir")
        self._yayin = bool(v)

    def _izin(self, yontem, yol, veri=None):
        m, l = str(yontem).upper(), str(self.lid or "")
        if m == "GET" or self.kapat_izni(m, yol, veri):          # kapat_izni: yalniz E.taslak_bekcisi'nin acik oldugu an, yalniz {"state": "inactive"}
            return
        ok = self.ac_izni and m == "POST" and re.fullmatch(r"/shops/\d+/listings", yol)
        if l:
            ok = ok or (m == "POST" and re.fullmatch(rf"/shops/\d+/listings/{l}/(images|files|videos)", yol)) \
                or (m == "PUT" and re.fullmatch(rf"/shops/\d+/listings/{l}/properties/\d+", yol)) \
                or (m == "POST" and bool(A.PLAN.get("sorular")) and re.fullmatch(rf"/shops/\d+/listings/{l}/{re.escape(KISISEL)}", yol))
            ok = ok or (m == "DELETE" and type(self.sil_izni) is int and re.fullmatch(rf"/shops/\d+/listings/{l}/files/{self.sil_izni}", yol))
            ok = ok or (self.yayin_modu and self.fiyat_izni is not None and m == "PUT" and yol == f"/listings/{l}/inventory" and veri == self.fiyat_izni)
            ok = ok or (self.yayin_izni and m == "PATCH" and re.fullmatch(rf"/shops/\d+/listings/{l}", yol) and veri == yayin_govde())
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


def plan_kur(urun, ek=None):
    """Planin kendisi denetlenir; Etsy sinirlari ve eksik alan ilk istekten once yakalanir. ek: degistir modunda yeni gorsel ve dosya listesi (ayni kapidan gecer)."""
    P = dict(json.loads(Path(PLAN_KOK, f"dijital_{urun}.json").read_text(encoding="utf-8")), **(ek or {}))
    P.setdefault("kullanilmaz", [])
    P["urun"] = urun
    P["aciklama_yayin"] = P["aciklama"]
    ads = [f["dosya"] for f in P["dosyalar"]]
    ozel = "sorular" in P                                     # siparise ozel: soru var, dosya yok, made_to_order
    kotu = [ad for ad, ok in {
        "baslik": 0 < len(P["baslik"]) <= 140 and A.duz(P["baslik"]) == P["baslik"], "etiket": len(set(P["etiketler"])) == len(P["etiketler"]) == 13 and all(0 < len(t) <= 20 and A.duz(t) == t and "," not in t for t in P["etiketler"]),
        "fiyat": isinstance(P["fiyat"], (int, float)) and .2 <= P["fiyat"] <= 100, "gorsel": 1 <= len(P["gorseller"]) <= 20,
        "alt metin": all(0 < len(g["alt"]) <= 250 for g in P["gorseller"]) and len({g["alt"] for g in P["gorseller"]}) == len(P["gorseller"]),
        "dosya": (not ads if ozel else 1 <= len(ads) <= AZAMI_DOSYA) and len(set(ads)) == len(ads) and all(re.fullmatch(r"[A-Za-z0-9_-]{1,60}\.(pdf|zip)", a) for a in ads),
        "when_made": P.get("when_made") == "made_to_order" if ozel else bool(re.fullmatch(r"20\d0_20\d\d", str(P.get("when_made")))),
        "soru": not ozel or sorular_gecerli(P["sorular"]), "beyan": E.beyan_var(P["aciklama"], "en")}.items() if not ok]
    if kotu:
        A.dur(f"plan hatali: {kotu}")
    A.PLAN = P
    return P


def yeni_liste(urun):
    """dijital_<urun>_yeni.json: yayinla birlikte degisecekler. Ayar, soru, ozellik burada olamaz (yayin istegi tasimaz); fiyat taslaga ayrica yazilir (fiyat_yaz). Dosya yoksa None."""
    p = Path(PLAN_KOK, f"dijital_{urun}_yeni.json")
    if not p.is_file():
        return None
    y = json.loads(p.read_text(encoding="utf-8"))
    if not isinstance(y, dict) or not y or set(y) - {*MEDYA, *METIN, "fiyat", "yayin"}:
        A.dur(f"{p.name}: yalniz {[*MEDYA, *METIN, 'fiyat', 'yayin']} olabilir")
    if "fiyat" in y and (type(y["fiyat"]) not in (int, float) or round(y["fiyat"], 2) != y["fiyat"] or round(y["fiyat"] * 80) % 100 != 99):
        A.dur(f"{p.name}: fiyat {y['fiyat']!r} yuzde 20 indirimle .99 bitmiyor")
    return y


def ayikla(y, alanlar):
    return {a: y[a] for a in alanlar if a in (y or {})}


def liste_ozeti(y):
    return hashlib.sha256(json.dumps(y, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def plan_ozeti(P):
    return liste_ozeti([P["gorseller"], P["dosyalar"]])


def taslak_ozeti(d):
    """Taslaktaki gorsel ve dosya listesinin ozeti (kayda gore); bilinmiyorsa None."""
    g = d.get("degisim") or {}
    return g["ozet"] if g.get("tamam") else d.get("ozet") or ILK_OZET.get(str(d.get("listing_id")))


def ozet_dur(d):
    A.dur(f"{d.get('listing_id')} taslagi eski surumle acilmis, DURUM.json'da liste ozeti yok: acan kosudaki dijital_<urun>.json'un plan_ozeti'si ILK_OZET'e eklenir (test sabitiyle)"
          if taslak_ozeti(d) is None else f"dijital_<urun>.json taslaktaki liste degil: {OZET_IPUCU}")


def degisim_yaz(durum_yol, d):
    """Degisim kaydi hem dosyaya hem loga: makine kapanip DURUM.json Drive'a yazilamazsa logdaki SON satir geri konur ve ayni komut kaldigi yerden surer."""
    A.durum_yaz(durum_yol, d)
    E.log(f"{DEGISIM_KAYDI}{json.dumps(d)}")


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
def dosya_kayitlari(api, shop, lid, yuklenen=0, tekil=True):
    """Dosya kayitlari sirayla; yanit bicimi beklenmedikse ya da daha once yuklenen dosya varken liste bulunamazsa DUR. tekil=False: ayni sira numarasi olabilir (degistir ortasinda)."""
    j = api.get(f"/shops/{shop}/listings/{lid}/files", ok404=True)
    if j is None:
        if yuklenen:
            A.dur(f"{lid} dosya listesi yok (404) ama {yuklenen} dosya yuklenmisti; elle bakilmali")
        return []
    r = j.get("results")
    if not isinstance(r, list) or j.get("count") != len(r) or any(not x.get("filename") or type(x.get("size_bytes")) is not int or type(x.get("rank")) is not int for x in r) or (tekil and len({x["rank"] for x in r}) != len(r)):
        A.dur(f"{lid} dosya listesi beklenen bicimde degil: {str(j)[:200]}")
    return sorted(r, key=lambda x: x["rank"])


def canli_dosyalar(api, shop, lid, yuklenen=0, tekil=True):
    """[(ad, bayt)] sirayla."""
    return [(x["filename"], x["size_bytes"]) for x in dosya_kayitlari(api, shop, lid, yuklenen, tekil)]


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


def bolum_sec(P, b):
    """Planin bolum adi -> (yeni taslagin bolumu, kontrolde kabul edilen numaralar). magaza_bolumleri.json (Serdar 24 Ara 17:18, 15 ad): plandaki ad Etsy'de degismis olabilir (numara ayni);
    urunun kendi bolumu acildiysa yeni taslak ona acilir. Onceden acilmis taslak eski bolumde kalir (yayindan sonra tasinir): kontrolde yalniz plandaki bolum, urunun bolumu ve
    taslak_kabul'deki numara (24 Ara 14 adli duzende acilan taslagin yeri) gecerli."""
    J = json.loads(Path(__file__).with_name("magaza_bolumleri.json").read_text(encoding="utf-8"))
    B = J["bolumler"]
    adlar = lambda x: [x["ad"], *x.get("eski", [])]           # noqa: E731  ayni bolumun bugunku ve onceki adlari
    grup = next((adlar(x) for x in [*B, *J.get("bosalan", [])] if P["bolum"] in adlar(x)), [P["bolum"]])
    v = {b[a] for a in grup if a in b}
    if len(v) != 1:
        A.dur(f"magaza bolumu yok: {P['bolum']}; canli {sorted(b)}" if not v else f"hem eski hem yeni ad var: {[a for a in grup if a in b]}")
    eski = v.pop()
    if P["urun"] not in [u for x in B for u in x.get("planlar", [])]:
        E.log(f"::warning::{P['urun']}: bolumu secilmemis (magaza_bolumleri.json), eski bolum kullanilir")
    kendi = next((b[a] for x in B if P["urun"] in x.get("planlar", []) for a in adlar(x) if a in b), eski)
    ek = J.get("taslak_kabul", {}).get(P["urun"])
    return kendi, (eski, kendi, *([ek] if ek else []))


def yayin_bolumu(P, b):
    """Urunun kendi bolumu canlida BUGUNKU (listedeki "ad") adiyla varsa numarasi: ilan yayina dogru bolumde girer. Ad henuz degismemisse None: bolum eski haliyle kalir, magaza-bolum sonra tasir."""
    B = json.loads(Path(__file__).with_name("magaza_bolumleri.json").read_text(encoding="utf-8"))["bolumler"]
    return next((b[x["ad"]] for x in B if P["urun"] in x.get("planlar", []) and x["ad"] in b), None)


def ozelliksiz(P):          # istisna: Serdar 2 Oca 2027 19:45 (soruya begeni isaretiyle "evet"): yalniz Etsy o rafta alan sunmuyorsa ve her seferinde Etsy'den dogrulanirsa
    """Plan, Etsy'nin hic ozellik sunmadigi bir kategoride mi ("ozelliksiz": true, ozellikler {})? hedef() bunu canli kategoriden dogrular: Custom1-3 disinda ozellik varsa DUR."""
    return P.get("ozelliksiz") is True and P["ozellikler"] == {}


def hedef(api, shop):
    """Planin adla yazilan magaza ayarlari -> canli kimlikler; ad canlida yoksa DUR."""
    P, canli = A.PLAN, bolumler(api, shop)
    bolum, kabul = bolum_sec(P, canli)
    kat = {A.duz(p.get("name")): p for p in (api.get(f"/seller-taxonomy/nodes/{P['kategori']}/properties") or {}).get("results") or []}
    if "ozelliksiz" in P and not ozelliksiz(P):
        A.dur("planda ozelliksiz isareti ile ozellikler celisiyor")
    if ozelliksiz(P) and (not kat or any(not re.fullmatch(r"Custom[1-3]", a) for a in kat)):          # bos yanit da kanit degildir: Etsy bu kategorilerde Custom1-3 doner
        A.dur(f"plan ozelliksiz ama kategori okunamadi ya da doldurulabilir ozelligi var: {sorted(kat)[:30]}")
    oz = {}
    for a, deger in P["ozellikler"].items():
        v = {A.duz(x["name"]): int(x["value_id"]) for x in (kat.get(a) or {}).get("possible_values") or []}
        if not deger or any(d not in v for d in deger):
            A.dur(f"kategori ozelligi {a} / {deger} yok; canli {sorted(v)[:30]}")
        oz[a] = dict(property_id=int(kat[a]["property_id"]), value_ids=[v[d] for d in deger], values=list(deger))
    return dict(bolum=bolum, bolum_kabul=kabul, bolum_yayin=yayin_bolumu(P, canli), ozellik=oz)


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
    if P.get("gecici") or not (P["ozellikler"] or ozelliksiz(P)):
        E.log("PLAN GECICI: bolum ve ozellikler bu okumadan secilecek; taslak acilamaz")
        return True
    h = hedef(api, shop)
    E.log(f"HEDEF PASS: {h}")
    return True


# ---------------------------------------------------------------- kontrol
def kontrol(api, shop, lid, h, yuklenen=0, tekil=True, durum="draft"):
    P = A.PLAN
    L = api.get(f"/listings/{lid}", params={"includes": "images"})
    R, D, V, oz = A.gorseller(L), canli_dosyalar(api, shop, lid, yuklenen, tekil), S.filmler(api, lid), ozellik_oku(api, shop, lid)
    k = dict(ilan=str(L.get("listing_id")) == str(lid), durum=L.get("state") == durum, baslik=A.duz(L.get("title")) == P["baslik"], aciklama=A.duz(L.get("description")) == A.duz(P["aciklama"]),
             etiket=[A.duz(t) for t in L.get("tags") or []] == P["etiketler"], fiyat=bool(L.get("price")) and A.fiyat(L["price"]) == P["fiyat"], para=(L.get("price") or {}).get("currency_code") == "USD",
             adet=L.get("quantity") == P["adet"], kategori=L.get("taxonomy_id") == P["kategori"], bolum=L.get("shop_section_id") in h["bolum_kabul"],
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


def kontrol_yaz(api, shop, lid, h, out, tur=6, yuklenen=0, durum="draft", ad="KONTROL.json", yarim=False):
    for i in range(tur):
        k, canli = kontrol(api, shop, lid, h, yuklenen, durum=durum)
        k["yarim_degisim_yok"] = not yarim
        kotu = [a for a, v in k.items() if not v]
        if not kotu:
            break
        if i < tur - 1:
            time.sleep(A.BEKLE_SN)
    if durum == "draft" and canli["state"] != "draft":
        E.log(f"::error::{lid} TASLAK DEGIL ({canli['state']}): Serdar'a hemen haber ver")
    A.kaydet(out, ad, dict(sonuc="FAIL" if kotu else "PASS", kotu=kotu, canli=canli, kalan_kota=api.remaining))
    E.log(f"KONTROL {lid} ({durum}): {'FAIL ' + str(kotu) if kotu else 'PASS'} | {len(k)} alan | gorsel {canli['gorsel']} | dosya {len(canli['dosyalar'])} | film {canli['film']} | kota {api.remaining}")
    return not kotu


# ---------------------------------------------------------------- yazim
def govde(h):
    P = A.PLAN
    b = dict(quantity=P["adet"], title=P["baslik"], description=P["aciklama"], price=P["fiyat"], type="download", taxonomy_id=P["kategori"], shop_section_id=h["bolum"],
             tags=",".join(P["etiketler"]), **ayarlar())
    return {k: ("true" if v else "false") if isinstance(v, bool) else v for k, v in b.items()}


def taslak(api, shop, h, medya, durum_yol, out):
    P = A.PLAN
    if P.get("gecici") or not (P["ozellikler"] or ozelliksiz(P)):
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
    if d.get("degisim") and not d["degisim"].get("tamam"):
        A.dur("yarim kalmis gorsel / dosya degisimi var; once o tamamlanir (--mod degistir)")
    if d.get("listing_id") and taslak_ozeti(d) not in (None, plan_ozeti(P)):
        A.dur(f"taslak bu gorsel / dosya listesiyle acilmadi: {OZET_IPUCU}")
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
        d = dict(listing_id=lid, ozet=plan_ozeti(P))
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


# ---------------------------------------------------------------- degistir
def kimlik(x, alan):
    v = x.get(alan)
    if type(v) is not int:
        A.dur(f"{alan} okunamadi: {str(x)[:200]}")
    return v


def istek_degistir(eski, yeni):
    return ISTEK_DEGISTIR + ISTEK_EK_GORSEL * max(0, len(yeni["gorseller"]) - len(eski["gorseller"]))


def ek_sira(g):
    """Eski gorsellerin arkasina eklenmis ve kimligi bilinen siralar."""
    return sorted((k for k in g["yeni"] if int(k) > len(g["eski"])), key=int)


def beklenen_kimlik(g):
    """Kayda gore galeride su an durmasi gereken gorsel kimlikleri, sirayla."""
    return [g["yeni"].get(str(i + 1), a) for i, a in enumerate(g["eski"])] + [g["yeni"][k] for k in ek_sira(g)]


def gorsel_degistir(api, shop, lid, yol, yeni, d, durum_yol):
    """Degisen siradaki gorsel, ustune yazilarak (overwrite) yenilenir; eskisi olmayan sira (yeni liste daha uzunsa) sona eklenir. Kayit g["yeni"]: sira -> bizim yukledigimiz gorselin kimligi; "deneme": cevabi bilinmeyen sira (yeniden yazilir);
    "eski", "alt", "sira": ilk kosudaki kimlikler, alt metinler ve degisecek siralar (plan dosyasi arada degisse de karar buradan)."""
    g, n = d["degisim"]["gorsel"], len(yeni)
    m = len(g["eski"])

    def oku_():
        var = m + len(ek_sira(g))                              # galeride oldugu bilinen gorsel sayisi
        belirsiz = g.get("deneme") == str(var + 1)             # cevabi gelmemis ekleme islenmis olabilir: gorunmesi beklenir, hic gorunmezse yeniden gonderilir
        for tur in range(OKU_TUR):                             # liste gec gorunebilir
            R = A.gorseller(taslak_mi(api, lid))
            sira = [x.get("rank") for x in R]
            if sira == list(range(1, var + belirsiz + 1)) or (belirsiz and tur == OKU_TUR - 1 and sira == list(range(1, var + 1))):
                break
            if tur == OKU_TUR - 1:
                A.dur(f"{lid} gorsel sira numaralari 1-{var + belirsiz} degil; ustune yazma yapilmaz")
            time.sleep(A.BEKLE_SN)
        return [kimlik(x, "listing_image_id") for x in R], [A.duz(x.get("alt_text")) for x in R], [(x.get("full_width"), x.get("full_height")) for x in R]
    for k in sorted(g["sira"], key=lambda x: x != g.get("deneme")):          # cevabi bilinmeyen sira once: kaydi ezilmesin
        i = int(k) - 1
        ids, alt, boy = oku_()
        for j, (a, b) in enumerate(zip(ids, alt)):
            s = str(j + 1)
            if (a not in (g["eski"][j] if j < m else None, g["yeni"].get(s)) and g.get("deneme") != s) or b not in ("", g["alt"][j] if j < m else "", yeni[j]["alt"]):
                A.dur(f"{lid} {s}. gorsel ne eski ne bizim yeni gorselimiz; {DURUM_IPUCU}")
        ekle = i == len(ids)                                   # bu sirada gorsel yok: sona eklenir
        if i > len(ids):
            A.dur(f"{lid} {k}. gorselden onceki siralar bos; ekleme yapilmaz")
        if not ekle and ids[i] == g["yeni"].get(k) and g.get("deneme") != k and alt[i] == yeni[i]["alt"] and boy[i] == GORSEL_BOY:          # boyu ya da alt metni yazilmamis gorsel de yenilenir
            continue
        g["deneme"] = k
        degisim_yaz(durum_yol, d)
        with yol[i].open("rb") as f:
            y = api.post_file(f"/shops/{shop}/listings/{lid}/images", files={"image": (yol[i].name, f, "image/jpeg")}, data=dict({"rank": k, "alt_text": yeni[i]["alt"]}, **({} if ekle else {"overwrite": "true"})), tekrar=1)
        no = kimlik(y, "listing_image_id")
        g["yeni"][k] = no
        g.pop("deneme")
        degisim_yaz(durum_yol, d)
        for tur in range(OKU_TUR):                             # galeri okumasi yuklemeden sonra bayat gelebilir
            son = [x.get("listing_image_id") for x in A.gorseller(taslak_mi(api, lid))]
            if son == beklenen_kimlik(g):
                break
            if tur == OKU_TUR - 1:
                A.dur(f"{lid} {k}. gorsel beklendigi gibi degismedi: {len(ids)} -> {len(son)}; elle bakilmali")
            time.sleep(A.BEKLE_SN)
        E.log(f"  gorsel {k}/{n} {'eklendi' if ekle else 'degisti'}: {yol[i].name}")


def dosya_degistir(api, shop, lid, yol, yeni, d, durum_yol):
    """Etsy'de en cok 5 dosya olur, bu yuzden: en onde kalan eski dosya silinir, yenisi sona eklenir; hepsi bitince sira yeni listenin sirasidir.
    Son dosya SILINMEZ (Etsy ilani fiziksele cevirir): listede her an en az n - 1 >= 1 dosya kalir.
    Icerigi degismeyen dosya silinip yeniden yuklenince Etsy ESKI kimligini geri verir (30 Ara 2026, kosu 52792505283, ilan 4647300326): sonda duruyorsa yeni sayilir (donen)."""
    k_, n = d["degisim"]["dosya"], len(yeni)

    def oku_(son=False):
        """-> (kalan eski kimlikleri, yuklenmis yeni dosya sayisi); beklenmeyen dosya varsa None (son: DUR). Sirayi son kontrol denetler: silme sonrasi Etsy'nin sira numaralari olculmedi."""
        R = dosya_kayitlari(api, shop, lid, n, tekil=False)
        k_["son_sira"] = max([x["rank"] for x in R] or [0])
        ids = [kimlik(x, "listing_file_id") for x in R]
        # silinmis kimlik yine listede: bayat okumada (silme islenmemis gibi) en ondedir ya da arkasinda silinmemis eski vardir; yeniden yuklenen dosya hepsinin arkasindadir
        sildik, kalan = k_["eski"][:k_["silinen"]], k_["eski"][k_["silinen"]:]
        donen = {z for p, z in enumerate(ids) if z in sildik and not set(ids[p:]) & set(kalan) and (p or z == k_["eski"][0])}
        e, y = [x for x in k_["eski"] if x in ids and x not in donen], sorted((x["filename"], x["size_bytes"]) for x, z in zip(R, ids) if z not in k_["eski"] or z in donen)
        ok = e == k_["eski"][n - len(e):] and y == sorted((f["dosya"], f["bayt"]) for f in yeni[:len(y)]) and n - 1 <= len(ids) <= n
        if son and not ok:
            A.dur(f"{lid} dosyalari beklenen duzende degil: {[(x['filename'], x['size_bytes']) for x in R]}; {DURUM_IPUCU}")
        return (e, len(y)) if ok else None

    def bekle(kosul, ne):
        """kosul saglanana kadar okur; saglanmazsa ne verilmisse DUR, verilmemisse son okunan hal"""
        for tur in range(OKU_TUR):
            o = oku_(tur == OKU_TUR - 1)
            if o and kosul(*o):
                return o
            if tur < OKU_TUR - 1:
                time.sleep(A.BEKLE_SN)
        return o if ne is None else A.dur(f"{lid} {ne} listede gorunmuyor: {o}; elle bakilmali")
    bek = max(k_["yuklenen"], k_.get("deneme", 0))                # cevabi gelmemis yukleme islenmis olabilir: listede gorunmesi beklenir, hic gorunmezse yeniden gonderilir
    e, y = bekle(lambda a, b: len(a) == n - k_["silinen"] and b == bek, None)
    if y < k_["yuklenen"] or len(e) > n - k_["silinen"]:
        A.dur(f"{lid} yuklendigi ya da silindigi bilinen dosya listede farkli gorunuyor: eski {len(e)}, yeni {y}, kayit {k_['silinen']} / {k_['yuklenen']}; elle bakilmali")
    while y < n:
        if len(e) == n - y:                                    # bu siranin eskisi hala duruyor
            taslak_mi(api, lid)
            if len(e) + y < 2:
                A.dur("ilanin son dosyasi silinmez")
            api.sil_izni = e[0]
            try:
                api.delete(f"/shops/{shop}/listings/{lid}/files/{e[0]}", ok404=True)
            finally:
                api.sil_izni = None
            k_["silinen"] = y + 1
            degisim_yaz(durum_yol, d)
            e, _ = bekle(lambda a, b: len(a) == n - y - 1 and b == y, "silinen dosyanin son hali")
        k_["silinen"], k_["deneme"] = y + 1, y + 1
        degisim_yaz(durum_yol, d)
        with yol[y].open("rb") as f:                           # sona: en buyuk sira numarasinin bir ustu (taban 1 ise + 1, 0 ise + 2)
            api.post_file(f"/shops/{shop}/listings/{lid}/files", files={"file": (yol[y].name, f, MIME[yol[y].suffix])}, data={"name": yol[y].name, "rank": str(k_["son_sira"] + 2 - k_["taban"])}, tekrar=1)
        k_["yuklenen"] = y + 1
        degisim_yaz(durum_yol, d)
        e, y = bekle(lambda a, b: b == y + 1, "yuklenen dosya")
        E.log(f"  dosya {y}/{n} degisti: {yol[y - 1].name}")
        taslak_mi(api, lid)


def degistir(api, shop, h, eski, yeni, medya, yedek, durum_yol, out):
    """eski: taslagin bugunku plani, yeni: ayni plan + yeni gorsel ve dosya listesi. A.PLAN cagirildiginda yenidir."""
    if eski.get("gecici") or not (eski["ozellikler"] or ozelliksiz(eski)) or eski.get("film"):
        A.dur("plan gecici, ozellikleri bos ya da filmli: bu adim denenmedi")
    ng, nd = len(yeni["gorseller"]), len(yeni["dosyalar"])
    if ng < len(eski["gorseller"]) or nd != len(eski["dosyalar"]) or nd == 1:
        A.dur(f"gorsel sayisi eskisinden az olmamali, dosya sayisi ayni olmali ve ilanda tek dosya olmamali (son dosya silinirse ilan fiziksele doner): {ng}, {nd}")
    yol, ek = A.gorsel_dosyalari(medya), dosyalar(medya)
    if [p.stat().st_size for p in ek] != [f["bayt"] for f in yeni["dosyalar"]] or any(jpg_boy(p.read_bytes()) != GORSEL_BOY for p in yol):
        A.dur(f"plandaki dosya boylari dosyalarla ayni degil ya da gorsel {GORSEL_BOY} JPEG degil")
    d = A.durum_oku(durum_yol)
    lid, oz = d.get("listing_id") or A.dur("durum dosyasi yok: taslak acilmamis"), plan_ozeti(yeni)
    if E.metin_yasak_kapisi("POST", f"/shops/{shop}/listings/{lid}/images", data=dict(alt_text=" ".join(g["alt"] for g in yeni["gorseller"])), mod="ENGEL"):
        A.dur("alt metinde yasak ya da baglamli ifade var")
    gerek = istek_degistir(eski, yeni) + E.KOTA_SINIRI
    if api.remaining is None or int(api.remaining) < gerek:
        A.dur(f"kalan kota {api.remaining} < {gerek}")
    g = d.get("degisim") or {}
    if g and not g.get("tamam") and g["ozet"] != oz:
        A.dur("yarim kalmis baska bir degisim var; once onun listesiyle tamamlanir")
    ilk = not g or g["ozet"] != oz
    if ilk and taslak_ozeti(d) != plan_ozeti(eski):
        ozet_dur(d)
    if ilk:                                                    # yedek: silinecek ve ustune yazilacak eski dosyalar elde mi
        A.PLAN = eski
        A.gorsel_dosyalari(yedek)
        dosyalar(yedek)
    A.PLAN = eski if ilk else yeni
    k, canli = kontrol(api, shop, lid, h, nd, tekil=ilk)
    kotu = [a for a, v in k.items() if not v and (ilk or a not in ("gorsel_sira_alt", "gorsel_boy", "dosya"))]
    A.PLAN = yeni
    A.kaydet(out, "ONCE.json", dict(kotu=kotu, canli=canli))
    if kotu:
        A.dur(f"{lid} taslagin bugunku hali beklenen degil: {kotu}; hicbir sey yazilmadi; {DURUM_IPUCU}")
    api.lid = lid
    if ilk:
        R = dosya_kayitlari(api, shop, lid, nd)
        d["degisim"] = dict(ozet=oz, gorsel=dict(eski=[kimlik(x, "listing_image_id") for x in A.gorseller(taslak_mi(api, lid))], yeni={}, alt=[x["alt"] for x in eski["gorseller"]],
                                                 sira=[str(i + 1) for i, (a, b) in enumerate(zip(eski["gorseller"], yeni["gorseller"])) if (a["sha256"], a["alt"]) != (b["sha256"], b["alt"])]
                                                 + [str(i + 1) for i in range(len(eski["gorseller"]), ng)]),
                            dosya=dict(eski=[kimlik(x, "listing_file_id") for x in R], silinen=0, yuklenen=0, degisecek=eski["dosyalar"] != yeni["dosyalar"], taban=(g.get("dosya") or {}).get("taban", min([x["rank"] for x in R] or [1]))))
        if (len(d["degisim"]["gorsel"]["eski"]), len(d["degisim"]["dosya"]["eski"])) != (len(eski["gorseller"]), nd):
            A.dur(f"{lid} kimlik listesi eksik okundu; hicbir sey yazilmadi")
        degisim_yaz(durum_yol, d)
    if not d["degisim"].get("tamam"):
        gorsel_degistir(api, shop, lid, yol, yeni["gorseller"], d, durum_yol)
        if d["degisim"]["dosya"]["degisecek"]:
            dosya_degistir(api, shop, lid, ek, yeni["dosyalar"], d, durum_yol)
    ok = kontrol_yaz(api, shop, lid, h, out, yuklenen=nd)
    if ok:
        d["degisim"]["tamam"] = True
        degisim_yaz(durum_yol, d)
    return ok


# ---------------------------------------------------------------- fiyat
def fiyat_oku(api, lid, eski, yeni):
    """Hala taslak olan, seceneksiz ilanin envanteri -> (fiyat, hazirlik). Beklenmeyen bicim, SKU, adet ya da fiyat: DUR."""
    inv, L = api.get(f"/listings/{lid}/inventory"), api.get(f"/listings/{lid}") or {}          # durum EN SON okunur
    if L.get("state") != "draft":
        A.dur(f"{lid} taslak degil: {L.get('state')}; fiyat yazilmaz")
    _, _, f, adet, acik, hz = S.secenek_tek(inv)[0]
    if any(p.get("sku") for p in inv["products"]) or any(inv.get(k) for k in ("price_on_property", "quantity_on_property", "sku_on_property", "readiness_state_on_property")) or not acik or adet != A.PLAN["adet"]:
        A.dur(f"{lid} envanterinde beklenmeyen SKU, ozellik bagi, adet ({adet}) ya da kapali teklif; fiyat yazilmaz")
    if f not in (eski, yeni) or not L.get("price") or A.fiyat(L["price"]) not in (eski, yeni) or L["price"].get("currency_code") != "USD":
        A.dur(f"{lid} canli fiyat {f} USD, beklenen {eski} ya da {yeni}; fiyat yazilmaz")
    return f, A.fiyat(L["price"]), hz


def fiyat_yaz(api, lid, eski, yeni):
    """Taslagin liste fiyatini envanter kaydiyla degistirir (updateListing degil: o taslagi yayina alirdi). Zaten yeniyse yazmaz; yalniz fiyat degisir, geri okunur."""
    f, ust, hz = fiyat_oku(api, lid, eski, yeni)
    if (f, ust) == (yeni, yeni):
        E.log(f"  fiyat zaten {yeni} USD")
        return
    teklif = dict(price=yeni, quantity=A.PLAN["adet"], is_enabled=True, **({"readiness_state_id": hz} if hz is not None else {}))          # dijital ilanda hazirlik tanimi yoktur; varsa korunur
    api.lid, api.fiyat_izni = lid, dict(products=[dict(sku="", property_values=[], offerings=[teklif])], price_on_property=[], quantity_on_property=[], sku_on_property=[])
    try:
        api.put_json(f"/listings/{lid}/inventory", api.fiyat_izni)
    finally:
        api.lid = api.fiyat_izni = None
    for i in range(6):
        i and time.sleep(A.BEKLE_SN)
        f, ust, hz2 = fiyat_oku(api, lid, eski, yeni)
        if (f, ust, hz2) == (yeni, yeni, hz):
            E.log(f"  fiyat {eski} -> {yeni} USD yazildi, geri okundu, ilan hala taslak | kota {api.remaining}")
            return
    A.dur(f"{lid} fiyat geri okumada {f} / {ust} (beklenen {yeni}); yayin yok, ilan taslak")


# ---------------------------------------------------------------- yayin
def yayin_govde():
    """Yayin PATCH'inin tek izinli govdesi. Metin yayinla AYNI istekte gider: taslaga ayri guncelleme ilani zaten yayina alirdi."""
    P = A.PLAN
    return {"state": "active", "title": P["baslik"], "description": P["aciklama"], "tags": ",".join(P["etiketler"]), **({"shop_section_id": P["yayin_bolum"]} if P.get("yayin_bolum") else {})}


def yayin_istek(d, eski, ara, son):
    """Bu urunun yayin adimi en cok kac Etsy istegi harcar (kota tabani haric)."""
    return ISTEK_YAYIN + istek_degistir(eski, ara) * (taslak_ozeti(d) != plan_ozeti(ara)) + ISTEK_FIYAT * (son["fiyat"] != ara["fiyat"])


def siparis_hazir(lid, kok=A.KOK):
    """Siparise ozel urun: siparis sistemi (scripts/siparis_yeni/girdi.py) bu ilani taniyor, anahtari acik ve sorulari ayni mi -> eksikler. Anlik indirilen urunde siparis yolu gerekmez.
    Sozlesme: girdi.ozel_dijital(ilan no) -> {"urun": "ikitelefon", "sorular": plandaki bicimde soru listesi} ya da None; config/siparis_yeni.json'da "acik" ve "<urun>_acik": true."""
    P = A.PLAN
    if not P.get("sorular"):
        return []
    yol = Path(kok, "scripts", "siparis_yeni", "girdi.py")
    if not yol.is_file():
        return ["siparis girdisi yok"]
    spec = importlib.util.spec_from_file_location("siparis_girdi", yol)
    G = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(yol.parent))
    try:
        spec.loader.exec_module(G)
    finally:
        sys.path.remove(str(yol.parent))
    x = G.ozel_dijital(lid) if hasattr(G, "ozel_dijital") else None
    if not x or x.get("urun") != P["urun"]:
        return ["siparis sistemi bu urunu tanimiyor"]
    kotu = [f"siparis anahtari ({a}) kapali" for a in ("acik", f"{P['urun']}_acik") if G.acik(a) is not True]
    if A.soru_ozeti(x.get("sorular") or []) != A.soru_ozeti(P["sorular"]):
        kotu.append("sorular siparis sistemindekiyle ayni degil")
    return kotu


def kimlik_kapisi(api, shop, lid, d):
    """Degisim yapilmissa taslaktaki gorseller tam bizim yazdiklarimiz, eski dosyalardan da hicbiri kalmamis olmali (alt metin, ad ve bayt ayni kalsa da)."""
    g = d.get("degisim")
    if not g:
        return
    canli = [x.get("listing_image_id") for x in A.gorseller(api.get(f"/listings/{lid}", params={"includes": "images"}))]
    if canli != beklenen_kimlik(g["gorsel"]):
        A.dur(f"{lid} gorselleri bizim yazdiklarimiz degil; yayin yok; {DURUM_IPUCU}")
    simdi, once = {x.get("listing_file_id") for x in dosya_kayitlari(api, shop, lid, len(A.PLAN["dosyalar"]))}, set(g["dosya"]["eski"])
    if simdi & once if g["dosya"]["degisecek"] else simdi != once:          # siparise ozel urunde ikisi de bos
        A.dur(f"{lid} dosyalari bizim yazdiklarimiz degil; yayin yok; {DURUM_IPUCU}")


def onay_gecerli(o):
    """{"onay": 'Serdar 24 Ara 2026 10:00: "sozu"', "eksik": []}: gecerli ve gelecekte olmayan tarih, ornekteki "sozu" degil, eksik kalmamis.
    Sozun anlamini denetlemez: asil kapi Serdar'in GitHub onayidir."""
    if not isinstance(o, dict) or set(o) != {"onay", "eksik"} or not isinstance(o["onay"], str) or o["eksik"] != []:
        return False
    m = re.fullmatch(ONAY_BICIM, o["onay"])
    if not m or m[2] not in AYLAR or m[6].strip().lower() in ("", "sozu", "sözü"):
        return False
    try:
        t = datetime.datetime(int(m[3]), AYLAR.index(m[2]) + 1, int(m[1]), int(m[4]), int(m[5]))
    except ValueError:
        return False
    return t <= datetime.datetime.now() + datetime.timedelta(hours=4)          # Serdar'in saati, makine UTC


@contextlib.contextmanager
def yarim_alarmi(api, lid):
    """Onayli yayin kosusunda bekci yok (Serdar 24 Ara): yayin istegi daha gitmeden is durursa ve ilan taslak degilse yarim haliyle yayinda olabilir; yalniz haber yazilir."""
    try:
        yield
    except BaseException:                                      # ag kopmasi SystemExit degildir
        if E._bekci_oku_inat(api, lid) != "draft":
            E.log(f"::error title=YARIM ILAN YAYINDA OLABILIR::{lid} yayin istegi gonderilmeden taslak olmaktan cikti: eski metin, belki yarim gorseller. Serdar'a HEMEN haber ver, ilan elle kapatilmali")
        raise


def yayin(api, shop, h, eski, ara, son, medya, yedek, durum_yol, out):
    """eski: taslagin bugunku plani; ara: eski metin + yeni gorsel / dosya; son: yayindaki hal. Butun kapilar ilk yazimdan ONCE; yayin tek PATCH cagrisi (5xx'te ortak istemci ayni govdeyi yeniden gonderir)."""
    A.PLAN = son
    o = son.get("yayin")
    if not onay_gecerli(o):
        A.dur(f"_yeni.json'da bu urunun yayin onayi yok ya da eksikler bitmedi: {o}")
    d = A.durum_oku(durum_yol)
    lid = str(d.get("listing_id") or A.dur("durum dosyasi yok: taslak acilmamis"))
    kotu = siparis_hazir(lid)
    if kotu:
        A.dur(f"siparis sistemi hazir degil: {kotu}; yayin yok")
    if E.metin_yasak_kapisi("PATCH", f"/shops/{shop}/listings/{lid}", data=dict(yayin_govde(), alt_text=" ".join(g["alt"] for g in son["gorseller"]), question_text=son.get("sorular", [])), mod="ENGEL"):
        A.dur("yayin metninde yasak ya da baglamli ifade var")
    if INDIRME not in son["aciklama"]:
        A.dur("aciklamada ortak indirme cumlesi birebir yok (standart/ILAN_METNI/OKU.md)")
    linkler(api)
    nd, L = len(son["dosyalar"]), api.get(f"/listings/{lid}") or {}
    if d.get("yayin_deneme") and L.get("state") == "active":        # onceki kosu yayinladi, cevap ya da kontrol yarida kaldi: yalniz geri okunur
        return kontrol_yaz(api, shop, lid, h, out, yuklenen=nd, durum="active", ad="YAYIN.json")
    if L.get("state") != "draft":
        A.dur(f"{lid} taslak degil: {L.get('state')}; " + ("ilan pasif (kendiliginden yayina cikinca kapatilmis olabilir): docs/YAYIN_KILIDI.md, Pasif kalan ilan" if L.get("state") == "inactive"
              else f"yayini bu arac yaptiysa {DURUM_IPUCU}"))
    g = d.get("degisim") or {}
    if g and not g.get("tamam") and g["ozet"] != plan_ozeti(ara):
        A.dur("yarim kalmis baska bir gorsel / dosya degisimi var; once onun listesiyle tamamlanir")
    degisecek = taslak_ozeti(d) != plan_ozeti(ara)
    if degisecek and plan_ozeti(ara) == plan_ozeti(eski):
        ozet_dur(d)
    if degisecek and ara["dosyalar"] != eski["dosyalar"] and not DOSYA_OLCULDU:
        A.dur("indirme dosyalari degisecek ve dosya degisimi gercek Etsy'de henuz olculmedi: once --mod degistir, sonucu okunduktan sonra yayin")
    gerek = yayin_istek(d, eski, ara, son) + E.KOTA_SINIRI
    if api.remaining is None or int(api.remaining) < gerek:
        A.dur(f"kalan kota {api.remaining} < {gerek}")
    with yarim_alarmi(api, lid):
        if degisecek:
            A.PLAN = ara
            if not degistir(api, shop, h, eski, ara, medya, yedek, durum_yol, out):
                A.dur(f"{lid} gorsel / dosya degisimi temiz bitmedi; yayin istegi gonderilmedi")
            d = A.durum_oku(durum_yol)
        A.PLAN = dict(ara, aciklama_yayin=son["aciklama"])
        for b in dict.fromkeys((ara["baslik"], son["baslik"])):
            ayni = A.ayni_baslik(api, shop, b)
            if ayni != [(lid, "draft")]:
                A.dur(f"bu baslik ya da aciklamada tek taslak yok: {ayni}; yayin yok")
        kimlik_kapisi(api, shop, lid, d)
        S.film_yukle.durum = durum_yol
        if ara.get("film") and not S.film_tamam(S.filmler(api, lid)):
            A.dur("taslaktaki film bizim yukledigimiz hazir film degil; yayin yok")
        if not kontrol_yaz(api, shop, lid, h, out, yuklenen=nd):
            A.dur("taslak kontrolu temiz degil; yayin yok")
        if son["fiyat"] != ara["fiyat"]:                           # butun taslak kapilari eski fiyatla gecti: dogru ilan, dogru hal
            d = dict(d, fiyat_yazim=son["fiyat"])
            degisim_yaz(durum_yol, d)                              # yazimdan ONCE: cevap kaybolursa sonraki kosu taslaktaki yeni fiyati beklenen sayar
            fiyat_yaz(api, lid, ara["fiyat"], son["fiyat"])
            A.PLAN = dict(A.PLAN, fiyat=son["fiyat"])
            if not kontrol_yaz(api, shop, lid, h, out, yuklenen=nd):
                A.dur("fiyat yazildiktan sonra taslak kontrolu temiz degil; yayin yok")
    A.PLAN = dict(son, yayin_bolum=h.get("bolum_yayin"))
    degisim_yaz(durum_yol, dict(d, yayin_deneme=True, yayin_saat=int(time.time())))              # istekten ONCE: cevap kaybolursa sonraki kosu yayindaki hali bununla beklenen sayar
    api.lid, api.yayin_izni = lid, True
    try:
        api.patch(f"/shops/{shop}/listings/{lid}", {"state": "active", "title": son["baslik"], "description": son["aciklama"], "tags": ",".join(son["etiketler"]), **({"shop_section_id": h["bolum_yayin"]} if h.get("bolum_yayin") else {})})
    except SystemExit as e:
        api.yayin_izni = False
        if E.istek_islenmedi(e) and all([time.sleep(A.BEKLE_SN) or E._bekci_oku(api, lid) == "draft" for _ in range(2)]):      # kesin ret ve ilan gercekten taslak (onceki deneme islenmis, okuma bayat olabilir); yoksa kayit durur
            degisim_yaz(durum_yol, d)
        raise
    finally:
        api.yayin_izni = False
    A.PLAN = son
    if h.get("bolum_yayin"):                                       # gonderilen bolum geri okunur; eski bolum artik kabul degil
        h = dict(h, bolum_kabul=(h["bolum_yayin"],))
    ok = kontrol_yaz(api, shop, lid, h, out, yuklenen=nd, durum="active", ad="YAYIN.json")
    E.log(f"{'YAYINDA' if ok else '::error::YAYIN KONTROLU TEMIZ DEGIL'}: https://www.etsy.com/listing/{lid}")
    return ok


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--urun", required=True, choices=URUNLER)
    ap.add_argument("--mod", required=True, choices=["oku", "taslak", "kontrol", "degistir", "yayin"])
    ap.add_argument("--confirm", default="")
    ap.add_argument("--medya", default="_medya")
    ap.add_argument("--eski", default="_eski", help="degistir / yayin: taslaktaki bugunku gorsel ve dosyalarin yedegi")
    ap.add_argument("--durum", default="_work/DURUM.json")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    if a.confirm != ONAY.get(a.mod, a.confirm):
        A.dur(f"--mod {a.mod} icin --confirm {ONAY[a.mod]}")
    y = yeni_liste(a.urun) if a.mod in ("degistir", "yayin", "kontrol") else None
    if y is None and a.mod in ("degistir", "yayin"):
        A.dur(f"dijital_{a.urun}_yeni.json yok")
    son, ara, eski = plan_kur(a.urun, y), plan_kur(a.urun, ayikla(y, MEDYA)), plan_kur(a.urun)          # A.PLAN = eski
    key, sec, shop = (os.environ[k] for k in ("ETSY_API_KEY", "ETSY_SHARED_SECRET", "ETSY_SHOP_ID"))
    E.mask(key)
    E.mask(sec)
    store = E.TokenStore(os.environ["TOKEN_FILE"], key, sec)
    if store.needs_refresh():
        store.refresh()
    api = Istemci(store)
    api.yayin_modu = a.mod == "yayin"
    if a.mod == "oku":
        return 0 if oku(api, shop, a.out) else 1
    h = hedef(api, shop)
    d = A.durum_oku(a.durum)
    if "fiyat" in (y or {}) and d.get("fiyat_yazim") == y["fiyat"] and A.fiyat((api.get(f"/listings/{d.get('listing_id')}") or {}).get("price") or 0) == y["fiyat"]:
        ara["fiyat"] = eski["fiyat"] = y["fiyat"]          # onceki yayin kosusu taslaga fiyati yazdi, yayin yarida kaldi: beklenen fiyat yenisi (A.PLAN = eski: ayni nesne)

    def bekci():
        d = A.durum_oku(a.durum)
        return E.taslak_bekcisi(api, shop, d.get("listing_id"), kapat=not d.get("yayin_deneme"))
    if a.mod == "taslak":
        linkler(api)
        with bekci():                                          # taslak kendiliginden yayina cikarsa hemen kapatilir; onayli yayin modunda bekci yok
            return 0 if taslak(api, shop, h, a.medya, a.durum, a.out) else 1
    if a.mod == "degistir":
        A.PLAN = ara
        with bekci():
            return 0 if degistir(api, shop, h, eski, ara, a.medya, a.eski, a.durum, a.out) else 1
    if a.mod == "yayin":
        return 0 if yayin(api, shop, h, eski, ara, son, a.medya, a.eski, a.durum, a.out) else 1
    d = A.durum_oku(a.durum)
    lid, durum = d.get("listing_id") or A.dur("durum dosyasi yok: taslak acilmamis"), "draft"
    yarim = bool(d.get("degisim")) and not d["degisim"].get("tamam")          # alt metinler ayni kalmissa yarim degisim baska alanda gorunmez
    if d.get("yayin_deneme") and (api.get(f"/listings/{lid}") or {}).get("state") == "active":        # yayin istegi hic gonderilmemis ilan "active" ise FAIL
        A.PLAN, durum = son, "active"
    elif taslak_ozeti(d) == plan_ozeti(ara):                       # degisim bitmis (ya da yok): taslak yeni listeyle karsilastirilir
        A.PLAN = ara
    if "fiyat" in (y or {}) and durum == "draft":                # yayin kosusundan once kuru deneme: envanter bicimi gercek ilanda okunur (yazmaz)
        E.log(f"ENVANTER HAM: {json.dumps(api.get(f'/listings/{lid}/inventory'))[:3000]}")
        E.log(f"ENVANTER (yalniz okuma): fiyat, ilan fiyati, hazirlik = {fiyat_oku(api, lid, A.PLAN['fiyat'], y['fiyat'])}; yayinda {y['fiyat']} USD yazilacak")
    return 0 if kontrol_yaz(api, shop, lid, h, a.out, yuklenen=len(A.PLAN["dosyalar"]) if d.get("dosya") else 0, durum=durum, yarim=yarim) else 1


if __name__ == "__main__":
    sys.exit(main())
