#!/usr/bin/env python3
"""Etsy kilidi - gercek sira (Serdar onayi 28 Eyl 2026). GitHub 'concurrency: etsy-token' yerine.

Kilit kumesi: .github/workflows/*.yml icinde 'kilit_bekle.py' ya da eski 'group: etsy-token' gecen TUM
workflow'lar (depodan her kosuda yeniden cikarilir; eski concurrency'li suren kosular da kumede gorulur).
GitHub API (GET /repos/{repo}/actions/runs?status=<durum>, durum basina ayri sorgu, sayfalanarak; 4 Ara 2026 O3 E: eski tek
per_page=100 cagrisi depodaki son 100 kosuyu goruyordu, ondan eski aktif kilit gorunmuyordu) ile kumedeki AKTIF kosular okunur
(requested / pending / waiting / queued / in_progress, yasam sirasiyla). Istek butcesi (GITHUB_TOKEN 1000/saat/depo; inceleme O3 tur 1
YUKSEK 1): tam okuma (5 durum) yalniz karar aninda; bekleme turunda yalniz ondeki kosunun KENDISI okunur (GET runs/{id}, tur basina 1
istek, eski tek cagri kadar). Ondeki kosular bitince kilit, ARDISIK IKI tam okuma da onde kosu gostermezse alinir (bir okumada durum
gecisiyle kacan kosu ikincide gorulur). Istek sayisi kosu sonunda loglanir.
Bu kosudan ONCE olusturulmus aktif kosu varsa
20 sn arayla beklenir; log: sira, ondekiler, gecen sure. Zaman asimi 120 dk -> temiz FAIL (cikis 1).
Hicbir kosu iptal edilmez.
  --mod bekle (varsayilan): onde aktif kosu kalmayinca cikis 0.
  --mod atla (zamanlanmis router): kumede BASKA aktif kosu varsa beklemeden atla=true (cikis 0), yoksa atla=false.
  --grup <ad>: ayri sira kumesi (26 Eki, Serdar onayi; siparis-onay-yaz 'onay-defteri'). Kume = '--grup <ad>' ile
    kilit_bekle.py cagiran workflow'lar; varsayilan 'etsy' (--grup'suz cagri + eski etsy-token). Gruplar birbirini beklemez.
Cikti: GITHUB_OUTPUT'a atla=true|false. Sir kullanmaz/basmaz (GH_TOKEN yalniz baslikta).
Ortam: GH_TOKEN, GITHUB_REPOSITORY, GITHUB_RUN_ID, (GITHUB_API_URL).
"""
import argparse
import glob
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

AKTIF = {"queued", "in_progress", "waiting", "requested", "pending"}
AKTIF_SIRA = ("requested", "pending", "waiting", "queued", "in_progress")   # yasam sirasi: ilerleyen kosu turda en az bir sorguda gorulur
HIZLI = ("queued", "in_progress")                                         # dijital_arastirma yol_ver_gh (kilidi bekleyen kosu in_progress)
SAYFA = 100
AZAMI_SAYFA = 10
ISTEK = {"n": 0}                                                          # bu surecteki GitHub API istek sayisi (rapor)
ARALIK = 20
ZAMAN_ASIMI_DK = 120
HATA_SINIRI = 6


def log(m):
    print(m, flush=True)


# yorum satirlari ve adi benzeyen dosyalar (test_kilit_bekle.py) sayilmaz: hat-o3-test Etsy'ye dokunmadigi halde sirayi tutuyordu (23 Ara 2026)
GRUP_RX = re.compile(r"^(?![ \t]*#).*?(?<![\w-])kilit_bekle\.py([^\n]*)", re.M)


def gruplar(t):
    """Bir workflow metnindeki kilit gruplari ('--grup X' yoksa 'etsy'; eski 'group: etsy-token' -> 'etsy')."""
    g = set()
    for kuyruk in GRUP_RX.findall(t):
        m = re.search(r"--grup[ =]([A-Za-z0-9_-]+)", kuyruk)
        g.add(m.group(1) if m else "etsy")
    if "group: etsy-token" in t:
        g.add("etsy")
    return g


def kilit_kumesi(kok=".", grup="etsy"):
    kume = set()
    for f in glob.glob(os.path.join(kok, ".github/workflows/*.yml")) + glob.glob(os.path.join(kok, ".github/workflows/*.yaml")):
        if grup in gruplar(Path(f).read_text(encoding="utf-8", errors="replace")):
            kume.add(".github/workflows/" + os.path.basename(f))
    return kume


