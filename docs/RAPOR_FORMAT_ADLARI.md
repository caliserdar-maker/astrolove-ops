# RAPOR: Format adlari (5 Ara 2026)

Dayanak: Serdar KARARLAR_20261205_21 ("Evet"): "Digital, No Names" ayni; "Personalized Digital" -> "Digital, Your Names";
"Personalized Print" -> "Printed, Your Names". Merkez plani adim 1: siparis hatti yeni adlari da kabul eder, eski adlar silinmez.
Dal `format-adlari` (main 429040b6 = #86 merge'u uzerine rebase). Etsy yazimi YOK, siparis / dispatch YOK. Test verisi sahte.

## Ne yapildi (dosya:satir son commit'e gore)

| Is | Dosya:satir |
|---|---|
| Format adlari TEK KAYNAK: FORMAT_ESDEGER (yeni -> eski), BASKI, DIJITAL, FORMATLAR = BASKI + DIJITAL | scripts/siparis_onizle/siparis_v2_on_denetim.py:22-28 |
| kesit_olcum listeleri tek kaynaktan (ayri kopya yok) | scripts/siparis_onizle/kesit_olcum.py:34-38 |
| Girdi adimi case: "Printed, Your Names" baski, "Digital, Your Names" dijital; hata metinleri; aciklamalar | .github/workflows/siparis-yardimci.yml:5-7, :27, :30, :315, :319 |
| On denetim: yeni adlar ayni kurallarla (PW yalniz BASKI) | siparis_v2_on_denetim.py (denetle) |
| siparis_v2_girdi: `format_bilinen` (bilinmeyen ad DUR); yeni adlar Personalized dalindan | scripts/siparis_onizle/siparis_v2_girdi.py:127 |
| sahte_ornek_girdi: yeni ad Etsy verisinde yoksa cikis 1 (uydurma yok) | scripts/siparis_onizle/sahte_ornek_girdi.py |
| Operator kontrol listesi (TEST BASLANGIC KAPISI "Yol ve renk", PW satiri) | docs/SIPARIS_DERSLER.md (SIPARIS BASLANGIC KAPISI) |
| Yeni test test_format_adlari.py (17 kontrol), CI hat-o3 listesine eklendi | scripts/siparis_onizle/test_format_adlari.py; .github/workflows/hat-o3-test.yml |
| test_ilan_hat_bagi: karar tablosu BASKI sabiti (koddan bagimsiz), 2 yeni yml mutasyonu, 3 kotu girdi (esdeger ad farkli -> DUR, bilinmeyen ad) | scripts/siparis_onizle/test_ilan_hat_bagi.py |

Kural: dispatch `format` = Etsy siparisindeki Format AYNEN. Esdeger ad bile farkliysa DUR (format_ayni; fail-closed).
Eski siparis eski adla, yeni siparis yeni adla kosar. DEGISMEYEN (bilerek): data/pod/etsy_varyasyon_adlari.json (Etsy fotografi; adlar Etsy'de
degisince yeni envanter kosusuyla yenilenir), scripts/kart_standart/kartlar.py (galeri kartlari, Merkez plani adim 3).

## Testler (yerel, ag kapali; kaynak: test ciktilari)

- test_format_adlari 17/17, test_ilan_hat_bagi 139/139, test_hat_kusursuz 68/68, test_sahte_ornek_girdi 30/30, test_siparis_v2_girdi 0 FAIL,
  test_kesit_olcum 0 FAIL, test_sahte_senaryo 114/114, test_kusur_mod_kabuk 62/62, test_halka_23_akis 0 FAIL, test_receipt_log_kapi 0 FAIL,
  test_workflows PASS, test_kusur_kapi rc 0 (tam cozunurluk), siparis_onizle listesinin geri kalani PASS.
- Yeni adla PASS (istek ve GIRDI sonucu eski adla AYNI), eski adla PASS, bilinmeyen adla DUR ("Printed, No Names", "Digital, Your names",
  "Printed Your Names": yml case, on denetim, siparis_v2_girdi, kesit_olcum, sahte_ornek_girdi).

## Mutasyon tablosu (test icinde; her kosuda yeniden denenir)

| Mutasyon | Test | Sonuc |
|---|---|---|
| siparis_v2_girdi: "Digital, Your Names" No Names dalina | test_format_adlari M | B FAIL (yakalandi) |
| siparis_v2_girdi: format_bilinen silinir | test_format_adlari M | B FAIL (yakalandi) |
| on denetim: "Printed, Your Names" dijital listeye | test_format_adlari M | A FAIL (yakalandi) |
| yml case: "Printed, Your Names" dijitale | test_format_adlari M + test_ilan_hat_bagi C | FAIL (yakalandi) |
| yml case: "Digital, Your Names" case'ten silinir | test_ilan_hat_bagi C | FAIL (yakalandi) |
| sahte_ornek_girdi: veride olmayan yeni ada geri donus | test_format_adlari E | FAIL (veride YOK -> cikis 1 beklenir) |

Ek: test_hat_kusursuz'daki bir mutasyon (Personalized Digital yanlis ret) format listesi degisince sessizce es deger olmustu (desen yok, metin
degismiyordu); desen varligi sarti eklendi, artik desen yoksa test FAIL verir.

## Merkez dogrulamasi sonrasi eklenen testler (PR #88; yalniz test, kod DEGISMEDI, ONAYLI_OZET degismedi)

