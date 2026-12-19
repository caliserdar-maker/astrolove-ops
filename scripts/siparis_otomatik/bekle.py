#!/usr/bin/env python3
"""Siparis otomasyonu SONUC BEKLEME + LINK + OLCUM + DURUM (5 Ara 2026; KARARLAR_20261205_51/54/71). Uretim yollari DEGISMEZ: bu betik
yalniz onlarin gizli Drive ciktisini okur. Musteriye / Etsy'ye hicbir sey gondermez. Loga deger basmaz (receipt ortamdan, maskeli).

Yol -> gizli Drive cikti klasoru (yollarin kendi yazdigi yer; tek kaynak YOLLAR):
  siparis_v2   gdrive:ASTROLOVE/SIPARIS/<r>/V2_<kosu>/          (ENGEL kapisi yoksa AstroLoveArt_*; UYARI'da + UYARI.txt; ENGEL'de yalniz JSON)
  giris yeni   ...SIPARIS_ISIM/GPT/AstroLoveArt_<r>/ SURE.json   (kosu no; KAPI_RC=0 ise AstroLoveArt_*)
  giris eski   gdrive:ASTROLOVE/TEMP/SIPARIS_ISIM/DIJITAL/<r>/   (OZET.json gecti=true ise AstroLoveArt_*)
Bitis: (1) siparis_v2 / yeni yol: klasordeki kosu no (V2_<id> / SURE.json kosu) bu kosudan BUYUK ve GitHub'da completed -> sonuc;
eski yol: OZET.json (T0 sonrasi) + iki ardisik ayni listeleme (Drive yuklemesi nesne basina atomik) -> OZET gecti. (2) yedek: hedef is
akislarinda T0'dan sonra olusan TUM kosular completed ve cikti yok -> 'cikti yok' (FAIL, erken). (3) AZAMI_DK (190 > en uzun uretim isi
180 dk) -> 'zaman_asimi' (son durum: otomatik yeniden deneme YOK; uretim hala suruyor olabilir, cift uretim riski). GitHub API hatasi
turu atlatir, kosuyu dusurmez.
PASS sarti: yolun kendi PASS'i + teslim dosyasi AstroLoveArt_*_<OLCU>.jpg var + boyut siniri (baski 100 MB, dijital 20 MB; KARARLAR /
kesit_olcum ile ayni ya da daha siki: CI / WP eski yolunda dijital sinir burada ILK KEZ denetlenir).
Durum yazimi oku-sonra-yaz: baska kosunun 'uretimde' sahipligi ezilmez, deneme sayaci azalmaz.
Yazilan (gizli Drive): OFIS/SIPARIS_LINKLER.csv (etiket = receipt ya da TEST <no>, renk, olcu, teslim, sonuc, sure, ozel Drive linkleri),
OFIS/SIPARIS_HAT_OLCUM.csv (isim / mesaj / receipt YOK; merkez_not'ta opak iz), ASTROLOVE/SIPARIS/OTOMATIK_DURUM/<iz>.json.
Link: https://drive.google.com/file/d/<ID>/view (paylasim ACILMAZ; dosya gizli kalir, paylasim / gonderim Serdar'da).
Ortam: R (receipt, maskeli), IZ, YOL, ALT (yeni | eski; yalniz giris), RENK, OLCU, TESLIM, CIFT, TUR (etsy | degisken), ETIKET, T0 (epoch),
GITHUB_RUN_ID, GH_TOKEN, GITHUB_REPOSITORY, (GITHUB_API_URL), (AZAMI_DK=190), (ARALIK_SN=45).
Cikis: 0 PASS, 1 FAIL / cikti yok / belirsiz, 3 zaman asimi.
KANVAS (19 Ara 2026 KV; ortam URUN=kanvas): poster yolu PASS (ya da UYARI) verince poster teslim dosyasi indirilir, kanvas.py ile Printify kanvas
dosyasina cevrilir (K1-K6 kapilari; KANVAS_PY = /tmp/vk/bin/python, numpy + Pillow + scipy) ve gizli Drive ASTROLOVE/SIPARIS/<r>/KANVAS_<kosu>/
klasorune AstroLoveArt_*_Canvas_<OLCU>.jpg + KANVAS_KAPI.json yuklenir. Link satirinda YALNIZ kanvas dosyasi (poster dosyasi kanvas siparisinde
teslim degildir), teslim sutunu "kanvas", yol sutununa saglayici notu. Kanvas kapisi FAIL -> sonuc FAIL, link YOK (poster linki de verilmez)."""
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
from ortak import BOYUT_SINIRI, KANVAS_OLCULER, KANVAS_SAGLAYICI, LINK_BASLIK, OLCUM_BASLIK, csv_satir_ekle, utc  # noqa: E402

