# ilan-link-34: 34 anlık ürüne ikişer link satırı + Gök Pasaportu başlığı

Onay: Serdar 1 Oca 2027 08:19 TR "Evet" (34 ilana ikişer hazır link satırı ve Gök Pasaportu'nun başlığına dijital olduğu). Etiketler ve öbür başlıklar bu onayda yok (3 Şubat 2027 ölçümünü bekler).
Betik `scripts/etsy/ilan_link_34.py`, plan `scripts/etsy/ilan_link_34.json`, iş akışı `ilan-link-34` (yalnız main). Denetim raporu proje dosyalarında: anlasilirlik-denetimi/etiket-link-34.md.

## Ne yazar

- 34 ilanın açıklamasında "MORE FROM OUR SHOP" listesinin sonuna iki satır: `✦ <ad>, digital download:` + temiz mağaza linki. Link verilen 34 ilanın hepsi bu 34'ün içindedir; her ilan en az 1 link alır.
- Yalnız Gök Pasaportu'nun (4652658475) başlığı: "Stargazing Passport for Couples, Printable PDF, 24 Date Nights 2027 to 2030, Digital Download".
- Etiket, fiyat, görsel, dosya, durum yazma yolu yoktur. Açıklama yolu `anlasilir_metin.py`'nin aynısıdır (ön kontrol, yedek, tek PATCH, geri okuma).

## Ön koşul

`anlasilir-metin` işi 34 ilanda ve onun `burc` grubu (Kaset ve Kutlama'da burç tarihi cümlesi; Serdar 1 Oca 2027 08:21 TR "Evet") bitmiş olmalı: plandaki "eski" metin bu iki işin yazdığı hâldir (21 ilan). Canlı metin plandaki özetle birebir aynı değilse betik hiçbir şey yazmaz. O işten sonra bu ilanların açıklamasına başka bir ek yazılırsa bu plan yeniden üretilir ve yeniden incelenir.

## Sıra

| Adım | Komut | İstek (sahte mağaza ölçümü) | Başlarken en az | Onay |
|---|---|---|---|---|
| 0 | `anlasilir-metin` kuru, hepsi ve kuru, burc: PASS ve "kalan iş" boş olmalı (metin, dosya, kapak); koşu numarası not edilir | 44 | | yok |
| 1 | kuru, hepsi | 4 | 14 | yok |
| 2 | yaz, gokpasaportu (`ILAN_LINK_34_YAZ`) | 36 | 119 | 1. GitHub onayı |
| 3 | canlı sayfa: başlık, iki yeni link, linkler açılıyor mu | 0 | | |
| 4 | yaz, kalan (`ILAN_LINK_34_YAZ`) | 532 | 643 | 2. GitHub onayı |
| 5 | kuru, hepsi ("kalan iş" boş, başlık yeni) | 4 | 14 | yok |

Toplam ~576 istek (0. adım hariç), 2 GitHub onayı. "Başlarken en az" = koddaki eşik (olağan harcama + en kötü hâl payı + 10) + ilk okumalar. Açıklama yazımının gerçek ölçümü ilan başına 16 istek (koşu 52804362264); başlık yazımının gerçek ölçümü yok.

## Sınırlar

- Gök Pasaportu'nun açıklaması VE başlığı canlıda yeni hâlde değilse `kalan` başlamaz. `yaz hepsi` çalışmaz.
- 34 ilandan biri yayında değilse (linki kırık kalırdı) ya da ilanda çeviri varsa hiçbir şey yazılmaz.
- Başlık yazımından sonra başlık ve ondan türeyen adres dışında bir alan değiştiyse DUR. Arada satış olursa stok sayısı değişir ve koşu "geri okuma FAIL" ile durur: yazım yapılmıştır, aynı komut yeniden koşulur.
- `anlasilir-metin` işinin dosya ya da kapak adımı yarım kalmışken bu araç yazarsa o iş kaldığı yerden süremez (20 ilanda canlı metni tanımaz): 0. adım bu yüzden şarttır. Bu araç yazdıktan sonra `anlasilir-metin`in `geri` ve `kuru` modu bu 20 ilanda DUR verir; gerekirse önce bu araç geri alınır.
- `geri` de 34 ilanın hepsinin yayında olmasını ister; biri yayından düştüyse önce o ilan yayına döner.
- Fal Kartları'nın eski link satırı tek satırlık biçimdedir; iki yeni satır onun altına standart biçimde gelir (eski satır bu onayda değişmez).
- Yarıda kalan koşu aynı komutla kaldığı yerden sürer. `geri` aynı yoldan eski açıklamayı ve eski başlığı yazar (`ILAN_LINK_34_GERI`, GitHub onayı).
- Yedek ve sonuç: Drive ASTROLOVE/TEMP/ILAN_LINK_34/<koşu>.

## Yazımdan sonra tek commit

- 34 ürünün `dijital_<urun>.json` açıklaması (anlasilir-metin eşitlemesinden SONRA, onun üstüne) ve `dijital_gokpasaportu.json` başlığı.
