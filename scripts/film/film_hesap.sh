#!/usr/bin/env bash
# Ilan filmi (TEK BAKIS) kare hesabi ve birlestirme. Tasarim ve uretici kod depoda DEGIL: calisirken Drive'dan gelir, cikti yalniz Drive'a gider.
# film_hesap.sh hesap CIFT PARCA TOPLAM | birlestir CIFT | tek CIFT (72 cift: ikisi ayni makinede, ara dosya yok)      Ortam: KAYNAK (rclone yolu), HEDEF (rclone yolu), PY (python)
# Etsy'ye baglanmaz, hicbir sey yayinlamaz.
set -euo pipefail
MOD=$1; CIFT=$2; PARCA=${3:-0}; TOPLAM=${4:-1}
[[ "$CIFT" =~ ^[A-Z]+_[A-Z]+$ ]] || { echo "::error::cift adi hatali"; exit 1; }
[ -n "$KAYNAK" ] && [ -n "$HEDEF" ] || { echo "::error::KAYNAK/HEDEF bos"; exit 1; }
PY=${PY:-python3}; BOY=${BOY:-1200}; ORNEK=${ORNEK:-32}; ILK=${ILK:-0}; SON=${SON:-381}   # 382 kare
D=$(mktemp -d); trap 'rm -rf "$D"' EXIT
al(){ rclone copyto "$KAYNAK/$1" "$D/$1"; test -s "$D/$1"; tar xJf "$D/$1" -C /tmp --strip-components=1 --no-same-owner; }
# Ozel film: Drive'da ozel_<AD>.txz varsa kendi betigiyle (calis.sh) hesaplanir; ozel_<AD>_1.txz .. ek girdilerdir.
O=$(rclone lsf --files-only --include "ozel_${CIFT}*.txz" "$KAYNAK" | sort)
if [ -n "$O" ]; then
  while read -r f; do [[ "$f" =~ ^ozel_${CIFT}(_[0-9])?\.txz$ ]] || { echo "::error::beklenmeyen dosya"; exit 1; }; al "$f"; done <<< "$O"
  W=/tmp/v/ozel; NK=$(cat $W/kare_sayisi); NE=$(cat $W/altin_kare); K=$D/kare; mkdir -p "$K"; export B3=$W PY
  if [ "$MOD" = hesap ]; then
    bash $W/calis.sh hesap "$PARCA" "$TOPLAM" "$K"; tar cf "$D/k.tar" -C "$K" .; rclone copyto "$D/k.tar" "$HEDEF/${CIFT}_${PARCA}_${TOPLAM}.tar"; echo "tamam $(ls "$K" | wc -l) kare"
  elif [ "$MOD" = birlestir ]; then
    al b_ortak.txz
    for p in $(seq 0 $((TOPLAM-1))); do rclone copyto "$HEDEF/${CIFT}_${p}_${TOPLAM}.tar" "$D/p.tar"; tar xf "$D/p.tar" -C "$K"; rm "$D/p.tar"; done
    S=$(find "$K" -name '[0-9][0-9][0-9][0-9].exr' | wc -l); [ "$S" -eq "$NE" ] || { echo "::error::eksik kare $S"; exit 1; }
    bash $W/calis.sh birlestir "$K" "$D/$CIFT.mp4"
    [ "$(ffprobe -v error -count_frames -select_streams v -show_entries stream=width,height,nb_read_frames -of csv=p=0 "$D/$CIFT.mp4")" = "1440,1440,$NK" ] || { echo "::error::film olcusu"; exit 1; }
    sha256sum < "$D/$CIFT.mp4"; mkdir "$D/film"; split -b 9500000 -d "$D/$CIFT.mp4" "$D/film/$CIFT.mp4."; rclone copy "$D/film" "$HEDEF/film"; echo "tamam film"
  else echo "::error::mod"; exit 1; fi
  exit 0
