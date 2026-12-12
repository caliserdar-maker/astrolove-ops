#!/usr/bin/env python3
"""Galeri yeni altin: eski altin kartlari Etsy Open API v3 ile yeni altin kartlarla degistirir (Serdar 4 Ara: KARARLAR_20261204_203
"Ayni yontemle tum ilanlari derhal guncelle", _236 "her sey kodla"). Chrome yontemi kurallari aynen (KARARLAR_20261204_205 / _206).
Galeri (rank): 1 kapak, 2 Two Signs, 3 W03_KISISEL, 4 Digital/Print, 5 Step, 6 W06_GENEL, 7 W07_MB, 8 W08_DB, 9 W09_PW, 10 W10_WP,
11 W11_CI. Video ayri, degismez. Primary color (property 200) baglari: MB->W07, DB->W08, PW->W09, WP->W10, CI->W11.
Degisen kartlar: 7 kartli ilan W03 + W06-W11. 2. asama (5 Ara): AQUARIUS_SAGITTARIUS, CAPRICORN_CAPRICORN, SAGITTARIUS_SCORPIO W03 + W10 + W11;
SAGITTARIUS_SAGITTARIUS W10 + W11; AQUARIUS_CAPRICORN W03 + W07-W11 (W06 goz onayi bekliyor; ISTISNA). Baslik, fiyat, etiket, aciklama, varyasyon degerleri, kapak (rank 1) ve video
DEGISMEZ; updateListing / listing PATCH / envanter yazimi YOK (CLAUDE.md 7 Eyl: updateListing taslagi yayina alir).

Girdiler:
  --kaynak data/galeri_yeni_altin/galeri_api_kaynak.csv (cift, ilan_no, kart, rank, drive_yol, sha256, drive_id, boyut_bayt, kaynak):
      W06-W09 ESLEME_46270077860 (sha256), W03 / W10 / W11 DURUM_46243503818 PASS; kalan 23 ilanin 61 W03 / W10 / W11 satirinin sha256,
      drive_id, boyut_bayt degerleri Merkez onayli listeden (5 Ara, DUSUK-2). sha256'si bos kart HATA (plana girmez); sha256 ya da
      boyut farkli dosya HATA. drive_id kaynak kaydi (indirme drive_yol ile).
  --dosya-dir: Drive dosyalari drive_yol ile ayni goreli yolda (rclone copy gdrive: --files-from).
  --yedek-dir: 29 Kas canli galeri yedegi TEMP/POSTER_GALERI_V11_YEDEK/20261129_070727/<ilan>_<CIFT>/GALERI.json. BEKLENEN ESKI DURUM
      = bu yedekle TAM esitlik (11 gorsel kimligi rank sirasiyla + 5 renk bagi). Farkliysa ilana dokunulmaz (HATA; ZATEN istisnasi asagida).
      Olcum 4 Ara (galeri-v11-yedek-oku 47401496269, damga 20261204_184828): dokunulmamis SAGITTARIUS_SAGITTARIUS = yedek (11 + 5 ayni).
  --ilanlar virgullu listing_id (girdi listesi, sira korunur); --tek <listing_id> tek ilan kipi (listede olmali).
  Yazimda birden fazla ilan varsa --pilot-rapor zorunlu: ayni plan_damga ile tek ilanlik PASS yazim kosusunun RAPOR.json'u (once pilot, 29 Eki dersi).
Modlar:
  --kuru: ETSY SALT OKUMA (yd_envanter_oku.salt_okur: GET disi DUR). Ilan basina: kota kapisi, okuma (ilan, kararli galeri, baglar,
      video), beklenen eski durum kapisi, dosya kapisi (var, JPEG 3000x2250, sha256 = kaynak (doluysa), kartlar birbirinden farkli:
      cift MSE >= FARK), ESKI ICERIK kapisi: silinecek her eski canli gorsel CDN'den indirilir, en yakin KENDI karti olmali, kendi MSE
      <= ESKI_MSE_UST (60), ikinci en yakin >= ESKI_KAT (5) x kendi ve >= kendi + ESKI_FARK (40) (tutmazsa HATA, plana girmez; kuru
      listenin tamamini olcer; olcum RAPOR'da her kart icin); indirilemezse HATA. HAZIR ilanlar PLAN_GALERI_API.json'a;
      plan_damga = <kosu>_<sha256(plan girdileri) ilk 12>.
  yazim (--confirm GALERI_API + --plan + --plan-damga): ilan basina sira (her adim geri okunur):
      0. kota: ilan basinda ve canli okumadan SONRA (ilk istekten once kalan bilinmez) kalan >= en kotu tahmin + KOTA_SINIRI;
         kalan bilinmiyorsa yazim yok. Sure: kilit anindan (--t0) gecen + ILAN_DK (25; kuru 4) > --azami-dk (60) ise ilan baslamaz.
      1. canli = plan kapisi; ONCE kaydi (11 kimlik rank sirasiyla, alt metin, baglar, video) yerel + Drive (--kayit-uzak);
         degisecek eski kartlarin CDN tam boy yedegi (YEDEK_CDN/, eski78 deseni: inmezse yazim yok); ESKI ICERIK kapisi bu baytlarla
         yeniden (yazimdan hemen once): tutmazsa yazim yok, HATA, kosu DUR.
      2. yeni kartlar rank = (en buyuk rank + 1) ile sona yuklenir (8 Kas olcumu: sona ekleme; overwrite YOK), alt metin = degisen eski
         gorselin alt metni; cift yukleme yok (eski78 yukle_guvenli). Geri okuma: kimlik kumesi = ONCE + yeniler, ilk 11 ONCE sirasinda.
      3. icerik dogrulama: yuklenen her gorselin url_fullxfull'u CDN'den indirilir (her denemede galeriden yeniden okunur), ilanin yerel
         yeni kartlariyla MSE (400x300 RGB): en iyi = hedef kart, en iyi MSE <= ESIK_MSE (20), ikinci en iyi >= KAT (5) x en iyi ve
         ikinci - en iyi >= FARK (40), eslesme birebir.
      4. renk baglari TEK variation-images POST'u (belge: "overwrites all existing variation images"): degisen kartin rengi yeni
         kimlige, digerleri aynen; kararli geri okuma = hedef.
      5. silmeden once galeri yeniden okunur (esezamanli degisiklik kapisi); eski kartlar silinir (ok404: 5xx tekrarinda islenmis silme
         404 doner; sonuc galeriden okunur). Bagli gorsel silinmez: baglar 4'te tasindi.
      6. sira: hedef 11'li liste. Oturmamissa rank 2..11 icin listing_image_id + rank + alt_text POST'u (rank 1 kapaga yalniz rank
         degeri 1 degilse yazilir; eski78 sira adimi; en fazla 2 gecis, uzun bekleme penceresi). Rank yazimi renk baglarini silebilir
         (19 Eyl olcumu): baglar EN SONDA yeniden okunur, hedef degilse yeniden yazilir.
      7. son dogrulama harfi harfine: 11 kimlik rank sirasiyla = hedef, rank 1..11, alt metinler = hedef, baglar = hedef (5),
         video kimlikleri = ONCE, state active. SONRA kaydi (11 kimlik + url) yerel + Drive.
      ZATEN (KARARLAR_20261204_213 b): yalniz bu kodun PASS kaydiyla (--durum-dir BITTI/<ilan>.json; is akisi Drive API/BITTI)
      BIREBIR esitlik (11 kimlik + rank + alt metin, 5 bag, video, state): dokunulmaz, HATA sayilmaz. Kayittaki kart seti bugunku
      kart setiyle hic ortak karti yoksa (onceki asama, 5 Ara) kayit yok sayilir; karari 29 Kas / yedek_damga kimlik kapisi verir. Icerige (MSE) dayali otomatik
      "zaten yeni" YOK: 29 Kas yedeginden tek fark (Chrome ile biten ilan dahil) HATA. DUR'da kalan ilan sonraki kosuda HATA olur.
      KESINTI (SIGINT / SIGTERM, DUSUK-4): yazim yapilmissa YARIM kaydi (<out>/YARIM/<ilan>.json; is akisi Drive API/YARIM), kosu
      durur; YARIM kaydi olan ilan sonraki kosularda HATA (kayit elle bakildiktan sonra elle silinir).
      ESKI KART SILINMISKEN hata (karar galeriden; inceleme 2. tur O-A, ek O-1/O-2): geri donulmez (eski kartlari yeniden baglama olculmedi, rank yazimi baglari
      siler); ileri tamamlama: baglar hedefe, kalan bagsiz eski kartlar silinir, sira hedefe (yeni kartlar icerikce dogrulandi) -> DUR.
      Geri alma / ileri tamamlama icin kota yetmiyorsa yalniz bag onarimi (yetiyorsa), baska yazim yok -> DUR. ONCE kaydi + CDN yedegi Drive'a yazilamazsa yazim yok.
      GERI ALMA (degisen eski kartlarin hepsi galerideyken), sira: (a) eski kartlar galeride dogrulanir (silinen gorseli yeniden baglama
      kullanilmaz: olculmedi); dogrulanamazsa yeni kartlar SILINMEZ, baglar yeni kartlara (hedef) yazilir, DUR. (b) baglar ONCE'ye (farkliysa) ve
      dogrulanir; tutmazsa yeni kartlar silinmez, DUR. (c) ancak bundan sonra bu kosunun yukledigi kimlikler silinir. (d) sira ONCE'ye,
      baglar yeniden. (e) ONCE ile birebir dogrulama (kimlik, rank, alt metin, baglar, video, state), GERI.json -> HATA.
      Dogrulama tutmazsa DUR (kosu durur, elle bakilmali).
      Kosu durdurma (CLAUDE.md Etsy toplu yazim madde 3 + gorev metni): yazim yapilmis ilanda HATA (geri alindi) ya da DUR -> kosu DUR;
      yazim yapilmamis HATA (canli != beklenen, plan disi) ust uste ARDISIK_HATA_DUR (3) olursa DUR. Kalanlar KALAN.
Kota: tahmin istek_tahmini() (kod yollarindan sayim). Etsy kilidi is akisinda (kilit_bekle.py). Cikti --out: PLAN_GALERI_API.json
(kuru), RAPOR.json, RAPOR.md, SONUC.csv, ilanlar/<ilan>/ONCE.json, ARA.json, ESLESME.json, YEDEK_CDN/, SONRA.json | GERI.json.
Kayit Drive'a gider (acik depoya ilan disi veri girmez).
Kullanim: galeri_api.py --kaynak K.csv --yedek-dir Y --dosya-dir D --ilanlar 1,2 --out O --kuru
          galeri_api.py ... --confirm GALERI_API --plan PLAN.json --plan-damga <kosu>_<sha12> (--tek ID | --pilot-rapor R.json)
          [--azami-ilan N] [--t0 EPOCH --azami-dk DK]"""
import argparse
import calendar
import csv
import email.utils
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path

KOK = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(KOK / "scripts" / "etsy"))
import cl_galeri_degistir as G  # noqa: E402
import eski78_gorsel_yukle as Y  # noqa: E402
from etsy_common import KOTA_SINIRI, metin_yasak_kapisi  # noqa: E402  (KOTA_SINIRI: Serdar 15 ve 24 Eki: 10; degistirilmez)

ONAY = "GALERI_API"
PLAN_AD = "PLAN_GALERI_API.json"
RENK_PID = 200
N = 11
KART_RANK = {"W03_KISISEL": 3, "W06_GENEL": 6, "W07_MB": 7, "W08_DB": 8, "W09_PW": 9, "W10_WP": 10, "W11_CI": 11}
RENK_RANK = {"Midnight Blue": 7, "Deep Black": 8, "Pure White": 9, "Warm Parchment": 10, "Champagne Ivory": 11}
SET7 = ("W03_KISISEL", "W06_GENEL", "W07_MB", "W08_DB", "W09_PW", "W10_WP", "W11_CI")
# 1. asama (4 Ara, KARARLAR_20261204_205): AQUARIUS_SAGITTARIUS, CAPRICORN_CAPRICORN, SAGITTARIUS_SCORPIO yalniz W06-W09,
# SAGITTARIUS_SAGITTARIUS W03 + W06-W09 (W03 / W10 / W11 o gun uretilmemisti; 5 Ara API yazimiyla bitti).
# 2. asama (Merkez 5 Ara, KARARLAR_20261205_22): kalan eski kartlar; beklenen eski durum = 5 Ara canli okumasi (yedek_damga 20261205_072037).
# AQUARIUS_CAPRICORN W06: kapi d (k3 halka bulunamadi, 3 kosu) goz onayi bekliyor; onaya kadar W06 eski kalir (sonraki asama).
SET3 = ("W03_KISISEL", "W10_WP", "W11_CI")
SET2 = ("W10_WP", "W11_CI")
SET6 = ("W03_KISISEL", "W07_MB", "W08_DB", "W09_PW", "W10_WP", "W11_CI")
ISTISNA = {"AQUARIUS_SAGITTARIUS": SET3, "CAPRICORN_CAPRICORN": SET3, "SAGITTARIUS_SCORPIO": SET3, "SAGITTARIUS_SAGITTARIUS": SET2,
           "AQUARIUS_CAPRICORN": SET6}
ESIK_MSE, KAT, FARK = 20.0, 5.0, 40.0      # icerik eslesmesi (gorev metni, Merkez Chrome eslestir.py esikleri)
# ESKI ICERIK (olumlu) kapisi (Merkez 5 Ara ORTA-1 + KARARLAR_20261204_213): silinecek her eski gorsel (CDN) ilanin yeni kartlarina
# MSE ile: en yakin KENDI karti, kendi MSE <= ESKI_MSE_UST, ikinci en yakin >= ESKI_KAT x kendi VE >= kendi + ESKI_FARK.
# Olcum (5 Ara, yerel; 29 Kas yedegi CDN gorselleri + onayli yeni dosyalar, 400x300 BOX): VIRGO_VIRGO + LEO_LEO, 14 eski gorsel:
# kendi MSE 4-27 (eski ve yeni kart yalniz altin tonunda farkli), ikinci en yakin en az 168 (W07 <-> W08), oran en az 7,65 (W08: 167,78 / 21,93),
# pay en az 146. Esik: kendi <= 60 (olculen en buyuk 27 ile en kucuk yanlis kart 168 arasinda), oran 5 ve pay 40 (icerik kapisiyla
# ayni). W07 / W08 icin baglayici olan oran 5'tir (ikinci ~168 iken kendi <= ~33); olculen en kotu oran 7,65 (pay 1,5 kat). Olcum 23
# ilanin 2'si (7 kartli); kuru kosu 23 ilanin hepsini olcer ve RAPOR'a yazar (yazimdan once). Eski MSE <= 20 "zaten yeni" kapisi
# KALDIRILDI (olcum: 14 gercek eski gorselin 9'u <= 20).
ESKI_MSE_UST, ESKI_KAT, ESKI_FARK = 60.0, 5.0, 40.0
OLCU = (400, 300)                          # MSE olcegi (3000x2250 -> 400x300, 4:3)
ARDISIK_HATA_DUR = 3
SIRA_GECIS = 2
BEKLE_CARPAN = 3                           # silme / rank sonrasi oturma penceresi: OKUMA_TEKRAR x 3 (cl_galeri_degistir.py:212, 30 Eyl)
CDN_TEKRAR, CDN_BEKLE = 6, 5               # yeni yuklenen gorsel CDN'de gecikmeli (Etsy belge: asenkron isleme)
KAPAK_BEKLE = 20                           # kapakta koken (ETag + Last-Modified) yanit aranirken ek okumalar arasi bekleme (sn); her okuma baska ad cozumleme (PIN_SIRA)
KAPAK_EK_OKUMA = 7                         # koken yanit gelmezse en cok 7 ek okuma (Merkez 12 Ara: 6-8 okuma; sabitleme olcumu: 12 Ara ad cozumleme ~%50 Akamai)
KAPAK_META = ("full_width", "full_height", "hex_code", "rank")   # API gorsel ust verisi (varsa); karsilastirilir
KAPAK_DAMGA = ("creation_tsz", "created_timestamp", "updated_timestamp")   # zaman damgalari: Etsy yazim yan etkisiyle tazelenir (12 Ara 4570113675); karsilastirilmaz, 'damga' bilgisi olarak kaydedilir
ON_OMUR = 24 * 3600                        # kapak on kaydi (salt okuma on kosusu) en cok 24 saat gecerli
ON_DENEME = 6                              # on kosu: ilan basina en cok 6 deneme (Merkez 12 Ara (b))
ON_ARALIK = 600                            # on kosu: denemeler arasi sn (10-15 dk)
BASLA = {"ts": None}                       # yazim kosusunun baslangic ani (epoch; calistir basinda); kucuk resim turev yenilemesi kurali (kapak_karar)
ON_ZORUNLU = True                          # duzen 9 yazim betikte de on kayit ister (--kapak-on-kayit); yalniz testler False yapar
ON_KAYIT = {"dir": None, "plan_damga": ""}                   # yazim kosusu: on kayit klasoru (--kapak-on-kayit); None = eski yol (kayitsiz, yazimdan once okuma)
ILAN_DK = 36                               # sure butcesi: bir ilanin en kotu suresi (dk); kod okumasi: ileri yol uyku toplami ~942 sn
                                           # + geri alma ~6,5 dk = ~22 dk (inceleme 2. tur O-B), HTTP suresi icin pay
