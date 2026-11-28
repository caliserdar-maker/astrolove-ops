# RAPOR D6: 6 ciftlik ara kosu -> DUR (canli eslesme esigi gercek veride yanlis DUR; yeni esik karari gerekli)

Kosu: galeri-yeni-altin `46172902806` (main 779bfcb1, mod uret), 28 Kas 17:53 UTC; ciftler CANCER_LIBRA, SAGITTARIUS_SAGITTARIUS,
ARIES_CANCER, GEMINI_TAURUS, AQUARIUS_AQUARIUS, PISCES_PISCES. Ayrinti: `docs/standart499/kosu_46172902806/` (DURUM.md, SONUC / HAZIRLA json).
Uretim YOK (6/6 hazirla DUR), Drive'a yeni gorsel yazilmadi, Etsy YOK. 77 cift KOSULMADI.

1. Onayli canli eslesme kapisi (tam cozunurluk p99.9 <= 12, max <= 45; Merkez 28 Kas karari 1) gercek Drive asli / Etsy CDN kopyasinda
   6/6 cift, 30/30 islenecek dosyada yanlis DUR verdi. Ayni kart olcumu (kaynak: HAZIRLA json, canli yedek 20261106_090016):
   p99.9 15-54, max 46-162 (en yuksek W03; W09 PW en dusuk). Neden (tahmin): Etsy CDN yeniden kodlamasi (onayli esik CDN kopyasini taban alan
   bant duzenlemesinde olculmustu, Drive asli / CDN arasi icin degil).
2. Bilgi olcusu (yarim cozunurluk + Gauss 1 px) ayni kartlarda: p99.9 5-15, max 9-37 (36 dosya; W01_KAPAK haric).
   Sentetik yakin varyantlar (satir silme, poster bandi degisimi, aynalama) bu olcude p99.9 55-219 (yerel test, sahte Drive; gercek yakin
   varyant olculmedi).
3. KAYNAK DOGRULAMA (Merkez karari 2) sonucu, 6/6 ciftte ayni: canli r11 = WA_CI_KART/20261030_190059/<CIFT>_W11_CI.jpg (yumusak p99.9 5,
   max 9-13); W01_KAPAK DEGIL (yumusak p99.9 211). Canli r10 = POSTER_GALERI_V11/20261029_103607/<CIFT>_W10_WP.jpg (yumusak p99.9 6,
   max 11-14). Sonuc: onayli CL paftasinda (kosu 46161491148) islenen "W01 (r11)" CANLI KART DEGILDI; r11 icin dogru taban W11_CI.
   POSTER_GALERI_CI11/KOSU dosya listesi Drive'da (OFIS/GALERI_YENI_ALTIN/<CIFT>/46172902806_1/CI11_KOSU_LISTE.txt).
4. Diger kapilar (metin OCR, cikti, halka referansi, uzun ad basligi) bu kosuda calismadi (hazirla'da durdu); yanlis DUR oranlari olculemedi.

## Karar gerekli (oneri; uygulanmadi)
A) Canli eslesme kapisi: yumusak olcu (yarim cozunurluk + Gauss 1 px) p99.9 <= 25 ve max <= 60. Olcum: ayni kart en cok 15 / 37 (36 dosya),
   sentetik yakin varyant en az 55 (p99.9). Tam cozunurluk olcusu rapora bilgi olarak yazilir. (Yeni esik: Serdar / Merkez onayi.)
B) r10 / r11: kaynak dogrulandi (madde 3). r10 = W10_WP, r11 = W11_CI (WA_CI_KART 20261030_190059) D'ye alinsin mi? (Baslik boyama;
   W11_CI'nin baslik bolgesi ayrica olculur.) CL paftasi r11 icin W11_CI ile yeniden uretilir.
C) A onaylanirsa ayni 6 ciftle ara kosu tekrarlanir (diger kapilarin yanlis DUR orani), temizse 77.
