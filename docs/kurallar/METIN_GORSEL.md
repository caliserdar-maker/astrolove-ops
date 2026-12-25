# Metin, görsel ve galeri kuralları

Bağlayıcıdır. "Ayrıntı" bölümleri 25 Aralık 2026 tarihli eski CLAUDE.md'den aynen taşındı; düzeltmeler "GUNCELLEME" diye yazıldı. Eski metindeki "Mo" yerine Serdar okunur.
Çelişkide `CLAUDE.md` geçerlidir. Eski dosyanın tamamı: `arsiv/CLAUDE_20261225.md`.

## Metin: ayrıntı

- KAGIT (Serdar 23 Eki): baski Hahnemuhle DEGIL. Kagit turu 13 Eki'de kriter olmaktan cikti; canli EN ve materials
  "matte art paper". Hahnemuhle / Photo Rag / 308 g/m2 / giclee / Prodigi / %100 cotton / museum (ISO 9706) ifadeleri
  HICBIR dilde yazilmaz; RU ve diger ceviriler EN ile birebir ayni bilgiyi verir. (25 Eyl Hahnemuhle izni KALDIRILDI.)
- PREMIUM (Serdar 3 Kas A): "premium" ve "long-lasting"/"long lasting" (RU: премиал/премиум, стойк, долговеч) musteriye gorunen hicbir metin/gorselde kullanilmaz; kagit icin yalniz "matte art paper" (15 Eki genel ifade izninin yerine).
  23 Eki "Izinli: premium matte art paper, long-lasting inks" satiri KALDIRILDI (29b72a67; Serdar 3 Kas Soru 3 A): bu ifadeler izinli DEGIL.
- BAGLAM IZINLERI (Serdar 3 Kas, kuru kosu cevaplari 2 ve 5; `etsy_common.METIN_IZIN`): "300 dpi" yalniz poster78 aciklamasinda
  (dijital dosya satiri + SSS, EN + RU) izinli, galeri kartlarinda yasak surer. Serdar 10 Ara (KARARLAR_20261210_52): "300 dpi" dijital 78
  ilanin (data/pod/dijital78_ids.csv) aciklamasinda da KALIR (EN + ceviriler); kapsam yalniz "300 dpi" ve yalniz bu 156 ilanin
  (poster78 + dijital78) description alani; baslik, etiket, alt metin, galeri karti ve baska urun/ifade icin izin yok. "free preview" yd78 aciklama + alt metninde KALIR
  (surec karti); poster78 aciklamasinda yok (Soru 11: "We send a preview ...").
- RU YAZIM KAPISI (Serdar 23 Eki madde 4): her RU ceviri yazimi `etsy_common.ru_yazim_kapisi`'ndan gecer; yasak ifade
  (RU_YASAK) varsa istek gonderilmez. 78 poster ilaninda (data/pod/pod78_ids.csv) RU aciklama yalniz `ru_poster.kur` + kontrol
  PASS + `ru_poster.izin_ver` ile yazilir. ISTISNA (KARARLAR_20261216_14, Serdar 16 Ara: Lena onayi beklenmez): ilan_ceviri.py yazim modu
  RU aciklamayi yalniz Merkez onayli CEVIRI_ru.json'dan (RU_ONAY_KANONIK sha + manifest + PUT oncesi ceviri_kapi) yazar. metin_78, yayilim_78 yaz/metin2 ve pod_ru_tags --apply KAPALI (eski poster metni).
- Yasak: OBA-free, bright white, omur yili (orn. 100-200 years), "12-colour".
  Ingilizce metinde uzun/orta tire yok.
- Tek kaynak (Serdar 3 Kas A): `etsy_common.METIN_KESIN` + `METIN_BAGLAM`; `metin_yasak_kapisi` Etsy._call ve post_file icinde tum istek
  degerlerini (EN + RU) tarar. 3 Kas: UYARI modu (eslesme raporlanir, yazim durmaz); ENGEL moduna gecis canli metinler temizlendikten
  sonra ayri Serdar onayiyla. `scripts/medya_v1/uretim/metin_kurali.py` (medya-v1) EMEKLI, kullanilmaz.

## Görsel ve üretim

- Eşik ve yerleşim kuralları tahminle değil, onaylı dosyalardan ölçülerek türetilir (`docs/WP_LAYOUT_SPEC.md`).
- GALERI (Serdar 23 Eki): 78 poster galerisi `galeri77_cift.sh` / `kart02_duvar_kur.py` ile YENIDEN URETILMEZ (uc sutun,
  Framed ve Hahnemuhle metni; canli kartlar 17 Eki `eski78_gorsel_uret.py` + `kart02_iki_sutun.py` hattindan). Kart degisikligi
  canli galeriden (`eski78_gorsel_indir.py`) bant duzenlemesiyle yapilir; bant disi fark kapisi zorunlu (eski78_gorsel_uret.py
  esigi: kutu disi p99.9 <= 12 ve max <= 45, JPEG yeniden kodlama gurultusu; yeni esik ancak olcumle ve Serdar onayiyla).
  GUNCELLEME: "canli kartlar 17 Eki ... hattindan" bilgisi eski. 156 çift ilanın (78 poster + 78 dijital) galerisi 20-21 Aralık 2026'da
  "Kilitli v7" düzeniyle yenilendi (KARARLAR_20261220_153 - _155). Eski betiklerle yeniden üretme yasağı ve bant kapısı sürer.
- PILLOW (Serdar 24 Eki, duzeltme): yerel test ve uretim, test edilen is akisinin kurdugu Pillow surumuyle kosar (is akislari
  farkli surum kurar: 11.0.0, 12.3.0, 11.3.0, surumsuz; is akisi surumleri bu kurala dayanilarak DEGISTIRILMEZ). 12.x glif
  yerlesimini degistirir (pilot kart 04 farki 87 > esik 45). Galeri/kart betikleri (kart_nokta_marka / eski78_gorsel_uret /
  kart02_iki_sutun; is akislari 11.0.0) baska surumde DUR verir. Ornek venv: `python3 -m venv v && v/bin/pip install pillow==<surum>`.
  Onayli bir seti bayt bayt yeniden uretmek icin onayli setin ortami kullanilir; 8 Kas ornament galeri seti iki ortam istedi: sahne Pillow 12.3 / numpy 2.5.3, yazi Pillow 11.0.0 / numpy 2.1.3 (Merkez dersi, oturum kaydi 506114dc T238/T242).

## Tasarım denemesi

- TASARIM DENEMESİ İSTİSNASI (Serdar 11 Kas 2026 "OK" ve "a"): görev metninde "tasarım denemesi" diye yazılı deneme koşusunda (yerleşim, renk, doku, büyüklük kararı için) Code oturumu sonuç raporundan önceki bağımsız inceleme ajanını çalıştırmaz; deneme görselleri incelemesiz verilir. Görev metninde bu yazı yoksa istisna uygulanmaz. OTOMASYON_KARAR_LISTESI_20261111 kapsamındaki üründe tasarım kilidinden sonra üretilen görsel deneme sayılmaz. Deneme raporundaki rakam, durum, kanıt iddiası ve denemeden çıkan karar önerisi (kapı, eşik) Genel Merkez'de doğrulanır ve incelenir. İnceleme şu işlerde aynen sürer: Etsy'ye yazan iş, toplu üretim, son ürün dosyası. Her üründe toplu üretimden önceki son örnek, ürün ayarıyla ve son üretim yolundan çıkar ve incelenir; istisna ona uygulanmaz. İstisna yalnız bu bağımsız incelemeyi kaldırır.
