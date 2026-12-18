# U2 ilan yazici (yeni urun pilot ilanlari)

Kod: `scripts/etsy/u2_ilan_yazici.py`. Is akisi: `.github/workflows/u2-ilan-yazici.yml` (yalniz elle dispatch). Test:
`python -m pytest scripts/etsy/test_u2_ilan_yazici.py` (ag kapali, sahte Etsy).

**Yayin modu YALNIZ Serdar'in acik onayiyla calisir.** Serdar 18 Ara: hicbir yeni ilan yayinlanmayacak; ilanlar en cok Etsy'de
DRAFT kalir. `serdar_onay_kaydi` (Serdar onayinin KARARLAR dosya adi / id) bos ise yayin modu hicbir sey yapmaz (is akisi
ilk adimda ve betik token / istek oncesi DUR).

## Modlar

| Mod | Etsy'ye yazar mi | Ne yapar |
|---|---|---|
| `kuru` | Hayir (yalniz GET) | SPEC kapilari + magaza dogrulamasi (taksonomi nitelikleri, kargo profili, hazirlik tanimi, iade, bolum, ayni baslik) + yazilacak her istegin plani `DURUM.json` / `RAPOR.md`. `listing_id` verilirse o ilan salt okunur ve SPEC ile karsilastirilir. |
| `taslak` | Evet, yalniz TASLAK | createDraftListing, envanter, gorseller (kapak ilk), video, dijital dosyalar, kisisellestirme, nitelikler; her asamadan sonra state okunur; sonunda tam geri okuma = SPEC (FAIL = DUR). `listing_id` ile yarim taslaga devam. |
| `yayin` | Evet, yalniz `state=active` | Serdar onay kaydi + `onay = yayin:<listing_id>` sart. Once taslak geri okumasi SPEC ile birebir, sonra tek PATCH `{"state": "active"}`, iki ardisik okuma active. |

Taslak modunda **updateListing hic gonderilmez** (CLAUDE.md 7 Eyl: updateListing taslagi yayina alir). Kapi
`taslak_govde_kapi`: PATCH / PUT `/shops/x/listings/<id>`, renew / activate / publish yolu ve govdede `state` ya da `*renew*`
alani -> istek gitmeden DUR. Bir yazimdan sonra state `active` okunursa is DUR (cikis 2) ve `::error::` ile ilanin Etsy
panelinden elle inactive / draft yapilmasi istenir (taslak modu PATCH gondermedigi icin otomatik geri alma yoktur).

## Dispatch (merge'den sonra; workflow_dispatch yalniz main'deki is akisi icin calisir)

```
gh workflow run u2-ilan-yazici.yml -f mod=kuru   -f spec=OFIS/U2_PILOT_20261218/<urun>/SPEC.json
gh workflow run u2-ilan-yazici.yml -f mod=taslak -f onay=taslak -f spec=OFIS/U2_PILOT_20261218/<urun>/SPEC.json
gh workflow run u2-ilan-yazici.yml -f mod=kuru   -f listing_id=<lid> -f spec=...        # yayin oncesi salt okuma karsilastirmasi
gh workflow run u2-ilan-yazici.yml -f mod=yayin  -f listing_id=<lid> -f onay=yayin:<lid> -f serdar_onay_kaydi=<KARARLAR_...> -f spec=...
```

Her SPEC kendi alt klasorunde durur (klasorun TAMAMI iner). SPEC'in klasoru (SPEC.json + gorsel / video / dosyalar) kilitten ONCE iner; token kilitten SONRA (`kilit_bekle.py`). Cikti:
Drive `ASTROLOVE/TEMP/U2_ILAN_<run_id>/` (`DURUM.json`, `RAPOR.md`; sir taramasindan gecer).

## SPEC (sema `u2-ilan-v1`; dosya yollari SPEC klasorune gore)

```json
{
  "sema": "u2-ilan-v1",
  "sku": "U2-G1-PS",
  "tur": "digital",
  "made_to_order": false,
  "baslik": "Pisces and Scorpio Open When Letters, Printable Couple Gift",
  "aciklama": "... <ARTWORK NOTE cumlesi birebir> ...",
  "artwork_notu": "poster",
  "etiketler": ["13 etiket, her biri en cok 20 karakter"],
  "malzemeler": [],
  "fiyat": 7.9,
  "adet": 999,
  "taxonomy_id": 2078,
  "who_made": "i_did", "when_made": "2020_2026", "is_supply": false,
  "nitelikler": [{"ad": "Occasion", "degerler": ["Anniversary"]}, {"ad": "Holiday", "degerler": ["Valentine's Day"]}],
  "gorseller": [{"dosya": "img/01.jpg", "alt": "...", "sha256": "(istege bagli)"}],
  "video": {"dosya": "video.mp4", "ad": "AstroLoveArt_x.mp4"},
  "dosyalar": [{"dosya": "files/x.pdf", "ad": "AstroLoveArt_x.pdf"}],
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
- AI beyani: aciklamada `artwork_notu` (poster = `ARTWORK_NOTE`, cam = `ARTWORK_NOTE_CAM`) cumlesi birebir; ortak AI beyan kapisi
  createDraftListing ve yayin PATCH'ini ayni baglamda denetler. Yeni urune ozel not cumlesi gerekiyorsa Merkez karari (etsy_common).
- Gorsel: 1-20 adet, jpg / png, kisa kenar >= 2000 px, kapak (1.) tam kare, alt metin <= 250, ayni gorsel iki kez yok.
- Video (istege bagli): mp4, 5-15 sn (mvhd kutusundan olculur), < 100 MB.
- Dijital: 1-5 dosya, her biri <= 20 MB; varyasyon yok; kargo / islem suresi yok; `made_to_order` ile `when_made` tutarli.
- Varyasyon: en cok 3 tur; kombinasyon 1-2 turde <= 4.900, 3 turde <= 2.500, ayri fiyatli <= 400; fiyat yalniz boy turunde.
- Kisisellestirme: `zorunlu` false, talimat <= 120, `en_cok_karakter` 1-1024.
- who_made / when_made (made_to_order, 2020_2026) / is_supply; fiyat 0.20-50000; SKU <= 32.
- Kota: her istekten once ve sonra taban `KOTA_SINIRI` (10); taslakta yazima baslamadan `kalan >= tahmini istek + 10`.
- Ayni baslikli ilan varsa yeni taslak acilmaz (`listing_id` ile devam ya da elle kontrol).

## Bilinen sinirlar

- `should_auto_renew` taslakta gonderilmez (Etsy varsayilani); yayinda otomatik yenileme elle acilir.
- Hazirlik tanimi, kargo profili ve bolum bu betikte olusturulmaz (yalniz okunur ve dogrulanir).
- Kisisellestirme tek soru (text_input). Yazim ucu `POST /shops/x/listings/<id>/personalization` (camstd_taslak.py ile ayni).
- Etsy okuma yolu olcumu (CLAUDE.md): dosya listesi alanlari (`filename`, `rank`) ve gorsel `alt_text` geri okumasi bu
  betikle gercek Etsy'de henuz olculmedi; ilk `kuru` + `listing_id` kosusu (var olan dijital ilanla) olcumdur.
