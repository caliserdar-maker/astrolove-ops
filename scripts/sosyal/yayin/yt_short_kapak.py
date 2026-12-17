#!/usr/bin/env python3
"""Gecmis YouTube Shorts'lara TikTok kapagi (Serdar 17 Ara 2026: tum platformlardaki gecmis video kapaklari TikTok kapagi;
9:16 dosya = config platform_kapak_klasor/kalibi, Merkez onayli sha256 manifesti). Silme / yeniden yukleme YOK: yalniz
thumbnails.set (videoId, image/jpeg).
Modlar:
  kuru  : kanalin yukleme listesini okur (channels.list contentDetails -> playlistItems.list -> videos.list), baslik + aciklamadaki
          "<Burc> and|& <Burc>" ile cifte esler (fb_reel_kapak.ciftler; birden cok FARKLI cift = belirsiz, atlanir; tahmin yok),
          plani Drive'a yazar (yazim yok). Kota tahmini yazilir (thumbnails.set 50 birim / video).
  pilot : --video ID; yalniz plandaki eslesmis TEK Short'a kapak.
  hepsi : plandaki tum eslesmis Short'lara kapak (her biri ayri; hata digerlerini durdurmaz, cikis 1). Yazimlar arasi YAZIM_ARASI sn;
          HTTP 401 / 403 / 429 (kota, yetki, hiz) gelirse kalanlar yapilmadan DUR. Onceki kosularda (SONUC_hepsi / SONUC_pilot) AYNI
          kapakla (kapak_sha) TAMAM olanlar atlanir (ONCEKI_TAMAM). Onceki sonuc okunamazsa yazim yok, DUR.
Atlananlar (raporda yazilir): baslik/aciklamada "test" gecen, herkese acik (public) olmayan, islenmesi bitmemis (uploadStatus
processed degil), Short olmayan (sure > SHORT_AZAMI_SN), cifti bulunamayan ya da belirsiz video."""
import argparse
import datetime
import hashlib
import json
import re
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ortak import Hata, Http, RCLONE_REMOTE, drive_indir, drive_oku, drive_yaz, log, rclone, temizle  # noqa: E402
import kimlik  # noqa: E402
import medya as M  # noqa: E402
import video_kaynak as V  # noqa: E402
import fb_reel_kapak as FR  # noqa: E402
from kanal import youtube as Y  # noqa: E402

DRIVE_KLASOR = "OFIS/YT_SHORT_KAPAK_20261217"
SAYFA_SINIRI = 20      # 20 x 50 = 1000 video; asilirsa DUR
YAZIM_ARASI = 1.5      # sn
DUR_HTTP = {401, 403, 429}   # yetki / kota (quotaExceeded 403) / hiz
SHORT_AZAMI_SN = 180
KOTA_BIRIM = 50        # thumbnails.set maliyeti (YouTube Data API kota tablosu)


def sure_sn(iso):
    """ISO 8601 sure (PT#H#M#S) -> saniye; okunamazsa None."""
    m = re.fullmatch(r"P(?:(\d+)D)?T?(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", iso or "")
    if not m or not iso or iso in ("P", "PT"):
        return None
    d, h, mi, s = (int(x or 0) for x in m.groups())
    return ((d * 24 + h) * 60 + mi) * 60 + s


