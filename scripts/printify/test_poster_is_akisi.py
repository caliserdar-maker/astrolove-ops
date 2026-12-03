#!/usr/bin/env python3
"""kolye-arastirma.yml (dal printify-poster-olcum) printify isi kabuk testi. AG YOK: rclone sahte (PATH); oku adimi sahte poster_olcum.py
ile (kopya agac), rapor adimi GERCEK poster_olcum.py ile (rapor ag kullanmaz; ham veri test_poster_olcum sahte Printify'indan uretilir).
Adimlar GitHub varsayilan kabuguyla (bash -e) kosar; adimlardaki python3 alt sureclerinde ag kapali (PYTHONPATH sitecustomize; yuklendigi
test edilir). -I'li cagrilarda sitecustomize yuklenmez: oku sahte betik (ag kodu yok), rapor gercek betik (ag kodu yok, yalniz dosya okur).
Bilinen PASS: anahtar okunur (maskeli, GITHUB_ENV), temiz cikti Drive'a (sahte) yazilir, ham katalogdaki "Ring Bearer" Drive'i durdurmaz,
gercek rapor tablosu uretilir, pazar (Etsy) isi if: false, Rapor ve Drive if: always(), anahtar diske (sir json) yazilmaz.
Bilinen FAIL: anahtar yok (rclone 3) -> is FAIL; logda anahtar -> satir engellenir, cikis 97; ciktida anahtar -> Drive'a yazilmaz;
rapor dosyasinda sir deseni -> sir_koru tara FAIL, Drive'a yazilmaz; ham yokken rapor atlanir (0)."""
import contextlib
import io
import json
import os
import shutil
import socket
import stat
import subprocess
import sys
import tempfile
from pathlib import Path


def _ag_yok(*a, **k):
    raise AssertionError("gercek ag acilmaya calisildi")


socket.socket.connect = _ag_yok
socket.create_connection = _ag_yok
socket.getaddrinfo = _ag_yok

KOK = Path(__file__).resolve().parents[2]
WF = KOK / ".github/workflows/kolye-arastirma.yml"
ANAHTAR = "PYKEY_sahte_isakisi_4242abcd"
SONUC = []
sys.path.insert(0, str(Path(__file__).resolve().parent))
import test_poster_olcum as TP  # noqa: E402  (sahte Printify; ag kapatmasi onun icinde de var)


def kontrol(ad, kosul):
    SONUC.append((ad, bool(kosul)))
    print(("PASS " if kosul else "FAIL ") + ad, flush=True)


def is_metni(ad):
    """Isin metni: '  <ad>:' satirindan bir sonraki 2 bosluk girintili is basligina kadar."""
    sat = WF.read_text(encoding="utf-8").split(f"\n  {ad}:\n", 1)[1].splitlines()
    out = []
    for x in sat:
        if x.startswith("  ") and not x.startswith("   ") and x.strip():
            break
        out.append(x)
    return "\n".join(out)


def adim_blok(ad):
    sat = is_metni("printify").splitlines()
    i = next(k for k, x in enumerate(sat) if x.strip() == f"- name: {ad}")
    j = next((k for k in range(i + 1, len(sat)) if sat[k].strip().startswith("- ")), len(sat))
    return sat[i:j]


def adim(ad):
    sat = adim_blok(ad)
    j = next(k for k, x in enumerate(sat) if x.strip() == "run: |")
    g = len(sat[j]) - len(sat[j].lstrip())
    govde = []
    for x in sat[j + 1:]:
        if x.strip() and len(x) - len(x.lstrip()) <= g:
            break
        govde.append(x[g + 2:])
    return "\n".join(govde).replace("${{ github.run_id }}", "123").replace("${{ github.run_attempt }}", "1") + "\n"


