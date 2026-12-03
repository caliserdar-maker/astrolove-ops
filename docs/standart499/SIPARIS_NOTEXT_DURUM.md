# No Names siparisi: mesajsiz (_NoText), DURUM (3 Ara 2026 15:00 TR; dispatch YOK)

**16:20 TR: PR #72 MERGE'E HAZIR.** Head dcc34636, CI ai-beyan-test 47113471565 success. Serdar karari: secenek (b), yalniz bu siparis icin kapi a istisnasi; duzen = kosu 47109409303 (secenek 2).
- Main'e girecek dosyalar (11):
  - .github/workflows/siparis-yardimci.yml, .github/workflows/ai-beyan-test.yml
  - scripts/siparis_onizle/halka_yama/siparis_uret.py, halka_yama/siparis_kapi.py, halka_kapi.py, kesit_olcum.py, yalniz_kontrol.py
  - testler: test_isim_duzen.py, test_kapi_mesajsiz.py, test_kesit_olcum.py, test_yalniz_kontrol.py
- `kapi_a_istisna=tum`:
  - Yalniz Digital, No Names + isim_duzen B + mesaj_satiri yok.
  - Kapi a olculeri olculen tavani asamaz: ana_ort 0.763, ana_p999 11, dis_ort 0.973, dis_p999 28, kume <= esik. Yeni kusur gecmez.
  - Diger tum kapilar (b..i, kesit + dikey denge, halka JSON + ham cikis 00) PASS olmali.
  - Dosyalar `YALNIZ_KONTROL_AstroLoveArt_Aquarius_Pisces_Midnight_Blue_8x10_NoText(_Preview).jpg` + `YALNIZ_KONTROL_KESIT_1x1_..._NoText.jpg`; kosu FAIL biter (istisna kaydi).
  - Is bitince girdinin kaldirilmasi onerilir (inceleme ORTA-2).
