# RAPOR KART (CL, KARARLAR_116 a-e) + D77 durumu, 28 Kas gece

Kosular: galeri-yeni-altin mod=kart `46180625507` (main 888ee611) ve `46180946372` (main 8fecc708, yalniz noname tani satiri eklendi).
Drive: OFIS/GALERI_YENI_ALTIN/KART_ORNEK/46180625507_1/ (tam boy kartlar + KART_OZET.json). Dalda paftalar: docs/standart499/kosu_46180625507/.
Etsy yazimi YOK.

| kart | degisiklik | kapi / kanit (KART_OZET.json) |
|---|---|---|
| W02 (a) | alt not "Personalized with your names, or simply your two signs" | eski cizim Drive asli W02 ile BAYT BAYT ayni (sha256 1a09979e...); fark yalniz alt not bandi, bant disi p99.9 0 / max 0 |
| C3 / W03 (b) | alt nota ikinci satir "Or choose Digital, No Names: your two signs with Two Signs, One Story" | taban: onayli D kosusu (46161491148) yeni altinli W03; bant duzenleme, bant disi p99.9 2 / max 5, bant zemini fark 0 |
| C1 / W04 (c) | 3 format: Digital, No Names US$4.99 / Personalized Digital US$9.90 / Personalized Print US$24.90 - US$69.90; 14 Sizes satiri ve alt not aynen | kart_isle kapilari (metin birebir, Title Case, yasak karakter, renk) PASS. "Free shipping worldwide" satiri Personalized Print altinda korundu; Etsy kargo profiliyle dogrulanmadi |
| C2 / W05 (d) | 01: "For personalized orders, we send a preview via Etsy Messages within 12 hours of your order" | 24 saatlik cizim canli MANIFEST_W05 sha256 ile AYNI (8212cb8f...; P1G_W05_20261106_090016); fark yalniz 01 blogunda (02 blogu y 950 ustunde), bant disi 0 / 0 |
| (e) No Names ornek posteri | CL, CANCER / LIBRA, "Two Signs, One Story"; mevcut siparis motoru (motor_gpt d2b414ee + halka_yama, HALKA_DUZELT=1, MB 11x14), ucretli uretim yok | 2 denemede de siparis_kapi kapi a FAIL: ana_ort 0.51 > 0.5 (ana_p999 9 <= 10, dis_ort 0.459, kume 2 px PASS); b, c, d, e, g, h, i PASS. Kural geregi gorsel YAZILMADI. DUR |
| C4 | "Personalized or Digital, No Names" | (e) ornek posteri olmadan yapilmadi |

Kart notu: C1 basligi "Digital File or Print" kaldi; format adlari KARARLAR_98 sirasiyla. Ingilizce metinde uzun / orta tire yok (fiyat araliginda ASCII "-").

## Risk (kanitli, dogrulanmadi)
(e)'de kapi a'yi dusuren olcu ana sembol bolgesi (isim / mesaj bandi disinda). Isimden bagimsiz oldugu icin GERCEK CANCER_LIBRA MB baski
siparisinde de (HALKA_DUZELT=1 yolu, siparis-giris.yml:211-234) kapi a 0.51 ile FAIL olabilir. Onerim: son CL MB siparis kaydinin KAPI.json'u
(Drive) okunarak dogrulanmasi. Kapi esigi degistirilmedi.

## D77
Durum degismedi: RAPOR_D6.md karar A (canli eslesme olcusu / esigi) bekleniyor. Onayli tam cozunurluk esigi gercek veride 30/30 yanlis DUR.
Karar gelince: 6 cift tekrar -> temizse 77.
