#!/usr/bin/env bash
# siparis-otomatik-tara.yml "Tetikle" adimi (5 Ara 2026). Kullanim: tara_tetikle.sh OUT DURUM_DIZINI   (tara.py ciktisi; receipt'ler tara.py'de maskeli)
# Her satir (receipt <TAB> iz <TAB> deneme): (1) KISISEL.json gizli ASTROLOVE/SIPARIS/<r>/OKUMA_<kosu>/, (2) durum <iz>.json (tetiklendi),
# (3) siparis-otomatik.yml kaynak=etsy tetiklenir. Sira: durum yazilmadan tetikleme YOK (cift uretim yerine en kotu "yarim" -> yeniden deneme).
# Ayrica tara.py'nin 'fail' durum dosyalari (yarim, deneme bitti) yazilir. Deger basilmaz; yalniz sayilar.
set -euo pipefail
O="$1"; DZ="${2:?durum dizini}"; D="gdrive:ASTROLOVE/SIPARIS/OTOMATIK_DURUM"
[ -f "$O/tetikle.tsv" ] || { echo "tetikle.tsv yok (kuru kosu ya da tara kosmadi): tetikleme yok"; exit 0; }
# yeni tasarim akisi anahtari (config/siparis_yeni.json); okunamazsa DUR
W=$(jq -r 'if .acik == true then "siparis-yeni.yml" elif .acik == false then "siparis-otomatik.yml" else error("acik") end' "${SIPARIS_YENI_AYAR:-$(dirname "${BASH_SOURCE[0]}")/../../config/siparis_yeni.json}")
N=0; H=0
while IFS=$'\t' read -r R I DN; do
  [ -n "$R" ] || continue
  echo "::add-mask::$R"
  [[ "$R" =~ ^[0-9]+$ ]] && [[ "$I" =~ ^[0-9a-f]{16}$ ]] && [[ "$DN" =~ ^[12]$ ]] || { echo "::error::tetikle.tsv satiri gecersiz"; H=1; continue; }
  if ! rclone copy "$O/$I" "gdrive:ASTROLOVE/SIPARIS/$R/OKUMA_${GITHUB_RUN_ID}" --include KISISEL.json -q; then echo "::error::KISISEL yazilamadi (tetikleme yok)"; H=1; continue; fi
  # yazmadan ONCE yeniden oku (KARARLAR_77 madde 2): okumadan beri degistiyse (or. form kosusu sahiplendi) bu tur dokunma
  SIMDI=$(rclone cat "$D/$I.json" 2>/dev/null || true); ONCE=$(cat "$DZ/$I.json" 2>/dev/null || true)
  if [ "$SIMDI" != "$ONCE" ]; then echo "durum okumadan beri degisti: bu tur atlandi"; continue; fi
  if ! rclone copyto "$O/durum_yaz/$I.json" "$D/$I.json" -q; then echo "::error::durum yazilamadi (tetikleme yok)"; H=1; continue; fi
  if ! gh workflow run "$W" -R "$GITHUB_REPOSITORY" --ref main -f kaynak=etsy -f receipt="$R" > /dev/null; then
    echo "::error::tetikleme FAIL (durum tetiklendi kaldi: YARIM_DK sonra yeniden denenir)"; H=1; continue; fi
  N=$((N + 1))
done < "$O/tetikle.tsv"
for f in "$O"/durum_yaz/*.json; do                                   # tara.py 'fail' kararlari (tetiklenmeyen)
  [ -e "$f" ] || continue
  jq -e '.durum == "fail"' "$f" > /dev/null || continue
  rclone copyto "$f" "$D/$(basename "$f")" -q || H=1
done
echo "tetiklenen siparis: $N"
exit "$H"
