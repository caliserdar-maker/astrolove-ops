# Sade metin, dosya ve kapak yazımı (anlasilir-metin.yml)

Yayındaki ürünlerde üç ayrı iş, üç ayrı koşu. Etiket, fiyat, film, seçenek değişmez. Her `yaz` ve `geri` GitHub onayı ister.

| İş (`is`) | Ne yazar | İlanlar |
|---|---|---|
| `dosya` | İndirme dosyaları | Eklips Kasası, Yükselen, Venüs-Mars, Kaset, Geri Sayım (`kalan`); Satürn bitti (koşu 53092002724) |
| `metin` | Bütün başlık + bütün açıklama, ilan başına tek istek | 58 ilan: 48 anlık ürün, 9 kişiye özel ürün (Buluşma, İki Telefon, On İki Ev, iki takvim, Kedi, Köpek, ikili ve üçlü set), Our Chord; Geri Sayım sonda. 13'ünde başlık aynı kalır |
| `kapak` | 1. görsel ve alt metni | Plan BOŞ: 1 Oca 10:49 Serdar "bekle, kapak görsellerinde renkli arka planlar olmalı". Yeni kapaklar beğenilince plana girer; o ana kadar bu iş "planda yok" der ve durur |

Plan: `anlasilir_metin.json` ("metin", "dosya" ve "kapak" bölümü).

Serdar'ın onayları (TR saati): dosyalar Venüs-Mars ve Yükselen 31 Ara 2026 23:03 "ok"; Satürn ve Eklips dosyaları ile üç kapak 1 Oca 2027 00:08 "Evet"; Kaset ve Geri Sayım dosyaları 1 Oca 08:21 "Evet"; yapay zekâ cümlesinin kısa hali 1 Oca 09:28 "ok". Cümle cümle metin yazımı 1 Oca 09:45'te iptal edildi, yerine sade tek metin geldi; sade metinlerin yazımı 1 Oca 10:10 "Evet, yazılsın" (49 ürün; önce 1 ilan, sayfasına bakılır, sonra kalanı); 32 kapağın değişmesi 1 Oca 10:34 "Evet, değişsin" (önce 1 ilan), Buluşma ve On İki Ev kapağı 10:47 "Evet, değişsin", ama 10:49'da durduruldu (renkli arka plan istendi): o asıllar yazılmaz; 9 kişiye özel ilan ve Our Chord metni 1 Oca 10:34 "Evet, yazılsın" (etiket, sipariş kutusu ve görsel bu onayda yok). 31 Ara kapaklarından Gök Metro ve Merkür'ünkü yazılmaz, yerlerine sade kapaklar geldi.

## Sıra

