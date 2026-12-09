# RAPOR: Fiyat 490 ("Digital, No Names" 4.99 -> 4.90)

Karar: Serdar 5 Ara 2026, KARARLAR_20261205_16 ("kişiselleştirilemeyen tüm ilan fiyatları şuan 4.99. 4.90 olacak.").
Dal `fiyat-490`. Kod commit'i `479f372` (dosya:satır bu commit'ten). Bu PR Etsy'ye yazan koşu BAŞLATMADI; main'e push yok.
Format adı değişikliği bu PR'da YOK (ayrı karar bekleniyor).

## 1. Ne yapıldı

| Dosya | İş |
|---|---|
| `scripts/etsy/fiyat_490.py` | kuru (salt okuma) + yazım (pilot / toplu); yöntem ve kapılar dosya başında |
| `.github/workflows/fiyat-490.yml` | workflow_dispatch; girdi kapısı, kilit, Drive durum / plan, betik, token + çıktı |
| `scripts/etsy/test_fiyat_490.py` | sahte Etsy (taşıma katmanı; gerçek ortak istemci), 82 senaryo kontrolü + 54 mutasyon |
| `scripts/etsy/test_fiyat_490_akis.py` | yml kabuk adımları (sahte rclone / curl / gh), 63 kontrol |
| `.github/workflows/ai-beyan-test.yml` | yeni CI işi `fiyat-490-test` (iki test, her biri tek başına) |

## 2. Test ön kontrolü (adım A)

- main `62103bc` push testleri GitHub'da hepsi yeşil (kaynak: GitHub check-runs API; v2-test, galeri-api-test, siparis-onizle-test vb.).
  Aynı commit'teki 2 FAIL `is` işi galeri-api Etsy koşusu (workflow_dispatch 47488466098, 47485143916), test değil.
- Yerelde 8 test PASS (kaynak: yerel koşu): test_ai_beyan 50/50, test_ru_kapisi 31/31, test_kota_esik 15/15, test_hat_envanter_oku 8/8,
  test_etsy_kota_kilit 16/16, test_workflows 430 yml, test_kupa_zam_1114 48/48, test_magaza_parca_yaz 44/44. Yeni kodu etkileyen FAIL yok.

## 3. Yöntem ve kapılar (dosya:satır)

- Hedef seçimi: Format özelliği (property_name "Format") değeri `--secenek` ile TAM eşit ürünlerin hepsi; değer tek olmalı, büyük/küçük harf,
  boşluk, virgül farkıyla benzer ikinci değer HATA; hedef teklif tek, fiyat 499/100 USD, Format price_on_property içinde
  (`fiyat_490.py:136-175`, eşleşme `:150`).
- İlan kapıları: state active (updateListing taslağı yayına alır), ürün sayısı 210 (`:87`, `:338`), mağaza para birimi USD (`calistir`, `:537`).
- Metin: EN açıklamada sınırlı "4.99" (`:94`, 14.99 / 54.99 eşleşmez) yalnız '9'->'0'; başlık, etiket, kişiselleştirme talimatı ve soruları,
  RU başlık / açıklama / etiket ya da açıklamada "4,99" varsa HATA (yazılmaz, raporlanır) (`:289-309`). Açıklama değişecekse AI beyanı
  kuruda aranır (`:306`).
- Okuma uçları (hepsi depoda ölçülmüş): listing, inventory `?max_variations_supported=3` (`:84`), variation-images, translations/ru,
  personalization (`oku`, `:312`).
- Kuru: `salt_okur` (GET dışı DUR) (`:734`); plan + `plan_damga` = `<koşu>_<sha256 ilk 12>` (`rapor`, `:629`; `plan_yukle`, `:349`).
- Yazım (`yaz_ilan`, `:443`): yeniden okuma = plan, tek fark HATA ve koşu DUR (`:453`); ONCE yedeği Drive'a (yazılamazsa yazım yok);
  YARIM kaydı PUT'tan ÖNCE (`:458`); PUT gövdesi canlı envanterin birebir kopyası, yalnız hedef fiyat (`govde`, `:191`, `:207`;
  PUT `:465`); geri okuma en fazla 3 (`geri_oku`, `:431`): kanonik envanter (product_id / offering_id / value_ids hariç her alan, sıra dahil)
  = önce + yalnız hedef 490, renk bağları ada göre, ilan özeti, RU, kişiselleştirme soruları aynı (`dogrula`, `:414`).
  Renk bağı farkı tek başına ise ada göre TEK variation-images POST'u (`:492`, kupa_zam_1114.py:292 deseni), aynı ad iki value_id ise
  FAIL; açıklama PATCH yalnız gerekirse (`:509`) + geri okuma. PASS: BITTI kaydı, YARIM silinir.
