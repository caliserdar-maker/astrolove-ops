#!/usr/bin/env python3
"""CAM PLAQUE (CAM) + AKRILIK PLAQUE (STD; eski adlar: cam odul / standee): 78 burc cifti x 2 = 156 Etsy TASLAK ilani (Merkez 9 Ara 2026; yeni_urun_plan/PLAN.md
bolum 2, 4.2, 4.4, 5, 6, 7; PLAN_ETSY_CAMSTD.md). YAYIN YOK, DELETE YOK, updateListing YOK (CLAUDE.md 7 Eyl: taslagi yayina alir);
PATCH yalniz acil {"state": "inactive"}. Desen: by78_taslak.py (asamalar, kaldigi yerden devam), kupa_taslak.py / ornament_taslak.py
(Kilitli istemci, tek POST, BELIRSIZ isareti, geri okuma). Tum istekler ortak istemciden (etsy_common.Etsy._call / post_file) gecer:
html_coz, RU kapisi, AI beyan kapisi (artwork_kabul_cam baglaminda: ARTWORK_NOTE_CAM beyan sayilir), metin yasak kapisi, kota tabani 10.

Modlar:
  --kuru             YALNIZ GET. 156 ilanin tam yukunu (olustur / envanter / gorsel / video / kisisellestirme / nitelik) kurar, her alani
                     kapilardan gecirir; Etsy'den taxonomy + nitelik, kargo profilleri, bolumler, uretim ortaklari, hazirlik tanimlari,
                     iade politikasi ve ayni baslikli ilanlari okur. Cikti OUT/KURU_RAPOR.json + OUT/KURU_OZET.md. Yazma cagrisi
                     SaltOkur istemcisinde durur (SystemExit). Secilemeyen deger (taxonomy, nitelik, uretim ortagi, kargo cikis posta
                     kodu / teslim gunu, kisisellestirme metni) tahminle yazilmaz: KURU_OZET "Merkez karari". Olcum (olculen | kodda):
                     hazirlik birimi alani, geri okuma GET sayisi + gorsel boyut alanlari (var olan bir ilanda), 78 ciftte ortak
                     gorsel; uyusmazlik "Merkez karari"na yazilir (yazimdan once kod duzeltilir).
  --yaz pilot|parti5|parti20|hepsi
                     ETSY'YE YAZAR. Ortamda CAMSTD_YAZ_ONAY=<mod> yoksa HICBIR istek gitmeden durur. pilot = CAM-CANCER_LIBRA +
                     STD-CANCER_LIBRA; parti5/parti20/hepsi iki pilot tamamlanmadan ve pilot onayi CAMSTD_ONAYLI_TAMAM=
                     "CAM-CANCER_LIBRA:<lid>,STD-CANCER_LIBRA:<lid>" (DURUM'daki pilot listing_id'leri; Merkez pilotu gordu)
                     olmadan calismaz; pilot girdisinin (metin CSV, 2 aciklama, KARAR, GORSEL_LISTE) sha256'si ve yazim yuku ozeti
                     (yuk_ozet: tam govde, envanter, kutular, nitelikler, gorsel / video istekleri, urun sabitleri) ilk pilot yaziminda
                     DURUM pilot_girdi'ye yazilir, parti girdisi / yuku bundan farkliysa DUR-ON; parti oncesi iki pilot Etsy'de okunur
                     (draft + baslik + kategori + kargo / bolum / iade / ortak / fiyat / envanter magaza kaydiyla ayni, yoksa DUR);
                     partiler ARASI onay yok, her
                     parti ilk kapi FAIL'inde kendiliginden DUR. DURUM'da kaydi olmayan ayni baslikli taslak: DUR. Gorsel
                     atlama ve geri okuma DURUM gorsel kaydina (sha + listing_image_id) ve boyuta bakar. Sira: CAM-CANCER_LIBRA, STD-CANCER_LIBRA, sonra cift
                     alfabetik CAM-x, STD-x. Ilan basina: olustur (tek POST) -> envanter (SKU/fiyat/stok/hazirlik) -> gorseller sirali
                     -> video -> kisisellestirme (3 kutu) -> nitelikler -> tam geri okuma. Bolum, kargo profili, hazirlik (islem suresi),
                     iade ve uretim ortagi createDraftListing govdesindedir (sonradan updateListing YOK). Her asamadan sonra state
                     okunur; "active" -> aninda inactive + DUR (cikis 2). Ilk FAIL'de DUR (CLAUDE.md Etsy toplu yazim 3).
  --profil-olustur   CAMSTD_YAZ_ONAY=profil-olustur ister. Yalniz hazirlik tanimi (made_to_order cam 4-6, standee 5-7), bolum
                     ("Zodiac Glass Plaques", "Zodiac Acrylic Plaques") ve kargo profili ("Glass Plaque US", "Acrylic Plaque US"; ABD +
                     everywhere else, ikisi de 9,90 / 9,90 $; Serdar 11 Ara: tum dunya) olusturur; ada gore idempotent; ilan yazmaz. POST tek gonderim (5xx'te yeniden gonderilmez; GET ile
                     bakilir: tam 1 kayit -> o, yoksa DUR); ayni ad / tanimla birden fazla kayit -> DUR (sessiz secim yok).
Girdi: --metin ILAN_METIN_156.csv, --aciklama-cam ACIKLAMA_CAM.txt, --aciklama-standee ACIKLAMA_STANDEE.txt, --gorsel-liste
       GORSEL_LISTE.csv (sku,sira,tur,yol,sha256,alt_metin; tur gorsel|video; yol --gorsel-kok'e gore ya da mutlak), --karar
       KARAR_CAMSTD.json (Merkez kararlari; sema KARAR_SEMA), --out OUT. Ortam: ETSY_API_KEY, ETSY_SHARED_SECRET, ETSY_SHOP_ID,
       TOKEN_FILE. Eksik / sha'si tutmayan gorsel: o ilan yazilmaz (DUR).
"""
import argparse
import csv
import hashlib
import html
import itertools
import json
import os
import re
import struct
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import etsy_common as EC  # noqa: E402
from etsy_common import (AI_BEYAN, ARTWORK_NOTE, ARTWORK_NOTE_CAM, KOTA_SINIRI, Etsy, TokenStore, artwork_kabul_cam,  # noqa: E402
                         beyan_var, html_coz, mask, metin_yasak_kapisi)
import cam_std_etsy_oku as OKU  # noqa: E402  (olculmus salt okuma uclari: liste / duz, kesik okuma DUR)

KOTA_MIN = KOTA_SINIRI                       # 10 (Serdar 15 ve 24 Eki); degistirilmez
BURCLAR = ["ARIES", "TAURUS", "GEMINI", "CANCER", "LEO", "VIRGO", "LIBRA", "SCORPIO", "SAGITTARIUS", "CAPRICORN", "AQUARIUS", "PISCES"]
CIFTLER = sorted("_".join(sorted(p)) for p in itertools.combinations_with_replacement(BURCLAR, 2))   # 78, alfabetik anahtar
URUN = {   # PLAN.md bolum 6 (fiyat, kargo, islem suresi, bolum, profil adi) ve bolum 3 / siparis_cam_std.SINIR (isim / mesaj;
           # Serdar 10 Ara: kutular poster ilanlariyla ayni, mesaj cam ve standee 35)
    "cam": dict(onek="CAM", fiyat=89.90, profil="Glass Plaque US", bolum="Zodiac Glass Plaques", hazirlik=(4, 6), isim=11, mesaj=35,
                malzeme=["Glass"], baslik_urun="Glass Plaque",
                yasak=[("crystal (camda yasak)", r"\bcrystals?\b"), ("gold (camda yasak)", r"\bgold(?:en)?\b")],
                yasak_metin=[("print (camda baski yok, gravur)", r"\bprint(?:ed|ing|s|able)?\b|\buv[\s-]+print")], baslik_sonek="Custom Personalized Engraved Zodiac Gift", fiil="Engraved",
                yasak_kutu=[("print (camda kutu/talimat 'Engraved in capitals')", r"\bprint(?:ed|ing|s|able)?\b")]),
    "standee": dict(onek="STD", fiyat=59.90, profil="Acrylic Plaque US", bolum="Zodiac Acrylic Plaques", hazirlik=(5, 7), isim=11, mesaj=35,
                    malzeme=["Acrylic"], baslik_urun="Acrylic Plaque",
                    yasak=[("wooden (standee'de yasak)", r"\bwooden\b")],
                    yasak_metin=[("engrave (akrilikte gravur yok, baski)", r"\bengrav\w*")], baslik_sonek="Custom Personalized Printed Zodiac Gift", fiil="Printed",
                    yasak_kutu=[("engrave (akrilikte kutu/talimat 'Printed in capitals')", r"\bengrav\w*")]),
}
# Fiyat ve kargo: Serdar 11 Ara 2026 (nihai): cam 89.90, standee 59.90, kargo 9.90, TUM DUNYA (onceki "yalniz ABD" ve 99.90 / 49.90 gecersiz).
# Profil: cikis ABD; hedef ABD (teslim gunu KARAR kargo alanindan) + everywhere else (destination_region "none", teslim DUNYA_TESLIM).
# Ek urun ucreti de 9,90 $ (Serdar 11 Ara: her urun icin ayri 9,90; 4,90 yok), ABD ve dunya.
KARGO = dict(ulke="US", ilk=9.90, ek=9.90)
DUNYA = "NONE"                               # profil_hedef anahtari: everywhere else (destination_region "none")
DUNYA_TESLIM = (7, 21)                       # everywhere else teslim gunu (depo kurali: by78 "everywhere else 7-21", 6 Eyl Mo)


def kargo_hedef():
    """Profilde beklenen hedefler (profil_hedef bicimi, sirali): ABD ve everywhere else, ikisi de ilk / ek ucret KARGO'dan."""
    return sorted([(KARGO["ulke"], KARGO["ilk"], KARGO["ek"]), (DUNYA, KARGO["ilk"], KARGO["ek"])])
IADE_ID = 1513990287785                      # magazadaki tek iade politikasi: iade yok, degisim yok (ETSY_OKU_48341387942)
WHO, WHEN, TUR, STOK = "i_did", "made_to_order", "physical", 999
ORTAK_YASAK = [("poster", r"\bposters?\b"), ("premium", r"\bpremium\b"), ("exclusive", r"\bexclusive\b"),
               ("one of a kind", r"\bone[\s-]+of[\s-]+a[\s-]+kind\b"), ("eski AI cumlesi", re.escape(AI_BEYAN["en"])),
               ("AI ifadesi", r"\bAI\b|artificial\s+intelligence"),
               # 12 Ara SEO nihai (Serdar: urun adi plaque; award / standee kullanilmaz): 10 dilde eski adlar (G5 taramasi), PR #151 inceleme YUKSEK
               ("award / standee ve cevirileri", r"\bawards?\b|\bstandees?\b|\btrophy\b|\btrophies\b|\btroph[ée]e?s?\b|\btrof[ée]us?\b|\btrofe[oi]s?\b|\btrofeum\b|\btrofee[ns]?\b|\bAufsteller\w*|\bAuszeichnung\w*|"
                r"\butm[äa]rkelse\w*|\bnagrod\w*|наград|アワード")]
TIRE = re.compile("[‒–—―−]")
BASLIK_MAX, ETIKET_SAY, ETIKET_MAX, SKU_MAX, ALT_MAX = 140, 13, 20, 32, 250
TALIMAT_MAX = 120                            # Etsy "Custom options" paneli talimat siniri (kupa_taslak.py:266, 19 Eki olcum)
GORSEL_MAX = 20                              # Etsy ilan basina gorsel (cl_galeri_degistir.py:5)
KISA_KENAR_MIN = 2000                        # etsy_aktif_denetim.py:22 (kenar < 2000 px FAIL)
VIDEO_MAX_BAYT = 100 * 1024 * 1024           # video_yukle_78.py:29-31 (< 100 MB; 5-15 sn uretim MANIFEST'inde)
PILOTLAR = ["CAM-CANCER_LIBRA", "STD-CANCER_LIBRA"]   # Merkez 10 Ara (inceleme 4): pilot iki ilan, iki urun
PILOT = PILOTLAR[0]
MODLAR = {"pilot": 2, "parti5": 5, "parti20": 20, "hepsi": None}
VIDEO_MODLAR = {"video1": 1, "video20": 20, "video": None}   # 12 Ara Merkez: yalniz-video (yazilmis taslaga eksik videoyu ekler; baska hicbir sey yazmaz)
VIDEO_ISTEK = 12                             # ilan basi en cok: GET ilan 1 + GET video 1 + POST 1 + geri okuma <= 6 GET + son GET ilan 1 (+ acil PATCH/GET 2)
ONAY = "CAMSTD_YAZ_ONAY"
PARTI_ONAY = "CAMSTD_ONAYLI_TAMAM"           # Merkez 10 Ara: YALNIZ pilot onayi (Merkez iki pilotu gorup onaylar); partiler ARASI onay yok
# Pilot onayi pilot ilanlarin listing_id'lerine bagli (Merkez 10 Ara): CAMSTD_ONAYLI_TAMAM = "CAM-CANCER_LIBRA:<lid>,STD-CANCER_LIBRA:<lid>"
# (pilot_onay_deger(DURUM)); parti basina degismez. Pilot yeniden olusursa (yeni lid) eski onay gecmez.
ISTEK_PAY = 10                               # geri okuma: gorsel/video hazir olana dek en cok 5 ek tur x 2 GET (yaz_ilan geri okuma)
HAZIRLIK_BIRIM = "days"                      # hazirlik tanimi OLUSTURMA birimi (createShopReadinessStateDefinition processing_time_unit; Etsy enum
#                                              days / weeks, ornament_taslak.py:222-223). Okuma yaniti birim DONDURMEZ (kuru 48499949432, 10 Ara):
HAZIRLIK_GUN = ("min_processing_days", "max_processing_days")   # tanim yanitindaki olculen gun alanlari; eslesme bunlarla (ornament_taslak.py:218)
ORTAK_GORSEL = {}                            # {dosya adi: sha256}: cift adi tasimayan ortak kart. Merkez 10 Ara: yalniz 78 ciftin HEPSINDE sha
                                             # ayni olan gorsel (kuru kosu olcer, "olcum.ortak_gorsel"); sha uymazsa FAIL. 10 Ara olcumu: yok (bos)
GERI_OKUMA_GET = 6                           # geri okuma tek tur GET sayisi (gorsel + video + ilan + envanter + kutular + nitelik); kuru olcer
ASAMA = ["olusturuldu", "envanter", "gorseller", "video", "kisisel", "nitelik", "tamam"]
ISTEK_SABIT = 17                             # ilan basina sabit istek (yaz_ilan sayimi; test_camstd_taslak olcer): + gorsel + nitelik + 3 x video
TAKSONOMI_ANAHTAR = {"cam": ("award", "awards", "plaque", "plaques", "trophy", "trophies"),
                     "standee": ("standee", "standees", "figurine", "figurines", "cutout", "cutouts", "cut out", "cut outs")}
