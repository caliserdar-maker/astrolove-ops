#!/usr/bin/env python3
"""Siparis otomasyonu SONUC BEKLEME + LINK + OLCUM + DURUM (5 Ara 2026; KARARLAR_20261205_51/54/71). Uretim yollari DEGISMEZ: bu betik
yalniz onlarin gizli Drive ciktisini okur. Musteriye / Etsy'ye hicbir sey gondermez. Loga deger basmaz (receipt ortamdan, maskeli).

Yol -> gizli Drive cikti klasoru (yollarin kendi yazdigi yer; tek kaynak YOLLAR):
  siparis_v2   gdrive:ASTROLOVE/SIPARIS/<r>/V2_<kosu>/          (yalniz TUM kapilar PASS ise AstroLoveArt_*; FAIL'de yalniz JSON)
  giris yeni   ...SIPARIS_ISIM/GPT/AstroLoveArt_<r>/ SURE.json   (kosu no; KAPI_RC=0 ise AstroLoveArt_*)
  giris eski   gdrive:ASTROLOVE/TEMP/SIPARIS_ISIM/DIJITAL/<r>/   (OZET.json gecti=true ise AstroLoveArt_*)
Bitis: (1) klasordeki kosu no (V2_<id> / SURE.json kosu) bu kosudan BUYUK ve GitHub'da completed -> sonuc; (2) yedek: hedef is
akislarinda T0'dan sonra olusan TUM kosular completed (kendi kosumuz da onlarin icinde) ve cikti yok -> 'cikti yok' (FAIL, erken);
eski yolda ayrica OZET.json + iki ardisik ayni listeleme; (3) AZAMI_DK -> 'yarim' (tara yeniden dener, en fazla 2 deneme).
PASS sarti: yolun kendi PASS'i + teslim dosyasi var + boyut siniri (baski 100 MB, dijital 20 MB; KARARLAR / kesit_olcum ile ayni ya da
daha siki: CI / WP eski yolunda dijital sinir burada ILK KEZ denetlenir).
Yazilan (gizli Drive): OFIS/SIPARIS_LINKLER.csv (etiket = receipt ya da TEST <no>, renk, olcu, teslim, sonuc, sure, ozel Drive linkleri),
OFIS/SIPARIS_HAT_OLCUM.csv (isim / mesaj / receipt YOK; merkez_not'ta opak iz), ASTROLOVE/SIPARIS/OTOMATIK_DURUM/<iz>.json.
Link: https://drive.google.com/file/d/<ID>/view (paylasim ACILMAZ; dosya gizli kalir, paylasim / gonderim Serdar'da).
Ortam: R (receipt, maskeli), IZ, YOL, ALT (yeni | eski; yalniz giris), RENK, OLCU, TESLIM, CIFT, TUR (etsy | degisken), ETIKET, T0 (epoch),
GITHUB_RUN_ID, GH_TOKEN, GITHUB_REPOSITORY, (GITHUB_API_URL), (AZAMI_DK=90), (ARALIK_SN=45).
Cikis: 0 PASS, 1 FAIL / cikti yok, 3 yarim (zaman asimi)."""
import calendar
import fnmatch
import json
import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ortak import BOYUT_SINIRI, LINK_BASLIK, OLCUM_BASLIK, csv_satir_ekle, utc  # noqa: E402

GPT_KOK = "gdrive,root_folder_id=12N9iS2i4byMbkH5c0Inmni_nIv2zyTzH:SIPARIS_ISIM/GPT"   # siparis-giris.yml 'yeni' isi Drive'a yaz adimi
LINKLER = "gdrive:OFIS/SIPARIS_LINKLER.csv"
OLCUM = "gdrive:OFIS/SIPARIS_HAT_OLCUM.csv"
DURUM = "gdrive:ASTROLOVE/SIPARIS/OTOMATIK_DURUM"
IS_AKISI = {"siparis_v2": ["siparis-yardimci.yml"], "yeni": ["siparis-giris.yml"], "eski": ["siparis-giris.yml", "siparis-dijital.yml"]}
GH_ISTEK = {"n": 0}


