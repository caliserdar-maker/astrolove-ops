#!/usr/bin/env bash
# Yeni tasarim siparis akisi (23 Ara 2026; Etsy'ye ve basiciya hicbir sey gondermez; cagiran siparis.sh).
# Kullanim: hat.sh KISISEL.json IS_DIZINI
# Siparis (KISISEL.json) -> girdi kapisi -> tasarim paketi + yalniz bu ciftin cizimleri (Drive) -> uretim -> cikti kapisi -> ozel Drive klasoru.
# Kapilardan biri gecmezse Drive'a HICBIR dosya yazilmaz, cikis 1 (siparis bilgisi belirsiz: 2, Drive baglantisi: 3, yeniden denenebilir). Ekrana isim / mesaj / siparis no yazilmaz.
# Ortam: PAKET_UZAK (tasarim_paketi.tar.xz yolu), PAKET_SHA, ALTIN_UZAK + ALTIN_SHA (yeni altin paketi; yalniz istek "altin": 2 ise indirilir), TEKDIJITAL_UZAK + TEKDIJITAL_SHA (tek burc dijital ilani: zemin araci + kilavuz), SEMBOL78_UZAK, SEMBOL12_UZAK, DUZELTME_UZAK + DUZELTILEN (duzeltilmis cift cizimleri: kayipsiz webp klasoru ve cift adlari; bunlar SEMBOL78_UZAK yerine oradan gelir), CIKTI_UZAK (kosuya ozel, bos klasor), PY
set -euo pipefail
K=$(realpath "$1"); D="$2"; S="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; PY="${PY:-python3}"
for v in PAKET_UZAK PAKET_SHA ALTIN_UZAK ALTIN_SHA SEMBOL78_UZAK SEMBOL12_UZAK DUZELTME_UZAK CIKTI_UZAK; do [ -n "${!v:-}" ] || { echo "::error::$v bos"; exit 1; }; done
umask 077; mkdir -p "$D"; D=$(realpath "$D")
[ -z "$(ls -A "$D")" ] || { echo "::error::is dizini bos degil"; exit 1; }
"$PY" "$S/girdi.py" "$K" "$D/istek.json" || { echo "::error title=GIRDI::siparis bilgisi belirsiz ya da kural disi: URETILMEDI"; exit 2; }
CIZIM=$("$PY" -c 'import json,sys;sys.path.insert(0,sys.argv[2]);import girdi;[print(*x) for x in girdi.cizimler(json.load(open(sys.argv[1]))["cift"])]' "$D/istek.json" "$S")
S78=$(sed -n 1p <<< "$CIZIM"); S12=$(sed -n 2p <<< "$CIZIM")
[[ "$S78" =~ ^[A-Z]+_[A-Z]+(\ [A-Z]+_[A-Z]+){0,11}$ && "$S12" =~ ^[A-Z]+(\ [A-Z]+)?$ ]] || { echo "::error::cizim listesi"; exit 1; }
rclone copyto "$PAKET_UZAK" "$D/paket.tar.xz" -q || { echo "::error title=PAKET::tasarim paketi indirilemedi"; exit 3; }
echo "$PAKET_SHA  $D/paket.tar.xz" | sha256sum -c --status - || { echo "::error title=PAKET::tasarim paketi onayli surum degil: URETILMEDI"; exit 1; }
mkdir -p "$D/tasarim/semboller78" "$D/tasarim/semboller12"
tar -C "$D/tasarim" -xJf "$D/paket.tar.xz" || { echo "::error title=PAKET::tasarim paketi acilamadi"; exit 1; }
if [ "$("$PY" -c 'import json,sys;print(json.load(open(sys.argv[1]))["altin"])' "$D/istek.json")" != 1 ]; then
  rclone copyto "$ALTIN_UZAK" "$D/altin.tar.xz" -q || { echo "::error title=PAKET::yeni altin paketi indirilemedi"; exit 3; }
  echo "$ALTIN_SHA  $D/altin.tar.xz" | sha256sum -c --status - || { echo "::error title=PAKET::yeni altin paketi onayli surum degil: URETILMEDI"; exit 1; }
  tar -C "$D/tasarim" -xJf "$D/altin.tar.xz" || { echo "::error title=PAKET::yeni altin paketi acilamadi"; exit 1; }
fi
cizim_yok() { echo "::error title=CIZIM::$1 cizimi Drive'da yok ya da indirilemedi: URETILMEDI"; exit 3; }
for c in $S78; do
  if [[ " ${DUZELTILEN:-} " == *" $c "* ]]; then           # uret.py acilan cizimin piksellerini paketteki ozetle denetler
    { rclone copyto "$DUZELTME_UZAK/${c}_ana.webp" "$D/$c.webp" -q \
      && "$PY" -c 'import sys;from PIL import Image;Image.open(sys.argv[1]).save(sys.argv[2],compress_level=1)' "$D/$c.webp" "$D/tasarim/semboller78/${c}_ana.png"; } || cizim_yok "$c"
  else
    rclone copyto "$SEMBOL78_UZAK/${c}_ana.png" "$D/tasarim/semboller78/${c}_ana.png" -q || cizim_yok "$c"
  fi
