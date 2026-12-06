#!/usr/bin/env python3
"""DIJITAL 77 ILAN (Faz 1, Serdar 6 Ara 2026 "ok", KARARLAR_20261206_117): 77 fiziksel poster ilaninin dijital kopyasi.
Pilot dijital ilan 4633685425 (elle acildi) = fiziksel 4570140539 (ARIES_TAURUS) kopyasi; 77 = pod78_ids.csv eksi ARIES_TAURUS.

Modlar (varsayilan KURU: ag yok, Etsy yok):
  (bayraksiz)     77 cift icin baslik / aciklama / istek tahmini -> artifacts/dijital77_kuru.json (yalniz ilan meta verisi)
  --pilot-get     SALT OKUMA: pilot dijital + fiziksel ilanin tum alanlari, personalization, images, properties, video, bolumler
  --tek <fiz_id> --yaz     1 TASLAK (state draft; etkinlestirme YOK)
  --parti --yaz            siradaki 3 cift (durum dosyasindan), ilk FAIL'de DUR
  --etkinlestir <taslak_id> --yaz   AYRI bayrak; ayrica ortam DIJITAL77_ETKINLESTIR_ONAY=<taslak_id> (Serdar onayi) olmadan YASAK
Ceviri YAZILMAZ (Merkez 6 Ara): izin listesinde ceviri ucu yok. Etsy Ads ve "How is this digital content created" icin API alani
YOK (oas 3.0.0 tarandi, 6 Ara): ikisi ELLE. Bu fazda Etsy'ye yazim yok; --yaz yalniz Faz 2'de ayri onayla kosulur.
Ortam (yalniz salt okuma / yazim): ETSY_API_KEY, ETSY_SHARED_SECRET, ETSY_SHOP_ID, TOKEN_FILE
"""
import argparse
import csv
import hashlib
import html
import time
import json
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import requests  # noqa: E402  (yalniz CDN gorsel / video INDIRME; Etsy yazimi etsy_common uzerinden)
import etsy_common as E  # noqa: E402
from etsy_common import ARTWORK_NOTE, KOTA_SINIRI, Etsy, TokenStore, artwork_kabul, beyan_var, log, mask  # noqa: E402

KOK = Path(__file__).resolve().parents[2]
CSV_YOL = KOK / "data/pod/pod78_ids.csv"
PILOT_FIZ, PILOT_DIJ = "4570140539", "4633685425"
BOLUM_AD = "Zodiac Couple Printable"
FIYAT = "9.90"
BASLIK_MAX = 140
RENKLER = ["Midnight Blue", "Deep Black", "Pure White", "Champagne Ivory", "Warm Parchment"]
BOYUTLAR = ["5x7 in", "8x10 in", "11x14 in", "12x16 in", "12x18 in", "16x20 in", "16x24 in", "18x24 in", "20x30 in",
            "24x30 in", "24x36 in", "A4", "A3", "A2"]
GORSEL_SAYISI = 10          # pilot (Merkez gozlemi)
OZ_PROP_SAYISI = 8          # TAHMIN: fizikselden kopyalanacak nitelik sayisi (--pilot-get / --tek ilk okumada olculur)
WHEN_MADE_IZIN = {"made_to_order", "2020_2026"}      # oas 3.0.0 enum alt kumesi; made-to-order alani pilot GET ile dogrulanir
EXTRA_IZIN = {"readiness_state_id", "processing_min", "processing_max", "return_policy_id", "is_taxable", "shipping_profile_id"}
AYAR_VARSAYILAN = {         # Faz 2 pilot GET sonucuna gore --ayar dosyasiyla ezilir (made-to-order alani KANITSIZ)
    "type": "download", "when_made": "made_to_order", "who_made": "i_did", "is_supply": "false", "should_auto_renew": "true",
    "quantity": 998, "price": FIYAT, "extra": {"return_policy_id": 1}}                  # extra: ek createDraftListing alanlari (or. readiness_state_id)

ACIKLAMA = """Personalized {KONU} couple wall art as a digital file: two zodiac signs joined into one hand-drawn symbol, with two names and a short message. Print it at home or at a local print shop. {HEDIYE} for birthdays, anniversaries, weddings, Valentine's Day, Mother's Day and Father's Day.

WHY BUY THIS FILE?
⭐ Our own design: every symbol drawn by hand for our Etsy shop.
⭐ Made for two: two names and a short message.
⭐ For any pair you love: partners, a parent and child, siblings, a grandparent and grandchild, best friends, any two relatives, or you and your pet.

HOW TO ORDER
⭐ Choose your color and size.
⭐ Type one name for each sign and your message.
Names: up to 11 letters, A to Z only, printed in capitals. Message: up to 35 characters, printed as you type it, no emoji. Please check your spelling.

PREVIEW AND DELIVERY
We send a preview via Etsy Messages within 12 hours. Ask for changes to names, message, color or size before you approve. After you approve, your file is ready to download from your Etsy Purchases within 12 hours. No reply within 48 hours? We send the file as shown in the preview.

YOUR FILE
⭐ One high resolution JPG, 300 dpi at the size you choose.
⭐ Nothing is shipped. For personal use only.
⭐ The gold look is a printed color, not metallic foil. Colors may vary by screen and printer.

RETURNS
Digital files can't be returned once delivered. Ask for changes before you approve your preview.

ARTWORK NOTE
""" + ARTWORK_NOTE["en"]


def ciftler():
    """pod78_ids.csv -> [(fiz_id, cift, A, B)] eksi pilot. Dosya yoksa / sayi 77 degilse DUR."""
    rows = [(r["listing_id"].strip(), r["cift"].strip(), r["a"].strip(), r["b"].strip())
            for r in csv.DictReader(open(CSV_YOL, encoding="utf-8"))]
    rows = [r for r in rows if r[0] != PILOT_FIZ]
    if len(rows) != 77 or len({r[0] for r in rows}) != 77:
        raise SystemExit(f"DUR: cift sayisi {len(rows)} != 77 (kaynak {CSV_YOL.name})")
    return rows


