# Çeviri güncelleme (ceviri-guncelle.yml)

Yayındaki 78 çift poster ve 36 çift dijitalin yalnız 9 dildeki çeviri açıklaması: cümle düzeltmeleri + İngilizce metindeki ürün linkleri. Canlıya yazım onayı YOK (30 Ara 2026); her `yaz` ve `geri` koşusu Serdar'ın onayını ister.

1. `prova` (salt okuma): canlı metnin plandaki eski metinle aynı olduğunun ilk ölçümüdür. PASS değilse yazım yok.
2. `yaz`, grup `poster_deneme` (tek ilan). Canlı sayfaya bakılır. Çevirilere daha önce link yazılmadı: Etsy'nin link satırlarını değiştirip değiştirmediği bu ilanda ölçülür. Tam geçmeden öbür gruplara geçilmez.
3. `yaz`, grup `poster`; sonra `dijital_deneme`, `dijital`. `poster_son` (15 eski renkli) ancak o ilanlar yenilenip ayrı okuması geçtikten sonra.
4. Her yazımdan sonra ayrı koşuda `kontrol`. Çıktıdaki `SONRA/` klasörü o ilanların yeni yedeğidir.

- İstek (sahte mağaza ölçümü): ilan başına 20 + grup başına 2. 78 poster 1.566, 36 dijital 724; `prova` ve `kontrol` grup başına 2'şer.
- Eski metinler Drive `TEMP/CEVIRI_GUNCELLE/YEDEK/<ilan>.json`; koşudan önceki hâl ayrıca `<koşu>/ONCE/`.
- Geri dönüş sırası: önce bu aracın `geri`'si, sonra gerekirse `cift-poster-toplu` / `dijital-cift-toplu` / tek ilan aracının `geri`'si. Sıra ters olursa öbür araç yazmadan durur. Çeviriler değiştikten sonra o araçların `kontrol hedef=yeni` sonucu `aciklama_<dil>` farkı verir; bu ilanlarda canlı kontrol bu araçladır.
- Bilinen sınır: Etsy metni değiştirir VE koşu aynı ilanın ortasında koparsa `geri` o ilanı tanımaz; eski metin YEDEK dosyasından elle konur. Tek ilanlık deneme temiz geçerse bu durum oluşmaz.
- Onay metninde açıkça yazılır: ilan sayısı, 9 dilde link bölümü, dijitaldeki altı dilin ilk cümle değişikliği.
- Metin değişecekse plan özetleri yeniden kurulur ve metin yeniden incelenir; özetler elle düzenlenmez.
