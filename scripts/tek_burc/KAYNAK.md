# scripts/tek_burc: kaynaklar

Uretici `tek_burc.py`, laptop prototipi `tek_burc_20261218/tb2.py` mantigini aynen tasir (esikler, yumusat on adimi, doku_esle x2,
j kapisi, bilinen FAIL kontrolleri). main'de olmayan bagimliliklar bu klasore kopyalandi; her kopyanin basinda kaynak yolu ve degisen satirlar yazili.

| Dosya | Kaynak | Degisen |
|---|---|---|
| `altin_ortak.py` | laptop `u2/kart/altin_ortak.py` (main'de yok) | sabit yollar kaldirildi (`ayarla(md, onb)`); font `layout_engine=BASIC` (yerel tb2 ortaminda raqm kapali idi) |
| `doku_kapi.py` | U2 yerel izlenmeyen `scripts/yildiz/doku_kapi.py` | yalniz `doku_esle` importu bu klasore baglandi |
| `eclips_oge.py` | U2 yerel izlenmeyen `scripts/yildiz/eclips.py` | yalniz `eclips_kaynak()` + `eclips_oge()` aynen alindi |
| `doku_esle.py` | main 187a068 `scripts/siparis_onizle/halka_yama/doku_esle.py` (git blob d5fe318) | BAYT BAYT ayni; test blob'u dogrular |

`doku_esle.py` neden kopya: main'deki surum PR #200 ile degisti (`_taban` kalkti, yontem B1). tb2 eski surumle olculdu; ayni sonuc icin o surum gerekir.
main surumune gecis ayri karar ve yeniden olcum ister.

Main'den dogrudan kullanilan: `scripts/ay_takvim/ay_takvim_ornek.py`, `assets/fonts/Montserrat[wght].ttf`, `assets/fonts/Cinzel.ttf`.
Motor: siparis-gpt `motor_gpt` (MOTOR_SHA 6da763a; is akisi sparse checkout). Semboller: Drive ANA_SEMBOL78_KATMAN (salt okuma, yalniz 12 cift).
Testler: `python3 scripts/tek_burc/test_tek_burc.py` (hafif; gorsel uretmez, ag kapali).