ILAN_DK_KURU = 4                           # kuru: okuma 28 sn + 7 x CDN 25 sn = ~3,4 dk (inceleme 2. tur D6)
DRIVE_AD = re.compile(r"^OFIS/GALERI_YENI_ALTIN/(?P<c>[A-Z]+_[A-Z]+)/\d+_\d+/yeni/(?P=c)_(?P<k>W\d\d_[A-Z]+)_YENI_TUM_ALTIN\.jpg$")
CDN = Y.cdn_indir                          # test: sahte CDN

# ---------------------------------------------------------------- DUZEN 9 (galeri duzeltme, Merkez 11 Ara karar 5)
# Bugunku canli galeri 9 gorsel (W04 / W05 78 ilandan kalkti; 10 Ara okumasi galeri-v11-yedek-oku 48645419712, damga 20261210_205601):
# 1 kapak, 2 W02, 3 W03, 4 W06 "Choose Your Color", 5 W07 MB, 6 W08 DB, 7 W09 PW, 8 W10 WP, 9 W11 CI. Renk baglari rank 5-9.
# --duzen 9: N / KART_RANK / RENK_RANK / DRIVE_AD bu tabloya baglanir; kart seti W06_GENEL icermeli (dijital ifadesiz yeni W06 her
# ilanda degisir); alt metin hedefi (--alt-hedef, 1..9 tam liste) plan girdisine girer (plan_damga kapsar); kapak (rank 1) dahil
# her rank'in alt metni hedefe yazilir. Yontem ve kapilar (eski durum = yedek, ESKI ICERIK, icerik eslesmesi, geri alma) aynen.
DUZEN9 = dict(
    N=9,
    KART_RANK={"W03_KISISEL": 3, "W06_GENEL": 4, "W07_MB": 5, "W08_DB": 6, "W09_PW": 7, "W10_WP": 8, "W11_CI": 9},
    RENK_RANK={"Midnight Blue": 5, "Deep Black": 6, "Pure White": 7, "Warm Parchment": 8, "Champagne Ivory": 9},
    DRIVE_AD=re.compile(r"^OFIS/GALERI_DUZELTME_\d{8}/kart/(?P<c>[A-Z]+_[A-Z]+)_(?P<k>W\d\d_[A-Z]+)\.jpg$"))
DUZEN11 = dict(N=N, KART_RANK=KART_RANK, RENK_RANK=RENK_RANK, DRIVE_AD=DRIVE_AD)
DUZEN = {"ad": 11}
ALT_UST = 250                              # Etsy alt metin siniri (gorev metni: <= 250)
ALT_YASAK = re.compile(r"astrolove|\bai\b|artificial|generated|digital|download|printable|\bpdf\b|instant", re.I)
BANT9 = (2000, 2140)                       # W06 alt satir bandi (w06_alt_satir.py BANT); duzen 9 icerik kapisi ek olcusu


def duzen_kur(ad):
    """--duzen 9: modul tablolarini bugunku 9'lu galeriye baglar (once cagrilir; 11 varsayilan, eski davranis birebir)."""
    global N, KART_RANK, RENK_RANK, DRIVE_AD
    if str(ad) not in ("9", "11"):
        raise SystemExit(f"DUR: --duzen 9 ya da 11 ({ad})")
    t = DUZEN9 if str(ad) == "9" else DUZEN11
    N, KART_RANK, RENK_RANK, DRIVE_AD = t["N"], t["KART_RANK"], t["RENK_RANK"], t["DRIVE_AD"]
    DUZEN["ad"] = int(ad)


def alt_hedef_oku(yol):
    """--alt-hedef CSV (ilan, rank, alt_text): -> {ilan: [alt rank 1..N]}. Her ilan 1..N tam, bos yok, <= ALT_UST, yasak ifade yok,
    metin_yasak_kapisi (etsy_common) uyarisi yok sayilmaz: eslesme varsa DUR. Bicim hatasi SystemExit (kosu baslamaz)."""
    H = {}
    for r in csv.DictReader(open(yol, encoding="utf-8")):
        il, rk, t = r.get("ilan", ""), r.get("rank", ""), Y.alt_norm(r.get("alt_text"))
        if not re.fullmatch(r"\d{6,12}", il) or not re.fullmatch(r"\d{1,2}", rk) or not 1 <= int(rk) <= N:
            raise SystemExit(f"DUR: alt hedef satiri bicimi: {il} {rk}")
        if not t or len(t) > ALT_UST or ALT_YASAK.search(t) or "–" in t or "—" in t:
            raise SystemExit(f"DUR: alt hedef {il} r{rk}: bos / > {ALT_UST} / yasak ifade: {t[:80]}")
        if metin_yasak_kapisi("POST", f"/listings/{il}/images", {"alt_text": t}, mod="ENGEL"):   # BAGLAM eslesmesi de kabul edilmez
            raise SystemExit(f"DUR: alt hedef {il} r{rk}: etsy_common metin kapisi eslesmesi: {t[:80]}")
        d = H.setdefault(il, {})
        if int(rk) in d:
            raise SystemExit(f"DUR: alt hedef {il} r{rk} iki kez")
        d[int(rk)] = t
    for il, d in H.items():
        if sorted(d) != list(range(1, N + 1)):
            raise SystemExit(f"DUR: alt hedef {il}: rank 1..{N} tam degil ({sorted(d)})")
    return {il: [d[r] for r in range(1, N + 1)] for il, d in H.items()}


# W06 BANT kapisi (duzen 9; tek kartli ilanda MSE eslesmesinin "ikinci en yakin" ayrimi yok, eski ve yeni W06 yalniz alt satirda farkli).
# Olcum (11 Ara, yerel, Pillow 11.0.0; 78 ilan: 10 Ara canli W06 CDN kopyasi + yeni kart, JPEG q80 yeniden kodlama benzetimi; bant
# y 2000-2140 tam cozunurluk RGB MSE): yeni ~ yeni(q80) en cok 3,54; yeni(q80) ~ eski en az 1647,8; eski(q80) ~ eski en cok 0,67;
# eski(q80) ~ yeni en az 1638,4; oran en az 465. Esik: yuklenen (CDN) ~ yeni <= BANT_YENI_UST (50) VE ~ eski >= BANT_ESKI_ALT (500) VE
# eski / yeni >= KAT; yazim oncesi: canli eski W06 ~ yeni kart >= BANT_ESKI_ALT (canli kart gercekten eski satirli). Gercek Etsy CDN
# kodlamasi pilotta olculur ve RAPOR'a yazilir (ESLESME.json W06_bant).
BANT_YENI_UST, BANT_ESKI_ALT = 50.0, 500.0


def bant_olcu(b):
    """W06 alt satir bandi tam cozunurluk (3000x140 RGB); boyut 3000x2250 degilse ValueError"""
    import numpy as np
    from PIL import Image
    im = Image.open(io.BytesIO(b))
    if im.size != (3000, 2250):
        raise ValueError(f"bant olcusu: boyut {im.size} (3000x2250 beklenir)")
    return np.asarray(im.convert("RGB").crop((0, BANT9[0], 3000, BANT9[1])), dtype="float32")


def bant_kapisi(cdn_b, yeni_b, eski_b):
    """yuklenen W06 (CDN) bantta yeni karta yakin, eski canli karttan acik payla uzak. -> (sorun, olcum)"""
    try:
        c, y, e = bant_olcu(cdn_b), bant_olcu(yeni_b), bant_olcu(eski_b)
    except Exception as ex:   # noqa: BLE001
        return [f"W06 bant: {str(ex)[:100]}"], dict(hata=str(ex)[:100])
    my, me = mse(c, y), mse(c, e)
    o = dict(yeni_mse=round(my, 2), eski_mse=round(me, 2), oran=round(me / my, 1) if my > 0 else None)
    s = []
    if my > BANT_YENI_UST:
        s.append(f"W06 bant: yuklenen ~ yeni MSE {my:.1f} > {BANT_YENI_UST}")
    if me < BANT_ESKI_ALT or me < KAT * my:
        s.append(f"W06 bant: yuklenen ~ eski MSE {me:.1f} (>= {BANT_ESKI_ALT} ve >= {KAT} x {my:.1f} gerekir)")
    return s, o


def eski_bant_sorun(eski_b, yeni_b, olcum):
    """yazim / plan oncesi: canli eski W06 bantta yeni karttan acik payla farkli (eski satir duruyor). olcum'e yazar."""
    try:
        m = mse(bant_olcu(eski_b), bant_olcu(yeni_b))
    except Exception as ex:   # noqa: BLE001
        return [f"eski W06 bant: {str(ex)[:100]}"]
    olcum.setdefault("W06_GENEL", {})["bant_eski_yeni_mse"] = round(m, 2)
    return [] if m >= BANT_ESKI_ALT else [f"eski W06 bant: yeni karta MSE {m:.1f} < {BANT_ESKI_ALT} (canli W06 zaten yeni ya da farkli)"]


def log(m):
    try:
        print(m, flush=True)
    except OSError:   # is akisi iptalinde tee olmus olabilir (BrokenPipe): kayit yazimi ve kosu sonu surmeli
        pass


def jdump(x):
    return json.dumps(x, sort_keys=True, ensure_ascii=False, separators=(",", ":"))


def sha256_b(b):
    return hashlib.sha256(b).hexdigest()


def ts_utc_epoch(t):
    """'YYYY-MM-DD HH:MM:SS' (UTC, simdi()) -> epoch sn; ayristirilamazsa None"""
    try:
        return calendar.timegm(time.strptime(t, "%Y-%m-%d %H:%M:%S"))
    except (TypeError, ValueError):
        return None


def simdi():
    return time.strftime("%Y-%m-%d %H:%M:%S", time.gmtime())


class Geri(Exception):
    """yazim sirasinda tutarsizlik: geri alma gerekir"""


class Kesinti(BaseException):
    """SIGINT / SIGTERM (Merkez 5 Ara DUSUK-4). GitHub Actions iptali: SIGINT, ~7,5 sn sonra SIGTERM, ~2,5 sn sonra SIGKILL; geri alma
    (dakikalar) sigmaz: yazim yapilmissa ilan YARIM kaydi (yerel, hemen) yazilir, kosu durur; always adimi kaydi Drive API/YARIM'a koyar."""


_KORUMA = {"n": 0, "bekleyen": None}   # korumali bolum (token yenileme) sirasinda gelen sinyal bolum bitince islenir


def _sinyal(no, _f):
    import signal
    for s in (signal.SIGINT, signal.SIGTERM):   # kayit yazilirken ikinci sinyal kesmesin
        signal.signal(s, signal.SIG_IGN)
    if _KORUMA["n"]:
        _KORUMA["bekleyen"] = no; return
    raise Kesinti(f"sinyal {no}")


def korumali(f):
    """f sirasinda Kesinti atilmaz, bitince atilir (2. inceleme turu: token yenileme POST'u ile dosyaya yazim arasinda kesilirse yeni
    refresh token kaybolur; etsy_common TokenStore.refresh)."""
    def g(*a, **k):
        _KORUMA["n"] += 1
        hata = None
        try:
            return f(*a, **k)
        except BaseException as e:   # bolum hatasi (or. token yenileme 400) kesinti iletisinde kaybolmasin
            hata = e
            raise
        finally:
            _KORUMA["n"] -= 1
            if not _KORUMA["n"] and _KORUMA["bekleyen"] is not None:
                no, _KORUMA["bekleyen"] = _KORUMA["bekleyen"], None
                ek = f"; bolum hatasi: {str(getattr(hata, 'code', None) or hata)[:160]}" if hata is not None else ""
                raise Kesinti(f"sinyal {no} (korumali bolumden sonra{ek})")
    g._korumali = True
    return g


def kesinti_kur():
    import signal
    for s in (signal.SIGINT, signal.SIGTERM):
        signal.signal(s, _sinyal)


# ---------------------------------------------------------------- girdi
def beklenen_set(cift):
    return ISTISNA.get(cift, SET7)


def set_uygun(cift, kartlar):
    """kart seti kurali. 11: ISTISNA / SET7 birebir. 9: W06_GENEL zorunlu (her ilanda dijital ifadesiz W06), digerleri KART_RANK'ta
    (bozuk kart duzeltmeleri kaynaktaki onayli satirla; kaynak satiri sha256 ister)."""
    if DUZEN["ad"] == 9:
        return "W06_GENEL" in kartlar and all(k in KART_RANK for k in kartlar)
    return tuple(kartlar) == beklenen_set(cift)


def kaynak_oku(yol):
    """-> {cift: {"ilan": id, "kart": {kart: satir}}}; bicim hatasi SystemExit (kosu baslamaz)."""
    K = {}
    for r in csv.DictReader(open(yol, encoding="utf-8")):
        c, k = r["cift"], r["kart"]
        m = DRIVE_AD.match(r["drive_yol"])
        if (k not in KART_RANK or str(KART_RANK[k]) != str(r["rank"]) or not re.fullmatch(r"\d{6,12}", r["ilan_no"])
                or not m or m.group("c") != c or m.group("k") != k or not re.fullmatch(r"([0-9a-f]{64})?", r.get("sha256") or "")
                or not re.fullmatch(r"([A-Za-z0-9_-]{20,64})?", r.get("drive_id") or "")
                or not re.fullmatch(r"([1-9][0-9]{0,8})?", r.get("boyut_bayt") or "")):
            raise SystemExit(f"DUR: kaynak satiri bicimi: {c} {k} {r['drive_yol'][:90]}")
        d = K.setdefault(c, dict(ilan=r["ilan_no"], kart={}))
        if d["ilan"] != r["ilan_no"] or k in d["kart"]:
            raise SystemExit(f"DUR: kaynak {c}: ilan no farkli ya da {k} iki kez")
        d["kart"][k] = r
    return K


def kartlar_sirali(d):
    return sorted(d["kart"], key=lambda k: KART_RANK[k])


# ---------------------------------------------------------------- gorsel karsilastirma
def kucuk(b):
    import numpy as np
    from PIL import Image
    im = Image.open(io.BytesIO(b)).convert("RGB").resize(OLCU, Image.Resampling.BOX)
    return np.asarray(im, dtype="float32")


def mse(a, b):
    import numpy as np
    return float(np.mean((a - b) ** 2))


def yerel_fark(yerel):
    """kartlar birbirinden farkli: en kucuk cift MSE >= FARK. -> (en kucuk, cift)"""
    ks = sorted(yerel)
    en = (None, None)
    for i, a in enumerate(ks):
        for b in ks[i + 1:]:
            m = mse(yerel[a], yerel[b])
            if en[0] is None or m < en[0]:
                en = (round(m, 2), (a, b))
    return en


