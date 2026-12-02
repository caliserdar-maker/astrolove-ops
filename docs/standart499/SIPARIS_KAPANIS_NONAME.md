# Ilk No Names siparisi: KAPANIS (3 Ara 2026; Merkez: siparis kapandi, Serdar iki dosyayi gonderdi ve Complete order yapti)

Isim, siparis no ve adres bu dosyada yok. Drive siparis dosyalarina dokunulmadi.

## A) SIPARIS_DERSLER.md'ye eklenecek dersler (48-51) (main'e yazim onayi bekliyor)

48. **"Digital, No Names" + isim_duzen B.**
    - Isimsiz siparis siparis_v2'den gecer: `format="Digital, No Names"`.
    - Etsy'de yalniz Format / Color / Size gelir; cift `listing_id` -> `pod78_ids.csv` ile dogrulanir.
    - Musteri "burc adi yazisi olmasin" derse `isim_duzen=B` kullanilir (Serdar KARARLAR_20261202_137):
      - kucuk1 sonsuz kucuk2 tek satir, sonsuz x 3600'de, aralar 600 px (2:3);
      - satir, cember / ana blogunun alti ile mesaj ustu arasinda ortada.
    - Kapi tanimlari B'de degisir:
      - b: isimler dE disi;
      - c: sira / orta / ayni satir;
      - d: isim kutusunda izinli oge disi altin orani <= 0.01 (olcum: isimsiz 0, isimli 1.05);
      - kesit: 3 bant.
    - `isim_duzen` bos birakilirsa burc adlari basilir; dispatch'te dogru girdi elle verilir.
49. **Musteri secimi beklenirken iki secenek birden uretilir.**
    - Iki ayri siparis_v2 kosusu aynı anda kosabilir: farkli ref, ayni girdi.
    - Cikti kosuya ozel `V2_<kosu no>` klasorlerine gider; ustune yazma olmaz.
    - Raporda klasor -> secenek eslemesi yazilir (kopyalama yok).
    - Dal ref'inden kosan siparis kosusunu `kosu_sil` (yalniz main) silmez. Kendi baslatilan kosu GitHub API ile silinir ve HTTP 404 dogrulanir.
50. **Dispatch onayi oturumda Serdar'dan gelir.**
    - Merkez'in "dispatch" mesaji (baska oturum) Code oturumunun izin denetiminden gecmedi: gercek siparis dispatch'i engellendi.
    - Serdar'in bu oturuma yazdigi "dispatch onaylıyorum" ile kosuldu.
    - Siparis dispatch'inden once Serdar'in oturum ici onayi alinir. Merkez yalniz komut / parametre listesini hazirlar.
51. **Birlestirmeden sonra gelen commit ana dalda yoktur.**
    - PR #70 birlestirildiginde B boslugu 300 px idi. 510 ve 600 px commitleri birlesmeden SONRA dala geldi; yeni PR (#71) gerekti.
    - Merge'den once PR head SHA'si Merkez'e yazilir.
    - Merge sonrasi `git merge-base --is-ancestor <dal> origin/main` ile ana dal kontrol edilir.
    - Dal kullanilmaya devam edecekse yeni PR acilir.

## B) KARARLAR_138 (B kalici secenek) icin kalan isler (BASLATILMADI, yalniz liste)
1. **4 renk ornegi.** B duzeni (isim yok, sembol sonsuz sembol, 600 px; KARARLAR_20261203_11) siparis_v2'de yalniz Midnight Blue'da var.
   - Deep Black / Parchment White / Champagne Ivory icin sentetik ornek.
   - Ayni cift, 8x10 dijital; kapilar a-i, kesit, halka.
   - Not: siparis_v2 bugun yalniz MIDNIGHT_BLUE (diger renkler siparis-giris, eski kapilar). Once renk yolu karari gerekir.
2. **Skill adimi.** `astrolove-siparis` skill'ine:
   - "No Names / isimsiz (B)" siparis adimi: format, isim_duzen, iki secenek, onay sirasi;
   - ders 48-51.
3. **Musteri sablonu taslagi.** No Names siparisinde "burc adi yazisi olsun mu?" sorusu ve onizleme mesaji. Yalniz Drive taslagi; gonderim Serdar.
4. **PR #71 (600 px).** Serdar karari "iki kat uygun" (KARARLAR_20261203_11): B bosluk varsayilani 600 px. PR #71'i Serdar birlestirir.
   - Birlesince `siparis-noname` dalinin silinmesi (onay bekliyor).
   - Merge sonrasi kontrol: `git merge-base --is-ancestor origin/siparis-noname origin/main`, main CI yesil.
   - 1-3. maddelerdeki ornekler ve sablon 600 px duzeniyle yapilir.
5. **Ilan / galeri metni.** "Digital, No Names" kartlarinda (W03) isimsiz B seceneginin anlatilmasi (Etsy yazimi, ayri onay).

## C) Temizlik (onay bekliyor)
- `siparis-noname` dali: PR #71 birlestikten sonra silinir.
- Gecici dal `noname-ornek`; yalniz sentetik ornek is akisi.
- Ornek ve deneme kosu kayitlari (sentetik, musteri verisi yok):
  - noname-ornek-gecici: 46959431423, 46960646687, 46964853126, 46967592861, 46969732858, 46973929109, 46974328814
  - ayni dalin CI kosulari: 46959431270, 46960658479, 46964853118, 46967592344, 46969732870, 46973929212, 46974328826
- Siparis kosulari (46978437731, 46978643997, 46978660685) zaten silindi (404).
