# #108 amp_beklenen olcumleri (kalici kayit, #108 takip madde 6)

#108 5. tur incelemesinde dayanak olarak verilen olcumlerin betikleri ve ham sonuclari. Testlerin parcasi degildir; CI kosmaz.

## Dosyalar

| Dosya | Ne olcer | Ozet |
|---|---|---|
| `olc_pay125.py` / `olc_pay125.json` | DUSUK_PAY 0.25 -> 0.125: 8 gercek kesit x (temiz, q100 4:4:4 yeniden kodlama) x pay (0.25, 0.125) = 32 satir | pay 0.125'te **yanlis FAIL 0 / 16** (temiz 0/8, q100 0/8); en kucuk pay kati temiz 6.0, q100 **4.5** (kosul >= 3) |
| `olc_q_duyarlik.py` / `olc_q_duyarlik.json` | Ayni 8 kesit, q95 ve q90 yeniden kodlama, pay 0.125 | 16 / 16 FAIL: kapi q100 disi kodlamada fail-closed (amp_beklenen docstring (6) KODLAMA BAGIMLILIGI) |
| `kacak5.py` / `kacak5.json` | Motor d05dccb0 (pay 0.125) ile kacak olcumu: 11 kesit (3 test + 8 gercek) x 25 kusur = 275 satir; eski kapi (eski siluet + leke + dE00) ile son kapi yan yana | eski FAIL / son PASS 4 satir (hepsi DBPW_uzun_PURE_WHITE_1, eski kapinin temiz sayfada yanlis siluet FAIL'i ve b+ 0.5-1.0); kor bant asagida |
| `cizgi6.py` / `cizgi6.json` | 1 px cizgi silinmesi kor bandi: 11 kesit x yatay / dikey x 3-60 px = 242 satir (#120 incelemesi DUSUK-b) | kisa: yatay tam kesit (36 piksel) kacar, dikey 40 kacar / 50 FAIL; uzun: 12 kacar / 16 FAIL |
| `yan_yana.py` | `kacak5.py` ve `cizgi6.py`'nin kullandigi ortak yardimcilar (f blogu, beklenen, geometri) | - |

## Bilinen kor bant (#108 takip madde 4; #120 incelemesi DUSUK-a / b)

Birim: asagidaki daire "px" degerleri **daire ALANI** (`kacak5.py`: `(Y - py)^2 + (X - px)^2 <= alan / pi`), cap degil. Motor aed20f78
docstring'indeki "~25 px" de alandir (motor metni bir sonraki motor degisikliginde duzeltilecek; bu dosya gecerli tanimdir).

- **Daire silinme** (altta once), & en kalin noktasinda (`kacak5.json`): kisa kesitlerde (PW, DBPW_kisa x3, MB_kisa) **alan 25'e kadar kacar**
  (ayrik piksel olarak 21 piksel), alan 30 ve ustu FAIL. Uzun kesitlerde alan 20 dahil FAIL (en kucuk denenen); #120 incelemesi uzun kesitte
  **9 piksellik** daire silinmesinin kactigini olctu. Eski kapi alan 80'e kadar kaciriyordu.
- **Koyu leke** (x0.6): son kapida alan 20 dahil her kesitte FAIL. Eski kapi alan 50-60'a kadar kaciriyordu.
- **Ayrik kucuk silinmeler** (#120 incelemesi olcumu): kisa kesitte **11 adet 9 piksellik** ayrik silinme PASS, 12 adet FAIL; uzun kesitte 7 adet PASS,
  8 adet FAIL (her biri tek basina kume sinirinin altinda; yakalayan yaygin orani).
- **1 px genislikte cizgi silinmesi** (altta once), & en kalin noktasindan (`cizgi6.py` / `cizgi6.json`, 11 kesit, motor aed20f78, son kapi):
  - kisa kesitler (5): **yatay cizgi &'in tum kalinligini (36 piksel) kessede PASS** (kacar); dikey 40 piksel PASS, 50 piksel ve ustu FAIL.
  - uzun kesitler (6): yatay ve dikey 12 piksele kadar PASS, 16 piksel ve ustu FAIL.
  - Olculen: silinen 1 px cizginin piksellerinin yalniz %36'si (13 / 36) tek D > 4 kumesine girer (kisa kesit yatay: kume4 13 < sinir4 18).
  - Bagimsizlik: 11 kesitin sonuclari 7 bagimsiz sonuc verir (4 cift satir satir ayni: BEK_PW_kisa = DBPW_kisa_PURE_WHITE_1, BEK_DB_uzun =
    DBPW_uzun_DEEP_BLACK_1, BEK_MB_halka_uzun = MB_uzun_MIDNIGHT_BLUE_1, DBPW_uzun_MIDNIGHT_BLUE_1 = DBPW_uzun_PURE_WHITE_1); PASS / FAIL deseni
    yalniz 2 (kisa 5 kesit ayni, uzun 6 kesit ayni).

Bu bantlar kapinin bugunku tasarim siniridir (sinir4 = 0.125 kal^2, kisa kesitte 18); gevsetme degildir. Kapatmak bir sikilastirmadir:
once tipik ve en kotu veriyle olculur, onayli plan tanimini degistirirse Serdar'a sorulur (depo CLAUDE.md KALITE KURALLARI 4).

## Yeniden kosmak

Girdi eksikse (kesit sayisi 11 / 8 degil) betikler FAIL ile durur ve sonuc json'unu YAZMAZ (#120 incelemesi DUSUK-c).
Girdi kesitleri (`gercek/AMP_*.npz`: sahte isimle uretilmis 8 sayfa kesiti; `son`, `once`, `A8`, `G8`, `xy`, `kose`, `dk`) depoda degildir.
`CALISMA` dizininde `gercek/` ve `ab98/amp_beklenen.py` (motor 98383b69; olc_* betikleri `AB.DUSUK_PAY`'i degistirir) bulunmalidir.

```
MOTOR=<motor dali calisma kopyasi, d05dccb0 / aed20f78> CALISMA=<gercek/ ve ab98/ iceren dizin> python kacak5.py
MOTOR=<motor dali calisma kopyasi, aed20f78> CALISMA=<gercek/ iceren dizin> python cizgi6.py
cd <CALISMA> && python <bu dizin>/olc_pay125.py && python <bu dizin>/olc_q_duyarlik.py
```

Motor commit'leri etiketlidir: `motor-gpt-d05dccb0`, `motor-gpt-aed20f78` (#108 takip madde 5).