GPT_KOK = "gdrive,root_folder_id=12N9iS2i4byMbkH5c0Inmni_nIv2zyTzH:SIPARIS_ISIM/GPT"   # siparis-giris.yml 'yeni' isi Drive'a yaz adimi
LINKLER = "gdrive:OFIS/SIPARIS_LINKLER.csv"
OLCUM = "gdrive:OFIS/SIPARIS_HAT_OLCUM.csv"
DURUM = "gdrive:ASTROLOVE/SIPARIS/OTOMATIK_DURUM"
IS_AKISI = {"siparis_v2": ["siparis-yardimci.yml"], "yeni": ["siparis-giris.yml"], "eski": ["siparis-giris.yml", "siparis-dijital.yml"]}
GH_ISTEK = {"n": 0, "hata": 0}
AZAMI_DK = 190     # siparis-dijital en uzun is 180 dk (wp): bekleme her uretim isinden uzun (inceleme YUKSEK 2: bekleme biterken uretim surmesin)


def gh(yol):
    """GitHub API GET. Hata (HTTP / ag / zaman asimi / bozuk yanit) -> None; cagiran turu atlar (inceleme ORTA 5: traceback ile durum
    yazilmadan dusme YOK). Ardisik hata sayisi GH_ISTEK['hata']."""
    GH_ISTEK["n"] += 1
    u = os.environ.get("GITHUB_API_URL", "https://api.github.com") + yol
    q = urllib.request.Request(u, headers={"Authorization": f"Bearer {os.environ.get('GH_TOKEN', '')}", "Accept": "application/vnd.github+json"})
    try:
        with urllib.request.urlopen(q, timeout=30) as y:
            j = json.loads(y.read().decode())
        GH_ISTEK["hata"] = 0
        return j
    except Exception:   # noqa: BLE001
        GH_ISTEK["hata"] = GH_ISTEK.get("hata", 0) + 1
        return None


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
    if not isinstance(k, dict):
        return None, None, None, None                              # API hatasi: bu tur karar yok
    return k.get("status"), k.get("conclusion"), os.path.basename(str(k.get("path") or "")), zaman(k.get("updated_at"))


def hepsi_bitti(dosyalar, t0):
    """T0'dan sonra olusan hedef is akisi kosulari: (en az biri var mi, hepsi completed mi, giris success var mi, dijital var mi)."""
    iso = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(t0 - 60))
    var, bitti, giris_ok, dij = False, True, False, False
    for f in dosyalar:
        j = gh(f"/repos/{os.environ['GITHUB_REPOSITORY']}/actions/workflows/{f}/runs?event=workflow_dispatch&created=%3E%3D{iso}&per_page=50")
        if not isinstance(j, dict):
            return False, False, False, False                      # API hatasi: "bitti" sayilmaz (temkinli: beklemeye devam)
        for k in j.get("workflow_runs") or []:
            if int(k.get("id") or 0) <= int(os.environ["GITHUB_RUN_ID"]):
                continue
            var = True
            bitti = bitti and k.get("status") == "completed"
            giris_ok = giris_ok or (f == "siparis-giris.yml" and k.get("conclusion") == "success")
            dij = dij or f == "siparis-dijital.yml"
    return var, bitti, giris_ok, dij


