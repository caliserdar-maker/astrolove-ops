"""YouTube Shorts (YouTube Data API v3, videos.insert resumable; plan R8). Ayri Google projesi (Merkez 22 Kas karari).
Kimlik: {"refresh_token", "kanal_id"}; istemci YT_CLIENT_ID / YT_CLIENT_SECRET (GitHub Secrets).
Gorunurluk satirdan (public / private / unlisted); status.containsSyntheticMedia ACIKCA false (Serdar 16 Ara, KARARLAR_20261216_58: "hicbir yerde AI etiketi yok";
Merkez karari: alan atlanmaz, yz_beyani ne olursa olsun false gonderilir).
Ucretli urun yerlestirme: paidProductPlacementDetails.hasPaidProductPlacement ACIKCA false (resmi revizyon notu: alan artik
varsayilan false degil; part=paidProductPlacementDetails; kaynak: 3. taraf arama ozeti (Google revizyon notu), canli dogrulanmadi:
ilk gizli (private) testte bakilir). Kapak: yuklemeden sonra thumbnails.set (cift kapagi); hata videoyu HATA
yapmaz, uyari (Shorts'ta ozel kapak gosterimi dogrulanmadi; videonun ilk karesi zaten kapak)."""
import os

import medya as M

from ortak import Hata, gizle

TOKEN_URL = os.environ.get("YT_TOKEN_URL", "https://oauth2.googleapis.com/token")
API = os.environ.get("YT_API_BASE", "https://www.googleapis.com").rstrip("/")


def erisim(http, k):
    cid, csec = os.environ.get("YT_CLIENT_ID", ""), os.environ.get("YT_CLIENT_SECRET", "")
    if not (cid and csec and k.get("refresh_token")):
        raise Hata("YouTube istemci ya da refresh_token eksik")
    gizle(csec, k["refresh_token"])
    j, _ = http.iste("POST", TOKEN_URL, data={"client_id": cid, "client_secret": csec,
                                              "refresh_token": k["refresh_token"], "grant_type": "refresh_token"})
    t = j.get("access_token")
    if not t:
        raise Hata("YouTube access_token alinamadi")
    gizle(t)
    return t


def kimlik_dogrula(http, k):
    t = erisim(http, k)
    j, _ = http.iste("GET", f"{API}/youtube/v3/channels", token=t, params={"part": "id,snippet", "mine": "true"})
    ids = [c.get("id") for c in j.get("items", [])]
    if k["kanal_id"] not in ids:
        raise Hata("YouTube token beklenen kanala ait degil")
    return next(c["snippet"].get("title", "") for c in j["items"] if c["id"] == k["kanal_id"])


def yayinla(http, k, satir, medya, uyku=None):
    if satir["tur"] != "short":
        raise Hata(f"youtube tur desteklenmiyor: {satir['tur']}")
    import icerik
    kat = str(icerik.ayar().get("yt_kategori") or "").strip()
    if not kat.isdigit():   # token / yukleme isteginden ONCE
        raise Hata("yt_kategori ayarda yok (config/sosyal_icerik.json); varsayilan kategori kullanilmaz")
    govde, part = govde_kur(satir, kat)
    t = erisim(http, k)
    kp, medya = M.kapak(medya), M.ana(medya)
    veri = medya[0]["yerel"].read_bytes()
    _, r = http.iste("POST", f"{API}/upload/youtube/v3/videos", token=t,
                     params={"uploadType": "resumable", "part": part}, json_govde=govde,
                     basliklar={"X-Upload-Content-Type": "video/mp4", "X-Upload-Content-Length": str(len(veri))})
    yer = r.headers.get("Location") or r.headers.get("location")
    if not yer:
        raise Hata("yukleme adresi donmedi")
    j, _ = http.iste("PUT", yer, token=t, govde=veri, basliklar={"Content-Type": "video/mp4"}, beklenen=(200, 201))
    if not j.get("id"):
        raise Hata("video no donmedi", belirsiz=True)
    if not kp:
        return j["id"]
    try:   # video yuklendi: kapak hatasi satiri HATA yapmaz
        k2, _ = http.iste("POST", f"{API}/upload/youtube/v3/thumbnails/set", token=t, params={"videoId": j["id"], "uploadType": "media"},
                          govde=kp["yerel"].read_bytes(), basliklar={"Content-Type": "image/jpeg"})
        if not (isinstance(k2, dict) and k2.get("items")):
            return j["id"], "YouTube kapagi yanit vermedi"
    except Hata as e:
        return j["id"], f"YouTube kapagi yazilamadi: {e}"
    except Exception as e:
        return j["id"], f"YouTube kapagi yazilamadi: {type(e).__name__}"
    return j["id"]


