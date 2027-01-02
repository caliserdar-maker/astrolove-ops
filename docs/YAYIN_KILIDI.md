# YAYIN KILIDI (serdar-yayin)

Karar: Serdar 18 Ara 2026 (KARARLAR_20261218_72): Serdar GitHub uygulamasindan onay vermeden hicbir ilan yayina cikmaz.
Uygulama: Merkez KARARLAR_20261218_75, PR #201 (inceleme I3, I4).

## Ne korunur

- GitHub environment `serdar-yayin`: gerekli onaylayici yalniz depo sahibi (Serdar), dagitim dali yalniz `main`, yonetici
  atlatmasi kapali (`can_admins_bypass` false). Kapi adimi (`u2_env_koruma.dogrula`) her kosuda canli okur ve su uc sarti denetler:
  (1) required_reviewers'da yalniz depo sahibi (User), (2) `can_admins_bypass` false, (3) dal politikasi custom ve listesi yalniz
  `main` (branch). Biri gevserse yazim yok. Ayarda ayrica `prevent_self_review` false ve bekleme 0; bu ikisi dogrula'da
  denetlenmez (guvenligi etkilemez: onaylayici zaten yalniz Serdar).
- **main'deki** is akisi dosyalarinda ilani yayina alabilen her job bu ortama baglidir:
  - u2-ilan-yazici.yml: `yayin` job'u ortamin kendisinde; girdi kapisi yayin modunu yalniz `refs/heads/main`'de gecirir.
  - Kapi job'u (`serdar-onay`) ile 43 is akisi: alan-toplu (yaz + ALAN_YAZ, geri + ALAN_GERI; 78 takvim ve 36 cift dijitalde yalniz plandaki kucuk alanlar; once 1 ilan, sonra kalan; 2 Oca), kategori-yaz (yaz + KATEGORI_YAZ, geri + KATEGORI_GERI; yayindaki dijital urunlerde alan duzeltmesi: 10 urunde Etsy kategorisi, 48 urunde yapim yili, 3 urunde aciklamaya tek cumle; iki grup, her birinde once 1 ilan, geri okuma temizse kalanlar; 2 Oca), sevgililer-soz (yaz + SEVGILILER_SOZ_YAZ, geri + SEVGILILER_SOZ_GERI; yayindaki 18 dijital ilanin aciklamasina bir Sevgililer cumlesi, 14'une etiket; tek onayla once tek ilan, temizse kalan; 2 Oca 2027), magaza-kapak (deneme ve kalan + KAPAK_YAZ, geri + KAPAK_GERI; yayindaki butun ilanlarin 1. gorseli ve alt metni, yalniz ozeti verilen liste; once 1 renk bagli + 1 indirilebilir ilan, sonra kalan; 1 Oca), anlasilir-metin (yaz + ANLASILIR_METIN_YAZ, geri + ANLASILIR_METIN_GERI; yayindaki urunlerde uc ayri is: is=metin 58 ilanin butun baslik + aciklamasi, is=dosya alti ilanin indirme dosyalari, is=kapak plandaki ilanlarin 1. gorseli ve alt metni (plan bos: kapaklar yeniden hazirlaniyor); once tek ilan, sonra kalan; 31 Ara, 1 Oca), dijital-ilan-sirali (DIJITAL_ILAN_SIRALI_YAYIN; TEK onayla 2-4 dijital urun sirayla, asagida "Sirali dijital yayin"; 31 Ara), dijital-film (yaz + DIJITAL_FILM_YAZ, geri + DIJITAL_FILM_GERI; yayindaki filmsiz 4 dijital ilana (Ayni Ay, Dolunay, Gok Metro, Akor) film; geri yalniz o filmi siler; 31 Ara), kapak-hediye (yaz + KAPAK_HEDIYE_YAZ, geri + KAPAK_HEDIYE_GERI; yayindaki, plandaki cift posterlerin kapagi ve kapagin alt metni; 30 Ara), musteri-duzelt (yaz + MUSTERI_DUZELT_YAZ, geri + MUSTERI_DUZELT_GERI; yayindaki 7 ilanda musteri okumasi duzeltmeleri: aciklamada belirli cumleler, kutu yonergesi, iki ilanda tek galeri gorseli; 30 Ara), ceviri-guncelle (yaz + CEVIRI_CANLI, geri + CEVIRI_GERI; yayindaki 78 cift posteri ve 36 cift dijitalin aciklamasi (Ingilizce dahil 10 dil), posterde kutu yonergesi, 21 posterde baslik + 13 etiket; dijital gruplar 3 Subat 2027 kararina kadar kapali; 30 Ara), ilan-metin-toplu (yaz + METIN_CANLI, geri + METIN_GERI; yayindaki 24 tek burc + 78 eski takvim ilaninin aciklamasi ve kutulari, 11 posterde malzeme + 24x30; 25 Ara), galeri (yaz + GALERI_YAZ, geri + GALERI_GERI; yayindaki Ay Posteri, Merkur, Akrep dijital ve poster, Venus-Mars, Kapi Askilari, Takimyildiz, Boga-Basak takvimi (31 Ara) ilanlarinda galeri gorselleri + alt metinleri, kapak haric; Venus-Mars'ta indirme dosyalari da; yalniz Our Chord'da baslik, aciklama ve kapak da; 24, 30 ve 31 Ara), kapak-film (yaz + KAPAK_FILM_YAZ, geri + KAPAK_FILM_GERI; yayindaki uclu set ve "istedigin iki burc" ilaninda kapak + film; 24 Ara), set-fiyat (yaz + SET_FIYAT_YAZ, geri + SET_FIYAT_GERI; ikili ve uclu set liste fiyati + ikili link; geri'den once Etsy'de indirim kapatilir; 24 Ara), hazirlik-yayin (degis / degis-geri / dene-geri + confirm; yayindaki 91 posterin hazirlik suresi; 24 Ara), magaza-bolum (yaz + MAGAZA_BOLUM_YAZ; magaza bolumlerinin adi, yeni bolum, yayindaki ilanin bolumu; 24 Ara), magaza-uc-metin (yaz / geri + confirm; magaza basligi ve siparis mesaji, duyuruya dokunmaz; 24 Ara, 1 Oca), ilan-link-ekle (yaz + ILAN_LINK_YAZ, geri + ILAN_LINK_GERI; yayindaki tek ilanin aciklamasina magaza ici link; 24 Ara), takvim-kargo (yaz + TAKVIM_KARGO_YAZ; yeni kargo profili; 24 Ara), dijital-cift-toplu (yaz / geri + confirm; 24 Ara), ozel-gun-78 (yaz / geri + confirm; 24 Ara), hazirlik-taslak (yaz + HAZIRLIK_TASLAK_YAZ; dort yeni poster taslaginin hazirlik suresi; 24 Ara), cift-poster-toplu (yaz / geri + confirm; 24 Ara), set-ilan (yenile / yayin / yenile_yayin + confirm; taslak acma onaysiz), dijital-ilan (degistir / yayin + confirm; taslak acma onaysiz; 24 Ara), boga-basak-ilan (yaz / geri / film-ekle / film-kaldir + confirm; film adimlari ayrica planda kapali), dijital-cift-ilan (yaz / geri + confirm), tek-burc-ilan (yaz / geri + confirm), magaza-standart-guncelle-258 (dry_run=false + MAGAZA_258_STANDART; 23 Ara), dijital77 (tek / parti / etkinlestir-hepsi + confirm), ana-ilan (yayin + ANA_ILAN_YAYIN; canli + ANA_ILAN_CANLI = yayindaki ilanin gorsel / filmi), pod-night, pod-night2,
    pod-desc-update, pod-desc-set, pod-listing-update, pod-listing-create (22 Eki'den beri kapali), etsy-listing-update,
    pod-crosslink, pod-inventory-update, pod-xsell, wp-listing-activate, seo51 (yaz + SEO51, geri + GERIAL). Yalniz yazim modu
    (apply + confirm=CANLI / dry_run=false / etkinlestir-hepsi / geri) onay ister; kuru deneme onaysiz kosar; confirm yanlissa
    onay sorulmaz, is akisinin girdi kapisi DUR verir. pod-crosslink ve pod-xsell'de apply varsayilani false.
  - Yazan job'un ilk adimi yazim modunda uc sey ister: kapi success, kapinin deneme no'su = kosunun deneme no'su, ref = refs/heads/main.
- Neden taslaga yazan akislar da: Etsy updateListing bir TASLAGI yayina alir (7 Eyl 2026 olcumu, 72 taslak). Canli state
  korumasi olmadan updateListing yazan betik taslagi yayina alabilir.

### Betik tarayicisi (sezgisel, `u2_env_koruma.betik_analizi`)

Koseli parantezdeki kod test_yayin_kilidi'deki ornege baglidir: `[F-..]` bilinen FAIL (test C, `SAYILMAYAN`), `[S-..]` bilinen sinir
(test I, `SINIRLAR`; bugunku davranis sabitlenir). test_h belgedeki kod kumesi ile testteki kumeyi birebir karsilastirir.

- Sinif `aktif`: yazim govdesinde `state` active olabilir (sabit, degisken, `x["state"] = ...`, `dict(state=...)`, `{**x}`, kosullu,
  ayni moduldeki yardimci fonksiyondan donen govde [F-YARDIMCI-GOVDE]).
- Sinif `taslak`: updateListing yolu state yazmadan yaziliyor ve korumasiz, ya da betik taslak hedefliyor. Cozulen yol bicimleri:
  sabit metin, parcalari sabit ya da `{..}` olan f-string (`f"/shops/{shop}/listings/{lid}"`), iki tarafi da cozulen `+`,
  `"...".format(..)` ve bu bicimlerden birinin atandigi degisken [F-YOL-DEGISKEN] [F-YOL-FORMAT].
- Koruma sayilan (hepsi yazimin ATASI olan blokta, yazimdan ONCE, ust duzey deyim):
  - `if <state koruma testi>: return / raise / continue / break / sys.exit() / exit()` (`!= "active"`, `!= "inactive"`,
    `not in (...)`, `== "draft"`; `or` ile birlesim gecerli). Sonlandirici yalniz yerlesik `exit()` / `quit()` (modulde ayni adli
    tanim yoksa), `sys.exit()`, `os._exit()`, `os.abort()`;
  - yazimi iceren `if state == "active":` dali ya da `if <koruma testi>:`'in else dali;
  - yukselten yerel yardimci cagrisi: yardimcinin ust duzeyinde `if <koruma>: raise / sys.exit()` ve ondan ONCE return yok; try
    icindeyse her except sonlandirmali; sonlandirici yerel yardimci (son deyimi raise, govdesinde hic return yok);
  - hata listesi: `if <koruma>: h.append(...)` (ayni fonksiyonda ya da h'yi donduren yerel yardimcida), arada h yeniden atanmadan /
    bosaltilmadan sonra `if h: <sonlandir>` (`if h`, `len(h)`, `len(h) > 0`, `len(h) != 0`, `h != []`) ya da yazim `if h:`'in else
    dalinda;
  - on kontrol dongusu: onceki `for` govdesinin ust duzeyinde `if <koruma>: raise / sys.exit() / return`, ondan once break /
    continue / return yok;
  - ayni fonksiyonda koruma yoksa: fonksiyonun BUTUN cagri yerleri (ayni modulde, derinlik 4) korumali olmali.
- Koruma SAYILMAYAN (bilinen FAIL, test C): bayrakla birlesim `and not <bayrak>` (or. pod_desc_set `--allow-draft`) [F-AND-BAYRAK],
  `elif` ile bayrak atlatmasi [F-ELIF], ic ice `if` (bayrak altinda koruma) [F-IC-ICE], yalniz uyari veren koruma [F-UYARI],
  yerel tanimli `exit` [F-YEREL-EXIT], oznitelik sonlandirici (`log.abort()`) [F-OZNITELIK], yutulan try [F-YUTULAN-TRY],
  ilgisiz fonksiyondaki koruma [F-ILGISIZ], yazimdan SONRA gelen koruma [F-SONRA], yardimcida korumadan once bayrakla return
  [F-YARDIMCI-ERKEN-DONUS], sonlandirici yardimcida bayrakla return [F-SONLANDIRICI-DONUS], hata listesi bayrakla sifirlanir
  [F-LISTE-SIFIR], hata listesi esikle (`len(h) > 99`) [F-LISTE-ESIK], `continue` ile biten on kontrol dongusu [F-ON-CONTINUE],
  on kontrolde korumadan once bayrakla break [F-ON-BREAK], `while` on kontrol dongusu [F-ON-WHILE], cagri yerlerinden biri korumasiz
  [F-CAGRI-YERI], geri cagirim (fonksiyon cagri disi kullaniliyor) [F-GERI-CAGIRIM].
- Bilinen sinirlar (yakalanmaz; testle sabit, test I):
  - koruma testinin dogru ilan nesnesini okudugu denetlenmez: sabit-sabit karsilastirma [S-SABIT-KARSILASTIRMA], ilgisiz degiskenin
    state'i [S-ILGISIZ-DEGISKEN], korumadan sonra ilan degiskeni yeniden atanir [S-YENIDEN-ATAMA], sabit `"active" == "active"` dali
    [S-SABIT-ACTIVE-DALI], yukselten yardimciya baska nesne verilir [S-YARDIMCIYA-SAHTE];
  - on kontrol dongusunun gezdigi kume ile yazilan kume esitligi denetlenmez (bos kume) [S-ON-BOS-KUME];
  - cozulmeyen yol: `%` bicimi [S-YOL-YUZDE], `+` ile ad (`API + f"/shops/..."`) [S-YOL-ARTI-AD], f-string icinde sabit ad
    (`f"{SHOP}/listings/{l}"`) [S-YOL-FSTRING-SABIT], yol yardimci fonksiyondan [S-YOL-YARDIMCI];
  - parametreli sarmalayici (`def gonder(api, yol, govde): api.patch(yol, govde)`): yol / govde cagri yerindeki argumana
    baglanmaz, state active yazan [S-SARMALAYICI-AKTIF] ya da taslaga yazan [S-SARMALAYICI-TASLAK] betik siniflanmaz; govde
    parametreden `{"state": "active"}` + `!= "inactive"` korumasi [S-GOVDE-PARAMETRE];
  - modul disi: yol / govde / koruma baska modulde; cagri yerleri kurali yalniz ayni modulde (korumali cagiran modul A, korumasiz
    cagiran modul B) [S-MODULLER-ARASI];
  - dinamik cagri (`getattr(api, "patch")`, `exec`) [S-DINAMIK]; `_YAZ_ATTR` / `_CAGRI_ATTR` disi istemci adlari.
  Yeni Etsy yazan betikte ortak kalip: koruma yazimdan once, fonksiyon govdesinin ust duzeyinde, return / continue / raise ile.

### Is akisi tarayicisi (`u2_env_koruma.is_akisi_denetle`)

- Adim metninde (run) korunacak betik `<ad>.py` olarak ya da `.py` olmadan tam kelime olarak gecerse (python -m, python -c,
  heredoc ithali, degiskendeki ad: `B=<ad>; python3 scripts/etsy/$B.py`; `\` ile satir devami birlestirilir) job korumali olmali.
  Tek istisna: yalniz `from <ad> import <adlar>` ve adlarin hicbiri riskli fonksiyon degil (sabit / okuyucu ithali, or.
  etsy-ru-probe).
- Bilinen sinir (yakalanmaz, test I): sabit ithali modulu yurutur; modul ust duzeyde (`__main__` korumasi olmadan) riskli
  fonksiyonu cagiriyorsa istisna yine verilir [S-ITHAL-YAN-ETKI] (bugun 13 modulun hicbirinde yok); adi adim metninde hic
  gecmeyen cagri: ad girdiden (`${{ inputs.betik }}.py`) [S-GIRDI-ADI], dongu degiskeninden (`python3 "$t"`) [S-DONGU-DEGISKENI],
  ad birlestirme (`importlib.import_module("yay" + "inla")`) [S-AD-BIRLESTIRME], glob (`yayin*.py`) [S-GLOB], kabuk betigi (.sh)
  icinden [S-KABUK-BETIGI], baska is akisi (reusable workflow, `uses:`) ya da composite action icinden [S-REUSABLE].
- Denetim: `python3 scripts/etsy/u2_env_koruma.py --is-akisi-kok .` (CI: ai-beyan-test v2-test, `test_yayin_kilidi.py`).
  Yukaridaki tarayicilarin yakaladigi bicimlerde yayina alabilen betigi kosan her job korumali olmali; degilse CI kirmizi
  (bilinen sinirlar disinda). Yeni boyle bir betik ya da is akisi eklenince kapi
  sablonu (`u2_env_koruma.kapi_job_metni`, `onay_sonucu_metni`) birebir eklenir.

## Sirali dijital yayin (Serdar 31 Ara 2026 16:33 "evet": gunluk GitHub onayi 5 yerine 2)

1. onay: gunun ilk urunu bugunku gibi `dijital-ilan` (yayin) ile tek basina cikar, canli sayfasina gozle bakilir.
2. onay: `dijital-ilan-sirali` (`urunler`: a,b,c,d; `ilk`: 1. onayin urunu). Kosu sayfasindaki `liste` isi onaydan ONCE urunlerin adini, basligini, fiyatini ve
   Serdar'in kayitli sozunu gosterir; kirmiziysa onay verilmez, kosu Reject edilir.
- Hicbir sey yazilmadan: butun urunlerin sozu, bos "eksik" listesi, taslagi, onayli dosyalari ve siparis yolu tamam; `ilk` son 12 saatte `dijital-ilan` ile
  (bu is akisiyla degil) yayinlanmis, Etsy'de yayinda ve planla ayni; kalan hak hepsinin toplam en cok harcayacagina + aradaki her bekleme icin 120 + 10'a yeter. Biri eksikse hicbiri baslamaz.
- Sonra her urun `dijital_ilan_ac --mod yayin` ile aynen (butun kapilar, hak, geri okuma). Ilk farkta, hatada, hak bitince ya da 60 dakika dolunca kalanlar baslamaz; otomatik
  tekrar yok. Sonuc: kosu sayfasi + RAPOR.json (Drive TEMP/DIJITAL_ILAN_SIRALI/<kosu>). "YAYINDA OLABILIR, ELLE BAK": ilanin taslak kaldigi
  dogrulanamadi (bu ya da onceki kosuda istek gitti ve cevabi okunamadi, ya da ilan kendiliginden yayina cikti); once dijital-ilan kontrol ve canli sayfa.
- Iki urun arasinda Etsy'nin ilan sayaci beklenir (yalniz okuma): yayindan 8 sn sonra 285 ilana 284 dedi, ikinci urun "kesik okundu" ile durdu (31 Ara 2026, kosu 52988425715). En cok 10 tur,
  45 sn arayla; ust uste iki temiz tur olmazsa kalanlar baslamaz. Kapinin kendisi ayni. Sayacin kac saniyede oturdugu henuz olculmedi: kosu logunda "temiz, beklemenin N. saniyesi".
- Durunca: neden giderilir, `ilk` hala 12 saat icindeyse yeni kosu (yeni onay) ayni listeyle acilabilir; yayindakilere yazmaz, yalniz geri okur, yarim kalani tamamlar.
  12 saat gectiyse ya da tek urun kaldiysa: `dijital-ilan` ile tek tek.
- Yeni urun koda dokunmaz: `dijital_urunler.json`'a ad + `dijital_<urun>.json` (+ `magaza_bolumleri.json`).

## Calisma ani kilidi (Merkez karari 23 Ara 2026: "Etsy'ye yazabilen her is akisi serdar-yayin onayina bagli")

Yukaridaki denetim yalniz ilani YAYINA alabilen isleri baglar. Gorsel, fiyat, etiket, silme gibi yazimlar yapan ~70 eski is akisi
kapisizdi. Onlari tek tek degistirmek yerine kilit, butun Etsy isteklerinin gectigi yere kondu:

- `etsy_common.yazim_onay_kapisi`: GET disindaki her Etsy istegi (`Etsy._call`, `Etsy.post_file` ve dogrudan istek atan 4 betik) once
  buradan gecer. Kosu Serdar'in serdar-yayin onayiyla baslamadiysa istek GONDERILMEZ, betik durur ("DUR: YAZIM KILIDI").
- Onayin isareti `SERDAR_YAYIN_ONAY=<kosu>.<deneme>`; yalniz onayli job'un ilk adimi (`onay_sonucu_metni`) ya da serdar-yayin job'undaki
  `ISARET_ADIMI` yazar. Baska kosunun ya da eski denemenin isareti, main disi dal ve yerel calistirma gecersizdir. Isaret sablon disinda
  bir is akisinda gecerse `u2_env_koruma.py --is-akisi-kok` FAIL verir (`isaret_denetle`).
- Tek istisna, YENI TASLAK acan 4 is akisi (`etsy_common.TASLAK_AKIS`: ana-ilan, dijital-ilan, set-ilan, u2-ilan-yazici), yalniz main'den:
  yeni taslak acmak ve CANLI durumu `draft` olan ilana gorsel / film / dosya / envanter / soru / ozellik yazmak. Durum her yazimdan once
  Etsy'den yeniden okunur (yazim basina 1 ek okuma). Acil kapatma: u2-ilan-yazici kendi taslagini yayinda gorurse yalniz `state=inactive` yazabilir (Serdar 18 Ara; yayina alamaz);
  ana-ilan, set-ilan ve dijital-ilan'da ayni isi `etsy_common.taslak_bekcisi` yapar (Serdar 24 Ara "Evet", asagida). Baska
  `state` yazmak, updateListing (taslagi yayina alir), silme, ceviri ve yayindaki ilana
  dokunmak bu istisnada da YASAK; onay ister.
- Kapisi olmayan eski bir yazim is akisi yeniden kullanilacaksa once kapi eklenir (`kapi_job_metni`, `KAPI_BAGLANTI`, `onay_sonucu_metni`;
  ornek: magaza-standart-guncelle-258.yml) ve test_yayin_kilidi `KAPILI` tablosuna yazilir. Kapisiz calistirilirsa ilk yazimda durur, Etsy'ye
  bir sey gitmez. Kuru deneme ve okuma isleri degismedi.
- Varsayilan RED: yalniz test dosyasinda tanimli sahte istek fonksiyonu denetlenmez; `requests`i saran uretim kodu da kilitlidir.
- Bilinen sinir: isaret denetimi yml metnini tarar; depoya yazabilen biri isareti dolayli uretebilir. Kilit yanlisligi onler, depo yetkisinin yerine gecmez.
- Test: `scripts/etsy/test_yazim_kilidi.py` (ag kapali).

## Sinir (bilinen acik)

- Kilit yalniz **main'deki** is akisi dosyalarindadir. `workflow_dispatch` baska bir daldan (`--ref <dal>`) tetiklenirse o daldaki
  is akisi dosyasi kosar; eski dallarda (18 Ara: ~370 uzak dal) kapisiz kopyalar var ve Etsy sirlari depo duzeyinde oldugu icin o
  kosu Etsy'ye yazabilir. main'deki dosyalarin "yalniz main'den" adimi bunu ONLEMEZ (eski dal kendi eski dosyasini kosar).
- Kalici cozum (ayri is, Serdar'a ayrica sorulacak): Etsy sirlarini dal politikasi yalniz main olan bir environment'a tasimak.
  O zamana kadar asagidaki 1. kural zorunludur.

## Isletim kurallari

1. **Etsy yazim modu yalniz main ref'ten tetiklenir.** Baska daldan (`--ref`) Etsy'ye yazan hicbir kosu baslatilmaz; dal
   denemesi yalniz kuru / salt okuma modunda olur.
2. **Yazim modu yalniz Serdar onaya hazirken tetiklenir.** Onay bekleyen kosu Etsy kilidinde (`kilit_bekle.py`) aktif sayilir
   (`waiting`): kendisinden sonra baslayan tum Etsy kosulari onu bekler (en cok 120 dk, sonra is yapmadan FAIL).
3. **Onay gecikirse kosu Reject edilir** (Serdar GitHub uygulamasindan "Reject"; ya da kosu iptal edilir). Bekleyen yazim
   kosusu birakilmaz. (kilit_bekle'nin `waiting` kosuyu beklemesi ayri istir, bu belgede cozulmez.)
4. **Onayi yalniz Serdar verir, GitHub uygulamasindan.** Hicbir oturum `pending_deployments` (API, gh, tarayici) ile onay
   vermez, reddetme disinda bekleyen dagitima dokunmaz.
5. **Yeniden kosu:** "Re-run failed jobs" ya da tek job yeniden kosusu onceki denemenin onayini kullanamaz: yazan job'un ilk
   adimi kapinin bu denemede (`github.run_attempt`) onaylandigini dogrular, tutmazsa DUR. Yeniden yazim icin "Re-run all jobs"
   (kapi yeniden kosar, Serdar'a yeniden onay sorulur) ya da yeni kosu.
6. Ortam ayari (onaylayici, dal politikasi, admin atlatmasi) yalniz Serdar onayiyla degisir; gevsetilmez.

### Kendiliginden yayina cikan taslak (Serdar 24 Ara 2026: "Evet, sistem hemen kapatsin")

Taslaga yazan modlar (`ana-ilan` taslak / gorsel, `set-ilan` taslak / yenile, `dijital-ilan` taslak / degistir) `with E.taslak_bekcisi(api, shop, <durum dosyasindaki ilan no>):` icinde kosar. Is bitince de
hata ile durunca da ilan okunur; yayina cikmissa `taslak_kapat` onu `state=inactive` yapar, geri okur, `::error title=TASLAK YAYINA CIKTI` yazar ve kosu FAIL biter.
- Yalniz bu kosuda ACILAN ya da kosu basinda (3 sn arayla) iki kez taslak OKUNAN ilan kapatilir. Kosu basinda zaten yayindaki ilana dokunulmaz (Serdar yayina almis olabilir): kosu hic yazmadan DURUR.
- "Kaldirildi" yalniz `inactive` geri okununca yazilir. Kosuda bir kez `active` goruldukten sonra gelen `draft` cevabi bayat sayilir.
- `yayin` ve `canli` modlarinda bekci YOK (`yenile_yayin`: yenileme bolumunde var, yayin bolumunde yok). `yenile` Serdar onayli kosudur ama yayin istegi degildir: bekci orada da vardir;
  ancak ilana daha once yayin istegi gitmisse (`yayin_deneme`) kapatmaz, yalniz haber yazar.
- Sinirlar: kosu oldurulurse (iptal, makine kapanmasi) kapatma yapilamaz. Etsy kotasi tabandaysa ya da ag kesikse log "HALA YAYINDA olabilir" / "TASLAK DEGIL" der. Taslak acma
  istegine cevap gelmezse ilan no bilinmez: log "ILAN ACILMIS OLABILIR" der. Kapanan ilan taslaga donmez, "pasif" kalir. Kosu surerken Serdar ayni taslagi Etsy sayfasindan elle
  yayina alirsa o da kapatilir.
- **Pasif kalan ilan** (dijital-ilan): araclar pasif ilana yazmaz. Toparlama, Serdar'in onayiyla: Serdar ilani Etsy'de siler, Drive `TEMP/DIJITAL_ILAN_<urun>/DURUM.json` yedek adla
  yeniden adlandirilir, taslak yeni liste ile yeniden acilir (yeni ilan no). Onayli `yayin` kosusunun gorsel adiminda ilan kendiliginden yayina cikarsa bekci yoktur: log
  "YARIM ILAN YAYINDA OLABILIR" der, Serdar ilani elle kapatir, ayni toparlama uygulanir. dijital-ilan'da da DURUM.json'da `yayin_deneme` varsa (yayin istegi bir kez gitmis) taslak / degistir kosusunda
  bekci kapatmaz, yalniz haber yazar.
- Test: `scripts/etsy/test_taslak_bekcisi.py`, `scripts/etsy/test_dijital_ilan_ac.py`.
