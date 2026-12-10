#!/bin/bash
# Kullanim: bash scripts/ops/test_dal_yedek_toplu.sh "$PWD/.github/workflows/dal-yedek-toplu.yml"  (18 senaryo; cikis 0 = PASS)
# dal-yedek-toplu.yml yedek adiminin yerel testi: sahte origin (yerel ciplak depo) + sahte rclone + git sarmalayici. Dis ag yok.
# Sahte rclone gercek davranisa gore (emsal scripts/ops/sahte_rclone.py:30-34): lsjson KLASOR; klasor yoksa stderr
# "directory not found" + cikis 3; dosya kaydi Name/Path/ID. copyto iki yon, moveto.
set -uo pipefail
YML=$1; T=$(mktemp -d); trap 'rm -rf "$T"' EXIT
GERCEK_GIT=$(command -v git)
python3 -c 'import sys,yaml; d=yaml.safe_load(open(sys.argv[1])); st=[s for s in d["jobs"]["yedek"]["steps"] if s.get("name","").startswith("Tam bundle")][0]; open(sys.argv[2],"w").write(st["run"])' "$YML" "$T/adim.sh" || exit 1
c(){ git -c user.name=t -c user.email=t@t commit -q "$@"; }
git init -q --bare "$T/o.git"; git clone -q "$T/o.git" "$T/w" 2>/dev/null; cd "$T/w"; git checkout -q -b main
c --allow-empty -m m1; c --allow-empty -m m2; git push -q origin HEAD:refs/heads/main 2>/dev/null
git checkout -q -b is; echo a > a; git add a; c -m is1; git push -q origin is 2>/dev/null
git checkout -q --orphan veri/x; git rm -rqf . 2>/dev/null; echo v > v; git add v; c -m v1; git push -q origin veri/x 2>/dev/null
git checkout -q -b degisen main; echo d > d; git add d; c -m d1; git push -q origin degisen 2>/dev/null
ESKI=$(git rev-parse main); SIS=$(git rev-parse is); SV=$(git rev-parse veri/x); SD=$(git rev-parse degisen)
cd "$T"
mkdir -p "$T/bin"
cat > "$T/bin/rclone" <<'R'
#!/bin/bash
D=$FAKE_DRIVE; yol(){ echo "$D/${1#gdrive:}"; }
a=("$@"); k=$1; shift
while [ "${1:-}" = -q ] || [ "${1:-}" = --files-only ]; do shift; done
case "$k" in
 lsjson) [ -n "${LSHATA:-}" ] && { echo "googleapi: Error 500" >&2; exit 1; }
   d=$(yol "$1"); [ -d "$d" ] || { echo "directory not found" >&2; exit 3; }
   python3 - "$d" "${CIFT:-}" <<'P'
import json,os,sys
d,cift=sys.argv[1],sys.argv[2]; L=[]
for n in sorted(os.listdir(d)):
    if os.path.isfile(os.path.join(d,n)):
        L.append({"Path":n,"Name":n,"Size":os.path.getsize(os.path.join(d,n)),"ID":"sahteid_"+n[:6]})
        if cift and n.endswith(cift): L.append({"Path":n,"Name":n,"ID":"sahteid_cift"})
print(json.dumps(L))
P
   ;;
 copyto) case "$1" in
     gdrive:*) [ -f "$(yol "$1")" ] || { echo "object not found" >&2; exit 3; }; cp "$(yol "$1")" "$2"
               case "$1" in *bundle*) [ -n "${BOZ:-}" ] && echo x >> "$2";; *MANIFEST*) [ -n "${BOZ_MANIFEST:-}" ] && echo x >> "$2";; esac; exit 0;;
     *) mkdir -p "$(dirname "$(yol "$2")")"; cp "$1" "$(yol "$2")";; esac;;
 moveto) [ -f "$(yol "$1")" ] || exit 3; mv "$(yol "$1")" "$(yol "$2")";;
 *) echo "sahte rclone: bilinmeyen $k" >&2; exit 9;;
