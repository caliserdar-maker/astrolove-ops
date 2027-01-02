# sevgililer-soz: 18 dijital ilana Sevgililer / Galentine's sözleri

Onay: Serdar 2 Oca 2027 18:07 TR, karttaki "Evet, eklensin" (en geç 12 Ocak'ta önce 1, temizse 17 ilan; GitHub onayı ayrıca; 14 Şubat'tan sonra eskiye döner). Gördüğü tablo: proje dosyaları ziyaretci-plani/sevgililer_20270102/SEVGILILER_EKSIKLER.md.
Betik `scripts/etsy/sevgililer_soz.py`, plan `scripts/etsy/sevgililer_soz.json`, iş akışı `sevgililer-soz` (yazım yalnız main).

## Ne yazar

- 18 ilanın açıklamasına bir kısa cümle (Ödül Gecesi ve Gizem Yemeği'nde ilk cümlede Galentine's Day). 17 ilanda yer açmak için indirme cümlesi kısalır; hiçbir metin 300 kelimeyi aşmaz.
- 14 ilanda 1-3 etiket değişir. Başlık, Holiday alanı, fiyat, görsel, dosya değişmez.
- İlan başına tek istek: açıklama ve etiket birlikte gider, karma hal oluşmaz.

## Sıra

| Adım | Komut | İstek (sahte mağaza ölçümü) | Başlarken en az | Onay |
|---|---|---|---|---|
| 1 | kuru, hepsi | 1 | 10 | yok |
| 2 | yaz, hepsi (`SEVGILILER_SOZ_YAZ`) | 289 | 370 | tek GitHub onayı |
| 3 | yazım sürerken dolunay'ın, sonra iki örnek ilanın canlı sayfası | 0 | | |
| 4 | kuru, hepsi ("yazilacak" boş) | 1 | 10 | yok |
| 5 | 14 Şubat'tan sonra geri, hepsi (`SEVGILILER_SOZ_GERI`) | 289 | 370 | Serdar + GitHub onayı |

Açıklama yazımının gerçek ölçümü ilan başına 16 istek (koşu 52804362264). Açıklama ile etiketin aynı istekte gittiği yazımın bu ilanlarda gerçek ölçümü yok.

## Sınırlar

- Plandaki "eski" hal: 1 Ocak'ta yazılan açıklama ve başlık (`anlasilir_metin.json`), etiketler ana planlardan (`dijital_<urun>.json`). Etiketler canlıdan ilk kez `kuru` ile karşılaştırılır. Biri bile tutmazsa hiçbir ilana yazılmaz.
- Dolunay geri okunmadan başka ilana yazılmaz; ilk fark ya da hatada durur, aynı komut kaldığı yerden sürer. Arada satış olursa stok değişir ve koşu "geri okuma FAIL" ile durur: yazım yapılmıştır, yeniden koşulur.
- FAIL raporu okunmadan `yaz` yeniden koşulmaz: dolunay yeni hâldeyse araç kalan ilanlara geçer, ilk koşudaki "başka alan değişti" uyarısını bir daha vermez.
- Etsy metni ya da etiketi plandan farklı saklarsa araç ilk ilanda durur ve o ilanda `geri` de durur. O zaman ilanın açıklaması ve etiketleri Etsy panelinden koşunun `<urun>/ONCE.json` dosyasındaki hâle elle getirilir.
- `geri hepsi`nde arada değişmiş ilan atlanır, ötekiler geri döner; koşu sonda FAIL verip atlanan ilanı yazar.
- Tek onayın dayanağı: Serdar 1 Oca 2027 22:25 TR "Evet" (kararı verilmiş metin yazımında iş başına tek GitHub onayı; 1 ilan yazılır, geri okunur, temizse kalanlar kendiliğinden yazılır, farkta durur). Kural: docs/kurallar/ETSY.md, TEK ONAY.
- Araç kategori ve özellikleri yalnız aynı koşunun öncesi ve sonrasıyla karşılaştırır; koşudan ÖNCE yapılmış kategori düzeltmesi onu durdurmaz.
- Bu yazımdan sonra `anlasilir-metin` aracı bu 18 ilanda "canlı metin farklı" diye durur; gerekirse önce bu araç `geri` alınır.
- Bu ilanların açıklaması ya da etiketi arada başka işle değişirse plan yeniden üretilir ve yeniden incelenir.
- 3 Şubat ölçümünde bu 18 ilan ayrı tutulur: etiket ve metin ölçüm ortasında değişti.
- Ana planlar (`dijital_<urun>.json`) bu geçici sözlerle eşitlenmez; 14 Şubat'tan sonra eski hale dönülür.
- Yedek ve sonuç: Drive ASTROLOVE/TEMP/SEVGILILER_SOZ/<koşu>.
