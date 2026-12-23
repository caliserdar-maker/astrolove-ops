# Yeni tasarim siparis akisi: acilis adimlari (23 Ara 2026)

Durum: anahtar `config/siparis_yeni.json` `acik`. ACILIS ONAYI: Serdar 23 Ara 2026, kartta "Simdi bagla" (secenekler: simdi / yeni ilan gorselleriyle birlikte).
Asagidaki 1-3 HAYIR iken acilmasi Serdar'in bu secimidir: gorsel farki ve eski renk adlari kartla birlikte ona yazildi.

## Acilista bilinen eksikler (ayri is, Etsy yazimi ayri onay)
1. Poster ilanlarinin yeni tasarim gorselleri Etsy'de degil (poster ilandaki gorselden farkli; eski akista da boyleydi).
2. 78 dijital ilanin renk secenekleri eski 5 renk (23 Ara canli okuma: Champagne Ivory ve Warm Parchment; Burgundy Night, Emerald Night, Light Cream yok).
3. 17 poster ilani eski 5 renkte (23 Ara canli okuma; 61 ilan yeni 6 renkte). Eski renk adiyla gelen siparis URETILMEZ, belirsiz olur.
Kosul: `yeni-dal-deneme.yml` main'e alinmaz (gecici).

## Acilis
1. Dal main'e alinir (`acik: false` iken uretim degismez; tek fark: formla baslayip yarida kalan siparisi tarama kendiliginden yeniden uretmez), CI yesil.
2. Siparis no bos birakilarak bir deneme kosusu (`siparis-yeni`), dosya gozle kontrol edilir.
3. `acik: true` commit'i. Bundan sonra `siparis-otomatik` eski tasarimi uretmez. `siparis-giris` ve `siparis-yardimci` elle baslatilirsa HALA eski tasarimi uretir: kullanilmaz.
4. Acik siparisler listelenir: eski akisin `belirsiz` / `fail` / `kontrol_et` / `zaman_asimi` yazdigi siparisler (once eski dosya var mi bakilir) `siparis-yeni` kaynak=etsy + yeniden_uret ile tek tek kosulur.

## Bir siparis
1. `siparis-kisisel-oku` (salt okuma) siparis no ile kosulur.
2. `siparis-yeni` kaynak=etsy, ayni no. Cikti ozel Drive `ASTROLOVE/SIPARIS/<no>/YENI_<kosu>`, link `OFIS/SIPARIS_LINKLER.csv`.
3. Sonuc belirsizse Serdar'a sorulur; kaynak=degisken formu ayni no ile doldurulur (cift ve baski / dijital Etsy okumasina uymak zorunda;
   boy, renk, isim ya da mesaj Etsy'dekinden farkliysa dosya uretilir ama durum `kontrol_et` kalir; isim ve mesaj Etsy'de doluysa forma da YAZILIR, bos form durur;
   musteri isimsiz istemisse isim kutularina burc adlari, mesaja "Two Signs, One Bond" yazilir). Eski renk adli siparis hep `kontrol_et` olur: secilen yeni renge bakilir.
   GitHub'da "Re-run" kullanilmaz: her deneme yeni kosu. Cok urunlu siparis: urunler tek tek, onceki kosu bitince, 2. urunden itibaren yeniden_uret isaretli;
   hepsi cikinca dosyalar siparisle elle karsilastirilir.
4. Teslim (Etsy'de dijital dosya, Printify'da baski siparisi) Serdar'in onayiyla elle yapilir. 24x30 Printify'da yok.

## Otomatik tarama
`siparis-otomatik-tara` 7 Ara'dan beri elle kapatilmis (GitHub: disabled_manually); siparisler kendiliginden alinmiyor. Acilacaksa `SIPARIS_OTOMATIK_BASLANGIC` acilis anina
ayarlanir (eski siparisler yeniden uretilmesin). Ayri karar.

## Duzeltilmis cift cizimi (Balik-Akrep, 23 Ara)
Yeni oklu PISCES_SCORPIO cizimi SEMBOL78_UZAK klasorunde DEGIL: yml DUZELTME_UZAK klasorunden kayipsiz webp olarak gelir (DUZELTILEN listesi), pikselleri paketteki
sembol_piksel_sha.json ile denetlenir; eski cizim gelirse durur. Eski klasoru baska is akislari okudugu icin ona dokunulmadi (orada bu cift hala ESKI oklu).

