#!/usr/bin/env python3
"""format_adlari.py yerel testi. AG KAPALI (test_fiyat_490 ile ayni engel: socket / urllib / denetim kancasi; o modul ice aktarilinca kurulur).
Sahte Etsy test_fiyat_490.SahteEtsy (tasima katmani; gercek ortak istemci): PUT'ta value_ids gonderilmeyen degere yeni kimlik verilir.
Ek mod `ad_yok_say`: PUT kabul edilir ama Format adlari eski kalir. Siparis hatti girdisi sentetik (kesit_olcum.py demetleri + siparis-yardimci
case satiri): KABUL (yeni adlar dogru dalda) / RED cesitleri.
Bilinen PASS: kuru (HAZIR, yazma 0, kapi sonucu RAPOR'da; kapi FAIL'de kuru yine HAZIR), pilot (tek PUT: yeniden adlandirilan urunlerde
Format = yeni ad + yeni value_id, fiyat / SKU / adet / gorunurluk / oteki degerler ayni; "Digital, No Names" ayni), toplu (pilot ZATEN),
aciklamada eski adlar (PATCH, yalniz adlar; "Digital, No Names" ve baska metin ayni), renk value_id yenilenip baglar duserse onarim.
Bilinen FAIL: yazimda siparis hatti kapisi FAIL (DUR, hic Etsy istegi yok), kapi birimleri (BASKI'da yok / yanlis dal / case satiri yok
ya da iki / demet degil / dosya yok / kok yok), Format kumesi farkli, zaten yeni adlar BITTI'siz, aciklamada belirsiz gecis (cogul / harf),
baslik / RU / kisisellestirme sorusunda eski ad, aciklama + AI beyani yok, PUT adlari uygulamadi, PUT yan etkisi, canli != plan,
yeni ad 21 karakter / parantez (DUR), esleme kuru plandan farkli (DUR), pilotsuz toplu (DUR).
Mutasyon: her kural kaynaktan bozulur, takim FAIL vermeli (MUTASYONLAR).
Kullanim: python3 scripts/etsy/test_format_adlari.py [--mutasyonsuz] -> SONUC n/n PASS (cikis 1 = FAIL)."""
import contextlib
import copy
import io
import json
import os
import shutil
import sys
import tempfile
import types
from pathlib import Path

KOK = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(KOK / "scripts" / "etsy"))
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "ops"))
import ci_parca  # noqa: E402  (6 Ara: CI parcalama; CI_PARCA yoksa 0/1 = eski davranis)
import test_fiyat_490 as T  # noqa: E402  (ag engeli + sahte Etsy + E.Etsy pace 0 + E.time.sleep)
import fiyat_490 as F  # noqa: E402

E = T.E
KAYNAK_PY = KOK / "scripts" / "etsy" / "format_adlari.py"
SONUC = []
YENI_PD, YENI_PP = "Digital, Your Names", "Printed, Your Names"
ESL = json.loads((KOK / "data" / "pod" / "format_adlari_aciklama_esleme.json").read_text(encoding="utf-8"))
# OLCULEN canli satirlar (eslemeden BAGIMSIZ sabitler; kaynak: ilan 4570227104 / 4570226386 KURU_ONCE.json, 5 Ara; GET bicimi, varlikli)
S8 = "1. Format: choose Digital, No Names, Personalized Digital or Personalized Print."
S11 = ("4. Personalization: for Personalized Digital and Personalized Print, type the two names and your message. For Digital, No Names, "
       "leave it blank; any names or message you type will not be used. If you leave it blank on a personalized order, we will message you to ask.")
S15 = ("For Personalized Digital and Personalized Print, we send you a preview via Etsy Messages within 12 hours of your order. After you "
       "approve it, we email your file within 12 hours or start making your print. Digital, No Names has no preview.")
S21 = ("- Personalized Digital: we send a preview via Etsy Messages within 12 hours. After you approve, your file is emailed to you within "
       "12 hours. We check every personalization by hand before sending")
S37 = "- Personalized Print: made to order, printed and shipped within 7 business days after you approve your preview. Digital files are not shipped."
S48 = ("Digital files (all digital options) can&#39;t be refunded once sent. Personalized prints can&#39;t be returned or exchanged. If your "
       "print arrives damaged, send us a photo within 7 days and we&#39;ll replace it at no cost.")
S51 = ("What is the difference between Digital, No Names and Personalized Digital? Digital, No Names shows the two sign names and our message "
       "&quot;Two Signs, One Story&quot;. Personalized Digital shows your two names and your own message, and you approve a preview first.")
S56 = ("A keepsake made for Virgo and Virgo couples. Short on time? Choose a digital file. Nothing to ship: Digital, No Names arrives within "
       "12 hours of your order, and Personalized Digital within 12 hours of your approval.")
S1 = ("Personalized Virgo and Virgo couple wall art with your two names and your own short message. Prefer it without names? Choose Digital, "
      "No Names: the two sign names and our message &quot;Two Signs, One Story&quot;, as a digital file only.")
ACIK_HAM = "\n".join([S1, S8, S11, S15, S21, S37, S48, S51, S56, "", T.BEYAN + "."])
# BEKLENEN sonuc (elle yazildi; esleme dosyasindaki metin degisirse bu test FAIL verir, gozden gecirilsin)
ACIK_SONRA = "\n".join([
    S1.replace("&quot;", '"'),
    "1. Format: choose one of three options: Digital, No Names / Digital, Your Names / Printed, Your Names.",
    '4. Personalization: for "Digital, Your Names" and "Printed, Your Names", type the two names and your message. For "Digital, No Names", '
    "leave it blank; any names or message you type will not be used. If you leave it blank on a personalized order, we will message you to ask.",
    'For "Digital, Your Names" and "Printed, Your Names", we send you a preview via Etsy Messages within 12 hours of your order. After you '
    "approve it, we email your file within 12 hours or start making your print. Digital, No Names has no preview.",
    "- Digital, Your Names: we send a preview via Etsy Messages within 12 hours. After you approve, your file is emailed to you within "
    "12 hours. We check every personalization by hand before sending",
    "- Printed, Your Names: made to order, printed and shipped within 7 business days after you approve your preview. Digital files are not shipped.",
    S48.replace("&#39;", "'"),
    'What is the difference between "Digital, No Names" and "Digital, Your Names"? Digital, No Names shows the two sign names and our message '
    '"Two Signs, One Story". Digital, Your Names shows your two names and your own message, and you approve a preview first.',
    'A keepsake made for Virgo and Virgo couples. Short on time? Choose a digital file. Nothing to ship: "Digital, No Names" arrives within '
    '12 hours of your order, and "Digital, Your Names" within 12 hours of your approval.',
    "", T.BEYAN + "."])
FMT490 = [("Personalized Print", 2490), ("Digital, No Names", 490), ("Personalized Digital", 990)]   # fiyat_490 bitmis (sira kapisi)
F.OKUMA_BEKLE = 0
F.URUN_N = len(T.FORMATLAR) * len(T.RENKLER) * len(T.BOYLAR)


def k(ad, ok, ayr=""):
    SONUC.append(bool(ok))
    print(("PASS " if ok else "FAIL ") + ad + ("" if ok else f"  [{str(ayr)[:500]}]"), flush=True)


class Sahte(T.SahteEtsy):
    def __init__(self, *a, **kw):
        super().__init__(*a, **kw)
        self.ayar.update(ad_yok_say=False, put_fiyat=False, ad_coklu_id=False, nn_vid=False, ayni_id=False, bos_id=False,
                         gecici_kimlik=0, gecici_sonra_yan=False)

    def __call__(self, method, url, *a, **kw):
        y = super().__call__(method, url, *a, **kw)
        if (method == "GET" and url.split("?")[0].endswith("/inventory") and self.ayar["gecici_kimlik"] > 0
                and any(m == "PUT" for m, _ in self.istek)):
            self.ayar["gecici_kimlik"] -= 1   # PUT sonrasi ilk okuma(lar): yeni ad urun basina ayri kimlik (gecikmeli tutarlilik)
            j = y.json()
            for p in j["products"]:
                for pv in p["property_values"]:
                    if pv["property_name"] == "Format" and pv["values"][0] in (YENI_PD, YENI_PP):
                        pv["value_ids"] = [self.yeni_id()]
            if self.ayar["gecici_kimlik"] == 0 and self.ayar["gecici_sonra_yan"]:
                lid = url.split("/listings/")[1].split("/")[0]
                self.inv[lid]["products"][0]["offerings"][0]["quantity"] = 3   # sonraki okumada envanter farki
            y._j = j
        return y

    def uygula(self, body):
        inv = super().uygula(body)
        if self.ayar.get("ad_coklu_id") or self.ayar.get("nn_vid"):
            nn = [self.yeni_id()]   # No Names: tum urunlerde ayni yeni kimlik
            for p in inv["products"]:
                for pv in p["property_values"]:
                    if pv["property_name"] == "Format" and self.ayar["ad_coklu_id"] and pv["values"][0] in (YENI_PD, YENI_PP):
                        pv["value_ids"] = [self.yeni_id()]   # ad basina birden cok kimlik
                    elif pv["property_name"] == "Format" and self.ayar["nn_vid"] and pv["values"][0] == "Digital, No Names":
                        pv["value_ids"] = list(nn)
        if self.ayar.get("ayni_id") or self.ayar.get("bos_id"):
            for p in inv["products"]:
                for pv in p["property_values"]:
                    if pv["property_name"] == "Format" and pv["values"][0] in (YENI_PD, YENI_PP):
                        pv["value_ids"] = [] if self.ayar["bos_id"] else [424242]
        for p in inv["products"]:
            for pv in p["property_values"]:
                if pv["property_name"] == "Format" and self.ayar.get("ad_yok_say"):
                    pv["values"] = [{YENI_PD: "Personalized Digital", YENI_PP: "Personalized Print"}.get(pv["values"][0], pv["values"][0])]
            if self.ayar.get("put_fiyat"):
                p["offerings"][0]["price"]["amount"] += 1
        return inv


