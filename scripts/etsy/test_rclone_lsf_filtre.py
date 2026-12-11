"""#116 3. tur DUSUK-5: camstd-taslak-yaz.yml'in kullandigi rclone lsf filtreleri GERCEK rclone ile olculur ve
test_camstd_yaz_wf.py'deki sahte rclone ile birebir karsilastirilir.

Olculen komutlar (yml :105, :109, :162, :165):
  rclone lsf "$O" --files-only --include DURUM.json
  rclone lsf "${O%/*}" --dirs-only --include "${O##*/}/"
Gercek rclone yerel klasor agaclarinda kosar (uzak yok, ag yok). Her senaryoda gercek ve sahte rclone'un cikis kodu ve
satir listesi ayni olmali. Bilinen FAIL: sahte rclone'un tam eslesmesi onek eslesmesine bozulunca karsilastirma FAIL vermeli.
Not: yerel arka uc olculur; Drive arka ucu ayni filtre motorunu kullanir ama klasor/dosya ayrimi Drive'da ayrica olculmedi.
Gercek rclone PATH'te yoksa FAIL (CI isi rclone kurar: ai-beyan-test.yml rclone-filtre isi). Calistir: python3 scripts/etsy/test_rclone_lsf_filtre.py
"""
import os, re, shutil, socket, subprocess, sys, tempfile
from pathlib import Path


def _ag_yok(*a, **k):
    raise RuntimeError("AG KAPALI (test_rclone_lsf_filtre)")


socket.socket.connect = _ag_yok
socket.create_connection = _ag_yok

KOK = Path(__file__).resolve().parents[2]
SONUC = []


def k(ad, kosul, d=""):
    SONUC.append(bool(kosul))
    print(("PASS " if kosul else "FAIL ") + ad + ("" if kosul else f" | {str(d)[:600]}"), flush=True)


def sahte_metin():
    s = (KOK / "scripts/etsy/test_camstd_yaz_wf.py").read_text(encoding="utf-8")
    m = re.search(r"SAHTE_RCLONE = r'''(.*?)'''", s, re.S)
    assert m, "SAHTE_RCLONE bulunamadi"
    return m.group(1)


# Senaryolar: (ad, kurulum fonksiyonu, komut) ; kurulum ust klasoru doldurur. O = <ust>/TASLAK
def kur_tam(u):
    (u / "TASLAK").mkdir(); (u / "TASLAK" / "DURUM.json").write_text("{}")
    (u / "TASLAK" / "DURUM.json.bak").write_text("{}"); (u / "TASLAK" / "eski").mkdir(); (u / "TASLAK" / "eski" / "DURUM.json").write_text("{}")
    (u / "TASLAK_ESKI").mkdir(); (u / "XTASLAK").mkdir(); (u / "taslak").mkdir(); (u / "TASLAKx.txt").write_text("x")


def kur_taslaksiz(u):
    (u / "TASLAK_ESKI").mkdir(); (u / "XTASLAK").mkdir(); (u / "taslak").mkdir(); (u / "TASLAK.txt").write_text("x")


def kur_dosya_adli_taslak(u):
    (u / "TASLAK").write_text("dosya, klasor degil")


def kur_bos_taslak(u):
    (u / "TASLAK").mkdir()


def kur_ust_yok(u):
    shutil.rmtree(u)


SENARYO = [("TASLAK var (DURUM + benzer adlar)", kur_tam), ("TASLAK yok, benzer adli klasorler var", kur_taslaksiz),
           ("TASLAK adinda dosya var, klasor yok", kur_dosya_adli_taslak), ("TASLAK bos", kur_bos_taslak),
           ("ust klasor de yok", kur_ust_yok)]
KOMUT = [("dirs-only TASLAK/", lambda u: (str(u), ["--dirs-only", "--include", "TASLAK/"])),
         ("files-only DURUM.json", lambda u: (str(u / "TASLAK"), ["--files-only", "--include", "DURUM.json"]))]