def eslesme(yeni, yerel, hedef):
    """yeni: {image_id: dizi}; yerel: {kart: dizi}; hedef: {image_id: kart}. -> (sorun listesi, ayrinti)"""
    sorun, ayr, bulunan = [], {}, {}
    for iid, a in yeni.items():
        s = sorted((mse(a, v), k) for k, v in yerel.items())
        (m1, k1), (m2, _) = s[0], (s[1] if len(s) > 1 else (float("inf"), None))
        ayr[str(iid)] = dict(hedef=hedef[iid], en_iyi=k1, mse1=round(m1, 2), mse2=round(m2, 2))
        bulunan[iid] = k1
        if k1 != hedef[iid]:
            sorun.append(f"{iid}: en iyi eslesme {k1} (hedef {hedef[iid]}, MSE {m1:.1f})")
        elif m1 > ESIK_MSE:
            sorun.append(f"{iid} {k1}: MSE {m1:.1f} > {ESIK_MSE}")
        elif not (m2 >= KAT * m1 and m2 - m1 >= FARK):
            sorun.append(f"{iid} {k1}: ikinci en iyi {m2:.1f} ayirt etmiyor (>= {KAT} x {m1:.1f} ve fark >= {FARK} gerekir)")
    if sorted(bulunan.values()) != sorted(hedef.values()):
        sorun.append("eslesme birebir degil (iki gorsel ayni karta)")
    return sorun, ayr


def eski_eslesme(eski, yerel):
    """ESKI ICERIK kapisi. eski: {kart: canli eski gorsel dizisi}; yerel: {kart: yeni kart dizisi}. -> (sorun, ayrinti {kart: olcum})"""
    sorun, ayr = [], {}
    for k, a in sorted(eski.items()):
        s = sorted((mse(a, v), kk) for kk, v in yerel.items())
        (m1, k1), (m2, k2) = s[0], (s[1] if len(s) > 1 else (float("inf"), None))
        oran = round(m2 / m1, 2) if m1 > 0 else None
        ayr[k] = dict(en_yakin=k1, kendi_mse=round(mse(a, yerel[k]), 2) if k in yerel else None, ikinci=k2, ikinci_mse=round(m2, 2),
                      oran=oran, pay=round(m2 - m1, 2))
        if k1 != k:
            sorun.append(f"eski {k}: en yakin kart {k1} (MSE {m1:.1f}), kendi karti degil")
        elif m1 > ESKI_MSE_UST:
            sorun.append(f"eski {k}: kendi MSE {m1:.1f} > {ESKI_MSE_UST}")
        elif not (m2 >= ESKI_KAT * m1 and m2 - m1 >= ESKI_FARK):
            sorun.append(f"eski {k}: ikinci en yakin {k2} {m2:.1f} ayirt etmiyor (>= {ESKI_KAT} x {m1:.1f} ve +{ESKI_FARK} gerekir)")
    return sorun, ayr


CDNH = None   # test: (url) -> (bayt, baslik sozlugu, kucuk harf anahtar); None = gercek CDN (CDN gercekse) ya da baslik taklidi


PIN_SIRA = (None, "zone1.i.etsystatic.com", "zone2.i.etsystatic.com")   # Etsy cok-CDN (DNS yonlendirme; 12 Ara olcum): her ad cozumleme Akamai Image Manager (koken:
#   ETag + Last-Modified) ya da Fastly (turev: ETag'li, Last-Modified'siz, yeniden kodlanmis) verebilir; zone<N> adlarinin hangi CDN'e gittigi SABIT DEGIL
#   (zone2 laptopta Akamai, koşucuda Fastly). Her okuma sirayla farkli adla baglanir (SNI + Host i.etsystatic.com kalir), onbellek cesitlenir; koken kapisi degismez.


def _il_al(url, pin=None):
    """(bayt, kucuk harfli basliklar). pin: baglanti bu ana (SNI + Host asil ad kalir; sertifika asil ada gore dogrulanir)"""
    import urllib.parse as up
    if pin is None:
        import urllib.request
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"}), timeout=60) as r:
            return r.read(), {k.lower(): v for k, v in r.headers.items()}
    import http.client, socket, ssl
    u = up.urlsplit(url)

    class _Pin(http.client.HTTPSConnection):
        def connect(self):
            sock = socket.create_connection((pin, 443), timeout=60)
            self.sock = self._context.wrap_socket(sock, server_hostname=self.host)
    c = _Pin(u.hostname, 443, timeout=60, context=ssl.create_default_context())
    try:
        c.request("GET", u.path + (f"?{u.query}" if u.query else ""), headers={"User-Agent": "Mozilla/5.0", "Host": u.hostname})
        r = c.getresponse(); b = r.read()
        if r.status != 200:
            raise OSError(f"HTTP {r.status}")
        return b, {k.lower(): v for k, v in r.getheaders()}
    finally:
        c.close()


def cdn_h(url, pin=None):
    """gercek CDN: (bayt, baslik). pin: Etsy gorsel ana adi icin baglanti adi (PIN_SIRA); sabitleme basarisizsa normal yol (koken kapisi yine ayirir).
    ETag + Last-Modified = koken yanit, yoksa CDN turevi (Fastly)."""
    import urllib.parse as up
    if pin and up.urlsplit(url).hostname == "i.etsystatic.com":
        try:
            return _il_al(url, pin)
        except Exception:   # noqa: BLE001
            pass
    return _il_al(url, None)


def _cdn_h(u, pin=None):
    if CDNH is not None:
        return CDNH(u, pin)
    if CDN is Y.cdn_indir:
        return cdn_h(u, pin)
    return CDN(u), {"etag": "sahte", "last-modified": "sahte"}   # yalniz test: bayt donduren CDN taklidi (baslik yok) koken sayilir


def kokenmi(h):
    return bool((h or {}).get("etag") and (h or {}).get("last-modified"))


def cdn_bayt(url_al, baslik=False, pin=None):
    """url_al(): o anki url_fullxfull (her denemede yeniden; asenkron islemede ilk okumada bos olabilir). CDN_TEKRAR deneme.
    baslik=True: (bayt, yanit basliklari) doner (kapak kapisi)"""
    son = ""
    for i in range(CDN_TEKRAR):
        if i:
            time.sleep(CDN_BEKLE)
        try:
            u = url_al()
            if not u:
                son = "url_fullxfull bos"; continue
            return _cdn_h(u, pin) if baslik else CDN(u)
        except Exception as e:   # noqa: BLE001
            son = str(e)[:120]
    raise Geri(f"CDN indirilemedi ({son})")


def cdn_dizi(url_al):
    return kucuk(cdn_bayt(url_al))


def url_galeriden(api, lid, iid, ilk=None, alan="url_fullxfull"):
    """ilk deneme verilen url, sonrakiler galeriden yeniden okunur"""
    durum = {"n": 0}

    def al():
        durum["n"] += 1
        if durum["n"] == 1 and ilk:
            return ilk
        return next((x.get(alan) for x in G.galeri(api, lid) if x.get("listing_image_id") == iid), None)
    return al


def kapak_meta(x):
    return {k: x.get(k) for k in KAPAK_META if x.get(k) is not None}


def kapak_esit(a, b):
    """kapak kapisi (Merkez 12 Ara): kimlik + API gorsel ust verisi (zaman damgasi HARIC: KAPAK_DAMGA) + koken tam boy sha + koken kucuk sha
    + koken ETag / Last-Modified, hepsi birebir (tolerans / piksel esigi YOK)"""
    return all(a.get(k) == b.get(k) for k in ("id", "meta", "sha", "kucuk_sha", "basliklar"))


def lm_epoch(m):
    """Last-Modified (RFC 7231 GMT) -> epoch sn; ayristirilamazsa None"""
    try:
        return email.utils.parsedate_to_datetime(m).timestamp()
    except (TypeError, ValueError):
        return None


def kapak_karar(k1, k0, basla):
    """-> (tamam, bilgi). Esitlik kapak_esit. TEK istisna (Merkez 12 Ara, 4570152820): kucuk resim sha'si YALNIZ su hepsi birlikteyse farkli olabilir:
    kimlik + ust veri ayni, TAM BOY koken sha + ETag + Last-Modified ayni, kucuk resmin 'sonra' yaniti koken, ETag'i 'once' ile ayni, Last-Modified'i 'once'tan FARKLI ve yeni
    Last-Modified'i yazim kosusunun BASLANGIC aninden (basla) KESIN once (pay yok: esit ya da sonra = HATA). Etsy goruntu servisi turevi yeniden uretmistir:
    bilgi = kucuk_turev_yenilendi. Baska her fark HATA; tam boy icin gevseme yok."""
    if kapak_esit(k1, k0):
        return True, None
    b0, b1 = k0.get("basliklar") or {}, k1.get("basliklar") or {}
    kc0, kc1 = b0.get("url_570xN"), b1.get("url_570xN")
    if basla is None or not kc0 or not kc1 or k1.get("kucuk_sha") == k0.get("kucuk_sha"):
        return False, None
    if not kapak_esit(dict(k1, kucuk_sha=k0.get("kucuk_sha"), basliklar=dict(b1, url_570xN=kc0)), k0):
        return False, None
    lm = lm_epoch(kc1[1])
    if kc1[0] != kc0[0] or kc1[1] == kc0[1] or lm is None or not lm < basla:
        return False, None
    return True, dict(kucuk_turev_yenilendi=dict(etag=kc1[0], once_lm=kc0[1], sonra_lm=kc1[1], once_sha=k0.get("kucuk_sha"), sonra_sha=k1.get("kucuk_sha"), basla=basla))


def kapak_basliklar(x):
    """kayittan koken ETag / Last-Modified: 'basliklar' ya da (eski kayit) iz'deki ilk koken okuma; yoksa None"""
    if x.get("basliklar") is not None:
        return x["basliklar"]
    iz = [e for e in (x.get("iz") or []) if e.get("koken") and e.get("etag") and e.get("son_degisim")]
    if not iz:
        return None
    return {e["alan"]: [e["etag"], e["son_degisim"]] for e in reversed(iz)}


def kapak_imza(api, lid, x):
    """kapak (rank 1): kimlik + API gorsel ust verisi + tam boy ve kucuk resim (url_570xN) sha256, YALNIZ koken yanitlardan (ETag + Last-Modified;
    Merkez 12 Ara: basliksiz yanit CDN turevidir, karsilastirmaya girmez). Koken yanit gelmezse en cok KAPAK_EK_OKUMA ek okuma
    (KAPAK_BEKLE sn arayla, galeriden taze url, her okuma PIN_SIRA'daki sonraki baglanti adiyla); yine yoksa Geri (-> HATA). Okuma kaydi 'iz' (karsilastirmaya girmez)."""
    iid = x.get("listing_image_id")
    meta = kapak_meta(x)
    if not meta.get("full_width"):   # ust veri bossa (kapi sessizce zayiflar) HATA
        raise Geri(f"kapak: API gorsel ust verisi bos ({sorted(meta)}); en az full_width gerekir")
    damga = {k: x.get(k) for k in KAPAK_DAMGA if x.get(k) is not None}
    sha, iz, bas = {"url_fullxfull": None, "url_570xN": None}, [], {}
    for t in range(1 + KAPAK_EK_OKUMA):
        if not [a for a, v in sha.items() if v is None]:
            break
        if t:
            time.sleep(KAPAK_BEKLE)
        for alan in [a for a, v in sha.items() if v is None]:
            b, h = cdn_bayt(url_galeriden(api, lid, iid, x.get(alan) if t == 0 else None, alan), baslik=True, pin=PIN_SIRA[t % len(PIN_SIRA)])
            koken = kokenmi(h)
            iz.append(dict(alan=alan, okuma=t, koken=koken, sha12=sha256_b(b)[:12], etag=h.get("etag"), son_degisim=h.get("last-modified")))
            if koken:
                sha[alan] = sha256_b(b)
                bas[alan] = [h.get("etag"), h.get("last-modified")]
    eksik = [a for a, v in sha.items() if v is None]
    if eksik:
        raise Geri(f"kapak: koken (ETag + Last-Modified) yanit gelmedi ({eksik}; {1 + KAPAK_EK_OKUMA} okuma, hepsi CDN turevi)")
    return dict(id=iid, meta=meta, sha=sha["url_fullxfull"], kucuk_sha=sha["url_570xN"], basliklar=bas, damga=damga, iz=iz)


def kapak_once(api, lid, x, cift=""):
    """yazimdan once kapak imzasi. On kayit klasoru yoksa (eski yol) o anki okuma. Varsa (Merkez 12 Ara (b)): salt okuma on kosusunun
    KAPAK_ON/<ilan>.json kaydi (koken imza, damgali, en cok ON_OMUR) KULLANILIR; yazimdan hemen once kimlik + API ust verisi kayitla ayni ve
    tam boy / kucuk resmin tek okumasi koken yanitsa ETag + Last-Modified + sha kayitla ayni olmali; turev yanit karsilastirilmaz. Kayit yok / eski /
    eksik / uyusmuyorsa Geri (-> yazim yok)."""
    d = ON_KAYIT["dir"]
    if d is None:
        return kapak_imza(api, lid, x)
    yol = Path(d) / f"{lid}.json"
    if not yol.is_file():
        raise Geri(f"kapak on kaydi yok ({yol.name}); once salt okuma on kosusu (yazim yok)")
    r = json.loads(yol.read_text(encoding="utf-8"))
    k, ts = r.get("once") or {}, r.get("ts")
    if not isinstance(ts, (int, float)) or not 0 <= time.time() - ts <= ON_OMUR:
        raise Geri(f"kapak on kaydi eski ya da damgasiz (en cok {ON_OMUR // 3600} saat; ts {ts}); yazim yok")
    if r.get("plan_damga") != ON_KAYIT["plan_damga"] or r.get("cift") != cift:
        raise Geri(f"kapak on kaydi baska plan / cift icin (kayit {r.get('plan_damga')} {r.get('cift')}; bu kosu {ON_KAYIT['plan_damga']} {cift}); yazim yok")
    if not (k.get("id") and k.get("sha") and k.get("kucuk_sha") and k.get("basliklar")):
        raise Geri("kapak on kaydi eksik (kimlik / sha / kucuk sha / ETag + Last-Modified); yazim yok")
    iid = x.get("listing_image_id")
    if iid != k["id"] or kapak_meta(x) != k.get("meta"):
        raise Geri(f"kapak on kaydindan farkli (kimlik {iid} / {k['id']}, ust veri {kapak_meta(x)} / {k.get('meta')}); yazim yok")
    hz = []
    for alan, anahtar in (("url_fullxfull", "sha"), ("url_570xN", "kucuk_sha")):
        b, h = cdn_bayt(url_galeriden(api, lid, iid, x.get(alan), alan), baslik=True)
        koken = kokenmi(h)
        if koken and ([h.get("etag"), h.get("last-modified")] != k["basliklar"].get(alan) or sha256_b(b) != k[anahtar]):
            raise Geri(f"kapak {alan}: koken yanit on kaydindan farkli (ETag / Last-Modified / sha); yazim yok")
        hz.append(dict(alan=alan, koken=koken, etag=h.get("etag"), son_degisim=h.get("last-modified")))
    return dict(k, on_kayit_ts=ts, hizli=hz)


def kapak_taze(api, lid):
    """bagimsiz kapak okumasi: galeri yeniden okunur (rank 1)"""
    x = next((y for y in G.galeri(api, lid) if y.get("rank") == 1), None)
    if x is None:
        raise Geri("kapak (rank 1) galeride yok")
    return kapak_imza(api, lid, x)


# ---------------------------------------------------------------- canli okuma ve imzalar
def oku(api, shop, lid):
    L = api.get(f"/listings/{lid}") or {}
    g = Y.stabil_galeri(api, lid)
    return dict(state=L.get("state"), galeri=g, baglar=G.var_img(api, shop, lid),
                video=sorted(int(v.get("video_id") or 0) for v in G.videolar(api, lid)))


def ids(g):
    return [x.get("listing_image_id") for x in g]


def g_imza(g):
    return [(x.get("rank"), x.get("listing_image_id")) for x in g]


