#!/usr/bin/env bash
# Bir dijital urunun Drive girdileri -> bulunulan klasorde _medya (yazilacak hal) ve _eski (taslaktaki hal = yedek). dijital-ilan.yml ve dijital-ilan-sirali.yml ortak kullanir.
# Etsy'ye baglanmaz; Etsy kilidinden ONCE kosar. Ortam: URUN, MOD, HEDEF (gdrive:ASTROLOVE/TEMP/DIJITAL_ILAN_<urun>). oku ve kontrol modunda hicbir sey indirmez.
set -euo pipefail
BURASI="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
[ -n "${URUN:-}" ] && [ -n "${MOD:-}" ] && [ -n "${HEDEF:-}" ] || { echo "::error::URUN, MOD, HEDEF"; exit 1; }
if [ "$MOD" = "taslak" ] || [ "$MOD" = "degistir" ] || [ "$MOD" = "yayin" ]; then
  rclone copy "$HEDEF/GORSEL" _medya -q
  LISTE=$(rclone lsf "$HEDEF")
  if printf '%s\n' "$LISTE" | grep -qx "DOSYA/"; then rclone copy "$HEDEF/DOSYA" _medya -q
  elif [ "$(python3 "$BURASI/dijital_urunler.py" tur "$URUN")" != "ozel" ]; then echo "::error::DOSYA klasoru yok"; exit 1; fi          # siparise ozel urunde ilanda dosya yok
  if [ "$MOD" != "taslak" ]; then                    # taslaktaki hal = yedek (_eski); YENI'deki dosyalar onun ustune gelir. Betik ikisini de sha256 ile dogrulamadan yazmaz
    cp -r _medya _eski
    if printf '%s\n' "$LISTE" | grep -qx "YENI/"; then
      YLISTE=$(rclone lsf "$HEDEF/YENI")
      for k in GORSEL DOSYA; do
        printf '%s\n' "$YLISTE" | grep -qx "$k/" || continue
        rm -rf _yeni; rclone copy "$HEDEF/YENI/$k" _yeni -q
        [ -n "$(ls -A _yeni 2>/dev/null)" ] || { echo "::error::YENI/$k klasoru bos: dosyalari koyun ya da klasoru silin"; exit 1; }
        for p in _yeni/*; do                         # ayni adli eskisi ve parcalari yeniyle karismasin
          b=$(basename "$p"); b="${b%.parca[0-9]}"; [ -n "$b" ] || exit 1
          rm -f "_medya/$b" "_medya/$b".parca[0-9]
        done
        cp _yeni/* _medya/
      done
    fi
  fi
  if printf '%s\n' "$LISTE" | grep -qx "FILM/"; then rclone copy "$HEDEF/FILM" _medya -q; fi
  for p in _medya/*.parca0 _eski/*.parca0; do                       # butunluk: betik her dosyayi sha256 ile dogrular
    [ -e "$p" ] || continue
    cat "${p%.parca0}".parca[0-9] > "${p%.parca0}"
  done
fi
