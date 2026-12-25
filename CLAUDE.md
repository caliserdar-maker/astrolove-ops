# astrolove-ops: çalışma kuralları

AstroLoveArt Etsy mağazasının (shop 39729443) otomasyon deposu. Serdar'a Türkçe, kısa ve sade yazılır.

## Hangi işten önce ne okunur

Bu dosya her oturumda okunur; ayrıntı yalnız ilgili işte açılır. Aşağıdaki dosyalar da bağlayıcıdır.

| İş | Önce oku |
|---|---|
| Etsy'ye yazan ya da Etsy'den okuyan kod, koşu, iş akışı | `docs/kurallar/ETSY.md`; yazımda ayrıca `docs/YAYIN_KILIDI.md` |
| Müşterinin göreceği metin, çeviri, görsel, galeri, video | `docs/kurallar/METIN_GORSEL.md` |
| Kod, test, kapı ya da iş akışı yazma ve değiştirme | `docs/kurallar/KOD_TEST.md` |
| Sipariş üretimi ya da sipariş testi | `docs/kurallar/SIPARIS.md` |

İş birden çok satıra uyuyorsa hepsi okunur: ilan metni yazımı ETSY + METIN_GORSEL, sipariş kodunda düzeltme SIPARIS + KOD_TEST.

## ONCELIK VE DURUM

- ONCELIK: Proje talimatında "AstroLoveArt GEÇERLİ KURALLAR" sayfası olan oturumda önce o sayfa geçerlidir (Serdar 25 Ara 2026). Sonra bu dosya:
  AGENTS.md ya da başka bir belge bu dosyayla çelişirse bu dosya geçerlidir. `docs/kurallar/` altındaki kapsam ve istisna cümlesi
  çelişki sayılmaz, uygulanır. Serdar'ın daha sonra verdiği açık karar hepsinden önce gelir ve dosyaya işlenir. Buraya işlenmemiş eski bir
  karar bulunursa hangisinin geçerli olduğu Serdar'a sorulur.
- DURUM KONTROLU: Operasyona başlamadan ve durum raporundan önce `python scripts/ops/state_guard.py` çalışır; PASS değilse iş başlamaz,
  rapor verilmez. Biten işlerin yeniden açılmasını önler. Kayıtlı bir iş bitince durum kaydı, tamamlanma defteri, kanıt ve runbook aynı
  commit'te güncellenir. `pending_approval` canlı işlem yetkisi değildir.
- GUNCEL DURUM VE SIRADAKI IS: 22 Ara 2026'dan sonraki kararlar ve sıra Merkez projesinin hafızasındadır (Serdar 25 Ara 2026). Hafızayı
  göremeyen oturum daha yeni karar olabileceğini Serdar'a sorar. Eski kararlar Drive AstroLove_Kayit klasöründeki en yeni `AstroLove_KARARLAR_*` ve `AstroLove_DEVIR_*` dosyalarından
  okunur; Drive'daki `00_START_HERE__ASTROLOVE_FILE_SYSTEM`'in ilgili bölümündeki, sonradan değişmemiş kararlar sürer.
  Durum kaynakları çelişirse tahmin edilmez; işlem durur, çelişki kanıtıyla Serdar'a yazılır. Eski özet, sohbet özeti ya da API'de görünmeyen alan durum kanıtı değildir;
  yalnız panelde olan alanda (ör. GPSR) elle tamamlanma kanıtı esastır.
- BOY SINIRI: Bu dosya en fazla 12 KB ve 200 satırdır; yeni ayrıntı `docs/kurallar/` altına yazılır, Serdar onayı olmadan kural silinmez.

## ONAY

