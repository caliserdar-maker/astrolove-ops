# ILK "Digital, No Names" SIPARISI: KURU YONLENDIRME (2 Ara 2026, dispatch YOK)

Siparis: AQUARIUS_PISCES, Format "Digital, No Names", Midnight Blue, 8x10. Siparis no bu dosyada, dalda ve kodda YOK.
Ref: main 3d27b031 (CI ai-beyan-test 46271821191 success, API). Motor d2b414ee + halka_yama (HALKA_DUZELT=1). Kaynak: kod okuma + GitHub API + Drive arama.
Bagimsiz inceleme 2 tur. 1. tur: 2 YUKSEK, 6 ORTA, 5 DUSUK. 2. tur: yeni YUKSEK yok. Bulgularin durumu bolum 6'da.

## 1) Yol: main'deki siparis_v2 bu siparisi TANIMIYOR (3 yerde FAIL)

| Yer (main 3d27b031) | Bugunku davranis | Sonuc |
|---|---|---|
| `.github/workflows/siparis-yardimci.yml:232` | `case "$FMT"`: yalniz `Print` / `Digital File`, digeri `exit 1` | dispatch'te durur |
| `scripts/siparis_onizle/siparis_v2_girdi.py:45-49` | `isim_alan_2`, `isimler_dolu`, `mesaj_dolu`, `format_ayni` zorunlu | bos kisisellestirme FAIL |
| `scripts/siparis_onizle/kesit_olcum.py:34, 266-271, 284` | FORMATLAR 2 ad; isim / mesaj Etsy ile ayni ve dolu olmali; dijital kirmizi nokta yalniz `"Digital File"` | girdi FAIL |

