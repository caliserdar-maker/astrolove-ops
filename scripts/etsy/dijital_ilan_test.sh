#!/usr/bin/env bash
# Dijital ilan araclarinin testleri (sahte Etsy, ag kapali) + verilen urunlerin kendi plan testi. Kullanim: dijital_ilan_test.sh <urun>...
set -euo pipefail
cd "$(dirname "${BASH_SOURCE[0]}")/../.."
[ "$#" -ge 1 ] || { echo "::error::urun yok"; exit 1; }
LOG=$(mktemp)
kos() {
  python3 "scripts/etsy/$1.py" > "$LOG" 2>&1 || { tail -40 "$LOG" | sed 's/::/: :/g'; echo "::error::test FAIL: $1 ${URUN:-}"; exit 1; }          # sahte magazanin '::error::' satirlari uyari olarak gorunmesin
  tail -1 "$LOG"
}
for u in "$@"; do python3 scripts/etsy/dijital_urunler.py tur "$u" > /dev/null; done          # listede olmayan urun: test ve indirme baslamadan DUR
kos test_dijital_ilan_ac
kos test_dijital_ilan_yayin
for URUN in "$@"; do
  export URUN
  T=$(python3 scripts/etsy/dijital_urunler.py tur "$URUN")
  if [ "$T" = "ozel" ]; then OZEL_URUN="$URUN" kos test_dijital_ilan_ozel
  elif [ "$T" != "anlik" ]; then echo "::error::urun turu"; exit 1
  elif [ "$URUN" != "ayniay" ]; then kos test_dijital_ilan_plan; fi          # ayniay: ortak testlerin kendi urunu
done