def b_imza(b):
    return sorted((int(x.get("property_id") or 0), int(x.get("value_id") or 0), int(x.get("image_id") or 0)) for x in b or [])


def rank_tamam(g):
    return [x.get("rank") for x in g] == list(range(1, len(g) + 1))


def bekle_galeri(api, lid, kosul, carpan=BEKLE_CARPAN):
    """kosul tutana kadar galeri okunur (OKUMA_TEKRAR x carpan; bekleme G.OKUMA_BEKLE, kararli varsayilani tanimda sabit oldugu icin acik)"""
    return G.kararli(lambda: G.galeri(api, lid), kosul, tekrar=G.OKUMA_TEKRAR * carpan, bekle=G.OKUMA_BEKLE)


def renk_adlari(yedek):
    return {int(x["value_id"]): x.get("value") for x in yedek.get("baglar") or []}


def eski_durum_sorun(c, yedek):
    """beklenen eski durum: state active, 11 gorsel rank 1..11, kimlikler = 29 Kas yedegi, baglar = yedek (5, property 200,
    renk -> RENK_RANK gorseli)."""
    s = []
    if c["state"] != "active":
        s.append(f"state {c['state']} (active degil)")
    g = c["galeri"]
    if len(g) != N or not rank_tamam(g):
        return s + [f"galeri {len(g)} gorsel / rank {[x.get('rank') for x in g]} ({N} ve 1..{N} beklenir)"]
    y = sorted(yedek.get("gorseller") or [], key=lambda x: x.get("rank") or 0)
    if g_imza(g) != [(x.get("rank"), x.get("listing_image_id")) for x in y]:
        fark = [r for (r, i), (_, j) in zip(g_imza(g), [(x.get("rank"), x.get("listing_image_id")) for x in y]) if i != j]
        s.append(f"canli galeri beklenen eski durumdan (yedek_damga) farkli (rank {fark or 'sayi'}); eski kartlarda degil, dokunulmaz")
    if b_imza(c["baglar"]) != b_imza(yedek.get("baglar")):
        s.append("renk baglari beklenen eski durumdan (yedek_damga) farkli")
    ad, rid = renk_adlari(yedek), {x.get("rank"): x.get("listing_image_id") for x in g}
    if len(c["baglar"]) != len(RENK_RANK) or any(int(x.get("property_id") or 0) != RENK_PID for x in c["baglar"]):
        s.append(f"renk bagi {len(c['baglar'])} kayit / property 200 disi (5 beklenir)")
    for x in c["baglar"]:
        n = ad.get(int(x.get("value_id") or 0))
        if n not in RENK_RANK or x.get("image_id") != rid.get(RENK_RANK[n]):
            s.append(f"bag {n or x.get('value_id')} rank {RENK_RANK.get(n)} gorseline degil")
    return s


def kayit_galeri(g):
    return [[x.get("rank"), x.get("listing_image_id"), Y.alt_norm(x.get("alt_text"))] for x in g]


def bitti_kaydi(lid, cift, c, plan_damga, kosu, dosyalar):
    """PASS sonrasi canli durum + yuklenen dosyalarin sha256'si (sabit yer: Drive API/BITTI/<ilan>.json; sonraki kosularin ZATEN kaniti)"""
    return dict(ilan=lid, cift=cift, plan_damga=plan_damga, kosu=kosu, dosyalar=dosyalar, galeri=kayit_galeri(c["galeri"]),
                baglar=[list(x) for x in b_imza(c["baglar"])], video=c["video"], state=c["state"], ts_utc=simdi())


def bitti_sorun(c, b, cift, dosyalar):
    """ZATEN (Merkez KARARLAR_20261204_213 (b): icerige (MSE) dayali otomatik "zaten yeni" YOK): canli, bu kodun ayni ilan icin
    yazdigi PASS kaydiyla (BITTI) BIREBIR (11 kimlik + rank + alt metin, 5 bag, video, state active) VE kayittaki yuklenen dosyalar
    (kart -> drive_yol + sha256) bugunku onayli kaynakla ayni (kart duzeltilip kaynak degistiyse ZATEN degil; inceleme 5 Ara O-1).
    -> sorun (bos = ZATEN)"""
    s = []
    if b.get("cift") != cift:
        s.append(f"BITTI kaydi baska cift ({b.get('cift')})")
    if b.get("dosyalar") != dosyalar:
        s.append("BITTI kaydindaki dosyalar (sha256) bugunku onayli kaynaktan farkli")
    if c["state"] != "active" or b.get("state") != "active":
        s.append(f"state {c['state']}")
    if len(c["galeri"]) != N or not rank_tamam(c["galeri"]) or kayit_galeri(c["galeri"]) != b.get("galeri"):
        s.append("galeri (kimlik / rank / alt metin) BITTI kaydindan farkli")
    if [list(x) for x in b_imza(c["baglar"])] != b.get("baglar") or len(c["baglar"]) != len(RENK_RANK):
        s.append("renk baglari BITTI kaydindan farkli")
    if c["video"] != b.get("video"):
        s.append("video BITTI kaydindan farkli")
    return s


# ---------------------------------------------------------------- istek tahmini
def istek_tahmini(k=7):
    """Kod yollarindan sayim, k = degisen kart (O = G.OKUMA_TEKRAR, P = O x BEKLE_CARPAN, C = CDN_TEKRAR). Yazim istekleri en kotu 3
    gonderim (etsy_common 5xx tekrari); yukleme (yukle_guvenli) 2 deneme x (2 gonderim + O okuma). GET 5xx / 429 kisa tekrarlari dahil
    degil (eski78 sozlesmesi; sert taban 10 her istekten once durdurur). calistir okumasi (oku) ilan basi kapisindan ONCE yapilir ve
    okuma sonrasi kapi yaz_ilan'in kalanini sayar; tahmin yine de ikisini de icerir (pay)."""
    O, P, C = G.OKUMA_TEKRAR, G.OKUMA_TEKRAR * BEKLE_CARPAN, CDN_TEKRAR
    okuma = 1 + O + 1 + 1                                     # oku(): ilan, stabil galeri, baglar, video
    on = okuma + okuma + k * (C - 1)                          # calistir okumasi + canli = plan okumasi + CDN yedegi url yenileme
    yukle = k * 2 * (2 + O) + P + O                           # yuklemeler + kume bekleme + stabil
    icerik = k * (C - 1)                                      # CDN url yenileme okumalari
    bag = 3 + O
    sil = O + k * (3 + 1) + P                                 # silme oncesi stabil, silme (+ hata sonrasi okuma), kume bekleme
    sira = O + SIRA_GECIS * (N * 3 + P)
    son_bag = 1 + 3 + O
    son = okuma
    kapak = 2 * 2 * (1 + KAPAK_EK_OKUMA) * C                  # kapak_imza (once + sonra) x (tam boy + kucuk) x (1 + ek okuma) x (taze url + CDN_TEKRAR)
    basari = on + yukle + icerik + bag + sil + sira + son_bag + son + kapak
    geri = 1 + k * 3 + P + 1 + 3 + O + k * 3 + O + SIRA_GECIS * (N * 3 + P) + 1 + 3 + O + okuma
    ileri = O + O + SIRA_GECIS * (N * 3 + P) + 1 + 3 + O + okuma
    return dict(kuru=okuma + k * C, kapak=kapak, yaz_en_az=on + k + 2 + k + 1 + 1 + O + k + 2 + 1 + 1 + okuma,
                yaz_en_kotu=basari + max(geri, ileri), geri=max(geri, ileri), okuma_tekrar=O)


# ---------------------------------------------------------------- Drive kaydi
def drive_kayit(uzak, yerel_dir, ad):
    """ilan kaydini hemen Drive'a (kosu yarida olse de ONCE / ARA / SONRA kalir). Hata yazimi durdurmaz (sonda tum cikti kopyalanir).
    Icerik: kimlik, rank, url, alt metin, CDN yedegi (sir yok); is akisi sonundaki sir_koru taramasi tum ciktiyi tarar."""
    if not uzak:
        return True
    try:
        p = subprocess.run(["rclone", "copy", str(yerel_dir), f"{uzak}/ilanlar/{ad}", "-q"], capture_output=True, text=True, timeout=120)
        if p.returncode != 0:
            log(f"    UYARI: Drive kaydi yazilamadi ({ad}): {p.stderr.strip()[:120]}")
        return p.returncode == 0
    except Exception as e:   # noqa: BLE001
        log(f"    UYARI: Drive kaydi yazilamadi ({ad}): {str(e)[:120]}")
        return False


def yaz_json(yol, x):
    Path(yol).write_text(json.dumps(x, indent=1, ensure_ascii=False), encoding="utf-8")


# ---------------------------------------------------------------- yazim
def hedef_kur(gd, yuklenen):
    """-> (hedef kimlik listesi rank 1..11, hedef alt metinler, hedef baglar)"""
    once = {r: (i, a) for r, i, a in gd["once"]}
    rk = {KART_RANK[k]: yid for k, yid in yuklenen.items()}
    hid = [rk.get(r, once[r][0]) for r in range(1, N + 1)]
    halt = [Y.alt_norm(once[r][1]) for r in range(1, N + 1)]   # yeni kartin alt metni = degisen eski gorselinki
    if gd.get("halt") is not None:   # duzen 9: plandaki alt metin hedefi (kapak dahil)
        halt = list(gd["halt"])
    rid = dict(zip(range(1, N + 1), hid))
    hb = [dict(property_id=p, value_id=v, image_id=rid[RENK_RANK[ad]]) for p, v, _, ad in gd["baglar"]]
    return hid, halt, hb


def bag_yaz(api, shop, lid, hb):
    api.post_json(f"/shops/{shop}/listings/{lid}/variation-images", {"variation_images": hb})
    return G.kararli(lambda: G.var_img(api, shop, lid), lambda v: b_imza(v) == b_imza(hb), bekle=G.OKUMA_BEKLE)


def sira_post(api, shop, lid, iid, r, alt):
    path = f"/shops/{shop}/listings/{lid}/images"
    metin_yasak_kapisi("POST", path, {"alt_text": alt})   # alt metin files= icinde gider; post_file yalniz data'yi tarar (KALITE 5)
    api.post_file(path, files=Y.sira_govde(iid, r, alt))


def sira_kur(api, shop, lid, hid, halt):
    """hedef sira oturmamissa rank 2..11 yeniden yazilir (en fazla SIRA_GECIS); rank 1 (kapak) yalniz kimligi dogru ama rank degeri
    1 degilse yazilir. -> sorun (bos = oturdu)"""
    def sorun(g):
        s = []
        if not rank_tamam(g) or ids(g) != hid:
            s.append(f"sira {g_imza(g)} hedef {hid}")
        if [Y.alt_norm(x.get("alt_text")) for x in g] != halt:
            s.append("alt metinler hedeften farkli")
        return s
    g = Y.stabil_galeri(api, lid)   # tek kararli okuma: oturmamissa beklemeden yazilir (7 kartli ilanda W03 her zaman tasinir)
    if not sorun(g):
        return []
    if not g or g[0].get("listing_image_id") != hid[0]:
        return [f"kapak rank 1'de degil ({g[0].get('listing_image_id') if g else None} != {hid[0]}); kapaga yazim yok"]
    for gecis in range(1, SIRA_GECIS + 1):
        if g and (g[0].get("rank") != 1 or Y.alt_norm(g[0].get("alt_text")) != halt[0]):   # duzen 9: kapak alt metni hedefe
            sira_post(api, shop, lid, hid[0], 1, halt[0])
        for r in range(2, N + 1):
            sira_post(api, shop, lid, hid[r - 1], r, halt[r - 1])
        g = bekle_galeri(api, lid, lambda g: not sorun(g))
        if not sorun(g):
            log(f"    sira {gecis}. geciste oturdu")
            return []
        log(f"    sira gecis {gecis} oturmadi: {sorun(g)[:1]}")
    return sorun(g)


def ileri_tamamla(api, shop, lid, gd, hedef, ilan_dir):
    """Eski kartlardan biri galeride yokken (silme basladi) hata (inceleme 2. tur O-A, ek inceleme O-2): eski kartlari yeniden
    baglamak (olculmedi) ve rank yazmak baglari silebilir; geri DONULMEZ. Yeni kartlar icerikce dogrulandi. Sira: (1) yeni kartlar
    galerideyse baglar hedefe (dogrulanir); (2) baglar hedefse kalan degisen eski kartlar (bagsiz) silinir (ok404 + geri okuma);
    (3) galeri hedef kumesindeyse sira hedefe, baglar yeniden; (4) son okuma: kimlik, rank, alt, bag, video, state. Sonuc her durumda
    DUR (elle bakilir). -> sorun listesi (bos = ilan hedef durumda)"""
    hid, halt, hb = hedef
    once = {r: i for r, i, _ in gd["once"]}
    degisen = [once[KART_RANK[k]] for k in gd["kartlar"]]
    sorun = []

    def dene(adim, f):
        try:
            f(); return True
        except Exception as e:   # noqa: BLE001
            sorun.append(f"ileri {adim}: {str(e)[:160]}")
        except SystemExit as e:
            sorun.append(f"ileri {adim}: {str(e.code)[:160]}")
        return False

    def bag_hedef():
        v = []
        if dene("bag okuma", lambda: v.extend(G.var_img(api, shop, lid))) and b_imza(v) == b_imza(hb):
            return True
        v = []
        return dene("baglar hedefe", lambda: v.extend(bag_yaz(api, shop, lid, hb))) and b_imza(v) == b_imza(hb)
    g = []
    if not dene("galeri okuma", lambda: g.extend(Y.stabil_galeri(api, lid))):
        pass
    elif not {x["image_id"] for x in hb} <= set(ids(g)):
        sorun.append("yeni kartlar galeride degil; baglar hedefe yazilamaz")
    elif bag_hedef():
        for i in [i for i in degisen if i in ids(g)]:   # bagsiz (baglar hedefte dogrulandi) kalan eski kartlar
            dene(f"eski {i} silinir", lambda i=i: api.delete(f"/shops/{shop}/listings/{lid}/images/{i}", ok404=True))
        g2 = []
        dene("galeri okuma (silme sonrasi)", lambda: g2.extend(bekle_galeri(api, lid, lambda g: set(ids(g)) == set(hid))))
        if set(ids(g2)) == set(hid):
            dene("sira hedefe", lambda: sorun.extend(sira_kur(api, shop, lid, hid, halt)))
            bag_hedef()
    c = {}
    dene("son okuma", lambda: c.update(oku(api, shop, lid)))
    if c:
        if ids(c["galeri"]) != hid or not rank_tamam(c["galeri"]):
            sorun.append(f"ileri: galeri hedef degil ({g_imza(c['galeri'])})")
        if [Y.alt_norm(x.get("alt_text")) for x in c["galeri"]] != halt:
            sorun.append("ileri: alt metinler hedef degil")
        if b_imza(c["baglar"]) != b_imza(hb):
            sorun.append("ileri: baglar hedef degil")
        if c["video"] != gd["video"] or c["state"] != "active":
            sorun.append(f"ileri: video / state ({c['video']}, {c['state']})")
    yaz_json(ilan_dir / "GERI.json", dict(not_="eski kart silinmis: geri donulmedi, ileri tamamlama " + ("TAMAM (hedef durum)" if not sorun
                                                                                                        else "EKSIK"), sorun=sorun, ts_utc=simdi(),
                                          galeri=[[x.get("rank"), x.get("listing_image_id"), Y.alt_norm(x.get("alt_text"))]
                                                  for x in c.get("galeri", [])], baglar=b_imza(c.get("baglar"))))
    return sorun