## Tek burc posteri (KAPALI: `tek_burc_acik: false`)
Tasarim ve yazi kurali Serdar 23 Ara: tek satilan posterde daire yok, isim altina burc adi yazilmaz, isim ve not bossa poster yazisiz. 12 poster ilani `data/pod/tek_burc12_ids.csv`.
- 12 dijital tek burc ilani 5 oran PDF + JPG, beyaz kopya ve kilavuz vaat ediyor: bu akis URETMEZ, durur (TEK_BURC_DIJITAL_PAKETI_URETILMIYOR).
- Ilanda renk iki yerde sorulur: farkliysa durur. Istege bagli kutu bos birakilinca Etsy okumasinda nasil gorundugu OLCULMEDI: kutu hic yoksa durur.
- Acilis: Serdar'in ayri onayi; once ilan metnindeki "bos birakirsan burc adi yazilir" cumlesi degismeli (yeni kural: yazisiz). 24x30 bu tasarimda yok.

## Iki burcu listeden secilen ilan (anahtar `ana_ilan_acik`; yayin karari Serdar 23 Ara "bugun yayinlanacak")
Ilan `data/pod/ana_ilan_ids.csv` (listing_id, teslim) tablosunda. Alici iki burcu ve iki ismi ayri sorularda verir; isim kendi burcuyla tasinir, ayni burcta 1. kisi solda.
Burc 12 Ingilizce addan biri degilse, bir soru eksik / bos / iki kez ise uretilmez (belirsiz). Uretilen her ana ilan siparisi `kontrol_et` kalir (gercek siparis yazimi olculene kadar).
- Ilan: 4647046047 (baski). Soru adlari, 12 burc yazimi, 13 boy ve 6 renk 23 Ara'da taslagin canli okumasiyla karsilastirildi, ayni (kosu 51351524415).
  Listeden secilen degerin GERCEK sipariste nasil geldigi olculmedi: ilk sipariste Etsy okumasina bakilir.
- Altin: ana ilan siparisi YENI altinla (istek "altin": 2), 78 cift ilani ESKI altinla (1) uretilir; hangisi oldugu yalniz ilandan belli olur. Formla cozulen
  siparis de ayni kurala uyar; ayni cift iki ilandan birden alinmissa form durur. Yeni altin paketi ayridir: yml ALTIN_UZAK + ALTIN_SHA
  (hazirlayan: proje dosyalari siparis-yeni/paket_altin.py; kaynak standart/ALTIN2). Denemede formdaki "yeni_altin" kutusu.
  Kapi `altin_boya`: cember, iki isim, mesaj, sonsuzluk, iki simge ayri ayri, bu ciftin tablosuyla yeniden boyanan ayni sekille karsilastirilir; yildizlarda yalniz sekil ve altin payi olculur.
- `cift_yeni_altin`: true olunca 78 cift POSTER ilani da yeni altinla uretilir. Etsy gorselleriyle ayni anda, Serdar'in ayri onayiyla acilir; dijital ve tek burc icin ayrica is gerekir.
- Otomatik tarama (kapali) yalniz 78 poster + 78 dijital listesine bakar: tek burc ve ana ilan siparisleri acilsa bile elle baslatilir.

## 3'lu poster seti (KAPALI: `set3_acik: false`)
Ilan `data/pod/set_ilan_ids.csv` (4647162792, 23 Ara taslagi). 1 siparis = 3 PNG: `..._1_Left`, `_2_Center`, `_3_Right` + uc pano yan yana tek onizleme. 1. kisi SOLDA, 2. kisi SAGDA (alfabetik degil),
ortada cift sembolu ve mesaj ("Center message"). 5 sorunun hepsi zorunlu, 7 boy (8x10, 11x14, 12x16, 12x18, 16x20, 16x24, 18x24), 6 renk, hep yeni altin. Olcu tam boydur, kesim payi eklenmez (cift posterlerle ayni).
- Deneme: `siparis-yeni`, siparis no BOS, `set3` kutusu isaretli, 1. burc = sol. Kapi `kapi_set.py`: her panoda hilal / cember, burc / cift sembolu, isim / mesaj, yildizlar, yer, altin, zemin; test `test_kapi_set.py`.
- Acikken de her set siparisi `kontrol_et` kalir (listeden secimin gercek sipariste nasil geldigi olculmedi). Formla cozulurse siparisteki set ilaniyla karsilastirilir.
- Acilis: set yayinlanirken, Serdar'in ayri onayiyla `set3_acik: true`. Onceden taslagin soru adlari, boy ve renkleri canlidan yeniden okunup `girdi.py` ile karsilastirilir.
- Basiciya uc dosya ayri ayri elle yuklenir (bu akis basiciya hicbir sey gondermez). Kapali tarama seti gormez: siparis elle baslatilir.
