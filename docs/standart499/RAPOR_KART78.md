# RAPOR KART78 (29 Kas; Merkez kararlari RAPOR_KART78_DUR 1-3)

Etsy yazimi YOK. Kod main 2c9a55eb (push CI ai-beyan-test 46237318791 yesil).
Canli yedek: galeri-v11-yedek-oku 46236502327 (Etsy salt okuma) + yedek-indir 46237122892 -> TEMP/POSTER_GALERI_V11_YEDEK/20261129_070727 (78 ilan, indirme kapisi PASS).

## Kosular (kaynak: dal docs/standart499/kosu_<no>/DURUM.md, KART_OZET_*.json)
| kosu | kapsam | sonuc |
|---|---|---|
| 46237465800 | pilot CL + 5 | ORTAK PASS; 6/6 cift DUR yok (CL PASS, 5 W03_BEKLIYOR) |
| 46237686353 | 78 cift | ORTAK PASS; PASS 1 (CL), W03_BEKLIYOR 65, DUR 12; kosu "FAIL" (tasarim: BEKLIYOR PASS sayilmaz) |

Drive: OFIS/GALERI_YENI_ALTIN/KART78/46237686353_1/ (ORTAK/ORTAK_W04_FORMAT.jpg; <CIFT>/<CIFT>_W02_SEMBOL.jpg, _W05_SUREC.jpg, CL _W03_KISISEL.jpg; KART_OZET; DURUM.md).

## Kart durumu (78 kosusu)
- W04 ORTAK "Choose Your Format": PASS (onayli C1 ile eski baslik bayt ayni, fark yalniz baslik).
- W05: 78/78 PASS. Canli r5 surumu: P1G 7 (AQUARIUS_AQUARIUS, AQUARIUS_ARIES, AQUARIUS_CANCER, AQUARIUS_CAPRICORN, AQUARIUS_GEMINI,
  ARIES_VIRGO, CANCER_LIBRA), V11 71. V11 ilanlarda yeni kart 01 + 02'yi birlikte degistirir (Merkez 29 Kas madde 3: onayli tam metin).
- W02: 66/78 PASS. 12 DUR = 12 AQUARIUS cifti (asagida).
- W03: CL PASS (onayli kartla bayt ayni). 77 cift W03_BEKLIYOR (D yeni altinli taban bekleniyor; D sonrasi kart78 w03_kosu ile).
- CL capasi: W02, W03, W05 onayli KART_ORNEK/46180625507_1 dosyalariyla BAYT BAYT ayni.

## Gercek veride olcum (yumusak olcu, esik p99.9 <= 25 ve max <= 60; kaynak KART_OZET, 78 kosusu)
| karsilastirma | n | p99.9 | max | beklenen |
|---|---|---|---|---|
| W02 Drive asli ~ canli r2 | 66 | 3 | 6-8 | PASS |
| W03 V11 ~ canli r3 | 78 | 12-15 | 29-42 | PASS |
| W05 eslesen surum ~ canli r5 | 78 | 4 | 7-9 | PASS |
| W05 diger surum ~ canli r5 (bilinen FAIL) | 78 | 183 | 205-206 | FAIL |
| yeni W02 ~ canli r2 (bilinen FAIL) | 66 | 139 | 186 | FAIL |
| yeni W05 ~ canli r5 (bilinen FAIL) | 78 | 147-184 | 192-205 | FAIL |
Yanlis DUR: 0 (66 W02 + 78 W03 + 78 W05 eslesmesi PASS; 12 W02 DUR gercek fark). Esik degismedi.

## DUR: 12 AQUARIUS W02 (gercek fark, Merkez karari gerekli)
Canli r2 Drive V11 aslindan farkli (yumusak p99.9 206 / max 208): canli kartta ustteki iki Kova sembolu KUCUK, V11 aslinda BUYUK
(AQUARIUS_AQUARIUS gozle karsilastirma: canli r2_8943648096 / Drive V11 AQUARIUS_AQUARIUS_W02_SEMBOL.jpg). Baslik, alt yazi, alt not ayni.
Canli gorsel kimligi 8943... P1G W05 kimliklerinden (88...) buyuk: V11 sonrasi yeniden yuklenmis gorunuyor (tarih DOGRULANMADI).
Kucuk sembollu kaynak dosyayi Drive'da bulamadim. Bu kartlar URETILMEDI.
Secenek (karar Merkez / Serdar):
 a) Kucuk sembollu W02'yi ureten kaynak / kosu bilgisi verilir; o kaynakla yeni alt not uretilir (bilinen PASS = canli r2).
 b) CLAUDE.md GALERI kurali yolu: canli r2'den bant duzenlemesi (yalniz alt not bandi; bant disi fark kapisi). Taban CDN kopyasi (Etsy yeniden kodlamasi).

## Risk
- W04 fiyat / format satirlari yalniz CL'de dogrulandi; kart, "Digital, No Names" secenegi acilinca birlikte canliya cikmali.

# D: 6 cift tekrar (kosu 46238375157, taze yedek 20261129_070727) -> DUR (gercek icerik farki, yanlis DUR degil)
| cift | durum | neden (kaynak: DURUM.md, METIN_<CIFT>.json) |
|---|---|---|
| CANCER_LIBRA | PASS | 7 dosya (r03, r06-r11) islendi; IoU onayli CL kosusu araliginda (RAPOR_D.md:15) |
| SAGITTARIUS_SAGITTARIUS, ARIES_CANCER, GEMINI_TAURUS, AQUARIUS_AQUARIUS, PISCES_PISCES | DUR | metin kapisi: W06 / W07 / W08 / W09 posterlerinde isimler EMILY / JAMES, mesaj "It Began With a Kiss in the Rain" (OCR); yeni altin kaynagi _POSTER2000 ve W03 ise cifte ozel isim / mesaj (or. WILLOW / EVAN, "Sweet Little Forever") |
Canli eslesme kapisi: 6 ciftte islenecek dosyalarin hepsi PASS (yumusak p99.9 en cok 15). Yedek kapisi PASS.
Anlami: olculen 6 ciftin 6'sinda (CL dahil) galerinin W06-W09 posterleri ornek EMILY / JAMES (diger 72 cift olculmedi); _POSTER2000 katmanlari bunlara bindirilirse isim ve mesaj da cifte ozel olana DEGISIR
(yalniz altin degil). PLAN.md:122 bu durumda DUR der. CL'de iki kaynak da EMILY / JAMES oldugu icin gorulmedi.

## Karar gerekli (Merkez / Serdar)
A) W06-W09'da isim / mesaj da cifte ozel olana degissin (galeri W03 ile tutarli olur; metin kapisinin galeri tarafi kontrolu W06-W09 icin degisir: kapi tanimi degisikligi, Serdar onayi gerekir).
B) W06-W09 EMILY / JAMES kalsin: her cift icin EMILY / JAMES metinli yeni altin kaynagi gerekir (mevcut degil; uretim isi).
C) 77 ciftte yalniz W03 (+ basligi degisen W10 / W11) islensin, W06-W09 eski altinda kalsin (kod: metin FAIL dosyasi DUR yerine islenmez / KISMI).
W03 kartlari (77) D'nin W03 ciktisini bekliyor: A ya da C ile acilir.