def geri_al(api, shop, lid, gd, yuklenen, hedef, ilan_dir):
    """ONCE durumuna dondur (sira: eski kartlar galeride -> baglar ONCE -> ANCAK SONRA yeni kartlar silinir). -> sorun (bos = ONCE)"""
    once = {r: (i, a) for r, i, a in gd["once"]}
    oid = [once[r][0] for r in range(1, N + 1)]
    oalt = [Y.alt_norm(once[r][1]) for r in range(1, N + 1)]
    ob = [dict(property_id=p, value_id=v, image_id=i) for p, v, i, _ in gd["baglar"]]
    degisen = [once[KART_RANK[k]][0] for k in gd["kartlar"]]
    yeni = list(yuklenen.values())
    sorun = []

    def dene(adim, f):
        try:
            f(); return True
        except Exception as e:   # noqa: BLE001
            sorun.append(f"geri alma {adim}: {str(e)[:160]}")
        except SystemExit as e:
            sorun.append(f"geri alma {adim}: {str(e.code)[:160]}")
        return False

    def kayit(c, not_):
        yaz_json(ilan_dir / "GERI.json", dict(not_=not_, sorun=sorun, ts_utc=simdi(),
                                              galeri=[[x.get("rank"), x.get("listing_image_id"), Y.alt_norm(x.get("alt_text"))]
                                                      for x in (c or {}).get("galeri", [])], baglar=b_imza((c or {}).get("baglar"))))
    # (a) degisen rank'larin ONCE kimlikleri galeride mi (cagiran galeriden dogruladi; yeniden baglama YOK: olculmedi, ileri_tamamla)
    g2 = []
    dene("eski kartlar okuma", lambda: g2.extend(bekle_galeri(api, lid, lambda g: set(degisen) <= set(ids(g)))))
    if not set(degisen) <= set(ids(g2)):
        sorun.append(f"eski kartlar galeride degil ({sorted(set(degisen) - set(ids(g2)))}); yeni kartlar SILINMEDI")
        bag_ok = False
        if hedef and set(yeni) <= set(ids(g2)):   # ileri: her renk yeni (icerigi dogrulanmis) kartina bagli kalsin
            bag_ok = dene("ileri: baglar yeni kartlara", lambda: bag_yaz(api, shop, lid, hedef[2]))
        c = {}
        dene("son okuma", lambda: c.update(oku(api, shop, lid)))
        bag_ok = bag_ok and bool(c) and b_imza(c["baglar"]) == b_imza(hedef[2])
        kayit(c, "geri alma imkansiz: yeni kartlar korundu; baglar yeni kartlara " + ("YAZILDI" if bag_ok else "YAZILAMADI") + "; elle bakilmali")
        return sorun
    # (b) baglar ONCE (farkliysa) + dogrulama; tutmazsa yeni kartlar silinmez
    v = []
    dene("bag okuma", lambda: v.extend(G.var_img(api, shop, lid)))
    if b_imza(v) != b_imza(ob):
        v = []
        dene("baglar ONCE'ye", lambda: v.extend(bag_yaz(api, shop, lid, ob)))
        if b_imza(v) != b_imza(ob):
            sorun.append("baglar ONCE'ye donmedi; yeni kartlar SILINMEDI")
            if hedef:   # en azindan her renk bir gorsele bagli kalsin (yeni kartlar icerikce dogrulandi)
                dene("baglar yeni kartlara", lambda: bag_yaz(api, shop, lid, hedef[2]))
            c = {}
            dene("son okuma", lambda: c.update(oku(api, shop, lid)))
            kayit(c, "baglar ONCE'ye donmedi; elle bakilmali")
            return sorun
    # (c) yeni kartlar silinir (yalniz bu kosunun kimlikleri)
    for i in yeni:
        dene(f"yeni {i} silinir", lambda i=i: api.delete(f"/shops/{shop}/listings/{lid}/images/{i}", ok404=True))
    # (d) sira ONCE'ye + baglar (rank yazimi baglari silebilir)
    dene("sira ONCE'ye", lambda: sorun.extend(sira_kur(api, shop, lid, oid, oalt)))
    v = []
    dene("bag okuma (son)", lambda: v.extend(G.var_img(api, shop, lid)))
    if b_imza(v) != b_imza(ob):
        dene("baglar ONCE'ye (son)", lambda: bag_yaz(api, shop, lid, ob))
    # (e) ONCE ile birebir dogrulama
    c = {}
    if dene("dogrulama okumasi", lambda: c.update(oku(api, shop, lid))):
        if ids(c["galeri"]) != oid or not rank_tamam(c["galeri"]):
            sorun.append(f"geri alma sonrasi galeri ONCE degil ({g_imza(c['galeri'])})")
        if [Y.alt_norm(x.get("alt_text")) for x in c["galeri"]] != oalt:
            sorun.append("geri alma sonrasi alt metinler ONCE degil")
        if b_imza(c["baglar"]) != b_imza(ob):
            sorun.append("geri alma sonrasi baglar ONCE degil")
        if c["video"] != gd["video"]:
            sorun.append("geri alma sonrasi video farkli")
        if c["state"] != "active":
            sorun.append(f"geri alma sonrasi state {c['state']}")
    kayit(c, "geri alma " + ("TAMAM" if not sorun else "TUTMADI"))
    return sorun


def yaz_ilan(api, shop, lid, gd, dosya_dir, ilan_dir, uzak, plan_damga="", kosu=""):
    """-> dict(sonuc PASS | HATA | DUR | KALAN, sorun, yeni, yazildi[, dur]). Kesinti (SIGINT / SIGTERM / KeyboardInterrupt, geri alma /
    ileri tamamlama sirasinda da): yazim yapilmissa YARIM kaydi (ilan dizini + <out>/YARIM/<ilan>.json; sonraki kosular bu ilani HATA
    sayar, elle bakilip silinir), sonra Kesinti yeniden atilir (kosu durur)."""
    iz = dict(yazildi=False, yuklenen={}, adim="baslamadi")
    try:
        return _yaz_ilan(api, shop, lid, gd, dosya_dir, ilan_dir, uzak, plan_damga, kosu, iz)
    except (KeyboardInterrupt, Kesinti) as e:
        if iz["yazildi"] or iz["yuklenen"]:
            k = dict(ilan=lid, cift=gd["cift"], durum="YARIM", neden=f"kesinti ({str(e) or type(e).__name__}); son adim: {iz['adim']}",
                     yuklenen=iz["yuklenen"], plan_damga=plan_damga, kosu=kosu, ts_utc=simdi(),
                     not_="ilan yarim kalmis olabilir; ONCE.json / ARA.json'a gore elle bakilmali; bakildiktan sonra bu kayit elle silinir")
            try:   # kayit yazilamasa da Kesinti surer (kosu durur; inceleme 5 Ara supheli OSError)
                yd = ilan_dir.parent.parent / "YARIM"; yd.mkdir(exist_ok=True)
                yaz_json(yd / f"{lid}.json", k)
                yaz_json(ilan_dir / "YARIM.json", k)
            except Exception as e2:   # noqa: BLE001
                log(f"    UYARI: YARIM kaydi yazilamadi ({lid}): {str(e2)[:120]}")
        k2 = Kesinti(str(e) or type(e).__name__); k2.yazildi = bool(iz["yazildi"] or iz["yuklenen"])
        raise k2 from e


def _yaz_ilan(api, shop, lid, gd, dosya_dir, ilan_dir, uzak, plan_damga, kosu, iz):
    ad = f"{lid}_{gd['cift']}"
    kartlar = gd["kartlar"]
    yuklenen, yazildi, hedef = iz["yuklenen"], False, None
    ara = lambda adim: (iz.update(adim=adim), yaz_json(ilan_dir / "ARA.json", dict(adim=adim, yuklenen=yuklenen, ts_utc=simdi())),   # noqa: E731
                        drive_kayit(uzak, ilan_dir, ad))
    try:
        # 1. canli = plan (ilan basina, yazimdan hemen once) + ONCE kaydi + eski kartlarin CDN yedegi
        c = oku(api, shop, lid)
        if [[x.get("rank"), x.get("listing_image_id"), Y.alt_norm(x.get("alt_text"))] for x in c["galeri"]] != gd["once"] \
                or b_imza(c["baglar"]) != b_imza([dict(property_id=p, value_id=v, image_id=i) for p, v, i, _ in gd["baglar"]]) \
                or c["video"] != gd["video"] or c["state"] != "active":
            return dict(sonuc="HATA", sorun=["canli durum kuru plandan farkli (canli != plan); yazim yok"], yeni={}, yazildi=False)
        yaz_json(ilan_dir / "ONCE.json", dict(gd, ts_utc=simdi()))
        once_ids = [i for _, i, _ in gd["once"]]
        alt0 = {r: a for r, _, a in gd["once"]}
        k0 = kapak_once(api, lid, c["galeri"][0], gd["cift"])   # ORTA-4: kapak kimligi + gorunum / kucuk resim sha (yazimdan once)
        iz["kapak"] = dict(once=k0)
        yd = ilan_dir / "YEDEK_CDN"; yd.mkdir(exist_ok=True)
        rid = {x.get("rank"): x for x in c["galeri"]}
        eski, eski_b = {}, {}
        for k in kartlar:
            x = rid[KART_RANK[k]]
            b = cdn_bayt(url_galeriden(api, lid, x["listing_image_id"], x.get("url_fullxfull")))
            (yd / f"r{x['rank']:02d}_{x['listing_image_id']}.jpg").write_bytes(b)
            eski[k], eski_b[k] = kucuk(b), b
        # ESKI ICERIK kapisi (ORTA-1), yazimdan hemen once: silinecek her eski gorsel en yakin kendi kartina, acik payla
        yerel = {k: kucuk((Path(dosya_dir) / gd["dosyalar"][k]["drive_yol"]).read_bytes()) for k in kartlar}
        es_s, es_a = eski_eslesme(eski, yerel)
        if DUZEN["ad"] == 9 and "W06_GENEL" in kartlar:
            es_s += eski_bant_sorun(eski_b["W06_GENEL"], (Path(dosya_dir) / gd["dosyalar"]["W06_GENEL"]["drive_yol"]).read_bytes(), es_a)
        yaz_json(ilan_dir / "ESKI_ESLESME.json", dict(sorun=es_s, olcum=es_a, ts_utc=simdi()))
        if es_s:
            drive_kayit(uzak, ilan_dir, ad)
            return dict(sonuc="HATA", sorun=["eski icerik dogrulanmadi (yazim yok, kosu DUR): " + "; ".join(es_s)[:300]], yeni={},
                        yazildi=False, dur=True)
        if not drive_kayit(uzak, ilan_dir, ad):   # inceleme 2. tur D3: yedek Drive'da degilse yazim yok
            return dict(sonuc="HATA", sorun=["ONCE kaydi / CDN yedegi Drive'a yazilamadi; yazim yok"], yeni={}, yazildi=False)
        # 2. yukleme (sona). Once tum dosyalar plana karsi (hicbir yukleme baslamadan; 5 Ara test: 4. kart farkliyken 3 kart yuklenip
        # geri aliniyordu); dongudeki kontrol okuma ile yukleme arasindaki degisime karsi kalir.
        for k in kartlar:
            if sha256_b((Path(dosya_dir) / gd["dosyalar"][k]["drive_yol"]).read_bytes()) != gd["dosyalar"][k]["sha256"]:
                return dict(sonuc="HATA", sorun=[f"{k}: yerel dosya sha256 plandan farkli (yazim yok, ilan degismedi; kosu DUR)"], yeni={},
                            yazildi=False, dur=True)
        bilinen = set(once_ids)
        for k in kartlar:
            yol = Path(dosya_dir) / gd["dosyalar"][k]["drive_yol"]
            if sha256_b(yol.read_bytes()) != gd["dosyalar"][k]["sha256"]:
                raise Geri(f"{k}: yerel dosya sha256 plandan farkli")
            yazildi = True; iz.update(yazildi=True, adim=f"yukle {k}")
            alt_y = gd["halt"][KART_RANK[k] - 1] if gd.get("halt") is not None else alt0[KART_RANK[k]]
            yid, _ = Y.yukle_guvenli(api, shop, lid, yol, yol.name, alt_y, bilinen, rank=N + len(yuklenen) + 1)
            yuklenen[k] = yid; bilinen.add(yid); ara(f"yukle {k}")
            log(f"    yuklendi {k} -> {yid}")
        bekle_galeri(api, lid, lambda g: set(ids(g)) == bilinen)
        g = Y.stabil_galeri(api, lid)
        if set(ids(g)) != bilinen or len(g) != N + len(kartlar):
            raise Geri(f"yukleme sonrasi galeri {len(g)} gorsel, kimlik kumesi beklenen degil")
        if ids(g)[:N] != once_ids:
            raise Geri("yukleme sonrasi ilk 11 gorsel ONCE sirasinda degil")
        # 3. icerik dogrulama
        url = {x.get("listing_image_id"): x.get("url_fullxfull") for x in g}
        cb = {yid: cdn_bayt(url_galeriden(api, lid, yid, url.get(yid))) for yid in yuklenen.values()}
        s, ayr = eslesme({yid: kucuk(b) for yid, b in cb.items()}, yerel, {yid: k for k, yid in yuklenen.items()})
        if DUZEN["ad"] == 9 and "W06_GENEL" in yuklenen:   # tek kartli ilanda ikinci en yakin yok: W06 bandi ek kapisi
            bs, ba = bant_kapisi(cb[yuklenen["W06_GENEL"]], (Path(dosya_dir) / gd["dosyalar"]["W06_GENEL"]["drive_yol"]).read_bytes(),
                                 eski_b["W06_GENEL"])
            ayr["W06_bant"] = ba
            s += bs
        yaz_json(ilan_dir / "ESLESME.json", ayr)
        if s:
            raise Geri("icerik: " + "; ".join(s)[:300])
        # 4. renk baglari yeni kimliklere
        hedef = hid, halt, hb = hedef_kur(gd, yuklenen)
        v = bag_yaz(api, shop, lid, hb)
        if b_imza(v) != b_imza(hb):
            raise Geri(f"renk bagi geri okumasi hedef degil ({len(v)} kayit)")
        ara("bag")
        # 5. silmeden once yeniden okuma (esezamanli degisiklik), sonra eski kartlar silinir
        g = Y.stabil_galeri(api, lid)
        if set(ids(g)) != bilinen or ids(g)[:N] != once_ids:
            raise Geri("silme oncesi galeri degismis (ONCE + yeniler degil); silme yok")
        for k in kartlar:   # baglar 4'te hedefle birebir dogrulandi: silinen eski kart bagli degil
            oid = once_ids[KART_RANK[k] - 1]
            try:
                api.delete(f"/shops/{shop}/listings/{lid}/images/{oid}", ok404=True)   # 5xx tekrari islenmis silmede 404
            except SystemExit as e:
                if str(e.code).startswith("DUR: kota"):
                    raise
                if oid in ids(G.galeri(api, lid)):   # silme olmadi: ret
                    raise Geri(f"silme reddi {k} ({oid}): {str(e.code)[:120]}")
                log(f"    silme {oid} hata dondu ama gorsel galeride yok: silinmis sayildi")
            ara(f"sil {k}")
        g = bekle_galeri(api, lid, lambda g: set(ids(g)) == set(hid) and rank_tamam(g))
        if set(ids(g)) != set(hid) or len(g) != N:
            raise Geri(f"silme sonrasi galeri {len(g)} gorsel, hedef kimlik kumesi degil")
        # 6. sira, sonra baglar yeniden
        s = sira_kur(api, shop, lid, hid, halt)
        if s:
            raise Geri("sira: " + "; ".join(s)[:300])
        v = G.var_img(api, shop, lid)
        if b_imza(v) != b_imza(hb):
            log("    sira sonrasi baglar hedef degil; yeniden yaziliyor")
            v = bag_yaz(api, shop, lid, hb)
            if b_imza(v) != b_imza(hb):
                raise Geri("son renk bagi yazimi tutmadi")
        # 7. son dogrulama
        c = oku(api, shop, lid)
        s = []
        if ids(c["galeri"]) != hid or not rank_tamam(c["galeri"]):
            s.append(f"son okuma sira {g_imza(c['galeri'])} != hedef {hid}")
        if [Y.alt_norm(x.get("alt_text")) for x in c["galeri"]] != halt:
            s.append("son okuma alt metinler hedeften farkli")
        if b_imza(c["baglar"]) != b_imza(hb):
            s.append("son okuma baglar hedef degil")
        if c["video"] != gd["video"]:
            s.append(f"son okuma video {c['video']} != ONCE {gd['video']}")
        if c["state"] != "active":
            s.append(f"son okuma state {c['state']}")
        if s:
            raise Geri("; ".join(s)[:300])
        try:   # ORTA-4: kapak yazimdan sonra ayni (kimlik, gorunum, kucuk resim)
            k1 = kapak_imza(api, lid, c["galeri"][0])
        except (Geri, SystemExit) as e:   # inceleme D1 (+ 3. tur D1: SystemExit, or. Etsy GET DUR): ilan hedef durumda (son dogrulama gecti); geri alma / ileri yok, BITTI yok, kosu DUR
            iz["kapak"]["sonra"] = None
            em = str(getattr(e, "code", None) or e)
            try:   # #138 inceleme DUSUK-2: kayit hatasi bu dali (ilan hedefte, geri alma yok) dis yakalamaya dusurmez
                yaz_json(ilan_dir / "KAPAK.json", dict(iz["kapak"], hata=em[:200], ts_utc=simdi()))
                drive_kayit(uzak, ilan_dir, ad)   # 3. tur D3: kapak okunamadi kaydi
            except Exception as e3:   # noqa: BLE001
                log(f"    UYARI: KAPAK kaydi yazilamadi ({lid}): {str(e3)[:120]}")
            return dict(sonuc="HATA", sorun=[f"kapak okunamadi, ilan hedef durumda ({em[:120]}); BITTI yok, elle bakilmali"],
                        yeni=yuklenen, yazildi=True, kapak_dur=True, kapak=iz["kapak"])
        iz["kapak"]["sonra"] = k1
        kok, kbilgi = kapak_karar(k1, k0, BASLA["ts"])
        iz["kapak"]["basla"] = BASLA["ts"]
        if kbilgi:
            iz["kapak"]["bilgi"] = kbilgi
        yaz_json(ilan_dir / "KAPAK.json", dict(iz["kapak"], ts_utc=simdi()))
        if not kok:   # geri alma kapagi geri getirmez: BITTI yok, kosu DUR, elle bakilir
            drive_kayit(uzak, ilan_dir, ad)
            return dict(sonuc="HATA", sorun=[f"kapak degisti (once {k0}, sonra {k1}); BITTI yok, elle bakilmali"], yeni=yuklenen,
                        yazildi=True, kapak_dur=True, kapak=iz["kapak"])
        yaz_json(ilan_dir / "SONRA.json", dict(galeri=[[x.get("rank"), x.get("listing_image_id"), x.get("url_fullxfull")]
                                                      for x in c["galeri"]], baglar=b_imza(c["baglar"]), video=c["video"],
                                              yuklenen=yuklenen, state=c["state"], ts_utc=simdi()))
        bd = ilan_dir.parent.parent / "BITTI"; bd.mkdir(exist_ok=True)   # sonraki kosularda ZATEN kaniti (kimlik, MSE degil)
        yaz_json(bd / f"{lid}.json", bitti_kaydi(lid, gd["cift"], c, plan_damga, kosu, gd["dosyalar"]))
        drive_kayit(uzak, ilan_dir, ad)
        return dict(sonuc="PASS", sorun=[], yeni=yuklenen, yazildi=True, kapak=iz["kapak"])
    except (Geri, Y.Dur, SystemExit, Exception) as e:   # noqa: BLE001
        m = str(getattr(e, "code", None) or e)[:300]
        if not yazildi and not yuklenen:
            d = "KALAN" if m.startswith("DUR: kota") else "HATA"
            return dict(sonuc=d, sorun=[m + " (yazim yok, ilan degismedi)"], yeni={}, yazildi=False,
                        dur=d == "HATA" and m.startswith("DUR:"))   # #138 inceleme DUSUK-1: kapi DUR'u kosuyu durdurur (3 ardisik HATA beklenmez)
        gt = istek_tahmini(len(kartlar))["geri"] + KOTA_SINIRI
        if api.remaining is not None and int(api.remaining) < gt:   # inceleme 2. tur O-A: yarim geri alma ilani daha kotu birakabilir
            onarim = 1 + 3 + G.OKUMA_TEKRAR + KOTA_SINIRI           # ek inceleme D-1: yalniz bag onarimi (okuma + POST + kararli okuma)
            not_ = "ilana dokunulmadi"
            if hedef and int(api.remaining) >= onarim:
                try:
                    v = G.var_img(api, shop, lid)
                    if b_imza(v) != b_imza(hedef[2]) and {x["image_id"] for x in hedef[2]} <= set(ids(G.galeri(api, lid))):
                        v = bag_yaz(api, shop, lid, hedef[2])
                    not_ = "yalniz baglar yeni kartlara " + ("dogrulandi" if b_imza(v) == b_imza(hedef[2]) else "YAZILAMADI")
                except (Exception, SystemExit) as e2:   # noqa: BLE001
                    not_ = f"bag onarimi hata: {str(getattr(e2, 'code', None) or e2)[:100]}"
            ara(f"kota geri alma icin yetersiz; {not_}")
            return dict(sonuc="DUR", sorun=[m, f"kota: kalan {api.remaining} < geri alma tahmini {gt}; {not_}, elle bakilmali"],
                        yeni=yuklenen, yazildi=True)
        eski_tam = False
        try:   # ek inceleme O-1: karar galeriden: degisen eski kartlarin hepsi yerindeyse geri alma (olculmus yol), degilse ileri
            eski_tam = set(once_ids[KART_RANK[k] - 1] for k in kartlar) <= set(ids(Y.stabil_galeri(api, lid)))
        except (Exception, SystemExit):   # noqa: BLE001
            eski_tam = False
        if not eski_tam and hedef:
            log(f"    HATA (eski kart silinmis): {m[:200]} -> ileri tamamlama (geri donulmez)")
            gs = ileri_tamamla(api, shop, lid, gd, hedef, ilan_dir)
            ara("ileri tamamlama " + ("TAMAM" if not gs else "EKSIK"))
            drive_kayit(uzak, ilan_dir, ad)
            return dict(sonuc="DUR", sorun=[m, "eski kart silinmis: geri donulmedi; ileri tamamlama " + ("TAMAM (hedef durum)" if not gs else "EKSIK")]
                        + gs, yeni=yuklenen, yazildi=True)
        log(f"    HATA: {m[:200]} -> geri alma")
        gs = geri_al(api, shop, lid, gd, yuklenen, hedef, ilan_dir)
        ara("geri alma " + ("TAMAM" if not gs else "TUTMADI"))
        drive_kayit(uzak, ilan_dir, ad)
        if gs:
            return dict(sonuc="DUR", sorun=[m] + gs, yeni=yuklenen, yazildi=True)
        return dict(sonuc="HATA", sorun=[m, "GERI ALINDI (ONCE ile birebir: kimlik, rank, alt metin, baglar, video, state)"],
                    yeni=yuklenen, yazildi=True)


