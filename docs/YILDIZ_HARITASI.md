# Yildiz haritali cift posteri: uretim modulu (U2, 18 Ara 2026)

Kod `scripts/yildiz/`, veri `data/yildiz/` (atif: `data/yildiz/KAYNAKLAR.md`), yazi tipleri `assets/fonts/`. Siparise baglama
(tara.py / yol_sec, siparis-otomatik.yml) bu surumde YOK (RAPOR_YILDIZ 8. bolum madde 3, ayri is).

## Ortam
- Ayri venv: `python3 -m venv /tmp/vy && /tmp/vy/bin/pip install -r scripts/yildiz/requirements.txt` (Pillow 13.0.0; depo kok
  pillow==11.0.0 galeri / kart icindir). `poster.py` surum kapisi pinlerden farkli kurulumda uretmez (SurumHatasi).
- `python3 scripts/yildiz/efemeris.py` : de421.bsp indirilir, sha256 dogrulanir (a20a7139...). Dogrulanmamis dosya yuklenmez.
- Ortam degiskenleri (sabit yerel yol yok): YILDIZ_SEMBOL (zorunlu, `<CIFT>_ana.png` klasoru; Drive ASTROLOVE/ANA_SEMBOL78_KATMAN_20261008),
  YILDIZ_EFEMERIS, YILDIZ_BSC5, YILDIZ_VERI, YILDIZ_FONT.

## Akis
1. Girdi kapisi `yildiz_girdi.py` (kutu_kontrol / kontrol): TAMAM | BELIRSIZ | HATA. Yalniz TAMAM uretilir. Kurallar dosya basinda
   (tarih 1900-2050, gun / ay belirsizligi, AM/PM'siz saat, yaz saati gecisi, isim satiri <= 24 + Cinzel glif kapisi, iki burc -> alfabetik
   cift, sehir GeoNames'te tek degilse BELIRSIZ).
2. `poster.py --isimler .. --tarih YYYY-MM-DD [--saat HH:MM] --yer .. --cift PISCES_SCORPIO --boy 16x20 --cikti OUT.jpg [--lat --lon --tz]`
   -> once girdi kapisi (yildiz_girdi.kontrol, saat 24 saat HH:MM; TAMAM degilse uretim YOK, cikis 1); sonra OUT.jpg (300 dpi, once
   gecici adla yazilir, yalniz KONTROL PASS'te yerine tasinir; FAIL'de dosya yok) + OUT.json (KONTROL; `hatalar` bos olmali).
   Sehir: once GeoNames gercek adi, yoksa alternatif ad (yer_not); GeoNames kimligiyle birden cok aday BELIRSIZ (ayni saat dilimi + 30 km
   ici tek sayilir: NYC). Turkce buyuk harf: isim parcasinda ı İ ş Ş ğ Ğ varsa, yer TR'deyse. Boylar yalniz Today's Graphics: 8x10, 11x14, 12x18, 16x20, 18x24,
   20x30, 24x36 (+ `kare` kapak). Saat bossa gokyuzu 21:00, posterde saat yazmaz.
3. `duvar.py OUT.jpg ONEK` -> duvar onizlemesi (data/pod/kapak_sahne_v9.png).

## Testler
- `scripts/yildiz/test_yildiz.py` (ag kapali, de421 gerekmez; 23 gercekci kisisellestirme ornegi dahil). CI: hat-o3-test `testler` isi.
- `scripts/yildiz/test_dogruluk.py` (de421 + ybsc5 + astropy; sapma < 0,5 derece). CI: hat-o3-test `yildiz-dogruluk` isi; tek ag istisnasi
  indirme adimidir (efemeris.py, sha256), test adimi agsizdir.
- Onayli pilot (Emma & Liam, 2024-02-14 21:00, New York 40.7128 / -74.0060, PISCES_SCORPIO, 16x20) bu modulle ve requirements.txt
  surumleriyle (Windows, Python 3.12) bayt bayt ayni uretildi: sha256 758389195cb347b7... (sembol Drive'dan; CI'da sembol yok, kosulmaz).