def _sayfa(durum, sayfa):
    repo = os.environ["GITHUB_REPOSITORY"]
    url = (f"{os.environ.get('GITHUB_API_URL', 'https://api.github.com')}/repos/{repo}/actions/runs"
           f"?status={durum}&per_page={SAYFA}&page={sayfa}")
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {os.environ['GH_TOKEN']}",
                                               "Accept": "application/vnd.github+json",
                                               "X-GitHub-Api-Version": "2022-11-28"})
    ISTEK["n"] += 1
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r).get("workflow_runs") or []


def api_kosu(kid):
    """Tek kosu (GET runs/{id}); bekleme turunda ondeki kosunun durumu (1 istek)."""
    repo = os.environ["GITHUB_REPOSITORY"]
    url = f"{os.environ.get('GITHUB_API_URL', 'https://api.github.com')}/repos/{repo}/actions/runs/{int(kid)}"
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {os.environ['GH_TOKEN']}",
                                               "Accept": "application/vnd.github+json",
                                               "X-GitHub-Api-Version": "2022-11-28"})
    ISTEK["n"] += 1
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def _durum_oku(durum):
    """Bir durumun TUM kosulari (sayfalanarak). (kosular, sayfa sayisi)."""
    tum = []
    for s in range(1, AZAMI_SAYFA + 1):
        p = _sayfa(durum, s)
        tum += p
        if len(p) < SAYFA:
            return tum, s
    raise ValueError(f"{durum}: {AZAMI_SAYFA * SAYFA} kosudan fazla (sayfa siniri)")


def api_kosular(durumlar=AKTIF_SIRA):
    """Aktif kosular: durum basina ayri sorgu (status=...), sayfalanarak; 100 siniri yok (4 Ara O3 E). Cok sayfali durum ikinci kez
    okunur ve kimlik kumesi ayni olmali (sayfalama sirasinda biten kosu sayfa kaydirip eski bir kaydi atlatabilir); degilse ValueError
    (API hatasi gibi: 20 sn sonra yeniden okunur)."""
    gor = {}
    for d in durumlar:
        k, n = _durum_oku(d)
        if n > 1:
            k2, _ = _durum_oku(d)
            if {x.get("id") for x in k} != {x.get("id") for x in k2}:
                raise ValueError(f"{d}: sayfalama sirasinda liste degisti")
        for x in k:
            gor[x.get("id")] = x
    return list(gor.values())


def ondekiler(kosular, kume, benim_id, benim_olusturma=None):
    """(benim kaydim, bu kosudan once olusturulmus aktif kume kosulari, tum diger aktif kume kosulari)."""
    ben = next((k for k in kosular if int(k.get("id")) == int(benim_id)), None)
    olus = benim_olusturma or (ben or {}).get("created_at") or "9999"
    aktif = [k for k in kosular if k.get("path") in kume and k.get("status") in AKTIF and int(k.get("id")) != int(benim_id)]
    anahtar = lambda k: (k.get("created_at") or "", int(k.get("id")))   # noqa: E731
    once = sorted([k for k in aktif if anahtar(k) < (olus, int(benim_id))], key=anahtar)
    return ben, once, sorted(aktif, key=anahtar)


def ozet(k):
    return f"{os.path.basename(k.get('path') or '?')}#{k.get('id')} {k.get('status')} {k.get('created_at')}"


def cikti(atla):
    p = os.environ.get("GITHUB_OUTPUT")
    if p:
        with open(p, "a", encoding="utf-8") as fh:
            fh.write(f"atla={'true' if atla else 'false'}\n")


