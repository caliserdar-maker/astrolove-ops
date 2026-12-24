#!/usr/bin/env bash
# kapak-film.yml: secilen ilan(lar)in eski ve yeni kapak + filmini indirir -> <hedef>/<urun>/{eski,yeni}/{kapak.jpg,film.mp4}. Film Drive'da FILM.parca00.. parcalari halinde.
# Eski dosyalar once KAPAK_FILM/<urun>/ESKI'den, yoksa urunun kendi klasorunden. Yeni klasoru yoksa atlanir: betik planda yeni varken dosya yoksa DUR verir.
set -euo pipefail
SECIM="${1:?urun}"; HEDEF="${2:?hedef}"; T="gdrive:ASTROLOVE/TEMP"

birlestir() {   # <klasor>: FILM.parcaN / FILM.parcaNN -> film.mp4, ad sirasiyla (sira hatasini sha256 yakalar)
  local P=("$1"/FILM.parca[0-9]*)
  [ -f "${P[0]}" ] || { echo "::error::film parcasi yok: $1"; return 1; }
  cat "${P[@]}" > "$1/film.mp4"
  rm -f "${P[@]}"
}

UST=$(rclone lsf "$T" --dirs-only)        # Drive okunamazsa DUR ("klasor yok" sanilmasin)
VAR=$(grep -x "KAPAK_FILM/" <<< "$UST") || VAR=""
for U in uclu ana; do
  [ "$SECIM" = "ikisi" ] || [ "$SECIM" = "$U" ] || continue
  if [ "$U" = "uclu" ]; then G="$T/SET_ILAN_uclu/GORSEL"; F="$T/SET_ILAN_uclu/FILM"; else G="$T/ANA_ILAN/GORSEL_SON"; F="$T/ANA_ILAN/FILM"; fi
  mkdir -p "$HEDEF/$U/eski" "$HEDEF/$U/yeni"
  L=""
  if [ -n "$VAR" ]; then L=$(rclone lsf "$T/KAPAK_FILM" -R --dirs-only --max-depth 2); fi
  if grep -qx "$U/ESKI/" <<< "$L"; then
    rclone copy "$T/KAPAK_FILM/$U/ESKI" "$HEDEF/$U/eski" -q
  else
    rclone copyto "$G/01_KAPAK.jpg" "$HEDEF/$U/eski/kapak.jpg" -q
    rclone copy "$F" "$HEDEF/$U/eski" --include "FILM.parca*" -q
  fi
  birlestir "$HEDEF/$U/eski"
  if grep -qx "$U/YENI/" <<< "$L"; then
    rclone copy "$T/KAPAK_FILM/$U/YENI" "$HEDEF/$U/yeni" -q
    birlestir "$HEDEF/$U/yeni"
  else
    echo "$U: yeni kapak ve film Drive'da yok"
  fi
done
