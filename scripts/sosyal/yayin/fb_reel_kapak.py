#!/usr/bin/env python3
"""Gecmis Facebook reel'lerine lacivert 9:16 kapak (Serdar 17 Ara 2026: tum video platformlarinda "<A> & <B>, as one?" kapak;
gecmis icerik de duzeltilir). Silme / yeniden yukleme YOK: yalniz POST /{video}/thumbnails (source, is_preferred=true).
Modlar:
  kuru  : Sayfa reel'lerini okur (GET /{page}/video_reels; ayni id bir kez), aciklamadaki "<Burc> and|& <Burc>" ile cifte esler
          (birden cok FARKLI cift = belirsiz, atlanir; tahmin yok), plani Drive'a yazar (yazim yok). Plan kaydi: aciklama[:160],
          kapak_hazir (onayli manifestte bu ciftin kapagi var mi).
  pilot : --video ID; yalniz plandaki eslesmis TEK reel'e kapak.
  hepsi : plandaki tum eslesmis reel'lere kapak (her biri ayri; hata digerlerini durdurmaz, cikis 1). Yazimlar arasi YAZIM_ARASI sn;
          Graph hiz/engel/token kodu (DUR_KODLARI: 4/17/32/613/80001/368/190) gelirse kalanlar yapilmadan DUR. Onceki kosularda (SONUC_hepsi /
          SONUC_pilot) AYNI kapakla (kapak_sha = bugunku manifest sha'si) TAMAM olan reel'ler atlanir (ONCEKI_TAMAM); kapak
          degistiyse (ya da eski kayitta kapak_sha yoksa) yeniden yazilir. Onceki sonuc okunamazsa yazim yok, DUR.
Kapak dosyasi: config/sosyal_video_kaynak.json platform_kapak_klasor/kalibi (video-kapak-lacivert.yml ciktisi); yalniz Merkez
onayli sha256 manifestiyle (platform_kapak_manifest) bayt bayt ayni ve 1080x1920 ise gonderilir, degilse o reel atlanir (HATA). Aciklamasinda "test" gecen reel (gizli test), yayinda olmayan reel (published degil ya da status hazir/yayinda degil: taslak, gizli,
isleniyor) ve cift bulunamayan reel atlanir, raporda yazilir."""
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
from kanal import facebook as F  # noqa: E402

DRIVE_KLASOR = "OFIS/FB_REEL_KAPAK_20261217"
SAYFA_SINIRI = 40   # 40 x 25 = 1000 reel; asilirsa DUR (sonsuz sayfalama yok)
YAZIM_ARASI = 1.5   # sn, hepsi modunda iki thumbnails yazimi arasi
DUR_KODLARI = {4, 17, 32, 613, 80001, 368, 190}   # Graph: hiz siniri (4/17/32/613/80001), engel (368), token (190)
BELIRSIZ = "BELIRSIZ"
# Lookahead: eslesmeler ust uste binebilir ("Aries and Leo & Virgo" -> ARIES_LEO ve LEO_VIRGO -> belirsiz)
_BURC = "|".join(b.capitalize() for b in V.BURCLAR)
BURC_RX = re.compile(r"(?=\b(" + _BURC + r")\s+(?:and|&)\s+(" + _BURC + r")\b)")


def ciftler(metin):
    """Aciklamadaki tum farkli ciftler (alfabetik anahtar, sirali)."""
    out = set()
    for m in BURC_RX.finditer(metin or ""):
        a, b = sorted((m.group(1).lower(), m.group(2).lower()))
        out.add(f"{a.upper()}_{b.upper()}")
    return sorted(out)


def cift_bul(metin):
    """Tek cift -> anahtar; cift yok -> None; birden cok FARKLI cift -> BELIRSIZ (tahmin yok)."""
    c = ciftler(metin)
    if not c:
        return None
    return c[0] if len(c) == 1 else BELIRSIZ


