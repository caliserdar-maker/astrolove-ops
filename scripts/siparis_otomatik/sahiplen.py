#!/usr/bin/env python3
"""Siparis sahiplenme (5 Ara 2026; bagimsiz inceleme ORTA 4 / YUKSEK 2): ayni siparisi (ayni opak iz) ayni anda iki uretim kosusu URETMEZ.
Gizli Drive ASTROLOVE/SIPARIS/OTOMATIK_DURUM/<iz>.json okunur (fail-closed: dosya varsa okunmasi zorunlu; klasor yoksa yalniz ust klasor
okunabildiyse "ilk kosu"), sonra:
  tamam + kaynak etsy          -> DUR (zaten uretildi; Serdar yeniden isterse kaynak=degisken ile)
  uretimde + baska kosu        -> o kosu GitHub'da hala aktifse ya da durumu okunamazsa DUR; bittiyse devralinir
  digerleri / yok              -> devralinir
Devralma: durum = uretimde, kosu = bu kosu, deneme = taramanin yazdigi deneme (tetiklendi / uretimde) ya da 1; atomik: yaz, bekle, geri oku
(kazanan tek; ayni adli iki dosya = DUR). Ek: is akisi duzeyinde siparis basina concurrency grubu (siparis-otomatik.yml iz isi).
form ANAHTAR: siparis no'suz form kosusu icin ayni girdilerle aktif kosu varsa ya da daha once PASS (kalici) ise DUR (YENIDEN=1 haric).
GITHUB_ENV'e DENEME yazilir. Deger basmaz (iz opak). Kullanim: sahiplen.py KAYNAK IZ | sahiplen.py form ANAHTAR   (cikis 0 devralindi, 1 DUR)"""
import json
import os
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ortak import utc, uzak_var  # noqa: E402

DURUM = "gdrive:ASTROLOVE/SIPARIS/OTOMATIK_DURUM"
AKTIF = {"queued", "in_progress", "waiting", "requested", "pending"}


def kosu_durumu(kid):
    u = f"{os.environ.get('GITHUB_API_URL', 'https://api.github.com')}/repos/{os.environ['GITHUB_REPOSITORY']}/actions/runs/{kid}"
    q = urllib.request.Request(u, headers={"Authorization": f"Bearer {os.environ.get('GH_TOKEN', '')}", "Accept": "application/vnd.github+json"})
    try:
        with urllib.request.urlopen(q, timeout=30) as y:
            return json.loads(y.read().decode()).get("status")
    except Exception:   # noqa: BLE001
        return None


def durum_oku(iz):
    """-> (var_mi, icerik) ; okunamazsa SystemExit (DUR)."""
    u = f"{DURUM}/{iz}.json"
    var = uzak_var(u)
    if var is None:                                              # klasor yok mu, okunamadi mi: ust klasorden ayir
        r = subprocess.run(["rclone", "lsf", "gdrive:ASTROLOVE/SIPARIS", "--dirs-only"], capture_output=True, text=True)
        if r.returncode != 0 or "OTOMATIK_DURUM/" in r.stdout.splitlines():
            raise SystemExit("::error::durum okunamadi: DUR (cift uretim riski)")
        return False, None
    if not var:
        return False, None
    r = subprocess.run(["rclone", "cat", u], capture_output=True, text=True)
    try:
        d = json.loads(r.stdout) if r.returncode == 0 else None
    except ValueError:
        d = None
    if not isinstance(d, dict):
        raise SystemExit("::error::durum dosyasi okunamadi / bozuk: DUR (cift uretim riski)")
    return True, d


def atomik_yaz(ad, icerik, kendi):
    """Yaz, SAHIP_BEKLE_SN bekle, yeniden oku (KARARLAR_77 madde 2): dosya tek olmali ve kosu bu kosu olmali; degilse kaybeden cikar.
    Es zamanli iki yazimda son yazan kazanir; ikisi de geri okuyup ayni sonucu gorur. Ayni adli iki dosya (es zamanli ilk olusturma) ->
    ikisi de DUR (temkinli)."""
    f = Path(tempfile.mkdtemp()) / "d.json"
    f.write_text(json.dumps(icerik), encoding="utf-8")
    if subprocess.run(["rclone", "copyto", str(f), f"{DURUM}/{ad}.json"], capture_output=True).returncode != 0:
        return "durum (sahiplenme) yazilamadi"
    time.sleep(float(os.environ.get("SAHIP_BEKLE_SN", "5")))
    r = subprocess.run(["rclone", "lsjson", DURUM, "--files-only"], capture_output=True, text=True)
    try:
        n = sum(1 for x in json.loads(r.stdout or "[]") if x.get("Name") == f"{ad}.json") if r.returncode == 0 else -1
    except ValueError:
        n = -1
    if n != 1:
        return f"sahiplenme dogrulanamadi (ayni adli dosya sayisi {n})"
    g = subprocess.run(["rclone", "cat", f"{DURUM}/{ad}.json"], capture_output=True, text=True)
    try:
        k = json.loads(g.stdout).get("kosu") if g.returncode == 0 else None
    except ValueError:
        k = None
    if str(k) != kendi:
        return "sahiplenme yarisini baska kosu kazandi"
    return ""


