# sosyal-token-yenile: acilma plani (9-10 Ara 2026; ACILMADI)

Durum (kaynak: depo, 9 Ara): `sosyal-token-yenile.yml` zamanli kosusu (her pazartesi 04:23 UTC) yalniz repo degiskeni
`SOSYAL_YAYIN_ACIK=true` ise calisiyordu; bu degisken yayini da actigi icin token yenileme fiilen KAPALI.
Bitis (Merkez gorevi, 9 Ara): Instagram ve Threads uzun omurlu token'lari **22 Oca 2027**'de biter.
Kural (resmi Meta belgeleri): IG `refresh_access_token` (grant_type=ig_refresh_token) ve Threads `refresh_access_token`
(grant_type=th_refresh_token) yalniz suresi DOLMAMIS ve en az 24 saatlik token'i yeniler; yeni token 60 gun gecerli.
Sure dolarsa yenileme yok: izin ekrani yeniden (izin.py link + cevir, Serdar giris yapar).

## Bu PR'daki hazirlik (davranis degismez)
- Is akisi `if`: `SOSYAL_YAYIN_ACIK == 'true' || SOSYAL_TOKEN_YENILE == 'true'`. Ikinci degisken yayini ACMAZ.
- Platformlar: repo degiskeni `SOSYAL_TOKEN_PLATFORMLAR` (or. `instagram threads`); bossa eskisi gibi acik yayin platformlari.
- Degiskenler tanimsiz oldugu surece hicbir sey degismez (test: `senaryo_token_ortam`, `senaryo_yml78`).

## Acilma sirasi (Merkez yurutur; Serdar onayi ile)
1. PR main'e alinir (Merkez).
2. Elle tek kosu: `sosyal-token-yenile` workflow_dispatch, `platformlar = instagram threads`.
   Bitti tanimi: log `instagram: PASS (bitis 2027-02-..)` ve `threads: PASS (...)`; Drive `ASTROLOVE/TEMP/SOSYAL_INSTAGRAM_TOKEN.json`
   ve `SOSYAL_THREADS_TOKEN.json` icinde `bitis` ~60 gun ileri, `yenileme` bugun. FAIL ise DUR, izin ekrani gerekir mi bakilir.
3. Repo degiskenleri: `SOSYAL_TOKEN_YENILE=true`, `SOSYAL_TOKEN_PLATFORMLAR=instagram threads`.
   (Facebook Sayfa token'i ve YouTube refresh token'i yenilenmez; yalniz dogrulanir. Eklemek icin listeye `facebook youtube`.)
4. Sonraki pazartesi zamanli kosu okunur: PASS + Drive'da `bitis` ileri kaydi.
5. Son tarih: en gec **12 Oca 2027** (bitise 10 gun; is akisinin uyari esigi `UYARI_GUN=10`). Bu tarihten sonra acilirsa
   ilk kosu bitise yakin uyarisi verir ama yine yeniler; 22 Oca'dan sonra yenileme mumkun degil.

## Risk
- Haftalik kosu 60 gunluk omrun icinde 8 kez yeniler; tek kacan hafta sorun degil. Uyari dosyasi: Drive `OFIS/SOSYAL_HATA_<tarih>.md`.
- Token ve kod loga yazilmaz (`sir_koru.py`, `ortak.gizle`).
