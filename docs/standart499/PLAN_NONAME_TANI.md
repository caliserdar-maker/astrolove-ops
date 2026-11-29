# PLAN: No Names ornegi kapi a tanisi (Serdar 29 Kas "Ok"; sira: kartlar -> D -> tani)

Durum: plan. Kosu YOK (kart78 ve D bitince). Esik DEGISMEZ (kapi gevsetme yasagi). Gorsel, onaydan once yazilmaz.

## Olcum (kaynak: kosu 46180946372 KAPI_A satiri; RAPOR_KART.md)
ana_ort 0.51 > 0.5 (FAIL); ana_p999 9 <= 10, dis_ort 0.459, kume 2 px: PASS. Iki denemede ayni.

## Koddan bilinen (dosya:satir)
- kapi a ana_ort = ana kutusunda, kanal basina sigma 2 Gauss bulanik farkin en buyugunun ortalamasi (motor_gpt d2b414ee siparis_kapi.py:45-49).
  Isim / tagline bandi yalniz dis_ort'tan cikarilir; ana_ort'u etkilemez. Isimden bagimsiz olmasinin nedeni bu.
- HALKA_DUZELT=1 son kodlamayi degistirir: ana kopya YCbCr titresimli q100 (halka_yama/renk_uyum.py:85-89, halka_kodla.ycc_kaydet);
  kaynak kayipsiz ara kopya (renk_uyum.py:40-42). Kapali iken eski yol: RGB titresim + q100 (renk_uyum.py:90-100).
- Hipotez (OLCULMEDI): 0.01'lik asim titresim / kodlama farkindan, sembol cizgisinden degil.

## Tani kosusu (yalniz sentetik girdi; musteri verisi YOK)
Ayni CL kaynaklari, MB 11x14, isimler CANCER / LIBRA, mesaj "Two Signs, One Story":
1. HALKA_DUZELT=1 (bugunku yol) ve HALKA_DUZELT=0 (eski yol): kapi a sayilari yan yana.
2. ana_ort ayrisimi (yalniz olcu): ana kutusunda sembol (ana alfa > 127) ve zemin pikselleri ayri ortalama; satir / sutun profili;
   en yuksek farkin yeri (kutu ici koordinat). Isi haritasi kucuk onizleme (<= 1600 px) dala.
3. Isim bagimsizligi: EMILY / SERDAR ve CANCER / LEO ciftiyle ayni olcu (RAPOR_KART risk satirini dogrular ya da curutur).
Bitti: 3 olcu tablosu + kok neden cumlesi (olcuyle). En cok 2 kosu.

## Sonuc yollari (karar Serdar'in)
(1) Asim kodlama / titresimden ve gercek kusur yoksa: olcuyle esik onerisi (yalniz oneri; kapi gevsetme Serdar onayi ister).
(2) Gercek kusur (sembol cizgisi / renk) varsa: duzeltme yolu + isim on testi.

## Merkez'den istenen (musteri verisi kurali nedeniyle bu oturum acmaz)
19 Kas sonrasi MB baski siparislerinin KAPI.json kapi a sayilari (ana_ort, ana_p999, dis_ort, PASS). Yalniz sayilar; isim / siparis no gerekmez.
