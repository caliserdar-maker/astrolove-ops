# #108 amp_beklenen olcumleri (kalici kayit, #108 takip madde 6)

#108 5. tur incelemesinde dayanak olarak verilen olcumlerin betikleri ve ham sonuclari. Testlerin parcasi degildir; CI kosmaz.

## Dosyalar

| Dosya | Ne olcer | Ozet |
|---|---|---|
| `olc_pay125.py` / `olc_pay125.json` | DUSUK_PAY 0.25 -> 0.125: 8 gercek kesit x (temiz, q100 4:4:4 yeniden kodlama) x pay (0.25, 0.125) = 32 satir | pay 0.125'te **yanlis FAIL 0 / 16** (temiz 0/8, q100 0/8); en kucuk pay kati temiz 6.0, q100 **4.5** (kosul >= 3) |
| `olc_q_duyarlik.py` / `olc_q_duyarlik.json` | Ayni 8 kesit, q95 ve q90 yeniden kodlama, pay 0.125 | 16 / 16 FAIL: kapi q100 disi kodlamada fail-closed (amp_beklenen docstring (6) KODLAMA BAGIMLILIGI) |
| `kacak5.py` / `kacak5.json` | Motor d05dccb0 (pay 0.125) ile kacak olcumu: 11 kesit (3 test + 8 gercek) x 25 kusur = 275 satir; eski kapi (eski siluet + leke + dE00) ile son kapi yan yana | eski FAIL / son PASS 4 satir (hepsi DBPW_uzun_PURE_WHITE_1, eski kapinin temiz sayfada yanlis siluet FAIL'i ve b+ 0.5-1.0); kor bant asagida |
| `yan_yana.py` | `kacak5.py`'nin kullandigi ortak yardimcilar (f blogu, beklenen, geometri) | - |

## Bilinen kor bant (#108 takip madde 4)

`kacak5.json`, KACAK satirlari:

- Daire silinme (altta once gorunur), & en kalin noktasinda: **kisa kesitlerde (PW, DBPW_kisa x3, MB_kisa) 25 px'e kadar kacar, 30 px ve ustu FAIL**. Uzun kesitlerde 20 px dahil FAIL. Eski kapi 80 px'e kadar kaciriyordu.
- Koyu leke (x0.6): son kapida 20 px dahil her kesitte FAIL. Eski kapi 50-60 px'e kadar kaciriyordu.

25 px alti silinme kisa kesitte (& kalinligi kucuk, sinir4 = 0.125 kal^2 kucuk) kume siniri altinda kalir; bu kapinin tasarim siniridir, gevsetme degildir.

## Yeniden kosmak

Girdi kesitleri (`gercek/AMP_*.npz`: sahte isimle uretilmis 8 sayfa kesiti; `son`, `once`, `A8`, `G8`, `xy`, `kose`, `dk`) depoda degildir.
`CALISMA` dizininde `gercek/` ve `ab98/amp_beklenen.py` (motor 98383b69; olc_* betikleri `AB.DUSUK_PAY`'i degistirir) bulunmalidir.

```
MOTOR=<motor dali calisma kopyasi, d05dccb0 / aed20f78> CALISMA=<gercek/ ve ab98/ iceren dizin> python kacak5.py
cd <CALISMA> && python <bu dizin>/olc_pay125.py && python <bu dizin>/olc_q_duyarlik.py
```

Motor commit'leri etiketlidir: `motor-gpt-d05dccb0`, `motor-gpt-aed20f78` (#108 takip madde 5).
