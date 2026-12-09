#!/bin/bash
# halka_yama bindirme (19 Kas, Midnight Blue halka duzeltmesi): MOTOR_DIZINI (checkout edilmis motor_gpt) ed3c7dfe tabaniyla AYNI ise (ed3c7dfe = d2b414ee + amp_siluet, 9 Ara & kapisi siluet beklenen altin dokusuna gore)
# 5 yamali dosya + halka_kodla.py + kapi_a.py (4 Ara, yalniz HALKA_DUZELT=1 kapi a) kopyalanir. Taban farkliysa (GPT_REF degismis) HICBIR SEY kopyalanmaz, cikis 1 (eski kopyalar yeni koda
# sessizce yazilmasin). Yamalar yalniz HALKA_DUZELT=1 ile devreye girer.
set -euo pipefail
M="${1:-}"; Y="$(cd "$(dirname "$0")" && pwd)"
[ -n "$M" ] && [ -d "$M" ] || { echo "::error::halka_yama: motor dizini yok"; exit 1; }
( cd "$M" && sha256sum -c --quiet "$Y/TABAN_ed3c7dfe.sha256" ) || { echo "::error::halka_yama: motor tabani ed3c7dfe degil, bindirme YOK"; exit 1; }
for f in siparis_uret.py renk_uyum.py olcu.py teslim_jpg.py siparis_kapi.py halka_kodla.py kapi_a.py; do cp "$Y/$f" "$M/$f"; done
echo "halka_yama bindirildi (7 dosya, taban ed3c7dfe; kapi_a.py 4 Ara Kapi-A-3A)"