| Bulgu | Eklenen test | Mutasyon (gercek dosyada) | Sonuc |
|---|---|---|---|
| ORTA 1 | test_format_adlari B: her yeni adda "isimler dolu + mesaj bos", "mesaj dolu + 1. isim bos", "2. isim bosluk" -> cikis 1 | siparis_v2_girdi `mesaj_dolu ... or fmt == "Digital, Your Names"` | test_format_adlari M FAIL; test_ilan_hat_bagi rc 1 (kotu girdi kabul) |
| ORTA 1 | test_ilan_hat_bagi kotu girdiler: Printed / Digital, Your Names bos mesaj ve bos isim (bash Girdi adimi) | siparis_v2_girdi isim sarti `... or fmt == "Printed, Your Names"` | test_format_adlari M FAIL; test_ilan_hat_bagi rc 1 |
| DUSUK 2 | test_kesit_olcum teslim dosyali: Digital, Your Names ic kirmizi nokta FAIL (dijital kural, 20 MB); Printed, Your Names ic nokta PASS (baski, yalniz bilgi, 100 MB), kenar seridi FAIL | kesit_olcum `kirmizi_tara(... dijital=BEKLENEN_FORMAT in <eski sabit liste>)` | test_kesit_olcum rc 1 |
| DUSUK 2 | ayni | kesit_olcum `boyut_siniri` eski sabit baski listesi | test_kesit_olcum rc 1 |
| DUSUK 3 | test_format_adlari B: Etsy adi buyuk harf / kucuk harf / virgulden sonra bosluksuz -> format_ayni DUR | siparis_v2_girdi `format_ayni` harf duyarsiz (.lower()) | test_format_adlari rc 1 |

Yerel sonuclar (ag kapali): test_format_adlari 20/20, test_kesit_olcum 0 FAIL, test_ilan_hat_bagi 143/143.

## ONAYLI_OZET

- Eski (#86, main): d130279050721a12384faee4b58ef03cd82f240eedb8c4198cd05ad10abdea6c.
- Yeni: c32ea0209ba27148596072dba5284b2da0e0d0f2bc18dde62a25f5ee1b356b93.
- Neden: siparis_v2 isi DEGISMEDI; degisen (a) girdi tanimi aciklamasi (format, renk) ve Girdi adimi case / hata satirlari
  (siparis-yardimci.yml:315, :319), (b) cagrilan betikler: siparis_v2_on_denetim.py, kesit_olcum.py, siparis_v2_girdi.py, sahte_ornek_girdi.py.

## Bagimsiz inceleme (tek ajan, Opus high, fec5451..32446d9)

- YUKSEK 1 (DUZELTILDI): sahte_ornek_girdi yeni ad icin esdeger eski adin Etsy verisini kullanip "Etsy'de yoksa cikis 1" kuralini gevsetiyordu
  (Serdar onayi yok). Geri donus kaldirildi; veride yoksa cikis 1; test E bunu ve sahte veriyle PASS'i denetler.
- ORTA 2 (ACIK, sonraki is): Etsy'de adlar degisip envanter verisi yenilenince eski adlar veriden duser; eski adla sahte_ornek kosan testler
  (test_sahte_ornek_girdi, test_sahte_senaryo, test_kusur_kapi duzenegi) ve kart karsilastirmasi (kartlar.py eski ad) FAIL verir. Veri
  yenileme isinde bu testler yeni adlara tasinmali (Merkez plani adim 2 / 3 ile birlikte). Uydurma veriyle onlenmedi (YUKSEK 1).
- ORTA 3 (ACIK, olculmedi): Etsy ad degisince receipt'teki Format degerinin tam "Digital, Your Names" / "Printed, Your Names" gelecegi ve eski
  siparisin eski adi tasiyacagi Etsy'de olculmedi (CLAUDE.md ETSY OKUMA YOLU OLCUMU). Hata olursa format_ayni / format_bilinen DUR verir
  (fail-closed). Ilk yeni adli sipariste KISISEL.json Format satiri Merkez'ce kontrol edilmeli.
- ORTA 4 (DUZELTILDI): docs/SIPARIS_DERSLER.md operator kontrol listesi yeni adlari iceriyor. astrolove-siparis skill'i bu depoda degil;
  Merkez gunceller.
- DUSUK 5 (DUZELTILDI): test B artik GIRDI sonucunun (kural seti) yeni / eski adda esitligini de ister; docstring'deki "D FAIL" iddiasi kaldirildi.
- DUSUK 6 (bilgi, onceden var): test_ilan_hat_bagi karar tablosunun format kumesi koddan (KO.FORMATLAR) gelir; sabit beklenen kume
  test_format_adlari A'da.
- DUSUK 7 (DUZELTILDI): eski adla kalan aciklamalar guncellendi; FORMATLAR BASKI + DIJITAL'dan turetiliyor.
- Temiz bulunan: siparis_v2 disinda format adina bakan uretim yolu yok (siparis-giris format okumaz; Prodigi router "digital" alt dizesiyle
  karar verir: yeni adlarda ayni sonuc); bash case tirnakli, adlar 19 karakter; gizlilik temiz.
- Ikinci tur yapilmadi: duzeltmeler kapi gevsetmesini geri aldi (sikilastirma) ve testlerle kanitlandi (KALITE KURALLARI 6).

## Surec notu

- Ilk format commit'i (55e40be) tum siparis testleri kosulmadan atildi; sonradan iki test FAIL cikti (hata metni deseni, es deger mutasyon),
  ayni dalda push oncesi duzeltildi. Uzaga FAIL'li commit gitmedi ama "once test, sonra commit" sirasi bozuldu.

## CI

- 5b82ade (PR #88 ilk basi): ai-beyan-test 47504272127, hat-o1-test 47504272121, hat-o2-test 47504272132, hat-o3-test 47504272170: hepsi success (kaynak: GitHub API actions/runs).
- 2650f8b: 4/4 success (47506894880, 47506895045, 47506894846, 47506894870). Son commit'in CI'i PR #88 aciklamasinda.
- PR merge EDILMEDI (Serdar).