def aktif_baska(d, kendi):
    """Durumdaki 'uretimde' sahibi baska bir kosuysa ve GitHub'da hala aktifse (ya da durumu okunamazsa) -> durum metni; degilse ''."""
    kosu = str(d.get("kosu") or "")
    if d.get("durum") == "uretimde" and kosu and kosu != kendi:
        st = kosu_durumu(kosu)
        if st is None or st in AKTIF:
            return st or "okunamadi"
    return ""


def form(anahtar):
    """Siparis no'suz form kosusu (KARARLAR_77 m2, _79 m3, _81 m4): ayni form girdileri (opak anahtar) icin ONCEKI bir kosu kaydi varsa
    (PASS, FAIL, kontrol_et, zaman_asimi, bitmis uretimde; sure siniri yok) otomatik yeniden URETILMEZ: concurrency kuyrugunda bekleyen ikinci
    tiklama da durur. Bilerek yeniden uretim yalniz formdaki yeniden_uret secimiyle (YENIDEN=1); o durumda bile baska kosu aktifse DUR."""
    kendi = str(os.environ["GITHUB_RUN_ID"])
    ad = f"FORM_{anahtar}"
    _, d = durum_oku(ad)
    d = d or {}
    ak = aktif_baska(d, kendi)
    if ak:
        print(f"::error title=AYNI FORM::ayni form bilgileriyle baska kosu suruyor ya da durumu okunamadi ({ak}): DUR")
        return 1
    if d.get("kosu") and str(d.get("kosu")) != kendi and os.environ.get("YENIDEN") != "1":
        du = d.get("durum") or "?"
        ek = " (KONTROL ET: onceki uretim suruyor olabilir)" if du == "zaman_asimi" else ""
        print(f"::error title=AYNI FORM::bu form bilgileri daha once calisti (son durum {du}){ek}: otomatik yeniden uretim YOK; bilerek yeniden icin formda yeniden_uret")
        return 1
    h = atomik_yaz(ad, dict(durum="uretimde", kosu=kendi, zaman=utc(), zaman_epoch=time.time(), kaynak="form"), kendi)
    if h:
        print(f"::error title=AYNI FORM::{h}: DUR")
        return 1
    print("FORM SAHIPLENDI")
    return 0


ETSY_DEVRAL = (None, "tetiklendi", "yarim")          # kaynak=etsy: yalniz yeni siparis ya da taramanin kontrollu yeniden denemesi
DEGISKEN_DEVRAL = (None, "belirsiz")                 # kaynak=degisken + siparis no: Serdar'in degiskeni belirsiz siparisi cozer


def main(kaynak, iz):
    """KARARLAR_81 m4: kontrolsuz yeniden uretim YOK. etsy: yalniz durum yok / tetiklendi / yarim (taramanin kontrollu denemesi); degisken
    (siparis no ile): yalniz durum yok / belirsiz; digerleri (tamam, fail, kontrol_et, zaman_asimi, bitmis uretimde) yalniz yeniden_uret ile
    (YENIDEN=1, yalniz degisken). Baska kosu aktifken her durumda DUR."""
    kendi = str(os.environ["GITHUB_RUN_ID"])
    _, d = durum_oku(iz)
    d = d or {}
    du = d.get("durum")
    ak = aktif_baska(d, kendi)
    if ak:
        print(f"::error title=BASKA KOSU::bu siparisi baska bir kosu uretiyor ya da durumu okunamadi ({ak}): DUR")
        return 1
    izinli = ETSY_DEVRAL if kaynak == "etsy" else DEGISKEN_DEVRAL
    if du not in izinli and not (kaynak != "etsy" and os.environ.get("YENIDEN") == "1"):
        ek = {"tamam": "zaten uretildi", "zaman_asimi": "KONTROL ET: onceki uretim suruyor olabilir"}.get(du, "son durum")
        print(f"::error title=YENIDEN URETIM YOK::siparis durumu {du} ({ek}): otomatik yeniden uretim YOK"
              + ("; bilerek yeniden icin formda yeniden_uret" if kaynak != "etsy" else "; Etsy siparisinde yeniden deneme yalniz taramanin kontrollu denemesi"))
        return 1
    deneme = int(d.get("deneme") or 1) if du in ("tetiklendi", "uretimde", "yarim") else 1
    h = atomik_yaz(iz, dict(durum="uretimde", kosu=kendi, deneme=deneme, zaman=utc(), zaman_epoch=time.time(), kaynak=kaynak), kendi)
    if h:
        print(f"::error title=BASKA KOSU::{h}: DUR")
        return 1
    g = os.environ.get("GITHUB_ENV")
    if g:
        with open(g, "a", encoding="utf-8") as h:
            h.write(f"DENEME={deneme}\n")
    print(f"SAHIPLENDI deneme {deneme} (onceki durum {du or 'yok'})")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(form(sys.argv[2]) if sys.argv[1] == "form" else main(sys.argv[1], sys.argv[2]))
    except SystemExit as e:
        if isinstance(e.code, str):
            print(e.code)
            sys.exit(1)
        raise
