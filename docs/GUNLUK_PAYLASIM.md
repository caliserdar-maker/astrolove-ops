# Günlük paylaşım sistemi (6 platform)
Serdar 31 Ara 2026: "hepsi bugün başlayacak, hergün bir paylaşım istiyorum" ve "tüm ürünlerimizi kapsayacak".

| Adım | Ne ile | Kim |
|---|---|---|
| 1. Üretim | proje klasörü `sosyal-medya/gunluk/uretici/` (`dikey.py`, `soru12.py`; kare ürün filminden dikey film, soru kartı) | konu |
| 2. Dosya | Drive `SOSYAL_GUNLUK/`, 6,5 MB'lık parçalar (`.p0`, `.p1`) | konu |
| 3. Plan | `data/sosyal/gunluk/PLAN.json`; yeni ilan yayına girince `ILANLAR.json`; içindeki `kiyas` listesindeki 78 poster 3 Şubat 2027 gününe kadar tek tek tanıtılmaz | konu, main kaydı |
| 4. Kod kontrolü | `gunluk.py denetle` (testte), iş akışında `kuru` (dosya, hesap, pano) | kod |
| 5. İnceleme | Fable 5.2 orta, haftalık paket başına bir kez | ayrı ajan |
| 6. Onay | görseller tek mesajda Serdar'a; "evet" sonrası iş akışı `onayla` + Serdar'ın GitHub onayı | Serdar |
| 7. Paylaşım | `zamanli`; yalnız onay defterindeki satır. TikTok ve Pinterest en erken 1 gün önce, saatiyle Buffer sırasına girer; sıraya giren satır artık plan değişikliğinden etkilenmez | iş akışı |
| 8. Geri okuma | link ve metin platformdan okunur; hata: koşu FAIL + Drive `ASTROLOVE/SOSYAL/GUNLUK_HATA_<gün>.md` | iş akışı |
| 9. Ölçüm | `olc`, haftada bir; Drive `ASTROLOVE/SOSYAL/OLCUM/GUNLUK_OLCUM_<gün>.csv` | konu |

- Zamanlı paylaşım `AYAR.json` `zamanli_paylasim: true` olmadan çalışmaz. Yalnız Serdar açık "evet" deyince açılır; durdurmak için `false`.
- Onaydan sonra satırın herhangi bir alanı değişirse onay düşer, yeniden onaylanır.
- Defterler Drive `ASTROLOVE/SOSYAL/`: `GUNLUK_ONAY.json`, `GUNLUK_KAYIT.json`, `GUNLUK_DENEME.json`. Kayıtta `niyet` kalan satır belirsizdir: hesaba gözle bakılmadan silinmez.
- Aynı üründen aynı platformda art arda iki paylaşım, aynı metin ya da aynı dosyanın tekrarı kapıdan geçmez.
- Müzik: yalnız onaylı Haydn kaydı; ad satırı zorunlu (kapı denetler). `olc` TikTok ve Pinterest için yalnız yayın sonucunu ve linki okur; izlenme sayıları Buffer panelindedir.
- Yorumlar: `olc` Facebook, Instagram, Threads ve YouTube yorumlarını yalnız OKUR, yanıt yazmaz; metin Drive `GUNLUK_YORUM_<gün>.csv`, koşu günlüğünde yalnız sayı, yorumcunun adı hiçbir yerde. Okuma izinleri henüz verilmedi (Facebook `pages_read_user_content`, Instagram `instagram_business_manage_comments`, Threads `threads_read_replies`, YouTube `youtube.force-ssl`); verilene kadar satır "OKUNAMADI" olur, ölçüm sürer. Yorum sayısı zaten ölçümde görünür.
- Güne özel söz ("tonight", "midnight") geçen satırda `son` zorunludur: o saatten sonra paylaşılmaz.
- Tetikleme: `nabiz.sh` zinciri (repo değişkeni `SOSYAL_YAYIN_ACIK` = true iken sürer). Eski 78'lik takvim ayrı kilitlidir: `sosyal-yayin.yml` içinde `SOSYAL_YAYIN_ACIK: "false"`.
