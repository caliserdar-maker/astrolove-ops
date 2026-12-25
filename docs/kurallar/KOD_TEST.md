# Kod, test ve kapı kuralları

Bağlayıcıdır. "Ayrıntı" bölümleri 25 Aralık 2026 tarihli eski CLAUDE.md'den aynen taşındı; düzeltmeler "GUNCELLEME" diye yazıldı. Eski metindeki "Mo" yerine Serdar okunur.
Çelişkide `CLAUDE.md` geçerlidir. Eski dosyanın tamamı: `arsiv/CLAUDE_20261225.md`.

## Test 3 dersleri

- Test, birkaç dakika önce main'e giren DOĞRULANMAMIŞ kodla başlatılmaz.
- Aynı koda aynı anda tek oturum dokunur.
- Hata ayıklarken de en geç 2 dk'da bir Serdar'a tek satır durum yazılır.
- Test sonucu maskelenmez: test komutu tek başına koşar, çıkış kodu ayrı kontrol edilir; boru, `|| true` ya da `&&` zinciri sonucu
  gizlemez (boru gerekiyorsa `set -o pipefail`). FAIL varken commit, push ve koşu YOK.
- Yeni test/araç ilk sürümde hızlı tasarlanır (yalnız gereken boylar, paralel). Bilinen darboğaz kapatılmadan test/sipariş başlamaz.

## Yerel deneme, temiz kopya, TEST AGI

