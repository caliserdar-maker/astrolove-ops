#!/usr/bin/env bash
# siparis-otomatik.yml "Uretimi tetikle" adimi (5 Ara 2026). Kullanim: tetikle.sh RECEIPT (maskeli). Girdi: /tmp/g/karar.json, /tmp/g/istek.json.
# Mevcut onayli uretim is akislarini main'den tetikler (motor / kapi DEGISMEZ). siparis-giris'e isim / mesaj GITMEZ: opak istek kimligi.
# T0 (dispatch ani, epoch) GITHUB_ENV'e yazilir. gh ciktisi atilir (deger basilmaz).
set -euo pipefail
R="$1"; G="${G_DIZIN:-/tmp/g}"
[[ "$R" =~ ^[0-9]+$ ]] || { echo "::error::receipt"; exit 1; }
k() { jq -r ".$1" "$G/karar.json"; }
Y=$(k yol); C=$(k cift); RK=$(k renk); O=$(k olcu); T=$(k teslim); F=$(k fmt)
echo "T0=$(date -u +%s)" >> "$GITHUB_ENV"
case "$Y" in
  siparis_v2)
    gh workflow run siparis-yardimci.yml -R "$GITHUB_REPOSITORY" --ref main -f mod=siparis_v2 -f receipt="$R" -f tani="$C:$O" -f renk="$RK" -f format="$F" -f kesit_istisna="${KESIT_ISTISNA:-false}" > /dev/null;;
  giris)
    [ "$(jq -r .cift "$G/istek.json")" = "$C" ] || { echo "::error::istek / karar cift farkli"; exit 1; }
    # KARARLAR_77 madde 4: isim / mesaj siparis-giris'e girdi olarak GITMEZ; gizli Drive istek dosyasi + opak kimlik (HMAC(no:kosu))
    IK=$(R="$R" python3 -c 'import hmac,hashlib,os;k=os.environ.get("SIPARIS_IZ_ANAHTARI","");print(hmac.new(k.encode(),(os.environ["R"]+":"+os.environ["GITHUB_RUN_ID"]).encode(),hashlib.sha256).hexdigest()[:16] if k else "")')
    [[ "$IK" =~ ^[0-9a-f]{16}$ ]] || { echo "::error::istek kimligi kurulamadi"; exit 1; }
    jq -c --arg r "$R" '{receipt: $r, isim1, isim2, mesaj_b64}' "$G/istek.json" > "$G/oi.json"
    rclone copyto "$G/oi.json" "gdrive:ASTROLOVE/SIPARIS/OTOMATIK_ISTEK/$IK.json" -q || { rm -f "$G/oi.json"; echo "::error::istek dosyasi yazilamadi"; exit 1; }
    rm -f "$G/oi.json"
    gh workflow run siparis-giris.yml -R "$GITHUB_REPOSITORY" --ref main -f receipt="$R" -f cift="$C" -f istek="$IK" \
      -f renk="$RK" -f olcu="$O" -f teslim="$T" -f yeni_yol=anahtar -f kuru=false > /dev/null;;
  *) echo "::error::yol bilinmiyor"; exit 1;;
esac
echo "::notice title=TETIKLENDI::$Y ($RK $O $T)"
