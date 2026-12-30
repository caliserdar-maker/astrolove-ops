# Çeviri ve metin güncelleme (ceviri-guncelle.yml)

Yayındaki 78 çift poster ve 36 çift dijitalin açıklaması, **İngilizce dahil 10 dilde**, ve posterlerde sipariş kutularının yönergesi. Başka alan yazılmaz. Canlıya yazım onayı YOK (30 Ara 2026); her `yaz` ve `geri` koşusu Serdar'ın onayını ister.

| Ne | Nerede | Kaynak |
|---|---|---|
| Çeviri cümle düzeltmeleri (1-19) + 9 çeviride ürün linkleri | 114 ilan | çeviri kontrolü, 30 Ara |
| 20: "Need it by a date? ..." satırı; 21: A4'ün ABD'ye Etsy tahmininden geç varabileceği; 22: isimde 11 karakter, boşluk dahil; ilk cümle "PRINTED POSTER, shipped to you unframed." | 78 poster | müşteri okuması, 30 Ara |
| Kutu yönergesi: yayındaki dijital kardeşin yönergesiyle aynı. Kutu adı, sınırı ve sırası değişmez, sipariş sistemi ada bakar | 78 poster | aynı |
| 23: "for our Etsy shop" yerine "for our shop" | 114 ilan | aynı |
| 24: ilk cümle "PERSONALIZED DIGITAL FILE, made for your order. ..." | 36 dijital | aynı |

20-24, ilk cümle ve kutular için Serdar kararı henüz yok (Merkez istedi); yazım onayında açıkça söylenir.

1. `prova` (salt okuma): canlı metnin ve kutuların plandaki eski hâlle aynı olduğunun ilk ölçümüdür. PASS değilse yazım yok.
2. `yaz`, grup `poster_deneme` (tek ilan). Canlı sayfaya İngilizce ve en az bir çeviride bakılır, teslim tarihine de. Çevirilere daha önce link yazılmadı: Etsy'nin link satırlarını değiştirip değiştirmediği bu ilanda ölçülür. Tam geçmeden öbür gruplara geçilmez.
3. `yaz`, grup `poster`; sonra `dijital_deneme`, `dijital`. `poster_son` (15 eski renkli) o ilanların yenilenmesi ayrı okumadan geçince.
4. Her yazımdan sonra ayrı koşuda `kontrol`. Çıktıdaki `SONRA/` klasörü o ilanların yeni yedeğidir.

- İstek (sahte mağaza ölçümü): poster başına 24, dijital başına 22, grup başına 2. 78 poster 1.878, 36 dijital 796; `prova` ve `kontrol` grup başına 2'şer.
- Eski metinler Drive `TEMP/CEVIRI_GUNCELLE/YEDEK/<ilan>.json`; koşudan önceki hâl (kutular dahil) ayrıca `<koşu>/ONCE/`. Kutuların eski yönergesi plandaki `kutu` bölümündedir.
- Geri dönüş sırası: önce bu aracın `geri`'si, sonra gerekirse `cift-poster-toplu` / `dijital-cift-toplu` / tek ilan aracının `geri`'si. Sıra ters olursa öbür araç yazmadan durur. Bu yazımdan sonra o araçların `kontrol hedef=yeni` sonucu açıklama ve kutu farkı verir; bu ilanlarda canlı kontrol bu araçladır.
- İngilizce metin ilanın kendi kaydına yazılır (updateListing taslağı yayına alır): araç yazmadan hemen önce durumu ve metni yeniden okur, ilan yayında değilse hiçbir şey yazmaz.
- Yazımdan sonra hazırlık süresi, kargo, fiyat, bölüm ve benzeri alanların da aynı kaldığı ölçülür (ek istek yok). `alan_...` farkıyla duran ilan yeniden koşulmaz, başka gruba geçilmez: bu farkı araç geri almaz, Serdar'a yazılır.
- Bilinen sınır: Etsy metni değiştirir VE koşu aynı ilanın ortasında koparsa `geri` o ilanı tanımaz; eski metin YEDEK dosyasından elle konur. Tek ilanlık deneme temiz geçerse bu durum oluşmaz.
- Kutu yönergesi tanınmaz hâldeyse `geri` metinleri yine geri alır, kutuya dokunmaz ve `siparis_kutulari` farkıyla bildirir; kutu panelden elle düzeltilir.
- A4 cümlesi (21) geçici çözümdür: sayfadaki teslim tarihi A4 için değişmez. Boy başına ayrı hazırlık süresi ayrı iştir, denenmedi.
- Onay metninde açıkça yazılır: ilan sayısı, İngilizce metnin de değiştiği, poster kutu yönergeleri, 9 dilde link bölümü, dijitalin ilk cümlesi.
- Çizim beyanı cümlesi ("Every fusion symbol ...") değişmez: `etsy_common.ARTWORK_NOTE_CERCEVESIZ` kapısı kelimesi kelimesine arar.
- Metin değişecekse plan özetleri yeniden kurulur ve metin yeniden incelenir; özetler elle düzenlenmez.
