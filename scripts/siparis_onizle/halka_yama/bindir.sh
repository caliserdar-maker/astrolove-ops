#!/bin/bash
# halka_yama bindirme (19 Kas, Midnight Blue halka duzeltmesi): MOTOR_DIZINI (checkout edilmis motor_gpt) 98383b69 tabaniyla AYNI ise (98383b69 = ed3c7dfe + amp_beklenen 10 Ara & kapisi beklenen goruntu; ed3c7dfe = d2b414ee + amp_siluet)
# 5 yamali dosya + halka_kodla.py + kapi_a.py (4 Ara, yalniz HALKA_DUZELT=1 kapi a) kopyalanir. Taban farkliysa (GPT_REF degismis) HICBIR SEY kopyalanmaz, cikis 1 (eski kopyalar yeni koda
# sessizce yazilmasin). Yamalar yalniz HALKA_DUZELT=1 ile devreye girer.
set -euo pipefail
M="${1:-}"; Y="$(cd "$(dirname "$0")" && pwd)"
[ -n "$M" ] && [ -d "$M" ] || { echo "::error::halka_yama: motor dizini yok"; exit 1; }
( cd "$M" && sha256sum -c --quiet "$Y/TABAN_98383b69.sha256" ) || { echo "::error::halka_yama: motor tabani 98383b69 degil, bindirme YOK"; exit 1; }
for f in siparis_uret.py renk_uyum.py olcu.py teslim_jpg.py siparis_kapi.py halka_kodla.py kapi_a.py; do cp "$Y/$f" "$M/$f"; done
echo "halka_yama bindirildi (7 dosya, taban 98383b69; kapi_a.py 4 Ara Kapi-A-3A)"