- Pilot: birden fazla ilanlı yazım `--pilot-rapor` (aynı plan_damga, tek ilan, PASS) + `--pilot-onay` = pilot koşu no (`:359`, `:552`).
- BITTI -> ZATEN yalnız birebir eşitlikte (`bitti_sorun`, `:530`); YARIM kaydı olan ilan HATA. Kuru planda HAZIR olmayan ilan yazımda
  ATLANDI (okunmaz, yazılmaz; koşu sürer, çıkış 1) (`:607`).
- Kota: ilan başında ve canlı okumadan sonra kalan >= tahmin + 10 (KOTA_SINIRI); tahmin kuru 5, yazım 53 istek (`:91-92`, kod yolundan sayım).
  Süre: kilit anından 60 dk (yml `--azami-dk 60`), ilan payı 4 dk.
- Kesinti: SIGTERM / SIGINT -> `Kesinti(BaseException)` (`:688`); ilan FAIL / HATA, kalan KALAN, RAPOR yazılır; token yenileme korumalı
  bölüm (`:705`, `:728`).
- Etsy kilidi: `fiyat-490.yml:92` (token, Drive BITTI / YARIM ve plan kilitten SONRA). Çıktı sır taraması `:157`; ilan kaydı Drive'a
  `sir_koru` taramasından sonra (`drive_kayit`, `:394`).

## 4. İş akışı girdileri (`fiyat-490.yml`)

| Girdi | Varsayılan | Not |
|---|---|---|
| `ilanlar` | boş | boş = 78 poster (data/pod/pod78_ids.csv) |
| `secenek` | `Digital, No Names` | Etsy'deki ad AYNEN |
| `kuru` | `true` | `false` = yazım |
| `confirm` | boş | yazımda `FIYAT_490` |
| `plan_damga` | boş | yazımda kuru koşunun RAPOR / özetindeki değer |
| `tek_ilan` | boş | pilot; pilotta `pilot_kosu` / `pilot_onay` verilmez |
| `pilot_kosu` | boş | toplu yazımda pilot koşunun run_id'si |
| `pilot_onay` | boş | Serdar canlı sayfaya baktıktan sonra = `pilot_kosu` |

Çıktı: `gdrive:OFIS/FIYAT_490/<run_id>/` (RAPOR.md, RAPOR.json, PLAN_FIYAT_490.json, ilanlar/<ilan>/KURU_ONCE|ONCE|SONRA|PUT.json);
sabit kayıtlar `FIYAT_490/BITTI/`, `FIYAT_490/YARIM/`.

## 5. Merkez'in koşturacağı sıra (Serdar Merge ettikten sonra; `workflow_dispatch` yalnız main'deki yml ile çalışır)

1. **Kuru**: `kuru=true`, öteki girdiler boş. RAPOR.md: 78 HAZIR beklenir; `plan_damga` değerini al. Bağımsız inceleme + Serdar PLAN onayı.
2. **Pilot**: `kuru=false`, `confirm=FIYAT_490`, `plan_damga=<1>`, `tek_ilan=<bir HAZIR ilan>`. RAPOR PASS -> Serdar canlı sayfada
   bakar (Digital, No Names 4.90; öteki formatlar aynı; renk görselleri yerinde).
3. **Toplu**: `kuru=false`, `confirm=FIYAT_490`, `plan_damga=<1>`, `pilot_kosu=<2 run_id>`, `pilot_onay=<2 run_id>`, `ilanlar` boş.
   Pilot ilanı ZATEN, kalanlar PASS beklenir. Kota / süre bitince KALAN: aynı girdilerle yeniden (PASS olanlar ZATEN).

## 6. Testler