2. Iterasyon YERELDE: kucuk ornek (6 poster / 1 cift) ile 60 sn altinda
   test. Actions yalniz yerelde temiz cikan surum icin, en fazla 1 kez.
   GUNCELLEME: FAIL olan iş yerelde düzeltilip temiz çıkınca bir kez daha (CLAUDE.md, HIZ VE KALITE 2).
   TEMIZ KOPYA VE KABUK TESTI (Merkez dersi, Serdar 7 Kas onayi; 5-6 Kas): Actions'a gidecek kod yerelde commit'in temiz
   kopyasindan (git archive ya da yeni klon) test edilir; `git check-ignore` ile commit'e girmeyen dosya taranir (6 Kas galeri78
   kosu 42282343035: fonts/ .gitignore). Is akisi (yml) kabuk adimlari push oncesi yerelde sahte aracla ve is akisinin kullandigi
   kabukla kosulur (varsayilan `bash -e`; `shell: bash` adimi `-eo pipefail`); yeniden deneme / cikis kodu toplayan adimda
   `set +e` ya da `|| RC=1` (5 Kas ornament 78 toplama). Sahte aracin taklit ettigi cikti gercek aracin bilinen davranisiyla
   (resmi belge ya da onceki salt okuma kosusunun logu) karsilastirilir; liste
   ciktisini ayristiran kapi beklenmeyen ciktida DUR verir (6 Kas ornament-taslak pilot 42290409207: rclone lsf klasorleri de listeledi).
   Gecmis okuyan test (git show, eski commit) temiz kopyada tam gecmisli yeni klonla kosar; git archive ve sig klon bu testte yanlis FAIL verir (Merkez dersi, 7 Kas test_printful_5x7). Gecmis okumayan testte git archive yeter.
   Gecmis ya da uzak dal okuyan testler (Serdar 9 Kas "ok"): scripts/prodigi/test_printful_5x7.py git gecmisi okur (ustteki kural: tam gecmisli yeni klon); scripts/kapak78/test_p1g_kart.py CI_KOK verilmezse origin'den kapak-ci-ref-20261029 dalini, scripts/siparis_dijital/test_tag_kerning.py KISISEL_KOK verilmezse origin'den kisisel-v1 dalini ceker (origin'i olan klon gerekir; git archive kopyasinda bu iki degisken verilir: CI_KOK = o daldaki ref/kapak_ci klasoru, KISISEL_KOK = o daldan cikarilmis scripts/kisisel ve assets'in koku). Uc test de bu kosullar saglanmis ortamda gecmeli.
   (10 Ara, bilgi notu; kural degistirmez) scripts/siparis_onizle/test_isim_zemin_ref.py (#121) siparis-giris ESKI_RENK_REF commit'ini `git show` ile okur: o commit yerelde yoksa `git fetch --depth=1 origin <ESKI_RENK_REF>` gerekir (CI: hat-o3-test fetch eder; git archive kopyasinda kosmaz, FAIL + fetch ipucu verir).
   Kabukta karsilastirma (case, [ ], grep) bos degiskenle yapilmaz: once [ -n "$X" ] kontrolu, bossa DUR (Merkez dersi, 7 Kas: bos DAMGA case deseninde her JSON'a eslesti, olculdu).
   Alt surec cagrilarinda mutlak yol kullanilir (8 Kas: goreli yol FAIL, Merkez oturum kaydi); yeni kapi her modla (kuru dahil) test edilir.
   TEST AGI (Merkez dersi 9 Kas 2026; Serdar 9 Kas "ok" ve 11 Kas "A"): yeni ya da degisen test gercek dis aga cikmaz. Test edilen kodun her dis ag cagrisi (or. Etsy, Printful, Printify, Prodigi, Metricool, Google / Drive, GitHub API, gorsel indirme) taklit edilir; test surecinde ag bastan kapatilir (emsal: scripts/sosyal/test_metricool_yedek.py:19-25); dis aga cikan alt surec araclari (rclone, curl, gh vb.) PATH'e konan sahte aracla degistirilir (emsal: scripts/etsy/test_kolye_pazar.py:73-85); alt surecte kosan Python kodunda da ag kapatilir ya da dis cagri taklit edilir. Kapatilan aga giden cagri testi FAIL eder. Istisna: yalniz scripts/kapak78/test_p1g_kart.py ve scripts/siparis_dijital/test_tag_kerning.py testlerinin origin'den dal cekmesi (git fetch). Olay: 9 Kas PET KATALOG yerel denemesinde 7 senaryo sahte token ile gercek aga cikmaya calisti.

## KALITE KURALLARI

1. Etsy'ye yazan yeni ya da değişen kod (kapı dahil), yazım koşusundan ÖNCE işi yapmamış tek ajana bağımsız incelemeye verilir
     ("bunun neden yanlış olduğunu kanıtla"); bulgular düzeltilmeden koşu yok. İncelemeden sonra yazım yolu yeniden değişirse
     değişen kısım da incelenir. (4 Kas: YD talimat kapı kodu incelenmeden main'e alındı, 2 dk sonra 77 ilan yazıldı.)
  2. Testlerin çıkış kodu: "Test 3 dersleri" bölümündeki "Test sonucu maskelenmez" maddesi (tek başına koşum, ayrı çıkış kodu, pipefail, FAIL'de commit/koşu yok).
  3. Her kapı ve test bilinen PASS + bilinen FAIL örneğiyle denenir. Yalnız kendi kurduğu veriyi doğrulayan (FAIL veremeyen) test
     kanıt sayılmaz; raporda "zayıf test" diye yazılır. (4 Kas: YD c testi kendi sahte verisini doğruluyordu.)
  4. KAPI GEVŞETME YASAĞI (Serdar 1 Kas "b" + 4 Kas): kapı tanımı gevşetilmez, yalnız sıkılaştırılır. Ölçüm bölgesini daraltan,
     payı büyüten, eşiği gevşeten değişiklik gevşetmedir; Serdar onayı olmadan yapılmaz. Ölçüm ile üretim aynı parametreyle çalışır;
     farklıysa raporda yazılır. (4 Kas: ornament Kova kapısının ölçüm payı 24 -> 66 px büyütüldü, üretim 24 px'te kaldı: kör bant.)
     Sıkılaştırma da önce tipik ve en kötü veriyle ölçülür; "temkinli" diye ölçülmeden kapı konmaz, onaylı planın tanımını
     değiştiren sıkılaştırma Serdar'a sorulur (Merkez dersi, Serdar 7 Kas onayı; 6 Kas gece: ornament sipariş hattında
     tarih_alt_795 ve 32 px eşitliği ölçülmeden konmuştu, siparişlerin çoğunu düşürecekti).
  5. ORTAK ISTEMCI VE GERCEK TEST (Merkez dersi, 7-8 Kas): Etsy'ye yazan yeni kodda yazma cagrisi ortak istemciden (etsy_common) gecer ya da ayni fonksiyonda metin yasak kapisi cagrilir (onayli ornek: ornament_kargo.py:128-132, Serdar 7 Kas "A"); mevcut tarama testi (test_ai_beyan C) yalniz aciklama govdeli dogrudan requests cagrilarini tarar, genis tarama ayri is. Testler gercek fonksiyonu calistirir (mutasyon denemesi: kod bozuldugunda test FAIL vermeli). Kod push'undan sonra o push'un tetikledigi CI kosulari okunur, yesil olmadan "bitti" denmez (7 Kas: ihlal bad682d ile girdi, sonraki 6 push'un CI'i FAIL verdi).
  6. INCELEME TUR SINIRI (Serdar 8 Kas, token plani onay 3): bagimsiz inceleme en fazla 2 tur. 2. turdan sonra kalan kucuk duzeltme (kural, kapi ya da yazim yolu degistirmeyen) testle kanitlanir. 2. tur yeni YUKSEK bulgu verirse DUR, Serdar'a tek satir. Etsy'ye yazan yol ve musteriye dokunan islerde KALITE KURALLARI 1 aynen surer (yazim yolu incelemeden sonra degisirse degisen kisim yeniden incelenir; bulgular duzeltilmeden kosu yok). Inceleme odagi degisen kisimdir; inceleyene ilgili karar dosyalari, onceki sonuclar ve degisen kodun cagirdigi moduller de verilir (tam baglam, asagidaki madde).
  7. KALITE ONCE (Serdar 8 Kas "Katiliyorum"): bir tasarruf (Claude kullanim kotasi, token) kurali bir kalite kuraliyla (bagimsiz inceleme, kapi, test, pilot, yedek, Etsy toplu yazim adimlari, siparis kesintisizligi, musteriye dokunan eylem onayi) catisirsa kalite kazanir; Serdar'a tek satirla yazilir. Claude kullanim kotasi baskisi kalite adimi atlama gerekcesi degildir.
- 29 Eki: pilot görülmeden 18 ilana CI kapak yazıldı (pilot onayı kuralının nedeni).
- 1 Eki: `--is` hatası main'e gitti; 4 Kas: poster kuru betiğinde test 13/14 FAIL iken grep çıkışı zinciri sürdürdü, commit + koşu gitti (test sonucu maskelenmez kuralının nedeni).
- 9 Ara: bulut oturumu eksik girdide durdu (görev öncesi girdi kontrolünün nedeni).