esac
R
cat > "$T/bin/git" <<G
#!/bin/bash
# sarmalayici: BOZ_BUNDLE (bundle yarisina kesilir), BOZ_UC (ilk ref baska commit'e cevrilerek bundle), BOZ_SIG (--unshallow etkisiz)
if [ -n "\${BOZ_SIG:-}" ] && [ "\$1" = fetch ] && printf '%s\n' "\$@" | grep -qx -- --unshallow; then exit 0; fi
if [ -n "\${BOZ_UC:-}" ] && [ "\$1" = bundle ] && [ "\$2" = create ]; then
  refs=\$(cat); r1=\$(printf '%s\n' "\$refs" | head -1); "$GERCEK_GIT" update-ref "\$r1" "\$("$GERCEK_GIT" rev-parse refs/remotes/origin/main)"
  printf '%s\n' "\$refs" | "$GERCEK_GIT" "\$@"; exit \$?
fi
"$GERCEK_GIT" "\$@"; rc=\$?
if [ -n "\${BOZ_BUNDLE:-}" ] && [ "\$1" = bundle ] && [ "\$2" = create ]; then f="\$4"; [ "\$3" != -q ] && f="\$3"; s=\$(stat -c %s "\$f"); truncate -s \$((s/2)) "\$f"; fi
exit \$rc
G
chmod +x "$T/bin/rclone" "$T/bin/git"
kos(){ # $1 liste, sonra VAR=deger ciftleri. ONCEDEN=<ad>: Drive'da onceden dosya; FAZLA_REF=1: klonda artik ref
  local L=$1; shift; rm -rf "$T/k" "$T/drive" "$T/rt"; mkdir -p "$T/drive"
  "$GERCEK_GIT" clone -q --depth 1 -b main "file://$T/o.git" "$T/k" 2>/dev/null; mkdir -p "$T/k/config"
  printf "$L" > "$T/k/config/dal_yedek_20261125.tsv"
  [ -n "${ONCEDEN:-}" ] && { mkdir -p "$T/drive/H/A"; echo eski > "$T/drive/H/A/$ONCEDEN"; }
  [ -n "${FAZLA_REF:-}" ] && "$GERCEK_GIT" -C "$T/k" update-ref refs/yedek/fazla HEAD
  ( cd "$T/k" && env PATH="$T/bin:$PATH" FAKE_DRIVE="$T/drive" GRUP=A HEDEF=gdrive:H LISTE=config/dal_yedek_20261125.tsv RUNNER_TEMP="$T/rt" "$@" bash -e "$T/adim.sh" > "$T/out" 2>&1 ); echo $?; }
F=0; ok(){ echo "PASS $1"; }; no(){ echo "FAIL $1"; cat "$T/out"; F=1; }
B=DAL_YEDEK_A_20261125.bundle; M="$T/drive/H/MANIFEST_A.tsv"
L2="grup\tdal\tsha\nA\tis\t$SIS\nA\tveri/x\t$SV\nC1\tdegisen\t$SD\n"
r=$(kos "$L2"); { [ "$r" = 0 ] && grep -q "OZET A: bundle .* PASS 2/2" "$T/out" && [ -f "$T/drive/H/A/$B" ] && [ ! -e "$T/drive/H/A/$B.yukleniyor" ]; } && ok "1 klasor yokken (directory not found) PASS, gecici ad kalmadi" || no "1 rc=$r"
[ "$(awk -F'\t' 'NR>1 && $4=="PASS" && $8=="sahteid_DAL_YE"' "$M" 2>/dev/null | wc -l)" = 2 ] && ok "2 manifest 2 satir + kimlik" || no 2
( rm -rf "$T/geri"; "$GERCEK_GIT" init -q "$T/geri" && cd "$T/geri" && "$GERCEK_GIT" fetch -q "$T/drive/H/A/$B" 'refs/yedek/*:refs/yedek/*' \
  && [ "$("$GERCEK_GIT" rev-parse refs/yedek/is)" = "$SIS" ] && [ "$("$GERCEK_GIT" rev-parse refs/yedek/veri/x)" = "$SV" ] ) && ok "3 yml:9 geri donus tarifi bos depoda calisir" || no 3
