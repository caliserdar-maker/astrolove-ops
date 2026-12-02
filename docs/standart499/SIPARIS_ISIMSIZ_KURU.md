# No Names siparisi: burc adi YAZILARI OLMADAN uretim, kuru yanit (2 Ara 2026, dispatch YOK)

Musteri istegi (Merkez): alttaki "Aquarius" / "Pisces" yazilari olmasin. Iki kucuk burc sembolu ve sonsuz sembolu kalsin; tagline varsayilan olarak kalir.
Kaynak: kod okuma. Motor d2b414ee `motor_gpt/olustur_alfa_sablon.py`; ust yazim katmani `scripts/siparis_onizle/halka_yama/`. Siparis no ve kisisel veri yok.

## 1) Bugun altta basilanlar (2:3 ana kopya 7200x10800 koordinati; 8x10 teslim bu ana kopyadan olcu.py yontem B ile)
Kaynak: olustur_alfa_sablon.py:1-4, 20, 61-105.
- Kucuk semboller: iki burc sembolu (kucuk1 = AQUARIUS, kucuk2 = PISCES). Merkez y 7078.5; x = altindaki ismin merkezi.
- Isim satiri: `isim1 ∞ isim2` ortali (x 3600), Cinzel 500 BUYUK harf, taban y 8062, isimle sonsuz arasi 465 px.
  - No Names'te isimler burc adlaridir: AQUARIUS ve PISCES.
  - Sonsuz sembolu bu satirin ortasinda durur (y 7945.5).
- Tagline: "Two Signs, One Story", EB Garamond Italic 372 punto, ortali, taban y 9271.
- Bunlarin disinda bu sablonda alt yazi yok. Ust kisimda ana sembol ve cember var.

## 2) Burc adlari olmadan: secenek YOK, kod degisikligi gerekir
Bos isim verilemez; uretim de, kapilar da isim bekliyor:
- `yaz("")` bos alfada `xs.min()` ile coker (olustur_alfa_sablon.py:44-48).
- Kapilar isimlere dayanir:
  - siparis_kapi c: isim1 solda, kucuk1 isim1'in ustunde (`halka_yama/siparis_kapi.py:83-90`).
  - siparis_kapi d: isim alfasi, bagimsiz cizimle IoU >= 0.985.
  - siparis_kapi a: serbest bolge isim kutularindan kurulur (`siparis_kapi.py:30-35`).
  - siparis_kapi b: dE00, isim1 / isim2 ogeleri dahil (`:64`).
  - kesit_olcum: isim satirinda 3 kume ister: isim1, sonsuz, isim2 (`kesit_olcum.py:217-229`).
  - siparis_v2_girdi / kesit girdi: No Names'te uretim isim = burc adi denetimi.

En kucuk degisiklik (yeni bayrak, ornegin ISIM_YAZISI=0; motor d2b414ee'ye dokunmadan, yalniz halka_yama ust katmani ve kapilar):
1. `halka_yama/siparis_uret.py`: sablon her zamanki gibi burc adlariyla kurulur, boylece sembol yerleri No Names ile ayni olur. Motordan once `isim1` ve `isim2` ogeleri ALFA'dan cikarilir. Kapilar icin tam sablonun bir kopyasi ayri tutulur.
2. `halka_yama/siparis_kapi.py`:
   - c: isim1 yerine sablondaki isim konumu kullanilir.
   - d: IoU yerine "isim kutularinda murekkep yok" denetimi gelir (goruntuden; sablon kutusu + pay).
   - b: isimler olmadigindan dE00 listesinden cikar.
   - a: serbest bolge REF_ALFA isim kutularindan surer.
3. `kesit_olcum.py`: isim satirinda tek kume (sonsuz) ve ortada olmali.
4. `siparis_v2_girdi.py` ve yml: bayragi isteğe ve uretim ortamina tasir.
5. Testler (her biri bilinen PASS + bilinen FAIL):
   - isimsiz poster PASS;
   - isim izi kalan poster FAIL;
   - sonsuz kaymis poster FAIL;
   - eski yollar aynen.
6. Bagimsiz inceleme.

Tahmin: 2-3 saat kod + test + inceleme (tahmin). Ardindan 1 ornek kosu.

Kapi a'ya etkisi: ana bolge degismez, ana_ort ayni kalir. Bunun dayanagi: 29 Kas olcumunde isim degisince ana_ort degismedi (CL_EMILY_SERDAR_HD1 0.51 = CL_HD1). Isim alanlari serbest bolgede oldugu icin dis_ort da isim yoklugundan etkilenmez. Bu bir cikarim; isimsiz posterde olcum yok.
Halka kapisi (ana sembol halkasi) ve kirmizi nokta: isimden bagimsiz (cikarim).

## 3) Bosalan alanin duzeni (Serdar karari; ornek gorsel gerekir)
- (A) En kucuk degisiklik: hicbir oge yer degistirmez.
  - Kucuk semboller AQUARIUS / PISCES yazilarinin merkezlerinin ustunde kalir (y 7078.5).
  - Sonsuz ortada, eski isim satirinda (y 7945.5) tek basina durur.
  - Tagline yerinde kalir.
  - Isimlerin yeri bos kalir: semboller ust kosede, sonsuz daha asagida; ucgen gibi bir dizilim olusur.
- (B) Semboller sonsuzla ayni satira iner (`♒ ∞ ♓`): yeni tasarim. Kapi yerleri de degisir; daha cok kod gerekir. Onayli tasarim yok.

Oneri: (A) ile sentetik 1 ornek kosu. Icerik zaten musteri verisi icermiyor. Ornek, Serdar'a gercek oranda (8x10) gosterilir ve onay alinmadan siparis dispatch edilmez.
Teslim hedefi 07:00 TR: kod onayi en gec ~01:00'de gelirse hedef tutar (tahmin).
