# YAYIN KILIDI (serdar-yayin)

Karar: Serdar 18 Ara 2026 (KARARLAR_20261218_72): Serdar GitHub uygulamasindan onay vermeden hicbir ilan yayina cikmaz.
Uygulama: Merkez KARARLAR_20261218_75, PR #201 (inceleme I3, I4).

## Ne korunur

- GitHub environment `serdar-yayin`: gerekli onaylayici yalniz depo sahibi (Serdar), `prevent_self_review` false, bekleme 0,
  dagitim dali yalniz `main`, yonetici atlatmasi kapali (`can_admins_bypass` false). Kapi adimi (`u2_env_koruma.dogrula`) bu
  dort sarti her kosuda canli okur; biri gevserse (baska onaylayici, admin atlatmasi, dal politikasi) yazim yok.
- **main'deki** is akisi dosyalarinda ilani yayina alabilen her job bu ortama baglidir:
  - u2-ilan-yazici.yml: `yayin` job'u ortamin kendisinde; girdi kapisi yayin modunu yalniz `refs/heads/main`'de gecirir.
  - Kapi job'u (`serdar-onay`) ile 13 is akisi: dijital77 (etkinlestir-hepsi + DIJITAL77_YAYIN), pod-night, pod-night2,
    pod-desc-update, pod-desc-set, pod-listing-update, pod-listing-create (22 Eki'den beri kapali), etsy-listing-update,
    pod-crosslink, pod-inventory-update, pod-xsell, wp-listing-activate, seo51 (yalniz geri + GERIAL). Yalniz yazim modu
    (apply + confirm=CANLI / dry_run=false / etkinlestir-hepsi / geri) onay ister; kuru deneme onaysiz kosar; confirm yanlissa
    onay sorulmaz, is akisinin girdi kapisi DUR verir. pod-crosslink ve pod-xsell'de apply varsayilani false.
  - Yazan job'un ilk adimi yazim modunda uc sey ister: kapi success, kapinin deneme no'su = kosunun deneme no'su, ref = refs/heads/main.
- Neden taslaga yazan akislar da: Etsy updateListing bir TASLAGI yayina alir (7 Eyl 2026 olcumu, 72 taslak). Canli state
  korumasi olmadan updateListing yazan betik taslagi yayina alabilir. Koruma sayilan: ayni fonksiyonda yazimdan ONCE gelen state
  denetimi (ya da yazimi iceren `state == "active"` dali) veya cagiran / yardimci fonksiyondaki denetim. Bayrakla atlatilabilen
  koruma (`and not <bayrak>`, or. pod_desc_set `--allow-draft`) ve ayni fonksiyonda yazimdan SONRA gelen denetim koruma sayilmaz.
- Denetim: `python3 scripts/etsy/u2_env_koruma.py --is-akisi-kok .` (CI: ai-beyan-test v2-test, `test_yayin_kilidi.py`).
  Yayina alabilen betigi kosan her job korumali olmali; degilse CI kirmizi. Yeni boyle bir betik ya da is akisi eklenince kapi
  sablonu (`u2_env_koruma.kapi_job_metni`, `onay_sonucu_metni`) birebir eklenir.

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