def gh(yol):
    GH_ISTEK["n"] += 1
    u = os.environ.get("GITHUB_API_URL", "https://api.github.com") + yol
    q = urllib.request.Request(u, headers={"Authorization": f"Bearer {os.environ.get('GH_TOKEN', '')}", "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(q, timeout=30) as y:
        return json.loads(y.read().decode())


def lsjson(uzak, *ek):
    r = subprocess.run(["rclone", "lsjson", uzak, *ek], capture_output=True, text=True)
    if r.returncode != 0:
        return []                                                  # klasor henuz yok (deger basilmaz)
    try:
        return json.loads(r.stdout or "[]")
    except ValueError:
        return []


def oku_json(uzak):
    r = subprocess.run(["rclone", "cat", uzak], capture_output=True, text=True)
    try:
        return json.loads(r.stdout) if r.returncode == 0 else None
    except ValueError:
        return None


def klasor(yol, alt, r):
    if yol == "siparis_v2":
        return f"gdrive:ASTROLOVE/SIPARIS/{r}"
    return f"{GPT_KOK}/AstroLoveArt_{r}" if alt == "yeni" else f"gdrive:ASTROLOVE/TEMP/SIPARIS_ISIM/DIJITAL/{r}"


def zaman(s):
    try:
        return float(calendar.timegm(time.strptime(str(s)[:19], "%Y-%m-%dT%H:%M:%S")))   # rclone / GitHub zamanlari UTC
    except (ValueError, TypeError):
        return 0.0


def btime(f):
    m = f.get("Metadata") or {}
    return zaman(m.get("btime")) or None


def kosu_durumu(kid):
    k = gh(f"/repos/{os.environ['GITHUB_REPOSITORY']}/actions/runs/{kid}")
    return k.get("status"), k.get("conclusion"), os.path.basename(str(k.get("path") or "")), zaman(k.get("updated_at"))


def hepsi_bitti(dosyalar, t0):
    """T0'dan sonra olusan hedef is akisi kosulari: (en az biri var mi, hepsi completed mi, giris success var mi, dijital var mi)."""
    iso = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t0 - 60))
    var, bitti, giris_ok, dij = False, True, False, False
    for f in dosyalar:
        j = gh(f"/repos/{os.environ['GITHUB_REPOSITORY']}/actions/workflows/{f}/runs?event=workflow_dispatch&created=%3E%3D{iso}&per_page=50")
        for k in j.get("workflow_runs") or []:
            if int(k.get("id") or 0) <= int(os.environ["GITHUB_RUN_ID"]):
                continue
            var = True
            bitti = bitti and k.get("status") == "completed"
            giris_ok = giris_ok or (f == "siparis-giris.yml" and k.get("conclusion") == "success")
            dij = dij or f == "siparis-dijital.yml"
    return var, bitti, giris_ok, dij


def teslim_dosyalari(liste, olcu, t0):
    out = []
    for f in liste:
        if f.get("IsDir") or not fnmatch.fnmatch(f.get("Name", ""), "AstroLoveArt_*"):
            continue
        if f["Name"].startswith("YALNIZ_KONTROL_") or zaman(f.get("ModTime")) < t0 - 5:
            continue
        out.append(f)
    return out


