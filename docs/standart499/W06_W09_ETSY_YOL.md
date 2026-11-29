# W06-W09 yeni altin galeri: Etsy yukleme yolu (Merkez 29 Kas KARAR "yukle", 70 cift) - YAZILMADI, DUR

Sonuc: Bu isi yapan ONAYLI Etsy yazma yolu YOK. Merkez talimati geregi Etsy'ye yazilmadi.
- scripts/kapak78/w05_degistir.py + p1g-w05-yukle.yml: yalniz rank 5 W05_SUREC (GALERI istisnasi "yalniz W05_SUREC, yalniz P1-G"); renk bagli
  gorselde BLOK verir (W07 MB, W08 DB, W09 PW bagli). Rank 6-9 icin kullanilamaz.
- galeri-v11-yukle.yml (profil v11b): rank 2-10'u (W02-W10) birlikte yeniden yukler; yalniz 6-9 degisimi degil. Kullanilmamali.

Gereken dosyalar: docs/standart499/W06_W09_YUKLEME_LISTESI.csv (280 satir = 70 ilan x rank 6-9):
cift, listing_id (data/pod/pod78_ids.csv), rank, eski_listing_image_id, yeni_dosya (Drive yolu), renk_bagi_v11b (7 MB, 8 DB, 9 PW).
- eski kimlikler: uretim kosusu 46254432101 HAZIRLA_<CIFT>.json "canli.dosya" (r<rank>_<id>), kaynak canli yedek
  TEMP/POSTER_GALERI_V11_YEDEK/20261129_070727 (29 Kas 07:07 okumasi); 280 kimligin hepsi tekil, rank = beklenen, canli eslesme gecti.
- yeni dosyalar: Drive OFIS/GALERI_YENI_ALTIN/<CIFT>/46254432101_1/yeni/<CIFT>_W0x_<EK>_YENI_TUM_ALTIN.jpg (3000 x 2250).
- 8 FAIL cift listede YOK (kapsam disi ile ayni): AQUARIUS_CAPRICORN, AQUARIUS_SAGITTARIUS, ARIES_LIBRA, CAPRICORN_CAPRICORN,
  CAPRICORN_SAGITTARIUS, LIBRA_TAURUS, SAGITTARIUS_SAGITTARIUS, SAGITTARIUS_SCORPIO.
- renk bagi kolonu galeri-v11-yukle.yml v11b tanimindan (MB 7, DB 8, PW 9, WP 10); her ilanda canli okumayla dogrulanmadi.

Her ilanda korunacaklar: sira (yeni gorsel eski gorselin rank'ina), diger gorseller, video, ESKI alt metin (yeni gorsele aynen),
renk baglari (MB / DB / PW yeni kimliklere yeniden baglanir; WP r10 dokunulmaz).
Yazimdan hemen once: galeri-v11-yedek-oku ile taze canli okuma (07:07'den sonra galeri degismis olabilir) + eski kimlik = liste kontrolu.

Iki yol (karar Merkez / Serdar):
A) Merkez Chrome: ilan basina 4 yukleme + 4 alt metin + 3 renk bagi + 4 silme (toplam 280 yukleme). Kod yok; elle hata riski, canli dogrulama elle.
B) ONERI: w05_degistir.py'yi rank listesine (6-9) ve bagli gorsele genisleten yeni yol (yukle, ESKI alt metin, baglari yeni kimliklerle
   tek variation-images yazimi + geri okuma, eski kimligi yalniz listing_image_id ile sil, son sira = plan). CLAUDE.md ETSY TOPLU YAZIM:
   kod + test (bilinen PASS / FAIL) + tek bagimsiz inceleme + kuru (salt okuma) -> Serdar PLAN onayi -> 1 pilot ilan, Serdar canli bakis
   -> PILOT onayi -> kalan partiler. Kota: ilan basina istek sayisi kod yazilinca olculur (tahmin yok).
Bu dokuman ve CSV bagimsiz incelemeden gecmedi (yazim plani degil, dosya listesi); B secilirse plan asamasinda incelenir.

Merkez 29 Kas 13:10 (KARARLAR_20261129_177 madde 2): onayli yazma yolu olmadigi icin yukleme Merkez Chrome ile. Istenen tek CSV = docs/standart499/W06_W09_YUKLEME_LISTESI.csv
(280 satir = 70 ilan x rank 6-9; listing_id -> Drive dosya yolu; musteri verisi yok). Drive kok: OFIS/GALERI_YENI_ALTIN/<CIFT>/46254432101_1/yeni/.
Ek kolonlar: eski_listing_image_id (29 Kas 07:07 canli okumasi; yuklemeden once canli galeriyle karsilastirilmali), renk_bagi_v11b (canlida dogrulanmadi).