# ---------------------------------------------------------------- kuru (plan)
def plan_girdisi(lid, cift, c, kartlar, dosyalar):
    ad = {int(x.get("value_id") or 0): x.get("value") for x in c["baglar"]}
    return dict(ilan=lid, cift=cift, kartlar=list(kartlar), dosyalar=dosyalar,
                once=[[x.get("rank"), x.get("listing_image_id"), Y.alt_norm(x.get("alt_text"))] for x in c["galeri"]],
                baglar=sorted([int(x.get("property_id") or 0), int(x.get("value_id") or 0), int(x.get("image_id") or 0),
                               ad[int(x.get("value_id") or 0)]] for x in c["baglar"]),
                video=c["video"])


def plan_sha(girdiler):
    return hashlib.sha256(jdump(girdiler).encode()).hexdigest()


def plan_yukle(yol, damga):
    p = json.loads(Path(yol).read_text(encoding="utf-8"))
    if not re.fullmatch(r"\d+_[0-9a-f]{12}", damga or ""):
        raise SystemExit("DUR: plan_damga bicimi <kuru_kosu>_<sha256 ilk 12>")
    if p.get("plan_damga") != damga or plan_sha(p.get("girdiler") or {})[:12] != damga.split("_", 1)[1]:
        raise SystemExit(f"DUR: {PLAN_AD} plan_damga / sha256 ile ayni degil; yazim yok")
    return p


def pilot_kapisi(yol, damga, L, onay=""):
    """--tek olmadan yazim: ayni plan_damga ile tek ilanlik PASS yazim kosusu (pilot) gerekir (CLAUDE.md toplu yazim madde 2)."""
    if not yol:
        raise SystemExit("DUR: toplu yazim icin --pilot-rapor (tek ilanlik PASS pilot kosusunun RAPOR.json'u) gerekir; once --tek ile pilot")
    R = json.loads(Path(yol).read_text(encoding="utf-8"))
    il = R.get("ilanlar") or []
    if R.get("mod") != "yazim" or R.get("plan_damga") != damga or len(il) != 1 or il[0].get("durum") != "PASS":
        raise SystemExit("DUR: pilot raporu gecersiz (yazim, ayni plan_damga, tek ilan, PASS olmali)")
    if il[0].get("ilan") not in [x for x, _ in L]:
        raise SystemExit("DUR: pilot ilani bu kosunun listesinde degil")
    kp = il[0].get("kapak") or {}
    ko, ks = kp.get("once") or {}, kp.get("sonra") or {}
    if not (ko.get("id") and ko.get("sha") and ko.get("kucuk_sha")) or not kapak_esit(ko, ks):   # ORTA-4
        raise SystemExit("DUR: pilot raporunda kapak kontrolu yok ya da kapak degisti (rank 1 kimlik / gorunum sha / kucuk resim sha)")
    if not onay or str(onay) != str(R.get("kosu")):   # ek inceleme D-3: Serdar PILOT onayi pilot kosusunun numarasiyla
        raise SystemExit("DUR: --pilot-onay pilot kosusunun numarasi olmali (Serdar PILOT onayi, canli sayfa)")


def dogrula_ilan(api, shop, lid, cift, d, gd, AH, dos, kartlar, kd, ilan_dir, a):
    """YALNIZ DOGRULAMA (Merkez 12 Ara (3); Etsy'ye yazim YOK): onceki yazim kosusunda kapak kapisinda HATA verip ilan hedef durumda kalmis ilan.
    Girdi kd = o kosunun ilanlar/<ilan>_<cift>/ klasoru (KAPAK.json once, ARA.json yuklenen). Kosullar (hepsi): canli galeri / alt metin / baglar /
    video / state hedefle birebir (yazimin son dogrulamasi ile ayni) VE kapak (kimlik, API ust verisi, tam boy sha, kucuk sha; yalniz koken ETag + Last-Modified'li yanitlar, en cok 3 ek okuma)
    KAPAK.json 'once' ile birebir ayni. Hepsi gecerse BITTI kaydini KOD yazar. -> sorun listesi (bos = BITTI yazildi)"""
    if gd is None:
        return ["ilan kuru planda yok; dogrulama yok"]
    if gd["kartlar"] != kartlar or gd["dosyalar"] != dos:
        return ["dosya sha256 / kart seti kuru plandan farkli; dogrulama yok"]
    if gd.get("halt") != (AH[lid] if AH is not None else None):
        return ["alt metin hedefi kuru plandan farkli; dogrulama yok"]
    kp, ap = Path(kd) / "KAPAK.json", Path(kd) / "ARA.json"
    if not kp.is_file() or not ap.is_file():
        return [f"onceki kosu kaydi yok ({kd}: KAPAK.json / ARA.json)"]
    k0 = json.loads(kp.read_text(encoding="utf-8")).get("once") or {}
    ara = json.loads(ap.read_text(encoding="utf-8"))
    yuklenen = ara.get("yuklenen") or {}
    if not (k0.get("id") and k0.get("sha") and k0.get("kucuk_sha")):
        return ["KAPAK.json once eksik (kimlik / tam boy sha / kucuk sha)"]
    if set(yuklenen) != set(kartlar) or not str(ara.get("adim", "")).startswith("sil "):
        return [f"ARA.json yazimin bittigini gostermiyor (adim {ara.get('adim')}, yuklenen {sorted(yuklenen)})"]
    hid, halt, hb = hedef_kur(gd, yuklenen)
    c = oku(api, shop, lid)
    s = []
    if ids(c["galeri"]) != hid or not rank_tamam(c["galeri"]):
        s.append(f"canli sira {g_imza(c['galeri'])} != hedef {hid}")
    if [Y.alt_norm(x.get("alt_text")) for x in c["galeri"]] != halt:
        s.append("canli alt metinler hedeften farkli")
    if b_imza(c["baglar"]) != b_imza(hb):
        s.append("canli baglar hedef degil")
    if c["video"] != gd["video"]:
        s.append(f"canli video {c['video']} != ONCE {gd['video']}")
    if c["state"] not in ("active",):
        s.append(f"canli state {c['state']}")
    if hid[0] != k0["id"]:
        s.append(f"kapak kimligi {hid[0]} != KAPAK.json once {k0['id']}")
    if s:
        return s
    try:   # kapak: yalniz koken yanitlar (ETag + Last-Modified), en cok KAPAK_EK_OKUMA ek okuma; hic koken yanit yoksa HATA
        k = kapak_taze(api, lid)
    except (Geri, SystemExit) as e:   # noqa: BLE001
        m = str(getattr(e, "code", None) or e)[:200]
        yaz_json(ilan_dir / "KAPAK_DOGRULA.json", dict(once=k0, tamam=False, mesaj=m, ts_utc=simdi()))
        return [f"kapak dogrulanamadi ({m}); BITTI yok"]
    ref = k0.get("meta")
    if ref is not None:
        ref = {kk: v for kk, v in ref.items() if kk not in KAPAK_DAMGA}   # zaman damgalari karsilastirilmaz (bilgi: KAPAK_DOGRULA.damga_fark)
    if ref is None:   # eski kayit bicimi (ust veri yok): yedekten (10 Ara okumasi) rank 1 boyutu; tam ust veri karsilastirmasi yeni kayitlarda
        yg = sorted(json.loads((Path(a.yedek_dir) / f"{lid}_{cift}" / "GALERI.json").read_text(encoding="utf-8")).get("gorseller") or [{}],
                    key=lambda g: g.get("rank") or 0)   # rank'a gore (dosya sirasina guvenilmez)
        ref = {kk: yg[0][kk] for kk in ("full_width", "full_height", "rank") if yg[0].get(kk) is not None}
        meta_ok = {kk: k["meta"].get(kk) for kk in ref} == ref
    else:
        meta_ok = k["meta"] == ref
    bas0 = kapak_basliklar(k0)   # eski kayitta ETag / Last-Modified yoksa (iz yok) bu madde atlanir; yeni kayitlarda her zaman var
    bas_ok = bas0 is None or k["basliklar"] == bas0
    tamam = k["id"] == k0["id"] and k["sha"] == k0["sha"] and k["kucuk_sha"] == k0["kucuk_sha"] and meta_ok and bas_ok
    kbilgi = None
    if not tamam and meta_ok and bas0 is not None and k0.get("meta") is not None:   # tek istisna: kucuk resim turevi yenilendi (kapak_karar); basla = yazim kosusu basi
        try:
            basla = json.loads(kp.read_text(encoding="utf-8")).get("basla") or ts_utc_epoch((json.loads((Path(kd) / "ONCE.json").read_text(encoding="utf-8"))).get("ts_utc"))
        except (OSError, ValueError):
            basla = None
        tamam, kbilgi = kapak_karar(k, dict(k0, meta=ref, basliklar=bas0), basla)
    damga_fark = {kk: [(k0.get("meta") or {}).get(kk, (k0.get("damga") or {}).get(kk)), v] for kk, v in (k.get("damga") or {}).items()}
    yaz_json(ilan_dir / "KAPAK_DOGRULA.json", dict(once=k0, okuma=k, ust_veri_ref=ref, bas_ok=bas_ok, damga_fark=damga_fark, bilgi=kbilgi, tamam=tamam, ts_utc=simdi()))
    if not tamam:
        return [f"kapak dogrulanamadi (once {k0}, canli {k}, ust veri esit {meta_ok}, ETag/LM esit {bas_ok}); BITTI yok"]
    bd = Path(a.out) / "BITTI"; bd.mkdir(exist_ok=True)
    yaz_json(bd / f"{lid}.json", dict(bitti_kaydi(lid, cift, c, a.plan_damga, a.kosu, gd["dosyalar"]),
                                      dogrulama=dict(mod="kapak_koken", once=k0, okuma=k, damga_fark=damga_fark, bilgi=kbilgi)))
    return []


