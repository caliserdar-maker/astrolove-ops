# set_boylar (18 Ara 2026)

Set of 2 ve 3'lü set için yeni boylar, fiyat merdiveni ve büyük boy burç işaretleri.
Kararlar: KARARLAR_20261218_55, _56 ve _62 (set fiyatları 10 USD yukarı: ikili 8x10 49,99 … 24x36 99,99; üçlü 59,99 … 109,99). Rapor: Drive OFIS `RAPOR_SET_BOYLAR_20261218.md`.

Hiçbir betik Etsy'ye ya da Printify'a yazmaz.

| Betik | İş |
|---|---|
| `printify_poster_oku.py ANAHTAR_DOSYASI CIKTI` | Printify poster kataloğunu yalnız GET ile okur (izin listesi). Okunan veri: blueprint'ler, sağlayıcılar, varyantlar ve kargo. Anahtar dosyadan okunur; ekrana basılmaz, diske yazılmaz. |
| `set_fiyat.py VERI CIKTI.json` | Her boy × bölge için izinli mat sağlayıcılardan rotayı seçer (ABD'de önce Today's Graphics, sonra Roma; en ucuz alternatif ayrıca yazılır) ve bize kalanı hesaplar (0,176 formülü). Set kargosu: eşleşen profillerin en pahalısı, ilk kalem + ek kalem. Ayrıca Offsite satışında kalanı, başa baş ROAS'ı (kupon yok, KARARLAR_20261218_62) ve kargo ücreti önerisini çıkarır. |
| `rapor_tablo.py SET_FIYAT.json` | Rapor tablolarını markdown olarak üretir. |
| `isaret_hr.py --kaynak DIR --sembol ANA.png --cikti DIR [--hedef_h 2100]` | 12 tek burç işaretini yüksek çözünürlüğe taşır (AI yok). Biçim: kontur izi + iki ölçekli yumuşatma (düz kenarda geniş ölçek dalgayı siler, eğri ve köşede dar ölçek/ham kontur; sivri uç algısı yumuşatılmış konturda). Kenar 4 kat ince ızgarada çizilip alan ortalamasıyla küçültülür (`KAPLAMA_SS`; OpenCV LINE_AA kenarı tam piksele oturtup az eğimli kenarda basamak yapıyordu). Gölge: eski işaretten; kenar bandında iç yüzeyden izdüşürülür (iç köşe tepelerinde söndürülür), sırt basamakları teğet boyunca, gövde izleri kontura paralel akış ortalamasıyla (renk ağırlıklı) silinir. Eski parlama halesi alınmaz (`HALE=yok`). Altın renk ve gren: özgün sembolden; ton 7 düğümlü eğimi sınırlı eşleme. Kapı: IoU ≥ 0,97, sembolle dE00 ≤ 2, |dL p10| ve |dL p90| ≤ 2, gren oranı 1 ± 0,05. |
| `akis.py` | Ortak akış kodu: mesafe dönüşümünden kontura paralel teğet alanı ve teğet boyunca (renk ağırlıklı) akış ortalaması. |
| `isaret_kapi.py DIR [--burc ...] [--yaz] [--harita DIR]` | İkinci kapı, lacivert zemin (2,14,57) üstünde: kenar halkası (1,5-4 px dışarıda dE00 > 3 oranı ≤ 0,05), hale (8-40 px dışarıda alfa ≤ 0,01), gövde lekesi (akış boyunca sapma > 0,5 binde ≤ 40), kenar pürüzü (alt piksel konturun Savitzky-Golay eğrisinden dik sapması p99 ≤ 0,25 px, köşe hariç). `--yaz` sonucu işaretin JSON'una ekler. Düzeltme öncesi işaretlerde 12/12 KALDI (bilinen FAIL). |
| `set_yerlesim.py ZEMIN ISARET_DIR ANA CIKTI` | Set of 2 ve 3'lü set panellerini 4:5, 3:4, 2:3 ve A oranlarında üretir. Ayrıca 24x36 boyunda 300 dpi işaret kırpımı çıkarır. |
| `pano.py ESKI YENI CIKTI [ETIKET] [ONEK]` | Önce/sonra panosunu tam boy kırpımlarla üretir. |
| `pano_yerlesim.py [YERLESIM_DIR]` | 4 oranda ikili ve üçlü set panellerini tek panoda yan yana gösterir (`PANO_YERLESIM_ORANLAR.jpg`). |
| `pano_kenar.py ISARET_DIR CIKTI` | Her işaretin en kötü kenar ve gövde penceresini 1:1 (500 px) lacivert zeminde gösteren pano. |

Bellek: `isaret_hr.py` bir işaret için ~1 GB kullanır ve renk dönüşümünü parça parça yapar.
