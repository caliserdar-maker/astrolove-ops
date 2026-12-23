#!/usr/bin/env bash
# Ilan filmi (TEK BAKIS) kare hesabi ve birlestirme. Tasarim ve uretici kod depoda DEGIL: calisirken Drive'dan gelir, cikti yalniz Drive'a gider.
# film_hesap.sh hesap CIFT PARCA TOPLAM | birlestir CIFT      Ortam: KAYNAK (rclone yolu), HEDEF (rclone yolu), PY (python)
# Etsy'ye baglanmaz, hicbir sey yayinlamaz.
set -euo pipefail
MOD=$1; CIFT=$2; PARCA=${3:-0}; TOPLAM=${4:-1}
[[ "$CIFT" =~ ^[A-Z]+_[A-Z]+$ ]] || { echo "::error::cift adi hatali"; exit 1; }
[ -n "$KAYNAK" ] && [ -n "$HEDEF" ] || { echo "::error::KAYNAK/HEDEF bos"; exit 1; }
PY=${PY:-python3}; BOY=${BOY:-1200}; ORNEK=${ORNEK:-32}; ILK=${ILK:-0}; SON=${SON:-381}   # 382 kare
D=$(mktemp -d); trap 'rm -rf "$D"' EXIT
al(){ rclone copyto "$KAYNAK/$1" "$D/$1"; test -s "$D/$1"; tar xJf "$D/$1" -C /tmp --strip-components=1 --no-same-owner; }
al hesap.txz; cd /tmp/v/s; CALIS=/tmp/v/s $PY geo2.py "$CIFT" | tail -1; export GEO=/tmp/v/s/${CIFT}_geo.pkl; test -s "$GEO"
if [ "$MOD" = hesap ]; then
  N=$((SON-ILK+1)); A=$((ILK+N*PARCA/TOPLAM)); B=$((ILK+N*(PARCA+1)/TOPLAM-1)); K=$D/kare; mkdir -p "$K"
  L=$($PY -c "print(','.join(repr(i/30) for i in range($A,$B+1)))"); echo "kareler $A-$B"
  cd /tmp/v/b; $PY cek3b.py "$K" "$BOY" "$ORNEK" "$L" | grep -v -e Saved -e WARNING
  S=$(find "$K" -name '[0-9][0-9][0-9][0-9].exr' | wc -l); [ "$S" -eq $((B-A+1)) ] || { echo "::error::eksik kare $S"; exit 1; }
  tar cf "$D/k.tar" -C "$K" .; rclone copyto "$D/k.tar" "$HEDEF/${CIFT}_${PARCA}_${TOPLAM}.tar"; echo "tamam $S kare"
elif [ "$MOD" = birlestir ]; then
  al b_ortak.txz; al "b_$CIFT.txz"; export EXR=$D/exr; mkdir -p "$EXR"
  for p in $(seq 0 $((TOPLAM-1))); do rclone copyto "$HEDEF/${CIFT}_${p}_${TOPLAM}.tar" "$D/p.tar"; tar xf "$D/p.tar" -C "$EXR"; rm "$D/p.tar"; done
  S=$(find "$EXR" -name '*.exr' | wc -l); [ "$S" -eq $((SON-ILK+1)) ] || { echo "::error::eksik kare $S"; exit 1; }
  cd /tmp/v; if [ -n "${KARE:-}" ]; then $PY k/film_tekbakis.py kare "$KARE" "$D/c" "$CIFT"; (cd "$D/c" && tar cf "$D/$CIFT.mp4" .); else
    $PY k/film_tekbakis.py "$CIFT" "$D/ham.mp4"
    ffmpeg -v error -y -i "$D/ham.mp4" -c:v libx264 -preset slow -crf 17 -pix_fmt yuv420p -colorspace bt709 -color_primaries bt709 -color_trc bt709 -movflags +faststart -an "$D/$CIFT.mp4"
    [ "$(ffprobe -v error -count_frames -select_streams v -show_entries stream=width,height,nb_read_frames -of csv=p=0 "$D/$CIFT.mp4")" = "1440,1440,447" ] || { echo "::error::film olcusu"; exit 1; }; fi
  sha256sum < "$D/$CIFT.mp4"; mkdir "$D/film"; split -b 6500000 -d "$D/$CIFT.mp4" "$D/film/$CIFT.mp4."; cp "$D/$CIFT.mp4" "$D/film/"; rclone copy "$D/film" "$HEDEF/film"; echo "tamam film"
else echo "::error::mod"; exit 1; fi