def baslik(a, b):
    """Pilot kalibi; ayni burcta tekil. 140'i asarsa SONDAN parca dusurulur (", Two Names" sonra ", Anniversary Gift"); yine asarsa DUR."""
    konu = a if a == b else f"{a} and {b}"
    gift = f"{a} Gift" if a == b else f"{a} Gift, {b} Gift"
    parcalar = [f"{konu} Couple Wall Art Digital File", "Personalized Zodiac Printable", gift, "Anniversary Gift", "Two Names"]
    for kes in (0, 1, 2):
        t = ", ".join(parcalar[:len(parcalar) - kes])
        if len(t) <= BASLIK_MAX:
            return t, kes
    raise SystemExit(f"DUR: baslik {BASLIK_MAX} karakteri asiyor: {a} {b}")


def aciklama(a, b):
    if a == b:
        konu, hediye = a, f"A meaningful {a} gift"
    else:
        konu, hediye = f"{a} and {b}", f"A meaningful {a} gift or {b} gift"
    return ACIKLAMA.replace("{KONU}", konu).replace("{HEDIYE}", hediye)


def kisisel_sorular():
    """5 zorunlu soru, PILOT SIRASI VE METINLERI (pilot-get 6 Ara, kosu 47697150353): Color, Size (dropdown), Left name, Right name,
    Your message. oas 3.0.0: dropdown'da instructions YOK, secenek adi <= 20, soru metni <= 45."""
    ad = "Up to 11 letters. Printed in capitals."
    q = [dict(question_type="dropdown", question_text="Color", required=True, options=[dict(label=x) for x in RENKLER]),
         dict(question_type="dropdown", question_text="Size", required=True, options=[dict(label=x) for x in BOYUTLAR]),
         dict(question_type="text_input", question_text="Left name", instructions=ad, required=True, max_allowed_characters=11),
         dict(question_type="text_input", question_text="Right name", instructions=ad, required=True, max_allowed_characters=11),
         dict(question_type="text_input", question_text="Your message", required=True, max_allowed_characters=35,
              instructions="Up to 35 characters, including spaces. Printed as you type it. No emoji.")]
    for x in q:
        if not 1 <= len(x["question_text"]) <= 45 or any(len(o["label"]) > 20 for o in x.get("options", [])):
            raise SystemExit(f"DUR: kisisellestirme sorusu sinir disi: {x['question_text']}")
        if x["question_type"] == "dropdown" and "instructions" in x:
            raise SystemExit("DUR: dropdown sorusunda instructions olmaz")
    if len(q) > 5:
        raise SystemExit("DUR: en fazla 5 soru")
    return q


def istek_tahmini(gorsel_bagla=False, video=True, n_props=OZ_PROP_SAYISI, n_gorsel=GORSEL_SAYISI):
    """TAHMIN (olcum degil; Faz 2 pilotta olculur): fiziksel GET + properties GET + taslak tekrar kontrolu GET + createDraft + gorsel yukleme
    + video + personalization + nitelik PUT + son geri okuma. Bolum GET sayilir; n_props okunmus nitelik sayisi (kuruda TAHMIN 8);
    sayfalama (taslak > 100) ve 5xx/401 yeniden gonderimleri dahil DEGIL (sert taban 10 korur)."""
    d = dict(fiz_get=1, prop_get=1, bolum_get=1, taslak_tekrar_get=1, olustur=1, gorsel=0 if gorsel_bagla else n_gorsel,
             video=1 if video else 0, kisisel=1, nitelik_put=n_props, geri_okuma=2)
    d["toplam"] = sum(d.values())
    return d


def kota_kapisi(api, tahmin):
    """Ilan basina: kalan >= tahmini istek + KOTA_SINIRI (10). kalan bilinmiyorsa (ilk yanit yok) DUR."""
    if api.remaining is None:
        raise SystemExit("DUR: kota kapisi: kalan kota bilinmiyor (ilk okuma gerekli); ilan baslamadi")
    if int(api.remaining) < int(tahmin) + KOTA_SINIRI:
        raise SystemExit(f"DUR: kota kapisi: kalan {api.remaining} < tahmin {tahmin} + {KOTA_SINIRI}; ilan baslamadi")


class Kilitli(Etsy):
    """Yazma izin listesi: yalniz bu ilanin taslagi. Ceviri, PATCH(state=active), DELETE, canli fiziksel ilana yazma YOK.
    Hem _call (get disi) hem post_file buradan gecer; kapilar (AI beyan, metin, RU) super ile aynen calisir."""
    lid = None
    olustur_izni = False
    etkinlestir_id = None
    etkinlestir_ids = frozenset()      # etkinlestir-hepsi: geri okumasi temiz cikan taslak idleri (tek tek eklenir)

    def _izin(self, method, path, data=None, json_body=None):
        m = str(method).upper()
        if m in ("GET", "HEAD", "OPTIONS"):
            return
        lid = str(self.lid or "")
        yol = str(path)
        ok = False
        if self.olustur_izni and m == "POST" and re.fullmatch(r"/shops/\d+/listings", yol):
            ok = True
        elif lid and lid not in (PILOT_FIZ, PILOT_DIJ):
            ok = (m == "POST" and re.fullmatch(rf"/shops/\d+/listings/{lid}/(images|videos)", yol)) \
                or (m == "POST" and re.fullmatch(rf"/shops/\d+/listings/{lid}/personalization\?supports_multiple_personalization_questions=true", yol)) \
                or (m == "PUT" and re.fullmatch(rf"/shops/\d+/listings/{lid}/properties/\d+", yol))
        if not ok and m == "PATCH" and lid and lid not in (PILOT_FIZ, PILOT_DIJ) and re.fullmatch(rf"/shops/\d+/listings/{lid}", yol):
            ok = (json_body or data) == {"state": "inactive"}                                   # acil durum
            if (json_body or data) == {"state": "active"}:
                izinli = (bool(self.etkinlestir_id) and str(self.etkinlestir_id) == lid and os.environ.get("DIJITAL77_ETKINLESTIR_ONAY") == lid) \
                    or (lid in self.etkinlestir_ids and os.environ.get("DIJITAL77_YAYIN_ONAY") == "DIJITAL77_YAYIN")
                ok = izinli
        if not ok:
            raise SystemExit(f"YASAK yazma: {m} {yol}")

    def _call(self, method, path, params=None, data=None, ok404=False, json_body=None, tek=False):
        self._izin(method, path, data, json_body)
        return super()._call(method, path, params=params, data=data, ok404=ok404, json_body=json_body, tek=tek)

    def post_file(self, path, files, data=None, tekrar=3):
        self._izin("POST", path)
        return super().post_file(path, files, data=data, tekrar=tekrar)


