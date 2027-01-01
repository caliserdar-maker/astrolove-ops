# Anlaşılır metin düzeltmesi (anlasilir-metin.yml)

Yayındaki 34 anlık üründe tek yazım. Başlık, etiket, fiyat, film değişmez. Her `yaz` ve `geri` GitHub onayı ister. Serdar'ın onayları (TR saati):

| Ne | Onay |
|---|---|
| 21 ilanın açıklamasında belirli cümleler; Venüs-Mars ve Yükselen'in indirme dosyaları | 31 Ara 2026 23:03 "ok" |
| Barış Anlaşması'nın ilk paragrafı | 31 Ara 23:19 "Evet" |
| Satürn, Gök Metro, Merkür kapağı; Satürn ve Eklips Kasası'nın indirme dosyaları; 23 ilana "• Written in English."; Aynı Ay, Tutulma ve Merkür'de "This printable kit" yerine "This kit" | 1 Oca 2027 00:08 "Evet" |
| Ay Posteri, Tutulma, Venüs-Mars ilan metninden "checked / compared" iddiaları çıkar (kaynak adları ve atıf kalır, kitaplara dokunulmaz) | 1 Oca 2027 00:10 "Ok" |

Planlar: `anlasilir_metin.json` (22 ilanın metni, iki ilanın dosyaları) ve `anlasilir_metin_ek.json` (paket `dosya_kapak`: üç kapak, Satürn ve Eklips dosyaları; paket `ingilizce`: 12 ilanın dil satırı; öbür 11'i temel planda). İki paket de `acik` listesinde.

## Sıra

1. `kuru`, `hepsi` (salt okuma, 44 istek): canlı metin, çeviri, dosya ve kapak numaralarının, ayrıca Drive'daki dosya özetlerinin ilk ölçümü. PASS değilse yazım yok.
2. `yaz`, `saturndefteri` + `ANLASILIR_METIN_YAZ` (olağan 73 istek, başlarken en az 264). Canlı sayfaya gözle bakılır: metin, kapak, 5 dosya adı. Kapak üstüne yazma 1. sırada bu araçla ilk kez burada denenir.
3. `yaz`, `kalan` + `ANLASILIR_METIN_YAZ` (olağan 737 istek, başlarken en az 1.039): 33 ilan, tek onay; kapaklı ve dosyalı ilanlar sonda. Satürn'ün işi bitmemişse betik hiçbir şey yazmaz.
4. `kuru`, `hepsi` (44): kalan iş boş çıkmalı. Canlı sayfalara örnekle bakılır, üç kapağın hepsine bakılır.

Toplam ~898 istek, 2 GitHub onayı. Sayılar sahte mağazada ölçüldü; gerçek koşu ölçümü yalnız metin 16 (52804362264) ve dosya 33 (52807014366), kapağınki yok.

## Girdiler (Drive ASTROLOVE/TEMP)

Yeniler ANLASILIR_METIN/<urun>. Bugünküler: DIJITAL_ILAN_venusmars/YENI/DOSYA + GALERI/venusmars, DIJITAL_ILAN_yukselen/DOSYA, DIJITAL_ILAN_saturndefteri/DOSYA + GORSEL, DIJITAL_ILAN_eklipskasasi/DOSYA, DIJITAL_ILAN_gokmetro ve _merkur/YENI/GORSEL. Hiçbiri silinmez: geri dönüş ister.

## Sınırlar

- Betik başlarken bütün ilanların olağan harcaması + en pahalı ilanın en kötü hali + 10 arar; her ilandan önce de o ilanın en kötü hali + 10. İlan yarım kalmaz. Etsy her ilanda uzun süre eski hali gösterirse hak yetmeyebilir: koşu iki ilan arasında durur, kalanlar için ek onay gerekir.
- Koşu yarım kalırsa aynı komut kaldığı yerden sürer. Arada satış olursa stok sayısı değişir ve koşu "geri okuma FAIL" ile durur: yazım yapılmıştır, yeniden koşulur.
- Dosya yüklemesi hep reddedilirse ilanda en az 4 dosya kalır. Önce `yaz` yeniden koşulur. Yükselen'de 2. ve 5. dosya aynı olduğu için `geri` bu yarım halden dönemeyebilir (aynı dosya iki kez yüklenmez); o zaman logda adı yazan eksik dosya Etsy panelinden elle yüklenir ve kayıt elle düzeltilir.
- Kapak yalnız bilinen görsel numarasıyla değişir (`kapak_no`, yazımdan sonra kayıttaki numara). Başka iş kapağı değiştirdiyse DUR, `hepsi` ve `kalan` da durur. Çare: o ilanın `gorsel` ve `kapak_no` satırları ek plandan çıkarılır (ayrı commit); öbür ilanlar yürür, başka işin kapağına dokunulmaz. Bu çare yalnız o ilanın işi yarım değilken geçerlidir; yarımsa önce aynı mod bitirilir.
- Bir paketi kapatmak (adını `acik` listesinden silmek) yalnız yazımdan önce ya da `geri` bittikten sonra yapılır: kapalı paket geri de alınmaz. Yarım kalmış iş varken kapatılırsa betik DUR verir.
- Kayıt Drive ANLASILIR_METIN/DURUM; `galeri` aracının GALERI/DURUM kaydı kullanılmaz (oradaki Venüs-Mars kaydı 30 Aralık dosyalarını "yeni" sayar). Venüs-Mars dosyaları bundan sonra `galeri` ile yazılmaz: plan ve kayıt önce güncellenmeli.
- Kayıt Drive'dan kaybolursa kapaklı ilan "bilinen kapak değil" ile durur: yazım koşusunun logundaki son "DURUM.json" satırı (yoksa koşu klasöründeki `SONRA.json`dan kapak numarası) geri konur.
- `ilan_kapisi` bu ürünleri tanımaz (yalnız çift poster ve çift dijital), bu yüzden bağlı değildir; kapı canlı metnin birebir özetidir.

## Yazımdan sonra tek commit

- 34 ürünün `dijital_<urun>.json` / `_yeni.json` metni; Venüs-Mars, Yükselen, Satürn, Eklips `dosyalar` listesi; Satürn, Gök Metro, Merkür'ün ilk görseli.
- Gök Metro kapağıyla AYNI commit'te film planının yaması: /mnt/project-files/ilan-videosu/GOK_METRO/uretici/yeni_kapak/gokmetro_film_plani.patch (film testi iki kapağın aynı olmasını ister). Yeni kapak numarası film konusuna yazılır.
- `galeri.json`: Venüs-Mars dosyaları; Merkür `kimlik` listesinin ilk numarası (yeni kapak; GALERI/DURUM/merkur kaydı da), yoksa `galeri` aracı Merkür'de durur.
- `musteri_duzelt.json` içindeki kapalı `ayposteri` ve `tutulma` özetleri (eski metne göre kuruldular).
- Geri Sayım'ın ana planı başlıktaki düz kesme yüzünden ayrıca bekliyor.

## Ayrı grup: `burc` (5 ilan)

Onay: Serdar 1 Oca 2027 08:21 TR "Evet" ("Kedi, Köpek, Kaset, Kutlama ve Geri Sayım'daki küçük söz düzeltmelerini Etsy'ye yazayım mı? ... Büyük yazımlar bittikten sonra, bir GitHub onayıyla"). Başlık, fiyat, görsel değişmez. Plan: `anlasilir_metin_burc.json`.

| İlan | Değişen |
|---|---|
| Kutlama 4652650256, Kedi 4647289776, Köpek 4647293482 | burç tarihi cümlesi |
| Kaset 4652619466 | aynı cümle + 5 indirme dosyası (yalnız 2. sayfadaki söz) |
| Geri Sayım 4647827556 | yalnız 1. dosya (Read Me First, 1. sayfa); araç 5 dosyayı da sırayla yeniden yükler, 4'ü aynıdır |

1. 34 ilanın işi (yukarıdaki sıra) tamamen biter. Betik `kuru`da da `yaz`da da bakar: planı açık ilanlardan birinin metni hâlâ eskiyse ya da dosya/kapak kaydı bitmemişse DUR (sonradan başka işle değişmiş metni yakalamaz; Kaset kendi özetiyle korunur). Son `kuru hepsi` kontrolü burc'dan ÖNCE yapılır: sonrasında 34'ün aracı Kaset'te "farklı" der.
2. `kuru`, `burc`: 16 istek, onay istemez. Kedi ve Köpek'te çeviri olup olmadığının ve Drive'daki dosya özetlerinin ilk ölçümü.
3. `yaz`, `burc` + `ANLASILIR_METIN_YAZ`: olağan 179 istek, başlarken en az 376; tek GitHub onayı, 5 ilan sırayla, ilk hatada durur. Ayrı pilot koşusu yok: araç o güne kadar 34 ilanda çalışmış olur ve Serdar'a "bir GitHub onayıyla" diye sorulup "Evet" alındı. Kedi ve Köpek bu araçtaki ilk fiziksel ilanlar: koşudan sonra önce Kedi'nin sayfasına bakılır. Koşu sırasında bu ilanlardan satış olursa stok sayısı değişir, koşu durur ve kalanlar için ikinci onay gerekir.
4. `kuru`, `burc` (16): kalan iş boş. Beş canlı sayfaya bakılır.

Başka iş (ör. ilan link satırları) bu 5 ilanın açıklamasını burc'dan önce değiştirirse özet tutmaz, koşu hiçbir şey yazmadan durur: önce burc yazılır ya da plan yenilenir.

Toplam ~211 istek (sahte mağaza ölçümü). Geri dönüş: `geri`, `burc`; 34'ün işi geri alınacaksa önce bu geri alınır.
Yeni dosyalar Drive ANLASILIR_METIN/kaset ve /gerisayim; bugünküler DIJITAL_ILAN_kaset/DOSYA ve DIJITAL_ILAN_gerisayim/YENI/DOSYA.

Yazımdan sonra tek commit: `set_kedi.json` ve `set_kopek.json` (iki açıklama alanı), `dijital_kutlama.json`, `dijital_kaset.json` / `_yeni.json` metni; `dijital_kaset.json` ve `dijital_gerisayim_yeni.json` `dosyalar` listesi.
