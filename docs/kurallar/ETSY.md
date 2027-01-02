# Etsy kuralları

Bağlayıcıdır. "Ayrıntı" bölümleri 25 Aralık 2026 tarihli eski CLAUDE.md'den aynen taşındı; düzeltmeler "GUNCELLEME" diye yazıldı. Eski metindeki "Mo" yerine Serdar okunur.
Çelişkide `CLAUDE.md` geçerlidir. Eski dosyanın tamamı: `arsiv/CLAUDE_20261225.md`.

## Kurallar

- Ne zaman tetiklenir, kim onaylar: CLAUDE.md "Kırmızı çizgiler" ve `docs/YAYIN_KILIDI.md`.
- YAZIM KILIDI: `etsy_common`, serdar-yayin onayı olmayan koşuda Etsy'ye yazmaz (okuma ve yeni taslak açma hariç). Yazan yeni ya
  da eski iş akışına önce kapı şablonu eklenir.
- Okuma ve kuru koşu istenen an başlatılır; sırayı kilit tutar, kilit hiçbir koşuyu iptal etmez (en fazla 120 dk bekler, aşarsa iş
  yapmadan FAIL).
- ETSY TOPLU YAZIM (state, medya/ZIP/video yükleme ve silme, yayın, fiyat, etiket, açıklama dahil tüm yazımlar):
  1) Yedek (Drive) + kuru koşu + tek bağımsız inceleme, sonra Serdar PLAN onayı.
  2) Pilot: tek ilan yazılır; canlı sayfayı Claude kontrol eder, linkini Serdar'a verir; kalanlar için PILOT onayı Serdar'dandır (Serdar 25 Ara 2026).
     TEK ONAY (Serdar 1 Oca 2027 22:25 TR "Evet"): kararı verilmiş metin, görsel ve kapak yazımında iş başına tek GitHub onayı yeter. Sistem 1 ilan yazar, geri
     okur, temizse kalanları kendiliğinden yazar, farkta durur; canlı sayfaya yazım sürerken bakılır. Ayrı PILOT onayı istenmez. Yayın ve silme bunun dışındadır, ayrı onay ister.
  3) Kalanlar partiler hâlinde; partiler arasında yeni plan sorusu yok (GitHub'daki yayın onayı her yazım koşusunda yine istenir).
     Her ilanda geri okuma + canlı sayfa doğrulaması. FAIL, son okuma farkı ya da karar değişikliğinde DUR + kısa rapor.
     Kota bitince kaldığı yerden sürer; ilan yarım bırakılmaz.
  4) Her partide tek satır, sonda toplu rapor; Merkez kontrol eder.
- KILIT: Aynı anda tek Etsy koşusu, `scripts/etsy/kilit_bekle.py` ile; GitHub `concurrency: etsy-token` KULLANILMAZ. Kilit adımı
  token indirmeden ve ilk Etsy isteğinden hemen önce gelir; Etsy koşularının yazdığı Drive durumu kilitten SONRA indirilir.
  Kurulum aşağıda.
- KILIT SURESI: Kilidi tutan koşuda uzun Etsy dışı iş (OCR, görüntü işleme, toplu indirme) yapılmaz. Tek istisna
  yd-kapak-yukle.yml; başka iş akışına genellenmez (aşağıda).
- KOTA SINIRI: 10. Serdar açıkça söylemeden değiştirilmez, yeni eşik önerilmez. Bütün roller ve varsayılanlar için tek değerdir;
  kaynak `etsy_common.KOTA_SINIRI`. Başlamadan önce "tahmini istek + 10" kota aranır. Toplu iş ilan başına `api.kota_kapisi(...)` çağırır.
- ETSY OKUMA YOLU OLCUMU: Etsy'ye yazan kodun kullandığı her okuma ucu ve değer listesi, kod ve sahte Etsy yazılmadan önce salt
  okuma koşusuyla gerçek Etsy'de ölçülür; sahte Etsy bu ölçümden kurulur. Bilinen ölçümler aşağıda.
- TOKEN: Tek kaynak Drive `ASTROLOVE/TEMP/ETSY_TOKEN.json`; yenilenen token her koşuda geri yazılır (`docs/SECRETS.md`).
- Hiçbir sır loga yazılmaz; token değerleri `::add-mask::` ile maskelenir.
- Etsy API'nin göstermediği alan panelde boş sayılmaz.

## Ayrıntı: kilit, anahtar, kota, taslak