def calis(mod="bekle", kok=".", getir=None, uyku=time.sleep, saat=time.monotonic,
          aralik=ARALIK, zaman_asimi_dk=ZAMAN_ASIMI_DK, grup="etsy", tek=None):
    """getir: tam okuma (varsayilan api_kosular, 5 durum). tek: bekleme turunda ondeki tek kosuyu okur (varsayilan api_kosu); yalniz
    getir verilmezse varsayilan kullanilir (enjekte getir'li eski testler her turda tam okuma ile kosar)."""
    if getir is None:
        getir, tek = api_kosular, (tek or api_kosu)
    kume = kilit_kumesi(kok, grup)
    benim = os.environ["GITHUB_RUN_ID"]
    log(f"kilit kumesi ({grup}): {len(kume)} workflow | bu kosu {os.environ.get('GITHUB_WORKFLOW', '?')}#{benim} | mod {mod}")
    t0, hata, benim_olus, n0 = saat(), 0, None, ISTEK["n"]
    bekle_id, bos_okuma = [], 0                                            # son tam okumadaki ondeki kosular; ardisik bos tam okuma
    while True:
        try:
            if tek is not None and mod != "atla" and bekle_id:            # bekleme turu: yalniz ondeki kosunun kendisi (1 istek)
                try:
                    k1 = tek(bekle_id[0])
                except urllib.error.HTTPError as e:                        # silinmis kosu (kosu_sil) -> 404: bitmis sayilir
                    if e.code != 404:
                        raise
                    k1 = None
                if (k1 or {}).get("status") in AKTIF:
                    gecen = saat() - t0
                    log(f"BEKLIYOR: ondeki {ozet(k1)} | kalan ondeki {len(bekle_id)} | gecen {gecen / 60:.1f} dk")
                    if gecen >= zaman_asimi_dk * 60:
                        log(f"FAIL: {zaman_asimi_dk} dk zaman asimi; kilit alinamadi, is yapilmadi. | GitHub API istek {ISTEK['n'] - n0}")
                        return 1
                    hata = 0
                    uyku(aralik)
                    continue
                bekle_id.pop(0)                                            # bitti: siradakine (bekleme yok) ya da tam okumaya
                hata = 0
                continue
            kosular = getir()                                              # karar TAM okumayla
            hata = 0
        except (urllib.error.URLError, OSError, ValueError) as e:
            hata += 1
            log(f"GitHub API hatasi ({hata}/{HATA_SINIRI}): {str(e)[:120]}")
            if hata >= HATA_SINIRI:
                log(f"FAIL: kilit durumu okunamadi; kilitsiz devam EDILMEZ. | GitHub API istek {ISTEK['n'] - n0}")
                return 1
            uyku(aralik)
            continue
        ben, once, tum = ondekiler(kosular, kume, benim, benim_olus)
        if ben and not benim_olus:
            benim_olus = ben.get("created_at")
        gecen = saat() - t0
        if mod == "atla":
            if tum:
                log(f"ATLA: kilit kumesinde baska aktif kosu var ({len(tum)}): " + "; ".join(ozet(k) for k in tum[:5])
                    + f" | GitHub API istek {ISTEK['n'] - n0}")
                cikti(True)
            else:
                log(f"kilit bos: normal calisma | GitHub API istek {ISTEK['n'] - n0}")
                cikti(False)
            return 0
        if not once:
            bos_okuma += 1
            if tek is not None and bos_okuma < 2:                          # ikinci tam okuma ile teyit (durum gecisi penceresi)
                continue
            log(f"KILIT ALINDI: onde aktif kosu yok | bekleme {gecen:.0f} sn | GitHub API istek {ISTEK['n'] - n0}")
            cikti(False)
            return 0
        bos_okuma = 0
        bekle_id = [k.get("id") for k in once] if benim_olus else []        # kendi kosum gorulmediyse (olus 9999) liste dondurulmaz: tam okuma (inceleme tur 2 ORTA 1)
        log(f"BEKLIYOR: sira {len(once) + 1} | ondekiler: " + "; ".join(ozet(k) for k in once[:5])
            + f" | gecen {gecen / 60:.1f} dk")
        if gecen >= zaman_asimi_dk * 60:
            log(f"FAIL: {zaman_asimi_dk} dk zaman asimi; kilit alinamadi, is yapilmadi. | GitHub API istek {ISTEK['n'] - n0}")
            return 1
        uyku(aralik)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--mod", choices=["bekle", "atla"], default="bekle")
    ap.add_argument("--zaman-asimi-dk", type=int, default=ZAMAN_ASIMI_DK)
    ap.add_argument("--kok", default=".", help="kilit kumesinin okunacagi depo koku (.github/workflows)")
    ap.add_argument("--grup", default="etsy", help="sira kumesi (varsayilan etsy; ornek onay-defteri)")
    a = ap.parse_args()
    if not os.environ.get("GH_TOKEN"):
        log("FAIL: GH_TOKEN yok (workflow permissions: actions: read + env GH_TOKEN gerekli).")
        sys.exit(1)
    sys.exit(calis(a.mod, kok=a.kok, zaman_asimi_dk=a.zaman_asimi_dk, grup=a.grup))


if __name__ == "__main__":
    main()
