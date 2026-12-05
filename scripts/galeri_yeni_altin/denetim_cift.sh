#!/usr/bin/env bash
# galeri-denetim.yml "Denetle" adimi (cift basina indirme + denetim.py denetle). SALT OKUMA: Drive'dan yalniz okur, yazim yok.
# Girdi (ortam): L (virgullu ciftler), G (galeri_damga), W (kart_kosu), YD (yedek_damga), KAYNAK (csv), CI_DAMGA.
# Indirme hatasi kosuyu durdurmaz: eksik dosya denetim.py'de kartin FAIL nedeni olur (kapi atlanmaz). Cikis 1: bos girdi, liste / denetim
# betigi hatasi. Cikti: _o/DENETIM_<C>.json, _o/pafta/.
set -euo pipefail
[ -n "${L:-}" ] && [ -n "${G:-}" ] && [ -n "${W:-}" ] && [ -n "${YD:-}" ] && [ -n "${KAYNAK:-}" ] && [ -n "${CI_DAMGA:-}" ] \
  || { echo "::error::girdi bos"; exit 1; }
K="$(pwd)"
S="$K/scripts/galeri_yeni_altin"
T="gdrive:ASTROLOVE/TEMP"
O="gdrive:OFIS/GALERI_YENI_ALTIN"
mkdir -p "$K/_o/pafta" "$K/_k"
# BITTI (galeri-api kimlik kaydi) okunamazsa DUR: kimlik yolu sessizce icerik yoluna dusmez (inceleme 5 Ara O-6)
rclone copy "$O/API/BITTI" "$K/_k/BITTI" --max-depth 1 --include "*.json" -q || { echo "::error::API/BITTI okunamadi"; exit 1; }
mkdir -p "$K/_k/BITTI"
# verilen yedekten daha yeni canli okumalar (uretimdeki yedek_kapi ilkesi): ilan basina GALERI.json varsa kart canli YEDEK_ESKI
Y="$T/POSTER_GALERI_V11_YEDEK"
# listeleme hatasi DUR (inceleme 2. tur O-1: sessiz atlama yok)
YL=$(rclone lsf "$Y" --dirs-only) || { echo "::error::canli yedek klasoru listelenemedi"; exit 1; }
YENI=$(printf '%s\n' "$YL" | sed 's#/$##' | { grep -E '^[0-9]{8}_[0-9]{6}$' || true; } | awk -v d="$YD" '$1 > d')
RC=0
for C in ${L//,/ }; do
  [ -n "$C" ] || continue
  D="$K/_k/$C"; rm -rf "$D"; mkdir -p "$D/uretim" "$D/g" "$D/canli"
  if ! python3 "$S/denetim.py" liste --kaynak "$K/$KAYNAK" --cift "$C" > "$D/liste.txt"; then
    echo "::error::$C kaynak listesi"; RC=1; continue
  fi
  LID=$(python3 -c "import csv,sys; print(next(r['ilan_no'] for r in csv.DictReader(open(sys.argv[1], encoding='utf-8', newline='')) if r['cift'] == sys.argv[2]))" "$K/$KAYNAK" "$C")
  [ -n "$LID" ] || { echo "::error::$C ilan_no bos"; RC=1; continue; }
  rclone copy "$O/$C" "$D/uretim" --files-from "$D/liste.txt" -q || echo "::warning::$C uretim indirme eksik"
  rclone copy "$T/POSTER_GALERI_V11/$G" "$D/g" --max-depth 1 --include "${C}_W07_MB.jpg" --include "${C}_W08_DB.jpg" \
    --include "${C}_W09_PW.jpg" --include "${C}_W10_WP.jpg" -q || echo "::warning::$C galeri W07-W10 eksik"
  rclone copy "$T/POSTER_GALERI_V11/$G/W02_W06/$W" "$D/g" --max-depth 1 --include "${C}_W03_KISISEL.jpg" --include "${C}_W06_GENEL.jpg" -q \
    || echo "::warning::$C galeri W03 / W06 eksik"
  rclone copyto "$T/WA_CI_KART/$CI_DAMGA/${C}_W11_CI.jpg" "$D/g/${C}_W11_CI.jpg" -q || echo "::warning::$C galeri W11 eksik"
  DY=""
  for d in $YENI; do
    # ilan klasoru o yedekte yoksa rclone 3 (dizin yok) doner: normal; baska hata DUR
    if LS=$(rclone lsf "$Y/$d/${LID}_${C}" --files-only --include GALERI.json 2>/dev/null); then :; else
      RCL=$?; [ "$RCL" = 3 ] || { echo "::error::$Y/$d listelenemedi (rclone $RCL)"; exit 1; }; LS=""; fi
    if [ -n "$(printf '%s\n' "$LS" | { grep -x GALERI.json || true; })" ]; then DY="$DY,$d"; fi
  done
  rclone copy "$Y/$YD/${LID}_${C}" "$D/canli" --max-depth 1 --include "r*_*.jpg" --include "GALERI.json" -q \
    || echo "::warning::$C canli yedek eksik"
  if ! python3 "$S/denetim.py" denetle --kaynak "$K/$KAYNAK" --cift "$C" --dizin "$D" --bitti "$K/_k/BITTI" \
       --istisna "$K/data/galeri_yeni_altin/kapi_istisna.json" --rapor "$K/_o/DENETIM_${C}.json" --pafta "$K/_o/pafta" --yedek "$YD" --daha-yeni "${DY#,}"; then
    echo "::error::$C denetim betigi hatasi"; RC=1
  fi
  rm -rf "$D"
done
exit "$RC"
