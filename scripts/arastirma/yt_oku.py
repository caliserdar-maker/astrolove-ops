#!/usr/bin/env python3
"""YouTube arastirma okuyucusu (Serdar 2 Oca 2027: "youtube ulasmanin yollarini bul"). YALNIZ GET; hicbir yere yorum, begeni, paylasim yazmaz.
Arama + izlenme / begeni + aciklama: resmi YouTube Data API v3, mevcut youtube.readonly izniyle ya da YT_API_KEY ile.
Yorumlar: yalniz YT_API_KEY varsa (readonly izin yorum okumaya yetmez; izin kapsami genisletilmez). Konusma metni API'de yok.
Yorumcunun adi istenmez ve yazilmaz. Cikti yalniz Drive <YT_ARASTIRMA_KLASOR>/<kosu>; gunlukte yalniz sayi (depo herkese acik).
YouTube gelistirici kurali III.E.4: okunan veri en cok 30 gun saklanir, sonra silinir.
Kota: arama 100, video 1, yorum 1 birim; en cok 10 arama (gunluk 10.000 paylasim hattiyla ortak)."""
import json
import os
import re
import sys
from datetime import datetime, timezone

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "sosyal", "yayin"))
from ortak import Hata, Http, drive_yaz, gizle, log  # noqa: E402
import kimlik  # noqa: E402
from kanal import youtube  # noqa: E402

KLASOR = os.environ.get("YT_ARASTIRMA_KLASOR", "ASTROLOVE/TEMP/YT_ARASTIRMA")
MAX_ARAMA = 10
DUR = {401, 403, 429}


def sec(videolar, kelime, n):
    """Basliginda ya da aciklamasinda `kelime` gecen videolar, cok izlenenden aza."""
    r = re.compile(re.escape(kelime), re.I)
    v = [x for x in videolar if r.search(x["baslik"]) or r.search(x["aciklama"])]
    return sorted(v, key=lambda x: -x["izlenme"])[:n]


def al(http, uc, kim, **p):
    if "basliklar" in kim:
        return http.iste("GET", f"{youtube.API}/youtube/v3/{uc}", basliklar=kim["basliklar"], params=p)[0]
    return http.iste("GET", f"{youtube.API}/youtube/v3/{uc}", token=kim["token"], params=p)[0]


def ara(http, kim, aramalar, sonra):
    nolar = []
    for q in aramalar:
        j = al(http, "search", kim, part="snippet", type="video", q=q, order="viewCount", maxResults="50",
               publishedAfter=sonra, relevanceLanguage="en", regionCode="US")
        nolar += [x["id"]["videoId"] for x in j.get("items", []) if x.get("id", {}).get("videoId")]
    return list(dict.fromkeys(nolar))


def video(http, kim, nolar):
    out = []
    for i in range(0, len(nolar), 50):
        j = al(http, "videos", kim, part="snippet,statistics,contentDetails", id=",".join(nolar[i:i + 50]))
        for x in j.get("items", []):
            s, t = x["snippet"], x.get("statistics", {})
            out.append({"no": x["id"], "baslik": s.get("title", ""), "kanal": s.get("channelTitle", ""), "tarih": s.get("publishedAt", "")[:10],
                        "izlenme": int(t.get("viewCount", 0)), "begeni": int(t["likeCount"]) if "likeCount" in t else None,
                        "yorum": int(t["commentCount"]) if "commentCount" in t else None,
                        "sure": x.get("contentDetails", {}).get("duration", ""), "aciklama": s.get("description", "")})
    return out


def yorum(http, kim, no):
    j = al(http, "commentThreads", kim, part="snippet", videoId=no, maxResults="100", order="relevance", textFormat="plainText")
    y = [(x["snippet"]["topLevelComment"]["snippet"], x["snippet"].get("totalReplyCount", 0)) for x in j.get("items", [])]
    return [{"tarih": s.get("publishedAt", "")[:10], "begeni": s.get("likeCount", 0), "yanit": r, "metin": s.get("textDisplay", "")} for s, r in y]


def main(argv=None, http=None, kosu=None):
    a = json.loads((argv or sys.argv[1:])[0])
    aramalar = [q.strip() for q in a["aramalar"] if q.strip()]
    if not aramalar or len(aramalar) > MAX_ARAMA:
        log(f"DUR: arama sayisi 1-{MAX_ARAMA} olmali")
        return 2
    if not re.fullmatch(r"\d{4}-\d\d-\d\d", a["sonra"]):
        log("DUR: sonra YYYY-AA-GG olmali")
        return 2
    http = http or Http()
    kosu = kosu or datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
    anahtar = os.environ.get("YT_API_KEY", "").strip()
    try:
        if anahtar:
            gizle(anahtar)
            kim = {"basliklar": {"X-goog-api-key": anahtar}}
        else:
            kim = {"token": youtube.erisim(http, kimlik.oku("youtube"))}
        v = sec(video(http, kim, ara(http, kim, aramalar, a["sonra"] + "T00:00:00Z")), a["kelime"], int(a["video"]))
        drive_yaz(f"{KLASOR}/{kosu}/VIDEO.txt", json.dumps(v, ensure_ascii=False, indent=1))
        log(f"video: {len(v)}")
        if not anahtar:
            log("yorum: OKUNMADI, YT_API_KEY yok")
            return 0
        y, kapali = {}, 0
        for x in v[:int(a["yorumlu"])]:
            try:
                y[x["no"]] = yorum(http, kim, x["no"])
            except Hata as e:
                if e.kod == 403 and "commentsDisabled" in getattr(e, "ayrinti", ""):
                    kapali += 1
                    continue
                if e.kod in DUR:
                    raise
                kapali += 1
        drive_yaz(f"{KLASOR}/{kosu}/YORUM.txt", json.dumps(y, ensure_ascii=False, indent=1))
        log(f"yorum: {sum(map(len, y.values()))} ({len(y)} video), okunamayan video: {kapali}")
        return 0
    except Hata as e:
        log(f"DUR: {e}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
