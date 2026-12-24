#!/usr/bin/env bash
# hat.sh, tek burc DIJITAL paketi: uctan uca test. Ag YOK: rclone sahte arac. PAKET, ALTIN, TEKDIJITAL (paketler), SEMBOL78, SEMBOL12 (klasor) ortam degiskenleri; yoksa cikis 3 (ATLANDI). ~8 dk.
# Oglak: 4:5 boyda en uzun halka sembolu (yerlesim duzeltmesi tasarim paketi ile kapida BIRLIKTE olmali).   HIZLI=1: yalniz uretimden once duran durumlar.
set -uo pipefail
S="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; PY="${PY:-python3}"
for v in PAKET ALTIN TEKDIJITAL SEMBOL78 SEMBOL12; do [ -e "${!v:-/yok}" ] || { echo "test_hat_dijital ATLANDI: $v yok"; exit 3; }; done
G=$(mktemp -d); trap 'rm -rf "$G"' EXIT; mkdir -p "$G/bin" "$G/drive/paket" "$G/drive/s78" "$G/drive/s12"; HATA=0
sed -n "/^cat > .*rclone/,/^R\$/p" "$S/test_hat.sh" | sed '1d;$d' > "$G/bin/rclone"; grep -q copyto "$G/bin/rclone" || { echo "sahte rclone kurulamadi"; exit 1; }
chmod +x "$G/bin/rclone"; export PATH="$G/bin:$PATH" SAHTE_DRIVE="$G/drive"
cp "$PAKET" "$G/drive/paket/p.tar.xz"; cp "$ALTIN" "$G/drive/paket/a.tar.xz"; cp "$TEKDIJITAL" "$G/drive/paket/t.tar.xz"
cp "$SEMBOL78"/*CAPRICORN*_ana.png "$G/drive/s78/"; cp "$SEMBOL12/CAPRICORN.png" "$G/drive/s12/"
oz() { sha256sum "$1" | cut -d' ' -f1; }
kos() { # AD CIKIS KLASOR DOSYA_SAYISI [TEKDIJITAL_SHA]
  local rc=0 n=0 ok=1; rm -rf "$G/is"
  PAKET_UZAK=gdrive:paket/p.tar.xz PAKET_SHA=$(oz "$PAKET") ALTIN_UZAK=gdrive:paket/a.tar.xz ALTIN_SHA=$(oz "$ALTIN") TEKDIJITAL_UZAK=gdrive:paket/t.tar.xz TEKDIJITAL_SHA="${5:-$(oz "$TEKDIJITAL")}" \
    SEMBOL78_UZAK=gdrive:s78 SEMBOL12_UZAK=gdrive:s12 DUZELTME_UZAK=gdrive:duz DUZELTILEN=PISCES_SCORPIO CIKTI_UZAK="gdrive:$3" bash "$S/hat.sh" "$G/k.json" "$G/is" > "$G/log" 2>&1 || rc=$?
  [ -d "$G/drive/$3" ] && n=$(ls "$G/drive/$3" | wc -l); { [ "$rc" = "$2" ] && [ "$n" = "$4" ]; } || ok=0
  if grep -qiE 'testanna|gizli mesaj|9000000001' "$G/log"; then ok=0; echo "SIZINTI: isim / mesaj / siparis no ekranda"; fi
  if [ $ok = 1 ]; then echo "ok   $1 (cikis $rc, $n dosya)"; else echo "HATA $1 (cikis $rc, $n dosya)"; tail -12 "$G/log" | cut -c1-600; HATA=1; fi; }
sip() { "$PY" "$S/sahte_siparis.py" CAPRICORN "$1" - dijital "$2" "" "$3" "$G/k.json"; }
sip "Midnight Blue" Testanna "gizli mesaj"
kos "tek dijital paketi baska surum" 1 d1 0 0000000000000000000000000000000000000000000000000000000000000000
mv "$G/drive/paket/t.tar.xz" "$G/t"; kos "tek dijital paketi yok" 3 d2 0; mv "$G/t" "$G/drive/paket/t.tar.xz"
sip "Midnight Blue" "Testanna 😀" "gizli mesaj"; kos "yazi tipinde olmayan isaret" 2 d3 0
sip "Champagne Ivory" Testanna "gizli mesaj"; kos "eski renk" 2 d4 0
cp "$SEMBOL78/ARIES_LEO_ana.png" "$G/drive/s78/ARIES_CAPRICORN_ana.png"; sip "Midnight Blue" Testanna "gizli mesaj"; kos "halkada yanlis cizim" 1 d5 0
cp "$SEMBOL78/ARIES_CAPRICORN_ana.png" "$G/drive/s78/"
if [ -z "${HIZLI:-}" ]; then
  kos "tek burc dijital (Oglak, lacivert)" 0 d6 8                      # 4 ZIP + kilavuz + KAPI.json + 2 onizleme
  [ "$(ls "$G/drive/d6"/*.zip | wc -l)" = 4 ] && [ "$(ls "$G/drive/d6"/*_Preview.jpg | wc -l)" = 2 ] || { echo "HATA dosya turleri"; HATA=1; }
  [ -z "${SAKLA:-}" ] || cp -r "$G/is/cikti" "$SAKLA"     # kapi gecmese de incelenebilsin
fi
[ $HATA = 0 ] && echo "test_hat_dijital PASS" || echo "test_hat_dijital FAIL"; exit $HATA
