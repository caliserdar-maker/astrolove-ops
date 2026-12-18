# YAYIN KILIDI (serdar-yayin)

Karar: Serdar 18 Ara 2026 (KARARLAR_20261218_72): Serdar GitHub uygulamasindan onay vermeden hicbir ilan yayina cikmaz.
Uygulama: Merkez KARARLAR_20261218_75, PR #201.

## Ne korunur

- GitHub environment `serdar-yayin`: gerekli onaylayici yalniz depo sahibi (Serdar), `prevent_self_review` false, bekleme 0,
  dagitim dali yalniz `main`, yonetici atlatmasi kapali (`can_admins_bypass` false).
- Ilani yayina alabilen her is akisi bu ortama baglidir:
  - u2-ilan-yazici.yml: `yayin` job'u ortamin kendisinde.
  - Kapi job'u (`serdar-onay`) ile: dijital77 (etkinlestir-hepsi), pod-night, pod-night2, pod-desc-update, pod-listing-update,
    pod-listing-create (22 Eki'den beri kapali), etsy-listing-update, pod-crosslink, pod-inventory-update, pod-xsell, wp-listing-activate.
    Yalniz yazim modu (apply / dry_run=false / etkinlestir-hepsi) onay ister; kuru deneme onaysiz kosar.
- Neden taslaga yazan akislar da: Etsy updateListing bir TASLAGI yayina alir (7 Eyl 2026 olcumu, 72 taslak). Canli state
  korumasi olmadan updateListing yazan betik taslagi yayina alabilir.
- Denetim: `python3 scripts/etsy/u2_env_koruma.py --is-akisi-kok .` (CI: ai-beyan-test v2-test, `test_yayin_kilidi.py`).
  Yayina alabilen betigi (state=active yazan ya da korumasiz / taslak hedefli updateListing yazan) kosan her job korumali
  olmali; degilse CI kirmizi. Yeni boyle bir betik ya da is akisi eklenince kapi sablonu (`u2_env_koruma.kapi_job_metni`,
  `onay_sonucu_metni`) birebir eklenir.

## Isletim kurallari

1. **Yazim modu yalniz Serdar onaya hazirken tetiklenir.** Onay bekleyen kosu Etsy kilidinde (`kilit_bekle.py`) aktif sayilir
   (`waiting`): kendisinden sonra baslayan tum Etsy kosulari onu bekler (en cok 120 dk, sonra is yapmadan FAIL).
2. **Onay gecikirse kosu Reject edilir** (Serdar GitHub uygulamasindan "Reject"; ya da kosu iptal edilir). Bekleyen yazim
   kosusu birakilmaz. (kilit_bekle'nin `waiting` kosuyu beklemesi ayri istir, bu belgede cozulmez.)
3. **Onayi yalniz Serdar verir, GitHub uygulamasindan.** Hicbir oturum `pending_deployments` (API, gh, tarayici) ile onay
   vermez, reddetme disinda bekleyen dagitima dokunmaz.
4. **Yeniden kosu:** "Re-run failed jobs" ya da tek job yeniden kosusu onceki denemenin onayini kullanamaz: yazan job'un ilk
   adimi kapinin bu denemede (`github.run_attempt`) onaylandigini dogrular, tutmazsa DUR. Yeniden yazim icin "Re-run all jobs"
   (kapi yeniden kosar, Serdar'a yeniden onay sorulur) ya da yeni kosu.
5. Ortam ayari (onaylayici, dal politikasi, admin atlatmasi) yalniz Serdar onayiyla degisir; gevsetilmez.