def kapak_yolu(cift):
    d = V.ayar()
    klasor, kalip = (d.get("platform_kapak_klasor") or "").rstrip("/"), d.get("platform_kapak_kalibi") or ""
    if not klasor or "{a}" not in kalip or "{b}" not in kalip:
        raise Hata("platform_kapak_klasor/kalibi tanimli degil (config/sosyal_video_kaynak.json)")
    a, b = cift.lower().split("_")
    return f"{klasor}/{kalip.format(a=a, b=b)}"


def reeller(http, k):
    out, after = [], None
    for _ in range(SAYFA_SINIRI):
        p = {"fields": "id,description,created_time,permalink_url,published,status", "limit": "25"}
        if after:
            p["after"] = after
        j, _ = http.iste("GET", f"{F.BASE}/{k['page_id']}/video_reels", token=k["token"], params=p)
        for x in j.get("data") or []:
            if isinstance(x, dict) and x.get("id") and str(x["id"]) not in {str(y["id"]) for y in out}:
                out.append(x)
        after = ((j.get("paging") or {}).get("cursors") or {}).get("after")
        if not (j.get("paging") or {}).get("next") or not after:
            return out
    raise Hata(f"reel listesi {SAYFA_SINIRI} sayfayi asti (DUR)")


def yayin_engeli(r):
    """Yayinda olmayan reel icin neden; yayindaysa ''. published True olmali; status varsa video_status 'ready' ve
    publishing_phase.publish_status (varsa) 'published' olmali."""
    if r.get("published") is not True:
        return f"yayinda degil (published={r.get('published')!r})"
    st = r.get("status")
    if st is None:
        return ""
    if not isinstance(st, dict):
        return "status okunamadi"
    vs = st.get("video_status")
    if vs is not None and vs != "ready":
        return f"yayinda degil (video_status={vs})"
    ps = (st.get("publishing_phase") or {}).get("publish_status") if isinstance(st.get("publishing_phase"), dict) else None
    if ps is not None and ps != "published":
        return f"yayinda degil (publish_status={ps})"
    return ""


def kapak_hazir(cift):
    try:
        return bool(V.platform_kapak_sha(kapak_yolu(cift)))
    except Hata:
        return False


def plan_kur(liste):
    plan = {"eslesen": [], "atlanan": []}
    gorulen = set()
    for r in liste:
        d = r.get("description") or ""
        kayit = {"id": str(r["id"]), "created_time": r.get("created_time", ""), "permalink_url": r.get("permalink_url", ""),
                 "aciklama": d[:160]}
        if kayit["id"] in gorulen:
            continue
        gorulen.add(kayit["id"])
        if re.search(r"(?i)\btest\b", d):
            plan["atlanan"].append({**kayit, "neden": "test reel"})
            continue
        engel = yayin_engeli(r)
        if engel:
            plan["atlanan"].append({**kayit, "neden": engel})
            continue
        c = cift_bul(d)
        if not c:
            plan["atlanan"].append({**kayit, "neden": "aciklamada cift yok"})
            continue
        if c == BELIRSIZ:
            plan["atlanan"].append({**kayit, "neden": "belirsiz: " + ",".join(ciftler(d))})
            continue
        plan["eslesen"].append({**kayit, "cift": c, "kapak_hazir": kapak_hazir(c)})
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


def kapak_yaz(http, k, kayit, dizin):
    hedef = Path(dizin) / f"{kayit['cift']}.jpg"
    yol = kapak_yolu(kayit["cift"])
    beklenen = V.platform_kapak_sha(yol)
    if not beklenen:
        raise Hata("onayli manifestte bu kapak yok (platform_kapak_manifest)")
    if not hedef.exists():
        drive_indir(yol, hedef, timeout=120)
    olcu = M.jpeg_boyut(hedef)
    if olcu != M.KAPAK_BOYUT:
        raise Hata(f"lacivert kapak 1080x1920 degil ({olcu})")
    sha = hashlib.sha256(hedef.read_bytes()).hexdigest()
    if sha != beklenen:
        raise Hata(f"lacivert kapak sha256 manifestle ayni degil ({sha[:12]})")
    with open(hedef, "rb") as f:   # F._kapak_koy hatayi yutar; burada Graph hata kodu (DUR_KODLARI) gerekli
        j, _ = http.iste("POST", f"{F.BASE}/{kayit['id']}/thumbnails", token=k["token"], data={"is_preferred": "true"},
                         dosyalar={"source": f})
    if not (isinstance(j, dict) and (j.get("success") or j.get("id"))):
        raise Hata("reel kapagi yanit vermedi")
    return sha


