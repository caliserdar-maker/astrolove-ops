# Cam + standee galerisi (78 cift): K4 referans degisikligi kaniti (10 Ara 2026)

Bu klasor yalniz kanittir. Kodu depoda calistirilmaz; galeri uretimi laptop klasorunde yapildi (`<KOK>/yeni_urun_plan/galeri_cam_std`).

## Ne degisti
- K4 (geometri kapisi) ilk tanimi her sahnenin olculerini `veri/dortgenler.json` ile birebir esit istiyordu.
  - Bu dosya pilot olcumudur ve pilot D1 tasarimiyla olculdu.
- Cam sahnelerindeki iki anahtar tasarimin icerigine baglidir: `en_boy_sapma_yuzde` ve `duzleme_geri_en_boy_sapma_yuzde`.
  - Ikisi de kazima iceriginin sinir kutusu oranidir.
  - Galeri ise siparis yolu maskesini kullanir (`siparis_cam_std.cam_maske(poster_maskesi(...))`).
  - Bu yuzden ilk kosuda 78/78 cift bu iki anahtarda FAIL verdi. Kayit: `veri/MANIFEST_k4eski_K4.json`.
  - Degerler 78 ciftin hepsinde ayni ama D1 olcumunden farkli. Ornek, `cam_g3_raf` `en_boy_sapma_yuzde`: -0.29 (78 ciftte ayni), D1 olcumu -0.44.
- Yeni tanim (`kod/galeri78.py`, `ICERIK` / `K4_ICERIK_REF`): bu iki anahtar, pilot kodunun AYNI tasarimla olctugu degere birebir esit olmali.
  - Pilot kodu: `kod/yerlestir_pilot_yedek.py`, tam kare.
  - Referansi ureten betik `k4ref/ref_yaz.py`, cikti `k4ref/K4_icerik_ref.json`.
  - Tolerans yok.
  - Geometri anahtarlari (plaka ve tasarim dortgeni, plaka orani; standee anahtarlarinin hepsi) yine `dortgenler.json` ile birebir.
  - `tasarim_disari_px` yine 0 olmali.

## Kanit
1. `k4ref/kontrol.py`:
   - Pilot kodu CANCER_LIBRA ve GEMINI_VIRGO'nun siparis yolu tasarimiyla calistirildi.
   - Galerinin ROI yolu olcumleriyle karsilastirildi.
   - 10/10 sahnede her olcum ESIT: `k4ref/sonuc.json`.
2. `kod/k4_yeniden.py`: K4'u yeni tanimla yeniden hesaplar, render yapmaz. Bilinen FAIL 4/4 yakalandi:
   - eski D1 referansi
   - referansta +0.01 kaydirma
   - cam dortgeninde 1 px
   - standee panel alaninda 1 px
3. Sonuc (`veri/MANIFEST.json`, sha256 dahil): 78/78 PASS.
   - K1: pilot birebir.
   - K3 kimlik: 702/702; bilinen FAIL yakalandi.
   - K4: yeni tanim.

## Inceleme icin soru
Bu degisiklik gevsetme mi? Iki taraf:
- Esitlik korunuyor, yalniz referans dosyasi ayni tasarimin olcumuyle degisiyor.
- Ama referans, galeriyi ureten kodun bir onceki surumuyle (pilot kodu) uretiliyor.

## Inceleme sonrasi ekler (10 Ara)
1. Pilot kodu eski D1 ile dortgenler.json'i birebir uretiyor (`k4ref/pilot_yeniden.py`, sonuc `k4ref/pilot_yeniden_sonuc.json`):
   - `k4ref/pilotyol.py` = `kod/yerlestir_pilot_yedek.py`; tek fark iki gorsel kayit yolu (`pilot/` yerine `_arac/k4ref/`), pilot/ klasorune yazmaz.
   - Eski D1 (`cam_odul/onizleme/D1_kazima_SB_1425x2250.png`) + O1_v18 ile: 9 gorselin dortgen olcumleri `pilot/dortgenler.json` ile birebir (fark yok).
   - Uretilen 9 PNG, `pilot/` PNG'leriyle bayt bayt ayni (sha256).
   - Kosu oncesi / sonrasi `pilot/` sha256 listesi ayni (`k4ref/pilot_sha.txt`): ezilme yok.
   - Onay kaydi: pilot gorselleri Drive esitlemesindeki kopyalarla boyut ve degisiklik zamani ayni; PNG'ler TEMAS_PILOT (onaya sunulan, 21:30) oncesinde yazilmis ve sonra degismemis. Drive md5 karsilastirmasi bu araclarla yapilamadi.
2. K2 sonuca giriyor: `galeri78.k2_kontrol` (kenar payi her yonde >= 20 px, onbellekten gelen deger dahil) `cift_sonuc` icinde. 78/78 K2 PASS (en kucuk pay 86 px).
3. Bilinen FAIL testleri artik kopya fonksiyona degil `galeri78.py`'deki gercek kapilara (`k4_kontrol`, `cift_sonuc`) uygulanir. `kod/k4_yeniden.py` sonucu (`k4ref/k4_yeniden_log.txt`):
   - K4 bilinen FAIL 5/5 (eklenen: tasarim_disari_px = 1).
   - K2: pilot PASS, kenar 19 px FAIL, pay kaydi yok FAIL.
