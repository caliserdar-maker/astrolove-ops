#!/usr/bin/env python3
"""Gecmis Facebook reel'lerine lacivert 9:16 kapak (Serdar 17 Ara 2026: tum video platformlarinda "<A> & <B>, as one?" kapak;
gecmis icerik de duzeltilir). Silme / yeniden yukleme YOK: yalniz POST /{video}/thumbnails (source, is_preferred=true).
Modlar:
  kuru  : Sayfa reel'lerini okur (GET /{page}/video_reels), aciklamadaki ilk "<Burc> and|& <Burc>" ile cifte esler, plani
          Drive'a yazar (yazim yok).
  pilot : --video ID; yalniz plandaki eslesmis TEK reel'e kapak.
  hepsi : plandaki tum eslesmis reel'lere kapak (her biri ayri; hata digerlerini durdurmaz, cikis 1).
Kapak dosyasi: config/sosyal_video_kaynak.json platform_kapak_klasor/kalibi (video-kapak-lacivert.yml ciktisi); yalniz Merkez
onayli sha256 manifestiyle (platform_kapak_manifest) bayt bayt ayni ve 1080x1920 ise gonderilir, degilse o reel atlanir (HATA). Aciklamasinda "test" gecen reel (gizli test) ve cift bulunamayan reel atlanir, raporda yazilir."""
import argparse
import hashlib
import json
import re
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ortak import Hata, Http, drive_indir, drive_yaz, log, temizle  # noqa: E402
import kimlik  # noqa: E402
import medya as M  # noqa: E402
import video_kaynak as V  # noqa: E402
from kanal import facebook as F  # noqa: E402

DRIVE_KLASOR = "OFIS/FB_REEL_KAPAK_20261217"
SAYFA_SINIRI = 40   # 40 x 25 = 1000 reel; asilirsa DUR (sonsuz sayfalama yok)
BURC_RX = re.compile(r"\b(" + "|".join(b.capitalize() for b in V.BURCLAR) + r")\s+(?:and|&)\s+(" +
                     "|".join(b.capitalize() for b in V.BURCLAR) + r")\b")


def cift_bul(metin):
    m = BURC_RX.search(metin or "")
    if not m:
        return None
    a, b = sorted((m.group(1).lower(), m.group(2).lower()))
    return f"{a.upper()}_{b.upper()}"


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
        p = {"fields": "id,description,created_time,permalink_url", "limit": "25"}
        if after:
            p["after"] = after
        j, _ = http.iste("GET", f"{F.BASE}/{k['page_id']}/video_reels", token=k["token"], params=p)
        out += [x for x in (j.get("data") or []) if isinstance(x, dict) and x.get("id")]
        after = ((j.get("paging") or {}).get("cursors") or {}).get("after")
        if not (j.get("paging") or {}).get("next") or not after:
            return out
    raise Hata(f"reel listesi {SAYFA_SINIRI} sayfayi asti (DUR)")


def plan_kur(liste):
    plan = {"eslesen": [], "atlanan": []}
    for r in liste:
        d = r.get("description") or ""
        kayit = {"id": str(r["id"]), "created_time": r.get("created_time", ""), "permalink_url": r.get("permalink_url", "")}
        if re.search(r"(?i)\btest\b", d):
            plan["atlanan"].append({**kayit, "neden": "test reel"})
            continue
        c = cift_bul(d)
        if not c:
            plan["atlanan"].append({**kayit, "neden": "aciklamada cift yok"})
            continue
        plan["eslesen"].append({**kayit, "cift": c})
    return plan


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
    ek = F._kapak_koy(http, k, kayit["id"], {"yerel": hedef})
    if ek:
        raise Hata(ek)


def main(argv=None, http=None):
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
            log(f"PLAN {x['id']} {x['cift']} {x['created_time']}")
        drive_yaz(f"{DRIVE_KLASOR}/PLAN.json", json.dumps(plan, ensure_ascii=False, indent=1))
        return 0
    hedefler = plan["eslesen"]
    if a.mod == "pilot":
        hedefler = [x for x in hedefler if x["id"] == a.video]
        if not hedefler:
            log(f"DUR: {a.video} planda eslesen reel degil")
            return 2
    sonuc, hata = [], 0
    with tempfile.TemporaryDirectory() as td:
        for i, x in enumerate(hedefler, 1):
            try:
                kapak_yaz(http, k, x, td)
                sonuc.append({**x, "sonuc": "TAMAM"})
                log(f"[{i}/{len(hedefler)}] TAMAM {x['id']} {x['cift']}")
            except Exception as e:
                hata += 1
                sonuc.append({**x, "sonuc": f"HATA {temizle(e)[:200]}"})
                log(f"[{i}/{len(hedefler)}] HATA {x['id']} {x['cift']}: {temizle(e)[:200]}")
    drive_yaz(f"{DRIVE_KLASOR}/SONUC_{a.mod}.json", json.dumps({"sonuc": sonuc, "atlanan": plan["atlanan"]}, ensure_ascii=False, indent=1))
    log(f"OZET mod={a.mod} tamam={len(sonuc) - hata} hata={hata}")
    return 1 if hata else 0


if __name__ == "__main__":
    sys.exit(main())
