# Sipariş kuralları

Bağlayıcıdır. Çelişkide `CLAUDE.md` geçerlidir. Eski dosyanın tamamı: `arsiv/CLAUDE_20261225.md`.

## Geçerli yol

- 23 Aralık 2026'dan beri `siparis-yeni`nin tanıdığı ilanların gerçek siparişi yalnız `siparis-yeni.yml` ile üretilir (`config/siparis_yeni.json` `acik: true`, Serdar onayı).
  Adımlar, ürün türleri ve kapsam: `docs/SIPARIS_YENI_ACILIS.md`; hangi ürünün açık olduğu: `config/siparis_yeni.json`.
- `siparis-giris`, `siparis-yardimci` ve `siparis-otomatik` eski tasarımı üretir; gerçek siparişte KULLANILMAZ.
- Tanımadığı ürün (ör. kupa: `kupa-siparis.yml`) kendi iş akışındadır; yolu açık yazılı değilse Serdar'a sorulur.
- `acik` yeniden `false` yapılırsa aşağıdaki "Eski akış" bölümü geçerli olur.

## Her siparişte

- Önce `siparis-kisisel-oku` (salt okuma) koşulur. Eksik ya da belirsiz bilgi uydurulmaz, Serdar'a sorulur.
- Çift anahtarı alfabetiktir (CAPRICORN_SAGITTARIUS). 78 çiftte isim1 = ilk burç (solda), isim2 = ikinci burç (sağda). Aynı burçlu
  çiftte sol isim = isim1. Diğer ürünlerde sıra `docs/SIPARIS_YENI_ACILIS.md`'ye göredir.
- Dispatch onayından önce Serdar'a kısa kontrol gösterilir: Etsy okuması var, ürün anahtarı açık, main CI yeşil, süren sipariş koşusu yok,
  siparişi etkileyen açık iş yok. Biri HAYIR ise dispatch yok.
- Deneme: `siparis-yeni` sipariş no BOŞ bırakılarak koşulur (dolu no gerçek sipariştir). Sipariş koşusu sırasında prova, tanı ya da toplu koşu açılmaz.
- SIPARIS ISI KESINTISIZ: Dispatch onayından sonra tüm kapılar PASS olana kadar iş aralıksız sürer. FAIL'de 6 satır durum yazılır,
  düzeltilir ve yeniden koşulur; bunun için ayrıca onay beklenmez, 2 deneme ve Actions sayısı sınırı yoktur. Kapı gevşetilmez.
- FAIL sonrası GitHub "Re-run" kullanılmaz: kök neden bulunur, denemede doğrulanır, aynı no ile yeni koşu `yeniden_uret` işaretli açılır.
  Kod düzeltilecekse `KOD_TEST.md` okunur; doğrulanmamış kodla koşu yok.
- "Hazır" = teslim dosyaları Drive'da; işin bitmesi değil. Teslimden önce isim-burç eşleşmesi ve mesaj gözle kontrol edilir.
- Teslim, Etsy mesajı, yükleme ve baskıcıya sipariş yalnız Serdar'ın açık onayıyla.
- Müşterinin göreceği dosya adı `AstroLoveArt_` ile başlar.
- Dersler: `docs/SIPARIS_DERSLER.md` (oradaki SIPARIS BASLANGIC KAPISI eski akışa göre yazılmıştır).

## Eski akış (yalnız `acik: false` iken)

- Her test ve siparişten önce `docs/SIPARIS_DERSLER.md` içindeki SIPARIS BASLANGIC KAPISI madde madde işaretlenip Serdar'a gösterilir.
  Bir madde HAYIR ise dispatch yok. Sipariş boyunu etkileyen "Acik isler" maddesi varken test/sipariş başlatılmaz.
- Hangi renk hangi yoldan, hangi kod sürümüyle üretilir: `.github/workflows/siparis-giris.yml` baş açıklaması ve `env` satırları.
  Sürüm numarası bu dosyaya yazılmaz.
- CIFT ANAHTARI ALFABETIK (CAPRICORN_SAGITTARIUS). isim1 = ilk burç (solda), isim2 = ikinci burç (sağda).
- Dispatch: `teslim` (baski | dijital) her zaman verilir; siparis-dijital doğrudan çağrılırsa `renk_ref` =
  `siparis-giris.yml` içindeki etkin ESKI_RENK_REF; siparis-baski-v1 dal başı KULLANILMAZ. Receipt yalnız
  rakam (test: 900000000N, N >= 1). Öteki alanlar aşağıda.
- Sipariş koşusu sırasında prova, tanı ya da toplu koşu AÇILMAZ.
- "Hazır" = teslim dosyaları Drive'da; işin bitmesi değil. Teslimden önce isim-burç eşleşmesi ve mesaj gözle kontrol edilir.
- FAIL olan tek sayfa için tüm sipariş yeniden koşulmaz. Tek sayfaya yama yapılmaz; kök neden bulunur, isim ön testiyle doğrulanır.
- Gerçek sipariş kabulünden önce kaynak-olcum (tüm çift x renk x boy) PASS olmalıdır; kaynak dosya değişince yeniden koşulur.

Asıl kaynak `docs/SIPARIS_DERSLER.md`. Burada yalnız orada bulunmayan ayrıntılar durur.

- Dispatch (siparis-dijital): `Content-Type: application/json`; mesaj girdisi `mesaj_b64` (UTF-8 base64); `wp_pod_kod` v1.
- siparis-baski-v1 dal başı KULLANILMAZ (DB ton eşitleme commit'leri onaylı sürümde yok); etkin ESKI_RENK_REF kullanılır.
- `siparis-giris` `renk_ref`'i kendisi verir. Repo değişkeni tanımlıysa o geçerlidir, yoksa yml'deki varsayılan. siparis-dijital'in kendi
  `renk_ref` varsayılanı (8a8b370) ESKİ olduğu için doğrudan çağrıda kullanılmaz.
- GUNCELLEME: Eski CLAUDE.md'deki sürüm numaraları (ESKI_RENK_REF b8c8c4b, GPT_REF 243c9a4) `siparis-giris.yml`'deki değerlerle
  (55d5cf4, aed20f78) tutmuyordu; MIDNIGHT_BLUE artık siparis-giris'ten üretilmiyor (`siparis-yardimci mod=siparis_v2`). Bu yüzden numaralar
  kural dosyasından çıkarıldı. Temiz dallara geçiş (P0.7) yalnız kupada yapıldı (0196e37a, A3 kıyası PASS); poster A3 kıyası FAIL idi.
- `teslim` girdisi (PR #64) main'dedir ve zorunludur.
- FAIL nedeni Drive `SIPARIS_ISIM/DIJITAL/<receipt>/OZET.json` ve `KAPI_RAPORU_<RENK>.json`'dan okunur. OZET sayfa kaydında `iz`
  (traceback) ve `olcek` (ölçek kapısı ayrıntısı) alanları vardır; iş logları proxy'de kapalıdır.
- Tek iş yeniden koşusu: `isler=` + `onceki_kosu=`.
- İsim ön testi adları: EMILY, SERDAR, MAXI, ANNE ve uzun/aksanlı isimler (ör. MAXIMILIAN, CAGLAYANGUL).
- WP düz renk yalnız CHAMPAGNE_IVORY, JPEG 95. MB sayfaları paralel (5 iş) koşar.
- Kaynak ön testi: kaynak-olcum iş akışı, tüm çiftler x renkler x boylar; sonuç `inceleme/kaynak-olcum` dalı.
- Eski yol hedefi (1 Eki): isim + burç yeri + tagline verilince 15 dk içinde 5 PDF Drive'da.
