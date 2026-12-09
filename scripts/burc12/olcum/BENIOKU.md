# burc12 kapi esik olcumleri (PR #104; kaynak_kes.py ESIK satirlarinin dayanagi)

| Dosya | Ne | Nerede kostu |
|---|---|---|
| olc2.py, olc2_sahte.log | 12 burc, gercek POSTER2000 + 7200 yerine 3,6x LANCZOS buyutme ("sahte"); temiz + 5 kusur; 7 kapi olcusu | laptop, 9 Ara (commit 49413f4a oncesi kod; yollar laptop) |
| olc2.py gercek, olc2_gercek.log | gercek 7200 CANCER_LIBRA (Drive sha256 ead52a56...), CANCER + LIBRA | laptop, 9 Ara |
| varyant.py, varyant.log | fazla_leke esik / acma varyantlari (32-64, acma 0/2/3), 12 sahte + 2 gercek | laptop, 9 Ara |
| olc_gercek.py | 12 burc GERCEK 7200 + POSTER2000; temiz + kusurlar (renk %10/25/40 dahil); renk_fark dagilimi | Actions burc12-pr-deneme (log: is ozeti) |

olc2.py / varyant.py laptop yollariyla yazildi; kayit icin degistirilmeden kondu. Gercek 12 burc temiz degerleri: Actions kosusu 48404732417
(burc12-pr-deneme, ozet tablo). Log'larda yalniz sayi var, gorsel yok.
