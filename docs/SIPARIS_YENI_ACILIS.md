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
4. Teslim (Etsy'de dijital dosya, Printify'da baski siparisi) Serdar'in onayiyla elle yapilir. 24x30 Printify'da yok. A4 baski ABD adresine gidecekse basici olarak OPT OnDemand secilir (Posterflow ve Print Pigeons ABD'ye gondermiyor: Printify yardim sayfasi 33398560291729, 24 Ara 2026).

## Otomatik tarama
`siparis-otomatik-tara` 7 Ara'dan beri elle kapatilmis (GitHub: disabled_manually); siparisler kendiliginden alinmiyor. Acilacaksa `SIPARIS_OTOMATIK_BASLANGIC` acilis anina
ayarlanir (eski siparisler yeniden uretilmesin). Ayri karar.

## Cift sembolleri: esit kalinlik + yeni aralik (1 Oca 2027)
Serdar 1 Oca: 17:26 "Evet, bu kalinlikta uret", 18:05 "Evet, bu aralikla uret" (cizimler). SIPARISE GECIS: Serdar 1 Oca 19:19 "evet." (soru 19:14); 96 basili kapak yazilip geri okunduktan sonra (21:34) main'e alindi.
- 78 cizimin hepsi SEMBOL78_UZAK klasorunde (`SIPARIS_YENI/semboller78_son_20270101`), Balik-Akrep dahil; DUZELTILEN bos. Pikseller paketteki sembol_piksel_sha.json ile denetlenir: eski cizim ya da eski paket gelirse durur.
- Tasarim paketi e11e892e = canlidaki f659fbce'nin aynisi, yalniz 78 cift ozeti yeni (12 burc simgesi, yeni altin paketi, kapilar ve esikler ayni). Hazirlayan: proje dosyalari semboller78_esit/kod/paket_son78.py.
- Gecis BUTUN siparis urunlerini birden degistirir: cift poster ve dijital, iki burc, tek burc halkasi, setler, kedi / kopek, takvim, iki telefon, oyun, bulusma.
- 31 cizimin tuval olcusu degisti (kenar payi ve cevreleyen daire ayni).
- 78 CIFT TAKVIM ilani bu akista DEGIL: siparis gelince siparis_takvim_2027_v5.py elle kosar; gecisten sonra `--couple_png` ile yeni klasordeki `<CIFT>_ana.png` verilir (1 Oca denemesi Kova-Yengec: 18 sayfa, kod degismedi).
- Gecis sirasi: kapak yazimi bitip geri okununca main'e alinir, siparis no BOS deneme kosulur, onizlemeye gozle bakilir, sonra siparis uretimi acilir. Arada gelen siparis bekler; gecisten once onizlemesi gitmis siparis yeniden uretilirse YENI sembolle cikar, musteriye yeni onizleme gerekir.
- Geri alma: siparis-yeni.yml'deki 4 satir (PAKET_UZAK, PAKET_SHA, SEMBOL78_UZAK, DUZELTILEN) bu kayittan onceki hale dondurulur; eski paket, ANA_SEMBOL78_KATMAN_20261008 ve semboller78_duzeltme klasorleri silinmedi, degismedi.
- ANA_SEMBOL78_KATMAN_20261008'i okuyan baska is akislari (any-sign-pair, burc12, takvim ornegi) hala ESKI cizimi kullanir.

## Tek burc posteri (12 ilan ACIK: AKREP 24 Ara; obur 11 25 Ara, Serdar "Evet, isleri baslat", Soru 237)
Tasarim ve yazi kurali Serdar 23 Ara: tek satilan posterde daire yok, isim altina burc adi yazilmaz, isim ve not bossa poster yazisiz. 12 poster ilani `data/pod/tek_burc12_ids.csv`.
- 12 DIJITAL tek burc ilani ayri yoldan uretilir: asagidaki bolum.
- Ilanda renk iki yerde sorulur: farkliysa durur. Istege bagli kutu bos birakilinca Etsy kutuyu HIC gondermez (asagida "Bos kutu"): kutu yoksa durur, formla cozulur.
- Acilis: Serdar'in ayri onayi; once ilan metnindeki "bos birakirsan burc adi yazilir" cumlesi degismeli (yeni kural: yazisiz). 24x30 bu tasarimda yok.
- Hep YENI altinla uretilir (23 Ara; altin2 paketi, burcun kendi ciftinin tablosu); kapida `altin_boya`. 11 ilanin canli gorselleri ve metni henuz eski: 24x30 siparisi durur, insana sorulur.
- Isim kutusu bossa (25 Ara): ilanin sozu tutulur, burc adi yazilir (11 poster + 11 dijital); `tek_burc_bos_yazisiz` listesindeki ilanda (Akrep) yazisiz. Etsy kutuyu hic gondermezse siparis yine durur; formda isim bos birakilinca ayni kural uygulanir.
- Tek ilan denemesi: `tek_burc_acik` ve `tek_burc_bos_yazisiz` true yerine ilan numarasi listesi olabilir (or. `["1234567890"]`): yalniz o ilanlar acilir, oburleri kapali kalir.

## Tek burc DIJITAL paketi (anahtar `tek_burc_dijital_acik`; ACILDI: Serdar 23 Ara, kart "Uygun, bagla"; yalniz 12 dijital ilan)
Ilanin sozu: 5 oran (24x36, 18x24, 16x20, 11x14, A3), her biri JPG + PDF, secilen renk + beyaz kopya, baski kilavuzu. Cikti 5 dosya: 1 kilavuz PDF + 4 ZIP (Etsy: en cok 5 dosya, her biri 20 MB). Beyaz secilirse tek kopya.
- Ilanda boy sorulmaz, renk TEK yerde sorulur (canli okuma 23 Ara: "Background Color", "Name (Optional)", "Optional Birth Date or Short Note"). Baska alan gelirse durur.
- Isim kutusu bossa posterdeki kuralin aynisi: burc adi yazilir, Akrep'te yazisiz.
  Bir ilanin metni "bossa yazisiz" olursa numarasi `tek_burc_bos_yazisiz` listesine eklenir (simdi yalniz AKREP: 4644713098, 4644917222).
- Form: 2. burc "-", boy "-", teslim dijital. Her zaman yeni altinla; koyu zemin puruzsuz aracinin dondurulmus surumuyle (sha kodda).
- Zemin araci ve kilavuz Drive'daki TEKDIJITAL_UZAK paketinde. `*_Preview.jpg` ve KAPI.json musteriye GITMEZ; teslim edilecek 5 dosyanin linki SIPARIS_LINKLER.csv'de.
- Kod: tek_dijital_uret.py, tek_dijital_kapi.py. Testler: test_hat_dijital.sh, test_tek_dijital_kapi.py (tasarim paketi ister).
- Oglak, 4:5 boy: cizim grubu 10 birim asagida (tek_uret.KAY); kapi_tek.temel ayni sayiyi kullanir. Ikisi birlikte degisir.

## Iki burcu listeden secilen ilan (anahtar `ana_ilan_acik`; yayin karari Serdar 23 Ara "bugun yayinlanacak")
Ilan `data/pod/ana_ilan_ids.csv` (listing_id, teslim) tablosunda. Alici iki burcu ve iki ismi ayri sorularda verir; isim kendi burcuyla tasinir, ayni burcta 1. kisi solda.
Burc 12 Ingilizce addan biri degilse, bir soru eksik / bos / iki kez ise uretilmez (belirsiz). Uretilen her ana ilan siparisi `kontrol_et` kalir (gercek siparis yazimi olculene kadar).
- Ilan: 4647046047 (baski). Soru adlari, 12 burc yazimi, 13 boy ve 6 renk 23 Ara'da taslagin canli okumasiyla karsilastirildi, ayni (kosu 51351524415).
  Listeden secilen degerin GERCEK sipariste nasil geldigi olculmedi: ilk sipariste Etsy okumasina bakilir.
- Altin: ana ilan siparisi YENI altinla (istek "altin": 2), 78 cift POSTER ilaninin hepsi YENI altinla (30 Ara), cift DIJITAL ilanlari yalniz listedekilerse yeni, obur turlu ESKI altinla (1) uretilir; hangisi oldugu yalniz ilandan belli olur. Formla cozulen
  siparis de ayni kurala uyar; ayni cift iki ilandan birden alinmissa form durur. Yeni altin paketi ayridir: yml ALTIN_UZAK + ALTIN_SHA
  (hazirlayan: proje dosyalari siparis-yeni/paket_altin.py; kaynak standart/ALTIN2). Denemede formdaki "yeni_altin" kutusu.
  Kapi `altin_boya`: cember, iki isim, mesaj, sonsuzluk, iki simge ayri ayri, bu ciftin tablosuyla yeniden boyanan ayni sekille karsilastirilir; yildizlarda yalniz sekil ve altin payi olculur.
- `cift_yeni_altin`: `false` = 78 cift POSTER ilani eski altinla, `true` = hepsi yeni altinla, `["TAURUS_VIRGO"]` gibi liste = yalniz listedeki ciftler yeni altinla (cift adi data/pod/pod78_ids.csv'deki gibi; taninmayan ad, tekrar ya da baska deger: poster siparisi DURUR). Etsy gorselleriyle ayni anda, Serdar'in ayri onayiyla acilir. TAURUS_VIRGO 24 Ara, PISCES_SCORPIO 4570205473, SCORPIO_TAURUS 4570224058, LEO_SAGITTARIUS 4570199509, CAPRICORN_LIBRA 4570163164, GEMINI_GEMINI 4570166282, ARIES_CANCER 4570151950 25 Ara ACILDI; CANCER_CANCER 4570141945, ARIES_ARIES 4570151370, ARIES_VIRGO 4570155846, CANCER_TAURUS 4570160260, CANCER_VIRGO 4570160676, CAPRICORN_TAURUS 4570164962, LIBRA_SAGITTARIUS 4570202333, SAGITTARIUS_SAGITTARIUS 4570206865, LIBRA_PISCES 4570216030, VIRGO_VIRGO 4570227104, AQUARIUS_CAPRICORN 4570126104, AQUARIUS_CANCER 4570125580, AQUARIUS_ARIES 4570110641, AQUARIUS_AQUARIUS 4570110121, ARIES_LEO 4570031205 30 Ara ACILDI; LEO_LEO 4570155945 30 Ara ACILDI; CAPRICORN_VIRGO 4570165628, GEMINI_LEO 4570152121, GEMINI_LIBRA 4570152561, GEMINI_PISCES 4570153015, GEMINI_SAGITTARIUS 4570153495, GEMINI_SCORPIO 4570154049, GEMINI_TAURUS 4570169354, GEMINI_VIRGO 4570155327, LEO_PISCES 4570199091, LEO_SCORPIO 4570214304, LEO_TAURUS 4570214784, LEO_VIRGO 4570200893, LIBRA_LIBRA 4570201313, LIBRA_SCORPIO 4570202793, LIBRA_TAURUS 4570203229, LIBRA_VIRGO 4570203731, PISCES_PISCES 4570204167, PISCES_SAGITTARIUS 4570204681, PISCES_TAURUS 4570205899, PISCES_VIRGO 4570220634, SAGITTARIUS_SCORPIO 4570221662, SAGITTARIUS_TAURUS 4570207855, SAGITTARIUS_VIRGO 4570208321, SCORPIO_SCORPIO 4570209015, SCORPIO_VIRGO 4570210411, TAURUS_TAURUS 4570225672 30 Ara ACILDI; LEO_LIBRA 4570198669 30 Ara ACILDI; ARIES_LIBRA 4570153208, ARIES_PISCES 4570138967, ARIES_SAGITTARIUS 4570154042, ARIES_SCORPIO 4570139913, ARIES_TAURUS 4570140539, CAPRICORN_CAPRICORN 4570161266, CAPRICORN_GEMINI 4570147149, CAPRICORN_LEO 4570162562, CAPRICORN_PISCES 4570148769, CAPRICORN_SAGITTARIUS 4570163968, CAPRICORN_SCORPIO 4570149603 27 Ara ACILDI; ARIES_GEMINI 4570152820 27 Ara ACILDI; CANCER_CAPRICORN 4570157258, CANCER_GEMINI 4570157716, CANCER_LEO 4570143387, CANCER_LIBRA 4570143815, CANCER_PISCES 4570144239, CANCER_SAGITTARIUS 4570144663, CANCER_SCORPIO 4570145103, AQUARIUS_GEMINI 4570112095, AQUARIUS_LEO 4570127160, AQUARIUS_LIBRA 4570113157, AQUARIUS_PISCES 4570113675, AQUARIUS_SAGITTARIUS 4570128546, AQUARIUS_SCORPIO 4570114301, AQUARIUS_TAURUS 4570150148, AQUARIUS_VIRGO 4570136319, ARIES_CAPRICORN 4570152410 27 Ara ACILDI.
- `cift_dijital_yeni_altin`: ayni anahtarin 78 cift DIJITAL ilani icin olani (TAURUS_VIRGO, ilan 4633975933 ve PISCES_SCORPIO, ilan 4633972427: 24 Ara ACILDI; SCORPIO_TAURUS 4633980028, LEO_SAGITTARIUS 4633969439, CAPRICORN_LIBRA 4633969542, GEMINI_GEMINI 4633971534: 25 Ara ACILDI; AQUARIUS_AQUARIUS 4633955297, AQUARIUS_CAPRICORN 4633961262, AQUARIUS_LEO 4633956631, AQUARIUS_LIBRA 4633956883, AQUARIUS_PISCES 4633962312, ARIES_CAPRICORN 4633964094, CANCER_CAPRICORN 4633966370, CAPRICORN_CAPRICORN 4633968740, CAPRICORN_GEMINI 4633963927, CAPRICORN_LEO 4633964177, CAPRICORN_PISCES 4633969842, CAPRICORN_SAGITTARIUS 4633964985, CAPRICORN_SCORPIO 4633970544, CAPRICORN_TAURUS 4633970892, CAPRICORN_VIRGO 4633966013: 26 Ara ACILDI; AQUARIUS_GEMINI 4633961568, AQUARIUS_SAGITTARIUS 4633962530, AQUARIUS_SCORPIO 4633962788, AQUARIUS_TAURUS 4633963076, AQUARIUS_VIRGO 4633963328, ARIES_GEMINI 4633944784, ARIES_PISCES 4633959665, ARIES_SCORPIO 4633965402, ARIES_TAURUS 4633685425, CANCER_GEMINI 4633966640, CANCER_LEO 4633961699, CANCER_LIBRA 4633967140, CANCER_PISCES 4633962293, CANCER_SAGITTARIUS 4633967628, CANCER_SCORPIO 4633967876: 26 Ara ACILDI; oburleri eski altin); biri otekinin altinini degistirmez; bozuk ayar `AYAR_CIFT_DIJITAL_YENI_ALTIN` ile DURUR (iki ilan ayni siparisteyse poster de bekler). Dijital ilan gorselleriyle ayni anda, Serdar'in ayri onayiyla acilir.
- Otomatik tarama (kapali) yalniz 78 poster + 78 dijital listesine bakar: tek burc ve ana ilan siparisleri acilsa bile elle baslatilir.

## 3'lu poster seti (ACIK: `set3_acik: true`, 24 Ara)
Ilan `data/pod/set_ilan_ids.csv` (4647162792). Anahtar ilanin yayiniyla ayni anda acildi (Serdar 24 Ara 10:42 "Evet", Soru 71); yayin olmazsa yeniden `false` yapilir. 1 siparis = 3 PNG: `..._1_Left`, `_2_Center`, `_3_Right` + uc pano yan yana tek onizleme. 1. kisi SOLDA, 2. kisi SAGDA (alfabetik degil),
ortada cift sembolu ve mesaj ("Center message"). 5 sorunun hepsi zorunlu, 7 boy (8x10, 11x14, 12x16, 12x18, 16x20, 16x24, 18x24), 6 renk, hep yeni altin. Olcu tam boydur, kesim payi eklenmez (cift posterlerle ayni).
- Deneme: `siparis-yeni`, siparis no BOS, `urun` = set3, 1. burc = sol. Kapi `kapi_set.py`: her panoda hilal / cember, burc / cift sembolu, isim / mesaj, yildizlar, yer, altin, zemin; test `test_kapi_set.py`.
- Acikken de her set siparisi `kontrol_et` kalir (listeden secimin gercek sipariste nasil geldigi olculmedi). Formla cozulurse siparisteki set ilaniyla karsilastirilir.
- Acilis: set yayinlanirken, Serdar'in ayri onayiyla `set3_acik: true`. Onceden taslagin soru adlari, boy ve renkleri canlidan yeniden okunup `girdi.py` ile karsilastirilir.
- Basiciya uc dosya ayri ayri elle yuklenir (bu akis basiciya hicbir sey gondermez). Kapali tarama seti gormez: siparis elle baslatilir.

## 2'li poster seti (ACIK: `set2_acik: true`, 24 Ara)
Ayni yol, 2 PNG (`_1_Left`, `_2_Right`), 4 zorunlu soru (mesaj yok). Ilan 4647261837 (soru adlari, 7 boy ve 6 renk 23 Ara canli okumasiyla ayni; 24 Ara 10:48 okumasiyla yeniden karsilastirildi).
Anahtar ilanin yayiniyla ayni anda acildi (Serdar 24 Ara 10:40 "Evet", Soru 69); yayin olmazsa yeniden `false` yapilir. Cizim: pakette `ikili4.py` (tasarim 5) + `yildiz_ikili4.json`.

## Kedi ve kopek posterleri (ACIK: `hayvan_acik: true`, 24 Ara)
1 siparis = 1 baski dosyasi + onizleme. Formda `urun` = kedi / kopek; 1. burc ve isim HAYVANIN, 2. burc ve isim SAHIBIN (ikisi birden dolu ya da bos), mesaj zorunlu, 13 boy.
Ilanlar taslak: kedi 4647289776, kopek 4647293482. Bes soru adi ve secenekler `scripts/etsy/set_kedi.json` / `set_kopek.json` ile karsilastirildi (ayni; 23 Ara). Anahtar yalniz Serdar'in yayin onayiyla acilir.
Celisen cevap (sahip burcu secili adi bos, ya da "No, just my cat" ama ad yazili): sistem DURUR; musteriye sorulacak mesaji Serdar gonderir, cevap formla girilir.
Sahip adi kutusu bos birakilinca Etsy kutuyu hic gondermez (asagida "Bos kutu"): "No, just my cat / dog" seciliyse gelmeyen kutu BOS sayilir,
siparis uretilir ama "kontrol_et" kalir ve nedeninde "musteri SAHIP ADI yazmadi" yazar. Sahip burcu seciliyse, zorunlu bir kutu gelmezse ya da taninmayan kutu varsa yine DURUR.
Iki isimde burcu alfabede once gelen solda, ayni burcta sahip solda. Cizim: pakette `uretici/hayvan` (ref/: kapinin karsilastirma sekilleri; tasarim degisirse birlikte yenilenir). Test: `test_kapi_hayvan.py` (TASARIM ister).

## Kisiye ozel DIJITAL urunler (24 Ara; anahtar `<urun>_acik`; ACIK olanlar `gelinoyun`, `ikitelefon`, `onikiev`, `takvim`, `takvim_basili`, `bulusma`)
Sorular ve okuma `scripts/siparis_yeni/ozel.py`, ilan numaralari `data/pod/ozel_dijital_ids.csv`, uretim paketleri `config/siparis_ozel_paket.json` (tasarim kodu depoda degil, Drive ASTROLOVE/SIPARIS_YENI). Uretim `ozel_uret.py`, son kontrol `ozel_kapi.py`.
- Formda yalniz `urun` ve `cevaplar` doldurulur. `cevaplar`: ilandaki SORU SIRASIYLA cevaplar, or. ikitelefon: `["Virgo", "Liam", "Taurus", "Olivia", "Midnight Blue"]`. Siparis no BOS = deneme.
- Gercek siparis: `siparis-kisisel-oku`, sonra `siparis-yeni` (kaynak etsy); siparis ELLE baslatilir, otomatik tarama bu ilanlari gormez. Belirsiz cevapta DURUR, eksigi musteriye Serdar sorar, siparis formla cozulur. Her siparis `kontrol_et` kalir.
- `ikitelefon` (Iki Telefon Tek Sembol, 4647256084; ACIK, 30 Ara): 3 JPG (sol ve sag kilit ekrani, ana ekran) + kullanim PDF'i. Soldaki telefon alfabetik ilk burc; ayni burcta 1. kisi solda.
- `bulusma` (78 Bulusma Karti, 4647292832 ACIK, 24 Ara): 5 dosya (deste Letter ve A4, telefon PDF'i, ekler ZIP'i, beyaz deste ZIP'i; Pure White'ta 4). Sira: renk, 1. kisi (isim, dogum gunu), 2. kisi, iki burc, "gun / yer / sarki". Isim SORU sirasinda kalir; burc isme ya da dogum gunune gore baglanir, celisirse DURUR.
  Or. `["Midnight Blue", "Liam, March 8", "Olivia, October 28", "Liam Pisces, Olivia Scorpio", "June 14 / the bar on 5th / none"]`.
- `onikiev` (Cift Oyunu Our Twelve Houses, 4647666036; ACIK, 24 Ara): 5 PDF (Letter, A4, ikisinin beyaz kopyasi, By Moonlight). Sira: 1. burc, 1. isim, 2. burc, 2. isim, renk. Dosyada burclar alfabetik siradadir, isim burcuyla tasinir; ayni burcta 1. kisi once.
- `gelinoyun` (Gelin Partisi Oyunlari, 4647665612; ACIK, 31 Ara): 4 ZIP + cifte sorular PDF'i; 6 rengin hepsi gider, renk sorulmaz. Sira: 1. kisi (isim, dogum gunu), 2. kisi, etkinlik, iki burc, 7. oyunun cevaplari.
  Cevaplar: `1. ... 2. ... 8. ... Tie-breaker: June 14, 2022`; istenmediyse `none`. Yazilmayan cevabin yeri bos cikar. Cevap yazilmis her sipariste cevap anahtari sayfasi Etsy'deki cevapla GOZLE karsilastirilir (kontrol notu bunu soyler);
  numaralar karisiksa DURUR. Kivrik tirnak, "3 to 4", virgul gibi yazim duzeltmeleri okurken yapilir, dosyada oyle cikar.
- `dogumraporu` (Dogum Haritasi Raporu, ilan henuz yok): 2 PDF (tablet / baski, telefon). Sira: isim, dogum tarihi ve saati (saat bilinmiyorsa `unknown`), sehir ve ulke, renk, ithaf ya da `none`. Or. `["Olivia", "October 28, 1996, 7:42 PM", "Chicago, Illinois, USA", "Midnight Blue", "none"]`.
  Ayni adli birden cok sehir varsa, AM / PM yoksa, saat degisimi gecesiyse ya da saatsizken bir gezegen o gun burc degistiriyorsa DURUR; tahmin edilmez. Gezegenler `gokyuzu.py` ile ikinci kez, bagimsiz hesaplanir.
- `takvim` / `takvim_basili` (2027 takvimi; dijital 4647779164 ACIK, 24 Ara, basili 4647802592 ACIK, 24 Ara; ayni 5 soru): 1. kisi (isim, istege bagli dogum gunu), 2. kisi, iki burc, renk, "1) tanisma ya da evlilik tarihi 2) ozel gun + adi 3) mesaj 4) kapak satiri" ya da `none`. Numarasiz satirda, 29 Subat'ta, dorttan cok tarihte DURUR.
  Dijital: koyu renkte 4 PDF (secilen renk + krem, Letter ve A4), krem ve beyazda 2. Basili (teslim `baski`): 26 PNG, 4275 x 3525. Isimler dosya adina sigmazsa adda yazilmaz.
  Basilinin Printify adimi `printify-takvim.yml` (mod plan: yalniz denetim; mod urun: Printify'da yayinlanmamis urun hazirlar, `serdar-yayin` onayi ve `printify_takvim_acik: true` ister). Siparis, odeme ve adres YOK: siparisi Serdar Printify'da kendisi acar. Gercek Printify'da HIC denenmedi.
- Acilis: urunun ilani yayinlanirken, Serdar'in ayri onayiyla `"<urun>_acik": true` (test_ozel.py'deki KAPALI satiri da degisir). Yayin adimi sorulari ve anahtari kendisi de denetler (dijital_ilan_ac.siparis_hazir).
- Testler: `test_ozel.py` (GitHub'da), `test_ozel_kapi.py` (yerel, tasarim paketleri ister; `ozel_kapi.py` ya da `ozel_uret.py` degisince kosulur).

## Bos kutu (olculdu, 23 Ara) ve duran siparis
Eldeki 23 gercek siparis kaydinda (9 Ara) istege bagli uc kutusu da bos birakilmis TEK siparis var (2 Ara): Etsy bu kutularin hicbirini gondermemis (bos metin ya da
"istenmedi" yazisi yok). Kutularin bir kismi bos olan siparis gorulmedi. Gelmeyen kutu siparisi durdurur (eksik okuma ile bos birakma ayirt edilemez); TEK istisna kedi / kopek
ilanindaki sahip adi: ayni sorunun cevabi zorunlu listede acikca var. Tek burc ilanlarinda (isim, not) boyle bir cevap yok: davranis ayni, durur.
Duran her siparis "GIRDI DUR <neden>" yaninda tek cumle "NE YAPILACAK" yazar (kosu sayfasi + link listesi); cumleler `scripts/siparis_yeni/girdi.py` YAPILACAK.

## Ayni siparisi iki kosu ayni anda isterse
Kural `scripts/siparis_otomatik/sahiplen.py` yaris(): tam biri uretir (kucuk kosu numarasi; biri kazandiysa o). Oburu "baska kosu uretiyor" deyip durur. Kazanan yarida olurse kimse uretmemis
olur: yeni kosu (durum `uretimde` kaldiysa yeniden_uret isaretli) alir. Kanit: `test_yaris.py`.
