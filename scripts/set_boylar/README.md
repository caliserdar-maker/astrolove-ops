# set_boylar (18 Ara 2026)

Set of 2 ve 3'lü set için yeni boylar, fiyat merdiveni ve büyük boy burç işaretleri.
Kararlar: KARARLAR_20261218_55 ve _56. Rapor: Drive OFIS `RAPOR_SET_BOYLAR_20261218.md`.

Hiçbir betik Etsy'ye ya da Printify'a yazmaz.

| Betik | İş |
|---|---|
| `printify_poster_oku.py ANAHTAR_DOSYASI CIKTI` | Printify poster kataloğunu yalnız GET ile okur (izin listesi). Okunan veri: blueprint'ler, sağlayıcılar, varyantlar ve kargo. Anahtar dosyadan okunur; ekrana basılmaz, diske yazılmaz. |
| `set_fiyat.py VERI CIKTI.json` | Her boy × bölge için izinli mat sağlayıcılardan rotayı seçer (ABD'de önce Today's Graphics, sonra Roma; en ucuz alternatif ayrıca yazılır) ve bize kalanı hesaplar (0,176 formülü). Set kargosu: eşleşen profillerin en pahalısı, ilk kalem + ek kalem. Ayrıca Offsite satışında kalanı, %20 kuponlu kalanı, başa baş ROAS'ı ve kargo ücreti önerisini çıkarır. |
| `rapor_tablo.py SET_FIYAT.json` | Rapor tablolarını markdown olarak üretir. |
| `isaret_hr.py --kaynak DIR --sembol ANA.png --cikti DIR [--hedef_h 2100]` | 12 tek burç işaretini yüksek çözünürlüğe taşır (AI yok). Biçim: kontur izi + yumuşatma. Gölge: eski işaretten. Altın renk ve gren: özgün sembolden. Gölge kenar bandında iç yüzeyden izdüşürülür (iç köşe tepelerinde söndürülür), sırt basamakları teğet boyunca yumuşatılır. Ton 7 düğümlü eğimi sınırlı eşleme. Kapı: IoU ≥ 0,97, sembolle dE00 ≤ 2, |dL p10| ve |dL p90| ≤ 2, gren oranı 1 ± 0,05. |
| `set_yerlesim.py ZEMIN ISARET_DIR ANA CIKTI` | Set of 2 ve 3'lü set panellerini 4:5, 3:4, 2:3 ve A oranlarında üretir. Ayrıca 24x36 boyunda 300 dpi işaret kırpımı çıkarır. |
| `pano.py ESKI YENI CIKTI` | Önce/sonra panosunu tam boy kırpımlarla üretir. |

Bellek: `isaret_hr.py` bir işaret için ~1 GB kullanır ve renk dönüşümünü parça parça yapar.