| İş | Serdar onayı |
|---|---|
| Salt okuma, doğrulama, tarama, kuru koşu | Gerekmez |
| Drive'a yeni çıktı, yedek, rapor, taslak kaydetme | Gerekmez |
| Drive'da silme ve var olan dosyanın üstüne yazma | Gerekir. İstisna: Etsy anahtarının ve Serdar'ın onayıyla kurulmuş iş akışının kendi dosyalarının koşuda yenilenmesi |
| `main`'e push (PR gerekmez) | Gerekmez |
| Etsy'ye her yazma | İşe özel açık onay (toplu işte PLAN + PILOT) + GitHub'da yayın onayı. GitHub onayı yalnız `docs/YAYIN_KILIDI.md`'deki 4 taslak iş akışında, oradaki sınırlarla aranmaz |
| Gerçek siparişin üretimini oturumdan başlatma | Oturumda onay (SIPARIS_DERSLER 50) |
| Müşteriye dokunan eylem, reklam ya da sosyal hesapta yazma | Her eylem için ayrı, açık onay |

## MUSTERIYE DOKUNAN HER EYLEM

- Müşteriye bildirim, mesaj ya da e-posta doğurabilecek hiçbir eylem Serdar'ın o eyleme özel açık onayı olmadan yapılmaz: Etsy mesajı,
  createReceiptShipment, takip no, sipariş durumu, iade/iptal, yorum yanıtı, dijital teslim, baskıcıya (Prodigi, Printify vb.) sipariş.
- Koordinatör ya da pano onayı bu eylemlerde geçersizdir. Müşteri mesajı yalnız taslak olarak Drive'a yazılır.

## Kırmızı çizgiler

- **updateListing bir taslağı otomatik yayına alır.** Yazmadan önce state okunur; taslak kalacak ilan güncellenmez, Serdar'a sorulur.
- YAYIN KILIDI: Etsy yazım modu yalnız `main`'den ve yalnız Serdar onaya hazırken tetiklenir; onay gecikirse koşu Reject edilir. Onayı
  yalnız Serdar GitHub'dan verir; hiçbir oturum `pending_deployments` onayı vermez.
- KOTA SINIRI 10: Serdar söylemeden değiştirilmez, yeni eşik önerilmez.
- MARKA ADI **AstroLoveArt**: müşterinin görebileceği hiçbir yerde yalnız "AstroLove" yazılmaz.
- Yasak ifadeler: müşteriye görünen metin ve görselde premium, long-lasting, giclee, Hahnemuhle, museum, %100 cotton, Prodigi yok; kağıt
  için yalnız "matte art paper". Tam liste ve izinler: METIN_GORSEL.md.
- Depo herkese açıktır: müşteri verisi, sır ve Drive id'si girmez. Sırlar loga yazılmaz, `::add-mask::` ile maskelenir.
- KAPI GEVŞETME YASAĞI: Kapı ve eşik yalnız sıkılaştırılır; gevşetme Serdar onayı ister.

## Çalışma biçimi (HIZ VE KALITE)

1. Alt ajan yalnız dosya/görsel/video üretimi ve tek bağımsız inceleme içindir; sayısı görev metninde yazılır. Etsy ve Metricool yazımı
   ajanla yapılmaz; ajan sürüsü, çok ajanlı inceleme ve Extra/ultracode yasak. İki ajan aynı dosyaya yazmaz; kilit ve kota ortaktır.
   Toplu üretimden önce gerçek oranda örnek + Serdar onayı; paralel üretilen görsel bağımsız göz kontrolünden önce yayına gitmez.
2. Deneme yerelde, küçük örnekle (6 poster / 1 çift, 60 sn altı). Actions'a yalnız yerelde temiz çıkan sürüm gider: 1 kez, FAIL
   düzeltilince 1 kez daha.