# Siparis hatti alan adlari (yeni_urun_plan/siparis/siparis_cam_std.py alanlari_coz): kutu etiketleri bunlara uymali
# Serdar 10 Ara (KARAR_CAMSTD_TASLAK_v3 bolum 5; KARARLAR_20261210 madde 43/44): kutular poster ilanlariyla birebir, ucu de ZORUNLU.
# Isim etiketleri ilana ozel "Name Under <Burc>" (galeri karti 03 ile ayni); ayni burc ciftinde "(Left)" / "(Right)" eki.
KUTU_ISIM = "Name Under {burc}"
KUTU_ISIM_AYNI = ("Name Under {burc} (Left)", "Name Under {burc} (Right)")
KUTU_MESAJ = "Your message"
TALIMAT_ISIM = "Up to {n} letters. {fiil} in capitals."   # cam: Engraved (gravur), akrilik: Printed (baski); 12 Ara Merkez (musteriye gorunur)
TALIMAT_MESAJ = "Up to {n} characters, including spaces. {fiil} as you type it. No emoji."


def kutu_etiketleri(cift):
    """Cift anahtari -> (sol isim etiketi, sag isim etiketi, mesaj etiketi). Sol = alfabetik ilk burc (siparis_cam_std.kutu_etiketleri
    ile ayni; test_camstd_taslak A19 78 ciftte karsilastirir)."""
    a, b = sorted(x.capitalize() for x in cift.split("_"))
    if a == b:
        return KUTU_ISIM_AYNI[0].format(burc=a), KUTU_ISIM_AYNI[1].format(burc=a), KUTU_MESAJ
    return KUTU_ISIM.format(burc=a), KUTU_ISIM.format(burc=b), KUTU_MESAJ
KARAR_SEMA = {   # KARAR_CAMSTD.json: Merkez kararlari (bos / eksik alan = Merkez karari bekliyor; yaz ve profil-olustur DURUR)
    "cam": {"taxonomy_id": int, "production_partner_id": int, "nitelikler": list,
            "kargo": {"origin_postal_code": str, "min_delivery_days": int, "max_delivery_days": int}},
    "standee": {"taxonomy_id": int, "production_partner_id": int, "nitelikler": list,
                "kargo": {"origin_postal_code": str, "min_delivery_days": int, "max_delivery_days": int}},
    "kisisel_onay": bool,
}


class Dur(Exception):
    pass


def log(m):
    print(m, flush=True)


# ------------------------------------------------------------------ girdi
def cift_ad(pair):
    a, b = (x.capitalize() for x in pair.split("_"))
    return f"{a} and {b}"   # 12 Ara SEO nihai: "Aries and Libra Glass Plaque"; esit burcta "Aquarius and Aquarius"


def ilanlar_yukle(metin, acik_cam, acik_std):
    """ILAN_METIN_156.csv + iki aciklama dosyasi -> (ilanlar, yapi_hata). Yapi hatasi (satir sayisi, cift kumesi, SKU) tum isi durdurur."""
    satir = list(csv.DictReader(open(metin, encoding="utf-8")))
    acik = {"cam": Path(acik_cam).read_text(encoding="utf-8"), "standee": Path(acik_std).read_text(encoding="utf-8")}
    hata = []
    sut = ["sku", "urun", "cift", "baslik", "etiketler(13, ;)", "kisisellestirme_talimati"]
    if not satir or [c for c in sut if c not in satir[0]]:
        return [], [f"metin CSV sutunlari eksik {[c for c in sut if not satir or c not in satir[0]]}"]
    il = []
    for r in satir:
        il.append(dict(sku=r["sku"].strip(), urun=r["urun"].strip(), cift=r["cift"].strip(), baslik=r["baslik"],
                       etiketler=[t.strip() for t in r["etiketler(13, ;)"].split(";")], talimat=r["kisisellestirme_talimati"],
                       aciklama=(r.get("aciklama") or "").strip() or acik.get(r["urun"].strip(), "")))   # ilana ozel aciklama (12 Ara SEO) varsa o
    if len(il) != 156:
        hata.append(f"satir sayisi {len(il)} (156 olmali)")
    for u in URUN:
        c = sorted(x["cift"] for x in il if x["urun"] == u)
        if c != CIFTLER:
            hata.append(f"{u}: cift kumesi 78 cift degil ({len(c)} satir, eksik {sorted(set(CIFTLER) - set(c))[:5]})")
    bil = sorted({x["urun"] for x in il} - set(URUN))
    if bil:
        hata.append(f"bilinmeyen urun {bil}")
    sku = [x["sku"] for x in il]
    if len(set(sku)) != len(sku):
        hata.append("tekrarli SKU")
    bas = [x["baslik"] for x in il]
    if len(set(bas)) != len(bas):                # ayni baslik = ayni ilan sayilir (cift ilan korumasi): basliklar tekil olmali
        hata.append(f"tekrarli baslik {sorted({b_ for b_ in bas if bas.count(b_) > 1})[:3]}")
    for x in il:
        if x["urun"] in URUN and x["sku"] != f"{URUN[x['urun']]['onek']}-{x['cift']}":
            hata.append(f"{x['sku']}: SKU urun/cift ile uyusmuyor")
    return sira(il), hata


def baslik_beklenen(ilan):
    """12 Ara SEO nihai tam kalip: '<A> and <B> Glass Plaque, Custom Personalized Engraved Zodiac Gift, <A> Gifts, <B> Gifts' (akrilik:
    'Acrylic Plaque, ... Printed ...'); ayni burcta tek '<A> Gifts'. A, B = cift anahtarindaki sirali burclar (PR #151 inceleme ORTA)."""
    U = URUN[ilan["urun"]]
    a, b = (x.capitalize() for x in ilan["cift"].split("_"))
    h = f"{a} Gifts" if a == b else f"{a} Gifts, {b} Gifts"
    sonek = U["baslik_sonek"].replace("Zodiac Gift", "Cancer Zodiac Gift") if "CANCER" in ilan["cift"] else U["baslik_sonek"]   # SEO nihai: Cancer'li 24 ilan "Cancer Zodiac Gift" (hastalik anlami ayrimi)
    return f"{a} and {b} {U['baslik_urun']}, {sonek}, {h}"


def sira(il):
    """Yazim sirasi: CAM-CANCER_LIBRA (pilot), STD-CANCER_LIBRA, sonra cift alfabetik CAM-x, STD-x (5'lik parti iki urunden)."""
    def k(x):
        return (0 if x["cift"] == "CANCER_LIBRA" else 1, x["cift"], 0 if x["urun"] == "cam" else 1)
    return sorted(il, key=k)


def sorular(ilan):
    """3 kutu, poster ilanlariyla birebir (Serdar 10 Ara, madde 43/44): Name Under <sol burc> / Name Under <sag burc> / Your message,
    ucu de zorunlu. Sol = cift anahtarindaki ilk (alfabetik) burc (siparis_cam_std.alanlari_coz). Talimat sinirlari CSV talimatindan
    okunur (kapida dogrulanir)."""
    U = URUN[ilan["urun"]]
    it = TALIMAT_ISIM.format(n=U["isim"], fiil=U["fiil"])
    e1, e2, em = kutu_etiketleri(ilan["cift"])
    return [dict(question_text=e1, instructions=it, question_type="text_input", required=True, max_allowed_characters=U["isim"]),
            dict(question_text=e2, instructions=it, question_type="text_input", required=True, max_allowed_characters=U["isim"]),
            dict(question_text=em, instructions=TALIMAT_MESAJ.format(n=U["mesaj"], fiil=U["fiil"]), question_type="text_input",
                 required=True, max_allowed_characters=U["mesaj"])]


def metin_kontrol(ilan):
    """Metin kapilari -> hata listesi (bos = PASS). Yazim yolunda da ayni fonksiyon (ag oncesi)."""
    h = []
    u = ilan.get("urun")
    if u not in URUN:
        return [f"bilinmeyen urun {u}"]
    U = URUN[u]
    t, d, tags, tal = ilan["baslik"], ilan["aciklama"], ilan["etiketler"], ilan["talimat"]
    Q = sorular(ilan)
    alanlar = dict(baslik=t, aciklama=d, etiket=" | ".join(tags), talimat=tal, kutu=json.dumps(Q))
    for ad, m in alanlar.items():
        if TIRE.search(m):
            h.append(f"{ad}: uzun/orta tire")
        for yad, rx in ORTAK_YASAK + U["yasak"]:
            if re.search(rx, m, re.I):
                h.append(f"{ad}: yasak '{yad}'")
        if ad != "kutu" and ("{" in m or "}" in m):
            h.append(f"{ad}: yer tutucu")
    for ad, m in dict(talimat=tal, kutu=json.dumps(Q)).items():   # urune ozel: kutu / talimatta fiil (cam engraved, akrilik printed)
        for yad, rx in U.get("yasak_kutu", []):
            if re.search(rx, m, re.I):
                h.append(f"{ad}: yasak '{yad}'")
    for ad, m in dict(baslik=t, aciklama=d, etiket=" | ".join(tags)).items():   # urune ozel yasak: yalniz ilan metni (kutu talimati "Printed in capitals" yasak degil)
        for yad, rx in U.get("yasak_metin", []):
            if re.search(rx, m, re.I):
                h.append(f"{ad}: yasak '{yad}'")
    if t != baslik_beklenen(ilan):
        h.append(f"baslik kalibi uyusmuyor (beklenen '{baslik_beklenen(ilan)}')")
    if len(t) > BASLIK_MAX:
        h.append(f"baslik {len(t)} > {BASLIK_MAX}")
    if not t.startswith(cift_ad(ilan["cift"]) + " " + U["baslik_urun"]):
        h.append(f"baslik cift/urun ile uyusmuyor (beklenen bas: '{cift_ad(ilan['cift'])} {U['baslik_urun']}')")
    if len(tags) != ETIKET_SAY or len(set(tags)) != len(tags):
        h.append(f"etiket sayisi {len(tags)} (tekil {len(set(tags))}, {ETIKET_SAY} olmali)")
    uzun = [x for x in tags if len(x) > ETIKET_MAX]
    if uzun:
        h.append(f"{ETIKET_MAX} karakteri asan etiket {uzun}")
    if any(not re.fullmatch(r"[A-Za-z0-9 ]+", x) for x in tags):
        h.append("etikette harf/rakam/bosluk disi karakter ya da bos etiket")
    if "AstroLove " in (t + " " + d).replace("AstroLoveArt", ""):
        h.append("yalniz 'AstroLove' (marka AstroLoveArt)")
    # AI beyani (PLAN 4.4, KARARLAR_20261206_97 cam uzantisi): ARTWORK_NOTE_CAM zorunlu; eski AI cumlesi ve poster notu yasak
    with artwork_kabul_cam():
        if not beyan_var(d, "en"):
            h.append("aciklamada beyan yok (ARTWORK_NOTE_CAM)")
    if EC._beyan_norm(ARTWORK_NOTE_CAM["en"]) not in EC._beyan_norm(d):
        h.append("aciklamada ARTWORK_NOTE_CAM cumlesi birebir yok")
    if EC._beyan_norm(ARTWORK_NOTE["en"]) in EC._beyan_norm(d) or re.search(r"\bframe\b", d, re.I):
        h.append("aciklamada poster ARTWORK NOTE'u / 'frame' (cam/standee notu degil)")
    # kisisellestirme: CSV talimatindaki sinirlar kod sinirlariyla ayni; kutu etiketleri siparis hattiyla uyumlu
    # CSV talimat bicimi (Serdar 10 Ara, madde 43/44; kutu etiketleriyle ayni sira): "Name under A, name under B (up to 11 letters each,
    # printed in capitals) and a message (up to 35 characters, including spaces). ..." (ayni burc: "Name under A (left), name under A
    # (right) (up to ..."); A = cift anahtarindaki ilk burc. Mesaj zorunlu: talimatta "optional" FAIL.
    mi, mm = re.search(r"\(up to (\d+) letters each\b", tal), re.search(r"message \(up to (\d+) characters\b", tal)
    if not mi or int(mi.group(1)) != U["isim"]:
        h.append(f"talimat isim siniri {mi.group(1) if mi else '-'} != {U['isim']}")
    if not mm or int(mm.group(1)) != U["mesaj"]:
        h.append(f"talimat mesaj siniri {mm.group(1) if mm else '-'} != {U['mesaj']}")
    a, b = ilan["cift"].split("_")
    A_, B_ = a.capitalize(), b.capitalize()
    bas = f"Name under {A_} (left), name under {A_} (right) (" if a == b else f"Name under {A_}, name under {B_} ("
    if not tal.startswith(bas):
        h.append("talimat sol/sag burclari ciftle uyusmuyor (sol = cift anahtarindaki ilk burc)")
    if re.search(r"\boptional\b", tal, re.I):
        h.append("talimat mesaji istege bagli diyor (mesaj kutusu zorunlu)")
    # #123 2. tur YUKSEK-1: aciklama da mesaji zorunlu der; eski tek kutu ifadesi ("personalization box", tekil) FAIL (kutu artik 3)
    if re.search(r"\boptional\b", d, re.I):
        h.append("aciklama mesaji istege bagli diyor (mesaj kutusu zorunlu)")
    if re.search(r"\bpersonali[sz]ation\s+box\b", d, re.I):
        h.append("aciklama tek kisisellestirme kutusu diyor (kutu artik 3)")
    if [q["question_text"] for q in Q] != list(kutu_etiketleri(ilan["cift"])):
        h.append(f"kutu etiketi siparis hattinda tanimsiz: {[q['question_text'] for q in Q]} (beklenen {list(kutu_etiketleri(ilan['cift']))})")
    if [q.get("required") for q in Q] != [True, True, True]:
        h.append("kutu zorunlulugu: uc kutu da zorunlu olmali")
    for q in Q:
        if len(q["instructions"]) > TALIMAT_MAX:
            h.append(f"kutu talimati {len(q['instructions'])} > {TALIMAT_MAX}")
    if len(ilan["sku"]) > SKU_MAX:
        h.append(f"SKU {len(ilan['sku'])} > {SKU_MAX}")
    try:   # ortak metin yasak kapisi ENGEL modunda (tedarikci adi, premium, long-lasting, tire, kisi adi), ag oncesi
        metin_yasak_kapisi("POST", "/shops/0/listings", data=dict(title=t, description=d, tags=",".join(tags),
                                                                 materials=",".join(U["malzeme"])),
                           json_body={"personalization_questions": Q}, mod="ENGEL")
    except SystemExit as e:
        h.append(str(e.code)[:200])
    return h


def sha256(p):
    s = hashlib.sha256()
    with open(p, "rb") as f:
        for blok in iter(lambda: f.read(1 << 20), b""):
            s.update(blok)
    return s.hexdigest()


