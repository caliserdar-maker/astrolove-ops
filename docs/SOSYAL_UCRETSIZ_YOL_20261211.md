# 78 poster / 156 gun icin ucretsiz yayin yolu (11 Ara 2026)

Kaynak: Denetim planlama oturumu raporu (Drive SOSYAL_UCRETSIZ_YOL_20261211_OZET.md). Depo herkese acik oldugu icin
Drive dosya id'leri ve oturum ici dosya yollari cikarildi. Tek bagimsiz inceleme yapildi; 25 bulgu (6'si YUKSEK) duzeltildi.

Varsayim (Merkez dogrulasin): IG, FB ve Threads hem video hem gorsel aliyor, yani her gun 1 gonderi (156 gonderi).
TikTok ve YouTube yalniz video, Pinterest ve GBP yalniz gorsel; bunlarda 2 gunde 1 gonderi (78).

| Platform | Yontem | Denetim / sinir | Elle is (TAHMIN) | Ana risk |
|---|---|---|---|---|
| Instagram, Facebook, Threads | Depodaki `sosyal-yayin` hatti (GitHub Actions + resmi API) | Kendi hesapta inceleme gerekmiyor. Sinir: IG 100, Threads 250 gonderi / 24 saat (rapor, resmi belge; `plan78.py` SINIR yorumu IG 50/24s diyor, tek rakam dogrulanmali) | 5-8 dk/hafta (2 haftalik toplu onayla) | Meta uygulamasi "Development" modundaysa gonderileri herkes gormez (resmi). Token yenileme 12 Oca'ya kadar acilmali |
| YouTube Shorts | Proje denetimliyse API. Degilse gecici olarak YouTube Studio'da zamanlama | Denetimsiz projede videolar "private" kilitli kalir (resmi). Denetim ucretsiz, suresi belgede yok | 0 (API) ya da ~10,5 dk/hafta (Studio) | Google izin ekrani "Testing" durumundaysa token 7 gunde biter (resmi); token zaten olmus olabilir |
| TikTok | TikTok Studio zamanlayicisi (en fazla 10 gun ileri) | Denetimsiz API yalniz gizli yayin yapar. Denetim kurali gizlilik secimini her gonderide elle ister, tam otomatik akisla celisiyor | ~10,5 dk/hafta | AI etiketi elle isaretlenmeli |
| Pinterest | Toplu Pin CSV dosyasi (yayin tarihi sutunlu, en fazla 200 satir), tek yukleme. RSS ile otomatik pin aday yol, dogrulanmadi | Trial erisimde pinleri yalniz hesap sahibi gorur (resmi); Standard icin demo video gerekiyor | ~20 dk, tek sefer | CSV'de ileri tarih siniri belgede yok; once 1-2 pinle denenmeli |
| GBP | Kullanilmamasi onerilir | Yalniz cevrim ici satan isletme uygun degil (resmi Google kurali) | 0 | Profilin askiya alinmasi |

## Ozet

