# Müşteri okuması düzeltmeleri (musteri-duzelt.yml)

**DURUM (30 Ara 2026): 4 ilan YAZILDI ve depo canlıyla eşitlendi.** Basılı takvim koşu 52803116162, iki set + dijital takvim koşu 52804362264; ikisi de Serdar onaylı, PASS. Sonraki `kuru` (52805121416) üç ilanda kalan iş yok dedi. `ayposteri`, `tutulma`, `anailan` yazılmadı. Basılı takvimin yeni 10. görseli Drive GALERI/basilitakvim/basili_10.jpg dosyasıdır; `set_takvim.json` özeti onu gösterir, ilk taslak klasöründeki `ilan_10.jpg` eski görseldir.

Yayındaki 7 ilanda belirli açıklama cümleleri, kutu yönergesi ve iki ilanda tek galeri görseli (30 Ara 2026). Yazım onayı YOK; her `yaz` ve `geri` Serdar'ın "evet"ini ve GitHub onayını ister.

1. `kuru`, `basilitakvim` (salt okuma): canlı metnin plandaki eski metinle aynı olduğunun ilk ölçümü. PASS değilse yazım yok.
2. `yaz`, `basilitakvim` + `MUSTERI_DUZELT_YAZ`. Canlı sayfaya bakılır.
3. `kuru`, sonra `yaz`, `set_ve_dijital`. Canlı sayfalara bakılır, ayrı `kuru` koşusunda kalan iş boş çıkmalı.
4. `ayposteri`, `tutulma`, `anailan` planda `kapali`: Serdar'ın ayrı "evet"iyle plandan kaldırılır.

- Koşu yarım kalırsa aynı komut kaldığı yerden sürer. Görsel kaydı galeri aracıyla ortaktır (Drive GALERI/DURUM).
- Yazımdan sonra, 2 ve 3'ün İKİSİ de bitince tek commit: `set_takvim`, `set_ikili`, `set_uclu`, `dijital_takvim` planları, `scripts/siparis_yeni/ozel.py` TAKVIM_SORU ve eski metni arayan testler (test_set_ilan_takvim, test_ilan_link_ekle, test_set_ilan_ac, test_ozel). İki takvimin kutusu ortak olduğu için arada eşitlenmez. Sipariş üretimi yönergeye bakmaz, arada etkilenmez.
- Drive'daki eski `ilan_10.jpg` ve `ilan_05.jpg` silinmez ve üstüne yazılmaz: geri dönüş onları ister.
- Plandaki yeni görsel özetleri Drive'a yüklenen asıl dosyalarındır; proje klasöründeki kopyaların baytı farklı, pikselleri aynıdır.

## İsimli iki takvim (1 Ocak 2027, `isimli_takvim`)

Kişiye özel basılı ve dijital 2027 takvimin 20 iç görseli (basılı 2-8 ve 10; dijital 2-12 ve 14), 6 alt metni ve sipariş kutusundaki üç örnek (Olivia, August 10 · Liam, March 8 · Leo, Pisces) değişir. Başlık, açıklama, kapak, öbür görseller, fiyat ve soruların kendisi değişmez. Serdar'ın yazım sözü: 1 Ocak 2027 19:53 "evet" (yeni kapaklardan hemen sonra).

1. Yeni görseller Drive GALERI/isimli_takvim; eskiler ürünlerin kendi klasörlerinde, silinmez.
2. Kapak numarası planda boştur: araç onu magaza-kapak kaydından (Drive MAGAZA_KAPAK/KAYIT.json) okur. Plandaki kapak (`kapak_sha`) yazılmadan `yaz` çalışmaz; `kuru` çalışır. Kapak sonradan magaza-kapak ile yeniden yazılır ya da geri alınırsa iş kilitlenmez; panelden elle değişirse durur.
3. `kuru`, `isimli_takvim`: çıktıdaki `TABLO_isimli_*.jpg` Etsy'deki bugünkü görseli, bizdeki eski dosyayı ve yeni görseli yan yana gösterir; 20 satırın hepsine bakılır.
4. `yaz`, `isimli_takvim` + `MUSTERI_DUZELT_YAZ`, tek onay. Olağan ~149, başlarken en az 417 hak (sahte mağaza ölçümü). Sonra iki canlı sayfa: görseller, kutu örnekleri ve dijitalde teslimat yazısı ("Made-to-order" kalmalı; "Instant Download" olursa dur, Serdar'a yaz).
5. Yazımdan sonra magaza-kapak `kontrol` bu iki ilanda "öteki görseller" ve "kutular" farkı gösterir: beklenen. Eski `basilitakvim`, `dijitaltakvim` ve `set_ve_dijital` anahtarları bir daha koşulmaz.
6. Yazımdan sonra `set_takvim.json`, `dijital_takvim.json` ve `dijital_takvim_yeni.json` görsel, alt metin ve kutu örnekleri canlıyla eşitlenir; `scripts/siparis_yeni/ozel.py` TAKVIM_SORU de aynı commit'te bakılır.
