# Ilk No Names siparisi: DURUM (3 Ara 2026 00:15 TR; dispatch YOK)

**00:53 TR: IKI SECENEK URETILDI (Serdar 00:41 "her ikisini de uret"; dispatch Serdar onayiyla bu oturumdan). Etsy yazimi ve musteriye gonderim YOK.**
- Etsy okumasi 46978437731 PASS.
  - Alanlar yalniz Format / Color / Size; ilan 4570113675 = AQUARIUS_PISCES.
  - Logda siparis no acik satir 0.
- Klasor esleme (gizli `ASTROLOVE/SIPARIS/<siparis no>/`):
  - Secenek 1, 300 px: `V2_46978643997/`. main dcf7b55c.
  - Secenek 2, 600 px: `V2_46978660685/`. siparis-noname b9258afa.
- Her klasorde ayni adlarla:
  - `AstroLoveArt_Aquarius_Pisces_Midnight_Blue_8x10.jpg` (teslim)
  - `..._8x10_Preview.jpg` (onizleme)
  - `KESIT_1x1_AstroLoveArt_Aquarius_Pisces_Midnight_Blue_8x10.jpg` (kesit)
  - KAPI / KESIT_OZET / HALKA_KAPI / SURE / siparis.json ve mavi kontrol goruntuleri
  - Drive md5 = yerel.
- Kapilar, iki kosuda da:
  - GIRDI PASS: No Names, ilan_cift, renk, olcu, format.
  - Uretim a b c d e g h i PASS.
  - Kesit / kirmizi nokta / teslim / onizleme PASS.
  - Halka baski 0.0273 / 0.0269 (esik 0.02 kodlama 0.0142 / 0.0143) PASS.
  - Halka onizleme kodlama 0.0243 / 0.0244 (esik 0.04) PASS.
  - TUM_RC 0.
- Kosu kayitlari silindi: 46978437731, 46978643997, 46978660685; ucu de HTTP 404.

**00:35 TR: PR #70 main'e birlesti (dcf7b55c, B bosluk 300 px). 600 px icin yeni PR #71:**
https://github.com/caliserdar-maker/astrolove-ops/pull/71
- Head b9258afa. Yalniz siparis_uret.py (bosluk 600) ve test_isim_duzen.py degisiyor.
- CI: 4 kontrol success (ai-beyan-test 46974324363).
- 300 px ile teslim dosyasi URETILMEZ. Dispatch, PR #71 birlestikten sonra Merkez'den.
- 600 px ornek: `OFIS/GALERI_YENI_ALTIN/NONAME_ISIMSIZ_ORNEK/46974328814/B/ORNEK_B_AstroLoveArt_Aquarius_Pisces_8x10.jpg`

**00:33 TR: B, bosluk 2 kat (Serdar kesin olcu): YENI ORNEK + PR 70 CI YESIL.**
- Kosu 46974328814. Tam boy gizli Drive: `OFIS/GALERI_YENI_ALTIN/NONAME_ISIMSIZ_ORNEK/46974328814/B/ORNEK_B_AstroLoveArt_Aquarius_Pisces_8x10.jpg` (+ `ORNEK_B_Preview.jpg`).
  Dal: `docs/standart499/NONAME_ISIMSIZ_ORNEK_46974328814/` (<= 1200 px).
- Bosluk 300 -> 600 px (2:3 ana kopya). Sonsuz x 3600'de, iki yan esit; dikey konum ayni; satir cember capi icinde.
- Kapilar: a b c d e g h i PASS; kesit, girdi, kirmizi nokta, onizleme PASS; halka 00.
  - a: ana_ort 0.472, ana_p999 9, dis_ort 0.447, dis_p999 9, kume 1 px.
  - d: isim izi 0.0 / 0.0.
- test_isim_duzen: 600 px esit ve cember ici, 5 cift; bilinen FAIL: bosluk 1800 cemberi asar.
- PR 70 head b9258afa, CI ai-beyan-test 46974324363 success.
- 510 px'lik ara kosu (46973929109) Serdar'in 2 kat duzeltmesiyle iptal edildi.
- Merkez onaylari kayda gecti: (a) siparis no maskeli girdi (gecis kurali, kosu sonra silinir); (b) B kapi tanimi degisikligi Serdar B karari kapsaminda.

**00:15 TR: PR 70 CI YESIL.** ai-beyan-test 46970978194, head 68ffa53c, 4/4 is success.
- Onceki kirmizinin (46969732870, siparis-onizle-test) kok nedeni: yeni `isim_duzen` satiri `set -u` altinda `$ID_` okuyordu. test_halka_23_akis Girdi adimini ID_ vermeden kosuyor, bu yuzden "ID_: unbound variable" ile 3 test FAIL verdi.
- Duzeltme: `${ID_:-}` (68ffa53c). Gercek dispatch'te ID_ her zaman verilir; davranis degismedi.
- B ornegi gizli Drive (tam boy): `OFIS/GALERI_YENI_ALTIN/NONAME_ISIMSIZ_ORNEK/46969732858/B/ORNEK_B_AstroLoveArt_Aquarius_Pisces_8x10.jpg`

