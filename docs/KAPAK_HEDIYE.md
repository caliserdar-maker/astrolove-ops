# 18 çift posterin hediye yazılı kapağı

Yayındaki 18 çift posterin 1. görselini ve onun alt metnini değiştirir. Tek istisna: renk seçimiyle görsel bağı yazımdan sonra farklı okunursa aynı 6 bağ geri yazılır. Başka alana yazma yolu yoktur.

- Düzen onayı: Serdar 30 Ara 2026 18:59 UTC "ok". **Etsy'ye yükleme onayı YOK, ayrı sorulur.** Yazım denenmedi (30 Ara 2026).
- Araç `scripts/etsy/kapak_hediye.py`, plan `kapak_hediye.json`, test `test_kapak_hediye.py`, iş akışı `kapak-hediye.yml`.
- Yazan kod `galeri_yaz.py`'dedir. 24 Ara'da canlıda 2. ve sonraki görsellerde çalıştı; **1. sırada ilk kez tek ilan koşusunda denenecek.** Bu araç yalnız planı ve kayıtları kurar.
- Kapaklar Drive `ASTROLOVE/TEMP/KAPAK_HEDIYE/YENI` ve `ESKI`; 18 + 18 dosya 30 Ara'da yüklendi, bayt sayıları planla aynı; özetleri 1. adım doğrular; kayıt `DURUM/<ÇİFT>`; yedek ve sonuç `<koşu>_<deneme>`. Hiçbiri silinmez.

## Koşu adımları

Koşu sırasını Merkez verir. Aynı ilanlara `ceviri-guncelle` metin yazıyorsa önce o biter ve geri okunur.

| # | mod | cift | confirm | Onay | Ne olur |
|---|---|---|---|---|---|
| 1 | kuru | hepsi | boş | Merkez sırası | Yalnız okur: 18 ilanın yedeği + karşılaştırma. Biri tutmazsa kırmızı biter |
| 2 | yaz | tek | KAPAK_HEDIYE_YAZ | Serdar'ın "evet"i + GitHub | Kova-Terazi yazılır; canlı sayfaya gözle bakılır |
| 3 | yaz | kalan | KAPAK_HEDIYE_YAZ | yeni GitHub onayı | Öteki 17. Kova-Terazi yazılmadıysa başlamaz |
| 4 | kontrol | hepsi | boş | Merkez sırası | hedef `yeni`: 18 kapak ve öteki görseller yerinde mi |
| 5 | (yerelde) | | | | `python3 scripts/etsy/kapak_hediye.py --mod esitle --cift hepsi`, testler, commit: `cift_poster_toplu.json` canlıyla eşitlenir |

5. adım aynı gün yapılır: yapılmazsa `cift_poster_toplu.py` kontrolü bu ilanlarda FAIL verir. Eşitlenmiş hâl testlerde denendi (30 Ara, geçici kopya).

Yazım, poster aracının 18 kaydına (`TEMP/CIFT_POSTER/DURUM/<ilan>.json`) yeni kapağın numarasını ekler; eski hâli koşu klasöründe `POSTER_KAYDI_ONCE.json`.

**Geri dönüş:** mod `geri`, cift `tek`, `hepsi` ya da adlar, confirm `KAPAK_HEDIYE_GERI` + GitHub onayı. Sonra kontrol `--hedef eski`; 5. adım yapılmışsa `--mod esitle --hedef eski`.

**Koşu yarıda kalırsa:** aynı girdiyle yeni koşu açılır (yeni onay); kaldığı yerden sürer, tamamlanan ilana yeniden yazmaz, yalnız geri okuması yarım kalan ilanın kapağı yeniden yüklenebilir.

**"beklendigi gibi degismedi" üst üste çıkarsa:** mesajdaki yükleme numarasıyla canlı numara aynıysa Etsy aynı dosyaya aynı numarayı vermiş olabilir (ölçülmedi). Yeniden denenmez, sayfaya gözle bakılır.

## Etsy hakkı

- Sahte mağazada sayılan istek (canlıda ölçülmedi): 1. adım 92, 2. adım 19, 3. adım 323, 4. adım 18; toplam 452 (sahte toplu okuma film ve kutu vermediği için canlıda biraz farklı olabilir; test çıktısı "OLCUM" satırı). Geri dönüş de yazım kadar.
- Araç her ilandan önce en az 85 hak arar (ilan başına en kötü 75 + sınır 10). Yetmezse yarım ilan bırakmadan durur.

## Ne zaman durur

- Canlı kapak, yayındaki dosyanın özetine numarasıyla çıkmıyorsa ya da alt metni değişmişse.
- 2-14. görsellerden biri plandaki dosya değilse; ilan yayında değilse; dosya özeti tutmuyorsa.
- Yazımdan sonra kapak dışında bir şey değişmişse (görsel, film, metin, etiket, fiyat, renk bağı).
- Seçilen ilanlardan biri bile tutmazsa hiçbirine yazılmaz.

## Bilinen

- Etsy'deki görselin dosyası geri indirilemez; özet eşliği görsel numarası + Drive `TEMP/CIFT_POSTER/DURUM/<ilan>.json` kaydıyla kurulur. Yeni numara yazımdan sonra aynı kayda eklenir; ilan kapısı kapağın yazısını oradan bulur.
- İlanın filmi eski kapakla başlar ve biter; filmler 3 Şubat 2027'ye kadar bekler.
