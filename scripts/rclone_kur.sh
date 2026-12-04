#!/usr/bin/env bash
# rclone sabit surum kurulumu (4 Ara 2026, O3 G; Merkez karari KARARLAR_20261204_215, plan K13). Siparis is akislarinin TEK rclone
# kurulum yolu: rclone-current / install.sh yerine v1.76.0 linux-amd64.zip indirilir, SHA256 (downloads.rclone.org/v1.76.0/SHA256SUMS,
# Merkez 4 Ara okudu) `sha256sum -c` ile dogrulanir; uyusmazsa kurulum YOK, cikis 1. Sir kullanmaz.
# Ortam (yalniz test): RCLONE_KUR_HEDEF (varsayilan /usr/local/bin), RCLONE_KUR_SUDO (varsayilan sudo; bos = sudo'suz).
set -euo pipefail
SURUM=v1.76.0
SHA=b00f00b3266c3764413afe599d3ec316f6f43b3e0ea8a0bc1d186d2133e46df7
URL="https://downloads.rclone.org/${SURUM}/rclone-${SURUM}-linux-amd64.zip"
HEDEF="${RCLONE_KUR_HEDEF:-/usr/local/bin}"
SUDO="${RCLONE_KUR_SUDO-sudo}"
D=$(mktemp -d)
trap 'rm -rf "$D"' EXIT
curl -fsSL --retry 3 -o "$D/rclone.zip" "$URL"
echo "${SHA}  $D/rclone.zip" | sha256sum -c --status - || { echo "::error title=RCLONE SHA256::rclone ${SURUM} zip SHA256 uyusmuyor; kurulum yok"; exit 1; }
unzip -q -j "$D/rclone.zip" "rclone-${SURUM}-linux-amd64/rclone" -d "$D/b"
$SUDO install -m 755 "$D/b/rclone" "$HEDEF/rclone"
V=$("$HEDEF/rclone" version)
[[ "$V" == "rclone ${SURUM}"* ]] || { echo "::error title=RCLONE SURUM::kurulan rclone ${SURUM} degil"; exit 1; }
echo "${V%%$'\n'*}"
