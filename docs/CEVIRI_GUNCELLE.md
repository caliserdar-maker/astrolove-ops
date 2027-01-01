# Çeviri ve metin güncelleme (ceviri-guncelle.yml)

Yayındaki 78 çift poster ve 36 çift dijitalin açıklaması, **İngilizce dahil 10 dilde**, posterlerde sipariş kutularının yönergesi ve **21 posterde başlık + 13 etiket**. Başka alan yazılmaz. 78 poster için yazım sözü: Serdar 1 Oca 2027 23:29 "kafa yettiği kadar yapılır, onun onayını da ver"; her `yaz` ve `geri` koşusu Serdar'ın onayını ister.

| Ne | Nerede | Kaynak |
|---|---|---|
| Yeni başlık, 13 etiket, ilk paragraf (`ceviri_guncelle_ust.json`) | 21 poster (7 arama x 3), 10 dil | 30 günlük plan; Serdar 30 Ara 21:45 "Tamam hazırsa kabul", 31 Ara 00:46 "Evet, 7 aramayla yaz" |
| 25: ilk cümle "... zodiac couple print, personalized with two names. PRINTED POSTER, shipped to you unframed." Başlık ve etiket aynı kalır | 57 poster (27 kıyas + 15 korunan + 15 araması bulunamayan) | aynı planın 8. bölümü |
| Çeviri cümle düzeltmeleri (1-19) + 9 çeviride ürün linkleri | 114 ilan | çeviri kontrolü, 30 Ara |
| 20: "Need it by a date? ..." satırı; 21: A4'ün ABD'ye Etsy tahmininden geç varabileceği; 22: isimde 11 karakter, boşluk dahil | 78 poster | müşteri okuması, 30 Ara |
| Kutu yönergesi: yayındaki dijital kardeşin yönergesiyle aynı. Kutu adı, sınırı ve sırası değişmez, sipariş sistemi ada bakar | 78 poster | aynı |
| 26: "Fill in all three boxes: ..." (mesaj kutusu zorunlu; burç adı isteyen ne yazar, hazır mesaj). Cümle yayındaki dijital kardeşinkiyle aynı; Almancada 2. düzeltmenin yerine geçti | 78 poster, 10 dil | anlaşılırlık denetimi, 31 Ara (Merkez istedi) |
| 27: takvim linkinde "(printable PDF)"; 9 dildeki etiketi plandaki `etiket` bölümünde | 78 poster, 10 dil | aynı |
| 23: "for our Etsy shop" yerine "for our shop" | 114 ilan | aynı |
| 24: ilk cümle "PERSONALIZED DIGITAL FILE, made for your order. ..." | 36 dijital | aynı |

20-24, 26, 27 ve kutuları Merkez istedi; bunlar GitHub onayından önce Serdar'a tek tek söylenir.