def govde(fiz, bolum_id, ayar, gorsel_bagla, baslik_, aciklama_):
    b = {"quantity": ayar["quantity"], "title": baslik_, "description": aciklama_, "price": ayar["price"],
         "who_made": ayar["who_made"], "when_made": ayar["when_made"], "is_supply": ayar["is_supply"], "type": ayar["type"],
         "should_auto_renew": ayar["should_auto_renew"], "taxonomy_id": fiz["taxonomy_id"], "shop_section_id": bolum_id,
         "tags": ",".join(fiz["tags"])}      # materials YOK: pilot dijital ilanda bos (pilot-get 6 Ara); fiziksel 'matte art paper, ink' kopyalanmaz
    if gorsel_bagla:
        b["image_ids"] = ",".join(str(x["listing_image_id"]) for x in sorted(fiz["images"], key=lambda x: x["rank"]))
    ekstra = ayar.get("extra") or {}
    yasak = set(ekstra) - EXTRA_IZIN
    if yasak:
        raise SystemExit(f"DUR: ayar.extra izinsiz alan {sorted(yasak)}")
    b.update(ekstra)
    return {k: v for k, v in b.items() if v not in (None, "")}


def kuru(cikti):
    rows, kes = [], 0
    for fid, cift, a, b in ciftler():
        t, k_ = baslik(a, b)
        d = aciklama(a, b)
        with artwork_kabul():
            artwork_var = beyan_var(d, "en")
        if not artwork_var or beyan_var(d, "en"):        # kapsam disinda (baglamsiz) beyan SAYILMAMALI (AI cumlesi yok)
            raise SystemExit(f"DUR: {cift} aciklama ARTWORK NOTE kapsam kontrolu")
        kes += k_ > 0
        rows.append(dict(fiziksel_id=fid, cift=cift, baslik=t, baslik_uzunluk=len(t), baslik_kisaltma=k_, aciklama_uzunluk=len(d),
                         aciklama_sha12=hashlib.sha256(d.encode()).hexdigest()[:12], etiket_kaynagi="fiziksel ilan GET (13 etiket kopya)",
                         istek_tahmini=istek_tahmini()["toplam"], istek_tahmini_gorsel_bagla=istek_tahmini(True)["toplam"]))
    ozet = dict(satir=len(rows), baslik_max=max(r["baslik_uzunluk"] for r in rows), baslik_140_asan=sum(r["baslik_uzunluk"] > BASLIK_MAX for r in rows),
                baslik_kisaltilan=kes, toplam_istek_tahmini=sum(r["istek_tahmini"] for r in rows),
                toplam_istek_tahmini_gorsel_bagla=sum(r["istek_tahmini_gorsel_bagla"] for r in rows),
                istek_dokumu=istek_tahmini(), kaynak="istek sayilari TAHMIN (olcum Faz 2 pilot); baslik / aciklama sablon (gorev metni)")
    Path(cikti).parent.mkdir(parents=True, exist_ok=True)
    Path(cikti).write_text(json.dumps(dict(ozet=ozet, ilanlar=rows), ensure_ascii=False, indent=1), encoding="utf-8")
    return ozet


def kur_api(kilitli=True):
    k, s = os.environ.get("ETSY_API_KEY", ""), os.environ.get("ETSY_SHARED_SECRET", "")
    mask(k); mask(s)
    store = TokenStore(os.environ["TOKEN_FILE"], k, s)
    if store.needs_refresh():
        store.refresh()
    return (Kilitli if kilitli else Etsy)(store), os.environ["ETSY_SHOP_ID"]


def pilot_get(out):
    """SALT OKUMA (Faz 2). Kilitli istemci: lid / olustur_izni yok -> her yazma YASAK (yalniz GET gider).
    Cikti yalniz ilan meta verisi (ilan verisi herkese acik). Iki ilanin skaler alan farki 'fark' anahtarinda."""
    api, shop = kur_api(kilitli=True)
    sonuc = {}
    for ad, lid in (("dijital", PILOT_DIJ), ("fiziksel", PILOT_FIZ)):
        sonuc[ad] = {"ilan": api.get(f"/listings/{lid}", params={"includes": "images,videos,personalization"}),
                     "kisisel": api.get(f"/listings/{lid}/personalization", ok404=True),
                     "properties": api.get(f"/shops/{shop}/listings/{lid}/properties"),
                     "inventory": api.get(f"/listings/{lid}/inventory", ok404=True)}
    sonuc["bolumler"] = api.get(f"/shops/{shop}/sections")
    sonuc["fark"] = fark(sonuc["dijital"]["ilan"], sonuc["fiziksel"]["ilan"])
    sonuc["istek_sayisi"] = api.calls
    Path(out).parent.mkdir(parents=True, exist_ok=True)
    Path(out).write_text(json.dumps(sonuc, ensure_ascii=False, indent=1), encoding="utf-8")
    log(f"pilot-get yazildi: {out} | istek {api.calls} | kalan kota {api.remaining} | fark alanlari: {sorted(sonuc['fark'])}")


