# RAPOR: Format adları (Etsy)

Karar: Serdar "Evet", KARARLAR_20261205_21 (Drive): "Digital, No Names" (aynı) / "Personalized Digital" -> "Digital, Your Names" /
"Personalized Print" -> "Printed, Your Names". Merkez görevi (5 Ara): ayrı PR, kuru -> pilot -> toplu.
Dal `format-adlari-etsy`. Kod commit'i `d559e16` (dosya:satır bu commit'ten). Bu PR Etsy'ye yazan koşu BAŞLATMADI; main'e push yok.

## 1. Ne yapıldı

| Dosya | İş |
|---|---|
| `scripts/etsy/format_adlari.py` | kuru / pilot / toplu; fiyat_490.py ortak parçaları (okuma, kanonik envanter, doğrulama, plan / pilot, Drive kaydı, kesinti) |
| `.github/workflows/format-adlari.yml` | fiyat-490.yml deseni + sipariş hattı girdisi (origin/main) + fiyat_490 durumu |
| `scripts/etsy/test_format_adlari.py` | 96 senaryo kontrolü + 55 mutasyon (151/151 PASS) |
| `scripts/etsy/test_format_adlari_akis.py` | yml kabuk adımları, 64 kontrol PASS |
| `scripts/etsy/test_fiyat_490.py` | sahte Etsy: value_ids gönderilmeyen değere ad başına tek yeni kimlik (fiyat testleri 136/136 PASS) |
| `.github/workflows/ai-beyan-test.yml` | yeni CI işi `format-adlari-test` |

## 2. Yöntem ve kapılar (dosya:satır)

