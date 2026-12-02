# Isimsiz No Names: A / B GORSEL ORNEK + A kod yolu durumu (2 Ara 2026, dispatch YOK)

Sentetik AQUARIUS_PISCES, MB, 8x10 dijital (2400x3000). Musteri verisi ve siparis no yok. Uretim ve teslim degil.
Uretim yolu gercek motor: d2b414ee + halka_yama (HALKA_DUZELT=1), mesaj "Two Signs, One Story".
- Kosu: 46960646687 (gecici is akisi `noname-ornek-gecici.yml`; yalniz `noname-ornek` dalina push ile kosar, main'e alinmaz). A ve B isleri success.
- Duzen anahtari: yeni `ISIM_DUZEN` (A | B).
  - A: isimler motordan ONCE sablondan cikarilir. Diger ogeler yerinde kalir: kucuk semboller AQUARIUS / PISCES yazilarinin merkez x'inde, sonsuz eski isim satirinda, tagline yerinde.
  - B: A'ya ek olarak semboller sonsuzla ayni satira iner. Sonsuz kutusundan 300 px aralik var; bu deger 2:3 ana kopyada, olculmemis tasarim secimidir.

Dosyalar:
- Dal `standart-499-ornek`, `docs/standart499/NONAME_ISIMSIZ_ORNEK_46960646687/` (her biri <= 1200 px):
  - `ORNEK_AB_yanyana.jpg` (A solda, B sagda)
  - `ORNEK_{A,B}_8x10_dal.jpg`
  - `ORNEK_{A,B}_alt_1x1_dal.jpg`: alt bolge, 8x10 teslimden 1:1, 1200x900
- Tam boy: Drive `OFIS/GALERI_YENI_ALTIN/NONAME_ISIMSIZ_ORNEK/46960646687/{A,B}/`
  - `ORNEK_<A|B>_AstroLoveArt_Aquarius_Pisces_8x10.jpg` (2400x3000)
  - `_Preview.jpg`

Goz notlari (benim bakisim; karar Serdar'in):
- Her iki ornekte isim izi gorulmedi. Motor isimleri hic cizmedi; yerlerine zemin ve yildiz geldi. Silme yapilmadi.
- A: semboller ust iki yanda, sonsuz asagida ortada kalir; ucgen dizilim olur.
- B: `♒ ∞ ♓` tek satirda. Semboller sonsuzdan buyuk gorunuyor (boyutlar degismedi, sablondaki gibi).
- Iki ornekte de isimlerin eski satiri ile tagline arasinda bos alan kalir. Tagline yeri degismedi.
- Ilk deneme (46959431423) gecersiz: standart posterden birlestirmeydi. Referans posterin mesaji "Still Choosing You" ve silme izi vardi. Dalda klasoru duruyor; kullanilmaz.

## A kod yolu (dal `siparis-noname`, 39a1092f; main'e ALINMADI)
Yapilanlar:
- `halka_yama/siparis_uret.py`: ISIM_DUZEN A / B.
  - Yalniz HALKA_DUZELT blogunda; bayrak kapaliyken metin d2b414ee ile ayni.
  - test_halka_yama rc 0.
  - Tam (isimli) sablon `{c}_alfa_tam.npz` olarak saklanir.
  - siparis.json'a `isim_duzen` yazilir.
- Ornek kosu, yolun motorda calistigini gosterdi.

Kalan (A icin):
- `halka_yama/siparis_kapi.py`:
  - c: isim yeri tam sablondan.
  - d: isim kutularinda murekkep yok (goruntuden).
  - b: isimler dE listesinden cikar.
  - a: serbest bolge tam sablon ve REF_ALFA'dan.
- `kesit_olcum.py`: isim satirinda tek kume (sonsuz), ortada.
- `siparis_v2_girdi.py` + yml: istekte duzen girdisi (dispatch `isim_duzen`, varsayilan bos) ve uretime ortam degiskeni.
- Testler: her kapi icin bilinen PASS (isimsiz) + bilinen FAIL (isim izi kalan, sonsuz kaymis); eski yollar aynen.
- Bagimsiz inceleme; ardindan PR.
- Tahmin: 1.5-2 saat (tahmin).

B secilirse ek (tahmin +1 saat):
- siparis_kapi c: kucuk1 sonsuzun solunda, ayni satirda.
- kesit_olcum: kucuk sembol bandi yok; isim satirinda 3 kume (♒ ∞ ♓).
- Aralik (300 px) Serdar'in gozuyle sabitlenir.

PR: A kapilari ve testleri bitip inceleme kapaninca `siparis-noname` dalindan acilir, link verilir. Bu turda acilmadi.
Teslim 07:00 TR: secim ~00:30'a kadar gelirse hedef tutar (tahmin). Dagilim: A kodu + PR ~02:30, Merge + CI + Etsy okumasi + uretim ~1 saat.
