# U2 ilan yazici (yeni urun pilot ilanlari)

Kod: `scripts/etsy/u2_ilan_yazici.py`. Is akisi: `.github/workflows/u2-ilan-yazici.yml` (yalniz elle dispatch). Test:
`python -m pytest scripts/etsy/test_u2_ilan_yazici.py` (ag kapali, sahte Etsy).

**Yayin modu YALNIZ Serdar'in acik onayiyla calisir.** Serdar 18 Ara: hicbir yeni ilan yayinlanmayacak; ilanlar en cok Etsy'de
DRAFT kalir. Yayin kilidi (hepsi token / Etsy isteginden ONCE; is akisi girdi kapisi + betik):

1. `serdar_onay_kaydi` bicimi `KARARLAR_<YYYYMMDD>_<no>` (`^KARARLAR_20[0-9]{6}_[0-9]{1,4}$`; is akisi ve betik ayni). Tarih gecerli
   takvim tarihi ve Europe/Istanbul'a gore BUGUN ya da DUN olmali (betik denetler; eski / gelecek / 20999999 gibi tarih DUR).
2. `kararlar_dosyasi` YALNIZ `AstroLove_Kayit/AstroLove_KARARLAR_<ayni tarih>_<...>` (Drive kokune gore; depoda klasor yolu / id'si yok,
   sabit onek). Baska klasor (SPEC klasoru dahil), alt klasor, `..` DUR. Is akisi dosyayi kilitten ONCE indirir
   (`rclone copyto ... --drive-export-formats txt`; Google Doc ise yol `.txt` ile biter); klasor Drive kokunde degilse indirme FAIL, yayin yok.
   Indirilen dosya SPEC klasoru icindeyse DUR.
3. KARARLAR dosyasinda AYNI SATIRDA kayit kimligi ve onay olmali, ornek:
   `KARARLAR_20261219_7 Serdar: <ilan> yayinlansin. SERDAR_ONAY yayin:<listing_id>` (Turkce `yayın:` de kabul).
   Kimlik (`KARARLAR_<tarih>_<no>`) ve `SERDAR_ONAY yayin:<listing_id>` sozcuk sinirli; listing_id'den sonra bosluk ya da satir sonu.
   Ayni satirda olumsuzluk / erteleme sozcugu varsa DUR: red, redd(etti), degil / değil, yapilmayacak / yapılmayacak, sorulacak, bekle(niyor),
   iptal / İPTAL, not, no, cancel, reject. Dosya yok / bos / okunamaz ya da satir yoksa DUR.
4. `onay = yayin:<listing_id>` ve SPEC klasorundeki `ILAN_IZI.json` ayni ilan (asagida).
5. Yayin ayri job'dur (`yayin`) ve `environment: serdar-yayin` tasir. Job'un ILK adimi (checkout'tan hemen sonra; kurulum, KARARLAR
   indirme, kilit ve token'dan ONCE) `GET /repos/{owner}/{repo}/environments/serdar-yayin` okur (once GITHUB_TOKEN `actions: read` ile
   `gh api`, olmazsa public depo icin kimliksiz `curl`) ve `scripts/etsy/u2_env_koruma.py` ile denetler: `required_reviewers` kurali
   ve onaylayicilarda depo sahibi (kullanici) yoksa, yanit okunamazsa ya da bozuksa FAIL (guvenli taraf). Belge: "Get an environment"
   ucunu depoyu okuyabilen herkes kullanabilir; ince ayarli izinde "Actions" (read).

