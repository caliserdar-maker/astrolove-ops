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
