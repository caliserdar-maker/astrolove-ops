#!/usr/bin/env python3
"""camstd-taslak-yaz.yml + camstd_durum_kapi.py testi (Merkez 10 Ara: --yaz is akisi). ETSY YOK, Drive YOK, ag kapali.
Is akisinin kabuk adimlari YAML'dan cikarilir ve is akisinin kabuguyla (bash -e) sahte rclone / curl / gh ile kosulur.
W1 yapi: yalniz workflow_dispatch; izin actions+contents read; concurrency / schedule yok; Etsy kilit kumesinde; onay kapisi checkout'tan
   once; sira girdi < kilit < token + DURUM < Etsy; token tek yerde; inputs yalniz env ile; CAMSTD_YAZ_ONAY yalniz onay girdisinden
W2 onay ve girdi kapisi: bilinen PASS + bilinen FAIL (onay != mod, bos onay, pilot onay bicimi, sure, yol)
W3 token + DURUM adimi: DURUM yok / var / bozuk / liste okunamadi / coklu; profil-olustur DURUM'a bakmaz
W4 Etsy adimi: betige giden argv + CAMSTD_YAZ_ONAY / CAMSTD_ONAYLI_TAMAM (kaydedici python3)
W5 kapanis adimi: DURUM kapisi PASS -> Drive'a yazilir; okunmadan olusan / geri giden / ilk kosuda araya giren DURUM -> yazilmaz, cikis 1;
   ciktida sir -> cikti yazilmaz; yenilenen token geri yazilir
W6 camstd_durum_kapi: sema + sir + geri gitme bilinen PASS / FAIL
Calistir: python3 scripts/etsy/test_camstd_yaz_wf.py"""
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
from pathlib import Path


def _ag_yok(*a, **k):
    raise AssertionError("gercek ag acilmaya calisildi")


socket.socket.connect = _ag_yok          # TEST AGI (CLAUDE.md): surecte ag kapali
socket.create_connection = _ag_yok
socket.getaddrinfo = _ag_yok

import yaml  # noqa: E402

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
YML = ROOT / ".github/workflows/camstd-taslak-yaz.yml"
sys.path.insert(0, str(HERE))
import camstd_durum_kapi as DK  # noqa: E402
import kilit_bekle  # noqa: E402

SONUC = []
O = "gdrive:ASTROLOVE/TEMP/CAM_STD_20261209/TASLAK"
PO = "CAM-CANCER_LIBRA:7000000001,STD-CANCER_LIBRA:7000000002"


def k(ad, kosul, d=""):
    SONUC.append(bool(kosul))
    print(("PASS " if kosul else "FAIL ") + ad + ("" if kosul else f" | {str(d)[:400]}"), flush=True)


# sahte rclone (davranis: rclone belgesi + ornament-taslak / camstd-taslak-kuru loglari): copyto indir/yukle, copy dizin,
# lsf <yol> --files-only|--dirs-only --include <ad> (eslesen dosya adlari / "dizin/" satir satir; yol yoksa hata 3), copy --files-from
# (yalniz listedeki goreli dosyalar). RBOZ: lsf (her lsf 5) | lsf3 (her lsf 3) | lsf3ilk (yalniz ilk lsf 3) | yukle
# | durum (yalniz DURUM.json yuklemesi 5; obur yuklemeler basarili)
SAHTE_RCLONE = r'''#!/bin/bash
echo "$*" >> "$RLOG"
uz() { local s="${1#gdrive:}"; printf '%s' "$FAKE/$s"; }
case "$1" in
  copyto) if [ "${2#gdrive:}" != "$2" ]; then [ -f "$(uz "$2")" ] || exit 3; mkdir -p "$(dirname "$3")"; cp "$(uz "$2")" "$3"
          else [ "$RBOZ" = yukle ] && exit 5; [ "$RBOZ" = durum ] && [ "${3##*/}" = DURUM.json ] && exit 5
            mkdir -p "$(dirname "$(uz "$3")")"; cp "$2" "$(uz "$3")"; fi ;;
  copy) ff=""; for ((i = 1; i <= $#; i++)); do [ "${!i}" = --files-from ] && { j=$((i + 1)); ff="${!j}"; }; done
        if [ "${2#gdrive:}" != "$2" ]; then [ -d "$(uz "$2")" ] || exit 3; mkdir -p "$3"
          if [ -n "$ff" ]; then while IFS= read -r r; do [ -n "$r" ] || continue; [ -f "$(uz "$2")/$r" ] || continue
              mkdir -p "$3/$(dirname "$r")"; cp "$(uz "$2")/$r" "$3/$r"; done < "$ff"
          else cp -r "$(uz "$2")/." "$3/"; fi
        else [ "$RBOZ" = yukle ] && exit 5; mkdir -p "$(uz "$3")"; cp -r "$2/." "$(uz "$3")/"; fi ;;
  lsf) [ "$RBOZ" = lsf ] && exit 5; [ "$RBOZ" = lsf3 ] && exit 3
       if [ "$RBOZ" = lsf3ilk ] && [ ! -e "$FAKE/.lsf_ilk" ]; then : > "$FAKE/.lsf_ilk"; exit 3; fi
       d="$(uz "$2")"; [ -e "$d" ] && [ ! -d "$d" ] && exit 1; [ -d "$d" ] || exit 3; inc=""; tur=f   # dosya yolu: gercek rclone 1 (11 Ara olcum, test_rclone_lsf_filtre)
       for ((i = 3; i <= $#; i++)); do a="${!i}"; case "$a" in --dirs-only) tur=d;; --files-only) tur=f;;
         --include) j=$((i + 1)); inc="${!j}";; esac; done
       for f in "$d"/*; do b="$(basename "$f")"
         if [ "$tur" = d ]; then [ -d "$f" ] || continue; b="$b/"; else [ -f "$f" ] || continue; b="${b%.yedek2}"; fi
         if [ -z "$inc" ] || [ "$b" = "$inc" ]; then echo "$b"; fi; done ;;
  *) exit 3 ;;
esac
'''


