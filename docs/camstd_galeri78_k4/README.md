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