- Merge sonrasi dispatch (siparis-yardimci, mod=siparis_v2; Serdar'in oturum ici onayi ile):
  1. Y600: tani=AQUARIUS_PISCES:8x10, format="Digital, No Names", isim_duzen=B, mesaj_satiri=yok, b_bosluk bos (600), kapi_a_istisna=tum
  2. Y300: ayni + b_bosluk=300
- Cikti: gizli `ASTROLOVE/SIPARIS/<siparis no>/V2_<kosu>/` (yeni; eskiler silinmez). Etsy okumasi: dunku OKUMA klasoru (en yeni) kullanilir. Sonra kosu_sil + 404.
- Bagimsiz inceleme: yeni YUKSEK yok. ORTA-1 / ORTA-2 kapatildi; DUSUK-1 log duzeltildi.

**15:56 TR: SECENEK 2 DENEME 1 (kosu 47109409303): gorsel temiz, dikey denge PASS, KAPI a FAIL; DUR (kapi tanimi karari Serdar).**
- Gizli Drive: `OFIS/GALERI_YENI_ALTIN/NOTEXT_ORNEK/47109409303/{Y600,Y300,M600}/ORNEK_<..>_AstroLoveArt_Aquarius_Pisces_8x10.jpg` + `_Preview.jpg`.
  Dal: `ORNEK_Y600_Y300_M600_yanyana.jpg`, `Y600_ust_bant_kontrast_x4.jpg`.
- Ayna yok: zemin ve yildizlar motorda dogal; ust bantta simetrik yildiz yok (kontrast x4 gorseli).
- Dikey denge:
  - 2:3 ana kopya: dy 642, ust 2186 / alt 2187 px.
  - 8x10 teslim (yeni kesit kapisi, altin bantlari; yildiz sayilmaz): ust 607 / alt 608 px, fark %0.03 (esik %2). PASS.
- Kapilar Y600 / Y300:
  - b c d e g h i PASS; kesit (dikey_denge dahil) ve halka 00 PASS.
  - **a FAIL: ana_ort 0.763 (esik 0.5), ana_p999 11 (10), dis_ort 0.972 (0.5), dis_p999 28 (10).**
- M600 (mesajli varsayilan) degismedi: a 0.472 / 0.447 PASS, kaydirma yok.
- Neden: kapi a referansi standart poster. Kaydirilmis posterde zemin isimasi ve ogeler dy kaydi, yildiz katmani (T5) sabit kaldi.
  - Referans ayna ile kaydirilinca yildizlar ve ust bant tutmuyor.
  - Kaydirilmayinca ana ve cember tutmuyor.
  - Bu yerlesim icin dogrudan referans poster yok.
- Karar gerekiyor (kapi tanimi; Serdar onayi):
  - (a) Mesajsiz kaydirilmis duzende kapi a: ana yalniz ana ALFASI icinde (alfa > 127) dy kaydirilmis referansla; dis bolge yildiz maskesi disinda, ust dy bandi olculmez.
    Esikler ayni, olcu bolgesi daralir: gevsetme sayilir, onay gerekir.
  - (b) Bu siparis icin KARARLAR_20261202_132 benzeri kapi a istisnasi: yalniz a FAIL, diger tum kapilar PASS; dosya YALNIZ_KONTROL onekiyle.
  - (c) Secenek 1 / 3'e don.
- En fazla 2 deneme: 1 kullanildi.

**15:30 TR: DENGELI MESAJSIZ ORNEK (Serdar 15:06 "dengelensin"): kosu 47104750238; DUR, inceleme YUKSEK (karar Serdar).**
- Gizli Drive: `OFIS/GALERI_YENI_ALTIN/NOTEXT_ORNEK/47104750238/{Y600,Y300,M600}/ORNEK_<..>_AstroLoveArt_Aquarius_Pisces_8x10.jpg` + `_Preview.jpg`.
  Dal: `docs/standart499/NOTEXT_ORNEK_47104750238/ORNEK_Y600_Y300_M600_yanyana.jpg`.
- Bosluk (2:3 ana kopya, uretim logu): icerik 1544..7971; kaydir_dy 642 -> ust 2186 px, alt 2187 px (fark 1 px = %0.01).
  8x10 olcum betigi gecersiz: altin yildizlari icerik saydi (ust 0 px). Duzeltilmeli.
- Kapilar (Y600, Y300):
  - a b c d e g h i PASS. a: ana_ort 0.471, dis_ort 0.442. c: ara 600 / 300.
  - Kesit PASS, halka 00.
- M600 (mesajli varsayilan) degismedi: kaydir_dy yok, kapilar PASS.
- Testler: siparis_onizle 12/12 rc 0, test_kapi_mesajsiz yeni (ORTA 2), mutasyonlar FAIL; dal CI 47104741970 success. PR #72 head f5b6e0b8.
- **Inceleme 2. tur YUKSEK: ayna dolgusu.** Ust bosalan 642 satir (8x10'da ~178 px) aynayla doldu.
  - Zemin egimi y=642'de kirilir: en koyu ust kenar ters doner.
  - Yildizlar y=642'ye gore simetrik ciftler olur.
  - Kapi a referansi da ayni aynayla kaydirildigi icin kusuru gormez; baska kapi da gormez.
  - Kontrast x4 ust bant: `Y600_ust_bant_kontrast_x4.jpg`.
- Secenekler (yontem degisikligi, Serdar karari):
  - (1) Ust bandi yildizsiz duz zeminle doldur.
  - (2) Motor zemin merkezini dy kaydirip ogeleri motordan once kaydir (dogal zemin + yildiz; kapi a dis bolgesi yeniden olculur).
  - (3) Bu hali goz kontroluyle kabul.
  - Oneri (2).

## Ornek (sentetik, icerik siparisle ayni)
Kosu 47100128646. Gizli Drive:
- 600 px: `OFIS/GALERI_YENI_ALTIN/NOTEXT_ORNEK/47100128646/Y600/ORNEK_Y600_AstroLoveArt_Aquarius_Pisces_8x10.jpg`
- 300 px: `OFIS/GALERI_YENI_ALTIN/NOTEXT_ORNEK/47100128646/Y300/ORNEK_Y300_AstroLoveArt_Aquarius_Pisces_8x10.jpg`
- Iki klasorde de `_Preview.jpg` var.
- Yan yana gorsel (<= 1200 px): dal `docs/standart499/NOTEXT_ORNEK_47098501911/ORNEK_Y600_Y300_yanyana.jpg`. Ayni yerlesim; ilk kosu, b_bosluk kapisi oncesi.

Kapilar (iki secenekte de):
- a b c d e g h i PASS. a: ana_ort 0.472. c: ara 600/600 ve 300/300 = b_bosluk.
- d: isim / mesaj kutusu altin 0.0. Mesajli kontrolde mesaj kutusu orani 1.06 (kosu 47098501911 M600).
- Kesit: 2 bant, sonsuz ortada; girdi, kirmizi nokta, onizleme PASS; halka 00.

Yerlesim (inceleme ORTA 1, Serdar karari):
- Satir merkezi = (blok alti + (10800 - cember ustu)) / 2; mesajli B'ye gore 116 px asagi.
- Icerik ust bosluk 1544, alt bosluk 2713 px (2:3). Icerik sayfa merkezinin 585 px ustunde.
- Ana sembol ve cember kapi a nedeniyle sabit.

## Kod
- Ilgili satirlar (dal siparis-notext): `halka_yama/siparis_uret.py` (MESAJ_SATIRI blogu) ve `siparis-yardimci.yml` (mesaj_satiri / b_bosluk girdileri, _NoText). Once kodda boyle bir secenek yoktu; tagline her zaman sablona giriyordu (`halka_yama/siparis_uret.py:31`).
- PR #72: https://github.com/caliserdar-maker/astrolove-ops/pull/72 (head a7974a13, CI 47100124743 success).

## Serdar Merge + oturum ici onaydan sonra dispatch
1. Etsy okumasi: dunku OKUMA klasoru yeniden kullanilir. siparis_v2 en yeni `OKUMA_*`'yi okur; yeni okuma istenirse `siparis-kisisel-oku`.
2. `siparis_v2` tani=AQUARIUS_PISCES:8x10, format="Digital, No Names", isim_duzen=B, mesaj_satiri=yok:
   - b_bosluk bos (600);
   - b_bosluk 300.
3. Cikti: gizli `ASTROLOVE/SIPARIS/<siparis no>/V2_<kosu>/` (yeni klasor, eskiler silinmez).
   - `AstroLoveArt_Aquarius_Pisces_Midnight_Blue_8x10_NoText.jpg` + `_NoText_Preview.jpg` + `KESIT_1x1_..._NoText.jpg`
4. Kosu kayitlari silinir, 404 dogrulanir.

Not: gecici `notext-ornek` dali silinemiyor (oturum 403); Serdar GitHub'dan siler. Ornek kosu kayitlari is bitince silinir.