- Eşleme ve ad kapısı (1-20 karakter, parantez yok): `format_adlari.py:70`, `:84`.
- **Sipariş hattı kapısı** (`hat_kapisi`, `:164`): main'deki `scripts/siparis_onizle/kesit_olcum.py` FORMATLAR / BASKI_FORMATLAR /
  DIJITAL_FORMATLAR (ast; ad tüm dosyada tek kez yazılmalı, `:102`) ve `siparis-yardimci.yml` tek `case "$FMT" in` satırı (`:115`; `*)`
  dışındaki her dal yalnız `TT=baski|dijital`; glob, çift dal, bozuk dal FAIL) yeni adları VE eski adları (geçmiş siparişler) kabul etmeli
  (`:76`). Yazımda FAIL -> DUR, Etsy isteği yok (`:430`). Bugünkü main'de 6 eksik verir (yeni adlar henüz yok; ölçüm: yerel `git show
  origin/main`, son inceleme turu da doğruladı).
- **Fiyat 490 kapısı** (`fiyat_kapisi`, `:146`): yazım (pilot dahil) yalnız Drive `OFIS/FIYAT_490/BITTI`'de 78 ilanın hepsi ve `YARIM` boşken
  (`:433`). Merkez 5 Ara: fiyat toplu koşusu 47504599721 "PASS 77 + ZATEN 1 = 78, BITTI 78, YARIM 0" (koşu sonucu GitHub'da success,
  kaynak: GitHub API; sayılar Merkez bildirimi).
- İlan kapıları (`ilan_degerlendir`, `:271`): Format değerleri tam eski küme, eski ad tek value_ids, tek Format property_id, ürün sayısı 210,
  state active, Format'a bağlı varyasyon görseli yok (`:284`), "Digital, No Names" teklifleri 4.90 (`:288`).
- PUT gövdesi (`govde_ad`, `:225`): canlı envanterin birebir kopyası; yeniden adlandırılan üründe Format `values` yeni ad, `value_ids` yok
  (emsal `scripts/pod/pod_boy_15.py:122-125`, 21 Eyl pilot + 77 ilan). PUT `:349`.
- Doğrulama: kanonik(sonra, value_ids hariç) = kanonik(önce) + yalnız Format adları (`beklenen_ad`, `:236`); renk bağları ada göre
  (gerekirse tek variation-images POST, `:376`); her Format adı tek, boş olmayan value_ids, üç ad üç farklı kimlik (`kimlik_sorun`, `:297`),
  en fazla 2 yeniden okuma (`:385`); "Digital, No Names" kimlik değişimi yalnız not (`nn_not`, `:315`).
- Açıklama (`metin_kapisi_ad`, `:245`): eski ad yalnız güvenli bağlamda değişir (`ad_re`, `:93`: öncesi başlangıç / boşluk / ( [ " “ ',
  sonrası son / boşluk / . , ; : ! ? ) ] " ”, ardından ", no names" yok). Geniş sayım (`GENIS`, `:98`) farklıysa ilan HATA (kör değişim yok).
  AI beyanı kuruda aranır. PATCH `:402` + geri okuma.
- Başlık, etiket, RU, kişiselleştirme sorularında (talimat dahil) eski ad -> ilan HATA, yazılmaz. "Leave blank for Digital, No Names." eski
  ad içermez, aynen kalır.
- Kuru: salt okuma (`:594`); RAPOR'da `yazima_hazir` (kapılar + ilanlar), `aciklama_degisim_toplam`, `size_parantez_ilan`.

## 3. İş akışı girdileri (`format-adlari.yml`) ve Merkez'in koşturacağı sıra

Girdiler: `ilanlar` (boş = 78), `tek_ilan`, `kuru` (varsayılan true), `confirm` (`FORMAT_ADLARI`), `plan_damga`, `pilot_kosu`, `pilot_onay`.
Çıktı `gdrive:OFIS/FORMAT_ADLARI/<run_id>/`; sabit kayıtlar `FORMAT_ADLARI/BITTI`, `FORMAT_ADLARI/YARIM`.

Ön koşul: sipariş hattının yeni adları kabul ettiği PR (Merkez planı sıra 1) main'de olmalı; yoksa yazım kapıda reddedilir.

1. **Kuru**: `kuru=true`. RAPOR: 78 HAZIR ve `YAZIMA HAZIR: EVET` beklenir; `plan_damga` alınır; inceleme + Serdar PLAN onayı.
2. **Pilot**: `kuru=false`, `confirm=FORMAT_ADLARI`, `plan_damga`, `tek_ilan=<ilan>` -> Serdar canlı sayfa PILOT onayı (menüde 3 ad, yinelenen
   seçenek yok, fiyatlar aynı).
3. **Toplu**: `kuru=false`, `confirm=FORMAT_ADLARI`, `plan_damga`, `pilot_kosu=<pilot run_id>`, `pilot_onay=<aynı>`.

## 4. Testler

- `test_format_adlari.py` 151/151 PASS (96 senaryo + 55 mutasyon; kaynak: yerel koşu). `test_format_adlari_akis.py` 64 kontrol PASS.
- Ağ kapalı; rclone / curl / gh / git sahte. Her kapı bilinen PASS + bilinen FAIL ile.
- Mutasyonlar (55/55 yakalandı): hat kapısı (yazımda yok, grup / FORMATLAR / case dalı / yalnız varlık / tek case satırı / eski adlar
  istenmiyor / glob-çift-TT dışı / bozuk dal / TT dışı her dal / tek atama / iç blok ataması), eşleme ters, gövde ve beklenen adı
  değiştirmiyor, açıklama sınırsız değişim / güvenli bağlam yok / geniş sayım eski desen / geniş sayım yok / "no names" harf duyarlı,
  öteki alan kapısı, AI beyanı, Format kümesi, zaten yeni, plan uyuşmazlığı, doğrulama atlama, ad uzunluk / parantez, plan eşleme,
  pilot, bağ onarımı, kuru salt okuma, sıra kapısı (yok / any->all), Format bağlı görsel, kimlik (yok / boş / aynı / yeniden okuma yok /
  yeniden okumada doğrulama yok), No Names notu, fiyat 490 kapısı (yazımda yok / BITTI / YARIM sayılmıyor), yazima_hazir, size_parantez,
  state, ürün sayısı, YARIM, kota, BITTI eşitliği, PATCH sonrası doğrulama, Kesinti, property_id tek, value_ids tek.
- Eşdeğer diye çıkarılan: "case son eşleşen dal" (iki dalda aynı ad zaten FAIL), "ilgili ad TT dışı dal" ("TT dışı her dal" kuralı kapsar).

## 5. Bağımsız inceleme (tek ajan, 3 tur; Merkez 2. tur YÜKSEK sonrası devam kararı ve "tek son tur")

- 1. tur: 2 YÜKSEK (yazım sonrası ad / kimlik eşleşmesi; eski adların kabul edilmeye devam etmesi) + 4 ORTA -> düzeltildi.
- 2. tur: 1 YÜKSEK (sıra kapısı yalnız tek ilana bakıyordu) -> DUR, Serdar'a bildirildi; Merkez kararı (5 Ara): fiyat 78/78 kapısı ile devam.
  2 ORTA (eski adı reddeden dal, No Names kimliği) + DÜŞÜK (açıklama kör değişimleri, ayrıştırıcı, zayıf testler) -> düzeltildi.
- Son tur: YÜKSEK yok. ORTA: tek / kaçışlı tırnakla reddeden dal (düzeltildi: TT dışı her dal FAIL); DÜŞÜK: ", no names" harf / boşluk,
  kimlik yeniden okuma ve bozuk dal testleri (düzeltildi). İnceleme ajanı bir kez `git fetch` ile GitHub'a salt okuma isteği attı (kendisi
  bildirdi; yazım yok).

## 6. Açık konular ve riskler

1. **Ön koşul**: sipariş hattı yeni + eski adları kabul eden PR main'de değilse yazım reddedilir (bugün durum bu).
2. **Etsy davranışı ölçülmedi**: value_ids gönderilmeden yeniden adlandırmada Etsy'nin ad başına tek kimlik vermesi (pod_boy_15 emsali
   Size için); pilotta görülecek. Yinelenen kimlik -> FAIL, YARIM, DUR (güvenli taraf; menü yeni adlarla, açıklama eski kalabilir).
3. **Size parantezi**: OAS spec parantez yasağı yazıyor; parantezli Size değerleri PUT'ta aynen gider. fiyat_490 pilot + toplu (78 ilan, aynı
   değerlerle PUT) PASS olduğuna göre parantezli değerler kabul ediliyor (Merkez bildirimi; kaynak koşu 47504599721). RAPOR `size_parantez_ilan`.
4. **Kişiselleştirme / RU / başlık / etiket**: eski ad geçerse ilan HATA, yazılmaz (çok sorulu kişiselleştirme POST'u ölçülmedi); sayı kuruda.
5. **fiyat_490 yeniden koşusu**: format yazımından sonra fiyat_490 koşarsa (doğrulama için bile) yeni adlı ilanlarda "BITTI kaydı var ama
   canlı farklı" HATA verir (beklenen).
6. **Galeri kartları**: `scripts/kart_standart/kartlar.py:35-37` C1 / W04 kartı eski adları ("Personalized Digital", "Personalized Print") ve
   "US$4.99" gösteriyor; C3 / W03 alt notu "Digital, No Names" içeriyor. Ad ve fiyat canlı olduktan sonra yeniden üretim gerekir (Merkez
   planı sıra 3). main'deki `test_ilan_hat_bagi.py` kart ile Etsy formatlarının eşitliğini istiyor; varyasyon JSON'u yenilenince bu test
   güncellenmeli (inceleme bulgusu).
7. Açıklamada alışılmadık yazımlar ("PersonalizedPrint", noktalı virgülsüz varlık, &ensp;) sayıma girmez, değişmeden kalır; RU'ya çevrilmiş
   adlar görülemez.
8. 78/78 kuralı: fiyat_490'da kalıcı HATA olan tek ilan tüm format yazımını kilitler (Merkez kararı; şu an 78/78).

## 7. Rakam kaynakları

Format / Size değerleri ve 210 ürün: `data/pod/etsy_varyasyon_adlari.json` ve Drive HAT_TAMAMLAMA_20261204 (4 Ara ölçüm, kendi verimiz).
Fiyat 78/78: Merkez bildirimi + GitHub koşu 47504599721 success. Test sayıları: yerel koşu. İstek tahmini 63: kod yolundan sayım (tahmin).