def fark(d, f):
    """Iki ilan govdesinde (ust duzey) farkli alanlar: {alan: [dijital, fiziksel]}; uzun deger / liste ozetlenir (uzunluk)."""
    ozet = lambda v: v if isinstance(v, (int, float, bool, type(None))) or (isinstance(v, str) and len(v) <= 80) \
        else f"<{type(v).__name__} uzunluk {len(v)}>"
    return {k_: [ozet(d.get(k_)), ozet(f.get(k_))] for k_ in sorted(set(d) | set(f)) if d.get(k_) != f.get(k_)}


def ayar_oku(yol):
    """--ayar JSON: yalniz AYAR_VARSAYILAN anahtarlari (extra'nin icinde yalniz EXTRA_IZIN, govde() denetler)."""
    ayar = dict(AYAR_VARSAYILAN)
    if yol:
        ek = json.loads(Path(yol).read_text(encoding="utf-8"))
        yasak = set(ek) - set(AYAR_VARSAYILAN)
        if yasak:
            raise SystemExit(f"DUR: ayar izinsiz anahtar {sorted(yasak)}")
        ayar.update(ek)
    sabit = {"type": "download", "who_made": "i_did", "is_supply": "false", "should_auto_renew": "true", "price": FIYAT}
    if not isinstance(ayar.get("extra"), dict):
        raise SystemExit("DUR: extra sozluk olmali")
    if ayar["extra"].get("return_policy_id", 1) != 1:
        raise SystemExit("DUR: return_policy_id pilotta 1 (fiziksel degeri kopyalanmaz)")
    kotu = [k_ for k_, v in sabit.items() if ayar.get(k_) != v]
    if kotu:
        raise SystemExit(f"DUR: ayar degeri sabit olmali {kotu}")
    if ayar.get("when_made") not in WHEN_MADE_IZIN:
        raise SystemExit(f"DUR: when_made {ayar.get('when_made')!r} izinli degil {sorted(WHEN_MADE_IZIN)}")
    if not isinstance(ayar.get("quantity"), int) or not 1 <= ayar["quantity"] <= 999:
        raise SystemExit("DUR: quantity 1..999 tam sayi olmali")
    if not isinstance(ayar.get("extra"), dict):
        raise SystemExit("DUR: extra sozluk olmali")
    return ayar


def cdn(url):
    """Yalniz https://*.etsystatic.com (gorsel / video CDN); baska konak DUR."""
    m = re.fullmatch(r"https://([a-z0-9.-]+)/\S+", str(url or ""))
    if not (m and (m.group(1) == "etsystatic.com" or m.group(1).endswith(".etsystatic.com"))):
        raise SystemExit(f"DUR: CDN adresi etsystatic.com disinda: {str(url)[:60]}")
    return url


def taslak_var(api, shop, t):
    """Ayni baslikli taslak var mi: offset ile TUM taslaklar (sayfa 100)."""
    off = 0
    while True:
        r = (api.get(f"/shops/{shop}/listings", params={"state": "draft", "limit": 100, "offset": off}) or {}).get("results") or []
        if any(x.get("title") == t for x in r):
            return True
        if len(r) < 100:
            return False
        off += 100


DURUMLAR = ("draft", "active", "inactive", "expired", "sold_out")


def mevcut_basliklar(api, shop):
    """{baslik: durum}: magazadaki TUM durumlardaki (taslak, yayinda, pasif, suresi dolmus, tukenmis) ilan basliklari (cift ilan korumasi).
    Sayfa 100 + offset; her durumda okunan ilan sayisi yanittaki `count`'a ESIT olmali (kesik okuma = DUR; CLAUDE.md 7 Kas olcumu:
    Etsy bazi uclarda sayfayi keser) ve `count` yoksa DUR."""
    out = {}
    for st in DURUMLAR:
        off, okunan, toplam = 0, 0, None
        while True:
            j = api.get(f"/shops/{shop}/listings", params={"state": st, "limit": 100, "offset": off}) or {}
            r = j.get("results") or []
            if toplam is None:
                toplam = j.get("count")
                if not isinstance(toplam, int):
                    raise SystemExit(f"DUR: {st} listesi yanitinda count yok; kesik okuma kontrol edilemez")
            for x in r:
                out.setdefault(x.get("title"), st)
            okunan += len(r)
            if len(r) < 100:        # son (kisa / bos) sayfa; count'tan FAZLA ya da AZ okunursa asagida DUR
                break
            off += len(r)
        if okunan != toplam:
            raise SystemExit(f"DUR: {st} listesi kesik okundu: {okunan} / count {toplam}")
    return out


