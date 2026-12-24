#!/usr/bin/env python3
"""Siparis sahiplenme (5 Ara 2026; bagimsiz inceleme ORTA 4 / YUKSEK 2): ayni siparisi (ayni opak iz) ayni anda iki uretim kosusu URETMEZ.
Gizli Drive ASTROLOVE/SIPARIS/OTOMATIK_DURUM/<iz>.json okunur (fail-closed: dosya varsa okunmasi zorunlu; klasor yoksa yalniz ust klasor
okunabildiyse "ilk kosu"), sonra:
  tamam + kaynak etsy          -> DUR (zaten uretildi; Serdar yeniden isterse kaynak=degisken ile)
  uretimde + baska kosu        -> o kosu GitHub'da hala aktifse ya da durumu okunamazsa DUR; bittiyse devralinir
  digerleri / yok              -> devralinir
Devralma: durum = uretimde, kosu = bu kosu, deneme = taramanin yazdigi deneme (tetiklendi / uretimde) ya da 1. Es zamanli kosularda TEK KAZANAN
kurali: yaris() (23 Ara 2026). Ek: is akisi duzeyinde siparis basina concurrency grubu (siparis-otomatik.yml iz isi).
form ANAHTAR: siparis no'suz form kosusu icin ayni girdilerle aktif kosu varsa ya da daha once PASS (kalici) ise DUR (YENIDEN=1 haric).
GITHUB_ENV'e DENEME yazilir. Deger basmaz (iz opak). Kullanim: sahiplen.py KAYNAK IZ | sahiplen.py form ANAHTAR   (cikis 0 devralindi, 1 DUR)"""
import json
import os
import re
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
    for n in range(3):
        try:
            with urllib.request.urlopen(q, timeout=10) as y:
                return json.loads(y.read().decode()).get("status")
        except Exception:   # noqa: BLE001
            if n < 2:
                uyu(.4)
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


def rc_yaz(icerik, uzak):
    f = Path(tempfile.mkdtemp()) / "d"
    f.write_text(icerik, encoding="utf-8")
    return subprocess.run(["rclone", "copyto", str(f), uzak], capture_output=True).returncode == 0


def uyu(carpan=1.0):
    time.sleep(float(os.environ.get("SAHIP_BEKLE_SN", "5")) * carpan)


ASAMA = ("istek", "aday", "cekildi", "kazandi", "bitti")
YARIS_TUR, YARIS_AZAMI_SN = 60, 600                   # cozulmemis rakip / gec gorunen dosya icin en cok yoklama ve sure


KAYBETTI = "sahiplenme yarisini baska kosu kazandi"
BELIRSIZ_RAKIP = "ayni siparisi isteyen baska kosunun sonucu beklenen surede belli olmadi"


def talepler(ad):
    """{kosu: asamalar} ya da None (okunamadi). Talep dosyasinin bilgisi ADINDA: <ad>.<kosu>-<deneme>.<asama>; icerigi okunmaz."""
    r = subprocess.run(["rclone", "lsf", DURUM, "--files-only"], capture_output=True, text=True)
    if r.returncode != 0:
        return None
    t = {}
    for x in r.stdout.splitlines():
        m = re.fullmatch(re.escape(ad) + r"\.([0-9]+)-([0-9]+)\.([a-z]+)", x)
        if m and m[3] in ASAMA:
            t.setdefault((int(m[1]), int(m[2])), set()).add(m[3])
    return t