def kos_gercek(rc, yol, arg):
    p = subprocess.run([rc, "lsf", yol] + arg, capture_output=True, text=True)
    return p.returncode, sorted(x for x in p.stdout.splitlines() if x)


def kos_sahte(sahte, fake_kok, yol, arg, td):
    rel = os.path.relpath(yol, fake_kok).replace(os.sep, "/")
    env = dict(os.environ, FAKE=str(fake_kok).replace(os.sep, "/"), RLOG=str(td / "rlog.txt"), RBOZ="")
    p = subprocess.run(["bash", str(sahte), "lsf", "gdrive:" + rel] + arg, capture_output=True, text=True, env=env)
    return p.returncode, sorted(x for x in p.stdout.splitlines() if x)


def karsilastir(rc, sahte_metni, td, etiket):
    sahte = td / f"sahte_{etiket}.sh"; sahte.write_text(sahte_metni, newline="\n")
    fark = []
    for sad, kur in SENARYO:
        for kad, kom in KOMUT:
            fk = Path(tempfile.mkdtemp(prefix=f"fk_{etiket}_", dir=td)); u = fk / "ust"; u.mkdir()
            kur(u)
            yol, arg = kom(u)
            g, s = kos_gercek(rc, yol, arg), kos_sahte(sahte, fk, yol, arg, td)
            print(f"  [{etiket}] {sad} / {kad}: gercek rc={g[0]} {g[1]} | sahte rc={s[0]} {s[1]}")
            if g != s:                       # cikis kodu ve satir listesi birebir
                fark.append((sad, kad, g, s))
            ozel.append((etiket, sad, kad, g, s))
    return fark


if __name__ == "__main__":
    rc = shutil.which("rclone")
    k("gercek rclone PATH'te (CI isi kurar)", rc is not None, "rclone yok")
    if rc:
        print(subprocess.run([rc, "version"], capture_output=True, text=True).stdout.splitlines()[0])
        ozel = []
        with tempfile.TemporaryDirectory() as t:
            td = Path(t)
            S = sahte_metin()
            fark = karsilastir(rc, S, td, "asil")
            k("sahte rclone lsf = gercek rclone lsf (5 senaryo x 2 komut; cikis kodu + satirlar birebir)", not fark, fark)
            g_yok = [x for x in ozel if x[1] in ("ust klasor de yok", "TASLAK yok, benzer adli klasorler var") and x[2].startswith("files")]
            k("gercek rclone: olmayan klasorde lsf cikis 3 (yml 'klasor yok' dalinin dayanagi)", all(x[3][0] == 3 for x in g_yok), g_yok)
            g_tam = [x for x in ozel if x[1].startswith("TASLAK var") and x[2].startswith("dirs")]
            k("gercek rclone: --dirs-only --include TASLAK/ yalniz 'TASLAK/' verir (benzer adlar yok)", [x[3][1] for x in g_tam] == [["TASLAK/"]], g_tam)
            # bilinen FAIL: sahte tam eslesme onek eslesmesine bozulur -> karsilastirma farki gormeli
            bozuk = S.replace('if [ -z "$inc" ] || [ "$b" = "$inc" ]; then', 'if [ -z "$inc" ] || [[ "$b" == "${inc%/}"* ]]; then')
            assert bozuk != S, "bozulma deseni bulunamadi"
            g_dos = [x for x in ozel if x[1].startswith("TASLAK adinda dosya") and x[2].startswith("files")]
            k("gercek rclone: yol klasor degil dosyaysa lsf cikis 1 (yml: rc != 0 ve != 3 -> DUR)", [x[3][0] for x in g_dos] == [1], g_dos)
            ozel = []
            k("bilinen FAIL: onek eslesen bozuk sahte rclone gercekten ayrisir", bool(karsilastir(rc, bozuk, td, "bozuk")))
    print(f"OZET {sum(SONUC)}/{len(SONUC)}")
    sys.exit(0 if all(SONUC) else 1)