KESIT = '''FORMATLAR = ("Digital File", "Print", "Digital, No Names", "Personalized Print", "Personalized Digital"{f})
BASKI_FORMATLAR = ("Print", "Personalized Print"{b})
DIJITAL_FORMATLAR = ("Digital File", "Digital, No Names", "Personalized Digital"{d})
'''
CASE = ('          case "$FMT" in Print|"Personalized Print"{b}) TT=baski;; "Digital File"|"Digital, No Names"|"Personalized Digital"{d}) TT=dijital;;'
        ' *) echo "::error::format"; exit 1;; esac\n')


HAT_FIKSTUR = KOK / "scripts" / "etsy" / "testdata_format_hat"   # gercek dosyalar: main 9838964 (RED), PR #88 7530544 (KABUL)


def hat_yaz(d, kabul=True, kesit=None, yml=None, on=None, girdi=None):
    """KABUL = PR #88 basindaki gercek dort dosya, RED = bugunku main; verilen dosya ust yazilir."""
    kaynak = HAT_FIKSTUR / ("pr88_7530544" if kabul else "main_9838964")
    for p in kaynak.rglob("*"):
        if p.is_file():
            q = d / p.relative_to(kaynak); q.parent.mkdir(parents=True, exist_ok=True); shutil.copy2(p, q)
    for yol, metin in (("scripts/siparis_onizle/kesit_olcum.py", kesit), (".github/workflows/siparis-yardimci.yml", yml),
                       ("scripts/siparis_onizle/siparis_v2_on_denetim.py", on), ("scripts/siparis_onizle/siparis_v2_girdi.py", girdi)):
        if metin is not None:
            (d / yol).write_text(metin)
    return d


def modul(kaynak=None):
    src = kaynak if kaynak is not None else KAYNAK_PY.read_text(encoding="utf-8")
    m = types.ModuleType("format_adlari_t")
    m.__file__ = str(KAYNAK_PY)
    exec(compile(src, str(KAYNAK_PY), "exec"), m.__dict__)
    return m


_DIZIN = []


class D:
    def __init__(self, M, n=3, kabul=True, **ilan_ayar):
        self.M, self.d = M, Path(tempfile.mkdtemp(prefix="fad_"))
        _DIZIN.append(self.d)
        (self.d / "ids.csv").write_text("listing_id\n" + "\n".join(T.IDS) + "\n")
        F.IDS_YOL = self.d / "ids.csv"
        self.et = Sahte()
        self.il = T.IDS[:n]
        ilan_ayar.setdefault("formatlar", FMT490)
        for lid in self.il:
            self.et.ilan_kur(lid, **ilan_ayar)
        (self.d / "tok.json").write_text(json.dumps({"keystring": "sahteanahtar0000", "shared_secret": "sahtesir00000000",
                                                     "access_token": "sahte-erisim-0000000000", "refresh_token": "sahte-yenile-000000000",
                                                     "obtained_at": __import__("time").strftime("%Y-%m-%d %H:%M:%S", __import__("time").gmtime()),
                                                     "expires_in": 3600}))
        self.hat = hat_yaz(self.d / "hat", kabul)
        self.fiyat = self.fiyat_durum(tam=True)
        self.durum = self.d / "durum"
        (self.durum / "BITTI").mkdir(parents=True)
        (self.durum / "YARIM").mkdir(parents=True)
        self.n = 0

    def fiyat_durum(self, tam=True):
        """Drive FIYAT_490 durum kopyasi: 78 BITTI, YARIM bos (tam=True)."""
        fd = Path(tempfile.mkdtemp(prefix="fadf_", dir=self.d))
        (fd / "BITTI").mkdir(); (fd / "YARIM").mkdir()
        if tam:
            for x in T.IDS:
                (fd / "BITTI" / f"{x}.json").write_text("{}")
        return fd

    def kos(self, argv, kosu):
        self.n += 1
        out = self.d / f"out{self.n}"
        os.environ.update(TOKEN_FILE=str(self.d / "tok.json"), ETSY_SHOP_ID=T.SHOP)
        E.requests.request = self.et
        once = len(self.et.istek)
        buf = io.StringIO()
        try:
            with contextlib.redirect_stdout(buf):
                fd = [] if "--fiyat-durum" in argv else ["--fiyat-durum", str(self.fiyat)]
                rc = self.M.main(["--out", str(out), "--kosu", str(kosu), "--durum-dir", str(self.durum), "--hat-kok", str(self.hat)] + fd + argv)
        except SystemExit as e:
            rc = e
        r = out / "RAPOR.json"
        self.log = buf.getvalue()
        return rc, out, (json.loads(r.read_text()) if r.is_file() else None), self.et.istek[once:]

    def kuru(self, kosu=100):
        return self.kos(["--kuru", "--ilanlar", ",".join(self.il)], kosu)

    def yaz(self, ok_, kosu, ek=()):
        p = json.loads((ok_ / "PLAN_FORMAT_ADLARI.json").read_text())
        return self.kos(["--ilanlar", ",".join(self.il), "--confirm", "FORMAT_ADLARI", "--plan", str(ok_ / "PLAN_FORMAT_ADLARI.json"),
                         "--plan-damga", p["plan_damga"], *ek], kosu)

    def aktar(self, out):
        for X in ("BITTI", "YARIM"):
            if (out / X).is_dir():
                for p in (out / X).iterdir():
                    shutil.copy2(p, self.durum / X / p.name)


def yaz_istek(ist):
    return [m for m, _ in ist if m != "GET"]


def fmt(p):
    return [pv for pv in p["property_values"] if pv["property_name"] == "Format"][0]


def adsiz(inv):
    """Format degeri / value_ids ve kimlikler disinda envanter (karsilastirma)."""
    x = copy.deepcopy(inv)
    for p in x["products"]:
        p.pop("product_id", None)
        for o in p["offerings"]:
            o.pop("offering_id", None)
        f = fmt(p)
        f["values"], f["value_ids"] = None, None
    return x