r=$(kos "grup\tdal\tsha\nA\tdegisen\t$ESKI\nA\tyok-dal\t$SIS\nA\tis\t$SIS\n"); { [ "$r" = 1 ] && grep -q "degisen FARK" "$T/out" && grep -q "yok-dal YOK" "$T/out" \
  && [ "$(awk -F'\t' '$2=="is" && $4=="PASS"' "$M" | wc -l)" = 1 ] && [ "$(awk -F'\t' '$2=="degisen" && $4=="FARK"' "$M" | wc -l)" = 1 ]; } && ok "4 FARK/YOK rc1, digeri yedeklenir" || no "4 rc=$r"
r=$(kos "$L2" BOZ=1); { [ "$r" = 1 ] && grep -q "Drive kopyasi farkli" "$T/out" && [ ! -f "$M" ] && [ ! -f "$T/drive/H/A/$B" ]; } && ok "5 bozuk Drive kopyasi DUR, son ad yok, manifest yok" || no "5 rc=$r"
r=$(ONCEDEN=$B kos "$L2"); { [ "$r" = 1 ] && grep -q "ayni adli dosya var" "$T/out"; } && ok "6 hedefte ayni son ad DUR" || no "6 rc=$r"
r=$(ONCEDEN=$B.yukleniyor kos "$L2"); { [ "$r" = 1 ] && grep -q "ayni adli dosya var" "$T/out"; } && ok "7 hedefte gecici ad DUR" || no "7 rc=$r"
r=$(kos "$L2" CIFT=.yukleniyor); { [ "$r" = 1 ] && grep -q "gecici dosya Drive'da tek degil" "$T/out"; } && ok "8 yukleme sonrasi cift kayit DUR" || no "8 rc=$r"
r=$(kos "$L2" CIFT=.bundle); { [ "$r" = 1 ] && grep -q "son ad tek degil" "$T/out"; } && ok "9 tasima sonrasi cift kayit DUR" || no "9 rc=$r"
r=$(kos "$L2" LSHATA=1); { [ "$r" = 1 ] && grep -q "klasor okunamadi" "$T/out"; } && ok "10 lsjson baska hata (cikis 1) DUR" || no "10 rc=$r"
r=$(kos "$L2" BOZ_BUNDLE=1); { [ "$r" = 1 ] && grep -q "verify FAIL\|acilamadi (bozuk)" "$T/out" && [ ! -d "$T/drive/H/A" ]; } && ok "11 bozuk bundle DUR, yukleme yok" || no "11 rc=$r"
r=$(kos "$L2" BOZ_UC=1); { [ "$r" = 1 ] && grep -q "bundle'da yok/farkli" "$T/out" && [ ! -d "$T/drive/H/A" ]; } && ok "12 bundle'da uc farkli DUR" || no "12 rc=$r"
r=$(FAZLA_REF=1 kos "$L2"); { [ "$r" = 1 ] && grep -q "ref sayisi" "$T/out"; } && ok "13 artik ref (sayi farki) DUR" || no "13 rc=$r"
r=$(kos "$L2" BOZ_SIG=1); { [ "$r" = 1 ] && grep -q "hala sig" "$T/out"; } && ok "14 depo sig kalirsa DUR" || no "14 rc=$r"
r=$(kos "$L2" BOZ_MANIFEST=1); { [ "$r" = 1 ] && grep -q "manifest Drive kopyasi farkli" "$T/out"; } && ok "15 manifest geri okuma farkli DUR" || no "15 rc=$r"
r=$(kos "grup\tdal\tsha\nC1\tis\t$SIS\n"); { [ "$r" = 1 ] && grep -q "satir yok: DUR" "$T/out"; } && ok "16 bos grup DUR" || no 16
r=$(kos "grup\tdal\tsha\nA\tis\t$SIS\nA\tveri/x\t$SV"); { [ "$r" = 1 ] && grep -q "okunan 1 != beklenen 2" "$T/out"; } && ok "17 son satir yeni satirsiz DUR" || no "17 rc=$r"
r=$(kos "$L2"); grep -q "sahteid\|gdrive" "$T/out" && no "18 logda kimlik/yol" || ok "18 logda kimlik/yol yok"
exit $F
