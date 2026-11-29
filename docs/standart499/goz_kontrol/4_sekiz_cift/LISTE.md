# 4_sekiz_cift: W06-W09'da durdurulan 8 cift, duzeltme sonrasi ESKI / YENI (Merkez 29 Kas EK GOREV)

Etsy yazimi YOK. Cift basina 13 JPG (toplam 104, en buyuk kenar 1200 px):
- `<CIFT>_W0x_<EK>_TAM.jpg`: tam kart, ESKI (galeri V11) sol / YENI sag, ayni olcek
- `<CIFT>_W0x_<EK>_k<j>_YAZI_1e1.jpg`: poster yazi bandi 1:1, ESKI ust / YENI alt (W06'da 3 kutu)
- `<CIFT>_W07|W08|W09_<EK>_BASLIK.jpg`: Canva baslik bandi (x 700-2300, y 300-470; 1:1 DEGIL, x 0.75 kucultulmus), ESKI ust / YENI alt

| cift | kosu | kapi | duzeltme | kapi d en buyuk abs(fark) px |
|---|---|---|---|---|
| AQUARIUS_SAGITTARIUS | 46263997715 | PASS | baslik 1279 -> 1120 px (x 0.876) | 4.1 |
| CAPRICORN_CAPRICORN | 46263997715 | PASS | baslik 1275 -> 1120 (x 0.878) | 4.8 |
| SAGITTARIUS_SAGITTARIUS | 46263997715 | PASS | baslik 1417 -> 1120 (x 0.790) | 4.0 |
| SAGITTARIUS_SCORPIO | 46263997715 | PASS | baslik 1209 -> 1120 (x 0.926) | 3.3 |
| AQUARIUS_CAPRICORN | 46264565968 | DUR (kapi d) | baslik 1207 -> 1120 (x 0.928) | 2.6; olculemeyen W06 k3 + W09 k1 (galeri halkasi bulunamadi; W09 k1 cikti isimler 7.6) |
| CAPRICORN_SAGITTARIUS | 46264565968 | DUR (kapi d) | baslik 1347 -> 1120 (x 0.832) | 6.6 (W09 PW isimler; cikti 9.4, galeri 2.8) |
| ARIES_LIBRA | 46264565968 | PASS | satir atamasi kaynak sirasindan (6 kutu) | 3.7 |
| LIBRA_TAURUS | 46264565968 | PASS | satir atamasi kaynak sirasindan (6 kutu) | 5.3 |

Kaynak: daldaki kosu klasorleri (OLCUM_TUM_<CIFT>.json sigdir, CIKTI_<CIFT>.json). Eski en galeri girdisinin alfasindan, yeni en uretici alfasindan (cikti JPEG'inden degil).
UYARI (bagimsiz inceleme, YUKSEK): uzun adli 6 ciftte eski yazinin yerinde eski harflerin silueti leke olarak kaliyor (4x kontrastta okunuyor; AQUARIUS_CAPRICORN W09 PW
BASLIK'ta normal kontrastta da). Kapi bunu yakalamiyor. Bu 6 ciftin basligi KABUL EDILEBILIR DEGIL; yontem karari bekleniyor (RAPOR_KART78.md "8 CIFT DUZELTMESI" B).