class DurumDeposu:
    """fiziksel_id -> taslak_id (yarim dahil) ve .tamam.json (geri okumasi temiz). Onceki kosularin dosyalari (Drive TEMP/DIJITAL77_FAZ2
    altindan inen durum*.json) birlestirilir; yeni kayitlar yalniz bu kosunun dosyasina yazilir."""
    def __init__(self, yol, onceki=None):
        self.yol = Path(yol)
        self.tamam_yol = Path(str(yol).replace(".json", "") + ".tamam.json")
        self.bitti, self.tamam_ = {}, {}
        if onceki and Path(onceki).is_dir():
            for f in sorted(Path(onceki).rglob("durum*.json")):
                try:
                    d = json.loads(f.read_text(encoding="utf-8"))
                except ValueError:
                    raise SystemExit(f"DUR: onceki durum dosyasi okunamadi: {f.name}")
                if not isinstance(d, dict) or not all(isinstance(v, str) for v in d.values()):
                    raise SystemExit(f"DUR: onceki durum dosyasi bicimi gecersiz: {f.name}")
                hedef_ = self.tamam_ if f.name.endswith(".tamam.json") else self.bitti
                for fid_, lid_ in d.items():
                    if hedef_.get(fid_) not in (None, lid_):
                        raise SystemExit(f"DUR: {fid_} icin onceki durum dosyalarinda farkli taslak id'leri ({hedef_[fid_]} / {lid_}); cift taslak olabilir")
                hedef_.update(d)
        for f, hedef in ((self.yol, self.bitti), (self.tamam_yol, self.tamam_)):
            if f.exists():
                hedef.update(json.loads(f.read_text(encoding="utf-8")))

    def _yaz(self, yol, d):
        yol.parent.mkdir(parents=True, exist_ok=True)
        yol.write_text(json.dumps(d, indent=1), encoding="utf-8")

    def yarim(self, fid, lid):
        if self.bitti.get(fid) not in (None, lid):
            raise SystemExit(f"DUR: {fid} icin durumda baska taslak id var ({self.bitti[fid]} != {lid}); cift taslak olabilir")
        self.bitti[fid] = lid
        self._yaz(self.yol, {k: v for k, v in self.bitti.items()})

    def yarim_liste(self):
        """Durumda olup TAMAM olmayan (yarim kalmis) fiziksel idler."""
        return sorted(f for f in self.bitti if f not in self.tamam_)

    def tamam(self, fid, lid):
        if self.bitti.get(fid) not in (None, lid):
            raise SystemExit(f"DUR: {fid} icin durumda baska taslak id var ({self.bitti[fid]} != {lid})")
        self.bitti[fid] = lid; self.tamam_[fid] = lid
        self._yaz(self.yol, self.bitti); self._yaz(self.tamam_yol, self.tamam_)


def kisisel_esit(j, beklenen):
    """GET personalization yaniti beklenen sorularla (metin, tur, required, max, instructions, secenek etiketleri, SIRA) ayni mi."""
    if not (isinstance(j, dict) and isinstance(j.get("personalization_questions"), list)):
        return False
    got = [(x.get("question_text"), x.get("question_type"), bool(x.get("required")), x.get("max_allowed_characters"),
            x.get("instructions") or None, [o.get("label") for o in x.get("options") or []]) for x in j["personalization_questions"]]
    exp = [(x["question_text"], x["question_type"], bool(x["required"]), x.get("max_allowed_characters"),
            x.get("instructions") or None, [o["label"] for o in x.get("options") or []]) for x in beklenen]
    return got == exp


def kisisel_say(j):
    """GET personalization yanitindan soru sayisi (sema Faz 2 pilot GET ile dogrulanir; taninmayan sema -> -1 = FAIL)."""
    if isinstance(j, dict):
        for k_ in ("personalization_questions", "results", "questions"):
            if isinstance(j.get(k_), list):
                return len(j[k_])
    return -1


def ws(t):
    return re.sub(r"\s+", " ", str(t or "")).strip()


def geri_okuma(api, lid, fiz, bolum_id, t, ayar, video_n, aciklama_metni):
    """Taslagin canli geri okuma kontrolu (yazimdan sonra ve yayina almadan once): {kontrol: bool}."""
    L = api.get(f"/listings/{lid}", params={"includes": "images,videos"})
    Kj = api.get(f"/listings/{lid}/personalization")
    Lk = kisisel_say(Kj)
    fiyat = (L.get("price") or {})
    with artwork_kabul():
        artwork_var = beyan_var(L.get("description"), "en")
    kontrol = dict(state_draft=L.get("state") == "draft", baslik=L.get("title") == t, etiket=set(L.get("tags") or []) == set(fiz["tags"]) and len(L.get("tags") or []) == 13,
                   tur_download=(L.get("listing_type") or L.get("type")) == "download", when_made=L.get("when_made") == ayar["when_made"],
                   taxonomy=L.get("taxonomy_id") == fiz["taxonomy_id"],
                   who_made=L.get("who_made") == "i_did", is_supply=L.get("is_supply") is False,
                   auto_renew=bool(L.get("should_auto_renew")), bolum=L.get("shop_section_id") == bolum_id,
                   fiyat=abs(float(fiyat.get("amount") or 0) / max(int(fiyat.get("divisor") or 1), 1) - float(FIYAT)) < 0.005,
                   gorsel_sayisi=len(L.get("images") or []) == len(fiz["images"]), video_sayisi=len(L.get("videos") or []) == video_n,
                   kisisel_5=Lk == 5, kisisel_icerik=kisisel_esit(Kj, kisisel_sorular()),
                   pilot_alanlari=(L.get("quantity") == ayar["quantity"] and L.get("return_policy_id") == (ayar.get("extra") or {}).get("return_policy_id", L.get("return_policy_id"))
                                   and not L.get("materials") and L.get("shipping_profile_id") is None and not L.get("production_partners")),
                   aciklama_artwork_note=artwork_var, aciklama_esit=ws(html.unescape(L.get("description") or "")) == ws(aciklama_metni))
    return kontrol