def takim(M, rapor=True):
    sonuc = []

    def kk(ad, ok, ayr=""):
        sonuc.append((ad, bool(ok)))
        if rapor:
            k(ad, ok, ayr)

    # 1. kuru -> pilot -> toplu
    X = D(M)
    inv0 = {lid: copy.deepcopy(X.et.inv[lid]) for lid in X.il}
    rc, ok_, R, ist = X.kuru()
    kk("kuru: cikis 0, 3 HAZIR, yazma 0, kapi PASS", rc == 0 and R and R["sayim"] == {"HAZIR": 3} and not yaz_istek(ist)
       and R["siparis_hatti_kapisi"] == "PASS", (rc, R and R["sayim"], X.log[-300:]))
    rc, o1, R1, ist = X.yaz(ok_, 201, ["--tek", X.il[0]])
    lid = X.il[0]
    a = X.et.inv[lid]
    eski_vid = {fmt(p)["values"][0]: fmt(p)["value_ids"] for p in inv0[lid]["products"]}
    kk("pilot: PASS, tek PUT", rc == 0 and R1 and R1["sayim"] == {"PASS": 1} and yaz_istek(ist) == ["PUT"], (rc, R1 and R1["ilanlar"], X.log[-300:]))
    kk("pilot: Format adlari yeni (8 urun), No Names ayni ad + ayni value_id, yeni adlar yeni value_id",
       sorted({fmt(p)["values"][0] for p in a["products"]}) == sorted(["Digital, No Names", YENI_PD, YENI_PP])
       and all(fmt(p)["value_ids"] == eski_vid["Digital, No Names"] for p in a["products"] if fmt(p)["values"][0] == "Digital, No Names")
       and all(fmt(p)["value_ids"] not in eski_vid.values() for p in a["products"] if fmt(p)["values"][0] != "Digital, No Names")
       and R1["ilanlar"][0]["ren_n"] == 8, [fmt(p) for p in a["products"]][:6])
    kk("pilot: fiyat / SKU / adet / gorunurluk / oteki degerler / sira ayni", adsiz(a) == adsiz(inv0[lid]))
    yon = {fmt(p0)["values"][0]: fmt(p1)["values"][0] for p0, p1 in zip(inv0[lid]["products"], a["products"])}
    kk("pilot: eşleme yonu (Personalized Digital -> Digital, Your Names; Personalized Print -> Printed, Your Names)",
       yon == {"Personalized Digital": YENI_PD, "Personalized Print": YENI_PP, "Digital, No Names": "Digital, No Names"}, yon)
    kk("pilot: oteki ilanlar ayni, BITTI var, YARIM yok", all(X.et.inv[x] == inv0[x] for x in X.il[1:]) and (o1 / "BITTI" / f"{lid}.json").is_file()
       and not (o1 / "YARIM" / f"{lid}.json").exists())
    X.aktar(o1)
    rc, _, R, ist = X.yaz(ok_, 202)
    kk("toplu pilotsuz -> DUR", isinstance(rc, SystemExit) and not yaz_istek(ist), rc)
    rc, o2, R2, ist = X.yaz(ok_, 203, ["--pilot-rapor", str(o1 / "RAPOR.json"), "--pilot-onay", "201"])
    kk("toplu: ZATEN + 2 PASS", rc == 0 and R2["sayim"] == {"ZATEN": 1, "PASS": 2} and yaz_istek(ist) == ["PUT", "PUT"], (rc, R2 and R2["ilanlar"]))
    X.aktar(o2)
    rc, _, R, ist = X.kuru(kosu=104)
    kk("tekrar kuru: hepsi ZATEN", rc == 0 and R["sayim"] == {"ZATEN": 3}, (rc, R and R["sayim"]))

    # 2. siparis hatti kapisi
    X = D(M, n=1, kabul=False)
    rc, ok_, R, ist = X.kuru(kosu=110)
    kk("kapi FAIL (gercek main dosyalari): kuru yine HAZIR, RAPOR'da 12 eksik", rc == 0 and R["sayim"] == {"HAZIR": 1}
       and isinstance(R["siparis_hatti_kapisi"], list) and len(R["siparis_hatti_kapisi"]) == 12, (rc, R and R["siparis_hatti_kapisi"]))
    rc, _, R, ist = X.yaz(ok_, 211, ["--tek", X.il[0]])
    kk("kapi FAIL: yazim DUR, hic Etsy istegi yok", isinstance(rc, SystemExit) and "siparis hatti" in str(rc) and not ist, (rc, ist))
    hb = T.__dict__  # noqa: F841
    for ad, kesit, yml, bek in (
        ("BASKI_FORMATLAR'da yok", KESIT.format(f=f', "{YENI_PP}", "{YENI_PD}"', b="", d=f', "{YENI_PD}"'), None, "BASKI_FORMATLAR"),
        ("FORMATLAR'da yok", KESIT.format(f="", b=f', "{YENI_PP}"', d=f', "{YENI_PD}"'), None, "FORMATLAR '"),
        ("DIJITAL_FORMATLAR'da yok", KESIT.format(f=f', "{YENI_PP}", "{YENI_PD}"', b=f', "{YENI_PP}"', d=""), None, "DIJITAL_FORMATLAR"),
        ("case: yeni baski adi dijital dalinda", None, "x\n" + CASE.format(b="", d=f'|"{YENI_PD}"|"{YENI_PP}"'), "baski bekleniyordu"),
        ("case: dijital adi yok", None, "x\n" + CASE.format(b=f'|"{YENI_PP}"', d=""), "dijital bekleniyordu"),
        ("case satiri yok", None, "jobs: {}\n", "case"),
        ("iki case satiri", None, "x\n" + CASE.format(b=f'|"{YENI_PP}"', d=f'|"{YENI_PD}"') * 2, "case"),
        ("demet degil (fonksiyon cagrisi)", "FORMATLAR = tuple(['a'])\nBASKI_FORMATLAR = ()\nDIJITAL_FORMATLAR = ()\n", None, "bulunamadi"),
    ):
        dd = Path(tempfile.mkdtemp(prefix="fadh_")); _DIZIN.append(dd)
        hat_yaz(dd, True)
        hat_yaz(dd, True, kesit=kesit, yml=yml)
        e = M.hat_kapisi(str(dd))
        kk(f"hat kapisi {ad} -> FAIL", e and any(bek in x for x in e), e)
    dd = Path(tempfile.mkdtemp(prefix="fadh_")); _DIZIN.append(dd)
    kk("hat kapisi dosya yok -> FAIL", bool(M.hat_kapisi(str(dd))))
    kk("hat kapisi kok bos -> FAIL", bool(M.hat_kapisi("")))
    kk("hat kapisi gercek main bicimi (KABUL sentetik) -> PASS", M.hat_kapisi(str(hat_yaz(dd, True))) == [])

    # 3. aciklama
    X = D(M, n=1, aciklama=ACIK_HAM)
    rc, ok_, R, _ = X.kuru(kosu=120)
    kk("aciklama (olculen canli satirlar): kuru HAZIR, 7 satir degisir, satir 48 bilerek ayni", rc == 0
       and R["aciklama_degisim_toplam"]["degisen_satir"] == 7, (rc, R and R["ilanlar"]))
    ld = ok_ / "ilanlar" / X.il[0]
    bag = (ok_ / "BAGLAM.csv").read_text(encoding="utf-8").splitlines()
    kk("kuru: ACIKLAMA_ONCE / SONRA / FARK dosyalari ve BAGLAM.csv (8 baglam: 6 satir, 1 ayni, 1 cumle)",
       (ld / "ACIKLAMA_SONRA.txt").read_text(encoding="utf-8") == ACIK_SONRA and "+1. Format: choose one of three" in (ld / "ACIKLAMA_FARK.txt").read_text(encoding="utf-8")
       and len(bag) == 9 and sorted(x.split(",")[2] for x in bag[1:]) == ["cumle"] + ["satir"] * 6 + ["satir_ayni"], bag[:3])
    rc, _, R, ist = X.yaz(ok_, 221, ["--tek", X.il[0]])
    kk("aciklama: PUT + PATCH, metin elle yazilmis eslemeyle (varliklar cozulmus)", rc == 0 and yaz_istek(ist) == ["PUT", "PATCH"]
       and X.et.ilan[X.il[0]]["description"] == ACIK_SONRA, (rc, yaz_istek(ist), X.et.ilan[X.il[0]]["description"][:90], X.log[-300:]))
    for ad, ayar, sonra, bek in (
        ("aciklamada cogul 'Personalized Prints'", dict(aciklama=f"Personalized Prints ship free.\n{T.BEYAN}."), None, "eslemede"),
        ("aciklamada kucuk harf", dict(aciklama=f"choose personalized digital.\n{T.BEYAN}."), None, "eslemede"),
        ("aciklamada eski ad, AI beyani yok", dict(aciklama=S8), None, "AI beyani"),
        ("baslikta eski ad", dict(), lambda X: X.et.ilan[X.il[0]].update(title="Poster Personalized Print"), "baslik"),
        ("RU'da eski ad", dict(ru={"title": "x", "description": "Personalized Digital " + E.AI_BEYAN["ru"], "tags": []}), None, "ru_aciklama"),
        ("kisisellestirme sorusunda eski ad", dict(), lambda X: X.et.pers[X.il[0]]["personalization_questions"][0].update(
            instructions="Only for Personalized Print"), "kisisel_soru"),
        ("Format kumesi farkli (Print ek)", dict(formatlar=[("Personalized Print", 2490), ("Digital, No Names", 490), ("Print", 990)]), None,
         "beklenen kume"),
        ("zaten yeni adlar, BITTI yok", dict(formatlar=[(YENI_PP, 2490), ("Digital, No Names", 490), (YENI_PD, 990)]), None, "zaten yeni"),
    ):
        X = D(M, n=1, **ayar)
        if sonra:
            sonra(X)
        rc, _, R, ist = X.kuru(kosu=130)
        s = R and R["ilanlar"][0]
        kk(f"kuru {ad} -> HATA", rc == 1 and s and s["durum"] == "HATA" and bek in " ".join(s["neden"]), (rc, s))
    X = D(M, n=1)
    X.et.pers[X.il[0]]["personalization_questions"][0]["instructions"] = "Leave blank for Digital, No Names."
    rc, _, R, _ = X.kuru(kosu=131)
    kk("kisisellestirme 'Leave blank for Digital, No Names.' -> HAZIR (aynen kalir)", rc == 0 and R["sayim"] == {"HAZIR": 1}, (rc, R and R["ilanlar"]))

    # 4. yazim dogrulamasi
    for ad, ayar in (("PUT adlari uygulamadi", "ad_yok_say"), ("PUT fiyati degistirdi", "put_fiyat"), ("PUT basligi degistirdi", "put_baslik")):
        X = D(M, n=2)
        rc, ok_, _, _ = X.kuru(kosu=140)
        X.et.ayar[ayar] = True
        rc, o, R, ist = X.yaz(ok_, 241, ["--tek", X.il[0]])
        kk(f"{ad} -> FAIL, YARIM", rc == 1 and R["ilanlar"][0]["durum"] == "FAIL" and (o / "YARIM" / f"{X.il[0]}.json").is_file(),
           (rc, R and R["ilanlar"]))
    X = D(M, n=1)
    rc, ok_, _, _ = X.kuru(kosu=150)
    X.et.ayar["vid_yenile"] = "dus"
    rc, _, R, ist = X.yaz(ok_, 251, ["--tek", X.il[0]])
    kk("renk value_id yenilendi, baglar dustu -> onarim POST, PASS", rc == 0 and yaz_istek(ist) == ["PUT", "POST"], (rc, yaz_istek(ist), R and R["ilanlar"]))
    X = D(M, n=1)
    rc, ok_, _, _ = X.kuru(kosu=152)
    X.et.inv[X.il[0]]["products"][0]["offerings"][0]["quantity"] = 5
    rc, _, R, ist = X.yaz(ok_, 253, ["--tek", X.il[0]])
    kk("canli != plan -> HATA, PUT yok", rc == 1 and R["ilanlar"][0]["durum"] == "HATA" and not yaz_istek(ist), (rc, R and R["ilanlar"]))

    # 5. ad kapisi ve plan esleme
    asil = dict(M.ESLEME)
    for ad, yeni in (("21 karakter", "Printed, Your Namesss"), ("parantez", "Printed (Your Names)")):
        M.ESLEME["Personalized Print"] = yeni
        M.YENI_KUME = frozenset({M.SABIT, *M.ESLEME.values()})
        try:
            X = D(M, n=1)
            rc, _, R, ist = X.kuru(kosu=160)
        finally:
            M.ESLEME.clear(); M.ESLEME.update(asil); M.YENI_KUME = frozenset({M.SABIT, *M.ESLEME.values()})
        kk(f"yeni ad {ad} -> DUR", isinstance(rc, SystemExit) and "ad kapisi" in str(rc) and not ist, rc)
    X = D(M, n=1)
    rc, ok_, _, _ = X.kuru(kosu=170)
    M.ESLEME["Personalized Digital"] = "Digital, Our Names"
    try:
        rc, _, R, ist = X.yaz(ok_, 271, ["--tek", X.il[0]])
    finally:
        M.ESLEME.clear(); M.ESLEME.update(asil)
    kk("esleme kuru plandan farkli -> DUR, yazim yok", isinstance(rc, SystemExit) and not yaz_istek(ist), rc)

    # inceleme 1. tur ekleri
    for ad, kesit, yml, bek in (
        ("eski adlar silinmis (yalniz yeni adlar)", KESIT.format(f=f', "{YENI_PP}", "{YENI_PD}"', b=f', "{YENI_PP}"', d=f', "{YENI_PD}"')
         .replace('"Personalized Print", ', "").replace(', "Personalized Print"', "").replace(', "Personalized Digital"', ""), None, "Personalized"),
        ("case: eski ad silinmis", None, "x\n" + CASE.format(b=f'|"{YENI_PP}"', d=f'|"{YENI_PD}"').replace('|"Personalized Digital"', ""),
         "Personalized Digital"),
        ("case: glob desenli dal", None, "x\n" + CASE.format(b=f'|"{YENI_PP}"', d=f'|"{YENI_PD}"').replace('case "$FMT" in ', 'case "$FMT" in *Names) TT=dijital;; '),
         "glob"),
        ("case: ayni ad iki dalda", None, "x\n" + CASE.format(b=f'|"{YENI_PP}"|"{YENI_PD}"', d=f'|"{YENI_PD}"'), "iki dalda"),
        ("demet iki kez atanmis", KESIT.format(f=f', "{YENI_PP}", "{YENI_PD}"', b=f', "{YENI_PP}"', d=f', "{YENI_PD}"') + 'BASKI_FORMATLAR = ("Print",)\n',
         None, "BASKI_FORMATLAR bulunamadi"),
    ):
        dd = Path(tempfile.mkdtemp(prefix="fadh_")); _DIZIN.append(dd)
        hat_yaz(dd, True, kesit=kesit, yml=yml)
        e = M.hat_kapisi(str(dd))
        kk(f"hat kapisi {ad} -> FAIL", e and any(bek in x for x in e), e)
    g88 = (HAT_FIKSTUR / "pr88_7530544" / "scripts/siparis_onizle/siparis_v2_girdi.py").read_text(encoding="utf-8")
    imp = "from siparis_v2_on_denetim import FORMATLAR, renk_format_izinli"
    assert imp in g88
    for ad, girdi, bek in (("girdi kendi FORMATLAR'i (yeni adsiz)", g88.replace(imp, 'from siparis_v2_on_denetim import renk_format_izinli\nFORMATLAR = ("Print",)'),
                            "siparis_v2_girdi.py: FORMATLAR"),
                           ("girdi format_bilinen var, FORMATLAR yok", g88.replace(imp, "from siparis_v2_on_denetim import renk_format_izinli"),
                            "format_bilinen var")):
        dd = Path(tempfile.mkdtemp(prefix="fadh_")); _DIZIN.append(dd)
        hat_yaz(dd, True, girdi=girdi)
        e = M.hat_kapisi(str(dd))
        kk(f"hat kapisi {ad} -> FAIL", e and any(bek in x for x in e), e)
    e88 = M.hat_kapisi(str(HAT_FIKSTUR / "pr88_7530544"))
    kk("hat kapisi gercek PR #88 dosyalari (7530544: on_denetim tek kaynak, import as, BASKI + DIJITAL) -> PASS", e88 == [], e88)
    em = M.hat_kapisi(str(HAT_FIKSTUR / "main_9838964"))
    kk("hat kapisi gercek main dosyalari (9838964) -> FAIL: yeni adlar her kabul noktasinda eksik, eski adlar tam",
       len(em) == 12 and all("Your Names" in x or "FORMATLAR 0 kez" in x for x in em) and not any("'Personalized" in x for x in em), em)
    for ad, ayar, sonra, bek in (
        ("sira kapisi: No Names 4.99 (fiyat_490 bitmemis)", dict(formatlar=T.FORMATLAR), None, "sira kapisi"),
        ("Format degerine bagli varyasyon gorseli", dict(), lambda X: X.et.vimg[X.il[0]].append(
            {"property_id": 514, "value_id": 2000, "value": "Personalized Print", "image_id": 9}), "bagli varyasyon"),
        ("state draft", dict(state="draft"), None, "active degil"),
        ("etikette eski ad", dict(), lambda X: X.et.ilan[X.il[0]].update(tags=["personalized print poster"]), "etiket"),
        ("Format property_id tek degil", dict(), lambda X: X.et.inv[X.il[0]]["products"][0]["property_values"][0].update(property_id=999),
         "property_id tek degil"),
        ("eski ad value_ids tek degil", dict(), lambda X: X.et.inv[X.il[0]]["products"][0]["property_values"][0].update(value_ids=[2999]),
         "value_ids tek degil"),
        ("aciklamada 'Personalised Print'", dict(aciklama=f"Personalised Print here.\n{T.BEYAN}."), None, "eslemede"),
        ("aciklamada &nbsp; ile", dict(aciklama=f"Personalized&nbsp;Print here.\n{T.BEYAN}."), None, "eslemede"),
        ("aciklamada iki bosluk", dict(aciklama=f"Personalized  Digital here.\n{T.BEYAN}."), None, "eslemede"),
        ("aciklamada 'Personalized Print-ready'", dict(aciklama=f"Personalized Print-ready file.\n{T.BEYAN}."), None, "eslemede"),
    ):
        X = D(M, n=1, **ayar)
        if sonra:
            sonra(X)
        rc, _, R, ist = X.kuru(kosu=400)
        s = R and R["ilanlar"][0]
        kk(f"kuru {ad} -> HATA", rc == 1 and s and s["durum"] == "HATA" and bek in " ".join(s["neden"]), (rc, s))
    X = D(M, n=1)
    F.URUN_N, asil_n = 13, F.URUN_N
    try:
        rc, _, R, _ = X.kuru(kosu=401)
    finally:
        F.URUN_N = asil_n
    kk("kuru urun sayisi URUN_N degil -> HATA", rc == 1 and "urun sayisi" in " ".join(R["ilanlar"][0]["neden"]), (rc, R and R["ilanlar"]))
    X = D(M, n=1, aciklama=S51 + "\n" + T.BEYAN + ".")
    rc, ok_, _, _ = X.kuru(kosu=402)
    rc, _, R, ist = X.yaz(ok_, 403, ["--tek", X.il[0]])
    kk("aciklamada HTML varligi (&quot;) + eslenen satir -> PASS", rc == 0 and X.et.ilan[X.il[0]]["description"]
       == ACIK_SONRA.split("\n")[7] + "\n" + T.BEYAN + ".", (rc, R and R["ilanlar"], X.et.ilan[X.il[0]]["description"][:60]))
    for ad, ayar, bek in (("PUT ad basina birden cok value_id", "ad_coklu_id", "farkli value_ids"),
                          ("PATCH basligi da degistirdi", "patch_baslik", "aciklama yazimi"),
                          ("kesinti PUT sirasinda", "put_kesinti", "sinyal")):
        X = D(M, n=2, aciklama=ACIK_HAM)
        rc, ok_, _, _ = X.kuru(kosu=410)
        X.et.ayar[ayar] = F.Kesinti if ayar == "put_kesinti" else True
        rc, o, R, ist = X.yaz(ok_, 411, ["--tek", X.il[0]])
        kk(f"{ad} -> FAIL, YARIM", rc == 1 and R and R["ilanlar"][0]["durum"] == "FAIL" and bek in " ".join(R["ilanlar"][0]["neden"])
           and (o / "YARIM" / f"{X.il[0]}.json").is_file(), (rc, R and R["ilanlar"]))
        if ayar == "put_kesinti":
            X.aktar(o)
            X.et.ayar["put_kesinti"] = None
            rc, _, R, ist = X.yaz(ok_, 412, ["--tek", X.il[0]])
            kk("YARIM kaydi var -> HATA, yazim yok", rc == 1 and R["ilanlar"][0]["durum"] == "HATA" and "YARIM" in " ".join(R["ilanlar"][0]["neden"])
               and not yaz_istek(ist), (rc, R and R["ilanlar"]))
    X = D(M, n=1)
    rc, ok_, _, _ = X.kuru(kosu=420)
    X.et.kalan = M.ISTEK_YAZ + M.KOTA_SINIRI + 2
    rc, _, R, ist = X.yaz(ok_, 421, ["--tek", X.il[0]])
    kk("kota az (okuma sonrasi) -> KALAN, yazim yok", rc == 1 and R["ilanlar"][0]["durum"] == "KALAN" and not yaz_istek(ist), (rc, R and R["ilanlar"]))
    X = D(M, n=1)
    rc, ok_, _, _ = X.kuru(kosu=422)
    rc, o, R, _ = X.yaz(ok_, 423, ["--tek", X.il[0]])
    X.aktar(o)
    X.et.ilan[X.il[0]]["title"] += " degisti"
    rc, _, R, ist = X.kuru(kosu=424)
    kk("BITTI var, canli farkli -> HATA", rc == 1 and R["ilanlar"][0]["durum"] == "HATA" and "BITTI" in " ".join(R["ilanlar"][0]["neden"]),
       (rc, R and R["ilanlar"]))
    X = D(M, n=1)
    rc, _, R, _ = X.kuru(kosu=425)

    # inceleme 2. tur ekleri
    X = D(M, n=1)
    rc, ok_, _, _ = X.kuru(kosu=500)
    for ad, hazirla, bek in (
        ("BITTI 77/78", lambda fd: (fd / "BITTI" / f"{T.IDS[77]}.json").unlink(), "77/78"),
        ("YARIM 1 kayit", lambda fd: (fd / "YARIM" / f"{T.IDS[5]}.json").write_text("{}"), "YARIM 1"),
        ("durum klasoru yok", lambda fd: shutil.rmtree(fd), "eksik"),
    ):
        fd = X.fiyat_durum(tam=True)
        hazirla(fd)
        rc, _, R, ist = X.yaz(ok_, 501, ["--tek", X.il[0], "--fiyat-durum", str(fd)])
        kk(f"fiyat 490 kapisi {ad} -> yazim DUR, hic Etsy istegi yok", isinstance(rc, SystemExit) and "fiyat_490" in str(rc) and bek in str(rc)
           and not ist, (rc, ist))
    fd = X.fiyat_durum(tam=True)
    (fd / "BITTI" / f"{T.IDS[77]}.json").unlink()
    rc, _, R, ist = X.kos(["--kuru", "--ilanlar", ",".join(X.il), "--fiyat-durum", str(fd)], 502)
    kk("fiyat 490 kapisi eksik: kuru HAZIR ama yazima_hazir HAYIR", rc == 0 and R["sayim"] == {"HAZIR": 1} and R["yazima_hazir"] is False
       and any("77/78" in x for x in R["siparis_hatti_kapisi"]), (rc, R and (R["yazima_hazir"], R["siparis_hatti_kapisi"])))
    X = D(M, n=1, kabul=False)
    rc, _, R, _ = X.kuru(kosu=503)
    kk("hat kapisi FAIL: kuru yazima_hazir HAYIR", R and R["yazima_hazir"] is False, R and R["yazima_hazir"])
    for ad, kesit, yml, bek in (
        ("case: eski adi reddeden dal onde", None, "x\n" + CASE.format(b=f'|"{YENI_PP}"', d=f'|"{YENI_PD}"').replace(
            'case "$FMT" in ', 'case "$FMT" in "Personalized Print") echo "::error::eski ad"; exit 1;; '), "TT disi"),
        ("demet if blogunda yeniden atanmis", KESIT.format(f=f', "{YENI_PP}", "{YENI_PD}"', b=f', "{YENI_PP}"', d=f', "{YENI_PD}"')
         + 'if True:\n    BASKI_FORMATLAR = ("Print",)\n', None, "BASKI_FORMATLAR bulunamadi"),
        ("demet fonksiyonda yeniden atanmis", KESIT.format(f=f', "{YENI_PP}", "{YENI_PD}"', b=f', "{YENI_PP}"', d=f', "{YENI_PD}"')
         + 'def f():\n    global DIJITAL_FORMATLAR\n    DIJITAL_FORMATLAR = ()\n', None, "DIJITAL_FORMATLAR bulunamadi"),
    ):
        dd = Path(tempfile.mkdtemp(prefix="fadh_")); _DIZIN.append(dd)
        hat_yaz(dd, True, kesit=kesit, yml=yml)
        e = M.hat_kapisi(str(dd))
        kk(f"hat kapisi {ad} -> FAIL", e and any(bek in x for x in e), e)
    for ad, metin in (("Personalized Print's", "Personalized Print's file."), ("Personalized Print/Digital", "Personalized Print/Digital."),
                      ("Personalized Digital, No Names", "Personalized Digital, No Names."), ("Personalized-Print", "Personalized-Print here."),
                      ("Personalized_Print", "Personalized_Print here."), ("&#xa0;", "Personalized&#xa0;Print here."),
                      ("<br>", "Personalized<br>Print here."), ("&amp;nbsp;", "Personalized&amp;nbsp;Print here.")):
        X = D(M, n=1, aciklama=f"{metin}\n{T.BEYAN}.")
        rc, _, R, _ = X.kuru(kosu=510)
        s = R and R["ilanlar"][0]
        kk(f"aciklama '{ad}' -> HATA (kor degisim yok)", rc == 1 and s["durum"] == "HATA" and "eslemede" in " ".join(s["neden"]), (rc, s))
    for ad, metin in (("eslemede olmayan tirnakli cumle", 'Choose "Personalized Print" (or Personalized Digital), or Digital, No Names.'),
                      ("Personalized Digital or Print", "Personalized Digital or Print."),
                      ("Personalized Print and Digital options", "Personalized Print and Digital options."),
                      ("Personalized Digital Download", "Personalized Digital Download."), ("A Personalized Print ships unframed", "A Personalized Print ships unframed."),
                      ("virgullu liste", "Formats: Personalized Print, Personalized Digital, Digital, No Names."),
                      ("Non-Personalized Print", "Non-Personalized Print is not offered."),
                      ("eslenen satirin bir harfi farkli", S8.replace("choose", "Choose"))):
        X = D(M, n=1, aciklama=f"{metin}\n{T.BEYAN}.")
        rc, _, R, ist = X.kuru(kosu=511)
        s_ = R and R["ilanlar"][0]
        kk(f"aciklama '{ad}' -> HATA (eslemede yok)", rc == 1 and s_["durum"] == "HATA" and "eslemede" in " ".join(s_["neden"]), (rc, s_))
    X = D(M, n=1)
    X.et.inv[X.il[0]]["products"][5]["offerings"][0]["price"]["amount"] = 499   # bir No Names teklifi hala 4.99
    rc, _, R, _ = X.kuru(kosu=513)
    kk("sira kapisi: No Names kismen 4.90 -> HATA", rc == 1 and "sira kapisi" in " ".join(R["ilanlar"][0]["neden"]), (rc, R and R["ilanlar"]))
    X = D(M, n=1)
    for p_ in X.et.inv[X.il[0]]["products"]:
        for pv in p_["property_values"]:
            if pv["property_name"] == "Size":
                pv["values"] = [pv["values"][0] + " (20×25cm)"]
    rc, _, R, _ = X.kuru(kosu=514)
    kk("RAPOR size_parantez_ilan = 1 (parantezli Size)", rc == 0 and R["size_parantez_ilan"] == 1 and R["ilanlar"][0]["size_parantez"] == 2,
       (rc, R and R.get("size_parantez_ilan")))
    for ad, ayar, bek, durum in (("PUT No Names kimligini degistirdi -> PASS + not", "nn_vid", "not:", "PASS"),
                                 ("PUT iki yeni adi ayni kimlikle -> FAIL", "ayni_id", "ayni value_ids", "FAIL"),
                                 ("PUT yeni ad bos value_ids -> FAIL", "bos_id", "bos", "FAIL")):
        X = D(M, n=1)
        rc, ok_, _, _ = X.kuru(kosu=520)
        X.et.ayar[ayar] = True
        rc, o, R, ist = X.yaz(ok_, 521, ["--tek", X.il[0]])
        kk(ad, R and R["ilanlar"][0]["durum"] == durum and bek in " ".join(R["ilanlar"][0]["neden"]), (rc, R and R["ilanlar"]))

    # son tur ekleri
    X = D(M, n=1)
    rc, ok_, _, _ = X.kuru(kosu=530)
    X.et.ayar["gecici_kimlik"] = 2   # geri_oku 1 okuma (dogrulama tutar) + 1. yeniden okuma bozuk; 2. yeniden okuma duzgun
    rc, _, R, ist = X.yaz(ok_, 531, ["--tek", X.il[0]])
    kk("kimlik: ilk okumalar yinelenen kimlik, yeniden okumada duzgun -> PASS", rc == 0 and R["ilanlar"][0]["durum"] == "PASS", (rc, R and R["ilanlar"]))
    X = D(M, n=1)
    rc, ok_, _, _ = X.kuru(kosu=532)
    X.et.ayar.update(gecici_kimlik=2, gecici_sonra_yan=True)
    rc, _, R, ist = X.yaz(ok_, 533, ["--tek", X.il[0]])
    kk("kimlik: yeniden okumada kimlik duzgun ama envanter farki -> FAIL", rc == 1 and R["ilanlar"][0]["durum"] == "FAIL"
       and "envanter" in " ".join(R["ilanlar"][0]["neden"]), (rc, R and R["ilanlar"]))
    for ad, yml in (("case: bozuk dal (parantezsiz)", "x\n" + CASE.format(b=f'|"{YENI_PP}"', d=f'|"{YENI_PD}"').replace('case "$FMT" in ', 'case "$FMT" in "Print" TT=baski;; ')),
                    ("case: tek tirnakli eski ad reddi", "x\n" + CASE.format(b=f'|"{YENI_PP}"', d=f'|"{YENI_PD}"').replace('case "$FMT" in ', "case \"$FMT\" in 'Personalized Print') echo red; exit 1;; ")),
                    ("case: kacisli eski ad reddi", "x\n" + CASE.format(b=f'|"{YENI_PP}"', d=f'|"{YENI_PD}"').replace('case "$FMT" in ', 'case "$FMT" in Personalized\\ Print) echo red; exit 1;; '))):
        dd = Path(tempfile.mkdtemp(prefix="fadh_")); _DIZIN.append(dd)
        hat_yaz(dd, True, yml=yml)
        e = M.hat_kapisi(str(dd))
        kk(f"hat kapisi {ad} -> FAIL", bool(e), e)
    for ad, metin in (("'Personalized Digital, no names'", "Personalized Digital, no names."), ("'Personalized Digital , No Names'", "Personalized Digital , No Names.")):
        X = D(M, n=1, aciklama=f"{metin}\n{T.BEYAN}.")
        rc, _, R, _ = X.kuru(kosu=535)
        kk(f"aciklama {ad} -> HATA (kor degisim yok)", rc == 1 and R["ilanlar"][0]["durum"] == "HATA", (rc, R and R["ilanlar"]))

    # Merkez dogrulamasi O2 / O3 ekleri
    esl_yol = Path(tempfile.mkdtemp(prefix="fade_")) / "esleme.json"; _DIZIN.append(esl_yol.parent)
    esl_yol.write_text(json.dumps({"satir": {S8: "1. Format: choose Digital, No Names or Personalized Print."}, "cumle": {}}))
    asil_e = M.ESLEME_DOSYA
    M.ESLEME_DOSYA = esl_yol
    try:
        X = D(M, n=1, aciklama=S8 + "\n" + T.BEYAN + ".")
        rc, _, R, _ = X.kuru(kosu=540)
    finally:
        M.ESLEME_DOSYA = asil_e
    kk("esleme sonucunda tam eski ad kaliyor -> HATA", rc == 1 and "kaldi" in " ".join(R["ilanlar"][0]["neden"]), (rc, R and R["ilanlar"]))
    X = D(M, n=3)
    rc, ok_, _, _ = X.kuru(kosu=541)
    rc, op, _, _ = X.yaz(ok_, 542, ["--tek", X.il[0]])
    X.aktar(op)
    X.et.inv[X.il[1]]["products"][0]["offerings"][0]["quantity"] = 4   # canli != plan
    rc, _, R, ist = X.yaz(ok_, 543, ["--pilot-rapor", str(op / "RAPOR.json"), "--pilot-onay", "542"])
    kk("toplu: HATA (canli != plan) -> sonraki ilan KALAN (kosu DUR), yazim yok", rc == 1
       and [x["durum"] for x in R["ilanlar"]] == ["ZATEN", "HATA", "KALAN"] and not yaz_istek(ist), (rc, R and [x["durum"] for x in R["ilanlar"]]))
    for ad, kod, bek in (("Drive ONCE yedegi yazilamadi (rclone 1) -> HATA, PUT yok", 1, "HATA"),
                         ("Drive ONCE yedegi yazildi (rclone 0) -> PASS", 0, "PASS")):
        X = D(M, n=1)
        rc, ok_, _, _ = X.kuru(kosu=545)
        b = X.d / "bin"; b.mkdir(exist_ok=True)
        (b / "rclone").write_text(f"#!/bin/sh\nexit {kod}\n"); (b / "rclone").chmod(0o755)
        yol0 = os.environ["PATH"]; os.environ["PATH"] = f"{b}:{yol0}"
        try:
            rc, _, R, ist = X.yaz(ok_, 546, ["--tek", X.il[0], "--kayit-uzak", "gdrive:OFIS/FORMAT_ADLARI/546"])
        finally:
            os.environ["PATH"] = yol0
        kk(ad, R and R["ilanlar"][0]["durum"] == bek and (bool(yaz_istek(ist)) == (kod == 0)), (rc, R and R["ilanlar"], yaz_istek(ist)))
    X = D(M, n=1)
    X.et.ilan[X.il[0]]["personalization_instructions"] = "Leave blank for Personalized Digital"
    rc, _, R, _ = X.kuru(kosu=547)
    kk("personalization_instructions'ta eski ad -> HATA", rc == 1 and "kisisel_talimat" in " ".join(R["ilanlar"][0]["neden"]), (rc, R and R["ilanlar"]))
    X = D(M, n=2)
    rc, ok_, _, _ = X.kuru(kosu=548)
    rc, _, R, ist = X.yaz(ok_, 549, ["--tek", "9300000077"])
    kk("--tek ilan listesinde degil -> DUR", isinstance(rc, SystemExit) and "--tek" in str(rc) and not yaz_istek(ist), rc)
    X = D(M, n=1)
    X.et.inv[X.il[0]]["products"][2]["property_values"].append(copy.deepcopy(X.et.inv[X.il[0]]["products"][2]["property_values"][0]))
    rc, _, R, _ = X.kuru(kosu=550)
    kk("bir urunde iki Format degeri -> HATA", rc == 1 and "tek Format" in " ".join(R["ilanlar"][0]["neden"]), (rc, R and R["ilanlar"]))

    # son tur ekleri: davranis kapisi, ayristirici kenarlari, CR
    on88 = (HAT_FIKSTUR / "pr88_7530544" / "scripts/siparis_onizle/siparis_v2_on_denetim.py").read_text(encoding="utf-8")
    k88 = (HAT_FIKSTUR / "pr88_7530544" / "scripts/siparis_onizle/kesit_olcum.py").read_text(encoding="utf-8")
    a_pw = 'return renk == "MIDNIGHT_BLUE" or (renk == "PURE_WHITE" and fmt in BASKI)'
    a_fmt = "    if fmt not in BASKI + DIJITAL:"
    assert a_pw in on88 and a_fmt in on88
    for ad, on, kesit, bek, gecmeli in (
        ("denetle sabit eski listeyle", on88.replace(a_fmt, '    if fmt not in ("Print", "Personalized Print", "Digital File", "Digital, No Names", "Personalized Digital"):'),
         None, "reddediyor", False),
        ("renk_format_izinli PURE_WHITE sabit eski liste", on88.replace(a_pw, 'return renk == "MIDNIGHT_BLUE" or (renk == "PURE_WHITE" and fmt in ("Print", "Personalized Print"))'),
         None, "PURE_WHITE", False),
        ("renk_format_izinli PURE_WHITE dijitale de izin", on88.replace(a_pw, 'return renk in ("MIDNIGHT_BLUE", "PURE_WHITE")'), None, "PURE_WHITE", False),
        ("kesit_olcum 'import *'", None, k88 + "\nfrom siparis_v2_on_denetim import *  # noqa\n", "kez baglaniyor", False),
        ("on_denetim islev ici yerel BASKI degiskeni (yanlis FAIL olmamali)", on88 + "\n\ndef _yerel():\n    BASKI = 1\n    return BASKI\n", None, "", True),
        ("on_denetim islevde global BASKI atamasi", on88 + "\n\ndef _g():\n    global BASKI\n    BASKI = ()\n", None, "kez baglaniyor", False),
        ("kesit goreli import", None, k88.replace("from siparis_v2_on_denetim import BASKI", "from .siparis_v2_on_denetim import BASKI"), "goreli", False),
        ("on_denetim calismiyor (sozdizimi)", on88 + "\nBOZUK = (\n", None, "", False),
    ):
        dd = Path(tempfile.mkdtemp(prefix="fadh_")); _DIZIN.append(dd)
        hat_yaz(dd, True, on=on, kesit=kesit)
        e = M.hat_kapisi(str(dd))
        kk(f"hat kapisi {ad} -> {'PASS' if gecmeli else 'FAIL'}", (e == []) if gecmeli else (bool(e) and any(bek in x for x in e)), e)
    X = D(M, n=1, aciklama=S8 + "\r\n" + T.BEYAN + ".")
    rc, _, R, _ = X.kuru(kosu=560)
    kk("aciklamada CR satir sonu -> HATA (satir sonlari degismez)", rc == 1 and "CR" in " ".join(R["ilanlar"][0]["neden"]), (rc, R and R["ilanlar"]))
    X = D(M, n=1)
    rc, _, R, _ = X.kuru(kosu=425)
    kk("RAPOR: size_parantez alani ve yazima_hazir", R and "size_parantez_ilan" in R and R["yazima_hazir"] is True, R and {k_: R.get(k_) for k_ in ("size_parantez_ilan", "yazima_hazir")})
    kk("ag: gercek ag cagrisi yok", not T.AG_DENEME, T.AG_DENEME[:3])
    return sonuc


