# RAPOR KART78: DUR (29 Kas; bagimsiz inceleme 2. tur yeni YUKSEK, KALITE 6)

Kosu YOK, main YOK, Etsy YOK. Kod dalda: standart-499-ornek 921ec2b0 (kart78.py + galeri-yeni-altin.yml). Yerel testler PASS (k1, k2, u3 loglari).

## YUKSEK (dogrulandi)
"Canli" galeri yedegi P1G'den ONCE. Yedek secimi ">= 10 gorselli en yeni damga" her ilanda 20261106_090016'ya duser:
- Kanit: D6 kosusunun 6/6 HAZIRLA json'u `yedek_damga` 20261106_090016 (docs/standart499/kosu_*). Inceleme Drive listesi: daha yeni
  5 yedek damgasinda (20261106_115620 ... 20261125_094840) gorsel yok; 090016 dosyalari 09:04-09:09, P1G_W05 klasoru 09:23
  (p1g-w05-uret.yml bu yedegi GIRDI alir).
- Sonuc: kart78'in "canli r5 P1G / V11" olcusu 6 Kas sabahini olcer; P1G yuklenen ~7 ilan da V11 cikar. Yerel test zayif
  (sahte yedek gercekte bos olan 20261125_094840'a kuruldu).
- D icin de gecerli: D'nin canli eslesme kapisi ayni 6 Kas yedegini kullanir (6 Kas sonrasi galeri yazimlarini gormez; olculmedi).

## ORTA (duzeltilecek)
2. Girdi eksikse (V11 dosyasi, W03 tabani) cift icin hic kart uretilmiyor; W02 / W05 de kayboluyor. Dogrusu: yalniz ilgili kart DUR / BEKLIYOR.
3. `w03_kosu` tek kosu no'su; D77 parcali kosularini tasimaz. Taban D SONUC (PASS) ve W03 sha kontrolu olmadan aliniyor.
4. W03 kapisi "V11 = canli r3": Merkez D galerisini once yuklerse 77 ciftte yanlis DUR. Canli r3 = V11 ya da = D tabani kabul edilmeli.
5. W02 r2 / W05 r5 canli eslesmesi ve W03 alt not kapisi gercek veride olculmedi (zayif test, KALITE 4). Once CL + birkac ciftle olcum.
6. Sahte V11 W03 / W05 gercek V11 kartlarini temsil etmiyor (zayif test).

## DUSUK
7. Canli V11 olan ilanda yeni W05, 02 blogunu da (P1-G onay metni) degistirir; Serdar 29 Kas onayi yalniz 01 metni. Karar gerekli.
8. P1G ve V11 ikisi birden gecerse sessizce P1G; "belirsiz" DUR olmali.
9. CL (onayli bayt capasi) her kart78 kosusunda zorunlu olmali.
10-13. DUR satirinda olcu eksik; ORTAK girdi bagimliligi; W03_BEKLIYOR kosuyu yesil bitirir; D ozet sutunu islenmeyenleri de kapsar.

## Oneri (Serdar karari)
A) Taze canli yedek: galeri-v11-yedek-oku (Etsy SALT OKUMA, kilitli, 78 ilan) + galeri-v11-yedek-indir (Etsy yok). Sonra kart78 ve D,
   kullanilan yedek damgasi her ciftte rapora yazilarak; damga son galeri yaziminden eskiyse DUR.
B) 2-13 duzeltmeleri + CL ve birkac ciftle gercek veride olcum; sonra 78.
C) Bulgu 7: canli W05'i V11 olan ilanlarda yeni kart 01 + 02 degisikligini birlikte tasisin mi?