def yukle():
    return yaml.safe_load(YML.read_text(encoding="utf-8"))


def adim(steps, bas):
    s = [x for x in steps if (x.get("name") or "").startswith(bas)]
    assert len(s) == 1, (bas, len(s))
    return s[0]


def ortam(td):
    b = td / "bin"; b.mkdir()
    (b / "rclone").write_text(SAHTE_RCLONE, newline="\n")
    py = Path(sys.executable).as_posix()
    (b / "python3").write_text(f'#!/bin/bash\nif [ -n "$PYKAYIT" ] && [ "$1" = scripts/etsy/camstd_taslak.py ]; then printf "%s\\n" "$@" > "$PYKAYIT"; '
                               f'echo "ONAY=${{CAMSTD_YAZ_ONAY:-YOK}} TAMAM=${{CAMSTD_ONAYLI_TAMAM:-YOK}}" >> "$PYKAYIT"; exit 0; fi\nexec "{py}" "$@"\n',
                               newline="\n")
    for ad in ("curl", "wget", "gh"):
        (b / ad).write_text("#!/bin/bash\necho ag yasak >&2\nexit 99\n", newline="\n")
    for f in b.iterdir():
        f.chmod(0o755)
    w = td / "w"; w.mkdir()
    for alt in ("etsy", "guvenlik"):
        shutil.copytree(ROOT / "scripts" / alt, w / "scripts" / alt, ignore=shutil.ignore_patterns("__pycache__", "test_*"))
    return w


def kos(td, w, metin, env, kabuk=("bash", "-e", "-c")):
    e = dict(os.environ)
    e.update({"PATH": f"{(td / 'bin').as_posix()}:{e.get('PATH', '')}", "FAKE": str(td / "fake"), "RLOG": str(td / "rlog"),
              "O": O, "GITHUB_ENV": str(td / "genv"), "GITHUB_STEP_SUMMARY": str(td / "ozet"), "GITHUB_RUN_ID": "43000000001",
              "PYKAYIT": "", "RBOZ": ""})
    e.update(env)
    r = subprocess.run([*kabuk, metin], capture_output=True, text=True, env=e, cwd=str(w), stdin=subprocess.DEVNULL)
    return r.returncode, r.stdout + r.stderr


