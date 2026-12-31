# Anlaşılır metin düzeltmesi (anlasilir-metin.yml)

Yayındaki 22 anlık üründe açıklamanın belirli cümleleri; Venüs-Mars ve Yükselen'de ayrıca indirme dosyaları (Serdar 31 Ara 2026 23:03 TR "ok"; Barış Anlaşması 23:19 "Evet"). 11 ilana, eksik olan "• Written in English." satırı da eklenir (saturndefteri, dogumgunu, dogumayi, ayabirlikte, misafiryildiz, gokmetro, venusgulu, takimyildiz, ayniay, ayposteri, tutulma); Aynı Ay, Tutulma ve Merkür'de "This printable kit" yerine "This kit" yazılır. **Bu iki ek yukarıdaki iki onayda yoktur: ilk `yaz` koşusundan önce Serdar'a söylenir, cevabı buraya işlenir.** Kapak, başlık, etiket, fiyat değişmez. Yükselen'in ilan metni değişmez. Her `yaz` ve `geri` GitHub onayı ister.

1. `kuru`, `hepsi` (salt okuma, 15 istek): canlı metnin plandaki eski metinle aynı olduğunun, çeviri olmadığının ilk ölçümü. PASS değilse yazım yok.
2. `yaz`, `saturndefteri` + `ANLASILIR_METIN_YAZ` (olağan 17 istek). Canlı sayfaya gözle bakılır, sonuç Serdar'a yazılır.
3. `yaz`, `kalan` + `ANLASILIR_METIN_YAZ`: 21 ilanın metni + iki ilanın dosyaları, tek onay; dosyalı ilanlar sonda. Satürn canlıda yeni metinde değilse betik hiçbir şey yazmaz.
4. `kuru`, `hepsi`: kalan iş boş çıkmalı. Canlı sayfalara örnekle bakılır.

Girdiler (Drive ASTROLOVE/TEMP): yeni dosyalar ANLASILIR_METIN/venusmars ve /yukselen; bugünküler DIJITAL_ILAN_venusmars/YENI/DOSYA + GALERI/venusmars ve DIJITAL_ILAN_yukselen/DOSYA. Hiçbiri silinmez: geri dönüş ister.

- İstek: metin 16 (gerçek ölçüm, koşu 52804362264), dosya 33 (52807014366). Betik başlarken bütün ilanların olağan harcaması + en pahalı ilanın en kötü hali + 10 arar (`kalan` için 681); her ilandan önce de o ilanın en kötü hali + 10. İlan yarım kalmaz. Etsy her ilanda uzun süre eski metni gösterirse hak yetmeyebilir: koşu iki ilan arasında durur, kalanlar için ikinci onay gerekir.
- Koşu yarım kalırsa aynı komut kaldığı yerden sürer. Arada satış olursa stok sayısı değişir ve koşu "geri okuma FAIL" ile durur: yazım yapılmıştır, yeniden koşulur.
- Dosya yüklemesi hep reddedilirse ilanda en az 4 dosya kalır. Önce `yaz` yeniden koşulur. Yükselen'de 2. ve 5. dosya aynı olduğu için `geri` bu yarım halden dönemeyebilir (aynı dosya iki kez yüklenmez); o zaman logda adı yazan eksik dosya Etsy panelinden elle yüklenir ve kayıt elle düzeltilir.
- Kayıt Drive ANLASILIR_METIN/DURUM; `galeri` aracının GALERI/DURUM kaydı kullanılmaz (oradaki Venüs-Mars kaydı 30 Aralık dosyalarını "yeni" sayar). Venüs-Mars dosyaları bundan sonra `galeri` ile yazılmaz: plan ve kayıt önce güncellenmeli.
- Bilerek dokunulmayan cümleler: Ay Posteri "two separate programs", Tutulma "were compared with NASA's", Venüs-Mars "checked against three other calculations". Karar Serdar'ın.
- `ilan_kapisi` bu ürünleri tanımaz (yalnız çift poster ve çift dijital), bu yüzden bağlı değildir; kapı canlı metnin birebir özetidir.
- Yazımdan sonra tek commit: 22 ürünün `dijital_<urun>.json` / `_yeni.json` metni, iki ürünün `dosyalar` listesi, `galeri.json` Venüs-Mars dosyaları, `musteri_duzelt.json` içindeki kapalı `ayposteri` ve `tutulma` özetleri (eski metne göre kuruldular). Geri Sayım'ın ana planı başlıktaki düz kesme yüzünden ayrıca bekliyor.