def yaris(ad, kendi):
    """Ayni siparisi ayni anda isteyen kosulardan TAM BIRI kazanir (23 Ara 2026). -> "" (kazandi) ya da DUR nedeni.
    Eski yontem (tek dosyaya yaz, bekle, geri oku) iki kusurluydu: Drive ayni adli iki dosyaya izin verir, ilk kez ayni anda yazan iki kosu iki
    kopya gorup IKISI DE cekiliyordu; ayrica gec yazan kosu, beklemesi bitmis kazananin ustune yazip IKINCI kez uretebilirdi.
    Yeni yontem: her kosu yalniz KENDI adli dosyalarini yazar, hicbir dosyanin ustune yazilmaz.
      1. istek yaz, listele. Kazanmis kosu ya da daha ONCE baslamis (kucuk numarali) istekli varsa cekil. Daha SONRA baslamis ama aday olmus kosu
         varsa onun sonucunu bekle (ya beni gorup cekilir ya da coktan kazanmistir).
      2. aday yaz, yeniden listele. Kazanmis ya da kucuk numarali istekli varsa cekil; yoksa kazandi yaz.
    Neden tek: iki kosudan en az biri otekinin istegini adayliktan SONRAKI listede gorur ve gorunce cekilen hep buyuk numaralidir. Neden en az bir:
    kucuk numarali kosu yalniz kazanan varsa cekilir. Bitmis kosularin talepleri sayilmaz (yarida olen kosu siparisi kilitlemez); kazanan, bittigini
    gordugu kosulara bitti isareti koyar (bir daha GitHub'a sorulmaz). Varsayim: Drive'a yazilan dosya listede en gec bekleme suresi icinde gorunur;
    kendi dosyam gec gorunuyorsa liste eski sayilir ve beklenir."""
    ben, durumlar, bitmis = (int(kendi), int(os.environ.get("GITHUB_RUN_ATTEMPT") or 1)), {}, set()
    son = time.monotonic() + YARIS_AZAMI_SN

    def yaz(asama):
        return rc_yaz(asama, f"{DURUM}/{ad}.{ben[0]}-{ben[1]}.{asama}")

    def cekil(neden):
        yaz("cekildi")                               # yazilamazsa da guvenli: rakip bu kosunun bitmesini GitHub'dan gorur
        return neden

    def kaybetti(hata, kosu):
        if not hata and any(k[0] == kosu and d is None for k, d in durumlar.items()):
            hata = f"baska kosunun ({kosu}) bitip bitmedigi GitHub'dan okunamadi"
        return cekil(hata or KAYBETTI)

    def suruyor(k):
        if durumlar.get(k) != "completed":           # yalniz "bitti" saklanir; (kosu, deneme): Re-run ayni numarayla yeniden baslar
            durumlar[k] = kosu_durumu(k[0])
        return durumlar[k] is None or durumlar[k] in AKTIF

    def sonuclandi(k):
        """kazanan kosu isini bitirip sonucunu yazmis (GitHub'da birkac saniye daha 'suruyor' gorunebilir). Re-run'da durum eski denemeden kalabilir: sayilmaz."""
        _, d = durum_oku(ad)
        return k[1] == 1 and bool(d) and str(d.get("kosu")) == str(k[0]) and d.get("durum") not in (None, "uretimde")

    def rakipler(asama):
        """-> (hata, kazanan, once, aday). Kendi dosyam listede gorunene kadar liste eski sayilir."""
        for n in range(YARIS_TUR):
            t = talepler(ad)
            if t is None:
                return "sahiplenme listesi okunamadi", 0, 0, 0
            if asama in t.get(ben, ()):
                break
            uyu(.2)
        else:
            return "sahiplenme kaydi Drive listesinde gorunmedi", 0, 0, 0
        r = {}
        for k, a in t.items():
            if k[0] != ben[0] and not a & {"cekildi", "bitti"}:
                if ("kazandi" in a and sonuclandi(k)) or not suruyor(k):
                    bitmis.add(k)
                else:
                    r[k] = a
        return "", next((k[0] for k, a in r.items() if "kazandi" in a), 0), next((k[0] for k in r if k < ben), 0), next((k[0] for k, a in r.items() if "aday" in a), 0)

    if not yaz("istek"):
        return "durum (sahiplenme) yazilamadi"
    uyu()
    for n in range(YARIS_TUR):
        hata, kazanan, once, aday = rakipler("istek")
        if hata or kazanan or once:
            return kaybetti(hata, kazanan or once)
        if not aday:
            break
        if time.monotonic() > son:
            return cekil(BELIRSIZ_RAKIP)
        uyu()                                        # sonra baslamis aday: ya cekilecek ya kazandi yazacak
    else:
        return cekil(BELIRSIZ_RAKIP)
    if not yaz("aday"):
        return cekil("durum (sahiplenme) yazilamadi")
    uyu()
    hata, kazanan, once, _ = rakipler("aday")
    if hata or kazanan or once:
        return kaybetti(hata, kazanan or once)
    if not yaz("kazandi"):
        return cekil("durum (sahiplenme) yazilamadi")
    for k in sorted(bitmis):
        rc_yaz("bitti", f"{DURUM}/{ad}.{k[0]}-{k[1]}.bitti")      # yazilamazsa sonraki kosu yeniden sorar
    return ""