def tek(api, shop, fiz_id, ayar, gorsel_bagla, kayit=None, mevcut=None, tamam=None):  # pragma: no cover - ag gerekir; sahte Etsy ile test_dijital77.py kosar
    satir = {r[0]: r for r in ciftler()}
    if fiz_id not in satir:
        raise SystemExit(f"DUR: {fiz_id} 77 listede yok")
    _, cift, a, b = satir[fiz_id]
    fiz = api.get(f"/listings/{fiz_id}", params={"includes": "images,videos"})
    if fiz.get("state") != "active" or len(fiz.get("tags") or []) != 13:
        raise SystemExit(f"DUR: fiziksel {fiz_id} state {fiz.get('state')} / etiket {len(fiz.get('tags') or [])}")
    props = (api.get(f"/shops/{shop}/listings/{fiz_id}/properties") or {}).get("results") or []
    video = (fiz.get("videos") or [])
    kota_kapisi(api, istek_tahmini(gorsel_bagla, bool(video), len(props), len(fiz.get("images") or []) or GORSEL_SAYISI)["toplam"])
    t, _ = baslik(a, b)
    # fizikselden kopyalanan etiket / malzeme METIN_KESIN'e karsi ENGEL modunda taranir (bagimsiz inceleme 7); eslesme = DUR
    E.metin_yasak_kapisi("POST", f"/shops/{shop}/listings", data={"title": t, "tags": ",".join(fiz["tags"])}, mod="ENGEL")
    bol = [x for x in (api.get(f"/shops/{shop}/sections") or {}).get("results") or [] if x.get("title") == BOLUM_AD]
    if len(bol) != 1:
        raise SystemExit(f"DUR: bolum '{BOLUM_AD}' {len(bol)} adet")
    if mevcut is not None:          # parti: tum durumlardaki basliklar (draft / active / inactive / ...) bir kez okunmus
        if t in mevcut:
            raise SystemExit(f"DUR: ayni baslikli ilan zaten var ({cift}, durum {mevcut[t]}); cift ilan acilmaz")
    elif taslak_var(api, shop, t):
        raise SystemExit(f"DUR: ayni baslikli taslak zaten var ({cift}); cift ilan acilmaz")
    fiz["images"] = fiz.get("images") or []
    api.olustur_izni = True
    try:
        with artwork_kabul():      # yalniz bu taslak: ARTWORK NOTE beyan sayilir (baska ilanlarda kapi eski davranista)
            r = api._call("POST", f"/shops/{shop}/listings",
                          data=govde(fiz, bol[0]["shop_section_id"], ayar, gorsel_bagla, t, aciklama(a, b)), tek=True)   # TEK gonderim
    finally:
        api.olustur_izni = False
    lid = str(r["listing_id"])
    api.lid = lid
    log(f"TASLAK {lid} olusturuldu (fiziksel {fiz_id}); gerisi surerken hata olursa bu id yarim taslaktir")
    if kayit:
        kayit(fiz_id, lid)      # yarim kalsa bile id durum / sonuc dosyasina yazilir (bagimsiz inceleme YUKSEK 2)
    if not gorsel_bagla:
        for im in sorted(fiz["images"], key=lambda x: x["rank"]):
            ham = requests.get(cdn(im["url_fullxfull"]), timeout=120); ham.raise_for_status()
            api.post_file(f"/shops/{shop}/listings/{lid}/images", files={"image": (f"{im['rank']:02d}.jpg", ham.content, "image/jpeg")},
                          data={"rank": str(im["rank"]), "alt_text": im.get("alt_text") or ""}, tekrar=1)   # 5xx'te yeniden yok (cift gorsel)
    if video:
        ham = requests.get(cdn(video[0]["video_url"]), timeout=300); ham.raise_for_status()
        api.post_file(f"/shops/{shop}/listings/{lid}/videos", files={"video": ("video.mp4", ham.content, "video/mp4")},
                      data={"name": f"AstroLoveArt_{cift}_video.mp4"}, tekrar=1)
    api.post_json(f"/shops/{shop}/listings/{lid}/personalization?supports_multiple_personalization_questions=true",
                  {"personalization_questions": kisisel_sorular()})
    for p in props:
        b_ = {"value_ids": ",".join(str(v) for v in p.get("value_ids") or []), "values": ",".join(p.get("values") or [])}
        if p.get("scale_id"):
            b_["scale_id"] = p["scale_id"]
        api.put(f"/shops/{shop}/listings/{lid}/properties/{p['property_id']}", b_)
    kontrol = geri_okuma(api, lid, fiz, bol[0]["shop_section_id"], t, ayar, len(video), aciklama(a, b))
    if not all(kontrol.values()):
        raise SystemExit(f"DUR: geri okuma FAIL {[k for k, v in kontrol.items() if not v]} ilan {lid}")
    if tamam:
        tamam(fiz_id, lid)
    log(f"TAMAM {cift} -> taslak {lid} {kontrol}")
    return lid


def yarim_dogrula(api, shop, ayar, depo):
    """Durumda olup TAMAM kaydi olmayan taslaklar (Faz 2 `tek` kosusu tamam dosyasi yazmiyordu): SALT OKUMA (yalniz GET) geri okuma;
    hepsi temiz ve canlida draft ise tamam'a alinir (Etsy'ye yazim yok). Biri temiz degilse DUR."""
    yarim = depo.yarim_liste()
    if not yarim:
        return []
    satir = {r[0]: r for r in ciftler()}
    bol = [x for x in (api.get(f"/shops/{shop}/sections") or {}).get("results") or [] if x.get("title") == BOLUM_AD]
    if len(bol) != 1:
        raise SystemExit(f"DUR: bolum '{BOLUM_AD}' {len(bol)} adet")
    for fid in yarim:
        if fid not in satir:
            raise SystemExit(f"DUR: durumdaki {fid} 77 listede yok")
        lid = depo.bitti[fid]
        _, cift, a, b = satir[fid]
        fiz = api.get(f"/listings/{fid}", params={"includes": "images,videos"})
        fiz["images"] = fiz.get("images") or []
        kontrol = geri_okuma(api, lid, fiz, bol[0]["shop_section_id"], baslik(a, b)[0], ayar, len(fiz.get("videos") or []), aciklama(a, b))
        if not all(kontrol.values()):
            raise SystemExit(f"DUR: yarim taslak {lid} ({cift}) geri okuma FAIL {[k for k, v in kontrol.items() if not v]}; elle tamamlanmali")
        depo.tamam(fid, lid)
        log(f"YARIM DOGRULANDI: {cift} taslak {lid} geri okumasi temiz -> tamam (yazim yok)")
    return yarim