def boyut(p):
    """(genislik, yukseklik) yalniz dosya basligindan (PNG IHDR / JPEG SOF); okunamazsa None."""
    with open(p, "rb") as f:
        bas = f.read(26)
        if bas[:8] == b"\x89PNG\r\n\x1a\n" and len(bas) >= 24:
            return struct.unpack(">II", bas[16:24])
        if bas[:2] != b"\xff\xd8":
            return None
        f.seek(2)
        while True:
            b = f.read(1)
            while b and b != b"\xff":
                b = f.read(1)
            while b == b"\xff":
                b = f.read(1)
            if not b:
                return None
            m = b[0]
            if m == 0x01 or 0xD0 <= m <= 0xD9:
                continue
            ln = f.read(2)
            if len(ln) < 2:
                return None
            L = struct.unpack(">H", ln)[0]
            if m in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
                d = f.read(5)
                if len(d) < 5:
                    return None
                y, x = struct.unpack(">HH", d[1:5])
                return x, y
            f.seek(L - 2, 1)


def gorsel_liste_yukle(yol):
    """GORSEL_LISTE.csv -> {sku: [satir]}; yol yoksa None (kuru: 'girdi yok' raporlanir)."""
    if not yol or not Path(yol).exists():
        return None
    G = {}
    for r in csv.DictReader(open(yol, encoding="utf-8")):
        G.setdefault((r.get("sku") or "").strip(), []).append(r)
    return G


def cift_yolda(cift, p):
    """Dosya yolunda (klasor ya da ad) cift anahtari tam olarak geciyor mu (CANCER_LEO, CANCER_LEOX icinde sayilmaz)."""
    return bool(re.search(rf"(?<![A-Z]){re.escape(cift)}(?![A-Z])", str(p).upper().replace("\\", "/")))


def hazirlik_eslesir(x, U):
    """made_to_order + olculen gun araligi (min/max_processing_days, tamsayi) ayni. Gun alanlari yok / tamsayi degil -> None (okunamadi:
    DUR, yeni tanim acilmaz). Yanitta birim alani varsa (olculmedi) 'days' olmali, degilse eslesmez."""
    if x.get("readiness_state") != "made_to_order":
        return False
    a, b = (x.get(k) for k in HAZIRLIK_GUN)
    if type(a) is not int or type(b) is not int:
        return None
    if "processing_time_unit" in x and x["processing_time_unit"] != HAZIRLIK_BIRIM:
        return False
    return (a, b) == tuple(U["hazirlik"])


def satir_coz(r, kok):
    """GORSEL_LISTE satiri -> (tur, yol, sira, alt_metin). gorsel_kontrol ve yuk_ozet ayni ayristirmayi kullanir (#116 3. tur DUSUK 3)."""
    tur = (r.get("tur") or "gorsel").strip().lower()
    p = Path(r.get("yol") or "")
    if not p.is_absolute():
        p = Path(kok or ".") / p
    try:
        s = int(r.get("sira") or 0)
    except ValueError:
        s = 0
    return tur, p, s, (r.get("alt_metin") or "").strip()


def gorsel_kontrol(ilan, satirlar, kok):
    """-> (gorseller [(sira, yol, alt_metin, sha)], video (yol, sha) | None, hata). Eksik dosya / sha uyusmazligi / sira bosluklu -> hata."""
    h = []
    if not satirlar:
        return [], None, ["gorsel listesinde bu ilan yok"]
    g, v = [], []
    for r in satirlar:
        tur, p, s, alt = satir_coz(r, kok)
        bek = (r.get("sha256") or "").strip().lower()
        if tur not in ("gorsel", "video"):
            h.append(f"bilinmeyen tur {tur}"); continue
        if not re.fullmatch(r"[0-9a-f]{64}", bek):
            h.append(f"{p.name}: sha256 gecersiz/bos"); continue
        if not p.is_file():
            h.append(f"eksik dosya {p.name}"); continue
        if sha256(p) != bek:
            h.append(f"sha uyusmazligi {p.name}"); continue
        if p.name in ORTAK_GORSEL:
            if bek != ORTAK_GORSEL[p.name]:
                h.append(f"{p.name}: ortak kart sha sabitlenen ORTAK_GORSEL degeriyle uyusmuyor")
        elif not cift_yolda(ilan["cift"], p):
            h.append(f"{p.name}: yolda cift {ilan['cift']} yok (ortak kart ise 78 ciftte sha olcumuyle ORTAK_GORSEL'e sabitlenir)")
        if tur == "video":
            if p.suffix.lower() != ".mp4" or p.stat().st_size >= VIDEO_MAX_BAYT:
                h.append(f"video {p.name}: mp4 ve < 100 MB olmali")
            v.append((p, bek)); continue
        if p.suffix.lower() not in (".jpg", ".jpeg", ".png"):
            h.append(f"{p.name}: jpg/png degil")
        bo = boyut(p)
        if not bo or min(bo) < KISA_KENAR_MIN:
            h.append(f"{p.name}: kisa kenar {min(bo) if bo else '?'} < {KISA_KENAR_MIN}")
        if len(alt) > ALT_MAX or (alt and (TIRE.search(alt) or any(re.search(rx, alt, re.I) for _, rx in ORTAK_YASAK + URUN[ilan["urun"]]["yasak"]))):
            h.append(f"{p.name}: alt metin kapisi")
        ters = "std_" if ilan["urun"] == "cam" else "cam_"
        if p.name.lower().startswith(ters):
            h.append(f"{p.name}: baska urunun gorseli")
        g.append((s, p, alt, bek))
    g.sort(key=lambda x: x[0])
    if [x[0] for x in g] != list(range(1, len(g) + 1)):
        h.append(f"gorsel sirasi 1..N degil {[x[0] for x in g]}")
    if not 1 <= len(g) <= GORSEL_MAX:
        h.append(f"gorsel sayisi {len(g)} (1..{GORSEL_MAX})")
    if len({x[3] for x in g}) != len(g):
        h.append("ayni gorsel iki kez")
    if g and not cift_yolda(ilan["cift"], g[0][1]):
        h.append(f"kapak (sira 1) yolunda cift {ilan['cift']} yok")
    if len(v) > 1:
        h.append(f"video {len(v)} (en cok 1)")
    return g, (v[0] if v else None), h


def karar_yukle(yol):
    if not yol or not Path(yol).exists():
        return {}
    K = json.loads(Path(yol).read_text(encoding="utf-8"))
    bil = sorted(set(K) - set(KARAR_SEMA))
    if bil:
        raise SystemExit(f"DUR: karar dosyasinda bilinmeyen anahtar {bil}")
    return K


def karar_eksik(K):
    """Merkez karari bekleyen maddeler (bos liste = tamam)."""
    e = []
    for u in URUN:
        x = K.get(u) or {}
        for alan, tip in KARAR_SEMA[u].items():
            if alan == "kargo":
                kg = x.get("kargo") or {}
                for a2, t2 in tip.items():
                    if not isinstance(kg.get(a2), t2) or kg.get(a2) in ("", None):
                        e.append(f"{u}: kargo.{a2} (cikis posta kodu / ABD teslim gunu)")
                if isinstance(kg.get("min_delivery_days"), int) and isinstance(kg.get("max_delivery_days"), int) \
                        and not 1 <= kg["min_delivery_days"] <= kg["max_delivery_days"]:
                    e.append(f"{u}: kargo teslim gunu araligi gecersiz")
            elif not isinstance(x.get(alan), tip) or (alan == "nitelikler" and not x.get(alan)):
                e.append(f"{u}: {alan}")
        for n in x.get("nitelikler") or []:
            if not (isinstance(n, dict) and isinstance(n.get("property_id"), int) and isinstance(n.get("value_ids"), list)
                    and isinstance(n.get("values"), list) and n["value_ids"] and len(n["value_ids"]) == len(n["values"])):
                e.append(f"{u}: nitelik bicimi {n}")
    if K.get("kisisel_onay") is not True:
        e.append("kisisellestirme kutu metinleri (3 kutu; CSV tek kutu talimati 120 panel sinirini asar)")
    return e


# ------------------------------------------------------------------ istemciler
class SaltOkur(Etsy):
    """--kuru: YALNIZ GET. Her yazma cagrisi (POST/PUT/PATCH/DELETE, dosya) SystemExit; kota tabani her yanittan sonra."""

    def _call(self, method, path, **kw):
        if str(method).upper() != "GET":
            raise SystemExit(f"YASAK (kuru, salt okuma): {method} {path}")
        r = super()._call(method, path, **kw)
        self.kota()
        return r

    def post_file(self, path, files, data=None, tekrar=3):
        raise SystemExit(f"YASAK (kuru, salt okuma): dosya {path}")

    def kota(self, esik=KOTA_MIN):
        """Kota kapisi: x-remaining-today okunamadiysa (yok / sayi degil) kapi KAPALI (inceleme 10 Ara M23)."""
        if not str(self.remaining if self.remaining is not None else "").isdigit():
            raise SystemExit(f"DUR: kota basligi (x-remaining-today) okunamadi: {self.remaining!r}")
        if int(self.remaining) < esik:
            raise SystemExit(f"DUR: kota {self.remaining} < {esik}")


class Kilitli(SaltOkur):
    """--yaz: izinli yazmalar yalniz createDraftListing (taslak_olustur icinde) ve o an islenen taslagin (lid) alt uclari.
    PATCH yalniz acil {"state": "inactive"}. DELETE yok. Her yazimdan ONCE metin yasak kapisi ENGEL modunda; tum istekler
    artwork_kabul_cam baglaminda (AI beyan kapisi ARTWORK_NOTE_CAM'i beyan sayar)."""
    lid = None
    _olustur = False

    def _izin(self, method, path):
        ok = [("POST", r"^/shops/\d+/listings$")] if self._olustur else []
        if self.lid:
            L = self.lid
            ok += [("PUT", rf"^/listings/{L}/inventory$"), ("POST", rf"^/shops/\d+/listings/{L}/images$"),
                   ("POST", rf"^/shops/\d+/listings/{L}/videos$"), ("POST", rf"^/shops/\d+/listings/{L}/personalization$"),
                   ("PUT", rf"^/shops/\d+/listings/{L}/properties/\d+$"), ("PATCH", rf"^/shops/\d+/listings/{L}$")]
        if not any(m == str(method).upper() and re.match(p, path) for m, p in ok):
            raise SystemExit(f"YASAK yazma: {method} {path}")

    def _call(self, method, path, **kw):
        m = str(method).upper()
        if m != "GET":
            self._izin(m, path)
            if m == "PATCH" and (kw.get("data") != {"state": "inactive"} or kw.get("json_body") is not None or kw.get("params")):
                raise SystemExit("YASAK: PATCH yalniz acil durum (state=inactive)")
            if m != "PATCH":
                metin_yasak_kapisi(m, path, html_coz(kw.get("data")), html_coz(kw.get("json_body")), mod="ENGEL")
        with artwork_kabul_cam():
            r = Etsy._call(self, method, path, **kw)
        self.kota()
        return r

    def post_file(self, path, files, data=None, tekrar=1):
        self._izin("POST", path)
        metin_yasak_kapisi("POST", path, html_coz(data), mod="ENGEL")
        with artwork_kabul_cam():
            r = Etsy.post_file(self, path, files, data, tekrar=1)   # tekrar yok: hata yanitinda cift yukleme riski
        self.kota()
        return r

    def taslak_olustur(self, shop, body):
        """createDraftListing: TEK gonderim (tek=True: 5xx'te yeniden gonderilmez), tum kapilar Etsy._call icinde."""
        self._olustur = True
        try:
            return self._call("POST", f"/shops/{shop}/listings", data=body, tek=True)
        finally:
            self._olustur = False


class VideoKilit(Kilitli):
    """--yaz video1 / video20 / video: izin kumesi YALNIZ o ilanin video POST'u + acil PATCH {state: inactive} (inceleme 12 Ara ORTA-2);
    inventory / gorsel / kisisellestirme / nitelik yazimi ve ilan olusturma bu sinifta YASAK."""

    def _izin(self, method, path):
        ok = []
        if self.lid:
            L = self.lid
            ok = [("POST", rf"^/shops/\d+/listings/{L}/videos$"), ("PATCH", rf"^/shops/\d+/listings/{L}$")]
        if not any(m == str(method).upper() and re.match(p, path) for m, p in ok):
            raise SystemExit(f"YASAK yazma (video modu): {method} {path}")


class ProfilIzin(SaltOkur):
    """--profil-olustur: yalniz hazirlik tanimi, kargo profili (+ everywhere else hedefi), bolum olusturma (POST). Baska her yazma DUR."""

    def _call(self, method, path, **kw):
        m = str(method).upper()
        if m != "GET":
            ok = [r"^/shops/\d+/readiness-state-definitions$", r"^/shops/\d+/shipping-profiles$", r"^/shops/\d+/sections$",
                  r"^/shops/\d+/shipping-profiles/\d+/destinations$"]
            if m != "POST" or not any(re.match(p, path) for p in ok):
                raise SystemExit(f"YASAK (profil-olustur): {method} {path}")
            metin_yasak_kapisi(m, path, html_coz(kw.get("data")), mod="ENGEL")
            kw["tek"] = True                        # 5xx'te yeniden GONDERILMEZ (cift tanim / profil / bolum); cagiran GET ile bakar
        r = Etsy._call(self, method, path, **kw)
        self.kota()
        return r


# ------------------------------------------------------------------ magaza okuma
def para(p):
    if isinstance(p, dict) and p.get("divisor"):
        return round(p["amount"] / p["divisor"], 2)
    return p


def profil_hedef(sp):
    return sorted(((d.get("destination_country_iso") or d.get("destination_region") or "").upper(), para(d.get("primary_cost")),
                   para(d.get("secondary_cost"))) for d in sp.get("shipping_profile_destinations") or [])


def durum_ilanlari(api, shop, st):
    """Bir state'teki TUM ilanlar (100'luk sayfalar, count'a kadar). Kesik okuma / count yok / 3000 ustu -> DUR. -> (liste, sayfa)."""
    off, L, say, sayfa = 0, [], None, 0
    while True:
        r_ = api.get(f"/shops/{shop}/listings", params={"state": st, "limit": 100, "offset": off}) or {}
        sayfa += 1
        say = r_.get("count", say)
        if isinstance(say, int) and say > 3000:      # sinir count'a bakar (eski off > 3000 kontrolu 3001-3100'u okuyordu)
            raise SystemExit(f"DUR: {st} ilan sayisi {say}: 3000 ustu (okuma siniri)")
        sonuc = r_.get("results") or []
        L += sonuc
        off += 100
        if not sonuc or say is None or off >= say:
            break
    if say is None or len(L) != say:
        raise SystemExit(f"DUR: {st} ilan basliklari kesik okundu {len(L)} / {say}")
    return L, sayfa


def baslik_haritasi(api, shop, sayilar=None):
    """draft + inactive + active ilan basliklari -> {baslik: [(listing_id, state)]} (html varliklari cozulur). Kesik okuma -> DUR.
    sayilar (dict) verilirse state basina ilan sayisi yazilir (ayni baslik taramasinin sayfa plani icin)."""
    H = {}
    for st in ("draft", "inactive", "active"):
        L, _ = durum_ilanlari(api, shop, st)
        for x in L:
            H.setdefault(html.unescape(x.get("title") or ""), []).append((x.get("listing_id"), x.get("state") or st))
        if sayilar is not None:
            sayilar[st] = len(L)
    return H


