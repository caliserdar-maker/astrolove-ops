#!/usr/bin/env bash
# pdftoppm (poppler) yoksa kurar: takvimin kendi PDF kontrolu onunla okur (24 Ara 2026: GitHub makinesinde yoktu, dijital takvim durdu). Cagiran hat.sh.
set -eu
command -v pdftoppm > /dev/null || sudo apt-get install -y -qq poppler-utils > /dev/null
command -v pdftoppm > /dev/null
