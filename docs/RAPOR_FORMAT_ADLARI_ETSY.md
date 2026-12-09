# RAPOR: Format adları (Etsy yazımı, PR #90)

Karar: Serdar "Evet", KARARLAR_20261205_21 (Drive): "Digital, No Names" (aynı) / "Personalized Digital" -> "Digital, Your Names" /
"Personalized Print" -> "Printed, Your Names". Merkez görevi ve PR #90 doğrulaması (5 Ara). Dal `format-adlari-etsy`.
Dosya:satır son kod commit'inden (`format_adlari.py`). Bu PR Etsy'ye yazan koşu BAŞLATMADI; merge ve dispatch yok.
(Bu dosya PR #88'deki `docs/RAPOR_FORMAT_ADLARI.md` ile çakışmasın diye `_ETSY` adını taşır; Merkez O1.)

## 1. Ne yapıldı

| Dosya | İş |
|---|---|
| `scripts/etsy/format_adlari.py` | kuru / pilot / toplu; fiyat_490.py ortak parçaları |
| `.github/workflows/format-adlari.yml` | sipariş hattı girdisi (origin/main, 4 dosya), fiyat_490 durumu, Etsy kilidi, çıktı |
| `data/pod/format_adlari_aciklama_esleme.json` | açıklama için elle yazılmış TAM satır / cümle eşlemesi |
| `scripts/etsy/test_format_adlari.py` | 124 senaryo kontrolü + 69 mutasyon (193/193 PASS) |
| `scripts/etsy/test_format_adlari_akis.py` | yml kabuk adımları (64 kontrol) |
| `scripts/etsy/testdata_format_hat/` | kapı test verisi: gerçek dosya kopyaları, main 9838964 ve PR #88 7530544 (`KAYNAK.txt`) |
| `scripts/etsy/test_fiyat_490.py` | sahte Etsy: value_ids gönderilmeyen değere ad başına tek yeni kimlik |
| `.github/workflows/ai-beyan-test.yml` | CI işi `format-adlari-test` (süre sınırı 45 dk; tam koşu yerelde ~11 dk) |

## 2. Kapılar (dosya:satır)

- **Sipariş hattı kapısı** (`hat_kapisi`, `:331`), main'in dört dosyası üzerinden; yeni VE eski adlar (geçmiş siparişler) kabul edilmeli
  (`HAT_ISTER`, `:94`):
  - Ad listeleri ast ile çözülür (`coz`, `:186`; `_deger`, `:212`): `siparis_v2_on_denetim.py` BASKI / DIJITAL / FORMATLAR (str demeti ya da
    `BASKI + DIJITAL`), `kesit_olcum.py` FORMATLAR / BASKI_FORMATLAR / DIJITAL_FORMATLAR (yerel ya da `from siparis_v2_on_denetim import
    ... as ...`), `siparis_v2_girdi.py` FORMATLAR (bağlıysa; `format_bilinen` var ama FORMATLAR yoksa FAIL). Her ad dosyada tek kez
    bağlanmalı (`_bag_sayisi`, `:164`: `import *`, `global` ataması, if / try bloğu sayılır; işlev içi yerel değişken sayılmaz); göreli import FAIL.
  - **Davranış** (`davranis_kapisi`, `:305`; Merkez son tur O-1): main'in `siparis_v2_on_denetim.py`'si ağ kapalı ayrı bir süreçte (`-I`)
    yüklenir; her ad için `denetle(MOD=siparis_v2, MIDNIGHT_BLUE)` boş dönmeli, baskı adları PURE_WHITE ile geçmeli, dijital adları PURE_WHITE
    ile reddedilmeli; `renk_format_izinli` aynı.
  - `siparis-yardimci.yml` tek `case "$FMT" in` satırı (`_case_dallari`, `:237`): `*)` dışındaki her dal yalnız `TT=baski|dijital`.
  - Yazımda FAIL -> DUR, Etsy isteği yok (`:607`). **Ölçüm** (testdata, yerel): PR #88 7530544 dosyalarına karşı **PASS (0)**; bugünkü main
    9838964 dosyalarına karşı **FAIL (12 eksik)**: on_denetim BASKI / DIJITAL / FORMATLAR yok, kesit 4 liste eksiği, davranış 3 (yeni adlar
    reddediliyor, PURE_WHITE), yml case 2. **#88 main'e girdikten sonra (8418f1ed) güncel origin/main 984e4ed'nin dört dosyasına karşı PASS (0
    eksik)**; dal bu main ile birleştirildi (2908f14; çakışma yok: #88'in `docs/RAPOR_FORMAT_ADLARI.md`'si ile bu dosya yan yana).
- **Fiyat 490 kapısı** (`fiyat_kapisi`, `:268`): yazım yalnız Drive `OFIS/FIYAT_490/BITTI` 78/78 ve `YARIM` boşken (`:610`). Merkez bildirimi:
  fiyat toplu koşusu 47504599721 BITTI 78, YARIM 0 (GitHub koşu sonucu success).
- **İlan kapıları** (`ilan_degerlendir`, `:447`): Format değerleri tam eski küme, eski ad tek value_ids, tek property_id, ürün sayısı 210, state
  active, Format'a bağlı varyasyon görseli yok (`:460`), "Digital, No Names" teklifleri 4.90 (`:464`).
- **PUT** (`govde_ad`, `:402`; PUT `:526`): birebir kopya; yeniden adlandırılan üründe Format `values` yeni ad, `value_ids` yok (emsal
  `scripts/pod/pod_boy_15.py:122-125`). Doğrulama: kanonik(sonra, value_ids hariç) = beklenen (`beklenen_ad`, `:413`); renk bağları ada göre
  (gerekirse tek variation-images POST, `:553`); her ad tek, boş olmayan, farklı value_ids (`kimlik_sorun`, `:474`), en fazla 2 yeniden okuma;
  "Digital, No Names" kimlik değişimi yalnız not (`nn_not`, `:492`).
- **Açıklama** (`aciklama_donustur`, `:124`; Merkez O2): kör alt dize değişimi yok. HTML varlığı çözülmüş metinde GENIS (`:160`) içeren her
  satır, eşleme dosyasında tam satır olarak bulunmalı ya da cümlelerine bölünüp her GENIS cümlesi tam cümle olarak bulunmalı; aksi HATA.
  Sonuçta tam eski ad kalırsa HATA; açıklamada CR (`\r`) varsa HATA. AI beyanı kuruda aranır. PATCH `:579`.
- **Kuru çıktısı** (Merkez göz kontrolü için): ilan başına `ilanlar/<id>/ACIKLAMA_ONCE.txt`, `ACIKLAMA_SONRA.txt`, `ACIKLAMA_FARK.txt`
  (`:676`) ve koşu başına `BAGLAM.csv` (`:706`; GENIS içeren her satır: ilan, satır no, işlem satir | satir_ayni | cumle | ESLEMEDE_YOK,
  metin). Hepsi `gdrive:OFIS/FORMAT_ADLARI/<run_id>/` altına gider (yml always adımı, sır taramasından sonra).
- Başlık, etiket, RU, kişiselleştirme talimatı / soruları: eski ad geçerse ilan HATA, yazılmaz ("Leave blank for Digital, No Names." aynen).

## 3. Açıklama eşlemesi ve ölçüm

- Ölçülen bağlamlar: 2 canlı ilan (4570227104 VIRGO_VIRGO, 4570226386 TAURUS_VIRGO; Drive fiyat-490 kuru `KURU_ONCE.json`, 5 Ara 09:26).
  Açıklama 56 satırlık ortak şablon; eski Format adları 7 satırda (8, 11, 15, 21, 37, 51, 56), satır 48'de genel "Personalized prints"
  ifadesi (Format adı değil, aynı kalır). Yalnız satır 1, 20
  ve 56'nın ilk cümlesi çifte göre değişir. Bu ölçüm depoda yeniden üretilemez (Drive kaynağı); **78 ilanın tam ölçümü kuru koşunun
  BAGLAM.csv'sindedir**. Eşlemede olmayan her bağlam HATA verir; Merkez eşlemeyi BAGLAM'a göre genişletir.
- Eşleme: 7 satır (6 değişir, satır 48 bilerek aynı) + 1 cümle (satır 56, çifte göre değişen ilk cümleden bağımsız). Yeni metinlerde art
  arda gelen virgüllü adlar tırnak içinde (ör. `for "Digital, Your Names" and "Printed, Your Names", type ...`); uzun / orta tire yok.

## 4. Testler

- `test_format_adlari.py`: 193/193 PASS (124 senaryo kontrolü + 69 mutasyon, hepsi yakalandı; yerel, ~12 dk). Birleştirmeden sonra
  mutasyonsuz 124/124, `test_fiyat_490.py` 82/82, akış testleri, test_workflows ve test_ai_beyan PASS.
- Kapı testleri gerçek dosyalarla (PR #88 PASS, main FAIL) ve onların tek satırlık bozulmuş kopyalarıyla (sabit eski listeyle denetle,
  PURE_WHITE sabit liste, `import *`, `global`, göreli import, girdi kendi FORMATLAR'ı, format_bilinen kaynaksız, eski adı reddeden dal).
- Açıklama testleri ölçülen canlı satırlarla (eşleme dosyasından bağımsız sabitler) ve beklenen sonuç elle yazılmış metinle.
- O3 (Merkez): HATA'da koşu DUR, Drive ONCE yedeği yazılamazsa yazım yok (rclone 1) ve yazılırsa PASS (rclone 0), personalization_instructions,
  "Non-Personalized Print", `--tek` listede, üründe iki Format değeri. Ağ kapalı; rclone / curl / gh / git sahte.

## 5. Merkez'in koşturacağı sıra

Ön koşul: #88 main'de (sağlandı, 8418f1ed; kapı güncel main'e karşı PASS). Sonra:
1. **Kuru**: `kuru=true`. RAPOR'da `YAZIMA HAZIR: EVET`, 78 HAZIR beklenir; `BAGLAM.csv` ve `ACIKLAMA_FARK.txt` dosyaları Merkez göz kontrolü;
   eşlemede olmayan bağlam varsa eşleme genişletilir (ayrı commit), kuru yeniden.
2. **Pilot**: `kuru=false`, `confirm=FORMAT_ADLARI`, `plan_damga`, `tek_ilan`; canlı sayfa kontrolü (menüde 3 ad, yinelenen seçenek yok).
3. **Toplu**: `pilot_kosu = pilot_onay = <pilot run_id>`.

## 6. Açık konular ve riskler

1. Etsy'nin value_ids gönderilmeden yeniden adlandırmada ad başına tek kimlik vermesi ölçülmedi (pod_boy_15 emsali Size için); pilotta
   görülür. Yinelenen kimlik -> FAIL, YARIM, DUR (menü yeni, açıklama eski kalabilir).
2. RU açıklama yazılmaz: EN yeni adlarla, RU (varsa) eski bilgiyle kalır (CLAUDE.md "RU EN ile birebir" kuralıyla çelişir; Merkez kararı).
   Örnek iki ilanda RU çeviri yok.
3. Açıklamanın tamamı HTML varlığı çözülmüş biçimde PATCH edilir (ortak istemci `html_coz` zaten çözer; B6 kararı).
4. Size değerlerindeki parantez: fiyat_490 toplu yazımı aynı değerlerle 78 ilanda PUT ettiğine göre kabul ediliyor (Merkez bildirimi);
   RAPOR'da `size_parantez_ilan`.
5. Galeri kartları W04 (eski adlar + "US$4.99") ve W03 ("Digital, No Names" satırı) ayrı iş (Merkez).
6. format yazımından sonra fiyat_490 yeniden koşarsa yeni adlı ilanlarda "BITTI kaydı var ama canlı farklı" HATA verir (beklenen).
7. Kapı, kesit_olcum'un davranışını (numpy / PIL gerektirir) çalıştırmaz; yalnız ad listelerini çözer. on_denetim davranışı çalıştırılır.

## 7. Bağımsız inceleme

Tek ajan; 1-3. turlar önceki raporda. Merkez doğrulaması (Y1, O1-O3) sonrası tek tur: YÜKSEK yok; ORTA (kapı davranışı ölçmüyordu)
ve DÜŞÜK (tırnak, CR, yerel değişken / göreli import, zayıf açıklama testi) düzeltildi.
