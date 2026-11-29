# 5_uzun6_ornek: uzun adli 6 cift, 3. deneme ORNEK (Serdar 29 Kas "ok"; kosu 46268127426, main b66c2aa8). Etsy yazimi YOK.

Yontem: yazi kucultulmez, silinmez, tasinmaz. Yeni altin boyama bolgesi o karttaki eski yazinin olculen x kutusu + 40 px kadar acilir
(degistir.py baslik_isle); renk degisimi onayli yolla ayni (_baslik_bolge). Diger 70 ciftte bolge sabit 900-2100 (yol degismedi).

Cift basina W07 / W08 / W09 x 5 JPG = 15 (toplam 90, en buyuk kenar 1200 px):
- `<KART>_TAM.jpg`: tam kart, ESKI (galeri V11) sol / YENI sag, ayni olcek
- `<KART>_BASLIK_SOL_1e1.jpg`, `<KART>_BASLIK_SAG_1e1.jpg`: Canva baslik bandi 1:1 KUCULTMESIZ (x 700-1500 / 1500-2300, y 300-470), ESKI ust / YENI alt
- `<KART>_BASLIK_KONTRAST4.jpg`: ayni bant 4 kat kontrast (iz kontrolu), ESKI ust / YENI alt (x 0.75; kontrast her kirpimin kendi ortalamasina gore, YENI zemin turuncu gorunur, gercek zemin farki p99 6.8)
- `<KART>_k1_YAZI_1e1.jpg`: poster yazi bandi 1:1, ESKI ust / YENI alt
Ayni dosyalar Drive: OFIS/GALERI_YENI_ALTIN/<CIFT>/46268127426_1/goz/.

| cift | eski yazi x (en, px) | boyama bolgesi x | baslik kapisi (W07-W09) | kosu sonucu |
|---|---|---|---|---|
| AQUARIUS_SAGITTARIUS | 860-2138 (1279) | 820-2178 | PASS: IoU 0.9968, eski renk cekirdek 0 px, iz 0 | PASS |
| CAPRICORN_CAPRICORN | 861-2135 (1275) | 821-2175 | PASS: IoU 0.9967, 0 px, iz 0 | PASS |
| SAGITTARIUS_SAGITTARIUS | 791-2207 (1417) | 751-2247 | PASS: IoU 0.9969, 0 px, iz 0 | PASS |
| SAGITTARIUS_SCORPIO | 895-2103 (1209) | 855-2143 | PASS: IoU 0.9963, 0 px, iz 0 | PASS |
| AQUARIUS_CAPRICORN | 895-2101 (1207) | 855-2141 | KOSMADI (kapi d once DUR) | DUR kapi d: W09 k1 galeri halkasi bulunamadi (bu kosuda W06 islenmedi) |
| CAPRICORN_SAGITTARIUS | 827-2173 (1347) | 787-2213 | KOSMADI (kapi d once DUR) | DUR kapi d: W09 PW isimler 6.6 px |

Kaynak: daldaki kosu klasoru docs/standart499/kosu_46268127426/ (OLCUM_TUM_<CIFT>.json genis, BASLIK_<CIFT>.json, CIKTI_<CIFT>.json, DURUM.md).
Bilinen PASS: CL ve ARIES_CANCER W07-W09 ciktilari onayli 46254432101_1 ile sha256 AYNI (ESIT_*.json) ve baslik kapisi PASS (IoU 0.9972 / 0.9971, 0 px, iz 0).
Not: W07 / W08 / W09 baslik bantlari bayt bayt ayni (ayni Canva basligi). Baslik kapisi esigi d775fabf ile IoU 0.95 (b66c2aa8'deki 0.80 gevsetmesi geri alindi; bu kosunun degerleri 0.95'i geciyor).
