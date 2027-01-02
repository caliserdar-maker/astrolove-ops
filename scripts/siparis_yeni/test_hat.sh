#!/usr/bin/env bash
# hat.sh uctan uca testi. Ag YOK: rclone sahte arac (yerel klasor). Tasarim gerekir (depoda yok): PAKET, ALTIN (yeni altin paketi), SEMBOL78, SEMBOL12 ortam degiskenleri; yoksa cikis 3 (ATLANDI).
set -uo pipefail
S="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"; PY="${PY:-python3}"
for v in PAKET ALTIN SEMBOL78 SEMBOL12; do [ -e "${!v:-/yok}" ] || { echo "test_hat ATLANDI: $v yok"; exit 3; }; done
G=$(mktemp -d); trap 'rm -rf "$G"' EXIT; mkdir -p "$G/bin" "$G/drive/paket" "$G/drive/s78" "$G/drive/s12"; HATA=0
cat > "$G/bin/rclone" <<'R'
#!/usr/bin/env bash
# sahte rclone: gdrive:X -> $SAHTE_DRIVE/X; yalniz hat.sh'in kullandigi komutlar
y() { case "$1" in gdrive:*) echo "$SAHTE_DRIVE/${1#gdrive:}";; *) echo "$1";; esac; }
k="$1"; shift; a=$(y "$1"); b=$(y "${2:-}")
case "$k" in
  copyto) [ -f "$a" ] || exit 3; mkdir -p "$(dirname "$b")"; cp "$a" "$b";;
  copy) mkdir -p "$b"; cp -r "$a/." "$b/";;
  check) diff -rq "$a" "$b" > /dev/null;;
  lsf) [ -z "${SAHTE_403:-}" ] || exit 1; [ -d "$a" ] || exit 3; ls "$a";;
  *) exit 9;;
esac
R
chmod +x "$G/bin/rclone"; export PATH="$G/bin:$PATH" SAHTE_DRIVE="$G/drive"
cp "$PAKET" "$G/drive/paket/p.tar.xz"; cp "$ALTIN" "$G/drive/paket/a.tar.xz"; ASHA=$(sha256sum "$ALTIN" | cut -d' ' -f1)
for c in ARIES_LEO LEO_LEO; do cp "$SEMBOL78/${c}_ana.png" "$G/drive/s78/"; done; for b in ARIES LEO; do cp "$SEMBOL12/$b.png" "$G/drive/s12/"; done
SHA=$(sha256sum "$PAKET" | cut -d' ' -f1)
sip() { "$PY" "$S/sahte_siparis.py" "$1" "$2" "$3" "$4" "$5" "$6" "$7" "$G/k.json"; }
kos() { # AD BEKLENEN_CIKIS CIKTI_KLASORU [PAKET_SHA]
  local rc=0; rm -rf "$G/is"
  PAKET_UZAK=gdrive:paket/p.tar.xz PAKET_SHA="${4:-$SHA}" ALTIN_UZAK=gdrive:paket/a.tar.xz ALTIN_SHA="${ASHA2:-$ASHA}" SEMBOL78_UZAK=gdrive:s78 SEMBOL12_UZAK=gdrive:s12 DUZELTME_UZAK=gdrive:duz DUZELTILEN="${DUZ:-PISCES_SCORPIO}" CIKTI_UZAK="gdrive:$3" \
    bash "$S/hat.sh" "$G/k.json" "$G/is" > "$G/log" 2>&1 || rc=$?
  local n=0; [ -d "$G/drive/$3" ] && n=$(ls "$G/drive/$3" | wc -l)
  local ok=1; [ "$rc" = "$2" ] || ok=0; if [ "$2" = 0 ]; then [ "$n" = "${5:-3}" ] || ok=0; else [ "$n" = "${5:-0}" ] || ok=0; fi
  if grep -qiE 'testanna|testbora|gizli mesaj|9000000001' "$G/log"; then ok=0; echo "SIZINTI: isim / mesaj / siparis no ekranda"; fi
  if [ $ok = 1 ]; then echo "ok   $1 (cikis $rc, $n dosya)"; else echo "HATA $1 (cikis $rc, $n dosya)"; tail -3 "$G/log" | cut -c1-600; HATA=1; fi; }