def teslim_dosyalari(liste, olcu, t0):
    """Musteri teslim dosyasi: AstroLoveArt_*_<OLCU>.jpg (uc yolun ortak adi: siparis_v2 kesit_olcum T11, db_pw_uret.py:129, surucu.py tek
    JPG). Ana kopya (7200x10800 q100, adsiz olcu) ve _2000 / _Preview teslim DEGIL (inceleme YUKSEK 1: boyut kapisi ana kopyaya takiliyordu)."""
    out = []
    for f in liste:
        if f.get("IsDir") or not fnmatch.fnmatch(f.get("Name", ""), f"AstroLoveArt_*_{olcu}.jpg"):
            continue
        if f["Name"].startswith("YALNIZ_KONTROL_") or zaman(f.get("ModTime")) < t0 - 5:
            continue
        out.append(f)
    return out


def eski_teslim_tamam(o, dosyalar, olcu, t0):
    """Eski yol (siparis-dijital TEK JPG): OZET.json'daki dosya adi (tek_jpg.dosya) ve boyutu (tek_jpg.g.mb = bayt / 1e6, 2 hane) Drive'daki
    dosyayla eslesmeli; ad AstroLoveArt_*_<OLCU>.jpg olmali. siparis-dijital md5 / sha YAZMAZ (eslestirme ad + boyut; md5 icin siparis-dijital
    degisikligi gerekir). -> (tamam_mi, bekleme sebebi)."""
    t = o.get("tek_jpg") or {}
    ad, mb = str(t.get("dosya") or ""), (t.get("g") or {}).get("mb")
    if not ad or not fnmatch.fnmatch(ad, f"AstroLoveArt_*_{olcu}.jpg") or not isinstance(mb, (int, float)):
        return False, "OZET'te teslim dosyasi adi / boyutu yok"
    f = next((x for x in dosyalar if x.get("Name") == ad and not x.get("IsDir") and zaman(x.get("ModTime")) >= t0 - 5), None)
    if not f:
        return False, "teslim dosyasi Drive'da yok"
    if abs(int(f.get("Size") or 0) / 1e6 - float(mb)) > 0.006:
        return False, "teslim dosyasi boyutu OZET ile eslesmiyor"
    return True, ""


