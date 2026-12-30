# 30 günlük plan ölçümü (Serdar 30 Ara 2026 21:45 "Tamam hazırsa kabul")

Salt okuma. Etsy'ye yazmaz, GitHub yayın onayı istemez, müşteri verisi okumaz.

## Ne ölçer
- Yayındaki bütün ilanların görüntülenme ve favori sayısı (tek listeden, 3-4 istek).
- `config/u1_sira/olcum30_sorgu.csv`'deki 19 aramada (7 poster araması, 12 "burç gift") ilk 500 içindeki sıramız (en çok 95 istek).
- Etsy'nin görüntülenme sayısı ilanın yayın gününden beri TOPLAMDIR (kanıt: sira-okuma koşuları 50459541011, 19 Aralık ve 51326922348, 23 Aralık, ILAN_ISTAT.csv: 156 ilanda hiç azalma yok, toplam 4.237 -> 4.555).
  Dönem görüntülenmesi iki ölçümün farkıdır. Sayım günde bir kez güncellenir.
- Bir mağazadan arama sayfası başına yaklaşık tek ilan görünür (koşu 51326922348 SIRA.csv, "zodiac couple print": aynı aramada ilanlarımız 10, 49, 86, 124... sırada).
  Bu yüzden özet hem hedef ilanın hem herhangi bir ilanımızın en iyi sırasını yazar.

## Nasıl tekrar edilir (her seferinde aynı)
1. Merkez "sıra sende" der (aynı anda tek Etsy koşusu). Başlarken kalan hak en az 135 aranır (koşu ~98 harcar); kod, ilanları okuduktan sonra 95 arama + 10 sınırı kalmıyorsa aramaya başlamadan durur.
2. İş akışı `sira-okuma`, dal `main`, girdiler: `tur=magaza`, `etiket=olcum30_<YYYYAAGG>`, `kota_alt=10`.
   `gh api -X POST repos/caliserdar-maker/astrolove-ops/actions/workflows/sira-okuma.yml/dispatches -f ref=main -f 'inputs[tur]=magaza' -f 'inputs[etiket]=olcum30_20261231' -f 'inputs[kota_alt]=10'`
3. Çıktı Drive `ASTROLOVE/TEMP/SIRA_OKUMA/<zaman>_<etiket>/` ve koşunun 1 günlük eki (`sira-okuma-<etiket>`).
4. Özet (Etsy'ye bağlanmaz): `python3 scripts/etsy/olcum30_ozet.py --ham <indirilen klasör> --gruplar <olcum>/gruplar_olcum.json --cikti <olcum> [--onceki <olcum>/OLCUM_<tarih>_ilan.csv]`
   `<olcum>` = proje klasöründeki `ziyaretci-plani/olcum`. Yeni yayınlanan ürün önce `gruplar_olcum.json`'a eklenir: `grup` ve `yayin` (yayın anı, saat dilimiyle: `2026-12-30T20:51:00+03:00`). Yayın kaydı olmayan yeni ilanın farkı alınmaz, uyarı yazılır.

`tur=magaza_ilan`: yalnız ilanlar (3-4 istek). Poster yazımından hemen önce alınırsa 30 günlük sayım o andan başlar (özet dosyası `_yalniz_ilan` adını alır).
Çıkış 3 = hak yetmedi, 1 = okuma eksik; ikisinde de ölçüm tam sayılmaz, OZET.json nedeni yazar, özet dosyalarının adına `_EKSIK` eklenir ve sonraki ölçüme temel olamaz.