1. `prova` (salt okuma): canlı metnin ve kutuların plandaki eski hâlle aynı olduğunun ilk ölçümüdür. PASS değilse yazım yok.
2. `yaz`, grup `poster_deneme` (tek ilan, 21'den biri: Kova-Oğlak, 4570126104). Başlık ve etiketler de gözle kontrol edilir. Canlı sayfaya İngilizce ve en az bir çeviride bakılır, teslim tarihine de. Çevirilere daha önce link yazılmadı: Etsy'nin link satırlarını değiştirip değiştirmediği bu ilanda ölçülür. Gruplar ayrı ayrı yazılırsa tam geçmeden öbür gruplara geçilmez (tek onaylı `poster_hepsi` için 3. maddeye bak).
3. `poster_yeni` (20) ve `poster_kalan` (57) için **ikisinin de** `prova`sı PASS olmadan hiçbirinin yazımı başlamaz; sonra ikisi **aynı gün** yazılır (30 günlük kıyas aynı gün başlar). `poster_hepsi` hak yetmeyince iki güne bölünür: başlığı değişen 21 ilan ilk gün biter, hangi ilanın hangi gün yazıldığı koşu çıktısındaki `RAPOR.json`'dadır ve 30 günlük kıyasa işlenir. **Tek onay (Serdar 1 Oca 2027 22:25 "Evet", 23:29 "kafa yettiği kadar yapılır"):** grup `poster_hepsi`, aynı 78 ilan aynı sırayla (önce Kova-Oğlak, sonra 20, sonra 57). Hepsinin provası geçmeden hiçbirine yazılmaz; her ilan geri okunur, ilk farkta koşu durur; kalan hak 80'in altına inince yarım ilan bırakmadan durur (koşu kırmızı biter, `KOTA YETMEDI`), yeni koşu ve yeni onayla kaldığı yerden sürer. Biten ilan sonraki koşuda yalnız provada okunur, ek hak harcamaz. Koşu hakkı ~80'e kadar kullanır: aynı gün `geri` için hak kalmayabilir. İlk ilanın canlı sayfasına yazım sürerken bakılır (koşu beklemez; sayfa kötüyse koşu iptal edilir, yarım kalan ilan `geri` ya da yeni `yaz` ile tamamlanır). `geri`den sonra yeniden `yaz`dan önce `kontrol hedef=eski` PASS görülür. `dijital_deneme` ve `dijital` kapalıdır (plandaki `bekle`): 3 Şubat 2027 kararından sonra, ilk cümle planın 8. bölümüne göre yeniden kurulup incelenince açılır.
4. Her yazımdan sonra ayrı koşuda `kontrol`. Çıktıdaki `SONRA/` klasörü o ilanların yeni yedeğidir.

- İstek (sahte mağaza ölçümü): poster başına 24, dijital başına 22, grup başına 2. 78 poster 1.878, 36 dijital 796; `prova` ve `kontrol` grup başına 2'şer.
- Eski metinler Drive `TEMP/CEVIRI_GUNCELLE/YEDEK/<ilan>.json`; koşudan önceki hâl (kutular dahil) ayrıca `<koşu>/ONCE/`. Kutuların eski yönergesi plandaki `kutu` bölümündedir.
- Geri dönüş sırası: önce bu aracın `geri`'si, sonra gerekirse `cift-poster-toplu` / `dijital-cift-toplu` / tek ilan aracının `geri`'si. Sıra ters olursa öbür araç yazmadan durur. Bu yazımdan sonra o araçların `kontrol hedef=yeni` sonucu açıklama ve kutu farkı verir; bu ilanlarda canlı kontrol bu araçladır.
- İngilizce metin ilanın kendi kaydına yazılır (updateListing taslağı yayına alır): araç yazmadan hemen önce durumu ve metni yeniden okur, ilan yayında değilse hiçbir şey yazmaz.
- Yazımdan sonra hazırlık süresi, kargo, fiyat, bölüm ve benzeri alanların da aynı kaldığı ölçülür (ek istek yok). `alan_...` farkıyla duran ilan yeniden koşulmaz, başka gruba geçilmez: bu farkı araç geri almaz, Serdar'a yazılır.
- Bilinen sınır: Etsy metni değiştirir VE koşu aynı ilanın ortasında koparsa `geri` o ilanı tanımaz; eski metin YEDEK dosyasından elle konur. Tek ilanlık deneme temiz geçerse bu durum oluşmaz.
- Kutu yönergesi tanınmaz hâldeyse `geri` metinleri yine geri alır, kutuya dokunmaz ve `siparis_kutulari` farkıyla bildirir; kutu panelden elle düzeltilir.
- A4 cümlesi (21) geçici çözümdür: sayfadaki teslim tarihi A4 için değişmez. Boy başına ayrı hazırlık süresi ayrı iştir, denenmedi.
- Onay metninde açıkça yazılır: ilan sayısı, 21 ilanda başlık + etiketin, hepsinde İngilizce metnin de değiştiği, poster kutu yönergeleri, üç kutu cümlesi (26), takvim linkinde "(printable PDF)" (27), 9 dilde link bölümü.
- 27 yalnız 78 posterdedir. Aynı link 78 çift dijital ve 24 tek burçta hâlâ PDF'siz; 36 dijitale 3 Şubat'taki yeniden kurmada eklenir.
- 21 posterde plan özeti başlık + etiketler + açıklamayı birlikte taşır: üçünden biri elle değişmişse o gruba hiç yazılmaz. Eski İngilizce etiketler plan tablosundan alındı (`21_ilan_eski_yeni.csv`); canlıyla aynı olduğu ilk `prova`da ölçülür.
- "Papierhochzeit" gibi kâğıt yıldönümü adı yalnız ilk yıl anlamına geldiği dillerde (de, es, it, pl, ja) kullanıldı; fr, nl, sv, ru'da "ilk evlilik yıldönümü için kâğıt hediye" yazıldı.
- Çizim beyanı cümlesi ("Every fusion symbol ...") değişmez: `etsy_common.ARTWORK_NOTE_CERCEVESIZ` kapısı kelimesi kelimesine arar.
- Metin değişecekse plan özetleri yeniden kurulur ve metin yeniden incelenir; özetler elle düzenlenmez.
- 21 posterin 7 araması (3'er ilan): anniversary print, wedding gift print, custom couple print, 1st anniversary gift, paper anniversary gift for him, engaged couple gift, couple bedroom wall art.
