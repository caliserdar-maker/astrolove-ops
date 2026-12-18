#!/bin/bash
# halka_yama bindirme (19 Kas, Midnight Blue halka duzeltmesi): MOTOR_DIZINI (checkout edilmis motor_gpt) aed20f78 tabaniyla AYNI ise (aed20f78 = d05dccb0 + amp_beklenen olcum adimi fail-closed, #108 takip; d05dccb0 = 98383b69 + isimsiz siparis z dict duzeltmesi + DUSUK_PAY 0.125, #108 5. tur; 98383b69 = ed3c7dfe + amp_beklenen 10 Ara & kapisi beklenen goruntu; ed3c7dfe = d2b414ee + amp_siluet)
# 5 yamali dosya + halka_kodla.py + kapi_a.py (4 Ara, yalniz HALKA_DUZELT=1 kapi a) kopyalanir. Taban farkliysa (GPT_REF degismis) HICBIR SEY kopyalanmaz, cikis 1 (eski kopyalar yeni koda
# sessizce yazilmasin). Yamalar yalniz HALKA_DUZELT=1 ile devreye girer.
set -euo pipefail
M="${1:-}"; Y="$(cd "$(dirname "$0")" && pwd)"
[ -n "$M" ] && [ -d "$M" ] || { echo "::error::halka_yama: motor dizini yok"; exit 1; }
( cd "$M" && sha256sum -c --quiet "$Y/TABAN_aed20f78.sha256" ) || { echo "::error::halka_yama: motor tabani aed20f78 degil, bindirme YOK"; exit 1; }
for f in siparis_uret.py renk_uyum.py olcu.py teslim_jpg.py siparis_kapi.py halka_kodla.py kapi_a.py doku_esle.py kapi_db_pw.py leke_esleme.py; do cp "$Y/$f" "$M/$f"; done
echo "halka_yama bindirildi (10 dosya, taban aed20f78; kapi_a.py 4 Ara Kapi-A-3A; doku_esle.py 19 Ara, kapi_db_pw.py L iki kol + leke_esleme.py 18 Ara: yalniz DOKU_ESLE=1)"
