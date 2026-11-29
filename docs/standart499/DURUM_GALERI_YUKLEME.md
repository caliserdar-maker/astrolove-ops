# DURUM: galeri W06-W09 yukleme hazirligi (Merkez DUR, Serdar 29 Kas: Carsamba 2 Ara'ya kadar durduruldu). Etsy yazimi YOK.

Dal: standart-499-ornek. main son: 3d27b031 (goz onayli kapi istisna listesi data/galeri_yeni_altin/kapi_istisna.json + test; esleme not / YUKLEME_YOK).
Bitti: esleme araci (scripts/galeri_yeni_altin/esleme.py, is akisi galeri-yeni-altin-esleme.yml); 1. esleme kosusu 46270077860 PASS (304 satir / 76 cift, hata 0, Drive ID ve sha256 tam):
  docs/standart499/ESLEME_46270077860/ESLEME.csv (70 + 4 uzun ad YUKLE, ARIES_LIBRA / LIBRA_TAURUS o anki etiketle "SERDAR_GOZ_ONAYI_BEKLIYOR"; sonradan onaylandi).
Yarim: (1) istisna ciftlerinin yeniden uretimi kosuldu, SONUCU ISLENMEDI: 46271821030 (AQUARIUS_CAPRICORN W07-W09), 46271825254 (CAPRICORN_SAGITTARIUS W06-W09 + CL bilinen PASS);
  dalda kosu_46271821030 / kosu_46271825254. (2) 78 cift kaynak tablosu TASLAK, main'e ALINMADI: docs/standart499/esleme_kaynak_78_TASLAK.csv
  (312 satir; AQUARIUS_CAPRICORN W06 YUKLEME_YOK: W06 k3 istisna kapsami disi, Serdar karari gerekir). (3) 78 cift esleme kosusu BASLATILMADI.
Devam (Carsamba): 1) iki kosunun DURUM / CIKTI (PASS_ISTISNA) ve ESIT_CANCER_LIBRA kontrolu, 2) TASLAK'i data/galeri_yeni_altin/esleme_kaynak.csv olarak main'e al
  (tam test paketi), 3) galeri-yeni-altin-esleme kos, 4) bagimsiz inceleme, 5) CSV yolunu Merkez'e bildir. Acik kod eksikleri Carsamba listesinde (Merkez).