**GitHub ayari (bu depo degistirmez; Serdar / Merkez yapar; sabah Serdar'a sunulacak):** Settings > Environments > `serdar-yayin`:
- Required reviewers = Serdar (caliserdar-maker);
- Deployment branches and tags = yalniz `main` (Selected branches);
- "Allow administrators to bypass configured protection rules" KAPALI.
Bu ayar yapilana kadar yayin job'u 5. maddedeki adimda FAIL verir (yayin yok). Adim yalniz required reviewers'i dogrular; dal
kisiti ve admin bypass kapali ayari bu yanitla olculmez, elle ayarlanir.

## Modlar

| Mod | Etsy'ye yazar mi | Ne yapar |
|---|---|---|
| `kuru` | Hayir (yalniz GET) | SPEC kapilari + magaza dogrulamasi (taksonomi nitelikleri, kargo profili, hazirlik tanimi, iade, bolum, ayni baslik) + yazilacak her istegin plani `DURUM.json` / `RAPOR.md`. `listing_id` verilirse o ilan salt okunur ve SPEC ile karsilastirilir. |
| `taslak` | Evet, yalniz TASLAK | createDraftListing, envanter, gorseller (kapak ilk), video, dijital dosyalar, kisisellestirme, nitelikler; her asamadan sonra state okunur; sonunda tam geri okuma = SPEC (FAIL = DUR). `listing_id` ile yarim taslaga devam. |
| `yayin` | Evet, yalniz `state=active` | Ayri job (`environment: serdar-yayin`). environment korumasi + KARARLAR kaydi (bugun / dun) + ayni satirda `SERDAR_ONAY yayin:<listing_id>` + `onay = yayin:<listing_id>` + ILAN_IZI sart. Once taslak geri okumasi SPEC ile birebir, sonra tek PATCH `{"state": "active"}`, iki ardisik okuma active. |

Taslak modunda **updateListing hic gonderilmez** (CLAUDE.md 7 Eyl: updateListing taslagi yayina alir). Kapi
`taslak_govde_kapi`: PATCH / PUT `/shops/x/listings/<id>`, renew / activate / publish yolu ve govdede `state` ya da `*renew*`
alani -> istek gitmeden DUR. Tek istisna ACIL GERI ALMA (camstd_taslak.Kilitli emsali): bir yazimdan sonra state `active`
okunursa kosu basina TEK `PATCH {"state": "inactive"}` (5xx'te yeniden gonderilmez), geri okuma, `::error::` ve DUR (cikis 2);
PATCH basarisizsa ilan Etsy panelinden elle inactive / draft yapilir. Taslak modunda baska hicbir PATCH yok.

## Dispatch (merge'den sonra; workflow_dispatch yalniz main'deki is akisi icin calisir)

```
gh workflow run u2-ilan-yazici.yml -f mod=kuru   -f spec=OFIS/U2_PILOT_20261218/<urun>/SPEC.json
gh workflow run u2-ilan-yazici.yml -f mod=taslak -f onay=taslak -f spec=OFIS/U2_PILOT_20261218/<urun>/SPEC.json
gh workflow run u2-ilan-yazici.yml -f mod=kuru   -f listing_id=<lid> -f spec=...        # yayin oncesi salt okuma karsilastirmasi
gh workflow run u2-ilan-yazici.yml -f mod=yayin  -f listing_id=<lid> -f onay=yayin:<lid> -f serdar_onay_kaydi=KARARLAR_<YYYYMMDD>_<no> \
  -f kararlar_dosyasi=AstroLove_Kayit/AstroLove_KARARLAR_<YYYYMMDD>_<n>.md -f spec=...
```

Her SPEC kendi alt klasorunde durur (klasorun TAMAMI iner). `spec` yolu `ASTROLOVE/<a>/<b>/.../X.json` ya da `OFIS/<a>/<b>/.../X.json`
(en az iki alt klasor; `TEMP` iceren, `.` / `..` iceren, satir sonu iceren yol girdi kapisinda reddedilir; kapi bash `[[ =~ ]]`, grep yok).
SPEC'in klasoru (SPEC.json + gorsel / video / dosyalar) ve yayinda KARARLAR dosyasi kilitten ONCE iner; ardindan kilitten ONCE
`--onay-kontrol` (onay + KARARLAR + SPEC + iz kapilari, token / istek yok); token kilitten SONRA (`kilit_bekle.py`). Job suresi 210 dk
(kilit bekleme en cok 120 + girdi 15 + betik 60 + geri yazim; betik adimi kilitten sonra baslar, 60 dk). Cikti: Drive
`ASTROLOVE/TEMP/U2_ILAN_<run_id>/` (`DURUM.json`, `RAPOR.md`; sir taramasindan gecer). Taslak / yayin kosusu `ILAN_IZI.json`'u
(listing_id) SPEC klasorune de yazar: sonraki taslak, izde ilan (ya da BELIRSIZ) varken yeni ilan acmaz; `listing_id` izdekiyle ayni
olmali; yayin izi ZORUNLU ister.

## SPEC (sema `u2-ilan-v1`; dosya yollari SPEC klasorune gore)

```json
{
  "sema": "u2-ilan-v1",
  "sku": "U2-G1-PS",
  "tur": "digital",
  "made_to_order": false,
  "baslik": "Pisces and Scorpio Open When Letters, Printable Couple Gift",
  "aciklama": "... <ARTWORK NOTE cumlesi birebir> ...",
  "artwork_notu": "dijital",
  "etiketler": ["13 etiket, her biri en cok 20 karakter"],
  "malzemeler": [],
  "fiyat": 7.9,
  "adet": 999,
  "taxonomy_id": 2078,
  "who_made": "i_did", "when_made": "2020_2026", "is_supply": false,
  "nitelikler": [{"ad": "Occasion", "degerler": ["Anniversary"]}, {"ad": "Holiday", "degerler": ["Valentine's Day"]}],
  "gorseller": [{"dosya": "img/01.jpg", "alt": "...", "sha256": "<64 hex; taslak / yayinda ZORUNLU>"}],
  "video": {"dosya": "video.mp4", "ad": "AstroLoveArt_x.mp4", "sha256": "<64 hex>"},
  "dosyalar": [{"dosya": "files/x.pdf", "ad": "AstroLoveArt_x.pdf", "sha256": "<64 hex>"}],
  "kisisellestirme": {"soru": "Personalization", "talimat": "en cok 120 karakter", "zorunlu": false, "en_cok_karakter": 40},
  "bolum_id": null
}
```

Fiziksel (`"tur": "physical"`) ek alanlar: `kargo_profili_id`, `iade_politikasi_id`, `islem_suresi: {"min": 3, "max": 5}` (magazadaki
made_to_order hazirlik tanimindan cozulur; tanim yoksa DUR, bu betik tanim olusturmaz), `varyasyonlar` (en cok 3 tur; fiyat yalniz
`Size` turunde: `{"ad": "Size", "fiyatli": true, "degerler": [{"ad": "8x10 in", "fiyat": 39.9}]}`; diger turlerde fiyat yok;
`property_id` verilmezse taksonomideki ayni adli varyasyon ozelligi, yoksa ozel 513 / 514). Fizikselde `dosyalar` ve `made_to_order` yok.

Nitelik id'leri SPEC'e yazilmaz: ad ve deger adlari taksonominin `/seller-taxonomy/nodes/<id>/properties` yanitindan id'ye cevrilir
(eslesme yok / birden fazla / serbest metin nitelik / zorunlu nitelik secilmemis -> DUR).

## Kapilar (yazmadan once, hepsi kodla)

- Baslik <= 140 karakter (FAIL); 15 ve ustu kelime UYARI. 13 etiket, tekil, her biri <= 20 karakter, harf / rakam / bosluk / kesme.
- Yasak ifadeler (tum musteri metni: baslik, aciklama, etiket, alt metin, kisisellestirme, varyasyon, dosya / video adi): premium,
  long-lasting, Hahnemuhle, giclee, museum, uzun / orta tire, "AI" / artificial intelligence, tescilli marka (iPhone, iPad, Canva,
  Cricut, Goodnotes, Procreate, Notability, Kindle, Samsung), his & hers, yalniz "AstroLove", Drive / kisa link, yer tutucu.
  "compatibility" baslik / etiket / alt metin / varyasyon / dosya adinda FAIL, aciklamada UYARI (brief: baslik / etiket kurali).
  Ayrica `etsy_common.metin_yasak_kapisi` ENGEL modunda (tedarikci adi, cotton, OBA, kisi adi ...) hem ag oncesi hem her yazimda.
- AI beyani (Merkez karari 18 Ara, yalniz taslak / pilot icin onayli): `tur` digital ise `artwork_notu` ZORUNLU `dijital` ve aciklamada
  YALNIZ `etsy_common.ARTWORK_NOTE_DIJITAL` cumlesi ("Every couple symbol is an original AstroLoveArt design, drawn by hand. The preview
  images show the printable pages."); physical ise `poster` (`ARTWORK_NOTE` aynen). Uyusmazlik ya da baska not (cam dahil) FAIL. Ortak AI
  beyan kapisi her istegi ayni baglamda denetler: `artwork_kabul_dijital` baglaminda poster / cam notu ve AI cumlesi beyan sayilmaz,
  aciklamada "AI" sozcugu varsa beyan yok (yazim gitmez). Poster / cam akislari degismedi.
- Yol hapsi: SPEC'teki her yol (gorsel, video, dosya) `resolve()` sonrasi SPEC klasoru altinda olmali (symlink dahil); mutlak yol,
  `..` iceren yol, bos yol FAIL. Dijital dosya uzantisi `.pdf .zip .png .jpg .jpeg` ve `ad` uzantisi dosyanin uzantisiyla ayni.
- sha256: taslak ve yayin (pilot) modlarinda her gorsel / video / dosya icin SPEC'te 64 hex sha256 ZORUNLU ve dosyayla ayni; kuruda
  eksikse UYARI (olculen deger uyarida).
- Gorsel: 1-20 adet, jpg / png, kisa kenar >= 2000 px, kapak (1.) tam kare, alt metin <= 250, ayni gorsel iki kez yok.
- Video (istege bagli): mp4, 5-15 sn (mvhd kutusundan olculur), < 100 MB.
- Dijital: 1-5 dosya, her biri <= 20 MB; varyasyon yok; kargo / islem suresi yok; `made_to_order` ile `when_made` tutarli.
- Varyasyon: en cok 3 tur, tur basina en cok 70 secenek (Etsy ekrani, Merkez dogruladi); kombinasyon 1-2 turde <= 4.900, 3 turde <= 2.500,
  ayri fiyatli <= 400; fiyat yalniz boy turunde.
- Kisisellestirme: `zorunlu` false, soru metni <= 45 karakter (OAS 3.0.0 question_text 1..45), talimat <= 120, `en_cok_karakter` 1-1024.
- who_made / when_made (made_to_order, 2020_2026) / is_supply; fiyat 0.20-50000; SKU <= 32.
- Kota: her istekten once ve sonra taban `KOTA_SINIRI` (10); taslakta yazima baslamadan `kalan >= tahmini istek + 10`.
- Ayni baslikli ilan (HTML cozulmus, bosluk normalize, casefold; draft + inactive + active) varsa yeni taslak acilmaz (`listing_id` ile
  devam ya da elle kontrol). Ayrica ILAN_IZI kontrolu (yukarida).

## Bilinen sinirlar

- `should_auto_renew` taslakta gonderilmez (Etsy varsayilani); yayinda otomatik yenileme elle acilir.
- Hazirlik tanimi, kargo profili ve bolum bu betikte olusturulmaz (yalniz okunur ve dogrulanir).
- Kisisellestirme tek soru (text_input). Yazim ucu `POST /shops/x/listings/<id>/personalization` (camstd_taslak.py ile ayni).
- Baslikta `&`, `%`, `:` karakter siniri: Etsy kurali bu betikte dogrulanmadi, kapi yok.
- KARARLAR satir kurali (ayni satirda kimlik + `SERDAR_ONAY yayin:<lid>`, olumsuzluk yok) yalniz bicimi denetler; satirin gercekten
  Serdar'in sozu oldugunu dogrulamaz (KARARLAR'a yazma yetkisi olan herkes yazabilir). Asil insan kapisi environment onayidir.
- Tarih kurali (bugun / dun, Europe/Istanbul) yalniz betikte (kilit oncesi `--onay-kontrol` adimi); is akisi kapisi bicimi denetler.
- Etsy okuma yolu olcumu (CLAUDE.md): dosya listesi alanlari (`filename`, `rank`) ve gorsel `alt_text` geri okumasi bu
  betikle gercek Etsy'de henuz olculmedi; ilk `kuru` + `listing_id` kosusu (var olan dijital ilanla) olcumdur.
