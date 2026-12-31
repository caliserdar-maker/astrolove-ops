#!/usr/bin/env bash
# Sosyal yayin nabiz zinciri (17 Ara olcumu: GitHub zamanli tetikleme bu depoda gunde 2-4 kez, 7-16 Ara arasi hic;
# 30 dk'lik cron'a guvenilemez). Her ARA_SN saniyede bir sosyal-yayin (mod=yayin, kuru=false) tetikler; TUR tur sonra
# kendini (sosyal-yayin-nabiz) yeniden tetikler. Yayin guvenligi degismez: tetiklenen kosu SOSYAL_YAYIN_ACIK ve YAYIN_* anahtarlarini
# kendi basinda okur (kapaliysa hicbir sey paylasilmaz). Zincirin durmasi: her turdan once SOSYAL_YAYIN_ACIK okunur;
# true degilse zincir yeniden tetiklenmeden biter (Dur proseduru: anahtar false -> en gec ARA_SN icinde durur).
# Girdi (ortam): GH_TOKEN (actions: write, tetikleme), OKU_TOKEN (degisken okuma), GH_REPO, REF, TUR, ARA_SN.
set -uo pipefail
TUR="${TUR:-11}"
ARA_SN="${ARA_SN:-1800}"
REF="${REF:-main}"
[ -n "${GH_REPO:-}" ] || { echo "::error::GH_REPO bos"; exit 1; }
[ -n "${OKU_TOKEN:-}" ] || { echo "::error::OKU_TOKEN bos"; exit 1; }
[[ "$TUR" =~ ^[1-9][0-9]*$ ]] && [[ "$ARA_SN" =~ ^[0-9]+$ ]] || { echo "::error::TUR/ARA_SN bicimi"; exit 1; }

anahtar() {   # cikis 0 = true, 1 = true degil, 2 = okunamadi
  local v
  v=$(GH_TOKEN="$OKU_TOKEN" gh variable get SOSYAL_YAYIN_ACIK --repo "$GH_REPO" 2>/dev/null) || return 2
  [ "$v" = "true" ] && return 0 || return 1
}

for ((i = 1; i <= TUR; i++)); do
  anahtar; rc=$?
  if [ "$rc" = 2 ]; then echo "::error::SOSYAL_YAYIN_ACIK okunamadi; zincir durdu (zamanli nabiz yeniden baslatir)"; exit 1; fi
  if [ "$rc" = 1 ]; then echo "nabiz $i/$TUR: SOSYAL_YAYIN_ACIK kapali; zincir bitti, yeniden tetikleme yok"; exit 0; fi
  if gh workflow run sosyal-yayin.yml --repo "$GH_REPO" --ref "$REF" -f mod=yayin -f kuru=false; then
    echo "nabiz $i/$TUR: sosyal-yayin tetiklendi $(date -u +%H:%M)"
  else
    echo "::warning::nabiz $i/$TUR: sosyal-yayin tetiklenemedi; sonraki turda yeniden"
  fi
  # Gunluk paylasim sistemi (gunluk.py): kosu AYAR.json zamanli_paylasim anahtarini kendisi okur, kapaliysa hicbir sey paylasmaz
  gh workflow run gunluk-paylasim.yml --repo "$GH_REPO" --ref "$REF" -f mod=zamanli || echo "::warning::gunluk-paylasim tetiklenemedi"
  [ "$i" -lt "$TUR" ] && sleep "$ARA_SN"
done

anahtar; rc=$?
if [ "$rc" != 0 ]; then echo "nabiz: son kontrolde anahtar kapali/okunamadi (rc=$rc); yeniden tetikleme yok"; [ "$rc" = 2 ] && exit 1; exit 0; fi
gh workflow run sosyal-yayin-nabiz.yml --repo "$GH_REPO" --ref "$REF" || { echo "::error::nabiz kendini yeniden tetikleyemedi"; exit 1; }
echo "nabiz: zincir yeniden tetiklendi"