def bekle(e):
    yol, alt, r, t0, olcu = e["YOL"], e.get("ALT", ""), e["R"], float(e["T0"]), e["OLCU"]
    benim = int(e["GITHUB_RUN_ID"])
    azami, aralik = float(e.get("AZAMI_DK") or AZAMI_DK) * 60, float(e.get("ARALIK_SN") or 45)
    kok = klasor(yol, alt, r)
    akis = IS_AKISI[yol if yol == "siparis_v2" else alt]
    onceki, cikti_yok_say, eski_bekliyor = None, 0, ""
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
                o = oku_json(f"{kok}/OZET.json")                   # (inceleme YUKSEK 3: ilgisiz kosularin bitmesi BEKLENMEZ)
                if isinstance(o, dict) and o.get("gecti") is True and not eski_bekliyor:
                    eski_bekliyor = "teslim dosyasi bekleniyor"       # 5. tur (KARARLAR_81 madde 3): OZET PASS ILK goruldugu anda (kararlilik beklenmez)
                if isinstance(o, dict) and imza == onceki:
                    if o.get("gecti") is not True:
                        return sonuc(e, False, [], None, gozlem, "OZET gecti != true")
                    ok_, bek_ = eski_teslim_tamam(o, dosyalar, olcu, t0)   # 3. tur YUKSEK 1: OZET JPG'den once duser
                    if ok_:
                        return sonuc(e, True, teslim_dosyalari(dosyalar, olcu, t0), None, gozlem, "")
                    eski_bekliyor = bek_
                onceki = imza
        if kid:
            st, conc, yolad, bit = kosu_durumu(kid)
            if st is None:
                time.sleep(aralik)
                continue
            if yolad not in akis:
                return sonuc(e, False, [], kid, gozlem, f"cikti klasorundeki kosu beklenen is akisi degil ({yolad})")
            if st == "completed":
                if yol != "siparis_v2":
                    dosyalar = lsjson(kok, "-M")
                else:
                    dosyalar = lsjson(f"{kok}/V2_{kid}", "-M")
                return sonuc(e, conc == "success", teslim_dosyalari(dosyalar, olcu, t0), kid, gozlem,
                             "" if conc == "success" else f"uretim kosusu {conc}", bit,
                             uyari=any(f.get("Name") == "UYARI.txt" and not f.get("IsDir") and zaman(f.get("ModTime")) >= t0 - 5 for f in dosyalar))   # yalniz bu kosunun (giris AstroLoveArt_<r> klasoru kosular arasi ortak)
        elif time.time() - t0 > 180:
            var, bitti, giris_ok, dij = hepsi_bitti(akis, t0)
            if var and bitti and (alt != "eski" or not giris_ok or dij):
                cikti_yok_say += 1
                if cikti_yok_say >= 2:                             # iki ardisik tur: yazim ile tamamlanma arasindaki yarisa pay
                    if alt == "eski":                              # 5. tur (KARARLAR_81 m3): karar aninda TAZE okuma (OZET bu turda dusmus olabilir)
                        dz = lsjson(kok, "-M")
                        if any(f.get("Name") == "OZET.json" and zaman(f.get("ModTime")) >= t0 - 5 for f in dz):
                            o = oku_json(f"{kok}/OZET.json")
                            if not isinstance(o, dict):
                                eski_bekliyor = eski_bekliyor or "OZET okunamadi"
                            elif o.get("gecti") is not True:
                                return sonuc(e, False, [], None, gozlem, "OZET gecti != true")
                            else:
                                ok_, bek_ = eski_teslim_tamam(o, dz, olcu, t0)
                                if ok_:
                                    return sonuc(e, True, teslim_dosyalari(dz, olcu, t0), None, gozlem, "")
                                eski_bekliyor = bek_
                    if eski_bekliyor:                              # OZET PASS goruldu + teslim eksik / gec: FAIL DEGIL, PASS DEGIL: kontrol et
                        return sonuc(e, None, [], None, gozlem,
                                     f"OZET PASS, uretim kosulari bitti, teslim dosyasi tamamlanmadi ({eski_bekliyor})", durum_ad="kontrol_et")
                    return sonuc(e, False, [], None, gozlem, "uretim kosusu bitti, Drive ciktisi yok (girdi / uretim FAIL)")
            else:
                cikti_yok_say = 0
        time.sleep(aralik)
    if eski_bekliyor:                                          # OZET PASS dedi, teslim dosyasi gorunmedi / eslesmedi: FAIL DEGIL, kontrol
        return sonuc(e, None, [], None, time.time(), f"OZET PASS, teslim dosyasi {int(azami // 60)} dk icinde tamamlanmadi ({eski_bekliyor})",
                     durum_ad="kontrol_et")
    return sonuc(e, None, [], None, time.time(), f"zaman asimi {int(azami // 60)} dk (uretim kosusu bitmedi; otomatik yeniden deneme YOK, Merkez)",
                 durum_ad="zaman_asimi")