MUTASYONLAR = [
    ("yazimda hat kapisi yok", [("    if yazim and hat:\n", "    if False:\n")]),
    ("hat: BASKI / DIJITAL grubu bakilmiyor", [('            if grup in ("tum", tt) and isim not in deger:\n', '            if grup == "tum" and isim not in deger:\n')]),
    ("hat: FORMATLAR bakilmiyor", [('            if grup in ("tum", tt) and isim not in deger:\n', '            if grup == tt and isim not in deger:\n')]),
    ("hat: case dali bakilmiyor", [("            if dal.get(isim) != tt:\n", "            if False:\n")]),
    ("hat: case dali yalniz varlik", [("            if dal.get(isim) != tt:\n", "            if isim not in dal:\n")]),
    ("hat: tek case satiri kapisi yok", [("    if len(satir) != 1:\n        return None\n", "    if not satir:\n        return None\n")]),
    ("esleme ters", [('ESLEME = {"Personalized Digital": "Digital, Your Names", "Personalized Print": "Printed, Your Names"}',
                      'ESLEME = {"Personalized Digital": "Printed, Your Names", "Personalized Print": "Digital, Your Names"}')]),
    ("govde adi degistirmiyor", [("                pv[\"values\"] = [yeni]\n                pv.pop(\"value_ids\", None)\n",
                                  "                pv.pop(\"value_ids\", None)\n")]),
    ("beklenen adi degistirmiyor", [("    e = copy.deepcopy(F.kanon(inv0, vid=False))\n    for i, yeni in ren.items():\n",
                                     "    e = copy.deepcopy(F.kanon(inv0, vid=False))\n    for i, yeni in {}.items():\n")]),
    ("oteki alan kapisi yok", [("        if n:\n            h.append(f\"{alan}", "        if False:\n            h.append(f\"{alan}")]),
    ("AI beyan on kontrolu yok", [('    if not beyan_var(yeni, "en"):\n', "    if False:\n")]),
    ("Format kume kapisi yok", [('    tur = "eski" if kume == ESKI_KUME else ("yeni" if kume == YENI_KUME else None)\n',
                                 '    tur = "yeni" if kume == YENI_KUME else "eski"\n')]),
    ("zaten yeni HATA yok", [('    if tur == "yeni":\n', "    if False:\n")]),
    ("plan uyusmazliginda yazma", [("    if farklar:\n", "    if False:\n")]),
    ("dogrulama atlama", [("    c1, f = F.geri_oku(api, shop, lid, inv_bek, k0, ozet0)\n    F.yaz_json(ilan_dir / \"SONRA.json\", dict(ilan=lid, ts_utc=F.simdi(), **(c1 or {})))\n    neden",
                           "    c1, f = F.geri_oku(api, shop, lid, inv_bek, k0, ozet0)\n    f = []\n    F.yaz_json(ilan_dir / \"SONRA.json\", dict(ilan=lid, ts_utc=F.simdi(), **(c1 or {})))\n    neden")]),
    ("ad kapisi uzunluk yok", [("    h = [f\"'{a}': {len(a)} karakter\" for a in ESLEME.values() if not 1 <= len(a) <= AD_AZAMI]\n", "    h = []\n")]),
    ("ad kapisi parantez yok", [("    h += [f\"'{a}': parantez\" for a in ESLEME.values() if \"(\" in a or \")\" in a]\n", "")]),
    ("plan esleme esitligi yok", [('        if g.get("esleme") != ESLEME or g.get("ilanlar") != L:\n', '        if g.get("ilanlar") != L:\n')]),
    ("pilot kapisi yok", [("        if len(L) > 1:\n            F.pilot_kapisi", "        if False:\n            F.pilot_kapisi")]),
    ("bag onarimi yok", [('    if f and all(x.startswith("BAG:") for x in f):\n', "    if False:\n")]),
    ("kuru salt okuma yok", [("        salt_okur(api)\n", "        pass\n")]),
    ("esleme satiri kullanilmiyor", [("        if satir in sat:\n", "        if False:\n")]),
    ("esleme cumlesi kullanilmiyor", [("                if x in cum:\n", "                if False:\n")]),
    ("eslemede olmayan HATA degil", [('            h.append(f"aciklama satir {i}: eski ad eslemede olmayan', '            (f"aciklama satir {i}: eski ad eslemede olmayan')]),
    ("kalinti kapisi yok", [("        if ad_re(eski).search(yeni):\n", "        if False:\n")]),
    ("kuru fark dosyasi yazilmiyor", [('                (ilan_dir / "ACIKLAMA_SONRA.txt").write_text(sonra, encoding="utf-8")\n', "")]),
    ("BAGLAM yazilmiyor", [("            w.writerows(baglam_tum)\n", "")]),
    ("varlik cozulmeden esleme", [('    dn = html.unescape(str(d or ""))\n    out, baglam', '    dn = str(d or "")\n    out, baglam')]),
    ("hat: on_denetim bakilmiyor", [('    hedef = [("siparis_v2_on_denetim", "BASKI", "baski"), ("siparis_v2_on_denetim", "DIJITAL", "dijital"),\n             ("siparis_v2_on_denetim", "FORMATLAR", "tum"), ',
                                     '    hedef = [')]),
    ("hat: import izlenmiyor", [("                    return coz(kok, n.module, al.name, iz + ((modul, ad),))\n", "                    return None, \"import\"\n")]),
    ("hat: toplam ifadesi cozulmuyor", [("    if isinstance(v, ast.BinOp) and isinstance(v.op, ast.Add):\n", "    if False:\n")]),
    ("hat: tek baglama kapisi yok", [("    if _bag_sayisi(agac, ad) != 1:\n        return None, f\"{yol}:", "    if _bag_sayisi(agac, ad) < 1:\n        return None, f\"{yol}:")]),
    ("davranis kapisi yok", [("    e += davranis_kapisi(kok)\n", "")]),
    ("davranis: PURE_WHITE bakilmiyor", [("        if (r.get(\"PURE_WHITE\") == \"\") != pw_bek or bool(r.get(\"izin_PURE_WHITE\")) != pw_bek:\n", "        if False:\n")]),
    ("davranis: denetle MIDNIGHT_BLUE bakilmiyor", [('        if r.get("MIDNIGHT_BLUE") != "":\n', "        if False:\n")]),
    ("ayristirici: import * sayilmiyor", [(' or al.name == "*")', ")")]),
    ("ayristirici: global sayilmiyor", [("                g = any(isinstance(y, ast.Global) and ad in y.names for y in ast.walk(x))\n", "                g = False\n")]),
    ("ayristirici: islev ici yerel sayiliyor", [("                gez(x, g)\n                continue\n", "                gez(x, True)\n                continue\n")]),
    ("ayristirici: goreli import kapisi yok", [("        if isinstance(n, ast.ImportFrom) and n.level:\n", "        if False:\n")]),
    ("CR kapisi yok", [('    if "\\r" in str(d or ""):\n', "    if False:\n")]),
    ("hat: girdi FORMATLAR bakilmiyor", [('        hedef.append(("siparis_v2_girdi", "FORMATLAR", "tum"))\n', "        pass\n")]),
    ("hat: eski adlar istenmiyor", [('             "Personalized Print": "baski", "Personalized Digital": "dijital", SABIT: "dijital"}', "             }")]),
    ("hat: glob / cift / TT disi dal kapisi yok", [('    elif "__glob__" in dal or "__cift__" in dal or "__komut__" in dal or "__bozuk__" in dal:\n', "    elif False:\n")]),
    ("sira kapisi yok", [('    if not nn or any((o.get("price") or {}).get("amount") != round(F.YENI * F.BOLEN) for o in nn):\n', "    if False:\n")]),
    ("Format bagli gorsel kapisi yok", [('    if pid is not None and any(int(x.get("property_id") or 0) == int(pid) for x in c["vimg"]):\n', "    if False:\n")]),
    ("kimlik kapisi yok", [("        f = kimlik_sorun(c0[\"inventory\"], c1[\"inventory\"])\n", "        f = []\n")]),
    ("No Names notu yok", [('    return [] if a == b else [f"not:', '    return [] if True else [f"not:')]),
    ("kimlik: bos value_ids kapisi yok", [('    f += [f"Format \'{v}\' value_ids bos" for v, s in m1.items() if () in s]\n', "")]),
    ("kimlik yeniden okuma yok", [("        for _ in range(2):   # kimlik kapisi", "        for _ in range(0):   # kimlik kapisi")]),
    ("kimlik yeniden okumada dogrulama yok", [("            f = F.dogrula(c1, inv_bek, k0, ozet0) or kimlik_sorun(", "            f = [] or kimlik_sorun(")]),
    ("case bozuk dal kapisi yok", [('            out["__bozuk__"] = dal[:40]\n', "            pass\n")]),
    ("case TT disi her dal kapisi yok", [("                out[\"__komut__\"] = desen.strip()   # '*' disinda", "                pass   # '*' disinda")]),
    ("kimlik: ayni value_ids kapisi yok", [("    if len(set(tekil)) != len(tekil):\n", "    if False:\n")]),
    ("fiyat 490 kapisi yok (yazim)", [("    if yazim and fiy:\n", "    if False:\n")]),
    ("fiyat 490: BITTI sayilmiyor", [("    if eksik:\n", "    if False:\n")]),
    ("fiyat 490: YARIM sayilmiyor", [("    if yarim:\n", "    if False:\n")]),
    ("yazima_hazir kapiyi yok sayar", [("             yazima_hazir=bool(tamam and not hat),", "             yazima_hazir=bool(tamam),")]),
    ("size_parantez hep 0", [("             size_parantez=len(size_p))", "             size_parantez=0)")]),
    ("sira kapisi any -> all", [('    if not nn or any((o.get("price") or {}).get("amount") != round(F.YENI * F.BOLEN) for o in nn):\n',
                                 '    if not nn or all((o.get("price") or {}).get("amount") != round(F.YENI * F.BOLEN) for o in nn):\n')]),
    ("genis sayim eski desen", [('GENIS = re.compile(r"personali[sz]ed(?:[\\s_/-]|&nbsp;|&#160;|&#x0*a0;|\\xa0|<br\\s*/?>|&amp;nbsp;)+(?:print|digital)", re.I)',
                                 'GENIS = re.compile(r"personali[sz]ed(?:\\s|&nbsp;|&#160;|\\xa0)+(?:print|digital)", re.I)')]),
    ("state kapisi yok", [('    if L.get("state") != "active":\n', "    if False:\n")]),
    ("urun sayisi kapisi yok", [("    if urun_n != F.URUN_N:\n", "    if False:\n")]),
    ("YARIM kapisi yok", [("            if yk and yk.is_file():\n", "            if False:\n")]),
    ("kota kapisi yok (okuma sonrasi)", [("    if api.remaining is None or int(api.remaining) < ISTEK_YAZ + KOTA_SINIRI:\n", "    if False:\n")]),
    ("BITTI esitligi yok", [("                if not bs:\n", "                if True:\n")]),
    ("PATCH sonrasi dogrulama yok", [('        c1, f = F.geri_oku(api, shop, lid, inv_bek, k0, dict(ozet0, description_sha=F.sha(F.ac_norm(yeni))))\n',
                                      "        f = []\n")]),
    ("Kesinti yakalanmiyor", [("        except (SystemExit, Exception, F.Kesinti) as e:", "        except (SystemExit, Exception) as e:")]),
    ("property_id tek kapisi yok", [("    if len(pids) != 1:\n", "    if False:\n")]),
    ("value_ids tek kapisi yok", [("        if len(s) != 1:\n            h.append(f\"'{v}' value_ids", "        if False:\n            h.append(f\"'{v}' value_ids")]),
]