- `test_fiyat_490.py`: 136/136 PASS (82 senaryo kontrolü + 54 mutasyon), yerel ve `git archive` temiz kopyada (kaynak: yerel koşu, ~40 sn).
- `test_fiyat_490_akis.py`: 63 kontrol PASS (girdi kapısı 24 durum, durum / plan adımı, betik argümanları, iptal sinyali, çıktı, sır).
- Ağ kapalı (socket / urllib / denetim kancası; rclone / curl / gh sahte). Bilinen PASS + bilinen FAIL her kapı için.

Mutasyon tablosu (her biri kaynaktan bozulur; takım FAIL vermeli; parantez = FAIL veren test sayısı; 54/54 yakalandı):

| # | Mutasyon | # | Mutasyon |
|---|---|---|---|
| 1 | yanlış seçeneğe yazma (41) | 28 | doğrulamada özet yok (2) |
| 2 | öteki teklifin fiyatını değiştirme (18) | 29 | doğrulamada RU yok (1) |
| 3 | plan uyuşmazlığında yazma (5) | 30 | süre kapısı yok (1) |
| 4 | doğrulama atlama (10) | 31 | ilan başı kota kapısı yok (1) |
| 5 | beklenen fiyat yeni değil (17) | 32 | teklif sayısı kapısı yok (1) |
| 6 | eski fiyat 4.99 kapısı yok (1) | 33 | fiyat biçimi kapısı yok (1) |
| 7 | state kapısı yok (3) | 34 | value_ids tek kapısı yok (1) |
| 8 | YARIM kapısı yok (1) | 35 | property_id tek kapısı yok (1) |
| 9 | pilot kapısı yok (10) | 36 | tek Format değeri kapısı yok (1) |
| 10 | benzer ad kapısı yok (1) | 37 | görünürlük hep açık (18) |
| 11 | price_on_property kapısı yok (1) | 38 | --tek liste kapısı yok (1) |
| 12 | kuru salt okuma yok (1) | 39 | 78 sayısı kapısı yok (1) |
| 13 | kişiselleştirme soruları doğrulaması yok (1) | 40 | plan seçenek eşitliği yok (1) |
| 14 | RU / başlık metin kapısı yok (3) | 41 | ürün sayısı kapısı yok (1) |
| 15 | kota kapısı yok, okuma sonrası (1) | 42 | AI beyan ön kontrolü yok (1) |
| 16 | BITTI eşitliği yok (4) | 43 | açıklama varlık normalleştirmesi yok (1) |
| 17 | Drive yedek kapısı yok (3) | 44 | bağ onarımı yok (2) |
| 18 | açıklama tüm 4.99 alt dizileri (1) | 45 | bağlar ham value_id ile (2) |
| 19 | plan sha256 kapısı yok (1) | 46 | kuru kesintide DUR yok (1) |
| 20 | hata sonrası DUR yok (2) | 47 | istisna yalnız SystemExit (1) |
| 21 | pilot raporu mod kapısı yok (2) | 48 | Kesinti yakalanmıyor (1) |
| 22 | pilot raporu tek ilan kapısı yok (2) | 49 | Kesinti Exception, yutulur (1) |
| 23 | pilot raporu PASS kapısı yok (2) | 50 | onarım "any BAG" (1) |
| 24 | pilot ilanı listede kapısı yok (2) | 51 | onarım çift ad kapısı yok (1) |
| 25 | plan karşılaştırması daraltıldı (3) | 52 | Drive sır taraması yok (1) |
| 26 | BITTI karşılaştırması daraltıldı (3) | 53 | korumalı bölüm yok (1) |
| 27 | PATCH sonrası doğrulama yok (1) | 54 | para birimi kapısı yok (1) |

Zayıf / test edilmeyen (kanıt sayılmaz): sinyal işleyicisinin süreçte kurulması (`main`, yalnız `__main__`; süreç düzeyinde test yok,
iptal iletimi akış testinde sahte betikle); onarımda property_id sabit 200 mutasyonu (sahte ilanda tüm bağlar 200, eşdeğer); plan / BITTI
ham bağ yerine ada göre bağ gevşetmesi (sahte Etsy'de value_id envanterle birlikte değişir, eşdeğer).

## 7. Bağımsız inceleme (tek ajan, 2 tur; KALİTE 6 sınırı)

- 1. tur: 3 YÜKSEK, 6 ORTA. Düzeltilen: value_ids PUT'ta yenilenebilir (depo kanıtı: print_fiyat_v2.py:73, kupa_zam_1114.py:73,
  pod_inventory_update.py:262) -> doğrulama value_ids hariç + ada göre bağ onarımı; AI beyanı PUT'tan sonra PATCH'i reddederdi -> kuruda HATA;
  ürün sayısı kapısı; açıklama HTML varlığı karşılaştırması; 19 zayıf test -> yeni senaryo + mutasyon; requests hatası / kesintide RAPOR.