def dogrula_calistir(api, shop, a, K, L, plan, kaynak_sha, AH):
    out = Path(a.out)
    satir = []
    for n, (lid, cift) in enumerate(L, 1):
        kartlar = kartlar_sirali(K[cift])
        s = dict(ilan=lid, cift=cift, durum="HATA", neden=[], kart=len(kartlar), istek=None, yeni="")
        satir.append(s)
        c0 = api.calls
        ilan_dir = out / "ilanlar" / f"{lid}_{cift}"; ilan_dir.mkdir(parents=True, exist_ok=True)
        try:
            if a.durum_dir and ((Path(a.durum_dir) / "BITTI" / f"{lid}.json").is_file() or (Path(a.durum_dir) / "YARIM" / f"{lid}.json").is_file()):
                s["neden"] = ["BITTI ya da YARIM kaydi zaten var; dogrulama yok"]; continue
            ds, dos, _ = dosya_kapisi(K[cift], a.dosya_dir)
            if ds:
                s["neden"] = ds; continue
            api.kota_kapisi(f"ilan {lid}")
            s["neden"] = dogrula_ilan(api, shop, lid, cift, K[cift], (plan.get("girdiler") or {}).get(lid), AH, dos, kartlar,
                                      Path(a.dogrula_kapak) / f"{lid}_{cift}", ilan_dir, a)
            if not s["neden"]:
                s["durum"] = "PASS"
        except (Y.Dur, SystemExit, Exception) as e:   # noqa: BLE001
            m = str(getattr(e, "code", None) or e)[:300]
            s.update(durum="KALAN" if m.startswith("DUR: kota") else "HATA", neden=[m])
        finally:
            s["istek"] = api.calls - c0
            yaz_json(ilan_dir / "SONUC.json", s)
            log(f"{lid} {cift} DOGRULA {s['durum']} | istek {s['istek']}" + (f" | {s['neden'][0][:160]}" if s["neden"] else "")
                + f" | kota {api.remaining}")
    return satir, {}, kaynak_sha


def kapak_on_calistir(api, shop, a, K, L, plan, kaynak_sha, AH):
    """SALT OKUMA ON KOSUSU (Merkez 12 Ara (b); Etsy'ye yazim YOK): ilan basina kapagin KOKEN (ETag + Last-Modified) imzasini alir ve
    <out>/KAPAK_ON/<ilan>.json olarak damgalar (ts = epoch). Ilan canli olarak kuru planla ayni olmali (yazim kosusunun ilk kapisi). Koken yanit gelmezse
    ON_ARALIK sn arayla en cok ON_DENEME deneme (her deneme kapak_imza: KAPAK_EK_OKUMA ek okuma). Yazim kosusu bu kaydi kapak_once ile kullanir."""
    out = Path(a.out); kd = out / "KAPAK_ON"; kd.mkdir(parents=True, exist_ok=True)
    t0 = a.t0 or time.time()
    gecen = lambda: (time.time() - t0) / 60   # noqa: E731
    satir, bekleyen = {}, []
    for lid, cift in L:
        satir[lid] = dict(ilan=lid, cift=cift, durum="HATA", neden=[], kart=len(kartlar_sirali(K[cift])), istek=None, yeni="")
        bekleyen.append((lid, cift))
    for deneme in range(1, a.on_deneme + 1):
        if not bekleyen:
            break
        if deneme > 1:
            if gecen() + a.on_aralik / 60 > a.azami_dk:   # sure butcesi: bekleme sigmiyorsa kalan ilanlar KALAN
                for lid, _ in bekleyen:
                    satir[lid].update(durum="KALAN", neden=satir[lid]["neden"] + [f"sure: kilitten bu yana {gecen():.0f} dk + bekleme > {a.azami_dk}; deneme yok"])
                break
            time.sleep(a.on_aralik)
        kalan = []
        for lid, cift in bekleyen:
            s_ = satir[lid]; c0 = api.calls
            if gecen() > a.azami_dk:
                s_.update(durum="KALAN", neden=s_["neden"] + [f"sure: kilitten bu yana {gecen():.0f} dk > {a.azami_dk}; ilan baslamadi"]); continue
            try:
                api.kota_kapisi(f"ilan {lid}")
                g = (plan.get("girdiler") or {}).get(lid)
                if g is None:
                    s_["neden"] = ["ilan kuru planda yok; on kosu yok"]; continue
                c = oku(api, shop, lid)
                if c["state"] != "active" or ids(c["galeri"]) != [i for _, i, _ in g["once"]]:
                    s_["neden"] = ["canli galeri / state kuru plandan farkli; on kosu yok"]; continue
                k = kapak_imza(api, lid, c["galeri"][0])
                yaz_json(kd / f"{lid}.json", dict(ilan=lid, cift=cift, once=k, ts=int(time.time()), ts_utc=simdi(), deneme=deneme, plan_damga=a.plan_damga))
                s_.update(durum="PASS", neden=[], yeni=f"on kayit (deneme {deneme})")
            except (Geri, Y.Dur, SystemExit, Exception) as e:   # noqa: BLE001
                m = str(getattr(e, "code", None) or e)[:300]
                s_["neden"] = [f"deneme {deneme}/{a.on_deneme}: {m}"]
                if m.startswith("DUR: kota"):
                    s_["durum"] = "KALAN"; continue
                if "koken (ETag + Last-Modified) yanit gelmedi" in m:
                    kalan.append((lid, cift))
            finally:
                s_["istek"] = (s_["istek"] or 0) + api.calls - c0
                log(f"{lid} {cift} ON KAYIT {s_['durum']} (deneme {deneme}) | istek {s_['istek']}" + (f" | {s_['neden'][0][:160]}" if s_["neden"] else "")
                    + f" | kota {api.remaining}")
        bekleyen = kalan
    for lid, cift in L:
        d = out / "ilanlar" / f"{lid}_{cift}"; d.mkdir(parents=True, exist_ok=True)
        yaz_json(d / "SONUC.json", satir[lid])
    return [satir[lid] for lid, _ in L], {}, kaynak_sha


def dosya_kapisi(d, dosya_dir):
    """-> (sorun, dosyalar {kart: {drive_yol, sha256}}, yerel dizi)"""
    from PIL import Image
    s, dos, yerel = [], {}, {}
    for k in kartlar_sirali(d):
        r = d["kart"][k]
        yol = Path(dosya_dir) / r["drive_yol"]
        if not yol.is_file():
            s.append(f"{k}: dosya yok ({r['drive_yol'][-60:]})"); continue
        b = yol.read_bytes(); h = sha256_b(b)
        if not r.get("sha256"):   # Merkez 5 Ara DUSUK-2: her kartin onayli sha256'si kaynakta olmali
            s.append(f"{k}: kaynakta onayli sha256 yok")
        elif r["sha256"] != h:
            s.append(f"{k}: sha256 kaynaktan farkli")
        if r.get("boyut_bayt") and int(r["boyut_bayt"]) != len(b):
            s.append(f"{k}: boyut {len(b)} != kaynak {r['boyut_bayt']}")
        try:
            im = Image.open(io.BytesIO(b))
            if im.format != "JPEG" or im.size != (3000, 2250):
                s.append(f"{k}: {im.format} {im.size} (JPEG 3000x2250 beklenir)")
        except Exception as e:   # noqa: BLE001
            s.append(f"{k}: acilmadi {str(e)[:60]}"); continue
        dos[k] = dict(drive_yol=r["drive_yol"], sha256=h)
        yerel[k] = kucuk(b)
    if len(yerel) >= 2:
        m, cift = yerel_fark(yerel)
        if m < FARK:
            s.append(f"yerel kartlar birbirine cok yakin: {cift} MSE {m} < {FARK}")
    return s, dos, yerel


# ---------------------------------------------------------------- kosu
def ilan_listesi(a, K):
    L = [x for x in (a.ilanlar or "").split(",") if x]
    if not L or len(set(L)) != len(L) or not all(re.fullmatch(r"\d{6,12}", x) for x in L):
        raise SystemExit("DUR: --ilanlar virgullu, tekrarsiz listing_id listesi olmali")
    if a.tek:
        if a.tek not in L:
            raise SystemExit("DUR: --tek ilani --ilanlar listesinde degil")
        L = [a.tek]
    ic = {d["ilan"]: c for c, d in K.items()}
    yok = [x for x in L if x not in ic]
    if yok:
        raise SystemExit(f"DUR: kaynakta olmayan ilan: {yok}")
    return [(x, ic[x]) for x in L]


def calistir(api, shop, a):
    BASLA["ts"] = time.time()
    out = Path(a.out); (out / "ilanlar").mkdir(parents=True, exist_ok=True)
    yazim = not a.kuru
    duzen_kur(getattr(a, "duzen", 11))
    if DUZEN["ad"] == 9 and not a.alt_hedef:
        raise SystemExit("DUR: --duzen 9 icin --alt-hedef (rank 1..9 alt metin hedefi) zorunlu")
    if DUZEN["ad"] != 9 and a.alt_hedef:
        raise SystemExit("DUR: --alt-hedef yalniz --duzen 9 ile")
    K = kaynak_oku(a.kaynak)
    kaynak_sha = sha256_b(Path(a.kaynak).read_bytes())
    AH = alt_hedef_oku(a.alt_hedef) if a.alt_hedef else None
    L = ilan_listesi(a, K)
    plan = plan_yukle(a.plan, a.plan_damga) if yazim else None
    if yazim and plan.get("kaynak_sha256") != kaynak_sha:
        raise SystemExit("DUR: kaynak CSV kuru plandakinden farkli; yazim yok")
    ON_KAYIT["dir"] = a.kapak_on_kayit or None
    ON_KAYIT["plan_damga"] = a.plan_damga
    if a.kapak_on_al:   # SALT OKUMA ON KOSUSU (yazim yok): kapak koken imzasi KAPAK_ON/<ilan>.json
        return kapak_on_calistir(api, shop, a, K, L, plan, kaynak_sha, AH)
    if a.dogrula_kapak:   # YALNIZ DOGRULAMA: Etsy'ye yazim yok; pilot kapisi yok (yazim degil)
        return dogrula_calistir(api, shop, a, K, L, plan, kaynak_sha, AH)
    if yazim and len(L) > 1:   # tek ilanlik yazim pilotun kendisidir
        pilot_kapisi(a.pilot_rapor, a.plan_damga, L, a.pilot_onay)
    t0 = a.t0 or time.time()
    satir, girdiler, dur, ardisik, baslayan = [], {}, None, 0, 0
    for n, (lid, cift) in enumerate(L, 1):
        d = K[cift]
        kartlar = kartlar_sirali(d)
        t = istek_tahmini(len(kartlar))
        gerek = (t["yaz_en_kotu"] if yazim else t["kuru"]) + KOTA_SINIRI
        s = dict(ilan=lid, cift=cift, durum="", neden=[], kart=len(kartlar), istek=None, yeni="")
        satir.append(s)
        c0 = api.calls
        ilan_dir = out / "ilanlar" / f"{lid}_{cift}"; ilan_dir.mkdir(parents=True, exist_ok=True)
        R = None
        try:
            if dur:
                s.update(durum="KALAN", neden=[dur]); continue
            if yazim and a.azami_ilan and baslayan >= a.azami_ilan:
                s.update(durum="KALAN", neden=[f"parca siniri {a.azami_ilan} ilan"]); continue
            ilan_dk = ILAN_DK if yazim else ILAN_DK_KURU
            if (time.time() - t0) / 60 + ilan_dk > a.azami_dk:
                dur = f"sure: kilitten bu yana {(time.time() - t0) / 60:.0f} dk + ilan {ilan_dk} dk > {a.azami_dk}; ilan baslamadi"
                s.update(durum="KALAN", neden=[dur]); continue
            yk = Path(a.durum_dir) / "YARIM" / f"{lid}.json" if a.durum_dir else None
            if yk and yk.is_file():   # DUSUK-4: onceki kosu bu ilanda kesildi; kayit elle silinene kadar dokunulmaz
                s.update(durum="HATA", neden=[f"YARIM kaydi var (onceki kosu kesildi: {yk.read_text(encoding='utf-8')[:160]}); elle bakilmali"])
                continue
            if not set_uygun(cift, kartlar):
                s.update(durum="HATA", neden=[f"kart seti {kartlar} kurala uymuyor (duzen {DUZEN['ad']}; 11: beklenen "
                                              f"{list(beklenen_set(cift))}, 9: W06_GENEL zorunlu)"])
                continue
            if AH is not None and lid not in AH:
                s.update(durum="HATA", neden=["alt metin hedefinde (--alt-hedef) bu ilan yok"]); continue
            yp = Path(a.yedek_dir) / f"{lid}_{cift}" / "GALERI.json"
            if not yp.is_file():
                s.update(durum="HATA", neden=[f"beklenen eski durum yedegi yok (yedek_damga; {yp.parent.name}/GALERI.json)"]); continue
            if api.remaining is not None and int(api.remaining) < gerek:
                dur = f"kota: kalan {api.remaining} < en kotu {gerek - KOTA_SINIRI} + {KOTA_SINIRI}; ilan baslamadi"
                s.update(durum="KALAN", neden=[dur]); continue
            api.kota_kapisi(f"ilan {lid}")
            yedek = json.loads(yp.read_text(encoding="utf-8"))
            ds, dos, yerel = dosya_kapisi(d, a.dosya_dir)
            c = oku(api, shop, lid)
            if yazim and (api.remaining is None or int(api.remaining) < gerek):   # ilk istekten once kalan bilinmez: okumadan sonra yine
                dur = f"kota: kalan {api.remaining} < en kotu {gerek - KOTA_SINIRI} + {KOTA_SINIRI} (okuma sonrasi); ilan baslamadi"
                s.update(durum="KALAN", neden=[dur]); continue
            es = eski_durum_sorun(c, yedek)
            gd = (plan.get("girdiler") or {}).get(lid) if yazim else None
            if ds:   # dosya kapisi (onayli sha256 / boyut / bicim) her zaman once: ZATEN de onayli kaynaga baglidir
                s.update(durum="HATA", neden=ds + es); continue
            bp = Path(a.durum_dir) / "BITTI" / f"{lid}.json" if a.durum_dir else None
            bk = json.loads(bp.read_text(encoding="utf-8")) if bp and bp.is_file() else None
            if bk is not None and bk.get("cift") == cift and bk.get("dosyalar") and not set(bk["dosyalar"]) & set(kartlar):
                # onceki asamanin kaydi (dolu ve bugunku kart setiyle ORTAK KARTSIZ; 5 Ara 2. asama): ZATEN kaniti degil, yok sayilir;
                # karari kimlik kapisi (yedek_damga) verir. Bos ya da ortak kartli farkli kayit eski kuralla (birebir degilse HATA).
                s["onceki_asama"] = sorted(bk["dosyalar"]); bk = None
            if bk is not None:   # bu kodun onceki PASS kaydi: ZATEN yalniz birebir kimlik esitliginde (KARARLAR_20261204_213 b)
                bs = bitti_sorun(c, bk, cift, dos)
                if not bs:
                    s.update(durum="ZATEN", neden=["onceki PASS kaydiyla (BITTI) birebir; dokunulmadi"]); continue
                s.update(durum="HATA", neden=["BITTI kaydi var ama canli farkli: " + "; ".join(bs)] + es); continue
            if es:   # beklenen eski durumdan (yedek_damga) tek fark (kimlik, sira, bag, state) = HATA; otomatik "zaten yeni" yok
                s.update(durum="HATA", neden=es); continue
            if not yazim:
                # ESKI ICERIK kapisi (ORTA-1): silinecek her eski gorsel (CDN) en yakin KENDI kartina, acik payla; indirilemezse HATA
                rid = {x.get("rank"): x for x in c["galeri"]}
                eski, eski_b, hata = {}, {}, []
                for k in kartlar:
                    x = rid[KART_RANK[k]]
                    try:
                        eski_b[k] = cdn_bayt(url_galeriden(api, lid, x["listing_image_id"], x.get("url_fullxfull")))
                        eski[k] = kucuk(eski_b[k])
                    except Geri as e:
                        hata.append(f"{k}: {str(e)[:80]}")
                es_s, es_a = eski_eslesme(eski, yerel)
                if DUZEN["ad"] == 9 and "W06_GENEL" in eski_b:
                    es_s += eski_bant_sorun(eski_b["W06_GENEL"], (Path(a.dosya_dir) / d["kart"]["W06_GENEL"]["drive_yol"]).read_bytes(), es_a)
                s["eski_olcum"] = es_a
                yaz_json(ilan_dir / "ESKI_ESLESME.json", dict(sorun=es_s, olcum=es_a, yerel_en_yakin=yerel_fark(yerel)))
                if hata:
                    s.update(durum="HATA", neden=[f"eski gorsel CDN'den indirilemedi: {hata}"])
                elif es_s:
                    s.update(durum="HATA", neden=["eski icerik dogrulanmadi (plana girmez): " + "; ".join(es_s)])
                else:
                    girdiler[lid] = plan_girdisi(lid, cift, c, kartlar, dos)
                    girdiler[lid]["eski_olcum"] = es_a
                    if AH is not None:   # duzen 9: alt metin hedefi plan girdisinde (plan_damga kapsar)
                        girdiler[lid]["halt"] = AH[lid]
                    yaz_json(ilan_dir / "ONCE.json", girdiler[lid])
                    s.update(durum="PLAN", neden=[])
                continue
            if gd is None:
                s.update(durum="HATA", neden=["ilan kuru planda yok; yazim yok"]); continue
            if gd["dosyalar"] != dos or gd["kartlar"] != kartlar:
                s.update(durum="HATA", neden=["dosya sha256 / kart seti kuru plandan farkli; yazim yok"]); continue
            if gd.get("halt") != (AH[lid] if AH is not None else None):
                s.update(durum="HATA", neden=["alt metin hedefi kuru plandan farkli; yazim yok"]); continue
            baslayan += 1
            R = yaz_ilan(api, shop, lid, gd, a.dosya_dir, ilan_dir, a.kayit_uzak, a.plan_damga, a.kosu)
            s.update(durum=R["sonuc"], neden=R["sorun"], yeni=" ".join(f"{k}={v}" for k, v in R["yeni"].items()), yazildi=R["yazildi"])
            if R.get("kapak"):
                s["kapak"] = R["kapak"]
            if R.get("kapak_dur"):
                dur = f"ilan {lid} {R['sorun'][0][:60]}; kosu durdu (elle bakilmali)"
            elif R.get("dur"):
                dur = f"ilan {lid} yazim oncesi kapi (yazim yok): {R['sorun'][0][:80]}; kosu durdu"
            elif R["sonuc"] == "DUR":
                dur = f"ilan {lid} geri alma tutmadi; kosu durdu (elle bakilmali)"
            elif R["sonuc"] == "HATA" and R["yazildi"]:
                dur = f"ilan {lid} yazimda HATA (geri alindi); kosu durdu (CLAUDE.md toplu yazim madde 3)"
            elif R["sonuc"] == "KALAN":
                dur = f"ilan {lid} kota; kosu durdu"
        except (KeyboardInterrupt, Kesinti) as e:   # DUSUK-4: kosu durur; yazim yapilmissa yaz_ilan YARIM kaydini yazdi
            yarim = (getattr(e, "yazildi", False) or bool(R and R.get("yazildi")) or s["durum"] == "PASS"
                     or (out / "YARIM" / f"{lid}.json").is_file())
            if yarim and not (out / "YARIM" / f"{lid}.json").is_file():   # yaz_ilan dondukten sonra gelen kesinti: kayit burada
                k_ = dict(ilan=lid, cift=cift, durum="YARIM", neden=f"kesinti ({str(e) or type(e).__name__}); yaz_ilan sonucu: "
                          + (str(R.get("sonuc")) if isinstance(R, dict) else "yok (yaz_ilan kaydi da yazilamadi)"), sonuc=R, ts_utc=simdi(),
                          not_="ilan yarim kalmis olabilir; elle bakilmali; BITTI kaydi varsa onu da kontrol et; bakildiktan sonra bu kayit elle silinir")
                try:
                    (out / "YARIM").mkdir(exist_ok=True)
                    yaz_json(out / "YARIM" / f"{lid}.json", k_)
                    yaz_json(ilan_dir / "YARIM.json", k_)
                except Exception as e2:   # noqa: BLE001
                    log(f"    UYARI: YARIM kaydi yazilamadi ({lid}): {str(e2)[:120]}")
            s.update(durum="YARIM" if yarim else "KALAN", neden=[f"kesinti ({str(e) or type(e).__name__})"
                                                                  + ("; ilan YARIM (elle bakilmali)" if yarim else "; yazim yok")])
            dur = "kesinti (SIGINT / SIGTERM); kosu durdu"
        except (Y.Dur, SystemExit, Exception) as e:   # noqa: BLE001 okuma hatasi / kota tabani (yazim oncesi)
            m = str(getattr(e, "code", None) or e)[:300]
            if m.startswith("DUR: kota"):
                s.update(durum="KALAN", neden=[m]); dur = f"ilan {lid} kota; kosu durdu"
            else:
                s.update(durum="HATA", neden=[m])
                if yazim and m.startswith("DUR:"):   # #138 inceleme DUSUK-1: kapi DUR'u (kota disi) kosuyu durdurur
                    dur = f"ilan {lid} yazim oncesi DUR (yazim yok): {m[:80]}; kosu durdu"
        finally:
            if s["istek"] is None:
                s["istek"] = api.calls - c0
            if s["durum"] == "HATA":
                ardisik += 1
                if yazim and ardisik >= ARDISIK_HATA_DUR and not dur:   # kuru: tum liste olculur (yazim yok)
                    dur = f"ust uste {ardisik} ilan HATA; kosu durdu"
            elif s["durum"] in ("PASS", "PLAN", "ZATEN"):
                ardisik = 0
            yaz_json(ilan_dir / "SONUC.json", s)
            e = time.time() - t0
            log(f"{lid} {cift} {s['durum']} | istek {s['istek']}" + (f" | {s['neden'][0][:160]}" if s["neden"] else "")
                + f" | kota {api.remaining}")
            log(f"ETA: {n}/{len(L)} ilan | gecen {e / 60:.1f} dk | kalan {e / n * (len(L) - n) / 60:.1f} dk | %{100 * n // len(L)}")
    return satir, girdiler, kaynak_sha


