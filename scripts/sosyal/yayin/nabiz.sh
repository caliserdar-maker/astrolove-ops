#!/usr/bin/env bash
# Sosyal yayin nabiz zinciri (17 Ara olcumu: GitHub zamanli tetikleme bu depoda gunde 2-4 kez, 7-16 Ara arasi hic;
# 30 dk'lik cron'a guvenilemez). Her ARA_SN saniyede bir sosyal-yayin (mod=yayin, kuru=false) tetikler; TUR tur sonra
# kendini (sosyal-yayin-nabiz) yeniden tetikler. Yayin guvenligi degismez: tetiklenen kosu SOSYAL_YAYIN_ACIK ve YAYIN_* anahtarlarini
# kendi basinda okur (kapaliysa hicbir sey paylasilmaz). Zincirin durmasi: her turdan once SOSYAL_YAYIN_ACIK okunur;
# true degilse zincir yeniden tetiklenmeden biter (Dur proseduru: anahtar false -> en gec ARA_SN icinde durur).
# Girdi (ortam): GH_TOKEN (actions: write, tetikleme), OKU_TOKEN (degisken okuma), GH_REPO, REF, TUR, ARA_SN, DENEME_SN.
# Zincirin ilk turunda sosyal-link-kontrol (K5 LINK_DURUM tazeligi) da tetiklenir.
set -uo pipefail
TUR="${TUR:-11}"
ARA_SN="${ARA_SN:-1800}"
REF="${REF:-main}"
[ -n "${GH_REPO:-}" ] || { echo "::error::GH_REPO bos"; exit 1; }
[ -n "${OKU_TOKEN:-}" ] || { echo "::error::OKU_TOKEN bos"; exit 1; }
[[ "$TUR" =~ ^[1-9][0-9]*$ ]] && [[ "$ARA_SN" =~ ^[0-9]+$ ]] || { echo "::error::TUR/ARA_SN bicimi"; exit 1; }

DENEME_SN="${DENEME_SN:-15 45}"   # okuma ve zincir tetiklemesi 3 deneme; aradaki beklemeler artan (17 Ara takip PR'i d)
[[ "$DENEME_SN" =~ ^[0-9]+\ [0-9]+$ ]] || { echo "::error::DENEME_SN bicimi"; exit 1; }
read -r BEK1 BEK2 <<< "$DENEME_SN"

anahtar1() {   # cikis 0 = true, 1 = true degil, 2 = okunamadi
  local v
  v=$(GH_TOKEN="$OKU_TOKEN" gh variable get SOSYAL_YAYIN_ACIK --repo "$GH_REPO" 2>/dev/null) || return 2
  [ "$v" = "true" ] && return 0 || return 1
}

anahtar() {   # okunamazsa (2) artan beklemeyle en cok 3 deneme; true/false sonucu yeniden denenmez
  local rc
  anahtar1; rc=$?; [ "$rc" != 2 ] && return $rc
  echo "::warning::SOSYAL_YAYIN_ACIK okunamadi; $BEK1 sn sonra yeniden (2/3)"; sleep "$BEK1"
  anahtar1; rc=$?; [ "$rc" != 2 ] && return $rc
  echo "::warning::SOSYAL_YAYIN_ACIK okunamadi; $BEK2 sn sonra yeniden (3/3)"; sleep "$BEK2"
  anahtar1
}

zincir() {   # kendini yeniden tetikleme: en cok 3 deneme, artan bekleme
  gh workflow run sosyal-yayin-nabiz.yml --repo "$GH_REPO" --ref "$REF" && return 0
  echo "::warning::nabiz kendini tetikleyemedi; $BEK1 sn sonra yeniden (2/3)"; sleep "$BEK1"
  gh workflow run sosyal-yayin-nabiz.yml --repo "$GH_REPO" --ref "$REF" && return 0
  echo "::warning::nabiz kendini tetikleyemedi; $BEK2 sn sonra yeniden (3/3)"; sleep "$BEK2"
  gh workflow run sosyal-yayin-nabiz.yml --repo "$GH_REPO" --ref "$REF"
}

for ((i = 1; i <= TUR; i++)); do
  anahtar; rc=$?
  if [ "$rc" = 2 ]; then echo "::error::SOSYAL_YAYIN_ACIK okunamadi; zincir durdu (zamanli nabiz yeniden baslatir)"; exit 1; fi
  if [ "$rc" = 1 ]; then echo "nabiz $i/$TUR: SOSYAL_YAYIN_ACIK kapali; zincir bitti, yeniden tetikleme yok"; exit 0; fi
  if [ "$i" = 1 ]; then   # K5: LINK_DURUM.json 30 saatten taze kalsin (gunluk cron'a guvenilmez); zincir basina 1 salt okuma kosusu
    if gh workflow run sosyal-link-kontrol.yml --repo "$GH_REPO" --ref "$REF"; then echo "nabiz: sosyal-link-kontrol tetiklendi"
    else echo "::warning::nabiz: sosyal-link-kontrol tetiklenemedi (K5 bayatlarsa yayin LINK der, satir sonra yeniden denenir)"; fi
  fi
  if gh workflow run sosyal-yayin.yml --repo "$GH_REPO" --ref "$REF" -f mod=yayin -f kuru=false; then
    echo "nabiz $i/$TUR: sosyal-yayin tetiklendi $(date -u +%H:%M)"
  else
    echo "::warning::nabiz $i/$TUR: sosyal-yayin tetiklenemedi; sonraki turda yeniden"
  fi
  [ "$i" -lt "$TUR" ] && sleep "$ARA_SN"
done

anahtar; rc=$?
if [ "$rc" != 0 ]; then echo "nabiz: son kontrolde anahtar kapali/okunamadi (rc=$rc); yeniden tetikleme yok"; [ "$rc" = 2 ] && exit 1; exit 0; fi
zincir || { echo "::error::nabiz kendini yeniden tetikleyemedi (3 deneme); yedek cron */10 yeniden baslatir"; exit 1; }
echo "nabiz: zincir yeniden tetiklendi"