def ham_uret(hedef):
    """Gercek poster_olcum.oku + sahte Printify ile ham veri (ag yok)."""
    os.environ["PRINTIFY_API_KEY"] = ANAHTAR
    TP.sifirla(TP.Sahte())
    with contextlib.redirect_stdout(io.StringIO()):
        TP.P.oku(hedef)
    os.environ.pop("PRINTIFY_API_KEY", None)


def ortam(oku_cikti="normal satir\n", oku_kod=0, rclone_cat=None, ham_ekle=True):
    d = Path(tempfile.mkdtemp(prefix="pfy_wf_"))
    (d / "scripts" / "printify").mkdir(parents=True)
    (d / "scripts" / "guvenlik").symlink_to(KOK / "scripts" / "guvenlik")
    for f in ("kolye_katalog.py",):
        (d / "scripts" / "printify" / f).symlink_to(KOK / "scripts" / "printify" / f)
    gercek = KOK / "scripts" / "printify" / "poster_olcum.py"
    # oku: sahte (ag yok; isteneni yazar + ham kopyalar); rapor: gercek betige devreder
    (d / "scripts" / "printify" / "poster_olcum.py").write_text(
        "import sys, pathlib, shutil, runpy\n"
        "if sys.argv[1] == 'oku':\n"
        f"    sys.stdout.write(open({str(d / 'oku.txt')!r}).read())\n"
        f"    if {ham_ekle!r}:\n"
        f"        shutil.copytree({str(d / '_hamkaynak')!r}, sys.argv[2], dirs_exist_ok=True)\n"
        f"    sys.exit({oku_kod})\n"
        f"sys.argv[0] = {str(gercek)!r}\n"
        f"sys.path.insert(0, {str(gercek.parent)!r})\n"
        f"runpy.run_path({str(gercek)!r}, run_name='__main__')\n")
    (d / "oku.txt").write_text(oku_cikti)
    ham_uret(d / "_hamkaynak")
    b = d / "_bin"
    b.mkdir()
    cat = ("exit 3" if rclone_cat is None else f"printf '%s' '{rclone_cat}'")
    (b / "rclone").write_text("#!/bin/bash\n"
                              "if [ \"$1\" = cat ]; then " + cat + "; fi\n"
                              "if [ \"$1\" = copy ]; then mkdir -p \"$DRIVE\" && cp -r \"$2\" \"$DRIVE/kopya\" && echo \"$3\" > \"$DRIVE/hedef\"; fi\n")
    (b / "rclone").chmod((b / "rclone").stat().st_mode | stat.S_IEXEC)
    ag = d / "_ag"                       # bash adimlarindaki python alt surecleri (sir_koru, satir ici): ag kapali
    ag.mkdir()
    (ag / "sitecustomize.py").write_text("import socket, sys\ndef _y(*a, **k):\n    raise AssertionError('ag')\n"
                                         "socket.socket.connect = _y\nsocket.create_connection = _y\nsocket.getaddrinfo = _y\n"
                                         "open(" + repr(str(d / "_ag_yuklendi")) + ", 'a').write('1')\n")
    (d / "_rt").mkdir()
    (d / "_home").mkdir()
    env = dict(os.environ, PATH=f"{b}:{os.environ['PATH']}", DRIVE=str(d / "_drive"), GITHUB_ENV=str(d / "_env"), HOME=str(d / "_home"),
               RUNNER_TEMP=str(d / "_rt"), GITHUB_STEP_SUMMARY=str(d / "_ozet"), PYTHONPATH=str(ag),
               RCLONE_CONF_B64="W2dkcml2ZV0KdHlwZSA9IGRyaXZlCg==", GOOGLE_CLIENT_SECRET="")
    env.pop("PRINTIFY_API_KEY", None)
    return d, env


def kos(d, env, ad):
    return subprocess.run(["bash", "-e", "-c", adim(ad)], cwd=d, env=env, capture_output=True, text=True, timeout=120)


def gh_env(d):
    p = d / "_env"
    return dict(x.split("=", 1) for x in p.read_text().splitlines() if "=" in x) if p.exists() else {}


