#!/usr/bin/env bash
# siparis-otomatik.yml "Girdi + karar" adimi (5 Ara 2026). Kullanim: girdi.sh KAYNAK RECEIPT OLAY_DOSYASI   (RECEIPT maskeli; bos olabilir)
# Yazar (yalniz runner, umask 077): /tmp/g/R, /tmp/g/IZ, /tmp/g/ETIKET, /tmp/g/KISISEL.json, /tmp/g/karar.json, /tmp/g/istek.json.
# GITHUB_ENV: YOL ALT RENK OLCU TESLIM CIFT FMT URUN (kisisel deger YOK). 19 Ara KV: URUN=kanvas ise siparis_v2 yolu turetilmis KISISEL'i
# (Format = poster uretim formati, urun=kanvas) OKUMA_<kosu>'ya yazar (etsy ve degisken); kanvas dosyasi bekle.py'de (kanvas.py + K kapilari). Belirsiz girdi: bekle.py belirsiz kaydi + cikis 1 (URETILMEZ).
# Deger basmaz: Python betikleri ONCE ::add-mask:: basar, sonra yalniz True/False ve alan adi.
set -euo pipefail
K="$1"; R="$2"; E="$3"
S="$(cd "$(dirname "$0")" && pwd)"; PY="${PY:-/tmp/vo/bin/python}"; G="${G_DIZIN:-/tmp/g}"
umask 077; mkdir -p "$G"
test_no_ayir() {                                     # madde 9: tekil TEST no 9000xxxxxx; uc cikti kokunde ve durumda kullanilmamis
  local n p l1 l2 l3
  l1=$(rclone lsf "gdrive:ASTROLOVE/SIPARIS" --dirs-only) || return 1
  l2=$(rclone lsf "gdrive,root_folder_id=12N9iS2i4byMbkH5c0Inmni_nIv2zyTzH:SIPARIS_ISIM/GPT" --dirs-only) || return 1
  l3=$(rclone lsf "gdrive:ASTROLOVE/TEMP/SIPARIS_ISIM/DIJITAL" --dirs-only) || return 1
  for p in 1 2 3 4 5; do
    n="9000$(python3 -c 'import secrets;print(f"{secrets.randbelow(10**6):06d}")')"
    if ! grep -qx "$n/" <<< "$l1" && ! grep -qx "AstroLoveArt_$n/" <<< "$l2" && ! grep -qx "$n/" <<< "$l3"; then echo "$n"; return 0; fi
  done
  return 1
}
YN=0
if [ "$K" = "degisken" ]; then                                       # yeniden_uret yalniz form (degisken) kosusunda; etsy kosusunda YOK sayilir
  YN=$(jq -r '.inputs.yeniden_uret // false' "$E"); if [ "$YN" = "true" ]; then YN=1; else YN=0; fi
fi
if [ "$K" = "degisken" ]; then
  jq '.inputs | {burc1, burc2, isim1, isim2, mesaj, renk, olcu, teslim}' "$E" > "$G/degisken.json"
  if [ -z "$R" ]; then
    [[ "${ANAHTAR:-}" =~ ^f[0-9a-f]{15}$ ]] || { echo "::error::form anahtari yok"; exit 1; }
    YENIDEN="$YN" python3 "$S/sahiplen.py" form "$ANAHTAR"             # ayni form daha once PASS: ikinci DUR (KARARLAR_79 madde 3; yeniden_uret haric)
    echo "FORM_ANAHTAR=$ANAHTAR" >> "$GITHUB_ENV"                     # bekle.py PASS'i form durumuna kalici yazar
    R=$(test_no_ayir) || { echo "::error::tekil TEST no ayrilamadi (Drive listesi okunamadi)"; exit 1; }; ET="TEST $R"
  else ET="$R"; fi
  echo "::add-mask::$R"
  printf %s "$R" > "$G/R"; printf %s "$ET" > "$G/ETIKET"
  DRC=0; "$PY" "$S/otomatik_girdi.py" degisken "$G/degisken.json" "$R" "$G/KISISEL.json" || DRC=$?
  rm -f "$G/degisken.json"
  if [ "$DRC" != "0" ]; then printf '{"belirsiz": true, "sebep": ["degisken kapisi FAIL (DEGISKEN satiri)"]}' > "$G/karar.json"; fi
