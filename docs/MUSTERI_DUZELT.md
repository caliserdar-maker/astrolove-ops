# Müşteri okuması düzeltmeleri (musteri-duzelt.yml)

Yayındaki 7 ilanda belirli açıklama cümleleri, kutu yönergesi ve iki ilanda tek galeri görseli (30 Ara 2026). Yazım onayı YOK; her `yaz` ve `geri` Serdar'ın "evet"ini ve GitHub onayını ister.

1. `kuru`, `basilitakvim` (salt okuma): canlı metnin plandaki eski metinle aynı olduğunun ilk ölçümü. PASS değilse yazım yok.
2. `yaz`, `basilitakvim` + `MUSTERI_DUZELT_YAZ`. Canlı sayfaya bakılır.
3. `kuru`, sonra `yaz`, `set_ve_dijital`. Canlı sayfalara bakılır, ayrı `kuru` koşusunda kalan iş boş çıkmalı.
4. `ayposteri`, `tutulma`, `anailan` planda `kapali`: Serdar'ın ayrı "evet"iyle plandan kaldırılır.

- Koşu yarım kalırsa aynı komut kaldığı yerden sürer. Görsel kaydı galeri aracıyla ortaktır (Drive GALERI/DURUM).
- Yazımdan sonra, 2 ve 3'ün İKİSİ de bitince tek commit: `set_takvim`, `set_ikili`, `set_uclu`, `dijital_takvim` planları, `scripts/siparis_yeni/ozel.py` TAKVIM_SORU ve eski metni arayan testler (test_set_ilan_takvim, test_ilan_link_ekle, test_set_ilan_ac, test_ozel). İki takvimin kutusu ortak olduğu için arada eşitlenmez. Sipariş üretimi yönergeye bakmaz, arada etkilenmez.
- Drive'daki eski `ilan_10.jpg` ve `ilan_05.jpg` silinmez ve üstüne yazılmaz: geri dönüş onları ister.
- Plandaki yeni görsel özetleri Drive'a yüklenen asıl dosyalarındır; proje klasöründeki kopyaların baytı farklı, pikselleri aynıdır.
