# data/sosyal/metin: 78 cift gonderi metinleri (TASLAK)

ChatGPT arastirmasiyla karsilastirildiktan sonra kesinlesecek. Yayin yok.

| Dosya | Sutunlar |
|---|---|
| IG_KARUSEL_78.csv | cift_anahtari, burc_sol, burc_sag, caption, referans_hashtag, alt_metin_1..4 |
| IG_REEL_78.csv | cift_anahtari, caption, referans_hashtag |
| TIKTOK_78.csv | cift_anahtari, caption (tek paragraf, B sablonu: profilde tiklanabilir link yok), referans_hashtag, kapak_yazisi |
| YOUTUBE_SHORTS_78.csv | cift_anahtari, baslik, aciklama (3 hashtag sonda), etiketler, kategori, made_for_kids, sentetik_icerik |
| THREADS_78.csv | cift_anahtari, metin, konu_etiketi, alt_metin_1..4 |
| FACEBOOK_78.csv | cift_anahtari, gonderi_metni (3 gorsel: slayt 2, 3, 4), reel_caption, referans_hashtag, alt_metin_2..4 |

- Hashtag'ler yalniz caption / gonderi_metni / reel_caption icinde (metnin sonunda).
- **referans_hashtag sutunu Metricool'a gonderilmez.** Yalniz denetim ve okuma icin; caption'a ayrica eklenirse hashtag'ler iki kez yazilir.
- Sablonlar: `data/sosyal/arastirma/raporlar/INSTAGRAM_CLAUDE.md`, `TIKTOK_CLAUDE.md`, `FACEBOOK_CLAUDE.md` (AYNEN). Cift adi alfabetik (Gemini & Leo, Pisces & Scorpio).
- Alt metinler: ornek isim yazilmaz ("the couple's two names"); gorsel tarifi `sosyal/ig_v6/onayli/` ve `sosyal/pin_v6/onayli/` dosyalarina gore.
- Uret ve denetle: `python3 data/sosyal/metin/metin_78_uret.py` (PASS/FAIL; 78 satir, uzun/orta tire ve "+" yok, yasak ifade ve ornek isim yok, hashtag <= 5, caption <= 2200, iki burc dogru ve alfabetik).

- YouTube ve Threads: `python3 data/sosyal/metin/metin_yt_threads_uret.py` (raporlar: YOUTUBE_SHORTS_CLAUDE.md, THREADS_CLAUDE.md).

## SOSYAL_METIN_78.csv (ONAYLI set, Merkez 16 Ara 2026; plan78 --duzen 78 bunu kullanir)

- Kaynak: Drive OFIS/SOSYAL_YAYIN_20261216/SOSYAL_METIN_SETI_78_20261216.csv (sha256 265d3452...1c9c). `scripts/sosyal/yayin/metin_seti.py`
  bu dosyadan Drive setini bayt bayt yeniden uretir (`--muzik hepsi`; test_yayin senaryo_metin_seti78 sha256 ile denetler).
- Muzik satiri ("Music: ElevenLabs (Eleven Music)") dosyada SAKLANMAZ; config/sosyal_icerik.json `muzik_atif` (hepsi | youtube | yok) ile
  yalniz video metinlerine eklenir. Threads metni linksiz saklanir (link poster78 ilanindan). AI cumlesi hicbir metinde yok (K3).
- Sutunlar: cift_anahtari, instagram_karusel, instagram_reel, facebook_foto, facebook_reel, threads_metin, threads_konu, tiktok_video,
  tiktok_foto, youtube_baslik, youtube_aciklama, youtube_etiket, pinterest_baslik, pinterest_aciklama, pinterest_video_aciklama, pinterest_pano.
- Degisiklik yalniz yeni onayli setle (PR + inceleme); elle duzeltme plan78 kapi78_set ile Drive setinden ayrilir.