def parti(api, shop, ayar, gorsel_bagla, depo, grup=3, en_fazla=None, azami_dk=100):
    """KALAN tum ciftler, 3'erli gruplar. Her grup oncesi kota kapisi (kalan >= 3 x tahmin + 10). Cift ilan: tum durumlarda ayni baslik varsa o
    cift ATLANIR ve raporlanir. Ilk FAIL (SystemExit) partiyi durdurur. Donus: rapor dict."""
    satirlar = ciftler()
    yarim_dogrula(api, shop, ayar, depo)
    yarim = depo.yarim_liste()
    if yarim:
        raise SystemExit(f"DUR: yarim kalmis taslak(lar) durum dosyasinda: {yarim}; once elle tamamlanmali / silinmeli (Merkez), cift ilan riski")
    mevcut = mevcut_basliklar(api, shop)
    t0 = time.monotonic()
    rapor = dict(olusturulan=[], atlanan=[], toplam=len(satirlar), sure_doldu=False)
    bekleyen = []
    for fid, cift, a, b in satirlar:
        t, _ = baslik(a, b)
        if fid in depo.tamam_:
            rapor["atlanan"].append((cift, "onceki kosuda tamam", depo.tamam_[fid]))
        elif t in mevcut:
            rapor["atlanan"].append((cift, f"ayni baslikli ilan var (durum {mevcut[t]})", depo.bitti.get(fid)))
        else:
            bekleyen.append((fid, cift, t))
    log(f"PARTI: {len(satirlar)} cift | atlanan {len(rapor['atlanan'])} | islenecek {len(bekleyen)}")
    if en_fazla is not None:
        bekleyen = bekleyen[:en_fazla]
    for g in range(0, len(bekleyen), grup):
        if time.monotonic() - t0 > azami_dk * 60:        # kilit suresi (CLAUDE.md): temiz dur, kaldigi yerden yeni koşuyla devam
            rapor["sure_doldu"] = True
            log(f"PARTI: sure butcesi doldu ({azami_dk} dk); kalan {len(bekleyen) - g} cift sonraki kosuya")
            break
        parca = bekleyen[g:g + grup]
        kota_kapisi(api, len(parca) * istek_tahmini(gorsel_bagla)["toplam"])
        for fid, cift, t in parca:
            lid = tek(api, shop, fid, ayar, gorsel_bagla, kayit=depo.yarim, mevcut=mevcut, tamam=depo.tamam)
            mevcut[t] = "draft"
            rapor["olusturulan"].append((cift, lid))
            log(f"OLCUM: {cift} -> taslak {lid} | istek (kosu toplami) {api.calls} | kalan kota {api.remaining}")
    return rapor