1. IG/FB/Threads/YT yayin kodu depoda hazir, ama acinca calismaz:
   - Takvim kodu (`plan78.py`) yalniz hafta ici yayin yapiyor ve karuseli videoyla ayni gune koyuyor. Bu haliyle takvim
     ~109 gunde biter, 156'ya ulasmaz. (Bu dalda `--duzen 156` secenegi eklendi; eski duzen varsayilan.)
   - Video seti henuz onaylanmamis (config'de `onay` alani bos); onaysiz video yayinlanmaz.
2. 156 gunluk duzen icin hem kod isi hem karar degisikligi gerekiyordu: "yalniz hafta ici" kurali (KARARLAR_280).
   Serdar 11 Ara (KARARLAR 64): 156 gunluk, hafta sonu dahil plan bu kuralin yerine gecer.
3. Ilk is salt okuma kontrolu: `calis.py kontrol` (sosyal-yayin mod=kontrol). Meta uygulamasinin Live/Development durumu
   da bakilmali; 23-25 Kas gonderileri oturum acmadan kontrol edilmeli.
4. TikTok'ta ucretsiz ve tam otomatik herkese acik yayin su an mumkun gorunmuyor. TikTok'un taslak kutusuna gonderme yolu
   ayrica denenebilir (dogrulanmadi).
5. Toplam elle is yaklasik 30 dk/hafta (TAHMIN). Buna Merkez oturumunun kullanimi dahil degil.
6. Diger riskler:
   - Public depoda 60 gun hic hareket olmazsa GitHub zamanli isleri haber vermeden kapatir.
   - Onaylanan videolar yayinlanana kadar GitHub Pages'te birikir (site siniri 1 GB).
   - Meta Business Suite ucretsiz surumu yalniz 30 gun ileri zamanliyor; daha uzunu ucretli oldugu icin onerilmedi.
7. Depoda tekrar kullanilabilecek kod: `scripts/sosyal/yayin/` (kanal kodlari, onay akisi, medya ve token yenileme),
   `sosyal-yayin.yml`, `sosyal-token-yenile.yml`. Metricool'a bagli analiz kodu artik ise yaramiyor.

## VIDEO15 durumu (Drive, salt okuma, 11 Ara)

- Config'in bekledigi `VIDEO15_78` klasoru Drive'da yok.
- En yeni set `VIDEO15_E3_78_20261211_v2` klasorunde: 78 ciftin 78'inin sesli videosu var, toplam 599,6 MB, video basi
  ortalama ~7,7 MB (kaynak: Drive dosya boyutlari).
- Ad kalibi uyusmuyor: dosyalar `<a>-and-<b>-e3.mp4`, config `{a}-and-{b}-astroloveart-15s.mp4` bekliyor. Video seti
  onaylanirken klasor ve ad kalibi config'te duzeltilmeli. Onay alani bos.
- Pages siniri 1 GB: 600 MB'in hepsi birden konmamali. 2 haftalik toplu onay (~7 video, ~54 MB, tahmin) sigar.

## Metricool ile cakisma (Merkez ek bilgisi)

- Metricool kuyrugunda 11 Ara 2026'dan Haziran 2027'ye kadar planli gonderi var; abonelik iptal, ucretli donem bitince
  ucretsiz paket (ayda 20 gonderi). Ay ay sayim Merkez'de.
- Baslangic tarihi on kosullar bitmeden verilmez: video onayi + config duzeltmesi, `plan78.py` 156 gunluk duzen,
  `sosyal-yayin` kontrol kosusunun temiz gecmesi, token yenilemenin acilmasi; ayrica Metricool sayimi ve ucretli donem bitisi.
- Iki kez paylasimi onleme (oneri, silme yok): platform basina tek yayin kaynagi. Ya o platformdaki Metricool gonderileri
  taslaga alinir (once Drive yedegi, tek gonderi pilotu, Serdar onayi), ya da yeni hat Metricool'un son planli gununden sonra acilir.
- Bilinmeyen: ucretsiz pakette ayda 20'yi asan planli gonderilerin davranisi. Varsayilmamali; acilis gunu o platformda
  bekleyen Metricool gonderisi = 0 kontrol edilmeli.
- Ek koruma onerisi (ayri onay): ayni platformda ayni cift son N gun paylasildiysa satir atlanir.

## Serdar'dan istenecek onaylar

1. 78 video setinin uretilmesi, onaylanmasi ve onayin config'e yazilmasi.
2. Yayin duzeni: her gun 1 gonderi, hafta sonu dahil (11 Ara: verildi, KARARLAR 64).
3. `plan78.py`'ye 156 gunluk secenegin yazilmasi (11 Ara: verildi; bu dal).
4. `sosyal-onay` ortami ve `SOSYAL_ONAY_KAPISI` ayarinin kurulmasi (yoksa).
5. Gerekirse Meta uygulamalarinin Live moda alinmasi.
6. `SOSYAL_YAYIN_ACIK`, `YAYIN_IG`, `YAYIN_FB` ve `YAYIN_THREADS` degiskenlerinin `true` yapilmasi.
7. Token yenilemenin acilmasi ve bir kez elle kosulmasi (12 Oca 2027'den once).
8. Medyanin herkese acik depoya (astrolove-media) konmasi ve toplu onay araligi (or. 2 hafta).
9. Google projesinin "In production" yapilmasi; gerekirse YouTube izin ekranindan yeniden giris.
10. YouTube API denetim basvurusu.
11. Denetim gelene kadar Shorts'un YouTube Studio'da elle zamanlanmasi.
12. TikTok'un TikTok Studio'da elle zamanlanmasi.
13. (Istege bagli) TikTok gelistirici uygulamasi: taslak kutusu yolunun denenmesi ya da denetim basvurusu.
14. Pinterest toplu CSV yuklemesi (once 1-2 pinle deneme).
15. (Istege bagli) Pinterest RSS yolunun arastirilmasi ve Standard erisim basvurusu.
16. GBP'nin kullanilmamasi.

## Merkez'e sorular

- Siniflandirma dogru mu: TikTok yalniz video mu?
- 23-25 Kas elle kosulari gercek yayin miydi?
- YouTube projesi denetimli mi?
- Metricool kuyrugunda gonderi kaldi mi? Kaldiysa iki kez paylasim riski var.
- 9 Ara raporu "Threads'i durdur, IG/FB/YT'yi azalt" onermisti; bu planla nasil uzlasacak?
- GBP profili var mi?