def magaza_oku(api, shop, K):
    """Bolum, kargo profili (+ detay), hazirlik tanimi, uretim ortagi, iade, karar taxonomy nitelikleri, ilan basliklari."""
    M = {}
    api.get(f"/shops/{shop}")
    M["kota_bas"] = api.remaining
    M["profiller"], _ = OKU.liste(api, f"/shops/{shop}/shipping-profiles")
    M["bolumler"], _ = OKU.liste(api, f"/shops/{shop}/sections")
    M["hazirlik"], _ = OKU.liste(api, f"/shops/{shop}/readiness-state-definitions")
    M["ortaklar"], _ = OKU.duz(api, f"/shops/{shop}/production-partners")
    M["iade"], _ = OKU.duz(api, f"/shops/{shop}/policies/return")
    M["kayit"], M["kayit_hata"], M["profil_detay"], M["nitelik"] = {}, [], {}, {}
    for u, U in URUN.items():
        bol = [b for b in M["bolumler"] if (b.get("title") or "").strip().lower() == U["bolum"].lower()]
        pro = [p for p in M["profiller"] if (p.get("title") or "").strip() == U["profil"]]
        haz = [x for x in M["hazirlik"] if hazirlik_eslesir(x, U) is True]
        if any(hazirlik_eslesir(x, U) is None for x in M["hazirlik"]):
            M["kayit_hata"].append(f"{u}: hazirlik tanimi gun araligi ({'/'.join(HAZIRLIK_GUN)}) okunamadi")
        for ad, L in (("bolum", bol), ("profil", pro), ("hazirlik tanimi", haz)):
            if len(L) > 1:
                M["kayit_hata"].append(f"{u}: ayni adla / tanimla {len(L)} {ad}")
        k = dict(bolum=bol[0]["shop_section_id"] if len(bol) == 1 else None,
                 profil=pro[0]["shipping_profile_id"] if len(pro) == 1 else None,
                 hazirlik=haz[0]["readiness_state_id"] if len(haz) == 1 else None)
        if k["profil"]:
            sp = api.get(f"/shops/{shop}/shipping-profiles/{k['profil']}") or {}
            hed = profil_hedef(sp)
            M["profil_detay"][u] = dict(cikis=sp.get("origin_country_iso"), hedef=hed)
            if sp.get("origin_country_iso") != KARGO["ulke"] or hed != kargo_hedef():
                M["kayit_hata"].append(f"{u}: profil '{U['profil']}' hedefleri {hed} (beklenen {kargo_hedef()})")
        ortak = (K.get(u) or {}).get("production_partner_id")
        k["ortak"] = ortak if ortak in [o.get("production_partner_id") for o in M["ortaklar"]] else None
        if ortak and not k["ortak"]:
            M["kayit_hata"].append(f"{u}: karar uretim ortagi {ortak} magazada yok")
        tx = (K.get(u) or {}).get("taxonomy_id")
        if tx:
            props = (api.get(f"/seller-taxonomy/nodes/{tx}/properties") or {}).get("results") or []
            M["nitelik"][u] = props
            M["kayit_hata"] += nitelik_kontrol(u, props, (K.get(u) or {}).get("nitelikler") or [])
        M["kayit"][u] = k
    iade = [x for x in M["iade"] if x.get("return_policy_id") == IADE_ID]
    if not (iade and iade[0].get("accepts_returns") is False and iade[0].get("accepts_exchanges") is False):
        M["kayit_hata"].append(f"iade politikasi {IADE_ID} yok ya da iade/degisim kabul ediyor")
    M["sayilar"] = {}
    M["basliklar"] = baslik_haritasi(api, shop, M["sayilar"])
    return M


def nitelik_kontrol(u, props, secim):
    """Karar nitelikleri canli taxonomy niteliklerinde var mi; deger id'leri gecerli mi; zorunlu nitelik kapsandi mi."""
    h, P = [], {p.get("property_id"): p for p in props}
    for n in secim:
        p = P.get(n.get("property_id"))
        if not p:
            h.append(f"{u}: nitelik {n.get('property_id')} bu kategoride yok"); continue
        olasi = {v.get("value_id"): v.get("name") for v in p.get("possible_values") or []}
        if olasi and any(olasi.get(i) != ad for i, ad in zip(n.get("value_ids") or [], n.get("values") or [])):
            h.append(f"{u}: nitelik {p.get('name')} deger id/ad gecersiz {n.get('value_ids')} {n.get('values')}")
    zor = [p.get("name") for p in props if p.get("is_required") and p.get("property_id") not in {n.get("property_id") for n in secim}]
    if zor:
        h.append(f"{u}: zorunlu nitelik secilmedi {zor}")
    return h


# ------------------------------------------------------------------ yuk (payload)
def yer(v, ad):
    return v if v is not None else f"<{ad}>"


def govde_olustur(ilan, kayit, K):
    U, k = URUN[ilan["urun"]], kayit or {}
    x = K.get(ilan["urun"]) or {}
    return {"quantity": STOK, "title": ilan["baslik"], "description": ilan["aciklama"], "price": U["fiyat"], "who_made": WHO,
            "when_made": WHEN, "is_supply": "false", "taxonomy_id": yer(x.get("taxonomy_id"), "MERKEZ KARARI taxonomy"), "type": TUR,
            "shipping_profile_id": yer(k.get("profil"), f"OLUSTURULACAK profil {U['profil']}"), "return_policy_id": IADE_ID,
            "readiness_state_id": yer(k.get("hazirlik"), f"OLUSTURULACAK hazirlik {U['hazirlik'][0]}-{U['hazirlik'][1]}"),
            "shop_section_id": yer(k.get("bolum"), f"OLUSTURULACAK bolum {U['bolum']}"), "tags": ",".join(ilan["etiketler"]),
            "materials": ",".join(U["malzeme"]), "should_auto_renew": "true",
            "production_partner_ids": str(yer(k.get("ortak"), "MERKEZ KARARI uretim ortagi"))}


def govde_envanter(ilan, kayit):
    U = URUN[ilan["urun"]]
    return dict(products=[dict(sku=ilan["sku"], property_values=[],
                               offerings=[dict(price=U["fiyat"], quantity=STOK, is_enabled=True,
                                               readiness_state_id=yer((kayit or {}).get("hazirlik"), "OLUSTURULACAK hazirlik"))])],
                price_on_property=[], quantity_on_property=[], sku_on_property=[], readiness_state_on_property=[])


def gorsel_istek(s, p, alt):
    """Gorsel yukleme istegi -> (dosya adi, mime, form verisi). yaz_ilan ve yuk_ozet ayni kod (#116 3. tur DUSUK 3)."""
    d = {"rank": str(s)}
    if alt:
        d["alt_text"] = alt
    return p.name, "image/png" if p.suffix.lower() == ".png" else "image/jpeg", d


def video_istek(ilan):
    """Video yukleme istegi -> (dosya adi, mime, form verisi). yaz_ilan ve yuk_ozet ayni kod (#116 3. tur DUSUK 3)."""
    return "video.mp4", "video/mp4", {"name": f"AstroLoveArt_{ilan['cift']}_{ilan['urun']}_video.mp4"}


def nitelik_govde(K, u):
    out = []
    for n in (K.get(u) or {}).get("nitelikler") or []:
        b = {"value_ids": ",".join(str(i) for i in n["value_ids"]), "values": ",".join(n["values"])}
        if n.get("scale_id") is not None:
            b["scale_id"] = n["scale_id"]
        out.append((n["property_id"], b))
    return out


def istek_ilan(n_gorsel, video, n_nitelik):
    """Yeni ilan basina Etsy istegi (yaz_ilan sirasi): baslik tazeleme 1 + olustur 1 + state 1 + envanter 3 + gorsel (N + 2)
    + video 3 + kisisellestirme 2 + nitelik (P + 1) + geri okuma 6. 404 / bos boyut beklemesi ek GET yapabilir (tahmin disi)."""
    return ISTEK_SABIT + n_gorsel + n_nitelik + (3 if video else 0)