def govde_kur(satir, kat):
    """videos.insert govdesi ve part listesi (yayinla ve tani ayni govdeyi kullanir)."""
    metin = satir.get("metin", "")
    baslik = (metin.splitlines() or [""])[0][:100].strip()
    if not baslik:
        raise Hata("YouTube basligi bos (metnin ilk satiri)")
    etiket = [x.strip() for x in (satir.get("pano") or "").split(",") if x.strip()]   # YouTube'da pano = etiketler (virgulle)
    govde = {"snippet": {"title": baslik, "description": metin[:5000], "categoryId": kat,
                         **({"tags": etiket} if etiket else {}),
                         "defaultLanguage": "en"},  # ABD denetimi: dil en
             # defaultAudioLanguage GONDERILMEZ: "zxx" (ses yalniz muzik) 17 Ara canli tanida (yt_tani, kosu 50117846103)
             # videos.insert'i HTTP 400 INVALID_REQUEST_METADATA ile durdurdu; yalniz bu alan cikinca istek gecti.
             "status": {"privacyStatus": satir["gorunurluk"].strip(), "selfDeclaredMadeForKids": False,
                        "containsSyntheticMedia": False}}
    govde["paidProductPlacementDetails"] = {"hasPaidProductPlacement": False}
    return govde, "snippet,status,paidProductPlacementDetails"


def _cikar(govde, part, ad):
    """Tani varyanti: govdenin bir alanini (ya da part'i) cikarilmis kopyasi."""
    import copy
    g, p = copy.deepcopy(govde), part
    if ad == "defaultAudioLanguage":
        g["snippet"].pop("defaultAudioLanguage", None)
    elif ad == "defaultLanguage":
        g["snippet"].pop("defaultLanguage", None)
    elif ad == "tags":
        g["snippet"].pop("tags", None)
    elif ad == "containsSyntheticMedia":
        g["status"].pop("containsSyntheticMedia", None)
    elif ad == "paidProductPlacementDetails":
        g.pop("paidProductPlacementDetails", None)
        p = "snippet,status"
    elif ad == "selfDeclaredMadeForKids":
        g["status"].pop("selfDeclaredMadeForKids", None)
    elif ad != "tam":
        raise Hata(f"tani varyanti bilinmiyor: {ad}")
    return g, p


TANI_VARYANT = ["tam", "defaultAudioLanguage", "paidProductPlacementDetails", "containsSyntheticMedia", "tags",
                "defaultLanguage", "selfDeclaredMadeForKids"]


TANI_KAPALI = True   # 17 Ara: basarili baslangic istegi kanalda yer tutucu video olusturdu (8 adet); yalniz test acar


def tani(http, k, satir, boyut):
    """TANI (17 Ara, satir 9 HTTP 400): KAPALI (TANI_KAPALI). Yalniz resumable BASLANGIC istegi; PUT YOK, ANCAK basarili
    istek kanalda yer tutucu video olusturur (17 Ara olcumu, 8 adet). Varyant basina bir istek: "tam" = yayinla'nin govdesi, digerleri o alan
    cikarilmis. Donus [(varyant, "PASS" | "FAIL <hata>")]. Hata ayrintisi yalniz Google'in error.errors[].reason/location alanlari."""
    if TANI_KAPALI:
        raise Hata("youtube.tani KAPALI (17 Ara: yer tutucu video olusturuyor); istek gonderilmedi")
    kat = str(__import__("icerik").ayar().get("yt_kategori") or "").strip()
    if not kat.isdigit():
        raise Hata("yt_kategori ayarda yok")
    govde, part = govde_kur(satir, kat)
    t = erisim(http, k)
    out = []
    for ad in TANI_VARYANT:
        g, p = _cikar(govde, part, ad)
        try:
            _, r = http.iste("POST", f"{API}/upload/youtube/v3/videos", token=t,
                             params={"uploadType": "resumable", "part": p}, json_govde=g,
                             basliklar={"X-Upload-Content-Type": "video/mp4", "X-Upload-Content-Length": str(int(boyut))})
            yer = r.headers.get("Location") or r.headers.get("location")
            out.append((ad, "PASS" if yer else "FAIL yukleme adresi yok"))
        except Hata as e:
            out.append((ad, f"FAIL {e} {getattr(e, 'ayrinti', '')}".strip()))
    return out
