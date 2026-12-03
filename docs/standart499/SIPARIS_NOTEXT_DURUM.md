# No Names siparisi: mesajsiz (_NoText), DURUM (3 Ara 2026 15:00 TR; dispatch YOK)

## Ornek (sentetik, icerik siparisle ayni)
Kosu 47100128646. Gizli Drive:
- 600 px: `OFIS/GALERI_YENI_ALTIN/NOTEXT_ORNEK/47100128646/Y600/ORNEK_Y600_AstroLoveArt_Aquarius_Pisces_8x10.jpg`
- 300 px: `OFIS/GALERI_YENI_ALTIN/NOTEXT_ORNEK/47100128646/Y300/ORNEK_Y300_AstroLoveArt_Aquarius_Pisces_8x10.jpg`
- Iki klasorde de `_Preview.jpg` var.
- Yan yana gorsel (<= 1200 px): dal `docs/standart499/NOTEXT_ORNEK_47098501911/ORNEK_Y600_Y300_yanyana.jpg`. Ayni yerlesim; ilk kosu, b_bosluk kapisi oncesi.

Kapilar (iki secenekte de):
- a b c d e g h i PASS. a: ana_ort 0.472. c: ara 600/600 ve 300/300 = b_bosluk.
- d: isim / mesaj kutusu altin 0.0. Mesajli kontrolde mesaj kutusu orani 1.06 (kosu 47098501911 M600).
- Kesit: 2 bant, sonsuz ortada; girdi, kirmizi nokta, onizleme PASS; halka 00.

Yerlesim (inceleme ORTA 1, Serdar karari):
- Satir merkezi = (blok alti + (10800 - cember ustu)) / 2; mesajli B'ye gore 116 px asagi.
- Icerik ust bosluk 1544, alt bosluk 2713 px (2:3). Icerik sayfa merkezinin 585 px ustunde.
- Ana sembol ve cember kapi a nedeniyle sabit.

## Kod
- Ilgili satirlar (dal siparis-notext): `halka_yama/siparis_uret.py` (MESAJ_SATIRI blogu) ve `siparis-yardimci.yml` (mesaj_satiri / b_bosluk girdileri, _NoText). Once kodda boyle bir secenek yoktu; tagline her zaman sablona giriyordu (`halka_yama/siparis_uret.py:31`).
- PR #72: https://github.com/caliserdar-maker/astrolove-ops/pull/72 (head a7974a13, CI 47100124743 success).

## Serdar Merge + oturum ici onaydan sonra dispatch
1. Etsy okumasi: dunku OKUMA klasoru yeniden kullanilir. siparis_v2 en yeni `OKUMA_*`'yi okur; yeni okuma istenirse `siparis-kisisel-oku`.
2. `siparis_v2` tani=AQUARIUS_PISCES:8x10, format="Digital, No Names", isim_duzen=B, mesaj_satiri=yok:
   - b_bosluk bos (600);
   - b_bosluk 300.
3. Cikti: gizli `ASTROLOVE/SIPARIS/<siparis no>/V2_<kosu>/` (yeni klasor, eskiler silinmez).
   - `AstroLoveArt_Aquarius_Pisces_Midnight_Blue_8x10_NoText.jpg` + `_NoText_Preview.jpg` + `KESIT_1x1_..._NoText.jpg`
4. Kosu kayitlari silinir, 404 dogrulanir.

Not: gecici `notext-ornek` dali silinemiyor (oturum 403); Serdar GitHub'dan siler. Ornek kosu kayitlari is bitince silinir.