## B ornegi (Serdar KARARLAR_20261202_137), son hal
- Kosu 46969732858. Gercek motor; sentetik ama icerik siparisle ayni: AQUARIUS_PISCES, MB, 8x10, "Two Signs, One Story", isim yazisi yok.
- Drive: `OFIS/GALERI_YENI_ALTIN/NONAME_ISIMSIZ_ORNEK/46969732858/B/ORNEK_B_AstroLoveArt_Aquarius_Pisces_8x10.jpg` (2400x3000) + `ORNEK_B_Preview.jpg`
- Dal (<= 1200 px): `docs/standart499/NONAME_ISIMSIZ_ORNEK_46969732858/ORNEK_B_8x10_dal.jpg`, `ORNEK_B_alt_1x1_dal.jpg`
- Yerlesim:
  - Sonsuz tam ortada (x 3600).
  - Semboller sonsuzdan esit 300 px uzakta.
  - Satir, cember / ana blogun alti ile mesaj ustu arasinda dikey ortada.
  - Mesaj yeri degismedi.
  - Onceki B ornegine (46960646687) gore sonsuz ~128 px (2:3) ortaya alindi; inceleme bulgusu.
- Siparis kapilarinin hepsi PASS (siparis_v2 zinciri, sentetik KISISEL; dosya: KAPI_B.json, KESIT_OZET_B.json, RC_B.txt ayni klasorde):
  - Uretim kapilari a b c d e g h i PASS. Kapi a: ana_ort 0.472, ana_p999 9, dis_ort 0.446, dis_p999 9, kume 1 px. Kapi a istisnasi GEREKMIYOR.
  - c (B): kucuk1 AQUARIUS, kucuk2 PISCES, sira, sonsuz ortada, ayni satir: PASS.
  - d: isim kutularinda altin 0 px (isimli kontrol posterde oran 1.05; kosu 46967592861).
  - Kesit: 3 bant, satirda 3 kume, sonsuz ortada; girdi (No Names + ilan no) PASS; kirmizi nokta (dijital) PASS; onizleme PASS.
  - Halka baski ve onizleme PASS (ham cikis 00).

## Kod onayi: PR
https://github.com/caliserdar-maker/astrolove-ops/pull/70 (dal siparis-noname -> main)
- Testler yerelde rc 0. CI yesil (46970978194).
- Bagimsiz inceleme 3 tur; YUKSEK bulgular duzeltildi.
  - B'de kapi tanimi degisiyor: b'de isimler dE disinda, d'de IoU yerine isim kutusu altin orani. Bu degisiklik Serdar'in B kararinin kapsami olarak yazildi; ayrica onay gerekiyorsa sorulmali.
  - Dikey ortalama goruntuden olculmuyor: uretim konumu test_isim_duzen ile denetleniyor; goruntude yalniz kesit 3 bant ve sonsuz ortada olculuyor.

## BASLANGIC KAPISI
| Madde | Durum |
|---|---|
| Etsy okumasi (KISISEL.json, listing_id ile cift) | HAYIR, kosulmadi. siparis-kisisel-oku `receipt` girdisi ister (maskeli, sonra kosu_sil). Merkez onayi bekleniyor. |
| Yol / format | EVET (PR 70 main'e alininca): format "Digital, No Names", isim_duzen B |
| Olcu 8x10 | EVET. DIJITAL_KODLAMA 8x10 L100_C1; teslim 2400x3000 (ornekte kapi g PASS) |
| Kod sabit (ref SHA + CI) | HAYIR. Merge sonrasi main SHA + CI yesil gerekir. Motor d2b414ee. |
| Testler cikis 0 | EVET (yerel, dal) |
| Calisan kosu 0 / Etsy kilidi | 00:07 TR: yalniz ai-beyan-test (dal CI) calisiyor; Etsy kosusu yok |
| Cift alfabetik | EVET (AQUARIUS < PISCES; ilan no esitligi okumada denetlenir) |
| Kalanlar | dispatch sonrasi: bitti tanimi, kosu_sil, Merkez 1:1 |

## Dispatch sirasi (Merkez "dispatch" yazinca; siparis no yalniz girdi, maskeli)
1. `siparis-kisisel-oku` receipt. Logda yalniz alan adlari ve listing_id gorunur.
2. Alanlar beklenenle tutuyorsa `siparis-yardimci` mod=siparis_v2, tani=AQUARIUS_PISCES:8x10, format="Digital, No Names", isim_duzen=B.
3. Cikti: gizli `ASTROLOVE/SIPARIS/<receipt>/V2_<kosu>/`.
   - Dosya adi `AstroLoveArt_Aquarius_Pisces_Midnight_Blue_8x10.jpg` (mevcut kural).
4. kosu_sil.

Tahmini sure: Merge + CI ~10 dk, okuma ~3 dk, uretim ~15 dk (ornek kosular 4-15 dk; tahmin).