ANAHTAR_ADIM = "rclone.conf + Printify anahtari (maskeli; yoksa FAIL)"


def main():  # noqa: C901
    pazar = is_metni("pazar")
    kontrol("pazar (Etsy) isi if: ${{ false }}", any(x.split("#")[0].strip() == "if: ${{ false }}" and x.startswith("    if:")
                                                    for x in pazar.split("\n    steps:")[0].splitlines()))
    pr = is_metni("printify")
    kontrol("printify isinde Etsy / kilit / siparis yok", not any(s in pr for s in ("ETSY", "kilit_bekle", "receipt", "orders")))
    kontrol("Drive hedefi PRINTIFY_OLCUM_20261204/kosu_<run_id>_<deneme>, --immutable",
            'H="gdrive:ASTROLOVE/TEMP/PRINTIFY_OLCUM_20261204/kosu_${{ github.run_id }}_${{ github.run_attempt }}"' in pr and
            'rclone copy _out "$H" --immutable' in pr)
    kontrol("Rapor ve Drive adimlari if: always()", all(any(x.strip().split("#")[0].strip() == "if: always()" for x in adim_blok(a))
                                                        for a in ("Rapor (ag yok)", "Drive (sir taramasi, --immutable)")))
    kontrol("anahtar diske yazilmaz (sir json yok)", "pfy_sir" not in pr and "--sir-json" not in pr)

    # FAIL: anahtar yok (rclone 3); rapor ham yokken atlanir
    d, env = ortam(rclone_cat=None)
    r = kos(d, env, ANAHTAR_ADIM)
    kontrol("anahtar yok -> adim FAIL + 'anahtari yok'", r.returncode != 0 and "anahtari yok" in r.stdout and "PRINTIFY_API_KEY" not in gh_env(d))
    r = kos(d, env, "Rapor (ag yok)")
    kontrol("ham yok -> rapor atlanir (0)", r.returncode == 0 and "rapor atlandi" in r.stdout)
    shutil.rmtree(d, ignore_errors=True)

    # PASS: anahtar var; oku (sahte) + gercek rapor + Drive; ham katalogda "Ring Bearer"
    d, env = ortam(rclone_cat=ANAHTAR)
    r = kos(d, env, ANAHTAR_ADIM)
    e = gh_env(d)
    kontrol("anahtar okunur: GITHUB_ENV + add-mask", r.returncode == 0 and e.get("PRINTIFY_API_KEY") == ANAHTAR and f"::add-mask::{ANAHTAR}" in r.stdout)
    kontrol("anahtar add-mask disinda stdout'ta yok; _rt'de dosya yok", ANAHTAR not in r.stdout.replace(f"::add-mask::{ANAHTAR}", "")
            and not any((d / "_rt").iterdir()))
    env2 = dict(env, PRINTIFY_API_KEY=ANAHTAR)
    r1 = kos(d, env2, "Katalog oku (yalniz GET)")
    bj = d / "_out" / "ham" / "blueprints.json"
    bj.write_text(json.dumps(json.loads(bj.read_text()) + [{"id": 7, "title": "Ring Bearer Pillow", "description": "password: none"}]))
    r2 = kos(d, env2, "Rapor (ag yok)")
    r3 = kos(d, env2, "Drive (sir taramasi, --immutable)")
    log = (d / "_out" / "KOSU_LOG.txt").read_text() if (d / "_out" / "KOSU_LOG.txt").exists() else ""
    kontrol("temiz: oku 0, gercek rapor 0 (POSTER_OLCUM.csv 282 satiri), Drive yazildi",
            r1.returncode == 0 and r2.returncode == 0 and r3.returncode == 0 and (d / "_drive" / "kopya" / "POSTER_OLCUM.csv").exists()
            and any(x.startswith("282,") for x in (d / "_out" / "POSTER_OLCUM.csv").read_text().splitlines()))
    kontrol("temiz: log dosyasinda add-mask / anahtar yok, OZET var", "normal satir" in log and "OZET poster" in log and "::add-mask::" not in log
            and ANAHTAR not in log)
    kontrol("ham katalogda 'Ring Bearer' / 'password:' Drive'i durdurmaz", r3.returncode == 0)
    kontrol("bash adimlarindaki python alt surecleri ag kapali (sitecustomize yuklendi)", (d / "_ag_yuklendi").exists())
    kontrol("temiz: Drive hedefi kosu_123_1", (d / "_drive" / "hedef").read_text().strip().endswith("PRINTIFY_OLCUM_20261204/kosu_123_1")
            if (d / "_drive" / "hedef").exists() else False)
    shutil.rmtree(d / "_drive", ignore_errors=True)
    # FAIL: rapor dosyasinda sir deseni (anahtar degil) -> sir_koru tara FAIL
    (d / "_out" / "POSTER_OLCUM.md").write_text("x\n::add-mask::BASKADEGER123\n")
    r3 = kos(d, env2, "Drive (sir taramasi, --immutable)")
    kontrol("rapor dosyasinda sir deseni -> sir_koru tara FAIL, Drive yok", r3.returncode != 0 and "sir izi" in r3.stdout and not (d / "_drive").exists())
    (d / "_out" / "POSTER_OLCUM.md").write_text("ok\n")
    (d / "_out" / "KOSU_LOG.txt").write_text("Authorization: Bearer abcdef123456\n")
    r3 = kos(d, env2, "Drive (sir taramasi, --immutable)")
    kontrol("logda Bearer -> Drive yok", r3.returncode != 0 and not (d / "_drive").exists())
    shutil.rmtree(d, ignore_errors=True)

    # FAIL: betik ciktisinda anahtar -> tee engeller, cikis 97
    d, env = ortam(oku_cikti=f"normal\nsizinti {ANAHTAR} burada\n", rclone_cat=ANAHTAR)
    kos(d, env, ANAHTAR_ADIM)
    env2 = dict(env, PRINTIFY_API_KEY=ANAHTAR)
    r1 = kos(d, env2, "Katalog oku (yalniz GET)")
    log = (d / "_out" / "KOSU_LOG.txt").read_text() if (d / "_out" / "KOSU_LOG.txt").exists() else ""
    kontrol("logda anahtar -> cikis 97, satir engellenir", r1.returncode == 97 and "SIR ICEREN SATIR ENGELLENDI" in log and ANAHTAR not in log)
    shutil.rmtree(d, ignore_errors=True)

    # FAIL: ham dosyada anahtar -> Drive'a yazilmaz; oku yarida (cikis 1) -> rapor yine calisir
    d, env = ortam(rclone_cat=ANAHTAR, oku_kod=1)
    kos(d, env, ANAHTAR_ADIM)
    env2 = dict(env, PRINTIFY_API_KEY=ANAHTAR)
    r1 = kos(d, env2, "Katalog oku (yalniz GET)")
    r2 = kos(d, env2, "Rapor (ag yok)")
    kontrol("oku cikis 1 -> rapor eldeki hamdan tablo uretir", r1.returncode == 1 and r2.returncode == 0 and (d / "_out" / "POSTER_OLCUM.md").exists())
    (d / "_out" / "ham" / "b.json").write_text('{"x": "' + ANAHTAR + '"}')
    r3 = kos(d, env2, "Drive (sir taramasi, --immutable)")
    kontrol("ciktida anahtar -> Drive FAIL, kopya yok", r3.returncode != 0 and "Drive'a yazilmadi" in r3.stdout and not (d / "_drive").exists())
    shutil.rmtree(d, ignore_errors=True)

    hata = [a for a, ok in SONUC if not ok]
    print(f"SONUC {len(SONUC) - len(hata)}/{len(SONUC)} PASS" + (f" | FAIL: {hata}" if hata else ""))
    return 1 if hata else 0


if __name__ == "__main__":
    sys.exit(main())
