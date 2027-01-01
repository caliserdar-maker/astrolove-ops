# Bütün mağazanın kapağı (magaza-kapak.yml)

Yayındaki ilanların 1. görselini ve onun alt metnini değiştirir. Başka alana yazma yolu yoktur; tek istisna: renk seçimiyle görsel bağı kapağa bağlıysa ya da yazımda düşerse aynı bağ yeniden kurulur.

- Karar: Serdar 1 Oca 2027 11:03 TR, bütün ilanlar. **Etsy'ye yazım ayrı onaydır:** kapaklar Serdar'a gösterilir, "evet" + her yazım koşusunda GitHub onayı.
- Araç `scripts/etsy/magaza_kapak.py`, test `test_magaza_kapak.py`. Kodda plan yoktur: hangi kapağın yazılacağı Drive'daki listedir, yazan koşu o listenin özetini ister. Yeni kapak grubu için main'e kayıt gerekmez.

## Girdi

Drive `ASTROLOVE/TEMP/MAGAZA_KAPAK/GRUP_<ad>/`: `LISTE.json` ve kapaklar, tek tek ya da zip içinde (`<ilan no>.jpg`, 2000 x 2000, 10 MB altı). Var olan klasörün üstüne yazılmaz, yeni grup açılır.

`LISTE.json`: `[{"ilan": "4647...", "ad": "...", "alt": "İngilizce alt metin", "sha256": "..."}]`. Sıra = yazım sırası (en çok görülen başta). Alt metin bugünkünden farklı olmalı: aynıysa kapak elle eklenmiş sayılır ve atlanır.

**Elle yüklenmiş kapağın üstüne yazmak** (yalnız Serdar o ilanlar için açıkça isteyince): satıra `"ustune": <görsel no>` eklenir. Araç yalnız kuru koşuda kaydedilen ve yazımdan hemen önce hâlâ duran o numaranın üstüne yazar; kapak bu arada yine değiştiyse atlar. Numara elle yazılmaz: kuru koşunun `PLAN.json`'undan (`elle: true`, `no`) alınır, önce `TABLO_*.jpg`'de bugünkü kapağın bizim önceki kapağımız olduğuna gözle bakılır. Numaralı liste yeni klasöre konur, onunla yeniden kuru koşulur. Bu satır elle yenilenmiş ve "alt metin zaten listedeki" atlamalarını yalnız o numara için aşar; elle yüklenmemiş kapakta etkisizdir. "kapak elle degismis" diye atlanan ilanı (kayıttan SONRA değişmiş) aşmaz. Geri alınan ilanın numarası değişir: yeniden yazmak için yeni kuru ve yeni numara gerekir.

## Koşu adımları (sırayı Merkez verir)

| # | mod | girdiler | Onay | Ne olur |
|---|---|---|---|---|
| 1 | kuru | grup | Yok | Okur: bugünkü kapak, renk bağı, yedekler. `PLAN.json`: atlanacaklar, deneme ilanları, liste özeti, istek tahmini; `TABLO_*.jpg`: bugünkü ve yeni kapak yan yana |
| 2 | deneme | grup, liste_sha, KAPAK_YAZ | Serdar + GitHub | 1 indirilebilir + 1 renk bağlı ilan (listede en az görülenler), bütün uçlar önce ve sonra tam okunur. Canlı sayfalara gözle bakılır |
| 3 | kalan | grup, liste_sha, KAPAK_YAZ | yeni GitHub onayı | Gerisi, liste sırasıyla |
| 4 | kontrol | grup | Yok | Hepsi yerinde mi; 15 örnek ilanda özellik, dosya ve renk bağı da |

Kuru koşu `grup` boş da açılabilir: yayındaki bütün ilanları kaydeder. Kapaklar elle eklenmeye başlanmadan önce bir kez koşulursa eski kapakların yedeği de alınmış olur.

