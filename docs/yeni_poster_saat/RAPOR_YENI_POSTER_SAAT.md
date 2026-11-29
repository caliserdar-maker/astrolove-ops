# RAPOR: Yeni poster "Burç Saati", tasarım denemesi (29 Kas 2026)

Dayanak: Serdar 29 Kas, Merkez'e "yeni görev: yeni poster ... örnek görselleri üret" ve 12 sembol yorumu için "evet"
(KARARLAR_20261129_128 madde 1). Bu oturumda Serdar'ın doğrudan "onay"ı 29 Kas. TASARIM DENEMESİ: bağımsız inceleme yok
(KARARLAR_20261111_5 madde 3). Etsy yazımı yok, toplu üretim yok, main'e push yok, ücretli üretim yok, müşteri verisi okunmadı.

## 1. Varlık tablosu

| # | Varlık | Dosya / kaynak | Sürüm, tarih | sha256 | Onay kaynağı |
|---|---|---|---|---|---|
| 1 | Tek burç glifi (Cancer) | Drive `TEMP/PIN_V6_20261012/_POSTER2000/CANCER_CANCER.jpg`, sol küçük burç glifi (`PosterR.sign_a`), 190x165 px | pin-v6 posterleri (12 Eki 2026; `POSTER78_CHATGPT_7200x10800_20261008`'den yalnız ölçek, pin-v6.yml:4) | f562ca6d790f86037bfeb13ae279690f011d635480acb70664fc7f97c5a86f95 | 78 poster ilanlarının onaylı posteri; aynı glif kapak_v1 (`PU.sign_pair`, kapak_uret.py:62) ve yeni altın galeride (katman.py `burc_a`) kullanılıyor |
| 2 | 12 birleşik sembol | Drive `TEMP/PIN_V6_20261012/_POSTER2000/<CIFT>.jpg`, `PosterR.merged` (12 dosya, sha256 aşağıda) | aynı | aşağıda | Yeni altın katmanlarının kaynağı aynı dosyalar (`scripts/galeri_yeni_altin/katman.py`, KARARLAR_20261128_97) |
| 3 | Yeni altın dokusu | Posterin kendi altın pikselleri (yalnız kesme ve ölçek). Yelkovan için `lib.metal_from_mask` + posterin kendi altın rampası (`PosterR._gold_ramp`) | `sosyal/pin_v6/lib.py` (son değişiklik 14 Kas, 3b855aef) | lib.py f8e78cff...fb0a | Galeri yeni altın D: katman = `PosterR.layer` (katman.py; CL koşusu 46161491148; onay kaynağı görev metnine göre KARARLAR_20261128_114, bu oturumda okunmadı). Rampa yöntemi: logo/header yeni altın işi (dal claude/logo-header-yeni-altin 5b82f03f) |
| 4 | Arka plan | `sosyal/ig_v6/ig_uret.py:34` `navy_glow` (gain 0.70, sigma 0.42), profil = CANCER_CANCER posterinin `bg_profile`'ı | ig_uret.py 4bdfa769...0143 | | TikTok/video kapağı kapak_v1 (`sosyal/kapak_v1/kapak_uret.py:38`), onaylı örnek `sosyal/kapak_v1/onayli/kapak_gemini_leo.jpg` (Serdar 13 Eki) |

12 poster sha256 (koşu 46241233261, `pin78-girdi`, geçici dal `gecici/pin78-girdi` 6d3408dc):

| Çift | sha256 |
|---|---|
| AQUARIUS_CANCER | 9b659394f2374a302ce99cce753b10c6e52665367a3962694f5f3ec384ca9c0a |
| ARIES_CANCER | ce29ee742e911aa376e30300b0ef845e7683680de45292efe8c0e73c6448e923 |
| CANCER_CANCER | f562ca6d790f86037bfeb13ae279690f011d635480acb70664fc7f97c5a86f95 |
| CANCER_CAPRICORN | 0f7222e072d2e2cd11731a96fd857704f505f0c92cda551f5984290147ea6ebf |
| CANCER_GEMINI | 20d0722c124c7b92fb9cebefba862c038949bbf12d3e0ae9561cf2a266b8d5f9 |
| CANCER_LEO | e379ea82d4c0659dbe707b0cc87c770d09f496d3042a9cd83af71fc004af43e2 |
| CANCER_LIBRA | 9dfe5abb9cab1b96e84571ce09888f4802a63f931648746b38cb05fb4330b8a7 |
| CANCER_PISCES | 40c69ab26aff735cd09c8185e7990ad9fa3f74a86e7feb824028160aa3e72cfb |
| CANCER_SAGITTARIUS | 1bf30100e80508aa769476fc418496e7048b357cac8e30cbc95490c666c9ae47 |
| CANCER_SCORPIO | b9e11e342a5608f26cf95bb530ef3fdfeb877ce69d8c1ed07df88e4c77d27d62 |
| CANCER_TAURUS | dc57fcee58e83f6f205746bc115b610d2e49cc7be42577eac19fa4376edd894f |
| CANCER_VIRGO | ff87ba25eafee69bdbfe212866536f9bbfcd9a830375d0b6fad4147a1ee17e81 |

### Zemin doğrulaması (v3 kapak ile aynı mı)

- `kapak_uret.py` aynı kodla GEMINI_LEO için yeniden üretildi; onaylı kapakla zemin farkı ortalama 0.391, p99.9 10 seviye
  (1.997.796 zemin pikseli; ölçüm, Pillow 11.0.0 / numpy 2.1.3 / scipy 1.14.1, sosyal-kapak.yml sürümleri). Sonuç: `navy_glow` = TikTok/video kapağı zemini.
- v3 Etsy kapağı bu TikTok kapağından üretildi (KARARLAR_20261128_78 "Kaynak: TEMP/VIDEO_V9_20261012/KAPAK/...", _108 "tiktok_etsy_kapak_v3.py").
  `tiktok_etsy_kapak_v3.py` depoda yok (Merkez yerel `kapak_tiktok\`). 4:3'e uzatılan yan zemin DOĞRULANAMADI; yalnız TikTok kapağı zemini doğrulandı.
- Sembolsüz zemin DOSYASI yok; zemin kodla üretiliyor (sembol silinerek zemin üretilmedi).

## 2. Varsayımlar (Serdar'a sorulacak)

1. Çevre sırası burç takvimi: Aries en üstte, saat yönünde (Aries, Taurus, Gemini, Cancer, Leo, Virgo, Libra, Scorpio, Sagittarius, Capricorn, Aquarius, Pisces). Libra en altta (180°).
2. 12 sembol tek ortak ölçekle (0.40; posterde birbirlerine göre boyları korunur). Sembollere tek tek ölçek verilmedi.
3. Semboller dik, döndürülmedi.
4. Yelkovan orta glife DEĞMEZ: glifin altın kenarından 40 px sonra başlar, göbek yok. 1. denemede merkezden başlayan yelkovan açık çizgili glifin içinde göründü (göbek iki halka arasına düştü).
5. Parlama merkezi tuval ortası (kapakta 0.44, burada orta glif ortada olduğu için 0.5). Zemin profili CANCER_CANCER posterinden.
6. 3:4'te halka ve ölçek kare ile aynı; üstte 769, altta 763 px fazla zemin kalır.
7. Metin / yazı yok.

## 3. Ölçümler (kaynak: `OLCUM_3000x3000.json`, `OLCUM_3000x4000.json`, kendi ölçümümüz)

| Ölçüm | Değer |
|---|---|
| 12 sembol en oranı (en geniş / en dar) | 1.408 (CANCER_CANCER 452 px / CANCER_PISCES 321 px) |
| 12 sembol boy oranı | 1.778 (CANCER_PISCES 400 / CANCER_CANCER 225 px) |
| 12 sembol √(en x boy) oranı | 1.263 |
| Komşu semboller arası en kısa boşluk | 151.3 px (CANCER_TAURUS ~ CANCER_GEMINI); en uzun 298.6 px |
| Orta glif ile semboller arası | 525.5 px |
| Orta glif | 567x498 px altın; kaynak 190x165 px, **2.947 kat büyütme** |
| Kenar payı, kare | sol 235, üst 269, sağ 224, alt 263 px |
| Kenar payı, 3:4 | sol 235, üst 769, sağ 224, alt 763 px |
| Zemin radyal adım (bantlanma) | en büyük 0.29 seviye (eşik ≤ 0.61); titreşim std 0.438 (eşik ≥ 0.40) |
| Yelkovan Halka | boy 523 px, en geniş 92 px; glife 36 px, CANCER_LIBRA'ya 61 px, diğer sembollere ≥ 350.5 px |
| Yelkovan İğne | boy 529 px, en geniş 26 px; glife 30 px, CANCER_LIBRA'ya 61 px, diğer sembollere ≥ 350.5 px |
| Yelkovan Yaprak | boy 522 px, en geniş 64 px; glife 37 px, CANCER_LIBRA'ya 61 px, diğer sembollere ≥ 342.5 px |

Kapılar (tek betik `scripts/yeni_poster_saat/saat_uret.py`, PASS/FAIL): 8/8 çıktı PASS. Eşikler: boşluk ≥ 24 px, kenar ≥ 30 px
(kapak_v1 QC eşikleri); bantlanma eşikleri onaylı kapaktan ölçüldü (aynı ölçüm onaylı kapakta adım 0.551, std 0.444; ±%10).
Öz-test (`--oz-test`) 5/5: bilinen PASS 2 (onaylı kapak zemini, üretim), bilinen FAIL 3 (bantlı zemin, glife değen yelkovan, çakışan semboller).

Göz kontrolü (1:1 kırpım): orta glif büyütmeden dolayı hafif yumuşak (kaynak 190 px). Köşeler siyaha çok yakın (navy_glow, kapakla aynı).
En geniş sembol CANCER_CANCER temiz. Köşe zemininde bant görülmedi.

## 4. Açık riskler / öneriler (kanıtlı)

- **Orta glif çözünürlüğü:** 2000'lik posterden 2.947 kat büyütme. Asıl 7200x10800 poster (`POSTER78_CHATGPT_7200x10800_20261008`) aynı glifi ~3.6 kat büyük verir (büyütme ~0.8, yani küçültme). Mevcut iş akışlarından hiçbiri bu dosyayı dala indirmiyor; yeni iş akışı bu görevin kapsamı dışında.
- **Drive'a yazım yapılamadı:** OFIS'e daldan dosya kopyalayan mevcut iş akışı yok (drive-dosya-yukle yalnız TEMP/DENETIM_*, drive-dala-al kapalı). Çıktılar oturum klasöründe (aşağıda).
- Yelkovan 2. denemede 1 değişiklikle çözüldü; deneme sayısı 2/2.

## 5. Dosyalar

- Betikler: `scripts/yeni_poster_saat/saat_uret.py` (üretim + kontrol + öz-test), `scripts/yeni_poster_saat/pafta.py`.
- Ortam: Pillow 11.0.0, numpy 2.1.3, scipy 1.14.1, opencv-python-headless 4.10.0.84 (sosyal-kapak.yml ile aynı). Kare 4 çıktı ~28 s.
- Çıktılar (oturum klasörü `cikti2/`, Drive'a yazılmadı): 8 tam boy JPG (q95, 4:4:4), 8 yarım boy, `PAFTA_YELKOVAN_3_BICIM.jpg`, `PAFTA_KARE_DIKDORTGEN.jpg`, iki ölçüm JSON.

| Çıktı | sha256 |
|---|---|
| SAAT_CANCER_3000x3000_YELKOVANSIZ.jpg | 71f597d8e87322d45965d1592219fcc349e0fba19af9c4d9dd59b2fd025a0e3e |
| SAAT_CANCER_3000x3000_YELKOVAN_HALKA_CANCER_LIBRA.jpg | 75bf46509ad8af354c95d1f73b1bf70d4ef34b1eebef54316c2892ce85d21d46 |
| SAAT_CANCER_3000x3000_YELKOVAN_IGNE_CANCER_LIBRA.jpg | 32dd270b077756b950766081b17061e28fbf50d79ba01a1f0fd9d4e74ba9f70b |
| SAAT_CANCER_3000x3000_YELKOVAN_YAPRAK_CANCER_LIBRA.jpg | af0e1c6542c0f3766c8e0ca3b2a06ca923001a14af9c41ec852972a030a3c5aa |
| SAAT_CANCER_3000x4000_YELKOVANSIZ.jpg | 2a09060f3299c606a46130f77b9683a6ac7b5101a1434c2523f2094c2321c9c9 |
| SAAT_CANCER_3000x4000_YELKOVAN_HALKA_CANCER_LIBRA.jpg | 4e4a912193952677fa53243f2ac1b3bcb2780dea91fab9e4b25fb272152dafad |
| SAAT_CANCER_3000x4000_YELKOVAN_IGNE_CANCER_LIBRA.jpg | 3665c3d93af9b29bffc83d82962728e16e4c9dc372657e1525a2d8b171d82ebb |
| SAAT_CANCER_3000x4000_YELKOVAN_YAPRAK_CANCER_LIBRA.jpg | 8ef6aa980933a045295390b39ff0f39c5784604eb49941f93a9dc98e279febbe |
| PAFTA_YELKOVAN_3_BICIM.jpg | 75b26f10409710e22bb50a2bebb7b512fb5bdf12bfec76bc8bba432b711857c2 |
| PAFTA_KARE_DIKDORTGEN.jpg | 161ac44ed85164a308163e9e50dd82188cc8781275ba26f7aa89f6940f330456 |

Yeniden üretim: `pin78-girdi` iş akışını 12 Cancer çiftiyle koş, `POSTER_<CIFT>.jpg` dosyalarını bir klasöre al, sonra
`python saat_uret.py --posterler DIR --cikti OUT` (kare) ve `--boy 4000` (3:4), `python pafta.py --cikti OUT`.
