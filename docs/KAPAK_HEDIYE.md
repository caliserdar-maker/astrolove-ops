# Çift posterlerin hediye yazılı kapağı

Plandaki (`kapak_hediye.json`) çift posterlerin 1. görselini ve onun alt metnini değiştirir. Tek istisna: renk seçimiyle görsel bağı yazımdan sonra farklı okunursa aynı 6 bağ geri yazılır. Başka alana yazma yolu yoktur.

- Düzen onayı: Serdar 30 Ara 2026 18:59 UTC "ok". **Etsy'ye yükleme onayı YOK, ayrı sorulur.** Yazım denenmedi (30 Ara 2026).
- Araç `scripts/etsy/kapak_hediye.py`, plan `kapak_hediye.json`, test `test_kapak_hediye.py`, iş akışı `kapak-hediye.yml`.
- Yazan kod `galeri_yaz.py`'dedir. 24 Ara'da canlıda 2. ve sonraki görsellerde çalıştı; **1. sırada ilk kez tek ilan koşusunda denenecek.** Bu araç yalnız planı ve kayıtları kurar.
- Kapaklar Drive `ASTROLOVE/TEMP/KAPAK_HEDIYE/YENI_2` (10 kapak) ve `ESKI` (yayındaki kapaklar); özetleri 1. adım doğrular. `YENI`, 30 Ara'nın kullanılmayan 18'lik taslağıdır; kayıt `DURUM/<ÇİFT>`; yedek ve sonuç `<koşu>_<deneme>`. Hiçbiri silinmez.

## Liste (10 çift, onaylı)

Serdar 30 Ara 2026 21:46 UTC, kart: "Evet, 7 aramayla yaz"; kartta "Hediye yazılı kapak 18 yerine 10 olur" yazıyordu. 9 kapak taslaktakiyle aynı, Yengeç-Yay ("COUPLE GIFT") yeni çizildi. Serdar yeni kapağı 31 Ara 2026 08:34 UTC'de "beğendim" dedi, `liste_kesin: true` yapıldı; bu, Etsy'ye yükleme onayı DEĞİLDİR. Kilit kapalıyken `yaz` koşusu açılmaz: GitHub onayı koşudan önce istendiği için onay boşa gider. Araç ve kendi testi listedeki çift adlarına bağlı değildir (deneme ilanı planda `tek`). Liste yine değişirse:

0. Listeden çıkacak ya da kapağı değişecek bir çift canlıda yazılmışsa ÖNCE eski planla `geri` + `kontrol` (hedef `eski`) koşulur; yeni planla geri alınamaz.

1. Değişen kapaklar çizilir, Serdar'a gösterilir. Hepsi (değişmeyenler dahil) `<ÇİFT>_01_KAPAK_HEDIYE.jpg` adıyla ve `LISTE.json` ile tek klasöre konur.
2. Drive'da `KAPAK_HEDIYE` altına yeni bir klasör açılır (ör. `YENI_3`), bütün liste oraya yüklenir; `ESKI`'ye giren çiftlerin yayındaki kapağı `<ÇİFT>_01_KAPAK.jpg` eklenir. Var olan dosyanın üstüne yazılmaz.
3. `python3 scripts/etsy/gorsel_yazi_oku.py <klasör>` ile yeni kapakların yazısı `data/ilan_kapisi/gorsel_yazi.json`'a eklenir.
4. `python3 scripts/etsy/kapak_hediye.py --mod plan --liste <klasör>/LISTE.json --klasor YENI_3 --kesin`, çıkan ya da değişen çift varsa ve hiçbiri canlıda değilse `--canlida-yok`; testler, plan farkı gözle okunur.
5. İlk yazımdan önce yeni plan bir kez bağımsız incelenir. Sonra commit.

## Koşu adımları

Koşu sırasını Merkez verir. Aynı ilanlara `ceviri-guncelle` metin yazıyorsa önce o biter ve geri okunur.

| # | mod | cift | confirm | Onay | Ne olur |
|---|---|---|---|---|---|
| 1 | kuru | hepsi | boş | Merkez sırası | Yalnız okur: her ilanın yedeği + karşılaştırma. Biri tutmazsa kırmızı biter |
| 2 | yaz | tek | KAPAK_HEDIYE_YAZ | Serdar'ın "evet"i + GitHub | Kova-Terazi yazılır; canlı sayfaya gözle bakılır |
| 3 | yaz | kalan | KAPAK_HEDIYE_YAZ | yeni GitHub onayı | Ötekiler. Kova-Terazi yazılmadıysa başlamaz |
| 4 | kontrol | hepsi | boş | Merkez sırası | hedef `yeni`: bütün kapaklar ve öteki görseller yerinde mi |
| 5 | (yerelde) | | | | `python3 scripts/etsy/kapak_hediye.py --mod esitle --cift hepsi`, testler, commit: `cift_poster_toplu.json` canlıyla eşitlenir |

5. adım aynı gün yapılır: yapılmazsa `cift_poster_toplu.py` kontrolü bu ilanlarda FAIL verir. Eşitlenmiş hâl testlerde denendi (30 Ara, geçici kopya).

Yazım, poster aracının bu çiftlerdeki kaydına (`TEMP/CIFT_POSTER/DURUM/<ilan>.json`) yeni kapağın numarasını ekler; eski hâli koşu klasöründe `POSTER_KAYDI_ONCE.json`.

**Geri dönüş:** mod `geri`, cift `tek`, `hepsi` ya da adlar, confirm `KAPAK_HEDIYE_GERI` + GitHub onayı. Sonra kontrol `--hedef eski`; 5. adım yapılmışsa `--mod esitle --hedef eski`.

**Koşu yarıda kalırsa:** aynı girdiyle yeni koşu açılır (yeni onay); kaldığı yerden sürer, tamamlanan ilana yeniden yazmaz, yalnız geri okuması yarım kalan ilanın kapağı yeniden yüklenebilir.

**"beklendigi gibi degismedi" üst üste çıkarsa:** mesajdaki yükleme numarasıyla canlı numara aynıysa Etsy aynı dosyaya aynı numarayı vermiş olabilir (ölçülmedi). Yeniden denenmez, sayfaya gözle bakılır.

## Etsy hakkı

- 10 ilanla sahte mağazada sayılan istek (canlıda ölçülmedi): 1. adım 52, 2. adım 19, 3. adım 171, 4. adım 10; toplam 252 (sahte toplu okuma film ve kutu vermediği için canlıda biraz farklı olabilir; test çıktısı "OLCUM" satırı). Geri dönüş de yazım kadar.
- Araç her ilandan önce en az 85 hak arar (ilan başına en kötü 75 + sınır 10). Yetmezse yarım ilan bırakmadan durur.

## Ne zaman durur

- Canlı kapak, yayındaki dosyanın özetine numarasıyla çıkmıyorsa ya da alt metni değişmişse.
- 2-14. görsellerden biri plandaki dosya değilse; ilan yayında değilse; dosya özeti tutmuyorsa.
- Yazımdan sonra kapak dışında bir şey değişmişse (görsel, film, metin, etiket, fiyat, renk bağı).
- Seçilen ilanlardan biri bile tutmazsa hiçbirine yazılmaz.

## Bilinen

- Etsy'deki görselin dosyası geri indirilemez; özet eşliği görsel numarası + Drive `TEMP/CIFT_POSTER/DURUM/<ilan>.json` kaydıyla kurulur. Yeni numara yazımdan sonra aynı kayda eklenir; ilan kapısı kapağın yazısını oradan bulur.
- İlanın filmi eski kapakla başlar ve biter; filmler 3 Şubat 2027'ye kadar bekler.