def mutasyon_kos():
    asil = KAYNAK_PY.read_text(encoding="utf-8")
    idx = []
    for j, (kural, degis) in ci_parca.sec(MUTASYONLAR):
        idx.append(j)
        m = asil
        for eski, yeni in degis:
            if m.count(eski) != 1:
                k(f"MUTASYON {kural}: kaynak metni {m.count(eski)} kez (1 olmali)", False, eski[:80])
                break
            m = m.replace(eski, yeni)
        else:
            try:
                if kural == "kuru salt okuma yok":
                    fail = [] if salt_okur_test(modul(m)) else ["salt okuma"]
                else:
                    fail = [ad for ad, ok in takim(modul(m), rapor=False) if not ok]
            except KeyboardInterrupt:
                raise
            except BaseException as e:   # noqa: BLE001
                fail = [f"istisna {str(e)[:80]}"]
            k(f"MUTASYON {kural}: takim FAIL veriyor ({len(fail)} test)", bool(fail), "mutasyon yakalanmadi")
    return idx


def salt_okur_test(M):
    """kuru kosuda yazma cagrisi salt_okur ile DUR -> True."""
    X = D(M, n=1)
    asil = M.calistir

    def yazmaya_calis(api, shop, a):
        api.put_json(f"/listings/{T.IDS[0]}/inventory?max_variations_supported=3", {"products": []})
        return [], {}, []
    M.calistir = yazmaya_calis
    try:
        rc, _, _, ist = X.kuru(kosu=190)
    finally:
        M.calistir = asil
    return rc != 0 and not yaz_istek(ist) and "salt okuma" in str(rc)


def main():
    try:
        M = modul()
        ilk = ci_parca.oku()[0] == 0   # temel takim yalniz parca 0'da (test sayisi parcalar toplaminda ayni kalir)
        idx = []
        if ilk:
            takim(M)
            k("kuru: yazma cagrisi salt_okur ile DUR", salt_okur_test(M))
        if "--mutasyonsuz" not in sys.argv:
            idx = mutasyon_kos()
    finally:
        for d in _DIZIN + T._DIZIN:
            shutil.rmtree(d, ignore_errors=True)
    n, ok = len(SONUC), sum(SONUC)
    ci_parca.yaz("format_adlari", len(MUTASYONLAR), idx, SONUC)
    print(f"SONUC: {ok}/{n} PASS", flush=True)
    return 0 if ok == n and n else 1


if __name__ == "__main__":
    sys.exit(main())
