#!/usr/bin/env bash
# siparis-yeni.yml ana adimi (23 Ara 2026): giris -> (gercek sipariste) sahiplenme -> hat.sh -> link + olcum + durum. Etsy'ye, musteriye, basiciya HICBIR SEY gitmez.
# Kullanim: siparis.sh OLAY.json IS_DIZINI   Ortam: hat.sh ortami (CIKTI_UZAK haric) + GITHUB_RUN_ID, GITHUB_REPOSITORY, GH_TOKEN, SIPARIS_IZ_ANAHTARI
set -euo pipefail
E="$1"; G="$2"; S="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; O="$S/../siparis_otomatik"; PY="${PY:-python3}"; T0=$(date -u +%s)
umask 077; mkdir -p "$G"
"$PY" "$S/giris.py" "$E" "$G"
R=$(cat "$G/R"); K=$(cat "$G/KAYNAK"); YENIDEN=$(cat "$G/YENIDEN")
if [ -z "$R" ]; then
  CIKTI_UZAK="gdrive:ASTROLOVE/TEMP/YENI_TASARIM_DENEME_${GITHUB_RUN_ID}" bash "$S/hat.sh" "$G/KISISEL.json" "$G/is"
  echo "DENEME bitti (sahte siparis; durum ve link yazilmadi)"; exit 0
fi
[ "${GITHUB_RUN_ATTEMPT:-1}" = 1 ] || { echo "::error::Re-run kullanilmaz: siparis icin YENI kosu baslat"; exit 1; }   # ayni kosu no = ayni klasor: durum bozulur
IZ=$(R="$R" "$PY" -c 'import os,sys;sys.path.insert(0,sys.argv[1]);import ortak;print(ortak.iz(os.environ["R"]))' "$O")
[ -n "$IZ" ] || { echo "::error::SIPARIS_IZ_ANAHTARI yok: cift uretim denetimi yapilamaz"; exit 1; }
D="gdrive:ASTROLOVE/SIPARIS/$R"
OK=$({ rclone lsf "$D" --dirs-only 2>/dev/null || true; } | { grep -E '^OKUMA_[0-9]+/$' || true; } | sort -V | tail -1)
[ -n "$OK" ] || { echo "::error::siparisin Etsy okumasi yok (once siparis-kisisel-oku ya da tarama)"; exit 1; }
rclone copyto "$D/${OK}KISISEL.json" "$G/OKUMA.json" -q 2>/dev/null || { echo "::error::Etsy okumasi indirilemedi"; exit 1; }
if [ "$K" = etsy ]; then "$PY" "$S/giris.py" denetle "$G/OKUMA.json" "$R"; cp "$G/OKUMA.json" "$G/KISISEL.json"
else "$PY" "$S/giris.py" denetle "$G/OKUMA.json" "$R" "$G/KISISEL.json"; fi
SK="$K"; if [ "$K" = etsy ] && [ "$YENIDEN" = 1 ]; then SK=elle; fi       # bilerek yeniden uretim: isimleri elle yazmak yerine ayni Etsy okumasi
YENIDEN="$YENIDEN" GITHUB_ENV="$G/env" "$PY" "$O/sahiplen.py" "$SK" "$IZ"
DENEME=$(sed -n 's/^DENEME=//p' "$G/env")
export CIKTI_UZAK="$D/YENI_${GITHUB_RUN_ID}"
RC=0; bash "$S/hat.sh" "$G/KISISEL.json" "$G/is" > "$G/log" 2>&1 || RC=$?
cat "$G/log"
NEDEN=$(grep -E '^(GIRDI DUR|YAPILACAK:|DUR:|::error)' "$G/log" | head -2 | tr '\n' ' ' || true)
YAP=$(sed -n 's/^YAPILACAK: //p' "$G/log" | head -1); [ -z "$YAP" ] || echo "::error title=NE YAPILACAK::$YAP"
R="$R" IZ="$IZ" TUR="$K" T0="$T0" DENEME="${DENEME:-1}" HAT_RC="$RC" NEDEN="$NEDEN" KONTROL="$(cat "$G/KONTROL")" ISTEK="$G/is/istek.json" "$PY" "$S/bitir.py"