def etkinlestir_hepsi(api, shop, ayar, depo, en_fazla=None):
    """Durum dosyasinda TAMAM olan, canli okumada DRAFT olan ve geri okuma kontrolu temiz cikan dijital taslaklari yayina alir (pilotlar haric).
    Ilk FAIL durdurur. Yayin: PATCH state=active, artwork_kabul baglami; sonra canli okuma state=active dogrulanir."""
    satir = {r[0]: r for r in ciftler()}
    yarim_dogrula(api, shop, ayar, depo)
    yarim = depo.yarim_liste()
    if yarim:
        raise SystemExit(f"DUR: yarim kalmis taslak(lar) durum dosyasinda: {yarim}; yayina alinmaz")
    bol = [x for x in (api.get(f"/shops/{shop}/sections") or {}).get("results") or [] if x.get("title") == BOLUM_AD]
    if len(bol) != 1:
        raise SystemExit(f"DUR: bolum '{BOLUM_AD}' {len(bol)} adet")
    # SAYIM KAPISI (yayindan ONCE): her cift ya durum dosyasinda TAMAM ya da canlida zaten yayinda ayni baslikla olmali; eksik varsa DUR
    mevcut = mevcut_basliklar(api, shop)
    eksik = [c for f, c, a_, b_ in satir.values() if f not in depo.tamam_ and mevcut.get(baslik(a_, b_)[0]) != "active"]
    if eksik:
        raise SystemExit(f"DUR: yayin oncesi sayim kapisi: {len(eksik)} cift ne tamam ne yayinda: {eksik[:5]}")
    onceden = any(mevcut.get(baslik(satir[f][2], satir[f][3])[0]) == "active" for f in depo.tamam_ if f in satir)
    if not onceden and en_fazla != 1:
        raise SystemExit("DUR: ilk yayin koşusu en_fazla=1 olmali (pilot: canli sayfa kontrolu icin once TEK ilan); yayinda tamam ilan yok")
    rapor = dict(yayinda=[], atlanan=[])
    for fid, lid in list(depo.tamam_.items()):
        if en_fazla is not None and len(rapor["yayinda"]) >= en_fazla:
            break
        if lid in (PILOT_FIZ, PILOT_DIJ) or fid in (PILOT_FIZ, PILOT_DIJ) or fid not in satir:
            rapor["atlanan"].append((fid, "pilot / listede yok")); continue
        kota_kapisi(api, 8)      # olculen: fiz GET + listing GET + personalization GET + PATCH + yayin beyan kontrol GET + dogrulama GET = 6
        _, cift, a, b = satir[fid]
        t, _ = baslik(a, b)
        fiz = api.get(f"/listings/{fid}", params={"includes": "images,videos"})
        fiz["images"] = fiz.get("images") or []
        kontrol = geri_okuma(api, lid, fiz, bol[0]["shop_section_id"], t, ayar, len(fiz.get("videos") or []), aciklama(a, b))
        if not kontrol["state_draft"]:
            rapor["atlanan"].append((cift, "canli okumada draft degil", lid)); continue       # zaten yayinda / baska durum: dokunulmaz
        if not all(kontrol.values()):
            raise SystemExit(f"DUR: yayin oncesi geri okuma FAIL {[k for k, v in kontrol.items() if not v]} ilan {lid} ({cift})")
        api.etkinlestir_ids = api.etkinlestir_ids | {lid}
        api.lid = lid
        with artwork_kabul():
            api.patch(f"/shops/{shop}/listings/{lid}", {"state": "active"})
        st = (api.get(f"/listings/{lid}") or {}).get("state")
        if st != "active":
            raise SystemExit(f"DUR: yayin sonrasi canli okuma state {st!r} ilan {lid} ({cift})")
        rapor["yayinda"].append((cift, lid))
        log(f"YAYIN: {cift} -> {lid} active | istek (kosu toplami) {api.calls} | kalan kota {api.remaining}")
    return rapor


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pilot-get", action="store_true")
    ap.add_argument("--tek")
    ap.add_argument("--parti", action="store_true")
    ap.add_argument("--etkinlestir")
    ap.add_argument("--etkinlestir-hepsi", action="store_true")
    ap.add_argument("--en-fazla", type=int, help="parti / etkinlestir-hepsi: en fazla bu kadar ilan")
    ap.add_argument("--azami-dk", type=int, default=100, help="parti: sure butcesi (dk); dolunca temiz durur")
    ap.add_argument("--onceki", help="onceki kosularin durum*.json dosyalari (Drive TEMP/DIJITAL77_FAZ2 indirmesi)")
    ap.add_argument("--yaz", action="store_true", help="olmadan hicbir Etsy yazimi yapilmaz (kuru)")
    ap.add_argument("--gorsel-bagla", action="store_true", help="gorselleri fizikselin image_ids'i ile bagla (varsayilan: indir + yukle)")
    ap.add_argument("--ayar", help="AYAR_VARSAYILAN'i ezen JSON (pilot GET sonucuna gore)")
    ap.add_argument("--sonuc", help="tek / parti sonunda ilan meta ozeti + olculen istek sayisi (JSON)")
    ap.add_argument("--durum", default=str(KOK / "artifacts/dijital77_durum.json"))
    ap.add_argument("--cikti", default=str(KOK / "artifacts/dijital77_kuru.json"))
    a = ap.parse_args()
    if a.pilot_get:
        return pilot_get(os.environ.get("OUT", "dijital77_pilot_get.json"))
    if not a.yaz or not (a.tek or a.parti or a.etkinlestir or a.etkinlestir_hepsi):
        print(json.dumps(kuru(a.cikti), ensure_ascii=False)); return
    ayar = ayar_oku(a.ayar)
    api, shop = kur_api()
    if a.etkinlestir:
        if str(a.etkinlestir) in (PILOT_FIZ, PILOT_DIJ):
            raise SystemExit("DUR: pilot ilanlar bu betikle etkinlestirilmez")
        api.lid = api.etkinlestir_id = str(a.etkinlestir)
        bitti = json.loads(Path(a.durum).read_text(encoding="utf-8")) if Path(a.durum).exists() else {}
        if api.lid not in bitti.values():
            raise SystemExit("DUR: taslak bu betigin durum dosyasinda yok")
        if (api.get(f"/listings/{api.lid}") or {}).get("state") != "draft":
            raise SystemExit("DUR: ilan canli okumada draft degil")
        with artwork_kabul():
            api.patch(f"/shops/{shop}/listings/{api.lid}", {"state": "active"}); return
    depo = DurumDeposu(a.durum, a.onceki)
    hata, rapor = None, None
    try:
        if a.etkinlestir_hepsi:
            if os.environ.get("DIJITAL77_YAYIN_ONAY") != "DIJITAL77_YAYIN":
                raise SystemExit("DUR: etkinlestir-hepsi icin DIJITAL77_YAYIN_ONAY=DIJITAL77_YAYIN gerekli")
            rapor = etkinlestir_hepsi(api, shop, ayar, depo, a.en_fazla)
        elif a.parti:
            rapor = parti(api, shop, ayar, a.gorsel_bagla, depo, en_fazla=a.en_fazla, azami_dk=a.azami_dk)
        else:
            yarim_dogrula(api, shop, ayar, depo)
            if depo.yarim_liste():
                raise SystemExit(f"DUR: yarim kalmis taslak(lar) durum dosyasinda: {depo.yarim_liste()}")
            if a.tek in depo.tamam_:
                raise SystemExit(f"DUR: {a.tek} onceki kosuda tamam (taslak {depo.tamam_[a.tek]}); cift ilan acilmaz")
            lid = tek(api, shop, a.tek, ayar, a.gorsel_bagla, kayit=depo.yarim, tamam=depo.tamam, mevcut=mevcut_basliklar(api, shop))
            rapor = dict(olusturulan=[(a.tek, lid)])
            log(f"OLCUM: {a.tek} -> taslak {lid} | gercek istek (kosu toplami) {api.calls} | kalan kota {api.remaining}")
    except BaseException as e:      # noqa: BLE001  (SystemExit dahil: sonuc dosyasi hata ile de yazilir, sonra yeniden firlatilir)
        hata = f"{type(e).__name__}: {str(e)[:200]}"
        raise
    finally:
        if a.sonuc:
            Path(a.sonuc).parent.mkdir(parents=True, exist_ok=True)
            Path(a.sonuc).write_text(json.dumps(dict(taslaklar=depo.bitti, tamam=depo.tamam_, rapor=rapor, hata=hata, istek_sayisi_olculen=api.calls,
                                                     kalan_kota=api.remaining, istek_tahmini=istek_tahmini(a.gorsel_bagla)["toplam"]), indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
