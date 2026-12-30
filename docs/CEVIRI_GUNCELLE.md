# Çeviri güncelleme (ceviri-guncelle.yml)

Yayındaki 78 çift poster ve 36 çift dijitalin yalnız açıklaması. 9 çeviride: cümle düzeltmeleri + İngilizce metindeki ürün linkleri. 78 posterde ayrıca 10 dilde, **İngilizce dahil**, teslimat bölümünün sonuna "Need it by a date? Message us before you order." satırı. Dijitalin İngilizcesine dokunulmaz. Canlıya yazım onayı YOK (30 Ara 2026); her `yaz` ve `geri` koşusu Serdar'ın onayını ister.

1. `prova` (salt okuma): canlı metnin plandaki eski metinle aynı olduğunun ilk ölçümüdür. PASS değilse yazım yok.
2. `yaz`, grup `poster_deneme` (tek ilan). Canlı sayfaya İngilizce ve en az bir çeviride bakılır. Çevirilere daha önce link yazılmadı: Etsy'nin link satırlarını değiştirip değiştirmediği bu ilanda ölçülür. Tam geçmeden öbür gruplara geçilmez.
3. `yaz`, grup `poster`; sonra `dijital_deneme`, `dijital`. `poster_son` (15 eski renkli) ancak o ilanlar yenilenip ayrı okuması geçtikten sonra.
4. Her yazımdan sonra ayrı koşuda `kontrol`. Çıktıdaki `SONRA/` klasörü o ilanların yeni yedeğidir.

- İstek (sahte mağaza ölçümü): poster başına 22, dijital başına 20, grup başına 2. 78 poster 1.722, 36 dijital 724; `prova` ve `kontrol` grup başına 2'şer.
- Eski metinler Drive `TEMP/CEVIRI_GUNCELLE/YEDEK/<ilan>.json`; koşudan önceki hâl ayrıca `<koşu>/ONCE/`.
- Geri dönüş sırası: önce bu aracın `geri`'si, sonra gerekirse `cift-poster-toplu` / `dijital-cift-toplu` / tek ilan aracının `geri`'si. Sıra ters olursa öbür araç yazmadan durur. Metinler değiştikten sonra o araçların `kontrol hedef=yeni` sonucu `aciklama` ve `aciklama_<dil>` farkı verir; bu ilanlarda canlı kontrol bu araçladır.
- Bilinen sınır: Etsy metni değiştirir VE koşu aynı ilanın ortasında koparsa `geri` o ilanı tanımaz; eski metin YEDEK dosyasından elle konur. Tek ilanlık deneme temiz geçerse bu durum oluşmaz.
- Yazımdan sonra hazırlık süresi, kargo, fiyat, bölüm ve benzeri alanların da aynı kaldığı ölçülür (ek istek yok). `alan_...` farkıyla duran ilan yeniden koşulmaz, başka gruba geçilmez: bu farkı araç geri almaz, Serdar'a yazılır. Tek ilanlık denemede canlı sayfadaki teslim tarihine de bakılır.
- "Need it by a date?" satırı için Serdar kararı henüz yok (30 Ara, Merkez istedi); yazım onayında sorulur.
- Onay metninde açıkça yazılır: ilan sayısı, **78 posterde İngilizce metnin de değiştiği**, 9 dilde link bölümü, dijitaldeki altı dilin ilk cümle değişikliği.
- İngilizce metin ilanın kendi kaydına yazılır (updateListing taslağı yayına alır): araç yazmadan hemen önce durumu ve metni yeniden okur, ilan yayında değilse hiçbir şey yazmaz.
- Metin değişecekse plan özetleri yeniden kurulur ve metin yeniden incelenir; özetler elle düzenlenmez.