def main():
    d = yukle()
    on = d.get("on", d.get(True))
    steps = d["jobs"]["yaz"]["steps"]
    ham = YML.read_text(encoding="utf-8")
    ad = [x.get("name") or x.get("uses") or "" for x in steps]
    i_kapi = ad.index("Onay ve girdi kapisi (checkout oncesi)")
    i_ck = ad.index("actions/checkout@v4")
    i_gir = next(i for i, x in enumerate(ad) if x.startswith("Girdi + gorsel indir"))
    i_kil = next(i for i, x in enumerate(ad) if x.startswith("Etsy kilidi"))
    i_tok = next(i for i, x in enumerate(ad) if x.startswith("Token + DURUM"))
    i_ets = ad.index("Etsy yazimi")
    tok_adim = [i for i, x in enumerate(steps) if "ETSY_TOKEN.json\" _work/ETSY_TOKEN.json" in (x.get("run") or "")]
    run_ici = "\n".join(x.get("run") or "" for x in steps)
    k("W1a yalniz workflow_dispatch; izin actions: read + contents: read; concurrency / schedule yok",
      set(on) == {"workflow_dispatch"} and d.get("permissions") == {"actions": "read", "contents": "read"} and "concurrency" not in ham
      and "schedule" not in ham, (on, d.get("permissions")))
    kur = adim(steps, "Kurulum")["run"]
    k("W1d rclone depodaki sabit surumlu scripts/rclone_kur.sh ile kurulur (install.sh / apt yok; inceleme 10 Ara 2. tur DUSUK-2)",
      "bash scripts/rclone_kur.sh" in kur and "install.sh" not in ham and "apt-get install" not in ham and "rclone.org/install" not in ham, kur)
    k("W1b Etsy kilit kumesinde (kilit_bekle.py kume taramasi)", ".github/workflows/camstd-taslak-yaz.yml" in kilit_bekle.kilit_kumesi(str(ROOT)))
    k("W1c sira: onay kapisi (checkout'tan once) < girdi (kilitsiz) < kilit < token + DURUM < Etsy; token tek adimda",
      i_kapi == 0 < i_ck < i_gir < i_kil < i_tok < i_ets and tok_adim == [i_tok] and "lsf \"$O\" --files-only --include DURUM.json" in steps[i_tok]["run"]
      and "DURUM" not in (steps[i_gir].get("run") or ""), (ad, tok_adim))
    k("W1d kilit adimi GH_TOKEN github.token ile kilit_bekle.py", steps[i_kil].get("env") == {"GH_TOKEN": "${{ github.token }}"}
      and steps[i_kil]["run"].strip() == "python3 scripts/etsy/kilit_bekle.py")
    ee = steps[i_ets].get("env") or {}
    k("W1e CAMSTD_YAZ_ONAY yalniz onay girdisinden, CAMSTD_ONAYLI_TAMAM yalniz pilot_onay'dan, yalniz Etsy adiminda",
      ee.get("CAMSTD_YAZ_ONAY") == "${{ inputs.onay }}" and ee.get("CAMSTD_ONAYLI_TAMAM") == "${{ inputs.pilot_onay }}"
      and ham.count("CAMSTD_YAZ_ONAY:") == 1 and ham.count("CAMSTD_ONAYLI_TAMAM:") == 1, ee)
    k("W1f inputs run metnine gomulu degil (yalniz env); always() adimlari: kapanis + temizlik",
      "${{" not in run_ici and [x.get("name") or "temizlik" for x in steps if x.get("if") in ("${{ always() }}", "always()")]
      == ["Token geri yaz + DURUM + cikti Drive'a", "temizlik"])
    k("W1g girdi indirme kilitsiz ve Etsy sirri yok; Etsy sirlari yalniz Etsy adiminda",
      all("ETSY_" not in json.dumps(x.get("env") or {}) for i, x in enumerate(steps) if i != i_ets)
      and {"ETSY_API_KEY", "ETSY_SHARED_SECRET", "ETSY_SHOP_ID"} <= set(ee))

    kapi = steps[i_kapi]["run"]
    iyi = dict(M="pilot", ONAY="pilot", PO="", GIRDI="ASTROLOVE/TEMP/CAM_STD_20261209/ETSY_GIRDI", GKOK="ASTROLOVE/TEMP/CAM_STD_20261209/GORSEL",
               SURE="60", HARIC="", YALNIZ="")
    with tempfile.TemporaryDirectory() as td:
        td = Path(td); w = ortam(td)
        for ad_, ek, bek in (("pilot", {}, 0), ("parti5 + pilot onayi", dict(M="parti5", ONAY="parti5", PO=PO), 0),
                             ("hepsi + pilot onayi", dict(M="hepsi", ONAY="hepsi", PO=PO), 0),
                             ("profil-olustur gorselsiz", dict(M="profil-olustur", ONAY="profil-olustur", GKOK=""), 0),
                             ("sure 1 / 90", dict(SURE="90"), 0),
                             ("onay bos", dict(ONAY=""), 1), ("onay farkli (PILOT)", dict(ONAY="PILOT"), 1), ("onay baska mod", dict(ONAY="parti5"), 1),
                             ("mod + onay bos", dict(M="", ONAY=""), 1), ("mod gecersiz", dict(M="sil", ONAY="sil"), 1),
                             ("parti5 pilot onayi yok", dict(M="parti5", ONAY="parti5"), 1),
                             ("parti5 eski lid'siz onay", dict(M="parti5", ONAY="parti5", PO="CAM-CANCER_LIBRA,STD-CANCER_LIBRA"), 1),
                             ("parti5 onay sirasi ters", dict(M="parti5", ONAY="parti5", PO="STD-CANCER_LIBRA:2,CAM-CANCER_LIBRA:1"), 1),
                             ("parti5 lid 0 ile baslar", dict(M="parti5", ONAY="parti5", PO="CAM-CANCER_LIBRA:01,STD-CANCER_LIBRA:2"), 1),
                             ("pilot'ta pilot onayi", dict(PO=PO), 1), ("sure 0", dict(SURE="0"), 1), ("sure 91", dict(SURE="91"), 1),
                             ("sure harf", dict(SURE="6a"), 1),
                             ("parti20 haric gecerli", dict(M="parti20", ONAY="parti20", PO=PO, HARIC="CAM-AQUARIUS_TAURUS"), 0),
                             ("parti20 haric iki sku", dict(M="parti20", ONAY="parti20", PO=PO, HARIC="CAM-AQUARIUS_TAURUS,STD-ARIES_LEO"), 0),
                             ("pilot modunda haric", dict(HARIC="CAM-AQUARIUS_TAURUS"), 1),
                             ("haric kabuk enjeksiyonu", dict(M="parti20", ONAY="parti20", PO=PO, HARIC="CAM-A_B;rm -rf x"), 1),
                             ("haric kucuk harf", dict(M="parti20", ONAY="parti20", PO=PO, HARIC="cam-aquarius_taurus"), 1), ("sure bos", dict(SURE=""), 1), ("girdi ..", dict(GIRDI="ASTROLOVE/../x"), 1),
                             ("video1 + pilot onayi", dict(M="video1", ONAY="video1", PO=PO), 0),
                             ("video20 + pilot onayi + haric", dict(M="video20", ONAY="video20", PO=PO, HARIC="CAM-AQUARIUS_TAURUS"), 0),
                             ("video + yalniz iki sku", dict(M="video", ONAY="video", PO=PO, YALNIZ="CAM-ARIES_LEO,STD-ARIES_LEO"), 0),
                             ("video1 pilot onayi yok", dict(M="video1", ONAY="video1"), 1),
                             ("video1 onay farkli (parti5)", dict(M="video1", ONAY="parti5", PO=PO), 1),
                             ("yalniz parti modunda", dict(M="parti5", ONAY="parti5", PO=PO, YALNIZ="CAM-ARIES_LEO"), 1),
                             ("yalniz pilot modunda", dict(YALNIZ="CAM-ARIES_LEO"), 1),
                             ("yalniz kabuk enjeksiyonu", dict(M="video1", ONAY="video1", PO=PO, YALNIZ="CAM-A_B;rm -rf x"), 1),
                             ("yalniz kucuk harf", dict(M="video1", ONAY="video1", PO=PO, YALNIZ="cam-aries_leo"), 1),
                             ("video1 gorsel_kok bos", dict(M="video1", ONAY="video1", PO=PO, GKOK=""), 1),
                             ("girdi ASTROLOVE disi", dict(GIRDI="TEMP/x"), 1), ("pilot gorsel_kok bos", dict(GKOK=""), 1)):
            rc, ci = kos(td, w, kapi, dict(iyi, **ek), kabuk=("bash", "-e", "-c"))
            k(f"W2 onay/girdi kapisi {ad_} -> {'PASS' if bek == 0 else 'FAIL'}", (rc == 0) == (bek == 0) and not (td / "rlog").exists(), (rc, ci[-200:]))

        # W3 token + DURUM adimi
        tk = steps[i_tok]["run"]

        def tok_kos(mod="pilot", durum=None, boz="", cift=False, token=True, klasor="var"):
            for p in ("fake", "w/_work", "w/_out", "genv", "rlog"):
                q = td / p
                shutil.rmtree(q, ignore_errors=True) if q.is_dir() else (q.unlink() if q.exists() else None)
            f = td / "fake/ASTROLOVE/TEMP/CAM_STD_20261209/TASLAK"
            (f if klasor == "var" else (f.parent if klasor in ("taslak_yok", "taslak_dosya") else td / "fake/ASTROLOVE/TEMP")).mkdir(parents=True)
            if klasor == "taslak_dosya":                 # TASLAK adinda DOSYA: gercek rclone lsf cikis 1 (11 Ara olcum, rclone-filtre)
                f.write_text("x")
            if token:
                (td / "fake/ASTROLOVE/TEMP/ETSY_TOKEN.json").write_text("{}")
            if durum is not None:
                (f / "DURUM.json").write_text(durum)
            if cift:
                (f / "DURUM.json.yedek2").write_text("{}")
            rc, ci = kos(td, w, tk, dict(M=mod, RBOZ=boz))
            genv = (td / "genv").read_text() if (td / "genv").exists() else ""
            return rc, ci, genv, (w / "_out/DURUM.json").exists(), (td / "rlog").read_text() if (td / "rlog").exists() else ""
        D0 = json.dumps({"tamam": ["CAM-CANCER_LIBRA"], "ilanlar": {"CAM-CANCER_LIBRA": {"listing_id": 7000000001, "asama": "tamam"}}})
        rc, ci, genv, var, lg = tok_kos()
        k("W3a DURUM yok (ilk kosu) -> PASS, DURUM_ILK=-, _out/DURUM yok, token indi", rc == 0 and "DURUM_ILK=-" in genv and not var
          and (w / "_work/ETSY_TOKEN.json").exists(), (rc, ci[-200:], genv))
        rc, ci, genv, var, lg = tok_kos(durum=D0)
        k("W3b DURUM var -> indi, DURUM_ILK=_work/DURUM_ILK.json (ayni icerik)", rc == 0 and "DURUM_ILK=_work/DURUM_ILK.json" in genv and var
          and (w / "_work/DURUM_ILK.json").read_text() == D0, (rc, ci[-200:], genv))
        for ad_, kw in (("DURUM bozuk JSON", dict(durum="{bozuk")), ("DURUM liste (sozluk degil)", dict(durum="[1]")),
                        ("DURUM listesi okunamadi", dict(durum=D0, boz="lsf")), ("DURUM.json iki kez listelendi", dict(durum=D0, cift=True)),
                        ("token yok", dict(token=False))):
            rc, ci, genv, var, lg = tok_kos(**kw)
            k(f"W3 {ad_} -> FAIL (Etsy adimina gecilmez), DURUM_ILK yazilmaz", rc != 0 and "DURUM_ILK" not in genv, (rc, ci[-200:], genv))
        # ORTA-2 (inceleme 10 Ara): TASLAK klasoru yok (rclone 3) ile okunamadi ayrimi
        rc, ci, genv, var, lg = tok_kos(klasor="taslak_yok")
        k("W3c pilot + TASLAK klasoru gercekten yok (ust klasor okunur, TASLAK/ yok) -> PASS, DURUM_ILK=-",
          rc == 0 and "DURUM_ILK=-" in genv and not var and "--dirs-only" in lg, (rc, ci[-300:], genv, lg))
        for ad_, kw in (("parti5 + TASLAK klasoru yok", dict(mod="parti5", klasor="taslak_yok")),
                        ("parti5 + klasor var, DURUM yok", dict(mod="parti5")),
                        ("pilot + ust klasor de yok", dict(klasor="ust_yok")),
                        ("pilot + her lsf hata 3 (okunamadi)", dict(boz="lsf3", klasor="taslak_yok")),
                        ("pilot + TASLAK var ama ilk lsf hata 3", dict(boz="lsf3ilk", durum=D0)),
                        ("pilot + TASLAK klasor degil dosya (lsf cikis 1)", dict(klasor="taslak_dosya"))):
            rc, ci, genv, var, lg = tok_kos(**kw)
            k(f"W3d {ad_} -> FAIL, DURUM_ILK yazilmaz", rc != 0 and "DURUM_ILK" not in genv, (rc, ci[-300:], genv))
        rc, ci, genv, var, lg = tok_kos(mod="profil-olustur", durum="{bozuk")
        k("W3 profil-olustur: DURUM'a bakmaz (lsf yok), token iner", rc == 0 and "lsf" not in lg and "DURUM_ILK" not in genv, (rc, lg))

        # W7 girdi adimi (inceleme 10 Ara DUSUK 3): pilotta yalniz iki pilot ilanin gorselleri iner; partide hepsi
        gir = steps[i_gir]["run"]

        def gir_kos(mod, satirlar):
            for p in ("fake", "w/_girdi", "w/_gorsel", "rlog", "w/_pilot_gorsel.txt"):
                q = td / p
                shutil.rmtree(q, ignore_errors=True) if q.is_dir() else (q.unlink() if q.exists() else None)
            g = td / "fake/ASTROLOVE/G"; g.mkdir(parents=True)
            for ad_ in ("KARAR_CAMSTD.json", "ILAN_METIN_156.csv", "ACIKLAMA_CAM.txt", "ACIKLAMA_STANDEE.txt"):
                (g / ad_).write_text("x")
            (g / "GORSEL_LISTE.csv").write_text("sku,sira,tur,yol,sha256,alt_metin\n" + "".join(f"{s_},1,gorsel,{y_},{'a' * 64},alt\n"
                                                                                               for s_, y_ in satirlar))
            for _, y_ in satirlar:
                q = td / "fake/ASTROLOVE/K" / y_
                if ".." not in y_ and not y_.startswith("/") and ":" not in y_:   # test agaci disina yazma yok
                    q.parent.mkdir(parents=True, exist_ok=True); q.write_text(y_)
            rc, ci = kos(td, w, gir, dict(M=mod, GIRDI="ASTROLOVE/G", GKOK="ASTROLOVE/K"))
            inen = sorted(x.relative_to(w / "_gorsel").as_posix() for x in (w / "_gorsel").rglob("*") if x.is_file()) if (w / "_gorsel").exists() else []
            return rc, ci, inen
        S3 = [("CAM-CANCER_LIBRA", "CANCER_LIBRA/cam_g3.jpg"), ("STD-CANCER_LIBRA", "CANCER_LIBRA/std_g3.jpg"), ("CAM-ARIES_ARIES", "ARIES_ARIES/cam_g3.jpg")]
        rc, ci, inen = gir_kos("pilot", S3)
        k("W7a pilot: yalniz iki pilot ilanin gorseli iner (--files-from)", rc == 0 and inen == ["CANCER_LIBRA/cam_g3.jpg", "CANCER_LIBRA/std_g3.jpg"],
          (rc, ci[-300:], inen))
        rc, ci, inen = gir_kos("parti5", S3)
        k("W7b parti5: tum gorseller iner", rc == 0 and len(inen) == 3, (rc, ci[-300:], inen))
        for ad_, sat, msj in (("pilot satiri yok", S3[2:], "pilot satiri yok"),
                              ("pilot yolu '..'", [("CAM-CANCER_LIBRA", "../x.jpg")], "pilot gorsel yolu gecersiz"),
                              ("pilot yolu mutlak", [("CAM-CANCER_LIBRA", "/etc/x.jpg")], "pilot gorsel yolu gecersiz"),
                              ("pilot yolu surucu", [("CAM-CANCER_LIBRA", "C:x.jpg")], "pilot gorsel yolu gecersiz")):
            rc, ci, inen = gir_kos("pilot", sat)
            # hangi kapinin durdurdugu: rclone'un dosya bulamamasi degil, yol kapisi (W-p mutasyonu kacti, 10 Ara)
            k(f"W7c pilot {ad_} -> FAIL (kapi mesaji), gorsel inmez", rc != 0 and inen == [] and msj in ci, (rc, ci[-300:], inen))
        # yol kapisi dogrudan: gecerli goreli yol PASS, gecersizler DUR
        if str(ROOT / "scripts/etsy") not in sys.path:
            sys.path.insert(0, str(ROOT / "scripts/etsy"))
        import camstd_pilot_gorsel as PGM
        gl = td / "gl.csv"
        for y_, iyi in (("CANCER_LIBRA/cam_g3.jpg", True), ("../x.jpg", False), ("/etc/x.jpg", False), ("C:x.jpg", False),
                        ("a/../../x.jpg", False), ("", False)):
            gl.write_bytes(("sku,sira,tur,yol,sha256,alt_metin" + chr(10) + f"CAM-CANCER_LIBRA,1,gorsel,{y_},{'a' * 64},alt" + chr(10)).encode("utf-8"))
            try:
                sonuc = PGM.pilot_yollar(gl) == [y_]
            except SystemExit as e:
                sonuc = False if iyi else "gecersiz" in str(e)
            k(f"W7d pilot_yollar {y_!r} -> {'PASS' if iyi else 'DUR'}", sonuc, y_)

        # W4 Etsy adimi argv (kaydedici python3)
        ets = steps[i_ets]["run"]
        for mod, po in (("pilot", ""), ("parti20", PO), ("profil-olustur", "")):
            pk = td / "pyk"; pk.unlink() if pk.exists() else None
            rc, ci = kos(td, w, ets, dict(M=mod, SURE="45", URUN="", HARIC="", PYKAYIT=str(pk), CAMSTD_YAZ_ONAY=mod, CAMSTD_ONAYLI_TAMAM=po),
                         kabuk=("bash", "-e", "-c"))
            av = pk.read_text().splitlines() if pk.exists() else []
            if mod == "profil-olustur":
                ok = av[:2] == ["scripts/etsy/camstd_taslak.py", "--profil-olustur"] and "--yaz" not in av
            else:
                ok = av[:3] == ["scripts/etsy/camstd_taslak.py", "--yaz", mod] and av[av.index("--sure-dk") + 1] == "45" \
                    and av[av.index("--karar") + 1] == "_girdi/KARAR_CAMSTD.json" and av[av.index("--out") + 1] == "_out"
            k(f"W4 Etsy adimi {mod}: argv + onay ortami", rc == 0 and ok and av[-1] == f"ONAY={mod} TAMAM={po or 'YOK'}", (rc, av))

        # W4v video modu + --yalniz: argv'de '--yaz video1' ve '--yalniz <sku>' (bilinen PASS); YALNIZ bos -> yok (bilinen FAIL yonu)
        for yal_, bek in (("CAM-ARIES_LEO", True), ("", False)):
            pk = td / 'pyk'; pk.unlink() if pk.exists() else None
            rc, ci = kos(td, w, ets, dict(M='video1', SURE='45', URUN='', HARIC='', YALNIZ=yal_, PYKAYIT=str(pk), CAMSTD_YAZ_ONAY='video1', CAMSTD_ONAYLI_TAMAM=PO),
                         kabuk=('bash', '-e', '-c'))
            av = pk.read_text().splitlines() if pk.exists() else []
            iv = ('--yalniz' in av and av[av.index('--yalniz') + 1] == 'CAM-ARIES_LEO') if bek else ('--yalniz' not in av)
            k(f'W4v video1 YALNIZ={yal_!r}: --yalniz argv', rc == 0 and iv and av[:3] == ['scripts/etsy/camstd_taslak.py', '--yaz', 'video1'], (rc, av))

        # W4u --urun: URUN=cam -> argv'de '--urun cam'; URUN bos -> argv'de --urun yok (bilinen PASS + FAIL)
        for urun_, bek in (('cam', True), ('', False)):
            pk = td / 'pyk'; pk.unlink() if pk.exists() else None
            rc, ci = kos(td, w, ets, dict(M='parti20', SURE='45', URUN=urun_, HARIC='', PYKAYIT=str(pk), CAMSTD_YAZ_ONAY='parti20', CAMSTD_ONAYLI_TAMAM=PO),
                         kabuk=('bash', '-e', '-c'))
            av = pk.read_text().splitlines() if pk.exists() else []
            iv = ('--urun' in av and av[av.index('--urun') + 1] == 'cam') if bek else ('--urun' not in av)
            k(f'W4u URUN={urun_!r}: --urun argv', rc == 0 and iv and av[:3] == ['scripts/etsy/camstd_taslak.py', '--yaz', 'parti20'], (rc, av))

        # W4h --haric: HARIC verilince argv'de '--haric <sku>' (bilinen PASS); bos -> yok
        pk = td / 'pyk'; pk.unlink() if pk.exists() else None
        rc, ci = kos(td, w, ets, dict(M='parti20', SURE='45', URUN='cam', HARIC='CAM-AQUARIUS_TAURUS', PYKAYIT=str(pk), CAMSTD_YAZ_ONAY='parti20', CAMSTD_ONAYLI_TAMAM=PO),
                     kabuk=('bash', '-e', '-c'))
        av = pk.read_text().splitlines() if pk.exists() else []
        k('W4h HARIC verilince --haric argv + --urun birlikte', rc == 0 and '--haric' in av and av[av.index('--haric') + 1] == 'CAM-AQUARIUS_TAURUS'
          and av[av.index('--urun') + 1] == 'cam', (rc, av))

        # W5 kapanis adimi
        kp = adim(steps, "Token geri yaz + DURUM")["run"]
        D1 = json.dumps({"tamam": ["CAM-CANCER_LIBRA", "STD-CANCER_LIBRA"], "ilanlar": {
            "CAM-CANCER_LIBRA": {"listing_id": 7000000001, "asama": "tamam"}, "STD-CANCER_LIBRA": {"listing_id": 7000000002, "asama": "tamam"}}})

        def kap_kos(ilk="-", yeni=D1, uzak=None, uzak_sonra=None, sir=False, yenilendi=False, mod="pilot", boz="", klasor="var"):
            for p in ("fake", "w/_work", "w/_out", "rlog"):
                q = td / p
                shutil.rmtree(q, ignore_errors=True) if q.is_dir() else (q.unlink() if q.exists() else None)
            f = td / "fake/ASTROLOVE/TEMP/CAM_STD_20261209/TASLAK"
            (f if klasor == "var" else (f.parent if klasor == "taslak_yok" else td / "fake/ASTROLOVE/TEMP")).mkdir(parents=True)
            (w / "_work").mkdir(); (w / "_out").mkdir()
            (w / "_work/ETSY_TOKEN.json").write_text(json.dumps({"access_token": "abcdefghijklmnopqrstuvwx", "refresh_token": "rrrrrrrrrrrrrrrrrrrr"}))
            if yenilendi:
                (w / "_work/ETSY_TOKEN.json.updated").write_text("1")
            if uzak is not None:
                (f / "DURUM.json").write_text(uzak)
            if uzak_sonra is not None:
                (f / "DURUM.json").write_text(uzak_sonra)
            env = dict(M=mod, RBOZ=boz)
            if ilk is not None:
                if ilk != "-":
                    (w / "_work/DURUM_ILK.json").write_text(ilk); env["DURUM_ILK"] = "_work/DURUM_ILK.json"
                else:
                    env["DURUM_ILK"] = "-"
            if yeni is not None:
                (w / "_out/DURUM.json").write_text(yeni)
            (w / "_out/CAMSTD_TASLAK_LISTE.csv").write_text("sku\nabcdefghijklmnopqrstuvwx\n" if sir else "sku\n")
            rc, ci = kos(td, w, kp, env, kabuk=("bash", "-c"))     # adim kendi 'set +e'sini kurar
            uz = f / "DURUM.json"
            tk_ = td / "fake/ASTROLOVE/TEMP/ETSY_TOKEN.json"
            return dict(rc=rc, ci=ci, uzak=uz.read_text() if uz.exists() else None, cikti=(f / f"{mod}_43000000001").is_dir(),
                        token=tk_.exists())
        z = kap_kos(ilk=D0, uzak=D0)
        k("W5a bilinen PASS: kapi gecer -> Drive DURUM = yeni DURUM, cikti klasoru yazildi, cikis 0", z["rc"] == 0 and z["uzak"] == D1 and z["cikti"], z)
        z = kap_kos(ilk="-")
        k("W5b ilk kosu, Drive'da DURUM yok -> yazilir", z["rc"] == 0 and z["uzak"] == D1, z)
        z = kap_kos(ilk="-", uzak_sonra=D0)
        k("W5c ilk kosu ama Drive'da DURUM araya girdi -> ustune YAZILMAZ, cikis 1", z["rc"] != 0 and z["uzak"] == D0 and "ustune yazilmadi" in z["ci"], z)
        z = kap_kos(ilk=None, uzak=D0)
        k("W5d DURUM Drive'dan okunmadan olustu (DURUM_ILK yok) -> yazilmaz, cikis 1 ('okunmadan olustu' kapisi)", z["rc"] != 0
          and z["uzak"] == D0 and "okunmadan olustu" in z["ci"], z)
        geri = json.dumps({"tamam": [], "ilanlar": {}})
        z = kap_kos(ilk=D0, uzak=D0, yeni=geri)
        k("W5e DURUM geri gitti (tamam / lid silindi) -> yazilmaz, Drive DURUM korunur, cikis 1", z["rc"] != 0 and z["uzak"] == D0
          and "geri gitti" in z["ci"], z)
        z = kap_kos(ilk=D0, uzak=D0, yeni=json.dumps({"tamam": ["CAM-CANCER_LIBRA"], "ilanlar": {}, "token": "x"}))
        k("W5f DURUM semasi disi anahtar -> yazilmaz, cikis 1", z["rc"] != 0 and z["uzak"] == D0, z)
        z = kap_kos(ilk=D0, uzak=D0, sir=True)
        k("W5g ciktida token degeri -> cikti klasoru YAZILMAZ, cikis 1 (DURUM kapidan gecti, yazildi)", z["rc"] != 0 and not z["cikti"]
          and z["uzak"] == D1, z)
        z = kap_kos(ilk=D0, uzak=D0, yenilendi=True)
        k("W5h yenilenen token Drive'a geri yazilir", z["rc"] == 0 and z["token"], z)
        z = kap_kos(ilk=D0, uzak=D0, boz="yukle")
        k("W5i Drive yazimi basarisiz -> cikis 1", z["rc"] != 0, z)
        # #116 3. tur DUSUK 2 (inceleme w05): YALNIZ DURUM yuklemesi basarisiz (cikti ve token yazilir) -> cikis 1, Drive DURUM korunur
        z = kap_kos(ilk=D0, uzak=D0, boz="durum", yenilendi=True)
        k("W5m yalniz DURUM.json yuklemesi basarisiz -> cikis 1, Drive'daki onceki DURUM korunur, cikti ve token yazildi, hata mesaji",
          z["rc"] != 0 and z["uzak"] == D0 and z["cikti"] and z["token"] and "DURUM.json Drive'a yazilmadi" in z["ci"], z)
        z = kap_kos(ilk=None, yeni=None, mod="profil-olustur")
        k("W5j profil-olustur: DURUM yok, cikti yazilir, cikis 0", z["rc"] == 0 and z["cikti"] and z["uzak"] is None, z)
        # inceleme 10 Ara 2. tur ORTA-A: ilk gercek pilotta Drive'da TASLAK klasoru yok; kapanis DURUM'u yazmali (baslangictaki ayrim)
        z = kap_kos(ilk="-", klasor="taslak_yok")
        k("W5k ilk kosu + TASLAK klasoru yok (lsf 3, ust klasor okunur, TASLAK/ yok) -> DURUM yazilir, cikis 0",
          z["rc"] == 0 and z["uzak"] == D1 and "TASLAK klasoru yok" in z["ci"], z)
        for ad_, kw in (("ust klasor de yok", dict(klasor="ust_yok")), ("her lsf hata 3", dict(klasor="taslak_yok", boz="lsf3")),
                        ("lsf hata 5 (okunamadi)", dict(boz="lsf")), ("klasor var ama lsf hata 3", dict(boz="lsf3ilk"))):
            z = kap_kos(ilk="-", **kw)
            k(f"W5l ilk kosu + {ad_} -> DURUM YAZILMAZ, cikis 1 (kapanis rclone hatasi yutulmaz)",
              z["rc"] != 0 and z["uzak"] is None and "ustune yazilmadi" in z["ci"], z)

    # W6 camstd_durum_kapi birim
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)

        def dk(ilk, yeni):
            a = td / "a.json"; b = td / "b.json"
            if ilk != "-":
                a.write_text(ilk if isinstance(ilk, str) else json.dumps(ilk))
            b.write_text(yeni if isinstance(yeni, str) else json.dumps(yeni))
            return DK.kapi("-" if ilk == "-" else str(a), str(b))
        i0 = json.loads(D0); i1 = json.loads(D1)
        k("W6a PASS: ilk -> ilerleyen DURUM; ilk kosu; BELIRSIZ lid; gorsel / video kaydi",
          dk(i0, i1) == [] and dk("-", i1) == [] and dk(i0, dict(i1, ilanlar=dict(i1["ilanlar"], **{"CAM-ARIES_ARIES": {"listing_id": "BELIRSIZ"}}))) == []
          and dk(i0, dict(i1, gorsel={"CAM-CANCER_LIBRA": {"1": {"sha": "a" * 64, "id": 5}}}, video={"CAM-CANCER_LIBRA": 7000000001})) == [])
        kotu = (("tamam geri", i0, dict(i1, tamam=["STD-CANCER_LIBRA"])),
                ("lid degisti", i0, dict(i1, ilanlar=dict(i1["ilanlar"], **{"CAM-CANCER_LIBRA": {"listing_id": 7000000009}}))),
                ("lid silindi", i0, dict(i1, ilanlar={"STD-CANCER_LIBRA": i1["ilanlar"]["STD-CANCER_LIBRA"]})),
                ("bilinmeyen anahtar", "-", dict(i1, plan=1)), ("bilinmeyen sku", "-", dict(i1, tamam=["CAM-X_Y"])),
                ("tekrarli tamam", "-", dict(i1, tamam=["CAM-CANCER_LIBRA", "CAM-CANCER_LIBRA"])),
                ("lid str", "-", dict(i1, ilanlar={"CAM-CANCER_LIBRA": {"listing_id": "7000000001"}})),
                ("lid 0", "-", dict(i1, ilanlar={"CAM-CANCER_LIBRA": {"listing_id": 0}})),
                ("lid bool", "-", dict(i1, ilanlar={"CAM-CANCER_LIBRA": {"listing_id": True}})),
                ("sir metni", "-", dict(i1, video={"CAM-CANCER_LIBRA": "Bearer abc"})), ("liste", "-", [1]), ("bozuk yeni", "-", "{x"),
                ("bozuk ilk", "{x", i1), ("gorsel bilinmeyen sku", "-", dict(i1, gorsel={"X": {}})),
                ("ilanlar bilinmeyen sku", "-", dict(i1, ilanlar=dict(i1["ilanlar"], **{"CAM-X_Y": {"listing_id": 5}}))),
                ("ilanlar kayit sozluk degil", "-", dict(i1, ilanlar=dict(i1["ilanlar"], **{"CAM-ARIES_ARIES": 5}))),
                ("video bilinmeyen sku", "-", dict(i1, video={"STD-X_Y": 7000000001})))
        for ad_, a_, b_ in kotu:
            k(f"W6 FAIL {ad_}", dk(a_, b_) != [], dk(a_, b_))
        # pilot_girdi (inceleme 10 Ara ORTA-1): sema + geri gitme yok
        PG = {x: c * 64 for x, c in zip(("metin", "aciklama_cam", "aciklama_standee", "karar", "gorsel_liste", "yuk"), "abcdef")}
        p0, p1 = dict(i0, pilot_girdi=PG), dict(i1, pilot_girdi=PG)
        k("W6b PASS pilot_girdi: ilk kosuda yazilir, sonraki kosuda ayni kalir; ilkte yoksa yenide ilk kez yazilabilir",
          dk("-", p1) == [] and dk(p0, p1) == [] and dk(i0, p1) == [], (dk("-", p1), dk(p0, p1), dk(i0, p1)))
        for ad_, a_, b_ in (("pilot_girdi degisti", p0, dict(p1, pilot_girdi=dict(PG, karar="f" * 64))), ("pilot_girdi silindi", p0, i1),
                            ("pilot_girdi eksik anahtar", "-", dict(i1, pilot_girdi={x: v for x, v in PG.items() if x != "karar"})),
                            ("pilot_girdi yuk ozeti yok", "-", dict(i1, pilot_girdi={x: v for x, v in PG.items() if x != "yuk"})),
                            ("pilot_girdi yuk degisti", p0, dict(p1, pilot_girdi=dict(PG, yuk="0" * 64))),
                            ("pilot_girdi hex degil", "-", dict(i1, pilot_girdi=dict(PG, metin="G" * 64))),
                            ("pilot_girdi fazla anahtar", "-", dict(i1, pilot_girdi=dict(PG, ek="a" * 64))),
                            ("pilot_girdi sozluk degil", "-", dict(i1, pilot_girdi="x"))):
            k(f"W6 FAIL {ad_}", dk(a_, b_) != [], dk(a_, b_))
        # video kaydi / asama geri gitmez (inceleme 12 Ara ORTA-1): bilinen PASS + FAIL
        vl = i1["ilanlar"]["CAM-CANCER_LIBRA"]["listing_id"]
        v0 = dict(i1, video={"CAM-CANCER_LIBRA": vl})
        k("W6c PASS video kaydi ayni kalir / yeni kayit eklenir", dk(v0, v0) == [] and dk(i0, v0) == [] and dk(v0, dict(v0, video=dict(v0["video"], **{"STD-CANCER_LIBRA": i1["ilanlar"]["STD-CANCER_LIBRA"]["listing_id"]}))) == [])
        for ad_, a_, b_ in (("video kaydi silindi", v0, dict(i1, video={})), ("video anahtari silindi", v0, {x: y for x, y in i1.items() if x != "video"}),
                            ("video kaydi degisti", v0, dict(i1, video={"CAM-CANCER_LIBRA": vl + 1})),
                            ("video degeri listing_id'ye esit degil", "-", dict(i1, video={"CAM-CANCER_LIBRA": vl + 1})),
                            ("video degeri str", "-", dict(i1, video={"CAM-CANCER_LIBRA": "junk"})),
                            ("video var ilan kaydi yok", "-", dict(i1, ilanlar={}, video={"CAM-CANCER_LIBRA": vl})),
                            ("asama tamam'dan geri", dict(i1, ilanlar={"CAM-CANCER_LIBRA": {"listing_id": vl, "asama": "tamam"}}),
                             dict(i1, ilanlar={"CAM-CANCER_LIBRA": {"listing_id": vl, "asama": "olusturuldu"}}))):
            k(f"W6 FAIL {ad_}", dk(a_, b_) != [], dk(a_, b_))
    n = sum(SONUC)
    print(f"{n}/{len(SONUC)}")
    return 0 if n == len(SONUC) else 1


if __name__ == "__main__":
    try:
        rc = main()
    except BaseException as e:  # noqa: BLE001
        import traceback
        traceback.print_exc()
        print(f"FAIL beklenmeyen hata {type(e).__name__}: {e}")
        rc = 1
    sys.stdout.flush()
    os._exit(rc)