def kanvas_uret(e, asil, kid):
    """Poster teslim dosyasi (tek) -> kanvas dosyasi (kanvas.py, K1-K6). -> (gecti, [kanvas dosya kaydi], neden). Deger basmaz."""
    olcu = e["OLCU"]
    if olcu not in KANVAS_OLCULER:
        return False, [], "kanvas boyu kapali"
    if len(asil) != 1:
        return False, [], f"kanvas: poster teslim dosyasi tek degil ({len(asil)})"
    f = asil[0]
    kok = klasor(e["YOL"], e.get("ALT", ""), e["R"])
    kaynak = f"{kok}/V2_{kid}/{f['Name']}" if e["YOL"] == "siparis_v2" else f"{kok}/{f['Name']}"
    tmp = Path(e.get("RUNNER_TEMP") or "/tmp") / "kanvas"
    tmp.mkdir(parents=True, exist_ok=True)
    poster = tmp / "poster.jpg"
    ad = f["Name"][: -len(f"_{olcu}.jpg")] + f"_Canvas_{olcu}.jpg"
    cikti, kapi = tmp / ad, tmp / "KANVAS_KAPI.json"
    if subprocess.run(["rclone", "copyto", kaynak, str(poster)], capture_output=True).returncode != 0 or not poster.is_file():
        return False, [], "kanvas: poster dosyasi indirilemedi"
    py = e.get("KANVAS_PY") or "/tmp/vk/bin/python"
    try:
        r = subprocess.run([py, str(Path(__file__).resolve().parent / "kanvas.py"), str(poster), olcu, str(cikti), str(kapi)], capture_output=True, text=True)
    except OSError:                                                 # inceleme B5: kanvas ortami yok -> FAIL satiri yazilir (traceback ile dusmez)
        poster.unlink(missing_ok=True)
        return False, [], "kanvas ortami yok"
    print((r.stdout or "").strip()[-400:], flush=True)              # yalniz KANVAS satiri (kapi True / False; deger yok)
    if r.returncode not in (0, 1):                                  # cokme: nedeni loga (kanvas.py stderr'i kisisel veri basmaz; inceleme B10)
        print((r.stderr or "").strip()[-400:], flush=True)
    try:
        kk = json.loads(kapi.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        kk = {}
    hedef = f"gdrive:ASTROLOVE/SIPARIS/{e['R']}/KANVAS_{e['GITHUB_RUN_ID']}"
    if kapi.is_file():
        subprocess.run(["rclone", "copyto", str(kapi), f"{hedef}/KANVAS_KAPI.json"], capture_output=True)
    if r.returncode != 0 or kk.get("PASS") is not True or not cikti.is_file():
        dusen = [k for k, v in (kk.get("kapi") or {}).items() if not v.get("gecti")]
        return False, [], "kanvas kapisi FAIL (" + (", ".join(dusen) or kk.get("sebep") or f"cikis {r.returncode}") + ")"
    if subprocess.run(["rclone", "copyto", str(cikti), f"{hedef}/{ad}"], capture_output=True).returncode != 0:
        return False, [], "kanvas dosyasi Drive'a yuklenemedi"
    yuk = [x for x in lsjson(hedef, "-M") if x.get("Name") == ad and not x.get("IsDir")]
    if len(yuk) != 1 or int(yuk[0].get("Size") or 0) != cikti.stat().st_size:
        return False, [], "kanvas dosyasi Drive'da dogrulanamadi (ad / boyut)"
    for p in (poster, cikti):
        p.unlink(missing_ok=True)
    return True, yuk, ""


def sonuc(e, gecti, dosyalar, kid, gozlem, neden, bitis=None, durum_ad=None, uyari=False):
    t0, teslim = float(e["T0"]), e["TESLIM"]
    asil = [f for f in dosyalar if not f["Name"].endswith("_Preview.jpg")]
    if gecti and not asil:
        gecti, neden = False, "PASS ama teslim dosyasi yok"
    kanvas = e["URUN"] == "kanvas"                                 # inceleme B6: URUN zorunlu (main denetler), varsayilan poster YOK
    if kanvas and gecti:
        gecti, asil, neden = kanvas_uret(e, asil, kid)
    elif kanvas:
        asil = []                                              # poster FAIL: kanvas uretilmez, poster linki verilmez
    buyuk = [f for f in asil if int(f.get("Size") or 0) > BOYUT_SINIRI.get(teslim, min(BOYUT_SINIRI.values()))]
    if gecti and buyuk:
        gecti, neden = False, f"{teslim} boyut siniri asildi ({len(buyuk)} dosya > {BOYUT_SINIRI[teslim] // 1_000_000} MB)"
    durum = durum_ad or ("tamam" if gecti else "fail")
    drive_t = min((btime(f) or zaman(f.get("ModTime")) for f in asil), default=None) if asil else None
    son = bitis or time.time()
    linkler = " ".join(f"https://drive.google.com/file/d/{f['ID']}/view" for f in asil if f.get("ID")) if gecti else ""
    sonuc_ad = {"belirsiz": "BELIRSIZ: Serdar degisken yazsin", "zaman_asimi": "ZAMAN ASIMI / KONTROL ET",
                "kontrol_et": "BEKLIYOR / KONTROL ET"}.get(durum_ad or "", ("UYARI" if uyari else "PASS") if gecti else "FAIL")
    # 6 Ara (KARARLAR_20261206_93): UYARI = uretim kosusu yesil, dosya + linkler yazildi, klasorde UYARI.txt (kucuk gorsel bulgu; Serdar bakar)
    kosu = f"{e['GITHUB_RUN_ID']} / {kid or '?'}"
    yol_ad = e["YOL"] if e["YOL"] in ("siparis_v2", "-") else f"siparis-giris {e.get('ALT', '')}"
    if kanvas:
        yol_ad += f" + kanvas ({KANVAS_SAGLAYICI})"
        teslim = "kanvas"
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
    ok3 = durum_yaz(e, durum, sonuc_ad, neden, tmp) if e.get("IZ") else True
    if e.get("FORM_ANAHTAR"):                                  # 4. tur madde 3: siparis no'suz form; PASS kalici (yeniden uretim yalniz yeniden_uret ile)
        ok3 = durum_yaz(e, durum, sonuc_ad, neden, tmp, ad=f"FORM_{e['FORM_ANAHTAR']}") and ok3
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


def durum_yaz(e, durum, sonuc_ad, neden, tmp, ad=None):
    """Oku-sonra-yaz (inceleme YUKSEK 2 / ORTA 6): Drive'daki durum baska bir kosunun 'uretimde' sahipligindeyse EZILMEZ; deneme = max(bu kosu,
    Drive'daki); Drive durumu var ama okunamazsa deneme = AZAMI (2; tara yeniden denemez). -> True yazildi / atlandi, False hata."""
    u = f"{DURUM}/{ad or e['IZ']}.json"
    deneme, onceki = int(e.get("DENEME") or 1), None
    r = subprocess.run(["rclone", "cat", u], capture_output=True, text=True)
    if r.returncode == 0:
        try:
            onceki = json.loads(r.stdout)
        except ValueError:
            onceki = {"deneme": 2}
    else:
        var = __import__("ortak").uzak_var(u)
        if var is None or var:
            onceki = {"deneme": 2}
    if isinstance(onceki, dict):
        if onceki.get("durum") == "uretimde" and str(onceki.get("kosu", "")) not in ("", str(e["GITHUB_RUN_ID"])):
            print("DURUM baska kosunun sahipliginde: ezilmedi (link / olcum satiri yazildi)")
            return True
        deneme = max(deneme, int(onceki.get("deneme") or 0))
    tmp.mkdir(parents=True, exist_ok=True)
    d = tmp / "durum.json"
    d.write_text(json.dumps(dict(durum=durum, deneme=deneme, kosu=str(e["GITHUB_RUN_ID"]), zaman=utc(), zaman_epoch=time.time(),
                                 kaynak=e.get("TUR", ""), sonuc=sonuc_ad, neden=neden)), encoding="utf-8")
    return subprocess.run(["rclone", "copyto", str(d), u], capture_output=True).returncode == 0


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
    for k in ("R", "YOL", "RENK", "OLCU", "TESLIM", "CIFT", "ETIKET", "T0", "GITHUB_RUN_ID", "URUN"):
        if not os.environ.get(k):
            print(f"::error::{k} bos")
            sys.exit(2)
    if os.environ["URUN"] not in ("poster", "kanvas"):
        print("::error::URUN poster | kanvas")
        sys.exit(2)
    if os.environ["YOL"] != "siparis_v2" and os.environ.get("ALT") not in ("yeni", "eski"):
        print("::error::ALT yeni | eski")
        sys.exit(2)
    sys.exit(bekle(dict(os.environ)))