**Geri dönüş:** mod `geri`, ilan `no,no` ya da `hepsi`, KAPAK_GERI + GitHub onayı. Yalnız bu aracın yazdığı kapaklar. Eski kapak Etsy'nin kendi kopyasıdır (`ESKI/`), yüklediğimiz asıl dosya değil.

**Yarıda kalırsa:** aynı girdiyle yeni koşu (yeni onay). Biten ilana yeniden yazmaz; yüklenip doğrulanamayan kapağı yeniden yüklemeden tamamlar.

## Hak

İlan başına 3 istek: hemen önce tekil okuma, yükleme, tekil geri okuma. Renk bağı olanda 5, bağ yeniden kurulursa 7. Deneme ilanında +14. Kuru: 100 ilan başına 2 + seçenekli ilan başına 1 + en çok 45 (örnekler) + 4 (ilan listesi). Kontrol: 100 ilan başına 2 + ~40. Sahte mağazada sayıldı, canlıda ölçülmedi. Her ilandan önce en az 50 hak aranır; yetmezse yarım ilan bırakmadan durur.

Koşarken okunmayan iki alan: özellikler ve indirme dosyaları (toplu ucu yok, ilan başına +4 istek). Deneme ilanlarında tam, sonda 15 örnekte okunur (Merkez 1 Oca 11:06).

## Atlanan ve durduran

- Atlanır, rapora yazılır: elle değişmiş kapak (numarası kayıttaki değil, alt metni zaten yenisi ya da 1 Oca 2027 11:00 TR'den sonra yüklenmiş) ya da renk bağı, yayında olmayan ilan, başka aracın yarım işi olan ilan; `geri`de eski alt metni yasak söz içeren ilan (kuru koşu `geri_alinamaz` diye listeler).
- Satışla değişen adet durdurmaz.
- Durdurur: yazımdan sonra kapak dışında bir alan değişmişse, yükleme doğrulanamıyorsa, renk bağı kurulamıyorsa, liste ya da dosya özeti tutmuyorsa.

## Yazımdan sonra

- **Poster ve çift dijital metni** (`ceviri-guncelle`): koşu, yeni numaraları `KAYIT.json`'dan kendisi alır (`kapak_kayit_ekle.py`; yalnız yerel kopyaya ekler). Koşudan önce yeni kapakların üstündeki yazı bir kez okutulup main'e konur: `gorsel_yazi_oku.py --koyu <kapak klasörü>` → `data/ilan_kapisi/gorsel_yazi.json`. Kaydı ya da yazısı olmayan kapakta ilan kapısı durdurur. Kapı kapağın doğru ilanın kapağı olduğuna bakmaz; buna kapak yazılmadan önce bakılır (okunan yazıda ilanın burç adları ve yasak söz).
- **Elle değişen ya da `geri` ile eskisine dönen kapak** (geri alınanın numarası da yenidir): `MAGAZA_KAPAK/ELLE.json` `{ilan: {"no": görsel no, "sha256": onaylı kapak dosyasının özeti}}`; canlı kapağın o dosya olduğu görüldükten sonra hazırlanır; dosyanın yazısı da okunmuş olmalı.
- **Galeri, film ve kapak-hediye** araçları eski kapağı bekler: planları yeni kapağa göre kurulmadan koşulmaz. Yeni numaralar Drive'daki `CIFT_POSTER/DURUM`'a yazılmaz: `cift-poster-toplu` tanımadığı kapakta durur, numarayı orada bulsaydı eski kapağı geri yazardı.
- `anlasilir-metin` is=metin ve is=dosya durmaz (test_magaza_kapak ve test_anlasilir_metin'de denendi).

`KAYIT.json` bu işin tek kaydıdır, silinmez. Kaybolursa koşu başlamaz (`KAYIT_VAR.txt`); numaralar koşu çıktılarındaki `RAPOR.json` ve logdaki `KAYIT` satırlarından elle kurulur.