sip ARIES_LEO "Emerald Night" 5x7 dijital Testanna Testbora "gizli mesaj 1"; kos "dijital siparis" 0 c1
sip LEO_LEO "Pure White" A4 baski Testanna Testbora "gizli mesaj 2"; kos "baski, ayni burc" 0 c2
kos "hedef dolu: ustune yazma yok" 3 c2 "$SHA" 3
SAHTE_403=1 kos "hedef okunamadi (403): yazma yok" 3 c2 "$SHA" 3
kos "paket baska surum" 1 c3 0000000000000000000000000000000000000000000000000000000000000000
sip ARIES_LEO "Champagne Ivory" 5x7 baski Testanna Testbora "gizli mesaj"; kos "eski renk" 2 c4
sip ARIES_LEO "Deep Black" 5x7 baski "Testanna 😀" Testbora "gizli mesaj"; kos "yazi tipinde olmayan isaret" 2 c5
sip ARIES_ARIES "Deep Black" 5x7 baski Testanna Testbora "gizli mesaj"; kos "cizim dosyasi eksik" 3 c6
cp "$SEMBOL78/ARIES_LEO_ana.png" "$G/drive/s78/ARIES_ARIES_ana.png"; kos "yanlis cizim dogru adla" 1 c7
sip ARIES_LEO "Midnight Blue" 5x7 dijital Testanna Testbora "gizli mesaj 3"   # eski altin yalniz yeni altina gecmemis dijital ciftte kaldi (30 Ara: 78 poster yeni altinda); ARIES_LEO dijital de gecerse baska cift secilir
mv "$G/drive/paket/a.tar.xz" "$G/a"; kos "eski altinli cift: yeni altin paketi gerekmez" 0 a1
sed -i 's/"adet": 1/"adet": 1, "altin": 2/' "$G/k.json"; grep -q '"altin": 2' "$G/k.json" || { echo "HATA altin isareti"; HATA=1; }
kos "yeni altin paketi yok" 3 a2; mv "$G/a" "$G/drive/paket/a.tar.xz"
ASHA2=0000000000000000000000000000000000000000000000000000000000000000 kos "yeni altin paketi baska surum" 1 a3
kos "yeni altin" 0 a4
[ -f "$G/is/tasarim/standart/ALTIN2/tablo/ARIES_LEO.npz" ] && ! cmp -s "$G/drive/a1/"*_5x7.jpg "$G/drive/a4/"*_5x7.jpg || { echo "HATA yeni altin dosyasi eskisiyle ayni"; HATA=1; }
sip LEO_ARIES "Burgundy Night" 8x10 set3 Testanna Testbora "gizli mesaj"; kos "3'lu set: 3 pano + onizleme + KAPI" 0 u1 "$SHA" 5
[ "$(ls "$G/drive/u1" | tr '\n' ' ')" = "$(printf 'AstroLoveArt_Leo_Aries_Set_of_3_Burgundy_Night_8x10_%s ' 1_Left.png 2_Center.png 3_Right.png Preview.jpg)KAPI.json " ] || { echo "HATA set dosya adlari"; HATA=1; }
sip LEO_ARIES "Emerald Night" 8x10 set2 "Testanné" Testbora ""; kos "2'li set: 2 pano + onizleme + KAPI" 0 u3 "$SHA" 4
[ "$(ls "$G/drive/u3" | tr '\n' ' ')" = "$(printf 'AstroLoveArt_Leo_Aries_Set_of_2_Emerald_Night_8x10_%s ' 1_Left.png 2_Right.png Preview.jpg)KAPI.json " ] || { echo "HATA 2'li set dosya adlari"; HATA=1; }
mv "$G/drive/paket/a.tar.xz" "$G/a"; kos "3'lu set: yeni altin paketi yok" 3 u2; mv "$G/a" "$G/drive/paket/a.tar.xz"
sip TAURUS "Burgundy Night" 5x7 baski Testanna "" "gizli mesaj"; kos "tek burc: halka cizimleri eksik" 3 t1
cp "$SEMBOL78/"*TAURUS*_ana.png "$G/drive/s78/"; cp "$SEMBOL12/TAURUS.png" "$G/drive/s12/"; kos "tek burc" 0 t2
sip TAURUS "Emerald Night" 5x7 kedi Testanna "" "gizli mesaj"; kos "kedi posteri" 0 h1
sip LEO_ARIES "Pure White" 5x7 kopek Testanna Testbora "gizli mesaj"; kos "kopek ve sahibi" 0 h2
[ -f "$G/drive/h1/AstroLoveArt_Cat_Taurus_Emerald_Night_5x7.png" ] && [ -f "$G/drive/h2/AstroLoveArt_Dog_Leo_with_Aries_Pure_White_5x7.png" ] || { echo "HATA hayvan dosya adlari"; HATA=1; }
sip TAURUS "Burgundy Night" 5x7 baski Testanna "" "gizli mesaj"
cp "$SEMBOL78/ARIES_LEO_ana.png" "$G/drive/s78/LEO_TAURUS_ana.png"; kos "tek burc: halkada yanlis cizim" 1 t3
sip PISCES_SCORPIO "Midnight Blue" 5x7 baski Testanna Testbora "gizli mesaj"; cp "$SEMBOL12/PISCES.png" "$SEMBOL12/SCORPIO.png" "$G/drive/s12/"
cp "$SEMBOL78/PISCES_SCORPIO_ana.png" "$G/drive/s78/"; kos "duzeltilmis cizim klasorde yok: eskisine DUSMEZ" 3 d1
mkdir "$G/drive/duz"; "$PY" -c 'import sys;from PIL import Image;Image.open(sys.argv[1]).save(sys.argv[2],lossless=True,exact=True,method=0)' "$SEMBOL78/PISCES_SCORPIO_ana.png" "$G/drive/duz/PISCES_SCORPIO_ana.webp"
rm "$G/drive/s78/PISCES_SCORPIO_ana.png"; kos "duzeltilmis cizim" 0 d2
if [ -n "${ESKI_OK:-}" ]; then cp "$ESKI_OK" "$G/drive/s78/PISCES_SCORPIO_ana.png"; DUZ=ARIES_ARIES kos "eski oklu cizim" 1 d3; fi
[ $HATA = 0 ] && echo "test_hat PASS" || echo "test_hat FAIL"; exit $HATA
