# HATA DEFTERİ

Her hata buraya bir kez yazılır. `python3 scripts/etsy/test_ilan_kapisi.py` tabloyu satır satır dener: temiz ilana hatayı koyar, kapı o kuralla yakalamazsa test kalır. TEKRAR yalnız uyarır, öbürleri durdurur.
Yeni hata = yeni satır. "Deneme" sütunu: ilan türü, yer, konacak yanlış. Yerler: baslik, aciklama, gizli (görselin gizli açıklaması), gorsel (görselin üstündeki yazı), form, ceviri:dil, ceviribaslik:dil, sinir, boy+, renk, fiyat, sure.

| No | Tarih | Hata | Kural | Deneme |
|---|---|---|---|---|
| 1 | 23 Ara | Görselde 14 boy, formda 13 boy | BOY_SAYISI | poster; gorsel; 14 MUSEUM POSTER SIZES |
| 2 | 23 Ara | Gizli görsel açıklamasında eski boy sayısı | BOY_SAYISI | poster; gizli; Choose from 14 sizes |
| 3 | 24 Ara | Çeviride eski boy sayısı kalmış | CEVIRI_BOY | poster; ceviri:de; 14 Größen |
| 4 | 23 Ara | Kaldırılan 24x30 hâlâ seçiliyor | KALDIRILAN_BOY | poster; boy+; 24x30 |
| 5 | 23 Ara | Görselde olan boy formda yok | BOY_YOK | tek_poster; gorsel; 24x30 in |
| 6 | 23 Ara | Metin A5, görsel A2 diyor | BOY_METIN_GORSEL | tek_dijital; gorsel; A4, A3, A2 |
| 7 | 24 Ara | 12 Yengeçli başlıkta fazla "Cancer" | FAZLA_BURC | poster; baslik; Aries and Cancer Wall Art, Custom Personalized Cancer Zodiac Couple Print, Aries Gifts, Cancer Gifts |
| 8 | 24 Ara | Aynı fazlalık çeviri başlığında | FAZLA_BURC | poster; ceviribaslik:de; Widder und Krebs Wandbild, Krebs Sternzeichen, Geschenke für Widder, Geschenke für Krebs |
| 9 | 24 Ara | Metinde fazla "Cancer" | FAZLA_BURC | dijital; aciklama; a custom personalized Cancer zodiac printable |
| 10 | 23 Ara | 77 takvimde "Pisces & Scorpio" örneği yazıyor | YANLIS_BURC | takvim; aciklama; Preview images show Olivia & Liam (Pisces & Scorpio). |
| 11 | 23 Ara | Başka burcun adı (yazısı okunan görselde) | YANLIS_BURC | poster; gorsel; LEO |
| 12 | 23 Ara | Formda eski renk, sipariş sistemi tanımıyor | SIPARIS_SISTEMI | poster; renk; Champagne Ivory |
| 13 | 23 Ara | Görseldeki renk formda yok | RENK_YOK | dijital; gorsel; Warm Parchment |
| 14 | 23 Ara | Renk sayısı farklı | RENK_SAYISI | dijital; gizli; 5 background colors |
| 15 | 23 Ara | "İsim isteğe bağlı" yazıyor, form zorunlu | ISIM_ZORUNLU | dijital; gorsel; OPTIONAL PERSONALIZATION |
| 16 | 23 Ara | "Boş bırak" yazıyor, form zorunlu | ISIM_ZORUNLU | poster; gizli; Leave names blank |
| 17 | 23 Ara | Görsel 5 PDF, teslim edilen 1 JPG | DOSYA_SOZU | dijital; gorsel; 5 PRINT-READY SIZES, Digital PDF |
| 18 | 23 Ara | Kutu, siparişin alabildiğinden uzun yazı alıyor | KUTU_SINIRI | tek_poster; sinir; 500 |
| 19 | 24 Ara | Takvime sığmayan isim yazılabiliyor | KUTU_SINIRI | takvim; sinir; 50 |
| 20 | 23 Ara | "Museum" ifadesi görselde | YASAK_IFADE | poster; gorsel; museum-grade paper |
| 21 | 23 Ara | "Archival" ifadesi | YASAK_IFADE | tek_poster; aciklama; printed with archival inks |
| 22 | 24 Ara | İngilizce metinde uzun tire | YASAK_IFADE | dijital; aciklama; DOWNLOAD ONLY — a file |
| 23 | 24 Ara | Zamanında teslim sözü | TESLIM_SOZU | poster; aciklama; so your gift arrives on time |
| 24 | 24 Ara | "7 iş günü içinde gönderilir" sözü | TESLIM_SOZU | poster; aciklama; Ships within 7 business days of your approval. |
| 25 | 24 Ara | A4 Avrupa'da basılıyor, metin "ABD'de" diyor | A4_ABD | poster; aciklama; US orders are printed in the US and arrive soon after that, in most cases without delay. |
| 26 | 24 Ara | Hazırlık süresi 5-10 gün değil | HAZIRLIK_SURESI | poster; sure; 4-7 |
| 27 | 24 Ara | Olmayan oda ve çerçeve fotoğrafı anlatılıyor | ESKI_CUMLE | poster; aciklama; The room and frame photos are digital mockups. |
| 28 | 24 Ara | Takvim "2 PDF" diyor, koyu renkte 4 gidiyor | ESKI_CUMLE | takvim; aciklama; 2 print-ready 300 dpi PDF files |
| 29 | 24 Ara | Kutuda burç adı yerine "Left name" | KUTU_ADI | dijital; form; Left name |
| 30 | 24 Ara | Örnek tarih başka burcun | ORNEK_TARIH | tek_dijital; aciklama; Aries (Mar 21 to Apr 19) (example: Oct 28) |
| 31 | 24 Ara | Fiyat ailenin fiyatı değil (indirimsiz liste fiyatı) | FIYAT | poster; fiyat; 1.00 |
| 32 | 24 Ara | Aynı cümle iki kez | TEKRAR | dijital; aciklama; Every symbol is an original hand-drawn AstroLoveArt design. Every symbol is an original hand-drawn AstroLoveArt design. |
| 33 | 25 Ara | Tek burç posterinin gizli açıklamasında 14 boy | BOY_SAYISI | tek_poster; gizli; all 14 unframed print sizes |

Kodun göremediği, gözle bakılan hatalar: başka çiftin görseli (kapakta ve 5, 8-14. görsellerde altın isim okunamıyor), yanlış çizim ya da eski Balık-Akrep oku, altın çevresinde halka, yazının gölgede kalması, filmin ilk karesinin kapağa uymaması. İlan kaydında olmadığı için bakılmayanlar: mağaza bölümü, özel gün alanı.

## Araç hataları (ilan metni değil; kapı bunları denemez, testi yanında)

- 30 Ara 2026, indirme dosyası yenileme (`dijital_ilan_ac.dosya_degistir`, koşu 52792505283, Venüs-Mars): içeriği hiç değişmeyen dosya silinip yeniden yüklenince Etsy ona ESKİ kimlik numarasını geri verdi. Araç bunu "silinen dosya hâlâ listede" sanıp yayındaki ilanda yarıda durdu; ilan 5 dosyayla kaldı, eksik olmadı. Düzeltme: silinmiş kimlik, silinmemiş eskilerin arkasında duruyorsa yeni yükleme sayılır. Test: `test_galeri_yaz.py` ("canli yarim hal", "ayni icerikli dosya"). Sahte mağaza artık Etsy gibi eski numarayı geri verir. Ders: sahte mağaza, gerçekte ölçülmemiş davranışı kendiliğinden doğru varsaymasın.
