# Sade metin ve dosya yazımı (anlasilir-metin.yml)

Yayındaki anlık ürünlerde iki ayrı iş, iki ayrı koşu. Etiket, fiyat, film, seçenek değişmez. Her `yaz` ve `geri` GitHub onayı ister.

| İş (`is`) | Ne yazar | İlanlar |
|---|---|---|
| `dosya` | İndirme dosyaları | Eklips Kasası, Yükselen, Venüs-Mars, Kaset, Geri Sayım (`kalan`); Satürn bitti (koşu 53092002724) |
| `dosya`, yalnız adıyla | Kapak (1. görsel) | `gokmetro`, `merkur`; `kalan` ve `hepsi` bunlara dokunmaz |
| `metin` | Bütün başlık + bütün açıklama, ilan başına tek istek | 48 ürünün sade metni (10'unda başlık aynı kalır, yalnız açıklama); Geri Sayım sonda. Our Chord (`akor`) yok: sade metni 1 Oca 08:41'deki canlı halden değil, önceki halden çıkmış, yeniden hazırlanır |

Plan: `anlasilir_metin.json` ("metin" ve "dosya" bölümü).

Serdar'ın onayları (TR saati): dosyalar Venüs-Mars ve Yükselen 31 Ara 2026 23:03 "ok"; Satürn ve Eklips dosyaları ile üç kapak 1 Oca 2027 00:08 "Evet"; Kaset ve Geri Sayım dosyaları 1 Oca 08:21 "Evet"; yapay zekâ cümlesinin kısa hali 1 Oca 09:28 "ok". Cümle cümle metin yazımı 1 Oca 09:45'te iptal edildi, yerine sade tek metin geldi; sade metinlerin yazımı 1 Oca 10:10 "Evet, yazılsın" (49 ürün; önce 1 ilan, sayfasına bakılır, sonra kalanı).

## Sıra

1. `dosya`, `kuru`, `kalan` (salt okuma), sonra `dosya`, `yaz`, `kalan` + `ANLASILIR_METIN_YAZ`. Satürn'ün dosya işi bitmiş sayılır (kaydı Drive'da).
2. `metin`, `kuru`, `hepsi`. PASS değilse yazım yok.
3. `metin`, `yaz`, `saturndefteri`; canlı sayfaya gözle bakılır. Sonra `metin`, `yaz`, `kalan`.
4. `metin`, `kuru`, `hepsi`: kalan iş boş çıkmalı; canlı sayfalara örnekle bakılır.

Dosyalar metinden ÖNCE yazılır: yeni metin yeni dosyaları anlatır. Dosyası yenilenecek bir ilanda dosya işi bitmeden betik metin yazmaz (`kuru` uyarı verir). Dosya değişikliğinden vazgeçilirse ürün planın "dosya" bölümünden çıkarılır.

İstekler (sahte mağaza): metin ilan başına 16: Satürn ~17, başlarken en az 63; kalan 47 ilan ~754, başlarken en az 893 (hesap); kuru 2; dosya 5 ilan ~301, başlarken en az 469, kuru 36; kapak ~32. Gerçek ölçüm: metin 16 (52804362264), 5 dosya 33 (52807014366), metin + kapak + 5 dosya 65 (53092002724).

## Girdiler (Drive ASTROLOVE/TEMP)

Yeniler ANLASILIR_METIN/<urun>. Bugünküler: DIJITAL_ILAN_venusmars/YENI/DOSYA + GALERI/venusmars, DIJITAL_ILAN_gerisayim/YENI/DOSYA, DIJITAL_ILAN_{yukselen,saturndefteri,eklipskasasi,kaset}/DOSYA; kapaklar DIJITAL_ILAN_saturndefteri/GORSEL, _gokmetro ve _merkur/YENI/GORSEL. Hiçbiri silinmez: geri dönüş ister.

## Sınırlar

- Metin: canlı başlık ve açıklama BİRLİKTE plandaki eski (ya da yeni) hal değilse o koşuda hiçbir ilana yazılmaz. Yeni metin yasak söz, uzun tire, 140 harften uzun başlık, eksik yapay zekâ cümlesi, yayında olmayan ilana link ya da ilanın kendisine link içeriyorsa da yazılmaz. Başlığı aynı kalan ilanda yalnız açıklama gönderilir.
- Başlık ve açıklama tek istekte gider, karma hal beklenmez. Yine de biri yeni biri eski kalırsa ya da Etsy başlığı değiştirerek saklarsa `yaz` da `geri` de durur: canlı metin panelden plandaki eski ya da yeni hale elle getirilir, sonra aynı komut koşulur.
- Çeviri: 34 ilanda çeviri yok (koşu 53046786010); öbür 14 ilanı `kuru` ilk kez ölçer. Çevirisi olan ilan görülürse betik durur; İngilizcesi değişip çevirisi eski kalan ilan oluşmaz. Çevirisi olan ilanların kendi araçları vardır.
- Betik başlarken bütün ilanların olağan harcaması + en pahalı ilanın en kötü hali + 10 arar; her ilandan önce de o ilanın en kötü hali + 10. İlan yarım kalmaz. Etsy uzun süre eski hali gösterirse koşu iki ilan arasında durabilir, kalanlar için ek onay gerekir.
- Koşu yarım kalırsa aynı komut kaldığı yerden sürer. Arada satış olursa stok değişir ve koşu "geri okuma FAIL" ile durur: yazım yapılmıştır, yeniden koşulur.
- Dosya yüklemesi hep reddedilirse ilanda en az 4 dosya kalır. Önce `yaz` yeniden koşulur. Yükselen'de 2. ve 5. dosya aynı olduğu için `geri` bu yarım halden dönemeyebilir; o zaman logda adı yazan dosya Etsy panelinden elle yüklenir ve kayıt elle düzeltilir.
- Metni yeni halde olan ilanın dosyaları geri alınmaz: önce `metin` `geri`, sonra `dosya` `geri`.
- Kapak yalnız bilinen görsel numarasıyla değişir (`kapak_no`, yazımdan sonra kayıttaki numara). Başka iş kapağı değiştirdiyse DUR, dokunulmaz.
- Kayıt Drive ANLASILIR_METIN/DURUM; `galeri` aracının kaydı kullanılmaz. Venüs-Mars dosyaları bundan sonra `galeri` ile yazılmaz: plan ve kayıt önce güncellenmeli.
- Kayıt Drive'dan kaybolursa: yazım koşusunun logundaki son "DURUM.json" satırı geri konur.
- `ilan_kapisi` bu ürünleri tanımaz (yalnız çift poster ve çift dijital), bu yüzden bağlı değildir; kapı canlı metnin birebir kendisidir.

## Yazımdan sonra

- Dosya koşusundan sonra: beş ürünün ana planındaki `dosyalar`; `galeri.json`'da Venüs-Mars dosyaları.
- Metin koşusundan sonra: yazılan ürünlerin ana planındaki `baslik` ve `aciklama`; `musteri_duzelt.json` içindeki kapalı `ayposteri` ve `tutulma` özetleri. Gök Metro'da yalnız metin: ilk görsel film konusunun kaydıyla değişir.
- Kapak yazılırsa: ürünün ilk görsel özeti; Merkür'de `galeri.json` `kimlik` listesinin ilk numarası ve GALERI/DURUM/merkur kaydı; Gök Metro'nun yeni kapak numarası film konusuna yazılır.
- Satürn'ün ana planı 1 Oca'da canlıyla eşitlendi (metin, 5 dosya, ilk görsel).
