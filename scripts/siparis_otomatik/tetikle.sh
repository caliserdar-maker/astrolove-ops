#!/usr/bin/env bash
# siparis-otomatik.yml "Uretimi tetikle" adimi (5 Ara 2026). Kullanim: tetikle.sh RECEIPT (maskeli). Girdi: /tmp/g/karar.json, /tmp/g/istek.json.
# Mevcut onayli uretim is akislarini main'den tetikler (girdi adlari ve degerleri onlarin bugunku arayuzu; motor / kapi DEGISMEZ).
# T0 (dispatch ani, epoch) GITHUB_ENV'e yazilir. gh ciktisi atilir (deger basilmaz).
set -euo pipefail
R="$1"; G="${G_DIZIN:-/tmp/g}"
[[ "$R" =~ ^[0-9]+$ ]] || { echo "::error::receipt"; exit 1; }
k() { jq -r ".$1" "$G/karar.json"; }
Y=$(k yol); C=$(k cift); RK=$(k renk); O=$(k olcu); T=$(k teslim); F=$(k fmt)
echo "T0=$(date -u +%s)" >> "$GITHUB_ENV"
case "$Y" in
  siparis_v2)
    gh workflow run siparis-yardimci.yml -R "$GITHUB_REPOSITORY" --ref main -f mod=siparis_v2 -f receipt="$R" -f tani="$C:$O" -f renk="$RK" -f format="$F" > /dev/null;;
  giris)
    i() { jq -r ".$1" "$G/istek.json"; }
    [ "$(i cift)" = "$C" ] || { echo "::error::istek / karar cift farkli"; exit 1; }
    gh workflow run siparis-giris.yml -R "$GITHUB_REPOSITORY" --ref main -f receipt="$R" -f cift="$C" -f isim1="$(i isim1)" -f isim2="$(i isim2)" \
      -f mesaj_b64="$(i mesaj_b64)" -f renk="$RK" -f olcu="$O" -f teslim="$T" -f yeni_yol=anahtar -f kuru=false > /dev/null;;
  *) echo "::error::yol bilinmiyor"; exit 1;;
esac
echo "::notice title=TETIKLENDI::$Y ($RK $O $T)"