# ------------------------------------------------------------------ yaz
def yaz_ilan(api, shop, out, ilan, M, K, G, gkok, D):
    """Tek ilan: kaldigi asamadan devam. -> rapor sozlugu. Hata -> SystemExit (cagiran DUR)."""
    sku, U = ilan["sku"], URUN[ilan["urun"]]
    R = {"sku": sku, "adimlar": []}
    durum_f = out / "DURUM.json"
    rapor_f = out / f"CAMSTD_TASLAK_{sku}.json"
    D.setdefault("ilanlar", {})
    T = D["ilanlar"].setdefault(sku, {})

    def kaydet():
        json.dump(D, open(durum_f, "w"), indent=1)
        json.dump(R, open(rapor_f, "w"), indent=1, ensure_ascii=False, default=str)

    hata = metin_kontrol(ilan)
    gor, vid, gh = gorsel_kontrol(ilan, (G or {}).get(sku), gkok)
    if hata or gh:
        R["kapi"] = hata + gh; kaydet()
        raise SystemExit(f"DUR-ON: {sku} kapi {(hata + gh)[:6]}")
    k = M["kayit"][ilan["urun"]]
    if not all(k.get(x) for x in ("bolum", "profil", "hazirlik", "ortak")):
        kaydet(); raise SystemExit(f"DUR-ON: {sku} magaza kaydi eksik {k} (once --profil-olustur / karar)")
    Q, NIT = sorular(ilan), nitelik_govde(K, ilan["urun"])
    title = ilan["baslik"]

    def state_oku(adim):
        L = None
        for i in range(6):
            L = api.get(f"/listings/{api.lid}", ok404=True)
            if L:
                break
            time.sleep(5 * (i + 1))
        if not L:
            kaydet(); raise SystemExit(f"DUR: /listings/{api.lid} okunamadi ({adim})")
        st = L.get("state")
        R["adimlar"].append((adim, st, api.remaining))
        log(f"{sku} {adim}: state={st} kota={api.remaining}")
        if st == "active":
            st2 = "?"
            try:
                api.patch(f"/shops/{shop}/listings/{api.lid}", {"state": "inactive"})
                st2 = (api.get(f"/listings/{api.lid}") or {}).get("state")
            except BaseException as e:  # noqa: BLE001 PATCH / okuma hatasi da DUR (cikis 2)
                st2 = f"hata {type(e).__name__}: {str(e)[:200]}"
            finally:
                R["adimlar"].append((adim + " ACIL inactive", st2, api.remaining)); kaydet()
                print(f"::error::ACIL: {sku} {adim} sonrasi active -> inactive (simdi {st2}). TUM IS DURDU.", flush=True)
                if st2 != "inactive":
                    print(f"::error::ACIL BASARISIZ: {sku} listing {api.lid} hala {st2}; Etsy panelinden elle inactive yapilmali.", flush=True)
            raise SystemExit(2)
        if st != "draft":
            kaydet(); raise SystemExit(f"DUR: beklenmeyen state {st} ({adim})")
        return L

    def ayni_baslik(taze=False):
        H = M["basliklar"]
        if taze:
            H = M["basliklar"] = baslik_haritasi(api, shop)
        else:                                    # TUM taslaklar (100 siniri yok): sayfa sayisi kota planinda (taslak_sayfa_ek)
            for x in durum_ilanlari(api, shop, "draft")[0]:
                e = (x.get("listing_id"), x.get("state") or "draft")
                if e not in H.setdefault(html.unescape(x.get("title") or ""), []):
                    H[html.unescape(x.get("title") or "")].append(e)
        bul = sorted(set(H.get(title, [])))
        if len({b[0] for b in bul}) > 1:
            kaydet(); raise SystemExit(f"DUR: ayni baslikli {len(bul)} ilan {bul}")
        if bul and bul[0][1] != "draft":
            kaydet(); raise SystemExit(f"DUR: ayni baslikli ilan {bul[0][0]} state {bul[0][1]} (draft degil); dokunulmadi")
        return bul[0][0] if bul else None

    lid = T.get("listing_id")
    if lid == "BELIRSIZ":
        lid = ayni_baslik(taze=True)
        if not lid:
            kaydet(); raise SystemExit(f"DUR: {sku} BELIRSIZ olusturma; ayni baslikli ilan bulunamadi (elle kontrol, DURUM'dan BELIRSIZ silinir)")
        T.update(listing_id=lid, asama="olusturuldu"); kaydet()
    yeni = False
    bulunan = ayni_baslik()
    if not lid and bulunan:                      # DURUM'da kayit / BELIRSIZ yok ama ayni baslikli taslak var: sahibi bilinmiyor
        kaydet(); raise SystemExit(f"DUR: {sku} DURUM'da kaydi olmayan ayni baslikli taslak {bulunan}; dokunulmadi (elle kontrol)")
    if lid and bulunan and bulunan != lid:
        kaydet(); raise SystemExit(f"DUR: {sku} DURUM listing {lid}, ayni baslikli ilan {bulunan}; dokunulmadi")
    if lid:
        api.lid = lid
        L0 = api.get(f"/listings/{lid}", ok404=True)
        if not L0 or L0.get("state") != "draft" or html.unescape(L0.get("title") or "") != title \
                or L0.get("taxonomy_id") != K[ilan["urun"]]["taxonomy_id"]:
            kaydet(); raise SystemExit(f"DUR: var olan {lid} draft/baslik/kategori uyusmuyor; dokunulmadi")
        R["olusturma"] = f"VAR OLAN TASLAK {lid} (ikinci ilan acilmadi)"
        T.setdefault("asama", "olusturuldu")
    else:
        body = govde_olustur(ilan, k, K)
        T.update(listing_id="BELIRSIZ", asama=""); kaydet()   # POST'tan ONCE: kopma / zaman asimi -> yeniden kosu once arar
        try:
            js = api.taslak_olustur(shop, body) or {}
        except SystemExit as e:
            m = re.search(r"-> (\d{3})", str(e.code))
            if m and 400 <= int(m.group(1)) < 500:
                D["ilanlar"].pop(sku, None)              # Etsy reddetti: ilan acilmadi (kesin)
            kaydet()
            raise
        lid = js.get("listing_id")
        if not lid:
            kaydet(); raise SystemExit(f"DUR: {sku} createDraftListing listing_id donmedi")
        yeni = True
        R["olusturma"] = "yeni taslak (tek POST)"
        M["basliklar"].setdefault(title, []).append((lid, "draft"))
    api.lid = lid
    T.update(listing_id=lid, link=f"https://www.etsy.com/your/shops/me/listing-editor/edit/{lid}")
    T["asama"] = T.get("asama") or "olusturuldu"
    kaydet()
    log(f"::warning::{sku} listing_id {lid}")
    if yeni:                                    # var olan taslakta state az once (L0) okundu
        state_oku("1 olusturma")

    def gec(a):
        return ASAMA.index(T["asama"]) < ASAMA.index(a)

    def ilerle(a):
        T["asama"] = a; kaydet()

    if gec("envanter"):
        inv = api.get(f"/listings/{lid}/inventory") or {}
        pr = inv.get("products") or []
        if not (len(pr) == 1 and pr[0].get("sku") == sku):
            api.put_json(f"/listings/{lid}/inventory", govde_envanter(ilan, k))
        state_oku("2 envanter"); ilerle("envanter")
    GR = D.setdefault("gorsel", {}).setdefault(sku, {})     # {sira: {"sha": yuklenen dosyanin sha256'si, "id": listing_image_id | BELIRSIZ}}
    bek_sha = {s: h for s, _, _, h in gor}
    if gec("gorseller"):
        have = {i.get("rank"): i.get("listing_image_id") for i in ((api.get(f"/listings/{lid}/images") or {}).get("results") or [])}
        if set(have) - set(range(1, len(gor) + 1)):
            kaydet(); raise SystemExit(f"DUR: {sku} ilanda listede olmayan gorsel sirasi {sorted(have)}")
        for s, iid in have.items():              # atlama icerige bakar: o siraya BU kosu zinciri BU dosyayi (sha) yuklemis olmali
            rec = GR.get(str(s)) or {}
            if rec.get("sha") != bek_sha[s] or rec.get("id") not in ("BELIRSIZ", iid):
                kaydet(); raise SystemExit(f"DUR: {sku} ilandaki {s}. gorsel ({iid}) kayitla/icerikle uyusmuyor {rec}; dokunulmadi")
            if rec["id"] == "BELIRSIZ":
                rec["id"] = iid; kaydet()
        t0 = time.time()
        for s, p, alt, h_ in gor:
            if s in have:
                continue
            ad_, mime_, d_ = gorsel_istek(s, p, alt)
            GR[str(s)] = {"sha": h_, "id": "BELIRSIZ"}; kaydet()     # yuklemeden ONCE: kopmada yeniden kosu icerigi bilir
            with open(p, "rb") as fh:
                yan = api.post_file(f"/shops/{shop}/listings/{lid}/images", files={"image": (ad_, fh, mime_)}, data=d_) or {}
            GR[str(s)]["id"] = yan.get("listing_image_id") or "BELIRSIZ"; kaydet()
            g = time.time() - t0
            log(f"{sku} gorsel [{s}/{len(gor)}] | gecen {g:.0f} sn | kalan ~{g / s * (len(gor) - s):.0f} sn | %{100 * s // len(gor)}")
        state_oku("3 gorseller"); ilerle("gorseller")
    if gec("video") and vid:
        vids = (api.get(f"/listings/{lid}/videos", ok404=True) or {}).get("results") or []
        if not vids and D.setdefault("video", {}).get(sku) == lid:
            kaydet(); raise SystemExit(f"DUR: {sku} video onceki kosuda gonderildi ama gorunmuyor (ikinci video yuklenmedi)")
        if not vids:
            D.setdefault("video", {})[sku] = lid; kaydet()     # yuklemeden ONCE: kopma sonrasi ikinci video yok
            ad_, mime_, d_ = video_istek(ilan)
            with open(vid[0], "rb") as fh:
                api.post_file(f"/shops/{shop}/listings/{lid}/videos", files={"video": (ad_, fh, mime_)}, data=d_)
        state_oku("4 video"); ilerle("video")
    elif gec("video"):
        ilerle("video")
    if gec("kisisel"):
        api.post_json(f"/shops/{shop}/listings/{lid}/personalization", {"personalization_questions": Q})
        state_oku("5 kisisellestirme"); ilerle("kisisel")
    if gec("nitelik"):
        for pid_, b in NIT:
            api.put(f"/shops/{shop}/listings/{lid}/properties/{pid_}", b)
        state_oku("6 nitelikler"); ilerle("nitelik")

    # geri okuma (tam dogrulama)
    ims, vids, L, inv, per, props, tur = geri_okuma_get(api, shop, lid, bool(vid))
    R["geri_okuma_tur"] = tur                    # ek tur (tur - 1) x 2 GET: ISTEK_PAY olcumu (pilot raporu)
    pr = inv.get("products") or []
    o = ((pr[0].get("offerings") or [{}])[0]) if pr else {}
    soru = [(q.get("question_text"), q.get("instructions"), q.get("required"), q.get("max_allowed_characters"), q.get("question_type")) for q in per]
    bek_soru = [(q["question_text"], q["instructions"], q["required"], q["max_allowed_characters"], q["question_type"]) for q in Q]
    x = K[ilan["urun"]]
    Kt = {
        "baslik": html.unescape(L.get("title") or "") == title,
        "aciklama": html.unescape(L.get("description") or "").strip() == ilan["aciklama"].strip(),
        "13 etiket": sorted(L.get("tags") or []) == sorted(ilan["etiketler"]),
        "envanter: tek urun, SKU, fiyat, stok, hazirlik": len(pr) == 1 and pr[0].get("sku") == sku and para(o.get("price")) == U["fiyat"]
        and o.get("quantity") == STOK and o.get("is_enabled") is True and o.get("readiness_state_id") == k["hazirlik"],
        f"{len(gor)} gorsel 1-{len(gor)}": [i.get("rank") for i in ims] == list(range(1, len(gor) + 1)),
        "gorsel icerigi (kayit sha + id + boyut)": len(ims) == len(gor) and all(
            (GR.get(str(i.get("rank"))) or {}).get("sha") == bek_sha.get(i.get("rank")) and (GR.get(str(i.get("rank"))) or {}).get("id") == i.get("listing_image_id")
            and (i.get("full_width"), i.get("full_height")) == tuple(boyut(p) or ()) for i, (_, p, _, _) in zip(ims, gor)),
        "video": len(vids) == (1 if vid else 0),
        "3 kutu": soru == bek_soru,
        "state draft": L.get("state") == "draft",
        "kargo iade bolum ortak": (L.get("shipping_profile_id"), L.get("return_policy_id"), L.get("shop_section_id"),
                                   sorted(p_.get("production_partner_id") for p_ in L.get("production_partners") or []))
        == (k["profil"], IADE_ID, k["bolum"], [k["ortak"]]),
        "who when tur malzeme kategori": (L.get("who_made"), L.get("when_made"), L.get("listing_type") or L.get("type"),
                                          [m_.lower() for m_ in L.get("materials") or []], L.get("taxonomy_id"))
        == (WHO, WHEN, TUR, [m_.lower() for m_ in U["malzeme"]], x["taxonomy_id"]),
        "nitelikler": sorted((p_.get("property_id"), tuple(p_.get("value_ids") or [])) for p_ in props)
        == sorted((n["property_id"], tuple(n["value_ids"])) for n in x["nitelikler"]),
    }
    R["kontrol"] = Kt
    R["son"] = dict(listing_id=lid, state=L.get("state"), link=T["link"], gorsel=[(i.get("rank"), i.get("full_width"), i.get("full_height")) for i in ims],
                    video=[(v.get("video_id"), v.get("video_state")) for v in vids], kutular=soru)
    kotu = [a for a, v in Kt.items() if not v]
    log(f"::warning::{sku} TASLAK {lid} state={L.get('state')} | kontrol {len(Kt) - len(kotu)}/{len(Kt)} | FAIL {kotu} | kota {api.remaining}")
    if L.get("state") != "draft":
        kaydet(); raise SystemExit(f"HATA: {sku} son state {L.get('state')}")
    if kotu:
        kaydet(); raise SystemExit(f"FAIL kontrol {sku}: {kotu}")
    ilerle("tamam")
    if sku not in D.setdefault("tamam", []):
        D["tamam"].append(sku)
    kaydet()
    return R


def geri_okuma_get(api, shop, lid, vid, en_cok=6, bekle=10):
    """Geri okuma GET'leri (yaz_ilan ve kuru olcumu ayni kod). Gorsel boyutu / video hazir olana dek en cok en_cok tur
    (tur basina 2 GET), sonra ilan, envanter, kutular, nitelik. -> (ims, vids, L, inv, per, props, tur)."""
    for tur in range(1, en_cok + 1):
        ims = sorted(((api.get(f"/listings/{lid}/images") or {}).get("results") or []), key=lambda x: x.get("rank") or 0)
        vids = (api.get(f"/listings/{lid}/videos", ok404=True) or {}).get("results") or []
        if all(x.get("full_width") for x in ims) and (vids or not vid):
            break
        if tur < en_cok:
            time.sleep(bekle)
    L = api.get(f"/listings/{lid}") or {}
    inv = api.get(f"/listings/{lid}/inventory") or {}
    per = (api.get(f"/listings/{lid}/personalization", ok404=True) or {}).get("personalization_questions") or []
    props = (api.get(f"/shops/{shop}/listings/{lid}/properties") or {}).get("results") or []
    return ims, vids, L, inv, per, props, tur


def olcum(api, shop, M, G, ilanlar):
    """Kuru kosu olcumu (Merkez 10 Ara, karar 3-4 ve 2): olculen deger koddaki degerle yan yana; uyum False / None -> Merkez karari."""
    O = {}
    hz = M["hazirlik"]
    alan = sorted({a for x in hz for a in x})
    deg = sorted({str(x.get("processing_time_unit")) for x in hz if "processing_time_unit" in x})
    O["hazirlik_birim"] = dict(kodda=dict(alanlar=list(HAZIRLIK_GUN), olusturma_birim=HAZIRLIK_BIRIM), olculen=dict(tanim=len(hz), alanlar=alan, degerler=deg),
                               uyum=None if not hz else all(type(x.get(a_)) is int for x in hz for a_ in HAZIRLIK_GUN)
                               and all(x.get("processing_time_unit", HAZIRLIK_BIRIM) == HAZIRLIK_BIRIM for x in hz))
    aday = sorted((lid_, st) for v in M["basliklar"].values() for lid_, st in v if st == "active" and lid_)
    if aday:
        lid = aday[0][0]
        c0 = api.calls
        ims, vids, L, inv, per, props, tur = geri_okuma_get(api, shop, lid, False, en_cok=1)
        n = api.calls - c0
        boy = bool(ims) and all("full_width" in i and "full_height" in i and "listing_image_id" in i and "rank" in i for i in ims)
        O["geri_okuma"] = dict(kodda=dict(get_tur=GERI_OKUMA_GET, pay=ISTEK_PAY, gorsel_alanlari=["rank", "listing_image_id", "full_width", "full_height"]),
                               olculen=dict(ilan=lid, get_tur=n, gorsel=len(ims), gorsel_alanlari=sorted({a for i in ims for a in i})[:40],
                                            video=len(vids)),
                               uyum=n == GERI_OKUMA_GET and boy,
                               not_="ek tur (gorsel/video islenene dek) pilot yaziminda olculur: rapor geri_okuma_tur; pay = 5 ek tur x 2 GET")
    else:
        O["geri_okuma"] = dict(kodda=dict(get_tur=GERI_OKUMA_GET, pay=ISTEK_PAY), olculen=None, uyum=None, not_="magazada active ilan yok")
    if G is None:
        O["ortak_gorsel"] = dict(kodda=ORTAK_GORSEL, olculen=None, uyum=None, not_="gorsel listesi yok")
    else:
        ol = {}
        for u in URUN:
            ad_sha = {}
            skular = [il["sku"] for il in ilanlar if il["urun"] == u]
            for sku in skular:
                for r in G.get(sku) or []:
                    ad_sha.setdefault(Path(r.get("yol") or "").name, {})[sku] = (r.get("sha256") or "").strip().lower()
            for ad, d in ad_sha.items():
                if len(d) == len(skular) and len(set(d.values())) == 1:
                    ol[ad] = next(iter(d.values()))
        O["ortak_gorsel"] = dict(kodda=ORTAK_GORSEL, olculen=ol, uyum=ol == ORTAK_GORSEL)
    return O


def secim(mod, ilanlar, D, urun=None, haric=()):
    tamam = set(D.get("tamam") or [])
    haric = set(haric or ())
    bilinmeyen = sorted(haric - {x["sku"] for x in ilanlar})
    if bilinmeyen or haric & set(PILOTLAR):
        raise SystemExit(f"DUR-ON: --haric gecersiz (listede yok {bilinmeyen} / pilot {sorted(haric & set(PILOTLAR))})")
    if haric and mod == "pilot":
        raise SystemExit("DUR-ON: --haric pilot modunda kullanilmaz")
    if mod == "pilot":
        return [x for x in ilanlar if x["sku"] in PILOTLAR and x["sku"] not in tamam]
    if not set(PILOTLAR) <= tamam:
        raise SystemExit(f"DUR: {mod} icin once pilot ({', '.join(PILOTLAR)}) tamamlanmali ve Serdar canli sayfada bakmali")
    kal = [x for x in ilanlar if x["sku"] not in tamam and x["sku"] not in haric and (urun is None or x["urun"] == urun)]   # --urun cam|standee: yalniz o urun (12 Ara: STD gorsel hatasi, CAM devam)
    n = MODLAR[mod]
    return kal if n is None else kal[:n]


def pilot_onay_deger(D):
    """DURUM'daki iki pilotun listing_id'leriyle beklenen pilot onay degeri; pilot tamam degil / lid tamsayi degil -> None."""
    tamam, I = set(D.get("tamam") or []), D.get("ilanlar") or {}
    p = []
    for sku in PILOTLAR:
        lid = (I.get(sku) or {}).get("listing_id")
        if sku not in tamam or type(lid) is not int or lid <= 0:
            return None
        p.append(f"{sku}:{lid}")
    return ",".join(p)