def durum_yaz_kendi(ad, icerik, kendi):
    """Yarisi kazanan kosu durumu yazar ve geri okur (dosya tek ve kosu bu kosu olmali)."""
    if not rc_yaz(json.dumps(icerik), f"{DURUM}/{ad}.json"):
        return "durum (sahiplenme) yazilamadi"
    uyu()
    for _ in range(YARIS_TUR):                       # yeni dosya listede gec gorunebilir: 0 ise yeniden bak; 2 ve ustu hemen DUR
        r = subprocess.run(["rclone", "lsjson", DURUM, "--files-only"], capture_output=True, text=True)
        try:
            n = sum(1 for x in json.loads(r.stdout or "[]") if x.get("Name") == f"{ad}.json") if r.returncode == 0 else -1
        except ValueError:
            n = -1
        if n > 0:
            break
        uyu(.2)
    if n != 1:
        return f"sahiplenme dogrulanamadi (ayni adli dosya sayisi {n})" + ("; Drive OTOMATIK_DURUM klasorunde bu siparisin iki kaydindan eskisi silinmeli, sonra yeni kosu yeniden_uret isaretli baslatilmali" if n > 1 else "")
    g = subprocess.run(["rclone", "cat", f"{DURUM}/{ad}.json"], capture_output=True, text=True)
    try:
        k = json.loads(g.stdout).get("kosu") if g.returncode == 0 else None
    except ValueError:
        k = None
    if str(k) != kendi:
        return "durum kaydi bu kosunun degil"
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

    def engel():
        d = durum_oku(ad)[1] or {}
        ak = aktif_baska(d, kendi)
        if ak:
            return f"ayni form bilgileriyle baska kosu suruyor ya da durumu okunamadi ({ak}): DUR"
        if d.get("kosu") and str(d.get("kosu")) != kendi and os.environ.get("YENIDEN") != "1":
            du = d.get("durum") or "?"
            ek = " (KONTROL ET: onceki uretim suruyor olabilir)" if du == "zaman_asimi" else ""
            return f"bu form bilgileri daha once calisti (son durum {du}){ek}: otomatik yeniden uretim YOK; bilerek yeniden icin formda yeniden_uret"
        return ""
    h = engel()
    if not h:
        h = yaris(ad, kendi)
        h = f"{h}: DUR. {OBUR}" if h else engel()              # kazanana kadar baska kosu uretip bitmis olabilir: durum yeniden okunur
        h = h or durum_yaz_kendi(ad, dict(durum="uretimde", kosu=kendi, zaman=utc(), zaman_epoch=time.time(), kaynak="form"), kendi)
    if h:
        print(f"::error title=AYNI FORM::{h}")
        return 1
    print("FORM SAHIPLENDI")
    return 0


ETSY_DEVRAL = (None, "tetiklendi", "yarim")          # kaynak=etsy: yalniz yeni siparis ya da taramanin kontrollu yeniden denemesi
OBUR = "Obur kosunun sonucuna bak: dosyalar oradaysa is tamam; o da durduysa onun NE YAPILACAK satirina uy, satir yoksa (ya da sen formda duzeltme yaptiysan) yeni kosuyu yeniden_uret isaretli baslat"
YENI_KOSU = "Birkac dakika sonra yeni kosu baslat; siparisin durumu uretimde kaldiysa yeniden_uret isaretle"
DEGISKEN_DEVRAL = (None, "belirsiz")                 # kaynak=degisken + siparis no: Serdar'in degiskeni belirsiz siparisi cozer


def main(kaynak, iz):
    """KARARLAR_81 m4: kontrolsuz yeniden uretim YOK. etsy: yalniz durum yok / tetiklendi / yarim (taramanin kontrollu denemesi); degisken
    (siparis no ile): yalniz durum yok / belirsiz; digerleri (tamam, fail, kontrol_et, zaman_asimi, bitmis uretimde) yalniz yeniden_uret ile
    (YENIDEN=1, yalniz degisken). Baska kosu aktifken her durumda DUR."""
    kendi = str(os.environ["GITHUB_RUN_ID"])

    def engel():
        """-> (baslik, neden, durum)"""
        d = durum_oku(iz)[1] or {}
        du, ak = d.get("durum"), aktif_baska(d, kendi)
        if ak:
            return "BASKA KOSU", f"bu siparisi baska bir kosu uretiyor ya da durumu okunamadi ({ak}): DUR. {OBUR}", d
        izinli = ETSY_DEVRAL if kaynak == "etsy" else DEGISKEN_DEVRAL
        if du not in izinli and not (kaynak != "etsy" and os.environ.get("YENIDEN") == "1"):
            ek = {"tamam": "zaten uretildi", "zaman_asimi": "KONTROL ET: onceki uretim suruyor olabilir"}.get(du, "son durum")
            return "YENIDEN URETIM YOK", (f"siparis durumu {du} ({ek}): otomatik yeniden uretim YOK"
                                          + ("; bilerek yeniden icin formda yeniden_uret" if kaynak != "etsy" else "; Etsy siparisinde yeniden deneme yalniz taramanin kontrollu denemesi")), d
        return "", "", d
    baslik, h, d = engel()
    if not h:
        h = yaris(iz, kendi)
        if h:
            rakip = h in (KAYBETTI, BELIRSIZ_RAKIP) or "GitHub'dan" in h
            baslik, h = "BASKA KOSU" if rakip else "SAHIPLENME", f"{h}: DUR. " + (OBUR if rakip else YENI_KOSU)
        else:
            baslik, h, d = engel()                   # kazanana kadar baska kosu uretip bitmis olabilir: durum yeniden okunur
    if h:
        print(f"::error title={baslik}::{h}")
        return 1
    du = d.get("durum")
    deneme = int(d.get("deneme") or 1) if du in ("tetiklendi", "uretimde", "yarim") else 1
    h = durum_yaz_kendi(iz, dict(durum="uretimde", kosu=kendi, deneme=deneme, zaman=utc(), zaman_epoch=time.time(), kaynak=kaynak), kendi)
    if h:
        print(f"::error title=DURUM KAYDI::{h}: DUR, uretilmedi. {YENI_KOSU}")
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