def rapor(satir, girdiler, kaynak_sha, a, api, out):
    say = {}
    for s in satir:
        say[s["durum"]] = say.get(s["durum"], 0) + 1
    R = dict(mod="kuru" if a.kuru else ("dogrula" if a.dogrula_kapak else "yazim"), kosu=a.kosu, duzen=DUZEN["ad"], sayilar=say, istek=api.calls, kalan_kota=api.remaining,
             istek_tahmini_7=istek_tahmini(7), esikler=dict(ESIK_MSE=ESIK_MSE, KAT=KAT, FARK=FARK, OLCU=OLCU, ESKI_MSE_UST=ESKI_MSE_UST,
                                                            ESKI_KAT=ESKI_KAT, ESKI_FARK=ESKI_FARK,
                                                            BANT_YENI_UST=BANT_YENI_UST, BANT_ESKI_ALT=BANT_ESKI_ALT), ilanlar=satir)
    if a.kuru:
        R["plan_damga"] = f"{a.kosu}_{plan_sha(girdiler)[:12]}"
        yaz_json(out / PLAN_AD, dict(plan_damga=R["plan_damga"], kosu=a.kosu, kaynak_sha256=kaynak_sha, girdiler=girdiler))
    else:
        R["plan_damga"] = a.plan_damga
        R["pilot_onay"] = a.pilot_onay
    yaz_json(out / "RAPOR.json", R)
    with open(out / "RAPOR.md", "w", encoding="utf-8") as f:
        f.write(f"# Galeri yeni altin API {R['mod']} ({a.kosu})\n\n" + " | ".join(f"{k} {v}" for k, v in sorted(say.items()))
                + f"\n\nistek {api.calls} | kalan kota {api.remaining} | plan_damga {R['plan_damga']}"
                + "\n\n## Ilanlar\n" + "".join(f"- {s['ilan']} {s['cift']} {s['durum']} kart {s['kart']} istek {s['istek']}"
                                                + (f" yeni {s['yeni']}" if s["yeni"] else "")
                                                + (f": {'; '.join(s['neden'])[:300]}" if s["neden"] else "") + "\n"
                                                + "".join(f"  - eski {k}: en yakin {o['en_yakin']} kendi MSE {o['kendi_mse']}, ikinci {o['ikinci']} "
                                                          f"{o['ikinci_mse']}, oran {o['oran']}, pay {o['pay']}\n"
                                                          for k, o in sorted((s.get("eski_olcum") or {}).items())) for s in satir))
    with open(out / "SONUC.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["ilan", "cift", "durum", "kart", "istek", "yeni", "neden"], extrasaction="ignore")
        w.writeheader()
        w.writerows(dict(s, neden="; ".join(s["neden"])[:400]) for s in satir)
    log(f"GALERI_API {R['mod']}: " + " ".join(f"{k}={v}" for k, v in sorted(say.items()))
        + f" | istek {api.calls} kalan kota {api.remaining} | plan_damga {R['plan_damga']}")
    return R


def arg(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--kaynak", default=str(KOK / "data" / "galeri_yeni_altin" / "galeri_api_kaynak.csv"))
    ap.add_argument("--yedek-dir", required=True); ap.add_argument("--dosya-dir", required=True)
    ap.add_argument("--ilanlar", required=True); ap.add_argument("--tek", default="")
    ap.add_argument("--out", required=True)
    ap.add_argument("--kuru", action="store_true"); ap.add_argument("--confirm", default="")
    ap.add_argument("--plan", default=""); ap.add_argument("--plan-damga", default="")
    ap.add_argument("--pilot-rapor", default="", help="toplu yazim: tek ilanlik PASS pilot kosusunun RAPOR.json'u")
    ap.add_argument("--pilot-onay", default="", help="toplu yazim: Serdar PILOT onayi = pilot kosusunun numarasi (RAPOR'a yazilir)")
    ap.add_argument("--azami-ilan", type=int, default=0, help="yazim: kosu basina en fazla N ilan (0 = sinirsiz)")
    ap.add_argument("--t0", type=float, default=0.0, help="kilit ani (epoch sn); sure butcesi bundan sayilir (0 = baslangic)")
    ap.add_argument("--azami-dk", type=float, default=60.0, help="kilitten bu yana en fazla dk (ilan baslatma siniri; kilit tutma <= azami + ILAN_DK)")
    ap.add_argument("--kayit-uzak", default="", help="ilan kaydi her adimda bu Drive yoluna (rclone)")
    ap.add_argument("--durum-dir", default="", help="onceki kosularin sabit kayitlari: BITTI/<ilan>.json (ZATEN kaniti), YARIM/<ilan>.json")
    ap.add_argument("--kosu", default=os.environ.get("GITHUB_RUN_ID", "0"))
    ap.add_argument("--duzen", default="11", choices=["9", "11"], help="galeri duzeni: 11 (eski, varsayilan) | 9 (bugunku canli; galeri duzeltme)")
    ap.add_argument("--alt-hedef", default="", help="duzen 9: alt metin hedefi CSV (ilan, rank, alt_text; rank 1..9 tam)")
    ap.add_argument("--dogrula-kapak", default="", help="YALNIZ DOGRULAMA (yazim yok): onceki yazim kosusunun ilanlar/ klasoru (KAPAK.json, ARA.json); "
                    "kapak yalniz koken (ETag + Last-Modified) yanitlarla once ile birebir ayniysa BITTI kaydini kod yazar")
    ap.add_argument("--kapak-on-al", action="store_true", help="SALT OKUMA ON KOSUSU (yazim yok): ilan basina kapak koken imzasi <out>/KAPAK_ON/<ilan>.json (damgali)")
    ap.add_argument("--on-deneme", type=int, default=ON_DENEME); ap.add_argument("--on-aralik", type=float, default=ON_ARALIK)
    ap.add_argument("--kapak-on-kayit", default="", help="yazim: KAPAK_ON klasoru; kapak 'once' imzasi bu kayittan (en cok 24 saat) + yazimdan once dogrulama; kayit yoksa yazim yok")
    a = ap.parse_args(argv)
    if a.kapak_on_al:   # salt okuma on kosusu: yazim degil (--confirm yok), kuru degil, dogrulama ile birlikte degil
        if a.kuru or a.confirm or a.dogrula_kapak or a.kapak_on_kayit or not a.plan or not a.plan_damga or a.duzen != "9" or not a.alt_hedef                 or not 1 <= a.on_deneme <= ON_DENEME or a.on_aralik < 0:
            raise SystemExit("DUR: --kapak-on-al yalniz --duzen 9 + --alt-hedef + --plan + --plan-damga ile; --kuru / --confirm / --dogrula-kapak / --kapak-on-kayit yok; on deneme 1..6")
        return a
    if a.kapak_on_kayit and (a.kuru or a.dogrula_kapak):
        raise SystemExit("DUR: --kapak-on-kayit yalniz yazim kosusunda")
    if a.duzen == "9" and not a.kuru and not a.dogrula_kapak and not a.kapak_on_kayit and ON_ZORUNLU:   # duzen 9 yazim kapak on kaydi olmadan baslamaz
        raise SystemExit("DUR: --duzen 9 yazim icin --kapak-on-kayit zorunlu (once --kapak-on-al on kosusu)")
    if a.dogrula_kapak:   # yalniz dogrulama: yazim degil (--confirm yok), kuru degil; bu dal onay kapisinin yerine gecmez (asagida)
        if a.kuru or a.confirm or not a.plan or not a.plan_damga or a.duzen != "9" or not a.alt_hedef:
            raise SystemExit("DUR: --dogrula-kapak yalniz --duzen 9 + --alt-hedef + --plan + --plan-damga ile; --kuru / --confirm yok (yazim degil)")
        return a
    if not a.kuru and (a.confirm != ONAY or not a.plan or not a.plan_damga):
        raise SystemExit(f"DUR: yazim icin --confirm {ONAY} + --plan + --plan-damga (ya da --kuru)")
    if a.kuru and a.confirm:
        raise SystemExit("DUR: --kuru ile --confirm birlikte verilmez")
    return a


def sonlandir(api, shop, a):
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    satir, girdiler, ks = calistir(api, shop, a)
    rapor(satir, girdiler, ks, a, api, out)
    if not a.kuru:
        return 0 if satir and all(s["durum"] in ("PASS", "ZATEN") for s in satir) else 1
    return 0 if satir and all(s["durum"] in ("PLAN", "ZATEN") for s in satir) else 1


def main(argv=None):
    a = arg(argv)
    kesinti_kur()
    from etsy_common import Etsy, TokenStore, mask
    k, s = os.environ.get("ETSY_API_KEY", ""), os.environ.get("ETSY_SHARED_SECRET", ""); mask(k); mask(s)
    st = TokenStore(os.environ["TOKEN_FILE"], k, s)
    st.refresh = korumali(st.refresh)   # yenileme (POST + dosyaya yazim) kesilmez
    if st.needs_refresh():
        st.refresh()
    api = Etsy(st); shop = os.environ["ETSY_SHOP_ID"]
    if a.kuru or a.dogrula_kapak or a.kapak_on_al:   # kuru / yalniz dogrulama / on kosu: yazma yontemleri kapali
        from yd_envanter_oku import salt_okur
        salt_okur(api)
    return sonlandir(api, shop, a)


if __name__ == "__main__":
    sys.exit(main())
