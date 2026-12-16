"""Instagram (Instagram Login, graph.instagram.com). Iki adim: kapsayici -> media_publish (plan R1).
media_publish ASLA yeniden denenmez (Http POST tek deneme). Kimlik: {"token", "ig_id"}."""
import os
import time

import medya as M
from ortak import Hata

BASE = os.environ.get("IG_GRAPH_BASE", "https://graph.instagram.com").rstrip("/") + "/" + os.environ.get("IG_API_VERSION", "v27.0")
BEKLE_ADIM, BEKLE_EN_COK = 5, 300


def kimlik_dogrula(http, k):
    j, _ = http.iste("GET", f"{BASE}/me", token=k["token"], params={"fields": "user_id,username"})
    if str(j.get("user_id") or j.get("id")) != str(k["ig_id"]):
        raise Hata("Instagram token baska hesaba ait")
    return j.get("username", "")


def _kap(http, k, uyku, **alan):
    j, _ = http.iste("POST", f"{BASE}/{k['ig_id']}/media", token=k["token"], data=alan)
    cid = j.get("id")
    if not cid:
        raise Hata("kapsayici no donmedi")
    return cid


def _hazir(http, k, cid, uyku):
    t = 0
    while t <= BEKLE_EN_COK:
        j, _ = http.iste("GET", f"{BASE}/{cid}", token=k["token"], params={"fields": "status_code"})
        st = j.get("status_code")
        if st == "FINISHED":
            return
        if st in ("ERROR", "EXPIRED"):
            raise Hata(f"kapsayici {st}")
        uyku(BEKLE_ADIM)
        t += BEKLE_ADIM
    raise Hata("kapsayici zamaninda hazir olmadi")


def yayinla(http, k, satir, medya, uyku=time.sleep):
    tur, metin = satir["tur"], satir.get("metin", "")
    kp, medya = M.kapak(medya), M.ana(medya)
    # AI isareti (resmi IG changelog 22 Haz 2026): is_ai_generated=true kapsayicida. Serdar 16 Ara (KARARLAR_20261216_56):
    # YALNIZ video (reel, video hikaye) yz_beyani=evet ise isaretlenir; gorsel, gorsel hikaye ve karusel (ust + cocuk) HIC isaret tasimaz
    ai = {"is_ai_generated": "true"} if (satir.get("yz_beyani") or "").strip() == "evet" else {}
    if any(not m.get("url") for m in medya) or (kp and not kp.get("url")):
        raise Hata("Instagram herkese acik medya adresi ister")
    if tur == "reel":
        alan = {"media_type": "REELS", "video_url": medya[0]["url"], "caption": metin, **ai}
        if kp:   # resmi IG User Media: cover_url (Reels kapagi); cift kapagi (Serdar 10 Ara)
            alan["cover_url"] = kp["url"]
        cid = _kap(http, k, uyku, **alan)
    elif tur == "hikaye":
        m = medya[0]
        alan = {"media_type": "STORIES", ("video_url" if m["tip"] == "video" else "image_url"): m["url"], **(ai if m["tip"] == "video" else {})}
        cid = _kap(http, k, uyku, **alan)
    elif tur == "gorsel":
        alan = {"image_url": medya[0]["url"], "caption": metin}
        if (satir.get("alt_metin") or "").strip():  # resmi: alt_text yalniz gorsel (Mart 2025), en cok 1000
            alan["alt_text"] = satir["alt_metin"].strip()
        cid = _kap(http, k, uyku, **alan)
    elif tur == "karusel":
        cocuk = []
        for i, m in enumerate(medya):
            alan = {"is_carousel_item": "true", ("video_url" if m["tip"] == "video" else "image_url"): m["url"]}
            if m["tip"] == "video":
                alan["media_type"] = "VIDEO"
            elif M.alt_metin(satir, i, len(medya)):
                alan["alt_text"] = M.alt_metin(satir, i, len(medya))
            c = _kap(http, k, uyku, **alan)
            _hazir(http, k, c, uyku)
            cocuk.append(c)
        cid = _kap(http, k, uyku, media_type="CAROUSEL", children=",".join(cocuk), caption=metin)
    else:
        raise Hata(f"instagram tur desteklenmiyor: {tur}")
    _hazir(http, k, cid, uyku)
    j, _ = http.iste("POST", f"{BASE}/{k['ig_id']}/media_publish", token=k["token"], data={"creation_id": cid})
    if not j.get("id"):
        raise Hata("media_publish no donmedi", belirsiz=True)
    return j["id"]