def bekle(e):
    yol, alt, r, t0, olcu = e["YOL"], e.get("ALT", ""), e["R"], float(e["T0"]), e["OLCU"]
    benim = int(e["GITHUB_RUN_ID"])
    azami, aralik = float(e.get("AZAMI_DK") or 90) * 60, float(e.get("ARALIK_SN") or 45)
    kok = klasor(yol, alt, r)
    akis = IS_AKISI[yol if yol == "siparis_v2" else alt]
    onceki, cikti_yok_say = None, 0
    while time.time() - t0 < azami:
        kid, dosyalar, gozlem = None, [], time.time()
        if yol == "siparis_v2":
            v2 = sorted((int(d["Name"][3:]) for d in lsjson(kok, "--dirs-only") if d.get("Name", "").startswith("V2_") and d["Name"][3:].isdigit()))
            v2 = [x for x in v2 if x > benim]
            if v2:
                kid = v2[0]
                dosyalar = lsjson(f"{kok}/V2_{kid}", "-M")
        elif alt == "yeni":
            s = oku_json(f"{kok}/SURE.json")
            if s and str(s.get("kosu", "")).isdigit() and int(s["kosu"]) > benim:
                kid = int(s["kosu"])
                dosyalar = lsjson(kok, "-M")
        else:
            dosyalar = lsjson(kok, "-M")
            oz = [f for f in dosyalar if f.get("Name") == "OZET.json" and zaman(f.get("ModTime")) >= t0 - 5]
            if oz:
                imza = sorted((f.get("Name"), f.get("Size")) for f in dosyalar)
                if imza == onceki:
                    var, bitti, _, _ = hepsi_bitti(akis, t0)
                    if bitti:
                        o = oku_json(f"{kok}/OZET.json") or {}
                        return sonuc(e, o.get("gecti") is True, teslim_dosyalari(dosyalar, olcu, t0), None, gozlem,
                                     "" if o.get("gecti") is True else "OZET gecti != true")
                onceki = imza
        if kid:
            st, conc, yolad, bit = kosu_durumu(kid)
            if yolad not in akis:
                return sonuc(e, False, [], kid, gozlem, f"cikti klasorundeki kosu beklenen is akisi degil ({yolad})")
            if st == "completed":
                if yol != "siparis_v2":
                    dosyalar = lsjson(kok, "-M")
                else:
                    dosyalar = lsjson(f"{kok}/V2_{kid}", "-M")
                return sonuc(e, conc == "success", teslim_dosyalari(dosyalar, olcu, t0), kid, gozlem,
                             "" if conc == "success" else f"uretim kosusu {conc}", bit)
        elif time.time() - t0 > 180:
            var, bitti, giris_ok, dij = hepsi_bitti(akis, t0)
            if var and bitti and (alt != "eski" or not giris_ok or dij):
                cikti_yok_say += 1
                if cikti_yok_say >= 2:                             # iki ardisik tur: yazim ile tamamlanma arasindaki yarisa pay
                    return sonuc(e, False, [], None, gozlem, "uretim kosusu bitti, Drive ciktisi yok (girdi / uretim FAIL)")
            else:
                cikti_yok_say = 0
        time.sleep(aralik)
    return sonuc(e, None, [], None, time.time(), f"zaman asimi {int(azami // 60)} dk: yarim")