def main(argv=None, http=None, uyku=time.sleep):
    ap = argparse.ArgumentParser()
    ap.add_argument("mod", choices=["kuru", "pilot", "hepsi"])
    ap.add_argument("--video", default="")
    a = ap.parse_args(argv)
    if a.mod == "pilot" and not re.fullmatch(r"[0-9]+", a.video):
        log("DUR: pilot icin --video (rakam) gerekli")
        return 2
    http = http or Http()
    k = kimlik.oku("facebook")
    F.kimlik_dogrula(http, k)
    plan = plan_kur(reeller(http, k))
    log(f"reel: {len(plan['eslesen']) + len(plan['atlanan'])} | eslesen {len(plan['eslesen'])} | atlanan {len(plan['atlanan'])}")
    for x in plan["atlanan"]:
        log(f"ATLA {x['id']} {x['neden']}")
    if a.mod == "kuru":
        for x in plan["eslesen"]:
            log(f"PLAN {x['id']} {x['cift']} {x['created_time']} kapak_hazir={x['kapak_hazir']}")
        log(f"kapak_hazir: {sum(1 for x in plan['eslesen'] if x['kapak_hazir'])}/{len(plan['eslesen'])}")
        drive_yaz(f"{DRIVE_KLASOR}/PLAN.json", json.dumps(plan, ensure_ascii=False, indent=1))
        return 0
    hedefler = plan["eslesen"]
    if a.mod == "pilot":
        hedefler = [x for x in hedefler if x["id"] == a.video]
        if not hedefler:
            log(f"DUR: {a.video} planda eslesen reel degil")
            return 2
    sonuc, hata, dur, eski = [], 0, "", []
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
                return bool(once.get(x["id"])) and once[x["id"]] == V.platform_kapak_sha(kapak_yolu(x["cift"]))
            except Hata:
                return False
        sonuc += [{**x, "sonuc": "ONCEKI_TAMAM", "kapak_sha": once[x["id"]]} for x in hedefler if ayni(x)]
        hedefler = [x for x in hedefler if not ayni(x)]
        log(f"onceki kosularda TAMAM, atlanan: {len(sonuc)} | yazilacak: {len(hedefler)}")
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
                sha = kapak_yaz(http, k, x, td)
            except Exception as e:
                hata += 1
                sonuc.append({**x, "sonuc": f"HATA {temizle(e)[:200]}"})
                log(f"[{i}/{len(hedefler)}] HATA {x['id']} {x['cift']}: {temizle(e)[:200]}")
                if getattr(e, "api_kod", None) in DUR_KODLARI:
                    dur = f"Graph kodu {e.api_kod}"
                    log(f"DUR: {dur}; kalan reel'ler denenmeyecek")
                continue
            sonuc.append({**x, "sonuc": "TAMAM", "kapak_sha": sha})
            log(f"[{i}/{len(hedefler)}] TAMAM {x['id']} {x['cift']}")
            try:   # yarida kalan kosuda TAMAM kaydi kaybolmaz; Drive yazilamazsa DUR (thumbnails try'indan ayri)
                sonuc_yaz(a.mod, sonuc, plan["atlanan"], dur, eski)
            except Exception as e:
                dur = "Drive yazilamadi"
                log(f"DUR: SONUC Drive'a yazilamadi ({temizle(e)[:200]}); kalan reel'ler denenmeyecek")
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