4. Gercek koda mutasyon (galeri78.py gecici bozuldu, sonra geri yuklendi, sha ayni): 4/4 yakalandi (K4 karsilastirma kapali, K4 disari_px kapali, K2 esigi 19, K2 sonuca girmiyor).

## Ikinci inceleme sonrasi (10 Ara, merge oncesi 4 is)
1. `k4ref/k4_yeniden_log.txt` ve `veri/MANIFEST.json` bu commit'teki kodla (`kod/galeri78.py`, `kod/k4_yeniden.py`) yeniden uretildi. Dosyadaki kanit:
   - K4 bilinen FAIL 12/12: eski D1 referansi, ref 0.01 kaydirma, cam dortgen 1 px, std panel alani 1 px, tasarim_disari 1 px, bos olcum, eksik sahne, eksik anahtar, fazla anahtar, eksik gorsel, fazla sahne, sahne kaydi bos.
   - K4 bilinen PASS: pilot, 9 jpg'li klasorle.
   - cift_sonuc bilinen 6/6: pilot PASS; K4 FAIL, K4 yok, K3 bir sahne FAIL, K3 bos, K3 eksik sahne -> FAIL.
   - 78/78 PASS (MANIFEST `ozet`).
2. Mutasyon (`k4ref/mut113.py`, sonuc `k4ref/mutasyon_log.txt`): galeri78.py gecici bozulur, k4_yeniden.py kosar, dosya ve MANIFEST geri yuklenir (sha kontrolu). 10/10 yakalandi: sahne kumesi, olcum yok, anahtar kumesi, tasarim_disari, jpg, geometri esitligi, cift_sonuc K4, K3 sahne kumesi, K3 PASS, K2 esigi.
3. `k4_kontrol` fail-closed: bos / sozluk olmayan olcum, sahne kumesi ve her sahnenin anahtar kumesi pilot/dortgenler.json ile birebir degilse, urun farkliysa ya da (klasor verilince) jpg eksikse FAIL. `cift_sonuc`: K4 yok ya da K3 sahne kumesi eksik / bos ise FAIL.
4. `k4ref/pilotyol.py` dogrudan calistirilinca `pilot/`'a yazmaz: cikti klasoru arguman olarak verilir, `pilot/` altindaysa DUR (denendi: argumansiz, `pilot`, `pilot/alt` -> cikis 1). `pilot/` sha256 listesi `k4ref/pilot_sha.txt` ile ayni (11/11).

## Ikinci tur inceleme sonrasi (10 Ara, kucuk duzeltmeler)
1. Gorsel kapisi: `galeri78.jpg_saglam` sahne jpg'sinin var, JPEG ve tam cozulur (Image.open + load + format JPEG) oldugunu denetler; yalniz varlik yetmez. `k4_yeniden.py` gecici klasorde gercek JPEG'lerle dener: bilinen PASS (9 tam jpg, bozma sonrasi geri yuklenince yine PASS) ve bilinen FAIL eksik, 0 bayt, acilamayan, kesik JPEG (yarim veri), .jpg adli PNG.
2. `kod/yerlestir.py` ve `kod/yerlestir_pilot_yedek.py` dogrudan calistirilinca `pilot/dortgenler.json`'a yazmaz: pilotyol.py ile ayni kural (cikti klasoru arguman, `pilot/` altindaysa DUR). Yol kontrolu uc dosyada `os.path.normcase(os.path.realpath())` + commonpath. Denendi (her dosya icin cikis 1): argumansiz, `pilot`, BUYUK HARF `PILOT` yolu, `pilot/../pilot/alt`, ters bolu `pilot\x`. `pilot/` sha256 11/11 degismedi (`k4ref/pilot_sha.txt`).
3. `veri/MANIFEST.json`:
   - `kod_sha256`: galeri78.py ve k4_yeniden.py icin yerel sha ve depo kopyasi sha'si (`<KOK>` anonimlestirmesinden sonra). Depodaki `kod/galeri78.py` sha256 = 9e0dfb9c...1252, `kod/k4_yeniden.py` = 967ca17d...adc; MANIFEST ile ayni.
   - `kapilar.K4_tanim` FAIL kosullarini sayar: olcum bos / sozluk degil; sahne kumesi farkli; sahne kaydi sozluk degil (None dahil); anahtar kumesi farkli; urun farkli; geometri anahtari farkli; tasarim_disari_px != 0; sahne jpg'si yok, 0 bayt, acilamiyor, kesik ya da JPEG degil.
4. Sonuc (`k4ref/k4_yeniden_log.txt`, bu commit'teki kodla): K4 bilinen FAIL 16/16, K4 bilinen PASS (pilot klasorlu), K2 bilinen 3/3, cift_sonuc 6/6, 78/78 PASS.
5. Mutasyon (`k4ref/mut113.py`, `k4ref/mutasyon_log.txt`): 14/14 yakalandi. Yeni: jpg kontrolu kaldir, yalniz varlik (eski kapi), load kaldir, format kontrolu kaldir, istisnada True.