def sonuc(e, gecti, dosyalar, kid, gozlem, neden, bitis=None, durum_ad=None):
    t0, teslim = float(e["T0"]), e["TESLIM"]
    asil = [f for f in dosyalar if not f["Name"].endswith("_Preview.jpg")]
    if gecti and not asil:
        gecti, neden = False, "PASS ama teslim dosyasi yok"
    buyuk = [f for f in asil if int(f.get("Size") or 0) > BOYUT_SINIRI.get(teslim, min(BOYUT_SINIRI.values()))]
    if gecti and buyuk:
        gecti, neden = False, f"{teslim} boyut siniri asildi ({len(buyuk)} dosya > {BOYUT_SINIRI[teslim] // 1_000_000} MB)"
    durum = durum_ad or ("tamam" if gecti else ("yarim" if gecti is None else "fail"))
    drive_t = min((btime(f) or zaman(f.get("ModTime")) for f in asil), default=None) if asil else None
    son = bitis or time.time()
    linkler = " ".join(f"https://drive.google.com/file/d/{f['ID']}/view" for f in asil if f.get("ID")) if gecti else ""
    sonuc_ad = "PASS" if gecti else ("YARIM" if gecti is None else ("BELIRSIZ: Serdar degisken yazsin" if durum_ad == "belirsiz" else "FAIL"))
    kosu = f"{e['GITHUB_RUN_ID']} / {kid or '?'}"
    yol_ad = e["YOL"] if e["YOL"] in ("siparis_v2", "-") else f"siparis-giris {e.get('ALT', '')}"
    tmp = Path(e.get("RUNNER_TEMP") or "/tmp") / "bekle_csv"
    ok1 = csv_satir_ekle(LINKLER, LINK_BASLIK, dict(tarih_utc=utc(), etiket=e["ETIKET"], renk=e["RENK"], olcu=e["OLCU"], teslim=teslim,
                                                     sonuc=sonuc_ad + ("" if gecti else f" ({neden})"), sure_sn=int((drive_t or son) - t0),
                                                     linkler=linkler, kosu=kosu, yol=yol_ad), tmp)
    sure = lambda s: f"{int(s // 60)}dk{int(s % 60):02d}sn"   # noqa: E731
    ok2 = csv_satir_ekle(OLCUM, OLCUM_BASLIK, dict(
        tarih=time.strftime("%Y-%m-%d", time.gmtime(t0)), tur=f"otomatik {e.get('TUR', '')}", cift=e["CIFT"], renk=e["RENK"], olcu=e["OLCU"],
        yol=yol_ad, kosu=kosu, baslat_utc=time.strftime("%H:%M:%S", time.gmtime(t0)),
        drive_dosya_utc=time.strftime("%H:%M:%S", time.gmtime(drive_t)) if drive_t else "",
        kosu_bitis_utc=time.strftime("%H:%M:%S", time.gmtime(son)), uretim_sure=sure(drive_t - t0) if drive_t else "",
        toplam_kosu_sure=sure(son - t0), sonuc=sonuc_ad + ("" if gecti else f" ({neden})"), ucretli_api="yok",
        merkez_not=f"otomatik; iz={e.get('IZ', '')}; gh_istek={GH_ISTEK['n']}; drive_zaman={'btime' if asil and btime(asil[0]) else 'gozlem'}"), tmp)
    d = tmp / "durum.json"
    d.write_text(json.dumps(dict(durum=durum, deneme=int(e.get("DENEME") or 1), zaman=utc(), zaman_epoch=time.time(), kaynak=e.get("TUR", ""),
                                 sonuc=sonuc_ad, neden=neden)), encoding="utf-8")
    ok3 = subprocess.run(["rclone", "copyto", str(d), f"{DURUM}/{e['IZ']}.json"], capture_output=True).returncode == 0 if e.get("IZ") else True
    print("SONUC", json.dumps(dict(sonuc=sonuc_ad, neden=neden, teslim_dosya=len(asil), sure_sn=int((drive_t or son) - t0),
                                   link_yazildi=ok1, olcum_yazildi=ok2, durum_yazildi=ok3, gh_istek=GH_ISTEK["n"]), ensure_ascii=False), flush=True)
    s = os.environ.get("GITHUB_STEP_SUMMARY")
    if s:
        with open(s, "a", encoding="utf-8") as f:
            f.write(f"### Siparis otomatik: {sonuc_ad}\n{e['RENK']} {e['OLCU']} {teslim}, yol {yol_ad}, sure {int((drive_t or son) - t0)} sn"
                    f"{'' if gecti else ', neden: ' + neden}. Link: gizli Drive OFIS/SIPARIS_LINKLER.csv\n")
    if not (ok1 and ok2 and ok3):
        print("::error::link / olcum / durum yazimi FAIL (Drive)")
        return 1
    return 0 if gecti else (3 if gecti is None else 1)


def belirsiz(e):
    """Girdi belirsiz / kural disi: URETILMEDI. Link dosyasina 'BELIRSIZ: Serdar degisken yazsin' + sebep (alan adlari, deger yok), olcum,
    durum=belirsiz (tara bu siparisi bir daha tetiklemez; Serdar degiskenle kaynak=degisken kosusu baslatir)."""
    k = {}
    try:
        k = json.loads(Path(e.get("KARAR", "")).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        pass
    neden = "; ".join(str(x) for x in (k.get("sebep") or ["sebep okunamadi"]))[:400]
    e = dict(e, T0=e.get("T0") or e.get("T_BAS") or str(time.time()), YOL=e.get("YOL") or "-", RENK=e.get("RENK") or "-",
             OLCU=e.get("OLCU") or "-", TESLIM=e.get("TESLIM") or "-", CIFT=e.get("CIFT") or "-")
    sonuc(e, False, [], None, time.time(), neden, durum_ad="belirsiz")
    return 1


if __name__ == "__main__":
    if sys.argv[1:] == ["belirsiz"]:
        sys.exit(belirsiz(dict(os.environ)))
    for k in ("R", "YOL", "RENK", "OLCU", "TESLIM", "CIFT", "ETIKET", "T0", "GITHUB_RUN_ID"):
        if not os.environ.get(k):
            print(f"::error::{k} bos")
            sys.exit(2)
    if os.environ["YOL"] != "siparis_v2" and os.environ.get("ALT") not in ("yeni", "eski"):
        print("::error::ALT yeni | eski")
        sys.exit(2)
    sys.exit(bekle(dict(os.environ)))
