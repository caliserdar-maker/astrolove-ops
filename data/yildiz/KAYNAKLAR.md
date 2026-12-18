# Yildiz haritasi veri kaynaklari ve atif (18 Ara 2026, U2)

Indirme tarihi, URL, bayt ve sha256: `KAYNAKLAR.json` (ayni klasor). Lisans metinleri: `lisans/`.

| Dosya | Kaynak | Lisans | Depoda |
|---|---|---|---|
| stars.6.json, constellations.lines.json | d3-celestial, (c) 2015 Olaf Frohn (github.com/ofrohn/d3-celestial); ust kaynak XHIP (VizieR V/137D), cizgiler IAU | BSD 3-Clause (`lisans/d3-celestial_LICENSE.txt`) | evet |
| cities15000.zip, admin1CodesASCII.txt, countryInfo.txt | GeoNames (geonames.org) | CC BY 4.0 (`lisans/geonames_readme.txt`) | evet |
| de421.bsp | NASA JPL (ssd.jpl.nasa.gov) | ABD kamu kurumu verisi | HAYIR: `scripts/yildiz/efemeris.py` indirir, sha256 dogrular |
| ybsc5.gz | Yale Bright Star Catalog 5 | belirsiz; URUNDE KULLANILMAZ, yalniz test_dogruluk capraz kontrolu | HAYIR (efemeris.py --bsc5) |
| skyfield (kutuphane) | Brandon Rhodes | MIT (`lisans/skyfield_LICENSE.txt`) | pip |
| starnames.json | d3-celestial | BSD-3; kullanilmiyor | hayir |

Hipparcos (ESA) dosyasi DOGRUDAN kullanilmadi; yildiz verisi d3-celestial uzerinden XHIP'tir (Hipparcos turevi; ESA katalogu CC BY-NC).
Risk degerlendirmesi: RAPOR_YILDIZ 1. bolum (olgu verisi, BSD ile serbest birakilmis turev; "dusuk risk", sifir degil).

Yazi tipleri (`assets/fonts`): Cinzel.ttf (sha256 f4d83d34...), EBGaramond-Italic.ttf (bba2c449...), Montserrat[wght].ttf; SIL OFL 1.1
(`assets/fonts/*_OFL.txt`).

Atif: "Star data: d3-celestial (c) 2015 Olaf Frohn, BSD-3-Clause. Place data: GeoNames (geonames.org), CC BY 4.0. Ephemeris: NASA JPL DE421."
Posterde yalniz koordinat (olgu) yazilir; atif bu belgede. Kullanilmayan secenekler ve gerekce (Hipparcos CC BY-NC, HYG / Stellarium
CC BY-SA): RAPOR_YILDIZ 1. bolum (Drive U2).