En kucuk guvenli yol: dal `siparis-noname` (main'e ALINMADI):
- `siparis_v2_girdi.py` No Names dali:
  - Etsy'de isim alanlari yok ya da BOS, mesaj BOS.
  - Bilinmeyen alan yok (yalniz Color / Size / Format / Name under / Your message).
  - CIFT ILANDAN: kalemin listing_id'si `data/pod/pod78_ids.csv`'de dispatch'teki cifte esit (AQUARIUS_PISCES = 4570113675).
    Inceleme YUKSEK 1: isim alani olmayinca cifti baska hicbir sey denetlemiyordu.
  - Uretim: isim1 AQUARIUS (sol), isim2 PISCES (sag), mesaj "Two Signs, One Story".
  - Buyuk harf: motor isim kapisi buyuk harf cizer (`halka_yama/siparis_kapi.py:112` isim.upper()).
  - Dolu isim / mesaj, bilinmeyen alan ya da ilan farki varsa cikis 1, DUR.
- `siparis-yardimci.yml`:
  - `"Digital, No Names"` -> TESLIM_TUR=dijital (20 MB, DIJITAL_KODLAMA).
  - Kaynak adimi (sertlestirme, inceleme ORTA 6): arka plan rclone cikisi `wait $KPID` ile denetlenir. `ana.png.json` ve `std_alfa.npz` icin de bos dosya kontrolu yapilir.
- `kesit_olcum.py` No Names icin su denetimleri yapar:
  - uretim isim = burc adi VE Etsy alani bos;
  - mesaj = standart;
  - `bilinmeyen_alan_yok`, `dolu_isim_alani_yok`, `ilan_cift`;
  - dijital kirmizi nokta karari No Names'e de uygulanir.
  - Diger formatlarin davranisi degismedi.
- YALNIZ_KONTROL (Merkez istegi; `yalniz_kontrol.py`): yalniz `Digital, No Names` siparisinde ve yalniz su kosul tam tutarsa calisir:
  - Kapi a'nin TEK FAIL olcutu ana_ort > 0.5. ana_p999, dis_ort, dis_p999 ve yerel kume PASS (inceleme YUKSEK 2: leke ya da yanlis katman bu yoldan gecmez).
  - Diger tum uretim kapilari (b c d e g h i) var ve PASS.
  - Kesit kapilari PASS.
  - Halka kapisi turleri tam {baski, onizleme} ve ikisi de PASS.

  Bu durumda teslim, Preview ve KESIT_1x1 dosyalari `YALNIZ_KONTROL_` onekiyle gizli V2 klasorune yazilir. Kosu yine FAIL biter, musteri adiyla dosya yazilmaz.
- Tani: `galeri-yeni-altin.yml` tani isi `ciftler=AQUARIUS_PISCES` ile yalniz AP No Names kosar (8x10, dijital, HALKA_DUZELT=1, sentetik). Baska ciftler degeri verilirse 29 Kas matrisi aynen kosar.
- CI listesine `test_yalniz_kontrol.py` eklendi (ai-beyan-test.yml). Belgeler guncellendi: SIPARIS_DERSLER.md:190 ve yml basligi.

Testler (yerel, ag kapali):
- Dal `scripts/siparis_onizle/test_*.py` 10/10 rc 0 (Pillow 12.3). Kesit, girdi ve yalniz testleri Pillow 11.0.0 ile de rc 0 (is akisi surumu).
- Bilinen FAIL ornekleri:
  - dolu isim / mesaj;
  - bilinmeyen alan;
  - baska cift ilani / ilan no yok;
  - dispatch cifti ilanla tutmuyor;
  - Format / olcu / renk farki;
  - a'nin ana_ort disi olcutu FAIL;
  - kapi ya da halka turu eksik;
  - YALNIZ dosyasi bos;
  - dijital ic kirmizi nokta.
- Mutasyon (kod bozulunca test FAIL vermeli), 10/10 FAIL verdi:
  - mesaj_bos, isim sirasi, kesit isim2, dijital kirmizi karari;
  - yml FMT kosulu, halka varlik / tur kumesi;
  - ana_p999 olcutu;
  - ilan_cift (girdi ve kesit).
- Kaynak adimi kabuk deseni sahte arka plan isiyle denendi: PASS, rclone FAIL ve npz eksik durumlarinda dogru cikis kodu.

## 2) SIPARIS BASLANGIC KAPISI (docs/SIPARIS_DERSLER.md:183-212)

| Madde | Durum | Kanit |
|---|---|---|
| Etsy okumasi (siparis-kisisel-oku -> KISISEL.json) | HAYIR | Kosulmadi (adim 1'de dispatch yok). |
| Yol / format | HAYIR (main), EVET (dal) | Bkz. bolum 1. |
| Olcu 8x10 | EVET | OLCU_TABLOSU.md:11 (2400 x 3000); `DIJITAL_KODLAMA["8x10"]` = L100_C1 (q100 yolu). |
| Kod sabit + CI | HAYIR | Dal main'e alinmadi; alininca yeni SHA ve CI gerekir. Motor d2b414ee (bindir.sh taban sha256'yi denetler). |
| Testler cikis 0 | EVET (yerel) | main 9/9 rc 0; dal 10/10 rc 0. |
| Calisan kosu 0 / Etsy kilidi bos | EVET (22:19 TR) | API: in_progress 0, queued 0. |
| Cift alfabetik | EVET | AQUARIUS < PISCES; dalda ilan no esitligi de denetleniyor. |
| Kalanlar | dispatch sonrasi | Bitti tanimi, kirmizi nokta, halka, kosu_sil, Merkez 1:1, 2 dk durum. |

Etsy okumasi notu: hem bu is hem siparis_v2 `receipt` girdisi ister. Girdi olay dosyasindan maskeli okunur ve kosu sonra silinir. Bu, gorevdeki "siparis no dispatch girdisine girmez" ile celisiyor; Merkez karari gerekiyor.

## 3) Kapi a riski
- Kapi a ana kopyada (7200x10800) referans postere gore olculur (`siparis_kapi.py:28-55`).
  - Ana kopya teslim kodlamasindan once q100 yazilir (`renk_uyum.py:85-89`); bu yuzden olcu ve TESLIM_TUR kapi a'yi degistirmez. Kaynak koddan; 8x10'da olcum yok.
  - Isimden bagimsizlik olculdu: 29 Kas'ta CL_EMILY_SERDAR_HD1 ana_ort 0.51 = CL_HD1 0.51.
- siparis_v2'de kapi a FAIL olursa siparis_kapi cikis 1 verir, TUM_RC != 0 olur ve musteri dosyasi cikmaz.
- 29 Kas tani sonuclari (kosular 46254753135, 46259870802, 46260722693):
  - CL_HD1 ana_ort 0.510 FAIL
  - CL_HD0 0.262
  - CANCER_LEO_HD1 0.476
  - Ayni girdinin iki denemesi ayni sayiyi verdi (kosu 46180946372, PLAN_NONAME_TANI.md: "Iki denemede ayni").
  - AQUARIUS_PISCES icin olcum YOK.
- Oneri: siparisten ONCE 1 tani kosusu (sentetik; icerik siparisle ayni: AQUARIUS / PISCES / standart mesaj, 8x10 dijital).
  - Sure: ~15-20 dk (tahmin, 29 Kas tani kosularindan).
  - Tani kapi a PASS ise kapi a riski kapanir. Kesit, halka ve dijital kirmizi nokta 8x10'da siparis kosusunda olculur (tani bunlari kapsamaz, inceleme ORTA 5). FAIL olursa musteri dosyasi yok; duzeltilir ve yeniden kosulur.
  - Tani kapi a FAIL ise DUR ve siparis kosulmaz. Uretim deterministik oldugu icin siparis de FAIL verir. Karar Serdar'in; YALNIZ_KONTROL yolu ancak onun acik onayiyla kullanilir.

## 4) Daha once uretildi mi
- siparis_v2 ile AQUARIUS_PISCES: YOK (Drive arama: yalniz 10 Agu 2026 eski PDF'ler, eski hat). AP kaynak dosyalari (ana.png, npz, 7200x10800 ref) bu oturumda dogrulanmadi; tani kosusu ilk dogrulama olur (dalda kaynak eksikse is durur).
- "Digital, No Names" siparisi: ilk. siparis_v2 ile 8x10 dijital MB: bu oturumda kanit yok (bilmiyorum).

## 5) Merkez / Serdar kararlari gereken
1. Dal `siparis-noname` main'e + tani kosusu (`galeri-yeni-altin` mod=tani, ciftler=AQUARIUS_PISCES): onay. Main'e almadan once CI'in yesil olmasi gerekir.
2. receipt girdisi: siparis-kisisel-oku ve siparis_v2 bugunku gecis kuraliyla mi kosacak (maskeli girdi, kosu sonra kosu_sil)?
3. YALNIZ_KONTROL: kapi FAIL'e ragmen (teslime uygun olmayan adla) dosya uretir. Inceleme bunu kapi gevsetmesine yakin buldu (KALITE 4).
   Serdar'in acik onayi gerekir; onaysiz ise satir kaldirilir.
4. Etsy alan adlari olculmedi: Etsy bos kisisellestirmeyi "Personalization" ya da "Not requested on this item." ile dondurebilir. Kod bu durumda guvenli yonde durur (cikis 1).
   Ilk adim olarak siparis-kisisel-oku kosulur. Log yalniz alan adlarini basar (degerleri degil). Alan adlari beklenenden farkliysa kod incelemeyle uyarlanir.
5. Dosya adi: kod `AstroLoveArt_Aquarius_Pisces_Midnight_Blue_8x10.jpg` uretir (onceki V2 siparisleriyle ayni). Gorevdeki `MidnightBlue` icin kesit_olcum ve yeniden adlandirma degismeli. Oneri: mevcut ad.

## 6) Inceleme bulgularinin durumu
- 1. tur:
  - Y1 kapandi (ilan_cift, FAIL testli).
  - Y2: YALNIZ_KONTROL yalniz ana_ort asiminda calisir; Serdar onayi geldi (Merkez 22:54, KARARLAR_20261202_132).
  - O3, O6, O7, D10, D11, D12 kapandi.
  - O4 ve O5 karar maddesi olarak kaldi.
  - O8 duzeltildi: "onayli ornek" ifadesi kaldirildi, kaynak siparis_kapi.py:112.
  - D9: rapor 3 guncellendi.
  - D13: mutasyon listesi bolum 1'de.
- 2. tur:
  - Halka HAM cikis kodlari eklendi: `HALKA_RC` "00" degilse YALNIZ yazilmaz (HALKA_KAPI_ATLA'dan once). Mutasyon FAIL verdi.
  - dis_p999 bilinen FAIL testi eklendi; mutasyon FAIL verdi.
  - Test depo kokunden kosar (cwd), /tmp'den de rc 0.
  - ana_ort icin ust sinir YOK. Serdar onayi "yalniz kapi a" diyor; olculmemis yeni esik onerilmedi. a'nin diger olcutleri ve dis_ort sinirlar.
  - Baska ilandan (or. YD ilani) gelen No Names siparisi ilan_cift FAIL ile DURUR (guvenli yon). Etsy okumasinda listing_id ayrica bakilir.
  - kesit_olcum'da isim alani adi = cift denetimi yok; dolu alan kesitte yine yakalanir (DUSUK).