fi
# Isimli kapak (30 Ara 2026): Drive'da isim_<CIFT>.txz varsa tek modu onu kullanir; ortak kod isim_ortak.txz, cikti film_isim/ ve rapor_isim/. Eski paket ve filmlere dokunulmaz.
I=; SUF=72; if [ "$MOD" = tek ]; then L=$(rclone lsf --files-only --include "isim_$CIFT.txz" "$KAYNAK"); if [ -n "$L" ]; then I=1; SUF=_isim; fi; fi
if [ "$MOD" = tek ]; then rclone mkdir "$HEDEF/rapor$SUF"; if [ -n "$(rclone lsf --files-only --include "$CIFT.sha" "$HEDEF/rapor$SUF")" ]; then echo "zaten var: $CIFT"; echo "::notice title=$CIFT::$(rclone cat "$HEDEF/rapor$SUF/$CIFT.txt")"; exit 0; fi; fi   # yenilemek icin rapor<SUF>/<CIFT>.sha silinir
# 72 cift: b72_<CIFT>.txz (alfa + kapak + durum) tek pakettir; ortak kod hesap72_v2.txz ve ortak72.txz. Yoksa ilk 5 ciftin paketleri kullanilir.
if [ -n "$I" ]; then Y=1; al isim_ortak.txz; al "isim_$CIFT.txz"; elif [ -n "$(rclone lsf --files-only --include "b72_$CIFT.txz" "$KAYNAK")" ]; then Y=1; al hesap72_v2.txz; al "b72_$CIFT.txz"; else Y=; al hesap.txz; fi
cd /tmp/v/s; CALIS=/tmp/v/s $PY geo2.py "$CIFT" | tail -1; export GEO=/tmp/v/s/${CIFT}_geo.pkl; test -s "$GEO"; if [ -n "$I" ] && [ -f "/tmp/v/ek_$CIFT.py" ]; then $PY "/tmp/v/ek_$CIFT.py"; fi   # cifte ozel ek parca
if [ "$MOD" = tek ]; then [ -n "$Y" ] || { echo "::error::tek yalniz b72 paketiyle"; exit 1; }; PARCA=0; TOPLAM=1; fi
if [ "$MOD" = hesap ] || [ "$MOD" = tek ]; then
  N=$((SON-ILK+1)); A=$((ILK+N*PARCA/TOPLAM)); B=$((ILK+N*(PARCA+1)/TOPLAM-1)); K=$D/exr; mkdir -p "$K"
  L=$($PY -c "print(','.join(repr(i/30) for i in range($A,$B+1)))"); echo "kareler $A-$B"
  cd /tmp/v/b; $PY cek3b.py "$K" "$BOY" "$ORNEK" "$L" | grep -v -e Saved -e WARNING
  S=$(find "$K" -name '[0-9][0-9][0-9][0-9].exr' | wc -l); [ "$S" -eq $((B-A+1)) ] || { echo "::error::eksik kare $S"; exit 1; }
  if [ "$MOD" = hesap ]; then tar cf "$D/k.tar" -C "$K" .; rclone copyto "$D/k.tar" "$HEDEF/${CIFT}_${PARCA}_${TOPLAM}.tar"; echo "tamam $S kare"; exit 0; fi
  MOD=birlestir; TOPLAM=0   # tek: kareler zaten burada, indirilecek ve silinecek ara dosya yok
fi
if [ "$MOD" = birlestir ]; then
  if [ -n "$I" ]; then :; elif [ -n "$Y" ]; then al ortak72.txz; else al b_ortak.txz; al "b_$CIFT.txz"; fi; export EXR=$D/exr; mkdir -p "$EXR"
  for p in $(seq 0 $((TOPLAM-1))); do rclone copyto "$HEDEF/${CIFT}_${p}_${TOPLAM}.tar" "$D/p.tar"; tar xf "$D/p.tar" -C "$EXR"; rm "$D/p.tar"; done
  S=$(find "$EXR" -name '*.exr' | wc -l); [ "$S" -eq $((SON-ILK+1)) ] || { echo "::error::eksik kare $S"; exit 1; }
  cd /tmp/v; if [ -n "${KARE:-}" ]; then $PY k/film_tekbakis.py kare "$KARE" "$D/c" "$CIFT"; (cd "$D/c" && tar cf "$D/$CIFT.mp4" .); else
    $PY k/film_tekbakis.py "$CIFT" "$D/ham.mp4"
    mv "$D/ham.mp4" "$D/$CIFT.mp4"   # tek kayit: ikinci sikistirma zemindeki ince dokuyu siler, halka ve leke geri gelir
    [ "$(ffprobe -v error -count_frames -select_streams v -show_entries stream=width,height,nb_read_frames -of csv=p=0 "$D/$CIFT.mp4")" = "1440,1440,447" ] || { echo "::error::film olcusu"; exit 1; }; fi
  if [ -n "$Y" ]; then   # tam boy film Drive'da kalir; bakmak icin olcum, kare tablosu ve kucuk onizleme; ara kareler cope
    mkdir "$D/rapor"; $PY k/kalite.py "$D/$CIFT.mp4" "k/kapak_$CIFT.png" "$D/rapor/$CIFT"; ffmpeg -v error -y -i "$D/$CIFT.mp4" -vf scale=720:720 -c:v libx264 -preset medium -crf 25 -pix_fmt yuv420p -movflags +faststart -an "$D/rapor/$CIFT.mp4"
    sha256sum < "$D/$CIFT.mp4" | tee "$D/rapor/$CIFT.sha"; rclone copyto "$D/$CIFT.mp4" "$HEDEF/film$SUF/$CIFT.mp4"; rclone copy "$D/rapor" "$HEDEF/rapor$SUF"
    echo "::notice title=$CIFT::$(cat "$D/rapor/$CIFT.txt")"   # yalniz olcum sayilari
    for p in $(seq 0 $((TOPLAM-1))); do rclone deletefile "$HEDEF/${CIFT}_${p}_${TOPLAM}.tar" || echo "ara dosya kaldi $p"; done; echo "tamam film"; exit 0; fi
  sha256sum < "$D/$CIFT.mp4"; mkdir "$D/film"; split -b 9500000 -d "$D/$CIFT.mp4" "$D/film/$CIFT.mp4."; cp "$D/$CIFT.mp4" "$D/film/"; rclone copy "$D/film" "$HEDEF/film"; echo "tamam film"
else echo "::error::mod"; exit 1; fi
