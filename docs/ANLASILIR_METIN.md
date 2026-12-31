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