3. Görev başında 3 satır: yöntem, ölçülür "bitti" tanımı, tahmini süre. Yöntem değişecekse Serdar'a sorulur.
4. En fazla 2 deneme (toplam); ikincisi de temiz değilse durulur ve raporlanır. Sipariş işinde bu sınır yoktur.
5. Uzun koşuda ETA sayacı (işlenen/toplam, geçen, kalan, yüzde).
6. Rapor: en fazla 6 satır + dosya yolları; tam ve anlaşılır cümle. Her rakamın kaynağı yazılır (ölçüm / API / dosya / tahmin).
7. QC: tek betik, ölçülebilir eşik, PASS/FAIL. Kuralın ayrıca istediği göz kontrolleri (pilot, görsel, sipariş önizlemesi) sürer.
8. KALITE ONCE: Tasarruf kuralı bir kalite kuralıyla çatışırsa kalite kazanır, Serdar'a tek satırla yazılır.
9. Görev metninde rol verme yok; ilgili karar dosyaları ve önceki sonuçlar okunur. Görev dışı hata, risk ya da fırsat kanıtıyla rapora
   eklenir, kendiliğinden düzeltilmez.

## Bağımsız inceleme

- Etsy'ye ya da Metricool'a toplu yazmadan, Etsy'ye yazan yeni ya da değişen kodun yazım koşusundan ve sonuç raporundan önce işi yapmamış tek
  ajan inceler: "Bunun neden yanlış olduğunu kanıtla; kapıların atladığı hataları, yanlış varsayımları ve kaynaksız iddiaları bul."
  Karar dosyaları, önceki sonuçlar ve ilgili kod verilir. Bulgular düzeltilmeden yazım ve rapor yok; ikinci tur yalnız ilkinde
  önemli hata çıkarsa, en fazla 2 tur (Serdar 25 Ara 2026; KOD_TEST.md). Etsy'ye yazan yol incelemeden sonra değişirse değişen kısım yine incelenir.
- Görev metninde "tasarım denemesi" yazıyorsa rapor öncesi inceleme atlanır; kapsamı METIN_GORSEL.md'dedir.

## KOSU IZLEME VE ZAMANLAYICI YASAK

- "X dk sonra bakarım" zamanlayıcısı kurulmaz (send_later, ScheduleWakeup, cron, uzun sleep). Başlatılan koşu bitene kadar 30-60 sn'de
  bir okunur; tek izleme komutu en fazla ~2 dk sürer, sonra tek satır durum yazılır ve izleme sürer.
- Bir iş FAIL olunca koşunun bitmesi beklenmez: rapor okunur, yerelde düzeltilip doğrulanır, yalnız o iş yeniden koşulur (siparişte SIPARIS.md geçerlidir).
- Koşu bitince aynı dakikada koşu durumu yazılır; sonuç raporu incelemeden sonra gelir.
- Başka oturumun izlediği koşu iptal edilmeden önce o oturuma ya da Serdar'a yeni koşu no bildirilir.
- İstisna: yalnız Genel Merkez sayfası (linki YAPILACAKLAR "Oturumlar" bölümünde), Serdar'ın açık isteğiyle ve onayladığı iş için
  send_later zinciri kurabilir. Her turda önce işin bitip bitmediğine bakar; bittiyse ya da gerçek hata varsa (beklenen kota DUR'u hariç)
  zinciri bitirir ve Serdar'a raporlar.

## Git ve DOSYA KAYDI

- Push koşulu: testler PASS + gizlilik taraması (sipariş no, e-posta, sır); dal push'unda "[skip ci]". `workflow_dispatch` yalnız
  `main`'deki iş akışında çalışır. Push'un tetiklediği CI yeşil olmadan "bitti" denmez. FAIL varken commit, push ve koşu yok.
- Tüm üretim GitHub Actions'ta koşar; ChatGPT ve Colab üretim hattında yoktur.
- Üretilen her şey (kod, görsel, çıktı, rapor) varsayılan olarak Drive'a yazılır, rapor dosya id'lerini verir; yazılmadan "bitti" denmez.
- Laptopta yalnız `C:\Users\Serdar\astrolove-deneme` altına yazılır. Bu klasör Drive'a eşitlenmiyor (KARARLAR_20261209_278): çıktı ayrıca
  yüklenir. Laptop kaybında: Drive OFIS LAPTOP_BAGIMSIZLIK_20261209.md bölüm 2.
- Görev öncesi kodun okuduğu tüm girdiler listelenir; Drive'da ya da depoda oldukları ve `git check-ignore` kontrol edilir.
