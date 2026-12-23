#!/usr/bin/env python3
"""Haftalik token yenileme (plan 4.9). Instagram ig_refresh_token, Threads th_refresh_token (60 gun);
Facebook Sayfa token'i ve YouTube refresh token'i salt okuma ile dogrulanir. Yenilenen token Drive'a GERI yazilir.
Bitise 10 gunden az kaldiysa (yenileme sonrasi) ya da hata varsa Drive uyari dosyasi. Cikis 1 = uyari var.
Guvenli sira (23 Ara): yeni token ONCE dogrulanir, eski kimlik SOSYAL_<PLATFORM>_TOKEN_ONCEKI.json'a yedeklenir, sonra yazilir ve
geri okunur; geri okuma tutmazsa eskisi yerine konur. Dogrulama gecmezse Drive'daki kimlige dokunulmaz.
--kuru: yenileme ve yazim yok, yalniz bugunku kimlik dogrulanir ve bitis yazilir."""
import os
import sys
from datetime import datetime, timedelta, timezone

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ortak import Hata, Http, gizle, log  # noqa: E402
import calis  # noqa: E402
import kimlik  # noqa: E402
from kanal import facebook, instagram, threads, youtube  # noqa: E402

IG_G = os.environ.get("IG_GRAPH_BASE", "https://graph.instagram.com").rstrip("/")
TH_G = os.environ.get("TH_GRAPH_BASE", "https://graph.threads.net").rstrip("/")
UYARI_GUN = 10
YENILE = {"instagram": (IG_G, "ig_refresh_token"), "threads": (TH_G, "th_refresh_token")}
DOGRULA = {"facebook": facebook, "youtube": youtube, "instagram": instagram, "threads": threads}


def _yenilenmis(http, p, k, simdi):
    """Yeni token'li kimlik (dogrulanmis). Drive'a yazmaz; k degismez."""
    base, grant = YENILE[p]
    j, _ = http.iste("GET", f"{base}/refresh_access_token", sorgu_sirri=True,
                     params={"grant_type": grant, "access_token": k["token"]})
    yeni = j.get("access_token") or ""
    if not yeni:
        raise Hata("yenileme token donmedi")
    gizle(yeni)
    y = dict(k, token=yeni, yenileme=simdi.isoformat())
    if j.get("expires_in"):
        y["bitis"] = (simdi + timedelta(seconds=int(j["expires_in"]))).isoformat()
    DOGRULA[p].kimlik_dogrula(http, y)
    return y


def _guvenli_yaz(p, eski, yeni):
    kimlik.yedekle(p, eski)
    try:
        kimlik.yaz(p, yeni)
        tamam = kimlik.oku(p) == yeni
    except Hata:
        tamam = False
    if not tamam:
        kimlik.yaz(p, eski)
        raise Hata("yeni kimlik Drive'a yazilamadi; eskisi yerine kondu")


def yenile(http, platformlar, simdi=None, kuru=False):
    simdi = simdi or datetime.now(timezone.utc)
    uyari = []
    for p in platformlar:
        try:
            k = kimlik.oku(p)
        except Hata as e:
            uyari.append(f"token {p}: {e}")
            log(f"{p}: FAIL {e}")
            continue
        try:
            if p in YENILE and not kuru:
                y = _yenilenmis(http, p, k, simdi)
                _guvenli_yaz(p, k, y)
                k = y
            else:
                DOGRULA[p].kimlik_dogrula(http, k)
            b = k.get("bitis") or ""
            if b:
                kalan = datetime.fromisoformat(b) - simdi
                if kalan < timedelta(days=UYARI_GUN):
                    uyari.append(f"token {p}: bitise {kalan.days} gun")
            v = str(k.get("veri_erisim_bitis") or "")
            if v.isdigit():  # Meta veri erisimi (data_access_expires_at, unix sn): bitince izin yeniden verilir
                kalan = datetime.fromtimestamp(int(v), timezone.utc) - simdi
                if kalan < timedelta(days=UYARI_GUN):
                    uyari.append(f"token {p}: veri erisimi bitisine {kalan.days} gun (izin ekrani yeniden)")
            log(f"{p}: {'KURU ' if kuru else ''}PASS (bitis {b or '-'})")
        except Hata as e:
            uyari.append(f"token {p}: {e}")
            log(f"{p}: FAIL {e}")
    if uyari and not kuru:
        calis.uyari_yaz(uyari, simdi.astimezone(calis.secim.TZ))
    return 1 if uyari else 0


def main(argv=None, http=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    kuru = "--kuru" in argv
    argv = [a for a in argv if a != "--kuru"]
    # komut satiri verilirse yalniz o; yoksa SOSYAL_TOKEN_PLATFORMLAR (yayin anahtarindan bagimsiz) + acik yayin platformlari (birlesim)
    ortam = set(os.environ.get("SOSYAL_TOKEN_PLATFORMLAR", "").split())
    pl = [p for p in (argv or sorted(ortam | calis.acik_platformlar())) if p in DOGRULA]
    if not pl:
        log("acik platform yok; is yok")
        return 0
    return yenile(http or Http(), pl, kuru=kuru)


if __name__ == "__main__":
    sys.exit(main())