def pilot_kontrol(api, D, K, ilanlar, M):
    """Parti oncesi: iki pilot ilan Etsy'de okunur; draft + baslik (girdi metni) + kategori (karar) ayni olmali; kargo profili, bolum,
    iade, uretim ortagi, fiyat (ilan) ve envanterde fiyat / stok / hazirlik bugunku magaza kaydiyla (M["kayit"]) ayni olmali (inceleme
    10 Ara 2. tur ORTA-B), yoksa DUR (yazma yok). Bu GET'ler kota kapisindan ONCE gelir. -> okunan GET sayisi."""
    n, bas = 0, {x["sku"]: x["baslik"] for x in ilanlar}
    for sku in PILOTLAR:
        lid = ((D.get("ilanlar") or {}).get(sku) or {}).get("listing_id")
        L = api.get(f"/listings/{lid}", ok404=True)
        n += 1
        u = "cam" if sku.startswith("CAM-") else "standee"
        if not L:
            raise SystemExit(f"DUR: pilot {sku} {lid} Etsy'de yok (silinmis?); parti baslamadi")
        if L.get("state") != "draft":
            raise SystemExit(f"DUR: pilot {sku} {lid} state {L.get('state')} (draft degil); parti baslamadi")
        if html.unescape(L.get("title") or "") != bas.get(sku):
            raise SystemExit(f"DUR: pilot {sku} {lid} basligi girdi metninden farkli; parti baslamadi")
        if L.get("taxonomy_id") != (K.get(u) or {}).get("taxonomy_id"):
            raise SystemExit(f"DUR: pilot {sku} {lid} kategori {L.get('taxonomy_id')} karar ile farkli; parti baslamadi")
        k, U = (M.get("kayit") or {}).get(u) or {}, URUN[u]
        ort = sorted(p_.get("production_partner_id") for p_ in L.get("production_partners") or [])
        ilan_k = dict(profil=L.get("shipping_profile_id"), bolum=L.get("shop_section_id"), iade=L.get("return_policy_id"), ortak=ort,
                      fiyat=para(L.get("price")))
        bek_k = dict(profil=k.get("profil"), bolum=k.get("bolum"), iade=IADE_ID, ortak=[k.get("ortak")], fiyat=U["fiyat"])
        if None in (k.get("profil"), k.get("bolum"), k.get("hazirlik"), k.get("ortak")) or ilan_k != bek_k:
            fark = sorted(a for a in bek_k if ilan_k[a] != bek_k[a]) or ["magaza kaydi eksik"]
            raise SystemExit(f"DUR: pilot {sku} {lid} magaza kaydindan farkli {fark}; parti baslamadi")
        inv = api.get(f"/listings/{lid}/inventory") or {}
        n += 1
        pr = inv.get("products") or []
        o = ((pr[0].get("offerings") or [{}])[0]) if pr else {}
        if not (len(pr) == 1 and pr[0].get("sku") == sku and para(o.get("price")) == U["fiyat"] and o.get("quantity") == STOK
                and o.get("readiness_state_id") == k.get("hazirlik")):
            raise SystemExit(f"DUR: pilot {sku} {lid} envanter (sku / fiyat / stok / hazirlik) magaza kaydindan farkli; parti baslamadi")
    return n


PILOT_GIRDI = ("metin", "aciklama_cam", "aciklama_standee", "karar", "gorsel_liste")   # inceleme 10 Ara ORTA-1
PILOT_ANAHTAR = PILOT_GIRDI + ("yuk",)       # + yazim yuku ozeti (inceleme 10 Ara 2. tur ORTA-B)


def yuk_ozet(ilanlar, K, G):
    """Yazim yukunun kod sabitlerine bagli kismi (inceleme 10 Ara 2. tur ORTA-B): 156 ilanin tam olusturma govdesi (baslik, aciklama
    ve etiket donusumu dahil; #116 3. tur DUSUK 3), envanter, 3 kutu, nitelikler, gorsel istekleri (sira, dosya adi, mime, alt metin)
    ve video istegi (ad), urun sabitleri (fiyat, profil / bolum adi, hazirlik gunu, malzeme), kargo. G = gorsel_liste_yukle ciktisi.
    Magaza kimlikleri yer tutucu (pilot_kontrol pilot ilani magaza kaydiyla ayrica karsilastirir). -> sha256 hex."""
    Y = {}
    for x in sorted(ilanlar, key=lambda i: i["sku"]):
        gv = []
        for tur, p, s, alt in sorted((satir_coz(r, None) for r in (G or {}).get(x["sku"]) or []), key=lambda t: (t[0], t[2], t[1].name)):
            gv.append(list(video_istek(x)) if tur == "video" else list(gorsel_istek(s, p, alt)))
        Y[x["sku"]] = dict(olustur=govde_olustur(x, None, K), envanter=govde_envanter(x, None), kutular=sorular(x),
                           nitelik=nitelik_govde(K, x["urun"]), gorsel=gv)
    Y["_urun"], Y["_kargo"], Y["_sabit"] = URUN, KARGO, [WHO, WHEN, TUR, STOK, IADE_ID]
    return hashlib.sha256(json.dumps(Y, sort_keys=True, ensure_ascii=False, default=str).encode("utf-8")).hexdigest()


def girdi_sha(girdi):
    """Pilotun gordugu girdinin sha256'si (metin CSV, iki aciklama, KARAR, GORSEL_LISTE; gorsel dosyalari GORSEL_LISTE sha'siyla bagli)."""
    return {k: sha256(girdi[k]) if girdi.get(k) and Path(girdi[k]).is_file() else None for k in PILOT_GIRDI}


def pilot_girdi_kapi(mod, D, S, sec):
    """Pilot: ilk pilot yaziminda girdi sha'lari DURUM'a yazilir; pilot sirasinda girdi degisirse DUR. Parti: DURUM'daki pilot girdisi
    ile bugunku girdi birebir ayni olmali (pilot onayi o girdiye verildi); fark / kayit yok -> DUR. -> None (hata SystemExit)."""
    if not sec:
        return
    P = D.get("pilot_girdi")
    if any(v is None for v in S.values()):
        raise SystemExit(f"DUR-ON: girdi sha okunamadi {[k for k, v in S.items() if v is None]}; hicbir istek gonderilmedi")
    if mod == "pilot":
        if P is None:
            if set(PILOTLAR) & set(D.get("tamam") or []):
                raise SystemExit("DUR-ON: pilot tamam ama DURUM'da pilot girdisi yok; hicbir istek gonderilmedi (elle kontrol)")
            D["pilot_girdi"] = dict(S)
        elif P != S:
            raise SystemExit(f"DUR-ON: pilot sirasinda girdi degisti {sorted(k for k in S if P.get(k) != S[k])}; hicbir istek gonderilmedi")
        return
    if not isinstance(P, dict) or P != S:
        fark = sorted(k for k in S if not isinstance(P, dict) or P.get(k) != S[k])
        raise SystemExit(f"DUR-ON: {mod}: girdi pilot onayindaki girdiden farkli {fark} (yeni pilot + onay gerekir); hicbir istek gonderilmedi")


