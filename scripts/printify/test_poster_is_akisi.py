#!/usr/bin/env python3
"""kolye-arastirma.yml (dal printify-poster-olcum) printify isi kabuk testi. AG YOK: rclone ve poster_olcum.py sahte (PATH / kopya agac);
adimlar GitHub varsayilan kabuguyla (bash -e) kosar. Python alt sureclerinde ag kapali (sitecustomize; -I'li cagri sahte betige gider).
Bilinen PASS: anahtar okunur (maskeli, GITHUB_ENV + sir json), temiz cikti Drive'a (sahte) yazilir, pazar (Etsy) isi if: false.
Bilinen FAIL: anahtar yok (rclone 3) -> is FAIL; logda anahtar -> satir engellenir, cikis 97; ciktida anahtar -> Drive'a yazilmaz;
sir dosyasi yokken anahtar varsa -> DUR."""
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


def adim(ad):
    sat = WF.read_text(encoding="utf-8").split("\n  printify:\n", 1)[1].splitlines()
    i = next(k for k, x in enumerate(sat) if x.strip() == f"- name: {ad}")
    j = next(k for k in range(i + 1, len(sat)) if sat[k].strip() == "run: |")
    g = len(sat[j]) - len(sat[j].lstrip())
    govde = []
    for x in sat[j + 1:]:
        if x.strip() and len(x) - len(x.lstrip()) <= g:
            break
        govde.append(x[g + 2:])
    return "\n".join(govde).replace("${{ github.run_id }}", "123") + "\n"


def ortam(oku_cikti="normal satir\n", oku_kod=0, rclone_cat=None):
    d = Path(tempfile.mkdtemp(prefix="pfy_wf_"))
    (d / "scripts" / "printify").mkdir(parents=True)
    (d / "scripts" / "guvenlik").symlink_to(KOK / "scripts" / "guvenlik")
    (d / "scripts" / "printify" / "poster_olcum.py").write_text(
        "import sys, pathlib\n"
        f"sys.stdout.write(open({str(d / 'oku.txt')!r}).read())\n"
        "if sys.argv[1] == 'oku':\n    pathlib.Path(sys.argv[2]).mkdir(parents=True, exist_ok=True)\n"
        "    (pathlib.Path(sys.argv[2]) / 'a.json').write_text('{}')\n"
        "else:\n    (pathlib.Path(sys.argv[2]) / 'POSTER_OLCUM.md').write_text('# ok')\n"
        f"sys.exit({oku_kod})\n")
    (d / "oku.txt").write_text(oku_cikti)
    b = d / "_bin"
    b.mkdir()
    cat = ("exit 3" if rclone_cat is None else f"printf '%s' '{rclone_cat}'")
    (b / "rclone").write_text("#!/bin/bash\n"
                              "if [ \"$1\" = cat ]; then " + cat + "; fi\n"
                              "if [ \"$1\" = copy ]; then mkdir -p \"$DRIVE\" && cp -r \"$2\" \"$DRIVE/kopya\" && echo \"$3\" > \"$DRIVE/hedef\"; fi\n")
    (b / "rclone").chmod((b / "rclone").stat().st_mode | stat.S_IEXEC)
    ag = d / "_ag"
    ag.mkdir()
    (ag / "sitecustomize.py").write_text("import socket\ndef _y(*a, **k):\n    raise AssertionError('ag')\n"
                                         "socket.socket.connect = _y\nsocket.getaddrinfo = _y\n")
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