- 2. tur: YÜKSEK yok. Düzeltilen (küçük, testle kanıtlı): Kesinti `BaseException` (`except Exception` iptali yutuyordu), token yenileme
  korumalı bölüm, onarımda aynı ad iki value_id kapısı, sır taraması / BAG+envanter / kesinti testleri, ATLANDI mesajı.

## 8. Bulgular ve açık kararlar (Merkez / Serdar)

1. **Galeri kartında "US$4.99" (Merkez 5 Ara notu, canlıda görülmüş)**: depoda müşteriye görünen tek kaynak
   `scripts/kart_standart/kartlar.py:35` (C1_SATIR: "Digital, No Names" / "US$4.99"). Kullanıldığı kart: ortak W04 "Choose Your Format"
   (`scripts/kart_standart/kart78.py:51-66`, üretim `galeri-yeni-altin.yml:712-719` kart78 ORTAK; galeride rank 4, galeri_api.py:4).
   **Yeniden üretilmesi gereken kart: ORTAK_W04_FORMAT (78 ilanda aynı kart).** Bu PR'da görsel üretim yok. Aynı satırda "US$9.90",
   "US$24.90 - US$69.90" da var (değişmiyor). Depodaki öteki 3 "4.99" eşleşmesi müşteriye görünmez (night2/batch4.py:587 test verisi,
   printify/test_kolye_katalog.py:186-189 kargo testi). İlan alt metni ve videosu okunmuyor (kapsam dışı).
2. **Sıra riski (inceleme 2. tur O3)**: galeri_api renk bağlarını ham value_id ile 29 Kas yedeğine karşılaştırıyor. fiyat_490 PUT'u value_id
   yenilerse galeri_api'nin bitirmediği ilanlar HATA'ya düşer; tersine galeri_api bağ değiştirirse fiyat_490 plan / BITTI eşitliği bozulur.
   Öneri: galeri_api 78 ilanda bitmeden fiyat_490 kurusu koşulmasın; kuru ile toplu arasında galeri yazımı olmasın.
3. **Yazım sonrası FAIL'de tamamlama yolu yok** (bilinçli): YARIM kaydı kalır, ilan elle bakılır; fiyat 4.90 olmuş ilan yeni kuruda HATA verir.
4. **Canlı sayfa doğrulaması** betikte yok (yalnız API geri okuması; galeri_api emsali). Pilotta Serdar canlı sayfaya bakar; toplu partide yok.
5. **Pilot usulü**: 78'lik planla tekrarlanan `tek_ilan` koşuları pilot onayı istemez (galeri-api ile aynı); usul kuralı.
6. **URUN_N = 210** ortalamadan (16380 / 78, 4 Ara ölçümü); ilan başı dağılım kuruda ölçülür, sapan ilan HATA -> ATLANDI.
7. **Sahte Etsy ölçülmüş davranışla kuruldu ama PUT'un value_id / bağ davranışı ilk kez pilotta gerçek Etsy'de görülecek**; tüm alan kanonik
   eşitliği beklenmeyen bir alan farkında yanlış FAIL verebilir (güvenli taraf; YARIM kalır, DUR).
8. Kapsam: yalnız 78 poster ilanı ve "Digital, No Names". Kuru, hedef dışında 4.99 olan teklifi raporlar (`diger_teklif_4_99`), yazmaz.

## 9. Rakam kaynakları

210 ürün / 78 ilan / Format[514] Primary color[200] Size[513]: Drive HAT_TAMAMLAMA_20261204 ENVANTER_OZET.json (kendi verimiz, 4 Ara ölçüm).
Bağların PUT sonrası korunması (yd ailesi, 30 PUT): Drive DIJITAL_390_YAZ.json (24 Eki, kendi verimiz). Test sayıları: yerel koşu.
İstek tahminleri (5 / 53): kod yolundan sayım (tahmin). Gerçek Etsy envanter yanıt biçimi: scripts/etsy/testdata_kupa_sade_4607613712.json.