1. `dosya`, `kuru`, `kalan` (salt okuma), sonra `dosya`, `yaz`, `kalan` + `ANLASILIR_METIN_YAZ`. Satürn'ün dosya işi bitmiş sayılır (kaydı Drive'da).
2. `metin`, `kuru`, `hepsi`. PASS değilse yazım yok.
3. `metin`, `yaz`, `saturndefteri`; canlı sayfaya gözle bakılır. Sonra `metin`, `yaz`, `bulusma`: kişiye özel dijitalde müşteri sayfası "Instant Download" demeye dönmemeli (bu yazı yalnız panelde seçilen bir ayara bağlı, API'de görünmüyor). Dönerse `kalan` koşulmaz, Serdar'a sorulur: panelden düzeltilir, öbür üç kişiye özel dijital (İki Telefon, On İki Ev, dijital takvim) plandan çıkarılır. Temizse `metin`, `yaz`, `kalan`: betik ikisi yazılmadan `kalan`ı yazmaz.
4. `metin`, `kuru`, `hepsi`: kalan iş boş çıkmalı; canlı sayfalara örnekle bakılır.
5. Kapaklar plana girince: `kapak`, `kuru`, `hepsi`. PASS değilse yazım yok. Sonra `kapak`, `yaz`, `saturndefteri`; canlı sayfaya bakılır. Sonra `kapak`, `yaz`, `kalan`; `kuru` ile kalan iş boş mu bakılır.

Dosyalar metinden ÖNCE yazılır: yeni metin yeni dosyaları anlatır. Dosyası yenilenecek bir ilanda dosya işi bitmeden betik metin yazmaz (`kuru` uyarı verir). Dosya değişikliğinden vazgeçilirse ürün planın "dosya" bölümünden çıkarılır.

İstekler (sahte mağaza): metin ilan başına 16: Satürn ~17, başlarken en az 63; kalan 57 ilan ~915, başlarken en az 1.074 (hesap); kuru 3; dosya 5 ilan ~301, başlarken en az 469, kuru 36; kapak ilan başına 24: Satürn ~26, başlarken en az 81; 34 kapakta kalan 33 ilan ~796, başlarken en az 1.043 (hesap); kuru 4. Gerçek ölçüm: metin 16 (52804362264), 5 dosya 33 (52807014366), metin + kapak + 5 dosya 65 (53092002724).

## Girdiler (Drive ASTROLOVE/TEMP)

Yeniler ANLASILIR_METIN/<urun>. Bugünküler: DIJITAL_ILAN_venusmars/YENI/DOSYA + GALERI/venusmars, DIJITAL_ILAN_gerisayim/YENI/DOSYA, DIJITAL_ILAN_{yukselen,saturndefteri,eklipskasasi,kaset}/DOSYA; yeni kapaklar ANLASILIR_METIN/KAPAK_RENKLI/kapak_<urun>.jpg (KAPAK klasörü durdurulan eski asıllardır, okunmaz), bugünkü kapaklar DIJITAL_ILAN_<urun>/GORSEL ya da /YENI/GORSEL (Satürn'ünki ANLASILIR_METIN/saturndefteri); doğrusunu betik özetle seçer. Hiçbiri silinmez: geri dönüş ister.

## Sınırlar

- Metin: canlı başlık ve açıklama BİRLİKTE plandaki eski (ya da yeni) hal değilse o koşuda hiçbir ilana yazılmaz. Yeni metin yasak söz, uzun tire, 140 harften uzun başlık, eksik yapay zekâ cümlesi, yayında olmayan ilana link ya da ilanın kendisine link içeriyorsa da yazılmaz. Başlığı aynı kalan ilanda yalnız açıklama gönderilir.
- Başlık ve açıklama tek istekte gider, karma hal beklenmez. Yine de biri yeni biri eski kalırsa ya da Etsy başlığı değiştirerek saklarsa `yaz` da `geri` de durur: canlı metin panelden plandaki eski ya da yeni hale elle getirilir, sonra aynı komut koşulur.
- Çeviri: 34 ilanda çeviri yok (koşu 53046786010); öbür 24 ilanı (9 kişiye özel ilan ve Our Chord dahil) `kuru` ilk kez ölçer. Çevirisi olan ilan görülürse betik durur; İngilizcesi değişip çevirisi eski kalan ilan oluşmaz. Çevirisi olan ilanların kendi araçları vardır.
- Betik başlarken bütün ilanların olağan harcaması + en pahalı ilanın en kötü hali + 10 arar; her ilandan önce de o ilanın en kötü hali + 10. İlan yarım kalmaz. Etsy uzun süre eski hali gösterirse koşu iki ilan arasında durabilir, kalanlar için ek onay gerekir.
- Koşu yarım kalırsa aynı komut kaldığı yerden sürer. Arada satış olursa stok değişir ve koşu "geri okuma FAIL" ile durur: yazım yapılmıştır, yeniden koşulur.
- Dosya yüklemesi hep reddedilirse ilanda en az 4 dosya kalır. Önce `yaz` yeniden koşulur. Yükselen'de 2. ve 5. dosya aynı olduğu için `geri` bu yarım halden dönemeyebilir; o zaman logda adı yazan dosya Etsy panelinden elle yüklenir ve kayıt elle düzeltilir.
- Metni yeni halde olan ilanın dosyaları geri alınmaz: önce `metin` `geri`, sonra `dosya` `geri`.
- Kapak yalnız bilinen görsel numarasıyla değişir (`kapak_no`, yazımdan sonra kayıttaki numara). Başka iş kapağı değiştirdiyse DUR, dokunulmaz: koşuda bir ilan bile farklıysa hiçbirine yazılmaz (renk bağı olan ilan ise sırası gelince durur).
- Kişiye özel dijitalin (Buluşma, On İki Ev) kapağı plana girerse yine önce Buluşma yazılır ve teslimat yazısına bakılır: görsel yazımının etkisi ölçülmedi.
- İş akışı adında alt çizgi olan ürünü (`set_ikili`, `set_uclu`, `takvim_baski`, `takvim_dijital`) tek başına almaz; `kalan` ile yazılır.
- Kapak panelden elle değiştirilebilir (Serdar 1 Oca 10:59): `metin` ve `dosya` bundan etkilenmez, yeni kapağa dokunmaz. Yalnız `kapak`, `galeri` ve `dijital-film` eski numarayı bulamayınca durur. Koşu sürerken o ilan panelde açık olmamalı: önceden açılmış düzenleme sayfası sonradan kaydedilirse eski başlık ve açıklamayı geri yazabilir. Bugünkü numaralar `metin` `kuru` `hepsi` (3 istek) çıktısındaki TOPLU.json'dadır.
- Bir ilanda bir iş yarım kaldıysa öbür iki iş o ilana başlamaz.
- Kayıt Drive ANLASILIR_METIN/DURUM/<urun>, kapağınki DURUM/KAPAK/<urun>; `galeri` aracının kaydı kullanılmaz. Venüs-Mars dosyaları bundan sonra `galeri` ile yazılmaz: plan ve kayıt önce güncellenmeli.
- Kayıt Drive'dan kaybolursa: yazım koşusunun logundaki son "DURUM.json" satırı geri konur.
- `ilan_kapisi` bu ürünleri tanımaz (yalnız çift poster ve çift dijital), bu yüzden bağlı değildir; kapı canlı metnin birebir kendisidir.

## Yazımdan sonra

- Dosya koşusundan sonra: beş ürünün ana planındaki `dosyalar`; `galeri.json`'da Venüs-Mars dosyaları.
- Metin koşusundan sonra: yazılan ürünlerin ana planındaki `baslik` ve `aciklama`; `musteri_duzelt.json` içindeki `ayposteri`, `tutulma`, `basilitakvim`, `dijitaltakvim`, `ikiliset`, `ucluset` özetleri (güncellenene kadar o araç bu ilanlarda durur). Our Chord'da `dijital_akor.json` ve `galeri.json` metin bölümü (`_yeni.json` bayattır). Kedi, Köpek, setler ve basılı takvimde alan adı `aciklama_yayin`. Gök Metro'da yalnız metin: ilk görsel kapak koşusuyla değişir.
- Kapak koşusundan sonra: ürünün ana planındaki ilk görsel (dosya, sha256, alt); `galeri.json` `kimlik` listesinin ilk numarası ve varsa GALERI/DURUM kaydı (Ay Posteri, Merkür, Venüs-Mars, Kapı Askıları, Takımyıldız); `dijital_film.json` içinde kapak bilgisi olan ürünler.
- Film: ilk ve son karesi kapak olmalı. Kapağı değişecek ürünlerin beşinde filmimiz var (Aynı Ay, Gök Metro, Anı Biletleri, İki Yıldızımız, Yıldönümü): kapak değişince film yeni kapağa göre yenilenir; yüklenmemiş film eski kapakla yüklenmez. Yeni kapak numaraları film konusuna yazılır.
- Satürn'ün ana planı 1 Oca'da canlıyla eşitlendi (metin, 5 dosya, ilk görsel).
