# RAPOR: Siparis-Hatti-Kusursuz (5 Ara 2026)

Dayanak: Serdar KARARLAR_20261205_9 (Merkez gorevi), acik maddeler KARARLAR_20261204_232, _240, KARARLAR_20261205_5 (#84 dogrulamasi).
Baslangic: main 62103bc7. Dal: `siparis-hatti-kusursuz`. Etsy yazimi YOK, gercek siparis / dispatch YOK, main'e push YOK.
Test verisi tamamen sahte (receipt 9000000001, isimler TESTA / TESTB, Milo / Harper). Dosya:satir son commit'e goredir.

## A) Test on kontrolu (main 62103bc7, ag kapali: `unshare -n`, her test tek basina, cikis kodu ayri)

- 172 test dosyasi (kaynak: `find . -name "test_*.py"`, arsiv haric). Siparis hatti testleri main'in temiz kopyasinda (git worktree) yeniden kosuldu.
- Siparis hatti (scripts/siparis_onizle/* + guvenlik + ops): hepsi PASS. `test_kusur_kapi.py` ilk kosuda FAIL verdi; neden ortam: test CI yolu
  `/tmp/vo/bin/python` ister (log: "No such file or directory"). `/tmp/vo` olcum venv'ine baglaninca: rc 0, 325 PASS (60 dk, yuklu makine).
  `test_tag_kerning.py` origin'den kisisel-v1 dalini ceker (CLAUDE.md istisnasi); ag kapali kosuda FAIL beklenir (bilgi).
- Siparis disi FAIL'ler (bilgi; main ve dalda AYNI, ortam / bagimlilik: fontTools yok, git gecmisi, `scripts` paketi): drive_temizlik,
  etsy/test_alt_metin_kontrol, test_kisisel_uyum, test_marka_tara (17/18), test_tamset_ocr, test_varyasyon_canli, test_varyasyon_denetle,
  kapak78/test_galeri_tasi, _v11, _yd, test_galeri_v10, test_galeri_v11_kapi, test_p1g_kart, test_yd_yedek, ops/test_durum_dosyasi,
  pod/hat_yama/test_sembol_kapisi_kayik, pod/test_ilan_yapi_v2, printful/test_pet_katalog, printify/test_kolye_katalog,
  prodigi/test_printful_5x7, prodigi/test_router_sku_v3. Bu isle ilgisi yok; ayri is olarak Merkez'e.

## B) Maddeler

| Madde | Durum | Ne yapildi | Dosya:satir |
|---|---|---|---|
| R-78-1 | KAPANDI | Dondurmaya siparis_v2 ailesinin cagirdigi betiklerin KAPANISI girdi: run metnindeki `scripts/...` yollari + yerel import (AST, fonksiyon icleri dahil) + bindir.sh'nin kopyaladigi 7 yama + TABAN_d2b414ee.sha256 + data/pod/pod78_ids.csv (26 dosya; inceleme sonrasi 3 veri katalogu eklendi). Liste ve SHA256'lar `ONAYLI_BETIKLER`'de birebir; yeni betik cagrisi ya da icerik degisikligi FAIL. Her betikte yasak yazim aramasi (`YASAK_YAZIM`: GITHUB_ENV / GITHUB_PATH / GITHUB_OUTPUT / GITHUB_STATE / BASH_ENV, "GITHUB_" + birlestirme, f-metin). | scripts/siparis_onizle/test_ilan_hat_bagi.py:114-147, :243-310, :937-975 |
| R-78-2 | KAPANDI | `dondurma_ozeti` workflow_dispatch girdilerinin aciklama disi tanimini (default / required / type / options) icerir. Renk varsayilani PURE_WHITE, format varsayilani Digital File yapilinca H FAIL. | test_ilan_hat_bagi.py:243-256 (dondurma_ozeti), H testleri |
| R-78-3 | KAPANDI (kural degismedi) | Kaynak depoda bulundu: scripts/pod/metin_78.py `kisisel_alanlar` "Your message" `max: 35`, `zorunlu: True` (Etsy max_allowed_characters plani; musteri metni metin_78.py:48 "Message: up to 35 characters"). siparis_v2_girdi.py sabiti `MESAJ_AZAMI = 35`; test sabiti metin_78.py'den AST ile okur, esitlik zorunlu. 35 PASS, 36 / bos / yalniz bosluk FAIL (kesilmez, istek yazilmaz). Canli olcum: Drive envanter_47238527815/ENVANTER.csv `kisisel_ayrinti` sutununda soru basina `azami` var (9.8 MB, bu oturumda okunmadi). | siparis_v2_girdi.py:19-21, :44, :127; test_siparis_v2_girdi.py (R-78-3 satirlari) |
| test:111 yorumu | KAPANDI | ONAYLI_OZET yorumu yeni kapsami ve onceki ozetin neyi kapsadigini yaziyor. | test_ilan_hat_bagi.py:114 |
| R-O4-1 | KAPANDI | `ilan_cift` TUM ciftlerde (once yalniz ayni burclu ciftte); siparis_v2_girdi.py ve ikinci kapi kesit_olcum.py. Uyusmazlikta cikis 1. | siparis_v2_girdi.py:127; kesit_olcum.py:338 |
| R-O4-2 | KAPANDI | Girdi adiminin yalniz kendisinin yakaladigi 4 kural icin davranis testi: kendi hata satiri + Drive cagrisi olmamasi (receipt deseni, renk `*)`), copy olmamasi (OKUMA bos), girdi betigine ulasmamasi (KISISEL bos / yok). Her kural silinince kanit FAIL (test icinde mutasyon). | test_hat_kusursuz.py (O bolumu) |
| R-O4-3 | KAPANDI | No Names: adet 2, adet yok (--adet-zorunlu), adet "1" (metin), adet 0, iki kalem FAIL; adet 1 PASS. Bash yolunda da kotu girdi (kotu_girdiler). | test_siparis_v2_girdi.py (R-O4-3); test_ilan_hat_bagi.py:729-730 |
| R-K3A-1 / -2 | KAPANDI (kapi degeri degismedi) | `sinir_durumlari`: karo 1.0195 FAIL / 0.9805 PASS; ana_p999 11 FAIL / 10 PASS (sentetik tamsayi dizi, gercek kodlayici). Mutasyon 1.0 -> 1.04, 10 -> 12, 10 -> 11 yakalanir. | test_kapi_a.py:394-428, :531-533 |
| R-79-1 | KAPANDI | `renk_format_izinli` tek kaynak (siparis_v2_on_denetim.py); siparis_v2_girdi.py ve sahte_ornek_girdi.py ayni fonksiyonu cagirir. Etsy verisinde VAR olan Pure White + Personalized Digital / No Names sahte_ornek_girdi'de cikis 1. | siparis_v2_on_denetim.py:32-35; siparis_v2_girdi.py:102; sahte_ornek_girdi.py:33, :107 |
| R-84-1 | KAPANDI | Yeni `siparis_v2_on_denetim` isinin ILK adimi SIPARIS_IZI (checkout ve denetimden once; `shell: bash {0}` ile -e yok, receipt_log_kapi onayli jq okuma/maske satiri; olay okunamazsa iz "yok" yine basilir). Maske izden once. Girdi adimindaki eski iz satiri duruyor (ayni deger; kosu_sil `sort -u` tek iz). | siparis-yardimci.yml:205-221 |
| R-84-2 | KAPANDI (varsayimli) | Dispatch girdisi on denetimi ayri iste (`siparis_v2_on_denetim.py`, standart kutuphane; receipt'i yml adimi onayli jq kalibiyla okuyup RC_ ile verir, betik olay dosyasini okumaz); `siparis_v2` isi `needs` ile bagli. Kotu girdide siparis_v2 isi baslamaz: RCLONE_CONF_B64 / GOOGLE_CLIENT_SECRET runner'a inmez. Gerekce: GitHub sirlari is basinda runner'a indirir, adim sirasi yetmez (TEMKINLI VARSAYIM, resmi belgeyle dogrulanmadi). On denetim isinde yalniz SIPARIS_IZ_ANAHTARI var (R-84-1 izi icin zorunlu). | siparis-yardimci.yml:205-232; siparis_v2_on_denetim.py |
| R-84-3 | KAPANDI | KUSUR dolu (yalniz sahte_ornek) kosuda Drive'a goruntu YAZILMAZ; secilen goruntu adlari `KUSUR_YAZILMAYAN.json`. test_kusur_kapi YK1 / K00 kararlarini bu listeden denetler ve "Drive'a goruntu yok" kontrolu ekledi. | siparis-yardimci.yml:490-492; test_kusur_kapi.py:253, :286-288 |
| R-84-4 | KAPANDI | Davranis testi: is grafigi benzetimi (GitHub kurali: needs + if, durum islevi yoksa success(); hata sonrasi yalniz always() adimi) + GERCEK Girdi adimi (sahte rclone, OKUMA yok) -> sonraki adimlar kosmaz, yalniz temizlik kosar ve Drive'a dokunmaz. Kotu girdide on denetim FAIL, siparis_v2 baslamaz, rclone cagrisi 0. | test_hat_kusursuz.py (S bolumu) |

Davranis degisikligi (gercek siparis yolunda): (1) farkli burclu ciftte ilan no denetimi (R-O4-1, fail-closed sikilastirma); (2) on denetim isi
(R-84-1/-2; ayni kurallar daha erken); (3) kusur kosusunda goruntu yazilmamasi (yalniz sahte_ornek). Esik ve kapi degerleri DEGISMEDI.

## C) Mutasyon tablosu (bozuk -> test FAIL; geri al -> PASS)

Kaynak: test ciktilari (bu oturum, ag kapali). "Test icinde" = mutasyon testin kendi kodunda kosar (her CI kosusunda yeniden denenir).

| Madde | Mutasyon | Test | Sonuc |
|---|---|---|---|
| R-78-1 | scripts/rclone_kur.sh sonuna `echo ... >> "$GITHUB_ENV"` (gercek dosya) | test_ilan_hat_bagi | FAIL: H, H2, H3 (rc 1) |
| R-78-1 | halka_kapi.py sonuna yorum (gercek dosya) | test_ilan_hat_bagi | FAIL: H, H2 (rc 1) |
| R-78-1 | siparis_v2'ye yeni betik cagrisi (olcu_tablo.py) | test_ilan_hat_bagi (test icinde) | FAIL yakalandi |
| R-78-1 | kesit_olcum SHA degisir | test_ilan_hat_bagi (test icinde) | ozet degisir |
| R-78-1 | YASAK_YAZIM: echo >> GITHUB_ENV, BASH_ENV, GITHUB_PATH, GITHUB_OUTPUT, STEP_SUMMARY, "GITHUB_"+"ENV", "GITHUB" + "_ENV", % bicim, join, ${!v}, satira bolunmus ad, _runner_file_commands | test_ilan_hat_bagi (test icinde) | 13/13 yakalandi; GITHUB_RUN_ID / EVENT_PATH / SHA okumasi PASS |
| R-78-2 | renk varsayilani PURE_WHITE (gercek dosya) | test_ilan_hat_bagi | FAIL: H (rc 1) |
| R-78-2 | renk / format varsayilani degisir | test_ilan_hat_bagi (test icinde) | FAIL yakalandi |
| R-78-3 | MESAJ_AZAMI 35 -> 36 | test_siparis_v2_girdi | bozuk rc 1, geri rc 0 |
| R-78-3 | mesaj_dolu = True | test_siparis_v2_girdi | bozuk rc 1, geri rc 0 |
| R-O4-1 | siparis_v2_girdi ilan_cift = True | test_siparis_v2_girdi | bozuk rc 1, geri rc 0 |
| R-O4-1 | kesit_olcum ilan_cift yalniz ayni burc (eski hal) | test_kesit_olcum | bozuk rc 1, geri rc 0 (ilk deneme yakalamadi; test eklendi) |
| R-O4-2 | Girdi adiminda receipt deseni / renk `*)` / OKUMA bos / KISISEL -s satiri silinir | test_hat_kusursuz (test icinde) | 4/4 yakalandi |
| R-O4-3 | No Names adet_1 = True | test_siparis_v2_girdi | bozuk rc 1, geri rc 0 |
| R-O4-3 | No Names kalem_1 = True | test_siparis_v2_girdi | bozuk rc 1, geri rc 0 |
| R-K3A-1 | KOD_KARO 1.0 -> 1.04 | test_kapi_a (test icinde) | yakalandi |
| R-K3A-2 | KOD_ANA_P999 10 -> 12 ve 10 -> 11 | test_kapi_a (test icinde) | yakalandi |
| R-79-1 | siparis_v2_girdi renk_format_izinli kosulu silinir | test_siparis_v2_girdi | bozuk rc 1, geri rc 0 |
| R-79-1 | sahte_ornek_girdi renk kontrolu `if False` | test_sahte_ornek_girdi | bozuk rc 1, geri rc 0 |
| R-84-1 | iz adiminda `shell: bash {0}` silinir (bash -e, olay bozuk) | test_hat_kusursuz (test icinde) | yakalandi |
| R-84-1 | iz adiminin basina set -euo pipefail | test_hat_kusursuz (test icinde) | yakalandi |
| R-84-1 | on denetim ilk adimi checkout (iz sonra) | test_ilan_hat_bagi (test icinde) | yakalandi |
| R-84-2 | siparis_v2 needs silinir | test_ilan_hat_bagi + test_hat_kusursuz (test icinde) | yakalandi (kotu girdide siparis_v2 baslar) |
| R-84-2 | on denetim isine Drive sirri / GITHUB_ENV yazimi / if gevsetme / adim silme | test_ilan_hat_bagi (test icinde) | 4/4 yakalandi |
| R-84-2 | on denetim betigi: receipt deseni gevser, PW dijital kurali yok, hedef kurali yok, O2 kurali yok, Personalized Digital yanlis ret | test_hat_kusursuz (test icinde) | 5/5 yakalandi |
| R-84-3 | KUSUR temizlik satiri silinir | test_hat_kusursuz (test icinde) | yakalandi (goruntu Drive'a gider) |
| R-84-4 | needs silinir / always() / continue-on-error | test_hat_kusursuz S + test_ilan_hat_bagi | yakalandi |

## ONAYLI_OZET

- Eski: `cfdd6e3e26f2662113e33dfcafea45d7ea9ba03b90dd381bf7b317301f70c2d3` (yalniz siparis_v2 isi + workflow env / defaults / permissions / concurrency).
- Yeni: `d130279050721a12384faee4b58ef03cd82f240eedb8c4198cd05ad10abdea6c`.
- Neden: (a) kapsam genisledi: siparis_v2_on_denetim isi, girdi tanimlari (R-78-2), cagrilan betik SHA256'lari (R-78-1);
  (b) siparis_v2 isinde degisen satirlar: `needs: siparis_v2_on_denetim` (siparis-yardimci.yml:232) ve "Gizli V2 klasorune yaz" adiminda
  KUSUR blogu (siparis-yardimci.yml:490-492); (c) cagrilan betiklerde degisen: siparis_v2_girdi.py, kesit_olcum.py, sahte_ornek_girdi.py,
  yeni siparis_v2_on_denetim.py.

## D) Bagimsiz inceleme

Tek ajan (Opus, high), 62103bc..307822e. YUKSEK yok. Bulgular ve islem:
- ORTA 1: ilk commit (84f84d1) ai-beyan listesindeki iki test FAIL iken atildi (test_receipt_log_kapi R0: iz adimi olay dosyasini Python ile
  okuyordu; test_halka_23_akis: sahte KISISEL'de ilan no yok). Ikinci commit (307822e) ikisini duzeltti, uzaga push yoktu. Kural ihlali
  (FAIL varken commit) kabul ediliyor; sonrasinda siparis testlerinin tamami her commit oncesi kosuldu.
- ORTA 2: R-78-3 kaynagi olculmus deger degil, plan (metin_78 KAPALI). Yorum duzeltildi; canli olcum ACIK madde (asagida).
- ORTA 3: YASAK_YAZIM 5 bicimde atlatiliyordu. Sikilastirildi (e14b639): izinli GITHUB_ okuma adlari disinda her GITHUB gecisi, ${!v}, runner
  dosya komutu yollari yasak; 13 bilinen FAIL + 1 bilinen PASS. SHA dondurmasi zaten sonraki degisikligi yakaliyordu.
- DUSUK 4: veri katalogu kapanista yoktu -> sahte_senaryo.json, sahte_kusur.json, etsy_varyasyon_adlari.json eklendi (26 dosya).
- DUSUK 5: "test esitligi denetler" iddiasinin testi yoktu -> eklendi (test_hat_kusursuz D).
- DUSUK 6: is_benzet GitHub'i degil kendi modelini sinar (needs / if / always kurali yeniden yazilmis; bilinmeyen if bicimi hata). Kabul;
  gercek kosu kaniti CI'da degil (siparis_v2 dispatch yok).
- DUSUK 7: yakalanmayan kusurda Merkez artik gorsel kanit gormez (R-84-3'un amaci). Kabul.
- DUSUK 8: iz adimi jq'ya baglandi (receipt_log_kapi R0 Python okumayi reddediyor); jq yoksa iz "yok" basilir, kosu kosu_sil ile silinemez
  (fail-closed: yanlis silme yok). Ubuntu runner'da jq var.
- DUSUK 9: eski testlerdeki sahte receipt 900000001 (9 hane) CLAUDE.md bicimiyle (900000000N) tam uymuyor; bu isde eklenmedi, degistirilmedi.
Ikinci tur yapilmadi: inceleme sonrasi degisiklikler yalniz test (YASAK_YAZIM, kapanis, esitlik testi) ve yorum; testle kanitlandi
(KALITE KURALLARI 6). Etsy'ye yazan yol yok.

## Kapatilamayan / acik

- R-78-3 canli dogrulama ACIK: 78 poster ilaninda "Your message" max_allowed_characters canli degeri bu isde olculmedi. Kaynak var:
  Drive envanter_47238527815/ENVANTER.csv `kisisel_ayrinti` (soru basina `azami`; 9.8 MB, bu oturumda okunamadi). Merkez okusun; 35'ten
  farkliysa MESAJ_AZAMI ayri kararla degisir. Kural bugun fail-closed (siparis DURUR, sessizce kesilmez).
- R-84-2 varsayimi: "sirlar is basinda runner'a iner" resmi belgeyle dogrulanmadi; ayri is ile cozum varsayim yanlis olsa da guvenli tarafta.
- Firsat (kanitli, uygulanmadi): isim alanlari icin Etsy plani 11 harf (metin_78.py:172-173) ama siparis_v2_girdi isim uzunlugunu
  denetlemiyor (motor isim kapisina birakiliyor). Ayri karar.

## CI

- 7351220 (PR #86 ilk basi): ai-beyan-test 47495837016 success, hat-o1-test 47495836975 success, hat-o2-test 47495837031 success, hat-o3-test 47495837007 success (kaynak: GitHub API actions/runs). hat-o3 test_hat_kusursuz'u, hat-o2 tam is test_kusur_kapi'yi (R-84-3), ai-beyan test_ilan_hat_bagi / test_kapi_a / test_siparis_v2_girdi / test_receipt_log_kapi'yi kosar.
- Bu rapor commit'inin CI'i PR aciklamasinda.
- Yerel (ag kapali, temiz kopya / tam gecmisli klon): siparis_onizle testlerinin tamami PASS; test_kusur_kapi rc 0 (373 PASS), test_kapi_a 0 FAIL (tam boy, tepe RSS 6063 MB).
- PR merge EDILMEDI (Serdar).