done
for b in $S12; do rclone copyto "$SEMBOL12_UZAK/$b.png" "$D/tasarim/semboller12/$b.png" -q || cizim_yok "$b"; done
URUN=$("$PY" -c 'import json,sys;print(json.load(open(sys.argv[1])).get("urun",""))' "$D/istek.json")
PAKET_MI=$("$PY" -c 'import json,sys;i=json.load(open(sys.argv[1]));print(int("_" not in i["cift"] and i["teslim"]=="dijital"))' "$D/istek.json")
if [ -n "$URUN" ]; then                                   # kisiye ozel dijital urun (ozel.py): urunun kendi dondurulmus uretim paketi
  "$PY" "$S/ozel_uret.py" --maske "$D/istek.json"
  "$PY" "$S/ozel_uret.py" --paket "$URUN" > "$D/paketler" || { echo "::error title=PAKET::urun paketi listede yok"; exit 1; }
  while read -r uzak sha <&3; do
    rm -f "$D/urun.tar.xz"; rclone copyto "$uzak" "$D/urun.tar.xz" -q || { echo "::error title=PAKET::urun paketi indirilemedi"; exit 3; }
    echo "$sha  $D/urun.tar.xz" | sha256sum -c --status - || { echo "::error title=PAKET::urun paketi onayli surum degil: URETILMEDI"; exit 1; }
    "$PY" "$S/ozel_uret.py" --ac "$D/urun.tar.xz" "$D/tasarim" || { echo "::error title=PAKET::urun paketi acilamadi"; exit 1; }
  done 3< "$D/paketler"
  if [ "$("$PY" "$S/ozel_uret.py" --pdf-mi "$URUN")" = 1 ]; then      # PDF: 12 burc simgesinin hepsi + tarayici
    for b in ARIES TAURUS GEMINI CANCER LEO VIRGO LIBRA SCORPIO SAGITTARIUS CAPRICORN AQUARIUS PISCES; do
      [ -f "$D/tasarim/semboller12/$b.png" ] || rclone copyto "$SEMBOL12_UZAK/$b.png" "$D/tasarim/semboller12/$b.png" -q || cizim_yok "$b"
    done
    bash "$S/pdf_ortam.sh" "$D/pdf" || { echo "::error title=PDF::tarayici kurulamadi"; exit 3; }
    export NODE_PATH="$D/pdf/node_modules"
  fi
  if [ "$URUN" = takvim ]; then bash "$S/poppler.sh" || { echo "::error title=PDF::pdftoppm kurulamadi"; exit 3; }; fi
  "$PY" "$S/ozel_uret.py" "$D/istek.json" "$D/tasarim" "$D/cikti"
  "$PY" "$S/ozel_kapi.py" "$D/istek.json" "$D/tasarim" "$D/cikti" "$D/KAPI.json" "$K" || { echo "::error title=KAPI::dosya kontrolu FAIL: teslim klasorune YAZILMADI"; exit 1; }
  "$PY" "$S/ozel_uret.py" --onizleme "$D/istek.json" "$D/cikti"     # kapidan sonra: musteriye gitmez, Serdar'in bakmasi icin
elif [ "$PAKET_MI" = 1 ]; then                               # tek burc DIJITAL: 4 ZIP + kilavuz
  [ -n "${TEKDIJITAL_UZAK:-}" ] && [ -n "${TEKDIJITAL_SHA:-}" ] || { echo "::error::TEKDIJITAL_UZAK / TEKDIJITAL_SHA bos"; exit 1; }
  rclone copyto "$TEKDIJITAL_UZAK" "$D/tekdijital.tar.xz" -q || { echo "::error title=PAKET::tek burc dijital paketi indirilemedi"; exit 3; }
  echo "$TEKDIJITAL_SHA  $D/tekdijital.tar.xz" | sha256sum -c --status - || { echo "::error title=PAKET::tek burc dijital paketi onayli surum degil: URETILMEDI"; exit 1; }
  mkdir "$D/ek"; tar -C "$D/ek" -xJf "$D/tekdijital.tar.xz" || { echo "::error title=PAKET::tek burc dijital paketi acilamadi"; exit 1; }
  "$PY" "$S/tek_dijital_uret.py" "$D/istek.json" "$D/tasarim" "$D/ek" "$D/cikti"
  "$PY" "$S/tek_dijital_kapi.py" "$D/istek.json" "$D/tasarim" "$D/cikti" "$D/ek" "$D/KAPI.json" "$K" || { echo "::error title=KAPI::dosya kontrolu FAIL: teslim klasorune YAZILMADI"; exit 1; }
  "$PY" "$S/tek_dijital_uret.py" --onizleme "$D/cikti"     # kapidan sonra: musteriye gitmez, Serdar'in bakmasi icin
else
  "$PY" "$S/uret.py" "$D/istek.json" "$D/tasarim" "$D/cikti"
  "$PY" "$S/kapi.py" "$K" "$D/cikti" "$D/tasarim" "$D/KAPI.json" || { echo "::error title=KAPI::dosya kontrolu FAIL: teslim klasorune YAZILMADI"; exit 1; }
fi
RC=0; VAR=$(rclone lsf "$CIKTI_UZAK" 2>/dev/null) || RC=$?          # rclone: 3 = klasor yok; baska hata "bos" SAYILMAZ
if { [ "$RC" != 0 ] && [ "$RC" != 3 ]; } || [ -n "$VAR" ]; then echo "::error::hedef klasor bos degil ya da okunamadi: ustune YAZILMADI"; exit 3; fi
cp "$D/KAPI.json" "$D/cikti/KAPI.json"
{ rclone copy "$D/cikti" "$CIKTI_UZAK" -q && rclone check "$D/cikti" "$CIKTI_UZAK" -q; } || { echo "::error title=DRIVE::dosyalar Drive'a eksiksiz yazilamadi"; exit 3; }
echo "HAT PASS: $(ls "$D/cikti" | wc -l) dosya ozel klasorde"