else
  [[ "$R" =~ ^[0-9]+$ ]] || { echo "::error::receipt"; exit 1; }
  printf %s "$R" > "$G/R"; printf %s "$R" > "$G/ETIKET"
  O="gdrive:ASTROLOVE/SIPARIS/$R"
  OK_=$(rclone lsf "$O" --dirs-only 2>/dev/null | grep -E '^OKUMA_[0-9]+/$' | sort -V | tail -1 || true)
  [ -n "$OK_" ] || { echo "::error::siparisin OKUMA klasoru yok (once tarama ya da siparis-kisisel-oku)"; exit 1; }
  rclone copy "$O/$OK_" "$G" --include KISISEL.json -q
  [ -s "$G/KISISEL.json" ] || { echo "::error::KISISEL.json yok"; exit 1; }
  DRC=0
fi
IZ=$(R="$R" python3 -c 'import sys;sys.path.insert(0,sys.argv[1]);import os,ortak;print(ortak.iz(os.environ["R"]))' "$S")
[ -n "$IZ" ] || { echo "::error::SIPARIS_IZ_ANAHTARI yok: durum / cift islem izi kurulamaz"; exit 1; }
printf %s "$IZ" > "$G/IZ"
# Sahiplenme (inceleme ORTA 4): ayni siparisi ayni anda iki kosu uretmez; DENEME GITHUB_ENV'e (fail-closed durum okumasi)
YENIDEN="$YN" python3 "$S/sahiplen.py" "$K" "$IZ"
KRC=0
if [ "$DRC" = "0" ]; then "$PY" "$S/otomatik_girdi.py" karar "$G/KISISEL.json" "$R" "$G/karar.json" "$G/istek.json" || KRC=$?; else KRC=2; fi
if [ "$KRC" != "0" ]; then
  echo "::error title=BELIRSIZ::girdi belirsiz / kural disi: URETILMEDI. Serdar degisken yazsin (sebep gizli Drive OFIS/SIPARIS_LINKLER.csv)"
  R="$R" IZ="$IZ" ETIKET="$(cat "$G/ETIKET")" KARAR="$G/karar.json" TUR="$K" python3 "$S/bekle.py" belirsiz || true
  exit 1
fi
for k in yol cift renk olcu teslim fmt; do v=$(jq -r ".$k" "$G/karar.json"); [ -n "$v" ] && [ "$v" != "null" ] || { echo "::error::karar $k bos"; exit 1; }; done
Y=$(jq -r .yol "$G/karar.json"); RK=$(jq -r .renk "$G/karar.json"); UR=$(jq -r '.urun // "poster"' "$G/karar.json")
case "$UR" in poster|kanvas) ;; *) echo "::error::karar urun bilinmiyor"; exit 1;; esac
ALT=""; if [ "$Y" = "giris" ]; then case "$RK" in DEEP_BLACK|PURE_WHITE) ALT=yeni;; *) ALT=eski;; esac; fi
{ echo "YOL=$Y"; echo "ALT=$ALT"; echo "RENK=$RK"; echo "OLCU=$(jq -r .olcu "$G/karar.json")"; echo "TESLIM=$(jq -r .teslim "$G/karar.json")"
  echo "CIFT=$(jq -r .cift "$G/karar.json")"; echo "FMT=$(jq -r .fmt "$G/karar.json")"; echo "URUN=$UR"; } >> "$GITHUB_ENV"
if [ "$UR" = "kanvas" ] && [ "$Y" = "siparis_v2" ] && [ -s "$G/KISISEL_URETIM.json" ]; then   # kanvas: motor turetilmis dosyayi okur (Format = uretim)
  rclone copyto "$G/KISISEL_URETIM.json" "gdrive:ASTROLOVE/SIPARIS/$R/OKUMA_${GITHUB_RUN_ID}/KISISEL.json" -q
elif [ "$K" = "degisken" ] && [ "$Y" = "siparis_v2" ]; then       # siparis_v2 kisisellestirmeyi gizli OKUMA klasorunden okur (tek hat)
  rclone copy "$G/KISISEL.json" "gdrive:ASTROLOVE/SIPARIS/$R/OKUMA_${GITHUB_RUN_ID}" -q
fi
echo "::notice title=YOL::$RK $(jq -r .olcu "$G/karar.json") $(jq -r .teslim "$G/karar.json") $UR -> $Y${ALT:+ $ALT}"