def videolar(http, k, t):
    j, _ = http.iste("GET", f"{Y.API}/youtube/v3/channels", token=t, params={"part": "contentDetails", "id": k["kanal_id"]})
    try:
        yukleme = j["items"][0]["contentDetails"]["relatedPlaylists"]["uploads"]
    except (KeyError, IndexError, TypeError):
        raise Hata("kanalin yukleme listesi okunamadi")
    ids, sayfa = [], None
    for _ in range(SAYFA_SINIRI):
        p = {"part": "contentDetails", "playlistId": yukleme, "maxResults": "50"}
        if sayfa:
            p["pageToken"] = sayfa
        # pageToken sayfalama imleci (sir degil); ortak.Http "token" adli sorgu alanini engelledigi icin acikca izin verilir
        j, _ = http.iste("GET", f"{Y.API}/youtube/v3/playlistItems", token=t, params=p, sorgu_sirri=True)
        for x in j.get("items") or []:
            v = ((x or {}).get("contentDetails") or {}).get("videoId")
            if v and v not in ids:
                ids.append(v)
        sayfa = j.get("nextPageToken")
        if not sayfa:
            break
    else:
        raise Hata(f"yukleme listesi {SAYFA_SINIRI} sayfayi asti (DUR)")
    out = []
    for i in range(0, len(ids), 50):
        j, _ = http.iste("GET", f"{Y.API}/youtube/v3/videos", token=t,
                         params={"part": "snippet,status,contentDetails", "id": ",".join(ids[i:i + 50]), "maxResults": "50"})
        gelen = {x.get("id"): x for x in j.get("items") or [] if isinstance(x, dict)}
        for v in ids[i:i + 50]:
            out.append(gelen.get(v) or {"id": v, "_eksik": True})
    return out


def engel(v):
    if v.get("_eksik"):
        return "videos.list donmedi"
    st = v.get("status") or {}
    if st.get("privacyStatus") != "public":
        return f"herkese acik degil ({st.get('privacyStatus')})"
    if st.get("uploadStatus") != "processed":
        return f"islenmedi ({st.get('uploadStatus')})"
    s = sure_sn((v.get("contentDetails") or {}).get("duration"))
    if not s or s > SHORT_AZAMI_SN:   # None (okunamadi) ya da 0 (P0D: islenmemis) da Short degil
        return f"short degil (sure={s})"
    return ""


def plan_kur(liste):
    plan = {"eslesen": [], "atlanan": []}
    for v in liste:
        sn = v.get("snippet") or {}
        baslik, acik = sn.get("title") or "", sn.get("description") or ""
        kayit = {"id": str(v["id"]), "yayin": sn.get("publishedAt", ""), "baslik": baslik[:100]}
        if re.search(r"(?i)\btest\b", baslik + "\n" + acik):
            plan["atlanan"].append({**kayit, "neden": "test video"})
            continue
        e = engel(v)
        if e:
            plan["atlanan"].append({**kayit, "neden": e})
            continue
        c, kaynak = FR.cift_bul(baslik), "baslik"   # once baslik; baslikta cift yoksa baslik + aciklama
        if c is None:
            c, kaynak = FR.cift_bul(baslik + "\n" + acik), "aciklama"
        if not c:
            plan["atlanan"].append({**kayit, "neden": "baslik/aciklamada cift yok"})
            continue
        if c == FR.BELIRSIZ:
            metin = baslik if kaynak == "baslik" else baslik + "\n" + acik
            plan["atlanan"].append({**kayit, "neden": f"belirsiz ({kaynak}): " + ",".join(FR.ciftler(metin))})
            continue
        plan["eslesen"].append({**kayit, "cift": c, "cift_kaynak": kaynak, "kapak_hazir": FR.kapak_hazir(c)})
    return plan


def klasor_dosyalari():
    """Drive klasorundeki dosya adlari; klasor henuz yoksa bos kume (ilk kosu). Baska rclone hatasi Hata (DUR)."""
    try:
        return set(rclone("lsf", f"{RCLONE_REMOTE}:{DRIVE_KLASOR}", "--files-only").split())
    except Hata as e:
        if "directory not found" in str(e):
            return set()
        raise


def onceki_kayitlar(ad, var):
    """SONUC_<mod>.json kayitlari (liste); dosya yoksa []. Okunamiyor / bozuksa Hata (DUR, yazim yok)."""
    if ad not in var:
        return []
    try:
        j = json.loads(drive_oku(f"{DRIVE_KLASOR}/{ad}"))
        if not isinstance(j["sonuc"], list) or not all(isinstance(x, dict) and "id" in x for x in j["sonuc"]):
            raise TypeError("sonuc listesi bozuk")
        return j["sonuc"]
    except (ValueError, KeyError, TypeError) as e:
        raise Hata(f"onceki sonuc okunamadi ({ad}): {type(e).__name__}")