def taslak_sayfa_ek(taslak, n_sec):
    """Ayni baslik taramasi TUM taslaklari okur: ilan basina ek sayfa GET'i (ISTEK_SABIT 1 sayfa sayar). Ust sinir: mevcut taslak +
    bu kosuda acilacak her ilan."""
    return max(0, -(-(taslak + n_sec) // 100) - 1)


def yaz_hazirla(girdi, out, mod, urun=None, haric=()):
    """--yaz ag oncesi (token yenilemeden ONCE): girdi yapisi, Merkez karari, gorsel listesi, DURUM, secim, parti onayi, her secili
    ilanin metin + gorsel kapisi, ilan basi istek plani (+ geri okuma payi). -> (ilanlar, K, G, D, sec, plan); hata -> SystemExit."""
    ilanlar, yapi = ilanlar_yukle(girdi["metin"], girdi["aciklama_cam"], girdi["aciklama_standee"])
    if yapi:
        raise SystemExit(f"DUR-ON: girdi yapisi {yapi[:5]}")
    K = karar_yukle(girdi.get("karar"))
    eksik = karar_eksik(K)
    if eksik:
        raise SystemExit(f"DUR-ON: Merkez karari bekleyen madde {eksik}")
    G = gorsel_liste_yukle(girdi.get("gorsel_liste"))
    if G is None:
        raise SystemExit("DUR-ON: gorsel listesi yok")
    durum_f = out / "DURUM.json"
    D = json.load(open(durum_f)) if durum_f.exists() else {}
    sec = secim(mod, ilanlar, D, urun, haric)
    if mod != "pilot" and sec:                      # yalniz pilot onayi (pilot listing_id'lerine bagli); parti basina onay yok
        bek = pilot_onay_deger(D)
        if bek is None:
            raise SystemExit(f"DUR-ON: {mod}: DURUM'da pilot listing_id'leri yok / gecersiz; pilot onayi kurulamaz; hicbir istek gonderilmedi")
        if os.environ.get(PARTI_ONAY, "") != bek:
            raise SystemExit(f"DUR-ON: {mod} icin pilot onayi {PARTI_ONAY}={bek} yok (Merkez iki pilotu gorup onaylar); hicbir istek gonderilmedi")
    S = girdi_sha(girdi)
    S["yuk"] = yuk_ozet(ilanlar, K, G)
    pilot_girdi_kapi(mod, D, S, sec)
    plan = []
    for il in sec:                                  # tum secim kapilardan gecmeden tek istek yok
        h = metin_kontrol(il)
        g, v, gh = gorsel_kontrol(il, G.get(il["sku"]), girdi.get("gorsel_kok"))
        if h or gh:
            raise SystemExit(f"DUR-ON: {il['sku']} kapi {(h + gh)[:6]}")
        plan.append(istek_ilan(len(g), v, len((K.get(il["urun"]) or {}).get("nitelikler") or [])) + ISTEK_PAY)
    return ilanlar, K, G, D, sec, plan


def kota_oneri(rem, plan):
    """Kota yetmezse: bu kotayla bastan kac ilan sigar ve onerilen mod."""
    n, top = 0, KOTA_MIN
    for x in plan:
        if top + x > rem:
            break
        top += x; n += 1
    mod = "parti20" if n >= 20 else ("parti5" if n >= 5 else "yok (kota yenilenince)")
    return n, mod


def yaz_calistir(api, shop, girdi, out, mod, sure_dk=60, hazir=None):
    """--yaz: magaza okuma, kota kapisi (secili ilanlar x (ilan basi istek + geri okuma payi) + 10), ilan ilan yazim; ilk FAIL'de DUR."""
    ilanlar, K, G, D, sec, plan = hazir or yaz_hazirla(girdi, out, mod)
    if not sec:
        log(f"::warning::{mod}: yazilacak ilan yok (tamam {len(D.get('tamam') or [])})"); return D
    M = magaza_oku(api, shop, K)
    if M["kayit_hata"]:
        raise SystemExit(f"DUR: magaza kaydi {M['kayit_hata'][:5]}")
    if mod != "pilot":
        pilot_kontrol(api, D, K, ilanlar, M)       # parti oncesi pilotlarin state'i (kota kapisindan once; kalan bundan sonra okunur)
    ek = taslak_sayfa_ek((M.get("sayilar") or {}).get("draft", 0), len(sec))
    plan = [n + ek for n in plan]
    rem = int(api.remaining) if str(api.remaining or "").isdigit() else 0
    gerek = sum(plan) + KOTA_MIN
    log(f"::warning::KOTA kalan {rem}, gerek {gerek} ({len(sec)} ilan, ilan basi {plan[0]}.. (geri okuma payi {ISTEK_PAY} + taslak sayfa {ek} dahil) + {KOTA_MIN})")
    if rem < gerek:
        n_, oneri = kota_oneri(rem, plan)
        raise SystemExit(f"DUR: KOTA YETMEZ kalan {rem} < gerek {gerek}; baslanmadi. Bu kotayla {n_} ilan sigar; oneri: {oneri}")
    t0 = time.time()
    for i, (il, n) in enumerate(zip(sec, plan), 1):
        if (time.time() - t0) / 60 > sure_dk:
            log(f"::warning::sure {sure_dk} dk doldu; {il['sku']} ve sonrasi sonraki kosuda (kaldigi yerden)"); break
        api.kota(n + KOTA_MIN)                     # ilan yarim birakilmaz
        api.lid = None
        try:
            yaz_ilan(api, shop, out, il, M, K, G, girdi.get("gorsel_kok"), D)
        finally:
            liste_yaz(out, ilanlar, D)
        g = time.time() - t0
        log(f"ETA [{i}/{len(sec)}] {il['sku']} | gecen {g / 60:.1f} dk | kalan ~{g / i * (len(sec) - i) / 60:.1f} dk | %{100 * i // len(sec)} | kota {api.remaining}")
    return D


# ------------------------------------------------------------------ yalniz-video
def video_secim(mod, ilanlar, D, G, haric=(), yalniz=(), urun=None):
    """Yalniz-video secimi: DURUM'da tamam, tamsayi listing_id, asama tamam, pilot degil, GORSEL_LISTE'de video satiri olan ve
    videosu BU zincirce daha once gonderilmemis (D['video'] kaydi yok) ilanlar. haric / yalniz gecersiz -> DUR-ON.
    yalniz verilen SKU uygun degilse DUR-ON (sessizce atlanmaz)."""
    haric, yalniz = set(haric or ()), list(yalniz or ())
    sku_hepsi = {x["sku"] for x in ilanlar}
    bil = sorted((haric | set(yalniz)) - sku_hepsi)
    if bil or (haric | set(yalniz)) & set(PILOTLAR):
        raise SystemExit(f"DUR-ON: --haric / --yalniz gecersiz (listede yok {bil} / pilot {sorted((haric | set(yalniz)) & set(PILOTLAR))})")
    if haric & set(yalniz):
        raise SystemExit(f"DUR-ON: --haric ve --yalniz kesisiyor {sorted(haric & set(yalniz))}")
    if urun and yalniz:
        ters = [x["sku"] for x in ilanlar if x["sku"] in set(yalniz) and x["urun"] != urun]
        if ters:
            raise SystemExit(f"DUR-ON: --urun {urun} ile celisen --yalniz SKU {ters}")
    tamam, I, V = set(D.get("tamam") or []), D.get("ilanlar") or {}, D.get("video") or {}
    if not set(PILOTLAR) <= tamam:
        raise SystemExit(f"DUR: {mod} icin once pilot ({', '.join(PILOTLAR)}) tamamlanmali")

    def uygun(x):
        sku, T = x["sku"], I.get(x["sku"]) or {}
        lid = T.get("listing_id")
        return (sku in tamam and type(lid) is int and lid > 0 and T.get("asama") == "tamam" and sku not in PILOTLAR and sku not in V
                and any(satir_coz(r, None)[0] == "video" for r in (G or {}).get(sku) or []))
    if yalniz:
        olmayan = [k_ for k_ in yalniz if not uygun(next(x for x in ilanlar if x["sku"] == k_))]
        if olmayan:
            raise SystemExit(f"DUR-ON: --yalniz ilan(lar) video icin uygun degil {olmayan} (tamam degil / lid yok / pilot / videosu gonderilmis / video satiri yok)")
        kal = [x for x in ilanlar if x["sku"] in set(yalniz)]
    else:
        kal = [x for x in ilanlar if uygun(x) and x["sku"] not in haric and (urun is None or x["urun"] == urun)]
    n = VIDEO_MODLAR[mod]
    return kal if n is None else kal[:n]


def video_hazirla(girdi, out, mod, urun=None, haric=(), yalniz=()):
    """Yalniz-video ag oncesi: yaz_hazirla ile ayni kapilar (girdi yapisi, karar, gorsel listesi, pilot onayi, pilot girdi sha + yuk,
    ilan basi metin + gorsel/video kapisi). -> (ilanlar, K, G, D, sec, plan)."""
    ilanlar, yapi = ilanlar_yukle(girdi["metin"], girdi["aciklama_cam"], girdi["aciklama_standee"])
    if yapi:
        raise SystemExit(f"DUR-ON: girdi yapisi {yapi[:5]}")
    K = karar_yukle(girdi.get("karar"))
    eksik = karar_eksik(K)
    if eksik:
        raise SystemExit(f"DUR-ON: Merkez karari bekleyen madde {eksik}")
    G = gorsel_liste_yukle(girdi.get("gorsel_liste"))
    if G is None:
        raise SystemExit("DUR-ON: gorsel listesi yok")
    durum_f = out / "DURUM.json"
    D = json.load(open(durum_f)) if durum_f.exists() else {}
    sec = video_secim(mod, ilanlar, D, G, haric, yalniz, urun)
    if sec:
        bek = pilot_onay_deger(D)
        if bek is None:
            raise SystemExit(f"DUR-ON: {mod}: DURUM'da pilot listing_id'leri yok / gecersiz; pilot onayi kurulamaz; hicbir istek gonderilmedi")
        if os.environ.get(PARTI_ONAY, "") != bek:
            raise SystemExit(f"DUR-ON: {mod} icin pilot onayi {PARTI_ONAY}={bek} yok; hicbir istek gonderilmedi")
    S = girdi_sha(girdi)
    S["yuk"] = yuk_ozet(ilanlar, K, G)
    pilot_girdi_kapi(mod, D, S, sec)
    plan = []
    for il in sec:
        h = metin_kontrol(il)
        g, v, gh = gorsel_kontrol(il, G.get(il["sku"]), girdi.get("gorsel_kok"))
        if h or gh or not v:
            raise SystemExit(f"DUR-ON: {il['sku']} kapi {(h + gh)[:6] or ['video dosyasi yok']}")
        plan.append(VIDEO_ISTEK)
    return ilanlar, K, G, D, sec, plan


def video_ilan(api, shop, out, ilan, K, G, gkok, D):
    """Tek ilana video ekler (baska hicbir alan yazilmaz). Taslak degilse / baslik / kategori uyusmuyorsa dokunulmaz. Video zaten
    varsa yuklenmez (kayda alinir). Gonderildi ama gorunmuyorsa ikinci video yuklenmez (DUR). -> rapor."""
    sku = ilan["sku"]
    R = {"sku": sku, "mod": "yalniz-video", "adimlar": []}
    durum_f, rapor_f = out / "DURUM.json", out / f"CAMSTD_VIDEO_{sku}.json"
    T = (D.get("ilanlar") or {}).get(sku) or {}
    lid = T.get("listing_id")

    def kaydet():
        json.dump(D, open(durum_f, "w"), indent=1)
        json.dump(R, open(rapor_f, "w"), indent=1, ensure_ascii=False, default=str)

    hata = metin_kontrol(ilan)
    gor, vid, gh = gorsel_kontrol(ilan, (G or {}).get(sku), gkok)
    if hata or gh or not vid:
        R["kapi"] = hata + gh; kaydet()
        raise SystemExit(f"DUR-ON: {sku} kapi {(hata + gh)[:6] or ['video dosyasi yok']}")
    if type(lid) is not int or T.get("asama") != "tamam":
        kaydet(); raise SystemExit(f"DUR-ON: {sku} DURUM'da tamam + tamsayi listing_id yok {T}")
    api.lid = lid
    c0 = api.calls
    L0 = api.get(f"/listings/{lid}", ok404=True)
    if not L0 or L0.get("state") != "draft" or html.unescape(L0.get("title") or "") != ilan["baslik"] \
            or L0.get("taxonomy_id") != K[ilan["urun"]]["taxonomy_id"]:
        kaydet(); raise SystemExit(f"DUR: {sku} {lid} draft/baslik/kategori uyusmuyor; dokunulmadi")
    vids = (api.get(f"/listings/{lid}/videos", ok404=True) or {}).get("results") or []
    V = D.setdefault("video", {})
    if vids:
        R["video"] = "ilanda zaten var; yuklenmedi"
        V[sku] = lid; kaydet()
    else:
        if V.get(sku) == lid:
            kaydet(); raise SystemExit(f"DUR: {sku} video onceki kosuda gonderildi ama gorunmuyor (ikinci video yuklenmedi)")
        V[sku] = lid; kaydet()                     # yuklemeden ONCE: kopma sonrasi ikinci video yok
        ad_, mime_, d_ = video_istek(ilan)
        with open(vid[0], "rb") as fh:
            api.post_file(f"/shops/{shop}/listings/{lid}/videos", files={"video": (ad_, fh, mime_)}, data=d_)
        R["video"] = "yuklendi (tek POST)"
        for tur in range(1, 7):                    # isleme: gorunene dek en cok 6 GET (10 sn arayla)
            vids = (api.get(f"/listings/{lid}/videos", ok404=True) or {}).get("results") or []
            if vids:
                break
            if tur < 6:
                time.sleep(10)
    L = api.get(f"/listings/{lid}") or {}
    st = L.get("state")
    R["adimlar"].append(("video sonrasi", st, api.remaining))
    if st == "active":
        st2 = "?"
        try:
            api.patch(f"/shops/{shop}/listings/{lid}", {"state": "inactive"})
            st2 = (api.get(f"/listings/{lid}") or {}).get("state")
        except BaseException as e:  # noqa: BLE001
            st2 = f"hata {type(e).__name__}: {str(e)[:200]}"
        finally:
            R["adimlar"].append(("ACIL inactive", st2, api.remaining)); kaydet()
            print(f"::error::ACIL: {sku} video sonrasi active -> inactive (simdi {st2}). TUM IS DURDU.", flush=True)
            if st2 != "inactive":
                print(f"::error::ACIL BASARISIZ: {sku} listing {lid} hala {st2}; Etsy panelinden elle inactive yapilmali.", flush=True)
        raise SystemExit(2)
    R["istek"] = api.calls - c0
    R["son"] = dict(listing_id=lid, state=st, video=[(v.get("video_id"), v.get("video_state")) for v in vids])
    kotu = [a for a, v in {"state draft": st == "draft", "video 1 adet": len(vids) == 1,
                           "video_state basarisiz degil": not any(str(v.get("video_state") or "").lower() in ("failed", "deleted", "error") for v in vids)}.items() if not v]
    log(f"::warning::{sku} VIDEO {lid} state={st} | video {len(vids)} | FAIL {kotu} | istek {R['istek']} | kota {api.remaining}")
    kaydet()
    if kotu:
        raise SystemExit(f"FAIL video {sku}: {kotu}")
    return R


def video_calistir(api, shop, girdi, out, mod, sure_dk=60, hazir=None):
    ilanlar, K, G, D, sec, plan = hazir
    if not sec:
        log(f"::warning::{mod}: video eklenecek ilan yok"); return D
    M = magaza_oku(api, shop, K)
    if M["kayit_hata"]:
        raise SystemExit(f"DUR: magaza kaydi {M['kayit_hata'][:5]}")
    pilot_kontrol(api, D, K, ilanlar, M)
    rem = int(api.remaining) if str(api.remaining or "").isdigit() else 0
    gerek = sum(plan) + KOTA_MIN
    log(f"::warning::KOTA kalan {rem}, gerek {gerek} ({len(sec)} ilan x {VIDEO_ISTEK} + {KOTA_MIN})")
    if rem < gerek:
        n_ = max(0, (rem - KOTA_MIN) // VIDEO_ISTEK)
        raise SystemExit(f"DUR: KOTA YETMEZ kalan {rem} < gerek {gerek}; baslanmadi. Bu kotayla {n_} ilan sigar")
    t0 = time.time()
    for i, (il, n) in enumerate(zip(sec, plan), 1):
        if (time.time() - t0) / 60 > sure_dk:
            log(f"::warning::sure {sure_dk} dk doldu; {il['sku']} ve sonrasi sonraki kosuda"); break
        api.kota(n + KOTA_MIN)
        api.lid = None
        try:
            video_ilan(api, shop, out, il, K, G, girdi.get("gorsel_kok"), D)
        finally:
            liste_yaz(out, ilanlar, D)
        g = time.time() - t0
        log(f"ETA [{i}/{len(sec)}] {il['sku']} | gecen {g / 60:.1f} dk | kalan ~{g / i * (len(sec) - i) / 60:.1f} dk | kota {api.remaining}")
    return D


def liste_yaz(out, ilanlar, D):
    with open(out / "CAMSTD_TASLAK_LISTE.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        w.writerow(["sku", "listing_id", "asama", "link"])
        for il in ilanlar:
            T = (D.get("ilanlar") or {}).get(il["sku"]) or {}
            w.writerow([il["sku"], T.get("listing_id", ""), T.get("asama", ""), T.get("link", "")])


# ------------------------------------------------------------------ profil-olustur
def profil_olustur(api, shop, out, K):
    eksik = [e for e in karar_eksik(K) if "kargo" in e]
    if eksik:
        raise SystemExit(f"DUR-ON: kargo karari eksik {eksik}")
    R = {"olaylar": []}

    def haz_oku(U):
        haz, _ = OKU.liste(api, f"/shops/{shop}/readiness-state-definitions")
        if any(hazirlik_eslesir(x, U) is None for x in haz):
            raise SystemExit(f"DUR: hazirlik tanimi {U['hazirlik']} gun araligi okunamadi; yeni tanim acilmadi (cift tanim riski)")
        return [x for x in haz if hazirlik_eslesir(x, U) is True]

    def bol_oku(U):
        secs, _ = OKU.liste(api, f"/shops/{shop}/sections")
        return [x for x in secs if (x.get("title") or "").strip().lower() == U["bolum"].lower()], len(secs)

    def pro_oku(U):
        sps, _ = OKU.liste(api, f"/shops/{shop}/shipping-profiles")
        return [x for x in sps if (x.get("title") or "").strip() == U["profil"]]

    def tek(var, ad, alan):
        if len(var) > 1:
            raise SystemExit(f"DUR: ayni adla / tanimla {len(var)} {ad}; secim yapilmadi (elle kontrol)")
        return var[0][alan] if var else None

    def olustur(ad, alan, yol, govde, oku):
        """POST TEK gonderim (ProfilIzin tek=True). Hata (5xx dahil) -> yeniden GONDERMEZ; GET ile bakar: tam 1 kayit -> o; yoksa DUR."""
        try:
            x = api.post(yol, govde) or {}
        except SystemExit as e:
            var = oku()
            if len(var) == 1:
                R["olaylar"].append(f"{ad} POST hatasi ({str(e)[:80]}); GET ile bulundu {var[0][alan]}")
                return var[0][alan]
            raise SystemExit(f"DUR: {ad} POST hatasi ({str(e)[:120]}); GET ile {len(var)} kayit; yeniden gonderilmedi")
        if not x.get(alan):
            raise SystemExit(f"DUR: {ad} olusmadi {str(x)[:200]}")
        return x[alan]

    for u, U in URUN.items():
        hid = tek(haz_oku(U), f"{u} hazirlik tanimi", "readiness_state_id")
        if hid:
            R["olaylar"].append(f"{u} hazirlik var {hid}")
        else:
            hid = olustur(f"{u} hazirlik", "readiness_state_id", f"/shops/{shop}/readiness-state-definitions",
                          {"readiness_state": "made_to_order", "min_processing_time": U["hazirlik"][0],
                           "max_processing_time": U["hazirlik"][1], "processing_time_unit": HAZIRLIK_BIRIM}, lambda: haz_oku(U))
            R["olaylar"].append(f"{u} hazirlik olusturuldu {hid}")
        var, n_sec = bol_oku(U)
        sid = tek(var, f"bolum {U['bolum']}", "shop_section_id")
        if sid:
            R["olaylar"].append(f"{u} bolum var {sid}")
        else:
            if n_sec >= 20:
                raise SystemExit("DUR: bolum sayisi 20")
            sid = olustur(f"{u} bolum", "shop_section_id", f"/shops/{shop}/sections", {"title": U["bolum"]}, lambda: bol_oku(U)[0])
            R["olaylar"].append(f"{u} bolum olusturuldu {sid}")
        pid = tek(pro_oku(U), f"kargo profili {U['profil']}", "shipping_profile_id")
        if pid:
            R["olaylar"].append(f"{u} profil var {pid}")
        else:
            pid = olustur(f"{u} profil", "shipping_profile_id", f"/shops/{shop}/shipping-profiles", profil_govde(u, K[u]["kargo"]),
                          lambda: pro_oku(U))
            R["olaylar"].append(f"{u} profil olusturuldu {pid}")
        sp = api.get(f"/shops/{shop}/shipping-profiles/{pid}") or {}
        if not any(h[0] == DUNYA for h in profil_hedef(sp)):     # everywhere else hedefi yoksa tek POST (tum dunya, Serdar 11 Ara)
            yol = f"/shops/{shop}/shipping-profiles/{pid}/destinations"
            try:
                api.post(yol, dunya_govde())
                R["olaylar"].append(f"{u} profil {pid} everywhere else hedefi eklendi")
            except SystemExit as e:                  # yeniden GONDERILMEZ; asagidaki geri okuma karar verir
                R["olaylar"].append(f"{u} profil {pid} everywhere else POST hatasi ({str(e)[:80]}); geri okumaya bakilir")
            sp = api.get(f"/shops/{shop}/shipping-profiles/{pid}") or {}
        hed = profil_hedef(sp)
        R[u] = dict(profil=pid, hedef=hed, cikis=sp.get("origin_country_iso"))
        if hed != kargo_hedef() or sp.get("origin_country_iso") != KARGO["ulke"]:
            json.dump(R, open(out / "PROFIL_OLUSTUR.json", "w"), indent=1, ensure_ascii=False, default=str)
            raise SystemExit(f"DUR: {u} profil hedefleri {hed} (beklenen {kargo_hedef()})")
    json.dump(R, open(out / "PROFIL_OLUSTUR.json", "w"), indent=1, ensure_ascii=False, default=str)
    log(f"::warning::PROFIL {R['olaylar']}")
    return R


def profil_govde(u, kg):
    U = URUN[u]
    return {"title": U["profil"], "origin_country_iso": KARGO["ulke"], "origin_postal_code": kg.get("origin_postal_code") or "<MERKEZ KARARI>",
            "primary_cost": KARGO["ilk"], "secondary_cost": KARGO["ek"], "min_processing_time": U["hazirlik"][0],
            "max_processing_time": U["hazirlik"][1], "processing_time_unit": "business_days", "destination_country_iso": KARGO["ulke"],
            "min_delivery_days": kg.get("min_delivery_days") or "<MERKEZ KARARI>", "max_delivery_days": kg.get("max_delivery_days") or "<MERKEZ KARARI>"}


def dunya_govde():
    """everywhere else hedefi (destination_region "none"; depo deseni by78_kargo_sku_aciklama.py)."""
    return {"destination_region": "none", "primary_cost": KARGO["ilk"], "secondary_cost": KARGO["ek"],
            "min_delivery_days": DUNYA_TESLIM[0], "max_delivery_days": DUNYA_TESLIM[1]}


# ------------------------------------------------------------------ kuru
def agac_duz(dugumler, yol=(), out=None):
    out = [] if out is None else out
    for n in dugumler or []:
        p = yol + (n.get("name"),)
        out.append((n.get("id"), p, bool(n.get("children"))))
        agac_duz(n.get("children"), p, out)
    return out


def kuru(api, shop, girdi, out):
    """YALNIZ GET. -> rapor sozlugu; OUT/KURU_RAPOR.json + KURU_OZET.md."""
    out.mkdir(parents=True, exist_ok=True)
    ilanlar, yapi = ilanlar_yukle(girdi["metin"], girdi["aciklama_cam"], girdi["aciklama_standee"])
    K = karar_yukle(girdi.get("karar"))
    G = gorsel_liste_yukle(girdi.get("gorsel_liste"))
    R = {"mod": "kuru", "tarih": time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime()), "yapi_hata": yapi}
    # 1) Etsy okuma
    M = magaza_oku(api, shop, K)
    duz = agac_duz((api.get("/seller-taxonomy/nodes") or {}).get("results"))
    R["taksonomi_adaylari"], R["taksonomi_nitelik"] = {}, {}
    for u, anah in TAKSONOMI_ANAHTAR.items():
        ad = [(i, " > ".join(p)) for i, p, cocuk in duz if not cocuk and any(re.search(rf"\b{re.escape(a)}\b", (p[-1] or "").lower()) for a in anah)]
        R["taksonomi_adaylari"][u] = ad
        for i, _ in ad[:3]:
            if str(i) in R["taksonomi_nitelik"]:
                continue
            ps = (api.get(f"/seller-taxonomy/nodes/{i}/properties") or {}).get("results") or []
            R["taksonomi_nitelik"][str(i)] = [dict(property_id=p.get("property_id"), ad=p.get("name"), zorunlu=p.get("is_required"),
                                                   degerler=[(v.get("value_id"), v.get("name")) for v in p.get("possible_values") or []][:60])
                                              for p in ps]
        tx = (K.get(u) or {}).get("taxonomy_id")
        if tx and not any(i == tx for i, _, c in duz if not c):
            M["kayit_hata"].append(f"{u}: karar taxonomy {tx} yaprak kategori degil / yok")
    R["kota"] = dict(bas=M["kota_bas"], son=api.remaining, istek=api.calls)
    R["etsy"] = dict(bolumler=[(b.get("shop_section_id"), b.get("title")) for b in M["bolumler"]],
                     profiller=[(p.get("shipping_profile_id"), p.get("title")) for p in M["profiller"]],
                     profil_detay=M["profil_detay"],
                     ortaklar=[(o.get("production_partner_id"), o.get("partner_name"), o.get("location"), o.get("description")) for o in M["ortaklar"]],
                     ortaklar_ham=M["ortaklar"],
                     hazirlik=[(x.get("readiness_state_id"), x.get("readiness_state"), x.get("min_processing_days"),
                                x.get("max_processing_days"), x.get("processing_time_unit")) for x in M["hazirlik"]],
                     iade=[(x.get("return_policy_id"), x.get("accepts_returns"), x.get("accepts_exchanges")) for x in M["iade"]],
                     karar_nitelik={u: [(p.get("property_id"), p.get("name"), p.get("is_required")) for p in v] for u, v in M["nitelik"].items()})
    R["kayitlar"], R["kayit_hata"] = M["kayit"], M["kayit_hata"]
    # 2) olusturulacaklar (yalniz rapor)
    olus = []
    for u, U in URUN.items():
        k = M["kayit"][u]
        if not k["hazirlik"]:
            olus.append(dict(tur="hazirlik tanimi", urun=u, govde={"readiness_state": "made_to_order", "min_processing_time": U["hazirlik"][0],
                                                                     "max_processing_time": U["hazirlik"][1], "processing_time_unit": HAZIRLIK_BIRIM}))
        if not k["bolum"]:
            olus.append(dict(tur="bolum", urun=u, govde={"title": U["bolum"]}))
        if not k["profil"]:
            olus.append(dict(tur="kargo profili", urun=u, govde=profil_govde(u, (K.get(u) or {}).get("kargo") or {})))
    R["olusturulacak"] = olus
    R["olcum"] = olcum(api, shop, M, G, ilanlar)
    R["kota"]["son"], R["kota"]["istek"] = api.remaining, api.calls
    # 3) Merkez karari
    mk = karar_eksik(K) + [h for h in M["kayit_hata"]]
    mk += [f"OLCUM {a}: olculen {v['olculen']} | kodda {v['kodda']} ({'uyusmuyor' if v['uyum'] is False else 'olculemedi'}; yazimdan once duzeltilir)"
           for a, v in R["olcum"].items() if v["uyum"] is not True]
    for u in URUN:
        if not (K.get(u) or {}).get("production_partner_id"):
            mk.append(f"{u}: uretim ortagi adaylari {R['etsy']['ortaklar']} (hangisinin cam/standee tesisi oldugu belirsiz)")
        if not (K.get(u) or {}).get("taxonomy_id"):
            mk.append(f"{u}: taxonomy adaylari {R['taksonomi_adaylari'][u][:8]}")
    R["merkez_karari"] = mk
    # 4) 156 ilan: yuk + kapilar
    ilan_R, say = [], {}
    for n_, il in enumerate(ilanlar, 1):
        mh = metin_kontrol(il)
        if G is None:
            g, v, gh = [], None, ["gorsel listesi girdisi yok (galeri MANIFEST'i bekleniyor)"]
        else:
            g, v, gh = gorsel_kontrol(il, G.get(il["sku"]), girdi.get("gorsel_kok"))
        k = M["kayit"][il["urun"]]
        kh = [f"{x} yok" for x in ("bolum", "profil", "hazirlik", "ortak") if not k.get(x)]
        th = [f"ayni baslikli ilan {M['basliklar'][il['baslik']]}"] if il["baslik"] in M["basliklar"] else []
        body = govde_olustur(il, k, K)
        if not mh:   # ortak AI beyan kapisi (etsy_common) createDraftListing govdesiyle, cam baglaminda: ag yok
            try:
                with artwork_kabul_cam():
                    EC.ai_beyan_kapisi("POST", "/shops/0/listings", data=body)
            except SystemExit as e:
                mh.append(str(e.code)[:200])
        n_g = len(g) if g else (8 if il["urun"] == "cam" else 7)
        n_v = bool(v) if G is not None else True
        n_n = len((K.get(il["urun"]) or {}).get("nitelikler") or []) or 5
        kap = dict(metin=mh, gorsel=gh, magaza_kaydi=kh, ayni_baslik=th)
        for a, v_ in kap.items():
            if v_:
                say[a] = say.get(a, 0) + 1
        ilan_R.append(dict(sira=n_, sku=il["sku"], urun=il["urun"], cift=il["cift"], sonuc="PASS" if not any(kap.values()) else "FAIL",
                           kapilar=kap, istek_tahmini=istek_ilan(n_g, n_v, n_n),
                           istek_dayanagi="gorsel listesi" if g else "varsayim: PLAN 4.2 (cam 8, standee 7 gorsel + video), nitelik 5",
                           yuk=dict(olustur=body, envanter=govde_envanter(il, k),
                                    gorseller=[dict(sira=s, dosya=p.name, alt_metin=a, sha256=h) for s, p, a, h in g],
                                    video=(dict(dosya=v[0].name, sha256=v[1]) if v else None), kisisellestirme=sorular(il),
                                    nitelikler=[dict(property_id=p, **b) for p, b in nitelik_govde(K, il["urun"])])))
    R["ilanlar"] = ilan_R
    top = sum(x["istek_tahmini"] for x in ilan_R)
    R["ozet"] = dict(ilan=len(ilan_R), pass_=sum(x["sonuc"] == "PASS" for x in ilan_R), fail=sum(x["sonuc"] == "FAIL" for x in ilan_R),
                     kapi_fail=say, istek_ilan_basi=sorted({x["istek_tahmini"] for x in ilan_R}), istek_toplam=top,
                     gun_tahmini_3000=round(top / 3000, 1), kalan_kota=api.remaining)
    R["kota"]["son"], R["kota"]["istek"] = api.remaining, api.calls
    json.dump(R, open(out / "KURU_RAPOR.json", "w", encoding="utf-8"), indent=1, ensure_ascii=False, default=str)
    (out / "KURU_OZET.md").write_text(ozet_md(R), encoding="utf-8")
    log(f"::warning::KURU {R['ozet']['pass_']}/{len(ilan_R)} PASS | kapi FAIL {say} | Merkez karari {len(mk)} | olusturulacak {len(olus)} | "
        f"Etsy GET {api.calls} | kota {R['kota']['bas']} -> {R['kota']['son']}")
    return R


def ozet_md(R):
    o = R["ozet"]
    hazir = o["fail"] == 0 and not R["merkez_karari"] and not R["olusturulacak"] and not R["yapi_hata"]
    md = ["# CAM + STANDEE Etsy taslak KURU KOSU (salt okuma)", "",
          f"- Sonuc: **{'HAZIR' if hazir else 'HAZIR DEGIL'}** | {o['pass_']}/{o['ilan']} ilan PASS, {o['fail']} FAIL",
          f"- Kapi FAIL dagilimi: {o['kapi_fail'] or 'yok'}",
          f"- Etsy GET: {R['kota']['istek']} istek; kota {R['kota']['bas']} -> {R['kota']['son']} (x-remaining-today)",
          f"- Ilan basi istek (kod sayimi): {o['istek_ilan_basi']}; 156 ilan toplam ~{o['istek_toplam']}; gunde 3000 ayrilirsa ~{o['gun_tahmini_3000']} gun (tahmin)",
          f"- Girdi yapisi: {R['yapi_hata'] or 'PASS (156 satir, 78+78 cift, SKU)'}", "", "## Merkez karari"]
    md += [f"- {x}" for x in R["merkez_karari"]] or ["- yok"]
    md += ["", "## Olusturulacak (--profil-olustur; kuru modda yazilmadi)"]
    md += [f"- {x['urun']} {x['tur']}: {json.dumps(x['govde'], ensure_ascii=False)}" for x in R["olusturulacak"]] or ["- yok"]
    md += ["", "## Magaza kayitlari", f"- {json.dumps(R['kayitlar'], ensure_ascii=False)}",
           f"- Bolumler: {R['etsy']['bolumler']}", f"- Kargo profilleri: {R['etsy']['profiller']}",
           f"- Uretim ortaklari: {R['etsy']['ortaklar']}", f"- Hazirlik tanimlari: {R['etsy']['hazirlik']}",
           "", "## Olcum (olculen | kodda)"] + [f"- {a}: {'UYUMLU' if v['uyum'] is True else ('UYUSMUYOR' if v['uyum'] is False else 'OLCULEMEDI')} | "
                                               f"olculen {json.dumps(v['olculen'], ensure_ascii=False)} | kodda {json.dumps(v['kodda'], ensure_ascii=False)}"
                                               + (f" | {v['not_']}" if v.get("not_") else "") for a, v in R["olcum"].items()] + [
           "", "## Taxonomy adaylari"]
    for u, a in R["taksonomi_adaylari"].items():
        md.append(f"- {u}: {a[:12] or 'aday yok (anahtar: ' + ', '.join(TAKSONOMI_ANAHTAR[u]) + ')'}")
    fail = [x for x in R["ilanlar"] if x["sonuc"] == "FAIL"]
    md += ["", f"## FAIL ilk 10 / {len(fail)}"] + [f"- {x['sku']}: {[v for v in x['kapilar'].values() if v][:2]}" for x in fail[:10]]
    return "\n".join(md) + "\n"


# ------------------------------------------------------------------ main
def istemci(sinif):
    k, s = os.environ.get("ETSY_API_KEY", ""), os.environ.get("ETSY_SHARED_SECRET", "")
    mask(k); mask(s)
    store = TokenStore(os.environ["TOKEN_FILE"], k, s)
    if store.needs_refresh():
        store.refresh()
    return sinif(store)


def main(argv=None):
    ap = argparse.ArgumentParser()
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--kuru", action="store_true")
    g.add_argument("--yaz", choices=sorted(MODLAR) + sorted(VIDEO_MODLAR))
    g.add_argument("--profil-olustur", action="store_true")
    ap.add_argument("--urun", choices=sorted(URUN), default=None, help="yalniz parti modlarinda: yalniz bu urunun ilanlari (cam | standee)")
    ap.add_argument("--haric", default="", help="yalniz parti modlari: virgullu SKU listesi; bu ilanlar secilmez (DURUM tamam degil, dokunulmaz)")
    ap.add_argument("--yalniz", default="", help="yalniz video modlari: virgullu SKU listesi; yalniz bu ilanlara video eklenir")
    ap.add_argument("--metin", default=os.environ.get("METIN_CSV", ""))
    ap.add_argument("--aciklama-cam", default=os.environ.get("ACIKLAMA_CAM", ""))
    ap.add_argument("--aciklama-standee", default=os.environ.get("ACIKLAMA_STANDEE", ""))
    ap.add_argument("--gorsel-liste", default=os.environ.get("GORSEL_LISTE", ""))
    ap.add_argument("--gorsel-kok", default=os.environ.get("GORSEL_KOK", ""))
    ap.add_argument("--karar", default=os.environ.get("KARAR", ""))
    ap.add_argument("--out", default=os.environ.get("OUT", "_out"))
    ap.add_argument("--sure-dk", type=int, default=60)
    a = ap.parse_args(argv)
    mod = "kuru" if a.kuru else ("profil-olustur" if a.profil_olustur else a.yaz)
    if mod != "kuru" and os.environ.get(ONAY, "") != mod:           # onay yoksa token / istemci / istek YOK
        raise SystemExit(f"DUR: {mod} icin ortamda {ONAY}={mod} yok (Serdar/Merkez onayi); hicbir istek gonderilmedi")
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    girdi = dict(metin=a.metin, aciklama_cam=a.aciklama_cam, aciklama_standee=a.aciklama_standee, gorsel_liste=a.gorsel_liste,
                 gorsel_kok=a.gorsel_kok, karar=a.karar)
    shop = os.environ["ETSY_SHOP_ID"]
    if mod == "kuru":
        return kuru(istemci(SaltOkur), shop, girdi, out)
    if mod == "profil-olustur":                 # karar dosyasi token yenilemeden ONCE denetlenir
        K = karar_yukle(a.karar)
        eksik = [e for e in karar_eksik(K) if "kargo" in e]
        if eksik:
            raise SystemExit(f"DUR-ON: kargo karari eksik {eksik}")
        return profil_olustur(istemci(ProfilIzin), shop, out, K)
    haric = [x for x in a.haric.split(",") if x]
    yalniz = [x for x in a.yalniz.split(",") if x]
    if mod in VIDEO_MODLAR:
        hazir = video_hazirla(girdi, out, mod, a.urun, haric, yalniz)
        return video_calistir(istemci(VideoKilit), shop, girdi, out, mod, a.sure_dk, hazir=hazir)
    if yalniz:
        raise SystemExit("DUR-ON: --yalniz yalniz video modlarinda kullanilir")
    hazir = yaz_hazirla(girdi, out, mod, a.urun, haric)        # girdi, karar, secim, parti onayi, kapilar: token yenilemeden ONCE
    return yaz_calistir(istemci(Kilitli), shop, girdi, out, mod, a.sure_dk, hazir=hazir)


if __name__ == "__main__":
    try:
        main()
    except SystemExit as e:
        if isinstance(e.code, str):
            print(f"::error::{e.code[:900]}", flush=True)
            raise SystemExit(1)
        raise