def main():
    pazar = is_metni("pazar")
    kontrol("pazar (Etsy) isi if: ${{ false }}", any(x.split("#")[0].strip() == "if: ${{ false }}" and x.startswith("    if:")
                                                    for x in pazar.split("\n    steps:")[0].splitlines()))
    pr = WF.read_text(encoding="utf-8").split("\n  printify:\n", 1)[1]
    kontrol("printify isinde Etsy / kilit / siparis yok", not any(s in pr for s in ("ETSY", "kilit_bekle", "receipt", "orders")))
    kontrol("Drive hedefi PRINTIFY_OLCUM_20261204/kosu_<run_id>, --immutable",
            'gdrive:ASTROLOVE/TEMP/PRINTIFY_OLCUM_20261204/kosu_${{ github.run_id }}" --immutable' in pr)

    # FAIL: anahtar yok (rclone 3)
    d, env = ortam(rclone_cat=None)
    r = kos(d, env, "rclone.conf + Printify anahtari (maskeli; yoksa FAIL)")
    kontrol("anahtar yok -> adim FAIL + 'anahtari yok'", r.returncode != 0 and "anahtari yok" in r.stdout and "PRINTIFY_API_KEY" not in gh_env(d))
    shutil.rmtree(d, ignore_errors=True)

    # PASS: anahtar var; temiz oku + rapor + Drive
    d, env = ortam(rclone_cat=ANAHTAR)
    r = kos(d, env, "rclone.conf + Printify anahtari (maskeli; yoksa FAIL)")
    e = gh_env(d)
    kontrol("anahtar okunur: GITHUB_ENV + add-mask + sir json (600 umask)", r.returncode == 0 and e.get("PRINTIFY_API_KEY") == ANAHTAR and
            f"::add-mask::{ANAHTAR}" in r.stdout and (d / "_rt" / "pfy_sir.json").exists() and
            oct((d / "_rt" / "pfy_sir.json").stat().st_mode & 0o777) == "0o600")
    kontrol("anahtar add-mask disinda stdout'ta yok", ANAHTAR not in r.stdout.replace(f"::add-mask::{ANAHTAR}", ""))
    env2 = dict(env, PRINTIFY_API_KEY=ANAHTAR)
    r1 = kos(d, env2, "Katalog oku (yalniz GET)")
    r2 = kos(d, env2, "Rapor (ag yok)")
    r3 = kos(d, env2, "Drive (sir taramasi, --immutable)")
    log = (d / "_out" / "KOSU_LOG.txt").read_text() if (d / "_out" / "KOSU_LOG.txt").exists() else ""
    kontrol("temiz: oku 0, rapor 0, Drive yazildi", r1.returncode == 0 and r2.returncode == 0 and r3.returncode == 0 and (d / "_drive" / "kopya").exists())
    kontrol("temiz: log dosyasinda add-mask / anahtar yok", "normal satir" in log and "::add-mask::" not in log and ANAHTAR not in log)
    kontrol("temiz: Drive hedefi kosu_123", (d / "_drive" / "hedef").read_text().strip().endswith("PRINTIFY_OLCUM_20261204/kosu_123")
            if (d / "_drive" / "hedef").exists() else False)
    shutil.rmtree(d, ignore_errors=True)

    # FAIL: betik ciktisinda anahtar -> tee engeller, cikis 97
    d, env = ortam(oku_cikti=f"normal\nsizinti {ANAHTAR} burada\n", rclone_cat=ANAHTAR)
    kos(d, env, "rclone.conf + Printify anahtari (maskeli; yoksa FAIL)")
    env2 = dict(env, PRINTIFY_API_KEY=ANAHTAR)
    r1 = kos(d, env2, "Katalog oku (yalniz GET)")
    log = (d / "_out" / "KOSU_LOG.txt").read_text() if (d / "_out" / "KOSU_LOG.txt").exists() else ""
    kontrol("logda anahtar -> cikis 97, satir engellenir", r1.returncode == 97 and "SIR ICEREN SATIR ENGELLENDI" in log and ANAHTAR not in log)
    shutil.rmtree(d, ignore_errors=True)

    # FAIL: ciktida (ham dosya) anahtar -> Drive'a yazilmaz
    d, env = ortam(rclone_cat=ANAHTAR)
    kos(d, env, "rclone.conf + Printify anahtari (maskeli; yoksa FAIL)")
    env2 = dict(env, PRINTIFY_API_KEY=ANAHTAR)
    kos(d, env2, "Katalog oku (yalniz GET)")
    (d / "_out" / "ham" / "b.json").write_text('{"x": "' + ANAHTAR + '"}')
    r3 = kos(d, env2, "Drive (sir taramasi, --immutable)")
    kontrol("ciktida anahtar -> Drive FAIL, kopya yok", r3.returncode != 0 and "Drive'a yazilmadi" in r3.stdout and not (d / "_drive").exists())
    # FAIL: sir dosyasi silinmisken anahtar varsa DUR
    (d / "_out" / "ham" / "b.json").unlink()
    (d / "_rt" / "pfy_sir.json").unlink()
    r3 = kos(d, env2, "Drive (sir taramasi, --immutable)")
    kontrol("sir json yok + anahtar var -> DUR", r3.returncode != 0 and "sir dosyasi yok" in r3.stdout and not (d / "_drive").exists())
    # FAIL: sir_koru tara anahtar json'u kullanir (grep -F atlanmis gibi: anahtarin bir parcasi degil, tam deger; tara ayri kanit)
    (d / "_rt" / "pfy_sir.json").write_text('{"printify_api_key": "' + ANAHTAR + '"}')
    r = subprocess.run([sys.executable, str(KOK / "scripts/guvenlik/sir_koru.py"), "tara", "--sir-json", str(d / "_rt" / "pfy_sir.json"),
                        str(d / "_out")], capture_output=True, text=True, timeout=60, env=env)
    kontrol("tara temiz cikti -> 0", r.returncode == 0)
    (d / "_out" / "c.txt").write_text("x " + ANAHTAR + "\n")
    r = subprocess.run([sys.executable, str(KOK / "scripts/guvenlik/sir_koru.py"), "tara", "--sir-json", str(d / "_rt" / "pfy_sir.json"),
                        str(d / "_out")], capture_output=True, text=True, timeout=60, env=env)
    kontrol("tara anahtarli cikti -> 1, deger yazilmaz", r.returncode == 1 and ANAHTAR not in r.stdout)
    shutil.rmtree(d, ignore_errors=True)

    hata = [a for a, ok in SONUC if not ok]
    print(f"SONUC {len(SONUC) - len(hata)}/{len(SONUC)} PASS" + (f" | FAIL: {hata}" if hata else ""))
    return 1 if hata else 0


if __name__ == "__main__":
    sys.exit(main())