def onceki_tamam(var=None):
    var = klasor_dosyalari() if var is None else var
    ids = {}
    for ad in ("SONUC_hepsi.json", "SONUC_pilot.json"):
        for x in onceki_kayitlar(ad, var):
            if x.get("sonuc") in ("TAMAM", "ONCEKI_TAMAM") and x.get("kapak_sha"):
                ids[str(x["id"])] = x["kapak_sha"]
    return ids


def sonuc_yaz(mod, sonuc, atlanan, dur, eski=()):
    """SONUC_<mod>.json: bu kosunun kayitlari + (pilot) onceki kayitlarin bu kosuda olmayanlari; her video sonrasi yazilir."""
    ids = {x["id"] for x in sonuc}
    tum = [x for x in eski if str(x["id"]) not in ids] + list(sonuc)
    drive_yaz(f"{DRIVE_KLASOR}/SONUC_{mod}.json", json.dumps(
        {"sonuc": tum, "atlanan": atlanan, "dur": dur,
         "zaman": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")}, ensure_ascii=False, indent=1))


def kapak_yaz(http, t, kayit, dizin):
    hedef = Path(dizin) / f"{kayit['cift']}.jpg"
    yol = FR.kapak_yolu(kayit["cift"])
    beklenen = V.platform_kapak_sha(yol)
    if not beklenen:
        raise Hata("onayli manifestte bu kapak yok (platform_kapak_manifest)")
    if not hedef.exists():
        drive_indir(yol, hedef, timeout=120)
    olcu = M.jpeg_boyut(hedef)
    if olcu != M.KAPAK_BOYUT:
        raise Hata(f"kapak 1080x1920 degil ({olcu})")
    veri = hedef.read_bytes()
    if len(veri) > 2 * 1024 * 1024:
        raise Hata("kapak 2 MB'tan buyuk (thumbnails.set siniri)")
    sha = hashlib.sha256(veri).hexdigest()
    if sha != beklenen:
        raise Hata(f"kapak sha256 manifestle ayni degil ({sha[:12]})")
    j, _ = http.iste("POST", f"{Y.API}/upload/youtube/v3/thumbnails/set", token=t,
                     params={"videoId": kayit["id"], "uploadType": "media"}, govde=veri, basliklar={"Content-Type": "image/jpeg"})
    if not (isinstance(j, dict) and j.get("items")):
        raise Hata("thumbnails.set yanit vermedi")
    return sha


def main(argv=None, http=None, uyku=time.sleep):
    ap = argparse.ArgumentParser()
    ap.add_argument("mod", choices=["kuru", "pilot", "hepsi"])
    ap.add_argument("--video", default="")
    a = ap.parse_args(argv)
    if a.mod == "pilot" and not re.fullmatch(r"[A-Za-z0-9_-]{11}", a.video):
        log("DUR: pilot icin --video (11 karakter YouTube id) gerekli")
        return 2
    http = http or Http()
    k = kimlik.oku("youtube")
    Y.kimlik_dogrula(http, k)
    t = Y.erisim(http, k)
    plan = plan_kur(videolar(http, k, t))
    log(f"video: {len(plan['eslesen']) + len(plan['atlanan'])} | eslesen {len(plan['eslesen'])} | atlanan {len(plan['atlanan'])}")
    for x in plan["atlanan"]:
        log(f"ATLA {x['id']} {x['neden']}")
    if a.mod == "kuru":
        for x in plan["eslesen"]:
            log(f"PLAN {x['id']} {x['cift']} {x['yayin']} kapak_hazir={x['kapak_hazir']}")
        log(f"cift_kaynak=aciklama (yazilmaz): {sum(1 for x in plan['eslesen'] if x.get('cift_kaynak') != 'baslik')}")
        log(f"kapak_hazir: {sum(1 for x in plan['eslesen'] if x['kapak_hazir'])}/{len(plan['eslesen'])}"
            f" | tahmini kota: {len(plan['eslesen']) * KOTA_BIRIM} birim (thumbnails.set)")
        drive_yaz(f"{DRIVE_KLASOR}/PLAN.json", json.dumps(plan, ensure_ascii=False, indent=1))
        return 0
    hedefler = plan["eslesen"]
    if a.mod == "pilot":
        hedefler = [x for x in hedefler if x["id"] == a.video]
        if not hedefler:
            log(f"DUR: {a.video} planda eslesen Short degil")
            return 2
    sonuc, hata, dur, eski = [], 0, "", []
    # Inceleme 17 Ara: cifti yalniz aciklamadan bulunan video yazilmaz (or. "Gold zodiac couple art" + "gift for Scorpio and Taurus")
    for x in [x for x in hedefler if x.get("cift_kaynak") != "baslik"]:
        sonuc.append({**x, "sonuc": "ATLANDI_ACIKLAMA"})
        log(f"ATLANDI_ACIKLAMA {x['id']} {x['cift']} (cift basliktan degil)")
    hedefler = [x for x in hedefler if x.get("cift_kaynak") == "baslik"]
    try:
        var = klasor_dosyalari()
        once = onceki_tamam(var) if a.mod == "hepsi" else {}
        if a.mod == "pilot":
            eski = onceki_kayitlar("SONUC_pilot.json", var)
    except Exception as e:
        log(f"DUR: onceki sonuc okunamadi, yazim yok: {temizle(e)[:200]}")
        return 1
    if a.mod == "hepsi":

        def ayni(x):
            try:
                return bool(once.get(x["id"])) and once[x["id"]] == V.platform_kapak_sha(FR.kapak_yolu(x["cift"]))
            except Hata:
                return False
        sonuc += [{**x, "sonuc": "ONCEKI_TAMAM", "kapak_sha": once[x["id"]]} for x in hedefler if ayni(x)]
        hedefler = [x for x in hedefler if not ayni(x)]
        log(f"onceki kosularda TAMAM, atlanan: {sum(1 for x in sonuc if x['sonuc'] == 'ONCEKI_TAMAM')} | yazilacak: {len(hedefler)}")
    with tempfile.TemporaryDirectory() as td:
        yazim = 0
        for i, x in enumerate(hedefler, 1):
            if dur:
                sonuc.append({**x, "sonuc": "YAPILMADI (DUR)"})
                continue
            if yazim:
                uyku(YAZIM_ARASI)
            try:
                yazim += 1
                sha = kapak_yaz(http, t, x, td)
            except Exception as e:
                hata += 1
                sonuc.append({**x, "sonuc": f"HATA {temizle(e)[:200]}"})
                log(f"[{i}/{len(hedefler)}] HATA {x['id']} {x['cift']}: {temizle(e)[:200]} {getattr(e, 'ayrinti', '')}")
                if getattr(e, "kod", None) in DUR_HTTP:
                    dur = f"HTTP {e.kod}"
                    log(f"DUR: {dur}; kalan videolar denenmeyecek")
                continue
            sonuc.append({**x, "sonuc": "TAMAM", "kapak_sha": sha})
            log(f"[{i}/{len(hedefler)}] TAMAM {x['id']} {x['cift']}")
            try:   # yarida kalan kosuda TAMAM kaydi kaybolmaz; Drive yazilamazsa DUR (thumbnails try'indan ayri)
                sonuc_yaz(a.mod, sonuc, plan["atlanan"], dur, eski)
            except Exception as e:
                dur = "Drive yazilamadi"
                log(f"DUR: SONUC Drive'a yazilamadi ({temizle(e)[:200]}); kalan videolar denenmeyecek")
    try:
        sonuc_yaz(a.mod, sonuc, plan["atlanan"], dur, eski)
    except Exception as e:
        log(f"DUR: SONUC Drive'a yazilamadi: {temizle(e)[:200]}")
        dur = dur or "Drive yazilamadi"
    tamam = sum(1 for x in sonuc if x["sonuc"] == "TAMAM")
    log(f"OZET mod={a.mod} tamam={tamam} onceki_tamam={sum(1 for x in sonuc if x['sonuc'] == 'ONCEKI_TAMAM')} hata={hata}"
        f" yapilmadi={sum(1 for x in sonuc if x['sonuc'].startswith('YAPILMADI'))} dur={dur or '-'}")
    return 1 if hata or dur else 0


if __name__ == "__main__":
    sys.exit(main())
