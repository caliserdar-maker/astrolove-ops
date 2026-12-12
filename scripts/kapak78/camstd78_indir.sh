#!/usr/bin/env bash
# Girdi indirme (salt okuma): <liste> <drive_giris> <drive_tasarim> <yerel_giris> <yerel_tasarim>
# Tek eksik dosya parcayi KESMEZ: uyari yazilir, eksik girdi camstd78_video.py'de girdi_yok_* HATA satirina duser.
set -uo pipefail
liste="$1"; G="$2"; T="$3"; GY="$4"; TY="$5"
mkdir -p "$GY" "$TY"
while read -r U CF; do
  [ -n "${U:-}" ] || continue
  if [ "$U" = CAM ]; then D=tasarim_cam_1425x2250.png; else D=tasarim_standee_1200x1800.png; fi
  rclone copyto "gdrive:$G/$U/$CF/${U}_NB3_01_KAPAK_${CF}.jpg" "$GY/$U/$CF/${U}_NB3_01_KAPAK_${CF}.jpg" -q \
    || echo "::warning::kapak indirilemedi $U $CF"
  rclone copyto "gdrive:$T/$CF/$D" "$TY/$CF/$D" -q || echo "::warning::tasarim indirilemedi $U $CF"
done < "$liste"
exit 0
