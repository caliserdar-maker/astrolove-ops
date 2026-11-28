# RAPOR D77: DUR (2. tur bagimsiz inceleme 2 YUKSEK bulgu; CLAUDE.md KALITE 6)

Durum (28 Kas): kalan 77 cift KOSULMADI. main'deki galeri-yeni-altin.yml hala d183134f (tek cift, CL pilotu); yeni kod yalniz
standart-499-ornek dalinda (f3966429). Etsy / Drive yazimi yok. Kart ornekleri (C1-C3) yerelde hazir, Actions'ta KOSULMADI.

## 2. tur YUKSEK bulgular (Serdar / Merkez karari gerekli)
1. Canli eslesme kapisi (hazirla.py, 300x225 MAD <= 1.9) yakin varyantlari ayirt etmiyor: CL final19 kartlarinda bir yazi satiri
   silinmesi 0.49-0.59, poster isim / mesaj bandi baska ciftle degisince 1.05-1.11, poster orta bolgesi aynalaninca 1.52-1.84 (hepsi PASS).
   Benim "farkli kartlar en az 2.80" olcumum yalniz MB / DB arasindaydi (zayif test).
2. Canli r11 buyuk olasilikla W01_KAPAK degil W11_CI: ci_renk_toplu.py:2 ("Serdar 30 Eki: CI gorseli W01 kapak degil, renk karti"),
   galeri-ci11-yukle.yml:21 (kaynak wa_ci = TEMP/WA_CI_KART/<damga>/<CIFT>_W11_CI.jpg). Onayli CL paftasindaki "W01 (r11 CI)" (RAPOR_D.md)
   canli kart OLMAYABILIR. r10 (id 8764250162, v11 oncesi) kaynagi da dogrulanmadi.

## Duzeltme: benim onceki iddiam
- "C2 bilinen PASS = canli W05 baytlari (md5 df97c65b)" YANLIS. df97c65b, 29 Eki'deki P1G oncesi W05'in (Drive kart_kosu 40879133310) md5'i;
  canli W05 6 Kas'ta p1g ile degisti. kartlar.py'deki kontrol iki surec ici cizimi karsilastiriyor (zayif test). Dogru referans:
  TEMP/P1G_W05_20261106_090016 MANIFEST_W05 sha256 (inceleme onerisi; okunmadi).

## Oneri (karar icin; uygulanmadi)
1. Canli eslesme: 300x225 MAD yerine tam cozunurlukte piksel farki p99.9 <= 12 ve max <= 45 (eski78_gorsel_uret / p1g_kart bant disi
   esigi, Serdar onayli, JPEG yeniden kodlama gurultusu); CDN kopyasi farkli boyuttaysa CDN boyutunda. Yakin varyant bilinen FAIL'leri
   (satir silme, poster bandi degisimi) ile denenir.
2. r10 / r11 kaynagi: POSTER_GALERI_CI11/KOSU ve galeri yukleme kayitlarindan (SONRA_<ilan>.json yukleme_kaydi sha256) dogrulanir;
   r11 = WA_CI_KART/<damga>/<CIFT>_W11_CI.jpg ise is akisi o dosyayi isler. Dogrulanana kadar r10 / r11 D disinda (yalniz r03, r06-r09).
3. C2 referansi: kart isinde MANIFEST_W05 sha256 ile bayt karsilastirmasi + Pillow surumu dogrulamasi (11.0.0).
4. 77'den once 6 ciftlik ara kosu (farkli burc aileleri, kisa slogan, uzun cift adi): halka referansinin ve metin kapisinin gercek
   veride yanlis DUR orani olculur.

## ORTA / DUSUK (ozet; ayrinti inceleme raporunda)
- Kisa sloganlarda (18 cift) tek OCR harf hatasi oran < 0.90 -> yanlis DUR riski; uzun cift adlarinda (5 cift, tahmin) baslik bolgeyi
  asar -> beklenen DUR; halka referansi yalniz CL'de olculdu (2 px izgara, 3 px pay); yedek damgasi listeleme hatasinda sessizce eskiye
  kayabilir; liste modu esigi 8 (gercek 10); tum dosyalar islenmezse DUR nedeni bos; C3 bant ici zemin farki denetlenmiyor;
  kart isinde Pillow surumu dogrulanmiyor.

## 1. tur bulgularinin durumu (2. tur incelemesine gore)
Kapandi: 1, 2, 3, 4, 6, 9, 15, 17, 19. Kapanmadi: 5. Kismen: 7-8, 16.
