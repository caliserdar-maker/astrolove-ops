#!/usr/bin/env bash
# PDF basan urunlerin tarayicisi (24 Ara 2026; cagiran hat.sh). Surum sabit: tasarim bu surumle onaylandi (Chromium 1243).
# Kullanim: pdf_ortam.sh KLASOR      sonra NODE_PATH=KLASOR/node_modules. Siparis bilgisi almaz.
set -euo pipefail
command -v pdftotext > /dev/null || sudo apt-get install -y -qq poppler-utils > /dev/null
mkdir -p "$1"; cd "$1"
npm install --no-audit --no-fund --loglevel=error --prefix . playwright@1.63.0 > /dev/null
[ -n "${PLAYWRIGHT_BROWSERS_PATH:-}" ] || node_modules/.bin/playwright install chromium > /dev/null
NODE_PATH="$PWD/node_modules" node -e 'const {chromium}=require("playwright");chromium.launch().then(async b=>{const p=await b.newPage();await p.pdf();await b.close()}).catch(()=>process.exit(1))'