- Token sahibi: Drive `ASTROLOVE/TEMP/ETSY_TOKEN.json` tek kaynaktir; yenilenen
  refresh token her kosuda geri yazilir (bkz. docs/SECRETS.md). Ayni anda tek
  Etsy kosusu: `scripts/etsy/kilit_bekle.py` (28 Eyl 2026, Serdar onayi; GitHub
  `concurrency: etsy-token` KULLANILMAZ, bekleyen kosuyu iptal ediyordu). Yeni Etsy
  workflow'u: `permissions: actions: read` + token indirmeden ve ilk Etsy isteginden hemen
  ONCE `GH_TOKEN: ${{ github.token }}` ile `python3 scripts/etsy/kilit_bekle.py` adimi (Serdar 7 Kas: checkout, kurulum ve
  Etsy disi girdi indirme kilitten once olabilir; token ile Etsy kosularinin yazdigi Drive durumu (DURUM, plan) kilitten SONRA
  indirilir; sira dogrulugu degismez, kilit_bekle.py kendinden once olusan tum aktif kume kosularini bekler).
  Zamanlanmis router mesgulse turu atlar (`--mod atla`).
  KILIT SURESI (Serdar 23 Eki): Etsy kilidini tutan kosuda uzun Etsy disi is (OCR, goruntu isleme, toplu indirme) yapilmaz;
  Etsy okumasi biter bitmez kosu biter (ham veri Drive'a), isleme kilitsiz ayri is akisinda yapilir (kagit-tara 39947456694
  OCR boyunca kilidi 90+ dk tuttu, pilot kuru plani bekletti).
  ISTISNA (Serdar 31 Eki, karar 6b): yd-kapak-yukle.yml (1st Anniversary galeri yukleyicisi) kilidi is akisinin EN BASINDA alir; girdi
  indirme (en fazla 15 dk) kilit altindadir. Gerekce (bagimsiz inceleme 30 Eki): canli okuma ile yazim arasinda baska Etsy kosusu
  araya girmesin. Sure butcesi kilit anindan sayilir (KILIT_T0; azami_dk <= 75) ve YD kapak adimi 95 dk ile sert sinirlidir; kilit
  tutma ~120 dk altinda kalir. Bu yalniz TEK bekleyen kosu icin gecerlidir: kuyrukta arka arkaya bekleyen kosularin beklemesi
  toplanir (kilit_bekle.py onceki her aktif kosuyu bekler). Baska is akisina genellenmez.
- KURAL (tum oturumlar): Etsy kosusunu istedigin an baslat; kilit sirayi kendisi tutar,
  hicbir kosu iptal edilmez (bekleme en fazla 120 dk, asilirsa is yapmadan FAIL).
  GUNCELLEME: "istedigin an" yalnız okuma ve kuru koşu içindir. Yazım modu yalnız Serdar onaya hazırken başlatılır (YAYIN KILIDI, 18 Ara 2026).
- KOTA SINIRI: "Etsy kota sınırı 10 (Serdar 15 ve 24 Eki). Serdar açıkça söylemeden değiştirilmez; yeni eşik önerilmez."
  Tek deger: kosu/ilan baslangic esigi ve her istekten once sert taban = 10, tum roller (genel, pod-audit, siparis, router)
  ve tum betik/is akisi varsayilanlari (`--quota-min` vb.). Kaynak `etsy_common.KOTA_SINIRI`. 23 Eki esikleri (genel 481/430,
  pod-audit 2068, router 400, siparis 415, ihtiyac kapisi 430) ve config/etsy_kota_esik.json KALDIRILDI (24 Eki).
  Toplu isler ilan basina `api.kota_kapisi(...)` cagirmali (su an yalniz beyan_marka_yaz toplu).
  GUNCELLEME: "su an yalniz beyan_marka_yaz toplu" bilgisi eski; 25 Ara 2026'da test dışı 50 betikte `kota_kapisi(` geçiyor (depo taraması). Kural aynı.
- **updateListing bir TASLAGI otomatik yayina alir** (7 Eyl 2026 olcumu: gece
  aciklama guncellemesi 72 taslagi `active` yapti; `state_timestamp` = PATCH ani).
  Toplu guncellemede "ilan taslak kalir" varsayimi YAPILMAZ: yazmadan once state
  okunur, taslak kalmasi gerekiyorsa o ilan guncellenmez ve Mo'ya sorulur.

## Ayrıntı: okuma ölçümleri

- ETSY OKUMA YOLU OLCUMU (Merkez dersi, Serdar 7 Kas onayi): Etsy'ye yazan kodun kullandigi her okuma uc noktasi ve hedef deger
  listesi (ulke kodu, enum) kod ve sahte Etsy yazilmadan once salt okuma kosusuyla gercek Etsy'de olculur (salt okuma, onaysiz;
  Etsy bolumu 1. madde); sahte Etsy bu olcumden kurulur. Bilinen (7 Kas, tek olcum): shipping profile destinations ucu kesik
  doner (limit=100 -> 1, parametresiz 25; teshis 42359284764); profil GET ve magaza profil listesi 125/125 ayni; 25'in kati
  kesik okuma DUR verir; Etsy ulke listesinde CI ve XK yok.
